// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S24's view (EX4 design lfphys/sources/explore_EX4_2026-12-07_design.md §4.1, §5; step W24): the bench drawn by the
// shared schematic (player/js/schematic.js) from its layout and the point's slots (the header's circuit.slots), checked
// against the netlist the world computed, every branch's current and direction from the frame's circuit state, the
// meters where the slots put them with what their displays show; beside it a plot of the run's samples to the moment
// shown (the supply's current, the ammeter's display, the element's temperature) on the fixed axes the header gives.
// Two benches: an element on the supply (a resistor or the resistance apparatus's wires, the meters in series or
// across, the ohmmeter on the cold element in part 2) and a slide rheostat with a load (part 3). Drawing only: every
// number is the run's.
import { t } from "/static/js/i18n.js";
import { css, el, fmt, fresh2d } from "/static/js/ui.js";
import { compose, createSchematic, siText } from "/static/js/schematic.js";

export const OVERLAYS = [
  { id: "voltages", label: "node voltages", default: false },
  { id: "plot", label: "the plot of I(t) and T(t)", default: true },
];
export const QUANT_SAFE = { "samples.s": "u16:col" };

const NARROW = 640;  // px: below it the bench's right-hand branches come closer (narrowLayout)
// a phone's stage stays at the top of the page while the controls scroll under it (demo.css): the schematic, the plot
// and the readouts together must leave the controls room (W46's lesson: the view ≤ about 500 px at 390 × 844)
const PHONE_SCH = 190, PHONE_PLOT = 100, WIDE_PLOT = 210;
const WATCH_BAND = 150;  // px under the view in Watch on a wide screen: the caption's place

