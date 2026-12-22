# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-AB4b-RP: the measured values behind the tolerances of the tests the processing added (S-3 and
the nits): the ideal mirror's field against -E + 2 (N . E) N, the total reflection's field against the boundary-value
solve with the evanescent wave, Fresnel's rhomb's two reflections, the polished edge's Snell law about its axis, the
phase between s and p of one total reflection at 54.6 degrees (Fresnel's 45 degrees). It reuses the tests' set-ups
and helpers (``lfphys/tests/test_rays_posed.py``), measured instead of asserted.

Usage (Docker, the repository at /lf):  python margins.py [--root /lf] [--out FILE]
"""
import argparse
import json
import math
import sys

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--root", default="/lf", help="the repository's root")
ap.add_argument("--out", default="", help="write the results as JSON here too")
args = ap.parse_args()
sys.path.insert(0, f"{args.root}/lfphys/tests")

import numpy as np  # noqa: E402

import test_rays_posed as T  # noqa: E402
from lfphys.core.optics import rays as R  # noqa: E402

res = {}
rng = np.random.default_rng(21)
sph = R.PosedSurface(R.Quadric(-150.0), R.Pose((3.0, -2.0, 0.5), (0.15, 0.1, 1.0)), R.Circle(25.0), "mirror")
par = R.PosedSurface(R.Quadric(-150.0, -1.0), R.Pose((-4.0, 1.0, 0.0), (-0.1, 0.2, 1.0)), R.Circle(25.0), "mirror")
worst = 0.0
for srf in (sph, par):
    P, D = T._skew_bundle(400, 22, z0=-80.0, spread=5.0, reach=15.0)
    r = R.trace_scene(R.Scene([srf]), 550.0, P, D, fields=T._random_fields(D, rng), keep_fields=True)
    kid = np.flatnonzero(r.born == R.MIRROR_REFLECT)
    pa = r.parent[kid]
    X = r.P1[pa]
    M, v = srf.pose.matrix, srf.pose.origin
    if srf.shape.K == 0.0:
        N = X - (v + srf.shape.R * M[:, 2])
    else:
        q = (X - v) @ M
        N = np.stack([q[:, 0] / srf.shape.R, q[:, 1] / srf.shape.R, -np.ones(len(q))], 1) @ M.T
    N /= np.linalg.norm(N, axis=1)[:, None]
    for j in range(2):
        Ei = r.fields0[pa, j]
        worst = max(worst, float(np.max(np.abs(r.fields0[kid, j] - (-Ei + 2 * np.einsum("ij,ij->i", Ei, N)[:, None] * N)))))
res["ideal mirror field max |dev|"] = worst
glass = R.Constant(1.51, name="rhomb glass")
pose = R.Pose((1.0, -2.0, 3.0), (0.3, -0.2, 1.0))
z = pose.matrix[:, 2]
sc = R.Scene([R.PosedSurface(R.Quadric(), pose, R.Circle(80.0), "refract", glass, R.AIR)])
rng = np.random.default_rng(31)
m = 60
inc = rng.uniform(math.radians(42.0), math.radians(85.0), m)
phi = rng.uniform(0.0, 2 * math.pi, m)
e1, e2 = pose.matrix[:, 0], pose.matrix[:, 1]
D = (np.sin(inc) * np.cos(phi))[:, None] * e1 + (np.sin(inc) * np.sin(phi))[:, None] * e2 + np.cos(inc)[:, None] * z
r = R.trace_scene(sc, 550.0, pose.origin + 5.0 * e1 - 20.0 * D, D, medium=glass, fields=T._random_fields(D, rng),
                  keep_fields=True, max_events=2)
worst = 0.0
for k in np.flatnonzero(r.gen == 1):
    for j in range(2):
        worst = max(worst, float(np.max(np.abs(r.fields0[k, j] - T._tir_boundary_solve(r.fields0[r.parent[k], j],
                                                                                         r.D[r.parent[k]], z, 1.51,
                                                                                         1.0)))))
res["total reflection vs boundary-value solve max |dev|"] = worst
# one total reflection at 54.6 deg: the phase of r_p / r_s (Born & Wolf's p sign) and Fresnel's 45 degrees
i = math.radians(54.6)
top = R.PosedSurface(R.Quadric(), R.Pose(), R.Circle(80.0), "refract", glass, R.AIR)
d = np.array([math.sin(i), 0.0, math.cos(i)])
s_, p_ = np.array([0.0, 1.0, 0.0]), np.cross(np.array([0.0, 1.0, 0.0]), d)
r = R.trace_scene(R.Scene([top]), 550.0, [[0.0, 0.0, -5.0]] * 2, [d] * 2, medium=glass,
                  fields=[[s_, s_], [p_, p_]], keep_fields=True, max_events=2)
k = np.flatnonzero(r.gen == 1)
dr = r.D[k[0]]
rs = complex(np.dot(r.fields0[k[0], 0], s_))
rp = complex(np.dot(r.fields0[k[1], 0], np.cross(s_, dr)))
res["one TIR at 54.6 deg, n 1.51: |r_s|, |r_p|"] = [abs(rs), abs(rp)]
dphi = math.degrees(np.angle(rp / rs))
res["arg(r_p / r_s) deg (Born & Wolf p sign, the engine's time convention)"] = dphi
tan_half = math.cos(i) * math.sqrt(math.sin(i) ** 2 - 1 / 1.51 ** 2) / math.sin(i) ** 2
delta = math.degrees(2 * math.atan(tan_half))
res["Fresnel's delta = 2 atan(cos i sqrt(sin^2 i - 1/n^2) / sin^2 i) deg"] = delta
res["| |arg(r_p / r_s)| - delta | deg"] = abs(abs(dphi) - delta)
bot = R.PosedSurface(R.Quadric(), R.Pose((0.0, 0.0, -10.0), (0.0, 0.0, -1.0)), R.Circle(80.0), "refract", glass, R.AIR)
E = ((s_ + p_) / math.sqrt(2.0)).astype(complex)
r = R.trace_scene(R.Scene([top, bot]), 550.0, [[0.0, 0.0, -5.0]], [d], medium=glass, fields=[[E, E]],
                  keep_fields=True, max_events=3)
E2 = r.fields0[np.flatnonzero(r.gen == 2)[0], 0]
res["rhomb: |E.E| / |E|^2 after two reflections (0 = circular)"] = float(abs(np.dot(E2, E2)) / np.vdot(E2, E2).real)
for k_, v_ in res.items():
    print(f"{k_}: {v_}")
if args.out:
    with open(args.out, "w") as f:
        json.dump(res, f, indent=1)
