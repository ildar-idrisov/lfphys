// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S31's view (AB4 design lfphys/sources/explore_AB4_2026-12-19_design.md §4.2; step W31): the bench drawn by the shared
// schematic (player/js/schematic.js, its AB4-c bodies of step F-S5) from the header's sizes in metres — LD's coil in
// section with the magnet on its axis (horizontal for the hand's pushes, upright for a drop), the scope's probe and the
// Fluke 87V on the coil's terminals; Lenz's rings on their bar seen from above with the magnet on the ring's axis; the
// tubes in section with their magnets and light gates; the generator's coil with the spinning magnet before its face, seen
// along its axis — every pose and
// current from the frame (state.bodies: a magnet's z and v along its axis, its turn phi; the bar's theta and the
// rings' currents; the circuit's currents), and the oscilloscope (player/js/scope.js) with the point's own settings fed
// the world's `scope` samples. Drawing only: every number is the run's.
//
// The engine's conventions onto the schematic's (visualizations/RULES.md «AB4-c's bodies»): a coil's axis is the
// engine's +z, the magnet's z its centre's coordinate on it, its `north` +1 when its north pole is toward +z; the bar's
// theta is the engine's α (the screen's x the engine's x, its up the engine's y, ring 0 at +x for the closed ring, the
// bar turned by 180° to put the cut ring there); a tube's axis points down, the magnet's z = L/2 − its height; the
// generator's phi is rotation_table's θ (the coil's +z to the right, the engine's +x up).
import { t } from "/static/js/i18n.js";
import { el, fmt } from "/static/js/ui.js";
import { compose, createSchematic, siText } from "/static/js/schematic.js";
import { createScope } from "/static/js/scope.js";

export const OVERLAYS = [];
// quantisation the view accepts (RULES §10): the scope's samples per column on u16 (the time column put back on the
// world's sample grid, header.scope.dt, before it is drawn)
export const QUANT_SAFE = { "scope.s": "u16:col" };

const NARROW = 700;
// px on a phone: a control, the view and the time bar together (D12), and room under the scope for its readings with
// two cursors («Clear cursors» then stands in the screen's corner)
// (a drop: the upright bench taller, the scope less; the generator's readings a line longer, its scope less)
const PHONE_SCH = 184, PHONE_DROP = 216, PHONE_BOTH = { coil: 360, generator: 334 };
const WATCH_BAND = 150;

// --- the coil bench: LD's coil in section, its terminals 1 and 2 beside it, the meter and the probe on them ----------
// (its current: the marks in its section; the arrow and the value stand at the meter in series with it)
function coilPart(id, B, axis, more = {}) {
  return { id, kind: "coil", from: "t1", to: "t2", at: "c", axis, length_m: B.length, bore_m: B.bore, outer_m: B.outer,
           sense: 1, label: "L", value: B.coil.replace("_", " "), ends: ["1", "2"], arrow: false, ...more };
}
// the scope's probe: a box between its tip and its ground clip (the computed terminals, from: the tip), its name always
// on the same side whichever way the clip is; nameUp: above a horizontal box, to the right of an upright one
function probePart(tip, clip, nameSide) {
  return { id: "P1", kind: "box", from: tip, to: clip, label: "CH1", ends: [t("tip"), t("ground")], side: nameSide, arrow: false };
}
// the circuit above the coil: the meter's loop and the probe's loop between the terminals
function circuitAbove(meter, ground, o = {}) {
  const [y1, y2] = o.phone ? [-3.1, -4.8] : [-3.6, -5.8];
  const pts = { qa: [-2.6, y1], qb: [2.6, y1], pa: [-2.6, y2], pb: [2.6, y2] };
  const wires = [{ path: ["t1", [-2.6, -1.7], "qa"] }, { path: ["t2", [2.6, -1.7], "qb"] }, { path: ["qa", "pa"] }, { path: ["qb", "pb"] }];
  return { points: pts, wires, parts: [meterPart(meter, o), ground === "t2" ? probePart("pa", "pb", 1) : probePart("pb", "pa", -1)] };
}
function meterPart(meter, o) {
  return meter === "VM" ? { id: "VM", kind: "voltmeter", from: "qb", to: "qa", label: "87V", side: 1, arrow: false }
    : { id: "AM", kind: "ammeter", from: "qb", to: "qa", label: "87V", value: "mA", side: 1, ...(o.phone ? { arrow: false } : {}) };
}
// the same loops to the right of an upright coil (terminal 1 below, 2 above): the meter's name and reading between the
// loops, the probe's name to the right of its box, clear of each other
function circuitBeside(meter, ground, o = {}) {
  const [xt, xq, xp, y] = o.phone ? [4.6, 8, 19, 4.4] : [3.7, 6.4, 10.6, 2.9];
  const pts = { qa: [xq, y], qb: [xq, -y], pa: [xp, y], pb: [xp, -y] };
  const wires = [{ path: ["t1", [xt, y], "qa"] }, { path: ["t2", [xt, -y], "qb"] }, { path: ["qa", "pa"] }, { path: ["qb", "pb"] }];
  return { points: pts, wires, parts: [meterPart(meter, o), ground === "t2" ? probePart("pa", "pb", -1) : probePart("pb", "pa", 1)] };
}
export function coilLayout(B, o = {}) {
  const vertical = !!B.vertical;
  const sm = o.phone && !vertical ? 30 : 28;  // grid units per metre
  const C = (vertical ? circuitBeside : circuitAbove)(B.circuit === "closed" ? "AM" : "VM", B.ground, o);
  return {
    // (edge: room on the left for the falling magnet's speed; below, on a phone, for the wires' legend)
    points: { c: [0, 0], ...(vertical ? { edge: [-2.4, o.phone ? -Math.min(...B.travel) * sm + 1.8 : 0] } : o.phone ? { edge: [0, 1.5] } : {}), ...(vertical ? (o.phone ? { t1: [4.6, 2.4], t2: [4.6, -2.4] } : { t1: [3.7, 1.5], t2: [3.7, -1.5] }) : { t1: [-1.6, -1.7], t2: [1.6, -1.7] }), ...C.points },
    wires: C.wires,
    // (upright: its name between its leads, the magnet's speed is written on the other side)
    parts: [coilPart("L", B, vertical ? 90 : 0, vertical ? { name_side: "leads" } : {}),
            { id: "M", kind: "magnet", in: "L", length_m: B.magnet.l, diameter_m: B.magnet.d,
              north: (B.pole === "N") !== vertical ? 1 : -1, travel_m: B.travel }, ...C.parts],
    slots: { circuit: { choices: { open: { parts: [] }, closed: { parts: [] } } }, ground: { choices: { t1: {}, t2: {} } } },
    scale: { I: 0.2, m: sm },
    margin: 1.2,
  };
}

