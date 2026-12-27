# Review of AB3's school world `s29_magnetic_field` (S29: the magnetic field of magnets and currents, Oersted's experiment, the electromagnet): the screens

**Status: awaiting processing.** Internal review by a subagent (Claude) that wrote none of the reviewed code; begun and delivered
2026-12-27. Rules: `../README.md`. Not processed, not archived by the reviewer; no `RESPONSE.md`. The other half of this review, the
numbers, is another reviewer's file (`REVIEW.md`).

## Scope

Only the difference between the step's base and its snapshot, and of it only what is seen: the pictures, words and controls of
`visualizations/s29_magnetic_field/` (below: `W/`) on Watch, Explore, Lab work, in live runs and on the task sheet; both READMEs against
the page; `W/web/view.js` and the browser test `W/tests/s29_screens.mjs`. Against: the design
`lfphys/sources/explore_AB3_2026-12-25_design.md`, Part B, and the step's own report.

Not reviewed here: the engine and its numbers (the other half), the design itself, the older code of the changed files. What else was
not checked: at the end.

Environment: the project's Docker image; Playwright 1.58.2, Chromium; a private server on a copy of the snapshot with the step's own
recordings. The scripts, pictures and mutants named below are kept outside the repository, in the reviewer's folder.

## Summary

The heart of the lesson is drawn right. Which half of the needle, of a bar, of a small compass is north and its shade; the side to which
the needle turns with the wire over, under and across it and with the current reversed; ⊗ and ⊙ of the wire, the loop, the coils; the
way of the lines round a current and from N to S outside a magnet; the force arrows; the yoke that holds or falls; the balance's sign
and what stands on it: all agree with the numbers beside them and with the right-hand rule, in EN and RU, light and dark, wide and
narrow, in the recordings and in live runs. What is wrong stands beside it: a «B» that reads 0.000 mT where the field is 1.07 mT, and a
place «where the filings turn» that lies inside the copper. Some of the world's own signs cannot be read (a stretched coil's turns, two
labels printed on each other), and field lines end in the air. The browser test holds little of the drawing: 19 of 72 mutants killed.

**Two errors, ten should-fix, nine nits.**

| # | severity | where | finding |
|---|---|---|---|
| S-1 | error | Explore «Magnets», both READMEs | side by side, opposite poles: «B 50 mm beyond the right end» is 0.000 mT; the field there is 1.07 mT |
| S-2 | error | Explore «Field pictures», both READMEs | without taps the place up to which the filings turn lies inside the wire at 5 and 10 A; the README pairs 1.14 mT with the radius of 1.51 mT |
| S-3 | should-fix | Explore «Field pictures», loop and coil | with the Earth's field on (the default) field lines end in empty space |
| S-4 | should-fix | Explore «Coil», Lab 4 | ⊗ and ⊙ of the turns cannot be told apart, and nothing else shows which way the current runs |
| S-5 | should-fix | «Wire and needle», Lab 1, Watch: wire across | «wire = … µT» and «Earth = … µT» are printed on each other |
| S-6 | should-fix | Lab 1 | the return lead is not in the view from above; the arrow «wire» is the wire and the lead together |
| S-7 | should-fix | Lab 1, the task sheet | the sheet asks which way the needle turned «for the wire over and under it»; the bench has no wire under the needle |
| S-8 | should-fix | side view, «Coil», «Magnets» | arrows of B and F that are to no scale, and no word of it; one field in two colours |
| S-9 | should-fix | Explore «Electromagnet» | the slider prints «5.020 A» while the current is −0.020 A |
| S-10 | should-fix | Lab 2, Lab 5 | after the magnet has jumped, «Force» still gives the force at a gap that no longer exists |
| S-11 | should-fix | `W/tests/s29_screens.mjs` | 53 of 72 wrong drawings pass |
| S-12 | should-fix | `W/locales/ru.json`, `W/README.ru.md` | Russian terms; screens and parts under other names than the page's |
| S-13 … S-21 | nit | see below | |

## Findings

