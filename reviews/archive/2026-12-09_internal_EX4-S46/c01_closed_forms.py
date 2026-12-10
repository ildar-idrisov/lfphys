# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C01 (review R-S4b): S46's linear numbers by closed forms written here, independent of the world's code paths.

Only the parts' data are taken from the engine (the coils' printed values, the MKS 4's Debye network, the probe's
10 MΩ ∥ 17 pF, the generator's 50 Ω, the school supply's T-network, the 3-D table's leakages); every formula below is
this script's own.

(a) the free ring (562 15 without core, 1 µF charged to 5 V, no resistor): the loop's characteristic polynomial built
    by polynomial algebra (numpy.poly1d) and solved by ``np.roots`` (not Newton): f_d, Q, the envelope's e-folding time,
    the swing after one and ten periods; against the Watch captions (838.3 Hz, Q 18.3, 6.9 ms, 4.2 V, 0.9 V);
(b) the coil's resistance against Thomson's period for every capacitor of Lab part 2: the factor
    1/√(1 − R²C/(4L)) − 1 and the period from the poles, against the drawer's «(below 10⁻³ here)»; the slope of a
    line through 0 of T against √C (unweighted) against 2π√L;
(c) the «Resonance» point (562 15 air, 1 µF, no resistor, 10 Vpp): f of the largest current and of the largest U_C,
    the loop's Q from the exact half-power band (root finding) and from the screen's 41 grid frequencies (the test's
    estimator f_k/(f_hi − f_lo) over the grid points inside the band, and with linear interpolation), the generator's
    terminal voltage off and at resonance; against README way 3 and 4 (810.2 / 838.8 Hz, 3.46 → 0.61 V, «Q 3.6»);
(d) the transformer with the yoke by phasors: the supply's T-network, the leads, the windings' R and the 3-D
    leakages, a linear magnetising inductance μ0 μa N² A/l (μa 1500 … 2500, to show the loaded ratio does not depend on
    it), the rheostat's nominal resistance; against README's 0.968 / 0.656 / 0.101 (Watch) and 1.98 (way 8);
(e) the capacitor's series resistance R_s that the world leaves out of the elements, beside the loop's resistance.

Run: ./drun.sh c01 python /lf/reviews/2026-12-09_internal_EX4-S46/c01_closed_forms.py
"""
import argparse
import math

import numpy as np
from scipy.optimize import brentq

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.parse_args()

from lfphys.theories.models import circuit_parts as CP  # noqa: E402
from lfphys.theories.models import instruments_electric as M  # noqa: E402
from lfphys.theories.models import iron_core as IC  # noqa: E402
from s46_oscillating_circuit import viz as VZ  # noqa: E402
from s46_oscillating_circuit.engine import kit  # noqa: E402

P = np.poly1d
RHO_CU = 1.7241e-8           # Ω·m, IEC 60028 annealed copper at 20 °C
R_LEAD = RHO_CU * 0.5 / 0.5e-6
coil = kit.COILS["562_15"]
L, RL = coil["L_air"], coil["R"]
pr = M.INSTRUMENTS["tek_p2220"]["data"][10]
print(f"lead {R_LEAD:.6f} Ω (the world's kit.lead() {kit.lead():.6f} Ω); coil 562 15: L {L} H, R {RL} Ω")


def cap_admittance(C):
    """The MKS 4's network (C∞ ∥ R_ins ∥ Σ (R_k + 1/(sΔC_k))) as numerator/denominator poly1d in s."""
    cp = CP.MKS4Capacitor(C, "M", losses=kit.CAP_LOSSES, deviation=0.0)
    num, den = P([cp.C_inf, 1.0 / cp.r_ins]), P([1.0])
    for dc, tau in zip(cp.dC, cp.tau):           # branch admittance s·ΔC/(1 + sτ)
        bn, bd = P([dc, 0.0]), P([tau, 1.0])
        num, den = num * bd + bn * den, den * bd
    return num, den, cp


def probe_y():
    return P([pr["C"], 1.0 / pr["R"]]), P([1.0])


def ring_poles(C, R_res=0.0, coilL=L, coilR=RL):
    """The loop: switch contact (a lead), capacitor ∥ probe 1, coil R + sL, resistor (or a lead) + lead back ∥ probe 2.
    Z(s) = 0  ⇔  numerator polynomial = 0."""
    yn, yd, cp = cap_admittance(C)
    pn, pd = probe_y()
    ycn, ycd = yn * pd + pn * yd, yd * pd            # capacitor ∥ probe
    rr = (R_res if R_res > 0 else R_LEAD) + R_LEAD
    # (rr ∥ probe) = rr / (1 + rr·Yp) = rr·pd / (pd + rr·pn)
    z2n, z2d = P([rr]) * pd, pd + rr * pn
    zsn = P([coilL, coilR + R_LEAD])                  # series: coil + switch contact
    # Z = zs + ycd/ycn + z2n/z2d  →  numerator over ycn·z2d
    num = zsn * ycn * z2d + ycd * z2d + z2n * ycn
    r = np.roots(num.coeffs)
    osc = [x for x in r if x.imag > 1.0]
    s = max(osc, key=lambda x: x.imag)
    return s, cp


