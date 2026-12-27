// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S30's view (AB3 design lfphys/sources/explore_AB3_2026-12-25_design.md Part C §4, §8; step W30). Drawing only: every pose,
// current, force and reading is the run's (state.bodies and the numbers of the header's bench); no force is computed here.
//  - «force»: the balance, the yoke with its magnets in section and the wire seen along itself (the shared schematic's bodies
//    of step F-S6), the solved field's lines over them; beside it the wire seen from the side with the force on each stretch
//    (I·B of the run's profile) over the chart of B along it; for the short loop the view from above and the force's share
//    against sin of the angle.
//  - «coil», «start»: the armature between the poles and its commutator at the shaft's near end (signs ["−", "+"]: with
//    I > 0 the current enters by the brush opposite brush 0), the torque against the angle, or the turns against the time.
//  - «hoist»: the circuit, the drum and the weight to scale, the drum again ten times larger; the current against the time
//    with the ammeter's displays, the efficiency against the weight with the sheet's open band.
//  - «beam»: the bulb between the coils seen along their axis, the computed path; its glow is drawn evenly.
//  - «wires»: both wires seen along themselves with the field's lines, and from the side; the force against the distance.
//  - «swing»: the wire on its strands between the pole pieces.
// The section is seen along +y (into the screen) with x to the right and z up: a positive current goes into the screen.
import { fmt, t } from "/static/js/i18n.js";
import { css, el, fresh2d } from "/static/js/ui.js";
import { compose, createSchematic } from "/static/js/schematic.js";

// nothing of these worlds is quantised beyond the rounding of worlds.py
export const QUANT_SAFE = {};
export const OVERLAYS = [
  { id: "lines", label: "the field's lines", default: true },
  { id: "uniform", label: "the same coil in a uniform field", default: true },
  { id: "positive", label: "the path of a positive charge", default: false },
  { id: "displays", label: "the ammeter's displays", default: true },
  { id: "band", label: "what the motor's sheet leaves open", default: true },
];

const NARROW = 1000;                                       // px: under it the phone's layout (player's own limit)
const WATCH_BAND = 140;                                    // px under the view in Watch on a wide screen: the caption's place
// px on a phone: [the main drawing, the second one] of a bench, in Watch the main one alone
const PHONE = { force: [214, 200], loop: [204, 124], coil: [212, 156], start: [212, 156], hoist: [228, 118], beam: [0, 330], wires: [214, 176], swing: [250, 0] };
let STYLE = false;
function addStyle() {
  if (STYLE) return;
  STYLE = true;
  document.head.append(el("style", {}, `
.s30-c, .dm-stage > div.s30-c { flex: 1; min-height: 0; display: flex; flex-direction: row; gap: 8px; }
.s30-c > div { display: flex; flex-direction: column; min-width: 0; min-height: 0; }
.s30-c .canvas-wrap { position: relative; }
.s30-over { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; background: transparent !important; }
.s30-own { flex: 1; min-height: 0; }
@media (max-width: 999px) {
  .dm-stage:has(> .s30-c) { aspect-ratio: auto; max-height: none; }
  .s30-c, .dm-stage > div.s30-c { flex: none; min-height: 0; flex-direction: column; gap: 4px; }
  .dm-stage:has(> .s30-c) > .dm-readouts { position: static; border: 0; border-top: 1px solid var(--line); border-radius: 0;
    margin: 0; opacity: 1; font-size: 12.5px; line-height: 1.25; padding: 3px 10px; gap: 1px 8px; }
}`));
}

const TAU = 2 * Math.PI, DEG = Math.PI / 180;
// KERN EMB 600-2: the pan and the housing (engine/kit.py BALANCE; the housing's height as drawn, not read from the maker)
const BAL = { kind: "balance", width_m: 0.17, height_m: 0.045, housing_m: 0.034, pan_d_m: 0.105, max_g: 600, division_g: 0.01 };

