# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review AB4 E-RP: two small edge cases (nits N-3, N-4).

(a) A pose's default ``up`` for an axis turned in the y-z plane by 64.0 and 64.2 degrees from -z (|a_y| crosses 0.9):
    the local x and y axes before and after the switch to the global x.
(b) ``Coating.r`` of aluminium at sin^2 i = 1 (exactly grazing) and just below.

Usage (Docker, snapshot at /lf):  python check_misc.py [--out FILE]
"""
import argparse
import json
import math

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--out", default="", help="write the results as JSON here too")
args = ap.parse_args()

import numpy as np  # noqa: E402

from lfphys.core.optics import rays as R  # noqa: E402

res = {}
for th in (64.0, 64.2):
    t = math.radians(th)
    p = R.Pose((0, 0, 0), (0, math.sin(t), -math.cos(t)))
    res[f"pose {th} deg"] = {"local x": p.matrix[:, 0].round(3).tolist(), "local y": p.matrix[:, 1].round(3).tolist()}
    print(f"(a) axis {th} deg from -z in the y-z plane: local x {p.matrix[:, 0].round(3)}, local y "
          f"{p.matrix[:, 1].round(3)}")
rs, rp = R.Coating(R.Material("al_rakic")).r(1.0, np.array([1.0, 0.999999]), 550.0)
res["coating at sin2 = 1, 0.999999"] = {"r_s": [str(v) for v in rs], "r_p": [str(v) for v in rp]}
print(f"(b) aluminium, sin^2 i = 1 and 0.999999: r_s {rs}, r_p {rp}")
if args.out:
    with open(args.out, "w") as f:
        json.dump(res, f, indent=1)
