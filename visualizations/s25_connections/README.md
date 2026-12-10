# s25 — Series, parallel and mixed connections

**English** | [Русский](README.ru.md)

A school demonstration and laboratory work (grade 8: labs «Проверка правила сложения напряжений при последовательном
соединении двух резисторов» and «Проверка правила для силы тока при параллельном соединении резисторов»; grade 10:
«Последовательное, параллельное, смешанное соединение проводников», lab «Изучение смешанного соединения резисторов»;
AP Physics 2 unit 11). Two or three resistors on a laboratory supply, connected in series, in parallel or mixed: the
voltages add, the current divides — and two real multimeters, put in the circuit to measure them, change what they
measure. Everything shown is computed in the run by the engine: Kirchhoff's laws for the bench's real parts, the
resistors' data sheet, the meters' own resistances, fuses and displays from their manuals. There are no law parameters.

## 1. The screens

### Watch «Series, then parallel: the meters moved» (recording `story`, 27 s, 10 fps, each world 1.5 s of the bench)

Nine short worlds, each from the moment the switch closes, as a teacher would move the meters: 10 Ω and 20 Ω in series
on 6 V, the voltmeter across R1 (1.885 V), across R2 (3.769 V) and across both (5.654 V = 1.885 + 3.769 V), the ammeter's
mA input in the main line (188.5 mA); the same with two 1 MΩ (2.857 V across each, 6.000 V across both: the sum 4.8 %
less); 10 Ω ∥ 20 Ω on 3 V with the ammeter in the main line (352.9 mA) and in each branch (253.0 + 136.9 = 389.9 mA,
10.5 % more). The captions carry the recording's own numbers (`tests/test_s25_screens.py` reads them back).

### Explore «Connections» (675 points, 396 built, 279 refused)

The settled bench (1 s after the switch closes) at 3 V on the supply. Five controls: the connection (R1 and R2 in
series; in parallel; R1 in series with R2 ∥ R3), the resistors (10, 20 and 47 Ω; 100, 200 and 470 kΩ; three of 1 MΩ),
the voltmeter's place (across R1, R2, R3, the whole connection, not connected), the ammeter's place (the main line, the
branch of R1, R2 or R3, not connected) and its input (mA, A, µA). A place a connection has not is refused with the
reason («a series connection has no branches…»; «in this connection R1 lies in the main line…»). The schematic shows
every part's current with its direction, the meters where they are put and what their displays read; the readouts give
each reading with the manual's accuracy and, as its reference, the value at the same place without the meters.

### Lab work (three parts; nothing judged; the task sheet with grade-8 and grade-10 variants)

The switch closes at t = 0; the meters' displays settle in a few tenths of a second (80 % of a step in 100 ms); the
clock is a column of the table, so a reading taken too early is recorded as such.

| part | set-ups | instruments |
|---|---|---|
| 1 «The voltages in series» | supply 1.5–9 V (6) × voltmeter across R1, R2, both × resistors (3) = 54 | supply's setting, voltmeter, clock |
| 2 «The currents in parallel» | supply 0.5–3 V (6) × ammeter in the main line, R1's, R2's branch × input mA, A, µA × resistors = 162 | voltmeter across the pair, ammeter, clock |
| 3 «A mixed connection» | supply 3–9 V (5) × voltmeter across the whole, R1, R2, R3 × ammeter in the main line, R2's, R3's branch × input × resistors = 540 | voltmeter, ammeter, clock |

**The ways** (each computed and asserted on the built atlas by `tests/test_s25_screens.py`):

