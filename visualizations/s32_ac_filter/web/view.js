// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S32's view (EX3 electricity design lfphys/sources/explore_EX3_electricity_2026-11-29_design.md §3.3, §6; step W32):
// the bench drawn by the shared schematic (player/js/schematic.js) from its layout and the point's slots (the header's
// circuit.slots: the source, the filter, the load; or the RC bench of Lab work's part 2), checked against the netlist
// the world computed (circuit.netlist: the transformer, a probe or a multimeter each drawn as one part), every branch's
// current and direction from the frame's circuit state, the multimeters' displays, the lamp's glass in the colour and
// brightness the world computed; and the oscilloscope (player/js/scope.js) with the world's own settings for the point
// (the header's scope: time/div, each channel's V/div, offset, probe and coupling), fed the world's `scope` samples
// (the instrument's trace: its probe setting, coupling and bandwidth applied by the world), its cursor at the moment
// shown. Side by side when the view is wide; the scope below the schematic when it is narrow (a phone). Drawing only:
// every number is the run's.
import { t } from "/static/js/i18n.js";
import { el, fmt } from "/static/js/ui.js";
import { compose, createSchematic, siText } from "/static/js/schematic.js";
import { createScope } from "/static/js/scope.js";

// the overlays it can toggle (registry.view_declarations reads the ids)
export const OVERLAYS = [
  { id: "voltages", label: "node voltages", default: false },
];
// quantisation the view accepts (RULES §10): the scope's samples, per column on u16 (the time column is put back on the
// world's sample grid, header.scope.dt, before it is drawn: the samples are every dt exactly)
export const QUANT_SAFE = { "scope.s": "u16:col" };

const NARROW = 700;  // px: below it the scope under the schematic
const PHONE_SCH = 160, PHONE_SCOPE = 175;  // px below 1000 px
const WATCH_BAND = 150;  // px under the view in Watch on a wide screen: the caption's place

// a vertical part between y0 and y0 + 2 at x, joined to the rail point `top` and grounded below
const column = (x, id, kind, top, extra = {}, y0 = 1.5) => ({
  points: { [`${id}_t`]: [x, y0], [`${id}_b`]: [x, y0 + 2], [`${id}_g`]: [x, y0 + 3] },
  wires: [{ path: [top, `${id}_t`] }, { path: [`${id}_b`, `${id}_g`] }],
  parts: [{ id, kind, from: `${id}_t`, to: `${id}_b`, side: -1, ...extra }, { id: `gnd_${id}`, kind: "ground", at: `${id}_g` }],
});
const merge = (...xs) => xs.reduce((a, b) => ({
  points: { ...(a.points || {}), ...(b.points || {}) }, wires: [...(a.wires || []), ...(b.wires || [])],
  parts: [...(a.parts || []), ...(b.parts || [])], netLabels: { ...(a.netLabels || {}), ...(b.netLabels || {}) },
}), {});

// the rectifier bench (grid units, y down), in two rows: above, the power path — the source with multimeter 1 across
// it, the filter, the capacitor and the load; below, the instruments on the nodes they measure — the scope's CH1 probe
// on the transformer's terminal a, the CH2 probe and multimeter 2 on the output
const BASE = merge(
  { points: { st: [0, 0], sb: [0, 5], r1: [1, 0], fin: [2.2, 0], fout: [8.8, 0], o1: [10.2, 0], o2: [17, 0], oP: [18.8, 0],
              oV: [21.2, 0], vm1t: [-5.5, 8], vm1b: [-5.5, 10], padR: [25.2, 0] },
    wires: [{ path: ["st", "r1", "fin"] }, { path: ["fout", "o1", "o2", "oP", "oV"] },
            { path: ["st", [-5.5, 0], "vm1t"] }, { path: ["vm1b", [-5.5, 11], [0, 11], [0, 7.2], "sb"] }],
    parts: [{ id: "VM1", kind: "voltmeter", from: "vm1t", to: "vm1b", side: 1, arrow: false }],
    netLabels: { a: "fin" } },
  column(1, "P1", "box", "r1", { label: "CH1", side: 1, arrow: false }, 8),
  column(18.8, "P2", "box", "oP", { label: "CH2", side: -1, arrow: false }, 8),
  column(21.2, "VM2", "voltmeter", "oV", { side: 1, arrow: false }, 8),
);
const CAP = column(10.2, "C1", "capacitor_polar", "o1", { label: "C1", side: 1 });
const GROUNDED = { parts: [{ id: "gnd_src", kind: "ground", at: "sb" }] };
const DIODE = merge(GROUNDED, { points: { d1a: [4.2, 0], d1k: [6.4, 0] },
  wires: [{ path: ["fin", "d1a"] }, { path: ["d1k", "fout"] }], netLabels: { p: "o2" },
  parts: [{ id: "D1", kind: "diode", from: "d1a", to: "d1k", label: "D1", side: -1 }] });
