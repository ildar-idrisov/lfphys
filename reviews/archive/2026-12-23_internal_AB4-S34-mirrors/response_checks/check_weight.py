# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Processing of review AB4-S34, F-4: the single points' weight (``bench._toward_mirror``) summed over the mirror's clear
disc against the projected solid angle π sin²β of the mirror's rim seen from an axial picture point (tan β = a / (d +
sag(a))), for the exact weight (with the surface's slope) and for W34's (the slope term left out, |D·e_z|); and the
sharpest places of the README (the concave sphere turned by 10°, the picture at 300 mm, the screens' seed 1) by both
weights. Run from ``visualizations`` with the repository's PYTHONPATH."""
import argparse
import math

import numpy as np

from lfphys.core.optics import imaging as IM
from s34_mirrors.engine import bench as B
from s34_mirrors.engine import kit as K


def old_weight(bench, O, ux, uy):
    """W34's weight: cos θ_o |D·e_z| / r² (the patch's solid angle without the slope term)."""
    pose = bench["pose"]
    shape = bench["scene"].surfaces[0].shape
    Q = pose.points_to_global(np.stack([ux, uy, shape.sag(np.hypot(ux, uy))], axis=-1))
    d = Q - O
    L = np.linalg.norm(d, axis=1)
    D = d / L[:, None]
    return D, np.maximum(D[:, 2], 0.0) * np.abs(D @ pose.matrix[:, 2]) / (L * L)


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    a = K.SEMI
    ux, uy = IM.disc_cells(400, 800, np.random.default_rng(0), jitter=False)
    ux, uy = a * ux[0], a * uy[0]
    for mirror in ("concave", "parabolic", "convex"):
        for d in (150.0, 300.0, 3000.0):
            b = B.build({"mirror": mirror, "d_mm": d, "tilt": 0.0})
            O = np.repeat(np.array([[0.0, 0.0, -d]]), ux.size, 0)
            ref = math.pi * math.sin(math.atan2(a, d + float(b["scene"].surfaces[0].shape.sag(a)))) ** 2
            new = float(B._toward_mirror(b, O, ux, uy)[1].sum()) * math.pi * a * a / ux.size
            old = float(old_weight(b, O, ux, uy)[1].sum()) * math.pi * a * a / ux.size
            print(f"{mirror:9s} d {d:6.0f}: π sin²β {ref:.8f}; exact weight {new / ref - 1:+.2e}; W34's {old / ref - 1:+.2e}")
    b = B.build({"mirror": "concave", "d_mm": 300.0, "tilt": 10.0})
    n = B.near_pole_image(b)
    new = B.smallest_blur(b, n, seed=1)
    saved = B._toward_mirror
    B._toward_mirror = old_weight
    try:
        old = B.smallest_blur(b, n, seed=1)
    finally:
        B._toward_mirror = saved
    for k in ("s_best", "s_by", "s_bx"):
        print(f"concave 300 mm, 10°, seed 1: {k} exact {new[k]:.2f} mm, W34's weight {old[k]:.2f} mm")


if __name__ == "__main__":
    main()
