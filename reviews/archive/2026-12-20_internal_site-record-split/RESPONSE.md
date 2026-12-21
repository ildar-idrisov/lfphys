# Response to review RFC (framework step F-C): CI's record job in parts — `pages.yml`, `site/plan.py`, `site/part.py`, `site/merge.py`, `tests/test_site_parts.py`

**Processed 2026-12-20** by step P-FC (a subagent that wrote neither the review nor the reviewed change;
`reviews/README.md` rule 3). The review's text, scripts and outputs are unchanged; none of its scripts needed a path
fix after the move to `archive/` (they take the tree as an argument, `--viz` or `--root`).

Code state: HEAD 6f39e5a + the uncommitted change of step F-C as reviewed (every hash of `reviewed_files.sha256` equal
at the start of processing) + this processing's edits, in the live tree, uncommitted (the integrator commits):
`.github/workflows/pages.yml`, `visualizations/site/plan.py`, `part.py`, `merge.py`, `README.md`,
`visualizations/tests/test_site_parts.py`, `visualizations/RULES.md` (§9, §10), `AGENTS.md` (§2, the site scripts'
row only). No recorder file changed (`site/record.py`, `atlas.py`, `sitelib.py`, `server/lfviz/headless.py`,
`docker/*`, no world's code, no engine file): no world is re-keyed, and every whole world's matrix entry, cache key and
artifact name is as before.

## How it was checked

- Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`), run as the user, `--cpus 2 --cpuset-cpus 4-5`, `--memory 4g`,
  containers `lf-pfc-*`; every run light (under 3 minutes, 2 CPUs, 4 GB) and started on the host's gate (MemAvailable
  ≥ 20 GB, 1-min load < 10, io full avg60 < 20; one 40 s run, the mutants on the reviewed copy, at a load of 10.4);
  recordings only in a scratch folder outside the repository. External
  requests: GitHub's documentation and one source file of `actions/cache` at the pinned SHA, with a generic client name
  and no personal data (`response_checks/github_docs_quotes.txt`).
- `response_checks/run.sh REPO SCRATCH [tests|mutants|e2e|matrix|probes|schedule|actionlint|all]` runs the checks
  below (all but the yaml load and the baseline mutants) and writes their outputs there.
- The test, matrix and actionlint outputs are from a last run of `run.sh` from the archived folder, on the final tree
  (after the last edits, which touched only comments and texts); the others from the runs before.
- Results (all in `response_checks/`):
  - `tests_parts_recorder.txt`: `tests/test_site_parts.py` + `tests/test_recorder.py` on the processed tree: **28
    passed** (18 + 10, 20 s; `test_site_parts.py` alone 18 passed in 31 s on a busier host, the budget test ~12 s of it).
  - `tests_site.txt`: `tests/test_site_build.py` + `tests/test_site_registry.py`: **7 failed, 149 passed**; every
    failure is r03's still-unintegrated tables, none is this change's: the README catalogue's research count 3 → 4 (EN,
    RU; in both files' README tests: 4 failures), `RATE_KB` without r03, the one-sided related link r03 → u32, and r03's
    missing picture `docs/images/r03_sorkin_plate_2d.jpg` (the builder's notes list the same 2 + 5).
  - `rfc_mutants_before.txt`: the review's `scripts/rfc_mutants.py` on a copy of the tree as reviewed: 15 of 24
    caught, the review's own result reproduced. `rfc_mutants_rerun.txt`: the same script on a copy of the processed
    tree: **23 of 24 caught**, the 24th (L5) not applicable (its line changed with RFC-1); every one of the review's 9
    survivors (M5, M9, M11, M12, M13, P1–P4) is caught. `pfc_mutants.txt`: 10 mutants of the code added here (N1–N10,
    N6 = L5 on its new line), with the review's runner: **10 of 10 caught**.
  - `e2e_s03_projectile.txt`: the review's `scripts/rfc_e2e.py --world s03_projectile --jobs 2 --worker-mem-gb 10`:
    whole (`record.py`, 74 s) against its five parts (`part.py`: recordings 5 s, explore 60 s, lab.heights, lab.angles,
    lab.air 10 s each) merged (`merge.py`, 2 s): **1022 files on each side, none only on one side, every file but
    `index.json` byte-identical; the index's 10 differences are all `made` or `cpu_s`**; 7.11 MB, explore's 10
    refused points in both; the merged world `present` by `sitelib.status`/`atlas_status`.
  - `rfc_merge_probes_rerun.txt`: the review's probes on the processed tree: a byte of a point and of a base flipped,
    size kept, now refused (were written); `part.py --part recordings` into a folder holding the world now exit 2
    (was 0); every other probe as in the review; the workflow's names for the 44 entries: distinct, no key a prefix of
    another (also case-insensitively and against the split worlds' whole keys), the longest key 67 characters.
  - `plan_matrix_stale.json`, `plan_matrix_all.json` (`site/plan.py --matrix`, nothing on stderr) and
    `pfc_matrix_compare.txt`: one line of valid JSON each, 44 entries (18 parts), `force` false / true, no cache key a
    prefix of another; against the review's `out/plan_matrix.json`: the same entries in the same order, **every whole
    world's entry identical**, every part's key the reviewed key + `.18edc19d` (`part.py`'s hash).
  - `rfc_schedule_rerun.txt`: the review's schedule with the completed `MINUTES`: 128.0 min in the matrix's order at 8
    slots (the last other job ends at 126.1), 223.1 in the registry's order, 128.0 at 20 slots, 2000 random orders
    129.8–229.0 (median 173.5); no part without a value.
  - `actionlint.txt`: actionlint 1.7.7 (`rhysd/actionlint:1.7.7`) on the processed `pages.yml`: clean.
    `pages_yaml.txt`: `yaml.safe_load` ok, the check job runs `tests/test_site_parts.py` (the host's Python with
    PyYAML: the image has none).
  - `github_docs_quotes.txt`: the sentences of GitHub's docs and of `actions/cache` this response relies on, verbatim.

## Summary

| # | severity | decision | where | verified by |
|---|---|---|---|---|
| RFC-1 | should-fix | **fixed** | `site/plan.py` (`PART_FILES`, `part_hash`, `part_key`; a part's matrix key `<world key>.<8 hex of part.py's sha256>`), `pages.yml` (comments, the save step's name), `site/README.md` | tests `test_a_split_world_is_one_entry_per_part…`, `test_the_matrix_of_this_registry…` (parts: `part_key`; whole worlds: the world key), `test_a_parts_key_covers_part_py…`; mutants N5, N9, N10 caught |
| RFC-2 | should-fix | **fixed** | `tests/test_site_parts.py` (`test_a_part_runs_under_the_memory_budget_of_the_whole_worlds_job`) | the review's P1–P4: all 4 caught (`rfc_mutants_rerun.txt`) |
| RFC-3 | should-fix | **fixed** (the check widened to what the files record) | `site/merge.py` (`_other_content`, docstring), `site/README.md`, `pages.yml` | `test_a_changed_file_of_the_same_size_fails` (a recording, a point, a base, a manifest, a pool's sha256); the review's probes: point and base now refused; mutants N1–N3 caught |
| RFC-4 | should-fix | **decided by the integrator: no change** | — | r03's world is committed in the same push as this change, so `SPLIT` keeps r03 |
| RFC-5 | nit | **fixed** | `tests/test_site_parts.py` (4 new tests, one extended) | the review's M5, M9, M11, M12, M13: all caught; M2, M7: see below |
| RFC-6 | nit | **fixed** | `site/plan.py` (`MINUTES` complete, `minutes_problems`, a note in `--matrix`) | `test_minutes_name_only_entries_and_every_part`; the registry's `minutes_problems` = []; mutants N7, N8 caught |
| RFC-7 | nit | **fixed** (wording), stronger than reported | `pages.yml` (header, `max-parallel`), `site/plan.py` (`MINUTES`), `site/README.md` | GitHub's docs read (`github_docs_quotes.txt`); the review's schedule re-run (`rfc_schedule_rerun.txt`) |
| RFC-8 | should-fix | **fixed** (STATUS: text for the integrator) | `visualizations/RULES.md` §9 (CI, tests), §10 («Making them»), `AGENTS.md` §2 (the site scripts' row), `pages.yml` (check job's tests) | read against the code; STATUS text below |
| RFC-9 | nit | **fixed** | `response_checks/e2e_s03_projectile.txt` (the review's `scripts/rfc_e2e.py` on `s03_projectile`), `site/README.md` cites it | 1022 files each side, all but `index.json` byte-identical, the index only `made`/`cpu_s` |
| RFC-10 | nit | **fixed** (stated; no code change) | `site/part.py` docstring and the comment at its imports | read against `record.py`, `sitelib.check_unchanged` |
| RFC-11 | nit | **fixed** (refused) | `site/part.py` (exit 2 for a `DIR/<world>/` with an `index.json`; docstring, `--help`) | `test_a_part_is_not_written_into_a_folder_holding_the_world`; mutant N4 caught; the review's probe now exit 2 |

## Findings

### RFC-1 (should-fix): `part.py` is in no key — **fixed**

*Checked:* true. A part's matrix key was the world key (`plan.py`'s `"key": w["key"]`), and the world key covers
`sitelib.RECORDER_FILES` (`record.py`, `atlas.py`, `headless.py`, `requirements.lock`, `Dockerfile`), not `part.py`,
which sets an atlas part's `LFVIZ_WORKER_MEM` and hard limit. GitHub's docs: «You cannot change the contents of an
existing cache. Instead, you can create a new cache with a new key.»; `actions/cache` v4.3.0 (the pinned SHA) only
warns when a save fails (`saveImpl.ts`; both read verbatim, `response_checks/github_docs_quotes.txt`).

*Change (the integrator's decision: the parts' keys only):* `site/plan.py` `PART_FILES = (part.py,)`, `part_hash()`
(the first 8 hex digits of their sha256) and `part_key(world_key)` = `<world key>.<part_hash()>`; `matrix()` gives every
part this key, so its cache key is `rec-<world>.<part>-<world key>.<hash>`. A whole world's entry, key, cache key,
artifact name and job name are unchanged, and so is `sitelib.RECORDER_FILES` (no world is re-keyed). `merge.py` is not
in the key: the build job runs it on every build from the parts and nothing it makes is cached, so a change of it
reaches the site at once; adding it would only record every part again. `plan.py` decides only which entries exist
and what they are called (`parts_of`, `stem`), so a change there that matters changes the cache key's name anyway.
[error in earlier, minor] Two texts older than F-C said a forced re-record replaces the cached entry: the save step's
name «Keep the recordings under their key (also after a forced re-record)» is now «Keep the recordings under their key
(a new key only; a cached key is not replaced)», with a comment, and `site/README.md`'s CI paragraph («saved under the
key also after a forced re-record») now says that after a forced re-record of a key already cached the save only warns
and later runs restore the entry saved first. `pages.yml`'s header (item 2) names the part key.
No part has been cached yet (F-C has not run on CI), so no older part key can prefix-match a new one; the matrix test
still checks that no cache key is a prefix of another with the new keys.

