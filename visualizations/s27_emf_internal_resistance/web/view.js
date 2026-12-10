// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S27's view (EX4 design lfphys/sources/explore_EX4_2026-12-07_design.md §4.3, §5; step W27): the bench drawn by the
// shared schematic (player/js/schematic.js) from its layout and the point's slots (the header's circuit.slots), checked
// against the netlist the world computed, every branch's current and direction from the frame's circuit state, the
// meters where the slots put them with what their displays show; beside it a plot of the run's samples — the voltage
// at the source's terminals and the current — against the time since the switch last changed, on a logarithmic axis
// from 1 ms to 60 s (the closing, and in Watch the opening dashed), to the moment shown, with the voltage the
// voltmeter read before the closing (E) as a level. Side by side when the view is wide, the plot under the schematic on
// a phone. Drawing only: every number is the run's.
import { t } from "/static/js/i18n.js";
import { css, el, fmt, fresh2d } from "/static/js/ui.js";
import { compose, createSchematic, siText } from "/static/js/schematic.js";

export const OVERLAYS = [
  { id: "voltages", label: "node voltages", default: false },
  { id: "plot", label: "the plot of U(t) and I(t)", default: true },
];
export const QUANT_SAFE = { "samples.s": "u16:col" };

const NARROW = 640;
// a phone's stage stays at the top while the controls scroll under it (W46's lesson: the whole view ≤ ~500 px)
const PHONE_SCH = 210, PHONE_PLOT = 110;
const WATCH_BAND = 150;

// the bench (grid units, y down): the source on the left, the switch, the ammeter and the load along the top and the
// right, the second lead along the bottom, the voltmeter left of the source
export const LAYOUT = {
  points: { p0: [0, 0], st: [0, 0.6], sb: [0, 3.4], g0: [0, 4], s1: [1.2, 0], s2: [2.8, 0], m1: [3.6, 0], m2: [5.4, 0],
            bm: [6.2, 0], rt: [7.6, 0], rbot: [7.6, 4] },
  parts: [{ id: "S", kind: "switch", from: "s1", to: "s2", label: "S", side: -1 },
          { id: "gnd", kind: "ground", at: "g0" }],
  wires: [{ path: ["p0", "st"] }, { path: ["sb", "g0"] }, { path: ["p0", "s1"] }, { path: ["s2", "m1"] },
          { path: ["m2", "bm"] }, { path: ["bm", "rt"] }, { path: ["rbot", "g0"], element: "W2", arrow: true }],
  netLabels: { p: "p0", a: "s2", b: "bm" },
  slots: {
    source: { choices: {
      cell: { parts: [{ id: "E", kind: "cell", from: "st", to: "sb", internal: true, label: "E91", side: -1 }] },
      art: { points: { aq: [0, 1.8], cq: [0, 2.2] }, wires: [{ path: ["aq", "cq"] }], netLabels: { q: "cq" },
             parts: [{ id: "RS", kind: "resistor", from: "aq", to: "st", label: "R", value: "4.7 Ω", side: -1 },  // i18n-msgids: "4.7 Ω"
                     { id: "E", kind: "cell", from: "cq", to: "sb", label: "E91", side: -1 }] },
      supply: { parts: [{ id: "PS", kind: "dc_source", from: "st", to: "sb", label: "E3610A", value: "1.5 V", side: -1 }] } } },  // i18n-msgids: "1.5 V"
    input: { choices: {
      A: { parts: [{ id: "AM", kind: "ammeter", from: "m1", to: "m2", side: -1, ends: ["A", "COM"] }] },
      mA: { parts: [{ id: "AM", kind: "ammeter", from: "m1", to: "m2", side: -1, ends: ["mA", "COM"] }] } } },
    load: { choices: {
      short: { wires: [{ path: ["rt", "rbot"] }] },
      rheo: { points: { ra: [7.6, 0.8], rb: [7.6, 3.2], rw: [8.8, 2.0] }, netLabels: { c: "rbot" },
              wires: [{ path: ["rt", "ra"] }, { path: ["rw", [8.8, 4], "rbot"] }],
              parts: [{ id: "RL", kind: "rheostat", pins: { a: "ra", b: "rb", w: "rw" }, pos: 0.5, label: "R", side: -1 }] } } },
    vm: { choices: {
      cell: { points: { vt: [-2.6, 1.0], vb: [-2.6, 3.0] },
              wires: [{ path: ["vt", [-2.6, 0], "p0"] }, { path: ["vb", [-2.6, 4], "g0"] }],
              parts: [{ id: "VM", kind: "voltmeter", from: "vt", to: "vb", side: -1, arrow: false, ends: ["V", "COM"] }] },
      cell_am: { points: { vt: [-2.6, 1.0], vb: [-2.6, 3.0] },
                 wires: [{ path: ["vt", [-2.6, -0.9], [6.2, -0.9], "bm"] }, { path: ["vb", [-2.6, 4], "g0"] }],
                 parts: [{ id: "VM", kind: "voltmeter", from: "vt", to: "vb", side: -1, arrow: false, ends: ["V", "COM"] }] } } },
  },
  scale: { I: 3 },  // the screen's one fixed scale: 3 A (the supply's current limit) at the full width; a short beyond it red
  margin: 2.4,
};

