# Review RFC (framework step F-C): CI's record job in parts — `pages.yml`'s record and build jobs, `site/plan.py` (`SPLIT`, `MINUTES`), `site/part.py`, `site/merge.py`, `tests/test_site_parts.py`

**Status: awaiting processing.** Internal review (a subagent that wrote none of the reviewed code), delivered
2026-12-20. Rules: `../README.md` («Rules for reviewers»), `../../AGENTS.md` §3. Not processed, not archived by the
reviewer; no `RESPONSE.md` is written here.

## Scope (only what is new)

The uncommitted change against HEAD 6f39e5a that splits CI's record job for heavy worlds into one matrix job per part
(the world's recordings, or one atlas) and merges the parts in the build job (STATUS V57 (g), «option C»):

1. `.github/workflows/pages.yml`: the header's items 2 and 3, the record job (`STEM`, `ARTIFACT`, the cache keys, the
   record step, the upload), the build job (the `part-*` download, the merge step, the built-atlas tests of r01, r03
   and r14 moved here from the record job, `!cancelled()` on the steps up to the check);
2. `visualizations/site/plan.py`: `SPLIT`, `MINUTES`, `RECORDINGS`, `_SAFE`, `parts_of`, `stem`, `split_problems`,
   `matrix`, the docstring;
3. `visualizations/site/part.py`, `visualizations/site/merge.py`, `visualizations/tests/test_site_parts.py` (new);
4. `visualizations/site/README.md` (the rows of `part.py` and `merge.py`, the CI paragraph, «Split worlds»).

Context read, not reviewed: `site/record.py`, `site/atlas.py`, `site/sitelib.py` (unchanged: their hashes in
`reviewed_files.sha256` equal HEAD's), `server/lfviz/limits.py`, `registry.load`, the image's Dockerfile, STATUS V57
(g), `visualizations/RULES.md` §9–§10, `AGENTS.md` §1–§3. The pinned actions were checked against their own source at
the pinned SHAs (`actions/download-artifact` d3f86a1 `src/download-artifact.ts`, `actions/cache` 0057852
`src/restoreImpl.ts`, `src/saveImpl.ts`, `src/utils/actionUtils.ts`) and GitHub's docs (github/docs `main`:
`dependency-caching.md`, `workflow-syntax.md`, `contexts.md`, `run-job-variations.md`), fetched with a generic client
name and no personal data. The other uncommitted work in the tree (the world `r03_sorkin_plate_2d`, engine files,
docs) is out of scope. The builder's notes (outside the repository) were read only after this review's own view was
formed; where they already name a finding, the finding says so.

## Environment

