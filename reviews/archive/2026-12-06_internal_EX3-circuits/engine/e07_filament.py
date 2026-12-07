"""E07: the tungsten filament of circuit_devices against its data.
(a) White–Minges ρ/λ (room dimensions) against Cezairliyan & McClure's eq. (2) and Table 2 (2000–3600 K);
(b) the school lamp's numbers (R_cold, R_hot/R_cold, inrush) recomputed by hand from core.data;
(c) where the total emittance extrapolated below 2300 K decides the result: the steady temperature and R = U/I at
    the low voltages of s26's Lab part 1 with ε_h as used and with ε_h scaled by 0.5 and 0.25 below 2300 K (a
    sensitivity, not a claim about tungsten's true low-temperature emittance, which was not read);
(d) the share of the radiated power in the heat balance during the warm-up at 3.5 V (the ABOUT says the extrapolation
    matters «only when the filament cools after switch-off»).
Run: drun.sh e7 python /lf/reviews/archive/2026-12-06_internal_EX3-circuits/engine/e07_filament.py
"""
import math

import numpy as np

from lfphys.core import data as D
from lfphys.theories.models import circuit_devices as CD

print("== (a) ρ_room(T) = ρ_WM/λ against Cezairliyan & McClure (10^-8 Ω m)")
a, b = D.CEZAIRLIYAN["rho"]
for row in D.CEZAIRLIYAN_TABLE2:
    T = row[0]
    wm = D.tungsten_resistivity_room_dims(T) * 1e8
    print(f"T {T:5d} K: WM/λ {wm:8.3f}  C&M eq.(2) {a + b*T:8.3f}  C&M Table 2 {row[2]:8.3f}  "
          f"WM/λ / Table2 - 1 = {wm/row[2]-1:+.4f}")
print(f"T 293.15 K: WM/λ {D.tungsten_resistivity_room_dims(293.15)*1e8:.4f} (C&M's rho_293 {D.CEZAIRLIYAN['rho_293']})")

print("\n== (b) the school lamp МН 3,5-0,26 at T_op 2500 K")
f = CD.lamp("mn_3_5_0_26")
dsc = f.describe()
R_hot = 3.5 / 0.26
Rc = D.tungsten_resistivity_room_dims(293.15) * 4 * f.l / (math.pi * f.d ** 2)
print(f"d {f.d*1e6:.3f} µm, l {f.l*1e3:.3f} mm, R_cold {dsc['R_cold']:.5f} Ω (by hand {Rc:.5f}), R_hot {R_hot:.4f}, "
      f"ratio {R_hot/Rc:.3f}, inrush 3.5 V/R_cold {3.5/Rc:.4f} A")
print(f"R(2500 K) {f.resistance(2500.0):.5f} Ω, P_rad(2500 K) {f.radiated_power(2500.0):.5f} W (rating {3.5*0.26:.3f} W)")

print("\n== (c) steady state at low voltage, ε_h as used and scaled below 2300 K")


def steady(U, scale):
    lo, hi = 293.15 + 1e-6, 3695.0
    for _ in range(200):
        T = 0.5 * (lo + hi)
        eps = D.tungsten_emittance_total(T) * (scale if T < 2300 else 1.0)
        P = eps * CD.SIGMA_SB * f.area * (T ** 4 - 293.15 ** 4)
        bal = U * U / f.resistance(T) - P
        lo, hi = (T, hi) if bal > 0 else (lo, T)
    return T


print("  U (V)   T(ε)    R(ε)    T(ε/2)   R(ε/2)   T(ε/4)   R(ε/4)   (K, Ω)")
for U in (0.25, 0.5, 1.0, 2.0, 3.5):
    row = []
    for s in (1.0, 0.5, 0.25):
        T = steady(U, s)
        row += [T, f.resistance(T)]
    print(f"  {U:4.2f}  " + "  ".join(f"{v:7.2f}" for v in row))

print("\n== (d) radiated share of the electrical power during the warm-up at 3.5 V (ideal source)")
from scipy.integrate import solve_ivp  # noqa: E402


def rhs(t, y):
    T = min(max(y[0], 293.15), 3695.0)
    P_in = 3.5 ** 2 / f.resistance(T)
    return [(P_in - f.radiated_power(T)) / (f.mass * D.tungsten_cp(T))]


sol = solve_ivp(rhs, (0, 0.06), [293.15], method="Radau", rtol=1e-10, atol=1e-8, dense_output=True)
for t in (1e-3, 3e-3, 5e-3, 10e-3, 20e-3, 40e-3):
    T = sol.sol(t)[0]
    print(f"  t {t*1e3:5.1f} ms: T {T:7.1f} K, P_rad/P_in {f.radiated_power(T)/(3.5**2/f.resistance(T)):.4f}")
