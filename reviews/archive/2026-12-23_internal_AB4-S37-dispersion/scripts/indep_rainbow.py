# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Independent check of S37's rainbow (review 2026-12-23, AB4-S37), numpy only (no lfphys import):

* water's index by IAPWS R9-97 implemented here from the release's Table 1 (checked against its Table 3 at 0 °C,
  589 nm), the density at 20 °C, 0.1 MPa 998.2067 kg/m³ (IAPWS-95), the wavelength in air used as the release's
  (vacuum) wavelength as the world does;
* Descartes' angles in closed form (cos² i = (n² − 1)/(k² − 1) for k − 1 internal reflections) and by a 2D vector
  trace of my own, maximised over the impact parameter by golden-section search;
* the flask: concentric circles (water to 40 mm, glass to 40 + t mm), the paths «ga» (reflected once at the glass–air
  surface from inside the glass) and «water» (reflected once at the water–glass surface from inside the water),
  their extreme angles from the antisolar point, and their shares of the light leaving (Fresnel s and p products
  along each path, unpolarised, integrated over the impact parameter with 2πb db, over π R_o²); the wall's index
  BOROFLOAT 33's printed table (linear between 546.1 and 587.6 nm) and raised by 0.0021;
* air's own index (n_air 1.00028) as the world's «air» check.

Usage: python3 indep_rainbow.py [--out FILE]
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np

A = (0.244257733, 9.74634476e-3, -3.73234996e-3, 2.68678472e-4, 1.58920570e-3, 2.45934259e-3, 0.900704920,
     -1.66626219e-2)
L_UV, L_IR = 0.2292020, 5.432937
RHO20 = 998.2067  # kg/m³ at 20 °C, 0.1 MPa (IAPWS-95)
BF33 = [(365.0, 1.489), (435.8, 1.48015), (479.9, 1.47676), (546.1, 1.47311), (587.6, 1.47140), (589.3, 1.47133), (643.8, 1.46953),
        (656.3, 1.46916), (852.1, 1.465)]


def water_n(lam_nm, T=293.15, rho=RHO20):
    r, t, l = rho / 1000.0, T / 273.15, (lam_nm * 1e-3) / 0.589
    rhs = (A[0] + A[1] * r + A[2] * t + A[3] * l * l * t + A[4] / (l * l) + A[5] / (l * l - L_UV ** 2)
           + A[6] / (l * l - L_IR ** 2) + A[7] * r * r)
    q = rhs * r  # (n²-1)/(n²+2)
    return math.sqrt((1 + 2 * q) / (1 - q))


def wall_n(lam_nm, shift=0.0):
    xs, ys = zip(*BF33)
    return float(np.interp(lam_nm, xs, ys)) + shift


def descartes(n, k):
    """k reflections inside: the extreme angle from the antisolar point (degrees)."""
    ci = math.sqrt((n * n - 1) / ((k + 1) ** 2 - 1))
    i = math.acos(ci)
    r = math.asin(math.sin(i) / n)
    D = k * math.pi + 2 * i - 2 * (k + 1) * r  # total deviation
    theta = math.degrees(D) % 360.0  # the turning; the scattering angle is its smaller form
    scat = theta if theta <= 180 else 360 - theta
    return 180.0 - scat


def fresnel(ci, n1, n2):
    s = n1 / n2 * math.sqrt(max(0.0, 1 - ci * ci))
    if s >= 1:
        return 1.0, 1.0
    ct = math.sqrt(1 - s * s)
    rs = (n1 * ci - n2 * ct) / (n1 * ci + n2 * ct)
    rp = (n2 * ci - n1 * ct) / (n2 * ci + n1 * ct)
    return rs * rs, rp * rp


def trace(b, radii_media, path):
    """A ray along +x at height b through concentric circles: radii_media [(R, n_inside)] outermost first, n_outside 1.
    ``path`` a string of 'T'/'R' events at each surface met. Returns (exit direction, Ps, Pp) or None if a 'T' meets
    total reflection or the path does not end outside."""
    P = np.array([-1e3, b])
    d = np.array([1.0, 0.0])
    radii = [R for R, _n in radii_media]
    def n_at(rpos):
        n = 1.0
        for R, ni in radii_media:
            if rpos < R:
                n = ni
        return n
    Ps = Pp = 1.0
    for ev in path:
        best = None
        for R in radii:
            bb = float(np.dot(P, d))
            q = float(np.dot(P, P)) - R * R
            disc = bb * bb - q
            if disc < 0:
                continue
            for t in (-bb - math.sqrt(disc), -bb + math.sqrt(disc)):
                if t > 1e-9 and (best is None or t < best[0]):
                    best = (t, R)
        if best is None:
            return None
        t, R = best
        X = P + t * d
        nrm = X / R
        if np.dot(d, nrm) > 0:  # going outward
            n1, n2 = n_at(R - 1e-9), n_at(R + 1e-9)
            nn = -nrm
        else:
            n1, n2 = n_at(R + 1e-9), n_at(R - 1e-9)
            nn = nrm
        ci = -float(np.dot(d, nn))
        rs, rp = fresnel(ci, n1, n2)
        if ev == "R":
            d = d + 2 * ci * nn
            Ps *= rs
            Pp *= rp
        else:
            if rs >= 1.0:
                return None
            eta = n1 / n2
            ct = math.sqrt(1 - eta * eta * (1 - ci * ci))
            d = eta * d + (eta * ci - ct) * nn
            Ps *= 1 - rs
            Pp *= 1 - rp
        P = X
    if n_at(np.linalg.norm(P) + 1e-6) != 1.0 or np.dot(P, d) <= 0:
        return None
    return d, Ps, Pp


