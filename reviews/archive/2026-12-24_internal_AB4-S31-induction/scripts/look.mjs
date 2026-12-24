// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// R-W31's own look at S31 in a browser: chosen points of every Explore screen played to the end, a full-page screenshot, the
// readouts' text, and the text of the drawer («How we know this is right»): placeholders without a value and the units of
// the checks. Run beside lfi18n.mjs with a private server of the built recordings: look.mjs <port> <sizes>; LFVIZ_LANG,
// SHOTS (the folder of the pictures).
import { chromium } from "playwright";
import { mkdirSync, writeFileSync } from "node:fs";
import { LANG, inLang } from "./lfi18n.mjs";
if (process.argv.includes("--help")) { console.log("usage: node look.mjs <port> <WxH,WxH>"); process.exit(0); }
const base = `http://127.0.0.1:${process.argv[2] || "18731"}`, SIZES = (process.argv[3] || "1280x800,390x844").split(",").map((s) => s.split("x").map(Number));
const SHOTS = process.env.SHOTS || "/pw/shots"; mkdirSync(SHOTS, { recursive: true });
const br = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
const settle = (page, ms) => page.evaluate((m) => new Promise((r) => setTimeout(r, m)), ms);
const PICK = { coil: { cl: "562_14", mo: "d20", ci: "closed" }, rings: { rg: "closed", v: 0.2 }, pipe: { mg: "d10x20", tb: "cu15" }, generator: { ld: "short", rate: 20 } };
for (const [W, H] of SIZES) {
  const ctx = await br.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: W < 500 ? 2 : 1 });
  const page = await ctx.newPage(); const tag = `${LANG}_${W}x${H}`;
  for (const [id, want] of Object.entries(PICK)) {
    try {
      await page.goto(inLang(`${base}/run?demo=s31_induction&screen=${id}`));
      await page.waitForFunction((s) => window.__lfExplore && window.__lfExplore[s] && window.__lfExplore[s].point(), id, { timeout: 120000 });
      const mf = await page.evaluate((s) => window.__lfExplore[s].atlas.manifest, id);
      console.log(JSON.stringify({ id, controls: mf.controls.map((c) => [c.param, c.values]) }));
      for (const c of mf.controls) {
        if (!(c.param in want)) continue;
        const k = c.values.indexOf(want[c.param]); if (k < 0) { console.log(`no value ${want[c.param]} for ${c.param}`); continue; }
        const row = page.locator(`.dm-screen:not([hidden]) .dm-ctl[data-param="${c.param}"]`);
        const seg = row.locator(".dm-ctl-seg button"); if (await seg.count()) await seg.nth(k).click(); else await row.locator(".dm-detent").nth(k).click({ force: true });
      }
      await settle(page, 1500);
      await page.locator(".dm-screen:not([hidden]) .dm-play").click(); await settle(page, 1500);
      for (const w of [0.5, 1]) {
        await page.evaluate((x) => { const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); s.value = String(Math.round(x * Number(s.max))); s.dispatchEvent(new Event("input")); }, w);
        await settle(page, 400); await page.screenshot({ path: `${SHOTS}/look_${id}_${w}_${tag}.png`, fullPage: true, timeout: 60000 });
      }
      console.log(JSON.stringify({ id, tag, screen: (await page.locator(".dm-screen:not([hidden])").innerText()).replace(/\s+/g, " ").slice(0, 1500) }));
      const direct = page.locator(".dm-top > .dm-how");
      if (await direct.isVisible()) await direct.click(); else { await page.locator(".dm-menu > summary").click(); await page.locator(".dm-menu-box button").first().click(); }
      await settle(page, 600);
      const t = await page.locator(".dm-drawer-body").innerText(); writeFileSync(`${SHOTS}/look_${id}_${tag}.txt`, t);
      console.log(JSON.stringify({ id, tag, braces: t.split("\n").filter((l) => /\{\w+[:}]/.test(l)).map((l) => l.slice(0, 260)) }));
    } catch (e) { console.log(JSON.stringify({ id, tag, error: String(e).slice(0, 300) })); }
  }
  await ctx.close();
}
await br.close();
