# Internal review R-S4a: the worlds s24_ohms_law, s25_connections, s27_emf_internal_resistance and three proposed diffs (working tree, 2026-12-10)

**Status: awaiting processing.** The reviewer does not process this review (`reviews/README.md`, `AGENTS.md` §3 rule 6).

**Scope.** Only what is new:
- three world folders, each `viz.py`, `engine/bench.py`, `web/view.js`, `locales/ru.json`, `README.md`, `README.ru.md`
  and `tests/`:
  - `visualizations/s24_ohms_law/` (Ohm's law and the resistance of a wire);
  - `visualizations/s25_connections/` (series, parallel and mixed connections; the first static Explore screen,
    `time: "none"`);
  - `visualizations/s27_emf_internal_resistance/` (EMF and internal resistance);
- proposed diffs kept outside the repository by the implementers:
  - `atlas_noted_null.diff` and `demo_screens_ex4_kinds.diff` (reviewed in R-S4b; here only whether S24, S25 and S27
    rely on them correctly);
  - `demo_screens_static.diff` (new: a static Explore screen without ▶ or a time bar);
  - the proposed change of `circuits.Circuit._dc_balanced` (new, engine; the implementers' integration notes §2 only).

The engine modules the worlds use were reviewed in R-E4a and R-E4b. They were read here only where a world depends on
them: `instruments_electric` (the fuse curves, `Display`, `LabSupply`, `MeterPart`), `cell` (the data and the DC mode),
`circuit_parts` (the PR02's events, the rheostats' ratings), `resistance_wire` (the end losses), `circuits`
(`dc`, `_dc_balanced`). R-E4a's RESPONSE «For the worlds» was checked against the worlds (I3).

**Method.**
- Docker image `lfphys-viz`, `--memory 8g --cpus 4`, `LFPHYS_NO_GPU=1`, run as the user; the repository mounted
  read-only at `/lf`; containers `lf-ex4-rs4a-*`. `drun.sh` is the wrapper and `run.sh` reruns everything. c05's step 2
  runs in the image `node:20-bookworm-slim` (no browser). The host is an i9-9900K.
- Every script `c0*.py` takes `--help`; its output is the `.txt` of the same name. `c00_tests.sh`, `c04_ways_on_atlas.sh`
  and `c05_schematic.sh` are shell steps.
- The implementers' built sets (recordings and atlases, read-only) are mounted at `/rec24`, `/rec25`, `/rec27`. They were
  made with the working tree's world code hashes (c02: `9f5652105260`, `e6b56504db68`, `b0c5396e9e90`, «same» for all
  three) and with the patched `site/atlas.py` (recorder hash `aafb8a22…`). c04 reads them with the keys recomputed from
  the build's recorder hash and the files' current code hash (the plugin `c04_built_key.py`), so a key matches only where
  the world's code is this tree's.
- The screenshots read are those in the implementers' `shots/` folders.
- I formed my view from the code, the design (§1, §2.2–§2.7, §4, §5–§7), my own computations and the W27 notes' §2 only.
  Nothing was downloaded. The quotations of the parts' sheets were not re-verified (R-E4a did).

**The suites.**
- The worlds' tests without a matching atlas (c00): S24 39 passed, 4 skipped (the every-point test); S25 455 passed,
  4 skipped (the same); S27 37 passed (its every-point test samples 3 points an atlas). The skips are the expected ones:
  the built sets' keys do not match the clean repository.
- The same screen tests on the built atlases (c04): S24 22, S25 20, S27 17 passed, none skipped: every built point of
  every atlas has every check ✓ and every way holds on the atlas. [useful]
- The i18n suite's catalogue tests that cover the worlds' texts: 58 passed (c00).
- `tests/test_site_registry.py::test_related_links_point_somewhere_and_are_mutual` fails on the working tree (R3).
- In CI the every-point tests skip, but `site/atlas.py` fails a build on any failed check (`checks['failed']`), so CI's
  record job does assert every point's checks; the ways are asserted in CI by the atlas's own runner. No silent gap of
  the R-S4b R3 kind.

Severity: **error** / **should-fix** / **nit**. The status tags follow `AGENTS.md` §3 rule 11.

---

## Findings

### P: physics and the stated numbers

**P1. Reproduced by independent routes.** [useful]
- S24 by closed forms (c01 (b)):
  - the wires' R20 5.093, 2.496, 1.273, 0.624, 0.340 Ω; the 0.7 mm pair 2.546 / 0.637 Ω;
  - way 1: 1.0 mm +4.81 % (A input), +288.5 % (mA); brass +8.84 %, +530 % cold; the mA input's 0.4067 A on 1 V;
  - way 3: the ohmmeter sees R + 2 leads: 0.658 → «0.7 ± 0.2014», brass 0.374 → «0.4», 0.35 mm 5.127 → «5.1»;
  - way 7: 0.03577 A at every slider position by the ends; 0.3380 → 0.03577 A in series; the divider's 3.374 V at x = 0;
  - way 8: the 0.44 A fuse at 1.632 A (3 V across 20 Ω) clears in 0.454 s by a log–log reading of the curve written
    here; at 6 V on the 3 A limit in 6.1–8.2 ms (100 … 10 Ω). The atlas's refusal for 10 Ω says «at t = 0.00815578 s»
    (c02 (a)): the fuse's 8.16 ms, then the 10 Ω on 6 V;
  - way 9: 10 Ω on 4 V through the mA input 1.142 W, film 105.7 °C, band 9.297–10.725 Ω;
  - way 10: the film at 205.1, 243.9 and 286.5 °C on 5, 5.5 and 6 V (the last refused: the sheet ends at 250 °C);
  - Watch «ohm» 0.3905, 0.7810, 1.5620, 2.3429 A cold against the recording's 0.391, 0.781, 1.562, 2.343 A.
- S24's warm wires by an energy balance written here (Sutherland's air, Churchill and Chu, grey radiation at ε 0.56, a
  fin correction for the two cold sockets; c01 (c)):
  - brass at 3 A: 63.6 °C, R +7.41 %, small-signal thermal time 7.7 s (README: 63.6 °C, +7.4 %, 7.9 s);
  - Watch «warm», brass on 1 V by a lumped Radau transient: 2.4598 A at 1 s, 47.6 °C and 2.3771 A at 30 s, +4.14 %
    (recording: 2.460 A, 47.52 °C, 2.378 A; caption +4.1 %);
  - constantan 0.35 mm at 2 A: 249.1 °C (recording 249.7 °C). With ε 0.03 the rise is 7–10 % larger (67.2, 272 °C): the
    drawer's «low end» value is the right companion.
