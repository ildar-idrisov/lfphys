# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""``lfphys.theories.approx.circuits`` against closed forms and second methods (EX3 design §2.1, §2.9).

Transients: RC, RL and RLC steps (under-, critically and over-damped) against their closed forms, relative to the
amplitude at sample times; TR-BDF2's order with fixed steps; the embedded error estimate against the true local error
(Hosea & Shampine 1996: asymptotically correct); a charge-conserving nonlinear capacitance; coupled windings against the
matrix exponential of their state equations. DC: a 50-node ladder and an unbalanced Wheatstone bridge against the exact
rational solution (``fractions``); a Shockley diode against Lambert's W; the half-wave rectifier against an independent
integration of the same equation (scipy's LSODA, the diode by Lambert's W, as ``ex3e_devices.py`` does). Breakpoints
and the periodic steady state against the closed form of an RC filter driven by pulses; switches, a fuse, a supply's
current limit. Tellegen's balance and the energy ledger in every transient, and the refusal codes.

The diode here is the test's own Shockley junction (I = I_S(e^(V/(N V_t)) − 1), limited by ``pnjlim``): the device
models are ``theories.models.circuit_devices``'; this one shows the element interface they implement."""

import math
from fractions import Fraction

import numpy as np
import pytest
from scipy import constants as KC
from scipy.integrate import solve_ivp
from scipy.linalg import expm
from scipy.special import lambertw

from lfphys.codes import code_of
from lfphys.i18n import is_t
from lfphys.theories.approx import circuits as K

TELLEGEN = 1e-9   # |Σ p_e| over the run's largest |p_e| (EX3 design §2.9)


class ShockleyDiode(K.Element):
    """I = I_S (exp(V/(N V_t)) − 1) from anode a to cathode b; Newton's iterates limited by ``pnjlim``."""

    linear = False

    def __init__(self, name, a, b, i_s, n, temp_K, cj=0.0, tt=0.0):
        super().__init__(name, a, b)
        self.i_s, self.nvt, self.cj, self.tt = i_s, n * KC.k * temp_K / KC.e, cj, tt
        self.vcrit = K.v_crit(self.nvt, i_s)
        self._v = 0.0

    def evaluate(self, x, t, ctx):
        v = x[0] - x[1]
        if ctx.nolimit:
            vl = v
        elif ctx.first:
            vl = self._v = v
        else:
            vl, lim = K.pnjlim(v, self._v, self.nvt, self.vcrit)
            ctx.limited = ctx.limited or lim
            self._v = vl
        e = math.exp(vl / self.nvt)
        i = self.i_s * (e - 1.0) + self.i_s * e / self.nvt * (v - vl)
        g = self.i_s * e / self.nvt
        q = self.cj * v + self.tt * i            # depletion (constant here) and diffusion charge TT·I
        dq = self.cj + self.tt * g
        return (np.array([q, -q]), np.array([i, -i]), dq * np.array([[1.0, -1.0], [-1.0, 1.0]]),
                np.array([[g, -g], [-g, g]]))

    def dissipated(self, x, t, left=False):
        v = x[0] - x[1]
        return v * self.i_s * math.expm1(v / self.nvt)

    def stored(self, x):
        return 0.5 * self.cj * (x[0] - x[1]) ** 2


def _check_run(tr, tellegen=TELLEGEN):
    assert tr.tellegen < tellegen, tr.tellegen
    return tr


def _raises(code, fn, *a, exc=(ValueError, RuntimeError), **k):
    with pytest.raises(exc) as e:
        fn(*a, **k)
    assert code_of(e.value) == code, (code, code_of(e.value), str(e.value))
    assert is_t(e.value.args[0])
    return e.value


# --------------------------------------------------------------------------------------------- transients: closed forms
def test_rc_step_against_the_closed_form_and_its_energy():
    R, C, V = 1e3, 1e-6, 5.0
    tau = R * C
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", K.Step(0.0, 0.0, V)), K.Resistor("R1", "in", "out", R),
          K.Capacitor("C1", "out", "0", C))
    ts = np.linspace(0.5e-3, 5e-3, 10)
    tr = c.transient(5e-3, t_points=ts, reltol=1e-9, vabstol=1e-12)
    out = _check_run(tr).run()
    assert np.array_equal(out["t"], ts)           # the reported times are landed on, not interpolated
    v = V * (1.0 - np.exp(-ts / tau))
    assert np.max(np.abs(out["v"]["out"] - v)) < 1e-6 * V
    i = V / R * np.exp(-ts / tau)
    assert np.max(np.abs(out["i"]["R1"] - i)) < 1e-6 * V / R
    assert np.max(np.abs(out["i"]["V1"] + i)) < 1e-6 * V / R      # the source delivers: its current is negative
    en = tr.energy()
    x = 1.0 - math.exp(-5.0)
    assert en["generated"] == pytest.approx(C * V * V * x, rel=1e-6)
    assert en["delta_stored"] == pytest.approx(0.5 * C * V * V * x * x, rel=1e-6)
    assert en["dissipated"] == pytest.approx(0.5 * C * V * V * (1.0 - math.exp(-10.0)), rel=1e-6)
    assert en["relative"] < 1e-6
    assert all(abs(e["defect"]) < 1e-6 * C * V * V for e in en["elements"].values())


def test_rl_step_against_the_closed_form():
    R, L, V = 50.0, 2e-3, 3.0
    tau = L / R
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", K.Step(1e-4, 0.0, V)), K.Resistor("R1", "in", "a", R),
          K.Inductor("L1", "a", "0", L))
    ts = 1e-4 + np.linspace(0.2, 5.0, 13) * tau
    tr = c.transient(ts[-1], t_points=ts, reltol=1e-9, iabstol=1e-14)
    out = _check_run(tr).run()
    i = V / R * (1.0 - np.exp(-(ts - 1e-4) / tau))
    assert np.max(np.abs(out["x"][:, c.node("L1.i")] - i)) < 1e-6 * V / R
    assert np.max(np.abs(out["v"]["a"] - V * np.exp(-(ts - 1e-4) / tau))) < 1e-6 * V
    en = tr.energy()
    assert en["delta_stored"] == pytest.approx(0.5 * L * i[-1] ** 2, rel=1e-6)
    assert en["relative"] < 1e-6


def _rlc_vc(R, L, C, t):
    """The capacitor's voltage of a series RLC after a unit step from rest."""
    a, w0 = R / (2 * L), 1.0 / math.sqrt(L * C)
    if R == 2.0 * math.sqrt(L / C):
        return 1.0 - np.exp(-a * t) * (1.0 + a * t)
    if a < w0:
        wd = math.sqrt(w0 * w0 - a * a)
        return 1.0 - np.exp(-a * t) * (np.cos(wd * t) + a / wd * np.sin(wd * t))
    s1, s2 = -a + math.sqrt(a * a - w0 * w0), -a - math.sqrt(a * a - w0 * w0)
    return 1.0 - (s2 * np.exp(s1 * t) - s1 * np.exp(s2 * t)) / (s2 - s1)


@pytest.mark.parametrize("R", [10.0, 2.0 * math.sqrt(1e-3 / 1e-6), 500.0], ids=["under", "critical", "over"])
def test_rlc_ring_against_the_closed_form(R):
    L, C = 1e-3, 1e-6
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", K.Step(0.0, 0.0, 1.0)), K.Resistor("R1", "in", "a", R),
          K.Inductor("L1", "a", "b", L), K.Capacitor("C1", "b", "0", C))
    ts = np.linspace(2.5e-5, 6e-4, 24)
    tr = c.transient(6e-4, t_points=ts, reltol=1e-10, vabstol=1e-13, iabstol=1e-15)
    out = _check_run(tr).run()
    assert np.max(np.abs(out["v"]["b"] - _rlc_vc(R, L, C, ts))) < 1e-6   # relative to the step's amplitude 1 V
    assert tr.energy()["relative"] < 1e-6


