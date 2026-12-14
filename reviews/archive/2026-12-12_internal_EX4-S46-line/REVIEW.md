# Internal review R-S4c: S46's Explore «Power line» (working tree on top of c573e31, 2026-12-12)

**Status: awaiting processing.** The reviewer does not process this review (`reviews/README.md`, `AGENTS.md` §3 rule 6).

**Scope.** Only what is new: the Explore screen «Power line» of `visualizations/s46_oscillating_circuit/`, uncommitted on
top of HEAD c573e31 (`git diff HEAD -- visualizations/s46_oscillating_circuit visualizations/player/assets/news.json` and
the new `tests/test_s46_line.py`): `engine/bench.py` (`PowerLine`, `line_closed_form`, `core_branch`, `line_leakage`,
`line_capacitance`), `viz.py` (the schema, the screen, its header, checks and frames), `web/view.js` (`LAYOUT_LINE`),
`locales/ru.json` (55 new msgids), both READMEs, `news.json`. The rest of S46 was reviewed in R-S4b
(`reviews/archive/2026-12-09_internal_EX4-S46/`); its code was read here only where the new screen depends on it (the
transformer, the 3-D leakage table, the iron model, `circuit_devices.lamp("lamp_12v_5w")`, the supply, the rheostats),
and is not re-reviewed. Design: `lfphys/sources/explore_EX4_2026-12-07_design.md` §3.2 row «Power line», §6; the owner's
answer of 2026-12-12 (`AGENTS.md` §1, «2. достроить»).

**Method.**
- Docker image `lfphys-viz`, `--memory 8g --cpus 4`, `LFPHYS_NO_GPU=1`, run as the user; the repository mounted
  read-only at `/lf`; containers `lf-ex4-rs4c-*`. `drun.sh` is the wrapper and `run.sh` reruns everything (c04 in the
  image `node:20-bookworm-slim`, no browser). The host is an i9-9900K, shared.
- Every `c0*.py` takes `--help`; its output is the `.txt` of the same name. `c00_tests.sh` and `c04_schematic.sh` are
  shell steps.
- The implementers' built set (recordings and atlases, read-only) is mounted at `/rec46`. It is the final build of this
  tree: its world code hash `dffc009b4541` and recorder hash `aafb8a22ae628bcb` are the working tree's, and every
  atlas key matches the tree's plan (c02 (a)), so the tests read it without a patched key.
- The screenshots read are the implementers' (`demo_s46_oscillating_circuit_line_*`, `…_line_drawer_*`).
- I formed my view from the code, the design, my own computations and two public LD Didactic pages (below). The
  implementers' notes were not read.

**Sources fetched** (no personal data in the requests; kept outside the repository with their hashes):
- LD Didactic, «P3.4.5.4 Power transmission of a transformer», CASSY Lab 2 description (labdocs.leylab.de
  `P3454cle.pdf`, sha256 `69755dfca153d549…`): equipment and procedure only, no measured numbers (no loaded ratio of the
  kit in it).
- LD Didactic, shop page VP3.4.5.8 «Overhead line model» and its Lab Doc `P3458en.html` (read 2026-12-12): equipment
  «2 × 562 13 Coil, 250 turns; 2 × 562 15 Coil, 1 000 turns; 2 × 577 28 Resistor 47 Ohm; 505 72 Lamp socket E10;
  505 11 Bulbs 2,5 V/0,1 A/0,25 W; 2 × 562 11 U-core with yoke; 521 488 AC/DC power supply 0…12 V/3 A». The procedure
  as read: the supply at 8 V; «Without transformers, the lamp glows dimly», «With transformers, the lamp glows
  brightly», at 8 V «the lamp may burn out»; with the 125-turn tap at 6 V «the lamp glows just as brightly as it did at
  8 V». These are a reading of the page, not a verbatim quotation of all of it: the processor should re-read it.

**The suites** (c00).
- `tests/test_s46_line.py` without a build (what CI runs): 14 passed, **9 skipped** (every transformed point).
- On the built set: `test_s46_line.py` and the screen tests' line rows, the every-point test and the grid test: 32
  passed, none skipped.
- `tests/test_i18n.py` (57 tests that read S46's texts), `tests/test_site_registry.py` (5: news, catalogue texts, S46's
  budgets and audience), `site/news.py`: all pass (I1). The full two files were not run to the end (I1).

