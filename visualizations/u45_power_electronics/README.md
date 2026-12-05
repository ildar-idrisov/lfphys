# u45 — transformer, inverter and soft switching

**English** | [Русский](README.ru.md)

A wrapper over the engine `lfphys` (EX3 electricity design `lfphys/sources/explore_EX3_electricity_2026-11-29_design.md`
§4.1, §6, §7, §9). The bench is Infineon's published converter, AN201709 «800 W ZVS phase shift full bridge evaluation
board» (rev. 1.1, 2025-11-28): 400 V in, 12 V and 67 A out at 100 kHz, four CoolMOS CFD7 on the primary, a planar
transformer module with a 21 µH resonant inductor, synchronous rectifiers on a centre-tapped secondary. Every part is
computed from its printed values and its manufacturer's data sheet, so that what AN201709 measured on the real board —
the load above which each leg of the bridge turns on at zero voltage, 24 % and 89 % of full load, and the phase shift
of 3.66 µs at full load — checks the bench. Beside it: a transformer's two inductances and a ferrite core's
saturation, and an H-bridge inverter at 50 Hz whose dead time distorts its output.

## What the run computes (engine modules)

| module | layer | role |
|---|---|---|
| `theories.approx.circuits` | approximation | Kirchhoff's laws in charge–flux form, TR-BDF2 with error control, the periodic steady state by shooting (the transformer and Lab part 1), Tellegen's balance |
| `theories.models.circuit_devices` | model | IPA60R280CFD7 and IPP60R180P7 (channel from their output and transfer curves, C_oss, C_rss and C_iss as charges adjusted to the printed Co(tr) and E_oss, the body diode with its recovery), the AN201709 transformer module and resonant inductor, the ETD 39/20/13 core in N87 (its magnetisation curve and the iGSE core loss), the SPICE diode |
| `theories.models.instruments_electric` | model | the Tektronix TDS2002B with P2220 probes (10 MΩ ∥ 17 pF at 10X, 6 MHz at 1X, its bandwidth as one pole, its ±3 % gain), the AFG1022 generator (50 Ω), the Fluke 87V ohmmeter |
| this folder's `engine/parts.py` | (bench) | the parts the catalogue lacks, read for this world: the synchronous rectifier BSC026N08NS5 (its body diode fitted to Diagram 12, its C_oss of Diagram 11), the output choke on the Magnetics High Flux 58930A2 by the core maker's DC-bias curve, the gate network of AN201709's schematic, the 2EDN7524 driver's edges |

## The model

**The converter** (`experiment: psfb`; `engine/psfb.py`). The 400 V bus; the leading leg A–B and the lagging leg C–D;
each gate driven as AN201709's Fig. 84 draws it: the 2EDN7524 at 12 V (its 5.3 ns rise and 4.5 ns fall), R7 2.7 Ω, the
turn-on path R14 22 Ω, the turn-off path BAT165 + R13 2.2 Ω, R41 10 kΩ; the resonant inductor and the module
(L_m 2.1 mH, L_lk 4.3 µH, 22 : 1 : 1, DCR 280 mΩ and 0.6 mΩ); the synchronous rectifiers in AN201709's mode 2; the
output choke (6 turns, 1 mΩ; 5.65 µH at no load, 3.09 µH at 67 A by the core's curve); 6 × 2200 µF and the load
12 V / I_out. Both legs at 100 kHz and 50 % less the dead time, the lagging leg shifted. The operating point is the
periodic steady state with 12.000 V at the output: Broyden's method on the period map of the slow states (the shift,
the choke's current, the core's flux), each period the bench's own transient. Each leg's transition is then re-run from
that state at each dead time of the axis (50, 100, 200, 300, 400 ns), 30 ns before the turn-off to 350 ns after the
next turn-on: the drain and gate voltages, the primary current, the channel's loss, the charge through the body diode.

**The transformer** (`experiment: transformer`; `engine/xfmr.py`). The module (no saturation: its core is not
published) or a transformer of the same ratio on ETD 39/20/13 in N87, 44 : 2 turns; on the AFG1022 (0.5 V RMS, the
module's test level, or its largest, 10 V peak) or on the bridge's ±400 V square (its edges as 100 ns ramps); the
secondary open, on 1 Ω or shorted; the scope's probes on both windings. The run is the periodic steady state (no flux
offset); the flux, the magnetising current, the winding loss and, for the ETD 39, its core loss by the iGSE. Refused,
each with its computed numbers: the module on the square below 100 kHz (its core is unknown: the volt-seconds asked of
it), the ETD 39 on the square below 100 kHz (the swing its N87 curve cannot hold, the time to saturate and the current
then; the engine's transient does not get through that saturation in reasonable time), the ETD 39's shorted secondary
on the square (its leakage is not given), the module's open secondary on the square (its leakage rings with the probe:
4·10⁴ steps per µs).

