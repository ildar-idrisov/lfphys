# Review R-W3 (RB1 build): R03's world `r03_sorkin_plate_2d` and its kept computations `r03_w_*`

**Status: awaiting processing.** Internal review (a subagent that wrote none of the reviewed code), delivered
2026-12-20. Rules: `../README.md` («Rules for reviewers»), `../../AGENTS.md` §3 rule 6. Not processed, not archived by
the reviewer; no `RESPONSE.md` is written here.

## Scope (only what is new, owner 2026-11-28)

1. `visualizations/r03_sorkin_plate_2d/` (uncommitted): `engine/apparatus.py`, `engine/species.py`, `viz.py`,
   `web/view.js`, `locales/en.json`, `locales/ru.json`, `README.md`, `README.ru.md`, `tests/test_r03_sorkin_plate_2d.py`,
   `tests/r03_screens.mjs`;
2. the world step's kept computations `lfphys/sources/explore_RB1_2026-12-14/r03_w_floor.py`, `r03_w_repro.py`,
   `r03_w_sets.py` and their outputs `r03_w_floor.txt`, `r03_w_repro.txt`, `r03_w_t1conv.txt`, `r03_w_hardwall.txt`.

Not reviewed: `core.quantum.sorkin`, `core.quantum.line_spectrum` (review R-E3, archived), r12's bench, the framework,
the integrator's documents. Context read: the RB1 design §3, §3.8 and §6 (its R03 notes), `AGENTS.md` §1 and §3,
`visualizations/RULES.md` §2, R-E3's `REVIEW.md` and `RESPONSE.md`. The builder's notes were read only after this
review's own view had been formed; they changed nothing below.

## Environment

* Code: the live working tree (HEAD 6f39e5a + the uncommitted files above); the sha256 of every reviewed file in
  `reviewed_files.sha256`, taken at the start and re-checked at the end: unchanged. The world step's private full
  build (code hash 9482391fa098, made 2026-12-20 11:55 UTC; its snapshot of the tree equals the live tree but for
  `web/view.js` (two drawing changes), the READMEs, the test file's `README_CLOSING` table and a comment of
  `r03_w_repro.py`), read-only at `/build` in the review's containers.
* Docker image `lfphys-viz` (CPU, `LFPHYS_NO_GPU=1`, `OMP_NUM_THREADS=1`), run as the user, cores 6–11, containers
  `lf-rb1-rw3-*`, the repository read-only at `/lf`, this folder at `/rev`, the reviewer's notes (run data, mutant
  copies) at `/work`, outside the repository. The 6-CPU runs (`rw3_runs.py`, `rw3_hard.py`) in one hold of the host's
  heavy lock with its gate (MemAvailable ≥ 20 GB, 1-min load < 10, io full avg60 < 20; 15:41–17:47); the mutants and
  the browser checks at ≤ 2 CPUs / ≤ 4 GB with the gate only (the integrator's lock policy of 2026-12-20). Browser:
  `mcr.microsoft.com/playwright:v1.58.2-jammy` against a private server (`server/serve.py`, not port 8479) on a copy of
  the live tree in the notes whose `registry.code_hash` returns the build's hash for r03 only (two lines, marked in the
  copy), so the live `view.js` plays the build's data. One external request: arXiv:1412.2198's PDF, generic client, no
  personal data.
* **The built tests** (`-k built`, `LFVIZ_R03_ATLAS=/build`): on that copy 11 passed
  (`out/built_tests_pinned_copy.txt`); on the live tree all 11 stop at the `built` fixture with a stale key
  (`out/built_tests_live_tree.txt`), as expected after the drawing change of `view.js`.

| script | output | what |
|---|---|---|
| `scripts/rw3_dump_build.py` | (run data in the notes) | the build's 52 points and 2 recordings read back: every `r03_point`, every check, every frame's readouts |
| `scripts/rw3_readme_numbers.py` | `out/rw3_readme_numbers.txt` | every cell of the README's five result tables, EN and RU, against the build; the bullets' numbers recomputed |
| `scripts/rw3_blobs.py` | `out/rw3_blobs.txt` | the points' arrays: the triple pattern at the centre against its largest value, near and far |
| `scripts/rw3_watch.py` | `out/rw3_watch.txt` | the Watch recordings' looped-wave images against their captions |
| `scripts/rw3_probe.mjs` | `out/rw3_probe_en.txt`, `out/rw3_probe_ru.txt` | what eight Explore frames print (readouts, the far plot's κ(0), the amplitude panel's lines) and which labels the view cuts, 1280×800 and 390×844 |
| `scripts/rw3_runs.py` | `out/rw3_runs.txt` | an independent reproduction of six built points (S1, a mask, two thick walls, «Slit width» a = 0.5 λ, «Window» V_B = 0.6 E₀); the time step halved (the mask also quartered); S1 through the world's own path |
| `scripts/rw3_hard.py` | `out/rw3_hard.txt` | the hard-wall record's 20 E₀ row reproduced, its time step halved |
| `scripts/rw3_mutants.py` | `out/rw3_mutants.txt` | 21 one-line mutants of a copy of the world against its fast tests |
| the world's `tests/r03_screens.mjs`, the framework's `tests/browser/demo_screens.mjs` | `out/r03_screens_{en,ru}.txt`, `out/demo_screens_{en,ru}.txt` | 1280×800 and 390×844: 44 of 44 and 44 of 44; 378 and 398 checks, all passed |
| — | `out/rw3_help.txt`, `out/sinha2015_eq.txt` | `--help` of the kept and the review's scripts (all exit 0); the bound's equation in arXiv:1412.2198 |

