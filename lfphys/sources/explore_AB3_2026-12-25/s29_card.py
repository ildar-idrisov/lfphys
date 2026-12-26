# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""A current through a horizontal card (AB3 design, S29): what small compasses show in the Earth's field, and what iron
filings show. A filing is a soft-iron prolate rod lying on the card: its induced moment (demagnetising factors of the
ellipsoid) turns it along B with the torque V B^2/(2 mu0) (1/N_a - 1/N_b) sin 2 theta against the sliding friction
mu rho V g l/4; a tap frees it for the time of a small hop. Prints the angle of the compasses to the wire's circle (the wire and
the Earth alone, and with a rig's return leads), the threshold without taps, the order <cos 2 theta> against the distance and the
number of taps, how far it depends on what nobody has measured (the hop's length; a turn that the tap itself gives a rod), the
drift towards the poles, the neighbours' field that is left out."""
import argparse
import math

import numpy as np
from scipy.integrate import solve_ivp
from scipy.special import ellipj, ellipk

from emag import MU0, Block, Path, Sum, Uniform, turns
from s29_earth import elements

RHO, G = 7850.0, 9.81
SITES = {"Moscow": (55.75, 37.62), "Nicosia": (35.17, 33.36)}


def demag(q):
    """(N_a, N_b) of a prolate ellipsoid of aspect ratio q."""
    if q == 1:
        return 1 / 3, 1 / 3
    r = math.sqrt(q * q - 1)
    Na = (q / r * math.log(q + r) - 1) / (q * q - 1)
    return Na, (1 - Na) / 2


def threshold(l, q, mu):
    """The smallest B (T) that turns a filing of length l without taps (at 45 deg, the most favourable angle)."""
    Na, Nb = demag(q)
    return math.sqrt(mu * RHO * G * l / 4 * 2 * MU0 / (1 / Na - 1 / Nb))


def rate(B, l, q):
    """The small-swing rate (1/s) of a free filing in B."""
    Na, Nb = demag(q)
    I_V = RHO * l * l * (1 + 1 / q ** 2) / 20
    return np.sqrt(B * B / MU0 * (1 / Na - 1 / Nb) / I_V)


def tap(theta, w, t):
    """The angle from B after one free hop of duration t from rest: theta'' = -(w^2/2) sin 2 theta, i.e. a pendulum in
    2 theta: sin(theta) = k cd(w t, k), k = sin(theta0) (closed form)."""
    k = np.sin(theta)
    sn, cn, dn, _ = ellipj(w * t, k * k)
    return np.arcsin(np.clip(k * cn / dn, -1, 1))


def slide(th, B, l, q, mu):
    """The overdamped slide on the card to the edge of the sticking zone |sin 2 theta| <= (B_c/B)^2."""
    a = 0.5 * np.arcsin(np.minimum((threshold(l, q, mu) / np.maximum(B, 1e-12)) ** 2, 1.0))
    return np.where((np.abs(th) > a) & (np.abs(th) < math.pi / 2 - a), np.sign(th) * a, th)


def spun(th, w, t, spin, rng, m=60):
    """The same hop when the tap also gives each rod a random rate of rms ``spin`` (rad/s): leapfrog, m steps."""
    v, h = spin * rng.standard_normal(np.shape(th)), t / m
    for _ in range(m):
        v = v - 0.25 * h * w * w * np.sin(2 * th)
        th = th + h * v
        v = v - 0.25 * h * w * w * np.sin(2 * th)
    return (th + math.pi / 2) % math.pi - math.pi / 2


def order(B, l, q, mu, taps, hop, n=2000, seed=2, spin=0.0):
    """<cos 2 theta> of n filings thrown at random on a place of field B: the slide without taps, then the taps (after
    each landing it slides again)."""
    rng = np.random.default_rng(seed)
    th = slide(rng.uniform(-math.pi / 2, math.pi / 2, n), B, l, q, mu)
    w = rate(B, l, q)
    for _ in range(taps):
        th = slide(spun(th, w, hop, spin, rng) if spin else tap(th, w, hop), B, l, q, mu)
    return float(np.mean(np.cos(2 * th)))


def radius(I, l=1e-3, q=4, mu=0.3, taps=30, hop=0.02, spin=0.0):
    """The radius (mm) round a long wire where the order falls to 1/2."""
    rr = np.geomspace(2e-3, 0.3, 90)
    o = np.array([order(MU0 * I / (2 * math.pi * r), l, q, mu, taps, hop, spin=spin) for r in rr])
    return 1e3 * float(rr[np.nonzero(o < 0.5)[0][0]])


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    H = {k: elements(*v, 150.0, 2026.0)["H"] * 1e-9 for k, v in SITES.items()}
    print("(1) small compasses on the card round a vertical wire: the largest angle between the needle and the wire's own circle, deg")
    R = (0.02, 0.03, 0.05, 0.055, 0.08)
    phi = np.linspace(0, 2 * math.pi, 1441)[:-1]
    rigs = (("a long wire and the Earth", None), ("40 cm above and below, no leads", 0), ("leads 0.5 m to the east", (.5, 0)), ("leads 0.5 m to the west", (-.5, 0)),
            ("leads 0.5 m to the south", (0, -.5)), ("leads 1 m to the east", (1., 0)))
    for site, h in H.items():
        for I in (5.0, 10.0, 20.0):
            print(f"  {site} {I:.0f} A (the long wire's field equals the Earth's at r = {1e2 * MU0 * I / (2 * math.pi * h):.1f} cm)")
            for nm, o in rigs if I == 5.0 and site == "Moscow" else rigs[:1]:
                row = []
                for r in R:
                    X = np.stack([r * np.cos(phi), r * np.sin(phi), 0 * phi], -1)
                    t = np.stack([-np.sin(phi), np.cos(phi)], -1)
                    if o is None:
                        B = MU0 * I / (2 * math.pi * r) * t
                    elif o == 0:
                        B = Path([[0, 0, -.4], [0, 0, .4]], I).B(X)[:, :2]
                    else:
                        B = Path([[0, 0, -.4], [0, 0, .4], [*o, .4], [*o, -.4]], I, closed=True).B(X)[:, :2]
                    B = B + [0, h]
                    c = np.sum(t * B, -1) / np.linalg.norm(B, axis=-1)
                    row.append(math.degrees(math.acos(np.clip(c.min(), -1, 1))))
                print(f"    {nm:34s} " + "  ".join(f"r {1e2 * r:3.1f} cm {x:6.1f}" for r, x in zip(R, row)))
    print("  by hand, a long wire: asin(H/B) at 5 cm, 5 A, Moscow " + f"{math.degrees(math.asin(H['Moscow'] / (MU0 * 5 / (2 * math.pi * .05)))):.1f}")

    print("\n(2) filings: the smallest B that turns one without taps, mT")
    for l in (0.5e-3, 1e-3, 2e-3):
        print(f"  length {1e3 * l:.1f} mm: " + "  ".join(f"aspect {q} mu {mu}: {1e3 * threshold(l, q, mu):.2f}" for q in (3, 4, 8) for mu in (0.2, 0.3, 0.5)))

    print("\n(3) checks: one hop by the closed form against DOP853; the demagnetising factors' sum")
    w, t = rate(0.4e-3, 1e-3, 4), 0.02
    s = solve_ivp(lambda _, y: [y[1], -0.5 * w * w * math.sin(2 * y[0])], (0, t), [1.2, 0], method="DOP853", rtol=1e-12, atol=1e-14)
    print(f"  {float(tap(np.array([1.2]), w, t)[0]):.10f} {s.y[0, -1]:.10f} rad; quarter period K(k)/w {1e3 * ellipk(math.sin(1.2) ** 2) / w:.2f} ms;"
          f" N {demag(4)[0]:.5f} + 2 x {demag(4)[1]:.5f}")

    print("\n(4) order <cos 2 theta> round a long wire: filings 1 mm, aspect 4, mu 0.3; hop 20 ms (0.49 mm high)")
    for I in (5.0, 10.0, 20.0):
        for taps in (0, 10, 30, 100):
            row = [order(MU0 * I / (2 * math.pi * r), 1e-3, 4, 0.3, taps, 0.02) for r in (.003, .005, .01, .02, .03, .05)]
            print(f"  {I:4.0f} A, {taps:3d} taps: " + "  ".join(f"{1e3 * r:3.0f} mm {x:5.2f}" for r, x in zip((.003, .005, .01, .02, .03, .05), row)))
    print("  the radius (mm) where the order falls to 1/2 after 30 taps, at 5 / 10 / 20 A:")
    for nm, kw in (("1 mm, 4 : 1, mu 0.3; hop 20 ms (0.49 mm high); a tap gives no turn", {}), ("0.5 mm, 3 : 1", dict(l=.5e-3, q=3)), ("2 mm, 8 : 1", dict(l=2e-3, q=8)),
                   ("hop 10 ms (0.12 mm high)", dict(hop=.01)), ("hop 40 ms (1.96 mm high)", dict(hop=.04)), ("a tap turns the rods at 10 rad/s rms", dict(spin=10.)),
                   ("20 rad/s", dict(spin=20.)), ("50 rad/s", dict(spin=50.))):
        print(f"    {nm:70s} " + " / ".join(f"{radius(I, **kw):.0f}" for I in (5., 10., 20.)), flush=True)
    print(f"  the rate that a blow at a 1 mm rod's end gives with the hop's take-off speed {G * .01:.3f} m/s: 6 v/l = {6 * G * .01 / 1e-3:.0f} rad/s")
    print("  the leapfrog of a turned rod with no turn against the closed form, order at 20 mm, 20 A, 30 taps: "
          f"{order(2e-4, 1e-3, 4, .3, 30, .02, spin=1e-9):.6f} / {order(2e-4, 1e-3, 4, .3, 30, .02):.6f}")
    print(f"  the Earth's field alone (Moscow), 100 taps: {order(H['Moscow'], 1e-3, 4, 0.3, 100, 0.02):.3f}")

    print("\n(5) LD's coil 516 242 (30 turns, 80 mm) 15 cm long at 20 A, card through its axis: B (mT) and order (30 taps)")
    zs = (np.arange(30) - 14.5) * 0.15 / 30
    coil = turns(0.04, zs, 20.0)
    for nm, p in (("centre", (0, 0, 0)), ("end, on the axis", (0, 0, .075)), ("5 cm beyond the end", (0, 0, .125)), ("outside, r 6 cm, middle", (.06, 0, 0)),
                  ("outside, r 6 cm, end", (.06, 0, .075))):
        b = float(np.linalg.norm(coil.B(np.array(p, float))))
        print(f"  {nm:26s} {1e3 * b:6.3f} mT, order {order(b, 1e-3, 4, 0.3, 30, 0.02):.2f}")

    print("\n(6) near a bar magnet the filings also slide: V/(mu0 N_a) grad(B^2/2) against mu rho V g")
    Na, _ = demag(4)
    crit = 0.3 * RHO * G * MU0 * Na
    print(f"  threshold grad(B^2/2) = {crit:.2e} T^2/m; the rod saturates (2.15 T) at B = {2.15 * Na:.3f} T")
    bar = Block((0.0075, 0.003, 0.03), 0.9, axes=np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float))
    for z in (0.006,):                                       # the card 3 mm over the bar's top (half thickness 3 mm)
        for nm, u in (("beyond the pole, along the axis", (1, 0)), ("abreast of the middle", (0, 1))):
            out = []
            for d in (0.01, 0.02, 0.03, 0.05, 0.08):
                x = np.array([0.03 + d, 0, z]) if u[0] else np.array([0, 0.0075 + d, z])
                e = 1e-5
                g = [(np.sum(bar.B(x + e * v) ** 2) - np.sum(bar.B(x - e * v) ** 2)) / (4 * e) for v in np.eye(3)[:2]]
                out.append(f"{1e2 * d:.0f} cm {np.hypot(*g) / crit:8.2f}")
            print(f"  J 0.9 T, 60 x 15 x 6 mm, {nm}: ratio to the threshold " + ", ".join(out))
    a = lambda ratio: ratio * 0.3 * G
    print(f"  a tap's drift at the threshold: a t^2/2 = {1e3 * 0.5 * a(1) * 0.02 ** 2:.2f} mm")

    print("\n(7) what is left out: a neighbour's field over the local one, end to end at the distance d")
    V = math.pi / 6 * 1e-3 * (0.25e-3) ** 2
    print("  " + ", ".join(f"d {1e3 * d:.1f} mm {2 * V / (4 * math.pi * Na * d ** 3):.3f}" for d in (1e-3, 1.5e-3, 2e-3, 3e-3)))
    print("  two filings end to end pull each other against friction (point dipoles 3 mu0 m^2/(2 pi d^4) = mu rho V g) from B = "
          + ", ".join(f"d {1e3 * d:.1f} mm {1e3 * MU0 * Na / V * math.sqrt(2 * math.pi * d ** 4 * 0.3 * RHO * V * G / (3 * MU0)):.1f} mT"
                      for d in (1e-3, 1.25e-3, 1.5e-3, 2e-3)) + ": below it no chains without taps")
    print("\n(8) the drawing of field lines round a long wire: equal steps of A_z are radii in a geometric series; 9 lines "
          f"from 5 mm to 80 mm: ratio {(16) ** (1 / 8):.4f}")
    # with the Earth's field the lines are the level lines of A_z = -(mu0 I/2 pi) ln r - H x (H along +y): B = (dA/dy, -dA/dx)
    I, h, e = 5.0, H["Moscow"], 1e-6
    A = lambda x, y: -MU0 * I / (4 * math.pi) * np.log(x * x + y * y) - h * x
    rng = np.random.default_rng(4)
    x, y = rng.uniform(-.09, .09, 500), rng.uniform(-.06, .06, 500)
    Bn = np.stack([(A(x, y + e) - A(x, y - e)) / (2 * e), -(A(x + e, y) - A(x - e, y)) / (2 * e)], -1)
    r2 = x * x + y * y
    Bt = np.stack([-MU0 * I / (2 * math.pi) * y / r2, MU0 * I / (2 * math.pi) * x / r2 + h], -1)
    print(f"  with the Earth's field: level lines of A_z = -(mu0 I/2 pi) ln r - H x; curl A against B at 500 places: {np.max(np.linalg.norm(Bn - Bt, axis=1) / np.linalg.norm(Bt, axis=1)):.1e}; "
          f"B = 0 at {1e3 * MU0 * I / (2 * math.pi * h):.1f} mm west of the wire (5 A up, Moscow)")
    # a cylinder magnet's lines at equal flux steps in the section: spacing ~ 1/(2 pi r B), not 1/B
    from emag import cylinder_magnet, gl
    cyl = cylinder_magnet(0.0075, 0.03, 1.3)
    for r in (0.015, 0.03, 0.045):
        b = abs(cyl.B(np.array([r, 0, 0.0]))[2])
        print(f"  cylinder 15 x 30 mm, mid-plane r {1e3 * r:.0f} mm: B {1e3 * b:.3f} mT, equal-flux lines per mm ~ 2 pi r B = "
              f"{2 * math.pi * r * b * 1e-3:.3e} Wb/mm: relative to r 15 mm B {b / abs(cyl.B(np.array([.015, 0, 0.0]))[2]):.4f}, "
              f"density {r * b / (.015 * abs(cyl.B(np.array([.015, 0, 0.0]))[2])):.4f}")


if __name__ == "__main__":
    main()
