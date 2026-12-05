// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// u46's screens in a browser (EX3 electricity design lfphys/sources/explore_EX3_electricity_2026-11-29_design.md §4.2,
// §6), in the language of LFVIZ_LANG (en by default), at every viewport size given (1280x800 and 390x844 by default).
// What the view drew where comes from its canvas's `__layout` (u46_electrons_in_wire/web/view.js):
//  - Watch, every caption (its chapter tick): the caption clear of the histogram's and the plot's panels; every label
//    inside the canvas and clear of the others;
//  - Explore «Drift and diffusion»: the default point and the grid's corners (1 electron, 10¹⁰), each at its first,
//    middle and last moment: the labels inside and apart, the histogram's bars and the magnified strip inside the
//    canvas; at 390 px the view, a control and the time bar on the screen together;
//  - Lab work, both parts: the labels inside and apart; at 390 px the view, the step's control, «Measure» and the time
//    bar on the screen together;
//  - every screen: no horizontal scroll, no page error; screenshots of every screen per language and size.
// Run against a PRIVATE server (never the shared one on 8479) with u46's recordings and atlases built by the code under
// test (site/record.py --world u46_electrons_in_wire --out DIR, served with LFVIZ_RECORDINGS=DIR):
//   sh -c "cp /t/lfi18n.mjs /v/u46_electrons_in_wire/tests/u46_screens.mjs /pw/ && node /pw/u46_screens.mjs 8757"
// Prints one JSON line per check and "all passed" or the number failed (exit code 1).
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { LANG, inLang, loadI18n } from "./lfi18n.mjs";

const port = process.argv[2] || "8757";
const SIZES = (process.argv[3] || "1280x800,390x844").split(",").map((s) => s.split("x").map(Number));
const base = `http://127.0.0.1:${port}`;
const SHOTS = process.env.SHOTS || "/pw/shots";
mkdirSync(SHOTS, { recursive: true });
const WORLD = "u46_electrons_in_wire";
let failed = 0;
const check = (name, ok, info = {}) => { if (!ok) failed++; console.log(JSON.stringify({ check: `${LANG} ${name}`, ok: !!ok, ...info })); };
const settle = (page, ms = 150) => page.evaluate((m) => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, m)))), ms);
const { t: tr } = await loadI18n(base);
const viz = await (await fetch(`${base}/api/viz/${WORLD}`)).json();
const scr = (k) => viz.screens.find((s) => s.kind === k);

const snap = (page) => page.evaluate(() => {
  const box = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return b.width && b.height ? { l: b.left, t: b.top, r: b.right, b: b.bottom } : null; };
  const S = document.querySelector(".dm-screen:not([hidden])");
  const cv = S.querySelector(".dm-stage canvas");
  const cap = S.querySelector(".dm-caption");
  return { L: cv && cv.__layout ? JSON.parse(JSON.stringify(cv.__layout)) : null, cvBox: box(cv),
    cap: cap && !cap.hidden && cap.textContent ? box(cap) : null, capText: cap ? cap.textContent : "",
    sw: document.scrollingElement.scrollWidth };
});
const meets = (a, b) => !!a && !!b && a.l < b.r - 0.5 && b.l < a.r - 0.5 && a.t < b.b - 0.5 && b.t < a.b - 0.5;
function labelsOk(L) {
  if (!L || !L.labels) return { ok: false, why: "no layout" };
  const out = L.labels.filter((q) => q.x0 < -0.5 || q.y0 < -0.5 || q.x1 > L.w + 0.5 || q.y1 > L.h + 0.5);
  const lap = [];
  for (let i = 0; i < L.labels.length; i++) for (let j = i + 1; j < L.labels.length; j++) {
    const a = L.labels[i], b = L.labels[j];
    if (a.x0 < b.x1 - 0.5 && b.x0 < a.x1 - 0.5 && a.y0 < b.y1 - 0.5 && b.y0 < a.y1 - 0.5) lap.push([a.text, b.text]);
  }
  return { ok: !out.length && !lap.length, out: out.slice(0, 3), lap: lap.slice(0, 3), n: L.labels.length };
}
// the panels and the bars inside the canvas
function boxesIn(L) {
  if (!L) return false;
  const ins = (b) => !b || (b[0] >= -0.5 && b[1] >= -0.5 && b[0] + b[2] <= L.w + 0.5 && b[1] + b[3] <= L.h + 0.5);
  return ins(L.bars) && ins(L.mag) && ins(L.plot) && ins(L.foil) && (!L.panels || (ins(L.panels.main) && ins(L.panels.side)));
}
// a phone: the control scrolled to just under the sticky view; it must lie whole between the view and the sticky
// bottom part (Explore's time bar, Lab work's dock with «Measure»)
async function together(page, ctlQ, bottomQ) {
  await page.locator(`.dm-screen:not([hidden]) ${ctlQ}`).first().scrollIntoViewIfNeeded();
  await settle(page);
  await page.evaluate(([c]) => {
    const S = document.querySelector(".dm-screen:not([hidden])");
    const ctl = S.querySelector(c).getBoundingClientRect(), st = S.querySelector(".dm-stage").getBoundingClientRect();
    window.scrollBy(0, ctl.top - st.bottom - 4);
  }, [ctlQ]);
  await settle(page);
  return page.evaluate(([c, b]) => {
    const r = (q) => { const e = document.querySelector(`.dm-screen:not([hidden]) ${q}`); if (!e) return null; const x = e.getBoundingClientRect(); return { top: x.top, bottom: x.bottom }; };
    const v = { H: innerHeight, canvas: r(".dm-stage canvas"), stage: r(".dm-stage"), ctl: r(c), bottom: r(b), measure: r(".dm-measure"), bar: r(".dm-bar") };
    const inView = (x) => x && x.top >= -1 && x.bottom <= v.H + 1;
    v.ok = inView(v.canvas) && inView(v.ctl) && inView(v.bar) && v.ctl.top >= v.stage.bottom - 1 && v.ctl.bottom <= v.bottom.top + 1;
    return v;
  }, [ctlQ, bottomQ]);
}

