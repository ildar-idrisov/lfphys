// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S29's view (AB3 design lfphys/sources/explore_AB3_2026-12-25_design.md Part B; step W29). The benches are drawn by the
// shared schematic (player/js/schematic.js, its bodies of step F-S6) from the header's sizes in metres; beside it, on the
// world's own canvas, what a schematic does not draw: the wire seen along itself with its field round it.
// Drawing only: every number, pose and field is the run's.
//
//  - needle, oersted: the compass from above (schematic; its φ clockwise from north, as the engine's), the fields of the
//    wire and of the Earth at the needle's middle as arrows on one scale; beside it the wire's section, seen along the
//    wire in the direction of a positive current, with its field line through the needle's middle.
//  - card, magnets, pieces: a card seen from above on the world's canvas: iron filings at the angles computed, small
//    compasses at nodes of the computed map, field lines, the wire's, loop's and coil's sections or the bars under the
//    card, and a probe that stands on a node of the map and prints that node's place and field (a click moves it).
//  - coil, coil_lab: the coil in its section with its lines and the probe; under it B along the axis, x for x, or the
//    probe's display.
//  - core, lets_go: the electromagnet (schematic) beside its pull against the current on its way up, back and backwards.
//  - balance, coil_magnet: the balance and what stands on it and hangs over it (schematic), a line that says what happened.
import { fmt, t } from "/static/js/i18n.js";
import { css, el, fresh2d } from "/static/js/ui.js";
import { compose, createSchematic } from "/static/js/schematic.js";

export const QUANT_SAFE = {};
// the overlays it can toggle (registry.view_declarations reads the ids)
export const OVERLAYS = [
  { id: "fields", label: "the fields' arrows", default: true },
  { id: "compasses", label: "compasses", default: true },
  { id: "filings", label: "filings", default: true },
  { id: "lines", label: "field lines", default: true },
  { id: "force", label: "the force's arrow", default: true },
  { id: "graph", label: "the graph", default: true },
];

const WATCH_BAND = 150;  // px under the view in Watch on a wide screen: the caption's place
const PHONE_H = 330;
let STYLE = false;
function addStyle() {
  if (STYLE) return;
  STYLE = true;
  document.head.append(el("style", {}, `
.s29-c { display: flex; flex-direction: row; flex: 1; min-height: 0; gap: 4px; position: relative; }
.s29-c .s29-sch { display: flex; flex-direction: column; min-width: 0; min-height: 0; }
.s29-c .s29-own { min-width: 0; min-height: 0; }
.s29-c .s29-canvas.probe { cursor: crosshair; touch-action: pan-y; }
.s29-c .s29-note { position: absolute; left: 10px; top: 6px; max-width: min(46ch, 60%); font-size: 13px; line-height: 1.3; color: var(--ink); background: color-mix(in srgb, var(--canvas) 82%, transparent); padding: 2px 6px; border-radius: 6px; }
.s29-c .s29-note:empty { display: none; }
@media (max-width: 999px) {
  .dm-stage:has(> .s29-c) { aspect-ratio: auto; max-height: none; }
  .dm-stage > div.s29-c { flex: none; min-height: 0; height: ${PHONE_H}px; }
  .s29-c .s29-note { font-size: 12px; max-width: 74%; }
  .dm-stage:has(> .s29-c) > .dm-readouts { position: static; border: 0; border-top: 1px solid var(--line); border-radius: 0;
    margin: 0; opacity: 1; font-size: 12.5px; line-height: 1.25; padding: 3px 10px; gap: 1px 8px; }
}`));
}

const DEG = Math.PI / 180, BESIDE = 0.010;  // m: the return lead beside the wire (engine/needle.py)
// the share of the width (or, stacked, of the height) that the schematic takes; the rest is the world's own canvas
const SPLIT = { needle: 0.66, oersted: 0.66, card: 0, magnets: 0, pieces: 0, coil: 0, coil_lab: 0, core: 0.48, lets_go: 0.48, balance: 1, coil_magnet: 1 };

// --- the compass from above ------------------------------------------------------------------------------------------------
// the wire's drawn piece: the 40 cm wire goes on beyond the drawing (said beside it)
export function needleLayout(B, stage, o = {}) {
  // the wire is drawn so long that the current's arrow, 0.62 of the way from its middle to its end, stands clear of the scale and its numbers.
  // On a phone it ends just beyond the scale on the south (east) side, over the words «view from above», and is drawn from its northern end
  // (its current then counts from there): the arrow stands above the scale
  const sm = 100, R = B.L / 2 + 0.01, across = stage.way === "across", turned = !!o.phone && !across, axis = across ? -2 : turned ? 270 : 90;
  const half = (o.phone ? 1.7 : 1.95) * R, off = o.phone ? 0.45 * R * sm : 0, tilt = across ? -2 * DEG : Math.PI / 2;
  const parts = [
    // («view from above» on the side the wire's arrow does not point to)
    { id: "Nd", kind: "needle", at: "o", length_m: B.L, width_m: Math.max(0.007, 0.1 * B.L), scale_r_m: R, step_deg: B.step, side: o.phone || across ? undefined : stage.I && stage.Bw[0] > 0 ? -1 : 1 },
    { id: "W", kind: "conductor", at: "w", axis, length_m: 2 * half, d_m: B.wire_d, layer: stage.way === "under" ? 0 : 4, clear: stage.way !== "under", side: across || turned ? 1 : -1 }];
  if (o.fields) {
    // both on one scale, 20 µT to 24 mm, from the needle's pivot (across the meridian half of it, in Explore and the lab: there the
    // arrows run along the meridian, through the scale's number and the words under it, and they begin 4 mm from the pivot, clear of the wire
    // over it; the schematic states the scale); two that point the same way stand side by side, each with its name on its
    // own side, the wire's clear of the letter N there (and to the south clear of the letter S). An arrow of the wire's to the west or east has its name beyond the tip while it is short, else under it (to the south, where
    // the needle's north half does not turn): beyond the tip it would lie on the scale's 90° (so would a long name with its value: the
    // value is among the readings; a phone has room for «wire» only, the return lead being the same wire). The value stands with the name
    // only where the arrow is longer than both (else its end lies on the wire and on the needle's light half), along the needle up to
    // 40 µT (beyond that the arrow reaches the scale's numbers)
    const v = stage.Bw, along = stage.I && Math.abs(v[0]) < Math.abs(v[1]), pair = along && v[1] > 0 ? 0.004 : 0, unit = R / 0.035, near = ["beside", "lead_under"].includes(stage.way), long = Math.abs(v[0]) > 1.2e-5;
    const from = (x, y) => ({ part: "Nd", anchor: "pivot", ...(x || y ? { offset_m: [x, y] } : {}) }), clear = across ? 0.004 : 0;
    // a wire across the needle, its field against the Earth's: each name on the side that the letter of the needle there leaves free at rest
    // (it comes to rest near the end of the pivot's band that it reaches first; the letters stand 9 px from the needle's axis)
    const letter = unit * (o.phone ? 1.3 : 1);
    const free = across && v[1] < 0 && B.hold ? [-1, 1].map((e) => { const f = Math.min(Math.max(0, B.hold[0]), B.hold[1]), c = Math.cos(f); return (Math.sign(c) === e ? 1 : -1) * 0.31 * B.L * Math.sin(f) - 0.0036 * letter * c > 0 ? -1 : 1; }) : [-1, 1];
    if (stage.I) parts.push({ id: "Bw", kind: "vector", quantity: "B", at: from(pair ? -0.0096 * unit : along && B.hold ? 0.003 * letter * free[0] : 0, v[1] < 0 ? -clear : clear), label: near && !o.phone ? t("wire and lead") : t("wire"), values: !o.phone && (across ? Math.abs(v[1]) < 4e-5 : !near && Math.abs(v[0]) * 0.035 > 2.4e-5 * R), ...(along || long ? { side: free[0] } : {}), travel_v: [[v[0], v[1]], [0, 0]] });
    parts.push({ id: "Be", kind: "vector", quantity: "B", at: from(pair, clear), label: t("Earth"), values: !o.phone, side: along ? free[1] : stage.I && v[0] < 0 ? 1 : -1, travel_v: [[0, B.H], [0, 0]] });
  }
  const west = across ? -1 : 1;  // the drawn piece's middle, off the needle's to the north or to the west
  // the return lead where it runs near: beside the wire, or straight under it and under the needle (a wire over it hides it: said)
  if (stage.way === "beside") parts.push({ id: "W2", kind: "conductor", at: "w2", axis, length_m: 2 * half, d_m: B.wire_d, layer: 4, clear: true, side: turned ? -1 : 1, label: o.phone ? "" : t("the return lead") });
  const w2 = [BESIDE * sm, -west * off * Math.sin(tilt)];
  return { points: { o: [0, 0], w: [west * off * Math.cos(tilt), -west * off * Math.sin(tilt)], w2 }, wires: [], parts, slots: {}, scale: { m: sm, B: across && !B.stages ? (0.6e5 * R) / 0.035 : 1.2e5 }, margin: o.phone ? 1.5 : 2.2 };
}