// on a narrow view (a phone) the bench comes closer together (x scaled by 0.8, the voltmeter's column by 0.7) and the
// margin shrinks, so that the parts' names and the meters' displays keep a readable scale at 390 px
const squeeze = (x) => (x >= 0 ? 0.8 * x : 0.7 * x);
function narrowLayout(L) {
  const pts = Object.fromEntries(Object.entries(L.points).map(([k, [x, y]]) => [k, [squeeze(x), y]]));
  const wires = L.wires.map((w) => ({ ...w, path: w.path.map((q) => (Array.isArray(q) ? [squeeze(q[0]), q[1]] : q)) }));
  return { ...L, points: pts, wires, margin: 1.9 };
}

let STYLE = false;
function addStyle() {
  if (STYLE) return;
  STYLE = true;
  document.head.append(el("style", {}, `
.s27-c { flex: 1; min-height: 0; display: flex; gap: 8px; }
.s27-plot { position: relative; flex: 1 1 0; min-height: 150px; }
.s27-plot canvas { width: 100%; height: 100%; display: block; }
@media (max-width: 999px) {
  .dm-stage:has(> .s27-c) { aspect-ratio: auto; max-height: none; }
  .dm-stage > div.s27-c { flex: none; min-height: 0; }
  .dm-stage:has(> .s27-c) > .dm-readouts { position: static; border: 0; border-top: 1px solid var(--line); border-radius: 0;
    margin: 0; opacity: 1; font-size: 12.5px; line-height: 1.25; padding: 3px 10px; gap: 1px 8px; max-height: 13vh;
    overflow-y: auto; }
}`));
}

