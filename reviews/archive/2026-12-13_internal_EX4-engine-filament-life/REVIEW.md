# Internal review R-E4c: the engine's tungsten evaporation and the filament's life bound (snapshot of c573e31 + working tree, 2026-12-13)

**Status: awaiting processing.** The reviewer does not process this review (`reviews/README.md`, `AGENTS.md` §3 rule 6).

**Scope.** Only the engine diff of step W46c (6 files, +164 −4), the owner's choice of 2026-12-13 (`AGENTS.md` §1)
after review R-S4d P1:
- `lfphys/lfphys/core/data.py`: `tungsten_vapor_pressure`, `tungsten_evaporation_rate`, `TUNGSTEN_EVAP`, the tables
  `TUNGSTEN_EVAP_SZWARC`, `_LANGMUIR`, `_ZWIKKER`, the `DATASETS` entry `tungsten_evaporation_szwarc`;
- `lfphys/lfphys/theories/models/circuit_devices.py`: `Filament.LIFE_F`, `evaporation_rate`, `life_bound`,
  `life_at_rating`, `life_ratio`;
- `lfphys/lfphys/locales/ru.json` (8 entries), `lfphys/README.md` (two rows);
- `lfphys/tests/test_circuit_devices.py::test_filament_life_bound_by_evaporation`,
  `lfphys/tests/test_data_electric.py::test_tungsten_evaporation_against_its_tables` and the datasets test.

The rest of `Filament` (`from_rating`, `steady_temperature`, `resistance`, `radiated_power`) and `core.data`'s
`_check`, `TUNGSTEN` and `tungsten_length_ratio` were read only where the diff uses them. The S46 world that will show
the life is not in scope.

**What was reviewed.** A frozen snapshot, not the live tree: HEAD c573e31 plus the uncommitted changes as of
2026-12-13 09:56 (EET), and the diff of the six files taken from it.

**Method.**
- Docker image `lfphys-viz`: `--memory 6g --cpus 2 --cpuset-cpus 4-5`, `LFPHYS_NO_GPU=1`, run as the user, the
  reviewed tree read-only at `/lf`, this folder read-only at `/rv`, a scratch folder outside the repository at `/out`.
  Containers are named `lf-ex4-re4c-*`. `drun.sh` is the wrapper and `run.sh` reruns everything (`SNAP`, `SCRATCH`).
- Every `c0*.py` takes `--help`, and its output is the `.txt` of the same name. `c00_tests.sh` is a shell step.
- The source tables were read by the reviewer from the scan rendered at 300 and 600 dpi (not from the PDF's OCR text
  layer) and typed into `c01_sources.py`.
- I formed my view from the code, my own computations and the sources below. The implementer's notes were not read.

**Sources fetched** (no personal data in the requests; kept outside the repository with their sha256):
- Szwarc, Plante and Diamond, «Vapor Pressure and Heat of Sublimation of Tungsten», J. Res. NBS 69A, 417 (1965),
  `https://nvlpubs.nist.gov/nistpubs/jres/69A/jresv69An5p417_A1b.pdf`, sha256
  `7c1dc8b1150889b7c0581e433f93cd5813508b431aa169d2ddfa1b782011a2a8` (the same file as the code cites). Read: the
  abstract and p. 419 («Our recommended equation … logP(atm) = 7.933 − 45087/T (2574 to 3183 °K)»; eq. (2) with
  R′ = R ln10, so the log is decimal), eq. (1) and footnote 5 (p. 418: R = 8.3143, A_r 183.85, 1 atm = 1 013 250
  dyn cm⁻²), the area at temperature a = a₀[1 + 2β(T − 300)], β = 6·10⁻⁶ (p. 419), tables 2, 3 and 4.
- Pound, «Selected Values of Evaporation and Condensation Coefficients for Simple Substances», J. Phys. Chem. Ref.
  Data 1, 135 (1972), `https://srd.nist.gov/jpcrdreprint/1.3253096.pdf`, sha256
  `e7a550e0b7698a348fafceec18b7a355487edc689b389d49f5663ce8492eb14c` (the same file as the code cites; the
  `/JPCRD/jpcrdreprint/` path answers 404).
