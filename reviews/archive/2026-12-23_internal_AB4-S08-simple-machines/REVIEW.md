# Review AB4-S08: the school world `s08_simple_machines` («Simple machines: the lever, pulleys and the inclined plane»)

**Status: awaiting processing.**

- **Reviewer:** internal (Claude subagent, step R-W08). I wrote none of the code under review.
- **Date:** 2026-12-23.
- **Under review:** the snapshot of W08: HEAD d81c221 plus the processed F-S5 (`pfs5.patch`) and E-RIG (`prig/patches/all.diff`)
  plus the world. I rebuilt that base myself and reviewed only W08's own diff (`diff -ruN` base → snapshot):
  - `visualizations/s08_simple_machines/` (every file);
  - `docs/images/s08_simple_machines.jpg` and its entry in `docs/images/posters.json`;
  - the S08 lines in `news.json`, `test_site_registry.py` (`RATE_KB`), `test_checkpoint.py` (`PLAN`), `pages.yml`,
    `tests/browser/demo_screens.mjs` (`circuitChecks`), the regenerated root READMEs and `lfphys/lfphys/locales/ru.json`
    («plastic»).

  The file hashes are in `reviewed_files.sha256`.
- **Not reviewed:** the engine of E-RIG (`core.mechanics.rigid`, `core.data_friction`,
  `theories.models.instruments_mechanical`) and the schematic's bodies of F-S5. Both were reviewed and processed. I did
  check that the world uses them within their stated limits (`prig/final.md` §6–§7, `RULES.md` «AB4-c's bodies»). One
  place where the world relies on an engine default that is unphysical for this bench is F-4.
- **Environment:** Docker image `lfphys-viz`, CPU only (`LFPHYS_NO_GPU=1`), cpuset 8-11, at most two containers of
  2 CPUs and 4 GB at a time.
  - My own private build of the snapshot (`site/record.py --world s08_simple_machines`, 21 s, `out/record.txt`).
    Every recording and atlas key equals the author's build (`pulled` 63f0f2ab236c4367, `lab.incline`
    e85faddea81ee466, …), so the build is reproduced bit for key.
  - The browser: `mcr.microsoft.com/playwright:v1.58.2-jammy` against my private server on port 18741 (and 18742 for
    the drawing mutants), never 8479.
  - Mutants ran on copies of the tree (`mut/`, `mutd/` in my notes), never on the snapshot.

## Summary

| class | count | ids |
|---|---|---|
| error | 1 | F-1 |
| should-fix | 7 | F-2 … F-8 |
| nit | 9 | F-9 … F-17 |

**Confirmed by my own code** (`scripts/indep.py`: no lfphys import; closed forms and an own event-driven stick–slip
integration with `solve_ivp`, output `out/indep.json`):

- **The lever** (F = (W·a + M·g·d + τ₀)/(l·cos φ), reading + w(cos φ − 1), w = (m_h + m_s/2)·g = 0.068647 N):
  - centre, 100 g at 0.2 m: 0.39627 N (reads 0.4 N), band ±0.004 N; last hole: 2.44386 N, W·a/l = 0.19613 N,
    M·g·d = 2.24572 N·m;
  - Lab part 1, 200 g at 0.3 m, last hole: 2.8 / 2.9 / 3.0 / 3.3 / 3.7 N at 0–40°, F·l·cos φ 2.800 / 2.856 / 2.819 /
    2.858 / 2.834 N·m against W·a + M·g·d = 2.8341 N·m;
  - the readings of 100 g over the six arms in the last hole 2.3 / 2.4 / 2.4 / 2.5 / 2.5 / 2.6 N; the line F·l against W·a
    has the intercept 2.2300 N·m (2.2375 with all four loads); in the middle hole 0.0000 (−0.0015 with four loads).
