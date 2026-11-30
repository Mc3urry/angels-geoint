"""G6: undeclared slowdowns at state lines, run once, exactly as G5 registered.

    python scripts/road_speeds.py --since 2026-10-27 --replace   # G4 first
    python scripts/road_discrepancy.py --uptime-only            # stop condition 3, first
    python scripts/road_discrepancy.py                          # the one run

The design is docs/phase-g-prereg.md, REGISTERED 2026-11-06 (commit
a8f7f58). Nothing here was chosen after seeing a land result. Where the
registration is silent, the choice made here is named in IMPLEMENTATION
CHOICES below, was written before the run, and is recorded in the artefact.

Writes data/events/road-discrepancy-<UTC>.json, and refuses to run a second
time when one exists (G6 runs once; --again exists only for a crash).

IMPLEMENTATION CHOICES (written 2026-11-30, before the run)

  uptime        Stop condition 3 is measured from the heartbeat log alone.
                An hour is collected when `roads-vehicles` logged at least
                60 successful polls in it (it polls every 30 s, so half the
                hour). A slot is a (local hour, day kind) pair; it can hold a
                baseline when at least 5 of its window days were collected.
                The study stops if, under any UTC offset the border feeds
                use, fewer than half of the 48 slots can.
  regime        Read from the registry's own lists. `selected` (keyless,
                pollable) makes its states open. `excluded` for "needs a
                key" makes them keyed unless already open. A keyless feed
                excluded for another reason ("url and registry disagree")
                is still "a keyless feed in the registry", so its state is
                open; it was never polled, so it is blind for the whole
                window and is open, unreliable. "inactive" and "unknown
                spec version" rows decide nothing. Every other state: none.
  blind         A feed is blind in a window cycle when its ledger outcome
                is not `ok`. An open state is unreliable when every one of
                its keyless feeds was blind in more than half of its window
                cycles (never polled counts as always blind).
  lines         The shared boundary of two states is the part of each one's
                boundary within LINE_TOL_M of the other polygon (the
                boundary set is generalised by at most 111 m a side). Open
                with open is a control line; open with keyed or none is a
                treatment line; closed with closed is not used. Distances
                are planar in EPSG:5070 (CONUS Albers), whose scale error
                over the footprint is under about 1 per cent.
  state         A cell belongs to the state containing its centre. A centre
                in no state (water, Canada, Mexico) is dropped and counted;
                one inside two generalised polygons takes the first by FIPS.
  ties          A cell equidistant from both kinds goes to control.
  time          A cell-hour's UTC span comes from its feeds' offset table
                (G4's FEED_STD_OFFSET_H and its daylight rule). A cell-hour
                seen by feeds on two offsets takes the first in sort order.
  geometry      "Passes within 300 m" is the published geometry as is. A
                MultiPoint (begin and end points only) is its points; no
                line is drawn between them.
  feed area     A feed's bodies are searched only for cells within 50 km of
                its registry state(s), for speed; a feed with no state
                (CivicLink) is searched everywhere. Each feed's latest body
                is checked for events outside that area, and the count is
                in the artefact.
  dates         A date that does not parse is missing. A missing start
                means the event cannot be shown to have started: inactive.
                A missing end, "open-ended", or mndot's rolling end
                (decision C) means no end.
  nulls         As air_discrepancy.nulls: two-sided, k counts trials with
                |DiD| >= |observed|, reported as k of 401 with the observed
                one included (k = 1 + such trials). Each null draws from its
                own random.Random(20240621). The shift translates both line
                sets by one vector; here the cells are moved by its negative,
                which is the same geometry. Cells keep their true state.
  on stop       When a stop condition holds, the artefact carries the counts
                that triggered it and no share, difference or null.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

try:
    import _bootstrap  # noqa: F401  (must precede the angels imports)
except ModuleNotFoundError as _e:          # pragma: no cover - import plumbing
    if _e.name != "_bootstrap":
        raise

from angels.config import EVENTS, INTERIM, RAW, REFERENCE

import road_speeds as g4

REGISTRATION_COMMIT = "a8f7f58"
WINDOW_FIRST = date(2026, 10, 28)
WINDOW_LAST = date(2026, 11, 25)

COLLECTOR_ROOT = RAW
VEHICLES_COLLECTOR = "roads-vehicles"
POLL_S = 30
MIN_POLLS_PER_HOUR = 60
MIN_BASELINE_DAYS = 5
SLOTS = 48

RATIO = 0.5
MIN_PAIRS = 5
MIN_VEHICLES = 2

COVER_M = 300.0
COVER_SENSITIVITY_M = (150.0, 600.0)
NEAR_M = 2000.0
FAR_M = 10000.0
LINE_TOL_M = 250.0
MIN_GROUP = 30

SEED = 20240621
SCATTER_TRIALS = 2000
SHIFT_TRIALS = 400
SHIFT_KM = (3.0, 20.0)

GROUPS = ("treatment_near", "treatment_far", "control_near", "control_far")
SPEEDS = INTERIM / "roads" / "speeds"
WZDX = RAW / "roads" / "wzdx"
REGISTRY = REFERENCE / "roads" / "wzdx-registry.json"
BOUNDARIES = REFERENCE / "roads" / "states-generalised"
SELECTION = REFERENCE / "roads" / "border-feeds.json"


def window_days() -> list[date]:
    n = (WINDOW_LAST - WINDOW_FIRST).days + 1
    return [WINDOW_FIRST + timedelta(days=i) for i in range(n)]


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# --------------------------------------------------------------------------
# stop condition 3: the uptime log, before any outcome
# --------------------------------------------------------------------------

def polls_per_utc_hour(root: Path, first: datetime, last: datetime,
                       collector: str = VEHICLES_COLLECTOR) -> Counter:
    """Successful polls of one collector, by UTC hour (naive datetime)."""
    from angels.core.uptime import read_heartbeats   # noqa: PLC0415
    out: Counter = Counter()
    for rec in read_heartbeats(root, first, last, collector=collector):
        if rec.get("event") == "poll" and rec.get("ok", True):
            t = rec["_t"].replace(tzinfo=None, minute=0, second=0, microsecond=0)
            out[t] += 1
    return out


def slot_days(polls: Counter, std_offset_h: int) -> dict[tuple[int, bool], int]:
    """(local hour, weekday?) -> window days on which that hour was collected."""
    days: dict[tuple[int, bool], set] = defaultdict(set)
    for t_utc, n in polls.items():
        if n < MIN_POLLS_PER_HOUR:
            continue
        local = g4.local_time(t_utc.replace(tzinfo=timezone.utc).timestamp() + 1,
                              std_offset_h)
        if WINDOW_FIRST <= local.date() <= WINDOW_LAST:
            days[(local.hour, local.weekday() < 5)].add(local.date())
    return {(h, wd): len(days.get((h, wd), ())) for h in range(24) for wd in (True, False)}


def uptime_check(polls: Counter, offsets: Iterable[int]) -> dict[str, Any]:
    by_offset = {}
    for off in sorted(set(offsets)):
        sd = slot_days(polls, off)
        able = sum(1 for v in sd.values() if v >= MIN_BASELINE_DAYS)
        by_offset[str(off)] = {
            "slots_able": able, "slots": SLOTS, "share_able": round(able / SLOTS, 4),
            "days_by_slot": {f"{h:02d}-{'weekday' if wd else 'weekend'}": v
                             for (h, wd), v in sorted(sd.items())}}
    worst = min(v["share_able"] for v in by_offset.values())
    hours = sorted(polls)
    collected = sum(1 for n in polls.values() if n >= MIN_POLLS_PER_HOUR)
    return {
        "rule": (f"an hour is collected with >= {MIN_POLLS_PER_HOUR} ok polls of "
                 f"{VEHICLES_COLLECTOR}; a (local hour, day kind) slot can hold a "
                 f"baseline with >= {MIN_BASELINE_DAYS} collected window days; stop "
                 f"if under any feed offset fewer than half of {SLOTS} slots can"),
        "utc_hours_with_polls": len(hours), "utc_hours_collected": collected,
        "window_hours": len(window_days()) * 24,
        "by_std_offset_h": by_offset, "worst_share_able": worst,
        "stop": worst < 0.5,
    }


def border_offsets() -> list[int]:
    sel = json.loads(SELECTION.read_text(encoding="utf-8"))
    return [g4.FEED_STD_OFFSET_H[r["id"]] for r in sel["selected"]]


def run_uptime() -> dict[str, Any]:
    first = datetime.combine(WINDOW_FIRST - timedelta(days=1), datetime.min.time(),
                             tzinfo=timezone.utc)
    last = datetime.combine(WINDOW_LAST + timedelta(days=2), datetime.min.time(),
                            tzinfo=timezone.utc)
    return uptime_check(polls_per_utc_hour(COLLECTOR_ROOT, first, last), border_offsets())


# --------------------------------------------------------------------------
# regimes and reliability
# --------------------------------------------------------------------------

def _names(state_field: str) -> list[str]:
    return [s.strip().lower() for s in (state_field or "").split(",") if s.strip()]


def regimes(registry: dict[str, Any], fips_by_name: dict[str, str]
            ) -> tuple[dict[str, str], dict[str, list[str]]]:
    """FIPS -> open | keyed | none, and FIPS -> its keyless feeds."""
    keyless: dict[str, list[str]] = defaultdict(list)
    keyed: set[str] = set()
    for r in registry["selected"]:
        for n in _names(r.get("state", "")):
            if n in fips_by_name:
                keyless[fips_by_name[n]].append(r["feedName"])
    for r in registry["excluded"]:
        names = [fips_by_name[n] for n in _names(r.get("state", "")) if n in fips_by_name]
        if r.get("rule") == "needs a key":
            keyed.update(names)
        elif r.get("rule") == "url and registry disagree":
            for f in names:
                keyless[f].append(r["feedName"])
    out = {}
    for f in fips_by_name.values():
        out[f] = "open" if keyless.get(f) else "keyed" if f in keyed else "none"
    return out, {f: sorted(v) for f, v in keyless.items()}


def blind_shares(wzdx_root: Path, days: list[date]) -> dict[str, dict[str, Any]]:
    """Feed -> share of its window cycles whose outcome was not `ok`."""
    n: Counter = Counter()
    blind: Counter = Counter()
    for d in days:
        p = Path(wzdx_root) / f"attempts-{d.isoformat()}.jsonl"
        if not p.exists():
            continue
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            feed = rec.get("feed")
            if not feed:
                continue
            n[feed] += 1
            if rec.get("outcome") != "ok":
                blind[feed] += 1
    return {f: {"cycles": n[f], "blind": blind[f],
                "share": round(blind[f] / n[f], 4) if n[f] else 1.0} for f in n}


def unreliable_states(regime: dict[str, str], keyless: dict[str, list[str]],
                      blind: dict[str, dict[str, Any]]) -> dict[str, dict[str, float]]:
    out = {}
    for fips, r in regime.items():
        if r != "open":
            continue
        shares = {f: (blind[f]["share"] if f in blind else 1.0) for f in keyless[fips]}
        if shares and all(s > 0.5 for s in shares.values()):
            out[fips] = shares
    return out


# --------------------------------------------------------------------------
# geometry: states, lines, distances (EPSG:5070, metres)
# --------------------------------------------------------------------------

def projector():
    from pyproj import Transformer          # noqa: PLC0415
    t = Transformer.from_crs("EPSG:4326", "EPSG:5070", always_xy=True)

    def fwd(lon, lat):
        return t.transform(lon, lat)
    return t, fwd


def project_geom(geom, transformer):
    import shapely                          # noqa: PLC0415
    import numpy as np                      # noqa: PLC0415

    def f(xy):
        x, y = transformer.transform(xy[:, 0], xy[:, 1])
        return np.column_stack([x, y])
    return shapely.transform(geom, f)


def load_state_polygons(directory: Path, transformer) -> tuple[dict[str, Any], dict[str, str]]:
    """FIPS -> projected (Multi)Polygon, and lower-case name -> FIPS."""
    from shapely.geometry import shape      # noqa: PLC0415
    from shapely.ops import unary_union     # noqa: PLC0415
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("partial"):
        raise SystemExit("the boundary set is partial; refusing (select_border_feeds rule)")
    polys, names = {}, {}
    for fips, info in manifest["states"].items():
        gj = json.loads((directory / info["file"]).read_text(encoding="utf-8"))
        g = unary_union([shape(f["geometry"]) for f in gj["features"] if f.get("geometry")])
        polys[str(fips)] = project_geom(g.buffer(0), transformer)
        names[info["name"].lower()] = str(fips)
    return polys, names


def build_lines(polys: dict[str, Any], regime: dict[str, str],
                tol_m: float = LINE_TOL_M) -> dict[str, Any]:
    """'treatment' and 'control' line sets (projected MultiLineStrings), and
    the state pairs each holds."""
    from shapely.ops import unary_union     # noqa: PLC0415
    parts: dict[str, list] = {"treatment": [], "control": []}
    pairs: dict[str, list] = {"treatment": [], "control": []}
    codes = sorted(polys)
    for a in codes:
        if regime.get(a) != "open":
            continue
        for b in codes:
            if a == b or polys[a].distance(polys[b]) > tol_m:
                continue
            kind = "control" if regime.get(b) == "open" else "treatment"
            seg = polys[a].boundary.intersection(polys[b].buffer(tol_m))
            if seg.is_empty or seg.length == 0:
                continue
            parts[kind].append(seg)
            pairs[kind].append(f"{a}-{b}")
    return {k: (unary_union(v) if v else None) for k, v in parts.items()} | {"pairs": pairs}


def segment_tree(lines):
    """An STRtree over the line set's individual segments, for nearest
    distances in bulk."""
    import shapely                          # noqa: PLC0415
    from shapely import STRtree             # noqa: PLC0415
    if lines is None:
        return None
    pieces = [g for g in shapely.get_parts(lines) if g.length > 0]
    return STRtree(pieces)


def nearest_m(tree, xs, ys) -> list[float]:
    import numpy as np                      # noqa: PLC0415
    import shapely                          # noqa: PLC0415
    if tree is None:
        return [math.inf] * len(xs)
    pts = shapely.points(np.asarray(xs, dtype=float), np.asarray(ys, dtype=float))
    idx, dist = tree.query_nearest(pts, return_distance=True, all_matches=False)
    out = [math.inf] * len(xs)
    for i, d in zip(idx[0], dist):
        out[int(i)] = float(d)
    return out


def group_of(d_treat: float, d_ctrl: float) -> tuple[str | None, str | None, float]:
    """(kind, band, distance): the nearer line kind, its band, or Nones when
    beyond FAR_M of both."""
    kind, d = ("treatment", d_treat) if d_treat < d_ctrl else ("control", d_ctrl)
    if d < NEAR_M:
        return kind, "near", d
    if d < FAR_M:
        return kind, "far", d
    return None, None, d


# --------------------------------------------------------------------------
# time
# --------------------------------------------------------------------------

def utc_start(local_day: date, local_hour: int, std_offset_h: int) -> datetime:
    """The UTC instant a local hour starts, under G4's daylight rule."""
    local = datetime(local_day.year, local_day.month, local_day.day, local_hour)
    cand = local - timedelta(hours=std_offset_h)
    for c in (cand, cand - timedelta(hours=1)):
        if g4.local_time(c.replace(tzinfo=timezone.utc).timestamp(), std_offset_h) == local:
            return c.replace(tzinfo=timezone.utc)
    return cand.replace(tzinfo=timezone.utc)        # a skipped hour; never in this window


