# Response to internal review R-S4c: S46's Explore «Power line»

**Processed 2026-12-12/13** by the screen's implementing agents, W46b (the first pass and LD's variant) and W46c (the
host froze during W46b's build #3; W46c finished the step: build #4, the checks and these answers), not the review's
author (`reviews/README.md`, `AGENTS.md` §3 rule 6). Assembled by the integration step I4b from the processing notes;
the work notes and the build outputs they cite stay outside the repository and are named «the W46b notes» (logs under
`work/`) and «the W46c notes» (under `work/w46c/`). Paths below are from the repository root; «world» is
`visualizations/s46_oscillating_circuit/`. Status tags as `AGENTS.md` §3 rule 11: [useful] / [neutral] / [weakens] /
[error in earlier].

**The owner's decision.** P3 was put to the owner, who answered on 2026-12-12 «1. заменить» (`AGENTS.md` §1): the
screen's bench was replaced by LD Didactic's own «Overhead line model» VP3.4.5.8. Most findings below were therefore
re-checked on LD's bench. The bench was then reviewed again by R-S4d (`../2026-12-13_internal_EX4-S46-line-LD/`), whose
processing changed some of the answers here (marked «→ R-S4d»).

## How it was checked

- Docker image `lfphys-viz`, run as the user, `LFPHYS_NO_GPU=1`; heavy runs one at a time under the shared lock;
  containers stopped by name; no pkill, no port 8479, no request carrying a personal identifier.
- LD's pages (the Lab Doc P3.4.5.8 and the parts' pages) were read and saved on 2026-12-12; every quotation was
  re-checked against the saved copies on 2026-12-13 (R-S4d D1).
- Build #4 (`rec4`, 2026-12-12/13): exit 0, 24 line points, 5 refused (the lamp burns out); the world's tests on it
  80 passed, 1 skipped; `site/check.py` 0 failures; `tests/browser/demo_screens.mjs` EN 2274 ok / 0 failed, RU 2310 ok /
  0 failed. The final state is build #5 (`rec5`, 2026-12-13, after R-S4d and R-E4c): see R-S4d's RESPONSE.

## Findings

