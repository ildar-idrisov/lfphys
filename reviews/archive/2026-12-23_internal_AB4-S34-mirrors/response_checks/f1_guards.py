# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Processing of review AB4-S34, F-1: the two guards of ``bench.smallest_blur`` against a stop (the coarse scan's
smallest spot at its last lit position; the refined smallest spot at the refinement's last lit position). The
processing's mutants P03 and P04 each survive because the other guard catches the review's set-ups. This scans the
straight concave sphere and paraboloid with the picture near 2f (the image near the lightbox: 190–215 mm every 0.25 mm)
and the review's set-ups, and prints where the world's result (both guards) and the refined guard alone differ: a
genuine smallest spot a little in front of the lightbox that the coarse guard declines. Run from ``visualizations``
with the repository's PYTHONPATH."""
import argparse

import numpy as np

from s34_mirrors.engine import bench as B


def refined_only(bench, laws, seed=1):
    """``smallest_blur`` for the RMS spot with the refined guard only (the coarse one left out)."""
    z0 = B.s_min(bench)
    front = [v for v in (laws["s_t"], laws["s_s"]) if v is not None and v > z0 + 8.0]
    if not front:
        return None, "virtual"
    zs = np.arange(z0, max(front) + 60.0 + 1e-9, 0.5)
    v = B.spots(bench, [(0.0, 0.0)], zs, seed=seed, shadow=False)["rms"][0]
    if not np.isfinite(v).any():
        return None, "dark"
    k = int(np.nanargmin(v))
    if k == 0 or k == len(zs) - 1:
        return None, "end"
    fine = np.arange(zs[k] - 1.0, zs[k] + 1.0 + 1e-9, 0.02)
    sf = B.spots(bench, [(0.0, 0.0)], fine, seed=seed, shadow=False)["rms"][0]
    litf = np.flatnonzero(np.isfinite(sf))
    j = int(np.nanargmin(sf))
    if j == litf[-1] and litf[-1] < len(fine) - 1:
        return None, "stopped"
    return float(fine[j]), None


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    differ = 0
    cases = [(m, d) for m in ("concave", "parabolic") for d in np.arange(190.0, 215.01, 0.25)]
    cases += [("concave", 150.0), ("parabolic", 150.0), ("parabolic", 200.0), ("concave", 110.0), ("concave", 300.0)]
    for mirror, d in cases:
        b = B.build({"mirror": mirror, "d_mm": float(d), "tilt": 0.0})
        n = B.near_pole_image(b)
        both = B.smallest_blur(b, n, seed=1)
        one, why = refined_only(b, n)
        same = (both["s_best"] is None and one is None) or (both["s_best"] is not None and one is not None
                                                           and abs(both["s_best"] - one) < 1e-9)
        if not same:
            differ += 1
        if not same or d in (110.0, 150.0, 200.0, 300.0):
            print(f"{mirror:9s} d {d:7.2f}: both guards {both['s_best']} ({both.get('why', 'a value')}); refined guard "
                  f"only {one} ({why or 'a value'}); lightbox plane {d + 0.5:.2f}{'' if same else '  <- differ'}")
    print(f"{differ} of {len(cases)} set-ups differ")


if __name__ == "__main__":
    main()