| # | what the student does | what the bench gives |
|---|---|---|
| 1 | 10 Ω + 20 Ω on 6 V, the voltmeter across R1, R2, both | 1.998 + 3.995 = 5.993 V against 5.993 V: the voltages add (at 3 and 9 V within 1–2 mV, inside the errors) |
| 2 | the same with 1 MΩ + 1 MΩ | 2.857 + 2.857 = 5.714 V against 6.000 V (−4.77 % at every voltage): the voltmeter's own 10 MΩ across 1 MΩ; with 100 and 200 kΩ −0.65 … −0.67 % |
| 3 | 10 Ω ∥ 20 Ω on 3 V, one ammeter (mA input) moved | main line 0.3529 A, branches 0.2530 + 0.1369 = 0.3899 A (+10.5 %); the voltmeter across the pair 2.352 V with the ammeter in the main line, 2.986 V with it in a branch: its 1.8 Ω is a part of the circuit |
| 4 | the same with the A input (0.03 Ω) | 0.446 A against 0.298 + 0.149 = 0.447 A: the rule holds within the readings' accuracy |
| 5 | the µA input (100 Ω) on the 10 Ω pair | from 1 V its display reads OL (28 mA through it; the 0.44 A fuse holds): «Measure» says why and records nothing; at 0.5 V 4.686 mA against 58.81 mA on the mA input |
| 6 | the mA or A input on 100 kΩ ∥ 200 kΩ | 0.05 / 0.03 / 0.01 mA (±0.04 mA), 0.000 A: the 45 µA lie below their resolution; the µA input reads 45.2, 30.0, 15.0 µA (±0.5 µA) |
| 7 | 1 MΩ ∥ 1 MΩ, the µA input in the main line | 6.3 µA against 3.0 + 3.0 µA: the main line also carries the voltmeter's 0.3 µA |
| 8 | read 0.1 s after the switch closes | 80 % of the settled reading (1.882 V of 2.352 V); at 0.05 s 55 % |
| 9 | the mixed connection 10 Ω + 20 Ω ∥ 47 Ω on 6 V | U / I = 5.574 V / 0.2320 A = 24.03 Ω = R1 + R2·R3 / (R2 + R3); U₁ + U₂₃ = 2.320 + 3.255 V; the branches 0.1644 + 0.0720 A, 1.9 % above the main line (the mA input's burden) |
| 10 | the mixed connection of three 1 MΩ | U₁ + U₂₃ = 3.871 + 1.935 = 5.806 V against 6.000 V (−3.2 %) |

## 2. The model and what the run computes

- **The bench** (`engine/bench.py`): the supply Agilent E3610A (its 8 V/3 A range to 8 V, 15 V/2 A above; the current
  limit at the range's full current; its output resistance (10⁻⁴ U + 2 mV)/I_max from its load regulation), the switch
  with an ideal contact on the first copper lead, the main line's ammeter, the connection between its ends a and b, the
  voltmeter across its place, the second lead back to the supply. Each lead is 0.5 m of 0.5 mm² annealed copper:
  0.01724 Ω (`lfphys.core.data`). The meters are Fluke 87V (`lfphys.theories.models.instruments_electric`, the meters
  as parts `MeterPart`): voltage input 10 MΩ in parallel with its < 100 pF (taken at 100 pF); µA input 100 Ω and mA
  input 1.8 Ω behind the 0.44 A fuse, A input 0.03 Ω behind the 11 A fuse, each fuse by its clearing curve.
- **The resistors** (`lfphys.theories.models.circuit_parts`): Vishay PR02, 2 W, ±5 %, at their marked values (a real
  one lies within ±5 % and its resistance moves with its film's temperature by up to ±250 ppm/K of either sign: a band,
  not a value; the drawer gives each resistor's band at its power). At the settled operating point the sheet's steady
  film temperature T_a + 75 K/W · P, its derated power and voltage limit; a set-up whose film would pass 250 °C, where the
  sheet ends, is refused before it is computed (10 Ω ∥ 20 Ω on 6 V: 3.53 W, 285 °C). [neutral] (review R-S4a X1) The tolerance is ±5 %, as in
  s24 and s27 (±1 % before): the sheet offers «± 1 %; ± 5 %» and puts ±5 % on the E24 values, which all of the sets' are;
  only the band in the drawer changes (10 Ω at 0.88 W: −6.6 … +6.7 % instead of ±2.7 %). In the transient each resistor
  is its marked value: the sheet's quasi-static element would «heat» a film past 250 °C in the nanosecond the
  voltmeter's 100 pF takes its charge.
- **The solver** (`lfphys.theories.approx.circuits`): modified nodal analysis, TR-BDF2 with error control (reltol 10⁻⁶),
  from the operating point 1 ms before the switch closes, every sample landed on exactly: 1 µs and every 20 µs for 2 ms
  after the closing, every 0.1 ms to 20 ms, every 1 ms to 0.25 s, every 10 ms to 1 s, every 50 ms after. A frame shows
  the last sample at or before its time.
- **The displays**: a meter's display follows its input with one pole reaching 80 % of a step in 100 ms (the manual's
  response), on the smallest range that holds it in 6000 counts, rounded to the range's resolution, «OL» beyond (a
  null with its reason: «Measure» says why); its error is the manual's accuracy ±(% of reading + counts).

## 3. Checks («How we know this is right»)

Once the displays have settled (0.5 s after the closing): the supply's current, every resistor's current, the
voltmeter's voltage and the ammeter's current against the same bench solved by the rules of series and parallel
connection — every resistance of the bench, the meters' and the leads' included, reduced to the supply's load, the
current divided among the branches and the voltage among the parts in series (`closed_form`; tolerance 10⁻⁷, the
solver's error control); the change the meters make at their places (for information: the same rules without the
meters); each resistor's power, film temperature and band (a value, not a check); each display's difference from its
input (a value). The solver's consistency (it holds for any law of the parts): Kirchhoff's laws by Tellegen's theorem
and the energy quadrature.

The tests (`tests/test_s25_bench.py`) solve the same bench a third way — nodal analysis of its resistances by
numpy.linalg.solve — and agree with the rules of connection to 10⁻¹⁰ (the voltmeter's voltage to 10⁻⁸: the matrix
joins milliohms to megohms); the engine's transient settles on them within 10⁻⁷; the displays follow 1 − exp(−t/τ),
τ = 0.1 s / ln 5 (80.0 % at 0.1 s, 96.0 % at 0.2 s).

## 4. Approximations and limits

Lumped elements (the bench is about 1 m across: the field crosses it in nanoseconds); the voltmeter's input capacitance kept at its
 bound, 100 pF (it charges within 50 µs even through 0.5 MΩ, so it changes no settled reading; s24 and s27 leave it out); the resistors at their marked
values (tolerance and temperature coefficient a band); the film at its steady temperature for its power (no thermal
time constant printed), the room at 20 °C; ideal switch contacts without bounce; the meters' own leads and the
connections between the resistors without resistance (no data); a display's four updates a second not modelled; the
supply's crossover to constant current instantaneous.

On a phone (a view narrower than 640 px) the schematic writes the resistors by their designators alone and leaves out
the voltmeter's own current, and the voltmeter across a whole parallel group writes its reading on the group's side:
[error in earlier] (review R-S4a V2) at 390 px «R2 20 Ω» and «R3 47 Ω» printed over each other between the mixed bench's
branches and the voltmeter's reading sat on the supply's current.

## 5. Sizes and cost

Measured on the private build (Docker, CPU): `story` 0.07 MB (270 frames); Explore 0.92 MB (396 points, largest 2.7 kB,
about 0.5 s of CPU a point); with the ammeter not connected its input does not matter, so 117 of the 396 points are
 three copies of 39 set-ups, 78 of them copies (0.17 MB, about 40 s of CPU; review R-S4a R4): kept, since removing them would need either a
 thirteen-button control of place and input together or a refusal of a harmless choice; part 1 0.14 MB, part 2 0.45 MB, part 3 1.60 MB (largest 3.3 kB); the world about 3.2 MB,
about 0.2 h of CPU.

## 6. Curriculum

FRP basic, grade 8 (`FRP-OOO-2025-base`), and grade 10 (`FRP-SOO-2025-base`); AP Physics 2 unit 11. Related:
`s24_ohms_law`, `s27_emf_internal_resistance`, `s26_lamp_circuit`, `u46_electrons_in_wire`, `r14_long_circuit`.

## 7. Files

`viz.py` (the world, its screens, the task sheet), `engine/bench.py` (the bench: the circuit of a set-up, its run,
what the meters show; the rules of connection as the second method), `web/view.js` (the schematic of
`player/js/schematic.js` with the bench's layout and slots), `locales/ru.json`, `tests/test_s25_bench.py`,
`tests/test_s25_screens.py`.

## 8. Sources

Through the engine's modules: Vishay PR01/PR02/PR03 data sheet (Document Number 28729) and Vishay Dale's decade value
tables; Fluke 80 Series V Users Manual and Detailed Specifications; Bussmann DMM-B data sheet; Agilent E3610A Operating
and Service Manual; NBS Handbook 100 (copper). The EX4 design's Appendix B lists them with their sha256.
