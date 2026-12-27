# Review of AB3's school world `s30_ampere_force` (S30: the Ampère force, the electric motor, the Lorentz force): the screens

**Status: awaiting processing.** Internal review by a subagent (Claude) that wrote none of the reviewed code; begun and delivered
2026-12-27. Rules: `../README.md`. Not processed, not archived by the reviewer; no `RESPONSE.md`. The other half of this review, the
numbers, is another reviewer's file.

## Scope

Only the difference between the step's base and its snapshot, and of it only what is seen: the pictures, words and controls of
`visualizations/s30_ampere_force/` (below: `W/`) on Watch, Explore, Lab work, in a live run and on the task sheet; both READMEs
against the page; `W/tests/s30_screens.mjs`; the edits of `player/js/schematic.js`; the poster and the entries of the two top
READMEs. Against: the design `lfphys/sources/explore_AB3_2026-12-25_design.md`, Part C, and the step's own report.

Not reviewed here: the engine and its numbers (the other half), the design itself, the older code of the changed files. What else was
not checked: at the end.

Environment: the project's Docker image; Playwright 1.58.2, Chromium; a private server on the snapshot's copy with the step's own
recordings. The scripts and pictures named below are kept outside the repository, in the reviewer's folder.

## Summary

The heart of the lesson is drawn right: on every bench the force, the current and the field agree with the left hand, with the signs
of the readouts and with the balance; the coil, its commutator and brushes reverse where they should; the beam turns to the right side
and passes the marks where the numbers say; equal currents attract and opposite ones repel. What is wrong stands beside it: the drum
that winds the thread turns the unwinding way, the swing's iron is drawn 35 mm shallower than the one the field was solved for, and one
Russian button says another thing than it does. The world's browser test holds little of the drawing.

**Three errors, nine should-fix, six nits.**

| # | severity | where | finding |
|---|---|---|---|
| S-1 | error | Explore «Motor lifts a weight», Lab 4, live | the drum turns the way that lets the thread down |
| S-2 | error | Watch «The wire swings», its poster | the drawn iron is not the solved one: the field's lines run beside it, the magnets hang in the air |
| S-3 | error | Lab 3, RU | «Brushes: right» is «Щётки: справа» (on the right-hand side) |
| S-4 | should-fix | `W/tests/s30_screens.mjs` | the browser test holds little of the drawing: 4 of 62 mutants killed |
| S-5 | should-fix | Explore «Coil between poles», Lab 2 | «N I A B sin θ» has the other sign than its value and its curve |
| S-6 | should-fix | `W/README.ru.md` | parts of the page under other names than the page's |
| S-7 | should-fix | Explore «Force on a wire», «Coil between poles», Lab 2 | «0.00000000» for a zero |
| S-8 | should-fix | Explore «Electron beam», Lab 5 | «the coils' fields cancel», and the beam bends: nothing says that it leaves the picture's plane by 17 mm |
| S-9 | should-fix | all beam pictures; the wire's side view | force arrows of a fixed length, or without a scale, and no word of it |
| S-10 | should-fix | Lab 2 | the tick «the same coil in a uniform field» does nothing |
| S-11 | should-fix | Explore «Electron beam», Lab 5 | the positive charge comes back through the glass |
| S-12 | should-fix | Explore «Electron beam» | the enlarged 100 mm mark is always there and shows the beam at 13 of 276 points |
| S-13 … S-18 | nit | see below | words, units, hidden letters, the task sheet |

## Findings

