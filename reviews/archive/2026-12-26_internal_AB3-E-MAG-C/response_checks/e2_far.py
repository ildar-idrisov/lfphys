# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""E2 checked: how wrong B is where the far sum takes over, by the bar's shape, its cells and a random state; the code as reviewed,
the reviewer's repair and the processor's (nodes from Bernstein's ellipse, Gauss's rule exact for them)."""
import argparse, math, sys
import numpy as np
from lfphys.core.em import magnetic_field as mf
from lfphys.theories.models import permanent_magnet as pm
argparse.ArgumentParser(description=__doc__).parse_args()
rigid = pm.MagnetMaterial(1.0, 1.0, H_min=-math.inf)


def far(b, n, m, X):
    """the far sum with n nodes a direction and m Gauss nodes a cell, H (A/m) at X (own frame)"""
    t = [np.cos((2 * np.arange(k) + 1) * math.pi / (2 * k)) for k in n]
    node = [0.5 * L * x for L, x in zip(b.size, t)]
    def basis(k, tk, x):
        q = np.arange(1, k); a = np.arccos(np.clip(x, -1, 1))[..., None]
        return (1 + 2 * np.sum(np.cos(q * a)[..., None, :] * np.cos(q * np.arccos(tk)[:, None]), -1)) / k
    L = []
    for k, tk, e, s, mm in zip(n[:2], t, b._edges, b.size, m):
        g, wg = mf._unit(mm); d = np.diff(e)
        L.append(np.einsum("cgk,g,c->ck", basis(k, tk, (e[:-1, None] + d[:, None] * g) / (0.5 * s)), wg, d))
    L.append(basis(n[2], t[2], b._edges[2] / (0.5 * b.size[2])))
    q = np.einsum("ijp,ia,jb,pc->abc", b._sigma(), *L).ravel()
    P = np.stack(np.meshgrid(*node, indexing="ij"), -1).reshape(-1, 3)
    out = np.empty(X.shape)
    for i, x in enumerate(X):
        r = x - P; out[i] = (q / np.linalg.norm(r, axis=1) ** 3) @ r
    return pm._FIELD * out


def near(b, X):
    """the corner sums at any distance: the module's own with the far sum switched off (the size taken for the border made endless)"""
    c, cx, cy = b._weights(); out = np.empty(X.shape)
    for i in range(len(X)):
        q = X[i:i + 1]; u, v, w = pm._offsets(q, b._edges); R = np.sqrt(u * u + v * v + w * w)
        out[i, 2] = pm._along(u, v, w, R).ravel() @ c.ravel()
        for a, (p, r, k, cc) in enumerate(((u, v, 1, cy), (v, u, 0, cx))):
            nr, line = pm._across(p, r, w, R); j = np.searchsorted(b._edges[k], q[0, k], side="right")
            out[i, a] = nr.ravel() @ c.ravel() + (np.sum(line[0, :, 0, :] * cc[:, j]) if k else np.sum(line[0, 0, :, :] * cc[j]))
    return pm._FIELD * out


def rule_old(s): return (6, 8, 16), (5, 5), 0.8 * s[2]
def rule_rev(s): return tuple(int(k) for k in np.maximum(np.ceil(16 * np.sqrt(s / np.max(s))), 6)), (8, 8), 0.8 * np.max(s)
def rule_rev5(s): return rule_rev(s)[0], (5, 5), 0.8 * np.max(s)
def rule_new(s):
    n = tuple(int(math.ceil(16 * math.asinh(1.6) / math.asinh(1.6 * np.max(s) / v) - 1e-9)) for v in s)
    return n, tuple((k + 1) // 2 for k in n[:2]), 0.8 * np.max(s)


rng = np.random.default_rng(8)
shapes = [("school", (6, 15, 60)), ("half", (6, 15, 30)), ("quarter", (6, 15, 15)), ("eighth", (6, 15, 7.5)), ("15 mm way", (6, 60, 15)), ("slab", (19, 50, 10)),
          ("20x20x3", (20, 20, 3)), ("plate", (40, 40, 2)), ("sheet", (100, 100, .1)), ("cube", (10, 10, 10)), ("needle", (1, 1, 100)), ("strip", (100, 1, 2)), ("the review's odd one", (20.37, 51.15, 13.58))]
print(f"{'shape':22s} {'cells':14s} state   as reviewed   reviewer's   the same, 5 Gauss   processor's (nodes)")
for nm, s in shapes:
    s = 1e-3 * np.array(s)
    for cells, state in ((None, "rigid"), (None, "random"), ((1, 1, 1), "rigid"), ((1, 2, 3), "random"), ((2, 5, 2), "random")):
        b = pm.BarMagnet(s, rigid, cells=cells); J = np.ones(b.cells) if state == "rigid" else rng.uniform(0.2, 1.2, b.cells)
        b = b._copy(J=J, H=0 * J)
        out = []
        for rule in (rule_old, rule_rev, rule_rev5, rule_new):
            n, m, border = rule(s)
            d = rng.normal(size=(300, 3)); d[::3] *= [1, 1, .1]; d[1::3] *= [.1, .1, 1]; d /= np.linalg.norm(d, axis=1)[:, None]
            face = d * np.min(0.5 * s / np.abs(d), axis=1)[:, None]           # just beyond the border, where the sum is worst
            X = face * 1.0; k = np.argmax(np.abs(d) / s, axis=1); X[np.arange(len(X)), k] += np.sign(d[np.arange(len(X)), k]) * border * 1.0001
            h, f = near(b, X), far(b, n, m, X)
            out.append(np.max(np.linalg.norm(h - f, axis=1) / np.linalg.norm(h, axis=1)))
        print(f"{nm:22s} {str(cells):14s} {state:7s} " + "  ".join(f"{v:12.1e}" for v in out) + f"   {n}", flush=True)
