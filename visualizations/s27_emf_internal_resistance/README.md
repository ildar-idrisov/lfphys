# s27 — EMF and internal resistance of a cell

**English** | [Русский](README.ru.md)

A school demonstration and laboratory work (grade 10, the Russian federal programme's «Электродвижущая сила и
внутреннее сопротивление источника тока. Закон Ома для полной (замкнутой) электрической цепи. Короткое замыкание.», its
demonstration «Прямое измерение электродвижущей силы. Короткое замыкание гальванического элемента и оценка внутреннего
сопротивления.» and its lab «Измерение электродвижущей силы источника тока и его внутреннего сопротивления»; AQA 7408
3.5.1, «Required practical 6: Investigation of the emf and internal resistance of electric cells and batteries by
measuring the variation of the terminal pd of the cell with current in it.»). A real AA cell — an Energizer E91, fresh
or half discharged — the same cell with a 4.7 Ω resistor in series (an artificial cell, as the Institute of Physics'
Episode 121 suggests: «'cells' with artificially high internal resistance»), or a laboratory supply drives a rheostat
through a switch and an ammeter, with a voltmeter on the source. Everything shown is computed in the run: Kirchhoff's
laws for the bench's real parts, the cell as its maker's measured behaviour (an EMF that falls with the charge drawn,
an ohmic resistance and a polarisation that grows over milliseconds, a third of a second and hours), the meters in the
circuit and their displays as they show them. There are no law parameters.

