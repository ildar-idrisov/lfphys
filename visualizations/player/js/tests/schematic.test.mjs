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
//    the peak detector keeping a one-sample spike among 10⁵ samples and drawing sparse samples exactly, the screen's y.
// Run from visualizations/: node --test player/js/tests/*.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { setCatalogue } from "../i18n.js";
import { arrowSign, compose, designator, displayText, endName, groups, niceBar, nodesOf, placement, siText, widthOf, wireCurrents } from "../schematic.js";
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