| ID | sev. | decision | files | verified by |
|---|---|---|---|---|
| P1 | — | [useful]: the 16 points of the first bench reproduced independently; nothing to change | — | — |
| P2 | should-fix | fixed (texts): the drawer and both READMEs state that the emittance is extrapolated outside 2300–3400 K — below (directly at 47 and 100 Ω, 1070–1984 K; with the measured value at 1000 K the lamp's voltage +3.6…+28.6 %, +3.6 % in LD's direct set-up at 8 V) and above (the over-driven lamp, its mean up to 3450 K, its 100 Hz peaks up to 3680 K); the law itself stays open → `STATUS.md` V55 (u) [weakens] | world `viz.py`, `README.md`, `README.ru.md`, `locales/ru.json` | W46b notes `work/q_p2_ld.txt`; the peaks W46c notes `q_tf_rec4.txt` |
| P3 | should-fix | **fixed on the owner's choice** («1. заменить», 2026-12-12): the screen is LD's own VP3.4.5.8 (below); the 12 V 5 W variant is marked replaced in both READMEs and the design [weakens] | world `engine/bench.py`, `engine/ms_tables.py`, `engine/ms_table_data.py`, `viz.py`, `web/view.js`, `locales/ru.json`, READMEs, `tests/test_s46_line.py`, `tests/test_s46_screens.py`; `lfphys/sources/explore_EX4_2026-12-07_design.md` §3.2, §10 | build #4: 24 points, 5 refused; `tests/test_s46_line.py` on it |
| P4 | nit | superseded by P3, re-checked on LD's bench: at 0 Ω the direct line wins even with no leakage (6 V: 5.61 V through 1 : 4, 5.83 V through 1 : 8, 5.99 V directly: the windings' resistance and the magnetising current alone); at 10 Ω the transformers win while the leakage is at most 1.41 × the 3-D value through 1 : 4 (3.3 × through 1 : 8), at 47 and 100 Ω up to 4.2–18 ×; the review's hand estimate (0.3–0.5 × the 3-D value) lies on the safe side of every margin; `line_closed_form` keeps `leak_scale`; the READMEs keep «a computed hypothesis» → `STATUS.md` V56 (h), (q)(ii) | world `engine/bench.py`, READMEs | W46c notes `q_p4_ld.txt` |
| P5 | nit | fixed: `light_pct` is the luminous flux's share of the flux at the rating (2.5 V), labelled «Lamp's light (luminous flux): its share of the flux at 2.5 V»; the READMEs use it (47 Ω, 8 V: directly 7.5 %, through 1 : 4 1214 %); the glass keeps the visible power as its display scale, and the README says so | world `viz.py`, READMEs, `locales/ru.json`, `tests/test_s46_line.py` | the build's readouts (lumens over the flux at 2.5 V) |
| P6 | nit | fixed, with W46c's correction for LD's line [error in earlier]: W46b's «below 10⁻⁶» was measured on the first bench (2.9 pF); LD's line is 14 pF and runs at 43 V through 1 : 8, so it takes up to 7.1·10⁻⁶ there (2.6·10⁻⁶ through 1 : 4, ≤ 1.6·10⁻⁷ directly): now «below 10⁻⁵ (up to 7·10⁻⁶ through 1 : 8)»; «carries nanoamperes» → «at most 0.26 µA» | world `engine/bench.py` (`line_capacitance`), `viz.py`, `web/view.js` (comment), READMEs, `locales/ru.json` | W46c notes `q_cl.txt`, `q_cl_rec4.txt` |
| N1 | should-fix | fixed: the decay ratio is measured (below) [weakens] | world `engine/bench.py`, `viz.py`, READMEs, `locales/ru.json`, `tests/test_s46_line.py` | `test_the_coolest_filaments_are_steady`; the `steady` values on the build |
| N2, N3 | — | [useful]; nothing to change | — | — |
| N4 | should-fix | fixed: `_frame_line` and the scope draw sample N_PER (the period's end, the same state) in place of sample 0 (the review's first option; the second would cost one more period at every point) | world `viz.py` | the demo's circuit checks on the build |
| N5 | nit | fixed: `lim` → `n_max`, the secant's limit `step_max`; `info["ran_out"]` lists any phase that ran out of periods, and the checks then fail the point | world `engine/bench.py` | code |
| T1 | should-fix | fixed: a second method `bench.ripple_closed_form` (the network's 50 Hz Thevenin equivalent driving the filament's own equations, SciPy's Radau) is a check at every transformed point; the quasi-static magnetising form stays information. → R-S4d T1–T3: the 1 % tolerance `LINE_MAG_TOL` is gone, replaced by `LINE_RIPPLE_TOL` on the lamp's voltage, the filament's mean and peak (and, after R-E4c, its life), at every point [weakens] | world `engine/bench.py`, `viz.py`, `tests/test_s46_line.py`, READMEs | build #4: every transformed point ✓; R-S4d's RESPONSE |
| T2, V1 | — | [useful]; nothing to change | — | — |
| V2 | should-fix | fixed at 1280 px: on a wide screen the line bench is drawn above its scope, at full width; one probe, beside the lamp; the line's capacitance from the consumer's end, its label inside the loop; the transformers and the lamp spread apart. At 390 px the 25-unit bench still crowds its labels → `STATUS.md` V56 (q)(v) [weakens] | world `web/view.js`, READMEs | screenshots of demo #4 (EN, RU; 1280 px: no label touches another, no horizontal scroll) |
| V3 | nit | fixed: LD's set has one lamp, labelled «2.5 V 0.1 A»; the line screen's drawer has its own lumped-element statement (a few metres against 6000 km; the coils' own capacitance below 3·10⁻⁴ of a winding's current after R-S4d P5) instead of the ring's resonance note | world `web/view.js`, `viz.py`, `locales/ru.json` | look |
| I1 | — | [neutral]; nothing to change | — | — |
| I2 | nit | fixed: «Share of the supply's power delivered to the lamp» / «Доля мощности источника, доставленная лампе»; the old msgid removed | world `viz.py`, `locales/ru.json`, READMEs | `tests/test_i18n.py` |
| I3 | nit | fixed: the screen's entry removed from `visualizations/player/assets/news.json` (a new world's `null` covers its screens; `<world>/<screen>` is for a new screen of a world public before); `news.json` equals HEAD again | `visualizations/player/assets/news.json` | `site/check.py` on the build |
| D1 | should-fix | fixed: the design §3.2 has a dated «superseded» note on the estimate, §10 dated cells, the budget with size and CPU, and a new «Power line» row; `STATUS.md` V56 (q) closed and V55 (u) extended, `visualizations/RULES.md` §10 updated by the integration step I4b [weakens] | `lfphys/sources/explore_EX4_2026-12-07_design.md`; `STATUS.md`; `visualizations/RULES.md` | grep |
| D2 | — | settled: the figure is `site/check.py`'s (the decimal sum of the recordings' and atlases' files): 12.41 MB on build #4 (the review's 12.36 MB on the first build); W46b's earlier «12.44 MB» was `du -sb` of the folder [error in earlier]. Final: **12.51 MB** on build #5 (the line atlas carries the life range, R-S4d P1) → `STATUS.md` V56 (r) | `visualizations/RULES.md` §10; design §10 | W46b notes `work/site_check4.txt`, `work/site_check5.txt` |

### N1 — the decay ratio is measured [weakens]

- The reviewer is right: a series resistance lengthens the filament's thermal time; the code's comment said the
  opposite and is corrected.
