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