def parse_when(v: Any) -> datetime | None:
    if not isinstance(v, str) or not v.strip():
        return None
    s = v.strip().replace("Z", "+00:00")
    try:
        t = datetime.fromisoformat(s)
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


# --------------------------------------------------------------------------
# declarations: WZDx bodies as stored
# --------------------------------------------------------------------------

import re as _re
_BODY = _re.compile(r"^(?P<feed>.+)_(?P<ts>\d{8}T\d{6})_(?P<sha>[0-9a-f]+)\.json\.gz$")
INACTIVE_STATUS = {"completed", "cancelled"}


class Bodies:
    """One feed's stored bodies, oldest first, by the time each was fetched,
    with each body's lon/lat bounds read once and kept."""

    def __init__(self, items: list[tuple[datetime, Path]], loader) -> None:
        items = sorted(items)
        self.times = [t for t, _ in items]
        self.paths = [p for _, p in items]
        self._bounds: dict[int, tuple | None] = {}
        self._load = loader

    def latest_at(self, t: datetime) -> int | None:
        """Index of the latest body fetched at or before t."""
        import bisect                       # noqa: PLC0415
        i = bisect.bisect_right(self.times, t) - 1
        return i if i >= 0 else None

    def obj(self, j: int) -> Any:
        return self._load(self.paths[j])