print("\n(a) the free ring, 562 15 air, 1 µF, 5 V, no resistor")
s, cp = ring_poles(1e-6)
a, wd = -s.real, s.imag
fd, Q, tau = wd / (2 * math.pi), abs(s) / (2 * a), 1.0 / a
T = 1.0 / fd
print(f"  pole s = {s.real:.6g} + j{s.imag:.8g}: f_d {fd:.4f} Hz, Q {Q:.4f}, e-folding {tau * 1e3:.4f} ms")
print(f"  envelope after 1 / 10 periods from 5 V: {5 * math.exp(-a * T):.4f} / {5 * math.exp(-10 * a * T):.4f} V")
W = VZ.WATCH["free"]
print(f"  Watch captions: f {W['f']}, Q {W['Q']}, tau {W['tau']} ms, U1 {W['U1']}, U10 {W['U10']}")
Qc = 2 * math.pi * fd * L / RL
print(f"  the coil alone ωL/R {Qc:.3f}; with the three leads {2 * math.pi * fd * L / (RL + 3 * R_LEAD):.3f}")
print(f"  MKS 4 1 µF: C∞ {cp.C_inf:.6g} F, ΣΔC {sum(cp.dC):.4g} F, R_ins {cp.r_ins:.3g} Ω, R_s (left out) "
      f"{cp.R_s:.3g} Ω = {cp.R_s / (RL + 3 * R_LEAD) * 100:.2f} % of the loop's resistance")
s2, _ = ring_poles(1e-6, coilR=RL + cp.R_s)
print(f"  with R_s in the loop: Q {abs(s2) / (2 * -s2.real):.4f} (without {Q:.4f})")

print("\n(b) Lab part 2 on the air coil: the coil's resistance against Thomson's period")
print("  C µF   R²C/4L     1/√(1−x)−1   T_pole/T_Thomson−1   (R = coil + 3 leads, no resistor)")
xs, ys = [], []
for c in VZ.C_ALL:
    C = c * 1e-6
    Rl = RL + 3 * R_LEAD
    x = Rl * Rl * C / (4 * L)
    s, _ = ring_poles(C)
    Tp = 2 * math.pi / s.imag
    Tth = 2 * math.pi * math.sqrt(L * C)
    xs.append(math.sqrt(c)); ys.append(Tp)
    print(f"  {c:5g}  {x:.3e}  {1 / math.sqrt(1 - x) - 1:.3e}    {Tp / Tth - 1:+.3e}")
xs, ys = np.array(xs), np.array(ys)
k = float(np.sum(xs * ys) / np.sum(xs * xs))
ref = 2 * math.pi * math.sqrt(L) * 1e-3
print(f"  line through 0, unweighted: slope {k * 1e3:.5f} ms/√µF against 2π√L {ref * 1e3:.5f} ({k / ref - 1:+.3%})")
print("  (README way 7: 1.1955 against 1.1922, +0.3 %; the drawer's «how»: «the coil's resistance lengthens the period"
      " by a factor 1/√(1 − (R/2)²C/L) (below 10⁻³ here)»)")

print("\n(c) «Resonance»: 562 15 air, 1 µF, no resistor, 10 Vpp (EMF 5 V peak behind 50 Ω)")
gen_r = M.INSTRUMENTS["tek_afg1022"]["data"]["r_out"]
E = 5.0


def series(f):
    w = 2 * math.pi * f
    jw = 1j * w
    yn, yd, _ = cap_admittance(1e-6)
    yc = yn(jw) / yd(jw)
    yp = 1.0 / pr["R"] + jw * pr["C"]
    zc = 1.0 / (yc + yp)                         # capacitor ∥ probe 2 (CH2 on the capacitor, to the return: across C+W1;
    # the lead W1 is 17 mΩ: probe 2 is across C and the lead in the world; the difference is 1e-9 here)
    z_loop = R_LEAD + (RL + jw * L) + zc + R_LEAD
    zl = 1.0 / (1.0 / z_loop + yp)               # probe 1 across the generator's terminals
    vg = E * zl / (gen_r + zl)
    i = vg / z_loop
    return abs(i) / math.sqrt(2), abs(vg) / math.sqrt(2), abs(i * zc) / math.sqrt(2)


