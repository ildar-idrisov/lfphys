# Response to the internal review EX3-optics (2026-12-06)

Processed on 2026-12-06 by an agent that wrote neither the code under review (commit 7eaa6d6) nor the review. Every
finding was reproduced before it was fixed (`response_checks/rc01_reproduce.py`, `rc02_retina_light.py`; their outputs
`*.before.txt` on the code under review, `*.after.txt` on the fixed code). The «before» runs use the files of 7eaa6d6
(`git archive 7eaa6d6 lfphys/lfphys visualizations/s36_lenses`, mounted read-only ahead of the repository on the
path); every new test was also run against them and fails there, unless said otherwise. Environment: Docker
`lfphys-viz`, `--memory 8g --cpus 4`, `LFPHYS_NO_GPU=1`, containers `lf-ex3-po-<n>`
(`response_checks/run.sh`).

Two defects of the same family were found while processing F2 and are fixed with it (F2-a, F2-b below): without
them the absolute retinal image would have been wrong in another way once the renormalisation was gone.

| ID | summary | decision | files | how verified |
|---|---|---|---|---|
| F1 | rays leaving the last surface backwards were binned / carried onto screens behind it | **fixed** [error in earlier] | `lfphys/lfphys/core/optics/imaging.py` (`_bin_rays`, `_carry`, `spot`, `image_planes`: `flux_out` forward only, `info["flux_backward"]`) | `lfphys/tests/test_imaging.py::test_rays_going_backwards_reach_no_screen_behind_the_lens` (spot against `Rays.to_plane` on the same rays, `_carry`'s NaN, the direct trace's window = `flux_out`); fails on 7eaa6d6 |
| F2 | the retinal PSF kernel clipped to the image's window and renormalised: up to ×3.3 too bright | **fixed** [error in earlier] | `visualizations/s36_lenses/engine/eye_bench.py` (`_psf_kernel`, `retinal_image`) | `visualizations/s36_lenses/tests/test_s36_eye.py::test_a_points_light_that_blurs_out_of_the_window_leaves_it` (two of the review's set-ups against an independent exact-ray spot's share in the window, 4 %; measured 0.12 % and 3.5 %), `::test_the_retinal_image_of_a_sharp_eye_keeps_all_of_a_points_light` (1e-9); `rc02` |
| F2-a (found) | the wave PSF through a front lens was built on a mostly empty pupil (a halo of 86–88 % of the light) | **fixed** [error in earlier] | `lfphys/lfphys/core/optics/pupil_psf.py` (`_zoom`, `pupil_field`) | `lfphys/tests/test_pupil_psf.py::test_a_first_surface_much_wider_than_the_beam` (every pupil node aimed; the Airy encircled energy 0.8378 behind a wide plate and a 2 mm stop); fails on 7eaa6d6; `rc02` |
| F2-b (found) | the rays' PSF of a defocused point was a histogram of 60–1114 rays | **fixed** [error in earlier] | `eye_bench.py` (`_spot_rays`, `SPOT_GRID`, `SPOT_LIVE`, `SPOT_MAX`) | `test_s36_eye.py::test_the_rays_psf_through_a_front_lens_has_enough_rays` (≥ 8000 rays; rms radius against `eye.retinal_spots` on 61² rays, 3 %; measured 0.7 %) |
| F3 | «Light on the screen's central 5 mm» counted whole pixels by their centres: +1.0 … +7.4 % by resolution | **fixed** [error in earlier] | `visualizations/s36_lenses/engine/bench.py` (`_rect_disc_area`, `disc_weights`, `central_light`) | `visualizations/s36_lenses/tests/test_s36_bench.py::test_central_light_of_a_uniform_field_is_pi_r_squared` (11 resolutions, 1e-12, `abs=0`), `::test_disc_weights_against_a_fine_subsampling`; `rc01` |
| F4 | the live spectacle lens −10 … +10 D: above +3.5 D unbuildable, an unhinted error; «plano-concave» for every power | **fixed** [error in earlier] | `lfphys/lfphys/theories/models/eye.py` (`spectacle_lens`: `edge`), `eye_world.py` (`check_params`, the help text, the drawer's line by sign), `eye_bench.py` (docstring), `locales/ru.json` | `lfphys/tests/test_eye.py::test_spectacle_lens_back_vertex_power` (−10 … +10 D: BVP by the matrices to 1e-12, the edge 1 mm to 1e-12, t at +10 D against the sphere's sag, the name by sign); `test_s36_eye.py::test_every_spectacle_lens_of_the_control_builds`, `::test_an_unbuildable_spectacle_lens_is_refused_with_a_hint`; both fail on 7eaa6d6 |
| F5 | a 7.5–8 mm pupil with «auto» drove the scan to an accommodation the Arizona eye refuses | **fixed** [error in earlier] | `eye.py` (`accommodation_limit`; `accommodate` and `paraxial_accommodation` within it, `A_limit` returned), `eye_bench.py` (`accommodation`), `eye_world.py` (`check_params`, the drawer's line), `locales/ru.json` | `test_eye.py::test_the_accommodation_stays_where_the_model_eye_can_be_built` (the limit against the closed form of `_build`'s condition by bisection, to 2e-6 D); `test_s36_eye.py::test_a_wide_pupil_keeps_the_accommodation_within_the_model`; both fail on 7eaa6d6 |
| F6 | the «airy» note said 680 nm and the ghost compared 535 nm with R² at 560 nm under the green filter | **fixed** | `visualizations/s36_lenses/viz.py`, `locales/ru.json` | the notes take `bench["lams"][-1]` and `bench["lams"][4]` (560 nm in white light, as before; 571 and 535 nm in green) |
| F7 | the free screens' «Height of the «F» on the screen» was the constant 24.0 | **fixed (labelled)** | `viz.py` (the drawer's line; the value from `F_MARKS`), `engine/bench.py` (docstring), READMEs | read in the header's approximations; the value unchanged |
| F8 | `pytest.approx(rel=…)` without `abs` on small values | **fixed** | `lfphys/tests/test_surface_scatter.py` (the reference by `expm1`, `abs=0`), `test_rays.py` (`abs=0`), `test_pupil_psf.py` (`J1_ZERO`, `abs=0`) | the margins measured: TIS 0 ulp, Petzval and Lagrange 1 ulp and 0, `J1_ZERO` 1 ulp, against 1e-14, 1e-13, 1e-13, 1e-15 |
| F9 | stale texts: the bench's four glasses; the eye world's `engine_modules` named only N-BK7 | **fixed** | `engine/bench.py` (docstring), `eye_world.py` (`engine_modules`: the front lens's glass, the spectacle lens's N-BK7 only when it is there) | read |

