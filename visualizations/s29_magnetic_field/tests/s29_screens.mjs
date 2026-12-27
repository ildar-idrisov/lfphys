// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S29's screens in a browser (design lfphys/sources/explore_AB3_2026-12-25_design.md Part B; step W29), in the language of
// LFVIZ_LANG (en by default), at every viewport size given (1280x800 and 390x844 by default). Where a thing must stand and
// which way it must point follows from the run's readings and from this file's own rules (the cross product I × r, a wire's
// µ₀I/2πd, opposite poles attract), and is read from the pixels: a picture turned round, mirrored or with its poles changed
// fails here although its numbers are right.
//  - «Wire and needle» and Lab part 1: the needle's dark half points where its reading says and to the side that I × r gives,
//    over, under and across; the wire over the dial or hidden by it, its return lead on its side, each field's name at its
//    own arrow; the wire seen along itself shows ⊗ or ⊙ by the current's sign, the field's circle at its distance turns with
//    it and the field's arrow at the needle points the same way, the needle's halves, letters and sides of the world as they
//    look from there;
//  - «Field pictures»: the wire's section, the little compasses' dark halves round it with the Earth's field and without it,
//    the filings along the field and of their length, the lines where they were computed, the probe's words, B and angle
//    against the wire's formula, «inside the wire» at its middle;
//  - «Magnets»: the N ends dark, each letter on its own half, the arrows of the lines leave the N ends, the compasses in front of the ends, the forces' arrows
//    towards one another when the magnets pull and apart when they push; one bar when the second is taken away; the cross
//    50 mm beyond the end and the probe on it;
//  - «Coil» and Lab part 4: the sections' signs, large and small, the lines' arrows and the field's arrow turn with the
//    current, the arrow's length is B on its scale, the dot on the curve is the reading on the axis's own numbers, the lines
//    «a long coil» and «its end»; the probe turned as it is held, the way it feels, the display with its reading;
//  - «Electromagnet»: the dot on the graph is the reading on the axes' own numbers, the lines' colours are the legend's, the
//    carried-on part thin, the yoke's weight at its number and decides what is said, the coil's marks turn with the current;
//  - Lab parts 2, 3, 5: the balance's display, the gap, the force's arrow at its magnet, the jump (no gap, no force and no
//    number of it after it, the block and the ballast with the magnet, the words), the Hall probe where the axis says, the
//    iron bar's end, the bar and the cylinder, the turns; every part's plot has the fits that the part names;
//  - Watch: no caption covers a label, the needle on the caption's side of the meridian, the yoke falls at its captions, the
//    stand and the paper with it, the graph and the words of the stage;
//  - no text of a picture or of a bench lies on another one or leaves its canvas, at every point visited;
//  - every tick of the overlays takes its own thing away;
//  - every screen and every part computed live (LIVE=1, wide window only);
//  - on a phone: the readouts under the view; every screen: no horizontal scroll, no page error; screenshots.
// Run against a PRIVATE server (never the shared one on 8479) with S29's recordings and atlases built by the code under
// test, with this file and tests/browser/lfi18n.mjs copied beside it:
//   sh -c "cp /t/lfi18n.mjs /v/s29_magnetic_field/tests/s29_screens.mjs /pw/ && node /pw/s29_screens.mjs 8735 [sizes] [screens]"
// LAB_PARTS=0,2: only these parts of the lab. VIEW_JS=<file>: that file is served as the world's view.js (a broken drawing must fail here: the mutants).
// Prints one JSON line per check and "all passed" or the number failed (exit code 1).
import { chromium } from "playwright";
import { mkdirSync, readFileSync } from "node:fs";
import { LANG, inLang, loadI18n } from "./lfi18n.mjs";

const port = process.argv[2] || "8735";
const SIZES = (process.argv[3] || "1280x800,390x844").split(",").map((s) => s.split("x").map(Number));
const ONLY = process.argv[4] ? process.argv[4].split(",") : null;
const WORLD = "s29_magnetic_field", base = `http://127.0.0.1:${port}`, SHOTS = process.env.SHOTS || "/pw/shots";
const VIEW = process.env.VIEW_JS ? readFileSync(process.env.VIEW_JS, "utf8") : null;
mkdirSync(SHOTS, { recursive: true });
let failed = 0;
const check = (name, ok, info = {}) => { if (!ok) failed++; console.log(JSON.stringify({ check: `${LANG} ${name}`, ok: !!ok, ...(ok ? {} : info) })); };
const settle = (page, ms = 120) => page.evaluate((m) => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, m)))), ms);
const { t: tr, fmt } = await loadI18n(base);
const viz = await (await fetch(`${base}/api/viz/${WORLD}`)).json();
const screen = (id) => viz.screens.find((s) => s.id === id);
const want = (id) => !ONLY || ONLY.includes(id);
const DEG = Math.PI / 180, MU2PI = 2e-7, H = 16.65e-6;
const near = (a, b, tol) => typeof a === "number" && typeof b === "number" && Math.abs(a - b) <= tol;
const number = (x) => { const m = /[−-]?[\d.,\u00a0\u202f]*\d/.exec(String(x)); if (!m) return null; const s = m[0].replace(/[\u00a0\u202f]/g, "").replace("−", "-"); return Number(LANG === "ru" ? s.replace(",", ".") : s.replace(/,/g, "")); };