// --- the layouts ---------------------------------------------------------------------------------------------------------
const yokeBody = (Y) => ({ id: "Y", kind: "solid", material: "iron", u_m: { width: Y.inner + 2 * Y.wall, height: Y.height, wall: Y.wall, base: Y.wall } });
// a slab magnet of the bench in section: its thickness along the field, its height, its length along the line of sight
const slabOf = (b) => ({ kind: "magnet", length_m: b.thick, width_m: b.up, depth_m: b.along, ...(b.magnets > 1 ? { stack: b.magnets } : {}) });
// the magnets' upper edge stands level with the walls' (engine/tables.py): their middle over the yoke's floor
const middle = (b) => b.yoke.height - b.yoke.wall - b.up / 2;
function magnets(b) {
  const x = (b.magnets * b.thick) / 2, slab = (q) => ({ ...slabOf(q), ...(q.conductor === "loop" && (!q.angle || q.i < 0) ? { letters: "below" } : {}) });  // (above the gap stand the legs of a loop along the field, or F)
  return [{ id: "Ml", ...slab(b), at: { part: "Y", anchor: "wallL", offset_m: [x, -b.up / 2] } },
          { id: "Mr", ...slab(b), at: { part: "Y", anchor: "wallR", offset_m: [-x, -b.up / 2] } }];
}
export function forceLayout(b, o = {}) {  // o.few: a small drawing, or a short arrow: the number beside F′ alone, that beside F would lie on the poles' letters
  const F = b.F_max, loop = b.conductor === "loop", s = loop ? 520 : 190;
  const bow = b.conductor === "thin" ? 0.008 : 0;
  const wire = loop
    ? { id: "Lp", kind: "loop", view: "front", width_m: b.side, height_m: 0.058, d_m: 0.0015, at: { part: "Y", anchor: "floor", offset_m: [0, middle(b)] }, travel_rad: [0, Math.PI / 2] }
    : { id: "W", kind: "conductor", view: "section", into: 1, d_m: b.d, ...(o.phone ? { values: false } : {}), at: { part: "Y", anchor: "floor", offset_m: [0, middle(b) + b.z] }, ...(bow ? { travel_m: [[0, -bow], [0, bow]] } : {}) };
  const Fv = loop ? 0.0045 : F;
  return {
    points: { tb: [0, 0] }, wires: [], slots: {}, scale: { m: 100, F: s }, margin: o.phone ? 1.25 : 1.1,
    parts: [{ id: "B", ...BAL, at: "tb" }, { ...yokeBody(b.yoke), on: { part: "B", anchor: "pan" } }, ...magnets(b), wire,
            { id: "Fw", kind: "vector", quantity: "F", at: { part: loop ? "Lp" : "W", anchor: "centre" }, label: "F", ...(loop ? { side: -1, values: false } : o.few ? { values: false } : {}), travel_v: [[0, -Fv], [0, Fv]] },
            { id: "Fm", kind: "vector", quantity: "F", at: { part: "Y", anchor: "right", offset_m: [0.013, 0.016] }, label: "F′", side: 1, travel_v: [[0, -Fv], [0, Fv]] }],
  };
}
export function aboveLayout(b, o = {}) {  // the loop from above: the viewer of the section stands at the lower edge
  const x = b.gap / 2 + (b.magnets * b.thick) / 2;
  const face = { kind: "magnet", length_m: b.thick, width_m: b.along, depth_m: b.up, ...(b.magnets > 1 ? { stack: b.magnets } : {}) };
  return {
    points: { o: [0, 0], f: [0, 3.1] }, wires: [], slots: {}, scale: { m: 100, B: 50 }, margin: o.phone ? 0.7 : 1.1,
    parts: [{ id: "Ml", ...face, at: { part: "La", anchor: "centre", offset_m: [-x, 0] } }, { id: "Mr", ...face, at: { part: "La", anchor: "centre", offset_m: [x, 0] } },
            { id: "La", kind: "loop", width_m: b.side, d_m: 0.0015, at: "o", travel_rad: [0, Math.PI / 2], ...(o.phone ? { values: false } : {}) },
            { id: "Bv", kind: "vector", quantity: "B", at: "f", label: "B", values: false, travel_v: [[0, 0], [0.03, 0]] }],
  };
}
export function coilLayout(b, o = {}) {
  const F = b.F_max, com = b.brush !== null && b.brush !== undefined, side = o.side;
  const parts = [{ ...yokeBody(b.yoke), at: "b" }, ...magnets(b),
    { id: "Ar", kind: "armature", at: { part: "Y", anchor: "floor", offset_m: [0, middle(b)] }, width_m: b.width, thick_m: b.block, side_r_m: b.side_r,
      side_m: [0.003, b.layers], shaft_r_m: 0.002, travel_rad: [0, TAU] },
    { id: "F0", kind: "vector", quantity: "F", at: { part: "Ar", anchor: "side0" }, label: "F", values: false, travel_v: [[-F / 3, -F], [F / 3, F]] },
    { id: "F1", kind: "vector", quantity: "F", at: { part: "Ar", anchor: "side1" }, label: "F", values: false, travel_v: [[-F / 3, -F], [F / 3, F]] }];
  // at the end of the shaft nearer to the viewer: with I > 0 the current enters by brush 1 (RULES «AB3's bodies»)
  if (com) parts.push({ id: "Cm", kind: "commutator", at: "c2", radius_m: 0.012, ring_m: 0.003, dead_deg: b.dead, brush_deg: b.brush, brush_m: [0.012, 0.005], signs: ["−", "+"], label: "" });
  return { points: { b: [0, 0], ...(com ? { c2: side ? [8.6, -3.4] : [0, 5.2] } : {}) }, wires: [], slots: {}, scale: { m: 100, F: 50 }, margin: o.phone ? 0.8 : 1.2, parts };
}
const DISC = { 10: { t_m: 0.004, d_m: 0.025 }, 50: { t_m: 0.010, d_m: 0.03 } };  // the slotted weights as drawn (the masses are the run's)
export function hoistLayout(b, o = {}) {
  // on a wide screen the circuit stands under the table, on a phone beside it
  const s = 15, h = b.height, r = b.radius, rod = 0.052, x = o.phone ? 6 : 0, [cx, cy] = o.phone ? [-9.2, -2.2] : [-3.4, 8.4];
  const discs = b.discs.map((m) => ({ mass_g: m, ...DISC[m] }));
  return {
    points: { a: [cx, cy], b: [cx, cy - 5.2], c: [cx + 3.8, cy - 5.2], d: [cx + 3.8, cy], e: [cx + 3.8, cy - 2.6], f: [cx + 6.8, cy], g: [cx + 6.8, cy - 2.6],
              ax: [x, -(h + rod + 0.09) * s], tb: [x, 0], m0: [x - r * s, -rod * s], di: o.phone ? [-5.6, -(h - 0.05) * s] : [x + 4.2, -(h - 0.05) * s] },
    wires: [{ path: ["a", "d"] }, { path: ["b", "c"] }, { path: ["d", "f"] }, { path: ["e", "g"] }], slots: {}, scale: { m: s, I: 2 }, margin: o.phone ? 0.9 : 1.2,
    parts: [{ id: "GS", kind: "dc_source", from: "a", to: "b", label: "GS", value: `${fmt(b.V, "d")} ${t("V")}`, side: 1, arrow: false },
            { id: "M", kind: "motor", from: "d", to: "e", label: "M", side: 1, ...(o.phone ? { arrow: false } : {}) },
            // the meters without their maker's name, which beside a reading looks like one («87V»): it stands once, in words()
            { id: "AM", kind: "ammeter", from: "e", to: "c", label: "", side: o.phone ? -1 : 1, arrow: false },
            { id: "VM", kind: "voltmeter", from: "f", to: "g", label: "", side: -1, arrow: false },
            { id: "Tb", kind: "solid", material: "wood", size_m: [0.26, 0.018], at: "tb", angle: 180, label: "" },
            { id: "D", kind: "pulley", at: "ax", radius_m: r, mount: "ax", label: "" },
            // the drum once more, ten times larger: 7 mm beside a lift of 0.80 m are three pixels (its name: words())
            { id: "Di", kind: "pulley", at: "di", radius_m: 10 * r, mount: "di", label: "" },
            { id: "W", kind: "masses", at: "m0", hanger_g: b.hanger, discs, disc_d_m: 0.025, disc_t_m: 0.004, rod_m: rod, travel_m: [[0, 0], [0, h]], ...(o.phone ? { side: -1 } : {}) },
            { id: "R", kind: "rope", path: [{ part: "W", anchor: "top" }, { pulley: "D", turn: "cw", wound: true }] },
            { id: "h", kind: "dimension", from: "tb", to: { part: "W", anchor: "bottom" }, along: "y", offset_m: o.phone ? -0.15 : 0.16, label: "h", unit: "cm" }],
  };
}
export function wiresLayout(b, o = {}) {
  const m = 400, F = b.F_max, x = 0.7 * b.view * m, side = { quantity: "F", kind: "vector", values: false, travel_v: [[0, -F], [0, F]] };
  return {
    points: { lo: [0, 0], hi: [0, -b.r * m], cl: [-x, 0], cr: [x, 0] }, wires: [], slots: {}, scale: { m, F: 700 }, margin: o.phone ? 1 : 1.4,
    parts: [{ id: "A", kind: "conductor", view: "section", into: 1, at: "hi", d_m: b.d, label: "1", side: -1, values: false }, { id: "Bw", kind: "conductor", view: "section", into: 1, at: "lo", d_m: b.d, label: "2", side: -1, values: false },
            // each force beside its own wire, from the height of its centre: over one another they would run through both wires
            { id: "FA", ...side, at: { part: "A", anchor: "centre", offset_m: [0.0022, 0] }, label: "F₁" },
            { id: "FB", ...side, at: { part: "Bw", anchor: "centre", offset_m: [0.0044, 0] }, label: "F₂" },
            { id: "r", kind: "dimension", from: { part: "Bw", anchor: "centre" }, to: { part: "A", anchor: "centre" }, along: "y", offset_m: -0.0095, label: "r", unit: "mm" }],
  };
}
export function wiresSide(b, o = {}) {
  const m = 40;
  return {
    points: { lo: [0, 0], hi: [0, -b.r * m] }, wires: [], slots: {}, scale: { m, F: 260 }, margin: o.phone ? 0.8 : 1.4,
    parts: [{ id: "As", kind: "conductor", at: "hi", length_m: b.L, d_m: b.d, label: "1", clamps: true, side: -1 }, { id: "Bs", kind: "conductor", at: "lo", length_m: b.L, d_m: b.d, label: "2", clamps: true, side: 1 }],
  };
}
export function swingLayout(b, o = {}) {
  // the solved magnet (engine/tables.py swing_magnet): its iron from the back, base + iron behind the wire's axis, to half the arms'
  // width before it; an iron bolt from each arm to its NdFeB disc
  const k = 60, y = b.s * k, [w, h] = b.pole, g = b.gap / 2, [nd, nl] = b.ndfeb, disc = g + h + nl;
  return {
    points: { p: [0, 0], c: [0, y], up: [0, y - g * k], lo: [0, y + g * k], back: [-(b.base + b.iron) * k, y], u1: [0, y - disc * k], u2: [0, y + disc * k] }, wires: [], slots: {}, scale: { m: k, F: 300 }, margin: o.phone ? 0.8 : 1.2,
    parts: [{ id: "Yk", kind: "solid", material: "iron", u_m: { width: b.inner + 2 * b.iron, height: b.base + b.iron + b.wide / 2, wall: b.iron, base: b.iron }, at: "back", angle: -90, side: -1, label: "" },
            { id: "B1", kind: "solid", material: "iron", size_m: [nd, b.inner / 2 - disc], at: "u1", label: "" }, { id: "B2", kind: "solid", material: "iron", size_m: [nd, b.inner / 2 - disc], at: "u2", angle: 180, label: "" },
            { id: "P1", kind: "solid", material: "iron", size_m: [w, h], at: "up" }, { id: "P2", kind: "solid", material: "iron", size_m: [w, h], at: "lo", angle: 180 },
            { id: "N1", kind: "magnet", length_m: nl, diameter_m: nd, axis: 90, north: 1, at: { part: "P1", anchor: "top", offset_m: [0, nl / 2] } },
            { id: "N2", kind: "magnet", length_m: nl, diameter_m: nd, axis: 90, north: 1, at: { part: "P2", anchor: "top", offset_m: [0, -nl / 2] } },
            { id: "W", kind: "conductor", view: "section", into: 1, d_m: 0.002, pivot: "p", strand_m: b.s, side: -1, values: false, layer: 4, travel_rad: [-0.13, 0.13] },
            { id: "F", kind: "vector", quantity: "F", at: { part: "W", anchor: "centre" }, label: "F", ...(o.phone ? { values: false } : {}), travel_v: [[-b.F_max * 0.7, 0], [b.F_max * 0.7, 0]] },
            { id: "x", kind: "dimension", from: "c", to: { part: "W", anchor: "centre" }, along: "x", offset_m: -0.085, label: "x", unit: "mm" }],
  };
}

