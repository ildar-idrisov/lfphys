# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 R03, step F3: the amplitude reflection of the window's absorbing faces, which sets R03's far-field floor at one
energy. ``schrodinger_nd.layer_reflection`` returns probabilities (R, T); the amplitude is sqrt(R). For the layer
W0 (s/w)^p the reflection comes from the face, where the p-th derivative of W jumps: in the Born approximation
|r| ~ p! (W0/w^p) m / (hbar^2 k (2k)^(p+1)) (hbar = m = 1), 1.76e-4 at E0 for the prototype's quadratic 6-lambda
layer of 2 E0. Two routes per layer: the stationary 1-D transfer matrices (``layer_reflection``) and a run of the
split operator (a packet uniform along the line through a recorded line into the face and back; the line's incoming
and outgoing parts from ``line_spectrum``'s record, |a-/a+|), at energies across S1's band, at normal incidence;
then ``layer_reflection`` at oblique incidence (k_n = k cos(theta)).

Usage: python r03_floor_layers.py
"""
from __future__ import annotations

import argparse
import math
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.normpath(os.path.join(_HERE, "..", "..", ".."))
for _p in ("lfphys",):
    _p = os.path.join(_REPO, _p)
    if _p not in sys.path:
        sys.path.append(_p)

K0 = 2 * math.pi
E0 = 0.5 * K0 * K0
LAYERS = [("prototype S1, low (quadratic, 6 lambda, 2 E0)", 2, 6.0, 2.0),
          ("prototype S1, high (quadratic, ~7 lambda, 2 E0)", 2, 7.0, 2.0),
          ("F3 (power 4, 8 lambda, 4 E0)", 4, 8.0, 4.0),
          ("F3 variant (power 4, 10 lambda, 4 E0)", 4, 10.0, 4.0),
          ("F3 variant (power 6, 8 lambda, 4 E0)", 6, 8.0, 4.0),
          ("F3 variant (power 4, 8 lambda, 2 E0)", 4, 8.0, 2.0)]


def in_run(p, w, W0, Es, h=1 / 16):
    """|a-/a+| on a line at z = 5 from a run: a packet (sigma 2, k0) from z = -10 into the high face at the top of a
    periodic window [-30, 30) (the same layer at the bottom), recorded until it is gone."""
    from lfphys.core.quantum import line_spectrum as LS
    from lfphys.core.quantum import schrodinger_nd as S
    n = int(round(60 / h))
    g = S.Grid((4, n), (0.25, h), center=(0.0, 0.0))
    W = S.absorbing_layer(g, 1, "high", w, W0 * E0, p) + S.absorbing_layer(g, 1, "low", w, W0 * E0, p)
    op = S.SplitOperator(S.Hamiltonian(g, W=W), 0.1 / E0, force_cpu=True, why="RB1 F3 layers")
    z = g.axes[1][None, :]
    psi = np.broadcast_to(np.exp(-(z + 10.0) ** 2 / 16 + 1j * K0 * z), g.shape).copy()
    iz = int(np.argmin(np.abs(g.axes[1] - 5.0)))
    rec = LS.LineRecorder(g, 1, iz, Es * E0, order=16)
    run = LS.LineRun(op, psi, lines=[rec])
    run.advance(int(round(16.0 / op.dt)))
    k = LS.wavenumber(Es * E0)
    F, dF = rec.F[:, 0], rec.dF[:, 0]
    return np.abs((F - dF / (1j * k)) / (F + dF / (1j * k))), run.norm() / g.norm(psi)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.parse_args()
    from lfphys.core.quantum.schrodinger_nd import layer_reflection
    Es = np.array([0.6, 0.8, 0.9, 1.0, 1.1, 1.2, 1.4])
    k = K0 * np.sqrt(Es)
    print("amplitude reflection |r| of an absorbing face at normal incidence; E/E0 =", " ".join(f"{e:g}" for e in Es))
    for name, p, w, W0 in LAYERS:
        R, _ = layer_reflection(k, w, W0 * E0, 1.0, power=p, slices=6000)
        r_run, left = in_run(p, w, W0, Es)
        born = math.factorial(p) * (W0 * E0 / w**p) / (k * (2 * k) ** (p + 1))
        print(f"{name}:")
        print("   transfer matrices sqrt(R): " + " ".join(f"{math.sqrt(x):.2e}" for x in R))
        print("   run, |a-/a+| on a line:    " + " ".join(f"{x:.2e}" for x in r_run) + f"   (norm left {left:.1e})")
        print("   Born, face term:           " + " ".join(f"{x:.2e}" for x in born))
    print("oblique incidence (layer_reflection, sqrt(R)) at E0, theta from the layer's normal:")
    th = np.array([0.0, 30.0, 45.0, 60.0, 65.0, 70.0, 75.0, 80.0])
    print("   theta/deg: " + " ".join(f"{t:8.0f}" for t in th))
    for name, p, w, W0 in LAYERS:
        R, _ = layer_reflection(K0 * np.cos(np.radians(th)), w, W0 * E0, 1.0, power=p, slices=6000)
        print(f"   {name[:40]:40s}" + " ".join(f"{math.sqrt(x):8.1e}" for x in R))


if __name__ == "__main__":
    main()
