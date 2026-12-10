# s46 — The oscillating circuit, resonance and the transformer

**English** | [Русский](README.ru.md)

A school demonstration and laboratory work (grade 11, the Russian federal programme's «Колебательный контур. Свободные
электромагнитные колебания…», «Формула Томсона», «Вынужденные электромагнитные колебания», «Трансформатор…», the lab
«Исследование переменного тока в цепи из последовательно соединенных конденсатора, катушки и резистора»; AQA 7408
3.7.5). A capacitor rings in a coil without core, on LD Didactic's U-core and with the core's yoke removed; a series
circuit answers a generator's frequency; a demountable transformer feeds a load from the school's supply. Everything
shown is computed in the run: Kirchhoff's laws for the bench's real parts, the iron core as a hysteretic state, the
leakage and the open core from the 3-D field, the instruments in the circuit and their readings made as they make
them. There are no law parameters.

Design: `../../lfphys/sources/explore_EX4_2026-12-07_design.md` §1, §3, §5–§7 (step W46), with the corrections of the
reviews R-E4a and R-E4b (`../../reviews/archive/2026-12-07_internal_EX4-*/RESPONSE.md`) and of the world's own review
R-S4b (`../../reviews/archive/2026-12-09_internal_EX4-S46/RESPONSE.md`).

## 1. The screens

### Watch (three recordings)

`free` (10 s, world 0–50 ms at slow motion ×1/200): a 1 µF MKS 4 charged to 5 V is switched onto the coil 562 15 without
core. The captions' numbers are the recording's (checked against the recording by `tests/test_s46_screens.py` and
computed without it by `tests/test_s46_ci.py`): 838.3 oscillations a second; 4.2 V after one period, 0.9 V after ten;
the swing falls by e in 6.9 ms, the circuit's Q 18.2 (the design's 19.97 counted the coil alone; the capacitor's film
and its series resistance take about 9 % of the loss, the sheet's maximum loss would make it 17.2).

«More recordings»: `iron` (10 s, world 0–2 s at ×1/5): the same coil on the closed U-core with 10 µF charged to 10 V:
the first period 53.2 ms, the last measured 50.9 ms — the period shortens as the swing decays, because in the core
model the iron's permeability falls with the field; of the energy, 51 % goes to the core's hysteresis, 26 % to the
laminations' eddy currents, 19 % to the winding, 3 % to the capacitor. **These are the model's prediction, a hypothesis
until the core is measured**: the field stays below 24 A/m, where LD's published loop has no data (its initial curve
begins near 26 A/m), so the drift and the hysteresis share come from the model's assumed small-field (Rayleigh) law,
whose coefficient the loop fixes to about ±50 % (review R-S4b P1; the captions say so).
`transformer` (5.4 s, three worlds of two 50 Hz periods): 250 : 250 turns on the school's supply, the secondary open,
then 10 Ω, then 1 Ω: U₂/U₁ = 0.968, 0.655, 0.101, the primary's current 0.070, 0.640, 0.905 A.

### Explore «Free oscillations» (72 points: coil 562 14 or 562 15 × no core, the closed core, the yoke removed × 0.1, 1,
10 µF × no resistor or 47 Ω × a charge of 2 or 10 V; the design's 10 Ω left out for the CPU budget)

A time screen from the switch: the scope (CH1 the capacitor, CH2 the resistor: the current times R), the energies of the
capacitor and of the coil with its core, and the energy lost so far per part from the run's ledger (the winding, the
core's hysteresis, its eddy currents, the capacitor's dielectric, the resistor and the leads); the last period from two
zero crossings beside 2π√(LC) with the coil's single L where it has one (the air coil's printed L; the open core's 3-D
secant value; on the closed core there is no single L, and the readout says so). The screen is about thirty periods, or
five of the envelope's e-folding times where the ring dies sooner.

### Explore «Resonance» (48 points: coil × no core or the closed core × 0.1, 1, 10 µF × no resistor or 47 Ω × 1 or
10 Vpp)

