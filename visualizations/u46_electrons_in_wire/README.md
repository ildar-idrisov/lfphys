# u46 — electrons in a wire: I = nqvA

**English** | [Русский](README.ru.md)

A wrapper over the engine `lfphys` (EX3 electricity design `lfphys/sources/explore_EX3_electricity_2026-11-29_design.md`
§2.6, §4.2). A steady current in a copper wire is carried by its conduction electrons: 8.425·10²⁸ of them in a cubic
metre, each moving in the model at the Fermi speed of 1570 km/s in a random direction between collisions 24 fs apart
(a simplification: the model's tagged electron is a Fermi-surface electron; see «Approximations»), all of them
drifting against the current at a speed of micrometres per second. Tagged electrons show what that means: in a second
one of them drifts 74 µm along a wire of 1 mm² at 1 A but wanders 0.2 m either way, so its path shows nothing of the
current, while the mean of many shows it as soon as their number and the time are large enough. The same density is
then read from the Hall voltage of a copper foil on PHYWE's bench, where real copper departs from the free-electron
model.

## What the run computes (engine modules)

| module | layer | role |
|---|---|---|
| `theories.models.free_electrons` | model | copper's electron gas from its measured data: n = ρ_m N_A/M (one electron per atom), v_F = ħ(3π²n)^⅓/m, τ = m/(ne²ρ), ℓ = v_Fτ, D = v_F²τ/3, µ = eτ/m; the drift v_d = I/(nqA) and the field ρJ; a tagged electron's displacement in a time t ≥ 1000τ (normal, exact mean v_d t and variance 2τ²(t/τ − 1 + e^{−t/τ})(v_F²/3 + v_d²)); the exact flights (the second method); the Hall coefficient −1/(ne), the Hall voltage R_H·I·B/d, the Drude tensor, ω_cτ |
| `core.data` (`copper_iacs`) | core | standard annealed copper (NBS Handbook 100): 8.89 g/cm³, 1.7241 µΩ·cm at 20 °C, the IEC temperature coefficient 0.00393 /K; A_r = 63.546 (CIAAW) |
| `theories.models.instruments_electric` | model | the Fluke 87V multimeter by its manual: the current input's ranges, resolution and accuracy (the ammeter), the DC volts on the Hall amplifier's output |

## The model

* **The wire** (`experiment: drift`). A long straight copper wire of cross-section A (0.5, 1 or 2.5 mm²) held at
  20 °C carries a steady current I (0.1, 1 or 10 A). Its electron gas is the engine's: n = 8.425·10²⁸ m⁻³, v_F =
  1570 km/s, τ = 24.4 fs, ℓ = 38.4 nm, D = 0.0201 m²/s; the drift is v_d = I/(nqA) with q = −e, negative along the
  current (0.0741 mm/s at 1 A in 1 mm²).
* **Tagged electrons.** At t = 0, N electrons (1 to 10¹⁰) at one cross-section are tagged and followed along the wire
  (`engine/wire.py TaggedElectrons`). From one sampled moment to the next (at least 1000 τ apart) each electron's step
  is drawn from the engine's normal law of a tagged electron (`free_electrons.sample_displacements`), independently of
  its earlier steps; up to 10⁶ electrons are kept one by one (the histogram), and the mean of the other N − 10⁶ is
  drawn from its exact law (`sample_mean_displacement`), so the mean is that of all N. The variance of one electron's
  displacement at a moment is the sum of its steps' variances (it equals the engine's exact variance at that time to
  a relative 10⁻⁹ on this bench). The law sampled (normal, mean v_d t, that variance) is drawn beside the histogram as
  expected counts per bin; it is the distribution of the sample, never a check on it.
* **The Hall bench** (`experiment: hall`). PHYWE's copper foil (LEP 5.3.03, carrier board 11803.00), 18 µm thick,
  carries I (1 to 10 A) in a field B across it (0 to 0.3 T). The Hall voltage V_H = R_H·I·B/d
  (`free_electrons.hall_voltage`; the potential of the edge the electrons are pushed to minus the other's, negative
  for copper) with copper's measured coefficient R_H = −(0.554 ± 0.004)·10⁻¹⁰ m³/C (PHYWE's value from its U_H against
  I at 0.25 T) or, as modified physics, the free-electron −1/(ne) = −0.7408·10⁻¹⁰ m³/C. It is amplified 10⁵ times and
  read by a Fluke 87V (its DC volts range and accuracy, referred back through the gain).