- S25 by the rules of connection written here (c01 (d)): every number of README ways 1–10 and of the Watch captions,
  among them 5.99293 / 5.99294 V (way 1), −4.7619 % and −0.6623 % (way 2), +10.510 % and +0.198 % (ways 3, 4),
  24.0298 Ω (way 9), −3.225 % (way 10); the refusal's 3.530 W and 284.8 °C.
- S27 by the E91's data integrated here as the full nonlinear ODE (scipy Radau, rtol 10⁻¹⁰; E(Q), g(Q), f(T) and
  Arrhenius as `cell.E91` states them; c01 (e)), not the bench's linearised second method:
  - Watch: 1.4976 V and 1.4069 A at 1 µs, 1.3707 V at 1 s, 1.3584 V at 20 s, 1.5990 V 1 s after the opening (captions
    1.498, 1.41, 1.371, 1.358, 1.599). Of the 12.3 mV the voltage loses from 1 s to 20 s, 9.2 mV is E(Q): the caption's
    «the charge drawn lowers the EMF itself» holds;
  - 1.5847 V on 10 Ω at 1 s; r(0.1 s) 0.13731, r(1 s) 0.18856, r(60 s) 0.19599 Ω; τ₃ 2.70 h;
  - way 3: the late line's slope −0.2384 Ω and intercept 1.6210 V; way 9: the displays at 10 ms 0.0236 A where 0.1586 A
    flows, slope −0.1014 Ω; way 4: 6.321 A at 1 s (E/I 0.2554 Ω), 5.636 A at 60 s; way 5: 0.798 A; way 7: 0.5610 Ω at
    −20 °C; the half cell E 1.34926 V, r 0.326 Ω on 1 Ω; way 8: the artificial cell's largest load power 0.1315 W at 5 Ω;
    way 2: 0.640 A at 0.5 Ω through the mA input («OL»).
- c02 (b): every Watch caption number of the three worlds is its recording's.

**P2. S27 way 6: «E/I = 0.5 Ω is the loop's, not an internal resistance».** Should-fix. [error in earlier]
- Where: README.md and README.ru.md §1 way 6 («— сопротивление цепи»), `test_way_6_the_lab_supply_as_the_source`'s
  docstring.
