# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review AB4 E-RP: the design's closed forms recomputed by my own code (no engine tracer), then the engine's trace.

(a) Coddington's foci of a concave sphere R = 200 mm turned by a (parallel beam, stop at the mirror): my own two-ray
    reflection off an explicit sphere (centre and radius, no quadric code) against f cos a, f / cos a and the design's
    printed digits; the object at 300 mm (the image test's 6.89 mm astigmatic difference) by Coddington's equations.
(b) The back-silvered N-BK7 plate (4 mm, 45 degrees, 550 nm): the front 5.284 %, the silver 87.621 %, the ghost
    4.195 %, the 2.977 mm gap, from my own complex Fresnel formulas (n + i kappa, exp(-i w t)) with the engine's
    material data only; and the engine's trace.
(c) The 60-degree prisms: the minimum deviation 2 asin(n sin 30) - 60 at d and the h - r spread at d's minimum (my
    own 2-D Snell), against the design table, and the engine's trace at the symmetric passage.
(d) A plate's lateral shift t sin(i - r) / cos r at 45 degrees against the engine.
(e) Brewster's angle of N-BK7 at 550 nm by the engine's front-face reflection (R_p = 0, R_s; the degree of
    polarisation at 50 degrees) against the design §3.4; the back-silvered 3 mm plate's gap at 10 degrees (§3.2).

Usage (Docker, snapshot at /lf):  python check_closed_forms.py [--out FILE]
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


# (a) Coddington -------------------------------------------------------------------------------------------------------
def reflect_sphere(P, d, C, rad):
    """My own: the near intersection of the ray with the sphere (C, rad) from outside-in (concave side) and the
    reflected direction."""
    oc = P - C
    b = np.dot(oc, d)
    cc = np.dot(oc, oc) - rad * rad
    t = -b + math.sqrt(b * b - cc)  # the far root: a concave mirror seen from inside its sphere
    X = P + t * d
    n = (X - C) / rad
    return X, d - 2 * np.dot(d, n) * n


def focus_of_pair(a_deg, eps, plane, s_obj=None):
    a = math.radians(a_deg)
    axis = np.array([0.0, -math.sin(a), math.cos(a)])  # the mirror's axis turned by a about x (vertex at 0)
    C = -200.0 * axis  # concave toward -z: centre 200 mm before the vertex along the axis
    rays = []
    for sgn in (-1, 1):
        off = np.array([sgn * eps, 0.0, 0.0]) if plane == "s" else np.array([0.0, sgn * eps, 0.0])
        if s_obj is None:
            P, d = np.array([0.0, 0.0, -50.0]) + off, np.array([0.0, 0.0, 1.0])
        else:
            P = np.array([0.0, 0.0, -s_obj])
            tgt = off  # through points next to the vertex (the stop at the mirror)
            d = (tgt - P) / np.linalg.norm(tgt - P)
        rays.append(reflect_sphere(P, d, C, 200.0))
    (p1, q1), (p2, q2) = rays
    st = np.linalg.lstsq(np.stack([q1, -q2], 1), p2 - p1, rcond=None)[0]
    return float(np.linalg.norm(0.5 * (p1 + st[0] * q1 + p2 + st[1] * q2)))


cod = {}
for a in (5.0, 10.0, 20.0):
    ft, fs = focus_of_pair(a, 1e-4, "t"), focus_of_pair(a, 1e-4, "s")
    cod[a] = {"t": ft, "s": fs, "f cos a": 100 * math.cos(math.radians(a)), "f/cos a": 100 / math.cos(math.radians(a)),
              "printed": (round(ft, 4), round(fs, 4))}
    print(f"(a) a = {a}: my rays t {ft:.6f} s {fs:.6f}; f cos a {100 * math.cos(math.radians(a)):.6f}, f/cos a "
          f"{100 / math.cos(math.radians(a)):.6f}; to 4 digits {round(ft, 4)} / {round(fs, 4)}")
a = math.radians(10.0)
st_ = 1.0 / (2.0 / (200.0 * math.cos(a)) - 1.0 / 300.0)
ss_ = 1.0 / (2.0 * math.cos(a) / 200.0 - 1.0 / 300.0)
mt, ms = focus_of_pair(10.0, 1e-4, "t", 300.0), focus_of_pair(10.0, 1e-4, "s", 300.0)
cod["object 300 mm, 10 deg"] = {"coddington t": st_, "coddington s": ss_, "my rays t": mt, "my rays s": ms,
                                 "difference": ss_ - st_}
