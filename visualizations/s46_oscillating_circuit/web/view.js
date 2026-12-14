// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// S46's view (EX4 design lfphys/sources/explore_EX4_2026-12-07_design.md §3, §5; step W46): the bench drawn by the shared
// schematic (player/js/schematic.js) from its layout and the point's slots (the header's circuit.slots), checked against
// the netlist the world computed, every branch's current and direction from the frame's circuit state, the meters'
// displays; the oscilloscope (player/js/scope.js) with the world's own settings, fed the world's `scope` samples (the
// instrument's trace); on the «Resonance» screen beside them the resonance curve: the rms current the world computed at
// each frequency up to the one shown (an axis point: setAxis's frames), nothing drawn between two computed frequencies.
// Four benches: the ring (a capacitor switched onto the coil), the series circuit on the generator, the transformer on
// the school's supply, the power line (step W46b). Drawing only: every number is the run's (the lamps' glass too).
import { t } from "/static/js/i18n.js";
import { el, fmt, fresh2d } from "/static/js/ui.js";
import { compose, createSchematic, siText } from "/static/js/schematic.js";
import { createScope } from "/static/js/scope.js";

export const OVERLAYS = [
  { id: "voltages", label: "node voltages", default: false },
];
export const QUANT_SAFE = { "scope.s": "u16:col" };

const NARROW = 700;
// a phone's stage stays at the top of the page while the controls scroll under it (demo.css): the schematic, the scope,
// the curve and the readouts together must leave the controls room (the browser check of 2026-12-09 at 390 × 844: with
// twelve readouts in two-line Russian the stage took the whole screen and covered every control). The heights are the
// drawings' (the schematic, the scope's screen, the curve); the scope's reading and its «Clear cursors» take the room
// they need below its screen (a fixed box let them run under the readouts: the second browser check)
const PHONE_SCH = 140, PHONE_SCOPE = 120, PHONE_PLOT = 100;
const WATCH_BAND = 150;
const CORE = { none: "none", closed: "closed", open: "open" };

const merge = (...xs) => xs.reduce((a, b) => ({
  points: { ...(a.points || {}), ...(b.points || {}) }, wires: [...(a.wires || []), ...(b.wires || [])],
  parts: [...(a.parts || []), ...(b.parts || [])], netLabels: { ...(a.netLabels || {}), ...(b.netLabels || {}) },
}), {});

// --- the ring: the supply, the two-way switch, the capacitor, the coil and the resistor (y down, grid units) -----------
const coilSlot = (from, to) => Object.fromEntries(Object.keys(CORE).map((c) => [c, {
  parts: [{ id: "L1", kind: "inductor_core", from, to, core: CORE[c], label: "L", side: 1 }] }]));
export const LAYOUT_RING = {
  ...merge({
    points: { sp: [0, 0], s0: [0, 4.2], sa: [2.7, 0], sb: [4.1, 0], sc: [3.4, 1.2], ct: [3.4, 1.8], c0: [3.4, 4.2],
              p1t: [1.8, 1.8], p1b: [1.8, 3.6], p1u: [1.8, 1.5], ctu: [3.4, 1.5], bt: [6.6, 0], lt: [6.6, 0.6],
              lb: [6.6, 2.4], rt: [6.6, 2.7], rb: [6.6, 4.2], p2t: [8.6, 2.9], p2b: [8.6, 4.4], p2u: [8.6, 2.4],
              g0: [0.9, 4.2], p1g: [1.8, 4.2], z5: [8.6, 5.0], c5: [3.4, 5.0] },
    wires: [{ path: ["sp", "sa"] }, { path: ["sc", "ctu", "ct"] }, { path: ["ctu", "p1u", "p1t"] },
            { path: ["p1b", "p1g"] }, { path: ["sb", "bt", "lt"] }, { path: ["lb", "rt"] },
            { path: ["lb", "p2u", "p2t"] }, { path: ["p2b", "z5", "c5", "c0"] },
            { path: ["s0", "g0", "p1g", "c0"] }, { path: ["rb", "c0"], element: "W1" }],
    parts: [{ id: "PS", kind: "dc_source", from: "sp", to: "s0", label: "E3610A", side: -1 },
            { id: "S", kind: "switch2", pins: { c: "sc", a: "sa", b: "sb" }, pos: "b", label: "S" },
            { id: "C1", kind: "capacitor", from: "ct", to: "c0", label: "C", side: 1 },
            { id: "P1", kind: "box", from: "p1t", to: "p1b", label: "CH1", side: -1, arrow: false },
            { id: "P2", kind: "box", from: "p2t", to: "p2b", label: "CH2", side: 1, arrow: false },
            { id: "PE", kind: "earth", at: "g0" }],
    netLabels: { c: "ct", l: "bt", r: "rt" } }),
  probes: [{ id: "CH1", at: "p1t", color: "#e0b000" }, { id: "CH2", at: "p2t", color: "#1098ad" }],
  slots: {
    core: { choices: coilSlot("lt", "lb") },
    R: { choices: {
      r0: { wires: [{ path: ["rt", "rb"], element: "R1" }] },
      r: { parts: [{ id: "R1", kind: "resistor", from: "rt", to: "rb", label: "R", side: 1 }] } } },
  },
  scale: { I: 0.1 },
  margin: 1.6,
};

