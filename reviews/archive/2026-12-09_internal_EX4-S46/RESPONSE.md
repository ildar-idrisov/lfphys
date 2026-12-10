# Response to internal review R-S4b: the world s46_oscillating_circuit and two framework diffs

**Processed 2026-12-09** by the world's implementing agent (W46), not the review's author (`reviews/README.md`,
AGENTS.md §3 rule 6; the coordinator asked the implementer to process it). Processed together with the failures of the
shared browser check `tests/browser/demo_screens.mjs` on the build of 2026-12-09 (below, «B»), which the coordinator
added to this processing. Every finding was reproduced first (the review's own outputs, and its `c01` rerun on the
edited tree), then fixed with a check in `response_checks/` or a test, or answered with evidence. The owner decided on
2026-12-09 (AGENTS.md §1, «2. да») to keep the core's energy-based dry-friction model: no model question goes with
this response; S46's iron numbers stay a hypothesis until LD's core is measured (P1). Status tags as AGENTS.md §3
rule 11: [useful] / [neutral] / [weakens] / [error in earlier].

## How it was checked

- Docker image `lfphys-viz`, `--memory 8g` (12g for the recording) `--cpus 4`, `LFPHYS_NO_GPU=1`, run as the user,
  containers `lf-ex4-w46-*` removed on exit or stopped by name; no pkill, no port 8479, no request carrying a personal
  identifier.
- Files changed: the world folder only — `viz.py`, `engine/{kit,bench,ms_tables,ms_table_data}.py`, `web/view.js`,
  `locales/ru.json` (load-merge-write, indent 2, sorted; 276 → 285 entries: 11 texts of the reviewed batch
  rewritten, 9 new), `README.md`, `README.ru.md`, `tests/test_s46_{bench,screens}.py` and the new `tests/test_s46_ci.py`; and this
  folder's `response_checks/` (each script with SPDX lines and `--help`; run in Docker with the repository at `/lf`).
- Not edited: the engine, `site/atlas.py` and `tests/browser/demo_screens.mjs` (D1, D2 stay proposals for I4: the
  builds and browser runs used patched copies), other worlds, AGENTS/STATUS/PLAN/news.json, `reviews/README.md` (its row
  is in the W46 notes for the coordinator).
