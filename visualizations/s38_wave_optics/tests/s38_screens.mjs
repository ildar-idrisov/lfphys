// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S38's view on its screens in a browser, in the language of LFVIZ_LANG (en by default), at every viewport size given
// (1280x800 and 390x844 by default). What the view drew where comes from the canvas's `__layout`
// (s38_wave_optics/web/view.js, written at every frame: the bench's box A and the plot's box P, the diaphragm, the
// screen, the top view, the film, the sheets, the plot):
//  - Watch: at every caption the caption, laid over the stage on a wide screen, covers no sheet and not the plot; the
//    bench and the plot inside their boxes;
//  - Explore «Slits», at every computed point: the diaphragm and the screen inside the bench's box, the screen drawn to
//    scale (its height over its width the beam's ±3 widths over the shown span, unless the box clips it), the plot inside
//    its own;
//  - Explore «Gratings», at every computed point: the top view and the screen's strip inside the bench's box, the plot
//    inside its own; every refused set-up says why;
//  - Explore «Soap film» and «Polarisers», at every computed point and every few positions: the film (and its mark) or
//    the sheets inside the bench's box, the plot inside its own, the polarisers' points the positions up to the one shown;
//    the glass plate drawn at the computed angle of incidence with the light reflected to the analyser (review R-S38 F8);
//  - Lab work: every part opens and draws its bench; at 390 px the view, the step's control and «Measure» on the screen
//    together;
//  - on every screen no horizontal scroll, no page error, the tabs in the language.
// Run against a PRIVATE server with S38's recordings and atlases built by the code under test (site/record.py --world
// s38_wave_optics), never the shared one on 8479, with this file next to the browser tests' lfi18n.mjs:
//   sh -c "cp /v/tests/browser/lfi18n.mjs /v/s38_wave_optics/tests/s38_screens.mjs /pw/ && node /pw/s38_screens.mjs 8738"
// Prints one JSON line per check and "all passed" or the number failed (exit code 1).
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { LANG, inLang, loadI18n } from "./lfi18n.mjs";

const port = process.argv[2] || "8738";
const SIZES = (process.argv[3] || "1280x800,390x844").split(",").map((s) => s.split("x").map(Number));
const base = `http://127.0.0.1:${port}`;
const SHOTS = process.env.SHOTS || "/pw/shots";
mkdirSync(SHOTS, { recursive: true });
const WORLD = "s38_wave_optics";
let failed = 0;
const check = (name, ok, info = {}) => { if (!ok) failed++; console.log(JSON.stringify({ check: `${LANG} ${name}`, ok: !!ok, ...info })); };
const settle = (page, ms = 60) => page.evaluate((m) => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, m)))), ms);
const { t: tr } = await loadI18n(base);
const layout = (page) => page.evaluate(() => { const c = document.querySelector(".dm-screen:not([hidden]) .dm-stage canvas"); return c && c.__layout ? JSON.parse(JSON.stringify(c.__layout)) : null; });
const br = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
const overlap = (a, b) => !!(a && b && a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3]);
const inside = (a, R, e = 1) => !!(a && R && a[0] >= R[0] - e && a[1] >= R[1] - e && a[2] <= R[2] + e && a[3] <= R[3] + e);