// --- the series circuit: the generator, the ammeter (Lab), R, the coil, C; the probes; the voltmeter's places -------------
const vmAt = (a, b, ya) => ({ points: { vma: [a[0], ya], vmb: [b[0], ya] },
  wires: [{ path: [a, "vma"] }, { path: [b, "vmb"] }],
  parts: [{ id: "VM", kind: "voltmeter", from: "vma", to: "vmb", side: -1, arrow: false, ends: ["V", "COM"] }] });
export const LAYOUT_SERIES = {
  ...merge({
    points: { gt: [0, 0.8], gb: [0, 3.4], g: [0, 0], r1a: [3.0, 0], r1b: [5.0, 0], l1a: [5.8, 0], l1b: [8.2, 0],
              m: [9.4, 0], ct: [9.4, 0.8], cb: [9.4, 2.8], z: [9.4, 4.0], z0: [0, 4.0], p1t: [-2.6, 1.0],
              p1b: [-2.6, 3.2], e0: [4.6, 4.0], p1u: [-2.6, 0], p1z: [-2.6, 4.0], gr: [1.2, 0] },
    wires: [{ path: ["gt", "g"] }, { path: ["r1b", "l1a"] }, { path: ["l1b", "m", "ct"] }, { path: ["gb", "z0"] },
            { path: ["z", "e0", "z0", "p1z"] }, { path: ["p1t", "p1u", "g"] }, { path: ["p1b", "p1z"] },
            { path: ["cb", "z"], element: "W1" }],
    parts: [{ id: "G", kind: "ac_source", from: "gt", to: "gb", label: "AFG1022", side: 1 },
            { id: "L1", kind: "inductor_core", from: "l1a", to: "l1b", core: "none", label: "L", side: -1 },
            { id: "C1", kind: "capacitor", from: "ct", to: "cb", label: "C", side: 1 },
            { id: "P1", kind: "box", from: "p1t", to: "p1b", label: "CH1", side: -1, arrow: false }],
    netLabels: { g: "g", l: "l1a", m: "m" } }),
  probes: [{ id: "CH1", at: "p1t", color: "#e0b000" }],
  slots: {
    core: { choices: { none: {}, closed: {} } },
    R: { choices: {
      r0: { wires: [{ path: ["r1a", "r1b"], element: "R1" }] },
      r: { parts: [{ id: "R1", kind: "resistor", from: "r1a", to: "r1b", label: "R", side: -1 }] } } },
    vm: { choices: {
      none: { wires: [{ path: ["g", "gr", "r1a"] }, { path: ["m", [11.0, 0], "p2t"] }, { path: ["p2b", [11.0, 4.0], "z"] }],
              parts: [{ id: "P2", kind: "box", from: "p2t", to: "p2b", label: "CH2", side: 1, arrow: false }],
              points: { p2t: [11.0, 0.8], p2b: [11.0, 3.2] },
              probes: [{ id: "CH2", at: "p2t", color: "#1098ad" }] },
      R: merge({ points: { am: [1.2, 0] }, wires: [{ path: ["g", "am"] }],
                 parts: [{ id: "AM", kind: "ammeter", from: "am", to: "r1a", side: -1, ends: ["mA", "COM"] }] },
               vmAt("r1a", "r1b", -1.4)),
      coil: merge({ points: { am: [1.2, 0] }, wires: [{ path: ["g", "am"] }],
                    parts: [{ id: "AM", kind: "ammeter", from: "am", to: "r1a", side: -1, ends: ["mA", "COM"] }] },
                  vmAt("l1a", "l1b", -1.4)),
      C: merge({ points: { am: [1.2, 0], vca: [10.8, 0.8], vcb: [10.8, 2.8] },
                 wires: [{ path: ["g", "am"] }, { path: ["m", [10.8, 0], "vca"] }, { path: ["vcb", [10.8, 2.8], "cb"] }],
                 parts: [{ id: "AM", kind: "ammeter", from: "am", to: "r1a", side: -1, ends: ["mA", "COM"] },
                         { id: "VM", kind: "voltmeter", from: "vca", to: "vcb", side: 1, arrow: false, ends: ["V", "COM"] }] }),
      all: merge({ points: { am: [1.2, 0], vaa: [3.0, -2.2], vab: [11.4, -2.2], vcc: [11.4, 2.8] },
                   wires: [{ path: ["g", "am"] }, { path: ["r1a", "vaa"] }, { path: ["vab", "vcc", "cb"] }],
                   parts: [{ id: "AM", kind: "ammeter", from: "am", to: "r1a", side: -1, ends: ["mA", "COM"] },
                           { id: "VM", kind: "voltmeter", from: "vaa", to: "vab", side: -1, arrow: false, ends: ["V", "COM"] }] }),
      RL: merge({ points: { am: [1.2, 0] }, wires: [{ path: ["g", "am"] }],
                  parts: [{ id: "AM", kind: "ammeter", from: "am", to: "r1a", side: -1, ends: ["mA", "COM"] }] },
                vmAt("r1a", "m", -1.4)),
    } },
    // the earth at the generator's return: no current through it unless the scope's reference clip is at the coil's
    // far end (with the clip at the return every earthed return sits on one node: its arrow would show only the
    // rounding of the frame's currents; review R-S4b V1), the current into it then
    clip: { choices: {
      none: { parts: [{ id: "PE", kind: "earth", at: "e0" }] },
      return: {
                points: { q2t: [6.4, 1.2], q2b: [6.4, 3.4], q2z: [6.4, 4.0] },
                wires: [{ path: ["l1a", [5.8, 0.6], [6.4, 0.6], "q2t"] }, { path: ["q2b", "q2z"] }, { path: ["e0", "q2z"] }],
                parts: [{ id: "P2", kind: "box", from: "q2t", to: "q2b", label: "CH2", side: 1, arrow: false },
                        { id: "PE", kind: "earth", at: "e0" }],
                probes: [{ id: "CH2", at: "q2t", color: "#1098ad" }] },
      far: { points: { q2t: [6.4, 1.2], q2b: [6.4, 2.6], e2: [8.2, 2.6] },
             wires: [{ path: ["l1a", [5.8, 0.6], [6.4, 0.6], "q2t"] }, { path: ["q2b", "e2", [8.2, 0.6], "l1b"] }],
             parts: [{ id: "P2", kind: "box", from: "q2t", to: "q2b", label: "CH2", side: 1, arrow: false },
                     { id: "PE", kind: "earth", at: "e0", arrow: true }, { id: "PE2", kind: "earth", at: "e2", arrow: true }],
             probes: [{ id: "CH2", at: "q2t", color: "#1098ad" }] },
    } },
  },
  undrawn: ["E.0.tek_afg1022", "E.1.tek_tds2002b", "E.2.tek_tds2002b"],
  scale: { I: 0.05 },
  margin: 1.4,
};