Severity: **error** / **should-fix** / **nit**. The status tags follow `AGENTS.md` §3 rule 11.

---

## Findings

### P: physics

**P1. The 16 points reproduced by an independent route.** [useful]
- c01 recomputes every point with code written here (no import of the world or the engine; the data typed in, the
  core's amplitude permeability the only number taken from the engine's material): the supply's V₂₀ 10.9016 V behind
  1.5499 + j1.7727 Ω from its data sheet, the leads, the ground leads, the rheostats, my own filament (d 38.36 µm,
  l 40.80 mm, R_cold 1.8745 Ω, as the engine's), the quasi-static balance U²/R(T) = P_rad(T).
- Direct, the eight points: my phasors against the atlas within 8.9·10⁻⁴ (0 Ω, two lamps), 5·10⁻⁷ at 47 Ω, one lamp
  (2.45707 V both). The gap is the filament's 100 Hz ripple: my own time-domain model (the lamp's thermal ODE with
  White–Minges c_p, the supply's R_k and L_k, its periodic steady state by a secant) gives rms/quasi-static
  +5.14·10⁻⁴ and +9.09·10⁻⁴ at 0 Ω, against the atlas's +4.93·10⁻⁴ and +8.87·10⁻⁴, and the ripple ±35.4 K
  (README: ±35 K). `LINE_CF_TOL` 2·10⁻³ holds the worst point with a margin of 0.56 of the tolerance; it is not loose.
- Through the transformers: my ladder (each winding's R and its 3-D L_σ, each core's magnetising branch with the
  classical eddy loss as a shunt; hysteresis left out) lies 0.13–0.51 % above the run at every point (6.3914 against
  6.3833 V at 0 Ω, 5.9112 against 5.8975 V at 47 Ω, one lamp); the world's own closed form lies 0.13–0.38 % below
  it. The two bracket the run; the decomposition at 47 Ω, one lamp: ideal 9.2408, with R and L_σ 6.6811, with the
  branches 5.9112 V (README: 9.24, 6.68, 5.90).
- The leakage taken from the table is used correctly: ωL_σ 4.927 Ω for the 250-turn winding and 79.14 Ω for the 1000-turn
  one of the pair 562 13 → 562 15 (4.946 Ω referred). T2 takes the same pair with the windings exchanged
  (`line_leakage`). The table's own exchanged pairs agree within 1.7·10⁻⁴. The two legs are alike, so the exchange is
  sound. c02 shows the header's values, T1 (0.01568231, 0.2518971) H and T2 reversed.
- The energy ledger closes. At every transformed point the atlas's P_supply − P_line − P_xfmr − P_lamps (0.0061–0.0137 W)
  equals the four low-side leads' I²r of my route (0.0060–0.0136 W). The core loss implied by the atlas (P_xfmr less my
  copper loss: 0.06–0.10 W for the two cores) is 2.4–2.6 × my classical eddy loss. The rest is hysteresis, of the
  size the fitted loop gives at 0.04–0.10 T.
- The README's table, read cell by cell at its own digits against the atlas: 0 of 104 cells off, in EN and in RU
  (c02 (c)). Its prose numbers are the atlas's too: 2.46 V of 10.6 V, 0.19 %, 1.42 W against 0.43 W, 5.90 V, 8.9 %,
  0.26 W. «Within 0.4 %» is the measured 0.38 %.

