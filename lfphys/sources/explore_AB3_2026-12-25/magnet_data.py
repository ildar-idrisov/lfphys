# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Permanent-magnet materials of the bench: Alnico 5's demagnetisation curve read off Arnold's printed figure (its vector
outline: cubic Bezier control points in PDF points, the figure's own grid as the scale); ferrite Y30 as a recoil line that ends
in a knee, placed so that Eclipse's printed pair of coercivities (normal H_cB and intrinsic H_cJ) holds; NdFeB N42 as a recoil
line (its printed H_cJ lies beyond any field of the bench); a sintered Alnico 5 as the cast curve scaled to its printed B_r and
H_c. Run on its own it prints the curves and their characteristic numbers against the printed ones."""
import argparse
import math

import numpy as np
from scipy import constants as sc
from scipy.interpolate import PchipInterpolator

MU0 = sc.mu_0
OE = 1e3 / (4 * math.pi)            # A/m per oersted
# Arnold Magnetic Technologies, «Cast Alnico Permanent Magnets» brochure 101117, p. 6.5, «Typical Demagnetization
# Curves», the curve ALNICO 5 (the fifth subpath of the blue outline); the axes: 1000 Oe = 404.477 pt, 1 kG = 20.113 pt,
# H = 0 at x = 325.977 pt of the outline's own frame
_START = (65.500442, 0.00152585)
_BEZ = [(65.500442, 0.00152585, 74.000442, 115.001526, 83.500442, 158.001526),
        (93.047317, 201.220276, 110.473099, 214.267151, 167.000442, 229.501526),
        (183.453567, 233.93512, 206.934036, 238.224182, 225.473099, 241.169495),
        (266.309036, 247.65387, 305.02388, 249.46637, 326.000442, 250.501526)]


def alnico5_points(n=60):
    """(H in A/m, B in T) along the printed curve from −H_c to 0."""
    p0 = np.array(_START)
    H, B = [], []
    for c in _BEZ:
        q = [p0, np.array(c[0:2]), np.array(c[2:4]), np.array(c[4:6])]
        t = np.linspace(0, 1, n)[:, None]
        xy = (1 - t) ** 3 * q[0] + 3 * (1 - t) ** 2 * t * q[1] + 3 * (1 - t) * t * t * q[2] + t ** 3 * q[3]
        H.append(-(325.977 - xy[:, 0]) / 404.477 * 1000 * OE)
        B.append(xy[:, 1] / 20.113 * 0.1)
        p0 = q[3]
    H, B = np.concatenate(H), np.concatenate(B)
    k = np.concatenate([[True], np.diff(H) > 1e-6])
    return H[k], B[k]


class Material:
    """A magnet's easy-axis law J(H) (T): the major demagnetisation curve and straight recoil lines of slope mu_rec."""

    def __init__(self, name, mu_rec, Br=None, points=None):
        self.name, self.mu_rec = name, mu_rec
        self.chi = mu_rec - 1.0
        if points is None:
            self.Br = Br
            self.f = lambda H: (Br + self.chi * MU0 * H, np.full_like(H, self.chi * MU0))
        else:
            H, B = points
            J = B - MU0 * H
            # beyond the printed curve (H < -Hc) the steep branch goes on with its last slope down to J = 0
            if J[0] > 0:
                s = (J[3] - J[0]) / (H[3] - H[0])
                H = np.concatenate([[H[0] - J[0] / s], H])
                J = np.concatenate([[0.0], J])
            p = PchipInterpolator(H, J)
            dp = p.derivative()
            self.Br = float(J[-1])
            self.Hmin = H[0]

            def f(h):
                h = np.asarray(h, float)
                x = np.clip(h, H[0], 0.0)
                j, d = p(x), dp(x)
                up = h > 0
                return (np.where(up, J[-1] + self.chi * MU0 * h, np.where(h < H[0], 0.0, j)),
                        np.where(up, self.chi * MU0, np.where(h < H[0], 1e-9, d)))
            self.f = f

    def J(self, H, hmin):
        """(J, dJ/dH) of cells whose lowest field so far is ``hmin``: on the major curve below it, on the recoil line
        above it."""
        j, d = self.f(np.minimum(H, hmin))
        rec = H > hmin
        jm, dm = self.f(H)
        jr = j + self.chi * MU0 * (H - hmin)
        over = rec & (jr > jm)                          # a recoil line ends on the major curve (a minor loop is inside it)
        return np.where(over, jm, np.where(rec, jr, j)), np.where(over, np.maximum(dm, 1e-9), np.where(rec, self.chi * MU0, d))


