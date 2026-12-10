# Internal review R-S4b: the world s46_oscillating_circuit and two framework diffs (working tree, 2026-12-09)

**Status: awaiting processing.** The reviewer does not process this review (`reviews/README.md`, `AGENTS.md` §3 rule 6).

**Scope.** Only what is new:
- the world folder `visualizations/s46_oscillating_circuit/`: `viz.py`, `engine/kit.py`, `engine/bench.py`,
  `engine/ms_tables.py`, `engine/ms_table_data.py`, `web/view.js`, `locales/ru.json`, `README.md`, `README.ru.md` and
  `tests/`;
- two proposed framework diffs, kept outside the repository by the implementers:
  - `atlas_noted_null.diff`, for `visualizations/site/atlas.py`;
  - `demo_screens_ex4_kinds.diff`, for `visualizations/tests/browser/demo_screens.mjs`.

The engine modules the world uses were reviewed in R-E4a and R-E4b. They were read here only where the world depends
on them: `iron_core` (its small-field assumption), `circuit_parts.MKS4Capacitor.elements`, `Rheostat`'s pin order,
`instruments_electric.school_ac_supply` and `transformer_t_equivalent`. The player's `schematic.js` (step F-S4) is out
of scope. It was read only for how it draws an earth.

**Method.**
- Docker image `lfphys-viz`, `--memory 8g --cpus 4`, `LFPHYS_NO_GPU=1`, run as the user.
- The repository is mounted read-only at `/lf`. Containers are named `lf-ex4-rs4b-*`; `drun.sh` is the wrapper and
  `run.sh` reruns everything.
- The host is an i9-9900K with no AVX-512, the same CPU family the build was made on.
- Every script `c0*.py` takes `--help`. Its output is the `.txt` of the same name. `c00_tests.sh` runs the suites.
- The implementers' built set (recordings and atlases, read-only) is mounted at `/rec` for c00, c02, c03 and c05. It
  was made with the working tree's code hash `a40d3e1bc14f` (c02).
- The screenshots read are those in the implementers' `shots/` folder.
- I formed my view from the code, the design (§2.1, §3, §6, §7) and my own computations. I did not read the
  implementers' notes. Nothing was downloaded.

**The suites.**
- The world's tests: 23 passed, 13 skipped (`c00_tests.txt`). The skipped ones are the ways on the iron, every point
  and the captions. They need a built atlas whose key matches, and the built set's key was made with the *patched*
  `atlas.py`: recorder hash `aafb8a22…` against the repository's `29e38fed…`. Their outcomes are read straight off the
  atlas in c02 (c) instead.
- The i18n suite's catalogue tests: 53 passed. They cover every msgid of the code, the world's texts, the formats and
  that no msgid is translated two ways.

Severity: **error** / **should-fix** / **nit**. The status tags follow `AGENTS.md` §3 rule 11.

---

## Findings

### P: physics and the stated numbers

**P1. The iron ring's numbers are all in the field range where the core model has no data, and the captions state
them as fact.** Should-fix. [weakens]
- `iron_core`'s fit assumes a uniform density of pinning fields below 50 A/m (its `validity` text; R-E4a K1). LD's
  initial curve starts at 0.05 T, which is about 26 A/m with μr 1526 (design §2.1).
- The Watch recording `iron` stays below 24 A/m (README §1). It is the coil 562 15, 10 µF, charged to 10 V: 0.5 mJ.
- The Explore and Lab part 2 points on the closed core lie lower still: 2 V, and 0.1–1 µF.
- So the following come wholly from the assumed small-field law, not from LD's loop:
  - the period's drift (53.24 → 50.85 ms, c02 (b));
  - the loss split (hysteresis 51.5 %, eddy currents 26.4 %, winding 18.8 %, c02 (b));
  - the iron rows of way 7.
- The design required this to be said: §2.1, «the reason the world's figures for small amplitudes are a hypothesis
  until a measured minor loop is found». The README's §4 and the header's approximations do say «minor loops and the
  small-amplitude (Rayleigh) loss are the fitted model's prediction».
- But the Watch captions (EN and RU) state the result categorically: «Where did the energy go? 51 % to the core's
  hysteresis …», and «As the swing decays the period shortens to 50.9 ms: the iron's permeability falls with the
  field».
