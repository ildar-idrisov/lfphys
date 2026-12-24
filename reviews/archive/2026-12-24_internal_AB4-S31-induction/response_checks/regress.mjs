// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// P-31: P-FS5's regression (reviews/2026-12-23_internal_AB4-FS5-schematic/response_checks/regress.mjs) for the kinds and
// options added for S31: the layouts of s24 (2), s25, s26, s27, s32 (2), s46 (4), u45 (4) and s96 drawn by the review's
// schematic.js (/o/js) and by the processed one (/lf), every slot
// combination, with no state, with a current on every element and pin, and with negative currents and node voltages
// shown, at 720 × 480 (DPR 2) and 390 × 500 (DPR 1); pixels and records compared, the records without the new field pxPerM.
// Run (Playwright image): node regress.mjs [--help]
import { createServer } from "node:http";
import { readFileSync, existsSync } from "node:fs";
if (process.argv.includes("--help")) { console.log("usage: node regress.mjs (the review snapshot's player/js at /o/js, the repository at /lf)"); process.exit(0); }
const { chromium } = await import("/pw/node_modules/playwright/index.mjs");
const WORLDS = [["s24_ohms_law", "s24_ohms_law", ["LAYOUT", "LAYOUT_RHEO"]], ["s25_connections", "s25_connections", ["LAYOUT"]],
                ["s26_lamp_circuit", "s26_lamp_circuit", ["LAYOUT"]], ["s27_emf_internal_resistance", "s27_emf_internal_resistance", ["LAYOUT"]],
                ["s46_oscillating_circuit", "s46_oscillating_circuit", ["LAYOUT_RING", "LAYOUT_SERIES", "LAYOUT_XFMR", "LAYOUT_LINE"]],
                ["u45_power_electronics", "u45_power_electronics", ["LAYOUTS.transformer", "LAYOUTS.lcr", "LAYOUTS.inverter", "LAYOUTS.psfb"]],
                ["s96_circuit_toy", "tests/site_worlds/s96_circuit_toy", ["LAYOUT"]],
                ["s32_ac_filter", "s32_ac_filter", ["LAYOUT", "LAYOUT_RC"]]];
