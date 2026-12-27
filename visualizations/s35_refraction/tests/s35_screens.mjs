// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S35's screens in a browser (design lfphys/sources/explore_AB3_2026-12-25_design.md Part A; step W35), in the language
// of LFVIZ_LANG (en by default), at every viewport size given (1280x800 and 390x844 by default). What the view drew
// where comes from its canvas's `__layout` (s35_refraction/web/view.js):
//  - Watch: no caption covers a label; on the turning disc «no refracted ray» stands at the last caption and at none
//    before it; the flash's rays grow, then the far end's light is written, and its clock agrees with the light's front;
//  - «On the disc», every block, way and light: the lamp on the scale's edge, at the left whatever way the disc is
//    turned, before the block's true side; the drawn light comes from the lamp to the disc's centre; the coloured
//    stretch's middle on the scale is the reading; past the critical angle the readout says «no refracted ray», no
//    refracted stretch is drawn, and the light that the round face sent back is named where it runs, never on the
//    refracted light's side; an acrylic piece says on the picture that its light is «at most», the others do not;
//  - Lab part 1 with the light 5 mm off: the drawn light meets the flat face 5 mm from the centre; every part's plot has
//    the fits that the part names, part 3 (light against the angle) none;
//  - «Plate and prism»: the shift drawn is the reading, to the drawing's scale; «Into water and glass», «Light guide»,
//    «Bent fibre»: every label inside the canvas, the far end's light as read, guided light in the core and other light
//    out of it, the measured point drawn where it was measured (6 mm) and at its value;
//  - on a phone: the readouts under the view; every screen: no horizontal scroll, no page error; screenshots.
// What the canvas itself shows is read from its pixels («the picture is the reading's …»: a drawing whose numbers are
// right and whose picture is wrong fails here): the scale's numbers and the normal, which side of the disc the block is
// on, each stretch, share and mark of the critical angle; the water beyond a face, the shares and their arrows; the
// eye's direction and the images' names; the bar, what lies about it, the fibre's outer and inner angle, its cone and
// its curve; the turn's red part, the lost light's colour, the curves' colours, the measured point's standard deviation;
// the sheet's block where the light bends, its outline, the arcs of both angles.
// Run against a PRIVATE server (never the shared one on 8479) with S35's recordings and atlases built by the code under
// test, with this file and tests/browser/lfi18n.mjs copied beside it:
//   sh -c "cp /t/lfi18n.mjs /v/s35_refraction/tests/s35_screens.mjs /pw/ && node /pw/s35_screens.mjs 8735 [sizes] [screens]"
// VIEW_JS=<file>: that file is served as the world's view.js (a broken drawing must fail here: the mutants).
// Prints one JSON line per check and "all passed" or the number failed (exit code 1).
import { chromium } from "playwright";
import { mkdirSync, readFileSync } from "node:fs";
import { LANG, inLang, loadI18n } from "./lfi18n.mjs";

const port = process.argv[2] || "8735";
const SIZES = (process.argv[3] || "1280x800,390x844").split(",").map((s) => s.split("x").map(Number));
const ONLY = process.argv[4] ? process.argv[4].split(",") : null;
const WORLD = "s35_refraction", base = `http://127.0.0.1:${port}`, SHOTS = process.env.SHOTS || "/pw/shots";
const VIEW = process.env.VIEW_JS ? readFileSync(process.env.VIEW_JS, "utf8") : null;
mkdirSync(SHOTS, { recursive: true });
let failed = 0;
const check = (name, ok, info = {}) => { if (!ok) failed++; console.log(JSON.stringify({ check: `${LANG} ${name}`, ok: !!ok, ...(ok ? {} : info) })); };
const settle = (page, ms = 150) => page.evaluate((m) => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, m)))), ms);
const { t: tr } = await loadI18n(base);
const viz = await (await fetch(`${base}/api/viz/${WORLD}`)).json();
const screen = (id) => viz.screens.find((s) => s.id === id);
const want = (id) => !ONLY || ONLY.includes(id);
const NONE = tr("no refracted ray"), BACK = tr("sent back by the round face");
const LEFT = ["{name}; its absorption is left out: the light that went through it is at most as written", "{name}; the light: at most (absorption left out)"].map((k) => tr(k, { name: "" }));
// acrylic and nothing else says on the picture that its light is an upper bound
const bound = (s, acrylic) => (s.L.labels.filter((b) => LEFT.some((x) => b.text.endsWith(x))).length === (acrylic ? 1 : 0) ? [] : ["the acrylic's «at most» is missing or stands at another piece"]);

const snap = (page) => page.evaluate(() => {
  const box = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return b.width && b.height ? { l: b.left, t: b.top, r: b.right, b: b.bottom } : null; };
  const S = document.querySelector(".dm-screen:not([hidden])"), c = S.querySelector(".dm-stage canvas"), cap = S.querySelector(".dm-caption");
  return { cv: box(c), L: c && c.__layout ? JSON.parse(JSON.stringify(c.__layout)) : null, caption: cap && !cap.hidden ? box(cap) : null,
    readouts: box(S.querySelector(".dm-stage > .dm-readouts")), W: innerWidth, sw: document.documentElement.scrollWidth };
});
const hit = (a, b) => !!(a && b && a.l < b.r - 0.5 && b.l < a.r - 0.5 && a.t < b.b - 0.5 && b.t < a.b - 0.5);
// the labels out of the canvas, and those that lie on one another (the scales' whole numbers aside)
const outside = (s) => {
  if (!s.L || !s.L.labels) return ["no layout"];
  const bad = s.L.labels.filter((b) => b.x < -1 || b.y < -1 || b.x + b.w > s.L.w + 1 || b.y + b.h > s.L.h + 1).map((b) => `${b.text} is outside`);
  const a = s.L.labels.filter((b) => !/^\d+$/.test(b.text));
  for (let i = 0; i < a.length; i++) for (let j = 0; j < i; j++) {
    const w = Math.min(a[i].x + a[i].w, a[j].x + a[j].w) - Math.max(a[i].x, a[j].x), h = Math.min(a[i].y + a[i].h, a[j].y + a[j].h) - Math.max(a[i].y, a[j].y);
    if (w > 2 && h > 3) bad.push(`${a[j].text} under ${a[i].text}`);
  }
  return bad;
};
const said = (s, text) => s.L.labels.filter((b) => b.text === text).length;
const num = (x) => { const m = /^\s*([\d.,]+)\s*%?\s*$/.exec(x.replace(/\u00a0|\u202f/g, " ")); return m ? Number(m[1].replace(",", ".")) : null; };
const near = (a, b, tol) => a !== null && b !== null && Math.abs(a - b) <= tol;

