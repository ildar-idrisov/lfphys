# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""``lfphys.theories.approx.circuits``: the AC (small-signal) response against closed forms (EX3 design §2.9): a series
RLC filter at 200 frequencies (magnitude and phase to 1e-10), a capacitor with ESR, ESL and leakage, coupled windings'
input impedance, a diode's small-signal conductance at its operating point; Tellegen's theorem for phasors
(Σ V·I* = 0 over the elements); and the AC response against a transient run at one frequency."""

import math

import numpy as np
import pytest
from scipy import constants as KC

from lfphys.theories.approx import circuits as K


def _phasor_tellegen(c, r):
    """|Σ_e Σ_terminals V·I*| over the largest |V·I*| of an element (terminal currents into the elements)."""
    X = np.concatenate([r["x"], np.zeros((r["x"].shape[0], 1))], axis=1)
    tot = np.zeros(r["x"].shape[0], complex)
    big = np.zeros(r["x"].shape[0])
    for e in c.elements:
        Xe = X[:, e.idx]
        if e.linear:
            Cl, Gl = e._C, e._G
        else:
            _, _, Cl, Gl = e.evaluate(np.zeros(e.idx.size), 0.0, K.Ctx(nolimit=True))
        w = 2j * math.pi * r["f"][:, None]
        a = e.ac_source()
        I = Xe @ Gl.T + w * (Xe @ Cl.T) + (0 if a is None else a)
        s = np.sum((Xe * np.conj(I))[:, e.node_mask], axis=1)
        tot += s
        big = np.maximum(big, np.abs(s))
    return np.max(np.abs(tot) / big)


def test_series_rlc_filter_at_200_frequencies():
    R, L, C = 33.0, 2.2e-3, 470e-9
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", 0.0, ac=1.0), K.Resistor("R1", "in", "a", R), K.Inductor("L1", "a", "b", L),
          K.Capacitor("C1", "b", "0", C))
    f = np.logspace(1, 7, 200)
    r = c.ac(f)
    w = 2 * np.pi * f
    Zc = 1.0 / (1j * w * C)
    H = Zc / (R + 1j * w * L + Zc)
    assert np.max(np.abs(np.abs(r["v"]["b"]) / np.abs(H) - 1.0)) < 1e-10
    assert np.max(np.abs(np.angle(r["v"]["b"] / H))) < 1e-10
    HR = R / (R + 1j * w * L + Zc)   # the current, as a band pass across R
    assert np.max(np.abs(r["i"]["R1"] * R / HR - 1.0)) < 1e-10
    assert _phasor_tellegen(c, r) < 1e-12


def test_capacitor_with_esr_esl_and_leakage():
    C, esr, esl, rl = 1000e-6, 0.03, 12e-9, 2e5
    c = K.Circuit()
    c.add(K.ISource("I", "0", "a", 0.0, ac=1.0), K.Capacitor("C1", "a", "0", C, esr=esr, esl=esl, r_leak=rl))
    f = np.logspace(0, 8, 120)
    r = c.ac(f)
    w = 2 * np.pi * f
    Z = esr + 1j * w * esl + 1.0 / (1j * w * C + 1.0 / rl)
    assert np.max(np.abs(r["v"]["a"] / Z - 1.0)) < 1e-10
    k = int(np.argmin(np.abs(r["v"]["a"])))     # the self-resonance near 1/(2π√(ESL·C))
    assert f[k] == pytest.approx(1.0 / (2 * math.pi * math.sqrt(esl * C)), rel=0.1)
    assert _phasor_tellegen(c, r) < 1e-12
    d = c.dc()   # at DC the leakage alone: V = I·r_leak (the AC source carries no DC)
    assert d["v"]["a"] == 0.0


def test_coupled_windings_input_impedance():
    """Z_in = R1 + jωL1 + ω²M²/(R2 + RL + jωL2)."""
    L1, L2, Kc, R1, R2, RL = 1e-3, 9e-3, 0.98, 0.2, 1.1, 50.0
    M = Kc * math.sqrt(L1 * L2)
    c = K.Circuit()
    c.add(K.ISource("I", "0", "p", 0.0, ac=1.0),
          K.Coupled("T1", [("p", "0"), ("s", "0")], [L1, L2], Kc, dcr=[R1, R2]), K.Resistor("RL", "s", "0", RL))
    f = np.logspace(1, 6, 60)
    r = c.ac(f)
    w = 2 * np.pi * f
    Z = R1 + 1j * w * L1 + (w * M) ** 2 / (R2 + RL + 1j * w * L2)
    assert np.max(np.abs(r["v"]["p"] / Z - 1.0)) < 1e-10
    assert _phasor_tellegen(c, r) < 1e-12


class _Diode(K.Element):
    linear = False

    def __init__(self, name, a, b, i_s, nvt):
        super().__init__(name, a, b)
        self.i_s, self.nvt = i_s, nvt

    def evaluate(self, x, t, ctx):
        v = min(x[0] - x[1], 2.0)
        i = self.i_s * math.expm1(v / self.nvt)
        g = self.i_s * math.exp(v / self.nvt) / self.nvt
        return np.zeros(2), np.array([i, -i]), np.zeros((2, 2)), np.array([[g, -g], [-g, g]])


def test_ac_at_a_nonlinear_operating_point():
    """A diode biased through R from a DC supply, an AC current injected: v_ac = 1/(g_d + 1/R), g_d = I_S e^(V/nV_t)
    / nV_t at the operating point (the linearisation of ``ac``)."""
    nvt = 1.8 * KC.k * 300.0 / KC.e
    c = K.Circuit()
    c.add(K.VSource("V", "s", "0", 5.0), K.Resistor("R", "s", "d", 1e3), _Diode("D", "d", "0", 1e-9, nvt),
          K.ISource("Iac", "0", "d", 0.0, ac=1e-6))
    op = c.dc()
    gd = 1e-9 * math.exp(op["v"]["d"] / nvt) / nvt
    r = c.ac([1e3], at=op)
    assert r["v"]["d"][0] == pytest.approx(1e-6 / (gd + 1e-3), rel=1e-12)


def test_ac_against_a_transient_at_one_frequency():
    """The RLC's AC magnitude and phase at 3 kHz against a transient run into its periodic steady state (Fourier
    component of the last period; TR-BDF2 at reltol 1e-8: 6·10⁻⁷ apart)."""
    R, L, C, f0 = 33.0, 2.2e-3, 470e-9, 3e3
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", K.Sine(f0, peak=1.0), ac=1.0), K.Resistor("R1", "in", "a", R),
          K.Inductor("L1", "a", "b", L), K.Capacitor("C1", "b", "0", C))
    H = c.ac([f0])["v"]["b"][0]
    r = c.periodic(1.0 / f0, tol=1e-7, t_points=513, reltol=1e-8, vabstol=1e-12, iabstol=1e-15)
    t, v = r["last"]["t"][:-1], r["last"]["v"]["b"][:-1]
    ph = np.exp(-2j * np.pi * f0 * t)
    comp = 2.0 * np.mean(v * ph)        # the sine's phasor convention: sin(ωt) ↔ −j
    assert comp == pytest.approx(-1j * H, rel=1e-5)
