# Internal review R-AB4b-RP: engine step E-RP (posed surfaces, the non-sequential trace, metal mirrors, imaging with mirrors)

**Status: awaiting processing.**

Reviewer: an internal agent that wrote none of the reviewed code (2026-12-22). Scope (reviews of what is new only):
the difference between the repository at 5005638 and the E-RP snapshot of 2026-12-22:

- `lfphys/lfphys/core/optics/rays.py`: the module docstring and `ABOUT` texts, and the appended section «posed surfaces
  and the non-sequential trace» (`rotation`, `Pose`, `Circle`/`Annulus`/`Rect`/`Polygon`, `Quadric`/`Sphere`/
  `Cylinder`, `Coating`, `PosedSurface`, `surface`, `sphere`, `Scene`, `_quadric_roots`, `_round_roots`,
  `_hit_distance`, `_oriented_normal`, `_new_fields`, `SceneRays`, `trace_scene`, `flat_face`, `plate`, `prism`);
- `lfphys/lfphys/core/optics/imaging.py`: the docstring and `ABOUT` texts, and the appended `Screens`,
  `_bounding_sphere`, `_entrance_sphere`, `_scene_launch`, `airy_radius_scene`, `image_screens`;
- `lfphys/tests/test_rays_posed.py`, `lfphys/tests/test_imaging_mirrors.py` (new); the code `imaging.entrance` in
  `lfphys/lfphys/codes.py` and `lfphys/tests/test_codes.py`; the RU msgid changes in `lfphys/lfphys/locales/ru.json`
  (4 removed, 8 added).

Design checked against: `lfphys/sources/explore_AB4_2026-12-19_design.md` §3.1 (first three bullets and the tests'
bullet), §3.2–3.4 (the numbers the engine is meant to give). Rules: `AGENTS.md` §1, §3; `lfphys/LAYERS.md`; this
folder's `README.md`. The files as reviewed: `reviewed_files.sha256` (paths from the repository's root). The builder's
notes were read only after the findings below had been formed.

Environment: Docker image `lfphys-viz`, CPU only (`LFPHYS_NO_GPU=1`), `--cpus 2 --memory 4g`, the snapshot mounted
read-only at `/lf`, this folder at `/rv` (`out/` written), the base 5005638 (a `git archive`) read-only for the
comparison of the centred tracer. Mutants ran on a separate copy of `lfphys/` (never the snapshot). Every script in
`scripts/` has `--help`; each run takes under 1 min, the mutants about 3 min.

Counts: **0 errors, 4 should-fix, 8 nits.**

---

## Findings

### S-1 (should-fix) `image_screens` lands the launched rays that miss the scene: a cone-limited sliver of direct light

Location: `lfphys/lfphys/core/optics/imaging.py:1000–1021` (the crossings of every segment, including the launched
segments with `gen == 0` that escape without meeting any surface), with `_scene_launch` (`imaging.py:851`), which
launches only the rays inside the cone to the entrance's bounding sphere.

Evidence: a lens as a scene (`Scene.from_system`, no mount, as its docstring says) against `image_planes` (the mount
opaque), a 9 × 9 mm picture at 300 mm, a 120 mm window at 150 mm behind the lens (`scripts/check_imaging.py` (a) →
`out/check_imaging.txt`): `image_planes` has no light outside r = 30 mm; `image_screens` has a ring at r = 34–42 mm
(mean E 2.0e-5 against 0 in each 4 mm ring, nothing beyond 42 mm) carrying 0.0386, i.e. **2.4 % of the image's flux**.
The ring is the launched rays in the margin between the lens's clear aperture and the cone tangent to its bounding
sphere, which pass beside the lens. It is neither physics with a mount (no light: 0) nor physics without one (the
picture's whole direct light on that window would be 5.63, 3.5 × the image, spread over the whole window): its
extent and power are set by the bounding-sphere construction, so the image shows a computed-looking artefact (AGENTS
§3.2). It also makes `flux_window` exceed the flux that met the scene: `flux_out` excludes `gen == 0` escapes
(`imaging.py:985`) while the landing does not. The same rays reach a fold mirror placed behind a lens and land on the
folded screens (the test of the fold compares two set-ups with the same artefact, so it cannot see it). The current
tests pass only because their windows (40 mm) stop short of the ring.

Fix: do not land or cut the segments that left the scene without meeting it (`gen == 0 & escaping`; they also must not
count in `flux_shadow`), and state in `validity` that the picture's direct light on a screen is not included (or add
it, for the screens that see the picture, by the exact view factor as `image_planes` does before the lens). A test: a
lens scene with a window wider than the lens's image, against `image_planes`, no light outside the image.

