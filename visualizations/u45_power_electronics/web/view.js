// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// u45: a transformer, an inverter and AN201709's phase-shifted full bridge (EX3 electricity design
// lfphys/sources/explore_EX3_electricity_2026-11-29_design.md §4.1, §6). Drawing only: every number is the run's.
//  - the bench drawn by the shared schematic (schematic.js) from the layout of the point's mode (header.mode:
//    transformer, lcr, inverter, psfb) and its slots, checked against the netlist the world computed (header.circuit),
//    each element's current from the frame's circuit state;
//  - oscilloscope panels (scope.js) fed the point's computed traces (header blobs `trace`, `zoom`, `period`; the frame's
//    `lead` and `lag` windows of the soft-switching screen), on scales set once per point from its header (no autoscale
//    between frames); the inverter's spectrum as bars (header blob `spec`, harmonics of 50 Hz).
// Side by side when the view is wide; one column below 760 px, the schematic over the scopes (a phone shows the main
// scope and the schematic; the extra panels are overlays). canvas.__layout (the scopes' and the schematic's boxes) for
// tests/u45_screens.mjs.
import { t } from "/static/js/i18n.js";
import { el, fresh2d } from "/static/js/ui.js";
import { compose, createSchematic } from "/static/js/schematic.js";
import { createScope } from "/static/js/scope.js";

// the overlays it can toggle (registry.view_declarations reads the ids)
export const OVERLAYS = [
  { id: "voltages", label: "node voltages", default: false },
  { id: "panels", label: "currents, spectrum and the period (wide screens)", default: true },
];

// --- the benches' layouts (grid units, y down) ------------------------------------------------------------------------
const TRANSFORMER = {
  points: { gp: [0, 0], ptop: [2, 0], pa: [4, 0], g0: [0, 4], pbot: [2, 4], pb: [4, 4], pv1: [2, 1], pv0: [2, 3],
            sa: [6, 0], sb: [6, 4], stop: [8, 0], sv: [10, 0], sv1: [10, 1], sv0: [10, 3], s0: [10, 4], sg: [8, 4] },
  parts: [{ id: "G", kind: "ac_source", from: "gp", to: "g0", label: "G", side: -1 },
          { id: "P1", kind: "voltmeter", from: "pv1", to: "pv0", label: "CH1" },
          { id: "TX", kind: "transformer", pins: { a1: "pa", b1: "pb", a2: "sa", b2: "sb" }, label: "T1" },
          { id: "P2", kind: "voltmeter", from: "sv1", to: "sv0", label: "CH2" },
          { id: "gnd", kind: "ground", at: "g0" }, { id: "gnd2", kind: "ground", at: "sg" }],
  wires: [{ path: ["gp", "ptop"] }, { path: ["ptop", "pa"] }, { path: ["pv1", "ptop"] }, { path: ["g0", "pbot"] },
          { path: ["pbot", "pb"] }, { path: ["pv0", "pbot"] }, { path: ["sa", "stop"] }, { path: ["stop", "sv"] },
          { path: ["sv", "sv1"] }, { path: ["sb", "sg"] }, { path: ["sg", "s0"] }, { path: ["s0", "sv0"] }],
  netLabels: { p: "ptop", s: "stop" },
  slots: {
    secondary: { choices: {
      open: {},
      r1: { points: { r1a: [8, 1], r1b: [8, 3] }, parts: [{ id: "RL", kind: "resistor", from: "r1a", to: "r1b", label: "R", value: "1 Ω", side: -1 }],  // i18n-msgids: "1 Ω"
            wires: [{ path: ["stop", "r1a"] }, { path: ["r1b", "sg"] }] },
      short: { points: { r1a: [8, 1], r1b: [8, 3] }, parts: [{ id: "RL", kind: "resistor", from: "r1a", to: "r1b", label: "R", value: "1 µΩ", side: -1 }],  // i18n-msgids: "1 µΩ"
               wires: [{ path: ["stop", "r1a"] }, { path: ["r1b", "sg"] }] } } },
  },
  scale: { I: 1 }, margin: 1.6,
};

