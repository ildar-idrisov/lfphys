# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The transformer benches (EX3 electricity design §4.1 «Transformer» and Lab part 1; §8 item 4): two real
transformers driven by a real source, their winding currents, the core's flux and the losses.

* The transformers: AN201709's module as measured (the engine's ``an201709_transformer``: L_m 2.1 mH, L_lk 4.3 µH on
  the primary, 22 : 1 : 1, DCR 280 mΩ and 0.6 mΩ on 11–15; the 280 mΩ is AN201709's «DCR 1–10 280 mΩ max.», the
  resonant inductor and the primary in series, all of it put on the primary 2–10 because the split is not printed, so
  an ohmmeter on 2–10 reads an upper bound [error in earlier: «280 mΩ on 2–10»; review 2026-12-06 U7]; its core is
  not published, so it has no saturation and no core loss: the design's §8 item 4), and a transformer of the same ratio on a catalogued core, ETD 39/20/13 in N87
  with 44 : 2 turns (the engine's ``etd39_transformer``: the material's magnetisation curve, which saturates — the
  event ``saturation`` — and its core loss by the iGSE, computed after the run by ``Transformer.core_loss``).
* The sources: a Tektronix AFG1022 function generator (50 Ω, its amplitude set for a high-impedance load: its EMF is
  the amplitude set; ``instruments_electric.FunctionGenerator``) giving 0.5 V RMS, the test level of AN201709's module
  data («@ 100 kHz, 0.5 Vrms»); or the PSFB's bridge at 50 % duty, a ±400 V square behind two CFD7 channels in series
  (2 × R_DS(on) = 0.474 Ω at 25 °C; its 100 ns transitions are not resolved here: Explore «Soft switching» has them).
* The secondary (the whole winding, 11–15 of the module or the ETD's second winding): open, a 1 Ω resistor or a short
  (both ideal: no resistor or link data were read).
* The run is the circuit's periodic steady state (the engine's shooting method), so the flux carries no DC offset;
  the scope's 10X probes are on both windings (the secondary's only load when it is open).
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.i18n import T
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import circuit_devices as CD
from lfphys.theories.models import instruments_electric as M

from . import parts as P

V_BUS = 400.0
R_BRIDGE = 2 * CD.MOSFETS["ipa60r280cfd7"].printed["Rds_on_25"]
GEN_RMS = 0.5
R_LOAD = 1.0
EDGE = 100e-9                 # s: the bridge's ±400 V square changes sign over this (a linear ramp)
SHUNT = 10.0                  # Ω: the current-sense resistor of Lab part 1 (stated exact: no resistor data read)
FREQS = (50.0, 1e3, 10e3, 100e3)
WARM = 400                    # periods run from rest at most when the shooting does not converge
PERIODS = 3                   # periods computed; the last one is the one measured
SAMPLES = 400                 # samples per period reported


def make_transformer(kind: str):
    """(the device, its winding nodes' order, its title): «module» the AN201709 module, «etd39» the ETD 39 in N87."""
    if kind == "module":
        return CD.an201709_transformer()
    if kind == "etd39":
        return CD.etd39_transformer(44, 2)
    raise ValueError(kind)


def turns_ratio(tr) -> float:
    return tr.N[0] / (sum(tr.N[1:]))


