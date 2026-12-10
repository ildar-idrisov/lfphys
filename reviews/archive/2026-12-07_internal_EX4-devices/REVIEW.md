# Internal review R-E4a: EX4's circuit devices and instruments (working tree against 4f0a988)

**Status: awaiting processing.** The reviewer does not process this review (`reviews/README.md`, `AGENTS.md` §3 rule 6).

**Scope.** Only what is new since commit 4f0a988 in the uncommitted working tree:
- new files: `theories/models/iron_core.py`, `cell.py`, `resistance_wire.py`, `circuit_parts.py`,
  `core/data_alloys.py`, and their tests;
- changes in `instruments_electric.py`, `theories/approx/circuits.py` (the commit hook, events at a
  re-initialisation, the periodic refusal), `circuit_devices.py` (the mode pass-through, the parts in `DEVICES`),
  `codes.py` / `test_codes.py`, and the new entries of `lfphys/locales/ru.json`.

Out of scope: `core/em/magnetostatics.py` (review R-E4b), the player's schematic and the worlds. Code that is not new
was read only where the new code depends on it: `_crossing`/`_locate`/`_accept` in the solver, `Transformer`, `Reading`.

**Method.**
- Docker image `lfphys-viz`, `--memory 8g --cpus 4`, `LFPHYS_NO_GPU=1`, run as the user.
- The repository is mounted read-only at `/lf`. Containers are named `lf-ex4-rea-*`; `drun.sh` is the wrapper and
  `run.sh` reruns everything.
- The host CPU has no AVX-512; numpy is 2.4.6, scipy 1.17.1.
- Every script `c0*.py` in this folder takes `--help`, and its output is the `.txt` of the same name.
- I formed my view of the code before I read the implementers' notes. I took none of their claims on trust: where the
  notes and my measurement differ, this review says so (K1).

**The suites pass.** The engine's suites for these modules pass: 399 tests (`c00_engine_tests.txt`). For the existing
electricity worlds' tests (u45 and u46 pass; s26 and s32 pass as far as the time allowed, with no slowdown against
4f0a988), see S3.

**Documents downloaded for this review.** Each was fetched with a generic client name, with no personal identifier in
any request, into a folder outside the repository, and read as data. The sha256 prefixes are of the copies read:
- LD instruction sheet 562 11: `600bc0739b6de815`, the prefix the code cites.
- The LD shop pages of 562 13, 14, 15 and 18.
- ISOTAN: `cd514615eb9817b8`.
- DKI CuZn37: `b1c813926a825e96`.
- Matthey CuZn37: `5c201e50a110c75e`.
- Vishay PR01/02/03: `1b65216400497850`.
- WIMA MKS 4: `26b7a4345799fcc0`.
- WIMA's PET film page (`wima.de/en/?p=6776`) and its graphs.
- PHYWE 06110-03: `e363911818ef16a6`.
- Mylar Table 1: `92790f6f7a459f3f`.
- Energizer bulletin: `19c8dc9430dd916c`.
- Energizer handbook: `03dcd59e7cc2ebb9`.
- Cogent NOFP: `fbb6deddf75136f6`.
- Lienhard AHTT v6.00: `d318176a9cac997d`.
- François-Lavet et al. 2013 postprint (ORBi).
- Fluke 80 Series V Calibration Manual Supplement, Issue 4 (`539fc26919259685`); the Calibration Manual
  (`4b137ed05b9f3bce`); the Users Manual (`cd0c82adcfe6e3f2`).
- Tektronix AFG1000 data sheet, revision 75W-60160-0 (2015). The code cites revision -3.
- TDS1000B/TDS2000B User Manual 071-1817-02: `136ee7c8fc292e98`.
- E3610A–E3612A manual: `42083c378705df7c`.

Not obtained: the E91 data sheet (`data.energizer.com/pdfs/e91.pdf` returns an HTML page, as it did for the design).

Severity: **error** / **should-fix** / **nit**.

---

## Findings

### K: the iron core (`iron_core.py`)

**K1 (should-fix). At small amplitudes the fitted core's hysteresis is a staircase that comes from the fit's grid,
not a Rayleigh-like law.**
- *Claim.* The implementers' notes describe the model's small-amplitude behaviour as «Rayleigh-like: the loss grows as
  B̂³ at small amplitudes». The design (§2.1) takes the minor loops as the model's prediction.