const LCR = {
  points: { gp: [0, 0], wtop: [2, 0], w: [4, 0], g0: [0, 5], m: [4, 3], mb: [4, 3.6], mr: [4, 5.4], gm: [4, 6.2],
            wv1: [2, 1], wv0: [2, 2.6], wb: [2, 3.6], mv: [6.2, 3], mv1: [6.2, 3.6], mv0: [6.2, 5.4],
            xa: [5.6, 0], xb: [5.6, 2.2], xt: [8.4, 0], xv1: [8.4, 1], xv0: [8.4, 2.6], xg: [5.6, 4] },
  parts: [{ id: "G", kind: "ac_source", from: "gp", to: "g0", label: "G", side: -1 },
          { id: "P1", kind: "voltmeter", from: "wv1", to: "wv0", label: "CH1" },
          { id: "TX", kind: "transformer", pins: { a1: "w", b1: "m", a2: "xa", b2: "xb" }, label: "T1" },
          { id: "RS", kind: "resistor", from: "mb", to: "mr", label: "Rs", value: "10 Ω" },  // i18n-msgids: "10 Ω"
          { id: "P2", kind: "voltmeter", from: "mv1", to: "mv0", label: "CH2" },
          { id: "P3", kind: "voltmeter", from: "xv1", to: "xv0", label: "" },
          { id: "gnd", kind: "ground", at: "g0" }, { id: "gnd2", kind: "ground", at: "gm" }, { id: "gnd3", kind: "ground", at: "xg" },
          { id: "gnd4", kind: "ground", at: "wb" }],
  wires: [{ path: ["gp", "wtop"] }, { path: ["wtop", "w"] }, { path: ["wv1", "wtop"] }, { path: ["wv0", "wb"] },
          { path: ["m", "mb"] }, { path: ["mr", "gm"] }, { path: ["m", "mv"] }, { path: ["mv", "mv1"] }, { path: ["mv0", [6.2, 6.2], "gm"] },
          { path: ["xa", "xt"] }, { path: ["xt", "xv1"] }, { path: ["xb", "xg"] }, { path: ["xv0", [8.4, 4], "xg"] }],
  netLabels: { w: "wtop", m: "mv", x: "xt" },
  slots: { other: { choices: {
    open: {},
    short: { points: { k1: [7.2, 0.6], k2: [7.2, 1.8] }, parts: [{ id: "RX", kind: "resistor", from: "k1", to: "k2", label: "", value: "1 µΩ" }],
             wires: [{ path: ["xt", [7.2, 0], "k1"] }, { path: ["k2", [7.2, 2.2], "xb"] }] } } } },
  scale: { I: 0.1 }, margin: 1.6,
};

