# Response to internal review R-S4a: the worlds s24_ohms_law, s25_connections, s27_emf_internal_resistance and three proposed diffs

**Processed 2026-12-10** by the three worlds' implementing agents, W24 (`s24_ohms_law`), W25 (`s25_connections`) and
W27 (`s27_emf_internal_resistance`, and the engine's D4), each for its own world's findings, and by the integration
step I4 for the shared ends (R2 at s26, u46, r14, s32, u45 and s46; D1–D3 applied to the repository). None of them
wrote the review (`reviews/README.md`, `AGENTS.md` §3 rule 6). The integration step assembled this file from the three
processing notes; the work notes and the build outputs they cite stay outside the repository, named «the W24 notes»,
«the W25 notes», «the W27 notes». Status tags as `AGENTS.md` §3 rule 11: [useful] / [neutral] / [weakens] /
[error in earlier]. Every number taken from the review was reproduced before use (the scripts are named below).

## How it was checked

- Docker image `lfphys-viz`, `--memory` ≤ 12g, `--cpus 4`, `LFPHYS_NO_GPU=1`, run as the user; heavy runs (atlas builds,
  full browser runs) one at a time under a shared lock; containers stopped by name; no pkill, no port 8479, no request
  carrying a personal identifier.
- The builds and browser runs used a copy of the repository with the three framework diffs of D1–D3 applied; the
  integration step applied the same three diffs to the repository (byte-identical to the copies used).
- Each world was rebuilt after its processing (S24 build #11, S25 build #3, S27 build #9, each with W27's D4 engine
  change), its tests run on the built atlases, `tests/test_i18n.py`, `site/check.py` on a private build, a cover check
  (every visible control clicked at 390 and 1280 px, EN and RU) and the full `tests/browser/demo_screens.mjs` at
  1280 and 390 px in English and Russian, to the end.
- The integration step's own runs (the engine's suite, the framework tests, the worlds' tests, the site's build and
  check on this tree) are in `../../STATUS.md` V56 and in the integration commit's message.

## Findings

