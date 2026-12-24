# Response to review AB4-S08: the school world `s08_simple_machines`

**Processed 2026-12-23/24** by step P-08, a subagent that wrote neither the review nor the world (`../../README.md`,
rule 1 for responding), under the owner's delegation of 2026-12-19 (`AGENTS.md` §1). Worked in a copy of the review's
snapshot (HEAD d81c221 + processed F-S5 + processed E-RIG + W08's world); the integrator merges it. The review's text,
scripts and outputs are kept as delivered.

**Decisions: all 17 findings accepted and fixed; nothing rejected or deferred. No engine change** (F-4 is met by the
world's start state). Corrections tagged [error in earlier]: F-1 (the references), F-4 (the thread pushing), F-6 (the
pulley's whole mass in the sheave), and one found by this processing: **at the drag tolerance W08 chose (1e-12), the
start of F-4 left one run's energy ledger 4.4·10⁻⁸ off (10°, felt, 110 g) against the check's 10⁻⁸**: the drags now run
at 1e-13 (every set-up ≤ 8.8·10⁻¹², `response_checks/out/ledger.txt`). Status per item as `AGENTS.md` §3.11.

## Environment and checks

Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`), `--cpus 2 --memory 4g --cpuset-cpus 8-11` (the gates only),
containers `lf-ab4-p08-*`, at most two at a time; mutants on separate copies of the tree; the browser in
`mcr.microsoft.com/playwright:v1.58.2-jammy` against a private server (port 18751; the drawing mutants' 18752) holding
this processing's build.

**The rebuild** (`site/record.py --world s08_simple_machines`, 2 CPUs): 2.23 MB (2 231 432 B; W08's 2.09 MB), 0 refused,
every check of every point ✓, 16.8–18.1 s of the atlases' CPU over two builds (W08 15.5 s), 27 s of wall. What grew:
the incline's samples are sent with every frame (F-2: `pulled_felt` 39 → 47 kB, Explore «Incline» 573 → 620 kB,
`lab.incline` 1 140 → 1 235 kB) and the drag's rtol 1e-13 (+14 % CPU); what shrank: «Pulleys» 24 → 18 points and
`lab.pulleys` 48 → 36 (F-15). Keys: `pulled` 266b2a0f01e7bde4, `pulled_felt` 592d7e565c1ed549, `lever` 34ed3cf8e877e76c,
`pulleys` 7d430aca6b9cae78, `incline` f93ec119bce55f2b, `lab.lever` af67ec222d60231e, `lab.pulleys` a60c3f465e2a23d7,
`lab.incline` 6693c27fd93aa240.

| script (`response_checks/`) | output (`response_checks/out/`) | what |
|---|---|---|
| `mutate_p08.py` (the review's `scripts/mutate_rw08.py` with its search strings adapted where the code changed, marked «P-08:», + 10 own) | `mutants_p08.txt` | the review's 45 mutants and 10 of the processing's code, without a build |
| `drawmut.sh` (the review's, with this step's container names, port 18752, and a build for every mutant); the review's `scripts/drawmut.py` unchanged | `drawmut/` | the review's 8 drawing mutants against `s08_screens.mjs` EN 1280×800 |
| `s08_numbers.py` | `numbers.json` | every number the README, the captions and STATUS quote, from the worlds |
| `s08_ledger.py` | `ledger.txt` | the incline's energy ledger over the 48 set-ups at rtol 1e-12 and 1e-13 |
| pytest, site, browser | `tests_nobuild.txt`, `checks_a.txt`, `i18n.txt`, `readme.txt`, `site_*.txt`, `browser_*.txt`, `poster.txt`, `record.txt` | the world's tests with and without the build, the shared tests, the site's build and check, `demo_screens.mjs` and `s08_screens.mjs` |

Results in brief: **Python mutants 55 of 55 killed** (the review's 45, of them 22 before; the processing's 10);
**drawing mutants 7 of 8 killed, 1 equivalent** (the review's 8, not run before); the world's tests **77 passed** with the build, 69 passed and 8 skipped without it;
`s08_screens.mjs` **all passed** EN and RU at 1280×800 and 390×844 (720 checks each); `demo_screens.mjs` **all passed** EN
(792 ✓) and RU (828 ✓); the shared checks at the end.

## Findings

### F-1 (error) — the incline's references showed the zeroed-hanging reading — **fixed** [error in earlier]

**Verified first** (`numbers.json`, `inc_10_wood_hanging`): W08's `F_mean_cf` = W_t + μ_k·N − zero_off equalled the
reading zeroed hanging (0.31119 N at 10°) under the label «μ_k·N + W·sin α» (0.36792 N).

**Change** (`engine/worlds.py` `frame`): `F_start_cf` = W·sin α + μ_s·N and `F_mean_cf` = W·sin α + μ_k·N, W the block's
weight with its loads — the formulas' values, whatever the zero. The zeroed-hanging closed form is a readout of its own,
`F_mean_zh` «μ_k·N + W·sin α − w·(1 − sin α): what a dynamometer zeroed hanging reads, held along the board», listed in
Lab part 3's readouts (always valued, so both closed forms stand beside the reading on either zero). A drawer check
«the dynamometer's zero against the way it is held» (the instrument's offset along the board against w·(sin α − cos ψ₀),
10⁻¹²) now says which zero the run took. On the built `lab.incline` at 10°, wood, zeroed hanging: the mean 0.31119 N,
its reference 0.36792 N, `F_mean_zh` 0.31119 N.

**Tests**: `test_the_incline_against_the_stick_slip_closed_form` (both zeros: the references against μ·N + W·sin α
written in the test, the reading against the reference (zeroed as used) or `F_mean_zh` (zeroed hanging)),
`test_way_the_zero_along_the_board` (the built atlas: the same reference on both zeros, 0.36792 N); the review's
mutants 22 and 23 (now: the references made the zero-dependent reading again) killed; the processing's mutants 49
(`F_mean_zh` with 1 + sin α), 50 (the zero check with cos α) and 54 (the readout dropped from Lab part 3) killed.

### F-2 (should-fix) — the plot lagged the pointer by up to 0.5 s — **fixed**

**Change**: `CHUNK_S` removed; `_samples` sends the samples not yet sent with every step of the run (every frame). The
view draws what it has been fed (`record_core.feedView` feeds messages with t ≤ the frame's time, a trace message's t is
its last sample's). `s08_screens.mjs` checks at four played points of «Incline» that the plot's last sample lies within
one sample of the frame's time (1e-5 s for the times' 16-bit quantisation per message): e.g. 10°, felt, frame 2.68 s,
last sample 2.676 s. My screenshot of Explore «Incline» at 2.52 s shows the curve up to the moment. Cost: the
recordings grew (above); `RATE_KB` of s08 0.1 → 0.12 (`pulled_felt` 46 591 B / 500 frames = 0.093 kB).

### F-3 (should-fix) — ways quoted from unrounded indications — **fixed**

**Change**: the Watch caption at 11 s (`viz.py`, `WATCH`) and README §3 Watch now say first what the instruments read
(the dynamometer to its division, the block's weight 1.1 N, h/l = sin 30°): the middle 0.7 N → η 78.6 %, the start's
0.8 N → 68.8 %; the unrounded 0.664 N and 0.767 N (81.2 %, 70.4 %; 77.3 % zeroed along) beside them, labelled
«unrounded»; the zero's effect 0.034 N = 0.34 of a division, «zeroed along the board the middle still reads 0.7 N».
The felt caption: read to its division the middle is 0.7 N again, 78.6 % as on wood — [weakens] with the 110 g block
alone the school 4 N does not tell felt from wood at 30° (unrounded 0.711 against 0.664 N); said so. README §3 row
«zeroed hanging, held along the board»: «the middle reads 0.3 N against 0.4 N, η 63.7 % against 47.8 % (the rounding to
the division enlarges the effect: unrounded the mean 0.311 N against 0.368 N, η 60.2 % against 50.9 %)», and «0.057 N
at 10°, more than half a division». STATUS V60 (ad) and the design's note carry the read values (final.md).

**Tests**: `test_way_the_zero_along_the_board` reads the built points as the instruments read (0.3 / 0.4 N, 63.7 /
47.8 %); `test_the_watch_numbers` and the new `test_the_watch_captions_say_what_the_runs_compute` (every caption
argument against the worlds run in the test, the RU rendering complete).

### F-4 (should-fix) — at 10° the run started with the thread pushing — **fixed** [error in earlier]

**Verified first**: at 10° μ_s ≥ tan α, so `Incline.drag`'s default extension was 0 and the block held the dynamometer's
moving parts (0.0119 N along the board) through the thread.

**Change, world-side** (`engine/worlds.py` `InclineWorld.__init__`): where the block holds by itself
(μ_s·cos α ≥ sin α) the drag gets `extension0` = w·sin α/k, the spring carrying its own moving parts with the thread
just taut; elsewhere `extension0` stays None, the engine's default, bit for bit (a test compares `u0` and the events with
a drag without it). No engine change was needed, so the whole `lfphys/tests` was not run. Effects: zeroed along the
board the indication at t = 0 is 0 (−5·10⁻¹⁸), zeroed hanging −w·(1 − sin α) = −0.0567 N on its stop; the first slip
at 10° (110 g, wood) 0.24835 → 0.24239 s (5.96 ms earlier, P_w/(k·V)); every value after the first slip (the start's
reading, the jerk, the mean, η) unchanged, being the same motion shifted in time. README §2 and §4 no longer say «the
pointer starts on its stop»; STATUS V60 (ai) rewritten (final.md).

The start's event text (F-16) has four cases: the spring holds the block, on the scale or (zeroed hanging) on its stop;
the block holds by itself, the spring carrying only the dynamometer's parts, on the scale or on its stop.

**Tests**: `test_the_incline_starts_with_the_thread_just_taut_where_the_block_holds_by_itself` (both zeros: u0, the
spring's force w·sin α at t = 0, the indication 0 or −w·(1 − sin α), the first slip at (μ_s·N + W_t − w·sin α)/(k·V)
written in the test, the event's case and numbers, the drawer's zero check) and
`test_the_incline_keeps_the_engine_s_start_where_the_spring_holds_the_block` (20°, 30°, 16° zeroed hanging, where the
pointer starts on its stop with the spring holding the block). The processing's mutants 45, 46 (the start undone or
w·sin α dropped) and 51 (the stop case lost) killed.

Found on the way [error in earlier, small]: with this start W08's drag tolerance 1e-12 left the 10°, felt, 110 g run's
energy ledger 4.4·10⁻⁸ off, above the check's 10⁻⁸ (the atlas's runner refused the point). At 1e-13 every set-up is
within 8.8·10⁻¹² (`ledger.txt`), +14 % CPU; `RTOL_DRAG` = 1e-13 and its comment; `test_the_incline_s_ledger_at_10_degrees`.
STATUS V60 (af) updated: the engine's stated 10⁻⁹ is still not reached at its default.

### F-5 (should-fix) — the tests killed 22 of 45 mutants — **fixed**

**Python** (`response_checks/out/mutants_p08.txt`): **55 of 55 killed** — the review's 45 (search strings of 7 adapted to
the processed text, each the same mutation: 6, 11, 22, 23, 29, 33, 42) and 10 of the processing's own code. New tests,
by the review's (a)–(f):
- (a) `test_explore_pulleys_read_the_rope_zeroed_as_used`: Explore «Pulleys»' `F` and `F_div` at all 18 points against
  the rope's pull, and the screen's fixed zero «used» (kills 41);
- (b) `test_the_instruments_read_what_they_say` (all 14 instruments' measurables: 34, 43) and
  `test_the_lab_columns_compute_the_laws` (every formula column evaluated on a row where right and wrong differ: 35–38);
- (c) `test_the_watch_captions_say_what_the_runs_compute` (the recordings' speed 0.5 and «half speed» EN/RU, every
  caption's numbers against the worlds: 33, 39);
- (d) the drawn pointer `bodies.D.F` equals `meas.F` (lever, pulleys; the incline's clipped), the block at S0 + `meas.s`
  (19, 27, 28); `kit.S0` pinned with the README's «5 cm from the board's lower end» (8);
- (e) `test_the_lab_steps_stop_where_their_runs_end` (40);
- (f) `test_the_info_rows_numbers` (the friction band's η by μ_k's band, the axles' and the sheave's bands: 31), the
  middle of the swing against the run's pointer over the last second written in the test (30),
  `test_the_checks_tolerances` (25), the start's text (29);
- the controls' labels and the variants (`test_the_controls_label_what_they_set`: 42, 44);
- mutant 15 (`hole = self.arm`), called equivalent by the review, is not: the live parameter `arm_m` 0.75 m with the
  bearing in the last hole is a hole (0.25 m right of the middle) that the mutant refuses; now tested and killed.

**Drawing mutants** (the review's `drawmut.py` unchanged; `drawmut.sh` with this step's container names and port, and
a build for every mutant — the review's built only base, 0, 1, 2, so mutants 3–7 would have played mutant 2's
recordings): **7 of 8 killed, 1 equivalent** (`out/drawmut/summary_round1.txt`, `summary_round2.txt`; the base passed both times). Round 1 (the processed `s08_screens.mjs`): 1 (the lever's pointer at the rope's pull), 2 (the block at x), 3 (the fixed pulley's hand moved), 5 (the load at the wrong hole), 6 (the sheaves at 2.2R) and 7 (a weight too many: the new «weights drawn are the frame's load») killed; 0 (the pulleys' pointer at the rope's pull) survived, because every pulley point the test visited was zeroed as used, where the reading equals the pull — a Lab part 2 point zeroed hanging over a fixed pulley was added, and round 2 killed it; 4 (the plot drawing every received sample) is **equivalent**: the player feeds a view only the messages up to the moment shown and rebuilds a view that holds later ones (`player/js/record_core.js` `feedView`, line 245), so no sample after the moment ever reaches the view (the review expected this). `s08_screens.mjs` now checks the pointer against the frame's reading `meas.F` (not the
drawing's own state), the weights drawn (`total_g`) against the frame's load, the block against the header's s0 plus
the frame's travel, the plot reaching the moment, and «the plot» offered only on the incline.

### F-6 (should-fix) — the pulley's mass all in the sheave — **fixed** [error in earlier]

**Change** (`engine/kit.py` `split`, `tackle`): each pulley's assumed 20 or 50 g (with its share of the bridge and the
hook: LD 342 23's movable block is a pulley bridge 340 930 with the load hook 340 87) is split into the turning sheave,
10 g (assumed, band 5–20 g, at most the pulley's) and the rest, its frame; a movable block's frame is `Tackle`'s
`block_mass` (n_moving × the rest), carried by the axles with the load; a fixed pulley's frame hangs from the stand, so
only its 10 g sheave loads its axle. A drawer info row gives the band: «the sheave's share of the pulley's mass»
(movable 50 g, 100 g: 0.7502–0.7518 N). Stated in the approximations, the slider's help, README §1, §2, §5 (EN, RU),
STATUS V60 (ae).

Numbers that moved (`numbers.json`; README EN and RU): the movable pulley of 50 g with 100 g 0.7468 → **0.7513 N**,
η 65.7 → 65.3 %, the pulley's lift 32.8 → 32.6 %, the axle 1.5 → 2.1 %; it now **reads 0.8 N (61 %)**, not 0.7 N
(70 %): [weakens] the pull lies just above the half mark and the axles' μ band (0.7463–0.7559 N) spans both readings —
said in README §3's row; of 20 g 0.5997 → 0.6008 N, 81.8 → 81.6 % (reads 0.6 N, 82 %); the 2 + 2 tackle of 50 g 0.5550
→ 0.5505 N, 44.2 → 44.5 %; the fixed pulley's rope zeroed hanging 1.0383 → 1.0291 N (still reads 0.9 N, η 109 %); the
2 + 2 of 20 g still 0.2 N, 123 %.

**Tests**: `test_the_pulleys_against_closed_forms` (the frame's mass, the sheaves' 10 g, the movable pulley's closed form
with the axle carrying load and frame, a new fixed pulley's closed form T₁ = (W(R + ρ) + ρ·m_sh·g)/(R − ρ)); the review's
mutants 6, 11 and the processing's 47, 48 (the split undone, the tackle's frame halved) and 52 (the sheave's band at
another μ) killed.

### F-7 (should-fix) — Russian labels of the bearing and the load — **fixed**

The control is «The ball bearing's hole» → «Положение шарикоподшипника», its options «среднее отверстие» / «крайнее
отверстие»; the load's msgid is S08's own «The load» → «Груз» (schema, controls, measurables); the world no longer uses
«Load» (r14/s32/u45's «Нагрузка»). Seen in the RU screenshots of `s08_screens.mjs` (kept in P-08's notes, `pw/shots_s08ru/`, not in the repository).

### F-8 (should-fix) — the shared texts repeated F-1/F-3/F-4 — **fixed**

The texts for STATUS V60 (ac)–(ak), PLAN, RULES §10 and the design's note are rewritten in P-08's `final.md` with the
processed numbers: no «starts on its stop», the 10° row read (0.3 / 0.4 N, 63.7 / 47.8 %), the references, the split
pulley, the new sizes.

### F-9 (nit) — «the plot» offered on screens without a plot — **fixed** (world-side)

The player lists a view's overlays on every screen (`explore.js`, `lab.js`: a screen's empty list means all), and a
view does not know which Explore screen it is on (`ctx.screen` is the kind). The view now takes its «Show» box off the
screen once the bench is known and is not the incline (`web/view.js` `showBox`; a Lab step's card is rebuilt with it on
every step). A first version hid the box; `demo_screens.mjs` toggles every overlay input it finds and timed out on the
hidden one, so the box is removed instead (demo_screens then says «overlays (none)» there). `s08_screens.mjs` checks the
box on every screen. [neutral] A player option «no overlays» would be cleaner (a shared change, not made).

### F-10 (nit) — «0.7000 N» for a reading to 0.1 N — **fixed**

The readout `F_div` (Lever, Pulleys) carries the instrument's error as its `sigma` (`F_err` = ±0.05 N + half a
division = 0.1 N): the player writes «0.80 ± 0.10 N» (the error's two digits), label «Dynamometer, read to its division,
with its error». Tests pin `F_err`; the processing's mutant 53 (the error doubled) killed.

### F-11 (nit) — the mean's label on the curve — **fixed**

The label stands above the plot's frame at the right (`y0 − 6`), off the curve at both sizes (screenshots
P-08's notes `pw/shots_s08en/s08_en_1280_incline.png`, `…_390_incline.png`).

### F-12 (nit) — «0.10–0.40 m» skips 0.35 m — **fixed**

README §3 (EN, RU): «0.10, 0.15, 0.20, 0.25, 0.30 or 0.40 m»; a test pins `ARMS` and its labels.

### F-13 (nit) — the block weighed whatever the zero — **fixed**

The instrument reads «Dynamometer zeroed hanging, the block hung on it: its weight», its note «the block weighed with the
zero set hanging, whatever zero the drag then uses»; the step's goal and the task sheet's procedure say «weigh the block
with the dynamometer zeroed hanging, set its zero for the drag».

### F-14 (nit) — Russian wording — **fixed**

«то останавливается, то проскальзывает» (both texts), «Найдите КПД наклонной плоскости», «Угол динамометра с вертикалью»
(and the protractor's), «Показание динамометра рывком растёт».

### F-15 (nit) — a fourth 100 g load — **fixed**

The pulleys' loads stop at 300 g (FIPI's three): Explore «Pulleys» 18 points, `lab.pulleys` 36; README «100, 200 or
300 g (FIPI's three loads)»; a test pins the values.

### F-16 (nit) — the start's text at 10° — **fixed** with F-4 (four cases, tested).

### F-17 (nit) — the dynamometer's label off the canvas at the lever — **fixed**

The lever's dynamometer takes `side: −1` (F-S5's option): its name and range on its left side, over the arm (screenshots
P-08's notes `pw/shots_s08ru/s08_ru_1280_lever.png`).

## Browser

Against this processing's final build (server 18751):

| run | EN | RU |
|---|---|---|
| `demo_screens.mjs s08_simple_machines` 1280×800 + 390×844 | all passed, 792 ✓, 44 skipped (`out/browser_demo_en.txt`) | all passed, 828 ✓, 44 skipped (`out/browser_demo_ru.txt`) |
| `s08_screens.mjs` 1280×800 + 390×844 | all passed, 720 ✓ (`out/browser_s08en.txt`) | all passed, 720 ✓ (`out/browser_s08ru.txt`) |

The 4 more skips than the review's 40 are «overlays (none)» on Lever and Pulleys at both sizes (F-9). A first
`demo_screens` run in EN timed out on the hidden «Show» box of F-9's first version (it toggles every overlay input it
finds); with the box removed it passed. The poster (`site/posters.mjs` on this server, `--only s08_simple_machines`):
`docs/images/s08_simple_machines.jpg` 30 515 B, 1200 × 635, from `pulled` frame 75 (1.5 s), key 266b2a0f01e7bde4 in
`docs/images/posters.json`; its curve now reaches the moment of the frame (F-2).

## Shared checks

| check | result |
|---|---|
| the world's tests, `LFVIZ_S08_ATLAS` = this build (`out/checks_a.txt`) | 77 passed |
| the same without a build (`out/tests_nobuild.txt`) | 69 passed, 8 skipped |
| `test_site_registry.py`, `test_checkpoint.py`, `test_restore.py` `-k s08` | 6 passed |
| `test_site_registry.py` whole | 154 passed, after `site/readme.py` regenerated the root `README.ru.md` (the teaser's Russian of F-14); before, its catalogue test failed as expected |
| `site/readme.py --check` (`out/readme.txt`) | exit 0 |
| `test_i18n.py` static + S08's dynamic run (`out/i18n.txt`) | 91 passed |
| `site/build.py --recordings <this build>` + `site/check.py --allow-missing` (`out/site_build.txt`, `out/site_check.txt`) | exit 0 and 0: 0 failures, 185 warnings (the other worlds' recordings absent; news.json's null dates), 14.4 MB |
| the whole `lfphys/tests` | not run: no engine change |

Shared files changed by this processing: `visualizations/tests/test_site_registry.py` (`RATE_KB` s08 0.1 → 0.12),
`docs/images/s08_simple_machines.jpg` and `posters.json` (the new key), the root `README.ru.md` (regenerated). The rest
of W08's shared additions stand as they were (P-08's `final.md` §4).