async function noOverflow(page, tag) {
  const r = await page.evaluate(() => {
    const scr = document.querySelector(".dm-screen:not([hidden])");
    const sel = ".dm-ctl label, .dm-ctl-value, .dm-readouts > *, button, .dm-caption, .dm-time, .dm-msg, summary";
    const wide = [...scr.querySelectorAll(sel)].filter((e) => !e.classList.contains("dm-detent") && e.offsetParent !== null && getComputedStyle(e).overflowX !== "auto"
      && e.scrollWidth > e.clientWidth + 1 && e.clientWidth > 0).map((e) => (e.className || e.tagName) + ": " + e.textContent.slice(0, 40));
    return { sw: document.documentElement.scrollWidth, W: innerWidth, wide };
  });
  check(`${tag}: no horizontal scroll`, r.sw <= r.W, { scrollWidth: r.sw, width: r.W });
  check(`${tag}: no text out of its box (the controls, the readouts, the buttons)`, !r.wide.length, r);
}
function tabsInLanguage(page) {
  return page.evaluate(() => [...document.querySelectorAll(".dm-tabs [role=tab], .dm-tabs select option")].map((e) => e.textContent.trim()));
}
// the bench's parts inside its box, the plot inside its own (the canvas's layout of the frame shown)
function benchOk(L) {
  const A = L.A, P = L.P, bad = [];
  // (the layout's «screen» is the screen's box where an array: the view also writes the player's screen id under it)
  for (const k of ["diaphragm", "screen", "top", "film", "bench"]) if (Array.isArray(L[k]) && !inside(L[k], A, 2)) bad.push(k);
  for (const b of L.sheets || []) if (!inside(b, A, 2)) bad.push("sheet");
  if (L.film && L.mark != null && (L.mark < L.film[1] - 1 || L.mark > L.film[3] + 1)) bad.push("mark");
  if (L.plot && P && !inside(L.plot, P, 2)) bad.push("plot");
  if (L.scale) {   // the slits' screen to scale unless its box clips it
    const s = L.scale;
    if (!s.clipped && Math.abs(s.H / s.W - s.yh / s.half) > 2 / s.W + 1e-3) bad.push(`screen not to scale: ${s.H}/${s.W} vs ${s.yh}/${s.half}`);
  }
  return bad;
}

