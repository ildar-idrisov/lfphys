# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review AB4 E-RP: ``image_screens`` beyond its tests.

(a) Light that misses the scene: a lens as a scene (``Scene.from_system``, no mount) against ``image_planes`` (the
    mount opaque) on a window wide enough to see past the lens's rim: the irradiance outside the lens's geometric image
    (r > 30 mm at 150 mm) in both; the scene's comes from the launched rays that missed the lens (only those inside the
    cone to the entrance's bounding sphere are launched, so this light is a sampling artefact, not the direct light of
    the picture: the full direct light is the view factor of the picture, computed here for comparison).
(b) The image's sense on a reflected screen: a point at (x, y) = (+4, +2) mm, 300 mm before the concave mirror
    R = 200 mm; the image lies at (-2, -1) mm (m = -1/2) in global coordinates on the plane z = -150; the screen's
    frame (axis -z, up +y) has x = -global x: the centroid must be at (u, v) = (+2, -1).
(c) The screen's shadow beyond the entrance's cone: a 200 x 200 mm screen at 150 mm from a point (its back to the
    point): ``flux_shadow`` against pi F of that rectangle (the light the screen stops on its back) and against
    pi sin^2 U (the cone to the mirror's bounding sphere).

Usage (Docker, snapshot at /lf):  python check_imaging.py [--out FILE]
"""
import argparse
import json
import math

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--out", default="", help="write the results as JSON here too")
args = ap.parse_args()

import numpy as np  # noqa: E402

from lfphys.core.optics import imaging as IM  # noqa: E402
from lfphys.core.optics import rays as R  # noqa: E402

LAM = 550.0
BK7 = R.Material("schott_n_bk7")
res = {}

# (a) -----------------------------------------------------------------------------------------------------------------
lens = R.Lens(-4.0, 100.0, -100.0, 8.0, 25.0, BK7)
S = R.System([lens])
pic = IM.LambertianPicture(np.ones((1, 9, 9)), [LAM], 9.0, -300.0)
zs = [150.0]
kw = dict(window=120.0, pixels=60, rays=(16, 32), check_diffraction=False)
a = IM.image_planes(S, pic, zs, seed=1, **kw)
b = IM.image_screens(R.Scene.from_system(S), pic, IM.Screens((0, 0, 0), (0, 0, 1), zs), seed=2, split=False, **kw)
X, Y = np.meshgrid(a.x, a.y)
rr = np.hypot(X, Y)
ring = rr > 30.0
area = a.pixel[0] * a.pixel[1]
fa, fb = float(a.E[0, 0][ring].sum() * area), float(b.E[0, 0][ring].sum() * area)
core_b = float(b.E[0, 0][~ring].sum() * area)
prof = {}
for r0 in range(30, 60, 4):
    m = (rr >= r0) & (rr < r0 + 4)
    prof[f"{r0}-{r0 + 4} mm"] = (float(a.E[0, 0][m].mean()), float(b.E[0, 0][m].mean()))
# the picture's full direct light on the window outside r = 30 mm (no lens): sum over its pixels of pi F
dA = 1.0
full = 0.0
for xp in (np.arange(9) - 4.0):
    for yp in (np.arange(9) - 4.0):
        full += dA * math.pi * IM.view_factor_rect(xp, yp, -60.0, 60.0, -60.0, 60.0, 450.0)
res["a_missed_light"] = {"image_planes flux r>30": fa, "image_screens flux r>30": fb, "image_screens flux r<30": core_b,
                         "share of the image": fb / core_b, "profile (planes, screens) mean E": prof,
                         "picture's full direct light on the whole window (no lens), for scale": full}
print(f"(a) flux outside r = 30 mm at 150 mm: image_planes {fa:.4g}, image_screens {fb:.4g} ({100 * fb / core_b:.2f} % "
      f"of the image's {core_b:.4g}); the picture's whole direct light on the 120 mm window would be {full:.4g}")
for k, v in prof.items():
    print(f"    ring {k}: mean E planes {v[0]:.4g}, screens {v[1]:.4g}")

# (b) -----------------------------------------------------------------------------------------------------------------
MIRROR = R.PosedSurface(R.Quadric(-200.0), R.Pose(), R.Circle(10.0), "mirror", name="concave")
BACK = IM.Screens((0.0, 0.0, 0.0), (0.0, 0.0, -1.0), [150.0])
pt = IM.LambertianPicture(np.ones((1, 1, 1)), [LAM], 0.01, -300.0, centre=(4.0, 2.0))
o = IM.image_screens(R.Scene([MIRROR]), pt, BACK, window=(12.0, 12.0), pixels=240, rays=(16, 32), seed=3,
                     shadow=None, check_diffraction=False)
E = o.E[0, 0]
Xs, Ys = np.meshgrid(o.x, o.y)
cu, cv = float((E * Xs).sum() / E.sum()), float((E * Ys).sum() / E.sum())
ox, ex, ey, ax = BACK.frame
res["b_sense"] = {"centroid (u, v)": (cu, cv), "expected (u, v)": (2.0, -1.0), "screen ex": ex.tolist(),
                  "screen ey": ey.tolist()}
print(f"(b) point (+4, +2) at 300 mm: centroid on the reflected screen (u, v) = ({cu:.4f}, {cv:.4f}); expected "
      f"(+2, -1) (ex = {ex.tolist()}, ey = {ey.tolist()})")

# (c) -----------------------------------------------------------------------------------------------------------------
M2 = R.PosedSurface(R.Quadric(-200.0), R.Pose(), R.Circle(25.4), "mirror")
pt = IM.LambertianPicture(np.ones((1, 1, 1)), [LAM], 0.01, -300.0)
try:  # one plane, its shadow covering the whole beam: the refusal ``imaging.window`` (a dark screen is physics)
    IM.image_screens(R.Scene([M2]), pt, BACK, window=14.0, pixels=8, rays=(8, 16), seed=1, shadow=(200.0, 200.0),
                     check_diffraction=False)
    refused = None
except ValueError as exc:
    refused = str(exc)
print(f"(c) one screen at 150 mm whose 200 x 200 mm shadow covers the incoming beam: refused = {refused!r}")
res["c_total_shadow_refused"] = refused
two = IM.Screens((0.0, 0.0, 0.0), (0.0, 0.0, -1.0), [150.0, 400.0])  # a second plane behind the picture keeps a light
c = IM.image_screens(R.Scene([M2]), pt, two, window=14.0, pixels=8, rays=(32, 64), seed=1, shadow=(200.0, 200.0),
                     check_diffraction=False)
dA = 1e-4
F = IM.view_factor_rect(0.0, 0.0, -100.0, 100.0, -100.0, 100.0, 150.0)
C, rho = IM._bounding_sphere(M2)
sin2 = (rho / np.linalg.norm(C - np.array([0, 0, -300.0]))) ** 2
res["c_shadow"] = {"flux_shadow / dA": float(c.info["flux_shadow"][0, 0] / dA), "pi F (200 x 200 at 150 mm)": math.pi * F,
                   "pi sin^2 U of the bounding sphere": math.pi * sin2, "flux_window": float(c.flux_window[0, 0])}
print(f"(c) a 200 x 200 mm screen 150 mm from the point: flux_shadow/dA = {c.info['flux_shadow'][0, 0] / dA:.5f}; "
      f"pi F = {math.pi * F:.5f}; pi sin^2 U (bounding sphere) = {math.pi * sin2:.5f}")
if args.out:
    with open(args.out, "w") as f:
        json.dump(res, f, indent=1, default=str)