// --- the element bench (grid units, y down): the supply on the left, the switch and the series meters on the top, the
// element on the right of them, the meters placed across further right, the ohmmeter (part 2) at the far right, the
// return lead below
export const LAYOUT = {
  points: { p: [0, 0], sw1: [1.4, 0], sw2: [3, 0], v1: [4, 0], v2: [6, 0], m1: [7, 0], m2: [9, 0], aTop: [12, 0],
            aE: [12, 0.7], e1: [12, 1.6], e2: [12, 4.4], bE: [12, 5.3], bBot: [12, 6], g0: [0, 6] },
  parts: [{ id: "PS", kind: "dc_source", from: "p", to: "g0", label: "U", side: -1 },
          { id: "S", kind: "switch", from: "sw1", to: "sw2", label: "S", side: -1 },
          { id: "gnd", kind: "ground", at: "g0" }],
  wires: [{ path: ["p", "sw1"] }, { path: ["sw2", "v1"] }, { path: ["v2", "m1"] }, { path: ["m2", "aTop"] },
          { path: ["aTop", "aE"] }, { path: ["bE", "bBot"] },
          { path: ["bBot", "g0"], element: "LR", arrow: true }],
  netLabels: { p: "p", a: "aTop", b: "bBot" },
  slots: {
    voltmeter: { choices: {
      series: { parts: [{ id: "VM", kind: "voltmeter", from: "v1", to: "v2", side: -1 }] },
      element: { wires: [{ path: ["v1", "v2"] }, { path: ["aTop", [12, -0.9], [18, -0.9], "vt"] }, { path: ["vb", [18, 6.9], [12, 6.9], "bBot"] }],
                 points: { vt: [18, 1.6], vb: [18, 4.4] }, parts: [{ id: "VM", kind: "voltmeter", from: "vt", to: "vb" }] },
      element_ammeter: { wires: [{ path: ["v1", "v2"] }, { path: ["m1", [7, -0.9], [18, -0.9], "vt"] }, { path: ["vb", [18, 6.9], [12, 6.9], "bBot"] }],
                         points: { vt: [18, 1.6], vb: [18, 4.4] }, parts: [{ id: "VM", kind: "voltmeter", from: "vt", to: "vb" }] } } },
    ammeter: { choices: {
      series: { parts: [{ id: "AM", kind: "ammeter", from: "m1", to: "m2", side: -1 }] },
      across: { wires: [{ path: ["m1", "m2"] }, { path: ["aTop", [15.2, 0], "at"] }, { path: ["ab", [15.2, 6], "bBot"] }],
                points: { at: [15.2, 1.6], ab: [15.2, 4.4] }, parts: [{ id: "AM", kind: "ammeter", from: "at", to: "ab" }] } } },
    element: { choices: {
      resistor: { wires: [{ path: ["aE", "e1"] }, { path: ["e2", "bE"] }], parts: [{ id: "R1", kind: "resistor", from: "e1", to: "e2", label: "R", side: -1 }] },
      wire: { wires: [{ path: ["aE", "e1"] }, { path: ["e2", "bE"] }], parts: [{ id: "W1", kind: "resistance_wire", from: "e1", to: "e2", label: "W", side: -1 }] },
      pair_s: { points: { em: [12, 3] }, netLabels: { m: "em" }, wires: [{ path: ["aE", "e1"] }, { path: ["e2", "bE"] }],
                parts: [{ id: "W1", kind: "resistance_wire", from: "e1", to: "em", label: "W1", side: -1 },
                        { id: "W2", kind: "resistance_wire", from: "em", to: "e2", label: "W2", side: -1 }] },
      // the parallel pair: the second wire 4.8 units to the left, its branches from points on the first's leads below
      // the series chain's readings; the two currents face each other in the gap (review R-S4a V2: at 2.4 units the
      // two «500 µA» overlapped on the wide screen)
      pair_p: { points: { aE2: [12, 1.15], bE2: [12, 4.85], f1: [7.2, 1.9], f2: [7.2, 4.1] },
                wires: [{ path: ["aE", "aE2", "e1"] }, { path: ["e2", "bE2", "bE"] },
                        { path: ["aE2", [7.2, 1.15], "f1"] }, { path: ["f2", [7.2, 4.85], "bE2"] }],
                parts: [{ id: "W1", kind: "resistance_wire", from: "e1", to: "e2", label: "W1", side: 1 },
                        { id: "W2", kind: "resistance_wire", from: "f1", to: "f2", label: "W2", side: -1 }] } } },
    ohmmeter: { choices: {
      off: {},
      on: { points: { oa: [20.2, 0.7], so_a: [21.4, 0.7], o1: [22.6, 1.6], o2: [22.6, 4.4], o2b: [22.6, 5.3] },
            wires: [{ path: ["aE", "oa"] }, { path: ["o1", [22.6, 0.7], "so_a"], element: "OL1" },
                    { path: ["o2", "o2b", "bE"], element: "OL2" }],
            parts: [{ id: "SO", kind: "switch", from: "so_a", to: "oa", closed: true },
                    { id: "OM", kind: "ohmmeter", from: "o1", to: "o2" }] } } },
  },
  scale: { I: 3 },  // the screen's one fixed scale: 3 A (the supply's current limit) at the full width
  margin: 2.6,
};

