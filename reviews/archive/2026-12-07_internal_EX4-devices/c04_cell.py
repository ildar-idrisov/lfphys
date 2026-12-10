# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C04 (review R-E4a): the E91 cell of theories.models.cell.

(a) a second method: the cell's equations integrated by SciPy's Radau (independent of the circuit solver) on a 10 Ω
    load for 600 s from rest, against the solver's terminal voltage; the energy bookkeeping (chemical energy drawn =
    R losses + delivered + Δ½Cv²) from the Radau run, and the solver's own ledger;
(b) the effective resistance at 100 ms (Energizer's «total effective resistance»): the model's E91 at 21 °C against
    bulletin fig. 2's 0.137 Ω, and the fig. 1 trace's 0.214 Ω;
(c) the DC operating point under load: the branches at v_k = R_k i (the slow branch τ3 ≈ 2.7 h included) against
    the transient from rest after 1 s, 60 s and 1 h — what a run started with start="dc" shows at t = 0;
(d) the device events: a switch closing a short circuit (a breakpoint jump), a short circuit present from the start, and
    a fast ramp that carries the current
    through −1 mA («charging») and −2 A («beyond_data») inside one step.
Run: ./drun.sh c04 python /lf/reviews/2026-12-07_internal_EX4-devices/c04_cell.py
"""
import argparse
import math

import numpy as np
from scipy.integrate import solve_ivp

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.parse_args()

from lfphys.theories.approx import circuits as K  # noqa: E402
from lfphys.theories.models import cell as CM  # noqa: E402

RL = 10.0
cell = CM.e91("fresh")
nb = len(cell.C)


def rhs(t, y):
    """y = [v1, v2, v3, Q (C)]; the load RL across the terminals: E − (R0 + RL) i − Σv = 0."""
    v, Q = y[:nb], y[nb]
    E, _ = cell.emf(cell.Q0 + Q)
    R, _ = cell.resistances(cell.Q0 + Q)
    i = (E - v.sum()) / (R[0] + RL)
    dv = [(i - v[k] / R[k + 1]) / cell.C[k] for k in range(nb)]
    return dv + [i]


print("== (a) 10 Ω load from rest, 600 s: Radau vs the circuit solver")
T_end = 600.0
sol = solve_ivp(rhs, (0, T_end), np.zeros(nb + 1), method="Radau", rtol=1e-11, atol=1e-13, dense_output=True)
c = K.Circuit()
c.add(CM.cell_element(cell, "B1", "p", "0"), K.Resistor("RL", "p", "0", RL))
tr = K.Transient(c, T_end, start="zero", reltol=1e-8)
out = tr.run()
t, vp = out["t"], out["v"]["p"]
ref = []
for tk in t:
    y = sol.sol(tk)
    E, _ = cell.emf(cell.Q0 + y[nb])
    R, _ = cell.resistances(cell.Q0 + y[nb])
    i = (E - y[:nb].sum()) / (R[0] + RL)
    ref.append(i * RL)
ref = np.array(ref)
sel = t > 1e-3
print(f"steps {len(t)}; max |U_solver − U_Radau| after 1 ms {np.max(np.abs(vp[sel] - ref[sel])):.2e} V; "
      f"U(1 ms) {np.interp(1e-3, t, vp):.5f}, U(1 s) {np.interp(1.0, t, vp):.5f}, U(600 s) {vp[-1]:.5f} V")
# energy from the Radau run
ts = np.linspace(0, T_end, 600001)
Y = sol.sol(ts)
Q = Y[nb]
I = np.gradient(Q, ts)
E = np.array([cell.emf(cell.Q0 + q)[0] for q in Q[::100]])
Rs = np.array([cell.resistances(cell.Q0 + q)[0] for q in Q[::100]])
ts_c, I_c, V_c = ts[::100], I[::100], Y[:nb, ::100]
chem = cell.chemical_energy(float(Q[-1]))
loss = np.trapezoid(Rs[:, 0] * I_c ** 2 + sum(V_c[k] ** 2 / Rs[:, k + 1] for k in range(nb)), ts_c)
deliv = np.trapezoid(RL * I_c ** 2, ts_c)
dW = sum(0.5 * cell.C[k] * Y[k, -1] ** 2 for k in range(nb))
print(f"chemical energy drawn {chem:.6f} J = losses {loss:.6f} + delivered {deliv:.6f} + Δ½Cv² {dW:.6f} J "
      f"(residual {(chem - loss - deliv - dW) / chem:+.1e}); solver ledger relative {tr.energy()['relative']:.1e}")

print("\n== (b) effective resistance at 100 ms")
print(f"model E91 fresh 21 °C: r(0.1 s) {cell.effective_resistance(0.1):.4f} Ω (bulletin fig. 2 at 21 °C: 0.137), "
      f"r(1 s) {cell.effective_resistance(1.0):.4f} Ω (handbook fig. 10 «1 Sec Ri» fresh: 0.130), time constants "
      + ", ".join(f"{x:.4g} s" for x in cell.time_constants()))
f = CM.E91["fig1_fit"]
r_tr = f["R0"] + f["R1"] * (1 - math.exp(-0.1 / f["tau1"])) + f["R2"] * (1 - math.exp(-0.1 / f["tau2"]))
print(f"fig. 1 trace fit: r(0.1 s) {r_tr:.4f} Ω (text: 0.107 V / 0.5 A = 0.214 Ω)")
for T_C in (-20.0, 0.0, 40.0):
    print(f"  {T_C:+5.0f} °C: r(0.1 s) {CM.e91('fresh', T_C).effective_resistance(0.1):.4f} Ω")

print("\n== (c) the DC operating point with the 10 Ω load connected")
c = K.Circuit()
c.add(CM.cell_element(CM.e91("fresh"), "B1", "p", "0"), K.Resistor("RL", "p", "0", RL))
tr = K.Transient(c, 1.0, start="dc", reltol=1e-8)
out = tr.run()
print(f"start='dc': U(0) {out['v']['p'][0]:.5f} V; from rest (a): U(1 s) {np.interp(1.0, t, vp):.5f}, U(60 s) "
      f"{np.interp(60.0, t, vp):.5f}, U(600 s) {vp[-1]:.5f} V; slow branch at DC: v3 = R3·i = "
      f"{cell.resistances(0.0)[0][3] * out['v']['p'][0] / RL:.4f} V (τ3 {cell.time_constants()[2] / 3600:.2f} h)")
sol2 = solve_ivp(rhs, (0, 3600.0), np.zeros(nb + 1), method="Radau", rtol=1e-10, atol=1e-12)
y = sol2.y[:, -1]
Eh = cell.emf(cell.Q0 + y[nb])[0]
Rh = cell.resistances(cell.Q0 + y[nb])[0]
print(f"from rest after 1 h: U {RL * (Eh - y[:nb].sum()) / (Rh[0] + RL):.5f} V (charge drawn {y[nb] / 3600 * 1e3:.1f} "
      f"mA·h, while the DC point holds the fresh state)")

print("\n== (d) device events")
cell = CM.e91("fresh")
c = K.Circuit()
c.add(CM.cell_element(cell, "B1", "p", "0"),
      K.Switch("S", "p", "0", r_on=0.03, r_off=math.inf, schedule=[(0.01, True)], closed=False))
tr = K.Transient(c, 0.02, start="dc", reltol=1e-6)
out = tr.run()
ev = [(round(e["t"], 9), e.get("kind")) for e in out["events"] if e.get("element") == "B1"]
print(f"short circuit at 10 ms through 0.03 Ω: events {ev}; flags {cell.flags}")
cell = CM.e91("fresh")
c = K.Circuit()
# the cell in series with 0.1 Ω across a source ramping from 1.0 V to 4.0 V in 1 µs at 1 ms: the current turns from
# discharging (+5 A … ) through −1 mA and −2 A within the ramp
c.add(CM.cell_element(cell, "B1", "p", "0"), K.Resistor("Rs", "p", "s", 0.1),
      K.VSource("V", "s", "0", K.Table([0.0, 1e-3, 1e-3 + 1e-6, 1.0], [1.4, 1.4, 4.0, 4.0])))
tr = K.Transient(c, 2e-3, start="dc", reltol=1e-6)
out = tr.run()
ii = out["i"]["B1"]
ii = ii.reshape(ii.shape[0], -1)[:, 0] if ii.ndim > 1 else ii
ev = [(round(e["t"], 12), e.get("kind")) for e in out["events"] if e.get("element") == "B1"]
tt = out["t"]
win = (tt >= 1e-3) & (tt <= 1e-3 + 1e-6)
print(f"ramp: accepted step times in the ramp {np.round((tt[win] - 1e-3) * 1e9, 3).tolist()} ns; cell current there "
      f"{np.round(ii[win], 3).tolist()} A; events {ev}; flags {cell.flags}")
for start in ("dc", "zero"):
    cell = CM.e91("fresh")
    c = K.Circuit()
    c.add(CM.cell_element(cell, "B1", "p", "0"),
          K.Switch("S", "p", "0", r_on=0.03, r_off=math.inf, closed=True))
    tr = K.Transient(c, 0.01, start=start, reltol=1e-6)
    out = tr.run()
    ii = out["i"]["B1"]
    ii = ii.reshape(ii.shape[0], -1)[:, 0] if ii.ndim > 1 else ii
    ev = [(e["t"], e.get("kind")) for e in out["events"] if e.get("element") == "B1"]
    print(f"short circuit (0.03 Ω) closed from the start, start={start!r}: |i| {abs(ii[0]):.2f} A at t = 0, "
          f"{abs(ii[-1]):.2f} A at 10 ms; events {ev}; flags {cell.flags}")
