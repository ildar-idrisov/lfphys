// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// A demonstration's screens in a browser (design lfphys/sources/explore_2026-11-14_design.md §3, §8 "Browser"): one
// world with screens, the third argument (by default the toy world s98_atlas_toy of tests/site_worlds, its atlases and
// recordings built in tests/site_worlds/recordings; s03_projectile and u32_double_slit with the recordings and atlases of
// site/record.py), in the language of LFVIZ_LANG (en by default), at every viewport size given (1280x800 and 390x844 by
// default). Everything is read from the world's catalogue entry and its manifests (the grid, the refused points, the
// readouts, the traces, the captions, the first lab step); a part the world has not is skipped with a line saying so.
// u32's own browser check (u32_double_slit/tests/u32_screens.mjs) adds what is particular to it.
//  - the tabs «Watch · Explore · Lab work» in the language, the tab in the address, each screen's state kept across tabs;
//  - Explore, as on the public site (the page served with lf-mode "static" and the API's JSON files, by routing): the
//    sliders' positions are the grid's values only; a refused combination (the manifest's first) says why and disables
//    ▶; a readout is «—» before its event and filled after (time "flight"); ▶ Launch flies the point to its landing;
//    earlier shots (or, acts "now", earlier points) stay as traces (≤ N); overlays toggle; the points fetched are only
//    those shown and their neighbours (±1 along a control); «How we know this is right» lists the point's checks ✓;
//  - Explore on the server: a value near a detent snaps to it; an off-grid value is computed live (POST
//    /api/atlas/…/point) and labelled «computed live» in the passport; a refused off-grid value says why;
//  - Watch: the recording plays from its start; the caption shown is the latest one as of the cursor (each caption's
//    chapter tick on the timeline jumps to it; ◀◀ / ▶▶); the captions are the recording's texts in the language;
//  - Explore, the keyboard (integrator D7): Space on a focused toggle presses it, → on a focused slider moves it (and its
//    aria-valuetext tells the value); at 390 px every control on the screen together with the view and the time bar (D12);
//  - Explore on the server: the live point's own passport (its key, code and time with its zone; D13);
//  - Watch: a caption's hold (F12), the time label with the world's time and the playback factor (D8), written as
//    Explore's (EX2 §5 F12): at the start, at each caption and at the end, the world's time of the frame shown on its
//    human scale (ps … s), in the header's units.t_show or at school in seconds, and the factor (the frames' own Δt × the
//    frames per played second × the speed chosen, normal and slow) in powers of ten from 10⁶ on;
//  - Lab work, every step (a bench, EX2 §1.4, §5 F6): «Measure» before a launch says there is nothing to measure yet; a
//    slow reply of an earlier pick is not shown and «Measure» waits for the set-up (D6); → on a focused slider; the
//    manual stopwatch on the wall clock, a pause refused while it runs, its reading in its column; the set-ups measured
//    (Space on a focused «Measure» too), one row each, a repeat replaces its row (D5); the fit on each law's plot prints
//    its parameters with their σ (and, at standard, χ², dof, p and the Birge ratio, the scaled σ on its own line) and no
//    verdict, no «Check against the law» (the owner, 2026-11-18); an empty time without the stopwatch; the drawer's
//    events with their times, as in Explore (EX1's D10 withdrawn); at 390 px the view, a control, «Measure», «⏱ Stop» and
//    the time bar together (D12); Space on a focused tab;
//  - EX2: every Explore screen's compound controls, time label, readouts with error and reference, counted stop and
//    «CSV of this point» (standard); every lab step's counters, the run's σ, formula columns (an empty cell with its
//    reason), the drawer as Explore's with «Computed for this bench», «MODIFIED PHYSICS»; &variant= preselecting the
//    controls (nothing locked);
//  - the task sheet (F8): the goal, the bench, the procedure, the record list, the programme or the basis (quoted
//    verbatim in its language), no questions, answers or teacher's pages; one A4 page per sheet (the PDF's pages = the
//    sheets, none overflowing at A4's printable width), each with the attribution line; record_rows blank rows per part;
//    an edit printed, kept in the browser and restored; &computed=1 on a page of its own; each variant's sheet; no raw id
//    or Latin unit in Russian;
//  - every screen: no horizontal scroll (scrollWidth ≤ the window's width), no page error, in English no Cyrillic in
//    the visible text and in Russian the tabs' Russian labels; screenshots of every screen per language and size;
//  - every screen's sliders (EX2, W35: u35's 38 angles): a tap at a detent's place chooses that detent, never its
//    neighbour (a labelled detent does not lie over the next), and no two detent labels overlap («4042»); every value
//    of a select inside the select's box (none cut off at the side's edge);
//  - EX2b F3-1 (design lfphys/sources/explore_EX2b_2026-11-27_design.md §7): a world with two Explore screens or more
//    folds them into one select of the top bar when the viewport is below 1000 px (the toy s98 at 390 px, not at
//    1280 px; the owner, 2026-12-05: tabs on a wide screen while they fit — before, more than five tabs folded at any
//    width): no Explore tab then, the select in their place names each screen in the
//    language («Explore: Throws»), shows the screen open (accented) or «◎ Explore» on another, opens the screen chosen
//    (the address follows), is one stop of the tabs' ← / →, stays inside the bar, and follows a change of the width;
//    a new screen (player/assets/news.json, the «new» badge) has « · new» after its option's name, and «◎ Explore»
//    too while one of them is new;
//  - EX2b step I-F: they fold too where the bar measured with their tabs does not keep its one line (at 1000 px or
//    more only), and on every screen the top bar's items lie within the window, each of its right-hand actions on the
//    bar or in its ☰ menu (u35 in Russian at 1280 px); an exact counter's whole number in the language's format
//    («3,442,302,898», «44 054 328»); a stop by counted events ends within one frame step of the stop moment, two when
//    the stop falls within the event's own frame (run_spec's extra frame); the off-grid value as the slider takes it
//    (its fine steps from the lowest value); a long column name among the plot's choices does not widen the page.
//  - EX3 F-L (design lfphys/sources/explore_EX3_lenses_2026-11-29_design.md §5.3; the toy s97_axis_toy): an axis screen
//    («time: "axis"») has no ▶, ⟲ or speed, its time bar is a slider over the point's positions labelled «Screen 26.11
//    mm» (the axis's measurable at the frame, in the language) at every frame, its readouts follow the slider, ← / →
//    and Home move it (Space plays nothing), a tap on the view's strip (canvas.__layout.thumbs) chooses that position,
//    a change of a control opens the new point at its position nearest the one shown; an axis lab step measures at
//    several positions of one set-up, each a row of its own; the view switch «2D | 3D» (a view with MODES): the 3-D
//    view shown and the 2-D one hidden, the choice in the address (&view=3d), kept across points, on Lab work and
//    after a reload, and 2D again without it.
//  - EX3 F-S (design lfphys/sources/explore_EX3_electricity_2026-11-29_design.md §1.4, §6; the toy s96_circuit_toy): on
//    a circuit world's Explore screen (its view has the shared schematic, .sch-canvas), at every point of its atlas played
//    to its end: the drawing matches the circuit computed (no problem said), every part's arrow and value are the
//    frame's current (its sign, «4.97 mA» in the language), the slots chosen are the header's, the ammeter's two places
//    are two drawings; the oscilloscope's cursor reading is each probe's node voltage at the frame's sample, its text in
//    the language; scrubbed back, the scope shows the earlier moment only; the cursors A and B give Δt and clear; the
//    voltages overlay labels the nodes with the frame's voltages; the «inside the wire» window draws the electrons with
//    its scale bar; the scope beside the schematic at 1280 px and below it at 390 px.
//  - EX3 step I (the EX3 worlds): «How we know this is right» from the bar or, where the bar is compacted (.dm-c2: S36
//    in Russian at 1280 px), from its ☰ menu; a multi-terminal part's current into its first pin («TX.a1»); a probe is
//    a node (an ideal probe, exact; float32 traces equal at float32 precision) or {meas: id} (the instrument's trace,
//    within the atlas's scope quantisation); probes {} with header.scope: the cursor's time only (S32: its own test);
//    no scope on the screen (S26): its checks skipped; the visible scope of several (u45); a fit with errors in x and y
//    that does not converge on the demo's readings says so (S36 part 3); «a value and its error to the same decimals»
//    reads the language's decimal sign («1,000 ± 200» in English has none); a static screen (time "none") has no ▶.
//
// Run against a PRIVATE server (never the shared one on 8479) whose recordings and atlases were built by the code under
// test: a screen opens an atlas only with the key the server would build now (integrator D11), so the committed fixture
// goes stale with any code change. Build them fresh with site/fixtures.py (the toy by default; --world for others):
//   docker run --rm --memory=8g -e LFPHYS_NO_GPU=1 --user "$(id -u):$(id -g)" -v <repo>:/lf:ro -v <scratch>/rec:/rec \
//     -w /lf/visualizations lfphys-viz python3 site/fixtures.py --out /rec [--world s03_projectile --world u32_double_slit]
//   docker run -d --name lf-p3-srv --memory=6g -p 8692:8479 -v <repo>:/lf:ro -v <scratch>/runs:/lf/visualizations/runs \
//     -v <scratch>/rec:/rec:ro -e LFPHYS_NO_GPU=1 -e LFVIZ_EXTRA=/lf/visualizations/tests/site_worlds -e LFVIZ_RECORDINGS=/rec \
//     -w /lf/visualizations lfphys-viz python3 server/serve.py --host 0.0.0.0 --port 8479 --max-workers 2
//   docker run --rm --init --shm-size=2g --network host --memory=4g -v <scratch with node_modules/playwright@1.58.2>:/pw \
//     -v <repo>/visualizations/tests/browser:/t:ro -w /pw -e LFVIZ_LANG=en|ru -e SHOTS=/pw/shots \
//     mcr.microsoft.com/playwright:v1.58.2-jammy sh -c "cp /t/*.mjs /pw/ && node /pw/demo_screens.mjs 8692 [1280x800,390x844] [world]"
// Prints one JSON line per check and "all passed" or the number failed (exit code 1).
import { chromium } from "playwright";
import { mkdirSync, writeFileSync } from "node:fs";
import { LANG, esc, inLang, loadI18n } from "./lfi18n.mjs";

const port = process.argv[2] || "8692";
const SIZES = (process.argv[3] || "1280x800,390x844").split(",").map((s) => s.split("x").map(Number));
const base = `http://127.0.0.1:${port}`;
const SHOTS = process.env.SHOTS || "/pw/shots";
mkdirSync(SHOTS, { recursive: true });
const WORLD = process.argv[4] || "s98_atlas_toy";
const CYR = /[Ѐ-ӿ]/;  // i18n-ok: recognises Cyrillic
// a whole number as ui.js num writes it: digits, or groups of three after the first separated by «,» (English) or a
// (narrow) no-break space (Russian)
const WHOLE = /^(?:\d+|\d{1,3}(?:[,\s ]\d{3})+)$/;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let failed = 0;
const check = (name, ok, info = {}) => { if (!ok) failed++; console.log(JSON.stringify({ check: `${LANG} ${name}`, ok: !!ok, ...info })); };
const get = async (u) => (await fetch(base + u)).json();
const { t: tr, fmt: trFmt } = await loadI18n(base);

const viz = await get(`/api/viz/${WORLD}`);
const recs = await get("/api/recordings");
const index = recs.worlds[WORLD];
const scr = (kind) => (viz.screens || []).find((s) => s.kind === kind) || null;
const explore = scr("explore"), watchScr = scr("watch"), lab = scr("lab");
check(`${WORLD} has its screens, recordings and atlases`, (viz.screens || []).length >= 2 && index && (index.atlases || []).length >= 1
  && (viz.screens || []).every((s) => s.kind === "watch" ? index.recordings.some((r) => r.id === s.recording)
    : s.kind === "explore" ? index.atlases.some((a) => a.id === s.atlas) : s.steps.every((st) => index.atlases.some((a) => a.id === st.atlas))));
const exploreAtlas = explore && index.atlases.find((a) => a.id === explore.atlas);
const mfE = exploreAtlas ? await get(`/recordings/${WORLD}/${exploreAtlas.file}`) : null;
const stepAtlas = lab && index.atlases.find((a) => a.id === lab.steps[0].atlas);
const mfL = stepAtlas ? await get(`/recordings/${WORLD}/${stepAtlas.file}`) : null;
const isNum = (c) => c.values.every((x) => typeof x === "number");
// the manifest's grid: a point's flat index (row-major, the last control fastest) and its values
const flat = (mf, vals) => mf.controls.reduce((i, c) => i * c.values.length + c.values.findIndex((x) => x === vals[c.param]), 0);
const valuesAt = (mf, i) => { const out = {}; for (const c of [...mf.controls].reverse()) { out[c.param] = c.values[i % c.values.length]; i = Math.floor(i / c.values.length); } return out; };
const nbOf = (mf, i) => { const v = valuesAt(mf, i), out = [i];
  for (const c of mf.controls) { const k = c.values.indexOf(v[c.param]); for (const d of [-1, 1]) if (c.values[k + d] !== undefined) out.push(flat(mf, { ...v, [c.param]: c.values[k + d] })); }
  return out; };
// the explore control to vary: the numeric one with the most values (the first such), not a compound control
const varied = mfE && mfE.controls.filter((c) => isNum(c) && !c.compound && !c.sets).reduce((a, c) => (!a || c.values.length > a.values.length ? c : a), null);
const firstRefused = mfE ? mfE.points.findIndex((p) => p[2] >= 1) : -1;
// every Explore screen gets the full blocks below (review R2-P F8: only the first one did; u35's «Coatings» and
// «Polarisation» got only the EX2 subset)
const exploreScreens = (viz.screens || []).filter((x) => x.kind === "explore");
const mfOf = {};
for (const ex of exploreScreens) { const a = index.atlases.find((x) => x.id === ex.atlas); mfOf[ex.id] = a ? await get(`/recordings/${WORLD}/${a.file}`) : null; }
const variedOf = (mf) => mf && mf.controls.filter((c) => isNum(c) && !c.compound && !c.sets).reduce((a, c) => (!a || c.values.length > a.values.length ? c : a), null);
// the withdrawn features' words, in the language (their msgids left the catalogues with them: R2-F F9, X-F)
const WITHDRAWN = LANG === "ru" ? { law: "Сверить с законом", teacher: "Для учителя", answers: "Ответы" } // i18n-ok
  : { law: "Check against the law", teacher: "For the teacher", answers: "Answers" };
const skip = (what) => console.log(JSON.stringify({ check: `${LANG} ${what}`, skipped: true }));
// review R2-P F7, F9: a control's label with its unit and a value as the page should write it, computed here: the
// control's own name of the value (`labels`), «on»/«off», a number in the language's format, any other value as it is
// (a select's raw value is never looked up as a msgid: u35's "s" was «с»)
const ctlLabelExp = (c) => { const l = tr(c.label), u = c.unit ? tr(c.unit) : ""; return u && !l.includes(u) ? tr("{label}, {unit}", { label: l, unit: u }) : l; };
const valExp = (c, v) => {
  if (Array.isArray(c.labels)) { const k = c.values.findIndex((x) => x === v); if (k >= 0 && c.labels[k]) return tr(c.labels[k]); }
  if (typeof v === "boolean") return tr(v ? "on" : "off");
  if (typeof v === "number") return trFmt(v, ".4g");
  return String(v);
};
// the set-up of a lab step: its controls that no instrument reads
const setupOf = (controls, st) => {
  const read = new Set(st.instruments.map((id) => String((lab.instruments[id] || {}).reads || "")).filter((r) => r.startsWith("control:")).map((r) => r.slice(8)));
  return controls.filter((c) => !read.has(c.param));
};
// a CSV as the page gives it (a data: link): its byte order mark, its separator, its fields (quoted ones too)
function csvOf(href) {
  const text = decodeURIComponent(String(href || "").replace(/^data:text\/csv;charset=utf-8,/, ""));
  const bom = text.startsWith("\ufeff"), body = bom ? text.slice(1) : text, sep = LANG === "ru" ? ";" : ",";
  const rows = body.trim().split("\n").map((line) => {
    const out = []; let cur = "", q = false;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (q) { if (ch === '"' && line[i + 1] === '"') { cur += '"'; i++; } else if (ch === '"') q = false; else cur += ch; }
      else if (ch === '"') q = true; else if (ch === sep) { out.push(cur); cur = ""; } else cur += ch;
    }
    out.push(cur); return out;
  });
  return { text, bom, sep, rows };
}
// a number field of a CSV in the language: «0.0362» in English, «0,0362» in Russian (an exponent «e-7» either way)
const csvNum = (x) => (LANG === "ru" ? /^-?\d+(,\d+)?(e[-+]?\d+)?$/ : /^-?\d+(\.\d+)?(e[-+]?\d+)?$/).test(x);
// the decimals of a written number («0,0349» → 4)
// the decimals of a number as the language writes it: after «.» in English, after «,» in Russian (English groups the
// thousands with «,»: «1,000 ± 200» has no decimals; W32 docs §2 (e), EX3 step I)
const decs = (x) => { const m = (LANG === "ru" ? /,(\d+)$/ : /\.(\d+)$/).exec(String(x).replace(/[\s\u00a0\u202f]/g, "")); return m ? m[1].length : 0; };

// Watch's time label against the frame shown (EX2 §5 F12), computed here without the player's code: null when right,
// else what is wrong. st: {tt (the frame's world time), units (its header's), r (world seconds per played second)}.
const schoolUi = (viz.ui === "school" || viz.ui === "full") ? viz.ui === "school" : viz.audience === "school";
const SUPS = "⁰¹²³⁴⁵⁶⁷⁸⁹";
function shownNumber(x) {  // a number as the player writes it, in the language: «1,015», «1 015», «0,45», «1.2·10⁹»
  let s = x.replace(/[\s\u00a0\u202f]/g, "").replace("−", "-");
  let e = 0;
  const m = /^(.*)·10(⁻?[⁰¹²³⁴⁵⁶⁷⁸⁹]+)$/.exec(s);
  if (m) { s = m[1]; e = Number(m[2].replace("⁻", "-").replace(/[⁰¹²³⁴⁵⁶⁷⁸⁹]/g, (d) => String(SUPS.indexOf(d)))); }
  s = LANG === "ru" ? s.replace(",", ".") : s.replace(/,/g, "");
  return /^-?\d+(\.\d+)?$/.test(s) ? Number(s) * 10 ** e : NaN;
}
function watchLabelWrong(label, st, school) {
  const parts = label.split(" · ");
  const head = tr("world {t}", { t: "\u0000" }).split("\u0000");
  if (!(parts[0].startsWith(head[0]) && parts[0].endsWith(head[1] || ""))) return "no «world …» first";
  const wt = parts[0].slice(head[0].length, parts[0].length - (head[1] || "").length).trim();
  const sp = wt.lastIndexOf("\u00a0");
  const num = shownNumber(sp > 0 ? wt.slice(0, sp) : wt), unit = sp > 0 ? wt.slice(sp + 1) : "";
  const ts = st.units && st.units.t_show;
  const human = [[1e-9, "ps", 1e-12], [1e-6, "ns", 1e-9], [1e-3, "µs", 1e-6], [1, "ms", 1e-3], [120, "s", 1]];
  if (ts && ts.s > 0) {  // the world's own unit, four significant digits
    if (unit !== tr(ts.unit) || !(Math.abs(num - st.tt / ts.s) <= 5e-4 * Math.abs(st.tt / ts.s) + 1e-12)) return `not ${st.tt / ts.s} ${ts.unit}`;
  } else if (school) {  // seconds to two decimals
    if (unit !== tr("s") || !(Math.abs(num - st.tt) <= 0.0051)) return `not ${st.tt} s at school`;
  } else if (st.tt === 0) {
    if (!(num === 0 && unit === tr("s"))) return "not 0 s";
  } else if (st.tt < 120) {  // the human scale, three significant digits
    const [, u, f] = human.find(([lim]) => st.tt < lim);
    if (unit !== tr(u) || !(Math.abs(num * f - st.tt) <= 5e-3 * st.tt)) return `not ${st.tt / f} ${u}`;
  }
  if (!(st.r > 0)) return parts.length === 2 ? null : "a factor without a rate";
  if (Math.abs(st.r - 1) <= 0.05) return parts[1] === tr("real time") ? null : "not «real time»";
  const k = st.r < 1 ? 1 / st.r : st.r;
  const pre = tr(st.r < 1 ? "slow motion ×{k}" : "sped up ×{k}", { k: "\u0000" }).split("\u0000");
  if (!(parts[1] && parts[1].startsWith(pre[0]))) return `not «${pre[0]}…»`;
  const ks = parts[1].slice(pre[0].length, parts[1].length - (pre[1] || "").length), kv = shownNumber(ks);
  if (k >= 1e6 && !ks.includes("·10")) return `×${ks}: not in powers of ten`;
  if (k < 1e6 && ks.includes("·10")) return `×${ks}: a power of ten below 10⁶`;
  return Math.abs(kv - k) <= 0.051 * k ? null : `×${ks}: not ${k}`;
}

const br = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });


// the page as the public site serves it: lf-mode "static", the API as JSON files (api/<name>.json), no live endpoint
async function asSite(ctx) {
  await ctx.route(/\/run(\.html)?(\?|$)/, async (route) => {
    const r = await route.fetch({ url: base + "/run" });
    const html = (await r.text()).replace('<meta name="lf-mode" content="server">', '<meta name="lf-mode" content="static">');
    await route.fulfill({ response: r, body: html, headers: { ...r.headers(), "content-type": "text/html; charset=utf-8" } });
  });
  await ctx.route(/\/api\/(.+)\.json(\?.*)?$/, async (route) => {
    const name = new URL(route.request().url()).pathname.replace(/^\/api\//, "").replace(/\.json$/, "");
    const r = await route.fetch({ url: `${base}/api/${name}` });
    await route.fulfill({ response: r });
  });
  await ctx.route(/\/aliases\.json$/, (route) => route.fulfill({ status: 200, contentType: "application/json", body: "{}" }));
  await ctx.route(/\/api\/atlas\//, (route) => route.abort());  // the site has no server
}

async function open(ctx, screen, extra = "") {
  const page = await ctx.newPage();
  const errs = [], reqs = [];
  page.on("pageerror", (e) => errs.push(e.message.slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errs.push("console: " + m.text().slice(0, 200)); });
  page.on("request", (r) => reqs.push(r.url()));
  await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=${screen}${extra}`));
  await page.waitForFunction((s) => document.querySelector(`.dm-screen[data-screen="${s}"]`) && !document.querySelector(`.dm-screen[data-screen="${s}"]`).hidden, screen, { timeout: 20000 });
  return { page, errs, reqs };
}
const settle = (page, ms = 300) => page.evaluate((m) => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, m)))), ms);
// Lab work's plot as painted. «Measure», a tick or a choice makes a new canvas and paints it in the next animation frame
// (player/js/lab.js, renderWork), so a busy page asked right after the click still shows it blank, every pixel transparent
// (review R-S34 F-17). Frame by frame until the plot's ground is on it (drawPlot fills the whole canvas), 10 s at most; its
// colours are counted in that same frame. A plot never painted says so and fails its check: no fixed sleep, no second look.
// One painted late fails it too (review AB3-E-FIX F-4): the code paints in the next frame, so more than PLOT_FRAMES of them is
// a defect of the page, and a count of frames, unlike a time, does not depend on how slow the page is. The wait goes on past
// them only to say how late the plot came.
const PLOT_FRAMES = 3;
const plotPainted = (page, ms = 10000) => page.evaluate((limit) => new Promise((done) => {
  const t0 = performance.now();
  let frames = 0;
  const look = () => {
    const c = document.querySelector(".dm-screen:not([hidden]) .dm-plot"), d = c ? c.getContext("2d").getImageData(0, 0, c.width, c.height).data : [0, 0, 0, 0];
    const painted = d[3] === 255;
    if (!painted && performance.now() - t0 < limit) { frames++; requestAnimationFrame(look); return; }
    const s = new Set();
    for (let i = 0; i < d.length; i += 64) s.add(d[i] << 16 | d[i + 1] << 8 | d[i + 2]);
    done({ painted, colours: s.size, frames });
  };
  look();
}), ms);
const visibleText = (page) => page.evaluate(() => document.getElementById("demo").innerText);
async function common(page, tag, W, errs) {
  const sw = await page.evaluate(() => document.scrollingElement.scrollWidth);
  check(`${tag}: no horizontal scroll`, sw <= W, { scrollWidth: sw, width: W });
  // step I-F: the top bar keeps its items within the window (W35b: u35 in Russian at 1280 px, «?» ended at 1284 px), and
  // every action of its right-hand side is on the bar or in its ☰ menu (demo.js applyFold, demo.css .dm-c1, .dm-c2)
  const tb = await page.evaluate(() => {
    const bar = document.querySelector(".dm-top"), shown = (e) => !!e && !!e.offsetParent && e.getBoundingClientRect().width > 0;
    const over = [...bar.children].filter((c) => shown(c) && c.getBoundingClientRect().right > innerWidth + 0.5).map((c) => c.className || c.tagName);
    const menu = shown(bar.querySelector(".dm-menu > summary"));
    const acts = { how: ".dm-how", live: ".dm-live", theme: "#dm-theme", help: ".dm-help" };
    const lost = Object.entries(acts).filter(([, q]) => bar.querySelector(`:scope > ${q}`) && !shown(bar.querySelector(`:scope > ${q}`)) && !menu).map(([k]) => k);
    return { over, lost, compact: bar.dataset.compact, fold: bar.dataset.fold };
  });
  check(`${tag}: the top bar's items lie within the window, each action on the bar or in its ☰ menu (I-F)`, !tb.over.length && !tb.lost.length, tb);
  const txt = await visibleText(page);
  if (LANG === "en") check(`${tag}: no Cyrillic in the visible text`, !CYR.test(txt), { sample: (txt.match(/.{0,30}[Ѐ-ӿ].{0,30}/) || [""])[0] });  // i18n-ok
  else {  // the tabs' labels, and the folded Explore screens' in the select's options (F3-1)
    const bar = await page.evaluate(() => [...document.querySelectorAll(".dm-top .dm-tabs > .dm-tab:not([hidden])")].map((x) => (x.tagName === "SELECT" ? [...x.options].map((o) => o.text).join(" | ") : x.innerText)).join(" | "));
    check(`${tag}: the tabs in Russian`, viz.screens.map(tabLabel).every((s) => bar.includes(s)) && CYR.test(txt) && CYR.test(bar), { bar });
  }
  check(`${tag}: no page error`, errs.length === 0, { errs });
  // review R2-P F8: broader checks of the language: no raw value or placeholder anywhere; in Russian no English word
  const raw = txt.match(/.{0,25}(\b(undefined|NaN|null|true|false)\b|\[object|\{[a-z_]+(:[^}]*)?\}).{0,25}/);
  check(`${tag}: no raw value («true», «undefined», «[object», «{x}») in the visible text`, !raw, { sample: raw && raw[0] });
  if (LANG === "ru") {
    const en = txt.match(/.{0,25}\b(the|and|with|from|of|slope|vertex|intercept|dof|Birge|real|ideal|computed|reference|counts?)\b.{0,25}/);
    check(`${tag}: no English word in the Russian text`, !en, { sample: en && en[0] });
  }
  // review R2-P F9: every value of a select or a toggle written as the control names it, never a msgid's translation
  const segs = await page.evaluate(() => {
    const scr = document.querySelector(".dm-screen:not([hidden])"), id = scr && scr.dataset.screen;
    const ex = window.__lfExplore && window.__lfExplore[id], lb = window.__lfLab && window.__lfLab.step && window.__lfLab.step();
    const ctls = ex ? ex.atlas.controls : lb && lb.A ? lb.A.controls : [];
    return [...document.querySelectorAll(".dm-screen:not([hidden]) .dm-ctl-seg")].filter((s) => s.offsetParent).map((s) => {
      const param = s.closest("[data-param]").dataset.param, c = ctls.find((x) => x.param === param) || null;
      return { param, c: c && { values: c.values, labels: c.labels || null }, buttons: [...s.children].map((b) => ({ v: JSON.parse(b.dataset.value), text: b.textContent.trim() })) };
    });
  });
  const wrongV = segs.flatMap((g) => (!g.c ? [] : g.buttons.filter((b) => b.text !== valExp(g.c, b.v).trim()).map((b) => `${g.param} ${JSON.stringify(b.v)} → «${b.text}», not «${valExp(g.c, b.v)}»`)));
  check(`${tag}: every value of a select or a toggle as the control names it, a raw value as it is (R2-P F9)`, segs.every((g) => g.c) && !wrongV.length, { wrong: wrongV.slice(0, 4) });
  const dt = await page.evaluate(() => {
    const wrong = [], overlap = [];
    for (const row of document.querySelectorAll(".dm-screen:not([hidden]) .dm-detents")) {
      if (!row.offsetParent) continue;
      const r = row.getBoundingClientRect(), ds = [...row.children], param = (row.closest("[data-param]") || { dataset: {} }).dataset.param;
      for (const d of ds) {
        const b = d.getBoundingClientRect(), x = r.left + (parseFloat(d.style.left) / 100) * r.width, y = b.top + b.height / 2;
        if (y < 0 || y > innerHeight || x < 0 || x > innerWidth) continue;
        const hit = document.elementFromPoint(x, y);
        if (!hit || !row.parentElement.contains(hit)) continue;  // under a sticky bar: not this check's business
        if (hit !== d) wrong.push(`${param} ${d.title} -> ${hit.classList.contains("dm-detent") ? hit.title : hit.className}`);
      }
      // a label's own box (.dm-dl: the first and the last run inward from their ticks, EX3 step I)
      const lab = ds.filter((d) => d.textContent.trim()).map((d) => ({ t: d.textContent.trim(), b: (d.querySelector(".dm-dl") || d).getBoundingClientRect() }));
      for (let i = 1; i < lab.length; i++) if (lab[i].b.left < lab[i - 1].b.right - 0.5) overlap.push(`${param} ${lab[i - 1].t}|${lab[i].t}`);
    }
    const clipped = [];  // a select's buttons all inside its box (u35's six glasses: four shown, two cut off by the side)
    for (const seg of document.querySelectorAll(".dm-screen:not([hidden]) .dm-ctl-seg")) {
      if (!seg.offsetParent) continue;
      const r = seg.getBoundingClientRect();
      for (const b of seg.children) { const q = b.getBoundingClientRect(); if (q.right > r.right + 1 || q.left < r.left - 1 || q.bottom > r.bottom + 1) clipped.push(`${(seg.closest("[data-param]") || { dataset: {} }).dataset.param} ${b.textContent.trim()}`); }
    }
    return { wrong, overlap, clipped };
  });
  check(`${tag}: every value of a select inside its box`, !dt.clipped.length, { clipped: dt.clipped.slice(0, 5) });
  check(`${tag}: a tap at a detent's place chooses that detent`, !dt.wrong.length, { wrong: dt.wrong.slice(0, 5) });
  check(`${tag}: no two detent labels overlap`, !dt.overlap.length, { overlap: dt.overlap.slice(0, 5) });
}
// «How we know this is right»: the bar's own button when it is shown, else the first item of its ☰ menu: on a phone, and
// wherever the bar is compacted (.dm-c2 hides the button: S36 in Russian at 1280 px with its «2D | 3D» switch; EX3 step I,
// W-S36b docs (r): the width alone decided and the click timed out)
async function openHow(page) {
  const direct = page.locator(".dm-top > .dm-how");
  if (await direct.isVisible()) await direct.click();
  else { await page.locator(".dm-menu > summary").click(); await page.locator(".dm-menu-box button").first().click(); }
}
// the open drawer's «Simplifications and assumptions»: the texts of the run shown (its header's «approximations», as of
// the end), each once and whole; no fold where the world gives none (AB3's merge: until then these pages showed them
// nowhere, though the worlds' READMEs send the reader to this drawer). `world`: the page's own way to the shown world
async function leftOut(page, tag, world) {
  const got = await page.evaluate((w) => { const W = eval(w), h = W.approxHist; return { said: h.map((x) => x.v || []),
    list: [...document.querySelectorAll(".dm-drawer-body .dm-left-list > li")].map((e) => e.textContent), head: (document.querySelector(".dm-drawer-body .dm-left > summary") || {}).textContent }; }, world);
  const same = got.said.some((v) => v.length === got.list.length && v.every((a, i) => tr(a) === got.list[i]));
  check(`${tag}: the drawer gives the run's simplifications and assumptions (${got.list.length})`, same && !got.list.some((x) => /[{}]|\[object|undefined/.test(x))
    && got.head === (got.list.length ? tr("Simplifications and assumptions: {n:d}", { n: got.list.length }) : undefined), { ...got, said: got.said.map((v) => v.length), list: got.list.map((x) => x.slice(0, 60)) });
}
// a slider's control row by its parameter; a detent by its value
const detent = (page, param, k) => page.locator(`.dm-screen:not([hidden]) .dm-ctl[data-param="${param}"] .dm-detent`).nth(k);
// EX2b F3-1: whether the Explore screens fold into the select at this width (explore.js foldsExplore, computed here), an
// option's text (explore.js foldText) and the way to a screen: its tab, or the select's option when folded
const folds = (W) => exploreScreens.length >= 2 && W < 1000;
// step I-F: they fold too where the bar, measured with their tabs, does not keep its one line (explore.js barPlan; the
// bar says so, data-fold="measured", only at 1000 px or more where the rule keeps the tabs)
const measuredFold = (page) => page.evaluate(() => (document.querySelector(".dm-top") || { dataset: {} }).dataset.fold === "measured");
const foldsOn = async (page, W) => folds(W) || await measuredFold(page);
// the «new» badge (player/js/news.js isNewId, screenIsNew): a screen of a world not new itself, listed in the news file
// with null or a date less than «days» days ago
const NEWS = await fetch(`${base}/static/assets/news.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
const newId = (id) => { const n = NEWS && NEWS.new && Object.prototype.hasOwnProperty.call(NEWS.new, id) ? NEWS.new[id] : undefined;
  return n === null || (typeof n === "string" && Date.now() < Date.parse(`${n}T00:00:00Z`) + NEWS.days * 86400000); };
const newScreen = (s) => !newId(WORLD) && newId(`${WORLD}/${s.id}`);
const newMark = (on) => (on ? ` · ${tr("new")}` : "");
const foldExp0 = (s, W) => { const l = s.label; return !l || l === "Explore" || (l.$t === "Explore" && !l.a) ? tr("Explore") : W < 1000 ? tr(l) : tr("Explore: {screen}", { screen: tr(l) }); };
const foldExp = (s, W) => foldExp0(s, W) + newMark(newScreen(s));
// the width whose names the folded select shows: W, or a phone's (the screens' own labels alone) where at 1000 px or more
// one of the names «Explore: …» is longer than the select may be wide (AB3's merge; measured here, not asked of the page)
const foldNames = async (page, W, list) => (W >= 1000 && await page.evaluate((names) => {
  const f = document.querySelector(".dm-top select.dm-fold"), cs = getComputedStyle(f), c = document.createElement("canvas").getContext("2d");
  const px = document.querySelector(".dm-top .dm-tabs").classList.contains("dm-many") ? 13 : 14;
  c.font = `${cs.fontWeight} ${px}px ${cs.fontFamily}`;
  return names.some((n) => c.measureText(n).width > parseFloat(cs.maxWidth) - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) - parseFloat(cs.borderLeftWidth) - parseFloat(cs.borderRightWidth) - 16);
}, list.map((s) => `◎ ${foldExp(s, W)}`)) ? 390 : W);
const tabLabel = (s) => tr(s.label || { watch: "Watch", explore: "Explore", lab: "Lab work" }[s.kind]);
// EX3 F-L1: an axis screen's slider label, as the player writes it (explore.js axisText: 4 significant digits)
const axisExp = (axis, v) => {
  if (typeof v !== "number" || !Number.isFinite(v)) return `${tr(axis.label)} —`;
  const d = v === 0 ? 3 : Math.max(0, Math.min(8, 3 - Math.floor(Math.log10(Math.abs(v))))), u = axis.unit ? tr(axis.unit) : "";
  return `${tr(axis.label)} ${trFmt(v, `.${d}f`)}${u ? (u === "°" ? u : "\u00a0" + u) : ""}`;
};
const setTimeline = (page, k) => page.evaluate((j) => { const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); s.value = String(j); s.dispatchEvent(new Event("input")); }, k);
// the checks of an axis screen (or an axis lab step: lab = true) on the page open (EX3 F-L1)
async function axisChecks(page, tag, axis, S, lab = false) {
  await settle(page, 150);  // the point shown drawn (its bar) after the last pick
  const st = await page.evaluate(`(() => { const S = ${S}; const bar = document.querySelector(".dm-screen:not([hidden]) .dm-bar"), tl = bar.querySelector(".dm-timeline");
    const shown = (q) => { const e = bar.querySelector(q); return !!e && getComputedStyle(e).display !== "none"; };
    return { n: S.frames().length, max: Number(tl.max), play: shown(".dm-play"), reset: shown(".dm-reset"), speed: shown(".dm-speed"), aria: tl.getAttribute("aria-label") }; })()`);
  check(`${tag}: an axis screen: no ▶, ⟲ or speed; the time bar a slider over its ${st.n} positions, named for positions (F-L1)`,
    !st.play && !st.reset && !st.speed && st.max === st.n - 1 && st.aria === tr("The position shown: every step is a computed position"), st);
  const bad = [];
  for (let k = 0; k < st.n; k++) {
    await setTimeline(page, k);
    await settle(page, 20);
    const r = await page.evaluate(`(() => { const S = ${S}; return { i: S.index(), v: S.frames()[S.index()].meta.meas[${JSON.stringify(axis.measurable)}], label: document.querySelector(".dm-screen:not([hidden]) .dm-time").innerText.trim() }; })()`);
    if (r.i !== k || r.label !== axisExp(axis, r.v)) bad.push({ k, ...r, want: axisExp(axis, r.v) });
  }
  check(`${tag}: at every position the slider's label is «${tr(axis.label)} value unit», the axis's measurable there (F-L1)`, !bad.length, { bad: bad.slice(0, 3) });
  const ro = await page.$$eval(`.dm-screen:not([hidden]) [data-readout="${axis.measurable}"] b`, (a) => a.map((x) => x.innerText.trim()));
  if (ro.length) {
    const lab0 = await page.locator(".dm-screen:not([hidden]) .dm-time").innerText();
    check(`${tag}: the readout of the position follows the slider`, lab0.trim().endsWith(ro[0]), { label: lab0, readout: ro[0] });
  }
  // the keys (focus off any control): → and ← a position, Home the first; Space plays nothing
  await setTimeline(page, 1);
  await page.evaluate(() => document.activeElement && document.activeElement.blur());
  await page.keyboard.press("ArrowRight"); await settle(page, 20);
  const k1 = await page.evaluate(`${S}.index()`);
  await page.keyboard.press("Space"); await settle(page, 60);
  const k2 = await page.evaluate(`${S}.index()`);
  await page.keyboard.press("ArrowLeft"); await settle(page, 20);
  const k3 = await page.evaluate(`${S}.index()`);
  await page.keyboard.press("Home"); await settle(page, 20);
  const k4 = await page.evaluate(`${S}.index()`);
  check(`${tag}: → / ← move a position, Space plays nothing, Home goes to the first (F-L1)`, k1 === 2 && k2 === 2 && k3 === 1 && k4 === 0, { k1, k2, k3, k4 });
  // the view's strip: a tap on a thumbnail chooses that position (a view that reports its thumbnails)
  const th = await page.evaluate(() => { const c = document.querySelector(".dm-screen:not([hidden]) .dm-stage canvas"); const L = c && c.__layout; if (!L || !L.thumbs || !c.offsetParent) return null; const r = c.getBoundingClientRect(); return { n: L.thumbs.length, x: r.left, y: r.top, t: L.thumbs }; });
  if (th && th.n === st.n) {
    const j = Math.min(st.n - 1, 3), [a, b, w, h] = th.t[j];
    await page.mouse.click(th.x + a + w / 2, th.y + b + h / 2); await settle(page, 40);
    check(`${tag}: a tap on the strip's thumbnail ${j} shows that position; the view holds every position's image (F-L1)`, (await page.evaluate(`${S}.index()`)) === j, { thumbs: th.n });
  } else if (th) check(`${tag}: the view's strip has a thumbnail per position (F-L1)`, false, { thumbs: th.n, n: st.n });
  else skip(`${tag}: the view's strip (the view reports no thumbnails, or 3-D is shown)`);
}
async function goTab(page, id) {
  const sc = viz.screens.find((x) => x.id === id);
  if (sc && sc.kind === "explore" && await page.locator(".dm-top select.dm-fold:not([hidden])").count()) await page.selectOption(".dm-top select.dm-fold", id);
  else await page.locator(`.dm-tab[data-screen="${id}"]`).click();
}
// the bar's stops as shown: a tab's text, or the select's chosen option's
const tabTexts = (page) => page.evaluate(() => [...document.querySelectorAll(".dm-top .dm-tabs > .dm-tab:not([hidden])")].map((x) => (x.tagName === "SELECT" ? x.options[x.selectedIndex].text : x.innerText).trim()));
// choose a grid value of a control: its detent (a slider) or its button (a toggle, a select)
const choose = (page, c, v) => (isNum(c) ? detent(page, c.param, c.values.indexOf(v))
  : page.locator(`.dm-screen:not([hidden]) .dm-ctl[data-param="${c.param}"] .dm-ctl-seg button[data-value='${JSON.stringify(v)}']`)).click();

// EX3 F-S: the circuit worlds' schematic and oscilloscope (schematic.js, scope.js), on the Explore screen open
const SI_PRE = { 9: "G", 6: "M", 3: "k", 0: "", [-3]: "m", [-6]: "µ", [-9]: "n", [-12]: "p" };
const siExp = (x, unit, digits = 3) => {  // schematic.js siText, as the player writes it
  const a = Math.abs(x);
  let e = 0;
  if (a > 0) { e = Math.max(-12, Math.min(9, 3 * Math.floor(Math.log10(a) / 3))); if (e < 9 && Number((a / 10 ** e).toPrecision(digits)) >= 1000) e += 3; }
  return `${trFmt(x / 10 ** e, `.${digits}g`)} ${tr(SI_PRE[e] + unit)}`;
};
// axis: an axis screen (EX3 F-L1), whose frames are positions (u45's dead time, its phase), not moments: the scope then
// shows a window of the point's own (a transition, a period), and its cursor is not the frame's time
async function circuitChecks(page, tag, X, mf, pickTo, play, W, axis = false) {
  const until = (body, timeout = 15000) => page.waitForFunction(`(() => { const X = ${X}; return ${body}; })()`, null, { timeout });
  // the visible scope (u45's view keeps a second one hidden for another bench layout: the first match was it; EX3 step I)
  const SCH = ".dm-screen:not([hidden]) .sch-canvas", SCO = ".dm-screen:not([hidden]) .scope-canvas";
  const visible = `((q) => [...document.querySelectorAll(q)].find((e) => !!e.offsetParent && e.getBoundingClientRect().width > 0) || null)`;
  const state = () => page.evaluate(`(() => { const X = ${X}, p = X.point(), f = p.W.frames[X.frameIndex()], vis = ${visible};
    const s = vis(${JSON.stringify(SCH)}), o = vis(${JSON.stringify(SCO)});
    return { header: p.W.header, frame: f.meta, values: X.values(), sch: s && s.__schematic, scope: o && o.__scope,
      readout: o ? o.closest(".scope").querySelector(".scope-readout").innerText : "",
      wire: (() => { const w = document.querySelector(".dm-screen:not([hidden]) .sch-wire"); return w && w.offsetParent ? w.__wire || null : null; })() }; })()`);
  // a part's current as schematic.js takes it: a multi-terminal part's into its first pin (a MOSFET's drain, a
  // transformer's a1: «TX.a1»; EX3 step I, u45), else the element's own; EX4 F-S4's kinds as partPaths draws them, one
  // record a path (its `sub`): a rheostat's a → slider (into a) and slider → b (out of b), a transformer on its core's
  // two windings (into a1, a2), a two-way switch's blade (into c)
  const MULTI = { mosfet: 1, transformer: 1, transformer_core: 1, rheostat: 1, switch2: 1 };
  const curOf = (F, q) => {
    const at = (pin) => F.i[`${q.id}.${pin}`];
    if (q.kind === "mosfet") return at("d");
    if (q.kind === "transformer") return at("a1");
    if (q.kind === "transformer_core") return at(q.sub === "2" ? "a2" : "a1");
    if (q.kind === "rheostat") return q.sub === "b" ? (typeof at("b") === "number" ? -at("b") : undefined) : at("a");
    if (q.kind === "switch2") return at("c");
    return F.i[q.id];
  };
  const computed = (F, q) => (MULTI[q.kind] ? Object.keys(F.i).some((k) => k.startsWith(`${q.id}.`)) : q.id in F.i);
  // the scope's samples may be float32 (u45's traces): its time and values equal the frame's at float32 precision
  const same32 = (a, b) => a === b || (typeof a === "number" && typeof b === "number" && Math.fround(a) === Math.fround(b));
  const qErr = (k) => { const q = (mf.quant || {})[k]; return q ? Number(q.max_err) || 0 : 0; };
  const drawnA = {};
  let scopeSeen = false, scopeShown = false, idealProbes = false;
  // a bench of bodies alone with more than 100 points (AB3 W29: S29's needle, 288 points whose swings last up to two
  // minutes): 24 of them spread evenly over the grid, each put at its end by the time bar (a static screen has none, S30)
  const seen = [...mf.points.keys()].filter((i) => !(mf.points[i][2] >= 1));  // without the refused points
  const many = seen.length > 100 && !(await state()).header.circuit;
  for (const i of many ? Array.from({ length: 24 }, (_, q) => seen[Math.round((q * (seen.length - 1)) / 23)]) : seen) {
    await pickTo(valuesAt(mf, i));
    if (many && await page.locator(".dm-screen:not([hidden]) .dm-timeline").count()) await setTimeline(page, 10 ** 6); else await play();
    await settle(page, 200);
    const S = await state();
    if (!S.header.circuit) {  // AB4-c (W08): a bench of bodies alone draws no circuit; its own browser test checks it
      check(`${tag} bodies: the bodies are drawn as computed (point ${i})`, S.sch && S.sch.problems.length === 0, { problems: S.sch && S.sch.problems });
      continue;
    }
    const c = S.header.circuit, F = S.frame.circuit, pt = `${tag} circuit ${JSON.stringify(c.slots)} U=${S.values.U ?? ""}`;
    check(`${pt}: the drawing matches the circuit computed (F-S)`, S.sch && S.sch.problems.length === 0
      && JSON.stringify(S.sch.chosen) === JSON.stringify(Object.fromEntries(Object.keys(S.sch.chosen).map((k) => [k, c.slots[k]]))), { problems: S.sch && S.sch.problems, chosen: S.sch && S.sch.chosen });
    // a body drawn to scale (F-S5: a magnet, Lenz's rings, a lever, …) is no element of the circuit: its values are the
    // frame's state.bodies, which the world's own test checks
    const bad = S.sch.parts.filter((q) => !q.wire && !q.body && q.I !== null && q.text).filter((q) => { const x = curOf(F, q); return q.I !== x || q.dir !== Math.sign(x) || q.text !== siExp(Math.abs(x), "A"); })
      .map((q) => `${q.id}: ${q.I} ${q.dir} «${q.text}» vs ${curOf(F, q)} «${siExp(Math.abs(curOf(F, q)), "A")}»`);
    const parts = S.sch.parts.filter((q) => !q.wire && !q.body && q.kind !== "ground");
    check(`${pt}: every part's arrow and value are the frame's current`, !bad.length && parts.every((q) => computed(F, q)), { bad: bad.slice(0, 4), missing: parts.filter((q) => !computed(F, q)).map((q) => q.id) });
    const amm = S.sch.parts.find((q) => q.kind === "ammeter");
    if (amm && c.slots.ammeter) drawnA[c.slots.ammeter] = `${amm.a}-${amm.b}`;
    if (S.scope) scopeShown = true;
    if (S.scope && !axis) {
      scopeSeen = true;
      // a probe is a node (an ideal probe: the scope reads the node's voltage exactly) or {meas: id} (the instrument's
      // trace, the world's measurable: within the quantisation of the atlas's scope samples); probes {} with
      // header.scope: an instrument's scope whose trace the world computes (S32), checked by the world's own test
      const probes = Object.entries(c.probes || {});
      const want = (pr) => (typeof pr === "string" ? F.v[pr] : (S.frame.meas || {})[pr.meas]);
      const tol = Math.max(...Object.keys(mf.quant || {}).filter((k) => k.startsWith("scope.")).map(qErr), 0) + 1e-12;
      const near = (a, b, pr) => (typeof pr === "string" ? same32(a, b) : Math.abs(a - b) <= tol * (1 + 1e-9));
      if (probes.length) {
        idealProbes = true;
        const scopeOk = S.scope.at && same32(S.scope.at.t, F.t) && probes.every(([, pr], j) => near(S.scope.at.v[j], want(pr), pr));
        check(`${pt}: the scope's cursor reading is each probe's voltage at the frame's sample`, scopeOk
          && probes.every(([, pr]) => typeof pr !== "string" || S.readout.includes(siExp(want(pr), "V"))), { at: S.scope.at, t: F.t, want: probes.map(([, pr]) => want(pr)), readout: S.readout.slice(0, 160) });
      } else check(`${pt}: the scope's cursor is at the frame's sample (its trace the instrument's: header.scope)`, !!S.header.scope && S.scope.at && same32(S.scope.at.t, F.t), { at: S.scope.at, t: F.t });
    }
    if (S.wire) check(`${pt}: the «inside the wire» window draws the electrons and its scale bar`, S.wire.shown > 0 && S.wire.barText.endsWith(tr("µm")), S.wire);
  }
  const places = Object.values(drawnA);
  if (places.length >= 2) check(`${tag} circuit: the ammeter's places are different drawings`, new Set(places).size === places.length, drawnA);
  if (!scopeSeen) {  // S26: a plot of its own, no oscilloscope (W26 docs §2 (c)); an axis screen's scope: its own window
    skip(`${tag} circuit: the oscilloscope's checks (${axis ? "an axis screen: the scope shows the point's own window" : "no scope on this screen"})`);
  } else {
    // scrubbed back to an early frame: the scope shows that moment only
    await setTimeline(page, 3); await settle(page, 100);
    const E = await state();
    check(`${tag} circuit: scrubbed back, the scope's moment is the frame's`, E.scope && same32(E.scope.tNow, E.frame.circuit.t) && E.scope.at && same32(E.scope.at.t, E.frame.circuit.t), { tNow: E.scope && E.scope.tNow, at: E.scope && E.scope.at && E.scope.at.t, t: E.frame.circuit.t });
    await setTimeline(page, 10 ** 6); await settle(page, 100);
    // the cursors A and B, then cleared
    const sco = page.locator(SCO).filter({ visible: true }).first();
    const box = await sco.boundingBox();
    await page.mouse.click(box.x + box.width * 0.3, box.y + box.height / 2);
    await page.mouse.click(box.x + box.width * 0.7, box.y + box.height / 2);
    await settle(page, 50);
    const C = await state();
    check(`${tag} circuit: two clicks place the cursors A and B, with Δt between their samples`, C.scope.cursors && C.scope.cursors.length === 2 && C.scope.delta
      && Math.abs(C.scope.delta.dt - (C.scope.delta.tb - C.scope.delta.ta)) < 1e-12 * Math.max(1, Math.abs(C.scope.delta.tb)) && C.scope.delta.dt > 0 && C.readout.includes("Δt"), { cursors: C.scope.cursors, delta: C.scope.delta });
    await page.locator(".dm-screen:not([hidden]) .scope-clear").filter({ visible: true }).first().click();
    check(`${tag} circuit: «Clear cursors» clears them`, (await state()).scope.cursors === null);
  }
  // the voltages overlay: each node's label is the frame's voltage
  const wasOpen = await page.evaluate(() => { const d = document.querySelector(".dm-screen:not([hidden]) details.dm-overlays"); const o = !!(d && d.open); if (d) d.open = true; return o; });
  const vb = page.locator('.dm-screen:not([hidden]) input[data-overlay="voltages"]');
  if (await vb.count()) {
    await vb.setChecked(true); await settle(page, 100);
    const V = await state();
    check(`${tag} circuit: the voltages overlay labels the nodes with the frame's voltages`, V.sch.labels.length >= 2
      && V.sch.labels.every((l) => l.v === V.frame.circuit.v[l.net] && l.text === siExp(l.v, "V")), { labels: V.sch.labels });
    await vb.setChecked(false);
  }
  await page.evaluate((o) => { const d = document.querySelector(".dm-screen:not([hidden]) details.dm-overlays"); if (d) d.open = o; }, wasOpen);  // as it was
  if (scopeShown) {
    const lay = await page.evaluate(([a, b, vis]) => { const f = eval(vis), r = (q) => f(q).getBoundingClientRect(); const s = r(a), o = r(b); return { s: [s.left, s.top, s.right, s.bottom], o: [o.left, o.top, o.right, o.bottom] }; }, [SCH, SCO, visible]);
    // on a wide screen beside the schematic or under it (u45's «Soft switching» puts three scopes under it), never over
    if (W < 1000) check(`${tag} circuit: the scope below the schematic on a phone`, lay.o[1] >= lay.s[3] - 1, lay);
    else check(`${tag} circuit: the scope beside or under the schematic, not over it`, lay.o[0] >= lay.s[2] - 1 || lay.o[1] >= lay.s[3] - 1, lay);
  }
  if (!idealProbes && scopeSeen) skip(`${tag} circuit: the scope's reading against the nodes (its probes are the instrument's: the world's own test)`);
  await page.screenshot({ path: `${SHOTS}/demo_${WORLD}_circuit_${LANG}_${tag}.png` });
}

for (const [W, H] of SIZES) {
  const tag0 = `${W}x${H}`, tag0s = tag0;
  // --- Explore, as the site ---------------------------------------------------------------------------------------
  for (const [ei, explore] of exploreScreens.entries()) {
    const SID = explore.id, mfE = mfOf[SID], varied = variedOf(mfE), firstRefused = mfE ? mfE.points.findIndex((p) => p[2] >= 1) : -1;
    const tag0 = ei ? `${tag0s} «${SID}»` : tag0s, shot = ei ? `_${SID}` : "";
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    await asSite(ctx);
    const { page, errs, reqs } = await open(ctx, SID);
    const X = `(window.__lfExplore || {})[${JSON.stringify(SID)}]`;
    const until = (body, timeout = 15000) => page.waitForFunction(`(() => { const X = ${X}; return ${body}; })()`, null, { timeout });
    await until("X && X.point()", 30000);
    const shown = [];
    const note = async () => { const i = await page.evaluate(`${X}.point() ? ${X}.point().i : null`); if (i !== null) shown.push(i); };
    const pickTo = async (vals) => {  // choose values control by control, noting every point shown on the way
      for (const c of mfE.controls) {
        if (!(c.param in vals) || (await page.evaluate(`${X}.values()`))[c.param] === vals[c.param]) continue;
        await choose(page, c, vals[c.param]);
        await until(`X.values()[${JSON.stringify(c.param)}] === ${JSON.stringify(vals[c.param])} && (X.state.refused || (X.point() && X.point().values[${JSON.stringify(c.param)}] === ${JSON.stringify(vals[c.param])}))`);
        await note();
        shown.push(flat(mfE, await page.evaluate(`${X}.values()`)));  // the set-up asked for (a refused one too: its neighbours are prefetched)
      }
    };
    await note();
    const tabs = await tabTexts(page), foldW = await foldsOn(page, W);
    // a screen's own label (the toy's «Throws»); the folded Explore screens one stop, the select naming the one shown (F3-1)
    const want = [];
    for (const s of viz.screens) {
      if (foldW && s.kind === "explore") { if (!want.includes("fold")) want.push("fold"); } else want.push(tabLabel(s));
    }
    const nameW = foldW ? await foldNames(page, W, exploreScreens) : W;
    const wantT = want.map((w) => (w === "fold" ? foldExp(explore, nameW) : w));
    check(`${tag0} tabs`, tabs.length === wantT.length && wantT.every((w, i) => tabs[i].includes(w)), { tabs, want: wantT });
    const nums = mfE.controls.filter(isNum);
    const sl = await page.evaluate(() => [...document.querySelectorAll(".dm-screen:not([hidden]) .dm-slider")].map((s) => ({ min: s.min, max: s.max, step: s.step })));
    check(`${tag0} explore (site): the sliders' positions are the grid's values only`, sl.length === nums.length
      && sl.every((s, i) => s.min === "0" && Number(s.max) === nums[i].values.length - 1 && s.step === "1"), { sl });
    const flight = (explore.time || "flight") === "flight", axisE = explore.time === "axis";
    const play = async () => {
      if (axisE || explore.time === "none") return;  // an axis screen plays nothing (EX3 F-L1); a static one has no ▶ (EX3 I)
      await page.locator(".dm-screen:not([hidden]) .dm-play").click();
      await until("!X.state.playing && X.state.cur && X.state.cur.launchedAt !== null", 60000);
    };
    const ro = (explore.readouts || [])[0];
    const SX = `({ frames: () => ${X}.point().W.frames, index: () => ${X}.frameIndex() })`;
    if (axisE) {  // EX3 F-L1: the slider over the positions
      await axisChecks(page, `${tag0} explore`, explore.axis, SX);
      // a change of a control opens the new point at its position nearest the one shown
      const c = varied || mfE.controls[0], mid = Math.floor((await page.evaluate(`${X}.point().W.frames.length`)) / 2);
      await setTimeline(page, mid); await settle(page, 30);
      const t0 = await page.evaluate(`${X}.point().W.frames[${X}.frameIndex()].t`);
      const v1 = c.values.find((x) => x !== (mfE.controls.find((q) => q.param === c.param) || c).default) ?? c.values[1];
      await pickTo({ [c.param]: v1 });
      const nr = await page.evaluate(`(() => { const F = ${X}.point().W.frames, d = F.map((f) => Math.abs(f.t - ${t0})), m = Math.min(...d); return { i: ${X}.frameIndex(), want: d.indexOf(m), t: F[${X}.frameIndex()].t }; })()`);
      check(`${tag0} explore: a change of «${c.param}» opens the new point at its position nearest the one shown (F-L1)`, nr.i === nr.want, { t0, ...nr });
      await pickTo({ [c.param]: c.default ?? c.values[0] });
      await page.screenshot({ path: `${SHOTS}/demo_${WORLD}${shot}_explore_axis_${LANG}_${tag0s}.png` });
    } else if (flight && ro) {  // a readout before its event, then the launch
      await settle(page);
      const before = await page.locator(`[data-readout="${ro}"] b`).innerText();
      check(`${tag0} explore: a readout is «—» before its event`, before.trim() === "—", { ro, before });
      await play();
      await settle(page);
      const after = await page.locator(`[data-readout="${ro}"] b`).innerText();
      check(`${tag0} explore: the readout «${ro}» is filled once its event is reached`, /\d/.test(after) && after !== "—", { after });
    } else {
      skip(`${tag0} explore: readouts before and after their event (no readout or not a flight)`);
      await play();
      await settle(page);
      check(`${tag0} explore: ▶ plays the point to its end`, await page.evaluate(`${X}.state.cur.launchedAt !== null`));
      if (!(explore.readouts || []).length) check(`${tag0} explore: no empty readouts box`, await page.evaluate(() => [...document.querySelectorAll(".dm-screen:not([hidden]) .dm-readouts")].every((b) => b.children.length || getComputedStyle(b).display === "none")));
    }
    await page.screenshot({ path: `${SHOTS}/demo_${WORLD}${shot}_explore_${LANG}_${tag0s}.png` });
    if (await page.locator(".dm-screen:not([hidden]) .sch-canvas").count()) await circuitChecks(page, tag0, X, mfE, pickTo, play, W, axisE);  // EX3 F-S
    else skip(`${tag0} circuit: no schematic on this screen`);
    // two more values of the varied control: the earlier shots (or points) stay as traces
    if (explore.traces && varied) {
      const cur = (await page.evaluate(`${X}.values()`))[varied.param];
      const others = varied.values.filter((v) => v !== cur).slice(0, 2);
      for (const v of others) { await pickTo({ [varied.param]: v }); if (flight) await play(); }
      const ntr = await page.evaluate(`${X}.state.traces.length`);
      check(`${tag0} explore: earlier ${flight ? "shots" : "points"} stay as traces (at most ${explore.traces})`, ntr >= 1 && ntr <= explore.traces, { traces: ntr });
    } else skip(`${tag0} explore: traces (none declared)`);
    // an overlay toggles (the first one off by default)
    const ovs = await page.$$eval(".dm-screen:not([hidden]) input[data-overlay]", (a) => a.map((x) => ({ id: x.dataset.overlay, on: x.checked })));
    const ov = ovs.find((o) => !o.on) || ovs[0];
    if (ov) {
      if (W < 1000) await page.locator(".dm-screen:not([hidden]) .dm-overlays > summary").click().catch(() => {});
      const box = page.locator(`.dm-screen:not([hidden]) input[data-overlay="${ov.id}"]`);
      await box.setChecked(!ov.on);
      check(`${tag0} explore: an overlay toggles (${ov.id})`, (await box.isChecked()) === !ov.on);
    } else skip(`${tag0} explore: overlays (none)`);
    await settle(page);
    await page.screenshot({ path: `${SHOTS}/demo_${WORLD}${shot}_explore_traces_${LANG}_${tag0s}.png` });
    // the keyboard (D7): Space on a focused toggle presses it (no playback); → on a focused slider moves the slider
    const tog = mfE.controls.find((c) => !isNum(c));
    if (tog) {
      const cur = (await page.evaluate(`${X}.values()`))[tog.param];
      const other = tog.values.find((v) => v !== cur);
      const btn = page.locator(`.dm-screen:not([hidden]) .dm-ctl[data-param="${tog.param}"] .dm-ctl-seg button[data-value='${JSON.stringify(other)}']`);
      await btn.focus();
      await page.keyboard.press("Space");
      await until(`X.values()[${JSON.stringify(tog.param)}] === ${JSON.stringify(other)}`).catch(() => {});
      const st = await page.evaluate(`({ v: ${X}.values()[${JSON.stringify(tog.param)}], playing: ${X}.state.playing, pressed: document.activeElement.getAttribute("aria-pressed") })`);
      check(`${tag0} explore: Space on a focused toggle presses it, not ▶ (D7)`, st.v === other && !st.playing && st.pressed === "true", st);
      await until(`X.state.refused || (X.point() && X.point().values[${JSON.stringify(tog.param)}] === X.values()[${JSON.stringify(tog.param)}])`).catch(() => {});
      await note();
    }
    if (varied) {
      const sl = page.locator(`.dm-screen:not([hidden]) .dm-ctl[data-param="${varied.param}"] .dm-slider`);
      const v0 = (await page.evaluate(`${X}.values()`))[varied.param];
      const clock0 = await page.evaluate(`${X}.state.clock`);
      await sl.focus();
      await page.keyboard.press(varied.values.indexOf(v0) < varied.values.length - 1 ? "ArrowRight" : "ArrowLeft");
      await until(`X.values()[${JSON.stringify(varied.param)}] !== ${JSON.stringify(v0)}`).catch(() => {});
      const st = await page.evaluate(`({ v: ${X}.values()[${JSON.stringify(varied.param)}], clock: ${X}.state.clock, vt: document.activeElement.getAttribute("aria-valuetext") })`);
      check(`${tag0} explore: → on a focused slider moves it, not the time; it tells its value, not its index (D7, F10)`, st.v !== v0 && st.clock === clock0 && !!st.vt && st.vt.includes(String(st.v).replace(".", LANG === "ru" ? "," : ".")), { v0, ...st });
      await until(`X.point() && X.point().values[${JSON.stringify(varied.param)}] === X.values()[${JSON.stringify(varied.param)}]`).catch(() => {});
      await note();
    }
    // D12: at phone width every control on the screen together with the view and the time bar
    if (W < 1000) {
      const bad = [];
      for (const c of mfE.controls) {
        // scrolled into view as the focus or a tap scrolls it, with the page's scroll padding (the sticky view and time
        // bar; RULES §10 D12): Playwright's scrollIntoViewIfNeeded centres it, under the bar for a tall control (u35's
        // seven coatings in Russian, 279 px)
        await page.evaluate((prm) => document.querySelector(`.dm-screen:not([hidden]) .dm-ctl[data-param="${prm}"]`).scrollIntoView({ block: "nearest" }), c.param);
        await settle(page, 50);
        const vis = await page.evaluate((prm) => {
          const r = (q) => { const e = document.querySelector(`.dm-screen:not([hidden]) ${q}`); if (!e) return null; const b = e.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom) }; };
          return { H: innerHeight, canvas: r(".dm-stage canvas"), ctl: r(`.dm-ctl[data-param="${prm}"]`), bar: r(".dm-bar") };
        }, c.param);
        const inV = (b) => b && b.top >= -1 && b.bottom <= vis.H + 1;
        const overlap = vis.bar && vis.ctl && vis.ctl.bottom > vis.bar.top + 1;
        // a static screen (time "none") has no time bar (W25)
        const barOk = inV(vis.bar) || (explore.time === "none" && vis.bar === null);
        if (!(inV(vis.canvas) && inV(vis.ctl) && barOk) || overlap) bad.push({ param: c.param, ...vis });
      }
      check(`${tag0} explore (phone): each control on the screen together with the view and the time bar (D12)`, !bad.length, { bad });
    }
    // a refused combination: the manifest's first
    if (firstRefused >= 0) {
      const rv = valuesAt(mfE, firstRefused);
      await pickTo(rv);
      await until("!!X.state.refused");
      await settle(page);
      const ref = await page.locator(".dm-screen:not([hidden]) .dm-refusal-side").innerText();
      // a static screen (time "none") has no ▶ at all (W25: S25's Explore, the first world on one)
      const playOff = explore.time === "none" ? (await page.locator(".dm-screen:not([hidden]) .dm-play").count()) === 0
        : await page.locator(".dm-screen:not([hidden]) .dm-play").isDisabled();
      const why = tr(mfE.refusals[mfE.points[firstRefused][2] - 1]).trim();
      check(`${tag0} explore: a refused point says why and ▶ is off`, ref.trim() === why && playOff, { values: rv, ref, want: why });
      await page.screenshot({ path: `${SHOTS}/demo_${WORLD}${shot}_explore_refused_${LANG}_${tag0s}.png` });
    } else skip(`${tag0} explore: a refused point (the grid has none)`);
    // back to the default point, launched
    await pickTo(Object.fromEntries(mfE.controls.map((c) => [c.param, c.default])));
    await until("!X.state.refused");
    await play();
    // the network: only the points shown and their neighbours
    const re = new RegExp(`/atlas/${SID}/p(\\d+)\\.`);
    const pts = reqs.filter((u) => re.test(u)).map((u) => Number(u.match(re)[1]));
    const nb = new Set(shown.flatMap((i) => nbOf(mfE, i)));
    check(`${tag0} explore: only the points shown and their neighbours were fetched`, pts.length > 0 && pts.every((i) => nb.has(i)), { outside: [...new Set(pts)].filter((i) => !nb.has(i)), shown });
    check(`${tag0} explore: no request to the API's live endpoint on the site`, !reqs.some((u) => u.includes("/api/atlas/")));
    // «How we know this is right»: the point's checks
    await openHow(page);
    await settle(page);
    const dr = await page.locator(".dm-drawer-body").innerText();
    const agree = [...Array(200).keys()].some((n) => n > 0 && dr.includes(tr("✓ {n:d} checks agree with the laws", { n })));
    check(`${tag0} explore: the drawer lists the point's checks ✓`, agree && dr.includes(mfE.key), { dr: dr.slice(0, 200) });
    await leftOut(page, `${tag0} explore`, `${X}.point().W`);
    await page.screenshot({ path: `${SHOTS}/demo_${WORLD}${shot}_drawer_${LANG}_${tag0s}.png` });
    await page.keyboard.press("Escape");
    await common(page, `${tag0} explore`, W, errs);
    // switching tabs keeps the state
    const vals = await page.evaluate(`${X}.values()`);
    const other = viz.screens.find((s) => s.id !== SID);
    await goTab(page, other.id);
    await page.waitForFunction((s) => document.querySelector(`.dm-screen[data-screen="${s}"]`) && !document.querySelector(`.dm-screen[data-screen="${s}"]`).hidden, other.id, { timeout: 20000 });
    check(`${tag0} the tab is in the address`, new URL(page.url()).searchParams.get("screen") === other.id);
    await goTab(page, SID);
    await page.waitForFunction((s) => !document.querySelector(`.dm-screen[data-screen="${s}"]`).hidden, SID, { timeout: 20000 });
    check(`${tag0} switching tabs keeps Explore's controls`, JSON.stringify(await page.evaluate(`${X}.values()`)) === JSON.stringify(vals));
    await ctx.close();
  }
  if (!exploreScreens.length) skip(`${tag0} explore (the world has no Explore screen)`);
  // --- EX3 F-L2: the view switch «2D | 3D» (a view that declares MODES) -------------------------------------------------
  {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    await asSite(ctx);
    const first = exploreScreens[0] || viz.screens[0];
    const { page, errs } = await open(ctx, first.id);
    if (first.kind === "explore") await page.waitForFunction((id) => window.__lfExplore && window.__lfExplore[id] && window.__lfExplore[id].point(), first.id, { timeout: 30000 }).catch(() => {});
    await settle(page, 300);
    if (await page.locator(".dm-top .dm-modes").count()) {
      const st = () => page.evaluate(() => {
        const vis = (e) => !!e && !!e.offsetParent && e.getBoundingClientRect().width > 0 && e.getBoundingClientRect().height > 0;
        const scr = document.querySelector(".dm-screen:not([hidden])");
        const c2 = [...scr.querySelectorAll(".dm-stage canvas")].find((c) => !c.closest(".s3d")), c3 = scr.querySelector(".dm-stage .s3d canvas");
        const r = document.querySelector(".dm-modes").getBoundingClientRect();
        return { view: new URL(location.href).searchParams.get("view"), screen: scr.dataset.screen, d2: vis(c2), d3: vis(c3), inBar: r.right <= innerWidth + 0.5 && r.width > 0,
          on: [...document.querySelectorAll(".dm-modes button")].filter((b) => b.getAttribute("aria-pressed") === "true").map((b) => b.dataset.mode) };
      });
      const shownScreen = (id) => page.waitForFunction((s) => document.querySelector(`.dm-screen[data-screen="${s}"]`) && !document.querySelector(`.dm-screen[data-screen="${s}"]`).hidden, id, { timeout: 20000 });
      const s0 = await st();
      check(`${tag0} F-L2: the view switch «2D | 3D» in the top bar; 2D at first (the 2-D view shown, no &view)`, s0.on.join() === "2d" && s0.d2 && !s0.d3 && s0.view === null && s0.inBar, s0);
      await page.locator('.dm-modes button[data-mode="3d"]').click();
      await settle(page, 400);
      const s1 = await st();
      check(`${tag0} F-L2: 3D: the 3-D view shown, the 2-D one hidden, &view=3d in the address`, s1.on.join() === "3d" && !s1.d2 && s1.d3 && s1.view === "3d", s1);
      await page.screenshot({ path: `${SHOTS}/demo_${WORLD}_view3d_${LANG}_${tag0}.png` });
      const X = `(window.__lfExplore || {})[${JSON.stringify(first.id)}]`, mfF = mfOf[first.id];
      if (first.kind === "explore" && mfF) {  // another point: the choice stays
        const c = mfF.controls[0], cur = await page.evaluate(`${X}.values()[${JSON.stringify(c.param)}]`), v = c.values.find((x) => x !== cur);
        await choose(page, c, v);
        await page.waitForFunction(`(() => { const X = ${X}; return X.point() && X.point().values[${JSON.stringify(c.param)}] === ${JSON.stringify(v)}; })()`, null, { timeout: 15000 }).catch(() => {});
        await settle(page, 300);
        const s2 = await st();
        check(`${tag0} F-L2: another point keeps the 3-D view`, s2.on.join() === "3d" && s2.d3 && !s2.d2 && s2.view === "3d", s2);
      }
      if (lab) {
        await goTab(page, lab.id);
        await shownScreen(lab.id);
        await settle(page, 400);
        const s3 = await st();
        check(`${tag0} F-L2: Lab work keeps the 3-D view, the address too`, s3.screen === lab.id && s3.on.join() === "3d" && s3.d3 && !s3.d2 && s3.view === "3d", s3);
      }
      await page.reload();
      await shownScreen(lab ? lab.id : first.id);
      await settle(page, 600);
      const s4 = await st();
      check(`${tag0} F-L2: a reload with &view=3d opens the 3-D view`, s4.on.join() === "3d" && s4.d3 && !s4.d2, s4);
      await page.locator('.dm-modes button[data-mode="2d"]').click();
      await settle(page, 300);
      const s5 = await st();
      check(`${tag0} F-L2: 2D again: the 2-D view shown, the address without &view`, s5.on.join() === "2d" && s5.d2 && !s5.d3 && s5.view === null, s5);
      await common(page, `${tag0} F-L2`, W, errs);
    } else skip(`${tag0} F-L2: the view switch (the view declares no MODES)`);
    await ctx.close();
  }
  // --- EX2b F3-1: the Explore screens folded into a select (more than five tabs, or below 1000 px with two or more) ----
  if (exploreScreens.length >= 2) {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    await asSite(ctx);
    const [e1, e2] = exploreScreens, non = viz.screens.find((s) => s.kind !== "explore");
    const { page, errs } = await open(ctx, e1.id);
    const state = () => page.evaluate(() => {
      const f = document.querySelector(".dm-top select.dm-fold"), r = f && f.getBoundingClientRect(), bar = document.querySelector(".dm-top .dm-tabs").getBoundingClientRect();
      return { has: !!f, shown: !!f && !f.hidden && !!f.offsetParent, value: f ? f.value : null, on: !!f && f.classList.contains("on"),
        text: f && f.selectedIndex >= 0 ? f.options[f.selectedIndex].text : null, options: f ? [...f.options].filter((o) => !o.hidden).map((o) => [o.value, o.text]) : [],
        exTabs: [...document.querySelectorAll(".dm-top button.dm-tab")].filter((b) => !b.hidden && b.offsetParent && b.closest(".dm-tabs")).map((b) => b.dataset.screen),
        inBar: !r || (r.left >= bar.left - 1 && r.right <= bar.right + 1 && r.right <= innerWidth), screen: new URL(location.href).searchParams.get("screen"),
        compact: document.querySelector(".dm-top").dataset.compact };
    });
    let st = await state();
    const compact0 = st.compact;
    const mFold = await measuredFold(page), fold = folds(W) || mFold, exIds = exploreScreens.map((s) => s.id);
    check(`${tag0} I-F: a fold by the measurement only where the rule keeps the tabs (1000 px or more)`, !mFold || (!folds(W) && W >= 1000), { mFold });
    check(`${tag0} F3-1: the Explore screens ${fold ? "fold into the select" : "keep their tabs"} at ${W} px (${viz.screens.length} tabs, ${exploreScreens.length} Explore)`,
      st.has && st.shown === fold && (fold ? !st.exTabs.some((x) => exIds.includes(x)) : exIds.every((x) => st.exTabs.includes(x))), st);
    if (fold) {
      const nameW = await foldNames(page, W, exploreScreens), wantOpts = exploreScreens.map((s) => [s.id, `◎ ${foldExp(s, nameW)}`]);
      check(`${tag0} F3-1: the select's options name every Explore screen in the language («Explore: Throws»; below 1000 px, and where one would be cut, «Throws»)`, JSON.stringify(st.options) === JSON.stringify(wantOpts), { got: st.options, want: wantOpts });
      check(`${tag0} F3-1: the select shows the Explore screen open, accented, inside the bar`, st.value === e1.id && st.on && st.text === `◎ ${foldExp(e1, nameW)}` && st.inBar, st);
      await page.selectOption(".dm-top select.dm-fold", e2.id);
      await page.waitForFunction((s) => !document.querySelector(`.dm-screen[data-screen="${s}"]`)?.hidden, e2.id, { timeout: 20000 }).catch(() => {});
      st = await state();
      check(`${tag0} F3-1: choosing an option opens that screen (the address follows)`, st.screen === e2.id && st.value === e2.id && st.on, st);
      // the name shown is whole, every screen's (AB3 S30 (s6): only the second screen's was measured, and six Russian names
      // were cut on a phone): its text in the select's type fits the select's box, and the type is 12 px or more
      const nameCut = () => page.evaluate(() => { const f = document.querySelector(".dm-top select.dm-fold"), c = document.createElement("canvas").getContext("2d");
        c.font = getComputedStyle(f).font; const cs = getComputedStyle(f), text = c.measureText(f.options[f.selectedIndex].text).width;
        const box = f.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) - 16, px = parseFloat(cs.fontSize);
        return text <= box && px >= 12 ? [] : [{ name: f.options[f.selectedIndex].text, text, box, px }]; });
      const cut = [];
      for (const s of [...exploreScreens.filter((x) => x.id !== e2.id), e2]) {
        await page.selectOption(".dm-top select.dm-fold", s.id);
        await page.waitForFunction((id) => !document.querySelector(`.dm-screen[data-screen="${id}"]`)?.hidden, s.id, { timeout: 20000 }).catch(() => {});
        cut.push(...await nameCut());
      }
      if (non) {
        await page.locator(`.dm-tab[data-screen="${non.id}"]`).click();
        await page.waitForFunction((s) => !document.querySelector(`.dm-screen[data-screen="${s}"]`)?.hidden, non.id, { timeout: 20000 }).catch(() => {});
        cut.push(...await nameCut());
        st = await state();
        check(`${tag0} F3-1: on another screen the select reads «◎ Explore» (« · new» with a new screen in it), not accented`,
          st.screen === non.id && st.value === "" && !st.on && st.text === `◎ ${tr("Explore")}${newMark(exploreScreens.some(newScreen))}`, st);
        // the tabs' arrows: from the tab before the fold, → reaches the select and opens the Explore screen last shown
        const ids = viz.screens.map((s) => s.id), before = ids.slice(0, ids.indexOf(e1.id)).reverse().map((id) => viz.screens.find((s) => s.id === id)).find((s) => s.kind !== "explore");
        if (before) {
          await page.locator(`.dm-tab[data-screen="${before.id}"]`).focus();
          await page.keyboard.press("ArrowRight");
          await page.waitForFunction((s) => !document.querySelector(`.dm-screen[data-screen="${s}"]`)?.hidden, e2.id, { timeout: 20000 }).catch(() => {});
          st = await state();
          const foc = await page.evaluate(() => document.activeElement && document.activeElement.classList.contains("dm-fold"));
          check(`${tag0} F3-1: → on the tab before reaches the select and opens the Explore screen last shown`, foc && st.screen === e2.id && st.value === e2.id, { foc, ...st });
        } else skip(`${tag0} F3-1: → into the select (no tab before the Explore screens)`);
      }
      check(`${tag0} F3-1: every name in the select is shown whole (not cut with an ellipsis), in 12 px or more`, !cut.length, { cut });
      if (non && W >= 1000) {  // Chromium kept the select as wide as the long names where another screen was open first
        const o = await open(ctx, non.id);
        await settle(o.page);
        const c = await o.page.evaluate(() => document.querySelector(".dm-top").dataset.compact);
        check(`${tag0} F3-1: the bar puts the same buttons away on «${non.id}» as on an Explore screen (${c})`, c === compact0, { c, compact0 });
        await o.page.close();
      }
      await page.screenshot({ path: `${SHOTS}/demo_${WORLD}_fold_${LANG}_${tag0}.png` });
      await page.locator(".dm-top select.dm-fold").screenshot({ path: `${SHOTS}/demo_${WORLD}_fold_select_${LANG}_${tag0}.png` });
    }
    // the fold follows the viewport's width: across 1000 px it appears or goes (since 2026-12-05 in every world: the
    // number of tabs no longer folds at 1000 px or more; the measurement may still fold there)
    {
      const W2 = W < 1000 ? 1280 : 390;
      await page.setViewportSize({ width: W2, height: H });
      await settle(page);
      st = await state();
      const f2 = await foldsOn(page, W2);
      check(`${tag0} F3-1: at ${W2} px the fold ${f2 ? "appears" : "goes"} as the width changes`, st.shown === f2 && (f2 ? !st.exTabs.some((x) => exIds.includes(x)) : exIds.every((x) => st.exTabs.includes(x))), st);
      await page.setViewportSize({ width: W, height: H });
      await settle(page);
    }
    await common(page, `${tag0} F3-1`, W, errs);
    await ctx.close();
  } else skip(`${tag0} F3-1: the fold of the Explore screens (the world has fewer than two)`);
  // --- Explore on the server: snapping near a detent, an off-grid value computed live ----------------------------------
  for (const [ei, explore] of exploreScreens.entries()) {
    const SID = explore.id, mfE = mfOf[SID], varied = variedOf(mfE), firstRefused = mfE ? mfE.points.findIndex((p) => p[2] >= 1) : -1;
    if (!varied) continue;
    const tag0 = ei ? `${tag0s} «${SID}»` : tag0s;
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const { page, errs, reqs } = await open(ctx, SID);
    const X = `(window.__lfExplore || {})[${JSON.stringify(SID)}]`;
    const until = (body, timeout = 15000) => page.waitForFunction(`(() => { const X = ${X}; return ${body}; })()`, null, { timeout });
    await until("X && X.point()", 30000);
    const setSlider = (param, v) => page.evaluate(([p, x]) => {
      const s = document.querySelector(`.dm-screen:not([hidden]) .dm-ctl[data-param="${p}"] .dm-slider`);
      s.value = String(x); s.dispatchEvent(new Event("input")); s.dispatchEvent(new Event("change"));
    }, [param, v]);
    const P = JSON.stringify(varied.param), vs = varied.values;
    const k = vs.length > 2 ? 1 : 0, gap = vs[k + 1] - vs[k];
    await setSlider(varied.param, vs[k] + 0.05 * gap);
    await until(`X.point().values[${P}] === ${vs[k]}`);
    check(`${tag0} explore (server): a value near a detent snaps to it`, (await page.evaluate(`${X}.point().live`)) === false);
    // D7 on a server too (review R2-P F2): the arrows and PageUp / PageDown on a focused slider go to the next or the
    // previous detent (a fine step of 1/20 of the smallest gap snapped back to the same detent: the keys never moved it)
    {
      const sl = page.locator(`.dm-screen:not([hidden]) .dm-ctl[data-param="${varied.param}"] .dm-slider`);
      const v0 = await page.evaluate(`${X}.values()[${P}]`), k0 = vs.indexOf(v0), up = k0 < vs.length - 1;
      const want = vs[up ? k0 + 1 : k0 - 1];
      await sl.focus();
      await page.keyboard.press(up ? "ArrowRight" : "ArrowLeft");
      await until(`X.values()[${P}] === ${want} && X.point() && X.point().values[${P}] === ${want}`, 15000).catch(() => {});
      const st1 = await page.evaluate(`({ v: ${X}.values()[${P}], shown: ${X}.point().values[${P}], live: ${X}.point().live, focus: document.activeElement === document.querySelector('.dm-screen:not([hidden]) .dm-ctl[data-param=${P}] .dm-slider') })`);
      await page.keyboard.press(up ? "PageDown" : "PageUp");
      await until(`X.values()[${P}] === ${v0} && X.point() && X.point().values[${P}] === ${v0}`, 15000).catch(() => {});
      const st2 = await page.evaluate(`({ v: ${X}.values()[${P}], shown: ${X}.point().values[${P}], live: ${X}.point().live })`);
      check(`${tag0} explore (server): → / ← and PageUp / PageDown on a focused slider go to the next detent, the atlas's point (D7, R2-P F2)`,
        st1.v === want && st1.shown === want && !st1.live && st1.focus && st2.v === v0 && st2.shown === v0 && !st2.live, { v0, want, st1, st2 });
    }
    // «Another sample» (time "buildup", a server): its reply is shown only when it is still the one asked for (review
    // R2-P F3: a late reply replaced a later pick of the slider)
    const anotherB = page.locator(".dm-screen:not([hidden]) .dm-side button").filter({ hasText: tr("Another sample") });
    if ((explore.time === "buildup") && await anotherB.count()) {
      let slow = true, posted = 0;
      const routeRe = new RegExp(`/api/atlas/${WORLD}/${SID}/point`);
      await page.route(routeRe, async (route) => { if (slow) { slow = false; await sleep(4000); } await route.continue(); });
      const answered = new Promise((res) => page.on("response", (r) => { if (routeRe.test(r.url())) { posted++; res(); } }));
      const v0 = await page.evaluate(`${X}.values()[${P}]`), k0 = vs.indexOf(v0);
      const other = vs[k0 > 0 ? k0 - 1 : k0 + 1];
      await anotherB.click();
      await sleep(300);
      await detent(page, varied.param, vs.indexOf(other)).click();
      await until(`X.point() && X.point().values[${P}] === ${other}`, 20000).catch(() => {});
      await Promise.race([answered, sleep(120000)]);
      await settle(page, 600);
      const st = await page.evaluate(`({ v: ${X}.values()[${P}], shown: ${X}.point().values[${P}], live: ${X}.point().live })`);
      check(`${tag0} explore (server): a late «Another sample» reply does not replace a later pick (R2-P F3)`, posted >= 1 && st.v === other && st.shown === other && !st.live, { other, posted, st });
      await page.unroute(routeRe);
    } else skip(`${tag0} explore (server): «Another sample» (time not "buildup")`);
    // an off-grid value half-way between two detents, as the slider takes it: a range input holds its min plus a whole
    // number of steps (the fine step, 1/20 of the smallest gap, from the lowest value: u34's q 0.02 is 0.0199 there),
    // and the player names a value off the grid to 3 significant digits (explore.js valueOf; W34b)
    await setSlider(varied.param, Number((vs[k] + 0.5 * gap).toPrecision(3)));
    const off = await page.evaluate((p) => Number(Number(document.querySelector(`.dm-screen:not([hidden]) .dm-ctl[data-param="${p}"] .dm-slider`).value).toPrecision(3)), varied.param);
    // the wait follows the atlas's own measured cost (its index: cpu_s over its points; the server's limit is three times
    // it, atlas_live.point_cpu_s): S36's strip ~2 min a point; a screen whose point costs more than 4 min of CPU (u45's
    // «Inverter» ~7 min at the switch level) is not computed live here, and says so (EX3 step I)
    const ae = index.atlases.find((a) => a.id === explore.atlas) || {}, cpuPt = ae.points ? (ae.cpu_s || 0) / ae.points : 0;
    let live = false;
    if (cpuPt > 240) skip(`${tag0} explore (server): an off-grid value computed live (a point of this atlas takes ${Math.round(cpuPt)} s of CPU)`);
    else {
      try {
        await until(`X.point() && X.point().live && X.point().values[${P}] === ${off}`, Math.min(300000, Math.max(90000, (1.5 * cpuPt + 30) * 1000)));
        live = true;
      } catch (e) { live = false; }
      check(`${tag0} explore (server): an off-grid value (${varied.param} ${off}) is computed live`, live && reqs.some((u) => u.includes(`/api/atlas/${WORLD}/${SID}/point`)), { cpuPt: Math.round(cpuPt) });
    }
    if (live) {
      if (explore.time !== "axis" && explore.time !== "none") await page.locator(".dm-screen:not([hidden]) .dm-play").click();  // an axis or a static screen plays nothing
      await until("!X.state.playing", 60000);
      await openHow(page);
      await settle(page);
      const dr = await page.locator(".dm-drawer-body").innerText();
      const lp = await page.evaluate(`({ key: ${X}.point().key, code: ${X}.point().code, made: ${X}.point().made, source: ${X}.point().source })`);
      check(`${tag0} explore (server): the passport says «computed live», with the point's own key, code and time with its zone (D13)`,
        dr.includes(tr("Computed live on this server at {at}.", { at: "" }).replace(/\.$/, "").trim().split(" ").slice(0, 3).join(" ")) && !!lp.key && dr.includes(lp.key)
        && (!lp.code || dr.includes(lp.code)) && /UTC/.test(dr), { dr: dr.slice(0, 400), lp });
      await page.screenshot({ path: `${SHOTS}/demo_${WORLD}_${SID}_explore_live_${LANG}_${tag0s}.png` });
      await page.keyboard.press("Escape");
    }
    // a refused point on the server too: the manifest's first
    if (firstRefused >= 0) {
      const rv = valuesAt(mfE, firstRefused);
      for (const c of mfE.controls) {
        if ((await page.evaluate(`${X}.values()`))[c.param] === rv[c.param]) continue;
        if (isNum(c)) await setSlider(c.param, rv[c.param]); else await choose(page, c, rv[c.param]);
        await until(`X.values()[${JSON.stringify(c.param)}] === ${JSON.stringify(rv[c.param])}`);
      }
      await until("!!X.state.refused", 20000);
      check(`${tag0} explore (server): a refused point says why`, (await page.locator(".dm-screen:not([hidden]) .dm-refusal-side").innerText()).length > 10);
    }
    await common(page, `${tag0} explore (server)`, W, errs);
    await ctx.close();
  }
  // --- Watch -------------------------------------------------------------------------------------------------------
  if (watchScr) {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    await asSite(ctx);
    const { page, errs } = await open(ctx, watchScr.id);
    await page.waitForFunction(() => window.__lfWatch && window.__lfWatch.state.story, null, { timeout: 20000 });
    const caps = await page.evaluate(() => window.__lfWatch.state.story.captions.map((c) => ({ step: c.step, text: c.text, n: c.n })));
    const n = await page.evaluate(() => window.__lfWatch.state.story.steps.length);
    const s0 = await page.evaluate(() => window.__lfWatch.step());
    const hold0 = await page.evaluate(() => (window.__lfWatch.state.story.captions.find((c) => c.step === 0 && c.hold) || {}).hold || 0);
    if (hold0) {  // the first caption's hold: the story waits at its start; ❚❚ then ▶ go on at once (F12)
      await sleep(Math.min(600, 400 * hold0));
      const held = await page.evaluate(() => window.__lfWatch.step());
      await page.locator(".dm-screen:not([hidden]) .dm-play").click();
      await page.locator(".dm-screen:not([hidden]) .dm-play").click();
      await sleep(400);
      const after = await page.evaluate(() => ({ k: window.__lfWatch.step(), btn: document.querySelector(".dm-screen:not([hidden]) .dm-play").textContent }));
      check(`${tag0} watch: the first caption's hold keeps the start; ▶ during it goes on at once`, held === 0 && after.k > 0 && after.btn === "❚❚", { held, after, hold0 });
    } else await sleep(800);
    const s1 = await page.evaluate(() => window.__lfWatch.step());
    check(`${tag0} watch: the recording plays from its start`, s1 > s0, { s0, s1 });
    const capNow = async () => (await page.locator(".dm-screen:not([hidden]) .dm-caption").innerText()).trim();
    check(`${tag0} watch: at least three captions, the first shown at the start`, caps.length >= 3 && caps[0].step === 0, { n: caps.length });
    const ticks = page.locator(".dm-screen:not([hidden]) .dm-tick");
    check(`${tag0} watch: a chapter tick per caption on the timeline`, (await ticks.count()) === caps.length);
    for (const [k, c] of caps.entries()) {
      await ticks.nth(k).click({ force: true });
      await settle(page, 100);
      const got = await capNow();
      check(`${tag0} watch: the caption as of chapter ${k}`, got === tr(c.text).trim(), { got, want: tr(c.text) });
      if (k === 1) await page.screenshot({ path: `${SHOTS}/demo_${WORLD}_watch_${LANG}_${tag0}.png` });
    }
    // the cursor just before caption 1: caption 0; ◀◀ from the end goes to the last caption's frame
    await page.evaluate((k) => { const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); s.value = String(k); s.dispatchEvent(new Event("input")); }, caps[1].step - 1);
    await settle(page, 100);
    check(`${tag0} watch: before a caption's frame, the earlier caption`, (await capNow()) === tr(caps[0].text).trim());
    await page.evaluate((k) => { const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); s.value = String(k); s.dispatchEvent(new Event("input")); }, n - 1);
    await page.locator(".dm-screen:not([hidden]) .dm-chap").first().click();
    await settle(page, 100);
    const m = caps.length;
    check(`${tag0} watch: ◀◀ goes to the previous caption`, (await page.evaluate(() => window.__lfWatch.step())) === caps[m - 1].step);
    await page.locator(".dm-screen:not([hidden]) .dm-chap").first().click();
    await settle(page, 100);
    check(`${tag0} watch: ◀◀ again, the one before`, (await page.evaluate(() => window.__lfWatch.step())) === caps[m - 2].step);
    await page.locator(".dm-screen:not([hidden]) .dm-chap").nth(1).click();
    await settle(page, 100);
    check(`${tag0} watch: ▶▶ goes to the next caption`, (await page.evaluate(() => window.__lfWatch.step())) === caps[m - 1].step);
    // the time label: the world's time and the playback factor (integrator D8)
    const tl = (await page.locator(".dm-screen:not([hidden]) .dm-time").innerText()).trim();
    check(`${tag0} watch: the time label states the world's time and the playback factor`, tl.startsWith(tr("world {t}", { t: "" }).trim())
      && [tr("real time"), tr("slow motion ×{k}", { k: "" }), tr("sped up ×{k}", { k: "" })].some((x) => tl.includes(x.trim())), { tl });
    // the label as Explore's (EX2 §5 F12), read back against the frame shown: at the start, each caption, the end, at
    // normal speed and at «slow»
    const bad = [], seen = [];
    for (const rate of [1, 0.25]) {
      await page.locator(`.dm-screen:not([hidden]) .dm-speed [data-rate="${rate}"]`).click();
      for (const k of [...new Set([0, ...caps.map((c) => c.step), n - 1])]) {
        await page.evaluate((j) => { const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); s.value = String(j); s.dispatchEvent(new Event("input")); }, k);
        await settle(page, 30);
        const lab = (await page.locator(".dm-screen:not([hidden]) .dm-time").innerText()).trim();
        const st = await page.evaluate(() => {
          const V = window.__lfWatch.state, S = V.story, k = window.__lfWatch.step(), { w, i } = S.steps[k], F = S.worlds[w].frames;
          const a = Math.max(0, i - 3), b = Math.min(F.length - 1, i + 3), e = V.rec.entry;
          const fps = (e.fps || 20) / Math.max(1, e.frame_stride || 1);
          return { k, tt: F[i].t, units: (S.worlds[w].header || {}).units || null, r: b > a ? ((F[b].t - F[a].t) / (b - a)) * fps * V.rate : null };
        });
        const why = watchLabelWrong(lab, st, schoolUi);
        if (why) bad.push({ k, rate, lab, why, tt: st.tt, r: st.r });
        if (seen.length < 6) seen.push(lab);
      }
    }
    await page.locator('.dm-screen:not([hidden]) .dm-speed [data-rate="1"]').click();
    check(`${tag0} watch: the time label as Explore's: the frame's world time on its scale, the factor in powers of ten, normal and slow (EX2 F12)`,
      bad.length === 0, { bad: bad.slice(0, 4), seen });
    // a caption's hold stops the playback there; ❚❚ then ▶ during the hold go on at once (review EX1-screens F12)
    const hc = await page.evaluate(() => window.__lfWatch.state.story.captions.find((c) => c.hold && c.step > 0));
    if (hc) {
      await page.evaluate((k) => { const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); s.value = String(Math.max(0, k - 3)); s.dispatchEvent(new Event("input")); }, hc.step);
      await page.locator(".dm-screen:not([hidden]) .dm-play").click();
      await page.waitForFunction((k) => window.__lfWatch.step() === k, hc.step, { timeout: 10000 });
      await sleep(Math.min(600, 500 * hc.hold));
      const held = await page.evaluate(() => window.__lfWatch.step());
      await page.locator(".dm-screen:not([hidden]) .dm-play").click();  // ❚❚
      await page.locator(".dm-screen:not([hidden]) .dm-play").click();  // ▶
      await sleep(400);
      const after = await page.evaluate(() => ({ k: window.__lfWatch.step(), playing: window.__lfWatch.state.playing, btn: document.querySelector(".dm-screen:not([hidden]) .dm-play").textContent }));
      check(`${tag0} watch: a hold stops at its caption; ▶ during the hold goes on at once, the button says so`, held === hc.step && after.playing && after.k > hc.step && after.btn === "❚❚", { held, after, at: hc.step, hold: hc.hold });
    } else skip(`${tag0} watch: a caption's hold (none declared)`);
    await openHow(page);
    await settle(page);
    await leftOut(page, `${tag0} watch`, "(() => { const S = window.__lfWatch.state.story; return S.worlds[S.steps[window.__lfWatch.step()].w]; })()");
    await page.keyboard.press("Escape");
    await common(page, `${tag0} watch`, W, errs);
    await ctx.close();
  } else skip(`${tag0} watch (the world has no Watch screen)`);
  // review R2-P F10: «More recordings»: only the latest choice is played (a slow earlier one arriving later is not), and
  // a recording that cannot be loaded says so (a 503 left «loading the recording…» for ever, with an uncaught error)
  if (watchScr && (watchScr.more || []).length) {
    const ids = [watchScr.recording, ...watchScr.more].filter((id) => index.recordings.some((r) => r.id === id));
    const fileOf = (id) => index.recordings.find((r) => r.id === id).file;
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    await asSite(ctx);
    const { page, errs } = await open(ctx, watchScr.id);
    await page.waitForFunction(() => window.__lfWatch && window.__lfWatch.state.story, null, { timeout: 20000 });
    const slowId = ids[1], fastId = ids.length > 2 ? ids[2] : ids[0];
    const reSlow = new RegExp(esc(fileOf(slowId)) + "$");
    await page.route(reSlow, async (route) => { await sleep(3000); await route.continue(); });
    const sel = page.locator(".dm-screen:not([hidden]) select.dm-more");
    await sel.selectOption(slowId);
    await sleep(200);
    await sel.selectOption(fastId);
    await sleep(4500);
    const st = await page.evaluate(() => ({ rec: window.__lfWatch.state.rec && window.__lfWatch.state.rec.id, sel: document.querySelector(".dm-screen:not([hidden]) select.dm-more").value, story: !!window.__lfWatch.state.story }));
    check(`${tag0} watch: «More recordings»: a slow earlier choice does not replace a later one (R2-P F10)`, st.rec === fastId && st.sel === fastId && st.story, { slowId, fastId, st });
    await page.unroute(reSlow);
    await page.route(reSlow, (route) => route.fulfill({ status: 503, body: "busy" }));
    await sel.selectOption(slowId);
    await sleep(1500);
    const cap = (await page.locator(".dm-screen:not([hidden]) .dm-caption").innerText()).trim();
    const pageErrs = errs.filter((e) => !e.includes("Failed to load resource"));  // (the browser's own line about the 503)
    check(`${tag0} watch: a recording that cannot be loaded says so, no page error (R2-P F10)`, cap !== tr("loading the recording…") && cap.includes("503") && pageErrs.length === 0, { cap, errs });
    await ctx.close();
  } else skip(`${tag0} watch: «More recordings» (none)`);
  // review R2-P F4: Lab work opens when this browser refuses its storage (blocked site data, a sandboxed frame: reading
  // the global localStorage throws)
  if (lab && W === SIZES[0][0]) {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    await ctx.addInitScript(() => { Object.defineProperty(window, "localStorage", { configurable: true, get() { throw new DOMException("The operation is insecure.", "SecurityError"); } }); });
    await asSite(ctx);
    const page = await ctx.newPage();
    const errs = [];
    page.on("pageerror", (e) => errs.push(e.message.slice(0, 200)));
    await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=${lab.id}`));
    let opened = true;
    try { await page.waitForFunction(() => window.__lfLab && window.__lfLab.step() && window.__lfLab.step().cur, null, { timeout: 20000 }); } catch (e) { opened = false; }
    const txt = await page.locator("body").innerText();
    check(`${tag0} lab: opens without this browser's storage (R2-P F4)`, opened && !txt.includes(tr("This screen could not be opened: {why}", { why: "" }).replace(/[.:]\s*$/, "").trim().slice(0, 20)) && !errs.length, { opened, errs, txt: txt.slice(0, 160) });
    await ctx.close();
  }
  // --- Lab work ------------------------------------------------------------------------------------------------------
  // every step (review EX1-screens F19): the race of two picks (integrator D6), the keyboard (D7), one row per set-up
  // (D5), the manual stopwatch on the wall clock (F5), each law's own plot checked ✓ and another plot refused (D4), at
  // 390 px «Measure» and the view on the screen together (D12)
  if (lab) {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    await asSite(ctx);
    const { page, errs } = await open(ctx, lab.id);
    const LB = (body, timeout = 15000) => page.waitForFunction(`(() => { const s = window.__lfLab && window.__lfLab.step(); return ${body}; })()`, null, { timeout });
    await LB("s && s.cur", 20000);
    const msgNow = async () => (await page.locator(".dm-screen:not([hidden]) .dm-msg").innerText()).trim();
    await page.locator(".dm-measure").click();
    const msg0 = await msgNow();
    if (lab.steps[0].time === "axis") {  // EX3 F-L1: nothing to launch; «Measure» reads at the position shown
      const n0 = await page.evaluate(() => window.__lfLab.rows().length);
      check(`${tag0} lab: on an axis step «Measure» reads at the position shown, nothing to launch first (F-L1)`, n0 === 1 && msg0 === tr("Measured: row {n:d}", { n: 1 }), { msg0, n0 });
      await page.locator(".dm-del").last().click();
    } else check(`${tag0} lab: «Measure» before the landing says there is nothing to measure yet`, msg0.includes(tr("Nothing to measure yet: “{what}” has not been reached at this moment", { what: "" }).slice(0, 12)), { msg0 });
    const toEnd = async () => { await settle(page, 30); await page.evaluate(() => { const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); s.value = s.max; s.dispatchEvent(new Event("input")); }); await settle(page, 50); };
    const pickAndWait = async (c, v) => {  // a slider's detent, or a select's button (a compound control's values)
      if (await page.evaluate((p) => window.__lfLab.step().values[p], c.param) !== v) await choose(page, c, v);
      await LB(`s.cur && s.cur.pt.values[${JSON.stringify(c.param)}] === ${JSON.stringify(v)} && !s.pending`);
    };
    for (const [k, st] of lab.steps.entries()) {
      const tagS = `${tag0} lab part ${k + 1}`;
      if (k > 0) { await page.locator(".dm-steps button").nth(k).click(); await LB(`s && s.step.id === ${JSON.stringify(st.id)} && s.cur`); }
      const entryS = index.atlases.find((a) => a.id === st.atlas);
      const mf = await get(`/recordings/${WORLD}/${entryS.file}`);
      const lc = mf.controls[0], all = lc.values;
      const manual = st.instruments.some((id) => (lab.instruments[id] || {}).manual);
      check(`${tagS}: a manual stopwatch refuses «slow»`, (await page.locator('.dm-screen:not([hidden]) .dm-speed [data-rate="0.25"]').isDisabled()) === manual);
      if (k === 0 && all.length >= 5 && isNum(lc)) {  // D6: a slow reply of an earlier pick is not applied; «Measure» waits for the set-up
        const d = all.indexOf(lc.default ?? all[0]);
        const far = [...all.keys()].filter((j) => Math.abs(j - d) > 2).sort((a, b) => Math.abs(b - d) - Math.abs(a - d));
        const A = far[0], B = far.find((j) => Math.abs(j - A) > 1);
        if (B !== undefined) {
          // the point's index with the step's other controls at their current values (a step with several controls)
          const cur = await page.evaluate(() => ({ ...window.__lfLab.step().values }));
          const pA = flat(mf, { ...cur, [lc.param]: all[A] });
          await page.route(new RegExp(`/atlas/${st.atlas.replace(".", "\\.")}/p${pA}\\.`), async (route) => { await sleep(2500); await route.continue(); });
          await detent(page, lc.param, A).click();
          await sleep(150);
          const pending = await page.locator(".dm-measure").isDisabled();
          await detent(page, lc.param, B).click();
          await LB(`s.cur && s.cur.pt.values[${JSON.stringify(lc.param)}] === ${JSON.stringify(all[B])}`);
          await sleep(3000);
          const after = await page.evaluate((p) => { const s = window.__lfLab.step(); return { slider: s.values[p], shown: s.cur.pt.values[p] }; }, lc.param);
          check(`${tagS}: a slower reply of an earlier pick is not shown; «Measure» waited for the set-up (D6)`, pending && after.slider === all[B] && after.shown === all[B], { pending, after });
          await page.unroute(new RegExp(`/atlas/${st.atlas.replace(".", "\\.")}/p${pA}\\.`));
        }
      }
      // the keyboard (D7): the arrows on a focused slider move it and do not launch; Space on a focused «Measure» measures
      if (k === 0 && isNum(lc)) {
        const slider = page.locator(`.dm-screen:not([hidden]) .dm-ctl[data-param="${lc.param}"] .dm-slider`);
        const before = await page.evaluate((p) => { const s = window.__lfLab.step(); return { v: s.values[p], launched: s.cur.launchedAt }; }, lc.param);
        await slider.focus();
        await page.keyboard.press(all.indexOf(before.v) < all.length - 1 ? "ArrowRight" : "ArrowLeft");
        await LB(`s.values[${JSON.stringify(lc.param)}] !== ${JSON.stringify(before.v)} && s.cur && s.cur.pt.values[${JSON.stringify(lc.param)}] === s.values[${JSON.stringify(lc.param)}]`).catch(() => {});
        const moved = await page.evaluate((p) => { const s = window.__lfLab.step(); return { v: s.values[p], launched: s.cur.launchedAt, playing: window.__lfLab.state.playing }; }, lc.param);
        check(`${tagS}: → on a focused slider moves the slider, not the time (D7)`, moved.v !== before.v && moved.launched === null && !moved.playing, { before, moved });
      }
      // the manual stopwatch: launched with the flight, on the wall clock; pause refused while it runs (F5)
      if (manual) {
        await page.locator(".dm-screen:not([hidden]) .dm-play").click();
        await sleep(200);
        await page.evaluate(() => document.activeElement && document.activeElement.blur());
        await page.keyboard.press("Space");
        const refusedPause = await msgNow();
        const stillPlaying = await page.evaluate(() => window.__lfLab.state.playing || (window.__lfLab.step().sw && window.__lfLab.step().sw.running));
        await sleep(600);
        await page.locator(".dm-screen:not([hidden]) .dm-sw-btn").click();
        const sw = await page.evaluate(() => window.__lfLab.step().sw);
        check(`${tagS}: the stopwatch runs on the wall clock; a pause is refused while it runs (F5)`, refusedPause.length > 10 && stillPlaying && sw && sw.stopped && sw.t >= 0.7, { refusedPause, sw });
        // a step with a manual stopwatch plays in real time: as long as its point (S12's pendulums: ten periods and more,
        // 11–28 s), not 20 s at most (AB4 W12)
        const playS = await page.evaluate(() => { const s = window.__lfLab.step(); return s && s.cur && s.cur.pt ? s.cur.pt.tEnd || 0 : 0; });
        await LB("!window.__lfLab.state.playing", Math.max(20000, 1500 * playS + 10000));
        // its reading goes into its column (review EX1-worlds F6); a row measured without it leaves the cell empty
        const swCol = st.columns.find((c) => c.from && (lab.instruments[c.from] || {}).manual);
        if (swCol) {
          await page.locator(".dm-measure").click();
          const got = await page.evaluate((cid) => { const r = window.__lfLab.rows(); const x = r[r.length - 1]; return x ? x.cols[cid] : undefined; }, swCol.id);
          check(`${tagS}: «Measure» records the stopwatch's reading in «${swCol.id}»`, !!got && Math.abs(got.v - sw.t) < 0.011, { got, sw: sw.t });
          await page.locator(".dm-del").last().click();  // the set-ups are measured below without the stopwatch
        }
      }
      // EX3 F-L1: an axis step's slider over the positions, and one set-up measured at several positions, a row each
      const axisS = st.time === "axis";
      if (axisS) {
        const SL = `({ frames: () => window.__lfLab.step().cur.pt.W.frames, index: () => { const s = window.__lfLab.step(), n = s.cur.pt.W.frames.length; return Math.max(0, Math.min(s.axisI, n - 1)); } })`;
        await axisChecks(page, tagS, st.axis, SL, true);
        await page.locator(".dm-screen:not([hidden]) .dm-work button").filter({ hasText: tr("Clear the table") }).click().catch(() => {});
        const n = await page.evaluate(() => window.__lfLab.step().cur.pt.W.frames.length), r0 = await page.evaluate(() => window.__lfLab.rows().length);
        const ks = [...new Set([0, 1, 2, 3, 4, 5, 6].map((j) => Math.round(j * (n - 1) / 6)))];
        for (const kk of ks) { await setTimeline(page, kk); await settle(page, 20); await page.locator(".dm-measure").click(); }
        const rowsA = await page.evaluate(() => window.__lfLab.rows().map((r) => r.at));
        await setTimeline(page, ks[1]); await settle(page, 20); await page.locator(".dm-measure").click();
        const mRep = await msgNow(), nRep = await page.evaluate(() => window.__lfLab.rows().length);
        check(`${tagS}: one set-up measured at ${ks.length} positions: a row each; at a position again its row is replaced (F-L1)`,
          rowsA.length - r0 === ks.length && new Set(rowsA).size === rowsA.length && nRep === rowsA.length
          && mRep === tr("Row {n:d} replaced: this set-up was already measured at this position; the bench repeats exactly, so a repeat is not a new independent point", { n: r0 + 2 }), { rowsA, mRep, nRep });
      }
      // measure the set-ups (every one up to 17, else five spread over the grid)
      const hv = all.length <= 17 ? all : [0, 1, 2, 3, 4].map((j) => all[Math.round(j * (all.length - 1) / 4)]);
      const before0 = await page.evaluate(() => window.__lfLab.rows().length);
      const said = [];
      for (const [j, v] of hv.entries()) {
        await pickAndWait(lc, v);
        await toEnd();
        if (j === 0) {  // Space on the focused «Measure» measures (D7)
          await page.locator(".dm-measure").focus();
          await page.keyboard.press("Space");
        } else await page.locator(".dm-measure").click();
        said.push(`${v}: ${await msgNow()}`);
      }
      const rows = await page.evaluate(() => window.__lfLab.rows().length);
      check(`${tagS}: ${hv.length} set-ups measured, one row each`, rows - before0 <= hv.length && rows >= hv.length, { rows, before0, n: hv.length, said });
      // D5: a repeat replaces its row
      await page.locator(".dm-measure").click();
      const rows2 = await page.evaluate(() => window.__lfLab.rows().length);
      const m2 = await msgNow();
      check(`${tagS}: «Measure» again on the same set-up replaces its row and says so (D5)`, rows2 === rows && m2.includes(tr("Row {n:d} replaced: this set-up was already measured; the bench repeats exactly, so a repeat is not a new independent point", { n: 1 }).slice(-30)), { rows, rows2, m2 });
      const cell = await page.locator(".dm-table tbody tr").first().innerText();
      check(`${tagS}: a reading carries its error`, cell.includes("±"), { cell });
      // review R2-P F7: every row shows its set-up (the step's controls no instrument reads), in the table and the CSV
      const ctlsS = await page.evaluate(() => window.__lfLab.step().A.controls);
      const setupS = setupOf(ctlsS, st), nSet = setupS.length;
      const tb = await page.evaluate(() => { const T = document.querySelector(".dm-screen:not([hidden]) .dm-table"); return { head: [...T.querySelectorAll("thead th")].map((x) => x.innerText.trim()),
        rows: [...T.querySelectorAll("tbody tr")].map((r) => [...r.querySelectorAll("td")].map((td) => td.innerText.trim())), values: window.__lfLab.rows().map((r) => r.values) }; });
      const wantHead = setupS.map(ctlLabelExp);
      const badSet = tb.rows.flatMap((r, j) => setupS.map((c, i) => [r[1 + i], valExp(c, tb.values[j][c.param])]).filter(([got, want]) => got !== want).map(([got, want]) => `row ${j + 1}: «${got}», not «${want}»`));
      const csv0 = csvOf(await page.locator('.dm-screen:not([hidden]) a[download$=".csv"]').getAttribute("href"));
      check(`${tagS}: each row shows its set-up (${setupS.map((c) => c.param).join(", ") || "none"}) in the table and the CSV (R2-P F7)`,
        wantHead.every((h, i) => tb.head[1 + i] === h) && !badSet.length && wantHead.every((h, i) => csv0.rows[0][i] === h)
        && csv0.rows.slice(1).every((r, j) => setupS.every((c, i) => r[i] === (typeof tb.values[j][c.param] === "number" && !(c.labels && c.labels[c.values.indexOf(tb.values[j][c.param])]) ? String(tb.values[j][c.param]).replace(".", LANG === "ru" ? "," : ".") : valExp(c, tb.values[j][c.param])))),
        { head: tb.head.slice(0, nSet + 2), wantHead, bad: badSet.slice(0, 3), csvHead: csv0.rows[0].slice(0, nSet + 1) });
      // review R2-P F18: the CSV starts with the UTF-8 byte order mark; in Russian «;» between the fields and the decimal comma
      const nums = csv0.rows.slice(1).flatMap((r) => r.slice(nSet)).filter((x) => x !== "");
      check(`${tagS}: the CSV for a spreadsheet in the language: the byte order mark, «${csv0.sep}» between the fields, ${LANG === "ru" ? "the decimal comma" : "the decimal point"} (R2-P F18)`,
        csv0.bom && csv0.rows.every((r) => r.length === csv0.rows[0].length) && nums.length > 0 && nums.every(csvNum), { bom: csv0.bom, head: csv0.rows[0].slice(0, 4), bad: nums.filter((x) => !csvNum(x)).slice(0, 4) });
      // review R2-P F13, F14: a value and its error to the same decimals (a count excepted), no run of zeros
      const countCol = (c) => c && (c.from ? (lab.instruments[c.from] || {}).kind === "counter" : !!c.expr && (c.expr.match(/[A-Za-z_][A-Za-z0-9_]*/g) || []).every((n) => !st.columns.some((x) => x.id === n) || countCol(st.columns.find((x) => x.id === n))));
      const badDec = [], zeros = [];
      for (const r of tb.rows) st.columns.forEach((c, i) => {
        const x = r[1 + nSet + i] || "";
        if (/^[−-]?0[.,]0{6,}$/.test(x.replace(/[\s\u00a0]/g, ""))) zeros.push(`${c.id}: ${x}`);  // an exact zero as «0.000000000000» (a small value with its error is not this)
        if (x.includes(" ± ") && !countCol(c)) { const [a, b] = x.split(" ± "); if (decs(a) !== decs(b)) badDec.push(`${c.id}: ${x}`); }
      });
      check(`${tagS}: a value and its error to the same decimals, no «0.000000…» (R2-P F13, F14)`, !badDec.length && !zeros.length, { badDec: badDec.slice(0, 4), zeros: zeros.slice(0, 3) });
      // review R2-P F7: the student chooses the rows of the plot and the fit: by a set-up filter and row by row
      const sc = setupS.find((c) => c.values.length > 1 && c.param !== lc.param);
      if (sc) {
        const v0 = await page.evaluate((prm) => window.__lfLab.step().values[prm], sc.param), v1 = sc.values.find((x) => x !== v0);
        await pickAndWait(sc, v1); await toEnd(); await page.locator(".dm-measure").click();
        const n = await page.evaluate(() => window.__lfLab.rows().length);
        const k = await page.evaluate(([prm, v]) => window.__lfLab.rows().filter((r) => r.values[prm] === v).length, [sc.param, v0]);
        const fsel = page.locator(`.dm-screen:not([hidden]) select[data-filter="${sc.param}"]`);
        let msg1 = "", msg2 = "", ok = (await fsel.count()) === 1;
        if (ok) {
          await fsel.selectOption(JSON.stringify(v0)); await settle(page, 50);
          msg1 = (await page.locator(".dm-screen:not([hidden]) .dm-fit-rows").innerText().catch(() => "")).trim();
          await page.locator(".dm-screen:not([hidden]) .dm-table tbody tr:not(.dm-row-out) input.dm-use").first().click(); await settle(page, 50);  // (the table is drawn anew)
          msg2 = (await page.locator(".dm-screen:not([hidden]) .dm-fit-rows").innerText().catch(() => "")).trim();
          await page.locator(".dm-screen:not([hidden]) .dm-table tbody tr:not(.dm-row-out) input.dm-use:not(:checked)").first().click();
          await page.locator(`.dm-screen:not([hidden]) select[data-filter="${sc.param}"]`).selectOption("");
        }
        const say = (kk) => tr("The plot and the fit use {k:d} of {n:d} rows (the set-up chosen above, the rows ticked «in the fit»)", { k: kk, n });
        check(`${tagS}: the rows of the plot and the fit chosen by the set-up («${sc.param}») and row by row (R2-P F7)`, ok && msg1 === say(k) && msg2 === say(k - 1), { msg1, msg2, k, n });
        await page.locator(".dm-screen:not([hidden]) .dm-del").last().click();
        await pickAndWait(sc, v0);
      } else skip(`${tagS}: rows of the fit by the set-up (no set-up control besides the measured one)`);
      // the fit on each of the step's laws' plots prints its output and no verdict (EX2 §5 F6 (c): the parameters with
      // their σ; at standard χ², dof, p and the Birge ratio, the scaled σ on a line of its own when χ²/dof > 1)
      for (const [j, law] of (st.laws || []).entries()) {
        const sels = page.locator(".dm-screen:not([hidden]) .dm-work select");
        await sels.nth(0).selectOption(law.x); await sels.nth(1).selectOption(law.y); await sels.nth(2).selectOption(law.model);
        await settle(page, 50);
        const res = await page.evaluate(() => { const r = window.__lfLab.fit(); return r ? { birge: r.birge, unit: r.unit, p: r.p } : null; });
        const txt = (await page.locator(".dm-screen:not([hidden]) .dm-fit").innerText()).trim();
        const lines = txt.split("\n").filter(Boolean);
        // (the σ scaled by the Birge ratio on a third line when χ²/dof > 1 and it changes a digit: review R2-P nits)
        const wantLines = !res ? [0] : res.unit ? [2] : viz.ui === "school" ? [1] : res.birge > 1 ? [2, 3] : [2];
        // the demo's readings are not the student's (one set-up at several positions, several set-ups at one: S36's
        // part 3 gives no line of 1/d′ against 1/d): a fit with errors in x and y that does not converge says so
        // honestly, and that is the output (EX3 step I, W-S36b docs (s))
        const noConv = tr("The fit with errors in x and y does not converge: look at the readings and the plot");
        if (!res && txt === noConv) {
          check(`${tagS}: law ${j + 1}'s plot (${law.y} against ${law.x}, ${law.model}): the fit says it does not converge on these readings, no verdict`,
            !/[✓✗]/.test(txt) && !(await page.locator(".dm-check-law").count()), { txt });
          continue;
        }
        // the demo's rows may all share one x (an axis step measured at one position for several set-ups: u45's part 3
        // at the dead time's end): the fit then asks for more points, honestly (EX3 step I)
        const nX = await page.evaluate((x) => new Set(window.__lfLab.rows().filter((r) => !r.off && r.cols[x]).map((r) => r.cols[x].v)).size, law.x);
        if (!res && nX < 2 && txt === tr("Measure more points at different set-ups to fit")) {
          check(`${tagS}: law ${j + 1}'s plot (${law.y} against ${law.x}, ${law.model}): on rows of one ${law.x} the fit asks for more points, no verdict`,
            !/[✓✗]/.test(txt) && !(await page.locator(".dm-check-law").count()), { txt, nX });
          continue;
        }
        check(`${tagS}: law ${j + 1}'s plot (${law.y} against ${law.x}, ${law.model}): the fit prints its output, no verdict`,
          !!res && wantLines.includes(lines.length) && (lines.length < 3 || lines[2].startsWith(tr("σ scaled by the Birge ratio: {values}", { values: "" }).trim())) && lines[0].includes("±") && !/[✓✗]/.test(txt) && !(await page.locator(".dm-check-law").count())
          && (viz.ui === "school" || res.unit || (txt.includes("χ²") && txt.includes("p = "))), { txt: txt.slice(0, 300), res, wantLines });
        if (LANG === "ru") check(`${tagS}: law ${j + 1}'s fit output has no Latin word (F7)`, !/\b(slope|vertex|dof|Birge)\b/.test(txt), { txt: txt.slice(0, 200) });
      }
      if (!(await page.locator(".dm-check-law").count())) check(`${tagS}: no «Check against the law» anywhere in Lab work (the owner, 2026-11-18)`, !(await page.locator(".dm-screen:not([hidden])").innerText()).includes(WITHDRAWN.law));
      const ink = await plotPainted(page);
      check(`${tagS}: the plot is drawn`, ink.painted && ink.frames <= PLOT_FRAMES && ink.colours > 3, ink);
      const csv = csvOf(await page.locator('.dm-screen:not([hidden]) a[download$=".csv"]').getAttribute("href"));
      check(`${tagS}: the CSV has the rows and the errors`, csv.rows.length === rows + 1 && csv.rows[0].some((h) => h.startsWith("σ ")));
      const swCol2 = st.columns.findIndex((c) => c.from && (lab.instruments[c.from] || {}).manual);
      if (swCol2 >= 0) {  // measured without the stopwatch: an empty cell, «—» in the table, never 0
        const line = csv.rows[1];
        const td = await page.locator(".dm-screen:not([hidden]) .dm-table tbody tr").first().locator("td").nth(nSet + swCol2 + 1).innerText();
        check(`${tagS}: a row without a stopwatch reading has an empty time («—», empty in the CSV)`, line[nSet + 2 * swCol2] === "" && td.trim() === "—", { td, line });
      }
      // the drawer of Lab work lists the events with their times, as Explore does (the owner, 2026-11-18: a lab is a
      // bench, nothing is hidden; EX1's D10 withdrawn)
      if (W >= 1000) {
        await openHow(page);
        await settle(page);
        const evs = await page.$$eval(".dm-drawer-body .dm-ev", (a) => a.map((e) => ({ mono: !!e.querySelector(".mono"), text: e.textContent })));
        check(`${tagS}: the drawer's events have their times in Lab work, as in Explore`, evs.every((e) => e.mono), { evs: evs.slice(0, 3) });
        await page.keyboard.press("Escape");
      }
      // review R2-P F11: on a wide screen the step's controls and «Measure» on the screen together (the first control at
      // the top of the window: the last control and «Measure» below it, not covered)
      if (W >= 1000) {
        await page.evaluate(() => document.querySelector(".dm-screen:not([hidden]) .dm-ctl").scrollIntoView({ block: "start" }));
        await settle(page, 50);
        const vis = await page.evaluate(() => {
          const all = [...document.querySelectorAll(".dm-screen:not([hidden]) .dm-card .dm-ctl"), document.querySelector(".dm-screen:not([hidden]) .dm-measure")];
          return all.map((e) => { const b = e.getBoundingClientRect(), x = b.left + Math.min(20, b.width / 2), y = b.top + Math.min(12, b.height / 2), hit = document.elementFromPoint(x, y);
            return { what: e.dataset.param || "measure", top: Math.round(b.top), bottom: Math.round(b.bottom), H: innerHeight, seen: b.top >= -1 && b.bottom <= innerHeight + 1 && !!hit && e.contains(hit) }; });
        });
        check(`${tagS} (wide): the step's controls and «Measure» on the screen together (R2-P F11)`, vis.every((x) => x.seen), { vis });
      }
      // D12: at phone width «Measure» and the view on the screen together, with the time bar
      if (W < 1000) {
        await page.locator(".dm-screen:not([hidden]) .dm-ctl").first().scrollIntoViewIfNeeded();
        await settle(page);
        const vis = await page.evaluate(() => {
          const r = (q) => { const e = document.querySelector(`.dm-screen:not([hidden]) ${q}`); if (!e) return null; const b = e.getBoundingClientRect(); return { top: b.top, bottom: b.bottom }; };
          return { H: innerHeight, canvas: r(".dm-stage canvas"), measure: r(".dm-measure"), bar: r(".dm-bar"), ctl: r(".dm-ctl"), stop: r(".dm-sw-btn") };
        });
        const inView = (b) => b && b.top >= -1 && b.bottom <= vis.H + 1;
        check(`${tagS} (phone): the view, a control, «Measure»${manual ? ", «⏱ Stop»" : ""} and the time bar on the screen together (D12)`,
          inView(vis.canvas) && inView(vis.measure) && inView(vis.bar) && inView(vis.ctl) && (!manual || inView(vis.stop)), vis);
      }
      // a long column name among the plot's choices does not widen the page (W37b: u37's part 5 in Russian made the
      // phone page 407 px wide; demo.css .dm-work-head: the select shrinks within its label, cut with an ellipsis)
      {
        const wide = await page.evaluate(() => {
          const s = document.querySelector(".dm-screen:not([hidden]) .dm-work-head select");
          if (!s) return null;
          const o = document.createElement("option");
          o.textContent = "a column whose name is very long, ".repeat(5);
          s.append(o);
          const sw = document.documentElement.scrollWidth;
          o.remove();
          return sw;
        });
        if (wide === null) skip(`${tagS}: a long column name in the plot's selects (no select)`);
        else check(`${tagS}: a long column name in the plot's selects does not widen the page (W37b)`, wide <= W, { wide, W });
      }
      await page.evaluate(() => { document.querySelector(".dm-screens").scrollTop = 0; window.scrollTo(0, 0); });
      await settle(page);
      await page.screenshot({ path: `${SHOTS}/demo_${WORLD}_lab${k + 1}_${LANG}_${tag0}.png` });
      await page.evaluate(() => { document.querySelector(".dm-screens").scrollTop = 1e6; window.scrollTo(0, 1e6); });
      await settle(page);
      await page.screenshot({ path: `${SHOTS}/demo_${WORLD}_lab${k + 1}_table_${LANG}_${tag0}.png` });
    }
    const tb = await page.evaluate(() => { const b = document.querySelector(".dm-screen:not([hidden]) .dm-table-box"); return { sw: b.scrollWidth, cw: b.clientWidth }; });
    check(`${tag0} lab: the table scrolls inside its box`, tb.cw <= W);
    // D7: Space on a focused tab opens it (the tab's own key), not the playback
    const foldL = await foldsOn(page, W);
    const tabOther = viz.screens.find((s) => s.id !== lab.id && !(foldL && s.kind === "explore"));  // a real tab
    if (tabOther) {
      await page.locator(`.dm-tab[data-screen="${tabOther.id}"]`).focus();
      await page.keyboard.press("Space");
      await page.waitForFunction((sid) => !document.querySelector(`.dm-screen[data-screen="${sid}"]`)?.hidden, tabOther.id, { timeout: 15000 }).catch(() => {});
      check(`${tag0}: Space on a focused tab opens that tab (D7)`, new URL(page.url()).searchParams.get("screen") === tabOther.id);
      await page.locator(`.dm-tab[data-screen="${lab.id}"]`).click();
    }
    await common(page, `${tag0} lab`, W, errs);
    await ctx.close();
  } else skip(`${tag0} lab work (the world has no Lab work screen)`);
  // --- EX2 (design lfphys/sources/explore_EX2_2026-11-18_design.md §5, §7) -----------------------------------------
  // every Explore screen: its compound controls (their values' names, the parameters a value sets in the point and in
  // the passport), its time label (the world's time, the playback factor with normal and slow), readouts with their
  // error and reference, a stop by counted events, «CSV of this point» (standard only); Lab work: counters (√N), the
  // run's own σ, formula columns (an empty cell says why, empty in the CSV), the drawer as Explore's (every check's value
  // and reference, the events with their texts and times: the owner, 2026-11-18), «MODIFIED PHYSICS» on a modified step
  // (F6). A feature the world has not is skipped with a line.
  for (const ex of (viz.screens || []).filter((x) => x.kind === "explore")) {
    const compound = (ex.controls || []).filter((c) => c.sets);
    const declared = ex.speed !== undefined && ex.speed !== null;
    const csvWanted = viz.ui === "standard";
    const entryX = index.atlases.find((a) => a.id === ex.atlas);
    const mfX = await get(`/recordings/${WORLD}/${entryX.file}`);
    const tagX = `${tag0} explore «${ex.id}» (EX2)`;
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    await asSite(ctx);
    const { page, errs } = await open(ctx, ex.id);
    const X = `(window.__lfExplore || {})[${JSON.stringify(ex.id)}]`;
    const until = (body, timeout = 15000) => page.waitForFunction(`(() => { const X = ${X}; return ${body}; })()`, null, { timeout });
    await until("X && X.point()", 30000);
    const playToEnd = async () => {
      if (await page.evaluate(`${X}.state.refused`)) return;
      if (ex.time === "axis") { await setTimeline(page, 1e6); await settle(page); return; }  // the last position (F-L1)
      if (ex.time === "none") { await settle(page); return; }  // a static screen shows its point's end (W25)
      await page.locator(".dm-screen:not([hidden]) .dm-play").click();
      await until("!X.state.playing && X.state.cur && X.state.cur.launchedAt !== null", 60000);
      await settle(page);
    };
    const tlabel = async () => (await page.locator(".dm-screen:not([hidden]) .dm-time").innerText()).trim();
    // the time label (F1)
    if (declared) {
      await page.locator('.dm-screen:not([hidden]) .dm-speed [data-rate="1"]').click();
      const l1 = await tlabel();
      await page.locator('.dm-screen:not([hidden]) .dm-speed [data-rate="0.25"]').click();
      await settle(page, 50);
      const l2 = await tlabel();
      await page.locator('.dm-screen:not([hidden]) .dm-speed [data-rate="1"]').click();
      // (with its words: «sped up ×2» and, four times slower, «slow motion ×2» are two factors; AB3 W29)
      const factor = (x) => { const m = /(\S+) ×\s?([\d.,·⁰-⁹⁻]+)/.exec(x); return m ? m[0] : null; };
      check(`${tagX}: the time label states the world's time and the playback factor; «slow» makes it four times slower (F1)`,
        l1.startsWith(tr("world {t}", { t: "" }).trim()) && [tr("real time"), tr("slow motion ×{k}", { k: "" }).trim(), tr("sped up ×{k}", { k: "" }).trim()].some((x) => l1.includes(x))
        && l1 !== l2 && factor(l1) !== factor(l2), { l1, l2 });
      const pt = await page.evaluate(`({ speed: ${X}.point().speed, want: ${JSON.stringify(ex.speed)} })`);
      check(`${tagX}: the point knows the world's default speed (its state message), for a «world» speed`, ex.speed !== "world" || pt.speed > 0, pt);
    } else skip(`${tagX}: the time label (no speed declared)`);
    // compound controls (F3)
    for (const c of compound) {
      const names = await page.$$eval(`.dm-screen:not([hidden]) .dm-ctl[data-param="${c.param}"] .dm-ctl-seg button, .dm-screen:not([hidden]) .dm-ctl[data-param="${c.param}"] .dm-detent`, (a) => a.map((x) => x.getAttribute("title") || x.textContent));
      check(`${tagX}: the compound control «${c.param}» names its values`, !c.labels || c.labels.every((l) => names.includes(tr(l))), { names });
      const cur = (await page.evaluate(`${X}.values()`))[c.param];
      const k = (c.values.indexOf(cur) + 1) % c.values.length, v = c.values[k];
      await choose(page, c, v);
      await until(`X.state.refused || (X.point() && X.point().values[${JSON.stringify(c.param)}] === ${JSON.stringify(v)})`);
      const params = await page.evaluate(`${X}.state.refused ? null : ${X}.point().W.header.params`);
      const want = Object.fromEntries(Object.entries(c.sets).map(([p, list]) => [p, list[k]]));
      check(`${tagX}: «${c.param}» = ${JSON.stringify(v)} sets ${JSON.stringify(want)} in the point shown`, params === null || Object.entries(want).every(([p, x]) => params[p] === x), { params, want });
      if (W >= 1000 && params) {
        await openHow(page);
        await settle(page);
        const dr = await page.locator(".dm-drawer-body").innerText();
        const setNames = Object.keys(c.sets).map((p) => tr(((viz.schema.params || []).find((x) => x.id === p) || { label: p }).label));
        check(`${tagX}: the passport names the parameters «${c.param}» set`, setNames.every((x) => dr.includes(x)), { setNames, dr: dr.slice(-400) });
        await page.keyboard.press("Escape");
      }
    }
    if (!compound.length) skip(`${tagX}: compound controls (none)`);
    await playToEnd();
    // readouts with an error and a reference (F7)
    const decl = await page.evaluate(`${X}.point() && ${X}.point().W ? ${X}.point().W.header.measurables || [] : []`);
    const shownR = decl.filter((m) => (ex.readouts || []).includes(m.id));
    const withE = shownR.filter((m) => m.sigma), withR = shownR.filter((m) => m.ref);
    if (withE.length || withR.length) {
      const got = {};
      for (const m of shownR) got[m.id] = (await page.locator(`.dm-screen:not([hidden]) [data-readout="${m.id}"]`).innerText()).replace(/\s+/g, " ");
      check(`${tagX}: a readout with the run's error shows «±», one with a reference names it (F7)`,
        withE.every((m) => got[m.id].includes("±") || got[m.id].includes("—")) && withR.every((m) => got[m.id].includes(`(${m.ref_label ? tr(m.ref_label) : tr("reference")}`) || got[m.id].includes("—"))
        && [...withE, ...withR].some((m) => !got[m.id].includes("—")), got);
    } else skip(`${tagX}: readouts with an error or a reference (none)`);
    // a stop by counted events (F2): the point ends after_s after the first kind to reach its count (or its own frame)
    const evs = ex.stop && ex.stop.events;
    if (evs) {
      const r = await page.evaluate(`(() => { const W = ${X}.point().W, out = {}; for (const e of W.events) { for (const k of [e.kind, e.name]) if (k in ${JSON.stringify(evs)}) (out[k] = out[k] || []).push(e.t); } return { out, tEnd: ${X}.point().tEnd, dt: W.frames.length > 1 ? W.frames[1].t - W.frames[0].t : 0, ts: W.frames.map((f) => f.t) }; })()`);
      const firsts = Object.entries(evs).map(([k, n]) => (r.out[k] || [])[n - 1]).filter((x) => x !== undefined);
      const tEv = Math.min(...firsts), stopT = tEv + (ex.stop.after_s || 0), tol = 1e-9 * Math.max(1, Math.abs(stopT));
      // headless.run_spec: the first frame at or after the stop moment ends the point, except when the stop moment falls
      // within the stop event's own frame: then one more frame a full step later (review R2-F F3). The end lies in
      // [stopT, stopT + dt], or in that case in [stopT + dt, stopT + 2 dt] (W34b: u34's «Inspiral» ended 1.87 dt after)
      const evFrameT = r.ts.find((t) => t >= tEv - tol), own = evFrameT !== undefined && evFrameT >= stopT - tol;
      const lo = stopT + (own ? r.dt : 0) - tol, hi = stopT + (own ? 2 : 1) * r.dt + tol;
      check(`${tagX}: the point stops after_s after the first counted event kind (F2)`, firsts.length > 0 && r.tEnd >= lo && r.tEnd <= hi, { out: r.out, tEnd: r.tEnd, dt: r.dt, stopT, own, lo, hi });
    } else skip(`${tagX}: a stop by counted events (none)`);
    // «CSV of this point» (F7): standard only, one row per frame up to the time shown
    const btn = page.locator(".dm-screen:not([hidden]) .dm-point-csv");
    if (csvWanted) {
      await btn.scrollIntoViewIfNeeded().catch(() => {});
      await btn.click({ modifiers: [] }).catch(() => {});
      const pc = csvOf(await btn.getAttribute("href"));
      const lines = pc.rows;
      const n = await page.evaluate(`(() => { const p = ${X}.point(), F = p.W.frames, tt = Math.min(p.tEnd, ${X}.state.clock - (${X}.state.cur.launchedAt ?? 0)); return ${ex.time === "axis"} ? F.length : F.filter((f) => f.t <= tt + 1e-9).length; })()`);
      const head0 = ex.time === "axis" ? (ex.axis.unit ? `${tr(ex.axis.label)}, ${tr(ex.axis.unit)}` : tr(ex.axis.label)) : tr("t, {unit}", { unit: tr("s") });
      check(`${tagX}: «CSV of this point» has ${ex.time === "axis" ? "the axis" : "t"} and the declared measurables, with σ, one row per frame ${ex.time === "axis" ? "(every position)" : "shown"} (F7)`, lines.length === n + 1
        && lines[0][0] === head0 && (!decl.some((m) => m.sigma) || lines[0].some((h) => h.startsWith("σ "))), { head: lines[0].slice(0, 4), rows: lines.length - 1, frames: n });
      const pnums = lines.slice(1).flat().filter((x) => x !== "");
      check(`${tagX}: «CSV of this point» for a spreadsheet in the language: the byte order mark, «${pc.sep}», ${LANG === "ru" ? "the decimal comma" : "the decimal point"} (R2-P F18)`,
        pc.bom && lines.every((r) => r.length === lines[0].length) && pnums.every(csvNum), { bom: pc.bom, bad: pnums.filter((x) => !csvNum(x)).slice(0, 4) });
    } else check(`${tagX}: no «CSV of this point» at school`, (await btn.count()) === 0);
    await page.screenshot({ path: `${SHOTS}/demo_${WORLD}_ex2_${ex.id}_${LANG}_${tag0}.png` });
    await common(page, `${tagX}`, W, errs);
    await ctx.close();
  }
  if (lab) {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    await asSite(ctx);
    const { page, errs } = await open(ctx, lab.id);
    const LB = (body, timeout = 15000) => page.waitForFunction(`(() => { const s = window.__lfLab && window.__lfLab.step(); return ${body}; })()`, null, { timeout });
    await LB("s && s.cur", 20000);
    const toEnd = async () => { await settle(page, 30); await page.evaluate(() => { const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); s.value = s.max; s.dispatchEvent(new Event("input")); }); await settle(page, 50); };
    for (const [k, st] of lab.steps.entries()) {
      const tagS = `${tag0} lab part ${k + 1} (EX2)`;
      if (k > 0) { await page.locator(".dm-steps button").nth(k).click(); await LB(`s && s.step.id === ${JSON.stringify(st.id)} && s.cur`); }
      const counters = st.instruments.filter((id) => (lab.instruments[id] || {}).kind === "counter");
      const sigmas = st.instruments.filter((id) => (lab.instruments[id] || {}).sigma);
      const formulas = st.columns.filter((c) => c.expr);
      if (counters.length || sigmas.length || formulas.length) {
        const entryS = index.atlases.find((a) => a.id === st.atlas);
        const mf = await get(`/recordings/${WORLD}/${entryS.file}`);
        const lc = mf.controls[0];
        await page.locator(".dm-screen:not([hidden]) .dm-work button").filter({ hasText: tr("Clear the table") }).click().catch(() => {});
        for (const v of lc.values.slice(0, 17)) {
          if (await page.evaluate((p) => window.__lfLab.step().values[p], lc.param) !== v) await choose(page, lc, v);
          await LB(`s.cur && s.cur.pt.values[${JSON.stringify(lc.param)}] === ${JSON.stringify(v)} && !s.pending`);
          await toEnd();
          await page.locator(".dm-measure").click();
        }
        const rows = await page.evaluate(() => window.__lfLab.rows());
        const cells = await page.$$eval(".dm-screen:not([hidden]) .dm-table tbody tr", (trs) => trs.map((tr) => [...tr.querySelectorAll("td")].map((td) => ({ text: td.innerText.trim(), undef: td.classList.contains("dm-undef"), why: (td.querySelector(".dm-why") || {}).textContent || "" }))));
        const nSetX = setupOf(await page.evaluate(() => window.__lfLab.step().A.controls), st).length;  // the set-up's columns first (R2-P F7)
        const colIdx = (id) => st.columns.findIndex((c) => c.id === id) + 1 + nSetX;
        for (const id of counters) {
          const c = st.columns.find((x) => x.from === id), i = lab.instruments[id];
          if (!c) continue;
          const okc = rows.every((r) => !r.cols[c.id] || (Number.isInteger(r.cols[c.id].v) && Math.abs(r.cols[c.id].e - (i.error === "poisson" ? (r.cols[c.id].v > 0 ? Math.sqrt(r.cols[c.id].v) : 1) : Number(i.error))) < 1e-12));
          const texts = cells.map((r) => (r[colIdx(c.id)] || { text: "" }).text);
          // an exact count is a whole number in the language's format, «3,442,302,898», «44 054 328» (ui.js num's
          // thousands separator; W37b: /^\d+$/ failed u37's part-5 trial counts)
          check(`${tagS}: the counter «${id}» reads whole counts with ${i.error === "poisson" ? "√N" : "its exact count"} (F4)`, okc && texts.every((x) => (i.error === "poisson" ? /^\d[\d,\s ]* ± \d/.test(x) : WHOLE.test(x))), { texts });
        }
        for (const id of sigmas) {
          const c = st.columns.find((x) => x.from === id);
          if (!c) continue;
          check(`${tagS}: the readout «${id}» carries the run's own error (F4)`, rows.every((r) => r.cols[c.id] && r.cols[c.id].e > 0) && cells.every((r) => (r[colIdx(c.id)] || { text: "" }).text.includes("±")), { texts: cells.map((r) => (r[colIdx(c.id)] || { text: "" }).text) });
        }
        if (formulas.length) {
          const undef = cells.flat().filter((x) => x.undef);
          const okF = rows.every((r) => formulas.every((f) => (r.cols[f.id] && Number.isFinite(r.cols[f.id].v) && r.cols[f.id].e >= 0) || (r.why && r.why[f.id])));
          check(`${tagS}: formula columns have values with errors, an undefined cell is empty with its reason (F5)`, okF && undef.every((x) => x.text.startsWith("—") && x.why.length > 5), { undef: undef.slice(0, 2) });
          if (WORLD === "s98_atlas_toy" && st.id === "ticks") check(`${tagS}: the toy's √(n − 2.5) is empty at n = 2, with its reason`, undef.length >= 1 && undef[0].why === tr("the square root of a negative number"), { undef });
          const { text } = csvOf(await page.locator('.dm-screen:not([hidden]) a[download$=".csv"]').first().getAttribute("href"));
          check(`${tagS}: the CSV leaves an undefined cell empty, never «null» (F5)`, !text.includes("null") && !text.includes("NaN"));
        }
        // the fit on the law's plot, with the counted and computed columns: its parameters with errors (no verdict)
        for (const law of st.laws || []) {
          const sels = page.locator(".dm-screen:not([hidden]) .dm-work select");
          await sels.nth(0).selectOption(law.x); await sels.nth(1).selectOption(law.y); await sels.nth(2).selectOption(law.model);
          await settle(page, 50);
          const fitNow = () => page.evaluate(() => { const x = window.__lfLab.fit(); return x ? { params: x.params, s: x.sigmaDeclared } : null; });
          let r = await fitNow();
          if (!r && st.time === "axis") {  // a law along the axis (AB3 W29: the force against the current): its line needs several positions
            const n = await page.evaluate(() => window.__lfLab.step().cur.pt.W.frames.length);
            for (const q of [0, 1, 2]) { await setTimeline(page, Math.round((q * (n - 1)) / 3)); await settle(page, 30); await page.locator(".dm-measure").click(); }
            await settle(page, 50);
            r = await fitNow();
          }
          check(`${tagS}: the fit «${law.model}» of ${law.y} against ${law.x} on the counted and computed columns`, !!r && Object.values(r.params).every(Number.isFinite), r);
        }
      } else skip(`${tagS}: counters, the run's σ and formula columns (none)`);
      // a readout that is no number says why in the frame's own words (meas_note), and «—» where the bench gives no reason
      // (AB3 S35 (s7)): at the point's end, at every value of the part's switches, one switch at a time
      if ((st.readouts || []).length) {
        const bad = [];
        let seen = 0, empty = 0;
        const look = async (where) => {
          await toEnd();
          const got = await page.evaluate((ids) => {
            const s = window.__lfLab.step(), F = s.cur.pt.W.frames, f = F[F.length - 1];
            return ids.map((id) => { const b = document.querySelector(`.dm-screen:not([hidden]) [data-readout="${id}"] b`); return { id, text: b ? b.textContent : null, v: (f.meta.meas || {})[id], note: (f.meta.meas_note || {})[id] }; });
          }, st.readouts);
          for (const g of got) {
            if (g.text === null) continue;  // not among this point's measurables
            const none = g.v === null || g.v === undefined;
            seen++; empty += none;
            if (none ? g.text !== (g.note ? tr(g.note) : "—") : g.text === "—") bad.push({ where, ...g });
          }
        };
        await look("default");
        for (const c of (st.controls || []).filter((x) => x.kind !== "slider")) {
          const at = await page.evaluate((p) => window.__lfLab.step().values[p], c.param);
          for (const v of [...c.values.filter((x) => x !== at), at]) {
            await choose(page, c, v);
            const shown = await LB(`s && !s.pending && s.cur && s.cur.pt.values[${JSON.stringify(c.param)}] === ${JSON.stringify(v)}`, 6000).then(() => true, () => false);
            if (shown && v !== at) await look(`${c.param}=${v}`);  // a refused set-up keeps the point before it
          }
        }
        check(`${tagS}: a readout that is no number says why, or «—» (AB3 S35 (s7))`, bad.length === 0, { seen, empty, bad: bad.slice(0, 3) });
      }
      // F6: the modified-physics band of a step whose points carry modifications
      const mods = await page.evaluate(() => { const s = window.__lfLab.step(); return (s.cur && s.cur.pt.W && s.cur.pt.W.header.modifications) || []; });
      await settle(page);
      const band = await page.evaluate(() => { const b = document.querySelector(".dm-screen:not([hidden]) .dm-lab-mod"); return { shown: !!b && !b.hidden, text: b ? b.textContent : "", body: document.body.classList.contains("dm-modified") }; });
      if (mods.length) check(`${tagS}: «MODIFIED PHYSICS» on the step card and in the bar (F6)`, band.shown && band.text.startsWith(tr("MODIFIED PHYSICS:")) && band.body, band);
      else check(`${tagS}: no «MODIFIED PHYSICS» band on accepted physics`, !band.shown && !band.body, band);
      // the drawer of Lab work is Explore's (the owner, 2026-11-18): at the point's end, every check of the point with
      // its value and reference (the table at standard, the list with the notes at school), the events with their times
      if (W >= 1000) {
        await toEnd();
        await openHow(page);
        await settle(page);
        const dr = await page.evaluate(() => ({ rows: document.querySelectorAll(".dm-drawer-body .dm-ck-table tr").length - (document.querySelector(".dm-drawer-body .dm-ck-table") ? 1 : 0),
          items: document.querySelectorAll(".dm-drawer-body .dm-ck-list li").length,
          evs: [...document.querySelectorAll(".dm-drawer-body .dm-ev")].map((e) => ({ mono: !!e.querySelector(".mono"), text: e.textContent.trim() })) }));
        const nCk = await page.evaluate(() => window.__lfLab.step().cur.pt.W.checks.size);
        const nEv = await page.evaluate(() => window.__lfLab.step().cur.pt.W.events.length);
        check(`${tagS}: the drawer of Lab work shows every check of the point, with its value at standard, and the events with their times, as Explore (the owner, 2026-11-18)`,
          (viz.ui === "school" ? dr.items : dr.rows) === nCk && dr.evs.length === nEv && dr.evs.every((e) => e.mono), { ...dr, evs: dr.evs.slice(0, 3), nCk, nEv });
        await leftOut(page, tagS, "window.__lfLab.step().cur.pt.W");
        // «Computed for this bench» (F6 (d)): the step's laws with the atlas's references, in the drawer only
        const comp = await page.$$eval(".dm-drawer-body .dm-computed-list li", (a) => a.map((li) => ({ law: li.dataset.law, text: li.textContent })));
        const refs = await page.evaluate(() => { const s = window.__lfLab.step(); return s.A ? s.A.manifest.references || {} : {}; });
        const key = (law) => (st.shared ? `${st.id}/${law.reference}` : law.reference);
        const want = (st.laws || []).filter((law) => refs[key(law)]);
        check(`${tagS}: «Computed for this bench» lists the step's laws with the world's values (F6 (d))`, comp.length === want.length
          && want.every((law) => comp.some((c) => c.law === law.reference && c.text.includes(tr(law.label === undefined ? "" : refs[key(law)].label)))), { comp: comp.slice(0, 3), want: want.length });
        check(`${tagS}: the computed values are not beside the student's fit`, !(await page.locator(".dm-screen:not([hidden]) .dm-work .dm-computed-list").count()));
        await page.keyboard.press("Escape");
      }
    }
    await common(page, `${tag0} lab (EX2)`, W, errs);
    await ctx.close();
  }
  // the teacher's variant from the address (EX2 §5 F8 (b)): run.html?…&screen=lab&variant=<id> preselects its controls
  for (const v of (lab ? lab.worksheet.variants || [] : []).filter((x) => x.values)) {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    await asSite(ctx);
    const { page, errs } = await open(ctx, lab.id, `&variant=${v.id}`);
    await page.waitForFunction(() => window.__lfLab && window.__lfLab.step() && window.__lfLab.step().cur, null, { timeout: 60000 });
    const firstId = v.steps ? v.steps[0] : lab.steps[0].id;
    const got = await page.evaluate(() => ({ step: window.__lfLab.step().step.id, values: window.__lfLab.step().values, shown: window.__lfLab.step().cur.pt.values }));
    const want = v.values[firstId] || {};
    check(`${tag0} lab: &variant=${v.id} opens its first step with its controls preselected, the point shown (nothing locked)`, got.step === firstId
      && Object.entries(want).every(([k, x]) => got.values[k] === x && got.shown[k] === x)
      && !(await page.locator(".dm-screen:not([hidden]) .dm-ctl input:disabled, .dm-screen:not([hidden]) .dm-ctl button:disabled").count()), { got, want });
    const href = await page.locator(".dm-screen:not([hidden]) .dm-ws a").getAttribute("href");
    check(`${tag0} lab: the task sheet's link keeps the variant`, (href || "").includes(`variant=${v.id}`), { href });
    await common(page, `${tag0} lab variant ${v.id}`, W, errs);
    await ctx.close();
  }
  // --- the task sheet (EX2 §5 F8) ---------------------------------------------------------------------------------------
  // one A4 page per sheet (the head and the task, each part, «Computed for this bench» when asked for), each with the
  // attribution line, no sheet overflowing its page, record_rows blank rows per part (review EX1-screens F6, EX1-worlds F7)
  if (W >= 1000 && lab) {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const page = await ctx.newPage();
    const errs = [];
    page.on("pageerror", (e) => errs.push(e.message));
    const pages = (b) => (b.toString("latin1").match(/\/Type\s*\/Page[^s]/g) || []).length;
    // review R2-P F1, F5: every element of a printed sheet inside its page box: above the attribution line, within its
    // sides (a wide table ran over the plot frame and off the page; lines of a long teacher's task were clipped unseen)
    const sheets = () => page.evaluate(() => [...document.querySelectorAll(".ws .sheet")].filter((x) => getComputedStyle(x).display !== "none").map((x) => {
      const b = x.querySelector(".sheet-body"), c = x.querySelector(".credit"), r = x.getBoundingClientRect(), foot = c ? c.getBoundingClientRect().top : r.bottom;
      const outside = [];
      for (const e of b.querySelectorAll("*")) {
        const q = e.getBoundingClientRect();
        if (!q.width && !q.height) continue;
        if (q.bottom > foot + 1 || q.right > r.right + 1 || q.left < r.left - 1) outside.push(`${e.tagName.toLowerCase()}.${e.className}: x ${Math.round(q.left)}–${Math.round(q.right)}, bottom ${Math.round(q.bottom)} (sheet x ${Math.round(r.left)}–${Math.round(r.right)}, foot ${Math.round(foot)})`);
      }
      return { cls: x.className, over: b.scrollHeight - b.clientHeight, credit: !!c, outside: outside.slice(0, 2), nOut: outside.length,
        rows: [...x.querySelectorAll("table.blank tr")].length - (x.querySelector("table.blank") ? 1 : 0), cols: x.querySelector("table.blank") ? x.querySelectorAll("table.blank tr:first-child th").length - 1 : 0 };
    }));
    // a text typed into the sheet as printed: each of the marks inside a printed sheet's page box
    const printedMarks = (marks) => page.evaluate((ms) => ms.map((m) => {
      const w = document.createTreeWalker(document.getElementById("ws"), NodeFilter.SHOW_TEXT);
      for (let n = w.nextNode(); n; n = w.nextNode()) {
        const k = n.data.indexOf(m);
        if (k < 0) continue;
        const sh = n.parentElement.closest(".sheet");
        if (!sh || getComputedStyle(sh).display === "none" || !n.parentElement.offsetParent) continue;
        const rg = document.createRange(); rg.setStart(n, k); rg.setEnd(n, k + m.length);
        const q = rg.getBoundingClientRect(), r = sh.getBoundingClientRect(), c = sh.querySelector(".credit"), foot = c ? c.getBoundingClientRect().top : r.bottom;
        if (q.height > 0 && q.top >= r.top - 1 && q.bottom <= foot + 1 && q.right <= r.right + 1) return true;
      }
      return false;
    }), marks);
    const printed = async (tag, back = W) => {  // back: the window it is printed from (the sheets measure themselves before a print)
      await page.emulateMedia({ media: "print" });
      await page.setViewportSize({ width: 703, height: 1000 });  // A4's width less the page's margins (186 mm): the printed layout
      const sh = await sheets();
      await page.setViewportSize({ width: back, height: H });
      const pdf = await page.pdf({ format: "A4" });
      await page.emulateMedia({ media: "screen" });
      check(`worksheet${tag}: one A4 page per sheet, none overflowing, each with the attribution line`, pages(pdf) === sh.length && sh.every((x) => x.over <= 1 && x.credit), { pages: pages(pdf), sheets: sh.map((x) => ({ cls: x.cls, over: x.over })) });
      check(`worksheet${tag}: every element of a sheet inside its page box, above the attribution line (R2-P F1, F5)`, sh.every((x) => x.nOut === 0), { outside: sh.filter((x) => x.nOut).map((x) => ({ cls: x.cls, n: x.nOut, first: x.outside })) });
      return { pdf, sh };
    };
    await page.goto(inLang(`${base}/worksheet?demo=${WORLD}`));
    await page.waitForFunction(() => document.body.dataset.ready === "1", null, { timeout: 20000 });
    const txt = await page.locator("#ws").innerText();
    const WS = lab.worksheet;
    const frp0 = (WS.frp || [])[0], basis0 = (WS.basis || [])[0];
    // the task sheet (EX2 §5 F8): the head with the programme (school) or the basis (university), the goal, the bench,
    // the procedure, the record list; no questions, answers or teacher's pages
    const task = [tr(WS.goal), ...(WS.bench || []).map(tr), ...(WS.procedure || []).map(tr), ...(WS.record || []).map(tr)];
    check("task sheet: the goal, the bench, the procedure and the record list in the language, the parts' titles", task.every((x) => txt.includes(x))
      && lab.steps.every((st) => txt.includes(tr(st.title))) && !txt.includes("[object"), { missing: task.filter((x) => !txt.includes(x)).slice(0, 2) });
    if (frp0) check("task sheet: the programme's lab by its name (no raw id)", txt.includes(tr(frp0.name)) && (!frp0.programme || txt.includes(tr(frp0.programme))) && !txt.includes(frp0.system));
    else {  // a university sheet names its basis, its words quoted verbatim in their own language (EX2 §5 F8)
      const q = await page.evaluate(() => [...document.querySelectorAll(".ws .basis q.quote")].map((e) => ({ text: e.textContent, lang: e.lang })));
      check("task sheet (university): its basis, the source and the quotation verbatim in its language", !!basis0
        && txt.includes(tr(basis0.text)) && txt.includes(tr(basis0.source)) && (!basis0.quote || q.some((x) => x.text === basis0.quote && x.lang === (basis0.quote_lang || "en"))), { q });
    }
    check("task sheet: no questions, answers or teacher's pages (the owner, 2026-11-18)", !(await page.locator(".ws .teacher, .ws .answer").count())
      && !txt.includes(WITHDRAWN.teacher) && !txt.includes(WITHDRAWN.answers));
    // every instrument as the step card writes it: an exact one with its reason, never «±0» (V52 (y)); a counter's √N
    const instrTxt = (await page.locator(".ws .instr").allInnerTexts()).join(" | ");
    check("task sheet: no instrument says «±0» (V52 (y)); a counter's line its √N (EX2 §5 F4)", !/±\s?0(?![.,\d])/.test(instrTxt)
      && (!Object.values(lab.instruments).some((i) => i.kind === "counter" && i.error === "poisson") || instrTxt.includes(tr("counts; error √N (a count of 0 has the error of one count)"))), { instrTxt: instrTxt.slice(0, 300) });
    // an instrument's note stands once in its part's line: in its text or beside it, not in both (AB3 S35, P-6)
    const instrLines = await page.locator(".ws .part .instr").allInnerTexts(), times = (x, n) => x.split(n).length - 1;
    const notesOff = lab.steps.flatMap((st, k) => {
      const notes = st.instruments.map((id) => lab.instruments[id]).filter((i) => i && i.error_note && i.kind !== "counter").map((i) => tr(i.error_note));
      return notes.filter((n) => times(instrLines[k] || "", n) !== notes.reduce((a, x) => a + times(x, n), 0)).map((n) => `${k + 1}: ${n.slice(0, 80)}`);
    });
    check("task sheet: each instrument's note once in its part", notesOff.length === 0, { notesOff: notesOff.slice(0, 3) });
    const { pdf: pdf0, sh: sh0 } = await printed("");
    const parts = sh0.filter((x) => x.cls.includes("part"));
    check("task sheet: a sheet per part, record_rows blank rows each", parts.length === lab.steps.length && parts.every((x) => x.rows === (WS.record_rows || 10)), { rows: parts.map((x) => x.rows), want: WS.record_rows });
    writeFileSync(`${SHOTS}/worksheet_${WORLD}_${LANG}.pdf`, pdf0);
    // printed from a narrow window (a phone, a split screen) the sheets are laid out as from a wide one: the hidden copy that
    // measures them has the printed page's two columns, not the phone's one (AB3 S35, P-5)
    const stacked = () => page.evaluate(() => [...document.querySelectorAll(".ws .sheet.part")].map((x) => x.classList.contains("stack")));
    const reload = async (w) => {
      await page.setViewportSize({ width: w, height: H });
      await page.goto(inLang(`${base}/worksheet?demo=${WORLD}`));
      await page.waitForFunction(() => document.body.dataset.ready === "1", null, { timeout: 20000 });
      return stacked();
    };
    const stackWide = await stacked(), stackNarrow = await reload(500);
    await printed(" from a window 500 px wide", 500);
    await reload(W);
    check("task sheet: laid out for printing from a window 500 px wide as from a wide one", JSON.stringify(stackWide) === JSON.stringify(stackNarrow), { stackWide, stackNarrow });
    if (LANG === "en") check("task sheet: no Cyrillic but the programme's own wording", !CYR.test(txt.replace(/«[^»]*»/g, "")));  // i18n-ok: the quoted original
    else check("task sheet: no Latin unit or raw id in the Russian text (F7)", !/\bm\^½|\bFRP-|\b(slope|vertex)\b/.test(txt.replace(/“[^”]*”/g, "")), { sample: (txt.match(/.{0,30}(m\^½|FRP-|slope|vertex).{0,30}/) || [""])[0] });
    await page.screenshot({ path: `${SHOTS}/worksheet_${WORLD}_${LANG}.png`, fullPage: true });
    // the sheet is editable before printing: an edit prints, is kept in this browser, and «Restore the original» undoes it
    const mark = "EDITED-BY-THE-TEST";
    await page.locator('.ws .editable[data-edit="goal"]').click();
    await page.keyboard.press("End");
    await page.keyboard.type(` ${mark}`);
    await page.locator('.ws .editable[data-edit="teacher_task"]').click();
    await page.keyboard.type(mark);
    await page.reload();
    await page.waitForFunction(() => document.body.dataset.ready === "1", null, { timeout: 20000 });
    const kept = (await page.locator('.ws .editable[data-edit="goal"]').innerText()).includes(mark) && (await page.locator('.ws .editable[data-edit="teacher_task"]').innerText()).includes(mark);
    await page.emulateMedia({ media: "print" });
    await page.setViewportSize({ width: 703, height: 1000 });
    const seen = await printedMarks([` ${mark}`, mark]);  // review R2-P F8: printed and seen, not only in innerText
    await page.setViewportSize({ width: W, height: H });
    await page.emulateMedia({ media: "screen" });
    const printedTxt = seen.every(Boolean) ? mark : "";
    await page.locator(".ws-restore").click();
    const restored = !(await page.locator("#ws").innerText()).includes(mark);
    await page.reload();
    await page.waitForFunction(() => document.body.dataset.ready === "1", null, { timeout: 20000 });
    check("task sheet: an edit is kept in this browser and prints; «Restore the original» restores the original", kept && printedTxt.includes(mark) && restored
      && !(await page.locator("#ws").innerText()).includes(mark), { kept, restored });
    // review R2-P F5: a long task from the teacher (14 lines) is printed whole: every line inside a printed sheet
    {
      const lines = Array.from({ length: 14 }, (_, i) => `TEACHER-LINE-${i + 1}-OF-14 measure again at another set-up`);
      await page.locator('.ws .editable[data-edit="teacher_task"]').click();
      for (const [i, l] of lines.entries()) { await page.keyboard.type(l); if (i < lines.length - 1) await page.keyboard.press("Enter"); }
      await sleep(800);
      const { sh: shT } = await printed(" (a teacher's task of 14 lines)");
      await page.emulateMedia({ media: "print" });
      await page.setViewportSize({ width: 703, height: 1000 });
      const seenT = await printedMarks(lines.map((l) => l.split(" ")[0]));
      await page.setViewportSize({ width: W, height: H });
      await page.emulateMedia({ media: "screen" });
      check("task sheet: a teacher's task of 14 lines is printed whole, every line on a printed sheet (R2-P F5)", seenT.every(Boolean), { lost: lines.filter((_, i) => !seenT[i]).map((l) => l.split(" ")[0]), sheets: shT.map((x) => x.cls) });
      await page.locator(".ws-restore").click();
      await sleep(400);
    }
    // «Computed for this bench» on a page of its own (&computed=1)
    await page.goto(inLang(`${base}/worksheet?demo=${WORLD}&computed=1`));
    await page.waitForFunction(() => document.body.dataset.ready === "1", null, { timeout: 20000 });
    const comp = await page.locator(".ws .sheet.computed").innerText().catch(() => "");
    const nLaws = lab.steps.reduce((n, st) => n + (st.laws || []).length, 0);
    const { pdf: pdfC } = await printed(" (computed)");
    check("task sheet: &computed=1 prints the world's computed values for the bench on a page of their own", comp.includes(tr("Computed for this bench"))
      && (nLaws === 0 || (await page.locator(".ws .sheet.computed li").count()) === nLaws) && pages(pdfC) === pages(pdf0) + 1, { comp: comp.slice(0, 300), nLaws });
    // a variant (the teacher's task): its label and id, the set-up it preselects, its own goal
    for (const v of WS.variants || []) {
      await page.goto(inLang(`${base}/worksheet?demo=${WORLD}&variant=${v.id}`));
      await page.waitForFunction(() => document.body.dataset.ready === "1", null, { timeout: 20000 });
      const vt = await page.locator("#ws").innerText();
      const { sh } = await printed(` variant ${v.id}`);
      const vsteps = lab.steps.filter((st) => !v.steps || v.steps.includes(st.id));
      check(`task sheet variant ${v.id}: its label, its steps, its goal, the set-up it preselects`, vt.includes(tr(v.label))
        && sh.filter((x) => x.cls.includes("part")).length === vsteps.length && (!v.text || !v.text.goal || vt.includes(tr(v.text.goal)))
        && (!v.values || (await page.locator(".ws .preset").count()) === Object.keys(v.values).filter((sid) => vsteps.some((st) => st.id === sid)).length), { vt: vt.slice(0, 200) });
      // review R2-P F6: the variant's set-up as the controls write it (no raw «false», «real», «1.1» in Russian), its
      // heading by its name, not its raw id
      const presets = await page.$$eval(".ws .preset", (a) => a.map((x) => x.textContent.replace(/\s+/g, " ")));
      const wantP = vsteps.filter((st) => v.values && v.values[st.id]).map((st) => Object.entries(v.values[st.id]).map(([prm, val]) => {
        const c = (st.controls || []).find((x) => x.param === prm) || { label: prm, values: [val] };
        const u = typeof val === "number" && c.unit && !(c.labels && c.labels[c.values.indexOf(val)]) ? (tr(c.unit) === "°" ? "°" : " " + tr(c.unit)) : "";
        return `${tr(c.label)} ${valExp(c, val)}${u}`.replace(/\s+/g, " ");
      }));
      const head = (await page.locator(".ws .variant").innerText().catch(() => "")).trim();
      const missP = wantP.flatMap((list, i) => list.filter((x) => !(presets[i] || "").includes(x)));
      check(`task sheet variant ${v.id}: its set-up as the controls write it, its heading by its name (R2-P F6)`, presets.length === wantP.length && !missP.length
        && !presets.some((x) => /\b(true|false)\b/.test(x)) && (LANG !== "ru" || !presets.some((x) => /\d\.\d/.test(x))) && (!head.includes(v.id) || tr(v.label).includes(v.id)), { presets, miss: missP.slice(0, 3), head });
      await page.screenshot({ path: `${SHOTS}/worksheet_${WORLD}_${v.id}_${LANG}.png`, fullPage: true });
    }
    check("worksheet: no page error", errs.length === 0, { errs });
    await ctx.close();
  }
  if (W < 1000 && lab) {  // the worksheet at phone width: no horizontal scroll
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const page = await ctx.newPage();
    await page.goto(inLang(`${base}/worksheet?demo=${WORLD}`));
    await page.waitForFunction(() => document.body.dataset.ready === "1", null, { timeout: 20000 });
    const sw = await page.evaluate(() => document.scrollingElement.scrollWidth);
    check(`${tag0} worksheet: no horizontal scroll`, sw <= W, { sw });
    // review R2-P F16: a field's label on a line of its own, not squeezed into chrome.css's two-column grid («The / bench:»)
    const fl = await page.$$eval(".ws .field", (a) => a.map((f) => ({ f: f.getBoundingClientRect().width, b: f.querySelector(":scope > b").getBoundingClientRect().width, text: f.querySelector(":scope > b").textContent })));
    check(`${tag0} worksheet: each field's label on a line of its own (R2-P F16)`, fl.length > 0 && fl.every((x) => x.b >= 0.9 * x.f), { fl: fl.filter((x) => x.b < 0.9 * x.f).slice(0, 3) });
    await page.screenshot({ path: `${SHOTS}/worksheet_${WORLD}_${LANG}_${tag0}.png`, fullPage: true });
    await ctx.close();
  }
}

await br.close();
console.log(failed ? `FAILED: ${failed}` : "all passed");
process.exit(failed ? 1 : 0);