const INVERTER = {
  points: { vt: [-1.8, 0], vb: [-1.8, 6], ct: [1.4, 0], cb: [1.4, 6], qad: [4, 0], a: [4, 3], qbs: [4, 6], gA: [3, 1.5], gB: [3, 4.5],
            qcd: [11.8, 0], c: [11.8, 3], qds: [11.8, 6], gC: [10.8, 1.5], gD: [10.8, 4.5], aout: [5, 3], o: [6.4, 3],
            cfa: [7, 1.3], cfb: [8.6, 1.3], rla: [7, 4.7], rlb: [8.6, 4.7], cn: [8.9, 3], gnd: [6, 6] },
  parts: [{ id: "VB", kind: "dc_source", from: "vt", to: "vb", value: "400 V", side: -1 },
          { id: "CB", kind: "capacitor", from: "ct", to: "cb", label: "Cb", side: 1, arrow: false },
          { id: "QA", kind: "mosfet", pins: { d: "qad", g: "gA", s: "a" }, label: "QA" },
          { id: "QB", kind: "mosfet", pins: { d: "a", g: "gB", s: "qbs" }, label: "QB" },
          { id: "QC", kind: "mosfet", pins: { d: "qcd", g: "gC", s: "c" }, label: "QC" },
          { id: "QD", kind: "mosfet", pins: { d: "c", g: "gD", s: "qds" }, label: "QD" },
          { id: "LF", kind: "inductor", from: "aout", to: "o", label: "Lf", value: "5 mH" },  // i18n-msgids: "5 mH"
          { id: "CF", kind: "capacitor", from: "cfa", to: "cfb", label: "Cf", value: "10 µF" },  // i18n-msgids: "10 µF"
          { id: "RL", kind: "resistor", from: "rla", to: "rlb", label: "R", value: "51.2 Ω" },  // i18n-msgids: "51.2 Ω"
          { id: "gnd0", kind: "ground", at: "gnd" }],
  wires: [{ path: ["vt", "ct"] }, { path: ["ct", "qad"] }, { path: ["qad", "qcd"] }, { path: ["vb", "cb"] }, { path: ["cb", "qbs"] },
          { path: ["qbs", "gnd"] }, { path: ["gnd", "qds"] }, { path: ["a", "aout"] }, { path: ["o", [6.4, 1.3], "cfa"] },
          { path: ["o", [6.4, 4.7], "rla"] }, { path: ["cfb", [8.9, 1.3], "cn"] }, { path: ["rlb", [8.9, 4.7], "cn"] },
          { path: ["cn", "c"] }],
  netLabels: { bus: "ct", a: "a", o: "o", c: "c" },
  scale: { I: 10 }, margin: 1.4,
};