## Summary

| # | severity | where | finding |
|---|---|---|---|
| W3-1 | error | `view.js` `ampPlot`; `viz.py` `_meas`, `point_message`; the built test | far-field values below the point's threshold are shown: ε(0)÷\|A_ABC\|² (= κ_far(0, E)) in the amplitude panel of every frame, and the «Window» readout «looped pairs ÷ ε» in all 27 frames where κ_far(0) is hidden (e.g. 16.42); the README table prints one (2.11) |
| W3-2 | should-fix | README, drawer; `apparatus.near_field`/`far_field` | κ normalised by the triple pattern at x = 0 / θ = 0, called Sawant et al.'s (whose I_max is the central *maximum*); the centre is not the maximum at 34 of 52 points; «Window» (0.6 E₀, 2 λ): P_ABC(0) is 3.3 % of the maximum, so its κ_near −0.0483 is a ×30 false peak |
| W3-3 | should-fix | README EN/RU, caption | numbers that do not match the build: «46–180 times near and 80–110 times far» is 46–187 and 84–128 (and its plug ranges include the black wall); «S1: 5.37 λ» is 6.12 λ; the start «below 10⁻⁶» is 1.1–2.0×10⁻⁶ in «Slit width»; caption «±2e-07» vs 1.2×10⁻⁷; «13–15 for plugs» vs 12.71 |
| W3-4 | should-fix | `view.js` `ampPlot`; `r03_screens.mjs` | the decomposition of ε into its four groups is cut off («+ looped_pairs …») on every screen at 1280 and 390 px; the browser check passes truncated labels |
| W3-5 | should-fix | `viz.py` `CAPTIONS_LOOPED`, Watch «looped» | two captions state numbers the recording's own run never computes («eight»'s), one of them («about 7e-4») not what its images show (1–3×10⁻³); the masks' images clip at the scale's top unmarked |
| W3-6 | should-fix | `RES_FAR_SCREEN`, `r03_w_floor.py`, README | one floor point per screen does not bound it: the world's own rule gives «Window» 1.3/1.4×10⁻⁴ (uses 7.7/9.1×10⁻⁵; 8 shown readouts between) and «Wall» 1.1×10⁻⁴ (uses 5.7×10⁻⁵); the masks' grid term is ~260× the S1 number the rule adds |
| W3-7 | should-fix | `tests/test_r03_sorkin_plate_2d.py` | 18 of 21 one-line mutants pass the fast tests (normalisation point, masks' height, the other plug, the window's height, phases, the distance, the energy weights, checks that cannot fail …); after a rebuild the built tests pin only «Closing a slit»'s κ_near(0) and three caption numbers |
| W3-8 | nit | `apparatus.symmetry`, `static_checks` | the far-field symmetry check covers A↔C and ABC only; the start check sees only the ABC configuration's potential |
| W3-9 | nit | `_meas`, `looped_mask` preset | one κ(0) with two different ± on one screen; the masks' Watch world carries S1's thresholds |
| W3-10 | nit | `species.py`, README, `r03_w_repro.txt`, `APPROX` | the thin-slit bound is Eq. (16) in arXiv:1412.2198 (cited «Eq. 15») and holds for kw ≫ 1; the reproduction's kf_max offsets (8–9 %, the angle grid) unstated; «a/λ ≈ 0.5–2» vs «0.4–2.3» |
| W3-11 | nit | teaser, caption 4 of «eight», README | texts that say more than the run: «two orders of magnitude» without «1 λ from the plate»; «the floor this plate sets» for one κ(0) at 8 λ; «five sign changes» on ten sampled distances |
| W3-12 | nit | `view.js` `ampPlot` | the groups named by code identifiers («triple_cross», «looped_pairs») in the Russian interface too |
| W3-13 | nit | `viz.py` `_cost` | the cost guard's length estimate is 1.3–2.3× low for the ringing set-ups |
| W3-14 | nit | README hard-wall record | the time step is not varied there: at 20 E₀ halving it moves κ_near(0) by 2.2 % (this review); the 20 E₀ row has one grid |

**Counts: 1 error, 6 should-fix, 7 nits.**

**What was confirmed** [useful, reproduced]: S1's κ_near(0) = **−3.183964113×10⁻⁴** and κ_far(0, E₀) =
**−1.450790388×10⁻⁵** by this review's own route (its own current, line spectrum, far field and Sorkin analysis on the
world's bench; the build's −3.1839640×10⁻⁴ / −1.4507900×10⁻⁵, the README's −3.1839641×10⁻⁴ / −1.45079×10⁻⁵), and the
world's own path (`FamilySimulation`) gives the build's point message **bit for bit** (every array difference 0.0,
t_end 14.488929261, 0 checks failed); «Closing a slit», mask 1 λ before the 2.5 E₀ wall: κ_near(0) −7.717409683×10⁻⁴
(build −7.717410×10⁻⁴), κ_far(0, E₀) −3.362832699×10⁻² (−3.362833×10⁻²), |c_AB|/|c_A| 0.3020908 (0.30209; the caption's
0.302), the companion's ±4.099×10⁻⁴ (±4.1×10⁻⁴); four more points as built to ≤ 2.6×10⁻⁶ relative (`out/rw3_runs.txt`
§2–3). **The masks' time-step error is second order** (dt, dt/2, dt/4: the ratio of successive changes 4.00
[3.99–4.02], p = 2.00), so the floor's «4/3 × one halving» is exact there (5.382×10⁻⁴ against Richardson's limit,
4/3 × 4.039×10⁻⁴ = 5.385×10⁻⁴). All 470 cells of the README's result tables agree with the build in both languages.
The hard-wall record's 20 E₀ row is reproduced and its [weakens] reading survives the halved time step.