*Verified:* `test_a_split_world_is_one_entry_per_part…` (the parts carry `ka.<part_hash()>`, the whole world `kc`),
`test_the_matrix_of_this_registry…` (every split world's parts carry `part_key(world key)`, every whole world its
world key; no cache key a prefix of another), `test_a_parts_key_covers_part_py_and_a_whole_worlds_key_does_not`
(`part_hash()` is `part.py`'s sha256's first 8 hex digits; another file, another key); `plan.py --matrix` on this
registry (`plan_matrix_stale.json`, `plan_matrix_all.json`). Mutants N5 (a part's key the world key), N9 (the hash
over no file), N10 (over `merge.py`): caught (`pfc_mutants.txt`).

### RFC-2 (should-fix): the parts' memory budget is untested — **fixed**

*Checked:* true: no test passed `--worker-mem-gb`; the review's P1–P4 survived (reproduced on a copy of the reviewed
tree before any change: 15 of 24 caught, the same 9 survivors, `rfc_mutants_before.txt`).

*Change:* `test_a_part_runs_under_the_memory_budget_of_the_whole_worlds_job`, modelled on the review's
`scripts/rfc_budget_probe.py`: four subprocesses (a hard limit cannot be raised again in a process), each with
`atlas.build_world` replaced by a probe that prints `LFVIZ_WORKER_MEM`, `RLIMIT_DATA` and `LFPHYS_NO_GPU` and ends the
process: `record.py --worker-mem-gb 3` (the whole world's job: the probe runs after its recordings, where it builds the
atlases), `part.py --part explore --worker-mem-gb 3` (an atlas part), `part.py --part recordings --worker-mem-gb 3`
(the probe runs after the recordings, in the process that recorded them: `record_world` calls `build_world` with no
atlas to build), all three equal to {3 GiB, (3 GiB, 3 GiB), "1"}; and a bare `atlas.py --atlas explore`, which sets no
budget (why `part.py` exists). The three run in parallel (~12 s of the module's ~31 s).

*Verified:* the review's P1 (no hard limit), P2 (no `LFVIZ_WORKER_MEM`), P3 (the recordings part without
`--worker-mem-gb`), P4 (half the budget): all 4 caught (`rfc_mutants_rerun.txt`: under P1 the atlas part sees
`RLIMIT_DATA` (-1, -1), under P2 no budget, under P4 1.5 GiB, under P3 the recordings part no budget).

