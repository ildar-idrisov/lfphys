# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Budgets of S29's atlases (AB3 design): one real point of each screen computed by the prototypes, packed as int16 and
gzipped, its CPU timed; the points per atlas are the screens' grids of the section."""
import argparse
import gzip
import math
import time

import numpy as np

from cells import FINE, Bar, force_x, solve
from emag import MU0, turns
from magnet_data import ALNICO5
from s29_card import rate, slide, tap
from s29_earth import elements
from s29_electromagnet import circuit
from s29_oersted import Bench, Needle, friction, swing


def kb(*arrays):
    """kB of the arrays quantised to int16 over their range and gzipped (the recorder's own coding is close to it)."""
    b = b""
    for a in arrays:
        a = np.asarray(a, float)
        s = np.max(np.abs(a)) or 1.0
        b += np.round(a / s * 32767).astype("<i2").tobytes()
    return len(gzip.compress(b, 6)) / 1024


def filings(field, box, n, taps, hop=0.02, l=1e-3, q=4, mu=0.3, seed=1):
    rng = np.random.default_rng(seed)
    X = np.stack([rng.uniform(-box[0], box[0], n), rng.uniform(-box[1], box[1], n)], -1)
    B = field(X)
    b, az = np.hypot(B[:, 0], B[:, 1]), np.arctan2(B[:, 1], B[:, 0])
    th = rng.uniform(-math.pi / 2, math.pi / 2, n)
    th = slide(th, b, l, q, mu)
    w = rate(b, l, q)
    for _ in range(taps):
        th = slide(tap(th, w, hop), b, l, q, mu)
    return X, az + th


def trace(field, seeds, boxes, tol=1.0, n=900):
    """Field lines from all the seeds at once (RK4 in the arc length), each leaving the magnets; the step is a fifth of the
    distance to the nearest magnet's surface, between 0.1 and 3 mm (all over ``tol``): the field bends sharply only at the
    magnets' edges. A line that comes within 0.05 mm of a magnet or leaves the picture keeps its last point. Returns the lists of points."""
    c, h = np.array([q[0] for q in boxes]), np.array([q[1] for q in boxes])

    def dist(x):                                                 # to the nearest box's surface; negative inside
        d = np.abs(x[:, None] - c[None]) - h[None]
        return np.min(np.linalg.norm(np.maximum(d, 0), axis=-1) + np.minimum(d.max(-1), 0), axis=1)
    X = np.array(seeds, float)
    u = lambda x: (lambda b: b / np.linalg.norm(b, axis=-1, keepdims=True))(field(x))
    sg = np.where(dist(X + 2e-4 * u(X)) < 0, -1.0, 1.0)[:, None]
    out, live, work = [[x.copy()] for x in X], np.arange(len(X)), 0
    for _ in range(int(n * max(1, 1 / tol))):
        x, g = X[live], sg[live]
        ds = (np.clip(0.2 * dist(x), 1e-4, 3e-3) / 1.0 * tol)[:, None]
        k1 = g * u(x)
        k2 = g * u(x + ds / 2 * k1)
        k3 = g * u(x + ds / 2 * k2)
        k4 = g * u(x + ds * k3)
        Y = x + ds / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        work += 4 * len(live)
        X[live] = Y
        for i, y in zip(live, Y):
            out[i].append(y)
        live = live[(dist(Y) > 5e-5) & (np.abs(Y[:, 0]) < .15) & (np.abs(Y[:, 1]) < .1)]
        if not len(live):
            break
    return [np.array(q) for q in out], work


