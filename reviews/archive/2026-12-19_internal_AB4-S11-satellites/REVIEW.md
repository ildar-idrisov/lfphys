# Review R-a (AB4-a, S11): the engine step E-SAT (Newton's cannon, NASA/JPL data) and the world `s11_satellites`

**Status: awaiting processing.** Internal review (a subagent that wrote none of the reviewed code), begun
2026-12-19, delivered 2026-12-20. Rules: `../README.md` («Rules for reviewers»). Not processed, not archived by the reviewer; no `RESPONSE.md`.

## Scope (only what is new, owner 2026-11-28)

New or changed against commit 6f39e5a (a pristine `git archive 6f39e5a`, compared with `diff -rq` and `diff -u` per
file):

* E-SAT: `lfphys/lfphys/theories/approx/newton.py` (the launch code added after `integrate_body_regularized`, the module
  docstring and `ABOUT`), `lfphys/lfphys/core/data.py` (the `ABOUT` sentence, the DATASETS entries `earth_moon_nasa`,
  `galilean_moons_jpl`, the section «Earth, Moon, Jupiter»), `lfphys/lfphys/codes.py`, `lfphys/tests/test_codes.py`,
  `lfphys/lfphys/locales/ru.json` (the new and replaced entries), `lfphys/tests/test_newton_launch.py`;
* W11: `visualizations/s11_satellites/` (every file), the `related` lines of `u34_orbits/viz.py` and
  `p01_gravity/viz.py`, `visualizations/planned.json`, `player/assets/news.json`, `tests/test_checkpoint.py`,
  `tests/test_site_registry.py`, `docs/images/posters.json`, `docs/images/s11_satellites.jpg`, the generated
  `README.md` / `README.ru.md` lines; `.github/workflows/pages.yml` (unchanged) only for whether s11's tests run in CI.