// --- the transformer: the school's supply, the leads, the two windings on the core, the load; the meters (Lab) -------------
const RHEO = (pos) => ({ points: { ra: [10.8, 0.8], rw: [12.0, 2.2], rb: [10.8, 3.6] },
  wires: [{ path: ["rtop", "ra"], element: "W3" }, { path: ["rw", "rwx"], element: "W4" }],
  parts: [{ id: "RL", kind: "rheostat", pins: { a: "ra", b: "rb", w: "rw" }, pos, label: "R", side: -1 }] });
export const LAYOUT_XFMR = {
  ...merge({
    points: { up: [0, 0.8], un: [0, 3.6], sa: [0, 0], sb: [0, 4.4], a1: [6.0, 0.8], b1: [6.0, 3.6], a1t: [6.0, 0.4],
              p1: [6.0, 0], b1b: [6.0, 4.0], p2: [6.0, 4.4], a2: [7.4, 0.8], b2: [7.4, 3.6], a2t: [7.4, 0.4],
              s1: [7.4, 0], b2b: [7.4, 4.0], s2: [7.4, 4.4], p1t: [4.6, 1.4], p1b: [4.6, 3.0], p1u: [4.6, 0.4],
              p1d: [4.6, 4.0], p2t: [8.8, 1.4], p2b: [8.8, 3.0], p2u: [8.8, 0.4], p2d: [8.8, 4.0], rtop: [10.8, 0],
              rx: [10.8, 4.4], rwx: [12.0, 4.4], vb: [13.4, 4.4], g1: [6.0, 5.2], g2: [7.4, 5.2], ge: [6.7, 5.2] },
    wires: [{ path: ["up", "sa"] }, { path: ["un", "sb"] }, { path: ["a1", "a1t", "p1"] }, { path: ["b1", "b1b", "p2"] },
            { path: ["a2", "a2t", "s1"] }, { path: ["b2", "b2b", "s2"] }, { path: ["p1t", "p1u", "a1t"] },
            { path: ["p1b", "p1d", "b1b"] }, { path: ["p2t", "p2u", "a2t"] }, { path: ["p2b", "p2d", "b2b"] },
            { path: ["s2", "rx", "rwx", "vb"] },
            { path: ["p2", "sb"], element: "W2" }, { path: ["p2", "g1"], element: "GND1" },
            { path: ["s2", "g2"], element: "GND2" }, { path: ["g1", "ge", "g2"] }],
    parts: [{ id: "AC", kind: "ac_source", from: "up", to: "un", label: "AC", side: -1 },
            { id: "P1", kind: "box", from: "p1t", to: "p1b", label: "CH1", side: -1, arrow: false },
            { id: "P2", kind: "box", from: "p2t", to: "p2b", label: "CH2", side: 1, arrow: false },
            { id: "PE", kind: "earth", at: "ge" }],
    netLabels: { p1: "p1", s1: "s1" } }),
  probes: [{ id: "CH1", at: "p1t", color: "#e0b000" }, { id: "CH2", at: "p2t", color: "#1098ad" }],
  slots: {
    yoke: { choices: {
      on: { parts: [{ id: "T", kind: "transformer_core", pins: { a1: "a1", b1: "b1", a2: "a2", b2: "b2" }, core: "closed",
                      label: "T", windings: ["N₁", "N₂"] }] },
      off: { parts: [{ id: "T", kind: "transformer_core", pins: { a1: "a1", b1: "b1", a2: "a2", b2: "b2" }, core: "open",
                       label: "T", windings: ["N₁", "N₂"] }] } } },
    meters: { choices: {
      scope: { points: { w1a: [1.6, 0] },
               wires: [{ path: ["sa", "w1a"] }, { path: ["w1a", "p1"], element: "W1" }, { path: ["s1", "rtop"] }] },
      // Lab part 3: the two voltmeters alone
      volts: { points: { w1a: [1.6, 0], v2t: [13.4, 0.8], v2b: [13.4, 3.6], v2u: [13.4, 0] },
               wires: [{ path: ["sa", "w1a"] }, { path: ["w1a", "p1"], element: "W1" }, { path: ["s1", "rtop"] },
                       { path: ["v2t", "v2u", "rtop"] }, { path: ["v2b", "vb"] }],
               parts: [{ id: "VM2", kind: "voltmeter", from: "v2t", to: "v2b", side: 1, arrow: false, ends: ["V", "COM"] }] },
      lab: { points: { ama: [0.8, 0], amb: [2.6, 0], am2a: [9.4, 0], v2t: [13.4, 0.8], v2b: [13.4, 3.6], v2u: [13.4, 0] },
             wires: [{ path: ["sa", "ama"] }, { path: ["amb", "p1"], element: "W1" }, { path: ["s1", "am2a"] },
                     { path: ["v2t", "v2u", "rtop"] }, { path: ["v2b", "vb"] }],
             parts: [{ id: "AM1", kind: "ammeter", from: "ama", to: "amb", side: -1, ends: ["A", "COM"] },
                     { id: "AM2", kind: "ammeter", from: "am2a", to: "rtop", side: -1, ends: ["A", "COM"] },
                     { id: "VM2", kind: "voltmeter", from: "v2t", to: "v2b", side: 1, arrow: false, ends: ["V", "COM"] }] } } },
    vm1: { choices: {
      none: {},
      coil: { points: { v1t: [3.3, 1.4], v1b: [3.3, 3.0] },
              wires: [{ path: ["v1t", [3.3, 0.4], "p1u"] }, { path: ["v1b", [3.3, 4.0], "p1d"] }],
              parts: [{ id: "VM1", kind: "voltmeter", from: "v1t", to: "v1b", side: -1, arrow: false, ends: ["V", "COM"] }] },
      supply: { points: { v1t: [-1.8, 1.0], v1b: [-1.8, 3.4] },
                wires: [{ path: ["v1t", [-1.8, 0], "sa"] }, { path: ["v1b", [-1.8, 4.4], "sb"] }],
                parts: [{ id: "VM1", kind: "voltmeter", from: "v1t", to: "v1b", side: -1, arrow: false, ends: ["V", "COM"] }] } } },
    load: { choices: {
      open: {},
      short: { wires: [{ path: ["rtop", "rx"], element: "WL" }] },
      r100: RHEO(1), r10: RHEO(1), r1: RHEO(0.1) } },
  },
  scale: { I: 2 },
  margin: 1.6,
};