// the plot: the run's samples (t, U at the terminals, I) to the moment shown, against log10 of the time since the switch
// last changed (the closing at 0, the opening at t_open), on the header's fixed axes
function createPlot() {
  const cv = el("canvas", { class: "s27-curve", role: "img", "aria-label": t("the plot of U(t) and I(t)") });
  const wrap = el("div", { class: "s27-plot" }, cv);
  let S = [], P = null, now = null;
  new ResizeObserver(() => draw()).observe(cv);
  function push(rows) {
    const m = Math.floor(rows.length / 3);
    for (let r = 0; r < m; r++) S.push([rows[3 * r], rows[3 * r + 1], rows[3 * r + 2]]);
  }
  function draw() {
    const dpr = Math.min(globalThis.devicePixelRatio || 1, 2), W = cv.clientWidth, H = cv.clientHeight;
    if (!W || !H) return;
    if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(H * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); }
    const g = fresh2d(cv.getContext("2d"), dpr), muted = css("--muted") || "#777", ink = css("--ink") || "#222";
    g.fillStyle = css("--canvas") || "#fff"; g.fillRect(0, 0, W, H);
    const labels = [];
    cv.__layout = { labels, w: W, h: H, n: S.length };
    if (!P) return;
    const fs = W < 420 ? 10 : 11;
    g.font = `${fs}px system-ui, sans-serif`;
    const left = 38, right = 40, top = 18, bot = 18;
    const pw = Math.max(20, W - left - right), ph = Math.max(20, H - top - bot);
    const l0 = Math.log10(P.t0), l1 = Math.log10(P.t1);
    const X = (tt) => left + ((Math.log10(tt) - l0) / (l1 - l0)) * pw;
    const YU = (u) => top + ph - (u / P.U_max) * ph, YI = (i) => top + ph - (i / P.I_max) * ph;
    const text = (s, x, y, align = "left", color = muted) => {
      g.fillStyle = color; g.textAlign = align; g.fillText(s, x, y);
      const w = g.measureText(s).width, x0 = align === "right" ? x - w : align === "center" ? x - w / 2 : x;
      labels.push({ text: s, x: x0, y: y - fs, w, h: fs + 2 });
      g.textAlign = "left";
    };
    g.strokeStyle = muted; g.lineWidth = 1; g.strokeRect(left, top, pw, ph);
    // the decades (1 ms … 10 s) and 60 s; the axes' ticks
    for (let e = Math.ceil(l0); e <= Math.floor(l1); e++) {
      const x = X(10 ** e);
      g.strokeStyle = "rgba(128,128,128,0.18)"; g.beginPath(); g.moveTo(x, top); g.lineTo(x, top + ph); g.stroke();
      text(siText(10 ** e, "s", 1), x, top + ph + fs + 3, "center");
    }
    const nice = (m) => { const e = Math.pow(10, Math.floor(Math.log10(m))) / 10; return [1, 2, 2.5, 5, 10, 20, 25, 50, 100].map((k) => k * e).find((s) => m / s <= 5) || 100 * e; };
    const sU = nice(P.U_max), sI = nice(P.I_max);
    for (let k = 0; k * sU <= P.U_max + 1e-12; k++) text(fmt(k * sU, ".3g"), left - 4, YU(k * sU) + fs / 2 - 1, "right", "#1c7ed6");
    for (let k = 0; k * sI <= P.I_max + 1e-12; k++) text(fmt(k * sI, ".3g"), left + pw + 4, YI(k * sI) + fs / 2 - 1, "left", "#e8590c");
    text(t("U, V"), left - 4, top - 4, "right", "#1c7ed6");
    text(t("I, A"), left + pw + 4, top - 4, "left", "#e8590c");
    if (!now) return;
    const tNow = now.t;
    g.save(); g.beginPath(); g.rect(left, top - 1, pw, ph + 2); g.clip();
    // E: the voltmeter's reading before the closing, as a level
    if (Number.isFinite(now.E)) {
      g.strokeStyle = muted; g.setLineDash([2, 3]); g.lineWidth = 1; g.beginPath(); g.moveTo(left, YU(now.E)); g.lineTo(left + pw, YU(now.E)); g.stroke(); g.setLineDash([]);
    }
    // a segment: the samples from t_a (a switch's change) to t_b, against t − t_a
    const seg = (ta, tb, col, Y, color, dash) => {
      g.strokeStyle = color; g.lineWidth = 1.7; g.setLineDash(dash || []); g.beginPath();
      let on = false;
      for (const r of S) {
        if (r[0] <= ta || r[0] > tb + 1e-12 || r[0] > tNow + 1e-12) continue;
        const dt = r[0] - ta;
        if (dt < P.t0 * 0.999) continue;
        const x = X(dt), y = Math.max(top, Math.min(top + ph, Y(r[col])));
        if (on) g.lineTo(x, y); else { g.moveTo(x, y); on = true; }
      }
      g.stroke(); g.setLineDash([]);
    };
    const tOpen = P.t_open || Infinity;
    seg(0, tOpen, 2, YI, "#e8590c");
    seg(0, tOpen, 1, YU, "#1c7ed6");
    if (Number.isFinite(tOpen)) { seg(tOpen, Infinity, 2, YI, "#e8590c", [5, 3]); seg(tOpen, Infinity, 1, YU, "#1c7ed6", [5, 3]); }
    g.restore();
    // the moment shown, on the axis of the switch's last change
    const tLast = tNow > tOpen ? tOpen : 0, dt = tNow - tLast;
    if (dt >= P.t0 && dt <= P.t1 * 1.0001) { g.strokeStyle = ink; g.lineWidth = 1; g.beginPath(); g.moveTo(X(dt), top); g.lineTo(X(dt), top + ph); g.stroke(); }
    let lx = left + 4;
    const leg = (s, color) => { text(s, lx, top + fs + 1, "left", color); lx += g.measureText(s).width + 10; };
    leg(t("U at the terminals"), "#1c7ed6");
    leg(t("current"), "#e8590c");
    if (Number.isFinite(now.E)) leg(t("E (dotted)"), muted);
    if (tNow > tOpen) leg(t("after the opening (dashed)"), muted);
    text(t("time since the switch changed, s (log)"), left + pw - 2, top + ph - 4, "right");
    cv.__layout = { labels, w: W, h: H, n: S.length, frame: [left, top, pw, ph] };
  }
  return {
    el: wrap, canvas: cv, push, redraw: draw,
    set(p) { P = p; draw(); }, at(x) { now = x; draw(); },
    reset() { S = []; P = null; now = null; }, count: () => S.length, cut(k) { S.length = k; },
  };
}

