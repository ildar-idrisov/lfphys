# s29 — The magnetic field of magnets and currents: Oersted's experiment, the electromagnet

**English** | [Русский](README.ru.md)

A school demonstration and laboratory work (grade 8: «Постоянные магниты. Взаимодействие постоянных магнитов. Магнитное
поле. Магнитное поле Земли и его значение для жизни на Земле. Опыт Эрстеда. Магнитное поле электрического тока.
Применение электромагнитов в технике.», the labs «Исследование действия электрического тока на магнитную стрелку.»,
«Исследование магнитного взаимодействия постоянных магнитов.», «Изучение магнитного поля постоянных магнитов при их
объединении и разделении.», «Опыты, демонстрирующие зависимость силы взаимодействия катушки с током и магнита от силы
тока и направления тока в катушке.»; grade 11: «Вектор магнитной индукции. Принцип суперпозиции магнитных полей. Линии
магнитной индукции.», the lab «Изучение магнитного поля катушки с током.»; AP Physics 2, unit 12: «No magnetic north
pole is ever found in isolation from a south pole. For example, if a bar magnet is broken in half, both halves are
magnetic dipoles.»; IB 2025, D.2). A wire over a compass needle, iron filings on a card, bar magnets alone, in pairs and
cut, a coil and an electromagnet. Every field is computed from its currents and its magnets; the needle turns in it
against its pivot's friction, a magnet follows its material's own curve and remembers, the iron has its hysteresis.
Everything shown is computed in the run by the engine's `lfphys.core.em.magnetic_field`, `core.em.induction`,
`core.em.geomagnetic` and `lfphys.theories.models` (`magnetic_needle`, `iron_filings`, `permanent_magnet`, `iron_core`,
`instruments_magnetic`, `instruments_mechanical`); there are no law parameters.

Design: `../../lfphys/sources/explore_AB3_2026-12-25_design.md` Part B (step W29). The engine steps under it are E-MAG A,
B, C and F-S6.

## 1. The screens

### Watch «Oersted's needle» (recording `oersted`, 67 s, 20 fps; the dying swings are played faster)

Moscow, a needle of 50 mm, a wire 3 cm above it from the south to the north. 3 A to the north: the north pole swings to
the west, to 92° in 1.06 s, nearly back (to 4°), and the pivot's friction stops it after 28.6 s at 45.8°, between the
Earth's field, 16.6 µT, and the wire's, 19.8 µT. The current reversed: 45.4° to the east. The same wire under the
needle, the current to the north again: 46.2° to the east. The field goes round the wire. The wire laid from the west to
the east, the current to the east: its field points along the Earth's, and the needle turns by 1.3° only.

### Watch «The electromagnet lets go» (recording `lets_go`, 62 s, 20 fps)