// --- the power line: LD's «Overhead line model» VP3.4.5.8 (step W46b): the supply, the step-up transformer, the line (a
// resistor in each conductor, its capacitance), the step-down transformer, the lamp; the scope's one probe, CH1 on the
// lamp, its ground lead to the earth (a second probe's reference on the supply would short the line's back conductor
// through the scope's chassis). The line's 14 pF carries at most 0.26 µA, and the lamp the current drawn on its leads
// and beside it on T2's winding (or the line's resistors): no current labels (review R-S4c V2). The bench is
// about 25 units wide, so on a wide screen it is drawn above the scope, not beside it -------------------------------------
export const LAYOUT_LINE = {
  ...merge({
    points: { up: [0, 0.8], un: [0, 3.6], sa: [0, 0], sb: [0, 4.4], ls: [8.8, 0], lsb: [8.8, 4.4], lc: [13, 0],
              lcb: [13, 4.4], clt: [13, 1.4], clb: [13, 3.0], la: [21.2, 0], lbp: [21.2, 4.4], l1t: [21.2, 0.8],
              l1b: [21.2, 3.6], p1u: [24.6, 0], jb: [24.6, 4.4], p1t: [24.6, 1.4], p1b: [24.6, 3.0], g1: [24.6, 5.4] },
    wires: [{ path: ["up", "sa"] }, { path: ["un", "sb"] }, { path: ["lc", "clt"] }, { path: ["clb", "lcb"] },
            { path: ["la", "l1t"] }, { path: ["l1b", "lbp"] }, { path: ["la", "p1u", "p1t"] }, { path: ["p1b", "jb"] },
            { path: ["lbp", "jb"] }, { path: ["jb", "g1"], element: "GND1" }],
    parts: [{ id: "AC", kind: "ac_source", from: "up", to: "un", label: "AC", side: -1 },
            { id: "CL", kind: "capacitor", from: "clt", to: "clb", label: "C", side: -1, arrow: false },
            { id: "LP1", kind: "lamp", from: "l1t", to: "l1b", label: "L", side: 1, arrow: false },
            { id: "P1", kind: "box", from: "p1t", to: "p1b", label: "CH1", side: 1, arrow: false },
            { id: "PE", kind: "earth", at: "g1" }],
    netLabels: { sa: "sa", la: "la" } }),
  probes: [{ id: "CH1", at: "p1t", color: "#e0b000" }],
  undrawn: ["ISO", "ISO2"],
  slots: {
    tr: { choices: {
      direct: { wires: [{ path: ["sa", "ls"], element: "W1" }, { path: ["lsb", "sb"], element: "W2" },
                        { path: ["lc", "la"], element: "W5" }, { path: ["lbp", "lcb"], element: "W6" }] },
      xfmr: {
        points: { t1a: [5.4, 0.8], t1b: [5.4, 3.6], t1c: [6.8, 0.8], t1d: [6.8, 3.6], t1p: [5.4, 0], t1pb: [5.4, 4.4],
                  t1s: [6.8, 0], t1sb: [6.8, 4.4], t2a: [16, 0.8], t2b: [16, 3.6], t2c: [17.4, 0.8], t2d: [17.4, 3.6],
                  t2p: [16, 0], t2pb: [16, 4.4], t2s: [17.4, 0], t2sb: [17.4, 4.4] },
        wires: [{ path: ["sa", "t1p"], element: "W1" }, { path: ["t1pb", "sb"], element: "W2" }, { path: ["t1p", "t1a"] },
                { path: ["t1b", "t1pb"] }, { path: ["t1c", "t1s"] }, { path: ["t1d", "t1sb"] },
                { path: ["t1s", "ls"], element: "W7" }, { path: ["lsb", "t1sb"], element: "W8" },
                { path: ["lc", "t2p"], element: "W9" }, { path: ["t2pb", "lcb"], element: "W10" },
                { path: ["t2p", "t2a"] }, { path: ["t2b", "t2pb"] }, { path: ["t2c", "t2s"] }, { path: ["t2d", "t2sb"] },
                { path: ["t2s", "la"], element: "W5" }, { path: ["lbp", "t2sb"], element: "W6" }],
        parts: [{ id: "T1", kind: "transformer_core", pins: { a1: "t1a", b1: "t1b", a2: "t1c", b2: "t1d" }, core: "closed",
                  label: "T1", windings: ["N₁", "N₂"] },
                { id: "T2", kind: "transformer_core", pins: { a1: "t2a", b1: "t2b", a2: "t2c", b2: "t2d" }, core: "closed",
                  label: "T2", windings: ["N₁", "N₂"] }] } } },
    line: { choices: {
      r0: { wires: [{ path: ["ls", "lc"], element: "W3" }, { path: ["lcb", "lsb"], element: "W4" }] },
      r: { points: { ra: [10.6, 0], rb: [10.6, 4.4] },
           wires: [{ path: ["ls", "ra"], element: "W3" }, { path: ["rb", "lsb"], element: "W4" }],
           parts: [{ id: "RL1", kind: "resistor", from: "ra", to: "lc", label: "R", side: -1 },
                   { id: "RL2", kind: "resistor", from: "lcb", to: "rb", label: "R", side: 1 }] } } },
  },
  scale: { I: 0.25 },
  margin: 2.0,
};