Against the AB4 design (`lfphys/sources/explore_AB4_2026-12-19_design.md` §0, §1, §2.1 «Satellites», §2.4, §5–§9 and the
integrator's paragraph after §9; read in the working tree, it is not in the snapshot), `AGENTS.md` §1, §3,
`lfphys/LAYERS.md` and `reviews/README.md`. The builders' notes (`final.md` of E-SAT and W11, outside the repository)
were read only after the checks below had formed this review's view. sha256 of every reviewed file:
`reviewed_files.sha256` (re-checked at delivery: unchanged).

## Environment

* Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`), `--cpus 2 --cpuset-cpus 4-5`, `--memory 4g`, containers
  `lf-ab4-ra1-*`, the snapshot mounted read-only at `/lf`; mutants on a copy of the snapshot without `reviews/` (the
  driver refuses a root that holds `reviews/`). Each container ran one step under 4 GB; the six full-sweep mutants
  ran under the host's heavy-run lock and gate; the world's tests without a build (2 min 22 s) and five single quick
  mutants (2 min 14 s – 2 min 40 s while the host's load was ~20) ran a little over 2 min without the lock, which is
  recorded here as a lapse of the host's rule.
* The build: W11's private full build of the world (2 recordings, 4 atlases, 172 points), **read, not rebuilt**; its
  `index.json` names the code hash `9e98533012f9`, the snapshot's own `registry.code_hash("s11_satellites")`
  (`out/read_build.txt`), so it is the build of the reviewed code. Mounted read-only at `/rec`.
* Sources downloaded for this review (generic client name, no e-mail or personal identifier, kept outside the
  repository): NASA's Earth, Moon, Jupiter and Jovian satellite fact sheets; JPL's astrodynamic parameters, satellite
  physical parameters and satellite mean elements. Their sha256 prefixes equal those quoted in `core/data.py`
  (1b06e3ec31249d06, a468979dfb4179e3, 9ac7835ae5387261, e4c85ba5032167dc, 168f48b94ae3a65f, 9a9c004d950923ea,
  52c7f383c284bc93). The curriculum PDFs (FRP OOO 7–9 and SOO 10–11 of 2025, AP Physics 1 CED, AQA 7407/7408) are the
  design's downloads with the sha256 prefixes of its `sources_checked.txt` (80047c7ae0fe2a3e, cf07842f1c6784a9,
  c994fc72062e1138, 32a556da85fa0928); their text was grepped for the READMEs' quotations.

| script | output | what |
|---|---|---|
| `scripts/indep_cannon.py` | `out/indep_cannon.txt` | independent methods (nothing of `newton` or `flight` used to compute): (1) the constants typed from the sources against the repository's; (2) 210 generic launches (random latitude, azimuth, elevation, height, speed, ω ∈ {0, Ω_E, 3·10⁻⁴}) by Radau in the **inertial** frame against `newton.launch`; (3) every Explore and Lab-1 shot by classical Kepler (E, H, true anomaly) against `Flight`; (4) every README / caption / Lab number by classical Kepler; (5) edge cases; (6) grazing landings against Kepler's equation in mpmath; (7) JPL's «P» column |
| `scripts/world_live_edges.py` | `out/world_live_edges.txt` | the world's live set-ups outside the atlases' grids (height 0, a few metres, the GEO tower east/west, 100 000 km, 20 km/s) with every check's state; the landing checks on low grazing shots |
| `scripts/read_build.py` | `out/read_build.txt` | the build: sizes, every point's checks (largest value per check, failures), Lab readings and fits, the recordings' events |
| `scripts/mutants.py` | `out/mutants.txt` | 36 mutants of E-SAT's and W11's code, one at a time, on a copy; KILLED / SURVIVED (the six with the full world tests under `flock …/ex4/heavy.lock` with the gate: MemAvailable ≥ 20 GB, load < 10, I/O full avg60 < 20) |
| `pytest` | `out/tests_engine.txt`, `out/tests_world_built.txt`, `out/tests_world_nobuild.txt` | `lfphys/tests/test_newton_launch.py`, `test_codes.py`, `test_layers.py`; the world's tests with `LFVIZ_S11_ATLAS` (the build) and without (the latter on the mutation copy before any mutant, byte-identical to the snapshot's code) |

## Summary

| # | severity | where | finding |
|---|---|---|---|
| S11-1 | error | `s11_satellites/engine/flight.py:320-329` (`air_estimate`: `v = self.vn0`), `viz.py:308-325` (check `air`); README EN/RU §1 | the cannon-in-air estimate uses the ball's speed **about the Earth's centre**, not its speed **through the air**, which turns with the ground: the recorded `equator` Watch shows 5100 g (east 7.6 km/s) and 3990 g (west 7.6 km/s) where the air-relative 7.6 km/s gives 4526 g for both, and **741 g for the ball let go at rest on the 35 786 km tower**; the 96 equatorial Explore points are off by (v_inertial/v_ground)², a pole shot at 0 km/s prints «half its speed in 4.6·10¹⁶ s»; the README says «at the set-up's speed» (relative to the ground); the drag itself is computed in the world, not by the engine's drag model |
| S11-2 | should-fix | `theories/approx/newton.py:521-522` (`conic_flight`: `vr1 = -sqrt(v1² − (h/R)²)`) | the «exact» closed form loses precision on grazing landings: the impact radial speed comes from a difference of two numbers of order v²; at 1 m height and (1 − 10⁻⁵)·v_c the flight time is off by 3.0·10⁻⁶ (0.30 ms), the landing point by 2.4 m; at (1 − 10⁻⁶) by 1.1·10⁻⁴ and 276 m; at (1 − 10⁻⁷) by 4.5·10⁻⁴ and 3.9 km (against Kepler's equation in 40 digits); no test covers it |
| S11-3 | should-fix | `newton.integrate_launch` (event `hit`, `newton.py:698-701`), `viz.py:342-370` `_end_checks` (`TOL_LAND_T`, `TOL_LAND_DEG`), schema `height_km` min 0 | valid live set-ups end with a failed check ✗: from height 0 faster than circular the conic is a grazing orbit, but DOP853 stops at r = R (`second` ✗ at 7.9054 km/s: miss 1.7·10⁻⁴; at 11.0 km/s: 4.8·10⁻⁶; passes at 8.0 by chance); low grazing landings fail `land_t` / `land_at` (11 `land_t` and 8 `land_at` failures among 24 low landing shots, all at 1–100 m) because the event time's error δr/|v_r| is not in the fixed 10⁻⁷ |
| S11-4 | should-fix | `web/view.js:356` (`drawPath(…, { ground: true })`) against `drawMountain` / `drawBody` | the overlay «the path seen from the turning ground» is drawn in the ground frame's **t = 0** orientation, while the mountain and the ground's marks are turned by ωt: at the «over the mountain again» moment of the `equator` east shot (5754 s) the dashed path ends at the top of the drawing and the mountain and the ball 24.0° east of it; the GEO tower's dashed path stays at the top while the tower goes round |
| S11-5 | should-fix | `newton.launch_state` (`newton.py:381-383`), `lfphys/tests/test_newton_launch.py` | the second method shares the launch geometry: mutants E1 (north flipped) and E14 (the launch point mirrored to the other hemisphere) survive the engine's and the world's tests; nothing checks a direction absolutely (this review's inertial Radau and an absolute check show the code is right now) |
| S11-6 | should-fix | README EN §4 (lines 123–124), RU §4 (127–128); `viz.py:392-393` (note of check `published`, Jupiter) | Jupiter's flattening is not among the README's idealisations, and the Galilean moons' +0.005 … +0.043 % are put on «no Sun and no other moon»; computed: J₂ to first order takes Io +0.0435 → +0.0117 %, Europa +0.0238 → +0.0113, Ganymede +0.0047 → −0.0002, Callisto +0.0068 → +0.0052 %, the rest within the printed a's rounding (±0.0178, ±0.0112, ±0.0070, ±0.0040 %); the drawer's «the moons' pulls on each other … make the rest» is not shown (a hypothesis) |
| S11-7 | should-fix | `viz.py:775-777` (`lab_reference`, `kepler_d`), shown in Lab work's «Computed for this bench» | «each moon's own mass shortens its period by 13–39 millionths, below the clock's division»: the division 0.0001 d is 56, 28, 14 and 6 millionths of the four periods; Ganymede's 39 ppm (2.8·10⁻⁴ d) and Callisto's 28 ppm (4.7·10⁻⁴ d) are 2.8 and 4.7 divisions |
| S11-8 | should-fix | `.github/workflows/pages.yml` (job `viz-tests` shards; the record job's `-k built` step) | s11's tests run nowhere in CI: no shard has the prefix `s1`, and the built step names only r01 and r14, so the captions' and the built atlases' tests (7 of 21) never run (W11 noted the shard for the integrator; not in the snapshot) |
| S11-9 | nit | README EN/RU §1, §3, §4; `viz.py:68-69` | stale or mistyped numbers: «0.0076419» (the readings' fit and 4π²/GM_E are 0.0076422), «27.511» (27.5118 → 27.512), the Moon's «−0.135 %» (the world's 27.2846 d is −0.136 %, as its drawer shows; −0.135 % is the design's with NASA's GM), «≤ 3.3·10⁻⁸, the 5.6-day ellipse» (build 3.52·10⁻⁸ at the 5.41-day e = 0.95 ellipse), «energy ≤ 1.5·10⁻¹³» (build 2.15·10⁻¹³) |
| S11-10 | nit | `viz.py:849` (teaser), root READMEs' card | «At 7.9 km/s the cannonball falls round the Earth and never lands.» holds only from the 8.848 km mountain at the pole (0.11 m/s above v_c there); fired west it lands, and from the ground (v_c 7905.4 m/s at R) it does not fly — the world's own way (2) |
| S11-11 | nit | `viz.py:581`; README EN §1 (line 54), RU (56); test docstrings | references to files outside the repository: «esat/scratch/cannon_table.txt», «E-SAT's finding (1)/(2)» (the builders' notes) |
| S11-12 | nit | `core/data.py:4459-4463` | «The P column is the anomalistic period» reads the whole column, but the Moon's row of the same table, kept in `MEAN_ELEMENTS_JPL`, has P = 27.322 d, the sidereal month (anomalistic 27.5546 d from JPL's own Papsis and Pnode): the reading holds for the JUP365 rows; «−(1/Papsis + 1/Pnode) for Io» uses Io's printed Pnode 0.000 |
| S11-13 | nit | `core/data.py` DATASETS `checked` («every value quoted (lfphys/tests/test_newton_launch.py)») | the tests assert a part of the values: mutants D2, D3, D4, D6 (Io's inclination, the Moon's perigee, Callisto's ω, the Earth's polar gravity) survive; every value matches its page today (this review: 0 mismatches) |
| S11-14 | nit | `viz.py:286-296` (check `frame`) | the check compares `launch_state`'s ω(R + h)cos φ with the same expression: it can catch only a typo |
| S11-15 | nit | `newton.py:89-91` (`ABOUT["validity"]`) and its RU | «a real cannonball at orbital speed … would lose half its speed within a second» is the world's estimate (C_d assumed), stated as a fact |
| S11-16 | nit | README EN §4 (line 125), RU (129) | «the ISS's 51.6°, Hubble's 28.5° inclination» without a source |
| S11-17 | nit | README RU line 77 | «(место и скорость, спутник)» drops EN's «the moon» |

**Counts: 1 error, 7 should-fix, 9 nits.**

## Verified (no finding)

Status per item as `AGENTS.md` §3.11.

* [useful] **The data**: every value of `EARTH_NASA`, `MOON_NASA`, `JPL_ASTRO`, `SATELLITE_GM_JPL`, `PLANET_GM_JPL`,
  `MEAN_ELEMENTS_JPL`, `JUPITER_NASA`, `GALILEAN_NASA` read against the downloaded pages (page text extracted here):
  0 mismatches; every «…» quotation of the data comments found in the pages (the sheets' «106» etc. as printed); the
  «Last Updated» dates and the sha256 prefixes as quoted.
* [useful] **The engine's launch against an independent method** (`out/indep_cannon.txt` §2): 210 launches, 15 refused
  as `newton.no_flight` (correctly: downward from the ground or horizontal below circular), 195 compared, 0 kind
  mismatches, 177 landings: flight time within 4.7·10⁻¹¹, landing latitude 1.2·10⁻¹⁰°, longitude·cos φ 1.1·10⁻⁹°, the
  eastward angle 2.0·10⁻¹¹ rad, impact speed 4·10⁻¹², impact angle 2·10⁻⁸ rad (Radau, inertial frame, ω·z × r added
  by this review's own construction). The rotating Earth, the frame change and the Coriolis / centrifugal second
  method are right.
* [useful] **The world's 164 horizontal shots by classical Kepler** (§3): the kind of all 144 Explore and 20 Lab-1
  points agrees; arcs within 8·10⁻¹⁴ rad, landing times 5·10⁻¹³, ground ranges 5·10⁻⁷ m, periods 3·10⁻¹⁵, apoapses
  5·10⁻¹⁵, «over the mountain again» 9·10⁻¹¹, the far time 4·10⁻¹⁰, play speeds ×5.32 (a 42.5 s drop) to ×63 160 (the
  5.848-day ellipse from the GEO tower at the pole, 4 km/s) — the README's «×5 … ×63 000 for a 5.8-day ellipse».
* [useful] **The README's and captions' numbers** (§4), all reproduced: 197.27 km after 49.34 s; 642.51 km; 2102.05 km;
  7.9 km/s one turn 84.669 min, highest point 9.211 km; 9 km/s highest 5428.98 km, 143.92 min; 11.2 km/s v∞ 789.65 m/s,
  escape 11.1721 km/s; the ground at the mountain's top 465.746 m/s; east 7.6 km/s → 8.0657 km/s, orbit; west →
  7.1343 km/s, lands 752.91 km; the GEO tower: 3074.66 m/s, T 23.9344 h, the ball within 1.299 km of the tower's top over
  the turn, e 2.45·10⁻⁶, the tower 0.034 km below the synchronous radius (by ω; 0.031 by JPL's day); its fall at the
  pole 4.120 h; thresholds relative to the ground circular 7.4341 / 7.8999 / 8.3656 km/s and escape 10.7064 / 11.1721 /
  11.6379 km/s (east / pole / west); the outcome table per site; Lab 1: 4π²/GM = 27.5118, the mountain clock +17.98 %
  (each T² +11.57 … +21.13 %), r_far³ −67.49 % (pole); Lab 2: ISS-like 92.970 min, 7.6573 km/s; Hubble-like 95.236
  min; GEO 23.93444 h; the Moon 27.28461 d, its point 1.2151 % below the line; Lab 3: GM_J from the readings
  +6.3·10⁻⁵; the moons' own masses 12.6–39.0 ppm; the Sun's mean tidal term GM(1 − m²/2) brings the Moon to +0.004 %
  of NASA's period. Air at 7.9 km/s (pole): 4891 g, 0.165 s.
* [useful] **The build** (`out/read_build.txt`): 172 points, 0 refused, 0 failed checks; largest `land_t` 7.4·10⁻¹⁰,
  `land_at` 4.2·10⁻⁹°, `plane` 5.5·10⁻¹⁶ (README's bounds hold; `second` and `energy` see S11-9); sizes 2.716 / 0.456 /
  0.062 / 0.072 MB, world 3.496 MB, largest points 26.5 and 26.1 kB, as stated. The world's 21 tests pass with the
  build, 14 + 7 skipped without; the engine's launch, code and layer tests pass (318).
* [useful] **Edge cases** (§5): speed 0 from the ground → `newton.no_flight` (with or without rotation); exactly circular
  from the ground → a grazing orbit (perigee −9·10⁻¹⁰ m), (1 − 10⁻¹³)·v_c → `no_flight`; exactly the escape speed →
  escape, (1 − 10⁻¹²) → a bound orbit; at 45° (1 − 10⁻⁹) → a landing after 2.0·10¹⁶ s = 2π√(a³/GM) of the barely bound
  ellipse; 1 mm below → `below_surface`; vertical down → lands in 33.5 s; vertical up at 3 km/s with rotation →
  lands after 679 s, 0.00472 rad (30 km) west of the cannon on the ground (the inertial arc 0.0448 rad < ωt); bad
  inputs (radius 0 / nan, ω = ∞, r = 0) → `bad_input`. The radial fall from rest: t = √(r₀³/2GM)(√(x(1 − x)) +
  arccos √x) (also the README's 4.1 h).
* [useful] **JPL's «P» column** (§7): for the four Galilean moons 1/P_JPL − 1/P_NASA equals the periapsis's rate from
  JPL's Papsis and Pnode to 1.4·10⁻⁴, 2.2·10⁻⁴, 8·10⁻⁵, 5·10⁻⁵ (E-SAT's reading reproduced; marked a hypothesis in
  data.py and the README, as it should be); not for the Moon's row (S11-12).
* [useful] **Quotations**: «Первая космическая скорость.» (FRP OOO 7–9), «движение искусственных спутников» (FRP SOO
  10–11, across a line break), «Describe circular orbits using Kepler’s third law.» (AP 1, 2.9.B), «Orbital period and
  speed related to radius of circular orbit;» and «Synchronous orbits.» (AQA 3.7.2.4, A-level only) found in the texts.
* [useful] **The drawing's plane and the turning**: Y up through the start, X along the line of fire; east seen from the
  south (ez = −z), west from the north (ez = +z); the mountain turns toward +X east, −X west at ω; at the pole the axis
  lies in the drawing and the arc from the pole is the same in both frames; satellites and their bodies turn the same
  sense (the GEO satellite stays over its mark). The README's «the ball always leaves the top toward the right» holds.
* [neutral] **Layers**: launches in `theories.approx.newton` (Newtonian gravity is an approximation of the core's GR),
  the data in `core.data` with sources; the world orchestrates — except the air's drag (S11-1) and the satellites'
  vis-viva start (a one-line closed form; acceptable).
* [neutral] **Texts**: EN and RU READMEs and the world's 213 RU entries say the same (no Latin words leak into RU outside
  names and units; one omission S11-17); SPDX lines in every new `.py`, `.js` and `.mjs`; no `/tmp` or host path in the
  repository files (one private notes path, S11-11); the school world has no law parameter; nothing is tuned to a
  published value (the periods are computed from a and GM and compared afterwards); the drawers state the idealisations.
* [neutral] **Mutants** (`out/mutants.txt`): 23 of 36 killed; the survivors are listed under «Mutants» below and
  in S11-1, S11-2, S11-5, S11-8 and S11-13.

## Findings

### S11-1 (error) The air's estimate uses the speed about the centre, not the speed through the air

**Where.** `visualizations/s11_satellites/engine/flight.py:320-329`:

```python
        air = D.fluid_properties("air", 20.0, D.P_ATM)
        ...
        k = 0.5 * air["rho"] * AIR_CD * A / BALL_KG
        v = self.vn0
        return {"d": d, "rho": air["rho"], "decel": k * v * v, "t_half": 1.0 / (k * v) if v > 0 else math.inf}
```

`self.vn0` is the inertial speed (the ground speed plus Ω×r). `viz.py:308-325` shows it in the drawer of every cannon
point («the air left out: a 10 kg iron ball at this speed at sea level … at {v} km/s would decelerate at {a} g»), with
`v = f.vn0`. The air near the ground turns with the ground; the drag depends on the speed relative to the air, which for a
cannon on the ground is the set-up's speed `v_kms` (the README EN line 71 says so: «at the set-up's speed»).

**Evidence.** The built recording `equator` (`out/read_build.txt`, read with the world's own message reader): world 1
(east 7.6 km/s) `air` = 5100 g, world 2 (west 7.6 km/s) 3990 g, world 3 (the ball **let go** from the 35 786 km tower,
at rest relative to the ground and the air) **741 g** and «half its speed in 0.423 s». With the same constants and the
speed through the air: 4526 g for both 7.6 km/s shots (the shown ones reproduced: 5098 and 3989 g), nothing for the
tower (`out/indep_cannon.txt` §4, «air:» lines;
east and west 7 km/s: 4368 and 3346 g shown, 3840 g by the air-relative speed, +13.7 % and −12.9 %). The cannon fired
west at 0.4657 km/s from the mountain (inertial speed 3·10⁻⁴ m/s) shows «0 g»; at the pole a 0 km/s point has
`vn0` = 2.85·10⁻¹⁴ m/s (cos 90° ≠ 0) and prints «lose half its speed in 4.6·10¹⁶ s» (`out/world_live_edges.txt`).

Also against `LAYERS.md` §2 rule 5 («its physics comes from the engine»): the quadratic drag, ½ρC_dAv²/m and the
halving time 1/(kv), is written in the world; the engine has `theories.models.drag_quadratic` (`QuadraticDrag`, the
analytic vertical solutions), and `engine_modules()` does not list a drag model.

**Fix.** Use the speed through the air, `self.speed` (the set-up's speed relative to the ground), in `air_estimate`
and in the note's `{v}`; show no estimate when it is 0 (the tower, a 0 km/s drop); compute the deceleration and the
halving time with the engine's quadratic-drag model (or state why not) and list it in `engine_modules()`; re-record
(the `equator` recording and the Explore atlas change).

### S11-2 (should-fix) `conic_flight` loses precision on grazing landings

**Where.** `lfphys/lfphys/theories/approx/newton.py:520-522`:

```python
    vt1 = h / R
    v1sq = 2.0 * (E + mu / R)
    vr1 = -math.sqrt(max(v1sq - vt1 * vt1, 0.0))
```

For a landing at a small angle, v_r² = v² − (h/R)² is the difference of two numbers of order 6·10⁷ m²/s² that agree to
many digits; its rounding error, ≈ 10⁻¹⁶·v², is relative 10⁻¹⁶·(v/v_r)². v_r then feeds σ₁, the eccentric anomaly at the
landing, the flight time and the landing anomaly f₁ (through `h vr1/mu`).

**Evidence** (`out/indep_cannon.txt` §6; the reference is classical Kepler from the apoapsis in mpmath at 40 digits; no
rotation):

| height | speed | impact v_r | flight time error (rel.) | landing point error |
|---|---|---|---|---|
| 1 m | (1 − 10⁻³)·v_c | 0.198 m/s | −1.0·10⁻⁷ | 8 mm |
| 1 m | (1 − 10⁻⁵)·v_c | 0.0198 m/s | +3.0·10⁻⁶ | 2.4 m |
| 1 m | (1 − 10⁻⁶)·v_c | 0.0061 m/s | −1.1·10⁻⁴ | 276 m |
| 1 m | (1 − 10⁻⁷)·v_c | 0.0015 m/s | −4.5·10⁻⁴ | 3.9 km |
| 10 m | (1 − 10⁻⁶)·v_c | 0.0154 m/s | −4.3·10⁻⁷ | 3.7 m |
| 100 m | (1 − 10⁻³ … 10⁻⁵)·v_c | ≥ 0.15 m/s | ≤ 9·10⁻⁹ | ≤ 2.4 cm |

The docstring calls it «the exact conic»; the engine's tests have no grazing landing (the lowest is 8.848 km at 7.8
km/s, v_r 15 m/s). The world's schema accepts any height from 0 and any speed (floats), so these set-ups are reachable
live (and the world's checks then fail, S11-3). The atlases are not affected (8.848 km and higher).

**Fix.** Compute v_r at R without the cancellation, e.g. v_r1² = v_r0² + (r₀ − R)/(R r₀)·[2μ − h²(r₀ + R)/(R r₀)]
(r₀ − R is the height, known exactly; the bracket still cancels, but only to the order of 1 − v/v_c and h/R, not of
(v_r/v)²), or refine the landing
time by one or two Newton steps on r(t) = R with `conic_states` (dr/dt = v_r); add tests at 1–10 m height and
(1 − 10⁻⁵ … 10⁻⁷)·v_c against Kepler's equation in extended precision. The mutant E9 (a perigee 6 m below the ground
counted as grazing) survives today; such a test would also kill it.

### S11-3 (should-fix) Live set-ups that the schema allows end with a failed check

**Where.** `newton.integrate_launch` stops at the event r = R falling (`newton.py:698-701`); `viz.py:342-370` `_end_checks`:
`second` requires `not sm["landed"]`, `land_t` 10⁻⁷ relative, `land_at` 10⁻⁶°. `height_km` has `min=0.0`, and
`check_params` admits height 0 at or above the circular speed.

**Evidence** (`out/world_live_edges.txt`, the world's own `Simulation` and its checks):

* height 0, the pole: 7.9054 km/s → the conic's «orbit» (perigee at R, grazing), DOP853 stops on the surface before
  one period: `second` ✗ (miss 1.7·10⁻⁴ of R); 11.0 km/s → `second` ✗ (4.8·10⁻⁶ > 10⁻⁶); 8.0 km/s and 7.6 km/s
  east pass;
* low grazing landings: of 24 landing shots at 1–8848 m and (1 − 10⁻³ … 10⁻⁵)·v_c (the pole and the equator east), 11
  fail `land_t` and 8 of them also `land_at`, all at heights of 1–100 m
  (e.g. 1 m, 7.9 km/s at the pole: 2.2·10⁻⁷; 10 m, (1 − 10⁻⁵)·v_c: 6.7·10⁻⁷ and 1.5·10⁻⁵°). Part of it is S11-2 (the
  conic), part is DOP853's event time, whose error is δr/|v_r| (δr ≈ rtol·r₀ = 6 µm; at |v_r| 0.02 m/s 3·10⁻⁴ s): the
  same 1 m, (1 − 10⁻⁵)·v_c shot is −4.6·10⁻⁶ off by DOP853 and +3.0·10⁻⁶ by the conic.

**Fix.** In `integrate_launch`, do not stop at a grazing perigee (e.g. arm the event only when the integration's
r_peri < R(1 − ε), or once the body has left the surface by more than the tolerance); scale the landing checks by the
conditioning (compare the landing points in metres with a tolerance of ~ rtol·r₀·v/|v_r|, and the time likewise), or
refuse heights below a stated minimum with its reason. Add a live-set-up test (height 0 above v_c; 1–10 m just below
v_c) to the world's tests.

### S11-4 (should-fix) The ground-frame path is not turned with the ground

**Where.** `visualizations/s11_satellites/web/view.js:356` draws `S.gx, S.gy` (the run's `ground_frame` samples
projected on the t = 0 basis, `flight.py:269-271`) without a rotation, while `drawMountain` (line 220) turns the mountain
by `frame.site` = ±ωt and `drawBody` (line 202) the ground's marks by `frame.spin`.

**Evidence** (by the code and the run's numbers): in the `equator` recording the east 7.6 km/s ball is over the mountain
again at t = 5754.32 s (`out/read_build.txt`); the mountain and the ball are then drawn ωt = 24.0° east of the top,
while the dashed «path seen from the turning ground» ends at the top of the drawing, where the mountain stood at t = 0.
For the GEO tower the dashed path is a 1.3 km blob at the top while the tower goes once round the Earth. The overlay is
off by default but listed in the README and the help («The marks on the ground turn with the Earth»).

**Fix.** Turn the ground-frame path by the current `frame.site` (so that it rides with the mountain and the marks), or
hold the mountain and the marks still while the overlay is on (and say which frame the drawing then is); add a layout
check in `s11_screens.mjs` (the dashed path's start at the mountain's top).

### S11-5 (should-fix) The second method does not check the launch geometry

**Where.** `newton.launch_state` builds up, east, north and r₀ (`newton.py:381-386`); both `launch`/`conic_flight` and
`integrate_launch` start from it (the integration from `st["r"]`, `st["v_ground"]`).

**Evidence** (`out/mutants.txt`): E1 (north = (sin φ, 0, −cos φ): every northward shot flies south) and E14 (the launch
point at −φ with a matching north) survive `test_newton_launch.py` and the world's tests; E2, E3, E5, E6, E15, E17 (the
frame change, the ground's turning, the Coriolis and centrifugal terms, the starting velocity, the elevation) are
killed. This review's inertial Radau builds its own ECEF basis and agrees to 10⁻¹⁰ («Verified»), and an absolute
check passes (an azimuth-0 shot from 10° N lands at 12.47° N, an azimuth-90 shot at +2.51° E): the code is right; the
tests would not notice if it were not.

**Fix.** Add absolute tests: `launch_state(…, latitude_deg=φ)["r"]` = (R + h)(cos φ, 0, sin φ); an azimuth-0 shot lands
north of φ by ≈ the arc, azimuth 90 east, 180 south, 270 west (without rotation), and a short shot's landing latitude
≈ φ + arc·cos A.

### S11-6 (should-fix) Jupiter's flattening: not stated in the README, and the moons' residue mis-attributed

**Where.** README EN §4 lines 123–124 (RU 127–128): «no Sun and no other moon for Jupiter's moons: … the Galilean moons'
within +0.005 … +0.043 %». The header's approximations do name «Jupiter a sphere … (its flattening and J₂ left out)»,
the README's §4 does not. The drawer's note (check `published`, `viz.py:392-393`): «Jupiter's flattening and the
moons' pulls on each other, left out here, make the rest».

**Evidence** (`out/indep_cannon.txt` §4): two-body T/T_NASA − 1 = +0.0435, +0.0238, +0.0047, +0.0068 %; with Jupiter's
J₂ = 14 736·10⁻⁶ (NASA) to first order, n²a³ = GM(1 + 3/2 J₂ (R/a)²): +0.0117, +0.0113, −0.0002, +0.0052 %; the printed
a (100 km) alone allows ±0.0178, ±0.0112, ±0.0070, ±0.0040 %. So the flattening is most of Io's and half of Europa's
residue; what is left is within the data's own digits; the moons' mutual pulls are not computed.

**Fix.** Add Jupiter's flattening (J₂ = 14 736·10⁻⁶) to README §4 EN/RU with its computed share; say the residue after
J₂ is within the printed a; in the drawer, «Jupiter's flattening (most of it, computed to first order) … the rest within
the printed semi-major axis» or mark the mutual pulls a hypothesis.

### S11-7 (should-fix) Lab part 3's «below the clock's division» is wrong for Ganymede and Callisto

**Where.** `viz.py:775-777`, the text Lab work shows under «Computed for this bench» for part 3:
«each moon's own mass shortens its period by 13–39 millionths, below the clock's division».

**Evidence.** The clock's division is 0.0001 d (`INSTRUMENTS["clock_turn_d"]`). The own-mass effect, ½·GM_m/GM_J of T:
Io 23.5 ppm (4.2·10⁻⁵ d), Europa 12.6 ppm (4.5·10⁻⁵ d), Ganymede 39.0 ppm (2.8·10⁻⁴ d = 2.8 divisions), Callisto 28.3
ppm (4.7·10⁻⁴ d = 4.7 divisions) (`out/indep_cannon.txt` §4). (Its effect on the fitted GM is +5·10⁻⁵ to +6·10⁻⁵, which is what
the README's «to 10⁻⁴» says.)

**Fix.** «… shortens its period by 13–39 millionths (0.04–0.5 thousandths of a day: up to five divisions of the clock
for Ganymede and Callisto); on Jupiter's GM from the slope about 5·10⁻⁵» (and the RU entry).

### S11-8 (should-fix) s11's tests do not run in CI

**Where.** `.github/workflows/pages.yml`, job `viz-tests`: `shard: ["tests s0", "s2", "s3 s4", "u3", "u4 r0 r1 p0"]`
(each item a folder prefix); the record job's «The built world's own tests» step runs `-k built` only for
`r01_ab_switch_2d` and `r14_long_circuit`.

**Evidence.** No prefix matches `s11_satellites`, so its 21 tests never run in CI; the 7 `built` tests (the captions'
numbers against the recordings, every built atlas point, the Lab ways on the built points) need `LFVIZ_S11_ATLAS`,
which no step sets. A caption mutant (W9: 642.5 → 643.5 km) is caught only on a private build. W11's notes (w11-5)
hand the shard to the integrator; the snapshot does not have it, and the built step is not mentioned there.

**Fix.** Add `s1` to a shard (e.g. `"tests s0 s1"`; s11 ~35 s without a build, ~2.3 min with the 144-point sweep on
this host) and `s11_satellites) VAR=LFVIZ_S11_ATLAS ;;` to the built step (and its `if`); a test in
`tests/test_site_registry.py` that every world folder with tests falls in a shard would keep the next worlds (S12, S04)
from the same gap.

### S11-9 (nit) Stale or mistyped numbers

* README EN §1 Lab table, part 2 (line 68), RU line 70: «4π²/GM_E = 0.0076419 h²/(10³ km)³» — 4π²/GM_E is 0.0076422,
  and the three satellites' readings fit 0.0076422 (+6·10⁻⁶; `out/read_build.txt`); W11's own notes say 0.0076422.
* README EN line 67, RU 69: «4π²/GM = 27.511 min²/(10³ km)³» — 27.51183 rounds to 27.512.
* README EN lines 68 and 124, RU 70 and 128: the Moon «−0.135 %» — the world's 27.2846 d (JPL's GM_M) is −0.1358 %, and
  its drawer (`{x:+.3f} %`) shows −0.136 %; −0.135 % is the design's with NASA's 0.00490·10⁶ km³/s².
* README EN line 111, RU 115, `viz.py:68`: «≤ 3.3·10⁻⁸, the 5.6-day ellipse» — the build's largest `second` is
  3.52·10⁻⁸, at west 11.5 km/s, a 5.41-day ellipse of e = 0.951.
* README EN line 112, RU 116, `viz.py:69`: «energy ≤ 1.5·10⁻¹³» — the build's largest is 2.15·10⁻¹³ (same point).

### S11-10 (nit) The teaser states a site-specific result as general

«At 7.9 km/s the cannonball falls round the Earth and never lands.» (`viz.py:849`, on the cards of both root READMEs):
true from the 8.848 km mountain at the pole, 0.11 m/s above v_c = 7899.89 m/s there; fired west from the same mountain
7.9 km/s lands (the west threshold is 8.366 km/s), and from the ground at R (v_c 7905.4 m/s) it goes into the ground at
once. The world's own way (2) is that «7.9 km/s» depends on the radius. Suggest «From a mountain at the North Pole, a
ball at 7.9 km/s falls round the Earth and never lands.»

### S11-11 (nit) References to files outside the repository

`viz.py:581` «esat/scratch/cannon_table.txt»; README EN line 54 «E-SAT's finding (2)» (RU 56 «вывод (2) шага E-SAT»);
`tests/test_s11_satellites.py` docstrings «E-SAT's finding (1)/(2)». These are the builders' private notes. Point to
the design's notes after the implementation (if the integrator copies them there) or say the content in place.

### S11-12 (nit) The «anomalistic» reading of JPL's P column is stated for the whole column

`core/data.py:4459`: «The P column is the anomalistic period 2 pi/(dM/dt) (E-SAT's reading …)». The same table's Moon
row, kept in `MEAN_ELEMENTS_JPL["Moon"]`, has P = 27.322 d = NASA's sidereal 27.3217 d (+0.0011 %), while the anomalistic
month from JPL's own Papsis 5.997 yr and Pnode 18.600 yr is 27.5546 d (`out/indep_cannon.txt` §7). The consistency holds
for the four JUP365 rows (ratios 1.00014, 0.99978, 0.99992, 1.00005). Say «for the JUP365 rows» and note the Moon's row;
«−(1/Papsis + 1/Pnode) for Io» needs «(Io's Pnode prints 0.000: its node term is left out)».

### S11-13 (nit) The tests assert a part of the quoted data

The DATASETS entries say «checked: … every value quoted (lfphys/tests/test_newton_launch.py)»; the tests assert the
values the physics uses and a few more. Mutants D2 (Io's inclination 0.04 → 0.4), D3 (the Moon's perigee 0.3633 →
0.3663), D4 (Callisto's ω 43.8 → 48.3) and D6 (the Earth's polar gravity 9.832 → 9.823) survive. Every value matches
its page now (this review). Either assert each dictionary whole (one literal per page, compared with the quoted
strings) or say «the values the engine and s11 use are asserted».

### S11-14 (nit) The `frame` check is a tautology

`viz.py:286-296` compares `launch_state`'s `v_frame` = ω(R + h)cos φ·east with `f.omega * (f.R + f.height) * cos(lat)`,
the same expression; it can fail only on a typo (mutant W8). A different datum would make it a check: 2π(R + h)cos φ /
JPL's mean sidereal day (agrees to 1.2·10⁻⁷), or show it as information.

### S11-15 (nit) The engine's validity states the world's estimate as a fact

`newton.py:89-91` (`ABOUT["validity"]`) and its RU: «a real cannonball at orbital speed in the air near the ground
would lose half its speed within a second». It is the drawer's estimate with an assumed C_d 0.9; add «(an estimate)».

### S11-16 (nit) Unsourced inclinations

README EN line 125, RU 129: «the ISS's 51.6°, Hubble's 28.5° inclination» — no source in `core.data` or the README.

### S11-17 (nit) RU drops a word

README RU line 77: «Каждая строка части показывает свою установку (место и скорость, спутник).» — EN: «(the site and
the speed, the satellite, the moon)». Add «спутник Юпитера» or «Луна/спутник».

## Mutants (`out/mutants.txt`)

36 mutants, one exact replacement each, on a copy of the snapshot (restored and compared afterwards: identical).
**23 killed, 13 survived.**

| id | mutant | tests run | result |
|---|---|---|---|
| E1 | `launch_state`: north flipped | engine + world (quick) | **survived** (S11-5) |
| E2 | the frame's velocity westward | engine | killed |
| E3 | `conic_flight`: the ground frame turned the wrong way | engine | killed |
| E4 | `east_angle` adds ωt | engine | killed |
| E5 | `integrate_launch`: Coriolis sign | engine | killed |
| E6 | `integrate_launch`: centrifugal term dropped | engine | killed |
| E7 | `kepler_period` ignores the orbiting body's GM | engine | killed |
| E8 | apoapsis for e ≥ ½ with μ − μe | engine | killed |
| E9 | a perigee 6 m (10⁻⁶ R) below the ground counted as grazing | engine + world (quick) | **survived** (S11-2) |
| E10 | an unbound shot downward never lands | engine | killed |
| E11 | the ground impact angle's sign | engine | killed |
| E12 | Stumpff series with 3 terms | engine | killed |
| E13 | `east_angle` without the half-turn unwrapping | engine | killed |
| E14 | the launch point mirrored to the other hemisphere | engine + world (quick) | **survived** (S11-5) |
| E15 | `integrate_launch` starts from the inertial velocity | engine | killed |
| E16 | the landing anomaly's sign | engine | killed |
| E17 | elevation below the horizon | engine | killed |
| D1 | the Earth's J₂ digits transposed | engine | killed |
| D2 | Io's inclination 0.04 → 0.4 (unused) | engine + world (quick) | **survived** (S11-13) |
| D3 | the Moon's perigee 0.3633 → 0.3663 (unused) | engine + world (quick) | **survived** (S11-13) |
| D4 | Callisto's ω 43.8 → 48.3 (unused) | engine + world (quick) | **survived** (S11-13) |
| D5 | Ganymede's GM digits transposed | engine | killed |
| D6 | the Earth's polar gravity 9.832 → 9.823 (unused) | engine + world (quick) | **survived** (S11-13) |
| W1 | east and west azimuths swapped | world (quick) | killed |
| W2 | a satellite's own GM left out | world (quick) | killed |
| W3 | the mountain turns the wrong way (`site_sense`) | world (quick) | killed |
| W4 | the air estimate at half the speed | world (full) | **survived** (no test reads the `air` check; S11-1) |
| W5 | the ground path turned the wrong way | world (quick) | killed |
| W6 | the satellites' body spins backward in the drawing | world (full) | **survived** (drawing; only the browser test could see it) |
| W7 | the path sampled every 15° instead of 1.5° | world (full) | **survived** (drawing) |
| W8 | the `frame` check's reference at the sea-level radius | world (quick) | killed |
| W9 | a Watch caption 642.5 → 643.5 km | world (full) | **survived** (the caption test needs a current build; S11-8) |
| W10 | `land_t` tolerance 10⁻⁷ → 10⁻¹ | world (full) | **survived** (a loosened tolerance; expected) |
| W11 | the «mountain clock» reference computed at the pole | world (quick) | killed |
| W12 | the nearest distance latched with a 10⁻³ scale error | world (quick) | killed |
| W13 | the air note's ball diameter as a square root | world (full) | **survived** (S11-1) |

«quick» deselects the 144-point Explore sweep (it asserts only every check's state); «full» keeps it. W4, W6, W7, W13
change no check, and W9 and W10 none that the sweep reads, so the sweep could not kill them; they were run with it all
the same, under the host's heavy-run lock and gate.

## What was not checked

* The browser tests (`tests/browser/demo_screens.mjs`, `s11_screens.mjs`): not re-run (W11 ran them on its private
  server); S11-4 is from the code and the run's numbers, not from a screenshot.
* The whole engine suite and `visualizations/tests/test_i18n.py`'s dynamic runs: not re-run (W11 and E-SAT ran them).
* The poster image and the generated root READMEs' other lines: only the s11-related lines were read.
