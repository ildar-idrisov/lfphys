# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""core.optics.beam_reflection: the reflection of a finite Gaussian beam (EX2b design §6, step E35G).

Checked against: ``interfaces.stack`` (the coefficients, component by component), finite differences (the exact
d ln r / d theta), Artmann's closed form, Aiello & Woerdman's eqs. (GH), (IF) (Opt. Lett. 33, 1437 (2008)) and
Bliokh & Aiello's eqs. (3.17)-(3.20) (J. Opt. 15, 014001 (2013)) as the papers print them, the grid sum of the reflected
field (a second method for the centroid, without derivatives), energy conservation at total reflection, the mirror
symmetry of the two helicities, and an exact ray trace through a cylinder (``curved_face_abcd``)."""

import math

import numpy as np
import pytest

from lfphys.core.optics import beam_reflection as BR
from lfphys.core.optics import interfaces as IF
from lfphys.core.optics import materials as MAT
from lfphys.theories.approx import ray_optics

LAM = 632.8e-9
NBK7 = complex(MAT.index("schott_n_bk7", 632.8))
N1 = NBK7.real  # 1.515089...
TIR = [N1, 1.0]  # inside the glass, towards air
K1 = 2 * math.pi * N1 / LAM
THC = math.asin(1 / N1)
S2 = 1 / math.sqrt(2)
POLS = {"s": (0, 1), "p": (1, 0), "sigma+": (S2, 1j * S2), "sigma-": (S2, -1j * S2), "lin45": (S2, S2),
        "ellip": (math.cos(0.3), 0.6 * math.sin(0.3) + 0.8j * math.sin(0.3))}
STRUCTURES = {
    "tir": (TIR, []),
    "air_glass": ([1.0, N1], []),
    "absorbing_incidence": ([NBK7, 1.0], []),
    "gold": ([1.0, complex(MAT.index("au_johnson_christy", 632.8))], []),
    "coating": ([1.0, 1.38, 2.1, 1.38, N1], [110.0e-9, 75.0e-9, 115.0e-9]),
    "frustrated": ([N1, 1.0, N1], [400e-9]),
    "opaque_layer": ([1.0, complex(MAT.index("ag_johnson_christy", 632.8)), N1], [2e-6]),
}


def _wk(kw0):
    return kw0 / K1


# --- the coefficients and their derivative -----------------------------------------------------------------------
@pytest.mark.parametrize("name", sorted(STRUCTURES))
def test_coefficients_for_many_angles_are_the_stacks(name):
    ns, ds = STRUCTURES[name]
    th = np.linspace(1e-3, 1.55, 157)
    for pol in "sp":
        r = BR.reflection_coefficients(ns, ds, LAM, th, pol)
        ref = np.array([IF.stack(ns, ds, LAM, t, pol)["r"] for t in th])
        assert np.max(np.abs(r - ref)) <= 1e-13 * max(1.0, float(np.max(np.abs(ref))))


@pytest.mark.parametrize("name", sorted(STRUCTURES))
def test_dlog_r_against_finite_differences(name):
    """The exact forward-mode derivative against a Richardson-extrapolated central difference of ``stack``'s r (h and
    h/2, error O(h^4)), away from the exit medium's critical angle; the vectorised derivative equals the scalar one."""
    ns, ds = STRUCTURES[name]
    sc = BR._critical_sin([complex(n) for n in ns])
    ths = [t for t in np.linspace(0.05, 1.45, 15) if sc is None or abs(math.sin(t) - sc) > 0.02]
    for pol in "sp":
        def lnr(t):
            return np.log(IF.stack(ns, ds, LAM, t, pol)["r"])
        for t in ths:
            r, d = BR.dlog_r(ns, ds, LAM, t, pol)
            h = 1e-4

            def cd(hh):
                a, b = lnr(t + hh), lnr(t - hh)
                dphi = (b.imag - a.imag + math.pi) % (2 * math.pi) - math.pi  # no 2 pi jump of the phase
                return complex((a.real - b.real) / (2 * hh), -dphi / (2 * hh))
            fd = (4 * cd(h / 2) - cd(h)) / 3
            assert abs(d - fd) <= 1e-7 * max(1.0, abs(d)), (name, pol, t, d, fd)
            assert r == pytest.approx(IF.stack(ns, ds, LAM, t, pol)["r"], abs=1e-15)
        th = np.array(ths)
        rv, drv = BR._rdr(ns, ds, LAM, th, pol)
        dl = np.array([BR.dlog_r(ns, ds, LAM, t, pol)[1] for t in ths])
        assert np.max(np.abs(drv / rv - dl) / np.maximum(1.0, np.abs(dl))) < 1e-12