### S-1 (error): the readout «B 50 mm beyond the right end» is 0.000 mT where the field is 1.07 mT
**Where.** `W/engine/magnets.py`, `beyond()`: it returns the first component of B only; the label in `W/b_magnets.py` says «B», «B в 50 мм за
правым концом»; Part 3's table in `W/README.md` (line 130) and `W/README.ru.md` (line 131): «two side by side, opposite poles together | 0 | 0».
**Evidence.** «Side by side, opposite poles together», gap 10 mm, the place at x = 80 mm on the axis between the bars: B = (0.00, 1.07) mT for
AlNiCo, (0.00, 0.43) for ferrite, (0.00, 1.47) for neodymium. The probe of the same screen, put on that place (3 mm above the bars' middle
plane), prints 1.05, 0.42, 1.44 mT, and the compasses there stand across the axis. So one screen says 0.000 mT and 1.05 mT of one place, at
all 18 points with this pair. The student's conclusion, «opposite poles together: no field at all», is false: only its part along the axis is
zero, by symmetry. In the README's table (bars that touch) |B| is 0.685 mT at 50 mm and 2.83 mT at 30 mm.
**Fix.** Give |B|, as the probe does; or say in the label, the table's head and the Russian of both «B along the axis» («составляющая B вдоль оси»)
and add for this pair «across the axis: 1.07 mT». In Lab 3 the zero is a fair reading of an axial probe, but it needs the same word.

### S-2 (error): «up to this far from the wire» is a place inside the copper
**Where.** Explore «Field pictures», the straight wire, taps = 0: `W/b_card.py` `frame()` (`reach`), `W/engine/card.py` `reach()`; `W/README.md` lines
54–55, `W/README.ru.md` lines 55–56.
**Evidence.** (a) The readouts are «They turn where B is above 1.510 mT … that is, up to this far from the wire 0.6630 mm» at 5 A, 1.325 mm at
10 A, 2.650 mm at 20 A. The wire is 4 mm thick: 0.663 and 1.325 mm lie inside it, where the formula of a thin wire does not hold. The
largest field on the card is 0.50 mT at 5 A and 1.00 mT at 10 A, at the wire's surface: at these currents no filing turns anywhere, by either
threshold. Six of the ten points without taps. The distance is counted from the wire's middle, the label says «from the wire». (b) The README:
«Without a tap a filing turns only above 1.14 mT: within 2.65 mm of the wire's middle at 20 A». The field is 1.14 mT at 3.50 mm (the
design's number); 2.65 mm is where it is 1.51 mT, half of the full order. (c) So the screen says «They turn where B is above 1.510 mT»,
and its own drawer says «above 1.14 mT for this rod»: one phrase, two quantities.
**Fix.** Where the radius is less than the wire's, no number and the words «nowhere: the field at the wire is {b} mT»; the label «from the
wire's middle»; the first readout «Half of the full order where B is above»; in both READMEs 3.50 mm for 1.14 mT.

### S-3 (should-fix): field lines that end in empty space
**Where.** `W/engine/card.py`, `once_round()`; Explore «Field pictures», «a loop» and «a coil» with «The Earth's field: as in Moscow» (the default):
all ten pictures of these two sources, 40 of the screen's 120 points.
**Evidence.** The ends of all lines that lie more than 4 mm from a turn and from the card's edge: 67 with the Earth's field on, none with it off.
The coil at 20 A: in its middle one line stops at (−12, 27) mm and another begins at (12, −27) mm, with a short piece at (61, −53) mm; the
loop at 10 A: ends at (0, 32), (2, 32), (−2, 31), (0, −29) mm. A line of B has no end: it is the one thing a teacher says of these lines, and the
cut stands in the middle of the picture, at the coil's inside.
**Fix.** Cut a line only where it meets itself or the card's edge; or draw the piece that is left out thin, or let it fade. A check: no end of
a line farther than a step from the edge, a turn or its own beginning.

### S-4 (should-fix): the way of the current in the stretched coil cannot be read
**Where.** `W/web/view.js`, `drawCoil()`: `section(…, r = Math.max(2.2, k·wire/2), …)`; Explore «Coil», Lab 4, EN and RU.
**Evidence.** At 1280x800 a turn is a circle of about 2 px radius with the cross or the dot in it. Enlarged four times, the upper row (⊙) and the
lower (⊗) look the same in the light theme; in the dark theme both are empty rings; on the phone they run together into a band. The slider goes
from −10 to 10 A, and nothing else in the picture says which way the current runs, so the right-hand rule, for which the marks are there,
cannot be applied. («Field pictures» shows the same coil with marks that are read well.)
**Fix.** One large ⊙ over the first turn of the upper row and one ⊗ under the lower, as on the coils of «Electromagnet» and Lab 5; or an arrow of the
current on the near half of one turn.

