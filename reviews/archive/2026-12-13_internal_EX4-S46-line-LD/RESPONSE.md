# Response to internal review R-S4d: S46's «Power line» on LD Didactic's VP3.4.5.8 bench

**Processed 2026-12-13** by W46c, the step that finished the screen, not the review's author (`reviews/README.md`,
`AGENTS.md` §3 rule 6). Assembled by the integration step I4b from W46c's processing notes; the work notes and the
build outputs they cite stay outside the repository and are named «the W46b notes» (logs under `work/`) and «the W46c
notes» (under `work/w46c/`). Paths below are from the repository root; «world» is `visualizations/s46_oscillating_circuit/`.
Status tags as `AGENTS.md` §3 rule 11: [useful] / [neutral] / [weakens] / [error in earlier].

The review read a snapshot of about 03:05. The working tree also had W46c's follow-up of the same night (the
refusal before any run by the second method, the run's early stop, the order-independence test, the Russian texts
without LD's English note, the regenerated root READMEs); the rows say where a finding was fixed there.

**The owner's decision.** P1 was put to the owner, who chose on 2026-12-13 «Срок жизни нити (Recommended)»
(`AGENTS.md` §1): the engine computes the filament's life from tungsten's evaporation, and a point is shown with «a
real bulb may burn out within about N s» when its life is under a demonstration time (10 min), the glass brighter than
rated, the README's cells marked; the melting point still refuses. The engine part was reviewed separately (R-E4c,
`../2026-12-13_internal_EX4-engine-filament-life/`); its processing made the life a range over the assumed rated
temperature and called it an estimate (R-E4c P1, P2), which the rows below reflect.

## How it was checked

- Docker image `lfphys-viz`, run as the user, `LFPHYS_NO_GPU=1`; every step of the build chain memory-gated, heavy runs
  under the shared lock; containers stopped by name; no pkill, no port 8479, no request carrying a personal identifier.
- Build #5 (`rec5`, 2026-12-13): `site/record.py` exit 0, 0 problems, wall 1967 s at `--jobs 4`, 1.91 CPU-h (the line
  663 s); the line atlas 24 points, 5 refused, 0.35 MB.
- Tests: the world's fast tests 52 passed (32 skipped without an atlas); `tests/test_i18n.py` in full 111 passed;
  `LFVIZ_S46_SLOW=1` `tests/test_s46_line.py` in a fresh process without an atlas 38 passed; on rec5 83 passed, 1
  skipped (the slow 3-D solve); `site/build.py` + `site/check.py` 0 failures (S46 12.51 MB over its 12 MB target, a
  warning); `tests/browser/demo_screens.mjs` at 1280 and 390 px EN 2274 ok / 0 failed, RU 2310 ok / 0 failed.
- The README tables equal rec5's line atlas to every shown digit; the atlas's life readouts equal the second method's
  ends within 2.6·10⁻⁴ (rounding).

## Findings

