# Response to review R-AB4a-OSC-S04: the engine step E-OSC and the school world S04 `s04_circular_motion`

**Processed 2026-12-20** by step PA2, a subagent that wrote neither the review nor the reviewed code (`../../README.md`,
rule 1 for responding). Worked in a snapshot of the repository (6f39e5a + E-OSC + W04 + this processing); the
integrator merges it. The review's text and scripts are kept as delivered; its scripts needed no path change after the
move (they take the repository's root `/lf` and a build `--rec` as arguments and name no folder of the review).

**Decisions: all 10 findings fixed (E-1, S-1 … S-5, N-1 … N-4); none rejected or deferred.** Three points go to
`../../STATUS.md` as stated idealisations or open items (the still-air band, a hypothesis; the light gate's geometry,
an assumption of the bench; the lab's «Measure» refusing a row while the gate gives no number). One number the review
suggested for a text was checked before use and corrected (N-1: 14 µm, not 5 µm). The engine's behaviour is unchanged
(the review's engine checks T1–T4 give identical numbers); it gains one function (`Pendulum.static_pull`), a corrected
`validity` and nine tests. Status per item as `AGENTS.md` §3.11.

## Environment and checks

Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`), one core (`--cpus 1 --cpuset-cpus 3`), `--memory` ≤ 6 GB,
containers `lf-ab4-pa2-*`; private servers on 127.0.0.1:8725/8726 for the browser tests (Playwright
`mcr.microsoft.com/playwright:v1.58.2-jammy`); the engine suite and the first build under the host's heavy-run lock,
the last runs at ≤ 4 GB after the host's load gate. The response's checks are in `response_checks/` (each script with
SPDX lines and `--help`; outputs in `response_checks/out/`):

| script | output | what |
|---|---|---|
| `built_numbers.py --rec <build>` | `out/built_numbers.json` | every README number read off the new private build: Explore's two forces at every frame (S-3), the lab's ways read as a student reads them, with the light gate's state at the turns timed (fresh, kept, none), the checks' ranges |
| the review's `scripts/atlas_checks.py`, `scripts/atlas_ways.py` | `out/atlas_checks_after.json`, `out/atlas_ways_after.json` | the review's own readings on the new build (they read the run's turn `T_turn`, not the gate) |
| the review's `scripts/engine_checks.py` | `out/engine_checks_after.json`, `.txt` | T1–T4 on the processed engine: identical to the review's `out/engine_checks.json` |
| `e1_speed_share.py` | `out/e1_speed_share.txt` | E-1: the first turn's loss of speed and energy of both balls |
| `gate_probe.py` | `out/gate_probe.txt` | S-1: the light gate on the lab's 16 set-ups over 21 turns: the first missed pass, the gate's periods against the turns, the edges' lead |
| `magnus_cut_all.py` | `out/magnus_cut_all.json` | N-1: the review's `magnus_cut.py` on all 16 set-ups of «Cut the thread», with the landing's whole displacement |
| `mutants_after.py` | `out/mutants_after.jsonl`, `out/mutants_after.txt` | the review's mutants on the processed code (W2's line is gone, its successor W2b) and 12 of the processing's own changes, on a copy |
| pytest, Node | `out/tests_*.txt`, `out/browser_*.txt` | the engine's related tests and the whole engine suite; the world's tests on the new build; the shared registry, i18n, checkpoint, restore and code-hash tests; the READMEs' catalogue; the site's build and check; the browser tests |

Results in brief: the world's tests on the final private build 29 passed (19 fast, 10 on the built atlas); the engine's
related tests 492 passed and the whole engine suite 3880 passed, 23 skipped; the shared registry 133, i18n 82,
checkpoint/restore 3 and code-hash 18 passed; the READMEs' catalogue `--check` clean; the site's build and check 0
failures (136 warnings: the other worlds' recordings not in this build, s04's «news.json: not public yet»); the browser
tests all passed; the mutants 41 of 41 killed.

## Findings

### E-1 (error) The «wood» caption said the opposite of the run — **fixed** [error in earlier]

The caption at 14 s of `wood` now reads «The air pushes with the same force on a ball of the same size at the same
speed, but this one is eleven times lighter: each turn takes eleven times as large a share of its speed (−1.9 % in the
first turn, the steel ball's −0.17 %), and its circle shrinks fast.» (RU: «Воздух давит с той же силой … в одиннадцать
раз большую долю скорости (−1,9 % за первый оборот, у стального шарика −0,17 %) …»), `viz.py` and `locales/ru.json`;
README EN/RU §1 say the same.

Verified (`out/e1_speed_share.txt`, the run's own numbers): over the first turn the steel ball (67.35 g) loses 0.199 mJ,
0.690 % of its 28.85 mJ, its speed −0.1706 %; the wooden ball (6.006 g) 0.194 mJ, 7.55 % of 2.566 mJ, its speed
−1.883 %: 11.04 times the steel ball's share (the review's numbers reproduced). `test_the_watch_captions_are_the_runs_numbers`
asserts the caption's −1.9 and −0.17 against runs of the presets and that both «eleven»s round from the run (the shares'
ratio and the masses' ratio); mutant W11 (the caption's −1.9 → −0.2) is killed.

### S-1 (should-fix) The light gate was an unstated half-plane, drawn where it could never be interrupted — **fixed** [error in earlier]

Decision, by physics: the gate is now a real beam with a stated geometry, the computation follows it, and the drawing
shows it where it is. **The beam is vertical**, through the ball centre's start position (radius r₀ at the start's
azimuth), from an emitter lying on the paper up to a receiver held from outside the circle halfway between the start's
height and the pivot (a light barrier; an assumption of the bench, stated). Why vertical, not the horizontal beam of
the review's option (a): the ball spirals inwards and downwards and the thread sweeps a cone, so a gate must stand where
neither can strike it. A fork set upright across the path (a horizontal beam between its arms) would be struck by the
wooden ball once it moves 17 mm inwards (it moves up to 102 mm in the lab); a horizontal beam reaching inside the
circle at the ball's height (the review's «full radial extent») needs a housing inside the circle and is crossed by the
thread once the ball sinks below it. The vertical beam is touched only by the ball: the thread passes at least r₀/2
(≥ 30 mm on the grids) inside the receiver, the ball's top at least h₀/2 − r_b (≥ 107 mm) below it, and the emitter
lies on the paper, which the ball never reaches. The review's option (b), a light curtain, would keep reading every pass
at any radius and height: no school instrument, and stated or not it would keep the reading the review found unphysical.

The computation (`engine/bench.py`, class `Gate`, apparatus logic over the run's own states; `lfphys/LAYERS.md` §2
rule 5): for each pass of the start's azimuth the centre's least distance from the beam's segment (bounded minimisation
within ±1/40 of a turn of the pass) decides whether the ball's sphere meets the beam; if it does, the interruption's
moment is where the distance falls to the ball's radius, 12.7 mm (Brent's method on the run's dense state). The beam is
a line (a real one is about a millimetre wide: stated). The timer shows the time between its last two interruptions and
keeps it until the next one, as a real timer does; the ball starts with its centre in the beam, so the first period is
the second turn. Events `gate` (an interruption, with the period; the first pass that misses the beam, «the timer keeps
its last period»); measurable `T_gate` (the timer's display), null before the gate's second interruption («not reached
yet») and null with its reason in `meas_note` («no period: the ball has passed between the beam and the axis») when the
ball has left the beam before the timer had a period. The lab's instrument «Light gate: its timer's last period» reads
`T_gate`. A lab point now stops 0.5 s after the world's new event `ready` (the turns timed and the gate's display
settled: its first period, or the pass that shows there will be none), so a one-turn point shows the gate's first
period; and the paper circle's radius is now the lab's first control (the first build, which ran 2.2 s past the turns
timed, failed `demo_screens.mjs`'s 20 s wait for a point played after the stopwatch's check, which moves the first
control: from 0.5 m to 1.0 m that point lasted 22.1 s; it now moves the radius on the 0.5 m thread, 13.7 s).
Explore's readout «Turn T» stays the run's own turn (the ball centre's passes over the start's mark), now said so in the
README; the view draws the gate where it is (the vertical beam from the paper to the receiver on its arm, a point seen
from above) and writes the timer's last period and the pass it ends at the top left («kept: the ball passes between the
beam and the axis» once it misses; on a narrow scene «(kept)»). The Watch caption no longer says «by the light gate» for
the first turn (the gate cannot time it). README EN/RU §1–§3, §5, §7 and the drawer's approximations state the gate.

Verified:
* closed forms (`test_the_light_gate_against_its_closed_forms`): on a drag-free circle through the beam the edge leads
  the pass by 2·asin(r_b/2r₀)/φ̇ and the period is the turn (within 10⁻⁹ of it); on a circle 8 mm inside the beam the
  lead is acos((r² + r₀² − r_b²)/2rr₀)/φ̇; a circle 12.8 mm inside is never seen;
* the spiral (`test_the_light_gate_on_the_spiral`, `out/gate_probe.txt`): the edge leads by √(r_b² − d²)/v within 1 %;
  the steel ball on 0.5 m at 0.20 m stays in the beam for 21 passes, its gate periods within 0.2 ms of its turns; the
  wooden ball leaves the beam at its 4th pass and the timer keeps its 3rd turn's 1.3693 s;
* the lab's 48 set-ups at the turns timed (`out/built_numbers.json`, `test_built_ways_of_the_bench`): the gate shows a
  fresh period on 31, a kept one on 14 (13 wooden; 1 steel: 1.0 m / 0.25 m from its 19th pass), none on 3 (the wooden
  ball on 1.0 m at 0.25 m misses at its 2nd pass); the review's half-plane read all 48. The kept periods put m·4π²r/T²
  −1.7 … +6.5 % off m·g·r/h (way 7, new in README §2);
* Explore «Conical pendulum» over 30 s (`test_built_cone_readouts_and_the_gate`): the wooden ball leaves the beam after
  0–12 turns on 8 of its 9 set-ups, the steel ball after 4–20 turns on 3 of 9 (the review's «Turn T for 30 s» is the run's
  own turn, labelled so, and the gate drawn beside it);
* the README's way 4 recomputed where the gate reads: its first period within 0.045 % (steel, 8 of 8) and 0.91 % (wood,
  7 of 8: the moment its sphere first touches the beam shifts as it drifts inwards); after 20 turns the steel ball within
  0.097 % on 7 of 8; way 1 2.4–17 % where the period is fresh; the lab's «Computed for this bench» from the gate's first
  period on 15 of 16 set-ups: 0.99967 (ratios 0.99089–0.99977), `test_the_lab_s_computed_slope_is_the_readme_s`;
* the browser: `s04_screens.mjs` checks the gate's display, drawn and clear of the turn counter and the cone's labels
  (EN and RU at 1280×800 and 390×844: 58 of 58 checks each, `out/browser_s04_screens_*.txt`); `demo_screens.mjs` for s04 at
  both sizes: EN 484 of 484, RU 514 of 514 (`out/browser_demo_screens_*.txt`)
* mutants G1–G5 (the touch at 2 r_b, the edge at the centre's pass, no kept period, the beam a point on the paper, the
  beam at r₀ − r_b), W10 (the stop at the turns timed) and W12 (the slope from the centre's pass): killed.

### S-2 (should-fix) «The air at rest» was not stated in S04 — **fixed** (stated and labelled; the band a hypothesis → STATUS)

The engine's `validity` (`core.mechanics.oscillators.ABOUT`) now says «a fluid at rest at every instant (the fluid's
motion set up by the bob's earlier passes, its wake met again and a swirl built up along a circle, is not modelled: it
changes the bob's speed through the fluid, and so the drag, after the first pass)», and the module's docstring likewise
(the engine states no sign: on a plane swing's return the wake meets the bob head-on, on a circle it moves with it).
S04 states it in the drawer («still air: … the shrinking shown after many turns is this model's (probably an upper
value), not a prediction to its digits; a rough estimate (a hypothesis, not computed): 6–50 % less drag after 20 turns
of the steel ball on the 0.5 m thread») and in README EN/RU §5 (its first item), the review's estimate given as a
hypothesis; the numbers built on it are labelled as the model's: the `turns` and `wood` captions («After 20 turns in
still air (the model's): …»), README §1 («the numbers of the model in still air (§5)», «still air»), §5's bands (under
the still-air item).

Verified: the review's estimate re-derived before use (rule 5): the drags take 3.80 mJ at ≈ 0.92 m/s in 20 turns, an
impulse of 4.1 mN·s; in a ring of air 0.1 × 0.1, 0.2 × 0.2, 0.3 × 0.3 m around the 1.257 m circle (15.1, 60.5, 136 g of
air at 1.204 kg/m³) it turns at 0.27, 0.068, 0.030 m/s (29.7, 7.4, 3.3 % of 0.92 m/s), the drag (∝ (U − u)²) lower by
51, 14, 6.5 %; molecular diffusion over 27 s, √(νt) = 2.0 cm. It stays a hypothesis (no flow solver; turbulent mixing
and the table's friction would spread and take the momentum), recorded once in `STATUS.md` (V58, S04's items). The
engine's ru.json entry replaced; `test_i18n_engine.py` and the world's i18n tests pass (engine: 458 with the layer, code and cylinder tests; `tests/test_i18n.py -k "not every_text_a_world_sends or
s04_circular_motion"`: 82 passed, `out/tests_i18n.txt`; s04's msgids without RU: 0 of 260).

### S-3 (should-fix) README: Explore's two forces «within 0.1 % / 0.3 %» — **fixed** [error in earlier]

README EN/RU §1: «over the 30 s they agree within 0.12 % for the steel ball and 1.2 % for the wooden one, within 0.09 %
and 0.32 % at the end: a turn's mean T against the h at its end on a fast spiral, the sway after the drag-free start,
the ball's own size, the air's buoyancy and the air it carries along».

Verified on the new build, every frame after the first turn of all 18 points (`out/built_numbers.json`): steel
0.1215 %, wood 1.1471 % at any frame; 0.0934 % and 0.3200 % at the last (the review's 0.122, 1.147, 0.093, 0.320; the
readout is unchanged by the processing). `test_built_cone_readouts_and_the_gate` asserts them to the README's digits;
the fast test on the quick points asserts 0.13 % and 1.2 %.

### S-4 (should-fix) Eight mutants of `oscillators.py` survived — **fixed**

New tests in `lfphys/tests/test_oscillators.py`, each against a form written in the test:
* `test_the_tension_in_a_fluid_against_the_bob_s_own_equation` (steel and glass in water, 40°): the bottom's
  (m + C_A m_f) l w² + (m − m_f) g with w² from the energy with I + I_A, the turning points' (m − m_f) g cos θ₀ (E1, E2);
* `test_the_conical_pendulum_in_a_fluid` (steel in water, 30°): φ̇² = G/((I + I_A) cos θ), the period, the tension, the
  integrated circle kept to 10⁻⁹ and its laps (E9, and E1, E2 again);
* `test_the_history_bound_s_kernel_constant`: K = 6a²√(πρμ), the integral's exact 2A√t for a constant acceleration, the
  force and the bound as K times the integrals of the swing's own acceleration (E10);
* `test_stokes_s_oscillating_sphere_against_lamb`: Lamb's eq. (26) written out, its friction 6πμa(1 + βa) → 6πμa as
  σ → 0 (E12);
* `test_the_refusal_times_are_the_first_crossings`: the max. load reached after a blow and a coil closing after a pull,
  each refusal's t against the first crossing found on the same motion run without the check (forces sampled every
  0.5 ms on 201 points of the coil, then Brent), within 10⁻⁸ s (E13, E14; the old test started above the max. load, so
  the event's direction never mattered);
* `test_a_release_with_a_speed_towards_the_vertical`: the angle falls at once; the swing equals `run` with the velocity
  written out; its amplitude from the energy (E18).

Verified (`out/mutants_after.txt`, on a copy): the review's E1, E2, E9, E10, E12, E13, E14, E18 killed; all 29 of the
review's 30 mutants that still apply killed (W2's line is gone: the pull is the engine's now; W2b replaces it, killed);
with the processing's own 12, 41 of 41 killed. `test_oscillators.py` 34 passed, the engine's i18n, layer, code and
cylinder tests 458 passed; the whole engine suite 3880 passed, 23 skipped in 61 min 37 s (the 4 warnings are scipy's in
`test_kerr_newman.py`); `lfphys/` unchanged during it.

### S-5 (should-fix) README numbers that no test asserted — **fixed**

New or extended world tests: `test_the_lab_s_computed_slope_is_the_readme_s` (the slope 0.99967, its range
0.99089–0.99977, 15 of 16, the dynamometer's 0.99985 and 0.99828, on the lab's grid as the atlas passes it: the old test
passed empty values and so one set-up); `test_the_readme_s_stated_values_on_a_quick_point` (the history bound 1.07 over
the first 10 turns, the Earth's 1.3·10⁻⁵ against Ω sin φ / φ̇, way 5 from the stopwatch's 0.1 s: ±7.4 %, ±15 %, ±10 %,
±1.5 %); `test_built_checks_are_the_readme_s` (over every built point: the drag-free turn ≤ 3.3·10⁻¹², the energy
balance ≤ 2.3·10⁻¹⁰, the history bound 0.4–2.9, the cut ≤ 3.5·10⁻¹⁷ m and 10⁻¹²); `test_built_ways_of_the_bench` (the
ways with the gate: 2.4–17 %, 0.05 %, 0.9 %, 0.1 %, the kept periods −1.7 … +6.5 %, 31 / 14 / 3).

Verified: the review's W4, W5, W6, W9 killed (`out/mutants_after.txt`).

### N-1 (nit) «The ball's spin does not change its flight's plane» — **fixed**, with a corrected number

The review's script (`scripts/magnus_cut.py`, four set-ups at 90°) run on all 16 set-ups of «Cut the thread»
(`response_checks/magnus_cut_all.py`): the landing leaves the velocity's vertical plane by at most 4.6 µm (the review's
number), but it also moves along the flight by up to 13.6 µm (the wooden ball at 0.20 m), together **14.4 µm**: the
suggested «less than 5 µm» counts only the first. The drawer now says «its Magnus force would move the landing by less
than 0.02 mm, computed», README EN/RU §5 «at most 14 µm, 4.6 µm out of the velocity's plane» with its source.

### N-2 (nit) The engine's stated energy balance was exceeded at 45° — **fixed** (the statement)

`validity` now states «the energy balance within 2·10⁻⁸ of E₀ over 100 periods with drag» (the default tolerance kept:
lowering it would change every run of S12 and S04), and the claim is tested
(`test_the_stated_energy_balance_over_100_periods_with_drag`: steel at 1 m from 10° and 45° with both drags, 100
periods, < 2·10⁻⁸; the review measured 9.7·10⁻⁹ and 1.07·10⁻⁸). S04's check uses the stated 2·10⁻⁸ as its tolerance
(measured ≤ 2.28·10⁻¹⁰, README §4).

### N-3 (nit) The dynamometer's pull was computed in the world — **fixed** (in the engine)

New `Pendulum.static_pull(theta_deg, *, angle_deg=0)` in `core.mechanics.oscillators`: the pull at the bob's centre, at
a given angle above the horizontal, that holds the pendulum at rest, from the moments about the pivot
(G sin θ = F l cos(θ − α)), and the tension from the bob's balance along the thread (T = (m − m_f) g cos θ +
F sin(θ − α)); refused without a moment against the weight's (`oscillator.bad_input`) and for a thread it would slacken
(`oscillator.slack`). The world's `F_hold` is `static_pull(θ₀)["F"]` (the same numbers: 0.28850 N steel, 0.025686 N
wood). Tested (`test_the_static_pull`): (m − m_f) g tan θ and (m − m_f) g / cos θ level, (m − m_f) g sin θ and cos θ
across the thread, in vacuum, air and water; a rod's own weight in the moment; a rod pushing above the horizontal; the
refusals. Mutants E19–E21 and W2b killed.

