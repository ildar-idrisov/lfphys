# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C05 (review R-E4a): the heated resistance wire (theories.models.resistance_wire, core.data_alloys).

(a) core.data_alloys.AIR_1ATM against Lienhard and Lienhard's Table A.6 as printed (the downloaded AHTT v6.00, its
    text layer), every column, and the density from the ideal gas against the printed one;
(b) the steady states the design quotes, by this script's own energy balance: Churchill and Chu's eq. (8.29) as printed
    in AHTT, the air's properties at the film temperature by linear interpolation in the printed table (not the
    module's Hermite fit), radiation, no end losses — against ResistanceWire.steady(ends="none") and with the ends;
(c) the end losses: the lumped fin formula against a finite-difference solution of the nonlinear 1-D wire
    (k A θ'' + I²ρ(T)/A − P'_lat(T) = 0, θ = 0 at both terminals);
(d) the transient: the wire in the circuit (a current source stepped to 2 A) against SciPy's Radau on the lumped ODE;
(e) the ranges the model reaches: Ra, film temperature, the alloys' data ranges at the bench's currents.
Run: ./drun.sh c05 python /lf/reviews/2026-12-07_internal_EX4-devices/c05_wire.py --ahtt /src/ahtt.txt
"""
import argparse
import math
import re

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--ahtt", required=True, help="pdftotext -layout of AHTTv600.pdf")
args = ap.parse_args()

from lfphys.core import data_alloys as A  # noqa: E402
from lfphys.core import data as D  # noqa: E402
from lfphys.theories.approx import circuits as K  # noqa: E402
from lfphys.theories.models import circuit_devices as CD  # noqa: E402
from lfphys.theories.models import resistance_wire as RW  # noqa: E402

txt = open(args.ahtt, encoding="utf-8").read().splitlines()
start = next(i for i, ln in enumerate(txt) if "Table A.6 Thermophysical properties of gases" in ln)
rows = []
for ln in txt[start:start + 60]:
    m = re.match(r"^\s*(\d{3,4})\s+([\d.]+)\s+(\d+)\s+([\d.]+)(?:×10−5)?\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)(?: × 10−5)?\s+([\d.]+)",
                 ln)
    if m:
        T = int(m.group(1))
        if 250 <= T <= 1000:
            rows.append(tuple(float(g) for g in m.groups()))
print("== (a) the air table against AHTT Table A.6 (printed rows 250–1000 K)")
printed = {int(r[0]): r for r in rows}
bad = 0
for r in A.AIR_1ATM:
    p = printed[r[0]]
    # module: (T, rho, cp, mu e5, k, Pr); printed: (T, rho, cp, mu, nu, k, alpha, Pr)
    same = (r[1] == p[1], r[2] == p[2], r[3] == p[3], r[4] == p[5], r[5] == p[7])
    bad += not all(same)
    rho_ig = D.P_ATM * D.AIR_M0 / (D.AIR_RSTAR * r[0])
    if r[0] in (250, 300, 500, 1000):
        print(f"T {r[0]}: ρ printed {p[1]}, ideal gas {rho_ig:.4f} ({rho_ig / p[1] - 1:+.2%}); ν from module "
              f"{A.air_at(float(r[0]))['nu'] * 1e5:.4f} vs printed {p[4]} (1e-5 m²/s)")
print(f"rows compared {len(A.AIR_1ATM)}, printed rows found {len(printed)}, mismatches {bad}")


def air_lin(T):
    tab = np.array([[p[0], p[2], p[3] * 1e-5, p[5]] for _, p in sorted(printed.items())])
    cp, mu, k = (np.interp(T, tab[:, 0], tab[:, j]) for j in (1, 2, 3))
    rho = D.P_ATM * D.AIR_M0 / (D.AIR_RSTAR * T)
    return {"cp": cp, "mu": mu, "k": k, "rho": rho, "nu": mu / rho, "alpha": k / (rho * cp), "Pr": mu * cp / k}


def nu_cc(Ra, Pr):
    """AHTT eq. (8.29)."""
    return (0.60 + 0.387 * (Ra / (1 + (0.559 / Pr) ** (9 / 16)) ** (16 / 9)) ** (1 / 6)) ** 2


def my_steady(w, I):
    Ta = w.Ta

    def bal(T):
        Tf = 0.5 * (T + Ta)
        a = air_lin(Tf)
        Ra = 9.80665 * (1 / Tf) * (T - Ta) * w.d ** 3 / (a["nu"] * a["alpha"])
        h = nu_cc(Ra, a["Pr"]) * a["k"] / w.d
        P_loss = h * w.area_s * (T - Ta) + w.eps * 5.670374419e-8 * w.area_s * (T ** 4 - Ta ** 4)
        return I * I * w.resistance(T) - P_loss, Ra, Tf
    T = brentq(lambda T: bal(T)[0], Ta + 1e-9, 1500.0, xtol=1e-12)
    return T, bal(T)[1], bal(T)[2]


print("\n== (b) steady states in still air at 20 °C (ε 'high' = 0.56 and 'low' = 0.03)")
for key, I in (("brass_0_5", 2.0), ("brass_0_5", 3.0), ("constantan_0_35", 1.0), ("constantan_0_35", 2.0),
               ("constantan_1_0", 2.0)):
    for eps in ("high", "low"):
        w0 = RW.wire_3b(key, emissivity=eps, ends="none")
        w1 = RW.wire_3b(key, emissivity=eps)
        T, Ra, Tf = my_steady(w0, I)
        s0, s1 = w0.steady(I=I), w1.steady(I=I)
        print(f"{key:16s} {I:.0f} A ε {eps:4s}: this script {T - 273.15:7.2f} °C (Ra {Ra:.3g}, film {Tf:.0f} K); "
              f"model ends=none {s0['T'] - 273.15:7.2f} °C; with terminals {s1['T'] - 273.15:7.2f} °C, R/R20 "
              f"{s1['R'] / w1.R20 - 1:+.3%}{'  BEYOND DATA' if s1['beyond_data'] else ''}")

print("\n== (c) end losses: lumped fin formula against the 1-D nonlinear wire (finite differences, 4001 nodes)")
for key, I in (("brass_0_5", 3.0), ("constantan_0_35", 2.0), ("constantan_1_0", 2.0)):
    w = RW.wire_3b(key)
    n = 4001
    x = np.linspace(0, w.l, n)
    dx = x[1] - x[0]
    T = np.full(n, w.steady(I=I)["T"])
    T[0] = T[-1] = w.Ta
    kA = w.k_wire(w.Ta) * w.area_x
    for it in range(60):
        # per unit length: heating I² R(T)/l, lateral loss (P_conv + P_rad)(T)/l, linearised per node (Newton)
        def src(Tv):
            return np.array([I * I * w.resistance(t) / w.l - (w.convection(t)["P"] + w.radiation(t)) / w.l
                             for t in Tv])
        s = src(T[1:-1])
        ds = (src(T[1:-1] + 1e-3) - s) / 1e-3
        kAn = np.array([w.k_wire(t) for t in T]) * w.area_x
        kf = 0.5 * (kAn[1:] + kAn[:-1])
        main = -(kf[:-1] + kf[1:]) / dx ** 2 + ds
        r = (kf[1:] * (T[2:] - T[1:-1]) - kf[:-1] * (T[1:-1] - T[:-2])) / dx ** 2 + s
        from scipy.linalg import solve_banded
        ab = np.zeros((3, n - 2))
        ab[0, 1:] = kf[1:-1] / dx ** 2
        ab[1] = main
        ab[2, :-1] = kf[1:-1] / dx ** 2
        dT = solve_banded((1, 1), ab, -r)
        T[1:-1] += dT
        if np.max(np.abs(dT)) < 1e-10:
            break
    Tmean = float(np.trapezoid(T, x) / w.l)
    Rmean = float(np.trapezoid([w.resistance(t) for t in T], x) / w.l)
    s = w.steady(I=I)
    print(f"{key:16s} {I:.0f} A: 1-D mean rise {Tmean - w.Ta:7.3f} K vs lumped {s['T'] - w.Ta:7.3f} K "
          f"({(s['T'] - w.Ta) / (Tmean - w.Ta) - 1:+.2%}); R 1-D {Rmean:.6f} vs lumped {s['R']:.6f} Ω "
          f"({s['R'] / Rmean - 1:+.4%}); centre {T[n // 2] - 273.15:.1f} °C")

print("\n== (d) the transient: brass 0.5 mm, current stepped 0 → 2 A at t = 0.01 s, 60 s")
w = RW.wire_3b("brass_0_5")
c = K.Circuit()
c.add(K.ISource("I1", "0", "a", K.Step(0.01, 0.0, 2.0)), CD.as_element(w, "W", "a", "0"))
tr = K.Transient(c, 60.0, start="dc", reltol=1e-8)
out = tr.run()
Tsol = out["x"][:, c.names.index("W.T")]


def ode(t, y):
    I = 2.0 if t >= 0.01 else 0.0
    return [(I * I * w.resistance(y[0]) - w.loss_power(y[0])) / w.heat_capacity(y[0])]


sol = solve_ivp(ode, (0.01, 60.0), [w.Ta], method="Radau", rtol=1e-11, atol=1e-11, dense_output=True)
sel = out["t"] > 0.02
ref = sol.sol(out["t"][sel])[0]
print(f"max |T_solver − T_Radau| {np.max(np.abs(Tsol[sel] - ref)):.2e} K over {sel.sum()} points; T(60 s) "
      f"{Tsol[-1] - 273.15:.3f} °C; steady {w.steady(I=2.0)['T'] - 273.15:.3f} °C; τ {w.time_constant(w.steady(I=2.0)['T'], I=2.0):.2f} s; "
      f"ledger relative {tr.energy()['relative']:.1e}")
