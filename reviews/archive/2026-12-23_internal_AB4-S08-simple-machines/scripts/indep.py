# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""R-W08: independent computation of S08's numbers (no lfphys import): closed forms and an own event-driven
stick-slip integration (piecewise analytic + a second, plain RK45 integration of the same ODE)."""
import argparse, math, json
import numpy as np
from scipy.integrate import solve_ivp

ap = argparse.ArgumentParser(description=__doc__); ap.parse_args()
g = 9.80665
mh, ms = 0.006, 0.002
w = (mh + ms / 2) * g
out = {}

def rnd(x, d=0.1):
    return math.floor(x / d + 0.5) * d

# ---------------- lever ----------------
def lever(pivot, a, m, phi, tau0=0.002):
    xp = 0.0 if pivot == "centre" else -0.5
    l = 0.5 - xp
    d = 0.0 - xp
    c = math.cos(math.radians(phi))
    bal = (m * g * a + 0.458 * g * d) / (l * c)
    hi = bal + tau0 / (l * c)
    ind = hi + w * (c - 1.0)
    return dict(bal=bal, hi=hi, lo=bal - tau0 / (l * c), ind=ind, shown=rnd(max(ind, 0)), l=l)

L = {}
L["centre_100_0.2"] = lever("centre", 0.2, 0.1, 0)
L["end_100_0.2"] = lever("end", 0.2, 0.1, 0)
L["naive_100_0.2_end"] = 0.1 * g * 0.2 / 1.0
L["Mgd_end"] = 0.458 * g * 0.5
phis = [0, 10, 20, 30, 40]
row = [lever("end", 0.3, 0.2, p) for p in phis]
L["lab_phi_200_0.3_end_shown"] = [r["shown"] for r in row]
L["lab_phi_Flcos"] = [r["shown"] * r["l"] * math.cos(math.radians(p)) for r, p in zip(row, phis)]
L["lab_phi_Fl"] = [r["shown"] * r["l"] for r in row]
L["lab_phi_moment"] = 0.2 * g * 0.3 + 0.458 * g * 0.5
ARMS = [0.1, 0.15, 0.2, 0.25, 0.3, 0.4]
for piv in ("end", "centre"):
    for loads in ([0.1], [0.05, 0.1, 0.15, 0.2]):
        X, Y = [], []
        for m in loads:
            for a in ARMS:
                r = lever(piv, a, m, 0)
                X.append(m * g * a); Y.append(r["shown"] * r["l"])
        p = np.polyfit(X, Y, 1)
        L[f"fit_{piv}_{len(loads)}loads"] = dict(slope=p[0], intercept=p[1])
L["end_100_shown_over_arms"] = [lever("end", a, 0.1, 0)["shown"] for a in ARMS]
L["naive_over_arms"] = [0.1 * g * a for a in ARMS]
L["band_half_centre"] = 0.002 / 0.5
L["band_half_end"] = 0.002 / 1.0
L["tau_band_div_centre"] = (0.005 - 0.0) / 0.5 / 0.1
out["lever"] = L

# ---------------- pulleys ----------------
def rho(mu, r=0.002):
    return r * mu / math.sqrt(1 + mu * mu)

def tackle(machine, m_load, m_p, mu=0.3, R=0.025):
    c = rho(mu) / R
    W = m_load * g
    if machine == "fixed":
        # in: the load's rope (down), out: the pull (down); bearing T_in + T_out + m g
        T = (W * (1 + c) + c * m_p * g) / (1 - c)
        return dict(F=T, n=1, Wb=0.0, Ts=[W, T])
    order = ["m"] if machine == "movable" else ["m", "f", "m", "f"]
    # T_out = a T_in + b per sheave; chain from T0; balance on the movable block: sum (T_in + T_out) of moving = W + n_m m g
    def chain(T0):
        Ts = [T0]
        for kind in order:
            Ti = Ts[-1]
            if kind == "m":
                To = (Ti * (1 + c) - c * m_p * g) / (1 - c)
            else:
                To = (Ti * (1 + c) + c * m_p * g) / (1 - c)
            Ts.append(To)
        return Ts
    nm = order.count("m")
    def resid(T0):
        Ts = chain(T0)
        return sum(Ts[j] + Ts[j + 1] for j, k in enumerate(order) if k == "m") - (W + nm * m_p * g)
    r0, r1 = resid(0.0), resid(1.0)
    T0 = -r0 / (r1 - r0)
    Ts = chain(T0)
    return dict(F=Ts[-1], n=2 * nm, Wb=nm * m_p * g, Ts=Ts)

P = {}
for mach in ("fixed", "movable", "tackle"):
    for mp in (0.02, 0.05):
        for mg in (100, 200, 300, 400):
            t = tackle(mach, mg / 1000, mp)
            W = mg / 1000 * g
            eta = W / (t["n"] * t["F"])
            lift = t["Wb"] / (t["n"] * t["F"])
            P[f"{mach}_{int(mp*1000)}_{mg}"] = dict(F=t["F"], eta=100 * eta, lift=100 * lift, axle=100 * (1 - eta - lift),
                                                     F0=(W + t["Wb"]) / t["n"], used=rnd(t["F"]),
                                                     hanging=rnd(max(t["F"] - (2 * w if mach != "movable" else 0), 0)))
# readings of the ways
f = P["fixed_50_100"]; P["way_fixed_hanging_eta"] = 100 * 0.1 * g / f["hanging"]
t = P["tackle_20_100"]; P["way_tackle20_hanging_eta"] = 100 * 0.1 * g / (4 * t["hanging"])
P["way_movable50_read_eta"] = 100 * 0.1 * g / (2 * P["movable_50_100"]["used"])
P["mu_band_movable_50_100"] = [tackle("movable", 0.1, 0.05, mu)["F"] for mu in (0.2, 0.4)]
P["block_mass_variant_movable_50_100"] = None
out["pulleys"] = P

# ---------------- incline ----------------
def incline(alpha, mu_s, mu_k, load=0.0, V=0.05, zero="used", k=40.0, t_end=10.0, numeric=False):
    a = math.radians(alpha)
    M = 0.110 + load
    Mi = M + mh + ms / 3
    mw = mh + ms / 2
    N = M * g * math.cos(a)
    Wt = (M + mw) * g * math.sin(a)
    Fs, Fk = Wt + mu_s * N, Wt + mu_k * N
    need = Wt - mu_s * N
    q0 = need if need > 0 else 0.0
    zero_off = w * (math.sin(a) if zero == "used" else 1.0)
    om = math.sqrt(k / Mi)
    D = (mu_s - mu_k) * N / k
    kA = k * math.hypot(D, V / om)
    t_slip = (Fs - q0) / (k * V)
    res = dict(t_slip=t_slip, F_start=Fs - zero_off, F_peak=Fk + kA - zero_off, jump=kA - k * D, trough=Fk - kA - zero_off,
               mean=Fk - zero_off, period=2 * D / V + (math.pi + 2 * math.atan(V / (om * D))) / om,
               eta_mean=100 * M * g * math.sin(a) / (Fk - zero_off), eta_start=100 * M * g * math.sin(a) / (Fs - zero_off),
               eta_cf=100 * math.sin(a) / (math.sin(a) + mu_k * math.cos(a)), q0=q0, Pw=mw * g * math.sin(a))
    if numeric:
        # plain integration of the same model with an event-driven stick/slip switch (own code)
        def rhs_slip(t, y):
            x, v = y
            q = k * max(q0 / k + V * t - x, 0.0)
            return [v, (q - Wt - mu_k * N) / Mi]
        t, x = 0.0, 0.0
        slips, ts_all, q_all = [], [], []
        while t < t_end:
            # stick: q grows at k V until Fs
            u = q0 / k + V * t - x
            t1 = t + max((Fs / k - u) / V, 0.0)
            if t1 >= t_end:
                break
            slips.append(t1)
            ev = lambda tt, y: y[1] if tt > t1 + 1e-9 else 1.0
            ev.terminal, ev.direction = True, -1
            sol = solve_ivp(rhs_slip, (t1, t_end), [x, 0.0], events=ev, rtol=1e-12, atol=1e-14, dense_output=True,
                            max_step=1e-3)
            tt = np.linspace(t1, sol.t[-1], 400)
            yy = sol.sol(tt)
            q_all += list(k * (q0 / k + V * tt - yy[0]))
            t, x = sol.t[-1], sol.y[0][-1]
            if sol.status != 1:
                break
        res["num_slips"] = slips[:6]
        res["num_period"] = float(np.mean(np.diff(slips[1:]))) if len(slips) > 3 else None
        res["num_peak"] = max(q_all) - zero_off
        res["num_trough"] = min(q_all) - zero_off
    return res

I = {}
I["watch_wood"] = incline(30, 0.28, 0.17, zero="hanging", numeric=True)
I["watch_felt"] = incline(30, 0.29, 0.22, zero="hanging", numeric=True)
I["watch_wood_used"] = incline(30, 0.28, 0.17, zero="used")
I["watch_low_by"] = w * (1 - 0.5)
for s, (a_, b_) in {"wood": (0.28, 0.17), "felt": (0.29, 0.22)}.items():
    for ang in (10, 20, 30, 45):
        for ld in (0.0, 0.1, 0.2):
            I[f"ex_{s}_{ang}_{int(ld*1000)}"] = incline(ang, a_, b_, ld)
I["lab_10_wood_hanging"] = incline(10, 0.28, 0.17, zero="hanging")
I["lab_10_wood_used"] = incline(10, 0.28, 0.17, zero="used")
for ang in (10, 45):
    a = math.radians(ang)
    I[f"board_H_{ang}"] = math.sin(a) + 0.02 * math.cos(a)
    I[f"board_ratio_{ang}"] = (math.sin(a) + 0.02 * math.cos(a)) / math.sin(a)
I["speed_band_30"] = [incline(30, 0.28, 0.17, V=v)["jump"] for v in (0.02, 0.05, 0.10)]
I["self_slide_angles"] = [math.degrees(math.atan(m)) for m in (0.28, 0.29)]
out["incline"] = I
print(json.dumps(out, indent=1, default=float))
