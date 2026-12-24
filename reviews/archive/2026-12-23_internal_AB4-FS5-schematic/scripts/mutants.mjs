// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// R-FS5 mutants of F-S5's new code in schematic.js (none of them in fs5/mut): each is [name, find, replace]; find must
// occur exactly once. Run: node mutants.mjs <visualizations dir copy> (writes the mutant, runs the Node test, restores)
import { readFileSync, writeFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
const dir = process.argv[2], f = `${dir}/player/js/schematic.js`, orig = readFileSync(f, "utf8");
const M = [
 // geometry (exported, Node-testable)
 ["ring axis flipped", "+ theta), a = perp(b);\n", "+ theta), a = [-perp(b)[0], -perp(b)[1]];\n"],
 ["ring band x2", "w = m(p.band_m) / 2, I = S(p).i", "w = m(p.band_m), I = S(p).i"],
 ["ring gap /2", "gap: r.cut ? m(r.gap_m) : 0", "gap: r.cut ? m(r.gap_m) / 2 : 0"],
 ["ring bar into rings", "reach = arm - D,", "reach = arm,"],
 ["ring overlap check off", "if (!(p.arm_m > p.ring_d_m / 2))", "if (!(p.arm_m > 0))"],
 ["ring currents swapped", "i: num(I[k]), flow", "i: num(I[1 - k]), flow"],
 ["ring cut flag ignored", "cut: !!r.cut, gap", "cut: false, gap"],
 ["ring angle deg as rad", "fromRad((num(p.angle, 0) * Math.PI) / 180 + theta), a", "fromRad(num(p.angle, 0) + theta), a"],
 ["lever hole check no radius", "Math.abs(h) + p.hole_d_m / 2 <= L2", "Math.abs(h) <= L2"],
 ["lever height x2", "hh = m(p.height_m) / 2;", "hh = m(p.height_m);"],
 ["lever pin r/2", "pinR: m(p.pin_r_m)", "pinR: m(p.pin_r_m) / 2"],
 ["lever centre anchor = pivot", "const anchors = { pivot: P, centre: Cb };", "const anchors = { pivot: P, centre: P };"],
 ["lever holes from pivot", "hx = holes.map((h) => add(Cb, b, m(h)))", "hx = holes.map((h) => add(P, b, m(h)))"],
 ["masses disc order", "B[1] - base - (k + 1) * th], [B[0] + r, B[1] - base - k * th]", "B[1] - base - (k + 2) * th], [B[0] + r, B[1] - base - (k + 1) * th]"],
 ["masses disc d not /2", "r = m(p.disc_d_m) / 2, th", "r = m(p.disc_d_m), th"],
 ["masses n not integer", "Number.isInteger(p.n) && p.n >= 0", "p.n >= 0"],
 ["masses hang up", "down = [0, 1], loop", "down = [0, -1], loop"],
 ["pulley hook up", "hook = add(C, [0, 1], m(num(p.frame_m", "hook = add(C, [0, -1], m(num(p.frame_m"],
 ["pulley frame_m ignored", "m(num(p.frame_m, 1.6 * p.radius_m))", "m(1.6 * p.radius_m)"],
 ["rope turn swapped", "s: q.turn === \"ccw\" ? 1 : -1", "s: q.turn === \"ccw\" ? -1 : 1"],
 ["rope straight length dropped", "length += Math.hypot(T2[0] - T1[0], T2[1] - T1[1]);", ""],
 ["rope arc length /2", "length += N.r * sweep;", "length += (N.r * sweep) / 2;"],
 ["rope length_m unit", "length_m: R.length / pxPerM", "length_m: R.length"],
 ["rope ends on pulley allowed", "if (k === 0 || k === p.path.length - 1) throw", "if (false) throw"],
 ["rope overlap check off", "if (!(d > 0) || Math.abs(q) > 1)", "if (!(d > 0))"],
 ["incline thick /2", "T0 = add(A, nU, m(p.thick_m))", "T0 = add(A, nU, m(p.thick_m) / 2)"],
 ["incline foot at end", "foot = [end[0], A[1]];", "foot = [end[0], end[1]];"],
 ["incline angle upper 90 incl", "p.angle_deg < 90)", "p.angle_deg <= 90)"],
 ["incline b y sign", "b = [sd * Math.cos(al), -Math.sin(al)]", "b = [sd * Math.cos(al), Math.sin(al)]"],
 ["block wheels 0.25/0.75", "[0.2, 0.8].map", "[0.25, 0.75].map"],
 ["block top anchor at front", "top: add(add(Q, host.b, len / 2), host.n, h)", "top: add(add(Q, host.b, len), host.n, h)"],
 ["block back anchor at top", "anchors: { back: add(Q, host.n, h / 2)", "anchors: { back: add(Q, host.n, h)"],
 ["block on non-incline allowed", "if (host.kind !== \"incline\") throw", "if (false) throw"],
 ["dyn z0 = sc", "z0 = pad + sc;", "z0 = sc;"],
 ["dyn pad not /2", "pad = (len - sc) / 2", "pad = len - sc"],
 ["dyn under threshold", "under = F !== undefined && F < 0;", "under = F !== undefined && F < -1;"],
 ["dyn handle anchor mid", "handle: add(Bh, e, len) }", "handle: add(Bh, e, len / 2) }"],
 ["dyn major exact equality", "major: Math.abs(q - Math.round(q)) < 1e-6", "major: q === Math.round(q)"],
 ["dyn last tick dropped", "k <= Math.round(nd); k++", "k < Math.round(nd); k++"],
 ["dyn state axis ignored", "dirOf(num(S(p).axis, p.axis, 90))", "dirOf(num(p.axis, S(p).axis, 90))"],
 ["dyn default axis down", "dirOf(num(S(p).axis, p.axis, 90))", "dirOf(num(S(p).axis, p.axis, -90))"],
 ["dyn hook/handle xor off", "if ((p.hook === undefined) === (p.handle === undefined)) throw", "if (false) throw"],
 ["dyn scale>body check off", "if (!(p.scale_m <= p.length_m)) throw", "if (false) throw"],
 ["dyn handle no shift", "Bh = add(shift(pt(p.handle, p.id), p), e, -len)", "Bh = add(pt(p.handle, p.id), e, -len)"],
 ["dyn major default 10", "majorStep(p.range_N, 5)", "majorStep(p.range_N, 10)"],
 ["magnet diameter not /2", "rad = m(p.diameter_m) / 2, N", "rad = m(p.diameter_m), N"],
 ["magnet v sign", "z, v: num(S(p).v), northSign", "z, v: S(p).v === undefined ? undefined : -S(p).v, northSign"],
 ["magnet ignores host axis", "u = host ? host.u : dirOf(num(p.axis, 0))", "u = dirOf(num(p.axis, 0))"],
 ["magnet host kind check off", "if (host && !(host.kind === \"tube\" || host.kind === \"coil\")) throw", "if (false) throw"],
 ["coil marks at rout", "at: add(C, n, (s * (rin + rout)) / 2)", "at: add(C, n, s * rout)"],
 ["coil leadTo at tail", "leadTo: [add(add(C, u, half), n, side * rout), T]", "leadTo: [add(add(C, u, -half), n, side * rout), T]"],
 ["coil mark uses n", "sign: circulationMark(u, [n[0] * s, n[1] * s])", "sign: circulationMark(n, [u[0] * s, u[1] * s])"],
 ["coil bore not /2", "rin = m(p.bore_m) / 2, rout = m(p.outer_m) / 2", "rin = m(p.bore_m), rout = m(p.outer_m) / 2"],
 ["tube anchors swapped", "anchors: { tail: add(C, u, -half), head: add(C, u, half) }", "anchors: { tail: add(C, u, half), head: add(C, u, -half) }"],
 ["tube bore not /2", "const rin = m(p.bore_m) / 2, rout = rin + m(p.wall_m)", "const rin = m(p.bore_m), rout = rin + m(p.wall_m)"],
 ["shift x sign", "[P[0] + m(d[0]), P[1] - m(d[1])]", "[P[0] - m(d[0]), P[1] - m(d[1])]"],
 ["need allows zero", "p[k] > 0)) throw", "p[k] >= 0)) throw"],
 ["bbox uses state-free ext of magnet only", "ext: quad(C, u, n, -half, half, -rad, rad) };", "ext: [C] };"],
 ["layers off", "for (const p of [...L.parts].sort((a, b) => layerOf(a) - layerOf(b)))", "for (const p of [...L.parts])"],
 // drawing (createSchematic; not reachable from Node)
 ["draw coil ⊗/⊙ swapped", "if (s > 0) { const c = r * Math.SQRT1_2;", "if (s < 0) { const c = r * Math.SQRT1_2;"],
 ["draw rope arcs long way", "g.arc(...a.C, a.r, -a.a0, -a.a1, a.ccw)", "g.arc(...a.C, a.r, -a.a0, -a.a1, !a.ccw)"],
 ["draw ring arrow flipped", "arrowGlyph(g, at, r.flow, s);", "arrowGlyph(g, at, [-r.flow[0], -r.flow[1]], s);"],
 ["draw dyn pointer never red", "out ? bad : accent, 2.5);", "accent, 2.5);"],
 ["draw magnet poles' greys swapped", "[[G.northSign, dark], [-G.northSign, light]]", "[[G.northSign, light], [-G.northSign, dark]]"],
 ["draw magnet z in m as cm", "z: qty(100 * G.z, \"cm\")", "z: qty(G.z, \"cm\")"],
 ["draw block s in m as cm", "s: qty(100 * G.s, \"cm\")", "s: qty(G.s, \"cm\")"],
 ["draw masses text no hanger", "m: qty(G.total_g, \"g\", \"\") }) }));", "m: qty(G.total_g - num(p.hanger_g, 0), \"g\", \"\") }) }));"],
 ["draw magnet velocity arrow flipped", "arrowGlyph(g, at, G.u, s);", "arrowGlyph(g, at, G.u, -s);"],
 ["draw coil current arrow toward terminal", "ul = unit2(T, W), nl", "ul = unit2(W, T), nl"],
 ["draw ring theta deg text in rad", "const deg = (G.theta * 180) / Math.PI;\n    info.parts.push(bodyRec(p, { xy: G.P, theta: G.theta, text: t(\"turned by", "const deg = G.theta;\n    info.parts.push(bodyRec(p, { xy: G.P, theta: G.theta, text: t(\"turned by"],
 ["draw incline arc other side", "g.arc(...G.A, R, a0, a1, G.sd > 0)", "g.arc(...G.A, R, a0, a1, G.sd < 0)"],
];
const res = [];
for (const [k, [name, a, b]] of M.entries()) {
  const n = orig.split(a).length - 1;
  if (n !== 1) { res.push(`r${String(k).padStart(2, "0")} BAD-FIND(${n}) ${name}`); continue; }
  writeFileSync(f, orig.replace(a, b));
  let r = "killed";
  try { execFileSync("node", ["--test", "player/js/tests/schematic.test.mjs"], { cwd: dir, stdio: "ignore" }); r = "SURVIVED"; } catch { r = "killed"; }
  res.push(`r${String(k).padStart(2, "0")} ${r} ${name}`);
}
writeFileSync(f, orig);
console.log(res.join("\n"));
const killed = res.filter((x) => / killed /.test(x)).length, valid = res.filter((x) => !/BAD-FIND/.test(x)).length;
console.log(`${killed}/${valid} killed`);