def _gz_json(p: Path) -> Any:
    import gzip                             # noqa: PLC0415
    with gzip.open(p) as fh:
        return json.loads(fh.read())


def body_index(root: Path, loader=_gz_json) -> dict[str, Bodies]:
    """Feed -> its stored bodies."""
    out: dict[str, list] = defaultdict(list)
    for p in Path(root).glob("hour=*/*.json.gz"):
        m = _BODY.match(p.name)
        if not m:
            continue
        t = datetime.strptime(m["ts"], "%Y%m%dT%H%M%S").replace(tzinfo=timezone.utc)
        out[m["feed"]].append((t, p))
    return {f: Bodies(v, loader) for f, v in out.items()}


def events_of(obj: Any, feed: str, transformer) -> tuple[list[dict[str, Any]], int]:
    """Each feature as (projected geometry, start, end, status); and how many
    features had no usable geometry. Decision C's rolling end is read with
    fetch_wzdx's own test, without copying the feature."""
    import numpy as np                      # noqa: PLC0415
    import shapely                          # noqa: PLC0415
    from shapely.geometry import shape      # noqa: PLC0415
    import fetch_wzdx as fw                 # noqa: PLC0415
    rows, geoms, bad = [], [], 0
    for feat in (obj.get("features") or []) if isinstance(obj, dict) else []:
        if not isinstance(feat, dict):
            bad += 1
            continue
        props = feat.get("properties") or {}
        core = props.get("core_details") or {}
        try:
            geom = shape(feat.get("geometry"))
        except Exception:                   # noqa: BLE001 - a feature with no shape declares nowhere
            bad += 1
            continue
        if geom.is_empty:
            bad += 1
            continue
        end_raw = props.get("end_date")
        if feed in fw.ROLLING_END_DATE_FEEDS and fw.rolling_end(props):
            end_raw = "open-ended"
        status = props.get("event_status") or core.get("event_status") or ""
        geoms.append(geom)
        rows.append({"start": parse_when(props.get("start_date")),
                     "end": None if end_raw in (None, "", "open-ended") else parse_when(end_raw),
                     "status": str(status).strip().lower()})
    if geoms:
        def f(xy):
            x, y = transformer.transform(xy[:, 0], xy[:, 1])
            return np.column_stack([x, y])
        for r, g in zip(rows, shapely.transform(np.array(geoms, dtype=object), f)):
            r["geom"] = g
    return rows, bad