- **The pulleys** (my own vertical chain: (T_out − T_in)·R = ρ·|bearing|, ρ = rμ/√(1+μ²), the movable block's balance
  solved for T₀):
  - movable 50 g, 100 g: 0.74677 N, η 65.660 %, the pulley's lift 32.830 %, the axle 1.509 %; 20 g: 0.59967 N, 81.767 %;
  - 2 + 2 of 50 g: 0.55498 N, 44.176 %; fixed 50 g: 1.03835 N (zeroed hanging reads 0.9 N: η 108.96 %); 2 + 2 of
    20 g zeroed hanging 0.2 N: 122.58 %; the axles' band at μ 0.2 / 0.4: 0.74319 / 0.75007 N.
- **The incline** (W_t = (M + m_h + m_s/2)·g·sin α, inertia M + m_h + m_s/3, k = 40 N/m):
  - Watch, wood: first slip 0.26158 s, 0.76662 → 0.81294 N (+0.04632 N, 6.0 %), trough 0.51477 N, period 0.35995 s,
    mean 0.66386 N, η by the mean 81.25 %, by the start 70.36 %, zeroed along the board 77.25 %; zeroed hanging and held
    along at 30° it reads 0.034323 N low. My `solve_ivp` integration gives the same slips (0.26158, 0.62153, 0.98148 …),
    period, peak and trough to the printed digits.
  - Watch, felt: 0.27092 s, 0.77596 → 0.83683 N (+0.06087), mean 0.71057 N, 75.91 % / 72.41 %.
  - Explore η by the mean: wood 50.91 / 68.16 / 77.25 / 85.47 %, felt 44.49 / 62.33 / 72.41 / 81.97 %; by the start
    (wood) 38.64 / 56.52 / 67.34 / 78.12 %; the start's peak over the speed band 0.00871 / 0.04632 / 0.13646 N (2 / 5 /
    10 cm/s); the board's ends H/L ÷ sin α = 1.1134 (10°), 1.0200 (45°), H = 0.19334 m at 10°; zeroed hanging at 10°
    the mean 0.31119 N against 0.36792 N, η 60.19 % against 50.91 %; the block slides by itself above 15.64° / 16.17°.

  Every number of README §2–§4 (EN and RU), of the Watch captions (`viz.WATCH`), of STATUS (w1)–(w7) and of the
  design's note agrees with these to its printed digits. The middle of the swing equals the mean exactly, as the
  README says: the slip's harmonic passes through both extremes F_k ± kA (−θ₀ … π + θ₀ contains 0 and π).
- **The built atlases** (`scripts/scan_checks.py`, `out/scan_checks.txt`): the largest |rel| of every check over every
  point: incline start 2.8·10⁻¹⁶, period 2.6·10⁻¹³, peak 1.2·10⁻¹², mean 9.1·10⁻¹⁵, ledger 7.9·10⁻⁹ (README: «≤ 2·10⁻¹²»
  and the ledger at 10⁻⁸: true); lever balance 1.7·10⁻¹⁵, band 1.1·10⁻¹³, «bar» 3.2·10⁻⁴ (the sheet's rounded 4.49 N);
  pulleys 1.6·10⁻¹⁶ / 3.8·10⁻¹⁶. 0 refused, 24 / 24 / 24 / 48 / 48 / 48 points.
- **The sources** (the author's and E-RIG's downloads, read again):
  - 3B 1008539: every quotation in `kit.py`, README and RU README is in the sheet (01/13, sha256 0e55a33d…) or the
    shop page (47a6c486…); the «0.458 kg corresponds to 4.49 N» and the «each approx. 2.5 N» note are right. The shop
    page also says «three rows of holes» (the world draws one; irrelevant at level).
  - LD 340 911: «With cord groove, friction bearing, axial plug-in pin and socket. Made of unbreakable plastic»,
    «Plug and socket diameter: 4 mm each», «Effective pulley diameter: 50 mm» ✓. LD 342 23: «Max. load: 5 N», and its
    scope table's quantity column (`td.qty`; the 4 / 8 beside each code are stock flags) gives 2 × 340 911, 2 × 340 921,
    2 × 340 930 bridges and 1 load hook: «two 50 mm and two 100 mm» ✓.
  - PASCO ME-9807: «felt on two sides», «13 cm x 5 cm x 1.7 cm», «Approximate Mass: 110 g» ✓.
  - FIPI 2026: «динамометр … предел измерения 5 Н (С = 0,1 Н)», «три груза … массой по (100 ± 2) г каждый» ✓ (but see
    F-15: three loads).
  - The four FRP lab names in RU are those of the plan's quotation (`audiences_2026-11-12_plan.md`) letter for letter.
- **Checks run** (all passing): the world's tests with my build `LFVIZ_S08_ATLAS` 62 passed (`out/world_tests_built.txt`);
  `test_site_registry.py`, `test_checkpoint.py`, `test_restore.py -k "s08 or registry or site"` 157 passed;
  `test_i18n.py` static + S08's dynamic run 91 passed (`out/i18n.txt`); `site/readme.py --check` silent (OK).
- **Browser** (section «Browser checks» at the end): `demo_screens.mjs` EN and RU at 1280×800 and 390×844 all passed
  (808 ✓ / 844 ✓, 40 skipped each). The author's one EN failure is explained there: not a race in the page.
- **Mutants:** my own 45 of the world's Python code (none of the author's 41): **22 killed**, 23 survived (one of them
  equivalent on every reachable input). My 8 drawing mutants for `s08_screens.mjs` were not run: the brief's I/O gate stayed closed for 30 minutes (section «Browser checks»).

