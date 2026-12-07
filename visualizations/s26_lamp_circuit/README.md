# s26 — A lamp in a circuit

**English** | [Русский](README.ru.md)

A school demonstration and laboratory work (grade 8: «Работа и мощность электрического тока. Закон Джоуля–Ленца…», lab
«Исследование зависимости силы тока, идущего через лампочку, от напряжения на ней»; grade 10: «Закон Джоуля–Ленца.
Мощность электрического тока»; AP Physics 2 unit 11; IB B.5). A lamp is switched on: how the current flows — its value
and direction on every branch, the cold filament's inrush and its warm-up, the electrons' slow drift in the lead — and
the lamp's current against its voltage read with real meters, placed right and wrong. Everything shown is computed in
the run by the engine: Kirchhoff's laws for the bench's real parts, the tungsten filament heating by its measured data,
the meters' own resistances, fuses and displays from their manuals. There are no law parameters.

Design: `../../lfphys/sources/explore_EX3_electricity_2026-11-29_design.md` §3.1, §3.2, §6, §7, §9 (step W26).

## 1. The screens

### Watch «The lamp switched on» (recording `warmup`, 8 s, 30 fps, world 0–0.2 s at slow motion ×1/40)

The switch closes on 3.5 V with an ammeter (A input) in series and a voltmeter across the lamp. The captions (their
numbers are the recording's, checked by `tests/test_s26_screens.py`): the cold filament is 0.96 Ω, 1/14 of its
resistance when lit; the current jumps to 3.00 A, the supply's current limit (3.4 A would flow without it, 13.1 times
the rated 0.26 A); the filament heats in milliseconds, the current falls, and the ammeter's display follows only in
about 0.1 s — at 10 ms it shows 0.129 A while 0.50 A flows; from 42 ms the current is within 10 % of its steady
0.259 A, and the filament glows at 2496 K.

«More recordings»: `drift` (6 s, 10 fps, world 0–60 s at ×10): one minute with the lamp lit; the window into the first
lead (0.5 mm² of copper, 3 mm of it) shows its free electrons drifting at 38.4 µm/s against the current, 2.3 mm in the
minute, while each of them runs at 1570 km/s in random directions.

### Explore «The circuit» (40 points)