### N-4 (nit) Two README wordings of way 1 — **fixed**

«the ball's centre circles 64 mm above the paper» (asserted: H − h₀ = 64 mm, its bottom 52 mm); the range is now that
of the gate's fresh periods, «2.4–17 %» (the run's own turn gives 2.30–17.17 %, the review's numbers; with the real
gate read as a student reads it, 2.39–17.04 %), asserted by `test_built_ways_of_the_bench`.

### «Noted, not a finding»: way 1's −12.3 % against the design's −4.72 %

Carried into the design's notes after the implementation (the text for the integrator in PA2's notes).

## For `../../STATUS.md` (V58, S04's items; the integrator numbers them)

* [neutral] still air: the wake met again and the swirl are not modelled; the review's estimate (6–50 % less drag
  after 20 turns of the steel ball on 0.5 m) is a hypothesis; closes with a flow computation or a measured spiral;
* [neutral] the light gate's geometry is an assumption of the bench (a vertical beam through the start position, from
  the paper to a receiver halfway up, the beam a line);
* [neutral] the lab's «Measure» refuses a row while an instrument gives no number (the framework's rule, as S46's «OL»):
  at a one-turn point the student moves the cursor past the gate's second interruption; on the wooden ball at
  1.0 m / 0.25 m (3 of 48 points) the gate never gives a period and no row can be recorded there.

## Files changed by this processing (paths from the repository's root)

`lfphys/lfphys/core/mechanics/oscillators.py` (`validity`, the docstring, `Pendulum.static_pull`),
`lfphys/tests/test_oscillators.py` (nine tests), `lfphys/lfphys/locales/ru.json` (the `validity` entry replaced, two
added); `visualizations/s04_circular_motion/`: `viz.py`, `engine/bench.py`, `web/view.js`, `locales/ru.json`,
`locales/en.json`, `README.md`, `README.ru.md`, `tests/test_s04_circular_motion.py`, `tests/s04_screens.mjs`;
`docs/images/s04_circular_motion.jpg` and `docs/images/posters.json` (the poster re-made: its key is the `turns`
recording's); this folder's `RESPONSE.md` and
`response_checks/`; `reviews/README.md` (the registry's row).