let STYLE = false;
function addStyle() {
  if (STYLE) return;
  STYLE = true;
  document.head.append(el("style", {}, `
.s46-c { flex: 1; min-height: 0; display: flex; gap: 8px; }
.s46-right { display: flex; flex-direction: column; flex: 1 1 45%; min-width: 0; min-height: 0; gap: 4px; }
.s46-plot { flex: 0 0 38%; min-height: 90px; position: relative; }
.s46-plot canvas { width: 100%; height: 100%; display: block; }
.s46-life { margin: 0 0 4px; padding: 4px 8px; border: 1px solid #c0392b; border-left-width: 4px; border-radius: 4px;
  color: #c0392b; font-weight: 600; font-size: 13px; line-height: 1.3; }
/* a refused point keeps the previous point's view (the player does not call the view): its life state must not stay
   under the refusal (step W46c, the screenshot review of demo5; :has() is Baseline since December 2023) */
.dm-stage:has(.dm-refusal:not([hidden])) .s46-life { display: none; }
@media (max-width: 999px) {
  .dm-stage:has(> .s46-c) { aspect-ratio: auto; max-height: none; }
  .dm-stage > div.s46-c { flex: none; min-height: 0; }
  .dm-stage:has(> .s46-c) > .dm-readouts { position: static; border: 0; border-top: 1px solid var(--line); border-radius: 0;
    margin: 0; opacity: 1; font-size: 12.5px; line-height: 1.25; padding: 3px 10px; gap: 1px 8px; max-height: 13vh;
    overflow-y: auto; }
}`));
}

