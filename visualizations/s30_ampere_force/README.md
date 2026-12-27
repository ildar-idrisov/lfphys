# s30 — The Ampère force, the electric motor, the Lorentz force

**English** | [Русский](README.ru.md)

A school demonstration and laboratory work (grade 8: «Действие магнитного поля на проводник с током. Электродвигатель
постоянного тока.», the labs «Изучение действия магнитного поля на проводник с током.», «Конструирование и изучение
работы электродвигателя.», «Измерение КПД электродвигательной установки.»; grade 11: «Сила Ампера, ее модуль и
направление.», «Сила Лоренца, ее модуль и направление. Движение заряженной частицы в однородном магнитном поле. Работа
силы Лоренца.», the demonstrations «Отклонение электронного пучка магнитным полем.», «Взаимодействие двух проводников с
током.», the lab «Исследование действия постоянного магнита на рамку с током.»; AP Physics 2, topics 12.2 and 12.3; AQA
7408, 3.7.5.1 with «Required practical 10: Investigate how the force on a wire varies with flux density, current and
length of wire using a top pan balance.», 3.7.5.2, 3.12.1.3). A wire between magnets on a balance, a coil between the
poles and the motor made of it, a motor that lifts a weight, an electron beam bent into a circle, two wires that pull at
each other, a wire on strands that swings out of a magnet. The fields are those of real magnets with their iron and of
real coils, solved or integrated by the engine; the forces are taken on the currents in them. F = I·B·L, −N·I·A·B·sin θ
and the field of an endless wire stand beside the computed numbers as comparisons and are never what is drawn. There are
no law parameters.

Design: `../../lfphys/sources/explore_AB3_2026-12-25_design.md` Part C (step W30). The engine steps under it are E-MAG,
E-LOR and F-S6.

**Which way.** Left hand: the field into the palm, the fingers along the current, the thumb shows the force. In every
section seen along the wire ⊗ is a current away from the viewer, the field goes to the right, and that current is pushed
down. For electrons the current is opposite to their motion: they turn the way opposite to a positive charge. The
balance shows the reaction: the wire pushed up, the magnets pushed down, the display positive.

## 1. The screens

### Watch «The wire swings» (27 s, 20 fps, in real time)

3B Scientific's conductor swing in its magnet, pole pieces 50 mm wide along the wire: at 0.5, 1, 2 and 6 A it comes to
rest 10.1, 13.6, 17.0 and 23.5 mm out. Six times the current of 1 A gives only 1.7 times the deflection, because the
wire leaves the field: out there an ampere is pushed with 16 % of the force in the middle. Then 1 A the other way.

### Watch «The model motor starts» (27 s, 20 fps, 50 times slower)

The model motor's coil, 3 A, let go at 90° from its dead point (the coil's plane along the field): half a turn in 134 ms,
a turn in 204 ms (friction 0.2 mN·m, assumed). Let go at the dead point it does not start; with a flick of 200 turns a
minute it does. No speed of the running motor is offered: it hangs on the friction, which no maker prints.

### Watch «The coil current is raised» (27 s, 10 fps)

Electrons of 300 V in a fine beam tube while the coils' current rises to 2.7 A: straight into the glass, closed into a
circle from 1.13 A, 100 mm wide at 1.55 A, 60 mm at 2.60 A. The speed along the path does not change.

### Explore «Force on a wire» (280 points: a wire or a 2 cm loop at 90, 60, 30, 0° × 0–6 A × both ways × one or two magnets a side × the magnets 40 or 25 mm along the wire)

The force, the balance, B along the wire and its area ∫B dl, the wire from the side with the force on each stretch, the
loop from above with its force against the angle.

| magnets a side, their length along the wire | B at the middle, mT | ∫B dl, mT·m | effective length, mm |
|---|---|---|---|
| 2, 40 mm | 63.3 | 2.782 | 43.9 |
| 2, 25 mm | 62.8 | 2.067 | 32.9 |
| 1, 40 mm | 28.2 | 1.306 | 46.3 |
| 1, 25 mm | 27.7 | 0.999 | 36.0 |
| 2, 40 mm, the wire 5 mm above the middle | 59.5 | 2.625 | 44.1 |
| 2, 40 mm, 10 mm above | 48.2 | 2.150 | 44.6 |

6 A through the first gives 16.7 mN and 1.70 g. F/(I·L) with the magnets' length reads 69.5 mT there and 82.7 mT with
the magnets turned, for a field of 63 mT in the middle of both: the field reaches past the magnets' ends, so their length
is not the length of wire in the field. The two forces differ by 1.35 times, the lengths by 1.6.

