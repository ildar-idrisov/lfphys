// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S26's view (EX3 electricity design lfphys/sources/explore_EX3_electricity_2026-11-29_design.md §3.1, §3.2, §6; step
// W26): the bench drawn by the shared schematic (player/js/schematic.js) from its layout and the point's slots (the
// header's circuit.slots), checked against the netlist the world computed (circuit.netlist), every branch's current and
// direction from the frame's circuit state, the meters where the slots put them with what their displays show, the
// lamp's glass in the colour and brightness the world computed; a plot of the run's samples (the supply's current, the
// ammeter's display, the filament's temperature) to the moment shown, on fixed axes the header gives; and the «inside
// the wire» window of the electrons of the first lead, shifted by the mean displacement the world computed (the charge
// that has passed over n e A). Side by side when the view is wide; the plot below the schematic when it is narrow (a
// phone), where the «inside the wire» window is not shown (design §6). Drawing only: every number is the run's.
import { t } from "/static/js/i18n.js";
import { css, el, fmt, fresh2d } from "/static/js/ui.js";
import { compose, createSchematic, createWireWindow, siText } from "/static/js/schematic.js";

// the overlays it can toggle (registry.view_declarations reads the ids)
export const OVERLAYS = [
  { id: "voltages", label: "node voltages", default: false },
  { id: "electrons", label: "inside the wire (wide screens)", default: true },
  { id: "plot", label: "the plot of I(t) and T(t)", default: true },
];
// quantisation the view accepts (RULES §10): the plot's samples, per column on u16
export const QUANT_SAFE = { "samples.s": "u16:col" };

const NARROW = 640;  // px: below it the plot under the schematic and no «inside the wire» window
const PHONE_SCH = 230, PHONE_PLOT = 130;  // px below 1000 px
const WATCH_BAND = 180;  // px under the view in Watch on a wide screen: the caption's place

// the bench (grid units, y down): the supply on the left, the switch and the series meters on the top, the element on the
// right of them, the meters placed across further right, the ohmmeter (part 2) at the far right, the return lead below
export const LAYOUT = {
  points: { p: [0, 0], sw1: [1.4, 0], sw2: [3, 0], v1: [4, 0], v2: [6, 0], m1: [7, 0], m2: [9, 0], aTop: [12, 0],
            aE: [12, 0.8], e1: [12, 2], e2: [12, 5], bE: [12, 6.2], bBot: [12, 7], g0: [0, 7] },
  parts: [{ id: "PS", kind: "dc_source", from: "p", to: "g0", label: "U", side: -1 },
          { id: "S", kind: "switch", from: "sw1", to: "sw2", label: "S", side: -1 },
          { id: "gnd", kind: "ground", at: "g0" }],
  wires: [{ path: ["p", "sw1"] }, { path: ["sw2", "v1"] }, { path: ["v2", "m1"] }, { path: ["m2", "aTop"] },
          { path: ["aTop", "aE"] }, { path: ["aE", "e1"] }, { path: ["e2", "bE"] }, { path: ["bE", "bBot"] },
          { path: ["bBot", "g0"], element: "W2", arrow: true }],
  netLabels: { p: "p", a: "aTop", b: "bBot" },
  slots: {
    voltmeter: { choices: {
      series: { parts: [{ id: "VM", kind: "voltmeter", from: "v1", to: "v2", side: -1 }], netLabels: { s2: "v1" } },
      lamp: { wires: [{ path: ["v1", "v2"] }, { path: ["aTop", [12, -1], [20, -1], "vt"] }, { path: ["vb", [20, 8], [12, 8], "bBot"] }],
              points: { vt: [20, 2], vb: [20, 5] }, parts: [{ id: "VM", kind: "voltmeter", from: "vt", to: "vb" }] },
      lamp_ammeter: { wires: [{ path: ["v1", "v2"] }, { path: ["m1", [7, -1], [20, -1], "vt"] }, { path: ["vb", [20, 8], [12, 8], "bBot"] }],
                      points: { vt: [20, 2], vb: [20, 5] }, parts: [{ id: "VM", kind: "voltmeter", from: "vt", to: "vb" }] },
      none: { wires: [{ path: ["v1", "v2"] }] } } },
    ammeter: { choices: {
      series: { parts: [{ id: "AM", kind: "ammeter", from: "m1", to: "m2", side: -1 }] },
      across: { wires: [{ path: ["m1", "m2"] }, { path: ["aTop", [16, 0], "at"] }, { path: ["ab", [16, 7], "bBot"] }],
                points: { at: [16, 2], ab: [16, 5] }, parts: [{ id: "AM", kind: "ammeter", from: "at", to: "ab" }] },
      none: { wires: [{ path: ["m1", "m2"] }] } } },
    element: { choices: {
      lamp: { parts: [{ id: "L1", kind: "lamp", from: "e1", to: "e2", label: "L", value: "3.5 V 0.26 A", side: -1 }] },  // i18n-msgids: "3.5 V 0.26 A"
      resistor: { parts: [{ id: "R1", kind: "resistor", from: "e1", to: "e2", label: "R", value: "15 Ω", side: -1 }] },  // i18n-msgids: "15 Ω"
      two_series: { points: { em: [12, 3.5] }, netLabels: { m: "em" },
                    parts: [{ id: "L1", kind: "lamp", from: "e1", to: "em", label: "L1", side: -1 },
                            { id: "L2", kind: "lamp", from: "em", to: "e2", label: "L2", side: -1 }] },
      two_parallel: { points: { f1: [8.5, 2], f2: [8.5, 5] },
                      wires: [{ path: ["aE", [8.5, 0.8], "f1"] }, { path: ["f2", [8.5, 6.2], "bE"] }],
                      parts: [{ id: "L1", kind: "lamp", from: "e1", to: "e2", label: "L1", side: -1 },
                              { id: "L2", kind: "lamp", from: "f1", to: "f2", label: "L2", side: 1 }] } } },  // its arrow outwards, the two names between them
    ohmmeter: { choices: {
      off: {},
      on: { points: { so_a: [22.4, 0.8], so_o: [23.9, 0.8], ot: [24.5, 2], ob: [24.5, 5] }, netLabels: { o: "so_o" },
            wires: [{ path: ["aE", "so_a"] }, { path: ["so_o", [24.5, 0.8], "ot"] }, { path: ["ob", [24.5, 6.2], "bE"] }],
            parts: [{ id: "SO", kind: "switch", from: "so_o", to: "so_a", closed: true },
                    { id: "OM", kind: "ohmmeter", from: "ot", to: "ob" }] } } },
  },
  scale: { I: 3 },  // the screen's one fixed scale: 3 A (the supply's current limit) at the full width
  margin: 3.2,  // grid units around the points: room for the readings beside the meters at the edges
};

