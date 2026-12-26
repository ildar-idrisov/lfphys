# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The Earth's magnetic field for the needle's bench: WMM2025 (NOAA/BGS, public domain; WMM.COF beside this script as
WMM2025.COF) synthesised from its printed Gauss coefficients in Schmidt semi-normalised harmonics on the WGS 84 ellipsoid,
checked against the model's own printed test values (WMM2025testvalues.pdf), then the horizontal component at two
schools."""
import argparse
import math
import os

import numpy as np

A_REF = 6371200.0                       # m, the geomagnetic reference radius
A_ELL, F_ELL = 6378137.0, 1 / 298.257223563
HERE = os.path.dirname(os.path.abspath(__file__))


def coefficients(path=os.path.join(HERE, "WMM2025.COF")):
    c = []
    with open(path) as fh:
        epoch = float(fh.readline().split()[0])
        for line in fh:
            p = line.split()
            if len(p) != 6 or p[0].startswith("999"):
                continue
            c.append((int(p[0]), int(p[1]), *map(float, p[2:])))
    return epoch, c


def wmm(lat, lon, height=0.0, year=2025.0, path=None):
    """(X north, Y east, Z down) in nT at a geodetic latitude and longitude (deg) and height above the ellipsoid (m)."""
    epoch, co = coefficients() if path is None else coefficients(path)
    dt = year - epoch
    phi, lam = math.radians(lat), math.radians(lon)
    e2 = F_ELL * (2 - F_ELL)
    N = A_ELL / math.sqrt(1 - e2 * math.sin(phi) ** 2)
    p = (N + height) * math.cos(phi)
    z = (N * (1 - e2) + height) * math.sin(phi)
    r = math.hypot(p, z)
    ps = math.asin(z / r)                                   # geocentric latitude
    ct, st = math.sin(ps), math.cos(ps)                     # cos, sin of the colatitude
    nmax = max(c[0] for c in co)
    # Schmidt semi-normalised P_n^m(cos θ) and dP/dθ by the standard recursions
    P = np.zeros((nmax + 1, nmax + 1))
    D = np.zeros_like(P)
    P[0, 0] = 1.0
    for n in range(1, nmax + 1):
        for m in range(n + 1):
            if n == m:
                k = 1.0 if n == 1 else math.sqrt((2 * n - 1) / (2 * n))
                P[n, n] = k * st * P[n - 1, n - 1]
                D[n, n] = k * (st * D[n - 1, n - 1] + ct * P[n - 1, n - 1])
            else:
                a = (2 * n - 1) / math.sqrt(n * n - m * m)
                b = math.sqrt(((n - 1) ** 2 - m * m) / (n * n - m * m)) if n > 1 and m < n - 1 else 0.0
                P[n, m] = a * ct * P[n - 1, m] - b * (P[n - 2, m] if n > 1 else 0.0)
                D[n, m] = a * (ct * D[n - 1, m] - st * P[n - 1, m]) - b * (D[n - 2, m] if n > 1 else 0.0)
    Xc = Y = Zc = 0.0
    for n, m, g, h, gd, hd in co:
        g, h = g + dt * gd, h + dt * hd
        f = (A_REF / r) ** (n + 2)
        cs = g * math.cos(m * lam) + h * math.sin(m * lam)
        Xc += f * cs * D[n, m]
        Y += f * m * (g * math.sin(m * lam) - h * math.cos(m * lam)) * P[n, m] / st
        Zc -= f * (n + 1) * cs * P[n, m]
    d = ps - phi                                            # rotate to the geodetic vertical
    return Xc * math.cos(d) - Zc * math.sin(d), Y, Xc * math.sin(d) + Zc * math.cos(d)


def elements(lat, lon, height=0.0, year=2025.0):
    X, Y, Z = wmm(lat, lon, height, year)
    H = math.hypot(X, Y)
    return {"X": X, "Y": Y, "Z": Z, "H": H, "F": math.hypot(H, Z), "I": math.degrees(math.atan2(Z, H)),
            "D": math.degrees(math.atan2(Y, X))}


TEST = [(2025.0, 0, 80, 0, 6521.6, 145.9, 54791.5, 6523.2), (2025.0, 0, 0, 120, 39677.8, -109.6, -10580.2, 39677.9),
        (2025.0, 0, -80, 240, 6117.5, 15751.9, -52022.5, 16898.1), (2025.0, 100, 80, 0, 6216, 92.4, 52598.8, 6216.7),
        (2025.0, 100, 0, 120, 37688.6, -96.2, -10152.1, 37688.7), (2025.0, 100, -80, 240, 5907.6, 14780.3, -49540.7, 15917.1),
        (2027.5, 0, 80, 0, 6500.8, 294.5, 54869.4, 6507.5), (2027.5, 0, 0, 120, 39701.6, -167.4, -10381.8, 39702.0),
        (2027.5, 0, -80, 240, 6200.7, 15730.3, -51783.7, 16908.3), (2027.5, 100, 80, 0, 6196.7, 233.8, 52670.5, 6201.1),
        (2027.5, 100, 0, 120, 37711.5, -148.7, -9969.8, 37711.8), (2027.5, 100, -80, 240, 5984.0, 14760.1, -49317.7, 15927.0)]

PLACES = (("Moscow 55.75 N 37.62 E", 55.75, 37.62), ("Nicosia 35.17 N 33.36 E", 35.17, 33.36))


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    worst = 0.0
    for y, h, la, lo, X, Y, Z, H in TEST:
        e = elements(la, lo, 1e3 * h, y)
        d = max(abs(e["X"] - X), abs(e["Y"] - Y), abs(e["Z"] - Z), abs(e["H"] - H))
        worst = max(worst, d)
    print(f"WMM2025's twelve printed test values: the largest difference {worst:.3f} nT (they are printed to 0.1 nT)")
    for name, la, lo in PLACES:
        for y in (2025.0, 2027.0, 2029.9):
            e = elements(la, lo, 150.0, y)
            print(f"{name:26s} {y:7.1f}: H {1e-3 * e['H']:7.3f} uT, Z {1e-3 * e['Z']:7.3f} uT, F {1e-3 * e['F']:7.3f} uT, "
                  f"I {e['I']:6.2f} deg, D {e['D']:6.2f} deg")


if __name__ == "__main__":
    main()