- *Evidence* (`c01_core_model.txt` (c)). The fitted cells with J_s > 0 have pinning fields 0, 5, 30, 55, 60 … A/m. A
  cell with pinning κ moves only when the swing exceeds 2κ. So for symmetric loops about the demagnetised state:
  - Below Ĥ = 5 A/m (B̂ ≈ 9 mT) the core has **no hysteresis loss at all**.
  - From 5 to 30 A/m only the κ = 5 cell (J_s 0.0325 T) moves. The loss per cycle is 0.027, 0.053, 0.081 and
    0.132 J/m³ at 10, 15, 20 and 30 A/m, about ∝ Ĥ¹·¹ rather than Ĥ³.
  - The hysteresis Q = 2πW/ΔW *rises* with amplitude, 21.9 → 42.0, and then falls to 8.7 at Ĥ = 40 A/m, where the
    κ = 30 cell starts to move.
  - Rayleigh's law, through the 40 A/m point, would give 0.020 J/m³ at 10 A/m (0.027 here) and 0.0025 at 5 A/m (0 here).
- *Evidence in the circuit* (`c03_core_circuit.txt` (c)). A free ring of 562 15 with 1 µF:
  - At Ĥ 13–30 A/m the logarithmic decrement per cycle is 0.28–0.34.
  - From Ĥ = 3.7 A/m down it is **0.1706 exactly**, which is the winding plus the eddy currents alone (0.1705–0.1706
    computed). The hysteresis's share switches off abruptly.