- One check is consistent: the last period agrees with the model's own initial permeability. 50.85 ms gives L ≈ 6.55 H,
  so μa ≈ (6.55 − 0.251)/4.19·10⁻³ ≈ 1504, against the model's 1490 at the origin. [useful]
- Fix:
  - mark the iron recording's captions and way 7's iron outcome as the model's prediction below the published data
    (the hysteresis share depends entirely on the assumed Rayleigh coefficient);
  - or state in the caption the field the ring reaches, beside the range where LD's data begin.
  - With a 15 V supply and the kit's capacitors, the bench cannot reach the measured range (about 12 mJ is needed for
    100 A/m). So the marking, not a new set-up, is the remedy.

**P2. The drawer's closed form for Lab part 2 says the coil's resistance changes the period by «below 10⁻³ here». It
does not, and the capacitor's dispersion adds as much.** Should-fix. [error in earlier]
- Where: `viz.Simulation.lab_reference` («how» of `slope_air`), EN and `locales/ru.json` («здесь меньше 10⁻³»).
- With R = 9.5 Ω + 3 leads and L = 36 mH, the factor 1/√(1 − R²C/(4L)) − 1 grows with C (c01 (b)):
  - 3.2·10⁻⁴ at 1 µF;
  - 1.5·10⁻³ at 4.7 µF;
  - 3.2·10⁻³ at 10 µF.
- Lab part 2 offers C up to 10 µF.
- The MKS 4's dispersion moves the true period (the loop's pole) against Thomson's value with the marked C by −1.4·10⁻³
  at 0.1 µF and +4.8·10⁻³ at 10 µF. Its capacitance at 2.6 kHz is below the 1 kHz mark and at 265 Hz above it.
- Together these give the fitted slope's bias of +0.34 % (c01: 1.19621 against 1.19215 ms/√µF). README way 7 shows
  this bias: 1.1955 against 1.1922, «+0.3 %».
- The drawer's text attributes the bias to nothing and calls it below 10⁻³.
- Fix: give both effects with their sizes over C_ALL (R: up to 3.2·10⁻³; the film's C(f): −1.4·10⁻³ … +1.6·10⁻³ beyond
  R), or remove «(below 10⁻³ here)».

**P3. README way 4: «the loop's Q from the half-power band 3.6» is an artefact of the screen's grid. The loop's Q is
3.14.** Should-fix. [error in earlier]
- The exact half-power band of the «Resonance» point (562 15, 1 µF, no resistor, 10 Vpp) is 715.8 … 982.9 Hz, so
  Q = 3.140 (c01 (c)).
- From the 41 grid frequencies (3.5 % apart), linear interpolation of I² at the band's edges gives 3.122.
- The 3.6 comes from the estimator in `test_way_4` (f_k over the outermost grid points *inside* the band). That
  estimator always narrows the band. The test's bound 2.0 < q < 4.5 hides the 15 % bias.
- The design's 3.19 (no capacitor loss) is also closer than 3.6.
- The other numbers of way 4 are right: 3.459/3.462 V off resonance, 0.606 V at it (c01 (c), the atlas, c02).
- Fix: quote 3.1 (or say «≈ 3.6 read from the grid's points, 3.1 with the band's edges interpolated»). Make the test
  interpolate.

**P4. The capacitor's series resistance is left out of every circuit, and the README does not say so.** Nit.
[neutral]
- `MKS4Capacitor.elements` adds R_s only with `rs=True`. The world never sets it.
- For 1 µF, R_s = 0.05 Ω, which is 0.52 % of the free ring's 9.55 Ω.
- It moves the captioned Q from 18.29 to 18.20 (c01 (a)), still «18.2», not «18.3».
- In «Resonance» and Lab part 1, R_s is negligible against 50 Ω.
- Fix: add one line to README §4 and to the header's capacitor approximation, or set `rs=True` for the rings.

**P5. Reproduced.** [useful] Every number of the linear benches and the transformer that the README states was
reproduced by independent closed forms, or read off the built atlas.
- The free ring (c01 (a): polynomial roots, not Newton):
  - f_d 838.33 Hz, Q 18.29, e-folding time 6.94 ms;
  - 4.21 / 0.897 V after 1 / 10 periods;
  - the recording's CH1 gives 4.212 / 0.897 V (c02 (b)).
- Ways 1 and 3 (c01 (c), c02 (c)):
  - way 1: 0.452 + 7.93 + 9.28 = 17.66 V against 1.643 V;
  - way 3: the largest U_C at 810.2 Hz on the grid (817.3 Hz exact), the current's at 838.8 Hz.
