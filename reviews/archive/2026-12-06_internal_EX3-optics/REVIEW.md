# Internal review: EX3, the optics part (engine E-L1 … E-L4, framework F-L, world S36)

**Status: awaiting processing.**

- Scope: only what is new in commit `7eaa6d6` against `9f60408`, the optics part of EX3 (`git diff 9f60408 7eaa6d6 --
  <paths>`): `lfphys/lfphys/core/optics/rays.py`, `imaging.py`, `pupil_psf.py`, the additions to `core/optics/materials.py`
  and the SCHOTT glass data in `core/data.py`, `theories/approx/ray_optics.py`, `theories/models/eye.py`,
  `theories/models/surface_scatter.py` and their tests; the framework step F-L (axis screens, the «2D | 3D» switch,
  `rgb6` images: `site/atlas.py` axis parts, `server/lfviz/headless.py`, the player's `explore.js`, `demo.js`,
  `env3d.js`, the toy `s97_axis_toy`); the world `visualizations/s36_lenses` (viz, eye world, engine bench, view,
  locales, tests). Code outside this diff was not reviewed. Design for context:
  `lfphys/sources/explore_EX3_lenses_2026-11-29_design.md`, including §10 «Notes after the implementation».
- Reviewer: an agent that wrote none of this code (internal review, 2026-12-06).
- Environment: Docker image `lfphys-viz` (`--memory 6g --cpus 4`, `LFPHYS_NO_GPU=1`, the repository mounted at `/lf`),
  the JS tests in `mcr.microsoft.com/playwright:v1.58.2-jammy`. Every script is run from the repository root by
  `sh reviews/2026-12-06_internal_EX3-optics/run.sh <script>`; its output is beside it as `<script>.out.txt`.
- External data: SCHOTT's catalogue values as the refractiveindex.info database (CC0) gives them, files
  `database/data/specs/schott/optical/<glass>.yml` of `polyanskiy/refractiveindex.info-database` (master, downloaded
  2026-12-06), kept in `data_rii/` with `SHA256SUMS`. No other external source is quoted as new evidence; the Navarro
  eye's published numbers below are the ones the module itself quotes in `eye.SOURCES` (not re-read here).

## Summary

The physics of the new engine modules holds up under independent checks: the thirteen SCHOTT glasses' Sellmeier
constants are identical to the catalogue copy and reproduce its printed n_d and ν_d; Snell's law in 3-D, the Fresnel
energy balance, TIR at the critical angle, the thick lens's cardinal points, Seidel's S_I and S_V, the sampling discs,
the free-space view factor, the Navarro eye's published first-order numbers, the corrected Herzberger coefficients and
Watson & Yellott's simplified formula all agree with closed forms or second methods to round-off or to the stated
order. The findings are at the edges: rays leaving the last lens backwards are «carried» forward to the screens
(F1), the eye's retinal kernel puts back the light that falls outside its window (F2), the 5 mm photometer readout has
a resolution-dependent area bias (F3), and two live set-ups that the controls allow fail without a refusal (F4, F5).
The rest are nits (texts of two checks under the green filter, a constant readout, illusory test tolerances, stale
docstrings). No finding touches the atlases' default points except F2 (Lab work part 4) and F3 (the readout
`light_c`).