// --- the benches of the balance, the iron and the coils -----------------------------------------------------------------------
// KERN EMB 2000-2: its plate Ø 150 mm printed; the housing's outline read off its picture
const BAL = { kind: "balance", width_m: 0.17, height_m: 0.045, housing_m: 0.034, pan_d_m: 0.15, max_g: 2000, division_g: 0.01 };
const BLOCK = 0.1, PLATE = 0.0065;  // the wooden block's side; the ballast: a brass plate of 10 × 10 cm and 550 g under it
const CORE = { width: 0.15, height: 0.13, wall: 0.04, base: 0.04 };  // LD 562 11: «Cross-section: 4 cm x 4 cm», the yoke 15 cm

const turnsOf = (n) => t("{n} turns", { n });
// what stands on the pan: the ballast, the block; the magnet's foot is this high above the table
const footOf = (B) => BAL.height_m + (B.ballast === false ? 0 : PLATE) + BLOCK;
function onPan(B, phone) {
  const parts = [{ id: "B", ...BAL, at: "tb", label: "KERN EMB" }];
  if (B.ballast !== false) parts.push({ id: "Bl", kind: "solid", material: "brass", size_m: [BLOCK, PLATE], on: { part: "B", anchor: "pan" }, travel_m: [[0, 0], [0, 0.05]] });
  parts.push({ id: "Wd", kind: "solid", material: "wood", size_m: [BLOCK, BLOCK], on: { part: B.ballast === false ? "B" : "Bl", anchor: B.ballast === false ? "pan" : "top" }, side: -1, label: B.ballast === false || phone ? t("wood") : t("wood, ballast below") });
  return parts;
}
export function balanceLayout(B, o = {}) {
  const sm = 60, [d, w, L] = B.bar, foot = footOf(B), most = { alnico: 5.1, ferrite: 1.2, ndfeb: 13.2 }[B.material];
  const unlike = B.poles === "attract";
  return { points: { tb: [0, 0], lo: [0, -(foot + L / 2) * sm], up: [0, -(foot + 1.5 * L) * sm] }, wires: [], slots: {}, scale: { m: sm, F: 2.6 / most }, margin: o.phone ? 1.2 : 1.3,
    parts: [...onPan(B, o.phone),
      { id: "M1", kind: "magnet", length_m: L, width_m: w, depth_m: d, axis: 90, north: 1, at: "lo", side: 1, label: "1", travel_m: [[0, 0], [0, 0.05]] },
      // (the lower magnet's north pole looks up: the upper one shows it its south pole, or its north)
      { id: "M2", kind: "magnet", length_m: L, width_m: w, depth_m: d, axis: 90, north: unlike ? 1 : -1, at: "up", side: 1, label: "2", travel_m: [[0, 0.005], [0, 0.05]] },
      { id: "Hd", kind: "solid", material: "wood", size_m: [0.05, 0.012], at: { part: "M2", anchor: "top" }, side: 1, label: t("held") },
      { id: "d", kind: "dimension", from: { part: "M1", anchor: "top" }, to: { part: "M2", anchor: "bottom" }, along: "y", offset_m: 0.03 },
      { id: "F1", kind: "vector", quantity: "F", at: { part: "M1", anchor: "centre", offset_m: [-0.02, 0] }, label: "F", side: -1, values: !o.phone, travel_v: [[0, -most], [0, most]] }].filter((p) => (p.kind !== "vector" || (o.force && !o.up)) && !(p.kind === "dimension" && o.up)) };
}
export function coilMagnetLayout(B, o = {}) {
  const sm = 45, foot = footOf({}), cyl = B.magnet === "n42", L = cyl ? B.cylinder[1] : B.bar[2], c = foot + L / 2 + B.z, half = 0.5 * B.coil_length;
  const x = 6, points = { tb: [0, 0], m: [0, -(foot + L / 2) * sm], c: [0, -c * sm], t1: [x, -(c - 0.03) * sm], t2: [x, -(c + 0.03) * sm], q1: [x + 3.6, -(c - 0.03) * sm], q2: [x + 3.6, -(c + 0.03) * sm] };
  const parts = [...onPan({}, o.phone),
    { id: "M", kind: "magnet", ...(cyl ? { diameter_m: B.cylinder[0], length_m: L } : { length_m: L, width_m: B.bar[1], depth_m: B.bar[0] }), axis: 90, north: B.pole === "n" ? 1 : -1, at: "m", side: -1, travel_m: [[0, 0], [0, B.fastened ? 0 : B.z]] },
    { id: "L", kind: "coil", from: "t1", to: "t2", at: "c", axis: 90, length_m: B.coil_length, bore_m: 0.0458, outer_m: 0.09, sense: 1, label: turnsOf(B.turns), arrow: false },
    { id: "GS", kind: "dc_source", from: "q2", to: "q1", label: "GS", side: -1 }];
  if (B.end !== null) parts.push({ id: "Fe", kind: "solid", material: "iron", in: "L", size_m: [0.15, 0.04], z: L / 2 + B.end + 0.075 - B.z });
  if (o.force && !o.up) parts.push({ id: "F", kind: "vector", quantity: "F", at: { part: "M", anchor: "centre", offset_m: [-0.03, 0] }, label: "F", side: -1, values: !o.phone, travel_v: [[0, -1], [0, B.end === null ? 1 : 7.6]] });
  return { points, wires: [{ path: ["t1", "q1"] }, { path: ["t2", "q2"] }], slots: {}, scale: { m: sm, F: B.end === null ? 2.2 : 0.5, I: 5 }, margin: o.phone ? 2 : 1.4, parts };
}
export function coreLayout(B, gap, o = {}) {
  const sm = 40;
  if (B.gap === null) {  // the coil on its side, with the bar or without it, the probe 10 mm in front of the bar's end
    const parts = [{ id: "L", kind: "coil", from: "t1", to: "t2", at: "c", axis: 0, length_m: 0.07, bore_m: 0.0458, outer_m: 0.09, sense: 1, label: turnsOf(500), arrow: false },
      { id: "GS", kind: "dc_source", from: "q2", to: "q1", label: "GS", side: 1 }];
    if (B.core === "bar") parts.push({ id: "Fe", kind: "solid", material: "iron", in: "L", size_m: [0.15, 0.04], z: 0 });
    parts.push({ id: "Pr", kind: "solid", material: "plastic", size_m: [0.09, 0.006], at: "p", side: 1, label: "B" }, { id: "Tp", kind: "solid", material: "copper", size_m: [0.004, 0.006], at: "tip" });
    return { points: { c: [0, 0], t1: [-1.3, 3], t2: [1.3, 3], q1: [-1.3, 4.8], q2: [1.3, 4.8], p: [(0.085 + 0.045) * sm, 0.003 * sm], tip: [0.085 * sm, 0.003 * sm] }, wires: [{ path: ["t1", "q1"] }, { path: ["t2", "q2"] }], slots: {}, scale: { m: sm, ...(o.phone ? {} : { I: 5 }) }, margin: 1.4, parts };
  }
  const parts = [{ id: "U", kind: "solid", material: "iron", u_m: CORE, at: "hang", angle: 180, side: 1, label: "" },
    { id: "L", kind: "coil", from: "t2", to: "t1", at: "c", axis: 90, length_m: 0.07, bore_m: 0.0458, outer_m: 0.09, sense: 1, label: o.phone ? "" : turnsOf(500), arrow: false, name_side: "leads" },
    { id: "GS", kind: "dc_source", from: "q1", to: "q2", label: o.phone ? "" : "GS", side: -1 }];
  const under = CORE.height + gap;
  if (gap > 0) parts.push({ id: "Pp", kind: "solid", material: gap > 0.0003 ? "cardboard" : "paper", size_m: [0.15, gap], at: { part: "U", anchor: "top" }, angle: 180, side: 1, label: o.phone ? "" : t("{d} mm", { d: fmt(1000 * gap, "~g") }), travel_m: [[0, 0], [0, -(B.drop || 0)]] });
  parts.push({ id: "Y", kind: "solid", material: "iron", size_m: [0.15, 0.04], at: "y", angle: 180, side: -1, label: o.phone ? t("yoke") : t("yoke, 1.88 kg"), travel_m: [[0, 0], [0, -(B.drop || 0)]] });
  // (its stand comes up to the yoke and goes down by the height the yoke then falls)
  parts.push({ id: "St", kind: "solid", material: "wood", size_m: [0.09, 0.02], at: "st", angle: 180, side: -1, label: B.stages ? t("stand") : t("held"), travel_m: [[0, 0], [0, -(B.drop || 0)]] });
  return { points: { hang: [0, 0], c: [-0.055 * sm, 0.085 * sm], t1: [-7.4, 2.2], t2: [-7.4, 4.8], q1: [-10.4, 2.2], q2: [-10.4, 4.8], y: [0, under * sm], st: [0, (under + 0.04) * sm] }, wires: [{ path: ["t1", "q1"] }, { path: ["t2", "q2"] }], slots: {}, scale: { m: sm, ...(o.phone ? {} : { I: 5 }) }, margin: o.phone ? 2 : 1.4, parts };
}

