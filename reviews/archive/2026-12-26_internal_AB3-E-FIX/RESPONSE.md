# Response to review AB3-E-FIX: four older problems before AB3's worlds

**Processed 2026-12-26** by step P-FX, subagents that wrote neither the review nor the code under review (`../README.md`,
rule 1 for responding), under the integrator's brief for AB3; the work was paused once and continued by a second subagent.
Done in the step's snapshot; the integrator merges it. The review's text is kept as delivered.

**Decisions:** all six findings hold; every one was checked first. F-1, F-3 … F-6 fixed. F-2 fixed for what one file shows; what comes from
another module or from the server is not seen by any static test here, and the texts say so. What F-1 asks for cannot be had whole: the
estimate stays an estimate, and one of 383 converged gratings outside the rule's own set is still above the tolerance; the
texts name it and a test pins it. Corrections tagged [error in earlier]: F-1 (V59 (ba) was not closed by the step as reviewed).

## Environment and checks

Docker, CPU only, at most two containers at a time, 2 CPUs and 3–4 GB each: Python and mutants in `lfphys-viz`, Node in
`node:24`, the browser in Playwright v1.58.2 and v1.66.1. The processing's scripts and outputs are in the step's work
folder, `process/`, outside the repository; what the record needs is in `lfphys/sources/gratings_2026-12-22/`.

