# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review AB4 E-RP: the centred tracer and ``image_planes`` unchanged, and the trivial poses bit for bit.

``--dump FILE``: with the ``lfphys`` on PYTHONPATH (the base 5005638 or the snapshot), trace three centred systems
(two lenses; a conic doublet with an iris between; a concave mirror) with ``exact`` polarisation and ``image_planes``
of an S36-like set-up (a lens, a picture, three screens, ghosts on), and save every output array.
``--compare A B``: every array of the two dumps bit for bit.
``--posed``: (snapshot only) ``Scene.from_system`` of the iris system, ``split=False``, against ``trace``: points,
directions, optical and group paths bit for bit and the carried fields to round-off (the fields of the leaves).

Usage (Docker):  python check_bitwise.py --dump /notes/base.npz | --compare A B | --posed [--out FILE]
"""
import argparse
import json
import math

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--dump", default="", help="trace and save the arrays here (.npz)")
ap.add_argument("--compare", nargs=2, default=None, help="compare two dumps")
ap.add_argument("--posed", action="store_true", help="the trivial-pose comparison (snapshot)")
ap.add_argument("--out", default="", help="write the results as JSON here too")
args = ap.parse_args()

import numpy as np  # noqa: E402

res = {}
if args.compare:
    a, b = np.load(args.compare[0]), np.load(args.compare[1])
    keys = sorted(set(a.files) | set(b.files))
    diff = [k for k in keys if k not in a.files or k not in b.files or not np.array_equal(a[k], b[k], equal_nan=True)]
    res["arrays"] = len(keys)
    res["different"] = diff
    print(f"compared {len(keys)} arrays: {len(diff)} differ {diff}")
else:
    from lfphys.core.optics import imaging as IM  # noqa: E402
    from lfphys.core.optics import rays as R  # noqa: E402
    BK7, F2, SF11 = R.Material("schott_n_bk7"), R.Material("schott_n_f2"), R.Material("schott_n_sf11")
    SYS = {
        "two lenses": R.System([R.Lens(0.0, 100.0, -100.0, 8.0, 25.0, BK7), R.Lens(30.0, 60.0, math.inf, 5.0, 20.0, F2)]),
        "conic doublet with an iris": R.System([R.Lens(0.0, 51.68, -80.0, 9.0, 18.0, SF11, K1=-0.6),
                                                R.Surface(12.0, math.inf, 8.0, stop=True, name="iris"),
                                                R.Lens(15.0, -60.0, math.inf, 4.0, 18.0, BK7, K1=0.4)]),
        "concave mirror": R.System([R.Surface(0.0, -200.0, 25.4, mirror=True)]),
    }
    rng = np.random.default_rng(9)
    m = 4000
    P = np.column_stack([rng.uniform(-3, 3, m), rng.uniform(-3, 3, m), np.full(m, -100.0)])
    tg = np.column_stack([rng.uniform(-12, 12, m), rng.uniform(-12, 12, m), np.zeros(m)])
    D = tg - P
    D /= np.linalg.norm(D, axis=1)[:, None]
    if args.dump:
        out = {}
        for name, S in SYS.items():
            r = R.trace(S, 550.0, P, D)
            for k in ("P", "D", "alive", "fate", "T", "Ts", "Tp", "tau", "opl", "gpl", "fields"):
                out[f"{name}/{k}"] = np.asarray(getattr(r, k))
        lens = R.Lens(-4.0, 100.0, -100.0, 8.0, 25.0, BK7)
        u = (np.arange(12) + 0.5) / 12 * 20 - 10
        X, Y = np.meshgrid(u, -u)
        pic = IM.LambertianPicture(((X < 2) & (Y > -3)).astype(float)[None] * np.ones((3, 1, 1)), [480.0, 550.0, 640.0],
                                   20.0, -300.0)
        ip = IM.image_planes(R.System([lens]), pic, [120.0, 147.4, 180.0], window=30.0, pixels=24, rays=(8, 16), seed=4,
                             ghosts=True, arrival=True)
        for k in ("E", "half_diff", "E_ghost", "flux_launched", "flux_out", "flux_ghost", "flux_window", "arrival"):
            out[f"image_planes/{k}"] = np.asarray(getattr(ip, k))
        np.savez(args.dump, **out)
        print(f"dumped {len(out)} arrays to {args.dump}")
    if args.posed:
        S = SYS["conic doublet with an iris"]
        c = R.trace(S, 550.0, P, D)
        s = R.trace_scene(R.Scene.from_system(S), 550.0, P, D, split=False, keep_fields=True)
        leaf = np.flatnonzero(s.escaping)
        o = s.origin[leaf]
        k = c.alive[o]
        leaf, o = leaf[k], o[k]
        stopped_c = int(np.sum(c.fate == R.FATES.index("vignetted"))) if "vignetted" in R.FATES else None
        res["posed"] = {"leaves compared": int(len(o)), "centred alive": int(c.alive.sum()),
                        "P equal": bool(np.array_equal(s.P0[leaf], c.P[o])),
                        "D equal": bool(np.array_equal(s.D[leaf], c.D[o])),
                        "opl equal": bool(np.array_equal(s.opl0[leaf], c.opl[o])),
                        "gpl equal": bool(np.array_equal(s.gpl0[leaf], c.gpl[o])),
                        "P max |dev| (mm)": float(np.max(np.abs(s.P0[leaf] - c.P[o]))),
                        "D max |dev|": float(np.max(np.abs(s.D[leaf] - c.D[o]))),
                        "opl max |dev| (mm)": float(np.max(np.abs(s.opl0[leaf] - c.opl[o]))),
                        "fields max |dev|": float(np.max(np.abs(s.fields0[leaf] - c.fields[o]))),
                        "power max |dev|": float(np.max(np.abs(s.power0[leaf] - c.w[o]))),
                        "stopped by the iris (posed)": float(s.ledger["stopped"]), "centred vignetted": stopped_c}
        print("posed vs centred (iris system):", res["posed"])
if args.out:
    with open(args.out, "w") as f:
        json.dump(res, f, indent=1)