def active(ev: dict[str, Any], h0: datetime, h1: datetime) -> bool:
    """G5 'Active in that hour': started by the hour's end, not ended before
    its start, and not completed or cancelled."""
    if ev["status"] in INACTIVE_STATUS or ev["start"] is None or ev["start"] > h1:
        return False
    return ev["end"] is None or ev["end"] >= h0


FEED_AREA_KM = 50.0


def feed_areas(registry: dict[str, Any], polys: dict[str, Any],
               names: dict[str, str]) -> dict[str, Any]:
    """Feed -> where its events can be: its registry states, grown by
    FEED_AREA_KM. A feed with no state in the boundary set is absent here and
    is checked everywhere."""
    from shapely.ops import unary_union     # noqa: PLC0415
    out = {}
    for r in registry["selected"]:
        fips = [names[n] for n in _names(r.get("state", "")) if n in names and names[n] in polys]
        if fips:
            out[r["feedName"]] = unary_union([polys[f] for f in fips]).buffer(FEED_AREA_KM * 1000)
    return out


def feed_area_check(bodies: dict[str, Bodies], areas: dict[str, Any],
                    transformer) -> dict[str, dict[str, int]]:
    """Each feed's latest body: how many of its events lie outside the area
    its bodies are searched in. Non-zero would mean the filter missed some."""
    out = {}
    for feed, bl in sorted(bodies.items()):
        if feed not in areas or not bl.paths:
            continue
        evs, _ = events_of(bl.obj(len(bl.paths) - 1), feed, transformer)
        out[feed] = {"events": len(evs),
                     "outside": sum(1 for e in evs if not areas[feed].intersects(e["geom"]))}
    return out


