# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Independent check of S37's Lab work part 2 (the slit's width and the yellow pairs; review 2026-12-23): the pairs'
distance on the screen from my own 2D tracer (``indep_prism.py``), the prism's resolving power R = B |dn/dλ| (B the
difference of the glass paths of the beam's extreme rays at the minimum deviation, here 12 mm wide), and the dip
between the two lines by the world's own definition for (a) geometric images (a rectangle of the slit's image width
convolved with the in-plane ray blur), (a') the same in the world's 0.05 mm cloud-in-cell bins, (b) the same convolved with the diffraction line-spread function of the 12 mm
circular iris (incoherent illumination of the slit), each with the lines' powers 1:1 (the world's assumption) and,
for the sodium doublet, 2:1 (D2:D1, the ratio of the lines' statistical weights in an optically thin source).

Usage: python3 indep_slit.py [--out FILE]
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import indep_prism as I  # noqa: E402

SLITS = [0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.7, 1.0, 1.4, 2.0]
PAIRS = {"hg": ("y1", "y2"), "na": ("D2", "D1")}
DX = 0.002  # mm, the profile's grid


def lsf_diffraction(lam_nm, z_mm, D_mm=12.0, m=2048, extent=16.0):
    """The line-spread function on the screen of a uniformly lit circular pupil of diameter D at distance z (Fraunhofer,
    incoherent): the Airy PSF |FT(pupil)|^2 summed over one axis; returns (x mm, lsf of unit area)."""
    dp = D_mm * extent / m
    g = (np.arange(m) - m / 2) * dp
    X, Y = np.meshgrid(g, g)
    P = (X * X + Y * Y <= (D_mm / 2) ** 2).astype(float)
    F = np.fft.fftshift(np.abs(np.fft.fft2(P)) ** 2)
    lsf = F.sum(axis=0)
    fx = np.fft.fftshift(np.fft.fftfreq(m, d=dp))  # cycles per mm in the pupil; angle = fx * lambda
    x = fx * (lam_nm * 1e-6) * z_mm
    lsf = lsf / np.trapz(lsf, x)
    return x, lsf


def dip_of(u, Y, c1, c2):
    """The world's definition (``worlds.PrismWorld._pair``)."""
    a, b = sorted((c1, c2))
    half = 0.5 * (b - a)
    btw = np.flatnonzero((u >= a) & (u <= b))
    if not len(btw):
        return 0.0
    j = btw[int(np.argmin(Y[btw]))]
    left = (u >= a - half) & (u <= u[j])
    right = (u >= u[j]) & (u <= b + half)
    peak = min(Y[left].max(), Y[right].max())
    return max(0.0, 100.0 * (1.0 - Y[j] / peak)) if peak > 0 else 0.0


def profile(bench, lam, w, m_h, u_c, x_grid, diff=None):
    # the geometric image of the slit: a rectangle of width m_h w about the line's chief point
    rect = (np.abs(x_grid - u_c) <= m_h * w / 2).astype(float)
    # the in-plane blur: rays from the slit's centre across the iris (weighted by the pupil's chord), about the chief
    ys = np.linspace(-I.IRIS_R * 0.999, I.IRIS_R * 0.999, 241)
    uu, ww = [], []
    c0 = bench.full_ray(lam, bench.zs, 0.0, 0.0)[0]
    for y in ys:
        r = bench.full_ray(lam, bench.zs, 0.0, y)
        if r is not None:
            uu.append(r[0] - c0)
            ww.append(math.sqrt(1 - (y / I.IRIS_R) ** 2))
    h = np.zeros_like(x_grid)
    k0 = len(x_grid) // 2
    for du, wt in zip(uu, ww):
        h[int(round(k0 + du / DX))] += wt
    out = np.convolve(rect, h / h.sum(), mode="same")
    blur = (max(uu) - min(uu))
    if diff is not None:
        xd, ld = diff
        kern = np.interp((np.arange(-400, 401)) * DX, xd, ld) * DX
        out = np.convolve(out, kern / kern.sum(), mode="same")
    return out, blur


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", help="write the report here as well")
    a = ap.parse_args(argv)
    out = ["== Lab part 2: the yellow pairs (my tracer; dips by the world's definition, %)",
           "glass   lamp  sep(mm)  R=B|dn/dλ|  λ/Δλ needed  diffraction FWHM(mm)  geometric blur(mm)"]
    rows = []
    for g in ("N-BK7", "N-F2", "N-SF11", "N-SF66"):
        b = I.Bench(g)
        b.zs = b.focus()
        u0 = b.full_ray(I.LAM["d"], b.zs, 0.0, 0.0)[0]
        m_h = abs(b.full_ray(I.LAM["d"], b.zs, 0.01, 0.0)[0] - u0) / 0.01
        i = math.radians(b.i_min)
        B = 2 * (12.0 / math.cos(i)) * math.sin(math.radians(30))  # the glass path difference of the beam's edges
        z_eq = (I.Z_LENS - 0.0) * -1 + 25.0 / float(I.n_of(g, I.LAM["d"])) + I.L_SCREEN  # lens to screen, reduced
        for lamp, (k1, k2) in PAIRS.items():
            l1, l2 = I.LAM[k1], I.LAM[k2]
            c1, c2 = b.chief(l1)["u"], b.chief(l2)["u"]
            sep = abs(c2 - c1)
            lm = 0.5 * (l1 + l2)
            dndl = abs(float(I.n_of(g, lm + 0.01) - I.n_of(g, lm - 0.01)) / 0.02)  # per nm
            R = B * 1e6 * dndl  # B in nm
            need = lm / abs(l2 - l1)
            diff = lsf_diffraction(lm, z_eq)
            xd, ld = diff
            half = ld.max() / 2
            above = xd[ld >= half]
            fwhm = above.max() - above.min()
            x = np.arange(min(c1, c2) - 3.0, max(c1, c2) + 3.0, DX)
            res = {}
            tri = np.clip(1 - np.abs(np.arange(-25, 26) * DX) / 0.05, 0, None)
            tri /= tri.sum()
            for tag, dfun in (("geom", None), ("bin", "bin"), ("diff", diff)):
                for ratio in ((1.0, 1.0),) + (((2.0, 1.0),) if lamp == "na" else ()):
                    dips = []
                    for w in I.np.array(SLITS):
                        dd = None if dfun == "bin" else dfun
                        p1, blur = profile(b, l1, w, m_h, c1, x, dd)
                        p2, _ = profile(b, l2, w, m_h, c2, x, dd)
                        Y = ratio[0] * p1 + ratio[1] * p2
                        if dfun == "bin":  # the world's cloud-in-cell bins of 0.05 mm, sampled at the bins' centres
                            Y = np.convolve(Y, tri, mode="same")[::25]
                            dips.append(dip_of(x[::25], Y, c1, c2))
                        else:
                            dips.append(dip_of(x, Y, c1, c2))
                    res[(tag, ratio)] = dips
            out.append(f"{g:7s} {lamp:4s}  {sep:.3f}    {R:7.0f}     {need:7.0f}      {fwhm:.3f}              {blur:.4f}")
            for (tag, ratio), dips in res.items():
                rr = "" if ratio == (1.0, 1.0) else " 2:1"
                out.append(f"      {tag}{rr:4s} " + " ".join(f"{d:5.1f}" for d in dips))
            rows.append((g, lamp, sep))
    out.append("(slits: " + " ".join(f"{w:g}" for w in SLITS) + " mm; 'geom' my ray model like the world's, 'bin' the same in the world's 0.05 mm cloud-in-cell bins, 'diff' with "
               "the iris's diffraction; '2:1' the sodium D2:D1 power ratio)")
    text = "\n".join(out)
    print(text)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