### S-2 (should-fix) The power floor is never applied to a mirror's reflected child

Location: `lfphys/lfphys/core/optics/rays.py:1670–1681` (a mirror's child is appended without the floor test that
`rays.py:1704–1709` applies to the Fresnel children); docstrings `rays.py:86–88` and `rays.py:1550–1552` («a child whose
power is below floor times its launched ray's power is not followed»).

Evidence: two facing gold mirrors at 500 nm and one ray between them (`scripts/check_geometry.py` (c) →
`out/check_geometry.txt`): with `floor` 1e-6 and with 1e-3 alike the ray is followed to `max_events` = 64 segments; the
last carries **1.2e-21** of the launched power, `ledger["floor"]` = 0 and the remainder is booked as `truncated`
(5.4e-22). A metal mirror's chain (two mirrors at an angle, a kaleidoscope, a mirror pair in S34) is thus traced to
`max_events` whatever the floor, and its light is booked under the wrong heading.

Fix: apply the same `low = p < floor * p_launch[origin]` test to the mirror's child (with `split`), or state in both
docstrings that the floor applies to the Fresnel children only. A test: a pair of facing coated mirrors, the chain cut
at the floor and booked as `floor`.

### S-3 (should-fix) Five stated behaviours of the new code have no test that fails when they are wrong

Location: `lfphys/tests/test_rays_posed.py`, `lfphys/tests/test_imaging_mirrors.py`.

Evidence: 32 mutants of the new code (`scripts/mutants.py` → `out/mutants.txt`), each one text replacement in a copy;
the two new test files kill 24. Of the 8 survivors, M07a and M07b are each covered by the other (the distance margin
and the exclusion of the departing root are redundant; both removed, M07c, is killed) and M30 (polygon edge tolerance
1e-3 mm) is a nit (N-7). The other five survive although each changes a stated result:

| mutant | what it changes | where | an independent check here |
|---|---|---|---|
| M01 | the ideal mirror's r_p = −1 instead of +1 (the docstring's «r_s = −1, r_p = +1, a perfect conductor's») | `rays.py:1672` | `check_fields.py` (a): the traced field equals −E + 2 (N·E) N to **2.2e-15** on 400 skew rays at a tilted, decentred sphere and paraboloid |
| M05 | the total reflection's phase (the growing branch of cos t) | `rays.py:1686` | (c): 972 total reflections in an N-SF11 prism against my own boundary-value solve: **4.0e-15** |
| M23 | `E_ghost` taken from two or more Fresnel reflections | `imaging.py:997` | the ghost test checks `flux_ghost` (computed apart, `imaging.py:988`) and only `E_ghost < E`, `E_ghost >= 0` |
| M25 | a cylinder's normal with its axial component kept (a polished edge, `plate(edge="refract")`) | `rays.py:1465–1466` | none in the tests: no test refracts at a cylinder |
| M29 | a mirror's back reflecting instead of absorbing (`END_BACK`) | `rays.py:1647–1650` | none: no test sends light to a mirror's back |

The code is right in each case where I could check it (M01, M05 above; M25 and M29 by reading), but the polarisation
after an ideal mirror or a total reflection matters to S38 (polarisers behind mirrors, the Brewster plate) and to any
polarisation readout after a prism; a regression would pass the suite.

Fix: add tests for (1) the ideal mirror's field against −E + 2 (N·E) N on skew rays (posed and `Scene.from_system`);
(2) a total reflection's fields against the boundary conditions with the evanescent wave (or the Fresnel rhomb's 45°
phase difference per reflection at n = 1.51, 54.6° incidence); (3) `E_ghost` of the back-silvered plate's pixels
against the front ray's share; (4) a ray refracted at a polished plate edge against Snell's law in the plane normal to
the axis; (5) a ray reaching a mirror's back: absorbed, booked in `stopped`, `END_BACK`.

### S-4 (should-fix) The Russian passport says the posed surfaces are traced «непоследовательно» (inconsistently)

Location: `lfphys/lfphys/locales/ru.json:454` (the `rays` statement: «Поверхности в любом положении (…) прослеживаются
непоследовательно: каждый луч — до ближайшей встреченной поверхности…») and `ru.json:1210` (the `imaging` validity:
«…или сцена в любом положении с зеркалами…»).

