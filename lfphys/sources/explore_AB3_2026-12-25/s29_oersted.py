# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Oersted's experiment on real parts (AB3 design, S29): a rhombic steel needle on a pivot (PHYWE 06314-01, 100 mm, or
06314-02, 50 mm) over or under a straight rod (LD 516 235: 40 cm, 4 mm thick) in the Earth's horizontal field (WMM2025).
The needle's poles are spread along it (a uniformly magnetised rhombus: a line density 4m/L^2 of each sign on each half),
so far poles leave the wire's neighbourhood as it turns. Prints the static deflections against the current, the height,
the place; the return leads; the 40 cm wire against a long one; the pivot (one friction torque, the same at every place); the
swing in time with dry friction; the wrong ways, with the wire laid across the meridian not quite exactly; with --grid the time
to rest over the whole grid of the Explore screen."""
import argparse
import math

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from scipy.special import ellipk

from emag import MU0, Path, gl
from s29_earth import elements

DEG = 180 / math.pi
RHO = 7850.0                       # kg/m3, plain carbon steel (assumption: no maker prints the alloy)
YEAR = 2026.0
SITES = {"Moscow": (55.75, 37.62), "Nicosia": (35.17, 33.36)}
DEAD = 1.3                         # deg: the pivot's dead band in Moscow without a current; its torque is one number, see friction()


def friction(dead=DEAD):
    """The pivot's dry torque per unit moment (T): the one that holds a needle at ``dead`` degrees from north in Moscow. It
    belongs to the pivot and does not change with the place."""
    return elements(*SITES["Moscow"], 150.0, YEAR)["H"] * 1e-9 * math.sin(math.radians(dead))


class Needle:
    """A rhombic plate needle of length L, uniform magnetisation M along it: moment over inertia = 24 M/(rho L^2) (thin)."""

    def __init__(self, L, M=0.30e6, n=16):
        self.L, self.M = L, M
        self.ratio = 24 * M / (RHO * L * L)                  # m/I, A/kg
        s, w = gl(-L / 2, L / 2, n, 2)                       # a panel per half: the density jumps at the pivot
        self.s, self.q = s, w * np.sign(s) * 4 / L ** 2      # pole strengths per unit moment (1/m)

    def torque(self, phi, src):
        """The torque about the vertical per unit moment (T): needle at the angle phi from north (+ to the east)."""
        u = np.array([math.sin(phi), math.cos(phi), 0.0])    # x east, y north, z up
        B = src.B(self.s[:, None] * u)
        # d phi is clockwise seen from above (north to east): torque = -(r x F)_z
        return -float(np.sum(self.q * self.s * (u[0] * B[:, 1] - u[1] * B[:, 0])))


class Bench:
    """The rod at height h over (h > 0) or under the pivot's plane, turned by ``turn`` from the meridian; the current
    positive towards the north; ``leads``: none | aside | under | over (the return)."""

    def __init__(self, I, h, H, leads="aside", turn=0.0, length=0.40):
        c, s = math.cos(turn), math.sin(turn)
        e = np.array([s, c, 0.0])
        o = np.array([c, -s, 0.0])
        a, b = -e * length / 2 + [0, 0, h], e * length / 2 + [0, 0, h]
        self.H = H
        if leads == "none":
            self.p = [Path([a, b], I)]
        elif leads == "aside":                                # both leads to the east, 0.5 m, joined at the supply
            self.p = [Path([a, b, b + 0.5 * o, a + 0.5 * o], I, closed=True)]
        elif leads == "under":                                # the return along the table under the needle (55 mm base)
            d = np.array([0, 0, -0.055 - h])
            self.p = [Path([a, b, b + d, a + d], I, closed=True)]
        elif leads == "beside":                               # the return taped 1 cm beside the rod
            self.p = [Path([a, b, b + 0.01 * o, a + 0.01 * o], I, closed=True)]

    def B(self, X):
        out = np.zeros(np.shape(X))
        out[..., 1] = self.H
        for p in self.p:
            out = out + p.B(X)
        return out


def equilibria(needle, bench, lo=-179.0, hi=179.0, n=359):
    """All equilibria (deg, stable?) in (lo, hi)."""
    g = np.radians(np.linspace(lo, hi, n))
    f = np.array([needle.torque(x, bench) for x in g])
    out = []
    for a, b, fa, fb in zip(g[:-1], g[1:], f[:-1], f[1:]):
        if fa == 0 or fa * fb < 0:
            r = brentq(needle.torque, a, b, args=(bench,), xtol=1e-12)
            out.append((r * DEG, fa > 0))
    return out


def follow(needle, bench, start=0.0):
    """The stable equilibrium the needle reaches from ``start`` (deg) when heavily damped."""
    x = math.radians(start) + 1e-6
    sgn = math.copysign(1.0, needle.torque(x, bench))
    y = x
    while abs(y - x) < math.pi:
        z = y + sgn * math.radians(0.5)
        if needle.torque(z, bench) * sgn <= 0:
            return brentq(needle.torque, y, z, args=(bench,), xtol=1e-12) * DEG
        y = z
    return y * DEG


def swing(needle, bench, x0, t_end, tau_f, k=0.0, w0=0.0):
    """phi(t) with a dry torque tau_f (T, per unit moment) and a viscous rate k (1/s): piecewise DOP853 between stops."""
    t, x, w = 0.0, x0, w0
    T, X = [0.0], [x0]
    turns = []
    while t < t_end:
        q = needle.torque(x, bench)
        if w == 0.0:
            if abs(q) <= tau_f:
                T.append(t_end)
                X.append(x)
                return np.array(T), np.array(X), turns, t
            s = math.copysign(1.0, q)
        else:
            s = math.copysign(1.0, w)

        def f(_, y):
            return [y[1], needle.ratio * (needle.torque(y[0], bench) - s * tau_f) - k * y[1]]

        def stop(tt, y):
            return y[1] if tt > t + 1e-9 else s
        stop.terminal, stop.direction = True, -s
        r = solve_ivp(f, (t, t_end), [x, w], method="DOP853", rtol=1e-9, atol=1e-11, events=[stop], max_step=0.5)
        T += list(r.t[1:])
        X += list(r.y[0, 1:])
        t, x, w = r.t[-1], r.y[0, -1], 0.0 if r.status == 1 else r.y[1, -1]
        turns.append((t, x))
        if r.status != 1:
            break
    return np.array(T), np.array(X), turns, t


def grid(H, N1, N2):
    """The time to rest over the grid of “Wire and needle” (the wire across laid 2 deg off)."""
    tau, worst, n = friction(), [], 0
    for site, h in H.items():
        for nm, N in (("50 mm", N2), ("100 mm", N1)):
            for lay, sg, turn in (("over", 1, 0.0), ("under", -1, 0.0), ("across", 1, math.pi / 2 + math.radians(2))):
                ts = {}
                for d in (0.02, 0.03, 0.05, 0.10):
                    for I in (-5, -3, -2, -1, 1, 2, 3, 5):
                        _, _, _, t = swing(N, Bench(I, sg * d, h, turn=turn), 0.0, 300.0, tau)
                        ts[(d, I)] = t
                        n += 1
                k = max(ts, key=ts.get)
                print(f"  {site:8s} needle {nm}, wire {lay:6s}: to rest {min(ts.values()):5.1f} ... {ts[k]:5.1f} s (the longest at {1e3 * k[0]:.0f} mm, {k[1]:+d} A)", flush=True)
                worst.append(ts[k])
    print(f"  {n} points, the longest {max(worst):.1f} s")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--grid", action="store_true", help="only the time to rest over the Explore screen's grid (minutes)")
    a = ap.parse_args()
    H = {k: elements(*v, 150.0, YEAR)["H"] * 1e-9 for k, v in SITES.items()}
    print("horizontal field (WMM2025, 2026.0): " + ", ".join(f"{k} {1e6 * v:.2f} uT" for k, v in H.items()))
    N1, N2 = Needle(0.100), Needle(0.050)
    if a.grid:
        return grid(H, N1, N2)

    print("\n(1) checks")
    b = Bench(0.0, 0.03, H["Moscow"])
    print(f"  uniform field: torque at 37 deg over H sin 37: {N1.torque(math.radians(37), b) / (-H['Moscow'] * math.sin(math.radians(37))):.12f}")
    long = Bench(3.0, 0.03, 0.0, leads="none", length=200.0)
    a = 0.03
    # closed form for the infinite wire along y at height a, needle at phi: per unit moment
    # tau = (mu0 I/2pi) (8/L^2) * int_0^{L/2} s cos(phi) a/(a^2 + s^2 sin^2 phi) ds
    ph = math.radians(50)
    c = MU0 * 3.0 / (2 * math.pi) * 8 / N1.L ** 2 * math.cos(ph) * a * math.log1p((N1.L / 2 * math.sin(ph) / a) ** 2) / (2 * math.sin(ph) ** 2)
    print(f"  infinite wire: |torque| at 50 deg against the closed form (logarithm): {abs(N1.torque(ph, long)) / c - 1:.1e}")
    w0 = math.sqrt(N1.ratio * H["Moscow"])
    _, _, tr, _ = swing(N1, b, math.radians(60), 60.0, 0.0)
    T60 = tr[2][0] - tr[0][0]
    print(f"  free swing at 60 deg: period {T60:.5f} s against (2/pi) K(sin 30) T0 = "
          f"{4 * ellipk(math.sin(math.radians(30)) ** 2) / w0:.5f} s")

    print("\n(2) the needle's own period for M = 0.15 / 0.30 / 0.50 MA/m (assumption: no maker prints the moment)")
    for nm, L in (("100 mm", 0.1), ("50 mm", 0.05)):
        for k, h in H.items():
            print(f"  {nm} {k:8s} " + " / ".join(f"{2 * math.pi / math.sqrt(Needle(L, M).ratio * h):.2f}" for M in (0.15e6, 0.3e6, 0.5e6)) + " s")

    print("\n(3) deflection (deg), current to the north, wire over the needle by d (pivot plane to wire axis); leads aside")
    for site, h in H.items():
        for nm, N in (("50 mm", N2), ("100 mm", N1)):
            print(f"  {site}, needle {nm}; columns I = 1 2 3 5 10 20 A; the last column: atan(B/H) of a point needle at 5 A")
            for d in (0.015, 0.02, 0.03, 0.05, 0.10):
                r = [follow(N, Bench(I, d, h)) for I in (1, 2, 3, 5, 10, 20)]
                pt = math.degrees(math.atan(MU0 * 5 / (2 * math.pi * d) / h))
                print(f"    d {1e3 * d:4.0f} mm: " + " ".join(f"{x:7.2f}" for x in r) + f"   | {pt:6.2f}")

    print("\n(3b) the 40 cm wire against a long one: B at the pivot over mu0 I/(2 pi d), and what a point needle under the same wire shows at 5 A")
    for d in (0.02, 0.03, 0.05, 0.10):
        b = Bench(5, d, H["Moscow"])
        Bw = abs(b.B(np.zeros(3))[0])
        r = Bw / (MU0 * 5 / (2 * math.pi * d))
        print(f"  d {1e3 * d:4.0f} mm: {r:.4f} (closed form for the wire alone L/sqrt(L^2 + 4 d^2) = {0.4 / math.hypot(0.4, 2 * d):.4f}); point needle "
              f"{math.degrees(math.atan(Bw / H['Moscow'])):.2f} deg in Moscow, {math.degrees(math.atan(Bw / H['Nicosia'])):.2f} in Nicosia; the 50 mm needle "
              f"{abs(follow(N2, b)):.2f}, {abs(follow(N2, Bench(5, d, H['Nicosia']))):.2f}; what the tangent rule makes of it, H tan(phi) over "
              f"mu0 I/(2 pi d), Moscow: {H['Moscow'] * math.tan(math.radians(abs(follow(N2, b)))) / (MU0 * 5 / (2 * math.pi * d)):.3f}")

    print("\n(4) over against under, current reversed, 50 mm needle, Moscow, 3 A, 30 mm; the leads; 40 cm against a long wire")
    h = H["Moscow"]
    for nm, args in (("over, north", (3, 0.03, h)), ("over, south", (-3, 0.03, h)), ("under, north", (3, -0.03, h)),
                     ("under, south", (-3, -0.03, h))):
        print(f"  {nm:14s} {follow(N2, Bench(*args)):8.2f} deg")
    for ld in ("none", "aside", "under", "beside"):
        print(f"  over, north, return lead {ld:7s} {follow(N2, Bench(3, 0.03, h, leads=ld)):8.2f} deg")
    print(f"  over, north, a wire of 200 m   {follow(N2, Bench(3, 0.03, h, leads='none', length=200.0)):8.2f} deg")

    print("\n(5) the wire across the meridian (east-west), 50 mm needle, d 30 mm")
    for site, h in H.items():
        for I in (3.0, -3.0, 5.0, -5.0):
            b = Bench(I, 0.03, h, turn=math.pi / 2)
            eq = [f"{x:.1f}{'s' if s else 'u'}" for x, s in equilibria(N2, b)]
            print(f"  {site} I {I:+.0f} A towards the east: B of the wire at the pivot {1e6 * (b.B(np.zeros(3))[1] - h):+7.2f} uT; "
                  f"equilibria {eq}, torque slope at 0: {(N2.torque(1e-4, b) - N2.torque(-1e-4, b)) / 2e-4 * -1e6:+.2f} uT")
        cr = brentq(lambda I: (N2.torque(1e-5, Bench(-I, 0.03, h, turn=math.pi / 2))
                               - N2.torque(-1e-5, Bench(-I, 0.03, h, turn=math.pi / 2))), 0.5, 30)
        cr2 = brentq(lambda I: (N2.torque(1e-5, Bench(I, 0.03, h, turn=math.pi / 2))
                                - N2.torque(-1e-5, Bench(I, 0.03, h, turn=math.pi / 2))), -30, 30)
        print(f"  {site}: north becomes unstable (the needle turns right round) at |I| = {abs(cr):.3f} A "
              f"(2 pi d H/mu0 = {2 * math.pi * 0.03 * h / MU0:.3f} A; the other root {cr2:.3f})")

    print("\n(5b) the wire not quite across: laid 0-5 deg off, current to the west (its field against the Earth's), 50 mm needle, 30 mm, Moscow, from "
          "the meridian: where the needle rests with the pivot's friction / tapped (no friction), deg")
    h, tau = H["Moscow"], friction()
    for I in (1.0, 2.0, 3.0, 4.0, 5.0):
        row = []
        for er in (0.0, 1.0, 2.0, 5.0):
            b = Bench(-I, 0.03, h, turn=math.pi / 2 + math.radians(er))
            _, x, _, _ = swing(N2, b, 0.0, 200.0, tau)
            row.append(f"{er:g} off {x[-1] * DEG:+7.1f} / " + ("   0.0" if er == 0 and N2.torque(1e-4, b) < 0 else f"{follow(N2, b):+7.1f}"))
        print(f"  {I:g} A: " + "; ".join(row))
    print("  the current to the east (its field along the Earth's), 2 / 5 deg off, tapped: " + "; ".join(
        f"{I:g} A {follow(N2, Bench(I, 0.03, h, turn=math.pi / 2 + math.radians(2))):+.1f} / {follow(N2, Bench(I, 0.03, h, turn=math.pi / 2 + math.radians(5))):+.1f}" for I in (1., 2., 3., 5.)))
    print("  exactly across, current to the west: the needle stays wherever the torque is below the pivot's; pushed by hand past this angle it goes on by itself")
    g = np.radians(np.linspace(0.05, 175, 3500))
    for I in (3.0, 3.34, 3.5, 4.0, 5.0, 10.0):
        b = Bench(-I, 0.03, h, turn=math.pi / 2)
        q = np.array([N2.torque(x, b) for x in g])
        k = np.nonzero(q > tau)[0]
        e = [x for x, st in equilibria(N2, b, 1.0) if st]
        print(f"  {I:5.2f} A: past {g[k[0]] * DEG:.1f} deg" + (f", to {e[0]:.1f}" if e else ", right round (180)"))

    print("\n(6) the pivot: one dry torque; its dead band without a current asin(tau/(m H)); free swings from 30 deg in Moscow")
    for nm, db in (("sharp", 0.2), ("5-6 full swings", 1.3), ("worn", 5.0)):
        tau = friction(db)
        _, _, tr, ts = swing(N2, Bench(0, 0.03, H["Moscow"]), math.radians(30), 400.0, tau)
        print(f"  {nm:16s} dead band {db:.1f} deg in Moscow, {math.degrees(math.asin(tau / H['Nicosia'])):.2f} in Nicosia: {len(tr) / 2:.1f} full swings, {ts:.1f} s to rest at "
              f"{tr[-1][1] * DEG:+.2f} deg")
        for site, h in H.items():
            b = Bench(-3, 0.03, h)                  # to the south: the needle goes east (+)
            k3 = follow(N2, b)
            lo = brentq(lambda x: N2.torque(x, b) - tau, -0.3, math.radians(k3))
            hi = brentq(lambda x: N2.torque(x, b) + tau, math.radians(k3), 1.5)
            print(f"    {site}: at 3 A the needle rests anywhere in {lo * DEG:.1f}..{hi * DEG:.1f} deg (true {k3:.1f})")

    print("\n(7) the experiment in time: 50 mm needle, d 30 mm, 3 A on at t = 0 from north, the same pivot (1.3 deg in Moscow) at both places")
    tau = friction()
    for site, h in H.items():
        b = Bench(3, 0.03, h)
        t, x, tr, ts = swing(N2, b, 0.0, 120.0, tau)
        print(f"  {site}: first swing to {tr[0][1] * DEG:.1f} deg at {tr[0][0]:.2f} s, rest at {tr[-1][1] * DEG:.1f} deg after "
              f"{ts:.1f} s (equilibrium {follow(N2, b):.1f}); turning points " + " ".join(f"{q[1] * DEG:.1f}" for q in tr[:8]))
    # second method: the energy lost to a dry torque between two turning points is tau times the angle turned
    b = Bench(3, 0.03, H["Moscow"])
    t, x, tr, ts = swing(N2, b, 0.0, 120.0, tau)
    th, wth = gl(tr[0][1], tr[1][1], 40, 4)
    print(f"  check: between the first two turning points the torque's work over tau times the angle {sum(wth * [N2.torque(q, b) for q in th]) / (tau * abs(tr[1][1] - tr[0][1])):.7f}")

    print("\n(7b) a battery and lamps instead of a supply (0.25, 0.5, 0.75 A), 50 mm needle, wire over it by 10 / 20 mm, deg")
    for site, h in H.items():
        print(f"  {site}: " + "; ".join(f"d {1e3 * d:.0f} mm " + " ".join(f"{abs(follow(N2, Bench(I, d, h))):.1f}" for I in (.25, .5, .75)) for d in (.01, .02)))
    print("\n(8) can a school read the 1/d law? I (A) for a 45 deg point needle, B_w = H")
    for site, h in H.items():
        print(f"  {site}: " + ", ".join(f"d {1e2 * d:.0f} cm {2 * math.pi * d * h / MU0:.2f} A" for d in (.02, .03, .05, .1)))
    print("\n(9) B/I read from the deflection with the tangent rule, H tan(phi), against the true B at the pivot (I 1..5 A, "
          "d 30 mm, Moscow)")
    for nm, N in (("50 mm", N2), ("100 mm", N1)):
        for I in (1, 2, 3, 5):
            b = Bench(I, 0.03, H["Moscow"])
            p = follow(N, b)
            Bt = b.B(np.zeros(3))[0]
            print(f"  {nm} {I} A: phi {p:6.2f} deg, H tan phi {1e6 * H['Moscow'] * math.tan(math.radians(p)):7.2f} uT, true "
                  f"{1e6 * abs(Bt):7.2f} uT ({100 * (H['Moscow'] * math.tan(math.radians(abs(p))) / abs(Bt) - 1):+.1f} %)")


if __name__ == "__main__":
    main()
