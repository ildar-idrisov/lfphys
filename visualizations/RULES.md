# Visualizations of the consequences of hypotheses: rules, folder contract and the one API

This file applies to every visualization in `visualizations/` and to every agent that builds or changes one.
Owner guide: `README.md` (English) and `README.ru.md` (Russian). Rules for the whole of `engine/`: `../AGENTS.md` (§3
points here). This file and the other developer texts are in English; the interface and the user documents exist in
every language of `../LANGUAGES.md` (§7).

## 0. The owner's directions (verbatim, 2026-10-22)

> создай отдельную папку с визуализациями для отображения следствий по гипотезам, пропиши это в инструкциях. в ней по
> моему запросу должна создаваться подпапка и делаться визуализация в виде плеера как в проекте
> [путь к другому проекту владельца — опущен при публикации, 2026-11-12]
> с одним общим сервером для запуска разных визуализаций и вещанием в локальной сети, чтобы я мог зайти на отдельный
> порт со своего ноубтука [адрес в локальной сети]:port, выбрать одну из визуализаций и в интерактивном режиме поиграться с ней.
> плеер и сервер один в докере и единым api для всего проекта
>
> все визуализации поднимаются по запросу с браузера мною. все визуализации должны быть точно выверены и согласованы с
> общепринятой физикой, допускается только вносить изменение для исследования какого-то эффекта, например если я получил
> новое доказательство и хочу его проверить или я хочу намеренно изменить какое-нибудь известное правило/закон, чтобы
> посмотреть как все будет работать без него.
> все визуализации должны отображать результат из расчетов текущего запуска, а не из известного факта, т.е. если свет
> формирует дифракционную решетку, то она должна рисоваться как следствие запуска, а не просто появляться, потому что
> это известный факт, т.е. визуализации должны иметь четкие прифинно-следственные связи в запуске.

## 1. Folder contract

```
visualizations/
  README.md              owner guide (English; README.ru.md: Russian): start, open from the laptop, use the player
  RULES.md               this file
  locales/               the framework's catalogues (server, player, catalogue, instruments): <lang>.json (§7)
  docker/                Dockerfile, docker-compose.yml, requirements.lock (pinned)
  server/                serve.py + package lfviz (protocol, params, runner, worker, run manager, HTTP/WS API; the
                         slice planes of 3-D worlds: lfviz/planes3d.py; the headless runner of recordings and atlases:
                         lfviz/headless.py; «compute live» of an atlas point: lfviz/atlas_live.py)
  player/                the one player: start page (index.html, js/start.js), runs page (runs.html), run page
                         (run.html; also a saved recording, ?rec=, and a demonstration's screens, ?demo=: js/demo.js,
                         watch.js, explore.js, lab.js, atlas.js, fit.js, record_core.js, assets/demo.css; §10), the
                         worksheet page (worksheet.html, js/worksheet.js), js/base.js (MODE, BASE, url, page: the same files
                         on the server and on the public site, §9), shared JS/CSS, the 3-D environment (js/env3d.js over js/scene3d.js and js/slices.js; the camera window
                         js/imagewin.js); vendor/: third-party modules, unmodified (three.js r185.1, MIT;
                         vendor/README.md)
  tests/                 server/API tests and the test harness
  runs/                  run records (git-ignored; limits: keep days, quota; "keep" protects a record)
  site/                  the public site's scripts (§9; site/README.md): record.py (the offline recorder), atlas.py
                         (the screens' atlases, §10), plan.py, build.py, check.py, readme.py (the root READMEs'
                         catalogue), posters.mjs, sitelib.py; its
                         workflow is .github/workflows/pages.yml
  recordings/            the recordings of the demonstrations (git-ignored; made by site/record.py): <world>/index.json
                         and <world>/<rec>.<hash8>.lfrec.gz; the atlases <world>/atlas/<atlas>/ (manifest, base,
                         points; §10); served at /recordings/ (LFVIZ_RECORDINGS overrides it)
  planned.json           the planned items of every audience (S01–S45, U01–U30, R01–R10, benches p05–p07): id,
                         audience, section, title (an English msgid), grades/curriculum, batch, state, related
  pNN_<slug>/            ONE FOLDER PER LABORATORY (playground section, plan P15; §6): the same files,
                         VIZ["audience"] = "playground" (kind "playground")
  sNN_ uNN_ rNN_<slug>/  ONE FOLDER PER VISUALIZATION, created on the owner's request; the prefix is the audience
                         (school, university, research; AGENTS.md rule 14) and the number the item's id in the plan
                         (lfphys/sources/audiences_2026-11-12_plan.md: u32_double_slit is U32). The old ids vNN_<slug>
                         (before 2026-11-13) are aliases: registry.ALIASES
    __init__.py
    viz.py               VIZ = {id, title, summary, purpose, version, schema, simulation, audience, section, ui,
                         teaser, related, recordings, screens; school: curriculum; university: courses; research:
                         question, prior_art, status} (§8)
    engine/              the apparatus logic over lfphys (Python), no drawing; physics itself lives in ../lfphys
    web/view.js          the drawing (ES module, createView(ctx)), no physics
    tests/               physics tests: every route against a closed form or a second method
    locales/             the world's catalogues: <lang>.json, msgid -> translation (§7)
    README.md            the model in full: equations, what is computed, checks, approximations, sources
    README.<lang>.md     the same in every other language of ../LANGUAGES.md (README.ru.md)
```

A new visualization is a new `sNN_`/`uNN_`/`rNN_<slug>/` folder (a laboratory `pNN_<slug>/`), its number the plan's
id of the item; the server and the player pick it up without changes (`registry.py` discovers folders and checks
their `VIZ`, §8; the start page lists them, the run page loads `web/view.js`). When the item lands, its entry in
`planned.json` is left to the site's build, which drops a planned id that exists as a folder.

**The physics engine.** Since 2026-10-23 the physics of all visualizations lives in one library, `../lfphys/`
(owner: «выделяй в отдельную библиотеку движок для физики … а отдельная симуляции или визуализации должна быть
оберткой над этим движком»). Its core holds established physics only; approximations, interpretations, models and
alternatives are separate layers (`../lfphys/LAYERS.md`, `../lfphys/README.md`). A visualization is a wrapper: its
`engine/` keeps the apparatus and the orchestration, imports the physics from `lfphys`, and lists the modules a world
uses in `Simulation.engine_modules()`; the player shows them with their layer. `engine_modules()` names modules, or one
dataset of a module as `module:part` (e.g. `core.data:air`, an entry of the module's `DATASETS`), so that the panel
lists only what the world uses (review R-W F8, integrator D10). Physics a visualization needs and the
engine lacks is added to the engine, with its tests, not to the visualization.

## 2. Physics rules (owner's directions made operational)

1. **Computed in the run, never drawn from a known result.** Every visible consequence (a wavefront, a delay, an
   interference pattern, a clock reading, a measured speed) is the output of the run's own computation from its
   inputs. Closed-form results of the known theory may appear only as **references in the checks panel**, next to
   the computed value, never in place of it.
2. **Causality inside the run.** The world advances in simulation time. A consequence is revealed to the viewer only
   when the run's time reaches it. An action changes the world at the current event; pending (future) consequences
   that depended on what was changed are withdrawn and recomputed; the past is never rewritten.
3. **Accepted physics by default.** Every law parameter has a `standard` value (`params.Param.standard`). A run whose
   world parameters differ is flagged "modified physics" in its header, record and the player's top bar, with the
   list of modifications. Modifications exist only as explicit, named law parameters (for example: ether or
   ballistic kinematics, Newtonian corpuscles, the Born-rule exponent, a collapse model). A hidden fudge is forbidden.
4. **World parameters, live parameters, actions** (owner, 2026-10-23: "если я вношу изменение, то оно сразу
   применяется и меняет поведение, как в жизни. если часть параметров менять нельзя во время запуска, то их оставляем
   в стартовых настройках. при создании нового мира в уже запущенном, нужно создавать в рамках текущего запуска").
   * World parameters (`Param`, `live=False`): laws, constants, fixed fields and initial conditions that nothing
     inside the world can change. They are fixed for a world; changing them starts a NEW WORLD inside the same run
     (command `new_world`), because a history computed under different laws is a different history. The previous
     worlds stay in the run's record.
   * Live parameters (`Param`, `live=True`): the set-up an experimenter can change while the world runs (source,
     slits, screen, observer, elements). A change applies at once, at the current moment (command `set`), without an
     "apply" button; consequences propagate from that event, particles or signals already under way are treated
     causally (they fly on, or are lost when the path they need is rebuilt, and this is counted). A refused change
     leaves the world as it was and the player rolls the control back. In a playground the laws the engine can
     change at the current moment are live parameters too (§6). A demonstration's state that an experimenter can prepare
     (u40, u41: an ideal preparation at the current moment, the former state discarded) is live in the same way; a law
     or a system that no operation changes (the atom, the quark pair) stays a world parameter.
   * Actions: one-off events done by an agent (boost an observer, emit a flash, start a measurement), applied at the
     current event. An action that sets a state continuously (the speed of an observer) is declared `mode: "live"`
     and applies on each committed value.
5. **Checks are part of the visualization.** Each visualization emits `check` messages: a computed value, its
   reference (closed form of accepted physics or of the declared modification), the relative difference and the
   tolerance the numerics justify (or an explicit `ok`). A computed value without a closed form is shown with
   reference "—". A check that fails is shown failed, never hidden.
6. **Approximations are stated.** Every approximation (paraxial optics, a 2-D geometry, a local frame, a boundary
   condition) is named in the visualization's README, and where it can fail the run says so (a failing check or a
   notice). An approximation a world chooses (e.g. a reduced 2-D model of one slice; owner, 2026-10-24: «помечать
   там, где это приближение») is listed in the header's `approximations` (one line each); the run list, the passport,
   the top bar and, on the demonstration pages, the drawer «How we know this is right» show it. Numerical errors (grid, window) are measured by the run and shown in
   its checks.
7. **Tests before use.** Each route of the engine is tested against a closed form or an independent second method
   (`<id>/tests/`), all tests pass in the Docker image before the visualization is reported, and a physics review
   by a different agent is processed under `../reviews/README.md`.
8. **Reproducible runs.** A run records its parameters, seed, code hash, every command with wall time, and every
   message it emitted (`runs/<id>/stream.lfrec`, `meta.json`). Randomness comes only from the run's seeded generator.
9. **Numbers and sources.** Constants come from `scipy.constants` (CODATA) or named nominal values (IAU). Presets
   that imitate published experiments are labelled "illustrative" unless their numbers were checked against the
   source text (`../AGENTS.md` §3 rule 11).

10. **3-D worlds: the 3-D scene is the view, slices are planes in it** (owner, 2026-10-27, verbatim in
    `../AGENTS.md` §1). A world modelled in 3-D shows the whole scene in 3-D (the apparatus, e.g. a screen with its
    slits, the beams, the target; the computed fields: a volume, vector glyphs of currents or forces) through the
    shared environment `player/js/scene3d.js` + `player/js/slices.js`:
    * **every element can be switched off on its own** (a layer per object and field), so that the rest stays
      visible;
    * **slices are planes placed in the scene at any orientation**, up to three, each with its own window next to the
      3-D view and its own colour; selecting or pointing at a window highlights its plane; a plane is moved along its
      normal and tilted by hand (a gizmo with only these handles, keys W / E) and by parameters (centre; normal by its
      two angles; presets); a new plane is placed through the middle of the region, perpendicular to those already
      there (turned ones included); a plane is fixed by its normal and its distance, its centre is its point closest
      to the region's centre;
    * **slices stay where they are put**: nothing moves a plane but the experimenter, and a new world of the run keeps
      them (`Simulation.view_state` / `adopt_view`); moving a plane by itself (e.g. along its normal while world time
      runs) is an option per plane, off by default, with coarse, rate-limited slices while it moves (the record's
      size) and the full slice when it stops; this holds for every visualization;
    * the windows' axes are physical coordinates (or the distance from the plane's centre along a stated direction),
      and one log-scale floor serves the windows and the 3-D scene;
    * what a plane shows is computed by the run for that plane (view command `view`, §3), never interpolated by the
      player; a preview while a plane is dragged (from a volume already computed) is labelled as a preview;
    * each slice states how it was computed and, where the physics has an independent reference, is checked against
      it at points of the plane.
    Every 3-D world uses the shared parts, not its own copies (B2, 2026-10-27): on the server
    `server/lfviz/planes3d.py` (`SlicePlanes`: the planes, the view command, keeping them in a new world, "auto"),
    in the player `player/js/env3d.js` (the scene and the windows side by side, the panels "Scene layers" and "Slice:
    position and tilt", "＋ Slice", previews, the 3-D messages) and, for a world that computes what an observer sees,
    the camera window `player/js/imagewin.js` (B3, u39). A world adds only its own objects, panels and checks.
    A **2-D world** whose plane is the exact reduction of a 3-D set-up (B3: r12, slits long along y) uses the same
    environment: the apparatus in 3-D, the computed field on its plane as a `panel` in the scene, the plane's own
    window (fixed: its plane is the world's, not the experimenter's, `planes.max = 0`), the computed paths in both.
    **The rendering contract of the 3-D view** (review UX-3d, 2026-11-04; `player/js/scene3d.js`):
    * *depth for volumes and planes*: everything opaque (solids, lines, slice planes) writes depth; the volume's ray
      march ends at the depth of the opaque scene and is split at the nearest translucent surface, so that a cloud in
      front of an object covers it and a cloud behind it is hidden; slice planes are opaque; translucent surfaces show
      their nearest layer and are drawn far to near by their nearest point;
    * *lit materials*: solids (spheres, arrows, glyphs, bodies, meshes of the run) are lit by a light that moves with
      the camera, spheres are exact, lines have a width in pixels, particles are round; data surfaces (slices, panels,
      targets, camera images) are not lit — their colour is the value;
    * *views by "up"*: the view buttons are built from the world's `up` (U up, R right, F toward the viewer); a view
      along `up` keeps the slice window's axes; a 2-D world declares its plane (`createEnv3D(ctx, {plane2d})`) and opens
      looking at it from above;
    * *fit after layout*: a view fits the corners of the region and the apparatus inside the canvas, again on every
      resize and box change until the experimenter moves the camera; after that only the experimenter moves it (a
      wider or repeated `box`, a step back in the history: the camera stays, a notice offers F);
    * labels have a size in pixels and are hidden behind solids; the frame's labels stand on the box's outer edges;
    * the volume's density is the optical depth τ of its densest line of sight along an axis of the region (the same
      meaning in every world); while the camera moves the volume is drawn at half the pixels and fewer steps.
    `visualizations/tests/browser/scene3d_checks.mjs` checks this contract in a browser.

## 3. The one API

Server: `server/serve.py` (aiohttp), port 8479, one process for all visualizations; each run is a separate worker
process (`python -m lfviz.worker --viz <id>`) speaking length-prefixed binary messages over stdin/stdout.

REST (JSON):

