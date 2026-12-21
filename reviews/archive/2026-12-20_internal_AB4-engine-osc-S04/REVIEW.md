# Internal review R-AB4a-OSC-S04: engine step E-OSC and the school world S04 `s04_circular_motion`

**Status: awaiting processing.**

Reviewer: an internal agent that wrote none of the reviewed code (2026-12-20). Scope (the owner's rule of 2026-11-28,
reviews of what is new only): the difference between the repository at 6f39e5a and the AB4-a snapshot of 2026-12-20,
without S12 (`s12_oscillations`, reviewed separately) and without `visualizations/runs/`:

- E-OSC: `lfphys/lfphys/core/mechanics/oscillators.py` (new), `lfphys/lfphys/theories/models/drag_cylinder.py` (new),
  `lfphys/tests/test_oscillators.py`, `lfphys/tests/test_drag_cylinder.py` (new), `lfphys/sources/oscillators_2026-12-19.md`
  (new), the codes `oscillator.*` and `drag_cylinder.re_range` in `lfphys/lfphys/codes.py` and `lfphys/tests/test_codes.py`,
  `lfphys/lfphys/core/mechanics/__init__.py` (docstring), the RU entries in `lfphys/lfphys/locales/ru.json`;
- S04: `visualizations/s04_circular_motion/` (all files), `visualizations/planned.json`,
  `visualizations/player/assets/news.json`, `visualizations/tests/test_checkpoint.py`,
  `visualizations/tests/test_site_registry.py`, `docs/images/posters.json`, `docs/images/s04_circular_motion.jpg`, the
  generated catalogues in `README.md`, `README.ru.md`.

The files as reviewed: `reviewed_files.sha256` (paths from the repository's root).

Environment: Docker image `lfphys-viz`, CPU only (`LFPHYS_NO_GPU=1`), one core, 4 GB cap, the snapshot mounted
read-only at `/lf`, this folder's `out/` writable; the W04 step's private full build of S04 mounted read-only at `/rec`
(its index keys are current for the reviewed code: `out/atlas_ways.json` → `stale_keys: []`). Mutants ran on a separate
copy of the snapshot. Every script below has `--help`; each run takes under 2 min on one core.

Counts: **1 error, 5 should-fix, 4 nits.**

---

## Findings

### E-1 (error) The Watch caption of «wood» says the opposite of what the run computes

Location: `visualizations/s04_circular_motion/viz.py:753` (caption at 14 s of the recording `wood`) and its RU entry
`visualizations/s04_circular_motion/locales/ru.json:78`.

Text: «The same air takes the same share of speed from a ball eleven times lighter: its circle shrinks fast.» (RU: «Тот
же воздух отнимает ту же долю скорости у шарика в одиннадцать раз легче…»).

Evidence: balls of the same size at the same speed meet the same drag force; on a ball eleven times lighter it takes
eleven times the share. Computed independently (`scripts/indep_conical.py --part watch` → `out/indep_watch.json`,
`steel_first_turn`, `wood_first_turn`): over the first turn the steel ball loses 0.199 mJ, 0.69 % of its 28.85 mJ of
kinetic energy, its speed −0.171 %; the wooden ball loses 0.194 mJ, 7.5 % of its 2.57 mJ, its speed −1.88 % (11.0
times the steel ball's share). The caption is shown to school students as the explanation of the recording.

Fix: e.g. «The same air pushes with the same force on a ball of the same size, but this one is eleven times lighter:
each turn takes eleven times as large a share of its speed (−1.9 % in the first turn against −0.17 %), and its circle
shrinks fast.», the same in RU, the numbers asserted by `test_the_watch_captions_are_the_runs_numbers` from the run.

### S-1 (should-fix) The light gate is a vertical half-plane in the computation, a line on the paper in the drawing, and an unstated idealisation; it keeps reading turns no real beam would see

Locations: `visualizations/s04_circular_motion/engine/bench.py:31-32` («The light gate stands at the start's azimuth
(the x axis), its beam across the circle»), `README.md:95` / `README.ru.md:97`, the instrument `gate`
(`viz.py:591`, readout `T_turn` `viz.py:503`), the drawing `web/view.js:191-198` (the beam drawn 4 mm above the paper,
from r₀ − 3 cm to r₀ + 3 cm) and `web/view.js:249`; the poster `docs/images/s04_circular_motion.jpg` shows it.

Evidence: a «lap» is the crossing of the vertical half-plane through the pivot at the start's azimuth (the engine's
event `lap`), at any height and any radius. The drawn gate lies on the paper, 64 mm below the circling ball's centre
(52 mm below its bottom; 0.5 m thread, r = 0.20 m), so the drawn instrument could never be interrupted. A real beam «across the circle» mounted at
the ball centre's starting height is interrupted only while the ball's centre stays within r_b = 12.7 mm of that height.
On the built atlas of Lab work part 1 (`scripts/atlas_checks.py` → `out/atlas_checks.json`, `lab_gate`), at the
«timed» turn the wooden ball has sunk by more than 12.7 mm in 5 of the 48 set-ups (0.5 m / 0.20 m / 20 turns: 20.5 mm;
0.5 m / 0.25 m / 10 and 20 turns: 23.1 and 36.6 mm; 1.0 m / 0.25 m / 10 and 20 turns: 14.1 and 20.8 mm); a beam of the
drawn radial extent (±3 cm) would miss 10 of 48, a vertical beam at r₀ 16 of 48 (the wooden ball moves inwards by up to
102 mm, the steel ball by up to 13.5 mm). Explore «Conical pendulum» shows the gate's «Turn T» for 30 s while the wooden
ball's circle shrinks by up to 50.5 % (`out/atlas_ways.txt`, the `cone` rows), its centre sinking by up to ~0.15 m. The
README's way 4 («after 20 turns the gate's last turn … still agrees») and the lab's column «T (light gate)» rest on
readings of such turns.