| ID | severity | one line | location |
|---|---|---|---|
| F1 | should-fix | rays going backwards (D_z ≤ 0) after the last surface are binned / carried onto screens behind it | `core/optics/imaging.py:310-342`; `s36_lenses/engine/bench.py:437` |
| F2 | should-fix | the retinal PSF kernel is clipped to the image window and renormalised: up to 3.3× too much light on the retina in Lab work part 4 | `s36_lenses/engine/eye_bench.py:174-183, 251` |
| F3 | should-fix | «Light on the screen's central 5 mm» counts whole pixels by their centres: +1.0 % … +7.4 % by resolution, a jump at 20 mm | `s36_lenses/engine/bench.py:665-674`; `viz.py:225, 237` |
| F4 | should-fix | live spectacle lens −10 … +10 D, but above +3.5 D the lens cannot be built: an unhinted error; the header calls every lens «plano-concave» | `eye_world.py:54, 101-113, 233`; `theories/models/eye.py:821-829`; `eye_bench.py:13, 91` |
| F5 | should-fix | live pupil 7.5–8 mm (Arizona eye) with the default «auto» accommodation fails: the scan reaches an A where the iris exceeds the lens | `theories/models/eye.py:602-633`; `eye_world.py:101-113` |
| F6 | nit | under the green filter the «airy» note says 680 nm and the «ghost» check compares 535 nm with 560 nm | `s36_lenses/viz.py:249, 364-386` |
| F7 | nit | «Height of the F on the screen» before the lens is the constant 24.0, not a value of the run | `s36_lenses/viz.py:224` |
| F8 | nit | `pytest.approx(rel=…)` without `abs` on small values: the written tolerances (1e-13, 1e-14) are not the applied ones (4.9e-9, 4.8e-10); one reference is itself 1.5e-14 off | `lfphys/tests/test_surface_scatter.py:19, 33`; `test_rays.py:226, 230` |
| F9 | nit | stale texts: the bench's docstring lists four glasses; the eye world's `engine_modules` names only N-BK7 | `s36_lenses/engine/bench.py:13-15`; `eye_world.py:188-192` |

## Findings

### F1 — should-fix — backward rays are carried forward onto the screens

**Where.** `lfphys/lfphys/core/optics/imaging.py:310-336` (`_bin_rays`: `tz = 1.0 / D[:, 2]`, the pixel coordinate
`u = A + B z` for every live ray, no test that the screen lies ahead of the ray), `:339-342` (`_carry`, the same), used
by `image_planes`, `spot`, and S36's `bench.white_spots` (`s36_lenses/engine/bench.py:437`), whose centroids and RMS
radii are the readouts «blur», «height of the F», the smallest blur and the resolution ladder.
`Rays.to_plane` (rays.py:564-577) does refuse such rays (`t >= -_T_TOL`), so the two code paths disagree.

**Evidence.** `02_rays.py` (f): a biconvex N-SF66 lens of R ±6 mm, clear diameter 11 mm (inside S36's live schema:
radii ≥ 5 mm, diameter ≤ 60 mm), a point 20 mm before it: 7 of 71 579 transmitted rays leave the back surface with
D_z ≤ 0; `_carry` puts them on a screen 30 mm behind the lens at |y| up to 12.8 m (t < 0: a backward extension), while
`Rays.to_plane` marks all 7 as not reaching it. `10_backward_rays_world.py` builds the same kind of lens through
`bench.build` (R 6/6 mm, diameter 11 mm, t 7.71 mm, N-SF66, iris open, picture 20 mm from the lens): from picture points
at 14.4, 18 and 20 mm off axis, 2.5·10⁻⁴, 4.2·10⁻³ and 7.4·10⁻³ of the light leaving the lens goes backwards. In the
images most of it lands outside the 60 mm window (none inside in the sample), so the irradiance is barely affected;
in `white_spots`, though, one such ray among the ~250 live rays of a mark weighs 1/250 at a distance of metres and
moves a centroid by centimetres or inflates an RMS radius by tens of millimetres (the run's own sample happened to
contain none: same script, first block). Rare, and only for strongly curved lenses, but wrong physics when it happens.

**Fix.** Keep only rays that reach the plane going forward: in `_bin_rays` and `_carry` mask `D_z > 0` (or
`t ≥ −tol` per plane, as `to_plane` does), and in `spot` keep `H` NaN for them; a test with a near-hemispherical lens
whose exit rays include D_z < 0 (the configuration above) asserting that the binned power equals the power of the
`to_plane`-ok rays.

### F2 — should-fix — the retinal kernel puts back the light that leaves its window

