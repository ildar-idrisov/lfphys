# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S35 design prototype: the media, the light and the disc bench shared by the scripts. Run as a script it prints the
indices and critical angles (section A of the design's numbers) with their checks.

Acrylic (PMMA): Beadie, Brindza, Flynn, Rosenberg & Shirk, Appl. Opt. 54, F139 (2015), n^2 = 2.1778 + 6.1209e-3 L^2 -
1.5004e-3 L^4 + 2.3678e-2 L^-2 - 4.2137e-3 L^-4 + 7.3417e-4 L^-6 - 4.5042e-5 L^-8 (L in um, 0.42-1.62 um, 20.1 C), the
coefficients from the refractiveindex.info database (CC0 1.0). Water: the engine's IAPWS R9-97 at 20 C over the index of
air 1.000273. Crown glass: SCHOTT N-BK7 as the stand-in for a school block's unnamed glass."""
import argparse
import math
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from lfphys.core import data
from lfphys.core.optics import interfaces, materials, radiation
from lfphys.core.optics import rays as R
from lfphys.tools import colour

N_AIR = 1.000273
BEADIE = (2.1778, ((6.1209e-3, 2), (-1.5004e-3, 4), (2.3678e-2, -2), (-4.2137e-3, -4), (7.3417e-4, -6), (-4.5042e-5, -8)))


@dataclass(frozen=True, repr=False)
class Acrylic(R.Medium):
    name: str = "acrylic (Beadie 2015)"

    def n2(self, L):
        return BEADIE[0] + sum(c * L ** p for c, p in BEADIE[1])

    def n(self, lam_nm):
        return math.sqrt(self.n2(lam_nm * 1e-3))

    def dn(self, lam_nm):
        L = lam_nm * 1e-3
        return sum(c * p * L ** (p - 1) for c, p in BEADIE[1]) / (2 * self.n(lam_nm)) * 1e-3


@dataclass(frozen=True, repr=False)
class Water(R.Medium):
    name: str = "water, 20 C"

    def n(self, lam_nm):
        return float(data.water_index(lam_nm, 20.0)) / N_AIR

    def dn(self, lam_nm):
        return (self.n(lam_nm + 0.5) - self.n(lam_nm - 0.5))


ACRYLIC, WATER = Acrylic(), Water()
CROWN, FLINT = R.Material("schott_n_bk7"), R.Material("schott_n_f2")
BLOCKS = {"water": WATER, "acrylic": ACRYLIC, "crown": CROWN, "flint": FLINT}
LASER = 635.0
LINES = {"h 404.7": 404.6561, "g 435.8": 435.8343, "F 486.1": 486.1327, "d 587.6": 587.5618, "laser 635": 635.0,
         "C 656.3": 656.2725, "r 706.5": 706.5188}


def lamp(lams, T=2856.0):
    """The lamp's power per wavelength (a black body), normalised to sum 1, and its luminous weight (V x power)."""
    L = np.asarray(lams, float) * 1e-9
    p = L ** -5 / np.expm1(6.62607015e-34 * 299792458.0 / (L * 1.380649e-23 * T))
    v = np.array([colour.cmf(x, "y") for x in lams], float)
    return p / p.sum(), p * v / (p * v).sum()


def fresnel_mean(n1, n2, th):
    """(R_s, R_p, mean) of the bare boundary; 1 beyond the critical angle."""
    out = []
    for pol in ("s", "p"):
        r = interfaces.fresnel(n1, n2, th, pol)
        r = r[0] if isinstance(r, tuple) else r["r"] if isinstance(r, dict) else r
        out.append(abs(r) ** 2)
    return out[0], out[1], 0.5 * (out[0] + out[1])


def acrylics(folder):
    """n(589 nm) of every acrylic among the downloaded tables of refractiveindex.info (CC0) and of the makers' print."""
    out = {"PASCO OS-8515C (printed)": 1.491, "LD 459 45 (printed, no wavelength)": 1.49}
    for f in sorted(Path(folder).glob("pmma_*.yml")):
        t = f.read_text(encoding="utf8")
        k = re.search(r"type: formula (\d)", t)
        if k:
            c = [float(x) for x in re.search(r"coefficients: (.*)", t).group(1).split()]
            lo, hi = (float(x) for x in re.search(r"wavelength_range: (.*)", t).group(1).split())
            L = min(max(0.589, lo), hi)
            pw = sum(a * L ** b for a, b in zip(c[1::2], c[2::2]))
            n = {"2": lambda: math.sqrt(1 + c[0] + sum(a * L * L / (L * L - b) for a, b in zip(c[1::2], c[2::2]))),
                 "3": lambda: math.sqrt(c[0] + pw), "5": lambda: c[0] + pw}[k.group(1)]()
            out[f.stem + ("" if L == 0.589 else f" (at {1000 * L:.0f} nm, the end of its range)")] = n
        elif "tabulated nk" in t:
            q = np.array([[float(x) for x in l.split()] for l in t.splitlines() if re.match(r"\s+\d+\.\d+ \d", l)])
            out[f.stem] = float(np.interp(0.589, q[:, 0], q[:, 1]))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default="/w/dl/data", help="the downloaded refractiveindex.info files")
    data_dir = ap.parse_args().data
    print("(A) indices (relative to air) and critical angles")
    print("    line        " + "".join(f"{k:>18s}" for k in BLOCKS))
    for nm, lam in LINES.items():
        row = []
        for k, m in BLOCKS.items():
            if k == "acrylic" and lam < 420:
                row.append(f"{'-':>18s}")
                continue
            n = m.n(lam)
            row.append(f"{n:9.5f} {math.degrees(math.asin(1 / n)):7.3f}°")
        print(f"    {nm:12s}" + "".join(f"{x:>18s}" for x in row))
    print("    check, acrylic against PASCO's printed 1.497 (486 nm), 1.491 (589 nm), 1.489 (651 nm): "
          + ", ".join(f"{ACRYLIC.n(x):.4f}" for x in (486, 589, 651)))
    print("    check, dn/dlam of acrylic against a central difference at 550 nm: "
          f"{ACRYLIC.dn(550.0):.6e} / {(ACRYLIC.n(550.5) - ACRYLIC.n(549.5)):.6e} per nm; group index at 650 nm "
          f"{ACRYLIC.group_index(650.0):.4f}")
    for k, m in BLOCKS.items():
        lo = 440.0
        n1, n2 = m.n(lo), m.n(680.0)
        print(f"    {k:8s} critical angle 440 nm {math.degrees(math.asin(1 / n1)):.3f}°, 680 nm "
              f"{math.degrees(math.asin(1 / n2)):.3f}°: the colours' spread {math.degrees(math.asin(1 / n2) - math.asin(1 / n1)):.3f}°")
    print("    LD prints n = 1.49 for its acrylic bodies: critical angle "
          f"{math.degrees(math.asin(1 / 1.49)):.3f}°; FIPI «примерно 1,5»: {math.degrees(math.asin(1 / 1.5)):.3f}°")
    ac = acrylics(data_dir)
    print("(A3) acrylic's n at 589 nm in everything read: " + "; ".join(f"{k} {v:.4f} ({math.degrees(math.asin(1 / v)):.2f}°)" for k, v in ac.items()))
    lo, hi = min(ac.values()), max(ac.values())
    print(f"     spread {lo:.4f} to {hi:.4f} = {hi - lo:.4f}: the critical angle {math.degrees(math.asin(1 / hi)):.2f}° to "
          f"{math.degrees(math.asin(1 / lo)):.2f}°, {math.degrees(math.asin(1 / lo) - math.asin(1 / hi)):.2f}° apart")
    print("(A2) Fresnel's shares at one boundary, 635 nm: mean of s and p (s / p)")
    for k, m in BLOCKS.items():
        n = m.n(LASER)
        s = []
        for a in (0, 30, 45, 60, 75, 80, 85):
            rs, rp, r = fresnel_mean(1.0, n, math.radians(a))
            s.append(f"{a}°: {100 * r:.2f} ({100 * rs:.2f} / {100 * rp:.2f})")
        print(f"    air -> {k:8s} R % " + ", ".join(s))
        thc = math.degrees(math.asin(1 / n))
        s = []
        for d in (-10, -3, -1, -0.3, -0.1, -0.01, 0.01):
            r = fresnel_mean(n, 1.0, math.radians(thc + d))[2]
            s.append(f"{d:+g}°: {100 * (1 - r):.1f}")
        print(f"    {k:8s} -> air T % at the critical angle {thc:.3f}° " + ", ".join(s))


if __name__ == "__main__":
    main()