// on a narrow view (a phone) the branches right of the element come closer (x beyond 12 scaled by 0.62) and the margin
// shrinks, so that the bench keeps a readable scale at 390 px
const squeeze = (x) => (x > 12 ? 12 + (x - 12) * 0.62 : x);
function narrowLayout(L) {
  const pts = Object.fromEntries(Object.entries(L.points).map(([k, [x, y]]) => [k, [squeeze(x), y]]));
  const wires = L.wires.map((w) => ({ ...w, path: w.path.map((q) => (Array.isArray(q) ? [squeeze(q[0]), q[1]] : q)) }));
  return { ...L, points: pts, wires, margin: 2.2 };
}

let STYLE = false;
function addStyle() {
  if (STYLE) return;
  STYLE = true;
  document.head.append(el("style", {}, `
.s26-c { flex: 1; min-height: 0; display: flex; gap: 8px; }
@media (max-width: 999px) {
  .dm-stage:has(> .s26-c) { aspect-ratio: auto; max-height: none; }
  .dm-stage > div.s26-c { flex: none; min-height: 0; }
  .dm-stage:has(> .s26-c) > .dm-readouts { position: static; border: 0; border-top: 1px solid var(--line); border-radius: 0;
    margin: 0; opacity: 1; font-size: 12.5px; line-height: 1.25; padding: 3px 10px; gap: 1px 8px; }
}`));
}