## Findings

### W3-1 [error] Far-field values below the point's threshold are shown: ε(0)÷|A_ABC|² in the amplitude panel, and the «Looped-pair terms ÷ ε» readout

**Where.** `web/view.js` `ampPlot` l. 473–476 (the label `q3`: «ε(0) = {e} = triple … + looped_pairs … (÷ |A_ABC|²)»,
from `meta.eps0[k]`); `viz.py` `point_message` l. 309 (`"eps0": eps0 / A0 ** 2`) and `FamilySimulation._meas` l. 848
(`"pairs": _r(lp / eps0, 4) if eps0 else None`); `test_built_atlases_show_no_far_field_value_below_the_screens_threshold`
(l. 321–347), which checks `kf0`, `kf_max` and `kint0` only.

**Evidence.** ε(0, E)÷|A_ABC(0, E)|² is κ_far(0, E) by definition (Sawant et al.'s normaliser at θ = 0): the build's
`eps0` equals its `kf0` to 5.0×10⁻⁶ relative at all 52 points and every axis energy. The README says «Far-field values
below a point's threshold read «< threshold»»; the far plot says «κ(0) below the resolution» and the readouts are
nulled — and the amplitude panel of the same frame prints the value. In a browser on the full build
(`out/rw3_probe_en.txt`, the same in Russian): «Closing a slit», reflecting 2.5 E₀, own plug, E₀: far plot «κ(0) below
the resolution», panel «ε(0) = −1.5·10⁻⁵ = …» (threshold 1.7×10⁻⁵); black wall, mask before, E₀: readout «below the
far field's resolution», panel «ε(0) = 0.0051» (threshold 5.4×10⁻³); «Wall» 2.5 E₀, 3.2 λ: «ε(0) = −8.3·10⁻⁶» (threshold
2.1×10⁻⁵); «Window» V_B = 4.5 E₀, 1 λ: «ε(0) = −6.8·10⁻⁵» (threshold 7.7×10⁻⁵). The quotient «Looped-pair terms ÷ ε
(θ = 0)» — one of the «Window» screen's four readouts — is shown in **all 27** frames of the build where κ_far(0) is
hidden, a resolved number over an unresolved one: 16.42 (V_B 2 E₀, 2 λ, 0.95 E₀), 10.47 (4.5 E₀, 2 λ, 1.15 E₀), −6.26
(0.6 E₀, 1 λ, 1.15 E₀), 2.114 (4.5 E₀, 1 λ, E₀; in the browser beside «κ(0) below the resolution»); the README's «Window»
table prints that 2.11 as a result («looped pairs ÷ ε (E₀)»). The same set-up (S1) reads ε(0) as resolved in Watch
(S1's threshold 1.3×10⁻⁵) and as hidden in Explore (the closure's 1.7×10⁻⁵).