// --- the rheostat bench: the supply, the switch, the rheostat by two or three terminals, the ammeter, the load and the
// voltmeter across it; the return lead below
export const LAYOUT_RHEO = {
  points: { p: [0, 0], sw1: [1.2, 0], sw2: [2.6, 0], ra: [5.2, 0.9], rb: [5.2, 5.3], rw: [6.8, 3.1], am1: [9.2, 0],
            am2: [11.2, 0], lt: [13.6, 0], l1: [13.6, 1.8], l2: [13.6, 4.8], lb: [13.6, 7], g0: [0, 7], vt: [18.4, 1.8],
            vb: [18.4, 4.8] },
  parts: [{ id: "PS", kind: "dc_source", from: "p", to: "g0", label: "U", side: -1 },
          { id: "S", kind: "switch", from: "sw1", to: "sw2", label: "S", side: -1 },
          { id: "AM", kind: "ammeter", from: "am1", to: "am2", side: -1, ends: ["mA", "COM"] },
          { id: "R1", kind: "resistor", from: "l1", to: "l2", label: "R", side: -1 },
          { id: "VM", kind: "voltmeter", from: "vt", to: "vb", side: 1 },
          { id: "gnd", kind: "ground", at: "g0" }],
  wires: [{ path: ["p", "sw1"] }, { path: ["sw2", [5.2, 0], "ra"] }, { path: ["am2", "lt", "l1"] },
          { path: ["lt", [18.4, 0], "vt"] }, { path: ["vb", [18.4, 7], "lb"] }, { path: ["l2", "lb"] }],
  netLabels: { p: "p", a: "lt", b: "lb" },
  // (review R-S4a V2: the rheostat 1.6 units from the supply piled the «0 A» labels of the supply and its sections)
  slots: {
    connection: { choices: {
      series: { wires: [{ path: ["rw", [6.8, 0], "am1"] }, { path: ["lb", "g0"], element: "LR", arrow: true }],
                parts: [{ id: "RH", kind: "rheostat", pins: { a: "ra", b: "rb", w: "rw" }, pos: 0.5, label: "RH", side: 1 }] },
      ends: { wires: [{ path: ["rb", [5.2, 6], [8.2, 6], [8.2, 0], "am1"] }, { path: ["lb", "g0"], element: "LR", arrow: true }],
              parts: [{ id: "RH", kind: "rheostat", pins: { a: "ra", b: "rb", w: "rw" }, pos: 0.5, label: "RH", side: 1 }] },
      divider: { points: { n0: [5.2, 7] },
                 wires: [{ path: ["rw", [6.8, 0], "am1"] }, { path: ["rb", "n0"] },
                         { path: ["lb", "n0"], element: "LB", arrow: true }, { path: ["n0", "g0"], element: "LR", arrow: true }],
                 parts: [{ id: "RH", kind: "rheostat", pins: { a: "ra", b: "rb", w: "rw" }, pos: 0.5, label: "RH", side: 1 }] } } },
  },
  scale: { I: 0.4 },
  margin: 2.4,
};

// on a narrow view (a phone) the bench left of the element widens a little (× 1.1: the supply's current and the
// element's name stand apart), the branches right of it between x = 12 and 18 come a little closer (× 0.9); with
// the ohmmeter (part 2) its branch moves further out (× 1.6) with room beyond it, so that the voltmeter's reading
// stands clear of the ohmmeter and the ohmmeter's own reading clear of the edge (measured at 390 px in Russian, the
// longer texts); the margin shrinks; the small currents of the meters across the element (the voltmeter's nanoamperes, the lifted ohmmeter's picoamperes) are not written
// there: their labels met the element's and the readings, nor the return lead's (the supply's and the switch's say
// it): it met the element's name (the wide bench writes them all); the parallel pair's two names (without the alloy,
// which the controls name) face each other in the gap and their currents look outwards (review R-S4a V2: on a phone
// the names, the ammeter's reading and the voltmeter's overlapped); the supply's own current label is left out (the
// switch's above it says the same), the ammeter's input texts too (the reading's unit and the controls name the input);
// on the rheostat bench the load's name stands on its right without its value (the controls name it), its current on
// the left in the free space, and the voltmeter's reading gets room at the edge
const QUIET = new Set(["OM", "OL1", "OL2", "SO"]);
function narrowLayout(L) {
  const ohm = L.parts.some((q) => q.id === "OM"), rheo = L.parts.some((q) => q.id === "RH");
  const pairP = L.parts.some((q) => q.id === "W2" && q.from === "f1");
  const sq = (x) => (x <= 12 ? 1.1 * x : 13.2 + (Math.min(x, 18) - 12) * 0.9 + Math.max(0, x - 18) * 1.6);
  // the parallel pair's second wire further left (x 7.2 → 6) and its upper branch lower (y 1.15 → 1.5), under the ammeter's
  // reading: the two wires' names then stand apart in the gap
  const move = (k, x, y) => (pairP && (k === "f1" || k === "f2" || x === 7.2) ? [6, y === 1.15 ? 1.5 : y]
    : pairP && k === "aE2" ? [x, 1.5] : [x, y]);
  const pts = Object.fromEntries(Object.entries(L.points).map(([k, [x0, y0]]) => { const [x, y] = move(k, x0, y0); return [k, [sq(x), y]]; }));
  const right = Math.max(...Object.values(pts).map(([x]) => x));
  if (ohm) pts.pad = [right + 4.6, 0];        // the ohmmeter's reading's room
  else if (rheo) pts.pad = [right + 3.6, 0];  // the voltmeter's reading's room
  const wires = L.wires.map((w) => ({ ...w, path: w.path.map((q) => (Array.isArray(q) ? (([x, y]) => [sq(x), y])(move("", q[0], q[1])) : q)),
                                      ...(QUIET.has(w.element) || w.element === "LR" ? { arrow: false } : {}) }));
  const parts = L.parts.map((q) => {
    if ((q.id === "VM" && q.from !== "v1") || QUIET.has(q.id) || q.id === "PS") return { ...q, arrow: false };
    if (q.id === "AM") return { ...q, ends: undefined };
    if (pairP && (q.id === "W1" || q.id === "W2")) return { ...q, side: q.id === "W1" ? -1 : 1, value: undefined };
    if (rheo && q.id === "R1") return { ...q, side: 1, value: undefined };
    return q;
  });
  return { ...L, points: pts, wires, parts, margin: Math.min(L.margin || 2.2, 2.2) };
}

