// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S34's screens in a browser (design lfphys/sources/explore_AB4_2026-12-19_design.md §3.2; step W34), in the language
// of LFVIZ_LANG (en by default), at every viewport size given (1280x800 and 390x844 by default). What the view drew
// where comes from its canvas's `__layout` (s34_mirrors/web/view.js: the bench, the image, the strip's thumbnails, the
// labels' boxes, the Watch's caption band):
//  - Watch «flash», every caption (its chapter tick): the caption never covers a label (on a desktop it lies in the
//    band the view leaves under everything); the rays grow as the light's front runs (more of the disc lit at the last
//    caption than at the first);
//  - Explore «Law of reflection», every mirror at 0°, 40° and 80°: every label inside the canvas, the reflected rays
//    drawn (pixels of the rays' colours away from the incident ray);
//  - Explore «Plane mirror» and «Concave and convex», every point at its first, middle and last
//    position: a thumbnail per position, every label, the bench and the image inside the canvas, the card drawn across
//    the reflected axis (W34 drew it along the axis; found in the processing of review AB4-S34); on a phone the
//    readouts under the view and the view, a control and the time bar on the screen together;
//  - «Concave and convex» with the mirror straight (review AB4-S34 F-3): every drawn ray ends at the card's back at
//    every position shown, and the image readouts say that no light reaches the card instead of a value; turned by 10°
//    some rays pass the card at the farthest position;
//  - Lab work's part 2 (the plate and the second candle) at its first and last position: the labels inside;
//  - every screen: no horizontal scroll, no page error; screenshots of every screen per language and size.
// Run against a PRIVATE server (never the shared one on 8479) with S34's recordings and atlases built by the code under
// test, with this file and tests/browser/lfi18n.mjs copied beside it:
//   sh -c "cp /t/lfi18n.mjs /v/s34_mirrors/tests/s34_screens.mjs /pw/ && node /pw/s34_screens.mjs 8734"
// Prints one JSON line per check and "all passed" or the number failed (exit code 1).
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { LANG, inLang, loadI18n } from "./lfi18n.mjs";

const port = process.argv[2] || "8734";
const SIZES = (process.argv[3] || "1280x800,390x844").split(",").map((s) => s.split("x").map(Number));
const WORLD = process.argv[4] || "s34_mirrors";
const base = `http://127.0.0.1:${port}`;
const SHOTS = process.env.SHOTS || "/pw/shots";
mkdirSync(SHOTS, { recursive: true });
let failed = 0;
const check = (name, ok, info = {}) => { if (!ok) failed++; console.log(JSON.stringify({ check: `${LANG} ${name}`, ok: !!ok, ...info })); };
const settle = (page, ms = 150) => page.evaluate((m) => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, m)))), ms);
const { t: tr } = await loadI18n(base);
const viz = await (await fetch(`${base}/api/viz/${WORLD}`)).json();
const watch = viz.screens.find((s) => s.kind === "watch");
const disc = viz.screens.find((s) => s.id === "disc");
const strips = viz.screens.filter((s) => s.id === "plane" || s.id === "curved");
const lab = viz.screens.find((s) => s.kind === "lab");

