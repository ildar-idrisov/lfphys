# EX4, school electricity: the oscillating circuit and the transformer (S46), then Ohm's law, connections and the source (S24, S25, S27) — design (2026-12-07)

This document designs batch **EX4** on the owner's answer of 2026-12-07 (`AGENTS.md` §1, the last paragraph: «а, б,
потом ж»): **а** = S46 «The oscillating circuit, free and forced oscillations, resonance, the transformer» (grade 11;
`lfphys/PLAN.md` «after EX3» (1); `s32_ac_filter` built only S32's AC part, `STATUS.md` V55 (x)); **б** = S24 «Current,
voltage, Ohm's law, the resistance of a conductor», S25 «Series, parallel and mixed connection», S27 «EMF and internal
resistance; Ohm's law for a complete circuit» (grades 8 and 10). **ж** (RB1: R01–R03) comes after and is not part of
this design. This is the design only: it changes no code, no test and no world.

The owner's standard (`AGENTS.md` §1, 2026-11-18): «мы делаем достоверные и точные симуляции. это суть движка и всего
проекта. это не анимация и не упрощения, все должно строго считаться и соответствовать известным законам физики»; real
devices and materials «до реальных физических явлений»; Lab work is a narrow bench used in right and wrong ways, nothing
hidden, no grading, the teacher changes the task; every remaining idealisation stated; reviews only of what is new
(2026-11-28); novelty first; unreproduced claims are hypotheses.

EX4 builds on EX3 (`explore_EX3_electricity_2026-11-29_design.md`, its notes «after the implementation» and «After the
review EX3-circuits»): the network solver `theories.approx.circuits` (TR-BDF2, AC, the periodic steady state), the
devices `theories.models.circuit_devices` (the `Transformer` with a linear or N87 core, the WIMA MKS 2 and Nichicon UPW
capacitors, the filament lamps), the instruments `theories.models.instruments_electric` (Fluke 87V/83V with their
burdens, fuses and displays, TDS2002B with P2220 probes, E3610A, the school's AC supply Block VC 10/1/9 as a
T-network, AFG1022), the schematic and the scope (F-S), the axis screens (F-L1), the worlds `s26_lamp_circuit` and
`s32_ac_filter` (fixed benches of slots, every placement a point, «OL» as a `meas_note` since step I-F) and u45's
transformer benches (`u45_power_electronics/engine/xfmr.py`).

**How the numbers were obtained.** Every number marked *computed* was computed for this design by the three scripts in
`explore_EX4_2026-12-07/` (each with its SPDX lines; outputs beside them as `*.txt`), in Docker (image `lfphys-viz`,
`LFPHYS_NO_GPU=1`, `--memory 6g --cpus 4`, containers `lf-ex4-d-*`, the repository mounted read-only): `ex4_core_loop.py`
(LD's U-core hysteresis loop read from the instruction sheet's vector drawing), `ex4_s46.py` (the oscillating circuit
by the engine's transient and AC solvers against closed forms; the iron core's amplitude permeability; the demountable
transformer on the school supply by phasors), `ex4_dc.py` (the DC benches by closed forms with the engine's meter
values; the wires' temperatures). Numbers marked *estimate* say how they were obtained and are replaced by the world
steps' computed values. Every quotation «…» was searched in a text downloaded for this design (Appendix B; the check
`quotes_check.py`); where a source could not be fetched it is said, and no value is taken from it. No e-mail address or
personal identifier was sent in any request. Status tags: [useful], [neutral], [weakens], [error in earlier].

---

## 0. Decisions in brief

1. **Four school worlds** (§1.1): `s46_oscillating_circuit` (S46, grade 11), `s24_ohms_law` (S24), `s25_connections`
   (S25), `s27_emf_internal_resistance` (S27). One world per plan id (the registry drops a planned item only when its
   folder exists, `visualizations/RULES.md` §8), each a narrow bench of one law as the owner's PhET reference suggests;
   what they share goes into the engine, not into a fourth world's code.
2. **S46 is built on a real demonstration kit with published data**: LD Didactic's demountable transformer (U-core with
   yoke 562 11, coils 562 13 / 14 / 15 / 18 with their printed turns, DC resistance and air inductance) — and the
   U-core's **published hysteresis loop**, which the instruction sheet prints as a vector drawing and which this design
   read from its outlines to 3.4 A/m and 0.004 T (§2.1: H_c ≈ 80 A/m, B_r ≈ 0.35 T, 395 J/m³ per cycle at 0.98 T,
   *computed*). With it an iron-cored coil is what it is on a bench: its inductance depends on the amplitude (6.4 H at
   0.05 T, 10.9 H at 0.35 T, 4.5 H at 0.9 T for 1000 turns, *estimate*), so the period of free oscillations drifts as
   they decay, and the core's hysteresis alone limits Q to about 4 at 1 T (*estimate*).
3. **The engine** (§2) gains a hysteretic iron core (Jiles–Atherton fitted to the published loop, eddy currents of the
   laminations; [2026-12-08, §10: not Jiles–Atherton but the energy-based dry-friction model, kept by the owner's
   decision of 2026-12-09]), an alkaline cell (EMF, ohmic and polarisation resistance against state of charge and temperature from
   Energizer's published data), a heated wire (resistivity and its temperature coefficient from the alloys' sheets,
   natural convection and radiation), real resistors (Vishay PR02: tolerance, TCR band, thermal resistance), more film
   capacitors, the kit's coils, and the meter placements as reusable instrument parts. **Optional** (§8 question 1): a
   3-D nonlinear magnetostatic solver for the transformer's leakage flux and the core without its yoke.
4. **Lab benches with right and wrong ways**, each computed (§3–§4): the voltmeter across the element or across the
   element and the ammeter (+288 % on the 1 mm constantan wire with the mA input), a voltmeter of 10 MΩ on 1 MΩ
   resistors (the series voltages sum to 9.52 V of 10 V), one ammeter moved between parallel branches (the branch
   currents sum 10.5 % above the main current with the mA input), the short-circuited cell through the ammeter (r
   overestimated by 30 %), a «source» that is a regulated supply (0.82 mΩ, then a 3 A limit), U_R + U_L + U_C ≠ U, the
   resonance read on U_C (817.9 Hz) instead of the current (838.8 Hz) with the generator's 50 Ω in the loop, the scope's
   ground clip in the middle of a series circuit, the transformer's ratio under load (−10.7 % at 10 Ω for 250 : 250,
   −54.5 % at 1 Ω), a 50-turn primary on the school supply (1.17 A, 106 % of its rating) (*computed* or *estimate*, as
   marked). [2026-12-10: several of these numbers are superseded by the worlds' computations: §10.]
5. **Budgets** (§6, *estimate*): s46 ~8.5 MB, s24 ~3 MB, s25 ~1.5 MB, s27 ~1.7 MB; CPU dominated by s46's iron-core
   resonance points (~5 h of one core).
6. **Plan** (§9): about 30 agent-days, S46 first as the owner ordered (its engine steps in parallel with б's small
   ones), four reviews of new parts only.
7. **For the owner** (§8): five questions in Russian with recommendations.

---

## 1. What is common

### 1.1 The worlds, their ids and audiences

| world | audience, ui | plan item | curriculum anchors (`planned.json`, checked in §1.3) |
|---|---|---|---|
| `s46_oscillating_circuit` «The oscillating circuit, resonance and the transformer» | school, `school` | S46 | FRP-SOO-2025-base grade 11; AQA-7408 3.7.5 (3.7.5.5, 3.7.5.6) and, proposed, 3.13.3.1; proposed AP C: E&M topic 13.6 |
| `s24_ohms_law` «Ohm's law and the resistance of a wire» | school, `school` | S24 | FRP-OOO-2025-base grade 8; FRP-SOO-2025-base grade 10; AP2 unit 11; IB-2025 B.5; proposed AQA-7408 3.5.1.2, 3.5.1.3 |
| `s25_connections` «Series, parallel and mixed connections» | school, `school` | S25 | FRP-OOO grade 8; FRP-SOO grade 10; AP2 unit 11; proposed AQA-7408 3.5.1.4 |
| `s27_emf_internal_resistance` «EMF and internal resistance of a cell» | school, `school` | S27 | FRP-SOO grade 10; AQA-7408 3.5.1 (3.5.1.6); IB-2025 B.5; proposed AP2 unit 11 (11.5) |

The ids are free (`visualizations/` has no `s24_`, `s25_`, `s27_`, `s46_` folder; the toys `s96`–`s98` sit in
`tests/site_worlds/`). `related`: the four with each other, with `s26_lamp_circuit`, `s32_ac_filter`,
`u46_electrons_in_wire`, `u45_power_electronics` (s46), and with S28, S31, U12, p06.

**One world or several.** Weighed:

| way | for | against | verdict |
|---|---|---|---|
| A. S24, S25, S27 as one bench with screens | one bench layout, one task sheet | S27 is grade 10 only and needs a cell; S25 and S27 would stay «planned» in the catalogue (the registry drops a planned id only by its folder; a «covers» field is a framework change); seven Explore screens and three grades in one world break the «simpler for lower levels» rule (`AGENTS.md` §3 rule 16) | rejected |
| B. One world per plan id (s24, s25, s27), the shared parts in the engine | each world one law, its own curriculum and grades, its own «new» badge and card; built in parallel by disjoint agents; small worlds | three worlds' scaffolding (viz.py, view.js, READMEs, locales, tests): about 1.5 agent-days each, against about 3.5 for A | **chosen** |
| C. S46 inside `s32_ac_filter` | the same school supply and scope | s32 is public and its atlases are measured; S46 is its own plan id (registered in step I-F as such) | rejected: `s46_oscillating_circuit` |

What the DC worlds share — the meters' placements with their burdens and fuses, the supply, the leads, the resistors,
the wires, the cell — is physics and instrument modelling, so it goes into `instruments_electric` and
`circuit_devices` (§2), tested once; each world keeps only its bench's layout and screens.

### 1.2 Prior art: what existing simulations compute, and what these benches add

Read for this design (Appendix B): PhET's model notes of *Circuit Construction Kit* (DC, AC), *Resistance in a Wire* and
*Faraday's Electromagnetic Lab*; the Institute of Physics teaching note «Episode 121: EMF and internal resistance».
Not read: CircuitJS1's source for its inductor and transformer (GPL-2.0-or-later: `AGENTS.md` §3 rule 8; EX3 read its
lamp only); Mungan, Eur. J. Phys. (2026), on RLC oscillations flattened by a diode, which a search summary says fits
iron-core coils less well, mainly because of hysteresis (not downloaded; nothing taken from it).

- **PhET CCK** (DC, AC): «Batteries are ideal (very low resistance) unless given a custom internal resistance in the
  'Lab' screen.»; «Ammeters have zero resistance, and will always have zero voltage across them». The internal
  resistance is a constant the user types; meters cannot load the circuit.