* **What a measurement gives.** n from the drift: n = I·t/(e·|⟨x⟩|·A), ⟨x⟩ the mean displacement; from the Hall voltage:
  n = I·B/(e·d·|U_H|) = −1/(e·R_H). Copper's measured coefficient gives n = 1.127·10²⁹ m⁻³, 1.337 times one electron
  per atom: copper's Fermi surface is not a sphere, and the measured coefficient departs from −1/(ne).

## The screens

* **Watch** («story», 40 s): 10⁸ tagged electrons at 1 A in 1 mm², from 1 µs to twenty minutes (the playback speeds
  up: 1 µs, 1 ms, 0.1 s, 3 s and about two minutes per played second), with captions.
* **Explore «Drift and diffusion»**: an axis screen over time (31 moments, 1 µs to 1 h: 1, 2, 5 × 10ⁿ s with one minute
  and one hour); controls «Current» (0.1, 1, 10 A), «Cross-section» (0.5, 1, 2.5 mm²) and «Tagged electrons» (1, 10²,
  10⁴, 10⁶, 10⁸, 10¹⁰): 54 points. The view: the histogram of the displacements on a window of ±4.5 one electron's
  spread (rounded up to 1, 2 or 5 × 10ⁿ m), the law sampled (overlay «the law sampled»), the start, the drift and the
  mean, the same three magnified on the mean's own scale, each electron a tick for N ≤ 100; beside it «Drift and
  spread against time» (overlay «drift and spread against time»): |v_d|·t, one electron's √Var and the mean's
  √(Var/N) on log-log axes with the run's means so far (filled: against the current; hollow: along it). Readouts: the
  mean displacement ± its spread with the drift as its reference, one electron's spread, the drift velocity, the drift
  ÷ the spread of the mean, the charge through a cross-section and the electrons per metre. (The design had the time as
  a control of four values, 216 points; the axis gives every point all 31 moments, so a student moves the time on one
  set-up and the atlas holds 54 points.)