- **Before**: the reviewed code is not kept apart (the world folder is uncommitted); the review's own outputs stand for
  it, and `c01_closed_forms.py` was rerun on the edited tree (`response_checks/c01_closed_forms_after.txt`; its (d)
  phasor model has no R_s and the old leakage, so its 0.6575 at 10 Ω is the restated leakage's and the review's own
  linear core). The new tests encode the fixed numbers (the free ring's Q 18.2, the iron's T₁ and Δt₅/5 after the table's
  restatement, Q 3.14): on the reviewed code they fail by construction (Q 18.29, the grid's 3.6).
- **After**: a full build (`site/record.py --world s46_oscillating_circuit`, scratch, numbers under «R2»), the world's
  tests with and without it, `tests/test_i18n.py` for the world, `site/check.py` on a private build, and
  `demo_screens.mjs` EN and RU at 1280 and 390 px against a private server (under «B»).

## Findings

| ID | sev. | decision | files | verified by |
|---|---|---|---|---|
| P1 | should-fix | fixed: the iron ring's captions, the header and both READMEs say «the model's prediction, a hypothesis until the core is measured», with the field the ring reaches beside where LD's data begin [weakens] | `viz.py`, `ru.json`, READMEs | `test_s46_ci.py::test_the_iron_rings_captions` (H < 26 A/m) |
| T1 | should-fix | fixed: one first-order rule for every entry (least squares over the three grids), uncertainty = its step (leakage 0.8–1.5 %), seven grids for two pairs; way 8 at both ends of the band [weakens] | `ms_tables.py`, `ms_table_data.py`, `kit.py`, `bench.py`, READMEs, tests | `t1_finer_grid*.txt`, `t1_way8_band.txt`, `test_the_tables_*`, `test_way_8_with_the_leakages_band` |
| P2 | should-fix | fixed: the drawer gives both effects with their sizes, computed from the loop's pole [error in earlier] | `viz.py`, `bench.py` (`ring_pole`), `ru.json` | `p2_p4_ring_pole.txt` |
| P3 | should-fix | fixed: Q from the exact half-power band, 3.14 [error in earlier] | `bench.py` (`half_power_band`), test, READMEs | `p3_half_power_band.txt`, `test_way_4_*` |
| R3 | should-fix | fixed: `tests/test_s46_ci.py` computes every Watch number, the iron ways and the transformer's ways without recordings [weakens] | test, READMEs | CI's `viz-tests` (no recordings) |
| P4 | nit | fixed: R_s in every circuit (Q 18.29 → 18.20, caption 18.2) [neutral] | `kit.py`, `bench.py`, `viz.py` | `p2_p4_ring_pole.txt`, `test_the_free_rings_captions_from_its_pole` |
| T2 | nit | fixed (READMEs) [error in earlier] | READMEs | `c04 (c)` |
| T4 | nit | fixed: G_z «0.7–0.8 %» with its step; the test's 244 → an assertion on the table's 303 A/m per A [neutral] | READMEs, test | `test_the_open_core_hysteresis_integral` |
| R1 | nit | fixed: one tolerance `bench.ENERGY_TOL` = 2·10⁻⁴ for the check, the test and the READMEs [neutral] | `bench.py`, `viz.py`, test, READMEs | the build's checks |
| R4 | nit | fixed (READMEs) [neutral] | READMEs | — |
| V1 | nit | fixed: the earth's arrow only with the clip at the coil's far end [neutral] | `view.js` | demo_screens (B) |
| V2 | nit | fixed: the curve's scale from the frequencies reached so far [neutral] | `view.js` | the screenshots (B) |
| B | — | fixed: every Lab part gives rows on the shared check's paths; the out-of-specification readings stay as explained wrong ways [error in earlier] | `viz.py`, `bench.py`, `view.js`, READMEs, tests | `lab_rows_scan.txt`, demo_screens |
| P5, P6, T3, R2, V3, I1, D1, D2 | — | no action [useful] / [neutral] | — | — |

---

### P1 — the iron ring's numbers are the model's prediction [weakens]

*Reproduced*: the iron ring (562 15 closed, 10 µF, 10 V) reaches |H| ≤ 23.6 A/m (`Ring.H`, new: (N·i + i_e)/l_e);
LD's initial curve starts at 0.05 T, about 26 A/m.

*Fix*: the Watch captions now read «As the swing decays the period shortens to 50.9 ms: in the core model the iron's
permeability falls with the field. The field stays below 24 A/m, where LD's published loop has no data (it begins
near 26 A/m): the model's prediction, a hypothesis until the core is measured.» and «Where did the energy go, by the
model? 51 % to the core's hysteresis (its assumed small-field law), 26 % …» (EN and RU); the header's closed-core
approximation adds «(LD's published data begin near 26 A/m: the rings here stay below, their iron numbers a hypothesis
until the core is measured)»; README §1 (EN, RU) marks the drift, the shares and way 7's iron outcome the same way.
`test_s46_ci.py` asserts the field the caption states (23 < max|H| ≤ 24 A/m, and < 26 A/m). The review's own check
(µa from the last period against the model's 1490 at the origin) stands [useful].

### T1 — the leakage's uncertainty [weakens]

*Reproduced* (`c04 (b)`): with three grids the «observed order» runs from 0.07 to 1.97 or does not exist; `richardson`
clipped it to 1…2, so 562 18's windings used p ≈ 1.9 and the rest p = 1 [error in earlier: two orders for one
quantity].

*Finer grids* (`response_checks/t1_finer_grid.py`, outputs `t1_finer_grid.txt`, `t1_finer_grid2.txt`: S46's own
`ms_tables.case` at 2, 1.67, 1.43 and 1.25 mm, growth 1.3, 0.5 M–1.4 M nodes, about 1 CPU-h in all) for the pair without
an order (562 13 : 562 13) and the one with the smallest (562 14 : 562 18, p 0.07): the seven values lie on a first-order
line with a scatter of 0.05–0.12 % (the staircase moving as the grid moves), which is what spoiled the three-grid order.
The first-order least-squares limits (`t1_way8_band.txt`):