def test_trbdf2_is_second_order():
    """Fixed steps h, h/2, h/4 on the under-damped RLC: the error falls 4 times per halving (EX3 design §2.9)."""
    L, C, R = 1e-3, 1e-6, 10.0
    ts = np.array([1e-4, 2e-4, 3e-4, 4e-4])
    errs = []
    for h in (1e-6, 5e-7, 2.5e-7):
        c = K.Circuit()
        c.add(K.VSource("V1", "in", "0", K.Step(0.0, 0.0, 1.0)), K.Resistor("R1", "in", "a", R),
              K.Inductor("L1", "a", "b", L), K.Capacitor("C1", "b", "0", C))
        tr = c.transient(4e-4, h_fixed=h, t_points=ts)
        out = _check_run(tr).run()
        errs.append(np.max(np.abs(out["v"]["b"] - _rlc_vc(R, L, C, ts))))
    assert 3.7 < errs[0] / errs[1] < 4.3 and 3.7 < errs[1] / errs[2] < 4.3, errs


def test_error_estimate_is_asymptotically_correct():
    """Hosea & Shampine (1996) §6: est = h Σ(b̂ − b) q̇ is asymptotically correct, and so is the filtered Est: one
    step of the RLC from rest against the exact solution, Est/(true local error) → 1 as h → 0."""
    L, C, R = 1e-3, 1e-6, 10.0
    ratios = []
    for h in (4e-6, 1e-6, 2.5e-7):
        c = K.Circuit()
        c.add(K.VSource("V1", "in", "0", K.Sine(2e3, peak=1.0)), K.Resistor("R1", "in", "a", R),
              K.Inductor("L1", "a", "b", L), K.Capacitor("C1", "b", "0", C))
        tr = c.transient(1e-3, reltol=1e-6)
        tr._step(h, False)
        x1, est = tr._last_x1, tr.last_est
        # the exact solution by the matrix exponential of the state equations (v_C, i_L), forced by the sine
        A = np.array([[0.0, 1.0 / C], [-1.0 / L, -R / L]])
        w = 2.0 * math.pi * 2e3
        Ab = np.zeros((4, 4))
        Ab[:2, :2] = A
        Ab[1, 2] = 1.0 / L
        Ab[2, 3], Ab[3, 2] = w, -w
        y = expm(Ab * h) @ np.array([0.0, 0.0, 0.0, 1.0])    # (v_C, i_L, sin, cos)
        k = c.node("b")
        ratios.append(est[k] / (y[0] - x1[k]))
    assert abs(ratios[-1] - 1.0) < 0.01, ratios
    assert abs(ratios[-1] - 1.0) < abs(ratios[0] - 1.0)


class _NonlinearCap(K.Element):
    """q(v) = C0 v + C3 v³ between a and b (a charge function, as a MOSFET's Coss(v) enters)."""

    linear = False

    def __init__(self, name, a, b, c0, c3):
        super().__init__(name, a, b)
        self.c0, self.c3 = c0, c3

    def evaluate(self, x, t, ctx):
        v = x[0] - x[1]
        q = self.c0 * v + self.c3 * v ** 3
        dq = self.c0 + 3 * self.c3 * v * v
        return np.array([q, -q]), np.zeros(2), dq * np.array([[1.0, -1.0], [-1.0, 1.0]]), np.zeros((2, 2))

    def stored(self, x):
        v = x[0] - x[1]
        return 0.5 * self.c0 * v * v + 0.75 * self.c3 * v ** 4

    def links(self):
        return {"dc": [], "short": [], "vsrc": [], "cap": [(0, 1)], "any": [(0, 1)]}


def test_nonlinear_capacitance_conserves_charge_exactly():
    """A constant current into q(v): q(v(t)) = I t at every step whatever the step (charge form), and the energy
    delivered equals ∫v dq."""
    I, c0, c3 = 2e-3, 1e-9, 2e-11
    c = K.Circuit()
    c.add(K.ISource("I1", "0", "n", I), _NonlinearCap("Cn", "n", "0", c0, c3), K.Resistor("Rbig", "n", "0", 1e15))
    tr = c.transient(1e-5, start="zero", reltol=1e-6)
    out = _check_run(tr).run()
    v = out["v"]["n"]
    q = c0 * v + c3 * v ** 3
    leak = np.concatenate([[0.0], np.cumsum(0.5 * (v[1:] / 1e15 + v[:-1] / 1e15) * np.diff(out["t"]))])
    assert np.max(np.abs(q + leak - I * out["t"])) < 1e-12 * I * 1e-5
    vend = v[-1]
    assert tr.energy()["elements"]["Cn"]["stored_end"] == pytest.approx(0.5 * c0 * vend ** 2 + 0.75 * c3 * vend ** 4)


def test_coupled_windings_against_the_matrix_exponential():
    """A transformer (L1, L2, K = 0.95) driven through R1 by a step, its secondary into R2: the currents against
    exp(A t) of the state equations M di/dt = −R i + (V, 0)."""
    L1, L2, Kc, R1, R2, V = 1e-3, 4e-3, 0.95, 5.0, 20.0, 2.0
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", K.Step(0.0, 0.0, V)), K.Resistor("R1", "in", "p", R1),
          K.Coupled("T1", [("p", "0"), ("s", "0")], [L1, L2], Kc), K.Resistor("R2", "s", "0", R2))
    ts = np.linspace(2e-5, 1e-3, 15)
    tr = c.transient(1e-3, t_points=ts, reltol=1e-10, iabstol=1e-15)
    out = _check_run(tr).run()
    M = np.array([[L1, Kc * math.sqrt(L1 * L2)], [Kc * math.sqrt(L1 * L2), L2]])
    Rm = np.diag([R1, R2])
    A = -np.linalg.solve(M, Rm)
    b = np.linalg.solve(M, np.array([V, 0.0]))
    i_inf = np.linalg.solve(Rm, np.array([V, 0.0]))
    ref = np.array([i_inf - expm(A * t) @ i_inf for t in ts])
    del b
    got = np.stack([out["x"][:, c.node("T1.i1")], out["x"][:, c.node("T1.i2")]], axis=1)
    assert np.max(np.abs(got - ref)) < 1e-6 * V / R1
    assert np.allclose(out["i"]["T1"][:, 0], got[:, 0], rtol=0, atol=1e-12)
    assert tr.energy()["relative"] < 1e-6


# --------------------------------------------------------------------------------------------- DC: exact solutions
def _exact_nodal(nodes, resistors, vsrc):
    """Node voltages by Gaussian elimination in rationals: resistors (a, b, R as Fraction), one source (node, V)."""
    idx = {n: i for i, n in enumerate(nodes)}
    n = len(nodes)
    A = [[Fraction(0)] * n for _ in range(n)]
    b = [Fraction(0)] * n
    for a_, b_, R in resistors:
        g = 1 / R
        for p, q_ in ((a_, b_), (b_, a_)):
            if p in idx:
                A[idx[p]][idx[p]] += g
                if q_ in idx:
                    A[idx[p]][idx[q_]] -= g
    sn, sv = vsrc
    k = idx[sn]
    A[k] = [Fraction(0)] * n
    A[k][k] = Fraction(1)
    b[k] = sv
    for col in range(n):   # elimination with exact pivots
        piv = next(r for r in range(col, n) if A[r][col] != 0)
        A[col], A[piv] = A[piv], A[col]
        b[col], b[piv] = b[piv], b[col]
        for r in range(n):
            if r != col and A[r][col] != 0:
                f = A[r][col] / A[col][col]
                A[r] = [x - f * y for x, y in zip(A[r], A[col])]
                b[r] -= f * b[col]
    return {nd: b[idx[nd]] / A[idx[nd]][idx[nd]] for nd in nodes}