- **PhET Resistance in a Wire**: «The model describes the resistance of a straight ohmic wire.» — R = ρL/A, no
  temperature, no measurement.
- **PhET Faraday's Electromagnetic Lab** (its transformer screen): the pickup coil's current is a «normalized current»,
  and «Resistance of the coil is constant; it does not vary with the loop area and number of loops.» — no iron, no
  hysteresis, no load.
- **The curricula themselves** set the meters ideal: AQA 7408 3.5.1.2 «Unless specifically stated in questions, ammeters
  and voltmeters should be treated as ideal (having zero and infinite resistance respectively).»; AP Physics 2's boundary
  «Unless otherwise stated, all batteries, wires, and meters are assumed to be ideal.» — while AP's 11.5.C.3 states
  «Nonideal ammeters and voltmeters will change the properties of the circuit being measured.» and AQA 3.5.1.2 states
  «Ohm’s law as a special case where I ∝ V under constant physical conditions.»
- **Teaching notes** name the real effects qualitatively: IOP Episode 121, «It is helpful to remember that the internal
  resistance of a cell is not likely to remain constant as the cell is used, and that other effects such as polarization
  of the cell also affect the pd obtained from it.», and «You could make 'cells' with artificially high internal
  resistance by soldering a resistor in series with a standard dry cell.»

**What these benches compute that the prior art found does not** (each a design commitment, tested in §2.7): real
kit parts with their printed values (LD's coils and U-core, 3B's resistance apparatus, Vishay's resistors, ISOTAN and
CuZn37 wires, Energizer's cell, the meters of EX3); the meters' loading and burdens as the bench's own wrong ways, with
the numbers AP's 11.5.C.3 only names; «constant physical conditions» made a computed condition (a wire's temperature at
its current, §3.1); the cell's resistance as the manufacturer measures it — a fast ohmic part and a slower polarisation
— so that the reading depends on when it is taken; the iron core's measured loop, so that an iron-cored LC circuit's
period depends on its amplitude and its damping is the core's, not the winding's. **What they do not add**: no new
physics (every law is textbook); the cell and the minor hysteresis loops are fitted models (stated); nothing for
researchers. The amplitude-dependent period on LD's core is an *estimate* here and a **hypothesis** until the world
computes it with the fitted core model (§2.1).

### 1.3 Curriculum anchors, verified (Appendix B: FRP 7–9 and 10–11 of 2025, AQA 7408 v1.3, AP Physics 2 and AP Physics C: E&M CEDs)

- **S46**, FRP grade 11 (section «Колебания и волны»): «Колебательный контур. Свободные электромагнитные колебания в
  идеальном колебательном контуре.», «Формула Томсона», «Представление о затухающих колебаниях», «Вынужденные
  электромагнитные колебания», «Трансформатор. Производство, передача и потребление электрической энергии»;
  demonstrations «Свободные электромагнитные колебания», «Осциллограммы (зависимости силы тока и напряжения от времени)
  для электромагнитных колебаний», «Резонанс при последовательном соединении резистора, катушки индуктивности и
  конденсатора», «Модель линии электропередачи»; lab «Исследование переменного тока в цепи из последовательно
  соединенных конденсатора, катушки и резистора». AQA 3.7.5.5 «Use of an oscilloscope as a dc and ac voltmeter, to
  measure time intervals and frequencies, and to display ac waveforms.»; 3.7.5.6 «Causes of inefficiencies in a
  transformer.», «Transmission of electrical power at high voltage including calculations of power loss in transmission
  lines.»; 3.13.3.1 (the Electronics option) «Only parallel resonance arrangements are required.», «Analogy between LC
  circuit and mass–spring system.» AP Physics C: E&M topic 13.6 is «Circuits with Capacitors and Inductors (LC
  Circuits)» (its table of contents; proposed as an anchor).
- **S24**, FRP grade 8: «Электрическая цепь. Сила тока. Электрическое напряжение. Сопротивление проводника. Удельное
  сопротивление вещества. Закон Ома для участка цепи.»; demonstrations «Измерение силы тока амперметром», «Измерение
  электрического напряжения вольтметром», «Реостат и магазин сопротивлений»; labs «Сборка и проверка работы
  электрической цепи постоянного тока», «Измерение и регулирование силы тока», «Измерение и регулирование напряжения»,
  «Исследование зависимости силы тока, идущего через резистор, от сопротивления резистора и напряжения на резисторе»,
  «Опыты, демонстрирующие зависимость электрического сопротивления проводника от его длины, площади поперечного сечения
  и материала»; grade 10 demonstration «Зависимость сопротивления цилиндрических проводников от длины, площади
  поперечного сечения и материала». AQA «Required practical 5: Determination of resistivity of a wire using a
  micrometer, ammeter and voltmeter.»
- **S25**, FRP grade 8 labs «Проверка правила сложения напряжений при последовательном соединении двух резисторов»,
  «Проверка правила для силы тока при параллельном соединении резисторов»; grade 10 «Последовательное, параллельное,
  смешанное соединение проводников», demonstration «Смешанное соединение проводников», lab «Изучение смешанного
  соединения резисторов».
- **S27**, FRP grade 10: «Электродвижущая сила и внутреннее сопротивление источника тока. Закон Ома для полной
  (замкнутой) электрической цепи. Короткое замыкание.»; demonstration «Прямое измерение электродвижущей силы. Короткое
  замыкание гальванического элемента и оценка внутреннего сопротивления.»; lab «Измерение электродвижущей силы
  источника тока и его внутреннего сопротивления». AQA «Required practical 6: Investigation of the emf and internal
  resistance of electric cells and batteries by measuring the variation of the terminal pd of the cell with current in
  it.» AP Physics 2's suggested task: «Have students connect a 1.5 V battery to five light bulbs in parallel.»
- **IB 2025** (B.5): the guide is not public and its subject brief could not be fetched (the server returned a page,
  not the PDF); the anchor is kept from `planned.json` and not quoted.
- [neutral] The start page's planned card (`player/js/start.js` `CODE`) renders AP 1 units only: S24's and S25's
  `{system: "AP2", unit: 11}` are dropped from the card. Recorded for step I4 (`STATUS.md`).

### 1.4 How a student builds the circuit; time on the screens

As EX3 §1.4: fixed benches of slots, every combination a precomputed point, the wrong placements included; a free
circuit is the laboratory p06's. Each screen declares one clock. Two new uses of existing screen kinds:
- **an axis over frequency** (F-L1; the axis's measurable the generator's frequency): S46's resonance, each frame a
  periodic steady state at its frequency (the scope's two periods and the meters' readings), so the resonance curve
  builds up as the slider moves and nothing between two computed frequencies is drawn;
- **a time screen over seconds** for the DC benches whose state changes after the switch closes (a wire's warming, the
  cell's polarisation): a reading depends on when it is taken, which is itself a way of the bench.

---

## 2. The engine

Every addition declares `ABOUT` (`LAYERS.md` §2), its refusal codes in `lfphys/codes.py`, and is tested against a closed
form or a second method (§2.7). Layers as EX3 §1.3: material data in `core.data`; fitted device laws in
`theories.models`; Kirchhoff's lumped laws stay `theories.approx.circuits`, which needs no change.

### 2.1 A hysteretic iron core (`circuit_devices.IronCore`; theories, model) and LD's kit

**The data** (LD Didactic, instruction sheet 562 11, «U core with yoke (562 11)», and the shop pages of 562 11, 562 13,
562 14, 562 15, 562 16, 562 18): cross-section 4 cm × 4 cm, width 15 cm, «Material: Iron, laminated», «approx. 2200 at H
= 120 A m» (the maximum relative permeability on the initial curve), and the figure «Hysteresis curve of the U core with
yoke». The coils: «Printed on each coil casing are the number of turns, DC resistance, inductance and max. continuous
current.»

| coil | turns | DC resistance | inductance without core | max. continuous current | wire |
|---|---|---|---|---|---|
| 562 18 | 50 | 0.08 Ω approx. | 0.1 mH | 15 A | 2.0 mm |
| 562 13 | 250 | 0.6 Ω approx. | 0.0022 H | 5 A | 1.5 mm |
| 562 14 | 500 | 2.5 Ω approx. | 0.009 H | 2.5 A | 1.0 mm |
| 562 15 | 1000 | «DC resistance: 9.5 Ω approx.» | «Inductance without iron core: 0.036 H» | 1.25 A | 0.7 mm |

Two faults of the sources, stated where they are used: [neutral] the page of 562 16 (10 000 turns) prints 562 13's values
(«Number of turns: 10,000» beside «DC resistance: 0.6 Ω approx.» and a 1.5 mm wire), so 562 16 is not used; [neutral] the
U-core's height is «13 cm» on the instruction sheet and 17 cm on the shop page, which changes the mean magnetic path
from 0.48 m to 0.56 m and every iron-cored inductance by 14 % (*computed*, `ex4_s46.txt` (C)); the bench takes the
instruction sheet's (the drawing it belongs to) and shows the other as a check («the core's height per the shop page»).

**The loop, read** (*computed*, `ex4_core_loop.txt`). The figure is filled outlines of 0.72 pt strokes; the script reads
the six outlines, sorts them into the descending branch, the ascending branch and the initial curve by where they meet
B = 0, and takes each one's centre line per 0.01 T bin; the axes' ticks lie on their grid within 0.013 tick. The
resolution is the stroke's half-width: 3.4 A/m and 0.0042 T.

| quantity | value |
|---|---|
| coercivity (both branches) | −79.8 and +81.2 A/m |
| remanence | +0.350 and −0.354 T |
| the loop's tips | ±0.99 T at about ±970 A/m |
| loop area ∮H dB | 395 J/m³ per cycle (0.303 J per cycle in the 768 cm³ core) |
| initial curve: μr = B/(μ0H) | 1526 at 0.05 T, 1657 at 0.1 T, 2167 at 0.2 T, largest 2601 at 109 A/m (0.356 T), 1582 at 0.7 T, 1072 at 0.9 T |
| at H = 120 A/m | μr 2541 — [neutral] 15 % above the sheet's «approx. 2200 at H = 120 A m»: the printed number and the printed curve disagree; the curve is used, the difference shown in the drawer |

What the sheet does not say: the frequency at which the loop was taken, the laminations' thickness and resistivity,
and how H was obtained (N·i over which length). The bench takes the loop as the core's quasi-static loop with H = N·i/l_e,
l_e the mean path (0.48 m), and adds the laminations' eddy currents by the classical formula for a stated thickness
(0.5 mm, a typical value, with the sensitivity shown); both are **stated idealisations** and §8 question 2.

