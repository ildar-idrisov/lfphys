// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S25's view (EX4 design lfphys/sources/explore_EX4_2026-12-07_design.md §4.2, §5; step W25): the bench drawn by the
// shared schematic (player/js/schematic.js) from its layout and the point's slots (the header's circuit.slots: the main
// line's ammeter, the connection with an ammeter in a branch, the voltmeter's place), checked against the netlist the
// world computed (circuit.netlist), every branch's current and direction from the frame's circuit state, the meters
// where the slots put them with what their displays show. Drawing only: every number is the run's.
import { t } from "/static/js/i18n.js";
import { el, fmt } from "/static/js/ui.js";
import { compose, createSchematic, siText } from "/static/js/schematic.js";

// the overlays it can toggle (registry.view_declarations reads the ids)
export const OVERLAYS = [
  { id: "voltages", label: "node voltages", default: false },
];
export const QUANT_SAFE = {};

// a phone's stage stays at the top of the page while the controls scroll under it (demo.css): the schematic and the
// readouts together leave the controls room (W46's browser checks of 2026-12-09)
const PHONE_SCH = 190;
const WATCH_BAND = 150;  // px under the view in Watch on a wide screen: the caption's place

// a branch of a parallel group at x: its junction on the top rail, the ammeter's gap, the resistor, its foot on the
// bottom rail; `v` and `w` are the points a voltmeter across the resistor joins (its top and its foot). side: where
// the resistor's name is written (its current on the other side), away from a voltmeter beside it
const BR = (k, x) => ({
  [`t${k}`]: [x, 0], [`a${k}1`]: [x, 0.7], [`a${k}2`]: [x, 2.1], [`r${k}v`]: [x, 2.5], [`r${k}t`]: [x, 3.0],
  [`r${k}b`]: [x, 5.2], [`r${k}w`]: [x, 5.9], [`b${k}`]: [x, 7],
});
function branch(k, withAm, side) {
  const wires = withAm ? [{ path: [`t${k}`, `a${k}1`] }, { path: [`a${k}2`, `r${k}v`, `r${k}t`] }]
    : [{ path: [`t${k}`, `r${k}v`, `r${k}t`] }];
  wires.push({ path: [`r${k}b`, `r${k}w`, `b${k}`] });
  const parts = [{ id: `R${k}`, kind: "resistor", from: `r${k}t`, to: `r${k}b`, label: `R${k}`, side }];
  if (withAm) parts.push({ id: "AM", kind: "ammeter", from: `a${k}1`, to: `a${k}2`, side });
  return { wires, parts, netLabels: withAm ? { [`x${k}`]: `r${k}v` } : {} };
}
const merge = (...xs) => xs.reduce((a, b) => ({
  points: { ...(a.points || {}), ...(b.points || {}) }, wires: [...(a.wires || []), ...(b.wires || [])],
  parts: [...(a.parts || []), ...(b.parts || [])], netLabels: { ...(a.netLabels || {}), ...(b.netLabels || {}) },
}), {});

// the parallel group: R1 at x = 10, R2 at x = 14 between the rails of a and b (the voltmeter across R1 left of it,
// across R2 right of it, across the whole left of the group)
const parallel = (am) => merge({ points: { ...BR(1, 10), ...BR(2, 14) },
  wires: [{ path: ["aT", "t1"] }, { path: ["t1", "t2"] }, { path: ["b2", "b1"] }, { path: ["b1", "bB"] }] },
branch(1, am === "R1", 1), branch(2, am === "R2", -1));
// the mixed connection: R1 on the top line, then R2 (x = 10) ∥ R3 (x = 14) between the rails of m and b
const mixed = (am) => merge({ points: { r1l: [7, 0], r1r: [8.6, 0], mT: [9.4, 0], ...BR(2, 10), ...BR(3, 14) },
  wires: [{ path: ["aT", "r1l"] }, { path: ["r1r", "mT"] }, { path: ["mT", "t2"] }, { path: ["t2", "t3"] },
          { path: ["b3", "b2"] }, { path: ["b2", "bB"] }],
  parts: [{ id: "R1", kind: "resistor", from: "r1l", to: "r1r", label: "R1", side: 1 }], netLabels: { m: "mT" } },
branch(2, am === "R2", 1), branch(3, am === "R3", -1));
// a voltmeter drawn upright at x between y0 and y1, its leads from the points `from` and `to` along the given corners;
// side: its reading's side (1 right, -1 left)
const vmUp = (x, y0, y1, from, to, c0, c1, side = 1) => ({ points: { vt: [x, y0], vb: [x, y1] },
  wires: [{ path: [from, ...c0, "vt"] }, { path: ["vb", ...c1, to] }],
  parts: [{ id: "VM", kind: "voltmeter", from: "vt", to: "vb", side }] });
