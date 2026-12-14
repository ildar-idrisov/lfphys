# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C03 (review R-S4d): the burn-out criterion of «Power line». The screen refuses a point only when the filament reaches
tungsten's melting point (3695 K); what would a 505 11 bulb do at the shown points?

(a) Tungsten's evaporation in vacuum (Hertz–Knudsen–Langmuir): the flux Γ(T) = p(T)·√(M/(2πRT)), p(T) through
    Wikipedia's «Vapor pressures of the elements» row for W (1 Pa at 3477 K, 10 Pa at 3773 K: a Clausius–Clapeyron line
    log₁₀p = −B/T + const, B from the two points), M 183.84 g/mol, ρ 19 250 kg/m³; the filament's surface recedes at
    Γ/ρ. Its diameter is the model's own (``bench.lamp_filament()``: d sized from 2.5 V 0.25 W at 2500 K). The time to
    lose 10 % of the diameter (an illustrative end of life: real filaments fail earlier at a hot spot, so this is an
    upper bound) at the rating (2500 K held) and at each shown point, the rate averaged over the build's filament
    temperature samples T_f (c01: 42 frames over two periods, the 100 Hz ripple resolved by about ten samples).
(b) The empirical life law life ∝ V^(−n) near the rating (Wikipedia «Incandescent light bulb», citing Fink and Beaty,
    Standard Handbook for Electrical Engineers: n = 16; n = 12 and 13 also used in lamp catalogues: the law is stated
    for a few per cent around the rating, so here only an order of magnitude), as the ratio life(point)/life(rated).
(c) The criterion's sensitivity: for the points next to the melting point and LD's own set-ups, the steady mean and the
    100 Hz peak of the filament by ``bench.ripple_closed_form`` (SciPy's Radau on the filament's ODE behind the network's
    Thevenin equivalent) at the assumed operating temperatures 2300, 2500 and 2700 K: which points move between «shown»
    and «burns» with the assumption alone;
(d) review R-S4c P2's fix: the drawer's «with the measured value joined linearly to the law at 2300 K the lamp's
    voltage there would rise by 4–29 %, by 3.6 % in LD's own direct set-up»: the direct points below 2300 K recomputed
    quasi-statically behind the closed form's Thevenin equivalent (E_th, Z_th) with ε = 0.099 at ≤ 1000 K (Verret and
    Ramanathan, as R-S4c used it), linear to Cezairliyan's ε_h(2300 K), the law above.