export function createView(ctx) {
  addStyle();
  let sch = null;  // made for the first bench that is drawn with it: a card and a coil's lines have none
  const left = el("div", { class: "s29-sch" });
  const cv = el("canvas", { class: "s29-canvas" });
  const own = el("div", { class: "canvas-wrap s29-own" }, cv);
  const note = el("div", { class: "s29-note" });
  const center = el("div", { class: "s29-c" }, left, own, note);
  const isPhone = () => matchMedia("(max-width: 999px)").matches;
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  let H = null, axis = null, msgs = [], last = null, laid = "", phone = isPhone();
  const L = {};
  // the probe on a card stands on a node of the map: the click's nearest one
  // until it is moved it stands at each set-up's own place
  let at = null, held = false, moved = false;
  const toNode = (e) => {
    if (!L.card) return;
    const r = cv.getBoundingClientRect(), C = L.card, i = Math.round((e.clientX - r.left - C.x) / C.k / C.step), j = Math.round((C.y - (e.clientY - r.top)) / C.k / C.step);
    at = [Math.max(-C.n[0], Math.min(C.n[0], i)), Math.max(-C.n[1], Math.min(C.n[1], j))]; moved = true;
    if (last) render(...last);
  };
  cv.addEventListener("pointerdown", (e) => { if (!L.card) return; held = true; cv.setPointerCapture(e.pointerId); toNode(e); });
  cv.addEventListener("pointermove", (e) => { if (held) toNode(e); });
  for (const n of ["pointerup", "pointercancel"]) cv.addEventListener(n, () => { held = false; });
  new ResizeObserver(() => { if (isPhone() !== phone) { phone = isPhone(); arrange(); } if (ctx.requestRender) ctx.requestRender(); }).observe(center);
  const field_ = () => css("--ok") || "#2b8a3e", force_ = () => css("--mod") || "#d9480f";  // the colours of B and of F in the schematic
  const muted = () => css("--muted") || "#69707a", ink = () => css("--ink") || "#1d2127", accent = () => css("--accent") || "#1c6dd0", bad = () => css("--bad") || "#c92a2a";

  // the two canvases' places for the bench shown
  function arrange() {
    const s = H ? (SPLIT[H.mode] === 0.48 && !on.graph ? 1 : SPLIT[H.mode]) : 0.5, band = ctx.screen === "watch" && !phone ? WATCH_BAND : 0;
    center.style.paddingBottom = band ? `${band}px` : ""; center.style.flexDirection = "row";
    if (H && s > 0 && !sch) { sch = createSchematic({ title: t("The bench") }); sch.el.style.minHeight = "0"; left.append(sch.el); }
    left.style.display = s > 0 ? "flex" : "none"; own.style.display = s < 1 ? "block" : "none";
    left.style.flex = `${s} ${s} 0`; own.style.flex = `${1 - s} ${1 - s} 0`;
    cv.classList.toggle("probe", !!H && ["card", "magnets"].includes(H.mode));
    note.textContent = ""; center.style.paddingTop = "";
    laid = "";
  }

  // --- drawing helpers ---------------------------------------------------------------------------------------------------
  function label(g, text, x, y, size = 11, ax = 0, back = null) {
    g.font = `${size}px sans-serif`;
    const w = g.measureText(text).width, W = cv.clientWidth;
    const X = Math.max(2, Math.min(W - w - 2, x - ax * w));
    if (back) { const f = g.fillStyle; g.fillStyle = back; g.fillRect(X - 2, y - size, w + 4, size + 4); g.fillStyle = f; }
    g.fillText(text, X, y);
    (L.labels = L.labels || []).push({ x: X, y: y - size, w, h: size + 3, text });
    return w;
  }
  // a text in lines no wider than w; returns the y under it
  function lines(g, text, x, y, w, size = 11) {
    g.font = `${size}px sans-serif`;
    let row = "";
    for (const word of String(text).split(" ")) {
      const next = row ? `${row} ${word}` : word;
      if (row && g.measureText(next).width > w) { label(g, row, x, y, size); y += size + 3; row = word; } else row = next;
    }
    if (row) { label(g, row, x, y, size); y += size + 3; }
    return y;
  }
  function line(g, a, b, dash = null) { g.setLineDash(dash || []); g.beginPath(); g.moveTo(...a); g.lineTo(...b); g.stroke(); g.setLineDash([]); }
  function head(g, [x, y], [ux, uy], size = 7) {
    g.beginPath(); g.moveTo(x, y); g.lineTo(x - size * ux - 0.55 * size * uy, y - size * uy + 0.55 * size * ux);
    g.lineTo(x - size * ux + 0.55 * size * uy, y - size * uy - 0.55 * size * ux); g.closePath(); g.fill();
  }
  function arrow(g, a, b, size = 7) {
    const l = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (l < 1) return;
    const u = [(b[0] - a[0]) / l, (b[1] - a[1]) / l];
    line(g, a, [b[0] - 0.7 * size * u[0], b[1] - 0.7 * size * u[1]]); head(g, b, u, size);
  }
  // a wire's section: ⊗ a current away from the viewer (into > 0), ⊙ toward the viewer, an empty circle without current
  function section(g, x, y, r, into) {
    g.fillStyle = "#c77b3b"; g.strokeStyle = ink(); g.lineWidth = 1; g.beginPath(); g.arc(x, y, r, 0, 2 * Math.PI); g.fill(); g.stroke();
    g.strokeStyle = g.fillStyle = "#1b1f27"; g.lineWidth = Math.max(1, 0.18 * r);
    if (into > 0) { const q = 0.6 * r; line(g, [x - q, y - q], [x + q, y + q]); line(g, [x - q, y + q], [x + q, y - q]); }
    else if (into < 0) { g.beginPath(); g.arc(x, y, Math.max(1, 0.28 * r), 0, 2 * Math.PI); g.fill(); }
    g.lineWidth = 1;
  }

  // --- the wire seen along itself ------------------------------------------------------------------------------------------
  // the viewer looks the way a positive current flows: a positive current goes away from the viewer (⊗); to the right is the
  // side `right` of the wire (over the meridian: the east; across it: the south)
  function drawSide(g, B, st, phi) {
    const W = cv.clientWidth, Hc = cv.clientHeight, across = st.way === "across", under = st.way === "under", h = under ? -B.d : B.d;
    const lead = st.way === "lead_under" ? -0.055 : 0;
    const top = Math.max(h, 0) + 0.012, low = Math.min(h, lead, 0) - 0.016, half = Math.max(0.6 * B.L, 0.03);
    g.fillStyle = muted();
    const title = across ? t("seen from the west, along the wire") : t("seen from the south, along the wire"), head0 = phone ? lines(g, title, 4, 12, W - 8) : (label(g, title, W / 2, 14, 11, 0.5), 20);
    const foot = phone ? 48 : 36, k = Math.min((W - 16) / (2 * half), (Hc - head0 - foot - 16) / (top - low)), cx = W / 2, y0 = head0 + 10 + k * top;
    if (!(k > 0)) return;  // the canvas has no height yet: the page is being laid out
    const X = (x) => cx + k * x, Y = (z) => y0 - k * z;
    // the wire's field line through the needle's middle; a wire's field goes clockwise round a current away from the viewer
    if (st.I) {
      const s = Math.sign(st.I);
      g.strokeStyle = accent(); g.fillStyle = accent(); g.save(); g.beginPath(); g.rect(0, head0, W, Hc - head0 - foot); g.clip();
      g.setLineDash([4, 3]); g.beginPath(); g.arc(X(0), Y(h), k * B.d, 0, 2 * Math.PI); g.stroke(); g.setLineDash([]);
      for (const a of [0.5, -0.5]) {  // two arrowheads on the line, at its sides
        const c = Math.cos(a * Math.PI), q = Math.sin(a * Math.PI), p = [X(0) + k * B.d * q, Y(h) - k * B.d * c];
        head(g, p, [s * c, s * q], 7);
      }
      g.restore();
    }
    // the needle as seen from here: its two halves foreshortened
    const dir = across ? Math.sin((phi - 92) * DEG) : Math.sin(phi * DEG), l = 0.5 * B.L * dir;
    g.strokeStyle = muted(); line(g, [X(0), Y(0)], [X(0), Y(0) + 12]);
    g.lineWidth = 5; g.strokeStyle = "#5d6673"; line(g, [X(0), Y(0)], [X(l), Y(0)]); g.strokeStyle = "#c9ced6"; line(g, [X(0), Y(0)], [X(-l), Y(0)]); g.lineWidth = 1;
    if (st.I && on.fields) {  // the field of the wire (and its lead) at the needle's middle, over the needle: its direction only, green as in the view from above
      const right = across ? [Math.cos(92 * DEG), -Math.sin(92 * DEG)] : [1, 0], b = st.Bw[0] * right[0] + st.Bw[1] * right[1], e = X(0) + Math.sign(b) * Math.min(34, 0.3 * W);
      // (it may lie along the needle: a light edge parts them, its letter stands on the side the needle's letters leave free)
      g.strokeStyle = g.fillStyle = css("--canvas") || "#fff"; g.lineWidth = 6; line(g, [X(0), Y(0)], [e - 3 * Math.sign(b), Y(0)]); head(g, [e + 3 * Math.sign(b), Y(0)], [Math.sign(b), 0], 16);
      g.strokeStyle = g.fillStyle = field_(); g.lineWidth = 2.5; arrow(g, [X(0), Y(0)], [e, Y(0)], 10); g.lineWidth = 1;
      label(g, "B", e, Y(0) + (under ? 20 : -9), 13, 0.5);
      lines(g, t("B: only its direction"), 4, Hc - foot + 14, W - 8, 10.5);
      L.sideB = Math.sign(b);
    }
    g.fillStyle = ink(); g.beginPath(); g.arc(X(0), Y(0), 2.5, 0, 2 * Math.PI); g.fill();
    if (Math.abs(k * l) > 14) { label(g, "N", X(l), Y(0) + (under ? -8 : 16), 11, 0.5); label(g, "S", X(-l), Y(0) + (under ? -8 : 16), 11, 0.5); }
    const r = Math.max(6, (k * B.wire_d) / 2);
    section(g, X(0), Y(h), r, Math.sign(st.I));
    // the return lead where it runs near
    const back = st.path[3], front = st.path[0], off = [(back[0] - front[0]) * (across ? Math.cos(92 * DEG) : 1) + (back[1] - front[1]) * (across ? -Math.sin(92 * DEG) : 0), back[2]];
    if (Math.abs(off[0]) < 0.1) { section(g, X(off[0]), Y(off[1]), r, -Math.sign(st.I)); g.fillStyle = muted(); const low_ = off[1] < 0; label(g, t("the return lead"), X(off[0]) + (low_ ? (phone ? 0 : r + 4) : -r), Y(off[1]) + (low_ ? (phone ? r + 13 : 4) : -r - 5), 10, low_ && phone ? 0.5 : 0, css("--canvas")); L.lead = [X(off[0]), Y(off[1])]; }
    else { g.fillStyle = muted(); label(g, phone ? t("the leads: 0.5 m →") : t("the leads run 0.5 m to the right →"), W - 4, Hc - 6, 10, 1); }
    // the distance, on the side the arrow of B leaves free; a return lead beside the wire takes the right one
    const to = L.sideB < 0 && st.way !== "beside" ? 1 : -1, xd = X(0) + to * Math.min(0.38 * W, Math.max(20, r + 14)), ya = Y(Math.max(h, 0)), yb = Y(Math.min(h, 0));
    g.strokeStyle = g.fillStyle = ink();
    line(g, [xd, ya], [xd, yb]); for (const y of [ya, yb]) line(g, [xd - 4, y], [xd + 4, y]);
    label(g, t("{d} cm", { d: fmt(100 * B.d, "~g") }), xd + 5 * to, (ya + yb) / 2 + 4, 11, to > 0 ? 0 : 1);
    // which way is which
    // (over the needle's ends; on a phone the letter of B stands there and they go under the needle's letters)
    const yw = Y(0) + (under ? -22 : phone ? 30 : -8);
    g.fillStyle = muted(); label(g, across ? t("the north") : t("the west"), 4, yw, 10); label(g, across ? t("the south") : t("the east"), W - 4, yw, 10, 1);
    L.side = { x: X(0), y: Y(0), k, wire: [X(0), Y(h)], tip: X(l), into: Math.sign(st.I) };
  }

  function drawNeedle(g, frame) {
    const B = H.bench, k = H.mode === "oersted" ? frame.stage : 0;
    const st = H.mode === "oersted" ? B.stages[k] : B, phi = H.mode === "oersted" ? frame.phi : frame.meas.phi;
    const key = [H.mode, k, on.fields, phone, B.L, st.way].join();
    if (laid !== key) { laid = key; sch.setState({}); sch.setLayout(compose(needleLayout(B, st, { phone, fields: on.fields }), {}), null); }
    const bodies = { Nd: { phi: phi * DEG, ...(B.hold && typeof frame.meas.hold_lo === "number" ? { band: B.hold } : {}) }, W: { i: phone && st.way !== "across" ? -st.I : st.I } };
    if (on.fields) { bodies.Be = { v: [0, B.H] }; if (st.I) bodies.Bw = { v: [st.Bw[0], st.Bw[1]] }; }
    sch.setState({ bodies });
    drawSide(g, B, st, phi);
    // where it could stand without friction, once it rests: they explain a rest that a tap ends. Said where there is more than one such
    // place or the only one lies far off (across the wire's field at −3 A and 3 cm it stands at −10° and a tap turns it to −130°)
    const m = frame.meas || {}, more = H.mode === "needle" && typeof m.rest === "number" && (B.other.length || Math.abs(Math.sin(0.5 * (m.rest - m.tapped) * DEG)) > Math.sin(2.5 * DEG));
    // (a lead straight under the wire is hidden by it in the view from above)
    const says = [st.way === "lead_under" ? t("The return lead is hidden under the wire: it runs {d} cm under the needle.", { d: fmt(-100 * st.path[3][2], "~g") }) : "",
      more ? t("Without the pivot's friction it would settle at {list}.", { list: [m.tapped, ...B.other].map((a) => t("{a}°", { a: fmt(a, ".0f") })).join(t(" or ")) }) : ""];
    tell(says.filter(Boolean).join(" "));
    L.phi = phi; L.stage = k; L.way = st.way; L.I = st.I; L.note = note.textContent;
  }

  // --- a card seen from above ------------------------------------------------------------------------------------------------
  const data = (what) => msgs.findLast((m) => m.what === what);
  const DARK = "#5c636a", LIGHT = "#ced4da";  // the poles, as the schematic's
  // the lines, whole hundredths of a millimetre; an arrowhead along the field in the middle of each
  function polylines(g, d, X, Y, sign = 1) {
    if (!d) return 0;
    g.strokeStyle = g.fillStyle = accent(); g.lineWidth = 1.3;
    for (let i = 0; i + 1 < d.first.length; i++) {
      const a = d.first[i], b = d.first[i + 1];
      let len = 0, half = 0;
      g.beginPath();
      for (let k = a; k < b; k++) {
        const x = X(1e-5 * d.xy[2 * k]), y = Y(1e-5 * d.xy[2 * k + 1]);
        if (k === a) g.moveTo(x, y); else { g.lineTo(x, y); len += Math.hypot(x - X(1e-5 * d.xy[2 * k - 2]), y - Y(1e-5 * d.xy[2 * k - 1])); }
      }
      g.stroke();
      if (len < 16) continue;
      for (let k = a + 1; k < b; k++) {
        const p = [X(1e-5 * d.xy[2 * k - 2]), Y(1e-5 * d.xy[2 * k - 1])], q = [X(1e-5 * d.xy[2 * k]), Y(1e-5 * d.xy[2 * k + 1])], l = Math.hypot(q[0] - p[0], q[1] - p[1]);
        if (half + l >= len / 2 && l > 0) { const u = [sign * (q[0] - p[0]) / l, sign * (q[1] - p[1]) / l], f = (len / 2 - half) / l; (L.heads = L.heads || []).push([p[0] + f * (q[0] - p[0]), p[1] + f * (q[1] - p[1])]); head(g, [p[0] + f * (q[0] - p[0]) + 4 * u[0], p[1] + f * (q[1] - p[1]) + 4 * u[1]], u, 8); break; }
        half += l;
      }
    }
    g.lineWidth = 1;
    return d.first.length - 1;
  }
  // a small compass: its needle in the direction a (from +x, counterclockwise), the dark half its north pole
  function compass(g, x, y, r, a) {
    const c = Math.cos(a), s = -Math.sin(a), w = 0.3 * r;
    g.fillStyle = css("--canvas") || "#fff"; g.strokeStyle = muted(); g.globalAlpha = 0.85; g.beginPath(); g.arc(x, y, r, 0, 2 * Math.PI); g.fill(); g.globalAlpha = 1; g.stroke();
    for (const [e, tone] of [[1, DARK], [-1, LIGHT]]) { g.fillStyle = tone; g.beginPath(); g.moveTo(x + 0.86 * e * r * c, y + 0.86 * e * r * s); g.lineTo(x - w * s, y + w * c); g.lineTo(x + w * s, y - w * c); g.closePath(); g.fill(); g.stroke(); }
  }
  const field = (d, i) => (d.lb[i] === H.bench.none ? null : d.lb[i] === 0 ? { b: 0, a: null } : { b: 10 ** (H.bench.low + H.bench.decade * d.lb[i]), a: (d.dir[i] * 2 * Math.PI) / 65536 });
  const teslas = (b) => (b < 1e-3 ? t("{b} µT", { b: fmt(1e6 * b, ".3g") }) : t("{b} mT", { b: fmt(1e3 * b, ".3g") }));

  function drawCard(g, frame) {
    const B = H.bench, W = cv.clientWidth, Hc = cv.clientHeight, foot = phone ? 64 : 40, top = 8;
    const k = Math.min((W - 12) / (2 * B.half[0]), (Hc - foot - top) / (2 * B.half[1])), cx = W / 2, cy = top + k * B.half[1];
    const X = (x) => cx + k * x, Y = (y) => cy - k * y, n = B.half.map((h) => Math.round(h / B.step)), nx = 2 * n[0] + 1;
    const map = data("map"), rods = data("rods"), places = data("places"), ln = data("lines");
    g.save(); g.beginPath(); g.rect(X(-B.half[0]), Y(B.half[1]), 2 * k * B.half[0], 2 * k * B.half[1]);
    g.fillStyle = css("--panel") || "#fafafa"; g.fill(); g.strokeStyle = muted(); g.stroke(); g.clip();
    // the bars under the card
    const boxes = [];
    for (const m of B.bars || []) {
      const x0 = X(m.c[0] - m.L / 2), w = k * m.L, h = k * m.W, y0 = Y(m.c[1] + m.W / 2), east = m.north === 0;
      for (const [q, tone] of [[0, east ? LIGHT : DARK], [1, east ? DARK : LIGHT]]) { g.fillStyle = tone; g.fillRect(x0 + (q * w) / 2, y0, w / 2, h); }
      g.strokeStyle = ink(); g.strokeRect(x0, y0, w, h); boxes.push([x0, y0, w, h, east]);
    }
    if (on.filings && rods && places) {
      const l = Math.max(1.6, 0.5 * k * B.rod); g.strokeStyle = ink(); g.globalAlpha = 0.8; g.lineWidth = Math.max(1, 0.25 * k * B.rod); g.beginPath();
      for (let i = 0; i < rods.angle.length; i++) { const a = (rods.angle[i] * Math.PI) / 256, x = X(1e-5 * places.xy[2 * i]), y = Y(1e-5 * places.xy[2 * i + 1]), c = l * Math.cos(a), s = l * Math.sin(a); g.moveTo(x - c, y + s); g.lineTo(x + c, y - s); }
      g.stroke(); g.globalAlpha = 1; g.lineWidth = 1;
    }
    const drawn = on.lines ? polylines(g, ln, X, Y) : 0;
    // the current's sections in the card: I > 0 comes up through it toward the viewer (the wire), the loop's and the coil's
    // axis points to the right for I > 0: up through the card at their northern side
    const s = Math.sign(B.I || 0), r = Math.max(3, (k * (B.d || 0)) / 2);
    if (B.source === "wire") section(g, X(0), Y(0), Math.max(6, r), -s);
    else if (B.source) for (const x of B.places || [0]) for (const e of [1, -1]) section(g, X(x), Y((e * B.D) / 2), r, -e * s);
    let count = 0;
    if (on.compasses && map) {
      const every = Math.max(1, Math.round((B.bars ? 0.02 : 0.018) / B.step)), R = Math.min(12, 0.36 * every * B.step * k), hit = (x, y) => boxes.some(([x0, y0, w, h]) => x > x0 - R && x < x0 + w + R && y > y0 - R && y < y0 + h + R);
      const near = (x, y) => B.source && (B.source === "wire" ? Math.hypot(x, y) < 0.008 : (B.places || [0]).some((q) => Math.abs(x - q) < 0.006 && Math.abs(Math.abs(y) - B.D / 2) < 0.006));
      for (let j = -n[1] + (n[1] % every || every); j <= n[1] - 1; j += every) for (let i = -n[0] + (n[0] % every || every); i <= n[0] - 1; i += every) {
        const f = field(map, (j + n[1]) * nx + i + n[0]), x = X(i * B.step), y = Y(j * B.step);
        if (f && f.a !== null && !hit(x, y) && !near(i * B.step, j * B.step)) { compass(g, x, y, R, f.a); count++; }
      }
    }
    for (const [x0, y0, w, h, east] of boxes) {  // the poles' letters and the forces over everything
      g.font = `bold ${Math.max(11, Math.min(15, 0.7 * h))}px sans-serif`; const q = 0.35 * h + 4;
      g.fillStyle = east ? "#1d2127" : "#fff"; g.fillText(east ? "S" : "N", x0 + 6, y0 + h / 2 + q / 2); g.fillStyle = east ? "#fff" : "#1d2127"; g.fillText(east ? "N" : "S", x0 + w - 17, y0 + h / 2 + q / 2);
    }
    if (boxes.length === 2 && B.bars[0].c[2] !== B.bars[1].c[2]) {  // two bars one on the other look like one from above
      const [x0, y0, w, h] = boxes[0]; g.fillStyle = ink(); g.font = "bold 13px sans-serif"; label(g, "×2", x0 + w / 2, y0 + h / 2 + 5, 13, 0.5, css("--canvas"));
    }
    const F = frame.meas.force;
    if (on.force && typeof F === "number" && boxes.length === 2) {
      const [a, b] = boxes, end = B.how === "end", l = Math.min(34, 0.12 * k), sg = Math.sign(F); g.fillStyle = g.strokeStyle = force_(); g.lineWidth = 2.5;
      const ca = [a[0] + a[2] / 2, a[1] + a[3] / 2], cb = [b[0] + b[2] / 2, b[1] + b[3] / 2];
      if (end) { const p = sg > 0 ? [[ca[0], ca[0] + l], [cb[0], cb[0] - l]] : [[ca[0], ca[0] - l], [cb[0], cb[0] + l]]; for (const [q, e] of p) arrow(g, [q, ca[1]], [e, ca[1]], 9); }
      else { const d = sg > 0 ? 1 : -1; for (const [q, e] of [[a, -d], [b, d]]) { const x = q[0] + q[2] / 2, y = q[1] + q[3] / 2; arrow(g, [x, y], [x, y + e * 0.8 * l], 9); } }
      g.lineWidth = 1; L.force = sg;
    }
    if (B.probe) {  // Lab part 3: the Hall probe, its tip where it reads
      const x = X(B.end + 0.001 * frame.meas.dist); g.fillStyle = "#5b9bd5"; g.strokeStyle = ink(); g.fillRect(x, Y(0) - 3, k * 0.05, 6); g.strokeRect(x, Y(0) - 3, k * 0.05, 6); g.fillStyle = "#c06a2b"; g.fillRect(x - 1, Y(0) - 3, 4, 6);
      L.hall = [x, Y(0)];
    } else if (B.bars) { const x = X(B.x50); g.strokeStyle = g.fillStyle = ink(); g.lineWidth = 2; line(g, [x - 5, Y(0)], [x + 5, Y(0)]); line(g, [x, Y(0) - 5], [x, Y(0) + 5]); g.lineWidth = 1; label(g, t("50 mm"), Math.min(x, X(B.half[0]) - 22), Y(0) + 20, 11, 0.5, css("--panel")); L.cross = [x, Y(0)]; }
    if (B.probe) {
      g.restore(); const v = frame.meas.shown;
      let says = typeof v === "number" ? t("The Hall probe, {d} mm beyond the end: {b} mT", { d: fmt(frame.meas.dist, "~g"), b: fmt(v, ".3f") }) : t("The Hall probe, {d} mm beyond the end: over ±10 mT", { d: fmt(frame.meas.dist, "~g") });
      if (typeof frame.meas.across === "number") says += ` ${t("along the axis; across it B is {b} mT, which this probe does not feel", { b: fmt(frame.meas.across, ".3g") })}`;
      g.fillStyle = ink(); const y9 = lines(g, says, 6, Hc - foot + 14, W - 12, phone ? 11.5 : 13);
      g.fillStyle = muted(); if (y9 <= Hc) label(g, t("a needle's dark half is its north pole"), W - 6, Hc - 4, 10.5, 1);
      Object.assign(L, { shape: { x: cx, y: cy, k, step: B.step, n }, drawnLines: drawn, compasses: count, rods: on.filings && rods ? rods.angle.length : 0, boxes });
      return;
    }
    // the probe on its node
    if (!at || Math.abs(at[0]) > n[0] || Math.abs(at[1]) > n[1]) at = B.bars ? [Math.round(B.x50 / B.step), 0] : B.source === "coil" ? [0, 0] : [Math.round(0.021 / B.step), 0];
    const f = map && field(map, (at[1] + n[1]) * nx + at[0] + n[0]), px = X(at[0] * B.step), py = Y(at[1] * B.step);
    g.strokeStyle = g.fillStyle = bad(); g.lineWidth = 2; g.beginPath(); g.arc(px, py, 7, 0, 2 * Math.PI); g.stroke();
    if (f && f.a !== null) arrow(g, [px, py], [px + 26 * Math.cos(f.a), py - 26 * Math.sin(f.a)], 8);
    g.lineWidth = 1; g.restore();
    const x = fmt(1000 * at[0] * B.step, "~g"), y = fmt(1000 * at[1] * B.step, "~g");
    const place = B.bars ? t("Probe at x = {x} mm, y = {y} mm, {h} mm above the bars' middle", { x, y, h: fmt(1000 * B.above, "~g") }) : t("Probe {x} mm east, {y} mm north", { x, y });
    let deg = f ? (90 - (f.a * 180) / Math.PI + 720) % 360 : 0; if (deg >= 359.5) deg = 0;
    const what = !f ? t("inside the wire: no reading") : B.bars || f.a === null ? t("B along the card {b}", { b: teslas(f.b) }) : t("B = {b}, {a}° clockwise from north", { b: teslas(f.b), a: fmt(deg, ".0f") });
    g.fillStyle = bad(); let yy = Hc - foot + 14; yy = lines(g, `${place}: ${what}`, 6, yy, W - 12, phone ? 11.5 : 13);
    if (L.force) { g.fillStyle = force_(); const row = t("the forces' arrows: only the direction"); if (phone) { label(g, row, 6, yy, 11); yy += 14; } else label(g, row, 6, Hc - 4, 11); }
    g.fillStyle = muted(); if (!phone || yy <= Hc) label(g, phone ? t("a needle's dark half is its north pole") : t("click the card to move the probe; a needle's dark half is its north pole"), W - 6, Hc - 4, 10.5, 1);
    if (!B.bars) { g.fillStyle = muted(); label(g, t("north ↑"), X(B.half[0]) - 6, Y(B.half[1]) + 14, 11, 1, css("--panel")); }
    Object.assign(L, { card: { x: cx, y: cy, k, step: B.step, n }, probe: { node: [...at], b: f ? f.b : null, a: f ? f.a : null }, drawnLines: drawn, compasses: count, rods: on.filings && rods ? rods.angle.length : 0, boxes });
  }

  // --- the coil in its section, and B along its axis -------------------------------------------------------------------------
  function drawCoil(g, frame) {
    const B = H.bench, W = cv.clientWidth, Hc = cv.clientHeight, lab = H.mode === "coil_lab", x0 = -0.225, x1 = 0.315, padL = phone ? 34 : 46;
    const I = lab ? frame.meas.amp : B.I, s = Math.sign(I), k = Math.min((W - padL - 8) / (x1 - x0), (Hc * (lab ? 0.72 : 0.5)) / (2 * B.window[1])), X = (x) => padL + k * (x - x0), cy = 6 + k * B.window[1], Y = (y) => cy - k * y;
    g.save(); g.beginPath(); g.rect(X(x0), 6, k * (x1 - x0), 2 * k * B.window[1]); g.clip();
    const drawn = on.lines && I ? polylines(g, data("lines"), X, Y, s) : 0;
    g.strokeStyle = muted(); line(g, [X(x0), Y(0)], [X(x1), Y(0)], [8, 4, 2, 4]);
    const r = Math.max(2.2, (k * B.wire) / 2);
    for (const x of B.places) for (const e of [1, -1]) section(g, X(x), Y((e * B.D) / 2), r, -e * s);
    // the turns are too small to read their signs: one of each row large, over the first turn and under it, and in words
    if (s) for (const e of [1, -1]) {
      const x = X(B.places[0]), y = Y((e * B.D) / 2) - e * (r + 11);
      section(g, x, y, 7, -e * s); g.fillStyle = ink(); label(g, -e * s > 0 ? t("away from you") : t("towards you"), x + 12, y + 4, 10.5, 0, css("--canvas")); (L.signs = L.signs || []).push([x, y, 7]);
    }
    // the probe: its tip where it reads, a short stem, turned as it is held, and a thin cable out of the coil's right end
    const px = 0.01 * frame.meas.x, tilt = lab ? (B.probe.tilt * Math.PI) / 180 : 0, stem = 0.035, h = Math.max(4, k * 0.006), end = [px + stem * Math.cos(tilt), stem * Math.sin(tilt)];
    g.strokeStyle = "#5b9bd5"; g.lineWidth = 1.5; g.beginPath(); g.moveTo(X(end[0]), Y(end[1])); g.quadraticCurveTo(X(end[0] + 0.02 * Math.cos(tilt)), Y(end[1] + 0.02 * Math.sin(tilt)), X(Math.max(end[0] + 0.03, x1)), Y(end[1])); g.stroke(); g.lineWidth = 1;
    g.save(); g.translate(X(px), Y(0)); g.rotate(-tilt); g.fillStyle = "rgba(91,155,213,0.55)"; g.strokeStyle = "#5b9bd5"; g.fillRect(0, -h / 2, k * stem, h); g.strokeRect(0, -h / 2, k * stem, h); g.fillStyle = "#c06a2b"; g.fillRect(-1, -h / 2, 5, h);
    if (lab) {  // the direction its element feels: along the stem, or across it
      const e = B.probe.element === "tangential" ? [0, -1] : [1, 0], q = [2 + 8 * e[0], -h / 2 - 7];
      g.strokeStyle = g.fillStyle = ink(); g.lineWidth = 1.5; const [a0, a1] = [[q[0] - 9 * e[0], q[1] - 7 * e[1]], [q[0] + 9 * e[0], q[1] + 11 * e[1]]]; arrow(g, a0, a1, 6); g.lineWidth = 1; L.feels = { tilt, e };
    }
    g.restore();
    // B on one scale, stated: 1 mT to 30 px (14 on a phone)
    if (I) { const px1 = phone ? 14 : 30, l = s * px1 * Math.abs(frame.meas.B); g.strokeStyle = g.fillStyle = field_(); g.lineWidth = 2.5; arrow(g, [X(px), Y(0)], [X(px) + l, Y(0)], Math.min(8, 0.6 * Math.abs(l))); const yb = 6 + 2 * k * B.window[1] - 8, xb = X(x1) - 6; arrow(g, [xb - px1, yb], [xb, yb], 8); g.lineWidth = 1; label(g, t("{b} mT", { b: fmt(1, "d") }), xb - px1 - 5, yb + 4, 10.5, 1, css("--canvas")); L.arrow = l; L.scale = px1; }
    g.restore();
    Object.assign(L, { coil: { X: X(px), k, x0: X(0), first: X(B.places[0]), last: X(B.places.at(-1)), y: Y(0) }, drawnLines: drawn, into: -s });
    const yTop = 6 + 2 * k * B.window[1] + 12;
    if (lab) {  // the probe's display
      const w = Math.min(230, W - 20), hb = 54, bx = Math.max(8, W / 2 - w / 2), by = Math.min(Hc - hb - (phone ? 36 : 22), yTop);
      g.fillStyle = "#1d2530"; g.strokeStyle = ink(); g.fillRect(bx, by, w, hb); g.strokeRect(bx, by, w, hb);
      const v = frame.meas.shown; g.fillStyle = "#9be59b"; g.font = "26px monospace"; const txt = `${fmt(v, ".3f")} ${t("mT")}`; g.fillText(txt, bx + w - 14 - g.measureText(txt).width, by + 36);
      g.fillStyle = muted(); lines(g, `${B.probe.zeroed ? t("Hall probe, zeroed without the current") : t("Hall probe, not zeroed")}; ${t("it feels the part of B along the small arrow at its tip")}`, bx, by + hb + 15, Math.max(w, W - bx - 8), 11.5); L.display = v;
      return;
    }
    const yBot = Hc - 30, top4 = 4e-1 * Math.abs(B.I), PX = (x) => X(x), PY = (b) => yBot - ((yBot - yTop) * b) / top4;  // 4 mT at 10 A: one scale for every length
    g.strokeStyle = g.fillStyle = muted(); line(g, [PX(0), yTop], [PX(0), yBot]); line(g, [PX(0), yBot], [PX(0.3), yBot]);
    for (let q = 0; q <= 4; q++) { const b = (q * top4) / 4; line(g, [PX(0) - 4, PY(b)], [PX(0), PY(b)]); label(g, q === 4 ? t("{b} mT", { b: fmt(s * b, "~g") }) : fmt(s * b, "~g"), PX(0) - 7, PY(b) + 4, 10.5, 1); }
    for (let q = 0; q <= 30; q += 5) { line(g, [PX(0.01 * q), yBot], [PX(0.01 * q), yBot + 4]); label(g, fmt(q, "d"), PX(0.01 * q), yBot + 15, 10.5, 0.5); }
    label(g, t("from the coil's middle, cm"), PX(0.3), yBot + 27, 11, 1);
    g.strokeStyle = bad(); g.fillStyle = bad(); const far = Math.abs(frame.meas.long); line(g, [PX(0), PY(far)], [PX(0.3), PY(far)], [6, 4]); label(g, t("a long coil: µ₀NI/L"), PX(0.3), PY(far) + (far > 0.85 * top4 ? 13 : -5), 11, 1);
    g.strokeStyle = muted(); line(g, [PX(B.L / 2), yTop], [PX(B.L / 2), yBot], [2, 3]); g.fillStyle = muted(); label(g, t("its end"), PX(B.L / 2) + 4, yTop + 3, 10.5, 0);
    g.strokeStyle = accent(); g.lineWidth = 2; g.beginPath(); B.curve.forEach((b, i) => { const p = [PX(0.005 * i), PY(Math.abs(b))]; if (i) g.lineTo(...p); else g.moveTo(...p); }); g.stroke(); g.lineWidth = 1;
    const p = [PX(px), PY(Math.abs(frame.meas.B))]; g.fillStyle = accent(); g.beginPath(); g.arc(...p, 5, 0, 2 * Math.PI); g.fill(); g.strokeStyle = accent(); line(g, [p[0], Y(0)], p, [2, 3]);
    L.dot = p; L.far = PY(far); L.plot = { x0: PX(0), y0: yBot, y1: yTop, top: top4 };
  }

  // --- the electromagnet: its pull against the current ----------------------------------------------------------------------------
  function drawLoop(g, frame) {
    const B = H.bench, W = cv.clientWidth, Hc = cv.clientHeight, st = B.stages ? B.stages[frame.stage] : null, pull = B.gap !== null;
    const cur = st ? st.currents : B.currents, y = st ? st.curve : B.curve, beyond = (st ? st.beyond : B.beyond) || [], low = 0.1, high = 5000;
    const xl = 44, xr = W - 10, yt = pull ? (phone ? 64 : 52) : phone ? 54 : 40, yb = Hc - 36, i0 = -0.5, i1 = 2.6, X = (i) => xl + ((xr - xl) * (i - i0)) / (i1 - i0);
    const lin = pull ? null : B.core === "bar" ? 18 : 1.5, Y = pull ? (f) => yb - ((yb - yt) * (Math.log10(Math.max(low, f)) - Math.log10(low))) / (Math.log10(high) - Math.log10(low)) : (f) => yb - ((yb - yt) * (f + 0.2 * lin)) / (1.2 * lin);
    g.fillStyle = g.strokeStyle = muted();
    line(g, [xl, yb], [xr, yb]); line(g, [X(0), yt], [X(0), yb], [2, 3]);
    for (const i of [-0.5, 0, 0.5, 1, 1.5, 2, 2.5]) { line(g, [X(i), yb], [X(i), yb + 4]); label(g, fmt(i, "~g"), X(i), yb + 15, 10.5, 0.5); }
    label(g, t("current, A"), xr, yb + 29, 11, 1);
    if (pull) for (const f of [0.1, 1, 10, 100, 1000]) { line(g, [xl - 4, Y(f)], [xl, Y(f)]); g.globalAlpha = 0.25; line(g, [xl, Y(f)], [xr, Y(f)]); g.globalAlpha = 1; label(g, fmt(f, "~g"), xl - 6, Y(f) + 4, 10.5, 1); }
    else for (let q = 0; q <= 3; q++) { const f = (q * lin) / 3; line(g, [xl - 4, Y(f)], [xl, Y(f)]); g.globalAlpha = 0.25; line(g, [xl, Y(f)], [xr, Y(f)]); g.globalAlpha = 1; label(g, fmt(f, "~g"), xl - 6, Y(f) + 4, 10.5, 1); }
    label(g, pull ? t("pull on the yoke, N") : t("B 10 mm in front of the end, mT"), 4, 14, 11.5); if (pull) label(g, t("every line ten times the last"), 4, 27, 10);
    if (pull) { g.strokeStyle = g.fillStyle = bad(); line(g, [xl, Y(B.weight)], [xr, Y(B.weight)], [6, 4]); label(g, t("the yoke's weight, {w} N", { w: fmt(B.weight, ".1f") }), xr, Y(B.weight) - 5, phone ? 10 : 11, 1); L.weight = Y(B.weight); }
    // the way of the current: rising, falling, backwards; what the iron's curve only carries on, thin
    const tones = [accent(), css("--mod") || "#d9480f", css("--new") || "#7a3fc0"], names = [t("rising"), t("falling"), t("backwards")];
    const branch = (k) => (cur[k] > cur[k - 1] ? 0 : cur[k] >= 0 ? 1 : 2);
    if (pull) {
      for (let k = 1; k < cur.length; k++) { if (Math.max(y[k - 1], y[k]) < low) continue; g.strokeStyle = tones[branch(k)]; g.lineWidth = beyond[k] ? 1.2 : 2.4; line(g, [X(cur[k - 1]), Y(y[k - 1])], [X(cur[k]), Y(y[k])]); }
      g.lineWidth = 1;
      // the legend over the graph, clear of its lines
      let x = 4; names.forEach((nm, q) => { g.fillStyle = tones[q]; x += label(g, nm, x, 42, 11.5) + 12; });
      if (beyond.some(Boolean)) { g.fillStyle = muted(); if (phone) label(g, t("thin: extrapolated"), 4, 56, 10.5); else label(g, t("thin: beyond LD's measured loop"), xr, 42, 10.5, 1); }
    } else {
      // here the iron's curve has no memory: one line for the whole way of the current; the coil by itself dashed beside the bar's
      // (each current once: the way there and back over each other would fill the dashes)
      const once = cur.map((i, k) => k).filter((k) => cur.indexOf(cur[k]) === k).sort((p, q) => cur[p] - cur[q]);
      const way = (v) => { g.beginPath(); once.forEach((k, q) => { const p = [X(cur[k]), Y(v[k])]; if (q) g.lineTo(...p); else g.moveTo(...p); }); g.stroke(); };
      const bar = B.core === "bar"; let x = 4;
      if (bar) { g.strokeStyle = g.fillStyle = accent(); g.lineWidth = 2.4; way(y); g.lineWidth = 1; x += label(g, t("with the iron bar"), x, 28, 11.5) + 14; if (phone) x = 4; }
      g.strokeStyle = g.fillStyle = bar ? muted() : accent(); g.lineWidth = bar ? 1.4 : 2.4; if (bar) g.setLineDash([5, 4]); way(B.alone); g.setLineDash([]); g.lineWidth = 1; label(g, bar ? t("the coil alone, dashed") : t("the coil alone"), x, bar && phone ? 42 : 28, 11.5);
    }
    const m = frame.meas, v = pull ? m.pull : m.B;
    if (typeof v === "number") { const p = [X(m.amp), Y(v)]; g.fillStyle = ink(); g.beginPath(); g.arc(...p, 5.5, 0, 2 * Math.PI); g.fill(); L.dot = p; }
    L.plot = { x: X(0), dx: X(1) - X(0), y1: pull ? Y(1) : Y(0), dec: pull ? Y(1) - Y(10) : null };
  }

  function layout(key, make) { if (laid !== key) { laid = key; sch.setState({}); sch.setLayout(compose(make(), {}), null); } }
  function drawCore(g, frame) {
    const B = H.bench, st = B.stages ? B.stages[frame.stage] : null, gap = st ? st.gap : B.gap, I = frame.meas.amp;
    layout([H.mode, B.core, gap, phone].join(), () => coreLayout(B, gap, { phone }));
    const d = st ? -frame.drop : 0, bodies = {};
    if (gap !== null) { bodies.Y = { d: [0, d] }; if (gap > 0) bodies.Pp = { d: [0, d] }; bodies.St = { d: [0, st && !frame.stand ? -B.drop : 0] }; }
    sch.setState({ i: { L: I, GS: I }, bodies });
    let say = "";
    if (st) say = frame.drop > 0 ? t("fallen at {i} mA", { i: fmt(1000 * st.I, ".0f") }) : frame.stand ? t("the stand still carries the yoke") : t("the yoke hangs");
    else if (gap !== null) say = frame.meas.pull >= B.weight ? t("would hold LD's yoke") : t("would let LD's yoke fall");
    note.textContent = say; Object.assign(L, { I, gap, drop: -d, note: say });
    if (g) drawLoop(g, frame);
  }
  // what happened, over the bench; on a phone the bench gives it room
  function tell(say) {
    note.textContent = say;
    center.style.paddingTop = phone && say ? `${Math.max(42, note.offsetTop + note.offsetHeight + 6)}px` : "";  // (two lines, or three)
  }
  function drawBalance(frame) {
    const B = H.bench, m = frame.meas, up = m.state === 1, gap = 0.001 * m.gap;
    // (after a jump the gap is closed and the pull across the closed gap is not computed: neither is drawn)
    layout([H.mode, B.material, B.hold, B.poles, phone, on.force, up].join(), () => balanceLayout(B, { phone, force: on.force, up }));
    const whole = up && B.hold !== "loose", bodies = { B: { m_g: m.shown === null ? 1e6 : m.shown }, M2: { d: [0, gap] }, M1: { d: [0, up ? gap : 0] }, ...(on.force && !up ? { F1: { v: [0, m.force] } } : {}) };
    if (whole) bodies[B.ballast ? "Bl" : "Wd"] = { d: [0, gap] };
    sch.setState({ bodies });
    const F = up ? fmt(B.lift[frame.k], ".3g") : "";
    const say = up ? (B.hold === "loose" ? t("The lower magnet has jumped to the upper one ({F} N lifted it): the balance shows its weight less.", { F }) : t("The pull ({F} N) has lifted the block off the pan: the balance shows all that stood on it less.", { F }))
      : m.state === 2 ? t("Overload: the push and the load are over 2000 g.") : "";
    tell(say); Object.assign(L, { note: say, gap: m.gap, up, shown: m.shown });
  }
  function drawCoilMagnet(frame) {
    const B = H.bench, m = frame.meas, up = m.state === 1;
    layout([H.mode, B.setup, B.coil, B.pole, phone, on.force, up].join(), () => coilMagnetLayout(B, { phone, force: on.force, up }));
    sch.setState({ i: { L: m.amp, GS: m.amp }, bodies: { B: { m_g: m.shown }, M: { d: [0, up ? B.z : 0] }, ...(on.force && !up ? { F: { v: [0, m.force] } } : {}) } });
    const say = up ? t("The magnet has jumped into the coil ({F} N lifted it): the balance shows its weight less.", { F: fmt(B.lift[frame.k], ".3g") }) : "";
    tell(say); Object.assign(L, { note: say, I: m.amp, up, shown: m.shown });
  }

  // --- a frame ----------------------------------------------------------------------------------------------------------
  function render(frame, blobs) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2), W = cv.clientWidth, Hc = cv.clientHeight;
    const g = W && Hc ? cv.getContext("2d") : null;
    if (g) {
      if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(Hc * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(Hc * dpr); }
      fresh2d(g, dpr); g.fillStyle = css("--canvas") || "#fff"; g.fillRect(0, 0, W, Hc);
    }
    for (const k of Object.keys(L)) delete L[k];
    if (!H || !frame) { cv.__layout = {}; return; }
    const m = H.mode;
    if (m === "balance") drawBalance(frame);
    else if (m === "coil_magnet") drawCoilMagnet(frame);
    else if (m === "core" || m === "lets_go") drawCore(g, frame);
    else if (!g) { cv.__layout = {}; return; }
    else if (m === "needle" || m === "oersted") drawNeedle(g, frame);
    else if (m === "coil" || m === "coil_lab") drawCoil(g, frame);
    else drawCard(g, frame);
    cv.__layout = { ...L, mode: H.mode, labels: L.labels || [], phone, w: W, h: Hc };
  }

  return {
    center,
    quantSafe: QUANT_SAFE,
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),  // i18n-msgids: "the fields' arrows" "compasses" "filings" "field lines" "the force's arrow" "the graph"
    setOverlay(id, v) { on[id] = !!v; if (id === "graph") arrange(); if (ctx.requestRender) ctx.requestRender(); },
    setAxis(a) { axis = a; },  // the player draws right after it: asking for another drawing would double the work
    reset() { H = null; msgs = []; axis = null; last = null; },
    onHeader(h, blobs) { H = { ...h, blobs }; msgs = []; axis = null; if (!moved) at = null; arrange(); },
    onMessage(meta, b) { if (["data"].includes(meta.type)) msgs.push({ ...meta, ...b }); },
    snapshot() { return { n: msgs.length }; },
    restore(s) { msgs.length = s.n; },
    render(frame, _t, blobs) { if (frame) last = [frame, blobs]; if (last) render(...last); },
  };
}