**Where.** `visualizations/s36_lenses/engine/eye_bench.py:174-183` (`_psf_kernel`: the PSF samples binned into an
n_out² kernel, then `K *= power / K.sum()  # the light outside the kernel's window (a blur wider than the image) is
spread back`), called with `n_out = 2 * (N_RETINA // 2) + 1` (`:251`), i.e. a kernel as wide as the retinal image
(±ext). The module docstring says «The PSF integrates to the power a unit area of unit radiance sends into the eye, so
the image is absolute (lux on the retina)»; the README's and the header's approximations do not mention the
renormalisation.

**Evidence.** `05_eye.py` (e) repeats `_psf_kernel`'s binning without the last line and reports the share of the
point's light inside the window: Lab work part 4 («The eye and glasses», the picture at 5 m, ext ≈ ±72–81 µm):
eye +1.5 mm, no lens, pupil 3 mm: 0.78 (the image's light raised ×1.28); eye +1.5 mm, −4 D, pupil 3: 0.875 (×1.14);
eye +1.0 mm, no lens, pupil 5: 0.49 (×2.0); eye 0, −4 D, pupil 5: 0.30 (×3.3). The direct scene at 250 mm (ext ±1.5
mm) keeps all of it. The view gives every frame of a point one exposure (`web/view.js:381-387`, «the dimming between
lenses is seen»), so along the spectacle-lens axis the badly corrected frames are shown up to 3.3 times brighter than
they are, against the docstring's «absolute».

**Fix.** Make the kernel as large as the blur needs (e.g. n_out from the PSF's extent, or the convolution done on an
image grid padded by the blur) and let the light that falls outside the shown field leave it; or, if a clip is kept,
state it in the header's approximations and in the README with its size, and check it (a check «light of a point
inside the retina's window», as `point_light` does for the power).

### F3 — should-fix — the 5 mm photometer's area depends on the resolution

**Where.** `visualizations/s36_lenses/engine/bench.py:665-674` (`central_light`: the pixels «whose centres lie in the
disc», each with its whole area), applied to the free-space planes at their own resolution (`viz.py:225`: 192², 96²,
64² by distance) and to the planes behind the lens at the 384² base (`viz.py:237`). Read as `light_c` («Light on the
screen's central 5 mm»; Lab work part «far», `viz.py:511`; every frame's readouts).

**Evidence.** `03_imaging.py` (b): a uniform irradiance gives +7.43 % at 64², +3.45 % at 96² and 192², +0.96 % at 384²
of the exact π r². So the readout jumps by about 4 % where the free screens change from 96² to 64² (20 mm from the
picture), and a screen before the lens reads 2.5–6.5 % high relative to one behind it, an effect of the binning
shown as light.

**Fix.** Weight each pixel by its exact overlap with the disc (or by a fine sub-sampling of the pixel), or compute
`light_c` for every plane on one fine grid; a test of a uniform field against π r² at every resolution used.

### F4 — should-fix — the live spectacle lens: half its range cannot be built, and its label

**Where.** `visualizations/s36_lenses/eye_world.py:54` (`spectacles_D`, −10 … +10 D),
`lfphys/lfphys/theories/models/eye.py:821-829` (`spectacle_lens`: flat front, t = 2 mm, semi 20 mm), built in
`eye_bench.scene_of` (`eye_bench.py:91`) but not in `EyeSimulation.check_params` (`eye_world.py:101-113`); the header's
approximation «the spectacle lens: plano-concave N-BK7, 2 mm thick, 12 mm before the cornea» (`eye_world.py:233`, also
`eye_bench.py:13`) for any non-zero power.

**Evidence.** `05_eye.py` (d): +2.0 D edge 1.22 mm, +3.5 D 0.64 mm, +4.0 D refused (edge 0.44 mm), +6 D and +10 D
refused (negative edges); `scene_of({"eye_scene": "far", "spectacles_D": 6})` raises a plain `ValueError` «the lens at
z = −14 mm has an edge −0.3542 mm thick, below 0.5 mm». In a live run the worker shows that text as an error (no hint;
the student placed no lens at −14 mm). A positive lens is plano-convex, not plano-concave.

**Fix.** Either size the lens for its power (t from the required edge, or a smaller semi-diameter for strong positive
lenses), or limit the control to the buildable range; build the scene in `check_params` and refuse with a hint;
name the lens by its sign (plano-concave / plano-convex).

### F5 — should-fix — a large pupil with «auto» accommodation fails the live run

**Where.** `lfphys/lfphys/theories/models/eye.py:602-633` (`accommodate` scans A = 0 … A_max and evaluates
`factory(A)` at each; an eye that `_build` refuses raises out of the scan), `eye.py:476-479` (the refusal «an iris …
reaches beyond the lens's anterior surface»: the Arizona lens's K_ant grows with A, its reach shrinks), and
`EyeSimulation.check_params` (`eye_world.py:109-113`), which builds the eye at A = 0 only. The live control
`pupil_mm` allows 1–8 mm and «auto» is the default accommodation.

**Evidence.** `11_eye_pupil_range.py`: the Arizona eye is refused from A = 9.6 D at a 7.5 mm pupil and from 9.2 D at
8 mm (the Navarro eye never, up to 8 mm); `check_params` accepts (direct scene, pupil 8, auto), then
`EB.accommodation` raises `ValueError: an iris of semi-diameter 3.59 mm reaches beyond the lens's anterior surface
(3.56 mm at A = 9.25 D)` — the whole run fails although the sharpest A for a picture at 250 mm is about 4 D. The atlases
are not affected (their pupils are 2–6 mm).

**Fix.** In `accommodate`, treat an A at which the eye cannot be built as unavailable (infinite blur, the scan's range
ends there, `at_bound` says so), or check in `check_params` that the eye builds at A_max and refuse with a hint
(«a smaller pupil»); a test with the Arizona eye at 8 mm and «auto».

### F6 — nit — two checks' texts are fixed to the white light

**Where.** `visualizations/s36_lenses/viz.py:364-370` (the «airy» note: «the Airy radius … at 680 nm») and
`:249`, `:379-386` (the ghost share at `st["flux_ghost"][4] / st["flux_out"][4]`, the reference R² at 560 nm, the note
«traced at 560 nm»).

**Evidence.** `06_world.py` (default bench through the green filter): `bench["lams"]` are 499 … 571 nm, so the Airy
radius is computed at 571 nm (4.95 µm against 5.96 µm in white light) while the note says 680 nm, and the traced ghost
share is the one at `lams[4]` = 535 nm compared with R² at 560 nm (N-BK7's n differs by 0.08 %, R² by 0.7 %: harmless
in value, wrong in text; both checks are information or pass far from their limit).

**Fix.** Use `bench["lams"][-1]` in the note's text; take the ghost reference at `bench["lams"][4]` and say that
wavelength.

### F7 — nit — a constant shown as a readout

**Where.** `visualizations/s36_lenses/viz.py:224`: on every screen before the lens `"image_h": 24.0`.

**Evidence.** The value is the picture's own height, justified in `bench.free_space`'s docstring (the free-space
spread is symmetric about each point, so the marks' centroids do not move); behind the lens the same readout is the
traced centroids' separation. The reasoning is right, but the screen's readout «Height of the «F» on the screen» is
then a known fact, not a value the run computed (AGENTS.md §3 rule 2).

**Fix.** Compute it as behind the lens (the two marks' light on the free-space plane: the centroid of each mark's
view-factor kernel, which the engine already has), or label it on those screens as «the picture's own height (light
spreads symmetrically before the lens)».

### F8 — nit — tight `rel=` tolerances that pytest does not apply

**Where.** `lfphys/tests/test_surface_scatter.py:19, 33` (`rel=1e-14`), `lfphys/tests/test_rays.py:226, 230`
(`rel=1e-13`); the same pattern on values of order one is harmless (e.g. `test_pupil_psf.py:28`).

**Evidence.** `pytest.approx` given only `rel` keeps its default `abs=1e-12` and accepts the larger tolerance.
`04_tis_test_margin.py`: for σ = 2 nm at 550 nm (x² = 2.1·10⁻³) the applied tolerance is 4.8·10⁻¹⁰ relative, not 10⁻¹⁴;
the test's reference `1 - math.exp(-x * x)` is itself 1.52·10⁻¹⁴ off the exact value (cancellation; the engine's
`-expm1` is 3·10⁻¹⁷ off), so with `abs=0` the test would fail on its reference, not on the engine.
`09_test_tolerances.py`: test_petzval_of_a_thin_lens's S_IV = 2.0·10⁻⁴ is held to 4.9·10⁻⁹, not 10⁻¹³ (the Seidel test's
1e-8 is applied as written: its sums are ~10⁻³).

