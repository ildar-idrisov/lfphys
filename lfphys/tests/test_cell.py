# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The alkaline cell (``lfphys.theories.models.cell``; EX4 design §2.2, §2.7): its network against closed forms (an RC
network's step response, the DC operating point, the AC impedance), the circuit solver's run against an independent
integration of the same law (scipy's Radau), the energy bookkeeping (chemical energy drawn = losses + delivered +
the branches' change), and the fit against Energizer's published curves with the residuals the module states (the
digitised points embedded here are those of ``sources/explore_EX4_2026-12-07/ecell_digitise.py``)."""

import math

import numpy as np
import pytest
from scipy.integrate import solve_ivp

from lfphys.codes import code_of
from lfphys.i18n import is_t
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import cell as CL


def _fd(fun, x, h=1e-6):
    x = np.asarray(x, float)
    J = np.zeros((len(fun(x)), x.size))
    for k in range(x.size):
        e = np.zeros_like(x)
        e[k] = h * max(1.0, abs(x[k]))
        J[:, k] = (fun(x + e) - fun(x - e)) / (2 * e[k])
    return J


def _flat(E=1.5, **over):
    """A cell with a constant EMF and constant resistances (the RC network alone, for closed forms)."""
    d = dict(CL.E91)
    d["E"] = ([0.0, 3.0], [E, E])
    d["g"] = ([0.0, 3.0], [1.0, 1.0])
    d["slow"] = [dict(s, Q=[0.0, 3.0], R=[s["R"][0], s["R"][0]]) for s in CL.E91["slow"]]
    d.update(over)
    return d


def _circuit(cell, load):
    c = K.Circuit()
    c.add(K.Ground("0"), CL.cell_element(cell, "B", "p", "0"), *load)
    return c


# ---------------------------------------------------------------------------------------------- the device's equations
@pytest.mark.parametrize("mode", ["tran", "dc"])
def test_jacobians_against_finite_differences(mode):
    for state, T_C in (("fresh", 21.0), ("half", -10.0)):
        c = CL.e91(state, T_C)
        x = np.array([1.3, 0.02, 0.7, 0.05, 0.03, 0.01, 1234.0])
        f, q, jf, jq = c.evaluate(x, 0.0, mode)
        Jf = _fd(lambda y: c.evaluate(y, 0.0, mode)[0], x)
        Jq = _fd(lambda y: c.evaluate(y, 0.0, mode)[1], x)
        assert np.max(np.abs(Jf - jf)) <= 1e-7 * np.max(np.abs(jf))
        assert np.max(np.abs(Jq - jq)) <= 1e-7 * max(np.max(np.abs(jq)), 1.0)


def test_charge_is_conserved_through_the_terminals():
    c = CL.e91()
    f, q, _, _ = c.evaluate(np.array([1.4, 0.1, 0.3, 0.01, 0.02, 0.0, 5.0]))
    assert f[0] + f[1] == 0.0 and q[0] == q[1] == 0.0


def test_refusals_outside_the_data():
    with pytest.raises(ValueError) as e:
        CL.e91("fresh", T_C=-45.0)
    assert code_of(e.value) == "data.out_of_range"
    with pytest.raises(ValueError) as e:
        CL.Cell(Q0_Ah=CL.E91["Q_end"])
    assert code_of(e.value) == "data.out_of_range"
    with pytest.raises(ValueError) as e:
        CL.e91("empty")
    assert code_of(e.value) == "device.bad_parameter"


# ---------------------------------------------------------------------------------------------- closed forms
def test_step_response_of_the_rc_network():
    """A constant current I drawn from rest: U(t) = E − I(R0 + Σ R_k(1 − e^(−t/τ_k))) (constant E and R)."""
    cell = CL.Cell(_flat(1.5))
    I = 0.5
    c = _circuit(cell, [K.ISource("L", "p", "0", K.Step(1e-3, 0.0, I))])
    tp = np.array([1e-3, 1.5e-3, 3e-3, 1e-2, 0.03, 0.1, 0.3, 1.0])
    # TR-BDF2's global error (the solver's docstring): 4.9e-8 at reltol 1e-8, 1.1e-8 at 1e-10, 5e-10 at 1e-12
    tr = c.transient(1.0, start="dc", t_points=tp, reltol=1e-12, vabstol=1e-14, iabstol=1e-14)
    out = tr.run()
    U = np.array(out["v"]["p"])
    R, _ = cell.resistances(0.0)
    tau = cell.time_constants()
    s = np.maximum(np.array(out["t"]) - 1e-3, 0.0)
    ref = 1.5 - I * (R[0] * (s > 0) + sum(R[k + 1] * (1 - np.exp(-s / tau[k])) for k in range(len(tau))))
    ref[0] = 1.5
    assert np.max(np.abs(U - ref)) < 1e-9
    # the module's closed form says the same
    for k in range(1, len(tp)):
        assert abs(cell.effective_resistance(tp[k] - 1e-3) - (1.5 - U[k]) / I) < 1e-8


def test_dc_operating_point_is_the_rested_cell_just_connected():
    """On a resistor at DC the cell is the rested cell the instant the load is connected (R-E4a C2): the state of
    charge and every polarisation branch held at rest, U = E·R_L/(R_L + R0); a run started there is the run of the cell
    connected at t = 0 from rest (``start="zero"``), point for point; a 0.03 Ω short present from the start carries the
    R0-limited E/(R0 + 0.03 Ω) ≈ 14 A. [error in earlier] The branches were at v_k = R_k·i: 1.506 V on 10 Ω (a cell
    polarised for hours that had drawn nothing) and 1.77 A into the short."""
    for state, T_C in (("fresh", 21.0), ("half", 0.0), ("half", 45.0)):
        cell = CL.e91(state, T_C)
        c = _circuit(cell, [K.Resistor("RL", "p", "0", 10.0)])
        op = c.dc()
        R, _ = cell.resistances(cell.Q0)
        E = cell.open_circuit_voltage()
        assert abs(op["v"]["p"] - E * 10.0 / (10.0 + R[0])) < 1e-12
        tp = np.array([0.0, 1e-4, 0.01, 1.0])
        u = [np.array(_circuit(CL.e91(state, T_C), [K.Resistor("RL", "p", "0", 10.0)]).transient(
            1.0, start=st, t_points=tp, reltol=1e-9).run()["v"]["p"]) for st in ("dc", "zero")]
        assert abs(u[0][0] - op["v"]["p"]) < 1e-12 and np.max(np.abs(u[0] - u[1])) < 1e-9
    cell = CL.e91("fresh", 21.0)
    op = _circuit(cell, [K.Resistor("RS", "p", "0", 0.03)]).dc()
    R, _ = cell.resistances(0.0)
    i = op["v"]["p"] / 0.03
    assert abs(i - cell.open_circuit_voltage() / (R[0] + 0.03)) < 1e-9 * i and i > 14.0


def test_as_element_passes_the_mode_like_cell_element():
    """``circuit_devices.as_element`` passes the solver's mode to the cell (``uses_mode``): its DC operating point, a
    transient and the AC analysis are those of ``cell_element``, bit for bit; without the mode the DC point would not
    exist (the EMF's capacitance would be open at DC)."""
    from lfphys.theories.models import circuit_devices as CD
    res = []
    for make in (CL.cell_element, CD.as_element):
        cell = CL.e91("half", 0.0)
        c = K.Circuit()
        c.add(K.Ground("0"), make(cell, "B", "p", "0"), K.Resistor("RL", "p", "0", 10.0))
        op = c.dc()
        tr = c.transient(5.0, start="dc", reltol=1e-8)
        out = tr.run()
        ac = c.ac([1e-3, 1.0, 1e3])
        res.append((op["x"], out["x"], ac["x"], np.array([op["v"]["p"]])))
    assert type(CL.cell_element(CL.e91(), "B", "p", "0")).evaluate is CD.DeviceElement.evaluate
    for a, b in zip(*res):
        assert np.array_equal(a, b)
    R, _ = CL.e91("half", 0.0).resistances(CL.e91("half", 0.0).Q0)
    E = CL.e91("half", 0.0).open_circuit_voltage()
    assert abs(res[1][3][0] - E * 10.0 / (10.0 + R[0])) < 1e-12


def test_ac_impedance_closed_form():
    """Z(ω) = R0 + Σ R_k/(1 + jωτ_k) + 1/(jω C_chem), C_chem = 1/(dE/dQ) (the chemical capacitance), at the DC point
    of the cell with no load (a 1 A AC current source as the probe)."""
    cell = CL.e91("half", 21.0)
    c = _circuit(cell, [K.ISource("P", "0", "p", 0.0, ac=1.0)])
    f = np.array([1e-4, 1e-2, 1.0, 10.0, 100.0, 1e4])
    r = c.ac(f)
    Z = r["v"]["p"]
    R, _ = cell.resistances(cell.Q0)
    tau = cell.time_constants()
    _, dE = cell.emf(cell.Q0)
    w = 2j * np.pi * f
    ref = R[0] + sum(R[k + 1] / (1 + w * tau[k]) for k in range(len(tau))) - dE / w
    assert np.max(np.abs(Z - ref) / np.abs(ref)) < 1e-12


def _ode(cell, R_load, t_end, t_eval):
    """The same law integrated independently (Radau) for a resistive load: unknowns v_k and dq."""
    nb = len(cell.C)

    def rhs(t, y):
        Q = cell.Q0 + y[nb]
        E, _ = cell.emf(Q)
        R, _ = cell.resistances(Q)
        i = (E - float(np.sum(y[:nb]))) / (R[0] + R_load)
        return np.concatenate([(i - y[:nb] / np.array(R[1:])) / np.array(cell.C), [i]])

    return solve_ivp(rhs, (0.0, t_end), np.zeros(nb + 1), method="Radau", t_eval=t_eval, rtol=1e-11,
                     atol=np.concatenate([np.full(nb, 1e-13), [1e-10]]))


@pytest.mark.parametrize("state,T_C,R_load", [("fresh", 21.0, 1.0), ("half", -20.0, 0.5), ("fresh", 40.0, 10.0)])
def test_solver_against_an_independent_integration(state, T_C, R_load):
    """The circuit solver's transient (TR-BDF2) of the cell switched onto a resistor at t = 0 against Radau on the same
    equations over 60 s (the state of charge and every branch evolving)."""
    cell = CL.e91(state, T_C)
    tp = np.array([0.0, 1e-3, 0.01, 0.1, 1.0, 5.0, 30.0, 60.0])
    c = _circuit(cell, [K.Resistor("RL", "p", "0", R_load)])
    out = c.transient(60.0, start="zero", t_points=tp, reltol=1e-9, vabstol=1e-12, iabstol=1e-12).run()
    U = np.array(out["v"]["p"])
    sol = _ode(CL.e91(state, T_C), R_load, 60.0, tp)
    nb = len(cell.C)
    ref = []
    for k in range(len(tp)):
        y = sol.y[:, k]
        E, _ = cell.emf(cell.Q0 + y[nb])
        R, _ = cell.resistances(cell.Q0 + y[nb])
        ref.append((E - np.sum(y[:nb])) * R_load / (R[0] + R_load))
    assert np.max(np.abs(U - np.array(ref))) < 1e-6 * 1.6


def test_energy_bookkeeping():
    """Chemical energy drawn ∫E·i dt = the cell's losses + the energy the load takes + the branches' ½C v² at the end
    (the solver's ledger with the cell's own energy functions, and an independent quadrature of the run's output)."""
    cell = CL.e91("fresh", 21.0)
    c = _circuit(cell, [K.Resistor("RL", "p", "0", 1.0)])
    tr = c.transient(60.0, start="zero", reltol=1e-9, vabstol=1e-12, iabstol=1e-12, hmax=0.05)
    out = tr.run()
    tp = np.array(out["t"])
    led = tr.energy()
    assert led["relative"] < 1e-7
    b, rl = led["elements"]["B"], led["elements"]["RL"]
    assert abs(rl["dissipated"] + b["absorbed"]) <= 1e-9 * rl["dissipated"]          # Tellegen: what the load takes
    # the independent quadrature: i from the load's current, E from the charge drawn
    i_load = np.array(out["i"]["RL"])
    dq = np.concatenate([[0.0], np.cumsum(0.5 * (i_load[1:] + i_load[:-1]) * np.diff(tp))])
    E = np.array([cell.emf(q)[0] for q in dq])
    chem_quad = float(np.sum(0.5 * (E[1:] * i_load[1:] + E[:-1] * i_load[:-1]) * np.diff(tp)))
    el = next(e for e in c.elements if e.name == "B")
    xb = np.append(tr.x, 0.0)[el.idx]
    nb = len(cell.C)
    chem = cell.chemical_energy(float(xb[-1]))                 # from the solver's own charge drawn
    branches_end = sum(0.5 * cell.C[k] * xb[3 + k] ** 2 for k in range(nb))
    assert abs(chem - chem_quad) < 1e-6 * chem
    assert abs(xb[-1] - dq[-1]) < 1e-6 * dq[-1]
    assert b["stored_start"] == 0.0 and abs(b["stored_end"] - (branches_end - chem)) < 1e-12 * chem
    # the balance: chemical energy drawn = the cell's losses + what the load takes + the branches' energy at the end
    assert abs(chem - (b["dissipated"] + rl["dissipated"] + branches_end)) < 1e-7 * chem
    assert branches_end > 0.0 and b["dissipated"] > 0.0


# ---------------------------------------------------------------------------------------------- the published data
#: Energizer's bulletin fig. 1 (the dual-pulse trace: 5 mA, 505 mA from 11.750 ms to 111.781 ms), read from its vector
#: drawing (ecell_digitise.py; the drawing's pixel steps are 1.7–1.9 mV) and sampled here
FIG1_T_MS = [14.0, 18.0, 22.0, 26.0, 30.0, 34.0, 38.0, 42.0, 46.0, 50.0, 54.0, 58.0, 62.0, 66.0, 70.0, 74.0, 78.0, 82.0,
             86.0, 90.0, 94.0, 98.0, 102.0, 106.0, 113.5, 116.0, 118.5, 121.0, 123.5, 126.0, 128.5, 131.0, 133.5, 136.0,
             138.5]
FIG1_V = [1.41242, 1.40199, 1.39658, 1.3934, 1.39124, 1.39037, 1.38762, 1.38762, 1.38762, 1.38574, 1.38574, 1.38401,
          1.38342, 1.38213, 1.38213, 1.3804, 1.38213, 1.38213, 1.3804, 1.3804, 1.3804, 1.3804, 1.37852, 1.37852,
          1.44799,
          1.45638, 1.46158, 1.46332, 1.4652, 1.46693, 1.46693, 1.46693, 1.46881, 1.46881, 1.46881]


def test_dual_pulse_trace_reproduced():
    """The fit of fig. 1's trace (its own cell's R0, R1, τ1, R2, τ2) through the circuit solver: a 5 mA load and a
    500 mA pulse of 100.031 ms on a flat-EMF cell with those values, against the digitised points, within the residual
    the module states; and the 100 ms value of the text («1.485 to 1.378»: 0.214 Ω). The trace's cell is stabilised at
    5 mA: the run starts at rest (the DC point) and carries the 5 mA for 5 s (16 τ2) before the trace's time 0."""
    tr_fit = CL.E91["fig1_fit"]
    E = 1.48498 + 0.005 * (tr_fit["R0"] + tr_fit["R1"] + tr_fit["R2"])   # 5 mA of steady load reads 1.48498 V
    d = _flat(E, fast={k: tr_fit[k] for k in ("R0", "R1", "tau1", "R2", "tau2")}, R_T=([-40.0, 50.0], [1.0, 1.0]),
              slow=[])
    cell = CL.Cell(d)
    t0 = 5.0
    on, off = t0 + 11.750e-3, t0 + 111.781e-3
    w = K.Table([0.0, on, on, off, off, t0 + 0.2], [0.005, 0.005, 0.505, 0.505, 0.005, 0.005])
    c = _circuit(cell, [K.ISource("L", "p", "0", w)])
    tp = t0 + np.array(FIG1_T_MS) * 1e-3
    out = c.transient(t0 + 0.14, start="dc", t_points=tp, reltol=1e-10, vabstol=1e-13, iabstol=1e-13).run()
    r = np.array(out["v"]["p"]) - np.array(FIG1_V)
    stated = CL.E91["residuals"]["fig1_rms_V"]
    assert np.sqrt(np.mean(r ** 2)) <= stated * 1.2 + 2e-4
    assert np.max(np.abs(r)) < 3.5e-3
    r100 = tr_fit["R0"] + tr_fit["R1"] * (1 - math.exp(-0.1 / tr_fit["tau1"])) + tr_fit["R2"] * (
        1 - math.exp(-0.1 / tr_fit["tau2"]))
    assert abs(r100 - 0.214) < 0.005


def test_100ms_resistance_locked_to_the_fig2_table_and_checked_against_fig11():
    """Regression lock (R-E4a T1: it cannot catch a wrong transcription, since the capacitances are scaled so that it
    holds by construction): a fresh E91's resistance at 100 ms is the module's own fig. 2 table at every temperature.
    The check: the handbook's fig. 11 (a second published curve, of «a fresh Energizer® AA/LR6 alkaline battery»)
    within 10 % of it from −20 to +40 °C (fig. 11 at 21 °C: 0.148 Ω against fig. 2's 0.138 Ω: the documents differ);
    the table itself is read back against the document in ``test_read_back_against_the_documents``."""
    TT, RR = CL.E91["R_T"]
    for T_C, R in zip(TT, RR):
        if CL.E91["T_range"][0] <= T_C <= CL.E91["T_range"][1]:
            # (the slow branch adds R3·0.1 s/τ3 ≈ 2.7e-5 Ω at 100 ms; the literals are printed to 6 digits)
            assert abs(CL.e91("fresh", T_C).effective_resistance(0.1) - R) < 1e-4 * R
    for T_C, R11 in ((-19.9, 0.398), (0.1, 0.228), (21.1, 0.148), (40.1, 0.088)):
        assert abs(CL.e91("fresh", T_C).effective_resistance(0.1) / R11 - 1.0) < 0.10
    # colder: larger resistance, monotone
    r = [CL.e91("fresh", t).effective_resistance(0.1) for t in (-20.0, 0.0, 20.0, 40.0)]
    assert r == sorted(r, reverse=True)


#: read by eye from the documents' pages rendered at 300–400 dpi (R-E4a T1), independently of the vector digitiser
#: (``sources/explore_EX4_2026-12-07/ecell_digitise.py``) behind the module's tables. Energizer «Battery Internal
#: Resistance» v1.1.0, p. 2, fig. 2 «Total Effective Resistance Fresh AA Battery» (°C, Ω; the line is 0.02 Ω wide):
FIG2_BY_EYE = ((-40.0, 0.90), (-20.0, 0.41), (0.0, 0.25), (20.0, 0.14), (40.0, 0.095))
#: Energizer «Alkaline Manganese Dioxide Handbook» (2018), p. 9, fig. 10, the «1 Sec Ri» line (h at the 50 mA test, Ω)
FIG10_RI_BY_EYE = ((0.0, 0.13), (20.0, 0.20), (40.0, 0.51), (53.0, 0.64))
#: the same figure: its voltage line's last point (h, read at the axis' 10 h gridlines); the E91 data sheet
#: (EBC-1102Q, p. 2, «Constant Current Performance»): its drains reach 2000 mA
FIG10_END_H_BY_EYE = 53.7
SHEET_LARGEST_DRAIN_A = 2.0


def test_read_back_against_the_documents():
    """The module's transcribed tables against values typed independently from the documents (R-E4a T1): bulletin
    fig. 2's resistance against temperature (the table ``R_T`` within 0.012 Ω of the eye's reading), handbook fig. 10's
    «1 Sec Ri» through the discharge (the scale g(Q) within 12 % of the eye's ratio to the start; Q = 50.625 mA × t),
    the end of the 50 mA curve (``Q_end`` within half an hour of it) and the data's largest current (``I_data``)."""
    from lfphys.theories.models.circuit_devices import Pchip
    fT = Pchip(*CL.E91["R_T"], extrapolate="hold")
    for T_C, R in FIG2_BY_EYE:
        assert abs(float(fT(T_C)) - R) < 0.012, (T_C, float(fT(T_C)), R)
    g = Pchip(*CL.E91["g"], extrapolate="hold")
    I10 = 0.050 + 0.450 / 720.0
    r0 = FIG10_RI_BY_EYE[0][1]
    for t_h, R in FIG10_RI_BY_EYE[1:]:
        assert abs(float(g(I10 * t_h)) / (R / r0) - 1.0) < 0.12, (t_h, float(g(I10 * t_h)), R / r0)
    assert abs(CL.E91["Q_end"] / I10 - FIG10_END_H_BY_EYE) < 0.5
    assert CL.E91["I_data"] == SHEET_LARGEST_DRAIN_A


#: handbook p. 9, fig. 10: its first pulse on the fresh cell at t = 0, the voltage line's levels (they step by 6.3 mV)
#: read from the vector drawing (R-E4a C1): 10 mA just before the pulse, 500 mA at its end (1 s)
FIG10_FIRST_PULSE = {"10 mA": 1.6044, "500 mA at 1 s": 1.5283}
#: handbook p. 11, fig. 12 (100 mA at 21 °C), its first point: 12.8 s, 1.6040 V
FIG12_FIRST = (12.8, 1.6040)


def test_fresh_cell_against_its_published_checks():
    """The fresh E91 at 21 °C against the published readings of a fresh cell (R-E4a C1; the numbers
    ``ABOUT["conflicts"]`` states). Through the solver: fig. 10's first pulse (5 s at 10 mA from rest, then 500 mA
    for 1 s) within the fit's stated residual (+1 mV for the solver against the fit's closed form); on 10 Ω from rest the voltage at 1 s and 2 s
    (the handbook's «under load for one to two seconds», «approximately 10 ohms») within the band the same handbook's
    curves give at that current (fig. 10's first pulse interpolated in the current: 1.581 V; fig. 12's first point
    shifted to 0.16 A by the model's resistance: 1.593 V), 0.08–0.09 V above its «about 1.5 volts CCV»; the stated
    resistances r(1 s) 0.189 Ω (fig. 10's «1 Sec Ri» 0.130 Ω, its first pulse 0.155 Ω) and r(0.1 s) 0.137 Ω (the sheet's
    «Nominal IR: 150 to 300 milliohms (fresh)»). [error in earlier] E-Cell's E91 read 1.611 V at 1 s and missed the
    first pulse by +35 mV at 10 mA."""
    cell = CL.e91("fresh", 21.0)
    w = K.Table([0.0, 5.0, 5.0, 6.0, 6.0, 7.0], [0.01, 0.01, 0.5, 0.5, 0.01, 0.01])
    tp = np.array([5.0 - 1e-6, 6.0 - 1e-6])
    out = _circuit(cell, [K.ISource("L", "p", "0", w)]).transient(7.0, start="dc", t_points=tp, reltol=1e-9).run()
    V = np.array(out["v"]["p"])
    stated = CL.E91["residuals"].get("fig10_first_pulse_V", (0.0, 0.0))     # (absent before R-E4a: the check fails)
    r = V - np.array([FIG10_FIRST_PULSE["10 mA"], FIG10_FIRST_PULSE["500 mA at 1 s"]])
    assert np.max(np.abs(r)) <= stated[1] + 1e-3, r
    # the band from the handbook's own curves at the current of 10 Ω
    tp = np.array([1.0, 2.0])
    U = np.array(_circuit(CL.e91("fresh", 21.0), [K.Resistor("RL", "p", "0", 10.0)]).transient(
        2.0, start="zero", t_points=tp, reltol=1e-9).run()["v"]["p"])
    I = U[0] / 10.0
    v10, v500 = FIG10_FIRST_PULSE["10 mA"], FIG10_FIRST_PULSE["500 mA at 1 s"]
    band_fig10 = v10 - (I - 0.01) / 0.49 * (v10 - v500)
    band_fig12 = FIG12_FIRST[1] - (I - 0.1) * cell.effective_resistance(FIG12_FIRST[0])
    assert abs(band_fig10 - 1.581) < 5e-4 and abs(band_fig12 - 1.593) < 5e-4
    assert np.all((U > band_fig10 - 0.006) & (U < band_fig12 + 0.006)), (U, band_fig10, band_fig12)
    assert abs(U[0] - 1.585) < 5e-4 and 0.08 < U[0] - 1.5 < 0.09          # the stated 1.585 V, +0.085 V
    # the stated resistances
    assert abs(cell.effective_resistance(1.0) - 0.189) < 5e-4 and abs(cell.effective_resistance(0.1) - 0.137) < 5e-4
    assert abs(cell.effective_resistance(1.0) / 0.130 - 1.45) < 0.01
    assert abs(cell.effective_resistance(1.0) / ((v10 - v500) / 0.49) - 1.22) < 0.01
    assert abs(cell.effective_resistance(0.1) / 0.150 - 0.92) < 0.01
    # the open-circuit voltage the linear model reads from the first pulse's two levels, and the fit's between them
    E_10 = v10 + 0.01 * sum(cell.resistances(0.0)[0][:3])
    E_500 = v500 + 0.01 * sum(cell.resistances(0.0)[0][:3]) + 0.49 * cell.effective_resistance(1.0)
    assert abs(E_10 - 1.606) < 5e-4 and abs(E_500 - 1.623) < 5e-4 and E_10 < cell.open_circuit_voltage() < E_500


def test_leaving_the_data_is_recorded():
    """A load current rising through the published 2 A (a ramp to 3 A over 0.6 s) is recorded as «beyond_data» where it
    crosses 2 A (located by the solver's regula falsi), and «within_data» when it falls back."""
    cell = CL.e91("fresh", 21.0)
    w = K.Table([0.0, 0.6, 1.0, 1.6], [0.0, 3.0, 3.0, 0.0])
    c = _circuit(cell, [K.ISource("L", "p", "0", w)])
    out = c.transient(2.0, start="dc", reltol=1e-8).run()
    ev = [(e["t"], e["kind"]) for e in out["events"] if e.get("element") == "B"]
    kinds = [k for _, k in ev]
    assert kinds.count("beyond_data") == 1 and kinds.count("within_data") == 1
    t_in = next(t for t, k in ev if k == "beyond_data")
    t_out = next(t for t, k in ev if k == "within_data")
    assert abs(t_in - 0.4) < 1e-6 and abs(t_out - 1.2) < 1e-6
    assert not cell.flags["beyond_data"]


def test_short_circuit_through_the_meter():
    """Through the meter's 10 A input (0.03 Ω) and two leads (0.0345 Ω: EX3's values) the fresh cell gives
    E/(R0 + 0.0645 Ω) at the switch's closing, then less as it polarises: above the published 2 A, below E/0.0645 Ω.
    The jump past the data's 2 A at the closing is recorded there («beyond_data» at 0.01 s, once: the solver fires an
    event its re-initialisation's jump crosses; [error in earlier] it was lost, EX4 E-Cell)."""
    cell = CL.e91("fresh", 21.0)
    c = _circuit(cell, [K.Switch("S", "p", "a", r_on=1e-6, r_off=1e12, schedule=[(0.01, True)]),
                        K.Resistor("RA", "a", "0", 0.03 + 0.0345)])
    tp = np.array([0.0101, 0.02, 0.11, 1.01, 10.01, 30.01])
    out = c.transient(30.01, start="dc", t_points=tp, reltol=1e-8).run()
    i = -np.array(out["i"]["B"])
    R, _ = cell.resistances(0.0)
    E = cell.open_circuit_voltage()
    assert abs(i[0] / (E / (R[0] + 0.0645 + 1e-6)) - 1.0) < 0.02
    assert np.all(np.diff(i) < 0.0) and i[-1] > 2.0
    ev = [(e["t"], e["kind"]) for e in out["events"] if e.get("element") == "B"]
    assert ev == [(0.01, "beyond_data")] and cell.flags["beyond_data"]


def test_texts_are_translatable():
    for k in ("title", "statement", "validity"):
        assert is_t(CL.ABOUT[k])
    assert all(is_t(b) for b in CL.ABOUT["basis"]) and all(is_t(b) for b in CL.ABOUT["conflicts"])
    assert is_t(CL.E91["title"]) and all(is_t(c["title"]) for c in CL.CELLS.values())


#: handbook fig. 10's 50 mA curve (away from the pulses' dips), read by ecell_digitise.py, sampled here (h, V)
FIG10_T_H = [0.373, 3.159, 5.632, 9.572, 13.544, 17.391, 22.635, 26.886, 30.651, 33.633, 37.137, 40.643, 44.491, 47.377,
             50.883, 53.659]
FIG10_V = [1.558, 1.4354, 1.3947, 1.3571, 1.3254, 1.3014, 1.2913, 1.2689, 1.2539, 1.2296, 1.1974, 1.1532, 1.0844,
           1.0171, 0.9021, 0.8539]


def test_the_50ma_discharge_through_the_solver():
    """The whole 54 h of fig. 10 (50 mA plus the 500 mA 1 s pulses every 12 minutes as a mean current: 50.625 mA)
    through the circuit solver against the published curve: the residual the fit states (its own simulator, exact
    exponential sub-steps) reproduced by the solver's TR-BDF2 (a second integration of the same law) within 2 mV."""
    cell = CL.e91("fresh", 21.0)
    c = _circuit(cell, [K.ISource("L", "p", "0", 0.050 + 0.450 / 720.0)])
    tp = np.array(FIG10_T_H) * 3600.0
    out = c.transient(tp[-1], start="zero", t_points=tp, reltol=1e-7, vabstol=1e-9, iabstol=1e-12).run()
    r = np.array(out["v"]["p"]) - np.array(FIG10_V)
    rms_stated = CL.E91["residuals"]["fig10_50mA_V"][0]
    assert abs(np.sqrt(np.mean(r ** 2)) - rms_stated) < 0.004
    assert np.max(np.abs(r)) < CL.E91["residuals"]["fig10_50mA_V"][1] + 0.002
    assert not cell.flags["exhausted"]


def test_capacity_at_1a():
    """Handbook fig. 14 at 1000 mA to 0.9 V continuous (889 mA·h published): the circuit solver against the published
    bar, and against the value the fit states for its own simulator (exact exponential sub-steps: a second method).
    (Its 10 s on / 90 s off bar, 1380 mA·h, is reproduced by the fit's simulator to −0.5 %, ``E91["residuals"]``;
    through the solver that run takes about ten minutes — every edge resolves τ1 and τ2 — and is not part of the
    suite.)"""
    cell = CL.e91("fresh", 21.0)
    c = _circuit(cell, [K.ISource("L", "p", "0", 1.0)])
    tr = c.transient(3600.0, start="zero", reltol=1e-6, vabstol=1e-9, iabstol=1e-12)
    cap = None
    while not tr.done:
        out = tr.advance(min(tr.t + 300.0, 3600.0))
        v = np.array(out["v"]["p"])
        if np.any(v < 0.9):
            k = int(np.argmax(v < 0.9))
            t0, t1 = (out["t"][k - 1], out["t"][k]) if k > 0 else (out["t"][k], out["t"][k])
            v0, v1 = (v[k - 1], v[k]) if k > 0 else (v[k], v[k])
            tc = t0 if v0 == v1 else t0 + (t1 - t0) * (v0 - 0.9) / (v0 - v1)
            cap = tc / 3.6                      # mA·h at 1 A
            break
    assert cap is not None
    model, data = CL.E91["residuals"]["fig14_mAh"]["1000 continuous"]
    assert abs(cap - model) < 0.005 * model
    assert abs(cap / data - 1.0) < 0.05
