// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// U1: u45's converter drawing (web/view.js, PSFB with its slot «bridge») against the netlist the world computes
// (viz.psfb_netlist, dumped to u1_netlists.json): schematic.js's compose and nodesOf, every bridge; prints the problems.
import { readFileSync, writeFileSync } from "node:fs";
const root = "/lf/visualizations";
const src = readFileSync(`${root}/u45_power_electronics/web/view.js`, "utf8")
  .replace(/^import .*$/gm, "")
  .replace(/^export function[\s\S]*$/m, "");
writeFileSync("/tmp/u45_layout.mjs", `import { compose } from "${root}/player/js/schematic.js";\nconst t = (x) => x;\n` + src);
const { LAYOUTS } = await import("/tmp/u45_layout.mjs");
const { compose, nodesOf } = await import(`${root}/player/js/schematic.js`);
const nl = JSON.parse(readFileSync("/lf/reviews/archive/2026-12-06_internal_EX3-circuits/response_u/u1_netlists.json", "utf8"));
for (const [bridge, key] of [["cfd7_lr", "lr"], ["p7_lr", "lr"], ["cfd7_none", "none"]]) {
  const L = compose(LAYOUTS.psfb, { bridge });
  const r = nodesOf(L, nl[key]);
  console.log(bridge, "problems:", JSON.stringify(r.problems));
}