| entry | finest (1.25 mm) | three-grid limit (the table) | seven-grid limit | difference | three-grid step |
|---|---|---|---|---|---|
| 562 13 : 13 L_σ1 | 15.744 mH | 15.665 | 15.672 | −0.05 % | −0.83 % |
| 562 13 : 13 L_σ2 | 15.743 | 15.663 | 15.670 | −0.05 % | −0.84 % |
| 562 14 : 18 L_σ1 | 63.910 | 63.517 | 63.586 | −0.11 % | −0.95 % |
| 562 14 : 18 L_σ2 | 0.6543 | 0.6477 | 0.6499 | −0.35 % | −1.40 % |

The review's «observed-order limits 5–25 % below» do not occur: the values enter the first-order range, and its limit
from three grids is within 0.35 % of the seven-grid one, inside the stated step.

*Fix (one rule)*: `ms_tables.first_order` — the least-squares line v = a + b·h through the three grids, for every
scalar and every matrix entry; `table_entry` stores `value` (what the circuit takes), `step`, `u` = |step|, `scatter`,
the observed order (information only) and the floor; `observed_order` replaces `richardson`. The table was restated from
its own stored values (`ms_tables --restate --module`; the 104 solves unchanged); the open core's eddy form, before the
finest grid's, is now also the limit. Changes against the reviewed table: leakages +0.2…+0.3 % (562 18's −0.9 %),
open-core inductances +0.5…+0.9 %, the single coils' G_xy +1.4 %. `kit.LEAK_U` = 1.459 % (the largest |step| over the
pairs), `kit.LEAK_BAND` = (1 − u, 1 + u); `Transformer(leak_scale=…)` applies it.

*Way 8 across the band* (`t1_way8_band.txt`, asserted by `test_way_8_with_the_leakages_band`):

| set-up | L_σ × 0.9854 | the table | L_σ × 1.0146 |
|---|---|---|---|
| 250 : 250, 10 Ω | 0.6592 | 0.6548 | 0.6505 |
| 250 : 250, 1 Ω | 0.1021 | 0.1006 | 0.0992 |
| 250 : 1000, 100 Ω | 1.9961 | 1.9771 | 1.9583 |

The READMEs give these with way 8; the header states «its grids' uncertainty up to ±1.5 %». Tests:
`test_the_tables_rule_on_known_values`, `test_the_tables_uncertainties_are_stated_and_small` (each u < 1.5 % for the
leakages, the scatter below a fifth of u, `LEAK_BAND`).

### P2 — the drawer's «below 10⁻³» [error in earlier]

*Reproduced and extended* (`p2_p4_ring_pole.txt`, the pole of `bench.ring_pole` — the review's Newton loop made a
function that needs no run): the loop resistance (coil, three leads, R_s) gives +3.2·10⁻⁵ at 0.1 µF to +3.2·10⁻³ at
10 µF; the film's C(f) and the probes −1.4·10⁻³ … +1.6·10⁻³; the poles' line through 0 is 1.19625 ms/√µF, +0.344 %
above 2π√L.

*Fix*: `lab_reference("period", "slope_air")` computes both effects at the smallest and the largest capacitor from
`ring_pole` and states them («It leaves out two effects that grow with C: the loop's resistance R … +3.2e-05 at 0.1 µF,
+3.2e-03 at 10 µF; the film's capacitance changes with the frequency (the mark is at 1 kHz): a further −1.4e-03 and
+1.6e-03. A line through the origin over the bench's capacitors is therefore a few tenths of a per cent steeper.»), EN
and RU.

### P3 — way 4's Q [error in earlier]

*Fix*: `bench.half_power_band(coil, C, R, Vpp)` — the frequency of the largest current by a bounded search and the two
edges where I² = I²max/2 by Brent's method on the closed form `closed_form_current` (the same nodal solve the screen's
check uses). `p3_half_power_band.txt`: f₀ 838.83 Hz, band 715.70 … 983.07 Hz, **Q 3.137** (the review's 3.140 had no
R_s); the grid's points inside the band 3.595, I² interpolated at the edges 3.119. `test_way_4_*` asserts Q = 3.14 ±
0.01 and the interpolated grid within 3.5 %; README way 4: «Q from the half-power band 3.14 (the grid's points inside
the band read 3.6)».