| ID | sev. | decision | by | files | verified by |
|---|---|---|---|---|---|
| P2 | should-fix | fixed: way 6's E/I = 0.5 Ω is the setting over the current limit, not a resistance in the loop (0.064 Ω) [error in earlier] | W27 | S27 `README.md`, `README.ru.md`, `tests/test_s27_screens.py` | `test_way_6_…` asserts the loop's 0.0645 Ω by the bench's nodal `external_resistance` |
| P3 | should-fix | fixed: world events `rheostat_safety` (0.95 A) and `rheostat_rating` (2.2 A), up and down; the drawer's numbers; README way 11 [weakens] | W27 | S27 `engine/bench.py`, `viz.py`, READMEs, both test files, `locales/ru.json` | `test_the_rheostats_rating_and_safety_note_crossings`, `test_the_rheostat_over_its_rating_is_an_event` |
| R1 | should-fix | fixed: with D4 all 44 set-ups of the kind run; `Bench._run` turns any `circuit.no_dc` into a refusal with the engine's text [error in earlier] | W24 | S24 `engine/bench.py`, `tests/test_s24_bench.py`, `locales/ru.json` | 18 parametrised cases requiring a run (before D4: refused through the wrapper) |
| R2 | should-fix | fixed: S24, S25, S27 list each other and S46; s26, u46, r14 name the worlds instead of the planned ids; s46, s32, u45, u46 and s27 made mutual with s46 [neutral] | W24, W25, W27, I4 | the `viz.py` of s24, s25, s27, s46, s26, s32, u45, u46, r14; `planned.json` (the `related` of the planned S24, S25, S27, S46 dropped) | `tests/test_site_registry.py::test_related_links_point_somewhere_and_are_mutual` passes |
| V1 | should-fix | fixed: a current below the solver's absolute tolerance (10⁻¹⁵ A) is sent as 0 [error in earlier] | W27 | S27 `viz.py`, READMEs | `test_no_rounding_current_is_drawn`; demo_screens at every position |
| V2 | should-fix | fixed: S24's pair and rheostat bench spread, S25's `narrowLayout` below 640 px [weakens] | W24, W25 | S24 and S25 `web/view.js`, S25 READMEs | screenshots at 390 and 1280 px, the schematic's own check, demo_screens |
| D4 | should-fix | fixed with the review's alternative: a per-node floor at the solver's `iabstol`; S27 back on the DC start [weakens] | W27 | `lfphys/lfphys/theories/approx/circuits.py`, new `lfphys/tests/test_circuits_dc_balance.py`, S27 `engine/bench.py`, its tests, READMEs | 7 new engine tests; the engine's circuit suites 478 passed; s26, u46, r14 judged by both rules: 0 differ |
| P4 | nit | fixed: «within about 1 %» with the true U(I) slope −0.1896 Ω [error in earlier] | W27 | S27 `viz.py`, READMEs, `locales/ru.json` | the bench's U(I) at 1 s recomputed |
| P5 | nit | fixed (stated): about 400 J dissipated in a 60 s A-input short, up to ~17 K, fast resistances ×0.73 at 38 °C: the current's fall is an upper bound [weakens] | W27 | S27 `viz.py`, READMEs, `locales/ru.json` | the run's ledger 397.1 J; fig. 2's factor 0.7327 |
| P6 | nit | fixed: «8 to 46 mV rms at 21 °C and about 70 mV rms at 0 and −20 °C» [error in earlier] | W27 | S27 `viz.py`, READMEs, `locales/ru.json` | `cell.E91["residuals"]` |
| P7 | nit | fixed: README way 8 (the sheet gives no clearing time below 1.235 A; the monotone curve cannot clear within 2 s or 31 s), way 1 and way 11's moments [error in earlier] | W24 | S24 READMEs, `tests/test_s24_screens.py` | `M.clearing_time` = ∞ for 0.46–1.235 A; the curve's end 1.2354 A, 293.3 s |
| R3 | nit | fixed: the second method takes a cleared fuse at its `r_open` (10¹² Ω); the margin 9.86·10⁻⁶ → 2.0·10⁻⁷ [error in earlier] | W24 | S24 `engine/bench.py`, `viz.py`, `locales/ru.json`, `tests/test_s24_bench.py` | `test_a_cleared_fuse_is_the_engines_open_fuse_in_the_second_method` |
| R4 | nit | S25: rejected (kept), with the reason; S27: partly fixed (each duplicate point says so in the drawer); the framework rule → `../../STATUS.md` V56 [neutral] | W25, W27 | S25 READMEs; S27 `viz.py`, `locales/ru.json` | S25's manifest: 117 points without an ammeter, 78 copies, 0.165 MB |
| V3 | nit | fixed: per-element residue floors, sub-floor currents drawn as 0 [error in earlier] | W24 | S24 `engine/bench.py`, `viz.py`, `tests/test_s24_screens.py` | `test_a_solvers_residue_is_drawn_as_no_current` |
| W1 | nit | fixed: the supply worlds run 0.6 s of the bench [error in earlier] | W27 | S27 `viz.py`, READMEs | `test_the_watch_ends_on_settled_meters` |
| X1 | nit | fixed: one PR02 tolerance for the kit, ±5 % (S25 changed from ±1 %); the voltmeter's 100 pF stated in S25 and S27 [neutral] | W25, W24, W27 | S25 `engine/bench.py`, `viz.py`, READMEs, tests; S24 and S27 READMEs, S27 `viz.py` | the PR02 sheet re-read; `PR02Resistor.drift_band` |
| D1, D2, D3 | — | applied to the repository at the integration (`site/atlas.py`; `tests/browser/demo_screens.mjs` twice) [neutral] | I4 | `visualizations/site/atlas.py`, `visualizations/tests/browser/demo_screens.mjs`, new `tests/test_atlas.py::test_a_noted_null_reads_without_its_sigma` | the worlds' builds and browser runs used the same bytes |
| P1, R5, V4, I1, I3 | — | no action [useful] | — | — | — |

