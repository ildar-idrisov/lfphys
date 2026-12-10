// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// C05 (review R-S4a), step 2 of 2: for every set-up of /out/c05_setups.json (step 1, c05_schematic_setups.py), the
// world's view layout composed for the header's slots (a copy of web/view.js with its "/static/js/" imports pointed at
// the repository's player/js, written to /out) and checked by the player's own schematic.js: nodesOf against the
// netlist, and wireCurrents (Kirchhoff's law on every drawn node, the parts' own consistency) on every frame.
// Run (node image): node /lf/reviews/2026-12-10_internal_EX4-S24-S25-S27/c05_schematic_check.mjs [--help]
import { readFileSync, writeFileSync } from "node:fs";

if (process.argv.includes("--help")) {
  console.log("usage: node c05_schematic_check.mjs  (reads /out/c05_setups.json, checks every drawn set-up; see the header)");
  process.exit(0);
}
const P = "/lf/visualizations/player/js/";
const { setCatalogue } = await import(P + "i18n.js");
setCatalogue("en", {});
const { compose, nodesOf, wireCurrents } = await import(P + "schematic.js");
const setups = JSON.parse(readFileSync("/out/c05_setups.json", "utf8"));
for (const [vid, list] of Object.entries(setups)) {
  const src = readFileSync(`/lf/visualizations/${vid}/web/view.js`, "utf8").replaceAll('"/static/js/', `"file://${P}`);
  writeFileSync(`/out/c05_view_${vid}.mjs`, src);
  const V = await import(`/out/c05_view_${vid}.mjs`);
  let n = 0, bad = 0, frames = 0;
  const seen = new Map();
  for (const s of list) {
    if (s.error) { console.log(`  ${vid} could not run ${JSON.stringify(s.params)}: ${s.error}`); continue; }
    if (s.refused) { console.log(`  ${vid} refused ${JSON.stringify(s.params)}: ${s.refused.slice(0, 120)}`); continue; }
    n++;
    const rheo = s.slots.connection !== undefined && V.LAYOUT_RHEO;
    const L = compose(rheo ? V.LAYOUT_RHEO : V.LAYOUT, s.slots);
    const probs = nodesOf(L, s.netlist).problems.map((p) => `nodes: ${p.text}`);
    for (const f of s.frames) {
      frames++;
      const w = wireCurrents(L, f.i, { switches: f.switches });
      probs.push(...w.problems.map((p) => `t ${f.t}: ${p.text}`));
      if (w.missing.length) probs.push(`t ${f.t}: currents missing for ${w.missing.join(", ")}`);
    }
    if (probs.length) {
      bad++;
      const key = JSON.stringify(s.slots);
      if (!seen.has(key)) { seen.set(key, 1); console.log(`  ${vid} ${JSON.stringify(s.params)} slots ${key}:\n    ${[...new Set(probs)].slice(0, 6).join("\n    ")}`); }
    }
  }
  console.log(`${vid}: ${n} set-ups drawn, ${frames} frames checked, ${bad} with a problem`);
}
