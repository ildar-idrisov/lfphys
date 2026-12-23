# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review AB4-S34: the optical disc's and the coatings' numbers by my own code (no engine import).

Own Fresnel factors for complex indices, own single-layer (Airy) film on a metal, own incoherent back-silvered plate,
the materials read from the refractiveindex.info YAML files (CC0; the same files the engine cites: their sha256 are
printed) and interpolated linearly (the engine uses PCHIP), CIE ȳ by the multi-lobe fit of Wyman, Sloan and Shirley
(JCGT 2, 2013) and the lamp by Planck's law at 2856 K. Prints: the film band (bare / quarter / half wave), gold at
450 and 650 nm, the luminous shares the README prints at 40° and 80° and 45° (the flash), the two rays' distance, the
scale's reading beside the centre, the flash's delay, the crossover angle where the front face outshines the silver,
and the luminous share by the world's nine-sample rule against a 1 nm integral over 380–780 nm.

``--data DIR``: the folder with the downloaded YAML files (names as the review's out/sources.txt lists).
"""
import argparse
import hashlib
import math
from pathlib import Path

import numpy as np

FILES = {"al": "main_Al_nk_Rakic.yml", "ag": "main_Ag_nk_Johnson.yml", "au": "main_Au_nk_Johnson.yml",
         "sio2": "main_SiO2_nk_Gao.yml", "soda": "glass_misc_soda-lime_nk_Rubin-clear.yml"}


def read_table(path):
    rows, on = [], False
    for line in Path(path).read_text().splitlines():
        s = line.strip()
        if s.startswith("data: |"):
            on = True
            continue
        if on:
            parts = s.split()
            try:
                rows.append([float(x) for x in parts])
            except ValueError:
                on = False
    return np.array([r for r in rows if r])


class NK:
    def __init__(self, path):
        t = read_table(path)
        self.l, self.n, self.k = t[:, 0] * 1000, t[:, 1], t[:, 2]

    def __call__(self, lam):
        return complex(np.interp(lam, self.l, self.n), np.interp(lam, self.l, self.k))


class Soda:
    """Rubin: n = 1.5130 − 0.003169 λ² + 0.003962/λ² (λ in µm), κ his clear glass's table (linear)."""
    def __init__(self, path):
        t = read_table(path)
        self.l, self.k = t[:, 0] * 1000, t[:, 1]

    def n(self, lam):
        u = lam / 1000
        return 1.5130 - 0.003169 * u * u + 0.003962 / (u * u)

    def kappa(self, lam):
        return float(np.interp(lam, self.l, self.k))

    def ng(self, lam, h=0.01):
        return self.n(lam) - lam * (self.n(lam + h) - self.n(lam - h)) / (2 * h)


def cosc(n0, s0, n):
    c = np.sqrt(1 - (n0 * s0 / n) ** 2 + 0j)
    return c if c.imag >= 0 else -c


def r_if(ni, ci, nj, cj, pol):
    if pol == "s":
        return (ni * ci - nj * cj) / (ni * ci + nj * cj)
    return (nj * ci - ni * cj) / (nj * ci + ni * cj)


def R_film(n0, th0, n1, d, n2, lam, pol):
    """Reflectance of medium n0 | film n1 (thickness d nm) | substrate n2 at th0 (Airy sum)."""
    s0 = math.sin(th0)
    c0, c1, c2 = cosc(n0, s0, n0), cosc(n0, s0, n1), cosc(n0, s0, n2)
    if d == 0:
        return abs(r_if(n0, c0, n2, c2, pol)) ** 2
    r01, r12 = r_if(n0, c0, n1, c1, pol), r_if(n1, c1, n2, c2, pol)
    ph = np.exp(2j * 2 * math.pi / lam * n1 * d * c1)
    return abs((r01 + r12 * ph) / (1 + r01 * r12 * ph)) ** 2


def ybar(lam):
    def g(x, mu, s1, s2):
        s = np.where(x < mu, s1, s2)
        return np.exp(-0.5 * ((x - mu) / s) ** 2)
    return 0.821 * g(lam, 568.8, 46.9, 40.5) + 0.286 * g(lam, 530.9, 16.3, 31.1)


def planck(lam_nm, T=2856.0):
    lam = lam_nm * 1e-9
    return 1 / lam ** 5 / (np.exp(1.438776877e-2 / (lam * T)) - 1)


def lum(fn, lams):
    w = planck(lams) * ybar(lams)
    return float(np.sum(np.array([fn(l) for l in lams]) * w) / np.sum(w))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="folder with the refractiveindex.info YAML files")
    a = ap.parse_args()
    d = Path(a.data)
    for k, f in FILES.items():
        print(f"sha256 {f}: {hashlib.sha256((d / f).read_bytes()).hexdigest()[:16]}")
    al, ag, au, sio2 = (NK(d / FILES[k]) for k in ("al", "ag", "au", "sio2"))
    soda = Soda(d / FILES["soda"])
    nf = sio2(550).real
    half, quarter = 550 / (2 * nf), 550 / (4 * nf)
    print(f"\n(1) SiO2 (Gao) n(550) = {nf:.5f}: half wave {half:.2f} nm, quarter wave {quarter:.2f} nm")
    for name, dd in (("bare", 0.0), ("quarter", quarter), ("half", half)):
        Rs = [0.5 * sum(R_film(1.0, 0.0, sio2(l), dd, al(l), l, p) for p in "sp") for l in (450, 550, 650)]
        print(f"  Al {name:8s} R(450/550/650) = " + " / ".join(f"{100 * r:.2f}" for r in Rs) + " %")
    for name, m in (("Au", au), ("Ag", ag)):
        Rs = [abs((1 - m(l)) / (1 + m(l))) ** 2 for l in (450, 550, 650)]
        print(f"  {name} bare R(450/550/650) = " + " / ".join(f"{100 * r:.2f}" for r in Rs) + " %")

    def metal(m, film, th):
        return lambda l: 0.5 * sum(R_film(1.0, th, sio2(l), film, m(l), l, p) for p in "sp")

    def silvered(t, th, which):
        def f(l):
            n = soda.n(l)
            tht = math.asin(math.sin(th) / n)
            out = 0.0
            for p in "sp":
                Rf = abs(r_if(1.0, math.cos(th), n, math.cos(tht), p)) ** 2
                if which == "front":
                    out += 0.5 * Rf
                    continue
                cag = cosc(n, math.sin(tht), ag(l))
                Rag = abs(r_if(n, math.cos(tht), ag(l), cag, p)) ** 2
                tau = math.exp(-4 * math.pi * soda.kappa(l) * (2 * t / math.cos(tht)) * 1e6 / l)
                out += 0.5 * (1 - Rf) ** 2 * Rag * tau
            return out
        return f

    nine = np.arange(440.0, 681.0, 30.0)
    fine = np.arange(380.0, 781.0, 1.0)
    print("\n(2) luminous shares (lamp 2856 K × ȳ): the world's nine samples 440–680 nm | a 1 nm integral 380–780 nm")
    cases = [("Al+half wave, 40°", metal(al, half, math.radians(40))),
             ("Au, 40°", metal(au, 0.0, math.radians(40))),
             ("silvered 4 mm silver, 40°", silvered(4.0, math.radians(40), "main")),
             ("silvered 4 mm front, 40°", silvered(4.0, math.radians(40), "front")),
             ("silvered 4 mm silver, 80°", silvered(4.0, math.radians(80), "main")),
             ("silvered 4 mm front, 80°", silvered(4.0, math.radians(80), "front")),
             ("silvered 4 mm silver, 45°", silvered(4.0, math.radians(45), "main")),
             ("silvered 4 mm front, 45°", silvered(4.0, math.radians(45), "front"))]
    for name, f in cases:
        print(f"  {name:28s} {100 * lum(f, nine):6.2f} % | {100 * lum(f, fine):6.2f} %")
    for l in (560.0,):
        print(f"  at 560 nm, 45°: front {100 * silvered(4.0, math.radians(45), 'front')(l):.3f} %, "
              f"silver {100 * silvered(4.0, math.radians(45), 'main')(l):.3f} %")
    print("\n  the crossover (front face brighter than the silver, 4 mm, nine samples):")
    for adeg in range(60, 86):
        th = math.radians(adeg)
        fr, sv = lum(silvered(4.0, th, "front"), nine), lum(silvered(4.0, th, "main"), nine)
        if fr > sv:
            print(f"    first at {adeg}°: front {100 * fr:.2f} % > silver {100 * sv:.2f} %")
            break
    print("\n(3) geometry at 560 nm (n soda-lime {:.5f}, n_g {:.5f})".format(soda.n(560), soda.ng(560)))
    for t, adeg in ((4.0, 40.0), (4.0, 45.0), (2.0, 40.0), (6.0, 40.0)):
        th = math.radians(adeg)
        n = soda.n(560)
        tht = math.asin(math.sin(th) / n)
        sep = 2 * t * math.tan(tht) * math.cos(th)
        rim = adeg + math.degrees(math.asin(sep / 100.0))
        delay = 2 * t * (soda.ng(560) / math.cos(tht) - math.tan(tht) * math.sin(th)) / 299792458e3 * 1e12
        print(f"  t {t:g} mm, α {adeg:g}°: separation {sep:.4f} mm, the silver's ray on the 100 mm rim {rim:.3f}° "
              f"(+{rim - adeg:.3f}°), group delay {delay:.2f} ps")
    print(f"  the ray's edge at the rim: asin(1/100) = {math.degrees(math.asin(0.01)):.4f}°")


if __name__ == "__main__":
    main()