def test_dlog_r_refuses_where_it_is_infinite():
    with pytest.raises(ValueError):
        BR.dlog_r(TIR, [], LAM, THC, "s")  # exactly the critical angle: the exit wave grazes
    with pytest.raises(ValueError):
        BR.dlog_r([1.0, 1.5], [], LAM, math.atan(1.5), "p")  # Brewster's angle: r_p = 0


# --- Artmann ------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("pol", ["s", "p"])
def test_artmann_is_the_engines_fresnel_phase_derivative(pol):
    for thd in (41.31, 41.5, 42, 45, 50, 60, 70, 80, 89):
        t = math.radians(thd)
        kd = BR.artmann_shift(N1, 1.0, t, pol)
        _, d = BR.dlog_r(TIR, [], LAM, t, pol)
        assert -d.imag == pytest.approx(kd, rel=1e-12)
        assert d.real == pytest.approx(0.0, abs=1e-12 * abs(d))  # |r| = 1: no angular shift
        assert BR.artmann_shift(N1, 1.0, t, pol, lam=LAM) == pytest.approx(kd / K1, rel=1e-15)
    # the design's table (EX2b §6.2): D_s, D_p (nm) at 45 and 60 degrees
    assert BR.artmann_shift(N1, 1.0, math.radians(45), pol, LAM) * 1e9 == pytest.approx(
        {"s": 370.55, "p": 572.05}[pol], abs=0.006)
    assert BR.artmann_shift(N1, 1.0, math.radians(60), pol, LAM) * 1e9 == pytest.approx(
        {"s": 205.35, "p": 139.54}[pol], abs=0.006)


def test_artmann_equal_shifts_where_the_design_says():
    """D_p = D_s where sin^2 theta = 2 n^2 / (1 + n^2) (51.17 degrees for N-BK7 at 632.8 nm, design §6.5)."""
    n = 1 / N1
    t = math.asin(math.sqrt(2 * n * n / (1 + n * n)))
    assert math.degrees(t) == pytest.approx(51.17, abs=0.005)
    assert BR.artmann_shift(N1, 1, t, "p") == pytest.approx(BR.artmann_shift(N1, 1, t, "s"), rel=1e-13)


def test_artmann_refuses_without_total_reflection():
    for t in (THC - 1e-9, 0.3, math.radians(41.0)):
        with pytest.raises(ValueError):
            BR.artmann_shift(N1, 1.0, t, "s")
    with pytest.raises(ValueError):
        BR.artmann_shift(1.0, 1.5, 1.0, "p")


# --- the closed forms of the two papers against each other ---------------------------------------------------------
def _ba(ns, ds, theta, jones, w0):
    """Bliokh & Aiello's (3.17)-(3.20) as printed (J. Opt. 15, 014001, pp. 14-15): reflection, gamma^r = -1,
    X_A = d ln f_A / d theta, Y_p = (1 + f_s / f_p) cot theta, Y_s = (1 + f_p / f_s) cot theta (3.15);
    sigma-bar = 2 Im(e_X^* e_y), rho-bar = 2 Re(e_X^* e_y); Q^2 = |e_X|^2 |f_p|^2 + |e_y|^2 |f_s|^2; the angular GH
    with the energy coefficient Q^r = Q^2 (3.5). Returns (X, Y, P_X / k, P_y / k) in metres and radians, real r
    (partial reflection) or |r| = 1 (total reflection)."""
    e = BR._jones(jones)
    k = 2 * math.pi * complex(ns[0]).real / LAM
    rp, xp = BR.dlog_r(ns, ds, LAM, theta, "p")
    rs, xs = BR.dlog_r(ns, ds, LAM, theta, "s")
    cot = 1 / math.tan(theta)
    Yp, Ys = (1 + rs / rp) * cot, (1 + rp / rs) * cot
    sig, rho = 2 * (np.conj(e[0]) * e[1]).imag, 2 * (np.conj(e[0]) * e[1]).real
    Q2 = abs(e[0]) ** 2 * abs(rp) ** 2 + abs(e[1]) ** 2 * abs(rs) ** 2
    if abs(abs(rp) - 1) < 1e-12 and abs(abs(rs) - 1) < 1e-12:  # total reflection: (3.19), (3.20)
        X = (abs(e[0]) ** 2 * xp.imag + abs(e[1]) ** 2 * xs.imag) / k
        Y = -(sig * (Yp + Ys).real + rho * (Yp - Ys).imag) / (2 * k)
        return X, Y, 0.0, 0.0
    assert abs(rp.imag) < 1e-15 and abs(rs.imag) < 1e-15  # partial reflection, real coefficients: (3.17), (3.18)
    fp, fs = rp.real, rs.real
    dlnQ = (abs(e[0]) ** 2 * fp * fp * xp.real + abs(e[1]) ** 2 * fs * fs * xs.real) / Q2 * 2  # d ln Q^r / d theta
    PX = -1 / (k * w0 * w0) * dlnQ
    Y = -sig / (2 * k) * (fp * fp * Yp.real + fs * fs * Ys.real) / Q2
    Py = rho / (k * w0 * w0) * (fp * fp * Yp.real - fs * fs * Ys.real) / Q2
    return 0.0, Y, PX / k, Py / k