Evidence: the adverb «непоследовательно» reads in Russian as «inconsistently / illogically»; the English is «traced
non-sequentially» (in any order). «Сцена в любом положении» says «a scene in any position», where the English «a
posed scene» means a scene of surfaces each in its own pose. These texts are user-facing: the builder's notes say S36's
«Physics of this world» panel shows them (AGENTS §3.13: each text in its own language, consistent across languages).

Fix (suggested): «…прослеживаются в любом порядке встреч (непоследовательная трассировка): каждый луч — до
ближайшей встреченной поверхности…»; «…или сцена из поверхностей в любом положении с зеркалами…» (likewise in the
`imaging` statement: «Через зеркала и наклонённые поверхности (сцена из поверхностей в любом положении)…»).

---

### N-1 (nit) «Bit for bit on a centred system» holds only for systems without a stop

Location: `rays.py:90–91` («on a centred system the forward path (`split=False`) gives the centred trace's points,
directions and paths bit for bit»), `test_rays_posed.py:41` (the three systems tested have no stop).

Evidence: `scripts/check_bitwise.py --posed` (→ `out/check_bitwise.txt`): a conic doublet with an iris between the
lenses, 4000 skew rays, all 1602 surviving rays matched: P, D, optical and group paths **not** identical (largest
differences 1.8e-15 mm, 1.1e-16, 2.8e-14 mm). The centred trace steps to the iris's plane and on (two additions), the
posed one goes past the opening in one step. Round-off only; the claim should say «without stops» (or the tests add an
iris and compare to round-off).

### N-2 (nit) `flux_shadow` counts only the light launched toward the entrance; a total shadow is refused

Location: `imaging.py:913` («`flux_shadow` … the light each screen stops from its back»), `imaging.py:1045–1047`.

Evidence (`check_imaging.py` (c)): a 200 × 200 mm screen 150 mm from a point source: `flux_shadow` / dA = 0.02267 =
π sin²U of the cone to the mirror's bounding sphere, against π F = 1.1237 for the light the screen's back really
receives. The number is the right one for «the shadow on the light going to the mirror», but the docstring does not
say so. The same screen with a single plane makes `image_screens` raise `imaging.window` («no light reaches the
screen's window»), although a screen whose shadow covers the beam is a valid set-up with a dark image. Fix: word the
docstring as «the light launched toward the entrance that the screen stops from its back»; raise `imaging.window` only
when no light reaches any plane from either side (`flux_window` and `flux_shadow` both zero).

### N-3 (nit) The default `up` of a pose (and of `Screens`) jumps by 90° at |a_y| = 0.9

Location: `rays.py:1005`; `imaging.py:792` («default the global y, or x for an axis along y»).

Evidence: an axis turned in the y–z plane by 64.0° from −z gives local y = (0, 0.438, 0.899); by 64.2°, local y =
(1, 0, 0) (`out/notes_misc.txt`). A strip of screens along a reflected axis that sweeps through 64° (S34's «Law of
reflection» to 80°) would see its image frame turn by 90° between two points. Fix: say «for an axis within 26° of y»
or make the fallback continuous (e.g. the global y unless the axis is within 1e-6 of it), and require `up` in
`Screens` where the image's orientation is shown.

### N-4 (nit) `Coating.r` gives r_p = NaN at exactly grazing incidence

Location: `rays.py:1245` (`eta0 = n0 * n0 / q0` with q0 = 0 at sin²i = 1).

Evidence: `Coating(al_rakic).r(1.0, [1.0], 550)` → r_s = −1, r_p = nan+nanj (`scripts/check_misc.py` →
`out/notes_misc.txt`). A NaN field would
make `ledger["mirror"]` NaN for the whole trace. Measure-zero for random rays; a world's ray at exactly 90° to a curved
mirror's normal would trigger it. Fix: take the grazing limit where q0 = 0 (r_p → −1 in this sign convention, as
r_s; at sin²i = 0.999999 the code gives r_p = −0.9979 + 0.0131i).

### N-5 (nit) A total reflection makes a ray's light «ghost»

Location: `imaging.py:997` (`ghost = r.n_fresnel > 0`), with `n_fresnel` counting total reflections too
(`rays.py` `SceneRays` docstring).

