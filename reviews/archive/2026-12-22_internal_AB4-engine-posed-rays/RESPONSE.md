# Response to review R-AB4b-RP: the engine step E-RP (posed surfaces, the non-sequential trace, metal mirrors, imaging with mirrors)

**Processed 2026-12-22** by step PRP, a subagent that wrote neither the review nor the reviewed code (`../../README.md`,
rule 1 for responding). Worked in the E-RP snapshot (5005638 + E-RP + this processing); the integrator merges it. The
review's text, scripts and outputs are kept as delivered; its scripts needed no path change after the move (they take
the repository at `/lf` and write where `--out` says).

**Decisions: all 12 findings accepted; 11 fixed (S-1 … S-4, N-1 … N-7), N-8 handed to the integrator with the texts
(the shared documents are not in the snapshot, `../../README.md` rule 2).** Nothing rejected or deferred. Three
corrections change the step's results and are tagged [error in earlier]: S-1 (the light launched beside the entrance
landed on the screens), S-2 (a mirror's chain was traced to `max_events` and booked `truncated`), N-5 (a total
reflection's light was counted as a ghost). The centred tracer and `image_planes` stay bit for bit as at 5005638
(41 of 41 arrays). One review suggestion was taken in a different form, with the reason (S-1: not only the launched
rays that escape, but every ray whose first meeting is not the entrance surface). Status per item as `AGENTS.md`
§3.11.

## Environment and checks

Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`), `--cpus 2 --memory 4g --cpuset-cpus 0-3`, containers
`lf-ab4-prp-*`, the snapshot read-only at `/lf`, this folder at `/rv`; mutants on a separate copy of `lfphys/`. The
response's checks are in `response_checks/` (each script with SPDX lines and `--help`; outputs in
`response_checks/out/`):

| script | output | what |
|---|---|---|
| the review's `scripts/mutants.py` | `out/mutants_review_after.txt`, `.json` | the review's 32 mutants on the processed code |
| `mutants_after.py` | `out/mutants_after.txt`, `.json` | the successor of the review's M23 (its line changed) and 11 mutants that undo or bend the processing's fixes |
| the review's `scripts/check_*.py` | `out/check_*_after.txt`, `.json` | the review's own checks on the processed code (to compare with `out/`) |
| the review's `scripts/check_bitwise.py` | `out/check_bitwise_compare_after.*`, `out/check_bitwise_posed_after.*` | the base 5005638's dump (the review's) against the processed snapshot's; the iris system |
| `what_moved.py` | `out/what_moved.txt`, `.json` | 63 arrays of the step's set-ups before and after the processing (the snapshot's code before it kept in the processing's notes) |
| `margins.py` | `out/margins.txt`, `.json` | the measured values behind the new tests' tolerances |
| pytest | `out/tests_related.txt`, `out/tests_s36_fast.txt`, `out/tests_suite.txt` | the related engine tests, S36's fast world tests, the whole `lfphys/tests` |

Results in brief: the review's mutants **29 of 32 killed** (was 24), M23 not applicable (its line changed: its
successor M23' killed), M07a and M07b survive as the review judged them (each covered by the other; M07c, both
together, killed); the processing's own mutants **12 of 12 killed**; the related engine tests **827 passed**; S36's
fast world tests and the whole suite: see the end.

## Findings

### S-1 (should-fix) `image_screens` landed the launched rays that missed the scene — **fixed** [error in earlier]

Decision by physics. The launch samples, for each picture point, the cone to the entrance's bounding sphere; the
light the picture sends elsewhere is never launched. Light that does not meet the entrance surface first is therefore
sampled only in a margin of that cone, whose extent the bounding sphere sets: keeping it shows a computed-looking ring
(the review's 2.4 %). Adding the picture's direct light properly «by the view factor» would be exact only where nothing
stands between the picture and the screen; in a scene the lens, the mirror or a fold stand in the way (the screen's
pixels see the picture partly occluded), so an honest direct term needs the occlusion of every pixel pair — a separate
model, not a patch. And where it matters it is not wanted: a mirror's screens face the mirror, so the direct light
reaches only their backs (nothing on the image); behind a lens a real bench has a mount that stops it, the convention
of `image_planes`. So: **only the light whose first surface (in the trace without the screens) is the entrance is
followed**; the rest is taken as stopped by an opaque mount around the entrance; with an `entrance` sphere (a caller's
opening) the launched light that meets no surface is left out likewise. It neither lands nor casts a shadow nor counts
in `flux_out`; its power is `info["flux_missed"]`. The review's own suggestion (drop `gen == 0 & escaping`) was
widened: a ray that passes beside the lens and meets a fold mirror behind it is the same artefact (the review's
remark), and only the «first meeting is the entrance» rule removes it. Stated in the module docstring, in
`image_screens`' docstring and in `ABOUT["validity"]` («only the light that first meets the entrance surface
followed (the picture's direct light on the screens not included)»; RU likewise); `airy_radius_scene` uses the same
rule (`imaging._followed`).

Change: `lfphys/lfphys/core/optics/imaging.py` (`_followed`; the crossings, `flux_out`, `flux_ghost`, `flux_missed`;
`airy_radius_scene`; docstrings; `ABOUT`), `lfphys/lfphys/locales/ru.json`.

Verified:
- the review's `check_imaging.py` (a) (`out/check_imaging_after.txt`): outside r = 30 mm at 150 mm `image_screens`
  **0** (was 0.0386, 2.4 % of the image), as `image_planes`; every 4 mm ring 0;
- `what_moved.py`: the lens on a 120 mm window, `flux_window` 1.65462 → **1.61603 = `flux_out`** (it exceeded the
  light that met the scene by 2.4 %); on the 40 mm window, the mirror set-ups, the off-axis strip and the
  back-silvered plate every array **identical**; the fold behind the lens: its image identical, its `flux_out` 1.64989
  → 1.61674 (the fold-reflected stray light was counted as light out), now equal to the light in its window;
- new test `test_no_light_beside_a_lens_on_a_wide_window` (`test_imaging_mirrors.py`): the review's set-up, no light
  outside r = 30 mm in either method, `flux_missed` > 1 % of the light out, the window's flux = `flux_out` to 1e-12 and
  `image_planes`' within 3e-3; the same lens with an 160 × 240 mm fold mirror at 45° behind it: no ring on the folded
  screen, the same flux to 1e-12. Mutants P01 (the fix undone), P02 (only the escaping launched rays dropped: the fold's
  ring returns), P03 (the missed light in `flux_out`), P11 (the Airy cone from the missed light) **killed** — P11 by
  a new assertion in the off-axis test: the Airy radius of the tilted mirror within 3 % of 0.61 λ / (6 mm / 150 mm)
  (measured −0.6 %; with the missed rays, which go on along +z at 160° to the image cone, it would be half).

### S-2 (should-fix) The power floor was never applied to a mirror's reflected child — **fixed** [error in earlier]

With `split`, a mirror's child below `floor` times its launched ray's power is now dropped and booked as `floor`,
exactly as Fresnel's children (`rays.py`, the mirror branch of `trace_scene`); `split=False` (the forward path) keeps
no floor, as its docstring says. Docstrings: the module's («a child — Fresnel's transmitted or reflected ray or a
mirror's reflected one — …; the chain between two metal mirrors») and `trace_scene`'s («a child (a Fresnel or a
mirror's)»).

Verified: the review's `check_geometry.py` (c) (`out/check_geometry_after.txt`): two facing gold mirrors at 500 nm,
floor 1e-3: **10 segments** (was 64), `floor` 4.755e-4, `truncated` 0 (was 5.4e-22); floor 1e-6: 19 segments, `floor`
4.86e-7, `truncated` 0; the ledger closes to 2.2e-16. New test `test_the_floor_ends_a_chain_between_metal_mirrors`:
the number of segments equals the first k with R^k < floor (R = |r|² of the gold coating at normal incidence), `floor`
= R^k to 1e-10, `truncated` 0, for floors 1e-3 and 1e-6; `split=False` runs to `max_events`. What moved
(`what_moved.py`): the gold pair 64 → 10 / 22 segments; the gold back-silvered plate at floor 1e-7: 6452 → 6176
segments, its ledger by ≤ 1.5e-8 of 400 launched (the floor's light: 2.30989e-5 → 2.31143e-5; `balance` −5.7e-14 → 0);
the silver plate by 1.4e-10; at floor 1e-3 and the flask nothing moved. Mutants P04 (no floor at a mirror) and P05 (a
floor without `split`) **killed**.

### S-3 (should-fix) Five stated behaviours had no test — **fixed**

Five tests added to `lfphys/tests/test_rays_posed.py`, each from an independent route:

1. `test_an_ideal_mirror_reflects_the_field_as_a_perfect_conductor`: 400 skew rays with random elliptical fields at a
   tilted, decentred concave sphere, a tilted, decentred paraboloid and the centred mirror of `Scene.from_system`:
   E' = −E + 2 (N·E) N and d' = d − 2 (N·d) N with N from the shape (the sphere's centre, the paraboloid's gradient);
   tolerance 1e-13, measured **1.4e-15** (`out/margins.txt`). Kills **M01**.
2. `test_a_total_reflections_fields_against_the_boundary_conditions`: 60 rays at 42–85° in n = 1.51 at a tilted,
   decentred plane, random elliptical fields: the reflected fields against a 4 × 4 solve of the tangential E and
   H = k × E with the evanescent wave written in the test (k_z = i √(n₁² sin² i − n₂²), decaying in the engine's time
   convention e^{i(k·r − ωt)}, that of its n + iκ and its bulk factor); tolerance 1e-13, measured **5.1e-15**; no light
   transmitted, the power kept. Fresnel's rhomb (two total reflections at 54.6°, light at 45° to the plane of
   incidence): circular, |E·E| / |E|² = **4.2e-4** (< 1e-3; one reflection's phase is Fresnel's δ = 45.012°, the engine's
   |arg(r_p / r_s)| equal to it to round-off). Kills **M05**.
3. `test_the_back_silvered_mirrors_ghost_image` (`test_imaging_mirrors.py`) now asserts the pixels: Σ E_ghost / Σ E
   equals the single ray's ghost share within 1 % (and the window catches the light out to 1e-4). `flux_ghost` and
   `E_ghost` now use one mask (`ghost`), so they cannot drift apart. The review's M23 no longer applies (its line
   changed with N-5); its successor M23' (`n_partial > 1`) **killed**.
4. `test_a_polished_plate_edge_refracts_by_snells_law_about_its_axis`: a tilted plate with a polished edge, 300 rays
   from inside the glass with axial components: n₁ (d − (d·N) N) = n₂ (d' − (d'·N) N) with N radial, normal to the
   axis, from the hit point; within 1e-14. Kills **M25**.
5. `test_a_mirrors_back_absorbs`: a one-sided ideal and a coated mirror: from the back one segment, `END_BACK`,
   `stopped` (and `stopped_by_surface`) = 1, nothing escaped; from the front a reflected child. Kills **M29**.

Also killed: **M30** (the polygon's edge tolerance 1e-3 mm, N-7) by `test_a_ray_beside_a_prisms_edge_misses_it` (a ray
1 µm above a prism's apex edge passes, 1 µm below it enters; a polygon's edge tolerance 1.4e-11 mm on a 10 mm square).
The review's mutants on the processed code: **29 of 32 killed** (`out/mutants_review_after.txt`); M07a and M07b
survive as the review found (redundant with each other: M07c, both, killed); M23 not applicable (successor killed).

### S-4 (should-fix) RU: «непоследовательно», «сцена в любом положении» — **fixed**

`ru.json` (and the merge script, see below), with the review's wording, checked in the language:
- `rays` statement: «…прослеживаются в любом порядке встреч (непоследовательная трассировка): каждый луч — до
  ближайшей встреченной поверхности…» (the established term in parentheses, the meaning in plain words first);
- `rays` validity: «…поверхности сцены, каждая в своём положении, — в любом порядке до выбранного порога мощности…»
  (was «поверхности сцены в любом положении», the same ambiguity);
- `imaging` statement: «…(сцена из поверхностей в любом положении) экраны стоят с любой стороны…»;
- `imaging` validity (its English msgid changed with S-1): «…или сцена из поверхностей в любом положении с зеркалами и
  экранами с любой стороны, прослеженная в любом порядке встреч до порога мощности, причём каждый экран непрозрачен на
  заданной площади, а прослеживается только свет, который сначала встречает входную поверхность (прямой свет картинки
  на экранах не учтён)».

No «непоследовательно» left in `ru.json`. Verified: `test_i18n_engine.py`, `test_codes.py`, `test_layers.py` among the
827 related tests passed. S36's «Physics of this world» panel shows these texts; S36's fast tests: see the end.

### N-1 (nit) «Bit for bit» holds only without stops — **fixed**

The module docstring now says «on a centred system without stops … bit for bit; with an iris, which the centred trace
steps to and the posed one passes in a single step, they agree to round-off (1.8e-15 mm; tests)». New test
`test_with_an_iris_the_posed_trace_agrees_to_round_off` (the review's conic doublet with an iris, 4000 skew rays: every
ray the centred trace passes leaves the scene; P within 1e-13 mm, D 1e-15, the paths 1e-12 mm; the iris stops light).
The review's `check_bitwise.py --posed` after the processing: 1602 of 1602 rays, P 1.8e-15 mm, D 1.1e-16, opl 2.8e-14 mm
(unchanged). The catalogue's text for the integrator carries «without stops» (below).

### N-2 (nit) `flux_shadow`'s meaning; a total shadow refused — **fixed**

`image_screens`' docstring: `flux_shadow` is «the followed light — launched toward the entrance and meeting it — that
each screen stops from its back». `imaging.window` is raised only when no followed light reaches any screen from
either side; a screen whose shadow covers the beam gives a dark image. Verified: the review's `check_imaging.py` (c):
refused = None (was the refusal); `flux_shadow` / dA = 0.02256 (π sin² U of the cone to the mirror's rim, 0.02260, within
the sampling; it was the bounding sphere's 0.02267 before S-1). New test `test_a_total_shadow_is_a_dark_image`: E = 0,
`flux_shadow` = the unshadowed image's flux to 1e-12 and π sin² U within 1.5e-3; the refusal test keeps its window that
no light reaches. Mutant P06 (the refusal back) **killed**.

### N-3 (nit) The default `up` jumped by 90° at |a_y| = 0.9 — **fixed**

The default local y is the global y's part normal to the axis for every axis but those within 1e-6 of ±y (0.08°),
which take the global x (a default must break somewhere on the sphere; it now breaks only next to y).
`Pose`' and `Screens`' docstrings say so, and `Screens` advises giving `up` where the image's orientation is shown.
Verified: the review's `check_misc.py` (a): at 64.0° and 64.2°, local y (0, 0.438, 0.899) and (0, 0.435, 0.900)
(was a jump to (1, 0, 0)); new test `test_the_default_up_turns_continuously_with_the_axis` (0–89.9° in 0.1° steps, each
step < 0.01). The step's results with a default `up` did not move (`what_moved.py`: every image identical; the step's
tests give `up` where the frame matters). Mutant P07 **killed**.

### N-4 (nit) `Coating.r` gave r_p = NaN at exactly grazing incidence — **fixed**

r_p takes its limit −1 where q₀ = 0 (`np.where`, so every other angle stays bit for bit). Verified: the review's
`check_misc.py` (b): r_p(sin² i = 1) = −1 (was NaN), at 0.999999 unchanged (−0.99787 + 0.01309i). New test
`test_a_coating_at_grazing_incidence` (bare aluminium and MgF₂ on silver: −1 at 1, within 1e-4 of it at 1 − 1e-12, no
NaN). Mutant P08 **killed**.

### N-5 (nit) A total reflection made a ray's light «ghost» — **fixed** [error in earlier]

`SceneRays.n_partial` (new) counts the partial Fresnel reflections only; `E_ghost` and `flux_ghost` take the light of
the rays with `n_partial > 0`. A prism used as a mirror forms the main image, not a ghost. Verified: new test
`test_a_prism_used_as_a_mirror_forms_no_ghost` (a right-angle N-BK7 prism, total reflection at its hypotenuse): `E_ghost`
< 1 % of the image — measured 0.16 % (`what_moved.py`: Σ E_ghost 3.649e-4 = all of the image before, 5.8e-7 after);
the TIR test asserts `n_partial` = 0 with `n_fresnel` = 1 on the totally reflected children. The back-silvered plate's
ghost image did not move (identical). Mutants P09 and P10 **killed**.

### N-6 (nit) `SceneRays.power0` described as a share — **fixed**

The docstring: «the ray's power … in the unit of the launched `fields` — with the default unit fields, a share of its
launched ray's».

### N-7 (nit) Test-code details — **fixed**

The dead arithmetic in the plate's shift removed; the sphere's design digits 0.0313 / 0.504 / 0.816 mm now asserted on
the traced rays (at 5, 20, 25.4 mm); the duplicate bow assertion removed; the docstring's runs of spaces and the
missing blank line fixed; M30 killed (S-3 above).

### N-8 (nit) The shared documents are not in the snapshot — **handed to the integrator**

The texts for `STATUS.md` (V59), `lfphys/LAYERS.md`, `lfphys/README.md`, `lfphys/PLAN.md` and the design's note after
§3.1 are in the processing's notes for the integrator, updated by this response: «bit for bit against the centred
tracer» with «without stops (with an iris to round-off)», S-1's «only the light that first meets the entrance
followed; the picture's direct light not included», S-2's floor on mirror chains, N-5's ghost definition.

## What did not move

- The centred tracer and `image_planes`: the review's `check_bitwise.py --compare` of its base 5005638 dump against the
  processed snapshot: **41 of 41 arrays bit-identical** (`out/check_bitwise_compare_after.txt`).
- The review's checks of intersections, fields, closed forms (`out/check_geometry_after.txt` (a), (b),
  `check_fields_after.txt`, `check_closed_forms_after.txt`): identical to the review's outputs line by line.
- The step's images without stray light (the mirror's point and uniform picture, the lens on a 40 mm window, the
  off-axis strip, the back-silvered plate, the Airy radii): every array identical (`out/what_moved.txt`).

## Files changed by the processing (paths from the repository root)

`lfphys/lfphys/core/optics/rays.py`, `lfphys/lfphys/core/optics/imaging.py`, `lfphys/lfphys/locales/ru.json`,
`lfphys/tests/test_rays_posed.py` (+9 tests), `lfphys/tests/test_imaging_mirrors.py` (+3 tests, 2 extended);
this folder (moved to `reviews/archive/`, `RESPONSE.md`, `response_checks/`); `reviews/README.md` (the registry row).
No code or FROZEN entry added; one RU msgid changed (the `imaging` validity).

## Suite results

- The related engine tests (`test_rays`, `test_imaging`, `test_ray_optics`, `test_interfaces`, `test_materials`,
  `test_rays_posed`, `test_imaging_mirrors`, `test_licences`, `test_boundary`, `test_i18n_engine`, `test_codes`,
  `test_layers`): **827 passed** (`out/tests_related.txt`; the builder's 815 and the 12 added).
- S36's fast world tests (`test_s36_bench.py`, `test_s36_screens.py`, `test_s36_eye.py`; the 30-minute lab tests not
  rerun: the engine's outputs they use are bit-identical, the review's reasoning): **73 passed, 1 skipped**
  (`out/tests_s36_fast.txt`), as the review's.
- The whole `lfphys/tests`, once, at the end: **4043 passed, 23 skipped, 4 warnings in 43:14** (`out/tests_suite.txt`;
  the builder's run 4031 passed + the 12 added; the 4 warnings are the pre-existing ones of `test_circuit_devices.py`,
  a SciPy `LinAlgWarning` and `test_kerr_newman.py`, the same as the builder's run).
- Mutants on the final code: the review's 29 of 32 killed, the processing's 12 of 12.