// --- the generator: the coil with its axis to the right, the spinning magnet before its face --------------------------
export function generatorLayout(B, o = {}) {
  const sm = 30, quiet = o.phone ? { arrow: false } : {};
  const yt = o.phone ? -1.8 : -2.0, y1 = o.phone ? -3.2 : -3.6, y2 = o.phone ? -4.9 : -5.8;
  // (edge: room for the last arrow's value; below, on a phone, for the wires' legend)
  const pts = { c: [0, 0], edge: o.phone ? [0, 1.5] : [5.2, 0], g: [B.centre * sm, 0], t1: [-2, yt], t2: [2, yt], qa: [-2, y1], qb: [2, y1], pa: [-2, y2], pb: [2, y2], rc: [4.6, y1] };
  const wires = [{ path: ["t1", "qa"] }, { path: ["t2", "qb"] }, { path: ["qa", "pa"] }, { path: ["qb", "pb"] }];
  const parts = [coilPart("G", B, 0),
                 // seen along its spin axis: a disc of its diameter, its two poles the disc's halves
                 { id: "M", kind: "magnet", at: "g", axis: 0, length_m: B.magnet.l, diameter_m: B.magnet.d, end_on: true, north: 1,
                   spin: true, travel_rad: [0, 2 * Math.PI] },
                 probePart("pb", "pa", -1)];
  if (B.load === "open") parts.push({ id: "VM", kind: "voltmeter", from: "qb", to: "qa", label: "87V", side: 1, arrow: false });
  else if (B.load === "short") parts.push({ id: "AM", kind: "ammeter", from: "qb", to: "qa", label: "87V", value: "A", side: 1, ...quiet });
  else {
    pts.qb2 = [4.6, yt];
    wires[1] = { path: ["t2", "qb2"] };
    parts.push({ id: "RL", kind: "resistor", from: "qb2", to: "rc", label: "R", value: "10 Ω", side: 1, ...quiet });  // i18n-msgids: "10 Ω"
    parts.push({ id: "AM", kind: "ammeter", from: "rc", to: "qa", label: "87V", value: "mA", side: -1, ...quiet });
    wires[3] = { path: ["qb2", [4.6, y2], "pb"] };
  }
  return { points: pts, wires, parts, slots: { load: { choices: { open: {}, r10: {}, short: {} } } },
           scale: { I: 1.2, m: sm }, margin: 1.2 };
}

