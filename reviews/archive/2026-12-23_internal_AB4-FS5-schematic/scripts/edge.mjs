// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
import { setCatalogue } from "/lf/visualizations/player/js/i18n.js";
import { compose, bodyGeometry, ropeGeometry } from "/lf/visualizations/player/js/schematic.js";
setCatalogue("en", {});
// a rope grazing a pulley (no deflection), and one deflected by 1e-9 rad, both senses
for (const [y, s] of [[20, -1], [20.000001, -1], [19.999999, -1], [-20, 1], [20, 1]]) {
  try { const R = ropeGeometry([{ P: [-100, 0], r: 0 }, { P: [0, y], r: 20, s }, { P: [100, 0], r: 0 }]);
        console.log(`centre y ${y} s ${s}: sweep ${R.arcs[0].sweep} length ${R.length} (straight 200)`); }
  catch (e) { console.log(`centre y ${y} s ${s}: refused ${e.message}`); }
}
// a 45° rope turn: a pulley turning a horizontal rope down (r 20)
const R = ropeGeometry([{ P: [-100, -20], r: 0 }, { P: [0, 0], r: 20, s: -1 }, { P: [20, 100], r: 0 }]);
console.log(`quarter turn: sweep ${(R.arcs[0].sweep * 180 / Math.PI).toFixed(6)}°, length ${R.length} vs ${100 + 100 + 10 * Math.PI}`);
// block beyond the board's end, magnet in a ring bar, lever pivot through a hole
const L = compose({ points: { o: [0, 0] }, scale: { m: 1000 }, parts: [{ id: "I", kind: "incline", at: "o", angle_deg: 20, length_m: 0.5, thick_m: 0.02 }, { id: "B", kind: "block", on: "I", length_m: 0.1, height_m: 0.05 }] });
const G = bodyGeometry(L, { B: { s: 0.7 } }, { pxPerM: 1000 }).get("B");
console.log(`block s 0.7 on a 0.5 m board: drawn (no refusal, no flag): back corner ${G.Q.map((x) => x.toFixed(1))}`);
try { compose({ points: { o: [0, 0], q: [10, 0] }, scale: { m: 1000 }, parts: [{ id: "Rb", kind: "ring_bar", at: "o", arm_m: 0.12, bar_w_m: 0.008, ring_d_m: 0.06, band_m: 0.015, wall_m: 0.002, rings: [{}] }, { id: "M", kind: "magnet", in: "Rb", length_m: 0.03, diameter_m: 0.015 }] }); console.log("magnet in ring_bar: accepted"); }
catch (e) { console.log(`magnet in ring_bar: refused: ${e.message}`); }
try { compose({ points: { o: [0, 0] }, scale: { m: 1000 }, parts: [{ id: "T", kind: "tube", at: "o", length_m: 1, bore_m: 0.011, wall_m: 0.002, material: "copper" }, { id: "M", kind: "magnet", in: "T", length_m: 0.012, diameter_m: 0.012 }] }); console.log("Ø12 in 15×2: accepted"); }
catch (e) { console.log(`Ø12 magnet in a 15 × 2 mm tube (bore 11 mm): refused: ${e.message}`); }
// masses: 10 discs of 8 mm on a 60 mm rod
const Lm = compose({ points: { o: [0, 0] }, scale: { m: 1000 }, parts: [{ id: "W", kind: "masses", at: "o", n: 10, mass_g: 100, disc_d_m: 0.03, disc_t_m: 0.008, rod_m: 0.06 }] });
const W = bodyGeometry(Lm, {}, { pxPerM: 1000 }).get("W");
console.log(`10 × 8 mm discs on a 60 mm rod: stack top ${(W.B[1] - W.base - 10 * 8).toFixed(1)} px, the loop at ${W.loop[1]} px: the stack ${W.B[1] - W.base - 80 < W.loop[1] ? "rises above the hanger's loop (accepted)" : "fits"}`);
// coil: terminals' midpoint on the axis line (axis 90, terminals symmetric below): side decided by round-off
for (const ax of [90, -90, 0, 180, 270]) {
  const Lc = compose({ points: { c: [0, 0], t1: [-2, 0], t2: [2, 0] }, scale: { m: 20 }, parts: [{ id: "L", kind: "coil", from: "t1", to: "t2", at: "c", axis: ax, length_m: 0.07, bore_m: 0.04582, outer_m: 0.09 }] });
  console.log(`coil axis ${ax}, terminals symmetric about the axis line: side ${bodyGeometry(Lc, {}, { pxPerM: 20 }).get("L").side}`);
}
