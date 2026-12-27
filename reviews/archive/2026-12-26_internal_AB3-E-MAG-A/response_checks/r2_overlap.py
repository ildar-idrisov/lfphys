# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""_meet against a reference of the processor's own: 60 000 random places in a magnet (or along a wire), the distances to the winding's section or the
magnet by formulas written here. Counts: overlaps found, missed (with the depth that the sample saw), false alarms (the place returned is not in both)."""
import argparse, math, time
import numpy as np
from lfphys.core.em import induction as ind, magnetic_field as mf
A = argparse.ArgumentParser(description=__doc__); A.add_argument("-n", type=int, default=300); A.add_argument("--seed", type=int, default=1); A.add_argument("--show", action="store_true"); A = A.parse_args()
rng = np.random.default_rng(A.seed)
def depth_magnet(m, X):
    """> 0 inside: the depth below the surface"""
    p = (X - m.centre) @ m._F.T; b = m.body
    if isinstance(b, mf.Cuboid): return np.min(b.half - np.abs(p), axis=1)
    if isinstance(b, ind.Sphere): return b.R - np.linalg.norm(p, axis=1)
    r = np.hypot(p[:, 0], p[:, 1]); d = np.minimum(b.a - r, .5 * b.h - np.abs(p[:, 2]))
    return np.minimum(d, r - b.b) if b.b else d
def offset(c, X):
    p = (X - c.centre) @ c._F.T; w = c.winding; z = p[:, 2] - w.centre
    q = np.abs(p[:, :2]) - w.inner
    if w.shape == "circle": o = np.hypot(p[:, 0], p[:, 1]) - w.inner
    elif w.shape == "square": o = q.max(1)
    else: o = np.where(q.min(1) > 0, np.linalg.norm(q, axis=1), q.max(1))
    return o, z
def inside_sample(m, n=60000):
    b = m.body; u = rng.uniform(-1, 1, (n, 3))
    if isinstance(b, mf.Cuboid): x = u * b.half
    elif isinstance(b, ind.Sphere): u /= np.maximum(np.linalg.norm(u, axis=1), 1)[:, None]; x = b.R * u
    else:
        r = np.sqrt(b.b ** 2 + (b.a ** 2 - b.b ** 2) * rng.random(n)); f = math.pi * u[:, 0]; x = np.stack([r * np.cos(f), r * np.sin(f), .5 * b.h * u[:, 2]], -1)
    return m.centre + x @ m._F
LAST = {}
def body(s, ring):
    k = rng.integers(0, 5) if not ring else 5
    if k == 0: return mf.Cuboid(s * rng.uniform(.2, 1, 3), 1.0), {}
    if k == 1: return ind.Sphere(.5 * s, Br=1.0), {}
    if k == 2: return ind.Cylinder(.5 * s, s * rng.uniform(.1, 2), 1.0), {}
    if k == 3: return ind.Cylinder(.5 * s * rng.uniform(.1, 1), s, 1.0), {}
    if k == 4: return ind.DiametricCylinder(.5 * s, s, 1.0), None
    a = .5 * s; return ind.Cylinder(a, s * rng.uniform(.1, 1.5), 1.0, a * rng.uniform(.2, .9)), {}
def magnet(s, c, ring):
    b, kw = body(s, ring); ax = rng.normal(size=3)
    if kw is None: kw = dict(body_axis=np.cross(ax, rng.normal(size=3)))
    return mf.Magnet(b, c, ax, **kw)
def report(name, f):
    found = missed = false = clear = 0; worst = 0.0; t = 0.0
    for _ in range(A.n):
        hit, ref, depth, ok, dt = f(); t += dt
        if hit is None:
            missed += ref; clear += not ref; worst = max(worst, depth if ref else 0)
            if ref and A.show: print("   missed", depth, LAST["m"].as_dict(), LAST["c"].as_dict())
        else: found += 1; false += not ok
    print(f"{name:44s} overlaps found {found}, missed {missed} (deepest {worst:.1e} of the size), clear {clear}, false {false}; {1e3 * t / A.n:.1f} ms each", flush=True)
def winding(kind):
    sh = ("circle", "square", "wound")[rng.integers(0, 3)]; R = .03
    t, h = {"thick": (R * rng.uniform(.05, .5), R * rng.uniform(.05, 3)), "layer": (0.0, R * rng.uniform(.1, 4)), "flat": (R * rng.uniform(.1, 1), 0.0)}[kind]
    return mf.Coil(ind.Winding(sh, R, t, h, 10, rng.uniform(-.02, .02)), 1.0, rng.normal(size=3) * .01, rng.normal(size=3), side=rng.normal(size=3))
def coil_case(kind, ring):
    def f():
        c = winding(kind); w = c.winding; s = .03 * 10 ** rng.uniform(-1.2, .5)
        U = rng.normal(size=3); U /= np.linalg.norm(U); q = np.array([(w.inner + rng.uniform(-.8, 1.2) * (s + w.thickness)) * U[0], (w.inner + rng.uniform(-.8, 1.2) * (s + w.thickness)) * U[1], w.centre + rng.uniform(-.7, .7) * (w.length + s)])
        m = magnet(s, c.centre + q @ c._F, ring); LAST.update(m=m, c=c)
        t = time.perf_counter(); x = mf._meet(m, c) if rng.random() < .5 else mf._meet(c, m); dt = time.perf_counter() - t
        X = inside_sample(m); o, z = offset(c, X); d = depth_magnet(m, X); H = .5 * w.length
        if kind == "thick": g = np.minimum(np.minimum(np.minimum(o, w.thickness - o), H - np.abs(z)), d); depth = g.max() / s; ref = depth > 0
        elif kind == "layer":                      # places of the layer itself in the magnet
            ref_, depth = turns_in(m, c); ref = ref_
        else: ref, depth = turns_in(m, c)
        ok = True
        if x is not None: o1, z1 = offset(c, x[None]); ok = depth_magnet(m, x[None])[0] > -2e-6 * m._size and -1e-6 * s < o1[0] < w.thickness + 1e-6 * s and abs(z1[0]) < H + 1e-9
        return x, bool(ref), float(depth), ok, dt
    return f
def turns_in(m, c, n=400):
    """The winding's sheet sampled n round and m across, its depth in the magnet."""
    w = c.winding; f = 2 * math.pi * np.arange(4 * n) / (4 * n)
    v = np.linspace(0, 1, 60); F, V = (a.ravel() for a in np.meshgrid(f, v, indexing="ij")); t = V * w.thickness; z = (V - .5) * w.length + w.centre
    u, s = np.cos(F), np.sin(F)
    if w.shape == "circle": x, y = (w.inner + t) * u, (w.inner + t) * s
    else:
        r = w.inner + t; k = r / np.maximum(np.abs(u), np.abs(s)); x, y = k * u, k * s
        if w.shape == "wound": out = (np.abs(x) > w.inner) & (np.abs(y) > w.inner); e = np.stack([np.abs(x) - w.inner, np.abs(y) - w.inner], -1); l = np.maximum(np.linalg.norm(e, axis=1), 1e-300); x = np.where(out, np.sign(x) * (w.inner + e[:, 0] * t / l), x); y = np.where(out, np.sign(y) * (w.inner + e[:, 1] * t / l), y)
    d = depth_magnet(m, c.centre + np.stack([x, y, z], -1) @ c._F); return d.max() > 0, d.max() / (2 * m._size)