Fix: state the gate's geometry and make the computation follow it. Either (a) a horizontal beam across the circle at
the ball centre's starting height (as the README describes): the run gives a gate reading only for passes where the
ball's centre is within r_b of the beam's height (and within the beam's radial extent), otherwise the event «the ball
passes under the beam» and no new «Turn T»; the ways and the README's numbers recomputed on the set-ups where the gate
still reads; or (b) an idealised light curtain (a vertical sheet of light), stated as an idealisation in the drawer and
the README (EN, RU). In both cases draw the gate at the ball's height (scene and view from above), not on the paper.

### S-2 (should-fix) «The air at rest» is not stated in S04, and the air set moving by earlier turns may change the shown shrinkage by tens of per cent

Locations: `viz.py:553-566` (the drawer's approximations), `README.md:115-137` / `README.ru.md:118-140` (§5), the numbers
built on it: the captions of `turns` and `wood` (`viz.py:742-756`), `README.md` §1 (`turns`: −3.22 %, 26 % of
3.80 mJ; `wood`: −28.0 %), §5 (the bands of the thread's diameter and the wood's density), Explore «Conical
pendulum»'s 30 s.

Evidence: the engine takes the fluid at rest at every instant (`oscillators.py:76-77` states «the air's motion set up
by earlier swings (a wake met again)» as not modelled; S04's README and drawer do not say it). On a conical pendulum the
ball passes, every turn, through the air its previous pass set moving 1.36 s earlier (≈ 50 diameters back along the
same path; the path moves inwards by only 0.3 mm a turn), and the azimuthal momentum given to the air accumulates as a
swirl around the circle. An order-of-magnitude estimate from the run's own ledger (hypothesis, not computed by a flow
solver): over 20 turns of the steel ball the drags take 3.80 mJ at ≈ 0.92 m/s, an impulse of ≈ 4.1 mN·s; kept in an
annulus of air of cross-section 0.1 × 0.1 m, 0.2 × 0.2 m or 0.3 × 0.3 m around the 1.26 m circle it gives a swirl of
≈ 0.27, 0.07 or 0.03 m/s (29, 7.4, 3.3 % of the ball's speed), i.e. a drag lower by roughly 50, 14 or 6.5 % (drag ∝
(U − u)²). Molecular diffusion over the 27 s spreads momentum by only ~2 cm, so the smaller annuli are not excluded.
The first turn (fresh air) is not affected; the 20-turn and 30 s numbers are. They are quoted to three or four digits
as «the runs' numbers», without the reader being told they are a quasi-steady model's in still air.

Fix: add the idealisation to the drawer and to §5 (EN, RU) and to the engine's `validity` (which now says only «a fluid
at rest»): «the air around the circle is taken at rest at every turn: the ball's own wake met again each turn and the
swirl it builds up are not modelled; they lower the drag after the first turn, so the computed shrinkage is the
quasi-steady still-air model's (an upper value), not a prediction to its digits»; give the estimate's band; record the
open item once in `STATUS.md`. The captions may keep their numbers if worded as the model's.

### S-3 (should-fix) README: Explore's two forces «agree within 0.1 % (steel), 0.3 % (wood)» — the screen shows up to 0.12 % and 1.15 %

Location: `visualizations/s04_circular_motion/README.md:36` and `README.ru.md:36`; the test
`tests/test_s04_circular_motion.py:249-253` checks only two quick points' last frames at 0.5 %.

Evidence: every frame after the first turn of the built atlas «cone» (`scripts/atlas_ways.py` → `out/atlas_ways.json`):
the readout m·4π²r/T² against m·g·r/h differs by up to 0.122 % for the steel ball (1.0 m, r/l 0.6) and 1.147 % for the
wooden ball (1.0 m, r/l 0.6); only the last frame (30 s) stays within 0.093 % and 0.320 % (the wood's 0.32 % itself is
above «0.3 %»). The difference is physical (a turn's mean T against the h at its end on a fast spiral, and the sway after
the drag-free start), only the README's range is wrong.

Fix: give the computed ranges over the screen («within 0.12 % for the steel ball and 1.2 % for the wooden one during the
30 s; 0.09 % and 0.32 % at the end»), EN and RU; assert them on the built atlas over every frame.

### S-4 (should-fix) Engine tests: the tension in a fluid, the conical closed forms in a fluid, and the refusal times are not tested; eight mutants of `oscillators.py` survive its tests (one is caught only by S04's)

Locations: `lfphys/tests/test_oscillators.py:73-96` (the conical pendulum: vacuum only), `:170-190` (the tension:
vacuum only), `:269-291` (the spring's refusals: codes only), `:193-200` (the bands); `oscillators.py:396-397` (`_tension`),
`:374-389` (`conical_rate`, `conical_tension`), `:745` (Basset's K), `:260-271` (`stokes_sphere`), `:1133-1139`
(events), `:424` (`release`'s speed).

Evidence (`scripts/mutants.py` → `out/mutants.jsonl`; each mutant run against `tests/test_oscillators.py`,
`tests/test_drag_cylinder.py`, `tests/test_codes.py::test_oscillator_codes`, and, where marked, S04's 15 fast tests; the
built-atlas tests cannot judge a mutant, whose changed code makes every built key stale):

| mutant | what changes | result |
|---|---|---|
| E1 | the tension without the added mass's part (m l w² for (m + C_A m_f) l w²) | survives the engine's and S04's tests |
| E2 | the tension's weight without the buoyancy (m g cos θ for (m − m_f) g cos θ) | survives both |
| E9 | `conical_rate` with I instead of I + I_A | survives the engine's tests; killed only by S04's |
| E10 | Basset's constant halved in `history_bound` | survives both |
| E12 | `stokes_sphere`'s friction without its 1/(β²a) term | survives |
| E13 | the spring's max-load event's direction reversed (refused only when the force falls back, at a wrong t) | survives |
| E14 | the coil-closing event's direction reversed | survives |
| E18 | `release`'s speed towards the vertical reversed | survives |

How much E1/E2 matter (`scripts/engine_checks.py` → `out/engine_checks.json`, T1): in air 2.4·10⁻⁵ / 1.0·10⁻⁴ (steel)
and 2.7·10⁻⁴ / 1.2·10⁻³ (wood) of the tension, in water 1.9 % / 9.9 % (steel) and 5.3 % / 45 % (glass); the engine's
tension itself is right (the bottom of a 40° swing against the bob's own equation of motion written in the script:
≤ 1.8·10⁻¹¹ in air and water). The tension is a computed result of a core function shown by S04 (the dynamometer in the
thread) and the slack refusal rests on it.

Fix: add to `test_oscillators.py`: the tension at the bottom and at the turning points of a swing in water against
(m + C_A m_f) l w² + (m − m_f) g cos θ (w² from the energy with I + I_A); the conical rate, period and tension in water
against the closed forms and the integrated circle; the refusal times of `max_load` and `coils_closed` against the first
crossing found independently (e.g. the modal solution's end force sampled finely); `history_bound`'s K against
6a²√(πρμ) and its value for a known acceleration history; `stokes_sphere`'s friction against Lamb's eq. (26) and its
steady limit 6πμa (σ → 0); a release at θ₀ ≠ 0 with a speed towards the vertical (the angle decreasing at t = 0).

### S-5 (should-fix) World tests: README numbers that no test asserts (four mutants of S04 survive)

Locations: `visualizations/s04_circular_motion/tests/test_s04_circular_motion.py:117` (the lab's «Computed for this
bench» only bounded 0.99 < k ≤ 1), README §1 (0.99974, ratios 0.99740–1.00067), §5 (history bound 0.4–2.9, 1.07; Earth
1.3·10⁻⁵), §2 way 5 (±7.4 %, ±15 %, ±10 %, ±1.5 % from the stopwatch's 0.1 s).

Evidence: the mutants W4 (the slope with h₀ instead of the h at the gate), W5 (the history bound over 5 turns instead
of 10), W6 (the stopwatch's error 0.2 s), W9 (the Earth's estimate with cos φ) all survive S04's 15 fast tests
(`out/mutants.jsonl`; the 8 built-atlas tests check only what the build holds: the ways, the checks' ✓, the
captions). The numbers themselves are right: the slope 0.99974 and the ratios 0.99740–1.00067 reproduce independently (`out/indep_ways.json`, `slope_bench`), the history bound 0.379–2.883 and the other checks' values are
read off the build (`out/atlas_checks.json`).

Fix: assert each README number from the run or the built atlas (the slope and its range from `lab_reference`, the
history check's range over the built points, the stopwatch's error in the instruments against the README's way 5, the
Earth's estimate against Ω sin φ / φ̇).

### N-1 (nit) «The ball's spin … does not change its flight's plane» is not true; its size is

Locations: `viz.py:563-564`, `locales/ru.json:148`, `README.md:135-136`, `README.ru.md:137-138`.

Evidence: at the cut the ball keeps the pendulum's angular velocity w (1.85 rad/s at 0.5 m / 0.20 m, its vertical part
φ̇ sin²θ = 0.74 rad/s, spin ratio S = r_b/l = 0.0254); the vertical part gives a horizontal Magnus force across the
velocity. Flown again by `core.mechanics.fly` with the engine's `theories.models.magnus.Magnus` (Zhou, Zhang & Xu's
lift; `scripts/magnus_cut.py` → `out/magnus_cut.json`): the landing leaves the velocity's vertical plane by 0.42 µm
(steel) and 4.6 µm (wood) at r = 0.20 m, the flight's angle to the radius changes by 0.0003° and 0.003°, far below
every readout.

Fix: «the ball's spin after the cut is not followed (its Magnus force would move the landing by less than 5 µm,
computed)».

### N-2 (nit) The engine's stated numerical error of the energy balance is exceeded at 45°

Location: `oscillators.py:165` (`validity`: «the energy balance within 10⁻⁸ of E₀ over 100 periods with drag»); the test
`test_oscillators.py:138-168` runs 20.5 periods at 2·10⁻⁸.

Evidence (`out/engine_checks.json`, T2; 1 m, 25.4 mm ball, Morrison's and Sucker & Brauer's drags, 0.3 mm thread, 100
periods): steel from 10°: 9.7·10⁻⁹; steel from 45°: 1.07·10⁻⁸; wood 5.4·10⁻¹⁰ and 9.7·10⁻¹⁰.

Fix: state «within 2·10⁻⁸» (or lower the default rtol) and test the stated claim over 100 periods.

### N-3 (nit) The dynamometer's pull is computed in the world, not by the engine

Location: `viz.py:214` (`F_hold = G·tan θ₀ / l` from the engine's coefficient G), `README.md:100-101` («from the engine's
pendulum (the torques … about the pivot)»), `README.ru.md` likewise.

Evidence: the static moment balance is written in the world (correct: 0.28850 N steel, 0.025686 N wood, reproduced in
`out/indep_ways.json`); `LAYERS.md` §2 rule 5 asks the world to take its physics from the engine.

Fix: an engine function (e.g. `Pendulum.static_pull(theta, direction)`, tested against the closed form), or the README's
wording «the static moment balance about the pivot with the engine's G».

### N-4 (nit) Two README wordings of way 1

Location: `README.md:73`, `README.ru.md:74`.

Evidence: «2.2–17 % over the grid» — the build gives 2.30–17.17 % (`out/atlas_ways.json`, `lab_FH_vs_Fg_range_pct`);
«the ball circles 64 mm above the paper» — that is its centre (64.3 mm, `out/indep_ways.json`); its bottom is 52 mm
above the paper.

Fix: «2.3–17 %», «its centre circles 64 mm above the paper».

---

## What was confirmed (with numbers)

**S04's numbers reproduce by an independent method.** `scripts/indep_conical.py` writes the rigid body (zero spin about
the thread, I = m(l² + 2r_b²/5) + C_A m_f l²) in spherical coordinates with its own Morrison and Sucker & Brauer
formulas, its own Gauss–Legendre on 200 nodes, Somigliana's WGS 84 gravity (9.815709 m/s²) and scipy's Radau (an
implicit method, not the engine's DOP853), and flies the cut with its own drag, buoyancy and added mass. Against the
README and captions (`out/indep_*.json`):

| quantity | README / caption | independent |
|---|---|---|
| `turns`: first turn by the gate | 1.3581 s | 1.358053 s |
| after 20 turns (t, r, h) | 27.20 s, 0.1936 m (−3.22 %), 0.4610 m | 27.2001 s, 0.193563 m (−3.219 %), 0.461014 m |
| energy lost, the thread's part | 3.80 mJ, 0.99 mJ, 26 % | 3.801 mJ, 0.994 mJ, 26.1 % |
| `wood` after 20 turns | 0.144 m (−28.0 %) | 0.144038 m (−27.98 %) |
| drag-free circle vs 2π√(h/g) | +0.024 % | +0.0244 % |
| first turn vs drag-free circle | +0.009 % steel, +0.09 % wood | +0.0085 %, +0.094 % |
| `cut` at 90° | 9.49 cm, 90.03°, fall 5.2 cm | 9.4927 cm, 90.0298°, 5.171 cm |
| cut, all marks, both balls (r 0.20) | 90.00–90.33° | 90.001–90.334° |
| thread 0.2 / 0.5 mm, no thread (steel) | −3.04 / −3.55 / −2.39 % | −3.0405 / −3.5513 / −2.3936 % |
| wood: thread 0.2 / 0.5 mm; ρ 600 / 900 | −26.8 / −30.1 %; −31.4 / −23.1 % | −26.78 / −30.14 %; −31.37 / −23.05 % |
| way 1 (H for h), one turn | −12.3 % | −12.27 % |
| way 2 (wood, 20 turns by hand) | −2.8 % vs h₀, +1.6 % vs h then | −2.80 %, +1.55 % |
| way 2 (steel, 20 turns) | within 0.7 % | −0.35 % |
| way 3: pull, tension; wood's pull | 0.2885 N, 0.721 N; 0.0257 N | 0.288499 N, 0.72122 N; 0.025686 N |
| lab slope over 16 set-ups | 0.99974 (0.99740–1.00067) | 0.999737 (0.997398–1.000672) |
| Stokes's C_A at this rate, dT | 0.95; 3.5·10⁻⁵ steel, 3.9·10⁻⁴ wood | 0.952; 3.47·10⁻⁵, 3.88·10⁻⁴ |

The air's data used (ρ 1.20411 kg/m³, μ 1.81341·10⁻⁵ Pa·s at 20 °C) agree with the ideal gas (1.20410) and
Sutherland's law (1.81332·10⁻⁵). The ball's Reynolds number at the start 1560 («about 1560»).

**The built atlas** (all 82 points; `out/atlas_checks.json`): the drag-free turn against 2π/φ̇ within 3.3·10⁻¹² (README
≤ 3.3·10⁻¹²), the energy balance ≤ 2.28·10⁻¹⁰ (README ≤ 2.3·10⁻¹⁰), the cut against `angle_flight` ≤ 8.8·10⁻¹³, the
flight's energy ≤ 5.2·10⁻¹², the history bound 0.379–2.883 (README 0.4–2.9); the lab's ways (`out/atlas_ways.json`):
the gate with r, h of the ball's centre within 0.047 % (steel) and 0.269 % (wood) (README 0.05 %, 0.3 %), 20 turns by
hand against h₀ −0.40 … −5.01 % (wood), −0.05 … −0.65 % (steel) (README 0.4–5 %, within 0.7 %); the dynamometer
slopes 1 − ρ_air/ρ_ball = 0.99985, 0.99828.

**The engine** (`out/engine_checks.json`): the tension at the bottom of a swing in air and in water against the bob's
own equation of motion ≤ 1.8·10⁻¹¹; the double pendulum's slow mode by an independent 2 × 2 eigen-solution within
3·10⁻⁸ of `double_pendulum_correction`, and «≈ 0.08 (r/l)³» holds (0.079 at 1 m, 0.0787 at 0.5 m, 0.0726 for 60 mm at
0.25 m; 1.25·10⁻⁴ there as the sources record says); a release beyond 90° in water from rest refused
(`oscillator.slack`). The physics was checked by hand: du/dt = w × u with (I + I_A) dw/dt = τ⊥ is exact for the
axisymmetric body with zero spin (Euler's third equation keeps ω₃ = 0; a thread transmits no torque about its axis, so
the zero spin, not the co-rotating body, is the right idealisation); the drag torques −½ρC_dAl³|w|w and
−½ρd|w|w∫C_d s³ ds; the added moment C_A m_f l²; the tension (m + C_A m_f)l|w|² + (m − m_f)g cos θ; the energy
ledger's terms; the conical rate φ̇² = G/((I + I_A) cos θ); the spring's wave equation in the support's frame with M y''
on the end (the added mass reacts to the absolute acceleration), the modes x tan x = m_s/M with their weights, the
lab-frame transfer function of harmonic balance (re-derived: the same expression), the chain's lumping; Lamb's Oseen
drag as C_D = 8π/(Re(½ − γ − ln(Re/8))) and his check values 4.306, 3.479; the rewriting 1/(2500/Re + Re/1100) =
0.0004Re/(1 + Re²/2.75·10⁶).

**Sources and quotations** (`scripts/quotes_check.py` → `out/quotes_check.txt`; my own downloads, generic user agent,
kept outside the repository): Martin (2002), KIT 1000034868, the same file (sha256 dd57984454c003a4…): the Fig. 7 legend,
eq. (18), «The original drag coefficient (Sucker and Brauer [19]) is cD=cF (from eqn. (18), with xS=1, xN=1)», the
Newton range 10³–10⁵, the axis 10⁻¹–10⁷, ref. [19] — all found; Sucker & Brauer's DOI 10.1007/BF01681556 confirmed by
Crossref (Wärme- und Stoffübertragung 8, 149–158, 1975); Lamb, Hydrodynamics, FOURTH EDITION 1916 (Internet Archive
`hydrodynamics02lambgoog`): Art. 343's condition and check values, Art. 102's «2/π (= ·6366)», Art. 68's added mass of a
cylinder, Art. 356's «instead of ½ as in the case of a frictionless liquid» — all found; White, Fluid Mechanics 3rd ed.,
Tables 7.2 and 7.3 on the page images of Wassgren's ME 309 notes (pages 975–976, the same file, sha256
345b5859a7d269b7…): «Elliptical cylinder 1:1 Laminar 1.2», «Disk 1.17», both «at Re ≥ 10⁴» — read. The correlation is
used as printed (no value tuned to a published number); assumed values (thread 0.3 mm, band 0.2–0.5 mm; wood 700 kg/m³,
band 600–900; balance, dynamometer divisions) are stated with their bands.

**Tests** (`out/tests_engine.txt`, `out/tests_s04.txt`): the engine's 45 tests and S04's 23 (15 fast, 8 on the built
atlas) pass on the snapshot. Mutants killed (`out/mutants.jsonl`): E3 (I without 2r²/5), E4 (s² for s³), E5 (one Re
for the thread), E6 (thread to the ball's centre), E7 (Re on the radius), E8 (slack event's direction), E11 (the
sphere's I_c in the double pendulum), E15 (the chain's end node), E16 (the spring's inertial forcing), E17 (harmonic
balance's 8/3π), D1 (1.18 → 1.20), D2 (range to 2·10⁵), D3 (Lamb's ln), W1 (cut velocity 10 ms late), W2 (pull without
buoyancy), W3 (F_cone with h₀), W7 (dynamometer 0.9 T), W8 (thread 0.33 mm). Survivors: S-4 and S-5.

**Texts**: EN and RU READMEs carry the same numbers (`scripts/readme_numbers.py` → `out/readme_numbers.txt`: 288 against
287, the one difference «0 points refused» ↔ «отказанных точек нет»); the RU catalogue's
entries checked by sample read the same as the EN; no `/tmp` or host paths in the reviewed files; SPDX lines in every
new `.py`, `.js`, `.mjs`; «the owner», no gendered pronouns in the new texts; layers as `LAYERS.md`: the equations of
motion in the core (`oscillators` imports no `theories`), the correlations in `theories.models.drag_cylinder` (with its
`conflicts`); the world orchestrates (segments of whole turns restarted at the gate, the cut) — except N-3.

**Noted, not a finding**: way 1 reads −12.3 % instead of the design's −4.72 % because the world puts the paper 10 mm
under the *hanging* ball (the wooden ball would otherwise reach it); the world step's report gives the reason, and the
design's notes after the implementation should carry it.

Not reviewed: the browser behaviour of `web/view.js` (its code and the poster were read, no browser was run), S12, the
site's build.

## How to reproduce

From the repository root, the image `lfphys-viz`, `LFPHYS_NO_GPU=1`,
`PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys`, the repository at `/lf` (read-only is enough except
`out/`), a private build of S04 at `/rec` for the atlas scripts, working directory `/lf/visualizations`
(`F=/lf/reviews/2026-12-20_internal_AB4-engine-osc-S04`):

```
python3 $F/scripts/indep_conical.py --part watch  --out $F/out/indep_watch.json     # also bands1, bands2, bands3, ways
python3 $F/scripts/atlas_ways.py   --rec /rec --out $F/out/atlas_ways.json  > $F/out/atlas_ways.txt
python3 $F/scripts/atlas_checks.py --rec /rec --out $F/out/atlas_checks.json > $F/out/atlas_checks.txt
python3 $F/scripts/engine_checks.py --out $F/out/engine_checks.json > $F/out/engine_checks.txt
python3 $F/scripts/magnus_cut.py    --out $F/out/magnus_cut.json    > $F/out/magnus_cut.txt
python3 -I $F/scripts/quotes_check.py --martin <dl>/martin.txt --lamb <dl>/lamb.txt --out $F/out/quotes_check.json
python3 $F/scripts/readme_numbers.py --out $F/out/readme_numbers.json
python3 $F/scripts/mutants.py --ids E1            # on a writable COPY of the repository mounted at /lf; --list
```