- «Steady» is the distance |d|/(1 − q), relative, at the period's start. The decay ratio q comes from the last two
  periods (the secant's own slope, q = 1 + Δd/ΔT₀); it is never taken below the held-at-voltage bound e^(−T/τ_V). The
  check's note shows q, whether it was measured, and τ = −T/ln q; both READMEs give the measured τ range. After R-S4d
  N2 a «steady» needs a measured q (the fallback no longer passes).
- The new test compares the coolest direct filaments with `ripple_closed_form` within 2·10⁻⁵. Its one failure on an
  early run was the reference: the direct line's Thevenin reactance is capacitive (L_th = −0.27 µH), and the inductive
  branch's equation is unstable with L < 0; the direct line is now integrated as a resistance (|X_th| = 86 µΩ against
  R_th = 94 Ω). Now 47 Ω 6 V −4.2·10⁻⁶, 100 Ω 6 V 8.1·10⁻⁶, 100 Ω 8 V 1.1·10⁻⁷ (W46c notes `q_cool.txt`, `q_cool2.txt`);
  the tolerance is unchanged; the test passes on build #4.

### P3 — LD's variant (the owner's «заменить»)

**The set-up**, from LD's Lab Doc P3.4.5.8 and the parts' pages (quotations re-checked against the saved copies):
- the 521 488's AC output at 8 or 6 V, an ideal source (no output impedance or no-load voltage published; the likely
  effect is stated in the drawer: well under 1 % at this set-up's 0.03–0.2 A);
- the line: each of its two conductors is two 100 cm leads (2.5 mm², 1.8 mΩ contact) with an STE resistor of 0, 10
  (577 20), 47 (577 28, LD's) or 100 Ω (577 32) between them;
- the bulb 505 11 (2.5 V / 0.1 A / 0.25 W), its filament sized from the rating at an assumed 2500 K, 2300 and 2700 K the
  stated sensitivity;
- directly, or 562 13 A–E (250 turns) or A–M (125) → 562 15 and back; 50 cm leads between the parts.

**The 125-turn half.** Its leakage comes from 8 new offline 3-D solves (`engine/ms_tables.py --taps`, 0.31 CPU-h): the
inner half of the layers 4.04 mH ± 0.8 % (used), the outer half 3.90 mH (stated sensitivity). Its resistance is half of
«0.6 Ω approx.», an assumption (its shorter turns would give 0.27 Ω).

**Burn-out.** A set-up whose filament reaches tungsten's melting point is refused before any run of the network:
directly at 0 Ω and 8 V by the quasi-static closed form's mean; through 1 : 8 at 8 V (0, 10, 47, 100 Ω) by
`ripple_closed_form`, whose filament reaches the melting point at a peak of the 100 Hz ripple 5.1–6.2 ms after the
start. The run's own `burnt` event stays a second guard and now stops the run in the period it fires. An earlier claim
that these refusals were «not reproducible» was a misreading [error in earlier]: the runs are deterministic (R-S4d N1).
Above the rating, the information check `lamp_rating` quotes LD's note on 8 V; after R-S4d P1 the over-driven points
carry the filament's life estimate.

**The scope** has one probe, on the lamp: a second probe's reference on the supply would short the line's back
conductor through the earthed chassis. **The floating circuits** (the supply's loop and the line) are each referenced
by 1 kΩ to the chassis, one connection per circuit (no loop, no current); 10¹², 10⁹ and 10⁶ Ω left a period's restart
singular beside LD's 5 mΩ leads (measured).

**LD's observations, reproduced** (47 Ω in each conductor): directly at 8 V 1.34 V, 0.38 of the rated power («dimly»);
through 1 : 4 at 8 V 5.39 V, 3.3 × («brightly»); through 1 : 8 at 6 V 4.92 V, 2.9 × («just as brightly»); through 1 : 8
at 8 V the lamp burns out («may burn out») [useful]. The sensitivity to the assumed 2500 K (2300 / 2700 K): the lamp's
voltage < 0.4 %, the filament 160–260 K (R-S4d's correction of «150–250 K»), and which set-ups burn (R-S4d P2).

## Open after the processing (`../../../STATUS.md`)

- V56 (q)(i) the lamp's rated temperature assumed; (ii) the numbers through the transformers on the 3-D leakage (with
  (h)); (iii) the 521 488 ideal; (iv) the emittance below 2300 K (V55 (u)); (v) the schematic at 390 px; (vi) the
  125-turn tap's resistance; (vii) the start at the quasi-static mean.
- Closed by R-S4d's processing: the Russian refusal texts that quoted LD's English note (R-S4d I1).
- Seen in the screenshots, the player's shared behaviour: a refused point keeps the previous point's schematic labels,
  scope label and readouts under the refusal box (the refusal text and the disabled ▶ are right) → V56 (q)(x).
