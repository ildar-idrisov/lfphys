// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S04's view on its screens in a browser, in the language of LFVIZ_LANG (en by default), at every viewport size given
// (1280x800 and 390x844 by default). What the view drew where comes from the canvas's `__layout`
// (s04_circular_motion/web/view.js, written at every frame):
//  - on every screen: the scene, the view from above and the graph inside the canvas and clear of each other; every
//    label of the canvas inside it; no horizontal scroll; no page error;
//  - Explore on a phone: the readouts laid over the view's corner cover neither the scene nor the view from above;
//  - «Conical pendulum» while the ball circles: «h = … m» and «r = … m» drawn, clear of each other; the turn counter
//    drawn once the first turn is done; the light gate's display drawn, clear of the turn counter and of the cone's
//    labels (review R-AB4a S-1);
//  - «Cut the thread» played to its end: the landing's label drawn, inside the canvas;
//  - Watch: at each caption, a caption laid over the stage (a wide screen) covers neither the scene nor the insets;
//  - Lab work draws what Explore draws (the scene, the insets); at 390 px the view, a control and «Measure» on the
//    screen together; screenshots of every screen.
// Run against a PRIVATE server with S04's recordings and atlases built by the code under test (site/record.py --world
// s04_circular_motion or site/fixtures.py), never the shared one on 8479; the commands are those of
// tests/browser/demo_screens.mjs, with this file:
//   sh -c "cp /v/tests/browser/lfi18n.mjs /v/s04_circular_motion/tests/s04_screens.mjs /pw/ && node /pw/s04_screens.mjs 8704"
// Prints one JSON line per check and "all passed" or the number failed (exit code 1).
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { LANG, inLang } from "./lfi18n.mjs";