**Fix.** `ampPlot`: «ε(0) below the far field's resolution» (the groups greyed or left out) where |eps0| < `res_far0`;
`_meas`: null `pairs` with the note where |kf0| < `res_far0`; the README's «Window» cell (4.5 E₀, 1 λ) «—»; extend the
built test to `pairs` and to `eps0` (the panel's source), and let `r03_screens.mjs` check the label `q3` against the
threshold.

### W3-2 [should-fix] κ is normalised by the triple pattern at x = 0 / θ = 0 and called Sawant et al.'s normalisation, whose I_max is the central maximum; at 34 of 52 points the centre is not the maximum, and «Window» (0.6 E₀, 2 λ)'s κ_near is a ×30 false peak

**Where.** README «What is measured» («κ(x) = ε(x)/P_ABC(0) (Sawant et al.'s normalisation …)»), the drawer's texts;
`apparatus.near_field`, `far_field` (`centre=bench.i0`, `centre=j0`); README «Window» table.

**Evidence.** Sawant et al. (arXiv:1308.2022v2, as quoted by R-E3): «δ = Imax, where Imax is the intensity at the
central maximum of the triple slit interference pattern», chosen to avoid «false peaks in the κ … due to the
denominator becoming very small». The build's own arrays (`out/rw3_blobs.txt`): on the screen P_ABC(0) is below the
pattern's largest value at 34 of 52 points (S1 0.78; every «Wall» point 0.31–0.89), below half of it at 9, and at
«Window» V_B = 0.6 E₀, width 2 λ it is **3.3 %** of it: that point's κ_near(0) = −0.0483 (max|κ_near| 0.0483) — five to
ten times every other window point, the largest κ_near of the screen in the README's table — is ε over a near-zero of
the triple pattern; over the pattern's maximum it would be ≈ 1.6×10⁻³, like its neighbours. In the far field
P_ABC(θ = 0) falls below half of the largest P_ABC over |θ| ≤ 30° at some axis energy at 3 points («Slit width»
a = 1.5 λ: 0.36; «Window» (1 E₀, 1 λ) 0.42, (1.5 E₀, 2 λ) 0.44). The arithmetic is as defined; the label and the
comparison between points mislead.

**Fix.** Say «normalised by the triple pattern at the centre (Sawant et al. use its central maximum; on this screen at
L = 8 λ the centre is 0.31–1.0 of the largest value)»; flag a point whose P_ABC(0) is below, e.g., half the largest
value, or show κ over max P_ABC beside it; mark «Window» (0.6 E₀, 2 λ)'s κ_near in the table.

### W3-3 [should-fix] README and caption numbers that do not match the build (both languages)

**Where / evidence** (`out/rw3_readme_numbers.txt` recomputes them from the build's messages).
(a) README «Closing a slit», first bullet: «46–180 times near and 80–110 times far». Pairing each reflecting wall's
masks with that wall's own plug, max|κ_near| is 46.0, 187.1, 59.0, 176.5 times and max|κ_far| (all E) 83.7, **128.0**,
108.3, 103.2 times: 46–187 and 84–128. The same sentence's «against 3.5–7.8×10⁻⁴ and 0.7–1.5×10⁻³ for plugs of the
wall's material» and «|c_AB|/|c_A| … against 1.2–3.2×10⁻³» include the **black** wall's plug (3.52×10⁻⁴, 7.03×10⁻⁴,
1.16×10⁻³) though the sentence begins «On the reflecting walls»; the reflecting walls' plugs give 4.65–7.76×10⁻⁴,
1.17–1.47×10⁻³, 2.4–3.2×10⁻³.
(b) README «The window and the packet»: «(`Grid.free_gaussian`; S1: 5.37 λ)» — the code takes S1's packet back
**6.12 λ** (`r03_w_repro.txt` `"back": 6.1177`; the build's `r03_start` note «taken back 6.12 λ»; by hand
z_w − (front − D) = −10.8 − (−2.05 − 14.87)).
(c) the same paragraph: «its amplitude on the plate and at the low face below 10⁻⁶ of its peak»: the build's
`r03_start` values are 1.1–2.0×10⁻⁶ at every «Slit width» point (σz = 0.6 λ: the rule's distance uses σz at the waist,
not the width at t = 0, 9 % larger there); the check's tolerance and the README's «Checks» say 10⁻⁵.
(d) Watch «eight», caption 4: «(the companion runs: ±2e-07)»; the recording's own `err_near0` is 1.22×10⁻⁷ (the README
table: ± 1.2×10⁻⁷; the plot: ± 1·10⁻⁷). The caption's number is hand-set (the test asserts only `err ≤ 2e-7`; κ itself
only to 5 %).
(e) README masks paragraph «their families end at t = 24–41 against 13–15 for plugs»: the black wall's plug ends at 12.71.

**Fix.** Correct the numbers in EN and RU; take the caption's κ and ± from the recording at build time (or state the ±
as a bound and pin κ tighter than 5 %); let the start rule use the width at t = 0, or state 10⁻⁵.

### W3-4 [should-fix] The decomposition of ε into its four groups is cut off on every screen at both sizes; the browser check passes a truncated label

**Where.** `web/view.js` `ampPlot` l. 475–476 (one line through `label`, which shrinks the font to 9 px and then cuts the
text with «…»); `tests/r03_screens.mjs` `labelsOk` (inside and apart only).

**Evidence.** `out/rw3_probe_en.txt` (the full build, the live `view.js`): at **1280×800** the line reads «ε(0) =
−1.5·10⁻⁵ = triple 1.2·10⁻¹⁰ + triple_cross 1.8·10⁻⁵ + looped_pairs …» at every probed point of every screen — the
value of `looped_pairs` (the group the README's «Window» bullet is about) and `pair_pairs` never appear; at 390×844 it
ends after «triple_…», and the quality line (q1) and the panel's title are cut too. README: «Every point shows: … the
connected amplitudes … with the closures' quality … and the decomposition of ε into its four groups»; design §3.6 «Where
κ comes from». `r03_screens.mjs` passed these frames (`out/r03_screens_en.txt`, `_ru.txt`: 44 of 44 each).

**Fix.** Two lines (the total; the four groups) or a small bar chart of the groups; let `r03_screens.mjs` fail on a
label that ends in «…» and carries numbers.

### W3-5 [should-fix] Watch «looped»: two captions state numbers its own run never computes, one of them not what its images show

**Where.** `viz.py` `CAPTIONS_LOOPED` (caption 2 at 6 s, caption 4 at 32 s), the recording's script (the masks' world
from 12 s), `test_built_recording_captions` l. 390–402.

**Evidence.** In «looped» the plugs' world is replaced at 12 s (world time 7.2) before its end, so it has no result (the
recording's only `r03_result` is the masks'); the test takes «the plugs' numbers» from the other recording, «eight».
Caption 4 («… against 2.4e-03 for the plugs») and caption 2 («the looped waves stay about 7e-04 of the triple wave»)
are «eight»'s far-field |c_AB|/|c_A| and |c_AB|/|A_ABC| at θ = 0, E₀ — not this run's (AGENTS.md §1: «все визуализации
должны отображать результат из расчетов текущего запуска»). Caption 2 is shown over time-domain images which at that
moment (world time 3.6–7.2) show |c_AB| at most 1.0–3.2×10⁻³ of the triple wave's peak, its median over the lit region
1×10⁻⁵ … 1×10⁻³ (`out/rw3_watch.txt`): «about 7e-4» is neither. From world time ≈ 8 the masks' looped wave exceeds the
triple wave's current peak and the colour scale («10⁻⁶ … 1») clips without a mark.

