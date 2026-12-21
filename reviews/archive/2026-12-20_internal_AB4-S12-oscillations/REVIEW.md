# Review R-S12 (AB4-a): the school world `s12_oscillations` «The pendulum and the spring: damping, forced oscillations, resonance»

**Status: awaiting processing.** Internal review (a subagent that wrote none of the reviewed code), delivered
2026-12-20. Rules: `../README.md` («Rules for reviewers»). Not processed, not archived by the reviewer.

## Scope (only what is new, owner 2026-11-28)

The new world `visualizations/s12_oscillations/` (`engine/kit.py`, `engine/worlds.py`, `viz.py`, `web/view.js`,
`locales/ru.json`, `README.md`, `README.ru.md`, `tests/test_s12_oscillations.py`, `tests/s12_screens.mjs`), the change
of the shared framework test `visualizations/tests/browser/demo_screens.mjs` (the wait after a manual stopwatch,
line 1145–1148), and S12's lines in `visualizations/planned.json`, `visualizations/player/assets/news.json`,
`docs/images/posters.json`, `visualizations/tests/test_checkpoint.py`, `visualizations/tests/test_site_registry.py`,
`.github/workflows/pages.yml` and the generated catalogue of `README.md`, `README.ru.md`. Against: the AB4 design
`lfphys/sources/explore_AB4_2026-12-19_design.md` (§0, §1, §2.1, §2.2, §5–§9 and the integrator's paragraph after §9,
with the integrator's later decision: both media for the forced oscillations, air ≤ ~0.45 mm, a 5 cm disc in water at
2/5/10 mm, refused runs only as Lab wrong ways with the refusal message), `AGENTS.md` §1 and §3,
`visualizations/RULES.md`, `lfphys/LAYERS.md`. The engine step E-OSC (`core.mechanics.oscillators`,
`theories.models.drag_cylinder`) is **not** reviewed again (`archive/2026-12-20_internal_AB4-engine-osc-S04/`); only
S12's use of it. The builder's notes were read only after the findings below had been formed.

## Environment

* Code: the AB4-a W12 snapshot = `git archive 6f39e5a` + E-OSC + the world; its files as reviewed in
  `reviewed_files.sha256` (paths from the repository root). The base for the diff: a fresh `git archive 6f39e5a`.
* Build: step W12's private full build («build 8»: 3 recordings, 6 atlases), **read, not rebuilt**. Its `index.json`
  names the code hash `f2e0b3052434`, which is the snapshot's own `registry.code_hash("s12_oscillations")`.
* Docker image `lfphys-viz` (CPU, `LFPHYS_NO_GPU=1`, `OMP_NUM_THREADS=1`), `--cpus` ≤ 2, `--memory` ≤ 4 GB,
  `--cpuset-cpus` within 0-3, containers `lf-ab4-ra3-*`, the snapshot read-only (gates: MemAvailable ≥ 20 GB, load < 10,
  io < 20; no run needed the heavy lock). Browser: `mcr.microsoft.com/playwright:v1.58.2-jammy` against a private
  server on a port of its own serving the build. Mutants ran on copies of the world's folder outside the snapshot,
  mounted over it read-only.
* Runner: `scripts/run.sh <name> <snapshot> <review dir> [<recordings>] -- <command>` (`--help`).