// --- Lenz's rings, seen from above ----------------------------------------------------------------------------------------
// one strip, its two ends curled into the rings under it (the seller's photograph; engine/kit.py)
export function ringsLayout(B, o = {}) {
  const sm = 22, cut = B.ring === "cut";
  return {
    // (edge: on a phone, room below the released magnet for its speed)
    points: { o: [0, 0], r0: [B.arm * sm, 0], ...(o.phone ? { edge: [0, -Math.min(...B.y_range) * sm + 1.4] } : {}) },
    wires: [],
    parts: [{ id: "Rb", kind: "ring_bar", at: "o", angle: cut ? 180 : 0, arm_m: B.arm, bar_w_m: B.bar.width, strip: true,
              ring_d_m: B.ring_d, band_m: B.band, wall_m: B.wall, side: cut ? 1 : -1,
              rings: [{ cut: false }, { cut: true, gap_m: B.gap, slit_deg: 45 }], label: t("Lenz's rings"), travel_rad: B.alpha_range },
            { id: "M", kind: "magnet", at: "r0", axis: 90, length_m: B.magnet.l, diameter_m: B.magnet.d, north: 1,
              travel_m: B.y_range }],
    slots: {}, scale: { m: sm }, margin: 1.2,
  };
}

// --- the tubes in section, upright, a light gate across each end -------------------------------------------------------------
const MATERIAL = { copper: "copper", aluminium: "aluminium", plastic: "plastic" };
// a tube's trade size «15 × 1.5» with the viewer's decimal sign («15 × 1,5»), its digits as written
const sizeText = (s) => s.split(" × ").map((x) => fmt(Number(x), `.${(x.split(".")[1] || "").length}f`)).join(" × ");
export function pipeLayout(B, o = {}) {
  const sm = 9;
  const pts = {}, parts = [];
  B.tubes.forEach((tb, k) => {
    pts[`a${k}`] = [k * (o.phone ? 9 : 5.4), 0];  // (room between two tubes for a speed and a name)
    parts.push({ id: `T${k}`, kind: "tube", at: `a${k}`, length_m: B.length, bore_m: tb.bore, wall_m: tb.wall,
                 material: MATERIAL[tb.material], label: sizeText(tb.name), label_side: "left" });
    for (const [g, end] of [["top", "tail"], ["bottom", "head"]])
      parts.push({ id: `G${k}${g}`, kind: "gate", at: { part: `T${k}`, anchor: end }, span_m: 0.05, box_m: [0.012, 0.02] });
    parts.push({ id: `M${k}`, kind: "magnet", in: `T${k}`, length_m: B.l, diameter_m: B.d, north: 1,
                 travel_m: [-(B.length / 2 + B.release), B.length / 2 + 0.05] });
  });
  return { points: pts, wires: [], parts, slots: {}, scale: { m: sm }, margin: 1.2 };
}

let STYLE = false;
function addStyle() {
  if (STYLE) return;
  STYLE = true;
  document.head.append(el("style", {}, `
.s31-c { flex: 1; min-height: 0; display: flex; gap: 8px; }
@media (max-width: 999px) {
  .dm-stage:has(> .s31-c) { aspect-ratio: auto; max-height: none; }
  .dm-stage > div.s31-c { flex: none; min-height: 0; }
  .dm-stage:has(> .s31-c) > .dm-readouts { position: static; border: 0; border-top: 1px solid var(--line); border-radius: 0;
    margin: 0; opacity: 1; font-size: 12.5px; line-height: 1.25; padding: 3px 10px; gap: 1px 8px; }
  /* «Clear cursors» in the screen's corner: under the readings it would leave the scope's box and lie under the readouts */
  .s31-scope { position: relative; }
  .s31-scope .scope-clear { position: absolute; top: 4px; right: 6px; margin: 0; }
}
/* the reason the generator's 87V reading has no accuracy, a sentence: under its label across the panel */
.dm-readout[data-readout="D_err"] > span { grid-column: 1 / -1; }
.dm-readout[data-readout="D_err"] .dm-rv { text-align: right; margin-top: -2px; }
.dm-readout[data-readout="D_err"] .dm-rv b { font: 400 12px/1.25 system-ui, sans-serif; }`));
}

// a display's text «0.333 V», «36.31 mA», «0.447 A ~» in the viewer's language («36,31 мА»)
function localReading(s) {
  const m = /^(-?\d+(?:\.(\d+))?) (V|A|mA)( ~)?$/.exec(String(s));
  return m ? `${fmt(Number(m[1]), `.${(m[2] || "").length}f`)}\u00a0${t(m[3])}${m[4] || ""}` : s;
}