const br = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
async function open(W, H, id) {
  const ctx = await br.newContext({ viewport: { width: W, height: H } }), page = await ctx.newPage(), errs = [];
  if (VIEW) await page.route((u) => u.pathname.includes(WORLD) && u.pathname.endsWith("view.js"), (r) => r.fulfill({ contentType: "text/javascript", body: VIEW }));
  page.on("pageerror", (e) => errs.push(e.message.slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errs.push("console: " + m.text().slice(0, 200)); });
  await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=${id}`));
  await page.waitForFunction((sc) => { const e = document.querySelector(`.dm-screen[data-screen="${sc}"]`); return e && !e.hidden; }, id, { timeout: 60000 });
  return { ctx, page, errs };
}
async function close({ ctx, page, errs }, tag, W) {
  const s = await snap(page);
  check(`${tag}: no horizontal scroll`, s.sw <= s.W, { scrollWidth: s.sw, width: s.W });
  if (W < 1000) check(`${tag} (phone): the readouts lie under the view, not over it`, !s.readouts || !hit(s.readouts, s.cv), { readouts: s.readouts, cv: s.cv });
  check(`${tag}: no page error`, errs.length === 0, { errs: errs.slice(0, 3) });
  await ctx.close();
}
const scrub = async (page, i) => { await page.evaluate((v) => { const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); s.value = v; s.dispatchEvent(new Event("input")); }, i); await settle(page, 60); };
const pick = async (page, ctl, v) => {
  const id = ctl.param || ctl.id, at = `.dm-screen:not([hidden]) .dm-ctl[data-param="${id}"]`, i = ctl.values.indexOf(v);
  const seg = page.locator(`${at} .dm-ctl-seg button[data-value='${JSON.stringify(v)}']`), det = page.locator(`${at} .dm-detent`);
  if (await seg.count()) await seg.evaluate((e) => e.click());
  else if (await det.count()) await det.nth(i).evaluate((e) => e.click());
  else await page.locator(`${at} select`).selectOption({ index: i });
};
// a point of an Explore screen: its positions' readings
async function point(page, sc, vals) {
  const X = `(window.__lfExplore || {})[${JSON.stringify(sc.id)}]`;
  await page.waitForFunction(`${X} && ${X}.point()`, null, { timeout: 120000 });
  for (let i = 0; i < vals.length; i++) await pick(page, sc.controls[i], vals[i]);
  const all = sc.controls.map((c, i) => `${X}.point().values[${JSON.stringify(c.param || c.id)}] === ${JSON.stringify(vals[i])}`).join(" && ");
  await page.waitForFunction(`${X}.point() && ${all}`, null, { timeout: 120000 });
  await settle(page, 150);
  return page.evaluate(`${X}.point().W.frames.map((f) => f.meta.meas)`);
}
// a column of the drawing's pixels at x (CSS px): [[y, red, green, blue], …]
const column = (page, x) => page.evaluate((x) => {
  const c = document.querySelector(".dm-screen:not([hidden]) .dm-stage canvas"), d = c.width / c.clientWidth;
  const p = c.getContext("2d").getImageData(Math.floor(x * d), 0, 1, c.height).data;
  return Array.from({ length: c.height }, (_, j) => [(j + 0.5) / d, p[4 * j], p[4 * j + 1], p[4 * j + 2]]);
}, x);
const RED = ([, r, , b]) => r - b > 60, BLUE = ([, r, , b]) => b - r > 60;
// whether a dashed line stands at x of a chart's box: about half the rows there differ from those beside it
async function cursorAt(page, x, [, y0, , h]) {
  const [a, l, r] = [await column(page, x), await column(page, x - 4), await column(page, x + 4)], rows = a.map((_, j) => j).filter((j) => a[j][0] > y0 + 40 && a[j][0] < y0 + h - 40);
  const far = (p, q) => Math.abs(p[1] - q[1]) + Math.abs(p[2] - q[2]) + Math.abs(p[3] - q[3]) > 40;
  return rows.filter((j) => far(a[j], l[j]) && far(a[j], r[j])).length / rows.length > 0.2;
}
const readout = async (page, id) => (await page.locator(`.dm-screen:not([hidden]) [data-readout="${id}"]`).innerText()).replace(/\s+/g, " ");
const shot = (page, name, W, H) => page.screenshot({ path: `${SHOTS}/s35_${name}_${LANG}_${W}x${H}.png`, fullPage: W < 1000 });

// what the disc shows at a position: the faults
function disc(s, m, b) {
  const bad = [], L = s.L, M = L.map, into = b.way === "into", r = b.rho * M.k;
  const [lx, ly] = [L.lamp[0] - M.cx, M.cy - L.lamp[1]], [fx, fy, gx, gy] = L.first || [0, 0, 0, 0];
  if (!b.off && !near(Math.hypot(lx, ly), r, 1)) bad.push(`the lamp ${Math.hypot(lx, ly) / M.k} mm from the centre`);
  const side = lx * M.ez[0] + ly * M.ez[1];  // > 0: on the round side
  if (Math.abs(side) > 0.05 * r && side > 0 === into) bad.push("the lamp is before the wrong side of the block");
  if (Math.hypot(fx - L.lamp[0], fy - L.lamp[1]) > 2) bad.push("the drawn light does not come from the lamp");
  if (b.turns && !(lx < 0 && Math.abs(ly) < 1)) bad.push(`the disc turns, the lamp does not: it stands at ${Math.round(lx)}, ${Math.round(ly)}`);
  if (into && !near(Math.hypot(gx - M.cx, gy - M.cy), b.off * M.k, 0.03 * M.k + 0.8)) bad.push(`the light meets the flat face ${Math.hypot(gx - M.cx, gy - M.cy) / M.k} mm from the centre`);
  for (const [q, v] of [[0, m.refr], [1, m.refl]]) if (v === null ? L.spots[q] !== null : !near(L.spots[q], v, 1e-3)) bad.push(`the scale: ${L.spots[q]} for ${v}`);
  if (said(s, NONE) !== (m.refr === null ? 1 : 0)) bad.push(`«${NONE}» ${said(s, NONE)} times`);
  // the coloured stretches where the readings are: the refracted light across the flat face, the reflected on the lamp's side
  for (const [q, v, z] of [[0, m.refr, into ? 1 : -1], [1, m.refl, into ? -1 : 1]]) {
    if (v === null || !L.at || !L.at[q]) continue;
    const a = (v * Math.PI) / 180, X = Math.sin(a) * M.ex[0] + z * Math.cos(a) * M.ez[0], Y = Math.sin(a) * M.ex[1] + z * Math.cos(a) * M.ez[1];
    if (Math.hypot(L.at[q][0] - M.cx - r * X, L.at[q][1] - M.cy + r * Y) > 1) bad.push(`the stretch ${q} drawn at another place than ${v}°`);
  }
  if (!s.L.labels.some((x) => num(x.text) !== null && near(num(x.text), m.P_refl, 0.051))) bad.push(`${m.P_refl} % is not written`);
  return bad;
}
// the colour of the light half way from the lamp to the block
const colour = (page, red) => page.evaluate((r) => {
  const c = document.querySelector(".dm-screen:not([hidden]) .dm-stage canvas"), f = c.__layout.first, k = c.width / c.clientWidth;
  const d = c.getContext("2d").getImageData(Math.round(k * 0.5 * (f[0] + f[2])) - 1, Math.round(k * 0.5 * (f[1] + f[3])) - 1, 3, 3).data, p = [];
  for (let i = 0; i < 9; i++) p.push(Array.from(d.slice(4 * i, 4 * i + 3)));
  const by = r ? (q) => q[0] - q[2] : (q) => Math.min(...q);  // the reddest or the whitest of nine points: the light is 2 px wide on a phone
  return p.reduce((x, y) => (by(y) > by(x) ? y : x));
}, red);

// the mean colour of 3 × 3 points of the canvas at (x, y)
const pixel = (page, x, y) => page.evaluate(([X, Y]) => {
  const c = document.querySelector(".dm-screen:not([hidden]) .dm-stage canvas"), k = c.width / c.clientWidth;
  const d = c.getContext("2d").getImageData(Math.round(k * X) - 1, Math.round(k * Y) - 1, 3, 3).data;
  return [0, 1, 2].map((q) => { let s = 0; for (let i = 0; i < 9; i++) s += d[4 * i + q]; return s / 9; });
}, [x, y]);
// how far (px) a point lies from the nearest side of a body
const beside = (p, body) => Math.min(...body.map((a, i) => {
  const b = body[(i + 1) % body.length], d = [b[0] - a[0], b[1] - a[1]], n = d[0] * d[0] + d[1] * d[1], s = Math.max(0, Math.min(1, ((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1]) / n));
  return Math.hypot(a[0] + s * d[0] - p[0], a[1] + s * d[1] - p[1]);
}));

// --- what the canvas itself shows -------------------------------------------------------------------------------------------
// The checks above read where the view says it drew; these look at the pixels: where a thing must stand follows from the
// run's readings and the bench alone, so a drawing turned round, mirrored or in the wrong colour fails (review F-6).
const CORE = 1.49;  // the fibre's core (Beadie et al. 2015 at 650 nm: 1.4899): Snell's law is this file's own
// The 3 × 3 pixels about every point (CSS px): [[[red, green, blue] × 9] …]
const spots = (page, pts) => page.evaluate((pts) => {
  const c = document.querySelector(".dm-screen:not([hidden]) .dm-stage canvas"), k = c.width / c.clientWidth;
  const im = c.getContext("2d").getImageData(0, 0, c.width, c.height), at = (x, y) => { const j = 4 * (Math.max(0, Math.min(c.height - 1, y)) * c.width + Math.max(0, Math.min(c.width - 1, x))); return [im.data[j], im.data[j + 1], im.data[j + 2]]; };
  return pts.map(([x, y]) => { const a = Math.round(k * x), b = Math.round(k * y), o = []; for (let v = -1; v <= 1; v++) for (let u = -1; u <= 1; u++) o.push(at(a + u, b + v)); return o; });
}, pts);
const mean = (nine) => [0, 1, 2].map((q) => nine.reduce((a, p) => a + p[q], 0) / nine.length), sum = (p) => p[0] + p[1] + p[2];
const most = (nine, f) => nine.reduce((a, p) => Math.max(a, f(p)), -1e9), median = (v) => v.slice().sort((a, b) => a - b)[v.length >> 1];
const apart = (p, q) => Math.abs(p[0] - q[0]) + Math.abs(p[1] - q[1]) + Math.abs(p[2] - q[2]);
const redness = (p) => p[0] - Math.max(p[1], p[2]), yellow = (p) => Math.min(p[0], p[1]) - p[2], blueness = (p) => p[2] - p[0];
const along = (p, q, n) => Array.from({ length: n }, (_, i) => [p[0] + ((q[0] - p[0]) * i) / (n - 1), p[1] + ((q[1] - p[1]) * i) / (n - 1)]);
// the share of the way from p to q where something stands that is not «off» px beside it, to either side
async function stands(page, p, q, { off = 5, by = 25, n = 60 } = {}) {
  const len = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, e = [(-off * (q[1] - p[1])) / len, (off * (q[0] - p[0])) / len], A = along(p, q, n);
  const v = await spots(page, [...A, ...A.map((a) => [a[0] + e[0], a[1] + e[1]]), ...A.map((a) => [a[0] - e[0], a[1] - e[1]])]);
  let k = 0;
  for (let i = 0; i < n; i++) { const [l, r] = [mean(v[n + i]), mean(v[2 * n + i])]; if (most(v[i], (x) => Math.min(apart(x, l), apart(x, r))) > by) k++; }
  return k / n;
}
const middle = (b) => [b.x + b.w / 2, b.y + b.h / 2];
const written = (v) => tr("{p} %", { p: (v >= 0.95 || v === 0 ? v.toFixed(1) : v.toFixed(2)).replace(".", LANG === "ru" ? "," : ".") });
const named = (s, text) => s.L.labels.find((b) => b.text === text);
const overlay = async (page, id, on) => { await page.locator(`.dm-screen:not([hidden]) input[data-overlay="${id}"]`).evaluate((e, on) => { if (e.checked !== on) e.click(); }, on); await settle(page, 60); };

// the disc: b {way, rho, R, turns}, m {alpha, refr, refr_near, refr_far, refl, P_pass, P_refl}. The light of a turning disc
// comes from the left: the normal then stands at the angle of incidence to it, whatever the view says
const discMap = (s, m, b) => {
  const M = s.L.map, f = b.turns ? (m.alpha * Math.PI) / 180 : 0, z = b.way === "into" ? 1 : -1, ez = [z * Math.cos(f), z * Math.sin(f)], ex = [Math.sin(f), -Math.cos(f)];
  const at = (x, z) => [M.cx + M.k * (x * ex[0] + z * ez[0]), M.cy - M.k * (x * ex[1] + z * ez[1])];
  return { at, rim: (deg, side, r) => at(Math.sin((deg * Math.PI) / 180) * r, side * Math.cos((deg * Math.PI) / 180) * r), k: M.k, c: [M.cx, M.cy], r: b.rho * M.k, ez, ex, z };
};
async function discPicture(page, s, m, b) {
  const bad = [], G = discMap(s, m, b), on = m.on !== false, side = [G.z, -G.z];  // the refracted light's side of the flat face, the reflected light's
  // the scale's numbers: at every one the angle from the normal is what it says
  const nums = s.L.labels.filter((l) => /^\d+$/.test(l.text) && near(Math.hypot(l.x + l.w / 2 - G.c[0], l.y + 6.5 - G.c[1]), G.r + 12, 3));
  const off = nums.filter((l) => { const u = [l.x + l.w / 2 - G.c[0], G.c[1] - l.y - 6.5]; return !near((Math.acos(Math.min(1, Math.abs(u[0] * G.ez[0] + u[1] * G.ez[1]) / Math.hypot(...u))) * 180) / Math.PI, Number(l.text), 2.5); });
  if (nums.length < 12 || off.length) bad.push(`${nums.length} numbers on the scale, ${off.length} at another angle from the normal, first «${(off[0] || {}).text}»`);
  // the block's tint lies on its side of the flat face
  const deg = Array.from({ length: 11 }, (_, i) => 15 * i - 75), v = await spots(page, [...deg.map((a) => G.rim(a, 1, 0.8 * b.R)), ...deg.map((a) => G.rim(a, -1, 0.8 * b.R))]), tint = v.map((x) => sum(mean(x)));
  if (!(median(tint.slice(0, 11)) > median(tint.slice(11)) + 15)) bad.push(`the block is not on its side: ${tint.map(Math.round)}`);
  if (Math.abs(m.alpha) > 15 && Math.abs(m.alpha) < 70) {  // the dashed line is the normal, not the face
    const [n1, n2, f1, f2] = [await stands(page, G.at(0, 0.45 * b.rho), G.at(0, 0.9 * b.rho)), await stands(page, G.at(0, -0.45 * b.rho), G.at(0, -0.9 * b.rho)), await stands(page, G.at(0.45 * b.rho, 0), G.at(0.9 * b.rho, 0)), await stands(page, G.at(-0.45 * b.rho, 0), G.at(-0.9 * b.rho, 0))];
    // (near the critical angle the refracted light itself runs along the face)
    if (!(Math.max(n1, n2) > 0.35) || (!(Math.abs(m.refr_far) > 65) && Math.min(f1, f2) > 0.2)) bad.push(`along the normal a line on ${n1}, ${n2} of the way, along the face ${f1}, ${f2}`);
  }
  // the lamp's box: lit yellow, unlit grey
  const box = mean((await spots(page, [[G.c[0] - G.r - 25.5, G.c[1]]]))[0]);
  if (b.turns && yellow(box) > 80 !== on) bad.push(`the lamp is ${on ? "on" : "off"}, its box ${box.map(Math.round)}`);
  if (!on) return bad;
  // just outside the scale's edge nothing is bright but the stretches of the refracted and of the reflected light and the lamp's line
  const ring = Array.from({ length: 1800 }, (_, i) => i / 5), glow = await spots(page, ring.map((a) => { const t = (a * Math.PI) / 180; return [G.c[0] + (G.r + 2) * Math.cos(t), G.c[1] - (G.r + 2) * Math.sin(t)]; }));
  const cover = [m.refr === null ? null : [Math.min(m.refr_near, m.refr_far), Math.max(m.refr_near, m.refr_far)], m.refl === null ? null : [m.refl - 1.5, m.refl + 1.5]];
  const lampAt = s.L.lamp, seen = [0, 0], stray = [];
  ring.forEach((a, i) => {
    const c = glow[i][4], t = (a * Math.PI) / 180, p = [G.c[0] + (G.r + 2) * Math.cos(t), G.c[1] - (G.r + 2) * Math.sin(t)];
    if (Math.max(...c) < 85 || Math.hypot(p[0] - lampAt[0], p[1] - lampAt[1]) < 8 || s.L.labels.some((l) => !/^\d+$/.test(l.text) && p[0] > l.x - 3 && p[0] < l.x + l.w + 3 && p[1] > l.y - 2 && p[1] < l.y + l.h + 2)) return;
    const u = [p[0] - G.c[0], G.c[1] - p[1]], x = u[0] * G.ex[0] + u[1] * G.ex[1], z = u[0] * G.ez[0] + u[1] * G.ez[1];
    const w = 1.2 + 90 / G.r;  // a tick is 2 px wide
    const q = [0, 1].find((q) => cover[q] && side[q] * z > -0.02 * G.r && ((d) => d > cover[q][0] - w && d < cover[q][1] + w)((Math.atan2(x, side[q] * z) * 180) / Math.PI));
    if (q === undefined) stray.push(a); else seen[q]++;
  });
  if (stray.length > 6) bad.push(`the scale's edge is bright at ${stray.slice(0, 5)}° of the picture (${stray.length} places), where no light is read`);
  cover.forEach((c, q) => { const p = c && G.rim(q ? m.refl : m.refr, side[q], b.rho); if (c && !seen[q] && Math.hypot(p[0] - lampAt[0], p[1] - lampAt[1]) > 10) bad.push(`the ${q ? "reflected" : "refracted"} light's stretch is not on the scale at ${q ? m.refl : m.refr}°`); });
  // each share stands beside its own ray
  const ray = [m.refr, m.refl].map((v, q) => (v === null ? null : G.rim(v, side[q], b.rho))), P = [m.P_pass, m.P_refl];
  for (const q of [0, 1]) {
    if (!ray[q] || !ray[1 - q] || written(P[0]) === written(P[1])) continue;
    const l = named(s, written(P[q])), turn = (r) => { const [a, d] = [middle(l), r].map((p) => Math.atan2(p[1] - G.c[1], p[0] - G.c[0])); return Math.abs(Math.atan2(Math.sin(a - d), Math.cos(a - d))); };
    if (!l || turn(ray[q]) > turn(ray[1 - q])) bad.push(`${written(P[q])} is not beside the ${q ? "reflected" : "refracted"} ray`);
  }
  if (s.L.back && b.way === "out") {  // out of the block the round face's light leaves on the normal's other side, never where the refracted light runs (F-3)
    const u = [s.L.back[0] - G.c[0], G.c[1] - s.L.back[1]], x = u[0] * G.ex[0] + u[1] * G.ex[1], z = u[0] * G.ez[0] + u[1] * G.ez[1];
    if (!(x * m.alpha < 0 && z < 0)) bad.push(`«${BACK}» named at ${x.toFixed(0)}, ${z.toFixed(0)} px: where the refracted light runs`);
  }
  return bad;
}
// the critical angle's marks, switched on: yellow dashes at that angle to both sides of the normal in the block, none outside
async function criticalMarks(page, m, b, crit) {
  await overlay(page, "critical", true);
  const s = await snap(page), G = discMap(s, m, b), part = async (u, side) => { const v = await spots(page, along(G.rim(u * crit, side, 0.42 * b.rho), G.rim(u * crit, side, 0.9 * b.rho), 80)); return v.filter((x) => most(x, yellow) > 60).length / 80; };
  const [a, c, d, e] = [await part(1, 1), await part(-1, 1), await part(1, -1), await part(-1, -1)], text = tr("critical angle {c}°", { c: crit.toFixed(1).replace(".", LANG === "ru" ? "," : ".") });
  await overlay(page, "critical", false);
  return [...(a > 0.25 && c > 0.25 && d < 0.1 && e < 0.1 ? [] : [`the critical angle's marks: ${a}, ${c} in the block, ${d}, ${e} outside`]), ...(said(s, text) === 1 ? [] : [`«${text}» is not written`])];
}

