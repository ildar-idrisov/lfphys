# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-AB4a (E-OSC + S04): an independent second method for S04's conical pendulum in air and its cut flight.

Nothing of ``core.mechanics.oscillators``, ``theories.models.drag_cylinder``, ``drag_quadratic`` or the world's bench is
used: the air's density and viscosity are taken from ``core.data`` (data, not physics) and checked here against the
ideal gas (M = 28.9647 g/mol, 101 325 Pa, 293.15 K) and Sutherland's law (1.716e-5 Pa s at 273.15 K, S = 110.4 K); g is the WGS 84 normal gravity written here from Somigliana's formula (NIMA TR8350.2, eq. 4-1).

The pendulum: a rigid body (a sphere of diameter d fixed to a massless thread, centre at l from the pivot) with zero spin
about the thread, in spherical coordinates (theta from the downward vertical, phi the azimuth):
    T = 1/2 I (theta'^2 + sin^2 theta phi'^2),  I = m (l^2 + 2 r_b^2 / 5) + C_A m_f l^2,  V = -(m - m_f) g l cos theta,
with the generalised forces of the ball's drag (Morrison 2016's sphere curve, written here) and of the thread's drag
element by element (Sucker & Brauer as printed by Martin 2002, written here; Gauss-Legendre on 200 nodes):
    Q_theta = -K(Omega) theta',  Q_phi = -K(Omega) sin^2 theta phi',
    K = 1/2 rho C_D(Re_b) A l^3 Omega + 1/2 rho d_t Omega int_0^L C_D(s Omega d_t / nu) s^3 ds,
Omega = sqrt(theta'^2 + sin^2 theta phi'^2). Integrated by scipy's Radau (an implicit method: a different integrator
from the engine's DOP853) at rtol 1e-11 by default; the passes of the gate are the roots of phi = 2 pi k. The started circle is the
drag-free steady circle of this body, phi'^2 = G / (I cos theta), G = (m - m_f) g l.