- The transformer by a phasor model written here, with a linear magnetising inductance, the supply's T-network and the
  3-D leakages (c01 (d)):
  - 250 : 250 gives 0.971 / 0.658 / 0.101 (μa 2000) against the run's 0.968 / 0.656 / 0.101;
  - 250 : 1000 at 100 Ω gives 1.989 against 1.98;
  - the loaded ratios change by < 0.5 % over μa 1500 … 2500, so the leakage alone sets them.
- Read off the atlas (c02 (c)):
  - way 5: 45.21 → 18.68 mA;
  - way 7, iron: 52.64 → 50.88 ms, and 51.36 ms at 2 V;
  - way 9: 1.036 A, 0.464 T;
  - way 10: 8.96 against 8.97 V, ± 0.083 V;
  - way 11: 41.68 V.
- Every Watch caption number matches its recording (c02 (b)).

**P6. No second steady state was found on the iron's resonance curve.** [useful]
- An iron-cored series LC driven hard can be ferroresonant: two stable states over a band, depending on the sweep's
  direction. The world sweeps upward only.
- Two of the most strongly driven points (562 15 at 10 µF and 562 14 at 1 µF, no resistor, 10 Vpp) were swept
  *downward* with the same code (c05).
- Every frequency agrees with the atlas's upward sweep within 7·10⁻⁴. That is the closure's tolerance.
- The peak field is about 60 A/m, so the nonlinearity is mild there. The README's «an upward sweep, as a hand turns the
  dial» therefore hides nothing at the grid's resolution.

### T: the offline 3-D table (`ms_tables.py` → `ms_table_data.py`)

**T1. The stated uncertainty of the leakage (Richardson's step, 1.1–1.3 %) is not supported by the three grids.**
Should-fix. [weakens]
- For 17 of the 24 leakage entries the three grids (5, 3.33, 2.5 mm) show either no power-law order or one far below
  the assumed first order:
  - «no order»: d₁/d₂ = 1.33–1.41, below the ratio 1.41 that any p > 0 gives;
  - p = 0.07–0.28 (c04 (b)).
- First order is then assumed, and its step is what the README and `test_the_tables_uncertainties_are_stated_and_small`
  quote as the uncertainty. With the observed orders taken as they are, the same three values extrapolate 5–7 % below
  the finest grid, and 14–25 % for 562 18's partners.
- The single coils' open-core L also shows no order (step 2.1 % under the assumption).
- The README says «the values do not show an asymptotic order», but then gives the first-order step as if it bounded
  the error. The test bounds only that step, so it cannot fail for this reason.
- The treatment is also mixed:
  - the docstring of `ms_table_data` says «first order assumed»;
  - `richardson` uses the observed order clipped to 1…2, so the 562 18 windings' leakages use p ≈ 1.85–1.97 (step
    0.46–0.52 %), while every other winding uses p = 1;
  - one quantity, L_σ/N², is extrapolated with two different orders.
- Consequence: way 8's loaded ratios (0.656 at 10 Ω, 1.98 at 100 Ω) rest on L_σ, whose numerical uncertainty is several
  per cent, not 1.3 %. The README's «a computed hypothesis» covers the physics. It does not cover this number.
- Fix:
  - one finer grid (2 mm or 1.67 mm) for one pair with the yoke on, to see whether the values enter an asymptotic
    range;
  - otherwise state the uncertainty as the spread between the first-order and the observed-order limits (about 6 %);
  - and treat every entry with one order.

**T2. README: «about 2.5·10⁻⁷ H × N² per winding, the same for every partner within 0.2 %».** Nit.
[error in earlier]
- The spread over partners is 0.87–0.94 % per coil, and 5.4 % over all coils (562 18: 2.61·10⁻⁷) (c04 (c)).
- The 0.2 % is the pair's reciprocity, which is a different statement. The README's §3 table has it right.

**T3. Reproduction.** [useful]
- `on:562_18:562_13` (L_σ1, L_σ2) and `single:562_14` (L, G_xy, G_z) were recomputed at 5 mm. Both equal the table's
  first values to the last bit (c04 (a)), at 16 s and 11 s of CPU.
- The histogram of |h| keeps the whole iron volume: Σ volume = V_iron = 5.28·10⁻⁴ m³, and h_max 303 A/m per A lies
  inside the bins.

