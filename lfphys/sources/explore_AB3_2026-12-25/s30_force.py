# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S30 design: the force on a wire between the magnets of a Westminster yoke standing on a balance (AQA required practical
10, Philip Harris kit): B along the wire, the effective length, the balance's reading, the 2 cm loop turned by an angle,
the spread over the unprinted data (Br, the wall, mu_r, the recoil permeability), the wires' heating; what Br AQA's photograph
asks for with the magnets it shows; and the 3B swing (1002661 in 1002660, round magnets): the measured ratio of the forces for
50 and 20 mm pole pieces against the computed fringe field, and the remanence the sheet's force asks for."""
from __future__ import annotations

import argparse
import math

import numpy as np
from scipy import constants as sc

from lfphys.core.data import COPPER_IACS as CU
from lfphys.core.em import magnetostatics as MS
from s30_common import MU0, Yoke, cuboid_B, gl_line

G0 = 9.81


def wire(y, x0=0.0, z0=0.0, half=0.15):
    """(∫ Bx dy, B at the wire's middle) over the wire |y| < half at (x0, z0)."""
    e = [0, y.my / 2, 0.025, 0.05, 0.1, half]
    tot = 0.0
    for a, b in zip(sorted(set(e))[:-1], sorted(set(e))[1:]):
        s, w = gl_line(a, b, 64)
        P = np.stack([np.full_like(s, x0), s, np.full_like(s, z0)], 1)
        tot += 2 * np.sum(w * y.B(P)[:, 0])
    return tot, y.B(np.array([[x0, 0.0, z0]]))[0, 0]


def swing(b, bz, h=0.0015, gap=0.010, Br=1.23, mu_r=1000.0, yoke=True, magnet="circle", mu_rec=1.0):
    """The 3B magnet: per side a NdFeB cylinder (d 20, 10 long) with an iron pole piece (10 thick, b along the wire, bz
    across), on 20 mm bolts through 15 mm iron arms, a 15 mm iron base 95 mm below (the drawing); quarter model.
    ``magnet``: "circle" (the printed shape: the grid nodes inside the circle carry the sheet's potential, the staircase's area
    brought back to pi d^2/4 by scaling its strength), "staircase" (the same without the scaling), "square" (a square of the
    circle's area, exact on the grid; only it takes a recoil permeability ``mu_rec``), "square20" (20 x 20 mm, the
    model of this section's first version: 4/pi too much area)."""
    g2 = gap / 2
    X = [0.0, g2, g2 + .010, g2 + .020, 0.060, 0.075]
    q = round(0.010 * math.sqrt(math.pi) / 2, 6) if magnet == "square" else 0.010       # half the square's side, on a grid plane
    Y = [0.0, q, 0.010, b / 2, 0.020]
    Z = [-0.110, -0.095, -bz / 2, -0.010, -q, q, 0.010, bz / 2, 0.020]
    X, Y, Z = (sorted(set(np.round(v, 6))) for v in (X, Y, Z))
    gx = MS.axis([-v for v in X[1:]][::-1] + X, h, -0.35, 0.35, 1.3)
    gy = MS.axis([-v for v in Y[1:]][::-1] + Y, h, -0.35, 0.35, 1.3)
    gz = MS.axis(Z, h, -0.40, 0.35, 1.3)
    gx, gy = gx[gx >= -1e-12], gy[gy >= -1e-12]
    gx[0] = gy[0] = 0.0
    st = MS.Linear(mu_r)
    reg = [(MS.Box(g2, g2 + .010, -1, b / 2, -bz / 2, bz / 2), st)]
    if yoke:
        reg += [(MS.Box(g2 + .020, 0.075, -1, 0.010, -0.010, 0.010), st),      # the bolt (square of its diameter)
                (MS.Box(0.060, 0.075, -1, 0.020, -0.110, 0.020), st),           # the arm
                (MS.Box(-1, 0.075, -1, 0.020, -0.110, -0.095), st)]             # the base
    if mu_rec != 1.0:
        reg.append((MS.Box(g2 + .010, g2 + .020, -1, q, -q, q), MS.Linear(mu_rec)))
    src = [MS.Winding(axis=0, centre=(0., 0.), span=(g2 + .010, g2 + .020), bore=(q, q), thickness=0.0, turns=1.0,
                      shape="circle" if magnet in ("circle", "staircase") else "rect")]
    pr = MS.Magnetostatics(MS.Grid(gx, gy, gz), iron=reg, sources=src, boundary={"y-": "neumann"}, symmetry=4.0)
    k = 1.0
    if magnet == "circle":
        g = pr.grid
        rho = np.hypot(*np.meshgrid(g.y, g.z, indexing="ij")) - 0.010
        d = lambda v, sym: np.concatenate([[v[1] - v[0] if sym else 0.0], v[2:] - v[:-2], [0.0]]) / (1.0 if sym else 2.0)
        wy = 0.5 * d(g.y, True) * 2.0; wz = d(g.z, False)               # the nodes' dual lengths (y mirrored)
        k = math.pi * 0.010 ** 2 / float(np.sum(np.where(rho < 0, 1.0, np.where(rho == 0, 0.5, 0.0)) * np.outer(wy, wz)))
    sol = pr.solve([k * Br / (MU0 * mu_rec) * 0.010])
    y = Yoke.__new__(Yoke)
    y.grid, y.sol, y.my, y.k = pr.grid, sol, b, k
    y._interp()
    return y


