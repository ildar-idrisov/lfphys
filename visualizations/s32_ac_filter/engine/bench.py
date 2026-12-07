# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The benches of ``s32_ac_filter`` (EX3 electricity design ``lfphys/sources/explore_EX3_electricity_2026-11-29_design.md``
§1.4, §3.3): one circuit per set-up, built from real parts, computed by the engine's network solver in its periodic
steady state, and what the oscilloscope and the multimeters show.

**The rectifier bench** (``Rectifier``): the school's AC supply — the safety transformer Block VC 10/1/9 (230 V to 9 V,
10 VA) as a T-network of its data sheet (``instruments_electric.school_ac_supply``: the EMF 11.016 V rms behind the
winding resistance and leakage inductance, the core loss, the winding capacitance) — or, for comparison, a laboratory
supply Agilent E3610A at 9 V DC; a filter of 1N4007 diodes (``circuit_devices``: Vishay's SPICE model) — none, one in
series (half-wave), four as a bridge — with or without a Nichicon UPW electrolytic capacitor (C, ESR and leakage from
its sheet) across the output; a load (1 kΩ, 100 Ω, or a 12 V 5 W lamp, a tungsten filament of
``circuit_devices``); a Tektronix TDS2002B with two P2220 probes on 10X (10 MΩ ∥ 17 pF each, in the circuit: CH1 on
the transformer's terminal a, CH2 on the output, both against the scope's ground, which is the output's −); two
multimeters (10 MΩ ∥ 100 pF each, in the circuit: across the transformer's terminals and across the output). The
transformer's winding floats, so with a bridge its terminal b is not the scope's ground.

**The RC bench** (``RCBench``, Lab work part 2): a function generator Tektronix AFG1022 (50 Ω output; its amplitude
shown for the load setting, so that at «50 Ω» its EMF is twice the setting) driving a resistor and a WIMA MKS 2 film
capacitor with a 0–5 V square wave whose period is ten times the nominal R·C; the scope's CH1 on the generator's
output and CH2 on the capacitor through two P2220 probes on 10X or 1X (1 MΩ ∥ 110 pF).

**The periodic steady state.** A bench is shown after it has run for long enough that each period repeats the last:
the world integrates the run-in (TR-BDF2 with error control, ``error_norm="states"`` as step E-C2 advises for circuits
with diodes) period by period, first at a loose tolerance (reltol 10⁻⁴), each slow state (a capacitor's voltage, a
filament's temperature) accelerated by Anderson's mixing of the last periods' maps (memory 3), then at the
solver's tolerances (reltol 10⁻⁶) on the reported grid (every 10 µs, 2000 samples a period) until a whole period
changes every slow state by at most 10⁻⁷ of itself. That last period is the bench's state; the screens show it
repeated (five periods, the scope's 10 ms/div screen), with the change over it as the world's check. The run-in
itself is not shown (stated on the screens).

**What the instruments show.** The oscilloscope (``instruments_electric.Oscilloscope.trace``): the probe voltage
through the system's bandwidth (one pole at 60 MHz, 6 MHz on 1X), the AC coupling's high-pass (1 Hz with a 10X probe,
10 Hz at the BNC or 1X) in its periodic steady state (the steady period repeated before the screen for twenty of its
time constants), the probe setting (a 10X probe read on a 1X setting shows a tenth), sampled at 25 kS/s on the
10 ms/div screen (2500 points, every 40 µs). Its readings' error: the manual's DC measurement accuracy in average
mode, ±(3 % of the reading + 0.1 div + 1 mV) (a periodic signal is what averaging needs); Pk-Pk over the record:
±(3 % + 0.05 div), the manual's delta-volts figure. The multimeters (``instruments_electric.Multimeter``, Fluke 87V
true-rms or 83V average responding): AC volts over one whole period (ac-coupled: the 87V the rms of the signal less its
mean, the 83V the rectified mean of it times π/(2√2)), with the manual's accuracy and its addition for a
non-sinusoidal waveform; DC volts: the mean over whole periods (the manual's normal-mode rejection, more than 60 dB at
50 Hz, leaves at most a thousandth of the ripple's amplitude, added to the error).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from lfphys.core import data as D
from lfphys.i18n import T
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import circuit_devices as CD
from lfphys.theories.models import instruments_electric as M

F_MAINS = 50.0
PERIOD = 1.0 / F_MAINS
N_PER = 2000               # samples per period on the reported grid (every 10 µs)
SCOPE_EVERY = 4            # the scope's 25 kS/s at 10 ms/div: every 4th sample
SHOW = 0.1                 # s shown: five periods (the scope's screen at 10 ms/div)
N_SHOW = int(round(SHOW / PERIOD))
DIODE = "1n4007"
LAMP = "lamp_12v_5w"
SUPPLY = "block_vc_10_1_9"
CAPS = {47: "UPW1J470MPD", 100: "UPW1V101MPD", 220: "UPW1V221MPD", 470: "UPW1V471MPD", 1000: "UPW1V102MHD",
        2200: "UPW1V222MHD"}
C_TOL = 0.20               # Nichicon UPW: «Capacitance Tolerance ± 20% at 120Hz, 20˚C»
LOADS = {"r1k": 1000.0, "r100": 100.0, "lamp": None}
LOAD_MARKS = {"r1k": 1000.0, "r100": 100.0}    # the resistors' markings, as the bench's labels read (the second method)
FILTERS = ("none", "diode", "diode_c", "bridge", "bridge_c")
DC_V, DC_RANGE, DC_LIMIT = 9.0, "15V", 2.0
NMRR = 1e-3                # Fluke 83V/87V DC volts: normal-mode rejection > 60 dB at 50 or 60 Hz
# the solver's tolerances: reltol 10⁻⁶ (the engine's default) with absolute floors of a microvolt and a microampere, two
# orders below the instruments' resolution (measured on the 470 µF bench: the steady output's mean, ripple and the
# source's rms agree with the floors 10⁻⁹ V and 10⁻¹² A to 3·10⁻⁷ V, at a quarter of the steps)
TIGHT = dict(reltol=1e-6, vabstol=1e-6, iabstol=1e-6, error_norm="states")
LOOSE = dict(reltol=1e-4, vabstol=1e-6, iabstol=1e-6, error_norm="states")
TOL_STEADY = 1e-7          # a slow state's change over the shown period, relative to itself (a filament's 10⁻⁶ moves the
                           # electrical states by 7·10⁻⁶ through its resistance)
MAX_LOOSE, MAX_TIGHT = 80, 12
SCOPE = "tek_tds2002b"
# the oscilloscope's accuracy (TDS1000B/TDS2000B User Manual 071-1817-02, Appendix A): «DC Measurement Accuracy,
# Average Acquisition Mode … ±(3% × reading + 0.1 div + 1 mV)»; «Delta volts between any two averages … ±(3% × reading
# + 0.05 div)»
SCOPE_ACC = (0.03, 0.1, 1e-3)
SCOPE_DELTA = (0.03, 0.05)


def scope_error(v: float, per_div: float) -> float:
    a, d, c = SCOPE_ACC
    return a * abs(v) + d * per_div + c


def scope_delta_error(dv: float, per_div: float) -> float:
    a, d = SCOPE_DELTA
    return a * abs(dv) + d * per_div


@dataclass(frozen=True)
class Setup:
    """A rectifier bench: ``source`` "ac" (the transformer) or "dc" (the laboratory supply at 9 V); ``filter`` one of
    ``FILTERS``; ``C_uF`` the capacitor (``CAPS``; ignored without one); ``load`` "r1k", "r100" or "lamp"."""
    source: str = "ac"
    filter: str = "diode_c"
    C_uF: int = 470
    load: str = "r1k"

    def normal(self) -> "Setup":
        return self if self.has_c else replace(self, C_uF=0)

    @property
    def has_c(self) -> bool:
        return self.filter.endswith("_c")

    @property
    def bridge(self) -> bool:
        return self.filter.startswith("bridge")

    @property
    def diodes(self) -> tuple:
        return {"none": (), "diode": ("D1",), "diode_c": ("D1",)}.get(self.filter, ("D1", "D2", "D3", "D4"))

    @property
    def out(self) -> str:
        """The output's node (the load's upper terminal): the transformer's terminal itself without a filter."""
        return "a" if self.filter == "none" else "p"

    @property
    def b(self) -> str:
        """The source's second terminal: the scope's ground, except under a bridge (the winding floats)."""
        return "b" if self.bridge else "0"


def _diode(name, anode, cathode):
    return CD.as_element(CD.DEVICES[DIODE]["make"](), name, anode, cathode)


def periodic_trace(scope: M.Oscilloscope, t, v, period: float, *, attenuation: int = 10, setting: int | None = None,
                   coupling: str = "dc") -> np.ndarray:
    """The oscilloscope's displayed voltage of a periodic tip voltage in its steady state: ``Oscilloscope.trace`` on the
    signal repeated for twenty time constants of its slowest filter (the AC coupling's high-pass, or the bandwidth's
    pole) before the samples ``t`` (one period or several, starting at a period's start), so that the filters' start
    has decayed by e⁻²⁰; returns the trace at ``t``."""
    t = np.asarray(t, float)
    v = np.asarray(v, float)
    n_per = int(np.searchsorted(t, t[0] + period - 1e-12 * period))  # samples in one period (the last one excluded)
    if coupling == "ac":
        f_low = scope.d["f_low_ac"]["x10"] if attenuation == 10 else scope.d["f_low_ac"]["bnc"]
        tau = 1.0 / (2.0 * math.pi * f_low)
    else:
        tau = 1.0 / (2.0 * math.pi * scope.bandwidth(attenuation))
    q = max(1, int(math.ceil(20.0 * tau / period)))
    tp, vp = t[:n_per] - t[0], v[:n_per]
    pre_t = np.concatenate([tp + k * period for k in range(q)]) - q * period + t[0]
    pre_v = np.tile(vp, q)
    tt = np.concatenate((pre_t, t))
    vv = np.concatenate((pre_v, v))
    tr = scope.trace(tt, vv, attenuation=attenuation, setting=setting, coupling=coupling)
    return np.asarray(tr["v"])[pre_t.size:]


def _steady(circuit: K.Circuit, x0: np.ndarray, slow: list, t0: float, period: float, grid: np.ndarray, log=None,
            follow: dict | None = None):
    """The periodic steady state from the start ``x0`` at ``t0`` (see the module's docstring): the period map x → P(x)
    iterated with Anderson's acceleration (memory 3) on the slow states ``slow`` (scaled by their magnitudes), the
    other unknowns taken from the map; ``follow`` {unknown: slow unknown} moves with the slow one (a capacitor's
    terminal with its plate behind the ESR). Returns (chunk of the last period on ``grid``, its start state, its end
    state, info)."""
    x = np.array(x0, float)
    info = {"loose": 0, "tight": 0, "anderson": 0, "steps": 0}
    follow = follow or {}
    sc0 = np.maximum(np.abs(x[slow]), 1.0) if slow else None   # the slow states' scale (V, K)

    atol = np.asarray(circuit._atol(TIGHT["vabstol"], TIGHT["iabstol"]), float)

    def one(x, kw, pts):
        tr = circuit.transient(t0 + period, t0=t0, start=x, t_points=pts, **kw)
        ch = tr.run()
        info["steps"] += tr.stats["steps"]
        return tr, ch

    def scale(xs):
        return np.maximum(np.abs(xs), 1e-3)

    def anderson(x, end, hx, hf):
        """The next start: the map's end with the slow states from Anderson's mixing of the history."""
        sc = sc0                                   # one scale for the whole history
        xs, fs = x[slow] / sc, (end[slow] - x[slow]) / sc
        hx.append(xs)
        hf.append(fs)
        del hx[:-4], hf[:-4]
        nxt = xs + fs
        if len(hx) >= 2:
            dX = np.column_stack([hx[-1] - hx[-1 - j] for j in range(1, len(hx))])
            dF = np.column_stack([hf[-1] - hf[-1 - j] for j in range(1, len(hf))])
            g = np.linalg.lstsq(dF, fs, rcond=1e-10)[0]
            nxt = xs + fs - (dX + dF) @ g
            info["anderson"] += 1
        out = end.copy()
        out[slow] = nxt * sc
        for k, m in follow.items():
            out[k] = end[k] + (out[m] - end[m])
        return out

    if slow:
        hx, hf = [], []
        for _ in range(MAX_LOOSE):
            tr, _ch = one(x, LOOSE, None)
            info["loose"] += 1
            d = tr.x[slow] - x[slow]
            if log:
                log(f"loose {info['loose']}: {x[slow]} -> d {d}")
            if np.all(np.abs(d) <= 3e-5 * scale(x[slow])):
                x = tr.x.copy()
                break
            x = anderson(x, tr.x, hx, hf)
    last = None
    rel = 0.0
    hx, hf = [], []
    for k in range(MAX_TIGHT):
        tr, ch = one(x, TIGHT, grid)
        info["tight"] += 1
        d = tr.x[slow] - x[slow] if slow else np.zeros(0)
        rel = float(np.max(np.abs(d) / scale(x[slow]))) if slow else 0.0
        if log:
            log(f"tight {info['tight']}: {x[slow]} rel {rel:.3e}")
        last = (ch, x.copy(), tr.x.copy(), tr)
        if (slow and rel <= TOL_STEADY) or (not slow and k >= 1):
            # the fast states too: after an extrapolated start they relax within the period, so the period that
            # closes every unknown to 10⁻⁶ (the check «the period closes») is the next one from this end
            if periodic_residual(ch, x, tr.x, atol) <= 0.5e-6:
                break
            x = tr.x.copy()
            continue
        x = anderson(x, tr.x, hx, hf) if slow else tr.x.copy()
    ch, xs, xe, tr = last
    info["slow_change"] = rel
    info["tellegen"] = float(tr.tellegen)
    info["energy"] = tr.energy()
    return ch, xs, xe, info


def periodic_residual(ch: dict, xs: np.ndarray, xe: np.ndarray, atol: np.ndarray) -> float:
    """The engine's measure of a period's closure: max over the unknowns of |x(T) − x(0)| over (the unknown's largest
    magnitude in the period + its absolute tolerance / 10⁻⁶)."""
    X = np.asarray(ch["x"])
    amp = np.maximum(np.max(np.abs(X), axis=0), np.maximum(np.abs(xs), np.abs(xe)))
    return float(np.max(np.abs(xe - xs) / (amp + atol / 1e-6)))


class Rectifier:
    """The rectifier bench of one set-up in its periodic steady state."""

    def __init__(self, s: Setup, log=None):
        s = s.normal()
        self.s = s
        out, b = s.out, s.b
        parts = []
        if s.source == "ac":
            parts += M.school_ac_supply("AC", "a", b, key=SUPPLY, f=F_MAINS)
            self.src = "AC"
        else:
            self.supply = M.LabSupply("agilent_e3610a", DC_RANGE)
            parts += self.supply.elements("PS", "a", b, v_set=DC_V, i_limit=DC_LIMIT)
            self.src = "PS"
        if s.filter in ("diode", "diode_c"):
            parts.append(_diode("D1", "a", "p"))
        elif s.bridge:
            parts += [_diode("D1", "a", "p"), _diode("D2", "b", "p"), _diode("D3", "0", "a"), _diode("D4", "0", "b")]
        self.cap = None
        if s.has_c:
            self.cap = CD.electrolytic(CAPS[s.C_uF], 100.0)
            parts.append(K.Capacitor("C1", out, "0", self.cap["C"], esr=self.cap["esr"], r_leak=self.cap["r_leak"]))
        self.filament = None
        if s.load == "lamp":
            self.filament = CD.lamp(LAMP)
            parts.append(CD.as_element(self.filament, "L1", out, "0"))
            self.load = "L1"
        else:
            parts.append(K.Resistor("RL", out, "0", LOADS[s.load]))
            self.load = "RL"
        self.scope = M.Oscilloscope(SCOPE, "tek_p2220")
        parts += self.scope.probe("P1", "a", "0", attenuation=10) + self.scope.probe("P2", out, "0", attenuation=10)
        mm = M.Multimeter("fluke_87v")  # the 83V's input is the same (10 MΩ ∥ < 100 pF)
        parts += mm.voltmeter("VM1", "a", b) + mm.voltmeter("VM2", out, "0")
        self.parts = parts
        self.circuit = K.Circuit()
        self.circuit.add(*parts)
        self.circuit.compile()
        U = list(self.circuit.unknowns)
        self.unknowns = U
        x = np.zeros(len(U))
        slow = []
        follow = {}
        if s.source == "dc":
            # the operating point from the bench's own nodal equations (the engine's circuit.dc() returned a state at
            # 10¹² V for a bridge on the floating supply: STATUS item, docs); the transient below starts from it and
            # finds its own consistent state there
            x = self._dc_start(U)
        else:
            te = M.transformer_equivalent(SUPPLY, F_MAINS)
            vpk = te["V20"] * math.sqrt(2.0)
            drop = 0.0 if s.filter == "none" else (1.6 if s.bridge else 0.8)
            if s.has_c:
                x[U.index(out)] = x[U.index("C1.m")] = vpk - drop - (0.5 if s.load == "r1k" else 2.0)
                slow.append(U.index("C1.m"))
                follow[U.index(out)] = U.index("C1.m")
            if self.filament is not None:
                u = {"none": te["V20"] * 0.95, "diode": te["V20"] * 0.95 / math.sqrt(2.0),
                     "bridge": te["V20"] * 0.95 - drop}.get(s.filter, vpk - drop - 2.5)
                x[U.index("L1.T")] = self.filament.steady_temperature(max(u, 0.5))
                slow.append(U.index("L1.T"))
        self.slow = slow
        self.t = np.linspace(0.0, PERIOD, N_PER + 1)
        if s.source == "dc":
            tr = self.circuit.transient(PERIOD, t0=0.0, start=x, t_points=self.t, **TIGHT)
            ch = tr.run()
            self.info = {"loose": 0, "tight": 1, "anderson": 0, "steps": tr.stats["steps"], "slow_change": 0.0,
                         "tellegen": float(tr.tellegen), "energy": tr.energy()}
            xs, xe = np.asarray(tr.x_start, float).copy(), tr.x.copy()
        else:
            ch, xs, xe, self.info = _steady(self.circuit, x, slow, 0.0, PERIOD, self.t, log=log, follow=follow)
        atol = self.circuit._atol(TIGHT["vabstol"], TIGHT["iabstol"])
        self.info["residual"] = periodic_residual(ch, xs, xe, np.asarray(atol, float))
        self.x_start, self.x_end = xs, xe
        self.v = {k: np.asarray(a, float) for k, a in ch["v"].items()}
        self.v["0"] = np.zeros_like(self.t)
        self.i = {k: np.asarray(a, float).reshape(self.t.size, -1)[:, 0] for k, a in ch["i"].items()}
        self.p = {k: np.asarray(a, float) for k, a in ch["p"].items()}
        X = np.asarray(ch["x"])
        self.T_f = X[:, U.index("L1.T")] if self.filament is not None else None
        if not np.allclose(np.asarray(ch["t"], float), self.t, rtol=0, atol=1e-12):
            raise RuntimeError(T("the solver did not report the grid's samples"))

    def _dc_start(self, U) -> np.ndarray:
        s = self.s
        nv = _dc_newton(self)
        x = np.zeros(len(U))
        for n, v in nv.items():
            x[U.index(n)] = v
        dio = CD.DEVICES[DIODE]["make"]()
        ends = {"D1": ("a", "p"), "D2": ("b", "p"), "D3": ("0", "a"), "D4": ("0", "b")}
        for d in s.diodes:
            an, ca = (nv.get(e, 0.0) for e in ends[d])
            i_d = dio.current(an - ca)
            x[U.index(f"{d}.j")] = an - i_d * dio.rs
        if s.has_c:   # the plate behind the ESR, which carries the leakage current
            vo = nv[s.out]
            x[U.index("C1.m")] = vo / (1.0 + self.cap["esr"] / self.cap["r_leak"])
        if self.filament is not None:
            x[U.index("L1.T")] = self.filament.steady_temperature(abs(nv[s.out]))
        return x

    # --- the drawn bench's currents -------------------------------------------------------------------------------------
    def drawn_currents(self, k: int) -> dict:
        """Each drawn part's current at sample k from its first terminal through it to its second (the schematic's
        convention): the supply as one part (the current into its terminal a), a probe or a voltmeter as one part (its
        resistance and capacitance together), the capacitor with its ESR and leakage."""
        i = self.i
        out = {}
        if self.src == "AC":
            out["AC"] = float(i["AC.Cw"][k] - i["AC.L2"][k])
        else:
            out["PS"] = float(i["PS"][k])
        for d in self.s.diodes:
            out[d] = float(i[d][k])
        if self.s.has_c:
            out["C1"] = float(i["C1"][k])
        out[self.load] = float(i[self.load][k])
        for n in ("P1", "P2", "VM1", "VM2"):
            out[n] = float(i[n][k] + i[f"{n}.C"][k])
        return out

    def drawn_netlist(self) -> dict:
        """The drawn parts' nodes (the supply between its terminals a and b; its T-network, the capacitor's ESR, the
        probes' and the meters' capacitances inside the parts drawn)."""
        s = self.s
        net = {self.src: ["a", s.b]}
        nodes = {"D1": ["a", "p"], "D2": ["b", "p"], "D3": ["0", "a"], "D4": ["0", "b"]}
        for d in s.diodes:
            net[d] = nodes[d]
        if s.has_c:
            net["C1"] = [s.out, "0"]
        net[self.load] = [s.out, "0"]
        net["P1"], net["P2"] = ["a", "0"], [s.out, "0"]
        net["VM1"], net["VM2"] = ["a", s.b], [s.out, "0"]
        return net

    # --- the signals --------------------------------------------------------------------------------------------------
    def volt(self, node: str) -> np.ndarray:
        return self.v[node]

    @property
    def v_src(self) -> np.ndarray:
        return self.v["a"] - self.v[self.s.b]

    @property
    def v_out(self) -> np.ndarray:
        return self.v[self.s.out]

    def conduction(self, name: str = "D1") -> dict:
        """A diode's peak forward current and its conduction angle: the part of the period (in degrees) during which
        its current exceeds 1 % of that peak (the junction's charge currents, microamperes, below it)."""
        if name not in self.i:
            return {"peak": None, "angle": None}
        ii = self.i[name]
        pk = float(np.max(ii))
        if pk <= 0:
            return {"peak": pk, "angle": 0.0}
        on = ii > 0.01 * pk
        h = np.diff(self.t)
        frac = float(np.sum(h * (on[:-1] & on[1:])) + 0.5 * np.sum(h * (on[:-1] ^ on[1:]))) / PERIOD
        return {"peak": pk, "angle": 360.0 * frac}

    def stats(self) -> dict:
        """The output's and the source's statistics over the steady period (exact for the piecewise-linear samples):
        mean, rms, peak, minimum, ripple peak-to-peak, the ac-coupled rms; the diode's peak current and conduction
        angle; the filament's temperature range and its light."""
        so = M.window_stats(self.t, self.v_out, 0.0, PERIOD)
        ss = M.window_stats(self.t, self.v_src, 0.0, PERIOD)
        c = self.conduction("D1")
        out = {"out_mean": so["mean"], "out_rms": so["rms"], "out_max": so["max"], "out_min": so["min"],
               "out_pp": so["max"] - so["min"], "out_ac_rms": so["ac_rms"], "src_rms": ss["rms"], "src_max": ss["max"],
               "src_min": ss["min"], "src_ac_rms": ss["ac_rms"], "d_peak": c["peak"], "d_angle": c["angle"],
               "i_load_mean": float(M.window_stats(self.t, self.i[self.load], 0.0, PERIOD)["mean"])}
        if self.T_f is not None:
            vis = np.array([self.filament.light(float(Tk))["visible_W"] for Tk in self.T_f])
            rated = self.filament.light(self.filament.steady_temperature(12.0))["visible_W"]
            out.update(T_min=float(np.min(self.T_f)), T_max=float(np.max(self.T_f)),
                       light_mean=float(M.window_stats(self.t, vis, 0.0, PERIOD)["mean"] / rated),
                       light_mod=float((vis.max() - vis.min()) / (vis.max() + vis.min())) if vis.max() > 0 else 0.0,
                       vis=vis / rated)
        return out

    def index_at(self, t: float) -> int:
        """The sample of the steady period at the world's time t (the period repeated)."""
        k = int(round((t % PERIOD) / PERIOD * N_PER))
        return 0 if k >= N_PER else k


@dataclass(frozen=True)
class RCSetup:
    """The RC bench: R (Ω), C (µF), the probes ("x10": 10X probes, the scope set to 10X; "x1": 1X probes and setting;
    "x10_set1": 10X probes, the scope left at 1X), the generator's load setting ("highz" or 50), the scope's coupling
    of both channels ("dc" or "ac")."""
    R: float = 10e3
    C_uF: float = 0.1
    probe: str = "x10"
    afg_load: str = "highz"
    coupling: str = "dc"

    @property
    def tau_nominal(self) -> float:
        return self.R * self.C_uF * 1e-6

    @property
    def attenuation(self) -> int:
        return 1 if self.probe == "x1" else 10

    @property
    def setting(self) -> int:
        return 1 if self.probe in ("x1", "x10_set1") else 10

    def circuit_key(self) -> tuple:
        return (self.R, self.C_uF, self.attenuation, self.afg_load)


FILMS = {0.1: "MKS2C031001A00", 1.0: "MKS2C041001F00"}
AFG_AMPLITUDE = 5.0        # V p-p shown on the generator, offset 2.5 V: a 0–5 V square wave for its load setting
RC_FRAMES_PER_TAU = 25
RC_TAUS = 10               # the screen: one period, ten nominal R·C (10 div at τ per division)
RC_TOL = dict(reltol=1e-9, vabstol=1e-9, iabstol=1e-12)  # the RC bench: linear and cheap, the default floors
RC_PER_TAU = 250           # samples per nominal τ on the reported grid (2500 a period: the scope's record)


class RCBench:
    """The RC bench of one set-up (``RCSetup``) in its periodic steady state (linear: three periods from rest close it to
    e⁻³⁰; the third is shown)."""

    def __init__(self, s: RCSetup):
        self.s = s
        tau = s.tau_nominal
        self.period = RC_TAUS * tau
        self.f = 1.0 / self.period
        self.gen = M.FunctionGenerator("tek_afg1022")
        load = "highz" if s.afg_load == "highz" else float(s.afg_load)
        wave = K.PWM(self.f, 0.5, high=AFG_AMPLITUDE, low=0.0)
        self.emf_factor = self.gen.emf_factor(load)
        self.film = CD.film(FILMS[s.C_uF], 1e3)  # C and the insulation resistance (its tan δ, at 1 kHz, is not used)
        self.scope = M.Oscilloscope(SCOPE, "tek_p2220")
        parts = self.gen.elements("G", "g", "0", waveform=wave, load_setting=load)
        parts += [K.Resistor("R1", "g", "c", s.R),
                  # the film's dielectric loss (tan δ ≤ 0.008 at 1 kHz) is not a series resistance: taken as one,
                  # tan δ/(2πfC) at the square wave's fundamental would be 1.3 % of R at every set-up; left out
                  # (stated): the capacitor an ideal C beside its insulation resistance
                  K.Capacitor("C1", "c", "0", self.film["C"], r_leak=self.film["r_leak"])]
        parts += self.scope.probe("P1", "g", "0", attenuation=s.attenuation)
        parts += self.scope.probe("P2", "c", "0", attenuation=s.attenuation)
        self.parts = parts
        self.circuit = K.Circuit()
        self.circuit.add(*parts)
        self.circuit.compile()
        n = RC_TAUS * RC_PER_TAU
        # the run-in: two periods from rest (a linear circuit: they close it to e⁻²⁰), then the shown period on its grid
        # with its own ledger
        run_in = self.circuit.transient(2 * self.period, t0=0.0, start="zero", **RC_TOL)
        run_in.run()
        grid = np.linspace(2 * self.period, 3 * self.period, n + 1)
        tr = self.circuit.transient(3 * self.period, t0=2 * self.period, start=run_in.x.copy(), t_points=grid, **RC_TOL)
        ch = tr.run()
        tt = np.asarray(ch["t"], float)
        X = np.asarray(ch["x"])
        self.t = tt - 2 * self.period
        self.v = {k: np.asarray(a, float) for k, a in ch["v"].items()}
        self.v["0"] = np.zeros_like(self.t)
        self.i = {k: np.asarray(a, float).reshape(tt.size, -1)[:, 0] for k, a in ch["i"].items()}
        atol = np.asarray(self.circuit._atol(RC_TOL["vabstol"], RC_TOL["iabstol"]), float)
        self.info = {"steps": run_in.stats["steps"] + tr.stats["steps"], "tellegen": float(tr.tellegen),
                     "energy": tr.energy(),
                     # the states at the period's two ends, both just before the generator's rising edge (the
                     # reported first sample is after it)
                     "residual": periodic_residual({"x": X}, run_in.x, tr.x, atol)}

    def drawn_currents(self, k: int) -> dict:
        i = self.i
        return {"G": float(i["G"][k]), "R1": float(i["R1"][k]), "C1": float(i["C1"][k]),
                "P1": float(i["P1"][k] + i["P1.C"][k]), "P2": float(i["P2"][k] + i["P2.C"][k])}

    @staticmethod
    def drawn_netlist() -> dict:
        return {"G": ["g", "0"], "R1": ["g", "c"], "C1": ["c", "0"], "P1": ["g", "0"], "P2": ["c", "0"]}

    def thevenin(self) -> dict:
        """The closed form of the capacitor's step response (a second method): the generator's EMF step E (its shown
        amplitude times the load setting's factor) behind 50 Ω and R, the CH2 probe's resistance R_p across C and the
        probe's capacitance C_p beside it, the CH1 probe at the generator's output (R_p1 to ground): the Thevenin
        equivalent at the capacitor, V_th = E·R_par/(R_s + R_par)·…, τ = (R_s ∥ R_p)·(C + C_p) with R_s = R + (50 Ω ∥
        R_p1)·…, both from the nodal equations of the resistive network (exact for the DC levels; τ exact because
        the only other capacitance, CH1's 17 or 110 pF at the generator's 50 Ω, has a time constant of nanoseconds)."""
        s = self.s
        E = AFG_AMPLITUDE * self.emf_factor
        rg = self.gen.d["r_out"]
        pr = self.scope.p[s.attenuation]
        Rp, Cp = pr["R"], pr["C"]
        # the generator with CH1's probe across its output: E·Rp/(rg + Rp) behind rg ∥ Rp
        e1 = E * Rp / (rg + Rp)
        r1 = rg * Rp / (rg + Rp)
        rs = r1 + s.R
        rpar = 1.0 / (1.0 / Rp + 1.0 / self.film["r_leak"])
        v_th = e1 * rpar / (rs + rpar)
        r_th = rs * rpar / (rs + rpar)
        C = self.film["C"] + Cp
        return {"E": E, "v_final": v_th, "tau": r_th * C, "r_th": r_th, "C": C}

    def index_at(self, t: float) -> int:
        k = int(round((t % self.period) / self.period * (self.t.size - 1)))
        return 0 if k >= self.t.size - 1 else k


# --- second methods (the world's checks) ----------------------------------------------------------------------------------
def _dc_newton(b: Rectifier) -> dict:
    """The DC bench's operating point by its own nodal equations (a second method beside the engine's MNA): the
    supply's EMF behind its output resistance, each diode's static law by Lambert's W (``Diode.current``), the lamp's
    steady characteristic (the filament at the temperature where its electric power is the radiated one), the
    capacitor's leakage, the probes' and the meters' resistances; Newton's method on the node voltages with a numerical
    Jacobian, to 10⁻¹³ V."""
    s = b.s
    dio = CD.DEVICES[DIODE]["make"]()
    r_out = b.supply.r_out(DC_V)
    rp = M.INSTRUMENTS["tek_p2220"]["data"][10]["R"]
    rv = M.INSTRUMENTS["fluke_87v"]["data"]["R_in"]
    nodes = ["a"] + (["b"] if s.bridge else []) + ([s.out] if s.out != "a" else [])

    def V(x, n):
        return 0.0 if n == "0" else x[nodes.index(n)]

    def load_i(u):
        if s.load != "lamp":
            return u / LOADS[s.load]
        f = b.filament
        return 0.0 if u == 0 else u / f.resistance(f.steady_temperature(abs(u)))

    def kcl(x):
        out = {n: 0.0 for n in nodes}   # the current leaving each node through the elements
        def el(a, c, i):
            if a in out:
                out[a] += i
            if c in out:
                out[c] -= i
        va, vb = V(x, "a"), V(x, s.b)
        el(s.b, "a", (DC_V - (va - vb)) / r_out)               # through the supply from b to a
        el("a", "0", va / rp)
        el("a", s.b, (va - vb) / rv)
        vo = V(x, s.out)
        if s.filter != "none":
            el("a", "p", dio.current(va - vo))
            if s.bridge:
                el("b", "p", dio.current(vb - vo))
                el("0", "a", dio.current(0.0 - va))
                el("0", "b", dio.current(0.0 - vb))
        el(s.out, "0", load_i(vo) + vo / rp + vo / rv + (vo / b.cap["r_leak"] if s.has_c else 0.0))
        return np.array([out[n] for n in nodes])

    x = np.full(len(nodes), DC_V * 0.8)
    if s.bridge:
        x[nodes.index("b")] = -0.7
    for _ in range(200):
        f = kcl(x)
        J = np.zeros((len(nodes), len(nodes)))
        for j in range(len(nodes)):
            dx = 1e-7 * max(1.0, abs(x[j]))
            xp = x.copy()
            xp[j] += dx
            J[:, j] = (kcl(xp) - f) / dx
        step = np.linalg.solve(J, -f)
        step = np.clip(step, -0.2, 0.2)
        x = x + step
        if np.max(np.abs(step)) < 1e-13:
            break
    return {n: V(x, n) for n in nodes}


def _phasor(b: Rectifier) -> complex:
    """The AC bench without a filter on a resistor, by phasors (a second method): the transformer's T-network (EMF,
    R_half + jωL_half, R_fe, R_half + jωL_half, C_w), the load, the two probes (R ∥ C) and the two meters (R ∥ C) at
    the terminal a; returns the rms phasor of v_a."""
    t = M.transformer_t_equivalent(SUPPLY, F_MAINS)
    w = 2.0 * math.pi * F_MAINS
    E = t["E_rms"] * complex(math.cos(math.radians(t["E_phase_deg"])), math.sin(math.radians(t["E_phase_deg"])))
    z1 = complex(t["R_half"], w * t["L_half"])
    z2 = z1
    pr = M.INSTRUMENTS["tek_p2220"]["data"][10]
    mm = M.INSTRUMENTS["fluke_87v"]["data"]
    ya = 1.0 / LOADS[b.s.load] + 2.0 * complex(1.0 / pr["R"], w * pr["C"]) + 2.0 * complex(1.0 / mm["R_in"], w * mm["C_in"]) \
        + complex(0.0, w * t["C_w"])
    # node m: (E − Vm)/z1 = Vm/Rfe + (Vm − Va)/z2 ; node a: (Vm − Va)/z2 = Va·ya
    A = np.array([[1.0 / z1 + 1.0 / t["R_fe"] + 1.0 / z2, -1.0 / z2], [-1.0 / z2, 1.0 / z2 + ya]], complex)
    rhs = np.array([E / z1, 0.0], complex)
    vm, va = np.linalg.solve(A, rhs)
    return complex(va)


def radau_period(b: Rectifier, rtol: float = 1e-9) -> dict:
    """The AC bench's shown period integrated a second way (a second method beside the engine's MNA and TR-BDF2): the
    circuit written here as an ODE in its own states — the transformer's two leakage currents, the terminal nodes (a; b
    under a bridge) and the output node with the constant capacitance matrix of the winding, the probes and the meters,
    each diode's junction voltage behind its RS (its static law, depletion and diffusion charges: ``Diode`` built here
    from Vishay's model, ``D1N4007``), the capacitor's plate behind its ESR (its marked capacitance, its leakage), the
    lamp's temperature — integrated by SciPy's Radau from the world's start state over the period. The parts' values are
    taken from their sources and markings, not from the bench's circuit, so a part built wrong there shows here.
    [review EX3-circuits S4: the rectifiers on AC had no physics check in the world; three mutations — C halved, the
    diode's IS ×100, a 2 kΩ load labelled 1 kΩ — kept every check green.] Returns dict(t, v_out, v_a, success)."""
    from scipy.integrate import solve_ivp
    s = b.s
    U = b.unknowns
    x0 = b.x_start
    tn = M.transformer_t_equivalent(SUPPLY, F_MAINS)
    d = CD.Diode(CD.D1N4007, 300.15)
    pr = M.INSTRUMENTS["tek_p2220"]["data"][10]
    mm = M.INSTRUMENTS["fluke_87v"]["data"]
    Rh, Lh, Rfe, Cw = tn["R_half"], tn["L_half"], tn["R_fe"], tn["C_w"]
    Ep, ph, w = tn["E_rms"] * math.sqrt(2.0), math.radians(tn["E_phase_deg"]), 2.0 * math.pi * F_MAINS
    nodes = ["a"] + (["b"] if s.bridge else []) + (["p"] if s.out != "a" else [])
    n = len(nodes)
    ix = {k: i for i, k in enumerate(nodes)}
    Cn = np.zeros((n, n))
    Gn = np.zeros((n, n))

    def branch(a_, b_, g, c):          # a conductance g and a capacitance c between two nodes (or ground "0")
        for (p_, q_, sg) in ((a_, a_, 1), (b_, b_, 1), (a_, b_, -1), (b_, a_, -1)):
            if p_ in ix and q_ in ix:
                Gn[ix[p_], ix[q_]] += sg * g
                Cn[ix[p_], ix[q_]] += sg * c
    bb = "b" if s.bridge else "0"
    branch("a", bb, 1.0 / mm["R_in"], mm["C_in"] + Cw)        # meter 1 and the winding capacitance
    branch("a", "0", 1.0 / pr["R"], pr["C"])                   # CH1
    out = s.out
    branch(out, "0", 1.0 / pr["R"], pr["C"])                   # CH2
    branch(out, "0", 1.0 / mm["R_in"], mm["C_in"])             # meter 2
    if s.load != "lamp":
        branch(out, "0", 1.0 / LOAD_MARKS[s.load], 0.0)
    Cinv = np.linalg.inv(Cn)
    dio = {"D1": ("a", "p"), "D2": ("b", "p"), "D3": ("0", "a"), "D4": ("0", "b")}
    dlist = [(k, *dio[k]) for k in s.diodes]
    cap = None
    if s.has_c:
        part = CAPS[s.C_uF]
        el = CD.electrolytic(part, 100.0)
        cap = (s.C_uF * 1e-6, el["esr"], el["r_leak"])          # the marked capacitance
    f = b.filament
    # the state: i1, i2, node voltages, the diodes' junction voltages, the plate, the filament's temperature
    k_n = 2
    k_d = k_n + n
    k_c = k_d + len(dlist)
    k_T = k_c + (1 if cap else 0)
    size = k_T + (1 if f is not None else 0)

    def V(y, node):
        return 0.0 if node == "0" else y[k_n + ix[node]]

    def rhs(t, y):
        dy = np.zeros(size)
        i1, i2 = y[0], y[1]
        vab = V(y, "a") - V(y, bb)
        dy[0] = (Ep * math.sin(w * t + ph) - Rh * i1 - Rfe * (i1 - i2)) / Lh
        dy[1] = (Rfe * (i1 - i2) - vab - Rh * i2) / Lh
        inj = np.zeros(n)                       # currents into the nodes from the non-capacitive branches
        inj[ix["a"]] += i2
        if s.bridge:
            inj[ix["b"]] -= i2
        for m, (name, an, ca) in enumerate(dlist):
            u = y[k_d + m]
            i_d = (V(y, an) - V(y, ca) - u) / d.rs
            ij, _g, _q, cq = d._scalar(float(u))
            dy[k_d + m] = (i_d - ij) / cq
            if an in ix:
                inj[ix[an]] -= i_d
            if ca in ix:
                inj[ix[ca]] += i_d
        if cap is not None:
            C, esr, rl = cap
            vc = y[k_c]
            ic = (V(y, out) - vc) / esr
            inj[ix[out]] -= ic
            dy[k_c] = (ic - vc / rl) / C
        if f is not None:
            Tf = y[k_T]
            u = V(y, out)
            R = f.resistance(min(max(Tf, 293.15), 3695.0))
            inj[ix[out]] -= u / R
            dy[k_T] = (u * u / R - f.radiated_power(Tf)) / (f.mass * D.tungsten_cp(Tf))
        vn = y[k_n:k_n + n]
        dy[k_n:k_n + n] = Cinv @ (inj - Gn @ vn)
        return dy

    y0 = np.zeros(size)
    y0[0], y0[1] = x0[U.index("AC.L1.i")], x0[U.index("AC.L2.i")]
    for k in nodes:
        y0[k_n + ix[k]] = x0[U.index(k)]
    for m, (name, an, ca) in enumerate(dlist):
        y0[k_d + m] = x0[U.index(f"{name}.j")] - (0.0 if ca == "0" else x0[U.index(ca)])
    if cap is not None:
        y0[k_c] = x0[U.index("C1.m")]
    if f is not None:
        y0[k_T] = x0[U.index("L1.T")]
    atol = np.full(size, 1e-7)
    atol[:2] = 1e-9
    if f is not None:
        atol[k_T] = 1e-6
    sol = solve_ivp(rhs, (0.0, PERIOD), y0, method="Radau", t_eval=b.t, rtol=rtol, atol=atol)
    return {"t": sol.t, "v_out": sol.y[k_n + ix[out]], "v_a": sol.y[k_n + ix["a"]], "success": bool(sol.success)}


#: the AC rectifiers' second method: the largest |v_out − v_out(Radau)| over the period, relative to the output's peak
RADAU_TOL = 2e-5


def second_method(b: Rectifier) -> dict | None:
    """The world's check against a second method: the DC bench's output by its own nodal equations; the AC bench
    without a filter on a resistor by phasors; every other AC bench (the rectifiers, the lamp) by an independent Radau
    integration of its shown period (``radau_period``)."""
    s = b.s
    if s.source == "dc":
        x = _dc_newton(b)
        node = s.out
        return {"id": "second", "label": T("output voltage against the bench's own nodal equations"),
                "value": float(b.v[node][-1]), "ref": x[node], "unit": "V", "tol": 1e-8,
                "note": T("the DC operating point by Newton's method on the node voltages with each diode's static law "
                          "(Lambert's W) and the lamp's steady characteristic, against the engine's state at the end of "
                          "the shown period (the run starts there and keeps it)")}
    if s.filter == "none" and s.load != "lamp":
        va = _phasor(b)
        rms = M.window_stats(b.t, b.v["a"], 0.0, PERIOD)["rms"]
        return {"id": "second", "label": T("transformer's rms voltage against phasors"), "value": rms, "ref": abs(va),
                "unit": "V", "tol": 1e-5,
                "note": T("the T-network, the load, the probes and the meters solved by phasors at 50 Hz; the rms of the "
                          "computed samples is exact for their straight segments (10 µs apart)")}
    ref = radau_period(b)
    v = b.v[s.out]
    peak = float(np.max(np.abs(ref["v_out"])))
    worst = float(np.max(np.abs(v - ref["v_out"]))) / peak if ref["success"] else math.inf
    return {"id": "second", "label": T("output voltage against an independent integration"), "value": worst,
            "ref": None, "unit": "", "tol": RADAU_TOL, "ok": worst <= RADAU_TOL,
            "note": T("the largest difference over the shown period between the output and the same bench written as "
                      "an ODE of its own states (the transformer's currents, the nodes with the winding's, the probes' "
                      "and the meters' capacitances, each diode's junction with its static law and charges, the "
                      "capacitor's plate at its marked capacitance, the lamp's temperature) and integrated by Radau "
                      "from the shown period's start, relative to the output's peak; tolerance 2·10⁻⁵")}


def rc_closed_form(th: dict, period: float, t: float) -> float:
    """The capacitor's voltage in the periodic steady state of a first-order RC driven by a square wave between 0 and
    the Thevenin level (high for the first half period): v₀ = v_f e^(−x)/(1 + e^(−x)), x = T/(2τ)."""
    vf, tau = th["v_final"], th["tau"]
    x = period / (2.0 * tau)
    v0 = vf * math.exp(-x) / (1.0 + math.exp(-x))
    t = float(t) % period
    if t < period / 2.0:
        return vf + (v0 - vf) * math.exp(-t / tau)
    vh = vf + (v0 - vf) * math.exp(-x)
    return vh * math.exp(-(t - period / 2.0) / tau)