@pytest.mark.parametrize("pol", sorted(POLS))
def test_aiello_woerdman_equals_bliokh_aiello(pol):
    w0 = 50e-6
    for ns, ths in ((TIR, (42, 45, 60, 80)), ([1.0, N1], (20, 40, 70, 85))):
        for thd in ths:
            t = math.radians(thd)
            aw = BR.aiello_woerdman_shift(ns, [], LAM, t, POLS[pol], w0=w0)
            X, Y, ax, ay = _ba(ns, [], t, POLS[pol], w0)
            scale = 1 / K1
            assert aw["x_spatial"] == pytest.approx(X, abs=1e-12 * scale)
            assert aw["y_spatial"] == pytest.approx(Y, abs=1e-12 * scale)
            assert aw["angle_x"] == pytest.approx(ax, abs=1e-12 * abs(ax) + 1e-20)
            assert aw["angle_y"] == pytest.approx(ay, abs=1e-12 * abs(ay) + 1e-20)


def test_aiello_woerdman_design_numbers():
    """EX2b §6.2: the IF shift of sigma+ and of linear 45-degree light at total reflection (nm); sigma- opposite; for
    circular light the closed form is -+(cot theta / k1)(1 + cos(phi_p - phi_s))."""
    table = {42: (-142.89, -26.09), 45: (-117.78, -42.26), 50: (-94.43, -40.22), 60: (-67.35, -25.17),
             70: (-45.35, -11.75)}
    for thd, (sp, lin) in table.items():
        t = math.radians(thd)
        a = BR.aiello_woerdman_shift(TIR, [], LAM, t, POLS["sigma+"])
        b = BR.aiello_woerdman_shift(TIR, [], LAM, t, POLS["sigma-"])
        c = BR.aiello_woerdman_shift(TIR, [], LAM, t, POLS["lin45"])
        assert a["if"] * 1e9 == pytest.approx(sp, abs=0.006)
        assert b["if"] == pytest.approx(-a["if"], rel=1e-14)
        assert c["if"] * 1e9 == pytest.approx(lin, abs=0.006)
        rs, rp = IF.stack(TIR, [], LAM, t, "s")["r"], IF.stack(TIR, [], LAM, t, "p")["r"]
        sch = -(1 / math.tan(t)) / K1 * (1 + math.cos(np.angle(rp) - np.angle(rs)))
        assert a["if"] == pytest.approx(sch, rel=1e-13)
        assert a["gh"] == pytest.approx(0.5 * (BR.artmann_shift(N1, 1, t, "s", LAM) + BR.artmann_shift(N1, 1, t, "p",
                                                                                                         LAM)), rel=1e-13)


# --- the finite beam against the closed forms ----------------------------------------------------------------------
@pytest.mark.parametrize("pol", sorted(POLS))
def test_finite_beam_converges_to_the_closed_forms_at_total_reflection(pol):
    """At k1 w0 = 10^4 the second-order terms are below 2e-5 of the shifts at 42-80 degrees: the vectorial angular
    spectrum agrees with Artmann (s, p) and Aiello & Woerdman (every polarisation) to 1e-4 of the shift
    (the design's §6.4 asks this at k1 w0 >= 300, where the second order is 1e-3 at 45 degrees and 3 % at 42 degrees:
    the next test measures it)."""
    w0 = _wk(1e4)
    for thd in (42, 45, 50, 60, 70, 80):
        t = math.radians(thd)
        f = POLS[pol]
        b = BR.reflect(TIR, [], LAM, t, w0, f)
        a = BR.aiello_woerdman_shift(TIR, [], LAM, t, f, w0=w0)
        assert a["applies"]
        assert b["gh"] == pytest.approx(a["gh"], rel=1e-4)
        if pol in ("s", "p"):
            assert a["gh"] == pytest.approx(BR.artmann_shift(N1, 1, t, pol, LAM), rel=1e-13)
            assert abs(b["if"]) < 1e-12 * w0
        else:
            assert b["if"] == pytest.approx(a["if"], rel=1e-4)
        assert b["R"] == pytest.approx(1.0, abs=1e-12)
        assert b["quad_error"] < 1e-9 * abs(a["gh"])