class Bench:
    """The transformer screen's circuit: the source on the primary (a1 = "p", b1 = 0), the secondary between "s" and the
    scope's ground "0" (the module's two halves in series through "ct"), the load between them."""

    def __init__(self, kind: str, f: float, drive: str, load: str):
        self.kind, self.f, self.drive, self.load = kind, float(f), drive, load
        self.tr = make_transformer(kind)
        c = K.Circuit()
        T_ = 1.0 / self.f
        if drive in ("sine", "sine10"):
            gen = M.FunctionGenerator()
            # the generator's amplitude set for a high-impedance load (its EMF = the set amplitude): 0.5 V RMS, or its
            # largest, 10 Vp-p into 50 Ω (its data sheet), i.e. an EMF of 10 V peak
            if drive == "sine":
                wf, self.emf_peak = K.Sine(self.f, rms=GEN_RMS), GEN_RMS * math.sqrt(2.0)
            else:
                pk = gen.d["vpp_max_50"]
                wf, self.emf_peak = K.Sine(self.f, peak=pk), pk
            els = gen.elements("G", "p", "0", waveform=wf, load_setting="highz")
        else:
            # the bridge's edges as 100 ns ramps (the order of the transitions Explore «Soft switching» computes;
            # an ideal jump with the windings' perfect coupling and the probes' capacitance stalls the solver)
            els = [K.VSource("G", "p", "0", P.Ramps(T_, [(0.0, V_BUS), (T_ / 2, -V_BUS)], t_rise=EDGE * 0.8,
                                                    t_fall=EDGE * 0.8), r_out=R_BRIDGE)]
            self.emf_peak = V_BUS
        if kind == "module":
            els.append(CD.as_element(self.tr, "TX", "p", "0", "s", "ct", "ct", "0"))
        else:
            els.append(CD.as_element(self.tr, "TX", "p", "0", "s", "0"))
        if load == "r1":
            els.append(K.Resistor("RL", "s", "0", R_LOAD))
        elif load == "short":
            els.append(K.Resistor("RL", "s", "0", 1e-6))     # a link: 1 µΩ (stated; the windings' own DCR dominates)
        # the oscilloscope's 10X probes (P2220 on the TDS2002B: 10 MΩ ∥ 17 pF) on the primary and across the
        # secondary, whose return is the probe's ground clip (the scope's ground): with the secondary open, the probe
        # is its only load
        scope = M.Oscilloscope()
        els += scope.probe("P1", "p", "0") + scope.probe("P2", "s", "0")
        c.add(*els)
        c.compile()
        self.c = c
        self.T = T_

    def run(self, log=None):
        """The periodic steady state (the engine's shooting method, ``Circuit.periodic``), then ``PERIODS`` periods
        from it reported at ``SAMPLES`` per period."""
        c = self.c
        T_ = self.T
        try:
            ps = c.periodic(T_, tol=1e-6, reltol=1e-6, error_norm="states", max_periods=200, start="zero")
            ps["how"] = "shooting"
        except RuntimeError:
            # a core driven deep into saturation (the ETD 39 on ±400 V far below 100 kHz): the shooting's Newton does
            # not converge; the periods are then run from rest until the state repeats (a saturated core forgets its
            # start within a period: the current is the windings' resistance's)
            tr0 = c.transient(WARM * T_, start="zero", reltol=1e-6, error_norm="states",
                              t_points=[k * T_ for k in range(1, WARM + 1)])
            n, res, xs = 0, math.inf, []
            while n < WARM and res > 1e-4:      # period by period until the state repeats to 10⁻⁴
                n += 1
                tr0.advance(n * T_)
                xs.append(tr0.x.copy())
                if len(xs) > 1:
                    scale = np.max(np.abs(np.array(xs)), axis=0) + tr0.atol / 1e-6
                    res = float(np.max(np.abs(xs[-1] - xs[-2]) / scale))
            ps = {"x0": xs[-1], "t0": n * T_, "residual": res, "periods": n, "how": "run"}
        self.periodic = ps
        t0 = ps["t0"]
        tp = np.round(t0 + np.linspace(0.0, PERIODS * T_, PERIODS * SAMPLES + 1), 15)[1:]
        tr = c.transient(t0 + PERIODS * T_, t0=t0, start=ps["x0"], reltol=1e-6, error_norm="states", t_points=tp)
        ch = tr.run()
        self.trn, self.ch, self.t0 = tr, ch, t0
        return ch