export function createView(ctx) {
  addStyle();
  const sch = createSchematic({ title: t("The bench") });
  sch.el.style.minWidth = "240px"; sch.el.style.minHeight = "180px";
  const scopeBox = el("div", { class: "s31-scope", style: { display: "flex", flexDirection: "column", flex: "1 1 45%", minWidth: "0", minHeight: "0" } });
  const left = el("div", { class: "s31-left", style: { display: "flex", flexDirection: "column", flex: "1 1 55%", minWidth: "0", minHeight: "0" } }, sch.el);
  const center = el("div", { class: "s31-c" }, left, scopeBox);
  let header = null, shown = null, narrow = false, phone = false, scope = null, dt = 0, kind = null;
  const apply = () => {
    const hasScope = kind === "coil" || kind === "generator";
    scopeBox.style.display = hasScope ? "flex" : "none";
    const band = ctx.screen === "watch" && !phone ? WATCH_BAND : 0;
    center.style.paddingBottom = band ? `${band}px` : "";
    if (phone) {
      const drop = kind === "coil" && !!((header || {}).bench || {}).vertical;
      const tall = kind === "pipe" ? 280 : kind === "rings" ? 250 : drop ? PHONE_DROP : PHONE_SCH;
      const low = hasScope ? PHONE_BOTH[kind] - tall : 0;
      center.style.height = `${tall + (hasScope ? low + 8 : 0)}px`;
      // (the schematic's own minimum height, 180 px, would push the scope out of the view's box)
      sch.el.style.height = `${tall}px`; sch.el.style.minHeight = `${tall}px`; scopeBox.style.height = `${low}px`;
      left.style.flex = "none"; scopeBox.style.flex = "none";
      if (scope) scope.el.firstChild.style.minHeight = "90px";
    } else {
      center.style.height = ""; sch.el.style.height = ""; sch.el.style.minHeight = "180px"; scopeBox.style.height = "";
      left.style.flex = hasScope ? "1 1 55%" : "1 1 100%"; scopeBox.style.flex = "1 1 45%";
    }
  };
  new ResizeObserver(() => {
    const n = center.clientWidth < NARROW, ph = matchMedia("(max-width: 999px)").matches;
    center.style.flexDirection = n ? "column" : "row";
    if (n !== narrow || ph !== phone) { const re = ph !== phone; narrow = n; phone = ph; apply(); if (re) layOut(); }
  }).observe(center);
  phone = matchMedia("(max-width: 999px)").matches;
  apply();

  // the bench of the header shown, for the screen's width
  function layOut() {
    if (!header) return;
    const B = header.bench || {}, c = header.circuit || {}, o = { phone };
    const L = kind === "coil" ? compose(coilLayout(B, o), c.slots || {}) : kind === "generator" ? compose(generatorLayout(B, o), c.slots || {})
      : compose(kind === "rings" ? ringsLayout(B, o) : pipeLayout(B, o), {});
    // (the last bench's currents dropped first: against this circuit they would raise the schematic's warning line for one
    // drawing, the next would be made at the canvas's height under it and stay stretched)
    sch.setState({});
    sch.setLayout(L, c.netlist || null);
  }

  function makeScope(S) {
    if (scope && scope.destroy) scope.destroy();
    scope = null;
    scopeBox.replaceChildren();
    if (!S || !S.channels) return;
    scope = createScope({
      channels: S.channels.map((c) => ({ id: c.id, label: c.id, perDiv: c.perDiv, offsetDiv: c.offsetDiv, probe: c.probe })),
      timeDiv: S.timeDiv, t0: 0, mode: S.mode || "fixed", title: t("Oscilloscope"), dt: S.dt || 0 });
    scopeBox.append(scope.el);
    dt = S.dt || 0;
  }

  return {
    center,
    quantSafe: QUANT_SAFE,
    overlays: [],
    setOverlay() {},
    reset() { header = null; shown = null; if (scope) scope.reset(); apply(); },
    onHeader(h) {
      header = h;
      kind = (h.bench || {}).kind;
      makeScope(h.scope);
      apply();
      layOut();
    },
    onMessage(meta, blobs) {
      if (meta.type === "scope" && blobs && blobs.s && scope) {
        const r = Float64Array.from(blobs.s);
        if (dt > 0) for (let k = 0; k < r.length; k += 2) r[k] = Math.round(r[k] / dt) * dt;
        scope.push(r, 2);
      }
    },
    render(frame, tt) {
      if (!header || !frame) return;
      shown = frame;
      const readings = Object.fromEntries(Object.entries(frame.readings || {}).map(([k, v]) => [k, localReading(v)]));
      const circ = frame.circuit || { i: {}, v: {} };
      sch.setState({ i: circ.i || {}, v: circ.v || {}, lamps: {}, switches: {}, blown: {}, readings, bodies: frame.bodies || {} });
      if (scope) scope.render(circ.t ?? tt);
      center.__circuit = { t: circ.t, meas: frame.meas, scope: scope ? scope.info() : null, kind };
      center.__shown = { header, frame };  // (what is drawn now, for tests/s31_screens.mjs on every screen)
      sch.canvas.__layout = { schematic: true, w: sch.canvas.clientWidth, h: sch.canvas.clientHeight };
    },
    get shown() { return shown; },
  };
}

export { siText };