def declared(anoms: list[dict[str, Any]], bodies: dict[str, Bodies], transformer,
             radii: Iterable[float], hour_shifts: Iterable[int] = (0,),
             areas: dict[str, Any] | None = None) -> dict[int, dict[float, list[bool]]]:
    """For each anomaly cell-hour (dicts with x, y and h0, the UTC start of
    its local hour) and each hour shift, whether some feed's latest body at
    the end of the (shifted) hour holds an event active in that hour within
    each radius of the cell centre. Any feed counts, whichever state
    published it. Each body is read once for every shift."""
    import numpy as np                      # noqa: PLC0415
    import shapely                          # noqa: PLC0415
    from shapely import STRtree             # noqa: PLC0415
    radii = sorted(radii)
    shifts = list(hour_shifts)
    rmax = radii[-1]
    hit = {s: {r: [False] * len(anoms) for r in radii} for s in shifts}
    if not anoms:
        return hit
    pts = shapely.points(np.array([a["x"] for a in anoms], dtype=float),
                         np.array([a["y"] for a in anoms], dtype=float))
    feeds_for: dict[str, Any] = {}
    for feed in bodies:
        area = (areas or {}).get(feed)
        feeds_for[feed] = np.ones(len(anoms), bool) if area is None else shapely.contains(area, pts)
    by_body: dict[tuple[str, int], list[tuple[int, int]]] = defaultdict(list)
    spans: dict[tuple[int, int], tuple[datetime, datetime]] = {}
    for i, a in enumerate(anoms):
        for s in shifts:
            h0 = a["h0"] + timedelta(hours=s)
            h1 = h0 + timedelta(hours=1)
            spans[(i, s)] = (h0, h1)
            for feed, bl in bodies.items():
                if not feeds_for[feed][i]:
                    continue
                j = bl.latest_at(h1)
                if j is not None:
                    by_body[(feed, j)].append((i, s))
    for (feed, j), members in sorted(by_body.items()):
        evs, _ = events_of(bodies[feed].obj(j), feed, transformer)
        if not evs:
            continue
        tree = STRtree([e["geom"] for e in evs])
        idx = [i for i, _ in members]
        pi, ei = tree.query(pts[idx], predicate="dwithin", distance=rmax)
        for p, e in zip(pi.tolist(), ei.tolist()):
            i, s = members[p]
            ev = evs[e]
            if not active(ev, *spans[(i, s)]):
                continue
            d = shapely.distance(pts[i], ev["geom"])
            for r in radii:
                if d <= r:
                    hit[s][r][i] = True
    return hit


# --------------------------------------------------------------------------
# speeds, the mask and anomalies (G4's rule, as registered)
# --------------------------------------------------------------------------

CELL_COLUMNS = ["cell_row", "cell_col", "lat", "lon", "local_date", "local_hour",
                "weekday", "n_pairs", "n_vehicles", "feeds", "median_mps"]


def day_files(speeds_dir: Path) -> list[Path]:
    first, last = WINDOW_FIRST.isoformat(), WINDOW_LAST.isoformat()
    return [p for p in sorted((Path(speeds_dir) / "cell-hours").glob("date=*.parquet"))
            if first <= p.stem.split("=", 1)[1] <= last]


def cell_days(speeds_dir: Path):
    """A factory: each call iterates the window's G4 cell-hours one local
    date at a time, so a month never sits in memory (G4 wrote them so)."""
    import pyarrow.parquet as pq            # noqa: PLC0415
    files = day_files(speeds_dir)

    def it():
        for p in files:
            yield pq.read_table(p, columns=CELL_COLUMNS).to_pylist()
    return it


def baseline_slots(rows: list[dict[str, Any]]) -> set[tuple]:
    """(row, col, local hour, weekday?) holding a baseline: >= MIN_BASELINE_DAYS
    days with >= MIN_PAIRS pairs from >= MIN_VEHICLES vehicles."""
    days: dict[tuple, set] = defaultdict(set)
    for r in rows:
        if r["n_pairs"] >= MIN_PAIRS and r["n_vehicles"] >= MIN_VEHICLES and r["median_mps"] is not None:
            days[(r["cell_row"], r["cell_col"], r["local_hour"], r["weekday"] < 5)].add(r["local_date"])
    return {k for k, v in days.items() if len(v) >= MIN_BASELINE_DAYS}


def slot_of(r: dict[str, Any]) -> tuple:
    return (r["cell_row"], r["cell_col"], r["local_hour"], r["weekday"] < 5)


