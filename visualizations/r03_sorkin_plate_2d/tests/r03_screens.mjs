// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// r03's screens in a browser (RB1 design lfphys/sources/explore_RB1_2026-12-14_design.md §3.6), in the language of
// LFVIZ_LANG (en by default), at every viewport size given (1280x800 and 390x844 by default). What the view drew where
// comes from its canvas's `__layout` (r03_sorkin_plate_2d/web/view.js); r01's checks (r01_ab_switch_2d/tests/r01_screens.mjs):
//  - Watch, every caption (its chapter tick): the caption clear of the view's panels; every label inside the canvas
//    and clear of the others;
//  - Explore «Closing a slit», «Slit width», «Wall», «Window in a light sheet» (axis screens over the energy): every
//    point of the grid at its first, middle and last energy: the labels inside and apart, none cut short with a number
//    in it (review R-W3, W3-4), no far-field value printed below the point's threshold (W3-1), the panels inside the
//    canvas;
//    the readouts present; at 390 px the view, a control and the time bar on the screen together;
//  - every screen: no horizontal scroll, no page error; screenshots of every screen per language and size.
// Run against a PRIVATE server (never the shared one on 8479) with r03's recordings and atlases built by the code under
// test (site/record.py --world r03_sorkin_plate_2d --out DIR, served with LFVIZ_RECORDINGS=DIR):
//   sh -c "cp /t/lfi18n.mjs /v/r03_sorkin_plate_2d/tests/r03_screens.mjs /pw/ && node /pw/r03_screens.mjs 8758"
// Arguments: <port> [sizes] [screens: e.g. watch,closing]. Prints one JSON line per check and "all passed" or the number
// failed (exit code 1).
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { LANG, inLang } from "./lfi18n.mjs";

const port = process.argv[2] || "8758";
const SIZES = (process.argv[3] || "1280x800,390x844").split(",").map((s) => s.split("x").map(Number));
const ONLY = (process.argv[4] || "").split(",").filter(Boolean);  // optional: only these screens (ids)
const want = (id) => !ONLY.length || ONLY.includes(id);
const base = `http://127.0.0.1:${port}`;
const SHOTS = process.env.SHOTS || "/pw/shots";
mkdirSync(SHOTS, { recursive: true });
const WORLD = "r03_sorkin_plate_2d";
let failed = 0;
const check = (name, ok, info = {}) => { if (!ok) failed++; console.log(JSON.stringify({ check: `${LANG} ${name}`, ok: !!ok, ...info })); };
const settle = (page, ms = 150) => page.evaluate((m) => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, m)))), ms);
const viz = await (await fetch(`${base}/api/viz/${WORLD}`)).json();

const snap = (page) => page.evaluate(() => {
  const box = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return b.width && b.height ? { l: b.left, t: b.top, r: b.right, b: b.bottom } : null; };
  const S = document.querySelector(".dm-screen:not([hidden])");
  const cv = S.querySelector(".dm-stage canvas");
  const cap = S.querySelector(".dm-caption");
  const ro = [...S.querySelectorAll(".dm-readout")].map((e) => e.textContent);
  return { L: cv && cv.__layout ? JSON.parse(JSON.stringify(cv.__layout)) : null, cvBox: box(cv),
    cap: cap && !cap.hidden && cap.textContent ? box(cap) : null, capText: cap ? cap.textContent : "",
    sw: document.scrollingElement.scrollWidth, ro };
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
  // a label cut short («…») that carries a number hides part of a value (review R-W3, W3-4)
  const cut = L.labels.filter((q) => /…$/.test(q.text) && /\d/.test(q.text)).map((q) => q.text);
  // nothing below the point's threshold is printed as a value (W3-1): what the view says it printed at θ = 0
  const below = (L.shown || []).filter((q) => q.v !== null && q.v !== undefined && !(Math.abs(q.v) >= q.thr));
  return { ok: !out.length && !lap.length && !cut.length && !below.length, out: out.slice(0, 3), lap: lap.slice(0, 3),
    cut: cut.slice(0, 3), below: below.slice(0, 3), n: L.labels.length };
}
function boxesIn(L) {
  if (!L || !L.panels) return false;
  const ins = (b) => !b || (b[0] >= -0.5 && b[1] >= -0.5 && b[0] + b[2] <= L.w + 0.5 && b[1] + b[3] <= L.h + 0.5);
  return Object.values(L.panels).every(ins) && (!L.plots || Object.values(L.plots).every(ins)) && ins(L.map);
}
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
    const v = { H: innerHeight, canvas: r(".dm-stage canvas"), stage: r(".dm-stage"), ctl: r(c), bottom: r(b), bar: r(".dm-bar") };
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
const barTo = (page, frac) => page.evaluate((f) => {
  const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline");
  s.value = String(Math.round(Number(s.min || 0) + f * (Number(s.max) - Number(s.min || 0)))); s.dispatchEvent(new Event("input"));
}, frac);
const product = (lists) => lists.reduce((acc, l) => acc.flatMap((a) => l.map((x) => [...a, x])), [[]]);

