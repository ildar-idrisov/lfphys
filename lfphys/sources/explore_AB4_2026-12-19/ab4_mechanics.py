# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""AB4 design (2026-12-19), school mechanics S04, S08, S11, S12: the numbers of the proposed benches.

(P) S12 the pendulum: the exact period against the amplitude, 2K(m)/pi with m = sin^2(theta0/2) (the engine's
    core.elliptic) against a DOP853 integration of theta'' = -(g/l) sin theta and the textbook series; a real bob on a
    thread (a sphere: the physical pendulum's I, the air's buoyancy and added mass C_A = 1/2), g from the WGS 84 normal
    gravity (core.mechanics.earth_frame) at two latitudes; the air's damping of the bob by Morrison's sphere curve
    (theories.models.drag_quadratic.cd_standard, the engine's, at the instantaneous Reynolds number) and, as an
    *estimate*, of the thread by a stated cylinder correlation (not in the engine); the wrong ways of the g lab
    (the length to the top of the bob, one swing timed, a large amplitude, an off-by-one count).
(S) S12 the spring: the exact frequency of a uniform spring with an end mass, x tan x = m_s/m, against the m_s/3 rule
    and against a chain of point masses (second method); the static k of a close-wound spring with an initial
    tension F0 (*estimate*: F0 a typical value) against the dynamic k.
(F) S12 forced oscillations with a damping vane in air (quadratic drag): the resonance curve by harmonic balance
    (b_eq = 8 c w A / (3 pi)) against a time integration to the steady state; the peak amplitude and the width
    against the drive's amplitude (the curve's shape depends on the drive: computed).
(C) S04 the conical pendulum (the ФРП lab «движение тела по окружности»): T = 2 pi sqrt(h/g) against the spherical
    pendulum with air drag integrated over 20 revolutions (the radius shrinking, the mean period); the wrong ways
    (h to the paper, r to the circle's line).
(L) S08 simple machines: a movable pulley with its own mass and axle friction, the incline's efficiency
    sin a / (sin a + mu cos a), the lever's pivot friction band (closed forms; the parameters typical values,
    *estimate*).
(K) S11 satellites: v1 at the Earth's equatorial radius and from a mountain; Kepler's third law for the Moon with
    GM_E alone and with GM_E + GM_M against NASA's fact sheet's 27.3217 d; Newton's cannon from a 8.848 km
    mountain: the landing angle of a horizontal launch by the exact conic against theories.approx.newton's
    DOP853 integration; the air's drag on a cannonball at 7.9 km/s (*estimate*, a hypersonic C_d).

Run (Docker, the repository read-only at /lf, this folder writable at /out):
  docker run --rm --name lf-ab4-d-mech --cpus 4 --cpuset-cpus 0-3 --memory 6g -e LFPHYS_NO_GPU=1 \
    -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys --user "$(id -u):$(id -g)" -e HOME=/tmp \
    -e PYTHONDONTWRITEBYTECODE=1 -v "$PWD:/lf:ro" -v "$PWD/lfphys/sources/explore_AB4_2026-12-19:/out" lfphys-viz \
    python3 /out/ab4_mechanics.py --out /out/ab4_mechanics.txt
