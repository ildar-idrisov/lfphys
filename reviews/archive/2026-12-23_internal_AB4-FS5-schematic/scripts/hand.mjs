// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// R-FS5 hand checks (review only): F-S5's geometry against independent closed forms.
import { setCatalogue } from "/lf/visualizations/player/js/i18n.js";
import { compose, bodyGeometry, ropeGeometry, majorStep, circulationMark, topFlow } from "/lf/visualizations/player/js/schematic.js";
import { fmt } from "/lf/visualizations/player/js/ui.js";
setCatalogue("en", {});
const out = [];
const ok = (name, got, want, tol) => out.push(`${Math.abs(got - want) <= tol ? "ok  " : "FAIL"} ${name}: ${got} vs ${want}`);
// 1. common tangents of two equal-sense / opposite-sense pulleys (y down px), closed forms
for (const [s1, s2] of [[1, 1], [1, -1]]) {
  const C1 = [0, 0], C2 = [300, 40], r1 = 20, r2 = 35, d = Math.hypot(300, 40);
  const R = ropeGeometry([{ P: [-100, 200], r: 0 }, { P: C1, r: r1, s: s1 }, { P: C2, r: r2, s: s2 }, { P: [400, 250], r: 0 }]);
  const [A, B] = R.segs[1], L = Math.hypot(B[0] - A[0], B[1] - A[1]);
  ok(`tangent between pulleys (${s1},${s2})`, L, s1 === s2 ? Math.sqrt(d * d - (r2 - r1) ** 2) : Math.sqrt(d * d - (r1 + r2) ** 2), 1e-9);
  // the tangent from the free end: sqrt(dist^2 - r^2)
  const [A0, B0] = R.segs[0];
  ok(`tangent from a point (${s1},${s2})`, Math.hypot(B0[0] - A0[0], B0[1] - A0[1]), Math.sqrt(100 ** 2 + 200 ** 2 - r1 * r1), 1e-9);
}
// 2. a 2 + 2 tackle, vertical pieces: length = straight pieces + 4 half turns
{
  const r = 20, R = ropeGeometry([{ P: [-20, -100], r: 0 }, { P: [0, 300], r, s: 1 }, { P: [0, 0], r, s: -1 }, { P: [100, 300], r, s: 1 }, { P: [100, 0], r, s: -1 }, { P: [120, 400], r: 0 }]);
  // ccw under m1 then cw over f1 (same x: the piece between them is the crossed tangent of two circles at distance 300)
  const cross = Math.sqrt(300 ** 2 - (2 * r) ** 2), ang = Math.asin((2 * r) / 300);
  // arcs: m1 from its left (180°) round the bottom to the crossed tangent; the exact total by the formula below
  const want = 400 + 400 /*end pieces: from y=-100 to 300, and 0 to 400*/ + 3 * cross + r * (Math.PI + ang) * 2 + r * (Math.PI + 2 * ang) * 2 - 0;
  out.push(`info  2+2 tackle (all pulleys in one column pairs): F-S5 ${R.length.toFixed(6)} px; arcs ${R.arcs.map((a) => (a.sweep * 180 / Math.PI).toFixed(3)).join(", ")}°`);
  // independent: sum of straight pieces from segs must equal hypot of each; arcs must equal r·sweep; check closure
  let s = 0; for (const [P, Q] of R.segs) s += Math.hypot(Q[0] - P[0], Q[1] - P[1]); for (const a of R.arcs) s += a.r * a.sweep;
  ok("2+2 length = pieces + arcs", R.length, s, 1e-9);
  // every arc's sweep from the tangency: arrival and departure points on the circle
  for (const [k, a] of R.arcs.entries()) { const p = R.segs[k][1], q = R.segs[k + 1][0]; ok(`arc ${k} arrival on rim`, Math.hypot(p[0] - a.C[0], p[1] - a.C[1]), r, 1e-9); ok(`arc ${k} departure on rim`, Math.hypot(q[0] - a.C[0], q[1] - a.C[1]), r, 1e-9); }
  // closed form for the middle arcs: f1: arrive by the crossed tangent from m1 (angle ang off vertical), leave by the crossed one to m2
  // arrival at 180° + asin(2r/300) (y up), departure at 90° + atan2(−300, 100) − asin(2r/√(100²+300²)); clockwise sweep
  ok("f1 sweep by hand (crossed tangents)", R.arcs[1].sweep, Math.PI + Math.asin(2 * r / 300) - (Math.PI / 2 + Math.atan2(-300, 100) - Math.asin(2 * r / Math.hypot(100, 300))), 1e-9);
}
// 3. a 1 N dynamometer by 0.02 N (LD's precision type): majors every 0.2 N, its labels
{
  const L = compose({ points: { h: [0, 0] }, scale: { m: 1000 }, parts: [{ id: "D", kind: "dynamometer", handle: "h", range_N: 1, division_N: 0.02, length_m: 0.2, width_m: 0.02, scale_m: 0.15, rod_m: 0.02 }] });
  const G = bodyGeometry(L, { D: { F: 0.37 } }, { pxPerM: 1000 }).get("D");
  out.push(`info  1 N / 0.02 N: ${G.ticks.length} ticks, majors ${G.ticks.filter((t) => t.major).map((t) => fmt(t.F)).join(" ")}; majorStep(1,5) ${majorStep(1, 5)}`);
  const zero = G.ticks[0].at, P = G.P; ok("pointer 0.37 N: 0.37 × 150 mm from the zero mark", Math.hypot(P[0] - zero[0], P[1] - zero[1]), 55.5, 1e-9);
  // range 5 N by 0.1 N, 10 N by 0.2 N, 2 N by 0.05 N
  for (const [rg, dv] of [[5, 0.1], [10, 0.2], [2, 0.05], [3, 0.1], [0.5, 0.01]]) {
    const L2 = compose({ points: { h: [0, 0] }, scale: { m: 1000 }, parts: [{ id: "D", kind: "dynamometer", handle: "h", range_N: rg, division_N: dv, length_m: 0.2, width_m: 0.02, scale_m: 0.15, rod_m: 0.02 }] });
    const T = bodyGeometry(L2, {}, { pxPerM: 1000 }).get("D").ticks;
    out.push(`info  ${rg} N by ${dv} N: ${T.length} ticks, majors ${T.filter((t) => t.major).map((t) => fmt(t.F)).join(" ")}`);
  }
}
// 4. right-hand rules, hand: axis up, left side, positive right-handed current: out of the screen (⊙ −1)
ok("coil, axis up, left side", circulationMark([0, -1], [-1, 0]), -1, 0);
ok("coil, axis left, top side", circulationMark([-1, 0], [0, -1]), 1, 0);  // −x × r̂(up) : (−x̂) × (−ŷ_scr)... into the screen
// ring: axis east (right) from above: positive current on its top flows (a × toward viewer): x̂ × (−ẑ_scr)=(0,1): down the screen = south
{ const f = topFlow([1, 0]); ok("ring axis east: top flow south x", f[0], 0, 0); ok("ring axis east: top flow south y", f[1], 1, 0); }
// 5. lever: off-centre pivot, a mass at 0.2 m right of the bar's middle with the pivot 0.05 m right of the middle: 0.15 m arm
{
  const L = compose({ points: { o: [0, 0] }, scale: { m: 1000 }, parts: [{ id: "Lv", kind: "lever", at: "o", length_m: 0.6, height_m: 0.02, pivot_m: 0.05, pin_r_m: 0.002, hole_d_m: 0.006, holes_m: [-0.25, 0.2] }] });
  const G = bodyGeometry(L, { Lv: { theta: 0.2 } }, { pxPerM: 1000 }).get("Lv");
  ok("lever arm (horizontal) at 0.2 rad", G.holes[1][0] - G.P[0], 150 * Math.cos(0.2), 1e-9);
  ok("left hole's arm", G.holes[0][0] - G.P[0], -300 * Math.cos(0.2), 1e-9);
}
// 6. incline: the block's back face 0.3 m up a 20° board: its height above the table = thick·cos + 0.3·sin
{
  const L = compose({ points: { o: [0, 0] }, scale: { m: 1000 }, parts: [{ id: "I", kind: "incline", at: "o", angle_deg: 20, length_m: 1, thick_m: 0.02 }, { id: "B", kind: "block", on: "I", length_m: 0.1, height_m: 0.05 }] });
  const G = bodyGeometry(L, { B: { s: 0.3 } }, { pxPerM: 1000 }).get("B"), a = 20 * Math.PI / 180;
  ok("block's lower back corner height", -G.Q[1], 20 * Math.cos(a) + 300 * Math.sin(a), 1e-9);
  ok("board's upper end height (support)", -bodyGeometry(L, {}, { pxPerM: 1000 }).get("I").end[1], 1000 * Math.sin(a), 1e-9);
}
console.log(out.join("\n"));
