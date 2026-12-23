# Review AB4-S34: the school world `s34_mirrors` («Mirrors: the law of reflection, plane and curved mirrors»)

**Status: awaiting processing.**

- **Reviewer:** internal (Claude subagent). I wrote none of the code under review.
- **Date:** 2026-12-23.
- **Under review:** the snapshot of W34 (repository at adb7f43 plus the world). Only what is new or changed was
  reviewed:
  - `visualizations/s34_mirrors/` (every file);
  - `docs/images/s34_mirrors.jpg`;
  - the S34 lines in `planned.json`, `news.json`, `posters.json`, `test_site_registry.py`, `test_checkpoint.py`,
    `test_i18n.py`, `site/plan.py` (MINUTES), `pages.yml` and the regenerated root READMEs.

  The file hashes are in `reviewed_files.sha256`.
- **Not reviewed:** the AB4-b engine (posed surfaces, `trace_scene`, `Coating`, `plate`, `image_screens`,
  `core.data_optics`). It was reviewed and processed earlier (`reviews/archive/2026-12-22_internal_AB4-engine-*`).
  S34 uses it as documented; I found no use of the engine against its stated limits (see F-4 for one place where the
  world does radiometry of its own).
- **Environment:** Docker image `lfphys-viz`, CPU only (`LFPHYS_NO_GPU=1`), at most 2 CPUs and 4 GB per container.
  - The browser runs used `mcr.microsoft.com/playwright:v1.58.2-jammy` against a private server on another port with
    the builder's full private build.
  - Nothing was rebuilt. Mutants ran on a copy of the tree, never on the snapshot.

## Summary

| severity | count | ids |
|---|---|---|
| error | 1 | F-1 |
| should-fix | 7 | F-2 … F-7, F-17 |
| nit | 9 | F-8 … F-16 |

**Confirmed by my own code** (no engine import; `scripts/check_disc.py`, `check_bench.py`, `check_plate.py`; outputs
in `out/`):

- **The disc.**
  - The ray's edge at the rim is asin(1/100) = 0.573°.
  - At 40°: Al with a half-wave film 90.88 %, the back-silvered 4 mm mirror's silver 82.95 % and front face 4.90 %,
    2.849 mm apart. The silver's ray reads +1.633° on the rim.
  - At 80°: front face 39.16 % against silver 35.60 %.
  - At 45° (the flash): 5.36 % (luminous), the rays 2.961 mm apart, a group delay of 36.9 ps.
  - Gold at 40° is 81.7 % with my linear interpolation and 81.9 % with the engine's PCHIP of the same J&C nodes (F-16).
