# s24 — Ohm's law and the resistance of a wire

**English** | [Русский](README.ru.md)

A school demonstration and laboratory work (grade 8: «Электрическая цепь. Сила тока. Электрическое напряжение.
Сопротивление проводника. Удельное сопротивление вещества. Закон Ома для участка цепи.», labs «Исследование
зависимости силы тока, идущего через резистор, от сопротивления резистора и напряжения на резисторе», «Опыты,
демонстрирующие зависимость электрического сопротивления проводника от его длины, площади поперечного сечения и
материала», «Измерение и регулирование силы тока»; grade 10: the demonstration «Зависимость сопротивления
цилиндрических проводников от длины, площади поперечного сечения и материала»; AQA 7408 3.5.1, required practical 5;
AP Physics 2 unit 11; IB B.5). A resistor's current against its voltage, the wires of a resistance apparatus — their
length, cross-section and material — and how a wire's warming bends Ohm's law, read with real meters placed right and
wrong, an ohmmeter, a micrometer and a slide rheostat. Everything shown is computed in the run by the engine:
Kirchhoff's laws for the bench's real parts, the wires heated by their current and cooled by the air, the resistors'
films at the temperature of their own power, the meters' own resistances, fuses and displays from their manuals.
There are no law parameters.

Design: `../../lfphys/sources/explore_EX4_2026-12-07_design.md` §1, §2.3–§2.5, §4.1, §5–§7, §9 (step W24).

## 1. The screens

### Watch (three recordings; their numbers are the runs', checked by `tests/test_s24_screens.py`)

* `ohm` (12 s, world 0–3 s four times at ×1): the 0.5 mm constantan wire, 1 m long, with an ammeter (A input) in series
  and a voltmeter across it, on 1, 2, 4 and 6 V: the ammeter reads 0.391, 0.781, 1.562 and 2.343 A — twice the
  voltage, twice the current; U/I stays 2.50 Ω (2.4936–2.4955 Ω from the readings).
* `warm` (20 s, world 0–30 s twice at ×3): the brass wire on 1 V reads 2.460 A after the first second; in 30 s it warms
  to 47.5 °C, its resistance grows by another 4.1 % and the current falls to 2.378 A. Then the 0.35 mm constantan wire
  on the supply's 15 V range, held at its 2 A limit: it reaches 250 °C in 30 s (its steady 249.7 °C), its resistance
  changes by −0.24 % from its 20 °C value.
* `pair` (9 s, three worlds at ×1): one 0.7 mm constantan wire, 1 m, on 1 V: U/I = 1.27 Ω; two in series (2 m):
  2.55 Ω; two side by side (twice the cross-section): 0.64 Ω.

### Explore «Current and voltage» (96 points: 8 elements × 12 voltages, 0–30 s after the switch)

The element (the resistors 10 and 47 Ω; constantan 0.35, 0.5 and 1.0 mm; brass 0.5 mm; the two 0.7 mm wires in series
or in parallel) on the supply at 0.5 … 6 V, an 87V on its A input in series, one across the element; played from the
switch at ×3. Readouts: the time, the voltmeter and the ammeter with the manual's accuracy, U/I of the element with its
20 °C value as the reference, the element's temperature (a wire's mean, a resistor's film hot spot), its power. The
plot beside the bench draws the supply's current, the ammeter's display and the temperature to the moment shown. At 6 V
the 10 Ω resistor would take 3.5 W: its film would pass the sheet's 250 °C, and the point is refused with the engine's
text. Where the wire takes more than the supply's 3 A (brass from 1.5 V, the 1.0 mm wire and the parallel pair from
2.5 V) the supply holds its limit: an event says so and the voltage across the wire is the wire's, not the setting.

### Lab work: a bench in three parts, nothing judged (the task sheet: FRP grade 8 labs, grade 10 demonstration)