// the sides of a body (screen points): the middle of each, moved d px outwards
const outwards = (body, d) => body.map((p, i) => {
  const q = body[(i + 1) % body.length], c = [0, 1].map((j) => body.reduce((a, v) => a + v[j], 0) / body.length), len = Math.hypot(q[0] - p[0], q[1] - p[1]);
  let e = [(q[1] - p[1]) / len, (p[0] - q[0]) / len]; const m = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2];
  if (e[0] * (m[0] - c[0]) + e[1] * (m[1] - c[1]) < 0) e = [-e[0], -e[1]];
  return { len, at: [0.2, 0.35, 0.5, 0.65, 0.8].map((f) => [p[0] + f * (q[0] - p[0]) + d * e[0], p[1] + f * (q[1] - p[1]) + d * e[1]]) };
});
async function facesPicture(page, s, v, m) {
  const bad = [], k = s.L.map.k, [x0, y0, x1, y1] = s.L.first, back = s.L.labels.filter((l) => l.text.startsWith("←"));
  if (v.endsWith("wet")) {  // the water: behind the long face («turn») or behind both legs («back»), and nowhere else
    const S = outwards(s.L.body, 7 * k), long = S.reduce((a, b) => (b.len > a.len ? b : a));
    for (const f of S) {
      const inside = f.at.filter((p) => p[0] > 6 && p[1] > 6 && p[0] < s.L.w - 6 && p[1] < s.L.h - 24);
      if (inside.length < 3) continue;
      const wet = median((await spots(page, inside)).map((x) => blueness(mean(x)))) > 25;
      if (wet !== ((f === long) === v.startsWith("turn"))) bad.push(`${f === long ? "beyond the long face" : "beyond a leg"} ${wet ? "water" : "air"}`);
    }
  }
  // the shares written are the readings (which count, too, the last thousandths that leave after more reflections), an arrow only at what goes back along the light that came
  const shares = v === "plate" ? [m.sent_on, m.first] : [m.sent_on, m.behind];
  for (const p of shares) if (p !== null && p >= 1.05 && !s.L.labels.some((l) => near(num(l.text.replace("← ", "")), p, Math.max(0.9, 0.04 * p)))) bad.push(`${written(p)} is not written: ${s.L.labels.map((l) => l.text).join(" | ")}`);
  if (m.turn === 0 ? !back.length : back.length) bad.push(`${back.length} arrows «←» at ${m.turn}°`);
  if (m.turn === 0) for (const l of back) if (Math.abs(middle(l)[1] - y0) > 24 || middle(l)[0] > x1) bad.push(`«${l.text}» is not beside the light that came`);
  if (m.turn === 0 && v === "plate" && back.some((l) => l.text === `← ${written(m.sent_on)}`)) bad.push("an arrow back at the light that went through");
  if (v === "plate" && m.turn > 20) {  // the normal, dashed, at the point where the light enters
    const n = await stands(page, [x1 - 36 * k, y1], [x1 - 8 * k, y1]), n2 = await stands(page, [x1 - 36 * k, y1 + 9 * k], [x1 - 8 * k, y1 + 9 * k]);
    if (!(n > 0.35 && n2 < 0.3)) bad.push(`the normal stands on ${n} of its way through the entry, ${n2} beside it`);
  }
  return bad;
}