// --- the page -----------------------------------------------------------------------------------------------------------
const br = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
const OWN = ".dm-screen:not([hidden]) .s29-canvas", SCH = ".dm-screen:not([hidden]) .s29-sch canvas";
async function open(W, Hh, id) {
  const ctx = await br.newContext({ viewport: { width: W, height: Hh } }), page = await ctx.newPage(), errs = [];
  // every text of a canvas's last drawing, `__words`: {s, its ink's box in CSS px, its colour}; a drawing begins with the plain transform.
  // What the teslameter's display (the only text 26 px high) is drawn to say: `__display` of its canvas
  await page.addInitScript(() => {
    const C = CanvasRenderingContext2D.prototype, fill = C.fillText, set = C.setTransform;
    C.setTransform = function (a, b, c, d, e, f) { if (a > 0 && a === d && !b && !c && !e && !f) this.canvas.__words = []; return set.apply(this, arguments); };
    C.fillText = function (s, x, y, ...z) {
      if (/\b26px/.test(this.font)) this.canvas.__display = s;
      const m = this.getTransform(), k = this.canvas.width / (this.canvas.clientWidth || this.canvas.width), w = this.measureText(s), u = (m.a * x + m.c * y + m.e) / k, v = (m.b * x + m.d * y + m.f) / k, q = m.a / k;
      (this.canvas.__words = this.canvas.__words || []).push({ s: String(s), x0: u - q * w.actualBoundingBoxLeft, x1: u + q * w.actualBoundingBoxRight, y0: v - q * w.actualBoundingBoxAscent, y1: v + q * w.actualBoundingBoxDescent, c: String(this.fillStyle) });
      return fill.call(this, s, x, y, ...z);
    };
  });
  if (VIEW) await page.route((u) => u.pathname.includes(WORLD) && u.pathname.endsWith("view.js"), (r) => r.fulfill({ contentType: "text/javascript", body: VIEW }));
  page.on("pageerror", (e) => errs.push(e.message.slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errs.push("console: " + m.text().slice(0, 200)); });
  await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=${id}`));
  await page.waitForFunction((sc) => { const e = document.querySelector(`.dm-screen[data-screen="${sc}"]`); return e && !e.hidden; }, id, { timeout: 60000 });
  return { ctx, page, errs };
}
const snap = (page) => page.evaluate(([own, sch]) => {
  const box = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return b.width && b.height ? { l: b.left, t: b.top, r: b.right, b: b.bottom } : null; };
  const S = document.querySelector(".dm-screen:not([hidden])"), c = S.querySelector(".s29-canvas"), q = document.querySelector(sch), cap = S.querySelector(".dm-caption"), note = S.querySelector(".s29-note"), warn = S.querySelector(".s29-sch .sch-warn, .s29-sch [role=alert]");
  return { L: c && c.__layout ? JSON.parse(JSON.stringify(c.__layout)) : null, sch: q && q.__schematic ? JSON.parse(JSON.stringify(q.__schematic)) : null, own: box(c), schBox: box(q),
    words: [c, q].map((e) => (e && e.clientWidth && e.__words ? e.__words.map((w) => ({ ...w })) : [])), sizes: [c, q].map((e) => (e ? [e.clientWidth, e.clientHeight] : [0, 0])),
    caption: cap && !cap.hidden ? box(cap) : null, note: note ? note.textContent : "", noteBox: note && note.textContent ? box(note) : null, warn: warn && !warn.hidden ? warn.textContent : "",
    stage: box(S.querySelector(".dm-stage")), readouts: box(S.querySelector(".dm-stage > .dm-readouts")), W: innerWidth, sw: document.documentElement.scrollWidth };
}, [OWN, SCH]);
const hit = (a, b) => !!(a && b && a.l < b.r - 0.5 && b.l < a.r - 0.5 && a.t < b.b - 0.5 && b.t < a.b - 0.5);
async function close({ ctx, page, errs }, tag, W) {
  const s = await snap(page);
  check(`${tag}: no horizontal scroll`, s.sw <= s.W, { scrollWidth: s.sw, width: s.W });
  if (W < 1000) check(`${tag} (phone): the readouts lie under the view, not over it`, !s.readouts || (!hit(s.readouts, s.own) && !hit(s.readouts, s.schBox)), { s });
  check(`${tag}: no page error`, errs.length === 0, { errs: errs.slice(0, 3) });
  await ctx.close();
}
const scrub = async (page, i) => { await page.evaluate((v) => { const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); s.value = v; s.dispatchEvent(new Event("input")); }, i); await settle(page, 70); };
const pick = async (page, ctl, v) => {
  const id = ctl.param || ctl.id, at = `.dm-screen:not([hidden]) .dm-ctl[data-param="${id}"]`, i = ctl.values.indexOf(v);
  const seg = page.locator(`${at} .dm-ctl-seg button[data-value='${JSON.stringify(v)}']`), det = page.locator(`${at} .dm-detent`);
  if (await seg.count()) await seg.evaluate((e) => e.click());
  else if (await det.count()) await det.nth(i).evaluate((e) => e.click());
  else await page.locator(`${at} select`).selectOption({ index: i });
};
// (a choice of the world's is named after its parameter: set_wire sets «wire»)
const ctl = (list, id) => list.find((c) => [id, `set_${id}`].includes(c.param || c.id));
// a point of an Explore screen or of a Lab part: {meas: every frame's readings, bench}
async function point(page, at, controls, vals) {
  await page.waitForFunction(`${at}`, null, { timeout: 120000 });
  for (const [k, v] of Object.entries(vals)) { await pick(page, ctl(controls, k), v); await settle(page, 30); }
  const all = Object.entries(vals).map(([k, v]) => `${at}.values[${JSON.stringify(ctl(controls, k).param || ctl(controls, k).id)}] === ${JSON.stringify(v)}`).join(" && ") || "true";
  await page.waitForFunction(`${at} && ${at}.W && ${all}`, null, { timeout: 120000 });
  await settle(page, 200);
  return page.evaluate(`({ meas: ${at}.W.frames.map((f) => f.meta.meas), bench: ${at}.W.header.bench })`);
}
const explored = (id) => `(((window.__lfExplore || {})[${JSON.stringify(id)}] || { point: () => null }).point())`;
const LABPT = "((window.__lfLab && window.__lfLab.step().cur) ? window.__lfLab.step().cur.pt : null)";
const shot = (page, name, W, Hh) => page.screenshot({ path: `${SHOTS}/s29_${name}_${LANG}_${W}x${Hh}.png`, fullPage: W < 1000 });

// --- the pixels -----------------------------------------------------------------------------------------------------------
// the 3 × 3 pixels about every point (CSS px of the canvas) as their mean [red, green, blue]
const spots = (page, sel, pts) => page.evaluate(([sel, pts]) => {
  const c = document.querySelector(sel), k = c.width / c.clientWidth, im = c.getContext("2d").getImageData(0, 0, c.width, c.height);
  return pts.map(([x, y]) => { const a = Math.round(k * x), b = Math.round(k * y), o = [0, 0, 0]; for (let v = -1; v <= 1; v++) for (let u = -1; u <= 1; u++) { const j = 4 * (Math.max(0, Math.min(c.height - 1, b + v)) * c.width + Math.max(0, Math.min(c.width - 1, a + u))); for (let q = 0; q < 3; q++) o[q] += im.data[j + q] / 9; } return o; });
}, [sel, pts]);
// single pixels of a box: [[x, y, red, green, blue], …] (CSS px, every device pixel)
const boxOf = (page, sel, x0, y0, x1, y1) => page.evaluate(([sel, x0, y0, x1, y1]) => {
  const c = document.querySelector(sel), k = c.width / c.clientWidth, X = Math.max(0, Math.round(k * x0)), Y = Math.max(0, Math.round(k * y0)), w = Math.max(1, Math.round(k * (x1 - x0))), h = Math.max(1, Math.round(k * (y1 - y0)));
  const d = c.getContext("2d").getImageData(X, Y, w, h).data, out = [];
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const q = 4 * (j * w + i); out.push([(X + i) / k, (Y + j) / k, d[q], d[q + 1], d[q + 2]]); }
  return out;
}, [sel, x0, y0, x1, y1]);
// where on the needle's scale (centre c, between the needle's tip at r0 and the scale at r1, px) the pivot's band is drawn: the angles (degrees from north,
// clockwise, in quarters) with a pixel of its hue: #e8a33d over any grey has green − blue = 0.6 of red − blue; the brass of the wire has it too
const bandAngles = (page, c, r0, r1) => page.evaluate(([sel, c, r0, r1]) => {
  const e = document.querySelector(sel), k = e.width / e.clientWidth, d = e.getContext("2d").getImageData(0, 0, e.width, e.height).data, out = [];
  for (let n = -720; n < 720; n++) {
    const a = (n / 4) * (Math.PI / 180), hit = [0.35, 0.5, 0.65].some((f) => {
      const r = r0 + f * (r1 - r0), q = 4 * (Math.floor(k * (c[1] - r * Math.cos(a))) * e.width + Math.floor(k * (c[0] + r * Math.sin(a)))), u = d[q] - d[q + 2], v = d[q + 1] - d[q + 2];
      return u > 25 && v > 0.45 * u && v < 0.75 * u;
    });
    if (hit) out.push(n / 4);
  }
  return out;
}, [SCH, c, r0, r1]);
const lum = (p) => (p[0] + p[1] + p[2]) / 3, mean = (v) => v.reduce((a, b) => a + b, 0) / v.length;
const violet = (p) => p[0] - p[1] > 25 && p[2] - p[1] > 60, blue = (p) => p[2] - p[0] > 70, orange = (p) => p[0] - p[2] > 90 && p[0] - p[1] > 60, green = (p) => p[1] - p[0] > 40 && p[1] - p[2] > 20;
// the way a triangular head at `p` points along ±u (both screen): 1, −1, or 0. The head's back is wide, its tip narrow, so the
// pixels of its colour lie on the side it comes from
async function pointing(page, sel, p, u, of, reach = 8) {
  const v = (await boxOf(page, sel, p[0] - reach - 2, p[1] - reach - 2, p[0] + reach + 2, p[1] + reach + 2)).filter((q) => of(q.slice(2)));
  if (v.length < 6) return 0;
  // the width across u, before and behind the middle of the coloured pixels along u
  const a = v.map((q) => [(q[0] - p[0]) * u[0] + (q[1] - p[1]) * u[1], Math.abs(-(q[0] - p[0]) * u[1] + (q[1] - p[1]) * u[0])]), wide = a.filter((q) => q[1] > 1.7 && q[1] < 4.3 && Math.abs(q[0]) < reach);
  if (wide.length < 4) return 0;
  const back = mean(wide.map((q) => q[0])), tip = mean(a.filter((q) => q[1] < 4.3 && Math.abs(q[0]) < reach).map((q) => q[0]));
  return Math.abs(back - tip) < 0.05 ? 0 : back < tip ? 1 : -1;
}
// ⊗ or ⊙ at (x, y), radius r: 1 for ⊗ (away from the viewer), −1 for ⊙, 0 for neither: ⊗ is dark on the diagonals, ⊙ in the middle only
async function crossOrDot(page, sel, x, y, r) {
  const q = 0.42 * r, v = await spots(page, sel, [[x, y], [x - q, y - q], [x + q, y + q], [x - q, y + q], [x + q, y - q], [x, y - 0.62 * r], [x + 0.62 * r, y]]), d = v.map(lum), bare = Math.max(d[5], d[6]);
  const diag = mean(d.slice(1, 5));
  return d[0] < bare - 12 ? (diag < bare - 12 ? 1 : -1) : 0;
}
// the schematic's mark of a winding's current at (x, y), a blue ring with a cross (1: into the picture) or a dot (−1): between the
// middle and the ring a cross is bluer on the diagonals than across and upright, a dot is the same all round
async function mark(page, x, y) {
  const all = await boxOf(page, SCH, x - 12, y - 12, x + 12, y + 12), of = (p) => Math.max(0, p[4] - p[2]), v = all.filter((p) => of(p) > 45); if (v.length < 8) return 0;
  const sum = v.reduce((a, p) => a + of(p), 0), cx = v.reduce((a, p) => a + of(p) * p[0], 0) / sum, cy = v.reduce((a, p) => a + of(p) * p[1], 0) / sum, xs = v.map((p) => p[0]), r = (Math.max(...xs) - Math.min(...xs)) / 2 - 0.4;
  const step = Math.min(...all.filter((p) => p[0] > all[0][0]).map((p) => p[0] - all[0][0])), at = new Map(all.map((p) => [`${Math.round((p[0] - all[0][0]) / step)},${Math.round((p[1] - all[0][1]) / step)}`, of(p)]));
  const blueAt = (a) => {  // between the pixels
    const u = (cx + 0.62 * r * Math.cos(a) - all[0][0]) / step, w = (cy + 0.62 * r * Math.sin(a) - all[0][1]) / step, i = Math.floor(u), j = Math.floor(w), [p, q] = [u - i, w - j], g = (m, n) => at.get(`${m},${n}`) || 0;
    return (1 - q) * ((1 - p) * g(i, j) + p * g(i + 1, j)) + q * ((1 - p) * g(i, j + 1) + p * g(i + 1, j + 1));
  };
  const [diagonal, upright] = [45, 0].map((a) => mean([0, 90, 180, 270].map((b) => blueAt((a + b) * DEG))));
  return diagonal > upright + 35 ? 1 : v.some((p) => Math.hypot(p[0] - cx, p[1] - cy) < 1.2) ? -1 : 0;
}
// the labels out of the canvas, and those that lie on one another
const outside = (s, tag) => {
  if (!s.L || !s.L.labels) return [`${tag}: no layout`];
  const a = s.L.labels, bad = a.filter((b) => b.x < -1 || b.y < -2 || b.x + b.w > s.L.w + 1 || b.y + b.h > s.L.h + 2).map((b) => `${tag}: ${b.text} is outside`);
  for (let i = 0; i < a.length; i++) for (let j = 0; j < i; j++) {
    const w = Math.min(a[i].x + a[i].w, a[j].x + a[j].w) - Math.max(a[i].x, a[j].x), h = Math.min(a[i].y + a[i].h, a[j].y + a[j].h) - Math.max(a[i].y, a[j].y);
    if (w > 2 && h > 3) bad.push(`${tag}: ${a[j].text} under ${a[i].text}`);
  }
  if (s.warn) bad.push(`${tag}: ${s.warn}`);
  return bad;
};
// the texts of the world's canvas (0) and of the schematic (1): as one string, one of them, their middles; those that lie on another one or
// beyond their canvas (`skip`: a text that may lie under another one)
const say = (s, k = 0) => s.words[k].map((w) => w.s).join(" "), find = (s, text, k = 0) => s.words[k].find((w) => w.s === text), midX = (w) => (w.x0 + w.x1) / 2, midY = (w) => (w.y0 + w.y1) / 2;
const overprint = (s, tag, k = 1, skip = () => false) => {
  const a = s.words[k].filter((w) => w.s.trim() && !skip(w)), [W, Hh] = s.sizes[k], bad = a.filter((w) => w.x0 < -1.5 || w.y0 < -1.5 || w.x1 > W + 1.5 || w.y1 > Hh + 1.5).map((w) => `${tag}: «${w.s}» leaves its canvas`);
  for (let i = 0; i < a.length; i++) for (let j = 0; j < i; j++) {
    const w = Math.min(a[i].x1, a[j].x1) - Math.max(a[i].x0, a[j].x0), h = Math.min(a[i].y1, a[j].y1) - Math.max(a[i].y0, a[j].y0);
    if (w > 1.5 && h > 1.5 && !(a[i].s === a[j].s && near(a[i].x0, a[j].x0, 0.1) && near(a[i].y0, a[j].y0, 0.1))) bad.push(`${tag}: «${a[j].s}» and «${a[i].s}» lie on one another`);  // (the same letter at the same place: two bars, one on the other)
  }
  return bad;
};
// of the points (CSS px) the share with a pixel of the hue (a test of r, g, b in words) not farther than `reach` px
const HUE = { blue: "b - r > 70", green: "g - r > 40 && g - b > 20", orange: "r - b > 90 && r - g > 60", red: "r - g > 55 && r - b > 55 && Math.abs(g - b) < 25", violet: "r - g > 25 && b - g > 60", dark: "(r + g + b) / 3 < 120 && b - r < 40", brass: "r - b > 25 && g - b > 0.3 * (r - b) && g - b < 0.8 * (r - b)", probe: "b - r > 45 && g - r > 20", copper: "r - b > 80 && r - g > 40" };
const seen = (page, sel, pts, hue, reach = 1) => (pts.length ? page.evaluate(([sel, pts, test, reach]) => {
  const c = document.querySelector(sel), k = c.width / c.clientWidth, im = c.getContext("2d").getImageData(0, 0, c.width, c.height), is = new Function("r", "g", "b", `return ${test};`), R = Math.round(reach * k); let n = 0;
  for (const [x, y] of pts) { const a = Math.round(k * x), b = Math.round(k * y); let ok = false; for (let v = -R; v <= R && !ok; v++) for (let u = -R; u <= R && !ok; u++) { const X = a + u, Y = b + v; if (X < 0 || Y < 0 || X >= c.width || Y >= c.height) continue; const j = 4 * (Y * c.width + X); ok = is(im.data[j], im.data[j + 1], im.data[j + 2]); } if (ok) n++; }
  return n / pts.length;
}, [sel, pts, HUE[hue], reach]) : 1);
const rgb = (c) => { const m = /^#(..)(..)(..)$/.exec(c); return m ? m.slice(1).map((h) => parseInt(h, 16)) : (c.match(/[\d.]+/g) || []).slice(0, 3).map(Number); };
// the middles of the pieces of the computed lines, on the canvas
const linesOf = async (page, at, M) => {
  const d = await page.evaluate(`(() => { const m = ${at}.W.viewMsgs.findLast((m) => (m.meta || m).what === "lines"), b = m.blobs || m; return { xy: Array.from(b.xy), first: Array.from(b.first) }; })()`), out = [];
  for (let i = 0; i + 1 < d.first.length; i++) for (let k = d.first[i] + 1; k < d.first[i + 1]; k++) out.push([M.X(0.5e-5 * (d.xy[2 * k] + d.xy[2 * k - 2])), M.Y(0.5e-5 * (d.xy[2 * k + 1] + d.xy[2 * k - 1]))]);
  return out;
};
const part = (s, id) => (s.sch ? s.sch.parts.find((p) => p.id === id) : null);

// --- the needle -----------------------------------------------------------------------------------------------------------
// the wire's field at the needle's middle, I × r: r from the wire to the needle; east, north, up
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const wireField = (way, I) => cross(way === "across" ? [I, 0, 0] : [0, I, 0], [0, 0, way === "under" ? 1 : -1]);
const turn = (a) => a - 360 * Math.round(a / 360);  // degrees, −180 … 180
// the side view, the names at the arrows and the wire over the dial or under it: what stands in `b` (the bench's sizes, its set-up) and in `m`
async function sideView(page, s, m, b, phone) {
  const bad = [], S = s.L.side, across = b.way === "across", under = b.way === "under", into = Math.sign(b.I || 0), all = say(s), a = m.phi * DEG;
  if (!all.includes(tr(across ? "seen from the west, along the wire" : "seen from the south, along the wire"))) bad.push(`the side view is called «${all.slice(0, 60)}»`);
  const [l, q] = (across ? ["the north", "the south"] : ["the west", "the east"]).map((w) => find(s, tr(w))); if (!l || !q || !(midX(l) < S.x && midX(q) > S.x)) bad.push(`its sides: ${across ? "north, south" : "west, east"} are not left and right`);
  const d = find(s, tr("{d} cm", { d: fmt(100 * b.d, "~g") })); if (!d || !(midY(d) > Math.min(S.y, S.wire[1]) && midY(d) < Math.max(S.y, S.wire[1]))) bad.push(`the distance ${100 * b.d} cm is not written between the wire and the needle`);
  if (!near(Math.abs(S.wire[1] - S.y), S.k * b.d, 0.6)) bad.push(`the wire is drawn ${Math.abs(S.wire[1] - S.y) / S.k} m from the needle`);
  // the needle's north half as it looks from there: to the right is the east (from the south) or the direction 182° (from the west, along a wire that runs to 92°)
  const to = 0.5 * b.L * S.k * (across ? -Math.cos(a - 2 * DEG) : Math.sin(a)); if (!near(S.tip - S.x, to, 1)) bad.push(`its north half reaches ${S.tip - S.x} px for ${to.toFixed(1)}`);
  if (Math.abs(to) > 52) { const v = (await spots(page, OWN, [[S.x + 0.86 * to, S.y], [S.x - 0.86 * to, S.y]])).map(lum); if (!(v[0] < v[1] - 50)) bad.push(`its halves are ${v.map(Math.round)} (north, south)`); }
  if (Math.abs(to) > 16) { const [n, z] = ["N", "S"].map((c) => find(s, c)); if (!n || !z || !near(midX(n), S.x + to, 4) || !near(midX(z), S.x - to, 4)) bad.push(`its letters stand at ${n && midX(n) - S.x} and ${z && midX(z) - S.x} for ${to.toFixed(1)}`); }
  if (into) {  // the field line through the needle's middle: round the wire, as far from it as the needle (its dashes)
    const ring = (f) => Array.from({ length: 90 }, (_, i) => [S.wire[0] + f * S.k * b.d * Math.cos(4 * i * DEG), S.wire[1] + f * S.k * b.d * Math.sin(4 * i * DEG)]).filter((p) => p[0] > 4 && p[0] < s.L.w - 4 && p[1] > (phone ? 50 : 24) && p[1] < s.L.h - 52 && Math.abs(p[1] - S.y) > 14 && Math.abs(p[0] - S.x) > 12);
    const [on, off] = [await seen(page, OWN, ring(1), "blue", 0.5), await seen(page, OWN, ring(0.88), "blue", 0.5)]; if (ring(1).length > 8 && !(on > 0.4 && off < 0.15)) bad.push(`the circle at ${100 * b.d} cm is seen at ${on.toFixed(2)} of its places, inside it at ${off.toFixed(2)}`);
    if (!all.includes(tr("B: only its direction"))) bad.push("that the side view's B shows no size is not said");
    const B = find(s, "B"), F = wireField(b.way, b.I), right = across ? -F[1] : F[0]; if (!B || Math.sign(midX(B) - S.x) !== Math.sign(right)) bad.push(`the letter B stands on the other side`);
  }
  // the return lead: on the east of the wire 1 cm beside it, or 5.5 cm under the needle, in both views; under the wire it is hidden in the view from above: said
  const W2 = part(s, "W2"), Wd = part(s, "W");
  if (b.way === "beside" && !(s.L.lead && near(s.L.lead[0] - S.wire[0], 0.01 * S.k, 1) && near(s.L.lead[1], S.wire[1], 1) && W2 && near((W2.xy[0] - Wd.xy[0]) / s.sch.pxPerM, 0.01, 4e-4))) bad.push(`the return lead beside the wire: ${s.L.lead}, from above ${W2 && W2.xy}`);
  if (b.way === "lead_under" && !(s.L.lead && near(s.L.lead[0], S.wire[0], 1) && near(s.L.lead[1] - S.y, 0.055 * S.k, 1) && !W2 && s.note.includes(tr("The return lead is hidden under the wire: it runs {d} cm under the needle.", { d: fmt(5.5, "~g") })))) bad.push(`the return lead under the needle: ${s.L.lead}, «${s.note}»`);
  // from above: every field's name is nearer to its own arrow than to the other one, with its size where there is room
  const N = part(s, "Nd"), len = (p) => (across && !b.watch ? (600 * (b.L / 2 + 0.01)) / 0.035 : 1200) * Math.hypot(...p.v) * s.sch.pxPerM, far = (w, p) => { const u = Math.max(0, Math.min(len(p), (midX(w) - p.xy[0]) * p.dirXY[0] + (midY(w) - p.xy[1]) * p.dirXY[1])); return Math.hypot(midX(w) - p.xy[0] - u * p.dirXY[0], midY(w) - p.xy[1] - u * p.dirXY[1]); };
  const lead = ["beside", "lead_under"].includes(b.way), names = [[part(s, "Bw"), tr(lead && !phone ? "wire and lead" : "wire")], [part(s, "Be"), tr("Earth")]].map(([p, name]) => [p, s.words[1].find((w) => w.s === name || w.s.startsWith(`${name} = `)), name]);
  for (const [i, [p, w, name]] of names.entries()) {
    if (!p || !p.v) { if (i || into) bad.push(`no arrow of «${name}»`); continue; }
    if (!w) { bad.push(`the arrow has no name «${name}»`); continue; }
    const o = names[1 - i][0]; if (o && o.v && o.dirXY && p.dirXY && !(far(w, p) < far(w, o))) bad.push(`«${w.s}» stands at the other field's arrow`);
    const v = number(w.s.split("=")[1] || ""); if (v !== null && !near(v, 1e6 * Math.hypot(...p.v), 0.006 * v)) bad.push(`«${w.s}» for ${1e6 * Math.hypot(...p.v)} µT`);
    const size = i ? true : across ? Math.abs(p.v[1]) < 4e-5 : !lead && Math.abs(p.v[0]) * 0.035 > 2.4e-5 * (b.L / 2 + 0.01); if (!phone && size && v === null) bad.push(`«${w.s}» has no size`);
    if (across && typeof m.rest === "number") for (const q of ["N", "S"]) { const z = find(s, q, 1); if (!z || far(z, p) < 5) bad.push(`the arrow «${name}» strikes the needle's letter ${q} (${z && far(z, p).toFixed(1)} px)`); }
  }
  // the wire over the dial is seen on it (its two edges), under it the dial hides it
  const R = (b.L / 2 + 0.01) * s.sch.pxPerM, u = across ? [1, 0.035] : [0, -1], n = [-u[1], u[0]], half = 0.5 * b.wire_d * s.sch.pxPerM, clear = [];
  for (const f of [-0.92, -0.86, -0.8, -0.74, 0.74, 0.8, 0.86, 0.92]) { const dir = Math.atan2(f * u[0], -f * u[1]) / DEG; if (Math.abs(turn(dir - m.phi)) < 28 || Math.abs(turn(dir - m.phi - 180)) < 28) continue; for (const e of [-1, 1]) clear.push([N.xy[0] + f * R * u[0] + e * half * n[0], N.xy[1] + f * R * u[1] + e * half * n[1]]); }
  const brass = await seen(page, SCH, clear, "brass", 1.2); if (clear.length > 3 && (under ? brass > 0.3 : brass < 0.7)) bad.push(`the wire ${under ? "under" : "over"} the needle is seen on the dial at ${(100 * brass).toFixed(0)} % of its places`);
  if (across && !phone) for (const e of [-1, 1]) {  // it lies 2° off the west-east line, its eastern end to the south
    const x = N.xy[0] + e * 1.45 * R, c = (await boxOf(page, SCH, x - 1, N.xy[1] - 24, x + 1, N.xy[1] + 24)).filter((p) => p[2] - p[4] > 60 && p[3] - p[4] > 0.3 * (p[2] - p[4]) && p[3] - p[4] < 0.8 * (p[2] - p[4])), v = c.map((p) => p[1]), y = c.length ? (Math.min(...v) + Math.max(...v)) / 2 - N.xy[1] : NaN;  // (between its two edges)
   
    if (!near(y, e * 0.035 * 1.45 * R, 2)) bad.push(`the wire's ${e > 0 ? "eastern" : "western"} end lies ${y.toFixed(1)} px to the south`);
  }
  return bad;
}
const swings = (w) => w.s === "N" || w.s === "S";  // the needle's letters pass over the arrows' names while it swings
// the marks of the needle's scale on a quarter with nothing on it: one for every step
async function marks(page, s, b) {
  const N = part(s, "Nd"), R = (b.L / 2 + 0.01) * s.sch.pxPerM, a = Array.from({ length: 121 }, (_, i) => 15 + 0.5 * i), at = await spots(page, SCH, a.map((d) => [N.xy[0] + (R - 2.6) * Math.sin(d * DEG), N.xy[1] - (R - 2.6) * Math.cos(d * DEG)])), v = at.map(lum), top = Math.max(...v);
  let n = 0; for (let i = 1; i + 1 < v.length; i++) if (v[i] < top - 12 && v[i] <= v[i - 1] && v[i] < v[i + 1]) n++;
  return R * b.step * DEG < 4 || near(n, 60 / b.step, 2) ? [] : [`${n} marks of the scale over 60° for a step of ${b.step}°`];
}
async function needle(page, s, m, b, dark = false) {
  const bad = [], N = part(s, "Nd"), half = 0.5 * b.L * s.sch.pxPerM, a = m.phi * DEG, u = [Math.sin(a), -Math.cos(a)];
  if (!near(N.phi, a, 0.02)) bad.push(`drawn at ${N.phi / DEG}°, read ${m.phi}°`);
  const at = (f) => [N.xy[0] + f * half * u[0], N.xy[1] + f * half * u[1]], fs = [0.3, 0.4, 0.5, 0.6], [p, q] = [fs, fs.map((f) => -f)].map((v) => v.map(at));
  // (a wire across the needle: both fields' arrows lie along the needle at rest; its halves are looked at beside them)
  if (b.way === "across") [p, q].forEach((v, k) => v.forEach((z, j) => { const e = (j % 2 ? 1 : -1) * 0.32 * Math.max(0.007, 0.1 * b.L) * (1 - fs[j]) * s.sch.pxPerM; z[0] -= e * u[1]; z[1] += e * u[0]; }));
  const v = await spots(page, SCH, [...p, ...q]), l = v.map(lum), gap = mean(l.slice(4)) - mean(l.slice(0, 4));
  if (!(gap > (b.way === "across" ? 25 : 40))) bad.push(`the half towards ${m.phi}° is not the dark one (${gap.toFixed(0)})`);
  if (Math.abs(turn(m.phi)) > 20 && Math.abs(Math.abs(turn(m.phi)) - 90) > 20) {  // its north half reaches as far as the needle is long (clear of the wire and of the arrows)
    const beside = (d) => [N.xy[0] + 0.84 * half * Math.sin(a + d * DEG), N.xy[1] - 0.84 * half * Math.cos(a + d * DEG)], [tip, ...bare] = (await spots(page, SCH, [beside(0), beside(13), beside(-13)])).map(lum);
    if (!(tip < Math.max(...bare) - 25)) bad.push(`the needle does not reach 0.84 of its ${1000 * b.L} mm at ${m.phi}° (${tip.toFixed(0)} beside ${bare.map(Math.round)})`);
  }
  if ("hold_lo" in m) {  // where the pivot can hold it: on the scale once the needle rests, not before
    const rests = typeof m.hold_lo === "number", mid = (m.hold_lo + m.hold_hi) / 2, wide = (m.hold_hi - m.hold_lo) / 2, r1 = (b.L / 2 + 0.01) * s.sch.pxPerM, wire = b.way === "across" ? 90 : 0;
    const hue = await bandAngles(page, N.xy, Math.min(half, r1 - 5), r1), off = (v) => Math.abs(turn(v - mid));
    const other = hue.filter((v) => Math.min(...[wire, wire + 180].map((w) => Math.abs(turn(v - w)))) > 9 && !(rests && off(v) < wide + 1.5)  // not the wire's own brass, nor the return lead's 1 cm to its east
      && !(b.way === "beside" && r1 * Math.sin(v * DEG) > 0.0055 * s.sch.pxPerM && Math.min(half, r1 - 5) * Math.sin(v * DEG) < 0.0145 * s.sch.pxPerM));
    if (other.length) bad.push(`the pivot's band is drawn at ${other[0]}°, ${rests ? `read ${m.hold_lo} to ${m.hold_hi}°` : "with the needle not at rest yet"}`);
    // (with the wire across the meridian the band lies along the meridian, under the two fields' arrows: a band less than 3 px wide cannot be seen there)
    if (rests && !(b.way === "across" && 2 * wide * DEG * r1 < 3) && !hue.some((v) => off(v) < Math.max(0.5, 0.25 * wide))) bad.push(`the pivot's band is not drawn at ${mid.toFixed(1)}° with the needle at rest (its hue at ${hue.join(" ") || "no angle"})`);
  }
  // the current's arrow beside the wire seen from above: over (not under) everything, the way the current runs, with its head in front
  const W = part(s, "W"), way = b.way === "across" ? [1, 0.035] : [0, -1], cur = Math.sign(b.I || 0);
  if (cur) {
    const f = [way[0] * cur, way[1] * cur], x = W.arrowXY, v = (await boxOf(page, SCH, x[0] - 15, x[1] - 15, x[0] + 15, x[1] + 15)).filter((q) => dark ? q[4] - q[2] > 60 : blue(q.slice(2)));
    const c = v.map((q) => [(q[0] - x[0]) * f[0] + (q[1] - x[1]) * f[1], Math.abs(-(q[0] - x[0]) * f[1] + (q[1] - x[1]) * f[0])]), tipped = c.filter((q) => q[1] > 2 && q[1] < 6);
    if (v.length < 30 || tipped.length < 4) bad.push(`the current's arrow beside the wire is not seen (${v.length} pixels)`);
    else if (!(mean(tipped.map((q) => q[0])) > mean(c.map((q) => q[0])))) bad.push(`the current ${b.I} A, the arrow beside the wire points the other way`);
    const R = (b.L / 2 + 0.01) * s.sch.pxPerM, off = Math.hypot(x[0] - N.xy[0], x[1] - N.xy[1]);
    if (off < R + 24) bad.push(`the current's arrow lies on the scale's numbers (${(off - R).toFixed(0)} px beyond it)`);
  }
  // the two fields' arrows at the pivot: the Earth's to the north, the wire's where I × r points
  const Be = part(s, "Be"), Bw = part(s, "Bw"), F = wireField(b.way, b.I);
  if (!Be || !(Be.dirXY[1] < -0.99)) bad.push("the Earth's arrow does not point to the north");
  if (cur && (!Bw || !(Bw.dirXY[0] * F[0] - Bw.dirXY[1] * F[1] > 0.99 * Math.hypot(F[0], F[1])))) bad.push(`the wire's arrow points to ${Bw && Bw.dirXY}, its field to ${F}`);
  // the wire seen along itself
  const S = s.L.side, into = Math.sign(b.I || 0), r = Math.max(6, (S.k * b.wire_d) / 2), sign = await crossOrDot(page, OWN, ...S.wire, r);
  if (Math.sign(S.wire[1] - S.y) !== (b.way === "under" ? 1 : -1)) bad.push("the wire is drawn on the needle's other side");
  if (s.L.lead && (await crossOrDot(page, OWN, ...s.L.lead, r)) !== -into) bad.push("the return lead does not carry the current back");
  if (["beside", "lead_under"].includes(b.way) !== !!s.L.lead) bad.push(`${b.way}: the return lead is ${s.L.lead ? "" : "not "}drawn beside the needle`);
  if (sign !== into) bad.push(`the current ${b.I} A is drawn ${["⊙", "without a sign", "⊗"][sign + 1]}`);
  if (into) {  // the circle round it and the field at the needle; seen from the south the east lies to the right, from the west the south
    const B = wireField(b.way, b.I), right = b.way === "across" ? -B[1] : B[0], d = Math.abs(S.y - S.wire[1]), side = [S.wire[0] + d, S.wire[1]];
    const w = (await boxOf(page, OWN, S.x - 60, S.y - 5, S.x + 60, S.y + 5)).filter((q) => green(q.slice(2)) && Math.abs(q[0] - S.x) > 14), e = w.length ? Math.sign(mean(w.map((q) => q[0] - S.x))) : 0;
    if (e !== Math.sign(right)) bad.push(`the field at the needle points to ${["the left", "nowhere", "the right"][e + 1]} for ${right.toFixed(1)}`);
    if (side[0] < s.L.w - 6 && side[1] > 30) {  // the arrow on the circle's right: over the wire's level the field goes from left to right when it is ⊗ below …
      const t = await pointing(page, OWN, side, [0, 1], blue);  // … so at its right side it goes down for ⊗
      if (t !== into) bad.push(`the circle's arrow at the wire's right points ${["up", "nowhere", "down"][t + 1]}, the current ${into > 0 ? "⊗" : "⊙"}`);
    }
  }
  bad.push(...(await sideView(page, s, m, b, s.L.phone)), ...overprint(s, "from above", 1, "rest" in m && typeof m.rest === "number" ? undefined : swings), ...overprint(s, "from the side", 0));
  return bad;
}

