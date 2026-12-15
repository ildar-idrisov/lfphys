# Response to internal review R-W: the world `r01_ab_switch_2d` «When is the Aharonov–Bohm phase acquired? A flux switched during the flight»

**Processed 2026-12-15** by step P-W of the RB1 build, which wrote neither the review nor the world it reviews
(`reviews/README.md`, `AGENTS.md` §3 rule 6). The review text and its scripts are kept as delivered. Paths below are
from the repository root; «the world» is `visualizations/r01_ab_switch_2d/`. Status tags as `AGENTS.md` §3 rule 11:
[useful] / [neutral] / [weakens] / [error in earlier]. Every number of the world stays a hypothesis until someone else
reproduces it (rule 11); the numbers here are this processing's private rebuild.

## How it was checked

- Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`), run as the user, cpuset 0–3, containers stopped by name; every
  step over 2 minutes under the host's shared heavy lock with its gate (MemAvailable ≥ 24 GB, 1-min load < 10, io
  pressure < 20); no request carrying a personal identifier (two public pages read: arXiv:0711.3427's abstract and the
  published Bach et al. 2013 article, for W-6).
- **The world rebuilt in full** from the final code (a snapshot of the working tree, `site/record.py --world
  r01_ab_switch_2d --jobs 4`, 12 GB, four CPUs of an i9-9900K): code hash 736cf74bf1d9, the working tree's (the READMEs
  aside); 143.7 min of wall (step W: 174.8), 6.57 h of CPU, 2.79 MB; every check of every recording and atlas point ✓.
  Served by a private server on the final tree, every recording's and atlas's key is the expected one.
- **Unchanged physics, unchanged numbers**: every number of the previous build's recordings (F, V/V₀, the line
  integral's, the errors, the readings) and of all ten atlas points' families compared with the rebuild
  (`compare_builds.py` of this step): identical in every stored digit; only «Real interferometers»' readouts changed,
  as W-1 and W-6 intend.
- The world's tests on the final tree with the built atlas: **16 passed** (216 s; 9 without it, 7 skipped).
- The framework's tests (`test_code_hash`, `test_atlas`, `test_atlas_live`, `test_axis_screens`, `test_headless`,
  `test_recorder`, `test_server_reload`, `test_site_build`, `test_site_registry`) on the final tree: **263 passed, 5
  failed** — the top-level READMEs' generated sections not yet regenerated for r01 (4) and no `docs/images/` picture of
  r01 (1), both the integrator's step; in a private copy after `site/readme.py`, the README tests pass and only the
  picture fails. `test_i18n.py` static and r01's dynamic: 80 passed; `test_restore.py` + `test_checkpoint.py` for r01:
  3 passed. The byte comparisons of W-3 and the hash checks of W-2 under their findings.
- A private copy of the final tree: `site/readme.py` regenerated, `--check` exit 0; `site/build.py` with the rebuild:
  197 files, 13.0 MB; `site/check.py --allow-missing`: 0 failures, 130 warnings (129 other worlds not built here,
  `news.json`'s «new» null for r01 until the deploy). In a browser on a private server with the rebuild, EN and RU,
  1280×800 and 390×844: `tests/r01_screens.mjs` all passed (EN 35, RU 35 checks), `tests/browser/demo_screens.mjs` all passed
  (EN 302, RU 318); `site/posters.mjs --only r01_ab_switch_2d`: 78.7 kB, frame 120 (12 s).
- The engine (`lfphys/lfphys/`) is not touched by this processing; its tests were not re-run.

## Findings

| ID | sev. | decision | files | verified by |
|---|---|---|---|---|
| W-1 | error | **fixed** [error in earlier]: the curves sampled where they change (a window about the emission, the passage and the detection, compressed stretches between them, every corner of a reading), the largest differences taken over denser delays with the corners; the point projection's «no change» and «emission» now 1.0 and 0.9998 (were 0.00025); the README rows corrected EN/RU; the axis stretched about the three events, so the 17 ps between emission and passage are drawn | `engine/bench.py` (`real_segments`, `_real_delays`, `real_curves`), `viz.py` (`RealSimulation`, `real_combos`), `web/view.js` (`realMain`), README EN/RU §5, `locales/ru.json` | `test_real_curves_against_the_closed_form_and_an_independent_search` (an independent dense search of the closed forms: the old readouts would fail it), `test_real_segments_resolve_every_event`; the rebuild's frames |
| W-2 | should-fix | **fixed**: `registry.world_imports` (the review's static scan, with a cache for `code_hash_current` and names of no world ignored); a world's hash covers the `.py` of the worlds it imports, transitively | `visualizations/server/lfviz/registry.py`, `visualizations/tests/test_code_hash.py` | five new tests; the static imports equal `runs._world_deps` for all 41 worlds (with the test worlds); r01's and r13's hashes move with an r12 edit; a world without imports keeps its list |
| W-3 | should-fix | **(a) fixed**: the default point is a pool point, submitted first; the same bytes (four toys and S24, 918 files); measured −31 min (143.7 against 174.8 min). **B** (share the duplicated d = 8λ point) **not done**: it removes the «8λ» choice from the screen. **C** (r01's atlases in separate record jobs) **open → STATUS V57**, trigger: r01's record running out of 340 min on a slow runner (first remedy: re-run the job). **E–G not done** (content: the owner's). CI estimate 147–219 min on the push run's runner | `visualizations/site/atlas.py`, `visualizations/tests/test_atlas.py` | `test_the_default_point_is_computed_in_the_pool_first`, `test_points_in_several_processes_are_the_same_bytes`; the byte comparisons; the rebuild's walls; CI run 49577835515's logs |
| W-4 | should-fix | **fixed in the world** (files by the expected keys, a missing or stale key fails); **the CI step is the integrator's** (`pages.yml` is not this step's file; the text is in the step's notes) | `tests/test_r01_ab_switch_2d.py`, README EN/RU | the built-atlas tests on the rebuild |
| W-5 | should-fix | **fixed**: the screen's check compares every drawn delay of all 12 set-ups with an exact closed form by parts (`bench.li_closed`), not `shift_straight`; the test does the same and checks the readouts | `engine/bench.py`, `viz.py`, README EN/RU, `locales/ru.json` | check `real_closed` ✓ in the rebuild (2.6×10⁻¹²); the test |
| W-6 | should-fix | **fixed**: labels name every estimate; the 3 ps «pulse» relabelled as the edge of a current pulse in a waveguide taken as a held switch, with an approximation line; Bach et al.'s d = 272 nm (the published geometry, checked) | `engine/bench.py`, `viz.py`, README EN/RU, `locales/ru.json` | the sources read (below); `test_real_interferometers_closed_forms` |
| W-7 | should-fix | **fixed**: the `before` caption (the winding already made, d/(2πD)), «through most of a period», «the induced field kicks»; README §3 EN/RU | `viz.py`, `locales/ru.json`, README EN/RU | the recording's bins (F 0.11 → 0.86 between 5 % and 95 % of the arrivals); `test_built_recording_captions` |
| W-8 | should-fix | **fixed, the safe way**: the run in time on the CPU on every server (rebuilt in r12's `_cost_guard` hook before the companion and the packet), priced at the CPU's rate; the GPU path stays unverified (design §6) | `viz.py`, README EN/RU, `locales/ru.json` | `test_the_run_and_the_family_compute_the_same_switch` (devices, the cost, a fake GPU operator rebuilt on the CPU) |
| W-9 | nit | **fixed**: the preparation drawn («packet prepared») on «Switch time» and beside «Real interferometers»; the idealisation in `APPROX_COMMON` and README EN/RU | `web/view.js`, `viz.py`, README EN/RU, `locales/ru.json` | the screen checks; screenshots |
| W-10 | nit | **fixed**: the companion in the leftover; the C4 sampling commented | `viz.py` | the run test |
| W-11 | nit | **fixed**: the three events' labels drawn (on rows of their own where they would touch); «emission» in r01's catalogue | `web/view.js`, `locales/ru.json` | `r01_screens.mjs` (labels inside and apart at every point) |
| W-12 | nit | **fixed**: the teaser says «in this world's runs (a hypothesis until reproduced)»; a family's runs put on their own continuous branch from the static value, as the line integral's, and compared afterwards; per bin and for a single run the anchoring is kept and stated | `viz.py`, `engine/bench.py`, README EN/RU, `locales/ru.json` | the rebuild's F equal to the previous build's in every stored digit |
| W-13 | nit | **fixed**: the docstring's test name; the branch is the last step boundary strictly before the first knot | `engine/bench.py` | `test_a_branch_never_starts_after_its_switch`; the bit-for-bit branch test |
| (W's open item 5) | — | **done**: the poster frame 12 s (the full player's plane shows the transmitted wave's fringes; frames 10, 12, 14 and 20 s compared on the previous build) | `viz.py` | the private poster (`site/posters.mjs`) |

## Finding by finding

### W-1 (error) «Real interferometers»: the delays missed the point projection's passage — fixed [error in earlier]

Reproduced: the previous build's frames read 2.477×10⁻⁴ for «no change» and «emission» at the point projection with
the 3 ps switch (this step's `compare_builds.py`), while the engine's own functions over denser delays give 0.99984
for «emission» at t0 = 0 and 1.0 for «no change» just after t0 = −rise (this step's `real_try.py`), as the review says.
**What changed.** `bench.real_segments` puts a window about each event where a curve changes — the readings while the
ramp crosses the emission (t0 ∈ [−rise, 0]) or the detection ([t_d − rise, t_d]), the line integral while it crosses
the passage's Lorentzian — from rise + m before the event to m after it, m = max(0.2·rise, 20·d/2v), merged with the
next when the stretch between them is shorter than a window; compressed stretches lie between the windows. The drawn
delays (`_real_delays`) are 121 per event in the windows, 24 per stretch spaced geometrically from both ends (the
line integral's 1/(t0 − t_p) tail), and every corner of a reading (both sides of «no change»'s jump at t0 = −rise):
370–418 per set-up. The largest differences (`real_curves`'s `gaps`, the readouts) are taken over denser delays (801
per event, 200 per stretch, the corners: 2 410–2 810 per set-up). The view draws the delay on an axis stretched about
the three events (each window an equal share, the stretches 8 % each, shaded and named), with per-window ticks in ps
or ns and the events' names (W-11). The coil rows merge into one window (one linear axis), except Bach's and the point
projection's (two and three windows).
**Numbers** (README §5 EN/RU, from the rebuild's frames, equal to the closed forms'): the point projection with the
3 ps switch: no change 1.0, detection 1.0, emission 0.9998, flight average 0.9965 (were 0.00025, 1.0, 0.00025,
0.9924); every flight average up to 0.006 higher (pulse rows 0.4944–0.6237, coil rows 0.0668–0.7028); the review's
dense search (its `checks_li_use.txt` B) reproduced within 3·10⁻⁴ in every cell (the coil rows' flight averages
slightly higher here: a denser search), Bach's row aside (its d changed, W-6).
**Test that would have caught it**: `test_real_curves_against_the_closed_form_and_an_independent_search` — for all 12
set-ups and switches, the frames' readouts against an independent search of the closed forms (4 001 delays uniform
over the flight, 3 001 about each event over rise + 50·d/2v, 300 geometric in the tail after each, the jump's two
sides), to 2·10⁻³; the point projection's «no change» and «emission» > 0.999. The first build's readouts (2.5·10⁻⁴)
fail it.

### W-2 (should-fix) The code-hash gap — fixed

`registry.world_imports(viz_id)` reads the world's own `*.py` (tests excluded) as text for `from|import <world id>`,
transitively (the review's proposal); a name that is no world folder is left out (its import fails at load with the
error's own text, rather than breaking the catalogue); `_code_files` adds the imported worlds' `*.py` (not their
views: a view computes nothing, and r12's help texts would re-key r01). `code_hash_current` uses a cache of each world's
imports keyed by its files' paths, sizes and times (`_IMPORTS`), so `/api/viz` still only stats files when nothing
changed (STATUS V52 (af)); `_rel` names a file of an imported world found through `LFVIZ_EXTRA` outside the
repository by its own world. Users checked: `code_files` (so `sitelib.check_unchanged` now also watches r12 during
r01's build), `code_hash` (plan, record, atlas, the site's build), `code_hash_current` (the catalogue, the live points,
the server's expected keys) — all through `_code_files`, so consistent; the engine-prefix cache (`_ENGINE_PREFIX`)
still applies (the imported files sort after the engine's); `checkpoint.code_files` is separate (the loaded modules)
and unchanged.
**Verified** (`scripts/w2_check.py` of this step, on the live tree and a private copy): static imports = run-time
`runs._world_deps` for all 41 worlds with the test worlds (r01 → r12, r13 → r12, u96 → s98, u97 → s98, r98 → u98);
the file lists of every other world unchanged; `code_hash_current` = `code_hash` for every world; with one comment line
added to r12's `engine/apparatus.py`: r12 93116718218e → 25cd6daa4df5, r01 fc20723bd7f0 → c4166d209dff, r13
5c25a929cdbb → f7e347f90add. Tests in `visualizations/tests/test_code_hash.py` (18 passed): an imported world's
Python moves the importer's hash (transitively; its view and tests do not); a world without imports keeps its files;
`code_hash_current` follows an imported world's edit, a removed import and a new one; a name of no world is no
import; static = run-time imports for every world. **Re-keying**: every world's key changes (as step E's engine
edits already do for this deploy); r01's key now names r12's code too.

### W-3 (should-fix) Budget — (a) fixed and measured; B not done; C deferred (tracked); E–G not done

**(a) fixed.** `site/atlas.py`: the default point is one of the pool's points, submitted first; the parent waits for it,
packs the base from it and the others against it, in the grid's order, as before. With one process nothing changes.
**Same bytes, shown**: the four toy worlds of `site/fixtures.py` (s98, u96, s97, s96) and the real world S24 (all four
atlases: 845 computed points and 5 refused), built with HEAD's `atlas.py` at `--jobs 4`, with the new one at
`--jobs 4` and at `--jobs 1`: all 918 atlas files equal byte for byte (the manifests without the code's keys, which the
new `atlas.py` and `registry.py` change by design). Tests: `test_the_default_point_is_computed_in_the_pool_first`
(submitted first, nothing computed in the parent, the same bytes as one process) and the existing
`test_points_in_several_processes_are_the_same_bytes` (now with the default in a worker). **Measured** on r01's
rebuild (i9-9900K cores 0–3, `--jobs 4`): 143.7 min of wall against step W's 174.8 min — «Switch time» 76.1 min (86),
«Ramp» 17.9 (31), «Real interferometers» 22.5 (32), the recordings 27.1 (26): **31 min saved**, not the review's
~55, because four such FFT runs at once on four cores are each about 1.2 times slower than one alone (17 808 s of CPU
for «Switch time» against 14 321 s; the world 6.57 h of CPU against 5.45 h) [neutral: measured].
**B (the duplicated d = 8λ point) — not done** [neutral]: «Real interferometers»' d = 8λ family is «Switch time»'s σz
2.5λ, Φ₀/4 point computed again (the rebuild: every field of the family message equal); it is that atlas's critical
path (22.5 min against ~12 for d = 4λ). Sharing it needs a reference from one atlas to another's point, which neither
the framework nor the player has; dropping it from «Real interferometers» removes the «8λ» choice beside the real
curves (the d trend 0.070 → 0.025 the screen argues from) — a loss of content, so not done.
**C — deferred, tracked in STATUS V57** [weakens]: r01's atlases in separate record matrix entries (STATUS V55's open
remedy for u45 and r14). It keeps all content but is a framework step with its own review: `site/record.py` cannot
build a subset of a world's atlases, `site/plan.py` gives one matrix entry and one cache key per world, and
`site/build.py` reads one `rec-<world>` artifact per world, so two entries of one world need per-part keys and
artifacts and a merge of two `index.json`. **Trigger**: a record of r01 that runs out of the record job's 340 min on a
slow runner. **First remedy** in that case: re-run the failed job (every other world's cache is saved by its own job).
**E–G — not done** (they remove content: dropping σz = 10λ, companions only at the passage, L = 20λ): the owner's
decision.
**CI time** (the coordinator's data: push run 49577835515 of 019b876, every world re-recorded on GitHub's runners).
The factor, CI against this host for the same code: single-process FFT recordings 0.87–1.10 (r12 `narrow`, `mark180`;
r13 `gauss`, `near`: the engine r01 uses), pooled atlases 0.89–1.51 (u45 «Transformer», «Inverter»; r14 «circuit»
7 904.5 s on CI against 7 906.4 s here, «geometry» 1.19; s32 1.32–1.51), s46's record step 36.2 min against 33 min here;
the slowest runner seen (STATUS V55, 1b8083c) ran u45's unchanged «Inverter» and «Transformer» at 1.94–1.97 times this
host's CPU (2.2 times the push run's runner). r01's record step (143.7 min here, + ~3 min of setup):

| runner | factor | r01's record job |
|---|---|---|
| the push run's (2026-12-15) | 0.9–1.5 | 147–219 min |
| the slowest seen (V55) | ~2.0 | ~290 min |
| the slowest × the worst pooled penalty seen | 2.8 / 3.3 | ~405 / ~477 min |

So it fits the job's 340 min on the runners seen so far and not on the pessimistic product; the real number comes from
the push run that records r01 after the integration [weakens: little margin on a slow runner].

### W-4 (should-fix) The built-atlas tests — fixed in the world; the CI step for the integrator

The built tests read `index.json` and take each recording and atlas of the key this code expects
(`site/sitelib.planned_world` → `expected`); a missing or stale key fails the module fixture (it does not skip) when
`LFVIZ_R01_ATLAS` is set; no glob order. Verified on the rebuild (7 passed) and against the previous build (every key
stale → the fixture fails, as it should). **CI** (`.github/workflows/pages.yml` is the integrator's): a step in the
record job after `site/record.py`, text in the step's notes (`pytest -k built` with `LFVIZ_R01_ATLAS=/rec`, under a
second). r14's tests have the same gap (not this step's).

### W-5 (should-fix) The real scale's check — fixed

`bench.li_closed(st, rise, t0)` is the exact integral by parts on each straight piece (the review's formula, in
float64; cancellation ≤ 10⁻¹² for these scales). The check `real_closed` («Line integral at a real scale: the curves
drawn against the closed form») compares the engine's curve at every drawn delay of all 12 set-ups and switches with
it, tolerance 10⁻⁶: in the rebuild 2.6×10⁻¹² (both points ✓; the atlas's manifest: 14 checks ok, 0 failed, 10 for information). `shift_straight`'s check is gone (no curve uses it).
The test does the same and compares the readouts (W-1).

### W-6 (should-fix) Real devices' values — fixed

Checked against the sources: Wang et al.'s abstract (arXiv:0711.3427) — «Current pulses of up to 20 A and as short as 3
ps are generated by a low temperature grown GaAs (lt-GaAs) photoconductive switch and guided through a coplanar
waveguide» — a pulse length in a waveguide, as the review says; Bach et al.'s published article (NJP 15, 033018):
«The double-slit consists of two 62-nm-wide slits with a center-to-center separation of 272 nm», 600 eV (the design's
table took the arXiv text's 280 nm) [error in earlier, minor]. **Changed**: the labels name every estimate (Bach
«distances estimated», with d = 272 nm; the biprism and Tonomura «energy, d and distances estimated»; Becker «d and
distances estimated»; the point projection «all estimated»); the pulse row «photoconductive switch: the 3 ps edge of a
current pulse, held on (Wang et al. 2008: in a waveguide, not an enclosed flux)» and an approximation line saying so;
the README's sentences EN/RU. Bach's d/2v 9.6 → 9.4 fs, its pulse ratio 311 → 320 (the axis's range unchanged), its
flight-average cell 0.51 → 0.52.

### W-7 (should-fix) The captions — fixed

`before`: «… what is missing is the part of the paths' winding round the tube made before the switch, about d/(2πD) for
the packet's distance D then» (at −3 d/v: 1/(6π) ≈ 0.053; the run's deficit 0.059, the line integral's 0.055).
`quantum_switched` [3]: «drift through most of a period» (the recording's bins: F 0.109 → 0.859 between 5 % and 95 %
of the arrivals, 0.050 … 0.904 over the drawn bins; V/V₀ per bin 0.947–1.011); [1]: «the induced field kicks the two
paths along the beam in opposite directions, and from now on the tube's vector potential acts on it». README §3 EN/RU:
the deficit at −4 d/v is the winding already made, d/(2πD) ≈ 0.04 (there is no field before the switch). Their numbers
are the rebuild's recordings' (`test_built_recording_captions`).

### W-8 (should-fix) The run in time on a GPU server — fixed, the safe way

Chosen: the CPU on every server rather than a first run of the driven GPU path on GPU 0 — the safe option (no use of
the owner's GPU 0, whose other users are the owner's, and a path the design records as unverified stays unused rather
than being verified once by this step on one card). r12's constructor calls `_cost_guard` right after it has built
the run's operator and before the companion and the packet; r01's override rebuilds the operator on the CPU when the
backend chose a GPU (`force_cpu`, with the reason shown in the header's device line), and r12 then builds the
companion on the CPU (it follows the run's device). The references were already on the CPU (`bench.Member`);
`cost_estimate` prices every grid step at the CPU's rate, and the static reference only when it runs (`static_ref`).
The test checks the devices, the estimate's formula, and that a fake GPU operator is rebuilt on the CPU. Open: the
driven operator's GPU path is still not run on a GPU (STATUS V57 (e) «Open»), and r01 does not use it.

### W-9 (nit) The preparation — fixed

«Switch time» and the scaled family beside «Real interferometers» draw a dotted line «packet prepared» at
−t_p·v/d (−4.5 d/v at σz 2.5λ and 5λ; outside the axis at σz 10λ, where it is −5.875); the idealisation «the packet is
prepared at once at t = 0, 4.5 d before the plate …» is in `APPROX_COMMON` (the drawer) and README «What stays an
idealisation» EN/RU.

### W-10 (nit) The run in time's leftover — fixed

`res["leftover"]` has `"comp"`; `_end_rule`'s docstring says it is C4 re-implemented for runs stepped together,
sampled every SCREEN_EVERY pairs (the times to END_TOL up to 2 × SCREEN_EVERY steps late; every leftover checked).

### W-11 (nit) The labels — fixed

`realMain` draws «emission», «passage», «detection» beside their lines, on rows 14 px apart where they would touch;
«emission» is in r01's own `ru.json` («испускание», as u37's).

### W-12 (nit) Teaser and branch — fixed

Teaser: «… in this world's runs (a hypothesis until reproduced) the fringes move by about half the static shift and
lose contrast, as the line integral along the paths says.» `Family.analyse`: the runs' own F (principal values) put on
one continuous branch along the family from the static value 1, as the line integral's mixture, then compared; the
static run on the branch nearest 1. A departure of any size would now show (the measured ones ≤ 0.034, so every number
is unchanged: the rebuild's families equal step W's build in every stored digit). Kept and stated (README): a bin's F nearest the line integral's bin (a bin's phase has no
neighbour to follow) and a single run's F (the run in time) nearest its line integral.

### W-13 (nit) `engine/bench.py` — fixed

The docstring names `tests/test_r01_ab_switch_2d.py`. `branch_step` is the last boundary n with n·dt < k (the time as
the operator counts it), strictly: a step ending exactly at a switch takes its current with the flux after it, which
the run without flux did not. The screens' knots are ≥ 0.027 of a step from a boundary, so every branch step, and
every number, is the previous build's (the rebuild equals it in every stored digit). Test: knots a sliver below, exactly at and just above
boundaries.

### Step W's open item 5 — the poster

Frames 10, 12, 14 and 20 s of the previous build's `quantum_switched` compared in the full player (what
`site/posters.mjs` shoots): at 12 s the plane shows the transmitted wave's fringes behind the plate and the 3-D scene
the fringed packet; at 20 s mostly the reflection. `poster: 12`.

## Tracked in `STATUS.md` V57 (the integrator writes the item; text in step P-W's notes)

* W-3 C: r01's atlases in separate record matrix entries — deferred (a framework step with its own review); trigger:
  r01's record job running out of 340 min on a slow runner; first remedy: re-run the failed job [weakens].
* W-3 B: «Real interferometers»' d = 8λ family computed twice (22.5 min of that atlas's wall, its critical path) —
  kept, sharing would remove the «8λ» choice [neutral].
* W-4: the record job's step running r01's built-atlas tests (`pages.yml`, the integrator's file) [neutral]; r14's
  tests have the same gap.
* W-8: the driven split operator's GPU path is still not run on a GPU; r01 does not use it [neutral].
* Not from this review, unchanged: the departure of the Schrödinger runs from the first-order line integral is not
  attributed [hypothesis].