// where the pupil of the eye at p looks: the angle between that and the way to q, degrees
async function gaze(page, p, q) {
  const pts = []; for (let v = -6; v <= 6; v++) for (let u = -6; u <= 6; u++) if (u * u + v * v <= 36) pts.push([u, v]);
  const c = await spots(page, pts.map(([u, v]) => [p[0] + u, p[1] + v])), dark = pts.filter((_, i) => { const x = c[i][4]; return x[0] < 90 && x[2] - x[0] > 15; });
  if (dark.length < 8) return 180;
  const g = [0, 1].map((j) => dark.reduce((a, d) => a + d[j], 0) / dark.length), d = [q[0] - p[0], q[1] - p[1]];
  return (Math.abs(Math.atan2(g[0] * d[1] - g[1] * d[0], g[0] * d[0] + g[1] * d[1])) * 180) / Math.PI;
}
async function waterPicture(page, s, v, m) {
  const bad = [], M = s.L.map, P = (x, z) => [M.ox + M.k * x, M.oy - M.k * z], th = (m.view * Math.PI) / 180;
  if (v === "below") {
    const eye = P(0, -300), ex = 300 * Math.tan(th), exit = P(ex, 0), g = await gaze(page, eye, exit);
    if (g > 25) bad.push(`the eye looks ${g.toFixed(0)}° beside its ray`);
    const reach = (dx, dz) => { let r = 520; for (const [o, d, lo, hi] of [[exit[0], dx * M.k, 8, s.L.w - 8], [exit[1], -dz * M.k, 8, s.L.h - 8]]) if (d > 0) r = Math.min(r, (hi - o) / d); else if (d < 0) r = Math.min(r, (lo - o) / d); return r; };
    for (const [what, share, a, up] of [["goes on", m.P_out, m.other === null ? null : (m.other * Math.PI) / 180, 1], ["is reflected", 100 - m.P_out, th, -1]]) {
      if (a === null || share < 4 || m.view < 8) continue;
      const d = [Math.sin(a), up * Math.cos(a)], r = reach(...d), q = (f) => P(ex + f * r * d[0], f * r * d[1]);
      if (r * M.k < 40) continue;
      const n = await stands(page, q(0.45), q(0.95), { by: 14 });
      if (n < 0.7) bad.push(`the light that ${what} (${share.toFixed(0)} %) stands on ${n} of its way at ${((a * 180) / Math.PI).toFixed(1)}°`);
    }
  } else {
    const I = s.L.images, g = await gaze(page, I.eye, I.exit), [a, b] = [named(s, tr("eyes side by side")), named(s, tr("eyes one above the other"))];
    if (g > 25) bad.push(`the eye looks ${g.toFixed(0)}° beside its ray`);
    const gap = (l, p) => Math.hypot(Math.max(l.x - p[0], 0, p[0] - l.x - l.w), Math.max(l.y - p[1], 0, p[1] - l.y - l.h));
    if (!a || !b) bad.push("an image without its name");
    else if (Math.hypot(I.up[0] - I.side[0], I.up[1] - I.side[1]) > 20 && !(gap(a, I.side) < gap(a, I.up) && gap(b, I.up) < gap(b, I.side))) bad.push("the images' names are changed over");
    const c = await spots(page, [I.side, I.up]);  // blue: eyes side by side; brown: one above the other
    if (!(blueness(mean(c[0])) > 60 || m.view < 5) || !(blueness(mean(c[1])) < -60)) bad.push(`the images' colours ${c.map((x) => mean(x).map(Math.round))}`);
  }
  return bad;
}