def wire_heat(I, d, Ta=293.15, eps=0.22):
    """Steady temperature rise of a horizontal copper wire in still air: I^2 rho(T)/A = pi d (h dT + eps sigma (T^4 -
    Ta^4)) with Churchill and Chu's correlation (1975) for a horizontal cylinder, air's properties at the film
    temperature by power laws; copper's resistivity from the engine (core.data.COPPER_IACS), its emittance the engine's «dull»
    0.22 (0.03 bright, 0.56 oxidised). An estimate (the correlation's own spread at these Rayleigh numbers is -14 to +31 %)."""
    from scipy.optimize import brentq

    def bal(dT):
        Tf = Ta + dT / 2
        k = 0.0257 * (Tf / 293.15) ** 0.85; nu = 1.51e-5 * (Tf / 293.15) ** 1.75; al = nu / 0.71
        Ra = 9.81 / Tf * dT * d ** 3 / (nu * al)
        Nu = (0.60 + 0.387 * Ra ** (1 / 6) / (1 + (0.559 / 0.71) ** (9 / 16)) ** (8 / 27)) ** 2
        q = math.pi * d * (Nu * k / d * dT + eps * sc.sigma * ((Ta + dT) ** 4 - Ta ** 4))
        return I * I * CU["rho20"] * (1 + CU["alpha20"] * (Ta - 293.15 + dT)) / (math.pi * d * d / 4) - q
    return brentq(bal, 1e-3, 900)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--h", type=float, default=0.0015, help="the grid's step at the magnets, m")
    ap.add_argument("--part", default="abcdefgp")
    a = ap.parse_args()
    h = a.h
    if "a" in a.part:
        print("(a) the Westminster yoke (inner width 50, wall 3, 50 deep, 50 high), Magnadur 40x25x6 mm, Br 0.20 T")
        for n, my, mz in ((2, .040, .025), (2, .025, .040), (1, .040, .025), (1, .025, .040)):
            y = Yoke(n=n, my=my, mz=mz, h=h)
            S, B0 = wire(y)
            S50, _ = wire(y, half=0.05); S100, _ = wire(y, half=0.10)
            prof = y.B(np.array([[0, v * 1e-3, 0] for v in (0, 5, 10, 15, 20, 25, 30, 40, 50, 75)]))[:, 0]
            iron = y.sol.cell_B()[y.grid.xc > 0.025][(y.grid.xc[y.grid.xc > 0.025] < 0.028)]
            zin = (y.grid.zc < mz / 2) & (y.grid.zc > mz / 2 - 0.05); yin = y.grid.yc < 0.025
            Bfe = np.linalg.norm(iron[:, yin][:, :, zin], axis=-1).max()
            print(f"  pairs {n}, along the wire {my*1e3:.0f} mm, gap {y.gap*1e3:.0f} mm, nodes {y.grid.n_nodes}, {y.wall:.1f} s:"
                  f" B0 {B0*1e3:.2f} mT, int B dy {S*1e3:.4f} mT m (|y|<50 mm {S50*1e3:.4f}, <100 {S100*1e3:.4f}), L_eff {S/B0*1e3:.1f} mm,"
                  f" B from slope/L {S/my*1e3:.2f} mT, iron max {Bfe:.2f} T")
            print("     B(y = 0 5 10 15 20 25 30 40 50 75 mm), mT:", np.round(prof * 1e3, 2))
            print("     reading at 1..6 A, g:", np.round([1e3 * S * i / G0 for i in range(1, 7)], 3),
                  " Br for Harris's 50 mT:", round(y.Br * 0.05 / (S / my), 3))
            for dx, dz in ((.002, 0), (.004, 0), (0, .002), (0, .005), (0, -.005), (0, .010)):
                print(f"     the wire off by x {dx*1e3:.0f} z {dz*1e3:.0f} mm: {100*(wire(y, dx, dz)[0]/S-1):+.2f} %", end=";")
            print()
    if "b" in a.part:
        print("(b) convergence and the unprinted data, 2 pairs, 40 mm along the wire: int B dy (mT m), B0 (mT), L_eff (mm)")
        ST37 = MS.LangevinCurve([0.0], [700.0], [2.1])        # a mild steel's shape (ASSUMED: 1.5 T at 2.5 kA/m, 1.7 T at 3.8 kA/m)
        for k in (dict(h=.003), dict(h=.002), dict(h=.0015), dict(h=.001), dict(h=.0015, box=.5), dict(h=.0015, t=.0013), dict(h=.0015, t=.0013, W=.0474), dict(h=.0015, t=.0013, W=.0474, steel=ST37), dict(h=.0015, t=.002), dict(h=.0015, t=.005), dict(h=.0015, mu_rec=1.1), dict(h=.0015, mu_rec=1.2),
                  dict(h=.0015, mu_r=300.), dict(h=.0015, mu_r=3000.), dict(h=.0015, iron=False), dict(h=.0015, W=.044), dict(h=.0015, top=.005), dict(h=.0015, Br=.38), dict(h=.0015, Br=.20, steel=ST37), dict(h=.0015, Br=.38, steel=ST37)):
            y = Yoke(**k); S, B0 = wire(y)
            print("    ", {a_: ("Langevin" if a_ == "steel" else b_) for a_, b_ in k.items()}, "nodes", y.grid.n_nodes, round(S * 1e3, 4), round(B0 * 1e3, 2), round(S / B0 * 1e3, 1))
        y = Yoke(h=.0015, iron=False)
        half = (0.006, .02, .0125); s, w = gl_line(0, .15, 400); P = np.stack([0 * s, s, 0 * s], 1)
        cl = lambda P: cuboid_B(P, half, .20, (.019, 0, 0)) + cuboid_B(P, half, .20, (-.019, 0, 0))
        print("     closed form without iron: int", round(2e3 * np.sum(w * cl(P)[:, 0]), 4), "B0", round(1e3 * cl(np.zeros((1, 3)))[0, 0], 2))
    if "c" in a.part:
        print("(c) a loop's bottom side of 20 mm turned about the vertical, one pair (gap 38 mm): F_z(alpha)/F_z(90) against sin(alpha)")
        y = Yoke(n=1, h=h)
        s, w = gl_line(-.01, .01, 64)
        def Fz(al, l=0.010):                 # alpha between the wire and x (the field)
            c, sn = math.cos(al), math.sin(al)
            P = np.stack([l / .01 * s * c, l / .01 * s * sn, 0 * s], 1); B = y.B(P)
            return l / .01 * np.sum(w * (c * B[:, 1] - sn * B[:, 0]))
        F9 = Fz(math.pi / 2)
        print("     F_z/I at 90 deg", round(-F9 * 1e3, 4), "mN/A; reading at 6 A", round(-F9 * 6 / G0 * 1e3, 3), "g")
        for d in (0, 15, 30, 45, 60, 75, 90):
            print(f"     {d} deg: {Fz(math.radians(d))/F9:.4f}; a loop of 10 mm {Fz(math.radians(d), .005)/Fz(math.pi/2, .005):.4f}; sin {math.sin(math.radians(d)):.4f}")
        print("     10 mm loop at 90 deg", round(-Fz(math.pi / 2, .005) * 1e3, 4), "mN/A; reading at 6 A", round(-Fz(math.pi / 2, .005) * 6 / G0 * 1e3, 3), "g")
        y2 = Yoke(n=2, h=h); y, y1 = y2, y
        F9, F5 = Fz(math.pi / 2), Fz(math.pi / 2, .005)
        print("     two pairs (gap 26 mm): 20 mm, 10 mm loops at 30 deg:", round(Fz(math.pi / 6) / F9, 4), round(Fz(math.pi / 6, .005) / F5, 4), "at 90 deg mN/A", round(-F9 * 1e3, 4), round(-F5 * 1e3, 4))
    if "p" in a.part:
        print("(p) AQA's photograph (1.09 A, 0.29 g): its magnets are as long as the yoke and stacked to about 10 mm a side: Breckland's second Magnadur size, 50x19x5 mm, two a side")
        ST37 = MS.LangevinCurve([0.0], [700.0], [2.1])
        for lab, kw, z in (("yoke 50 outside, wall 1.3", dict(W=.0474, t=.0013), 0.), ("the same, a mild-steel curve", dict(W=.0474, t=.0013, steel=ST37), 0.), ("yoke 50 inside, wall 1.3", dict(W=.050, t=.0013), 0.),
                           ("yoke 50 inside, wall 3", dict(W=.050, t=.003), 0.), ("50 outside, wall 1.3, the wire 5 mm above", dict(W=.0474, t=.0013), .005), ("50 outside, wall 1.3, the wire 5 mm below", dict(W=.0474, t=.0013), -.005)):
            y = Yoke(n=2, my=.050, mz=.019, d=.005, h=h, **kw); S, B0 = wire(y, 0., z)
            print(f"     {lab}: gap {y.gap*1e3:.1f} mm, int {S*1e3:.4f} mT m, L_eff {S/B0*1e3:.1f} mm; 1.09 A reads {1.09e3*S/G0:.3f} g at 0.20 T; Br for 0.29 g {y.Br*.29e-3*G0/1.09/S:.3f} T")
        y = Yoke(n=2, my=.050, mz=.025, d=.006, h=h); S, B0 = wire(y)
        print(f"     magnets 50x25x6 (no maker's size; the review's reading), yoke 50 inside, wall 3: int {S*1e3:.4f}; Br for 0.29 g {y.Br*.29e-3*G0/1.09/S:.3f} T")
    if "d" in a.part:
        print("(d) the 3B swing: per side NdFeB d20x10 with a pole piece 20x50x10, gap 10 mm, Br 1.23 T (the sheet's formula)")
        mz_meas = {50: [.57, 1.20, 1.87], 20: [1.16, 2.36, 3.57]}
        m, s_ = 6.23e-3, .200
        R = {}
        for b in (50, 20):
            c = np.array([15., 30., 45.]) * 1e-3
            F = m * G0 * (c / s_) / np.sqrt(1 - (c / s_) ** 2)
            I = np.array(mz_meas[b]); R[b] = np.sum(F * I) / np.sum(I * I)
            print(f"     measured, b {b} mm: F = m g tan(phi) {np.round(F*1e3, 2)} mN, F/I {np.round(F/I*1e3, 3)} mN/A, slope {R[b]*1e3:.3f}")
        print("     measured ratio of the slopes %.3f (50/20 would be 2.5; the sheet's b + a: 60/30 = 2)" % (R[50] / R[20]))
        for lab, kw in (("round", dict(h=.0025)), ("round", dict()), ("round", dict(h=.001)), ("round", dict(h=.0008)), ("round, no area scaling", dict(magnet="staircase")), ("round, no area scaling", dict(magnet="staircase", h=.0008)),
                        ("a square of the circle's area", dict(magnet="square")), ("the same, recoil permeability 1.05", dict(magnet="square", mu_rec=1.05)), ("round, mu_r 300", dict(mu_r=300.)), ("round, mu_r 3000", dict(mu_r=3000.)),
                        ("round, no yoke", dict(yoke=False)), ("20 x 20 mm squares (this section's first version, wrong)", dict(magnet="square20"))):
            q = {}
            for b, bz in ((.050, .020), (.020, .050)):
                y = swing(b, bz, **{"h": .0015, **kw}); q[b] = wire(y, half=.05)
            r = 1.23 * R[50] / q[.05][0], 1.23 * R[20] / q[.02][0]
            print(f"     {lab}, h {1e3*kw.get('h', .0015):.1f} mm, nodes {y.grid.n_nodes}, area scale {y.k:.4f}: int {q[.05][0]*1e3:.3f} / {q[.02][0]*1e3:.3f} mT m, B0 {q[.05][1]*1e3:.0f} mT, L_eff {q[.05][0]/q[.05][1]*1e3:.1f} / {q[.02][0]/q[.02][1]*1e3:.1f} mm, ratio {q[.05][0]/q[.02][0]:.3f};"
                  f" Br for the measured slopes {r[0]:.3f} / {r[1]:.3f} T; with 1.23 T the force is {100*(1.23/r[0]-1):+.0f} / {100*(1.23/r[1]-1):+.0f} %", flush=True)
    if "g" in a.part:
        print("(g) the swing's equilibrium with the 50 mm pole pieces, the magnet's middle under the free wire: F(z) = I int B dy (z)")
        y = swing(.050, .020, h=.001, Br=1.0)
        Bs = 7.628e-3 / wire(y, half=.05)[0]        # the remanence that gives the maker's measured slope
        print("     Br %.3f T gives the sheet's slope 7.628 mN/A" % Bs)
        zz = np.arange(0, 61, 2.5) * 1e-3
        S = Bs * np.array([wire(y, 0., z, half=.05)[0] for z in zz])
        print("     int B dy (mT m) at z 0, 5, 10, 15, 20, 30, 45, 60 mm:", np.round(1e3 * np.interp([0, .005, .01, .015, .02, .03, .045, .06], zz, S), 3))
        from scipy.optimize import brentq
        f = lambda z, i: i * np.interp(z, zz, S) - 6.23e-3 * G0 * z / math.sqrt(.04 - z * z)
        for i in (.25, .5, 1., 1.5, 2., 3., 6.):
            z = brentq(f, 0, .059, args=(i,)); print(f"     {i} A: the wire rests {z*1e3:.1f} mm out ({math.degrees(math.asin(z/.2)):.1f} deg)", end=";")
        print("  free period 2 pi sqrt(s/g) = %.3f s" % (2 * math.pi * math.sqrt(.2 / G0)))
        vol = .050 * .003 * (.050 + 2 * .047); mag = .040 * .025 * .006
        print("(h) masses from the dimensions: the yoke %.0f g (steel 7850), a magnet %.1f g (ferrite 4900): with 2 / 4 magnets %.0f / %.0f g on the balance" % (
            vol * 7.85e6, mag * 4.9e6, vol * 7.85e6 + 2 * mag * 4.9e6, vol * 7.85e6 + 4 * mag * 4.9e6))
        for n in (1, 2):
            y = Yoke(n=n, h=.0015); b = y.B(np.array([[0, 0, .0125 - .050 - d] for d in (.005, .010, .020, .040)]))
            print("     the field under the yoke's bottom, 5, 10, 20, 40 mm below, pairs %d: %s mT" % (n, np.round(1e3 * np.linalg.norm(b, axis=1), 2)))
    if "e" in a.part:
        print("(e) the wires' own heating in still air (Churchill-Chu, an estimate), K above 20 C at the current's steady state; [emittance 0.03, 0.56]")
        print("     28 swg bare copper 0.376 mm at 1..6 A:", {i: round(wire_heat(i, .376e-3)) for i in (1, 2, 3, 4, 5, 6)}, [round(wire_heat(6, .376e-3, eps=e)) for e in (.03, .56)])
        for d in (1.0, 1.22, 1.63, 2.0):
            print(f"     {d:.2f} mm: 6 A {wire_heat(6, d*1e-3):.1f}, 10 A {wire_heat(10, d*1e-3):.1f}, 20 A {wire_heat(20, d*1e-3):.0f} {[round(wire_heat(20, d*1e-3, eps=e)) for e in (.03, .56)]}")
    if "f" in a.part:
        print("(f) LD P3.3.3.1 (measured): F/(I s) mT for s 8, 4, 2, 1 cm at 20 A:", [round(f / (20 * s) * 1e2, 2) for f, s in ((45.6, 8), (23.0, 4), (11.7, 2), (6.2, 1))])
        i = np.arange(0, 21, 2); f = np.array([0, 4.5, 9.3, 13.5, 18, 22.5, 27, 31.4, 35.9, 40.4, 45.6])
        print("     F(I), s 8 cm: slope through 0", round(np.sum(i * f) / np.sum(i * i), 4), "mN/A -> B", round(np.sum(i * f) / np.sum(i * i) / .08, 2), "mT;",
              "angle, 4 cm 10 A: 11.6 sin 30, 60 =", round(11.6 * .5, 2), round(11.6 * math.sin(math.pi / 3), 2), "measured: 30 deg and its three images 5.6, 6.3, 5.8, 6.0, mean", round((5.6 + 6.3 + 5.8 + 6.0) / 4, 2), "; 60 deg 9.9, 10.4, 9.9, 10.1, mean", round((9.9 + 10.4 + 9.9 + 10.1) / 4, 2), "; 90 deg 11.6, 11.5")