- The implementers sampled B̂ 0.05 and 0.1 T only, which falls on both sides of the κ = 30 step.
- *Fix.* Regularise the fit's low-κ distribution, so that the Preisach-like density is smooth near κ → 0:
  - a penalty on the second differences of J_s along κ, or a dense set of small κ with a common a; or
  - a Rayleigh-region datum for a 0.5 mm non-oriented steel from a cited source.

  Whatever is chosen, state in `validity` (and in S46's drawer) the amplitude below which the core is lossless, and
  remove «Rayleigh-like» from any text that reaches the owner.

**K2 (should-fix). The evidence for the choice of model and for the κ grid's limit is outside the repository.**
- *Claim.*
  - `iron_core.py`'s docstring: «The classic equations' behaviour on this core is computed beside it in the step's
    notes (fitted to the same loop: their minor loops drift)».
  - `ABOUT["conflicts"]`: «on the same loop their minor loops do not close».
  - The `LD_CELLS` comment: «step E-K's notes: the fits with κ ≤ 600, 800, 965 A/m side by side».
- *Evidence.* No such script or output is in `lfphys/sources/` (`ls lfphys/sources/explore_EX4_2026-12-07/`: only
  the design's four scripts). By `AGENTS.md` §3 rule 11, a computation that the repository cannot reproduce is a
  hypothesis.
- *Fix.* Commit the Jiles–Atherton comparison and the κ-limit fits, with their outputs, to
  `lfphys/sources/explore_EX4_2026-12-07/` before the batch is committed, or word the claims as hypotheses. The same
  holds for the cell, the alloys and the parts (C3).

**K3 (should-fix). The design and the documents still say Jiles–Atherton.**
- *Evidence.* Design §0 item 3, §2.1 «The model.», §2.7's rows «Jiles–Atherton: the anhysteretic limit» and
  «Jiles–Atherton in the circuit … SciPy Radau», and §7 item 2 («minor loops the Jiles–Atherton model's»). `STATUS.md`
  has no entry for the change, and the owner has not decided.
- *Fix* (`AGENTS.md` §3 rule 12). Add a dated note to the design (§2.1, §2.7, §7) that names the model used and the
  tests that replaced the two JA rows (my reading: the anhysteretic limit; the circuit against a step-by-step forward
  evaluation along the imposed flux, instead of Radau). Record the open owner question in `STATUS.md`. My assessment
  for that question follows.

**K4 (nit). The saturation extrapolation is a few per cent low.**
- *Evidence* (`c01` (d)). The fitted model's anhysteretic B at 10 kA/m is 1.730 T (ΣJ_s 1.836 T). Cogent's 0.50 mm
  grades print 1.77–1.85 T at H = 10 000 A/m (NOFP «Typical magnetic properties at 50 Hz», checked).
- *Fix.* Add «at 10 kA/m 2–6 % below typical 0.50 mm grades» next to «beyond it extrapolated» in `validity`. It
  matters only for an inrush or saturation run.

**Assessment of the choice of model: energy-based dry-friction instead of Jiles–Atherton.**

On the evidence, the change is **sound, and better suited to this bench than the design's JA**. The basis is three
measured properties of the model and one source read in full.

1. **The energy balance is exact and the dissipation is ≥ 0 on every path.**
   - This is the property that lets the run's ledger carry the hysteresis energy step by step.
   - Checked independently (`c01` (a)): on four random paths the work ∫H dB came from 2·10⁵ trapezoidal sub-steps, the
     dissipation Σκ|ΔJ| was summed on the same sub-steps, and the stored energy u_k = ∫h dJ_k was found by quadrature
     (not from the module's closed form).
   - The balance closes to 0.6–1.9·10⁻⁹. The closed form of w agrees with the quadrature to every printed digit.
2. **Minor loops close after one cycle, and their area equals the closed form `cycle_loss`.**
   - Checked: `c01` (b), four loops, including biased ones.
3. **B(H) is monotone (slope ≥ µ₀), so the flux-driven inverse is bracketed and robust.**
   - The fit is stable to rounding (C08: perturbations of 1 ulp and permuted columns give the same 35 cells, with
     branches within 6·10⁻¹⁵ T). An AVX-512 runner should therefore not break `test_fit_reproduces…`.
4. **The basis is read in full.** François-Lavet, Henrotte, Stainier, Noels & Geuzaine (J. Comput. Appl. Math. 246,
   243 (2013)): the postprint (ORBi, 2268/124340) was read. Its eqs. (6)–(9) and (19)–(23) are as cited, and the quoted
   «known at all times, and not solely after the completion of closed hysteresis loops» is in its abstract.
   - [neutral] That paper's anhysteretic is h = α atanh(J/J_s), not Langevin. The Langevin cells are this
     implementation's own choice (JA's anhysteretic). The energy argument holds for any monotone law, so nothing
     breaks.
5. **JA's minor-loop defect: source not read in full.** Carpenter's minor-loop result exists in OSTI's records (OSTI
   5340160 and 5814657, the abstracts as reported by a search; the full text was not read). Zirka et al. 2012 was not
   downloaded here. Their exact wordings are therefore unverified by this review.

**The costs of the choice:**
- **The small-amplitude behaviour depends on the fit's κ grid** (K1). JA's would depend on its k and c. Neither is
  measured for this core.
- **The model is scalar.**
- **No direct check exists of JA on this loop** (K2).

**Recommendation to put to the owner:** keep the energy-based model, with K1's regularisation and K2's evidence
committed.

### C: the cell (`cell.py`)

**C1 (should-fix). The model's own published checks at the bench's operating point are not stated, and it fails the
plainest of them.**
- *Evidence* (`c04_cell.txt`). Energizer's handbook says, under «Testing»: «In the case of a single cylindrical
  1.5 volt alkaline battery, the load would be approximately 10 ohms. A fresh (unused) battery will typically test at
  about 1.5 volts CCV», placing it «under load for one to two seconds». The model's fresh E91 on 10 Ω reads
  **1.611 V at 1 s** (1.627 V at 1 ms). The model is about 0.11 V higher.
- The same fresh cell's resistances:
  - r(1 s) is **0.189 Ω**, against handbook fig. 10's «1 Sec Ri» of 0.130 Ω (+45 %).
  - r(0.1 s) is 0.137 Ω, below the E91 sheet's «Nominal IR: 150 to 300 milliohms (fresh)», as quoted in a mirror copy
    of form EBC-1102P; C4.
- The design's S27 estimate («on a rheostat of 10 Ω the cell gives 0.1446 A at 1.4551 V») is now 1.611 V. The model's
  E(0) = 1.641 V and E falls 0.15 V within the first 0.05 A·h, so the first minutes of every S27 reading rest on the
  fit's start.
- *Fix.*
  - Add these three comparisons, with their numbers, to `ABOUT["conflicts"]` and to `test_cell.py` as stated checks.
  - Re-examine E(Q ≤ 0.05 A·h) against fig. 10's first points.
  - Update the design's §2.2/§4.3 «what follows».

**C2 (should-fix). The DC operating point under a load is a state no cell has.**
- *Evidence* (`c04` (c), (d)). In mode `"dc"` the state of charge is held fresh, and every branch, including the slow
  one (τ3 = 2.72 h), sits at v_k = R_k·i.
  - With 10 Ω connected, `start="dc"` gives U(0) = **1.506 V**, while a fresh cell connected at t = 0 gives 1.611 V
    at 1 s and 1.599 V at 60 s.
  - A 0.03 Ω short present at the start gives **1.77 A** under `"dc"` and 14.5 A from rest.
  - The DC state is the voltage of a cell that has carried the load for many hours (v3 = 0.106 V) yet has drawn no
    charge. From rest, the same 10 Ω gives 1.410 V after 1 h, with 146 mA·h drawn.
- *Fix.* In mode `"dc"`, hold the branch voltages at their rest values, v_k = 0, as held states (the way the state of
  charge is already held), so that the operating point is a *rested* cell just connected and only R0 limits the
  current at t = 0. Otherwise refuse a DC start with a load. State the choice in `ABOUT`. A world that closes its
  switch at t > 0 is not affected.

**C3 (should-fix). The fitted numbers cannot be reproduced from the repository.**
- *Evidence.* `cell.py` and `test_cell.py` cite `sources/explore_EX4_2026-12-07/ecell_digitise.py`, `ecell_fit.py`
  and `ecell_fit.txt`. None of the three is in the repository. Every fitted entry of `E91` (E(Q), R3(Q), C3, Ea, the
  fig. 1 fit, the R(T) and g(Q) tables) and the test's embedded digitised points have no script behind them in the
  repository.
- The same holds for:
  - `data_alloys` (ISOTAN's Graphs 1 and 2 «read from the vector drawing», «the EX4 E-W notes»);
  - `circuit_parts` (the PR02 derating and hot-spot lines, the MKS 4 self-resonance points, «step E-D4»);
  - `iron_core` (the densified `ex4_core_loop.py`; K2).

  For the loop, C02 below reproduces `LD_LOOP` independently. The other digitisations were not reproduced by this
  review.
- *Fix.* Commit the digitisation and fit scripts, with their outputs, into `lfphys/sources/explore_EX4_2026-12-07/` in
  the same commit (the implementers' notes already ask the integration step for it).

**C4 (nit).** `E91["basis"]` cites the E91 data sheet as sha256 `9283de2beb50e6dc…`, while the design and this review
could not obtain it from Energizer. Name the URL of the copy that was read. The two quotes appear in a mirror copy of
form EBC-1102P.

### W: the heated wire (`resistance_wire.py`, `core/data_alloys.py`)

No error found; see the «confirmed» list.

**W1 (nit).** The wire's ledger balances trivially: «relative 0.0» in `c05` (d), because the electric power is booked
as dissipated and the wire has no stored energy. The ledger therefore cannot catch an error in the thermal balance; the
Radau comparison does. Say so where a world shows the ledger for this element.

### P: the parts (`circuit_parts.py`)

**P1 (error). `SelfHeatedResistor` computes on silently far outside the sheet, and with a negative TCR it invents a
resistance past the thermal runaway.**
- *Evidence* (`c06_parts.txt` (c)). For a 10 Ω PR02, `steady()` refuses at 6 V («the film would exceed its maximum of
  250 °C»). The circuit element does not refuse:
  - At 6 V it gives a film at 274 °C.
  - At 12 V it gives 904 °C.
  - At 20 V it gives 2020 °C (26.7 W in a 2 W part).
  - With α = −250 ppm/K, the quadratic has no root above U = √(R20/(4|α|R_th)) ≈ 11.5 V. `_iv`'s floor
    `max(a² + 4cv², (1e-3 a)²)` then returns R = 5.005 Ω, half the part's value, at film temperatures of 2178–6014 °C
    by its own formula.
- A 2 W resistor across a 15 V lab supply is one of the wrong ways a Lab work bench allows, so this path will be taken.
- *Fix.*
  - Give the element an event or flag like the cell's `beyond_data`: the film above 220 °C (the hot spot), 250 °C (the
    film) and the derated power.
  - Past the runaway (no real root), refuse (`data.out_of_range`) instead of flooring.
  - Test both.

**P2 (should-fix). «Dielectric absorption» is claimed, but the network relaxes only within 0.3 s.**
- *Claim* (module docstring). «in a transient it relaxes (dielectric absorption)».
- *Evidence* (`c06` (b)). The fit's τ grid ends at 1/(2π·0.5 Hz) = 0.32 s. A 1 µF part charged to 10 V for 60 s,
  shorted 5 s through 1 Ω and then opened recovers **0.000 %** after 60 s. WIMA's PET page prints «Dielectric
  absorption in % at +23°C: 0.20 to 0.25».
- *Fix.* Either extend the network to time constants of seconds to minutes, fitted to the PET absorption value as a
  datum (cited), or remove the claim and state «no dielectric absorption beyond 0.3 s».

**P3 (should-fix). The default individual is the sheet's worst case, and the high-frequency maxima are all read as
dielectric loss.**
- *Evidence* (`c06` (a)).
  - With the maxima the network's C′ falls **4.4 %** from 1 to 100 kHz (0.1 µF), and the subtracted Kramers–Kronig
    integral of its C″ agrees, 4.4130 % against 4.4130 %.
  - WIMA's own «Dissipation factor change versus frequency, Example: MKS 4, 0.1 µF (general guide)» reads about
    0.0045, 0.0075 and 0.0155 at 1, 10 and 100 kHz: roughly 55 % of the maxima.
  - Above ~100 kHz WIMA's curve rises ∝ f, the signature of series resistance (WIMA's page gives a separate «ESR change
    versus frequency» graph), which a Debye network cannot represent without a KK-implied capacitance loss.
  - The default `r_ins_factor = 1` (R_ins·C = 3000 s) is about 30× below WIMA's typical insulation curve (~10⁵ s at
    20 °C).
- *Fix.*
  - Split the loss into a dielectric part (Debye, 50 Hz–10 kHz) and an ESR part for the high-frequency rise.
  - Make the default individual explicit in `describe()` as «the sheet's bound», or offer the general-guide curve as
    the «typical» individual.
  - State the resulting C′(f) dispersion.

**P4 (nit).** The PR02 uses the hot-spot temperature for the whole film's resistance. That is an upper bound of the
drift (the film's mean is cooler); state it as such in `validity`.

### M: the instruments (`instruments_electric.py`)

**M1 (should-fix). The 87V's AC current is given an accuracy where the manual says the conversion is not valid.**
- *Evidence* (`c07_meters.txt` (b)). Fluke's Users Manual and Calibration Manual say «AC conversions for Model 87 are
  ac coupled, true rms responding, and valid from 3 % to 100 % of range, except 400 mA range (5 % to 100 % of range)
  and 10 A range (15 % to 100 % or range).» The code quotes only the first clause and applies 3 % everywhere.
  `read_ac` returns ±0.36 mA at 4 % of the 400 mA range and ±0.03 A at 10 % of the 10 A range, with no flag.
- *Fix.* Use per-range thresholds (`below_valid_fraction`) and the full quotation in the note's text.

**M2 (should-fix). The micrometer's reading ± its error does not contain the true diameter.**
- *Evidence* (`c07` (c)). The reading is rounded to the 0.01 mm graduation and carries ±2 µm (the MPE). A true
  0.3549 mm reads «0.35 mm ± 0.002 mm», 2.9 µm outside its band; over 0.300–0.400 mm the worst case is 3.0 µm outside.
- *Fix.* Either add the half graduation (±5 µm) to the band, or read to the estimated 1 µm (the student's estimate
  between the lines) and state it. The MPE alone is the instrument's error, not the reading's.

**M3 (nit).** `read_ac`'s default frequency is 1/(t1 − t0). A window of five 50 Hz periods therefore becomes «10 Hz
lies outside 45 Hz to 2000 Hz — no specified accuracy». I hit this myself in `c07`'s first draft. With the new note this
now reaches the display text. Make `frequency` required where a bench reads several periods, or estimate it from the
signal's period.

### S: the solver's hooks (`theories/approx/circuits.py`)

**S1 (error). Device events can be missed, so a «beyond the data» flag that marks an extrapolation is silently lost.**
- *(a) Several crossings in one step.*
  - `_crossing` returns the first crossing in the element's order of events, and `_locate` brackets that one.
  - Another event function of the same step that crossed *earlier* is ≥ 0 at the located time. `_accept` then stores
    it in `_g_ev`, and it never fires.
  - `c04_cell.txt` (d): a source ramp of 1 µs drives the cell from discharging (0.24 A) to being charged at 14 A. The
    step locates «beyond_data» at 157.8 ns; «charging» (crossing at −1 mA, earlier) is never recorded, and
    `flags["charging"]` stays False while the cell is charged at 14 A.
  - `_restart`'s new docstring promises that every event crossing in one *jump* fires. Inside a step this is not so.
- *(b) Events already ≥ 0 at the start never fire*, because `g_left` is None in `__init__`. `c04` (d): a fresh cell
  shorted through 0.03 Ω from t = 0 (`start="zero"`) carries 14.5 A, and no «beyond_data» is recorded.
- *Fix.*
  - (a): in `_crossing`, collect every k with g0 < 0 ≤ g1 and locate the earliest (each by its own regula falsi, or
    linear estimates first). After the step, fire every k that crossed by then, in the order of their crossing times,
    as `_restart` already does for jumps.
  - (b): after the first consistent initialisation, record the events whose functions are already ≥ 0 (at least the
    `events_without_restart` kind, which only mark).
  - Add both cases to `test_circuits.py`.

**S2 (nit). Coarse steps: the committed hysteresis energy converges, and the ledger states the error.**
- *Evidence* (`c03` (a)). Relative to reltol 1e-7, the hysteresis energy over 0.1 s is:

  | reltol | relative difference |
  |---|---|
  | 1e-5 | −2.0·10⁻⁴ |
  | 1e-4 | −9.4·10⁻⁴ |
  | 1e-3 | −8.3·10⁻³ |

  The ledger's relative residual (5.6·10⁻⁴ at 1e-3) does not reveal this part, because the commit's energy is
  consistent with its own state.
- *Fix.* A world that shows the core's loss per cycle should run at reltol ≤ 1e-5, or say the loss's accuracy.

**S3 (no finding; checked).** The jump-event change can alter only elements whose event functions are algebraic: the
cell's current. The fuse, filament and transformer events are functions of states (I²t, temperature, flux), which a
re-initialisation holds. No element before EX4 has `commit`, `snapshot` or `restore`, in the engine or in
`visualizations/` (searched), so the periodic refusal and the commit loop leave the existing worlds unchanged by
construction.

The worlds' own tests, rerun (`c00_world_tests.txt`):
- u45 and u46 pass: 11 passed with 16 skipped, and 20 passed.
- s26 and s32 passed every test (36 and 11) until the time limit cut them inside their «every grid point builds»
  tests.
- One of those, s26's `[lab.iu]`, was run on the base commit (git archive of 4f0a988) and on the working tree side by
  side. Both pass, in 3179 s and 3190 s: the slowness predates EX4, and this change does not slow it.
- The rest of s26's and s32's grid tests were not completed by this review.

### T: the tests

**T1 (should-fix). Several tests cannot fail on the errors they appear to guard against, and three claims have no
test.**
- `test_pr02_values_read_back` and `test_mks4_values_read_back` compare the module's constants with the same literals.
  `test_temperature_and_the_e91_magnitude`'s first assertion reproduces fig. 2 by construction (the capacitances are
  scaled so that r(0.1 s) follows R(T)).
- None of these can detect a wrong transcription. Only a check against the downloaded text can (C3), and this review's
  `c02`, `c05` (a), `c07` (a) are such checks for the loop, the air table and the 87V table.
- Missing tests: S1 (several crossings in a step, an event at the start); P1 (the element beyond the sheet); P2 (the
  claimed dielectric absorption).
- *Fix.* Rename the read-back tests as regression locks. Commit the transcription checks against the downloaded texts
  as scripts in `sources/` with the files' hashes. Add the three missing tests.

### L: the translations (`lfphys/locales/ru.json`)

**L1 (nit).** Every msgid of the eight modules is present, and their placeholders agree (`c09_i18n.txt`: 0 missing,
0 mismatches). The Russian reads well and the terms are right («шихтованный сердечник», «частные петли»,
«безгистерезисная кривая», «короткозамкнутая обмотка»). Two small points:
- the conflicts text of `circuit_parts` keeps an English quotation, «Do not exceed the maximum rated current
  (0.95 A)», inside the Russian (rule 13: no words of another language). Give it in Russian, with the original in
  parentheses if wanted;
- «Табл. A.6 Линхардов» is awkward; «табл. A.6 учебника Линхардов» or «Lienhard & Lienhard, табл. A.6» reads better.

The other Latin words `c09` lists are titles of documents, proper names and API tokens («terminals», «uA», «ohm»),
which may stay.

---

## Confirmed (checked and found right)

**The iron core.**
- LD's loop: **independently re-digitised** from a 1200 dpi raster (`c02_ld_loop.txt`; ticks fitted to ≤ 1.9 px).
  - `LD_LOOP` agrees to 0.55/0.52/0.25 A/m rms (max 3.2 A/m) on the three branches.
  - Coercivity ±80.3 A/m (code 80.4/80.5), remanence ±0.356 T (code 0.3545), µr(120 A/m) 2543 (code 2539), largest µr
    2587 at 108 A/m (code 2577 at 106.5).
  - The loop area over |B| ≤ 0.85 T is 329.2 J/m³ (LD_LOOP 329.5). The «[error in earlier]» correction of the design's
    remanence is right.
  - The fitted model against this digitisation: rms 0.0047/0.0050/0.0122 T, consistent with the code's `LD_FIT` (0.0052/0.0054/0.0126 on `LD_LOOP`).
- The energy-model mathematics: see the assessment under K. The Langevin series and closed forms are tested by
  `test_langevin…` against mpmath.
- The eddy winding.
  - R_e = 12A/(σd²l_e) is the classical lamination formula's time-domain form.
  - With an imposed sinusoidal flux the eddy power is within 6·10⁻⁶ (50 Hz) and 7·10⁻⁵ (150 Hz) of π²σd²f²B̂²V/6
    (`c03` (b)). The skin factor is 0.9998 at 50 Hz.
  - In the LC ring, the decrement below 5 A/m equals the series-R and parallel-N²R_e closed form to 10⁻⁴.
- The quotes and values from their sources:
  - LD's coil data (shop pages 562 13/14/15/18): turns, R, L_air, I_max, wire.
  - The 562 11 sheet's «13 cm», «Iron, laminated», «approx. 2200 at H = 120 A m-1».
  - Cogent's M530-50A/M600-50A coercivity (70, 85 A/m) and resistivity (36, 30 µΩcm), and the 0.50 mm band 25–59 µΩcm.

**The cell.**
- The cell's equations integrated by Radau agree with the solver to 3.6·10⁻⁸ V over 600 s.
- The chemical energy drawn equals losses + delivered + Δ½Cv² to 3·10⁻⁷, and the solver's ledger to 3.4·10⁻⁷.
- r(0.1 s) is 0.1373 Ω at 21 °C (fig. 2's 0.137); the fig. 1 fit gives 0.2160 Ω (the text's 0.214).
- The short circuit closed by a switch fires «beyond_data» once, at the breakpoint (the jump logic works for that case).
- The quotes from the bulletin (1.485 → 1.378 V, «within the first few milliseconds») and from the handbook's fig. 10
  caption are as cited.

**The wire and the alloys.**
- `AIR_1ATM` matches all 24 printed rows of AHTT Table A.6 (250–1000 K) in every column. The ideal-gas density is
  within 0.08 % of the printed one (`c05` (a)).
- Churchill–Chu (8.28) and (8.29) are as printed by Lienhard (the code's (Ra/f)^(1/6) form is algebraically the same).
- Steady temperatures from an independent energy balance (printed table, linear interpolation, own Nu) agree with
  `steady(ends="none")` to 0.11 K. The design's estimates (brass 2 A 42 °C, 3 A 66–69 °C; constantan 0.35 mm 1 A
  94–99 °C, 2 A 250–275 °C; 1.0 mm 2 A 47–51 °C) are reproduced.
- The fin formula against the nonlinear 1-D wire: the mean rise is within 0.13–0.20 %, and R within 0.009 % (`c05`
  (c)). The transient against Radau agrees to 1.0·10⁻⁴ K at reltol 1e-8, the method's order, as the test states.
- Ra 0.19–2.5 and film temperatures 304–421 K lie inside the table and the correlation's range.
- ISOTAN's quoted values: ρ 49 µΩcm ±10 %, Ω/CMF 295…296, TCR −80…+40 ppm/K, 8.90 g/cm³, 0.41 J/(g K), 23 W/(m K),
  13.5·10⁻⁶ /K, 600 °C, the wire table and the curve-1 text.
- DKI CuZn37 (0,0017 «Gültig von 0 bis 100 °C», 0,066/0,083, 15/12 MS/m, 0,377…0,427, 8,44, 120/142) and Matthey's
  values are as cited.
- Lienhard's Table 10.1 brass emittances are as cited.

**The parts.**
- PR02 Cu-lead: 0.33 Ω–1 MΩ, ±1/±5 %, ±250 ppm/K, 2 W/1.2 W, 75 K/W, 500 V, hot spot 220 °C, film 250 °C.
- WIMA MKS 4: tan δ maxima per class, insulation resistance «1 x 10⁴ MΩ» / «3 000 sec» and 1 min.
- The PR02 self-heating closed forms match a fixed-point iteration to 10⁻⁹ Ω.
- The rheostat is exact at x = 0 and 1.
- The Debye network is causal, and its C′ satisfies Kramers–Kronig to 10⁻⁴ of C (`c06` (a)).

**The instruments.**
- The 87V's `_ACV` matches the Calibration Manual Supplement's Table 2 cell by cell: 31 cells, 0 mismatches, including
  [3]'s 2.5 kHz limit on 600 V. The «add 12 counts» sits on the 5–20 kHz column, as the bordered table places [1].
- The earth statements are as quoted:
  - AFG1000 data sheet, row «Isolation: No floating ground, signal ground connected to chassis ground» (read in
    revision -0);
  - TDS2000B manual («grounded through the grounding conductor», «Connect the probe reference lead to earth ground
    only», «Class 1 – grounded product»);
  - E3610A («The output of the supply is isolated from earth ground … floated up to 240 volts off ground»);
  - Fluke's battery line.

**The solver.**
- The commit hook commits at the start and after accepted steps only. Rejected steps and event location evaluate from
  the committed state.
- The periodic `"run"` continues the state, and `"shooting"` is refused by name.
- No pre-EX4 element defines `commit`/`snapshot`.
- The fit is stable to 1-ulp perturbations and column order (`c08`).

**The codes.** The four new codes are in `CODES` and in `test_codes.py`'s frozen set.

## Files

- `drun.sh`: the container wrapper.
- `run.sh`: reruns everything, downloading the two documents C02 and C05 read into a fresh folder.
- `c00_engine_tests.txt`, `c00_world_tests.txt`: the suites.
- `c01_core_model.py/.txt`: the energy balance, minor loops, small-signal staircase, extrapolation.
- `c02_ld_loop.py/.txt`: the independent digitisation of LD's loop, and the fit against it.
- `c03_core_circuit.py/.txt`: the commit under coarse steps, the eddy branch, the LC ring.
- `c04_cell.py/.txt`: Radau, the energy, r(t), the DC point, the events.
- `c05_wire.py/.txt`: the air table, the steady states, the fin formula against the 1-D wire, the transient.
- `c06_parts.py/.txt`: MKS 4 tan δ, Kramers–Kronig, absorption; PR02 beyond the sheet; the rheostat.
- `c07_meters.py/.txt`: the 87V table, the AC-current fraction, the micrometer.
- `c08_fit_ulp.py/.txt`: the fit's robustness to rounding.
- `c09_i18n.py/.txt`: the msgids, placeholders and Latin leaks.
