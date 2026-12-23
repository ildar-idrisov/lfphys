// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S37's view on its screens in a browser, in the language of LFVIZ_LANG (en by default), at every viewport size given
// (1280x800 and 390x844 by default). What the view drew where comes from the canvas's `__layout`
// (s37_dispersion/web/view.js, written at every frame):
//  - «Prism»: the whole bench, the prism enlarged, the screen's image and its enlarged strip inside the canvas and clear
//    of each other, at the first, the middle, three quarters and the last position of the table's angle (the light
//    totally reflected inside at the first: the screen says so); the screen's window the same at every position (fixed
//    in the room, review AB4-S37 S6) while the lit part moves and changes its length on it; every label inside the
//    canvas; on a phone the readouts below the view;
//  - «Colours and filters»: the three swatches and the spectra inside the canvas and clear of each other;
//  - «Rainbow»: the sky and the enlarged radius inside the canvas and clear of each other, for the drop and the flask;
//  - Watch: at each caption, a caption laid over the stage covers neither the bench nor the prism nor the screen's image;
//  - Lab work: the bench drawn; at 390 px the view, a control and «Measure» on the screen together;
//  - every screen: no horizontal scroll, no page error; screenshots of every screen.
// Run against a PRIVATE server with S37's recordings and atlases built by the code under test (site/record.py --world
// s37_dispersion), never the shared one on 8479; the commands are those of tests/browser/demo_screens.mjs, with this file:
//   sh -c "cp /v/tests/browser/lfi18n.mjs /v/s37_dispersion/tests/s37_screens.mjs /pw/ && node /pw/s37_screens.mjs 8737"
// Prints one JSON line per check and "all passed" or the number failed (exit code 1).
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { LANG, inLang } from "./lfi18n.mjs";

