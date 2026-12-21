// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S12's view on its screens in a browser, in the language of LFVIZ_LANG (en by default), at every viewport size given
// (1280x800 and 390x844 by default). What the view drew where comes from the canvas's `__layout`
// (s12_oscillations/web/view.js, written at every frame: the bench's box A and the plot's box P, the bobs, the legend,
// the energy's rows, the gate, the mass, the ruler, the plot's, the steady cycle's and the resonance curve's boxes):
//  - Watch: at every caption the caption, laid over the stage on a wide screen, covers no bob, no legend row and no
//    plot; each recording of «More recordings» plays without a page error;
//  - Explore «Pendulum», at every computed point launched and shown at its end: every bob, the legend, the energy's rows
//    and the gate inside the bench's box, the plot inside its own, the two boxes side by side;
//  - Explore «Spring», at every computed point at its start, half-way and its end: the mass, the ruler and the gate inside
//    the bench's box; a refused point says why (the engine's text);
//  - Explore «Resonance», at every computed point and every frequency: the mass at its eight phases and the coil inside the
//    bench's box, the steady cycle and the resonance curve inside the plot's, the curve's points the frequencies up to
//    the one shown; the stroboscope's coil starting at the support and its end where the run's height of the mass puts
//    it (review R-S12, E-1); the drawn water clear of the mass;
//  - Lab work: every part opens and draws its bench; at 390 px the view, the step's control and «Measure» on the screen
//    together;
//  - on every screen no horizontal scroll, no page error, the tabs in the language (in Russian their Russian labels).
// Run against a PRIVATE server with S12's recordings and atlases built by the code under test (site/record.py --world
// s12_oscillations), never the shared one on 8479, with this file next to the browser tests' lfi18n.mjs:
//   sh -c "cp /v/tests/browser/lfi18n.mjs /v/s12_oscillations/tests/s12_screens.mjs /pw/ && node /pw/s12_screens.mjs 8712"
// Prints one JSON line per check and "all passed" or the number failed (exit code 1).
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { LANG, inLang, loadI18n } from "./lfi18n.mjs";