let STYLE = false;
function addStyle() {
  if (STYLE) return;
  STYLE = true;
  document.head.append(el("style", {}, `
.s24-c { flex: 1; min-height: 0; display: flex; gap: 8px; }
@media (max-width: 999px) {
  .dm-stage:has(> .s24-c) { aspect-ratio: auto; max-height: none; }
  .dm-stage > div.s24-c { flex: none; min-height: 0; }
  .dm-stage:has(> .s24-c) > .dm-readouts { position: static; border: 0; border-top: 1px solid var(--line); border-radius: 0;
    margin: 0; opacity: 1; font-size: 12.5px; line-height: 1.25; padding: 3px 10px; gap: 1px 8px; max-height: 13vh;
    overflow-y: auto; }
}`));
}

// the plot: the run's samples to the moment shown, on the header's fixed axes
function createPlot() {
  const cv = el("canvas", { class: "s24-plot", role: "img", "aria-label": t("the plot of I(t) and T(t)") });
  const wrap = el("div", { class: "canvas-wrap", style: { flex: "1 1 0", minHeight: "90px" } }, cv);
  let S = [], n = 0, P = null, tNow = 0;
  new ResizeObserver(() => draw()).observe(cv);
  const NC = 5;  // t, the supply's current, the element's voltage, the element's temperature, the ammeter's display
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
    const left = 40, right = 40, top = 16, bot = 18;
    const pw = Math.max(20, W - left - right), ph = Math.max(20, H - top - bot);
    const t0 = 0, t1 = P.t_span, X = (x) => left + ((x - t0) / (t1 - t0)) * pw;
    const YI = (y) => top + ph - (y / P.I_max) * ph, YT = (y) => top + ph - ((y - 20) / (P.T_max - 20)) * ph;
    g.strokeStyle = muted; g.lineWidth = 1; g.strokeRect(left, top, pw, ph);
    const text = (s, x, y, align = "left", color = muted) => {
      g.fillStyle = color; g.textAlign = align; g.fillText(s, x, y);
      const w = g.measureText(s).width, x0 = align === "right" ? x - w : align === "center" ? x - w / 2 : x;
      labels.push({ text: s, x: x0, y: y - fs, w, h: fs + 2 });
      g.textAlign = "left";
    };
    const nice = (m) => { const e = Math.pow(10, Math.floor(Math.log10(m))); return [1, 2, 2.5, 5, 10].map((k) => k * e).find((s) => m / s <= 4) || 10 * e; };
    const sI = nice(P.I_max), sT = nice(P.T_max - 20), sX = nice(t1 - t0);
    for (let v = 0; v <= P.I_max + 1e-12; v += sI) { const y = YI(v); g.strokeStyle = "rgba(128,128,128,0.18)"; g.beginPath(); g.moveTo(left, y); g.lineTo(left + pw, y); g.stroke(); text(fmt(v, ".3g"), left - 4, y + fs / 2 - 1, "right"); }
    for (let v = 20; v <= P.T_max + 1e-9; v += sT) text(fmt(v, ".4g"), left + pw + 4, YT(v) + fs / 2 - 1, "left", "#e8590c");
    for (let v = 0; v <= t1 + 1e-12; v += sX) text(fmt(v, ".3g"), X(v), top + ph + fs + 3, "center");
    text(t("I, A"), left - 4, top - 3, "right", "#1c7ed6");
    text(t("T, °C"), left + pw + 4, top - 3, "left", "#e8590c");
    text(t("t, s"), left + pw - 2, top + ph - 4, "right");
    const trace = (col, Y, color, dash) => {
      g.strokeStyle = color; g.lineWidth = 1.6; g.setLineDash(dash || []); g.beginPath();
      let on = false;
      for (const r of S) {
        if (r[0] > tNow + 1e-9) break;
        const v = r[col];
        if (!Number.isFinite(v)) { on = false; continue; }
        const x = X(r[0]), y = Math.max(top, Math.min(top + ph, Y(v)));
        if (r[0] < t0 || r[0] > t1) { on = false; continue; }
        if (on) g.lineTo(x, y); else { g.moveTo(x, y); on = true; }
      }
      g.stroke(); g.setLineDash([]);
    };
    g.save(); g.beginPath(); g.rect(left, top - 1, pw, ph + 2); g.clip();
    trace(3, YT, "#e8590c");
    trace(1, YI, "#1c7ed6");
    trace(4, YI, "#2b8a3e", [5, 3]);
    g.restore();
    const xn = X(tNow);
    if (xn >= left && xn <= left + pw) { g.strokeStyle = ink; g.lineWidth = 1; g.beginPath(); g.moveTo(xn, top); g.lineTo(xn, top + ph); g.stroke(); }
    let lx = left + 4, ly = top + fs + 1;
    const leg = (s, color) => {  // a legend that does not fit the frame's width goes on to the next line
      if (lx > left + 4 && lx + g.measureText(s).width > left + pw - 4) { lx = left + 4; ly += fs + 2; }
      text(s, lx, ly, "left", color); lx += g.measureText(s).width + 10;
    };
    leg(t("current from the supply"), "#1c7ed6");
    if (S.some((r) => Number.isFinite(r[4]))) leg(t("ammeter's display (dashed)"), "#2b8a3e");
    leg(P.wire ? t("the wire's temperature") : t("the film's temperature"), "#e8590c");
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
  sch.el.style.minWidth = "240px"; sch.el.style.minHeight = "140px";
  const plot = createPlot();
  // the schematic above, the plot below it, at every width (the bench is wide and low: beside it the plot was a strip)
  const left = el("div", { class: "s24-left", style: { display: "flex", flexDirection: "column", flex: "1 1 62%", minWidth: "0", minHeight: "0" } }, sch.el);
  const right = el("div", { class: "s24-right", style: { display: "flex", flexDirection: "column", flex: "1 1 38%", minWidth: "0", minHeight: "0" } }, plot.el);
  const center = el("div", { class: "s24-c", style: { flexDirection: "column" } }, left, right);
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  let header = null, shown = null, narrow = false, phone = false, composed = null;
  const setBench = () => { if (composed) sch.setLayout(narrow ? narrowLayout(composed.L) : composed.L, composed.netlist); };
  const apply = () => {
    const hasPlot = on.plot && plot.count() > 0;
    plot.el.style.display = hasPlot ? "" : "none";
    right.style.display = hasPlot ? "" : "none";
    sch.setVoltages(on.voltages);
    const band = ctx.screen === "watch" && !phone ? WATCH_BAND : 0;
    center.style.paddingBottom = band ? `${band}px` : "";
    if (phone) {
      center.style.height = `${PHONE_SCH + (hasPlot ? PHONE_PLOT + 8 : 0)}px`;
      sch.el.style.height = `${PHONE_SCH}px`;
      plot.el.style.height = `${PHONE_PLOT}px`; plot.el.style.flex = "none";
      left.style.flex = "none"; right.style.flex = "none";
    } else {
      // the plot a fixed band under the bench, the bench the rest
      center.style.height = ""; sch.el.style.height = ""; plot.el.style.height = `${WIDE_PLOT}px`; plot.el.style.flex = "none";
      left.style.flex = "1 1 0"; right.style.flex = "none";
    }
  };
  new ResizeObserver(() => {
    const n = center.clientWidth < NARROW, ph = matchMedia("(max-width: 999px)").matches;
    if (n !== narrow || ph !== phone) { const re = n !== narrow; narrow = n; phone = ph; if (re) setBench(); apply(); }
  }).observe(center);
  phone = matchMedia("(max-width: 999px)").matches;
  apply();

  return {
    center,
    quantSafe: QUANT_SAFE,
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),  // i18n-msgids: "node voltages" "the plot of I(t) and T(t)"
    setOverlay(id, v) { on[id] = !!v; apply(); ctx.requestRender && ctx.requestRender(); },
    reset() { header = null; shown = null; composed = null; plot.reset(); apply(); },
    onHeader(h) {
      header = h;
      plot.reset();
      const c = h.circuit || {}, B = h.bench || {};
      const rheo = (c.slots || {}).connection !== undefined;
      const L = compose(rheo ? LAYOUT_RHEO : LAYOUT, c.slots || {});
      const relabel = (id, patch) => { const k = L.parts.findIndex((q) => q.id === id); if (k >= 0) L.parts[k] = { ...L.parts[k], ...patch }; };
      relabel("PS", { value: `${fmt(B.U, ".3g")} ${t("V")}` });
      for (const id of ["R1", "W1", "W2"]) relabel(id, { value: B.element });  // i18n-msgids: "10 Ω" "20 Ω" "47 Ω" "100 Ω" "CuNi 0.35 mm" "CuNi 0.5 mm" "CuNi 0.7 mm" "CuNi 1.0 mm" "CuZn 0.5 mm"
      relabel("AM", { ends: [B.input === "mA" ? "mA" : "A", "COM"] });
      if (rheo) relabel("RH", { pos: Number(B.x), value: "100 Ω" });
      composed = { L, netlist: c.netlist || null };
      setBench();
      const P = h.plot || {};
      plot.set({ t_span: P.t_span || 30, I_max: P.I_max || 3, T_max: P.T_max || 100, wire: !!P.wire });
      apply();
    },
    onMessage(meta, blobs) {
      if (meta.type === "samples" && blobs && blobs.s) { const was = plot.count(); plot.push(blobs.s); if (!was) apply(); }
    },
    snapshot() { return { n: plot.count() }; },
    restore(s) { plot.cut(s.n); apply(); },
    render(frame) {
      if (!header || !frame) return;
      shown = frame;
      const readings = { ...(frame.readings || {}) };
      if ((frame.blown || {}).AM && readings.AM !== undefined) readings.AM = `${readings.AM} · ${t("fuse open")}`;
      sch.setState({ i: frame.circuit.i, v: frame.circuit.v, lamps: {}, switches: frame.switches || {},
                     blown: frame.blown || {}, readings });
      plot.at(frame.circuit.t);
      center.__circuit = { t: frame.circuit.t, meas: frame.meas };
      sch.canvas.__layout = { schematic: true, w: sch.canvas.clientWidth, h: sch.canvas.clientHeight };
    },
    get shown() { return shown; },
  };
}

export { siText };
