// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S36's screens in a browser (design lfphys/sources/explore_EX3_lenses_2026-11-29_design.md §5.1; step W-S36a), in the
// language of LFVIZ_LANG (en by default), at every viewport size given (1280x800 and 390x844 by default). What the view
// drew where comes from its canvas's `__layout` (s36_lenses/web/view.js: the bench, the image, the strip's thumbnails,
// the labels' boxes, the Watch's caption band):
//  - Watch «flash», every caption (its chapter tick): the caption never covers a label or the strip (on a desktop it
//    lies in the band the view leaves under everything, on a phone under the view); one scale for the whole story;
//    the strip lights up as the light arrives (more of it lit at the last caption than at the first);
//  - Explore «Lens and screen», the default point at its first, middle and last position, and every lens at a picture's
//    distance of 1000 mm and 60 mm: a thumbnail per position, every label inside the canvas, the image and the bench
//    inside it; on a phone the readouts under the view, not over it, and the view, a control and the time bar on the
//    screen together;
//  - every screen: no horizontal scroll, no page error; screenshots of every screen per language and size.
// Run against a PRIVATE server (never the shared one on 8479) with S36's recordings and atlases built by the code under
// test (site/fixtures.py --world s36_lenses), with this file and tests/browser/lfi18n.mjs copied beside it:
//   sh -c "cp /t/lfi18n.mjs /v/s36_lenses/tests/s36_screens.mjs /pw/ && node /pw/s36_screens.mjs 8755"
// Prints one JSON line per check and "all passed" or the number failed (exit code 1).
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { LANG, inLang, loadI18n } from "./lfi18n.mjs";

const port = process.argv[2] || "8755";
const SIZES = (process.argv[3] || "1280x800,390x844").split(",").map((s) => s.split("x").map(Number));
const WORLD = process.argv[4] || "s36_lenses";
const base = `http://127.0.0.1:${port}`;
const SHOTS = process.env.SHOTS || "/pw/shots";
mkdirSync(SHOTS, { recursive: true });
let failed = 0;
const check = (name, ok, info = {}) => { if (!ok) failed++; console.log(JSON.stringify({ check: `${LANG} ${name}`, ok: !!ok, ...info })); };
const settle = (page, ms = 150) => page.evaluate((m) => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, m)))), ms);
await loadI18n(base);
const viz = await (await fetch(`${base}/api/viz/${WORLD}`)).json();
const explore = viz.screens.find((s) => s.kind === "explore" && s.id === "explore");
const eyeScreen = viz.screens.find((s) => s.id === "eye");
const watch = viz.screens.find((s) => s.kind === "watch");

