# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""_common, before (the reviewed file) and after: random pairs of convex magnets against a linear program (cuboids) or 60 000 sampled places, by the depth of
the overlap; pairs that touch; the time."""
import argparse, importlib.util, math, sys, time
import numpy as np
from scipy.optimize import linprog
A = argparse.ArgumentParser(description=__doc__); A.add_argument("--old", default="/w/process/before/magnetic_field.py", help="the reviewed magnetic_field.py (sha256 d68448ca…)"); A = A.parse_args()
from lfphys.core.em import induction as ind, magnetic_field as new
sp = importlib.util.spec_from_file_location("lfphys.core.em.magnetic_field_old", A.old); old = importlib.util.module_from_spec(sp); sys.modules[sp.name] = old; sp.loader.exec_module(old)
rng = np.random.default_rng(12)
def depth(a, b):
    """The largest t for which some x lies t deep in both cuboids (a linear program)."""
    G, h = [], []
    for (H, c, F) in (a, b):
        for k in range(3):
            for s in (1, -1): G.append(np.r_[s * F[k], 1.0]); h.append(H[k] + s * F[k] @ c)
    r = linprog([0, 0, 0, -1], A_ub=np.array(G), b_ub=h, bounds=[(None, None)] * 4); return -r.fun
def pair(mf, b): return mf._common(*(mf._Convex("box", c, F, H) for H, c, F in b))
P = []
while len(P) < 3000:
    b = []
    for q in range(2):
        Q, _ = np.linalg.qr(rng.normal(size=(3, 3))); Q *= np.linalg.det(Q); b.append((.01 * 10 ** rng.uniform(-1, .5, 3), q * rng.normal(size=3) * .01, Q))
    P.append((b, depth(*b)))
# nearly parallel faces with shallow overlaps
while len(P) < 5000:
    H = .01 * 10 ** rng.uniform(-1, .5, 3); K = .01 * 10 ** rng.uniform(-1, .5, 3); e = rng.normal(size=3) * 10 ** rng.uniform(-4, -1); R, _ = np.linalg.qr(np.eye(3) + np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]])); R *= np.sign(np.diag(R)) if np.linalg.det(R * np.sign(np.diag(R))) > 0 else 1
    b = [(H, np.zeros(3), np.eye(3)), (K, np.array([rng.uniform(-1, 1) * H[0], rng.uniform(-1, 1) * H[1], H[2] + K[2] + rng.normal() * 1e-3 * 10 ** rng.uniform(-3, 0)]), R)]
    P.append((b, depth(*b)))
for name, mf in (("before", old), ("after", new)):
    t = time.time(); hit = [pair(mf, b) for b, _ in P]; dt = time.time() - t
    miss = [d / (np.linalg.norm(b[0][0]) + np.linalg.norm(b[1][0])) for (b, d), x in zip(P, hit) if d > 0 and x is None]; false = sum(d < -1e-12 and x is not None for (b, d), x in zip(P, hit))
    print(f"{name}: {sum(d > 0 for _, d in P)} of {len(P)} pairs overlap; missed {len(miss)}, depth over size: {np.sort(miss)[::-1][:5]}; false {false}; {1e3 * dt / len(P):.2f} ms a pair")