### R3 — the iron ways and the captions in CI [weakens]

*Fix*: `tests/test_s46_ci.py`, fast, no recordings (CI's `viz-tests`): the free ring's five caption numbers from the
pole; one iron ring (the Watch's `iron` and Lab part 2's point are the same run): T₀, T₁, the three loss shares, the
field; way 7's Δt₅/5 from 52.64 to 51.04 ms (each within one record point) and its drop beyond three resolutions; the
transformer's Watch ratios and currents at 10 Ω, 1 Ω and open; way 8's 1.98 and the band; way 11 (41.7 V). About three
minutes of one CPU on an idle host. Left to the built atlas, stated in the READMEs: the 2 V iron ring, the Lab
instruments' readings and way 9 (the 50-turn primary's open secondary alone took 100–200 s here: its core near the knee
at every step; tried in CI's test and taken out again).
`test_the_captions_numbers_are_the_runs` (built atlas) is superseded by these for the numbers.

### P4 — R_s [neutral]

*Fix*: `kit.CAP_RS = True`: `MKS4Capacitor.elements(…, rs=True)` in every circuit, `_cap_z` and `ring_pole` with R_s;
the capacitor's terminal current is R_s's (`kit.capacitor_current`). The free ring: Q 18.2887 → 18.2009, τ 6.9415 →
6.9082 ms, f 838.334 → 838.331 Hz; the captions round to 838.3 / **18.2** / 6.9 / 4.2 / 0.9; the sheet's maxima 17.28 →
17.20. Its cost: a stiff mode below a microsecond, +1 % of the steps (9036 against 8989 for the free ring).

### T2, T4, R1, R4 — texts and one tolerance

- T2 [error in earlier]: «the same for every partner within 0.2 %» → «within 0.9 % over one coil's partners, 5.4 % over
  all coils, 562 18 the highest at 2.6·10⁻⁷; a pair's two windings are reciprocal within 0.2 %».
- T4 [neutral]: README §4 «0.7–0.8 % of ∫B²: 0.74 % extrapolated, 0.79 % on the finest grid; this component's grids
  converge worst, 8 % step»; the test's docstring numbers replaced by an assertion on the table (`h_max` 303 A/m per A
  of 562 15: 0.1 A stays below 50 A/m).
- R1 [neutral]: `bench.ENERGY_TOL` = 2·10⁻⁴ for the world's «energy» check, the bench test and the READMEs (the
  reviewed check had 10⁻⁴, the README and the test 3·10⁻⁴). The build's largest residual (an iron ring at 2 V) was
  9.8·10⁻⁵ — ulp-stable by the review's c03 (b) — so the bound is twice it.
- R4 [neutral]: README §3 «2e-4 for Q ≥ 3 (below, the slow modes shift the crossings: an information)».

### V1, V2 — the view [neutral]

