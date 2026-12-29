# `visualizations/site/`: the recordings and the public site

Developer notes for the scripts that make the public site (GitHub Pages, `https://ildar-idrisov.github.io/lfphys/`)
and the generated parts of the root READMEs. The site is the player in static mode: it plays saved recordings of the
demonstrations, shows their screens Watch, Explore and Lab work from precomputed **atlases** (`../RULES.md` §10), and
reads the catalogue from JSON files; nothing is computed there. A local server computes every
scenario live and can play the same recordings (`/run?rec=<world>/<rec>`).

All scripts run from `visualizations/` in the project's Docker image, on the CPU (`LFPHYS_NO_GPU=1`), with a memory cap.
This folder is not a Python package (`site` is a standard module's name): each script puts this folder and `server/` on
`sys.path`; `sitelib.py` holds what they share (paths, the recorder's version, the budgets, the keys).

| file | does |
|---|---|
| `record.py` | the offline recorder: `--world ID` (repeatable), `--all`, `--stale`, `--rec ID` (no atlases), `--no-atlases`, `--out DIR` (default `visualizations/recordings/`, git-ignored), `--worker-mem-gb N`; after a world's recordings it builds its atlases (`atlas.py`) |
| `atlas.py` | the atlases of the screens Explore and Lab work: `--world ID` (repeatable), `--atlas ID`, `--all`, `--stale`, `--out DIR` |
| `fixtures.py` | what a browser test against a server needs, built now: `--out DIR [--world ID …]` (default the toy worlds `s98_atlas_toy` and `u96_lab_toy` of `tests/site_worlds`, found through `LFVIZ_EXTRA`, which it sets); serve `DIR` with `LFVIZ_RECORDINGS`. A server's player refuses a stale atlas (`expected`), so the committed fixture `tests/site_worlds/recordings/` serves only the player's Node tests |
| `plan.py` | every (world, recording) and every (world, atlas) with its key and state (`present`, `stale`, `missing`) against a folder; `--matrix [--rerecord stale\|all]` prints the CI matrix (the world key covers the recordings' and the atlases' keys; a world of `SPLIT` is one entry per part, [CI](#ci)) |
| `part.py` | one part of a split world: `--world ID --part recordings\|<atlas> --out DIR [--worker-mem-gb N] [--jobs N]` (the recordings as `record.py --no-atlases` makes them, or one atlas as `atlas.py --atlas` builds it under the same memory budget); `DIR/<world>/` must not hold an `index.json` yet |
| `merge.py` | `--parts DIR --out DIR [--world ID …]`: the split worlds' parts (`DIR/<any>/<world>/`) merged into `DIR/<world>/` as one job of the whole world writes it; fails on a missing, doubled, stale or changed part (a file of another size or content, as far as its index, its manifest and its content-addressed name record it) and on a world over its target ([CI](#ci)) |
| `build.py` | `--recordings DIR --out DIR --base /lfphys/`: the static site |
| `check.py` | `SITE [--base /lfphys/] [--allow-missing]`: completeness and budgets of a built site; exit 1 on a failure |
| `readme.py` | the catalogue sections of `README.md`, `README.ru.md` (every language of `LANGUAGES.md`); `--check`, `--print LANG` |
| `news.py` | the «new» badge's list `player/assets/news.json`: its completeness against the registry (used by `check.py` and `tests/test_site_registry.py`), the build's dating of what is not public yet; run alone, the problems and what is new today ([The «new» badge](#the-new-badge)) |
| `posters.mjs` | Playwright: `docs/images/<id>.jpg` (1200 px wide, JPEG, ≤ 150 kB) and `docs/images/posters.json` |
| `../../.github/workflows/pages.yml` | the GitHub Actions workflow of the site (active since 2026-11-14) |
| `site.json` | `{"published": true \| false, "url": "https://ildar-idrisov.github.io/lfphys/"}`: whether the public site is live, and where (the owner sets `published` at the go to publish; `true` since the site's publication) |

## Recordings

A world's `VIZ["recordings"]` lists what the site plays: `[{"id", "preset", "seconds", "fps"[, "speed", "seed",
"script", "poster"]}]` (`registry.RECORDING_LIMITS`; laboratories have none). `record.py` runs each spec headless with
`lfviz.sim.Runner` on a frame clock of its own:

* the world's start (header and what it emits while being built), `state` (start, then playing), then exactly
  `seconds × fps` frames: the first at the world's start, each next one `speed / fps` of world time later, with no
  wall-time budget;
* a `script` entry `{at, cmd, args}` (`set`, `action`, `view`, `new_world`) is applied at frame `round(at × fps)`: the
  world is advanced to that frame's time, the command applied, then the frame drawn;
* `end {reason: "recording"}`; `checkpoint`, `command`, `resumed`, `record_segment` (and `busy`, `scene_export`) are
  dropped;
* an error message of the world, an exception, or a check whose last state is ✗ fails the recording (a check marked
  `expected` is a ✗ on purpose and does not); the index entry counts the checks' last states (`checks`).

The same spec recorded by the same code is the same bytes (`tests/test_recorder.py`): the frames carry no `cpu_ms` and
no `speed_actual` (the CPU time of the whole recording is the index entry's `cpu_s`), and the header's kernels
(`backend.used`) are reset before each recording, so a world recorded alone or after another gives the same file. A
seeded stochastic recording is one realisation: a live run with the same seed advances on another frame clock and draws
another realisation with the same statistics.

Budgets (gzip -9, decimal MB; `sitelib.BUDGET`, design §4.3): over the target (3 MB per file, 12 MB per world) the
recorder keeps every k-th frame (the first, the last and the poster frame always; every other message always), never
fewer than 2 frames per played second, and does not thin when that saves less than 10 % (a large message that is not a
frame dominates, as u38's volume). Over the hard limit (10 MB, 25 MB) the recording fails: shorten `seconds` or lower
`fps` in the spec.

Output per world (CONTRACT S/P):

```
<out>/<world>/<rec>.<hash8>.lfrec.gz    gzip -9 of the LFVREC1 stream; hash8 = sha256 of the file (Pages caches 10 min)
<out>/<world>/index.json                {world, version, recorder, recorder_hash, code_hash, made, recordings: [{id,
                                         preset, label, file, seconds, fps, speed, seed, frame_stride, frames,
                                         frames_recorded, bytes, bytes_gz, poster, poster_t, poster_frame, t_end, worlds,
                                         script, checks, cpu_s, sha256, key, version, code_hash, made}]}
```

`frames` counts the frames in the file, `frames_recorded` those recorded (`seconds × fps`); `frame_stride` is what the
player counts each frame as (it opens the file with its own `history_start`); `poster_t` is the world time of the
poster frame and `poster_frame` its index among the frames in the file. Each entry carries its own `version`,
`code_hash` and `made`; a recording not made now (`--rec`, or one that failed) keeps its old entry only when its key is
still the current one, else the entry and its file are dropped.

The key of a recording is `sha256(spec + RECORDER_VERSION + recorder_hash + registry.code_hash(world))[:16]`.
`sitelib.recorder_hash()` covers `record.py`, the image's `docker/requirements.lock` and `docker/Dockerfile`, and the
budgets that decide the thinning (`BUDGET` of a file and a world, `MIN_KEPT_FPS`), so a change of the recorder or of a
locked library makes every recording stale (`tests/test_code_hash.py`). `code_hash` covers the
world's folder, the Python files of the worlds it imports (`registry.world_imports`; r01 and r13 → r12), `lfviz` and
the engine, so a change there makes recordings stale; the server process's own modules
(`registry.SERVER_ONLY`: `app.py`, `runs.py`, `atlas_live.py`, which no worker imports) are left out, so an edit of a route
re-records nothing (the live points' own key covers `atlas_live.py`: `atlas_live.point_key`). `RECORDER_VERSION` is raised when the recorder writes something different. The catalogue's entries carry the
server's `code_hash` of each world (`registry.code_hash_current`: recomputed when a code file's size or time changes), and the player's recording badge
names both codes when the recording's differs (design §4.6).

The keys name the code that ran (review R2-F F1): `record.py`, `atlas.py` and `fixtures.py` hash every world's code
(`sitelib.code_signature`) before they import any world, key the world's output with that hash, and before they write
the world they hash it again and check that no file of it changed after the script started
(`sitelib.check_unchanged`). When it changed, nothing of that world is written (its index and files stay as they
were; the atlases are built in `<atlas>.tmp` folders and installed only then) and the run reports «the code changed
during the build … run again».

Locally, in Docker (at most 12 GB, a few containers at a time on a shared host; create `visualizations/recordings/`
first, or Docker creates the mount point as root):

```
docker run --rm --name lf-rec --memory=12g -e LFPHYS_NO_GPU=1 --user "$(id -u):$(id -g)" \
  -v "$PWD:/lf:ro" -v "$PWD/visualizations/recordings:/lf/visualizations/recordings" -w /lf/visualizations \
  lfphys-viz python3 site/record.py --stale
```

The server serves that folder at `/recordings/<world>/<file>` and lists it at `GET /api/recordings`
(`{worlds: {<world>: index.json}, site: the address of site.json or LFVIZ_SITE_URL, published: site.json's, expected:
{<world>: {version, code_hash, recordings: {id: key}, atlases: {id: key}}}}`; `expected` are the keys the code on that
server gives, `lfviz.app.expected_keys`; the site's `api/recordings.json` carries the same); `LFVIZ_RECORDINGS` points
it elsewhere. The player falls back to the public site's recording only when `published` is true and the site's index
has the same world version, and to the site's atlas only when, besides, the site's atlas key is the expected one
(integrator D11); otherwise the screen is greyed with its reason.
`/images/<file>` serves `docs/images/`.

## Atlases

An **atlas** is the set of computed points of one Explore screen (its id is the screen's) or of one lab step
(`<screen>.<step>`) on the grid of its controls (`registry.atlases_of`; design
`../../lfphys/sources/explore_2026-11-14_design.md` §1). `atlas.py` computes every point with `lfviz.headless.run_spec`,
the same runner as the recordings and the server's live points: the screen's preset, its `fixed` values and the grid
values on top, the screen's seed, frames every `frame_dt` of world time from t = 0 until the screen's stop rule. A point
the world refuses (`check_params`, its memory estimate or its constructor, as u32 refuses d ≤ a) is `refused`, its text
kept for the player; a point that fails (an error, an exception, a check ending ✗, the stop event not reached) fails the
atlas.

```
<out>/<world>/atlas/<atlas>/atlas.<hash8>.json   the manifest: {world, atlas, screen, step, atlas_version, key, version,
                                                  code_hash, recorder_hash, seed, preset, fixed, controls, frame_dt,
                                                  stop, base: {file, bytes_gz, sha256}, points: [[file | null,
                                                  bytes_gz, state]], refusals, checks, quant, references (lab steps:
                                                  one per law), bytes_gz}
<out>/<world>/atlas/<atlas>/base.<hash8>.lfpt.gz the default point's header (quantised as the screen says)
<out>/<world>/atlas/<atlas>/p<i>.<hash8>.lfpt.gz the point i (row-major, the last control fastest): a header delta
                                                  against the base, naming it ("$base": the base file's sha256), the
                                                  world's messages, end {reason: "atlas"}
<out>/<world>/index.json                          + atlases: [{id, screen, step, file, key, points, refused, bytes_gz,
                                                  checks, cpu_s, version, code_hash, made}]
```

The atlas key is `sha256(atlas spec + ATLAS_VERSION + recorder_hash + registry.code_hash(world))[:16]`; the spec covers
the preset, the fixed values, the controls' values and defaults, the seed, `frame_dt`, the stop rule, what is dropped,
the quantisation and the ids of a lab step's laws' references (labels change no byte). `recorder_hash` covers
`atlas.py` and `../server/lfviz/headless.py` too. The same spec and code give the same bytes, the manifest included
(it holds no build time or CPU time: those are the index entry's `made` and `cpu_s`; `tests/test_atlas.py`), on the
same CPU type: numpy's SIMD paths (AVX2, AVX-512) can change the last bits of a world's computed values, so a point
built on GitHub's runners and one computed on another CPU may differ there (u32's coherence by up to 4·10⁻¹⁰ relative;
review R-F F8). An atlas not built now keeps its index entry only while its key is current and all its files are there
(`sitelib.atlas_files_ok`; review R2-F F7); an atlas is `present` only when its manifest, its base and every point it
names are there with their sizes (`sitelib.atlas_status`), so `--stale` rebuilds one with a missing point. A point
stopped by an event never ends on the stop event's own frame (`headless.run_spec` makes one more frame; the builder
refuses one that does: review R2-F F3), its counters read whole numbers (NaN and ±inf fail the atlas: R2-F F4), and
every instrument of the atlas's lab steps has something to read at its end (R2-F F5).

**Budgets** (`sitelib.BUDGET`, gzip, decimal): a point 150 kB target / 400 kB limit; an atlas 6 MB / 12 MB; a world,
recordings and atlases together, 12 MB / 25 MB; the site 600 MB / 900 MB. Over a limit `atlas.py` fails the atlas and
`check.py` the site; over a target they warn (`sitelib.ACCEPTED` with `("<world>", "atlas:<id>")` says why one is
accepted). Measured on 2026-11-17 (local re-recording with the pinned image): s03 Explore 940 points (10 refused)
5.85 MB in 11 s of CPU (largest point 12.9 kB), its lab steps 39, 46 and 89 kB, its world 6.11 MB, recorded in 25 s;
u32 Explore 48 points 5.50 MB (largest point 132.7 kB) in 93 s of CPU, its world 8.15 MB, recorded in 113 s. The test worlds of `tests/site_worlds/` (`s98_atlas_toy` with a refused point and two laws in its lab step,
`u97_atlas_hog` over the budgets, refusing in its constructor or failing a check on purpose) and their built fixture
(`tests/site_worlds/recordings/`, remade by `tests/site_worlds/make_fixture.py`; `tests/test_atlas.py` fails when the
builder would make other bytes) are what `tests/test_atlas.py`, `test_site_build.py` and the player's Node and browser
tests run on.

Locally the atlases come with the recordings (`record.py --world ID` or `--stale`, the command above); only the atlases:

```
docker run --rm --name lf-atlas --memory=12g -e LFPHYS_NO_GPU=1 --user "$(id -u):$(id -g)" \
  -v "$PWD:/lf:ro" -v "$PWD/visualizations/recordings:/lf/visualizations/recordings" -w /lf/visualizations \
  lfphys-viz python3 site/atlas.py --world s03_projectile
```

The server serves them under `/recordings/<world>/atlas/<atlas>/<file>`; on a server the screens can also compute a
point off the grid (`POST /api/atlas/<world>/<atlas>/point`, `lfviz/atlas_live.py`; `../RULES.md` §3, §10): its key
follows the code on disk (`registry.code_hash_current`, checked by the files' times; the point's process hashes the
code before and after it computes and nothing is cached when it changed), its answer names its key, code and time
(`X-LF-Key`, `X-LF-Code`, `X-LF-Made`), its header names its base (`$base`), and `full_header: true` gives it with a
full header for a player whose base is another.

## The site

`build.py` writes `index.html`, `run.html`, `legal.html`, `worksheet.html` (the player's pages with `<meta name="lf-mode"
content="static">`, `<meta name="lf-base" content="<base>">` and the import map's `/static/`, `/viz/` and `three` made
relative; nothing else in a page is rewritten), `404.html` (its own, links with the base), `static/` (the player without
its tests and `legacy/`, and `static/locales/<lang>.json`; in `static/assets/news.json` every `null` date replaced by the
build's day, [The «new» badge](#the-new-badge)), `viz/<id>/` (each world's `web/`), `api/viz.json`,
`api/viz/<id>.json` (also under each old id), `api/audiences.json` (`GET /api/audiences`: the audiences and the sections
with their labels), `api/planned.json`, `api/recordings.json`, `api/health.json` (the citation),
`aliases.json`, `recordings/` (with the atlases, `recordings/<world>/atlas/<atlas>/`), `images/<id>.jpg`,
`legal/<name>` (the licence page's full texts) and `site-manifest.json` (every file's size and sha256; every world,
recording and atlas with its key and state).

`check.py` fails on: `api/recordings.json` without `expected`, or with keys other than the registry's now; a registry
world, recording or atlas missing from the manifest or the site, or stale; an atlas's
manifest that disagrees with the index or with its files (a point's size or sha256, the base, a refusal), or that counts
a check ending failed; a file that differs
from the manifest or its index; a recording whose index entry counts a check that ends failed; a page without its metas
or import map, or with an absolute `/static`, `/api`, `/viz` outside the import map; a script (`static/**/*.js`,
`viz/**/*.js`) with an absolute server address (`"/api…"`, `"/run…"`, `"/runs…"`, `"/settings…"`, `"/legal…"`,
`"/recordings…"`, `"/images…"`, `"/ws…"`) in a string literal; a catalogue world without `viz/<id>/view.js`, or a named
picture without `images/<id>.jpg`; a missing catalogue, audiences or i18n file; `api/recordings.json` that disagrees with
`site.json`; `static/assets/news.json` missing, malformed, with an undated entry, or not naming every world and screen
of the catalogue (the registry's own) as new or known, or naming another; a hard limit exceeded (file 10 MB, world 25 MB
with its atlases, atlas point 400 kB, atlas 12 MB, poster
400 kB, site 900 MB). Over a target it warns, and on
an index entry or a file the registry does not ask for (`build.py` copies only the entries it asks for), and on the
entries of `player/assets/news.json` not public yet (`null`).

### The «new» badge

The owner's choice of 2026-12-05 (`AGENTS.md` §1; `visualizations/RULES.md` §9 «New worlds and screens»): new worlds
and screens are marked «new» on the start page and on the demonstration page for 30 days after they go public. The list
is `player/assets/news.json`: `"days": 30`; `"new"`, `"<world>"` or `"<world>/<screen>"` → the date it went public
(`YYYY-MM-DD`, UTC) or `null` (not public yet: shown as new); `"known"`, every world and screen public before. Every
world and screen of the registry must be in one of the two (a new world's entry covers its screens): a new one fails
`tests/test_site_registry.py` and `check.py` until it is listed, as new with `null`.

**At a deploy**: in `player/assets/news.json` set every `null` of what goes public to the deploy's date (UTC), and
commit it before starting the deploy (the workflow builds from that commit). If it is left `null`, the site's copy
carries the build's day (`build.py`), so the badge still ends 30 days after that build, but the next build would date it
again: set the date. `python3 site/news.py` shows what is new today and what has no date yet.

Locally:

```
python3 site/build.py --recordings recordings --out /tmp/site --base /lfphys/
python3 site/check.py /tmp/site --base /lfphys/
cd /tmp && mkdir -p srv && ln -s /tmp/site srv/lfphys && cd srv && python3 -m http.server 8000   # http://127.0.0.1:8000/lfphys/
```

## The READMEs and the pictures

`readme.py` regenerates the section between `<!-- BEGIN generated: catalogue (visualizations/site/readme.py); do not
edit -->` and `<!-- END generated -->` in every language's README; everything outside the markers is written by hand.
Per audience: its worlds by section in teaching order; the school's planned items by section; the university's and the
research's planned items folded (`<details>`) after their worlds; the laboratories and the planned benches. The links to
the public site follow `site.json`: while `published` is false each world names its recordings without links and one
line at the top says, in the README's language, that the site is being prepared and the recordings play on a local
server; with `published` true every recording is linked (`<url>run.html?rec=<world>/<rec>`, plus `&lang=<code>` in a
README of a language other than the default, since the player does not follow the browser's language). To publish:
set `"published": true`, run `readme.py`, commit both.
The texts are the registry's `T` rendered with `lfviz.i18n.render_in`, so a new text needs its translation in the
catalogues (`tests/test_i18n.py`). `tests/test_site_registry.py` fails when a README is out of date or a world has no
picture.

`posters.mjs` takes each demonstration's picture at the poster frame of its first recording, played on a private server
with the local recordings; a laboratory's from a live run of its scenario (`LAB_PRESET`) after a few seconds of computing,
or, when its phenomenon needs world time, once the run reaches `LAB_T` (p04: the Kármán street at t = 6 s, about
20 minutes on the CPU); `--run <lab>:<run id>` takes it from a run already computed on that server. A picture is remade
only when its recording's key changed (`docs/images/posters.json`) or with `--force`. Its header has the Docker command.

## CI

`.github/workflows/pages.yml` (design §5.2): `check` (the image, the completeness, site and key tests, the player's Node
tests `player/js/tests/*.test.mjs` in the `node:24` image — the JS decoder bit for bit with Python, the header merge,
the fit's parity: integrator D15 —, the matrix), in parallel with
`viz-tests` (the whole visualizations suite, in shards: the workflow's `shard` list) and `engine-tests` (the engine's suite); `record` (after all
three: one job per world, restored from the cache by the world's key, recorded on a miss on the CPU with
`--memory=12g` — the recordings, then the world's atlases, in the same matrix entry — and saved under the key; a GitHub
cache entry cannot be replaced, so after a forced re-record of a key already cached the save only warns and later runs
restore the entry saved first; a world of `plan.SPLIT` in parts, below), `build` (`merge.py` for the split worlds, the
tests of r01, r03 and r14 that read their built files (`-k built`), `build.py`, `check.py`, the smoke test
`tests/browser/site_smoke.mjs` in EN and RU on the site served under `/lfphys/` by `python -m http.server`, every
recording played), `deploy`. **Deployment is the owner's go:** the workflow starts only by hand (Actions →
pages → Run workflow), for a deploy, at most once a week (the owner, 2026-12-29); a push starts nothing, and the `deploy`
job runs only with `deploy: true`. Every
action is pinned to a commit SHA, its tag in a comment, and the container images by digest. Pages (source "GitHub
Actions") and the workflow are active since 2026-11-14 on the owner's go; `site.json` says whether the site is
published, and so whether the README links to it.

**Split worlds** (STATUS V57 (g), option C, 2026-12-20). A world whose one record job would come near the job's 340
minutes is listed in `plan.SPLIT` (r01, r03, r14, u45; the measured minutes and the reasons are in its comment) and
recorded in parts: one matrix entry `{world, part: "recordings", key, force}` and one per atlas `{world, part: <atlas>,
key, force}`, all with the key `<world key>.<hash>` (`plan.part_key`: the hash is the first 8 hex digits of
`part.py`'s sha256), so that a part is recorded again exactly when its world would be (the recordings' thinning counts
the atlases' bytes) and when `part.py` changes (it sets an atlas part's memory budget, which decides the points
refused for their memory; a GitHub cache entry cannot be replaced, so only a new key brings a change into the cache),
while the whole worlds' keys stay the world keys. `part.py` records a part under the memory budget of the whole world's
job (tested in subprocesses), into a folder that does not hold the world yet; its job caches it as
`rec-<world>.<part>-<key>` (no cache key is a prefix of another: `actions/cache` restores a prefix-match of the key
when it finds no exact one) and uploads it as `part-<world>.<part>`; a whole world keeps `rec-<world>-<key>` and
`rec-<world>`. The build job downloads the parts without `merge-multiple` (each into `parts/<artifact>/`) and
`merge.py` writes each split world into `rec/<world>/` as its whole job would have: the same files and the same
index but for `made` and `cpu_s`, which differ between any two builds (`tests/test_site_parts.py` on the toy world
`s98_atlas_toy`; end to end on `s03_projectile`, 1022 files, by the review's script `scripts/rfc_e2e.py` with its output
in `response_checks/` of
[`reviews/archive/2026-12-20_internal_site-record-split/`](../../reviews/archive/2026-12-20_internal_site-record-split/)).
A missing, doubled, stale or changed part fails the merge — a file is checked against its size and content as far as
the files record them: a recording's sha256 in its index, an atlas's base and pool sha256 in the manifest, and the 8
hex digits of its sha256 in every atlas file's content-addressed name, the manifest's included —, and so does a world
whose recordings and atlases are over the world's 12 MB target: `record.py` thins the recordings while the whole world
is over it, which a recordings part recorded without its atlases cannot do (s46, 12.5 MB, stays whole). The matrix
lists the longest jobs first (`plan.MINUTES`, measured CI minutes). GitHub's docs say that a matrix's jobs are created
in its order and that the order matrix jobs run in is not guaranteed; that they start in the matrix's order as
`max-parallel` frees a slot was observed in run 49668654829, not documented. In that order the record jobs end with
the longest part (~129 minutes; at 8 at once the other jobs end by ~126); in another order later (at most ~229 minutes
in 2000 random orders), every job still far within its 340 minutes.

The smoke test checks that no request leaves `/lfphys/` and none goes to `/api/`, that the start page and an audience
page render in EN and RU, that a recording plays (the timeline moves, the checks appear, the canvas is drawn), that
every recording loads with the index's frame count and lands on `poster_t` at `poster_frame` (an old id too), that an
unknown recording id is said with a link to the start page, that `run.html?id=…` says the site plays recordings only,
that the laboratories are greyed with their note, that the school banner is honest, that every screen of every world
with screens opens (Watch, Explore, Lab work) and a lab's worksheet renders, and that `legal.html` shows the texts. `ALL_RECS=0` plays only one recording.
