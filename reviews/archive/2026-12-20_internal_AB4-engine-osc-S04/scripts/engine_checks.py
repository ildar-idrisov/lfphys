# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-AB4a (E-OSC): checks of ``core.mechanics.oscillators`` that its tests do not make.

T1  the tension in a fluid: the engine's tension at the bottom of a drag-free swing and on a conical circle, in air and in
    water, against the bob's own equation of motion written here, (m + C_A m_f) l w^2 + (m - m_f) g cos theta, with
    w^2 at the bottom from the energy (2 G (1 - cos theta0) / (I + I_A)) and on the circle from phi'^2 = G/((I + I_A)
    cos theta); and against the same without the added mass's or the buoyancy's part (what mutants E1, E2 change).
T2  the energy balance over 100 periods with the bob's and a 0.3 mm thread's drag (the module's «validity»: within
    1e-8 of E0 over 100 periods with drag; its test runs 20.5 periods at 2e-8).
T3  the double pendulum's slow mode against the stated 0.08 (r/l)^3, by the engine's function and by an independent
    eigen-solution written here (Lagrangian of a thread of l - r and a sphere hinged at its top).
T4  the slack refusal in a fluid: a release where (m - m_f) g cos theta0 <= 0 is refused; a release just above 90° in
    water from rest is refused at t = 0.

Usage (Docker, snapshot at /lf):  python engine_checks.py [--out FILE]
"""
import argparse
import json
import math

import numpy as np

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--out", default="", help="write the results as JSON here too")
ap.add_argument("--periods", type=int, default=100, help="periods of T2's runs")
args = ap.parse_args()

from lfphys.codes import code_of  # noqa: E402
from lfphys.core.mechanics import Medium  # noqa: E402
from lfphys.core.mechanics import oscillators as O  # noqa: E402
from lfphys.theories.models import drag_cylinder as DC  # noqa: E402
from lfphys.theories.models import drag_quadratic as DQ  # noqa: E402

G = 9.815708729443966
AIR = Medium.air(20.0)
WATER = Medium(rho=998.2, added_mass=0.5, mu=1.0016e-3, name="water")
out = {}

# --- T1 --------------------------------------------------------------------------------------------------------------
t1 = []
for mname, med in (("air", AIR), ("water", WATER)):
    for rho_b in (7850.0, 700.0 if mname == "air" else 2500.0):
        bob = O.Bob.sphere(0.0254, rho_b)
        p = O.Pendulum(bob, 1.0, g=G, medium=med)
        m, mf, ca, l = bob.mass, med.rho * bob.volume, med.added_mass, 1.0
        I = m * (l * l + 0.4 * bob.radius ** 2) + ca * mf * l * l
        Gc = (m - mf) * G * l
        th0 = 40.0
        s = p.release(th0, 1.2 * p.period(th0))
        w2 = 2 * Gc * (1 - math.cos(math.radians(th0))) / I
        ref = (m + ca * mf) * l * w2 + (m - mf) * G
        no_ca = m * l * w2 + (m - mf) * G
        no_b = (m + ca * mf) * l * w2 + m * G
        eng = [r["tension"] for r in s.events["zero"]]
        th = math.radians(30.0)
        ph2 = Gc / (I * math.cos(th))
        ref_c = (m + ca * mf) * l * ph2 * math.sin(th) ** 2 + (m - mf) * G * math.cos(th)
        t1.append({"medium": mname, "rho_b": rho_b, "bottom_engine_over_ref_minus1": max(abs(x / ref - 1) for x in eng),
                   "conical_engine_over_ref_minus1": p.conical_tension(30.0) / ref_c - 1,
                   "E1_mutant_shift": no_ca / ref - 1, "E2_mutant_shift": no_b / ref - 1})
out["T1_tension_in_a_fluid"] = t1

# --- T2 --------------------------------------------------------------------------------------------------------------
t2 = []
for rho_b, th0 in ((7850.0, 10.0), (7850.0, 45.0), (700.0, 10.0), (700.0, 45.0)):
    bob = O.Bob.sphere(0.0254, rho_b)
    p = O.Pendulum(bob, 1.0, g=G, medium=AIR, bob_cd=DQ.cd_standard, line_cd=DC.cd_cross,
                   suspension=O.Suspension.thread(0.3e-3))
    s = p.release(th0, args.periods * p.period(th0))
    t2.append({"rho_b": rho_b, "theta0": th0, "periods": args.periods, "energy_balance": s.energy_balance(4001),
               "amplitude_end": float(s.amplitudes()["theta"][-1])})
out["T2_energy_balance_100_periods"] = t2

# --- T3 --------------------------------------------------------------------------------------------------------------


def slow_mode(l, d, g=G):
    """Independent: generalized coordinates (alpha thread angle, beta sphere angle about its attachment point),
    T = 1/2 m (L1 a' + r b')^2 + 1/2 (2/5 m r^2) b'^2, V = m g (L1 a^2/2 + r b^2/2): det(K - w^2 M) = 0."""
    r = d / 2
    L1 = l - r
    a = L1 * L1 * (1.4 * r * r) - (L1 * r) ** 2          # det M
    b = -(L1 * L1 * g * r + 1.4 * r * r * g * L1)      # coefficient of w^2 (with sign)
    c = g * L1 * g * r                                  # det K
    disc = math.sqrt(b * b - 4 * a * c)
    w2 = (-b - disc) / (2 * a)
    w_rigid2 = g * l / (l * l + 0.4 * r * r)
    return math.sqrt(w_rigid2 / w2) - 1


t3 = []
for l, d in ((1.0, 0.0254), (0.5, 0.0254), (0.2, 0.0254), (0.25, 0.060)):
    e = O.double_pendulum_correction(l, d, G)["ratio_minus_1"]
    ind = slow_mode(l, d)
    t3.append({"l": l, "d": d, "engine": e, "independent": ind, "rel_diff": e / ind - 1,
               "coef_over_(r/l)^3": e / ((d / 2) / l) ** 3})
out["T3_double_pendulum"] = t3

# --- T4 --------------------------------------------------------------------------------------------------------------
t4 = {}
p = O.Pendulum(O.Bob.sphere(0.0254, 2500.0), 1.0, g=G, medium=WATER)
for a in (89.9, 90.0, 90.1):
    try:
        p.release(a, 0.5)
        t4[str(a)] = "ran"
    except ValueError as e:
        t4[str(a)] = code_of(e)
out["T4_slack_in_water_from_rest"] = t4

print(json.dumps(out, indent=1))
if args.out:
    with open(args.out, "w") as fh:
        json.dump(out, fh, indent=1)
