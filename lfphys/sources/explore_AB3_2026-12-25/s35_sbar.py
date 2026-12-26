# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S35 design prototype: the S-shaped acrylic bar of a school kit (220 x 20 x 20 mm, Eisco PH0587; the radii of its arcs
are not printed: 60, 90 and 120 mm here, each arc turning by 60 degrees, straight ends to the length of 220 mm) in the
air and with water round its sides, by the engine's non-sequential trace with ``s35_shapes``' cylinder sectors: how much
of a ray box's parallel light comes out of the far end — the light that never left the bar and the light that left it and
came back through what surrounds it, told apart —, how much leaves through the sides, how many reflections; the whole end
lit, or a 2 mm light at one height. Second method: the conserved r cos(beta) of a ray in an arc gives the rays an arc's outer wall lets out."""
import argparse
import math

import numpy as np

import s35_shapes as S
from lfphys.core.optics import rays as R
from s35_common import ACRYLIC, LASER, WATER

deg, rad = math.degrees, math.radians
A, H, LEN = 10.0, 10.0, 220.0        # mm: half the thickness, half the height, the length along x


def bar(Rc, psi=60.0, side=R.AIR, length=LEN):
    """The bar's scene, its axis from (0, 0) along +x: a straight end, an arc to +z, an arc back, a straight end."""
    L1 = 0.5 * (length - 2 * Rc * math.sin(rad(psi)))
    if L1 < 1:
        raise ValueError("the arcs do not fit the length")
    g, out = ACRYLIC, []

    def u(f):
        return np.array([math.sin(rad(f)), 0.0, math.cos(rad(f))])

    def walls(x0, z0, x1):
        for s in (-1.0, 1.0):
            z = z0 + s * A
            out.append(R.flat_face([(x0, -H, z), (x1, -H, z), (x1, H, z), (x0, H, z)], (0, 0, -s), inside=g, outside=side,
                                   name=f"wall{s:+.0f}@{x0:.0f}"))

    def arc(C, f0, f1, nm):
        pose = R.Pose(tuple(C), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0))
        out.append(R.PosedSurface(S.CylinderPart(Rc + A, H, f0, f1), pose, None, "refract", g, side, name=nm + ":outer"))
        out.append(R.PosedSurface(S.CylinderPart(Rc - A, H, f0, f1), pose, None, "refract", side, g, name=nm + ":inner"))

    C1 = np.array([L1, 0.0, Rc])
    fe = 180.0 - psi
    C2 = C1 + 2 * Rc * u(fe)
    z2 = C2[2] + Rc
    walls(0.0, 0.0, L1)
    arc(C1, fe, 180.0, "arc1")
    arc(C2, 360.0 - psi, 360.0, "arc2")
    walls(length - L1, z2, length)
    for x, z, nx, nm in ((0.0, 0.0, 1.0, "in"), (length, z2, -1.0, "out")):
        out.append(R.flat_face([(x, -H, z - A), (x, H, z - A), (x, H, z + A), (x, -H, z + A)], (nx, 0, 0), inside=g,
                               outside=R.AIR, name=nm))
    return R.Scene(out), L1, C1


