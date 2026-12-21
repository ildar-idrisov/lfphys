# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-a (AB4-S11), findings S11-6 and S11-7: the Galilean moons' periods with and without Jupiter's
J2, the printed semi-major axis's rounding, and the moons' own masses against the star clock's division (Lab part 3).

Independent of ``theories.approx.newton``: the values typed from the pages (JPL's mean a and GM, NASA's periods, NASA's
J2 and equatorial radius), the period of a circle of radius a in the field of an oblate body by omega^2 a^3 = G(M + m)
(1 + 3/2 J2 (R/a)^2) (the attraction on the equator of the potential -GM/r [1 - J2 (R/r)^2 P2]), and a planar RK
integration in that field as its second method; then the engine's ``oblate_circular_period`` compared.

Usage (Docker, the repository at /lf):  python jupiter_j2.py"""
import argparse
import math

import numpy as np
from scipy.integrate import solve_ivp

GMJ = 126686531.9e9                     # JPL, JUP365
RJ, J2 = 71492e3, 14736e-6              # NASA Jupiter Fact Sheet: equatorial radius (1 bar), J2 (x 10-6) 14,736
MOONS = {  # JPL mean a (m), JPL GM (m3/s2), NASA orbital period (d)
    "Io": (421800e3, 5959.91547e9, 1.769138), "Europa": (671100e3, 3202.71210e9, 3.551181),
    "Ganymede": (1070400e3, 9887.83275e9, 7.154553), "Callisto": (1882700e3, 7179.28340e9, 16.689017)}
DAY = 86400.0
PRINTED_A = 100e3                       # m: both pages print a to 100 km (421.8 10^3 km; 421800.)
DIVISION_D = 0.0001                     # the lab's star clock for Jupiter's moons, d


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.parse_args()
    print("moon       two-body %   with J2 %   printed a +-%   J2 share %   integration check   own mass ppm  "
          "own mass d     divisions")
    for k, (a, gm, Tn) in MOONS.items():
        mu = GMJ + gm
        T2 = 2 * math.pi * math.sqrt(a ** 3 / mu)
        q = 1 + 1.5 * J2 * (RJ / a) ** 2
        Tj = T2 / math.sqrt(q)
        # second method: a circle in the J2 field, integrated for Tj; it must be back at its start
        w = 2 * math.pi / Tj

        def rhs(t, y):
            x, yy, vx, vy = y
            r = math.hypot(x, yy)
            g = mu / r ** 2 * (1 + 1.5 * J2 * (RJ / r) ** 2)
            return [vx, vy, -g * x / r, -g * yy / r]
        s = solve_ivp(rhs, (0, Tj), [a, 0, 0, w * a], method="DOP853", rtol=1e-12, atol=[1e-3, 1e-3, 1e-9, 1e-9])
        miss = math.hypot(s.y[0, -1] - a, s.y[1, -1]) / a
        dev = 100 * (T2 / DAY / Tn - 1)
        devj = 100 * (Tj / DAY / Tn - 1)
        pa = 100 * 1.5 * (PRINTED_A / 2) / a
        T1 = 2 * math.pi * math.sqrt(a ** 3 / GMJ)
        own = 1 - T2 / T1
        print(f"{k:9s} {dev:+10.4f} {devj:+11.4f} {pa:13.4f} {dev - devj:12.4f}   miss {miss:.1e}       "
              f"{1e6 * own:10.1f}  {(T1 - T2) / DAY:.2e}  {(T1 - T2) / DAY / DIVISION_D:9.2f}")
    # the lab's slope: T^2 against a^3 through the origin with the moons' exact two-body periods, against 4 pi^2/GM_J
    a3 = np.array([v[0] ** 3 for v in MOONS.values()])
    t2 = np.array([(2 * math.pi) ** 2 * v[0] ** 3 / (GMJ + v[1]) for v in MOONS.values()])
    k = float(a3 @ t2 / (a3 @ a3))
    print(f"GM from the slope through the four two-body periods: {4 * math.pi ** 2 / k / GMJ - 1:+.2e} of GM_J")
    try:
        from lfphys.theories.approx import newton as N
        worst = max(abs(N.oblate_circular_period(a, GMJ, J2, RJ, gm) /
                        (2 * math.pi * math.sqrt(a ** 3 / (GMJ + gm)) / math.sqrt(1 + 1.5 * J2 * (RJ / a) ** 2)) - 1)
                    for a, gm, _ in MOONS.values())
        print(f"engine oblate_circular_period against this: largest relative difference {worst:.1e}")
    except (ImportError, AttributeError) as e:
        print("engine function not available:", e)


if __name__ == "__main__":
    main()