def test_resistor_ladder_of_50_nodes_against_the_exact_rational_solution():
    rng = np.random.default_rng(7)
    vals = [Fraction(int(v)) for v in rng.integers(1, 1000, size=100)]
    c = K.Circuit()
    c.add(K.VSource("V", "n0", "0", 7.0))
    res = []
    for k in range(50):
        rs, rp = vals[2 * k], vals[2 * k + 1]
        c.add(K.Resistor(f"Rs{k}", f"n{k}", f"n{k + 1}", float(rs)), K.Resistor(f"Rp{k}", f"n{k + 1}", "0", float(rp)))
        res += [(f"n{k}", f"n{k + 1}", rs), (f"n{k + 1}", "0", rp)]
    d = c.dc()
    ex = _exact_nodal([f"n{k}" for k in range(51)], res, ("n0", Fraction(7)))
    vmax = max(abs(float(v)) for v in ex.values())
    assert max(abs(d["v"][n] - float(v)) for n, v in ex.items()) < 1e-12 * vmax
    assert d["tellegen"] < 1e-12 and d["iterations"] == 1


def test_wheatstone_bridge_off_balance_against_the_exact_solution():
    c = K.Circuit()
    Rs = {"R1": ("top", "a", 100), "R2": ("top", "b", 220), "R3": ("a", "0", 330), "R4": ("b", "0", 470),
          "Rg": ("a", "b", 51)}
    c.add(K.VSource("V", "top", "0", 12.0))
    for nm, (a, b, r) in Rs.items():
        c.add(K.Resistor(nm, a, b, float(r)))
    d = c.dc()
    ex = _exact_nodal(["top", "a", "b"], [(a, b, Fraction(r)) for a, b, r in Rs.values()], ("top", Fraction(12)))
    assert max(abs(d["v"][n] - float(v)) for n, v in ex.items()) < 1e-12 * 12.0
    ig = float((ex["a"] - ex["b"]) / 51)
    assert d["i"]["Rg"] == pytest.approx(ig, rel=1e-12)
    assert d["tellegen"] < 1e-12


IS, N_D, RS = 1.43733e-8, 1.80829, 0.0414712   # Vishay's 1N4007 model file (IS, N, RS), as the design quotes it


@pytest.mark.parametrize("V", [0.3, 0.7, 5.0, 50.0, -5.0])
def test_diode_and_resistor_at_dc_against_lambert_w(V):
    """V = I R + N V_t ln(1 + I/I_S) solved exactly: I = (N V_t/R) W((I_S R/(N V_t)) e^((V + I_S R)/(N V_t))) − I_S
    (EX3 design §2.9, 1e-9 relative in I), with junction limiting from a start at 0 V."""
    R = 1000.0 + RS
    c = K.Circuit()
    c.add(K.VSource("V", "in", "0", V), K.Resistor("R", "in", "a", 1000.0), K.Resistor("RS", "a", "k", RS),
          ShockleyDiode("D", "k", "0", IS, N_D, 300.15))
    d = c.dc()
    nvt = c["D"].nvt
    arg = (V + IS * R) / nvt
    if arg < 700:
        I = nvt / R * float(lambertw(IS * R / nvt * math.exp(arg)).real) - IS
    else:   # W(e^y) for large y: y − ln y + ..., refined by Newton on w + ln w = y
        y = arg + math.log(IS * R / nvt)
        w = y - math.log(y)
        for _ in range(6):
            w -= (w + math.log(w) - y) / (1.0 + 1.0 / w)
        I = nvt / R * w - IS
    assert d["i"]["D"] == pytest.approx(I, rel=1e-9, abs=1e-9 * IS)
    # reverse bias: 14 nA through RS = 0.04 Ω at a potential of 5 V, where one unit in the last place of 5 V is
    # 2·10⁻¹⁴ A through RS: Tellegen's sum is at that rounding floor (1.5·10⁻⁶ of the powers), not a solver's error
    assert d["tellegen"] < (1e-9 if V > 0 else 1e-5)


def test_pnjlim_follows_nagel():
    """Nagel (1975) §5.6: above V_crit the iterate is V_old + V_t ln(1 + ΔV/V_t) while positive, else V_crit;
    eq. (5.23) V_crit = V_t ln(V_t/(I_S √2))."""
    vt, i_s = 0.04, 1e-14
    vc = K.v_crit(vt, i_s)
    assert vc == pytest.approx(vt * math.log(vt / (i_s * math.sqrt(2.0))), rel=1e-15)
    v, lim = K.pnjlim(5.0, 0.6, vt, vc)
    assert lim and v == pytest.approx(0.6 + vt * math.log(1.0 + 4.4 / vt), rel=1e-15)
    v, lim = K.pnjlim(0.3, 0.2, vt, vc)          # below V_crit: unchanged
    assert not lim and v == 0.3
    v, lim = K.pnjlim(vc + 0.01, -50.0, vt, vc)  # the linearised current is negative: V_crit
    assert lim and v == vc


def test_half_wave_rectifier_against_an_independent_integration():
    """9 V RMS, 50 Hz, a 1 Ω source, the 1N4007's (IS, N, RS), 100 µF ∥ 1 kΩ, from rest: v_C over the fifth period
    against scipy's LSODA on the same equation with the diode by Lambert's W (the method of ``ex3e_devices.py``),
    1e-4 relative (EX3 design §2.9)."""
    Cv, T_K = 100e-6, 300.15
    c = K.Circuit()
    c.add(K.VSource("V", "s", "0", K.Sine(50.0, rms=9.0), r_out=1.0), K.Resistor("RS", "s", "k", RS),
          ShockleyDiode("D", "k", "out", IS, N_D, T_K), K.Capacitor("C", "out", "0", Cv),
          K.Resistor("RL", "out", "0", 1000.0))
    ts = np.linspace(0.08, 0.1, 501)
    tr = c.transient(0.1, start="zero", t_points=ts, reltol=1e-8, vabstol=1e-11, iabstol=1e-14)
    out = _check_run(tr).run()
    nvt = N_D * KC.k * T_K / KC.e

    def i_diode(v):   # the diode with RS at total voltage v (Lambert W)
        a, x = IS * RS / nvt, (v + IS * RS) / nvt
        return nvt / RS * float(lambertw(a * math.exp(min(x, 700.0))).real) - IS

    def rhs(t, y):
        vs, vc = 9.0 * math.sqrt(2.0) * math.sin(2.0 * math.pi * 50.0 * t), y[0]
        if vs - vc <= 0:
            idd = i_diode(vs - vc)
        else:   # with the 1 Ω source: i = i_d(vs − vc − i·1 Ω), bisection
            lo, hi = -1e-6, (vs - vc) + 1e-9
            for _ in range(80):
                mid = 0.5 * (lo + hi)
                lo, hi = (mid, hi) if i_diode(vs - vc - mid) > mid else (lo, mid)
            idd = 0.5 * (lo + hi)
        return [(idd - vc / 1000.0) / Cv]

    sol = solve_ivp(rhs, (0.0, 0.1), [0.0], method="LSODA", rtol=1e-10, atol=1e-12, max_step=2e-5, dense_output=True)
    ref = sol.sol(ts)[0]
    assert np.max(np.abs(out["v"]["out"] - ref)) < 1e-4 * np.max(np.abs(ref))
    assert tr.energy()["relative"] < 1e-5