### S-5 (should-fix): two labels on each other when the wire lies across the needle
**Where.** `W/web/view.js`, `needleLayout()`: `Bw` and `Be` both get `side: -1` when the wire's field points to the north. Watch «Oersted's needle», last
stage; Explore «Wire and needle», «over it, across the meridian»; Lab 1, «across the needle».
**Evidence.** In Watch it is the last picture of the recording: «wire = 19.8 µT» and «Earth = 16.6 µT» are printed a few pixels apart and neither
can be read; on the phone «wire» lies on «Earth», «провод» on «Земля». At 1280x800 the two labels cover more than a fifth of each other in 5 of
Explore's 24 points of one place with the wire across and the current positive, and in 9 of Lab 1's 32. The two arrows, both to the north from one
point, cover each other at every such point: one sees a single arrow.
The label of the wire's field is hard to read in other positions as well: at small currents it lies on the light half of the needle and on the
wire («wire = 6.58 µT», Lab 1's first picture). The world's test looks for overlapping labels only among those of its own canvas, not of the
schematic.
**Fix.** `side: 1` for the wire's label when both fields point one way, and the two arrows some pixels apart; the label at the arrow's tip.

### S-6 (should-fix): Lab 1's return lead is missing from the view from above
**Where.** `W/web/view.js`, `needleLayout()` (it draws one conductor, `W`); Lab 1, «along, the return lead 1 cm beside it» and «… under the needle».
**Evidence.** The hint asks «where does the return lead go?». With the lead 1 cm beside the wire the view from above, the large one, shows a
single wire, and beside the needle the arrow «wire = 2 µT». A wire 2 cm above the needle with 1 A gives 10 µT; the 2 µT are the wire and its return
lead together. Only the small side view shows the lead. A student who reads the large picture finds the wire's field five times too small
and no cause for it.
**Fix.** Draw the lead in the view from above too (beside the wire, or dashed under the needle), and call the arrow in these two positions
«wire and lead».

### S-7 (should-fix): the task sheet asks for a measurement the bench cannot make
**Where.** `W/lab.py`, WORKSHEET `record` («which way the needle turned for the wire over and under it and for both directions of the current»; RU
«при проводе над ней и под ней») against STEPS `needle`, control `wire`: `over`, `beside`, `lead_under`, `across`.
**Evidence.** No position of Lab 1 puts the wire under the needle; the procedure on the same sheet does not name it either. «Along, the
return lead under the needle» is easily taken for it, and there the needle turns the other way than it would.
**Fix.** Add `under` to Lab 1's control (64 points of about 4 kB; it is the half of Oersted's experiment that shows that the field goes round the
wire), or take «and under» out of the sheet, or send the student to «Wire and needle» for it.

### S-8 (should-fix): arrows of a field and of a force that are to no scale
**Where.** `W/web/view.js`: `drawSide()` `26 + 6e5·|b|` px, `drawCoil()` `12 + 4000·B` px, `drawCard()` the force's arrow of one length.
`visualizations/RULES.md`: «An arrow's scale is stated».
**Evidence.** Side view: 2.0 µT gives 27 px, 19.8 µT 38 px: ten times the field, 1.4 times the arrow; in the view beside it the same field is
drawn to the stated scale «field 10 µT». «Coil»: from the middle to 30 cm B falls 180 times, the arrow from about 21 to 12 px. «Magnets»: 0.02 N and
13 N have the same arrow. No picture says so. The wire's field is green in the view from above and blue in the side view; blue in the view from
above is the current. The tick «the fields' arrows» takes the green arrow away and leaves the blue one.
**Fix.** Lengths in proportion where there is room (side view, coil), else a short line under the picture: «the arrow shows only the direction».
One colour for B in both views; one tick for both.

### S-9 (should-fix): a current in the slider's words that is not the current
**Where.** Explore «Electromagnet», the axis «The current's way: up, back, backwards», unit A (`W/viz.py`); RU «Путь тока: вверх, назад, в обратную сторону».
**Evidence.** The axis is the length of the way 0 → 2.5 → 0 → −0.4 A. At 1.5 A of the falling branch the words are «3.500 A»; at 0.050 A «4.950 A»;
at −0.020 A «5.020 A», over a coil that carries at most 2.5 A and beside the readout «Current −0.02000 A». RU the same («3,000 А» at 2 A).
**Fix.** Print the current itself there («Current, falling: 0.050 A»), or the step's number without a unit.

### S-10 (should-fix): a force across a gap that is gone
**Where.** Lab 2, «the bar only stood on the block», AlNiCo, N to S, 25 mm and nearer (and «fastened to the block, no ballast», where the block
is lifted); Lab 5, «the cylinder only stood on the block» at 1.5 A and more. The
step's report leaves this open for the review (its item 9).
**Evidence.** The picture is right: the lower bar hangs on the upper one, no gap and no arrow of the force are drawn, the balance shows −37.00 g, «the
balance lacks its weight». The readout beside it says «Force, + pull, − push apart 0.5060 N», and the slider «Gap between the poles 25.00 mm». The
table's column |F| = 0.363 N is the bar's weight. In Lab 5: −39.80 g and «Force on the magnet 0.9144 N» with the cylinder inside the coil. Two
numbers called force and a picture without one.
**Fix.** No number after the jump, with the note «the magnets touch: not computed» (as is done for the readouts of «Electromagnet» without a
yoke). The table's column may stay: a wrong way gives what it gives.

