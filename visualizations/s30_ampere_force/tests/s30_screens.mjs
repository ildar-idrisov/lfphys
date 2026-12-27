// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S30's screens in a browser (design lfphys/sources/explore_AB3_2026-12-25_design.md Part C; step W30), in the language of
// LFVIZ_LANG (en by default), at every viewport size given (1280x800 and 390x844 by default). Directions are the lesson, so
// this file holds its own rules of them and reads the pixels of what is drawn:
//  - the field goes to the right between the magnets (the north pole's dark half beside the gap on the left, the arrowheads
//    of the field's lines); ⊗ is a current away from the viewer, ⊙ one towards the viewer; the force on it is down for ⊗, up for ⊙
//    (I dl × B); the force on the magnets is the opposite one, and the balance's display has its sign;
//  - «Force on a wire»: the arrows' length is the reading to the drawing's scale; the stretches' arrows in the side view; the
//    chart of B along the wire at its middle and the rectangle of the same area, read by the chart's own numbers; the loop's
//    angle to the field and its point on the chart;
//  - «Coil»: at several angles each side's mark and arrow, the commutator's halves where the coil's sides are, the brushes'
//    turn, the point of the chart; «Motor lifts a weight»: the weight's height to scale, the displays' dots, the sheet's band;
//  - «Electron beam»: the circle's width on the picture's own scale of marks is the reading; which way the beam turns, for
//    either way of the field; the force to the inner side; the glass met or not as the run says; the close-up of the mark;
//  - «Two wires»: the arrows towards each other for currents one way, apart for opposite ones; the lines' arrowheads along the
//    field of two currents (μ0 I/2πr, this file's own);
//  - Watch: no caption covers a label; the wire's place, the current named and the motor's angle at every caption; Lab work: every
//    part draws, its plot stands; on a phone the readouts under the view; no horizontal scroll, no page error; screenshots.
// Run against a PRIVATE server (never the shared one on 8479) with S30's recordings and atlases built by the code under
// test, with this file and tests/browser/lfi18n.mjs copied beside it:
//   sh -c "cp /t/lfi18n.mjs /v/s30_ampere_force/tests/s30_screens.mjs /pw/ && node /pw/s30_screens.mjs 8735 [sizes] [screens]"
// VIEW_JS=<file>: that file is served as the world's view.js (a broken drawing must fail here: the mutants).
// Prints one JSON line per check and "all passed" or the number failed (exit code 1).
import { chromium } from "playwright";
import { mkdirSync, readFileSync } from "node:fs";
import { LANG, inLang, loadI18n } from "./lfi18n.mjs";

const port = process.argv[2] || "8735";
const SIZES = (process.argv[3] || "1280x800,390x844").split(",").map((s) => s.split("x").map(Number));
const ONLY = process.argv[4] ? process.argv[4].split(",") : null;
const WORLD = "s30_ampere_force", base = `http://127.0.0.1:${port}`, SHOTS = process.env.SHOTS || "/pw/shots";
const VIEW = process.env.VIEW_JS ? readFileSync(process.env.VIEW_JS, "utf8") : null;
mkdirSync(SHOTS, { recursive: true });
let failed = 0;
const check = (name, ok, info = {}) => { if (!ok) failed++; console.log(JSON.stringify({ check: `${LANG} ${name}`, ok: !!ok, ...(ok ? {} : info) })); };
const settle = (page, ms = 150) => page.evaluate((m) => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, m)))), ms);
const { t: tr } = await loadI18n(base);
const viz = await (await fetch(`${base}/api/viz/${WORLD}`)).json();
const screen = (id) => viz.screens.find((s) => s.id === id);
const want = (id) => !ONLY || ONLY.includes(id);
const RAD = Math.PI / 180, near = (a, b, tol) => Number.isFinite(a) && Number.isFinite(b) && Math.abs(a - b) <= tol;
const num = (x) => { const m = /^[-−–]?\s*[\d.,]+$/.test(x) ? x.replace(/[−–]/g, "-").replace(",", ".") : null; return m === null ? NaN : Number(m); };
const said = (v, digits) => v.toFixed(digits).replace(".", LANG === "ru" ? "," : ".");

// --- what is on the page ------------------------------------------------------------------------------------------------------
// A: the shared schematic's canvas, O: the field's lines and words over it, S: the second schematic, C: the world's own canvas
// («Compute live» opens the full player: the same drawing without a screen of the demonstration about it)
const BOX = `(document.querySelector(".dm-screen:not([hidden]) .s30-c") || document.querySelector(".s30-c"))`;
const PICK = `(n) => { const S = ${BOX}; return n === "A" ? S.querySelector(".s30-left canvas") : n === "O" ? S.querySelector(".s30-over") : n === "S" ? S.querySelector(".s30-right .canvas-wrap:not(.s30-own) canvas") : S.querySelector(".s30-canvas"); }`;
// (what a lab step's frame says of its bench goes over the header's here as well: the view must have done the same)
const snap = async (page) => { const s = await seenOn(page), q = s.sh; if (q && q.frame && q.frame.bench) q.header.bench = { ...q.header.bench, ...q.frame.bench }; return s; };
const seenOn = (page) => page.evaluate(`(() => {
  const pick = ${PICK}, box = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return b.width && b.height ? { l: b.left, t: b.top, r: b.right, b: b.bottom, w: b.width, h: b.height } : null; };
  const c = ${BOX}, D = c && c.closest(".dm-screen"), cap = D && D.querySelector(".dm-caption"), A = pick("A"), S = pick("S"), plain = (x) => x === undefined ? null : JSON.parse(JSON.stringify(x));
  return { L: plain((c || {}).__layout), A: plain((A || {}).__schematic), at: plain((A || {}).__at) || [], S: plain((S || {}).__schematic), atS: plain((S || {}).__at) || [], sh: plain(c && c.__shown), boxA: box(A), boxC: box(pick("C")), box: box(c), readouts: box(D && D.querySelector(".dm-stage > .dm-readouts")),
    caption: cap && !cap.hidden ? box(cap) : null, said: cap && !cap.hidden ? cap.innerText : "", W: innerWidth, sw: document.documentElement.scrollWidth };
})()`);
// the 3 × 3 pixels about every point (CSS px) of a canvas: [[[red, green, blue, alpha] × 9] …]
const spots = (page, cv, pts) => page.evaluate(`(([cv, pts]) => {
  const c = (${PICK})(cv), k = c.width / c.clientWidth, im = c.getContext("2d").getImageData(0, 0, c.width, c.height), cl = (v, n) => Math.max(0, Math.min(n - 1, v));
  const at = (x, y) => { const j = 4 * (cl(y, c.height) * c.width + cl(x, c.width)); return [im.data[j], im.data[j + 1], im.data[j + 2], im.data[j + 3]]; };
  return pts.map(([x, y]) => { const a = Math.floor(k * x), b = Math.floor(k * y), o = []; for (let v = -1; v <= 1; v++) for (let u = -1; u <= 1; u++) o.push(at(a + u, b + v)); return o; });
})(${JSON.stringify([cv, pts])})`);
const lit = (nine, f) => nine.some(f), core = (nine, f) => f(nine[4]);
const RED = ([r, g, b, a]) => a > 100 && r > 170 && r - b > 95 && r - g > 100;            // a force
const BLUE = ([r, g, b, a]) => a > 60 && b > 150 && b - r > 80;                          // a current's mark, a curve
const ORANGE = ([r, g, b]) => r > 190 && g > 80 && g < 190 && b < 110;                    // a display, a band
const GREEN = ([r, g, b]) => g > 170 && g - r > 40 && g > b;                             // the beam
const YELLOW = ([r, g, b]) => r > 190 && g > 150 && b < 120;
const GREY = ([r, g, b, a]) => a > 100 && r < 190 && Math.max(r, g, b) - Math.min(r, g, b) < 40;   // muted lines, ink
const DARK = ([r, g, b, a]) => a > 100 && r + g + b < 330;                                          // ink
const COPPER = ([r, g, b, a]) => a > 60 && r - b > 40 && r > g + 15;                               // a wire, the commutator
const LEAF = ([r, g, b]) => g - r > 50 && g - b > 30;                                              // the mean's line
const FAINT = ([r, g, b, a]) => a > 30 && b > 130 && b - r > 60;                                   // a field's line, half transparent
const PINK = ([r, g, b]) => r > 170 && r - b > 60 && g < 170;                                      // the positive charge on the dark ground
const line = (p, q, n) => Array.from({ length: n }, (_, i) => [p[0] + ((q[0] - p[0]) * i) / (n - 1), p[1] + ((q[1] - p[1]) * i) / (n - 1)]);
const share = (list, f) => list.filter((x) => lit(x, f)).length / Math.max(1, list.length);

