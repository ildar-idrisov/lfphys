# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX2b design (2026-11-27): u37's pulsed bench with the published devices of Giustina et al. 2015 (TES, 1 MHz) and
Shalm et al. 2015 (SNSPD, 79.3 MHz), computed with the engine's POVMs (lfphys.tools.bell_stats). Every input value is
quoted in the design (§4) from the downloaded texts. Run in Docker (image lfphys-viz, PYTHONPATH=/lf/lfphys); writes
its report to argv[1]."""
import math
import sys

import numpy as np
from scipy import stats as sps

from lfphys.core.quantum import qubits as Q
from lfphys.tools import bell_stats as BS

out = open(sys.argv[1], "w")


def say(*a):
    print(*a)
    print(*a, file=out)


D = math.radians


def g_gen(q, mu, K):
    """generating function of the pair number at the argument q (P(no click of one pair) = q): Poisson
    (K = inf) exp(-mu (1 - q)); K-mode thermal (1 + mu (1 - q)/K)^-K; mu None: exactly one pair."""
    if mu is None:
        return q
    if K == math.inf:
        return math.exp(-mu * (1.0 - q))
    return (1.0 + mu * (1.0 - q) / K) ** (-K)


def table_1det(rho, a, b, ea, eb, da, db, mu, K=math.inf):
    """2x2 ("+", "0") outcome table, one detector behind the transmitted port of a polariser at a, b (rad from H)."""
    PA = Q.polarizer_projectors(a)[0]
    PB = Q.polarizer_projectors(b)[0]
    I = np.eye(2)
    R4 = rho.reshape(2, 2, 2, 2)

    def q(FA, FB):
        return float(np.real(np.einsum("ijkl,ki,lj->", R4, FA, FB)))
    n00 = g_gen(q(I - ea * PA, I - eb * PB), mu, K) * (1 - da) * (1 - db)
    n0A = g_gen(q(I - ea * PA, I), mu, K) * (1 - da)
    n0B = g_gen(q(I, I - eb * PB), mu, K) * (1 - db)
    pp = 1 - n0A - n0B + n00
    p0 = n0B - n00   # A clicked, B did not
    q0 = n0A - n00   # B clicked, A did not
    return np.array([[pp, p0], [q0, n00]])


def J_of(rho, ang, ea, eb, da, db, mu, K=math.inf):
    a1, a2, b1, b2 = ang
    t = [[table_1det(rho, a, b, ea, eb, da, db, mu, K) for b in (b1, b2)] for a in (a1, a2)]
    return BS.j_value(t), t


def best(rho, ea, eb, da, db, mu, K=math.inf, x0=None, starts=16, seed=0):
    from scipy import optimize
    rng = np.random.default_rng(seed)
    f = lambda x: -J_of(rho, x, ea, eb, da, db, mu, K)[0]  # noqa: E731
    xs = ([np.asarray(x0, float)] if x0 is not None else []) + [rng.uniform(-math.pi / 2, math.pi / 2, 4)
                                                                 for _ in range(starts)]
    bj, bx = -math.inf, None
    for x in xs:
        r = optimize.minimize(f, x, method="Nelder-Mead", options={"xatol": 1e-10, "fatol": 1e-16, "maxiter": 6000})
        if -r.fun > bj:
            bj, bx = -r.fun, r.x
    return bj, bx


def best_state(ea, eb, da, db, mu, K=math.inf):
    """the best Eberhard state (|VH> + r|HV>)/sqrt(1+r^2) and angles: J_max over r by a scan then golden search."""
    from scipy import optimize
    rs = -np.geomspace(0.02, 50, 40)
    vals = []
    xb = None
    for r in rs:
        j, xb = best(Q.dm(Q.eberhard_state(r)), ea, eb, da, db, mu, K, x0=xb, starts=6)
        vals.append(j)
    i = int(np.argmax(vals))
    lo, hi = math.log(-rs[max(i - 1, 0)]), math.log(-rs[min(i + 1, len(rs) - 1)])
    res = optimize.minimize_scalar(lambda lr: -best(Q.dm(Q.eberhard_state(-math.exp(lr))), ea, eb, da, db, mu, K,
                                                    x0=xb, starts=4)[0], bounds=(lo, hi), method="bounded",
                                   options={"xatol": 1e-4})
    return -res.fun, -math.exp(res.x)


def threshold(da, db, mu, K=math.inf, lo=0.55, hi=1.0, tol=2e-4):
    """the smallest equal efficiency with J > 0 for the best Eberhard state and angles (bisection)."""
    if best_state(hi, hi, da, db, mu, K)[0] <= 0:
        return math.nan
    while hi - lo > tol:
        m = 0.5 * (lo + hi)
        if best_state(m, m, da, db, mu, K)[0] > 0:
            hi = m
        else:
            lo = m
    return 0.5 * (lo + hi)


# ------------------------------------------------------------------------------------------------------------------
say("== 0. this script's one-detector table against the engine's slot_probabilities (Poisson, mu 0.01)")
rho = Q.dm(Q.eberhard_state(-2.9))
t_mine = table_1det(rho, D(30), D(-10), 0.8, 0.7, 1e-4, 2e-4, 0.01)
t_eng = BS.slot_probabilities(rho, [Q.polarizer_projectors(D(30))[0]], [Q.polarizer_projectors(D(-10))[0]], 0.8, 0.7,
                              1e-4, 2e-4, 0.01)
say("max |difference| =", float(np.max(np.abs(t_mine - t_eng))))

# ------------------------------------------------------------------------------------------------------------------
say("\n== 1. Giustina et al. 2015: r = -2.9, a1 94.4, a2 62.4, b1 -6.5, b2 25.5 deg; eta 0.786 / 0.762;")
say("   3 500 pairs per second at 1 MHz: mu = 0.0035 per trial; background < 1 count/s: p_bg <= 1e-6 per 1 us trial")
G_ETA = (0.786, 0.762)
G_MU = 3500.0 / 1e6
paper = (D(94.4), D(62.4), D(-6.5), D(25.5))
swapped = (D(62.4), D(94.4), D(-6.5), D(25.5))
for name, ang in (("paper's a1, a2 (angles from H)", paper), ("a1 and a2 exchanged (the world's GIUSTINA)", swapped)):
    for pbg in (0.0, 1e-6):
        J, _ = J_of(rho, ang, *G_ETA, pbg, pbg, G_MU)
        say(f"   {name}, p_bg {pbg:g}: J per trial {J:.4e}")
# the angles with a polariser measured from V (theta_H = theta_V + 90 deg)
angV = tuple(x + D(90) for x in paper)
J, _ = J_of(rho, angV, *G_ETA, 0.0, 0.0, G_MU)
say(f"   paper's angles read from V: J per trial {J:.4e}")
jb, xb = best(rho, *G_ETA, 1e-6, 1e-6, G_MU, x0=paper)
say(f"   best angles for r = -2.9 at these efficiencies (p_bg 1e-6): J {jb:.4e} at",
    [round(math.degrees(x), 2) for x in np.mod(xb + math.pi / 2, math.pi) - math.pi / 2])
jbs, rbs = best_state(*G_ETA, 1e-6, 1e-6, G_MU)
say(f"   best Eberhard state and angles: J {jbs:.4e} at r = {rbs:.3f}")
for K in (1, 10):
    J, _ = J_of(rho, paper, *G_ETA, 1e-6, 1e-6, G_MU, K)
    say(f"   the same with a {K}-mode thermal pair number: J per trial {J:.4e}")
# a Werner admixture (stated model of imperfect visibility)
for V in (0.999, 0.995, 0.99, 0.98):
    J, _ = J_of(Q.werner(Q.eberhard_state(-2.9), V), paper, *G_ETA, 1e-6, 1e-6, G_MU)
    say(f"   Werner visibility V {V}: J per trial {J:.4e}")

say("\n== 2. Giustina's published counts (supplement eqs. S2-S6): J, the i.i.d. z, and the Hoeffding p-value")
N11, N12, N21, N22 = 875683790, 875518074, 875882007, 875700279
pp11, p012, p021, pp22 = 141439, 67941, 58742, 8392
J = pp11 / N11 - p012 / N12 - p021 / N21 - pp22 / N22
var = sum(k / n * (1 - k / n) / n for k, n in ((pp11, N11), (p012, N12), (p021, N21), (pp22, N22)))
say(f"   J = {J:.4e} (paper 7.27e-6); multinomial se {math.sqrt(var):.3e}; i.i.d. z = {J / math.sqrt(var):.2f};"
    f" one-sided normal p {sps.norm.sf(J / math.sqrt(var)):.3e}")
say(f"   Eberhard value 4(N++11 - N+0 12 - N0+ 21 - N++22) = {4 * (pp11 - p012 - p021 - pp22)} (paper 25 456)")
eps = 2.4e-4
ep, em = 2 * eps + eps * eps, 2 * eps - eps * eps
Z = pp11 * 4 / (1 + ep) - (p012 + p021 + pp22) * 4 / (1 - em)
M = pp11 + p012 + p021 + pp22 + 1
r = 4 / (1 + ep) + 4 / (1 - em)
c = Z / math.sqrt(M)
say(f"   Z_Jeps = {Z:.1f} (paper 24 925.1), M = {M} (276 515), r = {r:.9f} (8.000 001 382), c = {c:.2f} (47.40)")
say(f"   p <= exp(-2 c^2 / r^2) = {math.exp(-2 * c * c / r / r):.3e} (paper 3.22e-31)")
qf = 4e-9
N = N11 + N12 + N21 + N22
ZK = Z - N * qf / (1 - em)
rK = r + 1e6 * qf / (1 - em)
cK = ZK / math.sqrt(M)
say(f"   with the failure term: Z_K = {ZK:.1f} (24 911.1), r_K = {rK:.9f} (8.004 003 303), c = {cK:.2f} (47.37), "
    f"p = {math.exp(-2 * cK * cK / rK / rK):.3e} (3.74e-31)")
say(f"   one-sided normal z of p 3.74e-31: {sps.norm.isf(3.74e-31):.2f} (paper: 11.5 sigma)")

# ------------------------------------------------------------------------------------------------------------------
say("\n== 3. Shalm et al. 2015: 0.961|HH> + 0.276|VV>; a 4.2, a' -25.9, b -4.2, b' 25.9 deg from V;")
say("   eta 0.747 / 0.756; mu 5e-4 per pulse; background 8.9e-7 (A, 625 ps) / 3.2e-7 (B, 781 ps) per window")
s_psi = np.array([0.961, 0, 0, 0.276], complex)
s_psi = s_psi / np.linalg.norm(s_psi)
srho = Q.dm(s_psi)
S_ETA = (0.747, 0.756)
S_ANG = tuple(D(90 + x) for x in (4.2, -25.9, -4.2, 25.9))  # a1=a, a2=a', b1=b, b2=b'
S_ANGH = tuple(D(x) for x in (4.2, -25.9, -4.2, 25.9))
for name, ang in (("angles from V", S_ANG), ("the same numbers read from H", S_ANGH)):
    J1, _ = J_of(srho, ang, *S_ETA, 8.9e-7, 3.2e-7, 5e-4)
    say(f"   {name}: J per pulse {J1:.4e}")
TABLE = {1: (1257, 2376, 175654992), 3: (3800, 7211, 175744824), 5: (6378, 12127, 177358351),
         7: (8820, 16979, 177797650)}
PUB = {1: (2.5e-3, 5.9e-3), 3: (2.4e-6, 2.4e-5), 5: (5.9e-9, 2.3e-7), 7: (2.0e-7, 9.2e-6)}
for n, (NS, Nchi, Ntr) in TABLE.items():
    mu = n * 5e-4
    da, db = 1 - (1 - 8.9e-7) ** n, 1 - (1 - 3.2e-7) ** n
    J, t = J_of(srho, S_ANG, *S_ETA, da, db, mu)
    pS = t[0][0][0, 0]
    pT = t[0][0][0, 0] + t[0][1][0, 1] + t[1][0][1, 0] + t[1][1][0, 0]
    frac = pS / pT
    exp_chi = Ntr / 4 * pT
    p0 = sps.binom.sf(NS - 1, Nchi, 0.5)
    pe = sps.binom.sf(NS - 1, Nchi, 0.5 + 3e-3 / (1 + 9e-6))
    # expected p at the expected counts of this run length (the engine's prediction)
    NSe = round(exp_chi * frac)
    say(f"   {n} pulse(s): engine J per trial {J:.3e}; P(++ab | T) {frac:.4f} (data {NS / Nchi:.4f}); "
        f"expected N_chi {exp_chi:.0f} (data {Nchi}); p from Table I: {p0:.2e} (paper {PUB[n][0]:.1e}), "
        f"eps 3e-3: {pe:.2e} ({PUB[n][1]:.1e}); p at the engine's expected counts {sps.binom.sf(NSe - 1, round(exp_chi), 0.5):.1e}")
say("   efficiency threshold, best Eberhard state and angles (equal eta), Shalm's background, 1 pulse:")
th = threshold(8.9e-7, 3.2e-7, 5e-4)
say(f"   {th:.4f} (paper: 'from 2/3 to 72.5 %')")
th0 = threshold(0.0, 0.0, 5e-4)
say(f"   without background (mu 5e-4): {th0:.4f}")

# ------------------------------------------------------------------------------------------------------------------
say("\n== 4. wrong ways on the pulsed benches")
# SPCM-NIR in Giustina's set-up: eta_sys scaled by 0.68/0.95 (TES >= 95 %, stated lower bound), dark 250/s over 1 us
etaS = (0.786 * 0.68 / 0.95, 0.762 * 0.68 / 0.95)
pd = 1 - math.exp(-250 * 1e-6)
jS, rS = best_state(*etaS, pd, pd, G_MU)
say(f"   Vienna with the SPCM-NIR: eta {etaS[0]:.4f} / {etaS[1]:.4f}, p_dark {pd:.3e}: best J {jS:.3e} (r {rS:.3f})")
jS0, _ = J_of(rho, paper, *etaS, pd, pd, G_MU)
say(f"      at Giustina's state and angles: J {jS0:.3e}")
# maximal state at the real efficiencies
phi = Q.dm(Q.PHI_PLUS)
jm, _ = best(phi, *G_ETA, 1e-6, 1e-6, G_MU)
say(f"   Vienna, |Phi+> at the best angles: J {jm:.3e}")
jm2, _ = best(phi, *S_ETA, 8.9e-7, 3.2e-7, 5e-4)
say(f"   NIST, |Phi+> at the best angles (1 pulse): J {jm2:.3e}")
# windows at NIST (background rate per window scales with its width; 5 pulses)
rA, rB = 8.9e-7 / 625e-12, 3.2e-7 / 781e-12
say(f"   NIST background rates implied: A {rA:.0f} /s, B {rB:.0f} /s")
for w in (625e-12, 2e-9, 12.6e-9, 200e-9):
    da, db = 1 - math.exp(-rA * w * 5), 1 - math.exp(-rB * w * 5)
    J5, t5 = J_of(srho, S_ANG, *S_ETA, da, db, 5 * 5e-4)
    pS = t5[0][0][0, 0]
    pT = t5[0][0][0, 0] + t5[0][1][0, 1] + t5[1][0][1, 0] + t5[1][1][0, 0]
    say(f"   window {w * 1e9:g} ns (per pulse, 5 pulses): J per trial {J5:.3e}, P(++ab | T) {pS / pT:.4f}")
# Gisin and Gisin type local model is in the world; here the trivial: a product state
jp, _ = best(Q.dm(np.array([1, 0, 0, 0], complex)), *S_ETA, 8.9e-7, 3.2e-7, 5e-4)
say(f"   a product state |HH> (no entanglement) at the best angles: J {jp:.3e}")
# 'J without the no-click terms'
J5, t5 = J_of(srho, S_ANG, *S_ETA, 5 * 8.9e-7, 5 * 3.2e-7, 5 * 5e-4)
say(f"   NIST 5 pulses: J {J5:.3e}; p++(ab) - p++(a'b') alone (no-click terms dropped): "
    f"{t5[0][0][0, 0] - t5[1][1][0, 0]:.3e}")
out.close()