// a duration in two significant digits: «38 s», «1.8 min», «5.6 h» (the estimate is an order of magnitude)
function dur(sec) {
  if (sec < 90) return `${fmt(sec, ".2g")} ${t("s")}`;
  if (sec < 5400) return `${fmt(sec / 60, ".2g")} ${t("min")}`;
  if (sec < 172800) return `${fmt(sec / 3600, ".2g")} ${t("h")}`;
  if (sec < 3.15576e7) return t("{v} days", { v: fmt(sec / 86400, ".2g") });
  return t("{v} years", { v: fmt(sec / 3.15576e7, ".2g") });
}

// the power line's state (review R-E4c P1): the life's range over the assumed temperature of the filament at its
// rating, 2300–2700 K; shown when its shorter end is under the demonstration time
function lifeState(L) {
  if (L.lo_melts) return t("A real bulb may burn out here at once (its filament at the rating assumed at 2700 K) or within {hi} (2300 K assumed): estimated from tungsten's evaporation", { hi: dur(L.hi_s) });
  if (L.hi_s < L.demo_s) return t("A real bulb burns out here within {lo}–{hi} (estimated from tungsten's evaporation; its filament at the rating assumed at 2300–2700 K)", { lo: dur(L.lo_s), hi: dur(L.hi_s) });
  return t("A real bulb may burn out here: its life is estimated at {lo} to {hi} (from tungsten's evaporation; its filament at the rating assumed at 2300–2700 K)", { lo: dur(L.lo_s), hi: dur(L.hi_s) });
}

function localReading(s) {
  const m = /^(-?\d+(?:\.(\d+))?) (V|A)( ~)?$/.exec(String(s));
  return m ? `${fmt(Number(m[1]), `.${(m[2] || "").length}f`)} ${t(m[3])}${m[4] || ""}` : s;
}