### S-1 (error): the drum turns the way that lets the thread down
**Where.** `W/worlds.py`, `HoistSimulation.frame`: `ang = x / r`, `"D": {"phi": …ang…}`, `"Di": {"phi": …ang…}`; `W/web/view.js`, `hoistLayout`:
`m0: [x - r * s, -rod * s]`, `R` with `turn: "cw"`.
**Evidence.** The frame's angles are counterclockwise as seen (`RULES.md`). The thread hangs at the drum's left edge, so a drum that
lifts must turn clockwise. The frames at 6 V, 100 g: x = 1.34, 3.01, 5.29, 8.12 mm, φ = +11.0, +24.6, +43.3, +66.4°. In the pictures (taken
at six times the size) the spoke of the drum «10 times larger» stands to the right at 0 cm, up and to the right at 0.81 cm, up and to the
left at 1.74 cm, down and to the left at 2.93 cm: counterclockwise, while the weight rises. Drawn so, the left edge goes down and the
thread would run off. EN and RU, 1280 and 390, Explore, Lab 4 and a live run. No test reads the drum: with the thread on the other
side of it the browser test passes.
**Fix.** `phi = -x / r` for both. Better, a short end of the thread on the enlarged drum too: only then does the student see what it
winds. A check: at x = 2 mm the spoke stands below the horizontal, and its turn times r is the way the weight has gone.

### S-2 (error): the drawn iron of the swing's magnet is not the one the field was solved for
**Where.** `W/web/view.js`, `swingLayout`: `u_m: { …, height: b.base, wall: b.iron, base: b.iron }`, `arm: [-(b.base - b.iron / 2) * k * 0.9, y]`;
against `W/engine/tables.py`, `swing_magnet`: `base0 = -base - iron`, the arms to `+wide / 2`, and the iron bolts between the discs and
the arms.
**Evidence.** Solved: iron from −110 to +20 mm (130 mm deep), its back 15 mm thick at −110…−95 mm. Drawn: from −78.75 to +16.25 mm (95 mm deep).
The lines of the solved field run where the true back is, 31 mm to the left of the drawn one, in empty space: on the poster
(1200 px wide) the bundle runs down at x = 403–430, the drawn back stands at 461–490. The 20 mm between each arm and its NdFeB disc
are empty in the picture: the magnets float, and the lines cross to them through nothing. This is the world's first recording and its
picture in the top READMEs. EN, RU, 1280, 390, light, dark.
**Fix.** The U with its back at −(base + iron), its depth base + iron + wide / 2, and the two bolts as iron. A check: the drawn iron's corners against
the solved ones, in millimetres. The poster again.

### S-3 (error): RU, Lab 3: «Щётки: справа»
**Where.** `W/lab.py`, the control `br`: label «right» (as opposed to turned by 45°). The world has no translation of its own for «right»;
the one found is that of `p04_fluids`, «справа».
**Evidence.** The button, the value beside the control's name and the column «Щётки» of the table read «справа», «on the right-hand side».
There are two brushes, one on each side, and the others of the row are «45°», «90°», «180°». The world itself says it rightly elsewhere:
«щётки стоят правильно».
**Fix.** An own text: «in their place» / «на месте» or «стоят правильно»; the English «right» can be misread the same way.

### S-4 (should-fix): the browser test holds little of the drawing
**Where.** `W/tests/s30_screens.mjs`.
**Evidence** (`rmut.mjs`: one edit of `view.js` at a time served to the test, the sections that draw that part; EN, 1280x800; the 58
survivors once more at 390x844: 56 survive there too, the other two change a chart that only a live run shows, which the test does not open at
that size).
**4 of 62 killed.** Control: one of the step's own mutants (an ammeter's display at 0.9 of its height) is killed by the same
harness, and the picture of a survivor (the efficiency curve at half its height, the dot far above it) was looked at: the edited file was
drawn, and the test says «directions, sizes, readings and charts as the run». Among the 58 that pass:
* the signs + and − of the brushes swapped; the commutator's gap three times as wide;
* the poles with two magnets a side the other way round; the poles of either NdFeB disc of the swing reversed; its U of 0.6 of its size; the
  lines of the field 15 mm off the magnet;
* the thin wire bowing down while its force points up; the bow's number ten times too large; the wire 10 mm below the middle instead of above;
* the thread on the drum's other side; the supply's label at twice its voltage; the voltmeter drawn as an ammeter; h measured to the
  weight's top; the current's curve drawn beyond the present moment; the efficiency curve at 0.85, its dot at 0.9;