## Details

### F1 — backward rays [error in earlier] [useful]

Reproduced (`rc01`): through the review's ball-like N-SF66 lens (R ±6 mm, semi 5.5 mm, t 7.71 mm) from a point 15 mm
off the axis 20 mm before it, 19 of 71 653 live rays leave the back surface with D_z < 0; `Rays.to_plane` refuses all
of them while `_carry` put them at |y| up to 65.7 m on a screen 30 mm behind, and `spot`'s centroid and rms counted them.

Fix: `_bin_rays` drops rays with D_z ≤ 0 (the planes it is given lie ahead of the surface the rays left, so this is
`to_plane`'s t ≥ −tol); `_carry` gives NaN where t < −1e-9 mm, as `to_plane`; `spot` keeps only the rays going on
forwards (its `P`, `D`, `power`, `flux`, `H`, centroid, rms); `image_planes` counts such rays neither in `flux_out` nor
in `flux_ghost` and keeps their power apart in `info["flux_backward"]` (they leave the bench beside the lens: the mounts
are opaque). The module docstring says so. After the fix `spot`'s flux, centroid and rms equal those of the same rays
carried by `to_plane` to 1e-12 / 1e-9.

What changes: only set-ups with such rays (strongly curved lenses, points far off the axis; none in the built atlases,
whose 1152 rays per pixel met none in the review's sample).

### F2 — the retinal image's light [error in earlier] [useful]

Reproduced (`rc02 … before`): with one pixel lit at the picture's centre, the old image held L dA × the point's power
in its window (0.97–1.00) although only 0.32–0.74 of an independent exact-ray spot's light lands there (the review's
0.30–0.78).

Fix: `_psf_kernel` bins all of the PSF's samples into a kernel as wide as the PSF reaches, capped at the distance
beyond which no point of the picture can reach the window (`h_max` = window + the picture's farthest retinal point);
the samples' whole power is scaled once to the cone's quadrature (the shape from the samples, the power from the
quadrature, as before). `retinal_image` splats the picture's points into the window plus a margin as wide as the
kernel, convolves, and keeps the window: the light that blurs out of the window leaves it, and the light of the
points outside the window that blurs into it is now counted (the old splat dropped those points). After the fix
(`rc02 … after`): the window's light over L dA P = 0.741, 0.494, 0.311 against the rays' shares 0.739, 0.494, 0.322
(the 3.5 % of the last is the window edge's one-pixel blur); 1.0000 where the blur fits.

### F2-a — the wave PSF through a front lens [error in earlier] [useful], found while processing F2

With the renormalisation gone, the case «eye +1.5 mm, −4 D, pupil 3 mm» (wave PSF) lost 12.6 % of its light to the
window's edge although every exact ray landed inside. The cause is in `core.optics.pupil_psf.pupil_field`: the
entrance grid (2n + 1 nodes) lay over the first surface's sampling disc — the spectacle lens's 40 mm, or the
magnifier's 50 mm — of which only the eye's few millimetres pass, so about ten entrance rays fell across the pupil;
the aimed grid's nodes far from every entrance ray got no initial guess and stayed empty (443 and 467 of about 3 000
nodes). The PSF of that comb of a pupil is a halo of replicas: 12.2 % (spectacles) and 14.1 % (the magnifier at
80 mm, Explore «The eye») of the light within 20 µm of the point, against 96.6–97.7 % without a front lens. The check
`point_light` could not see it: it compares the entrance grid's power, not the aimed nodes'.

Fix: where the light that passes spans less than half of the disc, the entrance grid is redrawn over it (a disc over
the live nodes plus two old spacings, as many nodes across; at most four times). After: 3 093 and 3 017 nodes, 96.1 %
and 97.7 % within 20 µm. Test: a plane wave through a wide N-BK7 plate (semi 20 mm), a 2 mm stop and the perfect
paraboloid: every node inside the pupil aimed, the wavefront flat, the encircled energy at the Airy pattern's first
zero 0.8378 within 3e-3 (fails on 7eaa6d6: empty nodes). The engine's other optics tests pass unchanged.

What changes: every retinal image with a front lens (Explore «The eye»'s magnifier, air image and screen scenes; Lab
work part 4's spectacle lenses) becomes much sharper; without a front lens the grid is also redrawn when the pupil
spans less than half of the cornea's disc, which changes the images at the round-off of the sampling (within 20 µm
0.9765 → 0.9763 at the direct scene).

### F2-b — the rays' PSF [error in earlier] [useful], found while processing F2

Where the wave PSF cannot sample the defocus, the retinal kernel was the exact rays' spot of one 48 × 96 grid over the
first surface: 288–1114 rays reached the retina without a front lens and 60 through a −4 D spectacle lens (5 mm pupil),
so the kernel was a speckled histogram. Now `_spot_rays` adds grids of 128 × 256 rays with new seeds until 8000 reach
the retina (at most 2·10⁶ launched): 8 128 … 15 856 in `rc02`. Its rms radius agrees with `eye.retinal_spots` (61²
rays aimed over the iris) within 0.7 %.

### F3 — the photometer's 5 mm [error in earlier] [useful]

Reproduced (`rc01`): +7.43 % (64²), +3.45 % (96², 192²), −1.52 % (128²), +0.96 % (384²) of π r² for a uniform field.
Fix: `disc_weights(n, r)` gives every pixel's exact area inside the disc (the rectangle–disc overlap in closed form,
∫√(r² − u²) du piecewise between the circle's crossings of the pixel's edges); `central_light` weights E by it. After:
π r² to 4.4·10⁻¹⁶ at every resolution; each crossed pixel's area against a 600² sub-sampling within 4 of its sub-cells.

Numbers that change: every `light_c` readout (Explore «Lens and screen», Lab work part 2a's readouts). For a uniform
light −0.95 % behind the lens (384²), −3.3 % on the free screens up to 20 mm (192², 96²), −6.9 % beyond (64²); the jump
of about 4 % at 20 mm from the picture is gone. No document quoted a `light_c` value.

### F4 — the spectacle lens [error in earlier] [useful]

Reproduced (`rc01`): `scene_of` refused +4, +6, +10 D with the plain ValueError while `check_params` accepted them.
Fix: `eye.spectacle_lens(power, z_back, *, t=2.0, edge=1.0, …)` keeps t for a minus lens (thickest at its edge) and
for a plus lens whose edge stays ≥ 1 mm, else thickens it to t = edge − sag₂(semi), the edge exactly 1 mm (a rule of
this model, not a lens maker's; stated in the module, the help text, the drawer and the README). The back-vertex power
is exact at any thickness for a flat front (R₂ = (1 − n)/BVP), checked by the paraxial matrices to 1e-12 D at −10 …
+10 D. +3.5 D: 2.36 mm, +4: 2.56, +6: 3.35, +10: 5.03 mm (`rc01`). The lens's name ends in its kind; the drawer says
«plano-concave N-BK7, 2 mm» for minus powers (Lab work part 4: −4 … 0 D, unchanged) and «plano-convex N-BK7, {t} mm
thick at the centre (its edge 1 mm)» for a plus power. `EyeSimulation.check_params` builds the scene and refuses what
cannot be built with the engine's reason and the hint «choose a spectacle lens within −10 … +10 D» (e.g. +40 D:
|R₂| below the semi-diameter). No new refusal code was needed (the refusal is the world's `Refusal` with the engine's
coded text).

What changes: none of the atlases (their spectacle lenses are −4 … 0 D); the live mode builds +3.5 … +10 D.

### F5 — the wide pupil and «auto» [error in earlier] [useful]

Reproduced (`rc01`): with the Arizona eye at 8 mm (7.5 mm) and «auto», the scan raised the model's refusal at
9.25 D (9.75 D); `check_params` accepted.

Fix: `eye.accommodation_limit(factory, A_max)` — the top of the range from 0 in which the model builds the eye with
the pupil (a scan by 0.25 D for the first refused A, `eye.pupil_size` only, then bisection to 1e-6 D; A_max where
none is refused; the model's own refusal where even A = 0 fails). `accommodate` and `paraxial_accommodation` search
within it and return `A_limit`; `at_bound` refers to it. 9.198 D at 8 mm, 9.588 D at 7.5 mm, 10 D up to 7 mm and for
the Navarro eye; the test checks it against an independent root of `_build`'s condition (the iris's semi-diameter by the
paraxial ray from infinity through the cornea and the shrinking aqueous = 0.995 × the reach |R₃|/√(1 + K₃)). «auto»
at 250 mm with 8 mm: 4.116 D. The world: `check_params` builds the eye at a fixed accommodation, and at 10 D for the
frames 0 … 10 D, and refuses with «with a pupil of 8 mm the model eye can accommodate only up to 9.20 D …» and the hint
«a smaller pupil, or a weaker accommodation»; with «auto» and A_limit < 10 D the drawer says the range and that a real
eye's pupil narrows as it accommodates (the models do not include it).

What changes: no atlas (pupils 2–6 mm); live runs at 7.5–8 mm now run.

### F6, F7, F8, F9

- **F6.** The «airy» note names the wavelength the radius is computed at (the light's longest: 680 nm white, 571 nm
  green); the ghost's reference R² is taken at the ghost's own wavelength (`lams[4]`: 560 nm white, as before, 535 nm
  green) and the note says it. Texts and the green reference only; the green ghost check's reference moves by 0.7 %.
- **F7.** Behind the lens the readout is the distance between the traced centres of the two marks' light; before the
  lens the same quantity is, by the view factor's symmetry, the picture's own 24 mm, which the run does not compute.
  Computing it would only reproduce the symmetry, so the value is kept and labelled: a line in the header's
  approximations whenever the strip has screens before the lens, and a row in both READMEs' readouts tables. The value
  now comes from `F_MARKS` rather than a literal.
- **F8.** As the review proposed; the margins measured on this host (the table). The TIS reference by `-expm1` is
  exact to the last bit, so `rel=1e-14, abs=0` leaves about 45 ulps for the engine's own rounding.
- **F9.** The bench docstring now names `GLASSES` (fourteen real glasses and the model glass); the eye world lists the
  bench lens's glass for the lens scenes (none for the model glass, which is `core.optics.rays`'s) and N-BK7 only when
  a spectacle lens is there.

### Addendum (2026-12-06, after the integrator's re-record): the cost of F2-b

The re-record showed the S36 atlases' CPU grown (the strip ≈ 119 → 576 s a point, «The eye» 1 310 → 5 746 s). Profiled
point by point against 7eaa6d6 (alone on 4 CPUs): the strip is unchanged (one wavelength 3.14 / 3.15 s; Explore point
0 99.5 → 91.6 s; `lab.far` point 2 182 → 130 s) — two identical points run together took ≈ 204 s each against ≈ 95 s
alone, so the strip's growth was the host's load. The eye's growth was F2-b's launch over the whole front lens (≈ 1.4·10⁶
rays a kernel through the magnifier: 88 of a point's 146 s) and F2-a's fuller pupil (5–13 s a point, needed). Fixed in
`eye_bench._spot_rays`: the launch is redrawn over the light that passes (a disc round the rays of a first grid that reach
the retina, two cells of margin), each ray weighted by its étendue over that disc. Test
`test_s36_eye.py::test_the_rays_psf_launched_over_the_passing_light` (a −4 D spectacle lens and no front lens): the
power equals the cone's quadrature (0.99941, 0.99995; 2e-3), the rms radius and the ±80 µm share equal those of 200 000
rays over the whole disc (+2.6e-4, −2.0e-4; −0.0021, +0.0003). Points: «The eye» magnifier 146.5 → 57.4 s (7eaa6d6:
48.4), direct 54.2 → 39.7 s (43.3), `lab.glasses` 44.3 → 22.9 s and 44.4 → 22.0 s (19.6, 18.5); readouts and checks
identical; the retinal images within their sampling noise. S36-only (no `lfphys/` change).

## Documents updated

- `lfphys/sources/explore_EX3_lenses_2026-11-29_design.md` §10: «After the review EX3-optics (2026-12-06)», a table of
  old → new with status tags; «Reviews» updated.
- `visualizations/s36_lenses/README.md`, `README.ru.md`: the readouts «Light on the screen's central 5 mm» and «Height of
  the «F» on the screen»; §4: the absolute retinal image and the two PSF corrections [error in earlier], the spectacle
  lens's rule, the wide pupil's range.
- `lfphys/README.md` (catalogue rows of `core.optics.imaging`, `core.optics.pupil_psf`, `theories.models.eye`).
- `STATUS.md` V55: item (at) (closed; nothing deferred).
- `visualizations/s36_lenses/locales/ru.json`: ten new entries, three obsolete removed (load, merge, sorted write).

## For the integrator

- The engine changed (`core.optics.imaging`, `core.optics.pupil_psf`, `theories.models.eye`): every world's key
  changes, so every recording and atlas needs re-recording. S36's numbers change on the rebuild: all retinal images
  (F2, F2-a, F2-b), `light_c` (F3), the green ghost check's reference (F6); the strip's images and every other
  readout are unchanged unless a set-up meets a backward ray (F1). The eye's point check `point_light` compares the
  entrance grid's power, which F2-a samples more finely: it stays within its 2 %.
- No refusal code was added (`lfphys/lfphys/codes.py` untouched).

## Tests run

All in Docker as above, on the final code of this processing:

- The engine's optics: `test_eye`, `test_imaging`, `test_surface_scatter`, `test_rays`, `test_glasses`,
  `test_pupil_psf`, `test_materials`, `test_ray_optics`, `test_optics`, `test_interfaces`, `test_colour`, `test_codes`:
  **497 passed, 1 failed** — `test_codes::test_every_code_is_raised_somewhere_and_every_raised_code_is_known` on
  `fdtd.exact_flux`, a code of `core/em/fdtd.py`, which the agent processing the lines review is changing at the same
  time (not touched here).
- `lfphys/tests/test_i18n_engine.py`, `s36_lenses/tests/test_s36_eye.py`, `test_s36_bench.py`: **217 passed, 1
  failed** — the engine catalogue lacks three new msgids of `core/em/fdtd.py` (the same concurrent work).
- `visualizations/tests/test_i18n.py`, `s36_lenses/tests/test_s36_lab.py`, `test_s36_screens.py`: **125 passed, 3
  failed, 1 skipped** (3 h 14 min; the S36 lab ways and the eye's and strip's screen points computed afresh by the
  atlases' runner on the new code, every check ok). The three failures are msgids of `core/em/fdtd.py`,
  `u45_power_electronics` and `u46_electrons_in_wire` without Russian entries (other agents' work in progress); S36's
  texts, `test_every_text_a_world_sends_is_translated[s36_lenses]` and every S36 test pass.
- Against the code under review (7eaa6d6's `lfphys` and `s36_lenses`, the new tests copied beside them): every new
  test fails there — F1, F2 (both set-ups), F2-a, F2-b, F3 (11 resolutions and the overlap test), F4 (engine; the
  world's six powers and the refusal), F5 (engine and world) — except
  `test_the_retinal_image_of_a_sharp_eye_keeps_all_of_a_points_light`, a guard that the fix keeps what was right.