print(f"(a) object at 300 mm, 10 deg: Coddington s't {st_:.6f}, s's {ss_:.6f} (difference {ss_ - st_:.4f}); "
      f"my rays {mt:.6f}, {ms:.6f}")
res["a_coddington"] = cod

# (b) back-silvered plate ----------------------------------------------------------------------------------------------
BK7, AG = R.Material("schott_n_bk7"), R.Material("ag_johnson_christy")
lam = 550.0
ng, kg = BK7.n(lam), BK7.kappa(lam)
nag = complex(AG.n(lam), AG.kappa(lam))
i = math.radians(45.0)
t = math.asin(math.sin(i) / ng)


def fres(n1, n2, th1):
    """My own |r_s|^2, |r_p|^2 (n2 may be complex)."""
    s1 = n1 * math.sin(th1)
    c1 = math.cos(th1)
    c2 = np.sqrt(1 - (s1 / n2) ** 2 + 0j)
    rs = (n1 * c1 - n2 * c2) / (n1 * c1 + n2 * c2)
    rp = (n2 * c1 - n1 * c2) / (n2 * c1 + n1 * c2)
    return abs(rs) ** 2, abs(rp) ** 2


tau = math.exp(-4 * math.pi * kg * (2 * 4.0 / math.cos(t)) * 1e6 / lam)
Rf, Ra, Rb = fres(1.0, ng, i), fres(ng, nag, t), fres(ng, 1.0, t)
front = 0.5 * (Rf[0] + Rf[1])
main = 0.5 * sum((1 - Rf[k]) * Ra[k] * tau * (1 - Rb[k]) for k in (0, 1))
ghost = 0.5 * sum((1 - Rf[k]) * Ra[k] * tau * Rb[k] * Ra[k] * tau * (1 - Rb[k]) for k in (0, 1))
gap = 2 * 4.0 * math.tan(t) * math.cos(i)
sc = R.Scene(R.plate(R.Pose.rotated(rx=-45.0), 4.0, 30.0, BK7, back="mirror", coating=R.Coating(AG)))
r = R.trace_scene(sc, lam, [[0.0, 0.0, -20.0]], [[0.0, 0.0, 1.0]], floor=1e-12)
e = np.flatnonzero(r.escaping)
paths = {tuple(s for s, _ in r.path(k)): k for k in e}
eng = [float(r.power0[paths[p]]) for p in ((-1, 0), (-1, 0, 1, 0), (-1, 0, 1, 0, 1, 0))]
eng_gap = abs(r.P0[paths[(-1, 0, 1, 0)], 2] - r.P0[paths[(-1, 0)], 2])
res["b_back_silvered"] = {"mine %": [100 * front, 100 * main, 100 * ghost], "engine %": [100 * v for v in eng],
                          "gap mine": gap, "gap engine": float(eng_gap), "ledger balance": float(r.ledger["balance"])}
print(f"(b) back-silvered: mine {100 * front:.4f} / {100 * main:.4f} / {100 * ghost:.4f} %, engine "
      f"{100 * eng[0]:.4f} / {100 * eng[1]:.4f} / {100 * eng[2]:.4f} %; gap mine {gap:.6f} engine {eng_gap:.6f} mm")

