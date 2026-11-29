# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX3 electricity design (2026-11-29), the research bench «the light-second circuit» in the transmission-line (TEM)
picture: (1) Lenz (arXiv:2501.03896) reproduced twice, by the paper's own recursion (its Appendix C) and by an
independent Bergeron (method-of-characteristics) step of the same network; (2) Abbott's two claims in Veritasium's
«bigcircuit» slides (matched lamp: half the voltage at once, full after a round trip; Z0 ten times larger: about a
tenth, then a stepwise exponential rise); (3) the Veritasium geometry with lossless wires: Z0 of a two-wire line, the
lamp's first voltage and power, the staircase and its time constant; (4) the same with real copper wires: the
internal impedance of a round wire (exact, modified Bessel functions), the line's DC resistance, the lamp current in
time by a numerical inverse Laplace transform (Talbot, mpmath) of I(s) = V / (s (R + 2 Z_in(s))), Z_in = Z_c tanh(γ l).
Constants: scipy.constants (CODATA); copper 1.7241e-8 ohm m at 20 °C (NBS Handbook 100, 100/58 microhm cm).
argv[1]: the report file."""
import math
import sys

import mpmath as mp
import numpy as np
from scipy import constants as K

OUT = open(sys.argv[1], "w") if len(sys.argv) > 1 else sys.stdout


def say(*a):
    print(*a, file=OUT)


ETA0 = K.mu_0 * K.c
RHO_CU = 100 / 58 * 1e-8            # ohm m, 20 °C, NBS Handbook 100


def z0_two_wire(D, a):
    """Characteristic impedance of two parallel round wires, centre spacing D, radius a, in vacuum (exact TEM)."""
    return ETA0 / math.pi * math.acosh(D / (2 * a))


# ---------------------------------------------------------------- (1) Lenz, two methods
def lenz_recursion(Z, R, U, N):
    """Appendix C of arXiv:2501.03896, line by line."""
    Ul = [Z / (2 * Z + R) * U]
    Ur = [(Z + R) / (2 * Z + R) * U - U]
    r = R / (R + 2 * Z)
    t = 2 * Z / (2 * Z + R)
    for i in range(N - 1):
        Ul.append(Ul[i] - Ul[i] - r * Ul[i] - t * Ur[i])
        Ur.append(Ur[i] - Ur[i] - r * Ur[i] - t * Ul[i])
    return [U + b - a for a, b in zip(Ul, Ur)]


def bergeron(Z, R, U, N):
    """Independent: the loop source - right line - lamp - left line, both lines lossless, shorted at the far end,
    one-way delay tau; at the port v = Z i + 2 v_minus, v_minus(t) = -v_plus(t - 2 tau), v_plus = v - v_minus.
    Returns the lamp voltage R i in each interval [2 n tau, 2 (n+1) tau)."""
    vm = 0.0
    out = []
    for _ in range(N):
        i = (U - 4 * vm) / (R + 2 * Z)
        v = Z * i + 2 * vm
        vp = v - vm
        out.append(R * i)
        vm = -vp
    return out


say("== (1) Lenz 2025, coax Z = 50 ohm shorted at 10 m, U = 2.5 V (the paper's Appendix C and an independent Bergeron step)")
for R in (150.0, 30.0):
    a = lenz_recursion(50.0, R, 2.5, 10)
    b = bergeron(50.0, R, 2.5, 10)
    say(f"R = {R:.0f} ohm  recursion: " + " ".join(f"{x:.4f}" for x in a))
    say(f"             Bergeron : " + " ".join(f"{x:.4f}" for x in b))
    say(f"             max |difference| = {max(abs(x - y) for x, y in zip(a, b)):.2e} V; steady U = {2.5:.4f} V")

# ---------------------------------------------------------------- (2) Abbott
say("\n== (2) Abbott (bigcircuit slides): lamp voltage / V per round trip, lossless shorted lines")
for label, R, Z in (("matched, R = 2 Z0", 2.0, 1.0), ("Z0 ten times R/2, R = 0.2 Z0", 0.2, 1.0)):
    s = bergeron(Z, R, 1.0, 60)
    n95 = next(k for k, x in enumerate(s) if x >= 0.95)
    say(f"{label}: " + " ".join(f"{x:.4f}" for x in s[:8]) + f" ... ; 95 % after {n95} round trips")
    say(f"   exponential limit: the shorted lines are inductances Z0 tau_1 each, so tau = 2 Z0 tau_1 / R and "
        f"tau / round trip = Z0 / R = {Z / R:.2f}")

# ---------------------------------------------------------------- (3) Veritasium, lossless
say("\n== (3) Veritasium geometry: gap D = 1 m, wire radius a (not given in the video: 1 mm assumed), lines 0.5 light-"
    "second per side")
D, a = 1.0, 1e-3
Z0 = z0_two_wire(D, a)
say(f"Z0 = (eta0/pi) acosh(D/2a) = {Z0:.2f} ohm (eta0 = {ETA0:.4f}); a = 0.5 mm: {z0_two_wire(D, 0.5e-3):.1f}; "
    f"a = 5 mm: {z0_two_wire(D, 5e-3):.1f}")
V = 12.0
for lab, R in (("12 V 5 W lamp hot, R = V^2/P", 12.0 ** 2 / 5.0), ("its cold filament, R_hot/15.58 (ex3e_devices, 2700 K)", 12.0 ** 2 / 5.0 / 15.58)):
    i0 = V / (R + 2 * Z0)
    say(f"{lab}: R = {R:.3f} ohm; first current {i0 * 1e3:.3f} mA, lamp voltage {i0 * R:.4f} V "
        f"({i0 * R / V * 100:.3f} % of V), power {i0 ** 2 * R * 1e3:.4f} mW ({i0 ** 2 * R / 5.0 * 100:.5f} % of 5 W)")
    tau1 = 0.5                       # s, one-way delay of each side's line
    tau = 2 * Z0 * tau1 / R          # L/R with L = 2 Z0 tau1
    say(f"   lossless staircase: steps every {2 * tau1:.1f} s; exponential time constant 2 Z0 tau1 / R = {tau:.1f} s")
    s = bergeron(Z0, R, V, 4000)
    n90 = next(k for k, x in enumerate(s) if x >= 0.9 * V)
    say(f"   90 % of V after {n90} round trips = {n90 * 2 * tau1:.0f} s")

# ---------------------------------------------------------------- (4) real copper
say("\n== (4) real copper wires (rho = 1.7241e-8 ohm m at 20 °C), D = 1 m, a = 1 mm, each side 1.5e8 m")
mp.mp.dps = 30
sigma = 1 / RHO_CU
L_ext = K.mu_0 / math.pi * math.acosh(D / (2 * a))
C_ = math.pi * K.epsilon_0 / math.acosh(D / (2 * a))
ell = K.c * 0.5
Rdc1 = RHO_CU / (math.pi * a * a)
say(f"R' (DC, one wire) = {Rdc1 * 1e3:.4f} mohm/m; loop of 4 x {ell:.4g} m = {4 * ell * Rdc1:.4g} ohm; "
    f"L' = {L_ext * 1e6:.4f} uH/m, C' = {C_ * 1e12:.4f} pF/m")
say(f"steady current 12 V / ({4 * ell * Rdc1:.4g} + R): {12 / (4 * ell * Rdc1) * 1e6:.3f} uA")
say(f"wire radius for a DC loop resistance equal to 28.8 ohm: {math.sqrt(RHO_CU * 4 * ell / (math.pi * 28.8)):.3f} m")
say(f"diffusion time of the RC line over its length, R'C' l^2 (two wires): {2 * Rdc1 * C_ * ell ** 2:.4g} s")
say(f"low-loss attenuation at high frequency is larger still (skin effect); DC alone: alpha l = R'l/(Z0) = "
    f"{2 * Rdc1 * ell / (2 * Z0):.4g} nepers")


def z_int(s):
    """Internal impedance per unit length of a round wire (exact): Z = (k / (2 pi a sigma)) I0(ka)/I1(ka),
    k = sqrt(s mu0 sigma)."""
    k = mp.sqrt(s * K.mu_0 * sigma)
    x = k * a
    if abs(x) > 400:
        ratio = 1 + 1 / (2 * x) + 3 / (8 * x * x)
    else:
        ratio = mp.besseli(0, x) / mp.besseli(1, x)
    return k / (2 * mp.pi * a * sigma) * ratio


def lamp_current(R, t, lossy=True, method="talbot"):
    def F(s):
        zs = (2 * z_int(s) if lossy else 0) + s * L_ext
        ys = s * C_
        zc = mp.sqrt(zs / ys)
        g = mp.sqrt(zs * ys)
        zin = zc * mp.tanh(g * ell)
        return V / (s * (R + 2 * zin))
    return float(mp.invertlaplace(F, t, method=method))


R = 12.0 ** 2 / 5.0 / 15.58
say(f"\nlamp current with copper wires (cold filament R = {R:.3f} ohm), inverse Laplace by two methods "
    f"(Talbot; de Hoog): the lossless line is the staircase above (its poles on the imaginary axis defeat both)")
say("  (the two inversions share mpmath's machinery, so their agreement checks the inversion only; the independent "
    "check is the closed form of the semi-infinite RC line, i = (V/2) sqrt(C'/(pi R' t)) with R' of both wires, valid "
    "for L'/R' << t << R'C' l^2, and the DC limit)")
say(f"{'t, s':>10} {'Talbot, mA':>12} {'de Hoog, mA':>12} {'rel. diff':>10} {'RC line, mA':>12} {'lamp power, uW':>15}")
for t in (1e-8, 1e-7, 1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 0.1, 0.3, 0.9, 1.5, 10.0, 100.0, 1000.0, 1e4):
    cu = lamp_current(R, t, lossy=True)
    cu2 = lamp_current(R, t, lossy=True, method="dehoog")
    rc = V / 2 * math.sqrt(C_ / (math.pi * 2 * Rdc1 * t))
    say(f"{t:10.3g} {cu * 1e3:12.6f} {cu2 * 1e3:12.6f} {abs(cu - cu2) / abs(cu):10.2e} {rc * 1e3:12.6f} "
        f"{cu * cu * R * 1e6:15.4f}")
say(f"(the lossless line: {V / (R + 2 * Z0) * 1e3:.4f} mA until the first return at 1 s; DC limit with copper "
    f"{V / (R + 4 * ell * Rdc1) * 1e3:.6f} mA)")

# energy delivered to the cold lamp by the copper line's current, and the filament's adiabatic warming (an upper bound:
# no radiation, no conduction); the lamp's mass from ex3e_devices.txt (12 V 5 W at 2700 K: 911.96 ug) and c_p of
# tungsten at 300 K from the White-Minges fit (J/(mol K) / 0.18384 kg/mol)
ts = np.logspace(-9, 4, 131)
cur = np.array([lamp_current(R, t, lossy=True) for t in ts])
E = np.trapezoid(cur * cur * R, ts) + cur[0] ** 2 * R * ts[0]
T = 300.0
cp = (21.868372 + 8.068661e-3 * T - 3.756196e-6 * T ** 2 + 1.075862e-9 * T ** 3 + 1.406637e4 / T ** 2) / 0.18384
m = 911.96e-9
say(f"\nenergy into the cold lamp (R = {R:.3f} ohm) from 0 to 1e4 s with copper wires: {E:.4e} J "
    f"(of it before 1 ms: {np.trapezoid((cur * cur * R)[ts <= 1e-3], ts[ts <= 1e-3]):.3e} J); the filament's adiabatic "
    f"warming E / (m c_p) = {E / (m * cp) * 1e3:.3f} mK (m = {m * 1e9:.2f} ug, c_p(300 K) = {cp:.1f} J/(kg K))")
