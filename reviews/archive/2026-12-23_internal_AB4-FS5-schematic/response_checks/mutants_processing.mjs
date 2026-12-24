// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// P-FS5 (the processing of review AB4-FS5): mutants of the processed schematic.js, the review's harness (scripts/
// mutants.mjs): s<NN> the successors of the review's mutants whose text the processing replaced (the same change in the
// new code), p<NN> mutants that undo or bend the processing's fixes. Each is [name, find, replace]; find must occur
// exactly once. Run on a copy of visualizations/: node mutants_processing.mjs <copy> [--help]
import { readFileSync, writeFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
if (process.argv.includes("--help")) { console.log("usage: node mutants_processing.mjs <copy of visualizations/>"); process.exit(0); }
const dir = process.argv[2], f = `${dir}/player/js/schematic.js`, orig = readFileSync(f, "utf8");
const M = [
 // successors of the review's r13 … r70 (their text is gone)
 ["s13 masses disc order", "quad(B, up, across, base + k * th, base + (k + 1) * th, -r, r)", "quad(B, up, across, base + (k + 1) * th, base + (k + 2) * th, -r, r)"],
 ["s16 masses hang up", "up = [0, -1]; loop = add(top, up, -m(", "up = [0, 1]; loop = add(top, up, -m("],
 ["s17 pulley hook up", "hook = add(mid, [0, 1], m(", "hook = add(mid, [0, -1], m("],
 ["s25 incline thick /2", "W0 = add(A, nU, m(p.thick_m))", "W0 = add(A, nU, m(p.thick_m) / 2)"],
 ["s39 dyn state axis ignored", "e = ar !== undefined ? fromRad(ar) : dirOf(num(p.axis, 90))", "e = dirOf(num(p.axis, 90))"],
 ["s40 dyn default axis down", "dirOf(num(p.axis, 90)), n = perp(e)", "dirOf(num(p.axis, -90)), n = perp(e)"],
 ["s46 magnet v sign", "v: num(S(p).v), hostR", "v: S(p).v === undefined ? undefined : -S(p).v, hostR"],
 ["s47 magnet ignores host axis", "u0 = host ? host.u : dirOf(num(p.axis, 0))", "u0 = dirOf(num(p.axis, 0))"],
 ["s58 layers off", "export const drawOrder = (parts) => [...parts].sort((a, b) => layerOf(a) - layerOf(b));", "export const drawOrder = (parts) => [...parts];"],
 ["s59a coil ⊗/⊙ swapped (view)", "const into = mk.sign * Math.sign(i) > 0;", "const into = mk.sign * Math.sign(i) < 0;"],
 ["s59b coil ⊗/⊙ swapped (paint)", "      if (it.into) {", "      if (!it.into) {"],
 ["s60a rope arcs long way (view)", "acw: a.ccw, c:", "acw: !a.ccw, c:"],
 ["s60b rope arcs long way (paint)", "g.arc(...it.C, it.r, it.a0, it.a1, it.acw)", "g.arc(...it.C, it.r, it.a0, it.a1, !it.acw)"],
 ["s61 ring arrow flipped", "items.push({ k: \"arrow\", at, u: r.flow, s, style: \"current\" });", "items.push({ k: \"arrow\", at, u: [-r.flow[0], -r.flow[1]], s, style: \"current\" });"],
 ["s62 dyn pointer never red", "out ? \"bad\" : \"accent\", 2.5);  // the pointer", "\"accent\", 2.5);  // the pointer"],
 ["s63 magnet poles' greys swapped", "[[G.northSign, \"pole_dark\"], [-G.northSign, \"pole_light\"]]", "[[G.northSign, \"pole_light\"], [-G.northSign, \"pole_dark\"]]"],
 ["s64 magnet z in m as cm", "z: qtyText(100 * G.z, \"cm\")", "z: qtyText(G.z, \"cm\")"],
 ["s65 block s in m as cm", "s: qtyText(100 * G.s, \"cm\")", "s: qtyText(G.s, \"cm\")"],
 ["s66 masses text no hanger", "tot = qtyText(G.total_g, \"g\", \"\")", "tot = qtyText(G.total_g - num(p.hanger_g, 0), \"g\", \"\")"],
 ["s67 magnet velocity arrow flipped", "items.push({ k: \"arrow\", at, u: G.u0, s, style: \"velocity\" });", "items.push({ k: \"arrow\", at, u: G.u0, s: -s, style: \"velocity\" });"],
 ["s68 coil current arrow toward terminal", "ul = unit2(T, W), mid", "ul = unit2(W, T), mid"],
 ["s69 ring theta deg text in rad", "const degText = (rad) => `${fmt((rad * 180) / Math.PI, \".3g\")}°`;", "const degText = (rad) => `${fmt(rad, \".3g\")}°`;"],
 ["s70 incline arc other side", "acw: G.sd > 0, c: \"ink\", lw: 1", "acw: G.sd < 0, c: \"ink\", lw: 1"],
 // the processing's fixes undone or bent
 ["p01 F-1 dynamometer's full range not in the poses", "axes.push([p.id, \"F\", [0, p.range_N]]);", "axes.push([p.id, \"F\", [0, 0]]);"],
 ["p02 F-1 travel_m ignored", "axes.push([p.id, key, pair(p, p.travel_m, key === \"d\")]);", "pair(p, p.travel_m, key === \"d\");"],
 ["p03 F-1 placement at rest only", "for (const pose of bodyPoses(L)) {", "for (const pose of [{}]) {"],
 ["p04 F-1 turns at their ends only", "n = Math.max(1, Math.ceil(Math.abs(a1 - a0) / (Math.PI / 36) - 1e-9));", "n = 1;"],
 ["p05 F-1 never the combinations", "if (axes.reduce((s, a) => s * a[2].length, 1) <= cap) {", "if (false) {"],
 ["p06 F-10 a magnet's velocity drawn as a current", "u: G.u0, s, style: \"velocity\" });", "u: G.u0, s, style: \"current\" });"],
 ["p07 F-4 ring: always «away»", "away = dot(r.flow, r.out) > 0 ? 1 : -1", "away = 1"],
 ["p08 F-5 tube's wall at its scale", "const wpx = Math.max(4, G.rout - G.rin);", "const wpx = G.rout - G.rin;"],
 ["p09 F-5 tube labelled at its lower end", "top = G.anchors.tail[1] <= G.anchors.head[1]", "top = G.anchors.tail[1] >= G.anchors.head[1]"],
 ["p10 F-6 the range read as a force", "name ? t(\"{name}, scale 0 … {max}\", { name, max })", "name ? `${name} ${max}`"],
 ["p11 F-7 phi clockwise", "-u[0] * Math.sin(a) + u[1] * Math.cos(a)]", "u[0] * Math.sin(a) + u[1] * Math.cos(a)]"],
 ["p12 F-7 a magnet turning inside a tube accepted", "if (host && phi !== 0) throw", "if (false) throw"],
 ["p13 F-8 the rope's sheave index ignored", "const sh = g.sheaves[q.sheave === undefined ? 0 : q.sheave];", "const sh = g.sheaves[0];"],
 ["p14 F-8 the sheaves not moved by d", "axles = offs.map((x) => add(C, [1, 0], m(x)))", "axles = offs.map((x) => add(pt(p.at, p.id), [1, 0], m(x)))"],
 ["p15 F-8 overlapping sheaves accepted", "if (!(so[k] - so[k - 1] >= 2 * p.radius_m)) throw", "if (false) throw"],
 ["p16 F-9 dimension's offset to the right", "Q0 = add(P0, n, off), Q1 = add(P1, n, off)", "Q0 = add(P0, n, -off), Q1 = add(P1, n, -off)"],
 ["p17 F-9 along x measures y", "along === \"x\" ? [B[0], A[1]]", "along === \"x\" ? [A[0], B[1]]"],
 ["p18 F-9 holes numbered from the middle", "[sgn * (h - pv), k]", "[sgn * h, k]"],
 ["p19 F-11 the bore's edges at the outer diameter", "inner: D - m(p.wall_m)", "inner: D"],
 ["p20 F-13 a full loop round a sheave passed by", "if (sweep > tau - 1e-6) { sweep = 0; touch = false; }", ""],
 ["p21 F-14 too many discs accepted", "if (!((p.n + 0.5) * p.disc_t_m <= p.rod_m * (1 + 1e-12))) throw", "if (false) throw"],
 ["p22 F-14 a block beyond its board's top not said", "if (s < -1e-9 || s + p.length_m > host.length_m * (1 + 1e-9))", "if (s < -1e-9)"],
 ["p23 F-15 the leads' side by round-off", "Math.abs(mn) > 1e-9 * Math.hypot(mid[0], mid[1]) ? mn :", "true ? mn :"],
 ["p24 F-15 the layout's side ignored", "const side = p.side === 1 || p.side === -1 ? p.side : ref < 0 ? -1 : 1", "const side = ref < 0 ? -1 : 1"],
 ["p25 F-17 a state axis accepted", "if (S(p).axis !== undefined) throw", "if (false) throw"],
 ["p26 F-18 a block at rest shows its arrow and 0 m/s", "        if (s) {  // at rest no arrow", "        if (true) {  // at rest no arrow"],
 ["p27 F-18 a shallow board's angle far along the table", "if (dL <= 2.2 * R) text(", "if (true) text("],
 ["p28 F-18 a plain space before the unit", "const NB = \"\\u00a0\";", "const NB = \" \";"],
 ["p29 F-19 the felt's thickness ignored", "T0 = add(W0, nU, felt)", "T0 = W0"],
 ["p30 F-19 masses on a block stand vertically", "up = upAt(p.on);", "up = [0, -1];"],
 ["p31 F-12 com_m across downward", "add(add(Cb, b, m(com[0])), nU, m(com[1]))", "add(add(Cb, b, m(com[0])), nU, -m(com[1]))"],
 ["p32 F-10 the ring's arrow back on its axis", "at = add(r.C, r.out, G.D + 12)", "at = add(r.C, r.a, G.w + 10)"],
 ["p33 F-18 the coil's current label toward the coil", "if (dot(nl, [mid[0] - G.C[0], mid[1] - G.C[1]]) < 0) nl = [-nl[0], -nl[1]];", ""],
 ["p34 paint: a velocity in the accent colour", "arrowOpen(g, it.at, it.u, it.s, o.colours.muted)", "arrowOpen(g, it.at, it.u, it.s, o.colours.accent)"],
 ["p35 paint: a text's colour dropped", "o.label(g, it.text, it.at, it.n, col(it.c))", "o.label(g, it.text, it.at, it.n, null)"],
 ["p36 F-9 along y measures the line", "along === \"y\" ? [A[0], B[1]] : B", "along === \"y\" ? B : B"],
 ["p37 lengthText: mm not scaled", "a < 0.01 ? qtyText(1000 * x, \"mm\")", "a < 0.01 ? qtyText(x, \"mm\")"],
 ["p38 a rope fixed at an anchor too", "fixed: typeof q === \"string\"", "fixed: true"],
 ["p39 F-1 extent: the poses' errors not checked at compose", "  bodyExtent(L);  // the bodies drawn to scale", "  (() => {})(L);  // the bodies drawn to scale"],
 ["p40 F-1 clipped bodies not checked", "x < -0.5 || y < -0.5 || x > W + 0.5 || y > H + 0.5", "false"],
 ["p41 F-13 a refused frame: the bodies drawn at rest", ".filter(([id]) => !BODY_KINDS[(L.parts.find((q) => q.id === id) || {}).kind])", ""],
 ["p42 F-13 a refused frame not said", "problems.push(String(e.message).replace(/^schematic: /, \"\"));", ""],
];
const res = [];
for (const [k, [name, a, b]] of M.entries()) {
  const n = orig.split(a).length - 1;
  if (n !== 1) { res.push(`${name} BAD-FIND(${n})`); continue; }
  writeFileSync(f, orig.replace(a, b));
  let r;
  try { execFileSync("node", ["--test", "player/js/tests/schematic.test.mjs"], { cwd: dir, stdio: "ignore" }); r = "SURVIVED"; } catch { r = "killed"; }
  res.push(`${name.slice(0, 3)} ${r} ${name.slice(4)}`);
}
writeFileSync(f, orig);
console.log(res.join("\n"));
const valid = res.filter((x) => !/BAD-FIND/.test(x));
console.log(`successors: ${valid.filter((x) => /^s.. killed/.test(x)).length}/${valid.filter((x) => /^s/.test(x)).length} killed; processing: ${valid.filter((x) => /^p.. killed/.test(x)).length}/${valid.filter((x) => /^p/.test(x)).length} killed`);