- V1: the series layout's earth at the generator's return (PE) now sits in the `clip` slot: drawn without an arrow for
  `none` (Explore) and `return` (every earthed return on node 0: only the rounding of the frame's currents would show),
  with its arrow for `far` (the current through the mains earth that shorts C). The same rounding was what the shared
  browser check flagged on «Resonance» (B).
- V2: `drawCurve` scales to the frequencies reached so far (`axis.i`), so the peak's height is not shown before the
  sweep reaches it.

### B — the shared browser check on the build of 2026-12-09 [error in earlier]

The coordinator's run of `demo_screens.mjs` (EN 821 ok / 6 failed, RU 827 / 6) failed at the Lab parts at 1280 px;
the node process then stopped on a 30 s wait for a table row that did not exist — a consequence of these failures (Lab
part 3 had no row to read), not a separate fault.
- Lab part 1 measured its default set-up (1 µF) at 7 positions spread over 200 Hz–3 kHz; above 2 kHz the 87V's AC
  amperes are not specified, so 2 rows were refused and the repeat, plot, fit and CSV checks failed.
- Lab part 3 measured three primaries with the secondary open: an ammeter reading below 3 % of its range (the open
  secondary's µA, the magnetising current 0.07 A against the A input's 0.18 A) refuses the row, so the part gave none.
*Fix*, keeping every limit of the instrument visible:
- part 1's frequencies depend on the capacitor (`viz.lab_freqs`): 200 Hz–2 kHz with 1 µF (its resonance 839 Hz inside
  the band, every reading specified), 200 Hz–3 kHz with 0.1 µF (its resonance 2.65 kHz beyond the band: way 6, the
  ammeter's rows above 2 kHz refused with the manual's reason; the step's hint says so);
- part 3 «A transformer's ratio» has the two voltmeters only (`meters: "volts"`: no ammeter in the circuit): every load,
  the open secondary included, gives a row;
- a new part 4 «A transformer's currents» (24 points: the primaries 562 18 and 562 13 × the four secondaries × 100,
  10, 1 Ω; the four meters, A input; the 500-turn 562 14 is no primary here: it takes less than 0.18 A at every load but
  1 Ω): I₁/I₂ against N₂/N₁ (law `currents_ideal`, slope 1) and U₂I₂/(U₁I₁); its default (1 Ω on 562 13) reads every
  current within the specification; a light load or a small coil's current gives no reading — way 12 (6 of the 24
  set-ups), the step's hint names the 0.18 A.
`response_checks/lab_rows_scan.py` (run on the build: `lab_rows_scan.txt`) reads every set-up and position: part 1
416 positions with a row, 184 without (the 87V below 3 % of a range, and 0.1 µF above 2 kHz); part 2 every position;
part 3 all 96 set-ups; part 4 18 of 24 (way 12). On the shared check's paths: part 1's default set-up 7 of 7 positions
(0.1 µF: 2 of 7), parts 2–4 a row for every value of the first control.
**The browser check, two rounds.** `demo_screens.mjs` with D2's patch, EN and RU, 1280×800 and 390×844, a private
server on port 8496; outputs in the W46 notes (`work/demo7_*`, `work/demo8_*`).
- On the first rebuild (`demo7`): EN 1131 passed / 3 failed, RU 1073 / 5, both stopped at 390 px. The earlier failures
  were gone; four new ones, each fixed for the second rebuild [error in earlier]:
  1. Lab part 4: the check measures its last primary (562 14) with another secondary (562 18): 0.09 A on the A input,
     no row, so the plot/fit-by-set-up and the CSV checks failed. Part 4's primaries are now 562 18 and 562 13 (above).
  2. RU Lab: the schematic said «VM2.from is on s1, but the wire joins it to AM2.to on s3»: with the ammeters in
     (the former part 3, now part 4) the drawing put voltmeter 2 at the load, after ammeter 2, while the circuit had it
     across the winding, before the ammeter — the drawing and the circuit disagreed (present since W46's first build,
     found now because the run got that far). The circuit now has voltmeter 2 where it is drawn and wired on such a
     bench, at the load (`Transformer.s_out`: after the ammeter when there is one; its reading includes the ammeter's
     0.03 Ω drop, at most 0.12 V at 3.9 A); the voltmeters-only layout of part 3 has it at the winding, as before.
  3. Explore «Free oscillations»: the last period's reference (Thomson's 2π√(LC)) is declared only where the coil has a
     single L (`Simulation._meas_ring`); on the closed core the readout names no reference and the check no longer
     expects one.
  4. 390 px: the phone's stage stays at the top while the controls scroll under it (`demo.css`); S46's schematic,
     scope and twelve readouts (two lines each in Russian) made the stage about 800 px of the 844, so every control
     stayed under it («element is outside of the viewport»). The phone sizes are smaller (schematic 150, scope 135,
     curve 100 px) and the readouts scroll inside at most 15 % of the height: the stage is 398–525 px, and every control
     button on every screen clicks at 390 px in both languages (a check of each button, `work/cover3.mjs`). The run's
     node «crash» was the 30 s click timeout of this.
