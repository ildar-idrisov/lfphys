// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S26's screens in a browser (design lfphys/sources/explore_EX3_electricity_2026-11-29_design.md §3.2, §6; step W26), in
// the language of LFVIZ_LANG (en by default), at every viewport size given (1280x800 and 390x844 by default). What the
// view drew where comes from its canvases: the schematic's `__schematic` (player/js/schematic.js: its parts, their
// labels' places, the drawing's problems), the plot's `__layout` (s26_lamp_circuit/web/view.js: its labels' boxes):
//  - Watch «warmup» and «drift», every caption (its chapter tick): the caption covers neither the schematic nor the plot
//    (on a desktop it lies in the band the view leaves under them, on a phone under the view);
//  - Explore «The circuit», every element at 3.5 V played to its end: the drawing matches the circuit computed, every
//    plot label inside its canvas; on a phone the readouts under the view, not over the schematic, and the view, a
//    control and the time bar on the screen together;
//  - Lab work, every part at its end: the drawing matches the circuit; at 390 px the view, the step's control,
//    «Measure» and the time bar on the screen together;
//  - every screen: no horizontal scroll, no page error; screenshots of every screen per language and size.
// Run against a PRIVATE server (never the shared one on 8479) with S26's recordings and atlases built by the code under
// test (site/fixtures.py --world s26_lamp_circuit), with this file and tests/browser/lfi18n.mjs copied beside it:
//   node s26_screens.mjs <port> [sizes] [world]
// Prints one JSON line per check and "all passed" or the number failed (exit code 1).
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { LANG, inLang, loadI18n } from "./lfi18n.mjs";

const port = process.argv[2] || "8756";
const SIZES = (process.argv[3] || "1280x800,390x844").split(",").map((s) => s.split("x").map(Number));
const WORLD = process.argv[4] || "s26_lamp_circuit";
const base = `http://127.0.0.1:${port}`;
const SHOTS = process.env.SHOTS || "/pw/shots";
mkdirSync(SHOTS, { recursive: true });
let failed = 0;
const check = (name, ok, info = {}) => { if (!ok) failed++; console.log(JSON.stringify({ check: `${LANG} ${name}`, ok: !!ok, ...info })); };
const settle = (page, ms = 150) => page.evaluate((m) => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, m)))), ms);
await loadI18n(base);
const viz = await (await fetch(`${base}/api/viz/${WORLD}`)).json();
const explore = viz.screens.find((s) => s.kind === "explore");
const watch = viz.screens.find((s) => s.kind === "watch");
const lab = viz.screens.find((s) => s.kind === "lab");