def light(sc, theta, n=401, floor=1e-5, width=2 * A, height=0.0):
    a = rad(theta)
    d = np.array([math.cos(a), 0.0, math.sin(a)])
    z = height + ((np.arange(n) + 0.5) / n - 0.5) * width
    P = np.stack([np.zeros(n), np.zeros(n), z], 1) - 5 * d
    r = R.trace_scene(sc, LASER, P, np.repeat(d[None], n, 0), floor=floor, max_events=200)
    ix = [i for i, s in enumerate(sc.surfaces) if s.name == "out"][0]
    # the light leaving by the far end: segments born by transmission at the far face, moving on in the air
    par = np.where(r.parent >= 0, r.surface[r.parent], -1)
    end = r.escaping & (par == ix) & (r.born == 1) & (r.D[:, 0] > 0)
    first = r.escaping & (par == [i for i, s in enumerate(sc.surfaces) if s.name == "in"][0])
    back = float(r.power0[first & (r.D[:, 0] < 0)].sum())
    tot = r.ledger["escaped"] + r.ledger["escaped_in_medium"]
    y = float(r.power0[end].sum())
    k = np.flatnonzero(end & (r.n_partial == 0))
    nref = np.average(r.n_fresnel[k], weights=r.power0[k]) if len(k) else float("nan")
    own = 0.0                                             # of y: the light whose every segment between the two ends is inside
    for i in np.flatnonzero(end):
        born = [b for _, b in r.path(int(i))]
        own += float(r.power0[i]) if born.count("transmit") == 2 else 0.0
    return y / n, back / n, (tot - y - back) / n, nref, r, own / n


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    n1, nw = ACRYLIC.n(LASER), WATER.n(LASER)
    print(f"acrylic n(635) = {n1:.4f}: a bar of half-thickness {A:.0f} mm keeps every ray that runs along its axis above "
          f"R = a (n+1)/(n-1) = {A * (n1 + 1) / (n1 - 1):.1f} mm in the air, a (n1+n2)/(n1-n2) = "
          f"{A * (n1 + nw) / (n1 - nw):.0f} mm in water")
    for side, nm in ((R.AIR, "air"), (WATER, "water round the sides, the ends dry")):
        print(f"-- in {nm}, the whole end (20 mm) lit: % out of the far end (of it never outside the bar) / out of the sides / back; reflections on the way")
        for Rc in (60.0, 90.0, 120.0):
            sc, L1, C1 = bar(Rc, side=side)
            row = []
            for th in (0, 10, 20, 30, 45, 60, 75):
                y, b, s, nr, r, own = light(sc, th)
                row.append(f"{th}°: {100 * y:.1f} ({100 * own:.1f})/{100 * s:.1f}/{100 * b:.1f}; {nr:.1f}")
                bal = r.ledger["balance"]
            print(f"   arcs of {Rc:.0f} mm (straight ends {L1:.0f} mm): " + " | ".join(row) + f"  [ledger {bal:.0e}, truncated "
                  f"{r.ledger['truncated']:.0e}, floor {100 * r.ledger['floor'] / r.ledger['launched']:.2f} %]")
    print("-- a 2 mm light instead, by the height at which it meets the end (its middle, mm; + towards the first arc's centre): % out of the")
    print("   far end (of it never outside the bar), arcs of 90 mm")
    for side, nm in ((R.AIR, "air"), (WATER, "water")):
        sc, L1, C1 = bar(90.0, side=side)
        for th in (0, 20, 45):
            row = []
            for h in (-9, -6, -3, 0, 3, 6, 9):
                q = light(sc, th, n=101, width=2.0, height=float(h))
                row.append(f"{h:+d}: {100 * q[0]:.1f} ({100 * q[5]:.1f})")
            print(f"   {nm}, {th}°: " + " | ".join(row))
    print("   the light in the middle of the end, by the arcs' radius (60 / 90 / 120 mm), at 0°: " + "; ".join(
        f"{nm} " + " / ".join(f"{100 * light(bar(Rc, side=side)[0], 0, n=101, width=2.0)[0]:.1f}" for Rc in (60.0, 90.0, 120.0))
        for side, nm in ((R.AIR, "air"), (WATER, "water"))))
    print("-- check: a ray in the first arc with r cos(beta) >= (R + a) n2/n1 is never let out by that arc; one below it, if")
    print("   it meets the outer wall, is: 2000 random rays started at the arc's beginning, the light let out in the arc")
    rng = np.random.default_rng(2)
    for side, n2 in ((R.AIR, 1.0), (WATER, nw)):
        sc, L1, C1 = bar(60.0, side=side)
        z = rng.uniform(-A, A, 2000)
        th = np.radians(rng.uniform(-50, 50, 2000))
        P = np.stack([np.full(2000, L1), 0 * z, z], 1)
        D = np.stack([np.cos(th), 0 * z, np.sin(th)], 1)
        r = R.trace_scene(sc, LASER, P, D, medium=ACRYLIC, floor=1e-6, max_events=60, split=False)
        outer = [i for i, s in enumerate(sc.surfaces) if s.name == "arc1:outer"][0]
        J = np.abs((P[:, 0] - C1[0]) * D[:, 2] - (P[:, 2] - C1[2]) * D[:, 0])
        hit1 = {}
        for i in np.flatnonzero(r.gen == 0):
            hit1[int(r.origin[i])] = int(r.surface[i])
        leak = {int(r.origin[i]) for i in np.flatnonzero(r.gen == 1) if r.born[i] == 1}
        ok = tot = 0
        for i in range(2000):
            if hit1[i] == outer:
                tot += 1
                ok += (i in leak) == (J[i] < (60.0 + A) * n2 / n1)
        print(f"   n2 = {n2:.3f}: of {tot} rays that meet the outer wall first {ok} agree with the closed form")
    sc, L1, C1 = bar(90.0)
    path = 2 * L1 + 2 * 90.0 * rad(60)
    print(f"-- the flash: the axis's length (arcs 90 mm) {path:.1f} mm, at the group index {ACRYLIC.group_index(LASER):.4f}: "
          f"{path * ACRYLIC.group_index(LASER) / 299.792458:.2f} ns")


if __name__ == "__main__":
    main()