def test_finite_beam_second_order_scales_as_one_over_kw0_squared():
    """The deviation of the finite beam from the first-order closed forms falls as (k w0)^-2 (the beam's spatial shifts
    are independent of w0 to first order, Bliokh & Aiello 2013): each doubling of w0 divides it by 4 (to 5 %), from
    k1 w0 = 300, where it is +0.087 % of the GH shift at 45 degrees and +3.4 % at 42 degrees [error in earlier: the
    design's §6.2 said the finite beam agrees with the closed forms to 0.28 % at 42-60 degrees for 20 um; its own
    route gave 834.20 nm against Artmann's 808.72 at 42 degrees]."""
    for thd, pol in ((45, "s"), (45, "p"), (60, "sigma+"), (42, "s")):
        t = math.radians(thd)
        f = POLS[pol]
        a = BR.aiello_woerdman_shift(TIR, [], LAM, t, f)
        dev = []
        for kw0 in (600, 1200, 2400):
            b = BR.reflect(TIR, [], LAM, t, _wk(kw0), f)
            key = "if" if pol == "sigma+" else "gh"
            dev.append(b[key] - a[key])
        assert dev[0] / dev[1] == pytest.approx(4.0, rel=0.05)
        assert dev[1] / dev[2] == pytest.approx(4.0, rel=0.05)
    w20 = 20e-6
    b45 = BR.reflect(TIR, [], LAM, math.radians(45), w20, POLS["s"])
    assert b45["gh"] / BR.artmann_shift(N1, 1, math.radians(45), "s", LAM) - 1 == pytest.approx(8.7e-4, abs=0.2e-4)
    b42 = BR.reflect(TIR, [], LAM, math.radians(42), w20, POLS["s"])
    assert b42["gh"] / BR.artmann_shift(N1, 1, math.radians(42), "s", LAM) - 1 == pytest.approx(0.0344, abs=0.0002)


def test_poynting_and_transverse_centroids_differ_at_fourth_order():
    """The centroid of the energy flux (Aiello & Woerdman) and of the transverse field (Bliokh & Aiello) differ by
    (1/k) O((k w0)^-4): each doubling of w0 divides the difference by 16 (away from the critical angle; at 42 degrees
    from k w0 = 600 on). [error in earlier: the design's ABOUT text said O(1/(k w0)^2).]"""
    for thd, pol, kws in ((45, "p", (300, 600, 1200)), (60, "sigma+", (300, 600, 1200)), (42, "s", (1200, 2400, 4800))):
        t = math.radians(thd)
        d = []
        for kw0 in kws:
            b = BR.reflect(TIR, [], LAM, t, _wk(kw0), POLS[pol])
            d.append(b["x_r"] - b["x_r_transverse"])
        assert d[0] / d[1] == pytest.approx(16.0, rel=0.05)
        assert d[1] / d[2] == pytest.approx(16.0, rel=0.05)
    b = BR.reflect(TIR, [], LAM, math.radians(45), _wk(300), POLS["p"])
    assert abs(b["x_r"] - b["x_r_transverse"]) * K1 == pytest.approx(1.226e-7, rel=0.01)


def test_total_reflection_conserves_power_and_the_helicities_mirror():
    for thd, w0 in ((45, 20e-6), (60, 100e-6), (80, 20e-6)):
        t = math.radians(thd)
        p = BR.reflect(TIR, [], LAM, t, w0, POLS["sigma+"])
        m = BR.reflect(TIR, [], LAM, t, w0, POLS["sigma-"])
        for b in (p, m):
            assert b["R"] == pytest.approx(1.0, abs=1e-12)
        assert m["x_r"] == pytest.approx(p["x_r"], rel=1e-12)
        assert m["y_r"] == pytest.approx(-p["y_r"], rel=1e-12)
        assert m["x_r_transverse"] == pytest.approx(p["x_r_transverse"], rel=1e-12)
        assert m["y_r_transverse"] == pytest.approx(-p["y_r_transverse"], rel=1e-12)
        s = BR.reflect(TIR, [], LAM, t, w0, POLS["s"])
        assert abs(s["y_r"]) < 1e-12 * abs(s["x_r"])  # linear s or p: no transverse shift (mirror symmetry in y)
        assert s["gh_surface"] == pytest.approx(s["gh"] / math.cos(t), rel=1e-15)