// the voltmeter across the whole connection, left of a parallel group, from a's corner and to b's
const vmAllLeft = vmUp(4, 2.6, 4.6, "aT", "bB", [[6, 1.4], [4, 1.4]], [[4, 6], [6, 6]], -1);

// the bench (grid units, y down): the supply on the left, the switch and the main line's ammeter on the top, the
// connection right of them, the voltmeter beside its place, the return lead below
export const LAYOUT = {
  points: { p: [0, 0], sw1: [1.2, 0], sw2: [2.6, 0], m1: [3.3, 0], m2: [5.1, 0], aT: [6, 0], g0: [0, 7], bB: [6, 7] },
  parts: [{ id: "PS", kind: "dc_source", from: "p", to: "g0", label: "U", side: -1 },
          { id: "S", kind: "switch", from: "sw1", to: "sw2", label: "S", side: -1 },
          { id: "gnd", kind: "ground", at: "g0" }],
  wires: [{ path: ["p", "sw1"] }, { path: ["sw2", "m1"] }, { path: ["m2", "aT"] },
          { path: ["bB", "g0"], element: "W2", arrow: true }],
  netLabels: { p: "p", a: "aT", b: "bB" },
  slots: {
    main: { choices: {
      on: { parts: [{ id: "AM", kind: "ammeter", from: "m1", to: "m2", side: -1 }], netLabels: { s: "m1" } },
      off: { wires: [{ path: ["m1", "m2"] }] } } },
    net: { choices: {
      series: { points: { sA: [9, 0.5], r1t: [9, 1.0], r1b: [9, 3.0], mid: [9, 3.5], r2t: [9, 4.0], r2b: [9, 6.0], sB: [9, 6.5] },
                wires: [{ path: ["aT", [9, 0], "sA"] }, { path: ["sA", "r1t"] }, { path: ["r1b", "mid"] }, { path: ["mid", "r2t"] },
                        { path: ["r2b", "sB"] }, { path: ["sB", [9, 7], "bB"] }],
                parts: [{ id: "R1", kind: "resistor", from: "r1t", to: "r1b", label: "R1", side: -1 },
                        { id: "R2", kind: "resistor", from: "r2t", to: "r2b", label: "R2", side: -1 }],
                netLabels: { m: "mid" } },
      parallel_none: parallel("none"), parallel_R1: parallel("R1"), parallel_R2: parallel("R2"),
      mixed_none: mixed("none"), mixed_R2: mixed("R2"), mixed_R3: mixed("R3") } },
    vm: { choices: {
      series_R1: vmUp(13.2, 1.0, 3.0, "sA", "mid", [[13.2, 0.5]], [[13.2, 3.5]]),
      series_R2: vmUp(13.2, 4.0, 6.0, "mid", "sB", [[13.2, 3.5]], [[13.2, 6.5]]),
      series_all: vmUp(15.4, 2.5, 4.5, "sA", "sB", [[15.4, 0.5]], [[15.4, 6.5]]),
      series_none: {},
      parallel_R1: vmUp(6.2, 3.0, 5.2, "r1v", "r1w", [[6.2, 2.5]], [[6.2, 5.9]], -1),
      parallel_R2: vmUp(17.8, 3.0, 5.2, "r2v", "r2w", [[17.8, 2.5]], [[17.8, 5.9]]),
      parallel_all: vmAllLeft,
      parallel_none: {},
      mixed_R1: { points: { vl: [7, -1.4], vr: [8.6, -1.4] },
                  wires: [{ path: ["aT", [6, -1.4], "vl"] }, { path: ["vr", [9.4, -1.4], "mT"] }],
                  parts: [{ id: "VM", kind: "voltmeter", from: "vl", to: "vr", side: -1 }] },
      mixed_R2: vmUp(6.2, 3.0, 5.2, "r2v", "r2w", [[6.2, 2.5]], [[6.2, 5.9]], -1),
      mixed_R3: vmUp(17.8, 3.0, 5.2, "r3v", "r3w", [[17.8, 2.5]], [[17.8, 5.9]]),
      mixed_all: vmAllLeft,
      mixed_none: {} } },
  },
  scale: { I: 0.5 },  // the screen's one fixed scale: 0.5 A at the full width (the 10 Ω pair in parallel on 3 V: 0.45 A)
  margin: 1.6,
};

