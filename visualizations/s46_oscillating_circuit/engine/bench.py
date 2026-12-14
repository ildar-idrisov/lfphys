# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The benches of ``s46_oscillating_circuit`` (EX4 design ``lfphys/sources/explore_EX4_2026-12-07_design.md`` §3;
step W46), each a circuit of real parts (``kit``) computed by the engine's network solver
(``lfphys.theories.approx.circuits``) with the instruments of ``lfphys.theories.models.instruments_electric``.

**The ring** (``Ring``; free oscillations): an Agilent E3610A on its 15 V range charges a WIMA MKS 4 capacitor through
a two-way switch (its contact on the supply for ``T_CHARGE`` before t = 0, so the capacitor's dielectric absorption has
taken its share); at t = 0 the switch turns the capacitor onto the coil (air, closed core or open core), in series with
a PR02 resistor (or only a lead), and the capacitor discharges into the coil. A TDS2002B's CH1 (10X) is on the
capacitor, its CH2 (10X) on the resistor (the current times R), both referenced to the capacitor's lower plate. The run
is one transient from the charge to the screen's end; each frame's energies come from the run's own ledger at that
moment (the capacitor's network, the coil and its core; the losses so far: the winding's copper, the core's
hysteresis and eddy currents, the capacitor's dielectric, the resistor and the leads).

**The series circuit** (``Series``; forced oscillations, the resonance and Lab work's part 1): a Tektronix AFG1022
(50 Ω, its amplitude set for High Z) drives a PR02 resistor, the coil and the capacitor in series; on Lab work's
bench a Fluke 87V on AC amperes (mA input) in series and a second 87V on AC volts across the part chosen, the scope's
CH1 on the generator's output and CH2's tip on the coil's near end, its reference clip at the generator's return or at
the coil's far end — both instruments' returns earthed (``instruments_electric.earth_bonds``), so the second clip
shorts the capacitor through the mains earth. Each frequency's periodic steady state: for a linear bench (air coil)
the engine's AC analysis (the exact steady state of a linear circuit driven by a sine), its waveforms the phasors'; for
the iron-cored coil a transient continued from the previous frequency (an upward sweep, as a hand turns the dial) until
the period closes.

**The transformer** (``Transformer``): the school's AC supply Block VC 10/1/9 (EX3) through two leads to the primary;
the secondary to the load (a PHYWE slide rheostat, or open, or a lead as a short); the scope's CH1 on the primary
coil, CH2 on the secondary, both reference clips on the windings' lower terminals (the scope's two channels share its
ground: the two windings' lower ends are joined through it). Yoke on: ``iron_core.IronTransformer`` with the leakage
from the 3-D field; its periodic steady state by a transient started at the supply's voltage peak (no inrush) until
each period closes. Yoke removed: the open core's 3-D matrix as coupled inductors (linear), the steady state by the AC
analysis."""

from __future__ import annotations

import math

import numpy as np

from lfphys.i18n import T
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import instruments_electric as M

from . import kit

SCOPE = "tek_tds2002b"
PROBE = "tek_p2220"
RECORD = 2500            # the TDS2002B's record: 2500 points over 10 divisions
SUPPLY = "agilent_e3610a"
T_CHARGE = 10.0          # s: the switch on the supply before it is turned onto the coil (the bench's procedure)
I_LIMIT = 0.5            # A: the supply's current limit while it charges
R_OFF = 1e14             # Ω: an open contact (a finite value for the solver: 0.1 pA at 10 V, below the schematic's check of
                         # an open contact's current; without it the coil's free terminal is fixed by no equation)
DIVS = (1.0, 2.0, 5.0)


# the oscilloscope's accuracy (TDS1000B/TDS2000B User Manual 071-1817-02, Appendix A, as S32 reads it): «DC Measurement
# Accuracy, Average Acquisition Mode … ±(3% × reading + 0.1 div + 1 mV)»; «Delta volts between any two averages …
# ±(3% × reading + 0.05 div)»
SCOPE_ACC = (0.03, 0.1, 1e-3)
SCOPE_DELTA = (0.03, 0.05)


def scope_error(v: float, per_div: float) -> float:
    a, d, c = SCOPE_ACC
    return a * abs(v) + d * per_div + c


def scope_delta_error(dv: float, per_div: float) -> float:
    a, d = SCOPE_DELTA
    return a * abs(dv) + d * per_div


def div_125(x: float) -> float:
    """The smallest 1-2-5 step ≥ x (a scope's settings)."""
    if not x > 0:
        return 1.0
    e = math.floor(math.log10(x))
    for k in range(e, e + 2):
        for d in DIVS:
            v = d * 10.0 ** k
            if v >= x * (1 - 1e-12):
                return v
    return 10.0 ** (e + 1)


def _one(x) -> np.ndarray:
    x = np.asarray(x, float)
    return x.reshape(x.shape[0], -1)[:, 0] if x.ndim > 1 else x


# ------------------------------------------------------------------------------------------------------------------
# the ring (free oscillations)

TOL_RING = dict(reltol=1e-5, vabstol=1e-7, iabstol=1e-10, error_norm="states")
TOL_RING_IRON = dict(reltol=1e-5, vabstol=1e-7, iabstol=1e-10, error_norm="states")
#: the energy ledger's residual at these tolerances, the world's «energy» check and the tests (review R-S4b R1): the
#: build's largest 9.8·10⁻⁵ (an iron ring at 2 V), stable under one-ulp changes of its inputs; twice that as the bound
ENERGY_TOL = 2e-4


class Ring:
    """A free oscillation of one set-up: ``coil`` (a key of ``kit.COILS``), ``core`` ("none", "closed", "open"),
    ``C`` (F, marked), ``R`` (Ω, 0: a lead), ``V`` (the supply's setting, V), ``le`` (the core's mean path, m),
    ``frames`` (the moments at which the ledger is taken: the screen's frames; default 200 over the window)."""

    def __init__(self, coil: str, core: str, C: float, R: float, V: float, *, le: float = 0.48, frames: int = 200,
                 window: float | None = None):
        self.coil, self.core, self.C, self.R, self.V, self.le = coil, core, float(C), float(R), float(V), float(le)
        parts = []
        self.supply = M.LabSupply(SUPPLY, "15V")
        parts += self.supply.elements("PS", "s", "0", v_set=self.V, i_limit=I_LIMIT)
        r_lead = kit.lead()
        # the two-way switch: common c, contact a on the supply (closed before 0), contact b on the coil (from 0); each
        # contact ideal, the lead to it its resistance
        # contact a opens onto the supply, whose node its EMF fixes: an ideal open contact (no current at all); contact b
        # is open onto the coil's free terminal before the switch, which only a finite resistance fixes (R_OFF)
        parts.append(K.Switch("S.a", "c", "s", r_on=r_lead, r_off=math.inf, schedule=[(0.0, False)], closed=True))
        parts.append(K.Switch("S.b", "c", "l", r_on=r_lead, r_off=R_OFF, schedule=[(0.0, True)], closed=False))
        cel, self.cap = kit.capacitor("C1", self.C, "c", "0")
        parts += cel
        lel, self.coil_info = kit.coil_parts("L1", coil, "l", "r", core, le=le)
        parts += lel
        rel, self.res = kit.resistor("R1", self.R, "r", "rr")
        parts += rel
        parts.append(K.Resistor("W1", "rr", "0", r_lead))           # the lead back to the capacitor's lower plate
        self.scope = M.Oscilloscope(SCOPE, PROBE)
        parts += self.scope.probe("P1", "c", "0", attenuation=10) + self.scope.probe("P2", "r", "0", attenuation=10)
        self.circuit = K.Circuit()
        self.circuit.add(*parts)
        self.circuit.compile()
        if window is None:
            # the screen's 10 divisions: about thirty periods (3 per division), or five of the envelope's e-folding
            # times 2L/R where the ring dies sooner (the air and the open core; the iron's own damping is the run's)
            Rl = kit.COILS[coil]["R"] + self.R + 2 * r_lead
            if core == "closed":
                div = 3.0 * kit.thomson_period(kit.closed_L_estimate(coil), self.C)
            else:
                L = self.coil_info["L"]
                div = min(3.0 * kit.thomson_period(L, self.C), 5.0 * 2.0 * L / Rl / 10.0)
            window = 10.0 * div_125(div)
        self.window = float(window)
        self.time_div = self.window / 10.0
        self.dt = self.window / RECORD
        tol = TOL_RING_IRON if core == "closed" else TOL_RING
        n = int(frames)
        self.frame_t = np.linspace(0.0, self.window, n + 1)
        grid = np.arange(RECORD + 1) * self.dt
        tr = self.circuit.transient(self.window, t0=-T_CHARGE, start="zero", t_points=np.concatenate(([-T_CHARGE],
                                                                                                         grid)),
                                    breakpoints=(0.0,), **tol)
        first = tr.advance(0.0)                           # the charge (not shown); its last sample is t = 0
        self.charge_ledger = tr.energy()
        self.U0 = float(tr.x[self.circuit.unknowns.index("c")])
        k0 = [j for j, tt in enumerate(first["t"]) if tt >= 0.0]
        chunks = [{"t": [first["t"][j] for j in k0], "x": [first["x"][j] for j in k0],
                   "v": {n: np.asarray(a)[k0] for n, a in first["v"].items()},
                   "i": {n: _one(a)[k0] for n, a in first["i"].items()}}]
        self.ledgers = []
        hyst = []
        dev = self.coil_info.get("device")
        h0 = dev.core.hysteresis_loss if dev is not None else 0.0
        for tf in self.frame_t:
            ch = tr.advance(float(tf)) if tf > 0 else None
            if ch is not None:
                chunks.append(ch)
            self.ledgers.append(tr.energy())
            hyst.append((dev.core.hysteresis_loss - h0) if dev is not None else 0.0)
        self.hyst = np.array(hyst)
        self.tr = tr
        t = np.concatenate([np.asarray(c["t"], float) for c in chunks])
        keep = np.concatenate(([True], np.diff(t) > 0))
        self.t = t[keep]
        if self.t.size != grid.size or not np.allclose(self.t, grid, rtol=0, atol=1e-12 * self.window):
            raise RuntimeError(T("the solver did not report the record's samples"))
        X = np.concatenate([np.asarray(c["x"], float) for c in chunks])[keep]
        self.X = X
        U = list(self.circuit.unknowns)
        self.unknowns = U
        self.v = {k: np.concatenate([np.asarray(c["v"][k], float) for c in chunks])[keep] for k in chunks[0]["v"]}
        self.v["0"] = np.zeros_like(self.t)
        self.i = {k: np.concatenate([_one(c["i"][k]) for c in chunks])[keep] for k in chunks[0]["i"]}
        self.i_coil = kit.coil_current(self.i, "L1", core)
        self.u_c = self.v["c"]
        # what the scope shows (10X probes, DC coupling; the bandwidth's pole at 60 MHz is applied)
        self.ch1 = np.asarray(self.scope.trace(self.t, self.v["c"], attenuation=10)["v"])
        self.ch2 = np.asarray(self.scope.trace(self.t, self.v["r"], attenuation=10)["v"])
        self.v_div1 = div_125(max(abs(self.U0), 1e-3) / 4.0)
        self.v_div2 = max(div_125(float(np.max(np.abs(self.ch2))) / 3.5), 0.02)
        self.info = {"steps": tr.stats["steps"], "tellegen": float(tr.tellegen),
                     "energy": self.ledgers[-1]["relative"]}
        if dev is not None:
            ie = U.index("L1.ie") if "L1.ie" in U else None
            self.i_eddy = X[:, ie] if ie is not None else np.zeros_like(self.t)
            # the core's field H = (N·i + i_e)/l_e (the eddy currents a shorted one-turn winding), A/m
            self.H = (kit.turns(coil) * self.i_coil + self.i_eddy) / self.le

    # --- what the run gives at a moment ---------------------------------------------------------------------------
    def index(self, t: float) -> int:
        k = int(np.searchsorted(self.t, t + 1e-9 * self.dt, side="right")) - 1
        return min(max(k, 0), self.t.size - 1)

    def frame_index(self, t: float) -> int:
        k = int(np.searchsorted(self.frame_t, t + 1e-9 * self.dt, side="right")) - 1
        return min(max(k, 0), self.frame_t.size - 1)

    def energies(self, t: float) -> dict:
        """At the frame at or before t: the energy stored in the capacitor (its whole network) and in the coil (with
        its core), and the energy dissipated since the switch per part, from the run's ledger (J)."""
        j = self.frame_index(t)
        led, led0 = self.ledgers[j]["elements"], self.ledgers[0]["elements"]
        d = lambda n: led[n]["dissipated"] - led0[n]["dissipated"]  # noqa: E731
        cap = [n for n in led if n == "C1.C" or n.startswith("C1.C") or n.startswith("C1.R")]
        out = {"W_C": sum(led[n]["stored_end"] for n in cap),
               "W_L": sum(led[n]["stored_end"] for n in led if n == "L1" or n.startswith("L1.")),
               "Q_cap": sum(d(n) for n in cap),
               "Q_R": d("R1") + d("W1") + d("S.b"),
               "Q_probes": sum(d(n) for n in led if n.startswith("P1") or n.startswith("P2"))}
        if self.core == "closed":
            tot = d("L1")
            hy = float(self.hyst[j])
            k = self.index(self.frame_t[j])
            cu, ed = self._copper_eddy(k)
            rest = tot - hy
            s = cu + ed
            out.update(Q_cu=rest * cu / s if s > 0 else 0.0, Q_eddy=rest * ed / s if s > 0 else 0.0, Q_hyst=hy)
        elif self.core == "open":
            out.update(Q_cu=d("L1.R"), Q_eddy=d("L1.Rp"), Q_hyst=None)
        else:
            out.update(Q_cu=d("L1"), Q_eddy=None, Q_hyst=None)
        return out

    def _copper_eddy(self, k: int) -> tuple:
        """∫R i² dt and ∫R_e i_e² dt from the switch to sample k (trapezoids on the record's samples): the ratio that
        splits the ledger's dissipation of the iron-cored coil (whose total is exact) between them."""
        dev = self.coil_info["device"]
        t = self.t[:k + 1]
        if t.size < 2:
            return 0.0, 0.0
        cu = np.trapezoid(dev.R[0] * self.i_coil[:k + 1] ** 2, t)
        ed = np.trapezoid(dev.core.R_eddy * self.i_eddy[:k + 1] ** 2, t) if dev.eddy else 0.0
        return float(cu), float(ed)

    def crossings(self) -> np.ndarray:
        """The moments U_C passes zero going up (linear interpolation between the record's samples)."""
        v, t = self.u_c, self.t
        k = np.flatnonzero((v[:-1] < 0) & (v[1:] >= 0))
        return t[k] - v[k] * (t[k + 1] - t[k]) / (v[k + 1] - v[k])

    def peaks(self) -> np.ndarray:
        """The record's samples where U_C has a positive maximum (the cursors' places on the ring's peaks)."""
        v = self.u_c
        k = np.flatnonzero((v[1:-1] > v[:-2]) & (v[1:-1] >= v[2:]) & (v[1:-1] > 0))
        return k + 1

    def last_period(self, t: float):
        """The time between the last two upward zero crossings of U_C at or before t (s), or None."""
        z = self.crossings()
        z = z[z <= t + 1e-12]
        return float(z[-1] - z[-2]) if z.size >= 2 else None

    def amplitude(self, t: float):
        """The largest |U_C| over the last period before t (or since the start)."""
        k = self.index(t)
        T_ = self.last_period(t)
        if T_ is None:
            return float(np.max(np.abs(self.u_c[:k + 1])))
        lo = self.index(max(0.0, self.t[k] - T_))
        return float(np.max(np.abs(self.u_c[lo:k + 1])))

    def thomson(self):
        """2π√(LC) with the coil's single inductance where it has one (the air coil's printed value, the open core's
        3-D secant value) and the capacitor's marked C; None on the closed core (no single L)."""
        if self.core == "closed":
            return None
        return kit.thomson_period(self.coil_info["L"], self.C)


# ------------------------------------------------------------------------------------------------------------------
# the series circuit on the generator (forced oscillations)

GEN = "tek_afg1022"
N_PER = 400              # samples per period of a steady state (the scope's two periods: 800)
EARTH_R, EARTH_L = 0.1, 1e-6   # Ω, H per earth path (a power cord's protective conductor and a probe's ground lead: the
                               # bench's stated values, no document gives them; E-M4: the outcome changes < 1 % in the
                               # current for a tenfold resistance)
TOL_LOOSE = dict(reltol=1e-4, vabstol=1e-6, iabstol=1e-9, error_norm="states")
TOL_TIGHT = dict(reltol=1e-5, vabstol=1e-7, iabstol=1e-10, error_norm="states")
CLOSE_LOOSE, CLOSE_TIGHT = 1e-3, 1e-3
MAX_LOOSE, MAX_TIGHT = 80, 8
MAX_TIGHT_SERIES = 12      # the series circuit on the iron: a few frequencies need more tight periods to close (measured)
VM_PLACES = {"R": ("a", "l"), "coil": ("l", "m"), "C": ("m", "cb"), "all": ("a", "cb"), "RL": ("a", "m")}


class Anderson:
    """Anderson's mixing (type II, memory ``m``) of a fixed-point map x → P(x) on scaled unknowns: the next start from
    the last starts and their maps' ends (as S32's run-in; here on every unknown). It only chooses where the next
    period starts: each period is still a run of the circuit, and the state shown is a period that closes by itself."""

    def __init__(self, scale: np.ndarray, m: int = 4):
        self.s = np.asarray(scale, float)
        self.m = int(m)
        self.X, self.F = [], []

    def next(self, x: np.ndarray, end: np.ndarray) -> np.ndarray:
        xs, fs = x / self.s, (end - x) / self.s
        self.X.append(xs)
        self.F.append(fs)
        del self.X[:-(self.m + 1)], self.F[:-(self.m + 1)]
        nxt = xs + fs
        if len(self.X) >= 2:
            dX = np.column_stack([self.X[-1] - self.X[-1 - j] for j in range(1, len(self.X))])
            dF = np.column_stack([self.F[-1] - self.F[-1 - j] for j in range(1, len(self.F))])
            g = np.linalg.lstsq(dF, fs, rcond=1e-10)[0]
            nxt = xs + fs - (dX + dF) @ g
        return nxt * self.s


def closure(X: np.ndarray, x0: np.ndarray, x1: np.ndarray, atol: np.ndarray, tol: float) -> float:
    """max over the unknowns of |x(T) − x(0)| over (the unknown's largest magnitude in the period + its absolute
    tolerance / tol): the engine's measure of a period's closure (``Circuit.periodic``)."""
    amp = np.maximum(np.max(np.abs(X), axis=0), np.maximum(np.abs(x0), np.abs(x1)))
    return float(np.max(np.abs(x1 - x0) / (amp + atol / tol)))


class Series:
    """The series circuit of one set-up: the AFG1022's sine of ``Vpp`` (its display, High Z: the EMF) behind its 50 Ω,
    the resistor ``R`` (Ω; 0: a lead), the coil (``coil``, ``core``: "none" or "closed"), the capacitor ``C`` (F) and a
    lead back to the generator's return; the steady state at each frequency of ``freqs`` (Hz, increasing).

    ``lab``: None (Explore: the scope's CH1 on the generator's output, CH2 on the capacitor, both referenced to the
    return) or {"vm": a key of ``VM_PLACES``, "clip": "return" | "far"} (Lab work: an 87V on AC amperes, mA input, in
    series after the generator; an 87V on AC volts across the part; CH2's tip on the coil's near end, its reference
    clip at the return or at the coil's far end; the instruments' earthed returns joined through the mains earth)."""

    def __init__(self, coil: str, core: str, C: float, R: float, Vpp: float, freqs, *, lab: dict | None = None,
                 le: float = 0.48, lazy: bool = False):
        self.coil, self.core, self.C, self.R, self.Vpp, self.le = coil, core, float(C), float(R), float(Vpp), le
        self.freqs = [float(f) for f in freqs]
        self.lab = lab
        self.gen = M.FunctionGenerator(GEN)
        self.scope = M.Oscilloscope(SCOPE, PROBE)
        self.meter = M.Multimeter("fluke_87v")
        self.linear = core != "closed"
        self.device = None
        self.results = {}
        self._x = None
        if not lazy:
            for f in self.freqs:
                self.at(f)

    # the circuit at one frequency (the generator's sine at f; the core's device kept from one to the next)
    def _circuit(self, f: float):
        parts = self.gen.elements("G", "g", "0", waveform=K.Sine(f, peak=self.Vpp / 2.0), load_setting="highz")
        a = "g"
        r_lead = kit.lead()
        if self.lab:
            a = "a"
            parts += M.MeterPart(self.meter, "AM", "g", "a", role="ammeter", terminal="mA").elements()
        parts += kit.resistor("R1", self.R, a, "l")[0]
        if self.core == "closed":
            if self.device is None:
                el, info = kit.coil_parts("L1", self.coil, "l", "m", "closed", le=self.le)
                self.device = info["device"]
                self.coil_info = info
                parts += el
            else:
                from lfphys.theories.models import iron_core as IC
                parts.append(IC.as_iron_element(self.device, "L1", "l", "m"))
        else:
            el, self.coil_info = kit.coil_parts("L1", self.coil, "l", "m", self.core, le=self.le)
            parts += el
        cel, self.cap = kit.capacitor("C1", self.C, "m", "cb")
        parts += cel
        parts.append(K.Resistor("W1", "cb", "0", r_lead))
        parts += self.scope.probe("P1", "g", "0", attenuation=10)
        if self.lab:
            ref = "0" if self.lab["clip"] == "return" else "m"
            parts += self.scope.probe("P2", "l", ref, attenuation=10)
            na, nb = VM_PLACES[self.lab["vm"]]
            parts += M.MeterPart(self.meter, "VM", na, nb, role="voltmeter", capacitance=True).elements()
            bonds = [(GEN, "0"), (SCOPE, "0"), (SCOPE, ref)]
            parts += M.earth_bonds("E", bonds, r=EARTH_R, inductance=EARTH_L)
            self.earth_nodes = {f"E.{j}.{key}": node for j, (key, node) in enumerate(bonds)}
        else:
            parts += self.scope.probe("P2", "m", "0", attenuation=10)
        c = K.Circuit()
        c.add(*parts)
        c.compile()
        return c

    def at(self, f: float) -> dict:
        """The steady state at f (computed once; frequencies in increasing order for the iron core's continuation)."""
        if f in self.results:
            return self.results[f]
        c = self._circuit(f)
        T_ = 1.0 / f
        tp = np.linspace(0.0, T_, N_PER + 1)
        if self.linear:
            g = next(e for e in c.elements if e.name == "G")
            g.ac = -1j * g.w.value(0.25 * T_)            # the sine's phasor (v = Re(V e^{jωt}) = peak·sin ωt)
            ac = c.ac([f], at=np.zeros(c.N))
            w = 2.0 * math.pi * f
            ph = np.exp(1j * w * tp)
            v = {n: np.real(np.asarray(a)[0] * ph) for n, a in ac["v"].items()}
            v["0"] = np.zeros_like(tp)
            i = {}
            for n, a in ac["i"].items():
                a = np.asarray(a)
                i[n] = np.real((a[0] if a.ndim == 1 else a[0, 0]) * ph)
            Vp = {n: complex(np.asarray(a)[0]) for n, a in ac["v"].items()}
            Vp["0"] = 0j
            Ip = {n: complex(np.asarray(a)[0] if np.asarray(a).ndim == 1 else np.asarray(a)[0, 0])
                  for n, a in ac["i"].items()}
            res = {"t": tp, "v": v, "i": i, "info": {"method": "ac", "periods": 0}, "V": Vp, "I": Ip}
        else:
            res = self._steady_iron(c, f, tp)
        res["f"] = f
        res["i_coil"] = kit.coil_current(res["i"], "L1", self.core)
        self.results[f] = res
        return res

    def _steady_iron(self, c, f, tp):
        T_ = 1.0 / f
        x = np.zeros(c.N) if self._x is None else self._x
        atol = np.asarray(c._atol(TOL_TIGHT["vabstol"], TOL_TIGHT["iabstol"]), float)
        info = {"method": "run", "loose": 0, "tight": 0, "steps": 0}
        res = None
        for kind, tol, lim, close in (("loose", TOL_LOOSE, MAX_LOOSE, CLOSE_LOOSE),
                                      ("tight", TOL_TIGHT, MAX_TIGHT_SERIES, CLOSE_TIGHT)):
            acc = None
            for _ in range(lim):
                tr = c.transient(T_, t0=0.0, start=x, t_points=tp if kind == "tight" else None, **tol)
                ch = tr.run()
                info[kind] += 1
                info["steps"] += tr.stats["steps"]
                x0, x1 = np.asarray(tr.x_start, float), tr.x.copy()
                Xp = np.asarray(ch["x"])
                cl = closure(Xp, x0, x1, atol, 1e-6)
                if kind == "tight":
                    res = (ch, cl, tr)
                if cl <= close:
                    x = x1
                    break
                if kind == "loose":
                    if acc is None:
                        acc = Anderson(np.max(np.abs(Xp), axis=0) + atol / 1e-6)
                    x = acc.next(x0, x1)
                    info["anderson"] = info.get("anderson", 0) + 1
                else:
                    x = x1
        ch, cl, tr = res
        self._x = x
        info.update(closure=cl, tellegen=float(tr.tellegen), energy=tr.energy()["relative"])
        t = np.asarray(ch["t"], float)
        if t.size != tp.size:
            raise RuntimeError(T("the solver did not report the period's samples"))
        v = {k: np.asarray(a, float) for k, a in ch["v"].items()}
        v["0"] = np.zeros_like(t)
        i = {k: _one(a) for k, a in ch["i"].items()}
        X = np.asarray(ch["x"])
        U = list(c.unknowns)
        led = tr.energy()["elements"]["L1"]
        dev = self.device
        info["hyst_J"] = None
        return {"t": t, "v": v, "i": i, "info": info, "X": X, "unknowns": U,
                "phi": X[:, U.index("L1.phi")], "ledger_L1": led}

    # --- what a steady state gives -----------------------------------------------------------------------------
    def rms(self, f: float, y) -> float:
        r = self.at(f)
        return float(M.window_stats(r["t"], y, 0.0, 1.0 / f)["rms"])

    def summary(self, f: float) -> dict:
        """The steady state's rms values (A, V), the current's phase against the generator's terminal voltage (deg,
        positive: the current leads) and the moment of the current's peak (the schematic's)."""
        r = self.at(f)
        t, v, i = r["t"], r["v"], r["i_coil"]
        w = 2.0 * math.pi * f
        T_ = 1.0 / f

        def phasor(y):
            y = np.asarray(y, float)
            # the fundamental by the trapezoid rule over the period's N_PER intervals (exact for its harmonics < N/2)
            return 2.0 / N_PER * np.sum(y[:-1] * np.exp(-1j * w * t[:-1]))
        ug = v["g"] - v["0"]
        if "V" in r:          # a linear bench: the rms values from its phasors (exact; the samples are for drawing)
            Vp = r["V"]
            ia = r["I"]["L1"] + (r["I"]["L1.Rp"] if "L1.Rp" in r["I"] else 0.0)
            ga = Vp["g"]
            q = 1.0 / math.sqrt(2.0)
            out = {"I": abs(ia) * q, "U_g": abs(ga) * q, "U_R": abs(Vp[self._a()] - Vp["l"]) * q,
                   "U_L": abs(Vp["l"] - Vp["m"]) * q, "U_C": abs(Vp["m"] - Vp["cb"]) * q}
        else:
            ia = phasor(i)
            ga = phasor(ug)
            out = {"I": self.rms(f, i), "U_g": self.rms(f, ug), "U_R": self.rms(f, v[self._a()] - v["l"]),
                   "U_L": self.rms(f, v["l"] - v["m"]), "U_C": self.rms(f, v["m"] - v["cb"])}
        out.update(phase=math.degrees(math.atan2((ia / ga).imag, (ia / ga).real)), k_peak=int(np.argmax(i[:-1])), T=T_)
        return out

    def _a(self):
        return "a" if self.lab else "g"


# ------------------------------------------------------------------------------------------------------------------
# the transformer on the school's AC supply

F_MAINS = 50.0
SUPPLY_AC = "block_vc_10_1_9"
#: the loads: a PHYWE slide rheostat at its whole winding (10 Ω: 06110-03, rated 4 A; 100 Ω: 06114-03, 1.25 A), the
#: 10 Ω one's slider at a tenth for 1 Ω, a lead for the short (design §3.2 named PR02 resistors: a 2 W PR02 of 10 Ω
#: carrying the 0.6 A of 562 13 → 13 would take 3.7 W, its film above the sheet's 250 °C: the bench takes rheostats)
LOADS = {"open": None, "r100": ("phywe_06114_03", 1.0), "r10": ("phywe_06110_03", 1.0), "r1": ("phywe_06110_03", 0.1),
         "short": "lead"}
LOAD_OHM = {"open": math.inf, "r100": 100.0, "r10": 10.0, "r1": 1.0, "short": 0.0}
R_GROUND = 0.1           # Ω: the scope's two probe ground leads in series (its channels share one ground; no data)


class Transformer:
    """Two of LD's coils on the U-core: ``primary``, ``secondary`` (keys of ``kit.COILS``), ``yoke`` (True: the closed
    core with its yoke; False: removed), ``load`` (a key of ``LOADS``), ``le`` (the core's mean path, m),
    ``leak_scale`` (the 3-D leakage inductances times this factor: their numerical uncertainty's ends, review R-S4b T1;
    1 on every screen); ``lab``
    None (Explore: the scope only) or {"vm1": "coil" | "supply", "am": None | "A"} (Lab work: an 87V on AC volts across
    the primary at the coil's sockets or at the supply's, a second across the secondary; with "am" an 87V on AC
    amperes, A input, in each winding's circuit (part 4), without them the voltmeters alone (part 3))."""

    def __init__(self, primary: str, secondary: str, yoke: bool, load: str, *, le: float = 0.48,
                 lab: dict | None = None, phase_deg: float | None = None, leak_scale: float = 1.0):
        self.primary, self.secondary, self.yoke, self.load, self.le, self.lab = primary, secondary, bool(yoke), load, \
            float(le), lab
        cp, cs = kit.COILS[primary], kit.COILS[secondary]
        self.N1, self.N2 = cp["turns"], cs["turns"]
        r_lead = kit.lead()
        te = M.transformer_t_equivalent(SUPPLY_AC, F_MAINS)
        ph = (90.0 - te["E_phase_deg"]) if phase_deg is None else phase_deg   # the EMF at its peak at t = 0: no inrush
        parts = M.school_ac_supply("AC", "sa", "sb", key=SUPPLY_AC, f=F_MAINS, phase_deg=ph)
        meter = M.Multimeter("fluke_87v")
        self.meter = meter
        p_in = "sa"
        self.am = lab.get("am") if lab else None
        if self.am:
            parts += M.MeterPart(meter, "AM1", "sa", "q", role="ammeter", terminal=self.am).elements()
            p_in = "q"
        parts += [K.Resistor("W1", p_in, "p1", r_lead), K.Resistor("W2", "p2", "sb", r_lead)]
        if self.yoke:
            Ls1, Ls2 = (leak_scale * x for x in kit.leakage(primary, secondary))
            self.core = kit.iron_core(le)
            from lfphys.theories.models import iron_core as IC
            self.device = IC.IronTransformer((self.N1, self.N2), (cp["R"], cs["R"]), (Ls1, Ls2), self.core)
            parts.append(IC.as_iron_element(self.device, "T", "p1", "p2", "s1", "s2"))
            self.Ls = (Ls1, Ls2)
        else:
            op = kit.open_pair(primary, secondary)
            self.open = op
            k = op["M"] / math.sqrt(op["L11"] * op["L22"])
            parts.append(K.Coupled("T", [("p1", "p2"), ("s1", "s2")], [op["L11"], op["L22"]], k,
                                   dcr=[cp["R"], cs["R"]]))
            self.device = None
        s_out = "s1"
        if self.am:
            parts += M.MeterPart(meter, "AM2", "s1", "s3", role="ammeter", terminal=self.am).elements()
            s_out = "s3"
        self.s_out = s_out
        ld = LOADS[load]
        self.rheostat = None
        if ld == "lead":
            parts += [K.Resistor("WL", s_out, "s2", 2 * r_lead)]
        elif ld is not None:
            from lfphys.theories.models import circuit_parts as CP
            parts += [K.Resistor("W3", s_out, "s4", r_lead), K.Resistor("W4", "s5", "s2", r_lead)]
            self.rheostat = CP.Rheostat("RL", "s4", "s5", "s6", key=ld[0], x=ld[1], deviation=0.0)
            parts.append(self.rheostat)
        self.scope = M.Oscilloscope(SCOPE, PROBE)
        parts += self.scope.probe("P1", "p1", "p2", attenuation=10) + self.scope.probe("P2", "s1", "s2", attenuation=10)
        # the scope's ground: its two probes' reference leads, each from a winding's lower end to the scope's chassis
        # (earthed; the Block VC and the coils float, so nothing else is earthed and no current flows there)
        parts += [K.Resistor("GND1", "p2", "0", R_GROUND / 2), K.Resistor("GND2", "s2", "0", R_GROUND / 2)]
        if lab:
            a, b = ("p1", "p2") if lab["vm1"] == "coil" else ("sa", "sb")
            parts += M.MeterPart(meter, "VM1", a, b, role="voltmeter", capacitance=True).elements()
            # voltmeter 2 at the load's terminals: after ammeter 2 where there is one (as it is wired on the bench)
            parts += M.MeterPart(meter, "VM2", s_out, "s2", role="voltmeter", capacitance=True).elements()
        self.circuit = K.Circuit()
        self.circuit.add(*parts)
        self.circuit.compile()
        self.T = 1.0 / F_MAINS
        self.tp = np.linspace(0.0, self.T, N_PER + 1)
        if self.yoke:
            self._steady_iron()
        else:
            self._steady_ac()

    def _steady_ac(self):
        c = self.circuit
        src = next(e for e in c.elements if e.name == "AC")
        # the source's phasor: its sine peak·sin(ωt + φ) = Re(−j·peak·e^{jφ} e^{jωt})
        src.ac = -1j * src.w.peak * complex(math.cos(src.w.phase), math.sin(src.w.phase))
        ac = c.ac([F_MAINS], at=np.zeros(c.N))
        ph = np.exp(1j * 2.0 * math.pi * F_MAINS * self.tp)
        self.v = {n: np.real(np.asarray(a)[0] * ph) for n, a in ac["v"].items()}
        self.v["0"] = np.zeros_like(self.tp)
        self.i, self.i_full = {}, {}
        for n, a in ac["i"].items():
            a = np.asarray(a)
            self.i[n] = np.real((a[0] if a.ndim == 1 else a[0, 0]) * ph)
            if a.ndim > 1:
                self.i_full[n] = np.real(a[0][None, :] * ph[:, None])
        X = np.asarray(ac["x"])[0]
        U = list(c.unknowns)
        self.phasors = {"i1": X[U.index("T.i1")], "i2": X[U.index("T.i2")]}
        self.Vp = {n: complex(np.asarray(a)[0]) for n, a in ac["v"].items()}
        self.Vp["0"] = 0j
        self.i1 = np.real(self.phasors["i1"] * ph)
        self.i2 = np.real(self.phasors["i2"] * ph)
        self.info = {"method": "ac", "closure": 0.0}
        self.hyst_W = None
        self.eddy_W = None
        G = self.open["G"]
        if G is not None:
            w = 2.0 * math.pi * F_MAINS
            Ip = np.array([self.phasors["i1"], self.phasors["i2"]])
            # the laminations' classical eddy loss the circuit leaves out: P = <i̇ᵀ G i̇> = ½ω² Re(Iᴴ G I) (windings'
            # senses: the 3-D M < 0 for the same sense on opposite legs, the circuit's dots make it > 0)
            Gs = np.array(G, float) * np.array([[1.0, -1.0], [-1.0, 1.0]])
            self.eddy_left_out_W = float(0.5 * w * w * np.real(np.conj(Ip) @ Gs @ Ip))
        else:
            self.eddy_left_out_W = None

    def _steady_iron(self):
        c = self.circuit
        x = np.zeros(c.N)
        atol = np.asarray(c._atol(TOL_TIGHT["vabstol"], TOL_TIGHT["iabstol"]), float)
        info = {"method": "run", "loose": 0, "tight": 0, "steps": 0}
        res = None
        t0 = 0.0
        start = "zero"
        for kind, tol, lim, close in (("loose", TOL_LOOSE, MAX_LOOSE, CLOSE_LOOSE),
                                      ("tight", TOL_TIGHT, MAX_TIGHT, CLOSE_TIGHT)):
            acc = None
            for _ in range(lim):
                h0 = self.core.hysteresis_loss
                tp = (t0 + self.tp) if kind == "tight" else None
                tr = c.transient(t0 + self.T, t0=t0, start=start, t_points=tp, **tol)
                ch = tr.run()
                info[kind] += 1
                info["steps"] += tr.stats["steps"]
                x0, x1 = np.asarray(tr.x_start, float), tr.x.copy()
                Xp = np.asarray(ch["x"])
                cl = closure(Xp, x0, x1, atol, 1e-6)
                if kind == "tight":
                    res = (ch, cl, tr, self.core.hysteresis_loss - h0)
                t0 = t0 + self.T
                if cl <= close:
                    start = x1
                    break
                if kind == "loose" and info["loose"] >= 2:
                    if acc is None:
                        acc = Anderson(np.max(np.abs(Xp), axis=0) + atol / 1e-6)
                    start = acc.next(x0, x1)
                    info["anderson"] = info.get("anderson", 0) + 1
                else:
                    start = x1
        ch, cl, tr, hyst = res
        info.update(closure=cl, tellegen=float(tr.tellegen), energy=tr.energy()["relative"])
        self.info = info
        self.t_run = np.asarray(ch["t"], float)
        if self.t_run.size != self.tp.size:
            raise RuntimeError(T("the solver did not report the period's samples"))
        self.v = {k: np.asarray(a, float) for k, a in ch["v"].items()}
        self.v["0"] = np.zeros_like(self.tp)
        self.i = {k: _one(a) for k, a in ch["i"].items()}
        self.i_full = {k: np.asarray(a, float) for k, a in ch["i"].items()}
        X = np.asarray(ch["x"])
        U = list(c.unknowns)
        self.i1, self.i2 = X[:, U.index("T.i1")], X[:, U.index("T.i2")]
        self.phi = X[:, U.index("T.phi")]
        self.ie = X[:, U.index("T.ie")] if "T.ie" in U else np.zeros_like(self.tp)
        self.hyst_W = hyst * F_MAINS
        self.eddy_W = float(M.window_stats(self.tp, self.core.R_eddy * self.ie ** 2, 0.0, self.T)["mean"])
        self.eddy_left_out_W = None
        # the magnetising current referred to the primary: the core's mmf over N1 (with the eddy winding's current)
        self.i_mag = (self.N1 * self.i1 + self.N2 * self.i2 + self.ie) / self.N1

    # --- the readings ---------------------------------------------------------------------------------------------
    def rms(self, y) -> float:
        return float(M.window_stats(self.tp, np.asarray(y, float), 0.0, self.T)["rms"])

    def mean(self, y) -> float:
        return float(M.window_stats(self.tp, np.asarray(y, float), 0.0, self.T)["mean"])

    def summary(self) -> dict:
        v = self.v
        u1 = v["p1"] - v["p2"]
        u2 = v["s1"] - v["s2"]
        cp, cs = kit.COILS[self.primary], kit.COILS[self.secondary]
        if not self.yoke:     # linear: from the phasors (exact)
            V, q = self.Vp, 1.0 / math.sqrt(2.0)
            u1p, u2p = V["p1"] - V["p2"], V["s1"] - V["s2"]
            i1p, i2p = self.phasors["i1"], self.phasors["i2"]
            rms = {"U1": abs(u1p) * q, "U2": abs(u2p) * q, "U_supply": abs(V["sa"] - V["sb"]) * q, "I1": abs(i1p) * q,
                   "I2": abs(i2p) * q, "P1": 0.5 * (u1p * i1p.conjugate()).real,
                   "P2": -0.5 * (u2p * i2p.conjugate()).real}
        else:
            rms = {"U1": self.rms(u1), "U2": self.rms(u2), "U_supply": self.rms(v["sa"] - v["sb"]),
                   "I1": self.rms(self.i1), "I2": self.rms(self.i2), "P1": self.mean(u1 * self.i1),
                   "P2": -self.mean(u2 * self.i2)}
        out = {**rms, "Pcu1": cp["R"] * rms["I1"] ** 2, "Pcu2": cs["R"] * rms["I2"] ** 2,
               "P_hyst": self.hyst_W, "P_eddy": self.eddy_W, "P_eddy_left_out": self.eddy_left_out_W}
        out["ratio"] = out["U2"] / out["U1"] if out["U1"] > 0 else None
        out["n"] = self.N2 / self.N1
        out["I_ratio"] = out["I1"] / out["I2"] if out["I2"] > 1e-12 else None
        if self.yoke:
            out["B_hat"] = float(np.max(np.abs(self.phi))) / self.core.shape.Ae
            out["I_mag"] = self.rms(self.i_mag)
        else:
            out["B_hat"] = None
            out["I_mag"] = None
        out["eff"] = out["P2"] / out["P1"] if out["P1"] > 0 and self.load != "open" else None
        return out


# ------------------------------------------------------------------------------------------------------------------
# the power line model: LD Didactic's own «Overhead line model» VP3.4.5.8 (Explore «Power line»: design §3.2, FRP
# «Модель линии электропередачи»; step W46b, the owner's choice of 2026-12-12 to replace the first variant, review
# R-S4c P3). Its Lab Doc P3.4.5.8 (labdocs.leylab.de, read 2026-12-12; every quotation here re-checked word for word against the copies saved
# then, 2026-12-13, review R-S4d D1): «2 Coil, 250 turns 56213», «2 Coil, 1 000 turns 56215», «2 Resistor
# 47 Ohm, STE 2/19 57728», «8 Connecting lead, 32 A, 50 cm», «4 Connecting lead, 32 A, 100 cm», «Bulbs 2,5 V/0,1 A/0,25
# W, E10», «2 U-core with yoke 56211», «AC/DC power supply 0...12 V/3 A 521488»; «connect one 47 Ω resistor to two
# connecting leads and attach it as a “long line”»; the supply «set it to 8 V» directly and through 250 : 1000, «6 V»
# through 125 : 1000 («re-plug the coils with 250 turns to halve them to 125 turns (terminals A and M)»), «Note: At 8 V,
# the lamp may burn out.» (in the Lab Doc that note follows the 1 : 8 step's «Switch on the power supply and set it to
# 6 V. Observe the lamp and record the observation.»)

#: LD 505 11 «Bulbs 2,5 V/0,1 A/0,25 W, E10» (shop page: «Voltage: 2,5 V», «Current: 0,1 A», «Power: 0,25 W»): only its
#: rating is published; the filament is sized from it at an assumed operating temperature (the engine's precedent for
#: the MN 3.5-0.26: 2500 K; 2300 and 2700 K the stated sensitivity)
LAMP_RATING = {"V": 2.5, "P": 0.25, "T_op": 2500.0}
LAMP_T_SENS = (2300.0, 2700.0)
#: LD's leads 501 28 / 501 33: «Conductor cross-section: 2.5 mm²», «Contact resistance: 1.8 mΩ», 50 and 100 cm
LD_LEAD_AREA, LD_LEAD_CONTACT = 2.5e-6, 1.8e-3
#: LD's STE 2/19 resistors in each of the line's two conductors (shop pages): 577 20 «Resistor, 10 Ω» «Load capacity:
#: 1.4 W», 577 28 «Resistor 47 Ohm» «Load capacity: 2 W», 577 32 «Resistor 100 Ohm» «Load capacity: 2 W», each
#: «Tolerance: 5%»; 0: the leads alone
LINE = {0: None, 10: ("577 20", 1.4), 47: ("577 28", 2.0), 100: ("577 32", 2.0)}
#: the transmission: directly, or 562 13 (250 turns, terminals A–E; or 125, A–M) → 562 15 (1000) at the supply and back
TRANSMISSION = {"direct": None, "x4": "562_13", "x8": "562_13_AM"}
SUPPLY_V = (6.0, 8.0)      # V rms: the 521 488's AC settings LD uses («2/4/6/8/10/12 V»)
#: LD's 562 13 between A and M: 125 of its 250 turns, the inner half of its layers (``ms_tables.TAPS``); its resistance
#: the turns' fraction of the printed «0.6 Ω approx.» (an assumption: the inner turns are shorter, the winding's
#: geometry (``iron_core.LD_WINDING``) would give 0.27 Ω)
TAP = {"turns": 125, "R": 0.3, "I_max": 5.0}
#: the filaments' distance from their steady temperature at the start of the period shown, relative: the change over
#: the period d over (1 − q), q the period map's decay ratio from the last two periods (the secant's slope; never below
#: its held-at-voltage bound; review R-S4c N1); the check «steady»
TOL_LAMP = 1e-5
TOL_LAMP_LOOSE = 1e-4
MAX_TIGHT_LINE = 16
#: the direct line's lamp voltage against its quasi-static closed form (``line_closed_form``): the run's filament ripples
#: at 100 Hz, which the closed form leaves out
LINE_CF_TOL = 2e-3
#: every point's lamp voltage, filament mean temperature and peak against ``ripple_closed_form`` (the network's 50 Hz
#: Thevenin equivalent driving the filament's own equations; relative). Measured on the 19 shown points (step W46c,
#: 2026-12-13): directly ≤ 3.2·10⁻⁵ (U), 8·10⁻⁶ (T, T_max); through the transformers ≤ 1.73·10⁻³ (U), 5.9·10⁻⁴ (T, 1.9
#: K), 1.29·10⁻³ (T_max, 4.4 K): the magnetising currents' harmonics, which the Thevenin equivalent leaves out (review
#: R-S4d T2: 1 % was 5.8 × the worst gap); the filament's life estimate (its evaporation over the period's samples):
#: directly ≤ 8·10⁻⁴, through the transformers ≤ 2.7·10⁻² (the run's peaks a few kelvin hotter: the life is exponential
#: in the temperature)
LINE_RIPPLE_TOL = {"direct": {"U": 1e-4, "T": 1e-4, "T_max": 1e-4, "life": 2e-3},
                   "xfmr": {"U": 3e-3, "T": 1e-3, "T_max": 2e-3, "life": 5e-2}}
#: the demonstration time (the owner's choice of 2026-12-13, review R-S4d P1): a point whose filament's life estimate
#: (``Filament.life_bound``: tungsten's evaporation, the fraction ``Filament.LIFE_F`` of its diameter) has its shorter
#: end (the assumed operating temperature at 2700 K) under it is shown with the state «a real bulb may burn out …»
#: (it is not refused: the melting point refuses)
LIFE_DEMO_S = 600.0
#: the empirical lamp-life law life ∝ V⁻ⁿ (Fink and Beaty, n = 16; lamp catalogues 12–13), stated for a few per cent
#: around the rating: the life estimate's order of magnitude beside it (an information check), n from 12 to 16
LIFE_LAW_N = (12.0, 16.0)
LEAD_GAP = 0.05            # m: the line's two conductors apart (an assumption: laid loosely side by side on the bench)
LINE_LENGTH = 2.0          # m: each conductor two 100 cm leads (LD: «one 47 Ω resistor to two connecting leads»)


def lamp_filament(T_op: float | None = None):
    """A fresh LD 505 11 filament (``circuit_devices.Filament.from_rating``, its own object: a burn-out is its state)."""
    from lfphys.theories.models import circuit_devices as CD
    r = LAMP_RATING
    return CD.Filament.from_rating(r["V"], r["P"], r["T_op"] if T_op is None else float(T_op), name="ld_505_11")


def ld_lead(length: float) -> float:
    """One LD lead (Ω): its copper (2.5 mm², 20 °C) and the printed contact resistance."""
    from lfphys.core import data as D
    return D.copper_wire_resistance(length, LD_LEAD_AREA, 20.0) + LD_LEAD_CONTACT


def coil(key: str) -> dict:
    """LD's coils, and 562 13's A–M tap (``TAP``)."""
    if key == "562_13_AM":
        return {**kit.COILS["562_13"], **TAP}
    return kit.COILS[key]


def line_capacitance() -> float:
    """The capacitance between the line's two conductors (F): a parallel pair of round conductors in air,
    C = πε₀l/acosh(D/d), d the copper's diameter (2.5 mm²), l = ``LINE_LENGTH``, D = ``LEAD_GAP`` (assumed; the
    insulation's permittivity left out). About 14 pF: at 50 Hz it takes below 10⁻⁵ of the line's current (up to
    7·10⁻⁶ through 1 : 8, where the line runs at 43 V). It is in the circuit because two windings in series with no
    capacitance at their nodes have one current, which the solver cannot start from (an index-2 structure)."""
    from scipy.constants import epsilon_0
    d = math.sqrt(4.0 * LD_LEAD_AREA / math.pi)
    return math.pi * epsilon_0 * LINE_LENGTH / math.acosh(LEAD_GAP / d)


R_FLOAT = 1e3              # Ω: the line between the two transformers and the supply's loop float (no document gives their
                           # insulation to earth); the solver needs their potential fixed: this resistance from each to the
                           # scope's earthed chassis (undrawn; one connection per circuit closes no loop, so it carries no
                           # current whatever its value). 10¹², 10⁹ and 10⁶ Ω beside LD's 5 mΩ leads left a period's
                           # restart singular (measured: no step converged)


def line_leakage(primary: str, secondary: str) -> tuple:
    """(L_σ1, L_σ2) of a pair with the yoke on, from the 3-D table (``ms_tables``, the A–M tap's pairs computed for this
    screen). The step-down pair (1000 turns as primary) takes the step-up pair's values with the windings' roles
    exchanged: the U-core's two legs are alike, and the table's own exchanged pairs agree within 0.02 % (562 13 ↔ 562 14)
    and 0.1 % (562 14 ↔ 562 18), inside its ±1.5 % (tests/test_s46_line.py)."""
    if f"on:{primary}:{secondary}" in kit.TABLE:
        return kit.leakage(primary, secondary)
    a, b = kit.leakage(secondary, primary)
    return b, a


class PowerLine:
    """LD's «Overhead line model» on the bench: the 521 488's AC output set to ``U_set`` (V rms; an ideal 50 Hz source:
    its instruction sheet prints no output impedance, stated), two 50 cm leads to the station's end, the line — each of
    its two conductors two 100 cm leads with an STE resistor of ``R_line`` Ω (0: the leads alone) — and two 50 cm leads to
    the LD 505 11 lamp. ``transmission`` "direct", or "x4" / "x8": 562 13 between A and E (250 turns) or A and M (125) →
    562 15 (1000) on a U-core with its yoke at the station, two 50 cm leads to the line, two from the line to a second
    such transformer (1000 → 250 or 125) at the consumer. Each core is ``iron_core.IronTransformer`` with the 3-D leakage,
    as on the «Transformer» screen. The scope's CH1 on the supply's terminals, CH2 on the lamp, both reference leads on
    the scope's earthed chassis (``R_GROUND``). ``T_op``: the lamp's assumed operating temperature (sensitivity).

    The periodic steady state: a transient from the source's peak (no inrush), the filament at the temperature of the
    quasi-static closed form (``line_closed_form``; only a start: the run finds its own), each period from the last,
    Anderson's mixing of every unknown at the loose tolerance, then periods at the tight tolerance (the secant on the
    filament's temperature) until the period closes (``CLOSE_TIGHT``) and the filament is within ``TOL_LAMP`` of its
    steady temperature (by the periods' own decay ratio). Frames start from the period's end sample
    (``Simulation._frame_line``, review R-S4c N4)."""

    def __init__(self, transmission: str, R_line: float, U_set: float, *, le: float = 0.48, leak_scale: float = 1.0,
                 T_op: float | None = None):
        from lfphys.theories.models import circuit_devices as CD
        from lfphys.theories.models import iron_core as IC
        if transmission not in TRANSMISSION:
            raise ValueError(T("the transmission is direct or through 250 : 1000 or 125 : 1000, not {x}",
                               x=str(transmission)))
        if int(R_line) not in LINE or float(U_set) not in SUPPLY_V:
            raise ValueError(T("the line takes 0, 10, 47 or 100 Ω in each conductor, the supply 6 or 8 V"))
        self.transmission, self.R_line, self.U_set, self.le = transmission, float(R_line), float(U_set), float(le)
        self.xfmr = transmission != "direct"
        self.low = TRANSMISSION[transmission]
        r50, r100 = ld_lead(0.5), ld_lead(1.0)
        self.r50, self.r100 = r50, r100
        parts = [K.VSource("AC", "sa", "sb", K.Sine(F_MAINS, rms=self.U_set, phase_deg=90.0))]
        self.devices, self.cores = {}, {}
        if self.xfmr:
            parts += [K.Resistor("W1", "sa", "p1", r50), K.Resistor("W2", "p2", "sb", r50),
                      K.Resistor("W7", "s1", "ls", r50), K.Resistor("W8", "lsb", "s2", r50),
                      K.Resistor("W9", "lc", "q1", r50), K.Resistor("W10", "q2", "lcb", r50)]
            for name, (pc, sc), nodes in (("T1", (self.low, "562_15"), ("p1", "p2", "s1", "s2")),
                                         ("T2", ("562_15", self.low), ("q1", "q2", "u1", "u2"))):
                cp, cs = coil(pc), coil(sc)
                Ls = tuple(leak_scale * x for x in line_leakage(pc, sc))
                core = kit.iron_core(le)
                dev = IC.IronTransformer((cp["turns"], cs["turns"]), (cp["R"], cs["R"]), Ls, core)
                parts.append(IC.as_iron_element(dev, name, *nodes))
                self.devices[name], self.cores[name] = dev, core
            parts += [K.Resistor("W5", "u1", "la", r50), K.Resistor("W6", "lb", "u2", r50)]
        else:
            parts += [K.Resistor("W1", "sa", "ls", r50), K.Resistor("W2", "lsb", "sb", r50),
                      K.Resistor("W5", "lc", "la", r50), K.Resistor("W6", "lb", "lcb", r50)]
        # the line: each conductor two 100 cm leads (one element) and, beyond 0 Ω, an STE resistor at the consumer's end
        R = self.R_line
        self.part = LINE[int(R)]
        if R > 0:
            parts += [K.Resistor("W3", "ls", "ra", 2 * r100), K.Resistor("RL1", "ra", "lc", R),
                      K.Resistor("RL2", "lcb", "rb", R), K.Resistor("W4", "rb", "lsb", 2 * r100)]
        else:
            parts += [K.Resistor("W3", "ls", "lc", 2 * r100), K.Resistor("W4", "lcb", "lsb", 2 * r100)]
        self.C_line = line_capacitance()
        parts.append(K.Capacitor("CL", "lc", "lcb", self.C_line))     # the line's capacitance, at the consumer's end
        if self.xfmr:
            parts.append(K.Resistor("ISO", "lsb", "0", R_FLOAT))
        self.filament = lamp_filament(T_op)
        self.filaments = {"LP1": self.filament}
        parts.append(CD.as_element(self.filament, "LP1", "la", "lb"))
        r = LAMP_RATING
        self.vis_rated = self.filament.light(self.filament.steady_temperature(r["V"]))["visible_W"]
        self.lm_rated = self.filament.light(self.filament.steady_temperature(r["V"]))["lumens"]
        # the scope: one probe, CH1 on the lamp, its reference lead at the lamp's lower terminal. A second probe on the
        # supply would put its reference lead at the supply's lower terminal: the scope's two references share its
        # earthed chassis, which would short the line's back conductor (its 47 Ω) through the earth
        self.scope = M.Oscilloscope(SCOPE, PROBE)
        parts += self.scope.probe("P1", "la", "lb", attenuation=10)
        parts += [K.Resistor("GND1", "lb", "0", R_GROUND / 2)]
        if self.xfmr:   # the supply's loop floats too (an isolating transformer): its potential fixed like the line's
            parts.append(K.Resistor("ISO2", "sb", "0", R_FLOAT))
        self.circuit = K.Circuit()
        self.circuit.add(*parts)
        self.circuit.compile()
        self.T = 1.0 / F_MAINS
        self.tp = np.linspace(0.0, self.T, N_PER + 1)
        self.closed = line_closed_form(transmission, R_line, U_set, "magnetising" if self.xfmr else "network",
                                       T_op=T_op)
        if self.closed["T"] >= CD.Filament.T_MELT - 1.0:
            raise LampBurnsOut(self.closed, by="closed")
        # the burn-out by the second method, before any run of the network (step W46c): the filament's own periodic
        # state on the network's Thevenin equivalent; its 100 Hz ripple's peaks can pass the melting point when its
        # quasi-static mean does not. The run's own event (below and in ``_steady``) stays a second guard
        self.ripple = ripple_closed_form(transmission, R_line, U_set, T_op=T_op)
        if self.ripple["burns"]:
            raise LampBurnsOut(self.closed, by="ripple", ripple=self.ripple)
        self._steady()
        if self.filament.burnt:          # the run's own event: the filament reached the melting point on the way
            raise LampBurnsOut(self.closed, by="run")
        # the filament's life over the stated sensitivity of the assumed operating temperature (review R-E4c P1, the
        # coordinator's relay of 2026-12-13): the run gives the 2500 K value from its own samples; the 2300 K and 2700 K
        # ends come from the second method's periodic state of a filament sized at those temperatures (its samples;
        # ``ripple_closed_form``); at 2700 K a filament may melt (the end «melts»)
        self.life_ends = {T_: ripple_closed_form(transmission, R_line, U_set, T_op=T_) for T_ in LAMP_T_SENS}

    def _steady(self):
        c = self.circuit
        U = list(c.unknowns)
        self.unknowns = U
        x = np.zeros(c.N)
        lamp_ix = [U.index(f"{n}.T") for n in self.filaments]
        for k in lamp_ix:
            x[k] = self.closed["T"]
        # the filament's thermal time held at its voltage, C(T) over dP_rad/dT + U²·(dR/dT)/R² at the closed form's
        # operating point: a lower bound (review R-S4c N1: a series resistance lengthens it, up to 1.8× on this bench, since
        # the input power then falls less as the filament warms); the distance from the steady state is taken from the
        # periods' own decay ratio below, never with a shorter thermal time than this
        from lfphys.core import data as D
        f0, T0 = next(iter(self.filaments.values())), self.closed["T"]
        G = f0._dP(T0) + self.closed["U"] ** 2 * f0._dR(T0) / f0.resistance(T0) ** 2
        self.tau_voltage = f0.mass * D.tungsten_cp(T0) / G
        q_min = math.exp(-self.T / self.tau_voltage)
        atol = np.asarray(c._atol(TOL_TIGHT["vabstol"], TOL_TIGHT["iabstol"]), float)
        info = {"method": "run", "loose": 0, "tight": 0, "steps": 0, "ran_out": []}
        t0, start, res = 0.0, x, None
        hist = []            # (the filaments' temperature at a period's start, its change over the period)

        def decay():
            """The period map's decay ratio q of the filaments' temperature from the last two periods (the secant's
            slope s = Δd/ΔT₀ of a linear map: q = 1 + s), not below the held-at-voltage bound q_min; q_min without a
            usable pair."""
            if len(hist) >= 2:
                (Ta, da), (Tb, db) = hist[-2], hist[-1]
                if Tb != Ta:
                    q = 1.0 + (db - da) / (Tb - Ta)
                    if q < 0.999:
                        return max(q, q_min), True
            return q_min, False

        for kind, tol, n_max, close, tl in (("loose", TOL_LOOSE, MAX_LOOSE, CLOSE_LOOSE, TOL_LAMP_LOOSE),
                                            ("tight", TOL_TIGHT, MAX_TIGHT_LINE, CLOSE_TIGHT, TOL_LAMP)):
            acc = None
            done = False
            for _ in range(n_max):
                h0 = {n: core.hysteresis_loss for n, core in self.cores.items()}
                tr = c.transient(t0 + self.T, t0=t0, start=start, t_points=(t0 + self.tp) if kind == "tight" else None,
                                 **tol)
                ch = tr.run()
                if any(fl.burnt for fl in self.filaments.values()):
                    # the run's own burn-out event: a burnt filament is an open circuit, no glowing steady state
                    # is left to find (step W46c: the run used to go on for every remaining period, ~20 CPU-min)
                    raise LampBurnsOut(self.closed, by="run")
                info[kind] += 1
                info["steps"] += tr.stats["steps"]
                x0, x1 = np.asarray(tr.x_start, float), tr.x.copy()
                Xp = np.asarray(ch["x"])
                cl = closure(Xp, x0, x1, atol, 1e-6)
                T0, d = float(np.mean(x0[lamp_ix])), float(np.mean(x1[lamp_ix] - x0[lamp_ix]))
                hist.append((T0, d))
                q, measured = decay()
                # the period's start from the steady temperature, relative: |d|/(1 − q) over T
                dT = abs(d) / (1.0 - q) / abs(T0)
                if kind == "tight":
                    res = (ch, cl, dT, tr, {n: core.hysteresis_loss - h0[n] for n, core in self.cores.items()})
                    info.update(q=q, q_measured=measured, tau=-self.T / math.log(q))
                t0 += self.T
                # at the tight tolerance the distance counts only with a measured decay ratio (review R-S4d N2: the
                # held-at-voltage bound is the fastest decay, so it would underestimate the distance); otherwise one
                # more period gives the secant a usable pair
                if cl <= close and dT <= tl and (kind == "loose" or measured):
                    start = x1
                    done = True
                    break
                # the filaments' thermal time grows as they cool (about 28 ms near 2000 K, about 0.19 s near 1070 K
                # behind 100 Ω: the periods' own decay ratio, measured), so plain periods would close the electrical
                # states long before the temperature. Loose: Anderson's mixing of every unknown; tight: the secant on
                # the filament's temperature alone, every other unknown from the period's end (the cores' hysteresis makes the period map
                # rough at the tight tolerance: Anderson on every unknown wandered at 10⁻⁵ there, measured)
                if kind == "loose" and info[kind] >= 2:
                    if acc is None:
                        acc = Anderson(np.max(np.abs(Xp), axis=0) + atol / 1e-6)
                    start = acc.next(x0, x1)
                    info["anderson"] = info.get("anderson", 0) + 1
                elif kind == "tight":
                    start = x1.copy()
                    (Ta, da), (Tb, db) = hist[-2], hist[-1]
                    Tn = Tb + db
                    if info["tight"] >= 2 and db != da:
                        Tn = Tb - db * (Tb - Ta) / (db - da)
                        # never more than the plain step's distance to the steady state the decay ratio implies
                        step_max = abs(db) / (1.0 - q)
                        Tn = min(max(Tn, Tb - step_max), Tb + step_max)
                        info["secant"] = info.get("secant", 0) + 1
                    start[lamp_ix] = Tn
                else:
                    start = x1
            if not done:
                info["ran_out"].append(kind)    # the checks then fail the point («the period closes», «steady»)
        ch, cl, dT, tr, hyst = res
        info.update(closure=cl, lamp_change=dT, tellegen=float(tr.tellegen), energy=tr.energy()["relative"])
        self.info = info
        t = np.asarray(ch["t"], float) - (t0 - self.T)
        if t.size != self.tp.size or not np.allclose(t, self.tp, rtol=0, atol=1e-9 * self.T):
            raise RuntimeError(T("the solver did not report the period's samples"))
        self.v = {k: np.asarray(a, float) for k, a in ch["v"].items()}
        self.v["0"] = np.zeros_like(self.tp)
        self.i = {k: _one(a) for k, a in ch["i"].items()}
        self.i_full = {k: np.asarray(a, float) for k, a in ch["i"].items()}
        X = np.asarray(ch["x"])
        self.X = X
        self.T_lamp = X[:, lamp_ix[0]]
        self.T_lamps = {n: X[:, k] for n, k in zip(self.filaments, lamp_ix)}
        self.ledger = tr.energy()["elements"]
        self.hyst_W = {n: h * F_MAINS for n, h in hyst.items()}
        self.xf = {}
        for n, dev in self.devices.items():
            i1, i2 = X[:, U.index(f"{n}.i1")], X[:, U.index(f"{n}.i2")]
            ie = X[:, U.index(f"{n}.ie")] if f"{n}.ie" in U else np.zeros_like(self.tp)
            phi = X[:, U.index(f"{n}.phi")]
            self.xf[n] = {"i1": i1, "i2": i2, "ie": ie, "phi": phi,
                          "eddy_W": self.mean(self.cores[n].R_eddy * ie ** 2),
                          "cu_W": self.mean(dev.R[0] * i1 ** 2) + self.mean(dev.R[1] * i2 ** 2),
                          "B_hat": float(np.max(np.abs(phi))) / self.cores[n].shape.Ae,
                          "i_mag": (dev.N[0] * i1 + dev.N[1] * i2 + ie) / dev.N[0]}

    # --- the readings ---------------------------------------------------------------------------------------------
    def rms(self, y) -> float:
        return float(M.window_stats(self.tp, np.asarray(y, float), 0.0, self.T)["rms"])

    def mean(self, y) -> float:
        return float(M.window_stats(self.tp, np.asarray(y, float), 0.0, self.T)["mean"])

    def summary(self) -> dict:
        """rms values (V, A), mean powers (W), the filament's mean temperature, its extremes over the period (K), and the
        mean luminous flux (lm) beside the flux at the rating (review R-S4d D2: the visible power's share dropped)."""
        v = self.v
        u_sup, u_lamp = v["sa"] - v["sb"], v["la"] - v["lb"]
        i_line = self.i["W3"]
        i_sup = self.i["W1"]
        led = self.ledger
        per = lambda n: led[n]["dissipated"] * F_MAINS if n in led else 0.0  # noqa: E731  (J per period → W)
        P_line = per("W3") + per("W4") + per("RL1") + per("RL2")
        P_lamp = per("LP1")
        lm = np.array([self.filament.light(float(T_))["lumens"] for T_ in self.T_lamp])
        out = {"U_supply": self.rms(u_sup), "I_supply": self.rms(i_sup), "P_supply": self.mean(u_sup * i_sup),
               "U_lamp": self.rms(u_lamp), "I_lamp": self.rms(self.i["LP1"]), "P_lamps": P_lamp,
               "I_line": self.rms(i_line), "U_line": self.rms(v["ls"] - v["lc"] - (v["lsb"] - v["lcb"])),
               "U_high": self.rms(v["ls"] - v["lsb"]), "P_line": P_line, "P_line_R": per("RL1") + per("RL2"),
               "I_R_peak": float(np.max(np.abs(i_line))),
               "T_lamp": self.mean(self.T_lamp), "T_min": float(np.min(self.T_lamp)),
               "T_max": float(np.max(self.T_lamp)), "lumens": self.mean(lm),
               "life_s": self.filament.life_bound(self.T_lamp[:-1]), "life_rated_s": self.filament.life_at_rating(),
               "life_ends": {T_: ({"melts": True} if r["burns"] else
                                  {"s": r["life_s"], "ratio": r["life_s"] / lamp_filament(T_).life_at_rating(),
                                   "rated_s": lamp_filament(T_).life_at_rating()})
                             for T_, r in self.life_ends.items()},
               "lm_rated": self.lm_rated}
        out["eff"] = out["P_lamps"] / out["P_supply"] if out["P_supply"] > 0 else None
        if self.xfmr:
            out["P_xfmr"] = {n: {"cu": d["cu_W"], "hyst": self.hyst_W[n], "eddy": d["eddy_W"], "B_hat": d["B_hat"],
                                 "I_mag": self.rms(d["i_mag"])} for n, d in self.xf.items()}
            out["P_cores"] = sum(d["cu_W"] + self.hyst_W[n] + d["eddy_W"] for n, d in self.xf.items())
        return out


class LampBurnsOut(Exception):
    """The set-up's lamp passes tungsten's melting point: LD's «Note: At 8 V, the lamp may burn out.» ``by``: "closed"
    (the quasi-static closed form's steady temperature), "ripple" (the filament's own periodic state on the network's
    Thevenin equivalent, ``ripple_closed_form``: the peaks of its 100 Hz ripple; before any run) or "run" (the run's
    own ``burnt`` event, a second guard). The point is refused with this reason (no steady state of a glowing lamp to
    show; a burnt filament is an open circuit)."""

    def __init__(self, closed: dict, by: str = "closed", ripple: dict | None = None):
        super().__init__("the lamp burns out")
        self.closed, self.by, self.ripple = closed, by, ripple
        self.run = by == "run"


def core_branch(B_hat: float, le: float = 0.48) -> dict:
    """The closed core's fundamental-frequency equivalent at a sinusoidal flux density of amplitude B̂ (T), for the
    closed forms (no run): the symmetric loop's tip field H_m with B_tip(H_m) = B̂ on the fitted material (bisection),
    the amplitude permeability µ_a = B̂/(µ₀H_m), and the core's loss per second at 50 Hz, the hysteresis
    f·V_e·w(±H_m) (``cycle_loss``) plus the classical eddy loss (``eddy_loss_sine``). Returns mu_a, H_m, P (W)."""
    core = kit.iron_core(le)
    m = core.material
    tip = lambda H: float(m.branch("descending", np.array([H]), H)[0])  # noqa: E731
    lo, hi = 1e-3, 1e5
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        lo, hi = (mid, hi) if tip(mid) < B_hat else (lo, mid)
    H = math.sqrt(lo * hi)
    P = F_MAINS * core.shape.Ve * m.cycle_loss(-H, H) + core.eddy_loss_sine(F_MAINS, B_hat)
    return {"mu_a": B_hat / (4e-7 * math.pi * H), "H_m": H, "P": P}


def line_closed_form(transmission: str, R_line: float, U_set: float, model: str, *, leak_scale: float = 1.0,
                     T_op: float | None = None) -> dict:
    """The lamp of LD's line by hand (a second method, no run): the ideal source, the leads, the line's resistors and
    capacitance and the probes as phasor admittances, the lamp as its filament's resistance R(T) at the quasi-static
    balance U²/R(T) = P_rad(T) (``Filament``'s own laws; the 100 Hz ripple of the temperature left out), found by
    bisection on T. ``model``: "network" (the direct line: a nodal solve, the scope's one ground lead at the lamp's lower
    terminal, no loop); "ideal" (through ideal transformers: the high side referred to the lamp's side by
    (N_low/1000)²); "series" (the same with each winding's resistance and 3-D leakage in series); "magnetising" (the same with each core's
    magnetising branch between its windings: the amplitude permeability and the loss of the fitted loop at the branch's
    own flux, ``core_branch``, iterated to agree; the magnetising current's harmonics left out). ``leak_scale``: the 3-D
    leakage times this factor. Returns the lamp's U (V rms), T (K), I_line (A rms), P_lamps, P_line (W), and for
    "magnetising" each core's B̂ and µ_a. A T at tungsten's melting point: the lamp burns out."""
    from lfphys.theories.models import circuit_devices as CD
    w = 2 * math.pi * F_MAINS
    r50, r100 = ld_lead(0.5), ld_lead(1.0)
    Rl = float(R_line)
    zc_line = 2 * r100 + Rl                              # one conductor
    yc = 1j * w * line_capacitance()
    f = lamp_filament(T_op)
    yp = _probe_y(w)
    E = complex(U_set)
    extra = {}
    low = TRANSMISSION[transmission]

    def solve(R_lamp):
        """(U_lamp, I_line) phasors for the lamp's resistance R_lamp."""
        yl = 1.0 / R_lamp
        if model == "network":
            br = [("sa", "sb", E, 1e-9), ("sa", "lc", 1.0 / (r50 + zc_line)),
                  ("lc", "lcb", yc), ("lc", "la", 1.0 / r50), ("la", "lb", yl + yp), ("lb", "lcb", 1.0 / r50),
                  ("lcb", "sb", 1.0 / (zc_line + r50)), ("lb", "0", 2.0 / R_GROUND)]
            V = nodal(["sa", "sb", "lc", "lcb", "la", "lb", "0"], br)
            return V["la"] - V["lb"], (V["sa"] - V["lc"]) / (r50 + zc_line)
        # through the transformers: a ladder referred to the lamp's side (N_low turns); the scope's two ground leads join
        # circuits that the transformers isolate, so no current flows in them
        a = coil(low)["turns"] / kit.COILS["562_15"]["turns"]
        z1 = 2 * r50                                      # W1, W2 (the source ideal)
        z_hi = (2 * r50 + 2 * zc_line + 2 * r50) * a * a  # W7, W8, the line, W9, W10
        z4 = 2 * r50                                      # W5, W6
        if model in ("series", "magnetising"):
            Llo, L15 = (leak_scale * x for x in line_leakage(low, "562_15"))
            wlo = coil(low)["R"] + 1j * w * Llo
            w15 = (kit.COILS["562_15"]["R"] + 1j * w * L15) * a * a
        else:
            wlo = w15 = 0.0
        zl = 1.0 / (yl + yp)
        yca = yc / (a * a)                                # the line's capacitance referred
        if model != "magnetising":
            z_load = 1.0 / (1.0 / (w15 + wlo + z4 + zl) + yca)
            I1 = E / (z1 + wlo + w15 + z_hi + z_load)
            I4 = I1 * z_load / (w15 + wlo + z4 + zl)
            return I4 * zl, I1 * a
        Ym = extra["Ym"]                                  # the two magnetising branches (admittances at N_low turns)
        z = zl + z4 + wlo                                 # T2's low side: its leakage, W5, W6, the lamp
        y2 = 1.0 / z + Ym[1]                              # with T2's branch
        z = 1.0 / y2 + w15                                # T2's 1000-turn leakage (referred)
        y3 = 1.0 / z + yca                                # with the line's capacitance at the consumer's end
        z = 1.0 / y3 + z_hi + w15                         # the line, its leads and T1's 1000-turn leakage
        y4 = 1.0 / z + Ym[0]                              # with T1's branch
        I0 = E / (1.0 / y4 + wlo + z1)
        V4 = E - I0 * (wlo + z1)                          # across T1's branch
        I_hi = V4 / (1.0 / y3 + z_hi + w15)               # the line's current (referred)
        I_t2 = (I_hi / y3) / (1.0 / y2 + w15)
        V2 = I_t2 / y2                                    # across T2's branch
        I_l = V2 / (zl + z4 + wlo)
        extra["Vm"] = (V4, V2)
        return I_l * zl, I_hi * a

    def balance():
        lo, hi = 293.15 + 1.0, CD.Filament.T_MELT
        if abs(solve(f.resistance(hi))[0]) ** 2 / f.resistance(hi) > f.radiated_power(hi):
            return hi                                     # above the melting point: it burns out
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            Rm = f.resistance(mid)
            U, _I = solve(Rm)
            if abs(U) ** 2 / Rm > f.radiated_power(mid):
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    if model == "magnetising":
        N = coil(low)["turns"]
        g = kit.iron_core(0.48).shape
        mu = [kit.MU_A_MID, kit.MU_A_MID]
        Pc = [0.0, 0.0]
        for _ in range(40):
            # each branch at N_low turns: 1/(jωL_m) + 1/R_c, R_c = |V|²/P from the loss at the branch's own flux
            Lm = [4e-7 * math.pi * m_ * N * N * g.Ae / g.le for m_ in mu]
            Vm = extra.get("Vm", (E, E))
            extra["Ym"] = [1.0 / (1j * w * Lm[k]) + (Pc[k] / abs(Vm[k]) ** 2 if abs(Vm[k]) > 0 else 0.0)
                           for k in range(2)]
            Tl = balance()
            solve(f.resistance(Tl))
            Bh = [math.sqrt(2.0) * abs(v) / (w * N * g.Ae) for v in extra["Vm"]]
            cb = [core_branch(b) for b in Bh]
            new = [c["mu_a"] for c in cb]
            Pc = [c["P"] for c in cb]
            done = max(abs(new[k] / mu[k] - 1.0) for k in range(2)) < 1e-9
            mu = new
            if done:
                break
        extra.update(B_hat=Bh, mu_a=mu, P_core=Pc)
    Tl = balance()
    Rm = f.resistance(Tl)
    U, I = solve(Rm)
    out = {"U": abs(U), "T": Tl, "I_line": abs(I), "P_lamps": abs(U) ** 2 / Rm, "P_line": abs(I) ** 2 * 2 * zc_line,
           "R_lamp": Rm}
    if model == "magnetising":
        out.update(B1=extra["B_hat"][0], B2=extra["B_hat"][1], mu1=extra["mu_a"][0], mu2=extra["mu_a"][1])
    if model in ("magnetising", "network"):
        # the network the lamp sees, as a Thevenin equivalent at 50 Hz (two solves; the branches as converged)
        R2 = 2.0 * Rm
        U2 = solve(R2)[0]
        Zth = (U2 - U) / (U / Rm - U2 / R2)
        out.update(E_th=U * (Zth + Rm) / Rm, Z_th=Zth)
    return out


def ripple_closed_form(transmission: str, R_line: float, U_set: float, *, T_op: float | None = None) -> dict:
    """The transformed line's lamp with its filament's 100 Hz ripple, by a second method of its own (review R-S4c T1,
    step W46b): the network the lamp sees at 50 Hz as a Thevenin equivalent E_th behind R_th + jωL_th
    (``line_closed_form`` "magnetising": the windings' resistance and 3-D leakage, the cores' magnetising branches at
    their own flux), and the lamp as its filament's ODE, C(T) dT/dt = R(T) i² − P_rad(T) with
    L_th di/dt + (R_th + R(T)) i = e(t), integrated by SciPy's Radau method (not the engine's solver) period after
    period until the filament's temperature repeats within 10⁻⁹ (the direct line: its nodal network, "network"). What it
    leaves out: the magnetising currents' harmonics and the network's frequency dependence beyond one R and one L.
    Returns the lamp's rms voltage U, its mean temperature T, the ripple ±dT and the peak T_max (K), ``burns`` False,
    ``converged`` (whether the periods repeated within 10⁻⁹ in the 400 allowed; review R-S4d N3), and ``life_s``, the
    filament's evaporation life estimate from its own periodic temperature (``Filament.life_bound`` over the period's
    4000 samples).

    The burn-out (step W46c): the integration ends at the event T = tungsten's melting point (``Filament.T_MELT``), and
    then returns ``burns`` True, the time ``t_melt`` and the quasi-static closed form's mean ``T_qs`` (no periodic state
    exists). Within the one step that crosses the melting point the filament's laws are taken at the melting point
    (tungsten's data end there); the event ends the integration in that step. ``PowerLine`` refuses such a set-up before
    any run of the network. The start is the quasi-static mean with no current, as the run's: a supply turned up to its
    setting (LD: «set it to 8 V»), not a cold lamp switched onto the full voltage: switched on at the voltage's zero
    crossing, the cores' inrush and the cold filament's low resistance would also melt it through 1 : 4 at 0 Ω and 8 V
    (8.9 ms in the world's own circuit from rest, review R-S4d P2; 8.8 ms by this method from a cold filament)."""
    from scipy.integrate import solve_ivp
    from lfphys.core import data as D
    from lfphys.theories.models import circuit_devices as CD
    c = line_closed_form(transmission, R_line, U_set, "network" if transmission == "direct" else "magnetising",
                         T_op=T_op)
    f = lamp_filament(T_op)
    T_MELT = CD.Filament.T_MELT
    w = 2 * math.pi * F_MAINS
    E, Z = c["E_th"], c["Z_th"]
    Rth, Lth = Z.real, Z.imag / w
    Em = abs(E) * math.sqrt(2.0)

    inductive = Lth > 1e-6        # the direct line sees a resistance (its leads' and probe's reactance negligible)

    def rhs(t, y):
        i, T_ = y
        T_ = min(T_, T_MELT)      # only inside the step that crosses the melting point (the event ends it)
        R = f.resistance(T_)
        if not inductive:
            i = Em * math.sin(w * t) / (Rth + R)
            return [0.0, (R * i * i - f.radiated_power(T_)) / (f.mass * D.tungsten_cp(T_))]
        return [(Em * math.sin(w * t) - (Rth + R) * i) / Lth,
                (R * i * i - f.radiated_power(T_)) / (f.mass * D.tungsten_cp(T_))]

    def melt(t, y):
        return y[1] - T_MELT
    melt.terminal, melt.direction = True, 1

    burnt = {"burns": True, "T_qs": c["T"], "R_th": Rth, "L_th": Lth, "E_th": abs(E)}
    if c["T"] >= T_MELT - 1.0:
        return {**burnt, "t_melt": 0.0}
    y = [0.0, c["T"]]
    Tp = 1.0 / F_MAINS
    t0 = 0.0
    done = False
    for _ in range(400):
        sol = solve_ivp(rhs, (t0, t0 + Tp), y, method="Radau", rtol=1e-10, atol=[1e-12, 1e-9], dense_output=True,
                        events=melt)
        if sol.status == 1:
            return {**burnt, "t_melt": float(sol.t_events[0][0])}
        y1 = sol.y[:, -1]
        done = abs(y1[1] - y[1]) < 1e-9 * y[1] and abs(y1[0] - y[0]) < 1e-9 * (abs(y[0]) + 1e-3)
        y, t0 = list(y1), t0 + Tp
        if done:
            break
    ts = np.linspace(t0 - Tp, t0, 4001)
    i, T_ = sol.sol(ts)
    Rt = np.array([f.resistance(x) for x in T_])
    if not inductive:
        i = Em * np.sin(w * ts) / (Rth + Rt)
    u = Rt * i
    rms = lambda x: math.sqrt(float(np.trapezoid(x * x, ts) / Tp))  # noqa: E731
    return {"U": rms(u), "T": float(np.trapezoid(T_, ts) / Tp), "ripple": float((T_.max() - T_.min()) / 2),
            "T_max": float(T_.max()), "burns": False, "converged": bool(done), "R_th": Rth, "L_th": Lth, "E_th": abs(E),
            "life_s": f.life_bound(T_[:-1])}


# ------------------------------------------------------------------------------------------------------------------
# second methods: the benches' phasors by a hand-written nodal solve with the parts' own impedance formulas (not the
# engine's element stamps), for the checks

def nodal(nodes: list, branches: list, ground: str = "0") -> dict:
    """Phasor node voltages of a linear network: ``branches`` [(a, b, Y)] two-terminal admittances, [(a, b, E, Z)] an EMF
    E (a positive) behind Z as its Norton equivalent, or [("coupled", (a1, b1, a2, b2), Zmat)] two windings (their 2×2
    impedance matrix, currents into a1, a2). Returns {node: V}."""
    idx = {n: k for k, n in enumerate([n for n in nodes if n != ground])}
    N = len(idx)
    Y = np.zeros((N, N), complex)
    I = np.zeros(N, complex)

    def stamp(a, b, y):
        for p, q, s in ((a, a, 1), (b, b, 1), (a, b, -1), (b, a, -1)):
            if p != ground and q != ground:
                Y[idx[p], idx[q]] += s * y

    for br in branches:
        if br[0] == "coupled":
            _, (a1, b1, a2, b2), Zm = br
            Ym = np.linalg.inv(np.asarray(Zm, complex))
            term = [(a1, b1), (a2, b2)]
            for j, (pa, pb) in enumerate(term):
                for k2, (qa, qb) in enumerate(term):
                    y = Ym[j, k2]
                    for p, sp in ((pa, 1), (pb, -1)):
                        for q, sq in ((qa, 1), (qb, -1)):
                            if p != ground and q != ground:
                                Y[idx[p], idx[q]] += sp * sq * y
        elif len(br) == 3:
            stamp(br[0], br[1], br[2])
        else:
            a, b, E, Z = br
            stamp(a, b, 1.0 / Z)
            if a != ground:
                I[idx[a]] += E / Z
            if b != ground:
                I[idx[b]] -= E / Z
    V = np.linalg.solve(Y, I)
    out = {n: V[k] for n, k in idx.items()}
    out[ground] = 0.0
    return out


def _probe_y(w: float, att: int = 10) -> complex:
    p = M.INSTRUMENTS[PROBE]["data"][att]
    return 1.0 / p["R"] + 1j * w * p["C"]


def _coil_z(coil: str, core: str, w: float) -> complex:
    c = kit.COILS[coil]
    if core == "none":
        return c["R"] + 1j * w * c["L_air"]
    oc = kit.open_core(coil)
    zl = 1j * w * oc["L"]
    return c["R"] + zl * oc["R_p"] / (zl + oc["R_p"])


def _cap_z(part, f: float) -> complex:
    return complex(np.asarray(part.impedance(np.array([f]), esl=False, rs=kit.CAP_RS, leakage=True))[0])


def ring_pole(coil_key: str, core: str, cap, R: float, *, with_rs: bool | None = None) -> complex:
    """The air or open-core ring's dominant pole s* = −α + jω_d (1/s): the zero of the loop's impedance Z(s) at complex
    s, written by hand from the parts' laws (the capacitor's R_s and Debye network C∞ + Σ ΔC_k/(1 + sτ_k) with its
    insulation, the coil's R + sL (the open core: sL ∥ R_p), the resistor, the two leads, the probes' 10 MΩ ∥ 17 pF),
    found by Newton's method from Thomson's estimate. ``cap``: the ``MKS4Capacitor``; ``with_rs`` (default
    ``kit.CAP_RS``): its series resistance in the loop. Needs no run (the captions' and the drawer's numbers)."""
    r_lead = kit.lead()
    coil = kit.COILS[coil_key]
    pr = M.INSTRUMENTS[PROBE]["data"][10]
    rs = (kit.CAP_RS if with_rs is None else with_rs)

    def zcap(s):
        return (cap.R_s if rs else 0.0) + 1.0 / (s * cap.C_inf + np.sum(s * cap.dC / (1 + s * cap.tau))
                                                 + 1.0 / cap.r_ins)

    def zcoil(s):
        if core == "none":
            return coil["R"] + s * coil["L_air"]
        oc = kit.open_core(coil_key)
        zl = s * oc["L"]
        return coil["R"] + zl * oc["R_p"] / (zl + oc["R_p"])

    def yp(s):
        return 1.0 / pr["R"] + s * pr["C"]

    def Z(s):
        rr = R if R > 0 else r_lead
        zr = 1.0 / (1.0 / (rr + r_lead) + yp(s))           # the resistor and the lead back, probe 2 across both
        return r_lead + 1.0 / (1.0 / zcap(s) + yp(s)) + zcoil(s) + zr

    L = coil["L_air"] if core == "none" else kit.open_core(coil_key)["L"]
    w0 = 1.0 / math.sqrt(L * cap.C)
    s = complex(-(coil["R"] + R) / (2 * L), w0)
    for _ in range(60):
        h = 1e-7 * abs(s)
        d = (Z(s + h) - Z(s - h)) / (2 * h)
        step = Z(s) / d
        s = s - step
        if abs(step) < 1e-13 * abs(s):
            break
    return s


def _ring_second(self) -> dict:
    """The run's second period against the loop's dominant pole (``ring_pole``): a free oscillation's zero crossings
    are π/ω_d apart once the other modes have decayed."""
    L = self.coil_info["L"]
    w0 = 1.0 / math.sqrt(L * self.C)
    s = ring_pole(self.coil, self.core, self.cap, self.R)
    wd, alpha = s.imag, -s.real
    z = self.crossings()
    # fewer than three zero crossings (a ring damped within a period or two): the first interval, whose ends the
    # dielectric's slow absorption current still shifts (an information, not a check)
    enough = z.size >= 3
    Q = math.hypot(wd, alpha) / (2 * alpha)
    # below Q = 3 the swing falls by more than e^(−π/3)… per period: by the third crossing the slow modes (the
    # dielectric's absorption, the probes) are no longer small beside it and shift the crossings (measured: 3–5·10⁻⁴ at
    # Q 1.7–1.9); there the comparison is an information, not a check
    enough = enough and Q >= 3.0
    T_run = float(z[2] - z[1]) if enough else (float(z[1] - z[0]) if z.size == 2 else float("nan"))
    T_ref = 2 * math.pi / wd
    return {"T_run": T_run, "T_ref": T_ref, "f0": w0 / (2 * math.pi), "alpha": alpha,
            "Q": Q, "ok": abs(T_run / T_ref - 1.0) <= 2e-4, "enough": enough}


Ring.second_method = _ring_second


def _series_closed(self, f: float) -> float:
    """The rms current of the coil (A) by ``nodal`` with the parts' own impedances: the generator's EMF behind 50 Ω, the
    ammeter's burden (Lab), the resistor (or a lead), the coil, the capacitor's network, the lead back, the probes, the
    voltmeter (10 MΩ ∥ 100 pF) at its place and the earth's paths (Lab)."""
    w = 2 * math.pi * f
    r_lead = kit.lead()
    E = self.Vpp / 2.0
    nodes = ["g", "l", "m", "cb", "0"]
    a = "g"
    br = [("g", "0", E, self.gen.d["r_out"])]
    if self.lab:
        nodes.append("a")
        a = "a"
        br.append(("g", "a", 1.0 / self.meter.d["burden"]["mA"]))
    br += [(a, "l", 1.0 / (self.R if self.R > 0 else r_lead)), ("l", "m", 1.0 / _coil_z(self.coil, self.core, w)),
           ("m", "cb", 1.0 / _cap_z(self.cap, f)), ("cb", "0", 1.0 / r_lead), ("g", "0", _probe_y(w))]
    if self.lab:
        ref = "0" if self.lab["clip"] == "return" else "m"
        br.append(("l", ref, _probe_y(w)))
        na, nb = VM_PLACES[self.lab["vm"]]
        br.append((na, nb, 1.0 / self.meter.d["R_in"] + 1j * w * self.meter.d["C_in"]))
        ye = 1.0 / (EARTH_R + 1j * w * EARTH_L)
        nodes.append("pe")
        br += [("0", "pe", ye), ("0", "pe", ye), (ref, "pe", ye)]
    else:
        br.append(("m", "0", _probe_y(w)))
    V = nodal(nodes, br)
    i = (V["l"] - V["m"]) * (1.0 / _coil_z(self.coil, self.core, w))
    return abs(i) / math.sqrt(2.0)


Series.closed_form_current = _series_closed


def half_power_band(coil: str, C: float, R: float, Vpp: float) -> dict:
    """The air-cored series circuit's resonance as the Explore «Resonance» bench has it (no Lab instruments), by the
    closed form ``closed_form_current`` (no run): the frequency of the largest current f₀ (Hz) and the exact half-power
    band f₁ … f₂ where I² = I²max/2, Q = f₀/(f₂ − f₁) (review R-S4b P3: not read off the grid's frequencies)."""
    from scipy.optimize import brentq, minimize_scalar
    s = Series(coil, "none", C, R, Vpp, [], lazy=True)
    s.cap = kit.capacitor("C1", C, "m", "cb")[1]
    fT = 1.0 / kit.thomson_period(kit.COILS[coil]["L_air"], C)
    m = minimize_scalar(lambda f: -s.closed_form_current(f), bounds=(0.5 * fT, 2.0 * fT), method="bounded",
                        options={"xatol": 1e-9 * fT})
    f0, i0 = float(m.x), float(s.closed_form_current(m.x))
    g = lambda f: s.closed_form_current(f) ** 2 - i0 * i0 / 2.0  # noqa: E731
    f1 = brentq(g, 1e-3 * fT, f0, xtol=1e-10 * fT)
    f2 = brentq(g, f0, 1e3 * fT, xtol=1e-10 * fT)
    return {"f0": f0, "I0": i0, "f1": float(f1), "f2": float(f2), "Q": f0 / (f2 - f1)}


def _xfmr_closed(self) -> float:
    """U₂/U₁ of the open-core transformer by ``nodal``: the supply's T-network (EMF, the two halves, the core-loss
    resistance, the winding capacitance), the leads, the windings' impedance matrix (R + jωL, jωM), the load (the
    rheostat and its leads, a lead, or open), the probes, the scope's ground leads."""
    te = M.transformer_t_equivalent(SUPPLY_AC, F_MAINS)
    w = 2 * math.pi * F_MAINS
    r_lead = kit.lead()
    cp, cs = kit.COILS[self.primary], kit.COILS[self.secondary]
    op = self.open
    E = te["E_rms"] * math.sqrt(2.0)
    zh = te["R_half"] + 1j * w * te["L_half"]
    br = [("n", "sb", E, zh), ("n", "sa", 1.0 / zh), ("n", "sb", 1.0 / te["R_fe"]), ("sa", "sb", 1j * w * te["C_w"]),
          ("sa", "p1", 1.0 / r_lead), ("p2", "sb", 1.0 / r_lead),
          ("coupled", ("p1", "p2", "s1", "s2"), [[cp["R"] + 1j * w * op["L11"], 1j * w * op["M"]],
                                                [1j * w * op["M"], cs["R"] + 1j * w * op["L22"]]]),
          ("p1", "p2", _probe_y(w)), ("s1", "s2", _probe_y(w)), ("p2", "0", 2.0 / R_GROUND), ("s2", "0", 2.0 / R_GROUND)]
    zl = {"open": None, "short": 2 * r_lead}.get(self.load, "rh")
    if zl == "rh":
        zl = 2 * r_lead + self.rheostat.R1
    if zl is not None:
        br.append(("s1", "s2", 1.0 / zl))
    V = nodal(["n", "sa", "sb", "p1", "p2", "s1", "s2", "0"], br)
    return abs(V["s1"] - V["s2"]) / abs(V["p1"] - V["p2"])


Transformer.closed_form_ratio = _xfmr_closed