def test_rectifier_steady_state_reproduces_the_design_numbers():
    """The periodic steady state of the same rectifier (100 µF) against ``ex3e_devices.txt`` (C): «mean 11.0572 V,
    ripple p-p 1958.16 mV ... max 12.0316 V, RMS 11.0727 V» (the design's 1.8–2.0 s from rest; the engine's
    periodic state agrees to every printed digit at reltol 1e-8, 4001 samples: ``sources/explore_EX3_electricity_
    2026-11-29`` and this step's notes). Here at reltol 1e-7 and 4001 samples of the period."""
    c = K.Circuit()
    c.add(K.VSource("V", "s", "0", K.Sine(50.0, rms=9.0), r_out=1.0), K.Resistor("RS", "s", "k", RS),
          ShockleyDiode("D", "k", "out", IS, N_D, 300.15), K.Capacitor("C", "out", "0", 100e-6),
          K.Resistor("RL", "out", "0", 1000.0))
    r = c.periodic(0.02, tol=1e-5, t_points=4001, start="zero", reltol=1e-7)
    v = r["last"]["v"]["out"][:-1]
    assert v.mean() == pytest.approx(11.0572, abs=6e-5)
    assert (v.max() - v.min()) * 1e3 == pytest.approx(1958.16, abs=0.06)
    assert v.max() == pytest.approx(12.0316, abs=6e-5)
    assert math.sqrt(np.mean(v * v)) == pytest.approx(11.0727, abs=6e-5)
    assert r["run"].tellegen < TELLEGEN


# --------------------------------------------------------------------------------------------- breakpoints, PSS
def test_pwm_edges_are_landed_and_the_periodic_state_matches_the_closed_form():
    """An RC filter driven by pulses (10 kHz, duty 0.3, 0/1 V): every edge is a step's end, and the periodic steady
    state at the rising edge is v_lo = (1 − e^(−t_on/τ)) e^(−t_off/τ) / (1 − e^(−T/τ))."""
    R, C, f, duty = 1e3, 47e-9, 1e4, 0.3
    tau, T_ = R * C, 1.0 / f
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", K.PWM(f, duty)), K.Resistor("R1", "in", "out", R), K.Capacitor("C1", "out", "0", C))
    tr = c.transient(3 * T_, reltol=1e-8)
    out = _check_run(tr).run()
    for k in range(3):
        for e in (k * T_, (k + duty) * T_):
            if 0 < e < 3 * T_:
                assert np.any(out["t"] == c["V1"].w.next_break(e - 1e-3 * T_)), e
    r = c.periodic(T_, tol=1e-9, reltol=1e-10, vabstol=1e-13)
    ton, toff = duty * T_, (1 - duty) * T_
    v_lo = (1 - math.exp(-ton / tau)) * math.exp(-toff / tau) / (1 - math.exp(-T_ / tau))
    v_hi = 1 - (1 - v_lo) * math.exp(-ton / tau)
    assert r["x0"][c.node("out")] == pytest.approx(v_lo, abs=1e-7)
    last = r["last"]
    k_hi = np.argmin(np.abs(last["t"] - (r["t0"] + ton)))
    assert last["v"]["out"][k_hi] == pytest.approx(v_hi, abs=1e-7)
    assert r["residual"] <= 1e-9
    r2 = c.periodic(T_, tol=1e-7, method="run", max_periods=400, reltol=1e-9)
    assert r2["x0"][c.node("out")] == pytest.approx(v_lo, abs=1e-6)


def test_switch_closing_and_opening_on_an_inductor():
    """A switch closes at 1 ms (the RL current rises from 0) and opens at 3 ms into r_off: the inductor's current is
    continuous and the switch's voltage jumps to i (r_off + R) at once (consistent re-initialisation)."""
    V, R, L, r_on, r_off = 10.0, 100.0, 0.1, 1e-3, 1e4
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", V), K.Switch("S1", "in", "a", r_on=r_on, r_off=r_off,
                                                   schedule=[(1e-3, True), (3e-3, False)]),
          K.Resistor("R1", "a", "b", R), K.Inductor("L1", "b", "0", L))
    tr = c.transient(3.2e-3, start="zero", reltol=1e-10, iabstol=1e-15)
    out = _check_run(tr).run()
    t, iL = out["t"], out["x"][:, c.node("L1.i")]
    Ro, Rt = R + r_off, R + r_on
    sel = t <= 1e-3
    assert np.max(np.abs(iL[sel] - V / Ro * (1 - np.exp(-t[sel] * Ro / L)))) < 1e-7 * V / R
    i1 = V / Ro * (1 - math.exp(-1e-3 * Ro / L))
    sel = (t > 1e-3) & (t <= 3e-3)
    assert np.max(np.abs(iL[sel] - (V / Rt + (i1 - V / Rt) * np.exp(-(t[sel] - 1e-3) * Rt / L)))) < 1e-7 * V / R
    k = int(np.flatnonzero(t == 3e-3)[-1])
    i3 = V / Rt + (i1 - V / Rt) * math.exp(-2e-3 * Rt / L)
    assert iL[k] == pytest.approx(i3, rel=1e-7)
    # the step after the opening starts from the same current, with the switch now in r_off: v_switch = i (r_off) at once
    assert out["v"]["in"][k + 1] - out["v"]["a"][k + 1] == pytest.approx(
        r_off * (V / Ro + (i3 - V / Ro) * math.exp(-(t[k + 1] - 3e-3) * Ro / L)), rel=1e-6)
    sel = t > 3e-3
    tt = t[sel] - 3e-3
    iref = V / Ro + (i3 - V / Ro) * np.exp(-tt * Ro / L)
    assert np.max(np.abs(iL[sel] - iref)) < 1e-7 * i3
    assert tr.energy()["relative"] < 1e-6


def test_fuse_melts_at_its_i2t():
    """A constant current I = V/(R + r): the fuse melts when I² t = I²t (an event located to 1e-9 of the step)."""
    V, R, r, i2t, r_open = 1.0, 0.9, 0.1, 2e-4, 1e6
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", K.Step(0.0, 0.0, V)), K.Resistor("R1", "in", "a", R),
          K.Fuse("F1", "a", "0", r=r, i2t=i2t, r_open=r_open))
    tr = c.transient(1e-3, reltol=1e-9)
    out = _check_run(tr).run()
    I = V / (R + r)
    assert len(out["events"]) == 1 and out["events"][0]["kind"] == "blown"
    assert out["events"][0]["t"] == pytest.approx(i2t / I ** 2, rel=1e-8)
    assert c["F1"].blown
    assert out["i"]["F1"][-1] == pytest.approx(V / (R + r_open), rel=1e-9)


def test_supply_current_limit_charges_a_capacitor_at_constant_current():
    """A supply of 10 V limited to 0.1 A into 100 µF: v = I t / C until v reaches 10 V − I·R_series, then the
    constant-voltage branch; at DC on a small load the limit holds (i = 0.1 A, v = 0.1 A × 20 Ω)."""
    c = K.Circuit()
    c.add(K.VSource("P", "out", "0", 10.0, i_limit=0.1), K.Resistor("Rl", "out", "0", 20.0))
    d = c.dc()
    assert d["x"][c.node("P.i")] == pytest.approx(0.1, rel=1e-12) and d["v"]["out"] == pytest.approx(2.0, rel=1e-12)
    assert d["tellegen"] < 1e-12
    assert c["P"].mode(np.array([2.0, 0.0, 0.1]), 0.0) == "cc"
    c = K.Circuit()
    c.add(K.VSource("P", "in", "0", K.Step(0.0, 0.0, 10.0), i_limit=0.1), K.Resistor("Rs", "in", "out", 1.0),
          K.Capacitor("C1", "out", "0", 100e-6))
    ts = np.array([2e-3, 5e-3, 9e-3])
    out = _check_run(c.transient(9e-3, t_points=ts, reltol=1e-9)).run()
    assert np.max(np.abs(out["v"]["out"] - 0.1 * ts / 100e-6)) < 1e-6