class LCRBench:
    """Lab part 1: the module's inductance measured as AN201709 did, «@ 100 kHz, 0.5 Vrms»: the AFG1022 (0.5 V RMS
    set for a high-impedance load: EMF 0.5 V RMS behind 50 Ω) drives one winding (the primary 2–10 or the whole
    secondary 11–15) through a 10 Ω current-sense resistor at its low end; the other winding open or shorted; the
    TDS2002B's 10X probes at the winding's top (CH1) and at the sense resistor (CH2), the winding's voltage being
    CH1 − CH2 (the scope's math) and its current CH2 / 10 Ω; a third 10X probe on the other winding (its ground clip
    the other end: an open winding's only load)."""

    F = 100e3

    def __init__(self, side: str, other: str):
        self.side, self.other = side, other
        self.tr = CD.an201709_transformer()
        gen = M.FunctionGenerator()
        els = gen.elements("G", "w", "0", waveform=K.Sine(self.F, rms=GEN_RMS), load_setting="highz")
        # driven winding between "w" (top) and "m" (the sense resistor's top); the other between "x" and the ground
        if side == "primary":
            els.append(CD.as_element(self.tr, "TX", "w", "m", "x", "ct", "ct", "0"))
        else:
            els.append(CD.as_element(self.tr, "TX", "x", "0", "w", "ct", "ct", "m"))
        els += [K.Resistor("RS", "m", "0", SHUNT)]
        if other == "short":
            els.append(K.Resistor("RX", "x", "0", 1e-6))
        scope = M.Oscilloscope()
        els += scope.probe("P1", "w", "0") + scope.probe("P2", "m", "0") + scope.probe("P3", "x", "0")
        c = K.Circuit()
        c.add(*els)
        c.compile()
        self.c = c
        self.T = 1.0 / self.F
        self.scope = scope

    def run(self):
        c, T_ = self.c, self.T
        ps = c.periodic(T_, tol=1e-7, reltol=1e-7, error_norm="states", max_periods=100)
        self.periodic = ps
        t0 = ps["t0"]
        n = 2500                                 # the scope's record: 2500 points over 10 divisions (2.5 µs/div here)
        tp = np.round(t0 + np.arange(1, n + 1) * (2.5 * T_ / n), 15)
        tr = c.transient(tp[-1], t0=t0, start=ps["x0"], reltol=1e-7, error_norm="states", t_points=tp)
        ch = tr.run()
        self.trn, self.ch, self.t0 = tr, ch, t0
        return ch

    def readings(self) -> dict:
        """What the scope's measurements give on its 2500-point record of 2.5 periods (2.5 µs/div): each channel at the
        most sensitive volts/division of the 1–2–5 sequence that holds its trace within ±4 divisions (2 mV/div to
        5 V/div at the scope, × 10 at a 10X probe's tip), its samples quantised to the 8 bits of 8 divisions (one
        least step = 8·V/div/256), its ±3 % DC gain; the winding's voltage CH1 − CH2 (the scope's math on the two
        quantised channels) and the sense voltage CH2 as cycle RMS over the last two whole periods; the delay from
        CH1 − CH2's rising zero crossing to CH2's, interpolated between samples (its error one sample). The errors:
        the gain's 3 % and half a least step of each channel in quadrature."""
        ch = self.ch
        t = np.asarray(ch["t"]) - self.t0
        sc = self.scope
        raw = [np.asarray(sc.trace(ch["t"], ch["v"][n])["v"]) for n in ("w", "m")]
        steps, q = [], []
        for v in raw:
            div = min(max(_step125(float(np.abs(v).max()) / 4.0), 2e-3 * 10), 5.0 * 10)
            lsb = 8.0 * div / 256.0
            steps.append(lsb)
            q.append(np.round(v / lsb) * lsb)
        vw, vs = q[0] - q[1], q[1]
        T_ = self.T
        k = t >= t[-1] - 2 * T_ - 1e-15
        rms = lambda y: float(np.sqrt(np.mean(y[k] ** 2)))
        def zc(y):
            s = np.where((y[:-1] < 0) & (y[1:] >= 0))[0]
            return np.array([t[i] - y[i] * (t[i + 1] - t[i]) / (y[i + 1] - y[i]) for i in s])
        z1, z2 = zc(vw), zc(vs)
        z1 = z1[z1 > t[0] + 0.25 * T_]
        later = z2[z2 > z1[0]] if z1.size else z2[:0]
        d = float((later[0] - z1[0]) % T_) if later.size else float("nan")
        dt_s = float(t[1] - t[0])
        g = sc.d["dc_gain"]
        Vw, Vs = rms(vw), rms(vs)
        return {"V_w": Vw, "V_s": Vs, "delay": d, "dt_sample": dt_s, "I": Vs / SHUNT, "gain_err": g,
                "V_w_err": math.hypot(g * Vw, math.hypot(steps[0], steps[1]) / 2),
                "V_s_err": math.hypot(g * Vs, steps[1] / 2), "lsb": steps}


def _step125(x: float) -> float:
    """The smallest 1, 2 or 5 × 10ⁿ at or above x (a scope's volts/division)."""
    if not x > 0:
        return 1e-3
    e = math.floor(math.log10(x))
    for m in (1.0, 2.0, 5.0, 10.0):
        if m * 10.0 ** e >= x * (1 - 1e-12):
            return m * 10.0 ** e
    return 10.0 ** (e + 1)
