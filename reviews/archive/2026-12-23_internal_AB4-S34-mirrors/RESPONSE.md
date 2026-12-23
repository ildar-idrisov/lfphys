# Response to review AB4-S34: the school world `s34_mirrors`

**Processed 2026-12-23** by step P34, a subagent that wrote neither the review nor the world (`../../README.md`, rule 1
for responding), under the integrator's decision for each finding (the owner's delegation of 2026-12-19, `AGENTS.md`
§1). Worked in W34's snapshot (the repository at adb7f43 plus the world); the integrator merges it. The review's text,
scripts and outputs are kept as delivered; its scripts needed no path change after the move (they take the repository, a
copy of it or a build as an argument).

**Decisions: all 17 findings accepted; 16 fixed, F-8 kept as it is (the review agrees).** Nothing rejected or deferred.
Corrections tagged [error in earlier]: F-1 (a «sharpest image» at the lightbox), F-4 (the weight without the surface's
slope: 149.80 → 149.82 mm), F-6 («fainter / brighter» rays), F-7 («both 99.7 mm»); and one found by this processing:
**the side view drew the screen's card along the reflected axis instead of across it** (`web/view.js`, every strip of
every screen; «Found by the processing» below). Status per item as `AGENTS.md` §3.11.

## Environment and checks

Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`), `--cpus 2 --memory 4g --cpuset-cpus 0-3` (the small class: the gates
only), containers `lf-ab4-p34-*`; mutants on a separate copy of the repository; the browser runs in
`mcr.microsoft.com/playwright:v1.58.2-jammy` against a private server (port 8745) holding this processing's build.

**The rebuild.** The full private build of the processed code, as W34's (`site/record.py --world s34_mirrors --jobs 1
--worker-mem-gb 3.6`, the wavelengths on two threads, 2 CPUs of a shared host): 1.58 MB in all, 2.00 h of CPU, 1.06 h of
wall, 0 refused, every check of every point ✓ (W34's: 1.57 MB, 2.43 h, 1.29 h). «Concave and convex» 740 kB and 2 922 s
of CPU for 18 points (W34's 745 kB and 4 328 s for 30). A first build of the processed code (1.58 MB, 2.05 h of CPU) was
replaced after its browser run showed the card drawn along the axis (`view.js` is in the world's key); its browser runs
had all passed.

| script (`response_checks/`) | output (`response_checks/out/`) | what |
|---|---|---|
| the review's `scripts/mutants.py`, unchanged | `mutants_review_rerun.txt` | the review's 26 mutants on the processed code, without a build (as the viz-tests shard runs) |
| `mutants_processing.py` | `mutants_processing.txt` | the successor of M09 and 13 mutants that undo or bend the processing's fixes |
| `check_weight.py` | `check_weight.txt` | F-4: both weights against the projected solid angle; the README's places by both |
| `live_budget.py` | `live_budget.txt` | F-1, F-2: the review's off-grid set-ups and Lab part 3's: the sharpest place, the positions, the estimate against 1.2 GB and 1.8 GB |
| `f1_guards.py` | `f1_guards.txt` | F-1: the two guards against a stop compared over 207 straight set-ups |
| `atlas_summary.py` | `atlas_summary.txt` | the build's numbers: sizes, CPU, every strip point's positions, what was left out, the dark strips |
| — | `f17_probe_en390.log` | F-17: the probe of the plot check before the fix |
| pytest, site, browser | `tests_*.txt`, `site_check.txt`, `browser_*.log` | the world's tests with and without the build, the shared tests, the site's build and check, `demo_screens.mjs` and `s34_screens.mjs` |

Results in brief: the review's mutants **25 killed of the 25 that apply (M09's text is gone with F-4; its successor P01
killed)**; the processing's own **11 killed of 14 (P03 and P04 a redundant pair, P13 equivalent)**; the world's tests
with the build **65 passed**, without it **54 passed, 11 skipped**; `demo_screens.mjs` and `s34_screens.mjs` all passed
in EN and RU at 1280×800 and 390×844 (and at 390×844 three times in each language; at the server's default live-point
budget too); the shared checks at the end.

## Findings

### F-1 (error) — the «sharpest image» behind the lightbox — **fixed** [error in earlier]

**Verified first.** W34's build (the review's `out/atlas_numbers.txt`) gave, straight, s_best 150.48 mm (the concave
sphere and the paraboloid with the picture at 150 mm) and 200.48 mm (the paraboloid at 200 mm), the magnification −0.98
at 150 mm: each time the last position where the light still lands, the lightbox standing 0.5 mm behind the picture's
plane on the reflected axis; the processed code classifies these set-ups (and the review's off-grid 110 mm) as stopped
(`out/live_budget.txt`).

**Change** (`engine/bench.py` `smallest_blur`): a smallest spot at the last (or the first) lit position of the scan, or
a refined smallest spot at the last lit position of the refinement, is no sharpest place: no value, the reason `why:
"stopped"` and `stop_at`, the last lit position (also for `s_bx`, `s_by`). The readouts `s_best`, `s_bx`, `s_by` and
`m_img` then say «the light is stopped at {s} mm by the picture's lightbox, before it gathers: no sharpest place in
front of it» (`worlds.py` `frame`); the `best_focus` check is not emitted (no value). The screens' positions of such a
set-up are those of a bench without a real image in front of the lightbox (`bench.positions`).

**Verification.** `test_no_sharpest_place_where_the_lightbox_stops_the_light` with the review's three set-ups (concave
150, paraboloid 150, paraboloid 200 mm, straight): no value, «stopped», the stop within 0.5 mm of d + 0.5;
`test_the_sharpest_place_in_front_of_the_lightbox` (straight, 300 mm: 149.86 mm is a value);
`test_the_readouts_say_why_they_are_empty` (the readouts' reason). Off-grid, straight, d = 110 mm (the image at 1100
mm): stopped at 110.5 mm. Since F-3 the Explore screen holds no straight point at 150 or 200 mm; Lab part 3's straight
points (1–5 m) gather far in front of the lightbox and keep their values (3 m: 102.94 mm full, 103.32 mm with the iris).
**The two guards** (the coarse scan's minimum at its last lit position; the refined minimum at the refinement's last lit
position) are each enough for every set-up tried: `f1_guards.py` finds no difference between both and the refined one
alone over 207 straight set-ups (the concave sphere and paraboloid with the picture at 190–215 mm every 0.25 mm, and the
review's), so the processing's mutants P03 and P04, each removing one, survive as a redundant pair [neutral].
Re-recorded.

### F-2 (should-fix) — the strips' memory estimate — **fixed**

**Change** (`worlds.py`): `StripSimulation.estimate_bytes` lays the set-up out as its run does (`_layout`: the near-pole
image, the scan for the sharpest place and `bench.positions`, 1–3 s; kept for the run that follows in the same process,
with the screens' seed 1) and returns `bench.memory_estimate(n)` for its own n positions, with the owner's words («the
images of the screen at n positions») and what to change. A set-up spread over more than `bench.MAX_POSITIONS` = 60
positions (the atlases' largest point has 57) is refused by the constructor before anything is traced («the image
spreads over n screen positions (a–b mm from the mirror), more than the bench computes at once (60)»). Both are the
world's coded refusal (`lfviz.errors.Refusal`): the live endpoint answers 400 with the text and the hint at once, not a
503 after minutes.

**The budget** (README §5, and the RULES bullet in this processing's notes for the integrator): a live point of the
mirror bench asks for 0.75 GB and 7.3 MB per position (binary units, as the server counts), 0.8–1.2 GB for 5–60
positions: with the server's default live-point budget, half a worker's (a 4 GB server container: 1.2 GB, of which
`limits.HEADROOM` 0.85 may be asked, 1.02 GB), a point of more than 38 positions is refused at once with the numbers;
`LFVIZ_POINT_MEM_GB=1.5` or a server container of 6 GB (the owner's `lf-viz`: 1.8 GB) takes every set-up the bench
builds. Since F-3 no slider of S34 reaches such a point: «Concave and convex» has no slider; «Plane mirror»'s off-grid
points need 0.82 GB, Lab part 3's 0.91–0.96 GB.

**Verification.** `test_a_live_point_is_sized_by_its_own_positions` (d 175 mm turned: 41 positions, the estimate equals
`memory_estimate(n)`; `limits.check_estimate` — the live point's code path — refuses it at 1.2 GB naming the positions
and lets it through at 1.8 GB; d 130 mm turned: 89 positions refused by the constructor before any trace).
`live_budget.py`: d 110 mm turned 553 positions, 4.69 GB, refused at 1.2 and 1.8 GB by the estimate (and over the cap);
d 130 mm 89 positions (over the cap); d 175 mm 41 positions, 1.04 GB; the paraboloid at 150 mm 57 positions, 1.15 GB
(refused at 1.2 GB, fits at 1.8 GB); straight 110, 150 and 300 mm 8–25 positions, 0.80–0.92 GB. In the browser: at the
server's default budget all of `demo_screens.mjs` passed in EN at both sizes, «Plane mirror»'s off-grid point (d 150 mm,
0.82 GB) computed live (the review's run there failed 4 checks: the off-grid points of «Plane mirror» and «Concave and
convex» refused because the constant estimate, 1.26 GB, exceeded 1.02 GB); this processing's probe on W34's code at 2.2
GB saw the curved off-grid point (d 175 mm) end in a generic 503 on the busy host (`out/f17_probe_en390.log`), the
failure mode the review describes.

### F-3 (should-fix) — the black straight points — **fixed: option (a)**

**Decision** (the integrator's, under the owner's delegation; the choice between (a) and (b) is this processing's).
**(a), one straight point per mirror, the readouts replaced by the reason.** Why (a) and not (b), a smaller card:
* honest: straight, the 60 mm card is wider than the 50.8 mm mirror and the 40 mm picture, so every ray from the picture
  to the mirror crosses the card's plane inside the card (a convex combination of two points within ±25.4 mm), at every
  position and every distance of the picture: the fifteen straight points were one lesson repeated, and one point per
  mirror shows it whole;
* cheaper: 12 points fewer (1 406 s of CPU less than the 30-point screen; the twelve were black strips of a few kB, so
  the size barely moves: 740 kB against 745 kB); (b) would have re-traced all fifteen with light on them;
* (b) duplicates Lab part 3, whose straight bench already has the 10 mm card, and a 10 mm card cannot hold the 20 mm
  image of the picture at 300 mm: it would cut the picture and mix two screens in one strip.

**Change.** Explore «Concave and convex» (`viz.py`): the controls are the mirror and a set-up control `setup` (a
compound control: the picture 60, 150, 200, 300 or 500 mm away with the mirror turned by 10°, or 300 mm away with the
mirror straight; it sets `d_mm` and `tilt`): 18 points. A strip on which no light reaches the card at any position
(`dark`: the light on the screen 0 at every position; at 0° the card's shadow, by the convexity above) shows no readout
of light no card receives: `s_best`, `s_bx`, `s_by`, `s_t`, `s_s`, `m_img`, `s_front` and `sep2` are empty with «no
light reaches the card at any position: straight, the 60 mm card stands across all the light going to the 50.8 mm
mirror»; the near-axis image's cross is not drawn; the drawer's «smallest blur and the mirror formula» and the Airy
check are not emitted there (no image on any card); the near-axis rays' check against the formula stays (it checks the
engine's rays, not an image). **The drawn rays now end where the card stops them** (`_fan`'s `stop`, per position: the
card's back in the light going to the mirror, or its face where the reflected light lands), so the side view no longer
draws light through the card to a focus the card never sees (on every screen of the bench, turned too, near the mirror).
The README says «at every position — whatever the picture's distance».

Consequence: the picture's distance on «Concave and convex» is a choice among six set-ups (no slider, so no off-grid
live value there; «Plane mirror» and Lab part 3 keep their sliders).

**Verification.** `test_straight_the_card_stops_all_the_light` (no light at 4–250 mm for the picture's centre and two
corners; the 10 mm card lets 60–95 % through); `test_a_strip_run_straight_and_turned` (the bench's own run at 2 rays per
pixel: straight every image black, `dark`, every drawn ray stopped at every position, the readouts empty with the
reason, no sharpest-place or Airy check; turned, light lands and the rays pass the farthest card); the built atlas
(`test_built_left_out_and_sizes`): the three straight points dark, every image black (25, 26 and 10 positions), the
image readouts empty with the reason at every frame; `s34_screens.mjs`: «curved: straight, every drawn ray ends at the
card and the readouts say no light reaches it; turned, rays pass it (F-3)» passed in EN and RU at both sizes.

### F-4 (should-fix) — the single points' weight — **fixed** [error in earlier]

**Change** (`engine/bench.py`): `surface_area_vector` gives the surface's vector area per projected area, (−∂f/∂x,
−∂f/∂y, 1) with ∂f/∂x = c x / √(1 − (1 + K) c² r²) for the engine's quadric (`R.Quadric`'s c and K; a plane (0, 0, 1)),
turned into the global frame by the pose; the weight is cos θ_o |D·N| / r². The docstring says so.

**Verification.** `test_the_spots_weight_is_the_projected_solid_angle`: the weights summed over 320 000 midpoint cells
equal the projected solid angle π sin²β of the rim seen from an axial point to 2·10⁻⁵ (concave sphere, paraboloid,
convex sphere at 300 mm); `check_weight.py`: the exact weight's sum within 3.5·10⁻⁹ of π sin²β at 150, 300 and 3000 mm
for the three mirrors, W34's off by −1.07·10⁻² (concave, 150 mm), −5.4·10⁻³ (300 mm), −5.4·10⁻⁴ (3 m) and the opposite
sign for the convex mirror. The README's numbers recomputed by the world's own sampling (the screens' seed 1): the
sharpest place 149.80 → **149.82 mm**; along **146.46 mm** and across **153.38 mm** unchanged (the review's 146.469 is
its dense grid; the world's jittered 1152 rays give 146.46 by either weight); Lab part 3's 0.51 / 0.13 / 3.3 mm
unchanged (3 m: 103.45 − 102.94, 103.45 − 103.32, 104.64 − 101.34 mm); pinned by `test_readme_numbers_of_the_bench` and
the built tests.

### F-5 (should-fix) — README numbers not pinned; surviving mutants — **fixed**

**Pinned** (EN and RU, the number as each README prints it): `test_readme_numbers_of_the_bench` (149.82 / 146.46 /
153.38 and Coddington's 146.61 / 153.50 mm; −75.0 and −150 mm by the formula and the rays; the silver's image 5.0 mm
farther; 99.46 mm and 100.00 mm; gold's 40.8 / 95.9 %; 1152 and 512 rays), `test_readme_numbers_of_the_plate` (the
middle's 99.2–99.9 mm, the fainter image's 103.1 … 109.8 mm, the lab's two references), `test_the_widest_gap` (49.0°),
`test_the_flash_s_numbers` (the captions without a build), and with the build `test_built_left_out_and_sizes` (the
left-out positions and §5's table: points, kB, the largest point).

**The non-equivalent survivors killed** (the review's `scripts/mutants.py`, unchanged, rerun on a copy without a build,
as the viz-tests shard runs: `out/mutants_review_rerun.txt`): **25 killed of the 25 that apply (M09's text is gone with
F-4; its successor P01 killed)** (W34: 10 of 26). The kills: M05 by the sharpest place pinned to 0.02 mm; M07 by
`test_the_lightbox_cut_bites` (d 155 mm, straight: the bench's 154 mm position cut, 3 left out); M08 by
`test_direct_light_against_its_closed_form` (an independent value: the card at s sees the picture exactly when d cos 2θ
− (P/2) sin 2θ < s < (d + (w/2) sin 2θ)/cos 2θ, both conditions linear and so decided at the squares' corners; three
set-ups, every half millimetre); M09 (successor P01) by the weight's projected solid angle; M10 by the eyes' 65 mm and
400 mm; M11 by the back face's image at a + 2t/n; M12 by f_far 99.46 mm; M13, M22, M23 by `test_the_law_check_can_fail`
and `test_the_strip_s_checks_can_fail` (wrong numbers fed: each check ends ✗; good ones ✓); M14 by the captions' numbers
computed without a build; M18 by the straight card stopping all the light; M20 by the lab's references against the two
paths (101.48 and 106.52 mm); M21 by the iris's quarter of the light (`trace_strip` at one wavelength, 0.250 ± 3 %); M24
by the README's 1152 rays; M25 by the resolution ladder on a noiseless image.

**The processing's own mutants** (`mutants_processing.py`, `out/mutants_processing.txt`): **11 killed of 14 (P03 and P04
a redundant pair, P13 equivalent)** — P01 (M09's successor: no cos θ at the picture in the exact weight) and P02 (the
slope term dropped) by the projected solid angle; P05 (the estimate a constant again) and P06 (no cap) by the live
point's test; P07 (the dark strip not recognised) and P09 (the drawn rays' card half as large) by the strip's cheap run;
P08 (the plate's inner back-face ray) by the groups' test; P10 (the golden section turned into a search for the
narrowest gap) by the widest gap; P11 (the reason «end» for a stop) by the lightbox cut; P12 (the dark readouts kept)
and P14 (the sharpest place compared on a dark strip) by the readouts' and the strip run's tests. Survivors: P03 and P04
(each removing one of F-1's two guards) are a redundant pair — each guard alone gives the same result over the 207
set-ups of `f1_guards.py` [neutral]; P13 (the Airy check on a dark strip) is equivalent — the engine gives no Airy
radius for the straight bench at 300 mm (`imaging.airy_radius_scene`: «no ray of the axial point passes the system», the
picture's lightbox catching the light that returns past the image; at 500 mm part of it escapes and the radius is
given), so no Airy check was emitted there before the guard either [neutral].

### F-6 (should-fix) — «fainter» and «brighter» — **fixed**

The two rays are named by their origin everywhere the disc shows them (`worlds.py` measurables, `viz.py` instruments,
columns, the hint, the procedure; EN and RU): «the ray from the glass's front face» / «луч от передней грани стекла»,
the reflected ray «a back-silvered mirror: the silver's» / «у зеркала с задним серебрением — луч от серебра»; the
columns «β silver», «β front face», «silver, %», «front face, %» («β серебро», «β передняя грань», «серебро, %»,
«передняя грань, %»); the hint says which is the brighter depends on the angle. The README names them so too (the flash,
Explore, Lab part 1b). The candle bench keeps «brighter / fainter image» (its front face's image is the brighter at
every view it offers). Verified: `test_i18n.py` (static: every msgid translated; the catalogue keeps no unused entry),
the browser runs in RU.

### F-7 (should-fix) — the plate's «both 99.7 mm» — **fixed** [error in earlier]

README §1 (EN, RU): the two effects (the brighter image a behind the front face; the second candle seen nearer through
the glass by about t(1 − 1/n)), and from the plate's middle the range over the six set-ups, 99.2–99.9 mm (≈ a − 0.16 t
near the normal): no reading point gives a for every plate and view. `test_readme_numbers_of_the_plate` computes the six
places (99.22 … 99.91 mm, the review's `out/check_plate.txt` reproduced) and pins the range; the coincidence's pin left
`test_ways_of_the_plate`.

### F-8 (nit) — `kit.py`'s copy of S36's picture — **no change** (the review agrees)

The copy stays, guarded bit for bit by `test_the_picture_is_s36_s`; the suggestion (one shared chart when S37/S38 need
it) is left for those worlds.

### F-9 (nit) — the view's groups — **fixed**

`engine/disc.py` `segment_group` gives every segment's group as the run names it (for a reflected ray leaving the mirror
exactly `group_of`; inside the glass plate the back face's reflection is «main», as it leaves); the tree carries it per
segment (`grp`, int8) and `web/view.js` draws by it (its own rule removed). `test_the_disc_s_segment_groups`: every
escaping reflected segment of the four disc mirrors at 45° agrees with `group_of`, the glass plate's back-face ray is
«main» inside and leaving.

### F-10 (nit) — «400 mm from the plate's middle» — **fixed**

`engine/candle.py`, the drawer's approximation and README §2 (EN, RU): 400 mm from the middle of the plate's front face
(the origin); the test pins the eyes 65 mm apart and 400 mm from it.

### F-11 (nit) — `resource` — **fixed**

`bench._threads` reads the limit and `RLIM_INFINITY` inside the guarded block (defaults −1): no NameError off POSIX.

### F-12 (nit) — «the usual design» — **fixed**

`engine/kit.py`'s docstring and README §4 (EN, RU): the half wave is an assumption; what it does is said («it leaves the
reflectance at 550 nm as the bare metal's»), and its band stays printed; «usual» dropped (no maker's statement found).

### F-13 (nit) — Lab part 3's RMS instruments — **fixed**

Labelled «Computed by the bench: the spot's RMS width across / along», their note «not an instrument a student has: the
bench's own value … on a real bench one judges the sharpness on the card»; README Lab part 3 says the same.

### F-14 (nit) — the edge at 0° — **fixed**

README Lab part 1a (EN, RU): «0.57° less at α > 0 (… at 0° both edges lie 0.57° off the normal)».

### F-15 (nit) — the CI estimate, `--jobs` — **fixed**

The proposed RULES costs line (`final.md` of this processing) says `--jobs 1`, as README §5. `site/plan.py` MINUTES 40 →
34 (the processed build's 2.00 h of CPU: S36's ratio gives ~25 min, the CPU over the record job's four processes ~30; it
only orders the matrix, far under the 340-minute limit; no split).

### F-16 (nit) — gold's 81.9 % — **fixed**

README §1 (EN, RU): «81.9 % (± 0.2: the interpolation of Johnson and Christy's table, whose points lie 25 nm apart where
gold's reflectance climbs)», the band from the review's linear-against-PCHIP comparison (81.7–81.9 %).

### F-17 (should-fix) — «lab part 2: the plot is drawn» at 390×844 — **fixed in the world; the framework's race recorded**

**Found.** Lab work's plot is drawn anew by `renderWork` and painted in the next animation frame (`player/js/lab.js`:
`requestAnimationFrame(() => drawPlot(cv, …))`); `demo_screens.mjs` samples `.dm-plot` right after its last «Measure» on
a step without laws, while on a step with laws its laws' loop first waits for two frames and 50 ms (`settle`). Part 1b
(«double», the second step) was the world's only step without a law: the check could read the fresh canvas before its
first frame — blank, «colours: 1» — when the page was busy (the review 3 of 3 at 390×844, W34 1 of 2, this processing's
probe with the old code 0 of 1: a race, `response_checks/out/f17_probe_en390.log`, the canvas sampled twelve times at
0–770 ms, 59 colours throughout).

**Fixed in the world** (no framework file changed; the integrator's decision): part 1b has a law of its bench, as every
other step has — «the angle of the widest gap (the parabola's vertex)» of the plot of the gap against α (the quadratic
fit's vertex, s03's pattern), its reference the engine's angle at which the two rays leave farthest apart
(`lab.widest_gap`: a golden-section search on the traced distance, 49.0° for every thickness; against the closed form
2t·tan θ_t·cos α's maximum to 10⁻³°, `test_the_widest_gap`); the goal asks for it. So the step is measured like the
others, and its plot check follows the laws' wait.

**Verification:** `demo_screens.mjs` at 390×844, «lab part 2: the plot is drawn»: passed in all 8 runs of the final
build (EN 3 × 390×844 and 1 × 1280×800, RU the same; 58–86 colours sampled), and in the 3 runs at 390×844 of the first
build of the processed code (EN 2, RU 1); the step's own law checked by the same run («law 1's plot (s against a,
quadratic): the fit prints its output, no verdict»: the demo's readings give the vertex 45.3 ± 1.0°, a parabola fitted
over 0°–80° — the README says to fit near the top).

**The framework's race** stays for the integrator (STATUS V59 (ap′)): `demo_screens.mjs` should wait for a frame
(`settle`) before sampling `.dm-plot`, for any step without laws; no world's key changes with it.

## Found by the processing

* **[error in earlier] The side view drew the card along the reflected axis** (`web/view.js`, `drawBench`): the card's
  section in the plane of the tilt was offset along (rd_z, rd_y) instead of its normal (−rd_y, rd_z), so on every strip
  the orange card lay on the dotted axis, not across it (seen in this processing's first browser run: the straight
  concave sphere at 148 mm, the turned one at 89 mm). Fixed; the view's layout now names the drawn card and axis, and
  `s34_screens.mjs` checks at every point and position of both strip screens that the card is drawn across the axis
  (|cos| ≤ 0.02). Its label moves below the card near the box's top (on a phone it covered «seen from the side»).
* **[error in earlier] The side view drew rays through the card** to the focus (the run's rays were drawn without the
  card): now each drawn ray ends where the card at the position shown stops it (part of F-3).
* **[neutral] The Explore sweep's label** said «Every angle from 10° to 80°» while the sweep is 0°–80°: «from 0°».
* **[neutral] The review's left-out counts** read the points' header deltas (`scripts/atlas_numbers.py`): a point equal
  to the base header carries no `bench`, so its counts were not summed — its output sums 76 positions seen directly
  (the default «Plane mirror» point's 1 missing) where its text says the README's 77 agree; the README's 77 was right.
  `atlas_summary.py` and the built test merge each delta with its base (`headless.merge_header`).

## Shared files

Changed by this processing: `visualizations/site/plan.py` (MINUTES of s34, 40 → 34); `docs/images/s34_mirrors.jpg` and
its entry in `docs/images/posters.json` (the poster of the new flash recording); `reviews/README.md` (this review's
registry row). The texts for `STATUS.md` V59, `lfphys/PLAN.md`, `visualizations/RULES.md` §10 and the design's note are
with the integrator (W34's, updated by this processing); no engine file, code, msgid of the engine or data changed.

## Checks on the processed build

| check | result |
|---|---|
| `s34_mirrors/tests` with `LFVIZ_S34_ATLAS` (the final build) | 65 passed (`out/tests_world_with_build.txt`) |
| `s34_mirrors/tests` without a build | 54 passed, 11 skipped, 2:50 of one container's CPU (`out/tests_world_without_build.txt`) |
| `tests/test_site_registry.py` | 145 passed |
| `tests/test_i18n.py` (static, plus s34's dynamic run with `SMALL`) | 88 passed (`out/tests_shared.txt`) |
| `tests/test_checkpoint.py`, `tests/test_restore.py` `-k s34` | 3 passed |
| `site/readme.py --check` | OK |
| `site/build.py --recordings <build>` + `site/check.py --base /lfphys/ --allow-missing` | 0 failures, 165 warnings (the other worlds' files absent; s34's «new» date null; the two «Concave and convex» points over the 150 kB target, 213.5 and 235.0 kB) (`out/site_check.txt`) |
| `demo_screens.mjs s34_mirrors`, LFVIZ_POINT_MEM_GB=2.2, 1280×800 + 390×844 | EN all passed (679 checks), RU all passed (719) |
| the same at 390×844, twice more each | EN all passed (322) ×2, RU all passed (342) ×2 |
| the same, the server's default live-point budget (4 GB container), EN, both sizes | all passed (679): «Plane mirror»'s off-grid point (d 150 mm, 0.82 GB) computed live; the review's run there failed 4 checks |
| `s34_mirrors/tests/s34_screens.mjs`, EN and RU, both sizes | all passed (42 each; with the new checks: the card across the axis at every point and position, the straight points dark) |
| `site/posters.mjs --only s34_mirrors` (the private server) | `docs/images/s34_mirrors.jpg` 52 837 B, the flash's key 6539ce9c16c57d90 (`out/poster.txt`) |
| the engine suite | not run: no engine file changed |
