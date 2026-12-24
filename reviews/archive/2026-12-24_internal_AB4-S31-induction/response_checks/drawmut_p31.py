# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The drawing mutants of S31 after its processing: R-W31's 16 (scripts/drawmut.py; the search strings of the processed view.js
adapted, marked «P-31:», the same mutations) and the processing's own, of web/view.js and of the kinds added to
player/js/schematic.js. Makes a copy of s31_screens.mjs whose browser context serves the mutated file (page.route), so the
server's code key does not change.
usage: drawmut_p31.py --view view.js --schematic schematic.js --test s31_screens.mjs --out DIR | --list; --schematic-to FILE
--make K writes the mutated schematic.js alone (for the player's Node tests)"""
import argparse, json
from pathlib import Path
V, S = "view", "schematic"
M = [
 (V, 'north: (B.pole === "N") !== vertical ? 1 : -1', 'north: (B.pole === "N") === vertical ? 1 : -1', "coil bench: the magnet's poles drawn swapped"),
 (V, 'angle: cut ? 180 : 0', 'angle: 0', "P-31: rings: the closed ring drawn at the magnet when the cut one is chosen"),
 (V, 'kind: "ammeter", from: "qb", to: "qa", label: "87V", value: "mA", side: 1, ...(o.phone', 'kind: "ammeter", from: "qa", to: "qb", label: "87V", value: "mA", side: 1, ...(o.phone', "P-31: coil bench: the mA meter's leads swapped"),
 (V, 'ground === "t2" ?', 'false ?', "P-31: the ground clip drawn on terminal 1 always (both layouts)"),
 (V, 'sense: 1, label', 'sense: -1, label', "the coil's winding sense reversed"),
 (V, 'end_on: true, north: 1', 'end_on: true, north: -1', "P-31: generator: poles swapped"),
 (V, '{ copper: "copper", aluminium: "aluminium"', '{ copper: "aluminium", aluminium: "copper"', "pipe: materials swapped"),
 (V, 'kind: "magnet", at: "r0", axis: 90', 'kind: "magnet", at: "r0", axis: 270', "rings: the magnet comes from the other side"),
 (V, 'B.centre * sm, 0]', '(B.centre + 0.03) * sm, 0]', "generator: the magnet drawn 3 cm further"),
 (V, 'axis, length_m: B.length, bore_m: B.bore', 'axis, length_m: B.casing, bore_m: B.bore', "coil drawn as long as its casing"),
 (V, 'length_m: B.l, diameter_m: B.d, north: 1', 'length_m: B.d, diameter_m: B.l > 0.0129 ? 0.0119 : B.l, north: 1', "pipe: the magnet's length and diameter swapped"),
 (V, 'coilPart("L", B, vertical ? 90 : 0', 'coilPart("L", B, vertical ? 270 : 0', "P-31: drop: the upright coil's axis upside down (the magnet drawn rising)"),
 (V, 'Math.round(r[k] / dt) * dt', 'Math.round(r[k] / dt) * dt * 1.25', "the scope's time stretched"),
 (V, 'scope.push(r, 2)', 'scope.push(r.map((x, k) => k % 2 ? -x : x), 2)', "the scope's trace inverted"),
 (V, '`${fmt(Number(m[1]), `.${(m[2] || "").length}f`)}', '`${fmt(10 * Number(m[1]), `.${(m[2] || "").length}f`)}', "the meter's reading x10"),
 (V, 'label: sizeText(tb.name)', 'label: sizeText(B.tubes[0].name)', "P-31: pipe: every tube labelled as the first"),
 # the processing's own: the view
 (V, 'ends: ["1", "2"]', 'ends: ["2", "1"]', "the coil's terminals' numbers exchanged"),
 (V, '["bottom", "head"]', '["bottom", "tail"]', "both light gates at the tube's top"),
 (V, 'diameter_m: B.magnet.d, end_on: true', 'diameter_m: B.magnet.d', "generator: the magnet in side view again"),
 (V, 'arm_m: B.arm, bar_w_m', 'arm_m: 1.4 * B.arm, bar_w_m', "rings: the bar drawn with a longer arm"),
 (V, 'points: { o: [0, 0], r0: [B.arm * sm, 0]', 'points: { o: [0, 0], r0: [1.4 * B.arm * sm, 0]', "rings: the magnet beside the ring's axis"),
 (V, 'probePart("pb", "pa", -1)];\\n  if', 'probePart("pa", "pb", -1)];\\n  if', "generator: the probe's tip and clip exchanged"),
 (V, 'kind: "resistor", from: "qb2", to: "rc"', 'kind: "resistor", from: "rc", to: "qb2"', "generator: the load's ends exchanged"),
 (V, 't(m[3])}${m[4] || ""}`', 't(m[3])}`', "the meter's reading without its ~"),
 (V, 'vertical ? { edge: [-2.4,', 'vertical ? { edge: [0,', "drop: no room on the left for the speed"),
 (V, '[4.6, 8, 19, 4.4]', '[4.6, 8, 12, 4.4]', "drop on a phone: the probe across the meter's reading"),
 # the processing's own: the kinds in schematic.js (the player's Node tests, then the browser)
 (S, '[[G.north, "pole_dark"], [G.south, "pole_light"]]', '[[G.north, "pole_light"], [G.south, "pole_dark"]]', "end-on magnet: the halves' greys exchanged"),
 (S, 'half = m(p.end_on ? p.diameter_m : p.length_m) / 2', 'half = m(p.length_m) / 2', "end-on magnet: its poles at its length"),
 (S, 'p.ends[k]', 'p.ends[1 - k]', "a coil's terminal texts exchanged"),
 (S, 'pole_on_light"]]) {', 'pole_on_light"]].map(([l, e, c]) => [l === "N" ? "S" : "N", e, c])) {', "every magnet's letters exchanged"),
 (S, 'h2 = Math.max(m(p.span_m) / 2, gateMin)', 'h2 = 0.2 * Math.max(m(p.span_m) / 2, gateMin)', "a light gate inside the tube"),
 (S, 'pose, { gateMin: 0 })', 'pose)', "the gate's least size in px taken for grid units in the extent"),
 (S, 'hostTube: !!host && host.kind === "tube"', 'hostTube: false', "the speed's value on the gates' housing"),
 (S, '(Math.sign(d) || back) * need', '0', "the speed's value on the coil's name"),
 (V, '.s31-scope .scope-clear { position: absolute;', '.s31-scope .scope-clear { position: static;', "on a phone «Clear cursors» under the readouts"),
]
ap = argparse.ArgumentParser(description=__doc__)
for q in ("--view", "--schematic", "--test", "--out", "--schematic-to"): ap.add_argument(q)
ap.add_argument("--make", type=int); ap.add_argument("--list", action="store_true"); a = ap.parse_args()
src = {V: Path(a.view).read_text(encoding="utf-8"), S: Path(a.schematic).read_text(encoding="utf-8")}
ROUTE = {V: r"/s31_induction\/.*view\.js/", S: r"/static\/js\/schematic\.js/"}
for k, (f, o, n, w) in enumerate(M):
    o, n = o.replace("\\n", "\n"), n.replace("\\n", "\n"); c = src[f].count(o); good = c == 1 or (k == 3 and c == 2)
    if a.list: print(k, f, w, "" if good else f"!! found {c}")
    if a.schematic_to and a.make == k: assert f == S and good; Path(a.schematic_to).write_text(src[S].replace(o, n), encoding="utf-8")
    if a.out and good and a.make in (None, k):
        t = Path(a.test).read_text(encoding="utf-8"); h = "  const page = await ctx.newPage();"; assert t.count(h) == 1
        body = {**src, f: src[f].replace(o, n)}   # (both files as in the working copy, one of them mutated)
        hook = "".join(f'  await ctx.route({ROUTE[g]}, (r) => {{ globalThis.__hit_{g} = 1; r.fulfill({{ contentType: "text/javascript", body: {json.dumps(body[g], ensure_ascii=False)} }}); }});\n' for g in (V, S))
        t = t.replace(h, hook + h).replace('console.log(failed ?', f'console.log("mutated {f} served: " + !!globalThis.__hit_{f}); console.log(failed ?')
        (Path(a.out) / f"dm{k}.mjs").write_text(t, encoding="utf-8")
