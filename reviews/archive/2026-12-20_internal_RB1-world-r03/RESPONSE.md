# Response to review R-W3 (RB1 build): R03's world `r03_sorkin_plate_2d` and its kept computations

**Processed 2026-12-20/21** by step PW3, a subagent that wrote neither the review nor the world (`../../../AGENTS.md`
§3 rule 6; `../../README.md` «Rules for responding»). Every finding was checked against the code, the build and the
sources before it was decided; the processing's checks (scripts and outputs) are in `response_checks/`. The review's
text and scripts are unchanged (the move to `archive/` broke no path in them). The world was rebuilt privately after the
fixes: 2026-12-21, in CI's parts (`site/part.py`, `site/merge.py`), code hash 8bc681a04816, 4.37 MB, 2.34 h of wall,
25.3 h summed over the processes, every one of the 52 points built and every check ✓. It is the content build of the
final code apart from `web/view.js`: after it, `demo_screens.mjs`'s D12 found the phone's «Slit width» control 8 px
under the time bar (the readouts' two-line notes «below the far field's resolution» made their block taller), and the
phone's canvas went from 480 to 464 px — a drawing change, which changes only the code hash, i.e. the keys (a comment
of `viz.py` was rewrapped too; the final code hash is 889ab43138c6; the engine is the build's). On the
integrator's decision the world was not rebuilt for it: the final `view.js` was checked on this build's data with its
key pinned (a copy of the tree, `lay2/` in the processing's notes, as step W3 did), and CI records r03 with the final
hash and runs its built tests on those records (the binding check). Every number below is from this rebuild unless
said otherwise, and every result stays a hypothesis until reproduced (rule 11).

## Summary

| # | severity | decision | the change (files) | verified |
|---|---|---|---|---|
| W3-1 | error | fixed | `viz.py` `far0_values` (the message and the readouts carry nulls below the thresholds), `view.js` (no value printed below; the bars' band), `tests/r03_tables.py` («< x» in the READMEs' tables) | fast `test_nothing_below_a_threshold_is_a_value`; built `_no_value_below` on every point, frame and Watch result; `r03_screens.mjs` `L.shown` |
| W3-2 | should-fix | fixed (engine + world) | `core.quantum.sorkin.central_maximum`, `kappa_sawant`/`analyse(peak=…)`; `apparatus.py` `peak=True` everywhere; README definition with the quotation | `test_sorkin` (+1 test), engine suite; the rebuild: 5 dark centres over their flanking peaks |
| W3-3 | should-fix | fixed | README tables generated from the build; bullets recomputed; caption ±; start statement | `test_built_readme_tables_are_the_builds` (EN, RU, row by row); `response_checks/pw3_bullets.txt` |
| W3-4 | should-fix | fixed | `view.js` wrapped lines, the amplitudes' panel across a phone's canvas, a short far-plot title on narrow panels, the phone's canvas 464 px; `r03_screens.mjs` fails on a cut label with a digit | `r03_screens.mjs` 44/44 EN and RU, `demo_screens.mjs` all passed (final view) |
| W3-5 | should-fix | fixed | `viz.py` the «looped» script (the plugs' world to its result), captions 2 and 4; `view.js` colour bar «≤ 10⁻⁶ … ≥ 1» | built `test_built_recording_captions` (two results in «looped») |
| W3-6 | should-fix | fixed by measurement | new `r03_w_floor2.py` + `.txt` (22 points, dt, faces, grid, taper; groups and amplitudes); `RES_FAR_SCREEN` | the kept output; README table; the review's overlapping numbers reproduced |
| W3-7 | should-fix | fixed | 14 new fast tests (22 → 36, the pins among them), the built tests rewritten (+1) | the review's mutants re-aimed: 21 of 21 caught |
| W3-8 | nit | fixed | `apparatus.symmetry` every pair far; `r03_start` over the eight configurations | `test_the_mirror_check_sees_a_broken_mirror`; rebuild checks |
| W3-9 | nit | fixed | measurable `kn0_err`; presets `looped_mask`, `black` with their screens' thresholds | built tests |
| W3-10 | nit | fixed | `species.py`, READMEs: Eq. (16), its regime; repro offsets stated; `APPROX` a/λ | the review's `out/sinha2015_eq.txt` read; `r03_w_repro.txt` |
| W3-11 | nit | fixed | teaser, caption 4 of «eight», README (real masks 10³–10⁶ λ; «between the ten computed distances») | design §3.3 line 667 read |
| W3-12 | nit | fixed | `view.js` the groups in words of the interface's language | browser checks, RU catalogue |
| W3-13 | nit | fixed | `viz.py` `LENGTH_FACTOR` 4.7 (from the 52 built points) | `response_checks/pw3_tend.txt`, `pw3_cost.txt` |
| W3-14 | nit | fixed | README hard-wall paragraph (EN, RU) | the review's `rw3_hard.py` rerun: every digit the same |

### W3-1 [error] Far-field values below the point's threshold are shown — fixed

Checked: in the reviewed build `eps0` (ε(0)/|A_ABC|² at θ = 0) equals `kf0` per point and energy (it is κ_far(0, E)
by definition), and `view.js` printed it (and the four groups) unconditionally; `_meas` printed `pairs` = looped
pairs ÷ ε whatever ε's size; the README's «Window» table printed 2.11 at V_B = 4.5 E₀, 1 λ, E₀ where κ_far(0) was
hidden. The review's reading is right.

The fix puts the rule in the run's message, not in the drawing: `viz.far0_values` (one function for the message and
the readouts) makes every far-field quantity at θ = 0 null below the point's `res_far0` — κ_far(0, E), ε(0) and each of
its four groups (÷ |A_ABC|²), the energy-integrated κ_far(0), the connected amplitudes |c_T| / |A_ABC| (the bars), every
quality ratio whose numerator is null (leak, scattering, |c_ABC|/|c_A|, |c_B|/|c_A|), the looped pairs' share unless
both its terms clear it — and the largest |κ_far| and its ratio to the thin-slit bound below `res_far`.
`point_message` carries these nulls (the curves it plots, κ_far(θ), κ_far(0, E) and the distance curve, stay arrays
drawn over the thresholds' shaded bands); `_meas` nulls the readouts with the note «below the far field's
resolution»; `view.js` prints «ε(0) ÷ |A_ABC|²: below the far field's resolution (< r)», «< r» for a group, «not
resolved» for a ratio, draws no bar below `res_far0` and shades that band; the README tables print «< x» (the
threshold, or for a ratio the threshold over |c_A| / |A_ABC|, rounded up).

The amplitudes' threshold: `r03_w_floor2.py` measures each amplitude's own change too; at its 22 points every
amplitude shown above `res_far0` is at least 2.3 times ten times its own measured change (the largest change of any
amplitude is the big single-slit amplitudes' common change from the taper, which cancels in κ and in the ratios).

Verified: fast `test_nothing_below_a_threshold_is_a_value` (thresholds between the tiny family's own values: every
quantity is a value exactly where it clears its threshold, message and readouts), built
`test_built_atlases_show_no_far_field_value_below_the_screens_threshold` and `test_built_recording_captions`
(`_no_value_below`: every κ_far(0), ε(0), group, amplitude, ratio, κ_int(0) of every point's message, every frame's
readouts with their notes, both Watch results) — 11 built tests passed on the rebuild; `r03_screens.mjs` now fails when the view reports a
printed value below its threshold (`L.shown`) — passed at 1280 and 390 px, EN and RU. The «Window» cell (4.5 E₀, 1 λ) now reads «—»; in the
rebuild the plugs' |c_ABC|/|c_A| and the 5 E₀ plug's leak read «< x» too (their amplitudes are below 1.7×10⁻⁵ of
|A_ABC|).

### W3-2 [should-fix] κ normalised at x = 0 / θ = 0 and called Sawant et al.'s — fixed in the engine and the world

Source checked (step E3's download of arXiv:1308.2022v2, its extracted text, lines 117–123 and 274, 335–338):
«We use a somewhat different normalization, δ = Imax, where Imax is the intensity at the central maximum of the triple
slit interference pattern to avoid this problem», and later «the normalization δ is given by δ = |K_ABC(0)|², where
|K_ABC(0)|² is the value of |K_ABC|² at the central maximum»; their Fig. 3 plots I_n = |K_ABC(y)|²/|K_ABC(0)|². So I_max is
the peak of the central fringe — which their symmetric thin-slit pattern has at the detector position 0 — not the
pattern's largest value, and not the value at 0 when 0 is not a maximum (the «false peaks» they meant to avoid).

The reviewed build's arrays (`response_checks/pw3_centre.py`, `.txt`): in the far field θ = 0 is a local maximum of
the triple pattern at every axis energy of all 52 points (so κ_far there was already Sawant et al.'s); on the screen
(L = 8 λ, a Fresnel screen) x = 0 is a local maximum at 47 points and a local minimum at 5 — the four 3.2 λ walls and
the window V_B = 0.6 E₀, 2 λ (P_ABC(0) 3.3 % of the peak: κ_near(0) −4.83×10⁻² there was a false peak; over the central
fringe's peak it is −1.59×10⁻³).

Engine (allowed by the brief; every world is re-keyed by this push): `core.quantum.sorkin.central_maximum(p_abc, centre)`
climbs from the centre to the central fringe's peak, row by row (the centre itself where no neighbour exceeds it; of a
dark centre the larger of the two flanking peaks, the lower index on a tie); `kappa_sawant(P, centre, floor, peak=False)`
and `analyse(..., peak=False)`: with `peak=True` the normaliser is that peak; `analyse` returns `norm_index`. Default
behaviour unchanged. No new message (the refusals reuse three existing texts: no `codes.py`, FROZEN or locale change).
Tests: `lfphys/tests/test_sorkin.py::test_the_central_maximum_is_the_central_fringes_peak` (bright and dark centres,
a brighter outer fringe that must not be taken, a plateau, a slope, rows, κ of a bright row bit for bit, a dark row's κ
smaller than the false peak, `norm_index`, refusals). `test_sorkin.py` + `test_codes.py`: 42 passed; the whole
`lfphys/tests` (on the rebuild's snapshot, whose engine is the live one): 3886 passed, 23 skipped, 4 warnings (the
pre-existing ones of `test_circuit_devices`, scipy and `test_kerr_newman`), 41 min, exit 0 (P-E3's run: 3885).

World: every Sawant κ uses `peak=True` (screen, far field per energy, energy-integrated far field, every distance of the
distance curve, the companion's); the message carries where the normaliser is (`norm`: x, its share of the screen's
largest value, per energy θ and share); the view's legend says «κ(x) = ε(x) / P_ABC(±x)» at a dark centre; the README
states the definition with the quotation, the [error in earlier] and the share; the tables have a column «I_max at x».
Results on the rebuild: the far field unchanged (θ = 0 is the central maximum everywhere; S1's κ_far(0, E₀)
−1.450841×10⁻⁵ as before); on the screen 47 points unchanged and the 5 dark ones over the flanking peaks — the 3.2 λ
walls κ_near(0) −1.6×10⁻⁴, −1.7×10⁻⁴, −1.2×10⁻⁴, −1.2×10⁻⁴ (were −3.8, −4.5, −3.6, −3.8×10⁻⁴), the window 0.6 E₀,
2 λ −1.6×10⁻³ and max|κ_near| 1.6×10⁻³ (were −4.8×10⁻² and 4.8×10⁻²); the distance curve at L = 3.25 and 6 λ (κ(0)
3.4×10⁻⁵ and 2.1×10⁻⁴, were 4.1×10⁻⁵ and 9.5×10⁻⁴). The central maximum is 0.32–0.96 of the screen's largest value at
29 points and 0.36–1 of the far field's over |θ| ≤ 30° (stated in the README).

### W3-3 [should-fix] README and caption numbers that do not match the build — fixed

Checked against the reviewed build (the review's `out/rw3_readme_numbers.txt` and the build's messages): (a) the
mask/plug ratios 46–187 near and 84–128 far, and the plug ranges included the black wall; (b) S1's packet is taken
back 6.12 λ (`r03_w_repro.txt` `"back": 6.1177`), not 5.37; (c) the start's amplitude 1.1–2.0×10⁻⁶ in «Slit width»;
(d) the caption's «±2e-07» against `err_near0` 1.22×10⁻⁷; (e) the black wall's plug ends at 12.71. All five right.

Fixes: the README's five result tables are now generated from the build (`tests/r03_tables.py`) and checked row by
row by the built test `test_built_readme_tables_are_the_builds` (EN and RU); the bullets' numbers recomputed from the
rebuild by `response_checks/pw3_bullets.py` (`pw3_bullets.txt`: masks against their own wall's plug 46–187 near and
84–128 far, the reflecting walls' plugs 4.65–7.76×10⁻⁴ / 1.17–1.47×10⁻³ / 2.4–3.2×10⁻³); (b) «S1: 6.12 λ»; (c) the README states the rule as the code
applies it (the waist's widths) and the measured start amplitude (1.1–2.0×10⁻⁶ for the short packet, below 10⁻⁶ elsewhere), the check's 10⁻⁵ and F3's ≤ 4×10⁻⁸ effect
of the start's distance — the start rule itself is unchanged (it does not move S1's numbers); (d) caption 4 of «eight»
prints κ to four digits and ± to two (`{k:.4g}`, `{e:.2g}`: −3.184×10⁻⁴ ± 1.2×10⁻⁷), and the built test pins κ to
2×10⁻⁴ relative and ± to 5 % of the recording's own `err_near0`; (e) «t = 24–41 against 12.7–14.5 for plugs».

### W3-4 [should-fix] The decomposition of ε cut off on every screen — fixed

`view.js`: `wrapLines`/`wrapLabel` break a long line at « · », then at spaces (nothing is cut); the amplitude panel
prints the quality in two lines, ε(0) in one and its four groups in two, all whole, and lays the bars out in what is
left; on a phone (390 px) the panel spans the canvas (rows: screen | far field, the κ_far(0, E) curve | the distance,
the amplitudes), and the far plot's title names only E and a/λ_E on a narrow panel (its Russian full title was cut too).
`r03_screens.mjs` fails on any label that ends in «…» and carries a digit. Verified: on the reviewed build's data with
the new view (`response_checks/r03_screens_oldbuild_newview_*.txt`) and on the rebuild (`r03_screens.mjs` 44 of 44 per language; `demo_screens.mjs` all passed with the final view, whose
phone canvas is 464 px: with 480 its D12 found the «Slit width» control 8 px under the time bar, the readouts' notes
«below the far field's resolution» taking two lines): no label cut, none
overlapping, at 1280 and 390 px, EN and RU.

### W3-5 [should-fix] Watch «looped»: captions with numbers the run never computes — fixed

The plugs' world now reaches its end inside the recording: 0.6 mλ²/ħ per played second to 8 s, then 3 per second
(`PLUG_FAST_AT`, `PLUG_FAST`), its result at world time 14.70 (played ~11.3 s); the masks' world from 12.5 s at 2 per second, its end at
world time 38.0 (played 31.5 s). Caption 2 states what the images show without a number («the looped waves stay orders of magnitude below
the triple wave (the colour scale)»: 1–3×10⁻³ at most, the review's `out/rw3_watch.txt`); caption 4 quotes both
worlds of this recording («(both runs of this recording)»), checked by the built test against the recording's own two
results (plugs 2.377×10⁻³, masks 0.3021: the captions' 2.4e-03 and 0.30). The colour bar says what saturates: «≤ 10⁻⁶ … ≥ 1».

### W3-6 [should-fix] One floor point per screen does not bound the screen — fixed by measurement

Checked: the review's reproduction (its `out/rw3_runs.txt` §4) is right, and this processing measured every screen's
bounding points itself rather than adopting it: the new kept script `lfphys/sources/explore_RB1_2026-12-14/r03_w_floor2.py`
(output `r03_w_floor2.txt`, the runs' numbers kept as npz in the processing's notes) runs 22 points — every closure on
every wall in «Closing a slit» (12), «Slit width» a = 0.5, 1.5, 2 λ, «Wall» V₀ = 1.5, 2.5, 3.5, 5 E₀ at w = 3.2 λ,
«Window» V_B = 0.6 E₀ and 1 E₀ at 1 λ and 1 E₀ at 2 λ — each as the screen runs it, with the faces moved by λ/8, with
half the time step and, where κ_far is large (the masks, the black wall's other plug, a = 0.5 λ, two windows), on the
next finer grid; the line's truncation from the same runs with a 6 λ taper; the groups of ε(0) and the eight connected
amplitudes as well as κ. 76 runs, 20 574 s of wall on 9 processes. The review's numbers are reproduced where they
overlap: «Window» 0.6 E₀, 1 λ: the time step moves κ_far by 8.3×10⁻⁶ (review 8.3×10⁻⁶); «Wall» 2.5 E₀, 3.2 λ:
4.5×10⁻⁷ / 6.5×10⁻⁶ (review the same); the dt changes of the old floor points equal `r03_w_floor.txt` to its digits
(mask before 4.04×10⁻⁴, behind 4.31×10⁻⁴ / 1.05×10⁻³). The reflecting masks' grid share (λ/8 → λ/10): 2.7×10⁻⁶–8.7×10⁻⁵ at θ = 0 and
6.0×10⁻⁶–2.5×10⁻⁴ over |θ| ≤ 30° (the review's estimate between h and 1.2 h, 6.9×10⁻⁵, is of that size); the line's
taper behind a back mask 1.5–3.7×10⁻⁴ / 0.8–1.1×10⁻³ — a term S1's numbers did not carry.

The rule (stated in the script, `viz.py` and both READMEs): 10 × (4/3 dt + faces + grid + taper, the last two at least
S1's terms, + S1's run length, x layers and start), at least S1's; at θ = 0 the larger of κ_far(0)'s and the groups'
rule (the groups move 0.9–1.3 times κ_far(0), 1.7–2.1 times at the reflecting masks); per screen (per closure) the
largest over its points. `RES_FAR_SCREEN` now: Closing own plug 1.7×10⁻⁵ / 5.7×10⁻⁵ (unchanged), other plug 5.7×10⁻⁵ /
8.4×10⁻⁵ (measured; was S1 × 2), mask before 5.9×10⁻³ / 5.6×10⁻³ (5.4 / 5.5×10⁻³), mask behind 9.6×10⁻³ / 2.5×10⁻²
(5.8×10⁻³ / 1.5×10⁻²); Slit width 2.5×10⁻⁴ / 2.9×10⁻⁴ (9.7×10⁻⁵ / 1.1×10⁻⁴: a = 1.5 λ sets it); Wall 2.1×10⁻⁵ / 1.1×10⁻⁴
(2.1×10⁻⁵ / 5.7×10⁻⁵); Window 2.3×10⁻⁴ / 3.7×10⁻⁴ (7.7×10⁻⁵ / 9.1×10⁻⁵). The connected amplitudes are shown above the
θ = 0 threshold; the script checks each against its own change: every one so shown at the 22 points is at least 2.3
times ten times its own measured change (the largest change of any amplitude is the big single-slit amplitudes' common
change from the taper, which cancels in κ and in the ratios). Effect on the rebuild: more far-field values read «< x» — at «Slit width» the smallest max|κ_far| of five widths
and one energy of the ratio to the thin-slit bound per width (11–13 of 13 shown), at «Window» the looped pairs' share
at the higher windows and max|κ_far| at E₀ for V_B = 4.5 E₀; the black wall's masks' far field (already mostly hidden). [error in earlier]
the first build's thresholds of «Window», «Slit width», «Wall» (|θ| ≤ 30°) and the masks behind; the README and the
script's comment say so.

### W3-7 [should-fix] 18 of 21 mutants pass the fast tests — fixed

New fast tests (`tests/test_r03_sorkin_plate_2d.py`): the closures' heights to round-off (M5, M6, M12); the stationary
recorder on a known wave (M7); the mirror check on a broken mirror, every closure, near and far (M3); the κ_far(0, E)
curve's band (M17); a light sheet's line in the tail refused (M15); the screen's κ from the raw fluxes over the central
maximum found by hand (M2); the far field's κ, κ_far(0), the largest |κ_far| over 30°, three connected amplitudes and
the energy-integrated far field from the raw line spectra (M1, M8, M16); the largest |κ_far| with κ beyond 45° set to 1
(M18: the tiny family's own κ is largest within 30°, so its data cannot tell); the companion's error at x = 0 equals the
error curve there and is not zero (M13); the distance route at the screen's own L within 2 % of max|κ_near| (M9); a
family ended at 10⁻³ fails the leftover check (M10); C4's end 1.1 × the slowest run's time (M11); the companion check at
10 % fails (M20); nothing below a threshold is a value (M4); the tiny family's numbers pinned (κ_near(0), max|κ_near|,
κ_far(0, E₀), max|κ_far| at E₀, κ_int(0), |c_AB|/|A_ABC|, κ at the first and last distance, two image statistics,
err_near0, t_end; rel 10⁻⁶). Built: every README table row (EN, RU), every far-field null of every message and
readout, both Watch recordings' captions and results. The review's mutant script, its four mutants whose lines the
processing rewrote re-aimed at the new lines (`response_checks/rw3_mutants_pw3.py`, header): **21 of 21 caught** (`response_checks/rw3_mutants_pw3.txt`; the unmutated copy: 36 passed, 11 skipped; 2574 s
on 6 processes).

### W3-8 [nit] Two checks cover less than they say — fixed

* `apparatus.symmetry` now compares every pair in the far field as on the screen (`_mirror_dev`: A ↔ C, AB ↔ BC; ABC,
  B, AC, 0 against themselves; every energy). `static_checks`' `r03_start` measures the packet against the union of
  the eight configurations' potentials (a front mask stands only in the closed ones); its note says so (EN, RU).
* Verified: `test_the_mirror_check_sees_a_broken_mirror` (zero for mirrored closures; a 1 % tilt of any one closure,
  near or far, is seen above 10⁻³), the rebuild's checks (every point ✓: the mirror check ≤ 1.6×10⁻¹³ over the 52 points).

### W3-9 [nit] One κ(0) with two ±; the masks' Watch world with S1's thresholds — fixed

* The readout «κ on the screen at x = 0» carries the error at x = 0: a new measurable `kn0_err` («Error of the screen's κ
  at x = 0 (the companion runs)», EN, RU) is its σ; «Largest |κ| on the screen» keeps `kn_err` (the largest over
  |x| ≤ d + a).
* The presets `looped_mask` and `black` carry their screens' thresholds (`RES_FAR_SCREEN["closing"]["front"]`, `["plug"]`),
  defined before the schema.
* Verified: the rebuild's frames carry `kn0_err` where the companion runs (the built tests' readout checks); the Watch
  «looped» masks' result carries 5.9×10⁻³ / 5.6×10⁻³ (`looped_mask` preset, `test_built_recording_captions`).

### W3-10 [nit] Citations and records — fixed

(a) Checked in the review's download of arXiv:1412.2198 (`out/sinha2015_eq.txt`): the bound |κmax| ≈ 0.03 λ^{3/2}/(d^{1/2} w)
is Eq. (16), derived «in the regime kw ≫ 1, d ≫ w». `engine/species.py`, both READMEs («Real species», «Sources») now
cite Eq. (16) as numbered in arXiv:1412.2198 and state the regime; «Slit width» compares at k a = 2.6–14.
(b) The README's «Reproduced» paragraph states the 8–9 % offsets of max|κ_far| at E₀ printed by `r03_w_repro.txt`
(1.64–1.76×10⁻⁵ on 1.82–1.90×10⁻⁴: the world's 0.5° angle grid against F3's 1°).
(c) `APPROX`: «a/λ = 0.5–2 at E₀ (a/λ_E = 0.42–2.3 over the energies)»; the README's idealisation says the same.

### W3-11 [nit] Texts that say more than the run — fixed

* Teaser: «close a slit of a reflecting wall with a mask 1 λ from the plate instead of a plug …» (EN, RU).
* README «Closing a slit»: real masks sit 10³–10⁶ λ from the plate (design §3.3, line 667): the result does not
  transfer to them (EN, RU).
* Caption 4 of «eight»: «at the centre of a screen 8 λ behind the plate … this plate's floor there».
* «between the ten computed distances (3.25–64 λ) κ(0) changes sign five times and its size by a factor 44» (the
  rebuild; at 3.25 and 6 λ the pattern's centre is not its central maximum, which moved those two values, W3-2).

### W3-12 [nit] Code identifiers in the interface — fixed

The amplitude panel names the groups in the interface's language: «triple |c_ABC|²», «triple × the rest», «looped pairs»,
«pairs × pairs» (RU «тройной |c_ABC|²», «тройной × остальные», «петлевые пары», «пары × пары»). Verified in the browser
(`response_checks/r03_screens_*.txt`: no label cut, the words of each language).

### W3-13 [nit] The cost guard underestimates the ringing set-ups — fixed

`LENGTH_FACTOR = 4.7` (both guards, `_cost` and `RunSimulation._cost_guard`): the largest t_end / `t_end_estimate` over
the 52 built points of the reviewed build is 4.27 (a = 2 λ at Bach et al.'s ratios; the masks 3.8, the 3.2 λ walls 3.2,
the plugs 1.2; `response_checks/pw3_tend.txt`), times 1.1. Every screen point stays below the 3 h limit: the
  largest estimate is 2240 s (the masks before the plate; `response_checks/pw3_cost.py`, `.txt`), and the rebuild
  built all 52.

### W3-14 [nit] The hard-wall record does not vary the time step — fixed (the review's measurement reproduced)

The review's `scripts/rw3_hard.py`, rerun here on 3 cores (`response_checks/rw3_hard_rerun.txt`, 8676 s of wall), gives
every printed number of `out/rw3_hard.txt` again, digit for digit. The README's hard-wall paragraph (EN, RU) now carries
the time step's share at 20 E₀ (κ_near(0) 2.2 %, max|κ_near| 0.09 %, κ_far(0, E₀) 1.6 %, the far field over |θ| ≤ 30°
1.3×10⁻⁵) and says that the record divides by P_ABC(0) and was not rerun for the central maximum (an open item).

## Checks run by the processing (all on the private rebuild unless said otherwise)

| check | result |
|---|---|
| `lfphys/tests/test_sorkin.py` + `test_codes.py` | 42 passed |
| the whole `lfphys/tests` (the rebuild's snapshot) | 3886 passed, 23 skipped, 4 pre-existing warnings, 41 min |
| the world's tests, fast + `LFVIZ_R03_ATLAS` (live tree with the rebuild's code, before the phone canvas change) | 47 passed (36 fast, 11 built); the built ones again after `r03_tables.py`'s change: 11 passed |
| the review's mutants re-aimed (`rw3_mutants_pw3.py`) | 21 of 21 caught; unmutated 36 passed |
| `test_site_registry` + `test_code_hash` + `test_engine_modules` + `test_registry_measurables` + `test_axis_screens` (copy with the shared tables patched, RATE_KB 5.4) | 447 passed, 3 failed: the READMEs' catalogue EN/RU and r03's picture (the integrator's `site/readme.py`, `site/posters.mjs`) |
| `test_i18n.py -k "r03_sorkin or not every_text_a_world"` | 81 passed, 1 failed (Cyrillic in `tests/r03_tables.py`) → the Russian words moved to `tests/r03_tables.ru.json`; static rerun 81 passed |
| `test_restore.py` + `test_checkpoint.py -k "r03_sorkin or shared_buffers"` | 4 passed |
| `r03_screens.mjs`, 1280×800 and 390×844 | EN 44/44, RU 44/44 |
| `demo_screens.mjs` r03, 1280×800 and 390×844 (the view as built) | EN 377 passed + 1 failed, RU 397 + 1: D12, the phone's «Slit width» control 8 px under the time bar → the phone's canvas 480 → 464 px |
| the final `view.js` on the rebuild's data, its key pinned (`lay2/`) | `r03_screens.mjs` EN 44/44, RU 44/44; `demo_screens.mjs` EN 378 all passed, RU 398 all passed (both sizes) |
| `site/build.py` + `site/check.py --allow-missing` (private site) | 14.8 MB, 0 failures (r03: `news.json` null, as intended) |
| the review's `rw3_hard.py` rerun | identical to `out/rw3_hard.txt` |
| README and caption numbers against the rebuild | tables: the built test (EN, RU); bullets: `pw3_bullets.txt`; captions: the built test |

## Open (for `STATUS.md`)

* [neutral] The black wall's masks' far field reads «< threshold» at most energies: the thresholds go with the closure
  (the largest over the walls, set by the reflecting masks); per-(wall, closure) thresholds would show them (their own
  measured thresholds are about 100 and 11 times lower). A code change and a rebuild.
* [neutral] The offline hard-wall record (`r03_w_hardwall.txt`) divides by P_ABC(0); whether x = 0 is the central
  maximum at λ/16 and 10, 20 E₀ was not checked (stated in the README).
* [weakens] The record's time: 2.3 h of wall in CI's parts on twelve hardware threads here (the slowest part «Slit
  width» one point at a time); the recordings part 2.1 h (the «looped» recording now runs the plugs' world to its
  result, W3-5).
* [neutral] The hard-wall record's 5 and 10 E₀ rows carry no time-step variation (the 20 E₀ share is the review's,
  reproduced).

## `response_checks/`

| file | what |
|---|---|
| `pw3_centre.py`, `.txt` | the reviewed build's triple patterns: is the centre a maximum, the central fringe's peak (W3-2) |
| `pw3_tend.py`, `.txt`; `pw3_cost.py`, `.txt` | t_end against the estimate over the 52 points; the guard's estimates with `LENGTH_FACTOR` (W3-13) |
| `r03_w_floor2_runlog.txt`, `pw3_floor_readme.py` | the floor runs' log; the README's resolution table from their saved numbers (W3-6; kept output `lfphys/sources/explore_RB1_2026-12-14/r03_w_floor2.txt`) |
| `rw3_hard_rerun.txt` | the review's `rw3_hard.py` rerun (W3-14) |
| `rw3_mutants_pw3.py`, `.txt` | the review's mutant script, four mutants re-aimed (header), and its result (W3-7) |
| `r03_tables_en.txt`, `r03_tables_ru.txt`, `pw3_fill_tables.py`, `pw3_bullets.py`, `.txt` | the rebuild's README tables, their insertion, the bullets' numbers (W3-3) |
| `world_tests_*.txt`, `framework_tests.txt`, `i18n_static_rerun.txt`, `engine_suite.txt` | the tests' outputs |
| `r03_screens_{en,ru}.txt`, `demo_screens_{en,ru}_view480.txt` | the browser checks on the rebuild with the view as built |
| `final_view_on_build2_*.txt` | the final view (phone canvas 464 px) on the rebuild's data, its key pinned |
| `r03_screens_oldbuild_newview_{en,ru}.txt` | the new view's layout on the reviewed build's data before the rebuild (its «below» failures are that old data's values) |
| `site_build.txt`, `site_check.txt` | the private site |