const snap = (page) => page.evaluate(() => {
  const box = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return b.width && b.height ? { l: b.left, t: b.top, r: b.right, b: b.bottom } : null; };
  const S = document.querySelector(".dm-screen:not([hidden])");
  const c = S.querySelector(".dm-stage canvas");
  const cap = S.querySelector(".dm-caption");
  return { cv: box(c), L: c && c.__layout ? JSON.parse(JSON.stringify(c.__layout)) : null,
    caption: cap && !cap.hidden ? box(cap) : null, readouts: box(S.querySelector(".dm-stage > .dm-readouts")),
    W: innerWidth, H: innerHeight, sw: document.documentElement.scrollWidth };
});
// |cos| of the angle between the drawn card and the drawn reflected axis (0: the card across the axis), from the layout
const across = (L) => {
  if (!L || !L.card || !L.axisLine) return null;
  const [a, b, c, d] = L.card, [e, f, g, h] = L.axisLine, u = [c - a, d - b], v = [g - e, h - f];
  return Math.abs(u[0] * v[0] + u[1] * v[1]) / (Math.hypot(...u) * Math.hypot(...v) || 1);
};
const hit = (a, b) => !!(a && b && a.l < b.r - 0.5 && b.l < a.r - 0.5 && a.t < b.b - 0.5 && b.t < a.b - 0.5);
const onPage = (cv, [x, y, w, h]) => ({ l: cv.l + x, t: cv.t + y, r: cv.l + x + w, b: cv.t + y + h });
function outside(s, keys = []) {
  if (!s.L) return ["no layout"];
  const out = [];
  for (const lb of s.L.labels || []) if (lb.x < -1 || lb.y < -1 || lb.x + lb.w > s.L.w + 1 || lb.y + lb.h > s.L.h + 1) out.push(lb.text);
  for (const k of keys) {
    const [x, y, w, h] = s.L[k] || [0, 0, 0, 0];
    if (!s.L[k] || x < -1 || y < -1 || x + w > s.L.w + 1 || y + h > s.L.h + 1) out.push(k);
  }
  return out;
}
async function common(page, tag, errs) {
  const s = await snap(page);
  check(`${tag}: no horizontal scroll`, s.sw <= s.W, { scrollWidth: s.sw, width: s.W });
  check(`${tag}: no page error`, errs.length === 0, { errs: errs.slice(0, 3) });
}
const br = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
async function open(ctx, screen) {
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message.slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errs.push("console: " + m.text().slice(0, 200)); });
  await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=${screen}`));
  await page.waitForFunction((sc) => { const e = document.querySelector(`.dm-screen[data-screen="${sc}"]`); return e && !e.hidden; }, screen, { timeout: 20000 });
  return { page, errs };
}
const setTimeline = async (page, frac) => { await page.evaluate((f) => { const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); if (s) { s.value = Math.round(f * Number(s.max)); s.dispatchEvent(new Event("input")); } }, frac); await settle(page); };
// the canvas's pixels that are neither the background nor grey: drawn rays (coloured)
const colouredPixels = (page) => page.evaluate(() => {
  const c = document.querySelector(".dm-screen:not([hidden]) .dm-stage canvas"), g = c.getContext("2d");
  const d = g.getImageData(0, 0, c.width, c.height).data;
  let n = 0;
  for (let i = 0; i < d.length; i += 16) { const r = d[i], gg = d[i + 1], b = d[i + 2]; if (Math.max(r, gg, b) - Math.min(r, gg, b) > 40) n++; }
  return n;
});
const pick = async (page, ctl, v) => {
  const id = ctl.param || ctl.id;
  const seg = page.locator(`.dm-screen:not([hidden]) .dm-ctl[data-param="${id}"] .dm-ctl-seg button[data-value='${JSON.stringify(v)}']`);
  if (await seg.count()) await seg.evaluate((e) => e.click());
  else await page.locator(`.dm-screen:not([hidden]) .dm-ctl[data-param="${id}"] .dm-detent`).nth(ctl.values.indexOf(v)).evaluate((e) => e.click());
};

for (const [W, H] of SIZES) {
  const tag0 = `${W}x${H}`;
  // --- Watch -----------------------------------------------------------------------------------------------------------
  {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const { page, errs } = await open(ctx, watch.id);
    await page.waitForFunction(() => window.__lfWatch && window.__lfWatch.state.story, null, { timeout: 60000 });
    const n = await page.locator(".dm-screen:not([hidden]) .dm-tick").count();
    const covered = [], lit = [];
    for (let k = 0; k < n; k++) {
      await page.locator(".dm-screen:not([hidden]) .dm-tick").nth(k).click();
      await settle(page, 500);
      const s = await snap(page);
      if (s.caption && s.L) for (const lb of s.L.labels || []) if (hit(s.caption, onPage(s.cv, [lb.x, lb.y, lb.w, lb.h]))) covered.push(`caption ${k}: ${lb.text}`);
      lit.push(await colouredPixels(page));
      await page.screenshot({ path: `${SHOTS}/s34_watch_${k}_${LANG}_${tag0}.png`, fullPage: W < 1000 });
    }
    check(`${tag0} watch: ${n} captions, none covers a label the view drew`, n === 4 && !covered.length, { covered: covered.slice(0, 6) });
    check(`${tag0} watch: the rays grow with the light's front`, lit[0] <= lit[n - 1], { lit });
    const s = await snap(page);
    check(`${tag0} watch: every label inside the canvas`, !outside(s).length, { out: outside(s).slice(0, 5) });
    await common(page, `${tag0} watch`, errs);
    await ctx.close();
  }
  // --- Explore «Law of reflection» ------------------------------------------------------------------------------------
  {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const { page, errs } = await open(ctx, disc.id);
    const X = `(window.__lfExplore || {})[${JSON.stringify(disc.id)}]`;
    await page.waitForFunction(`${X} && ${X}.point()`, null, { timeout: 60000 });
    const kind = disc.controls[0], alpha = disc.controls[1], bad = [], dark = [];
    for (const v of kind.values) {
      await pick(page, kind, v);
      for (const a of [alpha.values[0], alpha.values[4], alpha.values[alpha.values.length - 1]]) {
        await pick(page, alpha, a);
        await page.waitForFunction(`${X}.point() && ${X}.point().values[${JSON.stringify(kind.param || kind.id)}] === ${JSON.stringify(v)} && ${X}.point().values.alpha === ${a}`, null, { timeout: 60000 });
        await settle(page, 200);
        const s = await snap(page);
        bad.push(...outside(s).map((x) => `${v} ${a}: ${x}`));
        if (await colouredPixels(page) < 5 && v !== "al") dark.push(`${v} ${a}`);
        if (a === alpha.values[4] || W >= 1000) await page.screenshot({ path: `${SHOTS}/s34_disc_${v}_${a}_${LANG}_${tag0}.png`, fullPage: W < 1000 });
      }
    }
    check(`${tag0} disc: every label inside the canvas at every mirror and angle tried`, !bad.length, { bad: bad.slice(0, 6) });
    check(`${tag0} disc: the coloured mirrors' rays drawn in their colours`, !dark.length, { dark });
    await common(page, `${tag0} disc`, errs);
    await ctx.close();
  }
  // --- Explore «Plane mirror», «Concave and convex» ----------------------------------------------------------------------
  for (const sc of strips) {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const { page, errs } = await open(ctx, sc.id);
    const X = `(window.__lfExplore || {})[${JSON.stringify(sc.id)}]`;
    await page.waitForFunction(`${X} && ${X}.point()`, null, { timeout: 60000 });
    const bad = [];
    const combos = [];
    const c0 = sc.controls[0], c1 = sc.controls[1];
    for (const v0 of c0.values) for (const v1 of [c1.values[0], c1.values[c1.values.length - 1]]) combos.push([v0, v1]);
    for (const [v0, v1] of combos) {
      await pick(page, c0, v0); await pick(page, c1, v1);
      await page.waitForFunction(`${X}.point() && ${X}.point().values[${JSON.stringify(c0.param || c0.id)}] === ${JSON.stringify(v0)} && ${X}.point().values[${JSON.stringify(c1.param || c1.id)}] === ${JSON.stringify(v1)}`, null, { timeout: 120000 });
      for (const f of [0, 0.5, 1]) {
        await setTimeline(page, f);
        const s = await snap(page);
        bad.push(...outside(s, ["bench", "image"]).map((x) => `${v0} ${v1} at ${f}: ${x}`));
        const perp = across(s.L);
        if (perp === null || perp > 0.02) bad.push(`${v0} ${v1} at ${f}: the card not drawn across the reflected axis (|cos| ${perp})`);
        const n = await page.evaluate(`${X}.point().W.frames.length`);
        if (!(s.L && s.L.thumbs && s.L.thumbs.length === n)) bad.push(`${v0} ${v1} at ${f}: ${s.L && s.L.thumbs && s.L.thumbs.length} thumbnails for ${n} positions`);
        if (f === 0.5) await page.screenshot({ path: `${SHOTS}/s34_${sc.id}_${v0}_${v1}_${LANG}_${tag0}.png`, fullPage: W < 1000 });
      }
    }
    check(`${tag0} ${sc.id}: a thumbnail per position, every label, the bench and the image inside the canvas`, !bad.length, { bad: bad.slice(0, 6) });
    if (sc.id === "curved") {  // F-3: straight, no light reaches the card; nothing describes light it does not receive
      const straight = c1.values.find((v) => v === "straight");
      const dark = [], note = tr("no light reaches the card at any position: straight, the {w:g} mm card stands across all the light going to the {m:g} mm mirror", { w: 60, m: 50.8 });
      for (const [v1, want] of [[straight, true], [c1.default, false]]) {
        await pick(page, c0, c0.values[0]); await pick(page, c1, v1);
        await page.waitForFunction(`${X}.point() && ${X}.point().values[${JSON.stringify(c1.param || c1.id)}] === ${JSON.stringify(v1)}`, null, { timeout: 120000 });
        for (const f of want ? [0, 0.5, 1] : [1]) {  // turned, the card near the mirror may shade every drawn ray
          await setTimeline(page, f); await settle(page);
          const s = await snap(page), rays = s.L && s.L.rays;
          const allStopped = !!rays && rays[0] > 0 && rays[1] === rays[0];
          const perp = across(s.L);
          if (perp === null || perp > 0.02) dark.push(`${v1} at ${f}: the card is not drawn across the reflected axis (|cos| ${perp})`);
          if (allStopped !== want) dark.push(`${v1} at ${f}: rays ${JSON.stringify(rays)}`);
          if (want) {
            const txt = (await page.locator('.dm-screen:not([hidden]) [data-readout="s_t"]').innerText()).replace(/\s+/g, " ");
            if (!txt.includes(note.split(":")[0])) dark.push(`${v1} at ${f}: s_t reads «${txt}»`);
          }
        }
      }
      check(`${tag0} curved: straight, every drawn ray ends at the card and the readouts say no light reaches it; turned, rays pass it (F-3)`, !dark.length, { dark: dark.slice(0, 6) });
    }
    if (W < 1000) {
      const s = await snap(page);
      check(`${tag0} ${sc.id} (phone): the readouts lie under the view, not over it`, !s.readouts || !hit(s.readouts, s.cv), { readouts: s.readouts, cv: s.cv });
      const prm = c1.param || c1.id;
      await page.locator(`.dm-screen:not([hidden]) .dm-ctl[data-param="${prm}"]`).first().scrollIntoViewIfNeeded();
      await settle(page, 100);
      const vis = await page.evaluate((p) => {
        const r = (q) => { const e = document.querySelector(`.dm-screen:not([hidden]) ${q}`); if (!e) return null; const b = e.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom) }; };
        return { H: innerHeight, canvas: r(".dm-stage canvas"), ctl: r(`.dm-ctl[data-param="${p}"]`), bar: r(".dm-bar") };
      }, prm);
      const inV = (b) => b && b.top >= -1 && b.bottom <= vis.H + 1;
      check(`${tag0} ${sc.id} (phone): the view, a control and the time bar on the screen together`, inV(vis.canvas) && inV(vis.ctl) && inV(vis.bar), vis);
    }
    await common(page, `${tag0} ${sc.id}`, errs);
    await ctx.close();
  }
  // --- Lab work: part 2 (the plate and the second candle) -------------------------------------------------------------
  if (lab) {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const { page, errs } = await open(ctx, lab.id);
    const k = lab.steps.findIndex((st) => st.id === "plate");
    await page.locator(".dm-screen:not([hidden]) .dm-steps button").nth(k).click();
    await page.waitForFunction(() => { const c = document.querySelector(".dm-screen:not([hidden]) .dm-stage canvas"); return c && c.__layout && c.__layout.candle; }, null, { timeout: 120000 });
    await settle(page, 500);
    const bad = [];
    for (const f of [0, 1]) {
      await setTimeline(page, f);
      const s = await snap(page);
      bad.push(...outside(s).map((x) => `at ${f}: ${x}`));
      await page.screenshot({ path: `${SHOTS}/s34_lab_plate_${f}_${LANG}_${tag0}.png`, fullPage: W < 1000 });
    }
    check(`${tag0} lab: the plate's labels inside the canvas`, !bad.length, { bad: bad.slice(0, 6) });
    await common(page, `${tag0} lab`, errs);
    await ctx.close();
  }
}
await br.close();
console.log(failed ? `${failed} failed` : "all passed");
process.exit(failed ? 1 : 0);