const port = process.argv[2] || "8737";
const SIZES = (process.argv[3] || "1280x800,390x844").split(",").map((s) => s.split("x").map(Number));
const base = `http://127.0.0.1:${port}`;
const SHOTS = process.env.SHOTS || "/pw/shots";
mkdirSync(SHOTS, { recursive: true });
const WORLD = "s37_dispersion";
let failed = 0;
const check = (name, ok, info = {}) => { if (!ok) failed++; console.log(JSON.stringify({ check: `${LANG} ${name}`, ok: !!ok, ...info })); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const overlap = (a, b) => !!(a && b && a[0] < b[2] - 0.5 && b[0] < a[2] - 0.5 && a[1] < b[3] - 0.5 && b[1] < a[3] - 0.5);
const inside = (a, W, H) => !a || (a[0] >= -1 && a[1] >= -1 && a[2] <= W + 1 && a[3] <= H + 1);

async function state(page) {
  return page.evaluate(() => {
    const scr = document.querySelector(".dm-screen:not([hidden])");
    const c = scr && scr.querySelector(".dm-stage canvas"), L = c && c.__layout;
    return { L: L ? JSON.parse(JSON.stringify(L)) : null, W: c ? c.clientWidth : 0, H: c ? c.clientHeight : 0,
             sw: document.documentElement.scrollWidth, iw: innerWidth };
  });
}
function common(s, tag, names) {
  check(`${tag}: no horizontal scroll`, s.sw <= s.iw, { scrollWidth: s.sw, width: s.iw });
  const L = s.L || {};
  const boxes = Object.fromEntries(names.map((n) => [n, L[n]]));
  check(`${tag}: ${names.join(", ")} drawn inside the canvas`, names.every((n) => L[n] && inside(L[n], s.W, s.H)), boxes);
  const pairs = [];
  for (let i = 0; i < names.length; i++) for (let j = i + 1; j < names.length; j++) if (overlap(L[names[i]], L[names[j]])) pairs.push([names[i], names[j]]);
  check(`${tag}: ${names.join(", ")} clear of each other`, !pairs.length, { pairs });
  const out = (L.labels || []).filter((x) => !inside(x.box, s.W, s.H)).map((x) => x.text);
  check(`${tag}: every label of the canvas inside it`, !out.length, { out });
}
async function open(page, screen, key = "scene") {
  await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=${screen}`));
  await page.waitForFunction((k) => { const c = document.querySelector(".dm-screen:not([hidden]) .dm-stage canvas"); return c && c.__layout && c.__layout[k]; }, key, { timeout: 60000 });
  await sleep(500);
}
async function axisTo(page, where) {  // the axis bar's slider to its first, middle or last position
  await page.evaluate((w) => {
    const e = document.querySelector(".dm-screen:not([hidden]) .dm-timeline");
    if (!e) return;
    const max = Number(e.max), min = Number(e.min);
    e.value = String(w === "first" ? min : w === "last" ? max : w === "3/4" ? Math.round(min + 0.75 * (max - min)) : Math.round((min + max) / 2));
    e.dispatchEvent(new Event("input"));
  }, where);
  await sleep(600);
}

const br = await chromium.launch();
for (const [W, H] of SIZES) {
  const page = await br.newPage({ viewport: { width: W, height: H } });
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message.slice(0, 200)));
  const tag = (x) => `${W}x${H} ${x}`;

  await open(page, "prism");
  const wins = {}, lits = {};
  for (const where of ["first", "middle", "3/4", "last"]) {
    await axisTo(page, where);
    const s = await state(page);
    common(s, tag(`prism at the ${where} position`), ["bench", "close", "screen", "zoom"]);
    wins[where] = s.L && s.L.window; lits[where] = s.L && s.L.lit;
    await page.screenshot({ path: `${SHOTS}/s37_${LANG}_${W}_prism_${where.replace("/", "of")}.png` });
  }
  // (at a position with no light on the screen, the first: «no light on the screen», no window drawn)
  const lw = Object.values(wins).filter(Boolean);
  const same = lw.length >= 3 && lw.every((w) => Math.abs(w[0] - lw[0][0]) < 1e-9 && Math.abs(w[1] - lw[0][1]) < 1e-9);
  check(tag("prism: the screen's window is the same at every lit position (fixed in the room)"), same, { wins });
  const [a, b] = [lits.middle, lits["3/4"]];
  const moved = !!(a && b) && (Math.abs((a[0] + a[1]) / 2 - (b[0] + b[1]) / 2) > 1 || Math.abs((a[1] - a[0]) - (b[1] - b[0])) > 1);
  check(tag("prism: the spectrum moves or stretches on the fixed screen as the table turns"), moved, { lits });

  await open(page, "colours", "swatches");
  common(await state(page), tag("colours"), ["swatches", "spectra"]);
  await page.screenshot({ path: `${SHOTS}/s37_${LANG}_${W}_colours.png` });

  await open(page, "rainbow", "sky");
  common(await state(page), tag("rainbow"), ["sky", "strip"]);
  await page.screenshot({ path: `${SHOTS}/s37_${LANG}_${W}_rainbow.png` });

  await open(page, "lab");
  const sl = await state(page);
  common(sl, tag("lab"), ["bench", "close", "screen", "zoom"]);
  if (W < 600) {
    const r = await page.evaluate(() => {
      const scr = document.querySelector(".dm-screen:not([hidden])");
      const vis = (e) => { if (!e) return false; const b = e.getBoundingClientRect(); return b.bottom > 0 && b.top < innerHeight && b.height > 0; };
      return { view: vis(scr.querySelector(".dm-stage canvas")), measure: vis(scr.querySelector(".dm-measure")),
               control: [...scr.querySelectorAll(".dm-ctl")].some(vis) };
    });
    check(tag("lab: the view, a control and «Measure» on the screen together"), r.view && r.measure && r.control, r);
  }
  await page.screenshot({ path: `${SHOTS}/s37_${LANG}_${W}_lab.png` });

  await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=watch`));
  await page.waitForFunction(() => window.__lfWatch && window.__lfWatch.state.story, null, { timeout: 30000 });
  const caps = await page.evaluate(() => window.__lfWatch.state.story.captions.map((c) => c.step));
  const bad = [];
  for (const k of caps) {
    await page.evaluate((j) => { const e = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); e.value = String(j); e.dispatchEvent(new Event("input")); }, k);
    await sleep(300);
    const r = await page.evaluate(() => {
      const scr = document.querySelector(".dm-screen:not([hidden])"), c = scr.querySelector(".dm-stage canvas"), cap = scr.querySelector(".dm-caption");
      if (!cap || cap.hidden || getComputedStyle(cap).position !== "absolute") return null;
      const a = c.getBoundingClientRect(), b = cap.getBoundingClientRect();
      return { cap: [b.left - a.left, b.top - a.top, b.right - a.left, b.bottom - a.top], L: c.__layout };
    });
    if (r && (overlap(r.cap, r.L.bench) || overlap(r.cap, r.L.close) || overlap(r.cap, r.L.screen))) bad.push({ step: k, cap: r.cap });
  }
  check(tag("watch: no caption over the bench, the prism or the screen's image"), !bad.length, { bad, captions: caps.length });
  common(await state(page), tag("watch"), ["bench", "close", "screen"]);
  await page.screenshot({ path: `${SHOTS}/s37_${LANG}_${W}_watch.png` });
  check(tag("no page error"), !errs.length, { errs });
  await page.close();
}
await br.close();
console.log(failed ? `${failed} failed` : "all passed");
process.exit(failed ? 1 : 0);
