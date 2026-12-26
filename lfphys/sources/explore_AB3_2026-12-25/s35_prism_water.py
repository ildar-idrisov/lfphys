# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S35 design prototype: a right-angle prism as a mirror (LD 465 47: crown glass, legs 40 mm; LD 459 46: acrylic) in the
air and with water behind its long face, against an aluminium mirror; water in a tank: the apparent depth seen from the
air (tangential and sagittal images) and the window seen from under the water. The engine's ``prism``, ``trace_scene``,
``Coating``; second methods: closed forms."""
import argparse
import dataclasses
import math

import numpy as np

from lfphys.core.optics import interfaces
from lfphys.core.optics import rays as R
from s35_common import ACRYLIC, CROWN, LASER, WATER, fresnel_mean

deg, rad = math.degrees, math.radians


def right_prism(glass, leg=40.0, behind=None):
    """The right-angle prism with its right angle at the apex (+y) and its long face down (the plane y = const);
    ``behind``: the medium behind the long face."""
    s = R.prism(R.Pose(), 90.0, leg, leg, glass)
    if behind is not None:
        b = [i for i, x in enumerate(s) if x.name.endswith("base")][0]
        s[b] = dataclasses.replace(s[b], minus=behind) if s[b].minus is R.AIR else dataclasses.replace(s[b], plus=behind)
    return R.Scene(s)


def turn90(glass, tilt=0.0, lam=LASER, behind=None, leg=40.0):
    """A ray through one leg (at ``tilt`` from its normal), off the long face, out of the other leg: (share leaving by the
    second leg after one total/partial reflection, its deviation, share leaving through the long face, ledger)."""
    sc = right_prism(glass, leg, behind)
    s2 = math.sqrt(0.5)
    a = rad(-45.0 + tilt)                       # the first leg's inward normal is (0, -s2, s2) in (y, z)
    d = np.array([[0.0, math.sin(a), math.cos(a)]])
    nm = np.array([0.0, -s2, s2])
    face = [x for x in sc.surfaces if x.name.endswith("first")]
    c = face[0].pose.origin if face else -10 * nm
    r = R.trace_scene(sc, lam, c - 30 * d, d, floor=1e-7, max_events=40)
    esc = [i for i in range(len(r.surface)) if r.escaping[i]]
    best = max((i for i in esc if r.n_fresnel[i] == 1 and r.D[i] @ np.array([0, s2, s2]) > 0.5), key=lambda i: r.power0[i],
               default=None)
    led = r.ledger
    return (0.0 if best is None else float(r.power0[best]), None if best is None else deg(math.acos(float(r.D[best] @ d[0]))),
            led["escaped_in_medium"], led["balance"], r)


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    print("(R) the right-angle prism turns the light by 90° (635 nm, incidence on the long face 45°):")
    for nm, g in (("crown N-BK7", CROWN), ("acrylic", ACRYLIC)):
        n = g.n(LASER)
        p, dv, _, bal, _ = turn90(g)
        r0 = ((n - 1) / (n + 1)) ** 2
        thc = deg(math.asin(1 / n))
        print(f"      {nm}: {100 * p:.2f} % leaves turned by {dv:.3f}° (closed form (1 - R0)^2 = {100 * (1 - r0) ** 2:.2f} %), "
              f"balance {bal:.0e}; the critical angle {thc:.2f}°: total while the ray is tilted by less than "
              f"{deg(math.asin(n * math.sin(rad(45 - thc)))):.2f}° outside (towards the long face's normal)")
        s = []
        for t in (-8, -6, -5, -4, -3, 0, 4):
            s.append(f"{t:+d}°: {100 * turn90(g, tilt=t)[0]:.1f}")
        print("        share against the tilt: " + ", ".join(s) + " %")
        for lam in (440.0, 680.0):
            m = g.n(lam)
            print(f"        {lam:.0f} nm: critical {deg(math.asin(1 / m)):.2f}°, limit of the tilt "
                  f"{deg(math.asin(m * math.sin(rad(45) - math.asin(1 / m)))):.2f}°")
        # water behind
        w = WATER.n(LASER)
        pw = turn90(g, behind=WATER)
        print(f"        water behind the long face: critical {deg(math.asin(w / n)):.2f}°: reflected there "
              f"{100 * fresnel_mean(n, w, rad(45))[2]:.3f} %, leaves turned {100 * pw[0]:.3f} %, into the water "
              f"{100 * pw[2]:.1f} % (balance {pw[3]:.0e})")
    m = R.Material("al_rakic")
    N = complex(m.n(LASER), m.kappa(LASER))
    ra = [abs(interfaces.fresnel(1.0, N, rad(45), q)[0]) ** 2 for q in "sp"]
    print(f"      a bare aluminium mirror at 45°, 635 nm: s {100 * ra[0]:.1f}, p {100 * ra[1]:.1f}, mean {50 * sum(ra):.1f} %")
    # 180 deg
    sc = right_prism(CROWN)
    d = np.array([[0.0, 1.0, 0.0]])
    base = [x for x in sc.surfaces if x.name.endswith("base")][0].pose.origin
    for tilt in (0.0, 5.0):
        a = rad(tilt)
        d = np.array([[0.0, math.cos(a), math.sin(a)]])
        P = base + np.array([0, 0, 12.0]) - 30 * d[0]
        r = R.trace_scene(sc, LASER, P, d, floor=1e-7, max_events=40)
        k = [i for i in range(len(r.surface)) if r.escaping[i] and r.n_fresnel[i] == 2 and r.D[i, 1] < 0]
        k = max(k, key=lambda i: r.power0[i])
        print(f"      into the long face at {tilt:.0f}°: comes back with {100 * r.power0[k]:.1f} %, turned by "
              f"{deg(math.acos(float(np.clip(r.D[k] @ d[0], -1, 1)))):.3f}°, "
              f"{abs((r.P0[k] - base)[2] - 12.0):.1f} mm aside")

    print("(S) apparent depth: a point 100 mm under the water (589 nm), seen at the angle theta from the vertical")
    n = WATER.n(589.0)
    print(f"      n = {n:.4f}; straight down H/n = {100 / n:.2f} mm")
    e = 0.0
    for th in (0.05, 15.0, 30.0, 45.0, 60.0, 75.0):
        t = rad(th)
        g = math.asin(math.sin(t) / n)
        # rays by the engine: the surface z = 0 (water below), the point at z = -100
        srf = R.PosedSurface(R.Quadric(), R.Pose((0, 0, 0), (0, 0, 1), (0, 1, 0)), R.Circle(2000.0), "refract", WATER, R.AIR)
        s2 = R.Scene([srf], R.AIR)
        h = 1e-4
        D = np.array([[math.sin(g + x), 0, math.cos(g + x)] for x in (-h, h)] + [[math.sin(g) * math.cos(h), math.sin(g) * math.sin(h), math.cos(g)],
                     [math.sin(g) * math.cos(h), -math.sin(g) * math.sin(h), math.cos(g)]])
        r = R.trace_scene(s2, 589.0, np.repeat([[0.0, 0, -100.0]], 4, 0), D, medium=WATER, split=False)
        k = np.flatnonzero(r.escaping & (r.D[:, 2] > 0))
        k = k[np.argsort(r.origin[k])]
        # tangential: the crossing of rays 0 and 1 in the x-z plane; sagittal: where rays 2 and 3 cross (x, z)
        P, V = r.P0[k], r.D[k]
        M = np.array([[V[0, 0], -V[1, 0]], [V[0, 2], -V[1, 2]]])
        q = np.linalg.solve(M, np.array([P[1, 0] - P[0, 0], P[1, 2] - P[0, 2]]))
        tx, tz = P[0, 0] + q[0] * V[0, 0], P[0, 2] + q[0] * V[0, 2]
        sq = -P[2, 1] / V[2, 1]
        sx, sz = P[2, 0] + sq * V[2, 0], P[2, 2] + sq * V[2, 2]
        ct = 100 * math.cos(t) ** 3 / (n * math.cos(g) ** 3)
        cs = 100 * math.tan(g) / math.tan(t)
        cx = 100 * (math.tan(g) - math.cos(t) ** 2 * math.sin(t) / (n * math.cos(g) ** 3))
        e = max(e, abs(-tz - ct), abs(-sz - cs), abs(tx - cx), abs(sx))
        print(f"      {th:4.0f}°: up-down (tangential) image {-tz:6.2f} mm deep, {tx:6.2f} mm nearer the eye's side; sideways "
              f"(sagittal) {-sz:6.2f} mm deep over the point; closed forms {ct:6.2f}, {cx:6.2f}, {cs:6.2f}")
    print(f"      largest difference from the closed forms: {e:.1e} mm")
    print("(S1) the image for two pupils 65 mm apart at the distance L from the place where the light leaves the water (the lines of the two")
    print("     rays continued back to their crossing), H = 100 mm; one above the other: depth, nearer; side by side: depth over the point")

    def leaves(px, pz):
        """The horizontal place where the ray from (0, -100) to a pupil at (px, pz) leaves the water (Snell), by bisection."""
        lo, hi = 0.0, px
        for _ in range(80):
            m = 0.5 * (lo + hi)
            lo, hi = (m, hi) if n * m / math.hypot(m, 100.0) < (px - m) / math.hypot(px - m, pz) else (lo, m)
        return 0.5 * (lo + hi)
    for L in (250.0, 500.0, 1000.0, 1e6):
        row = []
        for th in (20.0, 45.0, 60.0):
            t = rad(th)
            x0 = 100 * math.tan(math.asin(math.sin(t) / n))
            c, u = np.array([x0 + L * math.sin(t), L * math.cos(t)]), np.array([math.cos(t), -math.sin(t)])
            q = [c + s * 32.5 * u for s in (-1, 1)]
            x = [leaves(*p) for p in q]
            m = [(p[0] - y) / p[1] for p, y in zip(q, x)]       # dx/dz of the two rays in the air
            z = -(x[1] - x[0]) / (m[1] - m[0])
            # side by side: both rays make one angle with the vertical; their lines cross over the point
            rr = math.hypot(c[0], 32.5)
            y = leaves(rr, c[1])
            row.append(f"{th:.0f}°: {-z:.1f}, {x[0] + m[0] * z:.1f}; {y * c[1] / (rr - y):.1f}")
        print(f"      L = {L:g} mm: " + " | ".join(row))
    nc = CROWN.n(589.0)
    print(f"(S3) a mark under a glass block 50 mm deep (N-BK7 for Eisco's unnamed optical glass, n = {nc:.4f}): from straight above {50 / nc:.2f} mm; "
          + "; ".join(f"{th:.0f}°: one above the other {50 * math.cos(rad(th)) ** 3 / (nc * math.cos(math.asin(math.sin(rad(th)) / nc)) ** 3):.1f} mm, "
                      f"side by side {50 * math.tan(math.asin(math.sin(rad(th)) / nc)) / math.tan(rad(th)):.1f} mm" for th in (45.0, 60.0))
          + f"; h read ±1 mm: n ±{nc * nc / 50 / math.sqrt(3):.3f} (one standard deviation, uniform)")
    print("(S2) reading n from the depth: H = 100 mm, h read ±1 mm: n = H/h ±" f"{n * n / 100 / math.sqrt(3):.3f} (one standard deviation, uniform); a small angle of "
          f"view of 10° instead of 0° changes h by {100 * math.tan(math.asin(math.sin(rad(10)) / n)) / math.tan(rad(10)) - 100 / n:.2f} mm (sagittal)")
    print("(T) from under the water: the window's half-angle " f"{deg(math.asin(1 / n)):.2f}° (440 nm "
          f"{deg(math.asin(1 / WATER.n(440))):.2f}°, 680 nm {deg(math.asin(1 / WATER.n(680))):.2f}°); its radius for an eye "
          f"300 mm deep {300 * math.tan(math.asin(1 / n)):.0f} mm")
    for a in (0, 30, 45, 48, 48.5, 49, 60):
        print(f"      a ray from below at {a}°: out {100 * (1 - fresnel_mean(n, 1.0, rad(a))[2]):5.1f} %"
              + (f" at {deg(math.asin(n * math.sin(rad(a)))):.1f}°" if n * math.sin(rad(a)) < 1 else " (total reflection)"))
    # a wall between: glass-walled tank, the ray water -> acrylic -> air has the water-air critical angle
    m = ACRYLIC.n(589.0)
    print(f"      through an acrylic wall the limit is the same: sin = 1/n_water; in the wall "
          f"{deg(math.asin(1 / m)):.2f}°, in the water {deg(math.asin(m * (1 / m) / n)):.2f}°")


if __name__ == "__main__":
    main()