export function createView(ctx) {
  addStyle();
  const sch = createSchematic({ title: t("The bench") });
  sch.el.style.minWidth = "240px"; sch.el.style.minHeight = "160px";
  const scopeBox = el("div", { class: "s46-scope", style: { display: "flex", flexDirection: "column", flex: "1 1 auto", minWidth: "0", minHeight: "0" } });
  const plotCv = el("canvas", { class: "s46-curve", role: "img", "aria-label": t("Resonance curve") });
  const plotBox = el("div", { class: "s46-plot", hidden: true }, plotCv);
  const right = el("div", { class: "s46-right" }, scopeBox, plotBox);
  // the power line's state «a real bulb may burn out …» (the owner's choice of 2026-12-13, reviews R-S4d P1, R-E4c P1):
  // the shorter end of the filament's life estimate (2700 K assumed) melting or under the demonstration time
  const lifeBox = el("div", { class: "s46-life", role: "status", hidden: true });
  const left = el("div", { class: "s46-left", style: { display: "flex", flexDirection: "column", flex: "1 1 55%", minWidth: "0", minHeight: "0" } }, lifeBox, sch.el);
  const center = el("div", { class: "s46-c" }, left, right);
  const on = Object.fromEntries(OVERLAYS.map((o) => [o.id, o.default]));
  let header = null, shown = null, narrow = false, phone = false, scope = null, dt = 0, bench = "ring";
  let axis = null, scopeSig = null;
  const perF = new Map();   // the series bench: each frequency's two periods of the scope
  let ringRows = [];
  const apply = () => {
    sch.setVoltages(on.voltages);
    const stack = narrow || bench === "line";     // the power line's wide bench above its scope (review R-S4c V2)
    center.style.flexDirection = stack ? "column" : "row";
    const band = ctx.screen === "watch" && !phone ? WATCH_BAND : 0;
    center.style.paddingBottom = band ? `${band}px` : "";
    const curve = bench === "series";
    plotBox.hidden = !curve;
    if (phone) {
      center.style.height = "";
      sch.el.style.height = `${PHONE_SCH}px`; scopeBox.style.height = "";
      plotBox.style.height = curve ? `${PHONE_PLOT}px` : ""; plotBox.style.flex = "none";   // not the wide 38 %
      left.style.flex = "none"; right.style.flex = "none";
      if (scope) Object.assign(scope.el.firstChild.style, { minHeight: "0", height: `${PHONE_SCOPE}px`, flex: "none" });
    } else {
      center.style.height = ""; sch.el.style.height = ""; scopeBox.style.height = ""; plotBox.style.height = "";
      plotBox.style.flex = ""; left.style.flex = bench === "line" ? "1 1 42%" : "1 1 55%";
      right.style.flex = bench === "line" ? "1 1 58%" : "1 1 45%";
      if (scope) Object.assign(scope.el.firstChild.style, { minHeight: "110px", height: "", flex: "1 1 auto" });
    }
  };
  new ResizeObserver(() => {
    const n = center.clientWidth < NARROW, ph = matchMedia("(max-width: 999px)").matches;
    center.style.flexDirection = n || bench === "line" ? "column" : "row";
    if (n !== narrow || ph !== phone) { narrow = n; phone = ph; apply(); }
    drawCurve();
  }).observe(center);
  phone = matchMedia("(max-width: 999px)").matches;
  apply();

  function makeScope(channels, timeDiv, mode) {
    if (scope && scope.destroy) scope.destroy();
    scopeBox.replaceChildren();
    scope = createScope({ channels: channels.map((c) => ({ id: c.id, label: c.id, perDiv: c.perDiv, offsetDiv: c.offsetDiv || 0,
      probe: `${c.probe}` })), timeDiv, t0: 0, mode, title: t("Oscilloscope"), dt });
    scopeBox.append(scope.el);
    apply();
  }

  // the resonance curve: the rms current at every frequency computed up to the one shown (log f), the shown one marked
  function drawCurve() {
    if (bench !== "series" || plotBox.hidden) return;
    const W = plotCv.clientWidth, H = plotCv.clientHeight;
    if (!W || !H) return;
    const dpr = Math.min(globalThis.devicePixelRatio || 1, 2);
    if (plotCv.width !== Math.round(W * dpr) || plotCv.height !== Math.round(H * dpr)) { plotCv.width = Math.round(W * dpr); plotCv.height = Math.round(H * dpr); }
    const g = fresh2d(plotCv.getContext("2d"), dpr);
    const css = getComputedStyle(document.documentElement);
    const ink = css.getPropertyValue("--fg").trim() || "#222", muted = css.getPropertyValue("--muted").trim() || "#888";
    const F = axis ? axis.frames : [];
    const pts = F.map((fr) => (fr.meta || fr).meas || {}).map((m) => ({ f: m.f, I: m.I })).filter((p) => p.f > 0 && p.I != null);
    const all = header && header.bench ? header.bench.freqs || [] : [];
    const i = axis ? axis.i : -1;
    const left = 46, right = W - 8, top = 8, bot = H - 20;
    g.strokeStyle = muted; g.lineWidth = 1; g.strokeRect(left, top, right - left, bot - top);
    g.font = "11px system-ui, sans-serif"; g.fillStyle = muted;
    if (!all.length || !pts.length) return;
    const fmin = Math.min(...all), fmax = Math.max(...all);
    // the scale of the frequencies reached so far (the sweep's later points do not show through it; review R-S4b V2)
    const seen = pts.slice(0, Math.max(i, 0) + 1);
    const imax = Math.max(...seen.map((p) => p.I)) * 1.1 || 1;
    const px = (f) => left + (Math.log(f / fmin) / Math.log(fmax / fmin)) * (right - left);
    const py = (v) => bot - (v / imax) * (bot - top);
    g.textAlign = "left"; g.fillText(siText(fmin, "Hz", 3), left, H - 6);
    g.textAlign = "right"; g.fillText(siText(fmax, "Hz", 3), right, H - 6);
    g.fillText(siText(imax, "A", 2), left - 4, top + 10); g.fillText("0", left - 4, bot);
    g.save(); g.translate(10, (top + bot) / 2); g.rotate(-Math.PI / 2); g.textAlign = "center"; g.fillText(t("I (rms)"), 0, 0); g.restore();
    g.fillStyle = ink;
    pts.forEach((p, k) => {
      if (k > i) return;
      g.beginPath(); g.arc(px(p.f), py(p.I), k === i ? 4.5 : 2.6, 0, 2 * Math.PI);
      g.fillStyle = k === i ? "#e8590c" : "#1971c2"; g.fill();
    });
    plotCv.__curve = { n: Math.min(i + 1, pts.length), i, f: pts[i] ? pts[i].f : null };
  }

  return {
    center,
    quantSafe: QUANT_SAFE,
    overlays: OVERLAYS.map((o) => ({ ...o, label: t(o.label) })),  // i18n-msgids: "node voltages"
    setOverlay(id, v) { on[id] = !!v; apply(); ctx.requestRender && ctx.requestRender(); },
    setAxis(a) { axis = a; ctx.requestRender && ctx.requestRender(); },
    reset() { header = null; shown = null; perF.clear(); ringRows = []; scopeSig = null; if (scope) scope.reset(); apply(); },
    onHeader(h) {
      header = h;
      perF.clear(); ringRows = []; scopeSig = null;
      const c = h.circuit || {}, S = h.scope || {}, B = h.bench || {};
      bench = S.bench || "ring";
      const life = bench === "line" ? B.life : null;
      lifeBox.hidden = !(life && (life.lo_melts || (life.lo_s !== null && life.lo_s < life.demo_s)));
      if (!lifeBox.hidden) lifeBox.textContent = lifeState(life);
      const base = bench === "ring" ? LAYOUT_RING : bench === "series" ? LAYOUT_SERIES : bench === "line" ? LAYOUT_LINE : LAYOUT_XFMR;
      const L = compose(base, c.slots || {});
      const relabel = (id, patch) => { const k = L.parts.findIndex((q) => q.id === id); if (k >= 0) L.parts[k] = { ...L.parts[k], ...patch }; };
      if (bench === "ring") {
        relabel("C1", { value: `${fmt(B.C_uF, ".3g")} ${t("µF")}` });
        relabel("L1", { value: (B.coil || "").replace("_", " ") });
        relabel("R1", { value: B.R ? siText(B.R, "Ω", 3) : undefined });
        relabel("PS", { value: siText(B.V, "V", 3) });
      } else if (bench === "series") {
        relabel("C1", { value: `${fmt(B.C_uF, ".3g")} ${t("µF")}` });
        relabel("L1", { value: (B.coil || "").replace("_", " "), core: B.core === "closed" ? "closed" : "none" });
        relabel("R1", { value: B.R ? siText(B.R, "Ω", 3) : undefined });
        relabel("G", { value: `${fmt(B.Vpp, ".3g")} ${t("Vpp")}` });
      } else if (bench === "line") {
        const nl = String(B.N_low || "");
        relabel("T1", { windings: [nl, "1000"] });         // 562 13 (A–E 250 or A–M 125 turns) : 562 15
        relabel("T2", { windings: ["1000", nl] });
        if (B.R_line) { relabel("RL1", { value: siText(B.R_line, "Ω", 3) }); relabel("RL2", { value: siText(B.R_line, "Ω", 3) }); }
        relabel("LP1", { value: "2.5 V 0.1 A" });  // i18n-msgids: "2.5 V 0.1 A"
        // on a phone the supply's and the line capacitance's values are left to the header and the drawer (room)
        if (!phone) relabel("CL", { value: siText(B.C_line, "F", 2) });
        if (!phone) relabel("AC", { value: `${fmt(B.U_set, ".2g")} ${t("V")} 50 ${t("Hz")}` });
      } else {
        relabel("T", { windings: [String(B.N1), String(B.N2)], value: `${(B.primary || "").replace("_", " ")} : ${(B.secondary || "").replace("_", " ")}` });
        relabel("RL", { value: { r100: "100 Ω", r10: "10 Ω", r1: "1 Ω" }[B.load] });  // i18n-msgids: "100 Ω" "10 Ω" "1 Ω"
        relabel("AC", { value: "9 V 50 Hz" });  // i18n-msgids: "9 V 50 Hz"
      }
      sch.setLayout(L, c.netlist || null);
      dt = S.dt || 0;
      if (bench !== "series") makeScope(S.channels, S.timeDiv, S.mode || "sweep");
      apply();
    },
    onMessage(meta, blobs) {
      if (meta.type !== "scope" || !blobs || !blobs.s) return;
      const r = Float64Array.from(blobs.s);
      if (bench === "series") { perF.set(meta.f, r); return; }
      const nc = ((header && header.scope && header.scope.channels) || [0, 0]).length + 1;   // t, then each channel
      if (dt > 0) for (let k = 0; k < r.length; k += nc) r[k] = Math.round(r[k] / dt) * dt;
      if (scope) scope.push(r, nc);
    },
    render(frame, tt) {
      if (!header || !frame) return;
      shown = frame;
      const readings = Object.fromEntries(Object.entries(frame.readings || {}).map(([k, v]) => [k, localReading(v)]));
      sch.setState({ i: frame.circuit.i, v: frame.circuit.v, lamps: frame.lamps || {}, switches: frame.switches || {}, blown: {}, readings });
      if (bench === "series") {
        const f = frame.meas ? frame.meas.f : null;
        const sig = `${f}`;
        if (sig !== scopeSig && perF.has(f)) {
          scopeSig = sig;
          const S = header.scope || {}, sc = frame.scale || {};
          dt = 0;
          makeScope(S.channels.map((c) => ({ ...c, perDiv: sc[c.id] || 1 })), frame.timeDiv, "fixed");
          scope.push(perF.get(f), 3);
        }
        if (scope) scope.render(Infinity);
        drawCurve();
      } else if (scope) {
        if (frame.cursors) scope.setCursors(frame.cursors);
        scope.render(frame.cursors ? Infinity : (frame.circuit.t ?? tt));
      }
      center.__circuit = { t: frame.circuit.t, meas: frame.meas, scope: scope ? scope.info() : null, bench };
      sch.canvas.__layout = { schematic: true, w: sch.canvas.clientWidth, h: sch.canvas.clientHeight };
    },
    get shown() { return shown; },
  };
}

export { siText };
