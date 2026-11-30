<div align="center">

# ANGELS

**Cooperative reporting versus independent sensing, at the boundaries where governance changes**

*angels* (n.): radar returns with no attributable source. Something is present;
the sensor cannot say what.

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![License: MIT](https://img.shields.io/badge/license-MIT-2ea44f)
![Tests](https://img.shields.io/badge/tests-1%2C642%20passing%2C%20offline-2ea44f)
![Analysis](https://img.shields.io/badge/analysis-complete-0b6bcb)
![Pre-registered](https://img.shields.io/badge/air%20%26%20land-pre--registered-6f42c1)

![Sea: no](https://img.shields.io/badge/sea-no-555)
![Air: refuted](https://img.shields.io/badge/air-refuted-555)
![Land: refuted](https://img.shields.io/badge/land-refuted-555)

A senior GIS capstone. Sentinel-1 radar, MLAT receivers and transit buses
are set against what ships, aircraft and road agencies say about
themselves, at the lines where the rules change.

[The question](#the-question) ·
[At a glance](#at-a-glance) ·
[Sea](#the-answer) ·
[Air](#the-air-domain-and-why-its-null-is-worth-more) ·
[Land](#land-whether-agencies-declare-their-disruption) ·
[How it checks itself](#how-this-project-checks-itself) ·
[Live platform](#the-live-platform) ·
[Reproduce](#reproducing-the-result) ·
[Quickstart](#quickstart)

<img src="docs/viewer-conus-sea.jpg" alt="The 2D viewer over US waters" width="88%">

</div>

## The question

Almost everything we know about the movement of ships and aircraft comes from
**cooperative reporting** — the platform announces its own position, and
everyone downstream treats that announcement as fact. None of these protocols
authenticate. Every one can be switched off, spoofed, or given someone else's
identity, and the infrastructure keeps believing it.

Against that sits **independent sensing**: instruments that observe whether or
not the target consents. Radar satellites see hulls. Ground receiver networks
triangulate a transmitter's real position regardless of what it claims.

The intelligence product is the **discrepancy**. What the sensor saw, minus
what the subject admitted.

> **Does non-cooperative behaviour concentrate at governance discontinuities?**
> Boundaries where enforcement authority changes create incentive gradients.
> The hypothesis is that platforms go dark disproportionately near them, and
> that distance-to-boundary predicts the rate.

## At a glance

Every domain asks the same question, the same way: what was **reported**,
what was **observed** without consent, and whether the gap between them
grows at a governance boundary, beyond what a boundary dropped in the
wrong place would produce.

| | 🌊 Sea | ✈️ Air | 🛣️ Land |
|---|---|---|---|
| **Self-declaration** | AIS position reports | ADS-B position reports | WZDx work zones, declared by the state agency |
| **Independent observation** | Sentinel-1 SAR, 12 passes, 2024 | MLAT and Mode S (adsb.fi) | transit vehicle speeds, 38 border feeds |
| **Boundary** | 3, 12 and 24 nm maritime limits (200 nm not testable here) | the ADS-B rule's 30 nm veil, below 10,000 ft | state lines where the neighbour stops publishing |
| **Design** | band counts in searched water, AIS-seen control | difference in differences, above 10,000 ft as control | difference in differences, open-open lines as control |
| **Decided by** | displaced-boundary null | displaced-boundary null | displaced-boundary null |
| **Result** | **No.** Any limit: shift *p* 0.38; 12 nm: 0.76 | **Refuted.** DiD −0.00142 at 33 days | **Refuted.** DiD +0.011, shift 370 of 401; sign flips at 150 m |
| **Pre-registered** | in part: the pooled test's limits, frozen in code | [`phase-f-prereg.md`](docs/phase-f-prereg.md) | [`phase-g-prereg.md`](docs/phase-g-prereg.md) |

```mermaid
flowchart LR
    R["Cooperative report<br/>AIS · ADS-B · WZDx"] --> D{"Discrepancy"}
    O["Independent observation<br/>SAR · MLAT · bus speeds"] --> D
    D --> M["Only where observation<br/>was possible: the mask"]
    M --> B["Distance to the<br/>governance boundary"]
    B --> S["Scattered null<br/>reported, does not decide"]
    B --> X["Displaced-boundary null<br/>decides"]
    X --> V["Verdict<br/>sea: no · air: no · land: no"]
```

**The answer is no in all three domains.** That is a measurement, not a
shrug. The same machinery detects a real, shift-robust concentration in the
sea control (reporting vessels at the 3 nm line). The air and land designs
compare a treatment with a control over the same instrument. Air and land
were registered in writing before any statistic existed. The sea analysis
says which of its choices came after a first look.

## The answer

### 🌊 Sea: Sentinel-1 against AIS

**No. And the control is what makes that a measurement rather than a shrug.**

Twelve Sentinel-1 passes (S1A, relative orbit 106, 2024-04-10 to 2024-12-30,
every 24 days) yield **1,107 unexplained returns**, of which **1,054** sit in
water where AIS reception is measured as *heard*. Counted per km² of
**searched water** and stratified by pass, they are **depleted** near
maritime limits, not concentrated — 0.24× expected within 1 nm of any line,
0.58× at 1–2 nm, against 1.44× out at 10–25 nm.

Two nulls are run against every limit. One scatters candidates
independently; the other **shifts the whole pattern** across the study area,
preserving its clustering. Only the second is informative, and it is the one
that matters here:

| limit | χ² | scattered *p* | **shift *p*** | corrected |
|---|---:|---:|---:|---:|
| any limit (12 + 24 + 200 nm) | 118.7 | .0005 | **0.3791** | 0.6683 |
| 12 nm territorial sea | 78.8 | .0005 | **0.7581** | 0.9352 |
| 24 nm contiguous zone | 205.5 | .0005 | **0.0499** | 0.0873 |
| 3 nm state seaward limit | 145.1 | .0005 | **0.8254** | 0.7232 |
| 200 nm EEZ | — | — | — | NOT TESTED |

The scattered null rejects every limit at its floor — **and so does the
AIS-reporting control**, which is by definition not hiding. A statistic that
flags reporting ships is measuring where ships are, not who is dark. Under
the shift null nothing survives, so the clustering explains the pattern and
the lines do not.

The one marginal case, **24 nm at 0.0499**, is not a finding: that is 20 of
401 shifts, so one more crossing makes it 0.0524; it fails the clutter
correction at 0.0873, exactly as predicted in writing before it was run; and
it is one of six correlated tests of the same detections.

### The 3 nm line inverts the pattern, and that is the result

![3 nm state seaward limit: the control concentrates, the candidates do not](docs/boundary-step-3nm.svg)

| 3 nm, obs/exp | 0–1 | 1–2 | 2–5 | 5–10 | 10–25 | >25 |
|---|---:|---:|---:|---:|---:|---:|
| candidates | 1.24 | 2.04 | 2.07 | 1.59 | 1.23 | 0.77 |
| AIS-seen control | 1.83 | 2.18 | 1.99 | 2.11 | 1.60 | 0.62 |

**The control survives the shift null and the candidates do not** —
*p* = 0.0100 against 0.8254, and 0.0125 against 0.7232 after the clutter
correction. Reporting vessels concentrate on the state line; unexplained
returns do not. That is the opposite of a hiding signal, and physically
unsurprising: 3 nm is where ports, channels, pilot boarding areas and
anchorages are, and those are thick with AIS-equipped commercial traffic.

It is also the most useful number here. A method that returns null
everywhere may simply be underpowered, and nothing inside a null can
distinguish the two. The same machinery, the same six bands and the same
searched-water denominator detect a real, shift-robust concentration in the
control — so the candidates' null is a **measured absence, not an absence of
power**, and that inference carries to the 12 and 24 nm nulls, which use the
same machinery.

![No step at the territorial sea line](docs/boundary-step-12nm.svg)

Both figures are generated by `scripts/plot_bands.py` from
`data/events/boundary-bands.json`. Marker area is proportional to detection
count, because a band holding four returns and a band holding five hundred
should not read alike.

<details>
<summary><b>Stated rather than buried: four caveats on the sea result</b></summary>

- The **200 nm EEZ** lies outside the study box, so every candidate falls in
  one catch-all band. `boundary_analysis.py` marks that limit set NOT TESTED
  and says why, instead of printing the *p* = 1.0000 it produces by
  construction. That is the absence of a test, not the absence of an effect.
- `"any limit"` pools the **12, 24 and 200 nm** lines — the composition it
  was pre-registered and first run with. The 3 nm line arrived afterwards and
  is reported on its own rather than folded into a pool whose *p*-value had
  already been read. The membership is frozen as `REGISTERED_ANY` in code and
  recorded in the artefact as `any_limit_composition`.
- Where there **is** a strong effect it is a **gradient, not a step**.
  Landward of both the 12 and 24 nm lines, candidates run about 5.9× expected
  against the control's 2.9×, robust to the clutter correction. But the
  discrimination sits in a catch-all bucket, the bands adjacent to the
  boundary show depletion rather than a step (0.18 and 0.49), and the control
  handles traffic density but not clutter density — which is what interior
  waters are full of.
- The near-line bands hold single-digit counts, so this bounds what was
  looked for rather than settling what is there.

</details>

**97 of the 147 chips have been read by a second human**, blind. The first
round (40 chips, simple random) gives Cohen's kappa **0.467**. The second
round found something sharper: on comparable chips the same reader's
agreement fell 26 points between sessions, so **within-reader stability is
poor and is a first-class limitation** — see
[`docs/reporting-defects.md`](docs/reporting-defects.md) and FINDINGS.

## The air domain, and why its null is worth more

> ✈️ **Refuted at 8 days and again at 33.** The 33-day difference is negative, so the first clause of the decision rule decides it.

Sea has both halves: AIS self-reports, Sentinel-1 observes without consent.
Land has both too, in its own way (see below). **Air was recorded for a week as
structurally incapable of the comparison** — until the probe that established
that was found to have been reading the wrong JSON key and answering
"0 aircraft" every time it ran. The retraction and the measurement that
overturned it are in
[`docs/aviation-asymmetry.md`](docs/aviation-asymmetry.md).

The maritime null has an escape hatch: **nothing obliges a vessel to report
differently at 12 or 24 nm**, so that test may simply have had no governance
to detect. Aviation closes it. Under **14 CFR 91.225(d)** ADS-B Out is
required within 30 nm of an appendix D airport from the surface to 10,000 ft
MSL, and at and above 10,000 ft everywhere in the 48 states. So below
10,000 ft the obligation *switches off* at that boundary, and above it the
obligation applies on both sides — a treatment and a control over the same
receivers, the same distance gradient and the same days.

**At eight days (2026-10-02),** the first run:

| | inside | outside | step |
|---|---:|---:|---:|
| below 10,000 ft — obligation changes | 0.00241 | 0.00206 | −0.00035 |
| at/above 10,000 ft — control | 0.00157 | 0.00102 | −0.00055 |
| **difference in differences** | | | **+0.00020** |

**Refuted.** A displaced boundary reproduces it — shift null **359 of 400,
p = 0.8978** — and both steps are negative anyway, so the positive difference
comes only from the control falling harder. Nothing concentrates outside the
veil. The day-collapsed sensitivity gives −0.00051.

The scattered null **also** failed to reject (1,608 of 2,000, p = 0.8041),
which was not predicted. Unlike the maritime band counts, this statistic is a
difference of differences, so scattering drives both steps toward zero and
the null is centred there — the observed value is smaller than random
assignment produces 80% of the time. A stronger statement of nullity than the
shift null alone.

Three things that keep this provisional, stated rather than buried: the
independent channel is **MLAT and Mode S only** — TIS-B is excluded because
its presence rises with cooperative density faster than MLAT's, so it
correlates with the denominator ([AMENDMENT 1](docs/phase-f-prereg.md)); the
coverage mask excludes **555 of 2,296 cells** with no evidence MLAT can see
them, which is the aviation unheard water; and the window is **eight days and
7,756 independent fixes**, which is thin. The collectors keep running.

### At 33 days (2026-10-27): the same verdict, on firmer ground

The pre-registration says the plan does not change when the window grows,
and it did not. Same script, same floor of 200, same seed. 2026-09-25 to
2026-10-27, **40,791 independent fixes** (5.3 times the first run) against
6.54 million cooperative ones.
[`data/events/air-bands-2026-10-27.json`](data/events/air-bands-2026-10-27.json).

| | inside | outside | step |
|---|---:|---:|---:|
| below 10,000 ft — obligation changes | 0.00359 | 0.00164 | −0.00195 |
| at/above 10,000 ft — control | 0.00163 | 0.00110 | −0.00053 |
| **difference in differences** | | | **−0.00142** |

**Refuted, now by the first clause of the decision rule.** Support needed a
positive difference that survived the shift null. At eight days the difference
was positive and a displaced boundary reproduced it. At 33 days it is
negative, so the shift null is not needed (it gives 246 of 400, p = 0.616).
The day-collapsed sensitivity agrees in sign: −0.00562.

What the extra data changed:

- **The mask** now holds 2,221 of 2,306 cells (96.3 per cent), up from 1,741
  of 2,296. Direct MLAT or Mode S evidence covers more ground, so track
  continuity is needed for 25 cells instead of 101.
- **The thinnest group grew tenfold.** Below 10,000 ft outside the veil there
  were 35 units; there are now 379.
- **Coverage is accounted for hour by hour.** 726 of 767 hours carry data.
  9 hours are real downtime. 29 are hours in which every poll was attempted
  and failed because the collecting laptop had no connection: it travels,
  and spends some of each day in a bag. 3 hours' polls landed in a
  neighbouring partition.

The direction is the opposite of the hypothesis. Below 10,000 ft, the
independent share is **higher inside** the veil, where the obligation
applies, than outside it. That is not evidence that obliged aircraft hide.
The likelier reading, **stated and not tested**, is receiver geometry. MLAT at
low altitude needs receivers close by, and receivers cluster around the metro
airports that define the veil. The above-10,000 ft control removes coverage
that does not depend on altitude. It cannot remove coverage that falls off
faster at low altitude, so a step that is purely about where the receivers
are survives the subtraction. Under random side assignment, 248 of 2,000 trials
give a difference at least this large in either direction (p = 0.124). That
is not significant, and its sign is the wrong one for the hypothesis anyway.

The eight-day artefact, `air-bands.json`, is kept as it was: it is what this
project said on 2026-10-02.

The analysis plan was committed before any statistic existed, with its prior
exposure declared, in
[`docs/phase-f-prereg.md`](docs/phase-f-prereg.md). Reproduce with
`python scripts/air_discrepancy.py --out data/events/air-bands-<date>.json`.
Name the output: the default path is the tracked eight-day result, and
re-running over a longer window answers a different question.

## Land: whether agencies declare their disruption

> 🛣️ **Refuted, run once on 2026-11-30.** The difference in differences is +0.011, and 370 of 401 displaced boundaries match or beat it.

On land, the party that cooperates or does not is the **agency**, and its
declaration is where it says the road is disrupted: WZDx work-zone feeds,
published keylessly by some states, behind a key by others, and by some not
at all. The independent observation is the transit fleets. Buses report
their own positions, and two consecutive fixes of one bus give a speed, so a
cell of road can be seen to slow down whether or not anyone declared it.

The obvious test is true by construction. Where a state publishes nothing,
every slowdown is undeclared by definition. So the registered test measures
the undeclared share **only where declarations are visible**. It asks
whether an agency that publishes declares less of its disruption near a
line where its neighbour stops publishing than near a line where its
neighbour publishes too.

It has the same shape as the air test: a treatment, a control and a
difference in differences. It is decided by the same displaced-boundary
null. The whole plan was written before any speed, slowdown or border
figure existed:
[`docs/phase-g-prereg.md`](docs/phase-g-prereg.md).

- **Window:** 2026-10-28 to 2026-11-25, 29 days, in each cell's local time.
- **Anomaly:** a cell-hour under half its own median at that hour on that
  kind of day, from at least 5 pairs and 2 vehicles, against at least 5 days
  of baseline.
- **Declared:** a work zone active in that hour, as published at the time,
  within 300 m.
- **Stop conditions:** fewer than 30 anomaly cell-hours in any group, or no
  control lines. Either is reported as a finding, not loosened.

G1 to G4 are the work-zone collector with its change ledger, the
border-feed selection, the vehicle collector, the observation mask and road
speeds. G6 (`scripts/road_discrepancy.py`) is the comparison. It was
committed before its one run, and every choice it makes where the
registration is silent is listed in it and copied into the result.

### The answer on land: no (G6, run once on 2026-11-30)

Stop condition 3 was checked first, from the collector's heartbeat log:
47 of the 48 (local hour, day kind) slots could hold a baseline, so the
study went ahead. 23.7 million cell-hours had speed pairs in the window,
and 8.06 million were in the mask. That gave 325,530 anomaly cell-hours,
104,594 of them in open states. No group fell under the floor of 30.

| group | anomaly cell-hours | undeclared | share |
|---|---:|---:|---:|
| treatment, near (0–2 km) | 7,979 | 7,133 | 0.894 |
| treatment, far (2–10 km) | 30,804 | 28,428 | 0.923 |
| control, near | 1,333 | 1,114 | 0.836 |
| control, far | 9,890 | 8,660 | 0.876 |

**The difference in differences is +0.011, and 370 of 401 displaced
boundaries match or exceed it (shift *p* = 0.92).** The scattered null gives
457 of 2,001. Near minus far is *negative* at both kinds of line (−0.029 at
treatment lines, −0.040 at control lines). Agencies that publish declare
slightly more of the slowdowns close to any state line than those 2 to
10 km away. They do so no less where the neighbour stops publishing.

H1 is refuted on two registered grounds. It fails the displaced-boundary
null, and its sign reverses when the covering distance is 150 m (−0.003).
The other sensitivity checks are reported and not promoted:

- 600 m: +0.115;
- one hour either side: +0.013;
- weekday only: +0.019;
- dropping the open but unreliable states: +0.064.

The unreliable states are New York, North Carolina and New Mexico, whose
feeds failed every poll in the window, and Maryland, whose feed failed 53%
of them.

In the three tiers the registration set:

- **Observed:** 84 to 92 per cent of the slowdowns in open states had no
  work zone declared within 300 m. That level is not a measure of
  non-cooperation. WZDx declares work zones, and most slowdowns are traffic,
  not roadworks. Only the change in the share across a line was ever tested.
- **Associated:** no. The difference is what displaced boundaries produce.
- **Attributed:** never asserted from this design, and here there is nothing
  to attribute.

On the closed side of treatment lines, the anomaly rate was 3.4 per cent of
cell-hours in the mask within 2 km and 3.8 per cent at 2 to 10 km. That is
context only. No agency is described here as required to publish WZDx;
those that do not are not taking part in a voluntary standard.

The result is `data/events/road-discrepancy-2026-11-30T181843Z.json`.

## How this project checks itself

**Fifty faults** found here share one shape: a routine reporting an
outcome its own execution did not entitle it to report, with nothing in the
output to say so. Almost none was an arithmetic error — the quantities
computed correctly. What failed was what the programs said about what they
had done.

One produced a published false finding, which was retracted rather than
deleted. One was a probe that answered "0 aircraft" every time it ran because
it read the wrong JSON key, and the *conclusion* it produced stood in the
plan for a week after the bug itself was fixed and written up — fixing an
instrument does not retract the readings it took. One was a `defaultdict` that
reported 122 aircraft while holding nothing, because key creation and value
insertion are separate steps. One was a dict comprehension that dropped a
dimension and flipped a result from refuted to not refuted, in the direction
of the hypothesis, on a control group of four. Two were committed inside the
script written to catch this class — one of them an hour after a comment in
that same file warned against it — which is the catalogue's own argument
holding up under the most awkward possible test. And one was a field called
`n_polls` that held a count of files: nothing computed wrongly, the whole
defect was the name, and it was published for three days understating the
quantity it claimed to report by a factor of 11.7. It was found by building a
second, independent record of the same quantity and putting the two side by
side.

And one was a credential guard that checked urls while the payload sat in a
body. Every endpoint this project probes is keyless, so the guard passed
everything, correctly, and a third party's public web page was saved verbatim
as a test fixture with their Google Maps key at line 292. GitHub found it the
next morning. It is the only fault in the catalogue that did harm outside
this repository rather than threatening a number, and it is the reason
section 8 of that document exists: fixing it meant rewriting four commits of
git history, which a methods note arguing that retractions stay in place is
obliged to declare rather than quietly perform.

The catalogue, the techniques that actually caught them, and the rules
adopted in response are in
[`docs/reporting-defects.md`](docs/reporting-defects.md). It is the most
reusable thing here, and the reason both headline results survived their own
inputs changing underneath them.

## The live platform

![The viewer, national sea box](docs/viewer-conus-sea.jpg)

Collectors run continuously as Windows scheduled tasks under the SYSTEM
account, so collection survives logoff and reboot:

| collector | feed | cadence |
|---|---|---|
| `air` | ADS-B via OpenSky, DC–Baltimore | 30 s poll |
| `conus` | ADS-B, continental US | 10 min poll |
| `air-indep` | MLAT and Mode S via adsb.fi, DC–Baltimore | 30 s poll |
| `sea` | AIS via aisstream, Chesapeake–Delaware | pushed, ~175 msg/min |
| `sea-conus` | AIS, US waters | pushed, ~1,850 msg/min |
| `roads-wzdx` | declared work zones, 25 keyless WZDx feeds | 10 min poll |
| `roads-vehicles` | transit positions, the 38 G2b border feeds | 30 s poll |

All three questions are answered. The sea collectors stopped on
2026-11-06 and the two road collectors on 2026-11-30, after the land window
closed. Only `air` and `conus` run, because they feed the viewers' aircraft
at no OpenSky cost.

Live AIS is written in **`ais.COLUMNS`**, the MarineCadastre bulk schema, so
everything the retrospective analysis does — clipping, the reception grid, the
matcher, the boundary analysis — runs on live-collected data unchanged.

There are two viewers on one API, and `.\app.ps1` serves both:

- **the 2D view** (`/`), MapLibre, built for the research;
- **the 3D view** (`/ops.html`), CesiumJS, after God's Eye View.

They have the same layers:

- **Cooperative:** aircraft, vessels, transit, intercity rail, DOT plows,
  declared work zones, and road events declared by four states' 511
  systems (IN, KS, MN, NE, through the CARS hub).
- **Observed:** Sentinel-1 unexplained returns, with the fixed structures
  removed from them, and a probe that answers "when did the radar last look
  here".
- **The state's own:** traffic cameras across the US, played from each
  publisher's servers.
- **Aggregate:** live road speeds.
- **Context:** satellites, and ALPR locations with their mapped direction.

Each viewer also has search (contacts and places), My location, archive
trails, the same symbols and the same cards. Every card separates what a contact broadcast
from what this project says about it, and says which kind of evidence it is.

![A vessel hover card](docs/viewer-hover-card.jpg)

`angels/core/uptime.py` records that each collector was awake and asking,
separately from what came back. An hour with nothing in it is either a quiet
sea or a stopped collector, and only a record written at the time can tell
them apart — the same distinction the searched-water denominator exists to
protect.

## Architecture

```
adapters/     the only domain-specific code
    |         translate a native feed into Tracks and Observations,
    v         and supply a PlausibilityModel
core/         written once, domain-blind
    |         gaps, kinematics, identity, matching, loiter, orbits, rendezvous
    v
analysis/     spatial statistics over the resulting events
```

One rule, enforced by `tests/test_architecture.py`: **`core` never imports
`adapters`.**

The other load-bearing idea lives in `core/models.py`: a `Report` and an
`Observation` are different types. Merge them and the architecture becomes
pointless.

## Data

| source | what | licence / access |
|---|---|---|
| Sentinel-1 GRD | radar imagery, 12 passes | Copernicus, free account |
| MarineCadastre AIS | bulk historical AIS | CC0 |
| aisstream.io | live AIS | free API key |
| OpenSky Network | ADS-B state vectors | free account, credit budget |
| NOAA Maritime Limits | 12 / 24 / 200 nm lines | public domain |
| adsb.fi | MLAT and Mode S positions | free, one request a second |
| WZDx feeds (25 states and cities) | declared work zones | keyless, public |
| GTFS-Realtime (Mobility Database) | transit vehicle positions | keyless; some keyed (viewer only) |
| Census TIGERweb | state boundaries | public domain |
| Maryland CHART, state DOT and 511 feeds | traffic cameras, counts | public; some free keys (viewer only) |
| TomTom | road speeds, place search | free key (viewer only) |
| CARS hub (Castle Rock Associates) | road events, IN KS MN NE | login by request (viewer only) |
| CelesTrak, OpenStreetMap | satellites, ALPR locations | public (viewer context) |

Credentials go in `.env` (see `.env.example`); it is gitignored and nothing in
the repo prints a credential value. Keys are applied on the server and never
reach a browser.

## Reproducing the result

The point of a capstone is that someone can check it, so the four small files
the conclusion rests on and the per-scene record of what was searched are in
version control — 118 files, about 2 MB in git. The 56 GB of Sentinel-1
scenes and the 3.2 GB of reference AIS are not, and never will be.

```powershell
.\tasks.ps1 dev                    # never a bare `pip` -- see below
.\tasks.ps1 ml
python scripts/fetch_limits.py     # the only thing that needs the network
make check                         # what can run here, and what each gap needs
make reproduce                     # run it
python scripts/reproduce.py --all  # and re-run the boundary nulls (slow)
```

`--all` is the one that matters. Every stochastic step is seeded —
`boundary_analysis.py` at 20240621, the sampler and the correction at
20260925 — so a correct re-run is **byte-identical**, and the script compares
every band, every limit and every p-value against the committed
`boundary-bands.json` rather than just reporting that it finished. Without
that comparison, "ran 4, failed 0" means the pipeline executed, not that
anything reproduced.

Output goes to `data/events/reproduce/`. Nothing committed is overwritten.

The air and land results are their own scripts:

```powershell
python scripts/air_discrepancy.py --out data/events/air-bands-<date>.json   # air: name the output
python scripts/road_speeds.py --since 2026-10-27 --replace                 # land, G4: speeds per cell-hour
python scripts/road_discrepancy.py --uptime-only                            # land: stop condition 3 alone
python scripts/road_discrepancy.py                                          # land, G6: refuses a second run
```

Land needs the archives its collectors wrote: about 3.9 GB of vehicle
positions and every stored WZDx body. Neither is in git. The committed
result, `data/events/road-discrepancy-2026-11-30T181843Z.json`, carries the
input hashes, every rule and the implementation choices made before the
run.

**It has been run.** 2026-09-25, on the development machine: **18m 20s** for
the boundary stage and 19m 13s for the pipeline, with **all eight limits
identical to the committed result** — every band, every chi-square, every
p-value, scattered and shift, control included. The other stages are seconds:
classifier 47 s, clutter correction 2.1 s, gate 1.4 s, dossiers 2.6 s.

**Install through `tasks.ps1`, not a bare `pip`.** On the development machine
the bare command `python` is ArcGIS Pro's conda root — a Python 3.14
free-threaded build with wheels for almost nothing. `_env.ps1` and
`scripts/_bootstrap.py` both resolve the right interpreter, but neither can
protect a hand-typed `pip install`, which on 2026-09-25 went to the ArcGIS
interpreter, failed to find a cp314t wheel for duckdb, tried to compile it
and stopped on a missing `nmake`. Every extra in `pyproject.toml` therefore
has a `tasks.ps1` target, and `tests/test_tasks_targets.py` keeps the two in
parity.

What a clone **cannot** regenerate, and the script says so per stage: the
image chips and the AIS-isolation pass in the dossiers (raw scenes and 3.2 GB
of parquet), and anything upstream of the detections themselves.

## Quickstart

Python ≥ 3.11.

```bash
pip install -e ".[dev]"
pytest -q                      # offline; the suite never touches the network
```

Windows, which is where the collectors run:

```powershell
.\tasks.ps1 dev
.\tasks.ps1 test
.\app.ps1                                  # API + both viewers: / and /ops.html
.\app.ps1 stop                             # closes the viewer; collection continues
```

<details>
<summary><b>Running the collectors properly (elevated PowerShell, SYSTEM tasks)</b></summary>

Collection cannot be backfilled — an hour you did not collect is gone — so it
runs permanently in the background, independently of the viewer. From an
**elevated** PowerShell:

```powershell
.\collector.ps1 install-all -AsSystem      # all four, as SYSTEM
.\collector.ps1 status                     # tasks, archives, live pollers
.\collector.ps1 logs -Aoi sea              # tail one
```

`-AsSystem` is the point: a logon task stops at logoff and does not start
after a reboot until someone signs in, and the SYSTEM account needs no stored
password. The tasks restart themselves, retry every 15 minutes if they are not
running, and keep going on battery. They cannot run while the machine is
asleep — nothing fixes that, but the heartbeat log records the gap.

Note that `status` from a non-elevated window cannot read a SYSTEM-owned
task or process. It reports that it is blind rather than reporting nothing.

</details>

## Tests

About 1,650 tests (1,642 passing, 2 skipped, offline), and three of them decide whether the rest mean anything:

- **`test_architecture.py`** fails the build if `core` imports `adapters`, or
  if an ingest script ships without a heartbeat.
- **`conftest.py`** blocks outbound sockets. It exists because a test once
  authenticated against Copernicus for real and reported DID NOT RAISE.
- **`conftest.py`** also redirects every generated-data path to a temp tree.
  It exists because the suite began reading the running collectors, and its
  result had quietly become a function of whether they were up.

### Running the tests

```powershell
.\tasks.ps1 test           # Windows
make check                 # elsewhere
```

**Not `python -m pytest`.** On a machine with ArcGIS Pro installed, `python`
is its bundled 3.14t, which has neither pytest nor this project — you get
`No module named pytest` and nothing is tested. Python prints that before any
file in this repository is read, so it cannot be caught from here, only
warned about. If pytest *is* present but the project is not, the root
`conftest.py` stops the run and names the interpreter rather than letting the
suite fail module by module as though the code were broken.

## Reading chips

The labelling and review surface is served by the API, not opened from disk:

```powershell
.\tasks.ps1 serve          # then open http://127.0.0.1:8000/label.html
```

Opening `web/label.html` from a `file://` URL leaves it blank — the browser
blocks the module script that fetches the chips — so the page now says so
instead of rendering nothing.

## Status

As of 2026-11-30:

| Phase | | |
|---|---|---|
| 0 | Core model, aviation ingest, archive, map | done |
| 1 | Detectors, searched-water coverage, SAR → AIS subtraction | done |
| 2 | Maritime adapter — the generality test | done |
| 3 | Boundary analysis over 12 passes | **done: no, see above** |
| 4 | Live multi-domain viewer, continuous collection | done |
| F | Air at the ADS-B obligation boundary | **done: refuted at 8 and 33 days** |
| G | Land: undeclared disruption at state lines | **done: refuted, run once 2026-11-30** |
| — | Two viewers, 2D and 3D, with the same layers, search and symbols | done |
| 6 | Inversion classifier, chronolocation | scoped, not built |

**Where the project stands.** All three answers are in, and all three are
no. The sea and air answers reproduce. Land was run once, on 2026-11-30, by
the rule registered on 2026-11-06, and is reported below as it fell. The
writing draws on FINDINGS and `docs/reporting-defects.md`.

## Scope

Targets are **platforms and institutions, never persons** — vessels, aircraft,
facilities, organisations, and aggregate spatial patterns. That boundary is
deliberate, and the reasoning is in [`docs/architecture.md`](docs/architecture.md).

It bites hardest in the air. An airliner or a state aircraft is an
institution; a private light aircraft with its transponder off is a person
with wings. That domain has since been built, and the distinction lives in
the code and in a pre-registration rather than in this paragraph: Phase F is
constrained to aggregates -- rates per cell per band -- and no aircraft is
named in any artefact it produces. That constraint was registered before the
result existed and has not been amended since.

It bites differently on the road. The land domain includes **every vehicle,
private cars among them, as counts.** A roadside sensor or a traffic-count
layer publishes a number of vehicles and a speed for a station and an
interval; there is no identity in that record, so the boundary holds by
construction rather than by policy. Maryland's traffic layer carries a
private-car count on 2,695 of its 8,773 segments and the all-vehicles total
on the rest. What the road domain does not do is individuate: no plate
reading, and no re-identification of a private vehicle across frames or
cameras into a movement history. Institutional vehicles are treated
differently on purpose -- a bus carries a route number and is meant to be
identified.

### Viewer-only exception

<details>
<summary><b>What the viewers show that the analysis never uses, and the rules that keep it that way (amended 2026-10-28, extended to both viewers 2026-11-06)</b></summary>

Both viewers (`web/index.html` and `web/ops.html`) show things the rest of
the project does not:

- **every aircraft in the OpenSky feed**, private light aircraft included,
  by its broadcast call sign;
- **the mapped locations of licence-plate (ALPR) cameras** across the US,
  from OpenStreetMap;
- **traffic cameras across the US**, from state DOT and 511 feeds (some
  behind free developer keys);
- **every vehicle fleet that publishes its own positions**: transit from
  every US GTFS-Realtime feed in the registry (keyed ones when a key is in
  `.env`), intercity trains (Amtrak, VIA, Brightline), and state DOT
  snowplows;
- **live road speeds** on every road, from TomTom's traffic-flow layer;
- **road events** (incidents, closures, roadwork, restrictions, surface
  and weather) declared by Indiana, Kansas, Minnesota and Nebraska,
  read from the CARS hub with a login Castle Rock Associates issued on
  request (added 2026-11-07).

Private cars are not on this list, and the exception does not extend to
them. A private car does not broadcast its position as an aircraft or a
ship does, and following one would be exactly the individuation the
paragraph above rules out. Road speeds are how the whole road network is
shown instead: an aggregate per segment, with no vehicle in it.

All of it is shown because a reader orienting on the map is better served
by the whole picture than by one with holes cut in it. All of it is
already public: a transponder broadcast is the aircraft's own, an OSM node
is a volunteer's mapped fact, and a DOT camera or a bus position is
published by the agency for anyone to see.

The exception is for the viewer's display and nothing else. It does not
widen any analysis:

- No artefact names a person or a private aircraft. The Phase F
  pre-registration and its aggregate-only constraint are unchanged.
- The ALPR layer shows where a camera is mapped, never what it read. The
  US list is fetched once a day and kept in one overwritten cache file
  (`data/interim/context/alpr-us.json`, untracked). No ANGELS script reads
  it.
- Traffic cameras are shown as locations. A camera's picture is played
  from its publisher, in the browser, while its card is open; no frame is
  recorded, stored or re-served. The one exception is TxDOT, whose frames
  the API decodes in memory because TxDOT sends them as base64 in JSON.
- National transit is polled by the API only while the 3D view asks, and
  the last poll is held in memory. The land question's evidence stays the
  38 border feeds the research collector archives (G2b). Nothing from the
  national layer enters it.
- Road events from the CARS hub are held in memory for five minutes and
  never archived. Their operator comments, which the hub marks as not for
  the public, are never read. They are not part of Phase G: the registered
  test takes each state's regime from the WZDx registry as committed at
  registration, and its declared set from the WZDx feeds alone. The hub
  login is sent over https to the hub hosts only (and, for Kansas, to
  KanDrive's kscars.kandrive.gov, where its hub redirects). Iowa's hub
  redirects to the DOT's home page and is a named gap.
- The viewers keep nothing. No track, trail, search or click is written to
  disk, and the trail behind a followed contact is gone when the tab is
  closed.
- **Search** sends only the typed text and the centre of the map to
  `/geo/search`, which asks TomTom (or OpenStreetMap's Nominatim, without a
  key) for places. Contacts are matched in the page.
- **My location** is the browser's own, after it asks. It is drawn and sent
  nowhere: no request carries it.
- Both run on localhost. Before either is deployed publicly, the terms of
  every picture source (Maryland CHART first) must be read.
- The context layers (satellites, ALPR) are labelled "context, not
  evidence" in every payload.
- Every key these layers use is read from `.env` by the API and added on
  the server. None is ever sent to the browser.

On 2026-11-06 the 2D view gained the same national layers, so the
exception now covers both viewers. Nothing else in it changed.

</details>

## License

MIT. See [`LICENSE`](LICENSE).
