"""G6 on a synthetic world: three square states, one treatment line and one
control line, cells at known distances, and stored WZDx bodies made here.
No test reads the archive or the network."""

from __future__ import annotations

import json
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

pytest.importorskip("shapely")
pytest.importorskip("pyproj")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import road_discrepancy as rd  # noqa: E402
import road_speeds as g4  # noqa: E402

from shapely.geometry import box  # noqa: E402

UTC = timezone.utc
T, _ = rd.projector()
FEED = "mdb-1850"                      # an Eastern feed in G4's offset table


# -- pieces ------------------------------------------------------------------

def test_utc_start_follows_daylight_saving():
    assert rd.utc_start(date(2026, 10, 28), 8, -5) == datetime(2026, 10, 28, 12, tzinfo=UTC)
    assert rd.utc_start(date(2026, 11, 10), 8, -5) == datetime(2026, 11, 10, 13, tzinfo=UTC)
    assert rd.utc_start(date(2026, 11, 10), 8, -6) == datetime(2026, 11, 10, 14, tzinfo=UTC)


def ev(start="2026-11-01T00:00:00Z", end="2026-12-01T00:00:00Z", status=""):
    return {"start": rd.parse_when(start), "end": None if end in (None, "open-ended") else rd.parse_when(end),
            "status": status}


def test_active_follows_the_registered_rule():
    h0 = datetime(2026, 11, 10, 13, tzinfo=UTC); h1 = h0 + timedelta(hours=1)
    assert rd.active(ev(), h0, h1)
    assert rd.active(ev(start="2026-11-10T13:59:00Z"), h0, h1)          # starts in the hour
    assert not rd.active(ev(start="2026-11-10T14:01:00Z"), h0, h1)      # starts after it
    assert rd.active(ev(end="2026-11-10T13:00:00Z"), h0, h1)            # ends at its start
    assert not rd.active(ev(end="2026-11-10T12:59:00Z"), h0, h1)
    assert rd.active(ev(end=None), h0, h1) and rd.active(ev(end="open-ended"), h0, h1)
    assert not rd.active(ev(status="completed"), h0, h1)
    assert not rd.active(ev(status="cancelled"), h0, h1)
    assert not rd.active({"start": None, "end": None, "status": ""}, h0, h1)


def test_regimes_from_the_registry_lists():
    names = {"maryland": "24", "virginia": "51", "florida": "12", "new hampshire": "33",
             "vermont": "50", "maine": "23", "georgia": "13"}
    reg = {"selected": [{"feedName": "mdot", "state": "maryland"},
                        {"feedName": "necdot", "state": "New Hampshire, Vermont, Maine"},
                        {"feedName": "CivicLink_CrewCast", "state": "n/a"}],
           "excluded": [{"feedName": "vdot", "state": "virginia", "rule": "needs a key"},
                        {"feedName": "fldot", "state": "florida", "rule": "url and registry disagree"},
                        {"feedName": "michigandot", "state": "michigan", "rule": "inactive"}]}
    regime, keyless = rd.regimes(reg, names)
    assert regime == {"24": "open", "51": "keyed", "12": "open", "33": "open", "50": "open",
                      "23": "open", "13": "none"}
    assert keyless["12"] == ["fldot"]
    blind = {"mdot": {"share": 0.1}, "necdot": {"share": 0.9}}
    assert set(rd.unreliable_states(regime, keyless, blind)) == {"12", "33", "50", "23"}


def test_bands_and_ties():
    assert rd.group_of(1500, 9000) == ("treatment", "near", 1500)
    assert rd.group_of(9000, 2000) == ("control", "far", 2000)
    assert rd.group_of(3000, 3000)[0] == "control"
    assert rd.group_of(10000, 12000) == (None, None, 10000)


def test_did_arithmetic():
    items = ([("treatment_near", True)] * 3 + [("treatment_near", False)]
             + [("treatment_far", True)] * 1 + [("treatment_far", False)] * 3
             + [("control_near", True)] * 2 + [("control_near", False)] * 2
             + [("control_far", True)] * 2 + [("control_far", False)] * 2)
    assert rd.did(rd.shares(items)) == pytest.approx((0.75 - 0.25) - (0.5 - 0.5))
    assert rd.did(rd.shares([("treatment_near", True)])) is None


def test_uptime_check_counts_slots():
    polls = Counter()
    t = datetime(2026, 10, 28, 4)                     # 00:00 EDT
    while t < datetime(2026, 11, 26, 6):
        if t.hour != 21:                              # 17:00 EDT / 16:00 EST: never collected
            polls[t] = 120
        t += timedelta(hours=1)
    u = rd.uptime_check(polls, [-5])
    v = u["by_std_offset_h"]["-5"]
    assert not u["stop"] and v["slots_able"] in (44, 45, 46)
    assert rd.uptime_check(Counter(), [-5])["stop"]


# -- a synthetic world --------------------------------------------------------

def world():
    """A open (west), B keyed (east of A), C open (north of A)."""
    A, B, C = box(-80, 40, -79, 41), box(-79, 40, -78, 41), box(-80, 41, -79, 42)
    polys = {"01": rd.project_geom(A, T), "02": rd.project_geom(B, T), "03": rd.project_geom(C, T)}
    names = {"alpha": "01", "bravo": "02", "charlie": "03"}
    reg = {"selected": [{"feedName": "wa", "state": "alpha"}, {"feedName": "wc", "state": "charlie"}],
           "excluded": [{"feedName": "wb", "state": "bravo", "rule": "needs a key"}]}
    return polys, names, reg