### S-11 (should-fix): the browser test holds little of the drawing
**Where.** `W/tests/s29_screens.mjs`.
**Evidence.** 72 mutants of `W/web/view.js`, one change each, run with the test's own screen group at 1280x800, EN: **19 killed, 53 pass**. By
group (killed of made): needle 2 of 16, field pictures 10 of 15, magnets 2 of 7, coil 2 of 7, electromagnet 1 of 10, Watch 0 of 4, lab 2 of 13. The
step's own 48 were all killed, but the test was strengthened against those very changes. Eight of the 53 were looked at as pictures: each is
plainly wrong. What passes:
* *the side view, nearly all of it*: N and S swapped, the needle mirrored, its dark and light halves swapped, «the west» for «the east», «from the
  west» for «from the south», the distance's number doubled, the circle's radius and centre, the return lead on the other side;
* *the needle from above*: the names of the two fields swapped; the wire drawn under the needle when it lies over it and the other way round; a scale
  with divisions of 6° called 2°;
* *magnets*: **the letters N and S on every bar swapped**; the probe's B doubled; the mark at 50 mm elsewhere;
* *field pictures*: the probe's angle mirrored and its x and y exchanged in its text; «north ↑» replaced by «the south»;
* *coil, Lab 4*: the lines stretched by 15 % against the coil; the «long coil» line and «its end» in a wrong place; the turned probe drawn along the
  axis; «zeroed» for «not zeroed»; the axis's signs;
* *electromagnet, Watch*: no iron bar in the coil; ⊗ and ⊙ of the coil swapped; the yoke's weight drawn at three times its value; «rising» for
  «falling»; the gap's label ten times too large; the graph of the first stage in every stage; the paper that hangs in the air when the yoke
  has fallen; the stand that stays; «fallen at 60 mA» for −60 mA;
* *Labs 2, 5*: the block that stays on the pan when the magnet has lifted it; the ballast drawn where there is none; no word of an
  overload; the words of the two jumps exchanged; the force at the wrong magnet; a cylinder for the AlNiCo bar; 1000 on the coil of 500 turns;
* *ticks*: «the fields' arrows», «compasses», «the force's arrow» that do nothing.

Two or three of the 53 are of small weight (the coil on the core's other leg, arrow lengths that are to no scale anyway); the rest are wrong
pictures of the lesson itself.
**Fix.** First the letters and halves of the side view and of the bars (the shade of the pixel under each letter), over and under in the
wire's layer, ⊙ and ⊗ of the core's coil and of the coil in Lab 5 by the way of their ink, the bodies after a fall and a jump, and the numbers in
the labels (`__layout.labels`, and the same list from the schematic) against the frame's readings.

### S-12 (should-fix): the Russian: terms and names
**Where.** `W/locales/ru.json`, `W/README.ru.md`.
**Evidence and fix.**
* «Форма тока» for «The current's shape» is in Russian the waveform of a current. «Проводник» or «Вид проводника».
* «Одинаковые полюса», «разные полюса» (twelve texts of the page) are «одноимённые» and «разноимённые» in every Russian textbook, and in
  the world's own README.ru.
* The names in README.ru are not those of the page: «Смотреть» and «Исследовать» for «Наблюдение» and «Исследование» (S31, S34, S37 use the page's);
  Lab 3 «Магниты вместе и порознь» for «Объединение и разделение магнитов»; «якорь» for the page's «ярмо» (S46's word too).
* «Читайте весы», «прочитайте датчик», «прочитайте угол» on the task sheet: «снимите показания весов, датчика», «измерьте угол».
* «Точность самого датчика, ±2 % ± 0,05 мТл» is the «погрешность».
* Small: «толчки» in the readouts and «постукивания» on the control for one thing; «Ток пустили обратно» → «Направление тока изменили»; «весам
  не хватает его веса» → «весы показывают меньше на его вес»; «растёт, убывает, обратный» in one legend.

### Nits
* **S-13.** Lab 4, the probe turned by 30° at the coil's middle: the drawn stem, 16 cm long, goes through the winding for every length but 10 cm
  (`drawCoil()`, `len = k * 0.16`; at 2 cm for 20 cm and more, at 5 cm for 30 cm and more). Say that the coil's pitch lets it through, or draw a
  thin cable from a short stem.
* **S-14.** Lab 4, «the tangential sensor» is drawn as the axial one and shows 0.000 mT at every current. A mark of the sensitive direction on the
  probe's tip would show why.
* **S-15.** «Magnets»: the cross at the place of the readout «50 mm beyond the end» has no name. The probe begins at 116 mm, where it prints 2.28 mT
  beside the readout's 2.42 mT (at 115 mm, in the bars' middle plane), and stays there when another arrangement has its end elsewhere. A word at
  the cross, and the height of the card beside the probe's text.