const BRIDGE = merge(
  { points: { bL: [3.2, 2.6], bT: [5, 0.8], bR: [6.8, 2.6], bB: [5, 4.4], bG: [5, 5.4], bb: [3.5, 6.4] },
    wires: [{ path: ["fin", [2.2, 2.6], "bL"] }, { path: ["bT", [5, 0], "fout"] }, { path: ["bB", "bG"] },
            { path: ["sb", [0, 6.4], "bb", [7.7, 6.4], [7.7, 2.6], "bR"] }],
    parts: [{ id: "D1", kind: "diode", from: "bL", to: "bT", side: -1 },
            { id: "D2", kind: "diode", from: "bR", to: "bT", side: 1 },
            { id: "D3", kind: "diode", from: "bB", to: "bL", side: -1 },
            { id: "D4", kind: "diode", from: "bB", to: "bR", side: 1 },
            { id: "gnd_bridge", kind: "ground", at: "bG" }],
    netLabels: { p: "o2", b: "bb" } });

export const LAYOUT = {
  ...BASE,
  probes: [{ id: "CH1", at: "r1", color: "#e0b000" }, { id: "CH2", at: "oP", color: "#1098ad" }],
  slots: {
    source: { choices: {
      ac: { parts: [{ id: "AC", kind: "ac_source", from: "st", to: "sb", value: "9 V 50 Hz", side: -1 }] },  // i18n-msgids: "9 V 50 Hz"
      dc: { parts: [{ id: "PS", kind: "dc_source", from: "st", to: "sb", value: "9 V", side: -1 }] } } },  // i18n-msgids: "9 V"
    filter: { choices: {
      none: merge(GROUNDED, { wires: [{ path: ["fin", "fout"] }] }),
      diode: DIODE,
      diode_c: merge(DIODE, CAP),
      bridge: BRIDGE,
      bridge_c: merge(BRIDGE, CAP) } },
    load: { choices: {
      r1k: column(17, "RL", "resistor", "o2", { label: "RL", value: "1 kΩ", side: 1 }),  // i18n-msgids: "1 kΩ"
      r100: column(17, "RL", "resistor", "o2", { label: "RL", value: "100 Ω", side: 1 }),  // i18n-msgids: "100 Ω"
      lamp: column(17, "L1", "lamp", "o2", { label: "L1", value: "12 V 5 W", side: 1 }) } },  // i18n-msgids: "12 V 5 W"
  },
  scale: { I: 2 },  // the screen's one fixed scale: 2 A at the full width
  margin: 1.6,
};

// the RC bench, in two rows: the generator (its 50 Ω inside it), the resistor and the film capacitor above; the two
// probes below, on the generator's output and on the capacitor
export const LAYOUT_RC = {
  ...merge(
    { points: { g_t: [0, 1.5], g_b: [0, 3.5], g_g: [0, 4.5], gtop: [0, 0], p1j: [3, 0], ra: [4.5, 0], rb: [7.5, 0],
                cj: [9.5, 0], p2j: [11.5, 0] },
      wires: [{ path: ["g_t", "gtop", "p1j", "ra"] }, { path: ["rb", "cj", "p2j"] }, { path: ["g_b", "g_g"] }],
      parts: [{ id: "G", kind: "box", from: "g_t", to: "g_b", label: "AFG1022", side: -1 },
              { id: "gnd_G", kind: "ground", at: "g_g" },
              { id: "R1", kind: "resistor", from: "ra", to: "rb", label: "R1", side: -1 }],
      netLabels: { g: "ra", c: "cj" } },
    column(3, "P1", "box", "p1j", { label: "CH1", side: 1, arrow: false }, 4.5),
    column(9.5, "C1", "capacitor", "cj", { label: "C1", side: -1 }),
    column(11.5, "P2", "box", "p2j", { label: "CH2", side: 1, arrow: false }, 4.5)),
  probes: [{ id: "CH1", at: "p1j", color: "#e0b000" }, { id: "CH2", at: "p2j", color: "#1098ad" }],
  slots: {},
  scale: { I: 0.001 },  // 1 mA at the full width (5 V through 10 kΩ is 0.5 mA)
  margin: 2.2,
};

let STYLE = false;
function addStyle() {
  if (STYLE) return;
  STYLE = true;
  document.head.append(el("style", {}, `
.s32-c { flex: 1; min-height: 0; display: flex; gap: 8px; }
@media (max-width: 999px) {
  .dm-stage:has(> .s32-c) { aspect-ratio: auto; max-height: none; }
  .dm-stage > div.s32-c { flex: none; min-height: 0; }
  .dm-stage:has(> .s32-c) > .dm-readouts { position: static; border: 0; border-top: 1px solid var(--line); border-radius: 0;
    margin: 0; opacity: 1; font-size: 12.5px; line-height: 1.25; padding: 3px 10px; gap: 1px 8px; }
}`));
}

// a display's text «−13.94 V», «10.87 V ~» in the viewer's language («−13,94 В»): the same digits, the unit translated
function localReading(s) {
  const m = /^(-?\d+(?:\.(\d+))?) (V|A)( ~)?$/.exec(String(s));
  return m ? `${fmt(Number(m[1]), `.${(m[2] || "").length}f`)}\u00a0${t(m[3])}${m[4] || ""}` : s;
}

