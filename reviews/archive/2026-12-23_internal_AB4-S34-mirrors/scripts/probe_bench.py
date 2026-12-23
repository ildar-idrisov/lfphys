# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review AB4-S34: single set-ups of the world's own mirror bench (``s34_mirrors.engine.bench``), no strip traced.

(a) ``smallest_blur`` at 0° where the picture's lightbox stands between the mirror and the real image (d = 150 mm
sphere and paraboloid, d = 200 mm paraboloid, d = 110 mm sphere): the value it returns against my own tracer's
sharpest place without the lightbox (``check_bench.py``), and the scan's last finite position. (b) The screens'
positions of off-grid set-ups inside the Explore controls' spans and the world's memory formula for them, against the
fixed 60 planes that ``StripSimulation.estimate_bytes`` gives the server. Needs PYTHONPATH with ``visualizations``,
``visualizations/server`` and ``lfphys``.
"""
import argparse
import math

import numpy as np

from s34_mirrors.engine import bench as B


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.parse_args()
    print("(a) smallest_blur at 0° behind the lightbox (the picture's plane at z = −d, the lightbox 0.5 mm behind it)")
    own = {("concave", 150.0): 299.464, ("parabolic", 150.0): 304.31, ("parabolic", 200.0): 202.16,
           ("concave", 300.0): 149.864}
    for kind, d in (("concave", 150.0), ("parabolic", 150.0), ("parabolic", 200.0), ("concave", 110.0),
                    ("concave", 300.0)):
        b = B.build({"mirror": kind, "d_mm": d, "tilt": 0.0})
        n = B.near_pole_image(b)
        best = B.smallest_blur(b, n)
        z0 = B.s_min(b)
        zs = np.arange(z0, max(n["s_t"], n["s_s"]) + 60.0 + 1e-9, 0.5)
        sp = B.spots(b, [(0.0, 0.0)], zs, shadow=False)
        fin = np.flatnonzero(np.isfinite(sp["rms"][0]))
        print(f"  {kind:9s} d {d:5.0f}: near-axis image {n['s_t']:.2f}; smallest_blur s_best {best['s_best']}; "
              f"the scan {zs[0]:.1f}…{zs[-1]:.1f} mm, light lands up to {zs[fin[-1]]:.1f} mm; "
              f"own tracer without the lightbox {own.get((kind, d), float('nan'))}")
    print("\n(b) positions of off-grid set-ups (Explore «Concave and convex»: d 60–500 mm, tilt 0–10°)")
    for kind, d, tilt in (("concave", 110.0, 10.0), ("concave", 130.0, 10.0), ("concave", 175.0, 10.0),
                          ("parabolic", 150.0, 10.0)):
        b = B.build({"mirror": kind, "d_mm": d, "tilt": tilt})
        n = B.near_pole_image(b)
        best = B.smallest_blur(b, n)
        pos, left = B.positions(b, n, best)
        print(f"  {kind:9s} d {d:5.0f} tilt {tilt:4.1f}: {len(pos)} positions; memory_estimate(n) "
              f"{B.memory_estimate(len(pos)) / 1e9:.2f} GB; estimate_bytes gives {B.memory_estimate(60) / 1e9:.2f} GB")
    print(f"\n  the server's default live-point budget on a 4 GB container: 0.85 × 1.2 GB = {0.85 * 1.2:.2f} GB; "
          f"a 6 GB one: 0.85 × 1.8 GB = {0.85 * 1.8:.2f} GB")


if __name__ == "__main__":
    main()