# --- partial reflection: the angular shifts and the spin Hall shift -------------------------------------------------
@pytest.mark.parametrize("pol", ["s", "p", "lin45", "sigma+", "ellip"])
def test_partial_reflection_angular_shifts_at_two_rayleigh_ranges(pol):
    """Air on N-BK7: r is real, there is no spatial GH shift, and at Z_r = 2 Lambda the centroid has moved by
    -(Z_r / Lambda) rho (Aiello & Woerdman's (GH)), and sideways by their (IF) with the angular term; both to 1e-4 of the
    shift at k w0 = 10^4 (the second order 1e-6 of it)."""
    ns = [1.0, N1]
    k = 2 * math.pi / LAM
    w0 = 1e4 / k
    L = k * w0 * w0 / 2
    for thd in (30, 45, 70):
        t = math.radians(thd)
        f = POLS[pol]
        a = BR.aiello_woerdman_shift(ns, [], LAM, t, f, z_r=2 * L, w0=w0)
        b = BR.reflect(ns, [], LAM, t, w0, f, z_r=2 * L)
        b0 = BR.reflect(ns, [], LAM, t, w0, f)
        assert a["x_spatial"] == 0.0
        assert abs(b0["x_r"]) < 1e-6 * abs(a["x_r"])  # no spatial GH in partial reflection
        assert b["x_r"] == pytest.approx(a["x_r"], rel=1e-4)
        if abs(a["y_r"]) > 1e-3 / k:
            assert b["y_r"] == pytest.approx(a["y_r"], rel=1e-4)
            assert b0["y_r"] == pytest.approx(a["y_spatial"], rel=1e-4, abs=1e-6 / k)
        rp, rs = IF.stack(ns, [], LAM, t, "p")["R"], IF.stack(ns, [], LAM, t, "s")["R"]
        e = BR._jones(f)
        assert b["R"] == pytest.approx(abs(e[0]) ** 2 * rp + abs(e[1]) ** 2 * rs, rel=1e-6)


def test_spin_hall_shift_near_brewster_and_where_the_closed_form_fails():
    """Circular light near Brewster's angle (air on N-BK7): the spatial IF (spin Hall) shift of the finite beam agrees
    with Aiello & Woerdman at k w0 = 10^4. At Brewster's angle with light close to p, f = (1, i eps), the closed form
    grows as 1/eps (cot(theta_B)/(k eps)) while the finite beam's shift stays bounded and falls back to 0 as eps -> 0
    (pure p light has no IF shift by symmetry): the first-order theory fails where R_p ~ 1/(k w0), and its expansion
    parameter says so."""
    ns = [1.0, N1]
    k = 2 * math.pi / LAM
    w0 = 1e4 / k
    tb = math.atan(N1)
    for dt in (-0.05, -0.01, 0.01, 0.05):
        t = tb + dt
        a = BR.aiello_woerdman_shift(ns, [], LAM, t, POLS["sigma+"], w0=w0)
        b = BR.reflect(ns, [], LAM, t, w0, POLS["sigma+"])
        assert b["y_r"] == pytest.approx(a["y_r"], rel=1e-4)
    t = tb + 1e-7
    ys, yc, ap = [], [], []
    for eps in (1e-2, 1e-3, 1e-4, 1e-6):
        f = (1.0, 1j * eps)
        a = BR.aiello_woerdman_shift(ns, [], LAM, t, f, w0=w0)
        b = BR.reflect(ns, [], LAM, t, w0, f)
        ap.append(a["applies"])
        ys.append(abs(b["y_r"]))
        yc.append(abs(a["y_r"]))
    assert ap == [True, False, False, False]
    assert ys[0] == pytest.approx(yc[0], rel=1e-3)  # eps = 0.01: s light dominates, the closed form holds
    assert yc[2] / yc[0] == pytest.approx(1e2, rel=0.01)  # the closed form grows as 1/eps
    assert max(ys) < 0.2 * w0  # the finite beam's shift has a maximum (0.17 w0 near eps = 1e-4) ...
    assert ys[3] < ys[2] / 50  # ... and falls back to 0 for pure p


