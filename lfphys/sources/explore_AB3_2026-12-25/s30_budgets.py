# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S30 design: the atlases' sizes: the JSON of one point of each screen (its curves at the length the view needs, four
digits), raw and gzipped, times the points of section 5, plus a header as measured on S03's and S36's points (3 kB)."""
import argparse
import gzip
import json

import numpy as np

HEAD = 3.0                               # kB a point: title, controls, readouts, the passport's reference


def kb(*curves):
    """raw and gzip kB of curves (lists of floats at 4 digits)."""
    rng = np.random.default_rng(0)
    d = {f"c{i}": [float(f"{v:.4g}") for v in np.cumsum(rng.normal(size=n)) + 1] for i, n in enumerate(curves)}
    s = json.dumps(d, separators=(",", ":")).encode()
    return len(s) / 1024, len(gzip.compress(s, 9)) / 1024


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    rows = (("Force on a wire", 280, [121, 121, 121]), ("Two wires", 56, [2 * 60] * 12),
            ("Coil between the poles", 24, [181] * 8), ("Motor lifts a weight", 30, [300] * 8),
            ("Electron beam", 264, [240] * 3), ("Watch, three recordings", 3, [600] * 24),
            ("Lab 1, own points", 30, [121] * 3), ("Lab 2, own points", 33, [181] * 4), ("Lab 3, own points", 4, [300] * 8),
            ("Lab 4, own points", 92, [240] * 3), ("Lab 5, own points", 39, [121] * 3))
    tot = [0, 0]
    for n, p, c in rows:
        r, z = kb(*c); a, b = p * (r + HEAD) / 1024, p * (z + HEAD / 2.5) / 1024
        tot[0] += a; tot[1] += b
        print(f"{n:26s} {p:4d} points, {r + HEAD:6.1f} kB a point (gz {z + HEAD/2.5:5.1f}), atlas {a:5.2f} MB (gz {b:5.2f})")
    maps = 6 * 61 * 61 * 61 * 3
    print("points in all: %d, the labs' own %d" % (sum(p for _, p, _ in rows), sum(p for n, p, _ in rows if n.startswith("Lab"))))
    print("the field maps (6, a quarter each 61^3 nodes, float32): %.1f MB in the engine's data file, not in the site" % (maps * 4 / 2 ** 20))
    print("world: %.2f MB raw, %.2f MB gzipped" % tuple(tot))
