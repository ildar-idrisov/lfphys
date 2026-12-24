// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// The circuit worlds' schematic and oscilloscope (EX3 step F-S, design
// lfphys/sources/explore_EX3_electricity_2026-11-29_design.md §1.4, §3.1, §6; schematic.js, scope.js):
//  - a bench's slots composed into one point's drawing (a choice by name, the first by default, an unknown one refused);
//  - the drawn points the wires join, named by the circuit computed (its terminals), and the drawing checked against it:
//    a part drawn on other nodes, an element computed but not drawn, a node drawn twice without a wire;
//  - each wire's current from the parts' currents by Kirchhoff's current law on the node's tree of wires (a series loop,
//    a junction's split, a lead that is a computed element, a ground symbol taking the rest, a loop of wires refused,
//    currents that do not add up to zero listed);
//  - the numbers: SI prefixes in both languages, the width's one fixed scale, the arrow's direction, the scale bar;
//  - the scope: the 1–2–5 knobs, «… /div», the sweep's window, the sample at or before a moment (never interpolated),
//    the peak detector keeping a one-sample spike among 10⁵ samples and drawing sparse samples exactly, the screen's y;
//  - EX4 step F-S4 (design lfphys/sources/explore_EX4_2026-12-07_design.md §3–§5): the new kinds — a coil on an iron
//    core, a transformer on its core with or without the yoke, a cell with its internal resistance, a resistance wire on
//    its board, a slide rheostat, a two-way switch, an instrument's protective earth — their pins, settings, geometry,
//    nodes, Kirchhoff's law with their currents, their own consistency and the accessible list's ends;
//  - AB4-c step F-S5 (design lfphys/sources/explore_AB4_2026-12-19_design.md §4.1–§4.3): the bodies drawn to scale — a
//    magnet in a coil or a tube, Lenz's rings on their bar, a lever with holes, slotted masses, pulleys and their rope, a
//    block on an incline, a spring dynamometer — their refusals, their geometry from the world's sizes and the frame's
//    pose (each sign, scale and direction pinned by a number), and their absence from the circuit's bookkeeping; after
//    review AB4-FS5: the placement over the bodies' travels, a turning magnet, a block of sheaves, a dimension and the
//    lever's hole numbers, felt and masses standing on a block, and what each body's drawing says (bodyView: every
//    text, arrow, glyph and colour role) and how its items are painted (paintItems on a recording context).
// Run from visualizations/: node --test player/js/tests/*.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { setCatalogue } from "../i18n.js";
import { arrowSign, compose, coreSegments, designator, displayText, earthNode, endName, frameOf, groups, KINDS, niceBar, nodesOf, partPaths,
         partProblems, pinsOf, placement, rheostatGeometry, siText, switch2Geometry, switchPos, transformerGeometry, widthOf, wireCurrents,
         BODY_KINDS, bodyGeometry, circulationMark, dirOf, isBody, majorStep, perp, ropeGeometry, topFlow,
         bodyExtent, bodyPoses, bodyView, drawOrder, frameBodies, lengthText, paintItems, qtyText, turn } from "../schematic.js";
import { columns, divText, onGrid, sampleIndexAt, step125, sweepWindow, yOf } from "../scope.js";

setCatalogue("en", {});
// a polygon's box [x0, y0, x1, y1]
const boxOf = (pts) => [Math.min(...pts.map((q) => q[0])), Math.min(...pts.map((q) => q[1])), Math.max(...pts.map((q) => q[0])), Math.max(...pts.map((q) => q[1]))];
const close = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol * Math.max(1, Math.abs(b)), `${msg}: ${a} vs ${b}`);

// the toy's bench (tests/site_worlds/s96_circuit_toy): a supply, a switch, an ammeter in series or across the element,
// the element a resistor with a capacitor or a lamp, a voltmeter across the element
const BENCH = {
  points: { p: [0, 0], a: [2, 0], m: [3, 0], n: [5, 0], b: [6, 0], bm: [8, 0], b3: [10, 0], c: [6, 2],
            g0: [0, 4], g1: [6, 4], gm: [8, 4], g3: [10, 4] },
  parts: [{ id: "B", kind: "dc_source", from: "p", to: "g0" }, { id: "S", kind: "switch", from: "p", to: "a", closed: true },
          { id: "V", kind: "voltmeter", from: "b3", to: "g3" }, { id: "gnd", kind: "ground", at: "g0" }],
  wires: [{ path: ["a", "m"] }, { path: ["n", "b"] }, { path: ["b", "bm"] }, { path: ["bm", "b3"] },
          { path: ["g0", "g1"] }, { path: ["g1", "gm"] }, { path: ["gm", "g3"] }],
  slots: {
    ammeter: { choices: { series: { parts: [{ id: "A", kind: "ammeter", from: "m", to: "n" }] },
                          across: { wires: [{ path: ["m", "n"] }], parts: [{ id: "A", kind: "ammeter", from: "bm", to: "gm" }] } } },
    element: { choices: { rc: { parts: [{ id: "R", kind: "resistor", from: "b", to: "c" }, { id: "C", kind: "capacitor", from: "c", to: "g1" }] },
                          lamp: { parts: [{ id: "L", kind: "lamp", from: "b", to: "g1" }] } } },
  },
  scale: { I: 1 },
};
const NET = { series_rc: { B: ["p", "0"], S: ["p", "a"], A: ["a", "b"], R: ["b", "c"], C: ["c", "0"], V: ["b", "0"] },
              across_lamp: { B: ["p", "0"], S: ["p", "b"], A: ["b", "0"], L: ["b", "0"], V: ["b", "0"] } };

test("F-S: a point's bench is its slots' choices; the first by default; an unknown choice or point refused", () => {
  const L = compose(BENCH, { ammeter: "across", element: "lamp" });
  assert.deepEqual(L.chosen, { ammeter: "across", element: "lamp" });
  assert.deepEqual(L.parts.map((p) => p.id).sort(), ["A", "B", "L", "S", "V", "gnd"]);
  assert.equal(L.parts.find((p) => p.id === "A").from, "bm");
  assert.deepEqual(compose(BENCH).chosen, { ammeter: "series", element: "rc" });
  assert.deepEqual(compose({ ...BENCH, slots: { ...BENCH.slots, element: { ...BENCH.slots.element, default: "lamp" } } }).chosen.element, "lamp");
  assert.throws(() => compose(BENCH, { ammeter: "parallel" }), /no choice parallel/);
  assert.throws(() => compose({ ...BENCH, parts: [...BENCH.parts, { id: "X", kind: "resistor", from: "p", to: "zz" }] }), /unknown point zz/);
  assert.throws(() => compose({ ...BENCH, parts: [...BENCH.parts, { id: "S", kind: "fuse", from: "p", to: "a" }] }), /two parts named S/);
  assert.throws(() => compose({ ...BENCH, parts: [{ id: "Q", kind: "valve", from: "p", to: "a" }] }), /unknown kind valve/);
});

test("F-S: the wires join drawn points into nodes, named by the circuit computed; the drawing checked against it", () => {
  const L = compose(BENCH, { ammeter: "series", element: "rc" });
  const g = groups(L);
  assert.equal(g.a, g.m); assert.equal(g.b, g.b3); assert.notEqual(g.a, g.b); assert.equal(g.g0, g.g3);
  const r = nodesOf(L, NET.series_rc);
  assert.deepEqual(r.problems, []);
  assert.deepEqual([r.nodeOf.m, r.nodeOf.n, r.nodeOf.bm, r.nodeOf.c, r.nodeOf.g3], ["a", "b", "b", "c", "0"]);
  // the ammeter across the lamp: the wire m–n makes a and b one node (the switch's second terminal is b)
  const X = compose(BENCH, { ammeter: "across", element: "lamp" }), rx = nodesOf(X, NET.across_lamp);
  assert.deepEqual(rx.problems, []);
  assert.equal(rx.nodeOf.a, "b"); assert.equal(rx.nodeOf.gm, "0");
  // a drawing that is not the circuit computed: said, never hidden
  const wrong = nodesOf(X, NET.series_rc);
  assert.ok(wrong.problems.some((p) => p.kind === "joined"), JSON.stringify(wrong.problems));
  assert.ok(wrong.problems.some((p) => p.kind === "not_drawn" && /^R /.test(p.text)));
  assert.ok(wrong.problems.some((p) => p.kind === "not_computed" && /^L /.test(p.text)));
  const split = nodesOf({ ...L, wires: L.wires.filter((w) => !(w.path[0] === "bm" && w.path[1] === "b3")) }, NET.series_rc);
  assert.ok(split.problems.some((p) => p.kind === "split"), JSON.stringify(split.problems));
  assert.ok(nodesOf(L, { ...NET.series_rc, Rlead: ["a", "b"] }).problems.some((p) => p.kind === "not_drawn"));
  assert.deepEqual(nodesOf({ ...L, undrawn: ["Rlead"] }, { ...NET.series_rc, Rlead: ["a", "b"] }).problems, []);
});

test("F-S: every wire's current by Kirchhoff's current law: a series loop, along each wire's direction", () => {
  const L = compose(BENCH, { ammeter: "series", element: "rc" });
  const iL = 4.9e-3, iV = 4.0e-7;  // the loop's current and the voltmeter's
  const I = { B: -(iL + iV), S: iL + iV, A: iL + iV, R: iL, C: iL, V: iV };
  const r = wireCurrents(L, I);
  assert.deepEqual(r.problems, []); assert.deepEqual(r.missing, []);
  const at = (a, b) => { const w = L.wires.findIndex((x) => x.path[0] === a && x.path[1] === b); return r.current.get(`w${w}:0`); };
  close(at("a", "m"), iL + iV, 1e-12, "a→m");
  close(at("n", "b"), iL + iV, 1e-12, "n→b");
  close(at("b", "bm"), iV, 1e-9, "b→bm: the voltmeter's");
  close(at("g0", "g1"), -(iL + iV), 1e-12, "g0→g1: the return, against the wire's direction");
  close(at("gm", "g3"), -iV, 1e-9, "gm→g3");
});

test("F-S: a junction splits the current; a lead that is a computed element; a loop of wires refused; a wrong sum listed", () => {
  const L = compose({ points: { p: [0, 0], j: [2, 0], q: [4, 0], k: [4, 2], z: [0, 4], y: [4, 4] },
    parts: [{ id: "B", kind: "battery", from: "p", to: "z" }, { id: "R1", kind: "resistor", from: "q", to: "y" },
            { id: "R2", kind: "resistor", from: "k", to: "y" }, { id: "gnd", kind: "ground", at: "z" }],
    wires: [{ path: ["p", "j"], element: "lead" }, { path: ["j", [3, 0], "q"] }, { path: ["j", [2, 2], "k"] }, { path: ["y", "z"] }] });
  const I = { B: -3, R1: 1, R2: 2, lead: 3 };
  const r = wireCurrents(L, I);
  assert.deepEqual(r.problems, []);
  assert.equal(r.current.get("w0:0"), 3);  // the lead: its own computed current
  assert.equal(r.current.get("w1:0"), 1); assert.equal(r.current.get("w2:0"), 2); assert.equal(r.current.get("w3:0"), 3);
  const bad = wireCurrents({ ...L, parts: L.parts.filter((p) => p.kind !== "ground") }, { ...I, R2: 2.5 });
  assert.ok(bad.problems.some((p) => p.kind === "kcl"), JSON.stringify(bad.problems));
  // with the ground symbol at z the rest goes to the ground (the only node it is on): no complaint there
  assert.deepEqual(wireCurrents(L, { ...I, R2: 2.5, B: -3.5, lead: 3.5 }).problems, []);
  const loop = wireCurrents({ ...L, wires: [...L.wires, { id: "extra", path: ["q", "k"] }] }, I);
  assert.ok(loop.problems.some((p) => p.kind === "loop"));
  assert.equal(loop.current.get("extra:0"), null);
  assert.deepEqual(wireCurrents(L, { B: -3, R1: 1 }).missing.sort(), ["R2", "lead"]);
});

test("EX3 step I: a designator is drawn as written, a display's numbers and units in the viewer's language", () => {
  // the merged catalogue holds other worlds' units under the same letters: «C» a coulomb, «D» a dioptre, «T» a tesla
  setCatalogue("ru", { C: "Кл", D: "дптр", T: "Тл", CH1: "К1", V: "В", A: "А", mA: "мА", "Ω": "Ом", "µF": "мкФ", W: "Вт",  // i18n-ok: the Russian catalogue under test
                       "100 Ω": "100 Ом (номинал)" });  // i18n-ok: the Russian catalogue under test
  assert.deepEqual(["C", "D", "T", "CH1", "QA"].map(designator), ["C", "D", "T", "CH1", "QA"]);
  assert.equal(designator({ $t: "C" }), "Кл");  // a text the world passes on purpose is rendered  // i18n-ok: the catalogue under test
  assert.equal(displayText("13.94 V"), "13,94 В");  // i18n-ok: the Russian catalogue under test
  assert.equal(displayText("-0.255 mA"), "−0,255 мА");  // i18n-ok: the Russian catalogue under test
  assert.equal(displayText("10.87 V ~"), "10,87 В ~");  // i18n-ok: the Russian catalogue under test
  assert.equal(displayText("0.9 Ω H"), "0,9 Ом H");  // the hold's «H» after the unit is not a henry  // i18n-ok: the catalogue under test
  assert.equal(displayText("12 V 5 W"), "12 В 5 Вт");  // i18n-ok: the Russian catalogue under test
  assert.equal(displayText("1000 µF"), "1000 мкФ");  // the digits as written: no grouping  // i18n-ok: the catalogue under test
  assert.equal(displayText("100 Ω"), "100 Ом (номинал)");  // a value the catalogue translates whole  // i18n-ok: the catalogue under test
  assert.deepEqual(["OL", "", "C1", "x2 V"].map(displayText), ["OL", "", "C1", "x2 V"]);
  setCatalogue("en", {});
  assert.deepEqual(["13.94 V", "-0.255 mA", "OL", "1000 µF"].map(displayText), ["13.94 V", "-0.255 mA", "OL", "1000 µF"]);
});

test("F-S: values with SI prefixes in the viewer's language; the width's fixed scale; the arrow's direction", () => {
  setCatalogue("en", {});
  assert.equal(siText(4.9712e-3, "A"), "4.97 mA");
  assert.equal(siText(0.26, "A"), "260 mA");
  assert.equal(siText(3.69, "A"), "3.69 A");
  assert.equal(siText(0.9997, "A"), "1 A");  // 999.7 mA rounds to 1000: the next prefix
  assert.equal(siText(3.5e-7, "A"), "350 nA");
  assert.equal(siText(1e7, "Ω"), "10 MΩ");
  assert.equal(siText(-12.73, "V"), "−12.7 V");
  assert.equal(siText(0, "A"), "0 A");
  assert.equal(siText(NaN, "A"), "—");
  setCatalogue("ru", { mA: "мА", V: "В", "kΩ": "кОм" });  // i18n-ok: the Russian catalogue under test
  assert.equal(siText(4.9712e-3, "A"), "4,97 мА");  // i18n-ok: the Russian catalogue under test
  assert.equal(siText(11.65, "V", 4), "11,65 В");  // i18n-ok: the Russian catalogue under test
  assert.equal(siText(2200, "Ω"), "2,2 кОм");  // i18n-ok: the Russian catalogue under test
  setCatalogue("en", {});
  assert.deepEqual(widthOf(0, 1), { w: 1.5, over: false });
  assert.deepEqual(widthOf(1, 1), { w: 9, over: false });
  assert.deepEqual(widthOf(-5.7, 1), { w: 9, over: true });
  assert.ok(widthOf(0.2, 1).w < widthOf(0.4, 1).w && widthOf(0.4, 1).w === widthOf(-0.4, 1).w);
  close(widthOf(0.5, 2).w, 1.5 + 7.5 * 0.25, 1e-15, "linear");
  assert.equal(widthOf(null, 1).w, 1.5);
  assert.deepEqual([arrowSign(2e-3), arrowSign(-1e-9), arrowSign(0), arrowSign(null), arrowSign(NaN)], [1, -1, 0, 0, 0]);
  assert.deepEqual([niceBar(73), niceBar(30), niceBar(19.9), niceBar(0.7), niceBar(0)], [50, 20, 10, 0.5, 0]);
  const P = placement(compose(BENCH), 390, 260);
  assert.ok(P.ox + 0 * P.k >= 0 && P.ox + 10 * P.k <= 390 && P.oy + 4 * P.k <= 260, JSON.stringify(P));
  const Q = placement(compose({ ...BENCH, margin: 2 }), 390, 260);  // a wider margin for the labels: the same centre
  assert.ok(Math.abs(Q.k - 390 / 14) < 1e-12 && Math.abs(Q.ox - 2 * Q.k) < 1e-9, JSON.stringify(Q));
});