- The loop of the shorted supply is the switch's lead, the A input and the return lead: 0.0645 Ω (c01 (e)). The
  supply sits at its 3 A limit, so 1.5 V / 3 A = 0.5 Ω is the setting divided by the limit. It is neither the loop's
  resistance nor any part's.
- Fix: «E/I = 0.5 Ω is the setting over the current limit, not a resistance of anything in the loop (the loop has
  0.064 Ω)». The Watch caption («E/I tells nothing about a regulated supply») is right as it is.

**P3. S27 drives its PHYWE 33 Ω rheostat above its rating and far above PHYWE's safety note, and says so only as an
information line.** Should-fix. [weakens]
- `circuit_parts.RHEOSTATS["phywe_06112_03"]`: rated 2.2 A, the operating instructions' safety note 0.95 A.
- On the atlases (c02 (d)):
  - the fresh cell on 0.5 Ω: 2.26–2.59 A at 0, 21 and 40 °C; the supply on 0.5 Ω: 2.654 A (Explore and Lab part 1);
  - on 1 Ω the fresh cell and the supply pass 0.95 A at every temperature, the half cell above −20 °C (1.01–1.44 A);
    the half cell on 0.5 Ω does too (1.34–2.01 A).
- That current flows in 0.5 or 1 Ω of a 33 Ω winding: 1.5–3 % of its length takes 3.5 W.
- The bench says it only as the drawer's information «the rheostat's largest current against its rating». The README's
  idealisation is «no self-heating», and no event marks the moment, unlike the PR02's «over_P» in S24.
- «Nothing hidden» asks for it on the bench. Fix (any of):
  - an event when the winding's current passes its rating (and one for the safety note), as S24 does for the PR02;
  - a README way and an approximation line with the numbers;
  - a load for the two lowest settings that is rated for them.

**P4. S27's line «slope −r of that moment».** Nit. [neutral]
- `lab_reference("r_fresh")`'s «how»: «a line through readings taken at one moment after closing has the slope −r of
  that moment». The bench's true U(I) at 1 s over the six loads has the slope −0.18960 Ω against the closed form's
  −0.18856 Ω (c01 (e)).
- The reason: (E₀ − U)/I runs from 0.1889 Ω (20 Ω) to 0.1896 Ω (0.5 Ω). The heavier loads draw more charge (E(Q)
  falls) and their current falls more in the first second.
- The difference, 0.55 %, is inside the readings' ±0.0012 Ω, so the ways stand. Fix: «… the slope −r of that moment
  within about 1 % (the charge drawn by then)».

**P5. S27's 60 s shorts leave out a cell warming by up to about 17 K.** Nit. [weakens]
- The drawer says «the cell's own warming not modelled». The fresh cell shorted through the A input dissipates
  (E − U)·I ≈ 402 J inside itself in 60 s (c01 (e)).
- An AA (about 23 g, about 1 J/(g K), an estimate) would warm by up to 17 K if no heat left it. At 38 °C fig. 2's fast
  resistances are ×0.73.
- So way 4's «the current falls while it is read (5.6 A at 60 s)» is the fall without the warming, which works against
  it.
- Fix: give the size in the drawer and README §4, or mark the 60 s short readings as an upper bound of the fall.

**P6. S27's drawer understates the fit's residuals at the temperatures Explore offers.** Nit. [neutral]
- The approximation says «fitted to the maker's published curves with residuals of 8 to 46 mV». That is the 21 °C range.
- `cell.E91["residuals"]` and `ABOUT["conflicts"]` also give 70 and 69 mV rms at 0 and −20 °C (maxima 0.12 and 0.14 V),
  and Explore offers both temperatures.
- Fix: «8 to 46 mV rms at 21 °C, about 70 mV at 0 and −20 °C».