* the torque's curve at 0.85, the dashed one mirrored, the mean line at half its height, its number doubled;
* F₁ named F₂, wire 1 named 2, r named d, the beam's v named F; two curves of the wires' force at 1.3 and 0.8; the wires' side view at twice the distance;
* ⊙ described as «away from you»; «you look to the south» for north; the coil current's number halved; the gun in front of its muzzle, over the beam;
* four ticks of «Show» without effect on Explore (the field's lines, the uniform field, the displays, the sheet's band).

The step's report has 47 of 47 killed: its mutants follow what the test looks at.
**Fix.** In this order: the brushes' signs against the frame's current; each pole's letter against B at that place; the side view's wire
against `bow` with its sign; the thread's side against the drum's turn; each curve at three points against the bench's data; a mark's words against
its symbol; every tick changes the picture.

### S-5 (should-fix): «N I A B sin θ» has the other sign than its value
**Where.** `W/worlds.py`, the readout `Tu` («The same coil in a uniform field, N I A B sin θ», RU «N I S B sin θ»); `W/web/view.js`, the chart's
legend «dashed: N·I·A·B·sin θ»; both READMEs.
**Evidence.** The page counts the torque + counterclockwise and the current + right-handed about the normal, θ counterclockwise from the
field. Then the torque is −N·I·A·B·sin θ: the field turns the normal towards itself. The frames, flexible leads, 3 A: θ = 70°, i = +3 A,
«N I A B sin θ» = −0.8794 mN·m; at 270° (magnets of 25 mm) +0.921. The dashed curve named N·I·A·B·sin θ goes down first and up after 180°. In Lab 2 the table puts
torque −0.304 beside sin θ = +0.940. With the commutator the value has the formula's sign up to 180° and the other one after it.
**Fix.** «N I A B |sin θ| in size», or «−N I A B sin θ» with the coil's own current and one sentence: the torque turns the normal towards the field.