An axis screen over the generator's frequency: the air coil at 41 frequencies 2^(1/20) apart, an octave each way of
1/(2π√(LC)); the iron at 17 a semitone apart, ⅔ of an octave each way of the 1-D model's estimate (µ_a 1900). Each
frame is the periodic steady state at its frequency — the air coil's by the engine's AC analysis (the exact steady
state of a linear circuit driven by a sine), the iron's by a run continued from the frequency before (an upward sweep,
as a hand turns the dial) until each period repeats the last within 10⁻³; the scope shows two periods, the schematic the
moment the current peaks, and beside them the resonance curve: the rms current at every frequency computed up to the
one shown.

### Explore «Transformer» (120 points: primary 562 18, 13, 14 × secondary 562 18, 13, 14, 15 × yoke on or removed ×
open, 100 Ω, 10 Ω, 1 Ω, a short)

A 50 Hz sweep in the periodic steady state: the windings' voltages on the scope, U₁, U₂, I₁, I₂, U₂/U₁ against N₂/N₁,
I₁/I₂, the magnetising current (the core's mmf over N₁), the core's flux density, the losses (copper, hysteresis, eddy
currents) and the efficiency. With the secondary open the drawer also gives the primary's current and U₂/U₁ for the
core's path length 0.41 and 0.56 m (LD does not print it: review R-E4b L1).

### Lab work: a bench in four parts, nothing judged

1. **Alternating current in a series RLC circuit** (the FRP lab; an axis over 15 frequencies from 200 Hz: to 2 kHz with
   1 µF, inside the 87V's AC amperes' band; to 3 kHz with 0.1 µF, whose resonance at 2.65 kHz lies beyond it — way 6;
   0.1 or 1 µF × 10 or 47 Ω × the voltmeter across R, the coil, C, all three, or R and the coil × CH2's reference clip at
   the generator's return or at the coil's far end: 40 points). Instruments: the generator's setting, an 87V on AC volts,
   an 87V on AC amperes (mA input, in series), the scope's Pk-Pk of CH1 and CH2.
2. **The period of free oscillations** (an axis over the ring's peaks: the scope's cursors on peak n and n + 1, as the
   TDS2000B manual's «Measuring Ring Frequency», and on peak n and n + 5 for Δt over five periods; 0.1 … 10 µF × no
   core or the closed core × 2 or 10 V: 28 points).
3. **A transformer's ratio** (AQA 3.7.5.6; the yoke on; primary × secondary × open, 100, 10, 1 Ω × the primary's
   voltmeter at the coil's sockets or at the supply's: 96 points). Instruments: two 87V on AC volts, the coils' printed
   turns.
4. **A transformer's currents** (the same bench under load, 100, 10, 1 Ω, with an 87V on AC amperes, A input, in each
   winding's circuit, voltmeter 2 at the load after its ammeter: the primaries 562 18 and 562 13 × the four secondaries
   × the three loads, 24 points; the 500-turn 562 14 as a primary takes less than 0.18 A at every load but 1 Ω): I₁/I₂
   against N₂/N₁ and U₂I₂ against U₁I₁. The A input's 6 A range is specified from 3 % of it, 0.18 A, so a light load
   or a small coil's current gives no reading with an accuracy (way 12); the default set-up (1 Ω on 562 13) reads every
   current within its specification.

Before R-S4b's processing parts 3 and 4 were one part with all four meters: with the secondary open or lightly loaded an
ammeter read below 3 % of its range, so the part gave no row on its default path (the browser check of 2026-12-09
found it), and part 1 measured up to 3 kHz with 1 µF, where the ammeter is not specified.

The ways through the bench, each computed and asserted on the built atlas (`tests/test_s46_screens.py`; the iron and
transformer ways also without recordings, `tests/test_s46_ci.py`):

