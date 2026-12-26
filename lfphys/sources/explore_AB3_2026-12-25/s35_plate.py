# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S35 design prototype: the lab «Измерение показателя преломления стекла» with a plate with parallel faces 30 mm apart
(LD's trapezoidal body 459 44 of acrylic, 60/45 x 30 mm) or 50 mm apart (Eisco's block PH0566B of optical glass, 75 x 50
x 18 mm; N-BK7 stands in for the glass it does not name): the lateral shift, the index from the ray drawn on paper with
a ruler (chords) and with a protractor, the errors of reading, and the wrong ways (the outline drawn wide of the block,
the block moved or turned after the outline was drawn, angles counted from the face, pins off the ray). The rays are the engine's
(``trace_scene`` through ``plate``); second methods: the closed forms."""
import argparse
import math

import numpy as np

from lfphys.core.optics import rays as R
from s35_common import ACRYLIC, CROWN

deg, rad = math.degrees, math.radians
T = 30.0


def through(alpha, lam=589.0, glass=ACRYLIC, t=T):
    """The points and directions of a ray crossing the plate at x = 0: (exit point, exit direction, shares)."""
    sc = R.Scene(R.plate(R.Pose(), t, 200.0, glass))
    a = rad(alpha)
    d = np.array([[math.sin(a), 0.0, math.cos(a)]])
    r = R.trace_scene(sc, lam, -40 * d, d, floor=1e-5)
    k = [i for i in range(len(r.surface)) if r.escaping[i] and r.n_fresnel[i] == 0][0]
    refl = [i for i in range(len(r.surface)) if r.escaping[i] and r.D[i, 2] < 0]
    return r.P0[k], r.D[k], float(r.power0[k]), [float(r.power0[i]) for i in refl], r.ledger["balance"]


def drawn(alpha, n, t=T, gap=0.0, dy=0.0, turn=0.0):
    """What the paper gives. The outline's two lines are drawn at z = -gap and z = t + gap; the block then stands moved
    by ``dy`` along the normal, or turned by ``turn`` degrees about the point where the ray enters. The drawn refracted
    ray joins the points where the two outer rays cross the outline's lines. Returns gamma as drawn (deg)."""
    a, p = rad(alpha), rad(turn)
    inside = p + math.asin(math.sin(a - p) / n)              # the true ray in the block, from the outline's normal
    L = t / math.cos(inside - p)
    X = np.array([L * math.sin(inside), dy + L * math.cos(inside)])            # it enters at (0, dy)
    x1 = (-gap - dy) * math.tan(a)
    x2 = X[0] + (t + gap - X[1]) * math.tan(a)
    return deg(math.atan2(x2 - x1, t + 2 * gap))


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    n = ACRYLIC.n(589.0)
    rng = np.random.default_rng(5)
    print(f"(H) the plate 30 mm, acrylic n(589) = {n:.4f}: alpha: gamma, the ray inside, the shift by the engine and by "
          "t sin(alpha - gamma)/cos(gamma); the light: through, off the first face, off the second")
    e = 0.0
    for a in (10, 20, 30, 40, 50, 60, 70, 80):
        X, u, p, rf, bal = through(a)
        g = math.asin(math.sin(rad(a)) / n)
        d0 = np.array([math.sin(rad(a)), 0, math.cos(rad(a))])
        sh = abs(X[0] * d0[2] - X[2] * d0[0])
        cf = T * math.sin(rad(a) - g) / math.cos(g)
        e = max(e, abs(sh - cf), abs(deg(math.acos(min(1, u @ d0)))) if u @ d0 < 1 else 0)
        print(f"      {a:2d}°: {deg(g):6.3f}°, {T / math.cos(g):6.2f} mm, {sh:6.3f} mm ({cf:.3f}); {100 * p:.1f} %, "
              + ", ".join(f"{100 * x:.1f} %" for x in rf[:2]))
    print(f"      largest difference of the shift (mm) and of the direction (°): {e:.1e}")
    X4, X6 = (through(60, lam=x)[0][0] for x in (440.0, 680.0))
    print(f"      at 60° the blue (440) and the red (680) leave {abs(X4 - X6):.2f} mm apart on the face, parallel: "
          f"{abs(X4 - X6) * math.cos(rad(60)):.2f} mm across the ray")

    print("(H2) the index from the drawing at one angle, the reading errors (uniform): a ruler ±0.5 mm on chords of a")
    print("     circle of 40 mm about the entry point (a half division), a protractor ±0.5° on both angles; 20000 draws")
    for a in (10, 20, 30, 40, 50, 60, 70):
        g = math.asin(math.sin(rad(a)) / n)
        l1, l2 = 40 * math.sin(rad(a)), 40 * math.sin(g)
        U = rng.uniform(-0.5, 0.5, (4, 20000))
        r = (l1 + U[0]) / (l2 + U[1])
        p = np.sin(np.radians(a + U[2])) / np.sin(g + np.radians(U[3]))
        lin = n * math.hypot(0.5 / l1, 0.5 / l2) / math.sqrt(3)
        shift = T * math.sin(rad(a) - g) / math.cos(g)
        ds = shift + rng.uniform(-0.5, 0.5, 20000)
        # n from the shift: tan g = tan a - d/(t cos a)
        gg = np.arctan(math.tan(rad(a)) - ds / (T * math.cos(rad(a))))
        nn = math.sin(rad(a)) / np.sin(gg)
        nn = nn[(gg > 0) & np.isfinite(nn)]
        print(f"      {a:2d}°: chords {l1:.1f} and {l2:.1f} mm: n = {r.mean():.3f} ± {r.std():.3f} (linear {lin:.3f}); "
              f"protractor {p.mean():.3f} ± {p.std():.3f}; from the shift {shift:.1f} mm ±0.5: {np.median(nn):.3f} ± {nn.std():.3f}")
    ks = []
    for _ in range(4000):
        al = np.arange(20, 71, 10.0)
        g = np.arcsin(np.sin(np.radians(al)) / n)
        x = 40 * np.sin(g) + rng.uniform(-0.5, 0.5, len(al))
        y = 40 * np.sin(np.radians(al)) + rng.uniform(-0.5, 0.5, len(al))
        ks.append((x @ y) / (x @ x))
    print(f"      the slope over six angles 20°…70° with the ruler: n = {np.mean(ks):.4f} ± {np.std(ks):.4f}")

    print("(H3) wrong ways: n at 30° / 45° / 60° / 70° (true " f"{n:.3f})")
    ways = {"the outline drawn 0.5 mm wide of both faces (the pencil's line)": dict(gap=0.5),
            "the outline 1 mm wide of both faces": dict(gap=1.0),
            "the block moved 3 mm along the normal after the outline": dict(dy=3.0),
            "the block turned by +2° after the outline": dict(turn=2.0),
            "the block turned by -2° after the outline": dict(turn=-2.0)}
    for nm, kw in ways.items():
        v = [math.sin(rad(a)) / math.sin(rad(drawn(a, n, **kw))) for a in (30, 45, 60, 70)]
        print(f"      {nm}: " + " / ".join(f"{x:.3f}" for x in v))
    v = [math.cos(rad(a)) / math.cos(math.asin(math.sin(rad(a)) / n)) for a in (30, 45, 60, 70)]
    print("      angles counted from the face: " + " / ".join(f"{x:.3f}" for x in v))
    v = [a / deg(math.asin(math.sin(rad(a)) / n)) for a in (30, 45, 60, 70)]
    print("      the ratio of the angles: " + " / ".join(f"{x:.3f}" for x in v))
    print("      check, gap 1 mm: tan(gamma') = (t tan g + 2 w tan a)/(t + 2 w): "
          f"{deg(math.atan((T * math.tan(math.asin(math.sin(rad(60)) / n)) + 2 * math.tan(rad(60))) / (T + 2))):.4f}° / "
          f"{drawn(60, n, gap=1.0):.4f}°")
    print("(H4) four pins, two before the block and two behind it, 50 mm apart in each pair, each set within ±0.3 mm (uniform) of the")
    print(f"     ray (a pin 0.6 mm thick): n at 60° by the distance of the nearer pin from its face; the lines through the pins turn by "
          f"±{deg(0.3 / math.sqrt(3) * math.sqrt(2) / 50):.2f}° (one standard deviation)")
    for near in (0.0, 10.0, 25.0, 50.0):
        a = rad(60)
        g = math.asin(math.sin(a) / n)
        o = rng.uniform(-0.3, 0.3, (4, 40000))                 # the far and the near pin before, the near and the far one behind
        a1 = a + (o[1] - o[0]) / 50
        x1 = (o[1] + (o[1] - o[0]) / 50 * near) / math.cos(a)  # the drawn entry and exit points on the faces
        x2 = T * math.tan(g) + (o[2] - (o[3] - o[2]) / 50 * near) / math.cos(a)
        q = np.sin(a1) / np.sin(np.arctan((x2 - x1) / T))
        print(f"      the nearer pin {near:.0f} mm from the face: n = {q.mean():.3f} ± {q.std():.3f}")
    nc, tc = CROWN.n(589.0), 50.0
    print(f"(H5) the glass block, 50 mm between the faces, N-BK7 n(589) = {nc:.4f}: the shift at 30°, 60°: "
          + ", ".join(f"{tc * math.sin(rad(a) - math.asin(math.sin(rad(a)) / nc)) / math.cos(math.asin(math.sin(rad(a)) / nc)):.1f} mm" for a in (30, 60)))
    e = 0.0
    for a in (30, 60):
        X, u, p, rf, bal = through(a, glass=CROWN, t=tc)
        cf = tc * math.sin(rad(a) - math.asin(math.sin(rad(a)) / nc)) / math.cos(math.asin(math.sin(rad(a)) / nc))
        e = max(e, abs(abs(X[0] * math.cos(rad(a)) - X[2] * math.sin(rad(a))) - cf))
    print(f"      the engine's shift against the closed form: {e:.1e} mm")
    for nm, kw in (("true outline", {}), ) + tuple(ways.items()):
        v = [math.sin(rad(a)) / math.sin(rad(drawn(a, nc, t=tc, **kw))) for a in (30, 45, 60, 70)]
        print(f"      {nm}: n at 30° / 45° / 60° / 70° " + " / ".join(f"{x:.3f}" for x in v))
    for a in (30, 60):
        g = math.asin(math.sin(rad(a)) / nc)
        U = rng.uniform(-0.5, 0.5, (5, 40000))
        c = (40 * math.sin(rad(a)) + U[0]) / (40 * math.sin(g) + U[1])
        p = np.sin(np.radians(a + U[2])) / np.sin(g + np.radians(U[3]))
        d = tc * math.sin(rad(a) - g) / math.cos(g) + U[4]
        q = math.sin(rad(a)) / np.sin(np.arctan(math.tan(rad(a)) - d / (tc * math.cos(rad(a)))))
        print(f"      {a}°: chords ±{c.std():.3f}, protractor ±{p.std():.3f}, the shift ±{q.std():.3f}")
    print("(H6) errors of the drawn angle of refraction of 1.6° RMS (PASCO's Table 4.1, s35_disc (C2)), acrylic: "
          + ", ".join(f"{a}°: n ±{np.std(math.sin(rad(a)) / np.sin(math.asin(math.sin(rad(a)) / n) + np.radians(rng.normal(0, 1.6, 40000)))):.3f}" for a in (30, 60)))


if __name__ == "__main__":
    main()
