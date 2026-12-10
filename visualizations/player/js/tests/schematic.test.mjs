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
//    nodes, Kirchhoff's law with their currents, their own consistency and the accessible list's ends.
// Run from visualizations/: node --test player/js/tests/*.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { setCatalogue } from "../i18n.js";
import { arrowSign, compose, coreSegments, designator, displayText, earthNode, endName, frameOf, groups, KINDS, niceBar, nodesOf, partPaths,
         partProblems, pinsOf, placement, rheostatGeometry, siText, switch2Geometry, switchPos, transformerGeometry, widthOf, wireCurrents } from "../schematic.js";
import { columns, divText, onGrid, sampleIndexAt, step125, sweepWindow, yOf } from "../scope.js";

setCatalogue("en", {});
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