**P7. Wording in S24's README and test docstrings.** Nit. [neutral]
- README way 8: «OL at 2 V (its fuse does not clear below the curve's 1.235 A)». This states as a fact what the model
  assumes. The drawer (`_ol_note`) is right: the sheet gives no time below 1.235 A, and its curve ends there at 293 s.
  Because the curve is monotone, the fuse cannot clear within the 2 s of part 1 or the 31 s of part 2. Say that.
- `test_way_11_…`'s docstring says «"OL" … until its fuse clears», but at 0.92 A it does not clear.
- `test_way_1_…`'s docstring keeps the design's cold +8.8 % / +530 % for brass. README way 1 gives the 30 s values,
  +8.4 % / +529 %. Name the moment in both.

### R: robustness, code, integration

**R1. S24: the voltmeter in series together with the ohmmeter makes an uncaught `circuit.no_dc`.** Should-fix.
[error in earlier]
- The schema offers `voltmeter: series` and `ohmmeter: true` together. Every such set-up tried raises
  `RuntimeError circuit.no_dc` at the DC start: 18 of them, 9 elements × the ammeter in series or across (c05 step 1,
  c03 (e)). None gives a refusal with a reason.
- The cause is the one W27 met. With the switch open, the node between the switch and the voltmeter hangs on the
  voltmeter alone. It carries the rounding current of the ohmmeter-driven node beside it, and `_dc_balanced` refuses
  |Σi| ≤ 10⁻⁶ Σ|i| at a node where that current is the only term.
- No atlas grid contains the combination: part 2's voltmeter control has no «in series». So only a live run hits it.
- Fix: `check_params` refuses the pair with a reason, or the engine's floor (D4's alternative) admits it. With either
  floor of c03 (e) the bench runs, and the ohmmeter reads 2.5 Ω on the 0.5 mm wire.

**R2. The related links are one-sided: the registry test fails on the working tree.** Should-fix. [neutral]
- `test_related_links_point_somewhere_and_are_mutual` lists 15 one-sided pairs (c00). Among them:
  - S27's `related` omits `s24_ohms_law` and `s25_connections`, though both list S27;
  - S24 and S25 omit `s46_oscillating_circuit`;
  - s26, u46 and r14 still name the planned «S24», «S25», «S27».
- The design §1.1 asks for «the four with each other».
- The W27 notes leave this to the integration step, but the tree as reviewed fails a repository test.

**R3. S24 part 2's «resistive» check passes by 1.4 % of its tolerance, by construction.** Nit. [neutral]
- Brass on 3 V, the voltmeter across the wire and the ammeter, the mA input: the fuse clears at about 11 s. At the
  span's end the check's relative difference is 9.86·10⁻⁶ against 10⁻⁵ (c02 (a), point 79).
- `bench.resistances` takes a cleared fuse as open (∞). The engine's `TimeCurrentFuse` keeps `r_open` = 10¹² Ω, so the
  10 MΩ voltmeter path differs by R_V/r_open = 10⁻⁵. It is deterministic, not rounding, but the check then tests the
  difference between two models of an open fuse.
- Fix: put the fuse's `r_open` into `resistances` for a blown fuse.

**R4. Identical points in two Explore grids.** Nit. [neutral]
- S25: with the ammeter «not connected», its input does not matter, yet each is built three times. That gives 78
  identical points of 396 (about 0.18 MB, 40 s of CPU).
- S27: the supply's four temperatures are one run (the README says so), which gives 21 identical points of 112.
- A grid rule or a shared point would save about 20 % of both atlases. Both worlds are far inside their budgets.

**R5. Cost and size.** [useful]
- S24: 4.51 MB, 0.08 CPU-h, the largest atlas 2.06 MB (Explore; largest point 37.6 kB).
- S25: 3.18 MB, 0.18 CPU-h, the largest atlas 1.60 MB (part 3).
- S27: 1.82 MB, 0.05 CPU-h, the largest atlas 0.97 MB.
- Every atlas is below 6 MB and every world below 12 MB (c02 (c)). The design's estimates were 3, 1.5 and 1.7 MB. S25 is
  over because its Explore grid has 675 points against the design's 288, a choice its README states.
- The smallest check margins elsewhere: S27 `i_1` 0.56 of its tolerance, S25 Tellegen 0.60 (c02 (a)).

### V: the view and the Watch

**V1. S27: the drawing declares itself wrong at the moment 0 for the artificial cell with the voltmeter across the
source and the ammeter.** Should-fix. [error in earlier]
- With the switch open, the cell's resistor carries a rounding current of 2.43·10⁻¹⁷ A, and nothing else does. The
  frame sends it (`_r(x, 10)`).
- `schematic.wireCurrents` measures Kirchhoff's law against the frame's largest current, here that same 2.4·10⁻¹⁷ A, and
  finds «the currents at p0 add up to −2.43e-17 A, not zero» (c05).
