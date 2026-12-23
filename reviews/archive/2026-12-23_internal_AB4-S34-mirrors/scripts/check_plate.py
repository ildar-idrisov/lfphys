# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review AB4-S34: Lab part 2 (the glass plate and the second candle) by my own 2-D tracer (no engine import).

The plate's front face at z = 0, its back at z = t, soda-lime glass n = 1.5246425 at 560 nm (Rubin's formula); the
flame at (0, −a), the wick at (0, b); two eyes 400 mm from the origin at θ from the normal, ±32.5 mm across the line of
sight (as ``candle.eyes``). Each eye's ray of each path (the front face's reflection, the back face's, the wick through
the plate) by bisection on the launch angle; the parallax is the change of (image − wick) direction from eye to eye;
the wick's place without parallax by bisection on b. Also the paraxial references: the wick appears nearer by
t (1 − 1/n) at normal view; the back image at a + 2t/n; so b₀ ≈ a + t (1 − 1/n) (front) and a + t + t/n (back).
"""
import argparse
import math

import numpy as np

N = 1.5246425


def refract(d, nrm, n1, n2):
    ci = -(d @ nrm)
    if ci < 0:
        nrm, ci = -nrm, -ci
    r = n1 / n2
    k = 1 - r * r * (1 - ci * ci)
    return r * d + (r * ci - math.sqrt(k)) * nrm


def path_end(src, phi, path, t):
    """The last point and direction of a ray from src launched at phi (from +z, in x-z)."""
    d = np.array([math.sin(phi), math.cos(phi)])
    p = np.array(src, float)
    zn = np.array([0.0, 1.0])
    if path == "front":
        q = p + (0 - p[1]) / d[1] * d
        return q, np.array([d[0], -d[1]])
    if path == "back":
        q = p + (0 - p[1]) / d[1] * d
        d1 = refract(d, -zn, 1.0, N)
        q2 = q + (t - q[1]) / d1[1] * d1
        d2 = np.array([d1[0], -d1[1]])
        q3 = q2 + (0 - q2[1]) / d2[1] * d2
        return q3, refract(d2, zn, N, 1.0)
    # the wick at z = b > t shining towards −z
    q = p + (t - p[1]) / d[1] * d
    d1 = refract(d, zn, 1.0, N)
    q2 = q + (0 - q[1]) / d1[1] * d1
    return q2, refract(d1, zn, N, 1.0)


def aim(src, eye, path, t):
    def miss(phi):
        q, d = path_end(src, phi, path, t)
        v = eye - q
        return d[1] * v[0] - d[0] * v[1], d
    base = math.atan2(eye[0] - src[0], eye[1] - src[1]) if path == "wick" else math.atan2(-src[0], -src[1])
    if path != "wick":
        base = math.atan2(eye[0] / 2, abs(src[1]))  # towards the face between
    lo, hi = base - 0.6, base + 0.6
    ml = miss(lo)[0]
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        mm, d = miss(mid)
        if (mm > 0) == (ml > 0):
            lo, ml = mid, mm
        else:
            hi = mid
    return -miss(0.5 * (lo + hi))[1]


def eyes(theta):
    th = math.radians(theta)
    E0 = 400 * np.array([math.sin(th), -math.cos(th)])
    perp = np.array([math.cos(th), math.sin(th)])
    return [E0 - 32.5 * perp, E0 + 32.5 * perp]


def az(v):
    return math.atan2(v[0], v[1])


def parallax(t, a, b, theta, path):
    E = eyes(theta)
    dd = []
    for e in E:
        img = aim(np.array([0.0, -a]), e, path, t)
        wk = aim(np.array([0.0, b]), e, "wick", t)
        dd.append(az(img) - az(wk))
    return math.degrees(dd[1] - dd[0]) * 60


def b0(t, a, theta, path):
    lo, hi = a - 5, a + 25
    fl = parallax(t, a, lo, theta, path)
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        fm = parallax(t, a, mid, theta, path)
        if (fm > 0) == (fl > 0):
            lo, fl = mid, fm
        else:
            hi = mid
    return 0.5 * (lo + hi)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.parse_args()
    print("t, view | b0 front (README 100.7 for 2 mm 15°, 102.7 for 6 mm 30°) | b0 back (README 103.1 … 109.8) | "
          "paraxial a+t(1−1/n), a+t+t/n | b0 − t/2")
    for t in (2.0, 4.0, 6.0):
        for th in (15.0, 30.0):
            bf, bb = b0(t, 100.0, th, "front"), b0(t, 100.0, th, "back")
            print(f"  {t:g} mm, {th:g}° | {bf:.3f} | {bb:.3f} | {100 + t * (1 - 1 / N):.3f}, {100 + t + t / N:.3f} | "
                  f"{bf - t / 2:.3f}")


if __name__ == "__main__":
    main()