**Lab part 1** (`experiment: lcr`). The module at 100 kHz, 0.5 V RMS, through a 10 Ω sense resistor; the scope's math
CH1 − CH2 for the winding's voltage, CH2 for the current; its 8 bits at the most sensitive volts/division that holds
each trace; the delay between the two at the cursors; a Fluke 87V ohmmeter.

**The inverter** (`experiment: inverter`; `engine/inverter.py`). Four CFD7 on 400 V, sine–triangle PWM at 10 kHz
(bipolar or unipolar), a dead time before every turn-on, L 5 mH, C 10 µF, 51.2 Ω; one 50 Hz period after a quarter
period from the filter's AC steady state. The switches at the switch level: the CFD7's channel at a prescribed gate
voltage (the gate network charging C_iss, one RC each way), its C_oss and its body diode.

## The screens

* **Watch** «converter»: one 10 µs period of the converter at full load in slow motion: both legs, the primary
  current, the rectifiers swapping, with captions read off the recording.
* **Explore «Transformer»** (axis: the phase of the period): transformer × frequency (50 Hz, 1, 10, 100 kHz) × source ×
  secondary, 72 points (the refused ones above with their reasons).
* **Explore «Inverter»** (axis: the phase of the 50 Hz period): modulation × dead time (0, 0.1, 0.3, 1 µs) at m_a 0.9
  and 10 kHz, 8 points; the bridge's and the filtered voltage, the inductor's current, 4 µs around leg A's first
  turn-off after the sine's peak every 4 ns, the output's spectrum.
* **Explore «Soft switching»** (axis: the dead time): load (10, 24, 40, 58, 75, 89, 100 % of 67 A) × bridge (CFD7 with
  21 µH, P7 with 21 µH, CFD7 without the resonant inductor), 21 points (the CFD7 without the resonant inductor at full load, refused in W45's build when the engine's transient failed in a transition window, is computed since the engine's fix of step I-E).
* **Lab work**, three parts: «The transformer's two inductances» (its own atlas), «When does a leg switch softly?»
  (on «Soft switching»), «Dead time and distortion» (on «Inverter»), with a task sheet and the teacher's variants.

## The ways of the bench (computed on the built atlas)

See `../../lfphys/sources` design §4.1 for the ways planned; their computed outcomes are in this table, each
asserted by `tests/test_u45_screens.py` on the built atlas (`WAYS`, `LCR_WAYS`).

| part / screen | way | the design's expectation (§4.1) | computed on the built atlas | status |
|---|---|---|---|---|
| Lab 1 | the primary, the secondary open | L_m + L_lk ≈ 2.1 mH | 2094 µH | right way |
| Lab 1 | the primary, the secondary shorted | the leakage 4.3 µH | 4.33 µH | right way |
| Lab 1 | the leakage taken with the secondary open | one gets ≈ L_m | 2094 µH (the open-circuit reading) | wrong way shown |
| Lab 1 | from the secondary, not referred through the turns ratio | a reading n² smaller | 17.6 µH = 2.1 mH / 11² (both halves, 2 turns of 22) | wrong way shown |
| Lab 1 | from the secondary with the primary shorted | — | 0.49 mV across the winding: below the scope's resolution, the reading (−0.09 µH) is noise | wrong way shown (added) |
| Lab 1 | at DC with an ohmmeter | the DCR, 280 mΩ | «0.3» Ω (primary), «0.0» (secondary) on its 0.1 Ω resolution | wrong way shown |
| Lab 2 | the board as built: CFD7, 21 µH, 200 ns, lagging leg | soft from ~24 % (AN201709) | soft from 24 % (54.5 V at 10 %, 0.3 V at 24 %) | **matches** |
| Lab 2 | the same, leading leg | soft from ~89 % (AN201709); the energy estimate 58 % | soft from 58 % (8.7 V at 24 %, 4.5 V at 40 %) | **finding: misses AN201709's 89 %, not tuned** (docs: reasons) |
| Lab 2 | the dead time too short (50 ns) | the channel turns on into a charged C_oss | both legs hard at every load: leading 382–396 V, lagging ≥ 86 V | as expected |
| Lab 2 | the dead time too long (400 ns) | the body diode conducts, then hard | leading leg back near the bus (385–401 V) from 24 % to 100 %, after 9–159 nC through its body diode (58–100 %); at 10 % still soft (3.8 V) | as expected |
| Lab 2 | 300 ns | — | leading soft only from 89 %, lagging from 24 % | computed |
| Lab 2 | without the resonant inductor (4.3 µH leakage alone) | no ZVS at light load | the leading leg never soft: ≥ 372 V from 10 % to 89 %; at full load 14.7 V at 100 ns (the valley of its swing) and 388–401 V at the other dead times; the lagging leg from 24 % at 200 ns | as expected |
| Lab 2 | the P7 in place of the CFD7 | compare | leading from 58 % at 200 and 300 ns, never at 100 ns; lagging from 40 % at 200 ns, 24 % at 300 ns | computed |
| Lab 2 | the ZVS condition from E_oss (2·E_oss, a linear C_oss) | 0.56 A, 19 % | the drawer's estimates: Q_oss·V 1.77 A (58 %), 2·E_oss 0.56 A (19 %); the bench's leading leg is hard at 24 % and 40 % with 200 ns: the E_oss estimate is too low | wrong way shown |
| Lab 2 | V_DS read through a 1X probe (6 MHz) | — | the turn-on loss ∫v·i at 50 ns 1.8× (10 %, 40 %) to 3.2× (100 %) the 10X's | wrong way shown (added) |
| Lab 3 | the dead time against the fundamental | −V·t_d per switching period, the closed form | slope −9.1 V/µs (bipolar), −9.4 (unipolar) against −(8/π)·V·f_sw·|H| = −10.2 V/µs; THD 0.013 → 1.03 % (bipolar), 0.020 → 1.51 % (unipolar) from 0 to 1 µs | right way |
| Lab 3 | dead time 0 | shoot-through | no shoot-through: the largest current through both switches of a leg 0.023 A (this gate network turns off in τ 12.7 ns, on in 28.8 ns) | **finding against the design** |
| Transformer | ±400 V square below 100 kHz (the ETD 39) | saturation | refused with the computed swing, time to saturate and current (the engine's transient does not pass the saturation in reasonable time) | stated |
| Transformer | ±400 V square on the module below 100 kHz | refused (its core unknown) | refused with the volt-seconds asked | as expected |
| Transformer | the ETD 39 at 100 kHz on the square | — | B̂ 180 mT (Faraday 182 mT), core loss 5.15 W (iGSE) | right way |
| Transformer | the generator's 10 V at 50 Hz on the ETD 39 | — | B̂ 188 mT: the generator's 50 Ω keeps it out of saturation | computed |
| Transformer | the module's secondary shorted on the square | — | the leakage alone limits the current: 5.8 kW in the windings | wrong way shown |

## Checks (the drawer «How we know this is right»)

* every run: Tellegen's power balance (the solver's own measure); the periodic steady state's residual;
* the transformer: Faraday's law over half a period (the flux's change against the volt-seconds on the primary less its
  drops), the core loss by the iGSE (information);