// the plot: the run's samples to the moment shown, on the header's fixed axes
function createPlot() {
  const cv = el("canvas", { class: "s26-plot", role: "img", "aria-label": t("the plot of I(t) and T(t)") });
  const wrap = el("div", { class: "canvas-wrap", style: { flex: "1 1 0", minHeight: "150px" } }, cv);
  let S = [], n = 0, P = null, tNow = 0;
  new ResizeObserver(() => draw()).observe(cv);
  const NC = 5;  // t, I, U, T, the ammeter's display
  function push(rows) {
    const m = Math.floor(rows.length / NC);
    for (let r = 0; r < m; r++) S.push(Array.from(rows.subarray(r * NC, r * NC + NC)));
    n = S.length;
  }
  function draw() {
    const dpr = Math.min(globalThis.devicePixelRatio || 1, 2), W = cv.clientWidth, H = cv.clientHeight;
    if (!W || !H) return;
    if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(H * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); }
    const g = fresh2d(cv.getContext("2d"), dpr), ink = css("--ink") || "#222", muted = css("--muted") || "#777";
    g.fillStyle = css("--canvas") || "#fff"; g.fillRect(0, 0, W, H);
    const labels = [];
    cv.__layout = { labels, w: W, h: H, n };
    if (!P) return;
    const fs = W < 420 ? 10 : 11;
    g.font = `${fs}px system-ui, sans-serif`;
    const left = 40, right = P.lamp ? 44 : 10, top = 16, bot = 18;
    const pw = Math.max(20, W - left - right), ph = Math.max(20, H - top - bot);
    const t0 = 0, t1 = P.t_span, X = (x) => left + ((x - t0) / (t1 - t0)) * pw;
    const YI = (y) => top + ph - (y / P.I_max) * ph, YT = (y) => top + ph - (y / P.T_max) * ph;
    // axes and ticks
    g.strokeStyle = muted; g.lineWidth = 1; g.strokeRect(left, top, pw, ph);
    const text = (s, x, y, align = "left", color = muted) => {
      g.fillStyle = color; g.textAlign = align; g.fillText(s, x, y);
      const w = g.measureText(s).width, x0 = align === "right" ? x - w : align === "center" ? x - w / 2 : x;
      labels.push({ text: s, x: x0, y: y - fs, w, h: fs + 2 });
      g.textAlign = "left";
    };
    const nice = (m) => { const e = Math.pow(10, Math.floor(Math.log10(m))); return [1, 2, 2.5, 5, 10].map((k) => k * e).find((s) => m / s <= 4) || 10 * e; };
    const sI = nice(P.I_max), sT = nice(P.T_max), sX = nice(t1 - t0);
    for (let v = 0; v <= P.I_max + 1e-12; v += sI) { const y = YI(v); g.strokeStyle = "rgba(128,128,128,0.18)"; g.beginPath(); g.moveTo(left, y); g.lineTo(left + pw, y); g.stroke(); text(fmt(v, ".3g"), left - 4, y + fs / 2 - 1, "right"); }
    if (P.lamp) for (let v = 0; v <= P.T_max + 1e-9; v += sT) text(fmt(v, ".4g"), left + pw + 4, YT(v) + fs / 2 - 1, "left", "#e8590c");
    for (let v = 0; v <= t1 + 1e-12; v += sX) text(fmt(v, ".3g"), X(v), top + ph + fs + 3, "center");
    text(t("I, A"), left - 4, top - 3, "right", "#1c7ed6");
    if (P.lamp) text(t("T, K"), left + pw + 4, top - 3, "left", "#e8590c");
    text(t("t, s"), left + pw - 2, top + ph - 4, "right");
    // the traces to the moment shown (samples after it are not drawn)
    const trace = (col, Y, color, dash) => {
      g.strokeStyle = color; g.lineWidth = 1.6; g.setLineDash(dash || []); g.beginPath();
      let on = false;
      for (const r of S) {
        if (r[0] > tNow + 1e-9) break;
        const v = r[col];
        if (!Number.isFinite(v)) { on = false; continue; }
        const x = X(r[0] - P.t_on0), y = Math.max(top, Math.min(top + ph, Y(v)));
        if (r[0] - P.t_on0 < t0 || r[0] - P.t_on0 > t1) { on = false; continue; }
        if (on) g.lineTo(x, y); else { g.moveTo(x, y); on = true; }
      }
      g.stroke(); g.setLineDash([]);
    };
    g.save(); g.beginPath(); g.rect(left, top - 1, pw, ph + 2); g.clip();
    if (P.lamp) trace(3, YT, "#e8590c");
    trace(1, YI, "#1c7ed6");
    trace(4, YI, "#2b8a3e", [5, 3]);
    g.restore();
    // the moment shown
    const xn = X(tNow - P.t_on0);
    if (xn >= left && xn <= left + pw) { g.strokeStyle = ink; g.lineWidth = 1; g.beginPath(); g.moveTo(xn, top); g.lineTo(xn, top + ph); g.stroke(); }
    // the legend (one line, inside the frame's top)
    let lx = left + 4;
    const leg = (s, color) => { text(s, lx, top + fs + 1, "left", color); lx += g.measureText(s).width + 10; };
    leg(t("current from the supply"), "#1c7ed6");
    if (S.some((r) => Number.isFinite(r[4]))) leg(t("ammeter's display (dashed)"), "#2b8a3e");
    if (P.lamp) leg(t("filament"), "#e8590c");
    cv.__layout = { labels, w: W, h: H, n, frame: [left, top, pw, ph] };
  }
  return {
    el: wrap, canvas: cv, push, redraw: draw,
    set(p) { P = p; draw(); }, at(tt) { tNow = tt; draw(); },
    reset() { S = []; n = 0; P = null; },
    count: () => S.length, cut(k) { S.length = k; n = k; },
  };
}