test("EX3 step I scope: a quantised time column put back on the world's sample grid", () => {
  // u16 over 0 … 0.1 s: steps of 1.5 µs; the samples are every 10 µs; k·dt as the world computes it
  const dt = 1e-5, span = 0.1, q = (x) => Math.round((x / span) * 65535) / 65535 * span;
  for (const k of [0, 1, 7, 2500, 9999, 10000]) assert.equal(onGrid(q(k * dt), dt), k * dt, `sample ${k}`);
});

test("F-S scope: the knobs, «/div», the sweep's window", () => {
  assert.ok([1e-9, 2e-6, 5e-3, 0.1, 1, 20, 500].every(step125));
  assert.ok(![3e-3, 0.25, 7, 0, -1].some(step125));
  assert.equal(divText(0.5, "s"), "500 ms/div");
  assert.equal(divText(2, "V"), "2 V/div");
  assert.equal(divText(0.02, "A"), "20 mA/div");
  assert.deepEqual(sweepWindow(0, 0, 5), [0, 5]);
  assert.deepEqual(sweepWindow(3, 0, 5), [0, 5]);
  assert.deepEqual(sweepWindow(5, 0, 5), [0, 5]);  // the screen's end stays on that screen
  assert.deepEqual(sweepWindow(5.01, 0, 5), [5, 10]);
  assert.deepEqual(sweepWindow(17, 0, 5, "fixed"), [0, 5]);
  assert.deepEqual(sweepWindow(0.1, 0.06, 0.02), [0.08, 0.1]);
});

test("F-S scope: the sample at or before a moment; the peak detector keeps a spike and draws sparse samples exactly", () => {
  const ts = Float64Array.from([0, 0.01, 0.02, 0.05]);
  assert.deepEqual([sampleIndexAt(ts, -1), sampleIndexAt(ts, 0), sampleIndexAt(ts, 0.015), sampleIndexAt(ts, 0.02), sampleIndexAt(ts, 9)], [-1, 0, 1, 2, 3]);
  assert.equal(sampleIndexAt(ts, 0.03 - 0.01), 2);  // 0.019999… is 0.02 within the round-off
  assert.equal(sampleIndexAt(new Float64Array(0), 1), -1);
  const N = 100001, T = new Float64Array(N), Y = new Float64Array(N);
  for (let i = 0; i < N; i++) { T[i] = (i * 0.02) / (N - 1); Y[i] = Math.sin(2 * Math.PI * 50 * T[i]); }
  Y[31234] = 7.5;  // one sample: a spike of one 0.2 µs step on a 20 ms screen
  const c = columns(T, Y, 0, 0.02, 400);
  assert.equal(Math.max(...c.hi), 7.5);
  assert.equal([...c.count].reduce((s, x) => s + x, 0), N);
  close(Math.max(...c.hi.filter((v) => v < 7)), 1, 1e-6, "the sine's peak");
  const sparse = columns(ts, Float64Array.from([1, 2, 3, 4]), 0, 0.05, 100);
  const got = [...sparse.count.keys()].filter((k) => sparse.count[k]).map((k) => [k, sparse.first[k], sparse.last[k]]);
  assert.deepEqual(got, [[0, 1, 1], [20, 2, 2], [40, 3, 3], [99, 4, 4]]);
  const upTo = columns(ts, Float64Array.from([1, 2, 3, 4]), 0, 0.05, 100, 0.015);
  assert.equal([...upTo.count].reduce((s, x) => s + x, 0), 2);  // drawn up to the moment shown
  assert.equal(yOf(0, 2, 0, 400), 200); assert.equal(yOf(2, 2, 0, 400), 150); assert.equal(yOf(0, 2, -3, 400), 350);
});

test("F-S: multi-terminal parts: a MOSFET's and a transformer's pin currents in Kirchhoff's law; their nodes by pin", () => {
  const L = compose({
    points: { vd: [0, 0], d: [3, 0], g: [2, 2], s: [3, 3], z: [0, 3], a1: [6, 0], b1: [6, 2], a2: [8, 0], b2: [8, 2], q: [10, 0], r: [10, 2] },
    parts: [{ id: "B", kind: "dc_source", from: "vd", to: "z" }, { id: "M", kind: "mosfet", pins: { d: "d", g: "g", s: "s" } },
            { id: "VG", kind: "dc_source", from: "g", to: "z" }, { id: "T", kind: "transformer", pins: { a1: "a1", b1: "b1", a2: "a2", b2: "b2" } },
            { id: "RL", kind: "resistor", from: "q", to: "r" }, { id: "gnd", kind: "ground", at: "z" }],
    wires: [{ path: ["vd", "d"] }, { path: ["s", "z"] }, { path: ["d", "a1"] }, { path: ["b1", [6, 3], "s"] }, { path: ["a2", "q"] }, { path: ["b2", "r"] }],
  });
  // the drain takes 2 A and the primary 0.5 A from the supply; the gate takes none; the secondary drives the load
  const I = { B: -2.5, "M.d": 2, "M.g": 0, "M.s": -2, VG: 0, "T.a1": 0.5, "T.b1": -0.5, "T.a2": -0.25, "T.b2": 0.25, RL: 0.25 };
  const r = wireCurrents(L, I);
  assert.deepEqual(r.problems, []); assert.deepEqual(r.missing, []);
  assert.equal(r.current.get("w0:0"), 2.5);   // vd → d: the drain's 2 A and the primary's 0.5 A
  assert.equal(r.current.get("w2:0"), 0.5);   // d → a1
  assert.equal(r.current.get("w3:0"), 0.5);   // b1 → (corner) → s
  assert.equal(r.current.get("w1:0"), 2.5);   // s → z
  assert.equal(r.current.get("w4:0"), 0.25);  // a2 → q: the secondary drives the load
  const NL = { B: ["dd", "0"], M: ["dd", "gg", "0"], VG: ["gg", "0"], T: ["dd", "0", "o", "o2"], RL: ["o", "o2"] };
  const n = nodesOf(L, NL);
  assert.deepEqual(n.problems, []);
  assert.deepEqual([n.nodeOf.vd, n.nodeOf.d, n.nodeOf.g, n.nodeOf.s, n.nodeOf.b1, n.nodeOf.q, n.nodeOf.r], ["dd", "dd", "gg", "0", "0", "o", "o2"]);
  const wrongPin = nodesOf(L, { ...NL, M: ["gg", "dd", "0"] });  // the gate and the drain swapped
  assert.ok(wrongPin.problems.some((p) => p.kind === "joined"), JSON.stringify(wrongPin.problems));
});

test("review EX3-circuits S8: the accessible list names a part's ends by the parts and the ground they meet", () => {
  const L = { points: { p: [0, 0], a: [2, 0], b: [4, 0], g: [0, 2] },
              parts: [{ id: "B", kind: "dc_source", from: "p", to: "g" }, { id: "R1", kind: "resistor", from: "a", to: "b", label: "R1" },
                      { id: "D1", kind: "diode", from: "p", to: "a", label: "D1" }, { id: "C1", kind: "capacitor", from: "b", to: "g", label: "C1" },
                      { id: "gnd", kind: "ground", at: "g" }],
              wires: [] };
  const nodeOf = { p: "in", a: "k", b: "out", g: "0" };
  assert.equal(endName(L, nodeOf, "a", "R1"), "D1");
  assert.equal(endName(L, nodeOf, "b", "R1"), "C1");
  assert.equal(endName(L, nodeOf, "g", "C1"), "ground, B");
  assert.equal(endName(L, nodeOf, "zz", "C1"), "—");
  for (const pt of ["a", "b", "g"]) assert.ok(!/^[a-z]$/.test(endName(L, nodeOf, pt, "R1")), "no internal point id");
});

// --- EX4 step F-S4: the new kinds ------------------------------------------------------------------------------------------
const near = (P, Q, tol, msg) => assert.ok(Math.hypot(P[0] - Q[0], P[1] - Q[1]) <= tol, `${msg}: [${P}] vs [${Q}]`);

test("F-S4: the new kinds' pins; their settings refused when they cannot be drawn", () => {
  const pts = { a: [0, 0], b: [4, 0], c: [2, 2], d: [6, 0], e: [6, 2] };
  const one = (part) => compose({ points: pts, parts: [part] }).parts[0];
  assert.deepEqual(pinsOf(one({ id: "L", kind: "inductor_core", from: "a", to: "b", core: "open" })), [["from", "a"], ["to", "b"]]);
  assert.deepEqual(pinsOf(one({ id: "G", kind: "cell", from: "a", to: "b", internal: true })), [["from", "a"], ["to", "b"]]);
  assert.deepEqual(pinsOf(one({ id: "W", kind: "resistance_wire", from: "a", to: "b" })), [["from", "a"], ["to", "b"]]);
  assert.deepEqual(pinsOf(one({ id: "Rh", kind: "rheostat", pins: { a: "a", b: "b", w: "c" }, pos: 0.3 })), [["a", "a"], ["b", "b"], ["w", "c"]]);
  assert.deepEqual(pinsOf(one({ id: "S", kind: "switch2", pins: { c: "a", a: "d", b: "e" }, pos: "b" })), [["c", "a"], ["a", "d"], ["b", "e"]]);
  assert.deepEqual(pinsOf(one({ id: "T", kind: "transformer_core", pins: { a1: "a", b1: "c", a2: "d", b2: "e" }, core: "closed" })).map((x) => x[0]), ["a1", "b1", "a2", "b2"]);
  assert.deepEqual(pinsOf(one({ id: "PE", kind: "earth", at: "c" })), [["at", "c"]]);
  assert.equal(earthNode({ kind: "earth", at: "c" }), "0"); assert.equal(earthNode({ kind: "earth", at: "c", node: "pe" }), "pe");
  assert.equal(earthNode({ kind: "ground", at: "c", node: "pe" }), "0");  // a ground symbol is always the reference
  for (const k of ["inductor_core", "cell", "resistance_wire", "rheostat", "switch2", "transformer_core", "earth"]) assert.ok(KINDS[k], k);
  const refuse = (part, rx) => assert.throws(() => compose({ points: pts, parts: [part] }), rx);
  refuse({ id: "L", kind: "inductor_core", from: "a", to: "b", core: "half" }, /core is half/);
  refuse({ id: "Rh", kind: "rheostat", pins: { a: "a", b: "b", w: "c" }, pos: 1.2 }, /slider at 1.2/);
  refuse({ id: "Rh", kind: "rheostat", pins: { a: "a", b: "b", w: "c" } }, /slider at undefined/);
  refuse({ id: "Rh", kind: "rheostat", pins: { a: "a", b: "b", w: "zz" }, pos: 0 }, /unknown point zz/);
  refuse({ id: "S", kind: "switch2", pins: { c: "a", a: "d", b: "e" }, pos: "c" }, /position is c/);
  refuse({ id: "T", kind: "transformer_core", pins: { a1: "a", b1: "c", a2: "d", b2: "e" }, windings: ["250"] }, /two texts/);
  refuse({ id: "PE", kind: "earth", at: "q" }, /unknown point q/);
  assert.deepEqual(one({ id: "S", kind: "switch2", pins: { c: "a", a: "d", b: "e" }, pos: null }).pos, null);  // between the contacts
});

test("F-S4: the geometry — the core's line and its gap, the slider on the winding, the blade on its contact, the windings facing the core", () => {
  const f = frameOf([10, 20], [10, 120], -1);  // a vertical part drawn to its other side
  near(f.at(...f.local([37, 55])), [37, 55], 1e-12, "local and at are inverse");
  near(f.at(-50, 0), [10, 20], 1e-12, "from"); assert.deepEqual(f.n, [1, -0]);
  assert.deepEqual(coreSegments("closed", 20, 6), [[-20, 20]]);
  assert.deepEqual(coreSegments("open", 20, 6), [[-20, -3], [3, 20]]);  // IEC A00127: the line interrupted, a gap
  assert.deepEqual(coreSegments("none", 20, 6), []);
  // the rheostat: A (0,0) → B (200,0), the slider's pin W above the winding (y < 0)
  const R = (pos) => rheostatGeometry([0, 0], [200, 0], [150, -40], pos, 20);
  assert.equal(R(0).hb, 60);  // 0.3 of the length, longer than a resistor's body
  near(R(0).tip, [40, -6.4], 1e-9, "pos 0: the contact at the winding's a end, on W's side");
  near(R(1).tip, [160, -6.4], 1e-9, "pos 1: at b");
  near(R(0.25).tip, [70, -6.4], 1e-9, "pos 0.25");
  near(R(0.25).top, [70, -40], 1e-9, "the arrow's top at W's height");
  near(R(0.25).lead.at(-1), [150, -40], 1e-12, "the slider's lead ends at W");
  near(rheostatGeometry([0, 0], [200, 0], [100, 5], 0.5, 20).tip, [100, 6.4], 1e-9, "W below: the contact on the lower edge");
  // the two-way switch: C (0,0), a above-right, b below-right
  const S = (pos) => switch2Geometry([0, 0], [100, -30], [100, 30], pos, 20);
  near(S("a").end, S("a").ka, 1e-12, "on a"); near(S("b").end, S("b").kb, 1e-12, "on b");
  assert.ok(S("a").ka[1] < 0 && S("a").kb[1] > 0, "a's contact on a's side");
  const bl = (G) => Math.hypot(G.end[0] - G.pivot[0], G.end[1] - G.pivot[1]);
  assert.ok(Math.abs(bl(S("a")) - 38.4) < 1e-9 && Math.abs(bl(S("b")) - 38.4) < 1e-9, "the blade 1.6 × the contacts' 24 px off the axis");
  assert.equal(S("a").yk, 24);  // the contacts spread toward the pins (30 px off the axis), at most 1.2·hh
  const nearPins = switch2Geometry([0, 0], [100, -5], [100, 5], "a", 20);
  assert.deepEqual([nearPins.yk, nearPins.blade], [12, 28]);  // pins close to the axis: 0.6·hh, the blade 1.4·hh
  for (const k of ["ka", "kb"]) assert.ok(Math.hypot(S(null).end[0] - S(null)[k][0], S(null).end[1] - S(null)[k][1]) > 5, "between: touching neither");
  near(S("a").leadA.at(-1), [100, -30], 1e-12, "a's lead ends at A"); near(S("a").leadB.at(-1), [100, 30], 1e-12, "b's lead ends at B");
  near(switch2Geometry([0, 0], [100, 30], [100, -30], "a", 20).end, [S("a").kb[0], 24], 1e-9, "a below: its contact below");
  // the transformer: two vertical windings, the second to the right: they bulge toward each other, the core between
  const T = transformerGeometry([0, 0], [0, 100], [80, 0], [80, 100], 23);
  const towards = (w, b, other) => { const tip = w.at(0, b * 5); return Math.abs(tip[0] - other) < Math.abs(w.M[0] - other); };
  assert.ok(towards(T.w1, T.bulge1, 80) && towards(T.w2, T.bulge2, 0), JSON.stringify([T.bulge1, T.bulge2]));
  near(T.coreC, [40, 50], 1e-12, "the core in the middle"); assert.equal(T.hh, 23);
  const U = transformerGeometry([80, 0], [80, 100], [0, 0], [0, 100], 23);  // mirrored: still facing
  assert.ok(towards(U.w1, U.bulge1, 0) && towards(U.w2, U.bulge2, 80));
  assert.equal(transformerGeometry([0, 0], [0, 20], [80, 0], [80, 100], 23).hh, 8);  // a short winding: shorter humps
});