**P2. The lamp at low voltage rests on the extrapolated emittance, and the screen does not say so.** Should-fix. [weakens]
- `circuit_devices.Filament` radiates with Cezairliyan and McClure's ε_h = 0.2627 + 2.77·10⁻⁵ T, which was measured at
  2300–3400 K. Below that it is extrapolated: 0.290 at 1000 K, against a measured 0.099 (Verret and Ramanathan, as the
  EX3 review's RESPONSE E6 quoted them; STATUS V55 (u)). The filament also loses no heat to its leads.
- S26 states this for its I(U) below about 2 V. «Power line» puts the filament at 660–1500 K on 4 of its 16 points,
  below 2000 K on 9 and below 2300 K on 14, and states only «no heat to its leads».
- c01 (e) recomputes the points with a low-temperature emittance: 0.099 at ≤ 1000 K, linear to Cezairliyan's value at
  2300 K. It is illustrative, but within the measured band. The lamp's voltage then rises:
  - direct, 47 Ω: by 10 % with one lamp and 27 % with two;
  - direct, 100 Ω: by 29 % with one lamp and 53 % with two;
  - through the transformers: by 1–2 % with one lamp and 8–10 % with two.
  The light readouts move by much more than the voltages.
- Fix: state the dependence in the drawer and both READMEs, as S26 does: which points, and the size above. Add the
  screen to STATUS V55 (u)'s list of what a better low-temperature law would move.

**P3. The bench is not the kit's own version of this demonstration, and the choice costs most of its message.**
Should-fix. [weakens]
- LD's own «Overhead line model» (VP3.4.5.8, above) uses the same coils and cores. It puts a 47 Ω resistor in each
  lead (94 Ω in the line), a 2.5 V 0.1 A lamp and 8 V. The world uses a 12 V 5 W lamp on the 9 V Block VC 10/1/9
  (10.9 V open circuit): the lamp has no headroom. Each transformer's series impedance is ≈ 1.2 Ω + j9.9 Ω referred to
  250 turns. Against a 21–27 Ω lamp drawing about 0.3 A, that is what makes the transformers lose at 0 and 10 Ω. At
  47 Ω they deliver 5.90 V, 8.9 % of the visible power and 6.2 % of the luminous flux at 12 V. The design's
  estimate was «through the transformers most of it».
- My route, with the world's own leakage and core, gives LD's set-up (c01 (f); the supply taken as 0.5 Ω, no data
  read):
  - directly 1.33 V on the 2.5 V lamp, i.e. dim;
  - through 250 : 1000 at 8 V, 5.27 V: 2.1 × rated, «may burn out»;
  - through 125 : 1000 at 6 V, 5.32 V: «just as brightly».
  The model therefore reproduces LD's three observations qualitatively. With the world's 12 V lamp on LD's 94 Ω line it
  gives 0.96 V direct and 5.46 V through the transformers.
- This is the design's choice (§3.2: «the 12 V lamp»), approved by the owner, so it is a question for the owner, not a
  bug. Recommendation:
  - either add LD's set to the grid: a 2.5 V 0.1 A lamp in `circuit_devices.LAMPS` (its T_op assumed, as for the
    MN 3.5–0.26), 47 Ω in each lead, the supply at 8 V;
  - or say in both READMEs and the screen's text that the kit's own version uses a 0.25 W lamp and why this bench
    differs, so that a teacher who builds LD's set-up is not surprised by the opposite result at short lines.

**P4. «The transformers lose on a short line»: at 0 Ω robust, at 10 Ω conditional on the leakage.** Nit. [weakens]
- At 0 Ω the transformers lose even with no leakage at all: 9.20 V against 10.28 V, from the windings' resistance and
  the magnetising current (c01 (d)). The README's «their leakage and magnetising current cost more than the line»
  puts this on the leakage. At 10 Ω the two are equal at L_σ × 0.712, so the README's 10 Ω statement holds only if the
  3-D leakage is at least 71 % of its value.
- A hand estimate of the leakage of two coils on separate legs (c01 (d): the window's field NI/h_w, each coil's three
  outer sides as strip-pair permeances, the winding geometry of `iron_core.LD_WINDING`) gives 10–14 mH at 250 turns.
  The 3-D table gives 31.4 mH. The estimate is crude (the outer fields' permeance is uncertain by a factor of two) and
  does not refute the 3-D field, which R-E4b and R-S4b reviewed. But a factor of 2–3 between a hand estimate and the
  table is larger than the table's ±1.5 % band. That band is numerical only: the winding's geometry is assumed.
- Fix:
  - say that at 0 Ω the winding resistance and the magnetising current alone already lose;
  - give the 10 Ω margin (L_σ ≥ 0.71 × the 3-D value);
  - keep the screen's «computed hypothesis» wording, which is right.
  One short-circuit measurement of the kit (250 : 250 on the yoke) would settle this, together with way 8's loaded
  ratios.

**P5. «Light» is the visible power's share, not the light's.** Nit. [neutral]
- `light_pct` (README column «light, % of 12 V», label «its share of the light at 12 V») is the visible (380–780 nm)
  radiant power over its value at 12 V. The luminous flux's share is 3 × smaller at 47 Ω direct (0.064 % against
  0.189 %), 1.4–2.7 × smaller through the transformers, and 70 × smaller at 100 Ω with two lamps (c02 readouts: lumens
  over the rated 69.39 lm).