### RFC-3 (should-fix): atlas files checked by size, the texts say «changed» and «digest» — **fixed**

*Checked:* true (the review's probes: a byte of a point and of a base flipped, size kept → merged). What the atlas
format records (`site/atlas.py`, `ATLAS_VERSION` 3): the manifest names the base and the pool with `{file, bytes_gz,
sha256}` and each point as `[file, bytes_gz, state]`; every atlas file's name carries the first 8 hex digits of its own
sha256 (`atlas.<hash8>.json`, `base.<hash8>.lfpt.gz`, `pool.<hash8>.lfpt.gz`, `p<i>.<hash8>.lfpt.gz`); the index entry
names the manifest's file but records no digest of it.

*Change:* `merge.py` `_other_content` (called by `_files_of_atlas` after the size check): every file of the atlas — the
manifest, the base, the pool and every point — against the 8 hex digits in its name, and the base and the pool against
the manifest's full sha256; a mismatch is a problem («…: not the content its name or the manifest records (sha256)»)
and the world is not written. So a point's or the manifest's change passes only if it keeps those 32 bits of the
sha256; the base, the pool and the recordings are compared in full. The texts now say what is checked: `merge.py`'s
docstring (a paragraph on it), `site/README.md` (the `merge.py` row, «Split worlds»), `pages.yml` (the header's item 3,
the merge step's comment).

*Verified:* `test_a_changed_file_of_the_same_size_fails`: a byte flipped, size kept, in a recording, an atlas point, a
base, and a same-size edit of a manifest (`"explore"` → `"Explore"`): each refused with its file named; and the pool's
sha256 in the manifest changed with the manifest renamed by its own new hash8 and the index pointed at it, so that only
the full sha256 can see it: refused. The review's probes re-run on the processed tree: the point's and the base's
same-size changes now refused (`rfc_merge_probes_rerun.txt`). Mutants N1 (no content check), N2 (no hash8 check), N3 (no
full sha256 of the base and the pool): caught. Note: CI's `site/check.py` (the build job's check step) already compared
the base's and the pool's sha256 and each point's hash8 on the built site, so such a change would have failed the build
at the check; the gap was in `merge.py`'s claim, as the review says. `merge.py` now checks the same before writing, plus
the manifest's own name.

### RFC-4 (should-fix): `SPLIT` names the uncommitted r03 — **no change (the integrator's decision)**

*Checked:* true: without r03's world, `plan.py --matrix` exits 2 and the test of `split_problems` fails (the review's
`rfc_without_r03.txt`). *Decision (integrator):* r03's world `r03_sorkin_plate_2d` is committed in the same push as
this change, so `SPLIT` and `MINUTES` keep r03; nothing changes in code. The fail-fast stays as it is: it is right for
a world removed from the registry.

