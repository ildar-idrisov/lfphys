# Review AB3-fs6: the schematic's bodies for S29 and S30 (step F-S6 of AB3)

**Status: awaiting processing.**

- **Reviewer:** internal (Claude subagent, R-FS6). I wrote none of the code under review.
- **Date:** 2026-12-26.
- **Under review:** the difference between AB3's base and F-S6's snapshot, and only it:
  - `visualizations/player/js/schematic.js` (the new kinds, the extended `magnet`, `masses.discs`, `wound`, `offset_m`,
    `layer`, the arrows' scale, the circuit symbol `motor`);
  - `visualizations/player/js/tests/schematic.test.mjs` (the 16 new tests);
  - `visualizations/RULES.md` («AB3's bodies», the three rows of the conventions' table, the tests list);
  - `visualizations/locales/ru.json` (59 msgids).

  The hashes are in `reviewed_files.sha256`. The author's `final.md` was read as a list of claims to check.
- **Not reviewed:** the older schematic code; E-LOR's physics (its draft `dc_motor.py` and `clamped_wire.py` were run only to
  compare conventions); E-MAG, which did not exist; the author's gallery as code (its pictures were looked at).
- **Environment:** CPU only, 2 CPUs, 3 GB a container. Node checks and mutants `node:24`; the browser
  `mcr.microsoft.com/playwright:v1.66.1-noble` (Chromium), pages from the scripts' own static server; Python `lfphys-viz`.
  Mutants ran on a copy.
- **Scripts and outputs** are kept in the step's work folder, `review/`: `elor_table.py`, `hand.mjs`, `edge.mjs`, `last.mjs`,
  `mutants_r.mjs`, `fuzz.mjs`, `render.mjs`, `zoom.py`; `out/`.

## Summary

| severity | count | ids |
|---|---|---|
| error | 0 | none |
| should-fix | 5 | F-1 … F-5 |
| nit | 6 | F-6 … F-11 |

I found no wrong sign, factor or unit in the code. The findings are gaps in the tests, in what is refused and in what S29 and
S30 need.

**Mutant score of the repository's tests on F-S6's code:** of my 87 mutants, none of them among the author's 132,
**23 were killed**. One of the 64 survivors (r63) is equivalent, so the score is 23 of 86. See F-1 and the table at the end.

**Confirmed by my own code:**