for (const [W, H] of SIZES) {
  const tag = `${W}x${H}`, phone = W < 1000;
  // --- Watch: every caption -----------------------------------------------------------------------------------------
  if (want("watch")) {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const { page, errs } = await open(ctx, "watch");
    await page.waitForFunction(() => window.__lfWatch && window.__lfWatch.state.story, null, { timeout: 60000 });
    const nCaps = await page.locator(".dm-screen:not([hidden]) .dm-tick").count();
    const bad = [], lab = [];
    for (let k = 0; k < nCaps; k++) {
      await page.locator(".dm-screen:not([hidden]) .dm-tick").nth(k).click();
      await settle(page, 300);
      const s = await snap(page);
      const panels = s.L && s.L.panels && s.cvBox ? Object.values(s.L.panels).map((p) => ({ l: s.cvBox.l + p[0], t: s.cvBox.t + p[1], r: s.cvBox.l + p[0] + p[2], b: s.cvBox.t + p[1] + p[3] })) : [];
      if (!s.cap || panels.some((p) => meets(s.cap, p))) bad.push({ k, cap: s.cap, panels, text: s.capText.slice(0, 60) });
      const lo = labelsOk(s.L);
      if (!lo.ok || !boxesIn(s.L)) lab.push({ k, lo });
      await page.screenshot({ path: `${SHOTS}/r03_watch_c${k}_${LANG}_${tag}.png` });
    }
    const want = (viz.recordings.find((r) => r.id === "eight") || {}).captions;
    check(`${tag} watch: every caption (${nCaps}) is shown clear of the panels`, nCaps >= 4 && (!want || nCaps === want.length) && !bad.length, { bad: bad.slice(0, 3) });
    check(`${tag} watch: every label inside the canvas and clear of the others`, !lab.length, { lab: lab.slice(0, 2) });
    const s = await snap(page);
    check(`${tag} watch: no horizontal scroll`, s.sw <= W, { sw: s.sw });
    check(`${tag} watch: no page error`, !errs.length, { errs });
    await ctx.close();
  }
  // --- Explore: every point at three energies ----------------------------------------------------------------------------
  for (const sc of viz.screens.filter((x) => x.kind === "explore" && want(x.id))) {
    const sid = sc.id;
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const { page, errs } = await open(ctx, sid);
    const X = `(window.__lfExplore || {})[${JSON.stringify(sid)}]`;
    await page.waitForFunction(`${X} && ${X}.point()`, null, { timeout: 60000 });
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
      await page.waitForFunction(([v, id]) => { const p = (window.__lfExplore || {})[id].point(); return p && Object.entries(v).every(([k, x]) => p.values[k] === x); }, [vals, sid], { timeout: 60000 });
      await settle(page, 300);
    };
    // the points the atlas holds (a refused point has none: a dev build's tiny geometry refuses some walls)
    const keys = Object.keys(grid), pts = product(keys.map((k) => grid[k])).map((c) => Object.fromEntries(keys.map((k, i) => [k, c[i]])))
      .filter((_, i) => mf.points[i] && mf.points[i][0]);
    const bad = [];
    let noRead = 0;
    for (const [j, v] of pts.entries()) {
      await pick(v);
      for (const f of [0, 0.5, 1]) {
        await barTo(page, f);
        await settle(page, 200);
        const s = await snap(page);
        const lo = labelsOk(s.L);
        if (!lo.ok || !boxesIn(s.L)) bad.push({ v, f, lo });
        if (f === 1 && (!s.ro.length || s.ro.every((x) => /—\s*$/.test(x)))) noRead++;
        if (f === 1 && j < 2) await page.screenshot({ path: `${SHOTS}/r03_${sid}_p${j}_${LANG}_${tag}.png` });
      }
    }
    check(`${tag} ${sid}: at all ${pts.length} points and three positions each the labels are inside and apart, the panels inside`, !bad.length, { bad: bad.slice(0, 2) });
    check(`${tag} ${sid}: the readouts show values at the end of every point`, noRead === 0, { noRead });
    if (phone) {
      const vis = await together(page, ".dm-ctl", ".dm-bar");
      check(`${tag} ${sid}: the view, a control and the time bar on the screen together, the control between them`, vis.ok, vis);
    }
    const s2 = await snap(page);
    check(`${tag} ${sid}: no horizontal scroll`, s2.sw <= W, { sw: s2.sw });
    check(`${tag} ${sid}: no page error`, !errs.length, { errs });
    await ctx.close();
  }
}
await br.close();
console.log(failed ? `${failed} failed` : "all passed");
process.exit(failed ? 1 : 0);