# --- near the critical angle: the closed forms diverge, the finite beam does not -----------------------------------
def test_near_the_critical_angle_the_finite_beam_shift_is_finite():
    """N-BK7 to air, theta_c = 41.3019 degrees. The finite beam's shifts (nm; k1 w0 = 301 and 1504) computed exactly
    (quadrature error below 1e-6 nm); the design's §6.2 gave them on a 161-point grid with a central difference, 0.1-3 %
    low [error in earlier]: e.g. 41.3 degrees, 100 um: s 3013, p 7344 there, 3035.5, 7439.5 here. Below theta_c the
    100 um beam's spectrum lies wholly below it (no spatial GH), the 20 um one straddles it."""
    table = {(41.0, 20e-6): (316.005, 1108.742, 0.70493, 0.45860), (41.0, 100e-6): (0.0, 0.0, 0.68174, 0.41051),
             (41.3, 20e-6): (1473.134, 3782.994, 0.89028, 0.78656), (41.3, 100e-6): (3035.522, 7439.526, 0.94458,
                                                                                    0.88268),
             (41.5, 20e-6): (1579.820, 3644.581, 0.97371, 0.94742), (41.5, 100e-6): (1527.003, 3418.354, 1.0, 1.0)}
    for (thd, w0), (gs, gp, Rs, Rp) in table.items():
        t = math.radians(thd)
        s = BR.reflect(TIR, [], LAM, t, w0, POLS["s"])
        p = BR.reflect(TIR, [], LAM, t, w0, POLS["p"])
        assert s["gh"] * 1e9 == pytest.approx(gs, abs=0.002)
        assert p["gh"] * 1e9 == pytest.approx(gp, abs=0.002)
        assert s["R"] == pytest.approx(Rs, abs=1e-5)
        assert p["R"] == pytest.approx(Rp, abs=1e-5)
        assert s["quad_error"] < 1e-14 and p["quad_error"] < 1e-14
        assert s["critical_in_band"] and p["critical_in_band"]  # the critical curve crosses the sampled band
        if t > THC:
            a = BR.aiello_woerdman_shift(TIR, [], LAM, t, POLS["s"], w0=w0)
            assert a["applies"] is False  # eps >= 0.05: the first-order closed forms do not apply here
        else:
            with pytest.raises(ValueError):
                BR.artmann_shift(N1, 1.0, t, "s")
    # the closed form diverges at theta_c, the finite beam's shift has a finite maximum there
    w0 = 100e-6
    near = [BR.reflect(TIR, [], LAM, THC + d, w0, POLS["s"])["gh"] for d in (-2e-4, 0.0, 2e-4, 6e-4)]
    art = [BR.artmann_shift(N1, 1, THC + d, "s", LAM) for d in (1e-8, 1e-6, 2e-4)]
    assert art[0] > 10 * max(near) and art[0] > art[1] > art[2]
    assert all(0 < g < 2e-5 for g in near)