- The schematic then shows «The drawing does not match the circuit computed: …» on Lab part 1's first position. c05
  found it on the 4 such set-ups it ran (the rheostat and the short, both inputs). The open-switch state does not depend
  on the load, so all 14 points of the grid (7 loads × 2 inputs) show it.
- Every other set-up of the three worlds draws without a problem (V4).
- Fix (any of):
  - zero the frame's currents below the solver's `iabstol` (10⁻¹⁵ A);
  - give the schematic's Kirchhoff test an absolute floor;
  - fix it in the engine (D4).

**V2. Phone (390 px): labels collide on the denser benches.** Should-fix. [weakens]
- In the implementers' latest shots (made after the last `view.js` change):
  - S25 part 3 (the mixed connection): «R2 20 Ω» and «R3 47 Ω» print over each other between the branches, and the
    voltmeter's «[0.0000 V]» sits on the branch currents' «0 A» (`demo_…_lab3_en_390x844`);
  - S24 part 2, the 0.7 mm pair in parallel with the ohmmeter: the two wires' names, «[0,000 A]», «COM» and the
    voltmeter's reading overlap (`demo_…_lab2_ru_390x844`);
  - S24 part 3: «0 A» labels pile up at the rheostat.
- On the wide screen the same pair's two «500 µA» overlap between W2 and W1 (`demo_…_lab2_en_1280x800`).
- The parts stay identifiable, but a school phone user cannot read the branch values.
- Fix:
  - on a narrow view, leave out the current labels below a threshold or while the switch is open (S24's `QUIET` set
    already does this for some);
  - spread the parallel branches;
  - or give the mixed bench a taller phone stage.

**V3. Rounding currents drawn as currents.** Nit. [neutral]
- S24 part 2 before the switch closes: the return lead shows «0.00266 pA» with an arrow (`demo_…_lab2_en_1280x800`). This
  is R-S4b V1's kind.
- Fix: as V1's first option.

**V4. Every topology checked against its netlist.** [useful]
- c05 composes each view's layout for the header's slots and checks it with the player's own `schematic.js`.
  `nodesOf` checks the parts' nodes, the undrawn elements and a node drawn twice. `wireCurrents` checks Kirchhoff's law
  on every drawn node with every frame's currents.
- Coverage: S24 108 set-ups (792 frames: every element × both ammeter places × all voltmeter places × ohmmeter off/on,
  every rheostat connection, slider and load); S25 44 (every connection × voltmeter × ammeter place it has); S27 33
  (every source × rheostat or short × both voltmeter places × both inputs, and an opening).
- There is no wrong drawing, no wrong pin order (S24's `RH`, S27's `RL` remapped a, b, w) and no undrawn element. The
  only problem found is V1.

**W1. S27's Watch ends on meters still moving.** Nit. [neutral]
- The last world (the supply shorted through the ammeter) runs 0.15 s of the bench. Its last frame shows the voltmeter at
  0.3135 V and the ammeter at 2.724 A, while the caption says «holds its current limit, 3 A, and its voltage falls to
  0.193 V» (c02 (b)).
- The caption's numbers are the true ones (the plot shows them). The meters, which the earlier caption said «follow in
  about 0.1 s», have not arrived. The world before (the supply on 1 Ω) ends with the ammeter at 1.279 A of 1.408 A.
- Fix: give each supply world at least 0.5 s of the bench, or say in the caption that the meters are still following.

### I, X: languages, documents, cross-world consistency, R-E4a's «For the worlds»

**I1.** [useful]
- The i18n catalogue tests pass (c00). The three READMEs' numbers are the same multiset in English and Russian; S27's
  few differences come from its quoted English sentences and their Russian glosses.
- The Russian texts read were faithful: the approximations, the captions, the fuse's assumption. The placeholders
  agree in every entry (a script over the three `ru.json`).

**X1. Cross-world consistency of the shared parts.** Nit. [neutral]
- These agree in all three worlds:
  - the leads (0.5 m of 0.5 mm², 0.01724 Ω);
  - the switch as one element with its lead;
  - the E3610A (range by the setting, r_out = (10⁻⁴ U + 2 mV)/I_max, the instant crossover);
  - the 87V's burdens (100, 1.8, 0.03 Ω), input (10 MΩ), display (τ = 0.1 s/ln 5) and fuses;
  - the PR02 at its mark with α = 0, the band's middle. [useful]