// S46's discharge bench (design §3): the lab supply charges C through the two-way switch, then C discharges into the
// coil on the closed U-core through a 10 Ω PR02 (the scope's current sense); the scope's reference lead and the
// supply's return are earthed
const S46 = {
  points: { sp: [0, 0], sa: [3, -0.8], sc: [2, 0], sb: [3, 0.8], ct: [4, 0.8], c0: [4, 4], lt: [7, 0.8], lb: [7, 2.6], rb: [7, 4],
            s0: [0, 4], g0: [2, 4] },
  parts: [{ id: "U", kind: "dc_source", from: "sp", to: "s0" },
          { id: "S", kind: "switch2", pins: { c: "sc", a: "sa", b: "sb" }, pos: "a" },
          { id: "C", kind: "capacitor", from: "ct", to: "c0" },
          { id: "L", kind: "inductor_core", from: "lt", to: "lb", core: "closed", label: "L", value: "562 15" },
          { id: "R", kind: "resistor", from: "lb", to: "rb" },
          { id: "PE", kind: "earth", at: "g0", arrow: true }],
  wires: [{ path: ["sp", [0, -0.8], "sa"] }, { path: ["sc", [2, 0.8], "ct"] }, { path: ["sb", "lt"] },
          { path: ["c0", "rb"] }, { path: ["s0", "g0"] }, { path: ["g0", "c0"] }],
  scale: { I: 0.1 },
};
const S46_NET = { U: ["p", "0"], S: ["top", "p", "coil"], C: ["top", "0"], L: ["coil", "m"], R: ["m", "0"] };