// an arrow of the length and direction expected from its base: coloured to its tip and not past it nor behind it, its head there
async function arrow(page, cv, from, dir, len, f, what) {
  if (len < 9) return [];
  const at = (d, side = 0) => [from[0] + d * dir[0] - side * dir[1], from[1] + d * dir[1] + side * dir[0]];
  const [shaft, past, back, wing, neck] = [await spots(page, cv, line(at(2), at(len - 2), 24)), await spots(page, cv, [at(len + (len > 25 ? 5 : 3.5))]), await spots(page, cv, [at(-11)]),
    await spots(page, cv, [at(len - Math.min(8, 0.42 * len), Math.min(3.2, 0.16 * len)), at(len - Math.min(8, 0.42 * len), -Math.min(3.2, 0.16 * len))]), await spots(page, cv, [at(0.3 * len, 5), at(0.3 * len, -5)])];
  const bad = [];
  if (share(shaft, f) < 0.9) bad.push(`${what}: drawn on ${share(shaft, f).toFixed(2)} of ${len.toFixed(0)} px`);
  if (lit(past[0], f)) bad.push(`${what}: goes on past its ${len.toFixed(0)} px`);
  if (lit(back[0], f)) bad.push(`${what}: something of it behind its base`);
  if (len > 16 && !(wing.every((x) => lit(x, f)) && neck.filter((x) => lit(x, f)).length < 2)) bad.push(`${what}: no head at its tip`);
  return bad;
}
// a current's mark at C of radius r: ⊗ a cross, ⊙ a dot
async function mark(page, cv, C, r, into, what, f = BLUE) {
  const q = 0.62 * r * Math.SQRT1_2, v = await spots(page, cv, [[C[0] - q, C[1] - q], [C[0] + q, C[1] + q], [C[0] - q, C[1] + q], [C[0] + q, C[1] - q]]), n = v.filter((x) => (into ? lit : core)(x, f)).length;
  const m = await spots(page, cv, [C]);
  if (!lit(m[0], f)) return [`${what}: no mark`];
  return (into ? n >= 3 : n <= 1) ? [] : [`${what}: ${n} of 4 arms of a cross for a current ${into ? "away from" : "towards"} the viewer`];
}
// which way an arrowhead of a field's line points: wide behind the tip, nothing beside it (short: within its short stroke, 0.6 of it at most)
async function heads(page, list, dirOf, what, short = true) {
  let ok = 0, n = 0; const bad = [];
  for (const [a, b] of list) {
    const want_ = dirOf(b), d = [b[0] - a[0], b[1] - a[1]], len = Math.hypot(...d) || 1; if (!want_) continue;
    n++;
    const h = short ? Math.min(7, 0.6 * len) : 7, u = [d[0] / len, d[1] / len], p = [-u[1], u[0]], at = (s, t) => [b[0] - s * h * u[0] + t * h * p[0], b[1] - s * h * u[1] + t * h * p[1]];
    const v = await spots(page, "O", [at(0.85, 0.27), at(0.85, -0.27), at(0.12, 0.32), at(0.12, -0.32)]), ink = v.map((x) => (BLUE([...x[4].slice(0, 3), 255]) ? x[4][3] : 0));
    if (u[0] * want_[0] + u[1] * want_[1] > 0.6 && ink[0] + ink[1] > ink[2] + ink[3] + 80) ok++; else bad.push([Math.round(b[0]), Math.round(b[1])]);
  }
  return n >= 3 && ok >= 0.7 * n ? [] : [`${what}: ${ok} of ${n} arrowheads along the field, not those at ${JSON.stringify(bad.slice(0, 4))}`];
}
// the magnets: the darker half of each is north; in every magnet, the left ones and the right ones, it stands to the right, so the
// field goes to the right in the gap; the letters say the same; their places are the bench's
async function poles(page, s, y) {
  const G = s.A.bodies, m = s.A.pxPerM, bad = [], b = s.sh.header.bench, n = b.magnets, cell = (b.thick * m) / 2;
  const bright = async (x) => { const v = (await spots(page, "A", [[x, y]]))[0][4]; return (v[0] + v[1] + v[2]) / 3; };
  for (const [id, d] of [["Ml", -1], ["Mr", 1]]) {
    const C = G[id].anchors.centre, v = [];
    for (let j = 0; j < 2 * n; j++) v.push(await bright(C[0] + (j - n + 0.5) * cell));
    if (!v.every((x, j) => j % 2 === 0 || x < v[j - 1] - 25)) bad.push(`${id}'s halves, left to right, are ${v.map(Math.round)} bright: north (dark) must stand to the right in each magnet`);
    const x = (C[0] - G.Y.anchors.floor[0]) / m, want_ = (d * (b.yoke.inner - n * b.thick)) / 2;
    if (!near(x, want_, 2e-4)) bad.push(`${id} stands ${(1e3 * x).toFixed(1)} mm from the middle, not ${1e3 * want_}`);
  }
  const letters = s.at.filter((q) => /^[NS]$/.test(q[0])).sort((p, q) => p[1] - q[1]).map((q) => q[0]).join("");
  if (letters !== "SNSN") bad.push(`the poles' letters, left to right: ${letters}`);
  return bad;
}
// the solved field's lines where the run has them: from the middle O of the gap, m px a mm; up: the magnet lies on its back
// (its x upward, its z to the right). The share of their points drawn, each side for itself
async function linesAt(page, s, O, m, { mirror = true, up = false, clip = Infinity } = {}) {
  const b = s.sh.header.bench, out = [];
  for (const q of mirror ? [1, -1] : [1]) {
    const pts = b.lines.flatMap((p) => p.filter((_, i) => i % 2 === 1)).filter((v) => Math.abs(v[0]) < clip).map(([x, z]) => (up ? [O[0] + z * m, O[1] - q * x * m] : [O[0] + q * x * m, O[1] - z * m]))
      .filter(([x, y]) => x > 3 && y > 40 && x < s.boxA.w - 3 && y < s.boxA.h - 3);
    out.push(share(await spots(page, "O", pts), FAINT));
  }
  return out;
}
const gap = (G) => [(G.Ml.anchors.centre[0] + G.Mr.anchors.centre[0]) / 2, (G.Ml.anchors.centre[1] + G.Mr.anchors.centre[1]) / 2];
async function lines(page, s, off = false) {
  const G = s.A.bodies, m = 1e-3 * s.A.pxPerM, k = s.L.kind, b = s.sh.header.bench; if (!b.lines) return [];
  const v = k === "wires" ? await linesAt(page, s, G.Bw.C, m, { mirror: false }) : k === "swing" ? await linesAt(page, s, [G.P1.anchors.base[0], (G.P1.anchors.base[1] + G.P2.anchors.base[1]) / 2], m, { up: true })
    : await linesAt(page, s, gap(G), m, { clip: k === "force" ? 500 * (b.yoke.inner + 2 * b.yoke.wall) + 7 : Infinity });
  return v.every((x) => (off ? x < 0.12 : x > 0.9)) ? [] : [`the field's lines are drawn on ${v.map((x) => x.toFixed(2))} of their places${off ? " when they are off" : ""}`];
}
// a chart's own numbers: value → px by the labels at its left and under it
function axes(L, chart = L.chart) {
  const [x0, y0, w, h] = chart, q = L.labels.filter((b) => !b.over && Number.isFinite(num(b.text)) && b.x > 4 && b.x + b.w < L.w - 5);  // (one kept from the canvas's edge is off its tick)
  const Y = q.filter((b) => b.x + b.w < x0 + 1 && b.y > y0 - 14 && b.y < y0 + h + 6).map((b) => [num(b.text), b.y + b.size - 3.5]), X = q.filter((b) => b.y > y0 + h && b.y < y0 + h + 12 && b.y + b.size > y0 + h + 10).map((b) => [num(b.text), b.x + b.w / 2]);
  const fit = (p) => { if (p.length < 2) return null; const a = p.reduce((m, v) => (v[0] < m[0] ? v : m)), b = p.reduce((m, v) => (v[0] > m[0] ? v : m)); return (v) => a[1] + ((v - a[0]) * (b[1] - a[1])) / (b[0] - a[0]); };
  return { X: fit(X), Y: fit(Y), n: [X.length, Y.length], box: chart };
}
// a curve of a chart through the run's points, read by the chart's own numbers: the share of 80 places along it in its colour (NaN:
// fewer than five of them stand clear of the other curve: on a phone two may run within a line's width)
async function along(page, s, xs, ys, f, { ax = axes(s.L), from = xs[0], to = xs[xs.length - 1], but = () => false } = {}) {
  if (!ax.X || !ax.Y) return NaN;
  const at = (x) => { let k = xs.findIndex((v) => v >= x); k = Math.max(1, k < 0 ? xs.length - 1 : k); return ys[k - 1] + ((ys[k] - ys[k - 1]) * (x - xs[k - 1])) / (xs[k] - xs[k - 1]); };
  const [x0, y0, w, h] = ax.box, pts = Array.from({ length: 80 }, (_, i) => from + ((to - from) * (i + 0.5)) / 80).filter((x) => !but(x)).map((x) => [ax.X(x), ax.Y(at(x))]).filter(([x, y]) => x > x0 && x < x0 + w && y > y0 && y < y0 + h);
  return pts.length < 5 ? NaN : share(await spots(page, "C", pts), f);
}
const curve = async (page, s, xs, ys, f, what, o = {}) => { const v = await along(page, s, xs, ys, f, o); return (Number.isNaN(v) && ((o.dashed && s.L.phone) || o.covered)) || v >= (o.dashed ? 0.45 : 0.9) ? [] : [`${what}: on ${v.toFixed(2)} of its places`]; };
// what is written on the drawing: a text once and only once; a sentence that may be folded
const once = (s, text) => (s.L.labels.filter((x) => x.text === text).length === 1 ? [] : [`«${text}» is not written once`]);
const sentence = (s, text, yes = true) => (s.L.labels.map((x) => x.text).join(" ").includes(text) === yes ? [] : [`«${text.slice(0, 60)}» is ${yes ? "not written" : "written"}`]);
const says = (key, vars = {}) => Object.entries(vars).reduce((q, [k, v]) => q.replace(`{${k}}`, v), tr(key));
// a text of a schematic's canvas nearest to a place, at most d px away
const nearText = (at, texts, P, d = 24) => at.filter((q) => texts.includes(q[0])).map((q) => [q[0], Math.hypot((q[1] + q[3]) / 2 - P[0], (q[2] + q[4]) / 2 - P[1])]).filter((q) => q[1] <= d).sort((p, q) => p[1] - q[1]).map((q) => q[0])[0];
// the length of the horizontal arrow drawn to the right of a scale's text
async function scaleArrow(page, s, text, f) {
  const q = s.L.labels.find((x) => x.text === text); if (!q) return NaN;
  const y = q.y + q.size - 3, x0 = q.x + q.w + 1, x1 = s.L.w - 5, n = Math.round(2 * (x1 - x0)), v = await spots(page, "C", line([x0, y], [x1, y], n)), on = v.map((x, i) => (core(x, f) ? i : -1)).filter((i) => i >= 0);
  return on.length ? ((on[on.length - 1] - on[0]) * (x1 - x0)) / (n - 1) : NaN;
}
async function dotAt(page, s, x, y, f, what, r = 3) {
  const a = axes(s.L); if (!a.X || !a.Y) return [`${what}: the chart has ${a.n} numbers`];
  const p = [a.X(x), a.Y(y)], v = await spots(page, "C", [p, [p[0] - r, p[1]], [p[0] + r, p[1]], [p[0], p[1] - r], [p[0], p[1] + r]]), n = v.filter((q) => lit(q, f)).length;
  return n >= 5 ? [] : [`${what}: no point of the chart at ${x}, ${y} (${n} of 5)`];
}
// the labels outside their canvas, and those over one another
function overText(s) {  // two texts of the main drawing (the schematic's and those laid over it), or two of the second one, over one another
  const bad = [], all = [...s.at, ...((s.L && s.L.labels) || []).filter((b) => b.over).map((b) => [b.text, b.x, b.y + 1, b.x + b.w, b.y + b.size + 1])];
  for (const T of [all, s.atS]) for (let i = 0; i < T.length; i++) for (let j = i + 1; j < T.length; j++) {
    const [p, a, b, c, d] = T[i], [q, e, f, g, h] = T[j], w = Math.min(c, g) - Math.max(a, e), y = Math.min(d, h) - Math.max(b, f);
    if (String(p).trim() && String(q).trim() && w > 1.5 && y > 2.5) bad.push(`«${p}» and «${q}» lie over one another (${w.toFixed(0)} x ${y.toFixed(0)} px)`);
  }
  return bad;
}
function labels(s) {
  if (!s.L || !s.L.labels) return ["no layout"];
  const bad = [];
  for (const over of [true, false]) {
    const a = s.L.labels.filter((b) => b.over === over), W = (over ? s.boxA : s.boxC) || { w: 0, h: 0 };
    for (const b of a) if (b.x < -1 || b.y < -1 || b.x + b.w > W.w + 1 || b.y + b.h > W.h + 2) bad.push(`«${b.text}» is cut`);
    for (let i = 0; i < a.length; i++) for (let j = 0; j < i; j++) {
      const w = Math.min(a[i].x + a[i].w, a[j].x + a[j].w) - Math.max(a[i].x, a[j].x), h = Math.min(a[i].y + a[i].h, a[j].y + a[j].h) - Math.max(a[i].y, a[j].y);
      if (w > 2 && h > 4) bad.push(`«${a[j].text}» under «${a[i].text}»`);
    }
  }
  return bad;
}
const scale = (s, q) => { const r = (s.A.scales || []).find((x) => x.quantity === q); return r.px / r.value; };  // px per N by the drawn scale

