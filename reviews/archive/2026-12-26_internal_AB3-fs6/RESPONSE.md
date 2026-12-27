# Response to review AB3-fs6: the schematic's bodies for S29 and S30 (step F-S6 of AB3)

**Processed 2026-12-26** by step P-FS6, a subagent that wrote neither the review nor the code under review
(`../README.md`, rule 1 for responding), under the integrator's brief for AB3. Worked in the step's snapshot; the
integrator merges it. The review's text is kept as delivered.

**Decisions:** all 11 findings hold; every one was checked first. F-1 … F-8 and F-10 fixed. F-9 and F-11 fixed in part:
one refusal that F-9 asks for would refuse a winding S30 computes (rejected, with the evidence below), and F-11's
distance is the world's, stated as such. One bug more was found while fixing F-5. Corrections tagged [error in earlier]:
F-3 (the bench `motor` had its «+» at the wrong brush for the end it shows), F-1 («132 of 132» read as coverage).

## Environment and checks

Docker, CPU only, at most two containers at a time, 2 CPUs and 3–4 GB each, `--user` the host's: Node tests and mutants
in `node:24` (mutants on a copy), the browser in `mcr.microsoft.com/playwright:v1.66.1-noble`, the Python tests in
`lfphys-viz`. The processing's scripts and outputs are in the step's work folder, `process/`, outside the repository.

| script | output | what |
|---|---|---|
| `node.sh`, `after.sh` | `out/node.txt`, `out/suite.txt`, `out/pytest.txt` | the module's tests, the player's whole suite, the catalogue, licences and boundary |
| `neg.sh` | `out/neg_tests.txt`, `out/neg_i18n.txt` | negative controls: the added tests on the reviewed code, the catalogue without the four new texts |
| `mutants_p.mjs` | `out/mut0.txt`, `out/mut1.txt` | the review's 87 mutants and the author's 132, read from their own files, and `mutants_own.mjs`'s 58, which undo or bend the fixes |
| `after.sh` | `out/hand_after.txt`, `out/edge_after.txt`, `out/last_after.txt` | the review's scripts, unchanged, on the final code |
| `signs.mjs` | `out/signs.txt` | the force on the current in each gallery bench that shows its field's source, against I dl × B |
| `gallery/gallery.mjs`, `gallery/motion.mjs` | `out/gallery.txt`, `out/motion.txt` | 20 benches drawn, and swept over their travels |
| `gallery/regress_fs6.mjs` | `out/regress.txt` | the older drawings, by the base's code and by the final one |

Results in brief:

- **Node:** `schematic.test.mjs` **71 of 71** (56 before, 15 added); the player's whole suite **161 of 161**. On the reviewed code
  11 of the 15 fail; the other four, all of F-1, pin code that was right and untested.
- **Mutants:** the review's 87: **86 killed, r63 equivalent** (23 before); the author's **132 of 132**; the processing's own
  **58 of 58**. For 23 of the first two sets the processing had replaced the text; they make the same change in the new one.
  The archive's mutants of F-S5's code: 61 of the 61 that still apply.
- **The review's own scripts:** `hand.mjs` 4733 of 4733; `edge.mjs` and `last.mjs` show the changes described below.
- **The older drawings:** 12 327 per version (12 009 drawn, 318 refused alike), **0 differ** in pixels, record or text. The three
  anchors that round magnets gained (F-5) were set aside before the records were compared. Negative control, lines 0.1 px
  wider: 4001 of 4109 differ.
- **Browser:** the gallery 80 of 80 without an error, a problem, a text over a text or anything outside; 2408 drawings over the
  benches' travels, nothing outside; the forces on the currents agree with I dl × B.
- **Python:** `test_i18n.py -k "not every_text_a_world_sends"`, `test_licences.py`, `test_boundary.py`: **133 passed**. Four msgids
  added (63 in all); with the reviewed catalogue the test names exactly these four.
- Not run: the whole engine suite (the integrator's).

## Findings

### F-1 (should-fix) — the tests leave most of a second set of mutants alive — **fixed** [error in earlier]

**Checked:** the review's script, unchanged, on the files as reviewed gives its table line for line: 23 of 87 killed
(`out/mutants_reviewed.txt`). «132 of 132» was true of the author's set and said nothing about what that set left out.

**Change** (`tests/schematic.test.mjs`): six tests «P-FS6 F-1 …», on `bodyGeometry` and `bodyView` with the axis turned,
`d` given and i of both signs: every current's arrow and record; the axes, the normal, the gaps and the brushes; `d` and
its travel for each kind that has one; each part of a magnet, a balance, a needle and a solid in its place; the wires,
the swing and the loop. The canvas code is run by `createSchematic` itself on a page's least (`drawnOn`: elements that
keep their children, a context that records): the arrows' scales at the arrows' own scale, in a strip kept free, force
and field in two colours, the motor's M and its line. No code was moved to make it testable.

**Verified:** 86 of the review's 87 killed; r63 is equivalent, as the review says.

### F-2 (should-fix) — a pose that is not a number is drawn as zero — **fixed**

**Checked:** `edge.mjs` gives the review's output, line for line.

**Change** (`schematic.js`): `pose(p, key)` and `moved(P, p)`. A pose the frame leaves out is rest, as before. One that is
present and no finite number is refused: «K's phi is null, not a number: its pose is not known»; so are a `d` that is not
two numbers, a null bow, and an angle given as `phi_deg` or `theta_deg`. `frameBodies` then leaves the bodies out and
says why. It covers the needle, the swing, the loop, the armature, the commutator, a solid's z and `d`, and the `d` of
magnets, which is new in F-S6.

