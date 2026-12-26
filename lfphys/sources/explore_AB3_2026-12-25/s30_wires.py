# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S30 design: two parallel wires of finite length (LD 516 33: two loops of 0.30 m each; the experiment's text calls the
lower one «somewhat longer»: 0.40 m is the band): the force in closed form and by integrating B of a segment along the other wire, what the infinite-wire formula misses, the leads' pull, what
the contradiction in the wires' printed diameter does to the student's constant, and whether the force can be read with a school balance (6 A) or with LD's force sensor (20 A)."""
from __future__ import annotations

import argparse
import math

import numpy as np
from scipy import constants as sc

MU0 = sc.mu_0


def force_parallel(I1, I2, L1, L2, d, x0=0.0):
    """The force (N, > 0 attraction for equal directions) between two parallel straight filaments of lengths L1, L2 a
    distance d apart, their middles shifted by x0 along the wires: mu0 I1 I2/(4 pi d) [ ... ] over the four end pairs."""
    f = lambda u: math.sqrt(u * u + d * d)
    a = (L1 + L2) / 2; b = (L1 - L2) / 2
    return MU0 * I1 * I2 / (4 * math.pi * d) * (f(a + x0) + f(a - x0) - f(b + x0) - f(b - x0))


def B_segment(p, a, b, I=1.0):
    r1, r2 = p - a, p - b
    n1, n2 = np.linalg.norm(r1, axis=-1), np.linalg.norm(r2, axis=-1)
    k = MU0 * I / (4 * math.pi) * (n1 + n2) / (n1 * n2 * (n1 * n2 + np.sum(r1 * r2, -1)))
    return k[..., None] * np.cross(r1, r2)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rod", type=float, default=0.30, help="the lower conductor's length, m (LD's page: 300 mm)")
    a = ap.parse_args()
    s, L2 = 0.30, a.rod
    x, w = np.polynomial.legendre.leggauss(400)
    X = np.stack([s / 2 * x, 0 * x, np.full_like(x, 5e-3)], 1)
    B = B_segment(X, np.array([-L2 / 2, 0, 0]), np.array([L2 / 2, 0, 0]))
    print("(1) check, 1 A, d 5 mm: closed form", force_parallel(1, 1, s, L2, 5e-3), " quadrature", abs(np.sum(w * s / 2 * B[:, 1])))
    print("(2) F, mN, and the ratio to mu0 I^2 s/(2 pi d): lower conductor %.2f m" % L2)
    for d in (2, 4, 5, 6, 8, 10, 15, 20):
        F = [force_parallel(i, i, s, L2, d * 1e-3) for i in (6, 10, 20)]
        inf = MU0 * 400 * s / (2 * math.pi * d * 1e-3)
        print(f"    d {d:2d} mm: 6 A {F[0]*1e3:.3f} mN = {F[0]/9.81*1e3:.3f} g; 10 A {F[1]*1e3:.3f}; 20 A {F[2]*1e3:.3f} mN; ratio {F[2]/inf:.4f}"
              f" (lower 0.40 m: {1e3*force_parallel(20, 20, s, .40, d*1e-3):.3f} mN, {force_parallel(20, 20, s, .40, d*1e-3)/inf:.4f}); dF for 0.2 mm in d {100*(force_parallel(1,1,s,L2,(d+.2)*1e-3)/force_parallel(1,1,s,L2,d*1e-3)-1):+.1f} %")
    # the lower rod's own supply leads: running down 0.2 m from its ends (assumed), their pull on the upper wire
    X5 = X
    leads = B_segment(X5, np.array([-L2 / 2, 0, -.2]), np.array([-L2 / 2, 0, 0.])) + B_segment(X5, np.array([L2 / 2, 0, 0.]), np.array([L2 / 2, 0, -.2]))
    f0 = -np.sum(w * s / 2 * B[:, 1]); f1 = -np.sum(w * s / 2 * leads[:, 1])
    print("(3) the rod's leads, 0.2 m straight down from its ends (assumed): their part of the pull at 5 mm %.2f %%" % (100 * f1 / f0))
    # LD's measured constant, and what a wrong zero of the distance does (the wires' centres at contact: 2 mm by the experiment's text, 1 mm by the shop's «Wire diameter: 1 mm»)
    r = np.array([4, 5, 6, 8, 10, 15, 20]) * 1e-3
    def const(x, L=L2):                     # the slope through the origin of F(1/x) at 20 A over I^2 s, F at the true r
        F = np.array([force_parallel(20, 20, s, L, q) for q in r]); return np.sum(F / x) / np.sum(1 / x ** 2) / (400 * s)
    spread = lambda x: (lambda c: "%.2f-%.2f" % (1e7 * c.min(), 1e7 * c.max()))(np.array([force_parallel(20, 20, s, L2, q) for q in r]) * x / (400 * s))
    print("(4) LD's example: F r/I^2 = 6.2e-8 N m/A^2 / 0.3 m -> %.3e; mu0/2pi %.6e" % (6.2e-8 / .3, MU0 / (2 * math.pi)))
    for lab, xr in (("r right", r), ("r 1 mm too large (contact called 2 mm, wires of 1 mm)", r + 1e-3), ("r 1 mm too small (contact called 1 mm, wires of 2 mm)", r - 1e-3), ("r between the surfaces, wires of 2 mm", r - 2e-3), ("r 0.2 mm too large", r + 2e-4)):
        print("    %s: mu0/2pi from F(1/r), 4-20 mm: %.3e; F r/(I^2 s) point by point %s e-7" % (lab, const(xr), spread(xr)), "; lower 0.40 m: %.3e" % const(xr, .40))
    # the same with the lower conductor's leads straight down from its ends (assumed 0.2 m): their pull at every r
    def with_leads(q):
        P = np.stack([s / 2 * x, 0 * x, np.full_like(x, q)], 1); e1, e2 = np.array([-L2 / 2, 0, 0]), np.array([L2 / 2, 0, 0]); dn = np.array([0, 0, .2])
        B = B_segment(P, e1 - dn, e1) + B_segment(P, e1, e2) + B_segment(P, e2, e2 - dn); return -400 * np.sum(w * s / 2 * B[:, 1])
    FL = np.array([with_leads(q) for q in r])
    for lab, y_ in (("r right", r), ("r 1 mm too large", r + 1e-3)):
        print("    with those leads, %s: mu0/2pi from F(1/r) %.3e" % (lab, np.sum(FL / y_) / np.sum(1 / y_ ** 2) / (400 * s)), "; F, mN, at 5, 10, 20 mm:", np.round(1e3 * FL[[1, 4, 6]], 3))
    I = np.arange(0, 21, 2.0); F = np.array([force_parallel(i, i, s, L2, 5e-3) for i in I])
    print("(5) a sweep 0..20 A at 5 mm, mN:", np.round(F * 1e3, 2), "; the sensor's step 0.01 mN on its 10 mN range")
    for nm, H in (("Moscow", 16.65e-6), ("Nicosia", 28.2e-6)):
        print("    the Earth's horizontal field %s %.2f uT across the wire: %.3f mN at 20 A, %.1f %% of the force at 5 mm" % (nm, H * 1e6, H * .3 * 20e3, 100 * H * .3 * 20 / F[-1]))
    print("    Earth's field 20-50 uT on 0.30 m at 20 A: %.2f-%.2f mN: linear in I, so it adds to F(I) at one sign and" % (20e-6 * .3 * 20e3, 50e-6 * .3 * 20e3),
          "is removed by reversing both currents (I^2 keeps its sign, the Earth's part changes)")
