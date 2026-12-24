// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// R-W31: Lab work of S31 in a browser: every part opened, a screenshot of each; in part 1 the scope's ground clip moved from
// terminal 1 to terminal 2 with the magnet at the same place: how many pixels of the schematic's canvas change.
// usage: node look_lab.mjs <port> <WxH,WxH>; LFVIZ_LANG, SHOTS.
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { LANG, inLang } from "./lfi18n.mjs";
if (process.argv.includes("--help")) { console.log("usage: node look_lab.mjs <port> <WxH,WxH>"); process.exit(0); }
const base = `http://127.0.0.1:${process.argv[2] || "18731"}`, SIZES = (process.argv[3] || "1280x800,390x844").split(",").map((s) => s.split("x").map(Number));
const SHOTS = process.env.SHOTS || "/pw/shots"; mkdirSync(SHOTS, { recursive: true });
const br = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const grab = (page) => page.evaluate(() => { const cv = [...document.querySelectorAll(".dm-screen:not([hidden]) .sch-canvas")].find((e) => !!e.offsetParent);
  const g = cv.getContext("2d"), d = g.getImageData(0, 0, cv.width, cv.height).data; window.__prev2 = window.__prev; window.__prev = d; return { w: cv.width, h: cv.height }; });
for (const [W, H] of SIZES) {
  const ctx = await br.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: W < 500 ? 2 : 1 });
  const page = await ctx.newPage(); const tag = `${LANG}_${W}x${H}`;
  await page.goto(inLang(`${base}/run?demo=s31_induction&screen=lab`));
  await page.waitForFunction(() => window.__lfLab && window.__lfLab.step, null, { timeout: 120000 });
  const n = await page.locator(".dm-screen:not([hidden]) .dm-steps button").count();
  for (let k = 0; k < n; k++) {
    await page.locator(".dm-screen:not([hidden]) .dm-steps button").nth(k).click(); await wait(2500);
    await page.screenshot({ path: `${SHOTS}/lab${k + 1}_${tag}.png`, timeout: 60000 }).catch((e) => console.log(String(e).slice(0, 100)));
    if (k === 0) {
      await grab(page);
      await page.locator('.dm-screen:not([hidden]) .dm-ctl[data-param="gr"] .dm-ctl-seg button').nth(1).click(); await wait(2500); await grab(page);
      const diff = await page.evaluate(() => { const a = window.__prev2, b = window.__prev; let c = 0; for (let i = 0; i < a.length; i += 4) if (a[i] !== b[i] || a[i + 1] !== b[i + 1] || a[i + 2] !== b[i + 2] || a[i + 3] !== b[i + 3]) c++; return { same_size: a.length === b.length, changed: c, of: a.length / 4 }; });
      console.log(JSON.stringify({ tag, "ground clip t1 -> t2: pixels of the schematic changed": diff }));
      await page.screenshot({ path: `${SHOTS}/lab1_t2_${tag}.png`, timeout: 60000 });
    }
  }
  await ctx.close();
}
await br.close();