# (c) prisms ------------------------------------------------------------------------------------------------------------
LINES = {"h": 404.66, "d": 587.56, "r": 706.52, "F": 486.13, "C": 656.27}
A = math.radians(60.0)
pr = {}
for mat, ref_dmin, ref_spread in (("sio2_malitson", 33.644, 1.218), ("schott_n_bk7", 38.647, 1.537),
                                  ("schott_n_f2", 48.197, 3.873), ("schott_n_sf11", 66.343, 10.249),
                                  ("schott_n_sf66", 88.070, 11.639)):
    g = R.Material(mat)
    nd = g.n(LINES["d"])
    dmin = math.degrees(2 * math.asin(nd * math.sin(A / 2)) - A)
    i_d = math.asin(nd * math.sin(A / 2))

    def dev(n):
        x = n * math.sin(A - math.asin(math.sin(i_d) / n))
        return None if x >= 1 else math.degrees(i_d + math.asin(x) - A)
    pair = ("h", "r") if mat != "schott_n_sf66" else ("F", "C")
    spread = dev(g.n(LINES[pair[0]])) - dev(g.n(LINES[pair[1]]))
    sc = R.Scene(R.prism(R.Pose(), 60.0, 30.0, 20.0, g))
    f1 = sc.surfaces[0]
    w = f1.pose.matrix[:, 2]
    d = R.rotation((1.0, 0.0, 0.0), -i_d) @ w
    rr = R.trace_scene(sc, LINES["d"], [f1.pose.origin - 50 * d], [d], split=False)
    o = np.flatnonzero(rr.escaping)[0]
    eng = math.degrees(math.atan2(np.linalg.norm(np.cross(d, rr.D[o])), float(np.dot(d, rr.D[o]))))
    pr[mat] = {"dmin mine": dmin, "dmin design": ref_dmin, "dmin engine": eng, "engine - mine (rad)":
               math.radians(eng - dmin), "spread mine": spread, "spread design": ref_spread}
    print(f"(c) {mat}: min deviation mine {dmin:.4f} (design {ref_dmin}), engine - mine "
          f"{math.radians(eng - dmin):.1e} rad; {pair[0]}-{pair[1]} spread {spread:.4f} (design {ref_spread})")
res["c_prisms"] = pr

# (d) plate -----------------------------------------------------------------------------------------------------------
n = BK7.n(550.0)
i = math.radians(45.0)
t = math.asin(math.sin(i) / n)
sc = R.Scene(R.plate(R.Pose.rotated(rx=45.0), 6.0, 25.0, BK7))
r = R.trace_scene(sc, 550.0, [[0.0, 0.0, -40.0]], [[0.0, 0.0, 1.0]], split=False)
o = np.flatnonzero(r.escaping)[0]
res["d_plate"] = {"shift mine": 6.0 * math.sin(i - t) / math.cos(t), "shift engine": float(abs(r.P0[o, 1])),
                  "direction dev": float(np.max(np.abs(r.D[o] - [0, 0, 1])))}
print(f"(d) plate 6 mm at 45 deg: shift mine {res['d_plate']['shift mine']:.12f}, engine "
      f"{res['d_plate']['shift engine']:.12f}")

# (e) Brewster's angle at an N-BK7 plate (design §3.4) and the plate gap at 10 degrees (design §3.2) ---------------------
n = BK7.n(550.0)
iB = math.degrees(math.atan(n))
out = {}
for deg in (iB, 50.0):
    sc = R.Scene(R.plate(R.Pose.rotated(rx=deg), 6.0, 25.0, BK7))
    E = np.array([[[1.0, 0, 0], [1.0, 0, 0]], [[0, 1.0, 0], [0, 1.0, 0]]], complex)  # s (x) and p (y) fields
    r = R.trace_scene(sc, 550.0, [[0.0, 0.0, -40.0]] * 2, [[0.0, 0.0, 1.0]] * 2, fields=E, floor=0.0, max_events=2)
    k = np.flatnonzero((r.born == R.REFLECT) & (r.gen == 1))
    Rs, Rp = float(r.power0[k[0]]), float(r.power0[k[1]])
    out[f"{deg:.3f} deg"] = {"R_s %": 100 * Rs, "R_p %": 100 * Rp, "degree of polarisation": (Rs - Rp) / (Rs + Rp)}
th = math.radians(10.0)
gap10 = 2 * 3.0 * math.tan(math.asin(math.sin(th) / n)) * math.cos(th)
out["Brewster angle (deg)"] = iB
out["back-silvered 3 mm at 10 deg: gap (mm)"] = gap10
res["e_brewster"] = out
print(f"(e) N-BK7 at 550 nm: Brewster {iB:.3f} deg (design 56.634); there R_s {out[f'{iB:.3f} deg']['R_s %']:.2f} % "
      f"(design 15.60), R_p {out[f'{iB:.3f} deg']['R_p %']:.1e} %; at 50 deg the degree of polarisation "
      f"{out['50.000 deg']['degree of polarisation']:.4f} (design 93.8 %); the 3 mm plate's gap at 10 deg {gap10:.3f} mm "
      f"(design 0.68)")
if args.out:
    with open(args.out, "w") as f:
        json.dump(res, f, indent=1, default=str)