const snap = (page) => page.evaluate(() => {
  const box = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return b.width && b.height ? { l: b.left, t: b.top, r: b.right, b: b.bottom } : null; };
  const S = document.querySelector(".dm-screen:not([hidden])");
  const c = S.querySelector(".dm-stage canvas");
  const cap = S.querySelector(".dm-caption");
  return { cv: box(c), L: c && c.__layout ? JSON.parse(JSON.stringify(c.__layout)) : null,
    caption: cap && !cap.hidden ? box(cap) : null, readouts: box(S.querySelector(".dm-stage > .dm-readouts")),
    bar: box(S.querySelector(".dm-bar")), W: innerWidth, H: innerHeight, sw: document.documentElement.scrollWidth };
});
const hit = (a, b) => !!(a && b && a.l < b.r - 0.5 && b.l < a.r - 0.5 && a.t < b.b - 0.5 && b.t < a.b - 0.5);
const onPage = (cv, [x, y, w, h]) => ({ l: cv.l + x, t: cv.t + y, r: cv.l + x + w, b: cv.t + y + h });
function outside(s) {
  if (!s.L) return ["no layout"];
  const out = [];
  for (const lb of s.L.labels || []) if (lb.x < -1 || lb.y < -1 || lb.x + lb.w > s.L.w + 1 || lb.y + lb.h > s.L.h + 1) out.push(lb.text);
  for (const k of s.L.retina ? ["retina", "field", "eyeBox"] : ["bench", "image", "strip"]) {
    const [x, y, w, h] = s.L[k] || [0, 0, 0, 0];
    if (!s.L[k] || x < -1 || y < -1 || x + w > s.L.w + 1 || y + h > s.L.h + 1) out.push(k);
  }
  return out;
}
async function common(page, tag, errs) {
  const s = await snap(page);
  check(`${tag}: no horizontal scroll`, s.sw <= s.W, { scrollWidth: s.sw, width: s.W });
  check(`${tag}: every label, the bench, the image and the strip inside the canvas`, !outside(s).length, { out: outside(s).slice(0, 5) });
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
// how many of the strip's thumbnails show any light (their pixels drawn on the canvas)
const litThumbs = (page) => page.evaluate(() => {
  const c = document.querySelector(".dm-screen:not([hidden]) .dm-stage canvas"), L = c.__layout, g = c.getContext("2d");
  const k = c.width / c.clientWidth;
  return (L.thumbs || []).filter(([x, y, w, h]) => { const d = g.getImageData(Math.round((x + 1) * k), Math.round((y + 1) * k), Math.max(1, Math.round((w - 2) * k)), Math.max(1, Math.round((h - 2) * k))).data; for (let i = 0; i < d.length; i += 4) if (d[i] + d[i + 1] + d[i + 2] > 30) return true; return false; }).length;
});

for (const [W, H] of SIZES) {
  const tag0 = `${W}x${H}`;
  // --- Watch -----------------------------------------------------------------------------------------------------------
  {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const { page, errs } = await open(ctx, watch.id);
    await page.waitForFunction(() => window.__lfWatch && window.__lfWatch.state.story, null, { timeout: 60000 });
    const n = await page.locator(".dm-screen:not([hidden]) .dm-tick").count();
    const covered = [], sizes = new Set(), lit = [];
    for (let k = 0; k < n; k++) {
      await page.locator(".dm-screen:not([hidden]) .dm-tick").nth(k).click();
      await settle(page, 500);
      const s = await snap(page);
      if (s.caption && s.L) {
        for (const lb of s.L.labels || []) if (hit(s.caption, onPage(s.cv, [lb.x, lb.y, lb.w, lb.h]))) covered.push(`caption ${k}: ${lb.text}`);
        for (const key of ["bench", "image", "strip"]) if (s.L[key] && hit(s.caption, onPage(s.cv, s.L[key]))) covered.push(`caption ${k}: ${key}`);
      }
      sizes.add(s.cv ? `${Math.round(s.cv.r - s.cv.l)}x${Math.round(s.cv.b - s.cv.t)}` : "none");
      lit.push(await litThumbs(page));
      await page.screenshot({ path: `${SHOTS}/s36_watch_${k}_${LANG}_${tag0}.png`, fullPage: W < 1000 });
    }
    check(`${tag0} watch: ${n} captions, none covers what the view drew (labels, bench, image, strip)`, n === 4 && !covered.length, { covered: covered.slice(0, 6) });
    check(`${tag0} watch: one scale for the whole story`, sizes.size === 1, { sizes: [...sizes] });
    check(`${tag0} watch: the strip lights up as the light arrives (thumbnails with light at each caption)`, lit[0] < lit[n - 1] && lit[n - 1] >= 10, { lit });
    await common(page, `${tag0} watch`, errs);
    await ctx.close();
  }
  // --- Explore ---------------------------------------------------------------------------------------------------------
  {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const { page, errs } = await open(ctx, explore.id);
    const X = `(window.__lfExplore || {})[${JSON.stringify(explore.id)}]`;
    await page.waitForFunction(`${X} && ${X}.point()`, null, { timeout: 60000 });
    const bad = [];
    for (const f of [0, 0.5, 1]) {
      await setTimeline(page, f);
      const s = await snap(page);
      bad.push(...outside(s).map((x) => `at ${f}: ${x}`));
      const n = await page.evaluate(`${X}.point().W.frames.length`);
      check(`${tag0} explore at ${f}: a thumbnail per position (${n})`, s.L && s.L.thumbs && s.L.thumbs.length === n, { thumbs: s.L && s.L.thumbs && s.L.thumbs.length });
      await page.screenshot({ path: `${SHOTS}/s36_explore_${Math.round(f * 10)}_${LANG}_${tag0}.png`, fullPage: W < 1000 });
    }
    if (W < 1000) {
      const s = await snap(page);
      check(`${tag0} explore (phone): the readouts lie under the view, not over it`, !s.readouts || !hit(s.readouts, s.cv), { readouts: s.readouts, cv: s.cv });
      const prm = "d_mm";
      await page.locator(`.dm-screen:not([hidden]) .dm-ctl[data-param="${prm}"]`).first().scrollIntoViewIfNeeded();
      await settle(page, 100);
      const vis = await page.evaluate((p) => {
        const r = (q) => { const e = document.querySelector(`.dm-screen:not([hidden]) ${q}`); if (!e) return null; const b = e.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom) }; };
        return { H: innerHeight, canvas: r(".dm-stage canvas"), ctl: r(`.dm-ctl[data-param="${p}"]`), bar: r(".dm-bar") };
      }, prm);
      const inV = (b) => b && b.top >= -1 && b.bottom <= vis.H + 1;
      check(`${tag0} explore (phone): the view, a control and the time bar on the screen together`, inV(vis.canvas) && inV(vis.ctl) && inV(vis.bar), vis);
    }
    // every lens at the far and at the near picture
    const ctl = (k) => explore.controls.find((c) => (c.param || c.id) === k);
    const lens = ctl("lens"), dist = ctl("d_mm");
    for (const d of [dist.values[dist.values.length - 1], dist.values[0]]) {
      await page.locator(`.dm-screen:not([hidden]) .dm-ctl[data-param="${dist.param}"] .dm-detent`).nth(dist.values.indexOf(d)).evaluate((e) => e.click());
      for (const v of lens.values) {
        await page.locator(`.dm-screen:not([hidden]) .dm-ctl[data-param="${lens.param || lens.id}"] .dm-ctl-seg button[data-value='${JSON.stringify(v)}']`).evaluate((e) => e.click());
        await page.waitForFunction(`${X}.point() && ${X}.point().values[${JSON.stringify(lens.param || lens.id)}] === ${JSON.stringify(v)} && ${X}.point().values[${JSON.stringify(dist.param)}] === ${d}`, null, { timeout: 60000 });
        await settle(page, 200);
        const s = await snap(page);
        bad.push(...outside(s).map((x) => `${v} at ${d}: ${x}`));
        if (W >= 1000 || v === lens.values[0]) await page.screenshot({ path: `${SHOTS}/s36_explore_${v}_${d}_${LANG}_${tag0}.png`, fullPage: W < 1000 });
      }
    }
    check(`${tag0} explore: every label, the bench, the image and the strip inside the canvas at every point tried`, !bad.length, { bad: bad.slice(0, 6) });
    await common(page, `${tag0} explore`, errs);
    await ctx.close();
  }
}
// --- Explore «The eye» and the 3-D view (W-S36b) ---------------------------------------------------------------------
for (const [W, H] of SIZES) {
  const tag0 = `${W}x${H}`;
  if (!eyeScreen) break;
  const ctx = await br.newContext({ viewport: { width: W, height: H } });
  const { page, errs } = await open(ctx, eyeScreen.id);
  const X = `(window.__lfExplore || {})[${JSON.stringify(eyeScreen.id)}]`;
  await page.waitForFunction(`${X} && ${X}.point()`, null, { timeout: 60000 });
  await settle(page, 300);
  const scene = eyeScreen.controls[0], bad = [];
  for (const v of scene.values) {
    await page.locator(`.dm-screen:not([hidden]) .dm-ctl[data-param="${scene.param || scene.id}"] .dm-ctl-seg button[data-value='${JSON.stringify(v)}']`).evaluate((e) => e.click());
    await page.waitForFunction(`${X}.point() && ${X}.point().values[${JSON.stringify(scene.param || scene.id)}] === ${JSON.stringify(v)}`, null, { timeout: 60000 });
    await settle(page, 300);
    const s = await snap(page);
    bad.push(...outside(s).map((x) => `${v}: ${x}`));
    const lit = await page.evaluate(() => {  // the retinal image shows light
      const c = document.querySelector(".dm-screen:not([hidden]) .dm-stage canvas"), L = c.__layout, g = c.getContext("2d"), k = c.width / c.clientWidth;
      const [x, y, w, h] = L.retina; const d = g.getImageData(Math.round(x * k), Math.round(y * k), Math.round(w * k), Math.round(h * k)).data;
      let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i] + d[i + 1] + d[i + 2] > 60) n++; return n;
    });
    if (!lit) bad.push(`${v}: the retinal image is dark`);
    await page.screenshot({ path: `${SHOTS}/s36_eye_${v}_${LANG}_${tag0}.png`, fullPage: W < 1000 });
  }
  check(`${tag0} eye: every scene drawn, its labels, the eye and the two images inside the canvas, the retina lit`, !bad.length, { bad: bad.slice(0, 6) });
  // the 3-D view: the switch shows the shared environment (its canvas), the 2-D canvas hidden
  const sw = page.locator(".dm-top [data-mode='3d'], .dm-top button:has-text('3D')").first();
  if (await sw.count()) {
    await sw.click(); await settle(page, 800);
    const v3 = await page.evaluate(() => { const S = document.querySelector(".dm-screen:not([hidden])"); const c2 = S.querySelector(".s36-canvas"); const c3 = S.querySelector(".s36-3d canvas"); return { two: !!(c2 && c2.offsetParent), three: !!(c3 && c3.offsetParent) }; });
    check(`${tag0} eye: «3D» shows the 3-D scene and hides the 2-D view`, v3.three && !v3.two, v3);
    await page.screenshot({ path: `${SHOTS}/s36_eye_3d_${LANG}_${tag0}.png`, fullPage: W < 1000 });
  } else check(`${tag0} eye: the top bar has the switch «2D | 3D»`, false);
  await common(page, `${tag0} eye`, errs);
  await ctx.close();
}
await br.close();
console.log(failed ? `${failed} failed` : "all passed");
process.exit(failed ? 1 : 0);
