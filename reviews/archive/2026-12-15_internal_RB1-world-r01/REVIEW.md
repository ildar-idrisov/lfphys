# Review R-W (RB1 build): the world `r01_ab_switch_2d` «When is the Aharonov–Bohm phase acquired? A flux switched during the flight»

**Status: awaiting processing.** Internal review (a subagent that did not write the code), delivered 2026-12-15.
Rules: `../README.md` («Rules for reviewers»). Not processed, not archived by the reviewer.

## Scope (only what is new, owner 2026-11-28)

The new world `visualizations/r01_ab_switch_2d/` — `viz.py`, `engine/bench.py`, `web/view.js`, `locales/en.json`,
`locales/ru.json`, `README.md`, `README.ru.md`, `tests/test_r01_ab_switch_2d.py`, `tests/r01_screens.mjs` — and its
line in `visualizations/player/assets/news.json`, against the RB1 design `lfphys/sources/explore_RB1_2026-12-14_design.md`
(§0, §1 R01, §4, §5 with the owner's answers of 2026-12-15 in `AGENTS.md` §1, §6), `AGENTS.md` §1 and §3,
`visualizations/RULES.md` (§8, §10) and the claims of step W's notes (`final.md`, `progress.md`, `shared_texts.md`).
The engine (R-E1, `archive/2026-12-15_internal_RB1-engine-R01/`) is not reviewed again; only its use is checked. r12 is
not reviewed except where r01 relies on it.

## Environment

* Code: a snapshot = `git archive HEAD` (019b876) + the uncommitted world folder and `news.json` as of 2026-12-15
  18:39 UTC; their sha256 in `reviewed_files.sha256` (re-checked against the working tree at the end: unchanged). The
  integrator was editing other shared files (`pages.yml`, the framework tests' tables, `u32_double_slit/viz.py`) in
  parallel; those are not reviewed.
* Build: step W's private full build of the world (recordings and the three atlases), **read, not rebuilt**. Its
  `index.json` names the code hash `bb0982ddb3ca`, which is the snapshot's own `registry.code_hash("r01_ab_switch_2d")`
  (`out/code_hash_gap.txt`), so the build is of the reviewed code (the builder's snapshot of the build also equals it,
  READMEs aside). Atlas keys: switch `5544991369cf6a5a`, ramp `8ca8671d69d70054`, real `d27d5f93577f487c`.
* Docker image `lfphys-viz` (CPU, `LFPHYS_NO_GPU=1`, `OMP_NUM_THREADS=1`), `--cpuset-cpus 0-3`, `--memory` ≤ 6 GB,
  containers `lf-rb1-rw-*`, the repository read-only; steps over 2 min under the host's shared lock with its gate
  (`scripts/heavy.sh`). Runner `scripts/run.sh <name> <snapshot> <review dir> [<build's recordings>] -- <command>`.

| script | output | what |
|---|---|---|
| `scripts/read_build.py` | `out/read_build.txt` | every number the README, the captions and the screens quote, read from the build: the recordings' results, captions, bins, checks; every atlas point's family, readings, curves, checks; «Real interferometers»' frames |
| `scripts/checks_li_use.py` | `out/checks_li_use.txt` | the world's use of the line-integral reference by an **independent closed form** (integration by parts of a step or a ramp against Θ = sign κ·atan(τ/h) per straight piece, mpmath, nothing of `ab_line_integral` used): (A) every stored F_li, V_li and reading of every atlas run; (B) the real interferometers' curves at the built delays, and the largest gaps on a dense grid of delays |
| `scripts/checks_schedules.py` | `out/checks_schedules.txt` | the schedules no test runs: a switch off and a static flux through the run in time and through the family (the builder's switch-off bug: siblings); where the screens' knots fall inside their steps |
| `scripts/code_hash_gap.py` | `out/code_hash_gap.txt` | r01's, r12's, r13's code hashes on the snapshot and with r12's `engine/apparatus.py` one comment line longer (an overlay mount) |
| `scripts/code_hash_fix_check.py` | `out/code_hash_fix_check.txt` | the proposed fix `proposals/code_hash_world_imports.diff` (patched `registry.py` mounted over the snapshot's): static against run-time world imports for every world, and the hashes with r12 plain and edited |
| `pytest r01_ab_switch_2d/tests` | `out/tests_fast.txt`, `out/tests_atlas.txt` | the world's tests without and with `LFVIZ_R01_ATLAS` (the build) |

## Summary

| # | severity | where | finding |
|---|---|---|---|
| W-1 | error | `engine/bench.py` `real_curves` (161 uniform delays), `viz.py` `RealSimulation.frame` (`gap_*`), README EN/RU §5 | the delays miss the 17 ps between the emission and the passage of the 100 eV point projection with the 3 ps switch: the readouts «line integral − no change» and «− emission» and the README's cells say 0.00025 where the curves' own functions give 1.0 (a switch 4 fs after the emission: F_LI 0.99984, emission 0); every pulse row's flight-average gap is 0.02–1 % low |
| W-2 | should-fix | `server/lfviz/registry.py` `_code_files` (r01, r13) | r12's files, whose code r01 runs (`apparatus`, `Simulation`, `_pair`, the estimator), are not in r01's code hash: an edit of r12 leaves r01's key `bb0982ddb3ca` as it is (shown), so stale recordings, atlases and live points would be served as current; a ~30-line static import scan fixes it for r01 and r13, at no extra rebuild now |
| W-3 | should-fix | budget: `site/atlas.py`, «Real interferometers»' control, CI's record job | 2.9 h of wall here against the brief's ≤ ~2 h; CI runners have differed by 2.8× (STATUS V55), which puts r01 at ~8 h against the job's 340 min. The default point before the pool costs 24 + 15 + 16 min; «Real interferometers»' d = 8λ family is «Switch time»'s σz = 2.5λ, Φ₀/4 point bit for bit (computed twice) |
| W-4 | should-fix | `tests/test_r01_ab_switch_2d.py` (7 of 13 tests), `.github/workflows/pages.yml` | the tests of the built atlases and of the captions' numbers skip in CI (no `LFVIZ_R01_ATLAS`; the record job runs no test), and they take files by glob order, not by the key the code expects |
| W-5 | should-fix | `viz.py` check `real_closed`, `test_real_interferometers_closed_forms` | the screen's closed-form check tests `shift_straight` (two straight paths through the whole flight), which no drawn curve uses; the drawn curves (`LI.shift` along source → flux → detector) are checked against nothing at the pulse rows, where d/2v matters |
| W-6 | should-fix | `engine/bench.py` `REAL_SETUPS`, `REAL_SWITCHES`; README EN/RU | source values relabelled: Wang et al.'s «pulses … as short as 3 ps» (in a waveguide, not an enclosed flux) became «3 ps rise» of a held switch; Bach's and Becker's source/detector distances are the design's estimates, unmarked («estimates marked as such in their names» is not so); Bach's 280 nm is the arXiv v1 value (published 272 nm) |
| W-7 | should-fix | `viz.py` `CAPTIONS_BEFORE` (and `CAPTIONS_QUANTUM`), `ru.json`, README EN/RU §3 | «what is missing is the induced field's 1/r tail the packet felt before the switch»: there is no field before the switch; the deficit is the winding already made, d/(2πD), the kick being at the switch. Also «drift through a period» (the drift is 0.11 → 0.86) |
| W-8 | should-fix | `viz.py` `RunSimulation` (r12's `SplitOperator` on the device the backend picks) | on a server with a GPU the run in time (▶ Compute live) runs the driven operator's GPU path, «written, not run on a GPU» (design §6), while its three references run on the CPU; its cost estimate prices those references at the GPU rate (×16 too low) |
| W-9 | nit | `web/view.js` `famMain`, `viz.py` `_curves`, approximations | the «Switch time» curves step at the packet's preparation (−4.5 d/v at σz 2.5λ and 5λ: the line integral 0.965 → 1, «no change» and «emission» 0 → 1), unmarked; the instantaneous preparation is not among the stated idealisations |
| W-10 | nit | `viz.py` `RunSimulation._r01_result` / `_end_rule` | the run in time's leftover check omits its own companion run, whose F is the error shown |
| W-11 | nit | `web/view.js` `realMain`; `ru.json` | the labels «emission», «passage», «detection» are computed and never drawn (three unlabelled dashed lines); «emission» is not in r01's own catalogue |
| W-12 | nit | `viz.py` `VIZ["teaser"]`; `bench.Family.analyse` | the teaser states a computed result as fact; F is taken on the branch nearest the line integral's (a departure > 1/(2s₁) could not show; measured ≤ 0.034) |
| W-13 | nit | `engine/bench.py` | the docstring cites `tests/test_r01_bench.py` (no such file); `branch_step`'s `+1e-9` can put a branch just after a knot (not hit: the screens' knots are ≥ 0.027 of a step from a boundary) |

**Counts: 1 error, 7 should-fix, 5 nits.**

## Verified (no finding)

* **Branching is real and right.** `test_a_branched_run_is_the_run_from_the_start_bit_for_bit` compares a run branched
  from the run without flux with the same run made from t = 0 for 120 steps past the branch (ψ, the screen's flux, the
  arrival bins and the absorbed probability `array_equal`); it passes here (`out/tests_fast.txt`). The atlases use the
  same `make_branches`. **Siblings of the switch-off bug**: none. `branches_from_none` lets only a profile that is 0
  before its first knot and at t = 0 branch; the families' specs are switches on and linear ramps only (both 0 before
  their knot); the run in time (Watch, ▶ Compute live) never branches; the companions branch from `none_c` on their own
  step 2 dt. Checked (`out/checks_schedules.txt`, tiny geometry, Φ₀/4): the switch off starts at step 0 («from the
  start»), the switch on and the ramp branch at steps 329 and 267; F(on) + F(off) = 0.99551 against the static run's
  0.99728 (the line integral: 1 exactly); the run in time with «off» and with «static» gives the family's F to
  9.5×10⁻¹² and 1.1×10⁻¹¹, every check ✓. The design's switch-off row is reproduced in step W's `off1` output (0.50885,
  README §1), and every other row of README §1 is in its `b1` output to the printed digits.
* **One common end per family** (`core.quantum.run_family.common_end`, `check_leftover` at 10⁻⁴): every built point's
  leftover 8.5×10⁻⁷ … 3.2×10⁻⁵, the Watch recordings' 3.5×10⁻⁷ … 2.7×10⁻⁵ (`out/read_build.txt`); the test checks that every
  member ends within one of its steps of `t_end`.
* **The passage** t_p = −z_src/v₀ (the packet's centre at the plate's middle plane at the mean speed) is D-R01's
  prototype's definition (`r01_tdab.py`: `t_pass = -geo.z_src / AP.V0_SPEED`), which is why the design's §1.3 table is
  reproduced to its digits; at the real scale t_p is the slanted path's hypot(d/2, L_s)/v, consistent with those paths.
  The axis measurable `ts_dv` is (t_s − t_p)·v/d with v = v₀.
* **«Packet's start before the plate» and the refusal**: the lead only moves the start farther (σz = 10λ keeps r12's
  start, t_p = 5.875 d/v); `check_schedule` refuses a first knot < 0 in `check_params` (run) and in `Family` (a refused
  point); tested. With 4.5 d the earliest switch (−4 d/v) and the slowest ramp (8 d/v, starting at −4 d/v) are 0.5 d/v
  after the preparation.
* **The line-integral reference is used correctly.** Every stored F_li, V_li and literal reading of every run of all 10
  atlas points equals the independent closed form on r12's bench paths (the screen row z_L = 30.000, v₀, t_emit = 0,
  the run without flux's arrival bins and weights) to ≤ 4.9×10⁻⁷ (F; the 7-digit storage) and ≤ 5.2×10⁻⁸ (V, readings)
  (`out/checks_li_use.txt` A). At the real scale the engine's curves equal the closed form along source → (∓d/2, 0) →
  detector to ≤ 3.0×10⁻⁸ at all 12 × 161 delays (B); the error of W-1 is the sampling, not the function.
* **The four readings' comparison**: as the design (§1.1, §6) and R-E1/P-E1 define them; the «no change» reading with
  Singleton & Vagenas's quotation restricted as P-E1 checked it, in README EN/RU and the readings' labels.
* **Numbers in the texts against the build** (`out/read_build.txt`): README §2 (4 rows, incl. the errors 1.7×10⁻⁴,
  8×10⁻⁶, 3×10⁻⁷, 1.3×10⁻⁵), §3 (6 rows × 5 columns, the bullets' ranges 0.009–0.034, 0.86–0.96, 0.22–0.27, 0.95–0.96,
  0.001–0.009, 0.14–0.53, 0.12–0.39, the dip 0.88), §4 (10 rows, ≤ 1.3×10⁻⁴, −0.012 → −0.006), §5 (6 rows × 10 cells:
  equal to the build — but see W-1) and the captions (0.52, 0.14, 0.56, 0.12; 0.014, 0.015, 1.000; 0.941, 0.945:
  `test_built_recording_captions` passes, `out/tests_atlas.txt`); each result message comes at 24.2–24.8 played
  seconds, before the caption at 26 s that quotes it (rule 3). EN and RU READMEs carry the same numbers and claims.
* **Wording** (Q3): every result tagged as a hypothesis in README EN/RU, `purpose`, the help and the checks' notes; no
  «first»/«впервые» claim, no «settles» (only the owner's rule quoted); «the owner», no gendered pronoun for a person;
  terms as r12's (the companion, the Bohm trajectories, slits A/B).
* **UI against the RULES**: three axis screens, every control a compound select (no off-grid value; a point is 15–60 min
  of CPU), no Lab work (research), the full player keeps r12's scene with the panel «Flux and fringes»; every msgid of
  `view.js` and of the Python files resolves in the merged catalogues (r01's own or r12's, r13's, u37's, u46's, the player's;
  «{x:g} λ» and «Φ₀/4» are language-neutral); the help's three paragraphs describe the model and the hypothesis status.
* **`news.json`**: `"r01_ab_switch_2d": null` in `new`, as RULES §9 «New worlds and screens» asks until the deploy.
* **Tolerances against other CPUs**: the bit-for-bit test compares two routes in one process; the other tests use 10⁻⁴
  (run against family), 2×10⁻⁶ (a message against its frame), 10⁻⁹–10⁻¹² (closed forms); the captions' rounded values
  are ≥ 1.5×10⁻⁴ from a rounding boundary. No tolerance at round-off level.
* **CI time** (`out/tests_fast.txt`): 6 passed, 7 skipped in 224 s on four shared cores of the i9-9900K, 192 s of it the
  run-in-time test (mostly r12's Bohm ensemble and its 100 control particles); with the framework's tables (step W: the
  dynamic i18n test 98 s, restore and checkpoint 43 s) about 6 min in the shard «u4 r0 r1 p0» — acceptable.

## Findings

### W-1 (error) «Real interferometers»: the delays miss the point projection's passage; two README cells and two readouts are wrong

`bench.real_curves` samples the delay of the switch's start at `REAL_N` = 161 points uniformly from −1.2·rise to
t_d + 0.2·max(t_d, rise), and `RealSimulation.frame` reports each reading's «largest difference of F» as the largest
difference **at those 161 delays**. For the 100 eV point projection the passage is t_p = 16.9 ps after the emission and
the grid's step is 127 ps (`out/read_build.txt`: steps 25.8–501 ps for the pulse rows). With the 3 ps switch every delay
between the emission and t_p − 3 ps puts the whole flux on before the passage but after the emission: the line
integral gives F ≈ 1, «emission» and «no change» give 0. None of the 161 delays falls there:

| point projection, 3 ps | built (`gap_*`, README) | dense delays (`out/checks_li_use.txt` B) | the engine's own functions there |
|---|---|---|---|
| no change | 0.0002477 | 1.0 | t0 = −3.0 ps (the ramp still rising at the emission: the reading takes the flux before it; any t0 between 0 and ~13 ps gives the same): F_LI 1.000000, reading 0 |
| emission | 0.0002477 | 0.9998 | t0 = +4.0 fs: F_LI 0.999839, reading 0, difference +0.999839 |
| flight average | 0.9924 | 0.9965 | t0 = 36.9 ps: −0.996478 |

The screen's readouts «Largest difference of F: line integral − flux at emission» (one of the four shown) and the
README's row (EN/RU §5: «0.00025, 1.0, 0.00025, 0.99») therefore say that the emission reading agrees with the line
integral to 2.5×10⁻⁴ for this set-up, where it differs by the whole static shift — the opposite statement. The plot
cannot show it either: at 20 ns of x range the 17 ps window is inside one sample. The other rows' sampling errors are
small but one-sided: every pulse row's flight-average gap is low (Tonomura 0.6175 against 0.6222, Becker 60 keV 0.6176
against 0.6237, Becker 300 keV 0.6177 against 0.6236, Bach 0.5125 against 0.515, the biprism 0.4943 against 0.4944); and
the drawn pulse curves interpolate a 3 ps step linearly over 26–501 ps.

**Fix.** Sample the delays where the curves change: the uniform grid plus dense windows of ±(rise + 20·d/2v) around 0,
t_p and t_d (the script's grid: 1500 per window), and report the gaps from those (or from the closed forms' extremes:
the readings are piecewise linear in the delay, the line integral monotone). Draw the delay on an axis that shows the
emission–passage interval (a log axis of the delay after the emission, or a second, zoomed panel around t_p). Correct
the README cells (EN/RU): point projection, 3 ps: «1.0, 1.0, 1.0, 1.0» (flight average 0.997), and the pulse rows'
flight average 0.62 (unchanged at two digits), biprism 0.49, Bach 0.52 (0.515). A test of the readouts against the
dense sup (W-5). Changes `engine/bench.py` (and the view's axis): re-keys the whole world.

### W-2 (should-fix) The code-hash gap: r12's files are not in r01's (and r13's) code hash

`registry._code_files` hashes the world's folder, the lfviz package and the engine. r01 runs r12's code: `viz.py`
subclasses `r12_double_slit_2d.viz.Simulation` (its constructor, grid, absorbers, companion, `_pair` pattern, checks,
packet start, `_t_end_estimate`, `_companion_step`), `engine/bench.py` subclasses r12's `apparatus.Geometry` and uses its
`plate`, `absorbers`, `fringes`, `time_unit`; `web/view.js` imports r12's view. Demonstrated (`out/code_hash_gap.txt`):
with one comment line added to r12's `engine/apparatus.py`, r12's hash changes (94e8a240c0d3 → f492cc407ce8), r01's
(`bb0982ddb3ca`) and r13's (`5b4ef64c0f8c`) do not, although the server itself already knows both depend on r12
(`runs._world_deps`: `['r12_double_slit_2d']`).

Consequences of an r12 edit that changes what a run computes (a plate, the estimator, `_pair`, the Bohm control): r01's
recordings and atlases keep their keys, so `plan.py` calls them present, CI's record job restores them from the cache
(key = the world's key) and the site serves results of the old r12 under the new code's name; the live points' key
(`code_hash_current`) does not move, so `atlas_live`'s cache serves stale points; `sitelib.check_unchanged` does not
watch r12 during a batch build. Checkpoints are not affected (`checkpoint.code_files` hashes the loaded modules), nor is
the server's reload (`RunManager.viz` follows `_world_deps`). Nothing is stale today: the build ran on the current r12
(F2's edits were before it). r13 has had the same gap since 2026-10-28.

**Fix (smallest correct, `proposals/code_hash_world_imports.diff`, about 30 lines).** `registry.world_imports(viz_id)`
reads the world's own `*.py` (tests excluded) as text, without importing anything (a batch build hashes before it
imports), and collects `from|import <world id>` statements transitively; `_code_files` adds those worlds' `*.py`.
JavaScript imports are left out on purpose: a view computes nothing, and r12's view declarations are not r01's
(including them would re-key r01 on every r12 help-text edit, as F2's of 2026-12-15). A `VIZ["depends"]` field would
need the world imported before hashing, so the static scan is simpler and automatic (rule 15). Checked with the patched
`registry.py` mounted over the snapshot (`out/code_hash_fix_check.txt`): the static imports equal `runs._world_deps` for
every world (r01 → r12, r13 → r12, none elsewhere; among the test fixtures u96 and u97 → s98, r98 → u98 would be
covered too), r01's hash moves with the r12 edit (1f8b938f8d6c → 18b255d89b83), r13's too (c6f097cc7c9a →
c027c0c6391d), `code_hash_current` equals `code_hash`, and a world without imports keeps its list of files. Add a test
in `tests/test_code_hash.py`: static against run-time imports for every world, and an edit of an imported file changes
the importer's hash.

**Re-keying cost.** `registry.py` is in every world's hash, so the change re-keys every world's recordings and atlases
and the committed toy fixtures — but step E's engine edits (019b876, after the last deploy a3c067d) already re-key all of
them (design §6, «Tests»): landed before this deploy's rebuild it costs no extra CI build. r01 is not published, so its
key change costs only a local verification rebuild. The alternative without a framework change (a `.py` in r01's folder
pinning the sha256 of r12's files, checked by r01's test) re-keys r01 only, but must be done for r13 too and maintained
by hand.

### W-3 (should-fix) Budget: 2.9 h here, no margin for a slow CI runner; what can be cut

Measured by step W (`final.md` §4): recordings 26 min (one process), «Switch time» 86 min (the default point alone
24 min, then a pool of four for 62 min, bound by the σz = 10λ points), «Ramp» 31 min and «Real interferometers» 32 min
(two points each, the default alone, then the other), **2.91 h**; 5.45 h of CPU. The design's ~1.2 h counted one run per
point; the brief's limit is ≤ ~2 h on the slow 4-CPU runner. The builder's «on a runner 1.5 times slower ~4.4 h, within
the job's 340 minutes» leaves 22 % margin; CI runners have differed by **2.8×** (`STATUS.md` V55: u45's record of
1b8083c ran out of the 340 min «on a runner about 2.8 × slower than the one before»), which would put r01 at ~8 h.

The builder's options:
* **(a) the default point inside the pool** (framework, `site/atlas.py`): the default point is computed in the parent
  before `_Points` starts the pool only because its header is the base; the pool can be started first (the default
  submitted with the others, or computed by the parent alongside jobs − 1 workers) and the packing, which needs the base,
  left as it is. Saves ~24 + 15 + 16 min (→ ~2.0 h here), the same bytes (`test_points_in_several_processes_are_the_same_bytes`).
  `site/atlas.py` is in `RECORDER_FILES`, so it re-keys every recording and atlas — which step E's engine edits do
  anyway (W-2): free if it lands in this deploy. **Recommended.**
* **(b) companions only at the passage**: a companion run is ~0.7 of a main run (1.44× the points, half the steps), so
  dropping 2 of 4 saves ~9 % of a family (the builder's ~15 % is an estimate) and narrows the error estimate to one
  switch time. Not recommended.
* **(c) drop σz = 10λ**: removes the critical path but also the packet-length trend the README reports (V/V₀ 0.87 at
  σz 10λ, the whole-quantum family that never loses contrast); a deviation from the design's §1.7 grid needing the
  owner's go. Not recommended.
* **(d) L = 20λ**: changes r12's geometry and voids the reproduction of the design's §1.3. Not recommended.

**Without a framework change the default point's cost is not avoidable**, only reducible: by a cheaper default (σz =
2.5λ for «Switch time», ~−8 min, but the screen then opens on another packet than Watch's) or by fewer points. One such
cut is free of loss: **«Real interferometers»' d = 8λ point recomputes «Switch time»'s σz = 2.5λ, Φ₀/4 point bit for
bit** (`out/read_build.txt`: the same F 0.95712 … 0.00119, V/V₀, F_err 9.47×10⁻⁵): either show d = 4λ alone there
(pointing to the «Switch time» point for 8λ) or replace 8λ by 16λ, which extends the d trend the screen argues from
(the design's 0.042 → 0.012 → 0.0016 at d = 4, 8, 16λ) at a higher cost. Beyond that, CI-side: the record job's open
remedy for u45 and r14 (`STATUS.md` V55: the heaviest atlases in matrix entries of their own) would bound r01's job by
its largest atlas. With (a) alone the world is ~2.0 h here and ~5.6 h on a 2.8× runner, still at the limit.

### W-4 (should-fix) The built-atlas tests never run in CI, and do not check the key

Seven of the world's thirteen tests (`test_built_atlases_end_with_every_check` ×3, `test_built_switch_atlas_against_the_readme`,
`test_built_recording_captions` ×3) skip without `LFVIZ_R01_ATLAS`. CI's viz-tests run before the record job (`needs`),
and the record job runs only `site/record.py`; so the checks of every built point, the README's numbers and the Watch
captions' numbers (fixed text in `viz.py`) are never tested where the published recordings are made. They pass on the
private build (`out/tests_atlas.txt`: 7 passed in 0.66 s). They also read `sorted(folder.glob("atlas.*.json"))[-1]` and
`sorted(folder.glob(f"{rid}.*.lfrec.gz"))[-1]`: the lexicographically last hash, not the file of the key the code
builds, so a stale file left beside a current one is tested as current (s24, s25, s27, s32, s36 read the build «when it
is there with the key the code would build»). r14's tests have the same gap (open since review EX3-lines T1).

**Fix.** Select the files through `index.json` and the registry's expected keys (`plan.py`'s), and fail, not skip, when
`LFVIZ_R01_ATLAS` is set and the key is missing; in the record job, after `site/record.py`, run
`LFVIZ_R01_ATLAS=/rec python3 -m pytest -q -k built r01_ab_switch_2d/tests` (and r14's with `LFVIZ_R14_ATLAS`): under a
second. Test files are outside the code hash: no re-key.

### W-5 (should-fix) The real scale's closed-form check tests a function the screen does not draw

`RealSimulation.after_header` checks `LI.shift_straight` (two straight paths through the whole flight) against
1/2 − arctan(2v·1 ns/d)/π for the biprism, and says so («the curves drawn take the paths from the source to the
detector»); `test_real_interferometers_closed_forms` checks the drawn curves only for the biprism's 10 ns coil, against
«the ramp's value at the passage» to 10⁻⁴ — a regime where d/2v plays no part. No check reaches the curves drawn at the
pulse rows, where the Lorentzian's half-width d/2v (4–134 fs) shapes the 3 ps ramp's corners (4.5 % of the rise at the
biprism). An exact closed form exists for every row: for a linear ramp on a straight piece, ∫ s dθ = [sΘ] − (1/R) ∫ Θ dt
with Θ = sign κ·atan(τ/h) and ∫ atan(τ/h) dτ = τ atan(τ/h) − (h/2) ln(h² + τ²); `scripts/checks_li_use.py` implements it
and agrees with the engine to ≤ 3.0×10⁻⁸ at all 12 × 161 delays. **Fix:** the screen's check at the shown set-up on the
drawn curve (a few delays across t_p) against that closed form, and the test over all 12 rows including the readouts'
largest differences (W-1). Re-keys the world (`viz.py`) if the check moves into it.

### W-6 (should-fix) Real devices' values: a pulse duration used as a rise, estimates unmarked

* `REAL_SWITCHES["pulse"]`: «photoconductive switch, 3 ps rise (Wang et al. 2008)». The source's words, as the design
  quotes and checked them (§1.4), are «pulses of up to 20 A and as short as 3 ps», with the design's note «a waveguide,
  not an enclosed solenoid»: a pulse duration of a current in a waveguide, which the world turns into the rise of an enclosed flux that
  then stays on. The approximations say «the switch a linear ramp of its rise (a real coil follows its L/R and its
  driver)», which does not cover a pulse. The conclusion stands either way (a faster edge, ~1 ps, still gives a ratio
  ≥ 7), but the label attributes a number to the source that it does not give.
* `REAL_SETUPS`: the design's table (§1.4, `r01_scales.py`) marks every source → flux and flux → detector distance as an
  estimate; the labels mark «(estimate)» for the biprism, Tonomura and the point projection, «(d estimated)» for Becker,
  nothing for Bach. The readouts t_p and t_d, and the «detection» and «emission» gaps of the coil rows, follow from these
  distances. The README's «estimates marked as such in their names» is therefore not so for Bach and Becker.
* Bach et al.'s d = 280 nm is the arXiv v1 geometry (50 nm slits 280 nm apart); the design's Appendix B notes the
  published one, 62 nm slits 272 nm apart. As a scale only this changes nothing material, but «Bach et al. 2013» should
  name the version.

**Fix:** labels «photoconductive switch: a 3 ps current pulse's edge as a held switch (Wang et al. 2008; a waveguide, not
an enclosed flux)», «Bach et al. 2013 (arXiv v1): … distances estimated», «Becker et al. 2019: … (d and distances
estimated)», an approximation line for the pulse, the README sentence and its RU. Re-keys the world (`bench.py`).

### W-7 (should-fix) The `before` caption misstates the physics; two smaller caption points

* `CAPTIONS_BEFORE[1]` (and README §3's «[useful] The time that matters …», EN/RU): «what is missing is the induced
  field's 1/r tail the packet felt before the switch» / «недостаёт того „хвоста“ 1/r индуцированного поля, который
  пакет почувствовал до включения». Before the switch there is neither A nor an induced field; the induced field acts
  only at the switch, as the kick −qΔA ∝ 1/r at the packet's place (still before the plate). What is missing is the part
  of the paths' winding about the tube already made before the switch, 1 − F ≈ d/(2πD) at a distance D (the design §6;
  the `after` caption says it the right way: «Only the part of the paths' winding round the tube still to come
  counts»). Proposed: «… what is missing is the part of the paths' winding round the tube made before the switch, about
  d/(2πD) for the packet's distance D then».
* `CAPTIONS_QUANTUM[3]`: «Sorted by arrival time the fringes … drift through a period» / «смещаются на период». The
  recording's own bins (`out/read_build.txt`): F 0.11 → 0.86 between the 5 % and 95 % of the arrivals, 0.05 → 0.90 over
  the drawn bins: «through most of a period». (V/V₀ per bin 0.947–1.011 does support «stay sharp».)
* `CAPTIONS_QUANTUM[1]`: «from now on the tube's vector potential acts on it — the induced field pushes the two paths …»:
  the push is the switch's instant kick («at that moment the induced field kicks the two paths …»).

Changing the captions changes `viz.py` and the recordings' keys (captions are in them): re-keys the world.

### W-8 (should-fix) The run in time on a GPU server runs an untested path, and prices its CPU references wrongly

`RunSimulation` keeps r12's `self.prop = S.SplitOperator(H, dt, track_absorbed=True)` (and r12's companion on the same
device), so on a server whose backend has a GPU (the owner's host, GPU 0) ▶ Compute live of r01 evolves the main run
and its companion with the driven split operator's GPU path, which the design's §6 records as «written, not run on a
GPU» [neutral]. Its references (`B.Member`: `force_cpu=True`) run on the CPU, so F's zero (the run without flux) and
its subject come from different devices, and `cost_estimate` multiplies every grid step by `V12.RATES[self.prop.device]`
— on a GPU 1.9×10⁻⁸ s per point and step also for the references' ~5.4 of the ~8.9 grid steps per pair, which run on
the CPU at 3.0×10⁻⁷ (×16): about 60 % of a run's grid work priced 16 times too low (the recording `quantum_switched`,
all on the CPU, took 628 s). Recordings, atlases and CI are not
affected (`LFPHYS_NO_GPU=1`). **Fix:** run the whole run in time on the CPU until the driven GPU path has a test on GPU
0 (a `force_cpu` hook in r12's constructor, or r01 rebuilding `prop` and `comp` with `force_cpu=True` before the packet
is put), or add that GPU test; price the references at the CPU rate. Re-keys the world (`viz.py`).

### W-9 (nit) The curves' step at the preparation is unmarked; the preparation is not listed as an idealisation

The «Switch time» plot spans −5 … +5 d/v. At σz = 2.5λ and 5λ the packet is prepared at −4.5 d/v, so the line integral's
curve jumps from 1 (a switch before the preparation: a static flux) to 0.965 (d/(2π·4.5d) = 0.035) and «no change» and
«emission» from 1 to 0 between −4.5 and −4.375 d/v (`out/read_build.txt`), with no run there and no mark. The step is the
model's (a packet prepared instantly in the flux of t = 0, 4.5 d before the plate; a real source emits from far away),
stated in README «The schedule» but not in `APPROX_COMMON` or «What stays an idealisation». **Fix:** draw the preparation
(a dashed line «packet prepared» at −t_p·v/d) or start the curves there, and add the idealisation (EN/RU). Re-keys.

### W-10 (nit) The run in time's leftover check omits its companion

`_end_rule` waits for the companion (`"comp"` is among the norms), but `_r01_result`'s `res["leftover"]` (the check
«One common end … the largest of the runs») has the references and the run, not `psi_c`, whose F (`F_err`) is the error
shown. Add `"comp": self.comp.norm(self.psi_c)`. (The rule itself is a re-implementation of C4 sampled every 25 pairs,
so the times to 10⁻⁴ are up to 50 steps late; harmless, worth a comment.) Re-keys.

### W-11 (nit) Three labels of «Real interferometers» are never drawn

* `realMain` builds the pairs `[0, t("emission")]`, `[t_p, t("passage")]`, `[t_d, t("detection")]` and draws only the
  dashed lines: the labels are never drawn. «emission» is also the only msgid of `view.js` missing from r01's own
  `ru.json` (it resolves through u37's entry in the merged catalogue).

Drawing them changes the view and re-keys the world; the catalogue entry does not.

### W-12 (nit) Hypothesis wording of the teaser; the branch of F

* `VIZ["teaser"]`: «Switch the flux as the packet passes: the fringes move by half the static shift and lose contrast,
  as the line integral along the paths says» — a computed result stated as fact on the start page (Q3: every claim a
  hypothesis); «… in this world's runs (a hypothesis)» or similar. Re-keys (`viz.py`).
* `Family.analyse` takes every run's F on the branch nearest the line integral's (stated in the README). A departure of
  more than half a period of F (1/(2s₁): 0.5 at Φ₀) could not appear; measured departures are ≤ 0.034, so nothing is
  hidden now, but the comparison is anchored on the reference. Putting the family's own F on a continuous branch from
  the static run (as the line integral's) and comparing afterwards would not be.

### W-13 (nit) `engine/bench.py`

* The module docstring says the branch «changes no bit (``tests/test_r01_bench.py``)»: the test is in
  `tests/test_r01_ab_switch_2d.py`.
* `branch_step` = floor(k/dt·(1 + 10⁻¹²) + 10⁻⁹) puts a knot less than ~10⁻⁹ of a step below a boundary on the next
  step, after the knot (the branch then skips that sliver of the switched schedule). Not hit by the screens: their knots
  are ≥ 0.027 of a step from any boundary (`out/checks_schedules.txt` S3). Re-keys if edited.

## Answers to the six questions

1. **Physics and fidelity**: as designed and verified above, except W-1 (a sampling error at the real scale), W-5 (the
   real scale's check), W-6 (two source values relabelled), W-8 (the GPU path) and W-9 (an unmarked model step). The
   branching test is real; no sibling of the switch-off bug; one common end and its leftover check per family; t_p as
   the design's prototype; the new lead and the refusal work; the line integral and the readings are used as the engine
   defines them (to the closed form's 5×10⁻⁷).
2. **Texts**: numbers equal the build everywhere (W-1's two cells equal the wrong build); EN = RU; hypothesis wording
   kept except the teaser (W-12); W-7's physics wording.
3. **Tests**: they test what they claim; tolerances well above round-off; 7 of 13 silently skip in CI (W-4); CI time
   ~6 min with the framework's tables.
4. **Code hash**: W-2, with a checked ~30-line fix that costs no extra rebuild if it lands with step E's re-keying.
5. **Budget**: W-3; (a) is the effective and, now, free lever; the default point is not avoidable without it.
6. **UI and i18n**: as the RULES; W-11's undrawn labels.

## Which fixes change the world's code (and so re-key its recordings and atlases)

Any edit of a `.py` or `.js` in `r01_ab_switch_2d/` (comments and docstrings included) re-keys every r01 recording and
atlas (2.9 h here): W-1 (`bench.py`, `view.js`), W-5 (if the check moves into `viz.py`), W-6, W-7, W-8, W-9, W-10,
W-11 (the view), W-12 (the teaser), W-13. They should be done together, before the integrator's build (r01 is not
published; CI's record job builds it anyway). W-2 (`registry.py`) and W-3 (a) (`site/atlas.py`, in `RECORDER_FILES`)
re-key every world, which step E's engine edits already do for this deploy. W-4 (tests, CI workflow) and the README /
`ru.json` text corrections change no key. Step W's open item 5 (the poster frame at ~10 s) can ride with the re-key.
