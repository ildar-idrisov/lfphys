// Does schematic.js's wireCurrents report a Kirchhoff violation at a node that carries a ground symbol?
// Run (playwright image): node /lf/reviews/archive/2026-12-06_internal_EX3-circuits/school/kcl_at_ground.mjs
import { compose, wireCurrents, nodesOf } from "/lf/visualizations/player/js/schematic.js";
const base = {
  points: { p: [0, 0], q: [4, 0], r: [4, 4], g: [0, 4] },
  parts: [{ id: "B", kind: "dc_source", from: "p", to: "g" }, { id: "R", kind: "resistor", from: "q", to: "r" },
          { id: "gnd", kind: "ground", at: "g" }],
  wires: [{ path: ["p", "q"] }, { path: ["r", "g"] }],
};
const L = compose(base);
// the correct state: the source's current from p through it to g is −1 A (it pushes 1 A out of p), R carries +1 A q→r
const ok = wireCurrents(L, { B: -1, R: 1 });
console.log("consistent currents:", JSON.stringify(ok.problems));
// a wrong state: R's current 2 A (1 A missing at both nodes p…q and r…g)
const bad = wireCurrents(L, { B: -1, R: 2 });
console.log("R = 2 A against the source's 1 A:", JSON.stringify(bad.problems));
// the same without the ground symbol
const L2 = compose({ ...base, parts: base.parts.filter((p) => p.kind !== "ground") });
console.log("same without the ground symbol:", JSON.stringify(wireCurrents(L2, { B: -1, R: 2 }).problems));
