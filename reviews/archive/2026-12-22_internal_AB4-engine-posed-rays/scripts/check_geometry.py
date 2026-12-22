# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review AB4 E-RP: the posed intersections against a brute-force root search of my own, and closed solids for gaps.

(a) Random poses of quadrics (hyperboloid K = -2.5, paraboloid, prolate K = -0.5, sphere, oblate K = 0.8; convex
    and concave), of whole spheres and of cylinders; random rays from outside and from points on the surface (the
    ``departing`` case: the second root on the same surface): the engine's nearest distance against a dense scan of
    F along the ray (in the local frame, my own F) refined by bisection, keeping the roots on the vertex sheet (the
    sheet's sign, by continuity to the vertex) and inside the aperture.
(b) Closed solids (a prism with polished base and ends, a plate with a polished edge): rays started inside the glass
    in random directions, traced with ``split`` down to 1e-12 and 200 events: any light that leaves the scene inside
    the glass (``escaped_in_medium``) went through a gap between faces.
(c) The floor and the mirrors: two facing gold mirrors (a ray bouncing between them): the share booked ``floor`` and
    ``truncated`` and the power of the last segment followed.

Usage (Docker, snapshot at /lf):  python check_geometry.py [--out FILE]
"""
import argparse
import json
import math

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--out", default="", help="write the results as JSON here too")
args = ap.parse_args()

import numpy as np  # noqa: E402

from lfphys.core.optics import rays as R  # noqa: E402

rng = np.random.default_rng(7)
res = {}


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def brute(srf, P, D, departing):
    """Nearest valid root ahead by a scan of my own F along the ray (local frame), 20000 steps over 0..L."""
    q, d = srf.pose.to_local(P, D)
    sh = srf.shape
    L = 400.0
    ts = np.linspace(0.0, L, 40001)
    out = np.full(len(P), np.inf)
    for i in range(len(P)):
        X = q[i][None] + ts[:, None] * d[i][None]
        if isinstance(sh, R.Quadric):
            c, k1 = sh.c, 1 + sh.K
            F = c * (X[:, 0] ** 2 + X[:, 1] ** 2 + k1 * X[:, 2] ** 2) - 2 * X[:, 2]
        elif isinstance(sh, R.Sphere):
            F = np.sum(X * X, 1) - sh.radius ** 2
        else:
            F = X[:, 0] ** 2 + X[:, 1] ** 2 - sh.radius ** 2
        sgn = np.sign(F)
        idx = np.flatnonzero(sgn[:-1] * sgn[1:] < 0)
        roots = []
        for k in idx:
            a, b = ts[k], ts[k + 1]
            fa = None
            for _ in range(200):
                m = 0.5 * (a + b)
                Xm = q[i] + m * d[i]
                if isinstance(sh, R.Quadric):
                    fm = c * (Xm[0] ** 2 + Xm[1] ** 2 + k1 * Xm[2] ** 2) - 2 * Xm[2]
                    Xa = q[i] + a * d[i]
                    fa = c * (Xa[0] ** 2 + Xa[1] ** 2 + k1 * Xa[2] ** 2) - 2 * Xa[2]
                elif isinstance(sh, R.Sphere):
                    fm = Xm @ Xm - sh.radius ** 2
                    Xa = q[i] + a * d[i]
                    fa = Xa @ Xa - sh.radius ** 2
                else:
                    fm = Xm[0] ** 2 + Xm[1] ** 2 - sh.radius ** 2
                    Xa = q[i] + a * d[i]
                    fa = Xa[0] ** 2 + Xa[1] ** 2 - sh.radius ** 2
                if np.sign(fm) == np.sign(fa):
                    a = m
                else:
                    b = m
            roots.append(0.5 * (a + b))
        for t in roots:
            if departing[i] and t < 1e-6:
                continue
            X = q[i] + t * d[i]
            ok = True
            if isinstance(sh, R.Quadric):
                if sh.c != 0:  # on the vertex sheet: the sheet's region by continuity (z between the vertex and the
                    # surface's turning plane z = 1 / ((1 + K) c), where the radial coordinate is largest)
                    ok = (1 + sh.K) * sh.c * X[2] <= 1.0
                if srf.aperture is not None:
                    ok = ok and bool(srf.aperture.contains(np.array([X[0]]), np.array([X[1]]))[0])
            elif isinstance(sh, R.Cylinder):
                ok = abs(X[2]) <= sh.half_length
            if ok and t > 1e-9:
                out[i] = min(out[i], t)
                break
    return out


cases = []
for K in (-2.5, -1.0, -0.5, 0.0, 0.8):
    for Rv in (60.0, -60.0):
        semi = 20.0 if K > -1 else 30.0
        cases.append(("quadric K=%g R=%g" % (K, Rv), R.Quadric(Rv, K), R.Circle(semi)))
cases += [("sphere r=25", R.Sphere(25.0), None), ("cylinder r=15 h=10", R.Cylinder(15.0, 10.0), None)]
worst = {}
n_hits = {}
for name, sh, apert in cases:
    worst[name] = 0.0
    n_hits[name] = 0
    for trial in range(3):
        ax = unit(rng.normal(size=3))
        pose = R.Pose(tuple(rng.uniform(-10, 10, 3)), tuple(ax), tuple(rng.normal(size=3)))
        srf = R.PosedSurface(sh, pose, apert, "stop")
        m = 120
        # rays from outside, aimed at points near the surface's vertex region
        tgt = pose.points_to_global(np.column_stack([rng.uniform(-18, 18, m), rng.uniform(-18, 18, m),
                                                     rng.uniform(-8, 8, m)]))
        P = tgt + 150.0 * unit(rng.normal(size=(m, 3)))
        D = unit(tgt - P)
        dep = np.zeros(m, bool)
        t_e = R._hit_distance(srf, P, D, dep)
        t_b = brute(srf, P, D, dep)
        both = np.isfinite(t_e) & np.isfinite(t_b)
        mism = int(np.sum(np.isfinite(t_e) != np.isfinite(t_b)))
        # grazing rays and aperture edges can differ by the scan's resolution: report them apart
        dev = float(np.max(np.abs(t_e[both] - t_b[both]))) if both.any() else 0.0
        worst[name] = max(worst[name], dev)
        n_hits[name] += int(both.sum())
        if mism:
            worst[name + " (hit/miss disagreements)"] = worst.get(name + " (hit/miss disagreements)", 0) + mism
        # departing rays: start on the surface at the found points, random directions
        k = np.flatnonzero(np.isfinite(t_e))
        P2 = P[k] + t_e[k, None] * D[k]
        D2 = unit(rng.normal(size=(len(k), 3)))
        dep2 = np.ones(len(k), bool)
        t2e = R._hit_distance(srf, P2, D2, dep2)
        t2b = brute(srf, P2, D2, dep2)
        both2 = np.isfinite(t2e) & np.isfinite(t2b)
        mism2 = int(np.sum(np.isfinite(t2e) != np.isfinite(t2b)))
        if both2.any():
            worst[name + " departing"] = max(worst.get(name + " departing", 0.0),
                                             float(np.max(np.abs(t2e[both2] - t2b[both2]))))
        if mism2:
            worst[name + " departing (hit/miss disagreements)"] = \
                worst.get(name + " departing (hit/miss disagreements)", 0) + mism2
res["a_max_abs_dt_mm"] = worst
res["a_hits_compared"] = n_hits
for k, v in worst.items():
    print(f"(a) {k}: {v}")

# (b) closed solids -----------------------------------------------------------------------------------------------
BK7 = R.Material("schott_n_bk7")
leaks = {}
for name, surfs, centre in (
        ("prism, all faces polished", R.prism(R.Pose(), 60.0, 30.0, 20.0, BK7, base="refract", ends="refract"),
         (0.0, 0.0, 0.0)),
        ("plate 6 mm, polished edge", R.plate(R.Pose.rotated(rx=20.0), 6.0, 15.0, BK7, edge="refract"),
         tuple(R.Pose.rotated(rx=20.0).points_to_global(np.array([[0.0, 0.0, 3.0]]))[0]))):
    sc = R.Scene(surfs)
    m = 20000
    P = np.asarray(centre)[None] + rng.uniform(-1.0, 1.0, (m, 3))
    D = unit(rng.normal(size=(m, 3)))
    r = R.trace_scene(sc, 550.0, P, D, medium=BK7, floor=1e-12, max_events=200)
    L = r.ledger
    leaks[name] = {k: float(L[k]) for k in ("launched", "escaped", "escaped_in_medium", "floor", "truncated",
                                             "mismatch", "balance")}
    print(f"(b) {name}: {leaks[name]}")
res["b_closed_solids"] = leaks

# (c) facing gold mirrors and the floor -----------------------------------------------------------------------------
AU = R.Coating(R.Material("au_johnson_christy"))
m1 = R.PosedSurface(R.Quadric(), R.Pose((0, 0, 0.0)), R.Rect(1000.0, 1000.0), "mirror", coating=AU, reflects="plus")
m2 = R.PosedSurface(R.Quadric(), R.Pose((0, 0, 10.0)), R.Rect(1000.0, 1000.0), "mirror", coating=AU,
                    reflects="minus")
sc = R.Scene([m1, m2])
d = unit(np.array([[0.0, 0.05, 1.0]]))
out = {}
for floor in (1e-6, 1e-3):
    r = R.trace_scene(sc, 500.0, [[0.0, 0.0, 5.0]], d, floor=floor, max_events=64)
    L = r.ledger
    out[str(floor)] = {"segments": int(len(r.gen)), "last_power": float(r.power0[-1]), "floor": float(L["floor"]),
                       "truncated": float(L["truncated"]), "balance": float(L["balance"])}
    print(f"(c) facing gold mirrors at 500 nm, floor {floor}: {out[str(floor)]}")
res["c_mirror_floor"] = out
if args.out:
    with open(args.out, "w") as f:
        json.dump(res, f, indent=1)