| method | path | meaning |
|---|---|---|
| GET | `/api/health` | version, visualizations, running workers; `restart_needed` and `changed` (the files of the engine or the framework edited on disk since the server started, §9) |
| GET | `/api/viz`, `/api/viz/{viz}` | catalogue: id, title, summary, purpose, version, `code_hash` (`registry.code_hash_current`: the world's code hash as its files are now, recomputed when a file's size or modification time changes; §9), kind, audience, section, ui, teaser, related, recordings, `screens` (`registry.screens_of`: each screen with its `atlas` id, its controls with their labels, units and kinds, a lab's instruments, steps (each with its `atlas`) and worksheet; §10), aliases, picture, the audience's anchors (curriculum / courses / question, prior_art, status), schema (params + presets) (§8); `{viz}` may be an old id (`registry.ALIASES`): the renamed world's entry; a world that does not load is `{id, title, kind, error, detail}` in the list, and `{error, text, detail}` with 500 (503: the server must be restarted, §9) for `{viz}` |
| GET | `/api/audiences` | `{audiences: [{id, prefix, label, description, ui}], sections: [{id, label}]}` from `registry.AUDIENCES` and `registry.SECTIONS`, in their order (labels and descriptions are `T`); the start page's audiences and sections (§9) |
| GET | `/api/planned` | the planned items of `planned.json` not yet built (an entry whose id names an existing folder, S02 ↔ `s02_*`, is dropped; §8) |
| GET | `/api/recordings` | `{worlds: {<world>: <its index.json>}, site: <LFVIZ_SITE_URL or https://ildar-idrisov.github.io/lfphys/>, published, expected: {<world>: {version, code_hash, recordings: {id: key}, atlases: {id: key}}}}`: the local recordings (§9), whether the public site is published (`site/site.json`), and the keys the code on this server gives (`app.expected_keys`): a screen uses only an atlas with that key (§10, integrator D11) |
| GET | `/viz/{viz}/{path}` | a world's `web/` files (its view); an old id answers 301 to the new address |
| GET | `/recordings/{world}/{file}`, `/recordings/{world}/atlas/{atlas}/{file}` | a recording file or a world's `index.json` from `visualizations/recordings/` (`LFVIZ_RECORDINGS`), or an atlas's manifest, base header or point file (§10); a `.gz` goes as `application/gzip` without a Content-Encoding (the player inflates it); `Access-Control-Allow-Origin: *`; an old id names the new folder |
| GET | `/images/{file}` | the pictures of the cards and the README, `../docs/images/` (`.jpg`, `.jpeg`, `.png`, `.webp`) |
| GET | `/`, `/runs`, `/run?id={run}`, `/run?rec={world}/{rec}`, `/run?demo={world}&screen={id}`, `/worksheet?demo={world}[&variant={id}][&computed=1]`, `/settings` | the pages: the start page (§9), the runs and their removal period, the player on a run, the player on a saved recording (an old world id works), a demonstration's screens (Watch, Explore, Lab work; `screen` is the tab, by default the first; §10), a lab's printable worksheet (`teacher=1`: with the teacher's answers; §10), the devices (§5) |
| POST | `/api/atlas/{world}/{atlas}/point` | «▶ Compute live» of one atlas point (§10): `{values: {param: value}, seed?, full_header?}` → `200 application/gzip`, the point's file, as a site build packs it for those values and that seed on the same CPU type; its header is a delta naming its base (`$base`, the base file's sha256), or whole with `full_header: true`; headers `X-LF-Source` (`atlas`: an on-grid value from the local atlas whose key is current; `cache`; `computed`), `X-LF-Key` (the point's key), `X-LF-Code` (the world's code hash that computed it) and `X-LF-Made` (when it was computed, ISO 8601 in UTC: a cached point's original time, an atlas's build time); a control left out takes its default; `400 {error, hint?}` for a body that is not `{values, seed?, full_header?}`, a value outside the control's span (a slider's lowest to highest value, a toggle's or select's own values) or one the schema or the world refuses (`check_params`, its memory estimate, its constructor: the refusal's texts; integrator D14); `409 {error}` when the world's checks end ✗ at those values (naming the checks); `429` beyond a queue of `atlas_live.QUEUE` (4) waiting requests; `503 {error}` when the point's process ran out of memory or time, or the server's code changed while the point was computed (`lfviz.atlas_live`) |
| GET | `/api/runs` | runs, newest first: state, sim time, size, keep, modifications, approximations, `devices_override` |
| POST | `/api/runs` | `{viz, preset?, params?, seed?, label?, backend?}` → `{id}`: starts a run (its first world; `viz` may be an old id); `backend` = `{kernels: {name: {device, precision}}}` overrides the device settings for this run only (§5) |
| GET | `/api/runs/{id}` | the run's passport: current params and seed, `worlds` (each: n, preset, seed, params, modifications), code hash, commands, errors |
| POST | `/api/runs/{id}/command` | `{cmd, args}` (same as over WebSocket); a suspended run is resumed first by a command that computes or changes the world (`play`, `step`, `next_event`, `set`, `action`, `view`, `scene`, `new_world`); the server's own worker commands (`checkpoint_now`, `stop`) are refused, 403, here and over the WebSocket (review LB1-framework F6); a body that is not `{cmd, args}` is 400 |
| POST | `/api/runs/{id}/record` | a playground's record window (§6): `{on?: bool, window_s?: number, window_mb?: number}`; `on` absent leaves recording as it is; 400 for anything else; 409 for a demonstration |
| POST | `/api/runs/{id}/resume` | rebuild a suspended run's world from its record and let it compute (see below) |
| POST | `/api/runs/{id}/cancel` | cancel the command the worker is computing now: the worker is ended, nothing of the command is recorded (it is announced by `busy` and written only when done), and the run is resumed from its record — the world as just before the command; 409 when nothing is being computed |
| POST | `/api/runs/{id}/stop`, `/keep` | release the worker (the run is "suspended", resumable; not in the player); keep `{keep: bool}` |
| DELETE | `/api/runs/{id}` | delete a run that no tab has open, with its record (one still computing is suspended first) |
| GET | `/api/runs/{id}/stream` | the raw record (`.lfrec`) |
| GET | `/api/runs/{id}/series?ids=a,b[&from=t0][&to=t1][&world=n][&format=csv][&max_points=k]` | the recorded values of a world's measurables (`lfviz.instruments`), the latest world or world n, the frames with t0 ≤ t ≤ t1; an id named twice counts once. JSON `{run, world, worlds, t_unit, ids, measurables (with title), t, values, n_frames, n, stride, cap, notes}`: at most `max_points` rows (default 5000, ≤ 50 000), every stride-th frame and the last. CSV: streamed, each batch read and formatted in a thread; one header line `t, <unit>` then `<label>, <unit> [<id>]`; an undefined value is an empty cell; every frame up to 2·10⁶ rows and 2·10⁷ cells, beyond them a stride named in the time column's header |
| POST | `/api/runs/{id}/sweep` | a parameter sweep from the current moment (`lfviz.sweep`, §6 «Instruments»): `{target {kind: law, id} \| {kind: object, obj, param}, values (≤ 50), duration, measure, stat final \| mean_last \| max \| min, window?, n_samples? (200, ≤ 2000), estimate?}` → `{n, state, estimate, base, labels}`; `estimate: true` only estimates; an object's parameter is checked against the palette in the world's header (review LB1-p02-ux X1), the measure against what the world measures now; 400 `{error, hint, estimate?}` when refused or above the budget; 409 when the run already has a sweep, two run on the server, the world gave no state, or the sweep's memory does not fit |
| GET | `/api/runs/{id}/sweeps`, `/api/runs/{id}/sweeps/{n}[?format=csv]` | the run's sweeps; one sweep's state and results; its table as CSV, three «#» lines first (the sweep, the base moment and its source, the duration, the readings and their spacing, the sampler; then the same as `key=value`) |
| POST | `/api/runs/{id}/sweeps/{n}/cancel` | stop a running sweep, what it computed kept (state `cancelled`); a sweep not running answers 200 `{already: true, state}`; also for a run deleted meanwhile (review F10, F3) |
| DELETE | `/api/runs/{id}/sweeps/{n}` | remove a finished sweep with its results; 409 while it runs (review F10) |
| GET, PUT | `/api/settings/runs` | the removal period `{keep_days}` (whole days, 1–3650); PUT `{keep_days, confirm?: [id]}` saves and applies it at once, or answers 409 `{would_remove: [id]}` when it would remove runs not all in `confirm` |
| GET | `/api/i18n/{lang}` | the merged catalogue of a language, `{lang, messages}` (ETag; 304 when unchanged; 404 for a language not in `LANGS`; §7) |
| GET | `/legal`, `/legal/{name}` | the licence page (a summary in the viewer's language, the disclaimer) and its full texts from a fixed list: `LICENSE.md`, `NOTICE`, `PUBLICATIONS.md`, `COMMERCIAL.md`, `LICENSE-DOCS.txt`, `three.js-LICENSE` (review of 2026-10-29, R4, R8); linked from every page |

WebSocket `/ws/runs/{id}`: server → browser binary messages (`history_start {frame_stride}`, the record so far with its
frames thinned to 4000 by that uniform stride, `history_end {live, state, resumable, rebuilding, resume_error}`, then
the live tail; `closed {state, resume_error}` when the worker ends); browser → server text `{cmd, args}`; a command
the server refuses comes back as text `{error}` (not part of the record).

**Busy.** Every computing command (`step`, `next_event`, `set`, `action`, `view`, `scene`, `new_world`) and the
first world's build are announced by the worker with `busy {on: true, cmd, what, wall}` before they start and
`busy {on: false}` when they end; the command's own messages are held and written after that end, as one piece
(`lfviz.worker.Output`). `busy` is forwarded to the viewers and never recorded; a late viewer gets the current one
after `history_end` with its `elapsed` seconds. The player shows what is being computed, for how long, and "✕
cancel" (`/cancel`). A world's command must therefore change nothing outside the world's state.

Commands: `play`, `pause`, `speed {value}` (simulation seconds per wall second), `step {dt?}`, `next_event`,
`action {name, args}`, `set {values}` (live parameters; consecutive `set` commands are merged), `new_world {preset?,
params?, seed?, carry?}` (a new world in the same run: defaults, then the preset, then params; `carry: true` in a
playground: the current world's scene (its objects with their state, and its time) becomes the new world's initial
scene, §6), `view {op, ...}` (a view
request that needs the engine, e.g. a slice plane of a 3-D world: `Simulation.view(args)` computes and emits what the
view shows; it never changes the world's physics and is recorded like every command; worlds without views refuse it),
`scene {op, ...}` (a playground's scene changed by hand, §6; `edit {id, values}`: a drag, the type's handles only, §6;
`op: "export"` is not recorded: it changes nothing), `stop` (the worker ends; sent by the server), `checkpoint_now {tag}`
(the server's, for the instruments' sweeps; not a change of the world: never recorded as a `command`, never resumes a
run): answered by a `checkpoint` message carrying `tag` — a fresh file of the current state, or the latest file's
message again when nothing changed; `error` instead of a file when none can be given. The file is written in the
background: the asker waits for it. `stop` and `checkpoint_now` are the server's own: a client's, through `/command` or
the WebSocket, is refused (403 over REST, a text `{error}` over the WebSocket; review LB1-framework F6).

**Runs are recorded or paused, never stopped (owner, 2026-10-28).** The player's ⏺ sends `play` / `pause`. A run
without viewers is paused after `--idle-pause` s (60) and suspended after `--idle-suspend` s (1800): its worker is
released, the record stays. When all workers are busy, the run idle longest without viewers is suspended to make room.
A suspended run is resumed by the next command that computes or changes the world, **from its world's last saved
state** (owner, 2026-10-29: «для добавления записи последний кадр должен быть достаточен для полного точного
воспроизведения с последнего состояния в виде продолжения эксперимента, а не нового запуска»). The worker writes a
checkpoint of its world's whole state (`server/lfviz/checkpoint.py`: the simulation object and the runner's state of its
world, pickled; GPU arrays as NumPy arrays put back on the GPU; the worker's output function as a reference; modules
by name; closures by value) when the run is suspended (the server's `stop` carries `checkpoint: true`), when it pauses
(at most once per 10 s) and every 2 min (`sim.CHECKPOINT_EVERY`) while it computes, each recorded by a `checkpoint`
message (world, time, file; the code the world ran — the files under `engine/` of the modules loaded in the worker, so
r13 includes r12, and their hash — and the runtime: Python version, bytecode magic number, NumPy, SciPy and CuPy
versions): its place in the record is the state's place. The state is pickled in the loop and written by a background
thread (the next stop waits for it); a failed write is retried at the next occasion and its temporary file removed
(and any left by a killed worker at the next start). The files are in `runs/<id>/checkpoints/` (the two newest kept;
counted in the run's size and quota); only names `w<world>-<n>.pkl` inside that folder are ever loaded. A resume loads
the last checkpoint of the latest world whose files and runtime are unchanged and repeats only what the record holds
after it (`Runner.restore_from`: nothing after a suspension, the tail after a periodic checkpoint when a worker
crashed); the worker reports which way it went (`resumed {how: checkpoint | replay}`), and the run's passport says so.
For every visualization the world continued from a checkpoint in a new process emits exactly what the original emits,
byte for byte (`tests/test_checkpoint.py`: also a session with live changes, actions, slice planes, `step` and
`next_event` before the checkpoint and a new world after it; on the CPU — review CK's `c01` ran it also with every
kernel on GPU 0 for u38, r12 and r13). A world's state must not rely on two attributes viewing one buffer: pickling
separates them (the known ones, which nothing writes in place, are listed in that test). Without a usable checkpoint
(a file the world loaded or the runtime changed since, or the checkpoint is missing or unreadable) a new worker builds
the latest world from its parameters and seed and repeats, in the order of
the record, every frame's advance (the frame clock's steps, so that worlds whose random draws depend on them come out
the same) and every `command` message (the world-changing commands with their world times), with nothing emitted
(`Runner.restore`), then goes on from the end of the record (`tests/test_restore.py` checks every visualization frame
for frame). A notice says which way the run was continued. A command is
repeated at its recorded time (a `set` handled after a `step` of the same batch has the time after that step, with no
frame between them); a world n ≥ 2 first takes over the view state it took over from the previous world (the slice
planes; `adopted_view` in its header). A world must therefore be deterministic given its parameters, seed and that
sequence: no wall-clock dependence of what it computes (schedules by frames or world time, not by wall seconds;
review C1-6; the one left is STATUS V32 a). The record is the truth and `meta.json` a cache of it: the latest world,
its parameters, seed and preset and the world time it reached are read from the record (a crash within seconds of a
new world left a stale meta), and a record whose last message a crash cut is cut back to its last whole message at the
next start (the cut bytes kept in `stream.cut-tail.bin`; a record that cannot be read is skipped, never the server).
Resuming is exclusive per run (one worker, whoever asks at the same moment); while the world is being rebuilt the run
is never suspended for room or idleness, and a world-changing command other than the one that resumed it is refused
(409: it could not be applied before the rebuild ends). A worker that ends by itself (a failed rebuild, a crash) leaves
the run suspended with the reason (`resume_error`): its record is whole and ⏺ tries again. Records from before this
version (no `restorable` flag) can be watched, not resumed. Runs whose last action (a viewer came or left, a command)
is older than the removal period are removed unless marked "keep"; beyond the quota the oldest last action goes first;
a run open in a tab is never removed. The period (whole days, 3 by default, `--keep-days`) is set on the page "My runs"
(`/runs`; owner, 2026-10-29) and kept in the runs folder (`runs/settings.json`, which wins over the option); it applies at once,
and a period that would remove runs at once is refused with their list (409) until exactly those runs are confirmed.

**The player shows the record at the cursor (owner, 2026-10-28).** ⏮ ◀ ▶ ⏭ and the timeline move along the history
(◀ / ▶ play it at the chosen speed); with the cursor at the end a recording is shown live. Whatever is shown is the
state at the cursor's time: the view is fed the record's messages up to that time and, when the cursor goes back,
brought back from its nearest **key frame** before the cursor (owner, 2026-10-29: «для воспроизведения назад давай как в
видео добавлять ключевые кадры»): every 100 messages fed in order the player asks the view for `snapshot()` (the lengths
of its growing lists, references to the latest values, copies of small changing state) and, going back, calls
`restore(snapshot)` on the view's present state and feeds only the messages after the key frame; at most 256 key
frames per world: beyond, the step between them doubles and the key frames on the coarser grid are kept (uniform over
the whole record at any length). A view without `snapshot`/`restore` (u40, u41: their clouds are decoded
asynchronously), or a `restore` that cannot cut back (it throws: u37 once its cap dropped the oldest detections; r12 and
r13 for a key frame from before their latest change of the set-up; the 3-D environment for a target set or a slice
computed after the key frame), is rebuilt from the record (`reset` → `onHeader` with the header as recorded → the
messages up to the time). The 3-D environment's part (`env3d.snapshot`/`restore`): the latest message that set each
object (re-applied in the record's order, the box first; the slices of the planes re-applied with them), and the
lengths of the appending layers (paths, tracks with their segments' colours, triads), cut back by
`scene3d.restoreAppends`. Tested in the browser for every visualization by `tests/browser/keyframes.mjs` (key frames
every 3 messages; live changes, actions, slice planes added and removed in the middle of the record, the page opened at
its end, r11 also in ordinary space where the box grows): the view brought back through a key frame equals the view
rebuilt from the record at the same cursor (the 2-D canvases' pixels, drawn in software and once more before they are
read; the 3-D scene's layers, sphere radii, slice planes and their images, the scene's box; the panels' and overlays'
texts). The scene keeps a copy of the header's scene description (`setBox`, `setObject` change it), so that a view
rebuilt at an earlier time starts from the header as recorded; a view rebuilt for the same world keeps what the
experimenter chose in it (u31: the frame, the camera, the zoom). Every
version of a check is kept and the latest one computed by the cursor's time is shown; events ahead, the set-up, the
actions, the approximations and the engine modules in force are shown as of that time. A view must therefore be a
function of the messages it has been fed (no state from messages it has not seen; a 2-D canvas starts every frame from
the default drawing state, `ui.js` `fresh2d`, since what one frame leaves in the context would change the next until a
resize), `reset()` must clear everything,
and heavy work for a message only the last of which is shown (a wave image) is done when it is drawn, not when it is
fed. The set-up, actions and slice planes can be changed only at the end of the history of the current world
(`ctx.readOnly()` gives the reason otherwise; the event `editablechange` says when it changed). A long history keeps
the frames whose arrival number is a multiple of a stride that doubles beyond 20 000 frames: uniform at any length.
While the record is replayed on a (re)connection nothing is drawn (every render redraws the whole scene); the view is
drawn once at `history_end`.

**Refusals and failures (owner, 2026-11-04: «если ошибки … должно быть все понятно и удобно»; reviews UX-params P1–P4,
UX-ui U13).**
- What the owner reads is a translatable text (`T`, §7), shown in the viewer's language, and says what to change; it
  is never a traceback.
- A world refuses with `lfviz.errors.Refusal(text, hint)` (`ValueError(T(...))` for a plain refusal): `text` and
  `hint` are `T`; the object or the parameter by its label, numbers with units as arguments, and in `hint` the change
  that makes it work. The player shows `T("{text}. What to change: {hint}")`. A plain `ValueError` keeps its own text.
- Any other exception is shown as "<what was not done>: internal error of the world — <what> (<Type>) — the run is
  saved; you can go back or change the parameters" (`lfviz.errors.owner_text`, which returns the `T` and the detail).
  Its one-line English text goes into the message's `detail` (folded under "details"), and its traceback only into the
  run's `worker.log`.
- Parameters are refused by the schema with their label, unit and range, and each error carries the parameter's id
  (`ParamError.pid`; `POST /api/runs` answers `{error, fields}`).
- A combination a world cannot build is refused before anything is started: `Simulation.check_params(params)`
  (cheap), asked by the server at the start and by the worker for a new world.
- A first world that fails to show itself (its header, `after_header`, the t = 0 advance) is reported "World not
  created: …" and ends with `end {reason: "world not built"}`. Such a run is failed, never resumable. `history_end`
  says why (`start_error`), and so do the run list (`error`) and the start page's card.
- A new world that fails so is refused as a whole, and the previous world goes on.

**Memory budget (review UX-params P8: one world took 31 GB of the shared host).**
- Every worker holds a budget as its hard limit of private writable memory (`RLIMIT_DATA`, `lfviz.limits`). The
  server option is `--worker-mem-gb`. By default it is 60 % of the server's memory (its container's limit, else
  the host's), from 1 to 8 GB.
- An allocation beyond it fails inside the worker and is reported to the owner as a translatable text (sizes by
  `lfviz.limits.fmt_bytes`, itself a `T`). The host and the other runs are not touched.
- A world says what it will allocate: `estimate_bytes(params)` before it is built (checked by the server at the
  start and by the worker for a new world), and `lfviz.limits.require(nbytes, what, change)` before a large
  allocation while it runs. An estimate above the budget is refused at once, with the numbers and what to change.
- A sweep process (§6 «Instruments») has its own hard limit, `LFVIZ_SWEEP_MEM_GB` (by default half a worker's budget,
  at least 512 MB), and `oom_score_adj` 1000, so that the kernel ends a sweep before a live world.

A select's option may be `(value, label, show_if)`: the forms show it only when `show_if` holds (the schema does not
enforce it; the world refuses with a translatable text).

Message format (`server/lfviz/protocol.py`, `player/js/api.js`): `u32 json_len | JSON | pad to 8 | arrays`, arrays
8-byte aligned and described in `JSON.blobs`. Message types emitted by every simulation:

| type | when | content |
|---|---|---|
| `header` | first in every world | scene, actions (forms), modifications, approximations (optional, list of strings), units, anything static; added by the runner: `world`, `params`, `preset`, `seed`, `live`, `engine` (the lfphys modules of the world, `engine_modules()` with their ABOUT; a `module:part` name gives that dataset's own entry), `backend` (the device settings in force, what each engine kernel ran on so far — `used[kernel].drawn` for the results drawn, `used[kernel].check` for references and checks — and the engine's notes about adjusted settings; plan P11) |
| `live` | after every `set` | `{values, engine}`: the live parameters in force (also after a refused change) and the engine modules in force (a live change may bring one in or out) |
| `state` | on change | playing, speed, speed range |
| `command` | with every world-changing command | `{cmd, args}` at the world time it was applied (`set`, `action`, `view`, `scene`, `new_world`): what a restore repeats; the player does not show it |
| `frame` | ~20/s while playing | the current state (droppable for slow viewers); added by the runner (a world must not use these keys): `t`, `cpu_ms`, `lag` (this frame's advance stopped short of the chosen speed: the computation could not keep up) and `speed_actual` (B4: world seconds per wall second actually reached over the last 1.5 s of play, null before; the player shows it next to the chosen speed when it falls below 97 % of it — the owner's note of 2026-10-28: at high speeds the black-hole world ran at 1 % of the label); a playground's frame may carry `meas {id: number \| null}` (the declared display units) and `meas_note {id: text}` (why a value is undefined; P16.3) |
| `event` | when the run's time reaches it | `{kind, text, obj?, data?}`; actions appear as `kind: action`; `notify?` (shown as a toast when it happens) |
| `check` | when computed | `{id, label, value, ref, unit, rel, tol, ok?, info?, group, note}`; `ok` overrides the tolerance test; `info: true` marks a comparison shown for information (a model against the core, say), drawn as ≈ and never as a pass or a failure — also an identity that holds by construction and so cannot fail (u35's `sum`, A = 1 − R − T by definition, and `born`, two complementary ports; u32's Englert V² + D², the coherence's identity branch, Sorkin's and the no-signalling rows under the Born rule; u37's `nosig_law`; review R2-W F3: shown as passed, they were counted among the checks ✓); `expected?` (why a failure is expected here: drawn as an expected ✗ with the reason) |
| `actions` | after a change | new action forms (defaults) |
| `notice`, `error` | as needed | a text for the owner (a `T`, §3 "Refusals and failures", §7); `detail?` the exception's own one line (English) |
| others | per visualization | accumulative data (e.g. `pulse`, `worldline`, `signal`, `segment`, `detections`); any accumulative message (a playground's `scene` always; a demonstration's header or another message) may carry `measurables [{id, label, unit, of, group}]` (P16.3); a playground's latest scene message is the list it measures now |

Everything except `frame` is accumulative: never dropped, recorded, replayed to late viewers in order.

### 3-D worlds (rule 2.10; `u38_wave_3d` and `r11_thomas_3d` are the reference implementations)

The header carries `scene3d`: `box` [[xmin, ymin, zmin], [xmax, ymax, zmax]] (physics coordinates, z the depth),
`units`, `coord_names` (optional, e.g. ["βx", "βy", "βz"]), `views` (optional camera buttons `[name, label, title]`,
names iso / side / top / beam / back), `objects` (each `{id, label, kind, visible, ...}`: `plate` with `holes`
(`rect` / `circle`), `disk`, `incident`, `target`, `sphere` (`center`, `radius`), `point` (`pos`, `text`), `panel` (B3, r12: a computed field on a rectangle of any orientation, `origin` (a corner), `u`, `v` (its edges), `opacity?`; its image is set by the world's view, `scene3d.setPanelImage`), `box` (B4, r12: a translucent box with edges, `center`, `size` [sx, sy, sz], `color?`, `opacity?`, `text?`, `text_size?` — e.g. the observer at slit B; a world replaces it with `scene3d.setObject`); the player
draws them; `box` is the region at the start — never framed on consequences still to come), `layers` (computed fields: `{id, label, kind: "volume" | "vectors", visible, look?}`, `look` = the volume's starting `{tau?, threshold}`: τ the optical depth of the volume's densest line of sight along an axis
of the region (the density slider); without `tau` the player keeps the world's former look, `density` (the old value per
length unit, 0.6 when absent) times the densest column of the world's first volume), `planes` (`max` ≤ 3, 0 when the world has no field to slice; `center`;
`defaults`: the normals for planes 1–3, mutually perpendicular; `time_unit`: the unit of an auto plane's speed when it
is not the second). Messages:

| type | content |
|---|---|
| `volume` | `id`, `dims` [nz, nx, ny], blob `data` (float32, values 0..1, index iz·nx·ny + ix·ny + iy) |
| `vectors` | `id`, `count`, blobs `pos`, `vec` (float32, count × 3) |
| `target` | `id` (an object), `shape` [nx, ny], blob `img` (float32 0..1) |
| `path` | `id`, `from`, `count`, `label?`, blob `pts` (float32 count × 3): points [from, from + count) of a computed path, sent as the run's time reaches them (accumulative) |
| `triads` | `id`, `count`, `label?`, blobs `pos` (count × 3), `mats` (count × 9: 3 × 3 row-major, its columns the axes) |
| `marks` | `id`, `count`, `label?`, blob `pos` (count × 3) |
| `arrow` | `id`, `from`, `vec`, `label` (drawn next to it), `layer?` (the layer's name), `color` |
| `box` | `box`: a wider region for a world whose extent is revealed as its time runs (e.g. a trajectory); the frame is redrawn, the objects keep their coordinates; an equal box changes nothing; the camera is refitted only if the experimenter has not moved it |
| `planes` | the planes in force: `{id, origin, normal, u, v, auto, speed, polygon (the cut by the box in (s, t)), label}` |
| `slice` | `id`, the plane (`origin`, `u`, `v`, `normal`), `s` [s0, s1, ns], `tt` [t0, t1, nt], `route`, `route_label`, `exact`, `approximation`, `reason`, `verify` {points, max_err, tol, ok}, `verify_title?`, `z_near?`, `window_est?`, `units?` (default µm), `coord_names?`, `depth?` (false: no axis is the depth), `quantity?` (`{label, unit, peak}`: a field that is not a wave, value = I · peak); blobs `I` (float32 nt × ns, value / peak, NaN outside the region) and `phase` (waves) |
| `mesh` | (B3, u39) a surface computed by the run: `id`, `label`, `count`, `opacity?`, `visible?`, `base` ("lab": absolute vertices; "rest": offsets placed by an affine map from the frames, `scene3d.transformMesh(id, A, b)`); blobs `pos` (float32 count × 3), `idx` (uint32 triangles), `rgb` (uint8 count × 3, sRGB); a world may replace a "lab" mesh's vertices and colours later (`scene3d.updateMesh`) |
| `image` | (B3, u39; drawn by the shared camera window `player/js/imagewin.js`, not by env3d) what an observer sees: `seq`, `shape` [H, W], `camera` {kind, fov, forward}, `mode`, `mode_label` (a mode that is not what is seen is marked in the window), `codec: "deflate"` and `filter` (fields sent as row differences); blobs deflated: `rgb` (uint8 H × W × 3) and the world's per-pixel fields for the readout (u39: `D`, `delay`, `T`, `body`); frames name the image they show (`img_seq`) |
| `wave` | (B3, r12) a 2-D world's wave on its plane: `shape` [nx, nz], `peak`, `ds` (grid steps per pixel), `tau`; blobs `amp` (uint16, √(\|ψ\|²/peak)·65535) and `phase` (uint8, (arg ψ + π)/2π·255); accumulative, so that the record keeps every image and a viewer who scrolls back sees the wave of that moment (frames are thinned); drawn on a `panel` object and in a slice window marked `fixed` (not removable; `meta.fixed`, `meta.title`) with the world's overlay (`slices.setOverlay(id, fn(ctx, map))`: computed polylines drawn in the plane's coordinates) |
| `cloud` | (B4, u40/u41; server `lfviz/orbitals3d.py`, view `player/js/orbitview.js`) a probability cloud \|ψ\|² for the scene's volume: `id`, `bin`, `nb`, `t_bin`, `dims` [nz, nx, ny], `peak` (one scale for all phases: (Σ_k \|c_k\|\|ψ_k\|)² maximised over the grid, a bound of \|ψ(t)\|² at every t known without evolving; review B4-10), `enc: "sqrt-u8"`, `codec: "deflate"`; blob `data` (deflated uint8 √(\|ψ\|²/peak)·255, index as `volume`). A time-dependent cloud that repeats with a period T comes in `nb` phases, each revealed when the run's time reaches it; `vectors` and `slice` messages of such a world carry the same `bin` (and slices a `rev` per placement of their plane); frames name the phase they show (`bin`: the last one reached), so the record stops growing after one period and a viewer who scrolls back sees that moment's cloud. Shown with `scene3d.updateVolume(id, data)` (same dims: texture and mesh kept) |
| `prepared` | (u40, u41) a state prepared at the current moment: `t_prep`, `keep_time`, `header` (the header's parts that describe the state: title, states, levels, period, nb, scene3d …); the view starts its state from the world's header with them; frames carry `t_prep`, the period's phases count from it |

Since B3 the scene also draws many computed polylines at once (`scene3d.appendTracks(id, xyz, colours)`, NaN where a
track has ended; `setTrackColors` recolours whole tracks, e.g. when a Bohm particle's slit becomes known), a point
cloud replaced on every frame (`setPoints`) and an object rebuilt after a live change of the apparatus (`setObject`,
e.g. r12's plate when a slit is closed); r12's own messages (`tracks`, `hits`, `screen`, `result`, `setup`) feed them.
A moving body (e.g. r11's craft: its position, gyroscope frame, spin, thrust) is drawn by the world's view from the
frames (`scene3d.setBody`); an observer (a marker, its velocity, the lab directions of its field of view) by
`scene3d.setObserver` (u39). View commands: `view {op: "plane", id, origin?, normal?, auto?, speed?}` places or moves
plane `id` (1–3); `view {op: "remove", id}` removes it; `view {op: "reset"}` restores the default planes; `view {op:
"preview", id, origin, normal}` (while a plane is dragged and no volume was computed) answers with a coarse `slice`
marked `preview` that changes nothing (not kept, not checked). A plane's in-plane axes are the engine's
(`lfphys.core.geometry.Plane.horizontal`: u horizontal, v towards the depth); its cut by the box is
`lfphys.core.geometry.plane_cut`. The player sends `view` only for the current world (a world from the record is
read-only).

## 4. How to add a visualization (checklist for agents)

1. Create `<a>NN_<slug>/` (§1: the audience's prefix and the plan's id) with the files of §1 and the fields of §8. `viz.py`: a `Schema` of world parameters (laws marked `standard`),
   presets, and a `Simulation` subclass of `lfviz.sim.Simulation` implementing `header`, `advance`, `frame`,
   `action`, `next_event_time` (and `after_header` if it emits messages while constructing the world).
2. Physics from the engine `../lfphys/` (add what is missing there, in the right layer, with tests); the
   visualization's `engine/` holds the apparatus logic, `engine_modules()` lists what a world uses; drawing only in
   `web/view.js`. The view may interpolate along computed polylines and apply matrices the run sent; it computes no
   physics.
3. Emit checks for every quantity that has a closed form; state approximations; flag modifications.
4. Tests in `<id>/tests/`; run all tests in Docker (`README.md`); look at the pages in a browser (headless
   screenshots are fine). The browser regressions `tests/browser/keyframes.mjs` (key frames, §3),
   `tests/browser/scene3d_checks.mjs` (the 3-D view's rendering contract, §2 rule 10), `tests/browser/manipulation.mjs`
   (direct manipulation in the playgrounds, §6), `tests/browser/instruments_checks.mjs` (the panel "Instruments" and
   the sweeps, §6) and `tests/browser/i18n_checks.mjs` (every page and world in every language, §7) run against a
   private server in Playwright's image, each with the commands in its header.
5. Every text the owner reads is a `T` with an English msgid, translated in the world's `locales/<lang>.json` for every
   language of `../LANGUAGES.md`; the README exists in every language (`README.md`, `README.<lang>.md`); the world is
   registered everywhere it belongs (`../AGENTS.md` §3 rules 13, 15; §7).
6. A different agent reviews the physics into `../reviews/`; the review is processed (RESPONSE.md) before the
   visualization is reported as done.
7. Open problems of a visualization go to `../STATUS.md`, section "V. Visualizations — open items" (one place).
8. A demonstration declares its recordings (§8 `recordings`), records them (`site/record.py --world <id>`, §9), gets
   its picture (`site/posters.mjs`) and its rows in the root READMEs (`site/readme.py`); `tests/test_site_registry.py`
   fails until all of that is in place.
9. A school demonstration (and a university one when it is reworked) declares its screens (§10: Watch only for a
   phenomenon that develops in time, Explore, Lab work), builds their atlases with its recordings, and passes
   `tests/browser/demo_screens.mjs <port> [sizes] <world>` in EN and RU at 1280 and 390 px.

## 5. Devices and precision (plan P11, 2026-10-27)

The engine's heavy kernels (`lfphys.core.backend`) run on the CPU or on GPU 0. The owner's choice per kernel —
auto (the default: the GPU where it is faster, by measurement), CPU or GPU, and fp64 or a validated lower precision —
is made on the settings page `/settings` and saved at once in `settings.local.json` (per machine, git-ignored). A run
takes the settings in force at its start, or those with the start form's overrides for that run (catalogue: "For this
run:"); they are recorded in its passport (`backend_settings`, with `override` when the run chose its own) and its
header (`backend`). REST: `GET /api/devices` (devices and kernels as the engine reports them, from a subprocess: the
server never holds the GPU), `GET`/`PUT /api/settings` (the shape is checked by the server — a malformed body gets
400 with the reason, a body over 64 KB 413 — then the engine validates the values from stdin; writes of the file are
serialised), `POST /api/settings/calibrate` (measures the CPU/GPU crossover sizes). References and checks always run
in fp64, whatever the setting; a check never compares fp32 data at an fp64 tolerance (the drawn fp32 data are
compared with fp64 under the kernel's declared bound). A visualization does not choose devices itself; it calls the
engine's kernels. Tests never write the owner's `settings.local.json` (they patch `lfviz.devices.SETTINGS_FILE`).
**Temperature** (STATUS V23 c): before a kernel takes the GPU the engine reads its temperature (NVML, read only, at
most every 2 s); from 82 °C on the kernels run on the CPU until the GPU has cooled to 70 °C, and the reason in the
run's header and `used()` says so (`lfphys.core.backend.THERMAL`). A playground session can run for hours: this keeps
the GPU below the temperature where this host once hung, whatever power limit is set.

## 6. The playground (plan P15.0; owner, 2026-10-28)

> визуализации вынеси в отдельный режим - это подготовленных демонстраций. плейграунд для исследований. плейграунд
> должен быть разбит на разделы по темам физики … в плейграунде можно добавлять в мир разные объекты, менять
> параметры, смотреть за их изменением и взаимодействием, все должно быть не задано заранее, а просчитываться в
> реалтайме

The start page has the demonstrations by audience (the `sNN_`, `uNN_`, `rNN_` folders: prepared set-ups with their
checks and story) and the **Laboratories** (the `pNN_` folders, one per branch of physics; `/#labs`; §9). The interface calls a playground a *laboratory*
(«лаборатория»; owner, 2026-11-13: «Лаборатория / Laboratory»); the code keeps the identifier `playground`
(`kind: "playground"`, `lfviz.playground`, the ids `pNN`). Every rule of §2 holds in the playground: what is shown
is computed by the run; accepted physics by default, a changed law is a named world parameter and is flagged; the
consequences of a change start at the moment it is made.

* **A section** subclasses `lfviz.playground.PlaygroundSimulation`: a `PALETTE` of object types (`ObjectType`: label,
  kind, a schema of parameters), the hooks `on_add`, `on_remove`, `on_set`, `object_state`, its `advance` (the
  section's solver), `frame` (the bodies' or fields' state and the probes' readings; `now[id]` is the selected object's
  state shown in the inspector), running checks of its conservation laws (`running_check`, every `CHECK_FRAMES`
  frames by count), and `rekey` (what a view needs from a segment's start on besides what the base repeats; it must
  not change the world's state: a world rebuilt by replay has no segment starts). The laws are world parameters,
  except the laws the engine can change at the current moment: these are live (integrator, 2026-11-05; review
  UX-ui U12). p02's grid and window are such laws: the waves are resampled exactly at the current moment, and a
  change that would drop or misplace more than 10⁻⁶ of a particle's norm, or put it under the open edges' moved
  layers, is refused with the number (`Scene.regrid`). A drag of a wave is a re-preparation of the same wave only
  where a translation keeps it (for a charged particle, the magnetic translation); elsewhere it is refused with the
  reason. A playground's law that only sets its units is a property of the object that carries it and is live (p01:
  the hole's mass M, the binary's mass m: G = c = M = 1, so a change is a change of units at the current moment — the
  dimensionless state is kept, seconds and metres rescaled, proper times and clocks kept in seconds; said in the
  event). A change of a metric's other parameters under moving bodies, which has no established dynamics, is offered
  only as a declared "what if" (p01: spin and charge), flagged in the approximations ("“WHAT IF” MODEL …") and the event, with
  its rule stated and the checks restarted. A grid, a domain or a time step is live where the engine transfers the
  state with a stated error and closed books (p04: `Flow2D.remap`). A playground's laws marked `live` are shown and
  applied at the current moment as in demonstrations. The initial scene is the hidden world parameter `scene`
  (`scene_param`): a preset's scene or a file's.
* **The scene** is changed by hand at the current moment with the command `scene` (`op`: add, remove, set, edit (a drag: the handles only), duplicate,
  label, clear; export): recorded with its time like every world-changing command, so a restore repeats it; a
  refused change is reported and leaves the scene as it was. After every change the world emits `scene` (the whole
  object list); the scene's changes are events of kind `scene` (the panel "Scene changes").
* **A new world that keeps the scene** (plan P16.1, "carry the scene over"; reviews LB1-F5, LB1-F15): `new_world` with
  `carry` re-adds the current world's objects in the new world under their ids, through `place` and the add path, at
  the current world time; an object the new world refuses is skipped. The panel "New world: …" has "carry the scene
  over" (on; off with a scenario); `new_world {carry: true}` puts the current world's export into the new world's `params.scene`; the
  carried scene is the new world's parameter, held in its header, so a restore rebuilds the same world (the `command`
  keeps only `carry`). A scene file holds only what `object_state` gives as JSON. A section whose state is large gives
  it for a carry through `carry_state() -> {"objects": {id: state}, "world": state}` (plain data and NumPy arrays of
  numeric or bool type) and takes it in `on_add(obj, state)` and `carry_world(state, laws)` (called once in every
  carried world, `state` None when the old world gave none; raising starts the world's own state afresh);
  `carry_note(text, obj=None, restarted=False)` says what was adapted or started afresh, and `self.carrying` holds the
  old world's laws during the carry. The runner writes the heavy state once into the run's checkpoint folder as
  `carry-w<N>-<ns>.npz` (read with `allow_pickle=False`, never unpickled) and names it with its SHA-256 in the new
  world's `params["scene"]["carry_file"]`: a restore by replay reads the same state and refuses when the file is
  missing or changed; a scene file never names one; only the latest world's file is kept. The notice of a carry
  (recorded) says object by object what went with its state, what was rebuilt from its parameters (no state of its
  own — `ObjectType.stateful`, by default the types with a velocity handle — or a state not carried, with the
  reason), which values the new world changed (hidden parameters are not listed:
  `test_hidden_parameters_are_not_listed_as_changed_by_a_carry`), what it refused, and what happened to the world's
  own state; its `carry` field holds the same as data. The "New world: …" form shows every law of the new world, the live
  ones at their current values. A world accepts objects across a law change where physics allows; its `place` may
  adapt values (drop a coordinate the new dimension lacks) and must refuse the rest with `Refusal`. A playground whose
  state is a field (p04's flow) carries it into a new world through `carry_state` and `carry_world`. On the same grid
  it is copied as it is; otherwise the engine's own transfer moves it first (the live grid change's). What starts
  afresh is said with `carry_note(…, restarted=True)`. Kerr bodies (p01) carry the metric and unit their state is in.
  Another hole of the same laws takes them as an initial condition (the same place and ZAMO momentum), said per
  object. Tests: `tests/test_carryover.py`.
* **Direct manipulation** (P16.2; the integrator's decision of 2026-11-11, as written here). A palette type may declare `handles` (checked when the palette
  is built): `position` (2–3 parameter ids, or `{param, axis_param}` with the axis as x|y|z, 0|1|2 or "0"|"1"|"2"),
  `velocity` (as many ids; not with the axis form), `size` (for picking), `velocity_max` (a number in world length per
  world time, or an own parameter's id). Every positioned object is in the frame's `at[id]` on every drawn frame.
  Player: click picks from `at` and `size` (else 9 px; smallest wins) in the scene and in slice windows; a drag moves
  a ghost in the plane through the object across the view (a plane world or a window: its plane; the axis form: along
  the axis); release sends one `edit` in raw world units (never display-scaled; positions on a 10⁻⁵-of-region grid);
  Shift throws: velocity = world displacement over the last 100 ms ÷ (wall time × the speed control's rate) × the
  throw scale (its automatic value and the clamp: the next bullet); Delete removes, Esc cancels; selection and ghost
  are the viewer's (never recorded, never scene layers). Server: `edit` changes only the handles, through `on_set`,
  rolled back on a raise; every sent handle is applied (`old[k]` is None for one equal to its stored value: a world
  must not do arithmetic on `old` of a handle); a throw above `velocity_max` is clamped and logged (the next bullet);
  edits follow the read-only history and busy. Tests: `tests/test_manipulation.py`, `tests/browser/manipulation.mjs`.
* **Direct manipulation: the throw and Delete** (plan P16.2; reviews LB1-F13, LB1-F14, LB1-p02-ux X2, X4): the
  automatic throw scale makes a brisk flick (the view's width in a wall second) cross the world's region in 2 wall
  seconds at the current playback rate, never faster than half the `velocity_max` a type declares (which clamps); a
  clamp and a refused throw say "reduce the throw scale". The scene's log names an edit as "‹label›: move to (…)
  ‹unit›; throw: v = (…) ‹unit›" and says a clamp only when one happened. A type whose throws are better read in
  another unit than the world's declares `velocity_display = {"unit", "factor"}` (factor × world velocity = shown; the
  readout and the log only, the edit stays in world units). Delete removes the selected object also when it was picked
  in a 2-D world's own window (that window is never removed).
* **Numbers in the owner's texts** (review LB1-p02-ux X6; §7): a number is always an argument of a `T`, never
  formatted into a string on the server; the player formats it in the viewer's language (`i18n.js` `fmt`: a decimal
  comma in Russian, also in the mantissa of m·10ⁿ, the minus sign −). `lfviz.playground.fmt` is deprecated: it remains
  only for the worlds' older texts and the tests.
* **Placing and the palette** (reviews UX-ui U4, U7, U22; UX-params P28):
  - a palette button opens a pre-placement form with the type's parameters; the point is typed, or clicked in the
    3-D scene (the plane z = the middle of the region) or in a slice window;
  - the section's optional `place(kind, values)` completes the values (a free spot, a free side; `position` [x, y,
    z] is the clicked point) or refuses;
  - `palette_state()` names the types the world cannot take now (the buttons are disabled with the reason);
  - `can_remove(obj)` is asked before a removal and for every object before `clear`, which removes all or nothing;
  - these hooks are cheap, deterministic and never change the world;
  - the latest set-like messages repeated at a segment's start carry `repeat: true`, and a viewer holding the same
    message ignores them (UX-ui U1).
* **The scene as a file** (`lfscene`): the section, its laws, the time and the objects with their parameters and
  their dynamic state as plain JSON (`scene_export`, forwarded to the viewers and never recorded); loading one starts a
  new world (in the catalogue: a new run) with `params = laws + {"scene": file}`.
* **The record is a moving window** (owner, 2026-10-29: «автозапись всех последних N кадров, старые вышедшие из
  окна удалять, сохранять все только если нажата запись вручную»; the scheme agreed then: the button keeps the window
  and records on, checkpoints in the window, the window by time or size): `lfviz.runs` splits a playground's record into
  segments at its checkpoints (every `checkpoint_every` = 60 s of wall time while playing, and at a pause or a
  suspension; each segment starts with `record_segment`, the scene, what `rekey` emits and the latest value of every
  set-like message — `SET_LIKE`: box, meshes, lines, marks, shapes, actions, approximations — then the `checkpoint`:
  a segment is drawable on its own), deletes the segments that left the window — `buffer.window_s`, 10 min by
  default, counted as the time the world was shown computing (frames flowing: a pause or a suspension does not age
  the record), and `buffer.window_mb`, counting the checkpoint files too; never the newest two segments, so the
  bound may be exceeded by up to two segments — keeps the worlds' headers apart and sends a world's header before its
  first kept message; not while a history or a download is being read. `POST /api/runs/{id}/record {on}`
  ("● Keep the record"): what the window holds and everything after it is kept until switched off; the record's state
  (`record_state`) is the run's, sent to the viewers, not recorded. A resume continues from a checkpoint; a world whose
  start left the window, or whose kept record has a hole (recording switched on and off), is not rebuilt by replay
  (the resume, or the worker when the checkpoint does not load, says so: start again from a scene file).
* **The player's panels** (`player/js/playground.js`): the palette, the scene's objects, the inspector, the probes,
  the scene's changes, the file, the record's window. Views draw with the 3-D environment (`env3d`, `scene3d`;
  `setSpheres` for bodies) and keep the key-frame contract of §3.
* **Measurables** (P16.3, framework part): `measurables()` in every `scene` message when non-empty; malformed entries
  dropped to the worker log, never breaking the scene.
* **Instruments (plan P16.3; owner, 2026-11-04 and 2026-11-11; `lfviz.instruments`, `lfviz.sweep`,
  `player/js/instruments.js`).**
  - **The panel "Instruments"** lists a world's measurables by group, plots the values the run recorded at its frames'
    world times, and downloads them as CSV. Nothing it shows is computed by the player.
  - **Nothing is rebuilt while the owner is using it** (review LB1-framework F8): the list, the folded groups (kept per
    run in the browser), the plots, the sweep form (once per world, what was typed kept), and a sweep's result (the
    table grows by rows, the plot is redrawn on the same canvas).
  - **The base state.** A sweep starts from the world as it is now: the server's `checkpoint_now`, sent only by the
    server. A suspended run starts from its latest usable checkpoint, and the result says so. A code or runtime change
    since the world started is refused. The file is linked into `runs/<id>/sweeps/`.
  - **The process.** `python -m lfviz.sweep`:
    - its own memory budget as its hard limit: `LFVIZ_SWEEP_MEM_GB`, by default half a worker's, at least 512 MB;
    - refused before the start when 2.2 × the state's bytes + 300 MB does not fit that budget or the container's free
      memory;
    - `oom_score_adj` 1000, so the kernel ends a sweep before a live world;
    - `nice` 10;
    - the CPU unless `LFVIZ_SWEEP_GPU=1`; otherwise the run's device settings.
  - **Each value.** The process restores a fresh world and applies the change as the live world would:
    - a law by `set`;
    - an object's handle parameter by the scene's `edit`;
    - any other parameter by the scene's `set`.

    A value equal to the stored one is applied too. For a handle that is `edit`; for any other parameter, the section's
    `on_set` gets an always-unequal copy of the stored value in `old`. Only a flag equal to its stored value cannot be
    applied again, and its row says so. Every row is therefore the same experiment (review F1). A refusal is that
    value's result.
  - **The readings.** The process reads the measure at `n_samples` equal steps — over the window for `mean_last`, over
    the duration for `max` / `min`, the end only for `final` — and the result names the readings and their spacing
    (F7). It reads through the world's `measure()` when there is one, which must return a dict {id: number}: anything
    else is reported as the world breaking the instruments' contract, and the sweep stops (review LB1-p02-ux Q3).
    Otherwise it reads `frame()`'s `meas`.
  - **The live world is untouched.** The same state gives the same numbers, and the advance follows the world's own
    steps (a sweep at the current value equals the live world bit for bit).
  - **Nothing measured** is state `failed`, "not computed".
  - **The cost.** It is estimated from the record before the start:
    - only frames computed while the world played, with no command since the previous frame, count — an upper bound,
      the frame's own cost counted as advance;
    - a world only stepped has no estimate.

    A sweep above `LFVIZ_SWEEP_BUDGET_S` (600 s) is refused. The process holds the budget inside every advance: it
    advances in pieces of at most 0.25 s of wall time and stops beyond 1.5 × the budget, or as soon as, after 3 s of
    advancing, its measured cost projects the sweep beyond that. The server ends a process still running 30 s later
    (F2). Computed values are always kept.
  - **Limits.** One sweep per run, two on the server. A run deleted or removed during its sweep ends that process
    within about a second: the server's watch, and the process's own check of its folder (F3).
  - **Files.** Results in `sweeps/<n>.json`, written atomically at most once a second and after each value.
* **The framework's tests** run on a toy section found only by the tests (`tests/playgrounds/p99_toy`, through the
  environment variable `LFVIZ_EXTRA`): `tests/test_playground.py`, `tests/test_manipulation.py`,
  `tests/test_carryover.py`.

## 7. Languages and i18n (owner, 2026-11-12)

> для всего фронта сделай i18n переводы на русский и английский, по дефолту английский и переключением языка.

The rule for the whole repository is `../AGENTS.md` §3 rule 13; the languages are listed in `../LANGUAGES.md`. This
section is how the visualizations keep it.

* **Languages.** English is the source language and the default; Russian is the second. Every page (catalogue, run,
  settings, licence) has the switch EN | RU in its top bar (`player/js/i18n.js`, added to the first `.topbar`); the
  choice is stored in `localStorage` under `lfviz.lang`, and `?lang=xx` in the address overrides it for that tab: the
  pages reached by its links keep the link's language (`sessionStorage`; a link opened in a new tab carries `?lang=`)
  without changing the stored choice, and the switch ends it (review i18n-code F7).
* **Texts on the server (Python).** A user-facing text is never a ready string in one language: it is
  `T("English msgid {arg}", arg=value)` from `lfviz.i18n` (the engine's `lfphys.i18n`, re-exported). Numbers are
  always arguments, never formatted into the msgid, and are given as numbers: `T("{c:g} µF", c=c)`, not
  `T("{c} µF", c=f"{c:g}")`, which keeps the decimal point in Russian (seven worlds did, AB3's merge; `test_i18n.py`
  refuses it); a list of them is a `join` of `T`s, by "; " (a comma is the decimal sign). The formats are `{x}`, `{x:.3g}`, `{x:.2f}`, `{x:.2e}`, `{x:d}`
  (each optionally with the sign flag `+`), `{x:cap}` (a text argument with its first letter capitalised) and
  `{x:unit}` (the unit a label carries after its last comma). A list argument is joined by ", ". A catalogue entry may
  hold plural forms `{one, few, many, other}`, chosen by the argument `n`. A `T` may contain other `T`s. It serialises
  to JSON as `{"$t": msgid, "a": {...}}` and survives `dataclasses.asdict`, `copy`, pickling and a JSON round trip, so
  a run's record is language-neutral and is read in any language later; records made before 2026-11-12 keep their
  Russian strings: in another language their labels are shown by a reverse lookup of the Russian catalogue (a string
  that is exactly a translation shows its msgid's text), their sentences with numbers as recorded, with a note
  (`i18n.js` `legacy`). `str(T(...))` is the English rendering (logs, tests). The server compares texts by msgid and
  arguments (`same_text`, `mentions`, `names_unit`), never by `str()` or a rendering, and reads records and sweep
  specs back with their texts as `T` (`json_hook`); a file for the owner (a CSV's header) is rendered by `render_in`
  in the language asked, with its number format.
* **Errors.** A refusal is `ValueError(T(...))` or `Refusal(T, hint=T)`, which the player shows as
  `T("{text}. What to change: {hint}")` (§3 "Refusals and failures"). `owner_text(exc)` gives the owner's `T` and the
  English one-line detail; a plain (untranslated) English `ValueError` is shown as a translated head with the sentence
  under "details". HTTP errors are `{"error": <T>, "text": <English>}` (`error_body`, with `en.json`'s plural forms). Sizes in bytes come from
  `lfviz.limits.fmt_bytes`, a `T`. `lfviz.playground.fmt` is deprecated (§6 "Numbers in the owner's texts").
* **Catalogues.** `<lang>.json` maps msgid → translation. They are merged in this order: the engine's
  (`../lfphys/lfphys/locales/`), the framework's (`locales/`), then each world's (`<world>/locales/`, also the folders
  of `LFVIZ_EXTRA`). `en.json` holds only plural forms and overrides. One msgid never gets two translations:
  `tests/test_i18n.py` reports a conflict, and the fix is to reuse the framework's msgid with its translation or to
  choose another msgid. So a quantity's symbol is never a msgid: `t("T")` at a tension shows «Тл» in Russian, the
  tesla's translation, and `t("m")` at a mass the metre's (step E-FIX; the same as a part's designator and a select's
  value, §10). A symbol in the code is written as it is, one that a server sends goes through `symbolText` (`i18n.js`: a
  plain text as given, a `T` translated: u40's s, p, d, f, g, h had become «с, p, сут, f, г, ч»). A unit standing alone
  (a scale's «m») carries `i18n-unit: which unit it is` in a comment on its line; a test finds a unit's msgid looked up
  anywhere else than after a number or as a unit, also when it reaches `t(…)` through a loop, a table, a constant or a
  helper of the same file (`for (const [s, v] of [["T", f.T]]) label(g, t(s), …)`). It does not see a letter that comes
  from another module or from the server, nor one right after a number in the same text: those are the author's to check.
  `GET /api/i18n/<lang>` serves the merged catalogue (§3: ETag with the weak comparison, 304, gzip, 404 for an unknown
  language; "ru-RU" is "ru"); the player loads it from `/static/locales/<lang>.json`, the same body, relative to its
  modules, so that a static copy of the player (the public site) carries the files written by
  `python -m lfviz.i18n --export <player copy>/locales` (run from `server/`). A catalogue that cannot be loaded leaves
  the English texts and marks the switch (⚠).
* **The player (JS).** `import { t, fmt, lang } from "/static/js/i18n.js";`. Every text from the server goes through
  `t()`; `el`, `fill`, `panel` and `toast` render a `T` themselves. A static text is a literal `t("…")`, so that the
  completeness test finds it. Numbers are formatted by `fmt(x, spec)` in the viewer's language (a decimal comma in
  Russian, the minus sign −, m·10ⁿ). In HTML, `data-t`, `data-t-title` and `data-t-placeholder` mark the texts to
  translate. A local or a parameter is never named `t` (it would hide the translator). A number field is
  `numberInput()` of `ui.js`, never `type=number` (Chromium drops a typed decimal comma there: 650,5 became 6505,
  review i18n-browser F1): a text field (`inputmode=decimal`) that shows the value in the viewer's format (`fmtField`)
  and is read by `parseNum`, which takes "," and "." as the decimal separator, spaces and groups of three as thousands,
  − and m·10ⁿ, and refuses an ambiguous text ("1,500" in English) with both readings. A whole number without a format
  is shown exactly; a plural form follows the number as shown. Toasts and event rows capitalise their first letter. A
  CSV download takes `?lang=` for its column headers. A msgid built at run time names its msgids in a comment
  `i18n-msgids: "…" "…"` (none for one made of placeholders only).
* **Tests.** `tests/test_i18n.py` checks the catalogues' format and conflicts, static and dynamic completeness (every
  msgid of the code and every text a world sends is translated), a guard against Cyrillic in code lines (a line that
  needs it carries the marker `i18n-ok` in a comment; escapes are decoded), that no local is named `t` (JavaScript) or
  `T` (Python), that no number is given to a `T` already printed (inside the call, through a name of the same function or
  a helper of the same file), that every placeholder format is one the player renders and a translation keeps it, that a run-time
  msgid carries its marker, and that no server code `str()`s a text. The static scan also takes the msgids of the data files
  (`planned.json`: `title`, `text`) and those named in an `i18n-msgids:` marker list, so that the warning about the
  catalogue entries no code uses lists none, or only the few it explains; an entry no longer used is removed. `tests/i18n_pending.txt` lists files not yet
  converted and must be empty at a commit. `tests/i18n_tools.py --lines FILE… | --pending | --shadow` shows what the
  guard refuses and where a local hides `t()`. In a browser, `tests/browser/i18n_checks.mjs` opens every page and
  every world in English and in Russian. The other browser scripts take the language from `-e LFVIZ_LANG=en|ru`; they
  import `lfi18n.mjs`, so they are copied together (`cp /t/*.mjs /pw/`). The player's JS unit tests:
  `node --test player/js/tests/*.test.mjs` (from `visualizations/`, Node 22 or newer, e.g. the `node:24` image).
* **Glossary (owner and integrator, 2026-11-13).** One word per concept in each language, in the interface and in the
  user documents: the free labs are "laboratory" / «лаборатория» (never "playground", "sandbox", «плейграунд»,
  «песочница» in a user text); a saved file that plays without computing is a "recording" / «запись» (its tab «… ·
  запись»); a live computation is a "run" / «запуск», its state while it computes "computing" / «идёт расчёт» (its tab
  «… · идёт расчёт», the «Continue» strip and "My runs" say so), and what ⏺ adds to is the run's "record" / «запись
  запуска» — never "recording" for a live run (integrator D1, 2026-11-13; review P17-start-page F3); "MODIFIED PHYSICS" / «МОДИФИЦИРОВАННАЯ ФИЗИКА» in full; a parameter sweep is «перебор
  параметра»; a worker is «рабочий процесс»; a numerical error is «погрешность» (a fault stays «ошибка»); "closed form"
  is «в замкнутом виде» (in a school text «по формуле»); a random seed is «затравка» (never «зерно»); the lab's fit
  of the measured points is «аппроксимация» (not «подгонка»; 2026-11-17, review R-W F13); "against" is rendered by sense («в сравнении с», «в зависимости от», «↔»), not «против»;
  «2D»/«3D» and the decimal comma in Russian; British spelling and "2-D"/"3-D" in English. Every count phrase has
  plural forms (`{n:d}` and the catalogue's plural entry; English one/other in `en.json` where English needs it), and
  no ordinal is built as "{k}th". A button is named by its label ("▶ Start a new world", not "New world"). The screens
  of a demonstration (2026-11-14, §10) are "Watch" / «Наблюдение», "Explore" / «Исследование» and "Lab work" /
  «Лабораторная работа» — never «Демонстрация» or «Смотреть» for a screen (the whole item is a demonstration); the
  precomputed points are an "atlas" / «атлас»; a point computed on a server is "computed live" / «расчёт вживую» and
  "▶ Compute live" / «▶ Рассчитать вживую» starts one; the drawer is "How we know this is right" / «Почему этому можно
  верить»; Lab work's printable sheet is a "task sheet" / «бланк задания» (EX2, the owner, 2026-11-18: Lab work is a
  bench, not a test; it replaces EX1's "worksheet" / «рабочий лист», whose answers "For the teacher" / «Для учителя»
  are withdrawn; the code keeps the names `worksheet`, `worksheet.html`, `worksheet.js`); the world's own values for a
  bench, in the drawer and on the sheet's extra page, are "Computed for this bench" / «Рассчитано для этого стенда»;
the tick of a table row used by the fit is "in the fit" / «в аппроксимации» (review R2-P F7);
  Explore's download of the shown point's series is "⤓ CSV of this point" / «⤓ CSV этой точки»; the task sheet's free
  field is "Task from the teacher:" / «Задание преподавателя:», its undo "Restore the original" / «Вернуть исходный
  текст»; the fit's degrees of freedom are "dof" in English («χ² = …, dof = …, χ²/dof = …, Birge ratio √(χ²/dof)») and
  ν in Russian («число степеней свободы ν = …, χ²/ν = …, коэффициент Бирге √(χ²/ν)»: no Latin word in a Russian
  output, which `demo_screens.mjs` checks). EX2b's (2026-11-27): the folded Explore screens are the select «Explore
  screens» / «Экраны исследования», its options «◎ Explore: {screen}» / «◎ Исследование: {screen}»; a readout given as
  its logarithm is written «10^−149.9» and its column «log₁₀ p» in both languages; u34's zero-angular-momentum frame is
  "the ring frame" / «кольцевая система» (Exploring Black Holes' term), the body launched the other way round "the
  twin" / «двойник», its screens "Spinning hole" / «Вращение» and "Inspiral" / «Спираль» (short, so that the bar keeps
  one line) and its part "The inspiral" / «Сближение по спирали»; u35's "Beam shifts" / «Сдвиги пучка»; u37's part 5
  "A loophole-free test" / «Опыт без лазеек».
* **User documents.** A world's README and the owner guide exist as `README.md` (English) and `README.<lang>.md` for
  every other language, each linking the other at the top. A document names a part of the interface by its label in
  the document's language: the msgid in an English document, its translation from the catalogues in another. A quoted
  label is quoted exactly as the interface shows it, its unit included: "Position, nm", not "Position" (owner,
  2026-11-14).
* **Adding a language.** A row in `../LANGUAGES.md`; its code in `LANGS` of `lfviz/i18n.py` and of
  `player/js/i18n.js`; a `locales/<code>.json` next to every catalogue (`tests/test_i18n.py` lists what is missing);
  and `X.<code>.md` for every user document.

## 8. Audiences, the registry's fields and the planned items (owner, 2026-11-12 and 2026-11-13)

Four audiences, one per visualization (`../AGENTS.md` §3 rule 14): **school** (`sNN_`), **university** (`uNN_`),
**research** (`rNN_`), **laboratories** (`pNN_`, internally `playground`). The number is the item's id in the plan
(`../lfphys/sources/audiences_2026-11-12_plan.md`; owner, 2026-11-13: «Номер = id в плане»): today's university worlds
are U31–U44, the research worlds R11–R13; S01–S45, U01–U30 and R01–R10 keep their plan ids when they land. EX3
(2026-12-05) added the school worlds S26, S32 (its AC part; the oscillating circuit, resonance and the transformer stay
planned as S46, «The oscillating circuit, free and forced oscillations, resonance, the transformer») and S36, and the new ids U45 (`u45_power_electronics`), U46 (`u46_electrons_in_wire`) and R14
(`r14_long_circuit`), the next free numbers. RB1 (2026-12-15) added the research world R01 (`r01_ab_switch_2d`),
its plan id as the folder number. The old
ids (`v01_light_travel` … `v17_mie_scattering`) are aliases (`registry.ALIASES`): `registry.folder/load/describe`,
`/viz/<old>/…` (301), `/api/viz/<old>`, `POST /api/runs {viz: <old>}` and the run records (`runs.py` maps
`meta.json`'s `viz` at load and notes `viz_alias`; such a run resumes by replay, its checkpoints naming the old
folder's files). The archived reviews keep the old ids as written.

| old | new | old | new | old | new |
|---|---|---|---|---|---|
| v01_light_travel | u31_light_travel | v07_bell_test | u37_bell_test | v14_quarkonium_3d | u41_quarkonium_3d |
| v02_double_slit | u32_double_slit | v08_wave_3d | u38_wave_3d | v15_kerr_shadow | u42_kerr_shadow |
| v03_quantum_1d | u33_quantum_1d | v10_fast_observer | u39_fast_observer | v16_optical_vortices | u43_optical_vortices |
| v04_orbits | u34_orbits | v13_hydrogen_3d | u40_hydrogen_3d | v17_mie_scattering | u44_mie_scattering |
| v05_optics_bench | u35_optics_bench | v09_thomas_3d | r11_thomas_3d | v11_double_slit_2d | r12_double_slit_2d |
| v06_qcd | u36_qcd | v12_arrival_times_2d | r13_arrival_times_2d | | |

`VIZ` declares, besides §1, and `registry.load` checks (`registry.check`; `tests/test_site_registry.py`):

| field | meaning |
|---|---|
| `audience` | `school` \| `university` \| `research` \| `playground`; it agrees with the prefix; `kind` follows from it |
| `section` | one of `registry.SECTIONS` (the teaching order of the plan's §5.1: mechanics … astrophysics and cosmology) |
| `ui` | `school` \| `standard` \| `full`, by default the audience's (`registry.AUDIENCES`); `school` for the school only |
| `teaser` | a `T`: one line, what you will see |
| `related` | the same topic at other levels: world ids or planned ids (`S38`, `U27`, `R10`, `p05`); mutual between them |
| school | `curriculum` (an FRP anchor and an AP/IB/AQA anchor: `{system, grade \| unit \| topic \| section}`); `screens` with Explore and Lab work (or `lab_absent`: a `T`, why the programme has no lab for the topic); no law parameters (no modified physics). The former `guide` (guided steps) is retired: the lab's steps replace it (2026-11-14) |
| university | `courses`: `[{text: T(the book), chapters}]` |
| research | `question` (a `T`), `prior_art` (`[{ref, url}]`), `status: "hypothesis"` until reproduced (`../AGENTS.md` rule 11) |
| `recordings` | not for the laboratories, at least one: what the public site plays (`[{id, preset, seconds, fps, speed?, seed?, script?, poster?, captions?, quantize?}]`; `registry.RECORDING_LIMITS`: 1–180 s, 1–30 fps, ≤ 3600 frames, script commands `set`, `action`, `view`, `new_world`, `speed` (the playback speed only; a `new_world` resets the speed to the world's default, so a `speed` after it at the same `at`); `captions` `[{at, text: T, hold?}]` and `quantize` as in §10); chosen so that each file stays within the site's budget (3 MB target, 10 MB limit; a world 12 MB, 25 MB limit, its atlases included) at the measured rates (`tests/test_site_registry.py` `RATE_KB`) |
| `screens` | school and university (optional for a university world until it is reworked; none for the laboratories; a research world keeps the full player and may have screens without Lab work, as r14 since EX3, §10): the demonstration's Watch, Explore and Lab work in tab order, `[{id, kind: watch \| explore \| lab, label?, …}]`; their fields, limits and checks are §10 (`registry.check_screens`, catalogue form `screens_of`, atlases `atlases_of`) |

`planned.json` lists the items not built yet (school S01–S45, university U01–U30, research R01–R10, the benches
p05–p07): `id`, `audience`, `section`, `title` (an English msgid translated in `locales/`), and per audience `grades`
and `curriculum`, `priority`, `rank` and `status`, `text`; `batch` and `state` (`next` for the batch in work,
`planned` for the rest); `related`. The start page and the site show them as planned, never as startable; the site's
build drops an entry whose id exists as a folder.

## 9. The start page, the recordings and the public site (owner, 2026-11-12 and 2026-11-13; plan P17.1)

The rules for the whole repository are `../AGENTS.md` §3 rules 14–16 (one audience per item; learning materials by
audience; demonstrations on the public site from recordings), with the owner's words in `../AGENTS.md` §1; the plan is
`../lfphys/PLAN.md` P17.1 and `../lfphys/sources/audiences_2026-11-12_plan.md`. This section is what the code keeps.

**The start page** (`player/index.html`, `player/js/start.js`). One page with hash routes, the same files on the
server and on the site:

| route | shows |
|---|---|
| `#` | the four audiences (`/api/audiences`), each with its count and a picture of one of its worlds; on the server "Continue" (the last runs open or paused) |
| `#school` | the school course by section or by grade: the ready worlds (S03 since 2026-11-14) with their screens, and the planned items (`/api/planned`), honestly («Ready: k of n»), with the worlds of another level on the same topic |
| `#university`, `#research` | the worlds by section in teaching order, section chips with counts, a search box; the planned items folded at the end of their section, or under "Planned in other sections"; a research card shows its question, "Status: hypothesis" and its prior art |
| `#labs` | the laboratories: on the server today's cards ("▶ Begin", "Laws…", "📂 From a scene file…"); on the site greyed with "Works only with a running server"; the old `#playground` is redirected here |
| `#<audience>/<id>` | the same page with that card in view |

A card's buttons: "▶ Compute live" (server: `POST /api/runs`, then the player) and "▷ Recording m:ss", enabled only
for a local recording or, when `site/site.json` says `"published": true`, for the public site's recording of the same
world `version` (`start.js` reads `<site>api/recordings.json` once); otherwise it is disabled with "No recording yet:
record it locally (site/record.py) or compute live" (integrator D4). "No recording for this scenario: compute it live"
is only for a preset with no recording spec. A world with screens (§10) shows them first, in tab order: «▷ Watch m:ss»,
«◎ Explore», «✎ Lab work» (`page("run", {demo, screen})`, class `st-screen`), each greyed with "Not built here: run
site/record.py --world <id>" while its recording or atlases are missing here or not of the key this server expects (and
not on the published site with that key; §10, integrator D11); a school card has only these
and, on a server, «▶ Compute live» of its Explore screen's set-up. The lower the level, the simpler the card (rule 16):
school cards have no parameters, seed or devices; university cards fold them under "More: parameters, seed, device,
precision"; research cards show them open. The runs are not on the start page: `/runs` (`player/runs.html`,
`js/runs.js`) has the list and the removal period. The audiences' and sections' labels come from the registry through
`apiGet("audiences")`; nothing in the player repeats them.

**The code the server process holds (2026-11-18; the owner's server, started before S03 existed, listed it as "Not
loaded: … AttributeError: module 'lfphys.core.data' has no attribute 'P_ATM'").** Workers, sweeps and live points are
new processes and run the code on disk; the server process imports the engine and the framework at its start and a
world's `viz.py` when it is first asked for. `RunManager.viz` (`runs.py`) keeps a loaded world while its own Python files
and those of the worlds it imports (r13 imports r12) keep their paths, sizes and times; when they change, it drops those
packages from `sys.modules` (`<id>`, `<id>.*`) and imports them anew, so the catalogue follows a world's edit without a
restart (the expected keys of `/api/recordings` and «Compute live» read the world through it too). The engine
(`lfphys/lfphys/**/*.py`), the framework (`server/lfviz/*.py`, its server-only modules included: their edits also take
effect only after a restart), `server/serve.py` and `site/sitelib.py` cannot be imported again in place: their
signature is taken when the server starts and compared at every `/api/health` and at every world that fails to load
(`RunManager.code_changed`). When it differs, `/api/health` says `restart_needed: true` and lists the files (`changed`),
the start page shows the banner "The server's code changed on disk after it started: restart the server (docker
restart lf-viz)." (from `/api/health`, polled every 3 s), and a world that fails to load is listed under "Not loaded:"
with "the visualization does not load: the server's code changed on disk after it started: restart the server" (a `T`;
`runs.NotLoaded`) and the exception's own line in `detail`, folded under "details" (`/api/viz/<id>` and `POST
/api/runs`: 503 with the same). Any other failure keeps its own text, the exception's line also in `detail`. Tests:
`tests/test_server_reload.py`.

**Ids and aliases.** §8: the prefix is the audience, the number the plan's id; the old `vNN_` ids are aliases
everywhere an id is taken (URLs, `/api/viz/<old>`, `?rec=<old>/<rec>`, run records). The site carries `aliases.json`
(`registry.ALIASES`) for the player's `?rec=` with an old id.

**Recordings.** A demonstration's `VIZ["recordings"]` (§8) lists what the site plays. `site/record.py` runs each spec
headless (`lfviz.sim.Runner`) on a frame clock of its own: exactly `seconds × fps` frames, the script's commands at
their frames, no wall-time budget, `checkpoint`/`command`/`resumed`/`record_segment` dropped. **The same spec recorded
by the same code gives the same bytes** (integrator D6; `tests/test_recorder.py`): the frames carry no `cpu_ms` and no
`speed_actual` (the CPU time is the index entry's total `cpu_s`), and the header's kernels (`backend.used`) are reset
for each recording. A seeded stochastic recording is one realisation: a live run with the same seed draws on its own
frame clock and shows another realisation with the same statistics (review P17-site F11). **A recording fails** on an
error of the world, an exception, or a check whose last state is ✗ (as the player draws it; a check marked
`expected` is a ✗ on purpose and does not fail); its index entry counts the checks' last states (`checks`: ok, failed,
expected, info, na) and `site/check.py` fails a site whose entry counts a failed one (integrator D5); over the target size the frames are thinned by a stride (the first, the last and the poster frame always
kept, never under 2 frames per played second), over the hard limit the recording fails (`sitelib.BUDGET`: a file 3 MB
target / 10 MB limit, a world 12 / 25 MB, gzip, decimal; the exceptions accepted over target with their reasons are
`sitelib.ACCEPTED`). Output per world: `recordings/<world>/<rec>.<hash8>.lfrec.gz` and `index.json` (`{world, version,
recorder, recorder_hash, code_hash, made, recordings: [{id, preset, label, file, seconds, fps, frame_stride, frames,
frames_recorded, bytes, bytes_gz, poster_t, poster_frame, worlds, checks, cpu_s, sha256, key, version, code_hash,
made, …}]}`; `site/README.md`). Each entry carries its own `version`, `code_hash` and `made` (the player prefers them);
a recording not made now keeps its old entry only when its key is still the current one (review F9). After the
recordings, `site/record.py` builds the world's atlases (`site/atlas.py`, §10) into `recordings/<world>/atlas/` and
lists them in the same `index.json` (`atlases`); `--stale` re-records a world whose recordings or atlases are not all
present, and the world's budget counts both.

* **The key** of a recording is `sha256(spec + RECORDER_VERSION + sitelib.recorder_hash() +
  registry.code_hash(world))[:16]`; `recorder_hash` covers `site/record.py`, the image's
  `docker/requirements.lock` and `Dockerfile` (whose base image is pinned by digest, the same as the workflow's
  `PY_SLIM`: review R-F F10, 2026-11-17), and the budgets that decide the thinning (review F3); `plan.py` marks
  each `present`, `stale` or `missing`. `code_hash` covers the world's folder (`*.py`, `*.js`, not its `tests/`),
  the `*.py` of the worlds it imports (`registry.world_imports`: its own files read as text for `import`/`from <world
  id>`, transitively, the same worlds as the server's run-time `runs._world_deps`, tested for every world; r01 and r13
  import r12, so an edit of r12's Python re-keys them; another world's view is not followed: a view computes nothing;
  review R-W, W-2), `server/lfviz/` and the engine, except `registry.SERVER_ONLY` (`app.py`, `runs.py`, `atlas_live.py`: the server
  process's own modules, which no worker imports; the live points' key covers `atlas_live.py` itself, §10), so an edit
  of an HTTP route, of the runs' bookkeeping or of the live endpoint re-records nothing; an edit of
  `sim.py`, of the engine, of a world's file or of a file of a world it imports makes that world's (or every
  world's) recordings stale.
* **Recording locally** (Docker, CPU, a memory cap; at most a few containers at once on a shared host):
  `docker run --rm --memory=12g -e LFPHYS_NO_GPU=1 --user "$(id -u):$(id -g)" -v "$PWD:/lf" -w /lf/visualizations
  lfphys-viz python3 site/record.py --stale` (or `--world <id>`, `--all`, `--rec <id>`, `--out DIR`). Then
  `site/posters.mjs` remakes the pictures whose recording's key changed (`../docs/images/posters.json`), and
  `site/readme.py` the READMEs' catalogue.
* **On the server**, `/recordings/…` serves `visualizations/recordings/` (git-ignored; `LFVIZ_RECORDINGS` points
  elsewhere) and `/api/recordings` lists it with the public site's address, whether it is published and the keys the
  code on this server gives (`{worlds, site, published, expected}`; **`site/site.json`** `{"published": false, "url": …}`, committed; `LFVIZ_SITE_URL`
  overrides the address). Without a local recording of a world the player falls back to the public site's (Pages sends
  `Access-Control-Allow-Origin: *`) only when `published` is true and that index's `version` equals the local world's
  (integrator D3, D4); a screen's atlas is taken from there only with the key this server expects (§10, integrator
  D11). The player's refusals: "No such recording" (an unknown world or recording; the only one on the
  site), "No recording yet: …", "The public site could not be reached: …", and "No recording for this version: …"
  only for a real version mismatch.
* **The player on a recording** (`/run?rec=<world>/<rec>`; `api.js openRecording`, the handler interface of
  `connectRun`): the file's messages are wrapped in the player's own `history_start {frame_stride}` / `history_end`,
  so it is an ended record. `S.recording` hides ⏺, "Keep" and "⚙"; `editBlock()` and the views' `ctx.readOnly()`
  give the reason "a recording: this needs a live run" (the set-up, the actions, new worlds, adding slice planes); the
  passport ("About the recording") is built from the index entry; the instruments' CSV is made in the browser from
  the kept frames, and the sweeps are absent. The badge "RECORDING · date · code X" compares the index's `code_hash`
  with this server's (`describe()["code_hash"]`, `registry.code_hash_current`, by the code files' sizes and times) and, when they
  differ, its tooltip says "recorded with code X; this server runs Y" (design §4.6); the badge prefers the index
  entry's own `code_hash` and `made`. A view's `ctx.send("speed")` sets the player's own speed; any other view command
  gives the read-only toast. Below 1000 px the player is one scrolling column: the view first, the side columns under
  it, a sticky transport, and a wrapping top bar that keeps the badge (integrator D8). The tab title is "{title} ·
  recording" (D1). On the server "▶ Compute this scenario live" starts a run of the same scenario. In static mode,
  `?id=…` or no query says "This site plays recordings; runs are computed by a local server", with the ways to the
  start page and the quick start (start-page F12).

**The same files on the server and on the site** (`player/js/base.js`, re-exported by `api.js`). Every player page
carries `<meta name="lf-mode" content="server">`, `<meta name="lf-base" content="/">` and one import map (`three`,
`/static/`, `/viz/`); stylesheets and entry scripts are relative (`static/assets/…`, `static/js/…`). `MODE`, `BASE`,
`url(path)` and `page(name, query)` build every fetch, href and location: `page("run", {rec})` is `/run?rec=…` on the
server and `<base>run.html?rec=…` on the site. `apiGet(name)` reads `/api/<name>` on the server and
`<base>api/<name>.json` on the site for `viz`, `viz/<id>`, `audiences`, `planned`, `recordings` and `health`. A link
in a page's HTML names its target by `data-page`; one marked `data-server-only` (the runs, the devices) is removed on
the site. A view never writes an absolute path: it imports through the import map (`/static/js/…`) and links with
`page()`; a server-only link (the views' "⚙ Devices") is shown only when `MODE === "server"`.

**The site build** (`site/build.py --recordings DIR --out DIR --base /lfphys/`) writes `index.html`, `run.html`,
`legal.html`, `worksheet.html`, `404.html` (the metas set to `static` and the base, the import map's targets relative), `static/` (the
player and `static/locales/<lang>.json`), `viz/<id>/` (each world's `web/`), `api/viz.json`, `api/viz/<id>.json` (also
under each old id), `api/audiences.json`, `api/planned.json`, `api/recordings.json`, `api/health.json` (the citation),
`aliases.json`, `recordings/` (the atlases under `recordings/<world>/atlas/`), `images/`, `legal/<name>` and
`site-manifest.json` (every file's size and sha256; every world, recording and atlas with its key). `site/check.py SITE
--base /lfphys/` fails on a world, recording or atlas missing or stale (an atlas's manifest against its files: sizes,
sha256, the base, the refusals; a point or an atlas over its hard limit; a check that ends failed),
a file that differs from the manifest, a page without its metas or import map or with an absolute `/static`, `/api` or
`/viz` outside the map, a missing catalogue, audiences or i18n file, or a hard limit exceeded; over a target it warns
(the accepted ones say so). `tests/browser/site_smoke.mjs` serves the built site with `python -m http.server` under
`/lfphys/` and checks that no request leaves the sub-path or goes to `/api/`, that the start page and an audience page
render in EN and RU, that a recording plays (the timeline moves, the checks appear, the canvas is drawn), that the
laboratories are greyed with their note, the school banner is honest, every screen of every world with screens opens
(§10) and a lab's task sheet renders, and `legal.html` shows the texts.

**What `site/check.py` also checks** (review F5, F13): every catalogue world's `viz/<id>/view.js` and every named
picture's `images/<id>.jpg`; no absolute server address (`"/api…"`, `"/run…"`, `"/runs…"`, `"/settings…"`,
`"/legal…"`, `"/recordings…"`, `"/images…"`, `"/ws…"`) in a string literal of `static/**/*.js` or `viz/**/*.js`;
`api/recordings.json` agrees with `site/site.json`. It warns on an index entry or a file the registry does not ask
for; `build.py` copies only the entries the registry asks for. `site_smoke.mjs` plays **every** recording (its frames
are the index's, the poster frame shows `poster_t`), an old id, an unknown id (said, with a link to the start page),
and `run.html?id=…` (the site says it plays recordings only).

**New worlds and screens: the «new» badge (the owner, 2026-12-05, `AGENTS.md` §1: «ок, делаем оба варианта»).** New
worlds and new screens are marked «new» («новое») for a limited time after they go public, so that they are found:
on the start page the audience's tile says «New: n» (n of its worlds with something new; their titles in its
tooltip), a new world's card has the badge after its title, and a new screen of a world public before has it after its
button; on the demonstration page a new screen's tab has it after its label, and in the folded select its option ends
with « · new», as does «◎ Explore» while one of its screens is new. A new world's own screens are not marked one by
one. The badge is drawn by `chrome.css` from the element's `data-new` (`[data-new]::after`), so a tab's, a button's or a
title's text stays its own. The one source is `player/assets/news.json` (`player/js/news.js`, `site/news.py`):
`"days"` (30: the period, one constant), `"new"` (`"<world>"` or `"<world>/<screen>"` → the date it went public on the
site, `YYYY-MM-DD`, UTC, or `null` while it is not public yet) and `"known"` (every world and screen public before, no
badge). A badge shows while now (the viewer's clock) is before the date's midnight UTC plus `days` days, and always for
`null`; the file is a static asset of the player, `static/assets/news.json`, served by the server's `/static/` and
copied by `site/build.py`, so the server and the site show the same badges; a file that does not load marks nothing.
`site/build.py` writes the build's day into the site's copy for every `null` (so a badge on the site ends even if the
deploy's date was not set), and `site/check.py` fails on a site copy that is missing, malformed, undated or not
complete, and warns on the source's `null` entries. **At a deploy** the integrator sets every `null` of the entries
going public to the deploy's date (UTC) in `player/assets/news.json`, in the commit the deploy builds. **Completeness**
(rule 15: nothing is registered by hand without a check): every world of the registry (its own folders, not the test
worlds of `LFVIZ_EXTRA`) and every one of its screens is in `known` or in `new` (a screen also through its world's
entry), and every entry names one of them, with valid dates; `tests/test_site_registry.py` and `site/check.py`
(`site/news.py problems`) fail otherwise, so a world or a screen added later cannot miss its badge silently: it is
listed as new with `null` (or, if it is not to be marked, as known). A recorded baseline (`known`) was chosen over
dates derived from git or the deployments: it needs no history at build time and says explicitly what was public. An
entry whose period is over marks nothing; it may stay or move into `known` (a world's screens with it).
`python3 site/news.py` lists what is new today and what has no date yet. The lab steps of a screen (a new part of
Lab work) are not marked.

**The README's links to the site** (integrator D3, review F6, F7). While `site/site.json` says `"published": false`
the generated catalogue names each world's recordings without links, and one line says, in the README's language,
that the public site is being prepared and the recordings play on a local server. When the owner publishes the site,
the owner sets `"published": true` and runs `site/readme.py`: every recording is linked, `run.html?rec=<world>/<rec>`, with
`&lang=<code>` in a README of a language other than the default (the player does not follow the browser's language;
integrator D7). `tests/test_site_registry.py` checks both states and that the committed READMEs match the committed
setting.

**CI and publication.** `.github/workflows/pages.yml` is the site's workflow (check → record per world, cached by the key → build,
check, smoke test → deploy to GitHub Pages; a world of `site/plan.py`'s `SPLIT` is recorded per part, its recordings and
each of its atlases in a job of its own (`site/part.py`), and the build job merges the parts into the world first
(`site/merge.py`; §10 «Making them»)), every action pinned to a commit SHA with its tag in a comment, recording
in CI on the CPU. It is active since 2026-11-14, on the owner's go, with Pages' source "GitHub Actions". Whether the site is
published, and so whether the README links to it, is `site/site.json`. In the workflow (integrator D2, D5): `check`, `viz-tests` (the whole visualizations
suite, in shards) and `engine-tests` (the engine's suite) run in parallel; `record` runs only after all three. **The
workflow starts only by hand (`workflow_dispatch`), for a deploy, at most once a week** (the owner, 2026-12-29); a push
starts nothing, and the tests are run locally, in Docker, before a commit. The deploy job runs only with `deploy: true`,
the owner's go.

**Tests.** `tests/test_site_registry.py` (the registry's fields, aliases, recording specs within limits, related links,
translations of every `T`, the READMEs' generated sections up to date, a picture per world; `registry.SERVER_ONLY`
kept out of `code_hash`), `tests/test_recorder.py`, `tests/test_site_build.py`, `tests/test_site_parts.py` (the split
worlds: the matrix and its keys, `plan.MINUTES`, the parts' memory budget, the merge and its refusals), `tests/test_aliases.py`; in a browser
`tests/browser/start_page.mjs` (with the cards' screen buttons), `record_mode.mjs`, `demo_screens.mjs <port> [sizes]
[world]` (a world's screens: the toy `s98_atlas_toy`, `s03_projectile`, `u32_double_slit`; §10) (against a private server
with the local recordings) and `site_smoke.mjs` (on a built site); `node --test player/js/tests/*.test.mjs` (`record.test.mjs`: a gzip fixture
decoded through `openRecording`; `news.test.mjs`: the «new» badge's rule).

## 10. Screens and atlases (owner, 2026-11-14, 2026-11-18 and 2026-11-29; plan P17.5, batches EX1, EX2, EX2b and EX3)

The owner's words are in `../AGENTS.md` §1 («Interactive explorations and lab work for school and university»), with the owner's
answers of the same day: sliders snap only to computed points, nothing between them is drawn; the pilots and the
rework of the existing worlds come before AB1; quality over quantity. The design and its measurements:
`../lfphys/sources/explore_2026-11-14_design.md`. The pilots: `s03_projectile` (all three screens) and
`u32_double_slit` (Watch and Explore). EX2 (design `../lfphys/sources/explore_EX2_2026-11-18_design.md`, its notes
after the implementation of 2026-11-19 included) added the screens of `u34_orbits`, `u35_optics_bench` and
`u37_bell_test`, reworked S03's Lab work and made Lab work a bench on the owner's answers of 2026-11-18
(`../AGENTS.md` §1, «Lab work is a bench, not a test»: «это не проверочная работе, учащиеся не отвечают на вопросы и от
них ничего не нужно скрывать»). EX2b (design `../lfphys/sources/explore_EX2b_2026-11-27_design.md`, its notes after
the implementation of 2026-11-27 included; the owner's approval of 2026-11-20) added u37's part 5 «A loophole-free
test» (the published superconducting detectors and pulsed sources; p-values without the i.i.d. assumption), u34's
Explore «Spinning hole» and «Inspiral» with Lab parts 3 and 4, u35's Explore «Beam shifts», and the framework's F3
(the Explore screens folded into a select; readouts given as logarithms). EX3 (designs
`../lfphys/sources/explore_EX3_lenses_2026-11-29_design.md` and `../lfphys/sources/explore_EX3_electricity_2026-11-29_design.md`,
their notes after the implementation of 2026-12-05 included; the owner's request of 2026-11-29 and answers of
2026-12-04) added the school lens bench `s36_lenses`, the circuit worlds `s26_lamp_circuit`, `s32_ac_filter`,
`u45_power_electronics`, `u46_electrons_in_wire` and the research world `r14_long_circuit`. Its step F-L (the lenses
design §5.3) added axis screens, where the frames are positions along an axis and not times (F-L1), the view switch
«2D | 3D» (F-L2) and images in a point (F-L3); its toy world is `tests/site_worlds/s97_axis_toy`. Its step F-S (the
electricity design §1.4, §6) added the circuit worlds' shared schematic and oscilloscope (`player/js/schematic.js`,
`player/js/scope.js`); its toy world is `tests/site_worlds/s96_circuit_toy`. This section is what the code keeps.

**Three screens on one model.** A school or university demonstration may have, as tabs of one page
(`run.html?demo=<world>&screen=<id>` on the site, `/run?demo=…` on a server; `player/js/demo.js`):

* **Watch** («Наблюдение»): a recording of `VIZ["recordings"]` with captions, only for a phenomenon that develops in
  time. The caption strip shows the latest caption as of the cursor; each caption is a chapter tick on the timeline,
  ◀◀ / ▶▶ go to the previous or next one; the screen's `more` recordings are a select («More recordings»;
  `player/js/watch.js`): only the latest choice is played, and a recording that cannot be loaded says so in the
  caption strip («This recording could not be loaded: 503 …»; review R2-P F10). Its time label states the world's time and the playback factor, so a view does not repeat it
  (integrator D8); since EX2 (§5 F12) it is Explore's (`explore.js worldTime`, `factorText`): the world's time on a
  human scale, ns … s («world 2.4 ms · slow motion ×120 · 6.50 s / 39.95 s»), or in the world's own unit when its
  header says `units.t_show: {unit: T, s: <world seconds per unit>}` (u34: GM/c³), in seconds at school («world 0.45
  s»), the factor in powers of ten from 10⁶ on («slow motion ×1.2·10⁶»).
* **Explore** («Исследование»): an **atlas**, the world's own runs computed beforehand on a grid of a few controls. The
  sliders stop only at the grid's values on the site; the world's own view draws the point (`player/js/explore.js`,
  `atlas.js`, `record_core.js`).
* **Lab work** («Лабораторная работа»): a narrow bench (the owner, 2026-11-18: «что-то вроде стенда для проведения
  эксперимента, который можно проводить разными путями, часть из которых приведут к правильным результатам, часть к
  неправильным»): steps, each on its own atlas or on an Explore screen's, with instruments, «Measure», a table, a plot
  of any two columns, a fit whose output is printed without a verdict, and a printable task sheet (`player/js/lab.js`,
  `fit.js`, `expr.js`, `worksheet.js`). Nothing is hidden and the app judges nothing: the students record and hand in
  their own measurements, and the teacher judges them (below, «Lab work»).

Checks, «Simplifications and assumptions» (the run's own `approximations`, with their number; since AB3's merge: until
then only the full player showed them), «Physics of this world», events and the passport fold into one drawer, «How we
know this is right» (a view's `rightPanels`, u32's «Particle», «Model of the slit screen» …, fold into it too). On a server the top bar also has
«▶ Compute live»: a live run of the screen's preset with the controls' current values, in the full player (on Watch,
of the world shown: its preset, parameters and seed from that world's header; review R-P F13). A world
without screens opens its first recording, as before. School worlds need Explore and Lab work (or `lab_absent`);
a university world's screens are optional until it is reworked; the laboratories have none and keep the full player
only, and so did the research worlds until EX3: `r14_long_circuit` (EX3 R14) is the first research world with screens,
Watch (the FDTD's first 53 ns) and three Explore screens (two axis screens over the time on a log₁₀ axis, F-L1, below;
Lenz's cables in time), without Lab work (a research world has no curriculum bench); its full player stays. The layout is PhET-like and works at 390 px (one column, touch targets ≥ 44 px, no
horizontal scroll). The player's own style holds the rules every screen needs (`assets/demo.css`, `js/explore.js`;
integrator I-P, 2026-11-19, in place of the CSS u35's view scoped for itself): a slider's detent labels never collide
(`explore.js detentLabels`: every k-th label, the last always, the one before it dropped when they would touch; the
first and the last label lie inward from their ticks, `.dm-edge-l`, `.dm-edge-r`, the ticks and hit areas staying at
the value, so a long last label such as «100,000» stays within a 390 px row: step I-F), and a
detent's hit area is 44 px high and no wider than the gap to its neighbours, so a tap at a detent chooses it; a label
of the top bar's tabs is under 14 px only with five tabs or more shown (13 px at 1280 px, 12.5 px on a phone, so that
the bar keeps one line in Russian; `demo.css .dm-tabs.dm-many`, set by `demo.js` from the tabs left after the fold);
**the Explore screens fold into one select** of the bar (EX2b §7 F3-1; `explore.js foldsExplore`, `demo.js
applyFold`) in a world with two Explore screens or more when the viewport is below 1000 px, or at 1000 px or more when
the bar measured with their tabs does not keep its one line even with the theme and the help in its ☰ menu (the owner,
2026-12-05, «ок, делаем оба варианта», `AGENTS.md` §1: on a wide screen the tabs while they fit, since a screen in the
select's list was hard to find; until then a world with more than five tabs, u35's six, folded at any width): their
tabs give way to the select in the place of the first, «◎ Explore: Boundary ▾» (each option names its screen, `explore.js foldText`: a screen without
a label of its own is «◎ Explore», never «Explore: Explore»; below 1000 px, where the select has a third of a phone's
bar, and on a wider window where one of the world's names would be longer than the select (AB3's merge: 15 worlds in
Russian), the screens' own labels alone, «◎ Boundary», since «◎ Исследование: …» cut off the name that tells the screens
apart), accented while one of them is shown and reading «◎ Explore» on another screen; choosing an option opens that
screen (the address follows), the tabs' ← / → treat the select as one stop (reaching it opens the Explore screen last
shown, then the select's own keys choose among its options and Tab leaves it), and the fold follows the viewport's
width as it changes; on a phone the select takes twice a tab's share, and a name too long for it is set smaller, not
under 12 px (`explore.js foldSize`, AB3's merge: six Russian names were cut at 390 px); one still too long is cut with
an ellipsis rather than widen the bar (`demo_screens.mjs` checks that every name of the world is whole). u34's
five tabs (Watch, Explore, «Spinning hole», «Inspiral», Lab work) fold below 1000 px; in Russian their labels are
short («Вращение», «Спираль»), since the full ones overflowed the bar at 1280 px. `demo_screens.mjs` checks the fold on
every world with two Explore screens or more, in every language and size (the toy s98: folded at 390 px, not at
1280 px, and across a change of the width). The fold at 1000 px or more is the measurement's (step I-F; `explore.js barPlan`,
`demo.js applyFold`: u34's five tabs in Russian at 1280 px with their full names pushed the bar's last item 9 px into
its right padding). Measured on 2026-12-06 (a private build, the bar's title shrinking to its 4 em first): in English
u34, u35, u45 and S36 keep their tabs down to 1000 px (u35 with the theme and the help in ☰ below 1035 px); in Russian
u35 keeps its six tabs from 1240 px (compact 1 below 1280 px), u34 from 1190 px, u45 from 1165 px and S36 from 1115 px,
and folds below.
**A bar that still does not keep its one line** puts its right-hand buttons into its ☰ menu (the one the phone has),
the theme and the help first (`.dm-c1`), then «▶ Compute live» and «How we know this is right» (`.dm-c2`); the keys T
and ? keep working. The plans are tried from the fullest (the tabs as the rule has them; the tabs with compact 1,
2026-12-05: two icon buttons give way before a screen's tab does; the Explore screens folded; folded with compact 1;
folded with compact 2 — never the tabs at the price of «How we know this is right» leaving the bar) and the first that
fits is kept, measured at load, after the fonts load and on every change of
the width; the bar says which (`data-fold` "rule" | "measured" | "", `data-compact`). Measured at step I-F: u35 in
Russian at 1280 px, folded by the rule of then, took compact 1 (it was 4 px wider than the window); between 1000 and
~1125 px u34, u35, u37 and (2026-12-06) u45 and S36 take compact 2 in Russian, folded (before step I-F, their bars ran
73–277 px past the window there). A new screen's tab and option carry the «new» badge (§9 «New worlds and screens»),
which the measurement includes.
`demo_screens.mjs` checks on every screen that the bar's items lie within the window and that each right-hand action
is on the bar or in the menu. A select of the plot (x, y, fit) shrinks within its label (the head row, a grid item of
`.dm-work`, has `min-width: 0`), a long column name cut with an ellipsis: it never widens the page (W37b: 407 px at
390 px in Russian); `demo_screens.mjs` adds a long option and checks the page's width.
A select of five values or more lays its buttons out three to a row, each value inside
its button (a long one wraps within it, with a hyphen where the language has hyphenation rules: `hyphens: auto`;
review R2-P F15: «модифици|рованная» broke without one), and below 1000 px its names are in 13 px type with 4 px
padding, so that the control fits between the sticky view and the time bar (u35's seven coatings in Russian took
299 px against 278 px of room). Below 1000 px the top bar scrolls away; Explore's and Lab work's view
stays at the top (sticky)
while the controls scroll under it, the time bar stays at the bottom, and in Lab work «Measure», the stopwatch's
«⏱ Stop» and the last message sit in a sticky dock above it; the page's scroll padding equals the sticky parts'
heights, so a control the focus or a tap scrolls into view is not hidden under them (integrator D12). **Keys:** Space,
← / → and Home are the screen's shortcuts only when the focus is not on an interactive control (a button, a slider, an
input, a select, a tab, a link); on a button Space presses it, on a slider the arrows move it, and the tabs move with
← / → among themselves (ARIA tabs), the folded Explore screens' select being one stop among them (F3-1); T, ? and Escape work anywhere but in a text field (integrator D7). On a server,
where a slider also moves between its detents, the arrows, PageUp / PageDown, Home and End go to the previous or next
detent (the fine steps are for a pointer; review R2-P F2: an arrow's fine step snapped back to the same detent, so the
keys could not move it). For a screen reader the detents are hidden (`aria-hidden`: the slider and its
`aria-valuetext` are the control), a table row's delete button is «Delete row k», and the drawer's checks table names
its last column («agrees»); a wide screen's keyboard order reaches «Measure» before «▶ Launch» (`../STATUS.md` V53).
A tab chosen while another screen is still being made (its first point loading) wins: `demo.js show()` numbers its
calls and a screen whose making ends after a later choice stays hidden ([error in earlier], found by `demo_screens.mjs`
on s97 in EX3 F-L, whose first points load more slowly: both screens were shown at once, and `common()`'s check of the
selects' names failed on a control of the screen behind).

**`VIZ["screens"]`** (`registry.check_screens`; the catalogue's form `screens_of`; every text a `T`):

| kind | fields |
|---|---|
| all | `id` (a slug, unique), `kind`, `label?` (by default «Watch», «Explore», «Lab work») |
| `watch` | `recording`: a recording id whose spec has `captions`; `more?`: other recording ids for «More recordings» |
| `explore` | `preset`, `fixed?` (values on top of the preset, shown, not controls), `controls` (below), `acts` (`next`: a change arms the next launch; `now`: the shown point is replaced, the time kept), `time` (`flight`: ▶ Launch from t = 0; `buildup`: the cursor is the build-up, u32's hits; `none`: static; `axis`: the frames are positions along an axis, EX3 F-L1, below), `axis` (an axis screen's only: `{label: T, unit: T or a symbol, measurable: <id>}`), the clock (not on an axis screen): exactly one of `frame_dt` (world seconds between frames) and `fps` (frames per played second at the world's default speed; 0.1–120), `speed?` (world seconds per played second, or `"world"`: the point's own default speed; EX2 F1, below), `stop` (`{world_s}`, `{event, after_s?, max_world_s}` or `{events: {<kind or name>: n, …}, after_s?, max_world_s}`, below), `drop?` (`{types, frame_blobs, blobs?}`: what the screen does not draw), `quantize?`, `overlays?` (ids the view declares), `traces` (0–5 earlier points kept, fading), `readouts?` (measurables of the world's header, shown once their event is reached, «—» before; with their error and reference, F7, below), `seed?` (1) |
| `lab` | `instruments`, `steps`, `worksheet` (below) |

A **control** is `{param, values, default, label?, unit?}`: a parameter of the schema and its grid values (2–… per
control, at most 5 controls at school and 6 at standard, at most 1500 points as the target and 3000 as the limit per
atlas: `registry.ATLAS_LIMITS`); two booleans make a toggle, other non-numbers a select. Its own `label` and `unit` (a
`T`, or a plain symbol such as "nm") win over the parameter's, so that a schema label carrying its unit ("Wavelength,
nm") becomes «λ 600 nm» (u32's λ, d, a). **A control's label and its unit are given separately** (label "Speed",
unit "× circular"): a trace's label and the passport write «label value unit» (`explore.js diffText`), so a label that
carries its unit reads «Speed, × circular 1.1» (W34). A school screen has no law parameter among its controls (rule 4);
a standard screen may have one, flagged at the control and in the top bar while a modified point is shown. **A
control's value is written by its own name** (`labels[k]`, a `T`), else as it is: a boolean «on» / «off», a number in
the viewer's format, any other value (a select's) unchanged — never looked up as a msgid (`explore.js valueText`,
`rawValueText`; review R2-P F9: u35's polarisation "s" became «с», the msgid of seconds, and its analyser's «real»
stayed English in Russian). A world names a select's values by making it a compound control with `labels` (below;
u37's «Pairs», u35's «Glass» of part 4, its light «s (TE)» | «p (TM)» and its analyser «ideal» | «imperfect»): a plain
control's `labels` do not reach the catalogue (`registry._control` keeps them only for a compound control, and the
registry does not refuse them: `../STATUS.md` V53 (v)). The same text is used by the buttons, the passport, the
traces, the task sheet's variant set-up and Lab work's set-up columns; `demo_screens.mjs` checks that no raw value or
placeholder shows on any screen and that every select or toggle value reads as its control names it.

A **compound control** (EX2 F3) sets several parameters with one slider or select: `{id, label, unit?, values, labels?,
sets: {<param>: [one value per grid value], …}, default?}`. Its `id` is a slug that is no parameter of the schema (nor
a property every JavaScript object has); a parameter it sets is no other control, no `fixed` value and set by no other
compound control; every combination of the screen's values must resolve in the schema (a compound control may set a
select parameter: u35's glass and side set the media by their material ids). The catalogue and the manifest write it
`{param: <id>, id, compound: true, values, default, sets, labels?, label, unit, kind: slider | select, law}`; `law` is
true when it sets a law parameter (refused at school). It takes grid values only: off the grid the live endpoint
answers 400 («“{label}” sets several parameters at once: it takes only its own values»). A trace names its value
(«Δ 22.5°») and the passport adds the parameters it set; `lab_reference` receives the compound id's values and each set
parameter's list. Used by u35 (glass and side; the coatings), u37 (Δ: a = 0, b = Δ, a′ = 2Δ, b′ = 3Δ; law
and source; «Pairs»), the toys `s98_atlas_toy` and `u96_lab_toy`.

**The screen's time scale** (EX2 F1, `registry._check_clock`, `explore.js speedOf`, `worldTime`, `factorText`,
`timeLabel`). A screen or a step may declare `speed`; «normal / slow» play it × 1 and × ¼ (`SLOW`). Without `speed` a
screen keeps EX1's label; with it the label reads like Watch's (above), and the view's `ctx.speed()` is world seconds
per played second. With `fps` a frame comes every `default_speed / fps` of world time and, with a `world_s` or event
stop, the last one at the stop time; `atlas.js` keeps a point's first `state` speed as `pt.speed`, so a world whose
default speed differs per point sets `self.default_speed` in its constructor (u34: the orbit's radial period in 8
played seconds, by the engine's quadrature; a circle's turn; with its display parameter `pace` set to «the whole
inspiral in 25», EX2b's Explore «Inspiral», a radiating body's whole inspiral in 25 played seconds, its duration
estimated from the orbit-averaged rates integrated to the separatrix: a display scale, not a measurement, which
changes no computed value). A lab step with a manual stopwatch declares no `speed`,
not even 1 (it plays in real time; the registry refuses any: review R2-F F5 (b)). The atlas key covers `fps`, not `speed` (a playback speed changes no
byte).

**Captions.** A recording spec's `captions: [{at, text, hold?}]` (`at` in played seconds) are written by the recorder
as accumulative messages `caption {t, text, n, at, hold?}` at their frames, with the world time of that frame, so a
caption keeps its place under frame thinning and speed changes and is part of the recording's key. `hold` (seconds):
while the story plays, the playback stops at that caption's frame and waits `hold` seconds before it goes on, so the
text can be read (`watch.js`; the registry checks only that it is a number > 0), also at the recording's first frame;
any action (▶ / ❚❚, a scrub, a chapter) ends a hold, and scrubbing, the chapter ticks and ◀◀ / ▶▶ are not held. A script's `speed` command changes only the playback speed; a
`new_world` resets the speed to the world's default, so a script that wants another speed in the new world puts a
`speed` command after the `new_world` at the same `at`.

**The atlas** (`site/atlas.py`, `lfviz/headless.py`; design §1). One per Explore screen (its id is the screen's) and one
per lab step (`<screen>.<step>`) that does not use an Explore screen's (F9, below). A point is the world's own
`Simulation` run headless by `headless.run_spec`, the one runner of the recordings, the atlases and the server's live
points: the screen's preset, its `fixed` values and the grid values on top (a compound value expanded into the
parameters it sets, `registry.expand_values`), the screen's seed, frames every `frame_dt` (or at `fps`) from t = 0 until
the stop rule. **The stop rule** (EX2 F2, `registry._check_stop`, `stop_events`): `{world_s: t}`; `{event: k, after_s?,
max_world_s}`; or `{events: {<kind or name>: n, …}, after_s?, max_world_s}`: the point stops `after_s` after the first
kind (or name) that has occurred n times (an event counts once for each key its kind or name is; `{event: k}` is
`{events: {k: 1}}`), and `max_world_s` is required: a point whose counts are not reached by then fails, with the
counts it lacked (u34's Explore: `{events: {periapsis: 4, turn: 3, horizon: 1}, max_world_s: 1}`; u37's: 4 000
coincidences). **A world's own event** is an ordinary key of such a rule (EX2b): u34's «Spinning hole» stops at
`{events: {periapsis: 3, turn: 2, horizon: 1, far: 1}}`, `far` being an unbound orbit beyond 10 r₀ (the escape event
itself, at 1000 r₀, comes about 10⁴ M later), and its «Frame dragging» at `{events: {ten_orbits: 1}}`, sent when both
the body and its twin have made ten orbits; u37's part 5 stops at `{events: {nchi_reached: 1}, after_s: 0,
max_world_s: 1e5}`, the world's event at the N_χ fixed in advance by the set-up (below), so no counted stop on a
measurable was needed (EX2b §7). **The stop event's frame is never a point's last**: when the stop moment (the event + `after_s`)
falls within the event's own frame step, `headless.run_spec` makes one more frame a full frame step later (`frame_dt`,
or the speed / `fps`), and `site/atlas.py` refuses a point that ends on the stop event's frame (`event_frame_is_last`).
A cursor a rounding short of the last frame then still reads the event: a scrub sets the shared clock to L + t and
reads (L + t) − L, which falls about 10⁻¹⁶·L short, more than `frameIndexAt`'s 10⁻¹² of t once L ≳ 4 500·t (review
R2-F F3: on the built atlases with `after_s` 0 a scrub to the end read the frame before the stop event in 60 of 630
tries on u34's Explore, 35 of 324 on its part 1, 3 of 54 on u35's dark counts; none after the change). `after_s` (≥ 0)
is the time shown after the event (u37's 0.1 s in Explore and 0.03 s in part 1), no longer a margin against rounding.
**[error in earlier]** EX2's rule «`after_s` exceeds one frame step» was enforced nowhere, four atlases broke it, and no
absolute `after_s` could have served u34 (its frame step spans 15×–1 450× within one atlas). A point the world refuses
(`check_params`, its memory estimate, its constructor or its first showing: `headless.PointRefused`; integrator D14) is
`refused`, with its text and hint shown at that combination; a point that fails (an error, an exception, a check ending
✗, a stop event not reached by `max_world_s`, a value that cannot be packed, such as ±inf in a quantised blob) fails the
atlas. Files, per world:
`recordings/<world>/atlas/<atlas>/atlas.<hash8>.json` (the manifest), `base.<hash8>.lfpt.gz` (the default point's
header, loaded once) and `p<i>.<hash8>.lfpt.gz` (the point with the flattened index `i`, row-major, the last control
fastest: its header as a delta against the base, the world's messages, `end {reason: "atlas"}`); the world's
`index.json` lists them under `atlases`. The **key** is `sha256(atlas spec + ATLAS_VERSION + recorder_hash +
code_hash(world))[:16]` (`ATLAS_VERSION` 3 since 2026-11-18, the pool; the key covers `fps`, a compound control's
`sets` and, on a shared atlas, the laws of every step that uses it); `plan.py` marks each atlas `present`, `stale` or
`missing`, and an atlas whose manifest names a base, a pool or a point that is missing or of another size is `stale`
(`sitelib.atlas_files_ok`), so `--stale` rebuilds it, and a rebuild keeps an old atlas's index entry only with all
its files, not with its manifest alone (review R2-F F7); `RECORDER_FILES` covers `site/record.py`, `site/atlas.py`,
`lfviz/headless.py` and the image's `requirements.lock` and `Dockerfile`. **The key names the code that ran** (review
R2-F F1, [error in earlier] since EX1: a long `--all` or `--stale` run imported every world at its start and hashed
its files only at the world's turn, so an edit in between gave output of the old code under the new code's key, which
every reader then took as current): a batch build (`site/record.py`, `site/atlas.py`, `site/fixtures.py`) hashes every
world's code before it imports any world, keys the output with that hash, and before it writes a world compares the
code again and checks that no file of it, nor of the recorder, changed after the script started
(`sitelib.check_unchanged`); when one did, nothing of that world is written and the run says «the code changed during
the build … run again».
The same spec and code give the same bytes, the manifest included (it holds no build or CPU time: those are the index
entry's `made` and `cpu_s`), on the same CPU type (numpy's SIMD paths can change the last bits of a world's computed
values). A point's header delta names its base (`"$base"`, the base file's sha256, which the manifest has as
`base.sha256`): a reader merges it only with that base and drops `$base` from the merged header, as it drops `$delta`
(review R-F F2, integrator D13). The player loads points on demand
(an LRU of 24 points or 40 MB), prefetches the neighbours (±1 along every control, two requests at a time) and shows
«loading…» after 300 ms, never a blank view.

**A different simulation per set-up** (EX2b, u35). A world may build a different simulation for a set-up while the
registry sees one `VIZ["simulation"]`: u35's schema parameter `experiment` (`bench` | `beam_shifts`, not live: chosen
when the world starts) makes `viz.Simulation.__new__` return `beam_world.BeamSimulation` for «Beam shifts», with its
own header, `beam` messages, frames, checks and measurables, and `check_params` dispatches the same way. A parameter
that only one kind of set-up uses stays out of the other kind's random key (u35's `bench.rng_for` leaves the beam's
parameters out of a bench world's key; u37's `setup_key` takes its `pulsed_*` parameters only when the counting is
pulsed), so adding it changes no earlier atlas's draws ([error in earlier], W35b: the first build hashed them in and
eight recorded bench samples changed). S36 (EX3) has two kinds of simulation in one world: `mode: "strip"` (the bench's strip) and
`mode: "eye"`, for which `viz.Simulation.__new__` returns `eye_world.EyeSimulation` with its own header, `retina`
messages, checks and measurables (below, «The EX3 worlds»).

**A windowed trail** (EX2b, u34's «Inspiral»). A world whose track grows without bound sends with each frame only the
newest part (u34: the last two turns, 32 samples per turn of t, x and y, `meta.win` its time span), later samples only,
so the trail stays in time order; the view draws [t − win, t]. A point's size then follows its frames, not its
history (u34's inspiral points were up to 356 kB with the whole trail at 64 samples per turn; at most 138 kB now).

**Frames that are positions: axis screens** (EX3 F-L1; `registry._check_axis`, `headless.run_spec`, `site/atlas.py`,
`explore.js`, `lab.js`). An Explore screen, or a lab step's own atlas, may declare `time: "axis"` with
`axis: {label, unit, measurable}` (S36's strip: `{label: «Screen», unit: «mm», measurable: "screen_z"}`). Its frames are
positions, not times: the world built for the point gives them by `axis_values()`, a strictly increasing list of finite
numbers in the world's own coordinate (the frames' `t`; S36: mm along the bench), and `headless.run_spec` (clock
`{"axis": True}`) makes one frame at each, after `advance(z)`, which moves the world's screen to z and sets its `t` to z
(called directly, once per position, also below the world's start; a world without `axis_values()`, an empty, unordered
or non-finite list, or an `advance` that leaves `t` elsewhere fails the point; no script or caption is applied). Every
position is a place of its own: a check that is ✗ at any position fails the point (in time only a check's last state
counts). Its stop rule is `{"frames": "all"}`: every position a frame, none dropped. The registry refuses on an axis screen
a clock (`frame_dt`, `fps`), a `speed`, any other stop rule, `acts: "next"` (it launches nothing; `acts` is "now" by default
there), a missing or malformed `axis`; it refuses `axis` on a screen in time and `{"frames": "all"}` there; a manual
stopwatch on an axis step (nothing to time); a step's `time` other than "flight" or "axis"; and on a step that uses an
Explore screen's atlas (F9) its own `time` or `axis` (`SHARED_FIELDS`: it takes the screen's). The atlas's spec carries
`axis` only on an axis atlas (every other atlas keeps its spec's form and its key; the key covers the stop rule); the
manifest has `axis` and `frame_dt: null`. `site/atlas.py` checks that the axis's measurable is among the header's
measurables and is a finite number in every frame, and that every instrument of a step on an axis atlas reads at every
frame, not only the last (`unread`, `axis_problems`).
In the player the time bar is a slider over the positions: no ▶, ⟲ or speed (`transport(…, axis: true)`, `bar.setAxis(on)`
when a lab's part is one), its label «Screen 26.11 mm» (`explore.js axisText`: the axis's label, its measurable at the
frame to 4 significant digits, its unit), its name for a screen reader «The position shown: every step is a computed
position». ← / → move one position and Home goes to the first; Space plays nothing. A change of a control opens the new
point at its position nearest the one shown (`nearestFrame`; the set-ups' positions are their own: S36's are finest
around each set-up's smallest blur). The view holds the whole point (it is fed every message at once) and is told the
point's frames, the one shown and how to show another: `view.setAxis({frames, i, axis, pick(j)})` (optional; S36's strip
of thumbnails is the view's own, a tap on one calls `pick`). Readouts, «Measure», the instruments and the drawer read at
the position shown (the drawer's checks and events are those computed by that position: a world emits what holds for
the whole set-up at or before its first position). «CSV of this point» (standard) has every position, its first column
the axis's measurable under the axis's heading («Screen, mm»). In Lab work a row is at its position (`row.at`, the
frame's `t`): the same set-up at another position is a new row, at the same position it is replaced («Row 2 replaced:
this set-up was already measured at this position; …»). The axis need not be a length: u46's Explore is an axis over
time (31 moments from 1 µs to 1 h, `measurable` the time), r14's history screens are axes over the time on a log₁₀
scale (105 times, 8 per decade), S36's «The eye» an axis over the accommodation (`{label: «Accommodation», unit: «D»,
measurable: "acc"}`), its Lab part 4 an axis over the spectacle lenses (`{label: «Spectacle lens», unit: «D»,
measurable: "lens_power"}`: the slider chooses the lens), and S32's Lab part 2 an axis over the point's own times (the
RC step from 1 ms to 1 s: 25 positions per nominal R·C, 251 per point), so a step whose time scale differs between
points uses `time: "axis"` with the world's positions.

**The view switch «2D | 3D»** (EX3 F-L2; `demo.js`, `explore.js modesOf`, `modeFrom`, `env3d.js setShown`). A world's view
may offer two views of one computation: `export const MODES = ["2d", "3d"]` in its `web/view.js` (two or more of
`registry.VIEW_MODES`, each once; `registry.view_declarations` reads the literal, and `check_screens` refuses another)
and a method `setMode(mode)`. The top bar then shows «2D | 3D» after the tabs. The choice is a view state of the page, not
a control: it is in no atlas's key, every view of every screen (the traces' too) is told it at once and when it is made,
it is kept across points, screens and tabs and in the address (`&view=3d`; the first mode is the default and leaves the
address without it), and a reload opens it. A view that draws its 3-D in the shared environment makes it when 3-D is first
chosen and calls `env.setShown(on)` as the switch changes (hidden, the scene, its slice windows and panels are not
displayed and draw nothing; shown again, the scene takes its box's size and draws once). **S36 is the first world with
`MODES = ["2d", "3d"]`** (the lenses design §5.1–5.2), the toy s97 the test. The help («?») says what the switch is when
a world has it.

**The circuit worlds' schematic and oscilloscope** (EX3 F-S; `schematic.js`, `scope.js`). A circuit world's bench is a
fixed schematic with slots (the electricity design §1.4): each slot (an element, a meter's placement, a switch) is a
control of the screen, every combination a computed atlas point, the wrong placements included; a free circuit is the
laboratory p06's. The world's `web/view.js` declares the bench's **layout** — named points on a grid (y down), parts
`{id, kind, from, to}` (or `pins` for a MOSFET `d g s` and a transformer `a1 b1 a2 b2`; `at` for a ground symbol), wires
(polylines through named points and corners; a wire with `element` is that computed element, a resistive lead), probes,
the nodes' label points, the elements not drawn (`undrawn`), the screen's one current scale (`scale.I`, the full width),
the room kept around the points for the labels (`margin`, grid units, 1.1 by default; a label that would run past the
canvas is moved in) and `slots: {slot: {default?, choices: {choice: {parts, wires, points, probes, …}}}}` — and calls
`compose(layout, header.circuit.slots)` for the point shown. The kinds drawn (IEC 60617 style, our own drawing):
resistor, lamp, battery, dc_source, ac_source, switch, capacitor, capacitor_polar, inductor, diode, fuse, ammeter,
voltmeter, ohmmeter, box, mosfet, transformer, ground. The world's header carries `circuit: {netlist: {element: [node,
…]}, slots, probes}` and each frame `circuit: {i, v, t}` (each element's current from its first terminal to its second,
as `theories.approx.circuits` gives it; a multi-terminal part's `i["id.pin"]` into that pin; each node's voltage; the
sample's time), and, optionally, `lamps: {id: {level, rgb}}` (the glass's brightness on the display's scale and its
colour, both computed by the world), `switches`, `blown`, `readings` (a meter's display text). The schematic **draws
nothing it computes as physics**: what it derives is the drawing's bookkeeping, and each part of it is checked —
the drawn points the wires join are one node, named by the parts' terminals from the netlist, and a drawing that is not
the circuit computed (a part on other nodes, an element computed but not drawn, a node drawn twice without a wire) is
said in red under it («The drawing does not match the circuit computed: …»), never hidden; each wire's current comes
from the parts' currents by Kirchhoff's current law on the node's tree of wires (a node with a ground symbol takes the
rest through it; a loop of wires has no unique split and is refused for that node; currents that do not add up to zero
are listed). Each part's current is drawn with an arrow in its actual direction (against the part's terminals' order
when negative, none when zero) and its value with an SI prefix in the viewer's language («4.97 mA», «4,97 мА»); every
wire and lead is as wide as its current on the screen's one fixed scale (linear, 1.5 px at no current to 9 px at
`scale.I`; beyond it at full width in red, the legend says so), so a meter placed wrongly is a wrong drawing with the
current it carries. The overlay of the nodes' voltages labels each node at its `netLabels` point. The «inside the wire»
window (`createWireWindow`) draws the electrons at the positions the world computed in a piece of the lead, a scale bar
of 1, 2 or 5 × 10ⁿ µm and the elapsed time; a current is never drawn as particles moving at a display speed (the
electricity design §3.1); a world shows it where it fits (the toy: not in a view narrower than 640 px, its overlay
named «inside the wire (wide screens)»). The **oscilloscope** (`createScope`) draws two to four channels on 10 × 8
divisions with the world's own time/div and V/div (no autoscale; «sweep»: the screen of the run that holds the moment
shown, a moment on a screen's end staying on that screen; «fixed»: one window), the probe's ratio named, from the
world's `scope` messages (rows: t, then one value per channel), up to the moment shown; a screen with more samples than
pixels draws each pixel column's first, least, greatest and last sample (a peak detector: a one-sample spike among 10⁵
is kept, sparse samples are drawn exactly); a value beyond the screen is drawn at its edge, the channel marked ▲ or ▼.
The time bar's moment is the scope's cursor line, its reading each channel's last computed sample at or before it
(never interpolated); a tap or a click places cursors A and B (the nearer one moves; «Clear cursors»), with Δt, 1/Δt
and each channel's ΔV. The readings are text under the screen (a screen reader reads them). Lab work reads the meters by
instruments of kind `readout` on the measurables the frame carries (the toy's voltmeter and ammeter read the same
computed values the scope's cursor shows). A world that reports its samples at fixed times passes a frame's time to the
solver as that sample's time (the toy snaps a frame's time within 10⁻⁹ of a reported sample to it: a sliver step of
2.66·10⁻¹⁵ s once left Tellegen's balance at one sample at 0.95 of the run's largest power, fixed in the engine since,
E-C2's floor 10⁻¹³·|t|). A part's `label` is its designator («R1», «C», «QA», «CH1» for a probe or a scope channel),
drawn as written and never looked up as a msgid (`schematic.js designator`; step I-F): [error in earlier] the merged
catalogue every world's `ru.json` joins had made u45's MOSFET «C» a coulomb «Кл», a «D» a dioptre «дптр» and a
transformer «T» a tesla «Тл» (u45 keeps its names QA–QD, Cb, Cf, Lf, T1); a text `{$t}` is rendered. A part's `value`
(«10 Ω», «12 V 5 W») and a meter's display (`frame.readings`, «13.94 V», «OL») are shown by `displayText`: a msgid the
catalogue translates whole takes that translation, else each number followed by a unit (A, V, W, Ω, Hz, F, H, s with
an SI prefix) keeps its digits with the language's decimal sign and its unit is the catalogue's («13,94 В»); the rest
(OL, ~, a hold's H) stays as written. **The scope's samples** (step I-F): `createScope({…, dt})` with the world's sample
step puts the time column back on its grid (`round(t/dt)·dt`), so a u16-quantised time column still gives «the sample at
or before the moment» the frame's own; float32 samples are compared at float32 precision. `header.circuit.probes` maps a
channel to a node (an ideal probe) or `{meas: id}` (the instrument's trace: `demo_screens.mjs` compares it within the
atlas's scope quantisation); `{}` with `header.scope` is an instrument's scope checked by the world's own test (S32).
The schematic's phone layout is each world's (at 390 px about 13–15 px per grid unit; crossing wires without a
symbol; `../STATUS.md` V55 (an)).
**EX4's kinds** (step F-S4; `schematic.js` `KINDS`, each drawn after an IEC 60617 symbol whose database id the code
names): `inductor_core` (a coil on a magnetic core: `core` «closed», «open» with the yoke removed, «none»),
`transformer_core` (two windings on a core, their starts dotted), `cell` (a primary cell, `internal: true` its internal
resistance drawn in its case), `resistance_wire` (a wire on its board), `rheostat` (the winding's ends a, b and the
slider w at `pos`), `switch2` (a two-way switch: common c, contacts a and b) and `earth` (an instrument's return on the
protective earth, on the computed node `node`). A part of several pins sends one current per pin (`F.i["RH.a"]`, …):
a rheostat's and a two-way switch's three pins add up to zero, a winding's current enters at one end and leaves at the
other, an open contact carries none (`partProblems`, beyond the tolerance of the largest current), and the drawing
draws one record per path (`partPaths`); `tests/browser/demo_screens.mjs` takes each record's current as `partPaths`
does (W46's `demo_screens_ex4_kinds`, applied at EX4's integration). Two drawn nodes that are one computed node without
a wire between them are allowed only for the ground and for a node an earth symbol names. Open: the Russian accessible
list names an end «земля» in the nominative after «от»/«к», and the symbols' ids were taken from the database's search
summaries (`../STATUS.md` V56).
**AB4-c's bodies** (step F-S5 and the processing of its review AB4-FS5; the AB4 design §4.1–§4.3; `schematic.js`
`BODY_KINDS`, `bodyGeometry`, `bodyPoses`, `bodyView`): the benches of S31 and S08 draw their bodies to scale beside or
instead of a circuit — `magnet` (a cylinder magnet, its poles two greys with their letters N and S: an NdFeB magnet is
plated metal, and the school colours differ between LD's and UK kits and Russian school magnets; turned about its centre
by the frame's `phi` for S31's generator, its spin axis marked), `tube` (in its section through the axis: copper,
aluminium or plastic, its walls drawn at least 4 px wide in the material's colour beside the bore drawn to scale),
`ring_bar` (Lenz's rings, closed or cut, on a pivoted bar seen from above, the bore's hidden edges dashed), `lever` (a
bar with holes on a pivot pin, the holes numbered on request, its centre of mass marked on or off its line), `masses`
(slotted masses hanging on a hanger or standing on a block along its surface's normal), `pulley` (a pulley, or a block
of sheaves in one frame with one hook: S08's 2 + 2 tackle), `rope` (its straight pieces tangent to the sheaves it goes
round, clockwise or counterclockwise; an end at a point drawn fixed), `incline` (wood, or with a felt strip), `block` (a
block or, with wheels, a cart on an incline), `dynamometer` (a spring dynamometer: its divisions, its pointer on its
reading's mark, at the stop and red beyond its range, its range written as «F, scale 0 … 4 N») and `dimension` (a
measured length between two points or anchors, along its line, horizontally or vertically: S08's arms, h and l) — and
the circuit element `coil` (a coil in its section through the axis, two terminals, each side of its winding marked ⊗ or
⊙ for the current computed by its winding sense `sense`; its leads on the side of its terminals, the from terminal's
when their middle is on the axis's line, or the layout's `side`). Each body is drawn from the world's data only: its
sizes in metres at the layout's `scale.m` (grid units per metre, so the bodies of one drawing are to scale with one
another), its point (`at`), and its pose and motion from the frame (`state.bodies[id]`: a magnet's `z`, `v` and `phi`, a
bar's `theta`, the rings' currents `i`, a block's `s` and `v` along its board, a dynamometer's reading `F` and its
`axis_rad`, a displacement `d` in metres with y up). **Angles:** the layout's are degrees (`angle`, `axis`,
`angle_deg`), the frame's radians (`theta`, `phi`, `axis_rad`), all counterclockwise as seen, 0 to the right; a frame's
`axis` is refused, not guessed. Positions along a bar (`holes_m`, `pivot_m`, `com_m`) are measured from its middle. A
body hangs, stands or is measured on another's anchor (`{part, anchor}`: a lever's holes `h0`, `h1`, …, `pivot`,
`centre`, a pulley's `axle`, `axle0`, …, `hook`, a block's `front`, `back`, `top`, an incline's `low`, `high`, a
dynamometer's `hook`, `handle`), and a magnet `in` a tube or a coil takes its axis and is refused when wider than the
bore or turned inside it. A body is no element of the circuit (no pins; `nodesOf` and `demo_screens.mjs` leave its
records out). **The placement** takes the bodies over their travels (`bodyPoses`): at rest, every dynamometer at 0 and
at its full range (whatever hangs on it follows) and every stated travel at its ends (`travel_m`: a magnet's z, a
block's s, a displacement d; `travel_rad`: a lever's or a ring bar's theta, a magnet's phi, a dynamometer's axis, every
5° between its ends), all their combinations up to 4096 poses; so the frame's motion neither rescales the drawing nor
leaves the canvas, and `compose` refuses a layout one of whose poses cannot be drawn. A world states the travel of each
body that moves. **What cannot be drawn as computed** is listed in `info.problems` and said under the drawing («The
bodies cannot be drawn as computed: …»): a body partly outside the canvas (a travel not stated), a block off its board,
a rope passing a sheave by, a frame the bodies cannot take (they are left out; the circuit and the coil are drawn).
**What each body says** — every text, arrow, ⊗/⊙ and colour role — is decided by the pure `bodyView` and painted by
`paintItems`, so the Node tests pin it (a velocity is a muted arrow with an open head, a current the filled accent
arrow). The accessible list says each body: «M: z = −4.5 cm, v = 0.3 m/s», «F: reads 0.92 N», «Lenz (1): 900 mA, on
the ring's top away from the pivot», «tube (copper), 1 m long, bore 13 mm», «board 80 cm at 30° to the table, its
surface felt», «fixed pulley, radius 2.5 cm», «rope, 57.1 cm long», «h: 27.4 cm». A drawing without bodies draws as
before: the layouts of s24, s25, s26, s27, s32, s46, u45 and s96, every slot combination, with no state, with currents
on every element and pin and with node voltages, at 720 × 480 and 390 × 500, 2778 drawings pixel for pixel and record
for record (review AB4-FS5's processing).

**Added in the processing of review R-W31** (S31's benches as they look): a `magnet` with `end_on: true` is seen along its
spin axis — a disc of its diameter with two half-disc poles, turned by the frame's `phi` (S31's generator; refused in a
tube or a coil). A magnet in a bore too small for its letters has them outside the wall drawn, on the side of its
velocity's value, the value beyond them; a magnet in a coil has its velocity's value on the side away from the leads,
clear of the coil's name. A `tube` may have its name and material at the left of its upper end (`label_side: "left"`).
`gate` is a light gate across a tube's end or a point: `at` a point or `{part, anchor}`, `span_m` (between its two
housings; drawn at least 24 px to each side, room for a letter), `box_m: [along, across]`, its beam dashed, its record
«light gate»; drawn behind the magnet. A `coil` may name its terminals (`ends: ["1", "2"]`: a ring at each and its text between them) and
have its name on its leads' side (`name_side: "leads"`: the upright bench, where the falling magnet's speed is written on
the other). A `ring_bar` with `strip: true` is one strip as wide as the rings, its two ends curled into the rings under it
(the device sold): its length over all is 2·`arm_m` + `ring_d_m`, the rings' hidden edges dashed, a cut ring's slit
`gap_m` at `slit_deg` from the ring's top toward the strip's end; a ring's current is written beyond its arrow, along the
bar. `info.pxPerM` is the drawing's scale, for a world's browser test. **A world's own browser test compares the drawing with
the frame** (`s31_induction/tests/s31_screens.mjs`, `compareDrawing` and `overlaps`): the sizes and places in metres, the
poles, the currents' marks, the leads' nodes, the instruments' texts and the scope's trace, and no label over another or
over a body; `demo_screens.mjs` leaves these to the world.

**AB3's bodies** (step F-S6; the AB3 design `lfphys/sources/explore_AB3_2026-12-25_design.md`, S29 and S30 §3, §5):
what the magnet and force benches need beside AB4-c's, on the same rules (sizes in metres, pose and readings from
`state.bodies[id]`, texts from `bodyView`, travels stated).
* **A pose the frame leaves out is rest; a pose that is not a number is refused**, in every kind of body, AB4-c's and
  AB3's alike. A value not computed arrives as null: as an angle (`theta`, `phi`, `axis_rad`), a displacement `d`, a place
  along an axis or a board (`z`, `s`), a bow or a body's whole state it leaves the bodies out, and the schematic says which
  one is not known; it is never drawn as zero. The same holds for the frame's whole `bodies` (a view passes `frame.bodies` on
  as it came: not computed is null, nothing to pose is left out), for an angle in degrees (`theta_deg`, `phi_deg`), for a
  pulley's list of turns that is not one per sheave, and for a pose the body does not take where it is placed (a lever's
  `d`; the `d` of masses on a hook or of a magnet in a tube, whose place is the host's): it would be drawn elsewhere than
  the frame says. A reading may be null, «not known», and refuses nothing: a dynamometer's `F` (its pointer at 0, no number
  said), a velocity `v` (no arrow, a dash in the list), a ring's current in `i` (no arrow), one sheave's `phi` in a pulley's
  list (no spoke on that sheave). A travel that a kind does not have is refused as well: the placement would not keep its
  room.
* `magnet` is extended, not forked: a bar of rectangular section (`width_m` across the axis on the screen, `depth_m`
  along the line of sight: said, and used for the fit in a bore), `stack: n` in a row pole to pole (cut pieces are
  magnets with their own displacement `d`), a slab seen along its axis (`face: "N" | "S"`, `face_m: [across, up]`; no
  `stack`, `axis` or turn); placed at a point or an anchor, or standing `on` one. Every magnet, round ones too, has the
  anchors `centre`, `top`, `bottom`, and `north`, `south` unless its face is seen. It says its size and where its north
  pole points; only a round one in a coil or a tube, or one at a point that moves along its axis or turns, says `z` and
  `v` instead.
* `balance`: a top-pan balance, its anchor `pan` carries what is weighed; state `m_g` (g, signed: a tared balance
  reads minus), shown to the nearest multiple of `division_g`; beyond `max_g` dashes in red, no reading. `display` (a
  text) when the world renders the instrument itself.
* `needle`: a compass needle on its pivot seen from above, its scale numbered 0 … 180° to both sides. **Its `phi` is
  the one angle of the schematic counted clockwise as seen**: from north toward the east, as a compass counts (S29's
  needle in the design's prototypes); north is up unless `north` (degrees) says otherwise. State `band: [from, to]` (rad,
  the same sense): where the friction of its pivot can hold it, coloured between the needle's tip and the scale, and
  said. The distance of a wire above or below the needle is not seen from above: the world says it (a label), or shows
  a second view from the side (a `conductor` in section and a `dimension`).
* `solid`: a part in section, a rectangle (`size_m`) or a U (`u_m: {width, height, wall, base}`) of iron, brass,
  copper, aluminium, wood, cardboard, paper or plastic: a U-core and its yoke, a cradle for slab magnets (anchors
  `floor`, `wallL`, `wallR`, `legL`, `legR`), an iron bar `in` a coil (`z`), ballast, a card, a Hall probe. Thinner
  than 3 px it is a line of its colour.
* `conductor`: a straight wire along its length (`axis`, clamps, the computed bow `bow: {x, w}` in metres, `clear:
  true` seen through over a needle), or seen along itself (`view: "section"`): **the layout must say `into: ±1`**,
  whether a positive current goes into the screen (⊗) or out of it (⊙). With `pivot` and `strand_m` it is the
  conductor swing, `theta` positive to the right. Two parallel conductors are two of them. `loop`: the turnable short
  loop from above and from the front, one state for both views. In the view from the front the viewer stands at the
  lower edge of the view from above.
* `armature` and `commutator`: a motor's coil in section with ⊗/⊙ on its two sides, its split ring and brushes; the
  text says whether the brushes stand on the halves or over the gaps. `signs` (two texts: brush 0's, at `brush_deg`, and
  brush 1's, opposite) are the supply's terminals. **Which brush is «+» depends on the end of the shaft the commutator
  is at, and the section does not show it: the world says which end it draws.** With `i` = s·I and I > 0 the current
  enters the coil by brush 0, `["+", "−"]`, at the far end; at the near end, toward the viewer, by brush 1,
  `["−", "+"]`.
* `vector`: an arrow to scale (`quantity`: F in N, f in N/m, B in T; `scale.F`, `scale.f`, `scale.B` in grid units per
  unit). **An arrow's scale is stated**: the schematic draws an arrow of a round value (1, 2, 5 × 10ⁿ) for each
  quantity in the lower right corner and keeps that strip free (`info.scales`). Its state is `v: [x, y]`, y up; its
  longest arrows go in `travel_v`. On a wire seen along itself it starts at the wire's rim, so ⊗ and ⊙ stay readable.
* Smaller additions: `{part, anchor, offset_m: [x, y]}` (right, up); a rope's end `{pulley, turn, wound: true}` on a
  hoist's drum; `masses.discs`, a set of unequal ones; a part's own `layer` in the order of drawing; the circuit
  symbol `motor`.

What a world draws better itself stays the world's: field maps and lines, filings, a beam tube's bulb and beam, a
coil's separate turns, ray pictures. **A label's place is the layout's**: `side: ±1` puts a name or an arrow's value
beside its body; look at the bench at 1280 and 390 px in both languages. The drawings made before F-S6 are the same:
the circuits of s24, s25, s26, s27, s32, s46, u45 and s96 in every slot combination and every bench of S31's and S08's
atlases with up to five of its frames, 12 009 drawings (720 × 480 and 390 × 500 in English, 390 × 500 in Russian, both
themes), pixel for pixel and record for record but for three anchors that a round magnet's record gained (`centre`,
`top`, `bottom`).

**The engine's conventions mapped onto the schematic's** (the world steps W31 and W08 map them; `core.mechanics.rigid`
of step E-RIG and `core.em.induction` of step E-IND):

| engine | its convention | the schematic's |
|---|---|---|
| `rigid.Lever` θ | rad, counterclockwise, 0 level | lever `theta` (rad): the same |
| `rigid.Weight.x`, `rigid.Pull.x` | m along the bar from the pivot | `holes_m` (from the bar's middle) = x + `pivot_m` |
| `rigid.Bar.com` | (along, across) from the pivot, across up | `com_m` = (along + `pivot_m`, across) |
| `rigid.Pull.direction` | degrees from the upward vertical, positive toward +x | dynamometer `axis` = 90° − direction; a frame's `axis_rad` = π/2 − direction·π/180 |
| `rigid.Tackle.pull_angle` | degrees from the downward vertical | `axis` = pull_angle − 90° |
| `rigid.Tackle` order m1, f1, m2, f2 | sheaves from the rope's dead end | `rope.path` from the dead end: `{pulley, sheave, turn: "ccw"}` under a movable sheave, `"cw"` over a fixed one (rope from the left) |
| `rigid.Incline.steady_pull(pull_angle)` | degrees above the plane | `axis` = α + β (rising right), 180° − α − β (rising left) |
| `induction.rotation_table` θ | the magnet's axis turned about y from +z: (sin θ, 0, cos θ) | magnet `phi` = θ when the screen shows the engine's +z along the magnet's layout `axis` and its +x turned +90° from it (−θ when turned −90°) |
| a ring's current (the world's) | — | `i` positive right-handed about the ring's axis (the bar turned by +90°): on the ring's top it flows along the bar toward ring 0's end |
| `magnetic_needle` φ (deflections, rests, a swing; S29) | rad from north toward the east: clockwise seen from above | needle `phi`: the same (the only clockwise angle) |
| `dc_motor.RectCoil` θ | rad, the coil's normal from `ref`, right-handed about the shaft | armature and commutator `theta`: the same with the shaft toward the viewer and `axis` = the direction of `ref` |
| `dc_motor.Commutator` | the current's sign s: −1 on (0, π), +1 on (π, 2π), none within `dead_arc` | armature `i` = s·I; commutator `dead_deg` = `dead_arc` in degrees (0, the engine's default, too: the halves touch, and at an edge the contact is the one after it, as there), `brush_deg` = `brush_angle` in degrees; the brush at `brush_deg` stands on half 0 where s = +1 and is the supply's «+» with the commutator at the far end of the shaft, its «−» at the near end |
| `clamped_wire.bow` x, w | m, x from the wire's middle, w along the load | conductor `bow`: the same, w to the left of its `axis` (up for 0) |

**The EX3 worlds on these rules.**
* **S36** (`s36_lenses`; W-S36a, W-S36b) is the first world on an axis screen: Explore «Lens and screen» (108 points),
  the strip's positions in mm on the bench from the first lens's middle (1 mm within ±6 mm of the run's smallest blur,
  plus the paraxial image ±1 mm when it lies outside; 6–9 positions before the lenses, 11–28 behind); its view keeps the
  strip in its canvas (`canvas.__layout.thumbs`, in rows), with one exposure for the screens behind the lenses and one
  for those before them (the factor written on the image: the picture's light 2 mm before the lens is about 10³ times
  the image's at an iris of 10 mm). Each plane's pixel follows its computed blur (128² below 0.5 mm RMS, 96² below
  1.5 mm, 64² beyond, then coarser, 48² … 16², while the image's sampling error exceeds 3 %). Its Watch «flash» sends
  the screens' images once, as accumulative `plane` messages (`img` rgb6, `arr` u16: the earliest group path per
  pixel), and its frames only the light's front (`front`, mm of group path). S36 has **two kinds of points in one
  world** (the rule «A different simulation per set-up», above): the bench's strip (`mode: "strip"`) and the eye
  (`mode: "eye"`, `eye_world.EyeSimulation`, dispatched by `viz.Simulation.__new__`); the eye's images come once per
  frame index as accumulative `retina` messages (`img`: the retinal image, `field`: the visual field; rgb6). It is the
  first world with the view switch «2D | 3D» (above). Its glass select is the engine's catalogue
  (`materials.lens_glasses()`: fused silica and thirteen SCHOTT glasses, «{glass} ({family})») plus «model glass (an
  idealisation)», whose n_d and ν_d are shown only when it is chosen and which the header lists among the
  approximations (the owner's answer of 2026-12-04); the Explore screens' lens sets are real glasses only.
* **S26** (`s26_lamp_circuit`; W26) is the first circuit world: a fixed bench of slots (the element, the ammeter's
  place and input, the voltmeter's place, the ohmmeter) whose every combination is a point, the wrong placements
  included; its meters are the engine's Fluke 87V with their burdens, fuses and displays (a reading is the display's
  response at the cursor, its error the manual's accuracy, named in the instrument's label because a `sigma` readout
  is written «the run's own standard error»; since step I-F an `error_note` says so, below), and a set-up whose display
  reads «OL» to a step's end is refused with that text (24 of part 1's 576), because a readout's measurable was a number
  or null and null read «not reached yet» (since step I-F a null with a `meas_note` is a reading, below; S26 still
  refuses them, `../STATUS.md` V55 (v)). Its own plot replaces a scope. Its time column is sent as a 2-D blob
  (`samples.s`, (n, 5)): `:col` on a flat blob silently took one range for the whole message (refused since step I-F,
  «Quantisation»).
* **S32** (`s32_ac_filter`; W32) shows the instrument's trace on its scope (the probe setting, AC coupling and the
  bandwidth's pole by `instruments_electric.Oscilloscope.trace`), not the node voltage: it declares the scope in
  `header.scope` (time/div, each channel's V/div, offset, probe, coupling, the sample step `dt`) and draws its probes
  as parts (P1, P2, each 10 MΩ ∥ 17 pF), so `header.circuit.probes` is `{}`; its view puts the u16-quantised scope time
  back on the sample grid (`round(t/dt)·dt`); its capacitor and the RC bench's resistor are compound controls over
  catalogue parts (no off-grid value exists as a real part); its meters' display texts were rewritten by its view into
  the viewer's decimal form and unit (`displayText` does it for every circuit world since step I-F).
* **u45** (`u45_power_electronics`; W45) builds every Explore atlas from transient runs of the published converter
  (AN201709); a point the engine cannot run is refused with the solver's own text (one of «Soft switching» in W45's build,
  computed since the engine's fix at step I-E: `../STATUS.md` V55 (z)), and set-ups that saturate the core are refused with the computed volt-seconds, time to saturate and current (no
  `saturation` event is run). Its frequency is a compound control of four buttons (a slider's last detent label
  «100,000» widened a 390 px page by 5–6 px, since the player centred every detent label on its tick; the edge labels
  run inward since step I-F, and u45 keeps its buttons). Its «Inverter» starts from the DC state of the first later
  microsecond (the engine refuses DC at the start for unipolar modulation, both upper switches on: step I-E's `dc()`
  check). Since review 2026-12-06 (U1, U2, U4, U6): the converter has AN201709's clamp diodes D2, D3 and its resonant
  inductor as its own element (its Fig. 84 wiring); its steady state runs on until every state is periodic
  (`psfb.FAST_TOL`; when the fast states do not settle within `FAST_MAX` periods, the period shown is the one at which
  the slow states held best: the last one's slow residual moved with the ringing and failed «steady» on CI, 2026-12-08), and each «Soft switching» point computes three transitions per dead time (the leading leg's and
  both of the lagging leg's, whose turn-off currents carry the secondary's ringing), each with its switching MOSFET's
  energy ledger; a leg is counted soft by AN201709's criterion, no Miller plateau: V_DS ≤ 0 where the gate crosses
  V_GS(th) (`viz.ZVS_CUT`), not V_DS ≤ 4 V at the gate's command [error in earlier]; «Inverter» computes leg A's zoomed
  commutation again at the device level (`inverter.device_commutation`, some 10 s a point), so shoot-through at a dead
  time of 0 is computed, not hidden by the switch-level gate [error in earlier]. These change every «Soft switching»
  and «Inverter» point and the Watch recording: the integrator rebuilds them («Soft switching» some 30–45 min of one core a point, 10–15 h for its 21 points, against 7–10 min; measured 2026-12-06 on a host loaded twice over: 60–90 min of wall time a point).
* **u46** (`u46_electrons_in_wire`; W46) is an axis screen over time (above) on 54 points, each holding 31 moments of
  one consistent set of paths, so a student moves the time on one set-up; its Lab part 2 an axis over the field.
* **r14** (`r14_long_circuit`; R14) is the first research world with screens (above); its history screens are axis
  screens over the time (8 per decade, 1 ns to 10⁴ s), its Watch the FDTD's slices as u8; no Lab work, and no slider
  for «an off-grid value computed live» (its geometry values are selects; a live point takes 6–15 min of CPU).

**The EX4 worlds on these rules** (design `../lfphys/sources/explore_EX4_2026-12-07_design.md`; `../STATUS.md` V56).
* **S46** (`s46_oscillating_circuit`; W46) is the first world on LD's kit with a hysteretic iron core: Explore «Free
  oscillations» (time; the run's ledger per frame), «Resonance» (an axis over the generator's frequency: the air coil by
  the AC analysis, the iron by periods continued from the frequency before with Anderson's mixing), «Transformer» (a
  50 Hz sweep; the 3-D leakage and open core tabulated offline in `engine/ms_table_data.py`, a module so that the
  world's code hash covers it); Lab part 2 an axis over the ring's peaks (the scope's cursors, as the TDS2000B manual's
  «Measuring Ring Frequency»); its 87V readings without a specified accuracy are noted nulls, and each Lab part's
  default path stays inside the meters' specification (part 1's frequencies by the capacitor; part 3 the voltmeters
  alone, part 4 the currents under load with the primaries 562 18 and 562 13), the out-of-specification readings
  explained wrong ways; on a phone its stage (schematic, scope, readouts) is kept to about half the screen so that the
  controls stay reachable under the sticky view. `tests/test_s46_ci.py` computes the Watch numbers, the iron ways and
  the transformer's ways without recordings (review R-S4b R3). Its Explore «Power line» (2026-12-12/13, W46b/W46c) is
  LD's own «Overhead line model» VP3.4.5.8, after review R-S4c P3 and the owner's choice («заменить»):
  - two iron-cored transformers (562 13 whole, or its A–M half from new 3-D solves) and a filament lamp in one periodic
    steady state: Anderson's mixing at the loose tolerance, then the secant on the filament's temperature; «steady» is
    accepted only with a measured decay ratio (review R-S4d N2);
  - a set-up whose filament reaches the melting point is refused before any run, by the closed form's mean or by the
    filament's own equations on the network's Thevenin equivalent (`engine/bench.py` `ripple_closed_form`); the run's
    `burnt` event is a second guard that stops the run;
  - every shown point is checked against that second method: the lamp's voltage, the filament's mean, its peak and its
    life (`bench.LINE_RIPPLE_TOL`);
  - the filament's evaporation life (the engine's `Filament.life_bound`; the owner's «Срок жизни нити», 2026-12-13) is
    shown as a range over the assumed rated temperature (2300–2700 K), with the state «a real bulb may burn out …» when
    its shorter end melts or is under 10 minutes (`bench.LIFE_DEMO_S`); such a point is not refused. The glass glows
    beyond its rim above the rated visible power (the shared `player/js/schematic.js`; other worlds cap their level at
    1);
  - the scope has one probe: a second probe's reference on the supply would short the line's back conductor through
    the earthed chassis.
* **S24** (`s24_ohms_law`; W24): an element bench and a rheostat bench in one world (`bench`); the wires' temperature a
  state of the circuit (the engine's `ResistanceWire`), the PR02 self-heated (`SelfHeatedResistor`; a set-up whose film
  would pass 250 °C refused with the engine's text), the meters as parts (`MeterPart`, `Display`), the ohmmeter on the
  cold wire held as in S26, the micrometer a readout with a declared ±7 µm; an «OL» of the mA input a noted null with
  its computed reason (the fuse's curve ends at 1.235 A); Lab part 3 reads the rheostat's slider as `control:x`; any
  `circuit.no_dc` of a set-up becomes a refusal with the engine's text (review R-S4a R1).
* **S25** (`s25_connections`; W25) is the first published world with a static Explore screen (`time: "none"`: the
  settled bench 1 s after the switch closes, two frames a point, 396 built and 279 refused set-ups — a meter's place
  the connection has not, refused with the reason); its readouts give the meters' readings with the manual's accuracy
  and, as the reference, the value at the same place without the meters (the rules of series and parallel connection,
  `engine/bench.py closed_form`, also the checks' second method to 10⁻⁷); its resistors are Vishay PR02 at their marked
  values, the sheet applied to the settled operating point (the quasi-static `SelfHeatedResistor` is not put in a
  transient where a voltmeter's 100 pF charges in a nanosecond); an 87V «OL» (the µA input on 10 Ω) is a noted null
  that Lab work refuses with its reason. `tests/browser/demo_screens.mjs` checks a static screen as `explore.js` draws
  it: no ▶ at all (a refused point's ▶ «off»), no time bar on a phone (D12), `playToEnd` only settles (W25's
  `demo_screens_static`, applied at EX4's integration).
* **S27** (`s27_emf_internal_resistance`; W27) is the first world with a cell (`theories.models.cell`): its Explore and
  both Lab parts are axis screens over the time since the switch closed (17 moments, 0 and 1 ms … 60 s; the frame at 0
  the state just before the closing), so a reading's moment is a way of the bench (too early: the displays lag; late:
  the cell polarises); its runs start from the solver's DC point, the rested cell (`bench.START = "dc"`, bit-identical
  to a start from rest since the engine's per-node DC floor, review R-S4a D4); its «OL» readings are noted nulls; a
  current below the solver's absolute tolerance (10⁻¹⁵ A) is sent as 0 (review R-S4a V1); the rheostat's safety note
  and rating are world events (`rheostat_safety`, `rheostat_rating`); its view plots the run's samples against the time
  since the switch last changed on a log axis.

**The RB1 world on these rules** (design `../lfphys/sources/explore_RB1_2026-12-14_design.md`; `../STATUS.md` V57).
* **R01** (`r01_ab_switch_2d`; step W, review R-W processed by P-W, design
  `../lfphys/sources/explore_RB1_2026-12-14_design.md` §1.7) is the second research world with screens (Watch + three
  Explore axis screens, no Lab work), and the first whose atlas point is a **family of runs**: each point runs 13 (or
  7) time-dependent Schrödinger runs on r12's bench to one common end (`core.quantum.run_family.common_end`) and its
  axis's positions are the family's runs (the switch moments in world seconds, labelled by the measurable (t_s −
  t_p)·v/d; the ramps' durations; the 12 interferometer–switch pairs by log₁₀ of the switch's rise over d/2v); the run
  without flux and the static one are drawn at every position. A run switched at t_s > 0 starts from the run without
  flux at its last step boundary strictly before t_s (bit for bit the run from t = 0). The world's `mode` selects the
  simulation per set-up («A different simulation per set-up»): `run` (r12's Simulation subclassed, the full player and
  Watch; on the CPU on every server, the driven operator's GPU path being unverified), `switch`/`ramp`
  (`FamilySimulation`), `real` (closed forms beside a family). «Real interferometers» draws the delay of the switch on
  an axis **stretched about the emission, the passage and the detection** (a window about each event where a curve
  changes, compressed and shaded stretches between them, per-window ticks in ps or ns): times of fs–ps inside a flight
  of ns are drawn and searched where they matter (review R-W, W-1). Its sliders are selects (compound controls): a
  point takes 12–75 min of one CPU, so no off-grid value is computed live. Its Watch recordings are thinned for size
  (the wave's image every 40 pairs at ≤ 110 px, the 3-D screen's image every fourth update, `wave.amp` and
  `target.img` u8, `frame.pos|y` and `tracks.xz|y` u16): 0.90, 0.82, 0.84 MB each.
* **R03** (`r03_sorkin_plate_2d`; step W3, design `../lfphys/sources/explore_RB1_2026-12-14_design.md` §3; review R-W3
  processed by PW3) is the second research world whose atlas point is a family of runs, and the first whose Explore
  screens are **axis screens over the energy** of one family: the eight closures of a plate run once to one common end
  (`core.quantum.run_family.common_end`), each run records the time Fourier transform of its wave on a far-field line
  (`core.quantum.line_spectrum`), and the time bar moves over the energies of that one record (0.85–1.15 E₀ for a long
  packet, 0.7–1.3 E₀ for a short one); the controls choose the computed points only. Nothing below a point's measured
  far-field resolution is shown as a value anywhere (the run's message carries nulls, review R-W3, W3-1): the thresholds
  (at θ = 0 for κ_far(0), ε(0)'s groups and the connected amplitudes; over |θ| ≤ 30° for the largest |κ_far|) are hidden
  parameters set by the screen's `fixed` or, in «Closing a slit», by the closure control's sets, measured at every
  screen's points of the largest κ and the longest ringing (`r03_w_floor2.py`); a readout below is null with the note
  «below the far field's resolution». κ is normalised by the triple pattern's central maximum (Sawant et al.'s I_max,
  `core.quantum.sorkin.central_maximum`), not by its value at the centre. The far-field line is refused when it is not
  in free space over the whole width or a window face reflects more than 10⁻⁶ over the curve's energies
  (`line.not_free`, `line.face_reflects`). The world's `mode` selects the simulation (`run`: r12's Simulation
  subclassed, Watch and the full player; `family`). Its record is the longest of the research worlds (2.34 h of wall in CI's parts on twelve hardware threads).

**The AB4 worlds on these rules** (design `../lfphys/sources/explore_AB4_2026-12-19_design.md`; `../STATUS.md` V58, V59, V60).
* **S11** (`s11_satellites`; W11, processed review R-a): Newton's cannon on `theories.approx.newton`'s launch from a
  turning sphere. Its points' durations span 43 s to 5.8 days, so each point sets `self.default_speed` to its story (to
  the landing, one turn or the far distance) in 8 s and the screens use `fps: 24, speed: "world"` (as u34); its Watch
  frames each world on its own and keeps the earlier shots faded (`setStory`); its path is sampled where it bends (not
  uniformly in time), so a near-parabolic ellipse's perigee keeps its shape; the path seen from the turning ground is
  drawn turned by the angle the run sends for the mountain (`frame.site`); its compound controls name the sites and the
  towers; its Lab instruments are latched clocks and scales (a star clock, a mountain clock, the nearest and farthest
  distance), and the wrong clock (the mountain's, at the equator) is a computed way (+18.0 % in T²/a³); its
  second-method checks are conditioned on the event (a grazing landing's δr/v_r, a nearly parabolic orbit's return by
  its energy), so every live set-up the schema admits ends with its checks ✓.
* **S04** (`s04_circular_motion`; W04, review R-AB4a processed by PA2) is the first world on
  `core.mechanics.oscillators` (E-OSC): a ball on a thread circling under a stand. Its run is integrated in segments of
  whole turns, each started from the ball's last pass over the start's azimuth in the one before (`engine/bench.py
  Spiral`), so that the segments do not depend on how the run is advanced and nothing shown is recomputed (a run of 4 s
  segments is the run in one segment within 10⁻⁹). Its light gate is an instrument with a stated geometry
  (`bench.Gate`): a vertical beam through the ball centre's start position, from the paper up to a receiver held from
  outside the circle, interrupted when the ball's sphere touches it (found on the run's own path); its timer's last
  period is the measurable `T_gate`, kept when the ball passes clear of the beam and null with its reason in
  `meas_note` while there is none; the events `gate` say each interruption and the first pass that misses. Explore's
  «Turn T» is the run's own turn (the centre's passes over the start's mark), not the gate's. Explore «Conical
  pendulum» takes the circle's radius as a fraction of the length (`r_rel`), the other screens in metres (`r_m`;
  exactly one of the two is set). «Cut the thread» cuts the thread at a mark of the circle and flies the ball by
  `core.mechanics.fly` (its second method `drag_quadratic.angle_flight`); its first readout is «v at the cut», null
  before the cut, as `demo_screens.mjs` asks of a flight screen. Lab part 1 (its first control the paper circle's
  radius) sets how many turns the student times
  (`n_turns`: 1, 10, 20; the world's event `timed` at the last of them) and stops 0.5 s after the world's event
  `ready` (the turns timed and the gate's display settled: its first period, which is the second turn since the ball
  starts in its beam, or the pass that shows it will have none; 0.5 s keeps the 1.0 m thread's ten turns within
  `demo_screens.mjs`'s 20 s), with the hand stopwatch and the light gate on every point; part 2 is a step on «Conical pendulum»'s atlas (F9), its pull the
  engine's `Pendulum.static_pull`. Its view is an oblique projection of the bench with the view from above and the
  radius against time beside it, laid out around a phone's readouts (the view measures the readouts' box and redraws
  when it resizes); its paths are drawn once into layers and extended frame by frame, on CPU-backed canvases
  (`willReadFrequently`): stroked anew in every frame, or kept in a GPU-backed layer whose growing stroke list every
  frame replays, 2 500 samples brought SwiftShader (`demo_screens.mjs`) to about a frame a second.
* **S12** (`s12_oscillations`; W12, review R-S12 processed by PA3) holds four benches in one world
  (`viz.Simulation.__new__` dispatches by `bench`: «A different simulation per set-up»): the pendulum and the spring in
  time, the forced oscillations on an axis over the drive's frequency and in time. Its «Resonance» axis gives **each
  point its own frequencies** (41: half even in log f over 0.6–1.6 × f₀, half the quantiles of a Lorentzian of the
  point's own half-width at its own peak, rounded to the motor's 0.1 mHz), so a peak 3 mHz wide (a disc in air) and one
  0.4 Hz wide (in water) are both resolved; a set-up whose coils would close is refused with the engine's own message
  from a run of the bench (the motor started at the resonance with the mass at rest: the message's time is the bench's,
  not a check run's), the harmonic balance's peak in the hint, never drawn; its controls are the drive (listed from the
  largest) and then the damper, so that a sweep along the first control and a switch of the second (as
  `demo_screens.mjs` does) meet built set-ups only. **A stroboscope of a time-dependent support sends its shapes in the
  support's frame** (depths below the coil's top) **with the support's height at each phase, and the view adds the
  height once** — the same frame as the time world's frames (review R-S12, E-1, the subtraction done twice). **A
  measured band from another body is shown per point, never used as the model**: the disc's steady C_D is the model;
  Keulegan & Carpenter's plates in oscillating flow give each point's band of the peak and Q_eff (no disc measured at the
  bench's frequency parameter). **The drawing shows the model's extent**: the unbounded water as a tank cut off by break
  lines, the rod broken, the tank's size and the confinement's estimate in the drawer. The same browser test fits each
  law of a lab step on the rows it measured along the step's first control: a law's x must therefore vary along that
  control (S12's part 3 lists the mass first), and a step whose plot's x is its axis (part 4: the drive's frequency)
  declares no law — its references are the screen's readouts, its only fit a parabola (its vertex the peak's frequency).
  A task sheet's first page and its «Computed for this bench» page each hold one A4 page. Its pendulum lab steps stop
  at the light gate's twelfth period (the world's `period` events), so a hand stopwatch over ten periods has the swing to
  time. Two rules every world keeps, found while building it: an axis world's `advance` sets its `t` to the time asked,
  not to the position shown (a live run's «step» asks a time past the nearest position, and the runner's loop `while
  sim.t < target` never ends otherwise), and a time world's clock goes on past its computed span, its frames held at the
  span's end (a recording a few ulps longer than the span loops likewise).
* **S34** (`s34_mirrors`; W34, review R-S34 processed by P34) holds three benches in one world
  (`viz.Simulation.__new__` dispatches by `bench`; `worlds.py`): the optical disc (static, or an axis over α with
  `sweep`; the flash in time), the mirror bench (an axis over the screen's position along the reflected axis) and the
  glass plate with the second candle (an axis over the candle's place). It is the first world on E-RP's posed surfaces
  and `image_screens`: **a screen that faces a mirror casts its own shadow** on the incoming light (the card is its own
  window): straight, the 60 mm card is wider than the 50.8 mm mirror and stops all the light at every position, so
  «Concave and convex» keeps one straight point per mirror, where the image readouts say that no light reaches the card
  instead of a value, and the side view ends every drawn ray where the card stops it (the run's crossings per position);
  a real bench turns its mirror (10°: the reflected axis at 20°). **No screen sees the picture directly**
  (`bench.direct_light`, tested against its closed form: such positions are not built, the header counts them;
  straight, the screens stop at the picture's lightbox), since `image_screens` follows only the light that meets the
  mirror first. **A sharpest place is a minimum in front of where the light stops**: the scan's smallest spot at the
  last lit position (straight, the lightbox) is no value, and the readout says why. The images are shown as seen from
  the mirror's side (mirrored against the engine's view from behind the screen). The near-axis image is two ray pairs
  near the pole crossed and **Richardson-extrapolated** (h and 2h), against the mirror formula or Coddington's
  equations; the single points' rays are weighted by the picture's cos θ and the exact solid angle of the mirror's patch
  (its slope included). The disc draws the slit's middle ray as a band of the slit's width and its edges, on a dark
  disc, coloured against the lamp's white, each segment in the group the run sends; a back-silvered mirror's two rays
  are named by their origin (the glass's front face, the silver), never by brightness (at grazing incidence the front
  face's is the brighter). Lab part 1a is an axis step over the angle (`../STATUS.md` V59 (bk)); part 1b's law is the angle of
  the widest gap (the engine's search; the framework's plot check otherwise raced the plot's first frame: V59 (bl)); Lab
  part 3's RMS columns are the bench's computed values, labelled so. The images' sampling check is S36's (≤ 3 %
  relative, coarsening down to 8²) or, at 8², the noise as the strip shows it ≤ 1 % of the strip's white. **A live point
  of the mirror bench** is sized by its own screen positions (its estimate 0.75 GB and 7.3 MB a position, 0.8–1.2 GB; a
  set-up over 60 positions is refused before tracing, with the world's words): the server's default live-point budget
  on a 4 GB container (1.2 GB, 1.02 GB askable) refuses points of more than about 38 positions at once; set
  `LFVIZ_POINT_MEM_GB=1.5` or give the server 6 GB to take them all.
* Measured on 2026-12-23 by R-S34's processing P34 (a private build, Docker, CPU, `--jobs 1`, the wavelengths on two
  threads, 2 CPUs of a shared host): **S34** 1.58 MB (1 580 407 B; design 2.46: Watch `flash` 0.01 MB, 560 frames;
  Explore «Law of reflection» 27 points 0.12 MB; «Plane mirror» 12 points 0.18 MB; «Concave and convex» 18 points
  0.74 MB, largest point 235.0 kB (two over the 150 kB target: 213.5, 235.0 kB); Lab `lab.angle` 0.03 MB, `lab.double`
  0.03 MB, `lab.plate` 0.04 MB, `lab.focal` 0.42 MB; 0 refused); 2.00 h of CPU, 1.06 h of wall.
* **S37** (`s37_dispersion`; W37, review R-AB4b-S37 processed by P37) holds three benches in one world
  (`viz.Simulation.__new__` dispatches by `bench`): the prism (`engine/prism_bench.py`) is the first world on E-RP's
  posed, non-sequential tracer: a lens, a prism of `rays.prism` and a screen as posed surfaces, every wavelength's rays
  split by Fresnel's law down to 10⁻⁴ and binned on the screen by cloud in cell, each line image then convolved with
  the iris's line-spread function (the engine's `pupil_psf.airy_pattern` integrated along the slit, at the traced
  beam's own aperture across the table). **White light is traced every 10 nm and refined where the interpolation
  differs from a direct trace** (every interval's middle traced: the place within half a bin or 1/20 of the image's rms
  width, the power within 2 %, halved down to 0.3125 nm; the world's check `interp` over every position: the light left
  outside at that step below 1 %), since a 5 nm grid banded a dense flint's spectrum into separate slit images and a
  10 nm grid misplaced the light by millimetres next to a total-reflection edge. Its Explore «Prism» is an axis over
  the prism table's angle (the incidence 25–85° by 1° plus the d line's minimum exactly, so the minimum is a position);
  the view draws the screen in one window per point, fixed in the room (the union of every position's lit part), and
  below it an enlarged strip that follows the light; a wavelength whose chief ray ends in the glass is a null readout
  with the note «totally reflected inside the prism». Lab part 1 turns only over the angles at which every goniometer
  reads: `demo_screens.mjs` measures an axis lab step at its first, last and seven positions between (`../STATUS.md`
  V59 (am)). Its screen images are 1-row `rgb6sqrt` images (the lamp's weak blue banded at `rgb6`), its Watch's arrival
  map NaN where dark (a 10⁹ sentinel quantised at `u16` lost the arrival times). «Colours and filters» and «Rainbow» are
  static (as S25); the rainbow's sky is binned by the angle from the antisolar point and by the reflections inside (the
  second bow an overlay). Costs (private build 2026-12-23, 4 CPUs): 1.48 MB (Prism 529 kB, Colours 268 kB, Rainbow
  317 kB, lab.minimum 262 kB, lab.slit 65 kB, two recordings 38 kB), about 0.88 CPU h (the Prism atlas 2553 s), largest
  point 69.7 kB.
* **S38** (`s38_wave_optics`; W38, review R-S38 processed by P38) holds five benches in one world
  (`viz.Simulation.__new__` dispatches by `bench`): slits and gratings static on Explore, the film and the polarisers on axes over the thickness and the
  analyser's angle, the Watch's turning analyser in time. **A static bench measured in Lab work is an axis over a
  position** (`positions: "steps"`: the screen moved along the bench, 0.5–1.0 m behind a grating, 1.0–2.0 m behind the
  slits; the axis's measurable `screen`): a static step in time cannot say «nothing to measure yet» before its launch,
  as `demo_screens.mjs` asks; each position sends its own pattern (`pattern`, `replace`, keyed by its distance) and its
  own checks. Its slits are Kirchhoff's boundary values of a laser's Gaussian beam propagated by the exact angular
  spectrum with the Rayleigh–Sommerfeld integral as the second method. **An assumed eye is one rule with a band:** a
  fringe is seen when its height and its topographic prominence reach 1 % of the brightest point (a band of two humps
  with a shallower dip is one fringe), and every point shows the counts at 0.3 % and 3 % beside it. Its gratings show the
  orders that leave the plate's back face (Fresnel's transmission per order and polarisation), the trapped ones listed;
  a spot narrower than 2.5 px is drawn 2.5 px wide (said in the help). A drawn set-up is the computed one: the Brewster
  plate stands at one angle for every colour and is drawn at it, the light reflected to the analyser. The view's layout
  writes the screen's box under `screen` where the player's screen id also sits: its browser test reads the box only
  where it is an array.
* Measured on 2026-12-23 by R-S38's processing (a private build, Docker, CPU, `--jobs 2`): **S38** 0.89 MB (894 950 B;
  Watch `turning` 16.8 kB, 480 frames; Explore «Slits» 36 points 196 kB, «Gratings» 30 + 6 refused 76 kB, «Soap film»
  4 × 301 thicknesses 283 kB, «Polarisers» 20 × 73 angles 43 kB; Lab parts 45 and 186 kB; largest point 70.2 kB); 592 s
  of CPU (the gratings 433 s: the lamp on LD 469 98, 31 wavelengths × 2 polarisations × 600–1000 orders), 326 s of wall.
* **S08** (`s08_simple_machines`; W08, processed P-08) holds three benches in one world (`viz.Simulation.__new__`
  dispatches by `bench`) and is the first world drawn with AB4-c's bodies alone (no circuit): the lever and the pulleys
  static on Explore and **axes in Lab work** (the dynamometer's angle φ; the load's rise h), the incline in time. **A
  bench whose values exist only at marks takes them as selects** (a load hangs at a hole 50 mm apart and is a whole
  number of weights). **The drawing keeps the engine's geometry** (the 2 + 2 tackle's sheaves at ±2R, the fixed block
  2R aside, every rope segment vertical as `Tackle` assumes; the dynamometer's axis_rad = π/2 − φ). **What a reading's
  reference says it is**: a readout's `ref` is the formula's value whatever the instrument's zero, and the reading by a
  wrong way's closed form is a readout of its own (the incline zeroed hanging: μ_k·N + W·sin α − w·(1 − sin α)); a
  readout read to the division carries the instrument's error as its `sigma` («0.80 ± 0.10 N»); captions quote what the
  instrument reads to its division first, the unrounded value beside it. **A drag starts as the bench can**: a thread
  cannot push, so where the block holds by itself the spring carries the dynamometer's moving parts (`extension0`). The
  incline's pointer is the clipped `Dynamometer.trace`; its samples are sent with every frame (the plot reaches the
  moment shown). Costs (private build 2026-12-23, after R-W08, 2 CPUs): 2.23 MB (Explore «Incline» 620 kB,
  `lab.incline` 1 235 kB, the rest ≤ 131 kB; largest point 28.7 kB), 18 s of CPU.
* **S31** (`s31_induction`; W31, processed P-31) holds four benches in one world (`viz.Simulation.__new__` dispatches by
  `bench`): the magnet and LD's coils, Lenz's rings, the pipe and the generator. It is the first world on E-IND's
  `core.em.induction` and the first to draw F-S5's bodies beside a circuit. **The engine's tables are made once
  offline** (`engine/tables.py` →
  `engine/table_data.py`, as S46's `ms_tables`: the coils' Ψ(z) every 1 mm, the ring's Φ(α, y), the tubes' end profiles, the
  generator's Ψ(θ)), with the errors the engine measured, byte-reproducible, and recomputed at nodes by the tests. **A hand at a
  constant speed** is the circuit's equation at the exact speed (DOP853), its second method `move` with the magnet free (a
  10⁶ kg body); a drop is `move` itself. **A run goes on until what it shows is over**: the bar pushed by the ring coasts 10 s
  after the hand stops; where a computed table ends first, the run is cut there and the event, the check and the README
  say so. **The instruments are the engine's**: the scope's record (2500 points over the run's ten divisions, the frame's
  circuit time the scope's sample at or before it, so the cursor and the frame agree), its Max/Min and the saved record's
  areas; the 87V's display (one pole, 80 % in 100 ms, four updates a second), its MIN MAX (the response's extremes) and its
  Peak MIN MAX (250 µs means, checked against `read_peak`). **A meter's reading carries the unit of the input in use**, set per
  point in the header (`with_units`); **a reading the manual gives no accuracy** (the generator's AC at 5–20 Hz) keeps its value
  and has the engine's note in the accuracy's place (`meas_note`). **A bodies-only bench in a circuit world** (the rings, the
  pipe) carries an empty circuit in its header and frames. **A readout is null before its event** (the first lobe's peak, the bar's
  turn when the hand stops, the gates' time, the motor's mean torque). **A parameter shown by one condition belongs to one bench**
  (the rings' `ring_v` beside the hand's `v`). **A layout's change drops the old state first** (`sch.setState({})` before
  `setLayout`): the old currents against the new circuit would raise the schematic's warning line for one drawing.
* Measured on 2026-12-24 by P-31 (a private build, Docker, CPU, `--jobs 2`, 2 CPUs of a shared host): **S31** **3.46
  MB** (3 460 553 B): Watch `faraday` 58 kB (400 frames), `slow_fall` 27 kB (480 frames); Explore «Magnet and coil» 60
  points 1.24 MB, «Lenz's rings» 8 points 90 kB, «Pipe» 7 + 1 refused 32 kB, «Generator» 18 points 344 kB; Lab
  `lab.direction` 48 points 1.02 MB, `lab.rate` 18 points 377 kB, `lab.drop` 15 points 252 kB; the largest point 26.3
  kB; CPU 295 s (165 s of wall), plus the tables once offline, about 6 min.
* Tests: `s04_circular_motion/tests/test_s04_circular_motion.py` (with `LFVIZ_S04_ATLAS`: every built point, every way
  on the built atlas with the gate's fresh, kept and missing periods, Explore's two forces at every frame, the checks'
  ranges, the captions against the recordings) and `s04_screens.mjs`; `s12_oscillations/tests/test_s12_oscillations.py`
  (the kit, the worlds against the engine, the stroboscope's frame, the refusals with the bench's times, every way of
  the bench on the built atlas with `LFVIZ_S12_ATLAS` pinned to the README's printed digits in both languages, the Watch
  numbers, the README's ranges over the built grid) and `s12_screens.mjs` (the bench and the plot inside their boxes at
  every computed point and frequency, the stroboscope's coil from the drawn support and its end where the run's height
  puts it, the drawn water clear of the mass, the captions clear of them, the phone layout);
  `s34_mirrors/tests/test_s34_mirrors.py` (without a build: the closed forms, every README number the cheap runs give,
  the checks fed wrong numbers, a cheap run of the strip; with `LFVIZ_S34_ATLAS`: every built point's checks, the ways
  and the README §5's table on the built atlases in both languages, the flash's captions) and `s34_screens.mjs` (the
  bench, the image, the strip's thumbnails and every label inside the canvas, the card drawn across the reflected axis,
  with the mirror straight every drawn ray ending at the card and the readouts saying that no light reaches it, the
  phone layout);
  `s37_dispersion/tests/test_s37_dispersion.py` (the prism against the closed-form minimum deviation and the design's
  spreads, the white light's refinement against direct traces, the light's ledger, the iris's diffraction against a
  round pupil's line-spread function, the sodium doublet's band, the rainbow against Descartes and the flask's limits,
  the filters against SCHOTT's printed colours, the Watch captions against runs of their presets, with
  `LFVIZ_S37_ATLAS` every built point's checks and the bench's ways on the built atlases, the README's numbers) and
  `s37_screens.mjs` (the bench, the screen's image and its enlarged strip inside the canvas, the screen's window the
  same at every position of the table, the swatches and the rainbow's sky inside the canvas, the phone layout);
  `s38_wave_optics/tests/test_s38_wave_optics.py` (the kit, the slits against the far field and the
  Rayleigh–Sommerfeld integral, the missing orders, the rule of the fringes seen and its band, the gratings against
  E-GR's table, the back face and a ±400 window, the orders' powers, spots and colours, the film against the single
  film's closed form and the design's colours, the polarisers against the closed forms with the Brewster plate at its
  one angle and the laser straight into the analyser, the colours behind three sheets, the Watch's numbers, every way of
  the bench on the built atlas with `LFVIZ_S38_ATLAS`, the README's numbers in both languages) and `s38_screens.mjs`
  (the bench's parts and the plot inside their boxes at every computed point and position, the slits' screen to scale,
  the glass plate at its computed angle, the refusals said, the phone layout);
  `s08_simple_machines/tests/test_s08_simple_machines.py` (the kit; the three worlds against closed forms written in
  the test — the moments, the movable and the fixed pulley's T₁ − T₀ with the frame on the axle, the stick–slip cycle,
  the start with the thread just taut; the zero's orientation; the references; the instruments' measurables, the
  formula columns, the controls' labels, the variants, the stops, the checks' tolerances and the info rows; every way
  of README §3 and the Watch captions on the built atlas with `LFVIZ_S08_ATLAS`, pinned to the README's digits EN and
  RU) and `s08_screens.mjs` (every body inside the canvas at every point and position, the pointer on the frame's
  reading, the weights drawn the frame's load, the arms and the dynamometer's angle the frame's, the rope vertical, the
  block at s0 plus its travel, the plot up to and reaching the moment, «the plot» only on the incline);
  `s31_induction/tests/test_s31_induction.py` (the kit; the tables at their nodes; every bench against closed forms
  with its signs; the frames alone balanced in the units their header prints; causality; no unfilled place in any text;
  the controls' labels; every number of the README's section 1, EN and RU, from the built points; the Lab's columns)
  and `s31_screens.mjs` (`compareDrawing`, `overlaps`: the drawing against the frame at every built point and ten
  moments, no label over another or a body; both recordings; the Lab's parts, the ground clip on either terminal).

**The AB3 worlds on these rules** (design `../lfphys/sources/explore_AB3_2026-12-25_design.md`; `../STATUS.md` V61).
* **S35** (`s35_refraction`; W35) holds nine benches in one world (`bench`). **Beyond the critical angle there is no value**: the scale's
  readings are `None` with the reason «no refracted ray», the meter reads a true 0.0, and nothing is drawn; the three switch together at 0.05 %. **Reflected
  light is every way reflected at the flat side only** (a cell's wall sends light to and fro); its edges are those of the light reflected once. Light that
  belongs to neither ray is drawn, named and in no reading, with this run's own largest share in the drawer; **the run says of every drawn way what its light is**
  (`kinds`), the view does not guess it from an angle. **A picture whose lesson is an angle is to scale** (the fibre's first 8 mm). **`s35_screens.mjs` reads the canvas's
  pixels** against the readings: checks on `__layout` alone let 32 of 35 wrong drawings pass. **A plot that no line fits names no fit** (`plot` without `fit`, Lab part 3); the
  player then offers and draws none. **Light through acrylic is an upper bound** and
  says so beside the number. **What a position does not change is drawn once per point** (`still` in `web/view.js`: charts, the turn's rays): a software
  renderer needed 0.9 s a position without it. The scale is read by `lfviz.optical_disc`, shared with S34. A reading names a reference only in a point
  that has it (`_with_references`). A control's numeric values go upwards (the server's slider snaps to them).
* Measured on 2026-12-26 by W35 (a private build, Docker, CPU, `--jobs 2`, 2 CPUs of a shared host): **S35** 2.09 MB (Watch 0.28 MB; Explore «On the disc» 12
  points 0.56 MB, largest 128.5 kB; «Plate and prism» 10, 0.16 MB; «Into water and glass» 3, 0.02 MB; «Light guide» 5, 0.16 MB; «Bent fibre» 8, 0.08 MB; Lab
  0.13, 0.05, 0.61, 0.03 MB; 0 refused); 130 s of CPU, 101 s of wall.
* **S29** (`s29_magnetic_field`; W29) holds eleven benches in one world (`bench`). **What a run brings about is not shown before it**: the needle's place of rest, its time and the pivot's band are `None` (with the reason «still
  swinging») until the event `rest`; at t = 0 the tapped angle too. **Three angles have three names** (now, at rest, after light taps). **A point that depends on its history is two points** («for the first time», «after they were pushed
  together»). **After a jump neither gap nor force is drawn, and the force has no value** but the words that give the one that lifted the magnet: the force across a closed gap is not computed.
  **A law beside the lab names the set-up it was computed for**: the site computes it once, for the controls' defaults, and shows it beside every other. **A half-difference of two readings on one grid is not called an error.** **No place inside a conductor is given for what happens outside it.** **The current's arrow beside a wire stands clear of what the wire passes over**: the conductor is drawn long enough
  (`needleLayout`), and `s29_screens.mjs` reads the arrow from the pixels. **Texts are kept apart by measuring them**: the test wraps `fillText` of both canvases, takes every text's box and colour and lets no two overlap, in all points with the wire across the needle. The probe on a card stands on a node of the map; nothing between nodes is interpolated. What a 3-D solver adds (the iron) is taken as the difference of two
  solutions on one grid and added to the closed form (`engine/core.py`), its tables made offline (`engine/tables.py`). **A msgid that another world already has brings that world's Russian word**: list and read the shared ones.
* Measured on 2026-12-27 by W29 (a private build, Docker, CPU, `--jobs 2`, 2 CPUs of a shared host): **S29** 5.77 MB (Watch 0.04 MB; Explore «Wire and needle» 288 points 1.23 MB, largest 13.6 kB; «Field pictures» 120, 0.77 MB;
  «Magnets» 126, 1.48 MB, largest 16.6 kB, 2 refused; «Coil» 50, 0.16 MB; «Electromagnet» 8, 0.03 MB; Lab 1.44, 0.04, 0.39, 0.13, 0.07 MB); 1347 s of CPU, 849 s of them «Magnets» (a magnet's cells follow its own curve); its
  offline tables 2945 s once. Live, one point of «Magnets» takes 5–34 s under a load of about 12.
* **S30** (`s30_ampere_force`; W30) holds eight benches in one world (`bench`). **The fields are tables made once** (`engine/tables.py`, about 6 min of CPU: only the planes and lines the benches use, 360 kB of text in
  `engine/table_data.py`); no build and no live run solves a field, and the benches' integrals of a finer solution (`engine/table_fine.py`) are the reference of a test. **A direction is computed twice**: the drawing takes the sign from the frame, the tests form I × B from
  the field's and the current's own directions, `s30_screens.mjs` reads the marks, the arrows and the poles from the canvas's pixels. The side a force points to is taken from chords, not from neighbouring points
  of a rounded path. **What a maker does not print is a band beside the number** (the motor's efficiency, its drum, the Magnadur's B_r), never a single line. **A formula of an even field is the dashed line beside the
  computed curve** and says so, with its sign. **An arrow has its scale printed beside it**, or it is no arrow. **Where a motor «starts»** is decided by the work along the turn, not by the first movement. **What a screen has not is not in the page** (a schematic hidden but present is taken for one that draws nothing). **A view must have its height in the full player too**: start «Compute
  live» in the world's own browser test (S30's starts it on three benches). On a phone the bar of a flight with speeds is 184 px high: view and readouts together at most 560 px, or no control fits between them.
* Measured on 2026-12-27 by W30 (a private build, Docker, CPU, `--jobs 2`, 2 CPUs of a shared host): **S30** 3.61 MB (Watch 0.16 MB; Explore «Force on a wire» 280 points 1.13 MB; «Coil between poles» 24, 0.19 MB; «Motor lifts a
  weight» 25, 0.20 MB, largest 14.7 kB; «Electron beam» 276, 0.60 MB; «Two wires» 56, 0.20 MB; Lab 0.11, 0.25, 0.23, 0.37, 0.17 MB; 0 refused); 146 s of CPU, 145 s of wall.

**What every point shares goes in the header** (EX2b, W35b): a point's header is delta-coded against the base (above),
so a text that is the same in every point (u35's approximations of «Beam shifts», 1 kB per point) costs nothing in the
points when it is in the header; a world repeats it in a message only after a live change.

**The pool** (EX2 F10, `headless.Packer`'s second pass, `pool_ids`, `pool_points`, `pool_file`; `protocol.PoolRef`,
`decode(pool=)`; `api.js decode(buf, pool)`, `readPool`). After every point of an atlas is computed, each packed blob
(after quantisation) of at least 256 bytes (`headless.POOL_MIN_BYTES`) that occurs in two or more points is stored once
in `pool.<hash8>.lfpt.gz` (one message whose blobs are named by the first 16 hex digits of the sha256 over the blob's
descriptor JSON + "\n" + its stored bytes, so that the same bytes of another dtype, shape or quantisation are not
shared) and replaced in the points by `{name, pool: "<sha16>"}`; the manifest names it (`pool: {file, bytes_gz,
sha256}`) as it names the base; the player fetches it once per atlas (`atlas.js`); a missing pool, or one of another
size, makes the atlas `stale`; `build.py` copies it and `check.py` checks it. Live points are never pooled
(`atlas_live` unpools a point it takes from the built atlas). Pooling is automatic; a world measures its sizes after it
(u35: the angle curves, the same for every θ and polarisation of a sample, once per atlas; u34 has no shared blob).

**Stochastic points** store one seeded sample and the run's own computed distribution (u32: about 5000 hits and the
expectation curves, with the sample's χ² against them); another sample is drawn only by «Another sample» on a server, and its reply is shown only when it is still the one
asked for, as a slider's point (review R2-P F3: a late reply replaced a later pick).
An atlas's points share the screen's `seed`, so **a world seeds its random numbers by the seed and the set-up
together** (u35's `engine/bench.py rng_for(seed, params)`: the set-up's parameters as sorted JSON, hashed to 64 bits,
with the seed): with the seed alone every point of a grid draws the same random numbers (common random numbers), the
fluctuations of neighbouring set-ups move together and a fit across them sees a χ²/dof far below 1 and a shared bias
(W35: way 1 on the first build, χ²/ν 0.16 and n 2.7σ low). u32 and u37 seed every generator of a run, the secondary
ones included (u32's bootstrap and flow lines, u37's emissions and setting bits), by the seed and the set-up's key
(their `engine/experiment.py setup_key`; integrator I-S, 2026-11-19: with the seed alone u32's neighbouring points
detected their photons at the same instants and u37's E residuals at two angles correlated with r = 0.36).

**Pulsed counting** (EX2b §2.6, u37's part 5; `engine/experiment.py Pulsed`, `pulsed.py`). u37's third counting mode,
`pulsed`, is a source of trials (Vienna: one pump pulse per 1 µs trial; Boulder: trials of 15 pulse slots, 1, 3, 5 or
7 read). Per frame the world draws the source's trials; Vienna's invalid trials (the digitizer's blind time) are
removed binomially, the valid ones split among the setting pairs by fair bits, and their outcomes drawn from the exact
multinomial of `bell_stats.source_trial`'s tables. **The stop is exact at the N_χ-th contributing trial**, N_χ fixed in
advance by the set-up: within the frame that reaches it the positions of the contributing trials are a uniform subset
and the outcomes before the stop multivariate hypergeometric, so the counts end exactly there and freeze from then on
(the event `nchi_reached`; the screen's clock `fps: 1`, `speed: "world"`, the world's default speed being the expected
stop time ÷ 20, about twenty frames per point). 4·10⁵ trials per frame are also simulated in time
(`photodetector.pulse_trials`, `flag_invalid`) as the independent check. Its atlas `lab.loophole_free` has 72 points
(6 experiments and detectors × 3 states and settings, Gisin and Gisin's local model among them × 4 windows: the
published one, three times wider, a third of it, the pulse spacing): 57 built and 15 refused with their reasons (Vienna
has no window wider than its trial nor a pulse spacing other than it; a window narrower than the trial is refused for
the TES, whose jitter the sources do not give, and offered with the SPCM-NIR).

**Quantisation** (`lfviz/protocol.py`, «Quantised blobs»; `api.js decode`). A blob's descriptor may carry `q: {enc: lin
| sqrt, lo, hi, nan?}` with a stored `u1` or `u2`; both decoders return float arrays (lin `lo + v/top·(hi − lo)`, sqrt
`hi·(v/top)²`). A screen's or a recording's `quantize` map `{"<type>.<blob>[|<blob>…]": "u8" | "u16" | "u8sqrt" |
"u16sqrt"[":col" | ":all"]}` names what is packed; the registry refuses a quantisation the view does not declare safe
in its `QUANT_SAFE` (or `quantSafe`) object literal, or one coarser than declared there (the range suffixes rank
`:all` < none < `:col`); only drawn arrays are quantised, never measurables, events or checks (the registry refuses the
blobs of `end`, `check`, `event`, `error`, `notice`, `caption`, `state` and `live`: `registry.QUANT_TYPES_REFUSED`);
±inf is refused (NaN keeps its code); a range a few ulps wide is kept exact (`protocol.SHORT_MIN_ULPS`, 64 ulps); and
the largest error of each quantised blob is measured and written into the manifest (`quant`) or the index entry.
`:col` on a 1-D blob of more than one value is refused («send it with its columns»; step I-F: S26's flat time column had
silently taken one range up to 2500 K).
**An image** (EX3 F-L3; `headless.quantize_image`): a float array (H, W, 3), its values in their physical unit (an
irradiance per colour channel), quantised by `rgb6` (linear, from the image's least value) or `rgb6sqrt` (on a
square-root scale from 0, negative values clipped): 6 bits per value, one range for the whole image (its colours keep
their ratios), one code (0 … 63) per byte. One code per byte is stored because gzip compresses it better than four codes
packed into three bytes (measured: the toy's strips packed are 19–27 % larger, synthetic strip images of 64²–128²
15–56 % larger; the lenses design's word «packed» is withdrawn [error in earlier, wording]: its own budget measured one
code per byte, so its sizes stand). It is written as an ordinary quantised `u1` blob whose range the decoders already
read (`q.hi` = L + (H − L)·255/63, or H·(255/63)² on the square-root scale, so that the code v decodes to the 6-bit
level v/63; `q.bits: 6` says so to a reader; `protocol.py` and `api.js` unchanged); its largest error, at most half a
level (0.5/63 of the image's range), is measured into the manifest's `quant`. A view declares `rgb6` safe in its
`QUANT_SAFE`; there 8 or 16 bits (one range or the default) are finer and also safe, while `rgb6` where the view
declared `u8` is refused. The image's window in physical units is the world's, in the message's meta (the toy:
`window: [x0, x1, y0, y1]` in mm), so that the same bytes in another window are still the same blob for the pool, which
keeps an image several points share once (S36's planes before the lens, the same for every lens; the toy's four planes
before its lens: 8 images stored once for 16 frames). S36's ghost (1.8·10⁻³ of the image's light for the N-BK7
singlet) lies below one level of a 6-bit image: it is counted in the light, not seen (`../STATUS.md` V55).

**The view's contract, extended** (optional; old views keep working): `ctx.screen` (`live`, `recording`, `watch`,
`explore`, `lab`) and `ctx.ui`; `OVERLAYS` (an array literal of `{id, label, default}`, read by
`registry.view_declarations`) with `setOverlay(id, on)`; `setTraces(list)` (earlier points, each a decoded world drawn
up to its own time; a trace's `label` names only the values that differ from the point shown, with « · computed live»
and `live: true` for a live point, and the view keeps the label inside the canvas, clear of its other labels);
`setStory({worlds, w, fps})` (optional; Watch: called when the world shown changes, with the recording's decoded worlds,
the index of the one shown and the frames per played second: S03 keeps one scene box for the whole recording and draws
the earlier worlds' throws faded, integrator D8); `worldToPx` / `pxToWorld` (2-D views: where the lab's instruments are drawn); `anchors()`
(where the tape, the ruler and the protractor sit; with `worldToPx` required of a view whose Lab work uses a `ruler` or
a `protractor`, EX2 F8 (d)); `canvas.__layout` (the view's layout boxes, for the browser checks of captions, labels and
the phone layout; EX2 §1.3); tolerance of a frame without its dropped blobs (`drop.blobs: ["<type>.<blob>", …]`, a
`*` at the end of a blob name, drops blobs of any message type in `headless.Packer`). The view still computes no
physics.

**Readouts with an error and a reference** (EX2 F7, `explore.js measText`, `readoutText`). A measurable of the world's
header may declare `sigma` (another measurable: the run's own standard error at the cursor), `ref` (another
measurable: the reference the run computes) and `ref_label` (default «reference»): «S 2.864 ± 0.040 (law 2.828)». With
an error the value and the reference are written to the error's two digits, the unit once (the error rounded to two
significant digits first: «0.0996» → «0.10», «1234» → «1,200» with the value rounded to the same place; review R2-P's
nit, `explore.js pmText`, `errDecimals`); with a reference only both to 5 significant digits; a whole number without
a unit, an error or a reference is a count («6»); else 4 significant digits. **A measurable given as its logarithm**
(EX2b §7 F3-2): `"log10": true` declares that a measurable holds the base-10 logarithm of its quantity, so that a value
below the double's 10⁻³⁰⁸ is shown at all (u37's p-values without the i.i.d. assumption at a visibility of 1; EX2's
F11 did the same for the fit's p). Its readout is the power of ten, «10^−149.9» (`explore.js log10Text`: the
logarithm to the readout's 4 significant digits, 5 with a reference, in the language's decimal sign, without a
thousands separator: «10^−1523»; never a count; «—» before it exists or when the world sends null for p = 0). Such a
measurable is a pure number (no `unit`), has no `sigma`, and its `ref` is a log10 measurable too («10^−9.8836
(published 10^−8.2291)»); no other measurable takes a log10 one as its `sigma` or `ref` (`registry._check_measurables`,
which `registry.load` applies to a world's module-level `MEASURABLES`). «⤓ CSV of this point» heads its column
«log₁₀ …» and keeps the logarithms (a spreadsheet cannot hold 10⁻⁴⁰⁰). u37's `lp_iid`, `lp_binom`, `lp_binom_pub`,
`lp_binom_eps`, `lp_binom_eps_pub`, `lp_hoeff` and `lp_hoeff_pub` are log10. `site/atlas.py check_declarations` applies `registry._check_measurables` to every built header too, so a world that
builds its list per run (S03) is checked with its atlas. The step's list of instruments and the printed task sheet say
«on the log₁₀ scale: …» (`instrumentText`; the catalogue's instrument has `log10: true` when it reads a log10
measurable, `registry.screens_of`), unless the instrument's own label already names the logarithm (u37's «log₁₀ p, …»:
the scale is said once). A readout with a reference shows it, or «—» before it exists (`demo_screens.mjs`). At `ui: "standard"`
Explore offers «⤓ CSV of this point» (`pointCsv`): «t, s», then every declared measurable but those that serve as
another's `sigma` (they are its «σ …» column), one row per frame up to the time shown, built from the decoded point.
**A null with a reason** (step I-F): a frame's `meas_note: {id: T}` gives the reason of a null measurable (a meter's
«OL»): the Explore readout shows the note instead of «—», Lab work's «Measure» says «“{what}” gives no number here:
{why}» instead of «not reached yet», and `site/atlas.py unread` takes a noted null as what the bench shows, without
its `sigma` (an «OL» has no number and so no error; [error in earlier] until EX4's integration the builder still asked
for the sigma and failed such a step: S46's `lab.rlc` and `lab.ratio`, S24's, S25's and S27's «OL» rows; W46's
`atlas_noted_null` with its test `tests/test_atlas.py::test_a_noted_null_reads_without_its_sigma`). An
instrument with `sigma` whose error is an instrument's accuracy per reading (not the run's spread) says so in its
`error_note` («division 0.0001 V; error: the manual's accuracy …»).

**Lab work: a bench, not a test** (EX1 design §2.3; EX2 §1.4, F4–F6, F8, F9; the owner, 2026-11-18). The bench is
the world itself on a narrow topic: the set-ups the student chooses (the step's controls, on its atlas's grid), the
instruments with their divisions and errors, the moment of reading (the time cursor: a count stopped early, an orbit
read after one turn or ten), the processing (several formula columns of the same readings), the plot of any two columns
and any fit model at the level. Several ways lead through every bench, some to right results and some to wrong ones,
each for a computed reason; every way is inside the computed atlases, listed in the world's design with its computed
outcome and tested against the built atlas (`<world>/tests/test_<world>_screens.py`). **Nothing is hidden**: Lab
work's drawer is Explore's (every check with its value, reference, difference, tolerance and note; the events with
their texts and times; «Simplifications and assumptions»; «Physics of this world»; the passport), the set-up values are shown (S03's chute speed, u35's
glass), and the world's computed values for the bench are listed under «Computed for this bench». **[error in
earlier]** EX1's D10 (the events' times left out of Lab work's drawer) and the first EX2 design's concealment (a «glass
of unknown index», verdicts only, a seed of its own) are withdrawn. **The app judges nothing**: there is no «Check
against the law», no ✓/✗ about the student's data and no bound of k errors (EX1's D4 is withdrawn); the fit is a tool
that prints its output, and the students record and hand in their own measurements for the teacher to judge
(«он уже сам проверяет и говорит у кого правильно получилось, у кого неправильно»). «MODIFIED PHYSICS» stays on the
step card and in the top bar while a modified point is shown.

* `instruments: {id: {kind: ruler | protractor | stopwatch | readout | counter, label, unit, division, error?, sigma?,
  reads | manual, event?, error_note?}}`. A reading is `division × round(value / division)` with the declared `error`
  (by default half a division). **A reading and its error are written to the same decimals**: a declared error to the
  decimals of its division or of the error, whichever is finer («0.600 ± 0.005», «0.74 ± 0.10»); the run's own σ (a
  readout with `sigma`) to its two significant digits, the value to the same decimals («−0.035 ± 0.030», «1.000 ±
  0.015»; review R2-P F14: «−0,0349 ± 0,03» lost the error's second digit); a count «838 ± 29» (`lab.js readingText`).
  A formula over counts only (u34's N = n − 1) is written as a count («10», not «10.00»), and an exact formula result
  (no input with an error) that is zero up to the rounding of its inputs (|v| ≤ 10⁻¹² × its largest input) is 0
  (u37's 3 cos 2Δ − cos 6Δ at 45°, review R2-P F13). An `error` of 0 declares an exact set-up, with its reason in `error_note` (S03's «Height scale of the
  stand»: the stand sets the chute's height exactly at its marks; integrator D2): its reading is written to its
  division's decimals without «± 0» («0.20»), a column derived from it to four significant digits with their zeros
  («1.000», `lab.js sig4`), and the step's list of instruments and the task sheet give the reason in place of an error
  («division 0.01 m; exact: the stand sets the chute's height at its marks»; `lab.js instrumentText`, V52 (y)); the CSV
  keeps plain numbers and the error 0. **A counter** (EX2 F4) reads a measurable whose value in every frame is a whole
  number ≥ 0 or null (`site/atlas.py` fails the atlas otherwise); its division is 1 and its `error` is required:
  `"poisson"` (√N, one count for N = 0: «838 ± 29», «0 ± 1», its line «counts; error √N (a count of 0 has the error of
  one count)») or a number ≥ 0 (0: an exact count, «11»). **A readout with `sigma`** names the measurable of the run's
  own standard error at the cursor («0.707 ± 0.011»; u37's E of each setting pair) and declares no `error`; its
  division is then only the display precision. `reads` names a measurable of the world, read at the cursor («Nothing to
  measure yet: …» before it is reached), or `control:<param>` (or `control:<compound id>` of a step's own compound
  control), a set-up value: the shown point's own (its header's `params`, then its grid values, then the atlas's
  `fixed`), never the slider's (integrator D6); a counter or a readout with `sigma` reads a measurable. Only a
  `readout` without `sigma` reads a log10 measurable (F3-2; `registry._check_measurables`): it reads the logarithm, to
  its division with its declared error (an `error` of 0 with its `error_note` for a p-value computed from the counts),
  the reading is marked a logarithm (`lab.js withLog10`, from the shown point's header; the flag is the measurable's,
  an instrument does not declare it) and written as the power of ten, «10^−149.9», «10^(−1523.40 ± 0.05)» (`lab.js
  readingText`); the step's list of instruments says «on the log₁₀ scale: division 0.1; exact: …» (`instrumentText`),
  the plot's axes and its column choices name the column «log₁₀ p», the CSV heads it «log₁₀ p» and «σ log₁₀ p» with the
  logarithm and its error, and a formula column over it computes with the logarithm (a formula column is a number,
  written as such). The printed task sheet does not know the flag (`worksheet.js` lists the instruments from the
  catalogue; `../STATUS.md` V54 (v)), so u37 names such an instrument «log₁₀ p, …» and labels the columns over it «p, …»
  (the plot adds «log₁₀» itself; «log₁₀ p, …» as a column label read «log₁₀ log₁₀ p»). A step on an
  Explore screen's atlas (F9) cannot read `control:<compound id>` of the screen's compound control (`_check_lab` takes
  the compound ids from the steps' own controls; u37 reads Bob's angle b = Δ instead; `../STATUS.md` V53). `event` binds
  the instrument to an event of the point (its kind or name, as a stop rule matches it): it reads only once that event
  has happened by the frame shown (S03 part 3: `tape_grey` declares `event: "companion_landing"`, so the grey ball's
  tape reads only after the grey ball lands; review R-P F18). **Every instrument of a step reads on every point of its
  atlas** (`site/atlas.py` fails a point whose instrument, reading a measurable, has no value — or no `sigma` value,
  or not its `event` — in the point's last frame; review R2-F F5 (a)): «Measure» reads all the step's instruments at once (`lab.js readAll`) and refuses the whole row when one of
  them has nothing at the cursor, so an instrument that some set-ups cannot have (a circle has no periapsis, so no
  radial clock) belongs to a step whose points all have it (u34 keeps the radial clock and the radius scales in part 2,
  of eccentric orbits only; W34). A `manual` stopwatch starts with the launch and stops on the student's press, on the
  wall clock (`performance.now()`) whatever the playback does; while it runs, ▶ / ❚❚, a scrub of the time bar and ← /
  → are refused, and «slow» is refused for a step with one: it measures the reaction, as a hand-held one does (review
  R-P F5); its step declares no `speed`, not even 1 (the registry refuses any; review R2-F F5 (b)). «Measure» puts its reading into the step's stopwatch column when it was
  stopped for the shown launch; otherwise the cell stays empty («—», empty in the CSV, never 0), and the plot and the
  fit skip it (review R-W F6). The instruments drawn over the view (`ruler`, `protractor`) need the view's `anchors()`
  and `worldToPx` (a registry check since EX2, F8 (d); V52 (l)); readouts and counters need neither. **A declared
  error is a property of the bench the run then has**: S03's protractor (±0.5°) is set by hand at a mark and a real
  launcher stands within half a division of it, so parts 2 and 3 draw each set-up's real angle within ±0.5° (seeded by
  the seed and the set-up, `s03_projectile/viz.py real_angle`) and show it in the drawer («the launcher's real
  angle»); review R2-W F5: with the launcher exactly at its marks the error model did not describe the data (way 7's
  χ²/ν 0.006, now 0.35). Explore and Watch keep exact angles.
* `steps: [{id, title, goal, hint?, preset, fixed?, controls, frame_dt | fps, speed?, stop, seed?, quantize?, drop?,
  instruments, columns, plot, laws?, overlays?, readouts?}]`, or on an Explore screen's atlas `{id, title, goal, hint?,
  atlas: <screen id>, speed?, instruments, columns, plot, laws?, overlays?, readouts?}` (F9: its points are that
  screen's: it declares none of `registry.SHARED_FIELDS` (preset, fixed, controls, frame_dt, fps, stop, seed,
  quantize, drop), builds no atlas of its own, keeps its own table in the browser, and the screen's atlas carries its
  laws as `<step>/<law>` in the manifest's `references`, so the screen's key covers them; `lab_reference` is called with
  the lab step's id; u35's reflection bench is Explore «Boundary», u37's CHSH and local-world parts are its Explore).
  `overlays` and `readouts` are declared as an Explore screen's (F6 (b), `_check_step_view`), the view's defaults
  otherwise; a view draws in Lab work what it draws in Explore. `columns`: each exactly one of `{id, label, from:
  <instrument>}`, `{id, label, of: <column>, op: sqrt | square | sin2 | inverse | log}` (errors propagated as σ_f² =
  f′²σ² + ½f″²σ⁴, so sin 2θ at 45° keeps an error) and **a formula** `{id, label, expr}` over earlier columns (EX2 F5;
  `server/lfviz/expr.py` and `player/js/expr.js`, one grammar, neither using `eval` or `Function`; errors by
  hyper-dual numbers, exact first and second derivatives including the mixed ones, σ² = Σᵢ(∂ᵢf·σᵢ)² +
  ½ΣᵢΣⱼ(∂ᵢ∂ⱼf·σᵢσⱼ)² (the variance of the second-order expansion for independent normal inputs; for a product the
  exact variance; review R2-F F2, [error in earlier]: without the mixed terms x·y at x = y = 0 had σ 0), an input with
  σ = 0 adding nothing; `lfviz.expr.evaluate(text, {column: (v, σ)})` → `(value, sigma, t1, t2)`, t2 the whole
  second-order term). Digits and spaces are ASCII only in both parsers (review R2-F F8: Python's `\d` took other
  scripts' digits, which the browser refused). `abs` at 0 and `sqrt` at 0 have no derivative: an input with σ > 0
  there gives `error_undefined`. A column's id is not a name of
  the grammar (`expr.RESERVED`) or a property every JavaScript object has; a formula's undefined cell stays empty with
  its reason code (`sqrt_negative`, `division_by_zero`, `log_nonpositive`, `asin_domain`, `acos_domain`, `power`,
  `not_finite`, `missing`, `error_undefined`), said in «Measure»'s message. A step may offer several formula columns
  of the same readings, and the student plots whichever (u35's R three ways — from the two detectors, against the
  reference count N₀ with the block removed, and with the dark counts subtracted — with y_s and y_p from the first and
  the last, and R with the dead time corrected; u37's E from four counts and S from four E; u34's Δφ from a shift).
  `plot {x, y, fit, fits}`: the step's default plot (any two columns can be plotted) with fits `line0`, `line`,
  `quadratic` (its vertex with σ) and, at standard, `power`. The plot's ticks are multiples of a round step computed
  from their index (the zero tick exactly 0, at most 13), and the left margin fits the longest tick label (review
  R2-P F12: an accumulated step wrote the zero tick «2,78·10⁻¹⁷», cut off at the left). `laws: [{x, y, model, quantity, label, unit, reference}, …]` are data, optional
  (F6 (d), `registry._check_laws`; integrator D4): `x` and `y` two columns of the step, `model` one of its plot's fits,
  `quantity` one the model gives (`registry.LAW_MODELS`: slope ← `line0` or `line`, intercept ← `line`, vertex ←
  `quadratic`, exponent ← `power`), `label` a `T` naming the quantity, `unit` a `T` or a plain symbol, `reference` an id
  unique in the step; the former single `law` is refused, and the step's plot need not be one of its laws. Each law's
  value is computed **by the world** when the atlas is built (`Simulation.lab_reference(step, fixed, values,
  reference) -> {value, unit, label, how, kind: "closed form" | "engine"}`) and stored in the manifest's `references`;
  `lab.js computedFor` lists them in the drawer under «Computed for this bench», with the quantity, the columns and the
  formula or the engine's method («slope of L against √h: 0.6774 m^½; …»), never beside the student's fit.
* **The fit's output** (F6 (c), F11; `fit.js`, `lab.js fitLines`). The algorithms are EX1's: York's line (York et al.
  2004, eqs. (13), with errors in both x and y) for `line0`, `line` and `power` (on the logs), the effective variance
  (three re-weightings, a stated approximation) for `quadratic`, both refusing a singular design (`fit.singular`),
  mirroring `lfphys.tools.stats.linear_fit` step by step (shared fixture `player/js/tests/fixtures/fit_cases.json`,
  Pearson–York included, to 1e-12; review R-E F5, F8; integrator D3). It prints, for the model the student chose, the
  parameters with the σ from the declared errors; at `standard` a second line «χ² = …, dof = …, χ²/dof = …, p = …,
  Birge ratio √(χ²/dof) = …» (in Russian with ν, §7) and, when χ²/dof > 1, a third with the σ scaled by the Birge
  ratio when that changes a written digit (a ratio of 1.0008 does not; review R2-P's nit), for the student to decide which to report (**[error in earlier]** EX1 scaled them silently); without declared
  errors it says that the σ come from the scatter of the points; at school the parameters with their errors only. The
  p of χ² comes from `chi2Sf` in logarithms (the regularised upper incomplete gamma by its continued fraction; fixture
  `fixtures/chi2_sf.json`, 269 cases to χ² = 10⁶ against mpmath) and is printed from ln p, never «p = 0» («p =
  3.05·10⁻²¹⁷¹³⁴» for χ² = 10⁶ on 7 degrees of freedom; u34's way 2 prints 6.36·10⁻¹⁰⁶³⁹⁰). One row per set-up:
  «Measure» on a set-up already in the table replaces its row and says so (the bench repeats exactly, so a repeat is
  not a new independent point; integrator D5). A point's reply is applied only when it is still the one asked for, and
  «Measure» is refused while the slider's set-up is not the one shown (loading, refused or failed; integrator D6).
  «Measure» (with the stopwatch and the message) sits directly under the step's controls, so that a set-up and its
  measurement are on a 1280×800 screen together (review R2-P F11); the list of instruments follows. Every row shows its
  **set-up**: the step's controls that no instrument reads (u35's glass and side, polarisation, analyser; u37's pairs,
  Δ, τ, law and source; S03's air), each a column of the table, of its CSV and of the task sheet's blank table, with
  the control's label and unit and the value as the control names it (review R2-P F7: «nothing hidden», the students
  hand in their own records, and two rows of s and p light at 30° looked the same). **The student chooses the rows of
  the plot and the fit**: a filter per set-up control whose rows differ («Rows in the plot and the fit: Polarisation
  s») and a tick per row «in the fit»; a row filtered out is not drawn, an unticked one is drawn hollow and not fitted,
  and the fit's box says «The plot and the fit use k of n rows …». Nothing is removed from the table or the CSV. The
  table is kept per step in the browser (`localStorage`, a convenience) with its atlas's key, dropped with a message
  when the atlas is rebuilt; when the browser refuses its storage (blocked site data, a sandboxed frame: reading
  `localStorage` throws), Lab work opens with a storage that keeps nothing (`lab.js browserStorage`; review R2-P F4:
  the screen did not open). The table is exported as CSV with the errors. **A CSV made in the browser** (Lab work's
  table and Explore's «⤓ CSV of this point») is written for a spreadsheet of the viewer's language: «;» between the
  fields and the decimal comma in Russian (Excel and LibreOffice in a Russian locale), «,» and «.» in English; it
  starts with the UTF-8 byte order mark, without which Excel reads it in the system's 8-bit code page and the headers'
  «σ», «²» and Cyrillic come out garbled (review R2-P F18; `explore.js csvFormat`, `lab.js csvHref`; reasoned, not yet
  opened in Excel). The table, its CSV, the plot and the fit are conveniences, as a spreadsheet and a fitting program
  are in any laboratory.
* **The task sheet** (F8, `registry._check_task_sheet`, `_check_task_variants`, `_check_basis`; `player/js/worksheet.js`,
  `worksheet.html`): `worksheet: {frp | basis, goal: T, bench: [T], procedure: [T], record: [T], record_rows?,
  variants?}`: data, not a document. At school `frp: [{name, programme, …}]` names the programme's lab (each entry's
  `programme` a `T`: the programme's name to print, never its raw id; the lab's name quoted verbatim in Russian, its
  translation marked once in another language); at `standard` `basis: [{text: T, source, quote?, quote_lang?}]` (the
  course or the manual the bench follows, its words quoted verbatim in their language and marked as a quotation) is
  required and `frp` refused. `bench` says what the bench is and what can be set on it, `procedure` one suggested
  procedure (one of several ways), `record` what to record and hand in, `record_rows` the blank rows per part (1–40,
  default 10). The registry refuses EX1's `questions`, `teacher`, `equipment` and the first EX2 form's `grading`: no
  questions, answers, teacher's pages or grading. **The teacher changes the task**, on the static site too:
  `variants: [{id, label: T, grade?, steps?, values?: {<step>: {<control id>: value}}, text?: {goal?: T, procedure?:
  [T], record?: [T]}}]` are tasks computed in the atlases (each value on its control's grid; `grade` 1–12 required at
  school only): `&variant=<id>` on `run.html` (Lab work) preselects the steps' controls (nothing is locked: the bench
  stays whole) and on `worksheet.html` prints that variant's sheet with its own texts and the set-up it preselects
  (S03's grade-7 variant: part 1, L against h; u34's four orbit families; u35's glasses and analyser; u37's pairs,
  sources and devices). `worksheet.html?demo=<world>[&variant=<id>][&computed=1]` (`/worksheet?demo=…`) prints in the
  viewer's language: the head («Name», «Class» or group, «Date»), the programme's lab or the basis with its quotations,
  the goal, the bench, the procedure, the record list and a free field «Task from the teacher:»; then one sheet per
  part with its goal, its instruments (as the step card writes them, `instrumentText`), its formula columns, the
  variant's set-up, a blank table (the set-up's columns first; in its own scrolling box on a screen) and a plot frame
  without a fitted curve (which line to draw is the student's choice), and «Notes» lines. Printed, the table stands
  beside its plot frame when it fits its half of the page with its headers broken between words, else full width
  above the plot frame; only a table wider than the page breaks its headers anywhere; a part still too long gets a
  lower plot frame (to 24 mm), then lower rows (to 4.4 mm), then closer «Notes» lines (to 5 mm) (review R2-P F1: u34's
  part 2 ran over its plot frame and off the page). A variant's heading is «Variant: <label>» (its raw id only in the
  tools' select) and its set-up is written as Lab work's controls write it (review R2-P F6: «Air resistance false»).
  The goal, the procedure, the record list and the free field are editable before printing (contenteditable;
  «Restore the original»); the edits are kept in this browser under `lfviz.sheet.<world>.<variant>.<language>` (an
  edit is a text in the language it was typed in; a convenience; nothing is sent anywhere). `&computed=1` adds
  «Computed for this bench» on a page of its own: the same values the drawer shows to everyone, from the atlases with the key the server expects (the published site's only when a step has none here).
  The teacher gets nothing else: the bench is open and judging is the teacher's. **[error in earlier]** EX1's
  questions, answers, «For the teacher» (`&teacher=1`) and its verdict are withdrawn, and S03's transition path
  (`registry.EX1_WORKSHEETS`, `_check_ex1_worksheet`, `_check_variants`, the `ex1` branch of `worksheet.js` and of
  `lab.js variantOf`) was removed on 2026-11-19, after S03 became a task sheet. Every printed page is one sheet, a fixed
  A4 page box with the attribution line at its foot; no part is split and no page carries a single line. Every sheet
  is laid out as it prints in a hidden copy (`worksheet.js PRINT_RULES`, the print's own rules, 186 mm wide): a sheet
  still longer than its page says so on the screen above it («This page is longer than an A4 sheet by N mm …»), and
  the teacher's task goes to a sheet of its own when the first sheet does not hold it (review R2-P F5: lines 9–14 of a
  long task were lost unseen). Printed, the fields' labels run in («Goal: …») and the basis is in 8.5 pt; on a screen
  each label is on a line of its own (review R2-P F16); the focus outline does not print. The texts of
  `STEPS` and `WORKSHEET` and their translations are Site Materials under CC BY-NC-SA 4.0 (`../LICENSE.md` §1 item 8,
  §9): a world with them carries the three-line comment of the licence response (`s03_projectile/viz.py`, above
  `STEPS = [`), and every printed page carries the attribution line.

**Compute live** (`lfviz/atlas_live.py`; §3's `POST /api/atlas/…/point`). On a server the sliders also move between
the detents: a value within a tenth of the local step of a detent (the gap from the nearest detent to its neighbour on
that side) snaps to it, any other is computed live when released and drawn when it arrives. It is labelled «computed
live» on its trace (inside the canvas) and in its own passport: the point's key, the code that computed it and the
time with its zone (`X-LF-Key`, `X-LF-Code`, `X-LF-Made`), and whether it was computed now, taken from the server's
cache, or is the atlas's own on-grid point (integrator D13). A value outside a control's span is refused (400). The
point's key follows the code on disk (`registry.code_hash_current`, by the code files' sizes and times) and covers
`atlas_live.py` itself (`atlas_live.live_hash`); the point's process hashes the code before and after it computes, and
a point computed while the code changed is neither cached nor served (503: try again; review R-F F1, F11). Its header
is a delta naming its base (`$base`): the player merges it only when that is the manifest's `base.sha256`, and
otherwise posts the same request with `full_header: true` and gets the same point (the same key) with a whole header.
The point runs in a separate process with its own memory limit (`LFVIZ_POINT_MEM_GB`, by default half a worker's
budget, at least 512 MB; `oom_score_adj` 1000, `nice` 10) and CPU-time limit, the atlas's own since step I-F:
`atlas_live.CPU_FACTOR` (3) × the CPU per computed point its local build measured (the index's `cpu_s`/`points`), within
`LFVIZ_POINT_TIMEOUT_S` (120 s: the floor, and the limit without a local build) … `LFVIZ_POINT_TIMEOUT_MAX_S` (1800 s),
the wall limit 1.5 × that + 10 s (measured 2026-12-05: S36's strip 356 s, its eye 131 s, u45's «Soft switching»
702 s, r14's «Gap and wire» 1689 s); one at a
time per server, four waiting, then 429 (in the viewer's language). Cache: `runs/atlas-live/<world>/<atlas>/<key16>.lfpt.gz`,
removed with the runs' period and capped at `LFVIZ_POINT_CACHE_MB` (512 MB; the oldest files go first); a killed
process's leftovers older than 10 minutes are removed, and `point.log` holds the last point's log only. An on-grid
value is served from the local atlas when its key is current; when the screen uses the published site's atlas (below),
an on-grid value comes from the site's files, and the server computes only the off-grid ones. The site never posts:
there the sliders take grid values only.

**Atlases on a server** (integrator D11). A screen uses an atlas only with the key the server would build now
(`GET /api/recordings` → `expected`, from the code on that server): the local one when its key is current, else, when
the public site is published, the site's of the same world version and the same key (its files read from
`<site>recordings/<world>/`); otherwise the screen is greyed with «Not built here: run site/record.py --world <id>».
A stale local atlas is not opened. Watch plays the local recording, else the published site's of the same version.
The task sheet takes the computed values (the laws' references) from the same atlases. The site is asked only when a screen (or a task sheet's
step) has nothing current here, and through its `api/recordings.json` (every world's index), so a world not yet
published there logs no 404 (`demo.js`, `worksheet.js`). So a browser test needs recordings and atlases built by
the code under test (`site/fixtures.py`, below); `site/check.py` fails when the site's `expected` is missing or differs
from the registry's keys.

**Budgets** (`sitelib.BUDGET`, gzip, decimal; design §1.8): a point 150 kB target / 400 kB limit; an atlas 6 / 12 MB;
a world, recordings and atlases together, 12 / 25 MB; the site 600 / 900 MB. `site/atlas.py` and `site/check.py` fail
over a limit and warn over a target (`sitelib.ACCEPTED` names the accepted ones with their reasons). Measured on
2026-11-17 (local build, Docker, CPU, the pinned image): S03 Explore 940 points, 10 refused, 5.85 MB (largest point
12.9 kB; 11 s of CPU), labs 39, 46 and 89 kB, Watch `independence` 0.03 MB and `air` 0.02 MB, its world 6.11 MB; u32
Explore 48 points, 5.50 MB (largest point 132.7 kB; 93 s of CPU), Watch `story` 0.60 MB (`young`, `eraser`,
`aharonov_bohm` 0.73, 0.64, 0.67 MB), its world 8.15 MB. Measured on 2026-11-19 by EX2's world steps (after the
pool; the design's notes after the implementation have every atlas): u34 5.91 MB (Explore 35 points 2.74 MB, largest
point 120 kB; labs 0.65 and 1.67 MB; no shared blob to pool), u35 9.39 MB (Explore «Boundary» 456 points 3.55 MB,
«Coatings» 1.15 MB, «Polarisation» 1.12 MB, labs 0.03, 0.74 and 2.23 MB, recordings 0.57 MB), u37 9.45 MB (Explore
156 points 3.49 MB, labs 1.70 and 3.00 MB, recordings 1.26 MB; rebuilt on 2026-11-19 with one random stream per
set-up, integrator I-S: labs 1.68 and 3.32 MB, the world 9.75 MB; u32 then 7.71 MB, Explore 5.09 MB), S03 7.09 MB
(Explore 940 points 6.63 MB, over the 6 MB
target and accepted in `sitelib.ACCEPTED`: the drawer's values are check messages in every point, about 1.05 MB of
them). After the review R2 (a private build of 2026-11-19, X-W35): u35 11.17 MB with the glass blocks and the
reference count (Explore «Boundary» 4.48 MB, largest point 11.0 kB; «Coatings» 1.28, «Polarisation» 1.34 MB; labs
0.03, 0.79 and 2.66 MB; recordings 0.60 MB); the other worlds change slightly (one more frame after an event stop, u37's
slots in time, S03's real angles) and are measured again by the integrator's rebuild. Measured on 2026-11-27 by EX2b's
world steps (private builds; the design's notes after the implementation have every atlas): u34 11.92 MB (design
12.0: «Spinning hole» 1.96 MB, 62 points at fps 4; «Inspiral» 1.87 MB, 18 points at fps 6 with the windowed trail;
«Frame dragging» 1.46 MB at fps 1.2; «The inspiral» 0.57 MB at fps 2; every point under 150 kB; the first build, at the
design's frame rates with the whole trail, was 14.8 MB), u35 11.87 MB (design 12.4: «Beam shifts» 0.47 MB, 80 points
of 5.8 kB with the pool, after its approximations moved into the header), u37 11.55 MB (design 10.9: part 5's
`lab.loophole_free` 1.24 MB for 72 points; part 4 +0.33 MB from its new p-value measurables and heralding rows); all
three under the 12 MB target, nothing accepted. Measured on 2026-12-04/05 by EX3's world steps (private builds,
Docker, CPU, the host shared; the totals as step I's full rebuild of 2026-12-05 measured them; the designs' notes after the implementation have every atlas against the designs'
estimates): **S36** 7.28 MB after the reviews' rebuild of 2026-12-06 (8.05 MB on 2026-12-05; design 10.2: Watch `flash` 0.19 MB, 600 frames, 0.32 kB a frame; Explore «Lens and
screen» 108 points 4.53 MB, largest point 139.9 kB, 12 816 s of CPU (about 92 s a point alone); «The eye» 30 points × 12 accommodations 1.60 MB, largest 126.8 kB (on
2026-12-05 1.75 MB with two points over the 150 kB target, 160 and 158 kB, accepted in `sitelib.ACCEPTED` as
`("s36_lenses", "atlas:eye")`; the review's PSF fixes removed them); `lab.far` 12 points 0.16 MB;
`lab.glasses` 16 points × 5 lenses 0.80 MB, largest 79.1 kB; 0 refused; about 1.5 h of wall time on six cores);
**S26** 3.16 MB on 2026-12-06 (3.11 MB on 2026-12-05; design 3.0: `warmup` 0.05 MB, 240 frames; `drift` 0.02 MB, 60 frames; Explore 40 points 1.01 MB,
largest 33.4 kB; part 1 `lab.iu` 576 points, 552 built and 24 refused (OL), 1.81 MB, largest 6.4 kB, 2.4 s of CPU a
point; part 2 6 points 0.03 MB; part 3 5 points 0.18 MB; without the design's `field`, about 1.5 MB); **S32** 4.73 MB on 2026-12-06 (4.70 MB on 2026-12-05;
design 2.1: three Watch recordings of 150 frames, 39–52 kB, 0.26–0.35 kB a frame; Explore «Filter» 90 points, 54
distinct circuits, 1.15 MB, largest 46.3 kB; Lab part 1 24 points 0.36 MB; part 2 72 points 3.06 MB, largest 44.8 kB:
250 frames a point, every frame's currents to ten digits for the schematic's Kirchhoff check where nanoamperes meet
microamperes; about 48 min of CPU, dominated by the 1N4007's evaluation); **u45** 2.65 MB on 2026-12-06 (2.63 MB on 2026-12-05; design 8.4: Watch
«converter» 0.08 MB, 200 frames, 0.40 kB a frame; «Transformer» 52 points and 20 refused 0.72 MB, largest 15.7 kB;
«Inverter» 8 points 0.44 MB, largest 55.6 kB, 3 124 s of CPU with leg A's commutation at device level (review EX3-circuits U4); «Soft switching» 20 points and 1 refused (the bridge without L_r at full load, review EX3-circuits U1) 1.30 MB, largest 67.2 kB, 35 846 s of CPU (about 30 min a point with the clamped bench and both transitions of each leg); Lab
part 1 4 points 0.10 MB; about 2.4 h of CPU on 2026-12-05, about 11 h on 2026-12-06 after the review's clamped bench
(«Soft switching» ~30 min a point), each atlas's points in processes of their own); **u46** 0.73 MB (design 0.6: Watch «story» 0.10 MB, 320 frames; Explore 54 points × 31 moments
0.61 MB, largest 16.9 kB; Lab part 2 10 points 0.02 MB); **r14** 0.44 MB (design 3–5 MB as recordings only: Watch
`field` 0.19 MB, 160 frames, 1.18 kB a frame; «Light-second circuit» 8 points × 105 times 96 kB; «Gap and wire» 9
points 133 kB; «Lenz's cables» 2 points 23 kB; 0 refused; about 2.1 h of one core on 2026-12-05, about 5.9 h of CPU on 2026-12-06 (the line's corners kept, review EX3-lines E1: «Light-second circuit» 7 906 s, «Gap and wire» 13 292 s), the 0.5 mm wires ~15 min a point).
All six under the 12 MB target. Measured on 2026-12-09/10 by EX4's world steps (private builds, Docker, CPU, the host
shared; the design's §6 estimates in brackets, the worlds' notes for I4 have every atlas): **S46** 12.2 MB (design 12.0:
Watch `free`, `iron` 0.04 MB, 300 frames each, `transformer` 0.05 MB, 162 frames; Explore «Free oscillations» 72
points 3.34 MB, largest 52.6 kB; «Resonance» 48 points 4.32 MB, largest 131.1 kB; «Transformer» 120 points 1.61 MB;
Lab part 1 40 points 1.63 MB; part 2 28 points 0.50 MB; part 3 96 points 0.48 MB; part 4 24 points 0.14 MB; 0
refused; build #10, the largest points as measured on build #8; about 1.8 h of CPU, 31 min of wall at `--jobs 4` on
build #7), 0.2 MB over the 12 MB target; with «Power line» (2026-12-13, W46c's build #5, `site/check.py`'s count:
the decimal sum of the recordings' and atlases' files) **12.51 MB** (design 0.25 MB for the screen: «Power line» 24
points, 5 refused, 0.35 MB, largest point 23.3 kB, 663 s of CPU; the other screens as above within 0.01 MB, the
recordings 0.13 MB; 1.91 h of CPU, 33 min of wall at `--jobs 4`), 0.51 MB over the 12 MB target (a warning, far under
the 25 MB limit; the recorder's thinning reports «world over 12 MB» and leaves the recordings as they are: their
frames are not what makes it large; `../STATUS.md` V56 (r)); **S24** 4.57 MB (design 3:
Explore 2.07 MB, part 1 1.36 MB, part 2 0.81 MB, part 3 0.17 MB, recordings 0.16 MB; refused: Explore 1 and part 1 4,
the 10 Ω PR02 on 6 V; 294 s of CPU); **S25** 3.18 MB (design 1.5: Watch `story` 0.07 MB, 270 frames; Explore
«Connections» 675 points, 396 built, 0.92 MB, largest 2.7 kB; part 1 `lab.series` 54 points 0.14 MB; part 2
`lab.parallel` 162 points 0.45 MB; part 3 `lab.mixed` 540 points 1.60 MB, largest 3.3 kB; 658 s of CPU, 188 s of wall
at `--jobs 4`); **S27** 1.88 MB (design 1.7: `story` 0.12 MB, 714 frames; Explore 112 points 1.01 MB, largest point
14.6 kB; `lab.ui` 84 points 0.69 MB; `lab.short` 6 points 0.06 MB; 0 refused; 154 s of CPU). S24, S25 and S27 under
the 12 MB target. The toys: s96 8 points 250 kB (scope samples as float64), s97 Explore 4 points 25 kB
and `lab.fine` 2 points 13 kB. A live point of S36 takes 116 s of CPU on average at the atlas's 1152 rays (up to about
250 s), at or above the former fixed limit of 120 s; the limit is now the atlas's own («Compute live», above).
Measured on 2026-12-15 by RB1's processing step P-W (the rebuild after review R-W, a private build, Docker, CPU,
i9-9900K cores 0–3, --jobs 4, the default point in the pool): **r01** 2.79 MB (design 7.5: recordings 0.90, 0.82, 0.84
MB; atlases 0.10, 0.02, 0.10 MB), 6.57 h of CPU, 2.39 h of wall (the design ~1.2 h; step W's first build, with the
default point before the pool, 2.9 h; «Switch time» 76 min, bound by its σz = 10λ points); on CI (the push run of 2026-12-16) r01's record step took 124 min of the job's 340.
Measured on 2026-12-21 by the processing of review R-W3 (a private build in CI's parts,
Docker, CPU, 12 hardware threads of an 8-core host, 11 point processes and the recordings' one): **r03** 4.37 MB (recordings 0.71, 1.83 MB; atlases 0.39, 0.32, 0.38, 0.75 MB), 25.3 h summed over the processes, 2.34 h
of wall (the parts: recordings 2.06 h, the atlases 2.15–2.34 h, «Slit width» one point at a time the last).
Measured on 2026-12-20 by AB4-a's processing step PA2 (its rebuild after review R-AB4a-OSC-S04; a private build,
Docker, CPU): **S04** 4.21 MB (design 0.80: Watch `turns` 0.085 MB, 580 frames; `wood` 0.087; `cut` 0.076, 840
frames; Explore «Conical pendulum» 18 points 1.44 MB, largest 82.5 kB; «Cut the thread» 16 points 0.18 MB; Lab part 1
48 points 2.35 MB, largest 104.2 kB; 0 refused; 94 s of CPU on one core of a quiet host, 181 s on a loaded one).
Measured on 2026-12-20 by AB4-a's processing steps PA1 and PA3 (their rebuilds after reviews R-a and R-S12; private
builds, Docker, CPU, `--jobs 2`): **S11** 3.58 MB (3 582 077 B; 2 recordings and 4 atlases, 172 points, 0 refused;
1 min 57 s of wall); **S12** 4.89 MB (4 890 355 B; Watch `decay` 94 kB, `amplitudes` 66 kB, `resonance` 77 kB;
Explore «Pendulum» 48 points 2.01 MB, «Spring» 14 + 4 refused 0.65 MB, «Resonance» 10 + 4 refused, 41 frequencies
each, 0.48 MB; Lab parts 0.54, 0.60, 0.37 MB; largest point 48.8 kB; about 1 055 s of CPU, 593 s of wall on a host
shared with R03's build).

**Making them.** `site/record.py --world <id>` (or `--stale`, `--all`) records a world's recordings, then builds its
atlases; `site/atlas.py --world <id> [--atlas <id>]` builds only the atlases. Locally as in §9 (Docker, CPU,
`--memory`); in CI the `record` job's matrix entry per world makes both, cached by the world key, which covers the
recordings' and the atlases' keys (`.github/workflows/pages.yml`). A world of `site/plan.py`'s `SPLIT` (r01, r03, r14,
u45: whole, their jobs took 127–156 minutes on CI and r03's would take ~290–320, against 340 and with no room for a
runner twice as slow, STATUS V55; STATUS V57 (g)) is recorded in parts instead, one matrix entry for its
recordings (`site/part.py --part recordings`, as `site/record.py --no-atlases`) and one per atlas (`site/part.py --part
<atlas>`, as `site/atlas.py --atlas` under the whole job's memory budget), each cached by the world key and
`site/part.py`'s hash (`plan.part_key`); the build job merges them with `site/merge.py` into what one job of the whole
world makes, but for `made` and `cpu_s`, and refuses a missing, doubled, stale or changed part and a world over its
target (`site/README.md`, «Split worlds»). `site/build.py` copies the atlases under
`recordings/<world>/atlas/`; `site/check.py` checks every manifest against its files (size, sha256), the base, the keys,
the budgets and the checks. `site/atlas.py --jobs N` and `site/record.py --jobs N` (step I-F) compute an atlas's points
in N spawned processes and pack them in the grid's order: the same bytes (tested on the four toys and in
`test_points_in_several_processes_are_the_same_bytes`); the default point, whose header is the base, is one of the
pool's points, submitted first (review R-W, W-3: alone before the pool it had cost r01's «Switch time» 24 of its 86
minutes, and every two-point atlas ran its points one after the other; the same bytes on the four toys and S24's four
atlases, 918 files); the workers have `oom_score_adj` 1000, and a point whose worker
dies is computed in the parent. CI's record job runs `--jobs 4` with a 340 min timeout, a part's job too (u45's and
r14's atlases take hours of one core); the viz-tests shard «s2 s3» (240 min) holds the EX3 school worlds; the build job's screens run on
s98, u96, s97 and s96 (`site/fixtures.py`'s default list; 90 min).

**Tests.** Engine: `lfphys/tests/test_mechanics_projectile.py`, `test_mechanics_air.py`, `test_stats_fit.py` (York's
line against York et al. 2004 and Pearson–York, the minimum of S, NIST StRD, Monte Carlo coverage),
`test_stats_coherence.py` (u32's |γ₁₂| bootstrap against the scatter of Monte Carlo histograms), `test_layers.py` (a
dataset of a module, `core.data:air`, is its own entry), `test_codes.py` (the refusals' machine codes `mechanics.*`,
`fit.*`). Framework: `tests/test_headless.py`, `test_atlas.py` (on the toy world `tests/site_worlds/s98_atlas_toy`: its
committed fixture in `tests/site_worlds/recordings/`, remade by `tests/site_worlds/make_fixture.py`, is compared byte
for byte with a fresh build, and `site/fixtures.py` builds everything present with the expected keys; since the
review R2 also `u96_lab_toy`'s atlases, the shared-atlas path (R2-F F6), and a build whose code changes during it,
refused (R2-F F1)), `test_protocol_quant.py` (shared fixtures `tests/site_worlds/quant/`), `test_atlas_live.py`,
`test_code_hash.py`, `test_site_registry.py`, `test_site_build.py`, `test_expr.py` (the formula columns against the
shared fixture `player/js/tests/fixtures/expr_cases.json`, made by `make_expr_cases.py`: 75 cases against mpmath and
50 refused formulas, both parsers to 1e-12; the error against a Monte Carlo, `test_the_error_against_monte_carlo`).
EX2's framework is tested on the toy worlds `tests/site_worlds/s98_atlas_toy` (school: a compound control,
`fps`, a counted stop, `drop.blobs`, a pooled header blob, a counter, a readout with σ, formula columns, a task sheet
with `frp` and a grade-7 variant) and `u96_lab_toy` (university: a law parameter, `default_speed`, `units.t_show`, a
step on the Explore atlas, a basis and a variant); the pool also through `tests/site_worlds/quant/pool_point.*`
(`make_fixture.write_pool_case`). Engine for EX2: `test_polarization.py`, `test_materials.py`, `test_interfaces.py`
(the p field, the group delay), `test_qubits_povm.py`, `test_photodetector.py`, `test_bell_stats.py`,
`test_local_hidden.py`, `test_orbit_stream.py` (the proper time to r = 0), `test_mechanics_air.py`,
`test_mechanics_projectile.py`, `test_magnus.py`, `test_earth_frame.py`; for EX2b `test_kerr_orbits.py`,
`test_kerr_orbit_stream.py`, `test_inspiral.py`, `test_peters_mathews.py`, `test_beam_reflection.py`,
`test_materials.py`, `test_photodetector.py`, `test_bell_stats.py`, `test_bell_pulsed.py`, `test_bell_pvalues.py`,
and the framework's `tests/test_registry_measurables.py` and `player/js/tests/explore.test.mjs` (F3). Worlds: `s03_projectile/tests/test_s03_physics.py`
(every law's reference against the engine, each force against E03's references) and `test_s03_screens.py`,
`u32_double_slit/tests/test_u32_screens.py`, `u34_orbits/tests/test_u34_screens.py`,
`u35_optics_bench/tests/test_u35_screens.py` (with `tests/u35_lab.py`, Lab work's readings in Python),
`u37_bell_test/tests/test_u37_screens.py` (and EX2b's `u34_orbits/tests/test_u34_ex2b.py`,
`u35_optics_bench/tests/test_u35_beams.py`, `u37_bell_test/tests/test_u37_loophole_free.py`, whose stochastic ways
also run on seeds 2–4): every grid point of every atlas builds with all checks ✓ and stops by its
rule, every computed value of a bench against an independent computation, **every way of the bench against the built
atlas** (a way that stops failing, or starts, is a failed test), the Watch captions' numbers against the recording.
Player (Node, `node --test player/js/tests/*.test.mjs`, also in CI): `quant`, `fit` (the shared fixture
`fixtures/fit_cases.json` made by `fixtures/make_fit_cases.py`, and the p of χ², `fixtures/chi2_sf.json` made by
`make_chi2_sf.py` against mpmath), `expr`, `watch` (the time label), `atlas` (the pool), `lab`, `captions`, `record`,
`i18n`, `decode`; the instrument model is tested on hand-computed cases (there is no Python one). Browser (EN and RU,
1280 and 390 px, a private server, never port 8479):
the committed toy fixture's keys are not current once any code changes, so a server's player greys its screens (D11);
`site/fixtures.py --out DIR [--world …]` builds what a browser test needs now (by default the toy world's recordings
and atlases) into a folder served with `LFVIZ_RECORDINGS=DIR`. `tests/browser/demo_screens.mjs <port> [sizes] [world]`
for the toys, S03, u32, u34, u35 and u37 (with the recordings and atlases built by the code under test; CI's `build`
job runs it for both toys, `s98_atlas_toy` and `u96_lab_toy`, in EN and RU): every EX2 check on every Explore screen
and lab step, read from their declarations (the time label against the frames in Watch, Explore and Lab work; the
drawer of Lab work as Explore's; no verdict and the fit's output; every variant from the address; the task sheet
printed, edited and restored, one A4 page each; on every screen a tap at a detent's place chooses that detent, no two
detent labels overlap and every value of a select lies inside its box: integrator I-P, 2026-11-19). Since the review
R2-P (F8: the script passed on every finding of that review) also: every Explore screen gets the full site and
server blocks (not only the first); on a server the arrows go to the next detent; a late «Another sample» reply is not
shown; «More recordings»: a slow earlier choice is not played and a 503 is said; Lab work opens with a throwing
`localStorage`; each row's set-up in the table and the CSV; the CSV's byte order mark, separator and decimal sign; the
rows of the fit chosen by a set-up filter and a tick; a value and its error to the same decimals; at 1280×800 a step's
controls and «Measure» on the screen together; every element of a printed sheet inside its page box (not only its
height); a 14-line teacher's task printed whole; the edits seen in the print (not in `innerText`, which includes
clipped text); a variant's set-up text read; on a phone each sheet field's label on its own line; no raw value or
placeholder on any screen, no English word in Russian, and every select or toggle value as its control names it.
Each EX2 world's own
`<world>/tests/<world>_screens.mjs` from its view's `canvas.__layout` (captions clear
of what they describe; at 390 px the view, the step's control and «Measure» on screen together; no horizontal scroll;
no text out of its box; u34's Watch on a phone: the plot a caption talks about above the sticky time bar, review R2-P
F17), `u32_double_slit/tests/u32_screens.mjs` (what is u32's own: the readout line, the folded panels,
«▶ Compute live» from Explore, the explanations never over the pictures and the phone's map height, also at 1024 px and
in the full player: V52 (b), (c); the screens switched back and forth without a console error),
`s03_projectile/tests/s03_screens.mjs` (S03's Explore: «h = … m» clear of the
launcher at every computed point, the drag on its own scale and the legend saying so: V52 (e), (f); from the view's
`canvas.__layout`), `start_page.mjs` (the cards' screen buttons, each enabled one clicked) and
`site_smoke.mjs` (every screen used and the task sheet on the built site).
EX3: engine `test_rays.py`, `test_ray_optics.py`, `test_imaging.py`, `test_pupil_psf.py`, `test_surface_scatter.py`,
`test_eye.py`, `test_glasses.py`, `test_materials.py`, `external/test_ext_rays_optiland.py` (Optiland 0.6.3, MIT, in
the image `lfphys-ext`), `test_circuits.py`, `test_circuits_ac.py`, `test_circuit_devices.py`, `test_data_electric.py`,
`test_instruments_electric.py`, `test_free_electrons.py`, `test_tline.py`, `test_fdtd_lumped.py`, `test_thin_wires.py`.
Framework F-L: `tests/test_axis_screens.py` (on `tests/site_worlds/s97_axis_toy`: the registry's refusals of an axis
screen, the catalogue's and the atlases' forms, `run_spec` on the world's positions and its failures, a ✗ at one
position, the toy's atlases with the axis and the pool, every frame read by the instruments, the view's `MODES`,
`quantize_image` and its decoding, the image encodings in the registry's checks, and the gzip measurement behind «one
code per byte»), `player/js/tests/axis.test.mjs` (`nearestFrame`, `axisText`, «CSV of this point» on an axis, a lab
row at its position, `modesOf` / `modeFrom`, and the images of `fixtures/rgb6_cases.json`, made by
`fixtures/make_rgb6_cases.py`, decoded bit for bit as Python decodes them), and `tests/browser/demo_screens.mjs` on
`s97_axis_toy` (the slider over the positions and its label at every position, the keys, the strip's tap, the nearest
position after a change, an axis lab step measured at several positions, and the view switch across points, Lab work
and a reload). Framework F-S: `player/js/tests/schematic.test.mjs` (the slots composed, the nodes named by the netlist
and the drawing checked against it, the wires' currents by Kirchhoff's law with a junction, a lead, a ground, a loop
and a wrong sum, the SI prefixes in both languages, the width's scale, the arrow's sign, the scale bar; the scope's
1–2–5 knobs, «/div», the sweep's window, the sample at or before a moment, the peak detector; F-S4's kinds; F-S5's
bodies: their refusals, the right-hand rules of the winding's marks and the rings' currents, the ropes' tangents, arcs
and lengths, the lever's holes and the hanging masses, the incline and the block, the dynamometer's pointer on its
reading's mark; after review AB4-FS5 the placement over the travels, the turning magnet, the 2 + 2 tackle's rope
against its closed form, the dimensions and the holes' numbers, felt and the masses on a block, and every text, arrow,
glyph and colour role of `bodyView` and `paintItems` on a recording context; F-S6's bodies: every sign, factor and unit
against numbers worked out by hand, the armature's torque by I dl × B at 32 angles, the brushes against the commutator's
law at four settings and which of them is «+» at either end of the shaft, the arrows' lengths and their scale, poses
that are not numbers, the scales' strip and the motor's symbol on a recording canvas, the Russian texts),
`tests/test_circuit_toy.py` (on `tests/site_worlds/s96_circuit_toy`: its screens pass the registry, every slot
combination's checks hold — the capacitor against the closed form of the Thevenin equivalent, the lamp against its
steady state, Tellegen's balance —, the header's netlist and slots, the scope's samples in order with every frame's
moment among them and the frame's state that sample, Kirchhoff's law at the node from the frame's currents, the
ammeter across the element a near short circuit), and `tests/browser/demo_screens.mjs` on `s96_circuit_toy` (the
drawing matches the circuit at every point, the arrows and values are the frame's currents, the ammeter's place changes
the drawing, the scope's cursor reading is the voltmeter's, the cursors A and B, the overlays, at 390 px the scope
below the schematic). CI's `build` job and `site/fixtures.py`'s default list name `s96_circuit_toy` and `s97_axis_toy`
beside `s98_atlas_toy` and `u96_lab_toy`. Worlds: `s36_lenses/tests/test_s36_bench.py`,
`test_s36_screens.py`, `test_s36_lab.py` (every way of Lab work «Lenses» against the built atlases, seeds 2–4 too) and
`s36_screens.mjs`; `s26_lamp_circuit/tests/test_s26_bench.py`, `test_s26_screens.py`, `s26_screens.mjs`;
`s32_ac_filter/tests/test_s32_bench.py`, `test_s32_screens.py`, `s32_screens.mjs` (the scope's cursor against the
frame's `meas.V1`/`V2` within the quantisation); `u45_power_electronics/tests/test_u45_screens.py`, `u45_screens.mjs`;
`u46_electrons_in_wire/tests/test_u46_screens.py` (ways on seeds 1–4), `u46_screens.mjs`;
`r14_long_circuit/tests/test_r14_long_circuit.py`, `r14_screens.mjs`. The heavy worlds' defaults are shortened in the
framework's tests by `SMALL` (`tests/test_restore.py`, `tests/test_i18n.py`; r14: `{"t_end": 1e-6, "field_ns": 5.0}`)
and `tests/test_checkpoint.py`'s `PLAN`.