def wire_case(ring, radius):
    def f():
        s = .03 * 10 ** rng.uniform(-1.5, .5); m = magnet(s, rng.normal(size=3) * .01, ring); e = rng.normal(size=3); e /= np.linalg.norm(e); L = 10 ** rng.uniform(-1, 1)
        c = m.centre + rng.normal(size=3) * .45 * s; w = mf.Filament([c - rng.uniform(.1, 1) * L * e, c + rng.uniform(.1, 1) * L * e], 1.0, radius=radius * s)
        t = time.perf_counter(); x = mf._meet(m, w) if rng.random() < .5 else mf._meet(w, m); dt = time.perf_counter() - t
        P = m.centre + ((c - m.centre) @ e) * e * 0 + e * 0; u = np.linspace(-2 * s, 2 * s, 60000); X = c + u[:, None] * e
        a, b = w.points; k = ((X - a) @ e >= 0) & ((b - X) @ e >= 0); X = X[k]
        g = dist(m, X) - radius * s if len(X) else np.array([1.0]); depth = -g.min() / s
        return x, bool(depth > 0), float(depth), x is None or dist(m, x[None])[0] < radius * s, dt
    return f
def dist(m, X):
    p = (X - m.centre) @ m._F.T; b = m.body
    if isinstance(b, mf.Cuboid): q = np.abs(p) - b.half
    elif isinstance(b, ind.Sphere): return np.linalg.norm(p, axis=1) - b.R
    else:
        r = np.hypot(p[:, 0], p[:, 1]); q = np.stack([np.maximum(r - b.a, b.b - r) if b.b else r - b.a, np.abs(p[:, 2]) - .5 * b.h], -1)
    return np.where(q.max(1) > 0, np.linalg.norm(np.maximum(q, 0), axis=1), q.max(1))
def turn_case(ring):
    def f():
        s = .03 * 10 ** rng.uniform(-1.2, .5); wr = rng.choice([0, .0005]); z = rng.uniform(-.03, .03, 4)
        c = mf.Coil.of_turns(.03, z, 1.0, rng.normal(size=3) * .01, rng.normal(size=3), ("circle", "square")[rng.integers(0, 2)], rng.normal(size=3), wr)
        U = rng.normal(size=3); U /= np.linalg.norm(U); m = magnet(s, c.centre + (.03 * U * [1, 1, .5] * rng.uniform(.5, 1.6)) @ c._F, ring)
        t = time.perf_counter(); x = mf._meet(m, c); dt = time.perf_counter() - t
        f_ = 2 * math.pi * np.arange(40000) / 40000; u, v = np.cos(f_), np.sin(f_)
        if c.winding.shape == "square": k = 1 / np.maximum(np.abs(u), np.abs(v)); u, v = k * u, k * v
        g = min(dist(m, c.centre + np.stack([.03 * u, .03 * v, 0 * u + q], -1) @ c._F).min() for q in z) - wr
        return x, bool(g < 0), float(-g / s), x is None or dist(m, x[None])[0] < wr, dt
    return f
for kind in ("thick", "layer", "flat"):
    for ring in (False, True): report(f"{'ring' if ring else 'convex'} magnet, {kind} winding", coil_case(kind, ring))
for ring in (False, True):
    for r in (0.0, .1): report(f"{'ring' if ring else 'convex'} magnet, wire of radius {r} s", wire_case(ring, r))
    report(f"{'ring' if ring else 'convex'} magnet, separate turns", turn_case(ring))