export function createView(ctx) {
  addStyle();
  const sch = createSchematic({ title: t("The bench") });
  // never a sliver of a canvas (schematic.js draws a part's body with a negative radius below about 1.3 px per unit)
  sch.el.style.minWidth = "240px"; sch.el.style.minHeight = "160px";
  const plot = createPlot();
  const wire = createWireWindow({ title: t("Inside the first lead: the electrons' mean drift (each one's own motion, at 1570 km/s in random directions, is not drawn)") });
  const left = el("div", { class: "s26-left", style: { display: "flex", flexDirection: "column", flex: "1 1 58%", minWidth: "0", minHeight: "0" } }, sch.el);
  const right = el("div", { class: "s26-right", style: { display: "flex", flexDirection: "column", flex: "1 1 42%", minWidth: "0", minHeight: "0", gap: "6px" } }, plot.el, wire.el);
  const center = el("div", { class: "s26-c" }, left, right);
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  let header = null, shown = null, narrow = false, phone = false, composed = null;
  const setBench = () => { if (composed) sch.setLayout(narrow ? narrowLayout(composed.L) : composed.L, composed.netlist); };
  const apply = () => {
    const hasPlot = on.plot && plot.count() > 0;
    plot.el.style.display = hasPlot ? "" : "none";
    wire.el.style.display = on.electrons && !narrow ? "" : "none";
    right.style.display = hasPlot || (on.electrons && !narrow) ? "" : "none";
    sch.setVoltages(on.voltages);
    const band = ctx.screen === "watch" && !phone ? WATCH_BAND : 0;
    center.style.paddingBottom = band ? `${band}px` : "";
    if (phone) {
      center.style.height = `${PHONE_SCH + (hasPlot ? PHONE_PLOT + 8 : 0)}px`;
      sch.el.style.height = `${PHONE_SCH}px`;
    } else { center.style.height = ""; sch.el.style.height = ""; }
  };
  new ResizeObserver(() => {
    const n = center.clientWidth < NARROW, ph = matchMedia("(max-width: 999px)").matches;
    center.style.flexDirection = n ? "column" : "row";
    if (n !== narrow || ph !== phone) { const re = n !== narrow; narrow = n; phone = ph; if (re) setBench(); apply(); }
  }).observe(center);
  phone = matchMedia("(max-width: 999px)").matches;
  apply();

  function wireState(frame) {
    const W = header.wire, sh = frame.wire.shift_um, span = W.span_um;
    const x = W.x0_um.map((x0) => (((x0 + sh) % span) + span) % span);
    return { x_um: x, y: W.y, span_um: span, t_s: frame.wire.t_s };
  }

  return {
    center,
    quantSafe: QUANT_SAFE,
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),  // i18n-msgids: "node voltages" "inside the wire (wide screens)" "the plot of I(t) and T(t)"
    setOverlay(id, v) { on[id] = !!v; apply(); ctx.requestRender && ctx.requestRender(); },
    reset() { header = null; shown = null; composed = null; plot.reset(); apply(); },
    onHeader(h) {
      header = h;
      plot.reset();
      const c = h.circuit || {};
      const L = compose(LAYOUT, c.slots || {});
      const ps = L.parts.find((q) => q.id === "PS");
      if (ps && h.params) L.parts[L.parts.indexOf(ps)] = { ...ps, value: `${fmt(h.params.U, ".3g")} ${t("V")}` };
      composed = { L, netlist: c.netlist || null };
      setBench();
      const P = h.plot || {};
      plot.set({ t_span: P.t_span || 0.25, I_max: P.I_max || 3, T_max: P.T_max || 3700, lamp: !!P.lamp, t_on0: 0 });
      apply();
    },
    onMessage(meta, blobs) {
      if (meta.type === "samples" && blobs && blobs.s) { const was = plot.count(); plot.push(blobs.s); if (!was) apply(); }
    },
    snapshot() { return { n: plot.count() }; },
    restore(s) { plot.cut(s.n); apply(); },
    render(frame, tt) {
      if (!header || !frame) return;
      shown = frame;
      const readings = { ...(frame.readings || {}) };
      if ((frame.blown || {}).AM && readings.AM !== undefined) readings.AM = `${readings.AM} · ${t("fuse open")}`;
      sch.setState({ i: frame.circuit.i, v: frame.circuit.v, lamps: frame.lamps || {}, switches: frame.switches || {},
                     blown: frame.blown || {}, readings });
      plot.at(frame.circuit.t);
      if (on.electrons && !narrow && frame.wire && header.wire) wire.set(wireState(frame));
      center.__circuit = { t: frame.circuit.t, meas: frame.meas };
      sch.canvas.__layout = { schematic: true, w: sch.canvas.clientWidth, h: sch.canvas.clientHeight };
    },
    get shown() { return shown; },
  };
}

export { siText };
