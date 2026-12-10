# Response to internal review R-E4a — EX4's circuit devices and instruments

**Processed 2026-12-08** by an agent that wrote neither the reviewed code nor the review (`reviews/README.md`,
AGENTS.md §3 rule 6); the cell (C1–C4) and the parts (P1–P4) were processed by two sub-agents of the same processing
under the same rules, their results checked and merged here. Every finding was first reproduced (the review's own
scripts and outputs, rerun where the numbers matter), then fixed with a test that fails on the code as reviewed and
passes now, or answered with evidence. Status tags as AGENTS.md §3 rule 11: [useful] / [neutral] / [weakens] /
[error in earlier].

## How it was checked

- Docker image `lfphys-viz`, `--memory 8g --cpus 4`, `LFPHYS_NO_GPU=1`, run as the user, containers `lf-ex4-pa-*`
  removed on exit; no pkill, no port 8479, no request carrying a personal identifier.
- **Before**: a copy of the whole working tree taken before the first edit (2026-12-08 02:3x, all wave-1 work and the
  processed R-E4b included). The new tests were run against it (they fail there: «before» below), and the existing
  worlds were run on it for the equivalence check.
- **After**: the review's scripts `c01`, `c03`, `c07` rerun on the edited tree (`c01`: (c) the small-signal table;
  `c03`: (a) the commit under coarse steps, (c) the LC ring; `c07`: (b), (c)); the cell's and the parts' numbers from
  the sub-agents' scripts (now in `lfphys/sources/explore_EX4_2026-12-07/ecell_*`, `ed4_*`).
- Files changed (all owned by this processing): `lfphys/lfphys/theories/models/{iron_core,cell,resistance_wire,
  circuit_parts,instruments_electric}.py`, `lfphys/lfphys/theories/approx/circuits.py` (S1 only), the tests
  `lfphys/tests/test_{iron_core,cell,circuit_parts,instruments_electric,circuits}.py`, `lfphys/lfphys/locales/ru.json`
  (load-merge-write in the catalogue's format, the old file reproduced byte for byte first; against HEAD purely
  additive: no HEAD entry removed or changed; 20 entries added, 3 Russian texts of this uncommitted batch corrected
  (L1 and the PHYWE quotation), 9 entries of this batch that no code uses any more removed, as `test_i18n_engine`
  requires), and new scripts with outputs in `lfphys/sources/explore_EX4_2026-12-07/` (listed under K2/C3). No new
  code in `codes.py` (the refusals reuse `data.out_of_range`, `device.bad_parameter`, `instrument.bad_setting`).
  `core/data_alloys.py`'s values were checked (T1) and needed no change. Not edited: `magnetostatics.py`,
  `circuit_devices.py`, the worlds, the design, STATUS/PLAN/LAYERS/READMEs (their texts are under «For the
  integrator»).

## Findings

