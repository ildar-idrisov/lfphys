# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 design, step D-R03: Sorkin's kappa against the screen's distance, near to far field, at one energy, from the
eight runs' stationary responses on a line behind the plate (``kappa_tdse``: F_E(x) on z = z_f). In free space the
line's field fixes the field everywhere beyond it exactly (the angular spectrum: psi(x, z) = int F^(k_x)
e^{i k_x x + i k_z (z - z_f)} dk_x / 2 pi, k_z = sqrt(k^2 - k_x^2), evanescent beyond k), so one set of eight runs gives
kappa at every distance L: the flux j_z(x, L) = Im(psi* d_z psi) of each closure, eps, and kappa(x, L) = eps /
P_ABC(0, L); L = infinity is the far field (the angular amplitudes). What the line does not hold (the wave that left
the window sideways before reaching it) limits the distances to a few window widths: the table says where.

Usage: python kappa_distance.py runs/<set>_<variant> [--E 1.0] [--L 2 4 8 16 32 64]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kappa_tdse as K  # noqa: E402


def propagate(F, x, k, dz, pad=4):
    n = len(x)
    N = int(2 ** math.ceil(math.log2(pad * n)))
    h = x[1] - x[0]
    f = np.zeros(N, complex)
    f[:n] = F
    kx = 2 * math.pi * np.fft.fftfreq(N, h)
    kz = np.sqrt((k * k - kx * kx).astype(complex))
    kz = np.where(kz.imag < 0, -kz, kz)
    S = np.fft.fft(f)
    ph = np.exp(1j * kz * dz)
    psi = np.fft.ifft(S * ph)[:n]
    dpsi = np.fft.ifft(1j * kz * S * ph)[:n]
    return np.imag(np.conj(psi) * dpsi)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stem")
    ap.add_argument("--E", type=float, default=1.0)
    ap.add_argument("--L", type=float, nargs="+", default=[2, 4, 8, 16, 32, 64])
    a = ap.parse_args()
    z = np.load(a.stem + ".npz")
    x, zf = z["x"], float(z["zf"])
    k = K.K0 * math.sqrt(a.E)
    p = json.load(open(a.stem + ".json"))["params"]
    X_in, tp = p["X"] - p["abs_w"], p.get("taper", 4.0)
    ax = np.abs(x)
    win = np.where(ax < X_in - tp, 1.0, 0.5 * (1 + np.cos(math.pi * np.clip(ax - (X_in - tp), 0, tp) / tp)))
    win[ax > X_in] = 0.0          # the line tapered as for the far field (``kappa_tdse.far_field``)
    F = {c: z[f"F{a.E:g}_{c}"] * win for c in K.CONFIGS}
    A = {c: K.far_field(z[f"F{a.E:g}_{c}"], x, k, z["thetas"], X_in, tp) for c in K.CONFIGS}
    i0 = int(np.argmin(np.abs(x)))
    X = float(x[-1])
    print(f"{os.path.basename(a.stem)}: E = {a.E:g} E0, line z_f = {zf:.3f} lambda, window |x| <= {X:.1f} lambda")
    print(f"{'L':>8s} {'kappa(0)':>11s} {'max|k| |x|<=L/2':>16s} {'(rays to the window edge at)':>28s}")
    for L in a.L:
        P = {c: propagate(F[c], x, k, L - zf) for c in K.CONFIGS}
        eps = sum(K.SIGN[c] * P[c] for c in K.CONFIGS)
        kap = eps / P["ABC"][i0]
        m = np.abs(x) <= max(L / 2, 2.0)
        edge = math.degrees(math.atan2(X, L))
        print(f"{L:8.1f} {kap[i0]:11.3e} {np.max(np.abs(kap[m])):16.3e} {edge:24.0f} deg")
    th = z["thetas"]
    Pf = {c: np.abs(A[c]) ** 2 for c in K.CONFIGS}
    j0 = int(np.argmin(np.abs(th)))
    ef = sum(K.SIGN[c] * Pf[c] for c in K.CONFIGS) / Pf["ABC"][j0]
    print(f"{'inf':>8s} {ef[j0]:11.3e} {np.max(np.abs(ef[np.abs(th) <= math.radians(30)])):16.3e}   (|theta| <= 30 deg)")


if __name__ == "__main__":
    main()
