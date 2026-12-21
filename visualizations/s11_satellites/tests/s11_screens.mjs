// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S11's view on its screens in a browser, in the language of LFVIZ_LANG (en by default), at every viewport size given
// (1280x800 and 390x844 by default). What the view drew where comes from the canvas's `__layout`
// (s11_satellites/web/view.js, written at every frame): the body, the mountain, the scale bar, the ball, the labels
// (each with its box) and the marks.
//  - Explore, at every computed point (the 144 of the atlas), at its start and at its end: every label inside the canvas
//    and clear of every other label, the mountain (or tower) and the scale bar drawn, and on a phone no label under the
//    readouts laid over the view's top;
//  - Watch: at every caption (and at the last frame before the next one) the caption, laid over the stage on a wide
//    screen, covers neither the ball nor a landing's or an apsis's mark or label; in «equator», with «the path seen
//    from the turning ground» on, that path starts at the mountain's (the tower's) top as the ground has turned it
//    (review R-a S11-4);
//  - Lab work: every part's points drawn with their labels inside the canvas (the satellites and Jupiter's moons too);
//  - on every screen no horizontal scroll and no page error; screenshots.
// Run against a PRIVATE server with S11's atlases built by the code under test (site/record.py --world s11_satellites or
// site/fixtures.py --world s11_satellites), never the shared one on 8479; the commands are those of
// tests/browser/demo_screens.mjs, with this file:
//   sh -c "cp /v/tests/browser/lfi18n.mjs /v/s11_satellites/tests/s11_screens.mjs /pw/ && node /pw/s11_screens.mjs 8711"
// Prints one JSON line per check and "all passed" or the number failed (exit code 1).
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { LANG, inLang } from "./lfi18n.mjs";

const port = process.argv[2] || "8711";
const SIZES = (process.argv[3] || "1280x800,390x844").split(",").map((s) => s.split("x").map(Number));
const base = `http://127.0.0.1:${port}`;
const SHOTS = process.env.SHOTS || "/pw/shots";
mkdirSync(SHOTS, { recursive: true });
const WORLD = "s11_satellites";
let failed = 0;
const check = (name, ok, info = {}) => { if (!ok) failed++; console.log(JSON.stringify({ check: `${LANG} ${name}`, ok: !!ok, ...info })); };
const settle = (page, ms = 60) => page.evaluate((m) => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, m)))), ms);
const X = "(window.__lfExplore || {}).explore";
const layout = (page) => page.evaluate(() => { const c = document.querySelector(".dm-screen:not([hidden]) .dm-stage canvas"); return c && c.__layout ? JSON.parse(JSON.stringify(c.__layout)) : null; });
const overlap = (a, b) => !!(a && b && a[0] < b[2] - 0.5 && b[0] < a[2] - 0.5 && a[1] < b[3] - 0.5 && b[1] < a[3] - 0.5);
const inside = (b, L) => b[0] >= -1 && b[1] >= -1 && b[2] <= L.W + 1 && b[3] <= L.H + 1;
// a screenshot is for the eye, not a check: one that times out on a loaded host is said and skipped
const shot = async (page, path) => { try { await page.screenshot({ path, timeout: 60000 }); } catch (e) { console.log(JSON.stringify({ note: `screenshot skipped: ${String(e).slice(0, 80)}`, path })); } };
const scrub = async (page, k) => { await page.evaluate((j) => { const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); s.value = String(j); s.dispatchEvent(new Event("input")); }, k); await settle(page, 60); };

// the labels of a frame: inside the canvas, clear of each other
function labelProblems(L) {
  if (!L) return ["no layout"];
  const out = [];
  const labs = L.labels || [];
  for (const a of labs) if (!inside(a.box, L)) out.push(`${a.kind} out of the canvas`);
  for (let i = 0; i < labs.length; i++) for (let j = i + 1; j < labs.length; j++) if (overlap(labs[i].box, labs[j].box)) out.push(`${labs[i].kind} over ${labs[j].kind}`);
  return out;
}
async function noOverflow(page, tag) {
  const r = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, W: innerWidth }));
  check(`${tag}: no horizontal scroll`, r.sw <= r.W, r);
}