// a narrow view (a phone, review R-S4a V2: «R2 20 Ω» and «R3 47 Ω» printed over each other between the mixed bench's
// branches, the voltmeter's reading on the supply's current): the resistors by their designators alone (their values
// are the «Resistors» control's and the header's), the voltmeter's own current (nanoamperes) not written, the voltmeter
// across a whole parallel group with its reading on the group's side (away from the supply's current)
const NARROW = 640;
export function narrowLayout(L) {
  const parts = L.parts.map((q) => {
    if (q.kind === "resistor") return { ...q, value: undefined };
    if (q.id === "VM") return { ...q, arrow: false, ...(q.from === "vt" && L.points.vt && L.points.vt[0] === 4 ? { side: 1 } : {}) };
    return q;
  });
  return { ...L, parts, margin: 1.2 };
}

let STYLE = false;
function addStyle() {
  if (STYLE) return;
  STYLE = true;
  document.head.append(el("style", {}, `
.s25-c { flex: 1; min-height: 0; display: flex; }
@media (max-width: 999px) {
  .dm-stage:has(> .s25-c) { aspect-ratio: auto; max-height: none; }
  .dm-stage > div.s25-c { flex: none; min-height: 0; }
  .dm-stage:has(> .s25-c) > .dm-readouts { position: static; border: 0; border-top: 1px solid var(--line); border-radius: 0;
    margin: 0; opacity: 1; font-size: 12.5px; line-height: 1.25; padding: 3px 10px; gap: 1px 8px; max-height: 13vh;
    overflow-y: auto; }
}`));
}

export function createView(ctx) {
  addStyle();
  const sch = createSchematic({ title: t("The bench") });
  // never a sliver of a canvas (schematic.js draws a part's body with a negative radius below about 1.3 px per unit)
  sch.el.style.minWidth = "240px"; sch.el.style.minHeight = "160px"; sch.el.style.flex = "1 1 auto";
  const center = el("div", { class: "s25-c" }, sch.el);
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  let header = null, shown = null, phone = false, narrow = false, composed = null;
  const setBench = () => { if (composed) sch.setLayout(narrow ? narrowLayout(composed.L) : composed.L, composed.netlist); };
  const apply = () => {
    sch.setVoltages(on.voltages);
    const band = ctx.screen === "watch" && !phone ? WATCH_BAND : 0;
    center.style.paddingBottom = band ? `${band}px` : "";
    if (phone) { center.style.height = `${PHONE_SCH}px`; sch.el.style.height = `${PHONE_SCH}px`; }
    else { center.style.height = ""; sch.el.style.height = ""; }
  };
  new ResizeObserver(() => {
    const ph = matchMedia("(max-width: 999px)").matches, n = center.clientWidth < NARROW;
    if (n !== narrow) { narrow = n; setBench(); ctx.requestRender && ctx.requestRender(); }
    if (ph !== phone) { phone = ph; apply(); }
  }).observe(center);
  phone = matchMedia("(max-width: 999px)").matches;
  apply();

  return {
    center,
    quantSafe: QUANT_SAFE,
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),  // i18n-msgids: "node voltages"
    setOverlay(id, v) { on[id] = !!v; apply(); ctx.requestRender && ctx.requestRender(); },
    reset() { header = null; shown = null; composed = null; apply(); },
    onHeader(h) {
      header = h;
      const c = h.circuit || {}, B = h.bench || {};
      const L = compose(LAYOUT, c.slots || {});
      L.parts = L.parts.map((q) => {
        if (q.id === "PS") return { ...q, value: `${fmt(B.U, ".3g")} ${t("V")}` };
        if ((B.marks || {})[q.id]) return { ...q, value: B.marks[q.id] };
        return q;
      });
      composed = { L, netlist: c.netlist || null };
      narrow = center.clientWidth > 0 && center.clientWidth < NARROW;
      setBench();
      apply();
    },
    onMessage() {},
    render(frame) {
      if (!header || !frame) return;
      shown = frame;
      sch.setState({ i: frame.circuit.i, v: frame.circuit.v, lamps: {}, switches: frame.switches || {}, blown: {},
                     readings: frame.readings || {} });
      center.__circuit = { t: frame.circuit.t, meas: frame.meas };
      sch.canvas.__layout = { schematic: true, w: sch.canvas.clientWidth, h: sch.canvas.clientHeight };
    },
    get shown() { return shown; },
  };
}

export { siText };
