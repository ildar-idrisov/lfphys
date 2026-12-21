# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 R03, step F3: the achieved errors of C3's checks (``lfphys/tests/test_line_spectrum.py`` asserts tolerances;
this prints the values on the same set-ups): a free packet's line spectrum F_E against its closed form (a packet plane
in x: exact; a 2-D Gaussian: one quadrature over kx), the angular spectrum's composition and evanescent decay, the far
field's normalisation (int |A|^2 dtheta = the line's stationary flux), this module's propagation against
``core.optics.angular_spectrum`` (an independent implementation of the same sum), the outgoing split of a field
with a returning part, and the error of the order-16 centred difference used for normal derivatives. Units: lengths
in lambda, hbar = m = 1, E0 = 2 pi^2.

Usage: python r03_floor_c3_checks.py
"""
from __future__ import annotations

import argparse
import math
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.normpath(os.path.join(_HERE, "..", "..", ".."))
if os.path.join(_REPO, "lfphys") not in sys.path:
    sys.path.append(os.path.join(_REPO, "lfphys"))

K0 = 2 * math.pi
E0 = 0.5 * K0 * K0


def _phi(k, sigma, k0, z0):
    return (8 * math.pi * sigma**2) ** 0.25 * np.exp(-sigma**2 * (k - k0) ** 2 + 1j * (k0 - k) * z0)


def _G(eps, z, sigma, k0, z0):
    eps = np.asarray(eps, float)
    K = np.sqrt(np.maximum(2 * eps, 0.0))
    Ks = np.where(K > 0, K, 1.0)
    a, b = _phi(K, sigma, k0, z0) * np.exp(1j * K * z), _phi(-K, sigma, k0, z0) * np.exp(-1j * K * z)
    return np.where(K > 0, (a + b) / Ks, 0.0), np.where(K > 0, 1j * (a - b), 0.0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.parse_args()
    from lfphys.core.optics import angular_spectrum as AS
    from lfphys.core.quantum import line_spectrum as LS
    from lfphys.core.quantum import schrodinger_nd as S
    dt = 0.1 / E0
    # 1. plane in x: F_E(x) = e^{iqx} G(E - q^2/2), sampled exactly at the run's steps
    g = S.Grid((8, 48), (0.25, 1 / 16), center=(0.0, 3.0))
    q = 2 * math.pi / 2.0
    iz = int(np.argmin(np.abs(g.axes[1] - 3.0)))
    Es = np.linspace(0.6, 1.6, 41) * E0 + 0.5 * q * q
    rec = LS.LineRecorder(g, 1, iz, Es, order=16)
    gz = S.Grid((48,), 1 / 16, center=(3.0,))
    for n in range(int(math.ceil(10.0 / dt)) + 1):
        t = n * dt
        rec.sample(np.exp(1j * q * g.axes[0][:, None] - 0.5j * q * q * t)
                   * gz.free_gaussian(t, (-22.0,), (K0,), (2.0,))[None, :], t)
    G, dG = _G(Es - 0.5 * q * q, g.axes[1][iz], 2.0, K0, -22.0)
    ph = np.exp(1j * q * g.axes[0])[None, :]
    ref, dref = ph * G[:, None], ph * dG[:, None]
    e1, d1 = np.max(np.abs(rec.F - ref)) / np.max(np.abs(ref)), np.max(np.abs(rec.dF - dref)) / np.max(np.abs(dref))
    print(f"1. packet plane in x, 41 energies 0.6..1.6 E0: max|F - closed form| = {e1:.2e} of the peak; normal "
          f"derivative (order 16, h = 1/16) {d1:.2e}")
    # 2. 2-D Gaussian: one quadrature over kx
    g = S.Grid((96, 24), (1 / 8, 1 / 16), center=(0.0, 3.0))
    iz = int(np.argmin(np.abs(g.axes[1] - 3.0)))
    Es = np.array([0.7, 0.85, 1.0, 1.2, 1.4]) * E0
    rec = LS.LineRecorder(g, 1, iz, Es, span=(-5.0, 5.0), order=16)
    for n in range(int(math.ceil(16.0 / dt)) + 1):
        rec.sample(g.free_gaussian(n * dt, (0.0, -22.0), (0.0, K0), (2.0, 2.0)), n * dt)
    kx = np.linspace(-6.0, 6.0, 4001)
    wk = np.full(kx.size, kx[1] - kx[0])
    errs, derrs = [], []
    for i, E in enumerate(Es):
        Gz, dGz = _G(E - 0.5 * kx * kx, g.axes[1][iz], 2.0, K0, -22.0)
        M = np.exp(1j * np.outer(rec.x, kx))
        ref = M @ (wk * _phi(kx, 2.0, 0.0, 0.0) * Gz) / (2 * math.pi)
        dref = M @ (wk * _phi(kx, 2.0, 0.0, 0.0) * dGz) / (2 * math.pi)
        errs.append(np.max(np.abs(rec.F[i] - ref)) / np.max(np.abs(ref)))
        derrs.append(np.max(np.abs(rec.dF[i] - dref)) / np.max(np.abs(dref)))
    print(f"2. 2-D Gaussian (sigma 2, 2), 5 energies 0.7..1.4 E0: max|F - closed form| = {max(errs):.2e} of the peak; "
          f"derivative {max(derrs):.2e}")
    # 3. composition, evanescent decay
    rng = np.random.default_rng(1)
    n, dx = 256, 1 / 8
    F = rng.normal(size=n) + 1j * rng.normal(size=n)
    a = LS.angular_propagate(LS.angular_propagate(F, dx, K0, 0.7, pad=1), dx, K0, 1.9, pad=1)
    b = LS.angular_propagate(F, dx, K0, 2.6, pad=1)
    x = np.arange(n) * dx
    qe = 2 * math.pi * 40 / (n * dx)
    out = LS.angular_propagate(np.exp(1j * qe * x), dx, K0, 1.3, pad=1)
    kz = math.sqrt(qe * qe - K0 * K0)
    ev = np.max(np.abs(out - np.exp(1j * qe * x - kz * 1.3)))
    print(f"3. periodic window: dz 0.7 then 1.9 against 2.6: {np.max(np.abs(a - b)) / np.max(np.abs(b)):.2e}; an "
          f"evanescent component (q = {qe / K0:.3f} k) after 1.3: {ev:.2e} (its size exp(-1.3 |k_z|) = "
          f"{math.exp(-kz * 1.3):.2e})")
    # 4. far field's normalisation and the optics route
    n = 512
    x = (np.arange(n) - n // 2) * dx
    F = np.exp(-x**2 / 8 + 1j * 1.5 * x) + 0.4 * np.exp(-(x - 5) ** 2 / 2)
    th = np.linspace(-math.pi / 2, math.pi / 2, 20001)
    P = float(np.sum(np.abs(LS.far_field(F, x, K0, th)) ** 2) * (th[1] - th[0]))
    J = float(np.sum(LS.line_flux(F, dx, K0, 3.0, pad=4)) * dx)
    ours, theirs = LS.angular_propagate(F, dx, K0, 2.5, pad=4), AS.propagate(F, dx, K0, 2.5, pad=4)
    rel = np.max(np.abs(ours - theirs)) / np.max(np.abs(theirs))
    print(f"4. int |A|^2 dtheta against the stationary flux 3 lambda beyond: relative {abs(P - J) / J:.2e}; this "
          f"module's propagation against core.optics.angular_spectrum: {rel:.2e}")
    # 5. outgoing split
    n = 256
    x = (np.arange(n) - n // 2) * dx
    rng = np.random.default_rng(3)
    Fp, F, dF = (np.zeros(n, complex) for _ in range(3))
    for m_ in (-30, -7, 0, 4, 19, 27):
        qq = 2 * math.pi * m_ / (n * dx)
        kzz = math.sqrt(K0 * K0 - qq * qq)
        a_, b_ = rng.normal() + 1j * rng.normal(), rng.normal() + 1j * rng.normal()
        e = np.exp(1j * qq * x)
        Fp += a_ * e
        F += (a_ + b_) * e
        dF += 1j * kzz * (a_ - b_) * e
    err = np.max(np.abs(LS.outgoing(F, dF, dx, K0, pad=1) - Fp)) / np.max(np.abs(Fp))
    print(f"5. outgoing part of six outgoing + six returning plane waves: {err:.2e}")
    # 6. the order-16 finite difference of a recorded normal derivative (and of the run's flux planes)
    w16 = S.fd_weights(16)
    j = np.arange(-8, 9)
    for h in (1 / 8, 1 / 16):
        errs = [abs(np.sum(w16 * np.sin(j * kk * h)) / h - kk) / kk for kk in K0 * np.array([0.8, 1.0, 1.2])]
        print(f"6. centred difference of order 16 at h = 1/{round(1 / h)}: relative error of d/dz e^(ikz) at k/k0 = "
              f"0.8, 1, 1.2: " + ", ".join(f"{e:.1e}" for e in errs))


if __name__ == "__main__":
    main()