* The live tree read-only at `/lf`; mutants only in a copy of it outside the repository (no `.git`), restored after
  each mutant (hashes re-checked). Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`), `--cpus 2 --cpuset-cpus 4-5`,
  `--memory` 4–6 g, the caller's UID; containers `lf-rfc-*`. Scratch output in a folder outside the repository
  mounted at `/work`.
* Every run here took under 2 minutes (the mutants: one process, 27 s). The end-to-end run of the real world
  `s24_ohms_law` (heavy by the host's rule: several minutes) was queued under the host's shared lock and gate, did not
  get the lock in 25 minutes (other heavy jobs held it) and was cancelled: **not run**; its script is kept.
* actionlint 1.7.7 (`rhysd/actionlint:1.7.7`, as the workflow's header names it) on the live `pages.yml`: clean
  (`out/actionlint_live.txt`, empty).
* GitHub's public REST API (unauthenticated) for the job tables of push run 49668654829 (every world recorded) and
  run 50071511977 (every record from the cache); the record jobs' times are kept trimmed in
  `out/ci_run_49668654829_record_jobs.json`.

| script | output | what |
|---|---|---|
| `pytest tests/test_site_parts.py` (live tree) | `out/t_site_parts.txt` | the new tests: 11 passed (12 s) |
| `scripts/rfc_mutants.py --root <copy>` | `out/rfc_mutants.txt` | 24 one-line mutants of `merge.py` (15), `part.py` (4), `plan.py` (5) against the test module's own functions and fixtures, in one process (each mutant against the tests that load its script; the fixture re-recorded for the one that changes it) |
| `scripts/rfc_merge_probes.py` | `out/rfc_merge_probes.txt` | `merge.py` on parts the tests do not try (same-size changes of atlas files, an atlas the registry does not ask for, another world's index, index fields, a manifest copy, a part recorded into a folder holding the world, no parts at all, `--help`); the workflow's names (`STEM`, `ARTIFACT`, cache key, container) for every entry of this registry's matrix |
| `scripts/rfc_budget_probe.py` | `out/rfc_budget_probe.txt` | the memory budget an atlas sees in a whole world's job (`record.py --worker-mem-gb 3`) and in an atlas part (`part.py --worker-mem-gb 3`), and in `atlas.py` alone |
| `scripts/rfc_e2e.py --world W` | `out/rfc_e2e_toys.txt` | a world recorded whole (`record.py`) and in its parts (`part.py`, one process each, `--worker-mem-gb 10 --jobs 2`, the download layout `parts/part-W.P/W/`), merged (`merge.py`) and compared file by file and field by field: the toy worlds `s97_axis_toy`, `s96_circuit_toy`, `u96_lab_toy` (the test covers `s98_atlas_toy`); a real world (`--world s24_ohms_law`: 3 recordings, 4 atlases) was not run (above) |
| `scripts/rfc_schedule.py` | `out/rfc_schedule.txt` | the record phase's wall time by list scheduling: run 49668654829's job times for whole worlds, `MINUTES` + the run's median set-up for parts; the matrix's order, the registry's, 20 slots, scaled durations, 2000 random orders |
| `site/plan.py --matrix` (live tree) | `out/plan_matrix.json` | this registry's matrix: 44 entries, 18 of them parts |
| `scripts/rfc_without_world.py` on a copy without `visualizations/r03_sorkin_plate_2d` | `out/rfc_without_r03.txt` | what the check job's `plan.py --matrix` and the build job's `merge.py` do when `SPLIT` names a world the registry does not have |

## Summary

| # | severity | where | finding |
|---|---|---|---|
| RFC-1 | should-fix | `sitelib.py` 93–94 (`RECORDER_FILES`), `pages.yml` 222, 258 | `part.py` is in no key: a part's cache key is the world's key, which does not cover `part.py`, although `part.py` sets the budget that decides r01's, r03's and r14's refused points; a later fix of it leaves every cached part as it was, and GitHub caches cannot be replaced (`rerecord: all` records afresh for its own run only) |
| RFC-2 | should-fix | `tests/test_site_parts.py`; `part.py` 63–70 | the parts' memory budget is untested: the 4 mutants of `part.py` (no hard limit, no `LFVIZ_WORKER_MEM`, half the budget, the recordings part without it) pass all 11 tests; the code is right today (probe) |
| RFC-3 | should-fix | `merge.py` 111–123 and docstring l. 23; `site/README.md` 20, 273; `pages.yml` 45, 293 | atlas files are checked by size only, while the texts say a «changed» file (merge.py: «of another size or digest») fails: a point or a base with one byte flipped and its size kept is merged without a problem |
| RFC-4 | should-fix | `plan.py` 54 | `SPLIT` names r03, whose world is not committed (its review is a draft): this change pushed without r03's world fails the check job (`plan.py --matrix` exit 2: nothing is recorded or built) and viz-tests |
| RFC-5 | nit | `tests/test_site_parts.py` | 5 of 15 `merge.py` mutants survive: the recordings' keys, an atlas part the registry does not ask for, another world's index in a world's folder, a manifest outside `atlas/<id>/`, a recording's sha256 at its size (the code refuses each: probes) |
| RFC-6 | nit | `plan.py` 64–72; test l. 141 | `MINUTES` lacks two parts (r14 `lenz`, u45 `lab.inductances`, ~0.5 min each); the test checks only a key's world, so a renamed atlas or an unsplit world leaves a dead key silently (an unsplit r01 would start after every listed job) |
| RFC-7 | nit | `pages.yml` 42, 202; `site/README.md` 276; `plan.py` 59 | «GitHub starts a matrix's jobs in its order» is observed (run 49668654829), not documented; «at 8 as at 20» holds with ~2 minutes of slack |
| RFC-8 | should-fix | `RULES.md` 986, 994–996, 1914; `AGENTS.md` §2; STATUS V57 (g) | the rules and STATUS still describe one record job per world (`AGENTS.md` §3 rule 12: stale documents are updated in the same commit); STATUS has no «option C» for `pages.yml` 36 and README 263 to cite |
| RFC-9 | nit | `site/README.md` 272–273 | «checked end to end on `s03_projectile`»: no output of that run is kept in the repository |
| RFC-10 | nit | `part.py` 56 | the world is imported (`registry.load`) before `record.py`/`atlas.py` take its code signature (R2-F F1's letter); the modification-time check still covers it |
| RFC-11 | nit | `part.py` docstring l. 13–14 | «Each writes DIR/<world>/ with an index of its own: the recordings and no atlas …» holds only for an empty folder: into a folder holding the world, `--part recordings` keeps its atlases and the result is no part |

**Counts: 0 errors, 5 should-fix, 6 nits.**

## Findings

### RFC-1 (should-fix): `part.py` is in no key, and a cached part cannot be replaced

*Where:* `visualizations/site/sitelib.py` 93–94 (`RECORDER_FILES`: `record.py`, `atlas.py`, `headless.py`,
`requirements.lock`, `Dockerfile`); `.github/workflows/pages.yml` 222 and 258 (`key: rec-${{ env.STEM }}-${{
matrix.key }}`, the world's key); `visualizations/site/part.py` 63–71.

*Evidence:* a part's output is decided by `part.py` as well as by the keyed files: for an atlas part it sets
`LFVIZ_WORKER_MEM` and the hard limit (`part.py` 67–70) that `record.py`'s `main` sets for a whole world's job; the
worlds' `estimate_bytes` read that budget (r01, r03 and r14 define one, the builder's notes; `limits.py` 15–18), so it
decides which points an atlas lists as refused, which are bytes of its manifest. `part.py` is not in
`RECORDER_FILES`, and the part's cache key is the world key (`plan.py` 139: `"key": w["key"]`). If `part.py` is ever
wrong (RFC-2: nothing tests its budget) and then fixed, every cached part keeps the old output under the same key.
`rerecord: all` does not repair it beyond its own run: GitHub's docs, «You cannot change the contents of an existing
cache. Instead, you can create a new cache with a new key.» (`dependency-caching.md`, section «`cache` action
usage»), and `actions/cache/save` ends a save it cannot make in a warning, not a failure (`saveImpl.ts`: a thrown
error goes to `utils.logWarning`, a refused save returns -1 and `saveOnlyRun` warns «Cache save failed.»), so the next
push run restores the old part (until the entry is evicted after 7 days without access, or deleted by hand).
The step's name «Keep the recordings under their key (also after a forced re-record)» (`pages.yml` 253, unchanged from
HEAD) suggests otherwise.

*Suggested fix:* give the part entries a key that covers `part.py` without re-keying the whole worlds, e.g. in
`plan.matrix` `"key": f"{w['key']}{sha256(part.py)[:8]}"` for a part (or append `hashFiles('visualizations/site/part.py')`
to the part's cache key in `pages.yml`), and keep `merge.py` comparing the index's fields as now; or add `part.py` to
`RECORDER_FILES` at the next planned re-key of every world. Say in the step's name that a forced re-record does not
replace an existing cache entry. (`merge.py` and `plan.py` need no key: the merge runs on every build from the parts'
indexes, and the plan decides only which entries exist.)

### RFC-2 (should-fix): the parts' memory budget is untested

*Where:* `visualizations/tests/test_site_parts.py` (no test passes `--worker-mem-gb`); `part.py` 63–70;
`site/README.md` 19 («under the same memory budget»); `part.py` docstring 9–13; `pages.yml` 233–236.

*Evidence:* `out/rfc_mutants.txt`, P1–P4 all survive: no hard limit for an atlas part, no `LFVIZ_WORKER_MEM`, half the
budget, and the recordings part without `--worker-mem-gb`. The property is what makes a split world's refusals those
of its whole job, and the reason `part.py` exists rather than CI calling `atlas.py --atlas` (a bare `atlas.py` sets no
budget: `out/rfc_budget_probe.txt`, third line). The code is right today: with `--worker-mem-gb 3` the whole world's
atlas builder and an atlas part both run with `LFVIZ_WORKER_MEM=3221225472` and `RLIMIT_DATA` 3221225472/3221225472
(`out/rfc_budget_probe.txt`); the spawned point processes inherit both. The builder's notes say the budget path was not
checked end to end on an estimate-bearing world.

*Suggested fix:* a test that runs, each in a subprocess (the hard limit cannot be raised again in-process),
`record.py --worker-mem-gb G` with `atlas.build_world` replaced and `part.py --part <atlas> --worker-mem-gb G` with
`atlas.main` replaced, and asserts the same `LFVIZ_WORKER_MEM` and `RLIMIT_DATA` (as `scripts/rfc_budget_probe.py`
does), plus the recordings part's.

### RFC-3 (should-fix): atlas files are checked by size, the texts say «changed» and «digest»

*Where:* `visualizations/site/merge.py` 111–123 (`_files_of_atlas` → `sitelib.atlas_files_ok`, which compares sizes
only: `sitelib.py` 256–269) and its docstring l. 23 («when a file is missing or of another size or digest»);
`site/README.md` 20 («fails on a missing, doubled, stale or changed part»), 273; `pages.yml` 45 («a missing, doubled,
stale or changed part») and 293 («a stray or changed file»).

*Evidence:* `out/rfc_merge_probes.txt`: one byte flipped in `explore`'s first point, size kept → «WRITTEN … no
problem»; one byte flipped in `throws`'s base (whose sha256 is in the manifest) → «WRITTEN … no problem». A
recording's sha256 is checked (`merge.py` 104). The artifacts' transport does not close the gap:
`actions/download-artifact` v4.3.0 reports a digest mismatch as a warning only (`download-artifact.ts`:
`core.warning(\`Artifact '${artifactName}' digest validation failed …\`)`). (Before this change a whole world's
artifact was not checked at all; the gap is in the claim more than in the risk.)