| # | what the student does | what follows (the world's numbers) | why |
|---|---|---|---|
| 1 | adds the three voltmeter readings to get the one across all three | at 878.8 Hz (the grid's frequency nearest the resonance; C 1 µF, R 10 Ω): 0.48 + 9.47 + 8.61 = 18.6 V against 1.28 V across all three | rms voltages are phasors: they add with their phases |
| 2 | takes the coil's voltage as 90° ahead of the current | from three readings (R, coil, R and coil) at 200 Hz, 47 Ω: φ = 78.1°, beyond the meters' error; at resonance the meters cannot tell φ from 90° | a real coil is L in series with its 9.5 Ω |
| 3 | reads the resonance as the largest U_C | «Resonance», air coil, 1 µF, no resistor: U_C largest at 810.2 Hz on the grid (817.3 Hz exactly), the current at 838.8 Hz (the design's 817.9 Hz lies between two of the 3.5 % steps) | U_C = I/(ωC) peaks below ω₀ when Q is small |
| 4 | takes the generator's displayed amplitude as the circuit's | its terminals' 3.46 V rms off resonance fall to 0.61 V at it; the loop's Q from the exact half-power band 3.14 (the grid's points inside the band read 3.6), not the coil's 20 | the generator's 50 Ω is in the loop |
| 5 | clips CH2's reference lead to the coil's far end | the capacitor is shorted through the mains earth: at 878.8 Hz the current falls from 47.6 to 16.7 mA, the voltmeter across C gives no reading with an accuracy (below 3 % of its range) | both instruments' returns are earthed |
| 6 | reads the current above 2 kHz with the 87V (replaces the design's way 6, which was wrong: the 60 V range is specified to 20 kHz) | with 0.1 µF (its resonance at 2.65 kHz): at 2038, 2472, 3000 Hz «no specified accuracy», the row refused with the reason; with 1 µF the axis stops at 2 kHz | the 87V's AC amperes are specified from 45 Hz to 2 kHz |
| 7 | plots T against √C | air coil: a line through 0, slope 1.1955 ms/√µF against 2π√L = 1.1922 with the printed 36 mH (+0.3 %: the loop's resistance and the film's C(f), the drawer gives both); iron, by the core model (a hypothesis, §1): no line, T = Δt₅/5 shortens along the ring (10 µF, 10 V: 52.64 → 51.04 ms, the cursors' resolution 0.16 ms) and depends on the charge (2 V: from 51.36 ms) | the iron's permeability changes with the field |
| 8 | expects U₂/U₁ = N₂/N₁ under load | 250 : 250 read 0.968 open, 0.655 at 10 Ω (0.651–0.659 across the 3-D leakage's ±1.5 %), 0.101 at 1 Ω (0.099–0.102); 250 : 1000 at 100 Ω 1.98 (1.96–2.00) instead of 4 | the leakage reactance first (X_σ ≈ 4.9 Ω per 250-turn side at 50 Hz), the windings' resistance second |
| 9 | uses the 50-turn coil as the primary on the 9 V supply | no-load current 1.037 A (the supply's rated 1.11 A), the core at 0.464 T; with l_e 0.41 / 0.56 m: 0.925 / 1.156 A (the latter above the rating) | too few turns: B = U/(4.44 f N A) |
| 10 | measures U₁ at the supply instead of at the coil | at 1 Ω (I₁ 0.905 A): 8.98 against 8.97 V, inside the meters' ±0.09 V — the two 0.5 m leads drop only their in-phase part of 0.03 V | the meter measures where it is placed; here the leads are short |
| 11 | 250 : 1000 open | 41.7 V rms on the secondary | the ratio steps up |
| 12 | reads a small current on the 87V's A input (part 4) | the six set-ups below 0.18 A: 250 : 250 at 100 Ω (I₁ 0.13 A, I₂ 0.10 A), 250 : 500 at 100 Ω (I₂ 0.17 A), 250 : 50 at 100 and 10 Ω (I₁ 0.07 and 0.09 A), 50 : 50 at 100 Ω (I₂ 0.08 A), 50 : 1000 at 100 Ω (I₂ 0.18 A, just below): «no specified accuracy», the row refused; at 10 and 1 Ω the others read within the specification | the A input's 6 A range is specified from 3 % of it, 0.18 A |

## 2. What is computed, and how

**The parts.** LD's coils 562 18, 13, 14, 15 (`iron_core.LD_COILS`: the printed turns, «DC resistance … approx.»,
«Inductance without iron core»); the U-core 562 11 with its yoke as `iron_core.IronCore` (the energy-based hysteresis
model fitted to LD's published loop, the laminations' eddy currents as a shorted winding along the mean path 0.48 m);
WIMA MKS 4 capacitors (`circuit_parts.MKS4Capacitor`, losses «typical»: WIMA's general guides, the dielectric's Debye
network with its absorption, the series resistance R_s from the sheet's impedance minima); Vishay PR02 resistors at their marked values; PHYWE slide rheostats as the transformer's
loads (`circuit_parts.Rheostat`; the design's PR02 loads would burn: a 2 W PR02 of 10 Ω carrying 0.6 A takes 3.7 W);
copper leads (0.5 m of 0.5 mm² each); the supply E3610A, the generator AFG1022 (50 Ω), the scope TDS2002B with its 10X
probes in the circuit, the Fluke 87V's inputs and burdens, the school's supply Block VC 10/1/9 as a T-network, the
instruments' earthed returns (`instruments_electric`).

**The 3-D field, tabulated offline** (`engine/ms_tables.py` → `engine/ms_table_data.py`; never at run time; review R-E4b
«W46 must»): with the yoke on, each pair's leakage inductances L_σ1, L_σ2 (the secant matrix at 50 ampere-turns; about
2.5·10⁻⁷ H × N² per winding: within 0.9 % over one coil's partners, 5.4 % over all coils, 562 18 the highest at
2.6·10⁻⁷; a pair's two windings are reciprocal within 0.2 %); with the yoke removed, each pair's secant matrix and each
single coil's inductance (562 15: 0.297 H, 562 14: 74.3 mH) and the laminations' classical eddy loss in that field,
(σd²/12)∫B² dV over the iron, as a resistance across the coil; the magnetising branch always the 1-D model's (review
R-E4b L1). Three grids (5, 3.33, 2.5 mm), one rule for every entry (review R-S4b T1): the first-order limit of the
least-squares line v = a + b·h (the iron's staircase is first order), its step from the finest grid taken as its
uncertainty — 0.8–1.5 % for the leakages, 1.3–1.9 % for the open core, 2.3 % for its eddy form — and the far grid's
floor (0.4 %, growth 1.15 against 1.3) beside each value. The three grids' own «observed orders» (0.07 to 1.97) come
from the staircase's scatter about the line (about 0.05 %), not from the convergence: for two pairs (562 13 : 562 13 and
562 14 : 562 18) seven grids down to 1.25 mm put the limit within 0.05–0.35 % of the three-grid one
(`../../reviews/archive/2026-12-09_internal_EX4-S46/response_checks/t1_*`). Way 8's loaded ratios are given at both
ends of the leakage's band.

**The ring**: one transient from rest through 10 s of charge (the switch on the supply) to the screen's end, TR-BDF2 at
reltol 10⁻⁵, the iron's hysteresis committed per accepted step; the energies from the run's ledger at each frame.
**The series circuit**: the air coil by the engine's AC analysis; the iron by periods continued from the frequency
before, Anderson's mixing of the period map choosing where the next trial period starts (every period shown is a run
that closes by itself within 10⁻³). **The transformer**: started at the supply's voltage peak (no inrush), periods at
reltol 10⁻⁴ with Anderson's mixing, then at 10⁻⁵ until a period closes within 10⁻³; the open core by the AC analysis.

## 3. How we know this is right

| number | check | measured |
|---|---|---|
| the series bench's current, every frequency (air coil) | a nodal solve written by hand with the parts' impedance formulas (`bench.nodal`) | 1e-9 (test), 1e-6 (each point's check) |
| the open-core transformer's U₂/U₁ | the same nodal solve of the supply's T-network, leads, windings, load | 1e-9 / 1e-6 |
| the air and open-core rings' period | the loop's dominant pole −α + jω_d, Z(s) = 0 from the parts' laws by Newton | 2e-4 for Q ≥ 3 (below, the slow modes shift the crossings: an information) |
| every ring's energy | the run's ledger: the energy at the switch = lost + left | ≤ 2e-4 at reltol 1e-5 (`bench.ENERGY_TOL`; the largest in the build about 1e-4) |
| the series circuit's Q (way 4) | the exact half-power band of the closed form (`bench.half_power_band`), not the grid's points | 3.14 |
| the Watch's captions, the iron ways, the transformer's ways | computed without recordings in CI (`tests/test_s46_ci.py`) and against the built atlas | each to its last digit |
| the iron transformer's hysteresis per cycle | V_e · the material's closed-form cycle loss at the period's field extremes | 1e-3 |
| every iron steady state | the shown period closes on itself | ≤ 1e-3 |
| Kirchhoff's laws in every run | Tellegen's balance | ≤ 1e-6 |
| the 3-D leakage | reciprocity of a pair; L_σ ∝ N² for every coil and partner; seven grids for two pairs | 0.2 %; 5 %; within its band |
| the capacitor's charge at the switch | the supply's setting | 1e-3 |
| the 87V's readings | `instruments_electric.Multimeter.read_ac` (the bordered table of Fluke's Calibration Manual Supplement; «no specified accuracy» below 3 % of a range or outside its band) | the engine's tests |

## 4. What stays an idealisation (stated in the drawer)

Lumped elements; the coils' printed values («approx.») taken as exact; their own capacitance not printed (with 10–500
pF a resonance moves by at most ½·C_coil/C, 0.25 % with 0.1 µF); ideal switch contacts. The closed core: LD's loop taken
as quasi-static with H = N·i/l_e and l_e 0.48 m (0.41 and 0.56 m as the sensitivity); minor loops and the
small-amplitude (Rayleigh) loss are the fitted model's prediction (an assumed uniform pinning density below 50 A/m); the
laminations 0.5 mm, 30 µΩ·cm assumed (the eddy loss ×0.5 … ×1.2 over the 0.50 mm grades); the leakage a computed
hypothesis (no measured loaded ratio of the kit found). The open core: isotropic iron with the published curve as the
local law; its hysteresis left out of the circuit (its loss, computed afterwards from the 3-D field's |H|, is shown
beside the copper's: about 0.3 %), and so are the eddy currents of the flux normal to the laminations (0.7–0.8 % of
∫B²: 0.74 % extrapolated, 0.79 % on the finest grid; this component's grids converge worst, 8 % step). The capacitor:
WIMA's typical losses (the sheet's maxima would lower the air ring's Q from 18.2 to 17.2), its series resistance
included (it lowers the free ring's Q from 18.29 to 18.20).

## 5. Tests

`tests/test_s46_bench.py` (fast: the closed forms above, the table's rule; slow, `LFVIZ_S46_SLOW=1`: one 3-D case
recomputed), `tests/test_s46_ci.py` (fast, no recordings: every Watch caption's number, the iron ring's way 7, the
transformer's ways 8 and 11 and way 8 across the leakage's band; about three minutes of one CPU),
`tests/test_s46_screens.py` (the bench and its task sheet; the ways; with a built atlas or `LFVIZ_S46_SLOW=1`: every
point, the ways on the iron and the Lab instruments' readings).

## 6. Sources

LD Didactic: instruction sheet 562 11 and the shop pages of 562 11, 13, 14, 15, 18; WIMA MKS 4 (edition 03.26);
Vishay PR01/PR02/PR03 (28729); PHYWE «Slide resistor» 06110-03; Tektronix TDS1000B/TDS2000B User Manual 071-1817-02
(«Measuring Ring Frequency»: cursors on two successive peaks; the DC and delta-volts accuracies); Fluke 87V Users
Manual and Calibration Manual Supplement; AFG1000 data sheet; the engine's modules and their own sources
(`../../lfphys/README.md`).