**The model.** [2026-12-08, after step E-K and review R-E4a] The core is not modelled by the Jiles–Atherton equations
but by the energy-based (dry-friction pinning) hysteresis model of Bergqvist (1997) and François-Lavet et al. (2013)
with Jiles and Atherton's Langevin anhysteretic per cell (`theories.models.iron_core.PinningHysteresis`; 58 cells fitted
to LD's loop, weighted rms 1.13 of the digitisation's resolution; below 50 A/m a uniform density of pinning fields,
Rayleigh's law, ν = 1.03·10⁻⁵ T·m²/A² fitted to ±50 %). Why: on this loop the classic JA equations' minor loops drift
(−0.185 T over about eight cycles) and their energy balance is not a state function's
(`sources/explore_EX4_2026-12-07/ek_ja_compare.txt`); this model's dissipation is ≥ 0 on every path, its minor loops
close after one cycle and the stored and dissipated energies are known at every step, so the run's ledger carries the
hysteresis loss. Minor loops and the small-amplitude loss are its prediction. The owner decided on 2026-12-09 to keep it
(`AGENTS.md` §1, «2. да»). The original text follows. The Jiles–Atherton model (Jiles & Atherton, J. Magn. Magn. Mater. 61, 48 (1986); its inverse, flux-driven
form for a circuit's state, to be read in step E-K) with its five parameters (M_s, a, k, c, α) fitted to the digitised
major loop and initial curve together; the residual per branch stated. The core enters `Transformer` (EX3) as a
**state** (the magnetisation M besides the flux), so a winding's current follows the loop's history: minor loops,
remanence after a switch-off, the hysteresis energy in the run's ledger. The eddy currents as a resistance in parallel
with the magnetising branch, R_e from P_e = π²σd²f²B̂²V/6 for sinusoidal flux, written as an equivalent winding so it
holds for any waveform (the classical lamination formula's time-domain form: a lamination's eddy power
σd²(dB/dt)²V/12).

**What follows, as estimates** (*estimate*, `ex4_s46.txt` (C): the amplitude permeability on the initial curve, no
minor-loop model; the world computes it with the fitted model):

| coil 562 15 on the closed core | B̂ 0.05 T | 0.1 | 0.2 | 0.35 | 0.5 | 0.7 | 0.9 |
|---|---|---|---|---|---|---|---|
| L | 6.39 H | 6.94 | 9.08 | 10.86 | 9.21 | 6.63 | 4.49 |
| current amplitude | 12.5 mA | 23.1 | 35.2 | 51.5 | 86.9 | 169 | 321 |
| period with 1 µF | 15.9 ms | 16.6 | 18.9 | 20.7 | 19.1 | 16.2 | 13.3 |

So a decaying free oscillation from 0.9 T first lengthens its period by about half and then shortens it again as the
amplitude passes the permeability's maximum; with the air coil the period is constant to the closed form's digits
(§3.1). At 0.98 T the core stores 0.194 J and loses 0.303 J per cycle to hysteresis: Q_core = 2πW/ΔW ≈ 4.0, against the
winding's ωL/R of about 70 (10 µF) to 220 (1 µF) at that amplitude: **the core, not the coil's resistance, damps an
iron-cored circuit**. Minor loops in Jiles–Atherton are a model's prediction (the sheet prints only the major loop): stated, and the reason the
world's figures for small amplitudes are a hypothesis until a measured minor loop is found.

**Optional: the leakage flux** (§8 question 1). With the yoke, the coils on the two legs share most of the flux; the
part that misses the other coil (leakage) and the whole flux without the yoke are fields in air around iron, which no
circuit model gives. A 3-D nonlinear magnetostatic solver, `core.em.magnetostatics` (the reduced scalar potential
H = H_s − ∇ψ with the coils' source field H_s by Biot–Savart, finite differences or finite elements on the core's
geometry, μ(B) from the fitted core, Newton on the nonlinearity), gives the windings' inductance matrix against their
currents; the circuit takes it as a current-dependent coupled inductance. It is also the base of the planned
`core.em.induction` (plan M5: S29–S31). Without it the bench has no «yoke removed» set-ups and shows the transformer's
leakage as absent (the ratio's upper bound), stated.

### 2.2 An alkaline cell (`circuit_devices.Cell`; theories, model)

**The data.** Energizer's technical bulletin «Battery Internal Resistance» (v1.1.0, 2005) and its «Alkaline Manganese
Dioxide Handbook and Application Manual» (2018): the total effective resistance is an electronic part seen «within the
first few milliseconds» and an ionic (polarisation) part «typically starting a few milliseconds or more after a battery
is placed under load»; the dual-pulse example «If the voltage changes from 1.485 to 1.378, the delta voltage would be
0.107 Volts» for a 5 mA base and a 505 mA pulse of 100 ms (0.214 Ω); the bulletin's fig. 2, the total effective
resistance of a fresh E91 (AA) from −40 to +40 °C (a vector drawing, to be digitised in step E-Cell); the handbook's
discharge curves. Not obtained: the E91 data sheet (the server returned an HTML page for every address tried); step
E-Cell reads it or a mirror and takes no value before. [2026-12-10: obtained in step E-Cell from copies, form EBC-1102Q
and EBC-1102P (`explore_EX4_2026-12-07/sources_checked.txt`); the model is `theories.models.cell`, its numbers in §10.]

**The model.** A Thevenin network with an EMF E(SoC, T), an ohmic R0(SoC, T) and one or two polarisation branches
R_k ‖ C_k, the state of charge consumed by the current (the capacity from the discharge curves), each parameter fitted to
the published curves with its residual stated: the dual pulse's 1.485 → 1.378 V at 100 ms fixes R0 + R1(1 − e^(−0.1/τ1))
and the curve's shape fixes τ1; fig. 2 the temperature dependence; the discharge curves E and R against SoC. It is a
phenomenological model of a measured cell (`theories.models`), not electrochemistry; its domain is the fitted one
(refused outside: `data.out_of_range`).

**What follows** (*estimate*, `ex4_dc.txt` S27, with the 100 ms value 0.214 Ω taken as constant): E = 1.4861 V; on a
rheostat of 10 Ω the cell gives 0.1446 A at 1.4551 V, on 1 Ω 1.162 A at 1.237 V; through the ammeter's A input and two
leads as a short circuit 5.34 A, not E/r = 6.94 A, so r = E/I reads 0.278 Ω (+30 %); through the mA input 0.725 A
(+857 %, and the display reads «OL»). With the polarisation, a reading at 1 s and one at 30 s on the same load differ,
and after the switch opens the voltage recovers over the same time constants: computed by the world.

### 2.3 A heated wire and real resistors (`circuit_devices.ResistanceWire`, `circuit_devices.resistor`; theories, model)

**Wires** (3B Scientific's resistance apparatus 1009949: 1000 mm wires of constantan 1.0, 0.7 (two), 0.5 and 0.35 mm
and brass 0.5 mm; its product page): constantan as ISOTAN (Isabellenhütte, CuNi44): resistivity 49 µΩ cm with «tolerance
±10 %», TCR between +20 and +105 °C of «-80 to +40» ppm/K («DIN 17471 permits a TC = -80 to +40 ppm/K in the temperature
range from +20 to +105°C»), its wire table (0.35 mm: 5.09 Ω/m, 4.84–5.35; 0.5 mm: 2.50 Ω/m, 2.37–2.62), density 8.90
g/cm³, specific heat 0.41 J/(g K); brass as CuZn37 (Matthey's sheet: «Electrical conductivity MS/m 15», 6.67 µΩ cm);
brass's temperature coefficient (1.7·10⁻³ K⁻¹ in search summaries of KME's and Wieland's sheets) **not read in full**:
step E-D4 reads a sheet that prints it before it is used. The element: R(T) = R20·(1 + α(T − 20 °C)) over the sheet's
range (constantan's TCR is a band, not a value: the bench computes both ends and shows the band), the wire's temperature
a state, m c dT/dt = I²R − h(T)πdl(T − T_a) − εσπdl(T⁴ − T_a⁴), h from Churchill & Chu's correlation for a horizontal
cylinder (Int. J. Heat Mass Transfer 18, 1049 (1975); to be read in step E-W), air's properties from a cited table,
ε a band (no sheet prints the wire's emissivity). Copper (`core.data.COPPER_IACS`) as in EX3.

**What follows** (*estimate*, `ex4_dc.txt`: the correlation with rough air properties): in still air at 20 °C the brass
wire reaches 42 °C at 2 A and 66–69 °C at 3 A (R +3.7…3.9 % and +7.8…8.3 %); the 0.35 mm constantan wire 95–99 °C at
1 A and 257–275 °C at 2 A (its R within −2.0…+1.0 % by the band, which ISOTAN gives only to 105 °C); the 1.0 mm
constantan 48–51 °C at 2 A. So the brass wire's I(U) bends by percent while constantan's stays straight — Ohm's law
«under constant physical conditions» made a computed condition — and the thin constantan wire at 2 A is a hot wire
(a safety note on the bench, from the computed temperature; ISOTAN: «the maximum working temperature in air is +600
°C»).

**Resistors**: Vishay PR02 (power metal film, 2 W), the sheet's «Temperature coefficient ± 250 ppm/K», tolerance ±1 % or
±5 %, «Thermal resistance (Rth) 135 K/W 75 K/W» (PR01, PR02 with copper leads). A part's TCR is a bound of unknown sign:
the resistor is computed at its marked value, and its possible drift at the run's power, ±250 ppm/K × P·R_th, is shown as
a band (at 1 W: ±1.9 %). The marked value stands for the part (a real one is within its tolerance): stated.

**The rheostat** (FRP: «Реостат и магазин сопротивлений», «Измерение и регулирование силы тока»): a wire-wound slide
rheostat with a published total resistance, rating and winding; LD's rheostat page could not be found (the shop
returned a page without the product for 537 34); step E-D4 finds a catalogued part with those values or the bench states its
rheostat as an ideal linear divider of a rated total.

### 2.4 Instruments (`instruments_electric`, extended)

- **The meters' placements as parts**: an ammeter (input mA or A: its burden and fuse) and a voltmeter (10 MΩ ∥ C) as
  elements a bench puts in a branch or across nodes, with their readings (EX3's `Multimeter`), moved from `s26`'s bench
  into the engine and tested once (s26 then uses them; its points unchanged to the last digit, a test).
- **The 87V on AC beyond its specified band**: the manual's AC accuracy ends at 2.5 kHz on the 60 V range and at 20 kHz
  on 600 mV and 6 V (`_ACV`) [error in earlier, 2026-12-10, §10: the 60 V range is specified to 20 kHz too; the 600 V
  range ends at 2.5 kHz; the AC amperes at 2 kHz]; a reading outside its band carries «no specified accuracy» (a `meas_note`), not an
  invented error.
- **The earth of the bench**: the AFG1022's output return and the TDS2002B's probe reference leads are tied to the mains
  earth (to be read and quoted from the two manuals in step E-M4; not read for this design), so a probe's reference
  clip on a node other than the generator's return shorts that part of the circuit through the earth: a computed way of
  S46's Lab work.
- **A micrometer** for AQA's required practical 5: a readout of the wire's diameter with its division 0.01 mm and the
  wire's diameter tolerance where the alloy's table prints one.

### 2.5 Data and parts

| entry | where | source |
|---|---|---|
| LD U-core 562 11 (geometry, digitised loop and initial curve), coils 562 13/14/15/18 | `circuit_devices.LD_KIT` | §2.1 |
| ISOTAN, CuZn37 | `core.data` | §2.3 |
| Vishay PR02 values | `circuit_devices.RESISTORS` | §2.3 |
| WIMA film capacitors 0.1–10 µF (MKS 2, MKS 4) | `circuit_devices.WIMA_*` | WIMA sheets (MKS 2 read in EX3; MKS 4 in step E-D4) |
| Energizer E91 | `circuit_devices.CELLS` | §2.2 |

[2026-12-10] As built: LD's kit in `theories.models.iron_core` (`LD_KIT`, `LD_COILS`, `LD_U_CORE`); ISOTAN and CuZn37 in
`core.data_alloys`; PR02, MKS 4 and the rheostats in `theories.models.circuit_parts`; the E91 in `theories.models.cell`
(`E91`, `e91()`), not in `circuit_devices`.

### 2.6 What stays as it is

The solver (MNA, TR-BDF2, AC, periodic steady state), the meters, scope, generator and supplies of EX3; the
`Transformer` with a linear `L_m` or `FerriteCore` keeps its behaviour (the iron core is a third core kind).

### 2.7 Tests (each against a closed form or a second method)

| test | reference | tolerance |
|---|---|---|
| the air-cored LC ring with the probe and the capacitor's leakage | the closed form of the damped network (*computed* here: the engine's transient within 1.65·10⁻⁴ V of 5 V over 40 ms, period 1.19253 ms both, `ex4_s46.txt` (A)) | 10⁻⁶ at reltol 10⁻⁹ |
| the series RLC driven through 50 Ω | the closed-form resonance, Q = ω0L/R_total, U_C's peak (*computed*: Q 3.190 against 3.189) | 10⁻⁶ in the transfer function |
| Jiles–Atherton: the anhysteretic limit (k → 0) | the Langevin function, closed form | 10⁻¹⁰ |
| Jiles–Atherton in the circuit | an independent integration of the same ODE (SciPy Radau) driven by the same flux | 10⁻⁶ relative |
| [2026-12-08, replacing the two rows above] energy-based model | the anhysteretic limit κ → 0 is Langevin's (`test_anhysteretic_limit_kappa_to_zero_is_langevin`); the energy balance on random paths with dissipation ≥ 0; minor loops closed with the closed-form area; Rayleigh's law at small amplitudes | 9 % for Rayleigh's law |
| [2026-12-08] the core in the circuit | a step-by-step forward evaluation of the material along the imposed flux, instead of SciPy Radau on JA's ODE | the current within 1e-5 of its peak, the cycle's loss within 1e-6 of the closed form |
| the fitted core against the digitised loop | the loop of `ex4_core_loop.py` | the residual stated per branch; the coercivity and remanence within the digitisation's 3.4 A/m and 0.0042 T |
| the core's energy | ∮H dB of the computed loop against the hysteresis energy in the run's ledger | 10⁻⁶ of the loop's |
| the eddy-current branch | P = π²σd²f²B̂²V/6 for a sinusoidal flux | 10⁻⁹ |
| magnetostatics (if built) | a permeable sphere in a uniform field (closed form); a gapped toroid (the magnetic-circuit limit as μ → ∞); coaxial circles' mutual inductance (Maxwell's elliptic-integral formula, `core.elliptic`); the coils' printed air inductances | 0.5 %, second order in the grid; the printed values within their «approx.» [2026-12-08, review R-E4b V2, V1, T4, L5: staircased bodies (sphere, toroid) first order in the cell, Richardson (p = 1) of the two finest of three grids within 0.5 % (measured 2e-4, 3e-3); conforming air coils second order, Richardson within 1e-3 of Neumann's formula, the remaining 9e-4 the graded far grid's floor (2e-4 at growth 1.15); two coaxial windings' mutual inductance (Neumann's formula for square turns, as LD's coils are; not Maxwell's circles) within 0.3 % at 5 mm cells; the gapped frame within 1–1.1 of the textbook fringing factor; the printed air inductances within their «approx.» and the bore's ±9 % band] |
| the cell | the RC network's step response (closed form); the dual pulse's 0.214 Ω reproduced; fig. 2's points; the discharge curves | 10⁻⁹ for the closed forms; fitted residuals stated |
| the heated wire | the steady state as the root of its energy balance; the transient against Radau; the correlation against Churchill & Chu's equation as printed | 10⁻⁹, 10⁻⁶ |
| the meters as parts | s26's built atlas reproduced to the last digit; the burdens' closed forms | exact, 10⁻¹² |

---

## 3. `s46_oscillating_circuit` «The oscillating circuit, resonance and the transformer» (school, ui `school`)

**The bench** (one schematic per screen, the world's own view): LD's U-core with yoke and the coils 562 13, 14, 15, 18;
WIMA film capacitors 0.1–10 µF; Vishay PR02 resistors 10 and 47 Ω; the AFG1022 (50 Ω output, its amplitude set for High
Z); the TDS2002B with two P2220 probes at 10X; Fluke 87V multimeters on AC volts and AC amperes; a laboratory supply
E3610A and a two-way switch (charge, then discharge into the coil; ideal contacts, stated as in s26); for the
transformer the school's AC supply Block VC 10/1/9 (EX3) and loads PR02 1, 10 and 100 Ω and the 12 V 5 W lamp (EX3).

### 3.1 Watch (three recordings, captions EN/RU with the recording's own numbers)

| recording | what | clock |
|---|---|---|
| `free` | the capacitor (1 µF, 5 V) switched onto the air coil 562 15: 838.55 Hz, the envelope's time 7.58 ms, Q 19.97; 4.27 V after one period, 1.04 V after ten (*computed*, `ex4_s46.txt` (A)); the energy passing between ½CU² and ½LI², the coil's resistance taking what is lost | world 0–40 ms at ×1/200 (8 s) |
| `iron` | the same on the closed U-core: the period near 16–21 ms and changing as the swing decays, gone in a few periods; the ledger shows the core's hysteresis taking most of the energy (§2.1) | world 0–0.2 s at ×1/25 |
| `transformer` | 250 : 250 turns on the school supply, the load switched from open to 10 Ω to 1 Ω: U2/U1 from 1.000 to 0.893 to 0.455, the primary current from 73 mA to 0.84 A to 2.62 A (*estimate*, (D)) | three 50 Hz sweeps, 5 s |

### 3.2 Explore

| screen | controls (grid) | points | what it shows |
|---|---|---|---|
| «Free oscillations» (time, from the switch) | coil {562 14, 562 15} × core {none, closed U-core, yoke removed†} × C {0.1, 1, 10 µF} × series R {0, 10, 47 Ω} × charge {2, 10 V} | 2·3·3·3·2 = 108 | the scope (U_C on CH1, the current by a 10 Ω PR02's voltage on CH2, sweep), the energies of C and of the coil and core, the losses so far per part from the ledger, the last period from two zero crossings, the amplitude; readouts the period, the Thomson value 2π√(LC) **of the air coil's printed L** beside it (with iron there is no single L: the readout says so) |
| «Resonance» (axis over the generator's frequency, 25–41 frequencies around the point's resonance) | coil {562 14, 562 15} × core {none, closed} × C {0.1, 1, 10 µF} × R {0, 10, 47 Ω} × amplitude {1, 10 Vpp} | 72 | each frame the periodic steady state at its frequency: the scope (the generator's terminals and U_C), the current, U_R, U_L(coil), U_C, the phase; the resonance curve drawn up to the frame; with iron the curve's shape changing with the amplitude (computed, a hypothesis until shown) |
| «Transformer» (a 50 Hz sweep in the periodic steady state) | primary {562 18, 562 13, 562 14} × secondary {562 18, 13, 14, 15} × yoke {on, removed†} × load {open, 100 Ω, 10 Ω, 1 Ω, short} | 3·4·2·5 = 120 | the two windings' voltages and currents on the scope, the flux, the magnetising current, the losses (copper, hysteresis, eddy currents), U2/U1 against N2/N1 and I1/I2 against N2/N1 |
| «Power line» (FRP «Модель линии электропередачи») | transmission {direct; 250 : 1000 up, 1000 : 250 down} × line {0, 10, 47, 100 Ω} × lamps {1, 2} | 16 | the lamp's voltage and light, the line's loss I²R against the delivered power; *estimate*: at 47 Ω direct the 12 V lamp gets a fraction of the supply's 10.9 V, through the transformers most of it (the world computes it) [2026-12-12, superseded: the screen is LD Didactic's own «Overhead line model» VP3.4.5.8 (the owner's «заменить» after review R-S4c P3; step W46b): a 2.5 V 0.1 A lamp (505 11), an STE resistor of 0, 10, 47 (LD's) or 100 Ω in each of the line's two conductors, the 521 488 at 6 or 8 V, directly or through 1 : 4 (562 13 A–E → 562 15) or 1 : 8 (A–M) and back; at LD's 47 Ω and 8 V directly 1.34 V on the lamp («glows dimly»), through 1 : 4 5.39 V («brightly»), through 1 : 8 at 6 V 4.92 V («just as brightly»), at 8 V the lamp burns out; the first build's 12 V 5 W variant on the Block VC (at 47 Ω 2.46 V directly, 5.90 V through 250 : 1000, the transformers losing at 0 and 10 Ω) replaced [weakens]; §10] |

† «yoke removed» only with the magnetostatic step (§8 question 1); otherwise those set-ups are not on the grid.

### 3.3 Lab work (three parts; nothing judged; the task sheet with grade-11 variants)

Instruments: the 87V on AC volts (true rms, its band's accuracy; beyond its band «no specified accuracy»), the 87V on
AC amperes, the scope's CH1/CH2 with cursors (its DC and delta-volts accuracy, as s32), the generator's frequency
(its setting) and the clock.

| part | grid | stop |
|---|---|---|
| 1 «Alternating current in a series RLC circuit» (the FRP lab) | f {15 values, 200–3000 Hz} × C {0.1, 1 µF} × R {10, 47 Ω} × voltmeter across {R, coil, C, all three} × CH2's reference clip {at the generator's return, at the coil's far end} | 15·2·2·4·2 = 480 points, periodic steady state |
| 2 «The period of free oscillations» | C {0.1, 0.22, 0.47, 1, 2.2, 4.7, 10 µF} × core {none, closed} × charge {2, 10 V} | 28, time 0–0.5 s |
| 3 «A transformer's ratio» (AQA 3.7.5.6) | primary {562 18, 13, 14} × secondary {562 18, 13, 14, 15} × load {open, 100, 10, 1 Ω} × voltmeter on the primary {at the coil, at the supply's terminals} | 96 |

**The ways and their outcomes** (*computed* where marked from `ex4_s46.txt`; the rest computed in step W46 and asserted
on the built atlas):

| # | what the student does | what follows | why |
|---|---|---|---|
| 1 | adds the three voltmeter readings to get the source's | at resonance U_R + U_L + U_C far exceeds U (U_C alone is 3.23 V per volt from the generator through its 50 Ω, *computed*) | rms voltages are phasors: they add with their phases |
| 2 | takes the coil's voltage as 90° ahead of the current | it leads by less: the coil has 9.5 Ω | a real coil is L in series with R |
| 3 | reads resonance as the largest U_C | 817.9 Hz with the generator's 50 Ω (810.2 Hz with 10 Ω more), against the current's 838.8 Hz (*computed*) | U_C = I/(ωC) peaks below ω0 when Q is small |
| 4 | takes the generator's displayed amplitude as the circuit's | at resonance the circuit's terminal voltage dips: Q of the loop is 3.19, not the coil's 19.97 (*computed*) | the generator's 50 Ω is in the loop |
| 5 | clips CH2's reference lead to the coil's far end | R and C (or the part between the clip and the generator's return) are shorted through the earth: the current and every reading change | both instruments' returns are earthed (§2.4) |
| 6 | reads at 3 kHz with the 87V | the reading carries «no specified accuracy» | the 60 V range is specified to 2.5 kHz [error in earlier, 2026-12-10: the 6 V and 60 V ranges are specified to 20 kHz; the world's way 6 is the AC amperes above 2 kHz (45 Hz–2 kHz), §10] |
| 7 | plots T against √C (part 2) | air coil: a line through 0 with slope 2π√L (L = 36 mH); iron: no line, and T depends on the charge voltage and on which period is measured (*estimate*: 15.9–20.7 ms at 1 µF over 0.05–0.35 T) | the iron's permeability changes with B |
| 8 | expects U2/U1 = N2/N1 under load | 250 : 250 at 10 Ω: 0.893; at 1 Ω: 0.455; 250 : 1000 at 100 Ω: 3.36 instead of 4 (*estimate*, (D), no leakage: the leakage makes it lower) [2026-12-10, computed with the 3-D leakage, the supply's impedance and the hysteretic core: 0.655 (0.651–0.659 over the leakage's band) at 10 Ω, 0.101 at 1 Ω, 1.98 (1.96–2.00) at 100 Ω, §10] | the windings' resistances and the supply's own impedance [2026-12-10: the leakage reactance first (X_σ ≈ 5 Ω per 250-turn side at 50 Hz against a 10 Ω load), the windings' resistance second] |
| 9 | uses the 50-turn coil as the primary on the 9 V supply | the no-load current is about 1.17 A rms, 106 % of the supply's rated 1.11 A, the core at 0.49 T (*estimate*) | too few turns: B = U/(4.44 f N A) |
| 10 | measures U1 at the supply instead of at the coil | U1 reads higher by the leads' drop at a large I1 | the meter measures where it is placed |
| 11 | 250 : 1000 on open circuit | 43.1 V rms on the secondary (*estimate*): the drawer's safety note says why a real school bench limits this | the ratio steps up |

---

## 4. The DC worlds

Common bench: the E3610A (EX3), two Fluke 87V (EX3), copper leads 0.5 m of 0.5 mm² (0.01724 Ω each), an ideal switch
(stated), the meters as parts (§2.4) in slots.

### 4.1 `s24_ohms_law` «Ohm's law and the resistance of a wire»

**The elements**: Vishay PR02 10, 20, 47, 100 Ω; 3B's apparatus: constantan 0.35, 0.5, 0.7 (×2: series = 2 m, parallel
= twice the area), 1.0 mm and brass 0.5 mm, each 1 m (*computed*: 5.093, 2.496, 1.273, 0.624, 0.340 Ω; the 0.7 mm pair
2.546 and 0.637 Ω), heated by its current (§2.3); a rheostat (§2.3).

**Watch** `story`: I(U) of the 0.5 mm constantan, a line; the brass wire at up to 3 A, its line bending by about 8 %
as it warms (*estimate*); the 0.35 mm constantan at 2 A reaching some 260 °C with its R within a few per cent; R ∝ l
and ∝ 1/A on the 0.7 mm pair.

**Explore «Current and voltage»** (time 0–30 s after the switch; readouts U, I, R = U/I, the wire's temperature):
element {8: the resistors 10 and 47 Ω, constantan 0.35, 0.5, 1.0 mm, brass, the 0.7 mm pair in series, in parallel}
× U {0.5 … 6 V, 12 values} = 96 points (at 6 V on brass the supply limits the current at 3 A, its CC mode shown).

**Lab work**:

| part | grid |
|---|---|
| 1 «Current against voltage and resistance» (FRP grade 8 lab) | resistor {10, 20, 47, 100 Ω} × U {0.5 … 6 V: 12} × ammeter {in series, A input; in series, mA input; across} × voltmeter {across R, across R and the ammeter, in series} = 432 |
| 2 «The resistance of a wire» (FRP grade 8; AQA RP 5) | wire {7} × U {0.5, 1, 2, 3 V} × voltmeter {across the wire, across wire and ammeter} × ammeter input {A, mA} = 112, plus the ohmmeter on each wire (7) and the micrometer |
| 3 «Regulating the current» (FRP «Измерение и регулирование силы тока») | rheostat position {11} × connection {series (two terminals), divider (three terminals), the two fixed ends} × load {10, 47 Ω} = 66 |

**The ways** (*computed*, `ex4_dc.txt` S24, or computed in step W24):

| # | what the student does | what follows |
|---|---|---|
| 1 | the voltmeter across the wire and the ammeter | R = U/I high by the burden: 1.0 mm constantan +4.8 % (A input), +288 % (mA input); brass +8.8 %, +530 % |
| 2 | the voltmeter across the wire only | R within 10⁻⁶ (the voltmeter's 10 MΩ) |
| 3 | the ohmmeter on the 1.0 mm wire | 0.6 ± 0.2 Ω (the 600 Ω range's resolution and accuracy) against U/I's 0.6239 Ω; the leads' resistance adds unless subtracted (REL) |
| 4 | the diameter taken for the radius in ρ = RA/l | ρ four times too large |
| 5 | brass at 3 A, R from the last reading | R about 8 % above the cold R (*estimate*): not «constant physical conditions» |
| 6 | the thin constantan at 2 A | its temperature (some 260 °C, *estimate*) in the drawer; R nearly unchanged (ISOTAN's band, valid only to 105 °C) |
| 7 | the rheostat by its two fixed ends | the slider changes nothing |
| 8 | the ammeter across the resistor | the supply's current limit (3 A) through the A input, or the mA input's fuse: its clearing time from the fuse curve (EX3) |
| 9 | expects the marked value | the resistor's drift band at its power (±250 ppm/K × P·75 K/W) shown; its marking's tolerance stated |

### 4.2 `s25_connections` «Series, parallel and mixed connections»

**Explore «Connections»**: topology {two in series, two in parallel, R1 + (R2 ‖ R3)} × set {10/20/47 Ω, 100/200/470 kΩ,
1 MΩ ×3} × voltmeter {across R1, R2, R3, all} × ammeter {main line, branch 1, branch 2, none} × input {mA, A} = 288 points
(DC; a meter place that does not exist in a topology, R3 or branch 2 in a series pair, is refused with that reason).

**Lab work**: part 1 «Voltages in series» (FRP grade 8; set × voltmeter place × U {3, 6, 9 V}); part 2 «Currents in
parallel» (FRP grade 8; one ammeter moved: place × input × set × U); part 3 «A mixed connection» (FRP grade 10 lab).

**The ways** (*computed*, `ex4_dc.txt` S25):

| # | what | outcome |
|---|---|---|
| 1 | two 10 Ω in series, voltmeter across each | 5.0000 + 5.0000 = 10.0000 V |
| 2 | two 1 MΩ in series | 4.7619 V each, sum 9.524 V (−4.76 %): «the rule fails» — the voltmeter's 10 MΩ in parallel; 100 kΩ: −0.50 % |
| 3 | one ammeter (mA input) moved between 10 Ω ‖ 20 Ω on 3 V | branches 0.2531 + 0.1369 = 0.3900 A against 0.3529 A in the main line (+10.5 %); with the A input +0.20 %; without meters 0.4477 A |
| 4 | the A-input ammeter | the rule holds within the meters' accuracy |

### 4.3 `s27_emf_internal_resistance` «EMF and internal resistance of a cell»

**Sources** (a slot): an AA alkaline cell (Energizer E91, fresh or half-discharged), the same cell with a 4.7 Ω PR02 in
series (IOP's «artificial» cell), and the E3610A set to 1.5 V. Loads: a rheostat or PR02 20, 10, 5, 2, 1, 0.5 Ω and
the ammeter itself as a short.

**Watch** `story`: the cell on 1 Ω: the voltage falls at once by the ohmic part, then slowly by polarisation; the switch
opens and it recovers; the same on the lab supply: nothing until its 3 A limit.

**Explore «A complete circuit»** (time 0–60 s): source {4} × load {7} × temperature {−20, 0, 20, 40 °C} (fig. 2's range;
the supply ignores it) = 112 points; readouts I, U at the cell, E − U, (E − U)/I, the power to the load.

**Lab work**: part 1 «EMF and internal resistance from U(I)» (FRP grade 10 lab; AQA RP 6): load {7} × voltmeter {across
the cell, across the cell and the ammeter} × input {A, mA} × source {cell, cell + 4.7 Ω, supply} = 84, read at the
moment chosen; columns I, U, P = U·I; plot U(I) with a line fit. Part 2 «Short circuit» (FRP demonstration): the
voltmeter alone (E), then the ammeter as the short, input {A, mA} × source {3} = 6.

**The ways** (*estimate*, `ex4_dc.txt` S27; the world computes them with the fitted cell):

| # | what | outcome |
|---|---|---|
| 1 | the voltmeter across the cell, the A-input ammeter in series, readings soon after closing | the slope gives r close to the cell's (0.214 Ω at 100 ms) |
| 2 | the voltmeter across the cell and the ammeter | r + 0.03 Ω (+14 %); with the mA input r + 1.8 Ω (+841 %) |
| 3 | readings taken late on a low load | a larger r (polarisation); the line's intercept below E |
| 4 | r from E/I_short through the A input | 5.34 A, r 0.278 Ω (+30 %): the meter and the leads are in the loop; and the current falls while it is read |
| 5 | the same through the mA input | «OL», 0.725 A through a 0.44 A fuse, which by its curve does not clear in the bench's time (the curve begins at 1.235 A) |
| 6 | the lab supply as «the source» | a flat line (0.82 mΩ), then the 3 A limit: E/r is meaningless for a regulated supply |
| 7 | a cold cell (−20 °C) | a larger r (fig. 2) |
| 8 | P(R) | the largest power at R ≈ r plus the leads, a few tenths of an ohm (computed) |

---

## 5. The view

The schematic and scope of F-S; new kinds for `schematic.js` (step F-S4): a coil on an iron core (the inductor with
core bars), a removable yoke drawn on the core, a rheostat (three terminals and its slider), a two-way switch and a
cell. A resonance-curve plot and a U(I) plot are each world's own view (as s26's plot). Phone (390 px): as EX3 §6.

## 6. Atlases and budgets (`RULES.md` §10: 6 MB per atlas, 12 MB per world as targets)

*Estimates* from EX3's measured points (s26 3–22 kB, s32 Explore ~15 kB with scope samples):

| world | screen | points | per point | total |
|---|---|---|---|---|
| s46 | Free oscillations (scope 2 ch × 2500, u16) | 108 | ~15 kB | 1.6 MB |
| s46 | Resonance (axis, 25–41 frequencies × 2 ch × 250 samples) | 72 | ~30 kB | 2.2 MB |
| s46 | Transformer | 120 | ~15 kB | 1.8 MB |
| s46 | Power line | 16 | ~15 kB | 0.25 MB |
| s46 | Lab parts 1–3 | 480 + 28 + 96 | 3 / 15 / 5 kB | 2.3 MB |
| s46 | Watch | — | — | 0.3 MB |
| **s46** | | | | **~8.5 MB** |
| s24 | Explore 96, labs 432 + 119 + 66, Watch | | 10 / 3 kB | **~3 MB** |
| s25 | Explore 288, labs ~150 | | 3 kB | **~1.5 MB** |
| s27 | Explore 112 (60 s), labs 90, Watch | | 10 / 5 kB | **~1.7 MB** |

The site grows by about 15 MB. **CPU** (*estimate*): the linear S46 points in seconds (the air LC's 40 ms at reltol 10⁻⁹
took ~1 min with 40 000 reported samples in `ex4_s46.py` (A), whole script; a world reports far fewer); the iron-core
points by the circuit solver with the hysteretic state, the resonance's periodic steady state at each frequency ~10–30 s
(36 points × 25–41 frequencies: ~5 h of one core, the measured figure the step's); the DC worlds in minutes; the
magnetostatic inductance tables (if built) once per core state, ~1 h.

## 7. What stays an idealisation (drawer and STATUS)

| # | where | what | status |
|---|---|---|---|
| 1 | all | lumped elements; ideal switch contacts (no bounce, no contact resistance data) | stated |
| 2 | s46 | the U-core's loop taken as quasi-static with H = N·i/l_e (its measuring frequency and method not printed); the laminations' thickness assumed (0.5 mm) for the eddy currents; minor loops the Jiles–Atherton model's [2026-12-08: minor loops and the small-amplitude (Rayleigh) loss the energy-based model's prediction; the Rayleigh region's density assumed] | stated; §8 q. 2 |
| 3 | s46 | without the magnetostatic step: no leakage flux (U2/U1 an upper bound), no «yoke removed» [2026-12-10: the step was built; the leakage from the 3-D magnetostatics (`core.em.magnetostatics`), a computed hypothesis (no measured loaded ratio of the kit found); «yoke removed» built] | stated; §8 q. 1 |
| 4 | s46 | the coils' self-capacitance (not printed; with 10–500 pF the air coil's self-resonance is above 37 kHz, the iron-cored 1000-turn coil's above ~2 kHz: the bench keeps iron-cored set-ups below 200 Hz); the winding's skin and proximity effects at ≤ 3 kHz (0.7 mm wire, skin depth 1.2 mm at 3 kHz) | stated with the numbers |
| 5 | s46 | the coils' «approx.» values taken as exact; the core's height per the instruction sheet | stated (the shop page's as a check) |
| 6 | s24, s25 | resistors at their marked value; TCR a band; brass's TCR from a sheet still to be read [2026-12-10: read in step E-W, the DKI's 0.0017 K⁻¹] | stated |
| 7 | s24 | the wire's emissivity a band; the correlation's air properties | stated |
| 8 | s27 | the cell a fitted equivalent circuit (not electrochemistry); the holder's contact resistance (unless a sheet is found) | stated |

---

## 8. Вопросы владельцу (с рекомендацией)

1. **Поле рассеяния трансформатора и сердечник без ярма (S46).** Без расчёта магнитного поля в воздухе вокруг железа
   рассеяние неизвестно: отношение U2/U1 под нагрузкой — только верхняя граница, а опыт «снять ярмо» поставить нельзя.
   Нужен новый модуль ядра — трёхмерная нелинейная магнитостатика (`core.em.magnetostatics`, около 4 агент-дней; он же
   основа запланированных S29–S31). *Рекомендация*: строить в EX4.
2. **Неопубликованные данные сердечника LD.** LD печатает петлю гистерезиса U-сердечника (она прочитана по
   векторному рисунку с точностью до толщины линии), но не частоту, на которой она снята, и не толщину пластин.
   *Рекомендация*: принять петлю как квазистатическую и толщину 0,5 мм как явное допущение с показом
   чувствительности; если владелец готов, запросить эти данные у LD Didactic (тогда допущение снимается).
3. **S24, S25, S27 — три отдельные визуализации, а не одна.** Каждая — один закон, свои классы и программа, своя карточка
   и метка «новое»; общие части (приборы, резисторы, провода, элемент) — в движке. *Рекомендация*: три отдельные.
4. **Гальванический элемент в S27.** Школьная «батарейка 4,5 В» не имеет опубликованных данных; у щелочного элемента AA
   Energizer E91 опубликованы внутреннее сопротивление (импульсный метод), его зависимость от температуры и кривые
   разряда. *Рекомендация*: AA E91 (свежий и наполовину разряженный), плюс «искусственный элемент» E91 + 4,7 Ом.
5. **Порядок.** Владелец задал «а, б»: S46 первым. Движковые шаги для б малы и не мешают S46. *Рекомендация*: строить
   движок для а и б параллельно, миры — S46 первым, затем S24, S25, S27; первый показ владельцу — S46.

---

## 9. Reviews and implementation

**Reviews** (the owner's rule of 2026-11-28: only what is new, in pieces; each by an agent who wrote none of it; the
diff from the commit before EX4):
- **R-E4a** the engine's devices and instruments: `IronCore` and its fit, the eddy branch, `Cell`, `ResistanceWire`,
  the resistors and data, the meters as parts (after E-K, E-Cell, E-W, E-D4, E-M4);
- **R-E4b** the magnetostatic solver (after E-B, if built);
- **R-S4a** the DC worlds s24, s25, s27;
- **R-S4b** s46, with the iron core's hypothesis (§2.1) among its questions.
Processing per finding in `RESPONSE.md` by other agents.

**Steps** (Docker, `--memory` ≤ 8g, `LFPHYS_NO_GPU=1`, containers `lf-ex4-<step>-*`, never port 8479 or `lf-viz`, stop
by name, no e-mail in requests, every value read and quoted from its source; shared files load-merge-sorted-written):

| step | owns | after | done when | agent-days |
|---|---|---|---|---|
| **E-K** iron core | `circuit_devices.py` (`IronCore`, `LD_KIT`, the `Transformer`'s third core kind), `tests/test_iron_core.py` | now | §2.7's core tests; the fit's residuals stated | 2.5 |
| **E-B** magnetostatics (owner's q. 1) | `core/em/magnetostatics.py`, `tests/test_magnetostatics.py` | E-K | §2.7's magnetostatic tests; the U-core's inductance matrix against the printed air inductances | 4 |
| **E-Cell** | `circuit_devices.py` (`Cell`, `CELLS`), `tests/test_cell.py` | now | E91 sheet read; figs digitised; §2.7 | 1.5 |
| **E-W** wires | `circuit_devices.py` (`ResistanceWire`), `core/data.py` (ISOTAN, CuZn37 with a read TCR), `tests/test_resistance_wire.py` | now | §2.7 | 1 |
| **E-D4** parts | `circuit_devices.py` (PR02, WIMA MKS 4, a rheostat), tests | now | every value quoted and read back | 1.5 |
| **E-M4** instruments | `instruments_electric.py` (meters as parts, the AC band note, the earth, the micrometer), tests; s26 re-run bit-for-bit | now | the manuals' earth statements quoted; s26's atlas identical | 1 |
| **F-S4** schematic kinds | `player/js/schematic.js`, its Node tests, `RULES.md` §10 (a line) | now | the toy draws the new kinds at 1280 and 390 px | 1 |
| **W46** | `visualizations/s46_oscillating_circuit/**` | E-K, E-D4, E-M4, F-S4 (E-B for «yoke removed») | every way of §3 asserted; budgets measured | 3.5 |
| **W24**, **W25**, **W27** | their folders | E-W, E-D4, E-M4, F-S4; E-Cell for W27 | every way of §4 asserted | 2 + 1.5 + 2 |
| **I4** integration | `planned.json` (S24, S25, S27, S46 built; the AQA/AP anchors), `STATUS.md` (a new V-item; V55 (x) closed), `lfphys/PLAN.md`, `LAYERS.md` §3, READMEs EN/RU, `news.json` («new»), catalogues, `docs/images/`, this design's notes after the implementation | the worlds | full suites green; the site built and checked; EN/RU browser checks | 1.5 |
| reviews and processing | `reviews/2026-xx-xx_EX4_*` | as above | every finding fixed or rejected with evidence | 4 + 3 |
| **total** | | | | **≈ 31** (≈ 27 without E-B) |

**Order**: (1) E-K, E-Cell, E-W, E-D4, E-M4, F-S4 in parallel (disjoint files), E-B after E-K if approved → R-E4a;
(2) W46 → R-S4b → **the first deliverable: S46** (about 12 agent-days in); (3) W24, W25, W27 in parallel → R-S4a;
(4) I4. A report to the owner after each delivered part (in Russian, the status per item); the site deployed only on the
owner's go.

## 10. Notes after the implementation (2026-12-10)

Written at the integration step I4 after the steps E-K, E-B, E-Cell, E-W, E-D4, E-M4, E-H, F-S4, W46, W24, W25, W27
and the reviews R-E4a, R-E4b, R-S4b, R-S4a (2026-12-07 … 2026-12-10); the text above is kept as it was, except where a
dated note marks a number or a statement. Every open item is in `STATUS.md` V56.

**The owner's answers.** On 2026-12-07 «по всем вопросам - ок» (§8: the five recommendations); on 2026-12-09 «2. да»: the
core keeps the energy-based dry-friction model instead of §2.1's Jiles–Atherton (`AGENTS.md` §1). S46's iron numbers are
the model's prediction and hypotheses until LD's core is measured.

**What was built against §9.**

| step | built | deviation, with its reason |
|---|---|---|
| E-K | `theories.models.iron_core` | the energy-based model, not Jiles–Atherton (§2.1's dated note); Rayleigh's law below 50 A/m added after review R-E4a K1 (the fit's grid had left the core lossless below 5 A/m [error in earlier]) |
| E-B | `core.em.magnetostatics` | the finite integration technique with a scalar potential and a «T field» source (no cancellation in iron), not §2.1's reduced potential with a Biot–Savart source; the graded far grid's floor and a measured memory envelope (`memory_estimate`, refused above 6 GB) after review R-E4b N1, N6 [errors in earlier] |
| E-Cell | `theories.models.cell` | its own module, not `circuit_devices.Cell`; E(0) refitted to fig. 10's first pulse and the DC point the rested cell after review R-E4a C1, C2 [errors in earlier] |
| E-W | `theories.models.resistance_wire`, `core.data_alloys` | their own modules, not `circuit_devices` and `core.data` |
| E-D4 | `theories.models.circuit_parts` | its own module; the PR02 refused at the film's 250 °C and past the runaway (review R-E4a P1 [error in earlier]); the MKS 4 with `losses="sheet"` or `"typical"` and dielectric absorption (P2, P3) |
| E-M4 | `instruments_electric`: `MeterPart`, `Display`, `earth_bonds`, `Micrometer`, the 87V's AC table and valid fractions | the AC volts table re-read from the bordered Calibration Manual Supplement (below) [error in earlier]; the valid fractions per range 3 %, 5 % (400 mA), 15 % (10 A) (review R-E4a M1 [error in earlier]); the micrometer's band ±7 µm (M2) |
| E-H | `theories.approx.circuits`: the commit hook, events at breakpoints and t0, every crossing, shooting refused for a held state | — |
| F-S4 | `schematic.js` kinds `inductor_core`, `transformer_core`, `cell`, `resistance_wire`, `rheostat`, `switch2`, `earth` | IEC 60617 symbol ids from the database's search summaries, not confirmed in a browser (`STATUS.md` V56) |
| W46, W24, W25, W27 | the four worlds | below |
| (review R-S4a D4) | `circuits._dc_balanced(…, iabstol)`: a per-node floor at the solver's absolute current tolerance | W27's first proposal (a floor scaled by every row's largest term) did not lift S27's refusal and admitted a weak node volts off [error in earlier] |

**The loop, re-read** (step E-K, `explore_EX4_2026-12-07/ek_core_loop_dense.txt`, the outlines densified; §2.1's
table was read per 0.01 T bin): coercivity −80.4 and +80.5 A/m, remanence +0.3545 and −0.3544 T, area 395.4 J/m³ per
cycle, the initial curve's largest μr 2577 at 106.5 A/m, μr 2539 at 120 A/m (the sheet's «approx. 2200» stays 15 %
below its own curve).

**The cell** (§2.2, §4.3; step E-Cell and review R-E4a C1, C2): the fresh E91 at 21 °C has E(0) = 1.6145 V, R0
0.0830 Ω, r(0.1 s) 0.1373 Ω, r(1 s) 0.1886 Ω, r(60 s) 0.196 Ω; on 10 Ω it reads 1.6004 V at 1 ms and 1.5845 V at 1 s
(§2.2's estimate 1.4551 V on the bulletin's example cell, E 1.4861 V, r 0.214 Ω constant [error in earlier]); a 0.03 Ω
short at t0 draws 14.28 A. «About 1.5 volts» is a round figure that the handbook's own curves contradict (1.581–1.593 V);
the published 1 s resistances (fig. 10: 0.130 and 0.155 Ω) and fig. 2's 0.137 Ω at 100 ms cannot both hold for an RC
network (stated in `cell.ABOUT["conflicts"]`).

**The 87V's AC volts** [error in earlier] (§2.4, §3.3 way 6; step E-M4): the table was read from the unbordered Detailed
Specifications (2005), where the 60 V row's cells are not marked; the bordered Calibration Manual Supplement (PN
2102915, Issue 4, 11/08, Table 2) and the Users Manual's Table 10 specify 600 mV, 6 V and 60 V to 20 kHz, 600 V to 2.5
kHz, 1000 V to 1 kHz, and add 12 counts below 10 % of range in the 5–20 kHz column only. At 3 kHz the 6 V and 60 V
ranges are specified; the AC amperes are specified at 45 Hz–2 kHz. The correction changes the accuracy of 48 `U_ac_err`
and 45 `U_src_err` points of S32 (EX3's values [error in earlier]); s32 is re-recorded with EX4 (`STATUS.md` V56).

**S46** (`s46_oscillating_circuit`; the design's estimate → the world's computation; the W46 notes have every atlas):

| where | design | the world | tag |
|---|---|---|---|
| §3.1 `free` (1 µF, 5 V, the air coil) | 838.55 Hz, τ 7.58 ms, Q 19.97, 4.27 V after one period, 1.04 V after ten | 838.3 Hz, τ 6.9 ms, Q 18.2 (the loop's R_s and the film's losses included), 4.2 V after one period, 0.9 V after ten | [neutral] |
| §3.1 `iron` | the period near 16–21 ms with 1 µF | on the closed core with 10 µF: 53.2 ms, shortening to 50.9 ms as the swing decays; the field stays below 24 A/m, under the 26 A/m where LD's loop begins: the model's prediction | [weakens] |
| §3.1 `transformer` (250 : 250) | U2/U1 1.000 / 0.893 / 0.455, I1 73 mA / 0.84 A / 2.62 A (open / 10 Ω / 1 Ω; no leakage) | 0.968 / 0.655 / 0.101, I1 0.070 / 0.640 / 0.905 A (the 3-D leakage, the supply's impedance, the hysteretic core) | [error in earlier] (the design's phasors had no leakage) |
| §3.2 Explore | «Free oscillations» 108, «Resonance» 72 (25–41 frequencies), «Transformer» 120, «Power line» 16 | 72 (series R 0 or 47 Ω: the 10 Ω left out for the CPU budget), 48 (the iron sweep 17 frequencies upward from rest, the air 41), 120; **«Power line» not built** (not recorded in the W46 notes) [2026-12-12: built by the owner's «2. достроить» (step W46b), then replaced by LD's own VP3.4.5.8 on the owner's «заменить» after review R-S4c P3: 24 points, 5 refused (the lamp burns out); row «§3.2 «Power line»» below] | [weakens] |
| §3.3 Lab | parts 1–3: 480, 28, 96 | part 1 40 points (an axis over 15 frequencies; its frequencies by the capacitor), part 2 28 (an axis over the ring's peaks), part 3 96 (the voltmeters only), part 4 new, 24 (the currents under load) | [neutral] |
| §3.3 way 4 | Q of the loop 3.19 | 3.14 from the exact half-power band | [error in earlier] (review R-S4b P3: the grid's 3.6 first) |
| §3.3 way 6 | 3 kHz with the 87V's volts | the AC amperes above 2 kHz with 0.1 µF (way 6 replaced) | [error in earlier] (above) |
| §3.3 way 8 | 0.893, 0.455, 3.36 | 0.655 (0.651–0.659 over the leakage's ±1.46 %), 0.101 (0.099–0.102), 250 : 1000 at 100 Ω 1.98 (1.96–2.00) | [error in earlier] |
| §3.3 way 9 | 1.17 A, 106 % of the supply's rating | 1.037 A at l_e 0.48 m; 0.925 A at 0.41 m and 1.156 A at 0.56 m (the loop's unprinted path length) | [weakens] |
| §3.3 way 10 | U1 at the supply reads higher by the leads' drop | not measurable: 8.98 against 8.97 V, inside ±0.09 V (two 0.5 m leads drop 0.03 V at 0.9 A, only its in-phase part changes the rms) | [error in earlier] |
| §3.3 way 11 | 43.1 V | 41.7 V | [neutral] |
| §6 budget | ~8.5 MB, ~5 h of CPU | 12.2 MB (0.2 MB over the 12 MB target), about 1.8 h of CPU [2026-12-13, with «Power line»: 12.51 MB by `site/check.py`'s count (the recordings' and atlases' files; 0.51 MB over the 12 MB target, the limit 25 MB), 1.9 h of CPU (the build of 2026-12-13, rec5: wall 33 min at four jobs); the line atlas 24 points (5 refused), 0.35 MB (its points carry the filament's life range: the owner's choice of 2026-12-13), 663 s of CPU] | [weakens] (size), [useful] (CPU) |
| §3.2 «Power line» (2026-12-12, W46b) | transmission {direct; 250 : 1000 up, 1000 : 250 down} × line {0, 10, 47, 100 Ω} × lamps {1, 2} with «the 12 V lamp»; at 47 Ω direct «a fraction of the supply's 10.9 V», through the transformers «most of it» | LD's own VP3.4.5.8 (the owner's choice after review R-S4c P3): transmission {direct; 1 : 4; 1 : 8} × a resistor {0, 10, 47, 100 Ω} in each conductor × supply {6, 8 V}, one 2.5 V 0.1 A lamp (its filament at an assumed 2500 K); 24 points, 5 refused (the lamp burns out); LD's three observations reproduced (47 Ω: 1.34 V directly at 8 V, 5.39 V through 1 : 4 at 8 V, 4.92 V through 1 : 8 at 6 V, burnt through 1 : 8 at 8 V). The first build's 12 V 5 W variant (at 47 Ω 2.46 against 5.90 V; «most of it» about half; the transformers losing at 0 and 10 Ω) replaced. 2026-12-13 (reviews R-S4d, R-E4c; the owner's choice «Срок жизни нити»): the over-driven filament's evaporation life is an order-of-magnitude estimate shown as a range over the assumed rated temperature 2300–2700 K (LD's 1 : 4, 47 Ω, 8 V: melting at once to 12 min; 1 : 8, 47 Ω, 6 V: 9 s to 37 min); 14 of the 19 shown points carry «a real bulb may burn out»; the ratio to the rated life is the robust number; LD gives no warning for its 1 : 4 step at 8 V (an open question) | [weakens] (the design's bench), [useful] (LD's observations) |

**S24** (`s24_ohms_law`; the W24 notes): §2.3's estimates computed by the engine's `ResistanceWire`: brass 40.4 °C
(+3.5 %) steady at 2 A, 63.6 °C (+7.4 %, thermal time 7.9 s) at 3 A; the 0.35 mm constantan 93.1 °C at 1 A and 249.7 °C
at 2 A (R −0.24 %; 3.1 s); the 1.0 mm constantan 46.8 °C at 2 A (27 s) [neutral]. §4.1: Watch «brass up to 3 A, its line
bending by about 8 %» → on 1 V (2.46 A) +4.1 % in 30 s (47.5 °C), on the 3 A limit +7.2 % at 30 s; «0.35 mm at 2 A some
260 °C» → 250 °C (the 15 V range's 2 A limit); Explore 96 points (one refused: 10 Ω on 6 V, the film past 250 °C); Lab
part 1 576 points (the ammeter in series or across × mA or A input; 4 refused), part 2 112 with the held ohmmeter and the
micrometer, part 3 66 (PHYWE 06114-03 100 Ω on 4 V, loads PR02 10 / 47 Ω) [neutral]. Way 1 +4.8 %, +289 %; brass +8.4 %,
+529 % at 30 s [neutral]; way 3 0.7 ± 0.2 Ω with the two copper leads (2 × 0.0172 Ω), REL not modelled [error in earlier:
the leads change the display]; way 5 +6.4 % between the 1 s and 30 s readings, +7.2 % over R20 at 30 s; way 6 250 °C in
Watch only (part 2's grid ends at 3 V) [weakens]; way 8 at 3 V 0.45 s, at 6 V 6–7 ms, at 1–2 V (0.54–1.1 A) no clearing
time on the sheet's curve (it ends at 1.235 A, 293 s); way 9 e.g. 10 Ω on 4 V through the mA input 1.14 W, 106 °C,
9.30–10.72 Ω with ±5 %. New ways 10–14: a 2 W PR02 above its rating (events; 6 V refused), the mA input on large
currents (OL with the computed reason), the supply's current limit, the voltmeter in series, the rheostat's divider
reaching 0 against the series connection's 36 mA. §6 budget ~3 MB → 4.57 MB, 294 s of CPU [neutral].

**S25** (`s25_connections`; the W25 notes): Explore 288 → 675 points (3 × 3 × 5 × 5 × 3: a voltmeter «not connected»,
the ammeter's places named by resistor, the µA input, which makes the kΩ and MΩ currents readable), 396 built and 279
refused; at a fixed 3 V and static (the 10 Ω pair in parallel at 6 V would put 3.5 W into a PR02, film 285 °C). Way 1:
10 Ω + 20 Ω on 6 V, 1.998 + 3.995 = 5.993 V against 5.993 V (the set is 10/20/47 Ω; the design's «two 10 Ω» are not in
it); way 2: 2 × 1 MΩ, 2.857 V each at 6 V, the sum −4.77 % (−4.73 … −4.77 % at 3/6/9 V), 100 + 200 kΩ −0.65 … −0.67 %
(the mid set is 100/200 kΩ); way 3: 0.2530 + 0.1369 = 0.3899 A against 0.3529 A (+10.48 %); way 4: 0.447 A against
0.446 A (+0.2 %, inside ±0.009 A); the Lab grids 54, 162 and 540 points (more supply settings; the parallel pair's supply
0.5–3 V); a Watch «story» added; budget ~1.5 MB → 3.18 MB, 0.18 h of CPU [neutral]. The PR02's tolerance ±5 %, one for
the kit with S24 and S27 (review R-S4a X1).

**S27** (`s27_emf_internal_resistance`; the W27 notes):

| where | design | the world | tag |
|---|---|---|---|
| §2.2, §4.3 | E = 1.4861 V, r = 0.214 Ω constant (the bulletin's example cell) | the fitted E91: E(0) 1.6145 V, R0 0.083 Ω, r(0.1 s) 0.137, r(1 s) 0.1886, r(60 s) 0.196 Ω | [error in earlier] (R-E4a C1) |
| §2.2 | 10 Ω: 0.1446 A at 1.4551 V | 1.6004 V at 1 ms, 1.5845 V at 1 s; on the bench (+0.064 Ω) 1.5847 V, 0.1575 A | [error in earlier] |
| §2.2 | 1 Ω: 1.162 A at 1.237 V | 1.41 A at 1 µs, 1.288 A and 1.371 V at 1 s | [error in earlier] |
| §2.2, way 4 | short through the A input 5.34 A, r = E/I 0.278 Ω (+30 %) | 10.9 A at 1 µs, 6.33 A at 1 s, 5.6 A at 60 s; E/I 0.255 Ω (+35 %); (E − U)/I 0.190 Ω | [error in earlier] |
| §2.2, way 5 | through the mA input 0.725 A (+857 %), «OL» | 0.84 A at 1 µs, 0.80 A at 1 s, «OL»; the fuse does not clear (below 1.235 A) | [error in earlier] (numbers); the outcome stands |
| way 2 | r + 0.03 Ω (+14 %); mA r + 1.8 Ω (+841 %) | slope −0.236 Ω (+25 %: the first lead's 0.017 Ω is in the voltmeter's span too); mA −2.004 Ω (+963 %), 0.5 Ω refused (OL) | [error in earlier] |
| way 3 | late readings: a larger r, «the line's intercept below E» | r +26 % at 60 s; the intercept 1.621 ± 0.004 V, not below E (U(I) bends: E(Q) is steeper beyond 0.02 A·h) | [error in earlier] (the intercept) |
| way 6 | the supply 0.82 mΩ | 0.72 mΩ at 1.5 V ((0.01 % + 2 mV)/3 A); the 3 A limit at the short | [error in earlier] (0.82 mΩ is at 4.5 V) |
| way 8 | the largest power at R ≈ r plus the leads, a few tenths of an ohm | the fresh cell ≈ 0.25 Ω, below the rheostat's 0.5 Ω (P rises to 0.5 Ω); the artificial cell at 5 Ω (≈ 4.95 Ω) | [useful] |
| §4.3 Explore | temperature {−20, 0, 20, 40} °C | {−20, 0, 21, 40} °C (the handbook's discharges «at 21C», the model's reference) | [neutral] |
| §4.3 | loads «a rheostat or PR02» | one PHYWE 06112-03 rheostat (33 Ω, 2.2 A) at 20 … 0.5 Ω (a PR02 of 0.51 Ω would run at 2.3 W, over its 1.2 W) | [neutral] |
| §4.3 Lab part 2 | «the voltmeter alone (E), then the ammeter as the short» | one set-up: the voltmeter on the terminals read before the switch closes (E) and kept on (U), the ammeter alone in the loop; r = E/I and (E − U)/I | [useful] |
| §6 | ~1.7 MB, «the DC worlds in minutes» | 1.88 MB, 154 s of CPU | [neutral] |

New ways: 9 (readings 10 ms after the closing: the displays lag), 10 (the A input on the artificial cell's currents:
±4 mA against the mA input's ±0.5 mA), 11 (the rheostat's lowest settings pass its safety note and its rating, marked
by events; review R-S4a P3).

**Magnetostatics** (§2.1 «Optional», §2.7, §3.1, §3.3; review R-E4b): the leakage L_σ ≈ 2.55·10⁻⁷ H × N² per winding is
the solver's, verified per section against 2-D estimates; the textbook window formula gives 13 times less (most of the
leakage is outside the window), so it is a computed hypothesis until a loaded ratio of LD's kit is measured (LD P3.4.5.2,
said to compare a «hard» and a «soft» transformer, returned 404: a lead). The published loop's H = N i/l_e has an
unprinted l_e: the 1-D model with the centre line (0.48 m) reproduces the loop by construction, while the 3-D model with
the same curve gives the frame's effective path (about 0.41 m: +17–19 % flux in linear iron, 9–25 % with the nonlinear
curve), so the magnetising branch comes from the 1-D model with l_e ∈ {0.41, 0.48, 0.56 m} as a sensitivity. The far
grid's floor (~1e-3 at growth 1.3, measured per result at 1.15) and the memory model (~1.6 kB per node plus ~1.6 kB per
octant of nonlinear iron, refused above 6 GB) are in the module's docstring. S46 tabulates its 3-D results offline
(`engine/ms_table_data.py`): one first-order rule over three grids, the leakage's uncertainty 0.8–1.5 % (review R-S4b
T1).

---

## Appendix A. Computations made for this design (2026-12-07)

| script | output | what | CPU |
|---|---|---|---|
| `ex4_core_loop.py` | `ex4_core_loop.txt` | the U-core's loop and initial curve from the instruction sheet's vector outlines: the axes' ticks, the three curves' centre lines, coercivity, remanence, the loop's area, μr along the initial curve, the digitised points | seconds |
| `ex4_s46.py` | `ex4_s46.txt` | (A) the air LC ring by the engine's transient against its closed form; (B) the driven series RLC by the engine's AC analysis (ideal source, 50 Ω, 50 Ω + 10 Ω) against the closed forms; (C) the iron-cored coil's amplitude permeability, inductance, period, the loop's energy against the stored energy, for both core heights; (D) the demountable transformer on the Block VC 10/1/9 by phasors: flux and magnetising current per primary, U2/U1 under load (no leakage) | ~1 min |
| `ex4_dc.py` | `ex4_dc.txt` | S24 wires' resistances, the voltmeter's two places with the 87V's inputs, the ohmmeter, the wires' temperatures (Churchill–Chu, rough air properties: an estimate); S25 loading and the moved ammeter; S27 the cell's U(I), the short circuit, the lab supply | seconds |
| `quotes_check.py` | `quotes_check.txt` | every «…» of this design searched in the downloaded texts | seconds |

## Appendix B. Sources checked for this design

The list with URLs and sha256 prefixes is `explore_EX4_2026-12-07/sources_checked.txt`. Read and used: the FRP OOO 7–9
and SOO 10–11 «Физика» (базовый уровень, 2025); AQA 7408 specification v1.3; the College Board's AP Physics 2 and AP
Physics C: E&M course and exam descriptions; LD Didactic's instruction sheet 562 11 and the shop pages of 562 11,
562 13, 562 14, 562 15, 562 16, 562 18, 562 21, 517 011, 517 021 and the experiment P3.4.5.4 (CASSY Lab 2 text; its
measured curves are not printed as numbers); 3B Scientific's resistance apparatus 1009949 page; Isabellenhütte ISOTAN
data sheet; Matthey's CuZn37 data sheet; Vishay PR01/PR02/PR03 data sheet; Energizer's «Battery Internal Resistance»
bulletin and alkaline handbook; PhET's model notes (CCK, Resistance in a Wire, Faraday's Electromagnetic Lab); IOP
Episode 121. Downloaded and not used: Aurubis's CuZn37 sheet, PHYWE's LEP 4.4.01 «Transformer» and a TCU transformer lab
(figures as images, no tabulated values). Not obtained, no value taken: the Energizer E91 data sheet, the IB subject
brief, LD's rheostat 537 34 page, Wieland's CuZn37 sheets, LD's other experiment PDFs (the server refused them
without a page's token). Not read (named for the steps): Jiles & Atherton 1986, Churchill & Chu 1975, Mungan
EJP 2026, the AFG1022's and TDS2002B's statements on their earthed returns.