def _grid_centroid(ns, theta0, w0, f, mu, mv, span=6.0):
    """The Poynting centroid x_r of the reflected field summed on an anisotropic grid (mu points along u, mv along v;
    FFT), as ``reflected_image`` does on a square one."""
    k = 2 * math.pi * complex(ns[0]).real / LAM
    K = span * 2 / w0
    du, dv = 2 * K / mu, 2 * K / mv
    U, V = np.meshgrid((np.arange(mu) - mu // 2) * du, (np.arange(mv) - mv // 2) * dv, indexing="ij")
    th, Vs, Vp, kz = BR._geometry(U, V, theta0, k, w0, BR._jones(f))
    E = (BR.reflection_coefficients(ns, [], LAM, th, "s")[..., None] * Vs
         + BR.reflection_coefficients(ns, [], LAM, th, "p")[..., None] * Vp)
    del Vs, Vp
    H = complex(ns[0]).real * np.cross(np.stack([U, V, kz], axis=-1) / k, E)
    Ex, Ey, Hx, Hy = (BR._to_space(A) for A in (E[..., 0], E[..., 1], H[..., 0], H[..., 1]))
    S = 0.5 * (Ex * np.conj(Hy) - Ey * np.conj(Hx)).real
    x = (np.arange(mu) - mu // 2) * (2 * math.pi / (mu * du))
    return float(np.sum(x[:, None] * S) / np.sum(S))


def test_near_the_critical_angle_against_the_grid_sum():
    """A second method without derivatives: the reflected field summed on a grid (FFT) and its intensity's centroid.
    Where r has the square-root kink of the critical angle across the beam the grid converges only as about 1/n (the
    aliasing of the field's slow tail): square grids of 128 and 1024 points show the approach, an anisotropic one with
    16 384 points along u (the kink's direction) reaches the quadrature to 2e-5 (65 536 points: 1e-5, run for this
    step)."""
    t, w0, f = math.radians(41.3), 100e-6, POLS["s"]
    q = BR.reflect(TIR, [], LAM, t, w0, f)["x_r"]
    e = [abs(BR.reflected_image(TIR, [], LAM, t, w0, f, n_kappa=m)["centroid"][0] - q) for m in (128, 1024)]
    assert e[1] < e[0] / 5
    assert e[1] < 3e-4 * abs(q)
    g = _grid_centroid(TIR, t, w0, f, 16384, 64)
    assert abs(g - q) < 3e-5 * abs(q)
    assert abs(g - q) < e[1] / 5


def test_grid_sum_equals_the_quadrature_where_r_is_smooth():
    for (thd, w0, pol, z) in ((45, 20e-6, "sigma+", 0.0), (60, 30e-6, "ellip", 3e-3), (70, 20e-6, "lin45", 0.0)):
        t = math.radians(thd)
        q = BR.reflect(TIR, [], LAM, t, w0, POLS[pol], z_r=z)
        g = BR.reflected_image(TIR, [], LAM, t, w0, POLS[pol], z_r=z, n_kappa=128)
        assert g["centroid"][0] == pytest.approx(q["x_r"], abs=1e-9 * w0)
        assert g["centroid"][1] == pytest.approx(q["y_r"], abs=1e-9 * w0)
        assert g["R"] == pytest.approx(q["R"], abs=1e-12)
    ns, ds = STRUCTURES["coating"]
    for pol in ("p", "sigma+"):
        q = BR.reflect(ns, ds, LAM, math.radians(50), 20e-6, POLS[pol], z_r=1e-3)
        g = BR.reflected_image(ns, ds, LAM, math.radians(50), 20e-6, POLS[pol], z_r=1e-3, n_kappa=128)
        assert g["centroid"] == pytest.approx((q["x_r"], q["y_r"]), abs=1e-9 * 20e-6)
        assert g["R"] == pytest.approx(q["R"], rel=1e-10)


# --- other structures ---------------------------------------------------------------------------------------------
@pytest.mark.parametrize("name", ["gold", "coating", "frustrated", "opaque_layer"])
def test_structures_against_the_closed_forms(name):
    """A metal (complex r, |r| < 1: spatial and angular shifts together), a three-layer coating, frustrated total
    reflection (a 400 nm air gap between two N-BK7 blocks) and an opaque silver layer: the finite beam against
    Aiello & Woerdman at k w0 = 10^4, at the waist and at Z_r = Lambda."""
    ns, ds = STRUCTURES[name]
    k = 2 * math.pi * complex(ns[0]).real / LAM
    w0 = 1e4 / k
    L = k * w0 * w0 / 2
    for thd in (45, 60, 75):
        t = math.radians(thd)
        for pol in ("s", "p", "sigma+", "lin45"):
            for z in (0.0, L):
                a = BR.aiello_woerdman_shift(ns, ds, LAM, t, POLS[pol], z_r=z, w0=w0)
                b = BR.reflect(ns, ds, LAM, t, w0, POLS[pol], z_r=z)
                scale = max(abs(a["x_r"]), abs(a["y_r"]), 1e-2 / k)
                assert b["x_r"] == pytest.approx(a["x_r"], abs=1e-4 * scale)
                assert b["y_r"] == pytest.approx(a["y_r"], abs=1e-4 * scale)


def test_an_absorbing_incidence_medium():
    """N-BK7 with its kappa (1.3e-8 at 632.8 nm) against its real part: the same shifts to 1e-6, R up to O(kappa)."""
    for thd in (42, 45, 60):
        t = math.radians(thd)
        a = BR.reflect([NBK7, 1.0], [], LAM, t, 20e-6, POLS["sigma+"])
        b = BR.reflect(TIR, [], LAM, t, 20e-6, POLS["sigma+"])
        assert a["x_r"] == pytest.approx(b["x_r"], rel=1e-6)
        assert a["y_r"] == pytest.approx(b["y_r"], rel=1e-6)
        assert a["R"] == pytest.approx(b["R"], abs=1e-6)


# --- the beam ------------------------------------------------------------------------------------------------------
def test_gaussian_spectrum_is_transverse_and_its_waist_is_the_gaussian():
    k, w0 = K1, 20e-6
    f = POLS["ellip"]
    m, span = 64, 6.0
    K = span * 2 / w0
    kap = (np.arange(m) - m // 2) * (2 * K / m)
    KX, KY = np.meshgrid(kap, kap, indexing="ij")
    E = BR.gaussian_spectrum(w0, k, f, KX, KY)
    KZ = np.sqrt(k * k - KX ** 2 - KY ** 2)
    assert np.max(np.abs(E[..., 0] * KX + E[..., 1] * KY + E[..., 2] * KZ)) < 1e-15 * np.max(np.abs(E)) * k
    dk = kap[1] - kap[0]
    x = (np.arange(m) - m // 2) * (2 * math.pi / (m * dk))
    Ex = BR._to_space(E[..., 0]) * m * m * dk * dk / (2 * math.pi) ** 2
    X, Y = np.meshgrid(x, x, indexing="ij")
    e = BR._jones(f)
    assert np.max(np.abs(Ex - e[0] * np.exp(-(X ** 2 + Y ** 2) / w0 ** 2))) < 1e-13
    assert BR.helicity(POLS["sigma+"]) == pytest.approx(1.0) and BR.helicity(POLS["sigma-"]) == pytest.approx(-1.0)
    with pytest.raises(ValueError):
        BR.gaussian_spectrum(w0, k, (0, 0), 0.0, 0.0)


def test_frames_are_aiello_woerdmans_and_the_engines_p_vectors():
    for t in (0.2, 0.9):
        fr = BR.frames(t)
        assert np.allclose(np.cross(fr["x_i"], fr["y_i"]), fr["z_i"])
        assert np.allclose(np.cross(fr["x_r"], fr["y_r"]), fr["z_r"])
        assert np.allclose(fr["z_r"], fr["z_i"] * np.array([1, 1, -1]))
        # the engine's incident and reflected p vectors (interfaces' module docstring)
        assert np.allclose(fr["x_i"], [math.cos(t), 0, -math.sin(t)])
        assert np.allclose(fr["x_r"], [-math.cos(t), 0, -math.sin(t)])


def test_refusals():
    with pytest.raises(ValueError):
        BR.reflect(TIR, [], LAM, math.radians(45), _wk(20), POLS["s"])  # k w0 < 30
    with pytest.raises(ValueError):
        BR.reflect([1.0, N1], [], LAM, 0.01, 20e-6, POLS["s"])  # the spectrum reaches normal incidence
    with pytest.raises(ValueError):
        BR.reflect(TIR, [], LAM, math.radians(45), 20e-6, POLS["s"], n_kappa=15)
    with pytest.raises(ValueError):
        BR.aiello_woerdman_shift(TIR, [], LAM, 0.8, POLS["s"], z_r=1e-3)  # z_r without w0
    # at normal incidence the grid gives the image: centred, R the plane wave's
    g = BR.reflected_image([1.0, N1], [], LAM, 0.0, 20e-6, POLS["sigma+"], n_kappa=64)
    assert abs(g["centroid"][0]) < 1e-12 * 20e-6 and abs(g["centroid"][1]) < 1e-12 * 20e-6
    assert g["R"] == pytest.approx(((N1 - 1) / (N1 + 1)) ** 2, rel=1e-4)


# --- the curved face -----------------------------------------------------------------------------------------------
def _trace(R, n_out, n_in, y, z, a, b):
    """An exact ray trace through the cylinder (x - R)^2 + y^2 = R^2 (axis along z, the vertex at the origin): a ray
    from (0, y, z) with slopes (a, b) in n_out, refracted by the vector form of Snell's law at the local normal; the
    refracted ray's slopes and its heights extrapolated back to the plane x = 0."""
    d = np.array([1.0, a, b])
    d /= np.linalg.norm(d)
    # (x - R)^2 + (y + a x)^2 = R^2 along x: (1 + a^2) x^2 + (2 a y - 2 R) x + y^2 = 0, the near root
    A, B, C = 1 + a * a, 2 * a * y - 2 * R, y * y
    x = (-B - math.copysign(math.sqrt(B * B - 4 * A * C), B)) / (2 * A)
    x = C / (A * x) if abs(A * x) > 0 else x  # the smaller root, without cancellation
    P = np.array([x, y + a * x, z + b * x])
    nrm = np.array([R - P[0], -P[1], 0.0]) / R  # into the glass, towards the axis
    mu = n_out / n_in
    ci = float(d @ nrm)
    ct = math.sqrt(1 - mu * mu * (1 - ci * ci))
    t = mu * d + (ct - mu * ci) * nrm
    a2, b2 = t[1] / t[0], t[2] / t[0]
    return np.array([P[1] - a2 * P[0], a2, P[2] - b2 * P[0], b2])


def test_curved_face_against_an_exact_ray_trace():
    """The Jacobian of the exact ray map at the central ray (a radius) is the tangential matrix in (y, slope) and the
    sagittal one in (z, slope), with no coupling (to 1e-6); the tangential matrix is ray_optics.interface's."""
    for R, n_out, n_in in ((25e-3, 1.0, N1), (12.5e-3, 1.0, 1.9), (25e-3, N1, 1.0)):
        M = BR.curved_face_abcd(R, n_out, n_in)
        assert np.allclose(M["tangential"], ray_optics.interface(n_out, n_in, R), rtol=0, atol=1e-15)
        assert np.allclose(M["sagittal"], ray_optics.interface(n_out, n_in), rtol=0, atol=1e-15)
        J = np.zeros((4, 4))
        steps = (1e-7 * R, 1e-7, 1e-7 * R, 1e-7)
        for j, h in enumerate(steps):
            e = np.zeros(4)
            e[j] = h
            args_p, args_m = e, -e
            fp = _trace(R, n_out, n_in, args_p[0], args_p[2], args_p[1], args_p[3])
            fm = _trace(R, n_out, n_in, args_m[0], args_m[2], args_m[1], args_m[3])
            J[:, j] = (fp - fm) / (2 * h)
        T, S = M["tangential"], M["sagittal"]
        # state (y, a, z, b); the matrices act on (height, angle)
        ref = np.zeros((4, 4))
        ref[np.ix_([0, 1], [0, 1])] = T
        ref[np.ix_([2, 3], [2, 3])] = S
        scale = np.array([[1, R, 1, R], [1 / R, 1, 1 / R, 1], [1, R, 1, R], [1 / R, 1, 1 / R, 1]])
        assert np.max(np.abs(J - ref) / scale) < 1e-6
    with pytest.raises(ValueError):
        BR.curved_face_abcd(0.0, 1.0, 1.5)