def at(lon, lat):
    r, c = g4.cell_of(lat, lon)
    la, lo = g4.cell_centre(r, c)
    return r, c, la, lo


# Cell centres a known distance inside A from each line (1 deg lon ~ 84 km at 40.5 N).
SITES = {"treatment_near": (-79.012, 40.5), "treatment_far": (-79.07, 40.5),
         "control_near": (-79.5, 40.99), "control_far": (-79.5, 40.95)}


def rows_for(site, slow_days, n_days=10):
    r, c, la, lo = at(*SITES[site])
    out = []
    for i in range(n_days):
        d = date(2026, 11, 2) + timedelta(days=i)          # Mon 2 Nov onward
        if d.weekday() >= 5:
            continue
        out.append({"cell_row": r, "cell_col": c, "lat": la, "lon": lo,
                    "local_date": d.isoformat(), "local_hour": 8, "weekday": d.weekday(),
                    "n_pairs": 6, "n_vehicles": 2, "feeds": FEED,
                    "median_mps": 2.0 if i in slow_days else 10.0})
    return out


class FakeBodies(rd.Bodies):
    def __init__(self, bodies):                     # [(time, obj)]
        objs = {Path(f"b{i}"): o for i, (_, o) in enumerate(bodies)}
        super().__init__([(t, Path(f"b{i}")) for i, (t, _) in enumerate(bodies)], objs.__getitem__)


def wz_point(lon, lat, start="2026-10-01T00:00:00Z", end=None):
    return {"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {"start_date": start, "end_date": end, "core_details": {}}}


def run_world(monkeypatch, *, feature=None, body_time=datetime(2026, 10, 30, tzinfo=UTC),
              min_group=1, trials=20):
    monkeypatch.setattr(rd, "MIN_GROUP", min_group)
    monkeypatch.setattr(rd, "SCATTER_TRIALS", trials)
    monkeypatch.setattr(rd, "SHIFT_TRIALS", trials)
    polys, names, reg = world()
    rows = []
    # Two slow days each (2 Nov and 3 Nov), eight normal: a baseline of 10 m/s.
    for site in SITES:
        rows += rows_for(site, slow_days={0, 1}, n_days=14)
    feats = [feature] if feature else []
    bodies = {"wa": FakeBodies([(body_time, {"type": "FeatureCollection", "features": feats})])}
    return rd.analyse(lambda: [rows], polys=polys, names=names, registry=reg,
                      bodies=bodies, blind={}, transformer=T)


def test_the_world_groups_cells_and_finds_the_slow_days(monkeypatch):
    out = run_world(monkeypatch)
    assert out["regime"] == {"01": "open", "02": "keyed", "03": "open"}
    assert out["anomalies_by_group"] == {g: 2 for g in rd.GROUPS}
    assert out["stopped"] == []
    # Nothing declared anywhere: every share is 1, so the difference is 0.
    assert all(g["share"] == 1.0 for g in out["groups"].values()) and out["did"] == 0
    assert out["verdict"].startswith("refuted: the difference is not positive")
    assert 1 <= out["nulls"]["shift"]["k"] <= out["nulls"]["shift"]["of"] == 21


def test_a_declaration_near_the_control_line_moves_the_difference(monkeypatch):
    _, _, la, lo = at(*SITES["control_near"])
    out = run_world(monkeypatch, feature=wz_point(lo, la + 0.001))          # ~110 m away
    assert out["groups"]["control_near"]["share"] == 0.0
    assert out["did"] == pytest.approx(1.0)
    assert out["sensitivity"]["cover_150m"] == pytest.approx(1.0)


def test_coverage_radius_and_publication_time(monkeypatch):
    _, _, la, lo = at(*SITES["control_near"])
    out = run_world(monkeypatch, feature=wz_point(lo, la + 0.004))          # ~445 m away
    assert out["groups"]["control_near"]["share"] == 1.0                   # not within 300 m
    assert out["sensitivity"]["cover_600m"] == pytest.approx(1.0)          # within 600 m
    later = run_world(monkeypatch, feature=wz_point(lo, la + 0.001),
                      body_time=datetime(2026, 11, 20, tzinfo=UTC))         # stored after the hours
    assert later["groups"]["control_near"]["share"] == 1.0


def test_an_event_ended_before_the_hour_does_not_cover(monkeypatch):
    _, _, la, lo = at(*SITES["control_near"])
    out = run_world(monkeypatch, feature=wz_point(lo, la + 0.001, end="2026-11-01T00:00:00Z"))
    assert out["groups"]["control_near"]["share"] == 1.0


def test_a_small_group_stops_the_study_and_reports_counts_only(monkeypatch):
    out = run_world(monkeypatch, min_group=30)
    assert out["stopped"] and "fewer than 30" in out["stopped"][0]
    assert "did" not in out and "groups" not in out
    assert out["verdict"].startswith("stopped")


def test_no_vehicle_identifier_reaches_the_artefact(monkeypatch):
    text = json.dumps(run_world(monkeypatch), default=str)
    assert "vehicle_key" not in text


def test_the_study_runs_once(monkeypatch, tmp_path):
    monkeypatch.setattr(rd, "EVENTS", tmp_path)
    monkeypatch.setattr(rd, "run_uptime", lambda: {"worst_share_able": 1.0, "stop": False})
    (tmp_path / "road-discrepancy-2026-11-30T000000Z.json").write_text("{}")
    assert rd.main([]) == 1