W24's report of «2 untranslated texts in s25» during the processing was not reproduced (W25 below) [neutral].

---

## W24 — `s24_ohms_law`

The final build is #11 (with W27's D4 and the three framework diffs in the build's copy; the repository's s24 code and
engine identical to it).

### R1 — the voltmeter in series together with the ohmmeter: uncaught `circuit.no_dc` [error in earlier]

**Fixed.** (a) Since W27's per-node DC floor (D4) all 18 set-ups of the review run, and the 26 others of the same kind
too (11 elements × the ammeter in series or across × A or mA input = 44): the ohmmeter reads the network it sees, e.g.
2.5 Ω on the 0.5 mm wire, as the review's c03 (e) gave; with the ammeter across, the ammeter's burden lies beside the
element (0.1 Ω on the A input). (b) `Bench._run` now turns any `circuit.no_dc` into a refusal with the engine's text
and a hint, so no set-up can fail uncaught again. Files: `engine/bench.py`, `tests/test_s24_bench.py` (18
parametrised cases, docstring tagged), `locales/ru.json` (the hint). Verified: before D4 the 18 cases were refused
through (b); after D4 all 44 set-ups run (the W24 notes), and the 18 tests pass requiring a run.

### R2 (S24 part) — the related links

**Fixed for s24**: `related` lists `s25_connections`, `s27_emf_internal_resistance` and now `s46_oscillating_circuit`
too (design §1.1 «the four with each other»). The other ends: «Integration» below.

### R3 — the «resistive» check by 1.4 % of its tolerance [error in earlier]

**Fixed**: `bench.resistances` takes a cleared fuse at its `r_open` (10¹² Ω), as `TimeCurrentFuse` keeps it. Brass on
3 V, the voltmeter across the wire and the ammeter, mA input: the review's 9.86·10⁻⁶ reproduced with ∞; now 2.0·10⁻⁷
(the solver's own tolerance at the 0.3 µA left), a margin of 50. The drawer's note is tagged [error in earlier].
Files: `engine/bench.py`, `viz.py`, `locales/ru.json`, `tests/test_s24_bench.py`. Verified:
`test_a_cleared_fuse_is_the_engines_open_fuse_in_the_second_method` (both numbers).

### P7 — README way 8, way 11's docstring, way 1's moment [error in earlier]

**Fixed.** README EN/RU way 8: the sheet gives no clearing time below 1.235 A (its curve ends there at 293 s); the curve
being monotone, the fuse cannot clear within part 1's 2 s or part 2's 31 s. Way 1 names its moment, 30 s: brass
+8.4 % / +529 % (at 1 s +8.7 % / +530 %, recomputed). Way 11's docstring: 0.92 A, OL to the step's end; its test now
asserts no fuse event and a noted null at the end. Files: `README.md`, `README.ru.md`, `tests/test_s24_screens.py`.
Verified: `M.clearing_time("dmm_b_44_100", i)` = ∞ for 0.46–1.235 A, `curve_end` (1.2354 A, 293.3 s).

### V2 (S24 part) — label collisions [weakens]

**Fixed** in `web/view.js`. Wide: the pair's second wire 4.8 units left of the first (was 2.4), its branches from
points on the first wire's leads below the ammeter's reading; the two currents face each other in the gap. The rheostat
bench spread (the rheostat 5.2 units from the supply, was 4; the load at 13.6, the voltmeter at 18.4). Narrow (390 px):
the pair's second wire further left (x 6) with its upper branch lower, the two names (without the alloy, which the
controls name) face each other, the currents look outwards; the supply's own current label left out (the switch's says
it); the ammeter's input texts left out (the reading's unit and the controls name it); the rheostat bench's load named
on its right without its value, room for the voltmeter's reading at the edge. Verified: screenshots EN/RU at 390 and
1280 px of Lab parts 2 (the pair in parallel) and 3, the cover check, demo_screens.

### V3 — «0.00266 pA» drawn on the return lead [error in earlier]