test("F-S4: the two-way switch and the iron-cored coil in Kirchhoff's law: charging, then discharging into the coil", () => {
  const L = compose(S46);
  const n = nodesOf(L, S46_NET);
  assert.deepEqual(n.problems, []);
  assert.deepEqual([n.nodeOf.sa, n.nodeOf.sc, n.nodeOf.ct, n.nodeOf.sb, n.nodeOf.lt, n.nodeOf.lb, n.nodeOf.g0], ["p", "top", "top", "coil", "coil", "m", "0"]);
  // charging (switch on a): 20 mA from the supply into C; the coil's side carries nothing
  const charge = { U: -0.02, "S.a": 0.02, "S.c": -0.02, "S.b": 0, C: 0.02, L: 0, R: 0 };
  const rc = wireCurrents(L, charge);
  assert.deepEqual(rc.problems, []); assert.deepEqual(rc.missing, []);
  close(rc.current.get("w0:0"), 0.02, 1e-12, "supply → a");
  close(rc.current.get("w1:0"), 0.02, 1e-12, "c → C's top");
  assert.equal(rc.current.get("w2:0"), 0);
  close(rc.earth.get("g0"), 0, 1e-15, "no current into the earth: the loop closes through the wires");
  // discharging (the frame's switch on b): C's 35 mA through the coil and R
  const i = 0.035, dis = { U: 0, "S.a": 0, "S.c": i, "S.b": -i, C: -i, L: i, R: i };
  const rd = wireCurrents(L, dis, { switches: { S: "b" } });
  assert.deepEqual(rd.problems, []);
  close(rd.current.get("w1:0"), -i, 1e-12, "C's top → c, against the wire's direction");
  close(rd.current.get("w2:0"), i, 1e-12, "b → the coil");
  close(rd.current.get("w3:0"), -i, 1e-12, "R → C's bottom, against c0 → rb");
  // the same currents with the switch drawn on a: its open contact b carries 35 mA — said
  const wrong = wireCurrents(L, dis);
  assert.ok(wrong.problems.some((p) => p.kind === "part" && /contact b is drawn open/.test(p.text)), JSON.stringify(wrong.problems));
  assert.ok(wireCurrents(L, { ...dis, "S.c": 0.03 }, { switches: { S: "b" } }).problems.some((p) => /S's c, a and b add up/.test(p.text)));
  assert.equal(switchPos(L.parts[1], { S: "b" }), "b"); assert.equal(switchPos(L.parts[1], null), "a"); assert.equal(switchPos({ id: "S", pos: null }), null);
  // the accessible list: from the contact's node to the coil
  assert.deepEqual(partPaths(L.parts[1], dis, { switches: { S: "b" } }), [{ sub: "", a: "sc", b: "sb", i }]);
  assert.deepEqual(partPaths({ ...L.parts[1], pos: null }, dis), []);
  assert.equal(endName(L, n.nodeOf, "sc", "S"), "C"); assert.equal(endName(L, n.nodeOf, "sb", "S"), "L");
  assert.equal(endName(L, n.nodeOf, "c0", "C"), "ground, U, R");  // the earth symbol is named like the ground
});

test("F-S4: the scope's reference lead on the coil's far end shorts R through the earth: the earth's currents", () => {
  // the generator's return earthed at s0 (a second earth symbol), the probe's reference clip at m (the coil's far end)
  const L = compose({ ...S46, points: { ...S46.points, clip: [8, 2.6], ge: [0, 5] },
                      parts: [...S46.parts, { id: "PE2", kind: "earth", at: "clip", arrow: true }, { id: "PE3", kind: "earth", at: "ge" }],
                      wires: [...S46.wires, { path: ["lb", "clip"] }, { path: ["s0", "ge"] }] });
  const NET = S46_NET;  // the clip's node m is the earth's: m = 0 in the computed circuit
  const nm = nodesOf(L, { ...NET, L: ["coil", "0"], R: ["0", "0"] });
  assert.deepEqual(nm.problems, [], "two earths on one node without a wire between them: the mains earth joins them");
  const i = 0.04, iR = 0;  // R shorted: its current none; the coil's current returns through the earth
  const I = { U: 0, "S.a": 0, "S.c": i, "S.b": -i, C: -i, L: i, R: iR };
  const r = wireCurrents(L, I, { switches: { S: "b" } });
  assert.deepEqual(r.problems, []);
  close(r.earth.get("clip"), i, 1e-12, "40 mA into the earth at the clip");
  assert.equal(r.earth.get("g0"), null, "two earth symbols on one wired node: their split is not determined");
  assert.equal(r.earth.get("ge"), null);
  // the generator's node with one earth: what leaves the earth there
  const L2 = compose({ ...S46, points: { ...S46.points, clip: [8, 2.6] }, parts: [...S46.parts, { id: "PE2", kind: "earth", at: "clip" }],
                       wires: [...S46.wires, { path: ["lb", "clip"] }] });
  const r2 = wireCurrents(L2, I, { switches: { S: "b" } });
  close(r2.earth.get("clip"), i, 1e-12, "into the earth at the clip"); close(r2.earth.get("g0"), -i, 1e-12, "out of the earth at the return");
  assert.deepEqual(partPaths(L2.parts.find((p) => p.id === "PE2"), I, { earthI: r2.earth.get("clip") }), [{ sub: "", a: "clip", b: "earth", i }]);
  // an earth on its own node name: a drawing that puts the clip on the circuit's node m is said
  const pe = { ...S46, parts: S46.parts.map((p) => (p.id === "PE" ? { ...p, node: "pe" } : p)) };
  const bad = nodesOf(compose(pe), S46_NET);
  assert.ok(bad.problems.some((p) => p.kind === "joined" && /PE is on pe/.test(p.text)), JSON.stringify(bad.problems));
});

// S24/S27's DC bench (design §4): a cell with its internal resistance drawn, an ammeter on its A socket, a slide rheostat
// as a variable resistor (its end a and the slider), the 0.5 mm constantan on its board, a voltmeter across the wire
const DC = {
  points: { gp: [0, 0], gm: [0, 4], ma: [2, 0], mb: [4, 0], ra: [5, 0], rb: [9, 0], rw: [7, -1.2], ww: [10, 0], wa: [10, 1], wb: [10, 3.4],
            va: [12, 1], vb: [12, 3.4], z: [10, 4] },
  parts: [{ id: "G", kind: "cell", from: "gp", to: "gm", internal: true, label: "ℰ" },
          { id: "A", kind: "ammeter", from: "ma", to: "mb", ends: ["A", "COM"] },
          { id: "Rh", kind: "rheostat", pins: { a: "ra", b: "rb", w: "rw" }, pos: 0.4, label: "Rh" },
          { id: "W", kind: "resistance_wire", from: "wa", to: "wb", label: "W", value: "0.5 mm" },
          { id: "V", kind: "voltmeter", from: "va", to: "vb" }],
  wires: [{ path: ["gp", "ma"] }, { path: ["mb", "ra"] }, { path: ["rw", [10, -1.2], "ww"] }, { path: ["ww", "wa"] }, { path: ["wa", "va"] },
          { path: ["vb", "wb"] }, { path: ["wb", "z"] }, { path: ["z", "gm"] }],
  scale: { I: 3 },
};

test("F-S4: a cell, an ammeter's socket, a rheostat by its end and slider, a wire on its board: nodes and Kirchhoff's law", () => {
  const L = compose(DC);
  const NET = { G: ["p", "0"], A: ["p", "q"], Rh: ["q", "free", "w"], W: ["w", "0"], V: ["w", "0"] };
  const n = nodesOf(L, NET);
  assert.deepEqual(n.problems, []);
  assert.deepEqual([n.nodeOf.rb, n.nodeOf.rw, n.nodeOf.wa, n.nodeOf.z], ["free", "w", "w", "0"]);
  const i = 0.2412, iV = 6.0e-8;  // the circuit's current and the voltmeter's 10 MΩ
  const I = { G: -i, A: i, "Rh.a": i, "Rh.b": 0, "Rh.w": -i, W: i - iV, V: iV };
  const r = wireCurrents(L, I);
  assert.deepEqual(r.problems, []); assert.deepEqual(r.missing, []);
  close(r.current.get("w2:0"), i, 1e-12, "the slider's lead carries the circuit's current");
  close(r.current.get("w4:0"), iV, 1e-9, "wa → va: the voltmeter's");
  close(r.current.get("w7:0"), i, 1e-12, "the return z → the cell's negative pole");
  // the rheostat's pins must add up: a slider current that does not is said
  const bad = wireCurrents(L, { ...I, "Rh.w": -0.2 });
  assert.ok(bad.problems.some((p) => p.kind === "part" && /Rh's a, b and slider add up/.test(p.text)), JSON.stringify(bad.problems));
  assert.ok(bad.problems.some((p) => p.kind === "kcl"), "and the node w's sum too");
  assert.deepEqual(partProblems(L.parts[2], { "Rh.a": 1, "Rh.b": -0.25, "Rh.w": -0.75 }), []);
  // the accessible list: the winding from a to the slider carries the current, from the slider to b none
  assert.deepEqual(partPaths(L.parts[2], I), [{ sub: "a", a: "ra", b: "slider", i }, { sub: "b", a: "slider", b: "rb", i: -0 }]);
  assert.equal(endName(L, n.nodeOf, "rw", "Rh"), "W, V");
  assert.equal(endName(L, n.nodeOf, "ra", "Rh"), "A");
  assert.equal(endName(L, n.nodeOf, "gp", "G"), "A");
  assert.deepEqual(partPaths(L.parts[0], I), [{ sub: "", a: "gp", b: "gm", i: -i }]);  // the cell: one element, from + to −
  // the rheostat used by its two fixed ends (way 7): the slider's lead open, the slider changes nothing
  const ends = compose({ ...DC, points: { ...DC.points, rw: [7, -1.2] }, parts: DC.parts.map((p) => (p.id === "Rh" ? { ...p, pos: 0.9 } : p)),
                         wires: [...DC.wires.filter((w) => w.path[0] !== "rw"), { path: ["rb", [9, -0.6], [10, -0.6], "ww"] }] });
  const r2 = wireCurrents(ends, { ...I, "Rh.b": -i, "Rh.w": 0 });
  assert.deepEqual(r2.problems, []);
  assert.deepEqual(partPaths(ends.parts[2], { ...I, "Rh.b": -i, "Rh.w": 0 }).map((x) => x.i), [i, i]);
});

test("F-S4: the transformer on its core: each winding's current in Kirchhoff's law, its nodes by pin, its windings' sums", () => {
  const L = compose({
    points: { up: [0, 0], un: [0, 3], a1: [3, 0], b1: [3, 3], a2: [5, 0], b2: [5, 3], ra: [8, 0], rb: [8, 3] },
    parts: [{ id: "U", kind: "ac_source", from: "up", to: "un" },
            { id: "T", kind: "transformer_core", pins: { a1: "a1", b1: "b1", a2: "a2", b2: "b2" }, core: "open", windings: ["250", "1000"] },
            { id: "RL", kind: "resistor", from: "ra", to: "rb" }, { id: "gnd", kind: "ground", at: "un" }],
    wires: [{ path: ["up", "a1"] }, { path: ["b1", "un"] }, { path: ["a2", "ra"] }, { path: ["b2", "rb"] }],
  });
  const I = { U: -0.84, "T.a1": 0.84, "T.b1": -0.84, "T.a2": -0.19, "T.b2": 0.19, RL: 0.19 };
  const r = wireCurrents(L, I);
  assert.deepEqual(r.problems, []);
  close(r.current.get("w0:0"), 0.84, 1e-12, "up → a1"); close(r.current.get("w2:0"), 0.19, 1e-12, "a2 → the load");
  const NL = { U: ["n1", "0"], T: ["n1", "0", "s1", "s2"], RL: ["s1", "s2"] };
  assert.deepEqual(nodesOf(L, NL).problems, []);
  assert.ok(nodesOf(L, { ...NL, T: ["n1", "0", "s2", "s1"] }).problems.some((p) => p.kind === "joined"), "the secondary's ends swapped");
  const bad = wireCurrents(L, { ...I, "T.b1": -0.80, U: -0.80 });
  assert.ok(bad.problems.some((p) => p.kind === "part" && /winding a1–b1/.test(p.text)), JSON.stringify(bad.problems));
  assert.deepEqual(partPaths(L.parts[1], I), [{ sub: "1", a: "a1", b: "b1", i: 0.84 }, { sub: "2", a: "a2", b: "b2", i: -0.19 }]);
  // the existing transformer kind keeps its behaviour: no winding check is added to it
  assert.deepEqual(partProblems({ id: "T", kind: "transformer" }, { "T.a1": 1, "T.b1": 0 }), []);
});

// --- AB4-c step F-S5: the bodies drawn to scale ------------------------------------------------------------------------
// S31's coil 562 15 (70 mm long, its square bore 2 × 22.91 mm; the outer width a stated 90 mm here) on its two
// terminals, the Ø15 × 30 mm NdFeB magnet in it, and a copper tube 15 × 1 mm (bore 13 mm) beside it; one grid unit a
// px and 1000 px a metre, so a millimetre is a px
const MM = { pxPerM: 1000 };
const IND = {
  points: { c: [0, 0], t1: [-60, 80], t2: [60, 80], tc: [300, 0] },
  parts: [{ id: "L", kind: "coil", from: "t1", to: "t2", at: "c", axis: 0, length_m: 0.07, bore_m: 0.04582, outer_m: 0.09, sense: 1 },
          { id: "M", kind: "magnet", in: "L", length_m: 0.03, diameter_m: 0.015, north: 1 },
          { id: "T", kind: "tube", at: "tc", length_m: 1, bore_m: 0.013, wall_m: 0.001, material: "copper" },
          { id: "M2", kind: "magnet", in: "T", length_m: 0.012, diameter_m: 0.012, north: -1 }],
  wires: [{ path: ["t1", [-60, 140], [60, 140], "t2"] }],
  scale: { m: 1000 },
};

test("F-S5: the bodies have no pins and are no elements of the circuit; the coil is a two-terminal element", () => {
  for (const k of ["magnet", "tube", "gate", "ring_bar", "lever", "masses", "pulley", "rope", "incline", "block", "dynamometer"]) {
    assert.deepEqual(KINDS[k], [], k); assert.ok(BODY_KINDS[k] && isBody({ kind: k }), k);
  }
  assert.deepEqual(KINDS.coil, ["from", "to"]); assert.ok(!isBody({ kind: "coil" }));
  const L = compose(IND);
  assert.deepEqual(pinsOf(L.parts[1]), []);
  // the netlist names the coil only: the magnet and the tube are drawn but no circuit's elements, and nothing is said
  assert.deepEqual(nodesOf(L, { L: ["a", "a"] }).problems, []);
  assert.ok(nodesOf(L, {}).problems.some((p) => p.kind === "not_computed" && /^L /.test(p.text)), "the coil is an element");
  const r = wireCurrents(L, { L: 0.02 });
  assert.deepEqual(r.problems, []); assert.deepEqual(r.missing, []);
  close(r.current.get("w0:0"), -0.02, 1e-12, "the coil's 20 mA back from t2 to t1 through the wire, against its path");
  assert.deepEqual(partPaths(L.parts[0], { L: 0.02 }), [{ sub: "", a: "t1", b: "t2", i: 0.02 }]);
});

test("F-S5: the bodies' settings refused when they cannot be drawn", () => {
  const refuse = (layout, rx) => assert.throws(() => compose(layout), rx);
  refuse({ ...IND, scale: {} }, /scale\.m/);
  refuse({ ...IND, parts: IND.parts.map((p) => (p.id === "M" ? { ...p, diameter_m: 0.05 } : p)) }, /does not fit L's bore 0\.04582/);
  refuse({ ...IND, parts: IND.parts.map((p) => (p.id === "M2" ? { ...p, diameter_m: 0.015 } : p)) }, /does not fit T's bore 0\.013/);
  refuse({ ...IND, parts: IND.parts.map((p) => (p.id === "T" ? { ...p, material: "brass" } : p)) }, /material is brass/);
  refuse({ ...IND, parts: IND.parts.map((p) => (p.id === "T" ? { ...p, wall_m: 0 } : p)) }, /wall_m is 0/);
  refuse({ ...IND, parts: IND.parts.map((p) => (p.id === "M" ? { ...p, in: "X" } : p)) }, /refers to X/);
  refuse({ ...IND, parts: IND.parts.map((p) => (p.id === "L" ? { ...p, outer_m: 0.04 } : p)) }, /not above its bore/);
  refuse({ ...IND, parts: IND.parts.map((p) => (p.id === "L" ? { ...p, sense: 2 } : p)) }, /sense is 2/);
  const pts = { o: [0, 0], q: [100, 0] }, one = (...parts) => ({ points: pts, parts, scale: { m: 1000 } });
  const lever = { id: "Lv", kind: "lever", at: "o", length_m: 1, height_m: 0.02, pin_r_m: 0.002, hole_d_m: 0.008, holes_m: [0.1] };
  refuse(one({ ...lever, pivot_m: 0.6 }), /pivot 0\.6 m is off its bar/);
  refuse(one({ ...lever, holes_m: [0.499] }), /hole at 0\.499 m is off its bar/);
  const ms = (id, hang) => ({ id, kind: "masses", hang, n: 1, mass_g: 50, disc_d_m: 0.03, disc_t_m: 0.006, rod_m: 0.05 });
  refuse(one(lever, ms("W", { part: "Lv", anchor: "h7" })), /Lv has no anchor h7/);
  refuse(one(ms("A", { part: "B", anchor: "bottom" }), ms("B", { part: "A", anchor: "bottom" })), /refers back to itself/);
  refuse(one({ ...ms("A", "o"), n: 1.5 }), /n is 1\.5/);
  const ring = { id: "Rb", kind: "ring_bar", at: "o", arm_m: 0.12, bar_w_m: 0.008, ring_d_m: 0.06, band_m: 0.015, wall_m: 0.002 };
  refuse(one({ ...ring, rings: [{ cut: false }, { cut: true }] }), /cut ring 1 needs its slit/);
  refuse(one({ ...ring, arm_m: 0.02, rings: [{ cut: false }] }), /overlap the pivot/);
  refuse(one({ id: "I", kind: "incline", at: "o", angle_deg: 95, length_m: 1, thick_m: 0.02 }), /angle is 95/);
  refuse(one({ id: "B", kind: "block", on: "o", length_m: 0.1, height_m: 0.05 }), /refers to o/);
  const dyn = { id: "D", kind: "dynamometer", handle: "o", range_N: 4, division_N: 0.1, length_m: 0.12, width_m: 0.02, scale_m: 0.08, rod_m: 0.02 };
  refuse(one({ ...dyn, division_N: 0.3 }), /not a whole number/);
  refuse(one({ ...dyn, hook: "q" }), /by its hook or by its handle/);
  refuse(one({ ...dyn, scale_m: 0.2 }), /scale 0\.2 m is longer than its body/);
  refuse(one({ id: "P", kind: "pulley", at: "o", radius_m: 0.02 }, { id: "R", kind: "rope", path: ["q", { pulley: "P", turn: "up" }, "o"] }), /turn|cw or ccw/);
  refuse(one({ id: "P", kind: "pulley", at: "o", radius_m: 0.02 }, { id: "R", kind: "rope", path: [{ pulley: "P", turn: "cw" }, "o"] }), /must end at a point/);
  // a drawing without bodies is placed as before: no scale needed
  assert.doesNotThrow(() => compose({ points: pts, parts: [{ id: "R", kind: "resistor", from: "o", to: "q" }] }));
});

test("F-S5: directions — degrees counterclockwise as seen, the winding's ⊗/⊙ and a ring's current by the right hand", () => {
  near(dirOf(0), [1, 0], 1e-15, "0°: right"); near(dirOf(90), [0, -1], 1e-15, "90°: up the screen"); near(dirOf(-90), [0, 1], 1e-15, "−90°: down");
  near(perp([1, 0]), [0, -1], 0, "right turned +90° as seen: up"); near(perp([0, -1]), [-1, 0], 0, "up turned: left");
  // a positive circulation right-handed about an axis pointing right comes out of the screen on the top side (ẑ toward
  // the viewer in x right, y up: x × y = ẑ) and goes in on the bottom side
  assert.equal(circulationMark([1, 0], [0, -1]), -1); assert.equal(circulationMark([1, 0], [0, 1]), 1);
  assert.equal(circulationMark([0, -1], [1, 0]), 1, "an axis up: into the screen on its right");
  // seen from above, a ring with its axis north (up the screen) carries a positive current east on its top (N × U = E);
  // an axis west: north (−x × ẑ = ŷ)
  near(topFlow([0, -1]), [1, 0], 0, "axis north: east"); near(topFlow([-1, 0]), [0, -1], 0, "axis west: north");
  assert.deepEqual([1, 2, 4, 5, 10].map((r) => majorStep(r, 5)), [0.2, 0.5, 1, 1, 2]);
});

test("F-S5: a magnet in a coil and in a tube — its place along the axis, its poles, the winding's marks by the current's sign", () => {
  const G = bodyGeometry(compose(IND), { M: { z: 0.01, v: -0.3 }, M2: { z: 0.2 } }, MM), L = G.get("L"), M = G.get("M"), M2 = G.get("M2");
  near(L.C, [0, 0], 0, "the coil's centre"); assert.equal(L.half, 35); near([L.rin, L.rout], [22.91, 45], 1e-9, "the bore and the outer half-widths");
  near(M.C, [10, 0], 1e-12, "z 10 mm along the coil's axis (right)"); assert.equal(M.half, 15); assert.equal(M.rad, 7.5);
  near(M.north, [25, 0], 1e-12, "north +1: the N pole at the end toward the axis"); near(M.south, [-5, 0], 1e-12, "S behind it");
  assert.equal(M.v, -0.3);
  const Mr = bodyGeometry(compose({ ...IND, parts: IND.parts.map((p) => (p.id === "M" ? { ...p, north: -1 } : p)) }), { M: { z: 0.01 } }, MM).get("M");
  near(Mr.north, [-5, 0], 1e-12, "north −1: the N pole at the tail end");
  // the tube's axis points down by default: a magnet 0.2 m along it is 200 px below the tube's centre
  near(M2.C, [300, 200], 1e-9, "z down the tube"); near(G.get("T").u, [0, 1], 1e-15, "the tube's axis down");
  assert.deepEqual([G.get("T").rin, G.get("T").rout], [6.5, 7.5]);
  // the leads leave on the terminals' side (below): from at the axis's tail, to at its head, at the outer half-width
  assert.equal(L.side, -1);
  near(L.leadFrom[0], [-35, 45], 1e-12, "from's lead at the tail end"); near(L.leadTo[0], [35, 45], 1e-12, "to's lead at the head end");
  near(L.leadFrom[1], [-60, 80], 0, "to the terminal t1");
  // sense +1 (right-handed about the axis): on the top side ⊙, on the bottom ⊗; sense −1 the other way round
  const top = L.marks.find((q) => q.side === 1);
  near(top.at, [0, -(22.91 + 45) / 2], 1e-9, "the mark in the middle of the top side's winding"); assert.equal(top.sign, -1);
  assert.equal(L.marks.find((q) => q.side === -1).sign, 1);
  const Ln = bodyGeometry(compose({ ...IND, parts: IND.parts.map((p) => (p.id === "L" ? { ...p, sense: -1 } : p)) }), {}, MM).get("L");
  assert.deepEqual(Ln.marks.map((q) => q.sign), [1, -1]);
});

test("F-S5: Lenz's rings on their bar seen from above — the bar's turn, each ring's axis and where its current flows", () => {
  const RB = { points: { o: [0, 0] }, scale: { m: 1000 },
               parts: [{ id: "Rb", kind: "ring_bar", at: "o", arm_m: 0.12, bar_w_m: 0.008, ring_d_m: 0.06, band_m: 0.015, wall_m: 0.002,
                         rings: [{ cut: false }, { cut: true, gap_m: 0.003 }] }] };
  const at = (theta, i) => bodyGeometry(compose(RB), { Rb: { theta, i } }, MM).get("Rb");
  const G0 = at(0, [0.5, 0]);
  near(G0.rings[0].C, [120, 0], 1e-12, "ring 0 at the bar's end toward its angle"); near(G0.rings[1].C, [-120, 0], 1e-12, "ring 1 opposite");
  near(G0.rings[0].a, [0, -1], 1e-15, "a ring's axis: the bar turned by +90°"); near(G0.rings[0].flow, [1, 0], 1e-15, "a positive current east on its top");
  assert.deepEqual([G0.rings[0].cut, G0.rings[1].cut, G0.rings[1].gap], [false, true, 3]);
  assert.deepEqual([G0.rings[0].i, G0.rings[1].i], [0.5, 0]);
  near(G0.rings[0].box[0], [90, 7.5], 1e-12, "the ring's outline: 60 mm along the bar, its 15 mm band across");
  // turned by +90° (counterclockwise as seen from above): ring 0 goes up the screen, its axis points left
  const G1 = at(Math.PI / 2);
  near(G1.rings[0].C, [0, -120], 1e-9, "θ +90°: ring 0 up"); near(G1.rings[0].a, [-1, 0], 1e-15, "its axis west"); near(G1.rings[0].flow, [0, -1], 1e-15, "the current north on its top");
  near(at(0.1).rings[0].C, [120 * Math.cos(0.1), -120 * Math.sin(0.1)], 1e-9, "θ 0.1 rad: ring 0 rises");
});

test("F-S5: a lever with its holes on an off-centre pivot, tilted; the masses hanging from a hole stay vertical", () => {
  const LV = { points: { o: [0, 0] }, scale: { m: 1000 },
               parts: [{ id: "Lv", kind: "lever", at: "o", length_m: 1, height_m: 0.02, pivot_m: 0.05, pin_r_m: 0.002, hole_d_m: 0.008,
                         holes_m: [-0.4, -0.1, 0.1, 0.4], com: true },
                       { id: "W", kind: "masses", hang: { part: "Lv", anchor: "h3" }, n: 3, mass_g: 50, hanger_g: 10, disc_d_m: 0.03,
                         disc_t_m: 0.006, rod_m: 0.05, line_m: 0.1 }] };
  const at = (theta) => bodyGeometry(compose(LV), { Lv: { theta } }, MM);
  const G = at(0), Lv = G.get("Lv"), W = G.get("W");
  near(Lv.Cb, [-50, 0], 1e-12, "the bar's middle 5 cm left of a pivot 5 cm right of it");
  assert.deepEqual(Lv.holes.map((q) => q[0]), [-450, -150, 50, 350]);
  assert.equal(Lv.pinR, 2); assert.equal(Lv.holeR, 4);
  near(W.top, [350, 0], 1e-12, "the string on hole h3"); near(W.loop, [350, 100], 1e-12, "the hanger's loop 10 cm below");
  near(W.B, [350, 150], 1e-12, "its base 5 cm further"); assert.equal(W.total_g, 160);
  assert.deepEqual(boxOf(W.discs[0]), [335, 141, 365, 147]);  // the first 6 mm disc on the 3 mm base plate, 30 mm wide
  assert.deepEqual(boxOf(W.discs[2])[1], 129);
  // tilted 0.1 rad counterclockwise: the right end rises, the masses hang straight down from the moved hole
  const T = at(0.1), h3 = T.get("Lv").holes[3];
  near(h3, [350 * Math.cos(0.1), -350 * Math.sin(0.1)], 1e-9, "h3 rises");
  near(T.get("W").B, [h3[0], h3[1] + 150], 1e-9, "the masses below it");
});

test("F-S5: ropes over pulleys — tangent pieces, the arcs' sense and the rope's length", () => {
  // a fixed pulley (r 10 mm): up on its left, over the top (clockwise as seen), down on its right: 2 × 100 + π·10
  const fixed = ropeGeometry([{ P: [-10, 100], r: 0 }, { P: [0, 0], r: 10, s: -1 }, { P: [10, 100], r: 0 }]);
  near(fixed.segs[0][1], [-10, 0], 1e-9, "onto the pulley at its left"); near(fixed.segs[1][0], [10, 0], 1e-9, "off at its right");
  close(fixed.arcs[0].sweep, Math.PI, 1e-12, "half a turn"); assert.equal(fixed.arcs[0].ccw, false);
  close(fixed.length, 200 + 10 * Math.PI, 1e-12, "the length");
  // the wrong sense: the rope crosses over the pulley (each piece still tangent) and is longer
  const wrong = ropeGeometry([{ P: [-10, 100], r: 0 }, { P: [0, 0], r: 10, s: 1 }, { P: [10, 100], r: 0 }]);
  close(wrong.length, 200 + 10 * (Math.PI + 4 * Math.asin(0.1 / Math.hypot(0.1, 1))), 1e-9, "200 + r(π + 2·2·asin(r/d))");
  // a movable pulley under the rope (down on its left, under it: counterclockwise as seen)
  const mov = ropeGeometry([{ P: [-10, 0], r: 0 }, { P: [0, 100], r: 10, s: 1 }, { P: [10, 0], r: 0 }]);
  near(mov.segs[0][1], [-10, 100], 1e-9, "onto its left side"); close(mov.arcs[0].sweep, Math.PI, 1e-12, "half a turn under it");
  // any two pulleys: each piece tangent to both circles (the radius to the touching point perpendicular to the piece)
  for (const [s1, s2] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) {
    const R = ropeGeometry([{ P: [0, 0], r: 0 }, { P: [100, 30], r: 20, s: s1 }, { P: [260, -40], r: 35, s: s2 }, { P: [400, 0], r: 0 }]);
    for (const [k, C, r] of [[0, [100, 30], 20], [1, [100, 30], 20], [1, [260, -40], 35], [2, [260, -40], 35]]) {
      const [A, B] = R.segs[k], T = k === 0 || (k === 1 && r === 35) ? B : A, d = [B[0] - A[0], B[1] - A[1]];
      close(Math.hypot(T[0] - C[0], T[1] - C[1]), r, 1e-9, `piece ${k} touches at r (${s1}, ${s2})`);
      assert.ok(Math.abs((T[0] - C[0]) * d[0] + (T[1] - C[1]) * d[1]) < 1e-6 * Math.hypot(...d) * r, `piece ${k} tangent (${s1}, ${s2})`);
      // the centre on the rope's left (counterclockwise) or right (clockwise) as seen: the cross product's sign
      const cross = d[0] * (C[1] - A[1]) - d[1] * (C[0] - A[0]), s = r === 20 ? s1 : s2;
      assert.equal(Math.sign(cross), -s, `piece ${k}: the pulley on the side its sense says (${s1}, ${s2})`);
    }
  }
  assert.throws(() => ropeGeometry([{ P: [0, 0], r: 0 }, { P: [5, 0], r: 10, s: 1 }, { P: [50, 0], r: 0 }]), /overlap/);
  // in a layout: a fixed pulley on its bracket, a movable one with the load on its hook, the free end on a dynamometer
  const PL = { points: { ceil: [-40, -100], top: [20, -100], fx: [20, 0], mv: [-20, 150], hand: [40, 300] }, scale: { m: 1000 },
               parts: [{ id: "F", kind: "pulley", at: "fx", radius_m: 0.02, mount: "top" },
                       { id: "Mv", kind: "pulley", at: "mv", radius_m: 0.02 },
                       { id: "W", kind: "masses", hang: { part: "Mv", anchor: "hook" }, n: 2, mass_g: 50, disc_d_m: 0.03, disc_t_m: 0.006, rod_m: 0.05 },
                       { id: "D", kind: "dynamometer", handle: "hand", axis: -90, range_N: 4, division_N: 0.1, length_m: 0.12, width_m: 0.02, scale_m: 0.08, rod_m: 0.02 },
                       { id: "R", kind: "rope", path: ["ceil", { pulley: "Mv", turn: "ccw" }, { pulley: "F", turn: "cw" }, { part: "D", anchor: "hook" }] }] };
  const G = bodyGeometry(compose(PL), { Mv: { d: [0, 0.05] }, D: { F: 0.75 } }, MM);
  near(G.get("Mv").C, [-20, 100], 1e-12, "the state lifts the movable pulley 5 cm (y up)");
  near(G.get("W").top, [-20, 132], 1e-12, "the load on its hook, 1.6 r below the axle");
  // the dynamometer pulled down by its handle: 0.75 N of 4 N stretches it 15 mm, its hook 20 + 15 mm above its body
  near(G.get("D").H, [40, 145], 1e-12, "the hook");
  // the rope: 200 down to the movable pulley, half a turn under it, 100 up, half a turn over the fixed one, 145 down
  assert.deepEqual(G.get("R").arcs.map((a) => a.ccw), [true, false]);
  close(G.get("R").length_m, (445 + 40 * Math.PI) / 1000, 1e-12, "the rope's length");
});

test("F-S5: a block and a cart on an incline; the spring dynamometer's pointer on its reading's mark", () => {
  const IN = { points: { o: [0, 0] }, scale: { m: 1000 },
               parts: [{ id: "I", kind: "incline", at: "o", angle_deg: 30, length_m: 1, thick_m: 0.02 },
                       { id: "B", kind: "block", on: "I", length_m: 0.1, height_m: 0.05 },
                       { id: "D", kind: "dynamometer", hook: { part: "B", anchor: "front" }, axis: 30, range_N: 4, division_N: 0.1, length_m: 0.12,
                         width_m: 0.02, scale_m: 0.08, rod_m: 0.02 }] };
  const G = bodyGeometry(compose(IN), { B: { s: 0.3, v: 0.05 }, D: { F: 2 } }, MM), I = G.get("I"), B = G.get("B"), D = G.get("D");
  const c = Math.cos(Math.PI / 6), s = 0.5;
  near(I.b, [c, -s], 1e-15, "up the slope: right and up"); near(I.n, [-s, -c], 1e-15, "the surface's normal: up-left");
  near(I.T0, [-10, -20 * c], 1e-12, "the top surface 20 mm above the board's lower end"); near(I.end, [1000 * c, -500], 1e-9, "its upper end 0.5 m up");
  near(I.foot, [1000 * c, 0], 1e-9, "the support down to the table");
  near(B.Q, [-10 + 300 * c, -20 * c - 300 * s], 1e-9, "the block's back face 30 cm up the board");
  near(B.anchors.front, [B.Q[0] + 100 * c - 25 * s, B.Q[1] - 100 * s - 25 * c], 1e-9, "its front face's middle");
  near(D.e, [c, -s], 1e-15, "the dynamometer pulls along the slope");
  // 2 N of 4 N: the spring's extension 40 mm (half the 80 mm scale), the hook's rod out 20 + 40 mm, the pointer on «2»
  near(D.Bh, [B.anchors.front[0] + 60 * c, B.anchors.front[1] - 60 * s], 1e-9, "the body 60 mm from the hook");
  const two = D.ticks.find((q) => Math.abs(q.F - 2) < 1e-12);
  near(D.P, two.at, 1e-9, "the pointer on the 2 N mark"); assert.equal(D.ticks.length, 41);
  assert.deepEqual(D.ticks.filter((q) => q.major).map((q) => q.F), [0, 1, 2, 3, 4]);
  close(Math.hypot(D.P[0] - D.H[0], D.P[1] - D.H[1]), 120, 1e-12, "hook to pointer: the rod (20) and the zero's depth (100) at any reading");
  const at = (F) => bodyGeometry(compose(IN), { B: { s: 0.3 }, D: { F } }, MM).get("D");
  assert.deepEqual([at(5).over, at(5).x, at(-1).under, at(-1).x, at(4).over], [true, 80, true, 0, false]);
  // a cart: its body on its wheels' axles, the wheels on the surface
  const cart = bodyGeometry(compose({ ...IN, parts: [IN.parts[0], { ...IN.parts[1], wheel_r_m: 0.01 }] }), { B: { s: 0.3 } }, MM).get("B");
  near(cart.wheels[0], [-10 + 320 * c - 10 * s, -20 * c - 320 * s - 10 * c], 1e-9, "the first wheel's centre r above the surface");
  // the board rising to the left: mirrored
  const left = bodyGeometry(compose({ ...IN, parts: [{ ...IN.parts[0], rises: "left" }] }), {}, MM).get("I");
  near(left.b, [-c, -s], 1e-15, "up the slope: left and up"); near(left.n, [s, -c], 1e-15, "its normal up-right");
  // held by the handle (a load on the hook): the hook hangs the reading's extension further down
  const H = bodyGeometry(compose({ points: { h: [0, 0] }, scale: { m: 1000 },
                                   parts: [{ ...IN.parts[2], hook: undefined, handle: "h", axis: 90 }] }), { D: { F: 2 } }, MM).get("D");
  near(H.Bh, [0, 120], 1e-12, "the body below the handle"); near(H.H, [0, 180], 1e-12, "the hook 20 + 40 mm below the body");
  near(H.P, [0, 60], 1e-12, "the pointer 40 mm below the zero mark at 40 mm");
});

test("F-S5: the drawing's placement takes the bodies at rest; a drawing without bodies is placed as before", () => {
  const pts = { o: [0, 0], q: [20, 0] };
  const base = compose({ points: pts, parts: [{ id: "R", kind: "resistor", from: "o", to: "q" }] });
  const withLever = compose({ points: pts, scale: { m: 10 }, parts: [{ id: "R", kind: "resistor", from: "o", to: "q" },
    { id: "Lv", kind: "lever", at: "o", length_m: 1, height_m: 0.02, pin_r_m: 0.002, hole_d_m: 0.008 }] });
  const P0 = placement(base, 400, 300), P1 = placement(withLever, 400, 300);
  close(P0.k, 400 / (20 + 2.2), 1e-12, "the points alone");
  close(P1.k, 400 / (25 + 2.2), 1e-12, "the 1 m bar at 10 grid units a metre, about its pivot o, widens the drawing by 5 units");
});

// --- review AB4-FS5's processing (P-FS5): the placement over the travels, the new settings, the views -------------------
const NBSP = " ";
const texts = (V, pred = () => true) => V.items.filter((q) => q.k === "text" && pred(q)).map((q) => q.text);
// a recording 2-D context: the calls with the colour and width in force
function recorder() {
  const calls = [];
  return { calls, lineWidth: 1, strokeStyle: "", fillStyle: "", font: "", lineCap: "", lineJoin: "", textAlign: "", textBaseline: "",
    save() {}, restore() {}, setLineDash() {}, closePath() {}, beginPath() { calls.push(["begin"]); },
    moveTo(x, y) { calls.push(["moveTo", x, y]); }, lineTo(x, y) { calls.push(["lineTo", x, y]); },
    arc(x, y, r, a0, a1, acw) { calls.push(["arc", x, y, r, a0, a1, !!acw]); },
    stroke() { calls.push(["stroke", this.strokeStyle, this.lineWidth]); }, fill() { calls.push(["fill", this.fillStyle]); },
    fillText(s, x, y) { calls.push(["text", s, x, y, this.fillStyle]); } };
}
const PO = { colours: { ink: "INK", muted: "MUTED", accent: "ACCENT", bad: "BAD", canvas: "CANVAS", panel: "PANEL" }, fs: 12,
             label: (g, s, at, n, c) => g.calls.push(["label", s, at, n, c || "INK"]), arrow: (g, at, u, s) => g.calls.push(["arrow", at, u, s]) };
// the canvas's sweep of an arc item (rad): from a0 to a1, anticlockwise (decreasing angle, y down) when acw
const canvasSweep = (a) => { const tau = 2 * Math.PI, d = a.acw ? a.a0 - a.a1 : a.a1 - a.a0; return ((d % tau) + tau) % tau; };
const one = (parts, points = { o: [0, 0], q: [100, 0] }) => compose({ points, parts, scale: { m: 1000 } });
const DYN = { kind: "dynamometer", range_N: 4, division_N: 0.1, length_m: 0.12, width_m: 0.02, scale_m: 0.08, rod_m: 0.02 };

test("P-FS5 F-1: the placement takes every dynamometer at its full range and every travel at its ends", () => {
  // a load on a dynamometer held by its handle: at its full range the hook and the load hang 80 mm (the scale) lower
  const L = one([{ id: "D", ...DYN, handle: "o", axis: 90 },
                 { id: "W", kind: "masses", hang: { part: "D", anchor: "hook" }, n: 5, mass_g: 100, disc_d_m: 0.03, disc_t_m: 0.008, rod_m: 0.06 }]);
  const rest = boxOf([...bodyGeometry(L, {}, MM).values()].flatMap((g) => g.ext));
  assert.equal(rest[3], 200, "at rest: the body to 120, the rod to 140, the load's base 60 below");
  assert.deepEqual(bodyExtent(L).map((x) => Math.round(x * 1e9) / 1e9 + 0), [-15, 0, 15, 280], "the load at 4 N: 80 mm further down");
  assert.equal(bodyPoses(L).length, 3, "at rest, at 0 and at 4 N");
  const P = placement(L, 400, 300);
  close(P.k, 300 / (280 + 2.2), 1e-12, "the drawing placed over the travel");
  // a magnet's travel along its coil's axis
  const C = compose({ points: { c: [0, 0], t1: [-60, 80], t2: [60, 80] }, scale: { m: 1000 },
                      parts: [IND.parts[0], { ...IND.parts[1], travel_m: [-0.1, 0.2] }] });
  assert.deepEqual(bodyExtent(C).map((x) => Math.round(x * 1e9) / 1e9), [-115, -45, 215, 45], "the magnet from −100 − 15 to 200 + 15 mm");
  // a lever turning ±0.3 rad: its ends and every 5° between (8 values), its far corner at 0.3 rad
  const T = one([{ id: "Lv", kind: "lever", at: "o", length_m: 1, height_m: 0.02, pin_r_m: 0.002, hole_d_m: 0.008, travel_rad: [-0.3, 0.3] }]);
  assert.equal(bodyPoses(T).length, 9);
  close(bodyExtent(T)[1], -(500 * Math.sin(0.3) + 10 * Math.cos(0.3)), 1e-12, "the top right corner at +0.3 rad");
  // the combinations: a dynamometer and a block's travel, 2 × 2 (+ rest); beyond the cap, each through its own at once
  const IN2 = one([{ id: "I", kind: "incline", at: "o", angle_deg: 30, length_m: 1, thick_m: 0.02 },
                   { id: "B", kind: "block", on: "I", length_m: 0.1, height_m: 0.05, travel_m: [0, 0.9] },
                   { id: "D", ...DYN, hook: { part: "B", anchor: "front" }, axis: 30 }]);
  assert.equal(bodyPoses(IN2).length, 5); assert.equal(bodyPoses(IN2, 3).length, 3);
  assert.ok(bodyPoses(IN2).some((q) => q.B && q.B.s === 0.9 && q.D && q.D.F === 4), "the block at the top with the dynamometer at its stop");
  // refused: a travel a body has not, a travel of the wrong shape, a pose that cannot be drawn
  assert.throws(() => one([{ id: "Lv", kind: "lever", at: "o", length_m: 1, height_m: 0.02, pin_r_m: 0.002, hole_d_m: 0.008, travel_m: [0, 1] }]), /no travel in metres/);
  assert.throws(() => one([{ id: "T", kind: "tube", at: "o", length_m: 1, bore_m: 0.013, wall_m: 0.001, material: "copper", travel_m: [0, 1] }]), /two displacements/);
  assert.throws(() => one([{ id: "T", kind: "tube", at: "o", length_m: 1, bore_m: 0.013, wall_m: 0.001, material: "copper", travel_rad: [0, 1] }]), /has no turn/);
  const PL2 = { points: { ceil: [-40, -100], top: [20, -100], fx: [20, 0], mv: [-20, 150] }, scale: { m: 1000 },
                parts: [{ id: "F", kind: "pulley", at: "fx", radius_m: 0.02, mount: "top" },
                        { id: "Mv", kind: "pulley", at: "mv", radius_m: 0.02, travel_m: [[0, 0], [0.02, 0.15]] },
                        { id: "R", kind: "rope", path: ["ceil", { pulley: "Mv", turn: "ccw" }, { pulley: "F", turn: "cw" }, "top"] }] };
  assert.throws(() => compose(PL2), /overlap \(in the pose .*"Mv":\{"d":\[0\.02,0\.15\]\}/);
  // a frame on the canvas: a body partly outside it said; a frame the bodies cannot take leaves them out (the coil
  // drawn) and is said (F-13)
  const X = (q) => [q[0] + 100, q[1] + 100], fb = (bodies, W = 400, H = 360) => frameBodies(L, bodies, { X, pxPerM: 1000, W, H });
  assert.deepEqual(fb({ D: { F: 2 } }).problems, [], "the load's base at 240 + 100 px");
  assert.deepEqual(fb({ D: { F: 2 } }, 400, 330).problems, ["W lies partly outside the drawing (its travel_m or travel_rad not stated)"]);
  const CM = compose({ points: { c: [0, 0], t1: [-60, 80], t2: [60, 80] }, scale: { m: 1000 }, parts: IND.parts.slice(0, 2) });
  const bad = frameBodies(CM, { M: { phi: 1 } }, { X, pxPerM: 1000, W: 400, H: 300 });
  assert.deepEqual([...bad.G.keys()], ["L"]); assert.deepEqual(bad.problems, ["M is in L: it cannot turn (phi 1 rad)"]);
});

test("P-FS5 F-3: the settings and anchors no test read — the ring bar's angle, the dynamometer's axis, displacements, anchors", () => {
  // the ring bar at 30°: ring 0 at its arm along 30° (up-right), the bar's end at arm − D, the bore's edges at D − wall
  const RB = { id: "Rb", kind: "ring_bar", at: "o", angle: 30, arm_m: 0.12, bar_w_m: 0.008, ring_d_m: 0.06, band_m: 0.015, wall_m: 0.002, rings: [{}, {}] };
  const R = bodyGeometry(one([RB]), {}, MM).get("Rb");
  near(R.rings[0].C, [120 * Math.cos(Math.PI / 6), -60], 1e-9, "ring 0 at 30°");
  close(Math.hypot(...R.bar[1]) ** 2, 90 ** 2 + 4 ** 2, 1e-12, "the bar's corner at arm − D = 90 mm, half its 8 mm width across");
  assert.equal(R.inner, 28);
  // the dynamometer: by default its axis up (hook below the handle); the frame's axis_rad over the layout's; a state
  // «axis» refused (radians or degrees? F-17)
  const up = bodyGeometry(one([{ id: "D", ...DYN, hook: "o" }]), { D: { F: 1 } }, MM).get("D");
  near(up.anchors.handle, [0, -(20 + 20 + 120)], 1e-9, "the handle 160 mm above the hook at 1 N (rod 20 + extension 20 + body 120)");
  near(up.e, [0, -1], 1e-15, "axis 90° by default");
  const tilt = bodyGeometry(one([{ id: "D", ...DYN, hook: "o", axis: 90 }]), { D: { axis_rad: Math.PI / 3 } }, MM).get("D");
  near(tilt.e, [0.5, -Math.sqrt(3) / 2], 1e-12, "axis_rad π/3: 60° up-right");
  assert.throws(() => bodyGeometry(one([{ id: "D", ...DYN, hook: "o" }]), { D: { axis: 60 } }, MM), /axis_rad/);
  // a displacement d [x, y] (y up) moves a handle and a pulley right and up
  const h = bodyGeometry(one([{ id: "D", ...DYN, handle: "o", axis: 90 }]), { D: { d: [0.02, 0.01] } }, MM).get("D");
  near(h.anchors.handle, [20, -10], 1e-9, "the handle 20 mm right, 10 mm up");
  const pu = bodyGeometry(one([{ id: "P", kind: "pulley", at: "o", radius_m: 0.02, frame_m: 0.05 }]), { P: { d: [0.02, 0.01] } }, MM).get("P");
  near(pu.C, [20, -10], 1e-12, "the pulley moved"); near(pu.hook, [20, 40], 1e-12, "its hook frame_m (50 mm) below the axle");
  // anchors: the lever's centre, the block's top and back, the tube's tail and head
  const lv = bodyGeometry(one([{ id: "Lv", kind: "lever", at: "o", length_m: 1, height_m: 0.02, pivot_m: 0.05, pin_r_m: 0.002, hole_d_m: 0.008 }]), {}, MM).get("Lv");
  near(lv.anchors.centre, [-50, 0], 0, "the bar's middle"); assert.deepEqual(boxOf(lv.box), [-550, -10, 450, 10], "1 m by 20 mm about its middle");
  const bl = bodyGeometry(one([{ id: "I", kind: "incline", at: "o", angle_deg: 0, length_m: 1, thick_m: 0.02 }, { id: "B", kind: "block", on: "I", length_m: 0.1, height_m: 0.05 }]), { B: { s: 0.3 } }, MM).get("B");
  near(bl.anchors.top, [350, -70], 1e-9, "the top's middle"); near(bl.anchors.back, [300, -45], 1e-9, "the back face's middle");
  const tb = bodyGeometry(one([{ id: "T", kind: "tube", at: "o", length_m: 1, bore_m: 0.013, wall_m: 0.001, material: "copper" }]), {}, MM).get("T");
  near(tb.anchors.tail, [0, -500], 1e-9, "the tail up (the axis points down)"); near(tb.anchors.head, [0, 500], 1e-9, "the head down");
  // a magnet's bounds are its outline
  const mg = bodyGeometry(one([{ id: "M", kind: "magnet", at: "q", length_m: 0.03, diameter_m: 0.015 }]), {}, MM).get("M");
  assert.deepEqual(boxOf(mg.ext), [85, -7.5, 115, 7.5]);
  // the kinds' checks: a block on a lever, a magnet in a lever, a 90° incline
  const LV = { id: "Lv", kind: "lever", at: "o", length_m: 1, height_m: 0.02, pin_r_m: 0.002, hole_d_m: 0.008 };
  assert.throws(() => one([LV, { id: "B", kind: "block", on: "Lv", length_m: 0.1, height_m: 0.05 }]), /not an incline/);
  assert.throws(() => one([LV, { id: "M", kind: "magnet", in: "Lv", length_m: 0.03, diameter_m: 0.015 }]), /not a tube or a coil/);
  assert.throws(() => one([{ id: "I", kind: "incline", at: "o", angle_deg: 90, length_m: 1, thick_m: 0.02 }]), /angle is 90/);
  // LD's precision type: 1 N by 0.02 N, numbered every 0.2 N (0.6 / 0.2 is not 3 in floating point)
  const pr = bodyGeometry(one([{ id: "D", ...DYN, range_N: 1, division_N: 0.02, hook: "o" }]), {}, MM).get("D");
  assert.deepEqual(pr.ticks.filter((q) => q.major).map((q) => Math.round(q.F * 1e9) / 1e9), [0, 0.2, 0.4, 0.6, 0.8, 1]);
  assert.deepEqual(texts(bodyView({ id: "D", ...DYN, range_N: 1, division_N: 0.02 }, pr, { fs: 12 }), (q) => q.size === "tick"), ["0", "0.2", "0.4", "0.6", "0.8", "1"]);
});

test("P-FS5 F-2: what each body's drawing says — signs, units, glyphs and colours decided in bodyView", () => {
  // the drawing order: supports first, the circuit, ropes, what moves, dimensions on top
  assert.deepEqual(drawOrder([{ kind: "magnet" }, { kind: "tube" }, { kind: "resistor" }, { kind: "rope" }, { kind: "dimension" }, { kind: "lever" }]).map((p) => p.kind),
                   ["tube", "lever", "resistor", "rope", "magnet", "dimension"]);
  const L = compose(IND), G = bodyGeometry(L, { M: { z: 0.01, v: -0.3 } }, MM);
  // the coil's marks: sense +1, a positive current: ⊙ on the top side, ⊗ below; a negative one the other way round
  for (const [i, top] of [[0.02, false], [-0.02, true]]) {
    const V = bodyView(L.parts[0], G.get("L"), { I: { L: i } }), marks = V.items.filter((q) => q.k === "mark");
    assert.deepEqual(marks.map((q) => q.into), [top, !top], `i ${i}`);
    assert.deepEqual(V.recs[0].marks, [{ side: 1, into: top }, { side: -1, into: !top }]);
    // the current's arrow on the from lead, from the terminal toward the winding when positive; its value off the coil
    const ar = V.items.find((q) => q.k === "arrow"), dir = [ar.u[0] * ar.s, ar.u[1] * ar.s], T2W = [25 / Math.hypot(25, 35), -35 / Math.hypot(25, 35)];
    near(dir, i > 0 ? T2W : [-T2W[0], -T2W[1]], 1e-12, "the arrow along the current"); assert.equal(ar.style, "current");
    const lab = V.items.find((q) => q.k === "text" && /mA/.test(q.text));
    assert.ok(Math.hypot(...lab.at) > Math.hypot(...ar.at), "the value beyond the arrow, away from the coil");
    assert.equal(V.recs[0].text, `20${NBSP}mA`); assert.equal(V.recs[0].dir, Math.sign(i));
  }
  // the magnet: the north half dark, its velocity a muted open arrow along the motion, its value beside the coil
  const M = bodyView(L.parts[1], G.get("M")), dark = M.items.find((q) => q.fill === "pole_dark"), g = G.get("M");
  const cen = [dark.pts.reduce((s, q) => s + q[0], 0) / 4, dark.pts.reduce((s, q) => s + q[1], 0) / 4];
  assert.ok((cen[0] - g.C[0]) * (g.north[0] - g.C[0]) > 0, "the dark half is the north's");
  const va = M.items.find((q) => q.k === "arrow");
  assert.equal(va.style, "velocity"); near([va.u[0] * va.s, va.u[1] * va.s], [-1, 0], 0, "v −0.3 m/s: moving left along the axis");
  const vt = M.items.find((q) => q.k === "text" && /m\/s/.test(q.text));
  assert.equal(vt.text, `0.3${NBSP}m/s`); near(vt.at, [41, -(45 + 6)], 1e-12, "the arrow just past the coil's end (10 + 15 + 16 > 35 mm): its value still clear of the winding");
  const Mi = bodyView(L.parts[1], bodyGeometry(L, { M: { z: -0.03, v: -0.3 } }, MM).get("M")).items.find((q) => q.k === "text" && /m\/s/.test(q.text));
  near(Mi.at, [1, -(45 + 6)], 1e-12, "the arrow within the coil: its value beside the coil (its outer half-width 45 mm), not on its axis");
  const speedOf = (LL, z) => bodyView(LL.parts[1], bodyGeometry(LL, { M: { z, v: -0.3 } }, MM).get("M")).items.find((q) => q.k === "text" && /m\/s/.test(q.text));
  const named = (more) => compose({ ...IND, parts: IND.parts.map((p) => (p.id === "L" ? { ...p, label: "L", ...more } : p)) }), LN = named({ name_side: "leads" });
  near(speedOf(named({}), -0.03).at, [0.3 * 12 * (1 + 7) + 6, -(45 + 6)], 1e-12, "a named coil: clear of its name (1 letter, 7 of the value) along the axis");
  near(speedOf(named({}), -0.032).at, [-(0.3 * 12 * (1 + 7) + 6), -(45 + 6)], 1e-12, "on the arrow's side of it");
  near(speedOf(LN, -0.03).at, [1, -(45 + 6)], 1e-12, "the coil's name on its leads' side: nothing to clear");
  near(speedOf(L, 0.06).at, [60 + 15 + 16, -12], 1e-12, "more than 30 px past the coil's end: beside the arrow");
  const up = compose({ ...IND, parts: IND.parts.map((p) => (p.id === "L" ? { ...p, side: -G.get("L").side } : p)) });
  near(speedOf(up, 0.06).at, [91, 12], 1e-12, "the leads on the other side: the value on the side away from them");
  assert.equal(M.recs[0].text, `z = 1${NBSP}cm, v = −0.3${NBSP}m/s`);
  assert.deepEqual(texts(M, (q) => q.bold).sort(), ["N", "S"]);
  // the rings: the current's arrow beyond each ring's outer end; positive: away from the pivot on ring 0, toward it on 1
  const RBL = one([{ id: "Rb", kind: "ring_bar", at: "o", arm_m: 0.12, bar_w_m: 0.008, ring_d_m: 0.06, band_m: 0.015, wall_m: 0.002, rings: [{}, { cut: true, gap_m: 0.003 }] }]);
  const RV = bodyView(RBL.parts[0], bodyGeometry(RBL, { Rb: { theta: 0.1, i: [0.5, 0.5] } }, MM).get("Rb"));
  assert.equal(RV.recs[0].text, "turned by 5.73°");
  assert.deepEqual(RV.recs.slice(1).map((q) => [q.flow, q.text]), [[1, `500${NBSP}mA, on the ring's top away from the pivot`], [-1, `500${NBSP}mA, on the ring's top toward the pivot`]]);
  const R0 = bodyView(RBL.parts[0], bodyGeometry(RBL, { Rb: { i: [-0.9, 0] } }, MM).get("Rb"));
  const a0 = R0.items.find((q) => q.k === "arrow");
  near(a0.at, [162, 0], 1e-12, "beyond ring 0's outer end (120 + 30 + 12), off its axis"); near([a0.u[0] * a0.s, a0.u[1] * a0.s], [-1, 0], 1e-15, "−0.9 A: toward the pivot");
  assert.deepEqual(R0.recs.slice(1).map((q) => [q.flow, q.text]), [[-1, `900${NBSP}mA, on the ring's top toward the pivot`], [0, `0${NBSP}A`]]);
  assert.equal(R0.items.filter((q) => q.k === "line" && q.dash).length, 4, "each ring's two hidden bore edges, dashed");
  // the masses' total with the hanger, the block's s and v in their units, the dynamometer's range and reading
  const LV = compose({ points: { o: [0, 0] }, scale: { m: 1000 }, parts: [{ id: "Lv", kind: "lever", at: "o", length_m: 1, height_m: 0.02, pin_r_m: 0.002, hole_d_m: 0.008, holes_m: [0.4] },
    { id: "W", kind: "masses", hang: { part: "Lv", anchor: "h0" }, n: 3, mass_g: 50, hanger_g: 10, disc_d_m: 0.03, disc_t_m: 0.006, rod_m: 0.05 }] });
  assert.equal(bodyView(LV.parts[1], bodyGeometry(LV, {}, MM).get("W")).recs[0].text, `160${NBSP}g on its hanger`);
  const IN = one([{ id: "I", kind: "incline", at: "o", angle_deg: 30, length_m: 1, thick_m: 0.02 }, { id: "B", kind: "block", on: "I", length_m: 0.1, height_m: 0.05 },
                  { id: "D", ...DYN, hook: { part: "B", anchor: "front" }, axis: 30, label: "F" }]);
  const GI = bodyGeometry(IN, { B: { s: 0.3, v: 0.05 }, D: { F: 5 } }, MM), BV = bodyView(IN.parts[1], GI.get("B"));
  assert.equal(BV.recs[0].text, `30${NBSP}cm along the board, moving at 0.05${NBSP}m/s`);
  const ba = BV.items.find((q) => q.k === "arrow"); near([ba.u[0] * ba.s, ba.u[1] * ba.s], [Math.sqrt(3) / 2, -0.5], 1e-12, "up the slope");
  const DV = bodyView(IN.parts[2], GI.get("D"));
  assert.equal(DV.recs[0].text, `5${NBSP}N: beyond its range 0 … 4${NBSP}N`); assert.equal(DV.recs[0].pointer, "bad");
  assert.ok(DV.items.some((q) => q.k === "line" && q.c === "bad" && q.lw === 2.5), "the pointer red");
  assert.ok(texts(DV).includes(`F, scale 0 … 4${NBSP}N`), "the range as a range (F-6), not «F 4 N»");
  const ok = bodyView(IN.parts[2], bodyGeometry(IN, { D: { F: 1.5 } }, MM).get("D"));
  assert.equal(ok.recs[0].text, `reads 1.5${NBSP}N`); assert.equal(ok.recs[0].pointer, "accent");
  // the incline's angle: the arc inside the wedge (the short way, above the table), its value above the table; at 5°
  // below the table at the arc's end (F-18)
  const IV = bodyView(IN.parts[0], GI.get("I")), arc = IV.items.find((q) => q.k === "arc");
  close(canvasSweep(arc), Math.PI / 6, 1e-12, "the arc spans the 30°"); assert.ok(Math.sin(-(arc.a0 + arc.a1) / 2) > 0, "above the table");
  assert.ok(texts(IV).includes("30°") && IV.items.find((q) => q.text === "30°").at[1] < 0);
  const I5 = one([{ id: "I", kind: "incline", at: "o", angle_deg: 5, length_m: 1, thick_m: 0.02 }]);
  const v5 = bodyView(I5.parts[0], bodyGeometry(I5, {}, MM).get("I")).items.find((q) => q.text === "5°");
  assert.deepEqual(v5.at, [64, 4], "just past the 60 mm arc, below the table");
  // a rope's arcs drawn the short way, as computed: the quarter turn and the fixed pulley's half turn
  const PL = { points: { a: [-100, -20], b: [20, 100] }, scale: { m: 1000 }, parts: [{ id: "P", kind: "pulley", at: "o", radius_m: 0.02 },
               { id: "R", kind: "rope", path: ["a", { pulley: "P", turn: "cw" }, "b"] }] };
  const RL = compose({ ...PL, points: { ...PL.points, o: [0, 0] } }), RG = bodyGeometry(RL, {}, MM);
  const ra = bodyView(RL.parts[1], RG.get("R")).items.find((q) => q.k === "arc");
  close(canvasSweep(ra), Math.PI / 2, 1e-9, "a quarter turn, clockwise as seen"); assert.equal(ra.acw, false);
});

test("P-FS5 F-2: paintItems — the glyphs, the arcs' sense, the colour roles and the arrows' styles on a recording context", () => {
  const g = recorder();
  paintItems(g, [{ k: "mark", at: [0, 0], r: 4, into: true }], PO);
  assert.equal(g.calls.filter((c) => c[0] === "lineTo").length, 2, "⊗: two strokes of a cross"); assert.ok(!g.calls.some((c) => c[0] === "fill"));
  const h = recorder();
  paintItems(h, [{ k: "mark", at: [0, 0], r: 4, into: false }], PO);
  assert.ok(h.calls.some((c) => c[0] === "arc" && c[3] === 1.4) && h.calls.some((c) => c[0] === "fill" && c[1] === "ACCENT"), "⊙: a dot");
  const a = recorder();
  paintItems(a, [{ k: "arc", C: [0, 0], r: 10, a0: 0, a1: 1, acw: true, c: "ink", lw: 1 }, { k: "arc", C: [0, 0], r: 10, a0: 0, a1: 1, acw: false, c: "ink", lw: 1 }], PO);
  assert.deepEqual(a.calls.filter((c) => c[0] === "arc").map((c) => c[6]), [true, false]);
  const c = recorder();
  paintItems(c, [{ k: "line", A: [0, 0], B: [1, 0], c: "bad", lw: 2.5 }, { k: "line", A: [0, 0], B: [1, 0], c: "accent", lw: 2.5 },
                 { k: "shape", pts: [[0, 0], [1, 0], [1, 1]], fill: "pole_dark", stroke: null }, { k: "shape", pts: [[0, 0], [1, 0], [1, 1]], fill: "copper", stroke: "ink", lw: 1 }], PO);
  assert.deepEqual(c.calls.filter((q) => q[0] === "stroke" || q[0] === "fill").map((q) => q[1]), ["BAD", "ACCENT", "#5c636a", "#c06a2b", "INK"]);
  const v = recorder();
  paintItems(v, [{ k: "arrow", at: [0, 0], u: [1, 0], s: -1, style: "velocity" }, { k: "arrow", at: [5, 0], u: [0, 1], s: 1, style: "current" }], PO);
  assert.deepEqual(v.calls.filter((q) => q[0] === "arrow"), [["arrow", [5, 0], [0, 1], 1]], "a current's arrow: the filled glyph");
  assert.ok(v.calls.filter((q) => q[0] === "stroke").every((q) => q[1] === "MUTED"), "a velocity's: muted");
  const tip = v.calls.filter((q) => q[0] === "lineTo")[0];
  assert.deepEqual(tip.slice(1), [-13, 0], "its tip along the velocity (left)");
  const t2 = recorder();
  paintItems(t2, [{ k: "text", text: "x", at: [1, 2], n: [0, 1], size: "fs", c: "muted" }, { k: "text", text: "N", at: [3, 4], n: null, size: 10, bold: true, c: "pole_on_dark" }], PO);
  assert.deepEqual(t2.calls.filter((q) => q[0] === "label" || q[0] === "text"), [["label", "x", [1, 2], [0, 1], "MUTED"], ["text", "N", 3, 4, "#ffffff"]]);
});

test("P-FS5 F-4, F-6, F-18: the accessible list says every body; quantities with a no-break space", () => {
  const L = compose(IND), G = bodyGeometry(L, {}, MM);
  const tv = bodyView(L.parts[2], G.get("T"));
  assert.equal(tv.recs[0].text, `tube (copper), 1${NBSP}m long, bore 13${NBSP}mm`);
  // its walls drawn 4 px wide in copper beside the bore (its 1 mm wall is 1 px here), its name and material at its top
  const walls = tv.items.filter((q) => q.k === "line" && q.c === "copper");
  assert.equal(walls.length, 2); assert.ok(walls.every((q) => q.lw === 4 && Math.abs(Math.abs(q.A[0] - 300) - 8.5) < 1e-9));
  assert.ok(tv.items.filter((q) => q.k === "text").every((q) => q.at[1] < -500), "the labels above the tube's upper end");
  assert.deepEqual(texts(tv), ["copper"]);
  const IN = one([{ id: "I", kind: "incline", at: "o", angle_deg: 30, length_m: 1, thick_m: 0.02, surface: "felt", felt_m: 0.004 }]);
  assert.equal(bodyView(IN.parts[0], bodyGeometry(IN, {}, MM).get("I")).recs[0].text, `board 1${NBSP}m at 30° to the table, its surface felt`);
  const PLs = { points: { ceil: [-40, -100], top: [20, -100], fx: [20, 0], mv: [-20, 150], hand: [40, 300] }, scale: { m: 1000 },
                parts: [{ id: "F", kind: "pulley", at: "fx", radius_m: 0.02, mount: "top" }, { id: "Mv", kind: "pulley", at: "mv", radius_m: 0.02 },
                        { id: "R", kind: "rope", path: ["ceil", { pulley: "Mv", turn: "ccw" }, { pulley: "F", turn: "cw" }, "hand"] }] };
  const PL = compose(PLs), PG = bodyGeometry(PL, {}, MM);
  assert.deepEqual(PL.parts.map((p) => bodyView(p, PG.get(p.id)).recs[0].text),
                   [`fixed pulley, radius 2${NBSP}cm`, `movable pulley, radius 2${NBSP}cm`, `rope, ${lengthText(PG.get("R").length_m)} long`]);
  assert.equal(qtyText(1.5, "N"), `1.5${NBSP}N`); assert.equal(lengthText(0.5707), `57.1${NBSP}cm`); assert.equal(lengthText(0.004), `4${NBSP}mm`);
  // the rope's two ends at named points are fixed: a hatch at each, across the rope; an end on a body's anchor is not
  assert.equal(PG.get("R").fixings.length, 2); near(PG.get("R").fixings[0].at, PG.get("R").segs[0][0], 0, "at the rope's first point");
  const onHook = compose({ ...PLs, parts: [...PLs.parts.slice(0, 2), { id: "D", ...DYN, handle: "hand", axis: -90 },
                                           { ...PLs.parts[2], path: [...PLs.parts[2].path.slice(0, 3), { part: "D", anchor: "hook" }] }] });
  assert.equal(bodyGeometry(onHook, {}, MM).get("R").fixings.length, 1, "the end on the dynamometer's hook is no fixing");
  // the coil's current: its value on the side of its lead away from the coil, whichever way the lead runs (F-18)
  const CL = compose({ points: { c: [0, 0], t1: [-100, 45], t2: [60, 80] }, scale: { m: 1000 }, parts: [IND.parts[0]] }), CG = bodyGeometry(CL, {}, MM).get("L");
  const CV = bodyView(CL.parts[0], CG, { I: { L: 0.02 } }), car = CV.items.find((q) => q.k === "arrow"), cl = CV.items.find((q) => q.k === "text" && /mA/.test(q.text));
  assert.ok(cl.at[1] > car.at[1] && car.at[1] > 45, "a lead along the coil's bottom: the arrow and its value below it");
  // at rest a block shows no velocity's arrow or value; the list says 0
  const BL = one([{ id: "I", kind: "incline", at: "o", angle_deg: 30, length_m: 1, thick_m: 0.02 }, { id: "B", kind: "block", on: "I", length_m: 0.1, height_m: 0.05 }]);
  const bv = bodyView(BL.parts[1], bodyGeometry(BL, { B: { s: 0.3, v: 0 } }, MM).get("B"));
  assert.ok(!bv.items.some((q) => q.k === "arrow") && !texts(bv).some((x) => /m\/s/.test(x)));
  assert.equal(bv.recs[0].text, `30${NBSP}cm along the board, moving at 0${NBSP}m/s`);
});

test("P-FS5 F-7: a magnet turning about its centre (S31's generator), counterclockwise for a positive phi", () => {
  const L = one([{ id: "M", kind: "magnet", at: "o", axis: 0, length_m: 0.03, diameter_m: 0.015, north: 1, label: "M" }]);
  const M = bodyGeometry(L, { M: { phi: Math.PI / 2 } }, MM).get("M");
  near(M.north, [0, -15], 1e-12, "the N end up after a quarter turn counterclockwise"); near(M.south, [0, 15], 1e-12, "S down");
  near(turn([1, 0], 0.3), dirOf((0.3 * 180) / Math.PI), 1e-15, "turn: counterclockwise as seen");
  const V = bodyView(L.parts[0], M);
  assert.ok(V.items.some((q) => q.k === "spin"), "its spin axis at its centre"); assert.equal(V.recs[0].text, `z = 0${NBSP}cm, v = —; turned by 90°`);
  assert.ok(!bodyView(L.parts[0], bodyGeometry(L, {}, MM).get("M")).items.some((q) => q.k === "spin"), "no spin axis without a turn");
  // a magnet in the open (Lenz's rings): its name above it, or below when its velocity's arrow is above it
  const up = one([{ id: "M", kind: "magnet", at: "o", axis: 90, length_m: 0.03, diameter_m: 0.015, label: "M" }]);
  const nameAt = (v) => bodyView(up.parts[0], bodyGeometry(up, { M: { v } }, MM).get("M")).items.find((q) => q.text === "M").at;
  assert.deepEqual([nameAt(0.5), nameAt(-0.5)], [[0, -21], [0, 21]]);
  const ML = compose({ ...IND, parts: IND.parts.map((p) => (p.id === "M" ? { ...p, label: "M" } : p)) });
  assert.deepEqual(bodyView(ML.parts[1], bodyGeometry(ML, {}, MM).get("M")).items.find((q) => q.text === "M").at, [0, 7.5 + 6], "a magnet in a bore: its name beside it");
  // its placement over a full turn: a circle of its half-length (and corners) about its centre
  const S = one([{ id: "M", kind: "magnet", at: "o", axis: 0, length_m: 0.03, diameter_m: 0.015, travel_rad: [0, 2 * Math.PI] }]);
  assert.equal(bodyPoses(S).length, 74); close(bodyExtent(S)[1], -Math.hypot(15, 7.5), 2e-3, "the corners' circle");
  assert.throws(() => bodyGeometry(compose(IND), { M: { phi: 0.1 } }, MM), /cannot turn/);
});

test("P-FS5 F-8: a 2 + 2 block and tackle — one movable block of two sheaves, the rope's length, a common displacement", () => {
  // E-RIG's order from the dead end: m1, f1, m2, f2; sheaves 20 mm, the rope's pieces all vertical
  const TK = { points: { ceil: [-60, 0], fb: [40, 0], top: [40, -60], mb: [0, 200], end: [100, 300] }, scale: { m: 1000 },
               parts: [{ id: "F", kind: "pulley", at: "fb", radius_m: 0.02, sheaves_m: [-0.04, 0.04], mount: "top" },
                       { id: "M", kind: "pulley", at: "mb", radius_m: 0.02, sheaves_m: [-0.04, 0.04] },
                       { id: "W", kind: "masses", hang: { part: "M", anchor: "hook" }, n: 2, mass_g: 50, disc_d_m: 0.03, disc_t_m: 0.006, rod_m: 0.05 },
                       { id: "R", kind: "rope", path: ["ceil", { pulley: "M", sheave: 0, turn: "ccw" }, { pulley: "F", sheave: 0, turn: "cw" },
                                                       { pulley: "M", sheave: 1, turn: "ccw" }, { pulley: "F", sheave: 1, turn: "cw" }, "end"] }] };
  const L = compose(TK), G = bodyGeometry(L, {}, MM), R = G.get("R");
  near(G.get("M").anchors.hook, [0, 232], 1e-12, "one hook under the block's middle, 1.6 r below the axles");
  assert.deepEqual(G.get("M").sheaves.map((s) => s.C), [[-40, 200], [40, 200]]);
  assert.deepEqual(R.arcs.map((a) => a.ccw), [true, false, true, false]);
  for (const a of R.arcs) close(a.sweep, Math.PI, 1e-12, "half a turn on each sheave");
  close(R.length, 4 * 200 + 300 + 4 * Math.PI * 20, 1e-9, "four 200 mm pieces, the 300 mm end, four half turns");
  // the block lifted 50 mm (d, y up): every moving sheave and the load with it; the rope 4 × 50 mm shorter
  const U = bodyGeometry(L, { M: { d: [0, 0.05] } }, MM);
  assert.deepEqual(U.get("M").sheaves.map((s) => s.C), [[-40, 150], [40, 150]]); near(U.get("W").top, [0, 182], 1e-12, "the load");
  close(R.length - U.get("R").length, 200, 1e-9, "four strands shortened by 50 mm each");
  assert.equal(bodyView(L.parts[1], G.get("M")).recs[0].text, `movable block, pulleys: 2, radius 2${NBSP}cm`);
  assert.throws(() => compose({ ...TK, parts: TK.parts.map((p) => (p.id === "M" ? { ...p, sheaves_m: [0, 0.03] } : p)) }), /sheaves overlap/);
  assert.throws(() => compose({ ...TK, parts: TK.parts.map((p) => (p.id === "R" ? { ...p, path: ["ceil", { pulley: "M", sheave: 2, turn: "ccw" }, "end"] } : p)) }), /sheave 2/);
});

test("P-FS5 F-9: a dimension (along a line, x or y, its offset's side) and the lever's hole numbers", () => {
  const pts = { o: [0, 0], q: [300, -100] }, dim = (x) => compose({ points: pts, scale: { m: 1000 }, parts: [{ id: "h", kind: "dimension", from: "o", to: "q", label: "h", ...x }] });
  const at = (x) => bodyGeometry(dim(x), {}, MM).get("h");
  close(at({ along: "x" }).length_m, 0.3, 1e-12, "the horizontal distance"); close(at({ along: "y" }).length_m, 0.1, 1e-12, "the vertical one");
  close(at({}).length_m, Math.hypot(0.3, 0.1), 1e-12, "along the line");
  near(at({ along: "x", offset_m: 0.02 }).Q0, [0, -20], 1e-12, "x: a positive offset up (left of from → to)");
  near(at({ along: "y", offset_m: 0.02 }).Q1, [-20, -100], 1e-12, "y upward: a positive offset to the left");
  const V = bodyView(dim({ along: "y" }).parts[0], at({ along: "y" }));
  assert.ok(texts(V).includes(`h = 10${NBSP}cm`)); assert.equal(V.recs[0].text, `10${NBSP}cm`);
  assert.equal(bodyView(dim({ text: "12.5 cm" }).parts[0], at({ text: "12.5 cm" })).recs[0].text, "12.5 cm", "the world's text, as written");
  assert.throws(() => dim({ along: "z" }), /along z/);
  // the holes numbered outward from the pivot on each side (the pivot 5 cm right of the middle)
  const LV = { id: "Lv", kind: "lever", at: "o", length_m: 1, height_m: 0.02, pivot_m: 0.05, pin_r_m: 0.002, hole_d_m: 0.008, holes_m: [-0.4, -0.1, 0.1, 0.4], numbers: true };
  const G = bodyGeometry(one([LV]), {}, MM).get("Lv");
  assert.deepEqual(G.holeLabels, ["2", "1", "1", "2"]);
  assert.deepEqual(bodyGeometry(one([{ ...LV, holes_m: [-0.25, 0.05, 0.35] }]), {}, MM).get("Lv").holeLabels, ["1", "0", "1"]);
  assert.deepEqual(texts(bodyView(LV, G), (q) => q.size === "small"), ["2", "1", "1", "2"]);
  assert.deepEqual(bodyGeometry(one([{ ...LV, numbers: false, hole_labels: ["a", "b", "c", "d"] }]), {}, MM).get("Lv").holeLabels, ["a", "b", "c", "d"]);
  assert.throws(() => one([{ ...LV, hole_labels: ["a"] }]), /one text per hole/);
  // the centre of mass off the bar's line (com_m from the bar's middle: along, across)
  near(bodyGeometry(one([{ ...LV, com: true, com_m: [0.1, 0.01] }]), {}, MM).get("Lv").Cm, [50, -10], 1e-12, "100 mm along, 10 mm up from the middle");
});

test("P-FS5 F-13, F-14, F-15: a rope passing a sheave by, masses longer than their rod, a block off its board, the coil's leads", () => {
  const R = ropeGeometry([{ P: [-100, 0], r: 0 }, { P: [0, 20.000001], r: 20, s: -1 }, { P: [100, 0], r: 0 }]);
  assert.equal(R.arcs[0].touch, false); assert.equal(R.arcs[0].sweep, 0); close(R.length, 200, 1e-6, "no loop round it");
  assert.equal(ropeGeometry([{ P: [-100, 0], r: 0 }, { P: [0, 20], r: 20, s: 1 }, { P: [100, 0], r: 0 }]).arcs[0].touch, true);
  const L = compose({ points: { a: [-100, 0], c: [0, 20.000001], b: [100, 0] }, scale: { m: 1000 },
                      parts: [{ id: "P", kind: "pulley", at: "c", radius_m: 0.02 }, { id: "R", kind: "rope", path: ["a", { pulley: "P", turn: "cw" }, "b"] }] });
  assert.deepEqual(bodyGeometry(L, {}, MM).problems, ["rope R passes P by: the turn given would wrap it once round, drawn without it"]);
  assert.throws(() => one([{ id: "W", kind: "masses", at: "o", n: 10, mass_g: 100, disc_d_m: 0.03, disc_t_m: 0.008, rod_m: 0.06 }]), /do not fit its rod/);
  assert.doesNotThrow(() => one([{ id: "W", kind: "masses", at: "o", n: 7, mass_g: 100, disc_d_m: 0.03, disc_t_m: 0.008, rod_m: 0.06 }]));
  const BL = one([{ id: "I", kind: "incline", at: "o", angle_deg: 20, length_m: 0.5, thick_m: 0.02 }, { id: "B", kind: "block", on: "I", length_m: 0.1, height_m: 0.05 }]);
  assert.deepEqual(bodyGeometry(BL, { B: { s: 0.7 } }, MM).problems, ["B at 0.7 m is off its board I (0 … 0.4 m)"]);
  assert.deepEqual(bodyGeometry(BL, { B: { s: 0.4 } }, MM).problems, []);
  // a vertical coil with its terminals straight below: the leads on the from terminal's side, not by round-off
  const CL = (x) => compose({ points: { c: [0, 0], t1: [-60, 80], t2: [60, 80] }, scale: { m: 1000 }, parts: [{ ...IND.parts[0], axis: 90, ...x }] });
  const C = bodyGeometry(CL({}), {}, MM).get("L");
  assert.equal(C.side, 1); near(C.leadFrom[0], [-45, 35], 1e-9, "from's lead at the bottom left, toward t1");
  assert.equal(bodyGeometry(CL({ side: -1 }), {}, MM).get("L").side, -1, "the layout's side");
  assert.throws(() => CL({ side: 2 }), /side is 2/);
});

test("P-FS5 F-19: felt on the incline; slotted masses standing on a block along its surface's normal", () => {
  const parts = (surface) => [{ id: "I", kind: "incline", at: "o", angle_deg: 30, length_m: 1, thick_m: 0.02, ...surface },
                              { id: "B", kind: "block", on: "I", length_m: 0.1, height_m: 0.05 },
                              { id: "W", kind: "masses", on: { part: "B", anchor: "top" }, n: 2, mass_g: 100, disc_d_m: 0.03, disc_t_m: 0.008, rod_m: 0.05 }];
  const wood = bodyGeometry(one(parts({})), { B: { s: 0.3 } }, MM), felt = bodyGeometry(one(parts({ surface: "felt", felt_m: 0.004 })), { B: { s: 0.3 } }, MM);
  const n = wood.get("I").n;
  near(felt.get("B").Q, add2(wood.get("B").Q, n, 4), 1e-9, "the block on the 4 mm felt");
  assert.deepEqual(boxOf(felt.get("I").felt), boxOf([felt.get("I").board[3], felt.get("I").board[2], felt.get("I").T1, felt.get("I").T0]));
  assert.equal(bodyGeometry(one(parts({ surface: "felt", felt_m: 0.004 })), {}, MM).get("I").surface, "felt");
  assert.throws(() => one(parts({ surface: "felt" })), /felt_m/); assert.throws(() => one(parts({ surface: "ice" })), /surface is ice/);
  const W = wood.get("W"), top = wood.get("B").anchors.top;
  near(W.B, top, 0, "the base on the block's top"); near(W.up, n, 0, "stacked along the surface's normal");
  near(W.anchors.stack, add2(top, n, 4 + 2 * 8), 1e-9, "the stack's top: the base plate and two discs");
  assert.throws(() => one([...parts({}).slice(0, 2), { ...parts({})[2], hang: "o" }]), /one of the three/);
});
const add2 = (P, v, s) => [P[0] + v[0] * s, P[1] + v[1] * s];

test("P-31: a magnet seen end-on — a disc, its north half dark and turning with phi, its letters on its halves", () => {
  const part = { id: "M", kind: "magnet", at: "o", axis: 0, length_m: 0.0254, diameter_m: 0.04, end_on: true, north: 1, spin: true, travel_rad: [0, 2 * Math.PI] };
  const L = one([part]), at = (phi, p = part) => { const K = one([p]); return bodyView(K.parts[0], bodyGeometry(K, { M: { phi } }, MM).get("M")); };
  const mid = (q) => [Math.cos((q.a0 + q.a1) / 2), Math.sin((q.a0 + q.a1) / 2)];  // the sector's middle direction (the canvas's y down)
  const half = (V, tone) => V.items.find((q) => q.k === "sector" && q.fill === tone);
  const V0 = at(0), Vq = at(Math.PI / 2);
  near(mid(half(V0, "pole_dark")), [1, 0], 1e-12, "phi 0: north toward the axis (right)"); near(mid(half(V0, "pole_light")), [-1, 0], 1e-12, "south opposite");
  near(mid(half(Vq, "pole_dark")), [0, -1], 1e-12, "a quarter turn counterclockwise: north up the screen");
  near(mid(half(at(0, { ...part, north: -1 }), "pole_dark")), [-1, 0], 1e-12, "north −1: the other half");
  assert.equal(half(V0, "pole_dark").r, 20, "its radius the magnet's, not its length"); close(half(V0, "pole_dark").a1 - half(V0, "pole_dark").a0, Math.PI, 1e-12, "a half disc");
  assert.ok(!V0.items.some((q) => q.k === "shape"), "no rectangle"); assert.ok(V0.items.some((q) => q.k === "circle" && q.r === 20 && q.stroke === "ink"), "its rim");
  const N = Vq.items.find((q) => q.text === "N"), S = Vq.items.find((q) => q.text === "S");
  assert.ok(N.at[1] < -5 && N.at[1] > -20 && S.at[1] > 5 && S.at[1] < 20, "the letters on their halves"); assert.deepEqual([N.c, S.c], ["pole_on_dark", "pole_on_light"]);
  near(bodyExtent(L), [-20, -20, 20, 20], 1e-9, "the box of its disc in every turn");
  // too small for its letters: beside its rim, on their poles' sides
  const small = at(0, { ...part, diameter_m: 0.01 }), n = small.items.find((q) => q.text === "N");
  assert.ok(n.at[0] > 5 && n.at[1] === 0 && n.c === "ink");
  assert.throws(() => compose({ ...IND, parts: IND.parts.map((p) => (p.id === "M" ? { ...p, end_on: true } : p)) }), /not seen end-on/);
});

test("P-31: a small magnet in a tube has its letters outside the wall drawn; above the tube, beside the magnet", () => {
  const L = one([{ id: "T", kind: "tube", at: "o", length_m: 0.2, bore_m: 0.008, wall_m: 0.001, material: "copper" },
                 { id: "M", kind: "magnet", in: "T", length_m: 0.01, diameter_m: 0.006, north: 1 }]);
  const at = (z) => bodyView(L.parts[1], bodyGeometry(L, { M: { z } }, MM).get("M")).items.filter((q) => q.k === "text" && q.bold);
  const [N, S] = at(0.02);  // down the tube: the bore 4 px, its wall drawn 4 px, half a letter (9 px) and a little beyond
  assert.deepEqual([N.text, S.text], ["N", "S"]); close(Math.abs(N.at[0]), 4 + 4 + 0.8 * 9, 1e-9, "clear of the wall"); assert.ok(N.at[1] > S.at[1], "north +1 leads down the tube");
  assert.equal(Math.sign(N.at[0]), 1, "on the side of the velocity's value");
  const speed = bodyView(L.parts[1], bodyGeometry(L, { M: { z: 0.02, v: 0.1 } }, MM).get("M")).items.find((q) => q.k === "text" && /m\/s/.test(q.text));
  close(speed.at[0], 24 + 14 + 6, 1e-9, "the velocity's value beyond the letters and a gate's housing");
  close(Math.abs(at(-0.13)[0].at[0]), 3 + 0.8 * 9, 1e-9, "above the tube: beside the magnet");
});

test("P-31: Lenz's rings as one strip — its length, the rings inside it, the slit on the cut ring's outer upper side", () => {
  const RB = { id: "Rb", kind: "ring_bar", at: "o", arm_m: 0.0525, bar_w_m: 0.017, band_m: 0.017, ring_d_m: 0.055, wall_m: 0.001, strip: true,
               rings: [{ cut: false }, { cut: true, gap_m: 0.007, slit_deg: 45 }] };
  const L = one([RB]), G = bodyGeometry(L, {}, MM).get("Rb"), V = bodyView(L.parts[0], G), box = (q) => [Math.min(...q.map((x) => x[0])), Math.max(...q.map((x) => x[0]))];
  near(bodyExtent(L), [-80, -8.5, 80, 8.5], 1e-9, "160 mm over all, 17 mm wide"); near(G.rings[0].C, [52.5, 0], 1e-12, "the rings' centres 52.5 mm from the needle");
  assert.equal(G.pieces.length, 2, "one slit: two pieces");
  const x = -(52.5 + 27.5 * Math.SQRT1_2), g = 7 * Math.SQRT1_2 / 2;
  near(box(G.pieces[0]), [-80, x - g], 1e-9, "the outer piece ends at the slit"); near(box(G.pieces[1]), [x + g, 80], 1e-9, "the rest of the strip in one piece");
  assert.equal(V.items.filter((q) => q.k === "shape").length, 2); assert.equal(V.items.filter((q) => q.k === "line" && q.dash).length, 6, "each ring's hidden side and bore edges, dashed");
  assert.equal(bodyGeometry(one([{ ...RB, rings: [{}, {}] }]), {}, MM).get("Rb").pieces.length, 1, "no slit: the whole strip");
  near(box(bodyGeometry(one([{ ...RB, rings: [{ cut: true, gap_m: 0.007 }, {}] }]), {}, MM).get("Rb").pieces[1]), [56, 80], 1e-9, "slit_deg 0: at ring 0's top");
  const nameAt = (theta) => bodyView({ ...L.parts[0], label: "Lenz's rings" }, bodyGeometry(L, { Rb: { theta } }, MM).get("Rb")).items.find((q) => q.text === "Lenz's rings");
  { const q = nameAt(0.25), up = q.at[0] * q.n[0] + q.at[1] * q.n[1]; close(up, 8.5 + 6 + Math.sin(0.25) * 0.3 * 12 * 12, 1e-9, "the bar turned a little: its name farther by what half its width reaches over"); }
  { const q = nameAt(0.5); close(q.at[0] * q.n[0] + q.at[1] * q.n[1], 8.5 + 6, 1e-9, "turned more, the name starts at its corner"); }
  assert.throws(() => one([{ ...RB, bar_w_m: 0.01 }]), /one strip/); assert.throws(() => one([{ ...RB, rings: [{ cut: true, gap_m: 0.007, slit_deg: 90 }, {}] }]), /slit at 90/);
  assert.equal(bodyGeometry(one([{ ...RB, strip: undefined }]), {}, MM).get("Rb").pieces, null, "without strip: as before");
});

test("P-31: a light gate across a tube's end; a coil's terminals with their texts", () => {
  const T = { id: "T", kind: "tube", at: "o", length_m: 1, bore_m: 0.013, wall_m: 0.001, material: "copper" }, GT = { id: "G", kind: "gate", at: { part: "T", anchor: "head" }, span_m: 0.05, box_m: [0.012, 0.02], label: "2" };
  const L = one([T, GT]), G = bodyGeometry(L, {}, MM).get("G"), V = bodyView(L.parts[1], G);
  near(G.C, [0, 500], 1e-9, "at the tube's lower end"); near(G.beam.map((q) => q[0]).sort((a, b) => a - b), [-25, 25], 1e-9, "its beam across the axis, 50 mm");
  near(bodyExtent(L), [-45, -500, 45, 506], 1e-9, "the drawing's extent: the beam to scale, no least size in px there");
  near(bodyExtent(one([T, { ...GT, span_m: 0.02 }])), [-30, -500, 30, 506], 1e-9, "a short beam too");
  assert.ok(G.beam.every((q) => Math.abs(q[1] - 500) < 1e-9), "level with the tube's end");
  assert.deepEqual(boxOf(G.boxes[0]).map((x) => Math.round(x)), [25, 494, 45, 506], "a housing 12 × 20 mm outside the beam");
  near(bodyGeometry(L, {}, { pxPerM: 200 }).get("G").beam.map((q) => q[0]).sort((a, b) => a - b), [-24, 24], 1e-9, "50 mm at 200 px a metre: at least 24 px to each side, room for a letter");
  const named = one([{ ...T, label: "13", label_side: "left" }]), NV = bodyView(named.parts[0], bodyGeometry(named, {}, MM).get("T")).items.filter((q) => q.k === "text");
  assert.deepEqual(NV.map((q) => q.text), ["13", "copper"]); assert.ok(NV.every((q) => Math.abs(q.at[0] + 38) < 1e-9 && q.n[0] === -1 && q.at[1] > -500), "the name and the material left of the upper end");
  assert.ok(V.items.some((q) => q.k === "line" && q.dash), "the beam dashed"); assert.equal(V.recs[0].text, "light gate"); assert.ok(texts(V).includes("2"));
  near(bodyGeometry(one([{ ...GT, at: "o", axis: 0 }]), {}, MM).get("G").beam.map((q) => q[1]).sort((a, b) => a - b), [-25, 25], 1e-9, "at a point: across the axis given");
  assert.throws(() => one([T, { ...GT, box_m: 0.01 }]), /box_m/); assert.throws(() => one([T, { ...GT, span_m: 0 }]), /span_m/);
  assert.ok(drawOrder([{ kind: "magnet" }, { kind: "gate" }]).map((p) => p.kind)[0] === "gate", "behind the magnet");
  const C = compose({ ...IND, parts: IND.parts.map((p) => (p.id === "L" ? { ...p, ends: ["1", "2"] } : p)) });
  const CV = bodyView(C.parts[0], bodyGeometry(C, {}, MM).get("L")), t1 = CV.items.find((q) => q.text === "1"), t2 = CV.items.find((q) => q.text === "2");
  near(t1.at, [-53, 80], 1e-9, "1 at from's terminal, on the side of the other"); near(t2.at, [53, 80], 1e-9, "2 at to's");
  assert.equal(CV.items.filter((q) => q.k === "circle").length, 2, "a terminal's ring at each");
  const nameAt = (more) => { const K = compose({ ...IND, parts: IND.parts.map((p) => (p.id === "L" ? { ...p, label: "L", ...more } : p)) }); return bodyView(K.parts[0], bodyGeometry(K, {}, MM).get("L")).items.find((q) => q.text && q.text.startsWith("L")).at; };
  assert.ok(nameAt({})[1] < 0 && nameAt({ name_side: "leads" })[1] > 0, "the name away from the leads, or on their side");
  close(nameAt({})[1], -nameAt({ name_side: "leads" })[1], 1e-9, "as far from the winding");
  assert.ok(!bodyView(IND.parts[0], bodyGeometry(compose(IND), {}, MM).get("L")).items.some((q) => q.k === "circle"), "none without ends");
});
