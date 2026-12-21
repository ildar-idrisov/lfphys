// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// Review R-W3 (RB1, world r03_sorkin_plate_2d): what the Explore screens print where the far field is below a point's
// threshold, and which labels the view truncates. Against a PRIVATE server with the build's atlases (never 8479).
// For each probe (screen, control values, energy position): the readouts' texts, the view's labels named kf0 (the far
// plot's κ(0)), q1–q3 (the amplitude panel: the closures' quality and ε(0)'s decomposition), kn0, and every label the
// view shortened with «…»; a screenshot per probe. Prints one JSON line per probe.
// Usage (Playwright image, this file and the repository's tests/browser/lfi18n.mjs in the working folder):
//   node rw3_probe.mjs <port> [sizes, default 1280x800,390x844]
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { LANG, inLang } from "./lfi18n.mjs";

const port = process.argv[2] || "8796";
const SIZES = (process.argv[3] || "1280x800,390x844").split(",").map((s) => s.split("x").map(Number));
const base = `http://127.0.0.1:${port}`;
const SHOTS = process.env.SHOTS || "/pw/shots";
mkdirSync(SHOTS, { recursive: true });
const WORLD = "r03_sorkin_plate_2d";
// (screen, control values, bar position 0..1): E₀ is the middle of seven axis energies
const PROBES = [
  ["closing", { wallkind: "r25", how: "plug" }, 0.5],     // S1 at E₀: κ_far(0) −1.45×10⁻⁵ < 1.7×10⁻⁵
  ["closing", { wallkind: "black", how: "front" }, 0.5],  // κ_far(0) +5.07×10⁻³ < 5.4×10⁻³
  ["closing", { wallkind: "r25", how: "front" }, 0.5],
  ["wall", { height: "2.5", thick: "3.2" }, 0.5],          // κ_far(0) −8.3×10⁻⁶ < 2.1×10⁻⁵
  ["window", { vb: "4.5", awin: "1" }, 0.5],               // κ_far(0) −6.75×10⁻⁵ < 7.7×10⁻⁵, «pairs» a readout
  ["window", { vb: "2", awin: "2" }, 1 / 6],               // E 0.95: κ_far(0) −5.5×10⁻⁵ < 7.7×10⁻⁵, pairs 16.4
  ["window", { vb: "0.6", awin: "2" }, 0.5],               // P_ABC(0) 3.3 % of the pattern's largest value
  ["width", { size: "0.5" }, 0.5],
];
const settle = (page, ms = 200) => page.evaluate((m) => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, m)))), ms);
const br = await chromium.launch();
for (const [W, H] of SIZES) {
  const tag = `${W}x${H}`;
  for (const [sid, vals, frac] of PROBES) {
    const ctx = await br.newContext({ viewport: { width: W, height: H } });
    const page = await ctx.newPage();
    const errs = [];
    page.on("pageerror", (e) => errs.push(e.message.slice(0, 200)));
    await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=${sid}`));
    const X = `(window.__lfExplore || {})[${JSON.stringify(sid)}]`;
    await page.waitForFunction(`${X} && ${X}.point()`, null, { timeout: 60000 });
    const mf = await page.evaluate(`${X}.atlas.manifest`);
    const grid = Object.fromEntries(mf.controls.map((c) => [c.param, c.values]));
    await page.evaluate(([v, g, id]) => {
      const E = (window.__lfExplore || {})[id];
      for (const [p, x] of Object.entries(v)) {
        if (E.values()[p] === x) continue;
        const row = document.querySelector(`.dm-screen:not([hidden]) .dm-ctl[data-param="${p}"]`);
        const btn = row.querySelector(`button[data-value='${JSON.stringify(x)}']`);
        if (btn) btn.click(); else row.querySelectorAll(".dm-detent")[g[p].indexOf(x)].click();
      }
    }, [vals, grid, sid]);
    await page.waitForFunction(([v, id]) => { const p = (window.__lfExplore || {})[id].point(); return p && Object.entries(v).every(([k, x]) => p.values[k] === x); }, [vals, sid], { timeout: 60000 });
    await settle(page, 300);
    await page.evaluate((f) => {
      const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline");
      s.value = String(Math.round(Number(s.min || 0) + f * (Number(s.max) - Number(s.min || 0)))); s.dispatchEvent(new Event("input"));
    }, frac);
    await settle(page, 400);
    const r = await page.evaluate(() => {
      const S = document.querySelector(".dm-screen:not([hidden])");
      const cv = S.querySelector(".dm-stage canvas");
      const L = cv && cv.__layout ? cv.__layout : { labels: [] };
      const pick = (n) => L.labels.filter((q) => q.name === n).map((q) => q.text);
      return { readouts: [...S.querySelectorAll(".dm-readout")].map((e) => e.textContent.replace(/\s+/g, " ").trim()),
        kf0: pick("kf0"), kn0: pick("kn0"), q1: pick("q1"), q2: pick("q2"), q3: pick("q3"), farTitle: pick("farylabel"),
        cut: L.labels.filter((q) => /…$/.test(q.text)).map((q) => `${q.name}: ${q.text}`) };
    });
    const name = `${sid}_${Object.values(vals).join("-")}_${Math.round(frac * 6)}_${LANG}_${tag}`;
    await page.screenshot({ path: `${SHOTS}/rw3_${name}.png` });
    console.log(JSON.stringify({ lang: LANG, size: tag, screen: sid, values: vals, frac, ...r, errs }));
    await ctx.close();
  }
}
await br.close();