// --- the benches: the faults of one picture ----------------------------------------------------------------------------------------
async function forcePicture(page, s, { phone, lab } = {}) {
  const { bench: b } = s.sh.header, m = s.sh.frame.meas, G = s.A.bodies, bad = [], loop = b.conductor === "loop", i = m.i === undefined ? b.i : m.i;
  const F = -Math.sign(i);  // the field to the right: a current away from the viewer (i > 0) is pushed down
  if (Math.sign(Math.round(1e4 * m.F)) !== F && Math.abs(m.F) > 1e-3) bad.push(`the reading F ${m.F} for i ${i}`);
  bad.push(...(await poles(page, s, G.Ml.anchors.centre[1] + 0.3 * b.up * s.A.pxPerM)));
  const k = scale(s, "F"), len = 1e-3 * Math.abs(m.F) * k, W = G[loop ? "Lp" : "W"];
  if (i) {
    const Q = G.Fw.arrows[0], R = G.Fm.arrows[0];
    if (!near(Math.hypot(Q.B[0] - Q.A[0], Q.B[1] - Q.A[1]), len, 0.02 * len + 0.6)) bad.push(`F is ${Math.hypot(Q.B[0] - Q.A[0], Q.B[1] - Q.A[1])} px long for ${len}`);
    bad.push(...(await arrow(page, "A", Q.A, [0, -F], len, RED, "F on the wire")), ...(await arrow(page, "A", R.A, [0, F], len, RED, "F′ on the magnets")));
    if (Math.abs(Q.A[0] - W.anchors.centre[0]) > 1 || Math.abs(Q.A[1] - W.anchors.centre[1]) > 14) bad.push("F does not start at the wire");
    if (!loop) bad.push(...(await mark(page, "A", W.C, Math.max(3.5, 0.72 * W.R), i > 0, "the wire")));
  }
  bad.push(...(await lines(page, s)));
  if (!phone && s.L.screen !== "watch") bad.push(...sentence(s, tr("left hand: the field into the palm, the fingers along the current, the thumb shows the force")));
  const pan = s.A.parts.find((p) => p.id === "B"), shown = said(m.m, 2).replace("-", "−");
  if (pan && pan.text && !pan.text.replace(/[-–]/g, "−").includes(shown)) bad.push(`the balance says «${pan.text}» for ${shown} g`);
  if (Math.abs(m.m) > 0.011 && Math.sign(m.m) !== F) bad.push(`the balance shows ${m.m} g`);
  if (s.L.heads) bad.push(...(await heads(page, s.L.heads, () => [1, 0], "between the magnets")));
  if (!loop) {  // the wire's height in the gap, up from the magnets' middle; the thin one's with its bow, up when the force is
    const up = (G.Ml.anchors.centre[1] - W.C[1]) / s.A.pxPerM, bow = b.bow ? b.bow.w.reduce((a, v) => (Math.abs(v) > Math.abs(a) ? v : a), 0) : 0;
    if (!near(up, b.z + bow, 2e-4)) bad.push(`the wire is drawn ${(1e3 * up).toFixed(1)} mm over the magnets' middle for ${1e3 * (b.z + bow)}`);
    if (b.bow && i && Math.sign(bow) !== F) bad.push(`the thin wire bows ${bow > 0 ? "up" : "down"}`);
  } else if (!near(Math.abs(W.b[0] - W.a[0]) / s.A.pxPerM, b.side * Math.cos(m.angle * RAD), 3e-4)) bad.push(`the loop's side is seen ${(1e3 * Math.abs(W.b[0] - W.a[0])) / s.A.pxPerM} mm wide`);
  if (!s.boxC && !loop) return bad;
  if (loop) {
    const S = s.S, La = S.bodies.La, a = Math.abs(Math.atan2(La.b[1] - La.a[1], La.b[0] - La.a[0])) / RAD, turned = Math.min(a, 180 - a);
    if (!near(Math.hypot(La.b[0] - La.a[0], La.b[1] - La.a[1]) / S.pxPerM, b.side, 3e-4)) bad.push("the loop's side from above has another length");
    if (s.atS.filter((q) => /^[NS]$/.test(q[0])).sort((p, q) => p[1] - q[1]).map((q) => q[0]).join("") !== "SNSN") bad.push("the poles' letters from above");
    if (!near(turned, m.angle, 0.6)) bad.push(`the loop stands at ${turned.toFixed(1)}° to the field for ${m.angle}°`);
    const at = (q) => (S.bodies[q].anchors.centre[0] - (La.a[0] + La.b[0]) / 2) / S.pxPerM, off = (b.gap + b.magnets * b.thick) / 2;
    if (!near(at("Ml"), -off, 5e-4) || !near(at("Mr"), off, 5e-4)) bad.push(`from above the magnets stand ${(1e3 * at("Ml")).toFixed(1)} and ${(1e3 * at("Mr")).toFixed(1)} mm from the loop, not ${(1e3 * off).toFixed(1)}`);
    if (La.a && s.L.chart) {  // its share of the force at 90° and the sine (this file's own) where the two are apart
      const T = b.turn, wave = T.angle.map((q) => Math.sin(q * RAD)), ax = axes(s.L), far = (x) => { const k = T.angle.findIndex((q) => q >= x); return Math.abs(ax.Y(T.share[k]) - ax.Y(wave[k])) < 4; };
      bad.push(...(await dotAt(page, s, m.angle, m.share, BLUE, "the loop's share")), ...(await curve(page, s, T.angle, T.share, BLUE, "the share against the angle")), ...(await curve(page, s, T.angle, wave, GREY, "the sine", { dashed: true, but: far })),
        ...once(s, tr("in these magnets' field")), ...once(s, tr("dashed: the sine")));
    }
    return bad;
  }
  // the side view: up where the section's force is up; the current to the far end (right) when it goes away from the viewer
  const M = s.L.magnet;
  if (i && s.L.bow) {
    const wy = s.L.bow[s.L.bow.length >> 1][1], half = async (up) => { let n = 0; for (const [a] of s.L.force) { const v = await spots(page, "C", line([a[0], wy - up * 5], [a[0], wy - up * 13], 6)); if (v.some((x) => lit(x, RED))) n++; } return n; };
    const [up, dn] = [await half(1), await half(-1)];
    const most = Math.max(...s.L.force.map(([a, q]) => Math.abs(q[1] - a[1])));
    if (most > 3 && !(F > 0 ? up >= 3 && dn === 0 : dn >= 3 && up === 0)) bad.push(`the stretches' arrows: ${up} up, ${dn} down for a force ${F > 0 ? "up" : "down"}`);
    // the current's arrow under the wire: its head wide behind the tip
    const X = (y) => s.L.bow[0][0] + ((y + 100) * (s.L.bow[s.L.bow.length - 1][0] - s.L.bow[0][0])) / 200, y = s.L.bow[0][1] + 13, wide = async (x) => (await spots(page, "C", [[x, y - 2.6], [x, y + 2.6]])).filter((q) => lit(q, DARK)).length;
    const [left, right] = [await wide(X(-88) + 5.5), await wide(X(-70) - 5.5)]; if (!(i > 0 ? right === 2 && left === 0 : left === 2 && right === 0)) bad.push(`the current's arrow in the side view: heads ${left} at its left, ${right} at its right end for i ${i}`);
    bad.push(...once(s, "I"));
    if (!near(M[2] / (s.L.bow[s.L.bow.length - 1][0] - s.L.bow[0][0]), b.along / 0.2, 0.02)) bad.push("the magnet's length beside the wire's");
    // the longest of the stretches' arrows, read from the pixels: its length per ampere (a lab part's currents must share it)
    const [a, q] = s.L.force.reduce((x, y) => (Math.abs(y[0][1] - y[1][1]) > Math.abs(x[0][1] - x[1][1]) ? y : x)), len = Math.abs(q[1] - a[1]), dir = Math.sign(q[1] - a[1]);
    if (share(await spots(page, "C", line([a[0], a[1]], [q[0], q[1] - dir * 1.5], 12)), RED) < 0.7 || lit((await spots(page, "C", [[q[0], q[1] + dir * 5]]))[0], RED)) bad.push(`the longest stretch's arrow is not ${len.toFixed(0)} px long`);
    s.perAmpere = len / Math.abs(i);
    // to the scale printed: 2 mN on a centimetre are 0.2 N/m; the greatest is the middle's |i|·B, long enough to be read
    const u = await scaleArrow(page, s, says("{f} mN on a centimetre of wire", { f: 2 }), RED), want_ = ((Math.abs(i) * 1e-3 * Math.max(...b.profile.B)) / 0.2) * u;
    if (!near(len, want_, 1.5 + 0.06 * want_)) bad.push(`the longest stretch's arrow is ${len.toFixed(0)} px, ${want_.toFixed(0)} by the scale printed (${u.toFixed(0)} px)`);
    if (!lab && Math.abs(i) === 6 && b.magnets === 2 && !phone && len < 30) bad.push(`the stretches' arrows are ${len.toFixed(0)} px at the greatest force`);
  }
  if (s.L.bow) {  // the wire and its bow, the magnet behind it at its own height, to one scale
    const A = s.L.bow[0], mm = (s.L.bow[s.L.bow.length - 1][0] - A[0]) / 200, bow = b.bow ? b.bow.w[b.bow.w.length >> 1] * 1e3 : 0, up = 1e3 * b.up, z0 = 1e3 * b.z;
    const v = await spots(page, "C", [[A[0] + 8 * mm, A[1]], [A[0] + 100 * mm, A[1] - bow * mm]]); if (!v.every((x) => lit(x, COPPER))) bad.push(`the wire from the side: not at its end or not bowed by ${bow} mm in its middle`);
    if (Math.abs(bow) * mm > 6 && lit((await spots(page, "C", [[A[0] + 100 * mm, A[1] + bow * mm]]))[0], COPPER)) bad.push("the wire from the side bows the other way");
    const x = A[0] + (100 - 500 * b.along + 1.5) * mm, [t0, t1] = [A[1] - (up / 2 - z0) * mm, A[1] + (up / 2 + z0) * mm], g = (await spots(page, "C", [[x, t0 + 5], [x, t0 - 5], [x, t1 - 5], [x, t1 + 5]])).map((q) => q[4][0]);
    if (!(g[0] < 240 && g[1] > 244 && g[2] < 240 && g[3] > 244)) bad.push(`the magnet from the side does not stand from ${(up / 2 - z0).toFixed(0)} mm over the wire to ${(up / 2 + z0).toFixed(0)} under it (${g})`);
    if (b.bow && i) bad.push(...once(s, says("bow {w} mm", { w: said(Math.abs(m.bow), 1) })));
    if (lab) bad.push(...once(s, says("the magnet's length along the wire: {l} mm", { l: said(1e3 * b.along, 0) })));
  }
  if (!lab && s.L.chart) {
    const a = axes(s.L); if (!a.X || !a.Y) return [...bad, `the chart of B has ${a.n} numbers`];
    let top = -1;  // (five columns within 5 mm of the middle: the rectangle's dashed top lies on the curve there)
    for (const dx of [-5, -2.5, 0, 2.5, 5]) { const col = await spots(page, "C", line([a.X(dx), a.Y(m.B0) - 14], [a.X(dx), a.Y(m.B0) + 14], 57)), q = col.findIndex((x) => lit(x, (p) => BLUE(p) && p[2] - p[0] > 120)); if (q >= 0 && (top < 0 || q < top)) top = q; }
    if (!near(top, 28, phone ? 6 : 5)) bad.push(`B in the middle: the curve stands ${top < 0 ? "nowhere" : `${(top - 28) / 2} px off`} at ${m.B0} mT`);
    for (const e of [-1, 1]) { const v = share(await spots(page, "C", line([a.X((e * m.Leff) / 2), a.Y(0.08 * m.B0)], [a.X((e * m.Leff) / 2), a.Y(0.9 * m.B0)], 40)), ORANGE); if (v < 0.3) bad.push(`the rectangle's side is not at ${(e * m.Leff) / 2} mm (${v})`); }
    bad.push(...(await curve(page, s, b.profile.y, b.profile.B, BLUE, "B along the wire", { ax: a, but: (y) => Math.abs(Math.abs(y) - m.Leff / 2) < 3 })));
    // the magnet's ends on the axis, the numbers of the area and of the length
    for (const e of [-1, 1]) { const y = a.Y(0) - 8, x = a.X(e * 500 * b.along), v = (await spots(page, "C", [[x, y], [x - 5, y], [x + 5, y]])).map((q) => Math.min(...q.map((p) => p[0] + p[1] + p[2]))); if (!(v[0] < Math.max(v[1], v[2]) - 60)) bad.push(`no tick at the magnet's end, ${e * 500 * b.along} mm (${v})`); }
    bad.push(...once(s, says("the area: {s} mT·m", { s: said(m.S, 2) })), ...once(s, says("the same area: {l} mm", { l: said(m.Leff, 1) })));
  }
  return bad;
}
async function coilPicture(page, s, { com = true } = {}) {
  const { bench: b } = s.sh.header, f = s.sh.frame, G = s.A.bodies, m = s.A.pxPerM, bad = [], C = G.Ar.C, th = f.bodies.Ar.theta, i = f.bodies.Ar.i, r = b.side_r * m, k = scale(s, "F");
  const e = [-Math.sin(th), -Math.cos(th)];  // px: 90° counterclockwise of the normal, where side 0 is
  bad.push(...(await poles(page, s, G.Ml.anchors.centre[1] + 0.38 * b.up * m)));
  for (const [q, d] of [[0, 1], [1, -1]]) {
    const P = [C[0] + d * r * e[0], C[1] + d * r * e[1]], into = d * i < 0;  // i > 0 goes round right-handed about the normal: at side 0 it comes to the viewer
    if (Math.hypot(G.Ar.anchors[`side${q}`][0] - P[0], G.Ar.anchors[`side${q}`][1] - P[1]) > 1) bad.push(`side ${q} is drawn elsewhere than at ${(th / RAD).toFixed(0)}°`);
    if (!i) continue;
    bad.push(...(await mark(page, "A", P, G.Ar.markR, into, `side ${q} at ${(th / RAD).toFixed(0)}°`)));
    const v = f.bodies[`F${q}`].v, n = Math.hypot(...v), Q = G[`F${q}`].arrows[0];
    if (n * k < 9) continue;
    if (into ? v[1] >= 0 : v[1] <= 0) bad.push(`side ${q}: a current ${into ? "away" : "towards the viewer"} pushed ${v[1] > 0 ? "up" : "down"}`);
    const O = G[`F${1 - q}`].arrows[0], meet = O && Math.hypot(O.B[0] - Q.B[0], O.B[1] - Q.B[1]) < 14;  // (beside the dead point both point at the shaft, tip to tip)
    bad.push(...(await arrow(page, "A", Q.A, [v[0] / n, -v[1] / n], n * k, RED, `F on side ${q} at ${(th / RAD).toFixed(0)}°`)).filter((x) => !(meet && x.includes("goes on past"))));
  }
  if (s.L.heads) bad.push(...(await heads(page, s.L.heads, () => [1, 0], "between the poles")));
  if (com && G.Cm) {  // half 0, the darker copper, stands on side 0's side; the brushes at the bench's angle
    const R = G.Cm.R - G.Cm.ring / 2, at = (d) => [G.Cm.C[0] + d * R * e[0], G.Cm.C[1] + d * R * e[1]], v = await spots(page, "A", [at(1), at(-1)]), light = v.map((x) => x[4][2]);
    if (!(light[0] < light[1] - 40)) bad.push(`the commutator's halves at ${(th / RAD).toFixed(0)}° are changed over (${light})`);
    const a = b.brush * RAD, br = (d, u) => [G.Cm.C[0] + d * Math.cos(a) * u, G.Cm.C[1] - d * Math.sin(a) * u], w = await spots(page, "A", [br(1, G.Cm.R + 0.5 * 0.012 * m), br(-1, G.Cm.R + 0.5 * 0.012 * m)]);
    // the brushes' signs: the shaft's near end is seen, half 0 leads to side 0's near end: where the current enters by it, it goes
    // away from the viewer along side 0. In the gaps (±15° about the coil's normal) a brush touches neither half
    const on0 = [1, -1].map((d) => d * (Math.cos(a) * e[0] - Math.sin(a) * e[1])), plus = [1, -1].map((d) => nearText(s.at, ["+", "−"], br(d, G.Cm.R + 0.012 * m), 22));
    if (plus.includes(undefined) || plus[0] === plus[1]) bad.push(`the brushes' signs: ${plus}`);
    else if (i) { const k = on0[0] > 0 ? 0 : 1; if ((plus[k] === "+") !== (i < 0)) bad.push(`at ${(th / RAD).toFixed(0)}° the brush on half 0 is «${plus[k]}», side 0's current goes ${i < 0 ? "away" : "towards the viewer"}`); }
    if (!i !== Math.abs(on0[0]) < Math.sin(b.dead * RAD) - 0.01 && Math.abs(Math.abs(on0[0]) - Math.sin(b.dead * RAD)) > 0.02 && s.L.kind === "coil") bad.push(`a current ${i} with a brush ${(Math.asin(Math.abs(on0[0])) / RAD).toFixed(0)}° from the gap's middle`);
    const ring = await spots(page, "A", Array.from({ length: 360 }, (_, q) => [G.Cm.C[0] + R * Math.cos(q * RAD), G.Cm.C[1] - R * Math.sin(q * RAD)])), open = ring.map((x, q) => (core(x, COPPER) ? -1 : q)).filter((q) => q >= 0);
    const out = open.filter((q) => Math.abs(Math.sin(q * RAD - th)) > Math.sin((b.dead + 9) * RAD)).length;
    if (!near(open.length, 4 * b.dead, 24) || out > 2) bad.push(`the commutator's gaps take ${open.length}° of the ring for ${4 * b.dead}, ${out}° of them off the coil's normal`);
    if (!w.every(([, , , , c]) => c[3] > 200 && Math.max(c[0], c[1], c[2]) - Math.min(c[0], c[1], c[2]) < 40 && c[0] > 60 && c[0] < 200)) bad.push(`no brushes at ${b.brush}°`);
  }
  if (b.width && !near((2 * G.Ar.w) / m, b.width, 3e-4)) bad.push("the former's width");
  bad.push(...(await lines(page, s)));
  if (com) bad.push(...sentence(s, tr("The commutator is drawn at the end of the shaft nearer to you."), b.brush !== null));
  if (s.L.chart && s.L.kind === "coil") bad.push(...(await torqueChart(page, s)));
  if (s.L.chart && s.L.kind === "start") bad.push(...(await turnedChart(page, s)));
  return bad;
}
async function torqueChart(page, s, { uniform = true } = {}) {  // the torque, the uniform field's −N·I·A·B·sin θ dashed, the mean
  const b = s.sh.header.bench, m = s.sh.frame.meas, c = b.curve, a = axes(s.L), bad = [], apart = (x, u, v) => Math.abs(a.Y(u) - a.Y(v)) < 4, k = (x) => c.theta.findIndex((q) => q >= x);
  bad.push(...(await dotAt(page, s, m.theta, m.T, BLUE, "the torque now")), ...(await curve(page, s, c.theta, c.T, BLUE, "the torque")));
  const v = await along(page, s, c.theta, c.Tu, GREY, { but: (x) => apart(x, c.Tu[k(x)], c.T[k(x)]) || Math.abs(a.Y(c.Tu[k(x)]) - a.Y(0)) < 3 || Math.abs(x - m.theta) < 4 });
  if (Number.isFinite(v) && !(uniform ? v > 0.4 : v < 0.25)) bad.push(`the uniform field's curve: on ${v.toFixed(2)} of its places, ${uniform ? "to be drawn" : "taken off"}`);
  // (its value at this angle is this file's own: with leads the full −sin, with a commutator turned over by the brushes)
  if (b.brush === null && Math.abs(m.Tu) > 0.05 && Math.sign(m.Tu) !== -Math.sign(m.I * Math.sin(m.theta * RAD))) bad.push(`the uniform field's torque ${m.Tu} at ${m.theta}°`);
  bad.push(...(await curve(page, s, [0, 360], [b.mean, b.mean], LEAF, "the mean's line", { dashed: true, but: (x) => apart(x, c.T[k(x)], b.mean) || Math.abs(x - m.theta) < 4 })), ...once(s, says("mean {m}", { m: said(b.mean, 2) })), ...once(s, tr("computed")));
  return bad;
}
async function turnedChart(page, s) {  // the turns against the time, no further than now
  const b = s.sh.header.bench, m = s.sh.frame.meas, c = b.trace, j = Math.max(1, c.turned.findIndex((v) => v >= m.turned)), now = c.t[j - 1] + ((c.t[j] - c.t[j - 1]) * (m.turned - c.turned[j - 1])) / (c.turned[j] - c.turned[j - 1]);  // (the coil that runs only turns on)
  const bad = await dotAt(page, s, now, m.turned, BLUE, "the turns now"); if (now < 0.05 * b.end) return bad;
  bad.push(...(await curve(page, s, c.t, c.turned, BLUE, "the turns", { to: now })));
  if (now < 0.9 * b.end) { const v = await along(page, s, c.t, c.turned, BLUE, { from: now + 0.03 * b.end }); if (v > 0.1) bad.push("the turns are drawn beyond now"); }
  return bad;
}
async function hoistPicture(page, s, { phone = false } = {}) {
  const { bench: b } = s.sh.header, m = s.sh.frame.meas, G = s.A.bodies, bad = [], k = s.A.pxPerM, table = G.Tb ? G.Tb.O[1] : NaN, W = G.W;
  if (!near((table - W.anchors.bottom[1]) / k, 0.01 * m.x, 0.004)) bad.push(`the weight hangs ${((table - W.anchors.bottom[1]) / k).toFixed(3)} m over the table for ${m.x} cm`);
  const body = await spots(page, "A", [[W.anchors.bottom[0], W.anchors.bottom[1] - 3], [W.anchors.bottom[0], W.anchors.bottom[1] + 7]]), bright = body.map((x) => x[4][0] + x[4][1] + x[4][2]);
  if (!(bright[0] < 520) || (m.x > 5 && bright[1] < 560)) bad.push(`no weight at its height (${bright})`);
  // the drum of 7 mm at the thread's top, the same ten times larger; turned clockwise by x/r its thread hangs at the left edge
  for (const [id, n] of [["D", 1], ["Di", 10]]) if (!near(G[id].r / k, n * b.radius, 2e-4)) bad.push(`${id}'s radius is ${G[id].r / k} m`);
  const D = G.D, E = G.Di, f = -(0.01 * m.x) / b.radius, sp = (q, d) => [E.C[0] + q * d * E.r * Math.cos(f), E.C[1] - q * d * E.r * Math.sin(f)], rim = await spots(page, "A", Array.from({ length: 40 }, (_, q) => [E.C[0] + E.r * Math.cos((q * Math.PI) / 20), E.C[1] - E.r * Math.sin((q * Math.PI) / 20)]));
  if (share(rim, GREY) < 0.9) bad.push("the enlarged drum's rim is not drawn");
  const [ray, back] = [share(await spots(page, "A", line(sp(0.3, 1), sp(0.85, 1), 10)), GREY), share(await spots(page, "A", line(sp(0.3, -1), sp(0.85, -1), 10)), GREY)];
  if (!(ray > 0.8 && back < 0.5)) bad.push(`the drum's spoke is not at ${((f / RAD) % 360).toFixed(0)}° (${ray}, ${back})`);
  if (!near(W.anchors.top[0], D.C[0] - D.r, 0.6)) bad.push("the thread does not leave the drum at its left edge");
  if (W.anchors.top[1] - D.C[1] > 24 && share(await spots(page, "A", line([D.C[0] - D.r, D.C[1] + 6], [D.C[0] - D.r, W.anchors.top[1] - 4], 12)), GREY) < 0.9) bad.push("the thread is not drawn from the drum's left edge to the weight");
  if (s.boxA && share(await spots(page, "O", line([E.C[0] - E.r, E.C[1] + 3], [E.C[0] - E.r, E.C[1] + 0.9 * E.r], 9)), DARK) < 0.9) bad.push("the enlarged drum's thread is not at its left edge");
  const words = s.at.map((q) => q[0].replace(/\u00a0/g, " "));
  bad.push(...once(s, tr("the drum, 10 times larger")), ...once(s, tr("both meters: Fluke 87V; GS: the supply")));
  if (words.filter((q) => q === `GS ${said(b.V, 0)} ${tr("V")}`).length !== 1) bad.push(`the supply is not named with its ${b.V} V`);
  if (!words.some((q) => { const v = /^h = ([\d.,]+) /.exec(q); return v && q.endsWith(` ${tr("cm")}`) && near(num(v[1]), m.x, 0.06 + 0.005 * m.x); })) bad.push(`the height ${m.x} cm is not written: ${words.filter((q) => q.startsWith("h"))}`);
  for (const [id, c] of [["AM", "A"], ["VM", "V"]]) {
    const P = s.A.parts.find((q) => q.id === id).xy, name = nearText(s.at, ["A", "V", "M"], P, 6); if (name !== c) bad.push(`the meter ${id} is marked «${name}»`);
    const v = m[id === "AM" ? "I_A" : "U_V"], q = words.map((x) => new RegExp(`^\\[([\\d.,−-]+) ${tr(c)}\\]$`).exec(x)).filter(Boolean).map((x) => x[1]);
    if (v !== null && v !== undefined && !(q.length === 1 && /[.,]\d\d/.test(q[0]) && near(num(q[0]), v, 0.51 * 10 ** -(q[0].length - 1 - q[0].search(/[.,]/))))) bad.push(`${id} says ${JSON.stringify(q)} for ${v}`);
  }
  if (phone) {  // the circuit stands beside the thread: no meter's reading may lie where the weight and its name go by
    const g = s.at.find((q) => new RegExp(`^\\d+\\s${tr("g")}$`).test(q[0]) && Math.abs(q[2] - W.anchors.bottom[1]) < 30), right = Math.max(...s.at.filter((q) => /^\[/.test(q[0])).map((q) => q[3]));
    if (!g || !(right < Math.min(g[1], W.anchors.bottom[0] - 8))) bad.push(`a meter's reading ends at ${right}, the weight's name is ${g}`);
  }
  if (s.L.chart) {
    const seen = b.shown.filter((q) => q[0] <= m.t + 1e-9), L = { ...s.L, labels: s.L.labels.filter((x) => x.y < s.L.chart[1] + s.L.chart[3] + 14) }, a = axes(L);
    bad.push(...(await dotAt(page, { ...s, L }, m.t, m.I, (p) => BLUE(p) || ORANGE(p), "the current now", 2)));
    for (const [t, v] of seen) if (Math.abs(t - m.t) > 0.04 && !lit((await spots(page, "C", [[a.X(t), a.Y(v)]]))[0], ORANGE)) bad.push(`no display at ${t} s`);
    if (s.L.shown !== seen.length) bad.push(`${s.L.shown} displays for ${seen.length}`);
    // the current so far and nothing beyond now
    const c = b.trace, last = c.t[c.t.length - 1], off = (x) => b.shown.some((q) => Math.abs(q[0] - x) < 0.03 * last);
    if (m.t > 0.1 * last) bad.push(...(await curve(page, s, c.t, c.I, BLUE, "the current", { ax: a, from: 0.03 * last, to: m.t, but: off, covered: c.t.length > 3 && s.L.on.displays })));
    if (m.t < 0.85 * last) { const v = await along(page, s, c.t, c.I, BLUE, { ax: a, from: m.t + 0.05 * last }); if (v > 0.1) bad.push("the current is drawn beyond now"); }
  }
  if (s.L.band) {
    const low = s.L.labels.filter((x) => x.y > s.L.chart[1] + s.L.chart[3] + 30), y1 = Math.max(...low.filter((x) => Number.isFinite(num(x.text)) && x.x + x.w < s.L.chart[0]).map((x) => x.y + x.size - 3.5));
    const ys = low.filter((x) => Number.isFinite(num(x.text)) && x.x + x.w < s.L.chart[0]).map((x) => [num(x.text), x.y + x.size - 3.5]), xs = low.filter((x) => Number.isFinite(num(x.text)) && x.y > y1).map((x) => [num(x.text), x.x + x.w / 2]);
    const fit = (p) => { const a = p[0], c = p[p.length - 1]; return (v) => a[1] + ((v - a[0]) * (c[1] - a[1])) / (c[0] - a[0]); }, X = fit(xs), Y = fit(ys), v = share(await spots(page, "C", line([X(b.mass), Y(b.band[0]) - 2], [X(b.mass), Y(b.band[1]) + 2], 20)), ORANGE);
    const past = await spots(page, "C", [[X(b.mass), Y(b.band[1]) - 6]]);
    // on either side of the point too: below it down to the least, above it up to the greatest
    const e = m.eta_s, sides = [[Y(b.band[0]) - 1.5, Y(e) + 7], [Y(e) - 7, Y(b.band[1]) + 1.5]].filter(([q, r]) => Math.abs(q - r) > 4 && (q > r));
    for (const [q, r] of sides) { const u = share(await spots(page, "C", line([X(b.mass), q], [X(b.mass), r], 10)), ORANGE); if (u < 0.7) bad.push(`the sheet's band is missing between ${r.toFixed(0)} and ${q.toFixed(0)} px (${u})`); }
    if ((Y(b.band[0]) - Y(b.band[1]) > 16 && v < 0.5) || lit(past[0], ORANGE)) bad.push(`the sheet's band ${b.band} % at ${b.mass} g is drawn on ${v} of its height`);
    const Lo = { X, Y, box: s.L.low }, ln = b.lines;
    bad.push(...(await curve(page, s, ln.m, ln.eta, BLUE, "the efficiency against the weight", { ax: Lo, but: (x) => Math.abs(x - b.mass) < 6 })));
    const dot = [X(b.mass), Y(m.eta_s)], u = await spots(page, "C", [dot, [dot[0] - 3, dot[1]], [dot[0] + 3, dot[1]]]); if (!u.every((x) => lit(x, BLUE))) bad.push(`no point at ${b.mass} g, ${m.eta_s} %`);
    if (!low.some((x) => x.text.startsWith(`${said(b.band[0], 0)}–${said(b.band[1], 0)}`))) bad.push("the band's numbers are not written");
  }
  if (s.L.low && b.mass > Math.max(...b.lines.m)) bad.push(...once(s, says("{m} g is more than it can hold: {g} g", { m: said(b.mass, 0), g: said(b.greatest, 0) })));
  if (s.L.low && b.mass <= Math.max(...b.lines.m) && !s.L.band) bad.push("no band of the sheet");
  return bad;
}
const WHITE = ([r, g, b]) => r > 175 && g > 180 && b > 185 && b - r < 30;                          // the velocity
async function beamPicture(page, s, { phone = false, mark: sel = false } = {}) {
  const { bench: b } = s.sh.header, f = s.sh.frame, m = f.meas, bad = [], [cx, cy, R] = s.L.bulb;
  const i = f.beam.i === undefined || f.beam.i === null ? (m.i === undefined ? b.i : m.i) : f.beam.i, Bz = Math.sign((i * (b.signs[0] + b.signs[1])) / 2);
  // the picture's own scale: the marks' numbers stand 3 px over their marks
  const q = s.L.labels.filter((x) => Number.isFinite(num(x.text)) && Math.abs(x.x - cx) < 30 && num(x.text) >= 20 && num(x.text) % 20 === 0).map((x) => [num(x.text), x.y + x.size + 3]), lo = q.reduce((a, v) => (v[0] < a[0] ? v : a)), hi = q.reduce((a, v) => (v[0] > a[0] ? v : a)), k = (lo[1] - hi[1]) / (hi[0] - lo[0]), gun = lo[1] + lo[0] * k;
  if (q.length !== 6 || !near(R / k, 80, 0.8)) bad.push(`${q.length} marks, the bulb ${(R / k).toFixed(1)} mm`);
  if (m.d !== null && m.d !== undefined) {
    const col = await spots(page, "C", line([cx, gun - 2 * k * 80], [cx, gun - 8 * k], 700)), top = col.findIndex((x) => core(x, GREEN)), d = (gun - (gun - 160 * k + (top * 152 * k) / 699)) / k;
    if (top >= 0 && !near(d, m.d, 1.5) || top < 0) bad.push(`the circle is ${d.toFixed(1)} mm wide on the picture's scale for ${m.d}`);
  }
  // an electron (q < 0) that leaves to the right in a field towards the viewer is pushed up
  const p = s.L.path, n = p.length, j = Math.round(0.12 * n), dy = gun - p[j][1], hitThere = (await spots(page, "C", [p[j], p[Math.round(0.3 * n)]])).every((x) => lit(x, GREEN));
  if (!hitThere) bad.push("the path is not drawn along the run's");
  if (Bz && Math.abs(m.d === null ? 0 : 1) && Math.sign(dy) !== Bz) bad.push(`the beam turns ${dy > 0 ? "up" : "down"} in a field ${Bz > 0 ? "towards" : "away from"} the viewer`);
  if (s.L.field !== Bz && Bz) bad.push("the field's marks have the other sign");
  if (Bz) for (const y of [-20, 20]) bad.push(...(await mark(page, "C", [cx - 66 * k, cy - y * k], 5.5, Bz < 0, "the coils' field", ([r, g, bb]) => bb > 150 && bb - r > 50 && bb > g + 20)));
  // the velocity and the force where the run has them, as long as the readings by the scales printed in the corner
  const [ls, lf] = [await scaleArrow(page, s, says("speed {v} thousand km/s", { v: 10 }), WHITE), await scaleArrow(page, s, says("force {f}·10⁻¹⁵ N", { f: 2 }), ORANGE)], B = f.beam, X = (x) => cx + k * x, Y = (y) => cy - k * y;
  const A = [X(B.at[0]), Y(B.at[1])], nv = Math.hypot(B.v[0], B.v[1]), nf = Math.hypot(B.F[0], B.F[1]), lenV = (m.v / 10) * ls, lenF = (m.F / 2) * lf, u = [B.v[0] / nv, -B.v[1] / nv];
  if (!(ls > 15 && lf > 15)) bad.push(`the scales' arrows are ${ls} and ${lf} px long`);
  if (!near(Math.hypot(...B.v), m.v, 0.002 * m.v) || !near(Math.hypot(...B.F), m.F, 0.01 * m.F + 1e-3)) bad.push(`the run's arrows ${B.v}, ${B.F} for v ${m.v}, F ${m.F}`);
  const tipV = [A[0] + lenV * (nv / m.v) * u[0], A[1] + lenV * (nv / m.v) * u[1]], beyond = await spots(page, "C", [[tipV[0] + 6 * u[0], tipV[1] + 6 * u[1]]]);
  if (share(await spots(page, "C", line([A[0] + 3 * u[0], A[1] + 3 * u[1]], [tipV[0] - 3 * u[0], tipV[1] - 3 * u[1]], 24)), WHITE) < 0.9 || lit(beyond[0], WHITE)) bad.push(`v is not ${lenV.toFixed(0)} px long along the path`);
  const letter = (q) => s.L.labels.filter((x) => x.text === q).map((x) => [x.x + x.w / 2, x.y + x.size / 2 + 2]), at = (q, P, d) => { const C = letter(q); return C.length === 1 && Math.hypot(C[0][0] - P[0], C[0][1] - P[1]) < d; };
  if (!at("v", tipV, 22)) bad.push(`«v» stands at ${JSON.stringify(letter("v"))}, its arrow's tip at ${tipV.map(Math.round)}`);
  if (Math.abs(B.F[2]) > nf && lenF > 5) {  // mostly along the line of sight: a ⊙ or a ⊗ beside the electron
    if (!s.L.Fz) bad.push("no mark of a force along the line of sight"); else bad.push(...(await mark(page, "C", s.L.Fz[0], 6, B.F[2] < 0, "the force", ORANGE)));
    if (!at("F", [A[0] - 19, A[1] - 13], 14)) bad.push("«F» is not beside its mark");
  } else if (lenF > 5) {
    const w = [Bz * u[1], -Bz * u[0]], tip = [A[0] + lenF * w[0], A[1] + lenF * w[1]];  // −e v × B: to the left of the motion for a field towards the viewer
    const x = await spots(page, "C", line([A[0] + 3 * w[0], A[1] + 3 * w[1]], [tip[0] - 2 * w[0], tip[1] - 2 * w[1]], 12)), o = await spots(page, "C", [...line([A[0] - 8 * w[0], A[1] - 8 * w[1]], [A[0] - 30 * w[0], A[1] - 30 * w[1]], 9), [tip[0] + 6 * w[0], tip[1] + 6 * w[1]]]);
    if (Bz && (share(x, ORANGE) < 0.8 || share(o, ORANGE) > 0.1)) bad.push(`the force is not ${lenF.toFixed(0)} px to the ${Bz > 0 ? "left" : "right"} of the motion (${share(x, ORANGE)}, ${share(o, ORANGE)})`);
    const near20 = b.marks.some((d) => Math.abs(tip[1] - Y(b.gun + d)) < 26) && Math.abs(tip[0] - X(0) - 11) < 40;  // (a mark's number at its tip: beside its middle)
    if (Bz && !at("F", tip, 20) && !(near20 && at("F", [(A[0] + tip[0]) / 2, (A[1] + tip[1]) / 2], 16))) bad.push("«F» is not at its arrow's tip");
  }
  // the marks: the lab's own one yellow, on Explore none; the gun to the left of its muzzle; the ring of the coils at their radius
  for (const [d, y] of q) { const v = share(await spots(page, "C", line([cx - 7, y], [cx + 7, y], 8)), YELLOW); if ((v > 0.7) !== (sel && d === b.mark)) bad.push(`the mark ${d} mm is ${v > 0.7 ? "" : "not "}yellow`); }
  const steel = ([r, g, bb]) => Math.abs(r - 138) < 25 && Math.abs(g - 147) < 25 && Math.abs(bb - 162) < 25, muzzle = await spots(page, "C", [[cx - 9 * k, gun + 3.5], [cx - 20 * k, gun + 3.5], [cx + 9 * k, gun - 3.5], [cx + 9 * k, gun + 3.5]]);
  if (muzzle.map((x) => lit(x, steel)).join() !== "true,true,false,false") bad.push("the gun does not end at the path's start");
  const ring = Array.from({ length: 180 }, (_, d) => [Math.cos(2 * d * RAD), Math.sin(2 * d * RAD)]).filter(([c, v]) => [130, 149.5].every((z) => cx + z * k * c > 6 && cx + z * k * c < s.L.w - 6 && cy + z * k * v > 6 && cy + z * k * v < s.L.h - 6) && cy + 149.5 * k * v < s.L.h - 45 && cy + 149.5 * k * v > 100);
  if (ring.length > 3) { const on = share(await spots(page, "C", ring.map(([c, v]) => [cx + 149.5 * k * c, cy + 149.5 * k * v])), COPPER), off = share(await spots(page, "C", ring.map(([c, v]) => [cx + 132 * k * c, cy + 132 * k * v])), COPPER); if (!sel && (on < 0.8 || off > 0.1)) bad.push(`the coils' ring at 149.5 mm: ${on}, at 132 mm: ${off}`); }
  // the words: the current, the field's direction, where the viewer looks
  bad.push(...once(s, says("coil current {i} A", { i: said(i, 2) })));
  const z = f.beam.hit ? said(Math.abs(m.zg), 0) : "", cancel = "the coils' fields cancel in the middle; at the gun, 60 mm off the axis, a field along the radius is left: by the glass it has carried the beam {z} mm ";
  const field = Bz ? tr(Bz > 0 ? "⊙ the field: towards you" : "⊗ the field: away from you") : !i ? tr("no current: only the Earth's field") : !f.beam.hit || (phone && sel) ? tr("the coils' fields cancel in the middle only") : says(`${cancel}${m.zg > 0 ? "towards" : "away from"} you`, { z });
  bad.push(...sentence(s, field));
  if (s.L.w > 560 && s.L.h > 460 && !b.sweep) bad.push(...sentence(s, tr(b.north ? "you look to the magnetic south, the axis points north, at you" : "you look to the magnetic north, the axis points south, at you")), ...sentence(s, tr("left hand: the fingers against the electrons' motion, their charge is negative")));
  const words = s.L.labels.filter((x) => x.text === tr("meets the glass")).length;
  if (words !== (f.beam.hit ? 1 : 0)) bad.push(`«${tr("meets the glass")}» ${words} times`);
  if (f.beam.hit) { const e = p[n - 1]; if (!near(Math.hypot(e[0] - cx, e[1] - cy), R, 0.025 * R)) bad.push("the beam ends off the glass"); if (!lit((await spots(page, "C", [[e[0] + 6, e[1]]]))[0], YELLOW)) bad.push("no ring where the beam meets the glass"); }
  if (sel) {  // the close-up of the mark: the beam's distance from it, in the lines of 1 mm
    const c = s.L.close; if (!c) return [...bad, "no close-up of the mark"];
    const [, y0, , h] = c.box, col = await spots(page, "C", line([c.x + 9, y0 + 2], [c.x + 9, y0 + h - 2], 300)), ys = col.map((x, q) => (core(x, GREEN) ? y0 + 2 + (q * (h - 4)) / 299 : null)).filter((x) => x !== null), off = ys.length ? (c.y - (ys[0] + ys[ys.length - 1]) / 2) / c.k : null;
    // its lines, 1 mm apart by its own scale (those clear of its words), light, and dark between them
    const mm = Array.from({ length: 9 }, (_, j) => j - 1).filter((j) => j), on = await spots(page, "C", mm.map((j) => [c.x - 2.5 * c.k, c.y - j * c.k])), gaps = await spots(page, "C", mm.map((j) => [c.x - 2.5 * c.k, c.y - (j + 0.5) * c.k])), light = ([r, g, bb]) => r + g + bb > 330;
    if (!near(c.k, h / 16, 0.01) || share(on, light) < 0.9 || gaps.filter((x) => core(x, light)).length > 2) bad.push(`the lines of 1 mm in the close-up: ${share(on, light)}, between them ${gaps.filter((x) => core(x, light)).length}`);
    if (Math.abs(m.off) < 5 && !near(off, m.off, 0.6)) bad.push(`the close-up shows the beam ${off} mm off its mark for ${m.off}`);
  }
  if (s.L.on.positive) bad.push(...(await positive(page, s)));
  return bad;
}
// a positive charge in the same field: its computed path, to the glass or round, on the other side of the gun's line
async function positive(page, s, off = false) {
  const [cx, cy, R] = s.L.bulb, k = s.L.k, P = s.sh.frame.beam.pos, b = s.sh.header.bench, q = P.p.map(([x, y]) => [cx + k * x, cy - k * y]), bad = [];
  const far = P.p.map(([x, y], i) => i).filter((i) => Math.min(...s.sh.frame.beam.p.map(([u, v]) => Math.hypot(u - P.p[i][0], v - P.p[i][1]))) > 6 && (P.p[i][0] > 3 || P.p[i][1] - b.gun > 3 || b.gun - P.p[i][1] > 6));
  const v = share(await spots(page, "C", far.map((i) => q[i])), PINK); if (far.length > 5 && (off ? v > 0.1 : v < 0.45)) bad.push(`the positive charge's path: on ${v.toFixed(2)} of its places${off ? " when it is off" : ""}`);
  if (off) return bad;
  const e = P.p[Math.min(6, P.p.length - 1)], j = s.sh.frame.beam.p[Math.min(6, s.sh.frame.beam.p.length - 1)];
  if (Math.sign(e[1] - b.gun) === Math.sign(j[1] - b.gun) && Math.abs(e[1] - b.gun) > 0.3) bad.push("the positive charge turns to the electrons' side");
  if (P.hit) { const w = [cx + k * P.hit[0], cy - k * P.hit[1]]; if (!near(Math.hypot(w[0] - cx, w[1] - cy), R, 0.03 * R) || !lit((await spots(page, "C", [[w[0] + 6, w[1]]]))[0], PINK)) bad.push("no ring where the positive charge meets the glass"); }
  if (P.p.some(([x, y]) => Math.hypot(x, y) > b.bulb + 1.5)) bad.push("the positive charge flies on past the glass");
  const words = tr(P.hit ? "a positive charge would turn this way, into the glass" : "a positive charge would turn this way");
  if (s.L.w < 500) for (const x of s.L.labels) if (x.text.length > 3 && words.includes(x.text) && Math.hypot(Math.max(0, cx - x.x - x.w, x.x - cx), Math.max(0, cy - x.y - x.size, x.y - cy)) < R) bad.push(`«${x.text}» lies over the tube`);
  return [...bad, ...sentence(s, words)];
}
async function wiresPicture(page, s, { lab = false } = {}) {
  const { bench: b } = s.sh.header, m = s.sh.frame.meas, B = s.sh.frame.bodies, G = s.A.bodies, bad = [], k = scale(s, "F"), one = Math.sign(B.A.i * B.Bw.i);
  bad.push(...(await mark(page, "A", G.A.C, Math.max(3.5, 0.72 * G.A.R), B.A.i > 0, "wire 1")), ...(await mark(page, "A", G.Bw.C, Math.max(3.5, 0.72 * G.Bw.R), B.Bw.i > 0, "wire 2")));
  if (!near((G.Bw.C[1] - G.A.C[1]) / s.A.pxPerM, 1e-3 * m.r, 2e-5)) bad.push(`the wires stand ${((1e3 * (G.Bw.C[1] - G.A.C[1])) / s.A.pxPerM).toFixed(2)} mm apart for ${m.r}`);
  const len = 1e-3 * Math.abs(m.F) * k;  // one way: the upper wire is pulled down, the lower one up
  bad.push(...(await arrow(page, "A", G.FA.arrows[0].A, [0, one], len, RED, "F₁")), ...(await arrow(page, "A", G.FB.arrows[0].A, [0, -one], len, RED, "F₂")));
  for (const [n, a, w] of [["F₁", G.FA.arrows[0].A, G.A.C], ["F₂", G.FB.arrows[0].A, G.Bw.C]]) if (!near(a[1], w[1], 1.5)) bad.push(`${n} does not start at its own wire (${(a[1] - w[1]).toFixed(0)} px off)`);
  if (Math.sign(m.F) !== one) bad.push(`the reading F ${m.F}`);
  if (!s.L.labels.some((x) => x.over && x.text.includes(said(Math.abs(m.F), 2)))) bad.push("the force's number is not written");
  // the field of two currents, its direction at every arrowhead: a current away from the viewer has it clockwise
  if (s.L.heads) bad.push(...(await heads(page, s.L.heads, (p) => {
    const v = [0, 0]; for (const [q, i] of [[G.A.C, B.A.i], [G.Bw.C, B.Bw.i]]) { const d = [p[0] - q[0], p[1] - q[1]], n = d[0] ** 2 + d[1] ** 2; v[0] += (-i * d[1]) / n; v[1] += (i * d[0]) / n; }
    const n = Math.hypot(...v); return [v[0] / n, v[1] / n];
  }, "round the wires", false)));
  bad.push(...(await lines(page, s)));
  // the names: 1 above, 2 below, F₁ at the upper wire's arrow, F₂ at the lower one's, their distance
  for (const [q, P] of [["1", G.A.C], ["2", G.Bw.C]]) if (nearText(s.at, ["1", "2"], P, 40) !== q) bad.push(`the wire ${q} is marked «${nearText(s.at, ["1", "2"], P, 40)}»`);
  for (const [q, V] of [["F₁", G.FA], ["F₂", G.FB]]) if (Math.hypot(V.arrows[0].B[0] - V.arrows[0].A[0], V.arrows[0].B[1] - V.arrows[0].A[1]) >= 1 && nearText(s.at, ["F₁", "F₂"], V.arrows[0].B, 26) !== q) bad.push(`the arrow ${q} is marked «${nearText(s.at, ["F₁", "F₂"], V.arrows[0].B, 26)}»`);
  if (!s.at.some((q) => { const v = /^r = ([\d.,]+) /.exec(q[0].replace(/\u00a0/g, " ")); return v && near(num(v[1]), m.r, 0.02); })) bad.push(`the distance ${m.r} mm is not written`);
  if (s.S) {  // both from the side
    const Q = s.S.bodies; if (!near((Q.Bs.C[1] - Q.As.C[1]) / s.S.pxPerM, 1e-3 * m.r, 2e-5) || !near((2 * Q.As.half) / s.S.pxPerM, b.L, 1e-3)) bad.push(`from the side the wires stand ${(1e3 * (Q.Bs.C[1] - Q.As.C[1])) / s.S.pxPerM} mm apart`);
    const y = (n) => { const v = s.atS.filter((x) => x[0] === n); return v.length === 1 ? (v[0][2] + v[0][4]) / 2 : NaN; }; if (!(y("1") < y("2"))) bad.push("from the side the names 1 and 2 are not one over the other");
  }
  if (s.L.chart && !lab) {  // the finite wires' force and the endless ones', where they are apart
    const c = b.curve, a = axes(s.L), k = (x) => c.r.findIndex((q) => q >= x), but = (x) => Math.abs(x - m.r) < 0.4;
    bad.push(...(await dotAt(page, s, m.r, m.F, BLUE, "the force at this distance")), ...(await curve(page, s, c.r, c.F, BLUE, "the force against the distance", { but })), ...(await curve(page, s, c.r, c.Fi, GREY, "the endless wires' force", { dashed: true, but: (x) => but(x) || Math.abs(a.Y(c.F[k(x)]) - a.Y(c.Fi[k(x)])) < 2.5 })));
  }
  return bad;
}
async function swingPicture(page, s) {
  const m = s.sh.frame.meas, G = s.A.bodies, bad = [], W = G.W, k = s.A.pxPerM, i = s.sh.frame.bodies.W.i;
  if (!near((W.C[0] - W.swing.P[0]) / k, 1e-3 * m.x, 3e-4)) bad.push(`the wire hangs ${((1e3 * (W.C[0] - W.swing.P[0])) / k).toFixed(1)} mm out for ${m.x}`);
  if (Math.abs(i) > 0.05) {
    bad.push(...(await mark(page, "A", W.C, Math.max(3.5, 0.72 * W.R), i > 0, "the hanging wire")));  // the field up: a current away from the viewer is pushed to the right
    const v = s.sh.frame.bodies.F.v, n = Math.hypot(...v), Q = G.F.arrows[0]; if (Math.sign(v[0]) !== Math.sign(i)) bad.push(`F to the ${v[0] > 0 ? "right" : "left"} for ${i} A`);
    bad.push(...(await arrow(page, "A", Q.A, [v[0] / n, -v[1] / n], n * scale(s, "F"), RED, "F on the hanging wire")));
  }
  const word = `${Math.abs(m.I) < 0.05 ? "0" : Math.abs(m.I) < 0.95 ? said(Math.abs(m.I), 1) : said(Math.abs(m.I), 0)} ${tr("A")}${Math.abs(m.I) < 0.05 ? "" : `, ${m.I > 0 ? tr("away from you") : tr("towards you")}`}`;
  if (!s.L.labels.some((x) => x.text === word)) bad.push(`«${word}» is not written`);
  if (s.L.heads) bad.push(...(await heads(page, s.L.heads, () => [0, -1], "between the pole pieces")));
  bad.push(...(await lines(page, s)));
  // the solved magnet, mm from the wire's axis at rest: the iron from the back to half the arms' width, the pole pieces, the discs
  const b = s.sh.header.bench, O = [W.swing.rest[0], (G.P1.anchors.base[1] + G.P2.anchors.base[1]) / 2], mm = (P) => [(1e3 * (P[0] - O[0])) / k, (1e3 * (O[1] - P[1])) / k], Q = G.Yk.outline.map(mm), xs = Q.map((q) => q[0]), ys = Q.map((q) => q[1]);
  const want_ = [-1e3 * (b.base + b.iron), 500 * b.wide, -500 * b.inner - 1e3 * b.iron, 500 * b.inner + 1e3 * b.iron], got = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  if (!got.every((v, j) => near(v, want_[j], 0.5))) bad.push(`the magnet's iron spans ${got.map((v) => v.toFixed(0))} mm for ${want_}`);
  if (!near(W.swing.rest[1], O[1], 0.6) || !near((G.P2.anchors.base[1] - G.P1.anchors.base[1]) / k, b.gap, 2e-4)) bad.push("the gap or the wire's place in it");
  const blue = (x) => x[4][3] > 40 && x[4][2] > x[4][0] + 15, px = (x, y) => [O[0] + (1e-3 * x) * k, O[1] - 1e-3 * y * k], far = 500 * b.inner + 500 * b.iron, clear = m.x > 0 ? -8 : 8, iron = await spots(page, "A", [px(want_[0] + 7.5, 35), px(-14, far), px(-14, -far), px(want_[0] + 25, 35), px(want_[0] - 8, 35),
    px(clear, 1e3 * (b.gap / 2 + b.pole[1] + b.ndfeb[1]) + 2.5), px(clear, 500 * b.inner - 2.5), px(clear, -500 * b.inner + 2.5)]);  // (the bolts from the discs to the arms, beside the hanging wire's thread)
  if (iron.map(blue).join() !== "true,true,true,false,false,true,true,true") bad.push(`the iron is not drawn where it stands (${iron.map(blue)})`);
  for (const [id, y0] of [["N1", b.gap / 2 + b.pole[1]], ["N2", -b.gap / 2 - b.pole[1] - b.ndfeb[1]]]) {  // north up in both discs
    const v = (await spots(page, "A", [0.8, 0.2].map((q) => px((m.x > 0 ? -0.35 : 0.35) * 1e3 * b.ndfeb[0], 1e3 * (y0 + q * b.ndfeb[1]))))).map((x) => x[4][0] + x[4][1] + x[4][2]); if (!(v[0] < v[1] - 80)) bad.push(`${id}: north (dark) is not its upper half (${v})`);
  }
  const letters = s.at.filter((q) => /^[NS]$/.test(q[0])).sort((p, q) => p[2] - q[2]).map((q) => q[0]).join(""); if (letters !== "NSNS") bad.push(`the discs' letters, downward: ${letters}`);
  if (!s.at.some((q) => { const v = /^x = ([\d.,]+) /.exec(q[0].replace(/\u00a0/g, " ")); return v && q[0].endsWith(tr("mm")) && near(num(v[1]), Math.abs(m.x), 0.06 + 0.006 * Math.abs(m.x)); })) bad.push(`the way ${m.x} mm is not written (${s.at.map((q) => q[0]).filter((q) => q.startsWith("x"))})`);
  return bad;
}
const PICTURE = { force: forcePicture, coil: coilPicture, start: coilPicture, hoist: hoistPicture, beam: beamPicture, wires: wiresPicture, swing: swingPicture };

// --- the page ------------------------------------------------------------------------------------------------------------------------
const br = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
async function open(W, H, id) {
  const ctx = await br.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: W < 1000 ? 2 : 1 }), page = await ctx.newPage(), errs = [];
  // what is written on every canvas since it was last cleared (the shared schematic keeps no text of a meter's reading)
  await page.addInitScript(() => {
    const P = CanvasRenderingContext2D.prototype, fill = P.fillText;
    for (const k of ["clearRect", "fillRect"]) { const f = P[k]; P[k] = function (x, y, w, h) { if (x <= 0 && y <= 0 && w >= this.canvas.clientWidth - 1 && h >= this.canvas.clientHeight - 1) this.canvas.__at = []; return f.apply(this, arguments); }; }
    P.fillText = function (q) { const m = this.getTransform(), d = this.canvas.width / (this.canvas.clientWidth || 1), w = this.measureText(q).width, fs = parseFloat(/([\d.]+)px/.exec(this.font)[1]), x = arguments[1] - (this.textAlign === "right" ? w : this.textAlign === "center" ? w / 2 : 0);
      const y = arguments[2] - (this.textBaseline === "top" ? 0 : this.textBaseline === "middle" ? fs / 2 : 0.8 * fs), at = (u, v) => [(m.a * u + m.c * v + m.e) / d, (m.b * u + m.d * v + m.f) / d];
      (this.canvas.__at = this.canvas.__at || []).push([String(q), ...at(x, y), ...at(x + w, y + fs)]); return fill.apply(this, arguments); };
  });
  if (VIEW) await page.route((u) => u.pathname.includes(WORLD) && u.pathname.endsWith("view.js"), (r) => r.fulfill({ contentType: "text/javascript", body: VIEW }));
  page.on("pageerror", (e) => errs.push(e.message.slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errs.push("console: " + m.text().slice(0, 200)); });
  await page.goto(inLang(`${base}/run?demo=${WORLD}&screen=${id}`));
  await page.waitForFunction((sc) => { const e = document.querySelector(`.dm-screen[data-screen="${sc}"]`); return e && !e.hidden; }, id, { timeout: 60000 });
  return { ctx, page, errs };
}
const hit = (a, b) => !!(a && b && a.l < b.r - 0.5 && b.l < a.r - 0.5 && a.t < b.b - 0.5 && b.t < a.b - 0.5);
async function close({ ctx, page, errs }, tag, W) {
  const s = await snap(page);
  check(`${tag}: no horizontal scroll`, s.sw <= s.W, { scrollWidth: s.sw, width: s.W });
  if (W < 1000) check(`${tag} (phone): the readouts lie under the view, not over it`, !s.readouts || !hit(s.readouts, s.box), { readouts: s.readouts, box: s.box });
  check(`${tag}: no page error`, errs.length === 0, { errs: errs.slice(0, 3) });
  await ctx.close();
}
const scrub = async (page, f) => { await page.evaluate((f) => { const s = document.querySelector(".dm-screen:not([hidden]) .dm-timeline"); if (s) { s.value = Math.round(f * Number(s.max)); s.dispatchEvent(new Event("input")); } }, f); await settle(page, 60); };
const pick = async (page, ctl, v) => {
  const id = ctl.param || ctl.id, at = `.dm-screen:not([hidden]) .dm-ctl[data-param="${id}"]`, i = ctl.values.indexOf(v);
  const seg = page.locator(`${at} .dm-ctl-seg button[data-value='${JSON.stringify(v)}']`), det = page.locator(`${at} .dm-detent`);
  if (await seg.count()) await seg.evaluate((e) => e.click());
  else if (await det.count()) await det.nth(i).evaluate((e) => e.click());
  else await page.locator(`${at} select`).selectOption({ index: i });
};
async function point(page, sc, vals) {
  const X = `(window.__lfExplore || {})[${JSON.stringify(sc.id)}]`;
  await page.waitForFunction(`${X} && ${X}.point()`, null, { timeout: 120000 });
  for (let i = 0; i < vals.length; i++) await pick(page, sc.controls[i], vals[i]);
  const all = sc.controls.map((c, i) => `${X}.point().values[${JSON.stringify(c.param || c.id)}] === ${JSON.stringify(vals[i])}`).join(" && ");
  await page.waitForFunction(`${X}.point() && ${all}`, null, { timeout: 120000 });
  await settle(page, 150);
}
const shot = (page, name, W, H) => page.screenshot({ path: `${SHOTS}/s30_${name}_${LANG}_${W}x${H}.png`, fullPage: W < 1000 });
const GRID = (sc, f) => sc.controls.reduce((a, c) => a.flatMap((p) => c.values.map((v) => [...p, v])), [[]]).map((p) => [p, f]);
const POINTS = process.env.ALL ? Object.fromEntries([["force", [0]], ["coil", [0.1, 0.55]], ["hoist", [0.3, 1]], ["beam", [0]], ["wires", [0]]].map(([id, f]) => [id, GRID(screen(id), f)])) : {
  force: [[["wire", 6, "out", 2, "40"], [0]], [["wire", 6, "into", 1, "40"], [0]], [["wire", 3, "out", 1, "25"], [0]], [["wire", 0, "out", 2, "25"], [0]], [["l90", 6, "into", 1, "40"], [0]], [["l90", 5, "into", 2, "40"], [0]], [["l30", 6, "out", 1, "25"], [0]], [["l0", 6, "out", 1, "40"], [0]]],
  coil: [[["commutator", 3, "40"], [0, 0.12, 0.25, 0.4, 0.69, 0.875]], [["leads", 3, "25"], [0.2, 0.7]], [["brush45", 2, "40"], [0.3]], [["brush90", 3, "25"], [0.35, 0.6]]],
  hoist: [[[6, 100], [0, 0.45, 1]], [[4, 200], [1]], [[12, 50], [0.6]], [[8, 100], [1]], [[5, 20], [1]]],
  beam: [[[0, 300, "north"], [0]], [[1, 300, "north"], [0]], [[1.5, 300, "south"], [0]], [[2.6, 200, "north"], [0]], [[0.5, 250, "reversed"], [0]], [[1.5, 250, "reversed"], [0]], [[3, 200, "opposed"], [0]]],
  wires: [[[20, 5, "same"], [0]], [[20, 4, "opposite"], [0]], [[10, 10, "same"], [0]], [[20, 20, "opposite"], [0]]],
};
const LAB_POINTS = { balance: [["w40"], ["up10"], ["l30"], ["thin"]], charge: [[200], [300]] };