**T4. Two numbers rest on extrapolations that did not converge.** Nit. [neutral]
- `G_z` (the normal flux's eddy form) has a Richardson step of −26 % (c04, c02). Yet README §4 and the check
  `open_normal` give «about 0.6 %» from the extrapolated value. The finest grid gives 0.79 %.
- `test_the_open_core_hysteresis_integral`'s docstring says «the 3-D field's largest 244 A/m per ampere» and «below
  25 A/m at 50 and 100 mA». The table's 2.5 mm value is 303 A/m per A, which makes 30 A/m at 0.1 A.
- Neither changes a shown result: both are informations.

### R: robustness, cost, CI

**R1. The «energy» check's tolerance and the README disagree, and one point sits 2 % below the tolerance.** Nit.
[neutral]
- The world's check uses 10⁻⁴. README §3 says «≤ 3·10⁻⁴ at reltol 1e-5», and the bench test uses 3·10⁻⁴.
- In the build, `explore` {562 14, closed, 10 µF, 47 Ω, 2 V} gives 9.81·10⁻⁵, and `lab.period` gives 8.33·10⁻⁵
  (c02 (a)).
- A one-ulp change of C or of the charge leaves the residual and the step count unchanged (c03 (b): 9.8113·10⁻⁵, 5346
  steps). So the margin is a property of the integration, not rounding noise, and a runner with other rounding is
  unlikely to tip it.
- The README and the check should still name one tolerance.

**R2. Cost and size are as claimed.** [useful]
- The manifests sum to 6162 CPU s = 1.71 h, and 11.996 MB: atlases 11.80, recordings 0.20 (c02 (a)).
- Each atlas is below 6 MB; the largest is «Resonance» at 4.32 MB.
- The world is at its 12 MB target.
- The heaviest single points, recomputed:
  - 285 s and 246 s for two iron resonance points;
  - 573 s for the transformer point with its two l_e sensitivity benches.
- Each is bit-identical to the build (c03 (a)).
- With `--jobs 4` the world needs about 0.5 h of wall time on this host, so a runner twice as slow stays well inside
  2 h.
- The closures are robust: the series iron points needed at most 5 of the allowed 12 tight periods, and the
  transformer at most 1 of 8 (c02 (a)). Their «smallest margin» of 3·10⁻⁴ is only the stop rule
  (iterate until ≤ 10⁻³).

**R3. The ways on the iron and the captions are never asserted in CI.** Should-fix. [weakens]
- `tests/test_s46_screens.py` runs them only with a built atlas whose key matches, or with `LFVIZ_S46_SLOW=1`.
- CI's `viz-tests` job has no recordings. The `record` job runs `site/record.py`, which fails only on a world check,
  not on these tests.
- So README's «each computed and asserted on the built atlas» holds only for a local build.
- After the diff D1 is applied, the keys will match a fresh build. Before it, the implementers' build is skipped too
  (c00).
- `test_the_captions_numbers_are_the_runs` also checks only the free ring's f and Q and the three transformer ratios.
  It does not check U₁, U₁₀ or τ, the iron's T0, T1 and split, or the transformer's three currents. c02 (b) found them
  right.
- Fix:
  - check every `WATCH` number in the captions test;
  - and either run the iron ways on the recorded atlas in the `record` job, or say in the README that they are checked
    on a local build.

**R4. The air ring's period check is an information when Q < 3, and the README does not say so.** Nit. [neutral]
- 10 of the 48 air and open-core points report it as an information.
- One is {562 15, none, 10 µF, 47 Ω}: rel −4.5·10⁻³ against the tolerance 2·10⁻⁴ (c02 (a)).
- README §3's row «the air and open-core rings' period … 2e-4» should add «for Q ≥ 3 (below, an information)».

### V: the view

**V1. The earth's arrow shows the rounding residue of the frame's currents as a current into the earth.** Nit.
[neutral]
- `schematic.js` draws an earth's current from its own KCL over the frame's currents, which are rounded to 8 digits.
- In Lab part 1 with the clip at the generator's return, all three earthed returns sit on node 0, so no current flows
  into the earth.
- Yet the screenshot `look_en_1280_lab.png` shows «↓ 7.83 pA» at the earth.
- The Explore layout's comment in `view.js` names this effect and removes the arrow there (`clip: none`). The `return`
  choice keeps `arrow: true`.
- Fix: draw the arrow only for `far`, or zero a residue below the frame's rounding.

**V2. The resonance curve's vertical scale is taken from every frame, including frequencies not yet reached.** Nit.
[neutral]
- `drawCurve` uses `imax = max(I)` over all of `axis.frames`.
- So the axis already shows the peak's height while the slider is at the first frequency (`look_en_1280_resonance.png`:
  64 mA full scale, one point drawn).
