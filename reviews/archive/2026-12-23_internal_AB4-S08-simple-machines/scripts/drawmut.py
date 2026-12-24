# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""R-W08: apply (or revert) one drawing mutant in the copy rw08/mutd (host-side text edit, no code run)."""
import argparse, pathlib
ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("i", type=int); ap.add_argument("--revert", action="store_true")
a = ap.parse_args()
import os
B = pathlib.Path(os.environ["RW08"]) / "mutd/visualizations/s08_simple_machines"
M = [
 ("engine/worlds.py", 'bodies = {"D": {"F": _r(self.ind, 8), "d": hand}}', 'bodies = {"D": {"F": _r(self.pl["F"], 8), "d": hand}}'),
 ("engine/worlds.py", '"D": {"F": _r(s["ind"], 8),', '"D": {"F": _r(s["hi"], 8),'),
 ("engine/worlds.py", '"bodies": {"B": {"s": _r(kit.S0 + x, 8)', '"bodies": {"B": {"s": _r(x, 8)'),
 ("web/view.js", 'wl: [-r, 3.4], hand: [r, 7.0]', 'wl: [-r, 3.4], hand: [r + 0.3, 7.0]'),
 ("web/view.js", 'tr.t[k] <= tNow + 1e-9', 'tr.t[k] <= tNow + 1e9'),
 ("web/view.js", 'kLoad = hole(xp + B.arm)', 'kLoad = hole(B.arm)'),
 ("web/view.js", 'const o = 2 * r;', 'const o = 2.2 * r;'),
 ("web/view.js", '{ id: "W", kind: "masses", hang: { part: "Lv", anchor: `h${kLoad}` }, n: B.n_weights,', '{ id: "W", kind: "masses", hang: { part: "Lv", anchor: `h${kLoad}` }, n: B.n_weights + 1,'),
]
f, x, y = M[a.i]
p = B / f
t = p.read_text()
if a.revert:
    assert t.count(y) == 1; p.write_text(t.replace(y, x))
else:
    assert t.count(x) == 1, (a.i, t.count(x)); p.write_text(t.replace(x, y))
print(a.i, f, "reverted" if a.revert else "applied")