export function createView(ctx) {
  addStyle();
  const sch = createSchematic({ title: t("The bench") });
  sch.el.style.minWidth = "240px"; sch.el.style.minHeight = "150px";
  const plot = createPlot();
  const left = el("div", { class: "s27-left", style: { display: "flex", flexDirection: "column", flex: "1 1 55%", minWidth: "0", minHeight: "0" } }, sch.el);
  const right = el("div", { class: "s27-right", style: { display: "flex", flexDirection: "column", flex: "1 1 45%", minWidth: "0", minHeight: "0" } }, plot.el);
  const center = el("div", { class: "s27-c" }, left, right);
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  let header = null, shown = null, narrow = false, phone = false, composed = null;
  const setBench = () => { if (composed) sch.setLayout(narrow ? narrowLayout(composed.L) : composed.L, composed.netlist); };
  const apply = () => {
    right.style.display = on.plot ? "flex" : "none";
    sch.setVoltages(on.voltages);
    const band = ctx.screen === "watch" && !phone ? WATCH_BAND : 0;
    center.style.paddingBottom = band ? `${band}px` : "";
    if (phone) {
      sch.el.style.height = `${PHONE_SCH}px`; plot.el.style.height = `${PHONE_PLOT}px`; plot.el.style.flex = "none";
      left.style.flex = "none"; right.style.flex = "none";
    } else {
      sch.el.style.height = ""; plot.el.style.height = ""; plot.el.style.flex = "";
      left.style.flex = "1 1 55%"; right.style.flex = "1 1 45%";
    }
  };
  new ResizeObserver(() => {
    const n = center.clientWidth < NARROW, ph = matchMedia("(max-width: 999px)").matches;
    center.style.flexDirection = n ? "column" : "row";
    if (n !== narrow || ph !== phone) { const re = n !== narrow; narrow = n; phone = ph; if (re) setBench(); apply(); }
  }).observe(center);
  phone = matchMedia("(max-width: 999px)").matches;
  apply();

  return {
    center,
    quantSafe: QUANT_SAFE,
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),  // i18n-msgids: "node voltages" "the plot of U(t) and I(t)"
    setOverlay(id, v) { on[id] = !!v; apply(); ctx.requestRender && ctx.requestRender(); },
    reset() { header = null; shown = null; composed = null; plot.reset(); apply(); },
    onHeader(h) {
      header = h;
      plot.reset();
      const c = h.circuit || {}, B = h.bench || {};
      const L = compose(LAYOUT, c.slots || {});
      const rl = L.parts.findIndex((q) => q.id === "RL");
      if (rl >= 0 && B.R_load) L.parts[rl] = { ...L.parts[rl], pos: Math.min(1, Math.max(0, B.x ?? 0.5)), value: siText(B.R_load, "Ω", 3) };
      composed = { L, netlist: c.netlist || null };
      setBench();
      const P = h.plot || {};
      plot.set({ t0: P.t0 || 1e-3, t1: P.t1 || 60, U_max: P.U_max || 2, I_max: P.I_max || 3, t_open: B.t_open || null });
      apply();
    },
    onMessage(meta, blobs) {
      if (meta.type === "samples" && blobs && blobs.s) plot.push(blobs.s);
    },
    snapshot() { return { n: plot.count() }; },
    restore(s) { plot.cut(s.n); },
    render(frame) {
      if (!header || !frame) return;
      shown = frame;
      sch.setState({ i: frame.circuit.i, v: frame.circuit.v, lamps: {}, switches: frame.switches || {}, blown: {},
                     readings: frame.readings || {} });
      plot.at({ t: frame.circuit.t, E: frame.meas ? frame.meas.E : NaN });
      center.__circuit = { t: frame.circuit.t, meas: frame.meas };
      sch.canvas.__layout = { schematic: true, w: sch.canvas.clientWidth, h: sch.canvas.clientHeight };
    },
    get shown() { return shown; },
  };
}

export { siText };