const br = await chromium.launch();
async function open(ctx, screen) {
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message.slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errs.push("console: " + m.text().slice(0, 200)); });
  await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=${screen}`));
  await page.waitForFunction((s) => document.querySelector(`.dm-screen[data-screen="${s}"]`) && !document.querySelector(`.dm-screen[data-screen="${s}"]`).hidden, screen, { timeout: 20000 });
  return { page, errs };
}
// the time bar (or an axis's slider) to a fraction of its length
const barTo = (page, frac) => page.evaluate((f) => {
  const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline");
  s.value = String(Math.round(Number(s.min || 0) + f * (Number(s.max) - Number(s.min || 0)))); s.dispatchEvent(new Event("input"));
}, frac);

for (const [W, H] of SIZES) {
  const tag = `${W}x${H}`, phone = W < 1000;
  // --- Watch: every caption -----------------------------------------------------------------------------------------
  {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const { page, errs } = await open(ctx, scr("watch").id);
    await page.waitForFunction(() => window.__lfWatch && window.__lfWatch.state.story, null, { timeout: 30000 });
    const nCaps = await page.locator(".dm-screen:not([hidden]) .dm-tick").count();
    const bad = [], lab = [];
    for (let k = 0; k < nCaps; k++) {
      await page.locator(".dm-screen:not([hidden]) .dm-tick").nth(k).click();
      await settle(page, 300);
      const s = await snap(page);
      const panels = s.L && s.L.panels && s.cvBox ? [s.L.panels.main, s.L.panels.side].filter(Boolean).map((p) => ({ l: s.cvBox.l + p[0], t: s.cvBox.t + p[1], r: s.cvBox.l + p[0] + p[2], b: s.cvBox.t + p[1] + p[3] })) : [];
      if (!s.cap || panels.some((p) => meets(s.cap, p))) bad.push({ k, cap: s.cap, panels, text: s.capText.slice(0, 60) });
      const lo = labelsOk(s.L);
      if (!lo.ok || !boxesIn(s.L)) lab.push({ k, lo });
      if (k === 0 || k === 2 || k === nCaps - 1) await page.screenshot({ path: `${SHOTS}/u46_watch_c${k}_${LANG}_${tag}.png` });
    }
    check(`${tag} watch: every caption (${nCaps}) is shown clear of the panels`, nCaps === 5 && !bad.length, { bad: bad.slice(0, 3) });
    check(`${tag} watch: every label inside the canvas and clear of the others`, !lab.length, { lab: lab.slice(0, 2) });
    const s = await snap(page);
    check(`${tag} watch: no horizontal scroll`, s.sw <= W, { sw: s.sw });
    check(`${tag} watch: no page error`, !errs.length, { errs });
    await ctx.close();
  }
  // --- Explore «Drift and diffusion» --------------------------------------------------------------------------------
  {
    const sid = "explore";
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const { page, errs } = await open(ctx, sid);
    const X = `(window.__lfExplore || {})[${JSON.stringify(sid)}]`;
    await page.waitForFunction(`${X} && ${X}.point()`, null, { timeout: 30000 });
    const mf = await page.evaluate(`${X}.atlas.manifest`);
    const grid = Object.fromEntries(mf.controls.map((c) => [c.param, c.values]));
    const pick = async (vals) => {
      await page.evaluate(([v, g, id]) => {
        const E = (window.__lfExplore || {})[id];
        for (const [p, x] of Object.entries(v)) {
          if (E.values()[p] === x) continue;
          const row = document.querySelector(`.dm-screen:not([hidden]) .dm-ctl[data-param="${p}"]`);
          const btn = row.querySelector(`button[data-value='${JSON.stringify(x)}']`);
          if (btn) btn.click(); else row.querySelectorAll(".dm-detent")[g[p].indexOf(x)].click();
        }
      }, [vals, grid, sid]);
      await page.waitForFunction(([v, id]) => { const p = (window.__lfExplore || {})[id].point(); return p && Object.entries(v).every(([k, x]) => p.values[k] === x); }, [vals, sid], { timeout: 30000 });
      await settle(page, 300);
    };
    const pts = [{ current: 1, area_mm2: 1, tagged: "1e10" }, { current: 10, area_mm2: 0.5, tagged: "1" },
      { current: 0.1, area_mm2: 2.5, tagged: "1e10" }, { current: 1, area_mm2: 1, tagged: "1e2" }, { current: 10, area_mm2: 2.5, tagged: "1e6" }];
    const bad = [];
    for (const [j, v] of pts.entries()) {
      await pick(v);
      for (const f of [0, 0.5, 1]) {
        await barTo(page, f);
        await settle(page, 200);
        const s = await snap(page);
        const lo = labelsOk(s.L);
        if (!lo.ok || !boxesIn(s.L) || !s.L.bars) bad.push({ v, f, lo, L: s.L && { bars: s.L.bars, mag: s.L.mag, plot: s.L.plot, w: s.L.w, h: s.L.h } });
        if (f === 1 && (j === 0 || j === 1)) await page.screenshot({ path: `${SHOTS}/u46_explore_p${j}_${LANG}_${tag}.png` });
      }
    }
    check(`${tag} explore: at ${pts.length} points and three moments each the labels are inside and apart, the panels inside`, !bad.length, { bad: bad.slice(0, 2) });
    if (phone) {
      const vis = await together(page, ".dm-ctl", ".dm-bar");
      check(`${tag} explore: the view, a control and the time bar on the screen together, the control between them`, vis.ok, vis);
    }
    const s2 = await snap(page);
    check(`${tag} explore: no horizontal scroll`, s2.sw <= W, { sw: s2.sw });
    check(`${tag} explore: no page error`, !errs.length, { errs });
    await ctx.close();
  }
  // --- Lab work: both parts ----------------------------------------------------------------------------------------
  {
    const lab = scr("lab");
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const { page, errs } = await open(ctx, lab.id);
    const LB = (body, timeout = 30000) => page.waitForFunction(`(() => { const s = window.__lfLab && window.__lfLab.step(); return ${body}; })()`, null, { timeout });
    await LB("s && s.cur");
    for (const [k, st] of lab.steps.entries()) {
      if (k > 0) {
        await page.evaluate((j) => document.querySelectorAll(".dm-screen:not([hidden]) .dm-steps button")[j].click(), k);
        await LB(`s && s.step.id === ${JSON.stringify(st.id)} && s.cur`);
      }
      const bad = [];
      for (const f of [0, 0.5, 1]) {
        await barTo(page, f);
        await settle(page, 300);
        const s = await snap(page);
        const lo = labelsOk(s.L);
        if (!lo.ok || !boxesIn(s.L)) bad.push({ f, lo });
      }
      check(`${tag} lab part ${k + 1}: the labels inside the canvas and apart at three positions`, !bad.length, { bad: bad.slice(0, 2) });
      if (phone) {
        const vis = await together(page, ".dm-card .dm-ctl", ".dm-dock");
        check(`${tag} lab part ${k + 1}: the view, the step's control, «${tr("Measure")}» and the time bar on the screen together`,
          vis.ok && vis.measure && vis.measure.top >= vis.ctl.bottom - 1 && vis.measure.bottom <= vis.H + 1, vis);
      }
      await page.evaluate(() => { window.scrollTo(0, 0); });
      await settle(page);
      await page.screenshot({ path: `${SHOTS}/u46_lab${k + 1}_${LANG}_${tag}.png` });
      const s = await snap(page);
      check(`${tag} lab part ${k + 1}: no horizontal scroll`, s.sw <= W, { sw: s.sw });
    }
    check(`${tag} lab: no page error`, !errs.length, { errs });
    await ctx.close();
  }
}
await br.close();
console.log(failed ? `${failed} failed` : "all passed");
process.exit(failed ? 1 : 0);
