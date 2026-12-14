# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 design, step D-R03b: how the norm left in the domain decays with time in one closure's run of a set's variant
(``kappa_convergence.SETS``), and where it sits. Used to decide the end time that the leftover check of
``kappa_tdse.compute`` needs (norm_left <= 1e-2 kappa_scale^2) for the large plates of set A (a = 3, 4 lambda), which
reached t_max = 60 unsettled.

Every ``--every`` steps it prints t, the norm, and the norm's shares in five regions: the source side (z < -w/2 outside
the absorbers), the plate (|z| <= w/2: the slit channels and the wall), the space behind the plate (w/2 < z, outside
the absorbers), the side absorbers (|x| > X - abs_w) and the end absorbers in z. Then it fits log(norm) against t
(exponential) and against log t (power law) over the trace's second half, and extrapolates both to the target norm.

Usage: python norm_trace.py --set A --variant a2 --config ABC --t-max 80 [--every 200] [--target 3e-9]
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kappa_convergence as KC  # noqa: E402
import kappa_tdse as K  # noqa: E402


def spectrum(psi, g, p, regions, t):
    """The leftover outside the absorbers: its plane-wave content (2-D FFT), as energy E/E0 = |k|^2/k0^2 and as the
    angle of k to the plate's normal, and its distribution in x (inside the slits' span |x| <= d + a or outside)."""
    x, z = g.axes
    m = regions["src"] | regions["plate"] | regions["behind"]
    f = np.where(m, psi, 0.0)
    P = np.abs(np.fft.fft2(f)) ** 2
    kx = 2 * math.pi * np.fft.fftfreq(len(x), x[1] - x[0])
    kz = 2 * math.pi * np.fft.fftfreq(len(z), z[1] - z[0])
    KX, KZ = np.meshgrid(kx, kz, indexing="ij")
    E = (KX**2 + KZ**2) / K.K0**2
    ang = np.degrees(np.arctan2(np.abs(KX), np.abs(KZ)))
    P = P / P.sum()
    print(f"# leftover spectrum at t = {t:.2f} (outside the absorbers):")
    eb = [0, 0.05, 0.2, 0.5, 0.7, 0.85, 1.0, 1.15, 1.3, 1.6, 2.5, 1e9]
    print("#   E/E0 bins: " + " ".join(f"[{lo:g},{hi:g}):{P[(E >= lo) & (E < hi)].sum():.3f}" for lo, hi in zip(eb, eb[1:])))
    ab = [0, 30, 60, 80, 90.01]
    print("#   angle to the normal (deg): " + " ".join(f"[{lo:g},{hi:g}):{P[(ang >= lo) & (ang < hi)].sum():.3f}"
                                                   for lo, hi in zip(ab, ab[1:])))
    rho = np.abs(f) ** 2
    span = (np.abs(x) <= p["d"] + p["a"])[:, None]
    print(f"#   x: share inside |x| <= d + a: {rho[span & m].sum() / rho[m].sum():.3f}")
    zb = [-1e9, -0.5 * p["w"], 0.5 * p["w"], 0.5 * p["w"] + 2, 0.5 * p["w"] + 6, 1e9]
    print("#   z: " + " ".join(f"[{lo:.1f},{hi:.1f}):{rho[(m & ((z >= lo) & (z < hi))[None, :])].sum() / rho[m].sum():.3f}"
                           for lo, hi in zip(zb, zb[1:])))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", default="A")
    ap.add_argument("--variant", default="a2")
    ap.add_argument("--config", default="ABC", choices=K.CONFIGS)
    ap.add_argument("--t-max", type=float, default=80.0)
    ap.add_argument("--every", type=int, default=200, help="steps between samples")
    ap.add_argument("--target", type=float, default=3e-9, help="the norm the leftover check needs")
    ap.add_argument("--spectrum-at", type=float, default=0.0,
                    help="at the first sample t >= this, print the leftover's energy and direction spectrum (0: off)")
    a = ap.parse_args()
    os.environ.setdefault("LFPHYS_NO_GPU", "1")
    from lfphys.core.quantum import schrodinger_nd as S
    p = KC.params(a.set, a.variant)
    g, z_src = K.build(p)
    V, W = K.potentials(p, g, a.config)
    dt = p["dtE"] / K.E0
    so = S.SplitOperator(S.Hamiltonian(g, V=V, W=W), dt, force_cpu=True, why="design D-R03b norm trace")
    psi = g.gaussian((0.0, z_src), (0.0, K.K0), (p["sx"], p["sz"]))
    x, z = g.axes
    zlo_in = z[0] + p["abs_w"]
    zhi_in = p["L"] + p["screen_gap"]
    side = np.abs(x) > (p["X"] - p["abs_w"])
    regions = {
        "src": (~side)[:, None] & ((z > zlo_in) & (z < -0.5 * p["w"]))[None, :],
        "plate": (~side)[:, None] & (np.abs(z) <= 0.5 * p["w"])[None, :],
        "behind": (~side)[:, None] & ((z > 0.5 * p["w"]) & (z < zhi_in))[None, :],
        "side_abs": np.broadcast_to(side[:, None], g.shape),
        "end_abs": (~side)[:, None] & ((z <= zlo_in) | (z >= zhi_in))[None, :],
    }
    cell = g.dV
    print(f"# {a.set}/{a.variant} config {a.config}: grid {list(g.shape)}, dt {dt:.4g}, z_src {z_src:.2f}, "
          f"L {p['L']:g}, X {p['X']:g}; sample every {a.every} steps")
    print(f"{'t':>8s} {'norm':>10s} " + " ".join(f"{k:>9s}" for k in regions) + f" {'s':>6s}")
    nmax = int(math.ceil(a.t_max / dt))
    ts, ns = [], []
    t0 = time.time()
    n = 0
    while n < nmax:
        psi = so.step(psi, a.every)
        n += a.every
        t = n * dt
        rho = np.abs(psi) ** 2
        tot = so.norm(psi)
        shares = {k: float(np.sum(rho[m])) * cell / tot if tot > 0 else 0.0 for k, m in regions.items()}
        ts.append(t)
        ns.append(tot)
        print(f"{t:8.2f} {tot:10.3e} " + " ".join(f"{shares[k]:9.2e}" for k in regions) + f" {time.time() - t0:6.0f}",
              flush=True)
        if a.spectrum_at and t >= a.spectrum_at:
            spectrum(psi, g, p, regions, t)
            a.spectrum_at = 0.0
    ts, ns = np.array(ts), np.array(ns)
    half = ts >= 0.5 * ts[-1]
    if half.sum() >= 3:
        pe = np.polyfit(ts[half], np.log(ns[half]), 1)
        pp = np.polyfit(np.log(ts[half]), np.log(ns[half]), 1)
        te = (math.log(a.target) - pe[1]) / pe[0] if pe[0] < 0 else float("inf")
        tp = math.exp((math.log(a.target) - pp[1]) / pp[0]) if pp[0] < 0 else float("inf")
        print(f"# second half t >= {0.5 * ts[-1]:.1f}: exponential e-fold time {-1 / pe[0]:.2f} -> norm {a.target:g} at "
              f"t = {te:.1f}; power law exponent {pp[0]:.2f} -> t = {tp:.1f}")


if __name__ == "__main__":
    main()