---

## Findings

### F-1 (error) — the incline's «closed form» references show the zeroed-hanging reading under the formula μ·N + W·sin α

**Where:** `engine/worlds.py:452-458` (the measurables `F_start`, `F_mean` with `ref_label` «μ_s·N + W·sin α (the static
closed form)» and «μ_k·N + W·sin α»), and their values at `worlds.py:627` and `:630`:
`F_start_cf = W_t + μ_s·N − zero_off`, `F_mean_cf = W_t + μ_k·N − zero_off`.

**Evidence** (`out/scan_checks.txt`, the built `lab.incline`, point 0: 10°, wood, zeroed hanging, no load):

| readout | shown | its label's formula, μ·N + W·sin α |
|---|---|---|
| F_mean, ref «μ_k·N + W·sin α» | 0.31119 N | 0.18060 + 0.18732 = 0.36792 N |
| F_start, ref «μ_s·N + W·sin α (the static closed form)» | 0.42805 N | 0.29745 + 0.18732 = 0.48478 N |

- `zero_off` is w = 0.0686 N when zeroed hanging and w·sin α when zeroed along the board. Only in the second case is
  `W_t + μ·N − zero_off` equal to μ·N + W·sin α (since m_w·g = w).
- Lab part 3 starts zeroed hanging (`lab_incline` preset, `_ZERO` default "hanging"), and 24 of its 48 points are
  zeroed hanging. On those the drawer puts the formula μ_k·N + W·sin α beside a value 0.057 N (at 10°) below it, and the
  reading agrees with that «closed form» exactly.
- So the Lab's own way «the dynamometer zeroed hanging, held along the board» (README §3) is hidden by the reference
  beside the readout: the student sees «reading = theory». It contradicts both the Lab-work rule (nothing hidden,
  the wrong path must give its wrong result visibly) and RULES' «a closed form appears only as a reference … next to
  the computed value»: here the reference is not the closed form.