*Suggested fix:* in `_files_of_atlas`, compare the base's and the pool's sha256 with the manifest's, and each point's
and the manifest's own file name with the first 8 hex digits of its sha256 (the names are content-addressed:
`p<i>.<hash8>.lfpt.gz`, `atlas.<hash8>.json`); a test with a same-size change. Or narrow the four texts to «of another
size».

### RFC-4 (should-fix): `SPLIT` ties this change to r03's uncommitted world

*Where:* `visualizations/site/plan.py` 54 (`SPLIT` names `r03_sorkin_plate_2d`); `tests/test_site_parts.py` 124;
`site/merge.py`'s default worlds (every world of `SPLIT`).

*Evidence:* `out/rfc_without_r03.txt` (a copy of the tree without `visualizations/r03_sorkin_plate_2d`): `plan.py
--matrix` prints «plan.SPLIT names 'r03_sorkin_plate_2d', not a world with recordings» and exits 2, so the check job
fails and no world is recorded or built; `tests/test_site_parts.py` 124 (`split_problems(worlds) == []`) fails in
viz-tests; `merge.py` reports «r03_sorkin_plate_2d: no such world». That fail-fast is right for a world removed from
the registry; the problem is the coupling: r03's world is uncommitted and its review (`../2026-12-20_internal_RB1-world-r03/`)
is a draft, so the framework change may well be integrated first. The builder's notes name it as an open item
(«Commit order»); nothing in the repository does.