| ID | sev. | decision | files | verified by |
|---|---|---|---|---|
| P1 | error | **fixed on the owner's choice** («Срок жизни нити», 2026-12-13): the engine computes the filament's evaporation life (`core.data.tungsten_evaporation_rate`, `Filament.life_bound`; R-E4c); each point carries the life as a range over the assumed rated temperature (2700 K the shorter end, 2300 K the longer, both by the second method; 2500 K from the run), its ratio to the rated life, a check against the second method's life and an information check against life ∝ V⁻ⁿ (R-E4c P1). When the shorter end melts or is under 10 min (14 of the 19 shown points) the screen shows «a real bulb may burn out …» with the range; the points stay shown; the melting point still refuses. An order-of-magnitude estimate, not a bound (R-E4c P2) [weakens] | engine `lfphys/lfphys/core/data.py`, `lfphys/lfphys/theories/models/circuit_devices.py`; world `engine/bench.py`, `viz.py`, `web/view.js`, `locales/ru.json`, READMEs, `tests/test_s46_line.py` | W46c notes `q_life2_*.txt`, `q_life3.txt`; `test_the_refused_set_is_exactly_the_burn_outs` (pins the 14 «⚠» points), `test_the_life_readouts_are_the_engines_estimates`; rec5's tests and demo5 |
| P2 | should-fix | fixed (texts): which set-ups burn is stated as a consequence of the 2500 K assumption (below); the knife edge itself stays with the assumption → `STATUS.md` V56 (q)(i), (iii), (vii) [weakens] | world `viz.py` (drawer), `engine/bench.py` (docstring), READMEs, `locales/ru.json` | W46c notes `q_class_{2300,2500,2700}.txt`, `q_cal_*.txt`, `q_burn5.txt` |
| P3 | should-fix | stated as an open question: the drawer and both READMEs say that the model gives LD's 1 : 4 step at 8 V a life from melting at once (2700 K) to 12 min (2300 K), 38 s at 2500 K, and the 1 : 8 step at 6 V 9 s to 37 min, while LD warns only after the 1 : 8 step; one measurement of the lamp's voltage in LD's 1 : 4 set-up at 8 V would settle whether the model overestimates. In the saved Lab Doc the note «Note: At 8 V, the lamp may burn out.» stands right after the 1 : 8 step's «Switch on the power supply and set it to 6 V. …», so attaching it to that step is LD's own order → `STATUS.md` V56 (q)(ix) [weakens] | world `viz.py`, READMEs | the saved Lab Doc's text, lines 108–121 |
| P4 | — | [useful]; nothing to change | — | — |
| P5 | nit | fixed: the drawer says «below 3·10⁻⁴ of a winding's current (500 pF at the 1 : 8 line's 43 V)» | world `viz.py`, `locales/ru.json` | the reviewer's numbers |
| N1 | should-fix | fixed in W46c's follow-up, before the review arrived (below) | world `engine/bench.py`, `viz.py`, `locales/ru.json`, `tests/test_s46_line.py`, READMEs | W46c notes `q_order_{A,B,C}.txt`, `q_burn4.txt`; `test_a_point_does_not_depend_on_what_ran_before_it`, `test_the_refused_set_is_exactly_the_burn_outs` |
| N2 | should-fix | fixed: `_steady` passes the tight phase only with a measured decay ratio, otherwise it runs another period; the check «the filament's temperature is steady» fails when q is not measured («not measured: … the steady state is not established»). All 19 shown points have a measured q; their tight periods and lamp voltages equal rec4's to every digit [weakens] | world `engine/bench.py`, `viz.py`, `locales/ru.json` | W46c notes `q_cal_*.txt` |
| N3 | nit | fixed: `ripple_closed_form` returns `burns` (with `t_melt`) and `converged`; it no longer raises at the melting point | world `engine/bench.py` | W46c notes `q_burn4.txt`; the new test asserts `converged` at every shown point |
| T1, T2, T3 | should-fix, should-fix, nit | fixed (below): new checks at every point against `ripple_closed_form` (`bench.LINE_RIPPLE_TOL`); `LINE_MAG_TOL` (1 %) removed; the refused set pinned in a fast test [weakens] | world `engine/bench.py`, `viz.py`, `locales/ru.json`, `tests/test_s46_line.py`, READMEs | W46c notes `q_cal_*.txt`; the fast tests |
| T4 | — | fixed (text): both READMEs have «What the «Power line» second methods cannot see»: they share the filament's laws and size, every input, each transformer's topology, the ideal supply and the start, and nothing re-derives the light readouts | world `README.md`, `README.ru.md` | — |
| T5 | — | partly: the refused set and every point's burn-out class are asserted in the fast tests, which CI runs (T1); the transformed points' own runs still need a built atlas or `LFVIZ_S46_SLOW=1` (38 passed in a fresh process, 998 s) — a CI line point would cost about 30–45 s of CPU; left as it is [neutral] | `tests/test_s46_line.py` | the fast tests; `LFVIZ_S46_SLOW=1` run |
| V1 | should-fix | fixed on the owner's choice: the glass's level is the visible power over its rated value, no longer capped at 1 (≤ 1000 for the drawing); the shared schematic draws a glow beyond the glass above 1, its radius growing with log₁₀ of the level (other worlds cap their level at 1: unchanged). The glow is faint on the white schematic → `STATUS.md` V56 (q)(xi) | world `viz.py`; `visualizations/player/js/schematic.js` | the fast test asserts a level above 1 directly at 0 Ω, 6 V; demo5's screenshots |
| V2 | nit | fixed: each refusal's «What to change:» starts with a change: «set the supply to 6 V, or step up 1 : 4 only» (1 : 8 at 8 V), «set the supply to 6 V, or put a resistor in each line conductor» (directly at 0 Ω, 8 V); the explanation follows | world `viz.py`, `locales/ru.json` | `tests/test_i18n.py` |
| V3 | — | checked by W46c in the browser: demo4 and demo5 passed in full (EN 2274 / 0, RU 2310 / 0); at 1280 px no label collision; at 390 px crowded → V56 (q)(v). The screenshot review of demo5 found the previous point's life state left under the refusal box on a refused point: **found and fixed in `web/view.js`; verified by demo6** → V56 (q)(x) | world `web/view.js` | W46b notes `work/demo4_ru.txt`, `work/demo4c_en.txt`, `work/demo5_{en,ru}.txt`; demo6 |
| D1 | should-fix | fixed (verified against the saved copies, below) | world `engine/bench.py` (comment), READMEs | W46c notes `q_quotes.txt`, `ld_copies_sha256.txt` |
| D2 | nit | fixed: the unused key `light` (the visible power's share) is dropped from `PowerLine.summary()`, its docstring names the lumens | world `engine/bench.py` | grep |
| D3 | — | [useful]; nothing to change | — | — |
| I1 | should-fix | fixed in W46c's follow-up (below) | world `locales/ru.json`, `README.ru.md` | W46b notes `work/i18n_7.txt`; grep |
| I2 | nit | fixed: `README.md` «the owner's choice of 2026-12-12: replace the first variant», `bench.py`'s comment the same; the Russian README keeps «заменить» | world `README.md`, `engine/bench.py` | grep |
| I3 | nit | fixed: «каждый из двух её проводов — два соединительных провода по 100 см» | world `README.ru.md` | — |
| I4 | — | [useful]; nothing to change | — | — |

### N1 — reproducibility and the refusal's cost

The cause is the one the reviewer found: the runs are bit-identical, and the burnt filament cooled over 86 periods
before `PowerLine` looked at the flag. Now `PowerLine` refuses before any run of the network, by the closed form's
quasi-static mean (`by="closed"`) or by `ripple_closed_form` (`by="ripple"`); the run's own burn-out event stays a
second guard, and `_steady` raises right after the period in which it fires. The class is decided by the second
method's periodic peak, as the review asks; the run's own peak is a check against it (T1). The refusals are the same
5 points as rec4; the 19 shown points do not burn, the hottest's margin 13 K by the method and 11 K in the run.

### T1–T3 — the second method at every point

- New checks against `ripple_closed_form`, tolerance `bench.LINE_RIPPLE_TOL`: `lamp_ripple` (the lamp's voltage; the
  direct points too, T3), `lamp_T_ripple` (the filament's mean), `lamp_Tmax_ripple` (the peak over the period's 400
  samples; its note gives the margin to the melting point, and it requires the run's peak to be under it); after R-E4c
  also the life.
- Tolerances against what was measured on the 19 points:

  | | U | T | T_max | life |
  |---|---|---|---|---|
  | directly: tolerance | 1e-4 | 1e-4 | 1e-4 | 2e-3 |
  | directly: measured | ≤ 3.2e-5 | ≤ 8e-6 | ≤ 8e-6 | ≤ 8e-4 |
  | through the transformers: tolerance | 3e-3 | 1e-3 | 2e-3 | 5e-2 |
  | through the transformers: measured | ≤ 1.73e-3 | ≤ 5.9e-4 (1.9 K) | ≤ 1.29e-3 (4.4 K) | ≤ 2.7e-2 |

  Through the transformers the gaps are the magnetising currents' harmonics, which the Thevenin equivalent leaves
  out; the life, exponential in the temperature, carries the run's few kelvin hotter peaks. The old 1 % is gone (T2).
  The quasi-static forms stay: the direct one as a check (2e-3), the transformed ones as information.
- The fast test `test_the_refused_set_is_exactly_the_burn_outs` (in CI) computes every grid point by the second method
  alone: exactly the five set-ups of `BURNS` reach the melting point, the bench refuses them before any run, each by
  its stated guard, and every other point converges with its peak at least 10 K under the melting point. The
  transformed test asserts `_refused(…) == (key in BURNS)` (replacing the «mean above 3400 K» test that passed either
  way) and the new checks.

### P2 — the classes and the switch-on

The second method at T_op 2300, 2500 and 2700 K, with the supply at 0.97, 1.00 and 1.03 of its setting; stated in the
drawer and both READMEs:
- at 2700 K seven more set-ups burn out: LD's own 1 : 4 at 47 Ω and 8 V; 1 : 4 at 0 and 10 Ω and 8 V; 1 : 8 at 0 and
  10 Ω and 6 V (missing from the review's list); directly 0 Ω at 6 V and 10 Ω at 8 V; LD's 1 : 8 at 47 Ω and 6 V then
  peaks 18 K under the melting point;
- at 2300 K none of the four 1 : 8 set-ups at 8 V burns (peaks 180–300 K under);
- the supply at +3 %: 1 : 4 at 0 Ω and 8 V and directly 0 Ω at 6 V burn too, 1 : 4 at 10 Ω and 8 V is left 1.8 K under;
  at −3 %, 1 : 8 at 100 Ω and 8 V survives, 6.9 K under; directly 0 Ω at 8 V survives only at 2300 K with −3 %;
- the switch-on: from cold at the voltage's zero crossing, 1 : 4 at 0 Ω and 8 V melts after 8.9 ms (the review's
  numbers; the second method from a cold filament gives 8.8 ms); at the voltage's peak it survives at 3684 K. Both
  methods start at the quasi-static mean, as a supply turned up to its setting; that is stated;
- the nit: «150–250 K» is now «160–260 K».

### D1 — LD's quotations

Every «…» quotation in `bench.py`, `viz.py` (the drawer and the checks) and `README.md` was compared, whitespace and
quote marks normalised, against the text dumps of W46b's copies of LD's pages saved on 2026-12-12 (LD's shop could not
be fetched again: its certificate had expired):
- every quotation attributed to LD was found verbatim: the Lab Doc's equipment list, set-up and procedure lines;
  «Note: At 8 V, the lamp may burn out.»; the three observations in the README; 505 11's rating; 501 28 / 501 33's
  cross-section and contact resistance; the STE resistors' names, load capacity and tolerance; 521 488's AC steps;
  562 13's «0.6 Ω approx.» and «Inductance without iron core». «re-plug the coils … (terminals A and M)» differs only
  by the HTML's line breaks;
- the quotations not found are not LD's (interface labels, FRP titles, the owner's word, Tektronix's and Fluke's
  manuals);
- the two readings of the Lab Doc differ because R-S4c paraphrased (it said so); the README quotes it verbatim;
- the 1.8 mΩ belongs to 501 28: its page reads «Conductor cross-section: 2.5 mm²», «Continuous current: 32 A max.»,
  «Contact resistance: 1.8 mΩ», «Length: 50 cm»; 501 33's the same with 100 cm;
- both READMEs' sources and `bench.py`'s comment say the pages were read on 2026-12-12 and every quotation re-checked
  on 2026-12-13 against the saved copies; `bench.py` notes where LD's 8 V note stands in the procedure. The copies'
  sha256 are kept with the W46c notes (`ld_copies_sha256.txt`; e.g. the Lab Doc `P3458en.html` db5a69b2…, its text
  19a0126c…).

### I1 — LD's English in Russian texts

The four Russian texts (the three refusal / rating texts and the new refusal hint) give LD's note in Russian, marked as
a translation: «в описании опыта LD: «При 8 В лампа может перегореть» (перевод)». `README.ru.md`'s four LD quotations
are translated, under «цитаты — перевод описания опыта LD». The older «approx.» pattern: the two Russian msgids read
«(с пометкой «около»)»; `README.ru.md` reads «сопротивление постоянному току «около» …, индуктивность без сердечника»;
«2,5 V/0,1 A/0,25 W» is now «2,5 В / 0,1 А / 0,25 Вт». Latin left in Russian texts: the names LD Didactic, PHYWE, Lab
Doc, SciPy and Radau, and the titles of Tektronix's and Fluke's manuals in the sources list.

## Open after the processing (`../../../STATUS.md` V56 (q))

- (i) the lamp's rated temperature (P2); (iii) the supply's ±3 % (P2); (vii) the cold switch-on (P2); (ix) LD's
  missing warning for its 1 : 4 step at 8 V (P3); (viii) the life estimate's assumptions (P1, with R-E4c); (xi) the
  over-driven glass's glow is faint (V1).
- (x) the previous point's life state under a refusal box (V3): found and fixed in `web/view.js`; verified by demo6.
- T5: no transformed line point runs in CI (about 30–45 s of CPU each), left as it is.