* **S-16.** «Electromagnet»: on the phone the legend's background wipes out the lower part of the curves. The graphs of the iron bar and of the coil
  alone have no legend at all: orange lies over blue, violet is not explained. For the coil with the iron bar five readouts say «no yoke here»,
  «B in the iron» among them, where there is iron.
* **S-17.** Lab 3, «two flat on flat» looks from above like one bar. «×2» on it, or a small side view.
* **S-18.** Pictures of bars: the lines stop at the bar's surface, and nothing says that they go on inside it. A student takes them to begin at N and
  end at S.
* **S-19.** «500» beside the coil without «turns» (three benches). «The return lead» lies on the dashed circle and its arrowhead (Lab 1); at 5 A and
  2 cm the wire's arrow strikes through «view from above».
* **S-20.** The design promises the needle's other resting places at each point; the header sends them (`other`), the page does not show them. With
  the wire across and −3 A they are what explains «at rest −10°, after taps −130°».
* **S-21.** The English task sheet prints the programme's wording as ««…»»: the Russian texts carry their own «», the page adds a pair (S31's and
  S34's texts have none; S37's has the same fault).

## What was confirmed

* **The needle.** The dark half is N, on the dial, in the side view and on the small compasses. Over the wire's side, under it, across it, both
  directions of the current, the Watch's four stages: the needle, ⊗/⊙, the dashed circle's arrowheads, the field's arrow and the readouts agree with
  dl × r. The wire over the needle is drawn over the dial and lets it through, the wire under it is hidden by the dial.
* **The side view's sides**: from the south the east is on the right, from the west the south; the leads run to the side its text says.
* **Field pictures**: ⊙ for a current towards the viewer, the lines' arrowheads, the compasses, the filings and the probe turn together; the probe's
  place, value and angle agree with µ₀I/2πd and the Earth's field (21 mm, 10 A: 111 µT; −12 mm, 5 A: 84.8 µT at 79°).
* **Magnets**: lines leave the dark halves and enter the light ones; the arrows together for a pull, apart for a push, in all six arrangements.
* **Coil**: the lines turn with the current; the dot, the curve, «a long coil», «its end» and the axis's signs are right. Lab 4's display is right for
  the probe along the axis, at 30° and not zeroed.
* **Electromagnet**: the coil's marks turn with the current; yoke, paper and card fall together; «fallen at 137 mA» and the weight's line are right.
* **Balance**: the display's sign and value, the block, ballast, bar or cylinder that hangs after a jump; pull and push for both poles and
  both directions of the current, with the coil's ⊙/⊗.
* **Every value of every control and every tick**, on Explore and in all five lab parts, changes the picture: each clicked by a script. Only Lab 2's
  «fastened, with the ballast» and «the bar only stood on the block» look alike where nothing jumps, as they should.
* **Live runs** from all six screens and five lab parts: started, drawn, and played for 7 s: right pictures, right readings, no page error.
* **The task sheet**: the step's own printed files, EN and RU, six pages, no table cut; on the screen its four variants and the computed values. The
  drawer «How we know this is right» on every screen, EN and RU.
* **The captions** of both recordings against the pictures at eight moments, EN and RU.
* No page error of the world's in about 320 pictures.

## Not checked

* The numbers behind the pictures (the other half), beyond those read off the screens.
* All 1050 points: about 70 set-ups were looked at by eye, most in EN light 1280, EN dark 390, RU dark 1280 and RU light 390; the other four
  combinations of language, theme and size only where a finding asked for it.
* Sizes other than 1280x800 and 390x844; a browser other than Chromium; a real touch screen; a screen reader, the keyboard alone.
* The mutants were run in English at 1280x800 with the group of screens each belongs to: one that only the phone's or the Russian run would kill is
  counted as passing. The schematic of the player itself was not mutated.
* Live runs in Russian and on the phone. The poster and the entries in the two top READMEs.