// --- the filings' card ------------------------------------------------------------------------------------------------------
const cardMap = (s) => { const C = s.L.card || s.L.shape; return { X: (x) => C.x + C.k * x, Y: (y) => C.y - C.k * y, k: C.k, n: C.n, step: C.step }; };
async function overlay(page, id, on) { await page.locator(`.dm-screen:not([hidden]) input[data-overlay="${id}"]`).evaluate((e, on) => { if (e.checked !== on) e.click(); }, on); await settle(page, 80); }
// the dark halves of the compasses drawn against a field of this file: the share that points along it
async function compasses(page, s, every, field, skip = () => false) {
  const M = cardMap(s), R = Math.min(12, 0.36 * every * M.step * M.k), pts = [], n = M.n;
  for (let j = -n[1] + (n[1] % every || every); j <= n[1] - 1; j += every) for (let i = -n[0] + (n[0] % every || every); i <= n[0] - 1; i += every) {
    const x = i * M.step, y = j * M.step, B = field(x, y), px = M.X(x), py = M.Y(y);
    if (!B || skip(x, y) || px < R + 2 || py < R + 10 || px > s.L.w - R - 2) continue;
    const l = Math.hypot(...B), u = [B[0] / l, -B[1] / l]; pts.push([px + 0.45 * R * u[0], py + 0.45 * R * u[1]], [px - 0.45 * R * u[0], py - 0.45 * R * u[1]]);
  }
  const v = (await spots(page, OWN, pts)).map(lum); let ok = 0;
  for (let i = 0; i < v.length; i += 2) if (v[i] < v[i + 1] - 25) ok++;
  return { n: v.length / 2, share: ok / (v.length / 2 || 1) };
}