**Left as it is:** a balance's `m_g`, a wire's `i` and a magnet's `v` that are null. Nothing is drawn for them (a dark
display, no ⊗/⊙, no arrow), so no number is claimed. **F-S5's kinds keep the habit** (a tube, masses, a pulley, a
dynamometer, a lever, a ring bar, a magnet's z and phi; each checked with null, `out/fs5_null.txt`): their behaviour stays
identical in this step → an item for STATUS, its text in `final.md`.

**Verified:** «P-FS6 F-2»: null, NaN, Infinity and a text for each kind, an absent pose for each, and the frame's problem.

### F-3 (should-fix) — which brush is «+» depends on the shaft's end, which is not stated — **fixed** [error in earlier]

**Checked** by a derivation of my own. The current that enters the coil runs from the commutator along the side of the
half it enters by: toward the viewer (⊙) from the far end, away (⊗) from the near end. With i = s·I and I > 0, brush 0
stands on the half whose side shows ⊙. So it is the supply's «+» at the far end, and brush 1 is at the near end. The
review is right.

**Change:** the settings' comment and RULES.md (the bullet and the table's row for `Commutator`) say which brush is «+» at
either end, and that the world must say which end it draws. `signs` must be two texts. The gallery's bench `motor` shows
the near end and now has `["−", "+"]`. The sentence for S30 is in `final.md`.

**Verified:** «P-FS6 F-3»: five angles × both ends, from the drawn marks and halves; the refusals.

### F-4 (should-fix) — `solid` refuses brass — **fixed**

**Change:** `brass`, with a fill and an ink of its own, and «латунь». The refusal's test uses lead.
**Verified:** «P-FS6 F-4»; the bench `magnetsOnBalance` has brass ballast, distinct from the wood in both themes.

### F-5 (should-fix) — a round magnet has neither a bar's anchors nor its text — **fixed**

**Change:** every round magnet has `centre`, `top`, `bottom`. At a point at rest, moved freely, or standing `on` something it
says «magnet Ø 1.5 cm × 3 cm, its north pole pointing upward». In a coil or a tube, or at a point with a `z`, `v`, turn or
their travels, it keeps F-S5's record.

**Found while fixing it:** a cylinder seen end-on and turned stood on a surface as if it were a square: at 45° its rim
floated above the surface. It now rests by its radius at every turn.

**Verified:** «P-FS6 F-5», with S29's Lab 5 (the cylinder on the wooden block, a force at its centre); the older drawings'
texts are the same. Their records gain the three anchors, which is this fix; the comparison sets only them aside.

### F-6 (nit) — `division_g` is honoured only as a number of decimals — **fixed**

The reading is the nearest multiple of `division_g`: 12.7 g at 0.5 g shows «12.5 g», 13 g at 5 g «15 g». The kit's 0.01 g is
as before. **Verified:** «P-FS6 F-6, F-7», nine readings with both signs.

### F-7 (nit) — `dead_deg: 0` is refused — **fixed**

0 is accepted: the halves touch. At an edge the contact is the one after it, as in the engine's `Commutator.sign`.
**Verified:** the edges at θ = 0 and 180°, and 144 angles × 3 brush angles with both brushes always on two halves.

### F-8 (nit) — an armature's force arrow starts inside its ⊗/⊙ — **fixed**

The mark's radius is worked out once, in the geometry, and the arrow starts at least 1 px outside it. `edge.mjs` now gives
starts of 5.0, 5.5 and 9.0 px for marks of 3.5, 4.5 and 8.0 px. **Verified:** «P-FS6 F-8», five scales × two windings.

### F-9 (nit) — settings a kind does not use are accepted in silence — **fixed in part, one part rejected**

**Change:** refused are, for a slab's face, `stack`, `axis`, `north`, `end_on`, `spin`, `z`, `travel_rad`, a travel along its axis
and a turn; `travel_rad` on a wire that does not swing; `travel_m` and `d` on a swing; `bow_max_m` in section; `depth_m` on
a round magnet; `phi_deg` (F-2). With these, no `travel_m` or `travel_rad` is
taken from a body that has no such motion.

**Rejected:** «coil sides outside the former». S30's design computes such a winding: §6.3, «outside the former, 31 × 45 mm in
one plane», on a block of 44 × 30 × 12 mm. The refusal as asked would refuse it. What cannot be is a winding that stands
clear of its former, and that is refused.

**Verified:** «P-FS6 F-9», with S30's 31 mm over 30 mm accepted.

### F-10 (nit) — `onWire` beyond a bow's points is not on the drawn wire — **fixed**

The bow is carried to the wire's two ends once, and `onWire` reads the line that is drawn: at −75 mm both now give 194 px.
**Verified:** «P-FS6 F-10», 41 places along the wire.

### F-11 (nit) — the needle bench shows neither the distance nor the pivot's band — **fixed in part**

**Change:** the needle's state takes `band: [from, to]` (rad, the same sense as `phi`): a coloured sector between the needle's
tip and the scale, and the words «its pivot can hold it from 46.2° counterclockwise to 44.6° counterclockwise».

**Not built:** a view from the side. The distance is perpendicular to the view from above. RULES.md and `final.md`, «Left out»,
now say that the world gives it: a label, or a second view made of a `conductor` in section and a `dimension`.

**Verified:** «P-FS6 F-11»: the sector's place, sense and width, its words, the refusals of a band that is none.

## The review's side note

S04's `t("T")` becomes «Тл» in Russian: confirmed in the merged catalogue, older than F-S6 and not touched here. Its text for
STATUS is in `final.md`.