* **Lab work**, a narrow bench in two parts, nothing hidden and nothing judged, with a task sheet the teacher may
  change (variants «Few electrons: 10⁶ for one second», «PHYWE's measurement: 10 A, copper's coefficient»):
  1. «n from the mean drift», on Explore's points: a clock, the mean displacement ± the spread of the mean, a
     micrometer on the wire's diameter (division 0.01 mm, ±0.005 mm), the Fluke 87V ammeter (its manual's accuracy) and
     the electrons' Fermi speed; formula columns A = π·d²/4, I·t/A, v = ⟨x⟩/t, n, and the two wrong ones (A = π·d², and n
     with the Fermi speed for the drift); the plot ⟨x⟩ against I·t/A through the origin, its slope 1/(nq).
  2. «n from the Hall voltage», its own axis atlas over the field (13 fields, 0 to 0.3 T) × «Current» (1, 2.5, 5, 7.5,
     10 A) × «Hall coefficient» (copper's measured, or the free-electron one as modified physics): 10 points; a
     teslameter (division 1 mT; its accuracy was not read: half a division), the ammeter, the foil's thickness and the
     Hall voltmeter; columns I·B/d, R_H = U_H/(I·B/d) and n; the plot U_H against I·B/d, its slope R_H.

## The ways of the bench (computed on the built atlas, seed 1, and on seeds 2–4)

Each way is read as Lab work reads (the instruments' divisions and errors, the formula columns, York's line); n in
10²⁸ m⁻³ (one electron per atom: 8.425). Part 1 is stochastic: the four values are seeds 1 (the built atlas), 2, 3, 4.

| # | way | outcome (seeds 1, 2, 3, 4) | design §4.2 |
|---|---|---|---|
| 1 | 10¹⁰ electrons for 1 s at 1 A in 1 mm²; one row, n = −I·t/(e·⟨x⟩·A) | ⟨x⟩ = −74.2, −71.2, −74.3, −73.1 µm ± 2.0 µm (2.7 % of the drift); n = 8.39 ± 0.24, 8.74 ± 0.26, 8.37 ± 0.24, 8.51 ± 0.25 | n within a few per cent: confirmed |
| 2 | 10⁸ for 60 s | ⟨x⟩ = −4368, −4552, −4552, −4419 µm ± 155 µm (3.5 %); n = 8.55 ± 0.32, 8.20 ± 0.29, 8.20 ± 0.29, 8.45 ± 0.31 | σ 155 µm against 4.45 mm: confirmed |
| 3 | 10⁶ for 1 s | ⟨x⟩ = −375, −416, −111, −321 µm ± 200 µm against a drift of 74 µm; n = 1.7 ± 1.1, 1.5 ± 0.9, 5.6 ± 28, 1.9 ± 1.6 | the drift below the noise, any n: confirmed |
| 4 | one electron for 1 s | ⟨x⟩ = −1.0·10⁴, −2.9·10⁴, +1.98·10⁵, +1.19·10⁵ µm ± 2.0·10⁵ µm; n = 0.06, 0.02, −0.003, −0.005 (of either sign) | ±0.2 m of either sign: confirmed |
| 5 | the diameter taken for the radius (A = π·d², column «n with A = π·d²») | exactly n/4 on every row (2.10, 2.19, 2.09, 2.13 on way 1's rows) | n four times too small: confirmed |
| 6 | the Fermi speed taken for the drift (n = I/(e·v_F·A)) | n = 3.96·10⁻¹⁰, smaller by 2.1·10¹⁰ (2.12, 2.20, 2.11, 2.15·10¹⁰ against way 1's n) | smaller by 2·10¹⁰: confirmed |
| 7 | 10¹⁰ at 1 h, all nine currents and wires, ⟨x⟩ against I·t/A through the origin | n = 8.433, 8.422, 8.419, 8.435 ± 0.029 (χ²/dof 0.53, 0.30, 0.20, 0.22): the micrometer's ±0.005 mm, not the electrons, limits it | (new) |
| 8 | 10¹⁰ for 1 µs | ⟨x⟩ = +0.0011, −0.0008, +0.0011, +0.0002 µm ± 0.0020 µm against a drift of 0.000074 µm: noise | (new) |
| 9 | 10¹⁰ at 1 A in 1 mm², all 31 moments in one fit | n = 8.419, 8.423, 8.426, 8.361 ± 0.028 | (new) |

Part 2 has no random part (its readings are the computed Hall voltage read by the instruments), so every seed gives the
same:

| # | way | outcome | design §4.2 |
|---|---|---|---|
| H1 | copper's measured coefficient, U_H against I·B/d over all 5 × 13 rows through the origin | slope −55.40 ± 0.04 µV·µm/(A·T) = R_H; n = 11.267 ± 0.008, 1.337 times one electron per atom (χ²/dof 0.003: the readings scatter only by their rounding, the bench's parasitic voltages not being modelled) | close to the free-electron n, the departure stated: the measured coefficient departs by 0.748 |
| H2 | one reading at PHYWE's set-up, 10 A at 0.25 T | U_H = −7.69 ± 0.014 µV; n = 11.27 ± 0.05 | (new) |
| H3 | the free-electron coefficient (modified physics) | slope −74.08 ± 0.05; n = 8.425 ± 0.006: the model gives back its own n | (new) |
| H4 | the weakest signal, 1 A at 0.025 T | U_H = −0.077 ± 0.001 µV; n = 11.26 ± 0.28 (2.5 %: the teslameter's half division is 2 % of B) | (new) |
| H5 | no field | U_H = 0; the column n is empty: «a division by zero» | (new) |

## Checks (the drawer «How we know this is right»)

* the tagged electron's variance along and across the wire by the engine's exact flights (20 000 electrons for 2000 τ:
  a Poisson clock of mean τ, each flight at v_F in a random direction, accelerated by the field), against the normal
  law's exact variances; tolerance five standard errors of a sample variance (5.0 % and 3.5 %);
* the shortest step of the paths in mean free times (the normal law from 1000 τ on);
* the wire's diameter in mean free paths (the bulk resistivity holds above 10³);
* information: the conductivity by Einstein's relation e²·g(E_F)·D against 1/ρ, the drift as −µE against I/(nqA) (both
  identities of the model), v_F against Drude's classical √(3k_BT/m) (13.6 times);
* the Hall bench: ω_cτ at 0.3 T (1.3·10⁻³, the weak-field regime), the amplifier's output on the multimeter not
  overloaded; information: the Hall voltage as E_y × width (an identity), Drude's tensor ρ_yx against B/(nq) (the
  free-electron set-up), the measured coefficient ÷ the free-electron one (0.748).

## Approximations (stated in the run's header)

* a long straight wire: the electrons far from its ends (in an hour one wanders about 12 m either way) and from its
  surface (the wire is 2·10⁴–4·10⁴ mean free paths across);
* the engine's free-electron gas: a spherical Fermi surface, one isotropic relaxation time, one conduction electron
  per atom; the relaxation time from the measured resistivity; the wire held at its temperature (its heating not
  computed);
* each tagged electron moves at the Fermi speed between collisions, with the Fermi surface's relaxation time: a
  simplification of the Sommerfeld gas, whose electrons' speeds fill 0 … v_F (mean ¾ v_F) and of which only those
  within about k_BT of the Fermi energy can scatter; D = v_F²τ/3 is the Fermi-surface electrons' diffusion constant,
  the one that enters the conductivity (σ = e²·g(E_F)·D) (review 2026-12-06 U9);
* tagged electrons are a thought experiment (electrons are indistinguishable); each step of a path is independent of
  the earlier ones (their correlation over one τ changes a variance by a relative τ/Δt < 2.4·10⁻⁸ here);
* the current's noise is the Johnson–Nyquist noise of the whole wire, not a count of electrons crossing a plane;
* the Hall bench: PHYWE's measured coefficient at room temperature, the same at every current and field; the bench's
  parasitic voltages (contact offset, thermal and induced voltages, which PHYWE's procedure compensates), the
  amplifier's noise and gain error and the foil's heating are not modelled (no source read gives them); the output read
  by a Fluke 87V (PHYWE's multimeter's specification was not read); the teslameter's accuracy not read (half its
  division); the free-electron coefficient is a model of copper, flagged as modified physics.

## Sources

* NBS Handbook 100, Copper Wire Tables (1966): «Volume resistivity of annealed copper at 20 °C=100/58=1.7241
  microhm-cm», «Density of copper at 20 °C=8.89 g/cm3», the temperature coefficient «0.00393 at 20 °C»; CIAAW: A_r(Cu) =
  63.546(3) (`core.data.COPPER_IACS`).
* PHYWE, «Hall effect in metals», Laboratory Experiments Physics, LEP 5.3.03 (the copy at nikhef.nl): the copper foil
  «d = 18 · 10-6 m», «RH = – (0.554 ± 0.004) · 10-10 m3/As» from U_H against I at B = 0.25 T (its slope 0.770·10⁻⁶ V/A
  reproduces it). The same text's «RH = –(0.576 ± 0.006) · 10-10 m3/As» from U_H against B is not used: its printed
  slope «b = -0.0384 · 10-6m2/s» gives b·d/I = 6.9·10⁻¹⁴ m³/C. No other open measurement of copper's Hall coefficient
  could be read (the step's search: a teaching laboratory's PDF, a journal page and a university repository refused
  automated access, an archived table was offline).
* King Saud University, Physics, lecture notes «Chapter 6: The Free Electron Model», lecture 3, eqs. (11)–(13): the
  drift −eτE/m, J = −neδv, σ = ne²τ_F/m (the task sheet's basis).
* Fluke 83V and 87V Detailed Specifications (`instruments_electric`).
* Courses: Ashcroft & Mermin, Solid State Physics, ch. 1–2; Purcell & Morin, Electricity and Magnetism, ch. 4.

## Tests

`tests/test_u46_screens.py`: every point of both atlases builds with its checks and a frame at every position, every
instrument reads at every frame; the engine's copper against CODATA by hand and the design's numbers; the bench's
computed values; PHYWE's coefficient from its own slope; the mean of 10¹⁰ composed of the kept electrons and the others
against its law over 400 seeds; a path's steps against the exact variance; the histogram and its law; every way above
on the atlas's points and on seeds 2–4; the story's captions against the recording. `tests/u46_screens.mjs`: the
screens in a browser (labels inside their canvas, at 390 px the view, the step's controls and «Measure» on screen, no
horizontal scroll). Open problems: `../../STATUS.md`.
