# Response to internal review R-E4c: the engine's tungsten evaporation and the filament's life

**Processed 2026-12-13** by W46c, the step that wrote the engine diff for S46's «Power line», not the review's author
(`reviews/README.md`, `AGENTS.md` §3 rule 6). Assembled by the integration step I4b from W46c's processing notes; the
work notes and outputs they cite stay outside the repository and are named «the W46b notes» (logs under `work/`) and
«the W46c notes» (under `work/w46c/`; `scan/` the tables rendered from the source's PDF at 200 dpi, `dl_life/` the
downloaded sources). Paths below are from the repository root; «engine» is `lfphys/lfphys/`, «world» is
`visualizations/s46_oscillating_circuit/`. Status tags as `AGENTS.md` §3 rule 11: [useful] / [neutral] / [weakens] /
[error in earlier].

The review read a snapshot of 09:56. The engine part answers the owner's choice of 2026-12-13 after review R-S4d P1,
«Срок жизни нити (Recommended)» (`AGENTS.md` §1); the coordinator relayed decisions on P1 and P2 within that choice:
the life is shown as a range over the assumed rated temperature, and it is called an estimate.

## How it was checked

- Docker image `lfphys-viz`, run as the user, `LFPHYS_NO_GPU=1`; containers stopped by name; no pkill, no port 8479,
  no request carrying a personal identifier.
- The engine: `lfphys/tests/test_data_electric.py`, `lfphys/tests/test_circuit_devices.py`,
  `lfphys/tests/test_i18n_engine.py` 256 passed (W46c notes `engine_tests3.txt`).
