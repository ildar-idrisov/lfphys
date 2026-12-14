// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// C04 (review R-S4c): the «Power line» schematic of every built point against the circuit the point computed. Reads
// /out/c02_line_points.json (c02 writes it from the implementers' built atlas: each point's header netlist and slots,
// every frame's currents), composes S46's LAYOUT_LINE for the point's slots (a copy of web/view.js with its
// "/static/js/" imports pointed at the repository's player/js, written to /out) and checks it with the player's own
// schematic.js: nodesOf against the netlist (a part on other nodes, an element computed but not drawn, a node drawn
// twice) and wireCurrents (Kirchhoff's current law on every drawn node) on every frame.
// Run (node image): node /lf/reviews/2026-12-12_internal_EX4-S46-line/c04_schematic_check.mjs [--help]
import { readFileSync, writeFileSync } from "node:fs";

if (process.argv.includes("--help")) {
  console.log("usage: node c04_schematic_check.mjs  (reads /out/c02_line_points.json; see the header)");
  process.exit(0);
}
const P = "/lf/visualizations/player/js/";
const { setCatalogue } = await import(P + "i18n.js");
setCatalogue("en", {});
const { compose, nodesOf, wireCurrents } = await import(P + "schematic.js");
const vid = "s46_oscillating_circuit";
const list = JSON.parse(readFileSync("/out/c02_line_points.json", "utf8"))[vid];
const src = readFileSync(`/lf/visualizations/${vid}/web/view.js`, "utf8").replaceAll('"/static/js/', `"file://${P}`);
writeFileSync(`/out/c04_view_${vid}.mjs`, src);
const V = await import(`/out/c04_view_${vid}.mjs`);
let bad = 0, frames = 0;
const kinds = new Set();
for (const s of list) {
  const L = compose(V.LAYOUT_LINE, s.slots);
  kinds.add(JSON.stringify(s.slots));
  const nd = nodesOf(L, s.netlist);
  const probs = nd.problems.map((p) => `nodes: ${p.text}`);
  let worst = 0;
  for (const f of s.frames) {
    frames++;
    const w = wireCurrents(L, f.i, {});
    probs.push(...w.problems.map((p) => `t ${f.t}: ${p.text}`));
    if (w.missing.length) probs.push(`t ${f.t}: currents missing for ${w.missing.join(", ")}`);
  }
  const drawn = new Set(L.parts.map((p) => p.id).concat(L.wires.filter((w) => w.element).map((w) => w.element)));
  const undrawn = Object.keys(s.netlist).filter((k) => !drawn.has(k));
  console.log(`${JSON.stringify(s.params)} slots ${JSON.stringify(s.slots)}: ${s.frames.length} frames; ` +
              `netlist elements not drawn: ${undrawn.join(", ") || "none"} (declared undrawn: ${(L.undrawn || []).join(", ")})` +
              (probs.length ? `\n    ${[...new Set(probs)].slice(0, 8).join("\n    ")}` : "; no problem"));
  if (probs.length) bad++;
}
console.log(`${list.length} points (${kinds.size} distinct slot sets), ${frames} frames checked, ${bad} with a problem`);
