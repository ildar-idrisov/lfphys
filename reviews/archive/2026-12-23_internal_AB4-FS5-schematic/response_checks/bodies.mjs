// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// P-FS5 headless check (the review's rfs5_bodies.mjs on the processing's benches_p.mjs): every bench drawn by the
// player's own schematic.js in Chromium, EN light and RU dark at 720 × 480, RU light and EN dark at 360 × 420: a
// screenshot each (into /out/shots), the drawing's problems (none expected, or the bench's `expect` count), the
// accessible list, and every body's bounding points inside the canvas.
// Run (Playwright's image; the repository at /lf, this folder at /t, a playwright package at /pw, the output at /out):
//   node /t/bodies.mjs [--help]
import { createServer } from "node:http";
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { extname } from "node:path";
if (process.argv.includes("--help")) { console.log("usage: node bodies.mjs (see the header)"); process.exit(0); }
const { chromium } = await import("/pw/node_modules/playwright/index.mjs");
const TYPES = { ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".json": "application/json", ".html": "text/html" };
const PAGE = (W, H) => `<!DOCTYPE html><html><head><meta charset="utf-8"><link rel="stylesheet" href="/viz/player/assets/chrome.css">
<style>#box{width:${W}px;height:${H}px;display:flex;flex-direction:column;background:var(--panel)}</style></head><body><div id="box"></div>
<script type="module">
import { setCatalogue } from "/viz/player/js/i18n.js";
import { compose, createSchematic, nodesOf } from "/viz/player/js/schematic.js";
import { BENCHES } from "/t/benches_p.mjs";
const q = new URLSearchParams(location.search), lang = q.get("lang"), id = q.get("bench");
if (q.get("theme") === "dark") document.documentElement.dataset.theme = "dark";
setCatalogue(lang, lang === "en" ? {} : await (await fetch("/viz/locales/ru.json")).json());
const B = BENCHES[id], L = compose(B.layout), sch = createSchematic({ title: "bench" });
document.getElementById("box").append(sch.el);
sch.setLayout(L, B.net || null); sch.setState(B.state);
await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
sch.redraw();
const info = sch.info();
window.__out = { problems: info.problems, list: [...document.querySelectorAll(".sch-currents li")].map((x) => x.textContent),
                 bodies: info.bodies, parts: info.parts.map((p) => ({ id: p.id, kind: p.kind, text: p.text, dirXY: p.dirXY || null, marks: p.marks || null })),
                 W: sch.canvas.clientWidth, H: sch.canvas.clientHeight };
</script></body></html>`;
const srv = createServer((req, res) => {
  const u = new URL(req.url, "http://x");
  let f = null;
  if (u.pathname === "/favicon.ico") { res.writeHead(204); return res.end(); }
  // the player's own catalogue request (i18n.js init, started by ui.js): the shared catalogue, as the server sends it
  if (u.pathname.startsWith("/static/locales/")) {
    const code = u.pathname.slice(16, -5), messages = code === "ru" ? JSON.parse(readFileSync("/lf/visualizations/locales/ru.json", "utf8")) : {};
    res.writeHead(200, { "content-type": "application/json" }); return res.end(JSON.stringify({ messages }));
  }
  if (u.pathname === "/page.html") { res.writeHead(200, { "content-type": "text/html" }); return res.end(PAGE(u.searchParams.get("w") || 720, u.searchParams.get("h") || 480)); }
  if (u.pathname.startsWith("/viz/")) f = "/lf/visualizations/" + u.pathname.slice(5);
  if (u.pathname.startsWith("/t/")) f = "/t/" + u.pathname.slice(3);
  if (!f || f.includes("..") || !existsSync(f)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { "content-type": TYPES[extname(f)] || "application/octet-stream" }); res.end(readFileSync(f));
}).listen(0);
const port = srv.address().port, browser = await chromium.launch(), out = {};
let bad = 0;
for (const id of Object.keys((await import("/t/benches_p.mjs")).BENCHES)) {
  for (const [lang, theme, W, H] of [["en", "light", 720, 480], ["ru", "dark", 720, 480], ["ru", "light", 360, 420], ["en", "dark", 360, 420]]) {
    const page = await browser.newPage({ viewport: { width: 760, height: 520 }, deviceScaleFactor: 2 });
    const errs = []; page.on("pageerror", (e) => errs.push(String(e))); page.on("response", (r) => { if (r.status() >= 400) errs.push(`${r.status()} ${r.url()}`); }); page.on("console", (m) => { if (m.type() === "error") errs.push(m.text()); });
    await page.goto(`http://127.0.0.1:${port}/page.html?bench=${id}&lang=${lang}&theme=${theme}&w=${W}&h=${H}`);
    await page.waitForFunction("!!window.__out", null, { timeout: 20000 }).catch(() => {});
    const o = await page.evaluate("window.__out || null");
    await page.locator("#box").screenshot({ path: `/out/shots/${id}_${lang}_${theme}_${W}.png` });
    // every body's bounding points inside the drawn canvas
    const outside = [];
    for (const [bid, g] of Object.entries((o && o.bodies) || {})) for (const [x, y] of g.ext || []) if (x < 0 || y < 0 || x > o.W || y > o.H) outside.push(`${bid} [${x.toFixed(0)}, ${y.toFixed(0)}]`);
    const want = (await import("/t/benches_p.mjs")).BENCHES[id].expect || 0, ok = o && !errs.length && o.problems.length === want;
    if (!ok) bad++;
    out[`${id} ${lang} ${theme} ${W}`] = { errs, problems: o && o.problems, outside, list: o && o.list, parts: o && o.parts };
    console.log(`${ok ? "ok  " : "FAIL"} ${id} ${lang}/${theme}/${W}: ${errs.length} errors, ${o ? o.problems.length : "?"} problems, ${outside.length} body points outside the canvas`);
    if (o) for (const pr of o.problems) console.log(`       ! ${pr}`);
    if (o) for (const li of o.list) console.log(`       · ${li}`);
    await page.close();
  }
}
writeFileSync("/out/bodies.json", JSON.stringify(out, null, 1));
await browser.close(); srv.close();
console.log(bad ? `${bad} FAILED` : "all drawn");
process.exit(bad ? 1 : 0);
