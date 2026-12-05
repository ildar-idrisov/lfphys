// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// The tests' circuit (tests/site_worlds/s96_circuit_toy; EX3 step F-S, design
// lfphys/sources/explore_EX3_electricity_2026-11-29_design.md §1.4, §6): the bench drawn by the shared schematic
// (schematic.js) from its layout and the point's slots (the header's circuit.slots), checked against the netlist the
// world computed (circuit.netlist), every branch's current from the frame's circuit state; the oscilloscope
// (scope.js) fed the world's `scope` samples, its cursor at the moment shown; the «inside the wire» window of the
// electrons at the positions the world computed. Side by side when the view is wide, the scope below the schematic
// when it is narrow (a phone, where the «inside the wire» window is not shown). Drawing only: every number is the run's.
import { t } from "/static/js/i18n.js";
import { el } from "/static/js/ui.js";
import { compose, createSchematic, createWireWindow } from "/static/js/schematic.js";
import { createScope } from "/static/js/scope.js";

// the overlays it can toggle (registry.view_declarations reads the ids)
export const OVERLAYS = [
  { id: "voltages", label: "node voltages", default: false },
  { id: "electrons", label: "inside the wire (wide screens)", default: true },
];

// the bench: a supply, a switch, the ammeter's two places, the element's two kinds, a voltmeter (grid units, y down)
export const LAYOUT = {
  points: { p: [0, 0], a: [2.4, 0], m: [3, 0], n: [5, 0], b: [6, 0], bm: [9.5, 0], b3: [13, 0], c: [6, 2],
            g0: [0, 4], g1: [6, 4], gm: [9.5, 4], g3: [13, 4] },
  parts: [{ id: "B", kind: "dc_source", from: "p", to: "g0", label: "U", side: -1 },
          { id: "S", kind: "switch", from: "p", to: "a", closed: true, label: "S" },
          { id: "V", kind: "voltmeter", from: "b3", to: "g3", side: -1 },
          { id: "gnd", kind: "ground", at: "g0" }],
  wires: [{ path: ["a", "m"] }, { path: ["n", "b"] }, { path: ["b", "bm"] }, { path: ["bm", "b3"] },
          { path: ["g0", "g1"] }, { path: ["g1", "gm"] }, { path: ["gm", "g3"] }],
  probes: [{ id: "CH1", at: "p", color: "#e0b000" }],
  netLabels: { p: "p", b: "bm", "0": "g1" },
  slots: {
    ammeter: { choices: {
      series: { parts: [{ id: "A", kind: "ammeter", from: "m", to: "n" }], netLabels: { a: "a" } },
      across: { wires: [{ path: ["m", "n"], arrow: true, id: "jumper" }], parts: [{ id: "A", kind: "ammeter", from: "bm", to: "gm", side: -1 }] } } },
    element: { choices: {
      rc: { parts: [{ id: "R", kind: "resistor", from: "b", to: "c", label: "R", value: "1 kΩ", side: -1 },  // i18n-msgids: "1 kΩ" "1000 µF" (the schematic writes them by t())
                    { id: "C", kind: "capacitor_polar", from: "c", to: "g1", label: "C", value: "1000 µF", side: -1 }],
            probes: [{ id: "CH2", at: "c", color: "#1098ad" }], netLabels: { c: "c" } },
      lamp: { parts: [{ id: "L", kind: "lamp", from: "b", to: "g1", label: "L", side: -1 }],
              probes: [{ id: "CH2", at: "b", color: "#1098ad" }] } } },
  },
  scale: { I: 1 },  // the screen's one fixed scale: 1 A at the full width
  margin: 2.6,  // room for the values beside the voltmeter
};

export function createView(ctx) {
  const sch = createSchematic({ title: t("The bench") });
  const scope = createScope({
    channels: [{ id: "CH1", label: "CH1", perDiv: 1, offsetDiv: -3, probe: "1:1" },
               { id: "CH2", label: "CH2", perDiv: 1, offsetDiv: -3, probe: "1:1" }],
    timeDiv: 0.2, t0: 0, mode: "sweep", title: t("Oscilloscope") });
  const wire = createWireWindow({ title: t("Inside the wire: the electrons' drift alone (each one's own motion, at 1570 km/s in random directions, is not drawn)") });
  const left = el("div", { class: "ct-left", style: { display: "flex", flexDirection: "column", flex: "1 1 55%", minWidth: "0", minHeight: "0" } }, sch.el, wire.el);
  const right = el("div", { class: "ct-right", style: { display: "flex", flexDirection: "column", flex: "1 1 45%", minWidth: "0", minHeight: "0" } }, scope.el);
  const center = el("div", { class: "ct-view", style: { flex: 1, minHeight: "0", display: "flex", gap: "8px" } }, left, right);
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  let header = null, shown = null;
  // the narrow view (a phone): the scope below the schematic, the «inside the wire» window not shown (design §6,
  // «Phone»: it does not fit beside them in the sticky view; the overlay's box says so)
  let narrow = false;
  new ResizeObserver(() => {
    const n = center.clientWidth < 640;
    center.style.flexDirection = n ? "column" : "row";
    if (n !== narrow) { narrow = n; apply(); }
  }).observe(center);
  const apply = () => { wire.el.style.display = on.electrons && !narrow ? "" : "none"; sch.setVoltages(on.voltages); };
  apply();

  return {
    center,
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),  // i18n-msgids: "node voltages" "inside the wire (wide screens)"
    setOverlay(id, v) { on[id] = !!v; apply(); ctx.requestRender && ctx.requestRender(); },
    reset() { header = null; scope.reset(); },
    onHeader(h) {
      header = h;
      scope.reset();
      const c = h.circuit || {};
      sch.setLayout(compose(LAYOUT, c.slots || {}), c.netlist || null);
    },
    onMessage(meta, blobs) {
      if (meta.type === "scope" && blobs && blobs.s) scope.push(blobs.s, 3);
    },
    render(frame, tt) {
      if (!header || !frame) return;
      shown = frame;
      sch.setState({ i: frame.circuit.i, v: frame.circuit.v, lamps: frame.lamps || {}, switches: frame.switches || {} });
      scope.render(frame.circuit.t ?? tt);
      if (on.electrons && frame.wire) wire.set(frame.wire);
      center.__circuit = { t: frame.circuit.t, meas: frame.meas };
    },
    get shown() { return shown; },
  };
}