- An axis is not time, so this breaks no rule. But the curve «drawn up to the frame» then hints at what is to come.
- Fix: scale to the frames up to `axis.i`, or state that the scale is the sweep's.

**V3.** [useful] The drawing logic was checked against the netlists:
- every voltmeter place matches `VM_PLACES`;
- the CH2 clip choices match;
- the rheostat's pins match `Rheostat(name, a, w, b)` and the header's (a, b, w) order;
- the transformer's ground leads match;
- the ring's probes match.

### I: languages and documents

**I1.** [useful]
- The i18n catalogue tests pass (c00).
- The numbers in `README.md` and `README.ru.md` are the same multiset, apart from section numbers.
- The RU texts that were read are faithful, P2's sentence included.
- The RU texts quote the coil's printed English label «Inductance without iron core» as a quotation. That is acceptable
  as a source's own words.

### D: the framework diffs

**D1. `atlas_noted_null.diff` (`site/atlas.py`, `_unread_at`).** Correct and minimal. [neutral]
- An instrument's null sigma is excused only when its source is null and carries a note («a null with a reason»).
- A null source without a note is still reported by the first clause.
- A present source with a null sigma is still reported.
- So no existing check is weakened. It is needed because S46's meters give no accuracy outside their band.

**D2. `demo_screens_ex4_kinds.diff`.** Correct. It does not weaken the existing checks. [neutral]
- `mosfet` and `transformer` keep their former paths.
- The new kinds compare the drawn current with the frame's own sub-current: `transformer_core` a1/a2, `rheostat` a and
  −b, `switch2` c. These are the names `viz.py` writes (`T.a1`, `RL.a`/`RL.b`, `S.c`).
- A missing sub-current yields `undefined`, which the «bad» list catches.
- `computed` for these kinds needs only one `id.` key, as it already did for `transformer`, so it is no weaker than
  before.

---

## Summary

| id | severity | tag | one line |
|---|---|---|---|
| P1 | should-fix | [weakens] | the iron ring's drift and loss split come from the assumed sub-26 A/m law; the captions state them as fact |
| T1 | should-fix | [weakens] | the leakage's stated 1.3 % uncertainty is a first-order assumption; the observed orders give 5–25 %; mixed orders |
| P2 | should-fix | [error in earlier] | the drawer's «(below 10⁻³ here)» is false: R gives up to 3.2·10⁻³, the film's C(f) ±1.5·10⁻³ |
| P3 | should-fix | [error in earlier] | README way 4's «Q 3.6» is a grid artefact; the loop's Q is 3.14 |
| R3 | should-fix | [weakens] | the iron ways and most caption numbers are never asserted in CI; the captions test checks a subset |
| P4 | nit | [neutral] | the capacitor's R_s is left out unstated (Q 18.29 → 18.20) |
| T2 | nit | [error in earlier] | «same for every partner within 0.2 %» is 0.9 % |
| T4 | nit | [neutral] | G_z's −26 % extrapolation behind «0.6 %»; a stale 244 A/m in a test docstring |
| R1 | nit | [neutral] | the energy tolerance is 10⁻⁴ in the check and 3·10⁻⁴ in the README; margin 2 %, ulp-stable |
| R4 | nit | [neutral] | the period check becomes an information below Q = 3, which the README does not say |
| V1 | nit | [neutral] | a pA earth arrow from rounding in Lab part 1 with the clip at the return |
| V2 | nit | [neutral] | the resonance curve's scale shows the peak before the sweep reaches it |
| P5, P6, T3, R2, V3, I1 | — | [useful] | numbers reproduced; no ferroresonant second state; table bit-exact; 1.71 CPU-h, 12.0 MB as claimed |
| D1, D2 | — | [neutral] | both diffs correct and minimal; neither weakens a check |

CPU used by this review: about 0.8 CPU-h, mostly c00 (suites), c03 (three heavy points, four rings) and c05 (two
downward sweeps).