Design: `../../lfphys/sources/explore_EX4_2026-12-07_design.md` §1, §2.2, §4, §4.3, §5–§7 (step W27), with the corrections
of the review R-E4a (`../../reviews/archive/2026-12-07_internal_EX4-devices/RESPONSE.md`: the cell's refitted E(0), its
DC operating point, «For the worlds»). The owner chose the cell on 2026-12-07 (`../../AGENTS.md` §1: «по всем
вопросам - ок» on the design's question 4: the E91, fresh and half discharged, plus the E91 with 4.7 Ω).

## 1. The screens

The clock is the time since the switch closed. Explore and Lab work are axis screens over it (`../RULES.md` §10, «Frames
that are positions»): 17 computed moments, 0 (the switch still open: the voltmeter reads the source's open-circuit
voltage) and 1, 2, 5 ms … 20, 50 s, 60 s; the slider stops only at them. Beside the bench a plot draws the run's own
samples of the voltage at the source's terminals and of the current against the time since the switch last changed, on
a logarithmic axis from 1 ms to 60 s, up to the moment shown, with the voltage read before the closing (E) as a level.

### Watch (`story`, 23.8 s)

The fresh E91 at 21 °C on 1 Ω of the rheostat (the voltmeter across the cell, the ammeter's A input), the switch
opened again after 20 s, then the lab supply on the same 1 Ω and shorted through the ammeter. Played at ×1/100 for the
first 20 ms, ×1/4 to 1 s, ×5 to 20 s, ×1/4 through the opening and ×5 after; each supply world 0.6 s of the bench at
×1/5, so that the meters have settled ([error in earlier], review R-S4a W1: 0.15 s, and the last frame showed 0.31 V
and 2.72 A still moving towards the caption's 0.193 V and 3 A). The captions' numbers are the run's
(`tests/test_s27_screens.py` computes them again): before the closing 1.614 V; 1 µs after it 1.498 V at 1.41 A (the
cell's ohmic 0.083 Ω takes the difference at once; the meters' displays follow in about 0.1 s); 1.371 V after 1 s
(the cell now acts as 0.19 Ω); 1.358 V after 20 s; the switch opens and the voltage jumps back by the ohmic part and
recovers to 1.599 V 1 s later — not the 1.614 V of the rested cell (the charge drawn has lowered E, and the slow
polarisation, 2.7 h, has not relaxed). The supply: 1.499 V on 1 Ω (its output resistance 0.72 mΩ), and shorted through
the ammeter it sits at its 3 A current limit with 0.193 V at its terminals.

### Explore «A complete circuit» (112 points: source × load × the cell's temperature)

Sources: the E91 fresh, half discharged (half the charge of the maker's 50 mA discharge, 1.358 A·h, drawn, then rested),
the fresh E91 with 4.7 Ω, the supply at 1.5 V. Loads: the rheostat at 20, 10, 5, 2, 1, 0.5 Ω, or none (the ammeter
alone shorts the source). The cell's temperature −20, 0, 21, 40 °C (bulletin fig. 2's range; the supply does not depend
on it, so its four temperatures are the same run). The voltmeter across the source and the A input. Readouts: the time,
U at the terminals, I, E (the voltage before the closing), E − U, (E − U)/I, the power in the load, and inside the cell
its ohmic drop R0·I, its polarisation (the three branches' voltages) and its EMF at the charge drawn so far, and the
charge drawn (mA·h): E − U is the sum of the three, which the screen shows growing at their own speeds.

### Lab work: a bench in two parts, nothing judged

**Part 1 «EMF and internal resistance from U(I)»** (FRP grade 10 lab; AQA RP 6; 84 points): load {20, 10, 5, 2, 1,
0.5 Ω, the short} × the voltmeter {across the source, across the source and the ammeter} × the ammeter's input {A, mA} ×
the source {the fresh E91, the E91 with 4.7 Ω, the supply}, at 21 °C, each read at the moment the student chooses.
Instruments: the ammeter and the voltmeter (Fluke 87V, the manual's DC accuracy as each reading's error), the clock.
Columns I, U, t, P = U·I; the plot U against I with a line fit (P against I takes a parabola, its vertex the largest
power). «Computed for this bench»: the slope −r of the
fresh cell at 1 s (−0.1886 Ω, the closed form of its fitted network; the bench's true U(I) at 1 s over the six loads has
−0.1896 Ω, since the heavier loads have drawn more charge by then: «the slope −r of that moment» holds within about
1 % — [error in earlier], review R-S4a P4: it was said exactly), its intercept E (1.6145 V), the artificial cell's slope
(−4.889 Ω), and the engine's own line over the fresh cell's readings at 1 s.

**Part 2 «The short circuit»** (FRP demonstration; 6 points): the source × the ammeter's input, the ammeter alone in the
loop, the voltmeter on the terminals. Instruments: the voltmeter read before the switch closed (E), the ammeter, the
voltmeter, the clock; columns E, I, U, t, r = E/I and r = (E − U)/I. The artificial cell is its default (its short,
0.33 A, reads on both inputs; the real cell's 6 A and the supply's 3 A read «OL» on the mA input, way 5).

**The ways** (each computed by the world and asserted in `tests/test_s27_screens.py`; the design's estimates had taken r
as the bulletin's example 0.214 Ω and left out the leads):

| # | way | outcome on the bench |
|---|---|---|
| 1 | voltmeter across the cell, A input, readings 1 s after each closing | the line gives E = 1.6145 ± 0.0012 V and r = 0.1886 ± 0.0012 Ω, the fitted cell's E(0) and r(1 s) |
| 2 | voltmeter across the cell and the ammeter | slope −0.236 Ω: the ammeter's 0.03 Ω and the first lead's 0.017 Ω added (+25 %); with the mA input −2.004 Ω (+963 %), and at 0.5 Ω its display reads OL (0.64 A): no row |
| 3 | readings taken late (60 s) | slope −0.238 Ω (+26 %): the polarisation has grown and the charge drawn has lowered E, most on the heavy loads; the intercept 1.621 ± 0.004 V is not below E (the design's guess): U(I) bends |
| 4 | r = E/I with the short through the A input, at 1 s | 6.33 A, r 0.255 Ω (+35 %): the ammeter and the leads are in the loop; the current falls while it is read (5.6 A at 60 s); the voltmeter still on the terminals gives (E − U)/I = 0.190 Ω |
| 5 | the same through the mA input | the display reads OL (0.80 A through 1.8 Ω): no row; the 0.44 A fuse does not clear (0.80 A is below its curve's 1.235 A) |
| 6 | the lab supply as «the source» | a flat line (0.72 mΩ, inside the meters' errors); shorted, its 3 A limit: E/I = 0.5 Ω is the setting over the current limit, not a resistance of anything in the loop (the loop has 0.064 Ω) — [error in earlier] (review R-S4a P2): «the loop's» |
| 7 | a cold cell (Explore, −20 °C) | (E − U)/I at 1 s on 1 Ω 0.56 Ω, three times its 0.19 Ω at 21 °C |
| 8 | P(R) | the artificial cell's largest power at 5 Ω (0.13 W; its r + 4.7 Ω + the ammeter and the leads ≈ 4.95 Ω); the fresh cell's would be at about 0.25 Ω, below the rheostat's 0.5 Ω |
| 9 | readings 10 ms after the closing | the displays have not followed (the ammeter 0.024 A where 0.159 A flows on 10 Ω); both lag alike, so the line still has a slope, −0.10 Ω, an earlier r blurred by the lag |
| 10 | the A input on the artificial cell's 0.08–0.3 A | ±4 mA per reading (its 6 A range); the mA input reads them to ±0.5 mA and its slope is known five times better (±0.019 against ±0.103 Ω) |
| 11 | the rheostat's lowest settings | on 1 Ω and 0.5 Ω the current passes PHYWE's safety note (0.95 A), on 0.5 Ω its 2.2 A rating (up to 2.59 A from the fresh cell, 2.65 A from the supply): events at the closing, and on the fresh cell at 21 °C back below 2.2 A after 0.36 s; the 0.5–1 Ω of winding in the loop then takes up to 3.5 W (review R-S4a P3) |

The task sheet (`worksheet.html?demo=s27_emf_internal_resistance`) has the programme's lab and demonstration, the bench,
one suggested procedure and what to record; the teacher's variants preselect a part's set-up: «Grade 10: the EMF and the
internal resistance», «Grade 10: the artificial cell», «Grade 10: the short circuit».

## 2. What is computed, and how

**The bench** (`engine/bench.py`): the source between p and ground; the switch with an ideal contact on the first copper
lead (0.5 m of 0.5 mm², 17.24 mΩ at 20 °C); the ammeter (a Fluke 87V: the A input's 0.03 Ω burden behind its 11 A fuse
or the mA input's 1.8 Ω behind its 0.44 A fuse, each fuse cleared along its maker's curve); the PHYWE slide rheostat
06112-03 (33 Ω, 2.2 A) between its end and its slider, or none; the second lead; the voltmeter (10 MΩ) across the
source or across the source and the ammeter. The engine's network solver (`lfphys.theories.approx.circuits`, TR-BDF2
with error control at a relative tolerance of 10⁻⁷) runs from 1 ms before the closing, from its DC operating point with
the switch open (for the cell the rested cell), lands on every moment shown and on 1 µs, 1 ms and 1 s, and runs to 60 s.
[error in earlier] (review R-S4a D4): the engine refused the DC point of the artificial cell with the voltmeter across
the source and the ammeter (one node carried only a rounding current), and the world started from rest instead; the
engine's balance test now has a per-node floor at its current tolerance (10⁻¹⁵ A), the DC start runs everywhere and
gives the same run as the start from rest to the last bit (`tests/test_s27_bench.py`). A current below that tolerance is
sent to the view as 0 ([error in earlier], R-S4a V1: the resistor's 2.4·10⁻¹⁷ A with the switch open made the
schematic say the drawing did not match).

**The cell** (`lfphys.theories.models.cell`, step E-Cell and review R-E4a): between its terminals
U = E(Q) − R0·i − v₁ − v₂ − v₃, C_k dv_k/dt = i − v_k/R_k, dQ/dt = i: the open-circuit voltage a function of the charge
drawn (E(0) = 1.6145 V fresh, 1.3493 V half discharged), R0 = 0.083 Ω, three polarisation branches of 6.5 ms, 0.32 s and
2.7 h at 21 °C, the resistances scaled with the charge drawn by the handbook's 1 s resistance through a discharge and with
the temperature by the bulletin's fig. 2 (the slow branch by Arrhenius' law fitted to the cold discharges), all fitted to
Energizer's published curves with the residuals the module states. Its DC operating point and this world's start are the
rested cell: a cell connected at t = 0.

**The supply** (`instruments_electric.LabSupply`): the E3610A on its 8 V range at 1.5 V, its output resistance bounded by
its load regulation ((0.01 % + 2 mV)/3 A = 0.72 mΩ), its 3 A current limit a constant-current crossover.

**What the meters show** (`instruments_electric.MeterPart`, `Display`, `Multimeter.read_dc`): each display follows its
input with one pole (80 % of a step in 100 ms), reads on the smallest range that holds it in 6000 counts (the mA input up
to 600.0 mA, then «OL»), with the manual's DC accuracy as the reading's error: ±(0.05 % + 1 count) for volts, ±(0.2 % + 2
or 4 counts) for amperes. A reading «OL» is a null with its reason: Lab work's «Measure» refuses that row and says why.

## 3. How we know this is right

Every point carries its checks (the drawer «How we know this is right»):

* **the solver's consistency**: Tellegen's sum (Kirchhoff's current law weighted by the node voltages) ≤ 10⁻⁹ of the
  run's largest power, and the energy ledger — the chemical energy the cell gave (∫E dQ), against the heat of every
  part's own law and the change of the stored energy — within 3·10⁻⁶ (measured ≤ 10⁻⁶ on the heaviest set-ups);
* **a second method at 1 µs and at 1 s**: the source's current against the cell as its linear network about its rested
  state (E(Q₀) + E′(Q₀)·q, R0 and the branches frozen at the start's charge) on the bench's resistances reduced by a nodal
  solve written here, solved exactly by the matrix exponential (`Bench.linear_state`): within 10⁻⁸ at 1 µs, and at 1 s
  within twice the largest relative change of the cell's resistances with the charge drawn by then (the term the
  second method freezes; 10⁻⁵ to 10⁻³); the supply against its closed form or its limit;
* **values for comparison** (marked as values, not checks): the cell's (E − U)/I for a current step at 1 ms, 100 ms (the
  bulletin's «total effective resistance»), 1 s and 60 s with its time constants; the rheostat's largest current against
  its rating (and the events when it passes the rating and the safety note); the cell's largest current against its published 2 A; −20 °C against the E91 sheet's operating range; on
  the fresh cell and 10 Ω, U at 1 s (1.585 V) against the handbook's «about 1.5 volts».

The tests (`tests/`, §5) repeat these against independent computations: the bench's resistances by the series–parallel
formula, the run against the linear network at four moments on nine set-ups, the review's own 10 Ω numbers on a loop of
the cell and a resistor alone, the supply's regulation and limit, the rested start, the meters' accuracy and response,
and every way of §1 on the atlas.

## 4. What stays an idealisation (stated in the drawer)

* Lumped elements (Kirchhoff's laws; the bench is about 1 m across); the leads at 20 °C; the switch's contact ideal (no
  bounce, no contact resistance); the cell holder's contact resistance not modelled (no data).
* **The cell is a fitted equivalent circuit of a typical E91**, not electrochemistry and not a particular cell: linear in
  the current (above the published 2 A — the short through the A input, 6–11 A — a linear extrapolation, marked by the
  event «beyond the published data»); between 0.03 s and an hour it rests on the 0.32 s branch, whose time constant the
  published trace fixes only to 28 %: a hypothesis there; its open-circuit voltage's temperature dependence (none
  published) not modelled; the half-discharged cell rested until every polarisation has relaxed. The fit's residuals:
  8 to 46 mV rms at 21 °C and about 70 mV rms at 0 and −20 °C (maxima 0.12 and 0.14 V), the temperatures Explore offers
  ([error in earlier], review R-S4a P6: the drawer gave «8 to 46 mV» alone).
* **The cell's own warming is not modelled.** Shorted through the A input it dissipates about 400 J inside itself in
  60 s (397 J from the run's ledger); with no heat leaving it an AA (about 23 g and 1 J/(g·K): estimates, not sheet
  values) would warm by up to about 17 K, and at 38 °C the bulletin's fig. 2 puts its fast resistances at 0.73 of
  theirs: the fall of the short's current over a minute (way 4) is an upper bound (review R-S4a P5).
* **The maker's documents disagree, and the model keeps the E91's own figures**: Energizer's handbook says a fresh
  battery «will typically test at about 1.5 volts CCV» on about 10 Ω after one to two seconds — the model reads 1.585 V
  at 1 s, as the same handbook's curves do (1.581–1.593 V); its resistance at 1 s, 0.189 Ω, is 45 % above the handbook's
  «1 Sec Ri» (0.130 Ω), while the bulletin gives the E91 0.137 Ω already at 100 ms (a resistance that only grows with
  time cannot meet both). The fresh cell's first minutes rest on the refitted E(0) (fig. 12 at 0.39 h is still 36 mV
  off).
* The meters' displays: one pole; their four updates a second not modelled; the mA input's fuse does not clear below
  1.235 A, where its maker's curve ends (an assumption; no current of this bench reaches it); the voltmeter's < 100 pF
  left out (with at most about 20 Ω of the bench across it its time constant is below 2 ns, far below the first moment
  shown, 1 ms).
* The rheostat: a continuous slider at its marked 33 Ω, no contact resistance, no self-heating — on the lowest
  settings its current passes its rating and PHYWE's safety note (way 11, marked by events) and the 1.5–3 % of the
  winding in the loop takes up to 3.5 W; its heating would change constantan's resistance by at most 0.8 % per 100 K
  (−80 … +40 ppm/K) ([weakens], review R-S4a P3); the artificial cell's PR02 a ±5 % part (4.7 Ω is an E24 value) at
  its marked value (the sheet allows ±5 % and ±250 ppm/K); the supply's output resistance a bound, its current
  limit an instant crossover.
* −20 °C lies below the E91 sheet's «Operating Temp: -18°C to 55°C»; the fitted model reaches −20 °C (the handbook's cold
  discharge).

## 5. Tests

`tests/test_s27_bench.py` (seconds): the bench's resistances by hand; the run against the linear network (nine
set-ups, four moments); the fresh cell's reviewed numbers on 10 Ω; the rested start; the supply; the meters; the
solver's balances on the heaviest set-ups; the moments; the display's pole. `tests/test_s27_screens.py` (about a minute
without a build): the bench is a bench with a task sheet; the default paths read inside the meters' specification; every
grid point's checks (a sample, or every point with a built atlas or `LFVIZ_S27_SLOW=1`); the ten ways; the captions.

```
docker run --rm -e LFPHYS_NO_GPU=1 -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys \
  -v "$PWD":/lf -w /lf/visualizations lfphys-viz python3 -m pytest -q s27_emf_internal_resistance/tests
```

## 6. Sources

The cell: Energizer «Battery Internal Resistance» (technical bulletin v1.1.0, 2005), «Alkaline Manganese Dioxide
Handbook and Application Manual» (2018) and the E91 data sheet (form EBC-1102Q), as `lfphys.theories.models.cell` quotes
and fits them (`../../lfphys/sources/explore_EX4_2026-12-07/ecell_*`). The meters, their fuses and the supply: Fluke's
87V manuals, Bussmann's DMM-B sheet, Agilent's E3610A manual (`instruments_electric`). The rheostat: PHYWE's operating
instructions 06110-03 … 06118-03; the resistor: Vishay's PR02 sheet (`circuit_parts`). The leads: copper's IACS
resistivity (`core.data`). The curricula: the FRP SOO «Физика» 10–11 (2025), AQA 7408 v1.3; the Institute of Physics'
«Episode 121: EMF and internal resistance».