def test_chunks_and_actions():
    """Advancing in chunks gives the run's points; an action between chunks acts at the current time."""
    def build():
        c = K.Circuit()
        c.add(K.VSource("V1", "in", "0", 1.0), K.Switch("S", "in", "a", r_on=1.0, r_off=math.inf),
              K.Resistor("R", "a", "b", 99.0), K.Capacitor("C", "b", "0", 1e-6))
        return c
    ts = np.linspace(1e-5, 1e-3, 100)
    c1 = build()
    tr1 = c1.transient(1e-3, t_points=ts, start="zero", reltol=1e-8, events=[(5e-4, lambda c: c["S"].set(True))])
    a = _check_run(tr1).run()
    c2 = build()
    tr2 = c2.transient(1e-3, t_points=ts, start="zero", reltol=1e-8)
    p1 = tr2.advance(5e-4)
    tr2.act(lambda c: c["S"].set(True))
    p2 = tr2.advance(1e-3)
    assert tr2.tellegen < TELLEGEN
    assert np.array_equal(np.concatenate([p1["t"], p2["t"]]), a["t"])
    assert np.allclose(np.concatenate([p1["v"]["b"], p2["v"]["b"]]), a["v"]["b"], rtol=0, atol=1e-12)
    sel = a["t"] > 5e-4
    assert np.max(np.abs(a["v"]["b"][sel] - (1 - np.exp(-(a["t"][sel] - 5e-4) / 1e-4)))) < 1e-6
    assert np.all(a["v"]["b"][~sel] == 0.0)


def test_isource_and_wire_conventions():
    c = K.Circuit()
    rho, alpha, length, area = 1.7241e-8, 0.00393, 2.0, 1e-6   # copper's NBS values, as the design quotes them
    w = K.Wire("W", "b", "0", length=length, area=area, resistivity=rho, alpha=alpha, temperature_K=353.15)
    c.add(K.ISource("I1", "0", "b", 2.0), w)
    d = c.dc()
    Rw = rho * (1 + alpha * 60.0) * length / area
    assert w.R == pytest.approx(Rw, rel=1e-15)
    assert d["v"]["b"] == pytest.approx(2.0 * Rw, rel=1e-12)    # I leaves node 0 through the source into b
    assert d["i"]["W"] == pytest.approx(2.0, rel=1e-12)
    assert d["p"]["I1"] == pytest.approx(-4.0 * Rw, rel=1e-12)  # the source delivers
    assert d["tellegen"] < 1e-12


# --------------------------------------------------------------------------------------------- refusals
class _NoSolution(K.Element):
    linear = False

    def evaluate(self, x, t, ctx):
        v = min(x[0] - x[1], 50.0)
        i, g = math.exp(v) + 1.0, math.exp(v)      # never zero: alone on a node, no operating point
        return np.zeros(2), np.array([i, -i]), np.zeros((2, 2)), np.array([[g, -g], [-g, g]])


class _BlowsUp(K.Element):
    linear = False

    def evaluate(self, x, t, ctx):
        v = x[0] - x[1]
        g = 1.0 if t < 1e-4 else math.nan
        return np.zeros(2), np.array([g * v, -g * v]), np.zeros((2, 2)), g * np.array([[1.0, -1.0], [-1.0, 1.0]])


def test_refusal_codes(ru):
    c = K.Circuit()
    c.add(K.VSource("V", "a", "0", 1.0, r_out=1.0), K.Capacitor("C1", "a", "m", 1e-6),
          K.Capacitor("C2", "m", "0", 1e-6))
    e = _raises("circuit.floating_node", c.dc)
    assert e.data["nodes"] == ["m"]
    assert "m" in ru(e.args[0]) and ru(e.args[0]) != str(e.args[0])
    c.transient(1e-6, start="zero").run()            # in time the series capacitors are fine
    c = K.Circuit()
    c.add(K.ISource("I", "0", "a", 1.0), K.Resistor("R", "b", "0", 1.0), K.Capacitor("C", "a", "c", 1e-9))
    _raises("circuit.floating_node", c.transient, 1e-6, start="zero")
    c = K.Circuit()
    c.add(K.VSource("V1", "a", "0", 1.0), K.VSource("V2", "a", "0", 2.0), K.Resistor("R", "a", "0", 1.0))
    _raises("circuit.loop_of_sources", c.dc)
    c = K.Circuit()
    c.add(K.VSource("V1", "a", "0", 1.0), K.Inductor("L", "a", "0", 1e-3), K.Resistor("R", "a", "0", 1.0))
    _raises("circuit.loop_of_sources", c.dc)
    c = K.Circuit()
    c.add(K.VSource("V1", "a", "0", K.Step(1e-6, 0, 1)), K.Capacitor("C", "a", "0", 1e-6))
    _raises("circuit.loop_of_sources", c.transient, 1e-5)
    _raises("circuit.bad_element", K.Resistor, "R", "a", "b", 0.0)
    _raises("circuit.bad_element", K.Capacitor, "C", "a", "b", -1e-6)
    _raises("circuit.bad_element", K.Coupled, "T", [("a", "0"), ("b", "0")], [1e-3, 1e-3], 1.0)
    _raises("circuit.bad_element", K.Sine, 50.0, peak=1.0, rms=1.0)
    _raises("circuit.bad_element", K.PWM, 1e3, 0.5, dead=6e-4)
    c = K.Circuit()
    c.add(K.Resistor("R", "a", "0", 1.0))
    _raises("circuit.bad_element", c.add, K.Resistor("R", "a", "0", 2.0))
    c = K.Circuit()
    c.add(K.VSource("V", "a", "0", 1.0), K.Resistor("R", "a", "0", 1.0), _NoSolution("X", "b", "0"))
    _raises("circuit.no_dc", c.dc)
    c = K.Circuit()
    c.add(K.VSource("V", "a", "0", 1.0), K.Resistor("R", "a", "b", 1.0), _BlowsUp("X", "b", "0"))
    # no step converges past 1e-4 s, even after the stall's re-initialisation there: ``circuit.stall`` (review
    # EX3-circuits E5; it was the generic ``circuit.step_too_small``, which stays for a run that cannot stall-restart)
    _raises("circuit.stall", lambda: c.transient(1e-3).run())
    _raises("circuit.step_too_small", lambda: c.transient(1e-3, h_fixed=None, grid=[5e-5, 2e-4, 1e-3]).run())
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", K.Sine(50.0, peak=1.0)), K.Resistor("R", "in", "o", 1e3),
          K.Capacitor("C", "o", "0", 1e-3))
    _raises("circuit.no_convergence", c.periodic, 0.02, method="run", max_periods=3, tol=1e-12)


# --------------------------------------------------------------------------------------------- E-C2 (2026-12-04)
def test_no_sliver_step_after_a_reported_sample():
    """[error in earlier] ``advance(t)`` with t 2.7e-15 s past the last accepted time (a frame time computed another
    way) took a 2.7e-15 s step whose q̇ = Δq/h was rounding noise: the capacitor's current 0 and the per-point
    Tellegen residual 0.95 (step F-S). Now a target or a stop within 1e-13·|t| is reached without a step; a reported
    time reached that way is still reported."""
    def build():
        c = K.Circuit()
        c.add(K.VSource("V1", "in", "0", K.Step(0.0, 0.0, 5.0)), K.Resistor("R1", "in", "out", 1e3),
              K.Capacitor("C1", "out", "0", 1e-3))
        return c
    tr = build().transient(5.0, reltol=1e-6)
    a = tr.advance(3.0)
    b = tr.advance(3.0 + 2.7e-15)
    tell = np.concatenate([a["tellegen"], b["tellegen"]])
    assert np.max(tell) < 1e-9                  # was 0.950 (the sliver's point)
    assert np.min(np.diff(tr.step_times)) > 1e-13 * 3.0
    assert tr.t == 3.0 + 2.7e-15 and tr.stats["snapped"] == 1
    c = tr.advance(5.0)
    assert np.max(c["tellegen"]) < 1e-9 and tr.done
    # reported times a few units in the last place apart from the steps' own times are still reported
    ts = np.array([1.0, 1.0 + 3e-15, 2.0])
    tr2 = build().transient(2.0, t_points=ts, reltol=1e-6)
    out = tr2.run()
    assert np.array_equal(out["t"], ts) and np.max(out["tellegen"]) < 1e-9