*Suggested fix:* commit this change in the same push as r03's world, or take r03 out of `SPLIT` and `MINUTES` now and
add it back with its world, which has to be split from its first CI record (~318 min whole, against the job's 340).
The built-tests loop needs no change: it skips a world that is not in `rec/`.

### RFC-5 (nit): five `merge.py` refusals have no test

*Where:* `visualizations/tests/test_site_parts.py`.

*Evidence:* `out/rfc_mutants.txt`: M5 (the recordings' keys not compared: the test changes an atlas key and the
recordings list, never a recording's key), M9 (a part of an atlas the registry does not ask for), M11 (a world's folder
holding another world's index), M12 (a manifest outside `atlas/<id>/`), M13 (a recording's sha256: the test appends a
byte, so the size check catches it) survive. The code refuses each (`out/rfc_merge_probes.txt`: «a part of the atlas
'zzz', which the registry does not ask for», «its index is of the world 'u98_site_toy'»). M2 and M7 are caught only
through a crash (`FileNotFoundError` while copying, `OSError` from `os.replace`), not through the problem the code
reports.

*Suggested fix:* one line each in the existing tests (a same-size recording change, a stale recording key, an extra
atlas part, another world's index), and assert the messages of the missing-point and already-whole cases.

### RFC-6 (nit): `MINUTES` is incomplete, and its test cannot see a dead key

*Where:* `visualizations/site/plan.py` 64–72; `tests/test_site_parts.py` 141.

*Evidence:* `out/rfc_schedule.txt`: «parts not in MINUTES (counted 0, after the rest): ['r14_long_circuit.lenz',
'u45_power_electronics.lab.inductances']» (about 0.5 min each in run 49668654829, so harmless now). The test asserts
only `k.split(".")[0] in by_id`: a renamed atlas, or a world taken out of `SPLIT`, leaves a key that names no matrix
entry, and the world then counts 0 and starts after every listed job (as u45, last in the registry's order, started
26 minutes late in run 49668654829 and ended the record phase at 182 min).

*Suggested fix:* assert that every `MINUTES` key is a `stem` of this registry's matrix, and that every part of a split
world has a value (0 written out where it is negligible).

### RFC-7 (nit): the start order is an observation; the slack at 8 is about 2 minutes

*Where:* `pages.yml` 42 and 202; `site/README.md` 276; `plan.py` 59.

*Evidence:* GitHub's docs say only that the order of the matrix «determines the order in which the jobs are created»
(`workflow-syntax.md`, `jobs.<job_id>.strategy.matrix`); `max-parallel`'s section says nothing of order. Run
49668654829's record jobs did start in the matrix's order (`out/ci_run_49668654829_record_jobs.json`; `plan.py` 59
says so for that run). `out/rfc_schedule.txt` reproduces the builder's numbers: 128.0 min at 8 slots and at 20,
223.1 min in the registry's order (the comment says ~227), 181.6 min for the run itself (observed 181.8). But at 8
slots the last whole world ends at 126.1 min against u45 «soft»'s 128.0: the 44 jobs total 997 job-minutes, 124.6 per
slot, so about 15 more job-minutes (a few more worlds, or slower small jobs) make the slots, not the longest job, the
bound. If GitHub took the entries in another order: median 173.6, at most 229 min over 2000 random orders — every job
still far within its 340 min.

*Suggested fix:* «GitHub started run 49668654829's jobs in the matrix's order» instead of «GitHub starts …»; at 202,
«with ~2 minutes to spare at 8».

### RFC-8 (should-fix): the rules and STATUS still describe one record job per world

*Where:* `visualizations/RULES.md` 986 («check → record per world, cached by the key → build»), 994–996 (the
«Tests» list has no `tests/test_site_parts.py`), 1914 («in CI the `record` job's matrix entry per world makes both,
cached by the world key»); `AGENTS.md` §2 (its list of site scripts lacks `part.py` and `merge.py`); STATUS V57 (g),
whose «lasting remedy» is still «deferred» and describes another design («`site/plan.py` one entry and one key per
world, `site/record.py` no subset of atlases, `site/build.py` one `rec-<world>` artifact per world»), while
`pages.yml` 36 says «STATUS V57 (g), option C, done 2026-12-20» and `site/README.md` 263 cites «STATUS V57 (g), option
C»; STATUS never names an «option C» (it names R-W's W-3 options B, C and E–G).

*Evidence:* the files as they are. `AGENTS.md` §3 rule 12: «Every change updates, in the same commit, every document
it makes stale: … `STATUS.md`, … `visualizations/RULES.md`» — hence should-fix, not nit. The builder's notes name
RULES §10 and AGENTS §2 as stale («I do not own that file») and leave a STATUS text for the integrator.

*Suggested fix:* update RULES §9–§10 and AGENTS §2 with the split; enter (g)'s option C in STATUS (the builder's text),
so that the two citations resolve.

### RFC-9 (nit): the end-to-end claim has no kept output

*Where:* `site/README.md` 272–273 («checked end to end on `s03_projectile`»).

*Evidence:* the run and its logs are in the builder's notes outside the repository. This review's own end-to-end runs
are kept: three toy worlds identical but for `made` and `cpu_s` (`out/rfc_e2e_toys.txt`); a real world's
comparison (`scripts/rfc_e2e.py --world s24_ohms_law`) could not be run here (Environment), so on real worlds the
builder's s03 run is the only evidence, and it is not reproduced.

*Suggested fix:* keep the s03 comparison's summary (or a script and its output) where the README can point to it, or
cite the test only.

### RFC-10 (nit): `part.py` imports the world before its code signature is taken

*Where:* `visualizations/site/part.py` 56 (`registry.load(vid)`), before `R.main` / `A.main` take
`sitelib.code_signature` (`record.py` 359–365, `atlas.py` 739–745); the comment at 29–30.

*Evidence:* review R2-F F1's rule, as `record.py`'s docstring (47–50) states it: «every world's code is hashed before
any world is imported». The modification-time check still catches an edit in between: `STARTED_NS` is taken at the
import of `record` (l. 31), before l. 56, and `check_unchanged` compares every code file's mtime with it
(`sitelib.py` 135–146), so no wrong key can result; on CI the tree is read-only anyway.

*Suggested fix:* say so in the comment at 29–30, or take the atlas list from the registry's raw `VIZ` without
importing the world's code (or after the signature).

### RFC-11 (nit): `part.py`'s output is a part only in an empty folder

*Where:* `visualizations/site/part.py` docstring 13–14.

*Evidence:* `out/rfc_merge_probes.txt`: `part.py --part recordings` into a folder that holds the whole world leaves
an index with 2 recordings and 4 atlases (`record.py`'s `atlases=False` keeps the current entries), which `merge.py`
refuses as «not a part». CI's folders are empty; a local run into `visualizations/recordings/` is not.

*Suggested fix:* «into an empty DIR» in the docstring and `--help`, or refuse a `DIR/<world>/` that already has an
index.

## Confirmed (no finding)

* **Expressions and names.** `matrix.part` is missing in a whole world's entry; GitHub evaluates a nonexistent
  property to an empty string (`contexts.md`), so `STEM` is `<world>` and `ARTIFACT` `rec-<world>` as before, and the
  record step's `[ -z "$PART" ]` runs `record.py`; the empty entry's steps are all skipped (`matrix.world != ''`).
  For this registry's 44 entries the cache keys, artifact names and container names are distinct; no key is a prefix
  of another, also with the split worlds' old whole-world keys and case-insensitively (`actionUtils.ts`
  `isExactKeyMatch` compares with `sensitivity: "accent"`); no artifact name has a character upload-artifact forbids;
  every container name is valid; the longest key is 58 characters (`out/rfc_merge_probes.txt`). World ids
  (`registry._NAME` `^[surp]\d{2}_[a-z0-9_]+$`) have no `-` or `.`, so `<world>.<part>` is unambiguous and the
  prefix argument holds for every world, not only the split ones.
* **Cache.** `actions/cache` searches a prefix-match of `key` when it finds no exact one (`dependency-caching.md`,
  «Cache key matching»); on a prefix-match `cache-hit` is `false` (`restoreImpl.ts`), on a miss it is not set — either
  way the record step runs. A split world's old whole cache is never restored under a part's key; a world taken out of
  `SPLIT` again may restore its old whole cache when its key is unchanged, which is valid content. Partial hits share
  one key per run (every part carries the world key), so a run never mixes parts of two keys. `push` and
  `workflow_dispatch` may write caches (the low-trust trigger restriction does not apply).
* **Artifacts.** `actions/download-artifact` at the pinned SHA: with `pattern` and without `merge-multiple` every
  artifact goes to `path/<artifact name>` (one match too), zero matches end without error, and it lists only the
  latest artifact of each name (`listArtifacts({latest: true})`), so a re-run's artifacts do not double. `rec-*` and
  `part-*` do not overlap (26 and 18 of this matrix's 44). The merge step creates `parts/` when nothing was
  downloaded.
* **A failed part** uploads nothing (the upload step needs success); `merge.py` then names the missing part, the
  `!cancelled()` steps build and check what is there, the check fails, the smoke tests and the Pages upload are skipped,
  and deploy (which needs build) does not run. A re-run of the failed jobs records only that part; the others come
  from their caches. The build job's `if` is unchanged.
* **The merge step's permissions:** `download-artifact` writes `rec/` and `parts/` as the runner's user; the
  container runs as `$(id -u):$(id -g)`, mounts `parts/` read-only and writes `rec/` (the same pattern as the
  fixtures step). The image has no `USER`, so the other steps run as root and read those files.
* **The built-atlas tests** in the build job run on the merged `rec/` (what the site is built from), on every build,
  cache hits included (before: only after a fresh record); each of r01, r03 and r14 has `-k built` tests reading its
  `LFVIZ_R0x_ATLAS`, and their `built` fixture fails on a missing or stale key; a world absent from `rec/` is skipped
  and left to the check; `docker run … || rc=1` keeps the loop going under `bash -e`.
* **Exactness.** For a world whose recordings and atlases are within the world's target, `record.py`'s world thinning
  (`while sum(recordings) + atlases > target`) does not run in the whole job, and the recordings part's file thinning
  is the same code on the same streams, so the merged world is the whole job's; above the target `merge.py` refuses,
  which is stricter than the whole job (it writes a world it cannot thin further). The four split worlds are far below
  12 MB (r01 2.79 MB, r03 3.98 MB by their READMEs; r14 and u45 0.45 and 2.65 MB in this host's older recordings).
  End to end on `s97_axis_toy`, `s96_circuit_toy` and `u96_lab_toy` (axis screens, the circuit images, a lab step):
  every file byte-identical, the index different only in `made` and `cpu_s`, the merged world `present` by
  `sitelib.status`/`atlas_status` (`out/rfc_e2e_toys.txt`); the test does the same on `s98_atlas_toy` (refused points
  included).
* **Memory and refusals.** An atlas part runs under the budget and hard limit of the whole world's job
  (`out/rfc_budget_probe.txt`); refusals come from the worlds' estimates against that budget, so they are the same.
  The whole job's builder process also holds the recordings' streams while it builds the atlases; a part does not, so
  a part can only fail less often for memory, not refuse differently. `--jobs 4` and `--memory=12g` are the same.
* **An unknown part** is refused (`part.py` exit 2), as it must be: `atlas.py --atlas typo` builds nothing and ends 0.
* **Rules:** SPDX lines in the three new `.py`; `--help` of `part.py`, `merge.py` (and `plan.py`) works; no
  temporary-folder or host path in the changed files; «the owner»; the one gendered pronoun in `site/README.md` was removed; actionlint
  1.7.7 is clean.
* **The timing reasoning** (record phase ~129 min, longest job first) is reproduced on the run's data (RFC-7 for the
  slack and the order). Even on a runner twice as slow, every part ends within 340 min (u45 «soft» ~256 min).

## What only a real CI run can show

* Not shown here, and not by CI either: a real world's parts merged against its whole job (the builder's s03 run is
  not reproduced; `scripts/rfc_e2e.py` does it locally). CI's first split run checks r01, r03, r14 and u45 only through
  the merge, their built-atlas tests and the site's check, never against a whole job of the same code.
* r03's parts' minutes (`MINUTES` holds estimates from its private build: CPU × 0.32, recordings × 0.85): with r03's
  parts 1.5 times slower the record phase is ~153 min (`out/rfc_schedule.txt`).
* Whether GitHub keeps starting the matrix's jobs in its order (RFC-7).
* The first record of r01, r14 and u45 in parts (all miss: new keys) and the merge of real parts made on runners, with
  the r01, r03 and r14 built-atlas tests on the merged folders, and how long the r03 built tests take in the build job
  (the step's name says «seconds»).
* The new job names (`record (world, part, key, false)`) in any tooling that reads them.