An iron core with a coil of 500 turns holds its yoke of 1.88 kg. At 2.5 A it pulls with about 2300 N; with the current
switched off the yoke still hangs, held with 200 N, more than ten times its weight of 18.4 N (after 0.94 A, where LD's
measured loop ends, the fitted model leaves 164 N; read off LD's own drawn loop it is 160 N). It falls at 60 mA the other
way (52–71), before the field in the iron itself is gone (79 mA). With a sheet of paper, 0.1 mm, between the core and the
yoke 34.2 N are left (28–42), and it falls at 21 mA the other way. With a card of 0.5 mm it falls while the current is still
137 mA the first way: with none only 2.27 N would be left.

### Explore «Wire and needle» (288 points: Moscow or Nicosia × the wire over, under or across the needle × 2, 3, 5, 10 cm × ±1, ±3, ±5 A × a needle of 50 or 100 mm; time, until the needle rests)

Where it comes to rest and after how long, where it settles when it is lightly tapped, the band where the pivot can hold
it, the wire's and the Earth's fields as arrows. Over the wire's side the rule is the cross product's: over the needle a
current to the north sends the north pole to the west, under it to the east, reversed the other way. The two angles
differ: 45.8° at rest and 45.4° after taps (3 A, 3 cm); the pivot can hold it anywhere from 44.6 to 46.2°. In Nicosia
the Earth's horizontal field is 28.2 µT, and the same wire turns the needle by 32.5° instead of 45.4°. The longest swing
of the grid dies after 107 s.

### Explore «Field pictures» (120 points: a straight wire through the card, a loop of 80 mm or a coil of 30 turns × 5, ±10, ±20 A × 0, 10, 30, 100 taps × the Earth's field on or off)

Small compasses, 3000 iron filings and field lines, and a probe that stands on a node of the computed map (every 3 mm) and
says where it stands and what B is there. The Earth's field is one switch for all three. Without a tap a filing begins to
turn above 1.14 mT, within 3.5 mm of the wire's middle at 20 A, and half of the full order is reached above 1.51 mT, within
2.65 mm; at 5 and 10 A nowhere, the wire's own surface has less. After 30 taps half of the full order is reached where B is
0.0931 mT: 10.7, 21.4 and 42.1 mm from the wire at 5, 10 and 20 A, if a tap throws a rod up for 20 ms. That is an
assumption: with 10 or 40 ms it is 10.7 or 42.1 mm at 10 A. The screen says so, and that real filings stick together into
chains, which these do not. Every line is followed to the card's edge, into the copper or back to its own beginning: none
ends in empty space. A line shows the direction; only round the straight wire does its density show the strength too.

### Explore «Magnets» (126 points: end to end N to S or N to N, side by side with like or opposite poles together, like poles also after they were pushed together × 1, 5, 10, 20, 50, 100 mm or the second bar taken away × AlNiCo, ferrite, neodymium)

School bars of 60 × 15 × 6 mm under a card: the force, B along the axis 50 mm beyond the end, what is left of each bar's
moment. Beside a pair with opposite poles together B has no part along that axis, only across it, and the readout says so:
1.07 mT for AlNiCo 10 mm apart, 0.43 for ferrite, 1.47 for neodymium. The Earth's field, 16.6 µT, is left out on this
screen. At 10 mm two AlNiCo bars pull with 2.20 N and push with 1.64 N: like poles weaken one another. Pushed together once
they push with 1.29 N only, and a bar taken away keeps 93.3 % of its moment. Ferrite: 0.461, 0.458 and 0.449 N; neodymium:
5.41, 5.38 and 5.38 N, it forgets nothing. Side by side, like poles together, at 10 mm: 1.97 N (AlNiCo) and 3.19 N
(neodymium). Two of the points are refused: neodymium bars end to end, N to N, 1 mm apart, where the field against the
magnetisation comes to the end of the maker's curve.

### Explore «Coil» (50 points: 10, 15, 20, 30, 40 cm × ±2, ±4, ±6, ±8, ±10 A; the axis is the place on the coil's axis)

B along the axis of LD's stretchable coil of 30 turns beside µ₀NI/L. In the middle it is 0.781 of that formula at 10 cm
and 0.981 at 40 cm; at the coil's end 59 % and 51 % of the middle are left.

### Explore «Electromagnet» (8 points: the U-core with its yoke in contact or 0.1, 0.5, 1, 2, 5 mm away, the coil alone, the coil with a straight iron bar; the axis is the way of the current: up to 2.5 A, back to 0, on to −0.4 A)

| gap, mm | at 1 A on the way up, N | after 2.5 A and off, N |
|---|---|---|
| contact | 1301 | 200 |
| 0.1 | — | 34.2 |
| 0.5 | 319 | 2.27 |
| 1 | 104 | 0.368 |
| 2 | 29.5 | 0.0522 |
| 5 | 5.57 | — |

A straight iron bar in the same coil makes B 10 mm in front of its end 12.7 times as strong as the coil alone (6.68 for
0.527 mT at 1 A): not µ times.

### Lab work (a bench: nothing hidden, nothing judged; the task sheet: five FRP labs)

* **Part 1 «Current and needle»** (320 points: the wire over the needle or under it with its leads aside, the return lead 1
  cm beside the wire or 5.5 cm under the needle, the wire across × 2, 3, 5, 10 cm × ±1, ±2, ±3, ±5 A × 50 or 100 mm).
  Moscow, after taps, the wire over the needle:

  | way | result |
  |---|---|
  | 3 cm, 1, 2, 3, 5 A | 20.8, 35.4, 45.4, 58.0° |
  | 5 A, 2, 3, 5, 10 cm | 62.7, 58.0, 47.4, 27.7° |
  | B by H·tan φ at 3 cm, below the wire's own field | by 4, 10, 14, 19 % (50 mm needle), 13, 25, 33, 41 % (100 mm) |
  | the same over µ₀I/2πd at 5 A | 0.65, 0.80, 0.90, 0.87 |
  | the wire under the needle | the same angles to the other side |
  | the return lead 1 cm beside the wire / 5.5 cm under the needle, 3 A | 6.7° / 58.3° instead of 45.4° |
  | the wire across, the field along the Earth's | 0.5–1.2° at 1–5 A |
  | the wire across, the field against the Earth's | −0.9° at 1 A, −130° at 3 A: the needle turns round (without taps its pivot stops it at −10°) |

* **Part 2 «The force between two magnets»** (27 points: N to S, N to N for the first time or after they were pushed
  together × 3 materials × fastened with the ballast, without it, only stood on the block; 12 gaps of 5–50 mm).

  | N | 50 mm | 30 | 20 | 15 | 10 | 5 |
  |---|---|---|---|---|---|---|
  | AlNiCo, N to S | 0.120 | 0.356 | 0.756 | 1.22 | 2.20 | 5.02 |
  | — N to N, the first time | 0.117 | 0.338 | 0.679 | 1.03 | 1.64 | 2.75 |
  | — after they were pushed together | 0.0934 | 0.263 | 0.523 | 0.794 | 1.29 | 2.32 |
  | ferrite, N to S | 0.0191 | 0.0614 | 0.140 | 0.238 | 0.461 | 1.12 |
  | — N to N, the first time | 0.0191 | 0.0613 | 0.140 | 0.237 | 0.458 | 1.10 |
  | — after | 0.0189 | 0.0607 | 0.138 | 0.234 | 0.449 | 1.07 |
  | neodymium, N to S | 0.224 | 0.720 | 1.64 | 2.79 | 5.41 | 13.1: the block is lifted |
  | — N to N | 0.223 | 0.719 | 1.64 | 2.79 | 5.38 | 13.0: overload |

  No single power of the gap holds. Without the ballast the AlNiCo pair lifts the block from 8 mm down, the neodymium one
  from 12 mm; a bar that only stands on the block jumps up at 25 and 30 mm.

* **Part 3 «Joining and splitting magnets»** (27 points: nine sets × 3 materials; the axis is the Hall probe's place, 30–60
  mm beyond the end; over ±10 mT, near a strong set, it shows no number). AlNiCo:

  | on the table | moment, in bars | B along the axis 50 mm beyond the end, mT |
  |---|---|---|
  | one bar | 1 | 2.12 |
  | two end to end, N to S | 2.12 | 2.56 |
  | two side by side, like poles together | 1.76 | 3.58 |
  | two flat on flat, like poles together | 1.55 | 3.27 |
  | two side by side, opposite poles together | 0 | 0 (across the axis 0.685) |
  | one half | 0.296 | 0.996 |
  | the two halves together again | 0.663 | 1.44 |
  | one quarter | 0.081 | 0.369 |
  | one bar taken out of a like-poled pair | 0.91 | 1.93 |

  Every piece has two poles. Ferrite's and neodymium's halves keep 0.498 and 0.499, their quarters 0.248 and 0.248.

* **Part 4 «The field of a coil»** (100 points: five lengths × the probe along the axis, turned by 10° or 30°, not
  zeroed, the tangential sensor × the middle, 2 cm, 5 cm from it, the end; 0–10 A). µ₀ by B = µ₀NI/L, over the true
  one: 0.781, 0.882, 0.929, 0.966, 0.981 at 10, 15, 20, 30, 40 cm; with √(L² + D²) in place of L 1.000. The probe turned
  by 10° or 30° shows 0.985 or 0.866 of that; not zeroed it adds 0.3 mT at every current; the tangential sensor shows 0.
* **Part 5 «A coil and a magnet»** (48 points: eight set-ups × coils of 250, 500, 1000 turns × the magnet's pole; 11
  currents). A neodymium cylinder 15 × 30 mm under the coil of 500 turns, centres 60 mm apart: 0.366 N/A, a straight line
  through 0, its sign with the current's direction and the pole; 0.182 and 0.732 N/A for 250 and 1000 turns. The coil 1 mm
  lower: 4.6 % more; the cylinder not fastened: it leaves the pan above 1.07 A; the AlNiCo bar instead keeps 98.1 % after
  2.5 A against it. An iron bar left in the coil, its end 10, 20, 30 mm above the magnet, draws it with 4.34, 0.797,
  0.242 N without any current: the reversed current pushes it off only beyond 0.80 A (20 mm) or 0.33 A (30 mm), and at
  10 mm not at all.

## 2. What is computed, and how

* **The needle** (`engine/needle.py`): the wire of 40 cm with its leads, piece by piece (Biot and Savart), the Earth's
  field by WMM2025; the torque on every part of the needle; its swing against dry friction, by pieces between its stops.
  The rest after a swing and the angle after taps are different numbers: both are shown.
* **The card** (`engine/card.py`, `engine/maps.py`, `engine/lines.py`): B at 61 × 41 nodes, the size to 0.011 %; the filings
  by `iron_filings.settle`; the lines of the straight wire are level lines of its flux at equal steps, with the Earth's
  field in them or not; the loop's and the coil's stand at equal flux between their surfaces of revolution. With the Earth's
  field the loop's and the coil's start also from places every 15 mm along the southern and northern edges, and each is
  followed until it leaves the card, enters the copper or meets its own beginning.
* **The magnets** (`engine/magnets.py`): `permanent_magnet.equilibrate`, 6 × 12 × 72 cells for AlNiCo; every cell
  follows its material's curve and remembers the lowest field it has met. «After they were pushed together» means 1 mm
  apart, for neodymium end to end 2 mm. The lines are drawn in the bars' middle plane, 13 from the northern half of each at
  equal flux between them (12 where another magnet covers the pole's face: the middle one would run inside the two); between
  like poles the line along the axis ends where B vanishes, half-way.
* **The balance**: KERN EMB 2000-2, set to zero with the block, the ballast and the magnet on it; what a pull lifts leaves
  the pan.
* **The coil** (`engine/coil.py`): 30 round turns; the Hall probe's reading is the mean over its element, with the maker's
  error.
* **The iron** (`engine/core.py`): `iron_core.GappedCore`, the iron's state along the current's way at every gap. What
  the iron bar adds to the coil's own field comes from a table (`engine/table_data.py`) made once by `engine/tables.py`
  with the 3-D solver.

## 3. How we know this is right («How we know this is right»)

* On every run: the side of the wire's field against the cross product, its size against the closed form, the field's work
  on the needle against the friction's between its stops; the field round the wire by Ampère's law; the pull on one magnet
  against the pull on the other; a lone magnet far away against a dipole; the coil against its turns' closed form; the
  magnetic circuit's balance; the coil's pull by I·dΨ/dz against the magnet's pole charges.
* The tests (`tests/test_s29_magnetic_field.py`): the needle's rest and its first turn by a torque summed there; the map,
  the filings and the lines against fields written there, no line's end in empty space; the magnets' forces against charge
  sheets, the iron bar's against the charges on its surface; where the yoke falls; every way of the five lab parts; the
  checks that must be able to fail; the captions and the numbers of this file in both languages.

## 4. What stays an idealisation (stated in the drawer)

* **The AlNiCo bar's curve is a hypothesis**: its maker prints none, and another maker's typical cast Alnico 5 is taken. A
  sintered grade stands beside it: its forces at 10 mm are 14 % smaller, the shares kept and lost nearly the same.
* **Ferrite and neodymium bars of this shape, magnetised along their length, are made to order**: we found no maker's.
* The filings are independent rods: no chains, no piling up. What a tap does is assumed. Near a magnet a good part of them
  would stand up or slide to a pole: the screen gives the share for the point shown.
* The needle: its magnetisation (0.30 MA/m) and its pivot's friction (1.3° in Moscow; 0.2–5°) are assumed; it is balanced
  for its place; iron in the building is not modelled.
* The leads of the card's wire, loop and coil are left out: at 5 A a return wire 0.5 m away would turn a compass 5 cm from
  the wire by up to some 20°.
* The contact of the core and its yoke is an ideal joint; above 0.99 T, where LD's measured loop ends, its curve is carried
  on; the pull through a gap has a band.
* Part 5: the winding is taken 70 mm long, LD does not print it. With 60 or 78 mm the force is 10 % smaller or 8 % larger: a
  school's own slope may differ by a tenth.
* The balance is taken free of iron; its maker does not say.
* Part 2: a bar that only stands on the block would tip over or turn round under a like pole; here it is taken to stand
  upright.
* Part 5: the iron bar's force comes from the table of §2, about 3 % less than the charges on the bar's surface give (4.50,
  0.822 and 0.248 N at 10, 20 and 30 mm).

## 5. Sizes and cost

Measured on 2026-12-27 by the full private build (Docker, CPU, `site/record.py --jobs 2` on 2 CPUs of a busy shared
host): 5.8 MB in all (the target 12 MB; the design's estimate 10.7 MB), 22 minutes of CPU (the design: 45), most of it
the AlNiCo bars' cells. Every point is under the 150 kB target. The iron's table was made once before it, in 49 minutes
of CPU.

| part | points | gzip, kB | largest point, kB | CPU, s |
|---|---|---|---|---|
| Watch «Oersted's needle» | 1340 frames | 16 | — | 0.7 |
| Watch «The electromagnet lets go» | 1240 frames | 24 | — | 1.1 |
| Explore «Wire and needle» | 288 | 1228 | 13.6 | 33 |
| Explore «Field pictures» | 120 | 771 | 5.5 | 118 |
| Explore «Magnets» | 124, 2 refused | 1480 | 16.6 | 849 |
| Explore «Coil» | 50 | 156 | 2.9 | 10 |
| Explore «Electromagnet» | 8 | 33 | 4.1 | 1.0 |
| Lab work, part 1 | 320 | 1441 | 14.5 | 40 |
| Lab work, part 2 | 27 | 38 | 1.5 | 115 |
| Lab work, part 3 | 27 | 391 | 16.8 | 122 |
| Lab work, part 4 | 100 | 130 | 1.2 | 11 |
| Lab work, part 5 | 48 | 67 | 1.5 | 46 |

## 6. Tests

* `tests/test_s29_magnetic_field.py` (with `LFVIZ_S29_ATLAS=<a recordings folder>` also the labs' ways as built, every
  check of every built point, the sizes and the recordings);
* `tests/s29_screens.mjs` (a browser: the needle's side and angle, the bars, the coil, the core and the balance read from
  the canvas's pixels against the readings, the side view, every label of the pictures and the schematics, the probe, the
  overlays, the phone's layout).

## 7. Sources

* The design with its computations and the makers' data: `../../lfphys/sources/explore_AB3_2026-12-25_design.md` Part B §3,
  §6, §9.
* The kit: PHYWE 06314 (needles), LD 516 235, 516 242, 524 0381, 562 11–15 (wire, loop, coil, probe, core and coils),
  supermagnete EDU-7 (the bar), KERN EMB 2000-2 (the balance). The materials: Arnold's cast Alnico 5, Eclipse's sintered
  Alnico 5 and ferrite Y30. The Earth's field: the World Magnetic Model 2025 (NOAA/NCEI and BGS).
* The curricula: FRP OOO 7–9 and SOO 10–11 «Физика» (2025), the AP Physics 2 course and exam description.
