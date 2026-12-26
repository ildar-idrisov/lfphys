# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S35 design prototype: a clad fibre with one bend as a scene of the engine's non-sequential tracer (straight lead,
a bend of ``angle`` degrees and radius ``major``, straight tail): core and cladding walls (cylinders and torus parts),
the two end faces. The brute-force second method for ``s35_guide.py``'s fast guide trace. Run as a script: prints the
scene's surfaces."""
import argparse
import math

import numpy as np

import s35_shapes as S
from lfphys.core.optics import rays as R


def bent_fibre(a, b, major, angle, lead, core, clad, *, ambient=R.AIR, tail=None):
    """The fibre's axis runs along +y from (major, -lead, 0) to (major, 0, 0), then along the circle of radius ``major``
    about the origin (the local z axis is the bend's), then straight. ``a`` the core's radius, ``b`` the cladding's."""
    tail = lead if tail is None else tail
    ph = math.radians(angle)
    out = []
    # straight parts
    for nm, (c, u, L) in {"lead": (np.array([major, -lead / 2, 0.0]), np.array([0.0, 1.0, 0.0]), lead),
                          "tail": (np.array([major * math.cos(ph), major * math.sin(ph), 0.0])
                                   + tail / 2 * np.array([-math.sin(ph), math.cos(ph), 0.0]),
                                   np.array([-math.sin(ph), math.cos(ph), 0.0]), tail)}.items():
        pose = R.Pose(tuple(c), tuple(u), (0.0, 0.0, 1.0))
        out.append(R.PosedSurface(R.Cylinder(a, L / 2), pose, None, "refract", core, clad, name=f"{nm}:core"))
        out.append(R.PosedSurface(R.Cylinder(b, L / 2), pose, None, "refract", clad, ambient, name=f"{nm}:cladding"))
    out.append(R.PosedSurface(S.TorusPart(radius=a, major=major, phi0=0.0, phi1=angle), R.Pose(), None, "refract", core,
                              clad, name="bend:core"))
    out.append(R.PosedSurface(S.TorusPart(radius=b, major=major, phi0=0.0, phi1=angle), R.Pose(), None, "refract", clad,
                              ambient, name="bend:cladding"))
    p0, u0 = np.array([major, -lead, 0.0]), np.array([0.0, 1.0, 0.0])
    u1 = np.array([-math.sin(ph), math.cos(ph), 0.0])
    p1 = np.array([major * math.cos(ph), major * math.sin(ph), 0.0]) + tail * u1
    for nm, p, u in (("in", p0, u0), ("out", p1, u1)):
        pose = R.Pose(tuple(p), tuple(u), (0.0, 0.0, 1.0))
        first = nm == "in"
        out.append(R.PosedSurface(R.Quadric(), pose, R.Circle(a), "refract", ambient if first else core,
                                  core if first else ambient, name=f"{nm}:core"))
        out.append(R.PosedSurface(R.Quadric(), pose, R.Annulus(a, b), "refract", ambient if first else clad,
                                  clad if first else ambient, name=f"{nm}:cladding"))
    return R.Scene(out, ambient)


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    for s in bent_fibre(0.49, 0.5, 25.0, 90.0, 5.0, R.Constant(1.49), R.Constant(1.4036)).surfaces:
        print(s.name, s.shape)