export function createView(ctx) {
  addStyle();
  const A = createSchematic({ title: t("The bench") }), S = createSchematic({ title: t("The same from another side") });
  for (const q of [A, S]) { q.el.style.minWidth = "0"; q.el.style.minHeight = "0"; }
  const over = el("canvas", { class: "s30-over", "aria-hidden": "true" });
  A.canvas.parentElement.append(over);
  const own = el("canvas", { class: "s30-canvas", role: "img", "aria-label": t("Chart") }), wrap = el("div", { class: "canvas-wrap s30-own" }, own);
  const left = el("div", { class: "s30-left" }, A.el), right = el("div", { class: "s30-right" }, S.el, wrap);
  const center = el("div", { class: "s30-c" }, left, right);
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  let H = null, kind = null, phone = false, shown = null, L = {};
  const lab = () => ctx.screen === "lab", watch = () => ctx.screen === "watch";
  const ink = () => css("--ink") || "#1d2127", muted = () => css("--muted") || "#69707a", paper = () => css("--canvas") || "#fff";
  const accent = () => css("--accent") || "#1c6dd0", warm = () => css("--warn") || "#e67700", good = () => css("--ok") || "#2b8a3e", bad = () => css("--bad") || "#c92a2a";
  const loop = () => kind === "force" && H.bench.conductor === "loop";
  // what stands on the right: "side" the second schematic, "own" the canvas
  function parts() {
    if (!H) return { a: false, s: false, c: false };
    const few = watch() || lab();
    return { a: kind !== "beam", s: loop() || (kind === "wires" && (!phone || lab())), c: kind === "beam" || (kind === "force" && !loop()) || (!few && kind !== "swing") || (kind === "hoist" && !watch()) };
  }

  function apply() {
    const p = parts(), both = p.a && (p.s || p.c);
    // what a screen has not is not in the page: a schematic hidden but there is taken for one that draws nothing
    right.replaceChildren(...(p.s ? [S.el] : []), ...(p.c ? [wrap] : []));
    center.replaceChildren(...(p.a ? [left] : []), ...(p.s || p.c ? [right] : []));
    center.style.paddingBottom = watch() && !phone ? `${WATCH_BAND}px` : "";
    if (phone) {
      const [a, c] = PHONE[loop() ? "loop" : kind] || [240, 0], low = p.s || p.c ? c : 0;
      const top = both ? a : p.a ? Math.max(a, 240) : 0, bottom = p.s && p.c ? low + (loop() ? 116 : 62) : low;
      center.style.height = `${top + bottom + (both ? 4 : 0)}px`;
      left.style.flex = `0 0 ${top}px`; right.style.flex = `0 0 ${bottom}px`;
      S.el.style.flex = p.c ? `0 0 ${bottom - low}px` : "1 1 auto";
    } else {
      center.style.height = "";
      left.style.flex = both ? "1 1 54%" : "1 1 100%"; right.style.flex = both ? "1 1 46%" : "1 1 100%";
      S.el.style.flex = p.c ? (kind === "wires" ? "0 0 26%" : "0 0 42%") : "1 1 auto";
    }
  }
  function layOut() {
    if (!H) return;
    const b = H.bench, o = { phone, side: phone || watch() || lab(), few: phone || lab() || !ctx.screen || (b.magnets === 2 && Math.abs(b.i) < 6) }, net = (H.circuit || {}).netlist || null;
    A.setState({}); S.setState({});
    const main = { force: forceLayout, coil: coilLayout, start: coilLayout, hoist: hoistLayout, wires: wiresLayout, swing: swingLayout }[kind];
    if (main) A.setLayout(compose(main(b, o), {}), net);
    if (loop()) S.setLayout(compose(aboveLayout(b, o), {}), null);
    else if (kind === "wires") S.setLayout(compose(wiresSide(b, o), {}), null);
  }
  new ResizeObserver(() => {
    const ph = matchMedia(`(max-width: ${NARROW - 1}px)`).matches;
    if (ph !== phone) { phone = ph; apply(); layOut(); }
    if (shown) draw(shown);
  }).observe(center);
  phone = matchMedia(`(max-width: ${NARROW - 1}px)`).matches;

  // --- text and lines on a canvas -------------------------------------------------------------------------------------------
  function begin(cv) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2), W = cv.clientWidth, h = cv.clientHeight;
    if (!W || !h) return null;
    if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(h * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(h * dpr); }
    const g = fresh2d(cv.getContext("2d"), dpr);
    g.clearRect(0, 0, W, h);
    return [g, W, h];
  }
  // a label kept inside the box [x0, y0, w, h]; ax: 0 from x to the right, 0.5 centred on x, 1 to the left of x
  function put(g, text, x, y, box, { size = 11, back = false, ax = 0, bold = false } = {}) {
    g.font = `${bold ? "bold " : ""}${size}px system-ui, sans-serif`;
    const w = g.measureText(text).width;
    const X = Math.max(box[0] + 2, Math.min(box[0] + box[2] - w - 2, x - ax * w)), Y = Math.max(box[1] + size + 1, Math.min(box[1] + box[3] - 3, y));
    if (back) { const f = g.fillStyle; g.globalAlpha = 0.82; g.fillStyle = paper(); g.fillRect(X - 2, Y - size, w + 4, size + 4); g.globalAlpha = 1; g.fillStyle = f; }
    g.fillText(text, X, Y);
    (L.labels = L.labels || []).push({ x: X, y: Y - size, w, h: size + 3, size, text, over: g.canvas === over });
    return w;
  }
  // a sentence in lines no wider than w px
  function fold(g, text, w, size = 11) {
    const out = []; let q = ""; g.font = `${size}px system-ui, sans-serif`;
    for (const k of text.split(" ")) { const n = q ? `${q} ${k}` : k; if (q && g.measureText(n).width > w) { out.push(q); q = k; } else q = n; }
    return [...out, q];
  }
  function line(g, a, b, dash = null) { g.setLineDash(dash || []); g.beginPath(); g.moveTo(...a); g.lineTo(...b); g.stroke(); g.setLineDash([]); }
  function arrow(g, a, b, head = 6) {
    const d = [b[0] - a[0], b[1] - a[1]], n = Math.hypot(...d);
    if (n < 1) return;
    const u = [d[0] / n, d[1] / n], h = Math.min(head, 0.6 * n), e = [b[0] - u[0] * h * 0.8, b[1] - u[1] * h * 0.8];
    line(g, a, e);
    g.beginPath(); g.moveTo(...b); g.lineTo(b[0] - u[0] * h - 0.45 * u[1] * h, b[1] - u[1] * h + 0.45 * u[0] * h); g.lineTo(b[0] - u[0] * h + 0.45 * u[1] * h, b[1] - u[1] * h - 0.45 * u[0] * h); g.closePath(); g.fill();
  }
  const ticksOf = (lo, hi, n) => {  // n: about so many; at least two
    const raw = (hi - lo) / n, p = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].map((q) => q * p).find((q) => q >= raw * 0.999), out = [];
    for (let v = Math.ceil(lo / step - 1e-9) * step; v <= hi + 1e-9 * step; v += step) out.push(Math.abs(v) < 1e-12 ? 0 : v);
    if (out.length < 2 && n < 12) return ticksOf(lo, hi, n + 1);
    return { out, f: step >= 1 && Number.isInteger(step) ? "d" : step >= 0.1 - 1e-9 && Math.abs(step * 10 - Math.round(step * 10)) < 1e-9 ? ".1f" : ".2f" };
  };
  function plot(g, box, o) {
    const [x0, y0, w, h] = box, lft = x0 + 40, r = x0 + w - 12, top = y0 + (o.top || 22), bot = y0 + h - 32;
    const X = (v) => lft + ((v - o.x[0]) / (o.x[1] - o.x[0])) * (r - lft), Y = (v) => bot - ((v - o.y[0]) / (o.y[1] - o.y[0])) * (bot - top);
    const xt = o.xt ? { out: o.xt, f: "d" } : ticksOf(...o.x, Math.max(2, Math.floor((r - lft) / 70))), yt = ticksOf(...o.y, Math.max(2, Math.min(9, Math.floor((bot - top) / 28))));
    g.lineWidth = 1; g.strokeStyle = css("--line") || "#ddd"; g.fillStyle = muted(); g.font = "10px system-ui, sans-serif";
    for (const v of yt.out) { line(g, [lft, Y(v)], [r, Y(v)]); const s = fmt(v, yt.f); put(g, s, lft - 5, Y(v) + 3.5, box, { size: 10, ax: 1 }); }
    for (const v of xt.out) { line(g, [X(v), bot], [X(v), bot + 4]); put(g, fmt(v, xt.f), X(v), bot + 14, box, { size: 10, ax: 0.5 }); }
    put(g, o.yl, x0 + 4, y0 + 13, box); put(g, o.xl, r, bot + 27, box, { ax: 1 });
    if (o.y[0] < 0) { g.strokeStyle = muted(); line(g, [lft, Y(0)], [r, Y(0)]); }
    return { X, Y, box: [lft, top, r - lft, bot - top],
      curve(xs, ys, colour, width = 1.8, dash = null) {
        g.save(); g.beginPath(); g.rect(lft - 1, top - 1, r - lft + 2, bot - top + 2); g.clip();
        g.strokeStyle = colour; g.lineWidth = width; g.setLineDash(dash || []); g.lineJoin = "round"; g.beginPath();
        xs.forEach((x, i) => (i ? g.lineTo(X(x), Y(ys[i])) : g.moveTo(X(x), Y(ys[i]))));
        g.stroke(); g.restore();
      },
      dot(x, y, colour, R = 4.5) { g.fillStyle = colour; g.beginPath(); g.arc(X(x), Y(y), R, 0, TAU); g.fill(); return [X(x), Y(y)]; },
      cursor(x) { g.strokeStyle = muted(); g.lineWidth = 1; line(g, [X(x), top], [X(x), bot], [3, 3]); } };
  }
  const near = (xs, ys, x) => {  // a drawn curve's own value at x, between its points
    let k = xs.findIndex((v) => v >= x);
    if (k < 0) return ys[ys.length - 1];
    if (k === 0) return ys[0];
    return ys[k - 1] + ((ys[k] - ys[k - 1]) * (x - xs[k - 1])) / (xs[k] - xs[k - 1]);
  };

  // --- the field's lines over the main drawing --------------------------------------------------------------------------------
  function drawLines() {
    const q = begin(over);
    if (!q) return;
    const [g] = q, info = A.info(), b = H.bench;
    words(g, q[1], q[2], info);
    L.lines = 0;
    if (!on.lines || !b.lines || !info || !info.bodies) return;
    const m = 1e-3 * info.pxPerM, G = info.bodies;
    let O, mirror = true, inside = () => false, axis = 0;
    if (kind === "wires") { if (!G.Bw) return; O = G.Bw.anchors.centre; mirror = false; }
    else if (kind === "swing") { if (!G.P1) return; O = [G.P1.anchors.base[0], (G.P1.anchors.base[1] + G.P2.anchors.base[1]) / 2]; axis = 1; inside = (z) => Math.abs(z) < 500 * b.pole[0]; }
    else { if (!G.Y) return; O = [G.Y.anchors.floor[0], G.Y.anchors.floor[1] - middle(b) * info.pxPerM]; inside = (z) => Math.abs(z) < 500 * b.up; }
    g.save();
    if (kind === "force") { const w = 0.5e3 * (b.yoke.inner + 2 * b.yoke.wall) + 9; g.beginPath(); g.rect(O[0] - w * m, 0, 2 * w * m, q[2]); g.clip(); }
    g.strokeStyle = g.fillStyle = accent(); g.lineJoin = "round"; L.heads = [];
    // (the swing's magnet lies on its back: the field map's x is up in the drawing, its z to the right)
    const P = axis ? (x, z) => [O[0] + z * m, O[1] - x * m] : (x, z) => [O[0] + x * m, O[1] - z * m];
    for (const s of mirror ? [1, -1] : [1]) {
      for (const p of b.lines) {
        g.globalAlpha = 0.5; g.lineWidth = 1; g.beginPath();
        p.forEach(([x, z], i) => { const v = P(s * x, z); if (i) g.lineTo(...v); else g.moveTo(...v); });
        g.stroke(); L.lines++;
        g.globalAlpha = 0.85;
        if (mirror) {  // in the gap the field goes from the left magnet to the right one (or up between the pole pieces)
          if (s > 0 && inside(p[0][1])) { const v = P(0.6, p[0][1]), w = P(-3, p[0][1]); g.lineWidth = 1; arrow(g, w, v, 7); L.heads.push([w, v]); }
        } else if (p.length > 6) { const i = p.reduce((j, c, n, a) => (n && c[1] - c[0] > a[j][1] - a[j][0] ? n : j), 1), v = P(...p[i]), w = P(...p[i - 1]); head(g, w, v); L.heads.push([w, v]); }
      }
    }
    g.restore();
  }
  // the words beside the main drawing: how the directions go, and which end of the shaft the commutator is at
  function words(g, W, h, info) {
    g.globalAlpha = 1; g.fillStyle = muted();
    const b = H.bench, m = shown ? shown[0].meas : {}, box = [0, 0, W, h], big = { size: phone ? 11 : 13 }, D = kind === "hoist" && info && info.bodies ? info.bodies.Di : null;
    if (D) {  // its thread hangs at the left edge, as the thin one does: turning clockwise it winds it up
      put(g, t("the drum, 10 times larger"), D.C[0], D.C[1] + D.r + 14, box, { size: phone ? 9.5 : 10.5, ax: 0.5 });
      g.strokeStyle = ink(); g.lineWidth = 1.5; L.thread = [[D.C[0] - D.r, D.C[1]], [D.C[0] - D.r, D.C[1] + 0.95 * D.r]]; line(g, ...L.thread);
    }
    if (kind === "swing") put(g, `${fmt(Math.abs(m.I), Math.abs(m.I) < 0.05 || Math.abs(m.I) > 0.95 ? "d" : ".1f")} ${t("A")}${Math.abs(m.I) < 0.05 ? "" : `, ${m.I > 0 ? t("away from you") : t("towards you")}`}`, 8, phone ? 14 : 20, box, big);
    if (kind === "wires") put(g, `F₁ = F₂ = ${fmt(Math.abs(m.F), ".2f")} ${t("mN")}`, 8, phone ? 14 : 20, box, { ...big, back: true });
    if ((kind === "coil" || kind === "start") && b.brush !== null) put(g, t("The commutator is drawn at the end of the shaft nearer to you."), 6, 14, box, { size: phone ? 9.5 : 10.5 });
    if (watch()) return;
    if (kind === "hoist") put(g, t("both meters: Fluke 87V; GS: the supply"), 6, 14, box, { size: phone ? 9.5 : 10.5 });
    if (kind === "force" && !phone) {  // in two lines where the drawing is narrow (the full player)
      const s = t("left hand: the field into the palm, the fingers along the current, the thumb shows the force"); g.font = "10.5px system-ui, sans-serif";
      const k = g.measureText(s).width > W - 10 ? s.lastIndexOf(", ", 0.75 * s.length) : -1;
      (k > 0 ? [s.slice(0, k + 1), s.slice(k + 2)] : [s]).forEach((q, i) => put(g, q, 6, 14 + 13 * i, box, { size: 10.5 }));
    }
  }
  function head(g, a, b, h = 7) {
    const d = [b[0] - a[0], b[1] - a[1]], n = Math.hypot(...d) || 1, u = [d[0] / n, d[1] / n];
    g.beginPath(); g.moveTo(...b); g.lineTo(b[0] - u[0] * h - 0.4 * u[1] * h, b[1] - u[1] * h + 0.4 * u[0] * h); g.lineTo(b[0] - u[0] * h + 0.4 * u[1] * h, b[1] - u[1] * h - 0.4 * u[0] * h); g.closePath(); g.fill();
  }

  // --- the canvases on the right ----------------------------------------------------------------------------------------------
  // the wire from the side: seen from the right-hand magnet, so its far end in the section is on the right here and the
  // field comes towards the viewer
  function drawAlong(g, box, frame) {
    const b = H.bench, p = b.profile, [x0, y0, w, h] = box, chart = !lab(), top = chart ? Math.max(62, h * 0.42) : h;
    const mid = phone ? 0.62 : 0.52, mm = Math.min((w - 70) / 200, ((1 - mid) * top) / (chart ? 20 : 25)), X = (y) => x0 + w / 2 + 11 + y * mm, wy = y0 + top * mid, Z = (z) => wy - z * mm;
    const along = 1e3 * b.along, up = 1e3 * b.up, z0 = 1e3 * b.z;
    g.fillStyle = css("--line") || "#ddd"; g.globalAlpha = 0.7;
    g.fillRect(X(-along / 2), Z(up / 2 - z0), along * mm, up * mm); g.globalAlpha = 1;
    g.strokeStyle = muted(); g.strokeRect(X(-along / 2), Z(up / 2 - z0), along * mm, up * mm);
    L.magnet = [X(-along / 2), Z(up / 2 - z0), along * mm, up * mm];
    // the clamps and the wire with its computed bow
    g.fillStyle = muted(); for (const y of [-100, 100]) g.fillRect(X(y) - 4, wy - 9, 8, 18);
    g.strokeStyle = "#b5651d"; g.lineWidth = b.conductor === "thin" ? 1.6 : Math.max(2.4, b.d * 1e3 * mm);
    const bow = b.bow ? b.bow.x.map((x, i) => [X(1e3 * x), Z(1e3 * b.bow.w[i])]) : [[X(-100), wy], [X(100), wy]];
    g.beginPath(); bow.forEach((q, i) => (i ? g.lineTo(...q) : g.moveTo(...q))); g.stroke(); L.bow = bow;
    // the force on each stretch, I·B: up where the current comes out of the screen of the section
    const says = phone ? [] : fold(g, t("its left end is the near one; the arrows: the force on each stretch"), w - 12, 10.5);
    const f = p.B.map((B) => -b.i * B * 1e-3), f0 = 6 * 0.0634, room = Math.min(0.4 * top, 46, wy - y0 - 20 - 14 * says.length);
    g.strokeStyle = g.fillStyle = bad(); g.lineWidth = 1.4; L.force = [];
    for (let y = -64; y <= 64; y += 8) {
      const v = near(p.y, f, y);
      if (Math.abs(v) < 0.02 * f0) continue;
      const base = b.bow ? near(b.bow.x.map((x) => 1e3 * x), b.bow.w, y) * 1e3 : 0, a = [X(y), Z(base) - Math.sign(v) * 3], q = [X(y), a[1] - (v / f0) * room];
      arrow(g, a, q, 5); L.force.push([a, q]);
    }
    { // their scale, as every other arrow of the page has one (N/m; 0.1 N/m is 1 mN on a centimetre)
      const q = 2, len = (0.1 * q / f0) * room, x = x0 + w - (phone ? 3 : 8), y = y0 + top - 7;  // (on a phone close to the edge: clear of the magnet)
      arrow(g, [x - len, y - 3], [x, y - 3], 5); L.perCm = { px: len, mN: q };
      put(g, t("{f} mN on a centimetre of wire", { f: q }), x - len - (phone ? 4 : 6), y, box, { size: phone ? 9.5 : 10, ax: 1 });
    }
    // the current's direction and the field's
    g.strokeStyle = g.fillStyle = ink(); g.lineWidth = 1.5;
    if (b.i) { const s = Math.sign(b.i), xa = X(-88), xb = X(-70), y = wy + 13; arrow(g, s > 0 ? [xa, y] : [xb, y], s > 0 ? [xb, y] : [xa, y], 7); L.current = s; put(g, "I", X(-79), y + 14, box, { size: 12, ax: 0.5, bold: true }); }
    g.fillStyle = muted();
    put(g, t("the wire from the side: the field ⊙ comes towards you"), x0 + 4, y0 + 12, box, { size: 10.5 });
    says.forEach((s, i) => put(g, s, x0 + 4, y0 + 26 + 14 * i, box, { size: 10.5 }));
    if (b.bow && b.i) { const k = b.bow.w.reduce((m, v, i, a) => (Math.abs(v) > Math.abs(a[m]) ? i : m), 0); g.fillStyle = ink(); put(g, t("bow {w} mm", { w: fmt(Math.abs(1e3 * b.bow.w[k]), ".1f") }), X(74), wy - 12, box, { ax: 0.5 }); }
    if (!chart) { const says1 = t("the magnet's length along the wire: {l} mm", { l: fmt(along, "d") }); g.font = "11px system-ui, sans-serif"; g.fillStyle = muted(); put(g, says1, Math.max(X(0), X(-79) + 14 + g.measureText(says1).width / 2), b.i > 0 ? Z(up / 2 - z0) - 6 : Z(-up / 2 - z0) + 14, box, { ax: 0.5 }); return; }  // (on the side where the arrows are not)
    // B along the wire: its area is the force per ampere; the same area as a rectangle of the middle's height
    const B0 = near(p.y, p.B, 0), Leff = frame.meas.Leff, hi = 10 * Math.ceil((B0 * 1.12) / 10);
    const P = plot(g, [x0, y0 + top + 2, w, h - top - 2], { x: [-100, 100], y: [0, hi], xl: t("along the wire, mm"), yl: t("B across the wire, mT") });
    g.fillStyle = accent(); g.globalAlpha = 0.16; g.beginPath(); g.moveTo(P.X(p.y[0]), P.Y(0)); p.y.forEach((y, i) => g.lineTo(P.X(y), P.Y(p.B[i]))); g.lineTo(P.X(p.y[p.y.length - 1]), P.Y(0)); g.fill(); g.globalAlpha = 1;
    P.curve(p.y, p.B, accent(), 2);
    g.strokeStyle = warm(); g.lineWidth = 1.5; g.setLineDash([5, 4]); g.strokeRect(P.X(-Leff / 2), P.Y(B0), P.X(Leff / 2) - P.X(-Leff / 2), P.Y(0) - P.Y(B0)); g.setLineDash([]);
    g.strokeStyle = muted(); for (const y of [-along / 2, along / 2]) line(g, [P.X(y), P.Y(0)], [P.X(y), P.Y(0) - 12]);
    L.chart = P.box; L.rect = [P.X(-Leff / 2), P.Y(B0), P.X(Leff / 2), P.Y(0)];
    g.fillStyle = accent(); put(g, t("the area: {s} mT·m", { s: fmt(frame.meas.S, ".2f") }), P.X(98), P.Y(hi * 0.86), box, { ax: 1 });
    g.fillStyle = warm(); put(g, t("the same area: {l} mm", { l: fmt(Leff, ".1f") }), P.X(98), P.Y(hi * 0.86) + 15, box, { ax: 1, back: phone, size: phone ? 10 : 11 });
  }
  function drawTurn(g, box, frame) {  // the loop's force against its angle
    const T = H.bench.turn;
    const P = plot(g, box, { x: [0, 90], y: [0, 1.1], xt: [0, 30, 60, 90], xl: t("angle between the current and the field, °"), yl: t("force, of that at 90°") });
    P.curve(T.angle, T.angle.map((a) => Math.sin(a * DEG)), muted(), 1.4, [5, 4]); P.curve(T.angle, T.share, accent(), 2);
    P.cursor(frame.meas.angle); L.dot = P.dot(frame.meas.angle, frame.meas.share, accent());
    g.fillStyle = accent(); put(g, t("in these magnets' field"), P.X(88), P.Y(0.34), box, { ax: 1 });
    g.fillStyle = muted(); put(g, t("dashed: the sine"), P.X(88), P.Y(0.34) + 15, box, { ax: 1 });
    L.chart = P.box;
  }
  function drawTorque(g, box, frame) {
    const c = H.bench.curve, hi = 1.12 * Math.max(...c.T.map(Math.abs), ...c.Tu.map(Math.abs)), neg = Math.min(...c.T) < -0.02 * hi || Math.min(...c.Tu) < -0.02 * hi;
    const P = plot(g, box, { x: [0, 360], y: [neg ? -hi : 0, hi], xt: phone ? [0, 90, 180, 270, 360] : [0, 45, 90, 135, 180, 225, 270, 315, 360], xl: t("the coil turned by, °"), yl: t("torque, mN·m"), top: on.uniform || !phone ? 36 : 22 });
    if (on.uniform) P.curve(c.theta, c.Tu, muted(), 1.4, [5, 4]);
    g.strokeStyle = good(); g.lineWidth = 1.2; line(g, [P.X(0), P.Y(H.bench.mean)], [P.X(360), P.Y(H.bench.mean)], [2, 3]);
    P.curve(c.theta, c.T, accent(), 2); P.cursor(frame.meas.theta); L.dot = P.dot(frame.meas.theta, frame.meas.T, accent()); L.chart = P.box; L.mean = P.Y(H.bench.mean);
    let x = box[0] + 42; const y = box[1] + 27;
    g.fillStyle = accent(); x += put(g, t("computed"), x, y, box) + 10;
    const mean = t("mean {m}", { m: fmt(H.bench.mean, ".2f") }), long = t("dashed: the same coil in a uniform field, −N·I·A·B·sin θ"), room = box[0] + box[2] - x - g.measureText(mean).width - 14;
    if (on.uniform) { g.fillStyle = muted(); x += put(g, g.measureText(long).width > room ? t("dashed: −N·I·A·B·sin θ") : long, x, y, box) + 10; }
    g.fillStyle = good(); put(g, mean, x, y, box);
  }
  function drawTurned(g, box, frame) {
    const c = H.bench.trace, now = 1e3 * frame.t30, hi = Math.max(1, Math.ceil(1.05 * Math.max(...c.turned)));
    const P = plot(g, box, { x: [0, H.bench.end], y: [Math.min(0, Math.floor(Math.min(...c.turned))), hi], xl: t("time, ms"), yl: t("turned since the start, turns") });
    const xs = [], ys = [];
    c.t.forEach((x, i) => { if (x <= now) { xs.push(x); ys.push(c.turned[i]); } });
    xs.push(now); ys.push(frame.meas.turned);
    P.curve(xs, ys, accent(), 2); L.dot = P.dot(now, frame.meas.turned, accent()); L.chart = P.box;
  }
  function drawLift(g, box, frame) {
    const b = H.bench, m = frame.meas, [x0, y0, w, h] = box, two = !phone && !lab(), top = two ? h * 0.5 : h;
    const now = m.t, c = b.trace, hi = 1.12 * Math.max(...c.I, ...b.shown.map((q) => q[1]));
    const P = plot(g, [x0, y0, w, top - 4], { x: [0, Math.max(0.25, b.end)], y: [0, hi], xl: t("time since the switch, s"), yl: t("current, A; dots: the ammeter's displays"), top: 24 });
    const xs = [], ys = [];
    c.t.forEach((x, i) => { if (x <= now) { xs.push(x); ys.push(c.I[i]); } });
    xs.push(now); ys.push(m.I);
    P.curve(xs, ys, accent(), 2); L.dot = P.dot(now, m.I, accent(), 3.5); L.shown = 0;
    if (on.displays) for (const [x, v] of b.shown) if (x <= now + 1e-9) { P.dot(x, v, warm(), 3.5); L.shown++; }
    L.chart = P.box;
    if (!two) return;
    // the efficiency in steady motion against the weight, the band that the motor's printed sheet leaves open at this weight
    const B = [x0, y0 + top, w, h - top], e = b.lines, Q = plot(g, B, { x: [0, Math.max(...e.m) * 1.02], y: [0, Math.max(10, 1.12 * Math.max(...e.eta, b.band[1]))], xl: t("the weight, g"), yl: t("efficiency in steady motion, %") });
    L.low = Q.box;
    Q.curve(e.m, e.eta, accent(), 2);
    if (b.mass <= Math.max(...e.m)) {
      if (on.band) { g.strokeStyle = warm(); g.lineWidth = 3; line(g, [Q.X(b.mass), Q.Y(b.band[0])], [Q.X(b.mass), Q.Y(b.band[1])]); g.lineWidth = 1; L.band = [Q.Y(b.band[0]), Q.Y(b.band[1])]; }
      L.eta = Q.dot(b.mass, m.eta_s, accent());
      if (on.band) {  // two lines where the curve does not run: under it on either side of the weight, else over the band at the right
        const says = [`${fmt(b.band[0], ".0f")}–${fmt(b.band[1], ".0f")} %:`, t("open by the motor's sheet")];
        g.font = "11px system-ui, sans-serif"; g.fillStyle = warm();
        const wide = Math.max(...says.map((q) => g.measureText(q).width)), a = Q.X(b.mass), end = Q.box[0] + Q.box[2], low = Math.min(Q.Y(b.band[0]) + 10, Q.Y(0) - 20), px = [];
        for (let i = 1; i < e.m.length; i++) for (const u of [0, 0.25, 0.5, 0.75]) px.push([Q.X(e.m[i - 1] + u * (e.m[i] - e.m[i - 1])), Q.Y(e.eta[i - 1] + u * (e.eta[i] - e.eta[i - 1]))]);
        const free = ([x, y]) => x > Q.box[0] + 2 && x + wide < end + 1 && !px.some(([p, q]) => p > x - 4 && p < x + wide + 4 && q > y - 14 && q < y + 19);
        const above = Array.from({ length: 12 }, (_, i) => [end - wide, Q.Y(b.band[1]) - 20 - 8 * i]).filter((q) => q[1] > Q.box[1] + 8);
        const at = [[a - 8 - wide, low], [a + 8, low], ...above].find(free) || [end - wide, Q.box[1] + 10], lt = at[0] < a - wide;
        says.forEach((q, i) => put(g, q, lt || at[0] > a ? (lt ? a - 8 : at[0]) : end, at[1] + 14 * i, B, { ax: lt || at[0] <= a ? 1 : 0 }));
      }
    } else { g.fillStyle = bad(); put(g, t("{m} g is more than it can hold: {g} g", { m: fmt(b.mass, "d"), g: fmt(b.greatest, ".0f") }), B[0] + 60, B[1] + 40, B); }
  }

  // --- the beam ----------------------------------------------------------------------------------------------------------------
  function drawBeam(g, box, frame) {
    const b = H.bench, B = frame.beam, m = frame.meas, [x0, y0, w, h] = box, wide = w > 560;
    g.fillStyle = "#14181f"; g.fillRect(x0, y0, w, h);  // the darkened room
    const R = Math.max(1, Math.min(h / 2 - 8, (wide ? w * 0.34 : w / 2 - 4))), k = R / 90, cx = x0 + (wide ? Math.max(R + 12, w * 0.40) : w / 2), cy = y0 + h / 2;
    const X = (x) => cx + k * x, Y = (y) => cy - k * y, i = B.i === undefined || B.i === null ? b.i : B.i, back = b.signs;
    // the coils stand before and behind the bulb: their ring, cut by the picture's edge
    g.save(); g.beginPath(); g.rect(x0, y0, w, h); g.clip();
    g.strokeStyle = "rgba(205, 127, 70, 0.55)"; g.lineWidth = 12 * k; g.beginPath(); g.arc(cx, cy, k * b.coil_r, 0, TAU); g.stroke();
    g.restore();
    g.fillStyle = "rgba(150, 190, 230, 0.07)"; g.strokeStyle = "rgba(170, 205, 240, 0.7)"; g.lineWidth = 1.5; g.beginPath(); g.arc(cx, cy, k * b.bulb, 0, TAU); g.fill(); g.stroke();
    L.bulb = [cx, cy, k * b.bulb]; L.k = k;
    // the field of the coils: a net of ⊙ (towards the viewer) or ⊗ outside the beam's middle
    const Bz = i * (back[0] + back[1]) / 2, sym = (x, y, s, r) => { g.beginPath(); g.arc(x, y, r, 0, TAU); g.stroke(); if (s > 0) { g.beginPath(); g.arc(x, y, r * 0.3, 0, TAU); g.fill(); } else { const q = r * 0.7; line(g, [x - q, y - q], [x + q, y + q]); line(g, [x - q, y + q], [x + q, y - q]); } };
    g.strokeStyle = g.fillStyle = "rgba(120, 170, 255, 0.75)"; g.lineWidth = 1; L.field = Math.sign(Bz);
    if (Bz) for (const x of [-66, 66]) for (const y of [-20, 20]) sym(X(x), Y(y), Math.sign(Bz), 5.5);
    // the marks: every 20 mm above the gun
    g.strokeStyle = "#c9d2de"; g.fillStyle = "#c9d2de"; L.marks = [];
    for (const d of b.marks) {
      const y = Y(b.gun + d), sel = b.mark && Math.abs(d - b.mark) < 1e-6; g.lineWidth = sel ? 2.5 : 1.2; g.strokeStyle = sel ? "#ffd43b" : "#c9d2de"; g.fillStyle = g.strokeStyle;
      line(g, [X(0) - (sel ? 14 : 8), y], [X(0) + (sel ? 14 : 8), y]); put(g, fmt(d, "d"), X(0) + (sel ? 18 : 12), y - 3, box, { size: 10 }); L.marks.push(y);
    }
    // the gun, its muzzle at the path's start
    g.fillStyle = "#8a93a2"; g.fillRect(X(-24), Y(b.gun) - 5, X(0) - X(-24), 10); g.fillStyle = "#5c6470"; g.fillRect(X(-30), Y(b.gun) - 3, 6 * k, 6);
    // the path of a positive charge of the same mass and speed, computed as the electrons': it ends where it meets the glass
    if (on.positive && B.pos) {
      const P = B.pos.p.map(([x, y]) => [X(x), Y(y)]), e = B.pos.hit;
      g.save(); g.strokeStyle = "#ff8787"; g.lineWidth = 1.4; g.setLineDash([5, 5]); g.beginPath(); P.forEach((q, j) => (j ? g.lineTo(...q) : g.moveTo(...q))); g.stroke(); g.restore();
      if (e) { g.strokeStyle = "#ff8787"; g.lineWidth = 1.5; g.beginPath(); g.arc(X(e[0]), Y(e[1]), 6, 0, TAU); g.stroke(); }
      const s = e ? t("a positive charge would turn this way, into the glass") : t("a positive charge would turn this way"), up = e && B.hit && e[1] > B.hit[1];
      g.fillStyle = "#ff8787";
      if (!wide) {  // in the corner, in lines that end before the glass
        const glass = (y) => cx - Math.sqrt(Math.max(0, (k * b.bulb + 4) ** 2 - (y - cy) ** 2)), low = (i, a) => y0 + h - 6 - 13 * (a.length - 1 - i);
        let a = [], r = 0.5 * w; do { a = fold(g, s, r, 10.5); r -= 6; } while (r > 50 && a.some((q, i) => x0 + 4 + g.measureText(q).width > glass(low(i, a) - 10)));
        a.forEach((q, i) => put(g, q, x0 + 4, low(i, a), box, { size: 10.5 }));
      }
      else if (e) fold(g, s, 170, 10.5).forEach((q, i, a) => put(g, q, X(e[0]) + 12, Math.min(Y(e[1]) + (up ? -20 : 20), y0 + h - 6 - 13 * (a.length - 1)) + 13 * i, box, { size: 10.5 }));  // beside its end, clear of the electrons' «meets the glass»
      else put(g, s, X(82), Y(0), box, { size: 10.5 });
      L.positive = { path: P, end: e ? [X(e[0]), Y(e[1])] : null };
    }
    g.save(); g.lineJoin = "round"; g.strokeStyle = "rgba(90, 220, 170, 0.28)"; g.lineWidth = Math.max(4, 2.4 * k); g.beginPath();
    B.p.forEach(([x, y], j) => (j ? g.lineTo(X(x), Y(y)) : g.moveTo(X(x), Y(y)))); g.stroke();
    g.strokeStyle = "#8ff0c8"; g.lineWidth = 1.6; g.stroke(); g.restore(); L.path = B.p.map(([x, y]) => [X(x), Y(y)]);
    if (B.hit) {
      const [hx, hy] = [X(B.hit[0]), Y(B.hit[1])], q = t("meets the glass"), low = y0 + h - 34; g.strokeStyle = g.fillStyle = "#ffd43b"; g.lineWidth = 1.5; g.beginPath(); g.arc(hx, hy, 6, 0, TAU); g.stroke();
      if (wide) put(g, q, hx + 11, hy + 4, box, { size: 10.5 });
      else if (B.hit[1] > 0) put(g, q, hx, hy - 12, box, { size: 10.5, ax: 0.5 });
      else if (hy + 18 < low) put(g, q, hx + 8, hy + 18, box, { size: 10.5 });
      else put(g, q, hx + 11, Math.min(hy + 4, low), box, { size: 10.5 });  // beside it: under it stand the arrows' scales
      L.hit = [hx, hy];
    }
    // the velocity and the force at one place of the path, both the run's, to the scales printed in the corner; a force that mostly
    // leaves the picture's plane is a ⊙ or a ⊗
    const at = [X(B.at[0]), Y(B.at[1])], sv = Math.max(1.06 * k, 2.7), sf = Math.max(5 * k, 12), nv = Math.hypot(B.v[0], B.v[1]) || 1, u = [B.v[0] / nv, B.v[1] / nv];
    const nf = Math.hypot(B.F[0], B.F[1]), s = Math.sign(B.v[0] * B.F[1] - B.v[1] * B.F[0]) || 1, light = "#e9edf3", orange = "#ff922b"; g.lineWidth = 1.8;
    g.strokeStyle = g.fillStyle = light; const ve = [at[0] + sv * B.v[0], at[1] - sv * B.v[1]]; arrow(g, at, ve, 8);
    put(g, "v", ve[0] + 5 * u[0] + 10 * s * u[1], ve[1] - 5 * u[1] + 10 * s * u[0] + (wide ? 4 : 2), box, { size: 12, bold: true, ax: 0.5 });  // beside the path, on its outer side
    L.v = [at, ve]; L.scales = { v: sv, F: sf }; g.strokeStyle = g.fillStyle = orange;
    if (Math.abs(B.F[2]) > nf && sf * Math.abs(B.F[2]) > 5) { const C = [at[0] - 4, at[1] - 15]; sym(C[0], C[1], Math.sign(B.F[2]), 6); put(g, "F", C[0] - 15, C[1] + 4, box, { size: 12, bold: true, ax: 0.5 }); L.Fz = [C, Math.sign(B.F[2])]; }
    else if (sf * nf > 5) { const f = [B.F[0] / nf, B.F[1] / nf], fe = [at[0] + sf * B.F[0], at[1] - sf * B.F[1]]; arrow(g, at, fe, 8); L.F = [at, fe];
      const mid = [(at[0] + fe[0]) / 2, (at[1] + fe[1]) / 2], hides = ([x, y]) => Math.abs(x - X(0) - 11) < 25 && b.marks.some((d) => Math.abs(y - Y(b.gun + d) + 4) < 13);  // beyond its tip, or beside it where a mark's number stands there
      const C = [[fe[0] + 11 * f[0], fe[1] - 11 * f[1]], [mid[0] + 10 * f[1], mid[1] + 10 * f[0]], [mid[0] - 10 * f[1], mid[1] - 10 * f[0]]].find((q, i) => i === 2 || !hides(q)); put(g, "F", C[0], C[1] + 4, box, { size: 12, bold: true, ax: 0.5 }); }
    [[t("force {f}·10⁻¹⁵ N", { f: 2 }), 2 * sf, orange], [t("speed {v} thousand km/s", { v: 10 }), 10 * sv, light]].forEach(([q, len, c], i) => {
      const x = x0 + w - 8, y = y0 + h - 8 - 15 * i; g.strokeStyle = g.fillStyle = c; g.lineWidth = 1.8; arrow(g, [x - len, y - 3], [x, y - 3], 7); put(g, q, x - len - 5, y, box, { size: 10, ax: 1 });
    });
    // words
    g.fillStyle = "#c9d2de";
    put(g, t("coil current {i} A", { i: fmt(i, ".2f") }), x0 + 6, y0 + 15, box, { size: 12 });
    const z = B.hit ? fmt(Math.abs(m.zg), ".0f") : "", says = Bz ? (Bz > 0 ? t("⊙ the field: towards you") : t("⊗ the field: away from you")) : !i ? t("no current: only the Earth's field")
      : phone && b.mark || !B.hit ? t("the coils' fields cancel in the middle only")
      : m.zg > 0 ? t("the coils' fields cancel in the middle; at the gun, 60 mm off the axis, a field along the radius is left: by the glass it has carried the beam {z} mm towards you", { z })
      : t("the coils' fields cancel in the middle; at the gun, 60 mm off the axis, a field along the radius is left: by the glass it has carried the beam {z} mm away from you", { z });
    fold(g, says, wide ? Math.min(330, 0.5 * w) : w - 12).forEach((q, j) => put(g, q, x0 + 6, y0 + 31 + 14 * j, box, { size: 11 })); L.says = says;
    put(g, t("gun"), X(-27), Y(b.gun) + 20, box, { size: 10.5, ax: 0.5 });
    const roomy = wide && !b.sweep && h > 460;  // (in a low picture these lines would lie over the tube)
    if (roomy) put(g, b.north ? t("you look to the magnetic south, the axis points north, at you") : t("you look to the magnetic north, the axis points south, at you"), x0 + 6, y0 + h - 7, box, { size: 10.5 });
    if (roomy) put(g, t("left hand: the fingers against the electrons' motion, their charge is negative"), x0 + 6, y0 + h - 22, box, { size: 10.5 });
    if (b.mark) closeUp(g, wide ? [x0 + w - Math.min(190, w * 0.3), y0 + 8, Math.min(182, w * 0.29), Math.min(150, h * 0.42)] : [x0 + w - 104, y0 + 6, 98, 84], frame);
  }
  // the beam at the mark, enlarged: where the path crosses the line above the gun
  function closeUp(g, box, frame) {
    const b = H.bench, B = frame.beam, [x0, y0, w, h] = box, k = h / 16, cy = y0 + h / 2, X = (x) => x0 + w * 0.42 + k * x, Y = (y) => cy - k * (y - b.gun - b.mark);
    g.fillStyle = "#1d232d"; g.fillRect(x0, y0, w, h); g.strokeStyle = "#ffd43b"; g.lineWidth = 1; g.strokeRect(x0, y0, w, h);
    L.close = { box, x: X(0), y: cy, k };
    g.save(); g.beginPath(); g.rect(x0, y0, w, h); g.clip();
    g.strokeStyle = "#c9d2de"; g.lineWidth = 1; for (let q = -5; q <= 7; q++) line(g, [X(-3), Y(b.gun + b.mark + q)], [X(q % 5 ? -2 : -1), Y(b.gun + b.mark + q)]);
    g.strokeStyle = "#ffd43b"; g.lineWidth = 2; line(g, [X(-4), cy], [X(4), cy]);
    g.strokeStyle = "#8ff0c8"; g.lineWidth = 2; g.beginPath();
    B.p.forEach(([x, y], j) => (j ? g.lineTo(X(x), Y(y)) : g.moveTo(X(x), Y(y)))); g.stroke(); g.restore();
    g.fillStyle = "#ffd43b"; put(g, w < 120 ? t("lines: 1 mm") : t("the mark, enlarged; lines: 1 mm"), x0 + w - 4, y0 + h - 5, box, { size: 9.5, ax: 1 });
  }
  function drawDistance(g, box, frame) {
    const c = H.bench.curve, s = c.F[0] < 0 ? -1 : 1, hi = 1.1 * Math.max(...c.Fi.map(Math.abs));
    const P = plot(g, box, { x: [0, 22], y: s > 0 ? [0, hi] : [-hi, 0], xl: t("distance of the wires' centres, mm"), yl: t("force on the lower wire, mN (+ towards the other)") });
    // the run's curves are at one current: where the current is changed (Lab work's bench in the full player) they go with F
    const j = Math.max(1, c.r.findIndex((x) => x >= 1e3 * H.bench.r - 1e-9)), at = (c.F[j - 1] * c.r[j - 1] + ((c.F[j] * c.r[j] - c.F[j - 1] * c.r[j - 1]) * (1e3 * H.bench.r - c.r[j - 1])) / (c.r[j] - c.r[j - 1])) / (1e3 * H.bench.r);
    const q = Math.abs(frame.meas.F / at - 1) < 0.01 ? 1 : frame.meas.F / at;
    P.curve(c.r, c.Fi.map((x) => q * x), muted(), 1.4, [5, 4]); P.curve(c.r, c.F.map((x) => q * x), accent(), 2); P.cursor(1e3 * H.bench.r); L.dot = P.dot(1e3 * H.bench.r, frame.meas.F, accent()); L.chart = P.box;
    g.fillStyle = muted(); put(g, phone ? t("dashed: endless wires") : t("dashed: the same stretch of endless wires"), P.X(21.5), s > 0 ? P.Y(hi) + 14 : P.Y(-hi) - 10, box, { ax: 1, back: true });
  }

  // --- a frame -------------------------------------------------------------------------------------------------------------------
  // a display's text «0.448 A» in the viewer's language
  const reading = (s) => { const q = /^(-?\d+(?:\.(\d+))?) (V|A)$/.exec(String(s)); return q ? `${fmt(Number(q[1]), `.${(q[2] || "").length}f`)}\u00a0${t(q[3])}` : s; };
  function draw([frame, tt]) {
    if (!H || !frame || !frame.meas) return;
    if (frame.bench) Object.assign(H.bench, frame.bench);        // Lab work's steps: what changes with the current
    const p = parts(), circ = frame.circuit || { i: {}, v: {} };
    L = { labels: [] };
    if (p.a) {
      A.setState({ i: circ.i || {}, v: circ.v || {}, readings: Object.fromEntries(Object.entries(frame.readings || {}).map(([k, v]) => [k, reading(v)])), bodies: frame.bodies });
      drawLines();
    }
    if (p.s) S.setState({ i: {}, v: {}, bodies: frame.bodies });
    if (p.c) {
      const q = begin(own);
      if (q) {
        const [g, w, h] = q, box = [2, 2, w - 4, h - 4];
        g.fillStyle = paper(); g.fillRect(0, 0, w, h);
        if (kind === "force") { if (loop()) drawTurn(g, box, frame); else drawAlong(g, box, frame); }
        else if (kind === "coil") drawTorque(g, box, frame);
        else if (kind === "start") drawTurned(g, box, { ...frame, t30: Math.min(tt, 1e-3 * H.bench.end) });
        else if (kind === "hoist") drawLift(g, box, frame);
        else if (kind === "beam") drawBeam(g, box, frame);
        else if (kind === "wires") drawDistance(g, box, frame);
        L.w = w; L.h = h;
      }
    }
    center.__layout = { ...L, kind, phone, screen: ctx.screen, on: { ...on } };  // (the canvas is not in the page on every screen)
    A.canvas.__layout = { schematic: true, w: A.canvas.clientWidth, h: A.canvas.clientHeight, kind };
    center.__shown = { header: H, frame };                       // what is drawn now: both for tests/s30_screens.mjs, on every screen
  }

  return {
    center,
    quantSafe: QUANT_SAFE,
    // i18n-msgids: "the field's lines" "the same coil in a uniform field" "the path of a positive charge" "the ammeter's displays" "what the motor's sheet leaves open"
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),
    setOverlay(id, v) { on[id] = !!v; if (shown) draw(shown); },
    reset() { H = null; shown = null; },
    onHeader(h) { H = { ...h, bench: { ...h.bench } }; kind = h.bench.kind; shown = null; apply(); layOut(); },
    onMessage() {},
    render(frame, tt) { if (frame) { shown = [frame, tt]; draw(shown); } },
  };
}