for (const [W, H] of SIZES) {
  const T = `${W}x${H}`, phone = W < 1000;
  if (want("watch")) {
    const sc = screen("watch"), P = await open(W, H, "watch"), { page } = P;
    for (const id of [sc.recording, ...(sc.more || [])]) {
      await page.waitForFunction(() => window.__lfWatch && window.__lfWatch.state.story, null, { timeout: 120000 });
      if (id !== sc.recording) await page.locator(".dm-screen:not([hidden]) select.dm-more").selectOption(id);
      await page.waitForFunction((i) => window.__lfWatch.state.rec && window.__lfWatch.state.rec.id === i && window.__lfWatch.state.story, id, { timeout: 120000 }); await settle(page, 400);
      const n = await page.locator(".dm-screen:not([hidden]) .dm-tick").count(), bad = [], rec = viz.recordings.find((r) => r.id === id), at = { swing: [6.7, 11.7, 16.7, 21.7, 26.9], start: [1.4, 4.4, 5.6, 8.5, 25], sweep: [4.4, 5.3, 13, 18, 23, 26.8] }[id];
      for (let k = 0; k < n; k++) {
        await page.locator(".dm-screen:not([hidden]) .dm-tick").nth(k).click(); await settle(page, 260);
        const s = await snap(page), box = (b) => { const c = b.over ? s.boxA : s.boxC; return { l: c.l + b.x, t: c.t + b.y, r: c.l + b.x + b.w, b: c.t + b.y + b.h }; };
        for (const b of s.L.labels) if (hit(s.caption, box(b))) bad.push(`caption ${k} covers «${b.text}»`);
        if (s.boxA && hit(s.caption, { ...s.boxA, b: s.boxA.b - 1 }) && !phone) bad.push(`caption ${k} lies on the drawing`);
        bad.push(...labels(s).map((x) => `caption ${k}: ${x}`), ...overText(s).map((x) => `caption ${k}: ${x}`), ...(await PICTURE[s.L.kind](page, s, { phone })).map((x) => `caption ${k}: ${x}`));
        // what the caption names stands in the frame it is stopped at
        const A = new RegExp(`([\\d.,]+)\\s${tr("A")}(?![\\p{L}])`, "u").exec(s.said.replace(/\u00a0/g, " ")), cur = s.sh.frame.meas.I;
        if (id === "swing" && k && A && Math.abs(Math.abs(cur) - Number(A[1].replace(",", "."))) > 0.02) bad.push(`caption ${k}: «${A[0]}» at ${cur} A`);
        if (id === "swing" && k) await shot(page, `watch_${id}_${k}`, W, H);
      }
      for (const t of at) { await scrub(page, t / rec.seconds); const s = await snap(page); bad.push(...(await PICTURE[s.L.kind](page, s, { phone })).map((x) => `at ${t} s: ${x}`)); }
      check(`${T} watch ${id}: ${n} captions, none covers a label; the picture as the run`, n === rec.captions.length && !bad.length, { n, bad: bad.slice(0, 6), all: bad.length });
    }
    await close(P, `${T} watch`, W);
  }
  for (const id of ["force", "coil", "hoist", "beam", "wires"]) {
    if (!want(id)) continue;
    const sc = screen(id), P = await open(W, H, id), { page } = P, bad = [];
    let n = 0;
    for (const [vals, fr] of POINTS[id]) {
      await point(page, sc, vals);
      for (const f of fr) {
        await scrub(page, f); n++;
        const s = await snap(page), tag = `${vals.join(" ")} at ${f}`;
        bad.push(...labels(s).map((x) => `${tag}: ${x}`), ...overText(s).map((x) => `${tag}: ${x}`), ...(await PICTURE[id](page, s, { phone })).map((x) => `${tag}: ${x}`));
        if (f === fr[fr.length - 1]) await shot(page, `${id}_${vals.join("_")}`, W, H);
      }
    }
    // «Show»: off, what it names is not drawn; on again, the picture is as it was
    const tick = async (o, v) => { await page.locator(`.dm-screen:not([hidden]) input[data-overlay="${o}"]`).evaluate((e, v) => { if (e.checked !== v) e.click(); }, v); await settle(page, 120); return snap(page); };
    const [vals, at] = { force: [["wire", 6, "out", 2, "40"], 0], coil: [["commutator", 3, "40"], 0.4], hoist: [[6, 100], 1], beam: [[1.5, 300, "north"], 0], wires: [[20, 5, "same"], 0] }[id];
    await point(page, sc, vals); await scrub(page, at);
    const shown = await page.evaluate(() => [...document.querySelectorAll(".dm-screen:not([hidden]) input[data-overlay]")].map((e) => e.dataset.overlay));
    if (shown.join() !== { force: "lines", coil: "lines,uniform", hoist: "displays,band", beam: "positive", wires: "lines" }[id]) bad.push(`«Show» has ${shown}`);
    if (shown.includes("lines")) { const s = await tick("lines", false); bad.push(...(await lines(page, s, true))); if (s.L.heads) bad.push("arrowheads of lines that are off"); }
    if (shown.includes("uniform")) { const s = await tick("uniform", false); bad.push(...(await torqueChart(page, s, { uniform: false })), ...sentence(s, tr("dashed: −N·I·A·B·sin θ"), false)); }
    if (shown.includes("displays")) { const s = await tick("displays", false), a = axes({ ...s.L, labels: s.L.labels.filter((x) => x.y < s.L.chart[1] + s.L.chart[3] + 14) }), v = await spots(page, "C", s.sh.header.bench.shown.map((q) => [a.X(q[0]), a.Y(q[1])])); if (v.some((x) => lit(x, ORANGE))) bad.push("a display is drawn when they are off"); }
    if (shown.includes("band")) { const s = await tick("band", false), a = axes({ ...s.L, labels: s.L.labels.filter((x) => x.y > s.L.chart[1] + s.L.chart[3] + 30) }, s.L.low), b = s.sh.header.bench; if (!phone) { if (lit((await spots(page, "C", [[a.X(b.mass), a.Y(b.band[0]) - 3]]))[0], ORANGE)) bad.push("the sheet's band is drawn when it is off"); bad.push(...sentence(s, tr("open by the motor's sheet"), false)); } }
    if (id === "beam") {  // off by default; a circle's mirror image, a path that ends on the glass, a force along the line of sight
      bad.push(...(await positive(page, await snap(page), true)));
      for (const v of [[1.5, 300, "north"], [1.5, 250, "reversed"], [0.5, 250, "reversed"], [2.6, 200, "north"], [3, 200, "opposed"]]) { await point(page, sc, v); const s = await tick("positive", true); bad.push(...[...labels(s), ...(await beamPicture(page, s, { phone }))].map((x) => `${v.join(" ")} with the positive charge: ${x}`)); }
      await shot(page, `beam_positive`, W, H);
    } else {
      for (const o of shown) await tick(o, true);
      const s = await snap(page); bad.push(...[...labels(s), ...overText(s), ...(await PICTURE[id](page, s, { phone }))].map((x) => `on again: ${x}`));
    }
    check(`${T} ${id}: ${n} pictures: directions, sizes, readings and charts as the run`, !bad.length, { bad: bad.slice(0, 8), all: bad.length });
    // «How we know this is right»: what the bench leaves out and the engine's modules it is computed with, as the run's header has them
    const said = await page.evaluate(async () => {
      document.querySelector(".dm-how").click();
      await new Promise((ok) => setTimeout(ok, 300));
      const b = document.querySelector(".dm-drawer-body"), q = [...b.querySelectorAll(".dm-left-list > li")], out = { leaves: q.map((e) => e.textContent), eng: b.querySelectorAll(".dm-eng").length, title: (b.querySelector(".dm-left summary") || {}).textContent };
      document.querySelector(".dm-drawer .dm-close").click(); return out;
    });
    const wants = (await snap(page)).sh.header.approximations.length;
    check(`${T} ${id}: the panel says what the bench leaves out (${wants} lines) and the physics it is computed with`, wants > 1 && said.leaves.length === wants && said.leaves.every((x) => /^.{20}/.test(x) && !/[{}]|\[object|undefined/.test(x)) && said.title === tr("Simplifications and assumptions: {n:d}", { n: wants }) && said.eng >= 2, { said: { ...said, leaves: said.leaves.map((x) => x.slice(0, 60)) } });
    // for a moment while a page is laid out a canvas is a few pixels high: that is no error of the page (an arc's radius was negative)
    for (const h of ["8px", ""]) { await page.evaluate((v) => { for (const c of document.querySelectorAll(".dm-screen:not([hidden]) .canvas-wrap")) { c.style.flex = v ? "none" : ""; c.style.height = v; } document.querySelector(".s30-c").style.paddingRight = v; }, h); await settle(page, 200); }
    await close(P, `${T} ${id}`, W);
  }
  if (want("lab")) {
    const lab = screen("lab"), P = await open(W, H, "lab"), { page } = P, bad = [], fit = [];
    for (let k = 0; k < lab.steps.length; k++) {
      const st = lab.steps[k];
      await page.locator(".dm-screen:not([hidden]) .dm-steps button").nth(k).click(); await settle(page, 900);
      for (const vals of LAB_POINTS[st.id] || [[]]) {
        for (let i = 0; i < vals.length; i++) await pick(page, st.controls[i], vals[i]);
        await page.waitForFunction((v) => { const c = window.__lfLab.step().cur; return c && c.pt && Object.values(c.pt.values || {}).includes(v === null ? Object.values(c.pt.values || {})[0] : v); }, vals.length ? vals[0] : null, { timeout: 120000 }).catch(() => bad.push(`${st.id} ${vals}: the point does not open`));
        await settle(page, 300);
        const per = [];
        for (const f of [0.35, 0.8]) {
          await scrub(page, f); const s = await snap(page), tag = `${st.id} ${vals} at ${f}`; per.push(s);
          bad.push(...labels(s).map((x) => `${tag}: ${x}`), ...overText(s).map((x) => `${tag}: ${x}`), ...(await PICTURE[s.L.kind](page, s, { phone, lab: true, mark: st.id === "charge" })).map((x) => `${tag}: ${x}`));
        }
        const [p, q] = per.map((x) => x.perAmpere); if (p && q && !near(q / p, 1, 0.08)) bad.push(`${st.id} ${vals}: the stretches' arrows are ${p.toFixed(1)} and ${q.toFixed(1)} px an ampere at two currents`);
        await shot(page, `lab_${st.id}_${vals.join("_")}`, W, H);
      }
      const w = await page.evaluate(() => { const S = document.querySelector(".dm-screen:not([hidden])"); return { plot: !!S.querySelector(".dm-work canvas"), sheet: S.innerText.length }; });
      if (!w.plot) fit.push(`${st.id}: no plot`);
    }
    check(`${T} lab: every part's bench as the run`, !bad.length, { bad: bad.slice(0, 8), all: bad.length });
    check(`${T} lab: every part has its plot`, !fit.length, { fit });
    await close(P, `${T} lab`, W);
  }
}
// «Compute live»: the same drawing in the full player, which gives it another parent: it must have its place there
if (want("live")) for (const id of ["beam", "force", "start"]) {
  const [W, H] = SIZES[0], lab = id === "start", P = await open(W, H, lab ? "lab" : id), { page } = P;
  if (lab) { await page.locator(".dm-screen:not([hidden]) .dm-steps button").nth(screen("lab").steps.findIndex((q) => q.id === "motor")).click(); await page.waitForFunction(() => window.__lfLab && window.__lfLab.step() && window.__lfLab.step().cur, null, { timeout: 120000 }); await settle(page, 600); }
  else await page.waitForFunction(`(window.__lfExplore || {})["${id}"] && window.__lfExplore["${id}"].point()`, null, { timeout: 120000 });
  await page.getByRole("button", { name: tr("\u25b6 Compute live") }).first().evaluate((e) => e.click());
  await page.waitForURL(/[?&]id=/, { timeout: 60000 });
  await page.waitForFunction((k) => { const c = document.querySelector(".s30-c"); return c && c.__layout && c.__layout.kind === k && c.__layout.labels.length > 2; }, id, { timeout: 180000 }).catch(() => {}); await settle(page, lab ? 3000 : 400);
  const b = await page.evaluate(() => { const q = document.querySelector(".s30-c"), r = q && q.getBoundingClientRect(); return r ? { w: r.width, h: r.height, W: innerWidth, H: innerHeight } : null; });
  check(`${W}x${H} live ${id}: the drawing has its place in the full player`, b && b.h > 0.6 * b.H && b.w > 0.4 * b.W, { box: b });
  // the picture itself
  if (lab) {  // (a run starts paused: ⏺ computes it further; the coil let go at 90° has turned by more than half a turn)
    const rec = (on) => page.evaluate((v) => { const r = document.querySelector("#rec"), c = document.querySelector(".s30-c"); if (!r.disabled && r.classList.contains("on") !== v) r.click(); return !!c && !!c.__shown && c.__shown.frame.meas.turned > 0.6; }, on);
    for (let q = 0; q < 180 && !(await rec(true)); q++) await page.waitForTimeout(1000);  // (a click before the page is connected does nothing: again)
    await rec(false);
  }
  await settle(page, 700);
  const s = await snap(page), bad = s.L ? [...(lab && !(s.sh.frame.meas.turned > 0.6) ? ["the coil has not turned"] : []), ...labels(s), ...(await PICTURE[id](page, s, {}))] : ["no picture"];
  check(`${W}x${H} live ${id}: the picture as the run`, !bad.length, { bad: bad.slice(0, 8), all: bad.length });
  await page.screenshot({ path: `${SHOTS}/s30_live_${id}_${LANG}_${W}x${H}.png` });
  check(`${W}x${H} live ${id}: no page error`, P.errs.length === 0, { errs: P.errs.slice(0, 3) });
  await P.ctx.close();
}
await br.close();
console.log(failed ? `${failed} failed` : "all passed");
process.exit(failed ? 1 : 0);