Run: SCRATCH=… ./drun.sh c03 python /rv/c03_burnout.py   (c01's /out/c01_points.json is read for (a), (b))
"""
import argparse
import json
import math
import os

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--points", default="/out/c01_points.json", help="c01's points (default /out/c01_points.json)")
ap.add_argument("--skip-c", action="store_true", help="skip part (c) (the ripple forms: a few CPU-minutes)")
ap.add_argument("--only-d", action="store_true", help="run part (d) only")
a = ap.parse_args()

import numpy as np  # noqa: E402

from s46_oscillating_circuit.engine import bench as B  # noqa: E402

R_GAS, M_W, RHO_W = 8.314462618, 0.18384, 19250.0
T1, P1, T2, P2 = 3477.0, 1.0, 3773.0, 10.0           # Wikipedia, «Vapor pressures of the elements», W: 1 Pa, 10 Pa
BB = math.log10(P2 / P1) / (1.0 / T1 - 1.0 / T2)     # K
T_MELT = 3695.0


def p_vap(T):
    return P1 * 10.0 ** (-BB * (1.0 / np.asarray(T, float) - 1.0 / T1))


def recession(T):
    """The surface's recession speed (m/s) at T: Γ/ρ."""
    T = np.asarray(T, float)
    return p_vap(T) * np.sqrt(M_W / (2 * math.pi * R_GAS * T)) / RHO_W


f = B.lamp_filament()
d = f.d
print(f"(a) tungsten's vapour pressure line: B = {BB:.0f} K (ΔH_sub ≈ {BB * math.log(10) * R_GAS / 1e3:.0f} kJ/mol); "
      f"p(2500 K) = {p_vap(2500.0):.3e} Pa, p(3695 K) = {p_vap(T_MELT):.3g} Pa")
print(f"    the model's filament: d = {d * 1e6:.2f} µm, l = {f.l * 1e3:.2f} mm (sized at 2.5 V, 0.25 W, 2500 K)")
life = lambda v: 0.05 * d / v  # noqa: E731   (s: the radius down by 5 % of d, i.e. the diameter by 10 %)
L0 = life(recession(2500.0))
print(f"    at the rating (2500 K held): recession {recession(2500.0):.3e} m/s, 10 % of the diameter in {L0 / 3600:.0f} h "
      f"(an evaporation-only upper bound of the bulb's rated life; LD prints none)")

if os.path.exists(a.points) and not a.only_d:
    pts = json.load(open(a.points, encoding="utf-8"))
    print("\n(a, b) the shown points: the evaporation-limited life (10 % of the diameter, rate averaged over the 100 Hz "
          "ripple), and the life law's ratio")
    print(f"  {'point':<22} {'U_lamp':>7} {'T_mean':>7} {'T_peak':>7} {'to melt':>8} {'evap. life':>11} "
          f"{'/ rated':>9} {'(V/2.5)^-12':>11} {'^-16':>9}")
    for p in pts:
        k = tuple(p["key"])
        if p["refused"]:
            print(f"  {str(k):<22} refused")
            continue
        Tf = np.asarray(p["T_f"], float)
        u = p["meas"]["U_lamp"]
        v = float(np.mean(recession(Tf)))
        L = life(v)
        s = f"{L:.3g} s" if L < 3600 else (f"{L / 3600:.3g} h" if L < 3.6e7 else f"{L / 3.15e7:.2g} a")
        r12, r16 = (u / 2.5) ** -12, (u / 2.5) ** -16
        print(f"  {str(k):<22} {u:7.3f} {Tf.mean():7.0f} {Tf.max():7.0f} {T_MELT - Tf.max():8.0f} {s:>11} "
              f"{L / L0:9.2e} {r12:11.2e} {r16:9.2e}")
elif not a.only_d:
    print("(a, b) skipped: c01's points not found")

if not a.skip_c and not a.only_d:
    print("\n(c) the ripple form's steady mean and 100 Hz peak (K) at the assumed T_op 2300 / 2500 / 2700 K; «melt»: "
          "the closed form's balance lies above the melting point")
    pts_c = [("direct", 0.0, 6.0), ("direct", 10.0, 8.0), ("direct", 47.0, 8.0), ("x4", 0.0, 8.0), ("x4", 10.0, 8.0),
             ("x4", 47.0, 8.0), ("x4", 100.0, 8.0), ("x8", 47.0, 6.0), ("x8", 0.0, 8.0), ("x8", 47.0, 8.0),
             ("x8", 100.0, 8.0)]
    for k in pts_c:
        cells = []
        for Top in (2300.0, 2500.0, 2700.0):
            try:
                c = B.line_closed_form(*k, "network" if k[0] == "direct" else "magnetising", T_op=Top)
                if c["T"] >= T_MELT - 1.0:
                    cells.append(f"melt (U {c['U']:.2f})")
                    continue
                r = B.ripple_closed_form(*k, T_op=Top)
                pk = r["T"] + r["ripple"]
                cells.append(f"U {r['U']:.3f} V, {r['T']:.0f} ± {r['ripple']:.0f} → {pk:.0f}"
                             + (" BURNS" if pk >= T_MELT else f" ({T_MELT - pk:.0f} K under)"))
            except Exception as e:  # noqa: BLE001
                cells.append(f"{type(e).__name__}: {e}")
        print(f"  {str(k):<22} " + " | ".join(cells))

print("\n(d) the direct points below 2300 K with a low-temperature emittance (quasi-static, behind the closed form's "
      "Thevenin equivalent)")
from lfphys.theories.models import circuit_devices as CD  # noqa: E402
SIG = 5.670374419e-8
e2300 = 0.2627 + 2.770e-5 * 2300.0


def eps_low(T):
    if T <= 1000.0:
        return 0.099
    if T >= 2300.0:
        return 0.2627 + 2.770e-5 * T
    return 0.099 + (e2300 - 0.099) * (T - 1000.0) / 1300.0


def balance(E, Z, prad):
    lo, hi = 300.0, 3690.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        R = f.resistance(mid)
        P = abs(E) ** 2 * R / abs(Z + R) ** 2
        lo, hi = (mid, hi) if P > prad(mid) else (lo, mid)
    T_ = 0.5 * (lo + hi)
    R = f.resistance(T_)
    return T_, abs(E) * R / abs(Z + R)


for k in (("direct", 47.0, 6.0), ("direct", 47.0, 8.0), ("direct", 100.0, 6.0), ("direct", 100.0, 8.0)):
    c = B.line_closed_form(*k, "network")
    E, Z = c["E_th"], c["Z_th"]
    T0, U0 = balance(E, Z, f.radiated_power)
    T1_, U1 = balance(E, Z, lambda T: eps_low(T) * SIG * f.area * (T ** 4 - f.Ta ** 4))
    print(f"  {str(k):<24} the law: {U0:.4f} V at {T0:.0f} K (closed form {c['U']:.4f} V); low-T ε: {U1:.4f} V at "
          f"{T1_:.0f} K, U {U1 / U0 - 1:+.1%}")