const port = process.argv[2] || "8712";
const SIZES = (process.argv[3] || "1280x800,390x844").split(",").map((s) => s.split("x").map(Number));
const base = `http://127.0.0.1:${port}`;
const SHOTS = process.env.SHOTS || "/pw/shots";
mkdirSync(SHOTS, { recursive: true });
const WORLD = "s12_oscillations";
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
  for (const k of ["protractor", "gate", "mass", "ruler", "disc", "water"]) if (L[k] && !inside(L[k], A, 2)) bad.push(k);
  if (L.water && L.mass && overlap(L.water, L.mass)) bad.push("the mass in the drawn water");
  // the resonance's stroboscope (review R-S12, E-1): the coil starts at the support (its hook's wire below it), and the
  // coil's drawn end is where the run's own height of the mass puts it (its cycle's z), within a pixel
  if (L.strobe) {
    const S = L.strobe, hk = S.hooks / 2;
    if (Math.abs(S.coilTop - (S.support + hk * S.k)) > 1) bad.push(`coil top ${S.coilTop.toFixed(1)} not below the support ${S.support.toFixed(1)}`);
    const want = S.top + (hk + S.L0 + S.xs - S.z / 1e3) * S.k;
    if (Math.abs(S.coilEnd - want) > 1.5) bad.push(`coil end ${S.coilEnd.toFixed(1)} px, the run's z puts it at ${want.toFixed(1)}`);
    if (Math.abs(S.ysup - S.ysupRow) > 1e-3) bad.push("the strobe's support height is not the cycle's");
  }
  for (const b of L.bobs || []) if (!inside(b, A, 2)) bad.push("bob");
  for (const b of L.legend || []) if (!inside(b, A, 2)) bad.push("legend");
  for (const b of L.energyText || []) if (!inside(b, A, 2)) bad.push("energy text");
  if (L.energy && !inside(L.energy, A, 2)) bad.push("energy");
  for (const k of ["plot", "cycle", "curve"]) if (L[k] && !inside(L[k], P, 2)) bad.push(k);
  if (L.gate && (L.bobs || []).length && overlap(L.gate, L.energy)) bad.push("gate under the energy bar");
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
  // the point chosen and loaded (a refused one has none); a loaded host may take a while
  await page.waitForFunction(([s, v]) => { const E = window.__lfExplore[s]; return Object.entries(v).every(([k, x]) => E.values()[k] === x) && !E.state.pending
    && (E.state.refused || (E.point() && E.point().W)); }, [id, vals], { timeout: 120000 }).catch(() => {});
  await settle(page, 120);
}
const combos = (mf) => mf.controls.reduce((acc, c) => acc.flatMap((a) => c.values.map((v) => ({ ...a, [c.param]: v }))), [{}]);
const flat = (mf, v) => mf.controls.reduce((i, c) => i * c.values.length + c.values.indexOf(v[c.param]), 0);
// a screenshot is an aid: a page still drawing (a launched point plays on) may not settle in time
const shot = async (page, name) => {
  await page.evaluate(() => { const b = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); if (b) b.dispatchEvent(new Event("input")); }).catch(() => {});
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
  for (const rec of ["", "amplitudes", "resonance"]) {
    await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=watch`));
    await page.waitForFunction(() => window.__lfWatch && window.__lfWatch.state.story, null, { timeout: 120000 });
    if (rec) {
      await page.locator(".dm-screen:not([hidden]) select.dm-more").selectOption(rec);
      await page.waitForFunction((r) => window.__lfWatch.rec() === r && window.__lfWatch.state.story, rec, { timeout: 30000 });
      await settle(page, 400);
    }
    const caps = await page.evaluate(() => window.__lfWatch.state.story.captions.map((c) => c.step));
    const nSteps = await page.evaluate(() => window.__lfWatch.state.story.steps.length);
    const bad = [];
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
      const parts = [...(r.L.bobs || []).map((b) => ["bob", b]), ...(r.L.legend || []).map((b) => ["legend", b]), ["plot", r.L.plot], ["mass", r.L.mass]];
      const hit = r.over ? parts.filter(([, b]) => overlap(r.cap, b)).map(([n]) => n) : [];
      const inn = benchOk(r.L);
      if (hit.length || inn.length) bad.push({ k, hit, out: inn });
    }
    check(`${tag} watch${rec ? " " + rec : ""}: no caption covers a bob, the legend, the plot or the mass; the bench and the plot inside their boxes`, !bad.length, { bad: bad.slice(0, 4) });
    await shot(page, `s12_watch${rec ? "_" + rec : ""}_${LANG}_${tag}.png`);
  }
  const tabs = await tabsInLanguage(page);
  // the tabs' labels as the player renders them in the language under test (no Cyrillic in English)
  check(`${tag}: the tabs in the language`, ["Watch", "Pendulum", "Spring", "Resonance", "Lab work"].every((x) => tabs.some((s) => s.includes(tr(x))))
    && (LANG !== "en" || tabs.every((s) => !/[\u0400-\u04ff]/.test(s))), { tabs });
  await noOverflow(page, `${tag} watch`);

  // --- Explore «Pendulum» ---------------------------------------------------------------------------------------------
  let mf = await openExplore(page, "pendulum");
  let bad = [], n = 0;
  for (const v of combos(mf)) {
    if (mf.points[flat(mf, v)][2] !== 0) continue;
    await pick(page, "pendulum", mf, v);
    await page.locator(".dm-screen:not([hidden]) .dm-play").click({ timeout: 120000 });
    await page.waitForFunction(() => { const E = window.__lfExplore.pendulum.state; return E.cur && E.cur.launchedAt !== null; }, null, { timeout: 20000 });
    for (const where of ["mid", "end"]) {
      await page.evaluate((w) => { const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); s.value = w === "end" ? s.max : String(Math.round(s.max / 3)); s.dispatchEvent(new Event("input")); }, where);
      await settle(page, 40);
      const L = await layout(page);
      const out = L ? benchOk(L) : ["no layout"];
      if (out.length || !L.plot || !(L.bobs || []).length) bad.push({ ...v, where, out });
    }
    n++;
  }
  check(`${tag} pendulum: at every computed point (mid and end) the bob, the legend, the energy's rows and the gate inside the bench, the plot inside its box`, n === 48 && !bad.length, { n, bad: bad.slice(0, 5), nbad: bad.length });
  await page.evaluate(() => window.scrollTo(0, 0));
  await shot(page, `s12_pendulum_${LANG}_${tag}.png`);
  await noOverflow(page, `${tag} pendulum`);

  // --- Explore «Spring» -----------------------------------------------------------------------------------------------
  mf = await openExplore(page, "spring");
  bad = []; n = 0;
  let refusedSaid = 0;
  for (const v of combos(mf)) {
    const refused = mf.points[flat(mf, v)][2] !== 0;
    await pick(page, "spring", mf, v);
    if (refused) {
      const txt = await page.evaluate(() => { const e = document.querySelector(".dm-screen:not([hidden]) .dm-refusal"); return e && !e.hidden ? e.textContent : ""; });
      if (txt.length > 20) refusedSaid++;
      continue;
    }
    await page.locator(".dm-screen:not([hidden]) .dm-play").click({ timeout: 120000 });
    await page.waitForFunction(() => { const E = window.__lfExplore.spring.state; return E.cur && E.cur.launchedAt !== null; }, null, { timeout: 20000 });
    for (const where of [0, 0.5, 1]) {
      await page.evaluate((w) => { const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); s.value = String(Math.round(w * s.max)); s.dispatchEvent(new Event("input")); }, where);
      await settle(page, 40);
      const L = await layout(page);
      const out = L ? benchOk(L) : ["no layout"];
      if (out.length || !L.mass || !L.ruler) bad.push({ ...v, where, out });
    }
    n++;
  }
  check(`${tag} spring: at every computed point the mass, the ruler and the gate inside the bench, the plot inside its box`, n === 14 && !bad.length, { n, bad: bad.slice(0, 5) });
  check(`${tag} spring: every refused set-up says why`, refusedSaid === 4, { refusedSaid });
  await noOverflow(page, `${tag} spring`);

  // --- Explore «Resonance» --------------------------------------------------------------------------------------------
  mf = await openExplore(page, "resonance");
  bad = []; n = 0;
  for (const v of combos(mf)) {
    if (mf.points[flat(mf, v)][2] !== 0) continue;
    await pick(page, "resonance", mf, v);
    const nf = await page.evaluate(() => window.__lfExplore.resonance.point().W.frames.length);
    for (let j = 0; j < nf; j += (j < 3 || j > nf - 4 ? 1 : 3)) {
      await scrubTo(page, j);
      await settle(page, 20);
      const r = await page.evaluate(() => { const c = document.querySelector(".dm-screen:not([hidden]) .dm-stage canvas"); return { L: JSON.parse(JSON.stringify(c.__layout)), curve: c.__curve ? { ...c.__curve } : null, i: window.__lfExplore.resonance.frameIndex() }; });
      const out = benchOk(r.L);
      if (!r.L.cycle || !r.L.curve || !r.curve || r.curve.n !== r.i + 1 || out.length) bad.push({ ...v, j, out, curve: r.curve, i: r.i });
    }
    n++;
  }
  check(`${tag} resonance: at every computed point and frequency the bench inside its box, the cycle and the curve inside the plot's, the curve the frequencies up to the one shown`, n === 10 && !bad.length, { n, bad: bad.slice(0, 5), nbad: bad.length });
  await shot(page, `s12_resonance_${LANG}_${tag}.png`);
  await noOverflow(page, `${tag} resonance`);

  // --- Lab work -------------------------------------------------------------------------------------------------------
  await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=lab`));
  const LB = (body, timeout = 30000) => page.waitForFunction(`(() => { const s = window.__lfLab && window.__lfLab.step(); return ${body}; })()`, null, { timeout });
  await LB("s && s.cur");
  const kinds = [];
  for (let k = 0; k < 4; k++) {
    await page.locator(".dm-screen:not([hidden]) .dm-steps button").nth(k).click();
    await LB("s && s.cur && !s.pending");
    await settle(page, 200);
    const L = await layout(page);
    kinds.push(L ? L.kind : null);
    if (L) { const out = benchOk(L); if (out.length) kinds.push({ k, out }); }
  }
  check(`${tag} lab: every part opens and draws its bench (pendulum, pendulum, spring, resonance)`, JSON.stringify(kinds) === JSON.stringify(["pendulum", "pendulum", "spring", "resonance"]), { kinds });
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
  await shot(page, `s12_lab_${LANG}_${tag}.png`);
  await noOverflow(page, `${tag} lab`);
  check(`${tag}: no page error`, errs.length === 0, { errs: errs.slice(0, 5) });
  await ctx.close();
}
await br.close();
console.log(failed ? `FAILED: ${failed}` : "all passed");
process.exit(failed ? 1 : 0);