export function createView(ctx) {
  addStyle();
  const sch = createSchematic({ title: t("The bench") });
  sch.el.style.minWidth = "240px"; sch.el.style.minHeight = "160px";
  const scopeBox = el("div", { class: "s32-scope", style: { display: "flex", flexDirection: "column", flex: "1 1 45%", minWidth: "0", minHeight: "0" } });
  const left = el("div", { class: "s32-left", style: { display: "flex", flexDirection: "column", flex: "1 1 55%", minWidth: "0", minHeight: "0" } }, sch.el);
  const center = el("div", { class: "s32-c" }, left, scopeBox);
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  let header = null, shown = null, narrow = false, phone = false, scope = null, dt = 0;
  const apply = () => {
    sch.setVoltages(on.voltages);
    const band = ctx.screen === "watch" && !phone ? WATCH_BAND : 0;
    center.style.paddingBottom = band ? `${band}px` : "";
    // on a phone fixed heights: the schematic's, and the scope's with room under its screen for its readings and
    // «Clear cursors» (the readouts of the screen follow below the view)
    if (phone) {
      center.style.height = `${PHONE_SCH + PHONE_SCOPE + 8}px`;
      sch.el.style.height = `${PHONE_SCH}px`; scopeBox.style.height = `${PHONE_SCOPE}px`;
      left.style.flex = "none"; scopeBox.style.flex = "none";
      // the scope's screen may be lower than its 110 px default: its readings and «Clear cursors» keep their lines
      if (scope) scope.el.firstChild.style.minHeight = "90px";
    } else {
      center.style.height = ""; sch.el.style.height = ""; scopeBox.style.height = "";
      left.style.flex = "1 1 55%"; scopeBox.style.flex = "1 1 45%";
    }
  };
  new ResizeObserver(() => {
    const n = center.clientWidth < NARROW, ph = matchMedia("(max-width: 999px)").matches;
    center.style.flexDirection = n ? "column" : "row";
    if (n !== narrow || ph !== phone) { narrow = n; phone = ph; apply(); }
  }).observe(center);
  phone = matchMedia("(max-width: 999px)").matches;
  apply();

  function makeScope(S) {
    if (scope && scope.destroy) scope.destroy();   // the previous header's scope (review EX3-circuits S9)
    scopeBox.replaceChildren();
    scope = createScope({
      channels: S.channels.map((c) => ({ id: c.id, label: c.id, perDiv: c.perDiv, offsetDiv: c.offsetDiv,
        probe: `${c.probe}${c.coupling === "ac" ? " AC" : ""}${c.setting && c.setting !== (c.probe === "1:1" ? "1X" : "10X") ? ` (${t("set to {s}", { s: c.setting })})` : ""}` })),
      timeDiv: S.timeDiv, t0: 0, mode: S.mode || "sweep", title: t("Oscilloscope") });
    scopeBox.append(scope.el);
    dt = S.dt || 0;
    apply();
  }

  return {
    center,
    quantSafe: QUANT_SAFE,
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),  // i18n-msgids: "node voltages"
    setOverlay(id, v) { on[id] = !!v; apply(); ctx.requestRender && ctx.requestRender(); },
    reset() { header = null; shown = null; if (scope) scope.reset(); apply(); },
    onHeader(h) {
      header = h;
      const c = h.circuit || {}, S = h.scope || {};
      const rc = S.bench === "rc";
      const L = compose(rc ? LAYOUT_RC : LAYOUT, rc ? {} : c.slots || {});
      const B = h.bench || {};
      const relabel = (id, value) => { const k = L.parts.findIndex((q) => q.id === id); if (k >= 0) L.parts[k] = { ...L.parts[k], value }; };
      if (rc) {
        relabel("R1", siText(B.R, "Ω", 3));
        relabel("C1", `${fmt(B.C_uF, ".3g")} ${t("µF")}`);
        relabel("G", siText(B.f, "Hz", 3));
      }
      sch.setLayout(L, c.netlist || null);
      makeScope(S);
      apply();
    },
    onMessage(meta, blobs) {
      if (meta.type === "scope" && blobs && blobs.s && scope) {
        const r = Float64Array.from(blobs.s);
        if (dt > 0) for (let k = 0; k < r.length; k += 3) r[k] = Math.round(r[k] / dt) * dt;
        scope.push(r, 3);
      }
    },
    render(frame, tt) {
      if (!header || !frame) return;
      shown = frame;
      // the multimeters' displays (the world's texts, «13.94 V»): their digits in the viewer's decimal form and unit
      const readings = Object.fromEntries(Object.entries(frame.readings || {}).map(([k, v]) => [k, localReading(v)]));
      sch.setState({ i: frame.circuit.i, v: frame.circuit.v, lamps: frame.lamps || {}, switches: {}, blown: {}, readings });
      if (scope) scope.render(frame.circuit.t ?? tt);
      center.__circuit = { t: frame.circuit.t, meas: frame.meas, scope: scope ? scope.info() : null };
      sch.canvas.__layout = { schematic: true, w: sch.canvas.clientWidth, h: sch.canvas.clientHeight };
    },
    get shown() { return shown; },
  };
}

export { siText };
