# s32 — Alternating current, a diode and a capacitor

**English** | [Русский](README.ru.md)

A school demonstration and laboratory work (grade 10: «Свойства p–n-перехода…», the demonstration «Односторонняя
проводимость диода»; grade 11: «Переменный ток…»; AQA 7408 3.7.5, AC, rms and peak). The school's AC supply drives a
lamp, a diode, a bridge and a smoothing capacitor, all on an oscilloscope and real multimeters; and a function
generator's square wave charges a capacitor through a resistor. Everything shown is computed in the run by the engine:
Kirchhoff's laws for the bench's real parts — the school's safety transformer from its data sheet, the 1N4007 from its
maker's SPICE model, the electrolytic and film capacitors from their sheets, a tungsten filament from measured data —
with the oscilloscope's probes and the multimeters' inputs in the circuit and their readings made as the instruments
make them. There are no law parameters.

Design: `../../lfphys/sources/explore_EX3_electricity_2026-11-29_design.md` §1.4, §3.3, §6, §7, §9 (step W32).

## 1. The screens

### Watch (three recordings, 5 s each, 30 fps, world 0–0.1 s at slow motion ×1/50)

`lamp_ac`: a 12 V 5 W lamp on the school's transformer. The captions (their numbers are the recording's, checked by
`tests/test_s32_screens.py`): 10.29 V rms across it (the nameplate's 9 V is for the full load of 1.11 A); the current
reverses a hundred times a second and each time it passes zero the filament cools a little, from 2586 K to 2515 K; so
the lamp flickers at 100 Hz, its light swinging by ±12 % about its mean, 62 % of its rated light.

«More recordings»: `half_wave` (the same lamp behind a diode: 4.21 V on average; the filament now cools for a whole
half period, 2254 K to 2099 K; 14 % of its rated light, flickering by ±34 % at 50 Hz) and `smoothed` (a bridge and a
1000 µF capacitor: the lamp gets 10.54 V, nearly steady; the capacitor recharges in pulses of up to 1.15 A through the diodes and between them feeds the lamp alone, a ripple of 2.01 V at 100 Hz; the filament stays between 2568 and 2581 K, 67 % of its rated light, flickering by ±2 %).

### Explore «Filter» (90 points)

Source {the school's AC supply; a laboratory supply at 9 V DC} × filter {none; a diode; a diode and a capacitor; a
bridge; a bridge and a capacitor} × capacitor {100, 470, 1000 µF} × load {1 kΩ; 100 Ω; a lamp 12 V 5 W}. A bench
without a capacitor ignores its value (the grid's duplicates are one computation). ▶ plays the oscilloscope's sweep:
the bench in its periodic steady state, five periods (0.1 s, 10 ms/div) at slow motion ×1/50, 25 frames a second.
The view: the schematic (every branch's current as an arrow and a value, every wire as wide as its current on one
fixed scale, 2 A at the full width; the transformer, each probe and each multimeter drawn as one part with its own
current, the instruments' microamperes not labelled — their wires are the thinnest; the multimeters' displays — multimeter 1 across the transformer on AC volts, or DC on the laboratory supply,
multimeter 2 across the output on DC volts; the lamp's glass in the colour of a black body at the filament's
temperature and in its brightness) and the oscilloscope (CH1 on the transformer's terminal a at 5 V/div, CH2 on the
output at 5 V/div, 10X probes, both against the output's −; the screen fills with the run; cursors A and B). Overlay:
the nodes' voltages. Readouts: the transformer's and the output's voltage at the moment, the output's mean, rms, peak
and ripple, diode D1's peak current and conduction angle, the filament's temperature and its mean light.

### Lab work: a bench in two parts, nothing judged

The task sheet (EN/RU, printable) names the FRP topics, the goal, the bench, a suggested procedure and what to record;
the teacher's variants (grade 11: peak and rms; grade 11: the time constant) fix the controls. Instruments (each
reading with its error, the manuals' figures):

| instrument | reads | division, error |
|---|---|---|
| multimeter 1, AC volts | the transformer's rms (87V: true rms; 83V: rectified mean × π/(2√2)) over a whole period | 0.001 V; the manual's accuracy (+ its addition for a non-sinusoidal waveform) |
| multimeter 2, DC volts | the output's mean over whole periods | 0.001 V; the manual's accuracy + a thousandth of the ripple's amplitude (its normal-mode rejection, > 60 dB at 50 Hz) |
| multimeter 2, AC volts | the output's ripple (ac-coupled) | 0.0001 V; the manual's accuracy |
| scope CH1, CH2 | the trace at the moment shown (the probe setting, the coupling, the bandwidth applied) | 0.001 V; ±(3 % + 0.1 div + 1 mV), the manual's DC measurement accuracy (averaging) |
| scope Pk-Pk of CH2 | the largest less the smallest point of the record (2500 points) | 0.001 V; ±(3 % + 0.05 div), the manual's delta-volts figure |
| the capacitor's marking | 47 … 2200 µF | ±20 %, the sheet's tolerance |
| clock | the time on the scope's screen (part 1), since the generator's rising edge (part 2) | part 1: 0.1 ms, exact (the world's clock); part 2: half the step between the moments shown (R·C/50) |
| the resistor's and the film capacitor's markings | R, C of part 2 | exact: the bench computes them at their marked values |

**Part 1 «Peak, rms and ripple»** (24 points: capacitor {47, 100, 220, 470, 1000, 2200 µF} × multimeters {87V, 83V} ×
CH2's coupling {DC, AC}; frames every 0.8 ms over 0.1 s): a half-wave rectifier on a 1 kΩ load. Columns: C, the
transformer's rms, CH1, the output's DC and AC readings, CH2, the ripple's Pk-Pk, t, and the formulas CH1/U, 1/C and
the closed form (CH1 − 0.7 V)/(R f C). Plot: the ripple against 1/C, a line through the origin.

**Part 2 «The time constant»** (72 points: R {10 kΩ, 100 kΩ, 1 MΩ} × C {0.1, 1 µF} × probes {10X; 1X; 10X with the
scope left at 1X} × the generator's load setting {High Z; 50 Ω} × the scope's coupling {DC; AC}): the generator's 0–5 V
square wave (its period ten times R·C) through R to a film capacitor; the screen is one period at τ per division; the
moments are the world's own (an axis: 25 per nominal R·C, 250 per point). Columns: t, CH2, CH1, R, C, R·C, t/(R·C).
Plot: the 63 % moment against R·C, a line through the origin.

**The ways and their outcomes on the built atlas** (`tests/test_s32_screens.py` asserts each):

| # | what the student does | what follows | why |
|---|---|---|---|
| 1 | reads the transformer on multimeter 1 and its crest on CH1 (470 µF) | 10.87 V rms; the positive crest 14.95 V is 1.375 × rms; the lowest frame −15.39 V is 1.416 × rms (the crest −15.42 V, 1.418 × rms, falls between frames) | from 220 µF up the capacitor's charging pulses flatten the positive crest through the winding's impedance; the other half is a sine's. At 47 and 100 µF the crest rises instead, to 16.40 and 15.97 V, above the no-load 15.42 V: the leakage inductance's L·di/dt as each pulse ends [error in earlier: the text named only the flattening; review EX3-circuits S5] |
| 2 | expects the nameplate's 9 V at the output | 13.94 V DC at 470 µF, 55 % more | the output follows the crest less the diode's drop and half the ripple, not the rms |
| 3 | predicts the ripple by (V_peak − 0.7 V)/(R f C) | 3.03 V against the scope's 2.47 V at 100 µF (23 % high) | two causes: the formula discharges the capacitor for the whole period, while it discharges only between the charging pulses, and at the crest's current, while its current falls with its voltage (about 14 % and 10 %) [error in earlier: one cause was named; review S5] |
| 4 | reads the ripple on the DC range | the mean only: 13.10 V at 47 µF (ripple 4.90 V), 14.01 V at 220 µF (1.12 V) | the DC function averages (and rejects 50 Hz by > 60 dB) |
| 5 | reads the ripple with the 83V | 0.1507 V against the 87V's 0.1562 V at 470 µF (3.5 % low); on the transformer both agree | an average-responding meter is calibrated for a sine; the ripple is a sawtooth |
| 6 | plots the ripple against 1/C | a line through the origin within the scope's errors | the ripple is the charge the load takes in a period over C |
| 7 | switches CH2 to AC coupling | the ripple alone, centred on 0 V, its Pk-Pk the DC coupling's within 0.1 %; on DC at 5 V/div it is a tenth of a division | a 1 Hz high-pass leaves 50 Hz alone and removes the mean |
| 8 | τ from 63 % of the final value (10X, High Z, DC) | R·C to the frames' step at 10 kΩ and 100 kΩ; 0.92 R·C at 1 MΩ | the probe's 10 MΩ across C: τ = (R ∥ 10 MΩ)·C = 0.909 R·C |
| 9 | 63 % of the generator's 5 V instead of the final value | 1.08 R·C at 1 MΩ (final 4.53 V); 1.00 at 10 kΩ | the final value is not the setting |
| 10 | a 1X probe on 1 MΩ | final 2.50 V, the moment 0.52 R·C | Thevenin: 1 MΩ ∥ 1 MΩ, half the voltage and half τ |
| 11 | leaves the generator at «50 Ω» | final 9.92 V; 63 % of the shown 5 V at 0.40 R·C; τ unchanged | the generator doubles its EMF for a 50 Ω load it does not have |
| 12 | AC coupling on a slow square wave (1 MΩ, 0.1 µF: 1 Hz) | CH2 ends the rise at 0.41 V, the 63 % moment at 0.12 R·C; at 100 Hz nothing changes | the coupling's 1 Hz high-pass takes the flat tops away |
| 13 | 10X probes with the scope left at 1X | every voltage a tenth; the 63 % moment unchanged | a ratio does not see a scale |
| 14 | the generator's own 50 Ω | τ 0.42 % longer at 10 kΩ (closed form) | below the step between the frames (4 %) |

## 2. What is computed, and how

The bench (`engine/bench.py`):

- **The school's AC supply**: the safety transformer Block VC 10/1/9 (230 V to 9 V, 10 VA; its data sheet: no-load
  voltage about 1.25 × rated, no-load loss 1.60 W, efficiency 74 %, u_k 24 %) as a T-network referred to its secondary
  (`instruments_electric.school_ac_supply`): an EMF of 11.016 V rms behind R + jωL halves (0.774 Ω, 2.851 mH), the core
  loss as 74.3 Ω, and the winding capacitance 550 pF (a typical value of its class; none published for it). On 1 kΩ it
  gives 10.89 V rms; its Thevenin equivalent at 50 Hz is the data sheet's.
- **The laboratory supply**: an Agilent E3610A at 9 V on its 15 V range (output resistance bounded by its load
  regulation, current limit 2 A).
- **The diodes**: 1N4007 from Vishay's SPICE model (IS, N, RS, CJO, VJ, M, TT, BV), with their junction and diffusion
  charges (`circuit_devices.Diode`).
- **The capacitors**: Nichicon UPW electrolytics (47 to 2200 µF): C, the ESR from the sheet's tan δ at 120 Hz, the
  leakage as the sheet's maximum; WIMA MKS 2 film capacitors (0.1 and 1 µF): C and the insulation resistance.
- **The lamp**: a 12 V 5 W lamp, a tungsten filament sized from its rating at an assumed 2700 K, heating and radiating by
  its measured data (`circuit_devices.Filament`).
- **The instruments in the circuit**: two P2220 probes (10X: 10 MΩ ∥ 17 pF; 1X: 1 MΩ ∥ 110 pF), two multimeters (10 MΩ ∥
  100 pF), the AFG1022's 50 Ω output.
- **The network** by `theories.approx.circuits` (MNA in charge–flux form, TR-BDF2 with error control, reltol 10⁻⁶,
  absolute floors 1 µV and 1 µA, `error_norm="states"`, samples every 10 µs).
- **The periodic steady state**: periods from a guess, first at reltol 10⁻⁴ with Anderson's acceleration of the slow
  states (a capacitor's voltage, a filament's temperature), then at the solver's tolerance until a period changes each
  slow state by at most 10⁻⁷ of itself and every unknown by at most 10⁻⁶ of its range (the check «the period closes»).
  The run-in is not shown; the screen shows the steady period repeated.
- **The oscilloscope's trace** (`Oscilloscope.trace`): the bandwidth's pole, the AC coupling's high-pass (1 Hz with a
  10X probe, 10 Hz with a 1X), the probe setting, in their periodic steady state; 25 kS/s on the 10 ms/div screen
  (part 1, Explore), 2500 points a period in part 2.
- **The multimeters' readings** (`Multimeter.read_ac`, `read_dc`): over one whole period of the steady state.

The checks of every point (the drawer). The physics, by a second method on every set-up: the DC bench against its own
nodal equations (Newton with each diode's static law by Lambert's W), the AC bench without a filter on a resistor
against phasors, every other AC bench (the rectifiers, the lamp) against an independent Radau integration of its shown
period — the bench written as an ODE of its own states, its parts' values taken from their sources and markings, not
from the bench's circuit (`engine/bench.py` `radau_period`; within 2·10⁻⁵ of the output's peak) —, the RC bench
against its Thevenin closed form; the period closing on itself; the slow states steady. The solver's consistency (it
holds for any law of the parts): Kirchhoff's laws by Tellegen's theorem and the energy quadrature over the shown period
(the diodes' energy now in it). [error in earlier] (review EX3-circuits E2, S4) the AC rectifiers had only the two
consistency measures, shown as the power and energy balances: a capacitor built at half its value, the diode's IS ×100
or a 2 kΩ load labelled 1 kΩ kept every check green; the lamp's «energy over the period» was the same kind of balance.
Lab work part 2 showed the closed-form τ and final voltage among the bench's readouts [error in earlier] (review S3):
they are only the check's now.

## 3. What stays an idealisation (stated in the drawer)

Lumped elements (the bench is about 1 m: its field crosses it in nanoseconds); the transformer's winding capacitance a
typical value, its magnetising inductance left out, the mains an ideal sine; its leakage inductance (5.64 mH) the whole
series reactance of the sheet's u_k 24 % (no split printed): the output depends on it, 13.94 V at 470 µF against
14.13–14.17 V with a leakage of 0.13–1 mH (the review's computation, `../../reviews/archive/2026-12-06_internal_EX3-circuits/school/
s32_leakage_sensitivity.txt`) [stated after review EX3-circuits S5]; the resistors exact (no resistor data
sheet read); the lamp's operating temperature assumed (2700 K); the diode's SPICE model at 27 °C (its self-heating not
modelled); the film capacitor's dielectric loss left out (tan δ ≤ 0.008 is not a series resistance); the generator's
edges ideal (rise < 12 ns); the scope's 8-bit resolution and the probes' compensation not modelled; the multimeters'
displays steady (the bench is shown in its steady state).

## 4. Tests

`tests/test_s32_bench.py` (the second methods: Radau, phasors, nodal equations, the Thevenin closed form, the AC
coupling's closed form, the meters' conversions; the world's own Radau check holding on the bench and failing for the
review's three mutations), `tests/test_s32_screens.py` (every grid point's checks, every way on
the built atlas, the seed's independence, the captions), `tests/s32_screens.mjs` (the browser: the drawing against the
circuit computed, the scope's settings and readings, no caption over the view, the phone layout).

## 5. Sources

Through the engine's modules: the Block VC 10/1/9 data sheet and product page; Hagerman, «Calculating Optimum Snubbers»
(the winding capacitance's typical value); Vishay's 1N4007 SPICE model and data sheet; Nichicon UPW (CAT.8100N) and WIMA
MKS 2 data sheets; Tektronix TDS1000B/TDS2000B data sheet and user manual, P2220/P2221 data sheet and instructions,
AFG1000 series data sheet; Fluke 83V/87V Detailed Specifications and 80 Series V Users Manual; Agilent E3610A Operating
and Service Manual; tungsten's data (Cezairliyan and the sources of `core.data`); NBS Monograph 104 (V(λ)). The
design's Appendix B and the engine steps' notes list them with their sha256.
