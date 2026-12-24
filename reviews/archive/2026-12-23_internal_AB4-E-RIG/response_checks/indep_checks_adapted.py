# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Processing P-RIG: the review's scripts/indep_checks.py with two adaptations to the processed API, the rest
unchanged: part G accepts steady_pull's per-key None (N-6) and counts whether each None is justified; part I's held
block takes the thread's tension with the weight share the engine now uses (``Slide.m_weight``: m_h + m_s/2, S-6) and
LD 314 141 zeroed hanging as the chain's reference (its default is now «as used», N-3).

Review R-RIG (AB4-c): independent checks of core.mechanics.rigid and theories.models.instruments_mechanical.

Every reference here is computed by a second method written for this review (not the engine's formulas):
A pivot friction by vector quadrature of pressure distributions; B the lever's band by its own torque and reaction and
a bisection on «holds»; C a lever's release by its own ODE (the angular acceleration solved by Brent's method, LSODA);
D a sheave's moment balance as a quadratic in T_out; E tackles by one simultaneous nonlinear solve of all sheaves
(scipy fsolve); F Atwood by fsolve of its three equations; G the incline's steady pulls by a 2 x 2 linear force
balance; H the spring drag by a piecewise-analytic simulator (harmonic slips, parabolic slack phases, linear sticks,
event times by root finding); I the dynamometer's reading by a chain of N masses in static equilibrium.
Run in the lfphys-viz container with the snapshot at /lf: python scripts/indep_checks.py --out out/indep_checks.txt
"""
import argparse
import math
import sys

import numpy as np
from scipy import integrate, optimize

from lfphys.core.mechanics import rigid as R
from lfphys.theories.models import instruments_mechanical as IM

G = 9.80665
L = []


def say(*a):
    s = " ".join(str(x) for x in a)
    L.append(s)
    print(s, flush=True)


# ------------------------------------------------------------------------------------------------------------------
def part_A():
    say("A. pivot friction: moment / |resultant| of a pressure distribution over the contact arc, by quadrature")
    r, rows = 0.002, []
    for mu in (0.1, 0.2, 0.4, 0.8):
        def rho_of(p, a, b):
            th = np.linspace(a, b, 200001)
            w = np.full_like(th, (b - a) / (len(th) - 1)); w[0] *= .5; w[-1] *= .5
            pr = p(th)
            # bearing on pin: normal pushes towards the centre direction -n = -(sin th, cos th)?? take n outward at
            # angle th from the load axis (pointing down): n = (sin th, -cos th); normal force on pin -p n; friction
            # mu p along the tangent t = (cos th, sin th) (one sense of rotation)
            n = np.array([np.sin(th), -np.cos(th)]); t = np.array([np.cos(th), np.sin(th)])
            F = ((-pr * n + mu * pr * t) * r * w).sum(axis=1)
            M = (mu * pr * r * r * w).sum()
            return M / np.hypot(*F)
        line = r * mu / math.sqrt(1 + mu * mu)
        cosw = rho_of(lambda th: np.cos(th), -math.pi / 2, math.pi / 2)
        unif = rho_of(lambda th: np.ones_like(th), -math.pi / 2, math.pi / 2)
        eng_l = R.Pivot(r, R.Friction(mu)).rho(False)
        eng_w = R.Pivot(r, R.Friction(mu), contact="worn").rho(False)
        say(f"   mu {mu}: line engine/closed {eng_l/line:.12f}; cosine (run-in) quadrature/line {cosw/line:.9f} "
            f"(4/pi {4/math.pi:.9f}), engine worn/quadrature {eng_w/cosw:.9f}; UNIFORM pressure (fitted pin) "
            f"quadrature/line {unif/line:.6f} (pi/2 = {math.pi/2:.6f}) > 4/pi")
        rows.append((eng_l / line - 1, eng_w / cosw - 1))
    say(f"   max |engine - quadrature|: line {max(abs(a) for a, _ in rows):.1e}, worn {max(abs(b) for _, b in rows):.1e}")


# ------------------------------------------------------------------------------------------------------------------
def own_torque_reaction(bar_m, com, loads, theta, g):
    c, s = math.cos(theta), math.sin(theta)
    tau, F = 0.0, np.array([0.0, 0.0])
    pts = [(bar_m, com)] + [(ld.mass, (ld.x, ld.y)) for ld in loads if isinstance(ld, R.Weight)]
    for m, (a, b) in pts:
        X = c * a - s * b
        tau += -m * g * X
        F = F + np.array([0.0, -m * g])
    for ld in loads:
        if isinstance(ld, R.Pull):
            X, Y = c * ld.x - s * ld.y, s * ld.x + c * ld.y
            d = math.radians(ld.direction)
            f = ld.force * np.array([math.sin(d), math.cos(d)])
            tau += X * f[1] - Y * f[0]
            F = F + f
    return tau, -F


def part_B():
    say("B. lever band: own torque and reaction, bisection on |tau| <= tau_0 + rho_s |R| (random set-ups)")
    rng = np.random.default_rng(11)
    worst, n, nnone = 0.0, 0, 0
    for case in range(300):
        bar_m = rng.uniform(0.0, 0.2)
        com = (rng.uniform(-0.05, 0.05), rng.uniform(-0.02, 0.02))
        piv = R.Pivot(rng.uniform(0.0, 0.003), R.Friction(rng.uniform(0, 0.6)), threshold=rng.uniform(0, 3e-3),
                      contact=rng.choice(["line", "worn"]))
        loads = [R.Weight(rng.uniform(-0.3, -0.05), rng.uniform(0.02, 0.3), rng.uniform(-0.02, 0.02)),
                 R.Weight(rng.uniform(0.05, 0.3), rng.uniform(0.02, 0.3), rng.uniform(-0.02, 0.02))]
        what = "x"
        if case % 2:
            loads[1] = R.Pull(rng.uniform(0.05, 0.3), rng.uniform(0.1, 3.0), rng.uniform(-60, 60),
                              rng.uniform(-0.02, 0.02))
            what = "force" if case % 4 == 1 else "x"
        theta = rng.uniform(-0.4, 0.4)
        lev = R.Lever(R.Bar(bar_m, 0.6, com), piv, loads, g=G)
        try:
            b = lev.band(1, what, theta)
        except Exception as e:  # noqa: BLE001
            say("   engine raised", type(e).__name__, e); continue
        if b["balance"] is None:
            nnone += 1; continue

        def holds(p):
            from dataclasses import replace
            ld = replace(loads[1], **{what: p})
            tau, Rv = own_torque_reaction(bar_m, com, [loads[0], ld], theta, G)
            return abs(tau) - piv.limit(float(np.hypot(*Rv)), False)
        ps = b["balance"]
        for key, sgn in (("lo", -1), ("hi", +1)):
            if b[key] is None:
                continue
            if what == "force" and key == "lo" and b[key] == 0.0:
                # clipped: check it holds at 0
                if holds(0.0) > 1e-12:
                    say("   lo clipped at 0 but does not hold"); worst = max(worst, 1)
                continue
            # bracket around the engine's root, then bisection on our own function
            span = abs(b[key] - ps) * 1e-3 + 1e-12
            a_, c_ = b[key] - span, b[key] + span
            fa, fc = holds(a_), holds(c_)
            if fa * fc > 0:
                say(f"   case {case} {what} {key}: own function has no sign change near the engine's root "
                    f"({fa:.3e}, {fc:.3e})"); worst = max(worst, 1.0); continue
            root = optimize.bisect(holds, a_, c_, xtol=1e-15, maxiter=200)
            rel = abs(root - b[key]) / max(abs(b[key] - ps), 1e-12)
            worst = max(worst, rel); n += 1
    say(f"   {n} band edges compared ({nnone} cases with no balance), worst |engine - own| / half-band {worst:.1e}")


# ------------------------------------------------------------------------------------------------------------------
def own_release(lev, th0, t_end):
    """Own ODE: alpha from Brent on I a - tau + s (tau0 + rho |R(a)|) = 0, R(a) = sum m (a perp(r) - w^2 r) - F."""
    bar = lev.bar
    pts = [(bar.mass, np.array(bar.com, float))] + [(w.mass, np.array([w.x, w.y])) for w in lev.loads
                                                     if isinstance(w, R.Weight)]
    I = bar.i_c + sum(m * float(p @ p) for m, p in pts)
    rho, tau0 = lev.pivot.rho(True), lev.pivot.threshold
    Fext = np.array([0.0, -G * sum(m for m, _ in pts)])

    def rot(th, p):
        return np.array([math.cos(th) * p[0] - math.sin(th) * p[1], math.sin(th) * p[0] + math.cos(th) * p[1]])

    def tau(th):
        return sum(-m * G * rot(th, p)[0] for m, p in pts)

    def acc(th, om, s):
        def g_(a):
            Rv = sum(m * (a * np.array([-rot(th, p)[1], rot(th, p)[0]]) - om * om * rot(th, p)) for m, p in pts) - Fext
            return I * a - tau(th) + s * (tau0 + rho * float(np.hypot(*Rv)))
        lo, hi = -1e4, 1e4
        return optimize.brentq(g_, lo, hi, xtol=1e-14, rtol=1e-15)

    def static_ok(th):
        Rv = -Fext
        return abs(tau(th)) <= lev.pivot.limit(float(np.hypot(*Rv)), False)

    t, th, om, events = 0.0, th0, 0.0, []
    while t < t_end:
        if om == 0.0:
            if static_ok(th):
                events.append(("rest", t, th)); break
            s = 1.0 if tau(th) > 0 else -1.0
        else:
            s = 1.0 if om > 0 else -1.0

        def ev(_t, y, s=s):
            return y[1]
        ev.terminal, ev.direction = True, -s
        sol = integrate.solve_ivp(lambda _t, y, s=s: [y[1], acc(y[0], y[1], s)], (t, t_end), [th, om],
                                  method="LSODA", rtol=1e-12, atol=1e-14, events=ev)
        t, th, om = sol.t[-1], sol.y[0, -1], 0.0
        if sol.status != 1:
            break
        events.append(("turn", t, th))
    return events


def part_C():
    say("C. lever release: own ODE (alpha by Brent, LSODA) against Lever.release (DOP853, fixed point)")
    cases = [("stable, com 2 cm below, pin 2 mm mu 0.3 line", R.Bar(0.2, 0.6, (0.0, -0.02)),
              R.Pivot(0.002, R.Friction(0.35, 0.3)), [R.Weight(-0.2, 0.1), R.Weight(0.15, 0.1)], 0.6),
             ("stable, worn pin + threshold, hung weights below", R.Bar(0.1, 0.6, (0.0, -0.005)),
              R.Pivot(0.003, R.Friction(0.3, 0.25), threshold=2e-4, contact="worn"),
              [R.Weight(-0.2, 0.05, -0.03), R.Weight(0.2, 0.05, -0.03)], 0.5)]
    for name, bar, piv, loads, th0 in cases:
        lev = R.Lever(bar, piv, loads, g=G)
        run = lev.release(th0, 30.0)
        own = own_release(lev, th0, 30.0)
        k = min(len(own), len(run.events))
        dt = max(abs(a[1] - b[1]) for a, b in zip(own[:k], run.events[:k]))
        dth = max(abs(a[2] - b[2]) for a, b in zip(own[:k], run.events[:k]))
        same = [a[0] for a in own] == [b[0] for b in run.events]
        say(f"   {name}: events engine {len(run.events)}, own {len(own)}, kinds equal {same}; max |dt| {dt:.1e} s, "
            f"max |dtheta| {dth:.1e} rad; rest at {run.rest} (own {own[-1][2] if own[-1][0] == 'rest' else None}); "
            f"ledger at the end {run.ledger(run.events[-1][1])['balance']:.1e} J")


# ------------------------------------------------------------------------------------------------------------------
def own_tension_out(sh, t_in, e_in, e_out, sense, moving, a_rope=0.0, a_axle=(0.0, 0.0), g=G):
    Rr, rho, tau0, I = sh.radius, sh.pivot.rho(moving), sh.pivot.threshold, sh.I
    B = sh.mass * np.asarray(a_axle) - t_in * np.asarray(e_in) + np.array([0.0, sh.mass * g])
    e = np.asarray(e_out, float)
    c = sense * tau0 + t_in * Rr + I * a_rope / Rr
    if rho == 0:
        return c / Rr
    qa, qb, qc = Rr * Rr - rho * rho, -2 * (Rr * c - rho * rho * float(B @ e)), c * c - rho * rho * float(B @ B)
    disc = qb * qb - 4 * qa * qc
    roots = [(-qb + sg * math.sqrt(max(disc, 0.0))) / (2 * qa) for sg in (1, -1)]
    ok = [T for T in roots if sense * (T * Rr - c) >= -1e-12 * abs(c)]
    return min(ok, key=lambda T: abs(T * Rr - c))   # (both roots valid only if equal)


def part_D():
    say("D. Sheave.tension_out against the moment balance solved as a quadratic in T_out (random geometries)")
    rng = np.random.default_rng(5)
    worst = 0.0
    for _ in range(2000):
        piv = R.Pivot(rng.uniform(0, 0.004), R.Friction(rng.uniform(0, 0.6)), threshold=rng.uniform(0, 5e-3),
                      contact=rng.choice(["line", "worn"]))
        sh = R.Sheave(rng.uniform(0.02, 0.06), rng.uniform(0, 0.2), piv)
        a1, a2 = rng.uniform(0, 2 * math.pi, 2)
        e_in, e_out = (math.cos(a1), math.sin(a1)), (math.cos(a2), math.sin(a2))
        t_in = rng.uniform(0.0, 5.0)
        sense, moving = int(rng.choice([1, -1])), bool(rng.integers(2))
        ar, aa = rng.uniform(-3, 3), rng.uniform(-3, 3, 2)
        T_e = sh.tension_out(t_in, e_in, e_out, sense=sense, moving=moving, rope_accel=ar, axle_accel=aa, g=G)
        T_o = own_tension_out(sh, t_in, e_in, e_out, sense, moving, ar, aa)
        worst = max(worst, abs(T_e - T_o) / max(1.0, abs(T_o)))
    say(f"   2000 random sheaves (both senses, mu_s/mu_k, any rope directions, accelerations): worst |dT| "
        f"{worst:.1e} N (relative to max(1 N, T))")


# ------------------------------------------------------------------------------------------------------------------
def own_tackle(moving, fixed, load, block_mass, pull_angle, sense, mov):
    """All tensions at once: one equation per sheave (as a moment balance with |A|) and the block's equilibrium,
    solved by fsolve from the ideal tensions."""
    order = []
    for i in range(max(len(moving), len(fixed))):
        if i < len(moving):
            order.append(("m", moving[i]))
        if i < len(fixed):
            order.append(("f", fixed[i]))
    K = len(order)
    W = load * G

    def dirs(j, kind):
        if kind == "m":
            return (0, 1), (0, 1)
        last = j == K - 1
        a = math.radians(pull_angle)
        return (0, -1), ((math.sin(a), -math.cos(a)) if last else (0, -1))

    def eqs(T):
        out = []
        for j, (kind, sh) in enumerate(order):
            e_in, e_out = dirs(j, kind)
            A = -T[j] * np.array(e_in) - T[j + 1] * np.array(e_out) + np.array([0, sh.mass * G])
            out.append((T[j + 1] - T[j]) * sh.radius - sense * sh.pivot.limit(float(np.hypot(*A)), mov))
        if moving:
            Wt = W + block_mass * G + sum(s.mass for s in moving) * G
            out.append(sum(T[:2 * len(moving)]) - Wt)
        else:
            out.append(T[0] - W)
        return out
    n = 1 if not moving else 2 * len(moving)
    guess = np.full(K + 1, (W + sum(s.mass for s in moving) * G + block_mass * G) / n)
    sol, info, ier, msg = optimize.fsolve(eqs, guess, full_output=True, xtol=1e-14)
    return sol, max(abs(np.array(eqs(sol))))


def part_E():
    say("E. tackles: Tackle.pull against one simultaneous solve of every sheave and the block (fsolve)")
    rng = np.random.default_rng(7)
    worst = 0.0
    lines = []
    for nm, nf in ((0, 1), (1, 0), (1, 1), (2, 1), (2, 2), (3, 3)):
        for _ in range(40):
            def sheave():
                return R.Sheave(rng.choice([0.025, 0.05]), rng.uniform(0, 0.1),
                                R.Pivot(rng.uniform(0, 0.003), R.Friction(rng.uniform(0, 0.5)),
                                        threshold=rng.uniform(0, 2e-3), contact=rng.choice(["line", "worn"])))
            mv, fx = [sheave() for _ in range(nm)], [sheave() for _ in range(nf)]
            ang = float(rng.uniform(0, 120)) if nf == nm or nm == 0 else 0.0
            bm = float(rng.uniform(0, 0.05)) if nm else 0.0
            load = float(rng.uniform(0.05, 0.5))
            tk = R.Tackle(mv, fx, block_mass=bm, pull_angle=ang, g=G)
            for sense, mov in ((1, True), (1, False), (-1, True), (-1, False)):
                try:
                    p = tk.pull(load, sense=sense, moving=mov)
                except ValueError:
                    continue
                T, res = own_tackle(mv, fx, load, bm, ang, sense, mov)
                if res > 1e-9:
                    continue
                worst = max(worst, abs(T[-1] - p["F"]) / p["F"])
        lines.append(f"{nm}+{nf}")
    say(f"   {', '.join(lines)}; 40 random tackles each, 4 cases each (lift/lower, mu_k/mu_s): worst |dF|/F "
        f"{worst:.1e}")
    # the movable pulley's axle: what share of the pull it costs, by hand, for the design's 5 % discussion
    for mp in (0.02, 0.05):
        for mu, contact in ((0.2, "line"), (0.4, "worn")):
            sh = R.Sheave(0.025, mp, R.Pivot(0.002, R.Friction(mu), contact=contact))
            rho = sh.pivot.rho(True)
            WL = 0.1 * 9.81
            # T0 + T1 = WL + mp g ; T1 - T0 = rho WL / R (the pin carries the load only)
            T1 = 0.5 * (WL + mp * 9.81 + rho * WL / 0.025)
            T1e = R.Tackle(moving=[sh], g=9.81).pull(0.1)["F"]
            say(f"   movable {1000*mp:.0f} g, 100 g load, pin r 2 mm mu {mu} {contact}: own T1 {T1:.6f} N, engine "
                f"{T1e:.6f} N; cost of the axle {100*(T1/(0.5*(WL+mp*9.81))-1):.2f} %")


# ------------------------------------------------------------------------------------------------------------------
def part_F():
    say("F. Atwood: fsolve of m_h g - T_h = m_h a, T_l - m_l g = m_l a, (T_h - T_l) R - tau_f(|A|) = I a / R")
    rng = np.random.default_rng(3)
    worst, nstart = 0.0, 0
    for _ in range(300):
        sh = R.Sheave(rng.uniform(0.02, 0.06), rng.uniform(0, 0.2),
                      R.Pivot(rng.uniform(0, 0.003), R.Friction(rng.uniform(0.1, 0.5), None), threshold=rng.uniform(0, 3e-3),
                              contact=rng.choice(["line", "worn"])))
        m1, m2 = rng.uniform(0.02, 0.5, 2)
        at = R.Atwood(m1, m2, sh, g=G)
        mo = at.motion()
        mh, ml = max(m1, m2), min(m1, m2)
        # does it start? static: T_h = mh g, T_l = ml g at rest
        A0 = (mh + ml) * G + sh.mass * G
        starts = (mh - ml) * G * sh.radius > sh.pivot.limit(A0, False)
        if starts != mo["starts"]:
            say(f"   start disagreement m1 {m1:.4f} m2 {m2:.4f}")
        if not starts:
            continue
        nstart += 1

        def eqs(z):
            a, Th, Tl = z
            return [mh * G - Th - mh * a, Tl - ml * G - ml * a,
                    (Th - Tl) * sh.radius - sh.pivot.limit(Th + Tl + sh.mass * G, True) - sh.I * a / sh.radius]
        a, Th, Tl = optimize.fsolve(eqs, [(mh - ml) * G / (mh + ml), mh * G, ml * G], xtol=1e-15)
        worst = max(worst, abs(a - mo["a"]) / max(abs(a), 1e-12), abs(Th - mo["T_heavy"]) / Th)
    say(f"   300 random machines ({nstart} start): worst relative |d a|, |d T| {worst:.1e}; the start condition "
        f"(mh - ml) g R > tau_0 + rho_s (mh + ml + m_p) g agrees in every case unless printed above")


# ------------------------------------------------------------------------------------------------------------------
def part_G():
    say("G. incline steady pulls: 2 x 2 linear force balance (F, N) against Incline.steady_pull")
    worst = 0.0
    nones = bad_none = 0
    for ang in (5, 10, 20, 30, 45, 60):
        for beta in (0, 10, 25, 40):
            for ms, mk in ((0.4, 0.3), (0.29, 0.22), (0.6, 0.6)):
                inc = R.Incline(ang, G)
                blk = R.Block(0.11, R.Friction(ms, mk))
                try:
                    p = inc.steady_pull(blk, beta)
                except ValueError:
                    continue
                a, b = math.radians(ang), math.radians(beta)
                W = 0.11 * G
                for key, mu, f_dir in (("start", ms, -1), ("drag", mk, -1), ("hold", ms, +1), ("lower", mk, +1)):
                    # unknowns F, N: along: F cos b - W sin a + f_dir mu N = 0; normal: N + F sin b - W cos a = 0
                    M = np.array([[math.cos(b), f_dir * mu], [math.sin(b), 1.0]])
                    F, N = np.linalg.solve(M, [W * math.sin(a), W * math.cos(a)])
                    ref = max(F, 0.0)
                    if math.cos(b) + f_dir * mu * math.sin(b) <= 0 and F < 0:
                        ref = float("nan")   # no pull at this angle holds it
                    if p[key] is None:           # processing (N-6): None where the pull lifts the block or none holds
                        nones += 1
                        bad_none += not (math.isnan(ref) or (ref > 0 and N < 0))
                        continue
                    if not math.isnan(ref):
                        worst = max(worst, abs(ref - p[key]) / W)
    say(f"   72 cases x 4 pulls: worst |dF|/W {worst:.1e}; None returned {nones} times, of which not justified by "
        f"N < 0 or cos b - mu sin b <= 0: {bad_none}")
    # the hold at a steep pull angle (cos b - mu sin b < 0) would come out as 0 («stays by itself»), but such an
    # angle needs tan a > mu_s and b > 90 - atan mu_s, so a + b > 90 deg and the start's pull lifts the block: the
    # call is refused as a whole (checked here on a grid)
    reached = 0
    for ang in np.arange(1.0, 89.0, 1.0):
        for beta in np.arange(1.0, 89.0, 1.0):
            for mu in (0.2, 0.4, 0.6):
                if math.tan(math.radians(ang)) > mu and math.cos(math.radians(beta)) - mu * math.sin(math.radians(beta)) < 0:
                    h = R.Incline(float(ang), G).steady_pull(R.Block(0.1, R.Friction(mu)), float(beta))["hold"]
                    reached += h is not None
    say(f"   a hold at cos b - mu sin b < 0 that the call returns as a number (processing: None): {reached} of the "
        f"grid 88 x 88 x 3")


# ------------------------------------------------------------------------------------------------------------------
class OwnSlide:
    """Piecewise-analytic stick / slip / slack simulator (second method to rigid.Slide)."""

    def __init__(self, k, V, u0, M, Wt, Fs, Fk, t_end):
        self.k, self.V, self.u0, self.M, self.Wt, self.Fs, self.Fk, self.t_end = k, V, u0, M, Wt, Fs, Fk, t_end
        self.w = math.sqrt(k / M)
        self.segs, self.events = [], []
        self.run()

    def u(self, t, x):
        return self.u0 + self.V * t - x

    def slip_taut(self, t0, x0, v0, s):
        """x(t) for a taut slip: xi = x - u0 - V t + (Wt + s Fk)/k, xi'' = -w^2 xi."""
        k, V, w = self.k, self.V, self.w
        c = (self.Wt + s * self.Fk) / k
        xi0 = x0 - self.u0 - V * t0 + c
        dxi0 = v0 - V

        def X(t):
            tt = t - t0
            xi = xi0 * math.cos(w * tt) + dxi0 / w * math.sin(w * tt)
            return xi + self.u0 + V * t - c

        def Vv(t):
            tt = t - t0
            return -xi0 * w * math.sin(w * tt) + dxi0 * math.cos(w * tt) + V
        return X, Vv

    def slip_slack(self, t0, x0, v0, s):
        a = (-self.Wt - s * self.Fk) / self.M
        return (lambda t: x0 + v0 * (t - t0) + 0.5 * a * (t - t0) ** 2), (lambda t: v0 + a * (t - t0))

    def first_root(self, f, t0, t1, n=4000, skip_start=True):
        ts = np.linspace(t0, t1, n + 1)
        fs = np.array([f(t) for t in ts])
        for i in range(n):
            if i == 0 and skip_start and abs(fs[0]) < 1e-13:
                continue
            if fs[i] == 0.0 and i > 0:
                return ts[i]
            if fs[i] * fs[i + 1] < 0:
                return optimize.brentq(f, ts[i], ts[i + 1], xtol=1e-16, rtol=1e-15)
        return None

    def run(self):
        t, x, v, state, s = 0.0, 0.0, 0.0, "rest", 0
        for _ in range(100000):
            if t >= self.t_end - 1e-15:
                break
            if state == "rest":
                F = self.k * max(self.u(t, x), 0.0) - self.Wt
                if F > self.Fs or F < -self.Fs:
                    s = 1 if F > 0 else -1; state = "slip"; self.events.append(("slip", t)); continue
                # sticks until k u - Wt = Fs (u rises at V)
                t1 = t + ((self.Wt + self.Fs) / self.k - self.u(t, x)) / self.V
                t1 = min(max(t1, t), self.t_end)
                xx = x
                self.segs.append((t, t1, (lambda tt, xx=xx: xx), (lambda tt: 0.0)))
                t = t1
                if t < self.t_end:
                    s, state = 1, "slip"; self.events.append(("slip", t))
                continue
            taut = self.u(t, x) > 1e-13 or (abs(self.u(t, x)) <= 1e-13 and self.V - v > 0)
            X, Vv = (self.slip_taut if taut else self.slip_slack)(t, x, v, s)
            period = 2 * math.pi / self.w
            horizon = min(self.t_end, t + period)
            tv = self.first_root(lambda tt: Vv(tt), t, horizon)
            tu = self.first_root(lambda tt: self.u(tt, X(tt)), t, horizon)
            cands = [(tv, "v"), (tu, "u")]
            cands = [c for c in cands if c[0] is not None]
            if not cands:
                self.segs.append((t, horizon, X, Vv)); x, v, t = X(horizon), Vv(horizon), horizon; continue
            te, kind = min(cands)
            self.segs.append((t, te, X, Vv))
            x, v, t = X(te), Vv(te), te
            if kind == "v":
                v = 0.0
                F = self.k * max(self.u(t, x), 0.0) - self.Wt
                if -self.Fs <= F <= self.Fs:
                    state = "rest"; self.events.append(("stick", t))
                else:
                    s = 1 if F > 0 else -1; self.events.append(("turn", t))

    def x_at(self, t):
        for a, b, X, _ in self.segs:
            if t <= b:
                return X(t)
        return self.segs[-1][2](self.segs[-1][1])


def part_H():
    say("H. spring drag: Incline.drag (event-driven DOP853) against an own piecewise-analytic simulator")
    cases = [("0 deg, 110 g wood 0.40/0.30, k 40, m_mov 6.67 g", 0.0, 0.110, 0.40, 0.30, 40.0, 0.05, 0.006 + 0.002 / 3, 3.0),
             ("20 deg, 250 g, k 50, m_mov 10.7 g", 20.0, 0.250, 0.40, 0.30, 50.0, 0.05, 0.010 + 0.002 / 3, 3.0),
             ("0 deg, slack thread, mu 0.6/0.2, k 50", 0.0, 0.10, 0.60, 0.20, 50.0, 0.05, 0.0, 2.0),
             ("45 deg, fast hand 0.5 m/s, mu 0.4/0.1, k 40: slack and sliding back", 45.0, 0.11, 0.40, 0.10, 40.0, 0.5,
              0.0, 2.0),
             ("30 deg wood (slides by itself), held by the spring at the start", 30.0, 0.11, 0.40, 0.30, 40.0, 0.05,
              0.0067, 3.0)]
    for name, ang, m, ms, mk, k, V, mm, tend in cases:
        inc = R.Incline(ang, G)
        sl = inc.drag(R.Block(m, R.Friction(ms, mk)), k, V, tend, moving_mass=mm)
        N = m * G * inc.cos
        own = OwnSlide(k, V, sl.u0, m + mm, (m + mm) * G * inc.sin, ms * N, mk * N, tend)
        ke = [e[0] for e in sl.events]
        ko = [e[0] for e in own.events]
        n = min(len(ke), len(ko))
        dt = max((abs(a[1] - b[1]) for a, b in zip(sl.events[:n], own.events[:n])), default=0.0)
        ts = np.linspace(0, tend, 3001)
        dx = max(abs(sl.at(t)[0] - own.x_at(t)) for t in ts)
        say(f"   {name}: events engine {len(ke)} own {len(ko)}, kinds equal on the common {n}: {ke[:n] == ko[:n]}; "
            f"turns {ke.count('turn')}; max |dt_event| {dt:.1e} s; max |dx| on 3001 times {dx:.1e} m; ledger "
            f"{sl.ledger(tend)['balance']:.1e} J of {sl.ledger(tend)['hand']:.3g} J")
    # a random search for runs with a «turn» (the block stops and slides back), each compared with the own simulator
    rng = np.random.default_rng(1)
    found, worst = 0, 0.0
    for _ in range(400):
        ang, V, mk, k, m = rng.uniform(25, 60), rng.uniform(0.05, 1.0), rng.uniform(0.02, 0.3), rng.uniform(10, 100), \
            rng.uniform(0.05, 0.3)
        inc = R.Incline(float(ang), G)
        sl = inc.drag(R.Block(m, R.Friction(0.4, mk)), k, V, 2.0)
        if not any(e[0] == "turn" for e in sl.events):
            continue
        found += 1
        N = m * G * inc.cos
        own = OwnSlide(k, V, sl.u0, m, m * G * inc.sin, 0.4 * N, mk * N, 2.0)
        if [e[0] for e in sl.events] != [e[0] for e in own.events]:
            say(f"   turn case {ang:.1f} deg V {V:.2f}: event kinds differ"); continue
        worst = max(worst, max(abs(a[1] - b[1]) for a, b in zip(sl.events, own.events)))
        if found >= 12:
            break
    say(f"   runs with a turn (slides back after a slack slip): {found} found, event kinds equal, worst |dt| {worst:.1e} s")
    # a constructed turn: a large initial extension launches the block up a 40 deg plane, the thread goes slack, it
    # stops and slides back (W_t > F_s), the thread tightens again
    inc = R.Incline(40.0, G)
    m, k, V, u0 = 0.1, 20.0, 0.01, 0.2
    sl = inc.drag(R.Block(m, R.Friction(0.4, 0.3)), k, V, 3.0, extension0=u0)
    N = m * G * inc.cos
    own = OwnSlide(k, V, u0, m, m * G * inc.sin, 0.4 * N, 0.3 * N, 3.0)
    ke, ko = [e[0] for e in sl.events], [e[0] for e in own.events]
    n = min(len(ke), len(ko))
    dt = max(abs(a[1] - b[1]) for a, b in zip(sl.events[:n], own.events[:n]))
    dx = max(abs(sl.at(t)[0] - own.x_at(t)) for t in np.linspace(0, 3.0, 3001))
    say(f"   constructed turn (40 deg, extension0 0.2 m, k 20, V 1 cm/s): engine {ke[:8]}, own {ko[:8]}; equal "
        f"{ke[:n] == ko[:n]}; max |dt| {dt:.1e} s, max |dx| {dx:.1e} m; ledger {sl.ledger(3.0)['balance']:.1e} J")
    # the default start's round-off on steep planes: scripts/start_roundoff.py


# ------------------------------------------------------------------------------------------------------------------
def chain_indication(k, m_h, m_s, F, psi_deg, N=400, g=G):
    """A spring of N elements of stiffness N k with m_s/N lumped at each element's middle (midpoint rule: exact for a
    linear tension profile); the hook's mass m_h and a force F along the axis at the end. Returns the end's extension
    (m)."""
    c = math.cos(math.radians(psi_deg))
    ext = 0.0
    for j in range(N):           # element j counted from the hook end; tension at its middle
        T = F + m_h * g * c + (j + 0.5) * m_s / N * g * c
        ext += T / (N * k)
    return ext


def part_I():
    say("I. dynamometer reading: a chain of masses in static equilibrium against Dynamometer.indicated")
    worst = 0.0
    for key in ("school_4n", "school_1n", "ld_314141", "ld_314161"):
        for z in (0.0, 90.0):
            d = IM.Dynamometer(key, zero_tilt=z, g=G)
            for psi in (0.0, 30.0, 60.0, 90.0, 135.0, 180.0):
                for F in (0.0, 0.3, 0.9):
                    ref = d.k * (chain_indication(d.k, d.moving_mass, d.spring_mass, F, psi)
                                 - chain_indication(d.k, d.moving_mass, d.spring_mass, 0.0, z))
                    worst = max(worst, abs(ref - d.indicated(F, psi)))
    say(f"   4 dynamometers x 2 zero angles x 6 holding angles x 3 forces: worst |d reading| {worst:.1e} N")
    # the drag's weight along a plane: the static reading by the chain vs the engine's (m_h + m_s/3) model
    say("   the drag's static reading on a plane (block held, thread tension T): chain (m_h + m_s/2) vs engine "
        "(m_h + m_s/3), in divisions")
    for key in ("school_4n", "ld_314141", "ld_314161"):
        a_ = IM.ASSUMED[key]
        for msi in (0, 2):
            d = IM.Dynamometer(key, spring_mass=a_["spring_mass"][msi], g=G)
            for ang in (10.0, 20.0, 30.0, 45.0):
                diff = d.spring_mass / 6.0 * G * math.sin(math.radians(ang))
                L.append(f"      {key} m_s {1000*d.spring_mass:.1f} g, {ang:.0f} deg: {diff*1000:.3f} mN = "
                         f"{diff/d.division:.3f} division")
                print(L[-1])
    # numerically, through the engine's Slide: hold the block (huge mu_s) and compare the reading with the chain
    d = IM.Dynamometer("ld_314141", zero_tilt=0.0, g=G)
    inc = R.Incline(45.0, G)
    blk = R.Block(0.05, R.Friction(5.0, 4.9))
    sl = d.drag(inc, blk, 0.0, 0.1, extension0=0.05)
    T_thread = d.k * 0.05 - sl.m_weight * G * inc.sin
    chain = d.k * (chain_indication(d.k, d.moving_mass, d.spring_mass, T_thread, 45.0)
                   - chain_indication(d.k, d.moving_mass, d.spring_mass, 0.0, 0.0))
    say(f"   LD 314 141 along a 45 deg board, block held, thread {T_thread:.5f} N: engine trace {d.trace(sl, [0.05])[0]:.5f}"
        f" N, chain {chain:.5f} N: {(d.trace(sl, [0.05])[0]-chain)/d.division:+.3f} division")


# ------------------------------------------------------------------------------------------------------------------
def part_J():
    say("J. the design's §4.3 numbers by hand (g 9.81)")
    g = 9.81
    for mp, load in ((0.05, 0.1), (0.02, 0.5)):
        F = (mp + load) * g / 2
        say(f"   movable {1000*mp:.0f} g + {1000*load:.0f} g: F {F:.5f} N, eta {100*load/(mp+load):.2f} %")
    say(f"   «5 % axle loss»: 0.73575/0.95 = {0.73575/0.95:.4f} N, eta {66.667*0.95:.2f} %")
    for mu, a in ((0.25, 10), (0.25, 45), (0.35, 10), (0.35, 45)):
        r = math.radians(a)
        say(f"   incline mu {mu} {a} deg: eta {100*math.sin(r)/(math.sin(r)+mu*math.cos(r)):.2f} %")
    for W1, W2 in ((1.0, 1.0), (2.0, 1.0)):
        Wtot = W1 + W2 + 0.5
        rho = 0.002 * 0.2 / math.sqrt(1.04)
        say(f"   lever {W1}+{W2} N (+0.5 N bar), pin 2 mm mu 0.2: mu r N / W2 = {1000*0.2*0.002*Wtot/W2:.3f} mm, "
            f"friction circle {1000*rho*Wtot/W2:.3f} mm, run-in {1000*4/math.pi*rho*Wtot/W2:.3f} mm, uniform "
            f"(fitted) {1000*math.pi/2*rho*Wtot/W2:.3f} mm")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=None)
    ap.add_argument("--parts", default="ABCDEFGHIJ")
    a = ap.parse_args()
    for p in a.parts:
        globals()["part_" + p]()
        say("")
    if a.out:
        with open(a.out, "w") as f:
            f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