- «Barely glows (0.2 % of its light at 12 V)» thus overstates what the eye gets threefold.
- Fix: call it «visible radiation, % of 12 V», or compute the share from the lumens. The lumens readout is already there.

**P6. The line's capacitance «takes some 10⁻⁹ of the line's current».** Nit. [neutral]
- At the points it takes 2·10⁻⁹ (100 Ω, two lamps, direct) up to 2.4·10⁻⁸ (0 Ω direct) and 3.5·10⁻⁷ through the
  transformers, where the line runs at 30 V (c02 frames: CL's current against I_line).
- Still harmless, but the number is wrong in `bench.line_capacitance`'s docstring, the drawer's approximation and both
  READMEs. Fix: «below 10⁻⁶».

### N: the steady-state method

**N1. The filament's thermal time is estimated short by up to 1.8×, so «steady» says less than it claims.** Should-fix.
[weakens]
- `PowerLine._steady` takes τ = m·c_p / (dP_rad/dT + U²R′/R²), the filament held at its voltage, with the comment «the
  series parts only shorten it». It is the other way round:
  - a lamp held at its voltage heats less as it warms (U²/R falls), which shortens τ;
  - through a series resistance the input power falls less, or rises (current drive: I²R′ > 0), which lengthens τ.
- c01 (c), the true small-signal τ with the series parts against the bench's:
  - 0 Ω: ×1.03 (one lamp) and ×1.06 (two);
  - 10 Ω: ×1.18 and ×1.33;
  - 47 Ω: ×1.54 and ×1.72;
  - 100 Ω: ×1.73 and ×1.78.
  For example, 145.5 against 94.2 ms at 47 Ω with one lamp, and 1.95 against 1.09 s at 100 Ω with two.
- The check «the filaments' temperature is steady» multiplies the period's change by τ/T. With the true τ, four
  direct points of the build sit at or above `TOL_LAMP`: 47/1 1.0·10⁻⁵, 47/2 1.0·10⁻⁵, 100/1 1.1·10⁻⁵, 100/2
  1.19·10⁻⁵, against the stated ≤ 10⁻⁵.
- The effect on the readouts is negligible (N2). But the check's note and the drawer show the short τ («0.0942 s» at
  47 Ω, one lamp), while the README's «0.5 s near 1000 K» is the true value: the code gives 0.30 s there.
- Fix: the tight phase's secant already has the contraction factor. With q = d_k/d_{k−1} = e^(−T/τ) for successive
  periods' changes, the distance to the steady state is |d_k|·q/(1 − q), with no τ to estimate. Or take dP_in/dT
  through the Thevenin impedance the lamp sees: for a resistive series R_s, P·(R′/R)·(R_s − R)/(R_s + R). Correct the
  comment, and give τ in the note as measured.

**N2. Tighter tolerances do not move the readouts.** [useful]
- c03 (b) re-runs two points at `TOL_LAMP` 10⁻⁷ (and up to 60 tight periods):
  - «xfmr 0 Ω, one lamp»: U_lamp 6.3832520 → 6.3832676 V (+2.4·10⁻⁶), T +0.010 K, 3 → 7 tight periods, CPU 92 → 145 s;
  - «direct 100 Ω, two lamps», the slowest filament: +1.42·10⁻⁵, T +0.0078 K.
- The last number confirms N1: the build's «lamp_change» there was 6.67·10⁻⁶, and the temperature was in fact
  1.19·10⁻⁵ from its steady value, the 1.78 × of the true τ.
- The readouts are not affected at their shown digits; `LINE_CF_TOL` and the 1 % of T1 are far above these changes.
- The build reproduces exactly: 6.3832520 V and 5.8975101 V, as in the atlas.

**N3. The elements added only for the solver are harmless and stated.** [useful]
- The line's 2.879 pF (πε₀l/acosh(D/d), checked by hand in the world's test) and 10¹² Ω from the line's back end to the
  scope's chassis appear in the drawer and both READMEs, and ISO is declared `undrawn`.
