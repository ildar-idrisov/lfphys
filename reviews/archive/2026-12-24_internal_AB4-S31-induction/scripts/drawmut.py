# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""R-W31's drawing mutants of S31's web/view.js: makes a copy of s31_screens.mjs whose browser context serves a mutated view.js
(page.route), so the server's code key does not change. usage: drawmut.py --view view.js --test s31_screens.mjs --out DIR | --list"""
import argparse, json
from pathlib import Path
M = [
 ('north: (B.pole === "N") !== vertical ? 1 : -1', 'north: (B.pole === "N") === vertical ? 1 : -1', "coil bench: the magnet's poles drawn swapped"),
 ('angle: B.ring === "cut" ? 180 : 0', 'angle: 0', "rings: the closed ring drawn at the magnet when the cut one is chosen"),
 ('if (meter === "AM") parts.push({ id: "AM", kind: "ammeter", from: "qb", to: "qa"', 'if (meter === "AM") parts.push({ id: "AM", kind: "ammeter", from: "qa", to: "qb"', "coil bench: the mA meter's leads swapped"),
 ('parts.push(ground === "t2" ?', 'parts.push(false ?', "the ground clip drawn on terminal 1 always"),
 ('sense: 1, label', 'sense: -1, label', "the coil's winding sense reversed"),
 ('diameter_m: B.magnet.d, north: 1,\n                   label: "M", spin: true', 'diameter_m: B.magnet.d, north: -1,\n                   label: "M", spin: true', "generator: poles swapped"),
 ('{ copper: "copper", aluminium: "aluminium"', '{ copper: "aluminium", aluminium: "copper"', "pipe: materials swapped"),
 ('kind: "magnet", at: "r0", axis: 90', 'kind: "magnet", at: "r0", axis: 270', "rings: the magnet comes from the other side"),
 ('B.centre * sm, 0]', '(B.centre + 0.03) * sm, 0]', "generator: the magnet drawn 3 cm further"),
 ('axis, length_m: B.length, bore_m: B.bore', 'axis, length_m: B.casing, bore_m: B.bore', "coil drawn as long as its casing"),
 ('length_m: B.l, diameter_m: B.d, north: 1', 'length_m: B.d, diameter_m: B.l > 0.0129 ? 0.0119 : B.l, north: 1', "pipe: the magnet's length and diameter swapped"),
 ('coilPart("L", B, vertical ? 90 : 0)', 'coilPart("L", B, vertical ? 270 : 0)', "drop: the upright coil's axis upside down (the magnet drawn rising)"),
 ('Math.round(r[k] / dt) * dt', 'Math.round(r[k] / dt) * dt * 1.25', "the scope's time stretched"),
 ('scope.push(r, 2)', 'scope.push(r.map((x, k) => k % 2 ? -x : x), 2)', "the scope's trace inverted"),
 ('`${fmt(Number(m[1]), `.${(m[2] || "").length}f`)}', '`${fmt(10 * Number(m[1]), `.${(m[2] || "").length}f`)}', "the meter's reading x10"),
 ('label: tb.name }', 'label: B.tubes[0].name }', "pipe: every tube labelled as the first"),
]
ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("--view", required=True); ap.add_argument("--test"); ap.add_argument("--out"); ap.add_argument("--list", action="store_true"); a = ap.parse_args()
v = Path(a.view).read_text(encoding="utf-8")
for k, (o, n, w) in enumerate(M):
    c = v.count(o)
    print(k, w, "" if c == 1 else f"!! {c}")
    if a.out and c == 1:
        t = Path(a.test).read_text(encoding="utf-8")
        h = "  const page = await ctx.newPage();"; assert t.count(h) == 1
        t = t.replace(h, f'  await ctx.route(/s31_induction\\/.*view\\.js/, (r) => {{ globalThis.__hit = 1; r.fulfill({{ contentType: "text/javascript", body: {json.dumps(v.replace(o, n), ensure_ascii=False)} }}); }});\n' + h)
        t = t.replace('console.log(failed ?', 'console.log("mutated view served: " + !!globalThis.__hit); console.log(failed ?')
        (Path(a.out) / f"dm{k}.mjs").write_text(t, encoding="utf-8")