def test_nothing_between_two_targets_within_the_time_floor_is_lost():
    """[error in earlier] (review circuit-newton, the twelfth round) Two targets of ``advance`` within 10⁻¹³ t of each
    other, a source's step, an action and a reported point between them or at the second: the time moved on to the
    second at once, the action was never done and the point never given."""
    done = []

    def act(c):
        done.append(1)
    c = K.Circuit()
    c.add(K.VSource("S", "s", "0", K.Step(1.0, 0.0, 5.0)), K.Resistor("R", "s", "a", 50.0), K.Capacitor("C", "a", "0", 1e-9))
    p = 1.0 + 1e-7
    tr = c.transient(1.0 + 2e-7, t0=1.0 - 1e-7, start="dc", events=[(1.0, act)], t_points=[p, 1.0 + 2e-7])
    points = [t for u in (1.0 - 5e-14, 1.0 + 1e-14, p - 5e-14, p, 1.0 + 2e-7) for t in tr.advance(u)["t"]]
    assert done == [1] and points == [p, 1.0 + 2e-7], (done, points)
    assert tr.x[c.unknowns.index("a")] == pytest.approx(5.0 * (1.0 - math.exp(-4.0)), rel=1e-4)


def _tt_rectifier(error_norm, reltol=1e-7):
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", K.Sine(50.0, rms=9.0), r_out=1.0), K.Resistor("RS", "in", "k", RS),
          ShockleyDiode("D1", "k", "out", IS, N_D, 300.15, tt=TT_D), K.Capacitor("C1", "out", "0", 470e-6),
          K.Resistor("RL", "out", "0", 1000.0))
    ts = np.linspace(3e-3, 6e-3, 61)
    tr = c.transient(6e-3, start="zero", t_points=ts, reltol=reltol, error_norm=error_norm)
    return tr, tr.run(), ts


TT_D = 4.10886e-6   # the 1N4007's transit time TT in Vishay's model file, as the design quotes it


def test_error_norm_of_the_states_keeps_their_accuracy_with_far_fewer_steps():
    """With the diffusion charge TT·I the turn-on's algebraic currents (the source's, held to iabstol 1e-12 A while
    they are small) made the error test take ~1500 steps per ms (step E-D). ``error_norm="states"`` leaves out the
    unknowns no charge or flux depends on (as IDA's suppressalg): v_out against a Radau integration of the same
    circuit's two states (v_d = v_k − v_out, v_out) stays within 2e-6 of its peak, with ≥ 3 times fewer steps."""
    nvt = N_D * KC.k * 300.15 / KC.e

    def rhs(t, y):
        vd, vo = y
        V = 9.0 * math.sqrt(2.0) * math.sin(2.0 * math.pi * 50.0 * t)
        i_s = (V - vd - vo) / (1.0 + RS)
        e = math.exp(vd / nvt)
        return [(i_s - IS * (e - 1.0)) / (TT_D * IS * e / nvt), (i_s - vo / 1000.0) / 470e-6]

    def jac(t, y):
        vd, vo = y
        V = 9.0 * math.sqrt(2.0) * math.sin(2.0 * math.pi * 50.0 * t)
        i_s = (V - vd - vo) / (1.0 + RS)
        e = math.exp(vd / nvt)
        cd = TT_D * IS * e / nvt
        num = i_s - IS * (e - 1.0)
        d_vd = (-1.0 / (1.0 + RS) - IS * e / nvt) / cd - num / cd / nvt
        return [[d_vd, -1.0 / (1.0 + RS) / cd], [-1.0 / (1.0 + RS) / 470e-6, (-1.0 / (1.0 + RS) - 1e-3) / 470e-6]]

    ts = np.linspace(3e-3, 6e-3, 61)
    ref = solve_ivp(rhs, (0.0, 6e-3), [0.0, 0.0], method="Radau", jac=jac, rtol=1e-11, atol=1e-13, t_eval=ts).y[1]
    tr_all, out_all, _ = _tt_rectifier("all")
    tr_st, out_st, _ = _tt_rectifier("states")
    peak = np.max(np.abs(ref))
    assert np.max(np.abs(out_st["v"]["out"] - ref)) < 2e-6 * peak
    assert np.max(np.abs(out_all["v"]["out"] - ref)) < 2e-6 * peak
    assert tr_st.stats["steps"] * 3 < tr_all.stats["steps"], (tr_st.stats, tr_all.stats)
    assert tr_st.tellegen < TELLEGEN and tr_all.tellegen < TELLEGEN


def test_factored_solver_matches_the_dense_one_and_reuses_its_factorisation():
    """A 6-section RC ladder into the diode and a capacitor: the factored solve (the linear part's LU reused while h
    and the linear matrices hold; the diode by Woodbury's identity; automatic from ``FACTORED_MIN_N`` unknowns,
    forced here) gives the dense solve's result to the integration tolerance, with fewer factorisations than steps."""
    def build():
        c = K.Circuit()
        c.add(K.VSource("V1", "n0", "0", K.Sine(1e3, peak=5.0), r_out=10.0))
        for k in range(6):
            c.add(K.Resistor(f"R{k}", f"n{k}", f"n{k + 1}", 20.0), K.Capacitor(f"C{k}", f"n{k + 1}", "0", 1e-8))
        c.add(ShockleyDiode("D1", "n6", "out", IS, N_D, 300.15), K.Capacitor("Co", "out", "0", 1e-6),
              K.Resistor("RL", "out", "0", 1e4))
        return c
    ts = np.linspace(1e-4, 1e-3, 10)
    res = {}
    for solver in ("dense", "factored"):
        c = build()
        tr = c.transient(1e-3, start="zero", t_points=ts, reltol=1e-7, solver=solver)
        res[solver] = (tr, tr.run())
    (td, od), (tf, of) = res["dense"], res["factored"]
    assert np.max(np.abs(of["v"]["out"] - od["v"]["out"])) < 2e-6 * np.max(np.abs(od["v"]["out"]))
    assert np.max(np.abs(of["v"]["n3"] - od["v"]["n3"])) < 2e-6 * 5.0
    assert tf.stats["factorisations"] < tf.stats["steps"] / 2
    assert td.stats["factorisations"] == 0
    assert tf.tellegen < TELLEGEN and tf.energy()["relative"] < 1e-5


# --- review EX3-circuits (2026-12-06): E1, E3, E4, E11 -----------------------------------------------------------------
@pytest.mark.parametrize("norm", ["all", "states"])
def test_a_diode_without_charges_cannot_skip_a_conduction_interval(norm):
    """[error in earlier] (review EX3-circuits E1) a diode without junction charges (this test's Shockley junction) on
    an ideal 9 V rms, 50 Hz source into 470 µF ∥ 1 kΩ, reported only every 20 ms: the source's node and current are
    algebraic and the diode blocks at both ends of a long step, so even the ``"all"`` norm took steps across whole
    charging pulses (v_out 10.25 V at 80 ms instead of 11.65 V). The sources' test resolves the sine between the
    stages: v_out at 20, 40, 60, 80 ms against Radau on dv/dt = (I(v_s − v) − v/R)/C within 1e-5 of its peak."""
    nvt = N_D * KC.k * 300.15 / KC.e
    C, RL = 470e-6, 1000.0

    def rhs(t, y):
        vs = 9.0 * math.sqrt(2.0) * math.sin(2.0 * math.pi * 50.0 * t)
        return [(IS * math.expm1(min((vs - y[0]) / nvt, 300.0)) - y[0] / RL) / C]     # (Radau's trial points)

    def jac(t, y):
        vs = 9.0 * math.sqrt(2.0) * math.sin(2.0 * math.pi * 50.0 * t)
        return [[(-IS * math.exp(min((vs - y[0]) / nvt, 300.0)) / nvt - 1.0 / RL) / C]]
    ts = np.array([0.02, 0.04, 0.06, 0.08])
    ref = solve_ivp(rhs, (0.0, 0.08), [0.0], method="Radau", jac=jac, rtol=1e-11, atol=1e-12, t_eval=ts).y[0]
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", K.Sine(50.0, rms=9.0)), ShockleyDiode("D1", "in", "out", IS, N_D, 300.15),
          K.Capacitor("C1", "out", "0", C), K.Resistor("RL", "out", "0", RL))
    tr = c.transient(0.08, start="zero", t_points=ts, reltol=1e-6, error_norm=norm)
    out = tr.run()
    assert np.max(np.abs(out["v"]["out"] - ref)) < 1e-5 * np.max(ref)
    assert tr.stats["rejected_source"] > 0
    # the test is the sources': without it the same run skips the pulses
    c2 = K.Circuit()
    c2.add(K.VSource("V1", "in", "0", K.Sine(50.0, rms=9.0)), ShockleyDiode("D1", "in", "out", IS, N_D, 300.15),
           K.Capacitor("C1", "out", "0", C), K.Resistor("RL", "out", "0", RL))
    off = c2.transient(0.08, start="zero", t_points=ts, reltol=1e-6, error_norm=norm, resolve_sources=False).run()
    assert off["v"]["out"][-1] < ref[-1] - 0.5