Evidence (reading): a right-angle prism used as a mirror (total reflection at its hypotenuse), or N-SF66's h and g lines
totally reflected inside a prism, put the main image's light in `E_ghost`. Documented («Fresnel or total
reflections»), but the name says «ghost». Fix: count `REFLECT` births only for `E_ghost`, or rename to «the light
reflected at refracting surfaces».

### N-6 (nit) `SceneRays.power0` is described as a share of the launched ray's power

Location: `rays.py:1491–1493`.

Evidence: with `fields` given (as `image_screens` does, fields scaled by √p0) `power0` is the absolute power in the
fields' unit, not a share. Fix: «the ray's power (the launched fields' unit; a share of its launched ray's with the
default unit fields)».

### N-7 (nit) Test-code details

- `test_rays_posed.py:151`: `math.hypot(r.P0[o, 0], r.P0[o, 1] - (r.P0[o, 2] - 0.0) * 0.0)` is `hypot(x, y)` with dead
  arithmetic.
- `test_rays_posed.py:201`: `np.round(ref, 4) == [0, 0, 0, 0, 0]` runs after the loop, on the paraboloid's zeros: the
  docstring's «the design's 0.0313, 0.504, 0.816 mm» are never asserted (they are right: |R|/(2 cos u) − |R|/2 gives
  0.03126, 0.5038, 0.8164 mm).
- `test_rays_posed.py:335` is the next line's assertion in another form.
- `test_imaging_mirrors.py:148`: runs of spaces inside the docstring («sagittal     focus»); `:195–196` one blank line
  before a top-level `def` (PEP 8 wants two).