### RFC-5 (nit): five `merge.py` refusals have no test — **fixed**

*Change:* in `tests/test_site_parts.py`: a recording's stale key in the recordings part (M5; extends
`test_a_stale_part_or_one_of_other_code_fails`, which now also restores the `code_hash` it changed, so that each case
fails for its own reason); `test_a_part_of_an_atlas_not_asked_for_or_of_another_world_fails` (M9: a sixth part of an
atlas `zzz`; M11: a world's folder whose index names `u98_site_toy`), `test_an_atlas_manifest_outside_its_folder_fails`
(M12: the atlas moved to `atlas/elsewhere/`, its index entry pointed there), and a same-size recording change in
`test_a_changed_file_of_the_same_size_fails` (M13). Each asserts the problem the code reports.

*M2 and M7* (the review: caught only through a crash): the tests already assert both messages («atlas lab.heights: a
file of it is missing», «already in»); under the mutant the merge itself raises (`FileNotFoundError` while copying,
`OSError` from `os.replace`) before any message exists, so no test can see more than a failure, and they are caught.
No change.

*Verified:* the review's M5, M9, M11, M12, M13 caught, and with them all 15 `merge.py` mutants of the review
(`rfc_mutants_rerun.txt`).

### RFC-6 (nit): `MINUTES` incomplete, its test cannot see a dead key — **fixed**

*Change:* `MINUTES` gains `r14_long_circuit.lenz: 0` and `u45_power_electronics.lab.inductances: 0` (under a minute
in run 49668654829: the builder's log reading 0 and 0.4 min; the review's schedule ~0.5 min each with the set-up).
`plan.minutes_problems(worlds, split, minutes)`: a key that names no entry of the full matrix, and a part of a split
world without a value; `plan.py --matrix` prints them as notes (the order is all they affect; the test fails on them,
and the test now runs in the check job, RFC-8). The registry's test asserts `minutes_problems(plan(None)) == []`
(it replaces `k.split(".")[0] in by_id`, which only checked a key's world).

*Verified:* `test_minutes_name_only_entries_and_every_part` (a stale atlas key, a part key of an unsplit world, a part
without a value, a world taken out of `SPLIT`: each seen); mutants N7, N8 caught; the review's schedule re-run with the
completed `MINUTES`: no part without a value, the same 128.0 min (`rfc_schedule_rerun.txt`).

### RFC-7 (nit): the start order is an observation; the slack at 8 is ~2 minutes — **fixed (wording)**

*Checked:* true, and stronger than the review says: besides «The order of the variables in the matrix determines the
order in which the jobs are created» (`jobs.<job_id>.strategy.matrix`), GitHub's workflow syntax page warns «GitHub
Actions does not guarantee the order that matrix jobs will run in» (`jobs.<job_id>.outputs`; read verbatim,
`github_docs_quotes.txt`). The order is therefore expressly not guaranteed.

*Change:* every text now says that GitHub creates the jobs in the matrix's order and does not guarantee the order they
run in, that they started in the matrix's order in run 49668654829 (observed, not documented), that in that order the
record phase ends with u45's «soft» (~129 min) while the last other job ends at ~126 at max-parallel 8, and that in any
of 2000 random orders it ends by ~229 minutes, every job far within its 340: `pages.yml` (the header's item 2, the
`max-parallel` comment), `plan.py` (`MINUTES`' comment), `site/README.md` («Split worlds»). `max-parallel` stays 8 (as
the review found, raising it gains nothing in the observed order).

*Verified:* `rfc_schedule_rerun.txt`: 128.0 min in the matrix's order, the last other job ending at 126.1, at
most 229.0 in 2000 random orders, 223.1 in the registry's order.

### RFC-8 (should-fix): the rules and STATUS still describe one record job per world — **fixed**

*Change:* `visualizations/RULES.md` §9 «CI and publication» (a split world's parts and the merge), §9 «Tests»
(`tests/test_site_parts.py` and what it covers), §10 «Making them» (the split worlds: their parts, keys and merge;
`--jobs 4` and the 340 minutes for a part's job too); `AGENTS.md` §2, the row of `visualizations/site/` only: `part.py`
and `merge.py` (and the omitted `fixtures.py` and `news.py`); the owner's quotations in §1 untouched. `pages.yml`: the
check job runs `tests/test_site_parts.py` with the site's other tests (~31 s on this host's two CPUs). STATUS: the
text that closes V57 (g)'s «lasting remedy (deferred)» as built, citing this review, is handed to the integrator, who
places it and picks its letter (STATUS is the integrator's file in this pass); it also says what «option C» is (review
R-W's W-3 option C, which (g) names), so that the citations in `pages.yml` and `site/README.md` resolve. Text:

> (·) [useful] **(g)'s option C built: CI's record job in parts — framework step F-C, 2026-12-20; review RFC processed
> by step P-FC** (`reviews/archive/2026-12-20_internal_site-record-split/`, `RESPONSE.md`; the owner's «продолжай …
> без остановок» of 2026-12-19, `AGENTS.md` §1). Option C is review R-W's W-3 option C, (g)'s «lasting remedy»
> (deferred until now), built in another form than (g) sketched it: `site/plan.py`'s `SPLIT` names r01, r03, r14 and u45
> (push run 49668654829's record jobs: r01 127 min, r14 133, u45 156; r03 ~290–320 min by its private build's 15.2 h of
> CPU; the job's limit 340), and each of them is recorded in matrix entries of its own, one for its recordings
> (`site/part.py --part recordings`, as `site/record.py --no-atlases`) and one per atlas (`site/part.py --part <atlas>`,
> as `site/atlas.py --atlas` under the whole job's `--worker-mem-gb 10`, which r01's, r03's and r14's memory estimates
> read; tested in subprocesses). A part is cached as `rec-<world>.<part>-<key>`, its key the world key and the first 8
> hex digits of `site/part.py`'s sha256 (`plan.part_key`: a GitHub cache entry cannot be replaced, so a change of
> `part.py` must make a new key), and uploaded as `part-<world>.<part>`; the build job merges the parts with
> `site/merge.py` into what one job of the whole world makes (`site/build.py` unchanged; end to end on `s03_projectile`:
> 1022 files, every file byte-identical, the index but for `made` and `cpu_s`). The merge refuses a missing, doubled,
> stale or changed part (a file of another size or content, as far as its index, its manifest and its content-addressed
> name record it) and a world over its 12 MB target (s46, 12.5 MB, stays whole). The whole worlds keep their matrix
> entries, keys, caches and artifacts; no world is re-keyed. The built-atlas tests of r01, r03 and r14 run in the build
> job after the merge, on every build ((i)'s step, moved). The matrix lists the longest jobs first (`plan.MINUTES`):
> GitHub creates the jobs in the matrix's order but does not guarantee the order they run in; run 49668654829 started
> them in order (observed, not documented), and in that order the record jobs end with u45's «soft» at ~129 min (the
> other jobs by ~126 at max-parallel 8), in any of 2000 random orders by ~229 min, every job far within its 340
> [weakens: the order is a heuristic]. Tests: `tests/test_site_parts.py` (18 tests, ~30 s; also in the check job).
> Review RFC: 0 errors, 5 should-fix, 6 nits — 10 fixed, RFC-4 decided by the integrator (r03's world is committed in
> the same push, so `SPLIT` keeps r03). Open: `MINUTES` come from one run, r03's estimated — refresh them after r03's
> first CI record [neutral]; the first CI run records every part afresh (new keys) and is the first merge of parts made
> on runners [neutral]; the parts' job names gain a field, `record (world, part, key, false)` [neutral].
>
> With it, in (g): after «**lasting remedy** (deferred, a framework step with its own review, as V55's for u45 and r14):
> r01's atlases in matrix entries of their own (`site/plan.py` one entry and one key per world, `site/record.py` no
> subset of atlases, `site/build.py` one `rec-<world>` artifact per world)» add «— built 2026-12-20 as (·), in another
> form (a part per atlas, `site/part.py`, merged by `site/merge.py`; `site/build.py` unchanged)»; in the «closes» column
> replace «C stays deferred, its trigger a record of r01 that runs out of the 340 min» by «C built 2026-12-20, (·)».

### RFC-9 (nit): the end-to-end claim has no kept output — **fixed**

*Change:* the review's `scripts/rfc_e2e.py --world s03_projectile` (as CI: `--worker-mem-gb 10`; `--jobs 2`) was run
on the processed tree, its output kept as `response_checks/e2e_s03_projectile.txt` (the recordings themselves in a
scratch folder outside the repository); `site/README.md` («Split worlds») now cites the script and its output in this
review's folder. A review's `response_checks/` is where this repository keeps a processing pass's evidence, and the
script is the review's own, so nothing new is added to `visualizations/`.

*Verified:* 1022 files on each side, every file but `index.json` byte-identical, the index's 10 differences
all `made` or `cpu_s`, explore's 10 refused points in both, the merged world `present`.

### RFC-10 (nit): `part.py` imports the world before its code signature is taken — **fixed (stated; no code change)**

*Checked:* true, and harmless, as the review says: `record` (and with it `atlas`) is imported before `registry.load`,
so `STARTED_NS` precedes the world's import, and `sitelib.check_unchanged` fails a build when any code file was
modified after it; on CI the tree is read-only. Taking the atlas list without importing the world would need a second
reader of the world's `VIZ` outside `registry`, more risk than the letter is worth.

*Change:* `part.py`'s docstring (a paragraph) and the comment at its imports say that the letter of R2-F F1 is not kept
there, and why its purpose is.

### RFC-11 (nit): `part.py`'s output is a part only in an empty folder — **fixed (refused)**

*Change:* `part.py` refuses (exit 2, nothing written) when `DIR/<world>/` already holds an `index.json`, with a
message; its docstring and `--out`'s help say so. CI's folders are empty (a part's cache key is no prefix of another,
so no other entry can be restored into it).

*Verified:* `test_a_part_is_not_written_into_a_folder_holding_the_world` (the recordings part and an atlas part into a
folder holding the whole world: exit 2, the folder unchanged); mutant N4 caught; the review's probe: exit 2 now (was 0).

## Found while processing

- [weakens] **GitHub expressly does not guarantee the run order of matrix jobs** (RFC-7 above): the longest-first
  ordering is a heuristic that worked in one observed run. If GitHub runs them in another order, the record phase takes
  up to ~229 minutes (the review's 2000 random orders) instead of ~129; every job still ends far within its 340.
- [neutral] CI's `site/check.py` already compared the base's and pool's sha256 and each point's hash8 on the built
  site (RFC-3 above): a same-size change of an atlas file would have failed the build's check step; the merge now
  refuses it first, and also checks the manifest's name.
- [neutral] The reviewer's L5 mutant can no longer be applied (its line changed with RFC-1: «not run» in
  `rfc_mutants_rerun.txt`); `pfc_mutants.py`'s N6 is the same mutant on the new line, caught.
- [neutral] `tests/test_site_parts.py` takes ~31 s on two CPUs here (was ~12 s): the budget test's four subprocesses
  import the engine; on CI it runs in the check job and in viz-tests' shard «tests s0».
- [error in earlier, minor] `visualizations/RULES.md` §9 («The README's links to the site») named the owner with a
  gendered pronoun; now «the owner».
- [neutral] `AGENTS.md` §2's row of the site scripts also lacked `fixtures.py` and `news.py` (the builder's note); added
  with `part.py` and `merge.py`.