- The world on build #5 (`rec5`): the fast tests 52 passed, `tests/test_i18n.py` 111 passed, `LFVIZ_S46_SLOW=1` line
  38 passed, on the built atlas 83 passed and 1 skipped, `site/check.py` 0 failures, `demo_screens.mjs` EN 2274 / 0,
  RU 2310 / 0 (R-S4d's RESPONSE). The README tables equal rec5's line atlas; its life readouts equal the second
  method's ends within 2.6·10⁻⁴.

## Findings

| ID | sev. | decision | files | verified by |
|---|---|---|---|---|
| P1 | error | fixed by the coordinator's decision: the life is shown as a range over the assumed rated temperature (below) [weakens] | engine `theories/models/circuit_devices.py` (docstrings); world `engine/bench.py`, `viz.py`, `web/view.js`, `locales/ru.json`, READMEs, `tests/test_s46_line.py` | W46c notes `q_life3.txt`; `test_the_refused_set_is_exactly_the_burn_outs` (pins the 14 «⚠» points), `test_the_life_readouts_are_the_engines_estimates` |
| P2 | error | fixed: an estimate, not a bound (below) [weakens] | engine `circuit_devices.py`; `lfphys/README.md` row; world `viz.py`, READMEs, the Russian catalogues | grep: no «upper bound» or «exact for a uniform» left in the engine's life code or the world |
| P3 | should-fix | fixed (text): the extrapolated band stated (below) → `STATUS.md` V56 (al) [weakens] | engine `core/data.py` (comment, `TUNGSTEN_EVAP["extrapolated_band"]`, `validity` EN/RU); `lfphys/README.md`; world drawer and READMEs | `test_tungsten_evaporation_against_its_tables` pins the bands |
| P4 | — | [useful]; nothing to change | — | — |
| N1 | nit | fixed: `life_bound` refuses strings and other non-numeric samples, arrays of more than one dimension, empty input, f ≤ 0 or f > `LIFE_F_MAX` = 0.5, and a burnt filament | engine `circuit_devices.py`, `lfphys/lfphys/locales/ru.json` | `test_filament_life_bound_by_evaporation` (the refusals) |
| N2 | nit | fixed: the docstring says the samples are equally spaced over one period with the end sample left out; an optional `t` takes the trapezoid rule over one period instead; `life_ratio` passes `t` through | engine `circuit_devices.py` | the same test: the trapezoid against the mean |
| N3 | nit | fixed: a private unchecked `_tungsten_vapor_pressure` removes the double range check; the gas constant is a module constant (8.314462618, exact), no SciPy import per call; NumPy stays a local import, as in the rest of `core.data` | engine `core/data.py` | code |
| N4 | — | [useful]; nothing to change | — | — |
| T1 | should-fix | fixed (below) | `lfphys/tests/test_data_electric.py` | W46c notes `engine_tests3.txt` |
| T2 | should-fix | fixed (below) | `lfphys/tests/test_circuit_devices.py` | W46c notes `engine_tests3.txt` |
| T3 | — | [neutral]: the one failure the review saw (two untranslated S46 msgids, «… (an upper bound by tungsten's evaporation)» and «over a million minutes …») belonged to the world's work in progress, since replaced; the new readouts, notes, states and drawer texts all have Russian entries | world `locales/ru.json` | `tests/test_i18n.py` in full: 111 passed (W46b notes `work/i18n_10.txt`) |
| D1 | should-fix | fixed [error in earlier]: two transcription faults of the 1927 tables, checked against the scan rendered at 200 dpi (not the PDF's text layer): Zwikker 2648 K is .00969; Langmuir's row 3300 \| 3283 \| 30.0 \| 2860 \| 199.6 restored; every other row of tables 2, 3 and 4 re-read from the scan and matches; `checked` now says «against the downloaded scan (rendered, not its text layer)» | engine `core/data.py` | W46c notes `scan/p4_top_right.png`, `p4_mid_right.png`, `p3_top_left.png`; the test asserts both rows |
| D2 | should-fix | fixed [error in earlier]: the bands stated as measured/line, −17…+14 % (own), −11…+81 % (1927); CRC lies 1.36–1.45 × above the line near the melting point (the text said «30 % lower»), EN and RU | engine `core/data.py`, `lfphys/lfphys/locales/ru.json`; world drawer | the test |
| D3 | should-fix | fixed [error in earlier]: Pound's 0.998 is a *condensation* coefficient (his table 3, with his warning that the two coefficients need not be equal), kept as context only, out of `basis`, `statement` and the Russian; the statement says that α = 1 is what the source used to turn the measured losses into pressures, so α cancels; the source's sentence quoted in the code: «α is the vaporization coefficient, which was assumed equal to unity» | engine `core/data.py`, `lfphys/lfphys/locales/ru.json` | W46c notes `dl_life/1.3253096.txt`, `dl_life/jresv69An5p417_A1b.txt` |
| D4 | nit | fixed: table 3's header prints ×10⁹, a misprint (its own pressures need ×10⁶); the code says so | engine `core/data.py` | the scan |
| D5 | nit | fixed: the engine README's rows say «estimate», the directions, the T_op dependence and n = 14–16.5 over 2300–2700 K; the data row carries the extrapolated band | `lfphys/README.md` | grep |
| I1 | nit | fixed: the refusal reads «above 0 and at most 0.5» / «больше 0 и не больше 0,5»; the bound is explicit and inclusive at 0.5 | engine `circuit_devices.py`, `lfphys/lfphys/locales/ru.json` | `lfphys/tests/test_i18n_engine.py` |

### P1 — the life as a range [weakens]

- The run gives the 2500 K value from its own period samples. The 2300 K and 2700 K ends come from
  `ripple_closed_form`'s periodic samples of a filament sized at that temperature (two extra second-method solves per
  point); stated in the drawer and the READMEs. At 2700 K seven shown set-ups melt; the shorter end then reads «melts».
- New readouts: the life's shorter end (2700 K), its longer end (2300 K), and the ratio to the life at the rating
  (2500 K). The state shows when the shorter end melts or is under 10 min (14 of the 19 shown points), in three
  wordings, EN/RU: «may burn out here at once (2700 K) or within N (2300 K)»; «burns out here within N–M» (no shown
  point); «may burn out here: its life is estimated at N to M».
- The ratio to the rated life is the robust number: it moves only 2–4× across T_op on this screen's over-driven
  points (the life itself by a factor of about 160). It is in the drawer, in a readout and in the README table's last
  column.
- The rated life is not known: LD prints no life for 505 11; at the rating the model gives about 17 000 h (2300 K),
  439 h (2500 K) and 19 h (2700 K). RS's 2.5 V 0.3 A E10 lamp (15 h) is named for scale only, as another lamp. The
  fraction f (×0.5–2) and the rate band (×0.9–1.8) are stated, not folded into the range → `STATUS.md` V56 (q)(viii).

### P2 — an estimate, not a bound [weakens]

`life_bound`'s docstring calls the result an order-of-magnitude estimate at a held temperature, with the directions:
across a fixed voltage the thinning wire cools and lives about 1.4–1.5 × longer; behind a resistance or at a fixed
current it lives shorter; coiling and a gas fill lengthen the life; hot spots, 100 Hz cycling and recrystallisation
shorten it. The vacuum and straight-wire assumptions are stated. The same wording is in the module docstring, the
engine README's row, the drawer and both world READMEs. `life_bound` keeps its name (the API is unchanged).

### P3 — the extrapolated band

The engine comment, `TUNGSTEN_EVAP["extrapolated_band"]` and `validity` (EN/RU) state that above 3183 K the line is the
slow end of the evidence: Langmuir's 3283 K point lies +81 % above it, 24 of the 27 points of 1927 lie above it, CRC
lies 1.36–1.45 × above it at 3400–3695 K, Szwarc's second-law line 0.93–0.95 × it; so the rate there is uncertain by
about ×0.9–1.8. The engine README's row says so too.

### T1, T2 — the tests

- T1: the bands are measured/line, Szwarc −17…+14 %, the 1927 rates −11…+81 % with the restored row (asserted
  −0.12…+0.82); 24 of the 27 rates lie above the line; the CRC/line and second-law/line bands at 3400–3695 K (1.30–1.50,
  0.92–0.96) are asserted, which pins `validity`.
- T2: a hot-dimension identity f·(λd₀)·(ρ₀/λ³)/(2Γ_actual) catches dropping λ²; the ripple assertion is «life(ripple) <
  life(at the mean temperature)», no longer a restatement of the code; the trapezoid with `t` is checked against the
  mean; the 439 h at the rating is pinned as a regression of the assumed 2500 K, not a measured life; the docstring's
  tolerances match the asserts (10⁻⁴; n within 12–18: 15 at 2500 K, 14–16.5 over 2300–2700 K). The mutations of the
  review's T2 table are caught: «rate ×3 / ×0.5» and «2π dropped» by the data test and the 439 h pin, «λ² dropped» by
  the hot-dimension identity.

## Open after the processing (`../../../STATUS.md` V56)

- (al) the rate above 3183 K is extrapolated (×0.9–1.8); the life is an estimate (f, a held temperature, vacuum, a
  straight wire).
- (q)(i) the assumed rated temperature (2300–2700 K), which sets the life's range; (q)(viii) the life estimate's
  assumptions on the screen.
