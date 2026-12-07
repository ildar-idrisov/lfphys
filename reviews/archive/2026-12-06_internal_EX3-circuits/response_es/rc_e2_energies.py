# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""E2 (response): the devices' stored energies against the quadrature of Σ v dq along a path (diode, MOSFET) and of F dΦ
(the ETD 39). Run: drun.sh es2 python .../response_es/rc_e2_energies.py"""
import numpy as np, math
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import circuit_devices as CD
gx, gw = np.polynomial.legendre.leggauss(64)
def path_integral(dev, x0, x1, nseg=200):
    """∫ Σ_rows v dq along the straight path x0 → x1 (node rows only: terminals and internal v-kind)."""
    x0, x1 = np.asarray(x0, float), np.asarray(x1, float)
    nterm = len(dev.terminals)
    kinds = [k for _, k, _ in dev.internal_kinds]
    vrow = np.array([True] * nterm + [k == "v" for k in kinds])
    tot = 0.0
    edges = np.linspace(0, 1, nseg + 1)
    for a, b in zip(edges[:-1], edges[1:]):
        for xi, wi in zip(gx, gw):
            s = a + (b - a) * (xi + 1) / 2
            x = x0 + s * (x1 - x0)
            f, q, jf, jq = dev.evaluate(x)
            dq = jq @ (x1 - x0)
            tot += (b - a) / 2 * wi * float(np.sum(x[vrow] * dq[vrow]))
    return tot
d = CD.Diode(CD.D1N4007)
for x0, x1 in (([0, 0, 0], [0.8, 0, 0.79]), ([0, 0, 0], [-400, 0, -400]), ([1, 0.2, 0.9], [-3, 0.5, -2.0]), ([0,0,0],[0.4,0,0.45])):
    E = d.stored_energy(x1) - d.stored_energy(x0); P = path_integral(d, x0, x1)
    print("diode", x1, E, P, (E-P)/max(abs(P),1e-300))
m = CD.Mosfet(CD.MOSFETS["ipa60r280cfd7"])
rng = np.random.default_rng(1)
for x1 in ([400, 0, 0, 0, 0], [5, 12, 0, 11, -0.2], [-0.7, 0, 0, 0.0, 0.0], [30, 3, 1, 4, 0.5]):
    x0 = np.zeros(5)
    E = m.stored_energy(x1) - m.stored_energy(x0); P = path_integral(m, x0, x1, 400)
    print("mosfet", x1, E, P, (E-P)/max(abs(P),1e-300))
tf = CD.etd39_transformer()
W = 2
for phi in (1e-5, 6e-5, 8e-5):
    x1 = np.array([0, 0, 0, 0, 0.3, -2.0, phi]); x0 = np.zeros(7)
    E = tf.stored_energy(x1) - tf.stored_energy(x0)
    # magnetic: ∫ F dΦ numerically + leakage ½Lσ i² (winding rows are "i": not node rows) -> direct
    ph = np.linspace(0, phi, 20001); F = np.array([tf.mmf(p)[0] for p in ph])
    num = np.trapezoid(F, ph) + 0.5 * tf.Ls[0] * 0.3**2
    print("ferrite", phi / tf.core.shape.Ae, E, num, (E-num)/num, "B_end", tf.core.B_end)
