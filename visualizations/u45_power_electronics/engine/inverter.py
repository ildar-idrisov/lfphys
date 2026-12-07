# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The inverter bench (EX3 electricity design §4.1 «Inverter», Lab part 3): an H-bridge of four IPA60R280CFD7 on the
400 V bus, sine–triangle PWM (bipolar: the diagonals switch together; unipolar: each leg against its own reference,
the output switching between 0 and ±V), a dead time before every turn-on, an LC filter and a resistive load at 50 Hz.

The switches at the switch level (``parts.switch_level_mosfet``): the engine's channel law at a prescribed gate voltage,
the body diode and C_oss from the data sheet; the gate charging through AN201709's gate network into C_iss (one RC each
way: τ_on = (R7 + R14 + R_G)·C_iss, τ_off = (R7 + R13 ∥ R14 + R_G)·C_iss; the Miller plateau is not modelled, so the
turn-off delay is shorter than a real one). At a dead time of 0 this level shows no shoot-through (0.024 A through both
channels at 6 A), which is wrong [error in earlier: STATUS V55 (d) and README Lab 3 took it for a finding against
the design; review 2026-12-06 U4]: the device level (``device_commutation``, the engine's MOSFET with its gate charge
and Miller plateau behind the same gate network) gives 17.3 A through both channels and 133 nC per commutation at
+6 A. A full device-level 50 Hz period (some 10³ hard transitions with the Miller dynamics) costs hours of CPU per point
in this engine (measured: ~15 s per transition), so the period is computed at the switch level and leg A's zoomed
commutation again at the device level (both stated in the world's header).

The filter and the load are ideal parts of values chosen by the design rule (no parts' data read): L 5 mH, C 10 µF
(corner 712 Hz, f_sw/14 at 10 kHz), R 51.2 Ω (1 kW at 226 V RMS, m_a = 0.8). The run starts at t = −5 ms in the
filter's AC steady state for the fundamental (its phasor solution), so a quarter period settles the switching ripple
before the 50 Hz period shown, 0–20 ms."""

from __future__ import annotations

import cmath
import math

import numpy as np

from lfphys.i18n import T
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import circuit_devices as CD

from . import parts as P
from .psfb import C_BUS, GATE, R_BUS, V_IN

F_OUT = 50.0
T_OUT = 1.0 / F_OUT
T_START = -T_OUT / 4
L_F, C_F, R_LOAD = 5e-3, 10e-6, 51.2
DEVICE = "ipa60r280cfd7"
LEVEL = "switch"


def gate_taus(m) -> tuple[float, float]:
    """τ_on, τ_off of a gate behind AN201709's network: (R7 + R14 + R_G)·C_iss and (R7 + R13 ∥ R14 + R_G)·C_iss,
    C_iss the printed value at 400 V."""
    c_iss = m.data.printed["Ciss_400"]
    r_off = 1.0 / (1.0 / GATE["R_on"] + 1.0 / GATE["R_off"])
    return (GATE["R7"] + GATE["R_on"] + m.R_G) * c_iss, (GATE["R7"] + r_off + m.R_G) * c_iss


def _crossings(ref, f_sw, t0, t1):
    """The times in (t0, t1) where ref(t) crosses the triangle carrier (−1 at k/f_sw, +1 at (k + ½)/f_sw), and the
    state ref > carrier just after each: [(t, state), …], each by bisection to 10⁻¹⁵ s on its linear piece."""
    Tc = 1.0 / f_sw
    out = []
    k0 = math.floor(t0 / (Tc / 2)) - 1
    k1 = math.ceil(t1 / (Tc / 2)) + 1
    for k in range(k0, k1):
        a, b = k * Tc / 2, (k + 1) * Tc / 2
        up = k % 2 == 0                      # carrier rising on this half
        def tri(t):
            u = (t - a) / (Tc / 2)
            return -1.0 + 2.0 * u if up else 1.0 - 2.0 * u
        g = lambda t: ref(t) - tri(t)
        ga, gb = g(a), g(b)
        if ga * gb < 0:
            lo, hi = a, b
            for _ in range(80):
                mid = 0.5 * (lo + hi)
                if g(lo) * g(mid) <= 0:
                    hi = mid
                else:
                    lo = mid
            tc = 0.5 * (lo + hi)
            if t0 < tc < t1:
                out.append((tc, not up))      # rising carrier: ref falls below it (off); falling: on
    return out


def leg_edges(states, dead, t0):
    """The two gates' edges of a leg from its high side's commanded state changes: the high side's turn-on delayed by
    the dead time, the low side's likewise; the leg starts with the state at t0."""
    hi, lo = [], []
    for t, s in states:
        if s:
            lo.append((t, False)); hi.append((t + dead, True))
        else:
            hi.append((t, False)); lo.append((t + dead, True))
    return hi, lo


class Bench:
    def __init__(self, mod: str, m_a: float, dead: float, f_sw: float):
        self.mod, self.m_a, self.dead, self.f_sw = mod, float(m_a), float(dead), float(f_sw)
        w = 2 * math.pi * F_OUT
        self.m = CD.DEVICES[DEVICE]["make"](25.0)
        mk = lambda: CD.DEVICES[DEVICE]["make"](25.0)
        ton, toff = gate_taus(self.m)
        self.taus = (ton, toff)
        t0, t1 = T_START - 1.0 / f_sw, T_OUT + 1.0 / f_sw
        ref = lambda t: self.m_a * math.sin(w * t)
        sa = _crossings(ref, f_sw, t0, t1)
        if mod == "bipolar":
            sc = [(t, not s) for t, s in sa]
        else:
            sc = _crossings(lambda t: -ref(t), f_sw, t0, t1)
        # the initial commanded states (the carrier at t0) then every crossing
        car0 = self._carrier(t0)
        sa = [(t0, ref(t0) > car0)] + sa
        sc = [(t0, (not (ref(t0) > car0)) if mod == "bipolar" else (-ref(t0) > car0))] + sc
        ha, la = leg_edges(sa, self.dead, t0)
        hc, lc = leg_edges(sc, self.dead, t0)
        V = GATE["V"]
        self.gates = {"A": P.GateRC(ha, V, ton, toff), "B": P.GateRC(la, V, ton, toff),
                      "C": P.GateRC(hc, V, ton, toff), "D": P.GateRC(lc, V, ton, toff)}
        self.ms = {q: mk() for q in "ABCD"}
        els = [K.VSource("VB", "bus", "0", K.DC(V_IN), r_out=R_BUS), K.Capacitor("CB", "bus", "0", C_BUS)]
        legs = {"A": ("bus", "a"), "B": ("a", "0"), "C": ("bus", "c"), "D": ("c", "0")}
        for q, (d, s_) in legs.items():
            if LEVEL == "switch":
                els += P.switch_level_mosfet(f"Q{q}", d, s_, self.ms[q], self.gates[q])
            else:   # the engine's device with its gate held at the prescribed voltage
                els += [CD.as_element(self.ms[q], f"Q{q}", d, f"g{q}", s_), K.VSource(f"G{q}", f"g{q}", s_, self.gates[q])]
        els += [K.Inductor("LF", "a", "o", L_F), K.Capacitor("CF", "o", "c", C_F), K.Resistor("RL", "o", "c", R_LOAD)]
        c = K.Circuit()
        c.add(*els)
        c.compile()
        self.c = c

    def _carrier(self, t):
        u = (t * self.f_sw) % 1.0
        return -1.0 + 4.0 * u if u < 0.5 else 3.0 - 4.0 * u

    def initial(self):
        """The filter's AC steady state at T_START for the fundamental m_a·V·sin ωt between a and c (its phasor)."""
        w = 2 * math.pi * F_OUT
        Zp = 1.0 / (1.0 / R_LOAD + 1j * w * C_F)
        V1 = self.m_a * V_IN                       # the fundamental's amplitude (phasor of sin: V1·e^{−jπ/2})
        I = V1 / (1j * w * L_F + Zp)
        Vo = I * Zp
        ph = w * T_START - math.pi / 2
        il = abs(I) * math.cos(ph + cmath.phase(I))
        vo = abs(Vo) * math.cos(ph + cmath.phase(Vo))
        c = self.c
        # the switches' DC state as the start's guess (the transient re-initialises it consistently at T_START): at
        # T_START the unipolar bench has both upper switches on and the engine's DC solver (since EX3 step I-E, which
        # refuses an operating point that fails its residual check) finds none there; the guess is then the DC state
        # of the first later microsecond where one exists (the bus capacitors' 400 V are the same; the filter's states
        # are set below from the phasor)
        x = None
        for k in range(0, 101):
            try:
                x = np.array(c.dc(T_START + k * 1e-6, left=True)["x"], float)
                break
            except RuntimeError:
                if k == 100:
                    raise
        # place the output relative to the lagging midpoint c (held by whichever switch conducts at T_START)
        x[c.node("o")] = x[c.node("c")] + vo
        x[c.node("LF.i")] = il
        return x

    def corners(self, t0, t1):
        return sorted(set(cc for g in self.gates.values() for cc in g.corners(t0, t1)))


# --- one commutation at the device level (review 2026-12-06 U4) ---------------------------------------------------------
COMM_T = 1e-6                # s: the high side's turn-off in the commutation's own run (its gate on from 0)
COMM_SPAN = (0.6e-6, 1.6e-6)  # s: the run's window (from the DC state with the high side on, to 0.6 µs after)
COMM_DT = 0.5e-9             # s: its samples


def device_commutation(dead: float, i_load: float, reltol: float = 1e-5) -> dict:
    """One leg's commutation at the device level: the engine's IPA60R280CFD7 (``circuit_devices.Mosfet``: its gate
    charge through C_gs and the C_rss curve, so the Miller plateau, its channel's knee, its body diode with recovery),
    each gate behind AN201709's gate network (the 2EDN7524's edges, R7, R14 ∥ BAT165 + R13, R41: the converter's
    ``psfb.Bench``), on the 400 V bus; the load's current ``i_load`` (A, leaving the midpoint; the filter's 5 mH holds
    it within 10⁻⁴ over the window) as a current source. The high side turns off at COMM_T, the low side on at
    COMM_T + ``dead``. Returns the samples and the largest current through both channels at once (shoot-through: both
    conducting from the bus to ground), the charge it carries, the energy the bus loses to it (∫ v_bus·i dt over the
    overlap), and the run's Tellegen residual."""
    mk = CD.DEVICES[DEVICE]["make"]
    per = 2.0 * COMM_SPAN[1]
    wins = {"A": (0.0, COMM_T), "B": (COMM_T + dead, per)}
    els = [K.VSource("VB", "bus", "0", K.DC(V_IN), r_out=R_BUS), K.Capacitor("CB", "bus", "0", C_BUS),
           K.ISource("IL", "a", "0", K.DC(float(i_load)))]
    for q, (d, s) in {"A": ("bus", "a"), "B": ("a", "0")}.items():
        on, off = wins[q]
        drv = P.Ramps(per, [(on, GATE["V"]), (off, 0.0)])
        els += [CD.as_element(mk(25.0), f"Q{q}", d, f"g{q}", s),
                K.VSource(f"G{q}", f"x{q}", s, drv, r_out=GATE["R7"]),
                P.GatePath(f"RG{q}", f"x{q}", f"g{q}", GATE["R_on"], GATE["R_off"]),
                K.Resistor(f"Rgs{q}", f"g{q}", s, GATE["R_gs"])]
    c = K.Circuit()
    c.add(*els)
    c.compile()
    t0, t1 = COMM_SPAN
    corners = sorted(set(cc for e in els if isinstance(e, K.VSource) and isinstance(e.w, P.Ramps)
                         for cc in e.w.corners(t0, t1)))
    grid = list(np.round(t0 + np.arange(1, int(round((t1 - t0) / COMM_DT)) + 1) * COMM_DT, 15))
    tr = c.transient(t1, t0=t0, start="dc", reltol=reltol, error_norm="states",
                     t_points=P.merge_times(corners, grid))
    ch = tr.run()
    t = np.asarray(ch["t"])
    x = np.asarray(ch["x"])
    va, vb = np.asarray(ch["v"]["a"]), np.asarray(ch["v"]["bus"])
    mA = [e for e in c.elements if e.name == "QA"][0].device
    mB = [e for e in c.elements if e.name == "QB"][0].device
    iA = np.array([mA.channel(g - s, v)[0] for g, s, v in zip(x[:, c.node("QA.gi")], va, vb - va)])
    iB = np.array([mB.channel(g, v)[0] for g, v in zip(x[:, c.node("QB.gi")], va)])
    through = np.where((iA > 0) & (iB > 0), np.minimum(iA, iB), 0.0)
    k = int(np.argmax(through))
    return {"t": t - COMM_T, "va": va, "iA": iA, "iB": iB, "through": through, "i_through": float(through.max()),
            "t_through": float(t[k] - COMM_T), "q_through": float(np.trapezoid(through, t)),
            "e_through": float(np.trapezoid(through * vb, t)), "tellegen": tr.tellegen,
            "tellegen_excess": getattr(tr, "tellegen_excess", None)}