"""
import argparse
import math
import sys

import numpy as np
from scipy import integrate, optimize

from lfphys.core import elliptic
from lfphys.core.constants import GM_EARTH
from lfphys.core.mechanics import drag as mdrag
from lfphys.core.mechanics.earth_frame import normal_gravity
from lfphys.theories.approx import newton
from lfphys.theories.models.drag_quadratic import cd_standard

OUT = []


def say(*a):
    s = " ".join(str(x) for x in a)
    OUT.append(s)
    print(s, flush=True)


def period_numeric(theta0, w0=1.0):
    """The period of theta'' = -w0^2 sin theta from rest at theta0, by DOP853 (the quarter period to the first zero)."""
    def rhs(t, y):
        return [y[1], -w0 * w0 * math.sin(y[0])]

    def zero(t, y):
        return y[0]
    zero.terminal = True
    zero.direction = -1
    sol = integrate.solve_ivp(rhs, (0, 100), [theta0, 0.0], method="DOP853", rtol=1e-13, atol=1e-15, events=zero)
    return 4 * sol.t_events[0][0]


def part_P():
    say("=" * 100)
    say("(P) S12: the pendulum")
    say("-- the period against the amplitude: T/T0 = 2K(m)/pi, m = sin^2(theta0/2) (core.elliptic.ellipk) | DOP853 | "
        "series 1 + th^2/16 + 11 th^4/3072")
    for deg in (5, 10, 15, 20, 30, 45, 60, 90, 120, 170):
        th = math.radians(deg)
        m = math.sin(th / 2) ** 2
        ex = 2 * float(elliptic.ellipk(m)) / math.pi
        num = period_numeric(th) / (2 * math.pi)
        ser = 1 + th ** 2 / 16 + 11 * th ** 4 / 3072
        say(f"   {deg:5.0f} deg: exact {ex:.10f}  DOP853 {num:.10f}  |diff| {abs(ex - num):.1e}  series {ser:.8f}  "
            f"(T/T0 - 1 = {100 * (ex - 1):.4f} %)")
    # a real bob
    rho_air = mdrag.air(20.0)["rho"]
    nu_air = mdrag.air(20.0)["nu"]
    say(f"-- air at 20 C (core.mechanics.drag.air): rho {rho_air:.4f} kg/m3, nu {nu_air:.4e} m2/s")
    for place, lat in (("Moscow 55.75 N", 55.75), ("Nicosia 35.17 N", 35.17), ("equator", 0.0), ("pole", 90.0)):
        say(f"   WGS 84 normal gravity at {place}: g = {normal_gravity(lat):.5f} m/s2")
    g = normal_gravity(55.75)
    l = 1.000          # m, pivot to the bob's centre
    d = 0.0254         # m, the bob's diameter
    r = d / 2
    V = 4 / 3 * math.pi * r ** 3
    A = math.pi * r ** 2
    say(f"-- a bob of d = {1000 * d:.1f} mm on a thread, l = {l:.3f} m to its centre, g = {g:.5f} m/s2 (55.75 N)")
    T0 = 2 * math.pi * math.sqrt(l / g)
    say(f"   T0 = 2 pi sqrt(l/g) = {T0:.6f} s")
    rows = []
    for name, rho_b in (("steel", 7850.0), ("brass", 8500.0), ("aluminium", 2700.0), ("wood (oak, estimate)", 700.0),
                        ("polypropylene (estimate)", 905.0)):
        m = rho_b * V
        f_sphere = math.sqrt(1 + 0.4 * r * r / (l * l))
        f_air = math.sqrt((m + 0.5 * rho_air * V) / (m - rho_air * V))
        rows.append((name, rho_b, m, f_sphere, f_air))
        say(f"   {name:26s} rho {rho_b:6.0f}: m {1000 * m:7.2f} g; the sphere's I: T x {f_sphere:.8f} "
            f"(+{1e6 * (f_sphere - 1):.1f} ppm); buoyancy + added mass: T x {f_air:.8f} (+{1e6 * (f_air - 1):.0f} ppm)")
    say("   [the densities are typical values (*estimate*), the step names its kit's bobs]")
    # damping: the bob by Morrison's curve, the thread by White's cylinder correlation (estimate)
    d_thr = 0.3e-3

    def cd_cyl(re):
        return 1.0 + 10.0 / np.maximum(re, 1e-12) ** (2.0 / 3.0)   # White, Fluid Mechanics, eq. for 1 < Re < 2e5

    def rhs_factory(m, with_thread, theta_amp_store=None):
        def rhs(t, y):
            th, om = y
            v = l * abs(om)
            re = max(v * d / nu_air, 1e-9)
            Fb = 0.5 * rho_air * float(cd_standard(re)) * A * v * v
            tau = Fb * l
            if with_thread:
                # thread element at s: v = s|om|, drag per length 0.5 rho Cd(Re(s)) d_thr v^2, torque arm s
                ss = np.linspace(0, l - r, 401)[1:]
                vs = ss * abs(om)
                res = vs * d_thr / nu_air
                dtau = 0.5 * rho_air * cd_cyl(res) * d_thr * vs * vs * ss
                tau += float(np.trapezoid(np.concatenate(([0.0], dtau)), np.concatenate(([0.0], ss))))
            I = m * (l * l + 0.4 * r * r) + 0.5 * rho_air * V * l * l
            return [om, (-(m - rho_air * V) * g * l * math.sin(th) - math.copysign(tau, om)) / I]
        return rhs

    say("-- air damping from 10 deg: the amplitude after n periods (DOP853, rtol 1e-10; the bob's drag by "
        "cd_standard at the instantaneous Re; the thread's by White's C_d = 1 + 10 Re^(-2/3), d = 0.3 mm, *estimate*)")
    for name, rho_b, m, *_ in rows[:4:3] + rows[2:3]:
        for thread in (False, True):
            rhs = rhs_factory(m, thread)
            th0 = math.radians(10)
            # amplitude at successive turning points
            def turn(t, y):
                return y[1]
            sol = integrate.solve_ivp(rhs, (0, 205 * T0), [th0, 0.0], method="DOP853", rtol=1e-10, atol=1e-13,
                                      events=turn, dense_output=False, max_step=T0 / 20)
            tp = sol.t_events[0]
            amps = np.abs(sol.y_events[0][:, 0])
            # every second turning point is one full period
            def amp_after(n):
                k = 2 * n
                return math.degrees(amps[k]) if k < len(amps) else float("nan")
            half = np.argmax(amps < th0 / 2) / 2 if np.any(amps < th0 / 2) else float("nan")
            vmax = l * math.sqrt(2 * g / l * (1 - math.cos(th0)))
            say(f"   {name:10s} thread {'yes' if thread else 'no ':3s}: Re_max {vmax * d / nu_air:5.0f}; amplitude after "
                f"10 periods {amp_after(10):.3f} deg, 50 {amp_after(50):.3f}, 100 {amp_after(100):.3f}; halved after "
                f"{half} periods")
    # wrong ways of the g lab, steel bob, l = 1.000 m to the centre, 10 deg
    say("-- the g lab's ways (steel bob, l = 1.000 m to the centre, g(55.75 N) as above):")
    th0 = math.radians(10)
    Ttrue = T0 * 2 * float(elliptic.ellipk(math.sin(th0 / 2) ** 2)) / math.pi * rows[0][3] * rows[0][4]
    g_of = lambda L, T: 4 * math.pi ** 2 * L / T ** 2
    say(f"   the true period at 10 deg with the real bob: {Ttrue:.6f} s; g from it with l: {g_of(l, Ttrue):.5f} "
        f"({100 * (g_of(l, Ttrue) / g - 1):+.3f} %)")
    say(f"   l measured to the top of the bob (l - r): g {g_of(l - r, Ttrue):.5f} ({100 * (g_of(l - r, Ttrue) / g - 1):+.3f} %)")
    say(f"   l measured to the bottom of the bob (l + r): g {g_of(l + r, Ttrue):.5f} "
        f"({100 * (g_of(l + r, Ttrue) / g - 1):+.3f} %)")
    for deg in (20, 30, 45):
        Tth = T0 * 2 * float(elliptic.ellipk(math.sin(math.radians(deg) / 2) ** 2)) / math.pi
        say(f"   amplitude {deg} deg: g {g_of(l, Tth):.5f} ({100 * (g_of(l, Tth) / g - 1):+.3f} %)")
    for n in (10, 20, 30):
        say(f"   n = {n} periods counted as n + 1 (counting the release as 1): g "
            f"{g_of(l, Ttrue * n / (n + 1)):.4f} ({100 * (g_of(l, Ttrue * n / (n + 1)) / g - 1):+.2f} %); "
            f"a stopwatch error of 0.2 s on n periods: +-{100 * 2 * 0.2 / (n * Ttrue):.2f} % in g")
    say(f"   one period with 0.2 s: +-{100 * 2 * 0.2 / Ttrue:.1f} % in g")


def part_S():
    say("=" * 100)
    say("(S) S12: the spring's own mass and its initial tension")
    say("-- a uniform spring (mass m_s, stiffness k) with an end mass m: omega = x sqrt(k/m_s), x tan x = m_s/m "
        "(exact) | the m_s/3 rule | a chain of N point masses (second method, N = 200 and 400, Richardson)")
    k = 10.0
    for ratio in (0.05, 0.1, 0.25, 0.5, 1.0, 2.0):
        m = 0.1
        ms = ratio * m
        x = optimize.brentq(lambda x: x * math.tan(x) - ms / m, 1e-9, math.pi / 2 - 1e-12)
        w_ex = x * math.sqrt(k / ms)
        w_rule = math.sqrt(k / (m + ms / 3))

        def chain(N):
            # N springs of stiffness N k; N - 1 inner masses ms/N, the end node ms/(2N) + m (lumped), top fixed
            mass = np.full(N, ms / N)
            mass[-1] = ms / (2 * N) + m
            K = np.zeros((N, N))
            kk = N * k
            for i in range(N):
                K[i, i] += kk
                if i + 1 < N:
                    K[i, i] += kk
                    K[i, i + 1] -= kk
                    K[i + 1, i] -= kk
            Mi = 1 / np.sqrt(mass)
            ev = np.linalg.eigvalsh(Mi[:, None] * K * Mi[None, :])
            return math.sqrt(ev[0])
        w200, w400 = chain(200), chain(400)
        w_rich = (4 * w400 - w200) / 3
        say(f"   m_s/m = {ratio:4.2f}: T_exact/T(m_s/3) - 1 = {w_rule / w_ex - 1:+.3e}; chain N=400 "
            f"{w400 / w_ex - 1:+.2e}, Richardson {w_rich / w_ex - 1:+.1e}; ignoring m_s: k off by "
            f"{100 * ((m + ms / 3) / m - 1):+.1f} % in a T-based k")
    say("-- a close-wound spring with an initial tension F0 (F = F0 + k x for F > F0; F0 = 0.20 N, k = 10 N/m: "
        "*estimate*, typical): the static k = m g / x from one load against the dynamic k")
    g = 9.81
    F0 = 0.20
    for m in (0.05, 0.1, 0.2, 0.5):
        x = (m * g - F0) / k
        say(f"   m = {1000 * m:4.0f} g: x = {100 * x:6.2f} cm, k_static = mg/x = {m * g / x:6.2f} N/m "
            f"({100 * (m * g / x / k - 1):+.1f} %); the slope of F(x) over two loads and the period give 10.00 N/m")


def part_F():
    say("=" * 100)
    say("(F) S12: forced oscillations with a quadratic damper (a vane in air)")
    m, k = 0.100, 10.0
    w0 = math.sqrt(k / m)
    rho = mdrag.air(20.0)["rho"]
    D_vane = 0.10
    cdv = 1.17   # a flat disc broadside, Hoerner: *estimate* (the step reads the source)
    c = 0.5 * rho * cdv * math.pi * D_vane ** 2 / 4
    say(f"   m {m} kg, k {k} N/m, f0 {w0 / 2 / math.pi:.4f} Hz; a disc of {100 * D_vane:.0f} cm in air, C_d {cdv} "
        f"(*estimate*): F = -c|v|v, c = {c:.3e} kg/m; the top of the spring driven by y = Y cos(wt)")
    for Y in (0.002, 0.005, 0.010):
        # harmonic balance: m A'' ... amplitude A of the mass relative to the frame: m x'' + c|x'|x' + k (x - y) = 0
        def amp_hb(w):
            # solve A^2 [ (k - m w^2)^2 + (b_eq w)^2 ] = (k Y)^2 with b_eq = 8 c w A/(3 pi)
            f = lambda A: A * A * ((k - m * w * w) ** 2 + (8 * c * w * A / (3 * math.pi) * w) ** 2) - (k * Y) ** 2
            return optimize.brentq(f, 1e-12, 10.0)
        ws = np.linspace(0.85 * w0, 1.15 * w0, 3001)
        As = np.array([amp_hb(w) for w in ws])
        ipk = int(np.argmax(As))
        half = As >= As[ipk] / math.sqrt(2)
        width = (ws[half][-1] - ws[half][0]) / (2 * math.pi)

        # time integration at the peak frequency to the steady state (second method)
        wp = ws[ipk]

        def rhs(t, s):
            x, v = s
            return [v, (-c * abs(v) * v - k * (x - Y * math.cos(wp * t))) / m]
        Tp = 2 * math.pi / wp
        sol = integrate.solve_ivp(rhs, (0, 400 * Tp), [0, 0], method="DOP853", rtol=1e-10, atol=1e-13,
                                  t_eval=np.linspace(390 * Tp, 400 * Tp, 4001))
        A_t = 0.5 * (sol.y[0].max() - sol.y[0].min())
        say(f"   Y = {1000 * Y:4.1f} mm: peak amplitude {1000 * As[ipk]:7.2f} mm at {wp / 2 / math.pi:.4f} Hz "
            f"(harmonic balance) | {1000 * A_t:7.2f} mm by DOP853 after 390-400 periods; half-power width "
            f"{1000 * width:.2f} mHz (Q_eff = f0/width = {w0 / 2 / math.pi / width:.0f}); peak/Y = {As[ipk] / Y:.1f}")
    say("   (with a linear damper the ratio peak/Y and the width would not depend on Y)")


def part_C():
    say("=" * 100)
    say("(C) S04: the conical pendulum")
    g = normal_gravity(55.75)
    L = 0.500
    d = 0.0254
    rb = d / 2
    m = 7850 * 4 / 3 * math.pi * rb ** 3
    rho = mdrag.air(20.0)["rho"]
    nu = mdrag.air(20.0)["nu"]
    A = math.pi * rb ** 2
    say(f"   thread + bob centre L = {L} m, steel bob d = {1000 * d:.1f} mm, m = {1000 * m:.1f} g, g = {g:.5f}")
    for r in (0.10, 0.15, 0.20, 0.25):
        h = math.sqrt(L * L - r * r)
        T = 2 * math.pi * math.sqrt(h / g)
        F = m * g * L / h
        Fc = m * g * r / h
        say(f"   r = {r:.2f} m: h = {h:.4f} m, T = {T:.5f} s, tension {F:.4f} N, centripetal mg r/h = {Fc:.5f} N "
            f"= m 4pi^2 r/T^2 = {m * 4 * math.pi ** 2 * r / T ** 2:.5f} N")
    # spherical pendulum with drag, start on the circle r = 0.20 m with the circular speed
    r0 = 0.20
    th0 = math.asin(r0 / L)
    h0 = L * math.cos(th0)
    phid0 = math.sqrt(g / h0)

    def rhs(t, y):
        th, thd, ph, phd = y
        vth, vph = L * thd, L * math.sin(th) * phd
        v = math.hypot(vth, vph)
        re = max(v * d / nu, 1e-9)
        kq = 0.5 * rho * float(cd_standard(re)) * A / m
        thdd = math.sin(th) * math.cos(th) * phd ** 2 - g / L * math.sin(th) - kq * v * vth / L
        phdd = -2 * thd * phd / math.tan(th) - kq * v * vph / (L * math.sin(th))
        return [thd, thdd, phd, phdd]
    T_start = 2 * math.pi * math.sqrt(h0 / g)

    def lap(t, y):
        return math.sin((y[2]) / 2)   # zero each full turn
    lap.direction = 0
    sol = integrate.solve_ivp(rhs, (0, 25 * T_start), [th0, 0, 0, phid0], method="DOP853", rtol=1e-11, atol=1e-13,
                              dense_output=True)
    # time of 20 full turns
    phis = lambda t: sol.sol(t)[2]
    t20 = optimize.brentq(lambda t: phis(t) - 20 * 2 * math.pi, 18 * T_start, 22 * T_start)
    th20 = sol.sol(t20)[0]
    say(f"   started on r = {r0} m with the circular speed: after 20 turns r = {L * math.sin(th20):.4f} m "
        f"({100 * (math.sin(th20) / math.sin(th0) - 1):+.2f} %); 20 turns take {t20:.4f} s, mean T {t20 / 20:.5f} s "
        f"against T(start) {T_start:.5f} s ({100 * (t20 / 20 / T_start - 1):+.3f} %)")
    mean_r = np.mean(L * np.sin(sol.sol(np.linspace(0, t20, 2001))[0]))
    say(f"   the mean radius over the 20 turns {mean_r:.4f} m; F = m 4 pi^2 r0 / T_mean^2 with r0 = 0.20: "
        f"{m * 4 * math.pi ** 2 * r0 / (t20 / 20) ** 2:.5f} N against mg r0/h0 {m * g * r0 / h0:.5f} N")
    # wrong ways
    gap = 0.010
    say("   wrong ways (the lab reads h from the pivot to the paper, the ball 10 mm above it, and r at the circle):")
    h_wrong = h0 + rb + gap
    say(f"     h to the paper (+{1000 * (rb + gap):.1f} mm): mg r/h = {m * g * r0 / h_wrong:.5f} N "
        f"({100 * (h0 / h_wrong - 1):+.2f} %) against m 4pi^2 r/T^2 {m * 4 * math.pi ** 2 * r0 / T_start ** 2:.5f} N")


def part_L():
    say("=" * 100)
    say("(L) S08: simple machines (typical parameters, *estimate*; the world reads its kit's)")
    g = 9.81
    for load in (0.1, 0.2, 0.5):
        for mp in (0.02, 0.05):
            for fr in (0.0, 0.05):
                W = load * g
                F = (W + mp * g) / 2 / (1 - fr)
                eta = W / (2 * F)
                say(f"   movable pulley: load {1000 * load:4.0f} g, pulley {1000 * mp:3.0f} g, axle loss {100 * fr:2.0f} %:"
                    f" F = {F:.4f} N (ideal {W / 2:.4f}), efficiency {100 * eta:.1f} %")
    for mu in (0.25, 0.35):
        for a in (10, 20, 30, 45):
            ar = math.radians(a)
            eta = math.sin(ar) / (math.sin(ar) + mu * math.cos(ar))
            say(f"   incline mu = {mu}, {a:2d} deg: efficiency {100 * eta:.1f} %")
    # lever pivot friction band: pin radius rp, mu_p, loads
    rp, mup = 0.002, 0.2
    for W1, W2 in ((1.0, 1.0), (2.0, 1.0)):
        N = W1 + W2 + 0.5   # + the lever's own weight 0.5 N at the pivot
        tf = mup * rp * N
        dl = tf / W2
        say(f"   lever: loads {W1} N and {W2} N, pin r = {1000 * rp:.0f} mm, mu {mup}: friction torque {1000 * tf:.2f} mN m,"
            f" the balance holds over +-{1000 * dl:.2f} mm of the second load's arm")


def part_K():
    say("=" * 100)
    say("(K) S11: satellites and Newton's cannon (GM_E = core.constants.GM_EARTH)")
    GM = GM_EARTH
    Re = 6378.137e3   # NASA Earth fact sheet: equatorial radius 6378.137 km
    Rm = 6371.000e3   # volumetric mean radius
    say(f"   GM_E = {GM:.6e} m3/s2; v1 = sqrt(GM/R): equatorial {math.sqrt(GM / Re):.2f} m/s, mean radius "
        f"{math.sqrt(GM / Rm):.2f} m/s; at 8.848 km {math.sqrt(GM / (Re + 8848)):.2f} m/s; escape at R "
        f"{math.sqrt(2 * GM / Re):.1f} m/s")
    say(f"   the Earth's rotation at the equator adds {2 * math.pi * Re / 86164.0905:.1f} m/s eastward "
        f"(sidereal day 86164.0905 s, *estimate*: a reference value not read for this design)")
    for name, h in (("ISS (420 km)", 420e3), ("Hubble (530 km)", 530e3)):
        a = Re + h
        T = 2 * math.pi * math.sqrt(a ** 3 / GM)
        say(f"   {name}: a = {a / 1e3:.1f} km, T = {T / 60:.2f} min, v = {math.sqrt(GM / a):.1f} m/s")
    a_geo = (GM * (86164.0905 / (2 * math.pi)) ** 2) ** (1 / 3)
    say(f"   a for T = one sidereal day: {a_geo / 1e3:.2f} km (h = {(a_geo - Re) / 1e3:.2f} km)")
    a_m = 0.3844e9
    GMm = 0.00490e6 * 1e9
    T1 = 2 * math.pi * math.sqrt(a_m ** 3 / GM) / 86400
    T2 = 2 * math.pi * math.sqrt(a_m ** 3 / (GM + GMm)) / 86400
    say(f"   the Moon (NASA fact sheet: a = 0.3844e6 km, GM_M = 0.00490e6 km3/s2, revolution 27.3217 d): with GM_E "
        f"alone {T1:.4f} d ({100 * (T1 / 27.3217 - 1):+.3f} %), with GM_E + GM_M {T2:.4f} d "
        f"({100 * (T2 / 27.3217 - 1):+.3f} %)")
    # Newton's cannon from 8.848 km, horizontal
    say("-- Newton's cannon from a 8.848 km mountain at the equatorial radius, horizontal launch, no air: the landing "
        "angle (degrees of arc around the Earth) by the exact conic | by theories.approx.newton.integrate_body")
    R0 = Re + 8848.0
    for v in (2000, 4000, 6000, 7000, 7500, 7800, 7899, 7900.5, 8500, 10000, 11180):
        eps = v * v / 2 - GM / R0
        hmom = R0 * v
        p = hmom * hmom / GM
        e = math.sqrt(max(0.0, 1 + 2 * eps * hmom * hmom / GM ** 2))
        peri = p / (1 + e)
        conic = None
        if e >= 1:
            out = "escapes"
        elif peri >= Re:
            out = "orbit (perigee above the ground)"
        else:
            # v < circular: the launch point is the apoapsis (f = pi); landing where r = Re
            cf = (p / Re - 1) / e
            f = math.acos(max(-1, min(1, cf)))
            conic = math.degrees(math.pi - f)
            out = "lands"
        num = None
        if out == "lands":
            T_orb = 2 * math.pi * math.sqrt((p / (1 - e * e)) ** 3 / GM)
            res = newton.integrate_body((R0, 0.0), (0.0, v), GM, T_orb, n_out=20001, r_stop=Re)
            num = math.degrees(math.atan2(res["y"][-1], res["x"][-1]))
            say(f"   v = {v:8.1f} m/s: lands {conic:9.4f} deg | {num:9.4f} deg (|diff| {abs(conic - num):.1e} deg), "
                f"{conic / 360 * 2 * math.pi * Re / 1e3:8.1f} km along the equator")
        else:
            say(f"   v = {v:8.1f} m/s: {out} (e = {e:.5f}, perigee {(p / (1 + e) - Re) / 1e3:.2f} km above R)")
    # drag at 7.9 km/s at sea level: an iron ball 10 kg, C_d ~ 0.9 (hypersonic sphere, *estimate*)
    m, rho_fe = 10.0, 7870.0
    D = (6 * m / (math.pi * rho_fe)) ** (1 / 3)
    Ab = math.pi * D * D / 4
    rho_air = mdrag.air(20.0)["rho"]
    kq = 0.5 * rho_air * 0.9 * Ab / m
    v0 = 7900.0
    say(f"   the air at sea level on a 10 kg iron ball (D {100 * D:.1f} cm) at {v0:.0f} m/s with C_d 0.9 (*estimate*): "
        f"deceleration {kq * v0 * v0:.0f} m/s2 ({kq * v0 * v0 / 9.81:.0f} g); the speed halves in {1 / (kq * v0):.3f} s "
        f"(v = v0/(1 + k v0 t), gravity aside)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=None, help="write the output here as well as to stdout")
    ap.add_argument("--parts", default="PSFCLK", help="which parts to run (letters of P S F C L K)")
    a = ap.parse_args()
    say("AB4 design 2026-12-19: ab4_mechanics.py (numpy", np.__version__, ")")
    for k in a.parts:
        {"P": part_P, "S": part_S, "F": part_F, "C": part_C, "L": part_L, "K": part_K}[k]()
    if a.out:
        with open(a.out, "w") as f:
            f.write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    sys.exit(main())
