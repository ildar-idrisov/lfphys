# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C01 (review R-E4a): the energy-based hysteresis model of theories.models.iron_core, checked by independent means.

(a) the energy balance H dB = dw + dD on random paths, with the work ∫H dB and the dissipation Σκ|dJ| integrated
    numerically on 2·10⁵ sub-steps (not from the model's closed forms) and the stored energy u_k = ∫h dJ_k by quadrature;
(b) minor loops: closure after one cycle, area by the trapezoidal rule against ``cycle_loss``;
(c) the small-signal regime of the fitted LD core: the loss per cycle against the field amplitude (the staircase the
    finite κ grid gives; Rayleigh's law, loss ∝ Ĥ³, for comparison), the decay of a free LC oscillation's amplitude
    per cycle it implies, and the initial permeability;
(d) the fitted cells: Σ J_s, the largest cells, the polarisation at 10 kA/m (extrapolation).
Run: ./drun.sh c01 python /lf/reviews/2026-12-07_internal_EX4-devices/c01_core_model.py
"""
import argparse
import math

import numpy as np
from scipy.integrate import quad

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.parse_args()

from lfphys.theories.models import iron_core as ic  # noqa: E402

MU0 = ic.MU0
m = ic.ld_material()
rng = np.random.default_rng(20261207)


def L(x):
    x = np.asarray(x, float)
    out = np.empty_like(x)
    s = np.abs(x) < 1e-4
    out[s] = x[s] / 3 - x[s] ** 3 / 45
    xs = x[~s]
    out[~s] = 1 / np.tanh(xs) - 1 / xs
    return out


def B_of(H, h):
    return MU0 * H + float(np.sum(m.Js * L(h / m.a)))


print("== (a) energy balance on random paths, independent quadrature")
for trial in range(4):
    knots = np.concatenate([[0.0], rng.uniform(-1500, 1500, 9)])
    n_sub = 20000
    h = m.demagnetised()
    work = diss = 0.0
    Hprev, Bprev = 0.0, B_of(0.0, h)
    Jprev = m.Js * L(h / m.a)
    for k in range(len(knots) - 1):
        for H in np.linspace(knots[k], knots[k + 1], n_sub + 1)[1:]:
            h = np.clip(h, H - m.kappa, H + m.kappa)
            J = m.Js * L(h / m.a)
            B = MU0 * H + J.sum()
            work += 0.5 * (H + Hprev) * (B - Bprev)
            diss += float(np.sum(m.kappa * np.abs(J - Jprev)))
            Hprev, Bprev, Jprev = H, B, J
    # stored energy by quadrature of h dJ per cell (independent of the closed form x L − ln(sinh x / x))
    u = 0.0

    def dL(x):
        return 1 / 3 - x * x / 15 if abs(x) < 1e-3 else 1 / x ** 2 - 1 / math.sinh(x) ** 2
    for kap, a, js, hk in zip(m.kappa, m.a, m.Js, h):
        if hk != 0:
            u += quad(lambda s: s * js * dL(s / a) / a, 0.0, hk, limit=200, epsabs=0, epsrel=1e-12)[0]
    w = 0.5 * MU0 * Hprev ** 2 + u
    w_model = float(m.energy_density(Hprev, h))
    print(f"path {trial}: work {work:.6f} J/m3, stored (quad) {w:.6f} (model {w_model:.6f}), dissipated {diss:.6f}; "
          f"balance residual {(work - w - diss) / max(work, diss):.2e} (trapezoid on {n_sub} sub-steps per leg)")

print("\n== (b) minor loops: closure and area")
for (Hlo, Hhi, bias_from) in ((-50.0, 50.0, 0.0), (100.0, 300.0, 800.0), (-700.0, 200.0, -1000.0), (20.0, 60.0, 0.0)):
    _, h0 = m.sweep(np.array([bias_from, Hlo]))
    path = np.concatenate([np.linspace(Hlo, Hhi, 4001), np.linspace(Hhi, Hlo, 4001)[1:]])
    B1, h1 = m.sweep(path, h0)
    B2, h2 = m.sweep(path, h1)
    area = float(np.trapezoid(path, B2))
    print(f"[{Hlo:6.0f},{Hhi:6.0f}] after {bias_from:6.0f}: max|B(cycle2)-B(cycle1)| {np.max(np.abs(B2 - B1)):.2e} T"
          f" (first cycle from the bias), cycle 3 vs 2: {np.max(np.abs(m.sweep(path, h2)[0] - B2)):.1e} T; "
          f"area {area:.5f} vs cycle_loss {m.cycle_loss(Hlo, Hhi):.5f} J/m3")

print("\n== (c) small-signal regime of the fitted core (symmetric loops ±Ĥ about the demagnetised state)")
kap_sorted = np.sort(np.unique(m.kappa))
print("pinning fields with J_s > 0 (A/m):", ", ".join(f"{k:g}" for k in kap_sorted[:8]), "…")
print(" Ĥ (A/m)  B̂ (T)    loss/cycle (J/m3)  Q_core=2πW/ΔW   Rayleigh-like loss ∝ Ĥ³ through the Ĥ=40 point")
ref_H = 40.0
ref_loss = m.cycle_loss(-ref_H, ref_H)
for Hh in (1.0, 2.0, 2.5, 3.0, 5.0, 10.0, 14.9, 15.1, 20.0, 27.4, 27.6, 30.0, 40.0, 60.0, 100.0):
    _, h0 = m.sweep(np.array([Hh, -Hh, Hh, -Hh]))
    Bt, _ = m.sweep(np.array([Hh]), h0)
    W = 0.5 * Bt[0] * Hh                       # peak stored energy density (linear estimate)
    dW = m.cycle_loss(-Hh, Hh)
    Q = 2 * math.pi * W / dW if dW > 0 else math.inf
    print(f" {Hh:6.1f}  {Bt[0]:.4f}   {dW:14.6f}   {Q:12.1f}     {ref_loss * (Hh / ref_H) ** 3:12.6f}")
mu_i = (MU0 + float(np.sum(np.where(m.kappa == 0, m.Js / (3 * m.a), 0.0)))) / MU0
print(f"initial relative permeability (reversible cells only): {mu_i:.1f};  drawn initial curve at 0.05 T: "
      f"{0.05 / (MU0 * 26.0):.0f} (B/µ0H)")
print("[a cell with pinning κ moves only when the field swing exceeds 2κ: below Ĥ = 5 A/m (the smallest κ > 0) the fitted core "
      "is lossless, and the loss steps at Ĥ = κ_k]")

print("\n== (d) the fitted cells")
print(f"cells {m.K}, ΣJ_s {m.J_sat:.4f} T; largest: " + ", ".join(
    f"(κ {k:g}, a {a:g}, J_s {j:.3f})" for k, a, j in sorted(zip(m.kappa, m.a, m.Js), key=lambda r: -r[2])[:4]))
for H in (1e3, 3e3, 1e4, 3e4):
    print(f"anhysteretic B at {H:7.0f} A/m: {float(m.anhysteretic(H)):.4f} T")