- At every transformed point ISO carries at most 2·10⁻¹⁷ A (c02 frames).
- The 2.9 pF rings with the two 1000-turn leakages at 132 kHz, damped in about 15 ms (c03 (c)). The closed periods
  start long after that.
- c03 (c), on «xfmr 47 Ω, one lamp»: C ×10, C ×0.1 and R_FLOAT 10⁹ Ω move the lamp's voltage by +2.5·10⁻⁵,
  +1.4·10⁻⁵ and +1.3·10⁻⁵. These are the steady state's own scatter: each run stops at a different «lamp_change» below
  10⁻⁵. ISO's current stays ≤ 1.3·10⁻¹⁷ A.
- The cost: C ×0.1 and R_FLOAT 10⁹ took 6963–7089 steps against 3270 as built, and C ×10 took 5302. The chosen values
  are not slower than the alternatives.

**N4. A spike at the period's first sample: the drawing shows 0.57 µA in the 2.9 pF line capacitance.** Should-fix.
[weakens]
- On the direct line the capacitor's and CH2-probe's currents are right at every sample of the closed period except
  the first, `k = 0`.
- At 47 Ω with one lamp, CL carries −8.4·10⁻¹⁰ … 3.1·10⁻⁹ A, as 2πf·C·U gives. At sample 0 it carries 5.68·10⁻⁷ A,
  and CH2's probe 3.70·10⁻⁶ A against 3.5·10⁻⁷ A (c02 (e) frames).
- `_frame_line` repeats sample 0 at t = 0, 20 ms and 40 ms. The screen's last frame (`screen_end` at 40 ms), which is
  what a paused screen and every screenshot show, labels the capacitor «568 nA» (`…line_explore_en_1280x800.png`)
  where 50 Hz gives 3 nA. Through the transformers CL's sample 0 is within the 50 Hz value, but CH2's probe current
  there is up to 9 × the rest of the period (4.31·10⁻⁶ against 4.30·10⁻⁷ A at 47 Ω, two lamps).
- The likely cause: the tight phase's last start is the previous period's end with the filament's temperature
  replaced by the secant's value. That steps the lamp's resistance, and the 20 pF at la–lb takes the step as a
  current impulse in the first integration step.