* Lab part 1: the winding's |Z| from the run's 100 kHz components against the module's printed values;
* the inverter: the fundamental's shortfall against −(8/π)·V·t_d·f_sw·|H| (information), the largest current through
  both switches of a leg (information);
* the converter: the phase shift at full load against AN201709's 3.66 µs, the efficiency, the energy estimates of the
  leading leg's transition (Q_oss·V and 2·E_oss; information), each transition's own power balance.

## Approximations (stated in the run's header)

* lumped circuits; no PCB or package inductance (none is printed), no interwinding capacitance (not printed);
  AN201709's clamp diodes and current transformer not modelled;
* the MOSFETs at 25 °C by their typical curves; the pulse transformer's −12 V on an off gate left out (with it the
  engine's transient does not start; recorded for the engine); the BAT165 an ideal diode;
* the synchronous rectifiers in mode 2 at every load, their channels changing within the driver's edges, their
  timing one dead time after the lagging switch (AN201709's adaptive delays are not printed);
* the output capacitors' ESR of a substitute part (Nichicon UPW 2200 µF 35 V); the bus behind 0.01 Ω;
* the module's leakage on its primary, its core unknown; the ETD 39 without leakage, its winding resistance at DC, its
  loop replaced by its mean curve (the loss by the iGSE, not fed back);
* the inverter at the switch level (no Miller plateau; the body diode without recovery: with it the engine's transient
  fails to start; recorded for the engine), its filter and load ideal (no parts' data read).

## Sources

* Infineon AN201709 rev. 1.1 (2025-11-28): §2.1.1 (the transitions), §3.3.1 (the module), §4.1 (the phase shift),
  §4.4 (the synchronous rectification), §5.1 (the thresholds), Table 1 and 3 (the parts), Fig. 22 (the choke), Fig. 84
  (the schematic, read at 600 dpi: the gate network).
* Infineon BSC026N08NS5 Final Data Sheet Rev. 2.3 (2022-09-23; sha256 7397c18eb9b07e0b…), Diagrams 11 and 12 digitised
  from the vector drawing.
* Magnetics C058930A2 data sheet (rev. 12/4/2014; sha256 e13b4214125d86fe…): A_L, A_e, l_e, its DC-bias curve
  digitised from the vector drawing.
* Infineon 2EDN752x/2EDN852x data sheet Rev. 2.7 (sha256 7c5fb55e807593ec…): the rise and fall times.
* The engine's own sources for the CFD7, the P7, N87, ETD 39, the instruments (their modules' `ABOUT`).

## Tests

`tests/test_u45_screens.py` (the parts against their sheets, the waveforms, Lab part 1 computed, every built point's
checks and every way on the built atlas: `U45_RECORDINGS=<the private build>`), `tests/u45_screens.mjs` (the browser:
no caption over what it describes, at 390 px the view, the step's controls and «Measure» together, no horizontal
scroll, no text out of its box).