- Two differences are left unexplained:
  - the PR02's tolerance is ±5 % in S24 and S27 but ±1 % in S25;
  - the voltmeter's < 100 pF is in S25's circuit, left out in S24 with a reason, and left out in S27 without a line
    (it is negligible there: 8 ps through R0).
- Fix: one line in each README, or one tolerance for the school kit.

**I3. R-E4a's RESPONSE «For the worlds» honoured.** [useful]
- W24:
  - the PR02's three events and its 250 °C refusal with the engine's text and moment (c02: «at t = 0.00815578 s»);
  - `element.check(0.0)` at the open-switch DC point;
  - the wire's ledger note («tested elsewhere», `_checks`);
  - the micrometer's ±7 µm.
- W25: the PR02s at their marks with α = 0, the settled point's flags as events, the 250 °C refusal before the run. It
  takes the quasi-static element out of the transient for a stated reason (the 100 pF's nanosecond).
- W27:
  - the rested start (zero ≡ dc, D4);
  - `R_dc` is not used as a DC point;
  - «beyond_data» at t₀ on the shorts (c02 events);
  - the 10 Ω check at 1.585 V beside the handbook's «about 1.5 volts» with the conflict stated;
  - the refitted E(0) and fig. 12's −36 mV in README §4.

### D: the diffs and the engine proposal

**D1. `atlas_noted_null.diff`.** S24, S25 and S27 rely on it correctly. [neutral]
- Each world's «OL» frame gives the reading as null, a `meas_note` with the computed reason, and no sigma. S24 and S27
  add the current, the range and the fuse's state.
- No other reading is null at a point's end. c04's every-point tests and the build's `unread` check pass on all of them.

**D2. `demo_screens_ex4_kinds.diff`.** S24 and S27 rely on it correctly. [neutral]
- Their frames send the rheostats' sub-currents under the engine's pin names: `RH.a`/`RH.w`/`RH.b` (S24) and
  `RL.a`/`RL.w`/`RL.b` (S27, from `_chunk`). These are the keys the diff's `curOf` reads for `rheostat`.
- The cell is a two-terminal kind (`E`), read by `F.i[q.id]`. S25 uses no new kind.

**D3. `demo_screens_static.diff`.** Correct and minimal. [neutral]
- `player/js/explore.js` already gives `time: "none"` no transport (`bar = null`) and shows the point's end
  (`frameIndexAt(F, c.pt.tEnd)`, launched at `clock − tEnd`). The diff makes the browser check expect exactly that:
  - the phone check accepts a missing bar only when the screen is static (`vis.bar === null`), and still refuses a bar
    that is present but off the screen;
  - a refused static point must have no ▶ at all (`count() === 0`), not a disabled one;
  - `playToEnd` only settles.
- None of the three weakens a check for the other screens.

**D4. The proposed `_dc_balanced` floor (DC_BALANCE · max S · 10⁻⁶): do not apply it as written.** Should-fix.
[weakens]
- S27's workaround is sound. [useful]
  - `start="zero"` is bit-identical to `start="dc"` (max |Δv| = |Δi| = 0) on 8 set-ups: every source, a load, a
    short, both voltmeter places, both inputs, a −20 °C half cell and an opening (c03 (a)).
  - This is so because the cell's DC mode holds its branches and charge at rest, the supply is algebraic and the fuses
    start undamaged.
- (i) The proposal does not lift S27's refusal, its stated purpose (c03 (b)).
  - With the switch open, the only current in the whole circuit is the resistor's rounding current. The largest S is
    2.43·10⁻¹⁷ A and the floor 2.4·10⁻²⁹.
  - The DC start of the artificial cell with the voltmeter across the source and the ammeter is still `circuit.no_dc`.
- (ii) It does lift S24's R1 (c03 (e)). There the ohmmeter's 1 mA sets the floor.
- (iii) It does not let EX3's floating bridge through. [useful] In both parametrisations Newton's spurious states
  (1.96·10¹¹ and 6.7·10¹⁴ V) are unbalanced by 7·10²⁷ and 3·10³¹ against floors of 7·10¹⁵ and 3·10¹⁹. The final points
  agree with the test's fsolve to 7·10⁻¹⁰ V (c03 (c)).
- (iv) But the floor is taken over every row of the circuit: node currents, branch equations in volts and device
  states. Its scale is therefore the circuit's largest term of any kind, not the node's.
  - A node held only by 1 TΩ paths beside a 3 A load is no longer tested. With that node moved 2.5 V off its 5 V
    solution, the state is accepted (c03 (d)).
  - Such paths exist on these benches: a cleared fuse (10¹² Ω) and S24's lifted ohmmeter lead (10¹² Ω).
- Suggestion: a per-node floor in the solver's own units, its absolute current tolerance:
  |Σi| ≤ DC_BALANCE·Σ|i| + `iabstol` (10⁻¹⁵ A). In c03 it:
  - lifts both refusals: S27's DC start is then bit-identical to its «zero» start, and S24's R1 bench runs;
  - still refuses the floating bridge's spurious states;
  - refuses the 1 TΩ node already at 0.01 V off.
- Test it against `test_dc_of_a_bridge_on_a_floating_supply` and a weak-node case like c03 (d). Until then S27's
  «zero» stays, and S24 should refuse R1's pair.

---

## Summary

| id | severity | tag | one line |
|---|---|---|---|
| P2 | should-fix | [error in earlier] | S27 way 6: «E/I = 0.5 Ω is the loop's» — the loop is 0.064 Ω; 0.5 Ω is the setting over the limit |
| P3 | should-fix | [weakens] | S27's 33 Ω rheostat at up to 2.65 A (rated 2.2 A, safety note 0.95 A) in 1.5–3 % of its winding; only an information line |
| R1 | should-fix | [error in earlier] | S24: voltmeter in series + ohmmeter → uncaught `circuit.no_dc` (18 set-ups the schema offers) |
| R2 | should-fix | [neutral] | the related links are one-sided; the registry test fails on the tree |
| V1 | should-fix | [error in earlier] | S27 Lab part 1, artificial cell, voltmeter across cell + ammeter, moment 0: the drawing says it does not match (2.4·10⁻¹⁷ A) |
| V2 | should-fix | [weakens] | phone label collisions: S25's mixed bench, S24's parallel pair with the ohmmeter and the rheostat |
| D4 | should-fix | [weakens] | the `_dc_balanced` proposal does not fix S27, admits a 1 TΩ node 2.5 V off; a per-node `iabstol` floor does both right |
| P4 | nit | [neutral] | the U(I) line at 1 s has slope −0.1896, not −r(1 s) = −0.1886 (inside the errors; say «within 1 %») |
| P5 | nit | [weakens] | the 60 s shorts leave out up to ~17 K of the cell's own warming (fast R ×0.73); give the size |
| P6 | nit | [neutral] | the drawer's «residuals 8 to 46 mV» omits the ~70 mV at 0 and −20 °C that Explore offers |
| P7 | nit | [neutral] | S24 README/test wording: the fuse «does not clear below 1.235 A» as fact; cold vs warm way-1 numbers |
| R3 | nit | [neutral] | S24's «resistive» check passes by 1.4 %: a cleared fuse ∞ in the second method, 10¹² Ω in the engine |
| R4 | nit | [neutral] | 78 + 21 identical Explore points (S25 input without ammeter, S27 supply × temperature) |
| V3 | nit | [neutral] | «0.00266 pA» drawn on S24's return lead (rounding) |
| W1 | nit | [neutral] | S27's Watch ends with the meters at 0.31 V / 2.72 A while the caption says 0.193 V / 3 A |
| X1 | nit | [neutral] | PR02 ±5 % in S24/S27, ±1 % in S25; the voltmeter's 100 pF in S25 only, unstated in S27 |
| P1, R5, V4, I1, I3 | — | [useful] | every stated number reproduced independently; sizes and cost as stated; every drawing matches its netlist; languages; R-E4a honoured |
| D1, D2, D3 | — | [neutral] | the three framework diffs are correct, and the worlds rely on them correctly |

Counts: 0 errors, 7 should-fix, 9 nits.

**Not checked.**
- No browser was run: the phone findings rest on the implementers' screenshots, and `demo_screens.mjs` with the static
  diff was not executed here.
- The sources' quotations were taken as the engine's modules give them: ISOTAN's curve (−0.24 % at 250 °C), CuZn37's
  0.0017 K⁻¹, the 87V's accuracy table, the E3610A's regulation, PHYWE's ratings. R-E4a verified them.
- The cell's mass and specific heat in P5 are estimates, not sheet values.

CPU used by this review: about 0.3 CPU-h, mostly c00 (the suites) and c05 (the 205 set-ups run headless).