def apart(p, q):
    """The largest distance (m) of the points of the line p from the finer line q (a polyline)."""
    a, d = q[:-1], np.diff(q, axis=0)
    t = np.clip(np.einsum("ijk,jk->ij", p[:, None] - a[None], d) / np.maximum(np.sum(d * d, -1), 1e-30), 0, 1)
    return float(np.max(np.min(np.linalg.norm(p[:, None] - a[None] - t[..., None] * d[None], axis=-1), axis=1)))


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    rows = []

    def add(name, points, size, cpu):
        rows.append((name, points, size, cpu))
        print(f"  {name:56s} {points:4d} points x {size:6.2f} kB = {points * size / 1024:5.2f} MB; {cpu:7.2f} s a point, {points * cpu / 60:6.1f} min",
              flush=True)

    H = elements(55.75, 37.62, 150.0, 2026.0)["H"] * 1e-9
    # “Wire and needle”: 120 s (the longest time to rest on the grid is 107 s, s29_oersted_grid.txt); a trace long and short
    g = np.arange(0, 120, 0.05)
    size, cpu = [], []
    for L, I, d, tn in ((.05, 3, .03, 0.0), (.1, 5, .02, 0.0), (.05, 1, .1, 0.0), (.05, -3, .03, math.pi / 2 + math.radians(2))):
        t = time.process_time()
        T, X, tr, ts = swing(Needle(L), Bench(I, d, H, turn=tn), 0.0, 120.0, friction())
        x = np.interp(g, T, X)
        size.append(kb(x, np.gradient(x)))
        cpu.append(time.process_time() - t)
    print("  a needle's 120 s at 20 frames/s, four points: " + ", ".join(f"{q:.2f} kB" for q in size) + "; CPU " + ", ".join(f"{q:.2f} s" for q in cpu))
    add("Explore wire and needle (120 s at 20 frames/s)", 2 * 3 * 4 * 6 * 2, float(np.mean(size)) + 3, float(np.mean(cpu)))

    t = time.process_time()
    f = lambda p: MU0 * 20 / (2 * math.pi) * np.stack([-p[:, 1], p[:, 0]], -1) / np.sum(p * p, -1)[:, None] + np.array([0, H])
    P, A = filings(f, (.09, .06), 1500, 30)
    gx, gy = np.meshgrid(np.linspace(-.09, .09, 61), np.linspace(-.06, .06, 41), indexing="ij")
    M = f(np.stack([gx, gy], -1).reshape(-1, 2) + 1e-5)
    C = f(np.stack(np.meshgrid(np.linspace(-.08, .08, 7), np.linspace(-.05, .05, 5)), -1).reshape(-1, 2) + 1e-5)
    lines = [np.stack([r * np.cos(np.linspace(0, 2 * math.pi, 73)), r * np.sin(np.linspace(0, 2 * math.pi, 73))]) for r in np.geomspace(.005, .08, 9)]
    add("Explore field pictures (map 61 x 41 every 3 mm)", 3 * 5 * 4 * 2, kb(P, A, np.arcsinh(M * 1e5), C, *lines) + 3, time.process_time() - t)

    t = time.process_time()
    b1, b2 = Bar((-.035, 0, 0), 1, .06, .015, .006, ALNICO5, FINE, (1, 1), .95), Bar((.035, 0, 0), 1, .06, .015, .006, ALNICO5, FINE, (1, 1), .95)
    solve([b1]); solve([b2]); solve([b1, b2])
    force_x(b2, b1)
    print(f"  (the state and the force of two bars, 48 x 8 x 4 cells each: {time.process_time() - t:.2f} s; the first approach in 11 steps to 1 mm costs as many times more, once a material)")

    # the picture (lines, map, filings) is drawn from 24 x 4 x 2 cells with their own state: an eighth of the charge sheets
    class S:
        def __init__(self, a, b):
            self.a, self.b = a, b

        def B(self, X):
            return self.a.B(X) + self.b.B(X)
    c1, c2 = Bar((-.035, 0, 0), 1, .06, .015, .006, ALNICO5, (24, 4, 2), (1, 1), .8), Bar((.035, 0, 0), 1, .06, .015, .006, ALNICO5, (24, 4, 2), (1, 1), .8)
    solve([c1]); solve([c2]); solve([c1, c2])
    s, fine = S(c1, c2), S(b1, b2)
    boxes = [((x, 0, 0), (.03, .0075, .003)) for x in (-.035, .035)]
    seeds = [(x0, y, 0.0) for y in np.linspace(-.006, .006, 9) for x0 in (-.0651, -.0049, .0651)]
    t0 = time.process_time()
    L, work = trace(s.B, seeds, boxes)
    t1 = time.process_time()
    # the last point of a line lies up to one step past the picture's edge or a magnet's face: it is not compared
    e = [apart(p[:-1], q) for p, q in zip(L, trace(s.B, seeds, boxes, 0.5)[0])]
    f = [apart(p[:-1], q) for p, q in zip(L, trace(fine.B, seeds, boxes)[0])]
    print(f"  (27 field lines at once, steps 0.1-3 mm by the distance to the magnets, {work} field points: {t1 - t0:.2f} s; from the lines of half the step nowhere farther than {1e3 * max(e):.3f} mm, "
          f"the median line {1e3 * float(np.median(e)):.4f} mm; from the lines through the 48 x 8 x 4 cells {1e3 * max(f):.3f} and {1e3 * float(np.median(f)):.4f} mm)")
    t2 = time.process_time() - t1
    ln = [q[:: max(1, len(q) // 60), :2] for q in L]
    gx, gy = np.meshgrid(np.linspace(-.12, .12, 61), np.linspace(-.07, .07, 36), indexing="ij")
    M = s.B(np.stack([gx, gy, 0 * gx + .006], -1).reshape(-1, 3))[:, :2]
    P, A = filings(lambda p: s.B(np.concatenate([p, np.full((len(p), 1), .006)], -1))[:, :2], (.12, .07), 1500, 30)
    # one bar 3, N to S 3 x 6, N to N and side by side alike 3 x 6 x 2 histories each, side by side opposite 3 x 6
    add("Explore magnets (27 lines of 60 points)", 3 * (1 + 6 + 12 + 12 + 6), kb(P, A, np.arcsinh(M * 1e4), *[q.T for q in ln]) + 3, time.process_time() - t - t2)

    t = time.process_time()
    x = np.linspace(0, .3, 61)
    c = turns(.04, (np.arange(30) - 14.5) * .15 / 30, 10.)
    b = c.B(np.stack([0 * x, 0 * x, x], -1))
    add("Explore coil (axis: 61 places of the probe)", 5 * 5 * 2, kb(b[:, 2], b[:, 2]) + 4, time.process_time() - t)

    t = time.process_time()
    path = np.concatenate([np.linspace(0, 2.5, 81), np.linspace(2.5, -2.5, 161)[1:]])
    r = circuit(500 * path, 0.5e-3)
    q = r[:, 1] * np.abs(r[:, 1])
    add("Explore electromagnet (axis: 241 currents)", 8, kb(path, r[:, 0], r[:, 1], q, q) + 6, time.process_time() - t)
    t = time.process_time()
    T, X, tr, ts = swing(Needle(.1), Bench(5, .02, H), 0.0, 120.0, friction())
    g = np.arange(0, 120, 0.1)
    add("Lab 1 needle (120 s at 10 frames/s, a long trace)", 4 * 4 * 8 * 2, kb(np.interp(g, T, X)) + 3, time.process_time() - t)
    # below: the sizes and times are estimates (stand-ins or the scale of a similar existing atlas), not measured points
    add("Lab 2 two magnets, estimate", 2 * 2 * (12 + 12 + 10), 4.0, 3.0)
    add("Lab 3 joining and splitting, estimate", 3 * 9, 4.0, 3.0)
    add("Lab 4 coil: tilt, sensor, zero, estimate", 5 * 6 * 4 * 2, 3.5, 0.05)
    add("Lab 5 coil and magnet, estimate", 3 * 11 * 3 * 2 + 3 * 11, 3.5, 0.3)
    add("Watch: two recordings (estimate)", 2, 300.0, 60.0)
    print(f"  world: {sum(r[1] * r[2] for r in rows) / 1024:.2f} MB, {sum(r[1] * r[3] for r in rows) / 60:.0f} min of CPU; 3-D tables of the electromagnet once offline")


if __name__ == "__main__":
    main()