The loop's force against its angle, as a share of that at 90°, one magnet a side: 0.916 at 60° and 0.587 at 30° for the
side of 2 cm, 0.878 and 0.521 for 1 cm, where the sine is 0.866 and 0.5: as the side turns towards the magnets its ends
come into a stronger field. In an even field the shares are the sine (a test).

### Explore «Coil between poles» (24 points: flexible leads, a commutator, its brushes turned by 45 or 90° × 1–3 A × the magnets 40 or 25 mm along the shaft; the axis is the coil's angle, by 5°)

The forces on the coil's two sides, the commutator, the torque over a turn, and beside it the same coil in a uniform
field, −N·I·A·B·sin θ with the current in the coil itself: angles and torques count counterclockwise, the current is
positive when it runs right-handed about the normal, and such a torque turns the normal towards the field. The commutator is
drawn at the end of the shaft nearer to the viewer: a current that goes round the other way would mean the far end.

| 10 turns, 3 A, magnets 40 mm along the shaft; torque in mN·m at | 90° | 60° | 45° | 30° |
|---|---|---|---|---|
| in the magnets' field | 1.15 | 0.69 | 0.34 | 0.10 |
| the same coil in a uniform field | 0.94 | 0.81 | 0.66 | 0.47 |

(The angle goes from the field to the coil's normal; 0° is the dead point, the coil's plane across the field.) The
torque is bunched round 90° and nearly gone 30° from the dead point, because the coil is about as wide as the magnets
are high. So the motor starts by itself only from 30°, 37° and 48° on against a friction of 0.1, 0.2 and 0.4 mN·m
(assumed), far more than the commutator's own ±15°: that is what the flick is for. It must not be let go too late
either: past 126°, 110° and 77° it gathers too little speed for the next dead point. So against 0.4 mN·m the coil let go
at 90° stops after 0.28 of a turn and runs only from between 48° and 77°. Where the friction leaves no such angle the
screen says what the coil does in place of a number, and the panel «How we know this is right» why: at 1 A 0.4 mN·m is
more than the torque at any angle, and against 0.2 mN·m the coil moves and stops before a whole turn. The mean torque
over a turn is 0.455 mN·m; brushes turned by 45° take 15 % of it, by 90° all of it; with flexible leads it is nothing.
The forces drawn are those on the two long sides. The coil's ends, where the field spreads past the magnets, take about
1/9 off the sides' torque at 90° (in an even field nothing). A small torque the other way near the dead point hangs on
where the turns lie and is not claimed.

### Explore «Motor lifts a weight» (25 points: 4, 5, 6, 8, 12 V × 20–200 g)

PHYWE's 12 V motor winds up a thread. The current against the time with the displays of the ammeter (four a second), the
efficiency in steady motion against the weight.

| steady efficiency, % | 20 g | 50 g | 100 g | 150 g | 200 g |
|---|---|---|---|---|---|
| 4 V | 33.8 | 34.6 | 12.1 | stands | stands |
| 5 V | 36.6 | 41.6 | 26.1 | 3.3 | stands |
| 6 V | 38.5 | 46.3 | 35.4 | 17.3 | stands |
| 8 V | 40.8 | 52.1 | 47.1 | 34.8 | 20.2 |
| 12 V | 43.1 | 57.9 | 58.8 | 52.3 | 43.5 |

**How sure these are.** The motor's sheet gives two points of one line, rounded, and does not say how its friction grows
with the speed. Over every motor that prints this sheet the efficiency at 100 g is 7–21 % at 4 V, 22–34 % at 5 V and
32–43 % at 6 V: the band is on the screen, and the 4 V run says little. The drum's radius, 7 mm, is taken from a
photograph: with 9 or 5 mm the 6 V run would have 25.5 or 43.3 %. The winding's 7.64 Ω follow from the sheet's two points
and are open within 7.34–8.21 Ω. The weight each voltage just holds: 121, 157 and 193 g at 4, 5 and 6 V. The current of
steady motion depends on the weight and not on the voltage; the speed depends on both: at 6 V the thread runs at 1.80, 0.97
and 0.44 m/s with 20, 100 and 150 g.

The motor's page prints «voltage range: 6...24 V», the maker's experiment «In these experiments only a voltage of 4...6 V
is applied to the motor»: the runs at 4 and 5 V rest on the experiment, and the lab stays inside its 4 to 6 V.

### Explore «Electron beam» (276 points: 0–3 A × 200, 250, 300 V × the coils' axis to the north or the south, the current reversed, one coil the wrong way round)