// the converter as AN201709's Fig. 84 wires it: the primary from a to the clamp node r, the resonant inductor from r to
// c, the clamp diodes D2, D3 from r to the rails; without the resonant inductor (the slot «bridge» cfd7_none) r is c
const PSFB_R = {
  points: { lr1: [11, 4.6], r1: [11, 6.6], rr: [12.2, 6.6], d2a: [12.8, 6.6], d2k: [12.8, 0], d3a: [12.2, 8] },
  parts: [{ id: "D2", kind: "diode", from: "d2a", to: "d2k", label: "D2", side: 1 },
          { id: "D3", kind: "diode", from: "d3a", to: "rr", label: "D3", side: -1 }],
  wires: [{ path: ["r1", "rr"] }, { path: ["rr", "d2a"] }, { path: ["d2a", [13.5, 6.6], "tb1"] }, { path: ["qcd", "d2k"] }],
};
const PSFB = {
  points: { vt: [-1.8, 0], vb: [-1.8, 8], ct0: [1.6, 0], cb0: [1.6, 8], qad: [4, 0], a: [4, 4], qbs: [4, 8], gA: [2.8, 2],
            gB: [2.8, 6], qcd: [8.6, 0], c: [8.6, 4], qds: [8.6, 8], gC: [9.8, 2], gD: [9.8, 6],
            ga_s: [2.8, 4], gb_s: [2.8, 8], gc_s: [9.8, 4], gd_s: [9.8, 8],
            ta1: [13.5, 2], tb1: [13.5, 6], s1: [15, 2], ct: [15, 4], s2: [15, 6],
            sr1t: [17, 2.6], sr1b: [17, 8], sr2t: [18.4, 6.4], sr2b: [18.4, 8], ctr: [19.6, 4], o: [21.6, 4],
            cot: [21.6, 4.8], cob: [21.6, 8], rlt: [25.6, 4.8], rlb: [25.6, 8], gnd: [6, 8], ...PSFB_R.points },
  parts: [{ id: "VB", kind: "dc_source", from: "vt", to: "vb", value: "400 V", side: 1 },
          { id: "CB", kind: "capacitor", from: "ct0", to: "cb0", label: "Cb", side: 1 },
          { id: "QA", kind: "mosfet", pins: { d: "qad", g: "gA", s: "a" }, label: "QA" },
          { id: "QB", kind: "mosfet", pins: { d: "a", g: "gB", s: "qbs" }, label: "QB" },
          { id: "QC", kind: "mosfet", pins: { d: "qcd", g: "gC", s: "c" }, label: "QC" },
          { id: "QD", kind: "mosfet", pins: { d: "c", g: "gD", s: "qds" }, label: "QD" },
          { id: "GA", kind: "box", from: "gA", to: "ga_s", label: "", arrow: false }, { id: "GB", kind: "box", from: "gB", to: "gb_s", label: "", arrow: false },
          { id: "GC", kind: "box", from: "gC", to: "gc_s", label: "", arrow: false }, { id: "GD", kind: "box", from: "gD", to: "gd_s", label: "", arrow: false },
          { id: "TX", kind: "transformer", pins: { a1: "ta1", b1: "tb1", a2: "s1", b2: "ct" }, label: "T1" },
          { id: "TX.s2", kind: "inductor", from: "ct", to: "s2", label: "", arrow: false },
          { id: "SR1", kind: "box", from: "sr1t", to: "sr1b", label: "SR1" }, { id: "SR2", kind: "box", from: "sr2t", to: "sr2b", label: "SR2" },
          { id: "LO", kind: "inductor", from: "ctr", to: "o", label: "Lo" },
          { id: "CO", kind: "capacitor_polar", from: "cot", to: "cob", label: "Co", value: "13.2 mF" },  // i18n-msgids: "13.2 mF"
          { id: "RL", kind: "resistor", from: "rlt", to: "rlb", label: "R", side: -1 },
          { id: "gnd0", kind: "ground", at: "gnd" }, ...PSFB_R.parts],
  wires: [
    { path: ["vt", "ct0"] }, { path: ["ct0", "qad"] }, { path: ["qad", "qcd"] }, { path: ["vb", "cb0"] }, { path: ["cb0", "gb_s"] },
    { path: ["gb_s", "qbs"] }, { path: ["qbs", "gnd"] }, { path: ["gnd", "qds"] }, { path: ["qds", "gd_s"] },
    { path: ["ga_s", "a"] }, { path: ["gc_s", "c"] },
    { path: ["a", [5.2, 4], [5.2, 1], [13.5, 1], "ta1"] }, { path: ["c", [11, 4], "lr1"] },
    { path: ["s1", [17, 2], "sr1t"] }, { path: ["s2", [18.4, 6], "sr2t"] }, { path: ["ct", "ctr"] }, { path: ["o", "cot"] },
    { path: ["o", [25.6, 4], "rlt"] }, { path: ["sr1b", "sr2b"] }, { path: ["sr2b", "cob"] }, { path: ["cob", "rlb"] },
    { path: ["gd_s", "d3a"] }, { path: ["d3a", "sr1b"] }, ...PSFB_R.wires],
  slots: { bridge: { default: "cfd7_lr", choices: {
    cfd7_lr: { parts: [{ id: "LR", kind: "inductor", from: "r1", to: "lr1", label: "Lr", value: "21 µH", side: -1 }],  // i18n-msgids: "21 µH"
               netLabels: { r: "rr" } },
    p7_lr: { parts: [{ id: "LR", kind: "inductor", from: "r1", to: "lr1", label: "Lr", value: "21 µH", side: -1 }],
             netLabels: { r: "rr" } },
    cfd7_none: { wires: [{ path: ["lr1", "r1"] }] } } } },
  netLabels: { bus: "ct0", a: "a", c: "c", ct: "ct", o: "o" },
  scale: { I: 70 }, margin: 1.4,
};

export const LAYOUTS = { transformer: TRANSFORMER, lcr: LCR, inverter: INVERTER, psfb: PSFB };

// the smallest 1, 2 or 5 × 10ⁿ per division that holds |x| within 4 divisions (a scale set once per point)
function perDiv(peak) {
  const x = Math.max(Math.abs(peak), 1e-12) / 4, e = Math.floor(Math.log10(x));
  for (const m of [1, 2, 5, 10]) if (m * 10 ** e >= x * (1 - 1e-12)) return m * 10 ** e;
  return 10 ** (e + 1);
}