def find_anomalies(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return g4.anomalies(rows, ratio=RATIO, min_pairs=MIN_PAIRS,
                        min_vehicles=MIN_VEHICLES, min_days=MIN_BASELINE_DAYS)


# --------------------------------------------------------------------------
# the statistic and its nulls
# --------------------------------------------------------------------------

def shares(items: Iterable[tuple[str, bool]]) -> dict[str, dict[str, Any]]:
    """items: (group, undeclared?) per anomaly cell-hour."""
    n: Counter = Counter()
    u: Counter = Counter()
    for g, und in items:
        if g in GROUPS:
            n[g] += 1
            u[g] += bool(und)
    return {g: {"anomalies": n[g], "undeclared": u[g],
                "share": (u[g] / n[g]) if n[g] else None} for g in GROUPS}


def did(sh: dict[str, dict[str, Any]]) -> float | None:
    s = {g: sh[g]["share"] for g in GROUPS}
    if any(v is None for v in s.values()):
        return None
    return (s["treatment_near"] - s["treatment_far"]) - (s["control_near"] - s["control_far"])


def scattered_null(groups: list[str], undeclared: list[bool], observed: float,
                   trials: int = SCATTER_TRIALS, seed: int = SEED) -> dict[str, Any]:
    rng = random.Random(seed)
    labels = list(undeclared)
    k = 1
    for _ in range(trials):
        rng.shuffle(labels)
        v = did(shares(zip(groups, labels)))
        if v is None or abs(v) >= abs(observed):
            k += 1
    return {"trials": trials, "seed": seed, "k": k, "of": trials + 1,
            "p": k / (trials + 1)}


def shift_null(cells: dict[tuple, tuple[float, float]], members: list[tuple[tuple, bool]],
               trees: dict[str, Any], observed: float,
               trials: int = SHIFT_TRIALS, seed: int = SEED) -> dict[str, Any]:
    """cells: cell -> projected (x, y) for every open-state cell holding an
    anomaly in the mask. members: (cell, undeclared?) per anomaly cell-hour."""
    rng = random.Random(seed)
    keys = sorted(cells)
    xs = [cells[c][0] for c in keys]
    ys = [cells[c][1] for c in keys]
    k, undefined, vectors = 1, 0, []
    for _ in range(trials):
        r = rng.uniform(SHIFT_KM[0], SHIFT_KM[1]) * 1000.0
        th = rng.uniform(0.0, 2 * math.pi)
        dx, dy = r * math.cos(th), r * math.sin(th)
        vectors.append((round(dx), round(dy)))
        mx = [x - dx for x in xs]
        my = [y - dy for y in ys]
        dt = nearest_m(trees["treatment"], mx, my)
        dc = nearest_m(trees["control"], mx, my)
        grp = {}
        for c, a, b in zip(keys, dt, dc):
            kind, band, _ = group_of(a, b)
            grp[c] = f"{kind}_{band}" if kind else None
        v = did(shares((grp[c], u) for c, u in members))
        if v is None:
            undefined += 1
            k += 1
        elif abs(v) >= abs(observed):
            k += 1
    return {"trials": trials, "seed": seed, "k": k, "of": trials + 1,
            "p": k / (trials + 1), "undefined_trials_counted_as_extreme": undefined,
            "shift_km": list(SHIFT_KM), "first_vectors_m": vectors[:5]}


# --------------------------------------------------------------------------
# the run
# --------------------------------------------------------------------------

def offset_of(feeds_csv: str) -> int:
    feeds = sorted(f for f in (feeds_csv or "").split(",") if f)
    for f in feeds:
        if f in g4.FEED_STD_OFFSET_H:
            return g4.FEED_STD_OFFSET_H[f]
    raise SystemExit(f"no UTC offset for any of {feeds_csv!r}")


def qualifies(r: dict[str, Any]) -> bool:
    return (r["n_pairs"] >= MIN_PAIRS and r["n_vehicles"] >= MIN_VEHICLES
            and r["median_mps"] is not None)


def analyse(days, *, polys, names, registry, bodies, blind,
            transformer) -> dict[str, Any]:
    """Everything after the uptime check, given its inputs. Kept apart from
    main so the tests can run it on a synthetic world."""
    import shapely                          # noqa: PLC0415
    import numpy as np                      # noqa: PLC0415
    from shapely import STRtree             # noqa: PLC0415

    regime, keyless = regimes(registry, names)
    unreliable = unreliable_states(regime, keyless, blind)
    lines = build_lines(polys, regime)
    trees = {k: segment_tree(lines[k]) for k in ("treatment", "control")}

    # -- pass 1: every cell with pairs, and the cell-hours that can count ---------
    cells: dict[tuple, dict[str, Any]] = {}
    rows: list[dict[str, Any]] = []
    for day in days():
        for r in day:
            c = (r["cell_row"], r["cell_col"])
            if c not in cells:
                cells[c] = {"lon": r["lon"], "lat": r["lat"]}
            if qualifies(r):
                # Slim and interned: a month of qualifying cell-hours is
                # millions of rows, and these are the only fields used.
                rows.append({"cell_row": r["cell_row"], "cell_col": r["cell_col"],
                             "local_date": sys.intern(r["local_date"]),
                             "local_hour": r["local_hour"], "weekday": r["weekday"],
                             "n_pairs": r["n_pairs"], "n_vehicles": r["n_vehicles"],
                             "median_mps": r["median_mps"],
                             "feeds": sys.intern(r["feeds"] or "")})
    keys = sorted(cells)
    xs, ys = transformer.transform([cells[c]["lon"] for c in keys],
                                   [cells[c]["lat"] for c in keys])
    for c, x, y in zip(keys, xs, ys):
        cells[c]["x"], cells[c]["y"] = float(x), float(y)
    state_tree = STRtree([polys[f] for f in sorted(polys)])
    fips_list = sorted(polys)
    pts = shapely.points(np.array([cells[c]["x"] for c in keys], dtype=float),
                         np.array([cells[c]["y"] for c in keys], dtype=float))
    pi, si = state_tree.query(pts, predicate="within")
    state_of = {}
    for p, s_ in sorted(zip(pi.tolist(), si.tolist())):
        state_of.setdefault(keys[p], fips_list[s_])
    dt = nearest_m(trees["treatment"], [cells[c]["x"] for c in keys], [cells[c]["y"] for c in keys])
    dc = nearest_m(trees["control"], [cells[c]["x"] for c in keys], [cells[c]["y"] for c in keys])
    for c, a, b in zip(keys, dt, dc):
        st = state_of.get(c)
        cells[c].update(state=st, regime=regime.get(st) if st else None, d_treat=a, d_ctrl=b)
        kind, band, d = group_of(a, b)
        cells[c]["group"] = f"{kind}_{band}" if (kind and regime.get(st) == "open") else None
        # The closed side of a treatment line, for context only.
        cells[c]["closed_band"] = (
            ("near" if a < NEAR_M else "far" if a < FAR_M else None)
            if st and regime.get(st) in ("keyed", "none") else None)

    # -- the mask; pass 2 counts every cell-hour against it ----------------------
    slots = baseline_slots(rows)
    n_window = n_mask = 0
    excluded: Counter = Counter()
    closed_mask: Counter = Counter()
    for day in days():
        for r in day:
            n_window += 1
            c = cells[(r["cell_row"], r["cell_col"])]
            if slot_of(r) in slots:
                n_mask += 1
                if c["closed_band"]:
                    closed_mask[c["closed_band"]] += 1
            else:
                excluded[c["group"] or ("no state" if not c["state"] else
                                        "closed side" if c["regime"] != "open"
                                        else "beyond 10 km")] += 1
    anoms = find_anomalies(rows)
    for a in anoms:
        c = cells[(a["cell_row"], a["cell_col"])]
        a.update(x=c["x"], y=c["y"], lon=c["lon"], lat=c["lat"], group=c["group"], state=c["state"], regime=c["regime"],
                 h0=utc_start(date.fromisoformat(a["local_date"]), a["local_hour"], offset_of(a["feeds"])))
    open_anoms = [a for a in anoms if a["regime"] == "open"]

    # -- stop condition 2: no control lines in the footprint ---------------------
    n_ctrl_cells = sum(1 for c in cells.values() if c["group"] and c["group"].startswith("control"))
    base = {
        "regime": regime, "keyless_feeds": keyless,
        "unreliable_open_states": unreliable,
        "line_pairs": lines["pairs"],
        "cells_with_pairs": len(cells),
        "cells_in_no_state": sum(1 for c in cells.values() if not c["state"]),
        "cell_hours_in_window": n_window, "cell_hours_in_mask": n_mask,
        "cell_hours_able_to_count": len(rows),
        "excluded_no_baseline_by_group": dict(excluded),
        "anomaly_cell_hours": len(anoms), "anomaly_cell_hours_open_side": len(open_anoms),
        "feed_area_check": feed_area_check(bodies, feed_areas(registry, polys, names), transformer),
    }
    grouped = [a for a in open_anoms if a["group"] in GROUPS]
    n_by_group = Counter(a["group"] for a in grouped)
    base["anomalies_by_group"] = {g: n_by_group[g] for g in GROUPS}
    stops = []
    if n_ctrl_cells == 0:
        stops.append("no control lines in the border feeds' footprint")
    small = [g for g in GROUPS if n_by_group[g] < MIN_GROUP]
    if small:
        stops.append(f"fewer than {MIN_GROUP} anomaly cell-hours in: {', '.join(small)}")
    if stops:
        return {**base, "stopped": stops, "verdict": "stopped: a negative methods result"}

    # -- declared or not, then the statistic --------------------------------------
    radii = (COVER_M, *COVER_SENSITIVITY_M)
    dec = declared(open_anoms, bodies, transformer, radii, hour_shifts=(0, -1, 1),
                   areas=feed_areas(registry, polys, names))
    d0, dm, dp = dec[0], dec[-1][COVER_M], dec[1][COVER_M]
    und = {r: [not v for v in d0[r]] for r in radii}
    und_pm1 = [not (a or b or c) for a, b, c in zip(d0[COVER_M], dm, dp)]
    G = [a["group"] for a in open_anoms]

    primary = shares(zip(G, und[COVER_M]))
    obs = did(primary)

    def did_where(keep, labels):
        return did(shares((g, u) for g, u, k in zip(G, labels, keep) if k))

    every = [True] * len(open_anoms)
    sens = {
        "cover_150m": did_where(every, und[150.0]),
        "cover_600m": did_where(every, und[600.0]),
        "one_hour_either_side": did_where(every, und_pm1),
        "drop_open_unreliable": did_where([a["state"] not in unreliable for a in open_anoms],
                                          und[COVER_M]),
        "weekday_only": did_where([a["weekday"] < 5 for a in open_anoms], und[COVER_M]),
        "treatment_near_minus_far": (primary["treatment_near"]["share"] - primary["treatment_far"]["share"]),
        "control_near_minus_far": (primary["control_near"]["share"] - primary["control_far"]["share"]),
    }
    in_groups = [i for i, g in enumerate(G) if g in GROUPS]
    scat = scattered_null([G[i] for i in in_groups], [und[COVER_M][i] for i in in_groups], obs,
                          trials=SCATTER_TRIALS, seed=SEED)
    open_cells = {(a["cell_row"], a["cell_col"]): (a["x"], a["y"]) for a in open_anoms}
    members = [((a["cell_row"], a["cell_col"]), u) for a, u in zip(open_anoms, und[COVER_M])]
    shift = shift_null(open_cells, members, trees, obs, trials=SHIFT_TRIALS, seed=SEED)

    robust_keys = ("cover_150m", "cover_600m", "one_hour_either_side")
    sign_holds = all(sens[k] is not None and sens[k] > 0 for k in robust_keys)
    support = obs > 0 and shift["p"] <= 0.05 and sign_holds
    verdict = ("support for H1 (associated, not attributed)" if support else
               "refuted: the difference is not positive" if obs <= 0 else
               "refuted: it does not survive the displaced-boundary null" if shift["p"] > 0.05 else
               "refuted: it reverses sign under a registered robustness check")

    # -- the closed side, context only --------------------------------------------
    closed = {}
    for band in ("near", "far"):
        na = sum(1 for a in anoms if cells[(a["cell_row"], a["cell_col"])]["closed_band"] == band)
        closed[band] = {"cell_hours_in_mask": closed_mask[band], "anomalies": na,
                        "rate": (na / closed_mask[band]) if closed_mask[band] else None}

    return {**base, "stopped": [], "groups": primary, "did": obs,
            "nulls": {"scattered": scat, "shift": shift},
            "sensitivity": sens, "sign_holds_under_registered_checks": sign_holds,
            "closed_side_context": closed, "verdict": verdict}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--uptime-only", action="store_true",
                    help="stop condition 3 alone, from the heartbeat log; writes nothing")
    ap.add_argument("--again", action="store_true",
                    help="run although an artefact exists (only after a crash)")
    args = ap.parse_args(argv)

    up = run_uptime()
    print(f"  uptime: worst share of slots able to hold a baseline "
          f"{up['worst_share_able']:.3f} (stop below 0.5)")
    if args.uptime_only:
        return 0
    try:
        import pyproj, shapely  # noqa: F401,E401,PLC0415
    except ImportError:
        print("  needs shapely and pyproj: .\\tasks.ps1 analysis")
        return 1
    done = sorted(EVENTS.glob("road-discrepancy-*.json"))
    if done and not args.again:
        print(f"  G6 has run: {done[-1].name}. It runs once; --again only after a crash.")
        return 1
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
    out = EVENTS / f"road-discrepancy-{stamp}.json"
    art: dict[str, Any] = {
        "_what": "G6: undeclared slowdowns at state lines, as G5 registered",
        "_registration": f"docs/phase-g-prereg.md at {REGISTRATION_COMMIT}",
        "_built_at_utc": stamp,
        "_window_local": [WINDOW_FIRST.isoformat(), WINDOW_LAST.isoformat()],
        "_rules": {"cell_deg": g4.CELL_DEG, "ratio": RATIO, "min_pairs": MIN_PAIRS,
                   "min_vehicles": MIN_VEHICLES, "min_baseline_days": MIN_BASELINE_DAYS,
                   "cover_m": COVER_M, "near_m": NEAR_M, "far_m": FAR_M,
                   "line_tol_m": LINE_TOL_M, "min_group": MIN_GROUP, "seed": SEED,
                   "scatter_trials": SCATTER_TRIALS, "shift_trials": SHIFT_TRIALS,
                   "shift_km": list(SHIFT_KM)},
        "_implementation_choices": __doc__.split("IMPLEMENTATION CHOICES")[1].strip(),
        "_inputs_sha256": {"wzdx_registry": sha256(REGISTRY),
                           "boundary_manifest": sha256(BOUNDARIES / "manifest.json"),
                           "border_feeds": sha256(SELECTION),
                           "speeds_report": sha256(SPEEDS / "report.json")},
        "uptime": up,
    }
    if up["stop"]:
        art["stopped"] = ["the collector's gaps leave most slots without a baseline"]
        art["verdict"] = "stopped: a negative methods result"
    else:
        transformer, _ = projector()
        polys, names = load_state_polygons(BOUNDARIES, transformer)
        registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
        files = day_files(SPEEDS)
        if len(files) != len(window_days()):
            print(f"  G4 cell-hours cover {len(files)} of {len(window_days())} window dates: "
                  f"run scripts/road_speeds.py --since 2026-10-27 --replace first")
            return 1
        bodies = body_index(WZDX)
        blind = blind_shares(WZDX, window_days())
        print(f"  {len(files)} G4 dates; {sum(len(b.times) for b in bodies.values()):,} "
              f"WZDx bodies from {len(bodies)} feeds")
        art.update(analyse(cell_days(SPEEDS), polys=polys, names=names, registry=registry,
                           bodies=bodies, blind=blind, transformer=transformer))
        art["blind_shares"] = blind
    EVENTS.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(art, indent=1, default=str), encoding="utf-8")
    print(f"  {art['verdict']}")
    if art.get("did") is not None:
        print(f"  DiD {art['did']:+.4f}; shift {art['nulls']['shift']['k']} of "
              f"{art['nulls']['shift']['of']}; scattered {art['nulls']['scattered']['k']} of "
              f"{art['nulls']['scattered']['of']}")
    print(f"  wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