- **The geometry and the texts, 4733 of 4733 comparisons** (`hand.mjs`: its own 3-D vectors, and E-LOR's Python run for the
  tables; none of the step's tests used):
  - the torque of the armature's drawn ⊗/⊙ has the sign and the |sin θ| of `RectCoil.torque_path` (240, three field axes);
  - the half on each brush is `Commutator.sign`'s (360), and it is the half drawn there (720), at dead arcs of 5–30°, brushes
    at −30 … 200°, θ over ±4π;
  - the loop from above and from the front: ends, legs, foreshortening, the current's words, the force's sense by d × B;
  - the swing's place and mark; the bow for loads of both signs on three axes; the needle's place and words for any `north`;
  - a magnet standing on a tilted top; the arrows' lengths; the stated scale's value (1, 2, 5 × 10ⁿ) and length (500).

  The three new rows of RULES.md's table hold on E-LOR's draft code, so open item 6 of `final.md` can be closed for that draft.
- **The older drawings are unchanged.** `fuzz.mjs` took S31's and S08's layouts and seven circuit layouts, changed one to three
  of their numbers, switches or states at random, and drew each with the base's and the step's code in one page. In 9000 cases
  4566 were drawn by the base, and **0 differ** in pixels, record or text. 4414 were refused and 20 threw, in both versions alike.
  One refusal is worded differently (60 cases): a magnet without a place is now «hangs on nothing», before «at an unknown point
  undefined». This is my own sample; I did not repeat the author's 12 327 drawings.
- **⊗ and ⊙ can be told apart** at the least radius (5 px) at one device pixel per CSS pixel, in both themes. I suspected they
  could not, and the magnified pictures refute it.
- **The catalogue:** 59 msgids added, none changed or removed, none in conflict with another catalogue.
- `schematic.test.mjs`: 56 of 56.

## Findings

### F-1 (should-fix) — The tests leave most of a second set of mutants alive

**Where:** `visualizations/player/js/tests/schematic.test.mjs`, the F-S6 tests.

**Evidence:** 63 non-equivalent mutants of 86 survive. `final.md`'s «132 of 132» is true of the author's own set and does not
measure coverage. The survivors that would put wrong physics on the screen:
- the loop's current arrow against its current (r46), the loop's words reversed (r48), the wire's and the arrow's records with
  the direction reversed (r34, r65), the armature's normal drawn backwards (r54), the swing at rest hanging up (r39);
- the `axis` of the loop, the armature and the commutator ignored (r47, r55, r59);
- the displacement `d` of a slab, a wire, a section and a loop ignored (r01, r44, r45, r50), a bar's non-zero `z` not said (r10);
- a solid's `left` and `right` exchanged, its `top` at its middle, wrong normals (r23–r26, r31), a slab in a bore accepted (r08);
- an armature's and a loop's `travel_rad` refused or missing (r72, r73): the author's own bench `motor` states one;
- all of the canvas code: the arrows' scales not drawn, their strip not kept, the scales at another scale than the arrows, force
  and field in one colour, the motor's letter and line (r77–r82).

**Fix:** one assertion each, most of them on `bodyGeometry` or `bodyView` with `axis`, `d` and i of both signs. For the canvas code,
draw once on a recording context, or move the strip's height and the motor's symbol into exported functions.

### F-2 (should-fix) — A pose that is not a number is drawn as zero, and nothing says so

**Where:** `schematic.js`, `num(S(p).phi, 0)` and `num(S(p).theta, 0)` in `needle`, `conductor` (the swing), `loop`, `armature`,
`commutator`; `shift` for `d`.

**Evidence:** `edge.mjs`, with a state of null, NaN, "0.5" or Infinity:
- needle: «its north pole at the scale's zero», drawn pointing north;
- swing: «hanging straight down»; armature: «turned by 0°», with ⊗ and ⊙;
- a solid's d [null, 0]: drawn at its place.

`info.problems` is empty each time. Only `vector` refuses («F's v is not one vector [x, y]»). The world's frames carry a missing
number as null, so a failed computation would be shown as a needle at rest in the meridian. F-S5's bodies have the same habit;
in S29 the angle is the result, so it matters more here.

**Fix:** for the new kinds, tell an absent state (rest, as now) from one that is present and not finite: refuse it as `vector` does, or
add it to `problems` and draw no pose. A test with null and NaN for each kind.

### F-3 (should-fix) — `commutator.signs` is undocumented, and which brush is «+» depends on the shaft's end, which is not stated

**Where:** `schematic.js`, `commutator` (the settings' comment, `bodyView`'s `p.signs`); RULES.md, «`armature` and `commutator`».

**Evidence:** `last.mjs`, armature i = s·I with I > 0, signs ["+", "−"], θ = 30, 60, 120, 210, 300°: the half on the «+» brush always
belongs to the side marked ⊙, whose current comes **toward** the viewer. The current enters at «+», so this is right only if the
commutator is at the far end of the shaft. At the near end, where a reader looking at it face-on would place it, the current would go
away along that side, ⊗. `motor100_2x.png` shows it: «+» touches the pale half, and the pale side carries ⊙. The author's bench `motor`
uses the same signs. Neither the comment nor RULES.md mentions `signs`; one text, a string or numbers are accepted.

**Fix:** document `signs` (two texts, checked) and state the end: with I > 0 entering at brush 0, the commutator is at the far end; seen at
the near end the two signs are exchanged. Correct or caption the gallery's bench, and give S30 the sentence.

### F-4 (should-fix) — `solid` refuses brass, which S29's kit has on the balance

**Where:** `schematic.js`, `SOLIDS`, `SOLID_INK`; the test that pins the refusal.

**Evidence:** S29's design, §3: «the magnet stands on a 100 mm wooden block, fastened to it; block and brass ballast 800 g together hold it
down against a pull upwards», and §5.3 lists «no ballast» as a wrong way. `solid` with material "brass": «S's material is brass, not one of iron, wood,
cardboard, paper, plastic, aluminium, copper».

**Fix:** add brass (fill, ink, the msgid with «латунь»), and use another material in the refusal's test.

### F-5 (should-fix) — A round magnet has neither the anchors nor the text of a bar, and S29's Lab 5 stands one on the balance

**Where:** `schematic.js`, `magnet` (`anchors`, and its record in `bodyView`); RULES.md, the bullet `magnet`.

**Evidence:** S29's Lab 5 uses the N42 cylinder, Ø 15 × 30 mm. `last.mjs`:
- a force at its `centre`, `top` or `bottom`: «M has no anchor centre (north, south)»; the same magnet given as a bar has all of them.
  The author's bench `coilOverMagnet` puts the arrow at `north` with an offset instead;
- standing on a block it says «z = 0 cm, v = —»: neither what it is nor where its north pole points. A bar in the same place says
  «magnet 3 cm × 1.5 cm × 1.5 cm, its north pole pointing upward».

RULES.md's sentence on `centre`, `top`, `bottom` does not say that a round magnet lacks them.

**Fix:** give the round magnet the three anchors (they change no drawing). When it stands `on` something or has no `z`, `v` or travel,
give it the bar's sentence with its diameter. F-S5's record for a magnet in a coil or a tube stays.

### F-6 (nit) — `division_g` is honoured only as a number of decimals

**Where:** `schematic.js`, `balance` in `bodyView`; RULES.md («shown to `division_g`»).

**Evidence:** d 0.5 g, 12.7 g shows «12.7 g»; d 2 g or 5 g, 13 g shows «13 g»; d 0.05 g, 1.234 g shows «1.23 g». Such balances cannot
show these. The kit's 0.01 g is right.

**Fix:** round to the nearest multiple of `division_g`, or refuse a division that is not a power of ten.

### F-7 (nit) — `dead_deg: 0` is refused, and it is E-LOR's default

**Where:** `schematic.js`, `commutator`.

**Evidence:** `Commutator`'s default is `dead_arc = 0.0`; the schematic says «C's dead_deg is 0, not a positive number». A world that
passes the engine's value through, as RULES.md's table says to, fails at `compose`.

**Fix:** accept 0 (halves that touch), or say in the table that the drawing needs a gap.

### F-8 (nit) — On a large drawing an armature's force arrow starts inside its ⊗/⊙

**Where:** `schematic.js`, `armature`'s `clear` (at most 5 px) against the mark's radius in `bodyView` (up to 8 px).

**Evidence:** the arrow starts 5.0 px from the mark's middle at every scale; the mark's radius is 3.5, 4.5 and 8.0 px at 2000, 4000 and
8000 px/m. RULES.md promises that the marks stay readable. At the gallery's scale they do.

**Fix:** take the same radius in both places.

### F-9 (nit) — Settings a kind does not use are accepted in silence

**Where:** `schematic.js`, the settings of `magnet` (`face`), `conductor`, `armature`.

**Evidence:** nothing is refused or said for: a slab's face with `stack: 2`, `travel_m`, `axis` or a state `phi`; `travel_rad` on a
wire that does not swing; `travel_m` on a swing; `depth_m` on a round magnet. A state `phi_deg` for the needle is ignored too, and an armature's sides may lie
outside its former. The travels are the costly ones: the placement does not keep their room.

**Fix:** refuse at least a travel that a kind does not use, and coil sides outside the former.

### F-10 (nit) — `onWire` beyond a bow's points is not on the drawn wire

**Where:** `schematic.js`, `onWire`; its comment «beyond them on the axis».

**Evidence:** with a bow given over the middle half of the wire, `onWire` at −75 mm gives y = 188 px, the wire is drawn there at 194, the axis is
at 200. E-LOR's `bow` covers the whole wire, so S30 does not meet it.

**Fix:** use the drawn line's own interpolation, or refuse a bow that ends short of the wire's ends.

### F-11 (nit) — The needle bench has no picture of the distance and of the pivot's band

**Where:** `schematic.js`, `needle`; `final.md`, «Left out».

**Evidence:** S29's design, §5.2, «Wire and needle»: the reader sets the distance {2, 3, 5, 10 cm} and reads «the band where the pivot can
hold it». `needle` is seen only from above, so all four distances give the same drawing (the gallery writes «50 mm»), and its scale has
no sector. `final.md` does not list either as left to the world.

**Fix:** a band [phi0, phi1] on the scale, and either a view from the side or a sentence that the distance is the world's label.

## Side note, not from this step

S04's Russian label of the thread's tension, `t("T")`, becomes «Тл»: the merged catalogue already had "T" as the tesla before F-S6 (from p02 and u46).
One for the shared list of open items.

## Mutants

One change each in `schematic.js`, run against `schematic.test.mjs`; the unchanged file passes.

| id | change | result |
|---|---|---|
| r01 | a slab's d ignored | survived |
| r02 | a slab's depth not said | killed |
| r03 | a bar's size: width for depth | killed |
| r04 | a stack's outlines missing | survived |
| r05 | a slab's top normal down | survived |
| r06 | a bar's top normal down | killed |
| r07 | a bar fits a bore as wide as its diagonal | survived |
| r08 | a slab in a bore accepted | survived |
| r09 | a bar's name on the wrong side of its letters | killed |
| r10 | z said though given a bar's text (z ≠ 0 dropped) | survived |
| r11 | the pan's plate through the housing | survived |
| r12 | the display of the housing's height | killed |
| r13 | the pan as wide as its radius | killed |
| r14 | the text of an overload with a display | survived |
| r15 | the display's overload with the world's text ignored | survived |
| r16 | the pan's anchor's normal down | killed |
| r17 | the needle's width twice | survived |
| r18 | numbers every 45° by default | killed |
| r19 | the scale's marks outward | survived |
| r20 | the needle's letters on the needle | survived |
| r21 | the needle not over its scale's circle | survived |
| r22 | the needle's record in radians as deg | survived |
| r23 | a solid's left and right swapped | survived |
| r24 | a solid's top at its middle | survived |
| r25 | a solid's right normal up | survived |
| r26 | a solid's base normal up | survived |
| r27 | a sheet drawn across | killed |
| r28 | a sheet's colour of its fill | killed |
| r29 | a solid's side ignored | survived |
| r30 | a solid in a coil: its layout z ignored | survived |
| r31 | the legs' normal | survived |
| r32 | the wire's current arrow against the current | killed |
| r33 | one clamp in the middle | survived |
| r34 | the wire's record direction reversed | survived |
| r35 | a seen-through wire's edges both on one side | survived |
| r36 | the swing's strand to its rest | survived |
| r37 | the swing's rest undashed | survived |
| r38 | the swing's angle in radians as degrees | killed |
| r39 | the swing hangs up at rest | survived |
| r40 | a wire's side ignored in section | survived |
| r41 | a wire drawn thinner than 3 px | killed |
| r42 | a wire drawn at its radius | survived |
| r43 | the tail's anchor at the head | killed |
| r44 | the wire's d ignored | survived |
| r45 | a section's d ignored | survived |
| r46 | the loop's current arrow against it | survived |
| r47 | the loop's axis ignored | survived |
| r48 | the loop's words upside down from above | survived |
| r49 | the front's section drawn at any angle | survived |
| r50 | the loop's d ignored | survived |
| r51 | the front's leg missing | survived |
| r52 | the end-on side's mark reversed | killed |
| r53 | the loop's name's value lost | survived |
| r54 | the normal drawn backwards | survived |
| r55 | the armature's axis ignored | survived |
| r56 | both sides in one shade | killed |
| r57 | the armature's clearance without its sides | survived |
| r58 | gap_deg backwards | survived |
| r59 | the commutator's axis ignored | survived |
| r60 | the brushes' signs exchanged | killed |
| r61 | the brushes inside the ring | survived |
| r62 | the brush's box along the ring | survived |
| r63 | one brush on is on | survived (equivalent: the geometry gives both brushes or none) |
| r64 | the armature's coil sides into the shaft accepted | killed |
| r65 | the arrow's record without its direction | survived |
| r66 | the second arrow not drawn | survived |
| r67 | every arrow drawn from the first base | killed |
| r68 | the legend's arrow leftward | killed |
| r69 | the legend's field in the force's colour | survived |
| r70 | the travel of an arrow on a wire from its first place only | survived |
| r71 | a vector's anchor displaced keeps the rim | survived |
| r72 | a loop's travel missing | survived |
| r73 | an armature's travel missing | survived |
| r74 | a wire's displacement not a travel | survived |
| r75 | a loop's displacement not a travel | survived |
| r76 | the arrow's shaft beyond its head | killed |
| r77 | the scales not drawn | survived |
| r78 | the strip not kept | survived |
| r79 | the scales at another scale than the arrows | survived |
| r80 | force and field in one colour | survived |
| r81 | the motor's letter A | survived |
| r82 | the motor's direct-current line missing | survived |
| r83 | a balance behind its support's layer: over the bodies | killed |
| r84 | the armature under the solids | survived |
| r85 | a drum's turns not drawn | survived |
| r86 | the set's widest disc not taken | survived |
| r87 | the ⊗ and ⊙ swapped where painted | killed |

## Not checked

- The whole engine suite and a CI run (the integrator's).
- The IEC 60617 id of the motor's symbol, the balance's housing and what it shows on overload (`final.md`, open items 1 and 2).
- The new bodies in a real world: none uses them yet.