def alpha_of(d):
    return 180.0 - math.degrees(math.acos(max(-1.0, min(1.0, d[0]))))


def extreme(f, lo, hi, kind="max", n=4000):
    xs = np.linspace(lo, hi, n)
    vals = np.array([f(x) if f(x) is not None else np.nan for x in xs])
    k = int(np.nanargmax(vals) if kind == "max" else np.nanargmin(vals))
    a, b = xs[max(0, k - 1)], xs[min(n - 1, k + 1)]
    g = (math.sqrt(5) - 1) / 2
    sgn = 1 if kind == "max" else -1
    for _ in range(80):
        c, e = b - g * (b - a), a + g * (b - a)
        if sgn * f(c) > sgn * f(e):
            b = e
        else:
            a = c
    x = 0.5 * (a + b)
    return f(x), x


def drop(lam, air=1.0):
    n = water_n(lam) / air
    med = [(1.0, n)]
    f1 = lambda b: (lambda r: alpha_of(r[0]) if r else None)(trace(b, med, "TRT"))  # noqa: E731
    f2 = lambda b: (lambda r: alpha_of(r[0]) if r else None)(trace(b, med, "TRRT"))  # noqa: E731
    p, _ = extreme(f1, 1e-6, 1 - 1e-9, "max")
    s, _ = extreme(f2, 1e-6, 1 - 1e-9, "min")
    return n, p, s


def flask(lam, wall=1.5, shift=0.0, Ri=40.0):
    nw, ng = water_n(lam), wall_n(lam, shift)
    Ro = Ri + wall
    med = [(Ro, ng), (Ri, nw)]
    out = {}
    for key, path in (("ga", "TTTRTTT"), ("water", "TTRTT")):
        def f(b, path=path):
            r = trace(b, med, path)
            return alpha_of(r[0]) if r else None
        a, bx = extreme(f, 1e-6, Ro * (1 - 1e-9), "max")
        # the share of the light leaving: ∫ P(b) 2πb db / (π Ro²), unpolarised
        bs = (np.arange(6000) + 0.5) / 6000 * Ro
        tot = 0.0
        for bb in bs:
            r = trace(bb, med, path)
            if r:
                tot += 0.5 * (r[1] + r[2]) * 2 * math.pi * bb * (Ro / 6000)
        out[key] = (a, tot / (math.pi * Ro * Ro), bx / Ro)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", help="write the report here as well")
    a = ap.parse_args(argv)
    o = ["== IAPWS R9-97 here against the release's Table 3 (0 °C, 0.1 MPa, 589 nm: 1.334344; ρ 999.8432)",
         f"   {water_n(589.0, 273.15, 999.8432):.6f}"]
    o.append("== the drop (20 °C; λ in air used as vacuum λ, as the world)")
    for lam in (400.0, 550.0, 700.0):
        n, p, s = drop(lam)
        o.append(f"   {lam:.0f} nm: n {n:.5f}; primary traced {p:.4f}° closed {descartes(n, 1):.4f}°; secondary traced "
                 f"{s:.4f}° closed {descartes(n, 2):.4f}°")
    n4, p4, _ = drop(400.0)
    n7, p7, _ = drop(700.0)
    n5, p5, s5 = drop(550.0)
    o.append(f"   primary width 400-700: {p7 - p4:.3f}°; Alexander's band at 550: {s5 - p5:.3f}°")
    _, pa, _ = drop(550.0, air=1.00028)
    o.append(f"   air n 1.00028: primary at 550 {pa:.4f}° (shift {pa - p5:+.4f}°)")
    o.append(f"   vacuum vs air wavelength (550 nm in air = 550.15 nm in vacuum): primary {drop(550.0 * 1.000277)[1]:.4f}° "
             f"(shift {drop(550.0 * 1.000277)[1] - p5:+.4f}°)")
    o.append("== the flask (water sphere 40 mm, glass wall t; BOROFLOAT 33 printed indices, or + 0.0021)")
    for shift in (0.0, 0.0021):
        for t in (1e-4, 1.0, 1.5, 2.0):
            r = flask(550.0, t, shift)
            o.append(f"   shift {shift:.4f} wall {t:6g} mm at 550 nm (n_wall {wall_n(550.0, shift):.5f}): ga {r['ga'][0]:.4f}° "
                     f"(share {100 * r['ga'][1]:.3f} %), water {r['water'][0]:.4f}° (share {100 * r['water'][1]:.3f} %)")
        for lam in (400.0, 700.0):
            r = flask(lam, 1.5, shift)
            o.append(f"   shift {shift:.4f} wall 1.5 mm at {lam:.0f} nm (n_wall {wall_n(lam, shift):.5f}, "
                     f"{'extrapolated' if lam < 435.8 or lam > 656.3 else 'interpolated'}): ga {r['ga'][0]:.4f}°")
    text = "\n".join(o)
    print(text)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