**Part 1 «Current against voltage and resistance»** (576 points: the PR02 10, 20, 47 or 100 Ω × 0.5 … 6 V × the
ammeter in series or across, mA or A input × the voltmeter across the resistor, across the resistor and the ammeter,
or in series; read 0–2 s after the switch). Columns U, I, t, R = U/I, P = U·I; the plot U against I with a line through
the origin; «Computed for this bench» the slope R·R_V/(R + R_V) for each resistor (the voltmeter's 10 MΩ).

**Part 2 «The resistance of a wire»** (112 points: 7 wires × 0.5, 1, 2, 3 V × the voltmeter across the wire or across the
wire and the ammeter × the ammeter's A or mA input; 0–31 s). Each point starts with the ohmmeter (the 87V's 600 Ω range,
1 mA) on the cold wire through two copper leads for 1 s; its reading is held when it is lifted off and the switch
closes. The micrometer reads the wire's diameter (±7 µm); the conductor's length and the number of wires side by side
are the apparatus's. Columns: U, I, t, R ohmmeter, d, l, wires, R = U/I, A = n·π·d²/4, l/A, ρ = R·A/l and R·n·π·d²/l
(the diameter taken for the radius). The plot R against l/A, a line through the origin; «Computed for this bench»
ISOTAN's 0.49 Ω·mm²/m.

**Part 3 «Regulating the current»** (66 points: the slider at 0, 0.1 … 1 of the winding × the connection (end A and the
slider; the two fixed ends; three terminals, a divider) × the load 10 or 47 Ω; 0–2 s): a PHYWE slide rheostat 100 Ω on
the supply at 4 V, an 87V (mA input) in series with the load, one across it.

**The ways** (each computed in the atlases and asserted by `tests/test_s24_screens.py`):

| # | what the student does | what follows (the run's numbers) |
|---|---|---|
| 1 | the voltmeter across the wire and the ammeter | U/I high by the ammeter's burden, read 30 s after the switch: the 1.0 mm wire +4.8 % (A input), +289 % (mA input); brass +8.4 %, +529 % (warm; at 1 s +8.7 %, +530 %); the mA input's 1.8 Ω also lowers the current (0.407 A instead of 1.451 A) |
| 2 | the voltmeter across the wire alone | U/I equals the wire's resistance within the readings' own errors (the voltmeter's 10 MΩ adds 6·10⁻⁸) |
| 3 | the ohmmeter on the 1.0 mm wire | 0.7 ± 0.2 Ω, while U/I gives 0.624 Ω: the two leads (2 × 0.0172 Ω) move the display a digit, inside the range's accuracy; brass 0.4 Ω, the 0.35 mm wire 5.1 Ω |
| 4 | the diameter taken for the radius | ρ four times too large (1.96 instead of 0.49 Ω·mm²/m) |
| 5 | brass on the supply's 3 A limit (2 or 3 V), R read late | U/I at 30 s is 6.4 % above U/I at 1 s and 7.2 % above the 20 °C value (62.5 °C; steady 63.6 °C, +7.4 %, thermal time 7.9 s): not «constant physical conditions»; constantan's changes by less than 0.02 % |
| 6 | the thin constantan wire at 2 A (Watch `warm`) | 250 °C — a hot wire — with R −0.24 %; ISOTAN's temperature-coefficient band is stated only to 105 °C, its curve to 300 °C |
| 7 | the rheostat by its two fixed ends | the slider changes nothing (0.0358 A with 10 Ω at every position); by end A and the slider 0.338 … 0.0358 A; the divider brings the load from 3.37 V to 0 |
| 8 | the ammeter across the resistor | A input: it shorts the resistor, the supply holds its 3 A limit, the ammeter reads 2.996 A; mA input: 0.27 A at 0.5 V, 0.54 A at 1 V, OL at 2 V (the sheet gives no clearing time below 1.235 A, where its curve ends at 293 s; the curve being monotone, the fuse cannot clear within the 2 s of part 1 or the 31 s of part 2 — [error in earlier] this read «its fuse does not clear below 1.235 A», the model's assumption stated as the fuse's behaviour), at 3 V the fuse clears at 0.45 s, at 6 V in 6–7 ms (then the resistor takes the supply; 10 Ω on 6 V is refused) |
| 9 | the resistor taken at its mark | computed at the marked value; the drawer shows what a real PR02 may be at the run's power (10 Ω on 4 V through the mA input: 1.14 W, the film at 106 °C, 9.30–10.72 Ω) |
| 10 | a 2 W resistor above its rating | 10 Ω on 5 V: above its rated power and its voltage limit √(2 W·10 Ω) = 4.47 V (events), the film at 205 °C; on 5.5 V above the hot-spot limit 220 °C (244 °C); on 6 V refused (the film would pass 250 °C) |
| 11 | the mA input on large currents | the 1.0 mm wire on 2 V (0.81 A), brass on 2 V (0.92 A): OL — a reading without a number, refused by «Measure» with the computed reason (the 0.44 A fuse's curve gives no clearing time below 1.235 A) |
| 12 | brass from 1.5 V | the supply reaches its 3 A limit and holds the current: the voltage across the wire is set by the wire (1.03–1.09 V), not by the setting |
| 13 | the voltmeter in series | it reads the supply's voltage, the ammeter nothing (0.6 µA) |

## 2. The model and what the run computes

* **The circuit** (`engine/bench.py`, solved by `lfphys.theories.approx.circuits`: modified nodal analysis, TR-BDF2 with
  error control): the supply E3610A (an EMF behind its output resistance, bounded by its load regulation, with the
  current limit of its range as a constant-current crossover), the switch as one element with the first lead (0.5 m of
  0.5 mm² copper, 0.0172 Ω), the meters where the slots put them, the element, the return lead. The run starts 1 ms
  before the switch from its operating point with the switch open and is reported every 0.1 s (and at 1 µs, every
  2 ms to 0.1 s and every 10 ms to 1 s after the switch).
* **The wires** (`lfphys.theories.models.resistance_wire`): each wire's mean temperature is a state of the circuit:
  d/dt H(T) = v·i − P_conv − P_rad − P_end, R(T) from the alloy's sheet (ISOTAN's curve, CuZn37's coefficient 0.0017 K⁻¹
  to 100 °C), natural convection by Churchill and Chu's correlation for a horizontal cylinder with the air's properties
  at the film temperature, grey radiation (ε 0.56, the band's high end), conduction to the sockets by the fin solution.
* **The resistors** (`lfphys.theories.models.circuit_parts.SelfHeatedResistor`): Vishay PR02 at its marked value, the
  film at the steady temperature of its power (75 K/W), the sheet's derating, voltage limit and hot-spot limit as
  events; at the film's 250 °C the sheet ends and the set-up is refused.
* **The rheostat** (`circuit_parts.Rheostat`): PHYWE 06114-03, 100 Ω, its two sections x·R and (1 − x)·R.
* **The meters** (`lfphys.theories.models.instruments_electric`): the Fluke 87V's voltage input (10 MΩ), current
  inputs (burdens 1.8 Ω and 0.03 Ω behind their fuses, the fuses' time–current curves), its display (one pole, 80 % in
  100 ms; the range, 6000 counts, «OL»), its accuracy per reading; the ohms function (1 mA, 7.3 V compliance); the
  micrometer Mitutoyo 103-137 (0.01 mm, ±7 µm).

## 3. How we know this is right («How we know this is right»)

Every point carries: Tellegen's sum and the energy quadrature of the solver (the wire's ledger row balances by
construction — its thermal balance is tested against an independent integration and a steady energy balance in
`lfphys/tests/test_resistance_wire.py`); the supply's current 1 µs after the switch and at 1 s and at the end against
the bench solved as resistors by a nodal solve written beside the engine (`bench.resistive_solve`, 10⁻⁵); each wire's
temperature against its steady state at its own voltage (a check once ten thermal times have passed, a value before);
a resistor's current against Ohm's law at its own resistance; the ohmmeter's value against the network it sees
(`bench.resistance_seen`, 10⁻⁶); values, not checks: the wire's 20 °C resistance with the wire table's limits, its steady
temperature with the emittance's low end and with Kuehn and Goldstein's correlation, a resistor's possible resistance
at the run's power (±5 %, ±250 ppm/K), the rheostat's section current against its rating.

## 4. What stays an idealisation (stated in the drawer)

Lumped elements; ideal contacts of the switch, the sockets and the plugs; the leads at 20 °C (their warming would change
the brass circuit's current by less than 0.4 %); the voltmeter's input capacitance left out; the display's four updates
a second; the supply's 50 µs recovery; the wire: one temperature, still unbounded air, the correlation's spread (about
−20 … +15 % in the rise), the emittance a band, its nominal diameter and resistivity (ISOTAN and CuZn37 assumed); the
pair's jumpers ideal; the PR02 at its mark (±5 %, the school kit's one tolerance with s25 and s27), its TCR at the band's middle, its film at once at the steady temperature;
the rheostat uniform with a continuous slider, no contact resistance, no self-heating; the ohmmeter's test leads taken
as the bench's copper leads, its REL mode not modelled; the micrometer: the wire's flattening not modelled.

## 5. Sizes and cost

Measured on the build of 2026-12-10 (`site/record.py --world s24_ohms_law --jobs 4`, Docker 12 GB, 4 CPUs): the whole
world in 92 s, CPU 281 s; 4.51 MB (target 12 MB): Explore 2.06 MB (95 points and 1 refused, 83 s CPU, the largest
point 37.6 kB), part 1 1.32 MB (572 + 4 refused, 55 s), part 2 0.80 MB (112, 132 s), part 3 0.17 MB (66, 7 s), the
three recordings 0.16 MB.

## 6. Tests

`tests/test_s24_bench.py` (the bench against second methods and closed forms), `tests/test_s24_screens.py` (the
bench and its task sheet, every way, the Watch's numbers; the every-point test with the built atlas or
`LFVIZ_S24_SLOW=1`). In Docker: `python3 -m pytest s24_ohms_law/tests` from `visualizations/`.

## 7. Sources

The parts' and the meters' sources are quoted in the engine's modules: `lfphys.core.data_alloys` (ISOTAN, CuZn37, air),
`lfphys.theories.models.resistance_wire` (3B Scientific 1009949; Churchill and Chu), `circuit_parts` (Vishay PR02;
PHYWE slide resistors), `instruments_electric` (Fluke 87V, Bussmann DMM-B, Agilent E3610A, Mitutoyo 103-137). The
curriculum: the Russian federal programmes of 2025 (grades 7–9 and 10–11), AQA 7408 v1.3, AP Physics 2 CED.