// each bar's letters on their own halves: N on the dark one
const letters = (s, bench, M, tag) => bench.bars.flatMap((b, q) => {
  const e = b.north === 0 ? 1 : -1, w = s.words[0].filter((z) => (z.s === "N" || z.s === "S") && Math.abs(midY(z) - M.Y(b.c[1])) < 0.5 * M.k * b.W && Math.abs(midX(z) - M.X(b.c[0])) < 0.5 * M.k * b.L);
  return ["N", "S"].filter((c, i) => !w.some((z) => z.s === c && (midX(z) - M.X(b.c[0])) * e * (i ? -1 : 1) > 0.2 * M.k * b.L) || w.some((z) => z.s === c && (midX(z) - M.X(b.c[0])) * e * (i ? -1 : 1) < 0)).map((c) => `${tag}: bar ${q}: no ${c} on its half`);
});
// the arrowheads on the lines (the view says where, the pixels which way) against a field of this file
async function arrows(page, s, M, field) {
  let n = 0, right = 0;
  for (const [x, y] of s.L.heads || []) {
    if (x < 12 || y < 18 || x > s.L.w - 12 || y > s.L.h - 50) continue;
    const B = field((x - M.X(0)) / M.k, (M.Y(0) - y) / M.k); if (!B) continue;
    const l = Math.hypot(...B), t = await pointing(page, OWN, [x, y], [B[0] / l, -B[1] / l], blue, 7); if (t) { n++; if (t > 0) right++; }
  }
  return { n, right };
}