const PAGE = (ver, W, H) => `<!DOCTYPE html><html><head><meta charset="utf-8"><link rel="stylesheet" href="/lf/visualizations/player/assets/chrome.css">
<style>#box{width:${W}px;height:${H}px;display:flex;flex-direction:column}</style></head><body><div id="box"></div><script type="module">
import { setCatalogue } from "/${ver}/static/js/i18n.js";
import { compose, createSchematic, KINDS } from "/${ver}/static/js/schematic.js";
setCatalogue("en", {});
const W = ${JSON.stringify(WORLDS)}, out = [];
const sch = createSchematic({ title: "bench" });
// the record without the field P-31 added (pxPerM: px per metre of a drawing to scale; 0 in these layouts)
const record = () => { const { pxPerM = 0, ...o } = sch.info(); return JSON.stringify(o) + (pxPerM ? " to scale" : ""); }; document.getElementById("box").append(sch.el);
await new Promise((r) => requestAnimationFrame(r));
for (const [w, dir, names] of W) {
  const V = await import("/${ver}/viz/" + dir + "/web/view.js");
  for (const nm of names) {
    const lay = nm.split(".").reduce((o, k) => o[k], V), slots = Object.entries(lay.slots || {}), combos = [{}];
    for (const [s, d] of slots) { const n = combos.length; for (let k = 0; k < n; k++) for (const c of Object.keys(d.choices)) combos.push({ ...combos[k], [s]: c }); combos.splice(0, n); }
    for (const ch of combos) {
      let L;
      try { L = compose(lay, ch); } catch (e) { out.push({ key: w + " " + nm + " " + JSON.stringify(ch), png: "", info: "refused: " + e.message }); continue; }
      const i = {}, v = {};
      L.parts.forEach((p, k) => { const pins = KINDS[p.kind] || []; if (pins.length === 2) i[p.id] = -0.013 * (k + 1); else for (const q of pins) i[p.id + "." + q] = 0.002 * (k % 2 ? 1 : -1) * (k + 1); });
      for (const [net] of Object.entries(L.netLabels || {})) v[net] = 1.5;
      for (const st of [{}, { i }, { i, v }]) {
        sch.setLayout(L); sch.setVoltages(!!st.v); sch.setState(st); sch.redraw();
        out.push({ key: w + " " + nm + " " + JSON.stringify(ch) + (st.i ? " i" : "") + (st.v ? " v" : ""), png: sch.canvas.toDataURL(), info: record() });
      }
    }
  }
}
window.__out = out;
</script></body></html>`;
const srv = createServer((req, res) => {
  const u = new URL(req.url, "http://x"), p = u.pathname;
  const send = (body, type) => { res.writeHead(200, { "content-type": type }); res.end(body); };
  if (p === "/favicon.ico") { res.writeHead(204); return res.end(); }
  let m = /^\/(old|new)-(\d+)x(\d+)\.html$/.exec(p);
  if (m) return send(PAGE(m[1], m[2], m[3]), "text/html");
  m = /^\/(old|new)\/static\/js\/(.+)$/.exec(p);
  if (m) { const f = (m[1] === "old" ? "/o/js/" : "/lf/visualizations/player/js/") + m[2]; if (!m[2].includes("..") && existsSync(f)) return send(readFileSync(f), "text/javascript"); }
  m = /^\/(old|new)\/viz\/(.+)\/web\/view\.js$/.exec(p);
  if (m && !m[2].includes("..")) return send(readFileSync(`/lf/visualizations/${m[2]}/web/view.js`, "utf8").replaceAll('"/static/js/', `"/${m[1]}/static/js/`), "text/javascript");
  if (p.startsWith("/static/locales/")) return send(JSON.stringify({ messages: {} }), "application/json");
  if (p.startsWith("/lf/") && !p.includes("..") && existsSync(p)) return send(readFileSync(p), p.endsWith(".css") ? "text/css" : "text/plain");
  res.writeHead(404); res.end();
}).listen(0);
const port = srv.address().port, browser = await chromium.launch();
let total = 0, diffs = 0;
for (const [Wd, Hd, dpr] of [[720, 480, 2], [390, 500, 1]]) {
  const got = {};
  for (const ver of ["old", "new"]) {
    const page = await browser.newPage({ viewport: { width: Wd + 40, height: Hd + 40 }, deviceScaleFactor: dpr });
    const errs = []; page.on("pageerror", (e) => errs.push(String(e))); page.on("console", (m) => { if (m.type() === "error") errs.push(m.text()); });
    await page.goto(`http://127.0.0.1:${port}/${ver}-${Wd}x${Hd}.html`);
    await page.waitForFunction("!!window.__out", null, { timeout: 120000 }).catch(() => console.log(ver, "timeout", errs));
    got[ver] = await page.evaluate("window.__out");
    if (errs.length) console.log(ver, "errors:", errs.slice(0, 5));
    await page.close();
  }
  let d = 0;
  got.old.forEach((o, k) => { const n = got.new[k]; if (!n || n.key !== o.key || n.png !== o.png || n.info !== o.info) { d++; if (d < 10) console.log("DIFFERS", o.key, n && n.png === o.png, n && n.info === o.info); } });
  const byW = {}; for (const o of got.old) { const w = o.key.split(" ")[0]; byW[w] = byW[w] || [0, 0]; byW[w][o.png ? 0 : 1]++; }
  console.log(`${Wd}x${Hd}@${dpr}: ${got.old.length} (old) / ${got.new.length} (new); per world [drawn, refused]: ${JSON.stringify(byW)}; ${d} differ`);
  total += got.old.length; diffs += d + (got.old.length !== got.new.length);
}
console.log(`all: ${total} drawings per version, ${diffs} differ`);
await browser.close(); srv.close();
process.exit(diffs ? 1 : 0);