// the bar: the right way up, in the air or in the water as said
async function barPicture(page, s, water, b) {
  const bad = [], M = s.L.map, X = (x) => M.ox + M.k * x, Y = (z) => M.oy - M.k * z;
  for (const [x, z, what] of [[3, 0, "near"], [b.length - 3, b.z2, "far"]]) {
    const f = [-0.8, -0.6, -0.4, -0.2, 0, 0.2, 0.4, 0.6, 0.8].map((q) => q * b.half), other = z ? 0 : b.z2;
    const v = (await spots(page, [...f.map((q) => [X(x), Y(z + q)]), ...f.map((q) => [X(x), Y(other + q)])])).map((c) => sum(c.reduce((a, p) => (sum(p) < sum(a) ? p : a))));
    if (!(median(v.slice(0, 9)) > median(v.slice(9)) + 25)) bad.push(`no bar at its ${what} end: ${v}`);
  }
  const p = [[0.12, 0.75], [0.2, 0.85], [0.25, 0.95], [0.85, 0.1], [0.92, 0.05], [0.8, 0.2]].map(([f, h]) => [X(f * b.length), Y(h * b.z2)]), blue = median((await spots(page, p)).map((c) => blueness(mean(c))));
  if (blue > 22 !== water) bad.push(`${water ? "water" : "air"} about the bar, its colour ${blue} bluer than red`);
  if (said(s, tr("water; the ends are dry")) !== (water ? 1 : 0) || said(s, tr("air")) !== (water ? 0 : 1)) bad.push(`what lies about the bar is not said: ${s.L.labels.map((l) => l.text)}`);
  return bad;
}
// the straight fibre: drawn to scale, so the light comes at its angle from below and runs on in the core at Snell's; the cone
// lies before the end; b {core, angle, chart}, n: the core's index
async function fibrePicture(page, s, m, b, n, F) {
  const bad = [], M = s.L.map, W_ = s.L.bench[2], a0 = Math.min(150, W_ * 0.26), th = (m.theta * Math.PI) / 180;
  const rows = async (x, red = 60) => (await column(page, x)).filter((q) => Math.abs(q[0] - M.oy) < M.k * 1.3 && redness(q.slice(1)) > red && !s.L.labels.some((l) => x > l.x - 2 && x < l.x + l.w + 2 && q[0] > l.y - 2 && q[0] < l.y + l.h + 2)).map((q) => M.oy - q[0]);
  if (m.theta > 8) {  // the highest ray at two places before the end, the lowest at two behind it
    const [x1, x2] = [M.ox - 4, M.ox - 0.7 * 0.8 * a0 * Math.cos(th)], [u1, u2] = [await rows(x1), await rows(x2)];
    const out = u1.length && u2.length ? (Math.atan2(Math.max(...u1) - Math.max(...u2), x1 - x2) * 180) / Math.PI : NaN;
    if (!near(out, m.theta, W_ < 600 ? 4 : 2)) bad.push(`the light comes at ${out.toFixed(1)}°, set at ${m.theta}°`);
    const r = 0.8 * M.k, [w1, w2] = [await rows(M.ox + 3, 30), await rows(M.ox + 3 + r, 30)];
    const ins = w1.length && w2.length ? (Math.atan2(Math.min(...w2) - Math.min(...w1), r) * 180) / Math.PI : NaN, snell = (Math.asin(Math.sin(th) / n) * 180) / Math.PI;
    if (!near(ins, snell, 2.5)) bad.push(`in the core the light runs at ${ins.toFixed(1)}°, by Snell's law ${snell.toFixed(1)}°`);
  }
  const c = (b.angle * Math.PI) / 180, r = 0.5 * 0.72 * a0, at = (sx, a) => [M.ox + sx * r * Math.cos(a), M.oy - r * Math.sin(a)], A = [0.55, 0.7, 0.85].map((f) => f * c);  // above the axis: the light comes from below
  const lit = (await spots(page, [...A.map((a) => at(-1, a)), ...A.map((a) => at(1, a)), at(-1, 1.4 * c)])).map((x) => median(x.map(yellow)));
  if (!(median(lit.slice(0, 3)) > lit[6] + 12 && median(lit.slice(3, 6)) < lit[6] + 12)) bad.push(`the cone it accepts: ${lit.map(Math.round)} (before the end, behind it, beside the cone)`);
  if (s.L.chart) {  // the chart: the light out of the far end at every angle, the line at this one
    const [cx, cy, cw, ch] = s.L.chart, X = (v) => cx + 40 + (v / 60) * (cw - 52);
    for (const f of F.filter((f) => [10, 24, 35, 45].includes(f.theta))) { const y = cy + ch - 34 - (f.P_end / 100) * (ch - 58); if (!(await column(page, X(f.theta))).some((q) => q[0] > cy + 20 && BLUE(q) && near(q[0], y, 3))) bad.push(`the curve does not go through ${f.P_end} % at ${f.theta}°`); }
    if (m.theta > 3 && m.theta < 57 && !(await cursorAt(page, X(m.theta), s.L.chart))) bad.push("no line at the position in the chart");
  }
  return bad;
}
// the bent fibre: how much of the turn is red, what lies outside, the launches' names in their curves' colours, lost light orange
async function bendPicture(page, s, R, o, m, F) {
  const bad = [], [cx, cy, r] = s.L.coil, at = (deg) => { const a = ((90 - deg) * Math.PI) / 180; return [cx + r * Math.cos(a), cy + r * Math.sin(a)]; };
  const beta = [20, 60, 100, 140, 180, 220, 260, 300, 340], red = (await spots(page, beta.map(at))).map((x) => most(x, redness) > 120);
  beta.forEach((v, i) => { if (Math.abs(v - m.turn) > 12 && red[i] !== v < m.turn) bad.push(`the turn at ${v}° is ${red[i] ? "red" : "grey"}, bent by ${m.turn}°`); });
  const [J, A] = [tr("outside: a black jacket"), tr("outside: air")];
  if (said(s, J) !== (o === "jacket" ? 1 : 0) || said(s, A) !== (o === "jacket" ? 0 : 1)) bad.push(`outside it is said ${s.L.labels.map((l) => l.text).filter((x) => x === J || x === A)}`);
  if (m.turn >= 340 && o === "jacket" && R >= 13) {  // what runs to the end of the turn is kept: red; what is lost near its beginning, orange
    const orange = (p) => (p[0] > 200 && p[1] > 110 && p[0] - p[2] > 80), U = s.L.turn, n = async (deg) => { const v = (await column(page, U.l + U.k * deg)).filter((q) => near(q[0], U.my, 0.49 * U.ky)).map((q) => q.slice(1)); return [v.filter((p) => redness(p) > 90 && p[1] < 90).length, v.filter(orange).length]; };
    const [end, first] = [await n(352), await n(10)];
    if (!(end[0] > 0 && end[1] === 0)) bad.push(`at the turn's end ${end[0]} red and ${end[1]} orange rows: the light kept`);
    if (!(first[1] > 0)) bad.push("no lost light in orange near the turn's beginning");
  }
  if (m.turn > 0 && m.turn < 340) {  // the measured point's bar reaches as far as its error, where that is more than the point itself
    const c = s.L.chart, [x, y] = s.L.measured, e = await page.evaluate(() => { const b = window.__lfExplore.bend.point().W.header.bench; return b.measured_err / b.measured; });
    const zero = c[1] + c[3] - 34, h = (zero - y) * e, bar = (await column(page, x)).filter((q) => redness(q.slice(1)) > 60 && q[0] > c[1] + 24 && q[0] <= zero).map((q) => q[0]);
    if (h > 6 && !(near(Math.min(...bar), y - h, 2) && near(Math.max(...bar), y + h, 2))) bad.push(`the measured point's bar from ${Math.min(...bar)} to ${Math.max(...bar)}, its error from ${y - h} to ${y + h}`);
  }
  if (m.turn > 0 && m.turn < 340) {  // at 340°: each name's own colour is that of the curve through its reading
    const f = F.reduce((a, q) => (Math.abs(q.turn - 340) < Math.abs(a.turn - 340) ? q : a)), c = s.L.chart, ax = s.L.labels.filter((b) => b.x < c[0] + 40 && /^[\d.,]+$/.test(b.text) && b.y > c[1]).map((b) => [Number(b.text.replace(",", ".")), b.y + b.h / 2]);
    const [v0, y0] = ax[0], [v1, y1] = ax.reduce((p, q) => (q[0] > p[0] ? q : p)), Y = (v) => y0 + ((y1 - y0) * (v - v0)) / (v1 - v0), y = [f.loss_even, f.loss_wide, f.loss_narrow].map(Y);
    const col = await column(page, c[0] + 40 + (f.turn / 380) * (c[2] - 52)), strong = (v) => v.reduce((a, p) => (Math.max(...p) - Math.min(...p) > Math.max(...a) - Math.min(...a) ? p : a), [0, 0, 0]);
    const names = [tr("even"), tr("30° wide"), tr("18° wide")].map((x) => named(s, x)), ink = [];
    for (const l of names) { const pts = []; if (l) for (let u = 1; u < l.w; u += 2) for (let w = 1; w < l.h; w += 2) pts.push([l.x + u, l.y + w]); ink.push(l ? strong((await spots(page, pts)).flat()) : [0, 0, 0]); }
    const hue = ([r_, g, b_]) => { const h = Math.max(r_, g, b_), d = h - Math.min(r_, g, b_) || 1; return h === r_ ? 60 * (((g - b_) / d + 6) % 6) : h === g ? 60 * ((b_ - r_) / d + 2) : 60 * ((r_ - g) / d + 4); }, turn = (a, b) => Math.abs(((a - b + 540) % 360) - 180);
    for (const j of [0, 1, 2]) {
      if ([0, 1, 2].some((q) => q !== j && Math.abs(y[q] - y[j]) < 7)) continue;
      const p = strong(col.filter((q) => near(q[0], y[j], 2.5)).map((q) => q.slice(1))), d = ink.map((k) => turn(hue(k), hue(p)));
      if (d.indexOf(Math.min(...d)) !== j) bad.push(`«${(names[j] || {}).text}» is not the colour of its curve: ${ink.map((k) => Math.round(hue(k)))}, the curve ${Math.round(hue(p))}`);
    }
  }
  return bad;
}
// the sheet: the block drawn where the light bends, the outline through the two crossings, the angles said and arced
async function paperPicture(page, s, said_) {
  const bad = [], L = s.L.paper, k = s.L.map.k, blue = async (x) => { const v = (await column(page, x)).filter((q) => blueness(q.slice(1)) > 12 && q[0] > L.In[1] - 8 * k && q[0] < L.Out[1] + 8 * k).map((q) => q[0]); return [Math.min(...v), Math.max(...v)]; };
  const face = async (p, end) => { const q = Math.sign(end - p[0]), [x1, x2] = [p[0] + q * 9, end - 2 * q * k], [a, b] = [await blue(x1), await blue(x2)]; return [0, 1].map((j) => a[j] - (b[j] - a[j]) * ((x1 - p[0]) / (x2 - x1))); };
  // the block's faces, seen beside the ray, carried on to where the light bends
  const f = (await face(L.In, s.L.map.ox - 24 * k))[0], b = (await face(L.Out, s.L.map.ox + (said_.bench.long - 24) * k))[1];
  if (!near(f, L.In[1], 1.7) || !near(b, L.Out[1], 1.7)) bad.push(`the light bends ${(L.In[1] - f).toFixed(1)} px behind the block's drawn front face, ${(L.Out[1] - b).toFixed(1)} px behind the rear one`);
  const dark = (await column(page, L.E[0] - 14 * k)).filter((q) => q[1] < 110 && q[2] < 110 && q[3] < 120).map((q) => q[0]);
  if (!dark.some((y) => near(y, L.E[1], 1.6)) || !dark.some((y) => near(y, L.O[1], 1.6))) bad.push(`the outline drawn at ${dark}, crossed at ${L.E[1]} and ${L.O[1]}`);
  for (const [sign, v] of [["α", said_.alpha.toFixed(0)], ["γ", said_.gamma.toFixed(1).replace(".", LANG === "ru" ? "," : ".")]]) if (!s.L.labels.some((l) => l.text === `${sign} ${v}°`)) bad.push(`«${sign} ${v}°» is not written: ${s.L.labels.map((l) => l.text).filter((x) => /[αγ]/.test(x))}`);
  // the arc of α between the normal and the light that comes, the arc of γ between the normal and the drawn ray, each at
  // half its angle; not on the other side of the normal
  for (const [sign, deg, r, q] of [["α", said_.alpha, 20, -1], ["γ", said_.gamma, 24, 1]]) {
    const a = (deg * Math.PI) / 360, v = (await spots(page, [q, -q].map((d) => [L.E[0] + d * r * Math.sin(a), L.E[1] + q * r * Math.cos(a)]))).map((x) => Math.min(...x.map(sum)));
    if (said_.alpha > 20 && !(v[0] < 420 && v[1] > 600)) bad.push(`the arc of ${sign}: ${v}`);
  }
  return bad;
}