def ferrite_points(Br, HcB, HcJ, mu_rec=1.1):
    """(H, B) of a sintered ferrite: the recoil line from B_r to a knee, then a straight fall of J to zero at -H_cJ through
    the point J = mu0 H_cB at -H_cB (there B = 0: the definition of the normal coercivity). Both coercivities are printed;
    the only thing chosen is that the fall is straight."""
    c = (mu_rec - 1) * MU0
    line = lambda h: Br - c * h                          # J on the recoil line at -h
    slope = MU0 * HcB / (HcJ - HcB)                      # the fall through (HcB, mu0 HcB) and (HcJ, 0)
    k = (slope * HcJ - Br) / (slope - c)                 # where the two lines meet
    H = np.concatenate([np.linspace(-HcJ, -k, 5), np.linspace(-k, 0, 12)[1:]])
    J = np.where(-H > k, slope * (HcJ + H), line(-H))
    return H, J + MU0 * H


#: Eclipse, «Ferrite Magnets / Ceramic Magnets»: Y30 Br 370-400 mT, HcB 175-210, HcJ 180-220 kA/m; the same grade as C5
#: («C5 = Feroba2 = Fer2 = Y30 = HF26/18»), whose row has single values: Br 380 mT, HcB 191, HcJ 199 kA/m
Y30 = {"low": (0.370, 175e3, 180e3), "C5": (0.380, 191e3, 199e3), "high": (0.400, 210e3, 220e3)}


def sintered_points():
    """Eclipse, sintered Alnico 5 (FLNG34): Br 1.15 T, HcB 48 kA/m, BHmax 34 kJ/m3: the cast curve scaled in H and in B."""
    H, B = alnico5_points()
    Hc = -np.interp(0, B, H)
    return H * 48e3 / Hc, B * 1.15 / B[-1]


ALNICO5 = Material("Alnico 5 (Arnold)", 3.7, points=alnico5_points())
ALNICO5_SINTERED = Material("Alnico 5 sintered (Eclipse: Br 1.15 T, Hc 48 kA/m)", 3.7, points=sintered_points())
FERRITE = Material("ferrite Y30 = C5 (Br 380 mT, HcB 191, HcJ 199 kA/m)", 1.1, points=ferrite_points(*Y30["C5"]))
FERRITE_LOW = Material("ferrite Y30, its lowest values (370 mT, 175, 180 kA/m)", 1.1, points=ferrite_points(*Y30["low"]))
FERRITE_HIGH = Material("ferrite Y30, its highest values (400 mT, 210, 220 kA/m)", 1.1, points=ferrite_points(*Y30["high"]))
FERRITE_LINE = Material("ferrite as a straight line without an end", 1.1, Br=0.380)
NDFEB = Material("NdFeB N42 (Br 1.29-1.32 T, HcJ >= 955 kA/m)", 1.05, Br=1.30)


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    H, B = alnico5_points()
    print(f"Alnico 5 as drawn: B_r {B[-1]:.4f} T (printed 1250 mT), H_c {-np.interp(0, B, H) / 1e3:.2f} kA/m (printed 51), "
          f"(BH)max {np.max(-B * H) / 1e3:.2f} kJ/m3 (printed 43.8) at B {B[np.argmax(-B * H)]:.3f} T (printed 1000 mT), "
          f"B/(mu0 H) there {-B[np.argmax(-B * H)] / (MU0 * H[np.argmax(-B * H)]):.1f} (printed 19.0)")
    for h in (-50e3, -48e3, -45e3, -40e3, -30e3, -20e3, -10e3, 0.0):
        j, d = ALNICO5.f(np.array([h]))
        print(f"  H {h / 1e3:6.1f} kA/m: B {float(j[0] + MU0 * h):.4f} T, J {float(j[0]):.4f} T, dJ/dH/mu0 {float(d[0]) / MU0:8.1f}")
    H, B = sintered_points()
    print(f"sintered Alnico 5, the scaled curve: (BH)max {np.max(-B * H) / 1e3:.1f} kJ/m3 (printed 34)")
    for k, (Br, HcB, HcJ) in Y30.items():
        m = Material(k, 1.1, points=ferrite_points(Br, HcB, HcJ))
        h = np.linspace(-HcJ, 0, 20001)
        J = m.f(h)[0]
        b = J + MU0 * h
        d = m.f(h)[1] / MU0
        knee = h[np.nonzero(d < 1.0)[0][0]]
        print(f"ferrite Y30, {k}: knee at {-knee / 1e3:.1f} kA/m = {-knee / HcJ:.3f} HcJ; B = 0 at {-np.interp(0, b, h) / 1e3:.1f} kA/m (printed {HcB / 1e3:.0f}); "
              f"J = 0 at {HcJ / 1e3:.0f}; (BH)max {np.max(-b * h) / 1e3:.1f} kJ/m3 (printed 26-30, C5 27.0); a line without an end would give HcB {Br / (1.1 * MU0) / 1e3:.0f}")


if __name__ == "__main__":
    main()