def test_ledger_relative_measure_of_a_lossless_tank_is_its_energy_error():
    """[error in earlier] (review EX3-circuits E3) the ledger's ``relative`` divided by the largest of |generated|,
    |dissipated|, |Δstored| only, so an ideal LC tank read 1.000 at any accuracy. Now the stored energy is in the scale:
    over 50 periods at reltol 1e-4 it equals the tank's true loss 1 − E_end/E_start (from its two states) to 1e-6 of
    the energy, and is below 1."""
    L, C = 1e-3, 1e-6
    Tp = 2 * math.pi * math.sqrt(L * C)
    c = K.Circuit()
    c.add(K.Inductor("L1", "a", "0", L), K.Capacitor("C1", "a", "0", C))
    c.compile()
    x0 = np.zeros(c.N)
    x0[c.node("a")] = 1.0
    tr = c.transient(50 * Tp, start=x0, reltol=1e-4, t_points=np.array([50 * Tp]))
    tr.run()
    E1 = 0.5 * C * tr.x[c.node("a")] ** 2 + 0.5 * L * tr.x[c.node("L1.i")] ** 2
    loss = 1.0 - E1 / (0.5 * C)
    en = tr.energy()
    assert 1e-4 < loss < 0.1
    assert en["relative"] == pytest.approx(loss, abs=1e-6)
    assert en["stored_start"] == pytest.approx(0.5 * C, rel=1e-12)


def test_global_error_is_larger_than_reltol_as_the_docstring_states():
    """(review EX3-circuits E4) reltol bounds the local error of a step, not the run's: an under-damped series RLC
    (1 mH, 1 µF, 2 Ω) over 20 periods against its closed form is 18 × reltol off at 1e-3 and 290 × at 1e-6 (the
    module's docstring and ABOUT quote these); a run tightened tenfold is closer, which is how a world measures it."""
    L, C, R = 1e-3, 1e-6, 2.0
    a, w0 = R / (2 * L), 1 / math.sqrt(L * C)
    wd = math.sqrt(w0 * w0 - a * a)
    Tp = 2 * math.pi * math.sqrt(L * C)
    ts = np.linspace(0.05 * Tp, 20 * Tp, 400)
    ref = 1 - np.exp(-a * ts) * (np.cos(wd * ts) + a / wd * np.sin(wd * ts))
    errs = {}
    for rt in (1e-3, 1e-4, 1e-6):
        c = K.Circuit()
        c.add(K.VSource("V1", "in", "0", K.Step(0.0, 0.0, 1.0)), K.Resistor("R1", "in", "a", R),
              K.Inductor("L1", "a", "b", L), K.Capacitor("C1", "b", "0", C))
        out = c.transient(ts[-1], t_points=ts, reltol=rt).run()
        errs[rt] = float(np.max(np.abs(out["v"]["b"] - ref)))
    assert 8 < errs[1e-3] / 1e-3 < 40
    assert 120 < errs[1e-6] / 1e-6 < 600
    assert errs[1e-4] < errs[1e-3]


def test_an_event_that_cannot_be_located_is_a_coded_refusal(monkeypatch):
    """[error in earlier] (review EX3-circuits E11) when a step inside the one that crossed an event did not converge
    twice, ``_locate`` let the internal non-convergence out of ``advance``. Now it is ``circuit.event_location``
    (forced here: every step inside the crossing step fails)."""
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", 10.0), K.Fuse("F1", "in", "out", r=1.0, i2t=1e-3, r_open=1e9),
          K.Resistor("RL", "out", "0", 1.0))
    tr = c.transient(1e-3, start="dc")
    orig_crossings, orig_step = tr._crossings, tr._step
    state = {"locating": False}

    def crossings(x1, t1):
        hits = orig_crossings(x1, t1)
        state["locating"] = bool(hits)
        return hits

    def step(h, land_left, t1=None):
        if state["locating"]:
            raise K._NoConvergence
        return orig_step(h, land_left, t1)
    monkeypatch.setattr(tr, "_crossings", crossings)
    monkeypatch.setattr(tr, "_step", step)
    with pytest.raises(RuntimeError) as e:
        tr.run()
    assert code_of(e.value) == "circuit.event_location"


# ------------------------------------------------------------------------------------- events at a re-initialisation
class _Resistive(K.Element):
    """A resistance (1/g) between a and b whose event functions are of its current (algebraic: they can jump at a
    breakpoint's re-initialisation). Kinds: "monitor" (events "over" |i| − i_hi and "under" i_lo − |i|, recorded
    without a restart), "breaker" (event "tripped" |i| − i_hi: opens to r_open, the equations change), "chatter" (a
    relay that opens above i_hi and closes again below it, in no time: events "trip" and "reclose")."""

    linear = False

    def __init__(self, name, a, b, kind, r, i_hi, i_lo=0.0, r_open=1e6):
        super().__init__(name, a, b)
        self.kind, self.r, self.i_hi, self.i_lo, self.r_open = kind, r, i_hi, i_lo, r_open
        self.open = False

    def _g(self):
        return 1.0 / (self.r_open if self.open else self.r)

    def evaluate(self, x, t, ctx):
        g = self._g()
        i = g * (x[0] - x[1])
        return (np.zeros(2), np.array([i, -i]), np.zeros((2, 2)), np.array([[g, -g], [-g, g]]))

    def events(self, x, t):
        i = abs(self._g() * (x[0] - x[1]))
        if self.kind == "monitor":
            return (i - self.i_hi, self.i_lo - i)
        if self.kind == "breaker":
            return () if self.open else (i - self.i_hi,)
        return (-1.0, self.i_hi - i) if self.open else (i - self.i_hi, -1.0)

    def fire(self, k, t):
        if self.kind == "monitor":
            return {"kind": ("over", "under")[k], "restart": False}
        if self.kind == "breaker":
            self.open = True
            return {"kind": "tripped"}
        self.open = k == 0
        return {"kind": ("trip", "reclose")[k]}

    def dissipated(self, x, t, left=False):
        return self._g() * (x[0] - x[1]) ** 2