**Fixed**: a branch current below its element's residue floor — ten times what a double's rounding of the sample's
voltage scale (largest node voltage or source EMF) drives through the element, plus the solver's 10⁻¹⁵ A — is drawn as
0 (`bench.residue_floors`, `Simulation._currents`). The return lead's residue reaches 2.6·10⁻¹³ A beside the ohmmeter's
7.3 V (floor 9·10⁻¹³ A); the lifted ohmmeter lead's 7 pA stays (floor 10⁻¹⁴ A). The review's «iabstol» floor alone
would not have removed it. Files: `engine/bench.py`, `viz.py`, `tests/test_s24_screens.py`. Verified:
`test_a_solvers_residue_is_drawn_as_no_current` (all 7 wires); demo_screens' «every part's arrow and value are the
frame's current».

### X1 (S24 part)

**Fixed** by W25 choosing the school kit's one tolerance (±5 %); s24's README now says «±5 %, the school kit's one
tolerance with s25 and s27»; s24 leaves the voltmeter's < 100 pF out with its stated reason (unchanged).

### Verification on build #11

100 s wall, 294 s of CPU, 4.57 MB; refused as before (Explore 1, part 1 4: the 10 Ω PR02 on 6 V). World tests on the
build: 63 passed, none skipped. `tests/test_i18n.py` static + s24 dynamic: 78 passed. `site/build.py` +
`site/check.py --allow-missing`: 0 failures (122 warnings: other worlds' recordings, the news entries). Cover check
EN/RU at 390 and 1280 px: 0 covered controls. `demo_screens.mjs` EN and RU at 1280 and 390 px to the end: **EN 846 ok /
0 failed «all passed»; RU 876 ok / 0 failed «all passed»** (2413 s).

---

## W25 — `s25_connections`

### V2 (S25 part) — phone label collisions on the mixed bench [error in earlier]

**Fixed.** At 390 px «R2 20 Ω» and «R3 47 Ω» printed over each other between the mixed bench's branches, and the
voltmeter's reading sat on the supply's current label (verified first on the implementer's screenshot of Lab part 3,
EN, 390×844). `web/view.js` gained `narrowLayout`, used when the view is narrower than 640 px: the resistors carry their
designators only («R2»; their values remain in the «Resistors» control and the header); the voltmeter's own current
(nanoamperes) is not written (`arrow: false`); the voltmeter across a whole parallel group writes its reading on the
group's side, away from the supply. The wide layout is unchanged. Files: `web/view.js`; `README.md` and `README.ru.md`
§4, tagged [error in earlier]. Verified: the phone screenshots of the mixed and parallel benches, Explore and Lab part 3
(the designators stand clear of each other, the voltmeter's reading clear of the supply's current; a branch's ammeter
reading and that branch's current still stand close together but do not overlap); the schematic's own check
(`__schematic.problems`) empty on every one; the full demo_screens run at 390 px.

### R4 (S25 part) — 78 identical Explore points [neutral]

**Rejected (kept), with the reason.** Read from the built manifest: 117 of the 396 built Explore points have the ammeter
«not connected»: 39 set-ups × 3 inputs, of which 78 are copies, 0.165 MB of gzip (the review's 0.18 MB; the copies'
own files measure 0.165 MB) and about 40 s of CPU. An atlas is the product of its controls' values; the copies go only
by merging the place and the input into one compound control of 13 buttons, which harms the school interface the owner
asked to keep simple (`AGENTS.md` §3 rule 16), or by refusing the input's two other values while no ammeter is
connected, which turns a harmless choice into a «refused» screen. The cost is about 5 % of the world's 3.2 MB, far
inside the 12 MB target. The decision and the numbers are in `README.md` and `README.ru.md` §5. A framework rule for
points identical by construction (a control that does not apply) is an open item: `../../STATUS.md` V56.

### X1 (S25 part) — PR02 ±1 % in S25 against ±5 % in S24 and S27; the voltmeter's 100 pF [neutral]

**Fixed.** Vishay PR01/PR02/PR03, Document Number 28729, downloaded again on 2026-12-10 (sha256 `1b65216400497850…`,
the file the engine quotes), text extracted with pdftotext and grepped: «Resistance tolerance (2) … ± 1 %; ± 5 %»;
«E-series E24, E96 (± 1 %); E24 (± 5 %)»; «(2) 1 % tolerance is available for R -range from 1 Ω upwards». Every value
of S25's sets is an E24 value of 1 Ω or more, so both tolerances are the sheet's; none of the three worlds was wrong.
S25 now uses ±5 %, one tolerance for the school kit with S24 and S27. The marked values are unchanged, so no computed
reading changes; only the drawer's band does: 10 Ω at 0.883 W from ±2.7 % to −6.6 … +6.7 % (`PR02Resistor.drift_band`,
asserted in `tests/test_s25_bench.py`). The voltmeter's 100 pF stays at its bound in S25 with the reason in README §4
(it charges within 50 µs even through 0.5 MΩ, so it changes no settled reading); S24 and S27 leave it out, rightly for
their benches (8 ps in S27). Files: `engine/bench.py` (`TOLERANCE` 0.05, with the sheet's words), `viz.py`,
`locales/ru.json`, `README.md`, `README.ru.md` §2 and §4, `tests/test_s25_bench.py`.

### R2 (S25 part) — related links [error in earlier]

**Fixed on S25's side**: `viz.py` `related` is now s24_ohms_law, s27_emf_internal_resistance, s46_oscillating_circuit,
s26_lamp_circuit, u46_electrons_in_wire, r14_long_circuit (s46 was missing; the code comment is tagged). The other
ends: «Integration» below.

### W24's report of 2 untranslated texts in s25 [neutral]

**Not reproduced.** `tests/test_site_registry.py -k transl` (`test_every_catalogue_text_is_translated`, ru, and the
screens' texts): 2 passed; the world's own scan of its msgids: 157, 0 untranslated. The likeliest cause: W24 ran while
the Watch's first caption had been split in two (the caption at 0 s that the shared browser check asks for) and before
its two new msgids reached `locales/ru.json` a few minutes later.

### Verification on build #3 (with D4)

0 problems, 188 s wall, 658 s of CPU, 3.18 MB (story 0.07 MB; Explore 0.92 MB, 396 built, 279 refused; Lab part 1
0.14 MB, part 2 0.45 MB, part 3 1.60 MB). World tests on the build: 459 passed. i18n (static plus s25's dynamic run):
every s25 msgid translated (one failure then, 12 msgids of s24 and s27 whose owners were editing them). Site check on a
private build: 0 failures, 124 warnings. Cover check at 390 and 1280 px, EN and RU: 0 controls covered. Full
`demo_screens` at 1280 and 390 px: **EN 1984 passed / 0 failed / 16 skipped; RU 2008 / 0 / 16; «all passed»** in both.

---

## W27 — `s27_emf_internal_resistance` and the engine's D4

Every number taken from the review was recomputed before use (a verification script in the W27 notes, its output
quoted below).

### D4 — the proposed `_dc_balanced` floor [weakens]

**Fixed with the reviewer's alternative**: a per-node floor at the solver's own absolute current tolerance.
`Circuit._dc_balanced(x, t, left, iabstol=0.0)` tests |Σi| ≤ DC_BALANCE·Σ|i| + iabstol at every node two or more
elements meet; `dc()` passes its own `iabstol` (10⁻¹⁵ A by default), and so does a transient's DC start through `dc()`.
The floor is in amperes, the unit of a node row, and is the node's own, not the largest term of any row. The docstring
is tagged [error in earlier] (R-S4a D4): W27's first proposal (DC_BALANCE · max S · 10⁻⁶ over every row) did not lift
S27's case and admitted a weak node volts off. S27 drops `start="zero"` and goes back to the solver's DC start
(`bench.START = "dc"`): for the cell this is the rested cell by the cell's own definition. Files:
`lfphys/lfphys/theories/approx/circuits.py` (the only shared file edited); new `lfphys/tests/test_circuits_dc_balance.py`;
S27 `engine/bench.py`, `tests/test_s27_bench.py`, README EN/RU §2. Verified:
- `test_circuits_dc_balance.py`, 7 passed: EX3's floating bridge — Newton's ~10¹¹ V state refused with the floor, the
  operating point found; the review's 1 TΩ : 1 TΩ node beside a 3 A load, moved 0.01 V and 2.5 V off: refused; S27's
  artificial cell with the voltmeter across the source and the ammeter: its DC point is E(0) at p and q, a transient
  started from "dc" equals one started from "zero" to 10⁻¹² V; S24's voltmeter in series with the ohmmeter on: the DC
  point is found, the ohmmeter reads 2.5 Ω, 1 mA; with the floor removed (monkeypatched), both cases raise
  `circuit.no_dc` with its reason.
- The engine's circuit suites (test_circuits, _ac, _dc_balance, test_circuit_devices, test_circuit_parts, test_cell,
  test_instruments_electric, test_resistance_wire, test_iron_core, test_tline, test_codes): 478 passed.
- The EX3 circuit worlds' tests without atlases, with a pytest plugin that judges every DC state by the old and the new
  rule: s26 36 passed (658 DC states judged, 0 where the rules differ), u46 20 passed (it makes no DC operating point),
  r14 7 passed and 4 skipped (its slow and atlas tests; 6 DC states, 0 differ). The change altered nothing in the EX3
  circuit worlds that run without atlases.
- S27: `test_the_dc_start_is_the_rest_start`: the two starts give identical arrays (np.array_equal) on four set-ups,
  among them the formerly refused one.

### V1 — the drawing «does not match» at moment 0 (2.4·10⁻¹⁷ A) [error in earlier]

**Fixed.** The frame sends a current below the solver's absolute current tolerance (10⁻¹⁵ A) as 0: below that the
solver has computed no current. The cause is the same rounding current as in D4; D4's change does not remove it, because
the current is the same under either start. Files: `viz.py` (`frame`, tagged), README EN/RU §2. Verified:
`test_no_rounding_current_is_drawn` (on the rheostat and the short the resistor's current at moment 0 is 0, and every
current in every frame is 0 or ≥ 10⁻¹⁵ A); the full demo_screens run on build #9 checks the drawing at every position,
the artificial cell with the voltmeter across the source and the ammeter among them.

### P2 — way 6: «E/I = 0.5 Ω is the loop's» [error in earlier]

**Fixed.** Way 6 now reads: «E/I = 0.5 Ω is the setting over the current limit, not a resistance of anything in the
loop (the loop has 0.064 Ω)». Files: README.md, README.ru.md (§1 way 6), `test_way_6_…`'s docstring. Verified: the
shorted supply's loop is 2 × 0.01724 + 0.03 = 0.0645 Ω, asserted with the bench's nodal `external_resistance`
(rel 10⁻⁶).

### P3 — the PHYWE 33 Ω rheostat above its rating and its safety note [weakens]

**Fixed.** New world events `rheostat_safety` and `rheostat_rating`, «up» and «down» (the «up» ones notify), each when
the winding's current crosses 0.95 A (PHYWE's safety note) or 2.2 A (its table); a crossing at the closing's jump is
at t = 0, any other placed between the two solver steps that bracket it. World events and not an element event like
the PR02's: `circuit_parts.Rheostat` has none, and it is not S27's file; the world computes the crossings from the run's
own steps (`bench.rheostat_crossings`). The information check is kept. The drawer's rheostat line gives the numbers: on
1 Ω and 0.5 Ω the note is passed; on 0.5 Ω the rating is passed, up to 2.59 A from the cell and 2.65 A from the supply;
1.5–3 % of the winding takes up to 3.5 W (= 2.65² × 0.5 Ω), and its heating is not modelled (constantan's TCR gives at
most 0.8 % per 100 K). README way 11 (new) and §4 tagged [weakens]. Files: `engine/bench.py`, `viz.py`, README EN/RU,
both test files, `locales/ru.json`. Verified: the maxima agree with the review's c02 (d) (2.263 / 2.493 / 2.592 A on
0.5 Ω at 0 / 21 / 40 °C; supply 2.654 A; the half cell's 1.011–2.013 A); down-crossings, e.g. the fresh cell on 0.5 Ω at
21 °C below 2.2 A after 0.36 s, the half cell at −20 °C on 1 Ω never above 0.95 A;
`test_the_rheostats_rating_and_safety_note_crossings` (bench) and `test_the_rheostat_over_its_rating_is_an_event`
(atlas): up at 0 for both levels, down for 2.2 A at 0.3–0.4 s, no event on 10 Ω.

### P4 — «a line … has the slope −r of that moment» [error in earlier]

**Fixed.** The «how» of `lab_reference("r_fresh")` and the README say «within about 1 % (the charge drawn by then: on this
bench at 1 s the true U(I) over the six loads has −0.1896 Ω)». Files: `viz.py`, README EN/RU §1, `locales/ru.json`.
Verified: the bench's true U(I) at 1 s, slope −0.18960 Ω, intercept 1.61465 V; (E₀ − U)/I from 0.18889 Ω (20 Ω) to
0.18959 Ω (0.5 Ω); closed form 0.18856 Ω. The review's −0.18960 reproduced.

### P5 — the 60 s shorts leave out a cell warming by up to ~17 K [weakens]

**Fixed (stated).** A drawer line and a README §4 item: shorted through the A input the cell dissipates about 400 J in
60 s (397.1 J from the run's ledger, against the review's 402 J from (E₀ − U)·I); with no heat leaving it an AA (≈ 23 g
and 1 J/(g·K), estimates, not sheet values) would warm by up to about 17 K; at 38 °C fig. 2 puts the fast resistances
at 0.733 of theirs; so the fall of the short's current over a minute (way 4) is an upper bound. Files: `viz.py`, README
EN/RU §4, `locales/ru.json`. Verified: the ledger value and fig. 2's factor fT(38)/fT(21) = 0.7327 recomputed; the mass
and specific heat stay estimates, as the text says.

### P6 — the drawer's residuals «8 to 46 mV» [error in earlier]

**Fixed.** «8 to 46 mV rms at 21 °C and about 70 mV rms at 0 and −20 °C (maxima 0.12 and 0.14 V)», tagged in the drawer
and the READMEs. Files: `viz.py`, README EN/RU §4, `locales/ru.json`. Verified: `cell.E91["residuals"]`:
fig5_250mA_0C_V (0.069812, 0.118747), fig5_250mA_m20C_V (0.069208, 0.142047).

### W1 — the Watch ends with the meters still moving [error in earlier]

**Fixed.** Both supply worlds run 0.6 s of the bench (speed 0.2 for 3 played seconds, instead of 0.05): about ten of the
displays' time constants (62 ms). Recording length, frame count and captions unchanged; the captions' numbers are the
true values, as before. Files: `viz.py` (the recording's script), README EN/RU §1. Verified:
`test_the_watch_ends_on_settled_meters` (at 0.6 s the voltmeter reads the captions' 1.499 V and 0.193 V, the ammeter the
true current to one count); the recording rebuilt in build #9 (`story` 0.12 MB, 714 frames, CPU 4 s), its captions
checked against the bench.

### X1 (S27 part) — the PR02's tolerance and the voltmeter's 100 pF [neutral]

**Fixed (stated).** The artificial cell's resistor is a PR02 4.7 Ω ±5 % (an E24 value) at its marked value. The
voltmeter's < 100 pF: «with at most about 20 Ω of the bench across it, its time constant is below 2 ns, far below the
first moment shown (1 ms)» (100 pF × 0.083 Ω = 8.3 ps across the cell; × ~20 Ω = 2 ns with the switch open and the
voltmeter across the load side). Files: `viz.py` (drawer), README EN/RU §4, `locales/ru.json`.

### R4 (S27 part) — 21 identical points (the supply × 4 temperatures) [neutral]

**Partly fixed.** The grid is kept: two independent controls (source, temperature) are clearer for a school bench than
one 13-value compound select; the 21 points cost about 0.18 MB and ~10 s of CPU in a 1.8 MB, 170 s world. Each of those
points now says so in the drawer: «the supply does not depend on the cell's temperature: this point is the same run as
at 21 °C». The remainder (a grid rule or shared points) is the framework's: `../../STATUS.md` V56. Files: `viz.py`,
`locales/ru.json`.

### R2 (S27 part) — related links

**Fixed for S27**: `related` lists s24_ohms_law and s25_connections (and s46_oscillating_circuit since the
integration). The other ends: «Integration» below.

### Verification on build #9 (with D4)

54 s wall at `--jobs 4`, 154 s of CPU, 1.88 MB (story 0.12, explore 1.01, lab.ui 0.69, lab.short 0.06; largest point
14.6 kB; 0 refused; the +0.06 MB against build #8 is the longer drawer texts and the rheostat's events). World tests on
the build: 45 passed; every point of every atlas read (112/84/6); the ways' numbers identical to build #8's.
`test_i18n.py` (static + s27 dynamic): 78 passed, 0 Russian msgids missing (148 entries). `site/build.py` +
`check.py --allow-missing`: 0 failures, 113 warnings. Cover check EN/RU × 390/1280 × Watch/Explore/Lab: 0 covered.
Full `demo_screens.mjs`, EN and RU at 1280 and 390 px: **EN 867 ok / 0 failed, RU 893 ok / 0 failed, «all passed»**.

---

## Integration (I4) — the shared ends

### R2 — the other ends of the related links [neutral]

**Fixed.** s26 names `s24_ohms_law`, `s25_connections`, `s27_emf_internal_resistance` and `s46_oscillating_circuit`
instead of the planned ids S24, S25, S27, S46; u46 and r14 name the three DC worlds instead of S24, S25, S27; s32 names
`s46_oscillating_circuit` instead of S46; s46 lists s24, s25 and s27, and s27 lists s46 (design §1.1, «the four with
each other»); u45 and u46 list s46, which lists them. The planned entries S24, S25, S27 and S46 of `planned.json` keep
their entries (the site's build drops a planned id whose folder exists, as for EX3's S26, S32, S36) without their
`related`, which the worlds now carry. Verified: `tests/test_site_registry.py::test_related_links_point_somewhere_and_are_mutual`
passes on the integrated tree. Every world's code hash changes anyway with EX4's engine, so these edits cost no extra
recording.

### D1 — `atlas_noted_null.diff` [neutral]

**Applied** to `visualizations/site/atlas.py` (W46's diff, as reviewed in R-S4b): `unread` no longer asks for the sigma
of a reading that is a noted null. New `tests/test_atlas.py::test_a_noted_null_reads_without_its_sigma` (a noted null
reads; a null sigma beside a number and a null without a note still fail). `visualizations/RULES.md` §10 «A null with a
reason» updated. `site/atlas.py` is one of `sitelib.RECORDER_FILES`: every recording and atlas is re-keyed (so is every
world's code by EX4's engine).

### D2, D3 — `demo_screens_ex4_kinds.diff`, `demo_screens_static.diff` [neutral]

**Applied** to `visualizations/tests/browser/demo_screens.mjs`, in that order; the result is byte-identical to the
copies the worlds' browser runs used. `visualizations/RULES.md` §10 describes EX4's schematic kinds and the static
screen's check.

## Open after the processing (`../../STATUS.md` V56)

- A framework rule for points identical by construction (a control that does not apply): S25's 78 and S27's 21 copies
  (R4).
- The browser check's static-screen path (D3) runs in no CI job: CI's `demo_screens.mjs` covers the toys s98, u96, s97
  and s96, none of them static (W25's suggestion: the toy u97's static screen in `site/fixtures.py`'s list, or an s98
  variant).