export function createView(ctx) {
  const sch = createSchematic({ title: t("The bench") });
  const box = (c) => el("div", { style: { display: "flex", flexDirection: "column", minHeight: "0", flex: "1 1 0px" } }, c);
  const left = el("div", { class: "u45-left", style: { display: "flex", flexDirection: "column", flex: "1 1 58%", minWidth: "0", minHeight: "0", overflow: "hidden" } }, sch.el);
  // the scope's readout line wraps within the column (a phone's 390 px would otherwise scroll sideways)
  const right = el("div", { class: "u45-right", style: { display: "flex", flexDirection: "column", flex: "1 1 42%", minWidth: "0", minHeight: "0", gap: "4px", alignSelf: "stretch", overflowWrap: "anywhere", overflow: "hidden" } });
  const center = el("div", { class: "u45-view", style: { flex: "1 1 auto", minHeight: "0", height: "100%", display: "flex", gap: "8px" } }, left, right);
  const spec = el("canvas", { class: "u45-spec", role: "img", "aria-label": t("Spectrum of the output") });
  const specBox = el("div", { class: "canvas-wrap", style: { flex: "1 1 0", minHeight: "80px" } }, spec);
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  let header = null, mode = null, scopes = [], shown = null, narrow = false, hb = {}, axis = null, specData = null;

  // one column when narrow, and for the converter (its wide schematic over its scopes); else side by side
  function orient() {
    const col = narrow || mode === "psfb";
    // Watch's captions sit over the stage's lower part: a band is kept free for them under the panels
    center.style.paddingBottom = ctx.screen === "watch" ? (narrow ? "160px" : "140px") : "0px";
    center.style.boxSizing = "border-box";
    center.style.flexDirection = col ? "column" : "row";
    left.style.flex = col ? "1 1 0px" : "1 1 58%";
    right.style.flex = col ? (narrow ? "1 1 0px" : "1.15 1 0px") : "1 1 42%";
    right.style.flexDirection = col && !narrow ? "row" : "column";
  }
  new ResizeObserver(() => {
    const n = center.clientWidth < 760;
    if (n !== narrow) { narrow = n; apply(); }
    orient();
    drawSpec();
  }).observe(center);

  function apply() {
    sch.setVoltages(on.voltages);
    // the scope's own root is a flex column (its canvas grows): shown as "flex", never "" (which drops its display)
    scopes.forEach((s, k) => { s.el.parentElement.style.display = k === 0 || (on.panels && !narrow) ? "flex" : "none"; });
    specBox.style.display = mode === "inverter" && on.panels && !narrow ? "" : "none";
  }

  function makeScopes(h) {
    right.replaceChildren();
    scopes = [];
    const add = (opts) => { const s = createScope(opts); scopes.push(s); right.append(box(s.el)); return s; };
    if (mode === "transformer") {
      const x = h.xfmr, T = x.period, tr = hb.trace;
      const peak = (c) => { let m = 0; for (let r = 0; r < tr.length / 6; r++) m = Math.max(m, Math.abs(tr[r * 6 + c])); return m; };
      add({ channels: [{ id: "CH1", label: "CH1", perDiv: perDiv(peak(1)), probe: "10:1" }, { id: "CH2", label: "CH2", perDiv: perDiv(peak(2)), probe: "10:1" }],
            timeDiv: T / 10, t0: 0, mode: "fixed", title: t("Oscilloscope: the primary (CH1) and the secondary (CH2)") });
      add({ channels: [{ id: "i1", label: "i₁", unit: "A", perDiv: perDiv(peak(3)) }, { id: "im", label: "i_m", unit: "A", perDiv: perDiv(peak(3)) },
                       { id: "B", label: "B", unit: "T", perDiv: perDiv(peak(5) || 1e-3) }],
            timeDiv: T / 10, t0: 0, mode: "fixed", title: t("The run's currents and flux density (not probes)") });
      scopes[0].push(pick(tr, 6, [0, 1, 2]), 3); scopes[1].push(pick(tr, 6, [0, 3, 4, 5]), 4);
    } else if (mode === "lcr") {
      const tr = hb.trace, T = h.lcr ? 1 / h.lcr.f : 1e-5;
      const peak = (c) => { let m = 0; for (let r = 0; r < tr.length / 3; r++) m = Math.max(m, Math.abs(tr[r * 3 + c])); return m; };
      add({ channels: [{ id: "M", label: "CH1−CH2", perDiv: perDiv(peak(1)), probe: "10:1" }, { id: "CH2", label: "CH2", perDiv: perDiv(peak(2)), probe: "10:1" }],
            timeDiv: 2.5 * T / 10, t0: tr[0], mode: "fixed", title: t("Oscilloscope: the winding (CH1 − CH2) and the sense resistor (CH2)") });
      scopes[0].push(tr, 3);
    } else if (mode === "inverter") {
      const tr = hb.trace, z = hb.zoom;
      const peak = (a, nc, c) => { let m = 0; for (let r = 0; r < a.length / nc; r++) m = Math.max(m, Math.abs(a[r * nc + c])); return m; };
      add({ channels: [{ id: "CH1", label: t("bridge"), perDiv: perDiv(peak(tr, 4, 1)) }, { id: "CH2", label: t("output"), perDiv: perDiv(peak(tr, 4, 1)) },
                       { id: "iL", label: "i_L", unit: "A", perDiv: perDiv(peak(tr, 4, 3)) }],
            timeDiv: 0.002, t0: 0, mode: "fixed", title: t("One 50 Hz period: the bridge's and the filtered output voltage, the inductor's current") });
      scopes[0].push(tr, 4);
      const zs = add({ channels: [{ id: "vab", label: t("bridge"), perDiv: perDiv(peak(z, 4, 1)) }, { id: "va", label: t("leg A"), perDiv: perDiv(peak(z, 4, 2)) },
                                  { id: "iL", label: "i_L", unit: "A", perDiv: perDiv(peak(z, 4, 3)) }],
                      timeDiv: (z[(z.length / 4 - 1) * 4] - z[0]) / 10, t0: z[0], mode: "fixed", title: t("Leg A's turn-off after the sine's peak and the dead time, every 4 ns") });
      zs.push(z, 4);
      right.append(specBox);
      specData = hb.spec;
    } else if (mode === "psfb") {
      const per = hb.period;
      if (axis !== null || ctx.screen !== "watch") {
        add({ channels: [{ id: "vds", label: "V_DS B", perDiv: 100 }, { id: "vgs", label: "V_GS B", perDiv: 5 }, { id: "ip", label: "i_p", unit: "A", perDiv: 2 }],
              timeDiv: 100e-9, t0: -30e-9, mode: "fixed", title: t("Leading leg: B's drain and gate and the primary current through the transition") });
        add({ channels: [{ id: "vds", label: "V_DS D", perDiv: 100 }, { id: "vgs", label: "V_GS D", perDiv: 5 }, { id: "ip", label: "i_p", unit: "A", perDiv: 2 }],
              timeDiv: 100e-9, t0: -30e-9, mode: "fixed", title: t("Lagging leg: D's drain and gate and the primary current through the transition") });
      }
      add({ channels: [{ id: "va", label: "v_a", perDiv: 100 }, { id: "vc", label: "v_c", perDiv: 100 }, { id: "ip", label: "i_p", unit: "A", perDiv: 2 },
                       { id: "io", label: "i_Lo", unit: "A", perDiv: perDiv(h.psfb.I_out * 1.2) }],
            timeDiv: 1e-6, t0: 0, mode: "fixed", title: t("One period: both legs' midpoints, the primary current and the choke's") });
      scopes[scopes.length - 1].push(pick(per, 7, [0, 1, 2, 3, 4]), 5);
    }
    apply();
  }

  function pick(rows, nc, cols) {
    const m = Math.floor(rows.length / nc), out = new rows.constructor(m * cols.length);  // float32 stays float32 (scope.js)
    for (let r = 0; r < m; r++) cols.forEach((c, k) => { out[r * cols.length + k] = rows[r * nc + c]; });
    return out;
  }

  function drawSpec() {
    if (mode !== "inverter" || !specData || specBox.style.display === "none") return;
    const dpr = Math.min(globalThis.devicePixelRatio || 1, 2), W = spec.clientWidth, H = spec.clientHeight;
    if (!W || !H) return;
    spec.width = Math.round(W * dpr); spec.height = Math.round(H * dpr);
    const g = fresh2d(spec.getContext("2d"), dpr);
    g.fillStyle = "#0b0e14"; g.fillRect(0, 0, W, H);
    const n = Math.min(specData.length, 401), v1 = specData[1] || 1, top = 16, bot = 16, Hh = H - top - bot;
    // a logarithmic amplitude scale from 10⁻⁴ of the fundamental to it
    const y = (a) => top + Hh * (1 - Math.max(0, Math.log10(Math.max(a / v1, 1e-4)) + 4) / 4);
    g.strokeStyle = "rgba(255,255,255,0.15)"; g.beginPath();
    for (let k = 0; k <= 4; k++) { const yy = top + (k * Hh) / 4; g.moveTo(0, yy); g.lineTo(W, yy); }
    g.stroke();
    g.fillStyle = "#f5d90a";
    for (let k = 1; k < n; k++) { const x = (k / n) * W, yy = y(specData[k]); g.fillRect(x, yy, Math.max(1, W / n - 0.5), top + Hh - yy); }
    g.fillStyle = "#cfd6e4"; g.font = "11px system-ui, sans-serif";
    const fit = (txt, x, yy, max) => {  // a text shrunk to its room (a phone's narrow panel)
      const w = g.measureText(txt).width;
      if (w > max) { g.save(); g.translate(x, yy); g.scale(max / w, 1); g.fillText(txt, 0, 0); g.restore(); } else g.fillText(txt, x, yy);
    };
    fit(t("Output spectrum ÷ its fundamental, 10⁻⁴ … 1 (log)"), 4, 12, W - 8);
    for (const f of [5, 10, 15]) {  // kHz: harmonic k at k·50 Hz
      const x = (f * 20 / n) * W;
      g.fillText(t("{f} kHz", { f }), Math.min(x - 14, W - 44), H - 3);
    }
    specBox.__layout = { W, H };
  }

  function stateFor(frame) {
    const c = frame.circuit || {};
    return { i: c.i || {}, v: c.v || {}, lamps: {}, switches: {} };
  }

  return {
    center,
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),  // i18n-msgids: "node voltages" "currents, spectrum and the period (wide screens)"
    setOverlay(id, v) { on[id] = !!v; apply(); drawSpec(); ctx.requestRender && ctx.requestRender(); },
    reset() { header = null; scopes.forEach((s) => s.reset()); },
    setAxis(a) { axis = a; },
    onHeader(h, blobs) {
      header = h; mode = h.mode; hb = blobs || {};
      const c = h.circuit || {};
      const L = LAYOUTS[mode];
      sch.setLayout(compose(L, c.slots || {}), c.netlist || null);
      makeScopes(h);
      orient();
    },
    onMessage() {},
    render(frame, tt, blobs) {
      if (!header || !frame) return;
      const fb = blobs || frame.blobs || {};
      shown = frame;
      sch.setState(stateFor(frame));
      const ct = frame.circuit ? frame.circuit.t : tt;
      if (mode === "psfb" && fb.lead) {
        scopes[0].reset(); scopes[0].push(fb.lead, 4); scopes[0].render(1);
        scopes[1].reset(); scopes[1].push(fb.lag, 4); scopes[1].render(1);
        scopes[2].render(1);
      } else if (mode === "psfb") {
        scopes[scopes.length - 1].render(ct);
      } else if (mode === "lcr") {
        scopes[0].render(1);
      } else {
        scopes.forEach((s, k) => s.render(mode === "inverter" && k === 1 ? 1 : ct));
      }
      drawSpec();
      center.__layout = { narrow, scopes: scopes.map((s) => { const r = s.el.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height }; }) };
      center.__circuit = { t: ct, meas: frame.meas };
    },
    get shown() { return shown; },
  };
}