**Fix.** Let the plugs' world reach its end (or show «eight»'s result labelled as such); phrase caption 2 by what is
drawn or move its number to the result panel; mark the colour bar «≥ 1» or scale to the larger wave.

### W3-6 [should-fix] One floor point per screen does not bound the screen: by the world's own rule «Window» needs 1.3×10⁻⁴ / 1.4×10⁻⁴ and «Wall» 1.1×10⁻⁴ over |θ| ≤ 30°; the masks' grid term is ~260× the S1 number the rule adds

**Where.** `viz.py` `RES_FAR_SCREEN` (l. 956–967) and its comment; `r03_w_floor.py` `POINTS` (one point per screen); README
«The far field's resolution».

**Evidence** (`out/rw3_runs.txt` §4: the time step halved to the same end; the rest of the rule from `r03_w_floor.txt`
for the screen's point, rounded up to two digits as the floor does):

| screen, point (why) | Δκ_far, E₀dt 0.1 → 0.05: θ = 0 / \|θ\| ≤ 30° | the rule's thresholds | the screen's |
|---|---|---|---|
| «Window», V_B = 0.6 E₀, 1 λ (largest far-field κ of the screen, 8.8×10⁻³; floor point V_B = 1 E₀, 2 λ: 6.1×10⁻³) | 8.3×10⁻⁶ / 8.3×10⁻⁶ | **1.3×10⁻⁴ / 1.4×10⁻⁴** | 7.7×10⁻⁵ / 9.1×10⁻⁵ |
| «Wall», 2.5 E₀, 3.2 λ (rings to t = 35.7; floor point 5 E₀, 3.2 λ, t = 14.7) | 4.5×10⁻⁷ / 6.5×10⁻⁶ | 1.3×10⁻⁵ / **1.1×10⁻⁴** | 2.1×10⁻⁵ / 5.7×10⁻⁵ |
| «Wall», 1.5 E₀, 3.2 λ (rings to t = 35.2) | 4.0×10⁻⁷ / 4.2×10⁻⁶ | 1.3×10⁻⁵ / 7.5×10⁻⁵ | 2.1×10⁻⁵ / 5.7×10⁻⁵ |
| «Slit width», a = 0.5 λ (largest far-field κ, 6.8×10⁻³; floor point a = 2 λ) | 2.4×10⁻⁶ / 2.4×10⁻⁶ | 4.1×10⁻⁵ / 5.7×10⁻⁵ | 9.7×10⁻⁵ / 1.1×10⁻⁴ (covers) |

With «Window»'s thresholds by the rule, **8 of the screen's 147 κ_far(0, E) readouts** are shown below them
(1.05–1.29×10⁻⁴; e.g. V_B 4.5 E₀, 1 λ, 1.05 E₀: −1.29×10⁻⁴; V_B 2 E₀, 2 λ, 0.9 E₀: 1.14×10⁻⁴, seen in the browser). In
«Wall» no readout falls in the gap, but the κ(θ) plot's shaded band and the κ_far(0, E) plot's dashed line are drawn at
5.7×10⁻⁵ where the rule needs 1.1×10⁻⁴. The time-step change is 3×10⁻⁴ … 7×10⁻³ of the point's own largest far-field κ
(the floor's eleven points and these four), so a screen's largest-κ and longest-ringing points set its threshold.
The masks: the 4/3 is right there (the order, above), but the terms the floor did not vary are S1's absolute numbers
(6×10⁻⁷, 1.7×10⁻⁶), measured where κ is 100 times smaller. For the mask before the 2.5 E₀ wall the companion's far-field
difference (1.6×10⁻³) minus four times the time-step error (Richardson from dt/2, dt/4) leaves **6.9×10⁻⁵** for the grid
(1.2 h against h: §4b), against S1's 2.6×10⁻⁷ in the rule; with it the threshold would be 6.1×10⁻³, not 5.4 / 5.5×10⁻³
(no reflecting mask's readout falls between; the estimate is of the
grid's share between h and 1.2 h, so it bounds the error at h only to within its unknown order). Set by assumption, not measured: the other plug on the 5 E₀ and the black
wall (S1's thresholds × 2), the black wall's mask behind (the reflecting walls').

**Fix.** Measure each screen's threshold at its largest-κ point and its longest-ringing point (in «Closing a slit» each
closure on each wall) and take the largest; vary the grid (and the line's span) where κ is large instead of adding S1's
numbers; rebuild «Window» (8 readouts become «< threshold») and «Wall» (its shading).

### W3-7 [should-fix] The tests do not pin what the world shows: 18 of 21 one-line mutants pass the fast tests

**Where.** `tests/test_r03_sorkin_plate_2d.py`.

**Evidence** (`out/rw3_mutants.txt`; each mutant a copy of the world with one replacement, the copy's fast tests in
their own pytest; the unmutated copy: 22 passed, 11 skipped). **Caught (3):** the window's faces back to the quadratic
ones (M14: `line.face_reflects`), the packet started overlapping the plate (M19: `r03_start`), a plug missing in slit C
(M21: the potentials test). **Survive (18):** the far field's κ normalised at θ = 2° (M1) or the screen's at x = 1 λ
(M2); the mirror-symmetry check that cannot fail (M3); κ_far(0) shown down to a hundredth of the threshold (M4); masks
of half the wall's height (M5); the absorbing plug ten times weaker (M6); the stationary images at −E (M7); the
energy-integrated far field without its energy weights (M8); κ against the distance propagated λ/2 too far (M9); a
leftover check that cannot fail (M10); the common end at the slowest run's time (M11); the window at half its height
(M12); the companion's error at x = 0 set to zero (M13); the light sheet's line inside the sheet's tail (M15; a build
would refuse it); the connected amplitudes divided by |A_ABC|² (M16); the κ_far(0, E) curve and the faces' check over
0.95–1.05 only (M17); the largest |κ_far| over 60° instead of 30° (M18); the companion's 5 % target a 500 % one (M20).
The fast tests check the apparatus's geometry, the null test, that a tiny family's checks pass and that the run in time
equals the family — the latter two ways through the same analysis code, so a mutant of `analyse` moves both. With
`LFVIZ_R03_ATLAS` after a rebuild, only «Closing a slit»'s κ_near(0) (12 numbers, 2×10⁻³), three caption numbers and the
threshold nulling are compared: M2, M5, M6 (κ_near(0) of «Closing a slit»), M4 (the nulling) and M15 (a refused
point) would then be caught, M1, M3, M7–M13, M16–M18, M20 not (no far-field number,
no other screen's number, no image, no distance, no Watch error is pinned; M13 passes `err ≤ 2e-7`, M16 cancels in the
caption's ratio).

**Fix.** Fast: pin the tiny family's numbers (κ_near(0), κ_far(0, E₀), max|κ_far|, |c_T|, `kint0`, κ at two distances,
the images' extremes) with tolerances from their measured spread; give the analysis one independent check (e.g. the
far field's κ at θ = 0 equals ε/|A_ABC|² from the raw line spectra by a few lines in the test; the distance route at the
screen's own L against the time-domain κ — today an «info» check — as a test with a bound); make the checks that cannot
fail (M3, M10, M20) testable by a negative case. Built: compare every README table (the review's
`rw3_readme_numbers.py` does it in seconds) and the Watch result's ±.

### W3-8 [nit] Two checks cover less than they say

`apparatus.symmetry` (l. 694–705) checks the far field for A↔C and ABC only, while its label and the README say
«P_A(x) = P_C(−x), P_AB(x) = P_BC(−x), ABC, B, AC and 0 symmetric … near and far» — add AB↔BC, B, AC, 0 to the far part.
`static_checks`' `r03_start` measures the packet against the ABC configuration's potential, so a front mask (the nearest
object to the packet, in the closed configurations only) is not in it; the geometry's rule does include it — measure
over the union of the eight configurations.

### W3-9 [nit] One κ(0) with two ±; the masks' Watch world with S1's thresholds

The readout «κ on the screen at x = 0» carries ± `err_near_max` (S1: ± 0.0000018), the plot's κ(0) label ± `err_near0`
(± 1·10⁻⁷) — give the readout the error at x = 0 or say that it is the largest over |x| ≤ d + a. The preset `looped_mask`
leaves `res_far0`, `res_far` at S1's 1.3×10⁻⁵ / 5.7×10⁻⁵ in a masks' world measured at 5.4×10⁻³ / 5.5×10⁻³ (its
`r03_result` carries them); nothing there shows the masks' far field but the panel's ε(0) (W3-1), so only the metadata
is wrong.

### W3-10 [nit] Citations and records

(a) `engine/species.py` and the README cite Sinha, Vijay & Sinha 2015 «Eq. 15» for 0.03 λ^{3/2}/(√d a): arXiv:1412.2198
numbers it **(16)** (κ(θ) is (14), f(d, w, θ) (15)); the journal's text in the design's copy refers to eqn. (13), (14)
the same way (`out/sinha2015_eq.txt`). The paper derives it «in the regime kw ≫ 1, d ≫ w»; «Slit width» compares at
kw = 2π a/λ_E = 2.6–14 — say so where the ratio is shown. (b) `r03_w_repro.txt` prints kf_max 1.64–1.76×10⁻⁵ (8–9 %)
from its sources for proto/G0/B5 (the world's 0.5° angle grid against F3's 1°, `r03_floor_bench.py` l. 299); the README's
«Reproduced» table leaves the column out without a word. (c) `APPROX` «this world computes a/λ ≈ 0.5–2», the README
«a/λ ≈ 0.4–2.3» (that is a/λ_E).

### W3-11 [nit] Texts that say more than the run

The teaser «close a slit with a mask instead of a plug and … κ grows by two orders of magnitude» lacks «1 λ from the
plate» and holds for the reflecting walls only (black wall: 16–18 times); the README nowhere says that real masks sit
10³–10⁶ λ from the plate (design §3.3), so the result does not transfer to them. Caption 4 of «eight» calls κ(0) at
L = 8 λ «the floor this plate sets for a test of the Born rule», while the README's own distance table gives the same
plate's κ(0) from 4×10⁻⁵ to 1.5×10⁻³ with L — «at the centre of a screen 8 λ behind the plate». «κ(0) changes sign five
times between 3 and 64 λ» is counted on the ten computed distances.

### W3-12 [nit] Code identifiers in the interface

The amplitude panel names the groups «triple», «triple_cross», «looped_pairs», «pair_pairs» in English and in Russian
(`out/rw3_probe_ru.txt`: «ε(0) = −1,5·10⁻⁵ = triple … + triple_cross …»); the README calls them «looped pairs» etc. Words
of the interface's language (AGENTS.md §3 rule 13).

### W3-13 [nit] The cost guard underestimates the ringing set-ups

`_cost` (the refusal above `COST_LIMIT`, 3 h of one processor) takes a family's length as 1.6 × `t_end_estimate` (the
mask before the 2.5 E₀ wall: 18.1 mλ²/ħ); the reflecting masks' families end at 24–41 and the thick walls' at 35: low by
1.3–2.3× exactly for the heaviest set-ups, and a ringing set-up a user may choose (thicker masks, wider gaps, w up to
6 λ) can pass the guard and run several times its limit.

### W3-14 [nit] The hard-wall record does not vary the time step

`r03_w_hardwall.txt` varies the grid for 5 and 10 E₀ only and the time step nowhere; the README quotes κ to four digits
and «λ/12 against λ/16 … κ_near(0) within 7×10⁻¹¹». At 20 E₀ (λ/16, one grid) this review halved E₀dt
(`out/rw3_hard.txt`): κ_near(0) −5.5950×10⁻⁴ → −5.7187×10⁻⁴ (2.2 %), max|κ_near| 0.09 %, κ_far(0, E₀) 1.6 %; the
reading «κ does not settle by 20 E₀» stands [useful], but the table should carry the time step's share.

## Checked and found correct [useful]

* **The reproductions** (`out/rw3_runs.txt`): the bench's potentials, absorbers, waist and take-back distance equal
  this review's own construction from the README's definitions (≤ 1.4×10⁻¹⁵ E₀; exactly for the rest) at six points;
  S1, the mask before the 2.5 E₀ wall, «Wall» 2.5 E₀ and 1.5 E₀ at 3.2 λ, «Slit width» a = 0.5 λ, «Window» 0.6 E₀ at 1 λ
  by the review's own route agree with the build's messages to their 7 digits (κ ≤ 7×10⁻⁷ relative; two far-field
  maxima of the 2.5 E₀, 3.2 λ wall 1×10⁻⁶ and 2.6×10⁻⁶ — the build prints its end to six digits, so a run here may have
  one step more; the connected amplitudes and the quality to their 5 digits; the 41-energy κ_far(0, E) curves
  ≤ 5×10⁻⁹ absolute); the companion's errors
  (S1 1.224×10⁻⁷ / 1.766×10⁻⁶, the mask 4.099×10⁻⁴, the far field per energy) to every printed digit; S1 through
  `FamilySimulation` bit for bit. The `r03_w_floor.txt` halving for the mask (4.04×10⁻⁴; κ_near(0) 1.03×10⁻⁴) reproduced
  at a fixed end (4.039×10⁻⁴, 1.027×10⁻⁴); the masks' error is second order (ratio 4.00, p = 2.00), κ_near(0)'s
  Richardson limit −6.35×10⁻⁴ against −7.72×10⁻⁴ at E₀dt = 0.1 — inside the companion's ±4.1×10⁻⁴, so «the companion
  bounds the error from above» holds for the masks.
* **Every number of the README's five result tables, in both languages** (`out/rw3_readme_numbers.txt`): «Closing a slit»
  (12 × 10 cells), «Wall» (12 × 10), «Slit width» (7 × 9, with the energy of the largest far-field κ, the thin-slit ratio's
  range and its count of energies), «Window in a light sheet» (21 × 7), κ against the distance (2 × 10): **470 cells per
  language, 0 disagreements**; every «< x» cell is below its point's threshold and x is that threshold. The bullets'
  other numbers recomputed and right: the plug's material (−2.76 vs −3.18×10⁻⁴, −2.47 vs −5.14×10⁻⁴, −1.31×10⁻⁴ →
  +1.39×10⁻³, 7.0×10⁻⁴ → 4.7×10⁻³), the black wall's masks 16–18×, the leaks 0.38–0.57 / 0.35, |c_AB|/|c_A| 0.18–0.30,
  «Wall» 0.91–0.96, 1.11–1.17, 1.31–1.34, 1.47×10⁻³ and ≤ 7 % (6.3 %), «Window» 200×/1900× and 5×/12×, 8.9×10⁻³,
  51–98 %, −0.86 … 4.6, D-R03's T1 table to two digits, S1's κ_far(0, E) −1.17×10⁻³ … +7.3×10⁻⁴, the black wall's masks
  hidden at 4 of 7 energies (W3-3 lists the ones that are not right).
* **The floor table and the screens' thresholds** against `r03_w_floor.txt`: every row of the README's table is that
  output's; the rule 10 × (4/3 Δdt + Δfaces + 6×10⁻⁷ / 1.7×10⁻⁶), at least 1.3×10⁻⁵ / 5.7×10⁻⁵, rounded up to two digits,
  reproduces every threshold (e.g. the mask before the 2.5 E₀ wall: 10 × (4/3 × 4.04×10⁻⁴ + 3.69×10⁻⁷ + 1.7×10⁻⁶) =
  5.41×10⁻³ → 5.5×10⁻³); `RES_FAR_SCREEN` takes the largest over the measured points as stated, and the build's points
  carry it (the built test re-run on the build: passes).
* **`r03_w_t1conv.txt`, `r03_w_hardwall.txt`** against the README (T1: ≤ 3.4×10⁻⁵ relative and ≤ 1.4×10⁻⁶ at λ/14,
  ≤ 1.5×10⁻³ relative and ≤ 7.6×10⁻⁶ at half the step; the hard-wall table's 12 numbers, λ/12 vs λ/16 within 7×10⁻¹¹,
  7×10⁻⁶, 7×10⁻⁸, the ratio 2.7) and the 20 E₀ row reproduced by this review (κ_near(0) −5.595039×10⁻⁴ against the
  record's −5.59504×10⁻⁴; max|κ_near| 2.80306×10⁻³; κ_far to its 5 digits). `r03_w_repro.txt` against the README's
  «Reproduced» table (but W3-10 (b)).
* **The species table** against D-R03's `species_floor.txt` (a/λ, d/a, w/a; the bound's 3.3×10⁻⁷, 9.5×10⁻⁹, 1.7×10⁻⁸,
  7.8×10⁻⁹, 7.3×10⁻⁵ recomputed); the quotation «In all examples we have numerically verified that this is a strict
  upper bound» is in arXiv:1412.2198 and in the design's journal copy.
* **The design's §3.4 (3) is not copied**: the README's idealisations and `APPROX` give the corrected sentence (a
  background of at most two apertures cancels in ε; R-E3, E3-6).
* **The apparatus as the README states it**: plugs, the other plug (W 2 E₀ / V 2.5 E₀), masks (1 λ thick, 0.5 λ wider,
  1 λ from the faces), the window lowered to V_B, the light sheet's line at 3.8 w + 0.5 λ, the faces 4 E₀ (s/8)⁴ over
  8 λ, the sides 2 E₀ (s/6)², the waist −(4.5σz + w/2 + 1); the line refused inside a back mask (the world's test).
* **The checks of the build**: every point and both recordings end with every check ✓ (93 + 87 + 50 + 150 and 20 + 22);
  over the 52 points the leftovers ≤ 5.4×10⁻¹⁰ against limits ≥ 2.07×10⁻⁹, norm + absorbed − 1 ≤ 6.2×10⁻¹³, symmetry
  ≤ 1.6×10⁻¹³, the decomposition's identity ≤ 3.4×10⁻¹⁶, the grid rule's ratio ≤ 0.96 (5 E₀ at λ/8); the screen by the
  second route (Parseval from the line) within 4.4×10⁻⁵ of the time-domain κ (≤ 5×10⁻⁴ of the point's max|κ_near|, but
  1.2 % at «Slit width» a = 2 λ).
* **Costs**: the index gives 3.98 MB (0.71 + 1.43 + 0.39 + 0.32 + 0.38 + 0.75 MB), 54 785 s = 15.2 h of CPU, the largest
  point 52.6 kB, as the README says.
* **The view and the player** (both browser checks, EN and RU, 1280×800 and 390×844): `r03_screens.mjs` 44 of 44 per
  language (every Watch caption, every Explore point at three energies: labels inside and apart, readouts, no
  horizontal scroll, no page error), `demo_screens.mjs` 378 (EN) and 398 (RU) checks, all passed; the drawing reads
  only the run's messages (no constant of physics in `view.js`); the shaded bands use the point's own thresholds.
* **Texts**: the two SPDX lines in every `.py`, `.js`, `.mjs` of the world and in the three `r03_w_*.py`; all scripts
  answer `--help`; no temporary-folder or private host path in the world or the kept files; «the owner», no gendered pronoun; the
  Russian README has the same tables and statements; the Russian msgids read for the teaser, the captions, the drawer
  and the approximations say what the English say.

## Cost (item 7: savings that do not change content)

The build's 15.2 CPU-h are dominated by «Closing a slit» (18 802 s: the reflecting masks with their companions,
t_end 24–41), «Window» (16 072 s, 21 points) and «Wall» (13 157 s; the thick low walls ring to t ≈ 35). Without
changing what is shown: (a) the preset `looped` runs the plugs' companion family (8 runs) although that world is
replaced at world time 7.2 and never shows a result — `companion: False` there (the recording's key changes, its
content does not); (b) S1's family is computed three times with identical results (Watch «eight», «Closing a slit»
reflecting 2.5 E₀ own plug, «Wall» 2.5 E₀ / 1.6 λ: the two points' messages are equal) — a framework cache of identical
set-ups would save one to two S1 families (~10–20 min of one processor; small); (c) the atlases ran one after the other
over 9 processes, so «Slit width» (7 points) and the tails of the others left processes idle: the integrator's split of
the record job per atlas removes that.

## Not checked

* A GPU (all runs on CPUs); the framework's tests that touch r03 (`test_site_registry`, `test_i18n`, `test_restore`, …).
* The Russian README read line by line in full (its tables are checked cell by cell, its key paragraphs and the
  msgids named above read).
* The journals' typeset equation numbers (Sci. Rep.'s page needs a login; the design's copy of its text has no
  equations).
* The line's span and the faces at the masks (only the grid's share was estimated, W3-6); the hard wall's grid at 20 E₀.