The cut: the ball's free flight from the state at the mark, with the drag (same curve), the buoyancy and the added
mass, by Radau to the paper at H = l + r_b + 10 mm below the pivot (ball's bottom on it).

Outputs: the README's and the captions' numbers of S04 (Watch "turns", "wood", "cut"; the bands of the thread's diameter
and of the wood's density; way 1 (H for h), way 2 (20 turns of the wooden ball), way 4 (one turn by the gate), the first
turn against the drag-free circle).

Usage (Docker, snapshot at /lf):  python indep_conical.py --part watch|bands1|bands2|bands3|ways [--out FILE]
"""
import argparse
import json
import math

import numpy as np
from scipy.integrate import solve_ivp

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--out", default="", help="write the results as JSON to this file as well")
ap.add_argument("--part", default="watch", choices=["watch", "bands1", "bands2", "bands3", "ways"],
                help="watch: the 20 turns of both balls, the first turn's loss and the cuts; bands1-3: the README's "
                     "bands of the thread's diameter and the wood's density; ways: the lab's ways, the slope over the 16 "
                     "set-ups and Stokes's band (each part runs in under 2 min on one core)")
ap.add_argument("--rtol", type=float, default=1e-11, help="Radau's relative tolerance (default 1e-11)")
args = ap.parse_args()

from lfphys.core.mechanics import Medium  # noqa: E402  (the air's data only)

AIR = Medium.air(20.0)
RHO, MU = float(AIR.rho), float(AIR.mu)
NU = MU / RHO
LAT = 55.75


def somigliana(lat_deg):
    """WGS 84 normal gravity on the ellipsoid (NIMA TR8350.2 eq. 4-1): g_e (1 + k sin^2) / sqrt(1 - e^2 sin^2)."""
    ge, k, e2 = 9.7803253359, 0.00193185265241, 6.69437999013e-3
    s2 = math.sin(math.radians(lat_deg)) ** 2
    return ge * (1 + k * s2) / math.sqrt(1 - e2 * s2)


G = somigliana(LAT)
D = 0.0254
RB = D / 2
GAP = 0.010


def cd_sphere(re):  # Morrison (2016), An Introduction to Fluid Mechanics, eq. (8.83) as printed
    return (24.0 / re + 2.6 * (re / 5.0) / (1 + (re / 5.0) ** 1.52)
            + 0.411 * (re / 2.63e5) ** -7.94 / (1 + (re / 2.63e5) ** -8.0)
            + 0.25 * (re / 1e6) / (1 + re / 1e6))


def cd_cyl(re):  # Sucker & Brauer as printed by Martin (2002), eq. (18) with xS = xN = 1
    re = np.asarray(re, float)
    return 6.8 / re ** 0.89 + 1.96 / re ** 0.5 + (1.18 - 1.0 / (2500.0 / re + re / 1100.0))


XG, WG = np.polynomial.legendre.leggauss(200)


class Pend:
    def __init__(self, rho_b, l, dt=0.3e-3, ca=0.5, drag=True):
        self.m = rho_b * math.pi * D ** 3 / 6
        self.mf = RHO * math.pi * D ** 3 / 6
        self.l, self.L, self.dt, self.drag = l, l - RB, dt, drag
        self.I = self.m * (l * l + 0.4 * RB * RB) + ca * self.mf * l * l
        self.Gm = (self.m - self.mf) * G * l
        self.A = math.pi * D * D / 4
        self.s = 0.5 * self.L * (XG + 1)
        self.ws = 0.5 * self.L * WG * self.s ** 3
        self.ca = ca

    def rate(self, th):
        return math.sqrt(self.Gm / (self.I * math.cos(th)))

    def K(self, Om):
        if not self.drag or Om <= 0:
            return 0.0, 0.0
        kb = 0.5 * RHO * cd_sphere(self.l * Om * D / NU) * self.A * self.l ** 3 * Om
        kt = 0.0
        if self.dt > 0:
            kt = 0.5 * RHO * self.dt * Om * float(self.ws @ cd_cyl(self.s * Om * self.dt / NU))
        return kb, kt

    def rhs(self, t, y):
        th, ph, thd, phd, Wb, Wt = y
        s, c = math.sin(th), math.cos(th)
        Om = math.sqrt(thd * thd + s * s * phd * phd)
        kb, kt = self.K(Om)
        k = kb + kt
        thdd = s * c * phd * phd - self.Gm * s / self.I - k * thd / self.I
        # d/dt (I s^2 phd) = -k s^2 phd  ->  phdd = (-k s^2 phd - 2 I s c thd phd) / (I s^2)
        phdd = -k * phd / self.I - 2 * c / s * thd * phd
        # the work of the drags (power = -k Omega^2 each part)
        return [thd, phd, thdd, phdd, -kb * Om * Om, -kt * Om * Om]

    def tension(self, th, Om2):
        return (self.m + self.ca * self.mf) * self.l * Om2 + (self.m - self.mf) * G * math.cos(th)


def run_circle(rho_b, l, r0, t_end, nlaps=None, **kw):
    p = Pend(rho_b, l, **kw)
    th0 = math.asin(r0 / l)
    y0 = [th0, 0.0, 0.0, p.rate(th0), 0.0, 0.0]
    evs = []
    for k in range(1, (nlaps or 60) + 1):
        def ev(t, y, k=k):
            return y[1] - 2 * math.pi * k
        ev.direction = 1
        evs.append(ev)
    sol = solve_ivp(p.rhs, (0, t_end), y0, method="Radau", rtol=args.rtol, atol=1e-3 * args.rtol, dense_output=True, events=evs)
    laps = [float(te[0]) for te in sol.t_events if len(te)]
    return p, sol, laps


def state(p, sol, t):
    th, ph, thd, phd, Wb, Wt = sol.sol(t)
    r = p.l * math.sin(th)
    h = p.l * math.cos(th)
    return {"th": th, "ph": ph, "thd": thd, "phd": phd, "r": r, "h": h, "Wb": Wb, "Wt": Wt}


def energy(p, st):
    Om2 = st["thd"] ** 2 + math.sin(st["th"]) ** 2 * st["phd"] ** 2
    return 0.5 * p.I * Om2 - p.Gm * math.cos(st["th"])


def cut_flight(p, st, mark_deg):
    """Free flight from the state (theta, phi, theta', phi') with drag, buoyancy, added mass; to the paper."""
    th, ph, thd, phd = st["th"], st["ph"], st["thd"], st["phd"]
    l = p.l
    # position (x, z horizontal, y up) and velocity of the centre
    er = np.array([math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), -math.cos(th)])
    eth = np.array([math.cos(th) * math.cos(ph), math.cos(th) * math.sin(ph), math.sin(th)])
    eph = np.array([-math.sin(ph), math.cos(ph), 0.0])
    r0 = l * er
    v0 = l * (thd * eth + math.sin(th) * phd * eph)
    m, mf = p.m, p.mf
    M = m + 0.5 * mf
    H = l + RB + GAP
    ground = -H + RB

    def f(t, y):
        v = y[3:6]
        sp = float(np.linalg.norm(v))
        Fd = -0.5 * RHO * cd_sphere(sp * D / NU) * p.A * sp * v if sp > 0 else np.zeros(3)
        a = (Fd + np.array([0, 0, -(m - mf) * G])) / M
        return np.concatenate([v, a])

    def land(t, y):
        return y[2] - ground
    land.terminal, land.direction = True, -1
    sol = solve_ivp(f, (0, 5.0), np.concatenate([r0, v0]), method="Radau", rtol=1e-12, atol=1e-15, events=[land],
                    dense_output=True)
    tl = float(sol.t_events[0][0])
    rl = sol.sol(tl)[:3]
    d = rl[:2] - r0[:2]
    radial = r0[:2] / np.linalg.norm(r0[:2])
    ang = math.degrees(math.acos(float(d @ radial) / float(np.linalg.norm(d))))
    vh = v0[:2]
    tang = np.array([-radial[1], radial[0]])
    vt = math.degrees(math.atan2(float(vh @ radial), float(vh @ tang)))
    return {"flown": float(np.linalg.norm(d)), "angle_radius": ang, "fall": float(r0[2] - rl[2]), "T": tl,
            "speed": float(np.linalg.norm(v0)), "v_vs_tangent": vt}


def turns20(rho_b, l=0.5, r0=0.2, **kw):
    p, sol, laps = run_circle(rho_b, l, r0, 32.0, nlaps=22, **kw)
    st = state(p, sol, laps[19])
    lost_b, lost_t = -st["Wb"], -st["Wt"]
    return {"T1": laps[0], "t20": laps[19], "r20": st["r"], "h20": st["h"], "d20": st["r"] / r0 - 1,
            "lost_mJ": 1e3 * (lost_b + lost_t), "lost_thread_mJ": 1e3 * lost_t,
            "thread_share": lost_t / (lost_b + lost_t),
            "E_balance": abs(energy(p, st) - energy(p, state(p, sol, 0.0)) - st["Wb"] - st["Wt"])
            / abs(energy(p, state(p, sol, 0.0)) + p.Gm),
            "drag_free_T": 2 * math.pi / p.rate(math.asin(r0 / l))}, p, sol, laps


out = {"g": G, "rho_air": RHO, "mu_air": MU, "part": args.part, "rtol": args.rtol,
       "rho_air_ideal_gas": 101325.0 * 0.0289647 / (8.314462618 * 293.15),
       "mu_air_sutherland": 1.716e-5 * (293.15 / 273.15) ** 1.5 * (273.15 + 110.4) / (293.15 + 110.4)}
h0 = math.sqrt(0.25 - 0.04)
if args.part in ("watch", "ways"):
    res, p_s, sol_s, laps_s = turns20(7850.0)
    res_w, p_w, sol_w, laps_w = turns20(700.0)
if args.part == "watch":
    out["steel_20"] = res
    out["wood_20"] = res_w
    out["steel_first_turn_vs_dragfree_pct"] = 100 * (res["T1"] / res["drag_free_T"] - 1)
    out["wood_first_turn_vs_dragfree_pct"] = 100 * (res_w["T1"] / res_w["drag_free_T"] - 1)
    out["point_formula_T"] = 2 * math.pi * math.sqrt(h0 / G)
    out["dragfree_vs_point_pct"] = 100 * (res["drag_free_T"] / out["point_formula_T"] - 1)
    # the first turn's loss: the same drag on balls of the same size and speed, relative to each ball's energy
    for name, p, sol, laps in (("steel", p_s, sol_s, laps_s), ("wood", p_w, sol_w, laps_w)):
        s0, s1 = state(p, sol, 0.0), state(p, sol, laps[0])
        Ek0 = 0.5 * p.I * (math.sin(s0["th"]) * s0["phd"]) ** 2
        lost = -(s1["Wb"] + s1["Wt"])
        v0 = p.l * math.sin(s0["th"]) * s0["phd"]
        v1 = p.l * math.sqrt(s1["thd"] ** 2 + (math.sin(s1["th"]) * s1["phd"]) ** 2)
        out[f"{name}_first_turn"] = {"lost_mJ": 1e3 * lost, "Ek0_mJ": 1e3 * Ek0, "lost_over_Ek0": lost / Ek0,
                                    "speed_change_pct": 100 * (v1 / v0 - 1), "mass_g": 1e3 * p.m}
    from scipy.optimize import brentq
    for name, p, sol in (("steel", p_s, sol_s), ("wood", p_w, sol_w)):
        for mark in (90, 180, 270, 0):
            target = 2 * math.pi if mark == 0 else math.radians(mark)
            tc = brentq(lambda t: sol.sol(t)[1] - target, 1e-6, 2.0, xtol=1e-15)
            out[f"cut_{name}_{mark}"] = cut_flight(p, state(p, sol, tc), mark)
            out[f"cut_{name}_{mark}"]["t_cut"] = tc
BANDS = {"bands1": (("steel_t0.2", 7850.0, {"dt": 0.2e-3}), ("steel_t0.5", 7850.0, {"dt": 0.5e-3}),
                    ("steel_nothread", 7850.0, {"dt": 0.0})),
         "bands2": (("wood_t0.2", 700.0, {"dt": 0.2e-3}), ("wood_t0.5", 700.0, {"dt": 0.5e-3}),
                    ("wood_nothread", 700.0, {"dt": 0.0})),
         "bands3": (("wood_rho600", 600.0, {}), ("wood_rho900", 900.0, {}))}
if args.part in BANDS:
    out["bands_d20_pct"] = {label: 100 * turns20(rho_b, **kw)[0]["d20"] for label, rho_b, kw in BANDS[args.part]}
if args.part == "ways":
    for name, rho_b in (("steel", 7850.0), ("wood", 700.0)):
        p0 = Pend(rho_b, 0.5, drag=False)
        th = math.asin(0.4)
        om = p0.rate(th)
        beta = math.sqrt(om / (2 * NU))
        ca = 0.5 + 9 / (4 * beta * RB)
        p1 = Pend(rho_b, 0.5, ca=ca, drag=False)
        out[f"stokes_CA_{name}"] = {"C_A": ca, "dT": p0.rate(th) / p1.rate(th) - 1}
    H = 0.5 + RB + GAP
    m_s, m_w = p_s.m, p_w.m
    w = {}
    st1 = state(p_s, sol_s, laps_s[0])
    T1 = laps_s[0]
    Fg = m_s * 4 * math.pi ** 2 * 0.2 / T1 ** 2
    w["way1_FH_over_Fg_minus1"] = (m_s * G * 0.2 / H) / Fg - 1
    w["way4_Fg_over_Fh_minus1_exact"] = Fg / (m_s * G * 0.2 / st1["h"]) - 1
    w["H_minus_h_mm"] = 1e3 * (H - st1["h"])
    t20 = laps_w[19]
    st20 = state(p_w, sol_w, t20)
    Fs = m_w * 4 * math.pi ** 2 * 0.2 / (t20 / 20) ** 2
    w["way2_wood_Fs_over_Fh0_minus1"] = Fs / (m_w * G * 0.2 / h0) - 1
    w["way2_wood_Fs_over_Fh_end_minus1"] = Fs / (m_w * G * 0.2 / st20["h"]) - 1
    t20s = laps_s[19]
    Fs_s = m_s * 4 * math.pi ** 2 * 0.2 / (t20s / 20) ** 2
    w["way2_steel_Fs_over_Fh0_minus1"] = Fs_s / (m_s * G * 0.2 / h0) - 1
    th0 = math.asin(0.4)
    w["way3_pull_steel_N"] = (m_s - p_s.mf) * G * math.tan(th0)
    w["way3_pull_wood_N"] = (m_w - p_w.mf) * G * math.tan(th0)
    pd = Pend(7850.0, 0.5, drag=False)
    om = pd.rate(th0)
    w["way3_tension_circling_N"] = pd.tension(th0, (om * math.sin(th0)) ** 2)
    w["way3_tension_at_rest_N"] = (m_s - p_s.mf) * G / math.cos(th0)
    out["ways"] = w
    xs, ys = [], []
    for rho_b in (7850.0, 700.0):
        for l in (0.5, 1.0):
            for r in (0.1, 0.15, 0.2, 0.25):
                p, sol, laps = run_circle(rho_b, l, r, 1.2 * 2 * math.pi / Pend(rho_b, l, drag=False).rate(
                    math.asin(r / l)), nlaps=1)
                st = state(p, sol, laps[0])
                xs.append(p.m * G * r / st["h"])
                ys.append(p.m * 4 * math.pi ** 2 * r / laps[0] ** 2)
    xs, ys = np.array(xs), np.array(ys)
    out["slope_bench"] = {"k": float(xs @ ys / (xs @ xs)), "min": float((ys / xs).min()), "max": float((ys / xs).max())}

print(json.dumps(out, indent=1, default=float))
if args.out:
    with open(args.out, "w") as fh:
        json.dump(out, fh, indent=1, default=float)