async function openExplore(page, id) {
  await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=${id}`));
  await page.waitForFunction((s) => window.__lfExplore && window.__lfExplore[s] && window.__lfExplore[s].point(), id, { timeout: 120000 });
  return page.evaluate((s) => window.__lfExplore[s].atlas.manifest, id);
}
async function pick(page, id, mf, vals) {
  const grid = Object.fromEntries(mf.controls.map((c) => [c.param, c.values]));
  await page.evaluate(([s, v, g]) => {
    const E = window.__lfExplore[s];
    for (const [p, x] of Object.entries(v)) {
      if (E.values()[p] === x) continue;
      const row = document.querySelector(`.dm-screen:not([hidden]) .dm-ctl[data-param="${p}"]`);
      const seg = row.querySelector(`.dm-ctl-seg button[data-value='${JSON.stringify(x)}']`);
      if (seg) seg.click(); else row.querySelectorAll(".dm-detent")[g[p].indexOf(x)].click();
    }
  }, [id, vals, grid]);
  await page.waitForFunction(([s, v]) => { const E = window.__lfExplore[s]; return Object.entries(v).every(([k, x]) => E.values()[k] === x) && !E.state.pending
    && (E.state.refused || (E.point() && E.point().W)); }, [id, vals], { timeout: 120000 }).catch(() => {});
  await settle(page, 120);
}
const combos = (mf) => mf.controls.reduce((acc, c) => acc.flatMap((a) => c.values.map((v) => ({ ...a, [c.param]: v }))), [{}]);
const flat = (mf, v) => mf.controls.reduce((i, c) => i * c.values.length + c.values.indexOf(v[c.param]), 0);
const shot = async (page, name) => {
  await page.screenshot({ path: `${SHOTS}/${name}`, timeout: 15000 }).catch((e) => console.log(JSON.stringify({ note: `screenshot ${name} skipped: ${String(e).slice(0, 80)}` })));
};
const scrubTo = (page, j) => page.evaluate((k) => { const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); s.value = String(k); s.dispatchEvent(new Event("input")); }, j);

for (const [W, H] of SIZES) {
  const tag = `${W}x${H}`;
  const ctx = await br.newContext({ viewport: { width: W, height: H } });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message.slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errs.push("console: " + m.text().slice(0, 200)); });

  // --- Watch ----------------------------------------------------------------------------------------------------------
  await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=watch`));
  await page.waitForFunction(() => window.__lfWatch && window.__lfWatch.state.story, null, { timeout: 120000 });
  const caps = await page.evaluate(() => window.__lfWatch.state.story.captions.map((c) => c.step));
  const nSteps = await page.evaluate(() => window.__lfWatch.state.story.steps.length);
  let bad = [];
  for (const k of [...caps, nSteps - 1]) {
    await scrubTo(page, k);
    await settle(page, 80);
    const r = await page.evaluate(() => {
      const scr = document.querySelector(".dm-screen:not([hidden])"), c = scr.querySelector(".dm-stage canvas"), cap = scr.querySelector(".dm-caption");
      const a = c.getBoundingClientRect(), b = cap.getBoundingClientRect();
      return { L: c.__layout ? JSON.parse(JSON.stringify(c.__layout)) : null, cap: [b.left - a.left, b.top - a.top, b.right - a.left, b.bottom - a.top],
        over: getComputedStyle(cap).position === "absolute" && b.height > 0 };
    });
    if (!r.L) { bad.push({ k, why: "no layout" }); continue; }
    const parts = [...(r.L.sheets || []).map((b) => ["sheet", b]), ["plot", r.L.plot]];
    const hit = r.over ? parts.filter(([, b]) => overlap(r.cap, b)).map(([n]) => n) : [];
    const out = benchOk(r.L);
    if (hit.length || out.length || !(r.L.sheets || []).length) bad.push({ k, hit, out });
  }
  check(`${tag} watch: no caption covers a sheet or the plot; the bench and the plot inside their boxes`, !bad.length, { bad: bad.slice(0, 4) });
  await shot(page, `s38_watch_${LANG}_${tag}.png`);
  const tabs = await tabsInLanguage(page);
  check(`${tag}: the tabs in the language`, ["Watch", "Slits", "Gratings", "Soap film", "Polarisers", "Lab work"].every((x) => tabs.some((s) => s.includes(tr(x))))
    && (LANG !== "en" || tabs.every((s) => !/[\u0400-\u04ff]/.test(s))), { tabs });
  await noOverflow(page, `${tag} watch`);

  // --- Explore, the static screens: every computed point ---------------------------------------------------------------
  for (const [id, n0, nref, need] of [["slits", 36, 0, ["diaphragm", "screen", "scale"]], ["gratings", 30, 6, ["top", "screen"]]]) {
    const mf = await openExplore(page, id);
    bad = [];
    let n = 0, refusedSaid = 0;
    for (const v of combos(mf)) {
      const refused = mf.points[flat(mf, v)][2] !== 0;
      await pick(page, id, mf, v);
      if (refused) {
        const txt = await page.evaluate(() => { const e = document.querySelector(".dm-screen:not([hidden]) .dm-refusal"); return e && !e.hidden ? e.textContent : ""; });
        if (txt.length > 20) refusedSaid++;
        continue;
      }
      const L = await layout(page);
      const out = L ? benchOk(L) : ["no layout"];
      const miss = L ? need.filter((k) => !(k === "screen" ? Array.isArray(L[k]) : L[k])) : [];
      if (out.length || miss.length || (L && L.P && !L.plot)) bad.push({ ...v, out, miss });
      n++;
    }
    check(`${tag} ${id}: at every computed point the bench's parts inside its box, the plot inside its own`, n === n0 && !bad.length, { n, bad: bad.slice(0, 5), nbad: bad.length });
    check(`${tag} ${id}: every refused set-up says why`, refusedSaid === nref, { refusedSaid });
    await page.evaluate(() => window.scrollTo(0, 0));
    await shot(page, `s38_${id}_${LANG}_${tag}.png`);
    await noOverflow(page, `${tag} ${id}`);
  }

  // --- Explore, the axis screens ---------------------------------------------------------------------------------------
  for (const [id, n0, part] of [["film", 4, "film"], ["polar", 20, "sheets"]]) {
    const mf = await openExplore(page, id);
    bad = [];
    let n = 0;
    for (const v of combos(mf)) {
      await pick(page, id, mf, v);
      const nf = await page.evaluate((s) => window.__lfExplore[s].point().W.frames.length, id);
      for (let j = 0; j < nf; j += Math.max(1, Math.floor(nf / 9))) {
        await scrubTo(page, j);
        await settle(page, 20);
        const r = await page.evaluate((s) => { const c = document.querySelector(".dm-screen:not([hidden]) .dm-stage canvas"); return { L: JSON.parse(JSON.stringify(c.__layout)), curve: c.__curve ? { ...c.__curve } : null, i: window.__lfExplore[s].frameIndex() }; }, id);
        const out = benchOk(r.L);
        const curveBad = id === "polar" && (!r.curve || r.curve.n !== r.i + 1);
        // a glass plate: drawn at its computed angle of incidence (the bench's glass_deg), within 0.5°
        const glassBad = id === "polar" && (v.su === "brewster" || v.su === "fifty")
          && !(r.L.glass && Math.abs(r.L.glass.inc - r.L.glass.deg) < 0.5 && r.L.glass.deg > 45);
        if (out.length || !r.L[part] || curveBad || glassBad) bad.push({ ...v, j, out, curve: r.curve, i: r.i, glass: r.L.glass });
      }
      n++;
    }
    check(`${tag} ${id}: at every computed point and position the bench inside its box, the plot inside its own${id === "polar" ? ", the points up to the angle shown" : ""}`, n === n0 && !bad.length, { n, bad: bad.slice(0, 5), nbad: bad.length });
    await shot(page, `s38_${id}_${LANG}_${tag}.png`);
    await noOverflow(page, `${tag} ${id}`);
  }

  // --- Lab work -------------------------------------------------------------------------------------------------------
  await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=lab`));
  const LB = (body, timeout = 30000) => page.waitForFunction(`(() => { const s = window.__lfLab && window.__lfLab.step(); return ${body}; })()`, null, { timeout });
  await LB("s && s.cur");
  const kinds = [];
  for (let k = 0; k < 3; k++) {
    await page.locator(".dm-screen:not([hidden]) .dm-steps button").nth(k).click();
    await LB("s && s.cur && !s.pending");
    await settle(page, 200);
    const L = await layout(page);
    kinds.push(L ? L.kind : null);
    if (L) { const out = benchOk(L); if (out.length) kinds.push({ k, out }); }
  }
  check(`${tag} lab: every part opens and draws its bench (grating, slits, polar)`, JSON.stringify(kinds) === JSON.stringify(["grating", "slits", "polar"]), { kinds });
  await page.locator(".dm-screen:not([hidden]) .dm-steps button").nth(0).click();
  await LB("s && s.cur && !s.pending");
  if (W < 1000) {
    await page.locator(".dm-screen:not([hidden]) .dm-ctl").first().scrollIntoViewIfNeeded();
    await settle(page);
    const vis = await page.evaluate(() => {
      const r = (q) => { const e = document.querySelector(`.dm-screen:not([hidden]) ${q}`); if (!e) return null; const b = e.getBoundingClientRect(); return { top: b.top, bottom: b.bottom }; };
      return { H: innerHeight, canvas: r(".dm-stage canvas"), measure: r(".dm-measure"), ctl: r(".dm-ctl") };
    });
    const inView = (b) => b && b.top >= -1 && b.bottom <= vis.H + 1;
    check(`${tag} lab (phone): the view, the step's control and «Measure» on the screen together`, inView(vis.canvas) && inView(vis.measure) && inView(vis.ctl), vis);
  }
  await page.evaluate(() => window.scrollTo(0, 0));
  await shot(page, `s38_lab_${LANG}_${tag}.png`);
  await noOverflow(page, `${tag} lab`);
  check(`${tag}: no page error`, errs.length === 0, { errs: errs.slice(0, 5) });
  await ctx.close();
}
await br.close();
console.log(failed ? `FAILED: ${failed}` : "all passed");
process.exit(failed ? 1 : 0);