- **The film band** (Gao's n(550) = 1.47909, so a half wave is 185.92 nm):
  - bare: 92.19 / 91.54 / 90.56 %;
  - quarter wave: 88.44 / 83.60 / 80.96 %;
  - half wave: 88.22 / 91.54 / 90.26 %.

  The README prints 92.2 / 91.6 / 90.6, 88.5 / 83.7 / 81.0 and 88.3 / 91.6 / 90.3. The differences of ≤ 0.05 come from
  linear against PCHIP interpolation.
- **The bench**, by my own 3-D conic-mirror tracer:
  - Coddington at 10°, d = 300 mm: 146.608 / 153.498 mm.
  - The sharpest places: RMS 149.817, along 146.469, across 153.379 mm (README: 149.80, 146.46, 153.38; see F-4).
  - At 3 m, straight: near-axis focus minus best RMS focus is 0.508 mm for the full mirror and 0.126 mm with the
    12.7 mm iris. The ratio is 0.248, which is third-order spherical aberration: the marginal LSA is 0.7608 and
    0.1885 mm, and the best RMS place lies at 2/3 of it (0.507 and 0.126). So the README's «a quarter: the shift grows
    as the square of the aperture» holds.
  - At 3 m, turned by 10°: across − along = 3.295 mm against Coddington's 3.277 mm.
  - At 10 km: best focus 99.456 mm.
  - Back-silvered plate, d = 100 mm, 10°: the silver's image is 5.030 mm farther (tangential), and the two images are
    0.4516 / 0.9032 / 1.3548 mm apart across for 2 / 4 / 6 mm.
- **The plate**, by my own 2-D aimed-ray parallax:
  - b₀ (front image) = 100.740 mm for 2 mm at 15° and 102.718 mm for 6 mm at 30°;
  - b₀ (back image) = 103.096 … 109.784 mm;
  - b₀ − t/2 = 99.74 and 99.72 mm.

  So «the second candle seen through the glass appears nearer» is right.
- **The material files** of the refractiveindex.info database (Al Rakić, Ag/Au Johnson–Christy, SiO₂ Gao, soda-lime
  Rubin-clear) were downloaded. Their sha256 equal those recorded in `lfphys/sources/materials_2026-11-18.md` and
  `optics_data_2026-12-21.md`.
- **The built atlases.** `scripts/atlas_numbers.py` read every plane, curved and focal point (`out/atlas_numbers.txt`):
  - −75.0 and −150 mm;
  - 77 direct-light and 380 lightbox positions left out;
  - the sizes 125 / 172 / 745 / 28 / 32 / 45 / 412 kB and 211 / 233 kB.

  All agree with the README.
- **Browser runs:** see the section «Browser checks» at the end.

---

## Findings

### F-1 (error) — «Sharpest image» behind the lightbox: the scan's last lit position taken for the sharpest

**Where:** `visualizations/s34_mirrors/engine/bench.py:376-403` (`smallest_blur`: `nanargmin` at 394, the end test at
395). Shown by `worlds.py` as the readout `s_best` (reference: the mirror formula), as `m_img` (393) and in the check
`best_focus` (521).

**Evidence** (`out/atlas_numbers.txt`, built atlas «curved», and `out/probe_bench.txt`, the world's own code):

- At 0° the reflected light is stopped by the picture's lightbox at z = −d − 0.5. `spots` therefore returns NaN for
  every screen position beyond s ≈ d + 0.5.
- The scan of `smallest_blur` runs to the near-axis image + 60 mm. `np.nanargmin` then picks the last lit position.
  The guard `k == 0 or k == len(zs) − 1` only tests the array's ends, not the last finite one, so it does not catch
  this.

The result is a «sharpest image» at the lightbox:

| mirror at 0° | d (mm) | s_best shown | the real sharpest place, my tracer without the lightbox | mirror formula |
|---|---|---|---|---|
| concave sphere | 150 | 150.48 mm | 299.46 mm | 300 |
| paraboloid | 150 | 150.48 mm | 304.31 mm | 300 |
| paraboloid | 200 | 200.48 mm | 202.16 mm | 200 |

- The «magnification» at s_best is −0.98 instead of ≈ −2 (d 150).
- The `best_focus` info check prints a −50 % «difference» from the mirror formula.
- Off-grid, d = 110 mm at 0° gives 110.50 mm (the image lies at 1100 mm).

These three Explore points are public (the site's «Concave and convex» at 0°). The README's «the sharpest image …
(the mirror formula: …)» reading is wrong there.

**Fix:**
- In `smallest_blur`, treat a minimum at the last finite position of the scan as an end (or cut the scan where the
  light stops landing) and return None: «no sharpest place in front of the lightbox».
- Do the same for `s_bx` and `s_by`.
- Add a test: 0°, d = 150 → `s_best` None, and the `m_img` note.
- If a value is wanted, say «the light is stopped by the lightbox before it gathers» in the readout's note.
- Re-record S34.

### F-2 (should-fix) — the strips' memory estimate is a constant 60 planes; off-grid live points can need 4× that

**Where:** `worlds.py:339-345` (`StripSimulation.estimate_bytes` returns `B.memory_estimate(60)`, commented «at most
about 60 positions»), with `bench.positions` (333-373).

**Evidence** (`out/probe_bench.txt`): set-ups inside the Explore controls' spans (d 60–500 mm, tilt 0–10°), which the
server's live endpoint accepts as off-grid values, give these position counts:

| set-up | positions | memory by the world's own formula |
|---|---|---|
| d 110 mm, 10° | 553 | 5.04 GB |
| d 130 mm, 10° | 89 | 1.48 GB |

The real image then lies 0.9–1.3 m away and every millimetre between the line foci is a screen. The CPU grows in
proportion to the positions (~10× an atlas point).

- The server's pre-check passes such a point with 1.26 GB. It then dies on `RLIMIT_DATA` or the CPU limit after
  minutes with a generic 503, instead of the world's refusal in its own words.
- The other side of the constant: 1.26 GB is more than the default live-point budget of a 4 GB server
  (0.85 × 1.2 GB = 1.02 GB). There every mirror-bench live point is refused, even the cheap ones (d 175 mm: 41
  positions, 1.11 GB by the formula).
- My `demo_screens.mjs` run at the default budget failed 4 checks: «an off-grid value (d_mm 150 / 175) is computed
  live» and «no page error» (400) on «Plane mirror» and «Concave and convex» (`out/demo_en_default_mem.log`). With
  `LFVIZ_POINT_MEM_GB=2.2` they pass. The owner's compose file gives `lf-viz` 6 GB (point 1.8 GB, 0.85 × = 1.53 GB),
  so the grid's points fit there. The CI's browser step runs only the toy worlds, so CI is not affected.

**Fix:**
- Estimate from the set-up: `positions` costs 1–2 s, or count them by the same rule.
- Or cap the 1 mm run: past ~60 positions, step by 2 or 5 mm, or refuse with «the image is too far / too spread for a
  live point».
- State in RULES §10 / README §5 that a live mirror-bench point needs ≥ 1.5 GB of point budget
  (`LFVIZ_POINT_MEM_GB`, or a server container ≥ 5 GB).

### F-3 (should-fix) — Explore «Concave and convex» at 0°: 15 of 30 points are black at every position, and their readouts describe light no card receives

**Where:** `viz.py:404-412` (tilt {0°, 10°}, `WINDOWS["card"]` 60 mm); README.md:56-58 / README.ru.md (same place).

**Evidence:**
- `out/atlas_numbers.txt` shows every screen black (5/5 … 26/26) at all 15 straight points.
- The geometry: a ray from the 40 mm picture to the 50.8 mm mirror crosses any plane between them at |y| ≤ 25.4 mm.
  The card is ±30 mm, so it stops every ray at every position, not only «at the image's place» as the README says.
- These points still show «Sharpest image» 149.86 mm with its mirror-formula reference, and a magnification. Both
  are computed without the card's shadow (`smallest_blur(shadow=False)`), so they describe light that never reaches
  any card shown. F-1 makes three of them wrong as well.
- The builder estimates about half of the screen's 1.2 CPU h for these black strips.

**Fix (my recommendation for the owner's choice the builder left open):**
- Use a card smaller than the mirror at 0°, for example Lab part 3's 10 mm or a 20 mm card. Then the image appears
  with the card's shadow as a hole, which is the real lesson of a straight bench.
- Or keep one 0° point per mirror.
- In either case:
  - the README should say «at every position»;
  - `s_best`, `s_bx`, `s_by` and `m_img` at 0° need a note: «without the card: the card stops all the light here».

### F-4 (should-fix) — the single points' solid angle is called exact but omits the surface's slope; the world does radiometry the engine does elsewhere

**Where:** `engine/bench.py:159-172` (`_toward_mirror`). Its docstring says «the solid angle of a patch of the surface
over its local x-y projection is dA_proj |D·e_z| / r² (exact for a surface given over its local plane)».

**Evidence:**
- For z = f(x, y) the patch's solid angle is (D · (−f_x, −f_y, 1)) dA_proj / r². The term −D_x f_x − D_y f_y is
  missing.
- At the rim of the R = 200 mm sphere, f′ = 0.128. For a picture point at 300 mm, D_⊥ ≈ 0.085, so the weight is off
  by ≈ 1 %, growing with the radius.
- `check_bench.py` runs both weights on the same dense deterministic grid:

  | readout | exact weight | the world's weight | README |
  |---|---|---|---|
  | RMS place | 149.817 | 149.807 | 149.80 |
  | along | 146.469 | 146.456 | 146.46 |
  | across | 153.379 | 153.373 | 153.38 |

  So two printed digits change («149.82», «146.47»), within the 0.02 mm refinement. The 3 m values (0.508 / 0.126)
  do not change.
- Mutant M09 (the picture's cos θ dropped from the weight entirely) survives the world's tests.

**Fix:**
- Use (D·N_s) dA_s, where N_s and the slope come from the shape (`R.Quadric` gives the sag), or aim the rays at a
  plane disc as the engine's `_scene_launch` / `imaging.spot` do (their dΩ is exact for a plane).
- Better: an engine `spot` for scenes (`imaging.spot` exists only for centred systems), so that the world stops doing
  its own radiometry (AGENTS §3.5: physics in the engine).
- Correct the docstring in either case.

### F-5 (should-fix) — README numbers not pinned by any test, and mutants that survive

**Where:** `tests/test_s34_mirrors.py`.

The tests pin the disc's shares, the edge, 1.6°, 2.85, 39.2 / 35.6, 0.45 / 0.90 / 1.35, 0.51 / 0.13 / 3.3, 100.7 /
102.7 / 99.7 and the captions. Not pinned (all correct today by my checks, but free to go stale):

- 149.80 / 146.46 / 153.38 and Coddington's 146.61 / 153.50 (README:54-56);
- −75.0 / −150 mm (README:59-60);
- the silver's image «5.0 mm farther» (README:49);
- 99.46 mm (README:85);
- the fainter image's 103.1 … 109.8 mm (README:77-78);
- 77 and 380 left-out positions (README:168-169);
- the gold's 40.8 / 95.9 % (README:38);
- the size table (§5).

**Mutants** (`scripts/mutants.py`; 26 mutants on a copy, the world's tests without the build, as the viz-tests
shard runs them; `out/mutants.txt`): **10 killed, 16 survived.**

Killed: M01–M04, M06, M15–M17, M19, M26.

Survived:

| mutant | what it changes |
|---|---|
| M05 | the sharpest place refined at 0.1 mm instead of 0.02 |
| M07 | screens built up to 3 mm *beyond* the lightbox at 0° |
| M08 | `direct_light` blind to cards less than 10 mm along the axis |
| M09 | no cos θ at the picture in `spots` |
| M10 | the eyes 20 mm apart |
| M11 | the «fainter image» taken from the second inner reflection |
| M12 | the focal reference's far picture at 10 m instead of 10 km |
| M13 | the law check cannot fail |
| M14 | the flash caption's 2.96 → 2.97 |
| M18 | the card half as large in the spots' shadow |
| M20 | the plate's two lab references swapped |
| M21 | the iris at the pole instead of 3 mm before the rim |
| M22 | the sampling check cannot fail |
| M23 | the Airy check cannot fail |
| M24 | 512 instead of 1152 rays in the atlas |
| M25 | the plane's resolution always 64² |

Notes:
- `test_the_screens_positions` checks `positions` against `direct_light` itself, so it cannot catch a wrong
  `direct_light` (M08).
- Its 0° assertion (`max(pos) < d − 3`) is checked on d = 300 mm only, where no position comes near the lightbox, so
  it cannot catch M07.
- The `-k built` run on a fresh CI build would catch M14 (the captions test) and very likely M05 (0.51 pinned to two
  decimals).
- M07, M08, M10, M11, M12, M13, M18, M20, M22 and M23 no test catches in either mode.
- I cannot tell for M09, M21, M24 and M25 without a rebuild.

**Fix:**
- Pin the listed numbers in the `built` tests, in both languages, as the others are.
- Add an independent test of `direct_light`: a known set-up with the expected count (the build's 77) or a closed-form
  edge case where a card corner just sees a picture corner.
- Pin b₀ of the fainter image and `lab_reference` (`b0_front`, `b0_back`, `f_far` = 99.46 mm).
- Test the 0° lightbox cut on a set-up where it bites (d = 150 mm: no position ≥ 147 mm).
- For the checks that must be able to fail (law, sampling, Airy), add a negative test: feed a wrong value or a coarse
  image and expect ✗.

### F-6 (should-fix) — the «fainter» and «brighter» labels are wrong at grazing incidence

**Where:**
- `viz.py:167-174` (`disc_faint`, `meter_faint` «the fainter reflected ray»);
- `viz.py:228` (the hint «the fainter ray comes from the glass's front face, the brighter one from the silver»);
- `worlds.py:91-94` (`faint`, `P_faint`);
- the columns «β faint», «faint, %».

**Evidence:** at 80° (built, and `check_disc.py`) the «fainter» meter reads 39.2 % and the «brighter» 35.6 %. My
check finds the crossover between 70° and 80°, and the disc accepts up to 85°. The README notes it («the fainter ray
outshines the brighter one»), but the instruments name a ray by a property it does not have at those angles. On a
bench where «nothing is hidden», the label contradicts the reading.

**Fix:** name the rays by their origin: «the glass's front face's ray» / «the silver's ray» (RU «луч от передней
грани стекла» / «луч от серебра»). Do this in the instruments, measurables, columns and the hint, in EN and RU.

### F-7 (should-fix) — the plate's reading «from the middle, both 99.7 mm» is a coincidence of the two set-ups quoted

**Where:** README.md:76-77, README.ru.md:76; `test_ways_of_the_plate` pins it.

**Evidence** (`out/check_plate.txt`): b₀ − t/2 is 99.74 (2 mm, 15°) and 99.72 (6 mm, 30°), but:

| plate, view | b₀ − t/2 |
|---|---|
| 2 mm, 30° | 99.91 |
| 4 mm, 15° | 99.48 |
| 4 mm, 30° | 99.81 |
| 6 mm, 15° | 99.22 |

Paraxially b₀ − t/2 = a − t(1/n − 1/2) ≈ a − 0.16 t. Read as written, the sentence suggests the plate's middle is
where the image «really» is. The design's open question («read from the front face instead of its middle») is not
answered by it either. Which reading is right depends on what is compared:
- the front face is the mirror for the brighter image;
- the candle's apparent shift t(1 − 1/n) is a separate effect.

**Fix:**
- Give the range (99.2–99.9 mm over the six set-ups) instead of «both».
- State the two effects: the brighter image lies a behind the front face, and the second candle is seen nearer by
  ≈ t(1 − 1/n) at normal view.
- Pin the range rather than the coincidence.

### F-8 (nit) — `kit.py`'s copy of S36's picture code

**Where:** `engine/kit.py:169-328`.

**Assessment:** acceptable.
- It is apparatus, not engine physics: the chart, the filters' curves and the lamp's white setting.
- The copy is guarded bit for bit by `test_the_picture_is_s36_s`, which runs in CI's shard «s3 s4» where both worlds
  are present.
- It keeps S34's key independent of S36's edits. Importing `s36_lenses.engine.bench` is allowed
  (`registry.world_imports`), but would re-record S34, 2.4 CPU h, on every S36 Python edit.

**Suggestion:** when S37/S38 need the same picture, move the chart and the lamp into one shared place (e.g. a small
`lfphys.tools` or `core.optics.imaging` test-chart helper) instead of a third copy.

### F-9 (nit) — the view's path groups differ from the run's for the glass plate

**Where:** `web/view.js:93-98` against `engine/disc.py:69-79`.

For `glass`, the run calls the back face's reflection `main` (gen 3, one partial reflection). The view's `groupOf`
returns «front» for any `partial === 1 && mirror === 0`, so it colours the back face's ray as the front face's.
The disc screens offer no glass, but `check_params` accepts it for a live disc.

**Fix:** mirror `group_of` exactly. The view does not receive `gen`, so send the group per segment instead.

### F-10 (nit) — «400 mm from the plate's middle»

**Where:** `engine/candle.py:11, 35, 48`.

The eyes are placed 400 mm from the origin, which is the front face's centre, not the plate's middle (t/2 behind it).
The effect is ≤ 3 mm in 400 mm. Correct the words.

### F-11 (nit) — `_threads` fails with NameError without `resource`

**Where:** `engine/bench.py:490-497`.

If the `import resource` raises, the next line still evaluates `getattr(resource, …)`. This is only off POSIX.
Guard it with `lim = -1` before the comparison.

### F-12 (nit) — «the usual design» of protected aluminium has no source

**Where:** `engine/kit.py:15`, README.md:134 and the RU README.

The half-wave film is stated as «the usual design that keeps the visible reflectance near the bare metal's». The
assumption is correctly marked and its band is shown. «Usual» is a claim, though.

**Fix:** cite a maker's printed average reflectance that only a half-wave (not a quarter-wave) film can meet (e.g. a
«Ravg > 90 % 450–700 nm» line), or drop «usual».

### F-13 (nit) — Lab part 3's «blur» instruments read an RMS to 1 µm

**Where:** `viz.py:198-203`.

«Blur of a far point across / along (RMS)», division 0.001 mm, is an exact-ray statistic no student instrument
measures. A student judges sharpness on the card, which the strip shows. AB4-a's lesson was: show what the instrument
reads.

**Fix:** label it as the bench's computed value («computed: RMS of the spot»), or drop it from the instruments and keep
it as a readout.

### F-14 (nit) — the edge reading at 0°

**Where:** `worlds.py:283`; README:66-67.

`min(|rim_lo|, |rim_hi|)` gives +0.57° at α = 0. The README's «0.57° less» does not hold there, because both edges are
equally near the normal. Say «at α > 0».

### F-15 (nit) — the CI estimate and the build's wall time in the proposed texts

**Where:** `site/plan.py:81-83`, and the builder's proposed RULES budgets line.

- `MINUTES["s34_mirrors"] = 40` is realistic. 2.43 CPU h over the record job's 4 processes is ≈ 36 min at this host's
  speed, and 33–73 min on runners 0.9–2× as slow. It only orders the matrix, and is far under the 340-minute limit
  and under u45's 154-minute part. **No SPLIT is needed.**
- The comment's derivation from S36's ratio (55 CI min / 4.4 CPU h) is fine as a start.
- The builder's proposed RULES line says «at `--jobs 2`», while the README and `final.md` §1 say `--jobs 1`. Make
  them agree before the integration copies the line.

### F-16 (nit) — gold's 81.9 % rests on the interpolation of J&C's coarse nodes

**Where:** README.md:37-38.

Between 495 and 550 nm the J&C table has nodes ~25 nm apart, and gold's R climbs steeply there.
- With linear interpolation of the same file, gold at 40° is 81.7 % (nine samples) and 81.8 % (1 nm integral).
- The engine's PCHIP gives 81.9 %.
- R(530 nm) differs by 0.5 points between the two.

The engine states its interpolation error. The README prints the gold value to 0.1 % with no band. Either add
«± 0.2 (the table's interpolation)» or print 82 %.

### F-17 (should-fix) — `demo_screens.mjs` fails «lab part 2: the plot is drawn» at 390×844 every time here

**Where:** Lab part 1b (`double`, the second lab step) on a phone, checked by
`visualizations/tests/browser/demo_screens.mjs:1277-1278`.

**Evidence:**
- On my private server (the builder's full build, `LFVIZ_POINT_MEM_GB=2.2`) the check failed in all three runs at
  390×844: EN, RU and an EN rerun (`out/browser_demo_en.log`, `browser_demo_ru.log`, `browser_demo_en_390_rerun.log`).
  Each time it sampled `colours: 1`. Every other check passed, and 1280×800 passed fully.
- The builder's `final.md` §3 calls it flaky («all passed on its rerun»). I could not reproduce that.
- The screenshot of the same moment shows the plot drawn (parabola fit, points with error bars). So the check samples
  a canvas that is blank or about to be redrawn. Possible causes: `.dm-plot` matches another, hidden or 0-sized
  canvas first, or a ResizeObserver redraw clears it at that width.

The brief's done-criterion («all passed» at both sizes and in both languages) is not met as delivered.

**Fix:** find which canvas the check reads at 390 px for this step (the builder's `dbg.mjs` pattern), then fix the
view or plot layout, or, if it is the check's race, fix it in the framework test and record that in STATUS. Do not
accept it as flaky.

---

## Layers and rules

- No engine physics is duplicated except the single-point radiometry of F-4.
- The disc, the bench and the candle are orchestration: grouping, aiming, rim crossing, Richardson.
- `school_laws` (the mirror formula, Coddington) are references only, shown beside the computed values.
- The view computes nothing but the light front's run along a segment, (c t − gpl₀)/n_g, and pixel layout.
- SPDX lines are in every `.py`, `.js` and `.mjs`.
- There are no /tmp or private host paths in the world's files.
- «the owner» is used, and there are no gendered pronouns for persons («his» only for Rubin's data, quoting the
  engine's catalogue).
- The EN and RU READMEs carry the same numbers. A counter over both found only formatting differences («70 × 70 мм»
  against «70 mm square»).
- The world has no command-line scripts. The tests' `s34_screens.mjs` follows S36's pattern.
- The idealisations are all stated in the drawer and README §4:
  - the parallel ray;
  - the film's band;
  - the thick silver;
  - the absorbing edges;
  - no direct light, counted per point;
  - the floor;
  - the eye not composed with a mirror (STATUS V59 (g));
  - point candles and 1′ acuity.

  The eye: the design's «the eye of S36 sees the virtual image» is replaced by near-axis lines and the two-eye
  parallax. This is physically adequate for locating a virtual image, and the builder records it as open.
- Values: the material data are the engine's reviewed sets (hashes match). The film thickness is an assumption with a
  band. I found nothing tuned to a published value.

## Shared files

- `test_i18n.py` SMALL `{"quality": "coarse"}`: fine (a few minutes of the «tests s0» shard).
- `test_site_registry.py` RATE_KB 0.03: 13 261 B / 560 frames = 0.0237 kB, so it is fine.
- `test_checkpoint.py` PLAN: fine.
- `planned.json`: S34 added mutually to S37's and S38's `related`, matching `VIZ["related"]`.
- `news.json`: null.
- `posters.json`: the entry's 52 837 B match the file.
- `pages.yml`: the `-k built` step includes s34.

  Only the four `test_built_*` tests run there. The `test_ways_*` tests that pin the README run in the viz-tests shard
  on points computed by the run, which is equivalent for the cheap atlases.
- MINUTES: F-15.
- The live budget: F-2.

## Browser checks and test runs (outputs in `out/`)

**World tests:**

| run | result |
|---|---|
| `s34_mirrors/tests` with `LFVIZ_S34_ATLAS` (the builder's full build) | 39 passed |
| `s34_mirrors/tests` without a build | 29 passed, 10 skipped |
| `test_site_registry.py` | 145 passed |
| `test_i18n.py` (static) | 87 passed |
| `test_checkpoint.py`, `test_restore.py` `-k s34` | 3 passed |

**Browser runs** (private server on another port, the builder's full build):

| run | result |
|---|---|
| `demo_screens.mjs s34_mirrors`, default point budget of a 4 GB server, EN 1280×800 | 4 failed: the off-grid live points of «Plane mirror» (d 150) and «Concave and convex» (d 175) refused with 400 (F-2) |
| `demo_screens.mjs`, `LFVIZ_POINT_MEM_GB=2.2`, EN 1280×800 + 390×844 | 1 failed: F-17 |
| `demo_screens.mjs`, `LFVIZ_POINT_MEM_GB=2.2`, RU 1280×800 + 390×844 | 1 failed: F-17 |
| EN rerun at 390×844 | 1 failed: F-17 |
| `s34_screens.mjs`, EN and RU, both sizes | all passed |

The live off-grid points were computed on a cold cache within the check's limits.

**Not checked:**
- the site build (`site/build.py` + `check.py`);
- the poster's regeneration;
- a CI run (MINUTES is an estimate: F-15).
