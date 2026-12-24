// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S08's view on its screens in a browser, in the language of LFVIZ_LANG (en by default), at every viewport size given
// (1280x800 and 390x844 by default). What the bench drew where comes from the schematic's own record (`__schematic`:
// every body's geometry in px, player/js/schematic.js) and the plot's `__layout` (s08_simple_machines/web/view.js):
//  - Explore «Lever» and «Pulleys» at every computed point, «Incline» at four points played: no body outside the canvas
//    and nothing said under the drawing («The bodies cannot be drawn as computed»); the dynamometer's pointer on the
//    frame's reading (its extension over its scale is the reading over its range, at its stops beyond them);
//  - the lever: the drawn arms a and l are the frame's (the holes at the printed 50 mm), the dynamometer at the frame's
//    angle from the vertical (RULES.md's table: axis_rad = π/2 − φ), drawn so at every position of Lab part 1's axis;
//  - the pulleys: every straight piece of the rope vertical (as the engine's Tackle has them), at every point and at
//    every position of Lab part 2's axis, the load's and the hand's travels the frame's (s = n·h);
//  - the drawn pointer on the frame's computed reading meas.F, the weights drawn the frame's load (review R-W08 F-5);
//    «Show ▸ the plot» only on the incline;
//  - the incline: the block where the frame puts it along the board (its start s0 plus the frame's travel); the plot's
//    samples up to the moment shown only, and reaching it (the last within one sample);
//    in Lab part 3 the board's length L and its upper end's height H drawn as dimensions;
//  - no horizontal scroll, no page error; screenshots of every screen.
// Run against a PRIVATE server with S08's recordings and atlases built by the code under test (site/record.py --world
// s08_simple_machines), never the shared one on 8479; the commands are those of tests/browser/demo_screens.mjs, with
// this file:
//   sh -c "cp /v/tests/browser/lfi18n.mjs /v/s08_simple_machines/tests/s08_screens.mjs /pw/ && node /pw/s08_screens.mjs 8781"
// Prints one JSON line per check and "all passed" or the number failed (exit code 1).
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { LANG, inLang } from "./lfi18n.mjs";