- On the second rebuild (`demo8`): EN 1279 passed, RU 1295, none failed; the four failures above were gone. Both runs
  stopped at 390 px in the «Free oscillations» schematic checks at «Clear cursors»: fix 4 had given the phone's scope a
  fixed 135 px box, and with two cursors its reading lines and button ran out of it under the readouts box («the
  readouts' subtree intercepts pointer events»). Fixed (`web/view.js`): on a phone the scope's screen is 120 px and its
  reading and buttons take the room they need below it; the schematic 140 px, the curve a fixed 100 px (it had taken
  38 % of the column), the readouts at most 13 % of the height. A trial click of every visible button, summary,
  input, select and slider of each screen, after playing it, placing both cursors and opening «Show»
  (`work/cover4.mjs` of the W46 notes), finds nothing covered at 390 and 1280 px in EN and RU; the stage at 390 px is
  482 px (586 on «Resonance»). `view.js` is in the world's code hash, so each change took a rebuild.
- On the third rebuild, the 390 px size alone (`demo9_390`): EN 1011 passed, RU 1027, none failed, the run complete.
- On the fourth rebuild, both sizes (`demo10`): EN 2066 passed, RU 2098, **none failed**, both runs complete («all passed»;
  1280 and 390 px, Lab work included). The world's tests on that build's atlas: 44 passed, 1 skipped (the slow 3-D test).

### No action

- P5, P6, T3, R2, V3, I1 [useful]: reproduced numbers, no ferroresonant second state, the table bit-exact, cost, the
  drawing, the languages. R2's numbers after this processing: under «Cost».
- D1 [neutral]: `atlas_noted_null.diff` stays a proposal for I4 (shared file).
- D2 [neutral]: `demo_screens_ex4_kinds.diff` stays a proposal for I4; the browser runs here used it.

## Cost and size after the processing (build of 2026-12-09, the second rebuild, `--jobs 4`, this host)

| item | points | gzip MB | CPU s | largest point |
|---|---|---|---|---|
| Watch free / iron / transformer | 300 / 300 / 162 frames | 0.04 / 0.04 / 0.05 | 19 / 33 / 55 | — |
| Explore «Free oscillations» | 72 | 3.35 | 1279 | 52.6 kB |
| Explore «Resonance» | 48 | 4.32 | 1890 | 131.1 kB |
| Explore «Transformer» | 120 | 1.61 | 1125 | 16.7 kB |
| Lab 1 rlc | 40 | 1.63 | 4 | 47.2 kB |
| Lab 2 period | 28 | 0.50 | 619 | 20.6 kB |
| Lab 3 ratio (voltmeters) | 96 | 0.48 | 1015 | 5.5 kB |
| Lab 4 currents (new) | 24 | 0.14 | 111 | 5.6 kB |
| all | — | 12.1 | 6150 (1.71 h) | — |

Wall 1737 s at `--jobs 4` (the reviewed build: 1733 s, 6162 s, 12.00 MB). 0 refused points, every check ✓ (the
review's `c02_atlas_scan.py` rerun on the first rebuild: `response_checks/c02_atlas_scan_after.txt`; it stops at its
way 10, which reads part 3's ammeter that part 3 no longer has: part 4 has it). The «energy» check's smallest margin
there was 0.51 against 2·10⁻⁴ (9.8·10⁻⁵ at the same point).

## Test suites

- The world's tests without recordings (as CI's `viz-tests`): 32 passed, 14 skipped (the built-atlas ones), 13.5 min on
  a loaded host before way 9's open secondary (200 s of it) was taken out of `test_s46_ci.py`; the slowest is the
  existing `test_way_7_the_period_against_root_C` (seven air rings, 140–350 s).
- With the built atlas (`LFVIZ_RECORDINGS` = the build of 2026-12-09, its key the code's): 45 passed, 1 skipped (the slow
  3-D recomputation, which passes alone with `LFVIZ_S46_SLOW=1`: 1 passed, 13 s).
- `tests/test_i18n.py` (static, and the world's run): 75 passed.
- `site/check.py` on a private build with these recordings: 0 failures, 104 warnings (other worlds' missing recordings;
  the world's `news.json` «new» entries added in the build's copy only, as I4 will).
- Every new script `--help`: `ms_tables.py` and the five in `response_checks/`.