3B's fine beam tube in its pair of coils, in Moscow, the coils' axis on the magnetic meridian. The coils give 0.744 mT/A in
their middle (their two sheets' formulas: 0.756 and 0.743); the Earth's field is 16.6 µT along the ground and 50.4 µT down.

| coil current, A, for a circle of | 60 mm | 80 mm | 100 mm |
|---|---|---|---|
| 300 V, axis to the north / the south | 2.60 / 2.65 | 1.95 / 1.99 | 1.55 / 1.60 |
| 250 V | 2.37 / 2.42 | 1.77 / 1.82 | 1.42 / 1.46 |
| 200 V | 2.12 / 2.16 | 1.58 / 1.63 | 1.26 / 1.31 |

At 300 V the electrons run at 10.27 thousand km/s; the circle clears the glass from 1.13 A (north) or 1.18 A (south).
Beyond the glass there is no beam. The time of a turn hangs on the field, not on the voltage. How bright the beam is, is
not computed. The arrows of the speed and of the force are to scale. With one coil the wrong way round the coils' fields
cancel in the middle only: at the gun, 60 mm off the axis, a field along the radius is left, and by the glass it has carried
the beam 8.4 mm out of the picture's plane at 300 V and 1.5 A, 17.0 mm at 200 V and 3 A, towards the viewer; the screen says
so. The path of a positive charge (the same mass and speed) is computed as well and ends at the glass.

### Explore «Two wires» (56 points: 5–20 A × 4–20 mm between the centres × both currents one way or opposite)

LD's two wires of 0.30 m. At 20 A: 5.92, 4.72, 2.32 and 1.12 mN at 4, 5, 10 and 20 mm, 1.3 to 6.4 % less than the same
stretch of endless wires.

### Lab work (a bench: nothing hidden, nothing judged; the task sheet: four FRP labs and two demonstrations)

* **Part 1 «The force on a wire, by a balance»** (20 points: ten set-ups × both ways; 1–6 A). The force per ampere: 2.78 mN
  (magnets 40 mm along the wire), 2.07 (25 mm), 2.62 and 2.15 (5 and 10 mm above the middle). The balance's ±0.035 g is 2 %
  of the 6 A reading and 12 % of the 1 A one. A thin wire of 0.376 mm (28 swg) between rigid clamps grows hot (82 K above
  the room at 6 A), lengthens and bows by 0.8, 1.6, 2.3 and 4.8 mm at 1, 2, 3 and 6 A, so its force differs from the
  straight wire's by −0.1, −0.4, −1.0 and −4.6 % when it is pushed up and by −0.2, −0.7, −1.4 and −5.4 % when it is pushed
  down; clamps that give way make it less. (At 6 A, pushed up, its middle stands in 59.8 mT.) A zero 0.02 g off goes into
  the slope of a line through the origin and into the intercept of a free one. The force of the 2 cm loop at 30°, divided by
  the sine, is 17 % more than at 90°, that of the 1 cm loop 4 %; but at 6 A the two read 0.19 g and 0.09 g, so with the
  balance's ±0.035 g one reading tells neither from the sine.
* **Part 2 «The torque on a coil»** (the points of the Explore screen): the balance under an arm of 50 mm.
* **Part 3 «The motor made of it»** (32 points: let go at 90, 50, 30, 0° × at rest or flicked × the brushes in their place
  or turned by 45, 90, 180°). At rest it runs from 90° and 50° and not from 30° and 0°; flicked, from all four. With the
  brushes turned by 45° the commutator's gap lies from 30° to 60°: at rest the coil then runs from 90° only, flicked from
  all four, more slowly. Turned by 90° they drive it forward and back alike: it runs from nowhere. Turned by 180° they drive
  the coil let go at 90° the other way; let go at the other three angles it stands within a fifth of a turn. A degree more
  or less in the hand changes none of this.
* **Part 4 «The efficiency of a motor that lifts a weight»** (30 points: 4, 5, 6 V × five weights × the motor cold or its
  winding 20 K warmer). By the settled meters and the clock the student finds 30.6 % at 6 V and 100 g, between the whole
  lift's 27.9 % (the start takes more current than the settled meter shows) and the steady 35.4 %. A hand's 0.2 s are a
  fifth of that lift.
* **Part 5 «The specific charge of the electron»** (36 points: three voltages × three marks × four ways of the coils; the
  current by 0.02 A). e/m from the slope of 2U against (B·r)², in 10¹¹ C/kg:

  | B by | axis to the north | to the south | their mean |
  |---|---|---|---|
  | the tube's sheet, 0.756 mT/A | 1.735 | 1.652 | 1.693: 3.7 % low |
  | the coils' sheet, 0.743 mT/A | 1.794 | 1.708 | 1.751: 0.4 % low |

  The accepted value is 1.759. The maker's own table, with its 0.756 mT/A, gives 1.66 to 1.70. The supply's own voltmeter
  is of class 2.5 on a 500 V scale, ±12.5 V everywhere: 4 to 6 % of the voltage; the Fluke 87V beside it does better. The
  coils' sheet comes nearer because its constant is right to 0.12 %, while the tube's is 1.6 % too high, which alone makes e/m
  3.1 % low. What is left with either is the field, which falls off from the middle over the circle: about 1 % low.
* **Part 6 «The force between two wires»** (42 points: 4–20 mm × both one way, both reversed, opposite × the scale's zero
  true or 0.2 mm too high; 4–20 A). k in F = k·I²·L/r from the slope at 20 A, both currents one way and reversed averaged
  (the Earth's field pushes the lower wire with 0.1 mN at 20 A and drops out), in 10⁻⁷ N/A²:

  | way | k |
  |---|---|
  | r between the centres: the scale and the wire's diameter | 1.96 |
  | the scale's reading taken as r | 1.13 |
  | the wire taken as 1 mm thick, as LD's shop page prints | 1.57 |
  | the scale's zero 0.2 mm too high | 1.88 |

  Endless wires would give 2.00. The current is known by the supply's own display alone, ±0.34 A at 20 A (assumed from a
  supply of the same ratings), so k is known to 3.4 %; the 87V ends at 10 A. LD contradicts itself: «the wire centers now
  have the distance r = 2 mm» when the wires touch, and «Wire diameter: 1 mm»; both sentences stand on the task sheet, the
  bench takes 2 mm, and the student measures the wire.

## 2. What is computed, and how

* **The magnets' fields** (`engine/tables.py`, once, offline; `engine/table_data.py`): a quarter of the yoke solved with
  `core.em.magnetostatics`, the magnets as `PermanentMagnet`, every face on a plane of the grid, cells of 1 mm between the
  parts growing by 1.12 outside; kept only where a bench needs it, as a `FieldMap`: a cubic spline of each component, whose
  divergence (r.m.s.) is below 2 % of the gradient over each stored box and below 0.5 % where the conductors are. The
  field's lines drawn are lines of these solutions in the section through the middle.
* **The forces** (`engine/force.py`, `motor.py`): `force_on_current` along the wire, the loop's side, the coil's turns; the
  coil's torque I·dΨ/dθ from its linkage (`dc_motor.CoilTorque`), a run by `rotor_run`; the thin wire's shape by
  `clamped_wire.bow` with the temperature of `ResistanceWire`.
* **The lift** (`engine/hoist.py`): `dc_motor.hoist` in closed form; the meters by their manuals.
* **The beam** (`engine/beam.py`): `charge_orbit.trace` of the relativistic Lorentz force in the field of the two wound
  coils and the Earth's field (WMM2025) of the place.
* **Two wires** (`engine/wires.py`): the closed form for two finite wires; the lines of their field in the middle section.
* **The swing** (`engine/swing.py`): a point mass on strands, as the maker's sheet takes it, in the solved field along its
  arc.

## 3. How we know this is right («How we know this is right»)

* On every run: the force on the current against a second sum over its pieces; the balance times g against the force on the
  wire; the coil's torque by the forces on its wires against I·dΨ/dθ, and its sum over a turn, nothing without a
  commutator; the energy of the lift and the work in the motor's start accounted for; the motor's torque against the
  printed one; the electrons' speed unchanged along the path (a magnetic force does no work); the wires' closed form
  against the force in the other's field.
* The tests (`tests/test_s30_ampere_force.py`): each bench in a uniform field against its textbook formula; the solver
  without iron against two cuboid magnets in closed form; the stored fields against a coarser solve and against the numbers
  of a finer one (`engine/table_fine.py`); every direction by I dl × B and q·v × B; every table above, the captions and the
  numbers of this file in both languages; the checks that must be able to fail, on wrong numbers.
* The grid: with cells of 0.8 mm (0.4 mm at the pole pieces' edges, growth 1.10) the fields used differ from the stored
  ones by at most 0.2 % of the middle's field along the wire and by 1.2 % at the worst point near the coil and the loops
  (0.2 % r.m.s.), the force on the swing's wire by 0.2 %.
* Against measurements: one remanence, 1.12 T, set to 3B's own force at pole pieces 50 mm wide (it lies in the maker's 1.0
  to 1.3 T), gives 3.99 mN/A at 20 mm where the maker's table has 3.95. LD's two wires gave 2.07·10⁻⁷ N/A², 6 % above
  the 1.96 computed here; that does not settle how thick they are (design §6.2).

## 4. What stays an idealisation (said in the panel «How we know this is right»)

* **The Magnadur's remanence, 0.20 T, is chosen, not printed**, and every force of the yoke is proportional to it. The
  sources leave 0.14–0.40 T open.
* Magnets evenly magnetised, their recoil permeability 1; iron of constant permeability (1000) that carries about 1 T at
  the most.
* The thick wire straight and rigid; the loops' leads twisted together; the clamps of the thin wire rigid: its bow is an
  upper bound.
* The motor: the turns in the former's grooves (assumed), a friction of 0.1–0.4 mN·m (assumed), the coil's own field left
  out. Held still at 3 A its winding is at 70 °C within half a minute.
* The lift: the drum's radius (7 mm, 5–9), a thread without weight, the rotor's inertia (10 g·cm²: with twice that a lift
  takes up to 9 % longer).
* The beam: no gas, no space charge, no field inside the gun, the gun 60 mm below the middle (assumed).
* Two wires: the wires that lead the current to the upper one are left out (0.2 m straight up from its ends they would take
  5 % off at 5 mm and 13 % at 20 mm).
* The swing: a massless pair of strands; how fast it settles is assumed.

## 5. Sizes and cost

Measured on 2026-12-27 by the full private build (Docker, CPU, `site/record.py --jobs 2` on 2 CPUs of a busy shared host):
3.6 MB in all (the target 12 MB; the design's estimate 2.8 MB gzipped), 2.4 minutes of CPU, 145 s of wall time. Every point
is far under the 150 kB target.

| part | points | gzip, MB | largest point, kB | CPU, s |
|---|---|---|---|---|
| Watch «The wire swings» | 540 frames | 0.03 | — | 1 |
| Watch «The model motor starts» | 540 frames | 0.05 | — | 4 |
| Watch «The coil current is raised» | 270 frames | 0.08 | — | 6 |
| Explore «Force on a wire» | 280 | 1.13 | 4.4 | 2 |
| Explore «Coil between poles», Lab part 2 | 24 | 0.19 | 8.2 | 16 |
| Explore «Motor lifts a weight» | 25 | 0.20 | 14.7 | 1 |
| Explore «Electron beam» | 276 | 0.60 | 2.3 | 9 |
| Explore «Two wires» | 56 | 0.20 | 4.5 | 38 |
| Lab part 1 | 20 | 0.11 | 14.5 | 4 |
| Lab part 3 | 32 | 0.25 | 11.8 | 12 |
| Lab part 4 | 30 | 0.23 | 14.7 | 2 |
| Lab part 5 | 36 | 0.37 | 12.0 | 13 |
| Lab part 6 | 42 | 0.17 | 4.8 | 38 |

The field tables (`engine/table_data.py`, 360 kB) were made once by `engine/tables.py`, about 6 minutes of CPU; no build and no live
run solves a field. «Compute live» shows its first picture after 1–3 s.

## 6. Tests

* `tests/test_s30_ampere_force.py` (with `LFVIZ_S30_ATLAS=<a recordings folder>` also the labs' ways, every check of every
  built point, the sizes and the recordings);
* `tests/s30_screens.mjs` (a browser: the pixels, read by the drawing's own scales and numbers, against the run: the directions
  and lengths of the arrows, the poles, the field's lines, the bodies' places, every curve, number and name, every tick of
  «Show», the captions, the panel «How we know this is right», the phone's layout, and three benches in the full player).

## 7. Sources

* The design with its computations and the makers' data: `../../lfphys/sources/explore_AB3_2026-12-25_design.md` Part C §3,
  §6, §9; the numbers used, with the documents' checksums: `engine/kit.py`.
* Philip Harris, “Magnetic flux density”; Breckland Scientific (the yoke, the Magnadur magnets); KERN EMB 600-2. Institute of
  Physics, episode 415; Hope Education HE1000996. PHYWE 09475-01 and P9501400. 3B Scientific 1002660, 1002661, 1000904,
  1000906, 1003308. LD Didactic P3.3.3.4, 516 33, 516 31, 524 060, 726 890. Fluke 87V.
* The curricula: FRP OOO 7–9 and SOO 10–11 «Физика» (2025), the AP Physics 2 course and exam description, AQA 7408.