- Fix:
  - draw sample N_PER (the period's end) instead of sample 0 in `_frame_line` (`idx2`), or
  - close the period with one more plain period after the secant before the reported one.
  The rms values and the powers are not measurably affected (one sample of a current of microamperes).

**N5. Minor code points.** Nit. [neutral]
- `PowerLine._steady` reassigns `lim` (the loop's period limit, from the tuple) as the secant's step limit. That is
  harmless, because `range(lim)` was already evaluated, but misleading: rename it.
- If neither phase converges, the method returns the last period and relies on the checks to fail the build. That
  is right, but `info` does not say which phase ran out.

### T: tests and second methods

**T1. Nothing in CI asserts the eight transformed points against a second method.** Should-fix. [weakens]
- The three transformed comparisons are information checks (`info=True`, no tolerance). The atlas build fails only
  on checks with a tolerance, so it cannot fail on «with the cores' magnetising branches» however far the run drifts.
- `test_the_transformed_line_against_three_closed_forms` and `test_the_transformers_win_only_on_a_long_line` assert
  1 % and the ordering, but skip without a built atlas or `LFVIZ_S46_SLOW=1`: 9 skipped in c00 (1).
- `test_s46_ci.py` has no line point. The README's checks table («the last within 1 %») thus describes an assertion
  that only a local slow run makes.
- On the built set both tests pass (c00 (2)). The skip is announced by pytest's reason, so it is not silent, but it is
  the whole of the transformed half.
- Fix: make `lamp_magnetising` a real check with tolerance 10⁻² (keep «ideal» and «series» as information), so the
  record job asserts it at every point. Optionally add one transformed point (≈ 80 s) to `test_s46_ci.py`.

**T2. The direct tests and the closed forms do what they claim.** [useful]
- `line_closed_form("direct", …, "network")` is a separate nodal solve with its own impedances, and the run's
  `lamp_closed` check has a real tolerance. The eight direct tests run by default (14 passed in 96 s).
- `test_the_closed_forms_through_ideal_transformers` checks the ideal form against the data sheet's Thevenin by hand.
- `test_the_cores_fundamental_by_a_sweep` checks `core_branch`'s tip against the material's own sweep.
- `test_the_lines_capacitance_by_hand` and the exchanged-leakage test assert what their docstrings say.

### V: the view

**V1. Every slot combination draws the computed circuit.** [useful]
- c04 composes `LAYOUT_LINE` for each built point's slots (8 distinct sets, 16 points). With the player's own
  `schematic.js` it finds:
  - `nodesOf` against each point's netlist: no problem;
  - `wireCurrents` (Kirchhoff on every drawn node) over 672 frames: no problem;
  - only ISO undrawn, as declared.
- c03 (a) checks that the drawn netlist (`line_netlist`) is the solver's circuit, for the eight topologies: every
  element's outer nodes match, and the rheostat is wired a → ra, wiper → the consumer's end, b open.

**V2. Labels collide on the line's schematic, at 1280 and at 390 px.** Should-fix. [weakens]
- In the implementers' screenshots:
  - «AC 9 V 50 Hz» runs into CH1's probe label and the supply's current;
  - «C 2.9 pF» overlaps «12 V 5 W»;
  - the transformer bench's currents overlap the windings' turns («250», «1000») and each other («134 mA»,
    «145 nA»);
  - the rheostat's «0 A» (its open end) sits on the capacitor's current.
  See `demo_s46_oscillating_circuit_line_explore_{en,ru}_1280x800.png` and `…_en_390x844.png`.
- Fix: more horizontal room between the supply, CL and the lamps (the layout is 20 units wide for up to two
  transformers, a rheostat, CL and two lamps), or `side` choices that put CL's and the lamp's labels on opposite sides.
  Also leave out the current label of the 2.9 pF and of the rheostat's open end.

**V3. Small view points.** Nit. [neutral]
- The second lamp has no «12 V 5 W» label.
- The drawer's first approximation (the coils' own capacitance moving «a resonance» by «0.25 % with 0.1 µF») does not
  belong on this screen.

### I: languages

**I1. The 55 msgids and the «K» unit.** [neutral]
- All 55 new entries are translated. The Russian reads correctly; «ЛЭП» is the usual school term.
- The «K» → «К» side effect is not new: the merged catalogue (`lfviz.i18n.catalogue_files`: engine, framework, every
  world) already had `"K": "К"` from r14 (at HEAD) and p03, and `"lm": "лм"` from r14. S26's and S32's «K» read «К»
  before this change.
- «К» is the Russian symbol of the kelvin. S46's entries are identical to r14's, so the merge has no conflict.
  Harmless.
- The full `tests/test_i18n.py` and `tests/test_site_registry.py` take over 25 CPU-minutes (every world is run headless);
  I stopped that run and ran the parts that read S46's texts and the news list.
  - `test_i18n.py`: 57 passed, among them every msgid of the code translated, no msgid translated differently in two
    catalogues, the unused entries, and every text S46 sends translated (151 s).
  - `test_site_registry.py` (news, catalogue texts, S46's budgets and audience): 5 passed.
  - `site/news.py` lists `s46_oscillating_circuit/line` as not public yet (I3).

**I2. Wording.** Nit. [neutral]
- «Delivered over taken from the supply» → «Доставлено к взятому от источника» is a calque. Suggest «Доля мощности
  источника, доставленная лампам» (EN «Share of the supply's power delivered to the lamps»).

**I3. `news.json`: the screen's entry is redundant.** Nit. [neutral]
- `"s46_oscillating_circuit/line": null` sits next to `"s46_oscillating_circuit": null`. By `site/news.py` a new
  world's entry covers its screens, and «<world>/<screen>» is for a new screen of a world public before.
- If the world's date is set at the deploy and the screen's `null` is forgotten, every later build stamps the screen
  with its own date, and the badge never expires.
- Fix: drop the screen's entry.

### D: documents and budget

**D1. The design and the shared documents still describe the screen as missing.** Should-fix. [weakens]
- The working tree changes no document outside the world:
  - design §3.2 keeps the estimate «through the transformers most of it», which the world contradicts (5.90 of
    10.6 V; the transformers lose at 0 and 10 Ω) without a dated note;
  - §10 still says «**«Power line» not built**» and «12.2 MB»;
  - `visualizations/RULES.md` §10 lists S46 at 12.2 MB without the line atlas;
  - STATUS V56 (q) is still open.
- The README's new section does not mark the design's estimate as superseded either.
- Fix: a dated note in design §3.2/§10 and RULES.md §10, and V56 (q) closed, at the integration step if that is the
  plan.

**D2. The budget.** [neutral]
- The built world is 12.362 MB: gzip, decimal, the sum of `index.json`'s atlases and recordings. That is also the
  implementers' own `site/check.py` warning, «12.36 MB is over the world's target 12 MB», 0.36 MB over the target and
  far under the 25 MB limit.
- The line atlas is 0.206 MB (the design's §6: 0.25 MB), 16 points of 9.5–14.7 kB, 710 CPU-s.
- The «12.44 MB» I was given to check does not match this build.
- Fix: write 12.36 MB in RULES.md §10 and design §10 (D1).

---

## Summary

| id | severity | tag | one line |
|---|---|---|---|
| P2 | should-fix | [weakens] | the lamp below 2300 K (14 of 16 points) rests on the extrapolated emittance; unstated here; direct 47/100 Ω +10…+53 % with a low-T law |
| P3 | should-fix | [weakens] | LD's own version (2.5 V 0.1 A lamp, 2 × 47 Ω, 8 V) lights brightly through the transformers; the 12 V lamp on 9 V has no headroom (owner question) |
| N1 | should-fix | [weakens] | τ «held at its voltage» is up to 1.8 × short (the series parts lengthen it); four direct points at/above `TOL_LAMP` with the true τ |
| N4 | should-fix | [weakens] | the period's first sample: 568 nA drawn in the 2.9 pF (50 Hz: 3 nA), CH2 probe ×10, on the screen's last frame |
| T1 | should-fix | [weakens] | the transformed points' second method is information only and their tests skip in CI: nothing asserts them there |
| V2 | should-fix | [weakens] | label collisions on the line's schematic (AC/CH1, C/lamp, transformer currents), 1280 and 390 px |
| D1 | should-fix | [weakens] | design §3.2/§10, RULES.md §10, STATUS V56 (q) not updated; the design's «most of it» not marked superseded |
| P4 | nit | [weakens] | at 0 Ω the transformers lose without any leakage; at 10 Ω only if L_σ ≥ 0.71 × the 3-D value; a hand estimate gives 0.3–0.5 × |
| P5 | nit | [neutral] | «light, %» is the visible power's share (3–70 × the luminous flux's at low T) |
| P6 | nit | [neutral] | «some 10⁻⁹ of the line's current»: 2·10⁻⁹ … 3.5·10⁻⁷ |
| N5 | nit | [neutral] | `lim` reused for the secant's limit; no note of which phase ran out |
| V3 | nit | [neutral] | the second lamp unlabelled; the coils' resonance approximation on the line's drawer |
| I2 | nit | [neutral] | «Доставлено к взятому от источника» |
| I3 | nit | [neutral] | the redundant `news.json` screen entry |
| P1, N2, N3, T2, V1 | — | [useful] | the 16 points, the ripple, the ledger and the README's 104 cells reproduced; tolerances adequate; the solver-only parts harmless; schematic = circuit |
| I1, D2 | — | [neutral] | the «K» side effect predates S46 and is correct; the world is 12.36 MB |

Counts: 0 errors, 7 should-fix, 7 nits.

**Not checked.**
- No browser was run. The view findings rest on the implementers' screenshots and on c04's headless composition.
- The 3-D leakage table itself (R-E4b, R-S4b reviewed it); only its use and a hand estimate of its size.
- The supply's, the rheostats' and the tungsten data's sources (reviewed in EX3 and R-E4a); LD's lamp for P3 is
  sized at an assumed 2500 K, and the 125-turn tap's leakage scaled as N².
- The low-temperature emittance in P2 is illustrative (one measured value at 1000 K, interpolated); the absent lead
  conduction is not quantified.

CPU used by this review: about 0.75 CPU-h. About 0.45 h of it was the stopped full run of the i18n and registry
suites, and the rest c00 (1), c03 (8 runs of the bench, 7.5 min) and c01 (seconds).
