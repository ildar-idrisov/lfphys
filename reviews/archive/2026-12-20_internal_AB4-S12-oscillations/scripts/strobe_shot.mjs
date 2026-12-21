// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// Review R-S12: Explore «Resonance» at a drive of 10 mm with the disc in water, at the frequency nearest the peak:
// a screenshot of the stage and the view's layout (the support's bar, the coil's top end, the mass) as drawn.
// Usage: node strobe_shot.mjs <port> <out dir>   (against a PRIVATE server with S12's build; --help prints this)
import { chromium } from "playwright";
import { writeFileSync, mkdirSync } from "node:fs";
if (process.argv.includes("--help") || process.argv.includes("-h")) { console.log("usage: node strobe_shot.mjs <port> <out dir>"); process.exit(0); }
const port = process.argv[2] || "8713", out = process.argv[3] || "/pw/shots-strobe";
mkdirSync(out, { recursive: true });
const br = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
const page = await (await br.newContext({ viewport: { width: 1280, height: 800 } })).newPage();
await page.goto(`http://127.0.0.1:${port}/run?demo=s12_oscillations&screen=resonance`);
await page.waitForFunction(() => window.__lfExplore && window.__lfExplore.resonance && window.__lfExplore.resonance.point(), null, { timeout: 120000 });
const res = {};
for (const [dr, dm] of [["10.0", "water"], ["2.0", "water"]]) {
  await page.evaluate(([dr, dm]) => {
    for (const [p, x] of [["dr", dr], ["dm", dm]]) {
      const row = document.querySelector(`.dm-screen:not([hidden]) .dm-ctl[data-param="${p}"]`);
      const b = row.querySelector(`.dm-ctl-seg button[data-value='${JSON.stringify(x)}']`); if (b) b.click();
    }
  }, [dr, dm]);
  await page.waitForFunction(([dr, dm]) => { const E = window.__lfExplore.resonance; return E.values().dr === dr && E.values().dm === dm && !E.state.pending && E.point() && E.point().W; }, [dr, dm], { timeout: 120000 });
  const fr = await page.evaluate(() => window.__lfExplore.resonance.point().W.frames.map((f) => ((f.meta || f).meas || {})));
  const fpk = fr[fr.length - 1].f_peak;
  let j = 0; fr.forEach((m, i) => { if (Math.abs(m.f - fpk) < Math.abs(fr[j].f - fpk)) j = i; });
  await page.evaluate((k) => { const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); s.value = String(k); s.dispatchEvent(new Event("input")); }, j);
  await page.waitForTimeout(800);
  const L = await page.evaluate(() => JSON.parse(JSON.stringify(document.querySelector(".dm-screen:not([hidden]) .dm-stage canvas").__layout)));
  res[`${dm}_${dr}`] = { frame: j, f: fr[j].f, X_mm: fr[j].X, k_px_per_m: L.k, mass: L.mass, gate: L.gate, beaker: L.beaker, disc: L.disc };
  await page.screenshot({ path: `${out}/resonance_${dm}_${dr}_peak.png`, clip: { x: 0, y: 50, width: 340, height: 560 } });
}
writeFileSync(`${out}/strobe_layout.json`, JSON.stringify(res, null, 1));
console.log(JSON.stringify(res));
await br.close();
