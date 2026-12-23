# Response to review AB4-S37 (AB4-b): the school world `s37_dispersion`

**Processed 2026-12-23** by step P37, a subagent that wrote neither the review nor the reviewed world (`../../README.md`,
rule 1 for responding). Worked in W37's snapshot (the repository at adb7f43 plus the world); the integrator merges it.
The review's text and scripts are kept as delivered; its scripts needed no path change after the move (they take the
copy, the runner and the build as arguments). The integrator's decisions on the findings (given to P37 with the task)
are followed; where the processing found that one could not be done as decided, it says so (S9).

**Decisions: 3 errors, 10 should-fix, 13 nits — 22 fixed, S9 fixed in part (the decided fallback: the lit range kept,
its reason stated, the framework's part an open item), N6 fixed in part (stated; the check's tolerance stays: the
engine has no tabulated CIE functions), N9 and N11 deferred with reasons (`../../../STATUS.md` V59, the texts in the
integrator's notes).** Five statements of the reviewed world are withdrawn and tagged [error in earlier] in the READMEs:
N-SF66's blue line «never leaves the prism» (E1), «the parabola puts its vertex at the minimum» (E2), the two prisms'
«white light with coloured edges» on a bench that displaced the colours by 4.8 mm (E3), the slit's distance «≈ 1004–1008
mm» (S2), and the white light's place near a total-reflection edge (S10); the Watch's lag (S1), the «light» column
(S5) and the narrow-slit cells of Lab part 2 (S3, S4) are recomputed. Status per item as `AGENTS.md` §3.11.

## Environment and checks

Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`, `OMP_NUM_THREADS=1`); small runs with `--cpus` ≤ 2, `--memory` ≤ 4 GB
after the host's gates (MemAvailable ≥ 20 GB, load < 10, io < 20), the builds with 4 CPUs and 8 GB under the heavy
lock; `--cpuset-cpus` within 4–7, containers `lf-ab4-p37-*`; a private server on 127.0.0.1:8739 for the browser tests
(Playwright `mcr.microsoft.com/playwright:v1.58.2-jammy`) and the poster. The response's checks are in
`response_checks/` (each script with SPDX lines and `--help`; outputs in `response_checks/out/`):

| script | output | what |
|---|---|---|
| `s37_numbers.py` | `out/numbers.json` | the numbers the world's code gives without a build: the slit's distance, the magnification, the minimum's incidence, the goniometer's 0.05° in n, the violet's own minimum, N-SF66's h and g lines over the turn, the line-spread table against the 1-D MTF, the sodium doublet at 2 : 1 and 1 : 1, the luminous shares |
| `read_build.py` | `out/build3.json` (and `out/build2.json`, the same numbers) | the README's numbers read off the final private build: the slit table, the parabola, part 1's ranges, every point's checks (the refinement's included), the prism table and the ways, sizes and costs |
| `mutants_after.py` | `out/mutants_after.txt` | the review's mutants whose line the processing rewrote (C6, C14–C17) carried to the new lines (same ids; C13 and R9 apply to the code and text as they are again, so the review's script runs them), and 12 for the processing's changes (P1–P12) |
| the review's `scripts/mutants.py` | `out/mutants_review_rerun.txt` | the review's own script on the processed code |
| `demo_screens.mjs` on P37's build 1 | `out/build1_demo_screens_en_1280x800_S9.txt` | S9: the restored 25° end refused at the axis's last position (2 failures) |
| the review's `scripts/indep_colour.py` | `out/indep_colour_rerun.txt` | N6: the CIE's tabulated functions against the engine's fit (rerun with the reviewer's download) |
| pytest, Node | `out/*.txt` | the world's tests with and without the build; the shared registry, i18n (static and s37's dynamic run), checkpoint and restore tests; the READMEs' catalogue; the site's build and check; `s37_screens.mjs` and `demo_screens.mjs` in EN and RU at 1280 × 800 and 390 × 844 |

Results in brief: the final private build (P37's build 3, 2026-12-23, code hash a0106e4658fd; builds 1 and 2 are
described under S9 and «Found while processing») is 1.48 MB and took 3172 s of CPU (0.88 CPU h; the prism atlas 2553 s),
its largest point 69.7 kB; every built point's checks ✓ (`out/build3.json`: 185 checks over 71 points, 0 failed). The world's tests with
the build **51 passed**, without it 41 passed and 10 skipped; `test_site_registry.py` + `test_engine_modules.py` 382
passed and **1 failed as expected** — the mutual-links test, until s36 and u44 name `s37_dispersion` (the integrator's
at the merge; the three edits verified on a copy, below); `test_i18n.py` (static, plus s37's dynamic run, now in all
three modes) **88 passed**; `test_checkpoint.py`/`test_restore.py -k s37` **3 passed**; `site/readme.py --check` clean;
`site/build.py` + `site/check.py --allow-missing` **0 failures** (163 warnings: the other worlds' recordings absent
from this build, s37's news date); `s37_screens.mjs` EN and RU at both sizes **all passed** (73 checks each);
`demo_screens.mjs` **all passed** in EN at 1280 × 800 (299 checks) and three times at 390 × 844 (263 each), in RU at
1280 × 800 (312) and 390 × 844 (276). Mutants: the review's own script on the processed code: 24 of its 29 apply, 23 killed, C13 survives (equivalent: every glass's lit angles form one run, so the longest and the shortest run coincide; checked on the build); the 5 whose lines the processing rewrote (C6, C14–C17) carried to the new lines: 5 of 5 killed; the processing's own 12 (P1–P12): 12 of 12 killed — **40 of 41 killed**, the survivor equivalent (`out/mutants_review_rerun.txt`, `out/mutants_after.txt`; the review's run before the processing: 2 of 29). The poster made again from the new `newton` recording (key
080c8deb1eb1d843, 51 687 B, frame 580).

## Findings

### E1 (error) N-SF66's blue line is not trapped: it leaves at grazing incidence and misses the screen — **fixed** [error in earlier]

Every text now says it as the run computes it: N-SF66's violet line (n_h 2.009, n sin 30° ≥ 1) is totally reflected at
every angle of the table; its blue line (n_g 1.983) is totally reflected below 80° and from 80° leaves the prism at
grazing incidence and passes beside the screen — README §1 «Prism» and Lab work part 1, §2 way 4 (EN and RU), Lab part
1's goal in `viz.py` and its Russian text. The world's readouts already said «misses the screen» there.

Verified: `test_n_sf66_violet_and_blue_over_the_turn` traces the chief rays at all 61 table angles 25–85°: 404.7 nm
«trapped» at every one; 435.8 nm «trapped» at 25–79°, «missed» at 80–85° (`out/numbers.json` `sf66_fates`, the review's
79.3° edge); it also pins the README's sentence (EN) and its numbers (EN and RU). Mutant-free (no mutant needed: the
fates are the engine's).

### E2 (error) «The parabola through δ(i) puts its vertex at the minimum» — **fixed** (the claim replaced by the bench's outcome, with its window) [error in earlier]

The claim is now a way of the bench, computed with the bench's own fit: `tools.stats.linear_fit(…, "quadratic")` (the
Python reference that `fit.js` mirrors: effective variance with the table's 0.5° and the goniometer's 0.05°) on the
readings as the instruments give them (i to 1°, δ to 0.05°), over the rows at which all four goniometers read (the
rows a student can record). Over every such row the vertex lies 1.95° (fused silica), 1.98° (N-BK7), 1.55° (N-F2) and
0.26° (N-SF11) beyond the green line's minimum (the closed form's incidence 46.890 / 49.408 / 54.296 / 63.632°); over the
rows within ±5° of the smallest reading, 0.12 / 0.16 / 0.18 / 0.20° from it. README §2 way 1 (EN, RU): «puts its vertex
0.3–2.0° beyond the minimum … within 0.20° of it»; §1 Lab part 1 says «a fit (a parabola or a line)». The review's
3.2–3.6° are an unweighted fit to the exact δ: the bench's fit weighs the steep side less (the effective variance), so
its vertex moves less, but beyond the minimum in every glass, as the review found.

Verified: `test_built_parabola_of_part_1` (the built lab.minimum atlas; the README's two ranges in EN and RU); mutant
P11 (the README's old range) killed.

### E3 (error) «recombine»: a displaced spectrum, not white light — **fixed** by the physics (the prisms nearly in contact) [error in earlier]

The bench now recombines: the second prism's first face is the flipped prism's face parallel to the first prism's exit
face (the code had placed the flipped prism's *far* face on the d ray, N2), its middle on the d ray after 2 mm of air
(`GAP2`), so the two form a block with parallel faces; the recording's slit is 2 mm. The run: red (656.3 nm) and violet
(404.7 nm) 0.555 mm apart on the screen (63.2 mm with one prism); the slit's image 2.30 mm wide at half its brightness;
its middle x 0.4499, y 0.4118 — the chromaticity of all the light on the screen within 0.01 over the middle 1 mm — and
its edges coloured, (0.647, 0.343) on the red side and (0.278, 0.428) → (0.198, 0.141) on the blue side
(the test below). The captions (EN, RU) and README §1 say this; the speeds of the recording follow the
shorter path (the light reaches the screen at 20.9 s of the 30). The recording costs 66–79 s of CPU (the parallel faces 2 mm
apart reflect the light back and forth down to the trace's floor).

Verified: `test_the_watch_and_the_two_prisms_are_the_runs` (the spread, the width, white in the middle, coloured at
both edges beyond the half-brightness points, the captions' numbers); mutants C16 and P9 (the old 100 mm) killed.

### S1 (should-fix) The Watch's lag — **fixed**

The caption and README now quote what the screen shows: «the violet light's place lights up 13.2 ps after the red's»
(the run's arrival map: 13.168 ps between the bins of the two chief rays' places), and README §1 explains why the chief
rays' 16.2 ps differ (the rays nearest the apex cross the least glass). `WATCH["lag_ps"]`, `["spread2"]` and the new
`["img2"]` are asserted against the runs.

Verified: `test_the_watch_and_the_two_prisms_are_the_runs` computes the lag from the run's `arr`; mutants C15, C16
killed.

### S2 (should-fix) The slit's distance — **fixed** [error in earlier]

README §3 (EN, RU): «942–950 mm before the lens, from fused silica to N-SF66» (942.3, 943.3, 945.1, 947.7, 949.7 mm:
`out/numbers.json`, the review's tracer agrees). Verified: `test_the_benchs_numbers_in_the_readme` (the range from the
world's `z_lens − z_slit`, EN and RU).

### S3 (should-fix) The sodium doublet's 1 : 1 — **fixed**: 2 : 1 drawn, the band 1 : 1 … 2 : 1 stated and computed

`prism_bench.NA_D2_D1 = 2.0` with `line_power`: an optically thin lamp radiates in the ratio of g_k A_ki ν, 4 · 0.616 :
2 · 0.614 (10⁸ s⁻¹; NIST's Handbook of Basic Atomic Spectroscopic Data, Na I persistent lines, read 2026-12-23 with a
generic client: 5889.950 Å, 3p ²P°3/2, A 0.616; 5895.924 Å, ²P°1/2, A 0.614) = 2.01 : 1, which the Handbook's printed
intensities (1000 : 500) also give. The rainbow's sodium lamp takes the same ratio (C17). The band: at 1 : 1 (a
self-absorbed lamp) the widest slit that still shows the doublet is 0.15 mm (N-SF11) and 0.4 mm (N-SF66), at 2 : 1
0.1 and 0.3 mm (README §2 way 5: «N-SF11 (≤ 0.1–0.15 mm) and N-SF66 (≤ 0.3–0.4 mm)»); the Hg yellow pair stays drawn
equal (both «medium»; the Handbook prints 50 : 60, stated in §5 row 1). The slit table recomputed with S4 (below).

Verified: `test_line_lamps_lines_and_their_assumed_powers` (2 : 1, the README's statements), `test_the_sodium_doublets_band`
(the four widths computed by the world's code at both ratios); mutants P1 (1 : 1) and C17 (the rainbow's equal weights)
killed.

### S4 (should-fix) Ray optics without saying so; the narrowest slits set by the bins — **fixed** (the iris's diffraction computed)

Each wavelength's ray profile on the screen is convolved with the iris's line-spread function, made from the
engine's Airy pattern (`core.optics.pupil_psf.airy_pattern`, no physics re-implemented): `_lsf_table` integrates the
pattern along the slit in v = 2π NA u / λ (to v = 120; the tails beyond, 0.34 %, put back by normalising), and
`diffraction_kernel` scales it by the beam's own image-space aperture across the table — from the traced rays through
the iris's edges (`_cone`; 0.00564 for N-BK7, 0.00570 for N-SF11 at 578 nm) — and by the screen's tilt to the light.
FWHM 0.0515 mm at 578 nm (the review's 0.052). It is a convolution of the rays' blur with the diffraction (stated as an
approximation where they are comparable); README §3 has a paragraph, §5 a row 10 («ray optics but for the iris's
diffraction … the light meter reads 0.05 mm bins»), the drawer a line, Lab part 2's text the diffraction limit.
Lab part 2 recomputed (with S3): N-BK7 Hg 0.1 mm 8.9 % (was 20.9), N-F2 Hg 92.5 / 85.5 / 70.6 % at 0.1–0.2 mm (99.0 /
95.8 / 85.8), N-SF11 Hg resolved to 0.5 mm (80.6 %), N-SF66 Hg to 1.4 mm (60.5 %), N-SF11 Na 25.9 % at 0.1 mm and one
line from 0.15 mm (52.2 / 19.4 %), N-SF66 Na 84.7 / 80.9 / 72.7 / 46.1 % to 0.3 mm, one line from 0.4 mm (96.1 / 90.7 /
85.8 / 60.0 / 13.3 %). The closed-form R = B dn/dλ was not added: the table is now computed with the diffraction, and a
fully-filled prism's R is not this converging beam's.

Verified: `test_the_irises_diffraction_is_a_round_pupils` — the table's Fourier transform against the 1-D MTF of a
round pupil, (2/π)(acos s − s√(1 − s²)), at four frequencies within 0.005 (found within 0.003), the aperture against
the bench's geometry within 5 %, the kernel's sum and peak; `test_built_slit_table` (every cell of the README's table on
the build); mutants P2 (the kernel 2π too wide) and P3 (the aperture halved) killed.

### S5 (should-fix) «Light on the screen» weighted by V(λ) alone — **fixed** [error in earlier]

`_luminous_share` weighs each traced wavelength by the light's own radiance (`L`: the lamp's continuum, a line's
assumed radiance) × V(λ) × its share of the wavelength axis (`dlam`, the trapezoid over the refined nodes). README §1's
column: fused silica 83.5, N-BK7 81.1, N-F2 76.6 (was 76.5), N-SF11 66.5 (66.1), N-SF66 45.9 % (44.0; the review's
45.88).

Verified: `test_the_luminous_share_is_weighted_by_the_light` (a two-wavelength toy with ghosts), the built prism table;
mutants C3 and P7 killed.

### S6 (should-fix) The screen strip re-windowed per position — **fixed** (the preferred fixed window)

`view.js` draws «the screen» in one window per point, fixed in the room (every position's visibly lit part and 15 %
beyond, its scale in mm), on which the spectrum moves and stretches as the table turns, and on the turning table a
second strip «enlarged» following the lit part (the old behaviour, which keeps the lines' structure). README §1
(EN, RU) says so. The Watch and Lab part 2 draw the fixed strip alone.

Verified: `s37_screens.mjs`: at four positions the bench, the prism, the screen and the enlarged strip inside the
canvas and clear of each other; the window identical at every lit position; the lit part moves or stretches by more
than 1 mm between the middle and three quarters of the turn — EN and RU, 1280 × 800 and 390 × 844.

### S7 (should-fix) The cross-level links — **fixed** (S37's own side)

`VIZ["related"]` = S34, S38 (planned), `s36_lenses`, `u44_mie_scattering`; the root READMEs regenerated: s37's row now
lists «s36 · Lenses … (School)» and «u44 · Mie scattering … (University)». The reverse links from s36 and u44 are the
integrator's at the merge (they re-key those worlds); no other world was touched.

Verified: `readme.py --check` clean, `test_site_registry.py` passed.

### S8 (should-fix) Test gaps — **fixed**

New fast tests: the refinement against direct traces, the Watch and the two prisms, the ghosts drawn and the
spectrum's smoothness, the luminous weighting, the diffraction, the lamps' powers and the goniometers' lines, the
sodium band, the dip's window, N-SF66's lines, the bench's README numbers, the colours' tables (every row of both
lights, the white paper's chromaticity, the blue filter's transmittance), the flask's shares and sensitivities and
air's shift, the Sun's disc and the sky's solid angle, the rainbow's sodium weights, part 1's range, the
interpolation check failing where light is left out, the blend of two line images; built: the prism table's spectrum
column, way 1's precision and way 3's range, the parabola.

Verified: the review's `scripts/mutants.py` rerun on the processed code — C1–C5, C7–C12, C18 and R1–R11 killed (23),
C6 and C14–C17 not applicable (their lines rewritten), C13 survives: equivalent, every glass's lit angles form one run
(the built «Prism» atlas in mercury light), so the longest and the shortest run are the same; `mutants_after.py`: C6,
C14–C17 on their new lines and P1–P12, 17 of 17 killed. In all **40 of 41 killed** (the review's run: 2 of 29).

### S9 (should-fix) Lab part 1's turn cut to the lit range — **fixed in part** (the decided fallback: the cut kept, its reason stated; the framework's part open) [weakens]

Done first as decided: the turn restored down to 25° in the world, ordered from the largest angle at which every
goniometer reads (positions −i, increasing), so that Lab work's first position is lit (P37's build 1; its world tests all passed). The whole browser
check then found that it cannot stand: `demo_screens.mjs` measures an axis step at its first, its last and seven
positions between and again at its end for every set-up (F-L1, D5), and at the restored end (25°) every goniometer
gives no number, so «Measure» refuses the row there («“Goniometer: the violet line, 404.7 nm” gives no number here:
totally reflected inside the prism»): 2 failures in each of the four runs (EN, RU, both sizes). A monotone turn
cannot keep the total-reflection end and have both ends read, and the integrator's rule excludes a framework change; so
the builder's lit range is kept (P37's builds 2 and 3; fused silica 27–81°, N-BK7 31–82°, N-F2 40–83°, N-SF11 58–84°, every goniometer at
every position) and README §1 says why and that «Prism» shows the vanishing (EN, RU); Lab part 1's goal says so too.
Open item (`../../../STATUS.md` V59, the integrator's text): let a lab step be read at positions where an instrument
gives no number with its reason (the harness to accept that refusal as the bench's outcome), or an axis's opening and
reading range — either restores the 25° end without re-keying other worlds' recordings if done in the harness only.

Verified: `test_part_1s_range_and_its_axis` (N-BK7 31–82°, every reading at every position, the minimum a position),
`test_built_part_1_turns_over_the_lit_angles` (the four ranges, EN and RU); `demo_screens.mjs` all passed on the final
build.

### S10 (should-fix) The white light near a total-reflection edge — **fixed** [error in earlier]

`prism_bench._refine`: every interval between two traced wavelengths that reach the screen is traced at its middle and
compared with the interpolation (the place within half a bin or 1/20 of the line image's rms width where the image is
wider — near an edge 2–14 mm rms; the power within 2 %), then kept as a node; an interval outside is halved again, down
to 0.3125 nm; an edge inside an interval is bisected to 0.3125 nm. The world's check `interp` now covers every built
prism point and every position (and the Watch's): 907–2570 direct traces per point, 1–12 intervals left outside at 0.3125 nm (next to an
edge), whose light is at most 0.10 % of the image's at its position (the check's bound 1 %; README §4). At other
wavelengths between the nodes the place agrees with direct traces within twice the tolerance (the tests, at the
review's wavelengths: N-SF66 at its minimum 471, 475, 485, 505, 655 nm; N-SF11 at 52° 531, 535, 545, 575 nm; N-BK7 at
30° 421, 425, 435, 585 nm; N-SF11 at its minimum 405–725 nm). Cost: the prism atlas 1529 → 2452–2553 s of CPU (with the diffraction).

Verified: `test_white_light_refinement_agrees_with_direct_traces` (four set-ups; every interval outside the tolerance
was halved and both halves checked), `test_the_interpolation_check_fails_where_light_is_left_out`; mutants P4, P5, P6,
C14 killed.

### Nits

* **N1** fixed: «0.05–5 mm wide, Lab work 0.1–2 mm» (README §3 EN/RU, `prism_bench` docstring).
* **N2** fixed with E3: `GAP2` is now the air the d ray crosses from the first prism's exit to the second's first face
  (2 mm), and the second prism is placed by that face (the code took the flipped prism's far face).
* **N3** fixed: «the goniometer's 0.05° alone is 2.4–6.0·10⁻⁴ in n, from N-SF66 to fused silica» with dn/dδ (pinned by
  `test_the_benchs_numbers_in_the_readme`).
* **N4** fixed: «0.51° (N-BK7), 1.34° (N-F2), 3.47° (N-SF11)» from the closed form (the review's 1.33° for N-F2 is 1.337°).
* **N5** fixed (RU): «Первичная, 550 нм: отражение на наружной поверхности стекла (изнутри)», «…на поверхности воды»,
  «Первичная дуга, 400 нм / 700 нм», «Вторичная дуга, 550 нм»; fits at 390 px (N13's runs).
* **N6** fixed in part: README §5 row 6 states the fit's effect (the brightness table up to 0.09 percentage points, the
  filters' chromaticity up to 0.004, which uses up the check's 0.005), from the review's CIE-table computation rerun by
  P37 (`out/indep_colour_rerun.txt`); the check is unchanged — a sharper one needs the CIE's tabulated functions in the
  engine (open item for the engine, V59).
* **N7** fixed: §5 row 3 the slit image's curvature not computed; row 5 fused silica's air/vacuum convention not checked
  (about 3·10⁻⁴ in n, 0.03° in δ_min).
* **N8** fixed: «would move every bow outward by a few hundredths of a degree, +0.054° at 550 nm».
* **N9** deferred (framework, the integrator's decision): an axis screen's opening position is a framework key — open
  item (V59); Explore «Prism» still opens at 25° (its readouts say why the screen is dark).
* **N10** fixed: `test_i18n.py` SMALL for s37 is `{"light": "na"}`: every preset in its own mode (the turn's 62 angles,
  the flash, the slit's axis) in the sodium lamp's light, so «totally reflected inside the prism», «misses the screen»
  and «only for the lamp's white light» are sent by the dynamic run (44 s of one CPU); `test_restore.py` keeps the slit
  (restore checks the state, not the texts).
* **N11** deferred: `rainbow_bench.Wall` is this bench's stated model of a band (BOROFLOAT 33's printed curve shifted to
  the band's upper n_d), not a maker's dataset, and `Water` wraps the engine's IAPWS index with a numeric dn/dλ; moving
  them into `core.data` is an engine change in a file other AB4-b steps touch, for no physics gained. Open item for the
  engine: a DURAN dataset with its dispersion once a source prints it (V59).
* **N12** fixed: FRP 11's lab «Наблюдение дисперсии света» is attached to part 1.
* **N13** fixed: on a phone the rainbow's canvas is 320 px high (its sky's radius is set by the width, so nothing drawn
  changes) and its controls sit higher; `demo_screens.mjs` at 390 × 844 in English three times and in Russian once,
  all passed (the rainbow's controls with the view on the screen).

### Found while processing

* **The world's engine panel** (`PrismWorld.engine_modules`) did not name `core.optics.pupil_psf`, which the
  diffraction now uses: added (P37's build 3; the build's sizes and the Watch's recordings re-keyed, nothing else
  changed). [neutral]
* **The mutual related links** (S7): with s37 naming `s36_lenses` and `u44_mie_scattering`, `test_site_registry.py`'s
  `test_related_links_point_somewhere_and_are_mutual` fails until the merge makes three edits, verified together on a
  copy (the test then passes; the READMEs regenerated after): `s36_lenses/viz.py` `related` «S37» → `s37_dispersion`,
  `u44_mie_scattering/viz.py` «S37» → `s37_dispersion`, and `planned.json`'s S37 entry `related` → `[]` (or the entry
  dropped as the merge does for a built world). These re-key s36 and u44. [neutral]
* **E2's numbers**: the review's 3.2–3.6° came from an unweighted fit to the exact deviations; the bench's own fit
  (effective variance) gives 0.26–1.98°, beyond the minimum as the review found; the README gives the bench's.
  [neutral]
* **S9**: the browser harness measures an axis lab step at its last position too (not only its first), so the
  total-reflection end cannot be restored by the world alone (P37's build 1 tried it). [weakens]

## Files (from the repository root)

Changed by P37 (W37's world and shared lines otherwise as W37 left them):

```
visualizations/s37_dispersion/engine/prism_bench.py      (S3, S4, S10, E3/N2, N1; the diffraction kernel, the refinement)
visualizations/s37_dispersion/engine/worlds.py           (S5, S10's check, S4's header line, S3's line, engine_modules)
visualizations/s37_dispersion/engine/rainbow_bench.py    (C17: the Na weights; N8)
visualizations/s37_dispersion/viz.py                     (E1 goal, E3 preset and captions, S1 captions, S7 related, N12)
visualizations/s37_dispersion/web/view.js                (S6 fixed window and enlarged strip, N13)
visualizations/s37_dispersion/locales/ru.json            (every changed msgid; N5)
visualizations/s37_dispersion/README.md, README.ru.md     (every finding)
visualizations/s37_dispersion/tests/test_s37_dispersion.py, tests/s37_screens.mjs
visualizations/tests/test_i18n.py                        (N10: SMALL for s37)
docs/images/s37_dispersion.jpg, docs/images/posters.json (the poster again: key 080c8deb1eb1d843)
README.md, README.ru.md                                  (regenerated: s37's related)
reviews/README.md                                        (this review's registry row)
reviews/archive/2026-12-23_internal_AB4-S37-dispersion/  (moved; RESPONSE.md and response_checks/ added)
```

No engine file, no code, no engine msgid, no data entry changed; `colour_bench.py`, `planned.json`, `news.json`,
`test_site_registry.py` (RATE_KB 0.05 still covers 0.036 kB a frame), `test_checkpoint.py`, `test_restore.py` and
`pages.yml` as W37 left them.
