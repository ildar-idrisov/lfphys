# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 design (2026-12-07), S24, S25, S27: the numbers of the DC benches (closed forms of the benches' networks with the
engine's instrument values; the worlds compute them by the network solver).

S24  The 3B resistance apparatus 1009949 (1000 mm wires: constantan 0.35, 0.5, 0.7 (two), 1.0 mm; brass 0.5 mm):
     each wire's resistance from ISOTAN's resistivity (49 µΩ cm, ±10 %) and CuZn37's (6.67 µΩ cm, Matthey); the two
     ways of placing the voltmeter with the Fluke 87V's inputs (A: 0.03 V/A burden; mA: 1.8 V/A); the ohmmeter's
     reading with its accuracy; the wire's steady temperature in still air at a current (natural convection by
     Churchill & Chu's correlation for a horizontal cylinder plus radiation, air properties from simple fits: an
     *estimate* for the design; the engine step reads the correlation and air's data in their sources).
S25  Two resistors in series with a voltmeter of 10 MΩ across each in turn; two in parallel with one ammeter (mA
     input) moved between the branches.
S27  An AA alkaline cell with the «total effective resistance» of Energizer's bulletin (its fig. 1: 1.485 V at 5 mA,
     1.378 V at 505 mA after 100 ms: 0.214 Ω) on a rheostat; the voltmeter's two places; the short circuit through the
     ammeter's inputs; and the laboratory supply E3610A, which has no such internal resistance.
