# Response to review R-S38 (AB4-b): the school world `s38_wave_optics`

**Processed 2026-12-23** by step P38, a subagent that wrote neither the review nor the reviewed world (`../../README.md`,
rule 1 for responding). Worked in the W38 snapshot (the repository at adb7f43 plus the world, its files checked against
the review's `reviewed_files.sha256` before any change: all equal); the integrator merges it. The review's text and
scripts are kept as delivered; its scripts needed no path change after the move (they take the repository on the path
and their outputs as arguments; `response_checks/mutants_after.py` imports `../scripts/s38_mutants.py` by its relative
place). The integrator's decisions of 2026-12-23 are followed (E1 chosen by physics, F2's tag and set-up, F3 + F4's
band, F5's one angle, F6 without an engine change, F7's tests and mutants, F8, F9, the nits, the poster's frame).

**Decisions: 23 of 23 findings fixed** (E1 by restating the rule as the code computes it; F6 without an engine change,
its engine part handed to the integrator as an open item). One more found while processing and fixed: the lamp's
grating points reported their truncation check as a passing 0, though no estimate is computed at the lamp's 31
wavelengths [error in earlier, minor]. **No engine file changed.** Status per item as `AGENTS.md` §3.11.

## Environment and checks

Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`), `--cpus` ≤ 2, `--memory` ≤ 4 GB, `--cpuset-cpus 10-13`, containers
`lf-ab4-p38-*`, every run after the host's small-class gates (MemAvailable ≥ 20 GB, load < 10, io < 20); a private server
on 127.0.0.1:8738 for the browser tests (Playwright `mcr.microsoft.com/playwright:v1.58.2-jammy`). The response's checks
are in `response_checks/` (each script with SPDX lines and `--help`; outputs in `response_checks/out/`):

| script | output | what |
|---|---|---|
| `s38_numbers.py` | `out/s38_numbers.json` | every number of the processed README and texts by the world's own code: the fringes seen at 0.3, 1 and 3 % on one side and across the centre for both lasers, the four pairs and the five Lab positions; the doublet near the missing fifth fringe; the diode's beam ±25 %; the power through the diaphragm; the plate's offset; the rider's band; the aluminium lines at 100 lines/mm; the polarisers' every set-up; Brewster's plate; the Watch's readings |
| `truncation_400.py` | `out/truncation_400.json` | F6: the aluminium lines' efficiencies with the world's window, the engine's default window and ±400, at the lasers' lines and 400–700 nm, s and p; LD 469 98's window against 200 more orders on each side |
| `mutants_after.py` | `out/mutants_after.json` | F7, N5: the review's 36 mutants on the processed world (three moved with their code) and 12 of the processing's own, on a copy |
| the review's `scripts/s38_world_probe.py` | `out/s38_world_probe_after.json` | the review's own probes on the processed world |
| pytest, Node | `out/tests_*.txt`, `out/browser_*.txt`, `out/build.txt`, `out/site.txt` | the world's tests with and without the build; the shared registry, i18n, checkpoint and restore; the READMEs' catalogue; the private build; the site's build and check; the browser tests in English and Russian at both sizes |

Results in brief: a full private build (code hash 2939c36f420a; 0.89 MB, 592 s of CPU, 326 s of wall; W38's: 0.87 MB,
765 s); the world's tests with `LFVIZ_S38_ATLAS` on it **71 passed** (without the build 64 passed, 7 skipped; before
the processing 51 and 44 + 7); the shared registry 145 passed, i18n 71 (static and s38's dynamic run), checkpoint and
restore 3; `site/readme.py --check` clean; the site's build and check 320 files, 12.3 MB, 0 failures (163 warnings: the other worlds' recordings absent); `s38_screens.mjs` all passed in EN and
RU at 1280 × 800 and 390 × 844 (45 checks each); `demo_screens.mjs` all passed, EN 719 and RU 763 checks,
0 failed; the mutants: the review's **35 of 36** killed (the survivor M10 is the review's own equivalent mutant), the
processing's **12 of 12**; the review's probe on the processed world (`out/s38_world_probe_after.json`): the He-Ne's
power 0.62625 % against its erf 0.62624 % (before 0.6246 %), Brewster's plate equal to its one-angle value
7.6178·10⁻⁶ % (before 1.2·10⁻³¹), the ±80 windows unchanged.

## Findings

### E1 (error) The «seen» rule: the code counted by prominence, the texts said «rises as much above the dark beside it» — **fixed** (one rule: the code's, now stated as computed) [error in earlier]

**The decision, by physics.** The bench's eye is an assumption with one parameter: a brightness difference below s =
1 % of the brightest point is not seen. The texts' rule («rises as much above the dark beside it») would make that eye
see the dip between two humps of a band although the dip is below s, and then refuse the band for it. The review's own
example shows the consequence: near the 1.00 mm pair's missing fifth fringe (the diode at 1 m) two humps of 1.72 % and
1.74 % stand 3.47 and 3.85 mm from the centre with a dip of 1.34 % between them, and darks of about 0.27 % on either
side. The band stands 1.47 % above those darks on both sides, so an eye that sees 1 % sees it; the dip of 0.38–0.40 %
it does not see, so it sees one band. Under the texts' rule neither hump «rises 1 % above the dark beside it», and the
band would vanish from the count. Counting a band once when it stands out by s from the darks that separate it from
every brighter fringe is exactly the topographic prominence the code computes (SciPy: the rise above the darkest gap
to the next brighter point, on the side where that gap is less dark). So the code was right and the texts were wrong;
the numbers that rest on the code (9 fringes, +44.4 % with the 1.00 mm pair at 1 m) stand, and the review's figures
for the texts' rule (8, +62.4 %) are not adopted. The model's eye is absolute, not a contrast (Weber) eye: a real eye
might resolve a 23 % local dip on a large uniform field, but these humps are 0.38 mm apart (about 1.3′ at 1 m), near the
eye's acuity at these light levels; that stays a stated assumption with its band (F4), a hypothesis.

**Changed.** `optics.seen_maxima` holds the rule (the same in `slit_pattern`, the band, the tests); `kit.SEEN`'s
docstring, the drawer's approximation, the ruler's error note, the README EN/RU §2 (with the example) and §4, the RU
catalogue state it as computed: «a fringe counts as seen when it reaches 1 % of the brightest point and, on each side,
the darkest gap between it and the next brighter fringe lies at least 1 % of the brightest point below it … two humps
with a shallower dip between them are one band, counted once». The drawer's list of maxima now gives each maximum's
prominence beside its height. The test docstring «the fifth seen is the sixth» holds (the band is counted at its higher
hump, order 6.06).

**Verified.** `test_the_seen_rule_counts_a_band_of_two_humps_once`: a made-up profile (a band of two humps with a 0.4 %
dip counted once at 1 %, both at 0.3 %) and the real doublet (heights 1.72 / 1.74 %, prominences 0.38 / 1.47 %; only
the higher seen); `test_ways_of_young_s_slits` on the build: 3 / 5 / 6 / 9 fringes, λ +1.0 / +20.4 / +50.2 / +44.4 %.
`out/s38_numbers.json` `doublet_diode_d85_100_L1` reproduces the review's heights to 10⁻⁴. Mutant M12 (the rule without
the prominence, at its new place) and P01 (the prominence at half the threshold) are killed.

### F1 (should-fix) «0.11 mm» is 0.15 mm — **fixed** [error in earlier]

README EN/RU, the test's docstring: «moves the spot 0.15 mm in» (t·(tan θ − tan θ_g) = 0.1516 mm, `out/s38_numbers.json`
`g600_plate_shift_mm`). `test_x_over_l_for_sin_theta_at_600_lines_per_mm` asserts the shift against the closed form
(10⁻⁹) and its printed 0.15; `test_the_readme_s_numbers_are_the_bench_s` finds «0.15 mm» in both READMEs.

### F2 (should-fix) The tag of V59 (ac), and the laser straight into an analyser — **fixed** (re-tagged [neutral]; the set-up added)

The proposed STATUS item (`STATUS.md` V59 (av)), the design note and the open items now say [neutral]: «V59 (ac) concerns the laser
and an analyser; S38's polariser-first bench shows k₁k₂ (0.0021 %); the laser straight into the analyser, now a set-up
of the bench, shows the 100 : 1 setting the minimum» (texts in the step's notes, `final.md` §5).

The set-up fits the design's controls and budget, so it is built: «the light straight into an analyser» is the fifth
choice of «Set-up» on Explore «Polarisers» (one more point per sheet and light: 16 → 20 points, the atlas 36 → 43 kB,
its CPU 21 → 29 s) and so of Lab part 3. With the real analyser the diode laser gives 74.43 % at most and **0.75 % at
least** (= (k₁ + 100 k₂)/101 at 635 nm: the laser's own ratio, not k₂, sets the minimum — V59 (ac) now shown on the
bench); with an ideal one 99.01 / 0.99 %; the lamp's light reads 38.70 % at every angle (unpolarised). Lab part 3 gains
the way «the laser taken as wholly polarised (its minimum 0.75 %, not 0)»; the hint says «the laser's own light is
polarised, but not wholly». The view draws the set-up without a polariser.

Verified: `test_the_laser_straight_into_the_analyser` (the readings against (100k₁ + k₂)/101 and (k₁ + 100k₂)/101 to
10⁻¹², the lamp flat to 10⁻¹⁵), `test_the_matrices_against_the_closed_forms` with the new set-up (40 cases, 10⁻¹⁴),
`test_ways_of_malus_s_law` on the build (0.75 %), both READMEs' numbers; the review's probe `laser_analyser_only_pct`
(74.43 / 0.747 %) equals the world's. Mutants P05–P07 (a polariser slipped in before the analyser alone, in the reading
and in the lamp's colour; the closed form's parts swapped) are killed.

### F3 + F4 (should-fix) «Ten fringes cannot be counted» and «seen» = 1 % without a band — **fixed** (the band shown; the claim qualified)

**The band.** Every slits point now carries an info check «the fringes seen on one side by a sharper and a duller eye»
(`optics.count_band`: at 0.3, 1 and 3 % of the brightest point, the number seen on one side, the last one's place and
x/n over λL/g); the README EN/RU (Lab part 2) has the table for the diode at 1 m, asserted by `test_the_band_of_the_eye`:

| g | seen on one side at 0.3 / 1 / 3 % | λ from the last one seen |
|---|---|---|
| 0.25 mm | 3 / 3 / 2 | +1.0 / +1.0 / −3.9 % |
| 0.50 mm | 6 / 5 / 3 | +14.6 / +20.4 / +31.8 % |
| 0.75 mm | 8 / 6 / 5 | +24.5 / +50.2 / +19.5 % |
| 1.00 mm | 12 / 9 / 5 | +8.3 / +44.4 / +59.8 % |

(the review's table under the texts' rule differs at 1.00 mm: +18.1 / +62.4 / +75.2 %; see E1). The size of the error
is set by the eye and at g = 0.25 mm even its sign (the review's «the sign is robust» does not hold there at 3 %); a
sharper eye does not always do better (0.75 mm). λ from the first fringe beside the centre does not depend on the
threshold: −20.4 / −4.8 / −1.7 / −0.6 %.

**The claim, over the band, one side and across the centre** (`out/s38_numbers.json` `band_over_positions`; the diode,
LD 469 85, the Lab's positions 1.0–2.0 m): on one side ten bright fringes are seen only by the sharper eye (0.3 %) with
the 0.75 mm pair at 2 m (10) and the 1.00 mm pair (12); at 1 % at most 9, at 3 % at most 6. Across the centre (from
fringe −n to +n; the pattern is symmetric, so the count of spacings doubles and λ is the same) ten spacings or more are
counted with the pairs 0.50–1.00 mm at 0.3 % and 1 % (10–24), with 0.75–1.00 mm at 3 % (10–12). Either way the fringes
counted are not consecutive orders (those in one slit's dim bands are not seen, the fifth and tenth missing at
g/b = 5), so λ from the last one counted is −3.9 … +59.8 % off over the band and the positions. The proposed STATUS item
`STATUS.md` V59 (at) and the design note (5) now say this, tagged [weakens] (the design's «over ten fringes» gives no λ with these
slits, whatever the eye), not «cannot be counted».

**Not built:** a separate ruler «across the centre». The pattern is symmetric (the beam and the slits centred), so the
reading across would be exactly twice the one-sided one and give the same λ; the README says so. Mutants P02 (the band's
sharper eye at 0.2 %) and P03 (the band's spacing over n + 1) are killed.

### F5 (should-fix) Brewster's plate at a different angle for every wavelength — **fixed** [error in earlier]

`optics.plate_angle`: the plate stands at ONE angle for every wavelength and both lights, Brewster's angle of N-BK7 at
550 nm (56.63°; `kit.BREWSTER_NM`), or 50° (`kit.PLATE_OTHER_DEG`); `polar_reading`, `polar_closed`,
`polar_reading_mono` and the header's drawn angle use it. An ideal analyser across the reflected light now reads the
true small value: **7.6·10⁻⁶ %** of the lamp's light (the review's 7.6·10⁻⁶ % reproduced; the other colours' Brewster
angles 56.85° at 400 nm … 56.54° at 700 nm) and 4.2·10⁻⁷ % of the laser's (635 nm at 56.57°), not 0. The drawer, the
README EN/RU and the Lab's task sheet say «at Brewster's angle for 550 nm».

Verified: `test_brewster_s_plate_stands_at_one_angle` (the lamp's reading against Fresnel's R_p at that one angle written
out, 10⁻⁹; the printed 7.6·10⁻⁶ and 4.2·10⁻⁷ %; the header's angle), the closed forms with the same angle (10⁻¹⁴); the
review's probe `brewster_world_ideal_across_pct` now equals its `brewster_one_angle_550_ideal_across_pct`. Mutants M20
(the angle 0.57° off, at its new place) and P04 (the plate set for 635 nm) are killed.

### F6 (should-fix) The default window and the truncation estimate quoted as the error — **fixed in the world's texts; the engine part open → STATUS V59** [error in earlier]

No engine change (the integrator's decision); the world keeps its ±80 orders. Measured, not estimated
(`response_checks/truncation_400.py`, the world's window and the engine's default window against ±400, every
reflected and transmitted order of the world's window, 37 wavelengths × 3 periods × s, p):

| aluminium lines | the world's window (≥ ±80) against ±400 | the default window against ±400 | the method's estimate at ±80 |
|---|---|---|---|
| the lasers' lines (625–645 nm), s / p | ≤ 4.8·10⁻⁴ / ≤ 8.7·10⁻⁴ (100 lines/mm) | ≤ 1.9·10⁻³ / ≤ 9.3·10⁻³ (300 lines/mm) | ≤ 6·10⁻⁴ |
| the lamp's 400–700 nm, s / p | ≤ 5.2·10⁻⁴ / ≤ 1.7·10⁻³ (100 lines/mm, 500 nm) | ≤ 1.9·10⁻³ / ≤ 9.9·10⁻³ (300 lines/mm, 650 nm) | ≤ 1.6·10⁻³ |

The estimate understates the true change by up to 3 times at 100 lines/mm and up to 15 times at 300 lines/mm (p light).
LD 469 98 (its default window ±319 at 632.8 nm) against ±519: 2.7·10⁻⁴ (s), 1.1·10⁻⁴ (p). The review's figures at
632.8 nm (9.3·10⁻³, 8.6·10⁻⁴, 4.1·10⁻⁴) are reproduced to two digits.

Changed: README EN/RU §2 (the default window «leaves errors up to 9.9·10⁻³ against a ±400 window») and §3 (the estimate
≤ 6·10⁻⁴ at the lasers' points; «the estimate is not the error»: the changes above, with the script's place), the
drawer's check note («an estimate, not a bound … at most 8.7·10⁻⁴ at the lasers' lines»), `optics.py`'s and
`worlds.py`'s comments. **Found while processing** [error in earlier, minor]: the lamp's grating points solve their 31
wavelengths without the estimate, so their truncation check read 0 and passed; it is now an info check that says so
and gives the measured 1.7·10⁻³. `test_the_metal_lines_window_is_wide_enough` now compares the world's window with ±400
at 632.8 nm (8.6·10⁻⁴ measured, asserted between 5·10⁻⁴ and 10⁻³), not only the estimate.

For the integrator (`final.md` §5): STATUS V59 (m)'s «S38 is not affected (dielectric phase gratings, a lamellar
amplitude grating)» is wrong for the default window [error in earlier]; the corrected text, and an open item [weakens]
«engine: `gratings.solve(orders=None)` should widen the window on its own estimate (metal lines, p light); its margin of
20 is not a convergence criterion for metals». Mutant M14 (the window ±30) is killed.

### F7 (should-fix) The shown order powers and the drawn colours behind three sheets untested — **fixed**

New tests: `test_an_order_s_power_is_the_mean_of_s_and_p` (P = (P_s + P_p)/2 = (T_s t_s + T_p t_p)/2 to 10⁻¹⁵; the
frame's P1 and P0; also R_back and a spot's footprint, N5); `test_the_colour_behind_three_sheets` (one wavelength
behind three ideal sheets 1/8 and behind two crossed 0, `polar_reading_mono`; the Polarisers' frame at 90° with three
real sheets and the Watch's frame at 13 s carry `polar_colour("three", …)`, not the crossed pair's; the Watch header's
plot range). The review's mutant script rerun on the processed world (`mutants_after.py`, a copy of the repository):
**35 of 36** of the review's mutants killed; M06, M29 and M35 now killed; M10 survives, the review's own equivalent
mutant (the bench mirrored about the vertical). The processing's own 12 mutants: **12 of 12** killed. Two runs on the
same copy (`out/mutants_after.json` records both): in the first M24 and P06 survived, so two assertions were added (a
550 nm line's drawn colour; the lamp's colour behind the analyser alone), and P12 was redefined (its first form broke
the captions' order and was killed by the registry, not by a test); the second run repeated M10, M24, P06 and P12 with
the final tests.

### F8 (should-fix) The polariser bench drew the plate as a sheet the light passes — **fixed**

`view.js` `drawPolar`: the plate is drawn at the computed angle of incidence (the header's `glass_deg`); the light comes
in from below on the left and is reflected along the bench to the analyser and the meter (the incoming ray turned by
180° − 2θ); the layout records the drawn angle (`lay.glass`). `s38_screens.mjs` checks at every point and every few
analyser positions of both plate set-ups that the drawn angle of incidence equals `glass_deg` within 0.5° (drawn
56.6337° against 56.6337°, 50.000° against 50°) and that the bench with the incoming ray stays inside its box: all passed
in EN and RU at both sizes.

### F9 (should-fix) Two figures not the build's — **fixed** [error in earlier, minor]

`test_site_registry.py`'s RATE_KB comment now quotes this build's 16 823 B / 480 (0.035 kB; the rate 0.06 kept);
`optics.py`'s docstring «≤ 10⁻⁴ rad here» is «below 3·10⁻⁴ rad … at most 2.1·10⁻⁴ rad over the Explore grid»
(`out/s38_numbers.json` `coupling_max_explore` 2.12·10⁻⁴; `test_the_coupling_bound_and_the_screens_width` asserts the
bound against its closed form).

### N1 The He-Ne's power through the 1.00 mm pair — **fixed**

`slit_pattern`'s `frac` sums |b₀|² times each cell's open fraction (the field keeps the open fraction): the He-Ne
0.6262 % (erf's closed form 0.6262 %), the diode 19.357 % (the review's 19.357 %). README EN/RU «0.63 %», «19.4 %»; the
test asserts 0.6262 % (2·10⁻⁴) and 19.357 %. Mutant P08 (the edge cells squared again) is killed.

### N2 «4–6 %» — **fixed**: «4–7 %: order 0 of 100 lines/mm in s light is 6.6 % below the scalar 25 %» (EN/RU, tested).

### N3 The Watch caption «Parallel …» at 1.0 s — **fixed**

The caption is at 5.0 s (the analyser at 180°, parallel again: «Parallel again, the two real sheets pass 29.96 % …»),
and the «Crossed …» caption at 2.5 s (90°) now holds the playback 2 s as well, so neither number shows while the meter
moves. Tests: the captions' times, the built recording's frames at 0 and 5 s (29.96 %). Mutant P12 is killed.

### N4 Kirchhoff's model error — **fixed** (said): «not estimated by a second model: of the order λ/b ≈ 3·10⁻³ of the field near the slits' edges» in the drawer, `optics.py` and README EN/RU §2, §4.

### N5 Lesser mutant survivors — **fixed**

One assertion each: M15 (`test_the_orders_on_the_screen_and_the_trapped_ones`: 300 lines/mm's lines keep −5…5, ±4 at
5.3·10⁻³ of the brightest; 5 on the screen), M23 (`test_the_lamp_s_slit_image_and_a_laser_s_colour`: order 0's image
2.0 mm within a pixel), M24 (the He-Ne's line drawn [255, 0, 0]), M25 (the coupling bound against its closed form),
M26 (a spot's footprint 1/cos²θ), M30 (+6 listed as trapped at 300 lines/mm), M31 (R_back is the reflected, not the
absorbed light). All killed in the rerun. M24 (exposure 8 → 2) changes nothing a laser shows: the lasers' lines
(625–645 nm) are [255, 0, 0] at both exposures; it is killed by pinning the rule where it shows (a 550 nm line full
green, [0, 255, 0], not 248).

### N6 `engine_modules` — **fixed**: `SlitsWorld` names `core.data_optics` (the lasers) instead of `core.data_optics:lamp_lines_nist`; `GratingWorld` adds `core.data_optics`.

### N7 A whole RCWA solve to read LD 469 98's window — **fixed**

`optics.default_window` gives `gratings.solve`'s default window from the grating equation (the largest real index of the
media, `gratings.MARGIN` more on each side). `test_the_default_window_without_a_solve` compares it with `solve`'s own
window (100, 300, 600 lines/mm at 700, 400, 550 nm) and with the engine's documented rule for LD 469 98;
`truncation_400.py` found them equal at all 111 grating-and-wavelength cases. The gratings' atlas: 618 → 433 s of CPU.
Mutant P09 (one order more) is killed.

### N8 The Watch plot's fixed 0–32 % — **fixed**: the header carries the trace's computed maximum (`I_max`, 29.96 % for the real sheets) and the plot scales to it (×1.08); tested; mutant P10 killed.

### N9 RU wording — **fixed**: the teaser «Через две скрещённые поляризационные плёнки свет почти не проходит; третья плёнка между ними возвращает свет» (EN: «Hardly any light passes two crossed polariser sheets; a third sheet between them brings the light back»; the root READMEs regenerated); README.ru «на 4,8 % ближе к центру, чем λL/g».

### N10 The empty `visualizations/runs/` — **fixed**: removed from the snapshot after the private server stopped (the integration must not carry it).

### N11 The rider's 15 mm without a band — **fixed**: «an assumption: 10–20 mm; the error of λ is proportional to it» (the instrument's note, `kit.py`, README EN/RU: −0.88 % at 10 mm, −1.30 % at 15 mm, −1.72 % at 20 mm; tested).

### N12 The diode's beam without a band — **fixed**: with the beam 1.6–2.5 mm wide (the printed 2 mm ±25 %) the first-fringe errors at 1 m are 20.2–20.5, 4.5–5.1, 1.3–1.9 and 0.2–0.8 % (README EN/RU); the counts and the last-fringe errors do not move (±0.1 %) (`out/s38_numbers.json` `beam_band`).

### N13 The design's «orders 2 and 3 overlap from 300 lines/mm on» — **fixed** in the design note handed to the integrator: «orders 2 and 3 overlap at every period (2·700 nm > 3·400 nm)».

### The builder's open item 5 (the poster) — **done**

`"poster": 16.5` (the middle sheet at 45° to both, the light back at 5.72 %); the poster remade with `posters.mjs` on the
private server: 35 211 B, 1200 × 635, key dfebb024f034eb72, frame 330 (`docs/images/posters.json`).

## Not done here (the integrator's)

`related` and the cross-level links (u32, u38, r12) at the merge; the shared texts (STATUS V59, PLAN, LAYERS, RULES §10,
the design's note) are in the step's notes for the integrator to apply.

## Files changed by this processing (relative to the reviewed snapshot)

- `visualizations/s38_wave_optics/engine/kit.py`, `engine/optics.py`, `engine/worlds.py`, `viz.py`, `web/view.js`,
  `locales/ru.json`, `README.md`, `README.ru.md`, `tests/test_s38_wave_optics.py`, `tests/s38_screens.mjs`;
- `visualizations/tests/test_site_registry.py` (the RATE_KB comment);
- `docs/images/s38_wave_optics.jpg`, `docs/images/posters.json` (the poster);
- `README.md`, `README.ru.md` (the generated catalogue: the teaser);
- `visualizations/runs/` removed (N10);
- this folder: `RESPONSE.md`, `response_checks/`; the folder moved to `reviews/archive/`, its row in `reviews/README.md`.