**Fix.** Use `math.expm1` in the reference and pass `abs=0` where a relative tolerance is meant (or write the
tolerance actually needed).

### F9 — nit — stale texts

**Where.** `visualizations/s36_lenses/engine/bench.py:13-15` («one of the engine's real glasses
(``core.optics.materials``: SCHOTT N-BK7, N-F2, N-SF11 and Malitson's fused silica …)»): the bench now offers
fourteen glasses and the model glass (`GLASSES`, E-L4). `eye_world.py:188-192` (`engine_modules`) lists
`core.data:schott_n_bk7` only, while a live eye scene's front lens may be of any catalogue glass (`scene_of` takes
`l1_glass`).

**Fix.** Update the docstring; list the front lens's glass as `viz.py`'s `engine_modules` does.

## Checks that found no problem (each reproducible here)

| script | what | result | status |
|---|---|---|---|
| `00_engine_tests.out.txt` | the new engine tests (rays, imaging, pupil_psf, eye, glasses, ray_optics, surface_scatter, materials) | 350 passed | [neutral] |
| `01_glasses.py` | the 13 SCHOTT glasses against the catalogue copy (refractiveindex.info, CC0) | every Sellmeier constant identical; n_d and ν_d as printed (N-FK51A 1.48656/84.47 … N-SF66 1.92286/20.88); the model glass with a glass's own n_d, ν_d, ΔP_g,F within 2.1·10⁻⁵ (N-BK7) … 3.0·10⁻⁴ (N-SF66) of SCHOTT's formula over 400–700 nm, as the module states; its dn/dλ = the central difference to 10⁻⁹ relative; the formula ranges are the data sheets' (three of them narrower than the database's: N-LAK9 0.32 vs 0.30 µm, N-LASF9 0.37 vs 0.365, N-LASF31A 0.334 vs 0.25: conservative) | [useful] |
| `02_rays.py` (a)–(e) | Snell in 3-D on 20 000 random skew rays through ten conics; T + R = 1 per polarisation; TIR at θ_c ± 10⁻⁹ rad; thick-lens f, BFL, H, H′ against Hecht's closed forms (five lenses); exact LSA and chief-ray distortion against Seidel S_I and S_V | tangential continuity 3·10⁻¹⁶, coplanarity 4·10⁻¹⁷, the hits on the quadric to 10⁻¹²; T + R − 1 ≤ 3·10⁻¹⁶; TIR flips exactly at θ_c; cardinal points identical to 9 decimals; |LSA| over Seidel's S_I term → 1.000007 at ρ = 0.05 (the h⁴ residue; opposite signs by the conventions), distortion/S_V → 0.9997–1.00006 | [useful] |
| `03_imaging.py` (a), (c) | sampling discs (rim's disc and the fallback bound; convex, concave, conic, off-axis, near points) by brute force; free-space irradiance at the centre of a uniform square against a 2-D quadrature of Lambert's law | no ray that hits the first surface inside its aperture misses the disc (0 of 1.9·10³ … 3.0·10⁵ hits); free space equal to the quadrature to the offset of the pixel centres (≤ 2·10⁻⁵ at 20 mm) | [useful] |
| `05_eye.py` (a)–(c) | the Navarro eye at 543 nm against the numbers the module quotes from Escudero-Sanz & Navarro (1999); the corrected Herzberger coefficients; Watson & Yellott's eq. (27) | EFL 16.4685 (16.47), f′ 22.0305 (22.03), 60.72 D (60.7), entrance pupil 3.0401 (3.04), exit pupil −3.9175 (−3.92) mm; table media focus +1.4·10⁻⁵ mm; Arizona 60.62 / 72.33 D, focus at −A within 0.8 %; a_i(λ_j) = δ_ij to 7·10⁻⁴ with the corrections, grossly not with the printed values (rows 1 and 4) — the misprint corrections are right; eq. (27) = the unified formula to 3.6·10⁻⁵ mm for ages 20–83 | [useful] |
| `06_world.py` | the S36 strip, default bench, white and green, at preview quality: checks and readouts | paraxial 1.8·10⁻⁸, Gullstrand 1·10⁻¹⁶, axial light 2·10⁻¹⁶ relative; Airy/pixel 0.013; ghost share 1.797·10⁻³ against R² 1.791·10⁻³; transmission 91.58 % = the axial weight; image inverted, m = −0.483 | [neutral] (texts: F6, F7) |
| `07_retina_blur.py` | the retinal blur readout (15 × 15 rays over the iris) against 61² and 121² grids | within 0.24 % (≤ 0.14 µm at 64 µm), within the instrument's stated 0.1 µm at the blurs of the sharp lenses | [useful] |
| `08_js_axis_tests.out.txt` | the player's F-L unit tests (`axis.test.mjs`: nearest frame, axis label, CSV, rows, view modes, rgb6 decoding bit for bit) | 6 of 6 pass | [neutral] |
| `s36_tests.out.txt` | `s36_lenses/tests/test_s36_bench.py` and `tests/test_i18n.py` (EN/RU completeness of every world's texts) | 144 passed in 23 min; `tests/test_axis_screens.py` was started with them but stopped by the reviewer's 28-min time limit (it builds the toy's atlases) and is not counted | [neutral] |

Also read without a separate script: `pupil_psf` (Debye's integral, the amplitude from the ray tube's dP/dΩ, the
FFT scaling dx = λ/(n′Md), the Airy first zero j₁,₁/2π, the encircled energy 1 − J₀² − J₁², the defocus Strehl
sinc²(πW₂₀/λ)), `rays` (the Fresnel amplitudes scaled to the power factor, the carried fields' sign convention
r_p = −r_s at normal incidence consistent with p = s × k, the Buchdahl coefficients by Cramer's rule, the normal-dispersion
test linear in ω), `ray_optics.cardinal_points`/`image` (BFL = −A/C, FFL = −D/C, P = −n′C, image at −B/D,
m = A + dC), the conic term K c³ (n′ − n) y⁴ of S_I, `eye` (focused vergence 1000 A/B, entrance pupil
s = −M₀₁/M₀₀ and iris = M₀₀ × pupil, spectacle vergence F/(1 + dF), the cone lattice's spacing and Nyquist
1/(√3 s)), `surface_scatter` ((2π(n − 1)σ/λ)² = 1.40·10⁻⁴ for the design's case), `headless.quantize_image`
(the 6-bit codes decode to v/63 through the u1 range H′ = L + (H − L)·255/63), the axis clock (`_run_axis`, strict
positions, `advance` sets t exactly) — no problem found. No ulp-fragile comparison was found in the new world checks
(the strict ones compare quantities 10⁴ times inside their tolerances) or in the axis machinery (positions are whole or
half millimetres; `advance` assigns t exactly).
