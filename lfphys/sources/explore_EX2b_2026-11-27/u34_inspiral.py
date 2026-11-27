# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX2b design (2026-11-27), E34R: the adiabatic inspiral of a small body (mass ratio q) around a Schwarzschild black
hole, its geodesic constants drained by the orbit-averaged quadrupole fluxes of Peters & Mathews
(lfphys.theories.approx.peters_mathews, written in (p, e)); checked against Peters's decay time of a circular orbit;
the first neglected orders estimated from the test-mass limit of the circular-orbit flux to 3.5PN (Blanchet, Living
Rev. Relativ. (arXiv:1310.1528v5), the quasi-circular flux with nu -> 0). Units G = c = M = 1. Run in Docker (image
lfphys-viz, PYTHONPATH=/lf/lfphys); writes its report to argv[1]."""
import math
import sys

import numpy as np
from scipy import integrate, optimize

out = open(sys.argv[1], "w")


def say(*a):
    print(*a, flush=True)
    print(*a, file=out, flush=True)


# --- Schwarzschild geodesic constants (lfphys.core.gravity.kerr_orbits, a = 0 closed forms) ---------------------
def EL(p, e):
    E = math.sqrt(((p - 2) ** 2 - 4 * e * e) / (p * (p - 3 - e * e)))
    L = p / math.sqrt(p - 3 - e * e)
    return E, L


def flux(p, e, q):
    """Peters-Mathews per unit mass of the small body (mu/M = q/(1+q) ~ q): dE/dt, dL/dt at (p, e)."""
    w = (1 - e * e) ** 1.5
    dE = -32 / 5 * q * w / p ** 5 * (1 + 73 / 24 * e * e + 37 / 96 * e ** 4)
    dL = -32 / 5 * q * w / p ** 3.5 * (1 + 7 / 8 * e * e)
    return dE, dL


def rates(p, e, q, h=1e-7):
    """dp/dt, de/dt from (dE/dt, dL/dt) through the Jacobian of (E, L)(p, e) (central differences)."""
    E0, L0 = EL(p, e)
    Ep = (EL(p + h, e)[0] - EL(p - h, e)[0]) / (2 * h)
    Lp = (EL(p + h, e)[1] - EL(p - h, e)[1]) / (2 * h)
    if e > 1e-6:
        Ee = (EL(p, e + h)[0] - EL(p, e - h)[0]) / (2 * h)
        Le = (EL(p, e + h)[1] - EL(p, e - h)[1]) / (2 * h)
    else:  # circular: e stays 0 (dE/de = dL/de = 0 there by symmetry); evolve p along E_circ
        dE, dL = flux(p, 0.0, q)
        return dE / Ep, 0.0
    dE, dL = flux(p, e, q)
    det = Ep * Le - Ee * Lp
    return (dE * Le - Ee * dL) / det, (Ep * dL - dE * Lp) / det


def omega_phi_circ(p):
    return p ** -1.5


say("== 1. Peters's decay time of a circular orbit: T = a0^4 / (4 beta), beta = (64/5) q (M = 1): T = 5 a0^4/(256 q)")
for q in (1e-3,):
    for p0 in (10.0, 20.0, 50.0, 100.0, 1000.0):
        # Newtonian energy -1/(2p) with the same flux: the closed form exactly
        Tn = integrate.quad(lambda p: 1 / ((32 / 5) * q / p ** 5 / (1 / (2 * p * p))), 0.0, p0)[0]
        Tp = 5 * p0 ** 4 / (256 * q)
        # relativistic E_circ(p) with the same flux, down to the ISCO (6M)
        def dEdp(p):
            h = 1e-7
            return (EL(p + h, 0)[0] - EL(p - h, 0)[0]) / (2 * h)
        Tgr = integrate.quad(lambda p: dEdp(p) / ((32 / 5) * q / p ** 5), 6.0, p0, limit=200)[0]
        Tn6 = 5 * (p0 ** 4 - 6 ** 4) / (256 * q)
        Norb = integrate.quad(lambda p: dEdp(p) / ((32 / 5) * q / p ** 5) * omega_phi_circ(p) / (2 * math.pi), 6.0,
                              p0, limit=200)[0]
        say(f"   q {q:g}, p0 {p0:6.0f}: Newtonian energy, quadrature {Tn:.6e} = Peters {Tp:.6e}; "
            f"to the ISCO: GR energy {Tgr:.4e}, Newtonian {Tn6:.4e}, ratio {Tgr / Tn6:.4f}; turns to the ISCO {Norb:.0f}")

say("\n== 2. the circular flux beyond leading order in the test-mass limit (Blanchet, nu -> 0), F/F_N at x = 1/p")
gE = 0.5772156649015329


def series(x, upto):
    c = [(0, 1.0), (1, -1247 / 336), (1.5, 4 * math.pi), (2, -44711 / 9072), (2.5, -8191 / 672 * math.pi),
         (3, 6643739519 / 69854400 + 16 / 3 * math.pi ** 2 - 1712 / 105 * gE - 856 / 105 * math.log(16 * x)),
         (3.5, -16285 / 504 * math.pi)]
    return sum(v * x ** k for k, v in c if k <= upto)


for p in (6.0, 8.0, 10.0, 15.0, 20.0, 30.0, 50.0, 100.0):
    x = 1 / p
    say(f"   p {p:5.0f}: 1PN {series(x, 1):.4f}  2PN {series(x, 2):.4f}  3PN {series(x, 3):.4f}  "
        f"3.5PN {series(x, 3.5):.4f}")

say("\n== 3. eccentric inspirals (q 0.01): p, e per radial period from (p0, e0) launched at the periapsis")
for p0, e0 in ((20.0, 0.2), (12.0, 0.1), (30.0, 0.3)):
    q = 0.01
    def rhs(t, y):
        dp, de = rates(y[0], max(y[1], 0.0), q)
        return [dp, de]
    def sep(t, y):
        return y[0] - (6 + 2 * y[1]) - 1e-3
    sep.terminal = True
    sol = integrate.solve_ivp(rhs, (0, 1e8), [p0, e0], rtol=1e-10, atol=1e-12, events=sep, dense_output=True)
    tend = sol.t[-1]
    # radial period at the start (Schwarzschild, by quadrature in chi: r = p/(1 + e cos chi))
    def Tr(p, e):
        f = lambda chi: (p ** 2 / ((p - 2 - 2 * e * math.cos(chi)) * (1 + e * math.cos(chi)) ** 2)
                         * math.sqrt(((p - 2) ** 2 - 4 * e * e) / (p - 6 - 2 * e * math.cos(chi))))
        return 2 * integrate.quad(f, 0, math.pi)[0]
    T0 = Tr(p0, e0)
    y1 = sol.sol(T0)
    say(f"   (p0, e0) = ({p0}, {e0}): T_r {T0:.1f} M; after one radial period p {y1[0]:.6f}, e {y1[1]:.6f} "
        f"(dp {y1[0] - p0:.3e}, de {y1[1] - e0:.3e}); separatrix reached after t = {tend:.4e} M at "
        f"(p, e) = ({sol.y[0, -1]:.4f}, {sol.y[1, -1]:.4f}); {tend / T0:.0f} initial radial periods")

say("\n== 4. the bench: circular orbits, the turn period's change per turn dP/dt against p^(-5/2) (q = 1e-3)")
q = 1e-3
for p in (20.0, 30.0, 50.0, 100.0):
    P = 2 * math.pi * p ** 1.5
    h = 1e-6
    dEdp = (EL(p + h, 0)[0] - EL(p - h, 0)[0]) / (2 * h)
    dpdt = (-(32 / 5) * q / p ** 5) / dEdp
    dPdt_gr = 3 * math.pi * p ** 0.5 * dpdt
    dPdt_pm = -(192 * math.pi / 5) * q * p ** -2.5
    say(f"   p {p:5.0f}: P {P:9.1f} M; dP/dt GR energy {dPdt_gr:.4e}, Peters {dPdt_pm:.4e}, ratio {dPdt_gr / dPdt_pm:.4f};"
        f" change per turn {dPdt_gr * P:.4e} M ({dPdt_gr * P / P * 100:.4f} % of P)")
out.close()


# appended: the Lab part's fits. Circular orbits; the turn period P latched at each turn with a 0.001 GM/c^3 division;
# dP/dt from turns 1 and 11; a line through 0 of dP/dt against p^(-5/2) (lfphys.tools.stats.linear_fit).
from lfphys.tools import stats as ST
out = open(sys.argv[1], "a")
say("\n== 5. Lab «The inspiral»: dP/dt from turns 1 and 11 against p^(-5/2), line through 0")
def circ_inspiral(p0, q, turns=11):
    """the turn periods of a circular inspiral: integrate p(t) and phi(t) = int Omega dt, P_n the time of turn n."""
    def rhs(t, y):
        p = y[0]
        h = 1e-7
        dEdp = (EL(p + h, 0)[0] - EL(p - h, 0)[0]) / (2 * h)
        return [(-(32 / 5) * q / p ** 5) / dEdp, p ** -1.5]
    ev = []
    for n in range(1, turns + 1):
        f = (lambda n: (lambda t, y: y[1] - 2 * math.pi * n))(n)
        f.terminal = (n == turns)
        ev.append(f)
    sol = integrate.solve_ivp(rhs, (0, 1e9), [p0, 0.0], rtol=1e-12, atol=1e-12, events=ev)
    tn = [float(e[0]) for e in sol.t_events]
    return tn
for q in (1e-3, 1e-2):
    for lo in (20.0, 50.0):
        xs, ys, sg = [], [], []
        for p0 in (20.0, 30.0, 50.0, 100.0, 200.0):
            if p0 < lo:
                continue
            tn = circ_inspiral(p0, q)
            P = np.diff([0.0] + tn)
            Pr = np.round(P / 1e-3) * 1e-3
            dPdt = (Pr[10] - Pr[0]) / (tn[10] - tn[0])
            s = math.sqrt(2) * 0.0005 / (tn[10] - tn[0])
            xs.append(p0 ** -2.5)
            ys.append(dPdt)
            sg.append(s)
        r = ST.linear_fit(np.array(xs), np.array(ys), 0.0, np.array(sg), model="line0")
        b, e = r["params"][0], r["sigma"][0]
        say(f"   q {q:g}, r0 >= {lo:g}: slope {b:.5g} +- {e:.2g}; -(192 pi/5) q = {-(192 * math.pi / 5) * q:.5g}; "
            f"ratio {b / (-(192 * math.pi / 5) * q):.4f}; chi2/dof {r['chi2_dof']:.3g}")
out.close()