const port = process.argv[2] || "8781";
const SIZES = (process.argv[3] || "1280x800,390x844").split(",").map((s) => s.split("x").map(Number));
const base = `http://127.0.0.1:${port}`;
const SHOTS = process.env.SHOTS || "/pw/shots";
mkdirSync(SHOTS, { recursive: true });
const WORLD = "s08_simple_machines";
let failed = 0;
const check = (name, ok, info = {}) => { if (!ok) failed++; console.log(JSON.stringify({ check: `${LANG} ${name}`, ok: !!ok, ...info })); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const get = async (u) => (await fetch(base + u)).json();
const index = (await get("/api/recordings")).worlds[WORLD];
const manifest = async (aid) => get(`/recordings/${WORLD}/${index.atlases.find((a) => a.id === aid).file}`);
const valuesAt = (mf, i) => { const out = {}; for (const c of [...mf.controls].reverse()) { out[c.param] = c.values[i % c.values.length]; i = Math.floor(i / c.values.length); } return out; };
const isNum = (c) => c.values.every((x) => typeof x === "number");

// what the page shows: the schematic's record, the frame, the plot's layout
async function state(page, sid) {
  return page.evaluate((sid) => {
    const scr = document.querySelector(".dm-screen:not([hidden])");
    const cv = scr && scr.querySelector(".sch-canvas"), info = cv && cv.__schematic;
    const warn = scr && scr.querySelector(".sch-warn");
    const X = window.__lfExplore && window.__lfExplore[sid], L = window.__lfLab && window.__lfLab.step && window.__lfLab.step();
    let frame = null, bench = null;
    if (X && X.point() && X.point().W) { frame = X.point().W.frames[X.frameIndex()].meta; bench = X.point().W.header.bench; }
    else if (L && L.cur && L.cur.pt && L.cur.pt.W) {
      const W = L.cur.pt.W, tl = scr.querySelector(".dm-timeline"), j = tl ? Math.min(W.frames.length - 1, Math.max(0, Number(tl.value))) : 0;
      frame = W.frames[j].meta; bench = W.header.bench;
    }
    const ovCb = scr && scr.querySelector('.dm-overlays input[data-overlay="plot"]'), ovBox = ovCb && ovCb.closest(".dm-overlays");
    const pc = scr && scr.querySelector(".s08-plot canvas");
    return { bodies: info && info.bodies ? JSON.parse(JSON.stringify(info.bodies)) : null, problems: info ? info.problems : null,
             warn: warn && !warn.hidden ? warn.innerText : "", W: cv ? cv.clientWidth : 0, H: cv ? cv.clientHeight : 0,
             frame: frame ? JSON.parse(JSON.stringify(frame)) : null, plot: pc && pc.__layout ? { ...pc.__layout } : null,
             bench: bench ? JSON.parse(JSON.stringify(bench)) : null, plotBox: !!(ovBox && !ovBox.hidden),
             sw: document.documentElement.scrollWidth, iw: innerWidth };
  }, sid);
}
const inside = (pts, W, H) => (pts || []).every((p) => p[0] >= -1 && p[1] >= -1 && p[0] <= W + 1 && p[1] <= H + 1);

function bench(s, tag) {
  const B = s.bodies || {};
  const out = Object.entries(B).filter(([, g]) => !inside(g.ext, s.W, s.H)).map(([id]) => id);
  check(`${tag}: every body inside the canvas, nothing said under the drawing`, !out.length && !s.warn && !(s.problems || []).length,
    { out, warn: s.warn, problems: s.problems });
  check(`${tag}: no horizontal scroll`, s.sw <= s.iw, { sw: s.sw, iw: s.iw });
  // the pointer against the frame's reading meas.F (the computation), not the drawing's own state (review R-W08 F-5 (d))
  const D = B.D, F = s.frame && s.frame.meas ? s.frame.meas.F : undefined;
  if (D && F !== undefined) {
    const scalePx = D.ticks[0] && D.ticks[D.ticks.length - 1] ? Math.hypot(D.ticks[0].at[0] - D.ticks[D.ticks.length - 1].at[0], D.ticks[0].at[1] - D.ticks[D.ticks.length - 1].at[1]) : 0;
    const want = Math.max(0, Math.min(F, D.ticks[D.ticks.length - 1].F)) / D.ticks[D.ticks.length - 1].F;
    check(`${tag}: the dynamometer's pointer on the frame's reading ${F}`, scalePx > 0 && Math.abs(D.x / scalePx - want) < 1e-6, { x: D.x, scalePx, want });
  }
  // the weights drawn are the load the frame computes (lever and pulleys: the frame's m_load in grams)
  const m = s.frame && s.frame.meas ? s.frame.meas.m_load : undefined;
  if (B.W && m !== undefined) check(`${tag}: the weights drawn are the frame's load ${m} g`, Math.abs(B.W.total_g - m) < 1e-9, { drawn: B.W.total_g, m });
  // «Show ▸ the plot» only where there is a plot (the incline; review R-W08 F-9)
  if (s.bench) check(`${tag}: «the plot» offered only on the incline`, s.plotBox === (s.bench && s.bench.kind === "incline"), { box: s.plotBox, kind: s.bench && s.bench.kind });
}

async function open(page, screen) {
  await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=${screen}`));
  await page.waitForFunction(() => { const c = document.querySelector(".dm-screen:not([hidden]) .sch-canvas"); return c && c.__schematic && c.__schematic.bodies; }, null, { timeout: 30000 });
  await sleep(300);
}
async function choose(page, c, v) {
  if (isNum(c)) await page.locator(`.dm-screen:not([hidden]) .dm-ctl[data-param="${c.param}"] .dm-detent`).nth(c.values.indexOf(v)).click();
  else await page.locator(`.dm-screen:not([hidden]) .dm-ctl[data-param="${c.param}"] .dm-ctl-seg button[data-value='${JSON.stringify(v)}']`).click();
}
async function pick(page, sid, mf, vals) {
  for (const c of mf.controls) {
    const cur = await page.evaluate(([sid, p]) => (window.__lfExplore && window.__lfExplore[sid] ? window.__lfExplore[sid].values()[p] : window.__lfLab.step().values[p]), [sid, c.param]);
    if (cur !== vals[c.param]) await choose(page, c, vals[c.param]);
  }
  await page.waitForFunction(([sid, v]) => {
    const X = window.__lfExplore && window.__lfExplore[sid], L = window.__lfLab && window.__lfLab.step && window.__lfLab.step();
    const pt = X ? X.point() : L && L.cur && !L.pending ? L.cur.pt : null;
    return pt && pt.W && Object.entries(v).every(([k, x]) => pt.values[k] === x);
  }, [sid, vals], { timeout: 20000 });
  await sleep(120);
}
async function toPosition(page, j) {
  await page.evaluate((j) => { const e = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); e.value = String(j); e.dispatchEvent(new Event("input")); }, j);
  await sleep(150);
}
const angleFromVertical = (e) => (Math.atan2(e[0], -e[1]) * 180) / Math.PI;   // the axis hook → handle, screen y down
const vertical = (R) => R.segs.every(([a, b]) => Math.abs(a[0] - b[0]) < 0.5);

const br = await chromium.launch();
for (const [W, H] of SIZES) {
  const page = await br.newPage({ viewport: { width: W, height: H } });
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message.slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 200)); });
  const tag = (x) => `${W}x${H} ${x}`;

  // «Lever»: every point
  await open(page, "lever");
  let mf = await manifest("lever"), bad = [];
  for (let i = 0; i < mf.points.length; i++) {
    await pick(page, "lever", mf, valuesAt(mf, i));
    const s = await state(page, "lever"), m = s.frame.meas, B = s.bodies;
    bench(s, tag(`lever p${i}`));
    const phi = angleFromVertical(B.D.e);
    if (Math.abs(phi - m.phi) > 1e-6 || Math.abs(B.a.length_m - m.arm) > 1e-6 || Math.abs(B.l.length_m - m.l_dyn) > 1e-6) bad.push({ i, phi, arm: B.a.length_m, l: B.l.length_m, m });
  }
  check(tag("lever: the drawn arms and the dynamometer's angle are the frame's at every point"), !bad.length, { bad: bad.slice(0, 3) });
  await page.screenshot({ path: `${SHOTS}/s08_${LANG}_${W}_lever.png` });

  // «Pulleys»: every point
  await open(page, "pulleys");
  mf = await manifest("pulleys"); bad = [];
  for (let i = 0; i < mf.points.length; i++) {
    await pick(page, "pulleys", mf, valuesAt(mf, i));
    const s = await state(page, "pulleys");
    bench(s, tag(`pulleys p${i}`));
    if (!vertical(s.bodies.R)) bad.push({ i, segs: s.bodies.R.segs });
  }
  check(tag("pulleys: every piece of the rope vertical at every point"), !bad.length, { bad: bad.slice(0, 2) });
  await page.screenshot({ path: `${SHOTS}/s08_${LANG}_${W}_pulleys.png` });

  // «Incline»: four points played for 3 s
  await open(page, "incline");
  mf = await manifest("incline");
  for (const vals of [{}, { angle_deg: 10.0 }, { angle_deg: 45.0, lb: "200.0" }, { sf: "felt" }]) {
    await pick(page, "incline", mf, { ...valuesAt(mf, mf.default ?? 0), ...vals });
    const played = () => page.waitForFunction(() => { const X = window.__lfExplore.incline, p = X.point(); return p && p.W && p.W.frames[X.frameIndex()].meta.t >= 2.5; }, null, { timeout: 8000 }).then(() => true).catch(() => false);
    const b = page.locator(".dm-screen:not([hidden]) .dm-play").first();
    for (let k = 0; k < 3; k++) { if (await b.count()) await b.click(); if (await played()) break; }  // a click that only armed the launch
    const s = await state(page, "incline");
    bench(s, tag(`incline ${JSON.stringify(vals)}`));
    const fb = s.frame.bodies.B;
    check(tag(`incline ${JSON.stringify(vals)}: the block where the frame puts it`), Math.abs(s.bodies.B.s - fb.s) < 1e-9, { drawn: s.bodies.B.s, frame: fb.s });
    check(tag(`incline ${JSON.stringify(vals)}: the block at its start s0 plus the frame's travel`), Math.abs(s.bodies.B.s - (s.bench.s0 + s.frame.meas.s)) < 1e-7, { drawn: s.bodies.B.s, s0: s.bench.s0, s: s.frame.meas.s });
    // the plot's samples up to the moment shown, and up to it: its last sample within one sample of the frame's time (F-2;
    // 1e-5 s for the samples' times quantised to 16 bits over each message)
    check(tag(`incline ${JSON.stringify(vals)}: the plot's samples up to the moment shown`), s.plot && s.plot.n > 0 && s.plot.n <= Math.floor(s.frame.t * 250 + 1e-6) + 1, { plot: s.plot, t: s.frame.t });
    check(tag(`incline ${JSON.stringify(vals)}: the plot reaches the moment shown`), s.plot && s.plot.tLast !== null && s.plot.tLast >= s.frame.t - 1 / 250 - 1e-5, { tLast: s.plot && s.plot.tLast, t: s.frame.t });
  }
  await page.screenshot({ path: `${SHOTS}/s08_${LANG}_${W}_incline.png` });

  // Lab work: part 1 over its axis, part 2 over its axis, part 3 with its dimensions
  await open(page, "lab");
  const lab = { lever: await manifest("lab.lever"), pulleys: await manifest("lab.pulleys") };
  await pick(page, "lab", lab.lever, { ar: "0.3", ld: "200.0", pv: "end" });
  bad = [];
  for (let j = 0; j < 5; j++) {
    await toPosition(page, j);
    const s = await state(page, "lab");
    bench(s, tag(`lab part 1 position ${j}`));
    const phi = angleFromVertical(s.bodies.D.e);
    if (Math.abs(phi - s.frame.meas.phi) > 1e-6) bad.push({ j, phi, want: s.frame.meas.phi });
  }
  check(tag("lab part 1: the dynamometer drawn at each position's angle"), !bad.length, { bad });
  await page.screenshot({ path: `${SHOTS}/s08_${LANG}_${W}_lab1.png` });
  await page.locator(".dm-steps button").nth(1).click();
  await page.waitForFunction(() => { const s = window.__lfLab && window.__lfLab.step(); return s && s.step && s.step.id === "pulleys" && s.cur; }, null, { timeout: 20000 });
  for (const mc of ["fixed", "movable", "tackle"]) {
    await pick(page, "lab", lab.pulleys, { lp: "200.0", mc, pulley_g: 50.0, zr: "used" });
    bad = [];
    let h0 = null;
    for (let j = 0; j < 5; j++) {
      await toPosition(page, j);
      const s = await state(page, "lab");
      bench(s, tag(`lab part 2 ${mc} position ${j}`));
      const m = s.frame.meas, n = { fixed: 1, movable: 2, tackle: 4 }[mc];
      if (!vertical(s.bodies.R) || Math.abs(m.s - n * m.h) > 1e-12) bad.push({ j, h: m.h, s: m.s });
      const hook = (s.bodies.Mv || s.bodies.W).anchors[mc === "fixed" ? "top" : "hook"];
      if (j === 0) h0 = { y: hook[1], h: m.h, k: s.bodies.R && s.W };
      else if (Math.abs((h0.y - hook[1]) - (m.h - h0.h) * (Math.abs(s.bodies.D.ticks[0].at[1] - s.bodies.D.ticks[s.bodies.D.ticks.length - 1].at[1]) / 0.1)) > 0.5) bad.push({ j, rise_px: h0.y - hook[1] });
    }
    check(tag(`lab part 2 ${mc}: the rope vertical, s = n·h and the load drawn risen by h at every position`), !bad.length, { bad: bad.slice(0, 3) });
  }
  // zeroed hanging over a fixed pulley (hook upwards) the reading is 2w below the rope's pull: the pointer on the reading
  await pick(page, "lab", lab.pulleys, { lp: "200.0", mc: "fixed", pulley_g: 50.0, zr: "hanging" });
  await toPosition(page, 2);
  bench(await state(page, "lab"), tag("lab part 2 fixed, zeroed hanging"));
  await page.screenshot({ path: `${SHOTS}/s08_${LANG}_${W}_lab2.png` });
  await page.locator(".dm-steps button").nth(2).click();
  await page.waitForFunction(() => { const s = window.__lfLab && window.__lfLab.step(); return s && s.step && s.step.id === "incline" && s.cur; }, null, { timeout: 20000 });
  await sleep(500);
  const s3 = await state(page, "lab");
  bench(s3, tag("lab part 3"));
  check(tag("lab part 3: the board's length L and its upper end's height H drawn"), !!(s3.bodies.dl && s3.bodies.dh)
    && Math.abs(s3.bodies.dl.length_m - 1.0) < 1e-6 && Math.abs(s3.bodies.dh.length_m - (Math.sin(Math.PI / 6) + 0.02 * Math.cos(Math.PI / 6))) < 1e-6,
    { L: s3.bodies.dl && s3.bodies.dl.length_m, H: s3.bodies.dh && s3.bodies.dh.length_m });
  await page.screenshot({ path: `${SHOTS}/s08_${LANG}_${W}_lab3.png` });

  // Watch
  await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=watch`));
  await page.waitForFunction(() => { const c = document.querySelector(".dm-screen:not([hidden]) .sch-canvas"); return c && c.__schematic && c.__schematic.bodies; }, null, { timeout: 30000 });
  await sleep(1500);
  const sw = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth }));
  check(tag("watch: no horizontal scroll"), sw.sw <= sw.iw, sw);
  await page.screenshot({ path: `${SHOTS}/s08_${LANG}_${W}_watch.png` });
  check(tag("no page error"), !errs.length, { errs: errs.slice(0, 3) });
  await page.close();
}
await br.close();
console.log(failed ? `${failed} failed` : "all passed");
process.exit(failed ? 1 : 0);