for (const [W, H] of SIZES) {
  const T = `${W}x${H}`;
  if (want("watch")) for (const rec of ["turning", "flash"]) {
    const P = await open(W, H, "watch"), { page } = P;
    if (rec === "flash") await page.locator(".dm-screen:not([hidden]) .dm-more").selectOption("flash");
    await page.waitForFunction((r) => window.__lfWatch && window.__lfWatch.state.story && (document.querySelector(".dm-screen:not([hidden]) .dm-stage canvas")?.__layout || {}).mode === r, rec === "flash" ? "flash" : "turntable", { timeout: 120000 });
    const n = await page.locator(".dm-screen:not([hidden]) .dm-tick").count(), bad = [], gone = [], rays = [], out = [], look = [];
    // the frame shown and the world's own time (s)
    const now = () => page.evaluate(() => { const V = window.__lfWatch.state, S = V.story, st = S.steps[window.__lfWatch.step()], w = S.worlds[st.w], f = w.frames[st.i]; return { ...f.meta, t: f.t, start: w.frames[0].t, spots: f.blobs && f.blobs.spots ? Array.from(f.blobs.spots) : null, bench: w.header.bench, step: window.__lfWatch.step(), n: S.steps.length, at: S.captions.map((c) => c.step) }; });
    for (let k = 0; k < n; k++) {
      await page.locator(".dm-screen:not([hidden]) .dm-tick").nth(k).click();
      await settle(page, 500);
      const s = await snap(page);
      bad.push(...outside(s).map((x) => `caption ${k}: ${x}`));
      if (s.caption) for (const b of s.L.labels) if (hit(s.caption, { l: s.cv.l + b.x, t: s.cv.t + b.y, r: s.cv.l + b.x + b.w, b: s.cv.t + b.y + b.h })) bad.push(`caption ${k} covers ${b.text}`);
      gone.push(said(s, NONE)); rays.push(s.L.rays || 0); out.push(s.L.out ?? null);
      const f = await now(), q = f.spots, fin = (v) => (Number.isFinite(v) ? v : null);
      if (rec === "turning") {
        if (f.on || k === 0) look.push(...(await discPicture(page, s, { alpha: f.alpha, on: f.on, refr: fin(q[1]), refr_near: q[0], refr_far: q[2], refl: fin(q[8]), P_pass: 100 * q[3], P_refl: 100 * q[10] }, { way: f.way, rho: 125, R: f.bench.R, turns: true })).map((x) => `caption ${k}: ${x}`));
        else { const c = mean((await spots(page, [[s.L.map.cx - 125 * s.L.map.k - 25.5, s.L.map.cy]]))[0]); if (yellow(c) > 40) look.push(`caption ${k}: the lamp is off, its box ${c}`); }
      } else {  // the flash's clock: the world's time less the 12 mm of air before the near end; the straight rays' front there
        const ns = Math.max(0, (f.t - (k < 3 ? 0 : 1) * f.start) * 1e9), label = Math.max(0, f.front / 299.792458 - 12 / 299.792458), text = tr("{s} ns from the near end", { s: label.toFixed(2).replace(".", LANG === "ru" ? "," : ".") });
        if (said(s, text) !== 1) look.push(`caption ${k}: «${text}» is not written (the world's time ${ns})`);
        look.push(...(await barPicture(page, s, k >= 3, f.bench)).map((x) => `caption ${k}: ${x}`));
        if (label > 0.05 && label < 0.3) {
          const M = s.L.map, x = (label * 299.792458) / 1.51, red = async (x) => (await column(page, M.ox + M.k * x)).filter((q) => redness(q.slice(1)) > 90 && near((M.oy - q[0]) / M.k, 0.3 * f.bench.half, 0.6 * f.bench.half)).length;
          if (!(await red(x - 5)) || (await red(x + 5))) look.push(`caption ${k}: ${label.toFixed(2)} ns after the near end the light's front is not ${x.toFixed(0)} mm behind it`);
        }
      }
      await shot(page, `watch_${rec}_${k}`, W, H);
    }
    if (rec === "turning") {  // the block turned round: from 60° to 200° without a jump, as the disc stands before and after
      const at = (await now()).at, seen = [];
      for (let i = 0; i <= 4; i++) { await scrub(page, Math.round(at[3] + ((at[4] - at[3]) * i) / 4)); const e = (await snap(page)).L.map.ez; seen.push((Math.atan2(e[1], e[0]) * 180) / Math.PI); }
      const step = seen.slice(1).map((a, i) => ((a - seen[i] + 540) % 360) - 180);
      if (!(step.every((d) => d > 0 && d < 80) && near(seen[0], 60, 3) && near(step.reduce((a, d) => a + d, 0), 140, 6))) look.push(`the block turned round by ${step.map(Math.round)}° from ${seen[0]}°`);
    }
    check(`${T} watch ${rec}: the picture is the reading's (scale, block, lamp, shares; the bar, its clock)`, !look.length, { bad: look.slice(0, 6), n: look.length });
    check(`${T} watch ${rec}: ${n} captions, none covers a label, every label inside`, n === (rec === "flash" ? 6 : 8) && !bad.length, { n, bad: bad.slice(0, 6) });
    if (rec === "turning") check(`${T} watch turning: «no refracted ray» at the last caption, not before; no light while the block is turned round`, gone[n - 1] === 1 && !gone.slice(0, 3).some(Boolean) && !gone.slice(4, n - 1).some(Boolean) && rays[3] === 0 && gone[3] === 0, { gone, rays });
    else check(`${T} watch flash: the light runs on, and what leaves is written once it has arrived`, rays[1] > rays[0] && rays[1] < 0.6 * rays[2] && rays[4] < 0.6 * rays[5] && near(out[2], 92.4, 0.1) && near(out[5], 8.5, 0.1) && out[1] === null && out[4] === null, { rays, out });
    await close(P, `${T} watch ${rec}`, W);
  }
  if (want("disc")) {
    const sc = screen("disc"), P = await open(W, H, "disc"), { page } = P, bad = [], look = [];
    for (const block of sc.controls[0].values) for (const way of sc.controls[1].values) for (const light of sc.controls[2].values) {
      const F = await point(page, sc, [block, way, light]), n = F.length;
      const rho = 125, dark = F.findIndex((m) => m.refr === null), at = [2, Math.floor(n / 2), n - 1, ...(dark > 0 ? [dark - 3, dark - 2, dark - 1, dark, Math.min(n - 1, dark + 2)] : [])];
      const R = await page.evaluate(() => { const b = window.__lfExplore.disc.point().W.header.bench; return { R: b.R, critical: b.critical }; });
      if ((way === "out") !== (dark > 0)) bad.push(`${block} ${way} ${light}: dark from ${dark}`);
      for (const i of at) {
        await scrub(page, i);
        const s = await snap(page), tag = `${block} ${way} ${light} ${F[i].alpha}°`;
        if (s.L.i !== i) { bad.push(`${tag}: position ${s.L.i} shown`); continue; }
        bad.push(...outside(s).map((x) => `${tag}: ${x}`), ...disc(s, F[i], { way, rho, off: 0, turns: true }).map((x) => `${tag}: ${x}`));
        look.push(...(await discPicture(page, s, F[i], { way, rho, R: R.R, turns: true })).map((x) => `${tag}: ${x}`));
        if (i === 2) look.push(...(await criticalMarks(page, F[i], { way, rho, turns: true }, R.critical)).map((x) => `${tag}: ${x}`));
        const c = await colour(page, light === "laser");
        if (light === "laser" ? !(c[0] > 150 && c[0] > 2 * c[2]) : Math.min(...c) < 100) bad.push(`${tag}: the light's colour ${c}`);
        const txt = await readout(page, "refr");
        if (txt.includes(NONE) !== (F[i].refr === null)) bad.push(`${tag}: the readout says «${txt}»`);
        if (F[i].refr === null) {  // said on the side where the ray would be
          const M = s.L.map, b = s.L.labels.find((x) => x.text === NONE), u = b ? (b.x + b.w / 2 - M.cx) * M.ex[0] + (M.cy - b.y - b.h / 2) * M.ex[1] : 0;
          if (!(u > 0)) bad.push(`${tag}: «${NONE}» on the side of the light sent back`);
        }
        bad.push(...bound(s, block === "acrylic").map((x) => `${tag}: ${x}`));
        if (s.L.chart) {  // the chart beside the disc: this point's own curve (at 60°), the line at the position shown
          const [cx, cy, cw, ch] = s.L.chart, X = (v) => cx + 40 + (v / 90) * (cw - 52), j = F.findIndex((f) => f.alpha >= 60), y = cy + ch - 34 - (F[j].P_pass / 100) * (ch - 58);
          if (!(await column(page, X(F[j].alpha))).some((q) => BLUE(q) && near(q[0], y, 3))) bad.push(`${tag}: the refracted light's curve does not go through ${F[j].P_pass} % at ${F[j].alpha}°`);
          if (F[i].alpha > 5 && !(await cursorAt(page, X(F[i].alpha), s.L.chart))) bad.push(`${tag}: no line at the position in the chart`);
        }
        if (way === "into" && light === "lamp") {  // the round face's light, named where it runs: on the lamp's side of the flat face; at 85° the flat face,
          // met from inside just before the critical angle, turns most of it back into the block, away from the refracted ray
          const M = s.L.map, z = s.L.back && (s.L.back[0] - M.cx) * M.ez[0] + (M.cy - s.L.back[1]) * M.ez[1];
          const u = s.L.back && (s.L.back[0] - M.cx) * M.ex[0] + (M.cy - s.L.back[1]) * M.ex[1];
          if (said(s, BACK) !== 1 || !(F[i].alpha > 80 ? u < 0 && z > 0 : z < 0)) bad.push(`${tag}: the round face's light named ${said(s, BACK)} times, at z ${z}`);
        }
        if (i === dark && light === "lamp") {
          const M = s.L.map, u = s.L.back && (s.L.back[0] - M.cx) * M.ex[0] + (M.cy - s.L.back[1]) * M.ex[1], z = s.L.back && (s.L.back[0] - M.cx) * M.ez[0] + (M.cy - s.L.back[1]) * M.ez[1];
          if (said(s, BACK) !== 1 || !(u < 0) || !(z < 0)) bad.push(`${tag}: the light sent back named ${said(s, BACK)} times, at x ${u}, z ${z}`);
        }
        if (i === dark || i === at[1]) await shot(page, `disc_${block}_${way}_${light}_${i === dark ? "gone" : "mid"}`, W, H);
      }
    }
    check(`${T} disc: lamp, light, scale and «no refracted ray» as computed, every label inside`, !bad.length, { bad: bad.slice(0, 8), n: bad.length });
    check(`${T} disc: the picture is the reading's (numbers, normal, block, stretches, shares, critical angle, the light sent back)`, !look.length, { bad: look.slice(0, 8), n: look.length });
    const s = await snap(page);
    check(`${T} disc: both shares against the angle beside the disc on a wide screen only`, !!s.L.chart === W >= 1000, { chart: s.L.chart });
    await close(P, `${T} disc`, W);
  }
  if (want("faces")) {
    const sc = screen("faces"), P = await open(W, H, "faces"), { page } = P, bad = [], look = [];
    for (const v of sc.controls[0].values) for (const mat of sc.controls[1].values) {
      const F = await point(page, sc, [v, mat]), n = F.length;
      for (const i of [...new Set([0, F.findIndex((f) => f.turn === 0), Math.floor(0.7 * n), n - 1])]) {
        await scrub(page, i);
        const s = await snap(page), tag = `${v} ${mat} ${F[i].turn}°`, sh = s.L.shift;
        bad.push(...outside(s).map((x) => `${tag}: ${x}`));
        if (!(s.L.rays > 0)) bad.push(`${tag}: no light drawn`);
        look.push(...(await facesPicture(page, s, v, F[i])).map((x) => `${tag}: ${x}`));
        if (beside([s.L.first[2], s.L.first[3]], s.L.body) > 2) bad.push(`${tag}: the light enters ${beside([s.L.first[2], s.L.first[3]], s.L.body)} px beside the glass`);
        if (v.endsWith("wet")) {  // the light behind the glass runs in the water: blue beside it, 45 mm from the glass's middle
          const q = s.L.leaves.reduce((x, y) => (y[2] > x[2] ? y : x)), c = [0, 1].map((j) => s.L.body.reduce((x, p) => x + p[j], 0) / 3), n = Math.hypot(q[0] - c[0], q[1] - c[1]), u = [(q[0] - c[0]) / n, (q[1] - c[1]) / n];
          const p = [c[0] + 45 * s.L.map.k * u[0] - 9 * u[1], c[1] + 45 * s.L.map.k * u[1] + 9 * u[0]], blue = p[0] > 4 && p[1] > 4 && p[0] < s.L.w - 4 && p[1] < s.L.h - 20 ? await pixel(page, ...p) : null;
          if (blue && blue[2] < 60) bad.push(`${tag}: the light beyond the glass is not in water: ${blue}`);
        }
        if (v === "plate" ? !near(Math.hypot(sh[2] - sh[0], sh[3] - sh[1]) / s.L.map.k, F[i].shift, 0.02) : sh) bad.push(`${tag}: the shift drawn ${JSON.stringify(sh)} for ${F[i].shift}`);
        bad.push(...bound(s, mat === "acrylic").map((x) => `${tag}: ${x}`));
        if (v === "plate" && !(Math.min(sh[0], sh[1], sh[2], sh[3]) > 0 && Math.max(sh[0], sh[2]) < s.L.w && Math.max(sh[1], sh[3]) < s.L.h - 16)) bad.push(`${tag}: the shift ${sh} runs out of the picture`);
        if (v === "plate") {  // the shift's end lies on the ray that leaves (it goes on in the light's own direction)
          const a = (F[i].turn * Math.PI) / 180, q = s.L.leaves.reduce((x, y) => (y[0] > x[0] ? y : x)), d = [Math.cos(a), Math.sin(a)];
          const off = Math.abs((sh[2] - q[0]) * d[1] - (sh[3] - q[1]) * d[0]) / s.L.map.k;
          if (!near(off, 0, 0.05)) bad.push(`${tag}: the shift ends ${off} mm beside the ray`);
        }
        if (v === "plate" && F[i].shift > 1 && !s.L.labels.some((b) => /^\D*[\d.,]+/.test(b.text) && b.text.includes(String(F[i].shift.toFixed(1)).replace(".", LANG === "ru" ? "," : ".")))) bad.push(`${tag}: the shift's number is not written`);
        if (i === Math.floor(0.7 * n)) await shot(page, `faces_${v}_${mat}`, W, H);
      }
    }
    check(`${T} faces: the picture is the reading's (water, normal, shares, arrows)`, !look.length, { bad: look.slice(0, 8), n: look.length });
    check(`${T} faces: the light, the shift drawn to scale and its number, every label inside`, !bad.length, { bad: bad.slice(0, 8), n: bad.length });
    await close(P, `${T} faces`, W);
  }
  if (want("water")) {
    const sc = screen("water"), P = await open(W, H, "water"), { page } = P, bad = [], look = [];
    for (const v of sc.controls[0].values) {
      const F = await point(page, sc, [v]), n = F.length;
      for (const i of [...new Set([0, Math.floor(n / 4), Math.floor(n / 2), ...(v === "below" ? [F.findIndex((f) => f.view === 48.5)] : []), n - 1])]) {
        await scrub(page, i);
        const s = await snap(page), mirror = tr("the surface is a mirror here");
        look.push(...(await waterPicture(page, s, v, F[i])).map((x) => `${v} ${F[i].view}°: ${x}`));
        bad.push(...outside(s).map((x) => `${v} ${F[i].view}°: ${x}`));
        if (v !== "below") {
          const I = s.L.images, k = s.L.map.k, y = I.exit[1];
          for (const [w, want] of [["point", F[i].depth], ["side", F[i].deep_side], ["up", F[i].deep_up]]) if (!near((I[w][1] - y) / k, want, 0.05)) bad.push(`${v} ${F[i].view}°: ${w} drawn ${(I[w][1] - y) / k} mm deep, read ${want}`);
          if (!near((I.up[0] - I.point[0]) / k, F[i].nearer, 0.05) || !near(I.side[0], I.point[0], 0.05) || I.eye[1] >= y || (i > 0 && I.eye[0] <= I.exit[0])) bad.push(`${v} ${F[i].view}°: an image or the eye on the wrong side ${JSON.stringify(I)}`);
        }
        if (v === "below") {  // the window drawn as wide as the critical angle makes it
          const M = s.L.map, c = Number((/([\d.,]+)/.exec(s.L.labels.find((b) => b.text.includes("°")).text) || [0, "NaN"])[1].replace(",", "."));
          const w = 300 * Math.tan((c * Math.PI) / 180) * M.k, [a, b] = [await pixel(page, M.ox - 0.95 * w, M.oy), await pixel(page, M.ox - 1.06 * w, M.oy)];
          const [p, q] = [await pixel(page, M.ox - 0.45 * w, M.oy + 0.5 * 300 * M.k), await pixel(page, M.ox - 0.58 * w, M.oy + 0.5 * 300 * M.k)];  // and half way down
          if (!(a[0] - b[0] > 40 && p[0] - q[0] > 15)) bad.push(`${v} ${F[i].view}°: the window's edge ${a} | ${b}, half way down ${p} | ${q}`);
        }
        if (v === "below" && said(s, mirror) !== (F[i].other === null ? 1 : 0)) bad.push(`${v} ${F[i].view}°: «${mirror}» ${said(s, mirror)} times`);
        await shot(page, `water_${v}_${i}`, W, H);
      }
    }
    check(`${T} water: the picture is the reading's (the eye, the rays beyond the surface, the images' names and colours)`, !look.length, { bad: look.slice(0, 8), n: look.length });
    check(`${T} water: every label inside, the mirror said beyond the window only`, !bad.length, { bad: bad.slice(0, 8) });
    await close(P, `${T} water`, W);
  }
  if (want("guide")) {
    const sc = screen("guide"), P = await open(W, H, "guide"), { page } = P, bad = [], look = [];
    for (const v of sc.controls[0].values) {
      const F = await point(page, sc, [v]), n = F.length, b = await page.evaluate(() => window.__lfExplore.guide.point().W.header.bench);
      for (const i of v === "fibre" ? [0, 12, 20, 30, 36, n - 1].map((d) => (d === n - 1 ? d : F.findIndex((f) => f.theta === d))) : [0, Math.floor(0.45 * n), n - 1]) {
        await scrub(page, i);
        const s = await snap(page), tag = `${v} ${F[i].theta}°`;
        look.push(...(v === "fibre" ? await fibrePicture(page, s, F[i], b, CORE, F) : await barPicture(page, s, v.startsWith("water"), b)).map((x) => `${tag}: ${x}`));
        bad.push(...outside(s).map((x) => `${tag}: ${x}`));
        if (v === "fibre" ? s.L.kept !== F[i].theta <= 30 : !near(s.L.out, F[i].P_end, 1e-6) || !(s.L.rays > 0)) bad.push(`${tag}: kept ${s.L.kept}, out ${s.L.out}, rays ${s.L.rays}`);
        if (v !== "fibre") { const c = await colour(page, true); if (!(c[0] - c[2] > 50)) bad.push(`${tag}: no light before the bar's end: ${c}`); }
        if (v !== "fibre" && i === 0) {  // along the axis: the rays run inside the bar, 10 mm behind its end, over all of it or in its middle
          // (one faint ray comes back there from the far end)
          const M = s.L.map, y = (await column(page, M.ox + 10 * M.k)).filter((q) => q[1] - q[3] > 120).map((q) => (M.oy - q[0]) / M.k), half = await page.evaluate(`window.__lfExplore.guide.point().W.header.bench.half`);
          if (v.endsWith("spot") ? !(y.length >= 1 && y.filter((q) => Math.abs(q) < 1.6).length >= 0.8 * y.length) : !(y.filter((q) => Math.abs(q) < half).length >= 6 && Math.min(...y) < -0.5 * half && Math.max(...y) > 0.5 * half)) bad.push(`${tag}: the light 10 mm behind the end at ${y.map((q) => q.toFixed(1))} mm from the axis`);
        }
        if (v === "fibre" && said(s, tr("guided")) !== (F[i].theta <= 30 ? 1 : 0)) bad.push(`${tag}: «${tr("guided")}» ${said(s, tr("guided"))} times`);
        if (i !== n - 1) await shot(page, `guide_${v}_${i}`, W, H);
      }
    }
    check(`${T} guide: the picture is the reading's (the bar and what lies about it; the fibre to scale, its cone, its chart)`, !look.length, { bad: look.slice(0, 8), n: look.length });
    check(`${T} guide: the light, the far end's reading, guided up to 30° and not beyond, every label inside`, !bad.length, { bad: bad.slice(0, 8) });
    await close(P, `${T} guide`, W);
  }
  if (want("bend")) {
    const sc = screen("bend"), P = await open(W, H, "bend"), { page } = P, bad = [], look = [], where = {};
    for (const R of sc.controls[0].values) for (const o of sc.controls[1].values) {
      const F = await point(page, sc, [R, o]), n = F.length;
      for (const i of [0, Math.floor(n / 3), n - 1]) {
        await scrub(page, i);
        const s = await snap(page), tag = `${R} ${o} ${F[i].turn}°`, words = s.L.labels.map((b) => b.text);
        bad.push(...outside(s).map((x) => `${tag}: ${x}`));
        if (!s.L.measured) bad.push(`${tag}: no measured point`);
        look.push(...(await bendPicture(page, s, R, o, F[i], F)).map((x) => `${tag}: ${x}`));
        // rolled up again, the first ray runs straight between the walls (looked at where a piece spans many degrees)
        const U = s.L.turn, xy = U.way.map(([x, y]) => { const a = (x - U.l) / U.k * Math.PI / 180, r = U.R + (U.my - y) / U.ky; return [r * Math.cos(a), r * Math.sin(a)]; });
        let line = 0; for (let q = 2; q < xy.length; q++) { const [p0, p1, p2] = xy.slice(q - 2, q + 1), u = [p1[0] - p0[0], p1[1] - p0[1]], z = [p2[0] - p1[0], p2[1] - p1[1]]; if (Math.abs(u[0] * z[1] - u[1] * z[0]) < 0.01 * Math.hypot(...u) * Math.hypot(...z)) line++; }
        if (R <= 6 && (xy.length < 6 || line < 0.5 * (xy.length - 2))) bad.push(`${tag}: ${line} of ${xy.length - 2} pieces of the first ray go straight on`);
        const tight = [tr("tighter than allowed"), tr("tighter than the maker allows")].some((x) => words.includes(x));
        if (tight !== R < 25) bad.push(`${tag}: the maker's limit not said`);
        // the measured point at its value on the axis's own numbers
        const ax = s.L.labels.filter((b) => b.x < s.L.chart[0] + 40 && /^[\d.,]+$/.test(b.text) && b.y > s.L.chart[1]).map((b) => [Number(b.text.replace(",", ".")), b.y + b.h / 2]);
        const [v0, y0] = ax[0], [v1, y1] = ax.reduce((p, q) => (q[0] > p[0] ? q : p)), y = y0 + ((y1 - y0) * (F[n - 1].measured - v0)) / (v1 - v0);
        if (!near(s.L.measured[1], y, 3)) bad.push(`${tag}: the measured point at ${s.L.measured[1]}, its value at ${y}`);
        // the curves' names above the chart, not on it
        for (const b of s.L.labels) if ((b.text.startsWith(tr("dashed: the other limit")) || b.text === tr("even")) && b.y + b.h > y1) bad.push(`${tag}: «${b.text}» on the chart`);
        where[R] = s.L.measured;
        const e = y0 + ((y1 - y0) * (F[n - 1].loss_even - v0)) / (v1 - v0);
        if (!near(s.L.ends[0], e, 3)) bad.push(`${tag}: the full line is not the limit chosen: it ends at ${s.L.ends[0]}, its value at ${e}`);
        if (i !== 0 && i !== n - 1) {  // the rays as far as the fibre is bent, the chart's line there
          const at = async (deg) => (await column(page, U.l + U.k * deg)).filter((q) => RED(q) && near(q[0], U.my, 0.5 * U.ky)).length, c = s.L.chart;
          if (!(await at(F[i].turn - 15)) || (await at(F[i].turn + 15))) bad.push(`${tag}: the rays do not end at the turn's angle`);
          if (!(await cursorAt(page, c[0] + 40 + (F[i].turn / 380) * (c[2] - 52), c))) bad.push(`${tag}: no line at the position in the chart`);
        }
        if (i !== 0) await shot(page, `bend_${R}_${o}_${i === n - 1 ? "whole" : "part"}`, W, H);
      }
    }
    check(`${T} bend: the picture is the reading's (the turn's red part, outside, the names' colours, lost light orange)`, !look.length, { bad: look.slice(0, 8), n: look.length });
    check(`${T} bend: the measured point at its value, the maker's limit said below 25 mm, every label inside`, !bad.length, { bad: bad.slice(0, 8), where });
    await close(P, `${T} bend`, W);
    if (W >= 1000) {  // computed live, the chart is whole from the start: the run's own curves, not only its measured point
      const P = await open(W, H, "bend"), { page } = P, now = () => page.evaluate(() => { const c = [...document.querySelectorAll("canvas")].find((c) => c.__layout && c.__layout.mode === "bend"); return c && c.__layout.ends ? c.__layout : null; });
      await point(page, sc, [6, "jacket"]);
      // (a server with one worker refuses while another tab's run is open: tried again)
      for (let q = 0; q < 24 && !/[?&]id=/.test(page.url()); q++) { await page.locator(".dm-live").evaluate((e) => e.click()); await page.waitForURL(/[?&]id=/, { timeout: 5000 }).catch(() => {}); }
      let L = null; for (let q = 0; q < 300 && !(L = await now()); q++) await settle(page, 300);
      const px = L ? await page.evaluate(([x, y]) => { const c = [...document.querySelectorAll("canvas")].find((c) => c.__layout && c.__layout.mode === "bend"), k = c.width / c.__layout.w; return Array.from(c.getContext("2d").getImageData(Math.round(x * k), Math.round((y - 5) * k), 1, Math.round(10 * k)).data); }, [L.measured[0] - 5, L.ends[0]]) : [];
      let blue = 0; for (let q = 0; q < px.length; q += 4) if (px[q + 2] - px[q] > 60) blue++;
      check(`${T} bend: computed live, the loss's curve is drawn`, blue > 0 && !P.errs.filter((e) => !e.includes("409")).length, { ends: L && L.ends, errs: P.errs });
      const run = new URL(page.url()).searchParams.get("id");
      await P.ctx.close();
      if (run) await fetch(`${base}/api/runs/${run}`, { method: "DELETE" });
    }
  }
  if (want("lab")) {
    const lab = screen("lab"), P = await open(W, H, "lab"), { page } = P, bad = [], look = [], fit = [];
    for (let k = 0; k < lab.steps.length; k++) {
      await page.locator(".dm-screen:not([hidden]) .dm-steps button").nth(k).click();
      const mode = { refraction: "disc", critical: "disc", index: "paper", guide: "fibre" }[lab.steps[k].id];
      await page.waitForFunction((m) => { const c = document.querySelector(".dm-screen:not([hidden]) .dm-stage canvas"); return c && c.__layout && c.__layout.mode === m; }, mode, { timeout: 120000 });
      if (lab.steps[k].id === "refraction") await pick(page, lab.steps[k].controls[0], 5);
      await settle(page, 1500);
      const max = await page.evaluate(() => Number(document.querySelector(".dm-screen:not([hidden]) .dm-timeline").max));
      for (const f of [0.1, 0.8]) {
        if (lab.steps[k].id === "index" && f === 0.8) {  // the outline drawn 1 mm wide of the block: the crossings lie on the outline
          const c = lab.steps[k].controls.find((x) => (x.param || x.id) === "outline"); await pick(page, c, c.values[2]);
          await page.waitForFunction(() => { const L = document.querySelector(".dm-screen:not([hidden]) .dm-stage canvas").__layout; return L && L.paper && Math.abs((L.paper.E[1] - L.map.oy) / L.map.k + 1) < 0.01; }, null, { timeout: 120000 });
        }
        await scrub(page, Math.round(f * max));
        const s = await snap(page), M = s.L.map;
        bad.push(...outside(s).map((x) => `${lab.steps[k].id} at ${f}: ${x}`));
        if (lab.steps[k].id === "refraction") {
          const d = Math.hypot(s.L.first[2] - M.cx, s.L.first[3] - M.cy) / M.k;
          if (!near(d, 5, 0.15)) bad.push(`refraction, 5 mm off: the light meets the flat face ${d} mm from the centre`);
          if (Math.abs(M.ez[0] - 1) > 1e-9) bad.push("the exam kit's sheet turns");
        }
        if (lab.steps[k].id === "index") {  // the drawing's half-chords are the ruler's readings; the pencil joins the two crossings
          const g = s.L.paper, m = await page.evaluate(() => { const t = {}; for (const e of document.querySelectorAll(".dm-screen:not([hidden]) [data-readout]")) t[e.dataset.readout] = e.innerText; return t; });
          const gam = Math.atan2(g.O[0] - g.E[0], g.O[1] - g.E[1]), out = (g.Q[0] - g.E[0]) / M.k, said_ = s.L.labels.map((b) => Number((/^([\d.,]+)/.exec(b.text) || [0, "NaN"])[1].replace(",", ".")));
          if (!near(out, 40 * Math.sin(gam), 0.05) || !said_.some((x) => near(x, out, 0.051)) || !said_.some((x) => near(x, (g.E[0] - g.I[0]) / M.k, 0.051))) bad.push(`index at ${f}: chords ${out}, ${(g.E[0] - g.I[0]) / M.k}; written ${said_.filter(Number.isFinite)}`);
          const rd = Number((/([\d.,]+)\s*°/.exec(m.gamma || "") || [0, "NaN"])[1].replace(",", "."));
          if (!near((gam * 180) / Math.PI, rd, 0.06)) bad.push(`index at ${f}: the drawn ray at ${(gam * 180) / Math.PI}°, the reading ${rd}°`);
          // the block as traced round, turned either way and moved: drawn where the light bends
          const c = lab.steps[k].controls.find((x) => (x.param || x.id) === "outline"), own = c.values[f === 0.8 ? 2 : 0];
          for (const v of f === 0.8 ? c.values : [own]) {
            await pick(page, c, v); await settle(page, 500);
            const m_ = await page.evaluate(() => { const c = window.__lfLab.step().cur, F = c.pt.W.frames, i = document.querySelector(".dm-screen:not([hidden]) .dm-stage canvas").__layout.i; return { ...F[i].meta.meas, bench: c.pt.W.header.bench }; });
            look.push(...(await paperPicture(page, await snap(page), m_)).map((x) => `index at ${m_.alpha}°, outline ${JSON.stringify(v)}: ${x}`));
          }
          await pick(page, c, own); await settle(page, 300);
        }
        await shot(page, `lab_${lab.steps[k].id}_${f}`, W, H);
      }
      // the plot under the table: the part's fits to choose from; the light against the angle (part 3) names none, so no
      // line is laid through it and no numbers of one are written
      const plot = lab.steps[k].plot, fits = plot.fits && plot.fits.length ? plot.fits : [plot.fit].filter(Boolean);
      for (const f of [0.52, 0.6, 0.7, 0.8]) { await scrub(page, Math.round(f * max)); await page.locator(".dm-measure").evaluate((e) => e.click()); await settle(page, 250); }
      const w = await page.evaluate((name) => {
        const S = document.querySelector(".dm-screen:not([hidden])"), q = S.querySelector(`.dm-work select[aria-label="${name}"]`);
        return { rows: window.__lfLab.rows().length, choices: q ? q.options.length : null, chosen: q ? q.value : null, text: S.querySelector(".dm-fit").innerText.trim(), line: !!window.__lfLab.fit() };
      }, tr("fit"));
      if (w.rows !== 4 || (fits.length ? w.choices !== fits.length || !fits.includes(w.chosen) || !w.text : w.choices !== null || w.text || w.line)) fit.push({ part: lab.steps[k].id, fits, ...w });
    }
    check(`${T} lab: a fit where the part names one, none through the light against the angle`, !fit.length, { fit });
    check(`${T} lab: the sheet's picture is the reading's (the block where the light bends, the outline, the angles)`, !look.length, { bad: look.slice(0, 8), n: look.length });
    check(`${T} lab: the misplaced light drawn where it runs, every label inside`, !bad.length, { bad: bad.slice(0, 8) });
    await close(P, `${T} lab`, W);
  }
}
await br.close();
console.log(failed ? `${failed} failed` : "all passed");
process.exit(failed ? 1 : 0);