| ID | sev. | decision | files | verified by |
|---|---|---|---|---|
| K1 | should-fix | fixed: a uniform density of pinning fields below 50 A/m (Rayleigh's law), refit [error in earlier] | `iron_core.py`, test | `test_small_amplitude_loss_follows_rayleighs_law` (fails before); `ek_rayleigh.txt`; c01 (c), c03 (c) rerun |
| K2 | should-fix | fixed: the JA comparison, the grid fits and the loop's re-reading committed | `sources/…/ek_*.py/.txt` | the outputs reproduce E-K's notes (below) |
| K3 | should-fix | for the integrator (design §2.1/§2.7/§7, STATUS, the owner's question): texts below | — | — |
| K4 | nit | fixed (validity: 1.73 T at 10 kA/m, 2–6 % below typical grades) | `iron_core.py`, ru.json | c01 (d) |
| C1 | should-fix | fixed where a source backs it (E(0) refitted to fig. 10's first pulse: 1.611 → 1.585 V); the rest stated with numbers in `ABOUT["conflicts"]` and tested [error in earlier] | `cell.py`, test, `ecell_*` | `test_fresh_cell_against_its_published_checks` (fails before) |
| C2 | should-fix | fixed: the DC point is a rested cell just connected [error in earlier] | `cell.py`, test | `test_dc_operating_point_is_the_rested_cell_just_connected` (fails before) |
| C3 | should-fix | fixed: the digitisation and fit scripts of E-Cell, E-W, E-D4, E-K committed, outputs regenerated and compared | `sources/…/ecell_*`, `ew_*`, `ed4_*`, `ek_*` | reproduced byte for byte or to the digits stated |
| C4 | nit | fixed: the copy of the E91 sheet actually read is named (EBC-1102Q, with URL) | `cell.py` | — |
| W1 | nit | fixed (stated where the ledger is described) | `resistance_wire.py` | — |
| P1 | error | fixed: events/flags off the sheet, a refusal at the film's limit and past the runaway, `check()` for a DC point [error in earlier] | `circuit_parts.py`, tests | two tests (fail before) |
| P2 | should-fix | fixed: nine absorption branches (1 s … 10⁴ s), their amplitude fitted to WIMA's 0.20–0.25 % by WIMA's own method | `circuit_parts.py`, tests, `ed4_absorption_fit` | `test_mks4_dielectric_absorption_by_wimas_method` (fails before) |
| P3 | should-fix | fixed: `losses="sheet"` (default, stated) or `"typical"`; a series resistance from the sheet's impedance minima; the C′(f) dispersion stated | `circuit_parts.py`, tests, `ed4_*` | four tests (fail before) |
| P4 | nit | fixed (validity: the drift is an upper bound) | `circuit_parts.py` | — |
| M1 | should-fix | fixed: per-range valid fractions (3 %; 400 mA 5 %; 10 A 15 %), the full quotation [error in earlier] | `instruments_electric.py`, tests | `test_the_87v_ac_amperes_are_valid_from_their_ranges_fraction` (fails before); c07 (b) |
| M2 | should-fix | fixed: the band is the MPE plus half a graduation (±7 µm) [error in earlier] | `instruments_electric.py`, test | the micrometer test's sweep (fails before); c07 (c) |
| M3 | nit | fixed: `read_ac` requires the signal's frequency [error in earlier] | `instruments_electric.py`, tests | `test_an_ac_reading_needs_the_signals_frequency` (fails before) |
| S1 | error | fixed: every crossing in a step located and fired in time order; events already true at t0 fire at t0 [error in earlier] | `circuits.py`, tests | three tests (fail before) |
| S2 | nit | stated in `iron_core.py` with the numbers; the world's tolerance → W46 | `iron_core.py` | c03 (a) rerun |
| T1 | should-fix | fixed: read-back tests renamed as locks; tests against values typed from the documents; a script that compares the documents themselves | tests, `ex4_transcriptions_check.py`, `ed4_quotes_check.py` | mutation checks (below) |
| L1 | nit | fixed (both points) | ru.json | `test_i18n_engine` |

**Before → after**, the new and changed tests against the code as reviewed: `test_iron_core.py` 1 failed (the
Rayleigh test; with the old cells its loss is 0 below 5 A/m); `test_instruments_electric.py` 8 failed (6 M1
parametrisations, M3, M2); `test_circuits.py` 3 failed (the S1 tests); `test_circuit_parts.py` 36 failed
(the new tests); `test_cell.py` 3 failed (C1, C2 and the `as_element` closed form, which now uses R0; the read-back
test passes on both: the tables were transcribed right). The «before» outputs are in `response_checks/out/`. After:
all pass (counts under «Test suites»).

---

### K1 — the small-amplitude staircase [error in earlier]

*Reproduced* (`ek_rayleigh.txt` (b), «the free grid alone»; the review's c01 (c)): the fit's smallest pinning fields
are 5, 30, 55, 60 A/m; the loss per symmetric cycle is exactly 0 up to Ĥ = 5 A/m, then 0.0271, 0.0540, 0.0805,
0.1320 J/m³ at 10, 15, 20, 30 A/m (∝ Ĥ^1.1), the hysteresis Q = πB̂Ĥ/W rises 21.9 → 42.0 and falls to 8.7 at 40 A/m;
in the LC ring (c03 (c)) the decrement is 0.1706 — the winding and the eddy currents alone — from Ĥ ≈ 3.7 A/m down.
The model's own initial curve has no quadratic term at the origin (ν = −1.3·10⁻⁸ T·m²/A²), so it obeys no Rayleigh law.

*The physics used.* Lord Rayleigh's law of feeble fields (Phil. Mag. (5) 23, 225 (1887), doi
10.1080/14786448708628000, citation checked at Crossref): from the demagnetised state B = µ_i H + ν H² and the loop
±Ĥ dissipates W = (4/3) ν Ĥ³, one coefficient ν. In this model it follows exactly from a **uniform density χ_κ of
play cells in their linear range**: from rest each cell with κ < H has moved by H − κ, so J = χ_κ H²/2 (ν = χ_κ/2);
a cycle moves each cell with κ < Ĥ between ±(Ĥ − κ) and dissipates ∫₀^Ĥ 4κ(Ĥ − κ) χ_κ dκ = (2/3) χ_κ Ĥ³ = (4/3) ν Ĥ³
(derived in the module's `RAYLEIGH` comment; the test computes both sides from the model independently).

*Fix* (`iron_core.py`: `RAYLEIGH`, `rayleigh_subgrid`, `fit_cells(..., rayleigh=RAYLEIGH)`, `rayleigh_constants`,
`LD_CELLS`, `LD_FIT["rayleigh"]`). Below κ_R = 50 A/m the free grid's κ are replaced by uniform-density blocks (one
NNLS column per a ≥ 20 A/m, each expanded on a geometric sub-grid of ratio 2^(1/3) from 0.25 to 50 A/m, 24 cells);
everything else as before.
- **Fitted**: the block's amplitude (the NNLS chose a = 20 A/m, ΣJ_s 0.0621 T) together with the 34 free cells; the
  weighted rms 1.127 → **1.131**, B rms/max per branch 0.0053/0.0193, 0.0055/0.0193, 0.0127/0.0309 T (were
  0.0052/0.0192, 0.0054/0.0192, 0.0126/0.0309), coercivity 77.93 → 77.91 A/m, area 384.6 → 384.7 J/m³, µr(120 A/m)
  2465; 58 cells, ΣJ_s 1.834 T.
- **Assumed**: the uniform density and its extent 50 A/m. The drawn initial curve supports it: its µ = B/H rises
  linearly from 1182 µ₀ at 10 A/m to 1678 µ₀ at 50 A/m (Rayleigh's form) and faster above (`ek_rayleigh.txt` (a)). Its
  least squares B = µ_i H + νH² over 10–50 A/m: **µ_i 1079 ± 262 µ₀, ν (1.5 ± 0.8)·10⁻⁵ T·m²/A²** (1σ from the
  digitisation's resolution). The model: **µ_i 1490 µ₀, ν 1.03·10⁻⁵** — ν within 1σ, µ_i within 1.6σ, the model 4–10 mT
  above the drawn points there. So the coefficient comes from the loop (major loop and initial curve fitted together)
  but is fixed only to about ±50 %; no measured Rayleigh constant of a 0.5 mm non-oriented steel was used.
- **After** (`ek_rayleigh.txt` (b), c01 (c) rerun): W/((4/3)νĤ³) = 1.068, 1.017, 1.010, 1.009, 1.005, 0.991, 0.963,
  0.942 at Ĥ = 0.5, 1, 2, 5, 10, 20, 30, 40 A/m (over 3000 points in 0.5–40 A/m: −8.4 … +6.8 %: the sub-grid's cells,
  up to ±5 %, and the a = 20 A/m cells' Langevin curvature, −6 % at 40 A/m); Q falls monotonically 422 (1 A/m), 87
  (5), 44.8 (10), 23.8 (20), 13.4 (40), 7.5 (60); lossless only below the smallest pinning field 0.123 A/m (B̂ 0.23 mT).
  In the LC ring (c03 (c) on the edited tree) the decrement now falls smoothly towards the copper + eddy floor:
  0.338, 0.295, 0.268 at Ĥ 22, 16, 12 A/m; 0.206 at 3.9; 0.187 at 1.5; 0.180 at 0.6; 0.1755 (the floor) below
  0.1 A/m — the hysteresis share ∝ Ĥ, as Rayleigh's law predicts, instead of switching off at 3.7 A/m.
- **Validity and texts**: `ABOUT["validity"]` states the assumed region, the 9 % band and the lossless amplitude;
  «Rayleigh-like» appears nowhere; the module docstring says the small-amplitude loss is the model's prediction from an
  assumed density whose amplitude the loop fixes to about ±50 %.
- **Test**: `test_small_amplitude_loss_follows_rayleighs_law` — ν the same at 0.5, 2, 5 A/m (2 %); W against
  (4/3)νĤ³ on 41 amplitudes in 0.5–40 A/m (9 %); W by the closed form against a swept cycle's area ∮H dB at 1, 10,
  30 A/m (1e-5); the exponent over octaves 1–32 A/m 3 ± 0.25; lossless exactly below 0.123 A/m and not above; ν and
  µ_i against the drawn initial curve refitted inside the test (1σ, 2σ). Before: fails (W = 0).
- **Every E-K test rerun**: `test_iron_core.py` and `test_magnetostatics.py` pass (45 in one run; 22 in
  `test_iron_core.py` with the new tests). One existing assertion was wrong in itself and is changed with the reason in
  the test [error in earlier]: `test_core_in_the_circuit_against_an_independent_evaluation` required the last two
  *sampled* maxima of H to agree to 1e-6·H_max; a step lands within Δt of a peak and reads H″Δt²/2 low, so that held
  by the chance of the step placement (1e-7 measured before; 1.9e-6 with the new cells, the same 4996 steps). The bound
  is now each peak's own drop to its higher neighbour (0.082 A/m; the maxima differ by 9.6·10⁻⁴); the closed-form loss
  of the cycle still agrees to 2.7·10⁻⁷ (tolerance 1e-6).
- **Cost** [neutral]: the 24 small cells move at every evaluation. A 3-period run of the 500-turn coil (4996 steps)
  took 14.3 s with the old 35 cells and 31 s with the 58; `_langevin_ld1` (L and L′ without the integral G, the same
  operations and so the same bits; the old cells' run gives the same hysteresis energy to the last printed digit) brings
  it to **22.5 s** (×1.6).
- **E-B unaffected** [neutral]: the new initial curve differs from the old by at most 5.6 mT (at 30 A/m), by ≤ 1.0 mT
  above 60 A/m and ≤ 0.7 mT above 100 A/m; the branches by ≤ 0.7 mT (`pa`-notes `k1_initdiff.txt`): R-E4b's numbers
  (9–25 % etc.) stand. R-E4b's requested docstring diff for `ld_field_problem` («apply after R-E4a's processing») is
  applied here.

### K2 — the evidence for the model choice and for the κ grid [useful]

Committed to `lfphys/sources/explore_EX4_2026-12-07/` (SPDX, argparse `--help` checked in Docker, no local paths;
the PDFs named by URL and sha256 and checked by the scripts, not committed):
- `ek_ja_compare.py` / `.txt` — the classic Jiles–Atherton equations (with the δ_M switch) fitted to `LD_LOOP`: M_s
  0.992 MA/m, a 262, k 495.6 A/m, c 0.761, α 6.2·10⁻⁴; B rms 0.0188 T, max 0.053 T (the energy model 0.005–0.013 T);
  the minor loop 200 → −100 → 200 A/m drifts −0.137 T in the first cycle and −0.185 T over about eight; the energy model
  −0.045 T once, then repeats exactly. (E-K's notes' numbers reproduced; M_s 992 125 vs 992 118 A/m.)
- `ek_fit_grids.py` / `.txt` — the free grid alone with κ ≤ 595/795/960 A/m and a ≤ 1280/5120 A/m, finer grids, one
  shared a, and the adopted fit: κ ≤ 795 gives weighted rms 0.567 with ΣJ_s 1.875 T; κ ≤ 960 gives 0.395 by a cell
  (κ 960, a 1280) with J_s 3.27 T, ΣJ_s 4.46 T and B(10 kA/m) 4.03 T; a ≤ 5120 adds nothing to the fit and puts ΣJ_s at
  4.36 T; one shared a (the paper's choice) misses the loop by 0.040 T rms. This is the evidence the module's comments
  cite (they now name these files).
- `ek_core_loop_dense.py` / `.txt` — the loop re-read with the outlines densified (E-K's script, now with argparse and a
  sha256 check): `--step 0` reproduces the design's `ex4_core_loop.txt` byte for byte, `--step 0.02` E-K's output
  (`LD_LOOP`) byte for byte.
- `ek_rayleigh.py` / `.txt` — K1's numbers.

### K3 — the design and STATUS still say Jiles–Atherton

For the integrator (I4), texts below («For the integrator», 1–3). The review's assessment (keep the energy-based
model, with K1's regularisation and K2's evidence committed — both done) goes to the owner with the question.

### K4 — the saturation extrapolation [neutral]

`ABOUT["validity"]`: «beyond it extrapolated by the fitted Langevin cells (at 10 kA/m 1.73 T, 2–6 % below typical 0.50
mm grades)» (the refit: 1.7288 T at 10 kA/m; Cogent's typical 1.77–1.85 T). Russian entry added.

### C1 — the fresh cell's published checks [error in earlier] [weakens]

*Reproduced* on the copy before the edits: the fresh E91 on 10 Ω reads 1.6106 V at 1 s = E(0) 1.6411 V − I·r(1 s), r(1 s)
0.1886 Ω.

*Cause: the fitted E(0).* E-Cell's fit left E(Q) on 0–0.05 A·h held only by fig. 12's first point (1.604 V at 100 mA
after 13 s, seen through its 600 s first sub-step); its digitiser masked the points within 0.4 h of fig. 10's pulse
bars, so the fit never saw the handbook's own first pulse on the fresh cell (fig. 10, p. 9, read from the vector
polyline: 10 mA just before the pulse 1.6044 V; 500 mA at the end of 1 s 1.5283 V). The old model missed those by
+34.7 and +18.0 mV, and fig. 12 at 0.198 h and 0.393 h by −21.6 and −43.6 mV.

*Fix (source-backed, not tuned to «about 1.5 volts»)*: `ecell_fit.py` fits fig. 10's first pulse (the two samples, the
fast branches' step response in closed form) and adds an E(Q) knot at 0.02 A·h, where figs. 10 and 12 have their first
points. E(0) 1.64112 → **1.61446 V**; knots from 0.15 A·h on move ≤ 0.5 mV; R3 within 0.7 %, C3 13 869 F, Ea
28.24 kJ/mol. Residuals before → after: first pulse rms/max 27.9/34.8 → **8.1/8.2 mV**; 50 mA 13.9 → 13.8; 100 mA
24.6 → 24.5; 250 mA 46.6 → 46.5; 0 °C 69.6 → 69.8; −20 °C 70.9 → 69.2 mV; fig. 14's capacities within 0.3 mA·h. A
variant without the knot gave the same E(0) but missed fig. 10 at 0.373 h by −18 mV, so the knot was kept. After: on
10 Ω **U(1 ms) 1.6004 V, U(1 s) 1.5845 V** (was 1.6106).

*Stated* (`ABOUT["conflicts"]`, docstring, with numbers): the handbook's «A fresh (unused) battery will typically test
at about 1.5 volts CCV» (≈10 Ω, 1–2 s) is a round figure for every cylindrical size; the model is +0.085 V above it,
while the same handbook's curves put a fresh AA at this load at 1.581 V (fig. 10's first pulse interpolated to 0.16 A)
and 1.593 V (fig. 12's first point shifted to 0.16 A) — the model lies inside that band. r(1 s) = 0.189 Ω is 45 % above
fig. 10's plotted «1 Sec Ri» (0.130 Ω) and 22 % above its first pulse's ΔV/ΔI (0.155 Ω), but fig. 2 gives the E91
0.137 Ω already at 100 ms and an RC network's r(t) only grows with t: the documents cannot all hold for one cell (the
model keeps fig. 2 and fig. 1's shape). r(0.1 s) = 0.137 Ω is 8 % below the sheet's «Nominal IR: 150 to 300 milliohms
(fresh)», which the handbook gives for all sizes («approximately 150 to 300 milliohms, depending on size»).

*Test* `test_fresh_cell_against_its_published_checks` (all of the above, the first pulse through the solver within the
stated residual + 1 mV). Before: fails (27.7 mV against 1 mV).

### C2 — the DC operating point [error in earlier]

*Reproduced*: `start="dc"` on 10 Ω gave U(0) 1.50602 V (every branch at v_k = R_k·i, the slow τ3 = 2.72 h one too, while
the state of charge stayed fresh); a 0.03 Ω short under `"dc"` 1.7702 A.

*Fix*: in mode `"dc"` each branch row is f = v_k (held at its rest value 0, like the state of charge), so U = E(Q0) −
R0·i: a rested cell just connected. Docstring ([error in earlier]), `ABOUT["validity"]`, `CellElement`, `describe()`
(«R_dc» is the resistance after hours of settling, not the DC point's). After: `dc()` on 10 Ω **1.60116 V** =
E·10/(10 + R0); the short **14.2827 A** = E/(R0 + 0.03); a transient from `"dc"` equals one from `"zero"` point for point
(1e-9). Test `test_dc_operating_point_is_the_rested_cell_just_connected` (fails before by 0.1216 V);
`test_dual_pulse_trace_reproduced` now rests the trace's cell 5 s at 5 mA (16 τ2) first, because `"dc"` no longer
pre-polarises it. A world that closes its switch at t > 0 is unaffected.

### C3 — the fitted numbers reproducible from the repository [useful]

New in `lfphys/sources/explore_EX4_2026-12-07/` (SPDX, `--help`, inputs by URL + sha256, downloads not committed —
their licences do not allow it; outputs regenerated in Docker):
- **E-Cell**: `ecell_svgpaths.py`, `ecell_digitise.py`, `ecell_fit.py`, `ecell_run.sh` (downloads the bulletin
  `data.energizer.com/pdfs/batteryir.pdf` 19c8dc94…, the handbook `…/alkaline_appman.pdf` 03dcd59e…, the E91 sheet
  EBC-1102Q 9283de2b…, checks the hashes, converts the pages with poppler, runs the rest in Docker); outputs
  `ecell_digitise.json`, `ecell_digitise_calib.txt`, `ecell_fit.txt` (the adopted fit), `ecell_fit_as_e_cell.txt`. Rerun
  from fresh downloads: the digitisation is identical to E-Cell's on every key (one key added, `first_pulse`);
  `ecell_fit.py --as-e-cell` reproduces E-Cell's literal exactly, i.e. the reviewed `E91`.
- **E-W**: `ew_isotan_paths.py`, `ew_isotan_digitise.py`, `ew_isotan_fit.py` (ISOTAN's Graphs 1 and 2 from the vector
  drawing; the sheet `isabellenhuette.com/hubfs/Files/Data-sheets/LE/Resistor/ISOTAN.pdf`, sha256 cd514615… checked),
  `ew_bench_numbers.py`, with outputs; the digitisation and the bench numbers are byte-identical to E-W's notes, the
  degree-5 fit gives `ISOTAN_CURVE_COEF` to its six digits (residual rms 0.0023 %, max 0.0071 %).
- **E-D4**: `ed4_vector_readings.py` (the PR02 derating knee 70.29 °C and end 200.0 °C, the hot spot 149.091 K at
  1.99793 W, i.e. 74.62 K/W, every MKS 4 impedance minimum; one caveat stated: PCM 15's 0.0583 Ω is one of two vertices
  1.2 % apart, within the stroke), `ed4_parse_decade.py` (E24/E96 equal Vishay's table), `ed4_quotes_check.py` (the
  documents' sha256, all 67 module quotations and 24 test lines found), `ed4_measure.py`, `ed4_wima_pet_graphs.py`,
  `ed4_typical_fit.py`, `ed4_absorption_fit.py`, with outputs.
- **E-K**: under K2.

### C4 — the E91 sheet's copy

`E91["basis"]`, `ABOUT["basis"]` and the docstring name the copy read: form EBC-1102Q at
courses.egr.uh.edu/ECE/ECE2100/Archive/Spring%202024%20Honors/E91.pdf (sha256 9283de2b…, the hash the code already
cited); Energizer's own data.energizer.com/pdfs/e91.pdf serves an HTML page; form EBC-1102P
(www.farnell.com/datasheets/1968873.pdf, sha256 4765c4f7…) carries both quotations too (grepped in both).

### W1 — the wire's trivial ledger

Stated in `resistance_wire.py` (a paragraph «The circuit's ledger» and `dissipated_power`'s docstring): the ledger
balances for this element by construction and cannot catch a thermal error; the thermal balance is tested against an
independent Radau integration (1e-4 K) and an independent steady energy balance; a world showing the ledger says so
(→ W24).

### P1 — the self-heated PR02 off the sheet [error in earlier]

*Reproduced* (10 Ω part): +250 ppm/K at 20 V gave R = 15.000 Ω, 26.7 W, a film at 2020 °C; −250 ppm/K at 12 and 20 V
gave the floor's R = 5.005 Ω at «2178 and 6014 °C»; `steady()` refused from 6 V on.

*Fix* (`SelfHeatedResistor`): transient events recorded without a restart, with sticky `flags`: `over_U` (above
min(√(P70·R), 500 V)), `over_P` (above the derated power at the ambient), `over_hot_spot` (220 °C); a fourth, `film_max`
(the film at 250 °C, where R(T) ends), refuses the run with `data.out_of_range` at the located time
(`exc.data["t"]`). Past a negative TCR's thermal runaway (v > a/(2√|c|)) no resistance exists: an evaluation without
limiting refuses with `data.out_of_range`, a Newton iterate gets the boundary value R = a/2 so it can come back, the
(1e-3·a)² floor is gone. A DC point has no events, so `check(v)` gives `steady()`'s flags and refuses above 250 °C;
`v_runaway()`, `state(v)` added.

*Tests*: `test_self_heated_resistor_marks_where_it_leaves_the_sheet` (a ramp 0 → 5.5 V in 1 s: `over_U`, `over_P`,
`over_hot_spot` in that order at the closed-form times within 1e-6; to 6 V refused at its closed-form time within
1e-6); `test_self_heated_resistor_refuses_past_the_runaway_and_checks_a_dc_point` (12 V at −250 ppm/K refused, runaway
11.547 V; `check(6.0)` refused, `check(4.6)` = `steady(U=4.6)`). Both fail before. (Without `hmax` the ramp's three
crossings fell in one step and only `over_hot_spot` was recorded — S1(a) seen from the parts; the test sets
`hmax = 5e-3` so that it does not depend on S1, and S1's own tests cover that.)

### P2 — dielectric absorption [useful]

*Reproduced*: 1 µF, 10 V for 60 s, 5 s through 1 Ω, opened: 0.000 % after 60 s (the τ grid ended at 0.32 s).

*Sources* (downloaded, grepped): WIMA's PET page (wima.de/en/?p=6776, sha256 aaef05cb…) «Dielectric absorption in % at
+23°C: 0.20 to 0.25»; WIMA's «Basic technical data of capacitors» gives the method: «The standard MIL-C-19978 describes
the measuring method…», charged 15 minutes, «discharged over a resistance of 50 Ω … removed … after 10 sec», the
«"regained voltage" is measured after a period of 15 minutes with a high ohmic (Ri > 10000 MΩ) millivoltmeter», and the
effect «is largely independent of the capacitance of the capacitor and the thickness of the dielectric».

*Fix*: nine slow branches τ = 1 s … 10⁴ s, two per decade, each ΔC = `DA_DELTA`·C(1 kHz) — a log-uniform spectrum, an
assumption stated — as fixed columns inside the 5 Hz–100 kHz NNLS, so the fit accounts for them. **Fitted**:
`DA_DELTA` = 6.938·10⁻⁴, by bisection, so that WIMA's method in closed form (`MKS4Capacitor.absorption`, matrix
exponentials) on the typical 1 µF part with a non-loading meter gives the band's middle, 0.225 % (the band's ends:
6.16·10⁻⁴ and 7.71·10⁻⁴). Implied low-frequency loss π·δ/ln 10 = 9.5·10⁻⁴; ΣΔC 0.62 % of C. By the printed method
(10 GΩ meter): typical parts 0.110 % (0.1 µF: 10 GΩ × 0.1 µF = 1000 s discharges it) to 0.223 % (10 µF); the sheet's
bounds (minimum R_ins) 0.057–0.176 %. Before → after (1 µF, the method): 0.000 % → 0.209 %.

*Test* `test_mks4_dielectric_absorption_by_wimas_method`: the closed form 0.225 % (non-loading, 1e-3), 0.209 % with the
10 GΩ meter (inside 0.20–0.25 %); the circuit solver running the whole protocol (switches, 1260 Ω charge, 50 Ω for
10 s, 10 GΩ meter, 1810 s) agrees with the closed form to 3.4·10⁻⁶ at reltol 1e-6. [neutral] That run takes 5069 steps
(24 s), many for a slow RC network: a note for the integrator (step growth).

### P3 — the default individual and the HF losses

*Reproduced*: with the sheet's maxima C′ falls 4.4 % from 1 to 100 kHz (0.1 µF), Kramers–Kronig agreeing; WIMA's
general guide reads about 55 % of the maxima; R_ins·C 3000 s against the guide's ~10⁵ s.

*Fix*: the world chooses `MKS4Capacitor(..., losses="sheet" | "typical")`; the default `"sheet"` (the sheet's maximum
tan δ and minimum R_ins, the worst individual) is stated in `describe()` (`losses`, `losses_title`, `R_s`,
`absorption_branches`, `dispersion`). `r_ins_factor` keeps its meaning (a multiple of the sheet's minimum, ≥ 1), its
default now the chosen losses' value; `tan_delta_fraction` scales the dielectric part only. A **series resistance**
R_s from the sheet's own impedance curves (the self-resonance minima |Z|_min, an upper bound of R_s; `MKS4_Z_MIN`, plus
the second minima PCM 7.5 0.015 µF 0.1775 Ω and PCM 10 1.5 nF 0.3728 Ω): 0.0945 Ω (0.1 µF) down to 0.0397 Ω; the
dielectric target is the printed total minus 2πf·C·R_s; `tan_delta_total`; `impedance(..., rs=True, leakage=True)`;
`elements(..., rs=False)` (off by default like `esl`: each adds a stiff mode). The **typical** individual: the tan δ
guide «Example: MKS 4, 0.1µF/400VDC» read from the raster (44.1/75.9/161.9·10⁻⁴ at 1/10/100 kHz) taken as the film's
loss for every capacitance (stated), its own R_s 0 (over the 0–0.074 Ω its slope allows, WIMA's separate capacitance
guide only weakly prefers 0: rms 0.130 % vs 0.151 %), R_ins·C 7.58·10⁴ s at 20 °C from the IR guide (conflict recorded:
WIMA's comparison table says 10 000 MΩ·µF). **Dispersion stated**: C′ from 1 to 100 kHz −4.04 % (sheet bounds, 0.1 µF),
−2.26 % (typical), WIMA's capacitance guide −2.42 %; at 50 Hz +1.03…+1.26 % (sheet bounds), +0.58 % (typical).

*Tests*: `test_mks4_series_resistance_from_the_sheets_impedance_minima`, `test_mks4_typical_losses_lie_within_the_sheets_bounds`
(13 parts), `test_mks4_typical_dispersion_against_wimas_capacitance_guide` (Kramers–Kronig from the typical network
against the independent ΔC/C guide, 0.25 % at 100 Hz–100 kHz; measured rms 0.13 %, max 0.21 % at 50 kHz),
`test_mks4_network_fits_the_sheet` (the total within 1 % of the maxima; measured 0.8 %).

### P4

`validity` and the docstring: the whole film is taken at its hot-spot temperature, so the self-heating drift is an upper
bound (the film's mean is cooler).

### M1 — the 87V's AC current below its valid fraction [error in earlier]

*Reproduced* (c07 (b)): 4 % of the 400 mA range ±0.36 mA and 10 % of the 10 A range ±0.03 A, no flag. The Users Manual
(May 2004 Rev. 1, sha256 e85a96fd…), footnote 2 of the AC current table: «AC conversions for Model 87 are ac coupled,
true rms responding, and valid from 3 % to 100 % of range, except 400 mA range (5 % to 100 % of range) and 10 A range
(15 % to 100 % or range).»

*Fix*: `_AC_VALID` (the full quotation beside it), `Multimeter.valid_fraction(quantity, range)`, the flag
`below_valid_fraction` (was `below_3_percent`; no world reads the flags), the note «no specified accuracy: the reading
is below {p} % of its range (the manual specifies this AC range from {p} % to 100 % of range)», the conflicts text. The
83V keeps its accuracy below 200 counts (its own footnote) and has no valid fraction. After (c07 (b) rerun): 4 % of
400 mA and 10 % of 10 A → «unspecified» with notes 5 % and 15 %; 6 % and 20 % keep their accuracy. Test
`test_the_87v_ac_amperes_are_valid_from_their_ranges_fraction` (all six current ranges at 0.8× and 1.2× their limits).

### M2 — the micrometer's band [error in earlier]

The reading's band is the indication's MPE (±2 µm) plus half a graduation (±5 µm), ±7 µm, the worst-case sum of two
bounded errors (the class docstring says why). After (c07 (c)): the true 0.3549 mm lies inside «0.35 ± 0.007 mm»;
worst over 0.300–0.400 mm: inside. The test sweeps 10 001 diameters (fails before).

### M3 — the default frequency [error in earlier]

`read_ac(..., *, frequency)` is required (> 0, else `instrument.bad_setting`; missing: TypeError): the window's length
is not the signal's period (five 50 Hz periods read as «10 Hz», no specified accuracy). The only world caller, s32,
already passes `frequency=B.F_MAINS`; the tests that relied on the default pass 50 Hz. Test
`test_an_ac_reading_needs_the_signals_frequency`.

### S1 — device events missed [error in earlier]

*Reproduced* (c04 (d)): a 1 µs source ramp drives the cell from discharge to 14 A of charge: only «beyond_data» at
157.8 ns, «charging» lost, `flags["charging"]` False; a cell shorted from t = 0: no event (both starts).

*Fix* (`circuits.py`):
- (a) `_crossings` returns every event function with g0 < 0 ≤ g1 in the step, ordered by its linearly estimated
  crossing time; `_locate_all` locates the earliest by regula falsi (`_locate`, unchanged), takes the crossings again
  from the step's start at the shortened end, and locates any other that has crossed by then — until every event that
  crosses in the step crosses within the last located bracket; after `_accept` all of them fire, in their order. With a
  single crossing the steps and the event are as before (the same `_locate` call); the old `_crossing` remains (the
  earliest crossing or None).
- (b) `_rest_events`: before the first consistent initialisation the left values are the event functions at the
  de-energised state (every unknown 0), so `_restart`'s jump logic fires at t0 every event that is negative at rest
  and ≥ 0 at the start; one that is ≥ 0 at rest too (a «within the data» or «desaturation» return) does not fire; an
  element whose events are not defined at zero gets none at the start.

*Tests* (`test_circuits.py`, all three fail before): `test_several_events_crossing_in_one_step_are_all_located_and_fired_in_time_order`
(two monitors on a 1 ns ramp: «over» at 1 A at 0.2 ns, then at 3 A at 0.6 ns, each within 1e-6 relative; before only
the 3 A one, first in the element order); `test_events_already_true_at_the_start_fire_at_t0` (5 A through a 3 A monitor
from t = 0, DC and zero starts: «over» at t0 once; its «under» return not fired); `test_the_cells_events_in_one_step_and_at_the_start`
(the review's two cases with the E91: «charging» then «beyond_data» inside the ramp, both flags set; the short from t =
0 «beyond_data» at t0 for both starts). `test_an_event_that_cannot_be_located_is_a_coded_refusal` now patches
`_crossings`. The existing jump-event tests pass unchanged.

### S2 — the hysteresis energy and the tolerance [neutral]

c03 (a) rerun with the new cells, against reltol 1e-7: −2.0·10⁻⁴ (reltol 1e-5), −1.1·10⁻³ (1e-4), −8.3·10⁻³ (1e-3); the
ledger's relative residual 4.1·10⁻⁵, 1.8·10⁻⁴, 4.0·10⁻⁴ does not show it. Stated in `iron_core.py` («In the circuit»):
the commit takes each accepted step as a monotone move of H, the ledger cannot see this part, a world that shows the
loss per cycle runs at reltol ≤ 1e-5 or states the accuracy (→ W46).

### T1 — tests that can catch a transcription [useful]

- Locks renamed and documented as such: `test_pr02_values_regression_lock`, `test_mks4_values_regression_lock`,
  `test_rheostat_values_against_the_sheet_and_regression_lock`; the cell's
  `test_100ms_resistance_locked_to_the_fig2_table_and_checked_against_fig11`.
- Typed from the documents with page references, not from the modules: `test_pr02_against_the_sheet_as_printed`,
  `test_mks4_against_the_sheet_as_printed` (a `SHEET` dict of source lines: Vishay 28729 pp. 1, 2, 8; WIMA MKS 4
  pp. 1, 2; PHYWE p. 3); `test_read_back_against_the_documents` (the cell: fig. 2's points read by eye from 300–400 dpi
  rasters, fig. 10's «1 Sec Ri» at 0/20/40/53 h, fig. 10's end, the sheet's 2000 mA); `test_ld_coils_against_the_shop_pages_as_printed`
  (LD's «Technical data» lines).
- Against the documents themselves (scripts in `sources/explore_EX4_2026-12-07/`): `ex4_transcriptions_check.py` —
  AHTT Table A.6 (24 rows, 120 values, 0 mismatches), the 87V's valid-fraction footnotes (4), ISOTAN's wire table,
  physical line and reference row (17), Cogent's coercivities (2), LD's coils (20): 0 mismatches; `ed4_quotes_check.py`
  (Vishay, WIMA, PHYWE: 67 quotations, 24 test lines). **Mutation checks**: an LD coil's R 2.5 → 2.4 Ω and air's µ at
  300 K 1.854 → 1.845 in a module copy are each reported (1 mismatch, exit 1); PR02's R_th 57 and MKS 4's tan δ 18·10⁻³
  in a module copy fail the two as-printed tests. The 87V AC volts table was checked cell by cell against the rendered
  supplement by the review (c07 (a), 31 cells) and is typed independently in the test's `ACV87`; LD's loop by the
  review's raster re-digitisation (c02) and `ek_core_loop_dense.py`.

### L1 — translations

The PHYWE quotation in Russian with the original in parentheses («…напечатано «не превышайте наибольший номинальный ток
(0,95 А)» (в оригинале: «Do not exceed the maximum rated current (0.95 A)») рядом с таблицей…»); «табл. A.6
Линхардов» → «табл. A.6 учебника Линхардов» (both entries). Every new or changed msgid of the five modules has its
Russian entry (`test_i18n_engine` passes).

---

## The existing worlds: equivalence

`response_checks/run_points.py` runs every grid point of a world's atlases headless through
`visualizations/site/atlas.py`'s `run_point` and hashes every message (sha256); `compare.py` compares two runs. «base»
is the copy of the working tree taken before the first edit; «work» the edited tree (after S1, M1–M3, K1, the cell and
the parts).
- **s26_lamp_circuit, all points**: 627 points, **627 identical** (603 run, 24 refused in both).
- **s32_ac_filter, all points**: 186 points, all differ — **intended**: one point's messages dumped from both trees
  differ in one field only, the `engine` list's `instruments_electric` `conflicts[3]` msgid (its text now names the
  valid fractions 3/5/15 % and the micrometer's half graduation, M1/M2). With that one text reverted in a copy of the
  edited tree, **186 of 186 are identical** to base: no reading, note, waveform or number of s32 changed (s32 reads AC
  volts with an explicit 50 Hz, so M1/M3 change nothing it computes).
- **u45_power_electronics, a sample**: the transformer atlas every 12th point, **6 of 6 identical**; the inverter, soft
  and lab.inductances atlases every 3rd point (12 points): base done, the edited tree's run was still going when this
  response was closed (each point takes minutes on the loaded host) — see «Open at the close».
- No other world uses the changed modules (`circuit_parts`, `cell`, `iron_core`, `resistance_wire`; grep of
  `visualizations/`), and the S1 change produced no event difference in the worlds run.

## Test suites

- Targeted, after all edits: `test_iron_core.py` + `test_magnetostatics.py` 45 passed; `test_instruments_electric.py`
  140 passed; `test_circuits.py` + `test_cell.py` + `test_circuit_devices.py` 138 passed; `test_circuit_parts.py` 90
  passed; `test_i18n_engine.py`, `test_codes.py`, `test_layers.py`, `test_boundary.py`, `test_licences.py` 480 passed.
- The full engine suite (`cd /lf/lfphys && python3 -m pytest -q`, Docker, the live tree read-only, after all edits):
  **3760 passed, 23 skipped**, 4 warnings, in 1 h 31 min (the host was loaded).
- The working tree also holds other sessions' uncommitted edits made meanwhile (`thin_wires.py`, `test_thin_wires.py`,
  `STATUS.md`): not this processing's.

## Open at the close

The u45 inverter/soft/lab.inductances sample on the edited tree was still running (processing notes of the session;
the integrator should rerun `response_checks/run_points.py` for u45 with `--atlas inverter --atlas soft --atlas
lab.inductances --every 3` on both trees before committing).

## For the integrator (I4)

1. **The design, K3** (AGENTS.md §3 rule 12; a dated note, the text in the design's language):
   - §0 item 3 and §2.1 «The model.»: «[2026-12-08, after step E-K and review R-E4a] The core is not modelled by the
     Jiles–Atherton equations but by the energy-based (dry-friction pinning) hysteresis model of Bergqvist (1997) and
     François-Lavet et al. (2013) with Jiles and Atherton's Langevin anhysteretic per cell
     (`theories.models.iron_core.PinningHysteresis`; 58 cells fitted to LD's loop, weighted rms 1.13 of the
     digitisation's resolution; below 50 A/m a uniform density of pinning fields, Rayleigh's law, ν = 1.03·10⁻⁵
     T·m²/A² fitted to ±50 %). Why: on this loop the classic JA equations' minor loops drift (−0.185 T over about eight
     cycles) and their energy balance is not a state function's (`sources/explore_EX4_2026-12-07/ek_ja_compare.txt`);
     this model's dissipation is ≥ 0 on every path, its minor loops close after one cycle and the stored and dissipated
     energies are known at every step, so the run's ledger carries the hysteresis loss. Minor loops and the
     small-amplitude loss are its prediction. The owner's decision is pending (STATUS).»
   - §2.7, the two JA rows become: «energy-based model: the anhysteretic limit κ → 0 is Langevin's
     (`test_anhysteretic_limit_kappa_to_zero_is_langevin`); the energy balance on random paths with dissipation ≥ 0;
     minor loops closed with the closed-form area; Rayleigh's law at small amplitudes (9 %)» and «the core in the circuit
     against a step-by-step forward evaluation of the material along the imposed flux (current within 1e-5 of its peak,
     the cycle's loss within 1e-6 of the closed form), instead of SciPy Radau on JA's ODE».
   - §7 item 2: «minor loops the Jiles–Atherton model's» → «minor loops and the small-amplitude (Rayleigh) loss the
     energy-based model's prediction; the Rayleigh region's density assumed».
   - §2.2/§4.3 «what follows» (C1/C2): the fresh E91 at 21 °C on 10 Ω reads 1.6004 V at 1 ms and 1.5845 V at 1 s (was
     1.6106; the design's estimate 1.4551 V); E(0) = 1.6145 V (was 1.6411 V); R0 0.0830 Ω, r(0.1 s) 0.1373 Ω, r(1 s)
     0.1886 Ω unchanged; a 0.03 Ω short at t0 14.28 A. The other figures of E-Cell's `s27_numbers` table (half cell, 1 Ω,
     the short through the meter) are about 26 mV lower for the fresh cell and must be regenerated with the new `E91`.
     «About 1.5 volts» is a round figure that the handbook's own curves contradict (1.581–1.593 V).
2. **STATUS** (new entries, «C-L1-style» one place):
   - *The owner's question* (K3; to put with the S46 delivery; E-K's wording, with the review's assessment): «Модель
     сердечника: в проекте было записано «модель Джайлса — Атертона». Её классические уравнения не замыкают частные
     петли (на нашем сердечнике дрейф 0,185 Тл за ~8 циклов) и не имеют энергии как функции состояния. Взята
     энергетическая модель того же физического смысла (закрепление доменных стенок как сухое трение; Bergqvist 1997,
     François-Lavet и др. 2013): потери ≥ 0 на любом пути, частные петли замыкаются, запасённая и рассеянная энергия
     известны на каждом шаге; при малых амплитудах — закон Рэлея (принята равномерная плотность полей закрепления ниже
     50 А/м, коэффициент подогнан по петле с точностью около ±50 %). Рекомендация (и ревью R-E4a): оставить её; JA —
     только как сравнение в `ek_ja_compare`.»
   - *Idealisations* (iron core): the Rayleigh region's uniform density below 50 A/m is assumed, its ν fitted only to
     about ±50 % (the drawn initial curve: (1.5 ± 0.8)·10⁻⁵; the model 1.03·10⁻⁵ T·m²/A²); lossless below 0.12 A/m; the
     law within −8.4/+6.8 % (0.5–40 A/m). The committed hysteresis energy depends on the run's tolerance (S2): 2·10⁻⁴ at
     reltol 1e-5. [weakens] the cell (C1): the published 1 s resistances (fig. 10: 0.130 and 0.155 Ω) and fig. 2's 0.137
     Ω at 100 ms cannot both hold for an RC network; the model keeps fig. 2 and fig. 1's shape, so r(1 s) is 22–45 % above
     them; the fresh cell's start rests on fig. 10's first pulse and an E(Q) knot at 0.02 A·h (E-Cell's open item (c)
     stands). [error in earlier] E(0) 1.641 → 1.614 V; the DC point (C2). The parts: MKS 4's absorption spectrum
     log-uniform 1 s–10⁴ s (assumed), its amplitude fitted to WIMA's 0.225 %; the typical individual's tan δ is WIMA's
     0.1 µF example taken for every capacitance; R_s from the impedance minima is an upper bound.
   - *Engine behaviour changes* (S1, M3): a device event already true at the start now fires at t0 (its function negative
     at the de-energised state and ≥ 0 at the first consistent state); several events crossing in one step all fire in
     time order; `Multimeter.read_ac` requires `frequency`; the flag `below_3_percent` is now `below_valid_fraction`.
3. **`sources_checked.txt`**: the E91 sheet is obtained (EBC-1102Q at
   courses.egr.uh.edu/ECE/ECE2100/Archive/Spring%202024%20Honors/E91.pdf, sha256 9283de2b…; EBC-1102P at
   www.farnell.com/datasheets/1968873.pdf, 4765c4f7…), no longer «NOT OBTAINED»; add WIMA's PET page
   (wima.de/en/?p=6776, aaef05cb…) and the knowledge-base page «Basic technical data of capacitors» (the absorption
   method), the Fluke Users Manual (e85a96fd…) for the AC current footnote, and the new scripts of
   `explore_EX4_2026-12-07/` (`ek_*`, `ew_*`, `ecell_*`, `ed4_*`, `ex4_transcriptions_check.py`) in its file list.
4. **README/PLAN/LAYERS**: the modules' catalogue entries should mention `iron_core.RAYLEIGH`/`rayleigh_constants`,
   `MKS4Capacitor(losses=…)`, `SelfHeatedResistor.check`, `Multimeter.valid_fraction`; PLAN EX4 «R-E4a processed
   2026-12-08». No new layer, no new module.
5. **R-E4b's `iron_core.py` diff** («apply after R-E4a's processing», its RESPONSE) is applied by this processing:
   nothing left to apply. Its numbers stand: the refit changes the initial curve by ≤ 1.0 mT above 60 A/m (5.6 mT at
   30 A/m).
6. [neutral] The MKS 4 absorption protocol takes 5069 steps over 1810 s at reltol 1e-6 (24 s): the solver's step
   growth on a slow RC network might be looked at (not a defect: the result agrees with the closed form to 3.4·10⁻⁶).

## For the worlds (W46, W24, W25, W27)

- **W46 (S46, the iron core)**: the core now obeys Rayleigh's law at small amplitudes (the LC ring's decrement falls
  smoothly to the copper + eddy floor, no switch-off at 3.7 A/m); a run is about 1.6× slower than with the old cells
  (58 cells); a world that shows the loss per cycle runs at reltol ≤ 1e-5 (2·10⁻⁴) or states the loss's accuracy (S2);
  the drawer's validity: «below 50 A/m a uniform density of pinning fields is assumed (Rayleigh's law, fitted
  coefficient), lossless below 0.12 A/m»; the owner's question above goes with the delivery. `read_ac` needs
  `frequency` (M3). Device events true at t0 now fire at t0 (S1): a transformer started beyond its drawn loop records
  «saturation» at t0.
- **W24 (S24, Ohm's law and the wire)**: the PR02 records `over_U`, `over_P`, `over_hot_spot` and refuses the run at the
  film's 250 °C (`data.out_of_range`, `exc.data["t"]`); a DC operating point must call `element.check(v)`; «a 2 W
  resistor on 15 V» is now refused, not computed — show the refusal's reason. The wire's ledger row balances by
  construction (W1): if the ledger is shown, say that the thermal balance is tested elsewhere. The micrometer's band is
  ±7 µm (MPE + half a graduation).
- **W25 (S25, connections)**: the parts as for W24; `MKS4Capacitor(losses="sheet" | "typical")` is the world's choice
  (default the sheet's bounds) — say which; `elements(rs=False, esl=False)` by default; with absorption 22 branches for
  1 µF. The 87V's AC current: 5 % on 400 mA and 15 % on 10 A (M1).
- **W27 (S27, the cell)**: `start="dc"` is a rested cell connected at t = 0 (a load present at t0 draws its
  R0-limited current); `describe()["R_dc"]` is the resistance after hours of settling, not the DC point's; «beyond_data»
  of a short from the start is recorded at t0; «charging» and «beyond_data» in one step both fire; the fresh cell's first
  minutes rest on the refitted E(0) (fit residuals up to about ±10 mV, fig. 12 at 0.39 h −36 mV); the 10 Ω check reads
  1.585 V at 1 s and the drawer states the handbook's «about 1.5 volts» conflict with its numbers.

**Closed by the integrator (2026-12-08):** the u45 sample of «Inverter», «Soft switching» and `lab.inductances` (12 points) on the edited tree against the copy before the edits: 12 of 12 identical (sha256 per point), every status ok.
