# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""PW3 (W3-13): every built point's family length t_end against the geometry's t_end_estimate (the cost guard's base).
Usage: python3 pw3_tend.py --build /build"""
import argparse, gzip, itertools, json
from pathlib import Path
ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("--build", default="/build"); a = ap.parse_args()
from lfviz import protocol, registry
from r03_sorkin_plate_2d import viz as W
viz = registry.load("r03_sorkin_plate_2d")
folder = Path(a.build) / "r03_sorkin_plate_2d"
idx = json.loads((folder / "index.json").read_text())
worst = []
for at in idx["atlases"]:
    man_file = folder / at["file"]; man = json.loads(man_file.read_text())
    sc = [s for s in viz["screens"] if s["id"] == at["id"]][0]
    ctl = [(c["param"], c["values"]) for c in man["controls"]]
    for i, combo in enumerate(itertools.product(*[v for _p, v in ctl])):
        vals = dict(zip([p for p, _ in ctl], combo))
        p, err = viz["schema"].resolve(sc["preset"], {**sc.get("fixed", {}), **registry.expand_values(sc["controls"], vals)})
        geo = W._geometry(p)
        data = gzip.decompress((man_file.parent / man["points"][i][0]).read_bytes())
        t_end = [protocol.peek_meta(m) for _o, m in protocol.iter_stream(data, len(protocol.MAGIC))
                 if protocol.peek_meta(m).get("type") == "r03_point"][0]["leftover"]["t_end"]
        r = t_end / geo.t_end_estimate()
        worst.append((r, at["id"], vals, t_end, geo.t_end_estimate(), p.get("closure")))
worst.sort(key=lambda w: -w[0])
for w in worst:
    print(f"{w[0]:6.3f} {w[1]:8s} {str(w[2]):40s} t_end {w[3]:7.3f} est {w[4]:7.3f} {w[5]}")