- Wikipedia, «Vapor pressures of the elements», wikitext
  (`https://en.wikipedia.org/w/index.php?title=Vapor_pressures_of_the_elements&action=raw`, read 2026-12-13, sha256
  `7c24643017c609f4aea9ef1328688aaecc79149e5460eaa6bb04480967a626bc`). Tungsten's «CR2» rows: «solid, 298 K to
  2350 K: log (''P''/Pa) = 7.951 - 44094 / (''T''/K) + 1.3677 log (''T''/K)» (the code's equation, verbatim) and
  «solid, 2200 K to 2500 K: log (''P''/Pa) = -49.521 - 57687 / (''T''/K) - 12.2231 log (''T''/K)», which gives
  10⁻¹¹⁵ Pa at 2350 K and is corrupt on the page (the code rightly does not use it).
- RS Components' data sheets of two 2.5 V miniature lamps, for the scale of a rated life only:
  `https://docs.rs-online.com/5508/0900766b815869f8.pdf` (E10, 2.5 V, 300 mA, «Life Hours 15 h»; sha256
  `84484a008d76afda7a121d429652594d76a786aedd535784cd5682467897b1ad`) and
  `https://docs.rs-online.com/4ac8/0900766b815869af.pdf` (P13.5s, 2.5 V, 300 mA, krypton-filled, «10 h»; sha256
  `c07d92bbc229b764ae229cdde640b8d97215d41a2c85eff26ea167224fefb1df`). No data sheet of a 2.5 V 0.1 A lamp was found,
  and none of LD's 505 11 (LD prints only the rating).

Severity: **error** / **should-fix** / **nit**. Each finding also carries a status tag (`AGENTS.md` §3 rule 11):
[useful] / [neutral] / [weakens] / [error in earlier].

**The implementer's claims, in short.**

| claim | verdict |
|---|---|
| Szwarc's recommended «logP(atm) = 7.933 - 45087/T», own data 2574–3183 K | correct, decimal log, atm (c01) |
| their re-evaluation of the 1927 rates of Langmuir and Zwikker | correct source; one row omitted and one digit wrong (D1) |
| Pound: evaporation coefficient 0.998 ± 0.0005 | the number is Pound's, but it is a **condensation** coefficient (D3); α cancels anyway (P4) |
| CRC after Alcock et al. via Wikipedia | equation correct; within 13 % to 2350 K correct; «30 % lower near the melting point» has the sign wrong (D2) |
| measured 2383–3283 K, a straight line over 293.15–3695 K | the range is right only with the 3283 K row the code dropped (D1); the refusal above 3695 K works (N4) |
| life = time to lose f = 10 % of d uniformly, mean rate over the samples, expansion corrected | the formula and the averaging are right (P4) |
| «exact for a uniform cylinder», «an upper bound because of hot spots» | exact only at a held temperature; at a stiff source the uniform cylinder cools and lives 1.4–1.5 × longer; not a bound (P2) |
| 505 11 at its rating: 439 h | reproduced; but set by the assumed T_op: 17 000 h at 2300 K, 19 h at 2700 K (P1) |
| evaporation gives n ≈ 15 in life ∝ V⁻ⁿ at 1.02–1.10 × V | reproduced (15.1–14.9); not circular, but it checks only the slope ΔH·dlnT/dlnV (P4, T2) |
| uncertainty ×0.7–1.5 (rate) and ×0.5–2 (f) | incomplete: T_op moves the over-drive life ×0.1–×15 (P1); the rate in the extrapolated range ×0.9–1.8 (P3) |

---

## Findings

### P: physics

**P1. The assumed operating temperature dominates the life, and the stated uncertainty leaves it out.** Error.
[weakens]

505 11 publishes only its rating, so the filament is sized at an assumed T_op (2500 K; the bench states 2300 and
2700 K as its sensitivity). The evaporation rate varies as exp(−103 800 K/T), so the life follows T_op steeply
(c02 (b)):

| T_op | d₀ | life at the rating | DC 5.39 V (LD 1 : 4, 47 Ω, 8 V) | DC 4.92 V (LD 1 : 8, 47 Ω, 6 V) |
|---|---|---|---|---|
| 2300 K | 17.40 µm | 16 986 h | 3054 K, 1009 s | 2953 K, 3163 s |
| 2500 K | 16.01 µm | 439.0 h | 3316 K, 65.4 s | 3207 K, 186 s |
| 2700 K | 14.81 µm | 19.4 h | 3577 K, 6.4 s | 3461 K, 16.7 s |

(The lamp voltages are R-S4d's for the shown points; they change by under 0.4 % with T_op there. DC, no ripple: the
ripple roughly halves these, P4.)

- Within the bench's own stated sensitivity the life of an over-driven point moves by a factor of about 160. The
  stated ×0.7–1.5 (rate) and ×0.5–2 (f) together span a factor of about 9.
- The owner's 10-minute line is crossed inside it: LD's 1 : 4 step at 8 V is 17 min at 2300 K and 6 s at 2700 K.
- The only published lives of 2.5 V E10 lamps found (RS, 0.3 A: 15 h; krypton P13.5s: 10 h) are at the 2700 K end
  of this model, not at its 439 h. They are other lamps (higher current, maybe gas-filled), so they do not fix T_op
  for 505 11; they show that 439 h is not corroborated by anything.

Fix:
- State T_op as the leading uncertainty of the life wherever the life is stated, and compute the life at 2300 and
  2700 K beside 2500 K (the world can show «about N s (N₁–N₂ s)»), or classify a point as burning out only when it
  does so across the T_op range.
- If any rated life of 505 11 can be found (LD's catalogue, its supplier), use it to fix T_op through
  `life_at_rating`; otherwise say that the rated life is not known.

**P2. «Upper bound» and «exact for a uniform cylinder» are not established.** Error. [weakens]

`life_bound` holds the temperature where it is while the diameter falls. Its docstring lists that as a reason for an
upper bound («the operating point is held where it is (the thinning's own change of it left out)»), and the brief
says the thinning filament «runs hotter». That depends on the source:
- A uniformly thinner filament has R ∝ 1/d² and a radiating area ∝ d. Across a fixed voltage it takes less power per
  area and **cools**; at a fixed current it heats.
- c02 (c) integrates the uniform thinning to 0.9 d₀ with the temperature re-solved at each diameter:

  | source | at the rating (2500 K): T at 0.9 d₀, time / `life_bound` | at 5.39 V (3316 K) |
  |---|---|---|
  | voltage | −48 K, **1.53** | −63 K, **1.36** |
  | behind R_s = 0.2 R_hot | −20 K, 1.18 | −26 K, 1.13 |
  | behind R_s = R_hot | +55 K, 0.65 | +72 K, 0.73 |
  | current | +276 K, 0.24 | +364 K, 0.31 |

- So `life_bound` is exact for a uniform cylinder only at a held temperature. Behind a stiff source (the rating, and
  probably the transformer points: R-S4d's 1 : 4 lamp sees roughly 94 Ω/16 plus the windings, small against its
  35 Ω) the uniform cylinder lives 1.1–1.5 × longer than `life_bound`. Behind the direct line (94 Ω against 19–37 Ω)
  it lives shorter.

Other effects that lengthen the real life against the model:
- A real miniature filament is usually coiled; atoms leaving the inner side of a turn land partly on the next turn,
  so the net loss per area is below the straight wire's. The model's filament is straight.
- If 505 11 were gas-filled, the gas would suppress the evaporation by a large factor. LD does not say; such small
  bulbs are commonly vacuum, and the `Filament` model (radiation only) already assumes vacuum. It is an assumption
  of the life too, and should be stated as such.

Effects that shorten it: hot spots (the docstring's argument), the 100 Hz thermal cycling of an AC lamp (R-S4d:
±230 K at 1 : 4, 0 Ω, 8 V), recrystallisation and grain-boundary sliding of the hot wire. None is computed.

Net: the number is an order-of-magnitude **estimate** of the evaporation life under stated assumptions (vacuum, the
T_op, f, a held temperature), not a bound in either direction. The S46 wording «a real bulb burns out within about
N s» is compatible with an estimate.

Fix:
- Replace «upper bound» by «estimate» in the docstrings, the README row and the module docstring; remove «exact for
  a uniform cylinder» or qualify it «at a held temperature».
- Optionally take the drift into account: the integral over d with the Thevenin source is cheap (c02 (c) does it in
  40 steady-state solves), and would make the uniform-cylinder part exact.
- State the vacuum assumption next to the life.

**P3. The screen's temperatures lie in the extrapolated range, where the line is least constrained.** Should-fix.
[weakens]

An over-driven lamp runs at 3300–3690 K (P1; R-S4d's peaks up to 3680 K). The line is measured to 3183 K (Szwarc) and
to 3123 K in the code's 1927 tables. There (c01 (b), (e)):
- the only measured point above 3183 K, Langmuir's 3283 K (30.0·10⁻⁶ g cm⁻² s⁻¹), lies **+81 %** above the line; the
  code dropped it (D1);
- 24 of the 27 printed 1927 rates lie above the line (Langmuir +16…+81 %, Zwikker −11…+51 %);
- CRC's equation (extrapolated beyond 2350 K) lies 1.36–1.45 × above the line at 3400–3695 K;
- Szwarc's own second-law line 7.790 − 44680/T lies 0.93–0.95 × the line there.

So the rate where the screen works is uncertain by about ×0.9–1.8, and the line sits at the slow end: the life it
gives is the long end. Fix: state ×0.9–1.8 (or the like) for T above 3183 K, with these reasons.

**P4. The physics that was verified.** [useful]
- **The flux.** Γ = α p √(M/2πRT) with p in Pa, M = 0.18384 kg/mol, R in J/(mol K): kg m⁻² s⁻¹. Table 2's printed
  pressures are reproduced from its own weight losses, durations and area by eq. (1) to 1.9·10⁻³ (the printed
  digits), and the code's rate turned back into a pressure with the source's constants agrees with the line to
  3.7·10⁻⁵ (183.84 against 183.85). The measured mass fluxes of table 2 lie −17…+14 % from the code's rate (c01 (c)).
- **α cancels.** Szwarc computed P from the measured loss with α = 1, and the code turns P back into a loss with
  α = 1. The free-evaporation rate is therefore the measured rate whatever the true α is; Pound's number is not
  needed for it (D3).
- **The thinning.** m = ρ₀πd₀²l₀/4 on the room dimensions, the hot area πd₀l₀λ²: dd₀/dt = −2Γλ²/ρ₀. The same life
  written in the hot dimensions (d_T = λd₀, ρ_T = ρ₀/λ³, dd_T/dt = −2Γ/ρ_T, f of d_T) agrees to 2·10⁻¹⁶
  (c02 (a)). The density used is the right one for the room-temperature diameter. Szwarc also referred his rates to
  the area at temperature, as the code assumes.
- **The ripple.** `life_bound` averages Γ(T(t)), not Γ(T̄): for ±230 K about 3450 K the mean rate is 2.07 × the rate
  at the mean (c02 (d)).
- **The exponent.** n = 15.13 / 15.05 / 14.91 at 1.02 / 1.05 / 1.10 × V, reproduced. It is not circular (nothing is
  fitted to the empirical law), but it is fixed by two things only: n ≈ (B ln10/T_op − ½)·dlnT/dlnV with
  dlnT/dlnV = 0.37 from the filament's laws. It is 16.5 at 2300 K and 14.0 at 2700 K, inside 12–16 at any T_op. A
  vapour-pressure line with the right heat of sublimation and a prefactor wrong by ×3 gives the same n, so the
  agreement checks ΔH and T(V), not the absolute life (T2). The empirical n itself reflects evaporation-limited
  life, so agreement is expected rather than independent evidence.
- **The CRC check** to 2350 K: CRC/line 1.056–1.110 at 2000–2350 K, within the stated 13 %.

### N: numerics and code

**N1. Inputs accepted that should not be.** Nit. [neutral]
- `life_bound(["3000"])` returns a life (NumPy converts the string); `["abc"]` raises an uncoded `ValueError`.
- A 2-D array is silently ravelled.
- f up to 0.999 is accepted; a linear thinning to 0.1 % of d is meaningless. A ceiling such as 0.5 would match the
  model's validity.
- A filament at exactly 3695 K gets a life (2.76 s); a `burnt` filament still gets one. The caller (the world) must
  not ask; say so in the docstring.

**N2. The samples' convention is stated but not checked.** Nit. [neutral]
- «equally spaced over one period»: passing both ends of the period (401 points) changes the life by 1.3·10⁻³;
  passing an adaptive solver's step points would weight the samples by the step density.
- Fix: accept (t, T) and integrate with the trapezoid rule over one period, or say in the docstring that the endpoint
  is excluded.

**N3. Small style points.** Nit. [neutral]
- `tungsten_evaporation_rate` imports NumPy and SciPy inside the function on each call; the module already uses
  NumPy elsewhere.
- `tungsten_evaporation_rate` checks the range itself, then `tungsten_vapor_pressure` checks it again; harmless.

**N4. What was verified.** [useful]
- Determinism: repeated calls are bitwise equal.
- NaN, T < 293.15 K and T > 3695 K are refused with `data.out_of_range` («tungsten's evaporation rate: 3695.5 K is
  outside the data's range 293.15–3695 K»); an empty sample list, f ∉ (0, 1) and f = NaN with
  `device.bad_parameter`; `life_at_rating` and `life_ratio` of a filament not made from a rating likewise.
- At 293.15 K the pressure is 10⁻¹⁴¹ Pa and the life 3·10¹⁴¹ s: no underflow, no division by zero.

### T: tests

**T1. The 1927 band is fitted to the kept rows, and the dropped row is the one that breaks it.** Should-fix.
[weakens]
- The test asserts line/measured − 1 within −0.44…+0.14 for the code's 26 rows (the minimum there is −0.431, at
  Langmuir's 2511 K).
- With Langmuir's 3283 K row, as printed, the minimum is **−0.446**: the test would fail (c01 (b)).
- Fix: restore the row and widen the band, or keep it out with a stated reason in the comment and in `validity`.

**T2. What the tests can and cannot catch.** Should-fix. [neutral]

c02 (f) mutates the formula and runs the two new tests:

| mutation | data test | life test |
|---|---|---|
| ln instead of log₁₀ | caught | caught |
| atm not turned into Pa | caught | caught |
| rate × 10 | caught | caught |
| rate × 3, rate × 0.5 | caught | **passes** |
| M in g/mol | caught | caught |
| 2π dropped | caught | **passes** |
| g cm⁻² s⁻¹ for kg m⁻² s⁻¹ (× 0.1) | caught | caught |
| λ² dropped in `Filament.evaporation_rate` | **passes** | **passes** |

- The data test guards the rate well. The life test's absolute window (100–3000 h at the rating) and its n window
  (12–18) let a factor 3 through: n does not see the prefactor (P4).
- The expansion factor λ² (2.5 % at 2500 K, 4.6 % at 3600 K) is not tested by anything. Add c02 (a)'s identity
  (the life in the hot dimensions) as a test.
- The test's ripple assertion `life_bound(ripple) == life_bound([T0]) / mean(rate/G)` restates the implementation;
  the strict `<` before it is the real check (it fails for Γ(T̄)).
- The docstring says the hand integration matches the closed form «to 10⁻⁶»; the assertion is `rel=1e-4`. It says
  n = 12–16; the assertion admits 12–18.
- The extrapolated range (3183–3695 K), where the screen works, is tested against nothing (P3). Add the CRC and
  second-law ratios there as stated bands, so that `validity` is pinned.

**T3. The suites.** [neutral] (`c00_tests.txt`)
- The two new tests: 2 passed.
- `test_data_electric.py` and the filament/lamp tests of `test_circuit_devices.py`: 26 passed.
- The engine's i18n tests (`lfphys/tests/test_i18n_engine.py`): 159 passed.
- The visualizations' i18n tests (catalogue, completeness, unused entries, no Cyrillic): 55 passed, **1 failed**,
  `test_every_msgid_of_the_code_is_translated`. The two untranslated msgids belong to the S46 world's work in
  progress in the snapshot, not to this diff: `viz.py:295` «A real bulb's life here (an upper bound by tungsten's
  evaporation)» and `viz.py:1287` «over a million minutes (about two years)». They are out of scope here. The first
  already carries «upper bound» to the screen (P2).

### D: documents and sources

**D1. Two transcription faults in the 1927 tables, and the «checked» claim.** Should-fix. [error in earlier]
- Zwikker (table 3), 2648 K: the code has **0.00960**, the scan prints **.00969** (600 dpi crop; its own pressure
  column, .829 atm·10⁻⁹, agrees with .00969: P/rate/√T = 1.664 for every other row). The PDF's OCR text layer reads
  «.00960», so the value was likely taken from the OCR layer. Effect on the rate: 0.9 % on one row.
- Langmuir (table 4): the row «3300 | 3283 | 30.0 | 2860 | 199.6» (fourth in the printed order) is **missing**. The
  validity text still names the range «2383 to 3283 K», which only that row reaches; the code's 1927 rows end at
  3123 K. No reason is given.
- `DATASETS[…]["checked"]` says «against the downloaded texts: the equation, the three tables and the vaporization
  coefficient». That does not hold for tables 3 and 4 (and see D3).
- Fix: correct the digit, restore the row (or state why it is excluded), and re-read the tables from the scan.

**D2. The scatter and the CRC comparison are stated with the sign the wrong way round.** Should-fix. [weakens]
- `validity`: «the measurements scatter about the line by −13…+21 % (their own) and −44…+14 % (1927)». These are
  line/measured − 1 (the test's convention). As «measurements about the line», measured/line − 1, they are
  −17…+14 % (Szwarc) and **−11…+76 %** (1927, the code's rows; +81 % with the 3283 K row). A reader takes the
  printed band to say that the 1927 rates lie mostly below the line; they lie mostly above it (P3).
- «CRC's equation after Alcock et al. lies … 30 % lower near the melting point»: CRC/line is **1.447** at 3695 K
  (c01 (e)). CRC lies 45 % higher; the line is 31 % lower than CRC.
- The Russian `validity` carries the same two statements («на 30 % ниже у температуры плавления»).
- Fix: state the bands as measured/line, and «CRC lies 45 % above the line near the melting point (both
  extrapolated)», in both languages.

**D3. Pound's 0.998 is a condensation coefficient.** Should-fix. [weakens]
- The quoted row is in Pound's Table 3, «Selected values of measured condensation coefficients, α_c, for solids»:
  tungsten vapour on polycrystalline tungsten at «2200 ±20 K» (and a second row at 900 K), «Mass spectrometry»,
  «0.998 ± 0.0005», Chupka et al. 1963. Table 1, the evaporation coefficients of solids, has no tungsten.
- Pound's §1: «one cannot expect that they will be equal in all cases» (the evaporation and condensation
  coefficients).
- The code calls it the «vaporization coefficient» and «Pound's compilation: 0.998 ± 0.0005» in the user-visible
  `statement` (English and Russian).
- Since α cancels (P4), the honest statement is shorter: «with α = 1, as the source used to turn its measured losses
  into pressures, so the rate is the measured one».

**D4. Table 3's unit.** Nit. [neutral]
- Szwarc's table 3 heads its rate column «g cm⁻² sec⁻¹ ×10⁹», table 4 «×10⁶». The pressure columns show that both are
  10⁻⁶ g cm⁻² s⁻¹ (c01 (d): P/rate/√T = 1.661–1.668 in table 3, 1.661–1.669 in table 4, 1.664 from eq. (1) with
  10⁻⁶).
- The code uses 10⁻⁶ for both, correctly, but silently. A reader checking against the scan finds ×10⁹. Add one
  sentence: «table 3's header prints ×10⁹, a misprint: its own pressures need ×10⁶».

**D5. The README row.** Nit. [neutral]
«an upper bound of the filament's life» (P2) and «n ≈ 15» (true at T_op = 2500 K; 14.0–16.5 over the stated T_op
range).

### I: i18n (rule 13)

**I1. The eight new msgids.** Nit. [neutral]
- c03: every msgid on the added code lines has a Russian entry, and every added entry is used. No Cyrillic in the
  English. The Russian keeps only formula symbols (P, T, M, RT) and «CRC», the handbook's name as in English. The
  numbers agree, with decimal commas.
- «a fraction of its diameter between 0 and 1» / «доля её диаметра от 0 до 1»: the code refuses 0 and 1; «от 0 до
  1» reads as inclusive. Use «strictly between 0 and 1» / «строго между 0 и 1».
- The Russian `validity` inherits D2's sign errors.

---

## Summary of counts

| | error | should-fix | nit | verified ([useful]) |
|---|---|---|---|---|
| P | 2 (P1, P2) | 1 (P3) | – | P4 |
| N | – | – | 3 (N1–N3) | N4 |
| T | – | 2 (T1, T2) | – | (T3 neutral) |
| D | – | 3 (D1, D2, D3) | 2 (D4, D5) | – |
| I | – | – | 1 (I1) | – |
| **total** | **2** | **6** | **6** | |

## Checks in this folder

| file | what |
|---|---|
| `c00_tests.sh` | the two new tests, `test_data_electric.py`, the filament tests, the engine's and the visualizations' i18n tests |
| `c01_sources.py` | the code's tables against the reviewer's reading of the scan; every row's deviation; table 2 by eq. (1); table 3's unit; the line against the second-law line and CRC |
| `c02_life.py` | the life in the hot dimensions; T_op 2300/2500/2700 K; the drift of uniform thinning by source; the ripple; edge cases; mutations against the tests |
| `c03_i18n.py` | rule 13 for the added msgids (reads the reviewed diff) |
