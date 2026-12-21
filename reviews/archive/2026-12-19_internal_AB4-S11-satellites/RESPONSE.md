# Response to review R-a (AB4-a, S11): the engine step E-SAT and the world `s11_satellites`

**Processed 2026-12-20** by step PA1, a subagent that wrote neither the review nor the reviewed code (`../README.md`,
rule 1 for responding). Worked in a snapshot of the repository (6f39e5a + E-SAT + W11 + this processing); the
integrator merges it. The review's text and scripts are kept as delivered; the scripts needed no path change after the
move (they take the repository's root as an argument and name no folder of the review).

**Decisions: 16 fixed (S11-1 … S11-7, S11-9 … S11-17), 1 handed to the integrator (S11-8, CI); nothing rejected;
1 more found while processing and fixed (P-1).** Every fix is verified below with its numbers; status per item as
`AGENTS.md` §3.11.

## Environment and checks

Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`), `--cpus 2 --cpuset-cpus 4-5`, `--memory` ≤ 8 GB, containers
`lf-ab4-pa1-*`; a private server on 127.0.0.1:8715 for the browser tests (Playwright
`mcr.microsoft.com/playwright:v1.58.2-jammy`). The checks of this response are in `response_checks/` (each script with
SPDX lines and `--help`, its output beside it):

| script | output | what |
|---|---|---|
| the review's `scripts/world_live_edges.py` | `response_checks/world_live_edges_before.txt`, `…_after.txt` | the review's twelve live edges, on the reviewed code and on the processed code |
| the review's `scripts/indep_cannon.py --sections 1456` | `response_checks/indep_cannon_1456_before.txt`, `…_after.txt` | the constants, the README's numbers (the air lines), the edges, the grazing landings in mpmath, before and after |
| the review's `scripts/read_build.py` | `response_checks/read_build_after.txt` | the new private build read back: sizes, every check's largest value, Lab readings, the recordings' events |
| `live_setups.py` | `live_setups_before.txt`, `live_setups.txt`, `live_setups_random.txt` | the world's live set-ups outside the grids (133 chosen: the review's edges, the ground at 7.4–11.5 km/s at the three sites, grazing landings from 1 m to 8.848 km at (1 − 10⁻² … 10⁻⁷) of the circular speed; and 300 random set-ups of the schema), every check's state as the player draws it |
| `conditioning.py` | `conditioning.txt` | DOP853's own resolution that the conditioned tolerances rest on: its dip below the ground at a grazing perigee, its position error at a landing, its energy error over a turn |
| `jupiter_j2.py` | `jupiter_j2.txt` | the Galilean moons' periods with and without Jupiter's J₂ (typed values, an independent integration in the J₂ field), the printed a's rounding, the moons' own masses in clock divisions |
| `data_vs_pages.py` | `data_vs_pages.txt` | every value of the eight data dictionaries against the NASA and JPL page texts downloaded on 2026-12-19 (the sha256 prefixes of `core/data.py`), with a perturbed-token control per value |
| `mutants_after.py` | `mutants_after.txt` | 17 mutants on a copy: the review's survivors E1, E9, E14, D2, D3, D4, D6, its W4, W8, W13 on the changed code, and one per fix |
| pytest, Node | `tests_*.txt`, `browser_*.txt` | the engine's related tests and the whole engine suite; the world's tests on the new build; the shared registry, i18n, checkpoint and restore tests; the browser tests |

## Findings

### S11-1 (error) The air's estimate used the speed about the centre — **fixed** [error in earlier]

The air near the ground turns with the ground, so the ball goes through it at the cannon's speed relative to the ground.
`engine/flight.py` `air_estimate` now takes `self.speed` (the set-up's speed through the air; zero for a satellite), and
the drag is the engine's: `theories.models.drag_quadratic.QuadraticDrag.sphere(d, medium=air, cd=0.9)`, its rate `k`,
and a new closed form of the engine, `drag_quadratic.coast` (the drag alone: v = v₀/(1 + k v₀ t), the deceleration
k v², the halving time 1/(k v₀); tested against Radau IIA on the declared force within 10⁻⁹,
`lfphys/tests/test_mechanics_projectile.py::test_quadratic_drag_alone_against_radau`). `engine_modules()` lists
`theories.models.drag_quadratic`. The drawer's note says the speed is through the air and that the C_d of 0.9 is assumed
beyond the drag model's stated (subsonic) range; a ball at rest relative to the air shows 0 g and, instead of a halving
time, the terminal speed √(g/k) the air would allow a dropped ball (113 m/s). README EN/RU §1 say so, tagged
[error in earlier].

Verified: the review's twelve edges (`world_live_edges_after.txt`): the geostationary tower east and west 741 → **0 g**;
at the equator 7.6 km/s east 5100 → **4530 g**, west 3990 → **4530 g** (4526 g, shown to 3 digits), equal as they must
be; the review's own air-relative numbers (`indep_cannon_1456_after.txt` §4: 4526 g, 3840 g at 7 km/s, 0 g on the
tower) are what the world now shows; at the pole 7.9 km/s unchanged, 4891 g and 0.165 s (the README's 4900 g, 0.16 s).
New world test `test_the_air_estimate_uses_the_speed_through_the_air` (k computed in the test from the air's density);
the mutants W4a (the old speed about the centre), W4 (half the speed) and W13 (the diameter as a square root) are
killed (`mutants_after.txt`). The `equator` recording and the Explore atlas were re-recorded.

### S11-2 (should-fix) `conic_flight` lost precision on grazing landings — **fixed** [error in earlier]

`newton.conic_flight` now writes the impact's radial speed from the start's: v_r1² = v_r0² + (r₀ − R)/(R r₀)·(2μ −
h²(R + r₀)/(R r₀)), the same number as 2E + 2μ/R − h²/R² without the difference of two numbers of order v² (the
module's docstring says so). The review's §6 against Kepler's equation in mpmath (`indep_cannon_1456_before/after.txt`):

| height, speed | flight time (rel.) before → after | landing point before → after | v_r (rel.) before → after |
|---|---|---|---|
| 1 m, (1 − 10⁻⁵) v_c | +3.0·10⁻⁶ → +2.5·10⁻¹² | 2.39 m → 5.7 µm | 3.0·10⁻⁶ → 2.3·10⁻¹² |
| 1 m, (1 − 10⁻⁶) v_c | −1.1·10⁻⁴ → −7.1·10⁻¹¹ | 276 m → 0.13 mm | 1.2·10⁻⁴ → 3.7·10⁻¹¹ |
| 1 m, (1 − 10⁻⁷) v_c | −4.5·10⁻⁴ → −2.2·10⁻¹⁰ | 3.91 km → 0.27 mm | 2.9·10⁻³ → 1.4·10⁻¹⁰ |
| 10 m, (1 − 10⁻⁶) v_c | −4.3·10⁻⁷ → −2.8·10⁻¹¹ | 3.70 m → 5.0 µm | 2.7·10⁻⁶ → 1.8·10⁻¹¹ |

New engine test `test_grazing_landing_against_keplers_equation_in_extended_precision` (five cases from 1 to 100 m,
mpmath at 40 digits from the apoapsis: time 10⁻⁹, arc 2·10⁻¹⁰ rad, radial speed 10⁻⁸; the perigee ≥ 1.5 m below the
ground, so a landing). It kills the review's E9 (a perigee 6 m below the ground counted as grazing) and the mutant S2
that restores the old formula. The «exact conic» of the docstring held only to the old formula's rounding [error in
earlier].

### S11-3 (should-fix) Live set-ups that the schema admits ended with a failed check — **fixed** by conditioning

Chosen by physics: a landing at a grazing angle is a real set-up (a cannon on a 1 m stand just below the circular speed,
or on the ground faster than it: a perigee on the ground), and its landing time is ill-conditioned in fact — a position
error δr of any method moves the moment the ball meets the ground by δr/v_r, and v_r is millimetres per second there.
The conic is exact there now (S11-2); refusing the heights would hide valid physics. So the second method and the checks
are conditioned on the event, with the bounds measured on DOP853's own resolution (`conditioning.txt`):

* **The landing** (`land_t`, `land_at`, `viz.py`): the tolerances become 10⁻⁷ + δr/(v_r t) and 10⁻⁶° + v_t·δr/(v_r R),
  δr = `LAND_DR` · r₀ with `LAND_DR` = 10⁻¹⁰, v_r and v_t the radial and the horizontal speed at the ground from the conic
  (`Flight.second_method`). DOP853 (rtol 10⁻¹²) measured δr = |Δt|·v_r ≤ 4.3·10⁻¹² r₀ on 60 grazing landings (1 m –
  8.848 km, (1 − 10⁻² … 10⁻⁷) v_c, three sites) and ≤ 1.1·10⁻¹¹ r₀ on every landing of a 250 m/s grid from 8.848 km
  to 100 000 km: a 9× margin. On the atlases the added term is below 4·10⁻⁸ (v_r ≥ 15 m/s). The drawer's note states
  the radial and horizontal speed, δr and the tolerance.
* **A grazing orbit** (`second`): `newton.integrate_launch` has a new argument `stop_radius` (default the body's radius,
  validated in (0, R]); the world integrates an orbit or an escape to R(1 − `SURFACE_RES`), `SURFACE_RES` = 10⁻⁹
  (6.4 mm). DOP853's path dips at most 1.9·10⁻¹¹ R below the ground at a perigee on it over a turn (from the ground at
  7.4–11 km/s at the three sites, e up to 0.94), so its error alone no longer ends the orbit; a perigee deeper than
  6.4 mm still lands it (the mutant E9 is caught by the engine's test, S11-2). The note says so when the perigee is on
  the ground. Engine test `test_a_grazing_orbit_and_the_stopping_radius`: at 7.9054 and 11.0 km/s from the ground the
  event at R ends the integration (as the review found), with the stopping radius it runs the period and is back within
  10⁻⁷ of r; a stopping radius above the surface, 0 or NaN is refused (`newton.bad_input`).
* **P-1, found while processing: a nearly parabolic orbit's return** (`second`): from the ground at the equator at
  10.7 km/s east (e = 0.995, T = 153 d) DOP853 came back 8.2·10⁻⁶ of r₀ off, over the fixed 10⁻⁶. The return is
  conditioned by the energy, T ∝ |E|^(−3/2): an energy error ε·v₀²/2 moves it by (3/2)·T·ε·v₀²/(2|E|) at v₀. DOP853 at
  rtol 10⁻¹² keeps the energy to ≤ 3.9·10⁻¹² of v₀²/2 over a turn (orbits of 1.4–280 days, the ground to 35 786 km;
  the predicted miss within 1.5× of the measured one); the tolerance adds that term with `RETURN_EPS` = 10⁻¹¹ for a
  cannon's orbit (here 1.3·10⁻⁴; on the atlases at most 5·10⁻⁷ added, at the 5.41-day ellipse), stated in the note.

The review's `world_live_edges.py` (`world_live_edges_after.txt`): no check of the twelve edges' timelines fails now
(before: `second` at 7.9054 and 11.0 km/s from the ground, `land_t` at 1 m and 7.9 km/s); its last section applies its
own fixed 10⁻⁷ to the raw DOP853 event times and still finds 7 of its 24 low shots over it (11 before: the conic's
part is gone, what remains is DOP853's own δr/v_r, which the world's tolerances now take in).

Verified: `live_setups.py` on the reviewed code: 133 set-ups, 7 refused, **46 failed checks** (18 `land_t`, 14
`land_at`, 14 `second`); on the processed code **0 failed** (largest value/tolerance 0.031 for `land_t` and `land_at`,
0.062 for `second`), and 0 failed on 300 random set-ups of the schema. New world test
`test_live_set_ups_outside_the_grids_end_with_every_check` (nine set-ups: grazing orbits from the ground, the nearly
parabolic one, grazing landings from 1 and 10 m at the pole and the equator, the tower, the radial fall); the mutants
S3a (no stopping radius), S3b (`LAND_DR` = 0) and S3c (`RETURN_EPS` = 0) are killed. The review's second-method counts
on the build are unchanged (`read_build_after.txt`: `land_t` ≤ 7.35·10⁻¹⁰, `land_at` ≤ 4.18·10⁻⁹°, `second` ≤
3.52·10⁻⁸, 0 failed checks in 172 points).

### S11-4 (should-fix) The ground-frame path was not turned with the ground — **fixed** [error in earlier]

`web/view.js` `drawPath` takes the angle the ground has turned by (`frame.site`, the same the mountain and the marks
are turned by) and draws the path seen from the turning ground turned with it: its start is at the mountain's top
wherever the ground has carried it, and the geostationary tower's path stays at the tower's top as it goes round. The
layout (`canvas.__layout`) records the path's first and last point and the mountain's real top; `tests/s11_screens.mjs`
checks, in Watch «equator» with the overlay on, that the path starts within 2 px of the top at every caption and at the
last frame of every world (where the ground has turned by 24° on the east shot and by more than a full turn, 402.7°,
under the tower's ball), at 1280×800 and 390×844, EN and RU: passed (`browser_s11_screens_*.txt`). README EN/RU §1 say it, tagged [error in earlier].

### S11-5 (should-fix) The second method shared the launch geometry — **fixed**

New engine test `test_launch_geometry_against_an_independent_basis` (6 latitudes from −55.75° to 80°, with and without
rotation): the launch point, up, north and east against a basis built in the test from the position function
p(φ, λ) = (R + h)(cos φ cos λ, cos φ sin λ, sin φ) by the complex-step derivative (exact to round-off, not the module's
formulas); the velocity of every azimuth (0, 45, 90, 180, 270°) at two elevations; the landing's latitude and longitude
(within 10⁻⁹°) against cos(arc)·r̂₀ + sin(arc)·t̂₀ of the inertial start built from that basis, turned back by ωt; and
without rotation an azimuth-0 shot lands north by about the arc, 180 south, 90 east, 270 west. The review's E1 (north
flipped) and E14 (the start mirrored to the other hemisphere) are killed (`mutants_after.txt`).

### S11-6 (should-fix) Jupiter's flattening missing; the moons' residue misattributed — **fixed**

Reproduced independently (`jupiter_j2.py`: typed values, the circle's period in the J₂ field and a DOP853 integration in
that field back at its start within 1.5·10⁻¹¹): two-body +0.0435, +0.0238, +0.0047, +0.0068 %; with J₂ = 14 736·10⁻⁶ to
first order +0.0117, +0.0113, −0.0002, +0.0052 %; the printed a (100 km) alone ±0.0178, ±0.0112, ±0.0070, ±0.0040 %.
So after J₂ Io and Ganymede are within the printed a's rounding, Europa at its edge (0.0113 against 0.0112) and Callisto
1.3 times it (0.0052 against 0.0040): the review's «the rest within the printed semi-major axis» holds for two of the
four, and the response says so [weakens, the review's last sentence]. Changes: a new engine function
`newton.oblate_circular_period(r, gm, j2, radius, gm_body)` (ω²r³ = G(M + m)(1 + 3/2 J₂ (R/r)²), exact for the J₂
potential on the equator; test against DOP853 in that field within 10⁻¹⁰ of r, J₂ = 0 is Kepler's period, the first
order, and the four moons' numbers above; the existing Galilean test uses it). The drawer's note of each moon (check
`published`) now computes and shows the two-body deviation, the deviation with J₂, and the printed a's bound, and says
the rest (the other moons' pulls, the Sun) is not computed here; the claim that the mutual pulls «make the rest» is
gone. README EN/RU §4 name Jupiter's flattening among the idealisations with these numbers and say what makes
Callisto's rest is open; tagged [error in earlier]. The engine's `ABOUT` validity says the Galilean moons' perturbation
is, for Io and Europa, mostly Jupiter's flattening, computed separately. World test
`test_the_jupiter_moons_published_periods_with_jupiters_flattening`; mutant S6 (J₂ = 0 in the note) killed.

### S11-7 (should-fix) Lab part 3's «below the clock's division» — **fixed** [error in earlier]

`lab_reference("jupiter", …, "kepler_d")` now computes each moon's own-mass effect and states it: 13–39 millionths;
Io 0.4, Europa 0.4, Ganymede 2.8, Callisto 4.7 divisions of the star clock (0.0001 d); the line through the four
moons' periods with their own masses gives Jupiter's GM +5.7·10⁻⁵ of itself (`jupiter_j2.txt`: 0.42, 0.45, 2.79, 4.73;
+5.73·10⁻⁵). README EN/RU part 3. World test `test_lab_part_3_states_the_moons_own_masses_against_the_clock`; mutant S7
killed. On the build the GM from the readings is +6.3·10⁻⁵ of JPL's (`read_build_after.txt`), as the README says
(«to 10⁻⁴»).

### S11-8 (should-fix) s11's tests do not run in CI — **handed to the integrator** (`.github/workflows/pages.yml` is not edited by a world's processing)

Reproduced: the shards are `["tests s0", "s2", "s3 s4", "u3", "u4 r0 r1 p0"]` and the built step names r01 and r14
only. The lines the integrator adds (also in the step's notes): the shard item `"tests s0 s1"` (s11 and S12's
`s12_oscillations`), and in the record job's built step `s11_satellites) VAR=LFVIZ_S11_ATLAS ;;` with s11 in its `if`.
The world's tests take about 50 s with a build (measured here) and, without one, the review's 2 min 22 s plus PA1's
new tests (about 20 s more; not re-measured, a run over 2 min being a heavy run on this host).
The review's proposed registry test (every world folder with tests falls in a shard) is left to the integrator with it.

### S11-9 (nit) Stale or mistyped numbers — **fixed**

README EN/RU: 4π²/GM = 27.512 min²/(10³ km)³ (27.51183); 4π²/GM_E = 0.0076422 h²/(10³ km)³; the Moon −0.136 %
(27.2846 d against 27.3217 d; also the test's docstring and its assertion, now `round(…, 3) == −0.136`); the table of
checks from the new build (`read_build_after.txt`): `land_t` ≤ 7.4·10⁻¹⁰, `land_at` ≤ 4.2·10⁻⁹°, `second` ≤ 3.5·10⁻⁸
(the 5.41-day e = 0.951 ellipse, west 11.5 km/s), `energy` ≤ 2.2·10⁻¹³ (2.15·10⁻¹³); `viz.py`'s tolerance comments
likewise.

### S11-10 (nit) The teaser stated a site-specific result as general — **fixed**

«From a mountain at the North Pole, a ball fired at 7.9 km/s falls round the Earth and never lands.» / «С горы на
Северном полюсе ядро, выпущенное со скоростью 7,9 км/с, облетает Землю и никогда не падает.»; the root READMEs
regenerated (`site/readme.py`; only s11's card line changed).

### S11-11 (nit) References to files outside the repository — **fixed**

`viz.py`'s comment on the speeds now gives the thresholds' formula and cites `tests/test_s11_satellites.py`, which
asserts them now (`test_the_earths_rotation_decides_the_outcome_per_site`: √(GM/r) and √(2GM/r) ∓ Ω r give 7.434 /
7.900 / 8.366 and 10.71 / 11.17 / 11.64 km/s); README EN/RU §1 and §2 and the test docstrings say the content in place
(«the design's grid was computed without the Earth's rotation»; «a reading stated in `lfphys/core/data.py`»). No
repository file of S11 or E-SAT names a private notes folder now (searched: `esat/`, `scratch`, «finding (»).

### S11-12 (nit) The «anomalistic» reading stated for the whole P column — **fixed**

`core/data.py`'s comment: «The P column of the four JUP365 rows behaves as the anomalistic period …; Io's Pnode prints
0.000, so its node term is left out …; the Moon's row of the same table does not read so: its P = 27.322 d is NASA's
sidereal 27.3217 d, while its Papsis and Pnode give an anomalistic month of 27.5546 d». The test
`test_jpl_period_column_is_the_anomalistic_period` asserts the Moon's row (P within 2·10⁻⁵ of the sidereal month; the
anomalistic month from Papsis and Pnode 27.5546 d) and its docstring says the same.

### S11-13 (nit) The tests asserted a part of the quoted data — **fixed**

New engine test `test_every_value_of_the_data_as_printed`: the eight dictionaries whole (every key and value, also the
epoch and the reading date), as typed in the test. `data_vs_pages.py`: all 151 values found in the pages' text at their
row (the tables' cells by position), each equal to the printed number times its unit: **0 mismatches**; the control
(each printed token with its last digit changed) is found in **0 of 151** rows. The review's D2, D3, D4 and D6 are
killed. The DATASETS entries' «every value quoted (lfphys/tests/test_newton_launch.py)» is now true as written.

### S11-14 (nit) The `frame` check was a tautology — **fixed**

The reference is now the mountain's top going once round its circle in JPL's mean sidereal day, 2π(R + h)·cos φ /
86164.09054 s, against the launch's Ω×r with WGS 84's ω; tolerance 10⁻⁶ (`TOL_FRAME`), measured 1.17·10⁻⁷ on every
equatorial point (`read_build_after.txt`). The review's W8 (the reference at the sea-level radius) is still killed.

### S11-15 (nit) The engine's validity stated the world's estimate as a fact — **fixed**

`newton.ABOUT["validity"]`: «… would lose half its speed within a second, by an estimate with the quadratic drag law
and an assumed drag coefficient)», and its Russian entry.

### S11-16 (nit) Unsourced inclinations — **fixed** by removal

README EN/RU §4: «the satellites' real orbits are inclined to the equator and are drawn as equatorial circles of the
same height»; the numbers are gone (nothing in the run uses them).

### S11-17 (nit) RU dropped a word — **fixed**

README.ru.md: «(место и скорость, спутник, спутник Юпитера)».

## Mutants (`mutants_after.txt`)

On a copy of the processed snapshot, one at a time, the tests named per mutant: **17 of 17 killed** — E1, E9, E14,
D2, D3, D4, D6 (the review's survivors), W4 and W13 (on the new air code), W8 (on the new frame reference), and S2,
S3a, S3b, S3c, W4a, S6, S7 (each undoing or breaking one fix). The review's other mutants (W6, W7: drawing only; W9,
W10: need a current build in CI, S11-8) are unchanged in kind.

## Tests run on the processed snapshot

| what | result |
|---|---|
| engine, related: `test_newton_launch.py`, `test_codes.py`, `test_layers.py`, `test_i18n_engine.py`, `test_mechanics_projectile.py` | 614 passed (`tests_engine_related.txt`) |
| engine, whole `lfphys/tests` (once, under the host's heavy-run lock) | 3888 passed, 23 skipped, 4 warnings (older tests'), 45 min (`tests_engine_suite.txt`) |
| world `s11_satellites/tests` with `LFVIZ_S11_ATLAS` on the new build | 33 passed (`tests_world_built.txt`) |
| `visualizations/tests/test_site_registry.py` | 133 passed |
| `visualizations/tests/test_i18n.py` static (every test but the worlds' dynamic runs) and s11's dynamic run | 81 passed; 1 passed |
| `test_checkpoint.py`, `test_restore.py` `-k s11` | 3 passed |
| `site/readme.py --check` (after regenerating) | passed |
| browser `s11_screens.mjs`, 1280×800 and 390×844, EN and RU | all passed: EN 35, RU 35 (`browser_s11_screens_*.txt`) |
| browser `demo_screens.mjs`, 1280×800 and 390×844, EN and RU | all passed: EN 405 ✓, RU 433 ✓, 16 skipped each (parts the world has not) (`browser_demo_screens_*.txt`) |
| `site/build.py` + `site/check.py --allow-missing` on a private site | 0 failures, 136 warnings (other worlds' files absent from a private build; s11's `news.json` null), 14.0 MB (`site_check.txt`) |
| the private build (`site/record.py --world s11_satellites`) | 172 points, 0 refused, 0 failed checks; 3 582 077 B; code hash 7c8a903022b0 (`read_build_after.txt`) |

## Not done here

* `.github/workflows/pages.yml` (S11-8): the integrator's.
* The poster was remade on the private server (key 279b0b595c4ec48c, 36 428 B); it changes again with the integrated
  code.