| check | output | result |
|---|---|---|
| `test_gratings.py` | `out/gratings_final.txt` | 57 passed |
| S38's tests; codes, licences, boundary, engine texts | `out/final_py.txt` | 65 passed, 7 skipped; 239 passed |
| `test_i18n.py`: static part; «every text a world sends» of s03, s04, s08, s12, s31, s38 | the same | 95 passed; 6 passed |
| tests of s03, s04, s08, s12, s31 | the same | 193 passed, 30 skipped |
| player, Node | `out/node_final.txt` | 166 of 166 |
| the two new Node tests on the reviewed `schematic.js` | `out/node_old.txt` | both fail, the other 73 pass |
| mutants of the fixes | `out/mutants_py2_grat.txt`, `out/mutants_py2_i18n.txt`, `out/mutants_js2.txt` | gratings 28 of 28, i18n 23 of 23 (one survived at first: an inner name over an outer one; a case was added), player 19 of 19 (one survived at first: `createSchematic` masking a null; a test was added) |
| the step's own mutants on the final code | `out/node_base.txt`, `out/mutants_py1_again.txt` | player 26 of 26 (one of them by the Python test); Python: the 14 that still apply, the other lines have new mutants above |
| older drawings (`gallery/regress_fs6.mjs`) | `out/regress.txt` | 12 327 per version, 0 differ in a pixel, a fact or a word |
| the late plot (the review's `late.mjs`, with the check as it is now) | `out/late.txt` | next frame passes; 1, 5, 9 s late and never fail |

The skipped tests want a world's built recordings. The whole engine suite is the integrator's.

## Findings

### F-1 (error) — `converged: True` with errors up to 6 times the tolerance — **fixed; the estimate is still no bound** [error in earlier]

**Checked:** the review's 185 gratings solved again with the module as reviewed (`out/review185_reviewed.txt`): 173 converged, 16 above 2e-3, 26 above
the estimate, by up to 8.4 times, as the review says.

**Change** (`gratings.py`: `LOOK_BACK`, `ABSORBING`, `_widened`). In p light with an index that absorbs (Im n > 1e-2, in the layers or
below them) the first try is compared with three narrower windows, +7, +9 and +14, a later one with the four before it, and the
estimate is 1.5 times the largest. Elsewhere nothing changes. The review's own proposal was tried first with a factor of 1.5
((9, 14), 1.5): on 375 gratings (the review's 185, 150 and 40 of the processing's) it left one bad case, the copper
grating on glass that the review names; (7, 9, 14) left none.

**Verified on the review's 185** (`out/review185.txt`):

| | converged | of these, error > 2e-3 | largest | error above the estimate (> 1e-4) | unconverged | CPU |
|---|---|---|---|---|---|---|
| as reviewed | 173 | 16 | 1.2e-2 | 26, up to 8.4 × | 12, every one within 2e-3 | 40 s |
| now | 148 | **0** | 1.7e-3 | 1, 1.13 × | 37, every one within 2e-3 | 91 s |

**Verified on gratings that did not choose the rule** (`default_window_random.py` → `.txt`, new seeds, 460 gratings of five kinds, fills
0.02–0.98): 383 converged, **one above the tolerance**, 3.3e-3 at an estimate of 1.9e-3 (gold-like, fill 0.857); the error above the
estimate in three, by at most 1.8 times; 77 unconverged, all metals in p light, 15 of them with an error above 2e-3 (up to 3.8e-2), 62 within it.
The rule was not changed after this measurement. [useful]; that a fifth of the metal gratings in p light is now marked without need is the price [weakens].

**Tests:** the review's silver, copper and gold cases among the metals that must meet the tolerance; the first try's windows by kind of
grating; the swing model of the review, beside one window and beside three; `test_the_estimate_is_not_a_bound` holds the copper grating on
glass (1.6e-3 at 1.5e-3) and the one miss, so that the texts and the code change together.

**Texts:** the module's docstring and validity (EN, RU: «the estimate is not a bound …»), §4.8 rewritten with both tables, the texts for STATUS, README and LAYERS
in `final.md`. S38: every number as the review saw it, bit for bit (its reliefs are dielectric, its aluminium lines have stated windows).

### F-2 (should-fix) — the static test finds only the literal `t("T")` — **fixed within a file; the rest stated**

**Checked:** the review's two mutants pass the reviewed test.

**Change** (`tests/i18n_tools.py`): `carried_units_js` follows a string literal to `t(…)` through the names of the same file (loops, tables,
constants, parameters, `push`, `Object.entries`, `.map(t)`); `renamed_t` reports `t` imported under another name; a number before
`t("T")` in a row counts as a factor only when the row ends there. In Python `_LABEL_KEYS` gains `name`, `names`, `short`, `text`, `legend`,
`caption` and the axis labels, a check's positional label is read, and lists of names. In place of the review's rule (every such letter first in a
row, in a list or in a table) a letter counts only where it reaches `t(…)`, so a table of units needs no marker.

**Verified:** 14 written forms of the mistake found and 10 rightful uses passed over (`CARRIED`, `NOT_CARRIED`); the review's two changes to
s04 and s03 are found in those files; 0 reports on the repository. The test takes 10 s.
**Not found, and said so** in the test's docstring and `RULES.md` §7: a letter from another module or from the server, and one right after a value in the
same text.

### F-3 (nit) — «up to 401 orders» is not where the widening ends — **fixed**

**Checked:** Granet's grating with `tol=3e-4` stops at 336. **Change:** where the next step would leave less than a quarter to the cap the window goes to the
cap itself: 401 orders, 400 where the first window holds an even number. **Verified:** `test_an_unconverged_result_holds_the_most_orders_allowed`; all 77 unconverged
gratings of the random sets end at 400 or 401.

### F-4 (nit) — `plotPainted` accepts a plot painted seconds late — **fixed**

**Change** (`demo_screens.mjs`): the check asks for `ink.frames <= PLOT_FRAMES` (3); the wait goes on to 10 s only to say how late the plot came.
**Verified:** `out/late.txt` (table above); the step's measurements on a browser with 0.3 CPU waited one frame at most, so a slow page does not fail it.

### F-5 (nit) — three doubtful poses still drawn without a word — **fixed**

**Change** (`schematic.js`): the frame's `bodies` that are null or no object are refused in `bodyGeometry`; `createSchematic` and the views of s08 and s31 pass
them on as they came. A pulley's list must have one turn per sheave (null for one not known) and no `phi_deg` beside it. A pose the body does not take where it is
placed is refused for every kind; a slab seen along its axis takes `z` (a number) and does not draw it. `RULES.md` says so. This closes open item 3 of `final.md`.
**Verified:** two Node tests, the drawings' regression. A builder of S29 or S30 who sends a pose a body does not take will now be told.

### F-6 (nit) — an unwrapped comment — **fixed**

The comment in `s38_wave_optics/engine/optics.py` is wrapped like its neighbours.