fI = brentq(lambda f: (series(f * 1.0001)[0] - series(f * 0.9999)[0]), 700, 1000)
fC = brentq(lambda f: (series(f * 1.0001)[2] - series(f * 0.9999)[2]), 700, 1000)
Imax = series(fI)[0]
lo = brentq(lambda f: series(f)[0] ** 2 - Imax ** 2 / 2, 300, fI)
hi = brentq(lambda f: series(f)[0] ** 2 - Imax ** 2 / 2, fI, 3000)
print(f"  largest current at {fI:.2f} Hz, largest U_C at {fC:.2f} Hz")
print(f"  exact half-power band {lo:.2f} … {hi:.2f} Hz: Q = f0/Δf = {fI / (hi - lo):.4f}")
grid = VZ.sweep_freqs("562_15", "none", 1e-6)
I = np.array([series(f)[0] for f in grid])
g = np.array(grid)
kmax = int(np.argmax(I))
inside = g[I ** 2 >= I.max() ** 2 / 2]
q_test = g[kmax] / (inside[-1] - inside[0])


def cross(a_, b_):
    fa, fb = g[a_], g[b_]
    ya, yb = I[a_] ** 2 - I.max() ** 2 / 2, I[b_] ** 2 - I.max() ** 2 / 2
    return fa + (fb - fa) * ya / (ya - yb)


j0 = int(np.flatnonzero(I ** 2 >= I.max() ** 2 / 2)[0])
j1 = int(np.flatnonzero(I ** 2 >= I.max() ** 2 / 2)[-1])
q_lin = g[kmax] / (cross(j1, j1 + 1) - cross(j0 - 1, j0))
print(f"  the 41-point grid (2^(1/20) steps): largest I at {g[kmax]} Hz, largest U_C at "
      f"{g[int(np.argmax([series(f)[2] for f in grid]))]} Hz")
print(f"  Q by the test's estimator (grid points inside the band): {q_test:.3f}; with linear interpolation of I² at the"
      f" band's edges: {q_lin:.3f}; exact {fI / (hi - lo):.3f}; ω0L/R_loop {2 * math.pi * fI * L / (gen_r + RL + 2 * R_LEAD):.3f}"
      f" (no capacitor loss)")
print(f"  generator's terminals: {series(g[0])[1]:.3f} V at {g[0]} Hz, {series(g[-1])[1]:.3f} V at {g[-1]} Hz, "
      f"{series(g[kmax])[1]:.3f} V at {g[kmax]} Hz")

print("\n(d) the transformer with its yoke, phasors (linear magnetising inductance; no core loss)")
te = M.transformer_t_equivalent("block_vc_10_1_9", 50.0)
w = 2 * math.pi * 50.0
zh = te["R_half"] + 1j * w * te["L_half"]
g_ = IC.LD_U_CORE


def xfmr(p, s_, RLd, mua):
    N1, N2 = kit.turns(p), kit.turns(s_)
    R1, R2 = kit.COILS[p]["R"], kit.COILS[s_]["R"]
    Ls1, Ls2 = kit.leakage(p, s_)
    Lm1 = IC.MU0 * mua * N1 * N1 * g_.Ae / 0.48
    n = N2 / N1
    # secondary referred to the primary
    zload = (RLd + 2 * R_LEAD) / n ** 2 if RLd is not None else None
    z2 = (R2 + 1j * w * Ls2) / n ** 2
    zm = 1j * w * Lm1
    zb = zm if zload is None else 1.0 / (1.0 / zm + 1.0 / (z2 + zload))
    zp = R1 + 1j * w * Ls1 + zb                  # the primary's input impedance at its sockets
    # the supply: EMF behind zh, midpoint R_fe, second half zh to the terminal; C_w across the terminals; two leads
    zext = 2 * R_LEAD + zp
    zterm = 1.0 / (1.0 / zext + 1j * w * te["C_w"])
    zmid = 1.0 / (1.0 / te["R_fe"] + 1.0 / (zh + zterm))
    vmid = te["E_rms"] * zmid / (zh + zmid)
    vterm = vmid * zterm / (zh + zterm)
    i1 = vterm / zext
    u1 = i1 * zp
    em = i1 * zb                                  # the magnetising branch's voltage (referred to the primary)
    u2 = em * n if zload is None else em * n * zload / (z2 + zload)
    return abs(u2) / abs(u1), abs(i1)


print("  pair, load        μa 1500   μa 2000   μa 2500   (U₂/U₁; README)        I₁ at μa 2000")
for p, s_, RLd, ref in (("562_13", "562_13", None, "0.968 Watch"), ("562_13", "562_13", 10.0, "0.656 Watch"),
                        ("562_13", "562_13", 1.0, "0.101 Watch / 0.104 Lab"),
                        ("562_13", "562_15", 100.0, "1.98 way 8"), ("562_13", "562_15", None, "41.7 V way 11")):
    rs = [xfmr(p, s_, RLd, m)[0] for m in (1500, 2000, 2500)]
    print(f"  {p}:{s_} {('open' if RLd is None else f'{RLd:g} Ω'):6s}  " + "  ".join(f"{x:.4f}" for x in rs)
          + f"   ({ref})   {xfmr(p, s_, RLd, 2000)[1]:.3f} A")
