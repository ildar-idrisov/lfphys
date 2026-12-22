# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-AB4b-RP: what the processing moved in the step's own results.

``--dump FILE``: with an ``lfphys`` on PYTHONPATH (the E-RP snapshot before the processing, or after it), compute the
set-ups of the step's tests and of the review's findings — ``image_screens`` of the concave mirror (a point, with and
without the screen's shadow; a uniform picture), a lens as a scene on a 40 mm and a 120 mm window, the lens with a
45-degree fold mirror, the off-axis mirror's strip, the back-silvered plate's ghosts, a right-angle prism used as a
mirror; ``trace_scene``'s ledgers of a gold back-silvered plate, the back-silvered silver plate, the flask and two
facing gold mirrors — and save every array.
``--compare A B``: per array, equal bit for bit or the largest difference (absolute and relative to the array's
largest value).

Usage (Docker):  python what_moved.py --dump /notes/before.npz | --compare A B [--out FILE]
"""
import argparse
import json
import math

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--dump", default="", help="compute and save the arrays here (.npz)")
ap.add_argument("--compare", nargs=2, default=None, help="compare two dumps")
ap.add_argument("--out", default="", help="write the comparison as JSON here too")
args = ap.parse_args()

import numpy as np  # noqa: E402

if args.compare:
    a, b = np.load(args.compare[0]), np.load(args.compare[1])
    res = {}
    for k in sorted(set(a.files) | set(b.files)):
        if k not in a.files or k not in b.files:
            res[k] = "only in one dump"
        elif a[k].shape != b[k].shape:
            res[k] = f"shape {a[k].shape} -> {b[k].shape}"
        elif np.array_equal(a[k], b[k], equal_nan=True):
            res[k] = "identical"
        else:
            d = float(np.nanmax(np.abs(a[k] - b[k])))
            s = float(np.nanmax(np.abs(a[k]))) or 1.0
            res[k] = f"max |diff| {d:.4g} ({d / s:.3g} of max {s:.4g}); before {np.nansum(a[k]):.6g}, after {np.nansum(b[k]):.6g} (sums)"
    for k, v in res.items():
        print(f"{k}: {v}")
    if args.out:
        with open(args.out, "w") as f:
            json.dump(res, f, indent=1)
    raise SystemExit

from lfphys.core import data  # noqa: E402
from lfphys.core.optics import imaging as IM  # noqa: E402
from lfphys.core.optics import rays as R  # noqa: E402

LAM = 550.0
BK7 = R.Material("schott_n_bk7")
out = {}
MIRROR = R.PosedSurface(R.Quadric(-200.0), R.Pose(), R.Circle(25.4), "mirror", name="concave")
BACK = IM.Screens((0.0, 0.0, 0.0), (0.0, 0.0, -1.0), [150.0])


def point(size=0.01, z=-300.0):
    return IM.LambertianPicture(np.ones((1, 1, 1)), [LAM], size, z)


def keep(name, o):
    out[name + ".E"] = o.E
    out[name + ".E_ghost"] = o.E_ghost
    out[name + ".flux_window"] = o.flux_window
    out[name + ".flux_out"] = o.flux_out
    out[name + ".flux_shadow"] = o.info["flux_shadow"]


sc = R.Scene([MIRROR])
keep("mirror_point_noshadow", IM.image_screens(sc, point(), BACK, window=14.0, pixels=8, rays=(48, 96), seed=1,
                                               shadow=None, check_diffraction=False))
keep("mirror_point_shadow", IM.image_screens(sc, point(), BACK, window=14.0, pixels=8, rays=(48, 96), seed=1,
                                             check_diffraction=False))
keep("mirror_uniform", IM.image_screens(sc, IM.LambertianPicture(np.ones((1, 41, 41)), [LAM], 8.2, -300.0), BACK,
                                        window=1.0, pixels=2, rays=(24, 48), seed=5, shadow=None))
lens = R.Lens(-4.0, 100.0, -100.0, 8.0, 25.0, BK7)
S = R.System([lens])
pic9 = IM.LambertianPicture(np.ones((1, 9, 9)), [LAM], 9.0, -300.0)
for w in (40.0, 120.0):
    keep(f"lens_window{int(w)}", IM.image_screens(R.Scene.from_system(S), pic9, IM.Screens((0, 0, 0), (0, 0, 1),
                                                  [120.0, 150.0]), window=w, pixels=60, rays=(16, 32), seed=2,
                                                  split=False, check_diffraction=False))
fold = R.PosedSurface(R.Quadric(), R.Pose((0.0, 0.0, 60.0), (0.0, 1.0, 1.0), (0.0, 1.0, -1.0)), R.Rect(30.0, 45.0),
                      "mirror", reflects="both", name="fold")
keep("lens_fold", IM.image_screens(R.Scene(list(R.Scene.from_system(S).surfaces) + [fold]), pic9,
                                   IM.Screens((0, 0, 60.0), (0, -1, 0), [87.4, 110.0], up=(0, 0, -1)), window=40.0,
                                   pixels=32, rays=(8, 16), seed=3, split=False, check_diffraction=False))
a = math.radians(10.0)
tilted = R.Scene([R.PosedSurface(R.Quadric(-200.0), R.Pose.rotated(rx=10.0), R.Circle(6.0), "mirror")])
keep("offaxis", IM.image_screens(tilted, point(), IM.Screens((0.0, 0.0, 0.0), (0.0, math.sin(2 * a), -math.cos(2 * a)),
                                                            [146.6, 150.0, 153.5]), window=3.0, pixels=60,
                                 rays=(32, 64), seed=4, check_diffraction=False))
out["airy_mirror"] = np.array([IM.airy_radius_scene(sc, LAM, (0.0, 0.0, -300.0))])
out["airy_offaxis"] = np.array([IM.airy_radius_scene(tilted, LAM, (0.0, 0.0, -300.0))])
iris = R.PosedSurface(R.Quadric(), R.Pose((0.0, 0.0, -25.0)), R.Annulus(4.0, 60.0), "stop", name="iris")
bs = R.Scene(R.plate(R.Pose.rotated((0.0, 0.0, 0.0), rx=-45.0), 4.0, 30.0, BK7, back="mirror",
                     coating=R.Coating(R.Material("ag_johnson_christy"))) + [iris])
keep("back_silvered", IM.image_screens(bs, point(0.2, -500.0), IM.Screens((0.0, 0.0, 0.0), (0.0, -1.0, 0.0), [500.0],
                                                                          up=(0.0, 0.0, 1.0)),
                                       window=40.0, pixels=80, rays=(8, 16), seed=6, check_diffraction=False,
                                       floor=1e-9, entrance=((0.0, 0.0, -25.0), 4.0)))
pr = R.Scene(R.prism(R.Pose.rotated((0.0, 0.0, 0.0), rx=-45.0), 90.0, 20.0, 20.0, BK7))
keep("prism_mirror", IM.image_screens(pr, point(0.2, -200.0), IM.Screens((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), [60.0],
                                                                         up=(0.0, 0.0, 1.0)),
                                      window=30.0, pixels=30, rays=(16, 32), seed=7, check_diffraction=False))
rng = np.random.default_rng(2)
m = 400
P = np.column_stack([rng.uniform(-3, 3, m), rng.uniform(-3, 3, m), np.full(m, -60.0)])
D = np.column_stack([rng.normal(0, 0.05, m), rng.normal(0, 0.05, m), np.ones(m)])
KEYS = ("escaped", "escaped_in_medium", "bulk", "mirror", "stopped", "floor", "unsplit", "truncated", "mismatch",
        "balance")
water = R.Constant(float(data.water_index(LAM, 20.0)), name="water")
glass = R.Constant(1.473, name="glass")
flask = R.Scene([R.sphere((0, 0, 0), 41.5, inside=glass, outside=R.AIR), R.sphere((0, 0, 0), 40.0, inside=water,
                                                                                   outside=glass)])
au = R.Coating(R.Material("au_johnson_christy"))
pair = R.Scene([R.PosedSurface(R.Quadric(), R.Pose((0.0, 0.0, 0.0)), R.Circle(10.0), "mirror", coating=au,
                               reflects="plus"),
                R.PosedSurface(R.Quadric(), R.Pose((0.0, 0.0, 10.0)), R.Circle(10.0), "mirror", coating=au,
                               reflects="minus")])
cases = {"gold_plate": (R.Scene(R.plate(R.Pose.rotated(rx=-30.0), 3.0, 20.0, BK7, back="mirror", coating=au)), 500.0,
                        P, D),
         "silver_plate": (R.Scene(R.plate(R.Pose.rotated(rx=-45.0), 4.0, 30.0, BK7, back="mirror",
                                          coating=R.Coating(R.Material("ag_johnson_christy")))), LAM, P, D),
         "flask": (flask, LAM, P, D),
         "gold_pair": (pair, 500.0, np.array([[0.0, 0.0, 5.0]]), np.array([[0.0, 0.0, 1.0]]))}
for name, (scn, lam, P_, D_) in cases.items():
    for fl in (1e-3, 1e-7):
        r = R.trace_scene(scn, lam, P_, D_, floor=fl)
        out[f"ledger_{name}_floor{fl:g}"] = np.array([r.ledger[k] for k in KEYS])
        out[f"segments_{name}_floor{fl:g}"] = np.array([len(r.gen)])
np.savez(args.dump, **out)
print(f"saved {len(out)} arrays to {args.dump}")
