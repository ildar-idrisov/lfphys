# Response to review R-S12 (AB4-a): the school world `s12_oscillations`

**Processed 2026-12-20** by step PA3, a subagent that wrote neither the review nor the reviewed world (`../../README.md`,
rule 1 for responding). Worked in a snapshot of the repository (6f39e5a + E-OSC as processed by PA2 + W12 + this
processing); the integrator merges it. The review's text and scripts are kept as delivered; its scripts needed no path change after the move (they take the snapshot, the review folder and a build as arguments and name no folder of the review).

**Decisions: 16 of 18 findings fixed (E-1, S-1 … S-9, N-1 … N-5, N-7), N-6 fixed in part (the line removed, the
parabola kept with its reason), N-8 deferred to the framework's owner with a reason (STATUS).** Three findings went
further than the review asked, because the data read in processing showed more: S-2 (LD's own measuring example puts
the springs' initial tension at about zero, which the world had at 0.20 N: [error in earlier]), S-4 (a disc-specific
oscillating-flow law was searched for and not found at this bench's frequency parameter; the plates' band is shown per
point and in the refusals), S-1 (the thread's mass changes the `decay` caption: the two first periods are no longer
equal). The engine gains, beyond PA2's: `helical_coil`, `Spring.wound` and `Spring.self_stretch`,
`SpringOscillator.static_profile`, `quadratic_damping_loss`, the code `oscillator.spring_slack`,
`drag_cylinder.KC_PLATES_1958` with `plate_drag_ratio` (the behaviour of every existing function unchanged). Status
per item as `AGENTS.md` §3.11.

