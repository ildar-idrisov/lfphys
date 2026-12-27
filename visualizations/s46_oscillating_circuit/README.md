# s46 — The oscillating circuit, resonance and the transformer

**English** | [Русский](README.ru.md)

A school demonstration and laboratory work (grade 11, the Russian federal programme's «Колебательный контур. Свободные
электромагнитные колебания…», «Формула Томсона», «Вынужденные электромагнитные колебания», «Трансформатор…», the lab
«Исследование переменного тока в цепи из последовательно соединенных конденсатора, катушки и резистора»; AQA 7408
3.7.5). A capacitor rings in a coil without core, on LD Didactic's U-core and with the core's yoke removed; a series
circuit answers a generator's frequency; a demountable transformer feeds a load from the school's supply, and two of
them carry the supply's power over a model line to a lamp, as in LD's own «Overhead line model» (the FRP's «Модель
линии электропередачи»). Everything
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
left open, 100 Ω, 10 Ω, 1 Ω, a short)

A 50 Hz sweep in the periodic steady state: the windings' voltages on the scope, U₁, U₂, I₁, I₂, U₂/U₁ against N₂/N₁,
I₁/I₂, the magnetising current (the core's mmf over N₁), the core's flux density, the losses (copper, hysteresis, eddy
currents) and the efficiency. With the secondary open the drawer also gives the primary's current and U₂/U₁ for the
core's path length 0.41 and 0.56 m (LD does not print it: review R-E4b L1).

### Explore «Power line» (24 points, 5 refused: LD's «Overhead line model» VP3.4.5.8 — directly, or through 1 : 4 (250 : 1000) or 1 : 8 (125 : 1000) up and back down × a resistor of 0, 10, 47 or 100 Ω in each line conductor × the supply at 6 or 8 V)

The set-up is LD Didactic's own (its Lab Doc P3.4.5.8, read 2026-12-12; the owner's choice of 2026-12-12: replace the first variant):
the power supply 521 488 on its AC output at 8 or 6 V; the «long line», each of its two conductors two 100 cm leads (2.5
mm²) with an STE resistor between them (LD's 47 Ω, 577 28; also 10 Ω, 577 20, and 100 Ω, 577 32, as a sweep; 0 Ω: the
leads alone); the bulb 505 11, «2,5 V/0,1 A/0,25 W»; directly, or through LD's coils 562 13 → 562 15 on a U-core with its
yoke at the supply and 562 15 → 562 13 on a second at the lamp, 562 13 used whole (terminals A–E, 250 turns, 1 : 4) or
half (A–M, 125 turns, 1 : 8), 50 cm leads between the parts (LD's set: eight 50 cm, four 100 cm leads). Each core is
the closed core of the «Transformer» screen (the fitted hysteresis, the laminations' eddy currents, the 3-D leakage —
for the 125-turn half, the table's own solves of it). The lamp's filament is sized from LD's rating at an assumed
2500 K (LD prints only the rating; **an assumption**, the engine's precedent for the MN 3.5-0.26), heated by its
current and radiating, so its resistance, temperature and light are the run's. A 50 Hz sweep of two periods in the
periodic steady state; the scope's one probe, CH1, on the lamp: a second probe's reference lead on the supply would
short the line's back conductor through the scope's earthed chassis. The readouts: the lamp's rms voltage, its power
over its rated 0.25 W, its luminous flux and that flux's share of the flux at 2.5 V, the line's voltage at the
station's end, its current and voltage drop, the loss I²R in the line (its resistors and leads, from the run's ledger),
the two transformers' loss (copper, hysteresis, eddy currents), the share of the supply's power delivered to the lamp,
the filament's temperature; the lamp's glass in the schematic shows the filament's colour and visible (380–780 nm)
power at each moment. On a wide screen the bench is drawn above the scope; the line's 14 pF carries at most 0.26 µA and the
lamp the current labelled beside it (on T2's winding or the line's resistors): neither has a current label of its own.

| line, each conductor | supply | U lamp, V | lamp's power / 0.25 W | light, % of the flux at 2.5 V | I line, mA | loss in the line, W | to the lamp / from the supply | a real bulb's life, estimate (2700 … 2300 K) | its life / at the rating (2500 K) |
|---|---|---|---|---|---|---|---|---|---|
| 0 Ω | 6 V | 5.99 / 4.38 / 5.12 | 3.88 / 2.39 / 3.04 | 1617 / 666 / 1051 | 162 / 36.7 / 27.1 | 9.1·10⁻⁴ / 4.7·10⁻⁵ / 2.6·10⁻⁵ | 0.998 / 0.869 / 0.736 | ⚠ melts … 3.1 min / ⚠ 30 s … 2.9 h / ⚠ melts … 22 min | 7.6·10⁻⁶ / 2.9·10⁻⁴ / 4.4·10⁻⁵ |
| 0 Ω | 8 V | burns / 6.10 / burns | burns / 3.98 / burns | burns / 1695 / burns | burns / 44.4 / burns | burns / 6.8·10⁻⁵ / burns | burns / 0.867 / burns | burns / ⚠ melts … 2.6 min / burns | burns / 5.9·10⁻⁶ / burns |
| 10 Ω | 6 V | 3.56 / 4.26 / 5.08 | 1.73 / 2.29 / 3.00 | 347 / 610 / 1025 | 122 / 36.1 / 26.9 | 0.296 / 0.0262 / 0.0145 | 0.593 / 0.835 / 0.725 | ⚠ 6.7 min … 2.2 d / ⚠ 42 s … 4.3 h / ⚠ melts … 25 min | 0.0044 / 4.1·10⁻⁴ / 4.9·10⁻⁵ |
| 10 Ω | 8 V | 5.05 / 5.94 / burns | 2.97 / 3.82 / burns | 1006 / 1581 / burns | 147 / 43.7 / burns | 0.435 / 0.0383 / burns | 0.630 / 0.836 / burns | ⚠ melts … 26 min / ⚠ melts … 3.6 min / burns | 5.3·10⁻⁵ / 7.9·10⁻⁶ / burns |
| 47 Ω | 6 V | 0.842 / 3.83 / 4.92 | 0.185 / 1.94 / 2.86 | 0.72 / 439 / 935 | 54.8 / 34.0 / 26.3 | 0.283 / 0.109 / 0.0651 | 0.140 / 0.721 / 0.686 | 3.0·10⁵ years … > 10⁶ years / ⚠ 2.5 min … 19 h / ⚠ 9 s … 37 min | 7.2·10⁸ / 0.0016 / 7.1·10⁻⁵ |
| 47 Ω | 8 V | 1.34 / 5.39 / burns | 0.380 / 3.29 / burns | 7.5 / 1214 / burns | 70.8 / 41.4 / burns | 0.471 / 0.161 / burns | 0.168 / 0.735 / burns | 33 years … 2.1·10⁵ years / ⚠ melts … 12 min / burns | 3.7·10⁴ / 2.4·10⁻⁵ / burns |
| 100 Ω | 6 V | 0.256 / 3.29 / 4.69 | 0.0294 / 1.53 / 2.66 | 2.2·10⁻⁴ / 266 / 816 | 28.7 / 31.1 / 25.5 | 0.165 / 0.194 / 0.130 | 0.0427 / 0.592 / 0.636 | > 10⁶ years … > 10⁶ years / 17 min … 7.4 d / ⚠ 15 s … 69 min | 8.3·10²³ / 0.013 / 1.3·10⁻⁴ |
| 100 Ω | 8 V | 0.426 / 4.69 / burns | 0.0646 / 2.66 / burns | 0.011 / 815 / burns | 37.9 / 38.2 / burns | 0.287 / 0.292 / burns | 0.0533 / 0.617 / burns | > 10⁶ years … > 10⁶ years / ⚠ 14 s … 69 min / burns | 4.3·10¹⁶ / 1.2·10⁻⁴ / burns |

Each cell: direct / through 1 : 4 (250 : 1000) / through 1 : 8 (125 : 1000); the steady 50 Hz state, rms values and mean powers; «burns»: the filament reaches tungsten's melting point (the point refused with that reason). LD's own set-up: 47 Ω, 8 V (direct, 1 : 4) and 6 V (1 : 8). The life: an order-of-magnitude estimate from tungsten's evaporation (10 % of the filament's diameter lost), from the filament's assumed temperature at its rating of 2700 K (the shorter end) to 2300 K; «⚠»: its shorter end melts or is under 10 minutes, where the screen says that a real bulb may burn out. The ratio to the life at the rating (2500 K): the robust number.

**A real bulb's life** (the owner's choice of 2026-12-13, reviews R-S4d P1 and R-E4c). Most of these set-ups
over-drive the 0.25 W bulb, and a real filament does not survive that for long. The engine estimates the evaporation
life (`Filament.life_bound`): tungsten evaporates in vacuum at the rate of its vapour pressure (Szwarc, Plante and Diamond,
J. Res. NBS 69A, 417 (1965): their Langmuir-method measurements to 3183 K with the 1927 rates of Langmuir and Zwikker),
averaged over the period's temperature samples of the filament; the life ends, by an assumption, when 10 % of the
diameter is gone (5 % halves every life, 20 % doubles it), the temperature held. It is an **order-of-magnitude
estimate**, not a bound either way:
- the over-driven filament runs above 3183 K, where the rate is extrapolated and uncertain by about ×0.9–1.8 (the
  1927 rates and CRC's equation lie 1.36–1.45 × above the line there: the line gives the long end);
- a uniformly thinning wire across a fixed voltage cools and lives about 1.4–1.5 × longer, behind a resistance or at a
  fixed current it heats and lives shorter;
- coiling and a gas fill would lengthen a real lamp's life; hot spots, the 100 Hz thermal cycling and recrystallisation
  shorten it; the filament is taken as straight and in vacuum.

**The assumed temperature at the rating dominates** (review R-E4c P1): LD prints no life for 505 11, so the filament is
sized at an assumed 2500 K, and over the stated 2300–2700 K the life of an over-driven point moves by a factor of about
160 (at the rating: about 17 000 h, 439 h, 19 h). The screen therefore gives the life as a range: the shorter end at
2700 K, the longer at 2300 K (both by the second method's periodic state of a filament sized at that temperature),
2500 K from the run itself; at 2700 K seven of the shown set-ups melt. Its **ratio to the life at the rating** moves
only a few times (2–4 on this screen's over-driven points) and is the robust number: the table's last column. For scale
only: RS's 2.5 V 0.3 A E10 lamp is rated 15 h (another lamp, three times the current). When the range's shorter end
melts or lasts under **10 minutes**, a demonstration's length (marked «⚠»: 14 of the 19 shown points), the screen says
that a real bulb may burn out, with the range; the lamp is still drawn glowing, brighter than at its rating (its glow
beyond the glass grows with the visible power's ratio), and only the melting point refuses a set-up.

**LD's three observations, reproduced** (LD's 47 Ω in each conductor):
- «If the lamp is connected to a “long line” without “high-voltage transformation”, it only glows dimly»: at 8 V the
  2.5 V lamp gets 1.34 V, 0.38 of its rated power, 7.5 % of its flux at 2.5 V; the line takes 0.47 W against the
  lamp's 0.095 W.
- «The lamp glows brightly» (through 250 : 1000 at 8 V): 5.39 V, 3.3 times its rated power (the filament at 3300 K,
  marked by the check «the lamp's voltage against its rating»); the line takes 0.16 W.
- «Even at just 6 V, the lamp glows just as brightly as before at 8 V» (through 125 : 1000): 4.92 V, 2.9 times its
  rated power (9 % less voltage than through 1 : 4 at 8 V).
- «Note: At 8 V, the lamp may burn out»: through 1 : 8 at 8 V the filament's quasi-static mean would be about 3570 K,
  and its 100 Hz ripple carries it to tungsten's melting point (3695 K) 5.5 ms after the start. The point is refused
  with that reason before any run, by the second method (the filament's own equations on the network's Thevenin
  equivalent, `bench.ripple_closed_form`); the run's own burn-out event, a second guard, fires in its first period too.
  So are the other three 1 : 8 points at 8 V (5.1–6.2 ms) and the direct line with no resistor at 8 V (the whole 8 V
  on the 2.5 V lamp: its quasi-static mean already passes the melting point). Both methods start from the quasi-static
  mean, as a supply turned up to its setting («set it to 8 V»). A cold lamp switched on at the voltage's zero crossing
  would also melt through 1 : 4 at 0 Ω and 8 V (8.9 ms; below): that shown point peaks at 3684 K in the run, 11 K under
  the melting point (3682 K by the second method).

**An open question** (review R-S4d P3). The model gives LD's own «bright» step, 1 : 4 at 8 V with 47 Ω, a life from
melting at once (2700 K assumed) to 12 minutes (2300 K), 38 s at 2500 K, and the 1 : 8 step at 6 V 9 s to 37 minutes.
LD's procedure gives no warning for the 1 : 4 step: its note «Note: At 8 V, the lamp may burn out.» follows the 1 : 8
step's «set it to 6 V» (checked in the saved Lab Doc). So either LD's bulb is consumed within minutes in that step, or the
model overestimates the lamp's voltage or temperature there: the supply's real output (taken as ideal), the computed
leakage, the filament's real temperature at its rating. One measurement of the lamp's voltage in LD's 1 : 4 set-up at
8 V would settle it.

What it shows: directly, the line's resistance takes the voltage (at 47 Ω in each conductor the line has 94 Ω against
the lamp's 19 Ω). Through the transformers the line carries a quarter (1 : 4) or an eighth (1 : 8) of the current, so
its loss is about a sixteenth or a sixty-fourth at the same lamp current, and the transformers give the lamp more with
every resistor from 10 Ω on (at 10 Ω and 6 V: 4.26 and 5.08 against 3.56 V directly); with no resistor at all, the
direct line gives the 2.5 V lamp nearly the supply's whole voltage (5.99 V at 6 V) and wins. The
transformers are not ideal: through ideal ones the lamp would get more (the information checks give each set-up's
ideal, resistance-and-leakage and magnetising-branch values); the 3-D leakage of the 1000-turn windings (79 Ω each at
50 Hz) and the cores' magnetising current take a part. **The numbers through the transformers rest on the leakage from
the 3-D field, a computed hypothesis** (no measured loaded ratio of the kit was found; its numerical band ±1.5 %).

**Replaced** (2026-12-12): the first version of this screen (step W46b, review R-S4c) put 12 V 5 W lamps (one or two) on
the school's Block VC 10/1/9 behind PHYWE rheostats in one line conductor, with no resistor in the other: there the
transformers lost to the direct line on a short line (at 0 Ω 6.38 against 10.28 V) and won from 47 Ω on (at 47 Ω 5.90
against 2.46 V). That is not LD's experiment [weakens: the design's «through the transformers most of it» rested on
it], and its scope's two probes put a ground loop around the back conductor that LD's set-up does not have; review
R-S4c P3 found LD's own version, which the owner chose.

### Lab work: a bench in four parts, nothing judged

1. **Alternating current in a series RLC circuit** (the FRP lab; an axis over 15 frequencies from 200 Hz: to 2 kHz with
   1 µF, inside the 87V's AC amperes' band; to 3 kHz with 0.1 µF, whose resonance at 2.65 kHz lies beyond it — way 6;
   0.1 or 1 µF × 10 or 47 Ω × the voltmeter across R, the coil, C, all three, or R and the coil × CH2's reference clip at
   the generator's return or at the coil's far end: 40 points). Instruments: the generator's setting, an 87V on AC volts,
   an 87V on AC amperes (mA input, in series), the scope's Pk-Pk of CH1 and CH2.
2. **The period of free oscillations** (an axis over the ring's peaks: the scope's cursors on peak n and n + 1, as the
   TDS2000B manual's «Measuring Ring Frequency», and on peak n and n + 5 for Δt over five periods; 0.1 … 10 µF × no
   core or the closed core × 2 or 10 V: 28 points).
3. **A transformer's ratio** (AQA 3.7.5.6; the yoke on; primary × secondary × left open, 100, 10, 1 Ω × the primary's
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
**The power line** (LD's VP3.4.5.8): the supply 521 488 as an ideal 50 Hz source at its setting (its instruction sheet
prints no output impedance or regulation: an isolating transformer of 60 VA sags a few per cent at its full 3 A, here
0.03–0.2 A flow, so well under 1 % of the lamp's voltage; its unloaded output may lie above the dial's value, which would
raise the lamp's voltage in proportion). The run starts at the source's peak with the filament at the temperature of the
quasi-static closed form (below; only a start); periods at reltol 10⁻⁴ with Anderson's mixing of every unknown, then at
10⁻⁵ with the secant on the filament's temperature alone (the cores' hysteresis makes the period map rough at the tight
tolerance) until the period closes within 10⁻³ and the filament's distance from its steady temperature at the period's
start — the change over the period d over 1 − q, q the change's decay from one period to the next measured from the last
two periods (never below its bound for a filament held at its voltage; review R-S4c N1) — is below 10⁻⁵ of it. The
screen's frames start from the period's end sample (review R-S4c N4). A set-up whose filament reaches tungsten's melting
point — by the closed form's steady temperature, or in the run (the filament's own `burnt` event) — is refused with that
reason. The step-down transformer's leakage is the step-up pair's with the windings exchanged (the 3-D table's own
exchanged pairs agree within 0.1 %); 562 13's A–M half is the inner half of its layers (wound from the former outward;
LD does not say), its leakage from 8 new 3-D solves of the pair (0.31 CPU-h: 4.04 mH ± 0.8 %, the outer half 3.90 mH),
its resistance half of the printed 0.6 Ω (an assumption; its shorter turns would give 0.27 Ω). The engine needs two
things the bench does not show: a capacitance where two windings are in series (an index-2 structure otherwise) — the
line's own, about 14 pF between its conductors (πε₀l/acosh(D/d), laid 5 cm apart: assumed; at 50 Hz below 10⁻⁵ of the
line's current: up to 7·10⁻⁶ through 1 : 8, where the line runs at 43 V) — and, for the line and the supply's loop, which float, a reference: 1 kΩ from each to the scope's
earthed chassis (one connection per circuit: no loop, no current; 10¹², 10⁹ and 10⁶ Ω left a period's restart
singular beside LD's 5 mΩ leads).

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
| the direct power line's lamp voltage, every point | a nodal solve by hand (the ideal source, the leads, the line's resistors and capacitance, the probe, the scope's ground lead) with the lamp at its filament's quasi-static balance U²/R(T) = P_rad(T) (`bench.line_closed_form`) | ≤ 2e-3 (`bench.LINE_CF_TOL`; measured ≤ 1.6e-3: the filament's ripple, which the closed form leaves out) |
| every power line point: the lamp's voltage, the filament's mean temperature and its peak | the network as a Thevenin equivalent at 50 Hz driving the filament's own equations, integrated by SciPy's Radau method to their periodic state (`bench.ripple_closed_form`) | three checks of every point (`bench.LINE_RIPPLE_TOL`): directly within 1e-4 each (measured ≤ 3.2e-5 U, ≤ 8e-6 T and peak); through the transformers within 3e-3 U, 1e-3 T, 2e-3 peak (measured ≤ 1.73e-3, 1.9 K, 4.4 K: the magnetising currents' harmonics, which the equivalent leaves out); the peak check also states the margin to the melting point |
| the transformed line's lamp voltage, every point | four second methods: ideal transformers; with the windings' resistance and 3-D leakage; with each core's magnetising branch (the fitted loop's amplitude permeability and loss at its own flux, `bench.core_branch`), the filament at its steady mean; and that network as a Thevenin equivalent at 50 Hz driving the filament's own equations, integrated by SciPy's Radau method to their periodic state (`bench.ripple_closed_form`) | the last a check of every point (the row below); the third within 1.9 % (the over-driven 0.25 W filament ripples by up to ±240 K, which moves the rms through the leakage reactance); the first two above the run (information) |
| the filament's life estimate, every point | the same estimate from the second method's periodic state (a check); the empirical law life ∝ V⁻ⁿ, n = 12–16 (information: an order of magnitude) | within 2e-3 directly, 5e-2 through the transformers (measured ≤ 8e-4, 2.7e-2: the run's peaks a few kelvin hotter, the life exponential in the temperature); near the rating n ≈ 15 (engine test) |
| the burn-out refusals | the quasi-static closed form's mean, then the filament's own equations on the network's Thevenin equivalent (`bench.ripple_closed_form`: the melting point at a ripple's peak), both before any run; the run's own burn-out event a second guard (it stops the run in the period it fires) | 5 of 24 points: one by the closed form, four more by the ripple's method; the run's own event on the previous build: the same four |
| the filament's steady state | the change over the period over 1 − q, q measured from the last two periods; for the coolest filaments the run's mean temperature against the filament's own periodic state by SciPy (`bench.ripple_closed_form`, test) | ≤ 1e-5; ≤ 2e-5 |
| `core_branch` | a sweep of the fitted material to the loop's tip | 1e-6 |
| the 87V's readings | `instruments_electric.Multimeter.read_ac` (the bordered table of Fluke's Calibration Manual Supplement; «no specified accuracy» below 3 % of a range or outside its band) | the engine's tests |

**What the «Power line» second methods cannot see** (review R-S4d T4). They are independent of the run in the solver
(the engine's circuit integration and steady-state search against hand-written phasor networks and SciPy's Radau on
the filament's two equations) and in the cores (the time-domain hysteretic core against a fundamental-frequency
permeability and loss). They share everything else, so an error there would be common to both and hidden: the
filament's laws and its size from the assumed 2500 K (resistance, radiation, heat capacity, mass), every input (the
leads, the line's capacitance, the coils' resistance, the 3-D leakage and its exchange for the step-down transformer,
the core's material), each transformer's topology (two leakages, one magnetising branch), the ideal supply, and the
start at the quasi-static mean. The light readouts (`Filament.light`) are re-derived by nothing. They verify the circuit
solver and the steady-state method, not the model's inputs.

## 4. What stays an idealisation (stated in the drawer)

Lumped elements; the coils' printed values («approx.») taken as exact; their own capacitance not printed (with 10–500
pF a resonance moves by at most ½·C_coil/C, 0.25 % with 0.1 µF); ideal switch contacts. The closed core: LD's loop taken
as quasi-static with H = N·i/l_e and l_e 0.48 m (0.41 and 0.56 m as the sensitivity); minor loops and the
small-amplitude (Rayleigh) loss are the fitted model's prediction (an assumed uniform pinning density below 50 A/m); the
laminations 0.5 mm, 30 µΩ·cm assumed (the eddy loss ×0.5 … ×1.2 over the 0.50 mm grades); the leakage a computed
hypothesis (no measured loaded ratio of the kit found): on the «Power line» screen it sets part of what the
transformers cost. The lamp LD 505 11 (2.5 V, 0.1 A, 0.25 W): a straight tungsten filament in vacuum sized from LD's
rating at an **assumed operating temperature of 2500 K** (LD prints only the rating; the engine's precedent, the MN
3.5-0.26); no heat to its leads. With 2300 or 2700 K assumed instead, at LD's 47 Ω the lamp's voltage changes by under
0.4 % (directly at 8 V, through 1 : 8 at 6 V, through 1 : 4 at 8 V with 2300 K) and the filament's temperature by
160–260 K. **Which set-ups burn out is a consequence of the 2500 K assumption** (the second method on every point,
review R-S4d P2):
- with 2700 K, more set-ups burn out: LD's own 1 : 4 at 47 Ω and 8 V; 1 : 4 at 0 and 10 Ω and 8 V; 1 : 8 at 0 and 10 Ω
  and 6 V; directly 0 Ω at 6 V and 10 Ω at 8 V. LD's 1 : 8 at 47 Ω and 6 V then peaks 18 K under the melting point;
- with 2300 K, none of the four 1 : 8 set-ups at 8 V burns out (their peaks 180–300 K under it);
- the supply at 3 % above its setting (its unloaded output may lie above the dial, see below) burns 1 : 4 at 0 Ω and 8 V
  and directly 0 Ω at 6 V too, and leaves 1 : 4 at 10 Ω and 8 V 2 K under; 3 % below spares 1 : 8 at 100 Ω and 8 V;
- the start: the bench and the second method start as a supply turned up to its setting. Switched on cold at the
  voltage's zero crossing, the lamp through 1 : 4 at 0 Ω and 8 V melts after 8.9 ms (the cores' inrush and the cold
  filament's low resistance); switched on at the voltage's peak it survives at 3684 K (review R-S4d's run of the world's
  own circuit from rest; the second method from a cold filament gives 8.8 ms). A measured cold resistance of
one 505 11 bulb would fix the operating temperature (`Filament.operating_temperature`): open, `../../STATUS.md` V56.
**The filament's total emittance is Cezairliyan and McClure's law, measured from 2300 to 3400 K, extrapolated
outside** (`../../STATUS.md` V55 (u)): below, directly at 47 and 100 Ω (1000–2000 K), it is about three times
tungsten's measured value at 1000 K, so the lamp's voltage and light come out low — with the measured value at 1000 K
joined linearly to the law at 2300 K (an illustration, by the closed forms) the lamp's voltage there would rise by 4–29
% (LD's direct set-up at 8 V: +3.6 %); above, the over-driven lamp: its mean up to 3450 K, its 100 Hz peaks up to 3680 K (tungsten melts at 3695 K), and the burnt-out set-ups more. The
supply 521 488 an ideal source (above). The line's 14 pF (its conductors assumed 5 cm apart), the floating circuits'
1 kΩ references; the line's resistors at their marked values (±5 %). The open core: isotropic iron with the published curve as the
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
point, the ways on the iron and the Lab instruments' readings), `tests/test_s46_line.py` («Power line», LD's set-up: the lamp sized from LD's rating, the line's capacitance and
leads by hand, the exchanged and the tapped leakage, `core_branch` by a sweep, the ideal transformers' closed form by
hand, the burnt-out set-ups refused (by the closed form; through 1 : 8 at 8 V by the ripple's second method before any
run; exactly these five, every other point's peak at least 10 K under the melting point by that method; the 14 points
whose life range's shorter end (2700 K) melts or is under 10 minutes pinned the same way; the life readouts as the
engine's estimates of the run's own samples and of the second method's at 2300 and 2700 K), the seven direct points against their closed form and LD's first observation, and a point independent of what
ran before it in the process and equal in a fresh process (a few minutes of one CPU); with a built atlas or `LFVIZ_S46_SLOW=1` the sixteen transformed set-ups against the four
second methods (or refused) and LD's second and third observations).

## 6. Sources

LD Didactic: instruction sheet 562 11 and the shop pages of 562 11, 13, 14, 15, 18; WIMA MKS 4 (edition 03.26);
Vishay PR01/PR02/PR03 (28729); PHYWE «Slide resistor» 06110-03; LD's «Overhead line model» VP3.4.5.8 (its shop page
and Lab Doc P3.4.5.8) and the shop pages of its parts: the bulbs 505 11, the resistors 577 20, 577 28, 577 32, the
leads 501 28 and 501 33, the power supply 521 488 and its instruction sheet (all read on 2026-12-12; every quotation
of them re-checked word for word on 2026-12-13 against the copies saved then, since LD's shop could not be fetched
again that day: its certificate had expired; the copies' sha256 are in the review R-S4d's response); Tektronix TDS1000B/TDS2000B User Manual 071-1817-02
(«Measuring Ring Frequency»: cursors on two successive peaks; the DC and delta-volts accuracies); Fluke 87V Users
Manual and Calibration Manual Supplement; AFG1000 data sheet; the engine's modules and their own sources
(`../../lfphys/README.md`).