### S-6 (should-fix): the Russian README names parts otherwise than the page
**Where.** `W/README.ru.md` (rule 13 of `AGENTS.md`: a document names a part of the interface by that part's label). The English one agrees.
**Evidence.** README / page: «петля» / «рамка»; «гибкие выводы» / «гибкие провода»; «одна катушка наоборот» / «катушки навстречу»; «Подъём груза»
(cost table) / «Подъёмник»; «Откуда мы знаем, что это верно» (title of 3 and in 4) / the link «Почему этому можно верить», which the READMEs of s27, s35,
s37 name rightly; «N·I·A·B·sin θ» / «N·I·S·B·sin θ»; «действующая длина» / «эффективная длина»; «КПД установившегося движения» / «КПД при равномерном
подъёме»; «круг шириной» / «диаметр окружности». Also «раскаляется» for a wire 82 K warmer than the room: «сильно нагревается».
**Fix.** The page's words.

### S-7 (should-fix): «0.00000000» for a zero
**Where.** `W/worlds.py`: `_r` keeps significant digits, so a residue of the sum stays.
**Evidence.** The loop along the field, 6 A: F = 1.2·10⁻²⁰ mN, ∫B dl, the effective length, F/(I·L) and the share are shown as «0.00000000» (RU
«0,00000000»), five lines beside «0.000 ± 0.035 g» and «sin 0». The coil at 0, 180, 360° with flexible leads or turned brushes: torque
2.9·10⁻¹⁵ mN·m, «0.00000000 mN·m», while the commutator gives «0.000». Lab 2's table: «−0.000» for sin 360°. EN, RU, both sizes. Eight zeros say
«measured to eight places» in a world that teaches errors.
**Fix.** Below 10⁻⁹ of the bench's largest value: 0.

### S-8 (should-fix): one coil the wrong way round: the beam bends, the text says that nothing acts
**Where.** `W/web/view.js`, `drawBeam` («the coils' fields cancel in the middle», no arrow F if `Bz` is 0); no text in Lab 5's hints, in the
approximations or in the READMEs.
**Evidence.** 200 V, 3 A, the engine's path: where it meets the glass the beam is 2.8 mm below its start and **17.0 mm out of the picture's
plane** (300 V, 1.5 A: 0.3 and 8.4 mm). The gun stands 60 mm off the axis, where the opposed coils leave a field along the radius. The page shows a slight
bend downwards, B = 0.053 mT, «the fields cancel», no force. A student has to conclude that the Earth's field bends it, and does not see
the larger part.
**Fix.** Say it: «in the middle the coils' fields cancel; at the gun, 60 mm off the axis, a field along the radius remains: it carries the
beam {z} mm towards you / away from you by the glass» with the frame's number.

### S-9 (should-fix): force arrows that do not measure force
**Where.** `W/web/view.js`, `drawBeam`: v and F always 34 px; `drawAlong`: the red arrows «the force on each stretch».
**Evidence.** In Watch «The coil current is raised» the force grows about seven times from 0.35 to 2.6 A, the caption says «a stronger field», and
the arrow F keeps its length; on Explore the same from 1.0 to 3.0 A. On all other benches the arrow's length is true and its scale is printed
(checked: «force 5 mN», «20 mN», «50 mN»), so the eye trusts it here too. The side view's arrows are to one scale for all points, but no scale is printed.
**Fix.** F to scale (v's length is constant with U anyway), or «arrows: direction only» at the picture; a scale «{f} mN per centimetre of wire» in
the side view.

### S-10 (should-fix): Lab 2: a tick without effect
**Where.** `W/lab.py`, part `torque`: `"overlays": ["lines", "uniform"]`; the chart that `uniform` belongs to is not drawn in Lab work.
**Evidence** (`act.mjs`, EN and RU: every tick on and off, every value of every control, the canvases and readouts compared). «the same coil in a uniform
field» changes no pixel and no readout in Lab 2. All other ticks and controls change something, but one: «The scale's zero» (Lab 6), whose
0.2 mm are seen only in the table, as they should be.
**Fix.** Take `uniform` out of this part.

### S-11 (should-fix): the positive charge comes back through the glass
**Where.** `W/web/view.js`, `drawBeam`, `on.positive`: the electrons' closed path mirrored and cut by the bulb's circle.
**Evidence.** 1.5 A, 300 V, the tick «the path of a positive charge»: the dashed line goes from the muzzle to the glass on the right, and a second
piece runs from the glass on the left back to the gun. The gun is 60 mm below the centre of a bulb of 80 mm radius: every such circle of this screen meets the
glass, and the world says of the electrons that beyond the glass there is no beam. The words of the label lie on the dashed line (both sizes).
**Fix.** End the mirrored path where it first meets the bulb, with the mark «meets the glass»; the label below the line.

### S-12 (should-fix): the enlarged 100 mm mark on every point of Explore
**Where.** `W/viz.py`: `mark_mm` 100 by default, hidden on this screen; `drawBeam`: `if (b.mark) closeUp(…)`.
**Evidence.** On Explore no control and no text speaks of a mark; the picture shows the 100 mm mark in yellow and a frame «the mark, enlarged; lines:
1 mm». The beam is inside the frame at 13 of the 276 points; at the other 263 it is an empty yellow frame that on the phone covers a quarter of the
picture's width.
**Fix.** No mark on Explore, or the frame only where the beam is within it.

### Nits
* **S-13, the words of the Russian page.** «Отметка, мм» (the control; taken from another world) beside «метка» in the task, the hint, the frame and the
  instruments of the same Lab 5; «Время после переключения» (taken from another world; in the live run's instruments) beside the chart's «время после включения»; «к нам / от нас» in the
  controls, «к вам / от вас» in the captions and the drawing; «поля катушек … уничтожаются»: «компенсируют друг друга».
* **S-14, units in the drawing.** The dimension labels change their unit: «x = 1.47 cm» and «x = 5.95 mm», «r = 1 cm» and «r = 5 mm», beside millimetres in the
  captions, controls and tables. At the tick of the caption «1 A: it rests 13.6 mm out» the picture still swings and reads 1.47 cm.
* **S-15, letters.** The loop along the field with two magnets a side: N and S at the gap stand behind the loop's legs. Lab 1, the thin wire, the current
  into the screen: «the magnet's length along the wire: 40 mm» lies under the red arrows (both languages, 390). «B at the wire's middle» also for the loop. In a live run at 1280, RU, the line over the side view is cut: «сила на каждый отре».
* **S-16, the meters.** «87V [5.893 V]», «87V [0.521 A]» and «GS 6 V» on the lift's circuit: on Explore nothing says that 87V is the meter's name; beside a
  voltage it reads as 87 volts. (`s31_induction` writes the same.) «Fluke 87V» once under the picture, or «V», «A».
* **S-17, Watch «The model motor starts».** The commutator beside the coil has no name there: «The commutator is drawn at the end of the shaft nearer to
  you» is shown only on Explore and in Lab work.
* **S-18, the task sheet.** Part 2 asks for a reading every 15° with the commutator and again with leads, 50 readings; the table has 14 rows (Part 5: 18, Part 6:
  24). RU, part 3: «Постройте график оборотов за 0,6 с в зависимости от отпущена под углом, °»: the column's name must be a noun, «угол отпускания, °»;
  the bench's text quotes the maker in English inside a Russian sentence (with a translation).

## Checked and right

Pictures of 70 states of the screens, recordings and lab parts, EN and RU, 1280x800 and 390x844; the light ones looked at one by one or on contact
sheets, the dark ones by a sample of 21; compared with the readouts:
* Force on a wire: the force on the wire up for a current towards the viewer in a field to the right and down for the other way, F′ on the magnets
  opposite, the balance's sign with F′; the poles S N | S N; the side view's current and field marks; the loop from above; the area and the effective
  length; the arrows' lengths against the printed scale.
* The coil at 0, 45, 90, 125, 144, 225, 252, 270° and with the brushes turned by 45, 90, 180°: ⊗ and ⊙ on its sides, the forces, the halves of the
  commutator, + and −, the reversal past the gap; in Watch and in Lab 3 the coil turns the way its forces point.
* The lift: the weight's height, the displays and their moments, the current's way in the circuit, the band of the efficiency.
* The beam: the side it turns to for each setting of the coils, F to the inside of the circle, the marks passed against the circle's width, the enlarged
  mark's distance, where it meets the glass, the words «towards you / away from you», «south / north».
* The wires: attraction for equal currents and repulsion for opposite ones, also with both reversed; the field's sense; the arrows' scale.
* The swing: the side, the reversal of the current, ⊗ and ⊙, the force's scale.
* The captions' numbers against the frames at their ticks (but S-14).
* «Compute live» from the three recordings, the five Explore screens and the six parts of Lab work, EN light and RU dark at 1280, and from six of them RU at
  390 (there from the menu): the full player opens in 2–4 s (for the beam the time was not measured) on the same set-up, with the same picture and no error.
* The task sheet with its three variants, EN and RU: nothing over the edge of a page.
* No page error and no console error in any of these runs; no horizontal scroll on the phone.
* `schematic.js`: `values: false` and the smallest size of a symbol do what the comment says and touch no other world's drawing.

## Not checked

* The numbers behind the pictures (the other half of this review), except where a finding needs one.
* Browsers other than Chromium; a real phone; the keyboard and a screen reader; the texts for screen readers of the schematic.
* Sizes between 390 and 1280 px and over 1280 px, except the tall window used for the tables.
* The static site (Pages): only the server's page was opened.
* The mutants were run in English only.
* Not every point of Explore: 27 of its states were looked at; of the rest only that each value of each control changes something, not the
  combinations.
* The Russian of the approximations' and checks' panel was read in the catalogue, not on the page.