## Environment and checks

Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`, `OMP_NUM_THREADS=1`), `--cpus` ≤ 2, `--memory` ≤ 4 GB,
`--cpuset-cpus` within 0–3, containers `lf-ab4-pa3-*`, after the host's small-class gates (MemAvailable ≥ 20 GB, load <
10, io < 20); a private server on 127.0.0.1:8713 for the browser tests (Playwright
`mcr.microsoft.com/playwright:v1.58.2-jammy`). The response's checks are in `response_checks/` (each script with SPDX
lines and `--help`; outputs in `response_checks/out/`):

| script | output | what |
|---|---|---|
| `leaflet_fit.py` | `out/leaflet_fit.json` | S-2: LD's measuring example P1.2.1.1 (Table 1 as read): k and the intercept of each spring's line, the bound on its initial tension |
| `s12_numbers.py` | `out/numbers_*.json` | every number of the README and the captions computed by the world's own code (its worlds, kit and the atlas runner) |
| `mutants_after.py` | `out/mutants_after.txt` | the review's ten mutants carried to the processed code and eight more for the processing's changes, on copies |
| the review's `scripts/read_build.py` | `out/read_build_after.json` | the review's own readings on the new build (the strobe's coil top against the support, the power balances, the history bounds) |
| pytest, Node | `out/tests_*.txt`, `out/browser_*.txt` | the engine's related tests and the whole engine suite; the world's tests with and without the build; the shared registry, i18n, checkpoint and restore tests; the READMEs' catalogue; the site's build and check; the browser tests in English and Russian |

Results in brief: the world's tests on the final private build (build 3, code hash 935b814116da, 4.89 MB) **39 passed**
(29 fast, 10 «built»), without a build 29 passed and 10 skipped; step 0 (the reviewed world on PA2's engine) 21 passed, 9
skipped; the engine's related tests 503 passed and **the whole engine suite 3891 passed, 23 skipped** (`lfphys/`
unchanged during it); the shared registry 133, i18n 63 (static and s12's dynamic run), checkpoint/restore 3 passed; the
READMEs' catalogue `--check` clean; the site's build and check 0 failures (136 warnings: the other worlds' recordings
absent, s12's «news.json: not public yet»); the browser tests all passed — `s12_screens.mjs` EN and RU at 1280 × 800 and
390 × 844 (41 checks each), `demo_screens.mjs` EN 686 and RU 728 checks; the mutants **18 of 18 killed**. Two builds
before the final one failed or were superseded, both recorded below (N-1, N-3).

## Findings

### E-1 (error) The Resonance stroboscope drew the support's motion twice — **fixed** [error in earlier]

`ResonanceWorld.advance` now sends the strobe's depths below the coil's top in the support's frame (as `DrivenWorld`
does): `L0·s + static_profile(s) + run.profile(t, s)`, without `− y(t)`; the view draws each phase below the support at
that phase's own height (`Y(ysup, d)`), so the support's motion is added once. One frame for both forced worlds; the
help says the rod and the water are cut off where marked (S-5).

Verified: `test_the_stroboscope_draws_the_coil_from_the_support` (the top's depth 0 at all eight phases; the end's
depth L0 + x_static + (y − z) against the cycle's own y and z rows of the same phase within 10⁻⁹ m) and in the browser
`s12_screens.mjs` (`lay.strobe`): at every frequency of every point the coil's drawn top meets the drawn support (plus
the hook's wire) within 1 px, and its drawn end lies where the run's z puts it within 1.5 px — all passed in English and in Russian at 1280 × 800 and 390 × 844 (41 checks a language, every frequency of the 10 built points). On the
build, the review's `read_build.py`: the coil's top `prof[0]` is 0 at every phase of every frequency of every point (its measure |prof[0] + y| now equals the support's own |y| ≤ Y: the depths are in the support's frame, as `DrivenWorld`'s). Mutant M3 (the old subtraction back) is killed.

### S-1 (should-fix) The massless thread — **fixed**

The thread is given its mass through the engine (`Suspension.thread(d, mass)`: its moment of inertia m_t L²/3, its
weight's moment, its buoyancy and the air it carries as the engine's rod-like suspension): polyamide, 1140 kg/m³, 0.3 mm
(assumed) for the bearing balls, LD's steel wire (7850 kg/m³) for 346 39. The drawer shows per point the thread's mass
and its effect on the period over the band (0.2 mm of polyamide to 0.5 mm of cotton, 1540 kg/m³), and the amplitude
after the run over the same band. Way 7 and the `decay` caption are reworded as the run now gives them.

Verified (`out/numbers_ways1.json`, `out/numbers_watch.json`; tests `test_the_thread_has_its_own_mass`,
`test_way_7_over_the_thread_s_band`, `test_ways_of_the_period_and_length`, `test_the_watch_numbers_are_the_worlds`):
the thread 0.0806 g shortens the small swing's period by 100 ppm (steel) and 1127 ppm (wood) at 1 m (the review's own
closed form without the thread's buoyancy and added mass: 101 and 1133 ppm); the wood's period against the steel's
+0.015 % in the small swing (+0.118 % massless), over the band +0.072 % (0.2 mm polyamide) … −0.26 % (0.5 mm cotton) —
the review's −505 … −4180 ppm reproduced, the sign of way 7 indeed the thread's, now said so; on the gate's twelfth
period at 5° +0.011 %, the same 1 ms reading. The `decay` first periods are 2.0532 s (steel) and 2.0511 s (wood), within
0.1 % (the review's 2.0532 / 2.0511 s confirmed); the wooden bob at 90 s 8.0°, its last period 2.0211 s; the thread's
share of the steel bob's loss stays 41 %. Mutants M5 (0.30 → 0.32 mm) and M11 (the thread massless again) are killed.

### S-2 (should-fix) The springs' own mass and initial tension — **fixed** [error in earlier]

Read in processing (kept outside the repository; hashes in the engine's sources §7): LD's measuring example for these
springs, LD Physics Leaflets P1.2.1.1 «Expansion of a helical spring», Table 1 (the unloaded hanging lengths 9.7 cm for
352 07, 8.8 cm for 352 08; the lengths with 1–7 weights of 50 g) and its text «Within the accuracy of measurement, the
calculated values lie on the straight lines through the origin drawn in the diagram.»; LD's shop photographs (352 07 and
352 08 close-wound with a hook and an eye on straight wire ends; 352 10 with its turns apart and a loop at each end; the
close-wound 352 11 of the same size for comparison). `leaflet_fit.py`: the line of the stretch against the load has the
intercept c = 0.000 ± 0.012 N (352 07) and −0.017 ± 0.025 N (352 08). For a uniform coil hung by its top the intercept
is F₀²/(2 m_s g) (F₀ < m_s g) or F₀ − m_s g/2: the world's assumed pair (10 g, 0.20 N) gives c = 0.151 N, the first
stretch 3.2 cm against LD's measured 4.6 cm — excluded by LD's own data; the review's «+44 %» of way 8 was this pair's.
The decision: no initial tension (the band's top 0.12 N and 0.14 N, two standard deviations of the intercept), 352 10 an
open coil (F₀ = 0 by construction); each coil's mass from its geometry by the engine's new `helical_coil` (k = Gd⁴/(8D³N),
steel G = 80 GPa; Ilijić et al., arXiv:2510.16960, eq. (34), read): 352 07 and 352 08 close-wound with the closed coil
which, hung under its own weight (`Spring.self_stretch`), is as long as LD's measured unloaded spring — 8.34 and 8.40 cm,
27.7 and 20.6 g (the review's 42.7 / 31.5 g are the upper end, if the printed 12 cm were the closed coil; the rest of the
12 cm is the hook and the eye, now drawn as straight wire); 352 10 an open coil of 40 turns counted on its photograph,
12.4 g (35–45 turns: 10.2–14.8 g). The ruler reads the stretch from the unloaded spring's end, as LD's example does.
The engine refuses an open coil whose tension falls to zero (`oscillator.spring_slack`: hung by its ends it cannot push).
The drawer shows per point the period over the mass's band and F/x at the tension band's top; the README states both.

Effects (`out/numbers_spring.json`): way 8 (F/x from one load) is now the slope within the ruler's 1 mm, −1.8 … +0.7 %
over part 3's 16 points (+2.8 % at 100 g on 352 07 with the band's 0.12 N); way 9 −16.1 % at 50 g on 352 07 (its coil
27.7 g), with m_s/3 −0.6 %; Explore «Spring» 14 built and 4 refused (was 12 and 6: 50 g on 352 07 pulled 5 cm and 50 g on
352 08 pulled 2 cm now stay open); the resonance bench's f₀ 1.519 Hz in air (was 1.562) and 1.295 Hz in water, the
closing swing 98 mm (was 78). The kit's docstring no longer promises what the README lacked. Mutants M1 (the coil 20 %
heavier), M2 (an initial tension of 0.01 N), M12 (the ruler from the closed coil), M16 (352 10 close-wound) and M18 (LD's
length off by 2 mm) are killed.

### S-3 (should-fix) Ways 2 and 3 quoted the closed form, not the instruments — **fixed**

README EN/RU now give the readings (the gate's twelfth period to 1 ms, the calipers to 0.1 mm): way 2 +1.2 %, way 3 the
period +1.5 % and g −3.0 % («at the release 2K(m)/π gives +1.69 % and −3.3 %: by the twelfth period the air has taken
some of the swing»), way 0 −0.08 %. `test_ways_of_the_period_and_length` asserts each to its printed digits (and the
lab's stop at the twelfth period: the last frame's `n_gate` 12, mutant M10 killed). The review's −3.08 % was the
massless thread's; with the thread's mass the same reading gives −2.99 % (way 3's 30° point: 2.0494601 s, read 2.049 s).

### S-4 (should-fix) The disc's steady C_D at KC 0.3–5 without a band — **fixed** (the band per point; no disc law)

Searched for a published oscillating-flow drag law of a disc (or plate) as a function of KC: read Keulegan & Carpenter
1958 (NIST, Table 4 on the page image), Thiagarajan & Moreno 2020 (a heave plate on a column below a free surface at
β = D²/(νT) = 62 251, KC 0.05–1.2) and the review by Ezoji, Shabakhty & Tao (2022), whose fits of heave plates C_d =
A·KC^n it says «lack generality and cannot be applied to other experimental results». No measurement of an isolated disc
at this bench's β ≈ 10³–3·10³ and KC 0.3–5 was found open; Keulegan & Carpenter's 2-D plates are at β 2–3·10³
and KC ≥ 1.7. Decision: keep the disc's steady C_D = 1.17 as the stated model and show the band the plates
imply, as the task allows when no disc-specific source is found. The plates' table is now engine data
(`theories.models.drag_cylinder.KC_PLATES_1958`, 36 runs, with `plate_drag_ratio`: the oscillating over the steady
drag of the runs within a KC range, the steady value their own at U_mT/D 104–118, «The final value is almost identical
with that found for steady flow»; tested). Each Resonance point computes, by harmonic balance, its peak and Q_eff with the
disc's C_D raised by the plates' ratio at its own peak's KC (runs within 1.3× of it; below KC 1.7 the plates' smallest
U_mT/D 1.7–2.2 as a lower bound): a drawer check per frequency, and the refusals of the air's drives say the plates'
peak too. README §1 way 10, §2 and §5 mark the peaks and Q_eff as the steady model's and give the band.

Verified (`out/numbers_resonance.json`; tests): in air the peaks 34.9 / 49.4 / 69.8 mm would be 13.8–15.9 / 21.3–23.9 /
31.7–37.5 mm and Q_eff 547 / 387 / 274 → 217–250 / 167–188 / 124–147; in water at 2 / 5 / 10 mm 17.9 / 28.5 / 40.6 mm →
7.3–8.3 / 13.3–14.7 / 20.3–25.3 mm, Q_eff 7.1 / 4.4 / 3.1 → 2.7–3.2 / 1.9–2.2 / 1.4–1.8; at 0.05–0.5 mm (KC 0.36–1.1)
at least 5.0–6.4× (Q_eff 45 → 17.7–20.0 at 0.05 mm). The review's ×2.8 / ×5.7 band and its numbers are of the same
size (its 16.8 / 12.1 mm at 5 mm used the whole KC 1.7–6.1 range; the point's own KC 3.6 gives 3.9–4.9×). With the
plates' band the air's 0.5 mm peak (110 mm by the steady model) would be 59–69 mm, below the 98 mm closing: the
refusal is said to be the steady model's. Mutant M13 (the window 1.3 → 2.0) is killed.

### S-5 (should-fix) The drawn beaker was not the unbounded water — **fixed** (drawn and stated as unbounded, with the estimate)

Chosen by physics: the model's water is unbounded, and a tank in which confinement is negligible is a real bench; so
the drawing shows what the model computes — the water across the whole bench without walls, cut off above and below
by break lines, the disc's rod broken between the mass and the water (the rod drawn long enough that the drawn mass
never meets the drawn water) — and the drawer and README §5 state the tank: 60 cm across, the disc at least 20 cm from
its surface and its bottom, with estimates (`ResonanceWorld._tank`, not a flow computation): the walls' speed-up of the
water round the disc raises the drag by 1.4 % ((1 − (a/R)²)⁻² − 1), the images of the walls, the surface and the bottom
change the added mass by 8·10⁻⁴ ((a/R)³ + (a/2h)³), and the surface's waves take below 10⁻² of the disc's damping
(Haskind's relation for a heaving body in deep water, B = ρωk³(m_a/ρ)²e^{−2kh}/2 against (8/3π)cωX: 6.6·10⁻⁴ at the 5 mm
peak, 6.6·10⁻³ at 0.05 mm). The help text says the rod and the water are cut off where marked. `test_the_tank_s_estimates`;
the browser test checks the drawn water inside the bench and clear of the mass (`lay.water`); mutant M17 killed.

### S-6 (should-fix) The history force: one engine case quoted for the world — **fixed**

README §5 (EN, RU) now gives the grid's own range from the build: over Explore «Pendulum»'s 48 points Basset's kernel
would do 1.5–108 % of the drags' work and its bound is 0.18–17.7 times; 22 of 48 points above 2 times, most with short
threads, small swings and LD's large ball; the halvings of way 7 are marked as the quasi-steady drags'. Asserted on the
built atlas by `test_built_the_readme_s_ranges_over_the_grid`. 18 of the 22 are at 0.25 or 0.5 m and 16 from 5° or 20°; the largest, 17.7 times, is LD's ball on 0.25 m from 5° (Basset 108 %). The numbers equal the review's: the thread's mass hardly changes the drags.

### S-7 (should-fix) The texts lagged the processed engine — **fixed**

Step 0 brought the engine to PA2's state (files from `w04/snap`, listed in final.md); README §5 (EN, RU) gains the
still-air item (the wake met again on each return not modelled, its size not stated by the engine); the drawer's
approximation says «the air at rest at every instant (the wake the bob meets again on each return is not modelled)»;
the energy check's note and README §3 quote the engine's 2·10⁻⁸ at its default and name 10⁻⁸ at rtol 10⁻¹² as this
world's own tolerance (measured ≤ 2.9·10⁻⁹ (the build's largest, Explore «Pendulum»)).

### S-8 (should-fix) Eight of ten mutants survived — **fixed**

The tests now pin every README and caption number to its printed digits (ways 0–10, the halvings, the peaks, f₀,
Q_eff and the air's widths, the band, the Watch captions with the steady value) and check that the same strings stand
in README.md and README.ru.md (the decimal comma); new tests: the stroboscope (E-1), the steady frame's lag against
the harmonic balance and its power readout and tolerance (N-1), the release error's both signs, the sweep's span, the
lab's stop at the twelfth period, the refusals' times from rest (N-2), the open coil's refusal, the tank's estimates,
the coils from LD's data, the grid ranges on the built atlas. The review's mutant script cannot run as delivered on the
processed code (M1–M3's lines are rewritten); `mutants_after.py` carries its ten mutants to the new lines with the same
meaning and adds eight for the processing's own changes: **18 of 18 killed** (`out/mutants/summary.txt`): M1 the coil 20 % heavier (way 9's −16.1 %, the coils'
masses), M2 an initial tension of 0.01 N (`INITIAL_TENSION == 0`), M3 the strobe's old subtraction (the strobe test),
M4 a vacuous power tolerance (the check's tolerance pinned), M5 the thread 0.32 mm (the thread's ppm), M6 the span
0.7–1.4 (the sweep's ends), M7 Q_eff 5 % high (Q = f/width and the printed Q_eff), M8 the lag −10° (the lag against the
harmonic balance), M9 the release error one-sided (both signs), M10 part 1 stopped at the 10th period (the stop and
the last `n_gate`), M11 the thread massless again, M12 the ruler from the closed coil, M13 the plates' window 2.0, M14
the refusal's time from the HB start, M15 the motor's power shown, M16 every spring close-wound to the engine (a first
version, 352 10 «close» in the kit, failed at import and was replaced by one that imports), M17 the walls' estimate, M18
LD's length off by 2 mm. The review's own script as delivered applies to M5, M6, M8, M9, M10 (their lines are
unchanged; the same changes are killed here).

### S-9 (should-fix) Russian «виток» for «the coil» — **fixed**

Every Russian text where the English «coil» means the whole spring now says «пружина» (the catalogue: 9 entries changed,
e.g. «Период основной моды пружины, 2π/ω₁», «энергетический баланс пружины и груза», «однородная линейная пружина …»;
the README.ru.md rewritten); «виток» stays only for a turn («смыкается виток», «витки разведены»). The old entries that
named an assumed 10 g and 0.20 N are gone with their English texts (the catalogue: +52 / ~9 / −31 entries, 284 in all).

### N-1 (nit) The power check hid a 6 % gap — **fixed**

The readout is now the disc's mean power (the steady state's dissipation, «Power the disc takes (mean)»), and the check
compares the motor's power with it relative to the disc's own power, with the honest tolerance 10⁻¹ (measured ≤ 1·10⁻³
at the peaks, up to 6.1 % off them in air and in water at ≤ 0.5 mm, near the sweep's high end, 1.45–1.53 f₀;
every frequency of those points computed in `out/power_balance_sweep.json`; averaged over 10 or 20 periods the gap
shrinks only to about 1 %: the free oscillation the harmonic-balance start excites keeps exchanging energy with the
motor where the disc takes little). The first build of this processing used 5·10⁻² and failed on six points at about
1.52 f₀ (5.3–6.1 %): the tolerance was set from the measured worst, not the other way round; README §4 states the
measured range. Test: the readout equals −P_drag and the check's value |P_s − P_d|/P_d; mutants M4 (vacuous tolerance)
and M15 (the motor's power back) killed.

### N-2 (nit) The refusal's time was not a time of the bench — **fixed**

A refused drive is now run from rest by the engine at the harmonic balance's resonance (the motor started with the mass
at rest) until its coil closes; the message is the engine's from that run: «a coil of the spring closes at t = 94.97 s»
(0.5 mm), 12 s (2 mm), 4.739 s (5 mm), 2.734 s (10 mm); the hint says how the time was made. The verdict is still the
engine's from the harmonic-balance state. Test pins the four times; mutant M14 killed.

### N-3 (nit) The `resonance` captions mixed 12 s with the steady state — **fixed**

The second and third captions say «after 12 s», the third gives the steady swing beside it: «At 2.00 Hz, above it: after
12 s 3.8 mm (steady 3.9 mm), against the drive.» (RU likewise). The number is the recording's own last frame of that
world (11.95 s at 20 frames a second): the swing still beats, 3.7–4.2 mm over the last 0.15 s (4.2 at 12.00 s; the
second build's test caught the caption's 4.2 against the recording's 3.8). Asserted against the worlds (at 11.95 s) and
the built recording.

### N-4 (nit) «measured ≤ 10⁻⁹» — **fixed**

README §4 gives the build's own maximum, 2.9·10⁻⁹ (the build's largest, Explore «Pendulum»), asserted (`≤ 3·10⁻⁹`) on the built atlas.

### N-5 (nit) Two physics formulas in the world — **fixed** (moved to the engine)

`SpringOscillator.static_profile(s)` (∫(F(σ) − F₀)⁺/k dσ, partly closed coils included) and
`quadratic_damping_loss(c, X, M)` ((16/3)·c·X/M) are the engine's now, tested against quadrature
(`test_the_static_profile_and_the_self_stretch`, `test_a_quadratic_drag_s_loss_per_period`); the world calls them.

### N-6 (nit) Lab part 4's fits — **fixed in part**

The line is removed; the parabola stays, because through the rows near the top its vertex is the peak's frequency (the
registry's `vertex` quantity), which is what a student fits there; the hint says so. A resonance-curve model would be a
framework feature (the lab's fit models are shared). Test: part 4's fits are `["quadratic"]`.

### N-7 (nit) «approx. 2 N» as a hard limit — **fixed** (said)

The refusals' hints say «LD prints this spring's max. load as approx. 2 N, and the bench takes it as printed» for
352 10 (the flag `approx` is used), «… as 5 N» for the others; README §1 says so. Test asserts the hint by spring.

### N-8 (nit) The framework test's first-control assumption — **deferred** (framework)

Confirmed. A skip of refused set-ups belongs in the shared `demo_screens.mjs` Lab loop (its D6 check, the measuring
loop and the second control's switch all assume a built set-up); it must be validated on every world's build, which this
snapshot has not. S12's control order (the drive listed from the largest) is harmless to a student (a select). STATUS
text in final.md.

## Files changed by this processing

The world (`visualizations/s12_oscillations/`): `engine/kit.py` (the thread's mass and band, the springs' coils from LD's
data and `helical_coil`, no initial tension, the disc's `cd_factor`, the tank, a robust `hb_peak`), `engine/worlds.py`
(E-1, S-1, S-2, S-4, S-5, S-7, N-1, N-2, N-5, N-7; the checks `thread_mass`, `coil`, `cd_band`; the hints), `viz.py`
(texts, the ruler's reading, the references, part 4's fits, the Watch numbers and captions), `web/view.js` (the strobe's
frame, the hooks' wire, the unbounded water and the rod's break, `lay.strobe`, `lay.water`), `locales/ru.json`,
`README.md`, `README.ru.md`, `tests/test_s12_oscillations.py`, `tests/s12_screens.mjs`; `docs/images/s12_oscillations.jpg`
and its `posters.json` entry (re-made). The engine (beyond PA2's processing of E-OSC): `core/mechanics/oscillators.py`,
`theories/models/drag_cylinder.py`, `codes.py`, `locales/ru.json`, `tests/test_oscillators.py`,
`tests/test_drag_cylinder.py`, `tests/test_codes.py`, `sources/oscillators_2026-12-19.md` §7. Shared texts for the
integrator (STATUS, LAYERS, the engine's README, PLAN, RULES §10, the design's notes): the step's final report.