const snap = (page) => page.evaluate(() => {
  const box = (e) => { if (!e || !e.offsetParent) return null; const b = e.getBoundingClientRect(); return b.width && b.height ? { l: b.left, t: b.top, r: b.right, b: b.bottom } : null; };
  const S = document.querySelector(".dm-screen:not([hidden])");
  const sc = S.querySelector(".sch-canvas"), pc = S.querySelector(".s26-plot");
  const cap = S.querySelector(".dm-caption");
  const sch = sc && sc.__schematic ? JSON.parse(JSON.stringify(sc.__schematic)) : null;
  return { sch, sc: box(sc), pc: box(pc), PL: pc && pc.__layout ? JSON.parse(JSON.stringify(pc.__layout)) : null,
    caption: cap && !cap.hidden ? box(cap) : null, readouts: box(S.querySelector(".dm-stage > .dm-readouts")),
    W: innerWidth, H: innerHeight, sw: document.documentElement.scrollWidth };
});
const hit = (a, b) => !!(a && b && a.l < b.r - 0.5 && b.l < a.r - 0.5 && a.t < b.b - 0.5 && b.t < a.b - 0.5);
function plotOutside(s) {
  if (!s.pc || !s.PL) return [];
  return (s.PL.labels || []).filter((lb) => lb.x < -1 || lb.y < -1 || lb.x + lb.w > s.PL.w + 1 || lb.y + lb.h > s.PL.h + 1).map((lb) => lb.text);
}
async function common(page, tag, errs) {
  const s = await snap(page);
  check(`${tag}: no horizontal scroll`, s.sw <= s.W, { scrollWidth: s.sw, width: s.W });
  check(`${tag}: no page error`, errs.length === 0, { errs: errs.slice(0, 3) });
}
const br = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
async function open(ctx, screen, extra = "") {
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message.slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errs.push("console: " + m.text().slice(0, 200)); });
  await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=${screen}${extra}`));
  await page.waitForFunction((sc) => { const e = document.querySelector(`.dm-screen[data-screen="${sc}"]`); return e && !e.hidden; }, screen, { timeout: 20000 });
  return { page, errs };
}
const toEnd = async (page) => { await page.evaluate(() => { const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); if (s) { s.value = s.max; s.dispatchEvent(new Event("input")); } }); await settle(page, 250); };
const vis = (page, prm) => page.evaluate((p) => {
  const r = (q) => { const e = document.querySelector(`.dm-screen:not([hidden]) ${q}`); if (!e) return null; const b = e.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom) }; };
  return { H: innerHeight, canvas: r(".sch-canvas"), ctl: r(`.dm-ctl[data-param="${p}"]`), measure: r(".dm-measure"), bar: r(".dm-bar") };
}, prm);

for (const [W, H] of SIZES) {
  const tag0 = `${W}x${H}`;
  // --- Watch: the story and «More recordings» ------------------------------------------------------------------------
  for (const rec of [watch.recording, ...(watch.more || [])]) {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const { page, errs } = await open(ctx, watch.id);
    await page.waitForFunction(() => window.__lfWatch && window.__lfWatch.state.story, null, { timeout: 60000 });
    if (rec !== watch.recording) {
      await page.locator(".dm-screen:not([hidden]) select.dm-more").selectOption(rec);
      await page.waitForFunction((r) => window.__lfWatch && window.__lfWatch.rec() === r && window.__lfWatch.state.story, rec, { timeout: 30000 });
      await settle(page, 500);
    }
    const n = await page.locator(".dm-screen:not([hidden]) .dm-tick").count();
    const covered = [];
    for (let k = 0; k < n; k++) {
      await page.locator(".dm-screen:not([hidden]) .dm-tick").nth(k).click();
      await settle(page, 500);
      const s = await snap(page);
      if (s.caption) {
        if (hit(s.caption, s.sc)) covered.push(`caption ${k}: the schematic`);
        if (hit(s.caption, s.pc)) covered.push(`caption ${k}: the plot`);
      }
      check(`${tag0} watch ${rec} caption ${k}: the drawing matches the circuit`, s.sch && !s.sch.problems.length, { problems: s.sch && s.sch.problems });
      await page.screenshot({ path: `${SHOTS}/s26_watch_${rec}_${k}_${LANG}_${tag0}.png`, fullPage: W < 1000 });
    }
    check(`${tag0} watch ${rec}: ${n} captions, none covers the schematic or the plot`, n >= 2 && !covered.length, { covered });
    await common(page, `${tag0} watch ${rec}`, errs);
    await ctx.close();
  }
  // --- Explore -------------------------------------------------------------------------------------------------------
  {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const { page, errs } = await open(ctx, explore.id);
    const X = `(window.__lfExplore || {})[${JSON.stringify(explore.id)}]`;
    await page.waitForFunction(`${X} && ${X}.point()`, null, { timeout: 60000 });
    const el = explore.controls[1], bad = [], probs = [];
    for (const v of el.values) {
      await page.locator(`.dm-screen:not([hidden]) .dm-ctl[data-param="${el.id}"] .dm-ctl-seg button[data-value='${JSON.stringify(v)}']`).evaluate((e) => e.click());
      await page.waitForFunction(`${X}.point() && ${X}.point().values[${JSON.stringify(el.id)}] === ${JSON.stringify(v)} && ${X}.point().W`, null, { timeout: 60000 });
      await toEnd(page);
      const s = await snap(page);
      if (!s.sch || s.sch.problems.length) probs.push(`${v}: ${s.sch ? s.sch.problems.join("; ") : "no schematic"}`);
      bad.push(...plotOutside(s).map((x) => `${v}: ${x}`));
      if (W < 1000 && s.readouts && hit(s.readouts, s.sc)) bad.push(`${v}: the readouts over the schematic`);
      await page.screenshot({ path: `${SHOTS}/s26_explore_${v}_${LANG}_${tag0}.png`, fullPage: W < 1000 });
    }
    check(`${tag0} explore: the drawing matches the circuit computed for every element`, !probs.length, { probs });
    check(`${tag0} explore: every plot label inside its canvas, the readouts not over the schematic`, !bad.length, { bad: bad.slice(0, 6) });
    if (W < 1000) {
      const prm = explore.controls[0].param;
      await page.locator(`.dm-screen:not([hidden]) .dm-ctl[data-param="${prm}"]`).first().scrollIntoViewIfNeeded();
      await settle(page, 100);
      const v = await vis(page, prm);
      const inV = (b) => b && b.top >= -1 && b.bottom <= v.H + 1;
      check(`${tag0} explore (phone): the view, a control and the time bar on the screen together`, inV(v.canvas) && inV(v.ctl) && inV(v.bar), v);
    }
    await common(page, `${tag0} explore`, errs);
    await ctx.close();
  }
  // --- Lab work: every part ------------------------------------------------------------------------------------------
  {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const { page, errs } = await open(ctx, lab.id);
    const LB = (body, timeout = 30000) => page.waitForFunction(`(() => { const s = window.__lfLab && window.__lfLab.step(); return ${body}; })()`, null, { timeout });
    await LB("s && s.cur", 60000);
    for (const [k, st] of lab.steps.entries()) {
      if (k > 0) { await page.locator(".dm-steps button").nth(k).click(); await LB(`s && s.step.id === ${JSON.stringify(st.id)} && s.cur`); }
      await toEnd(page);
      await page.screenshot({ path: `${SHOTS}/s26_lab_${st.id}_${LANG}_${tag0}.png`, fullPage: W < 1000 });
      const s = await snap(page);
      check(`${tag0} lab part ${k + 1} (${st.id}): the drawing matches the circuit computed`, s.sch && !s.sch.problems.length, { problems: s.sch && s.sch.problems });
      check(`${tag0} lab part ${k + 1} (${st.id}): every plot label inside its canvas`, !plotOutside(s).length, { out: plotOutside(s).slice(0, 5) });
      if (W < 1000) {
        const ctl = st.controls[0];
        await page.locator(`.dm-screen:not([hidden]) .dm-ctl[data-param="${ctl.param || ctl.id}"]`).first().scrollIntoViewIfNeeded();
        await settle(page, 100);
        const v = await vis(page, ctl.param || ctl.id);
        const inV = (b) => b && b.top >= -1 && b.bottom <= v.H + 1;
        check(`${tag0} lab part ${k + 1} (phone): the view, the step's control, «Measure» and the time bar on the screen together`,
          inV(v.canvas) && inV(v.ctl) && inV(v.measure) && inV(v.bar) && v.ctl.bottom <= Math.min(v.measure.top, v.bar.top) + 1, v);
      }
    }
    await common(page, `${tag0} lab`, errs);
    await ctx.close();
  }
}
await br.close();
console.log(failed ? `${failed} failed` : "all passed");
process.exit(failed ? 1 : 0);
