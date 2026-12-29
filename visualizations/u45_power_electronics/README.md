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
turn-on path R14 22 Ω, the turn-off path BAT165 + R13 2.2 Ω, R41 10 kΩ; the module (L_m 2.1 mH, L_lk 4.3 µH, 22 : 1 : 1,
DCR 280 mΩ and 0.6 mΩ: the 280 mΩ is AN201709's «DCR 1–10», the resonant inductor and the primary in series, all of it
on the primary because the split is not printed) and the 21 µH resonant inductor wired as Fig. 84 draws them: the
primary from the leading leg's midpoint to the clamp node, the resonant inductor from the clamp node to the lagging
leg's midpoint, and the clamp diodes D2, D3 (STTH3R06U: forward curve, junction capacitance and recovery fitted to ST's
sheet) from the clamp node to the bus and from ground to it; the synchronous rectifiers in AN201709's mode 2; the output
choke (6 turns, 1 mΩ; 5.65 µH at no load, 3.09 µH at 67 A by the core's curve); 6 × 2200 µF and the load 12 V / I_out.
Both legs at 100 kHz and 50 % less the dead time, the lagging leg shifted. The operating point is the periodic steady
state with 12.000 V at the output: Broyden's method on the period map of the slow states (the shift, the choke's
current, the core's flux), each period the bench's own transient, then periods run on until every state is periodic too
(the secondary's ringing and the clamps' currents); when they do not settle within ten periods after the slow ones held
(seven, seven and five points in three builds of 2026-12-28 and 29, of 20, 21 and 21, most at light load, not the same ones: the
computer's rounding decides, and each point states it by its check «periodic_full»), the period shown is the one at
which the slow states held best, not the last one, whose slow residual moves with the unsettled ringing (on CI's
computer it fell above its scale). Each transition is then re-run from that state at each dead time of the axis (50,
100, 200, 300, 400 ns), 30 ns before the turn-off to 350 ns after the next turn-on: the leading leg's (A off, B on) and
both of the lagging leg's (C off, D on; D off, C on), whose turn-off currents carry the secondary's ringing at the end
of the power transfer: the drain and gate voltages, the primary current, V_DS where the gate crosses its threshold
V_GS(th) and the Miller charge left there, the valley of the free swing, the channel's loss with the switching MOSFET's
own energy ledger, the charge through the body diode. With the clamps the off rectifier's drain peaks near its 80 V
rating: at 58–82 V over the loads with the CFD7, at 60–83 V with the P7 from 24 % on (91–107 V at 10 %, where the
ringing does not settle); without the resonant inductor at 112–183 V (three builds of 2026-12-28 and 29). Which points
with the inductor pass 80 V depends on the ringing's phase: between the builds (several computers, the engine corrected
in between) the peak of one point moved by up to 18 V with the inductor and by up to 27 V without it (`../../STATUS.md` V55 (y)) [error in earlier: one build's peaks stood
here as the circuit's]. So each point states its own peak against the rating (a check and, above it, an event; the bench
has no avalanche model).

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
voltage (the gate network charging C_iss, one RC each way), its C_oss and its body diode. That gate has no Miller
plateau, so it turns off before its partner turns on even at a dead time of 0; leg A's zoomed commutation is therefore
computed again at the device level (`inverter.device_commutation`: the engine's MOSFET with its gate charge behind the
same gate network, the load's current from the period's run), which gives the current through both switches of the leg
(review 2026-12-06 U4). The run's relative tolerance is 10⁻⁴ a step: the output's THD then agrees
with a second solver's within 1 % at the atlas's eight points, its 3rd and 5th harmonics within 3 % [error in earlier: at 10⁻³, with an engine that left some
commutations near the sine's zero unsolved, the unipolar bridge's THD at 0.1 µs was 0.99 % instead of 0.074 %].

## The screens

* **Watch** «converter»: one 10 µs period of the converter at full load in slow motion: both legs, the primary
  current, the rectifiers swapping, with captions read off the recording.
* **Explore «Transformer»** (axis: the phase of the period): transformer × frequency (50 Hz, 1, 10, 100 kHz) × source ×
  secondary, 72 points (the refused ones above with their reasons).
* **Explore «Inverter»** (axis: the phase of the 50 Hz period): modulation × dead time (0, 0.1, 0.3, 1 µs) at m_a 0.9
  and 10 kHz, 8 points; the bridge's and the filtered voltage, the inductor's current, 4 µs around leg A's first
  turn-off after the sine's peak every 4 ns, the output's spectrum.
* **Explore «Soft switching»** (axis: the dead time): load (10, 24, 40, 58, 75, 89, 100 % of 67 A) × bridge (CFD7 with
  21 µH, P7 with 21 µH, CFD7 without the resonant inductor), 21 points, each with both transitions of each leg at
  every dead time (the CFD7 without the resonant inductor at full load was refused from the clamp diodes' coming until
  the engine's restart was corrected on 2026-12-28: `../../STATUS.md` V61 (cl)).
* **Lab work**, three parts: «The transformer's two inductances» (its own atlas), «When does a leg switch softly?»
  (on «Soft switching»), «Dead time and distortion» (on «Inverter»), with a task sheet and the teacher's variants.

## The ways of the bench (computed on the built atlas)

See `../../lfphys/sources` design §4.1 for the ways planned; their computed outcomes are in this table, each
asserted by `tests/test_u45_screens.py` on the built atlas (`WAYS`, `LCR_WAYS`). The Lab 2 rows were recomputed for
review 2026-12-06 (U1, U2, U4) by running every «Soft switching» point of this code
(`../../reviews/2026-12-06_internal_EX3-circuits/response_u/u2_table.txt`).

The numbers of the Lab 2 rows are those of one build. A reading that carries the phase of the secondary's ringing (the
lagging leg's turn-off currents, the off rectifier's peak, the few volts left near a threshold) moves from computer to
computer (STATUS V55 (y)); the tests hold the thresholds to a cut 0.3 V + 10 % wider or narrower, not to the letter.

**The criterion.** AN201709 recognises zero-voltage switching «by the absence of the Miller Plateau in the VGS
waveform» (§5.1). The bench reads V_DS where the gate (at the die, past R_G) crosses its threshold V_GS(th), the sheet's
typical (4 V for the CFD7, 3.5 V for the P7), and the Miller charge the gate must still deliver there,
Q_gd(V_DS) − Q_gd(0) by the sheet's C_rss curve; a leg is soft when V_DS ≤ 0 there in both its transitions. That a
plateau of a fraction of a nanocoulomb is invisible on a scope makes the cut a definition: the row «the criterion»
gives the leading leg's threshold for each cut.

| part / screen | way | the design's expectation (§4.1) | computed on the built atlas | status |
|---|---|---|---|---|
| Lab 1 | the primary, the secondary open | L_m + L_lk ≈ 2.1 mH | 2094 µH | right way |
| Lab 1 | the primary, the secondary shorted | the leakage 4.3 µH | 4.33 µH | right way |
| Lab 1 | the leakage taken with the secondary open | one gets ≈ L_m | 2094 µH (the open-circuit reading) | wrong way shown |
| Lab 1 | from the secondary, not referred through the turns ratio | a reading n² smaller | 17.6 µH = 2.1 mH / 11² (both halves, 2 turns of 22) | wrong way shown |
| Lab 1 | from the secondary with the primary shorted | — | 0.49 mV across the winding: below the scope's resolution, the reading (−0.09 µH) is noise | wrong way shown (added) |
| Lab 1 | at DC with an ohmmeter | the DCR, 280 mΩ | «0.3» Ω (primary), «0.0» (secondary) on its 0.1 Ω resolution; the printed 280 mΩ is that of 1–10 (the resonant inductor and the primary), all of it on 2–10 here, so the primary's reading is an upper bound [error in earlier: «280 mΩ on 2–10»] | wrong way shown |
| Lab 2 | the board as built: CFD7, 21 µH, 200 ns, lagging leg (both transitions; V_DS where each gate crosses V_GS(th) ≤ 0, AN201709's «absence of the Miller Plateau») | soft from ~24 % (AN201709) | soft from 40 % (24 %: 5.1 and 5.4 V left, Miller charge 3.3 nC; 10 %: 16.7 V); from 24 % if 10 V may be left. The lagging turn-off currents carry the secondary's ringing (D's and C's differ by up to 0.99 A at 24 %): STATUS V55 (y) [error in earlier: «soft from 24 %», by the criterion of 7eaa6d6 and without the clamps] | **near AN201709's 24 %**, the ringing's phase unresolved |
| Lab 2 | the same, leading leg | soft from ~89 % (AN201709); the energy estimate 58 % | **soft from 89 %** (75 %: 0.55 V left, 0.39 nC; 58 %: 9.2 V; 40 %: 18.8 V; 24 %: 392 V); its turn-off current 0.77 A at 40 %, 2.33 A at 89 %, 2.65 A at 100 % (7eaa6d6, without the clamps: 1.48 A at 40 %) [error in earlier: «soft from 58 %, finding against AN201709»] | **matches AN201709's 89 %** |
| Lab 2 | the criterion: how much drain voltage may be left at the threshold (leading leg, 200 ns) | — | V_DS ≤ 0: 89 %; ≤ 4 V: 75 %; ≤ 10 V: 58 %; ≤ 40 V: 40 %; the criterion of 7eaa6d6 (V_DS ≤ 4 V at the gate's command, one transition): 75 %; AN201709's adaptive dead time at the valley of the swing (its §4.3): the valley ≤ 0 V from 89 % (−0.81 V at 141 ns), 0.06 V at 75 % | computed (README «The criterion») |
| Lab 2 | the dead time too short (50 ns) | the channel turns on into a charged C_oss | the leading leg hard at every load (≥ 17 V where B's or A's gate crosses V_GS(th), 4.1 nC of Miller charge at 100 %); the lagging leg, whose current is larger, finishes its swing within its gate's own delay at 100 % (−0.9 V) and stays hard below | as expected (the lagging leg's exception computed) |
| Lab 2 | the dead time too long (400 ns) | the body diode conducts, then hard | the leading leg back near the bus (≥ 380 V) at every load, after 48 nC (89 %) and 100 nC (100 %) through its body diode; the lagging leg soft from 24 % | as expected |
| Lab 2 | 100 and 300 ns | — | leading soft from 89 % at 100 ns, at 300 ns at no load (3.4 V left at 100 %); lagging from 58 % (100 ns), 40 % (300 ns) | computed |
| Lab 2 | without the resonant inductor (4.3 µH leakage alone; the clamps across the lagging leg) | no ZVS at light load | the leading leg never soft (10–100 %, every dead time; the 10 % point's fast states did not settle in two builds of three, stated); the off rectifier's drain 112–183 V, above its 80 V rating at every load (the clamps no longer clamp the secondary's ringing) | as expected; the rating's excess stated |
| Lab 2 | the P7 in place of the CFD7 | compare | leading from 89 % and lagging from 58 % at 200 ns; the off rectifier's drain at 60–83 V from 24 % on, just above its 80 V rating at 100 % (80.4, 80.7 and 82.6 V in three builds); at 10 % the fast states did not settle (91–107 V; stated by its check «periodic_full»: STATUS V55) | computed |
| Lab 2 | the ZVS condition from E_oss (2·E_oss, a linear C_oss) | 0.56 A, 19 % | the drawer's estimates: ½·L·I² = Q_oss·V = 39.8 µJ, 1.77 A (58 %); 2·E_oss = 4.0 µJ, 0.56 A (19 %); the bench's leading leg is hard up to 75 %: both estimates are too low (they leave out where the current goes in the freewheeling interval: with the clamps the leading leg turns off with 0.77 A at 40 %, not the 1.65 A of i_choke,max/n + i_m) [error in earlier: the drawer printed 79.7 and 8 µJ] | wrong way shown |
| Lab 2 | V_DS read through a 1X probe (6 MHz) | — | the turn-on loss ∫v·i at 50 ns 1.50× (10 %), 1.61× (40 %) to 12.5× (100 %, where B turns on near zero and the 1X trace lags) the 10X's | wrong way shown (added) |
| Lab 3 | the dead time against the fundamental | −V·t_d per switching period, the closed form | slope −9.8 V/µs (bipolar), −10.0 (unipolar) against −(8/π)·V·f_sw·\|H\| = −10.2 V/µs; THD at 0, 0.1, 0.3, 1 µs: 0.012, 0.10, 0.30, 1.03 % (bipolar), 0.015, 0.074, 0.34, 1.40 % (unipolar); a second solver gives each within 1 % [error in earlier: slopes −9.1 and −9.4, THD 0.013, 0.094, 0.33, 1.03 % (bipolar), 0.020, 0.99, 0.99, 1.4–1.5 % (unipolar): STATUS V61 (cl)] | right way |
| Lab 3 | dead time 0 | shoot-through | shoot-through, computed at the device level for leg A's zoomed commutation: some 17 A through both channels and some 130 nC per commutation at the reviewer's 6 A (the atlas's own values at the load's current there) [error in earlier: «no shoot-through, 0.023 A», the switch-level gate's artefact; review 2026-12-06 U4] | **matches the design** |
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
  both switches of a leg in the device-level commutation, its charge and energy (information), that run's power
  balance, and the 50 Hz run's at every one of its steps (10⁻⁶). The harmonics are held by a test: V₁ within 10⁻³ and
  the THD within 5 % of a second solver's at all eight points
  (`../../lfphys/sources/explore_u45_inverter_2026-12-28/`);
* the converter: every state's periodicity (the fast ones too), the half-wave symmetry of the leading leg's turn-off
  currents (5 %), the lagging leg's two turn-off currents beside the ringing's swing there (information), the off
  rectifier's peak drain voltage against its 80 V rating and the clamp diodes' current (information), the phase shift
  at full load against AN201709's 3.66 µs, the efficiency with the losses the bench has and has not (information), the
  energy estimates of the leading leg's transition (½·L·I² = Q_oss·V and 2·E_oss; information), and each transition's
  power balance and its switching MOSFET's energy ledger.

## Approximations (stated in the run's header)

* lumped circuits; no PCB or package inductance (none is printed), no interwinding capacitance (not printed);
  AN201709's current transformer not modelled; its clamp diodes D2, D3 modelled (since review 2026-12-06 U1);
* the windings' DC resistances only: no AC resistance and no core loss at the secondary's ringing (the leakage with the
  rectifiers' C_oss, tens of MHz), which only those resistances damp: it runs through the power transfer, and the
  lagging leg's turn-off current carries its phase (computed, both lagging transitions shown; `../../STATUS.md` V55);
* the MOSFETs at 25 °C by their typical curves; the pulse transformer's −12 V on an off gate left out (with it the
  engine's transient does not start; recorded for the engine); the BAT165 an ideal diode;
* the synchronous rectifiers in mode 2 at every load, their channels changing within the driver's edges, their
  timing one dead time after the lagging switch (AN201709's adaptive delays are not printed);
* the output capacitors' ESR of a substitute part (Nichicon UPW 2200 µF 35 V); the bus behind 0.01 Ω;
* the module's leakage on its primary, its core unknown; the ETD 39 without leakage, its winding resistance at DC, its
  loop replaced by its mean curve (the loss by the iGSE, not fed back);
* the inverter's period at the switch level (no Miller plateau; the body diode without recovery: with it the engine's
  transient fails to start; recorded for the engine), so its waveforms leave out the shoot-through at a dead time of 0,
  which the device-level commutation computes; its filter and load ideal (no parts' data read).

## Sources

* Infineon AN201709 rev. 1.1 (2025-11-28): §2.1.1 (the transitions), §3.3.1 (the module), §4.1 (the phase shift),
  §4.4 (the synchronous rectification), §5.1 (the thresholds), Table 1 and 3 (the parts), Fig. 22 (the choke), Fig. 84
  (the schematic, read at 600 dpi: the gate network).
* ST STTH3R06 datasheet DS3697 Rev 4 (October 2021; sha256 4d96e1479e266342…): Table 3 and Figures 2, 6, 8 and 11
  digitised from the vector drawing (the clamp diodes D2, D3).
* Infineon BSC026N08NS5 Final Data Sheet Rev. 2.3 (2022-09-23; sha256 7397c18eb9b07e0b…), Diagrams 11 and 12 digitised
  from the vector drawing.
* Magnetics C058930A2 data sheet (rev. 12/4/2014; sha256 e13b4214125d86fe…): A_L, A_e, l_e, its DC-bias curve
  digitised from the vector drawing.
  Its current revision (1/25/2022; sha256 8306c3748e2ffa92…), read for review 2026-12-06 U5: its typical curve gives
  93.6 nH at 402 A·T, 3.37 µH at full load (the bench's 2014 curve 3.09 µH; AN201709 Fig. 22 2.05 µH).
* Infineon 2EDN752x/2EDN852x data sheet Rev. 2.7 (sha256 7c5fb55e807593ec…): the rise and fall times.
* The engine's own sources for the CFD7, the P7, N87, ETD 39, the instruments (their modules' `ABOUT`).

## Tests

`tests/test_u45_screens.py` (the parts against their sheets, the waveforms, Lab part 1 computed, every built point's
checks and every way on the built atlas: `U45_RECORDINGS=<the build>`; CI's build job runs these on the recordings it
takes for the site), `tests/u45_screens.mjs` (the browser:
no caption over what it describes, at 390 px the view, the step's controls and «Measure» together, no horizontal
scroll, no text out of its box).
