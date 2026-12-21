# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to R-AB4a N-1 (S04): the size of the cut ball's spin, which the world leaves out (the review's magnus_cut.py, run on every set-up of «Cut the thread»: both radii, the four marks, both balls; the landing's total displacement added). It once read «it does not change
its flight's plane».

At the cut the ball turns with the thread: its angular velocity is the pendulum's w (perpendicular to the thread; its
vertical part phi' sin^2 theta, its horizontal part phi' sin theta cos theta). After the cut no torque acts on it but
the air's (small), so it keeps w; the Magnus force ~ w x v then has a horizontal part across the velocity (from w's
vertical part) and a vertical part (from w's horizontal part). Here the world's own cut state (``bench.Cut``) is flown
again by ``core.mechanics.fly`` with the engine's ``theories.models.magnus.Magnus`` (Zhou, Zhang & Xu's lift, the
spin held constant) added to the same drag, buoyancy and added mass: the landing's distance from the vertical plane of
the velocity at the cut, and its shift along the flight, against the world's flight without the spin.

Usage (Docker, snapshot at /lf):  python magnus_cut.py [--out FILE]
"""
import argparse
import json
import math

import numpy as np

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--out", default="", help="write the results as JSON here too")
args = ap.parse_args()

from lfphys.core.mechanics import fly  # noqa: E402
from lfphys.theories.models.magnus import Magnus  # noqa: E402
from s04_circular_motion.engine import bench as B  # noqa: E402

out = []
for kind, r0, mark in [(k, r, m) for k in ("steel", "wood") for r in (0.1, 0.2) for m in (0, 90, 180, 270)]:
    sp = B.Spiral(kind, 0.5, r0, first_s=1.3 * B.pendulum(kind, 0.5, drag=False).conical_period(
        math.degrees(math.asin(r0 / 0.5))))
    c = B.Cut(sp, mark)
    st = sp.state(c.t_cut)
    w = np.asarray(st["w"], float)
    mag = Magnus(c.body.diameter, w, B.air_props())
    fl = fly(c.body, c.r_cut, c.v_cut, forces=[c.drag, mag], ground=c.ground, medium=c.medium, g=B.G, rtol=1e-12)
    land = np.asarray(fl.landing["r"], float)
    vh = c.v_cut[[0, 1]] / np.linalg.norm(c.v_cut[[0, 1]])
    d = land[[0, 1]] - c.r_cut[[0, 1]]
    d0 = c.r_land[[0, 1]] - c.r_cut[[0, 1]]
    off = float(d[0] * vh[1] - d[1] * vh[0])
    along = float(d @ vh - d0 @ vh)
    S = 0.5 * c.body.diameter * float(np.linalg.norm(w)) / float(np.linalg.norm(c.v_cut))
    out.append({"ball": kind, "r0": r0, "mark": mark, "spin_rad_s": float(np.linalg.norm(w)),
                "spin_vertical_rad_s": float(w[2]), "S": S, "landing_off_plane_m": off,
                "landing_shift_along_m": along, "flown_m": float(np.linalg.norm(d0)),
                "angle_change_deg": math.degrees(math.atan2(off, float(np.linalg.norm(d0)))),
                "landing_moved_m": math.hypot(off, along)})
print("max landing moved (m):", max(o["landing_moved_m"] for o in out), "max off plane (m):", max(abs(o["landing_off_plane_m"]) for o in out))
for o in out:
    print(json.dumps(o))
if args.out:
    with open(args.out, "w") as fh:
        json.dump(out, fh, indent=1)