Supply voltage {0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 6} V × element {the lamp; a 15 Ω resistor; two lamps in series;
two lamps in parallel}, without meters. ▶ Launch closes the switch; the run is shown from t = 0 to 0.25 s at slow
motion ×1/10 (60 frames a second). The view: the schematic (every branch's current as an arrow and a value, every wire
as wide as its current on one fixed scale, 3 A at the full width; the lamp's glass in the colour of a black body at the
filament's temperature and in its brightness, the visible light over that at the rating), the plot of the supply's
current, the ammeter's display (where there is an ammeter) and the filament's temperature against time on fixed axes,
and «inside the wire»: a magnified piece of the first lead with its electrons at their mean displacement (the charge
that has passed over n e A; each electron's own motion is not drawn). Overlays: the nodes' voltages, the window, the
plot. Readouts: the time since the switch closed, the supply's current, the element's voltage and power, the filament's
temperature and light (× the rated), the largest current and its moment.

### Lab work «A lamp's current against its voltage» (three parts)

Nothing is hidden and nothing judged: the drawer «How we know this is right» shows every check, the events with their
times, the bench's computed values and the approximations. The task sheet (`/worksheet?demo=s26_lamp_circuit`) has the
grade-8 and grade-10 variants.

| part | grid | stop | instruments | columns |
|---|---|---|---|---|
| 1 «Current against voltage» | U 0.25…6 V by 0.25 (24) × element {lamp, resistor} × ammeter {in series, across} × {mA, A input} × voltmeter {across the element, across the element and the ammeter, in series}: 576 points, 24 refused | 6 s, frames every 0.2 s | voltmeter, ammeter (the manual's accuracy as the error), clock | U, I, t, R = U/I, P = U·I |
| 2 «Cold and hot» | element {lamp, resistor} × U {1, 2, 3.5} V: 6 points; the ohmmeter on the cold element for 0.1 s, then the switch | 6.1 s, every 0.1 s | ohmmeter (its reading held), voltmeter, ammeter, clock | R_ohmmeter, U, I, t, R = U/I, I = U/R_ohmmeter |
| 3 «Above the rating» | U {3.5, 4.5, 6, 9, 12} V, the ammeter's A input in series: 5 points | 0.2 s, every 1 ms | voltmeter, ammeter, its Peak MIN MAX, clock | U, I, I Peak MAX, t, P = U·I |

The 24 refused set-ups of part 1 are the ammeter's mA input across the element at 1.25–2.5 V with the voltmeter not in
series: its display reads OL from the start to the end (0.8–1.2 A through it, beyond the 600.0 mA its display holds,
too little for its 0.44 A fuse to clear within 6 s), so there is nothing to read; the refusal says so with the
computed current and the fuse's clearing time.

**The ways and their computed outcomes** (on the built atlas, `tests/test_s26_screens.py`; the bench has no random
draw, so seeds 2–4 give the same):

| # | what the student does | what follows (computed) |
|---|---|---|
| 1 | voltmeter across the lamp, ammeter's mA input in series, read at 6 s, U 0.25…6 V | R = U/I rises from 3.33 Ω through 6.89 Ω (1 V) and 12.67 Ω (3.5 V) to 16.3 Ω (6 V); a line through the origin misses by far (χ²/ν ≈ 8600 with the manual's accuracies), a parabola less (χ²/ν ≈ 170); the filament from 794 K to 2932 K |
| 2 | the same with the 15 Ω resistor | a line through the origin, slope 0.066663 ± 0.000043 A/V against 1/15 Ω + 1/10 MΩ = 0.0666668 A/V; χ²/ν 0.005 (the accuracies are bounds) |
| 3 | reads the ammeter 10 ms after closing (part 3, 3.5 V) | it shows 0.129 A while 0.501 A flows (the voltmeter 0.512 V while the lamp has 3.47 V): the displays need about 0.1 s; Peak MIN MAX holds 2.79 ± 0.10 A (the first 3.00 A, the supply's limit, lasts less than its 250 µs) |
| 4 | the ammeter across the lamp | A input: 2.965 A of the supply's 3 A limit, the lamp 0.089 V, 637 K, dark. mA input: OL, its fuse clears at 77 ms (3.5 V), 0.46 s (3 V), 1.88 s (2.75 V), then it reads 0 and the lamp lights; 1.25–2.5 V refused (OL to the end); 1 V: 0.5424 A, above the 400 mA range |
| 5 | the voltmeter across the lamp and the ammeter (mA input) | 3.491 V against the lamp's 3.057 V (the burden 0.434 V, 12.4 %); R = U/I 14.47 Ω against 12.67 Ω. With the A input in series the lamp gets 3.483 V, 0.2590 A, 2496 K instead of 3.057 V, 0.2412 A, 2378 K |
| 6 | the voltmeter in series | it reads 3.500 V, the ammeter 0.00000 A (0.35 µA), the lamp stays at 293.15 K |
| 7 | predicts the hot current from the ohmmeter's cold resistance (part 2) | 1.0 ± 0.2 Ω cold; at 3.5 V the lamp has 3.057 V and 0.2412 A (12.67 Ω): I = U/R_ohmmeter = 3.06 A, 12.7 times the current that flows; the resistor's two resistances agree (15.0 Ω) |
| 8 | P = U·I from part 1's table | 0.737 W at 3.5 V on the supply (3.057 V on the lamp); between the 3 V and 4 V settings P ∝ U^1.56 |
| 9 | 12 V on the 3.5 V lamp (part 3) | the filament reaches 3695 K and opens at 15.80 ms (13.85 ms on an ideal source: the supply's 2 A limit holds the inrush); 9 V it survives (3517 K) |
| 10 | at 0.25 V reads «when the display stops moving» | the filament's thermal time is 0.55 s at 794 K: 80.0 mA at 0.2 s, 60.8 mA at 1 s, 51.0 mA at 2 s, 48.4 mA at 6 s |

## 2. The model and what the run computes

- **The bench** (`engine/bench.py`): the supply Agilent E3610A (its 8 V/3 A range to 8 V, 15 V/2 A above; the current
  limit at the range's full current; its output resistance (10⁻⁴ U + 2 mV)/I_max from its load regulation), the switch
  with an ideal contact on the first lead, the meters a slot puts in series, the element, the second lead back to the
  supply, and the meters a slot puts across. Each lead is 0.5 m of 0.5 mm² annealed copper: 0.01724 Ω
  (`lfphys.core.data`). The meters are Fluke 87V (`lfphys.theories.models.instruments_electric`, from Fluke's
  specifications and manual): voltage input 10 MΩ; mA input 1.8 Ω behind the Bussmann DMM-B-44/100 fuse (0.44 A); A
  input 0.03 Ω behind the DMM-B-11A (11 A); the fuses clear by their digitised total-clearing curves (a damage
  integral ∫dt/t_c(|i|)); the ohmmeter on its 600 Ω range drives 1 mA with 7.3 V compliance.
- **The lamp** МН 3,5-0,26 (`lfphys.theories.models.circuit_devices`): a straight tungsten filament sized from the rating
  at an assumed operating temperature of 2500 K (no miniature lamp with published filament data was found): d =
  30.27 µm, l = 13.02 mm, 180 µg, R_cold = 0.9609 Ω, 14.01 times less than hot. Its temperature is a state of the
  circuit: m c_p(T) dT/dt = i² R(T) − ε_h(T) σ A (T⁴ − T_a⁴), with tungsten's measured resistivity, heat capacity and
  emittance; it burns out (opens) at the melting point, 3695 K.
- **The solver** (`lfphys.theories.approx.circuits`): modified nodal analysis, TR-BDF2 with error control (reltol
  10⁻⁶), from the operating point 1 ms before the switch closes (the filament cold, or warmed by the ohmmeter's 1 µW),
  every sample landed on exactly: 1 µs and every 20 µs for 2 ms after the closing, every 0.1 ms to 20 ms, every 1 ms to
  0.25 s, every 1/1200 s to 0.25 s, every 10 ms to 10 s, every 0.1 s after. A frame shows the last sample at or before
  its time (every frame of the screens falls on one).
- **The displays**: a meter's display follows its input with one pole reaching 80 % of a step in 100 ms (the manual's
  response), on the smallest range that holds it in 6000 counts, rounded to the range's resolution, «OL» beyond; its
  error is the manual's accuracy ±(% of reading + counts). Peak MIN MAX holds the largest 250 µs mean since the
  closing. The ohmmeter's reading is held (HOLD) when it is lifted off.
- **The electrons** (`lfphys.theories.models.free_electrons`): n = 8.425·10²⁸ m⁻³ (one per copper atom); the mean
  displacement in the first lead is −Q/(n e A), Q the charge that has passed (the trapezoidal integral of the computed
  current); the drift velocity I/(n e A), 38.4 µm/s at 0.259 A. The window draws 40 tagged electrons at their seeded
  places shifted by that displacement (periodically within the window); each one's own motion (1570 km/s in random
  directions) is not drawn.

## 3. Checks («How we know this is right»)

At 0.2 s, 6 s and 60 s after the closing, the physics: the current 1 µs after the closing against the bench's
resistances solved on their own (numpy, each filament at its temperature then, the supply's limit applied; 10⁻⁵); each
lamp's temperature against its steady state at its voltage once the run has lasted ten of its thermal times, taken with
the resistance in series with the lamp (otherwise for information: still warming); the resistor's current against
U/15 Ω; the cold filament's resistance and its size (a value, not a check). The solver's consistency (it holds for any
law of the parts, so it does not test the physics): Kirchhoff's laws by Tellegen's theorem (≤ 10⁻⁹ or four times the
rounding of a node voltage when only a voltmeter's 0.35 µA flows) and the energy quadrature. [error in earlier] (review
EX3-circuits E2, S1, S6) the two consistency measures were shown as the power and energy balances of the physics; the
cold resistance was «checked» against itself (R_hot over the ratio R_hot/R_cold); the thermal time ignored the series
resistance (0.491 s instead of 0.586 s at 0.25 V through the mA input).

The tests (`tests/test_s26_bench.py`) integrate the same physics a second way — the circuit reduced by hand to its
resistances and the filament's heat equation (and a fuse's damage) by SciPy's Radau at rtol 10⁻¹⁰ — and agree within
2·10⁻⁵ in the filament's temperature over the warm-up, 5·10⁻⁵ in the burn-out time and 10⁻⁵ in the fuse's clearing
time; the displays by quadrature of the one-pole response; the electrons by their closed form; E-D's and E-M's numbers.

## 4. Approximations and limits

Lumped elements (the bench is about 1 m across: the field crosses it in nanoseconds; the design's FDTD recording `field`
of the first 30 ns is not built yet); the lamp's operating temperature assumed (2500 K; 2700 K changes the cold
resistance by 9 %), its filament straight, without heat to its leads, its emittance below 2300 K extrapolated,
burn-out at the melting point; below about 2 V the lamp's steady current depends on that extrapolation and on the
leads' heat left out (radiation is then the filament's only loss): the extrapolation is about three times
electropolished tungsten's measured emittance at 1000 K (0.290 against 0.0992, Verret and Ramanathan 1978), and with
the emittance halved or quartered below 2300 K, R = U/I at 0.25 V would read 4.77 or 5.59 Ω instead of 4.07 Ω, at
1 V 8.98 or 10.49 Ω instead of 7.67 Ω (`../../STATUS.md` V55 (u)) [error in earlier: the engine said the extrapolation
mattered only when the filament cools] (a real lamp fails sooner, at a hot spot); ideal contacts without bounce for the switch
and the ohmmeter's lead (no data for a school switch); the voltmeter's input capacitance (< 100 pF) left out; a
display's four updates a second not modelled; the supply's crossover to constant current instantaneous (its 50 µs
recovery not modelled); the 15 Ω resistor exact and independent of its temperature (no resistor data sheet read); the
leads at 20 °C.

## 5. Sizes and cost

Measured on the private build (Docker, CPU; see the step's report): Explore about 17 kB per point, part 1 about 3 kB per
point (2.4 s of CPU each), part 2 5 kB, part 3 22 kB; `warmup` 0.03 MB, `drift` 0.01 MB.

## 6. Curriculum

FRP basic, grade 8 (`FRP-OOO-2025-base`), and grade 10 (`FRP-SOO-2025-base`); AP Physics 2 unit 11; IB B.5. Related:
S24, S25, S27, S28 (planned), `s32_ac_filter` (S32's AC part), `u46_electrons_in_wire`, `r14_long_circuit`.

## 7. Files

`viz.py` (the world, its screens, the task sheet), `engine/bench.py` (the bench: the circuit of a set-up, its run,
what the meters show), `web/view.js` (the schematic of `player/js/schematic.js` with the bench's layout and slots, the
plot, the window into the lead), `locales/ru.json`, `tests/test_s26_bench.py`, `tests/test_s26_screens.py`,
`tests/s26_screens.mjs`.

## 8. Sources

Through the engine's modules: Fluke 83V/87V Detailed Specifications and 80 Series V Users Manual; Bussmann DMM-B data
sheet; Agilent E3610A Operating and Service Manual; tungsten's data (Cezairliyan and the sources of `core.data`); NBS
Handbook 100 (copper); CIAAW, CODATA 2022. The design's Appendix B lists them with their sha256.