- Mutants 22 and 23 (the reference's `zero_off` term changed or dropped) survive: no test pins these values.

**Fix:**
- Make `F_start_cf` = W·sin α + μ_s·N and `F_mean_cf` = W·sin α + μ_k·N (the block's closed forms, independent of the
  zero), or keep the instrument's value and label it «μ_k·N + W·sin α − w·(1 − sin α): the reading zeroed hanging»
  (and the zeroed-along case «… = μ_k·N + W·sin α»).
- Test both zero settings: at 10°, zeroed hanging, the reference is 0.36792 N while the mean reads 0.31119 N.
- Re-record S08.

### F-2 (should-fix) — the plot lags the pointer by up to half a second: the Watch caption describes a jump the plot does not show

**Where:** `engine/worlds.py:42` (`CHUNK_S = 0.5`) and `_samples` (`:566-574`): the pointer's samples are sent only when
half a second of world time has accumulated. `web/view.js` draws the plot only from the samples received.

**Evidence:**
- My screenshot of Watch at world 0.30 s (`demo_screens` EN 1280, `demo_s08_simple_machines_watch_en_1280x800.png`):
  the caption «at 0.26 s the dynamometer shows 0.77 N, then jerks up to 0.81 N» is on screen, and the plot is empty.
  The first samples arrive at world 0.50 s (1.0 s of playback at half speed).
- The poster (`docs/images/s08_simple_machines.jpg`, frame 75 = world 1.5 s) ends its curve at ≈ 1.0 s while the
  drawn pointer and the dashed mean (over cycles to 1.34 s) are at 1.5 s.
- The view's help says «the plot shows the pointer's reading against the time from the run's own samples up to the
  moment shown». `s08_screens.mjs` checks only that no sample lies after the moment (`n ≤ t·250 + 1`), not that the curve
  reaches it.

**Fix:** send the samples with every frame (`CHUNK_S` ≤ the frame step 0.04 s; the u16 quantisation keeps the bytes),
or let the view draw up to the frame's time; check in `s08_screens.mjs` that the plot's last sample is within one
sample of the frame's time. Re-record (sizes in README §6 and RULES §10 then move a little).

### F-3 (should-fix) — two ways quoted from unrounded indications, where the instrument reads to 0.1 N

**Where:** README §3 last row (and RU), STATUS (w2) «zeroed hanging along a 10° board (η 60.2 % against 50.9 %)»,
design note (4); the Watch caption at 11 s (`viz.py:388-392`) and README §3 Watch.

**Evidence** (`out/indep.json`; the instrument `dyn_mid` has division 0.1 N, as the Lab table shows it):

| place | quoted | what the dynamometer reads, η from the read W = 1.1 N, h/l |
|---|---|---|
| Lab part 3, 10°, wood, zeroed hanging / along the board | mean 0.311 / 0.368 N, η 60.2 % / 50.9 % | 0.3 / 0.4 N: η 63.7 % / 47.8 % (my Lab table row 1: «0.3 ± 0.1») |
| Watch, 30°, zeroed hanging | «with the middle of the swing 81.2 %, with the start 70.4 %, zeroed along 77.3 %» | middle 0.7 N, start 0.8 N: 78.6 % and 68.8 % (the README's own Lab row for the same set-up) |

- The README introduces the table with «read as the instruments read them on the built atlases»; this row is not.
- The same set-up (30°, wood, 110 g, zeroed hanging) gives 81.2 % in Watch and 78.6 % in README §3. Nothing says why.
- The Watch's zero effect (0.034 N, a third of a division, 81.2 → 77.3 %) is quoted to 0.1 % where the reading resolves
  ±0.1 N. This is the lessons' «captions that quote … instead of what the instrument reads».

**Fix:** quote the read values in the 10° row (0.3 vs 0.4 N, 63.7 % vs 47.8 %; the effect is half a division here, so
the rounding enlarges it — say so), and in the Watch caption say «the pointer's middle, 0.664 N, between the marks» or
give the read 0.7 N / 78.6 %. Pin the read values in `test_way_the_zero_along_the_board`.

### F-4 (should-fix) — at 10° the run starts with the thread pushing the dynamometer's hook: «the pointer starts on its stop» is an artefact

**Where:** `engine/worlds.py:400` (`self.dyn.drag(…)` without `extension0`); README §4 «at 10° the block holds by itself,
and the pointer zeroed along the board starts on its stop at 0»; STATUS (w7) «(−0.012 N)»; the test
`test_the_incline_starts_on_the_stop_where_the_block_holds_by_itself` (asserts the indication −w·sin α at t = 0).

**Evidence:**
- `Incline.drag`'s default `extension0` is «the least that holds the block at rest, 0 if it stays by itself». At 10° the
  block holds by itself, so the spring's force is 0 at t = 0.
- The moving parts' weight along the board, P_w = (m_h + m_s/2)·g·sin 10° = 0.01192 N, is then held by the block through
  the thread: the thread pushes. A real thread goes slack and the hook slides down until the spring holds it. Then the
  spring carries P_w at t = 0, and a dynamometer zeroed along the board reads exactly 0 (zeroed hanging it reads
  −w·(1 − sin α), its stop).
- The engine was reviewed for the drag's start (R-RIG E-1), not for this bench's moving-part weight with a self-holding
  block. The world takes the default and reports its consequence as a finding of the bench ((w7) is tagged [neutral]).
- It moves every 10° point's first slip earlier by P_w/(k·V) = 5.96 ms (0.24835 → 0.24239 s at 110 g on wood), and
  the event text «the dynamometer reads 0.00 N (the spring holds the block)» (`worlds.py:582-584`) is wrong there twice:
  the block holds by itself.

**Fix:** pass `extension0 = max(default, m_w·g·sin α / k)` (the spring at least carries its own parts), or ask for that
default in the engine (a STATUS item for `rigid.Incline.drag`); drop «starts on its stop» from README §4 and (w7); make
the start text conditional («the block holds by itself» where μ_s ≥ tan α); invert the test (indication 0 at t = 0
zeroed along the board).

### F-5 (should-fix) — the tests kill 22 of my 45 mutants; the drawn bench and the Lab's columns are not tied to the computation

**Where:** `tests/test_s08_simple_machines.py`, `tests/s08_screens.mjs`; my mutants `scripts/mutate_rw08.py`
(`out/mutants_rw08.txt`); the drawing mutants `scripts/drawmut.py` were not run (see «Browser checks»).

**Evidence** — the survivors, by what they leave untested:

| # | mutant | what nothing checks |
|---|---|---|
| 41 | Explore «Pulleys» `fixed: {"zero": "hanging"}` | every shown reading of the Explore pulleys (2w low over a fixed pulley) — the README's Explore numbers are rope pulls, `F_div` is never read |
| 22, 23 | `F_start_cf`/`F_mean_cf` with + / without `zero_off` | the incline's references (F-1) |
| 34, 43 | `tape_h` reads `s`; the protractor reads `arm` | which measurable an instrument reads (only 3 of 14 asserted) |
| 35–38 | Lab columns `W·a` → `W·l`, η inverted, η with the jerk, `W·L/(F·H)` | the formula columns (only `W` and `MFc` asserted) |
| 33, 39 | the Watch caption's `s`/`u` swapped; `pulled` at speed 1.0 while the caption says «half speed» | the captions' texts as recorded |
| 40 | Lab part 3 stops at 6 s | the Lab's stop |
| 42, 44 | the lever's weights labelled «1 × 100 g» for 50 g; the grade-7 incline variant on felt | the controls' labels, the variants |
| 19, 27 | the drawn pointer `D.F` = the rope's pull / the band's upper end instead of the reading | Python: nothing ties `bodies.D.F` to `meas.F`; `s08_screens.mjs` neither (it compares the drawing with `frame.bodies`) |
| 8, 28 | `S0` 0.10 m; the block drawn at `x` instead of `S0 + x` | the block's drawn place against the measured travel |
| 30, 31, 29, 25 | `MID_WINDOW` 0.3 s (shorter than a period); the friction band's η with μ_s; the start text with the unclipped indication; `TOL_CF` 10⁻³ | the info rows' numbers, the checks' tolerances |
| 15 | `hole = self.arm` | equivalent on every reachable input (the arms are selects; 0.10–0.40 m are holes from either pivot) |

The drawing mutants for `s08_screens.mjs` were not run (the I/O gate); «Browser checks» says what its code lets
through. The author's «41 of 41» used mostly constants and signs that the README-pinning tests catch; the
mapping from the computation to what the screen and the task sheet show is the weak part.

**Fix:** add tests: (a) Explore «Pulleys»' `F_div` at every point (fixed / tackle zeroed as used read the rope; a test
that the screen's `fixed` is "used"); (b) every Lab instrument's `reads` and every formula column on a point where
the right and the wrong expression differ; (c) the recorded captions' texts (EN, RU) against `viz.WATCH` and the
recording's speed; (d) `frame.bodies.D.F == meas.F` (lever, pulleys, incline) and `bodies.B.s == S0 + meas.s`; (e) the
stop of each Lab step; (f) the info rows' numbers (the friction band's η at 30°: wood 50.9 … 77.3 % is a closed form).

### F-6 (should-fix) — the pulleys' mass is stated «with its share of the bridge and the hook», but the engine is given it all as the turning sheave

**Where:** `engine/kit.py:131-140` (`RB.Sheave(radius, mass, …)`, `Tackle(…)` without `block_mass`); the stated assumption
in `kit.py`'s docstring, README §1 and the Pulleys' approximations («each 20 or 50 g with its share of the bridge and
the hook»), the info text of the slider (`viz.py:61`).

**Evidence:**
- `Sheave.bearing` subtracts the sheave's own weight from a movable sheave's bearing load (and adds it on a fixed one).
  So putting the bridge's and the hook's share into the sheave takes their weight off (or puts it on) the axle, which a
  frame does not do: a bridge carries its weight through its own plug-in axle into the hook, not through the sheave's
  bearing.
- Movable 50 g, 100 g: all in the sheave (the world) 0.74677 N, η 65.66 %, the axle 1.51 %; all in the frame
  (`block_mass`) 0.75241 N, 65.17 %, the axle 2.24 %. The difference (0.75 % of F) is a third of the μ band's width
  (0.74319 – 0.75007 N) and moves the README's «the axle takes 1.5 %» by half.
- LD 342 23 has two pulley bridges 340 930 (plastic rods) and one load hook 340 87: the movable block is a bridge
  plus the hook, so the split is a real one.

**Fix:** split the assumed mass into a sheave's (e.g. 10–20 g, its own band) and the frame's (`Tackle(block_mass=…)`
for the movable block; nothing for a fixed bridge hanging from the stand), or state «the whole mass taken as the
turning sheave» with its effect (+0.7 points of the axle's share at 50 g) in the approximations and README.

### F-7 (should-fix) — Russian labels: an ungrammatical control and an electrical «Нагрузка» for the weights

**Where:** `locales/ru.json` «The ball bearing in» → «Шарикоподшипник в»; `viz.py:43, 144` with the options «the middle
hole» → «среднее отверстие»; the msgid «Load» (`viz.py:50, 161-163`), which S08's catalogue does not define, so the
player takes «Нагрузка» from r14 / s32 / u45 (an electrical load).

**Evidence:** my RU screenshots (`shots_ru1/demo_s08_simple_machines_explore_ru_1280x800.png`, lab1): the control reads
«Шарикоподшипник в … среднее отверстие» (needs the prepositional «в среднем отверстии»), and the weights' control
«Нагрузка 2 × 50 г», beside «Плечо груза от оси» and «Грузы на бруске». The static i18n test cannot see either: the
msgid exists and its translation is a correct word elsewhere.

**Fix:** a label «Положение шарикоподшипника» (or «Ось рычага») with the options «среднее отверстие» / «крайнее
отверстие», and a msgid of S08's own for the weights («Load (weights)» → «Груз»).

### F-8 (should-fix) — README and STATUS repeat F-1/F-3/F-4 as findings of the bench

**Where:** README §3–§4 (EN, RU), STATUS (w2) and (w7), the design's note (4), RULES' §10 bullet («the incline's pointer
… on its stop below zero»).

**Evidence:** the texts for the shared documents carry the 10° row's unrounded η (F-3), «the pointer zeroed along the
board starts on its stop (−0.012 N)» (F-4) and the zeroed-hanging references (F-1) into the integrator's documents.

**Fix:** correct them together with F-1, F-3, F-4 before the integration, so that nothing in STATUS or the design
contradicts the re-recorded world.

### F-9 (nit) — the overlay «the plot» on screens that have no plot

**Where:** `web/view.js:17-19` (`OVERLAYS` for every screen); the Lever and Pulleys screens set `"overlays": []`.

**Evidence:** my screenshots of «Lever», «Pulleys» and Lab parts 1–2: «Show ▸ ☑ the plot», which does nothing there.

**Fix:** declare the overlay only on the incline (or hide it when `kind !== "incline"`).

### F-10 (nit) — «Dynamometer, read to its division 0.7000 N»

**Where:** the readouts `F_div` (Lever, Pulleys).

**Evidence:** the readout shows four decimals (0.4000 N, 0.7000 N) for a value read to 0.1 N: it suggests a precision
the reading has not.

**Fix:** give the readout the instrument's digits (0.7 N), if the player allows a per-readout format.

### F-11 (nit) — the dashed mean's label lies on the curve

**Where:** `web/view.js:179-183`.

**Evidence:** «mean over whole cycles 0.698 N» is written on the swing at 1280 px and illegible at 390 px (my
`incline_explore` screenshots).

**Fix:** put the label above the plot's top or at its right outside the curve's band.

### F-12 (nit) — the lever's arms «0.10–0.40 m» skip 0.35 m

**Where:** `viz.py:149` (`ARMS`); README §3 Explore «the load's arm 0.10–0.40 m»; README §3 row 2 «0.10–0.40 m».

**Fix:** say «0.10, 0.15, 0.20, 0.25, 0.30 and 0.40 m» (or take 0.10–0.35 in steps).

### F-13 (nit) — the block's weight is read the same however the dynamometer was zeroed

**Where:** `viz.py:191-193` (`dyn_w` reads `W`).

**Evidence:** with «zeroed as it is used» (along the board) the same dynamometer hung vertically reads W + w·(1 − sin α)
(0.057 N more at 10°). The world reads W exactly; the procedure does not say that the block is weighed with the zero
set hanging.

**Fix:** a line in the instrument's note and the procedure: «weigh the block with the zero set hanging, then set it as
it is used».

### F-14 (nit) — Russian wording

**Where:** `locales/ru.json`.

**Evidence and fix:** «то застревает, то скользит» → «то останавливается, то проскальзывает»; «Найдите КПД доски» →
«Найдите КПД наклонной плоскости»; «Угол динамометра от вертикали» → «Угол динамометра с вертикалью»; «Динамометр
рывком показывает больше» → «Показание динамометра рывком растёт».

### F-15 (nit) — four 100 g loads for the pulleys, where FIPI's kit has three

**Where:** `viz.py:163` (`_PULLEY_LOAD` 100–400 g), README §1 (the loads are FIPI's (100 ± 2) g).

**Fix:** name the source of the fourth load (a second kit, or LD's weights), or stop at 300 g.

### F-16 (nit) — the start's event text at 10°

**Where:** `worlds.py:581-584`.

**Evidence:** «the dynamometer reads 0.00 N (the spring holds the block)» at 10°, where the block holds by itself and
the spring holds nothing. Part of F-4; listed so that the text is fixed even if the start condition stays.

**Fix:** as F-4.

### F-17 (nit) — the label «F, scale 0 … 5 N» runs into the dynamometer in Russian

**Where:** the schematic's dynamometer label at the lever (F-S5's placement; S08's layout gives the room).

**Evidence:** RU 1280×800 «Рычаг»: «F, шкала 0 ⋯ 5 Н» starts under the housing's right edge and ends at the canvas's
edge.

**Fix:** give `dynPart` a label side or offset at the lever (the lever's dynamometer is at the canvas's right).

---

## Checked and found right

- The physics of every bench against my own computation (above), including the zero's orientation: a dynamometer
  pulling up (lever, movable pulley) has no offset zeroed hanging, pulled down over a fixed pulley it reads 2w low,
  along a board w·(1 − sin α) low; the lever's l·cos φ for a pull at the bar's hole line; the stick–slip cycle's period,
  jump k(A − Δ), the mean and the middle of the swing.
- The engine's conventions (RULES' table): `Pull.direction` φ from the upward vertical toward +x ↔ `axis_rad` = π/2 − φ;
  positions along the bar from its middle; the tackle's order m1, f1, m2, f2 ↔ the rope path; every movable body's
  travel stated (`travel_m`, `travel_rad`); `Tackle` without a slanted pull (E-RIG's limit), `Pivot` a line contact as
  stated, `Dynamometer.drag` along the board (β = 0), `Lever.band(…, "force")` from 0 (R-RIG's fix).
- The drawn bench equals the computed one where `s08_screens.mjs` looks (arms, angles, vertical rope, s = n·h); the
  dimension H is the top surface's corner L·sin α + t·cos α.
- The «ways» table's other rows, the bands (τ₀ ≤ 0.1 division; the axle μ; the speed's 0.009–0.14 N), the sizes
  (2.09 MB; points ≤ 25.3 kB; atlases ≤ 1.14 MB; my build 2 138 233 B on disk with the index), the CPU (my build 21 s
  wall, atlases 15.0 s of CPU).
- The shared edits: `news.json` (null), `RATE_KB` 0.1 (my `pulled_felt` 257 268 B raw / 500 frames, 39 kB gz), `PLAN`
  (None, None, None, False), `pages.yml` (s08 in «tests s0» by prefix; the built tests' loop), `posters.json` (key =
  my build's `pulled`), the root READMEs (`readme.py --check` silent), «plastic» → «пластик» (one translation for the
  msgid across catalogues; `test_i18n` passes). The `demo_screens.mjs` guard for a body-only bench is right; its later
  skip says «circuit: the oscilloscope's checks» for a bench without a circuit (wording only).

## Browser checks

- `demo_screens.mjs s08_simple_machines` 1280×800 and 390×844, my build, my server 18741:
  EN **all passed** (808 ✓, 40 skipped; `out/demo_en.txt`), RU **all passed** (844 ✓, 40 skipped; `out/demo_ru.txt`).
- **The author's EN failure** «an off-grid value (pulley_g 35) is computed live» at 1280 px (`w08/work/browser/demo_en.txt`,
  byte-identical to `demo_en_run1.txt`, so one run kept twice). By the author's own live-point cache
  (`w08/runs/atlas-live/s08_simple_machines/pulleys/`): `point.log` (opened at the spawn) 16:01:06, the point
  `0815438495444ae0.lfpt.gz` 16:02:39, so the point took **≈ 93 s** of wall time. `demo_screens` waits at least 90 s
  (max(90 s, 1.5·cpu + 30 s), cpu ≈ 0) and gave up just before it arrived. The 390 px pass then hit the cached point.
  The same point (the same key, so the same code) took **4.9 s** on my server (spawn 16:58:50.4, file 16:58:55.3), and
  my 1280 run passed. So it is a timing margin under the host's load at that minute, not a race in the page or the
  world. The cause of the 93 s (CPU or I/O contention on cpuset 8-11; I/O pressure here reached 30 % this afternoon)
  is a hypothesis. [neutral]
- My screenshots (`pw/shots_en1`, `shots_ru1` in my notes) show F-2 (an empty plot under the 0.26 s caption), F-7,
  F-9, F-10, F-11, F-17. The task sheet's PDF has every column of every part (4 pages).
- **Drawing mutants on `s08_screens.mjs`: not run.** The runner (`scripts/drawmut.py`, `drawmut.sh`: a private build
  of each mutated copy, a server on 18742, `s08_screens.mjs` EN 1280×800) built the unmutated base and then waited
  more than 30 minutes at the brief's gate: `/proc/pressure/io` full avg60 stayed at 29–33 % (other users' load), above
  20. I stopped it. What its eight mutants would meet follows from the test's code, so this is an expectation, not a
  result:
  - the drawn pointer at the rope's pull or the band's end (Python 19, 27) and the block drawn at x or with S0 = 0.10 m
    (8, 28) survive by construction: `bench()` compares the drawing with `frame.bodies` (the mutated values), never with
    `frame.meas`;
  - one weight too many on the lever (view.js `n_weights + 1`) survives: no check counts the drawn weights;
  - a fixed pulley's hand moved 0.3 grid units, the tackle's sheaves at 2.2R, the load at the wrong hole with the last
    pivot: should be killed (`vertical`, the arm `a` against `meas.arm`);
  - the plot drawing every received sample whatever the moment: probably equivalent, as the samples arrive in chunks
    that never lead the frame (F-2).

  So F-5 (d) stands on the code, not on a run.