"""
import math

RHO_CONSTANTAN = 49e-8        # Ω m (ISOTAN: «49» µΩ cm at +20 °C, tolerance ±10 %)
RHO_BRASS = 6.67e-8           # Ω m (Matthey CuZn37: «Electrical resistivity … 6.67» µΩ cm)
ALPHA_BRASS = 1.7e-3          # 1/K: search snippets of KME and Wieland sheets, NOT read in full (design estimate)
TCR_CONSTANTAN = (-80e-6, 40e-6)
R_A, R_MA, R_V = 0.03, 1.8, 10e6   # Fluke 87V: A input, mA input burdens; voltage input
R_LEAD = 1.7241e-8 * 0.5 / 0.5e-6  # one 0.5 m lead of 0.5 mm² copper at 20 °C
SIGMA = 5.670374419e-8


def wire_R(rho, d, l=1.0):
    return rho * l / (math.pi * d * d / 4)


def air(Tf):
    """Rough air properties at the film temperature (K): k, ν, Pr (design estimate only)."""
    mu = 1.716e-5 * (Tf / 273.15) ** 1.5 * (273.15 + 110.4) / (Tf + 110.4)   # Sutherland
    rho = 101325 / (287.05 * Tf)
    k = 0.0241 * (Tf / 273.15) ** 0.81
    return k, mu / rho, 0.71


def wire_temperature(P_per_m, d, eps, Ta=293.15):
    """Steady temperature of a horizontal wire dissipating P_per_m (W/m) in still air."""
    lo, hi = Ta, Ta + 1500
    for _ in range(200):
        T = 0.5 * (lo + hi)
        Tf = 0.5 * (T + Ta)
        k, nu, Pr = air(Tf)
        Ra = 9.81 * (1 / Tf) * (T - Ta) * d ** 3 / (nu * nu / Pr)
        Nu = (0.60 + 0.387 * Ra ** (1 / 6) / (1 + (0.559 / Pr) ** (9 / 16)) ** (8 / 27)) ** 2
        q = Nu * k / d * (T - Ta) * math.pi * d + eps * SIGMA * (T ** 4 - Ta ** 4) * math.pi * d
        if q > P_per_m:
            hi = T
        else:
            lo = T
    return T


def s24():
    print("S24: the 3B resistance apparatus, 1 m wires")
    wires = [("constantan 0.35 mm", RHO_CONSTANTAN, 0.35e-3), ("constantan 0.5 mm", RHO_CONSTANTAN, 0.5e-3),
             ("constantan 0.7 mm", RHO_CONSTANTAN, 0.7e-3), ("constantan 1.0 mm", RHO_CONSTANTAN, 1.0e-3),
             ("brass 0.5 mm", RHO_BRASS, 0.5e-3)]
    for name, rho, d in wires:
        R = wire_R(rho, d)
        print(f"  {name}: R = {R:.4f} Ω" + (" (±10 %: ISOTAN's tolerance of the resistivity)" if rho == RHO_CONSTANTAN else " (CuZn37's typical resistivity; no tolerance printed)"))
        for inp, Ra in (("A", R_A), ("mA", R_MA)):
            Rv = R * R_V / (R + R_V)
            print(f"    U/I, ammeter {inp} input: voltmeter across the wire {Rv:.4f} Ω ({100 * (Rv / R - 1):+.4f} %); "
                  f"across wire + ammeter {R + Ra:.4f} Ω ({100 * Ra / R:+.1f} %)")
        # ohmmeter 600 Ω range: 0.1 Ω resolution, ±(0.2 % + 2 counts)
        rd = round(R, 1)
        print(f"    ohmmeter (600 Ω range): reads {rd:.1f} ± {0.002 * rd + 0.2:.1f} Ω (without the leads' own resistance)")
    print("  the two 0.7 mm wires: in series (2 m) {:.4f} Ω, in parallel (twice the area) {:.4f} Ω".format(
        2 * wire_R(RHO_CONSTANTAN, 0.7e-3), wire_R(RHO_CONSTANTAN, 0.7e-3) / 2))
    print("  steady temperature in still air at 20 °C (estimate; ε a band since the surfaces' emissivity is not given):")
    for name, rho, d, alpha in (("brass 0.5 mm", RHO_BRASS, 0.5e-3, ALPHA_BRASS),
                                ("constantan 0.35 mm", RHO_CONSTANTAN, 0.35e-3, None),
                                ("constantan 1.0 mm", RHO_CONSTANTAN, 1.0e-3, None)):
        for I in (0.5, 1.0, 2.0, 3.0):
            row = f"    {name}, {I:.1f} A:"
            for eps in (0.1, 0.5):
                R0 = wire_R(rho, d)
                T = 293.15
                for _ in range(50):          # the wire's own R(T) for brass
                    R = R0 * (1 + alpha * (T - 293.15)) if alpha else R0
                    T = wire_temperature(I * I * R, d, eps)
                dR = (alpha * (T - 293.15)) if alpha else None
                row += f" ε {eps}: {T - 273.15:6.1f} °C" + (f" (R +{100 * dR:.2f} %)" if dR is not None else
                                                              f" (R within {1e6 * TCR_CONSTANTAN[0] * (T - 293.15) / 1e4:+.2f} … "
                                                              f"{1e6 * TCR_CONSTANTAN[1] * (T - 293.15) / 1e4:+.2f} % by ISOTAN's TCR band, "
                                                              f"which holds only to +105 °C)")
            print(row)


def s25():
    print("S25: series and parallel with real meters")
    U = 10.0
    for R in (10.0, 1e3, 100e3, 1e6):
        Rp = R * R_V / (R + R_V)
        u1 = U * Rp / (Rp + R)
        print(f"  series 2 × {R:g} Ω on {U} V: the voltmeter across one reads {u1:.4f} V (ideal 5), the two readings "
              f"sum to {2 * u1:.4f} V ({100 * (2 * u1 / U - 1):+.2f} %); across both {U * 1:.4f} V")
    U = 3.0
    R1, R2 = 10.0, 20.0
    Rs = 2 * R_LEAD
    for inp, Ra in (("mA", R_MA), ("A", R_A)):
        i1 = U / (R1 + Ra + Rs + R1 * 0 + 0)  # one branch with the ammeter, the leads in the main line (approx)
        # exact: supply - leads (Rs) - node; branch 1 with ammeter, branch 2 without
        def par(a, b):
            return a * b / (a + b)
        I_tot_with_A_in_1 = U / (Rs + par(R1 + Ra, R2))
        Vn = U - I_tot_with_A_in_1 * Rs
        i1 = Vn / (R1 + Ra)
        I_tot_with_A_in_2 = U / (Rs + par(R1, R2 + Ra))
        i2 = (U - I_tot_with_A_in_2 * Rs) / (R2 + Ra)
        I_main = U / (Rs + Ra + par(R1, R2))
        print(f"  parallel {R1:g} Ω ∥ {R2:g} Ω on {U} V, one ammeter ({inp} input) moved: I1 {i1:.4f} A, I2 {i2:.4f} A, "
              f"sum {i1 + i2:.4f} A; in the main line {I_main:.4f} A ({100 * ((i1 + i2) / I_main - 1):+.2f} %); "
              f"without meters {U / (Rs + par(R1, R2)):.4f} A")


def s27():
    print("S27: an AA alkaline cell (Energizer bulletin fig. 1: 0.214 Ω after 100 ms) and the lab supply")
    r = 0.107 / 0.500
    E = 1.485 + 0.005 * r
    print(f"  E = {E:.4f} V (from 1.485 V at 5 mA), r = {r:.3f} Ω")
    Rl2 = 2 * R_LEAD
    for R in (20.0, 10.0, 5.0, 2.0, 1.0, 0.5):
        I = E / (r + R + Rl2 + R_A)
        U_cell = E - I * r
        U_both = E - I * r - I * R_A + 0 * Rl2
        print(f"  rheostat {R:5.1f} Ω: I {I:.4f} A, U at the cell {U_cell:.4f} V, U across cell + ammeter (A) "
              f"{E - I * (r) - I * R_A:.4f} V")
    for inp, Ra in (("A", R_A), ("mA", R_MA)):
        Isc = E / (r + Rl2 + Ra)
        print(f"  short circuit through the ammeter's {inp} input and the two leads: I {Isc:.3f} A (E/r = {E / r:.2f} A); "
              f"r taken as E/I {E / Isc:.3f} Ω ({100 * (E / Isc / r - 1):+.0f} %)")
    print(f"  r from the slope with the voltmeter across the cell and the A-input ammeter: r + 0.03 Ω = {r + R_A:.3f} Ω "
          f"({100 * R_A / r:+.0f} %); with the mA input: {r + R_MA:.3f} Ω ({100 * R_MA / r:+.0f} %)")
    r_sup = (1e-4 * 4.5 + 2e-3) / 3.0
    print(f"  E3610A set to 4.5 V (8 V/3 A range): output resistance ≤ (0.01 % + 2 mV)/3 A = {r_sup * 1e3:.2f} mΩ, then "
          f"the 3 A limit: a 'short circuit' gives 3 A, not E/r = {4.5 / r_sup:.0f} A")


if __name__ == "__main__":
    s24()
    s25()
    s27()