for (const [W, Hh] of SIZES) {
  const T = `${W}x${Hh}`;
  if (want("needle")) {
    const sc = screen("needle"), P = await open(W, Hh, "needle"), { page } = P, bad = [];
    for (const [way, I, place, d] of [["over", 3, "moscow", 3], ["over", -3, "moscow", 3], ["under", 3, "moscow", 3], ["under", -5, "nicosia", 2], ["across", 5, "moscow", 3], ["across", -5, "moscow", 3], ["across", -3, "moscow", 3], ["over", 1, "nicosia", 10]]) {
      const { meas, bench } = await point(page, explored("needle"), sc.controls, { wire: way, amps: I, place, dist_cm: d }), tag = `${way} ${I} A ${place} ${d} cm`, B = wireField(way, I);
      if (way === "over" && I === 3 && W >= 1000) {  // the scale; the tick of the fields' arrows takes them away in both views
        await scrub(page, 0); bad.push(...(await marks(page, await snap(page), bench)));
        await overlay(page, "fields", false); const q = await snap(page), g = (await boxOf(page, OWN, q.L.side.x - 60, q.L.side.y - 5, q.L.side.x + 60, q.L.side.y + 5)).filter((z) => green(z.slice(2))); if (part(q, "Bw") || part(q, "Be") || g.length || find(q, "B")) bad.push(`${tag}: the fields' arrows switched off are drawn`);
        await overlay(page, "fields", true);
      }
      if (way === "across" && I < 0) {  // at rest it says where a tap would let it go
        await scrub(page, meas.length - 1); const q = await snap(page), z = [meas.at(-1).tapped, ...bench.other]; if (I === -3 ? !q.note.includes(tr("{a}°", { a: "−130" })) : !z.every((v) => q.note.includes(tr("{a}°", { a: fmt(v, ".0f") }))) && q.note !== "") bad.push(`${tag}: its other places ${z} are not said: «${q.note}»`);
      }
      const last = meas.at(-1).phi;  // where it comes to rest: to the side the wire's field pushes it
      if (way !== "across" ? Math.sign(last) !== Math.sign(B[0]) : B[1] > 0 ? Math.abs(last) > 3 : Math.abs(last) < 5) bad.push(`${tag}: rests at ${last}°, the wire's field ${B}`);
      for (const f of [0, 0.08, 0.35, 1]) {
        const i = Math.round(f * (meas.length - 1)); await scrub(page, i);
        const s = await snap(page); bad.push(...(await needle(page, s, meas[i], { ...bench, way })).map((x) => `${tag}, frame ${i}: ${x}`), ...outside(s, tag));
      }
      if (I === 3 && way === "over") await shot(page, "needle", W, Hh);
    }
    // the wire across the needle: both fields point along the meridian, and their names must not meet at any point of the grid
    const all = (id) => ctl(sc.controls, id).values; let named = 0;  // the points with more than one place of rest
    for (const d of all("dist_cm")) for (const I of all("amps")) for (const nd of W >= 1000 ? all("needle") : ["50"]) {
      const { meas, bench } = await point(page, explored("needle"), sc.controls, { wire: "across", amps: I, place: "moscow", dist_cm: d, needle: nd }), tag = `across ${I} A ${d} cm ${nd} mm`; await scrub(page, meas.length - 1);
      const s = await snap(page); bad.push(...overprint(s, tag), ...(await sideView(page, s, meas.at(-1), { ...bench, way: "across" }, s.L.phone)).map((x) => `${tag}: ${x}`));
      if (bench.other.length) { named++; const z = [meas.at(-1).tapped, ...bench.other].map((v) => tr("{a}°", { a: fmt(v, ".0f") })); if (!z.every((v) => s.note.includes(v))) bad.push(`${tag}: its other places ${z} are not said: «${s.note}»`); }
    }
    if (W >= 1000 && !named) bad.push("no point of the grid has another place to name");
    check(`${T} needle: the dark half as read and on the side of I × r, the wire's sign, circle and field turn with the current`, !bad.length, { bad: bad.slice(0, 8), n: bad.length });
    await close(P, `${T} needle`, W);
  }
  if (want("card")) {
    const sc = screen("card"), P = await open(W, Hh, "card"), { page } = P, bad = [];
    for (const [source, I, taps, earth] of [["wire", 10, 100, "off"], ["wire", -10, 30, "on"], ["wire", 20, 0, "on"], ["loop", 10, 30, "off"], ["coil", -20, 30, "off"], ["coil", 10, 100, "off"]]) {
      const { meas, bench } = await point(page, explored("card"), sc.controls, { source, amps: I, taps, earth }), s = await snap(page), M = cardMap(s), tag = `${source} ${I} A ${taps} taps, Earth ${earth}`;
      bad.push(...outside(s, tag));
      const sign = Math.sign(I), Hn = earth === "on" ? H : 0, r = Math.max(source === "wire" ? 6 : 3, (M.k * bench.d) / 2);
      if (!(s.L.rods > 2900) || !(s.L.drawnLines > 3)) bad.push(`${tag}: ${s.L.rods} filings, ${s.L.drawnLines} lines`);
      if (!near(s.words[0].filter((w) => w.s === tr("north ↑")).length, 1, 0) || find(s, tr("the south"))) bad.push(`${tag}: the card's north is not named`);
      bad.push(...overprint(s, tag, 0));
      if (source === "wire") {
        const field = (x, y) => { const q = x * x + y * y, h = 0.5 * 0.4, k = ((MU2PI * I) / q) * (h / Math.hypot(h, Math.sqrt(q))); return [-k * y, k * x + Hn]; };
        const g = await crossOrDot(page, OWN, M.X(0), M.Y(0), r); if (g !== -sign) bad.push(`${tag}: the current towards the viewer is ${["⊙", "without a sign", "⊗"][g + 1]}`);
        await overlay(page, "filings", false); await overlay(page, "lines", false);
        const s2 = await snap(page); if (s2.L.rods !== 0 || s2.L.drawnLines !== 0) bad.push(`${tag}: the filings or the lines switched off are drawn`);
        // (where the Earth's field and the wire's nearly cancel the angle is steep: not judged)
        const c = await compasses(page, s2, Math.max(1, Math.round(0.018 / M.step)), field, (x, y) => Math.hypot(x, y) < 0.012 || Math.hypot(...field(x, y)) < 6e-6);
        if (!(c.n > 20 && c.share > 0.97)) bad.push(`${tag}: ${(100 * c.share).toFixed(0)} % of ${c.n} compasses along the field`);
        await overlay(page, "filings", true); await overlay(page, "compasses", false);
        if ((await snap(page)).L.compasses !== 0) bad.push(`${tag}: the compasses switched off are drawn`);
        if (W >= 1000) {  // 3000 rods of 1 mm by 0.25 mm, each as long as it is: the share of the card that is dark
          const l = 2 * Math.max(1.6, 0.5 * M.k * 1e-3), w = Math.max(1, 0.25 * M.k * 1e-3), box = await boxOf(page, OWN, M.X(0.03), M.Y(0.05), M.X(0.08), M.Y(-0.05)), v = box.map((z) => lum(z.slice(2))), bare = v.reduce((a, b) => Math.max(a, b)), dark = v.reduce((a, b) => Math.min(a, b));
          const share = mean(v.map((z) => (bare - z) / (bare - dark))), is = 1 - Math.exp((-3000 * l * w) / (0.18 * 0.12 * M.k * M.k)); if (!near(share / is, 1, 0.2)) bad.push(`${tag}: the filings cover ${(100 * share).toFixed(1)} % of the card for ${(100 * is).toFixed(1)} %`);
        }
        if (taps === 100 && W >= 1000) {  // (on a phone a filing is 3 px long) the filings lie along circles: dark along the tangent, not along its mirror image
          const at = await page.evaluate(`Array.from(${explored("card")}.W.viewMsgs.find((m) => (m.meta || m).what === "places").blobs.xy)`), pts = [], e = Math.max(1.6, 0.5 * M.k * 1e-3) + 0.4;
          for (let i = 0; i < at.length; i += 2) { const x = 1e-5 * at[i], y = 1e-5 * at[i + 1], q = Math.hypot(x, y), a = Math.atan2(y, x); if (q > 0.006 && q < 0.016 && Math.abs(Math.sin(2 * a)) > 0.7) for (const w of [a + Math.PI / 2, -(a + Math.PI / 2)]) for (const f of [-1, 1]) pts.push([M.X(x) + f * e * Math.cos(w), M.Y(y) - f * e * Math.sin(w)]); }
          const v = (await spots(page, OWN, pts)).map(lum), run = [0, 1].map((h) => mean(v.filter((_, i) => (i >> 1) % 2 === h)));
          if (!(pts.length > 80 && run[0] < run[1] - 15)) bad.push(`${tag}: ${pts.length / 4} filings: ${run[0].toFixed(0)} along the circles, ${run[1].toFixed(0)} along their mirror image`);
        }
        await overlay(page, "lines", true);
        await overlay(page, "filings", false);
        { const at = (await linesOf(page, explored("card"), M)).filter((q) => q[0] > 4 && q[0] < s.L.w - 4 && q[1] > 26 && q[1] < M.Y(-0.055) && Math.hypot(q[0] - M.X(0.021), q[1] - M.Y(0)) > 34), on = await seen(page, OWN, at, "blue", 1.2); if (!(at.length > 40 && on > 0.96)) bad.push(`${tag}: the lines are drawn at ${(100 * on).toFixed(0)} % of ${at.length} of their places`); }
        await overlay(page, "filings", true);
        { const w = await arrows(page, await snap(page), M, field); if (!(w.n > 3 && w.right === w.n)) bad.push(`${tag}: ${w.right} of the lines' ${w.n} arrows along the field`); }
        await overlay(page, "compasses", true);
        // the probe: what is written against µ₀I/2πd and the Earth's field
        const cv = await page.locator(OWN).boundingBox();
        for (const [x, y] of [[0.03, 0], [-0.02, 0.03], [0, 0]]) {
          const i = Math.round(x / M.step), j = Math.round(y / M.step); await page.mouse.click(cv.x + M.X(i * M.step), cv.y + M.Y(j * M.step)); await settle(page, 80);
          const q = await snap(page), text = q.L.labels.map((l) => l.text).join(" "), B = field(i * M.step, j * M.step), b = Math.hypot(...B), deg = (90 - Math.atan2(B[1], B[0]) / DEG + 360) % 360;
          if (!i && !j) { if (!text.includes(tr("inside the wire: no reading"))) bad.push(`${tag}: in the wire it says «${text}»`); continue; }
          const pr = q.L.probe; if (!(near(pr.b / b, 1, 0.004) && near(((deg - (90 - pr.a / DEG) + 540) % 360) - 180, 0, 0.6))) bad.push(`${tag}: the probe at ${i}, ${j} reads ${pr.b} at ${pr.a}, wanted ${b} at ${deg}°`);
          const unit = [tr("{b} µT", { b: "" }).trim(), tr("{b} mT", { b: "" }).trim()][b < 1e-3 ? 0 : 1], nums = text.match(/[\d.,]+/g).map((z) => Number(z.replace(",", ".")));
          const place = tr("Probe {x} mm east, {y} mm north", { x: fmt(Math.round(1000 * i * M.step), "~g"), y: fmt(Math.round(1000 * j * M.step), "~g") }), way = tr("B = {b}, {a}° clockwise from north", { b: "@", a: fmt(Math.round(deg) % 360, ".0f") }).split("@")[1];
          if (!text.includes(place) || !(text.includes(way) || near(deg % 1, 0.5, 0.06))) bad.push(`${tag}: «${text}» for ${place}, ${deg}°`);
          if (!text.includes(unit) || !nums.some((z) => near(z, b * (b < 1e-3 ? 1e6 : 1e3), 0.006 * z))) bad.push(`${tag}: «${text}» for ${b} T`);
          const t = (await boxOf(page, OWN, M.X(i * M.step) - 30, M.Y(j * M.step) - 30, M.X(i * M.step) + 30, M.Y(j * M.step) + 30)).filter((z) => z[2] - z[4] > 100 && z[2] - z[3] > 100), at = [mean(t.map((z) => z[0])) - M.X(i * M.step), M.Y(j * M.step) - mean(t.map((z) => z[1]))];
          if (!(at[0] * B[0] + at[1] * B[1] > 0)) bad.push(`${tag}: the probe's arrow is not along B`);
        }
      } else {  // the loop's and the coil's axis is the east-west one: B at the middle to the east for I > 0, so ⊙ on the north, ⊗ on the south
        const x = bench.places ? bench.places[Math.floor(bench.places.length / 2)] : 0, g = [await crossOrDot(page, OWN, M.X(x), M.Y(bench.D / 2), r), await crossOrDot(page, OWN, M.X(x), M.Y(-bench.D / 2), r)];
        if (r > 4.5 && (g[0] !== -sign || g[1] !== sign)) bad.push(`${tag}: the sections are ${g}`);
        const map = s.L.probe; if (!(Math.cos(map.a) * sign > 0.99) || !near(map.b / (1e-3 * meas[0].at), 1, 0.004)) bad.push(`${tag}: B in the middle ${map.b} at ${map.a}, read ${meas[0].at} mT`);
      }
      if (taps === 30) await shot(page, `card_${source}`, W, Hh);
    }
    check(`${T} card: the wire's sign, compasses, filings, lines and probe follow the field of I × r and the Earth's`, !bad.length, { bad: bad.slice(0, 8), n: bad.length });
    await close(P, `${T} card`, W);
  }
  if (want("magnets")) {
    const sc = screen("magnets"), P = await open(W, Hh, "magnets"), { page } = P, bad = [];
    for (const [pair, gap, material] of [["ns", "20", "alnico"], ["nn", "20", "alnico"], ["nn_after", "10", "alnico"], ["alike", "50", "ndfeb"], ["opposite", "20", "ferrite"], ["ns", "away", "ndfeb"]]) {
      const { meas, bench } = await point(page, explored("magnets"), sc.controls, { pair, gap, material }), s = await snap(page), M = cardMap(s), tag = `${pair} ${gap} ${material}`, m = meas[0];
      bad.push(...outside(s, tag), ...overprint(s, tag, 0));
      if (bench.bars.length !== (gap === "away" ? 1 : 2)) bad.push(`${tag}: ${bench.bars.length} bars`);
      bad.push(...letters(s, bench, M, tag));
      {  // the cross 50 mm beyond the right end, in the bars' middle; the probe stands on the card over it until it is moved, and prints what its map has there
        const x = Math.max(...bench.bars.map((b) => b.c[0] + b.L / 2)) + 0.05, on = await seen(page, OWN, [-4, -3, 3, 4].flatMap((u) => [[M.X(x) + u, M.Y(0)], [M.X(x), M.Y(0) + u]]), "dark", 0.6), name = find(s, tr("50 mm"));
        if (x < bench.half[0] - 0.004 && !(on > 0.7)) bad.push(`${tag}: no cross at ${x} m`); if (!name || !(Math.abs(midX(name) - Math.min(M.X(x), M.X(bench.half[0]) - 22)) < 3 && midY(name) > M.Y(0))) bad.push(`${tag}: the cross has no «50 mm»`);
        if (!say(s).includes(tr("Probe at x = {x} mm, y = {y} mm, {h} mm above the bars' middle", { x: "@", y: "@", h: fmt(1000 * bench.above, "~g") }).split("@").at(-1))) bad.push(`${tag}: the probe's height over the bars' middle, ${1000 * bench.above} mm, is not written`);
        const p = s.L.probe, to = Math.min(Math.round(x / M.step), M.n[0]), nums = (say(s).match(/[\d.,]+/g) || []).map((z) => Number(z.replace(",", "."))), b = p.b * (p.b < 1e-3 ? 1e6 : 1e3);
        if (p.node[0] !== to || p.node[1] !== 0) bad.push(`${tag}: the probe stands on ${p.node}, not on ${to}, 0`); if (!nums.some((z) => near(z, b, 0.006 * b))) bad.push(`${tag}: the probe's words have no ${b}`);
        if (gap !== "away" && !near(p.b / (1e-3 * Math.abs(m.B50)), 1, 0.12)) bad.push(`${tag}: the probe reads ${1e3 * p.b} mT over the place of ${m.B50}`);
      }
      for (const [q, b] of bench.bars.entries()) {  // the N half dark
        const e = b.north === 0 ? 1 : -1, y = b.c[1] + 0.3 * b.W, v = (await spots(page, OWN, [0.32, 0.4].flatMap((f) => [[M.X(b.c[0] + e * f * b.L), M.Y(y)], [M.X(b.c[0] - e * f * b.L), M.Y(y)]]))).map(lum);
        // (the lines and filings over them take part: the median of a few places would hide a swapped pair, the mean does not)
        if (!(mean([v[0], v[2]]) < mean([v[1], v[3]]) - 30)) bad.push(`${tag}: bar ${q}: its N half is not the dark one ${v.map(Math.round)}`);
      }
      const want_ = { ns: 1, nn: -1, nn_after: -1, alike: -1, opposite: 1 }[pair];
      if (gap === "away") { if (m.force !== null && m.force !== 0) bad.push(`${tag}: a force ${m.force}`); if (s.L.force) bad.push(`${tag}: a force is drawn`); }
      else {
        if (Math.sign(m.force) !== want_) bad.push(`${tag}: the force ${m.force}`);
        for (const [q, b] of bench.bars.entries()) {  // the arrow from each bar's middle: towards the other bar when they pull
          const o = bench.bars[1 - q], d = [Math.sign(o.c[0] - b.c[0]), Math.sign(b.c[1] - o.c[1])], c = [M.X(b.c[0]), M.Y(b.c[1])], v = (await boxOf(page, OWN, c[0] - 40, c[1] - 34, c[0] + 40, c[1] + 34)).filter((z) => orange(z.slice(2)));
          const u = Math.abs(o.c[0] - b.c[0]) > Math.abs(o.c[1] - b.c[1]) ? [d[0], 0] : [0, d[1]], a = v.length > 8 ? Math.sign(mean(v.map((z) => (z[0] - c[0]) * u[0] + (z[1] - c[1]) * u[1]))) : 0;
          if (a !== want_) bad.push(`${tag}: the arrow at bar ${q} points ${["away from the other", "nowhere", "towards the other"][a + 1]}`);
        }
      }
      {  // the lines' arrows: away from the N ends, towards the S ends (each bar as a charge at either end, near none of them)
        await overlay(page, "filings", false); await overlay(page, "compasses", false); await overlay(page, "force", false);
        const ends = bench.bars.flatMap((b) => [1, -1].map((e) => [b.c[0] + e * b.L / 2, b.c[1], (b.north === 0 ? 1 : -1) * e]));
        const field = (x, y) => { let B = [0, 0]; for (const [a, b, q] of ends) { const d = Math.hypot(x - a, y - b); if (d < 0.012) return null; B = [B[0] + (q * (x - a)) / d ** 3, B[1] + (q * (y - b)) / d ** 3]; } return bench.bars.some((b) => Math.abs(x - b.c[0]) < b.L / 2 + 0.002 && Math.abs(y - b.c[1]) < b.W / 2 + 0.003) ? null : B; };
        const q0 = await snap(page), mid = bench.bars.flatMap((b) => { const z = [M.X(b.c[0]), M.Y(b.c[1])]; return [-14, -10, 10, 14].flatMap((u) => [[z[0] + u, z[1]], [z[0], z[1] + u]]); });
        if (q0.L.force !== undefined || (await seen(page, OWN, mid, "orange", 0)) > 0) bad.push(`${tag}: the force's arrows switched off are drawn`);
        const at = (await linesOf(page, explored("magnets"), M)).filter((q) => q[0] > 4 && q[0] < s.L.w - 4 && q[1] > 14 && q[1] < M.Y(-bench.half[1]) - 4 && Math.hypot(q[0] - M.X(s.L.probe.node[0] * M.step), q[1] - M.Y(0)) > 34 && Math.hypot(q[0] - s.L.cross[0], q[1] - s.L.cross[1] - 12) > 22), on = await seen(page, OWN, at, "blue", 1.2);
        if (!(at.length > 60 && on > 0.94)) bad.push(`${tag}: the lines are drawn at ${(100 * on).toFixed(0)} % of ${at.length} of their places`);
        const w = await arrows(page, await snap(page), M, field); if (!(w.n > 3 && w.right >= 0.9 * w.n)) bad.push(`${tag}: ${w.right} of the lines' ${w.n} arrows run from N to S`);
        await overlay(page, "lines", false); await overlay(page, "compasses", true);
        const every = Math.max(1, Math.round(0.02 / M.step)), R = Math.min(12, 0.36 * every * M.step * M.k) / M.k + 1e-3, by = (x, y) => bench.bars.some((b) => Math.abs(x - b.c[0]) < b.L / 2 + R && Math.abs(y - b.c[1]) < b.W / 2 + R);
        // (where the charges' fields nearly cancel the angle is the ends' own: not judged)
        const c = await compasses(page, await snap(page), every, field, (x, y) => by(x, y) || Math.hypot(...(field(x, y) || [0, 0])) < 60);
        if (!(c.n > 25 && c.share > 0.93)) bad.push(`${tag}: ${(100 * c.share).toFixed(0)} % of ${c.n} compasses from N to S`);
        await overlay(page, "filings", true); await overlay(page, "lines", true); await overlay(page, "force", true);
      }
      if (pair === "ns" || pair === "nn") await shot(page, `magnets_${pair}_${gap}`, W, Hh);
    }
    check(`${T} magnets: N ends dark, compasses along B before them, the arrows of a pull together and of a push apart`, !bad.length, { bad: bad.slice(0, 8), n: bad.length });
    await close(P, `${T} magnets`, W);
  }
  // the coil: the sections' marks, the line's and the field's arrows
  let drawnIn = 0;
  // the share of the places (single pixels) that are darker than the brightest of them all by a quarter
  const inked = async (page, pts) => { const v = (await spots(page, OWN, pts)).map(lum), t = Math.max(...v); return v.filter((z) => z < t - 25).length / v.length; };
  async function coil(s, I, bench, tag, page) {
    const bad = [], C = s.L.coil, sg = Math.sign(I);
    const rows = await boxOf(page, OWN, C.X - 45, C.y - 8, C.X + 45, C.y + 8), g = rows.filter((z) => green(z.slice(2))), e = g.length > 6 ? Math.sign(mean(g.map((z) => z[0])) - C.X) : 0;
    if (I) {  // the arrow is as long as B on the scale that stands beside it; one mark of each row large, its way in words
      const B = Math.abs(bench.now) * 1, px = s.L.scale, tip = g.length ? Math.max(...g.map((z) => Math.abs(z[0] - C.X))) : 0; if (B * px > 7 && !near(tip, Math.min(B * px, 45), 2.5)) bad.push(`${tag}: B ${B} mT, the arrow ${tip.toFixed(1)} px long at ${px} px to 1 mT`);
      const b1 = find(s, tr("{b} mT", { b: fmt(1, "d") })); if (!b1 || !(await seen(page, OWN, [0.3, 0.5, 0.7].map((f) => [b1.x1 + 5 + f * px, midY(b1) + 0.5]), "green", 2.5))) bad.push(`${tag}: the arrows' scale is not drawn`);
      const G = s.L.signs || [], v = await Promise.all(G.map((q) => crossOrDot(page, OWN, ...q))), up = [tr("towards you"), tr("away from you")], w = up.map((q) => find(s, q)); if (G.length !== 2 || !(G[0][1] < C.y && G[1][1] > C.y) || v[0] !== -sg || v[1] !== sg || !w[0] || !w[1] || Math.sign(C.y - midY(w[0])) !== sg || Math.sign(midY(w[1]) - C.y) !== sg) bad.push(`${tag}: the large marks are ${v}, their words ${w.map((q) => q && (midY(q) < C.y ? "above" : "below"))}`);
    }
    if (I && Math.abs(bench.now) * s.L.scale > 7 && e !== sg) bad.push(`${tag}: the field's arrow points to ${["the left", "nowhere", "the right"][e + 1]} at ${I} A`);
    if (I) {  // (where the marks stand apart) a cross holds more ink than a dot: for I > 0 the current comes out above and goes in below (B then points right)
      const n = bench.places.length, w = []; for (const e of [1, -1]) w.push(mean((await spots(page, OWN, bench.places.map((x) => [C.x0 + C.k * x, C.y - C.k * e * 0.5 * bench.D]))).map(lum)));
      if ((C.k * (C.last - C.first)) / C.k / n > 7 && !((w[0] - w[1]) * sg > 2)) bad.push(`${tag}: the ink of the upper ${w[0].toFixed(0)} and lower ${w[1].toFixed(0)} marks of ${n} turns`);
    }
    if (I && (s.L.heads || []).length) {  // inside the coil the lines run the way of the field on the axis
      const m = { X: (x) => C.x0 + C.k * x, Y: (y) => C.y - C.k * y, k: C.k }, R = 0.5 * (bench.D || 0.08), w = await arrows(page, s, m, (x, y) => (Math.abs(y) < 0.55 * R && x > (C.first - C.x0) / C.k && x < (C.last - C.x0) / C.k && Math.abs(C.x0 + C.k * x - C.X) > 20 && Math.abs(y) * C.k > 9 ? [sg, 0] : null));
      if (W >= 1000 ? w.right !== w.n : 2 * w.right < w.n) bad.push(`${tag}: ${w.right} of ${w.n} arrows inside the coil along its field`);
      drawnIn += w.n;
    }
    return bad;
  }
  if (want("coil")) {
    const sc = screen("coil"), P = await open(W, Hh, "coil"), { page } = P, bad = [];
    for (const [L, I] of [[10, 10], [40, 10], [15, -6]]) {
      const { meas, bench } = await point(page, explored("coil"), sc.controls, { length_cm: L, amps: I });
      for (const f of [0, 0.4, 1]) {
        const i = Math.round(f * (meas.length - 1)); await scrub(page, i); const s = await snap(page), tag = `${L} cm ${I} A x ${meas[i].x}`;
        bad.push(...outside(s, tag).filter((x) => !/^\D*-?\d+( under|$)/.test(x)), ...(await coil(s, I, { ...bench, now: meas[i].B }, tag, page)));
        if (f === 0) {  // the lines where they were computed; the coil's end and the long coil's field at their numbers
          const M = { X: (x) => s.L.coil.x0 + s.L.coil.k * x, Y: (y) => s.L.coil.y - s.L.coil.k * y }, at = (await linesOf(page, explored("coil"), M)).filter((q) => q[0] > s.L.plot.x0 - 0.2 * s.L.coil.k && q[0] < s.L.w - 14 && q[1] > 12 && q[1] < s.L.plot.y1 - (W < 1000 ? 28 : 40) && Math.abs(q[1] - s.L.coil.y) > (W < 1000 ? 7 : 12) && Math.abs(Math.abs(q[1] - s.L.coil.y) - 0.5 * bench.D * s.L.coil.k) > (W < 1000 ? (q[0] > s.L.coil.first - 14 && q[0] < s.L.coil.first + 85 ? 24 : 5) : 34)), on = await seen(page, OWN, at, "blue", 1.2);
          if (!(at.length > (W < 1000 ? 10 : 30) && on > 0.95)) bad.push(`${tag}: the lines are drawn at ${(100 * on).toFixed(0)} % of ${at.length} of their places`);
          const Q = s.L.plot, xe = Q.x0 + s.L.coil.k * 0.005 * L, ye = Q.y0 - ((Q.y0 - Q.y1) * Math.abs(meas[i].long)) / Q.top, end = find(s, tr("its end")), name = find(s, tr("a long coil: µ₀NI/L")), dots = (x) => Array.from({ length: 40 }, (_, q) => [x, Q.y1 + 20 + q * ((Q.y0 - Q.y1 - 30) / 40)]);
          const [a, b] = [await inked(page, dots(xe)), await inked(page, dots(xe + 6))]; if (!(a > b + 0.15) || !end || !near(end.x0, xe + 4, 3)) bad.push(`${tag}: the coil's end is not drawn at ${L / 2} cm (${a.toFixed(2)} beside ${b.toFixed(2)}, «its end» at ${end && end.x0 - xe})`);
          const red = await seen(page, OWN, Array.from({ length: 40 }, (_, q) => [Q.x0 + s.L.coil.k * (0.01 + 0.0045 * q), ye]), "red", 0.6); if (!(red > 0.45) || !name || Math.abs(midY(name) - ye) > 16) bad.push(`${tag}: µ₀NI/L is not drawn at ${meas[i].long} mT (${red.toFixed(2)})`);
          const top = s.words[0].filter((w) => Math.abs(w.x1 - (Q.x0 - 7)) < 3).map((w) => number(w.s)).filter((v) => v); if (!top.length || !top.every((v) => Math.sign(v) === Math.sign(I))) bad.push(`${tag}: the axis of B counts ${top}`);
        }
        // the dot against the numbers beside the axis (mT) and under it (cm)
        const D = s.L.dot, lab = s.L.labels.map((l) => [number(l.text), l.x + l.w, l.y + 0.64 * l.h, l.x + l.w / 2, l.text]).filter((l) => l[0] !== null && /^[−-]?[\d.,]+$/.test(l[4].trim()));
        const col = lab.filter((l) => Math.abs(l[1] - (s.L.plot.x0 - 7)) < 2).sort((a, b) => a[2] - b[2]), row = lab.filter((l) => l[2] > s.L.plot.y0 + 3).sort((a, b) => a[3] - b[3]);
        const y = col.length > 1 ? col[0][0] + ((D[1] + 4 - 4 - (col[0][2] - 0)) / (col.at(-1)[2] - col[0][2])) * (col.at(-1)[0] - col[0][0]) : null, x = row.length > 1 ? row[0][0] + ((D[0] - row[0][3]) / (row.at(-1)[3] - row[0][3])) * (row.at(-1)[0] - row[0][0]) : null;
        const top = Math.max(...col.map((c) => Math.abs(c[0])));
        if (!near(Math.abs(y), Math.abs(meas[i].B), 0.03 * top) || !near(x, meas[i].x, 0.5)) bad.push(`${tag}: the dot at ${x} cm, ${y} mT for ${meas[i].x}, ${meas[i].B}`);
        // the curve itself, away from the dot: the computed field at 4, 12 and 25 cm stands where the axes' numbers say
        const Q = s.L.plot, off = []; for (const x of [4, 12, 25]) if (Math.abs(x - meas[i].x) > 2) { const px = Q.x0 + s.L.coil.k * 0.01 * x, py = Q.y0 - ((Q.y0 - Q.y1) * Math.abs(meas.find((q) => near(q.x, x, 1e-6)).B)) / Q.top; if (!(await boxOf(page, OWN, px - 2, py - 2.5, px + 2, py + 2.5)).some((q) => blue(q.slice(2)))) off.push(x); }
        if (off.length) bad.push(`${tag}: the curve is not drawn at ${off} cm`);
        if (f === 0.4) await shot(page, `coil_${L}_${I}`, W, Hh);
      }
    }
    if (!(drawnIn > 0)) bad.push("no arrow of a line inside a coil was judged");
    check(`${T} coil: the marks and the arrows turn with the current, the dot is the reading on the axes' numbers`, !bad.length, { bad: bad.slice(0, 8), n: bad.length });
    await close(P, `${T} coil`, W);
  }
  if (want("core")) {
    const sc = screen("core"), P = await open(W, Hh, "core"), { page } = P, bad = [];
    for (const core of ["g0", "g0.5", "g5", "bar", "air"].filter((k) => sc.controls[0].values.includes(k)).concat(sc.controls[0].values.filter((k) => !["g0", "bar", "air"].includes(k)).slice(0, 2))) {
      const { meas, bench } = await point(page, explored("core"), sc.controls, { core });
      for (const f of [0, 0.2, 0.36, 0.7, 0.86, 1]) {
        const i = Math.round(f * (meas.length - 1)); await scrub(page, i); const s = await snap(page), tag = `${core} at ${meas[i].amp} A (${i})`, m = meas[i], pull = bench.gap !== null, val = pull ? m.pull : m.B;
        bad.push(...outside(s, tag).filter((x) => !/( under|[^\d])[−-]?[\d.,]+$/.test(x) || /outside/.test(x)));
        const lab = s.L.labels.map((l) => [number(l.text), l.x + l.w, l.y + 0.64 * l.h, l.x + l.w / 2, l.text]).filter((l) => l[0] !== null && /^[−-]?[\d.,\u00a0\u202f]+$/.test(l[4].trim()));
        const col = lab.filter((l) => l[1] < 42 && l[2] < s.L.h - 30).sort((a, b) => a[2] - b[2]), row = lab.filter((l) => l[2] > s.L.h - 30).sort((a, b) => a[3] - b[3]), h = pull ? Math.log10 : (x) => x;
        const D = s.L.dot, at = (q, c, g, u) => g(c[0][0]) + ((q - c[0][u]) / (c.at(-1)[u] - c[0][u])) * (g(c.at(-1)[0]) - g(c[0][0])), y = at(D[1], col, h, 2), x = at(D[0], row, (z) => z, 3), top = pull ? 5 : Math.abs(col[0][0]);
        if (!near(y, pull ? Math.log10(Math.max(0.1, val)) : val, 0.02 * top) || !near(x, m.amp, 0.03)) bad.push(`${tag}: the dot at ${x} A, ${y} for ${val}`);
        if (pull && s.note !== (m.pull >= 1.88 * 9.80665 ? tr("would hold LD's yoke") : tr("would let LD's yoke fall"))) bad.push(`${tag}: says «${s.note}» at ${m.pull} N`);
        // the coil's marks: with a rising and with a backward current they are the opposite ones
        const c = part(s, "L"), so = part(s, "GS"); if (!near(c.I, m.amp, 1e-9) || !near(so.I, m.amp, 1e-9)) bad.push(`${tag}: the coil's current ${c.I}, the source's ${so.I}`);
        bad.push(...overprint(s, tag, 1), ...overprint(s, tag, 0));
        {  // the winding: with the current's sign its marks change; on the upright coil out of the picture on the left, on the lying one above (B then points to the right, at the probe)
          const w = ((0.5 * (0.0458 + 0.09)) / 2) * s.sch.pxPerM, v = pull ? [[c.xy[0] - w, c.xy[1]], [c.xy[0] + w, c.xy[1]]] : [[c.xy[0], c.xy[1] - w], [c.xy[0], c.xy[1] + w]], g = [await mark(page, ...v[0]), await mark(page, ...v[1])], sg = Math.sign(m.amp);
          if (W >= 1000 && Math.abs(m.amp) > 0.05 && (g[0] !== -sg || g[1] !== sg)) bad.push(`${tag}: the winding's marks are ${g}`);
          if (pull && !(c.xy[0] < part(s, "U").xy[0] - 0.05 * s.sch.pxPerM)) bad.push(`${tag}: the coil is not on the leg beside its source`);
          const fe = part(s, "Fe"), tip = part(s, "Tp"); if (!!fe !== (core === "bar")) bad.push(`${tag}: the iron bar`); if (!pull && !near((tip.xy[0] - c.xy[0]) / s.sch.pxPerM, 0.075 + 0.01, 4e-4)) bad.push(`${tag}: the probe ${(tip.xy[0] - c.xy[0]) / s.sch.pxPerM} m from the coil's middle`);
          if (pull && bench.gap > 0 && W >= 1000 && !find(s, tr("{d} mm", { d: fmt(1000 * bench.gap, "~g") }), 1)) bad.push(`${tag}: the gap's label among «${say(s, 1)}»`);
          if (W >= 1000 && !find(s, tr("{n} turns", { n: 500 }), 1)) bad.push(`${tag}: the turns' label among «${say(s, 1)}»`);
        }
        if (f === 1) {  // the lines' names in their colours; the yoke's weight at its number; the coil alone, dashed, at its own
          const hue = (msg) => { const w = find(s, tr(msg)); return w ? rgb(w.c) : [0, 0, 0]; };
          if (pull) {
            for (const [msg, of] of [["rising", blue], ["falling", orange], ["backwards", violet]]) if (!of(hue(msg))) bad.push(`${tag}: «${tr(msg)}» is written in ${hue(msg)}`);
            const Q = s.L.plot, y = Q.y1 - Q.dec * Math.log10(1.88 * 9.80665), red = await seen(page, OWN, Array.from({ length: 50 }, (_, q) => [Q.x + Q.dx * (-0.45 + 0.055 * q), y]), "red", 0.6); if (!(red > 0.45)) bad.push(`${tag}: the yoke's weight is not drawn at its 18.4 N (${red.toFixed(2)})`);
            if (!say(s).includes(tr("the yoke's weight, {w} N", { w: fmt(1.88 * 9.80665, ".1f") }))) bad.push(`${tag}: the yoke's weight is not written`);
          } else {
            for (const [msg, of] of core === "bar" ? [["with the iron bar", blue], ["the coil alone, dashed", (z) => !blue(z)]] : [["the coil alone", blue]]) if (!find(s, tr(msg)) || !of(hue(msg))) bad.push(`${tag}: «${tr(msg)}» is written in ${hue(msg)}, among «${say(s).slice(0, 90)}»`);
            const q = bench.currents.map((v, k) => [v, k]).filter(([v]) => v > 0.4 && v < 2.4), rows = s.words[0].filter((w) => Math.abs(w.x1 - (s.L.plot.x + s.L.plot.dx * -0.5 - 6)) < 3).map((w) => [number(w.s), midY(w)]).filter(([v]) => Number.isFinite(v)), hi = rows.reduce((a, r) => (r[0] > a[0] ? r : a)), lo = rows.reduce((a, r) => (r[0] < a[0] ? r : a)), px = (v) => s.L.plot.y1 + (v / hi[0]) * (hi[1] - lo[1]);
            const to = (e) => q.map(([v, k]) => [s.L.plot.x + s.L.plot.dx * v, px(bench.alone[k]) + e]), on = await inked(page, to(0)), off = await inked(page, to(-6)); if (!(on > off + 0.25)) bad.push(`${tag}: the coil alone is not drawn at its numbers (${on.toFixed(2)} beside ${off.toFixed(2)})`);
            if (core === "bar") {  // dashed: along its line ink and gaps take turns; on a phone the two names stand one under the other
              const [a, b] = [1, 2].map((v) => meas.findIndex((z) => near(z.amp, v, 1e-6))).map((k) => [s.L.plot.x + s.L.plot.dx * meas[k].amp, px(bench.alone[k])]), n = Math.round(b[0] - a[0]), cols = [];
              for (let j = 0; j <= n; j++) { const x = a[0] + j, y = a[1] + ((b[1] - a[1]) * j) / n, z = await boxOf(page, OWN, x, y - 1.5, x + 1, y + 1.5); cols.push(Math.min(...z.map((c) => lum(c.slice(2))))); }
              const [dark, pale] = [Math.min(...cols), Math.max(...cols)], share = cols.filter((c) => c < 0.5 * (dark + pale)).length / cols.length; if (!(pale - dark > 60 && share > 0.4 && share < 0.75)) bad.push(`${tag}: the dashes fill ${share.toFixed(2)} of the coil's own line (${dark.toFixed(0)}, ${pale.toFixed(0)})`);
              const [u, w] = ["with the iron bar", "the coil alone, dashed"].map((m) => find(s, tr(m))); if (W < 1000 && !(near(u.x0, w.x0, 1) && w.y0 >= u.y0 + 8)) bad.push(`${tag}: the lines' names at ${u.x0} and ${w.x0}`);
            }
          }
        }
        if (core === "g0" && f === 1) {  // the three ways of the current, each in its own colour where the axes' numbers put it
          const Q = s.L.plot, up = meas.findIndex((q) => near(q.amp, 0.7, 1e-6)), down = meas.findLastIndex((q) => near(q.amp, 0.7, 1e-6)), back = meas.findLastIndex((q) => near(q.amp, -0.3, 1e-6));
          for (const [j, of, name] of [[up, blue, "rising"], [down, orange, "falling"], [back, violet, "backwards"]]) {
            const x = Q.x + Q.dx * meas[j].amp, y = Q.y1 - Q.dec * Math.log10(meas[j].pull), v = await boxOf(page, OWN, x - 2, y - 2.5, x + 2, y + 2.5);
            if (!v.some((q) => of(q.slice(2)))) bad.push(`${tag}: the ${name} current's line is not at ${meas[j].amp} A, ${meas[j].pull} N`);
          }
          // beyond LD's measured loop (from 0.94 A) the line is thin: its ink in a column
          const ink = async (i) => { const up = meas.findIndex((q) => q.amp > 2.49), k = meas.slice(0, up).reduce((a, q, j) => (Math.abs(q.amp - i) < Math.abs(meas[a].amp - i) ? j : a), 0), x = Q.x + Q.dx * meas[k].amp, y = Q.y1 - Q.dec * Math.log10(meas[k].pull); return mean((await boxOf(page, OWN, x - 3, y - 7, x + 3, y + 7)).map((q) => Math.max(0, q[4] - q[2]))); }, [thick, thin] = [await ink(0.75), await ink(1.6)];
          if (!(thin < 0.72 * thick)) bad.push(`${tag}: the line beyond the measured loop has ${thin.toFixed(1)} of ink for ${thick.toFixed(1)} before it`);
        }
        if (f === 0.7) await shot(page, `core_${core}`, W, Hh);
      }
    }
    check(`${T} core: the dot is the reading on the axes' numbers, the yoke's weight decides, the current runs in coil and source`, !bad.length, { bad: bad.slice(0, 8), n: bad.length });
    await close(P, `${T} core`, W);
  }
  if (want("lab")) {
    const lab = screen("lab"), P = await open(W, Hh, "lab"), { page } = P, bad = [], fit = [];
    const go = async (k) => { await page.locator(".dm-screen:not([hidden]) .dm-steps button").nth(k).click(); const m = ["needle", "balance", "pieces", "coil_lab", "coil_magnet"][k]; await page.waitForFunction(([sel, m]) => { const c = document.querySelector(sel); return c && c.__layout && c.__layout.mode === m; }, [OWN, m], { timeout: 120000 }); };
    const frame = async (i) => { await scrub(page, i); return snap(page); };
    // the arrow of a force beside a magnet: orange above its foot (up) or below it
    const updown = async (s, id) => { const q = part(s, id); if (!q || !q.dirXY) return 0; const v = (await boxOf(page, SCH, q.xy[0] - 6, q.xy[1] - 60, q.xy[0] + 6, q.xy[1] + 60)).filter((z) => orange(z.slice(2))); return v.length > 6 ? -Math.sign(mean(v.map((z) => z[1])) - q.xy[1]) : 0; };
    for (let k = 0; k < lab.steps.length; k++) {
      if (process.env.LAB_PARTS && !process.env.LAB_PARTS.split(",").includes(String(k))) continue;
      const st = lab.steps[k], C = st.controls; await go(k); await settle(page, 400);
      if (k === 0) for (const [way, I] of [["over", 3], ["over", -5], ["under", 2], ["across", 2], ["lead_under", 3], ["lead_under", 1], ["beside", -3], ["beside", 5], ["beside", 1]]) {
        const { meas, bench } = await point(page, LABPT, C, { wire: way, amps: I });
        const i = meas.length - 1, s = await frame(i); bad.push(...(await needle(page, s, meas[i], { ...bench, way })).map((x) => `part 1 ${way} ${I} A: ${x}`), ...outside(s, "part 1"));
      }
      if (k === 1) for (const [poles, hold, material] of [["attract", "held", "alnico"], ["repel", "held", "alnico"], ["attract", "loose", "alnico"], ["attract", "no_ballast", "ndfeb"], ["repel", "held", "ndfeb"]]) {
        const { meas, bench } = await point(page, LABPT, C, { poles, hold, material }); let base = null;
        await frame(meas.length - 1);  // (at 50 mm nothing has jumped: the block's place)
        for (const f of [1, 0.5, 0]) {
          const i = Math.round(f * (meas.length - 1)), s = await frame(i), m = meas[i], tag = `part 2 ${poles} ${hold} at ${m.gap} mm`, up = m.state === 1, d = part(s, "d"), b = part(s, "B");
          if (s.warn) bad.push(`${tag}: ${s.warn}`);
          if (m.shown !== null && !near(number(b.shown), m.shown, 0.006)) bad.push(`${tag}: the display says ${b.shown} for ${m.shown}`);
          if (up ? d || part(s, "F1") : !near(d.length_m, 0.001 * m.gap, 1e-6)) bad.push(`${tag}: the gap ${JSON.stringify(d)}`);
          // the words of what happened, with the pull that did it; the force has no number after it
          const F = up ? fmt(bench.lift[i], ".3g") : "", want_ = up ? tr(hold === "loose" ? "The lower magnet has jumped to the upper one ({F} N lifted it): the balance shows its weight less." : "The pull ({F} N) has lifted the block off the pan: the balance shows all that stood on it less.", { F }) : m.state === 2 ? tr("Overload: the push and the load are over 2000 g.") : "";
          if (s.note !== want_) bad.push(`${tag}: says «${s.note}», state ${m.state}`); if (up !== (m.force === null) || (up && !(bench.lift[i] > (hold === "loose" ? 0.3 : 5)))) bad.push(`${tag}: the force ${m.force}, lifted by ${bench.lift && bench.lift[i]}`);
          bad.push(...overprint(s, tag));
          {  // what stands on the pan and what has left it: the block goes up with a magnet fastened to it, the ballast is there only where it is said
            const [bl, wd, m1] = ["Bl", "Wd", "M1"].map((id) => part(s, id)), z = (m1.xy[1] - wd.xy[1]) / -s.sch.pxPerM, lift = (b.xy[1] - wd.xy[1]) / s.sch.pxPerM; base ??= lift;
            if (!!bl !== (hold !== "no_ballast")) bad.push(`${tag}: the ballast is ${bl ? "" : "not "}drawn`);
            if (!near(z, 0.05 + 0.03 + (up && hold === "loose" ? 0.001 * m.gap : 0), 6e-4)) bad.push(`${tag}: the lower magnet ${z} m over the block's middle`);
            if (!near(lift - base, up && hold !== "loose" ? 0.001 * m.gap : 0, 6e-4)) bad.push(`${tag}: the block ${1e3 * (lift - base)} mm above its place`);
            const f1 = part(s, "F1"); if (f1 && f1.v && !(near(f1.xy[1], m1.xy[1], 2) && f1.xy[0] < m1.xy[0])) bad.push(`${tag}: the force's arrow does not stand at the lower magnet`);
          }
          const [lo, hi] = [part(s, "M1"), part(s, "M2")], len = (lo.xy[1] - hi.xy[1]) / s.sch.pxPerM; if (!near(len, 0.06 + (up ? 0 : 0.001 * m.gap), 6e-4)) bad.push(`${tag}: the magnets' middles ${1e3 * len} mm apart`);
          // the N halves dark: the lower magnet's N is up; the upper one shows its S when they pull
          const q = 0.02 * s.sch.pxPerM, v = (await spots(page, SCH, [[lo.xy[0] - 5, lo.xy[1] - q], [lo.xy[0] - 5, lo.xy[1] + q], [hi.xy[0] - 5, hi.xy[1] - q], [hi.xy[0] - 5, hi.xy[1] + q]])).map(lum);
          if (!(v[0] < v[1] - 30) || !(poles === "attract" ? v[2] < v[3] - 30 : v[3] < v[2] - 30)) bad.push(`${tag}: the poles are drawn ${v.map(Math.round)}`);
          if (!up && Math.abs(m.force) > 0.8 && (await updown(s, "F1")) !== Math.sign(m.force)) bad.push(`${tag}: the force ${m.force} N is drawn the other way`);
          if (!up && Math.sign(m.force) !== (poles === "attract" ? 1 : -1)) bad.push(`${tag}: the force ${m.force}`);
          if (s.noteBox && hit(s.noteBox, s.schBox) && W < 1000) bad.push(`${tag}: the note lies on the bench`);
          if (f === 0) await shot(page, `lab2_${poles}_${hold}`, W, Hh);
        }
      }
      if (k === 2) for (const [piece, material] of [["one", "alnico"], ["half", "alnico"], ["side2", "alnico"], ["flat2", "alnico"], ["opposite2", "alnico"]]) {
        const { meas, bench } = await point(page, LABPT, C, { piece, material });
        for (const f of [0, 1]) {
          const i = Math.round(f * (meas.length - 1)), s = await frame(i), m = meas[i], M = cardMap(s), tag = `part 3 ${piece} at ${m.dist} mm`, text = s.L.labels.map((l) => l.text).join(" ");
          bad.push(...outside(s, tag), ...overprint(s, tag, 0), ...letters(s, bench, M, tag)); if (!!find(s, "×2") !== (piece === "flat2")) bad.push(`${tag}: two bars one on the other are ${piece === "flat2" ? "not " : ""}marked ×2`);
          const words = m.shown === null ? tr("The Hall probe, {d} mm beyond the end: over ±10 mT", { d: fmt(m.dist, "~g") }) : tr("The Hall probe, {d} mm beyond the end: {b} mT", { d: fmt(m.dist, "~g"), b: fmt(m.shown, ".3f") }), beside = tr("along the axis; across it B is {b} mT, which this probe does not feel", { b: fmt(m.across, ".3g") });
          if (!text.includes(words) || text.includes(beside) !== (piece === "opposite2")) bad.push(`${tag}: «${text}» for «${words}»`);
          const right = Math.max(...bench.bars.map((b) => b.c[0] + b.L / 2));
          if (!near((s.L.hall[0] - M.X(right)) / M.k, 1e-3 * m.dist, 2e-4)) bad.push(`${tag}: the probe ${(s.L.hall[0] - M.X(right)) / M.k} m beyond the end`);
          const v = (await spots(page, OWN, [[s.L.hall[0] + 1.5, s.L.hall[1]], [s.L.hall[0] + 20, s.L.hall[1]]])); if (!(v[0][0] - v[0][2] > 60 && v[1][2] - v[1][0] > 60)) bad.push(`${tag}: no probe there ${v}`);
          const nums = (text.match(/[\d.,]+\d/g) || []).map(number); if (m.shown === null ? !text.includes("±10") : !nums.some((z) => near(z, m.shown, 6e-4))) bad.push(`${tag}: «${text}» for ${m.shown}`);
          if (f === 1) await shot(page, `lab3_${piece}`, W, Hh);
        }
      }
      if (k === 3) {
        for (const [probe, where] of [["tangential", "middle"], ["raw", "end"], ["tilt30", "middle"]]) {
          const { meas, bench } = await point(page, LABPT, C, { probe, spot: where }), i = meas.length - 1, s = await frame(i), m = meas[i], tag = `part 4 ${probe} ${where}`, G = s.L.coil, text = say(s);
          bad.push(...outside(s, tag), ...overprint(s, tag, 0), ...(await coil(s, m.amp, { ...bench, now: m.B }, tag, page))); const says = await page.evaluate((q) => document.querySelector(q).__display, OWN); if (!near(number(says), m.shown, 6e-4)) bad.push(`${tag}: the display says «${says}» for ${m.shown}`);
          if (!near(G.X, G.x0 + 0.01 * G.k * m.x, 0.6)) bad.push(`${tag}: the probe is not at ${m.x} cm`);
          if (!text.includes(tr(probe === "raw" ? "Hall probe, not zeroed" : "Hall probe, zeroed without the current")) || text.includes(tr(probe === "raw" ? "Hall probe, zeroed without the current" : "Hall probe, not zeroed"))) bad.push(`${tag}: «${text}»`);
          const t = (probe === "tilt30" ? 30 : 0) * DEG, c = [Math.cos(t), -Math.sin(t)], n = [Math.sin(t), Math.cos(t)], at = (u, v) => [G.X + u * c[0] + v * n[0], G.y + u * c[1] + v * n[1]], l = 0.035 * G.k, h = Math.max(4, 0.006 * G.k);  // u along the stem, v across it, downwards
          const stem = await seen(page, OWN, [0.75, 0.85, 0.95].flatMap((f) => [-0.2, 0.2].map((e) => at(f * l, e * h))), "probe", 0.6); if (!(stem > 0.8)) bad.push(`${tag}: the probe's stem is not turned by ${(t / DEG).toFixed(0)}° (${stem.toFixed(2)})`);
          const [up, on] = [await seen(page, OWN, [at(2, -h / 2 - 11), at(2, -h / 2 - 15)], "dark", 1.2), await seen(page, OWN, [at(6, -h / 2 - 7), at(12, -h / 2 - 7)], "dark", 1.2)]; if (!(probe === "tangential" ? up > on : on > up)) bad.push(`${tag}: the way the probe feels is drawn ${up > on ? "across" : on > up ? "along" : "nowhere along or across"} its stem (${up}, ${on})`);
        }
        const { meas, bench } = await point(page, LABPT, C, { probe: "good", spot: "middle" });
        for (const f of [0.2, 1]) { const i = Math.round(f * (meas.length - 1)), s = await frame(i), m = meas[i], tag = `part 4 at ${m.amp} A`; bad.push(...outside(s, tag), ...(await coil(s, m.amp, { ...bench, now: m.B }, tag, page))); const says = await page.evaluate((q) => document.querySelector(q).__display, OWN); if (!near(number(says), m.shown, 6e-4)) bad.push(`${tag}: the display says «${says}» for ${m.shown}`); }
        await shot(page, "lab4", W, Hh);
      }
      if (k === 4) for (const [setup, pole, coil_] of [["n42", "n", "562_14"], ["n42", "s", "562_15"], ["loose", "n", "562_14"], ["iron20", "n", "562_14"], ["alnico", "n", "562_13"]]) {
        const { meas, bench } = await point(page, LABPT, C, { setup, pole, coil: coil_ });
        for (const f of [0, 0.7, 1]) {
          const i = Math.round(f * (meas.length - 1)), s = await frame(i), m = meas[i], tag = `part 5 ${setup} ${pole} at ${m.amp} A`, up = m.state === 1, b = part(s, "B"), mag = part(s, "M"), L = part(s, "L");
          if (s.warn) bad.push(`${tag}: ${s.warn}`);
          if (!near(number(b.shown), m.shown, 0.006)) bad.push(`${tag}: the display says ${b.shown} for ${m.shown}`);
          if (s.note !== (up ? tr("The magnet has jumped into the coil ({F} N lifted it): the balance shows its weight less.", { F: fmt(bench.lift[i], ".3g") }) : "") || (up && part(s, "F")) || up !== (m.force === null)) bad.push(`${tag}: says «${s.note}», state ${m.state}, the force ${m.force}`);
          bad.push(...overprint(s, tag)); if (!find(s, tr("{n} turns", { n: { "562_13": 250, "562_14": 500, "562_15": 1000 }[coil_] }), 1)) bad.push(`${tag}: the turns' label among «${say(s, 1)}»`);
          {  // a cylinder of 30 mm or the bar of 60 mm: a pole's colour 24 mm from the middle
            const z = (await spots(page, SCH, [-1, 1].map((f) => [mag.xy[0] - 0.0055 * s.sch.pxPerM, mag.xy[1] + f * 0.024 * s.sch.pxPerM]))).map(lum), is = (z[1] - z[0]) * (pole === "n" ? 1 : -1) > 75; if (is !== (setup === "alnico")) bad.push(`${tag}: the magnet's length (${z.map(Math.round)} 24 mm from its middle)`);
          }
          if (!up && setup !== "iron20" && Math.abs(m.amp) > 0.4 && Math.sign(m.force) !== Math.sign(m.amp) * (pole === "n" ? 1 : -1)) bad.push(`${tag}: the force ${m.force}`);
          if (!up && Math.abs(m.force) > 0.2 * (bench.end === null ? 1 : 5) && (await updown(s, "F")) !== Math.sign(m.force)) bad.push(`${tag}: the force ${m.force} N is drawn the other way`);
          // the drawn winding against the force: a coil pulls a north pole that looks up at it when its field points up, that is
          // when its current comes out of the picture on the left and goes in on the right (a turn seen from above: counterclockwise)
          if (Math.abs(m.amp) > 0.4) {
            const w = (0.5 * (0.0458 + 0.09)) / 2 * s.sch.pxPerM, g = [await mark(page, L.xy[0] - w, L.xy[1]), await mark(page, L.xy[0] + w, L.xy[1])];
            if (g[0] !== -Math.sign(m.amp) || g[1] !== Math.sign(m.amp)) bad.push(`${tag}: the winding's marks are ${g}`);
          }
          const v = (await spots(page, SCH, [-1, 1].map((f) => [mag.xy[0] - 0.0055 * s.sch.pxPerM, mag.xy[1] + f * 0.0085 * s.sch.pxPerM]))).map(lum); if (!((v[1] - v[0]) * (pole === "n" ? 1 : -1) > 30)) bad.push(`${tag}: the magnet's poles ${v.map(Math.round)}`);
          if (!near((mag.xy[1] - L.xy[1]) / s.sch.pxPerM, up ? 0 : bench.z, 6e-4)) bad.push(`${tag}: the magnet ${(mag.xy[1] - L.xy[1]) / s.sch.pxPerM} m under the coil's middle`);
          const fe = part(s, "Fe"); if ((fe === null || fe === undefined) !== (bench.end === null)) bad.push(`${tag}: the iron bar`); else if (fe && !near((mag.xy[1] - fe.xy[1]) / s.sch.pxPerM, 0.015 + bench.end + 0.075, 8e-4)) bad.push(`${tag}: the iron bar's end`);
          if (f === 1) await shot(page, `lab5_${setup}_${pole}`, W, Hh);
        }
      }
      // the plot under the table: the part's fits to choose from; none where the part names none
      const plot = st.plot, fits = plot.fits && plot.fits.length ? plot.fits : [plot.fit].filter(Boolean), max = await page.evaluate(() => Number(document.querySelector(".dm-screen:not([hidden]) .dm-timeline").max));
      for (const f of [0.55, 0.65, 0.8, 1]) { await scrub(page, Math.round(f * max)); await page.locator(".dm-measure").evaluate((e) => e.click()); await settle(page, 250); }
      const w = await page.evaluate((name) => { const S = document.querySelector(".dm-screen:not([hidden])"), q = S.querySelector(`.dm-work select[aria-label="${name}"]`); return { rows: window.__lfLab.rows().length, choices: q ? q.options.length : null, chosen: q ? q.value : null, line: !!window.__lfLab.fit() }; }, tr("fit"));
      if (w.rows < 1 || (fits.length ? w.choices !== fits.length || !fits.includes(w.chosen) : w.choices !== null || w.line)) fit.push({ part: st.id, fits, ...w });
      await shot(page, `lab${k + 1}_table`, W, Hh);
    }
    check(`${T} lab: poles, gap, force, jump, probe and display drawn as read`, !bad.length, { bad: bad.slice(0, 10), n: bad.length });
    check(`${T} lab: a fit where the part names one, none where it does not`, !fit.length, { fit });
    await close(P, `${T} lab`, W);
  }
  if (want("watch")) for (const rec of ["oersted", "lets_go"]) {
    const P = await open(W, Hh, "watch"), { page } = P, bad = [];
    if (rec !== "oersted") await page.locator(".dm-screen:not([hidden]) .dm-more").selectOption({ value: rec }).catch(() => page.locator(".dm-screen:not([hidden]) .dm-more").selectOption({ index: 1 }));
    await page.waitForFunction((r) => window.__lfWatch && window.__lfWatch.rec() === r && window.__lfWatch.state.story, rec, { timeout: 60000 }); await settle(page, 400);
    const spec = viz.recordings.find((r) => r.id === rec), range = await page.evaluate(() => Number(document.querySelector(".dm-screen:not([hidden]) .dm-timeline").max));
    let n = 0, at0 = null; const told = new Set(), falls = new Set();
    for (let i = 0; i <= 48; i++) {
      await scrub(page, Math.round((i / 48) * range)); const s = await snap(page), cap = s.caption; if (!s.L || !s.L.mode) { bad.push(`nothing drawn at ${i}/48`); continue; } n++;
      const text = await page.evaluate(() => window.__lfWatch.caption()); told.add(text);
      const here = s.L.labels.map((b) => ({ l: s.own.l + b.x, t: s.own.t + b.y, r: s.own.l + b.x + b.w, b: s.own.t + b.y + b.h, text: b.text })).filter((b) => hit(b, cap)).map((b) => b.text);
      if (here.length) bad.push(`${i}/48: the caption covers «${here.slice(0, 3)}»`);
      if (s.warn) bad.push(`${i}/48: ${s.warn}`);
      if (W >= 1000) bad.push(...outside(s, `${i}/48`).filter((x) => rec === "oersted" || /outside/.test(x)));
      if (rec === "oersted") {  // the wire's field turns the needle to the side of I × r, long after the current was switched
        const way = s.L.way, I = s.L.I, phi = part(s, "Nd").phi / DEG, B = wireField(way === "across" ? "across" : way, I); if (!near(phi, s.L.phi, 0.6)) bad.push(`${i}/48: drawn at ${phi}°, computed ${s.L.phi}°`);
        const g = await crossOrDot(page, OWN, ...s.L.side.wire, Math.max(6, (s.L.side.k * 0.004) / 2)); if (g !== Math.sign(I)) bad.push(`${i}/48: ${I} A drawn ${g}`); void B;
        bad.push(...(await sideView(page, s, { phi }, { way, I, d: 0.03, L: 0.05, wire_d: 0.004, watch: true }, s.L.phone)).map((x) => `${i}/48: ${x}`), ...overprint(s, `${i}/48`, 1, swings), ...overprint(s, `${i}/48`, 0));
      } else {
        // the yoke under the core by its gap and by its fall; «hangs» or «the stand carries it» until it falls, «fallen» after it
        const y = part(s, "Y"), u = part(s, "U"), far = (y.xy[1] - u.xy[1]) / s.sch.pxPerM - s.L.gap - s.L.drop, up = [tr("the yoke hangs"), tr("the stand still carries the yoke")].includes(s.note); if (at0 === null) at0 = far;
        if (s.L.drop > 0 === up) bad.push(`${i}/48: fallen by ${s.L.drop} m and says «${s.note}»`); if (!near(far, at0, 1.2e-3)) bad.push(`${i}/48: the yoke is drawn ${far - at0} m from its place`);
        if (s.L.drop > 0) falls.add(s.L.gap);
        // the stand holds the yoke, then goes down by 40 mm; the paper goes with the yoke; «fallen» at the current of the caption; the graph is this gap's own
        const st = part(s, "St"), pp = part(s, "Pp"), low = (st.xy[1] - y.xy[1]) / s.sch.pxPerM, held = s.note === tr("the stand still carries the yoke"); if (!near(low, 0.03 + (held ? 0 : 0.04 - s.L.drop), 1.2e-3)) bad.push(`${i}/48: the stand's middle ${low} m under the yoke's, «${s.note}»`);
        if (pp && !near((y.xy[1] - pp.xy[1]) / s.sch.pxPerM, 0.02 + s.L.gap / 2, 1.2e-3)) bad.push(`${i}/48: the paper ${(y.xy[1] - pp.xy[1]) / s.sch.pxPerM} m over the yoke's middle`); if (!!pp !== s.L.gap > 0) bad.push(`${i}/48: the paper`);
        const at = { 0: [-60, 200], 0.0001: [-21, 34.2], 0.0005: [137, 2.27] }[s.L.gap], Q = s.L.plot; if (!at) bad.push(`${i}/48: a gap of ${s.L.gap}`); else {
          if (s.L.drop > 0 && s.note !== tr("fallen at {i} mA", { i: fmt(at[0], ".0f") })) bad.push(`${i}/48: says «${s.note}» for ${at[0]} mA`);
          const v = await boxOf(page, OWN, Q.x - 1.5, Q.y1 - Q.dec * Math.log10(at[1]) - 3, Q.x + 1.5, Q.y1 - Q.dec * Math.log10(at[1]) + 3); const free = !s.L.dot || Math.hypot(Q.x - s.L.dot[0], Q.y1 - Q.dec * Math.log10(at[1]) - s.L.dot[1]) > 9; if (free && !v.some((q) => orange(q.slice(2)) || violet(q.slice(2)))) bad.push(`${i}/48: the graph does not cross 0 A at ${at[1]} N`);
        }
        bad.push(...overprint(s, `${i}/48`), ...overprint(s, `${i}/48`, 0));
      }
      if (i % 12 === 5) await shot(page, `watch_${rec}_${i}`, W, Hh);
    }
    if (rec === "lets_go" && falls.size !== 3) bad.push(`the yoke fell at ${falls.size} of its three gaps`);
    const caps = spec ? spec.captions.length : 0;
    check(`${T} watch ${rec}: ${told.size} captions, none covers a label, the picture as computed`, n === 49 && told.size >= Math.min(8, caps || 8) && !bad.length, { n, seen: told.size, bad: bad.slice(0, 8) });
    await close(P, `${T} watch ${rec}`, W);
  }
  // every screen and every part of the lab computed live: a run is made and drawn
  if (want("live") && process.env.LIVE && W >= 1000) {
    const jobs = [...viz.screens.filter((s) => s.kind !== "lab").map((s) => [s.id, null]), ...screen("lab").steps.map((_, k) => ["lab", k])];
    for (const [id, k] of jobs) {
      const P = await open(W, Hh, id), { page } = P, t0 = Date.now(), tag = `${T} live ${id}${k === null ? "" : ` part ${k + 1}`}`;
      await page.waitForFunction((sel) => { const c = document.querySelector(sel); return c && c.__layout && c.__layout.mode; }, OWN, { timeout: 120000 });
      if (k !== null) { await page.locator(".dm-screen:not([hidden]) .dm-steps button").nth(k).click(); await settle(page, 800); }
      for (let q = 0; q < 24 && !/[?&]id=/.test(page.url()); q++) { await page.locator(".dm-live").evaluate((e) => e.click()); await page.waitForURL(/[?&]id=/, { timeout: 5000 }).catch(() => {}); }
      const drawn = await page.waitForFunction(() => [...document.querySelectorAll("canvas.s29-canvas")].some((c) => c.__layout && c.__layout.mode), null, { timeout: 150000 }).then(() => true, () => false), secs = (Date.now() - t0) / 1000;
      await settle(page, 1500);
      const mode = await page.evaluate(() => ([...document.querySelectorAll("canvas.s29-canvas")].map((c) => c.__layout && c.__layout.mode).find(Boolean)) || ""), errs = P.errs.filter((e) => !e.includes("409"));
      check(`${tag}: ${mode}, drawn after ${secs.toFixed(0)} s`, drawn && mode && /[?&]id=/.test(page.url()) && !errs.length, { url: page.url(), errs });
      await shot(page, `live_${id}${k === null ? "" : k + 1}`, W, Hh);
      const run = new URL(page.url()).searchParams.get("id"); await P.ctx.close();
      if (run) await fetch(`${base}/api/runs/${run}`, { method: "DELETE" });
    }
  }
}
await br.close();
console.log(failed ? `${failed} failed` : "all passed");
process.exit(failed ? 1 : 0);