const port = process.argv[2] || "8704";
const SIZES = (process.argv[3] || "1280x800,390x844").split(",").map((s) => s.split("x").map(Number));
const base = `http://127.0.0.1:${port}`;
const SHOTS = process.env.SHOTS || "/pw/shots";
mkdirSync(SHOTS, { recursive: true });
const WORLD = "s04_circular_motion";
let failed = 0;
const check = (name, ok, info = {}) => { if (!ok) failed++; console.log(JSON.stringify({ check: `${LANG} ${name}`, ok: !!ok, ...info })); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const overlap = (a, b) => !!(a && b && a[0] < b[2] - 0.5 && b[0] < a[2] - 0.5 && a[1] < b[3] - 0.5 && b[1] < a[3] - 0.5);
const inside = (a, W, H) => !a || (a[0] >= -1 && a[1] >= -1 && a[2] <= W + 1 && a[3] <= H + 1);

async function state(page) {
  return page.evaluate(() => {
    const scr = document.querySelector(".dm-screen:not([hidden])");
    const c = scr && scr.querySelector(".dm-stage canvas"), L = c && c.__layout;
    const ro = scr && scr.querySelector(".dm-stage > .dm-readouts");
    let rob = null;
    if (ro && ro.offsetHeight && getComputedStyle(ro).position === "absolute") {
      const a = ro.getBoundingClientRect(), b = c.getBoundingClientRect();
      rob = [a.left - b.left, a.top - b.top, a.right - b.left, a.bottom - b.top];
    }
    return { L: L ? JSON.parse(JSON.stringify(L)) : null, W: c ? c.clientWidth : 0, H: c ? c.clientHeight : 0, ro: rob,
             sw: document.documentElement.scrollWidth, iw: innerWidth };
  });
}
function common(s, tag) {
  check(`${tag}: no horizontal scroll`, s.sw <= s.iw, { scrollWidth: s.sw, width: s.iw });
  const L = s.L || {};
  const boxes = { scene: L.scene, top: L.top, graph: L.graph };
  check(`${tag}: the scene and the insets inside the canvas`, Object.values(boxes).every((b) => inside(b, s.W, s.H)), boxes);
  check(`${tag}: the scene and the insets clear of each other`, !overlap(L.scene, L.top) && !overlap(L.scene, L.graph)
    && !overlap(L.top, L.graph), boxes);
  const out = (L.labels || []).filter((x) => !inside(x.box, s.W, s.H)).map((x) => x.text);
  check(`${tag}: every label of the canvas inside it`, !out.length, { out });
  if (s.ro) check(`${tag}: the readouts over the corner cover neither the scene nor the view from above`,
    !overlap(s.ro, L.scene) && !overlap(s.ro, L.top), { readouts: s.ro, scene: L.scene, top: L.top });
}
async function open(page, screen) {
  await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=${screen}`));
  await page.waitForFunction(() => { const c = document.querySelector(".dm-screen:not([hidden]) .dm-stage canvas"); return c && c.__layout && c.__layout.scene; }, null, { timeout: 30000 });
  await sleep(400);
}
async function play(page, ms) {
  const b = page.locator(".dm-screen:not([hidden]) .dm-play").first();
  if (await b.count()) await b.click();
  await sleep(ms);
}

const br = await chromium.launch();
for (const [W, H] of SIZES) {
  const page = await br.newPage({ viewport: { width: W, height: H } });
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message.slice(0, 200)));
  const tag = (x) => `${W}x${H} ${x}`;

  // «Conical pendulum»
  await open(page, "cone");
  common(await state(page), tag("cone at the start"));
  await play(page, 3200);
  let s = await state(page);
  common(s, tag("cone circling"));
  check(tag("cone: h and r drawn, clear of each other"), s.L.cone && s.L.cone.h && s.L.cone.r && !overlap(s.L.cone.h, s.L.cone.r), s.L.cone || {});
  check(tag("cone: the turn counter drawn"), !!s.L.turns, {});
  check(tag("cone: the light gate's display drawn, clear of the turn counter and the cone's labels"),
    !!s.L.gate && !overlap(s.L.gate, s.L.turns) && !(s.L.cone && (overlap(s.L.gate, s.L.cone.h) || overlap(s.L.gate, s.L.cone.r))),
    { gate: s.L.gate, turns: s.L.turns });
  await page.screenshot({ path: `${SHOTS}/s04_${LANG}_${W}_cone.png` });

  // «Cut the thread», played to its end
  await open(page, "cut");
  await play(page, 4200);
  s = await state(page);
  common(s, tag("cut landed"));
  check(tag("cut: the landing's label drawn"), !!s.L.landing && inside(s.L.landing, s.W, s.H), { landing: s.L.landing });
  await page.screenshot({ path: `${SHOTS}/s04_${LANG}_${W}_cut.png` });

  // Lab work: what Explore draws, and on a phone the view, a control and «Measure» together
  await open(page, "lab");
  await play(page, 2500);
  s = await state(page);
  common(s, tag("lab"));
  check(tag("lab: the scene and the view from above drawn"), !!(s.L.scene && s.L.top), {});
  if (W < 600) {
    const r = await page.evaluate(() => {
      const scr = document.querySelector(".dm-screen:not([hidden])");
      const vis = (e) => { if (!e) return false; const b = e.getBoundingClientRect(); return b.bottom > 0 && b.top < innerHeight && b.height > 0; };
      return { view: vis(scr.querySelector(".dm-stage canvas")), measure: vis(scr.querySelector(".dm-measure")),
               control: [...scr.querySelectorAll(".dm-ctl")].some(vis) };
    });
    check(tag("lab: the view, a control and «Measure» on the screen together"), r.view && r.measure && r.control, r);
  }
  await page.screenshot({ path: `${SHOTS}/s04_${LANG}_${W}_lab.png` });

  // Watch: at each caption the caption clear of the scene and the insets (a caption laid over the stage)
  await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=watch`));
  await page.waitForFunction(() => window.__lfWatch && window.__lfWatch.state.story, null, { timeout: 30000 });
  const caps = await page.evaluate(() => window.__lfWatch.state.story.captions.map((c) => c.step));
  const bad = [];
  for (const k of caps) {
    await page.evaluate((j) => { const e = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); e.value = String(j); e.dispatchEvent(new Event("input")); }, k);
    await sleep(250);
    const r = await page.evaluate(() => {
      const scr = document.querySelector(".dm-screen:not([hidden])"), c = scr.querySelector(".dm-stage canvas"), cap = scr.querySelector(".dm-caption");
      if (!cap || cap.hidden || getComputedStyle(cap).position !== "absolute") return null;
      const a = c.getBoundingClientRect(), b = cap.getBoundingClientRect();
      return { cap: [b.left - a.left, b.top - a.top, b.right - a.left, b.bottom - a.top], L: c.__layout };
    });
    if (r && (overlap(r.cap, r.L.scene) || overlap(r.cap, r.L.top) || overlap(r.cap, r.L.graph))) bad.push({ step: k, cap: r.cap, scene: r.L.scene });
  }
  check(tag("watch: no caption over the scene or the insets"), !bad.length, { bad, captions: caps.length });
  common(await state(page), tag("watch"));
  await page.screenshot({ path: `${SHOTS}/s04_${LANG}_${W}_watch.png` });
  check(tag("no page error"), !errs.length, { errs });
  await page.close();
}
await br.close();
console.log(failed ? `${failed} failed` : "all passed");
process.exit(failed ? 1 : 0);