def test_an_event_crossed_by_a_breakpoints_jump_is_recorded_at_the_breakpoint():
    """[error in earlier] (EX4 E-Cell) A switch (1 mΩ) closes at 1 ms onto a resistance whose current is watched (2 Ω,
    10 V: 0 → 5 A, past 3 A): the crossing happens in the re-initialisation's jump, not inside a step; it is recorded at the
    breakpoint itself, once, without a restart (before the fix it was lost). The same crossing inside a step (the
    source ramped) is located as before."""
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", 10.0), K.Switch("S1", "in", "a", r_on=1e-3, r_off=math.inf,
                                                     schedule=[(1e-3, True)]),
          _Resistive("M1", "a", "0", "monitor", 2.0, i_hi=3.0, i_lo=-1.0))
    tr = c.transient(2e-3, start="dc", reltol=1e-9)
    out = tr.advance(1e-3)          # the breakpoint ends this chunk: its jump's event belongs to it
    ev = out["events"]
    assert ev == [{"t": 1e-3, "element": "M1", "kind": "over"}] and tr.stats["events"] == 1
    rest = tr.run()
    assert rest["events"] == [] and rest["i"]["M1"][-1] == pytest.approx(10.0 / 2.001, rel=1e-9)
    c2 = K.Circuit()
    c2.add(K.VSource("V1", "a", "0", K.Table([0.0, 1e-3, 2e-3], [0.0, 0.0, 10.0])),
           _Resistive("M1", "a", "0", "monitor", 2.0, i_hi=3.0, i_lo=-1.0))
    out2 = c2.transient(2e-3, start="dc", reltol=1e-9).run()
    assert [e["kind"] for e in out2["events"]] == ["over"]
    assert out2["events"][0]["t"] == pytest.approx(1.6e-3, rel=1e-8)


def test_an_event_that_changes_the_circuit_at_a_jump_re_initialises_again():
    """A breaker (1 Ω, trips at 4 A, opens to 1 MΩ) in series with a watched 1 Ω: the switch's (1 mΩ) closing at 1 ms
    jumps the current to 5 A — the breaker trips and the monitor's «over» fires (the first jump); the breaker's opening needs a
    second re-initialisation at the same time, whose jump (5 A → 10 µA) fires the monitor's «under»; then the run goes
    on in the opened circuit (I = 10 V/(1 MΩ + 1.001 Ω)), its energy ledger balanced."""
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", 10.0), K.Switch("S1", "in", "a", r_on=1e-3, r_off=math.inf,
                                                     schedule=[(1e-3, True)]),
          _Resistive("B1", "a", "b", "breaker", 1.0, i_hi=4.0),
          _Resistive("M1", "b", "0", "monitor", 1.0, i_hi=3.0, i_lo=0.5))
    tr = c.transient(2e-3, start="dc", reltol=1e-9)
    restarts0 = tr.stats["restarts"]
    out = tr.run()
    ev = [(e["t"], e["element"], e["kind"]) for e in out["events"]]
    assert ev == [(1e-3, "B1", "tripped"), (1e-3, "M1", "over"), (1e-3, "M1", "under")]
    assert c["B1"].open and tr.stats["restarts"] - restarts0 == 2
    assert out["i"]["M1"][-1] == pytest.approx(10.0 / (1e6 + 1.001), rel=1e-9)
    assert tr.energy()["relative"] < 1e-6


def test_several_events_crossing_in_one_step_are_all_located_and_fired_in_time_order():
    """Review R-E4a S1(a): two watched 2 Ω resistances in parallel across a source that ramps from 0 to 10 V in 1 ns
    at 1 ms (the ramp's corners are breakpoints, so one step spans it): «over» at 3 A (M1, first in the circuit's
    order) is crossed at 0.6 ns, «over» at 1 A (M2) at 0.2 ns — both inside the step. Both are located (regula falsi
    on the linear ramp: exact to the location's tolerance) and fired in the order of their times. Before the fix the
    first in the element order (M1) was located and M2, ≥ 0 at that time, never fired."""
    c = K.Circuit()
    c.add(K.VSource("V1", "a", "0", K.Table([0.0, 1e-3, 1e-3 + 1e-9, 2e-3], [0.0, 0.0, 10.0, 10.0])),
          _Resistive("M1", "a", "0", "monitor", 2.0, i_hi=3.0, i_lo=-1.0),
          _Resistive("M2", "a", "0", "monitor", 2.0, i_hi=1.0, i_lo=-1.0))
    out = c.transient(2e-3, start="dc", reltol=1e-9).run()
    ev = [(e["element"], e["kind"]) for e in out["events"]]
    assert ev == [("M2", "over"), ("M1", "over")]
    assert out["events"][0]["t"] - 1e-3 == pytest.approx(0.2e-9, rel=1e-6)
    assert out["events"][1]["t"] - 1e-3 == pytest.approx(0.6e-9, rel=1e-6)


def test_events_already_true_at_the_start_fire_at_t0():
    """Review R-E4a S1(b): a watched 2 Ω resistance on 10 V from t = 0 carries 5 A, past its 3 A: «over» fires at t0
    (its function is negative at the de-energised state and ≥ 0 at the first consistent state), for a DC and for a
    zero start; «under» (0.5 A − |i|) is ≥ 0 at rest and does not fire. Before the fix nothing was recorded."""
    for start in ("dc", "zero"):
        c = K.Circuit()
        c.add(K.VSource("V1", "a", "0", 10.0), _Resistive("M1", "a", "0", "monitor", 2.0, i_hi=3.0, i_lo=0.5))
        tr = c.transient(1e-3, start=start, reltol=1e-9)
        out = tr.run()
        assert [(e["t"], e["element"], e["kind"]) for e in out["events"]] == [(0.0, "M1", "over")], start
        assert tr.stats["events"] == 1


def test_the_cells_events_in_one_step_and_at_the_start():
    """Review R-E4a S1 with the E91 (``theories.models.cell``), the review's two cases. (1) The cell in series with
    0.1 Ω across a source that ramps from 1.4 V to 4 V in 1 µs at 1 ms: the current turns from discharge to about
    13 A of charge inside the ramp, through −1 mA («charging») and −2 A («beyond_data»): both fire, «charging» first,
    and both flags are set (before: «beyond_data» only, at 157.8 ns, and ``flags["charging"]`` stayed False). (2) The
    cell shorted through 0.03 Ω from t = 0: «beyond_data» at t0 for a DC and a zero start (before: none)."""
    from lfphys.theories.models import cell as CM
    cell = CM.e91("fresh")
    c = K.Circuit()
    c.add(CM.cell_element(cell, "B1", "p", "0"), K.Resistor("Rs", "p", "s", 0.1),
          K.VSource("V", "s", "0", K.Table([0.0, 1e-3, 1e-3 + 1e-6, 1.0], [1.4, 1.4, 4.0, 4.0])))
    out = K.Transient(c, 2e-3, start="dc", reltol=1e-6).run()
    ev = [(e["t"], e["kind"]) for e in out["events"] if e["element"] == "B1"]
    assert [k for _, k in ev] == ["charging", "beyond_data"] and 1e-3 < ev[0][0] <= ev[1][0] < 1e-3 + 1e-6
    assert cell.flags["charging"] and cell.flags["beyond_data"]
    for start in ("dc", "zero"):
        cell = CM.e91("fresh")
        c = K.Circuit()
        c.add(CM.cell_element(cell, "B1", "p", "0"), K.Switch("S", "p", "0", r_on=0.03, r_off=math.inf, closed=True))
        out = K.Transient(c, 0.01, start=start, reltol=1e-6).run()
        assert [(e["t"], e["kind"]) for e in out["events"] if e["element"] == "B1"] == [(0.0, "beyond_data")], start
        assert cell.flags["beyond_data"]


def test_events_that_keep_changing_the_circuit_at_one_time_are_refused():
    """A relay that opens above 4 A and recloses below it in no time chatters for ever at the switch's closing: after
    ``MAX_JUMP_RESTARTS`` re-initialisations at that time the run is refused (``circuit.event_cascade``)."""
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", 10.0), K.Switch("S1", "in", "a", r_on=1e-3, r_off=math.inf,
                                                     schedule=[(1e-3, True)]),
          _Resistive("X1", "a", "0", "chatter", 2.0, i_hi=4.0))
    tr = c.transient(2e-3, start="dc")
    e = _raises("circuit.event_cascade", tr.run, exc=RuntimeError)
    assert "20" in str(e)