- M30 (the polygon's edge tolerance 1e-3 mm instead of 1e-12 relative) survives: no test sends rays at a prism's
  edges. My leak test (`check_geometry.py` (b): 20 000 rays from inside a closed prism and a plate with a polished edge,
  200 events) finds no gap with the code as it is (`escaped_in_medium` = 0).

### N-8 (nit) The shared documents are not in the snapshot

Location: `lfphys/README.md:85–86` (the catalogue still says «a centred sequential system … ideal mirrors»),
`lfphys/LAYERS.md:143–144`, `STATUS.md`, `lfphys/PLAN.md`, the design's note after §3.1.

Evidence: none of them mentions E-RP. The builder's notes (`final.md` §5) hold the texts for the integrator; AGENTS
§3.12 wants them in the same commit as the code. A reminder only; when they land, the catalogue's «tested bit for bit
against the centred tracer» should carry N-1's «without stops», and S-1 / S-2 their outcome.

---

## What I confirmed (independently of the builder's tests)

- **The centred tracer and `image_planes` unchanged** [useful]: `check_bitwise.py --dump` on the base 5005638 and on the
  snapshot (three centred systems × 11 outputs incl. the exact fields, and an S36-like `image_planes` with ghosts and
  arrival on three wavelengths): **41 of 41 arrays bit-identical**. The diff touches only the docstrings, `ABOUT` and
  appended code. S36's tests `test_s36_bench.py`, `test_s36_screens.py`, `test_s36_eye.py` on the snapshot: **73 passed, 1 skipped**
  (`out/s36_tests.txt`; the lab tests, 30 min, not rerun: the builder ran all four files, and the engine's outputs
  they use are bit-identical). S36's behaviour is unchanged; its «Physics of this world» panel shows the extended
  `rays`/`imaging` passport texts (S-4 applies there).
- **Trivial poses** [useful]: the builder's bit-for-bit test rerun (passes); with an iris, equal to 1.8e-15 mm (N-1).
- **Intersections** [useful]: `check_geometry.py` (a): random poses of a hyperboloid (K = −2.5), paraboloid, prolate
  (−0.5), sphere, oblate (0.8), each convex and concave with a circular aperture, a whole sphere and a cylinder, rays
  from outside and from points on the surface in random directions (the departing case): the engine's nearest distance
  equals my brute-force scan of F with bisection on the vertex sheet within **9.6e-13 mm**, with no hit/miss
  disagreement.
- **Closed solids** [useful]: no light escapes inside the glass from a closed prism or a plate with a polished edge
  (20 000 rays from inside, 200 events); the ledger closes to 3e-15 relative; the light trapped by total reflection
  (7.6–9.7 %) is booked `truncated`.
- **Polarisation on posed surfaces** [useful] (`check_fields.py`, my own conventions): the ideal mirror against
  −E + 2 (N·E) N: 2.2e-15; bare aluminium, silver, gold (450/550/650 nm, a tilted flat and a decentred concave mirror,
  random elliptical fields on skew rays) against a 4 × 4 solve of the tangential E and H with the metal's complex wave
  vector: **≤ 6.1e-15**; silver seen through N-BK7: 3.5e-15; total reflection in N-SF11: 4.0e-15; Al + 95 nm SiO₂ and
  Ag + MgF₂ + SiO₂ films, |r_s|², |r_p|² against my Abelès matrices in the opposite time convention (n − iκ):
  **8.9e-16**. The s/p basis rotation, both carried fields, the metal's phases and the p sign are right.
- **Closed forms** [useful] (`check_closed_forms.py`, my own code): Coddington's foci by my explicit-sphere two-ray
  trace 99.619470 / 100.381984, 98.480775 / 101.542661, 93.969262 / 106.417777 mm = f cos a, f / cos a = the design's
  digits; the 300 mm object at 10°: s'_t 146.6075, s'_s 153.4980 mm, difference 6.8905 mm (the image test's 6.89);
  the back-silvered plate 5.2837 / 87.6213 / 4.1948 %, gap 2.976541 mm by my Fresnel = the engine's; the five prisms'
  minimum deviations 33.6441 / 38.6467 / 48.1971 / 66.3427 / 88.0701° (design to its digits), the engine within
  7.4e-16 rad, the spreads 1.2182 / 1.5367 / 3.8730 / 10.2490 / 11.6392° (design); the plate's shift at 45°
  2.010234722401 mm in both; N-BK7's Brewster angle 56.634° with R_s 15.60 %, R_p 4e-31, 93.79 % polarised at 50°, the
  3 mm plate's gap at 10° 0.680 mm (design §3.2, §3.4).
- **Imaging** [useful]: the image's sense on a reflected screen (a point at (+4, +2) mm → centroid (u, v) = (2.008,
  −1.006), expected (+2, −1) with the screen's x = −global x); the étendue, the shadow's view factor and the fold are
  covered by the builder's tests (they pass and the mutants of the launch weight, the bounding sphere, the cut, the
  front/back and the frame's sense are killed).
- **The suite**: the two new files plus `test_rays`, `test_imaging`, `test_codes`, `test_i18n_engine`,
  `test_interfaces`: 373 passed (`out/suite.txt`).
- **Texts**: SPDX lines in the new files; no private paths or personal data in the diff; the code's texts in English;
  the 8 new RU msgids present (S-4 on two of them).

## Scripts and outputs

| script | what | output |
|---|---|---|
| `scripts/check_fields.py` | (a) ideal mirror, (b) metals by a boundary-value solve, (c) total reflection, (d) films by Abelès | `out/check_fields.txt`, `.json` |
| `scripts/check_geometry.py` | (a) intersections against a brute-force scan, (b) closed solids, (c) the floor at mirrors | `out/check_geometry.txt`, `.json` |
| `scripts/check_closed_forms.py` | Coddington, the back-silvered plate, prisms, a plate's shift, Brewster | `out/check_closed_forms.txt`, `.json` |
| `scripts/check_imaging.py` | (a) the missed rays' ring, (b) the image's sense, (c) the shadow's flux and the total shadow | `out/check_imaging.txt`, `.json` |
| `scripts/check_bitwise.py` | base vs snapshot centred tracer and `image_planes`; trivial poses with an iris | `out/check_bitwise.txt`, `.json` |
| `scripts/mutants.py` | 32 mutants on a copy | `out/mutants.txt`, `.json` |
| `scripts/check_misc.py` | the pose's default `up` where the axis's y component reaches 0.9; `Coating.r` at grazing | `out/notes_misc.txt`, `.json` |

Runs (from the repository root, the image `lfphys-viz`): `docker run --rm --cpus 2 --memory 4g -v "$PWD":/lf:ro -v
"$PWD/reviews/<this folder>":/rv -w /rv -e LFPHYS_NO_GPU=1 -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys
-e PYTHONDONTWRITEBYTECODE=1 -e HOME=/tmp --user "$(id -u):$(id -g)" lfphys-viz python scripts/<script>.py --out
out/<name>.json`; `check_bitwise.py --dump` once with the base on `/lf`, once with the snapshot, then `--compare`;
`mutants.py` with a writable copy of `lfphys/` and `PYTHONPATH` pointing at it (`--copy`).