const br = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
for (const [W, H] of SIZES) {
  const tag = `${W}x${H}`;
  // --- Explore: every point --------------------------------------------------------------------------------------------
  {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const page = await ctx.newPage();
    const errs = [];
    page.on("pageerror", (e) => errs.push(e.message.slice(0, 200)));
    page.on("console", (m) => { if (m.type() === "error") errs.push("console: " + m.text().slice(0, 200)); });
    await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=explore`));
    await page.waitForFunction(`${X} && ${X}.point()`, null, { timeout: 30000 });
    const mf = await page.evaluate(`${X}.atlas.manifest`);
    const grid = Object.fromEntries(mf.controls.map((c) => [c.param, c.values]));
    const pick = async (vals) => {
      await page.evaluate(([v, g]) => {
        const E = (window.__lfExplore || {}).explore;
        for (const [p, x] of Object.entries(v)) {
          if (E.values()[p] === x) continue;
          const row = document.querySelector(`.dm-screen:not([hidden]) .dm-ctl[data-param="${p}"]`);
          const seg = row.querySelector(`.dm-ctl-seg button[data-value='${JSON.stringify(x)}']`);
          if (seg) seg.click(); else row.querySelectorAll(".dm-detent")[g[p].indexOf(x)].click();
        }
      }, [vals, grid]);
      await page.waitForFunction(([v]) => { const p = (window.__lfExplore || {}).explore.point(); return p && Object.entries(v).every(([k, x]) => p.values[k] === x); }, [vals], { timeout: 20000 });
      await settle(page);
    };
    const bad = [], noMountain = [], noScale = [], underRo = [];
    let n = 0;
    for (const where of grid.where) for (const tower of grid.tower) for (const v of grid.v_kms) {
      await pick({ where, tower, v_kms: v });
      const nF = await page.evaluate(`${X}.point().W.frames.length`);
      for (const k of [0, nF - 1]) {
        await scrub(page, k);
        const L = await layout(page);
        n++;
        const p = labelProblems(L);
        if (p.length) bad.push({ where, tower, v, k, p: p.slice(0, 3) });
        if (!L || !L.mountain) noMountain.push({ where, tower, v, k });
        if (!L || !L.scale || !inside(L.scale, L)) noScale.push({ where, tower, v, k });
        if (W < 600) {  // the readouts laid over the view's top: the title under them
          const r = await page.evaluate(() => {
            const st = document.querySelector(".dm-screen:not([hidden]) .dm-stage"), ro = st && st.querySelector(":scope > .dm-readouts");
            const c = st && st.querySelector("canvas");
            if (!ro || !c) return null;
            const a = ro.getBoundingClientRect(), b = c.getBoundingClientRect();
            return a.height > 0 ? [a.left - b.left, a.top - b.top, a.right - b.left, a.bottom - b.top] : null;
          });
          const under = L && r ? (L.labels || []).filter((x) => overlap(r, x.box)) : [];
          if (under.length) underRo.push({ where, tower, v, k, labels: under.map((x) => x.kind), ro: r });
        }
      }
      if (where === "east" && tower === "tower_geo" && v === 0) {
        await page.evaluate(() => window.scrollTo(0, 0));
        await shot(page, `${SHOTS}/s11_explore_geo_${LANG}_${tag}.png`);
      }
    }
    check(`${tag} explore: at the start and the end of every point every label inside the canvas and clear of the others`, n === 2 * 144 && !bad.length, { frames: n, nbad: bad.length, bad: bad.slice(0, 5) });
    check(`${tag} explore: the mountain or the tower drawn at every point`, !noMountain.length, { bad: noMountain.slice(0, 5) });
    check(`${tag} explore: the scale bar drawn inside the canvas at every point`, !noScale.length, { bad: noScale.slice(0, 5) });
    if (W < 600) check(`${tag} explore (phone): no label under the readouts laid over the view`, !underRo.length, { bad: underRo.slice(0, 5) });
    await noOverflow(page, `${tag} explore`);
    check(`${tag} explore: no page error`, errs.length === 0, { errs: errs.slice(0, 5) });
    await ctx.close();
  }
  // --- Watch: a caption never covers the ball or a mark -----------------------------------------------------------------
  for (const rec of ["cannon", "equator"]) {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const page = await ctx.newPage();
    const errs = [];
    page.on("pageerror", (e) => errs.push(e.message.slice(0, 200)));
    await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=watch`));
    await page.waitForFunction(() => window.__lfWatch && window.__lfWatch.state.story, null, { timeout: 30000 });
    if (rec !== "cannon") {
      await page.locator(".dm-screen:not([hidden]) select.dm-more").selectOption(rec);
      await page.waitForFunction((r) => { const s = window.__lfWatch && window.__lfWatch.state; return s && s.rec && s.rec.id === r && s.story; }, rec, { timeout: 30000 });
      await settle(page, 300);
    }
    const caps = await page.evaluate(() => window.__lfWatch.state.story.captions.map((c) => c.step));
    const nSteps = await page.evaluate(() => window.__lfWatch.state.story.steps.length);
    const bad = [], labs = [], groundOff = [];
    let groundSeen = 0, groundTurn = 0;
    if (rec === "equator") {  // the overlay «the path seen from the turning ground» on
      await page.evaluate(() => { const cb = document.querySelector('.dm-screen:not([hidden]) input[data-overlay="ground"]');
        if (cb && !cb.checked) { cb.checked = true; cb.dispatchEvent(new Event("change")); } });
      await settle(page, 80);
    }
    const at = async (k) => {
      await scrub(page, k);
      await settle(page, 80);
      const r = await page.evaluate(() => {
        const scr = document.querySelector(".dm-screen:not([hidden])"), c = scr.querySelector(".dm-stage canvas"), cap = scr.querySelector(".dm-caption");
        const a = c.getBoundingClientRect(), b = cap.getBoundingClientRect();
        return { L: c.__layout ? JSON.parse(JSON.stringify(c.__layout)) : null, cap: [b.left - a.left, b.top - a.top, b.right - a.left, b.bottom - a.top], over: getComputedStyle(cap).position === "absolute" };
      });
      if (!r.L) { bad.push({ k, why: "no layout" }); return; }
      if (rec === "equator" && r.L.ground && r.L.top) {
        groundSeen++;
        groundTurn = Math.max(groundTurn, Math.abs(r.L.ground.turn || 0));
        const d = Math.hypot(r.L.ground.start[0] - r.L.top[0], r.L.ground.start[1] - r.L.top[1]);
        if (d > 2) groundOff.push({ k, d: Math.round(d), start: r.L.ground.start.map(Math.round), top: r.L.top.map(Math.round) });
      }
      const p = labelProblems(r.L);
      if (p.length) labs.push({ k, p: p.slice(0, 3) });
      if (!r.over) return;  // a caption in its own place (a phone) covers nothing
      const hit = [["ball", r.L.ball], ...(r.L.marks || []).map((m) => [m.kind, m.box]), ...(r.L.labels || []).filter((x) => x.kind !== "title").map((x) => [x.kind, x.box])]
        .filter(([, box]) => overlap(r.cap, box)).map(([kind]) => kind);
      if (hit.length) bad.push({ k, hit, cap: r.cap });
    };
    for (const [j, k] of caps.entries()) {
      await at(k);
      await at(Math.max(k, (j + 1 < caps.length ? caps[j + 1] : nSteps) - 1));
    }
    check(`${tag} watch «${rec}»: a caption never covers the ball, a mark or a label`, caps.length > 0 && !bad.length, { caps: caps.length, bad: bad.slice(0, 4) });
    check(`${tag} watch «${rec}»: every label inside the canvas and clear of the others`, !labs.length, { bad: labs.slice(0, 4) });
    // (the frames include each world's last, where the ground has turned by up to 24° on the east shot)
    if (rec === "equator") check(`${tag} watch «equator»: the path seen from the turning ground starts at the mountain's or the tower's top as the ground has turned it`, groundSeen > 0 && groundTurn > 0.1 && !groundOff.length, { frames: groundSeen, largest_turn_deg: Math.round(groundTurn * 180 / Math.PI * 10) / 10, bad: groundOff.slice(0, 4) });
    await page.evaluate(() => window.scrollTo(0, 0));
    await shot(page, `${SHOTS}/s11_watch_${rec}_${LANG}_${tag}.png`);
    await noOverflow(page, `${tag} watch «${rec}»`);
    check(`${tag} watch «${rec}»: no page error`, errs.length === 0, { errs });
    await ctx.close();
  }
  // --- Lab work: every part's points drawn -------------------------------------------------------------------------------
  {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const page = await ctx.newPage();
    const errs = [];
    page.on("pageerror", (e) => errs.push(e.message.slice(0, 200)));
    await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=lab`));
    const LB = (body, timeout = 20000) => page.waitForFunction(`(() => { const s = window.__lfLab && window.__lfLab.step(); return ${body}; })()`, null, { timeout });
    await LB("s && s.cur");
    const bad = [];
    const parts = await page.locator(".dm-screen:not([hidden]) .dm-steps button").count();
    for (let i = 0; i < Math.max(parts, 1); i++) {
      if (parts) { await page.locator(".dm-screen:not([hidden]) .dm-steps button").nth(i).click(); await LB("s && s.cur && !s.pending"); }
      const ctl = await page.evaluate(() => { const s = window.__lfLab.step(); return { id: s.step.id, controls: s.step.controls || [] }; });
      const c = ctl.controls[0];
      for (const v of (c ? c.values : [null])) {
        if (c) {
          const key = c.param || c.id;
          await page.evaluate(([p, x]) => { const row = document.querySelector(`.dm-screen:not([hidden]) .dm-ctl[data-param="${p}"]`);
            const seg = row && row.querySelector(`.dm-ctl-seg button[data-value='${JSON.stringify(x)}']`); if (seg) seg.click(); }, [key, v]);
          await LB(`s.cur && s.cur.pt && s.cur.pt.values[${JSON.stringify(key)}] === ${JSON.stringify(v)} && !s.pending`).catch(() => {});
        }
        await page.locator(".dm-screen:not([hidden]) .dm-play").click();
        await LB("s.cur && s.cur.launchedAt !== null");
        await page.evaluate(() => { const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); s.value = s.max; s.dispatchEvent(new Event("input")); });
        await settle(page, 80);
        const L = await layout(page);
        const p = labelProblems(L);
        if (p.length || !L.body) bad.push({ step: ctl.id, v, p: p.slice(0, 3), body: !!(L && L.body) });
      }
      await page.evaluate(() => window.scrollTo(0, 0));
      await shot(page, `${SHOTS}/s11_lab_${ctl.id}_${LANG}_${tag}.png`);
    }
    check(`${tag} lab: every part's points drawn with their labels inside the canvas, clear of each other`, !bad.length, { bad: bad.slice(0, 5) });
    await noOverflow(page, `${tag} lab`);
    check(`${tag} lab: no page error`, errs.length === 0, { errs });
    await ctx.close();
  }
}
await br.close();
console.log(failed ? `FAILED: ${failed}` : "all passed");
process.exit(failed ? 1 : 0);