| script | output | what |
|---|---|---|
| `scripts/indep_physics.py` | `out/indep_pendulum.json`, `out/indep_ways.json`, `out/indep_spring.json`, `out/indep_resonance.json`, `out/indep_watch.json`, `out/indep_thread_mass.json`, `out/indep_cd_band.json` | every README/caption number **recomputed without `lfphys` and without the world**: own WGS 84 (Somigliana), own air/water properties, own Morrison and Sucker & Brauer correlations, own pendulum ODE with a fixed-step RK4 and Hermite event location, own x tan x, own lumped chain of 40 masses for the driven spring with its own harmonic balance (describing function) and RK4; plus the thread's own mass and the disc's C_D band (Keulegan & Carpenter's plates) |
| `scripts/read_build.py` | `out/read_build.json`, `out/build_angles.json` | the numbers the build shows: the lab points the ways use (with their real release angles), every Resonance point's frames and checks (the power balance against the disc's own power; the strobe's coil top against the support), the history bound at every Pendulum point, the recordings' last frames |
| `scripts/mutants.py` (+ the runner described in it) | `out/mutants/*.txt`, `out/mutants/summary.txt` | ten mutants of the world against its own tests |
| `scripts/strobe_shot.mjs` | `out/strobe_layout.json`, `out/strobe_water_10mm_peak.png` | Explore «Resonance» at 10 mm in water at its peak: the drawing and its layout |
| `pytest s12_oscillations/tests` | `out/tests_built.txt`, `out/tests_nobuild.txt`, `out/tests_i18n_s12.txt` | the world's tests with and without the build; `tests/test_i18n.py -k s12` |
| browser | `out/browser_s12_screens_en.txt`, `out/browser_s12_screens_ru_1280.txt`, `out/browser_demo_screens_en.txt` | `s12_screens.mjs` EN 1280×800 + 390×844, RU 1280×800; `demo_screens.mjs` (with the change) EN both sizes |

## Summary

| # | severity | where | finding |
|---|---|---|---|
| E-1 | error | `web/view.js:271`, `:406`, `:428-429` with `engine/worlds.py:655-659` | the Resonance screen's stroboscope draws the coil and the mass displaced by the support's motion **twice**: the world sends depths below the support's mean, the view adds the support's height again; at 10 mm in water the mass is drawn 10 mm off its computed place (a quarter of its 39.6 mm swing) and the coil starts 16 px above the support's bar |
| S-1 | should-fix | `engine/kit.py:98-108`, README EN/RU §1 way 7, §5; `viz.py:453` (caption) | the «massless thread» hides an effect as large as the one way 7 and the `decay` caption teach: a 0.3 mm thread of 1 m shortens the wooden bob's period by 1133 ppm (nylon) against the +1292 ppm of buoyancy and added mass; over the stated 0.2–0.5 mm band −505 … −4180 ppm, so the sign of way 7 flips inside the world's own band; the engine already takes a thread's mass |
| S-2 | should-fix | `engine/kit.py:30-32`, `:117-120`; README EN/RU §1 ways 8, 9, §5 | the assumed spring mass 10 g (band 5–30 g) contradicts the kit's own close-wound coil of the printed k, length and diameter (31, 43 and 86 g for 352 08, 07, 10); way 8's «+44 %» is F₀ − m_s·g/2 and changes sign inside the stated F₀ band (−9 % … +251 %); the kit's claim that the README gives each way's sensitivity is not true |
| S-3 | should-fix | README EN/RU §1 ways 2, 3 (lines 91, 93); `tests/test_s12_oscillations.py:257`, `:260` | two ways' numbers are not what the bench's instruments read: way 3 «the period +1.7 %, g −3.4 %» is the closed form at the release; the gate's twelfth period gives +1.50 % and g −3.08 %; way 2 «+1.3 %» is +1.17 %; the tests' ranges admit both |
| S-4 | should-fix | README EN/RU §5 (disc), `engine/worlds.py:586-589` | the disc's steady C_D = 1.17 is used at KC 0.3–5 without a band: Keulegan & Carpenter (1958) measured flat plates' C_d 5.5–11.6 at U_mT/D 1.7–6.1 (steady ≈ 2); with the disc's C_D scaled likewise the water's Q at 5 mm is 2.6–1.7 (shown 4.4), its peak 17–12 mm (27.7), the air's Q at 0.1 mm 228–160 (381) |
| S-5 | should-fix | `web/view.js:326-332`; README EN/RU §5; `viz.py:85-86` | the water is drawn as a beaker 8.0 cm across round the 5 cm disc (blockage 0.39), its surface about 1–2 cm above the disc's highest place and its bottom 2 cm below the lowest, while the model is an unbounded fluid (Lamb's added mass, free-stream drag); the bounded water is neither modelled nor stated |
| S-6 | should-fix | README EN/RU §5 (history force), `engine/worlds.py:277-283` | README §5 quotes E-OSC's single case (10° on 1 m: Basset an eighth of the drags' work, bound 1.3×) as if it held for the world; on Explore «Pendulum» Basset's kernel reaches 108 % of the drag's work and its bound 17.7× (0.25 m, 5°, LD's ball); 22 of 48 points are above 2× |
| S-7 | should-fix | README EN/RU §5; `engine/worlds.py:42-46`, `:233`; README §3 (line 123) | the processed engine (review R-AB4a-OSC-S04, S-2 and N-2) now states «a fluid at rest at every instant (… its wake met again on a plane swing's return …)» and an energy balance «within 2·10⁻⁸»: S12's README §5 does not state the still air (the drawer does, briefly), and its texts quote «the engine's stated 10⁻⁸» |
| S-8 | should-fix | `tests/test_s12_oscillations.py` | eight of ten mutants survive the whole test file (initial tension 0.20 → 0.19 N, the strobe's frame, a vacuous power check, the sweep's span, Q_eff +5 %, the lag −10°, a biased release error, the lab stopped at the 10th period); README numbers no test pins: way 7's 18 and 56 periods, Q_eff 538/381/269 and 7.0/4.4/3.1, the peaks |
| S-9 | should-fix | `locales/ru.json` (17 entries), `README.ru.md` (18 lines) | Russian «виток» (one turn of a coil) stands for «the coil» (the whole spring): «основная частота витка», «моды витка», «энергетический баланс витка», «длина витка из паспорта», «однородный линейный виток» — the Russian texts say something other than the English |
| N-1 | nit | `engine/worlds.py:671-678`, README §4 (line 141-142) | the power check is normalised by ½kYXω: the shown «Motor's mean power» differs from the disc's own power by up to 6.0 % off the peaks (air 0.05–0.2 mm, water 0.05–0.2 mm), which «measured ≤ 2.0·10⁻⁴» does not tell |
| N-2 | nit | `engine/worlds.py:601-607` (the refusal), the refused points' message | the air's refusal says «a coil of the spring closes at t = 0.01757 s» — a time of a 2-period check run started at the harmonic-balance state, not of a motor started by anyone |
| N-3 | nit | `viz.py:485` (caption), README §1 `resonance` | «At 2.00 Hz, above it: 3.7 mm» is the swing at 12 s, still beating (steady 3.97 mm, −7 %); the first caption says «after 12 s», the third not |
| N-4 | nit | README §4 (line 137) | «energy balance … measured ≤ 10⁻⁹»: Explore «Pendulum» reaches 2.9·10⁻⁹ |
| N-5 | nit | `engine/worlds.py:375-381`, `:487-493` | physics in the world: the coil's static profile ∫(F(σ) − F₀)/k dσ and the slotted masses' drag loss 16cX/(3M) are the world's formulas; the first belongs to `SpringOscillator` |
| N-6 | nit | `viz.py:343` | Lab part 4 offers only a parabola or a line to fit X(f) of a resonance curve |
| N-7 | nit | `engine/kit.py:113`, README §1 «Spring» | LD's «max. load: approx. 2 N» is a hard limit: 200 g on 352 10 pulled 2 cm is refused at 2.023 N |
| N-8 | nit | `demo_screens.mjs:1091-1093`, `:1178-1179`, `:1213`; `viz.py:210-216`, `:302-306`, `:503-506` | the builder's claim holds for Lab work (not for Explore): its measuring loop needs every set-up along a step's first control, and the second control switched at the last value, to be built; S12 orders its controls (the drive from 10 mm down) to suit the test |

**Counts: 1 error, 9 should-fix, 8 nits.**

---

## Findings

### E-1 (error) The Resonance stroboscope draws the support's motion twice

Locations: `visualizations/s12_oscillations/engine/worlds.py:655-659` (the strobe's `prof`), `web/view.js:271`
(`const Y = (ysupM, d) => top - ysupM * k + d * k;   // a point d below a support at height ysupM`), `:406` and
`:428-429` (the resonance calls of `drawSpring` with `cy.ysup[j]`).

Evidence: the world sends, at eight phases, `L0·s + e_st(s) + run.profile(t, s) − y(t)` — the comment says «below the
support's mean»; `run.profile` is the coil's extension in the support's frame (engine docstring), so the world's
subtraction of `y` makes the depths absolute. Read from the build (`out/read_build.json`, `strobe_*`): at every built
frequency of every point the coil's top `prof[0]` equals `−ysup` to 2·10⁻⁶ m (10 mm drive: `y` up to 0.010 m). The view
then draws each depth `d` «below a support at height ysupM», adding `−ysup·k` again. `DrivenWorld` sends depths relative
to the support (no `− y`), and there the same `drawSpring` is right. Shown in the browser (`out/strobe_water_10mm_peak.png`,
`out/strobe_layout.json`, 10 mm in water, frame 19 at 1.2769 Hz, k = 1570 px/m): the support's bar is drawn at
`top − 15.7 px`, the coil's first point at `top − 31.4 px` (the zigzag crosses the bar into the eccentric's wheel), the
mass 15.7 px (10 mm) above its computed place, out of a 39.6 mm swing; the seven «ghosts» of the strobe are each off by
their own phase's `y`, so the strobe draws the height z + y instead of z: a swing |X·e^{−iφ} + Y| — X + Y below the
resonance (in phase), |X − Y| above it (anti-phase), 43.2 mm instead of 39.6 mm in the frame shown (lag 75.5°). The
view's help says «The bench is drawn to scale from the run's computed positions».
No test sees it (`s12_screens.mjs` checks only that parts stay inside their boxes; mutant M3, the subtraction doubled,
survives).

Fix: one frame for both worlds — either drop `− float(run.state(x)["y"])` in `ResonanceWorld.advance` (send depths
relative to the support, as `DrivenWorld`), or draw the resonance's depths with `ysupM = 0`; a test that the drawn
coil top meets the drawn support (`lay`) and that the mass's drawn height is `−z` of the frame.

### S-1 (should-fix) The massless thread hides an effect as large as way 7's and the `decay` caption's

Locations: `engine/kit.py:98-108` (`Suspension.thread(thread_d)`, no mass), README EN/RU §1 way 7 («its period longer
by +0.12 % (the air's buoyancy and the air it carries along)»), §1 `decay` and `viz.py:453` («Both first periods are
2.0534 s, though the steel bob is 11 times heavier»), §5 first item («massless thread (0.3 mm assumed, a band of
0.2–0.5 mm …)»), the drawer `engine/worlds.py:216-217`; FRP 9's lab «Проверка независимости периода колебаний груза,
подвешенного к нити, от массы груза.» is the lab this measures.

Evidence: a uniform thread of linear density λ from the pivot to the knot adds λL³/3 to the moment of inertia and
λgL²/2 to the gravity's moment; for small swings the period changes by ≈ −(m_thread/m)/12. Computed
(`out/indep_thread_mass.json`, L = 1 m, own closed form): the wooden bob (6.006 g) on 0.3 mm nylon (1140 kg/m³, 0.081 g)
−1133 ppm; over the stated band and two usual materials −505 ppm (0.2 mm nylon) … −4180 ppm (0.5 mm cotton, 1540
kg/m³); the steel bob −45 … −378 ppm. Against them: the buoyancy and added mass the world shows, +1292 ppm (wood) and
+115 ppm (steel); way 0's «the bob's size and the air +147 ppm». So with a real 0.3 mm nylon thread the `decay`
first periods would be ≈ 2.0511 s (wood) and 2.0532 s (steel), 2.1 ms apart (readable on the 1 ms gate), not «both
2.0534 s»; way 7's wood-against-steel «+0.12 %» becomes about +0.01 % (0.3 mm nylon), and over the band +0.07 % (0.2 mm
nylon) … −0.26 % (0.5 mm cotton): the sign of the lesson lies inside the world's own thread band. The README states
«massless» but not its size. The engine supports the thread's mass (`Suspension.thread(diameter, mass)`,
`oscillators.py:251-253`).

Fix: give the thread its mass (an assumed material with a density band, e.g. polyamide 1140 kg/m³; LD's steel wire for
346 39), or state the size per point (a drawer value like the wood's band) and reword way 7 and the `decay` caption
(EN, RU) as the massless-thread model's; assert way 7 with the thread's band.

### S-2 (should-fix) The springs' own mass and initial tension: an inconsistent pair, and the ways' sensitivity is not stated

Locations: `engine/kit.py:30-32` («every spring's own mass 10 g and its initial tension 0.20 N (a close-wound coil …;
bands 5–30 g and 0–0.4 N; the sensitivity of each way to them is in the README); the coil's printed length is its closed
length»), `:117-120`; README EN/RU §1 ways 8 («the initial tension (0.20 N, assumed) makes it high: +44 % at 50 g on
352 07»), 9 («−6.3 % at 50 g»), §5; `viz.py:181-184` (the reference's intercept F₀ − m_s·g/2).

Evidence (`out/indep_spring.json`, own formulas): a close-wound steel coil (G = 79.3 GPa, 7850 kg/m³) of LD's
printed k, length (as the kit takes it: the closed length) and outer diameter has, from k = Gd⁴/(8D³N) with N = L/d,
a wire of 0.96–1.02 mm and a mass of **31 g (352 08), 43 g (352 07), 86 g (352 10)** — the stated band 5–30 g does
not contain any of them (a wound length of 10 cm instead of 12 still gives 34 g for 352 07). Way 8 is the intercept
F₀ − m_s·g/2 = 0.151 N of the assumed pair; it is +44.4 % at (0.20 N, 10 g) (confirmed), −9 % at F₀ = 0, +251 % at
0.4 N (the builder's own STATUS draft, §5.9 (k)), and about 0 % with a 41 g coil at 0.20 N. Way 9 at 50 g is −6.3 % at
10 g, −17 % at 30 g, −23 % at 43 g. The README's ways give only the point values; the sensitivity the kit's docstring
announces is in no README.

Fix: derive the coil's mass band from the printed data (as above, with the hooks' share and an open-wound alternative
— an open coil has no initial tension), choose a consistent pair, and state in README §1 ways 8–9 (EN, RU) how they
move over the bands (way 8 changes sign); correct the kit's docstring.

### S-3 (should-fix) Ways 2 and 3: the README's numbers are not the bench's readings

Locations: README §1 ways table (EN lines 91, 93; RU 92, 94): way 2 «g high by about r/l: +1.3 %», way 3 «the period
+1.7 %, g −3.4 %»; the claim above the table «the numbers are this bench's, read as the instruments read them»;
`tests/test_s12_oscillations.py:257` (`0.0105 < out["bottom"] < 0.0145`), `:260` (`-0.040 < r30 < -0.030  # computed
−3.4 %`).

Evidence (`out/read_build.json` `lab_length`, `out/indep_ways.json`): part 1's points stop at the gate's 12th period.
The steel ball at 1 m from the 30° mark (real angle 29.85°) has its 12th period 2.0496646 s (independent: 2.0496646057
s, 1·10⁻⁹ apart) at an amplitude of 28.3°; read to 1 ms, g = 4π²(L + d/2)/T² is **−3.08 %**, and the period against the
5° point's **+1.50 %**. +1.69 %/−3.39 % are 2K(m)/π at the release (30° against 5°), which no instrument of the bench
reads. Way 2 (to the bob's bottom, gate read to 1 ms): **+1.17 %** (+1.14 % unread), not +1.3 % («about r/l» = 1.25 %);
way 1 (−1.33 %) is right. The test's range for way 3 passes at −3.08 % by 0.08 %.

Fix: the README (EN, RU) gives the readings (way 2 +1.2 %, way 3 the period +1.5 % and g −3.1 % at the gate's 12th
period, or both: «+1.7 % at the release, +1.5 % by the 12th period»); the tests assert them to their printed digits.

### S-4 (should-fix) The disc's steady C_D at KC 0.3–5: stated as a model, but without a band

Locations: README EN §5 («The disc's drag by the steady C_D = 1.17 … used here in oscillating flow at Keulegan–Carpenter
numbers 0.3–5.0 … a stated model»; RU line 169), the drawer `engine/worlds.py:586-589`, the check `re` (`:679-684`);
the numbers built on it: README §1 way 10, §2 (peaks and Q_eff in air and water), the Watch `resonance` captions.

Evidence: Keulegan & Carpenter, «Forces on cylinders and plates in an oscillating fluid», J. Res. NBS 60, 423 (1958)
(downloaded from NIST, kept outside the repository; its text layer is OCR, the table read on the page image, p. 432):
abstract «For the plates the higher values of the drag coefficient are associated with the smaller values of UmT/D»,
text «The coefficient of drag, starting with an unusually large value, 10, decreases rapidly at first», Table 4
(plates), runs 42–51, 55, 56: C_d 11.55, 10.21, 11.44, 9.76, 8.81, 8.75, 8.64, 8.04, 8.01, 7.25, 7.06, 5.50 at U_mT/D
1.7, 2.2, 2.1, 2.7, 3.5, 3.8, 3.4, 4.1, 4.2, 5.3, 5.2, 6.1 — 2.8–5.8 times the usual steady value of a plate broadside
in 2-D flow, about 2. S12's disc works at KC = U_mT/D = 2πX/D of 0.3–5.0 (build: water 10 mm 4.97, air 0.2 mm 4.21). Scaling the
disc's 1.17 by the plates' factor (a proxy: 2-D plates, not discs; the added mass kept), own chain model
(`out/indep_cd_band.json`): water 5 mm: peak 27.7 → 16.8 / 12.1 mm, Q_eff 4.38 → 2.56 / 1.73; water 2 mm: 17.4 → 10.5 /
7.4 mm, Q 6.98 → 4.13 / 2.86; air 0.1 mm: 47.4 → 28.3 / 19.9 mm, Q 381 → 228 / 160 (×2.8 / ×5.7). K&C's C_m of the
plates (1.35–2.28 over the same runs) also varies with U_mT/D: the inertia is not a fixed potential-flow value there
either. The lessons (sharp in
air, broad in water, Q falling with the drive) stand; the numbers are the steady-C_D model's to roughly a factor two.

Fix: state the band (with this or a disc-specific read source) in README §5 and the drawer (EN, RU), mark the §1/§2
peaks and Q_eff as the steady-C_D model's, and record the open item once in `STATUS.md` (E-OSC's item 2 already names
it; the band is what is missing).

### S-5 (should-fix) The drawn beaker is not the unbounded water the model computes

Locations: `web/view.js:326-332` (`bw = Math.max(dw + 16, 0.08 * k)`, `wTop = … − zr2 − 0.012 * k`, `wBot = … + zr2 +
0.02 * k`), `viz.py:85-86` («5 cm across in a beaker of water»), README §5 (no word on the water's extent).

Evidence (`out/strobe_layout.json`, 10 mm, k = 1570 px/m): the beaker is 125.6 px = 8.0 cm across round the 5 cm disc —
an area blockage (5/8)² = 0.39 — its water surface 1.2 cm above the highest reach `zr` (the end's largest swing plus
the drive) of the disc's rest place, its bottom 2 cm below the lowest. The model (`oscillators.Disc`) takes an
unbounded fluid: Lamb's 8ρa³/3 and a free-stream drag. In a closed-bottom cup with a 39 % blockage the water must pass
the 1.5 cm annulus at about 1.6 times the disc's speed; a Borda–Carnot estimate of that annular orifice (an *estimate*,
not computed by a flow solver) gives a drag several times the free disc's, and the added mass grows likewise. The
drawing is shown as «to scale from the run's computed positions».

Fix: state «the water unbounded: a tank many disc diameters wide and deep, the disc far from the surface and the
bottom» in README §5 and the drawer (EN, RU), and draw the water so (or as a tank cut off by a break mark); or model
the vessel.

### S-6 (should-fix) The history force: the README quotes one engine case for the whole world

Locations: README EN §5 lines 153-157 («along a swing with the thread Basset's kernel would do about an eighth of the
drags' work (a quarter of the bob's own; E-OSC's 10° on 1 m) and bounds any smaller kernel's by about 1.3 times it (the
point's own numbers at the end of a 60 s swing)»; RU 157-160); the check `history` `engine/worlds.py:277-283`.

Evidence (`out/read_build.json`, `pendulum_history`, every point of Explore «Pendulum»): Basset's share of the drags'
work 1.5 % (2 m, 90°) … **108 %** (0.25 m, 5°, LD's ball); the bound over the drag 0.18 … **17.7**; 22 of the 48 points
above 2×, 26 above 1.5×; at 1 m and 5° (way 7's «halves in 56 periods from 5°») 20–41 % and 2.4–4.8×. The drawer shows
each point's own numbers (good), but the README turns E-OSC's single case into the world's statement.

Fix: README §5 (EN, RU) gives the grid's range and names where the shown damping is least certain (short threads, small
swings, the large ball); way 7's halving numbers as the quasi-steady model's.

### S-7 (should-fix) Two texts out of step with the processed engine

Locations: README §5 (no still-air item); `engine/worlds.py:42-46`, `:233` («the engine's stated 1e-8»); README §3 line
123 («above the engine's stated 10⁻⁸»).

Evidence: review R-AB4a-OSC-S04's processing (`archive/2026-12-20_internal_AB4-engine-osc-S04/RESPONSE.md`, S-2 and
N-2) changed `oscillators`' validity to «a fluid at rest at every instant (the fluid's motion set up by the bob's
earlier passes, its wake met again and a swirl built up along a circle, is not modelled …)» and to «the energy balance
within 2·10⁻⁸ of E₀ over 100 periods with drag», and required S04 to state the still air in its README. A plane
pendulum meets its own wake on every return; S12's drawer says «the air at rest» in four words, its README §5 not at
all; and S12 will quote a 10⁻⁸ the engine no longer states.

Fix: at the integration, README §5 (EN, RU) gains the still-air item (the wake met again on each return not modelled,
its sign not stated by the engine); the comments and the check's note quote the engine's 2·10⁻⁸ (S12's own 10⁻⁸ at rtol
10⁻¹² may stay as the world's tolerance, named as such).

### S-8 (should-fix) The tests pin few of the README's numbers; eight of ten mutants survive

Location: `visualizations/s12_oscillations/tests/test_s12_oscillations.py`.

Evidence (`out/mutants/`, each mutant on a copy of the world's folder, the whole test file without a build, 21 tests
run; `scripts/mutants.py --list`):

| mutant | change | result |
|---|---|---|
| M1 | the spring's own mass 10 → 12 g | killed (way 9's range, by 0.02 %) |
| M2 | the initial tension 0.20 → 0.19 N (way 8 +44 → +40 %) | **survives** |
| M3 | the strobe's support displacement subtracted twice | **survives** |
| M4 | the power check's tolerance 5·10⁻⁴ → 5·10⁹ | **survives** |
| M5 | the thread 0.30 → 0.32 mm (a control) | killed (the `decay` caption's 41 %) |
| M6 | the sweep's span 0.6–1.6 → 0.7–1.4 × f₀ (README «spread over 0.6–1.6 × f₀») | **survives** |
| M7 | Q_eff 5 % high (README 538/381/269, 7.0/4.4/3.1) | **survives** |
| M8 | the screen's lag 10° low | **survives** (`70 < lag < 90`) |
| M9 | the release's setting error 0 … +0.5° instead of ±0.5° | **survives** |
| M10 | Lab part 1 stopped at the 10th period (README «until the gate's twelfth period») | **survives** |

Not asserted anywhere: way 7's «halves in 18 periods from 30°, in 56 from 5°»; the peaks 33.5/47.4/67.0 and
17.4/27.7/39.5 mm; f₀ 1.562/1.322 Hz; Q_eff to its printed digits (the test: air > 500 and > 250, water 40–50 and
2.5–3.5; its comment says «3.0», the README 3.1); ways 2 and 3 only within ±0.2 and ±0.5 points (S-3).

Fix: assert every README/caption number to its printed digits from the run (as `test_the_watch_numbers_are_the_worlds`
does for the captions), including the halvings, the peaks, f₀ and Q_eff, the lag at the peak; a strobe test (E-1);
the power check against the disc's own power (N-1); the lab's stop at 12 periods.

### S-9 (should-fix) Russian «виток» for «the coil»

Locations: `locales/ru.json` (17 entries, e.g. «The coil's fundamental, 2π/ω₁» → «Период основной моды витка», «the
coil's fundamental» → «основная частота витка», «energy balance of the coil and the mass» → «энергетический баланс
витка и груза», «the coil's printed length is taken as its closed length» → «длина витка из паспорта принята за его
длину в сомкнутом состоянии», «a uniform linear coil …» → «однородный линейный виток …»), `README.ru.md` (18 lines).

Evidence: «виток» is one turn of a coil; the English «the coil» here is the whole spring (its modes, its fundamental,
its printed length). The Russian texts therefore speak of one turn's fundamental and one turn's length, where the
English means the spring's (rule 13: consistent across languages). Where the English means the turns («every coil of
the hanging spring stays open», «витки сомкнулись бы») the Russian is right.

Fix: «пружина» (or «спираль пружины») where the English «coil» is the whole spring; «виток» only for a turn.

### N-1 (nit) The power check hides a 6 % gap between the motor's and the disc's power off the peaks

`engine/worlds.py:671-678` normalises |P_support − P_drag| by ½·k·Y·X·ω. Read from the build (`out/read_build.json`,
`power_worst_rel_Pd`): relative to the disc's own power the gap is up to 6.0 % (air 0.05–0.2 mm at 2.38 Hz), 5.3–5.9 %
(water 0.05–0.2 mm at 2.02 Hz), 4.1 % (water 0.5 mm), against 0.08–0.11 % at 5 and 10 mm: the free oscillation left
after 40 periods. The readout «Motor's mean power» is P_support; README §4 «measured ≤ 2.0·10⁻⁴» reads as its
accuracy. Fix: show the disc's power (the steady state's dissipation) or say the readout's accuracy off the peak; check
against P_drag. Own steady states from the HB start (`out/indep_resonance.json`) agree on the cause (1.4 % at 0.9 f_peak
in air after 40 periods).

### N-2 (nit) The refusal's time is not a time of the bench

The refused air drives say (the built manifest's `refusals`) «a coil of the spring closes at t = 0.01757 s: its tension
falls to the initial tension 0.2 N …» (0.025, 0.040, 0.088 s for 5, 2, 0.5 mm): the time of `kit.steady(…, settle=2)`
started at the harmonic-balance state (`engine/worlds.py:601-607`). A student reads «18 ms after the motor started».
Fix: refuse on the harmonic balance's amplitude against the closing swing (the hint already says it), or drop the time
from this message, or find the closing time from rest.

### N-3 (nit) The `resonance` captions mix the swing at 12 s with the steady state

Recomputed (own chain, from rest with the eccentric at its top, `out/indep_watch.json`): 7.79 / 27.73 / 3.69 mm at 12 s
(the captions 7.8 / 27.7 / 3.7: confirmed), the steady states 7.92 / 27.69 / 3.97 mm. «At 2.00 Hz, above it: 3.7 mm,
against the drive.» (`viz.py:485`) gives a transient value 7 % under the steady one without «after 12 s». Fix: «after 12
s» in each caption (EN, RU), or the steady value beside it.

### N-4 (nit) README §4 «measured ≤ 10⁻⁹»

The energy check on Explore «Pendulum» reaches 2.91·10⁻⁹ (`out/read_build.json`, `pendulum_checks_worst`). Fix: «≤ 3·10⁻⁹».

### N-5 (nit) Two physics formulas in the world

`engine/worlds.py:375-381` (`static_extension`: ∫(F(σ) − F₀)/k dσ along the coil, from the engine's `W_end`, mass, g)
and `:487-493` (the slotted masses' loss 16·c·X/(3M) a period with a disc's C_D) are the world's own physics
(`AGENTS.md` §3.5, `lfphys/LAYERS.md`). The first is the engine's `static_tension` integrated; it belongs to
`SpringOscillator` (a `static_profile(s)`). Both are right (the end value equals `static_stretch` to 10⁻¹²; the loss
per period of a quadratic damper is (16/3)·c·X/M).

### N-6 (nit) Lab part 4's fits

`viz.py:343`: `"plot": {"x": "f", "y": "X", "fit": "quadratic", "fits": ["quadratic", "line"]}`. A parabola or a line
through a resonance curve fits nothing the bench is about; the student finds the peak and the width by hand. Fix: no
default fit, or a resonance-curve model.

### N-7 (nit) «approx. 2 N» as a hard limit

`engine/kit.py:113` keeps 352 10's «max. load: approx. 2 N» as 2.0 N exactly (`"approx": True` is not used): 200 g pulled
2 cm is refused at 2.023 N (1 % over). Fix: say in the refusal's hint that LD prints «approx.», or use the flag.

### N-8 (nit) The framework test's first-control assumption (confirmed for Lab work)

`demo_screens.mjs`'s Lab loop picks every value of a step's first control (`:1175-1185`, the others at their current
values) and the D6 pair (`:1105-1121`), then switches the second control at the last value (`:1213`), each through
`pickAndWait` (`:1091-1093`), which waits for `s.cur.pt.values[param] === v`; `lab.js:474` leaves `s.cur` unchanged for
a refused point, so a refused set-up there times out (15 s) and fails the run. Explore handles refused points
(`X.state.refused`, `:550`, `:636`, `:676`). S12 complies by ordering its controls (the drive first and from 10 mm down,
so that the sweep ends where the air disc is built; the mass first in part 3; `viz.py:210-216`, `:302-306`,
`:503-506`) — a student's control order chosen for a test. Fix (framework): skip a refused set-up in the Lab loop.

---

## Verified (no finding)

* **The engine's pendulum as S12 uses it**, against an independent integration (own RK4, own drag correlations, own
  WGS 84; `out/indep_pendulum.json`, `out/indep_ways.json`): `decay` first periods 2.0533628 / 2.0534006 s (both 2.0534 s,
  as the caption), 2π√(l/g) = 2.018178 s, at 90 s 24.84° / 7.95°, the wooden bob's last period 2.02331 s, the thread's
  share of the steel bob's loss 41.2 % (caption 41 %); `amplitudes` +0.0475 / +3.956 / +17.58 % (closed 0.0476 / 3.997 /
  18.034 %); the lab's 12th gate periods at the build's real angles: steel 5° 2.0193077220 s (build 2.0193077220), 30°
  2.0496646057 (…068), wood 5° 2.0215955625 (…619); the corrections +31.5 ppm (size) + 115.1 ppm (air) = +147 ppm
  steel, +1291.5 ppm wood; the wooden bob halves in 18.2 periods from 30° and 56.5 from 5° (README 18, 56).
* **Ways 0, 1, 4, 5, 6** as read: −0.08 % (within 0.15 %), −1.33 %, +23.3 %, ±10 % / ±1 %; g = 9.815709 (55.75° N) and
  9.797481 m/s² (35.17° N) by Somigliana, −0.186 %; part 2's slopes as read give the places 0.146 % apart (1-ms
  readings; told apart as the README says).
* **The spring**: x tan x; F/x +44.4 % at 50 g (way 8, at the assumed pair); 4π²m/T² −6.32 % (way 9, LOW: the
  builder's correction of the design's sign is right), with m_s/3 −0.08 %; every refusal threshold of Explore «Spring»
  and Lab part 3 (closing swings 29, 11.6, 31.3 mm; 2.023 N; 2.45 and 2.94 N static).
* **The forced oscillations** (own chain of 40 masses, own HB and RK4; `out/indep_resonance.json`): f₀ 1.5615 Hz in air,
  1.3214 Hz in water; peaks 33.53 / 47.41 / 67.05 mm, Q_eff 538.9 / 381.0 / 269.4 (air 0.05/0.1/0.2 mm), 17.42 / 27.69 /
  39.48 mm, Q_eff 6.98 / 4.38 / 3.06 (water 2/5/10 mm), Q_eff 44.3 at 0.05 mm, the peak at 1.2994 Hz (5 mm); the
  closing swing 78.15 mm (air, F₀ 0.20 N; 98.15 without), 76.2 mm in water (the disc's buoyancy); the air at 0.5 mm
  peaks at 106 mm (refused, as the build's hint 106 mm); the time integration from the HB state at the peak 27.71
  against 27.69 mm; the Watch runs (S-4 and S-5 aside). The integrator's decision is followed: air ≤ 0.2 mm built,
  0.5–10 mm refused with the engine's message and the HB peak in the hint, water 0.05–10 mm built; never drawn as motion.
* **LD's printed data**, against the shop pages (downloaded, kept outside the repository): 352 10 «Spring constant: 3
  Nm -1 max. load: approx. 2 N Length: 15 cm Diameter: 3 cm», 352 07 «Spring constant: 10 Nm - 1 max. load: 5 N Length:
  12 cm Diameter: 2 cm», 352 08 «Spring constant: 25 Nm - 1 max. load: 5 N Length: 12 cm Diameter: 1.5 cm», 346 39 «Ball
  diameter: 60 mm Weight: 0.8 kg Steel wire: 20 m» — verbatim; 0.8 kg / 60 mm = 7073 kg/m³ as the kit says. Air 1.2041
  kg/m³, 1.8134·10⁻⁵ Pa·s at 20 °C.
* **The build is of the reviewed code** (code hash `f2e0b3052434` both); the world's tests: 30 passed with the build,
  21 passed and 9 skipped without (106 s); `tests/test_i18n.py -k s12`: 2 passed.
* **Browser**: `s12_screens.mjs` EN 1280×800 and 390×844 all passed (41), RU 1280×800 all passed (20);
  `demo_screens.mjs` with the change, EN both sizes: all passed, 686 ok, 0 failed.
* **The `demo_screens.mjs` change** (1145–1148): general and safe. A manual-stopwatch step plays in real time
  (`lab.js:395-397`, the registry refuses a `speed` on it, `registry.py:1089-1091`), so its wall time is the point's
  `tEnd`; the wait is max(20 s, 1.5·tEnd + 10 s) ≥ tEnd + 10 s and never below the former 20 s; `tEnd` missing → 20 s as
  before. S12's pendulum lab points last 11–35 s of world time (to the gate's 12th period), so the old 20 s could not pass the longer ones (the first point launched, at 1.2 m, about 27 s).
* **Shared lines**: `planned.json` gains AQA 3.6.1.3/3.6.1.4 on S12 (the world's own `curriculum` the same);
  `news.json` `"s12_oscillations": null` (the file's convention); `posters.json` entry (the re-sort moved r01's entry
  unchanged); `RATE_KB` 0.11 (the build's 93 400 B / 900 frames = 0.104); `test_checkpoint` row; `pages.yml`'s `"s1 s2"`
  shard covers s11 and s12; the generated catalogues (9 of 46, Mechanics 2 / 10) agree.
* **Texts**: no temporary-folder or host path in the world's files, SPDX lines in every `.py`, `.js`, `.mjs`; no gendered pronoun;
  the EN and RU ways tables carry the same numbers; the world ships no scripts of its own (nothing to `--help`).

## Could not check / not checked

* `demo_screens.mjs` in Russian and `s12_screens.mjs` RU at 390×844 (the builder reports both passed).
* The curricula's quotations (FRP, AQA, AP) were not re-downloaded (the design's `quotes_check.py` covers them);
  Faux & Godolphin (2019) not re-read (S03's check).
* A disc-specific oscillating-flow C_D(KC) source (S-4 uses Keulegan & Carpenter's 2-D plates as a proxy); the beaker's
  effect (S-5) is an estimate, not a computation.
* The site build, `site/check.py` and the poster were not rebuilt.
