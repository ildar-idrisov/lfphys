# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The school lamp bench of ``s26_lamp_circuit`` (EX3 electricity design ``lfphys/sources/explore_EX3_electricity_2026-11-29_design.md``
§1.4, §3.2): one circuit per set-up, built from real parts, computed by the engine's network solver, and what its meters
show.

The bench: a laboratory supply Agilent E3610A (its 8 V / 3 A range up to 8 V, its 15 V / 2 A range above; the current
limit at the range's full current; its output resistance bounded by its load regulation), a copper lead of 0.5 m and
0.5 mm² from its + terminal to a switch, the switch, the meters a slot puts in series, the element (the lamp
MN 3.5-0.26, a 15 Ω resistor, two lamps in series or in parallel), a second lead of the same copper back to the
supply's − terminal, and the meters a slot puts across: two Fluke 87V multimeters, one as a voltmeter (10 MΩ), one as an
ammeter (its mA input: 1.8 Ω burden behind the 0.44 A fuse; its A input: 0.03 Ω behind the 11 A fuse), and in part 2
a third one as an ohmmeter (1 mA test current, 7.3 V compliance) on the cold element before the supply is switched on.
Every part's values are ``lfphys.theories.models.instruments_electric``'s and ``circuit_devices``' (from the
manuals and data sheets they quote); the leads' resistance is copper's (``lfphys.core.data.COPPER_IACS``).

The world's clock: t = 0 is the moment the switch closes (in part 2 the ohmmeter is on the element from t = 0 and the
switch closes at t = 0.1 s). The circuit is computed from 1 ms before t = 0 from its operating point with the switch
open (``theories.approx.circuits``: TR-BDF2 with error control; the filaments are cold, at 293.15 K, unless an
ohmmeter's test current warms them), and reported at fixed sample times (``sample_times``): every 20 µs for 2 ms after
the switch closes, every 0.1 ms to 20 ms, every 1 ms to 0.25 s, and every 1/1200 s to 0.25 s, every 10 ms to 10 s,
every 0.1 s after; a frame shows the last sample at or before its time (every frame of the screens falls on one).

What a meter shows (``instruments_electric.Multimeter``): its display follows its input with the manual's response
(one pole, 80 % of a step in 100 ms), on the smallest range that holds the value in 6000 counts, rounded to the
range's resolution, «OL» beyond it; the error of a reading is the manual's accuracy ±(% of reading + counts). The
display's four updates a second are not modelled (the reading at a moment is the response's value at that moment).
Peak MIN MAX (the 87V's) records the largest mean of the current over any 250 µs since the switch closed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from lfphys.core import data as D
from lfphys.i18n import T
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import circuit_devices as CD
from lfphys.theories.models import free_electrons as FE
from lfphys.theories.models import instruments_electric as M

LAMP = "mn_3_5_0_26"
LEAD_LENGTH = 0.5          # m, each of the two leads
LEAD_AREA = 0.5e-6         # m²
R_SO = 1e-6                # Ω: the ohmmeter's lead on the element (its contact: no data; a finite value for the solver)
R_RESISTOR = 15.0          # Ω
R_OFF_OHM = 1e12           # Ω: the ohmmeter's lead lifted off (a finite value for the solver: 7 pA at 7.3 V)
IABSTOL = 1e-15            # A: the solver's absolute current tolerance (a voltmeter in series passes 0.35 µA)
METER = "fluke_87v"
SUPPLY = "agilent_e3610a"
T_PRE = 1e-3               # s: the circuit starts this long before t = 0, from its operating point
T_OHM = 0.1                # s: part 2, the ohmmeter on the cold element before the switch closes
T_END = 120.0              # s: the longest run computed (later frames show the last sample)
BASE = 1.0 / 1200.0        # s: the samples' base grid (every screen's frames fall on it)
T_AMB = 293.15             # K

ELEMENTS = ("lamp", "resistor", "two_series", "two_parallel")
AMMETER = ("series", "across", "none")
INPUTS = ("mA", "A")
VOLTMETER = ("lamp", "lamp_ammeter", "series", "none")

N_CU = FE.electron_density(FE.METALS["copper"])   # 1/m³, one conduction electron per atom


def supply_range(U: float) -> tuple[str, float]:
    """The E3610A's range for the set voltage and the current limit used: its 8 V / 3 A range up to 8 V, its 15 V / 2 A
    range above, the limit at the range's full current."""
    return ("8V", 3.0) if U <= 8.0 else ("15V", 2.0)


def lead_resistance() -> float:
    return D.copper_wire_resistance(LEAD_LENGTH, LEAD_AREA, 20.0)


@dataclass(frozen=True)
class Setup:
    U: float
    element: str = "lamp"
    ammeter: str = "none"
    input: str = "A"
    voltmeter: str = "none"
    ohmmeter: bool = False

    @classmethod
    def of(cls, p: dict) -> "Setup":
        return cls(float(p["U"]), str(p.get("element", "lamp")), str(p.get("ammeter", "none")),
                   str(p.get("input", "A")), str(p.get("voltmeter", "none")), bool(p.get("ohmmeter", False)))

    @property
    def t_on(self) -> float:
        return T_OHM if self.ohmmeter else 0.0

    @property
    def lamps(self) -> tuple:
        return {"lamp": ("L1",), "resistor": (), "two_series": ("L1", "L2"), "two_parallel": ("L1", "L2")}[self.element]


def sample_times(t_on: float, t_end: float = T_END) -> np.ndarray:
    """The reported samples (s): every 1/1200 s to 0.25 s, every 10 ms to 10 s, every 0.1 s after (the frames of every
    screen fall on them), and after the switch closes at ``t_on``: 1 µs, every 20 µs to 2 ms, every 0.1 ms to 20 ms,
    every 1 ms to 0.25 s."""
    base = np.arange(0, 301) * BASE
    mid = 0.25 + np.arange(1, 976) * 0.01
    tail = 10.0 + np.arange(1, int(round((t_end - 10.0) / 0.1)) + 1) * 0.1
    fine = t_on + np.concatenate(([1e-6], np.arange(1, 101) * 20e-6, 2e-3 + np.arange(1, 181) * 1e-4,
                                  0.02 + np.arange(1, 231) * 1e-3))
    ts = np.unique(np.round(np.concatenate((base, mid, tail, fine)), 12))
    # a sample within 10⁻⁹ s of another is that one
    keep = np.concatenate(([True], np.diff(ts) > 1e-9))
    return ts[keep & (ts <= t_end + 1e-12)]


class Bench:
    """The circuit of one set-up (``Setup``), its run, and what the meters show."""

    def __init__(self, s: Setup):
        self.s = s
        self.meter = M.Multimeter(METER)
        rng, i_lim = supply_range(s.U)
        self.supply = M.LabSupply(SUPPLY, rng)
        self.i_limit = i_lim
        self.r_lead = lead_resistance()
        self.filaments = {n: CD.lamp(LAMP) for n in s.lamps}
        parts = []
        parts += self.supply.elements("PS", "p", "0", v_set=s.U, i_limit=i_lim)
        cu = D.COPPER_IACS
        lead = dict(length=LEAD_LENGTH, area=LEAD_AREA, resistivity=cu["rho20"], alpha=cu["alpha20"],
                    t_ref_K=293.15, temperature_K=293.15)
        chain = (["VM"] if s.voltmeter == "series" else []) + (["AM"] if s.ammeter == "series" else [])
        nodes = ["s2"] + [f"c{k}" for k in range(1, len(chain))] + ["a"] if chain else ["a"]
        # the switch with an ideal contact on the first lead: closed, it is the lead's copper (one element, so that
        # no node sits between two resistances of very different size: a 1 µΩ contact beside 3.5 V nodes left
        # Kirchhoff's law at that node only to 4·10⁻¹⁰ A, the rounding of a double)
        parts.append(K.Switch("S", "p", nodes[0], r_on=self.r_lead, r_off=math.inf, schedule=[(s.t_on, True)],
                              closed=False))
        self.am_in = None  # the ammeter's red terminal's node (a voltmeter «across the lamp and the ammeter»)
        for k, mname in enumerate(chain):
            a, b = nodes[k], nodes[k + 1]
            if mname == "VM":
                parts += self.meter.voltmeter("VM", a, b, capacitance=False)
            else:
                parts += self.meter.ammeter("AM", a, b, terminal=s.input)
                self.am_in = a
        if s.element == "lamp":
            parts.append(CD.as_element(self.filaments["L1"], "L1", "a", "b"))
        elif s.element == "resistor":
            parts.append(K.Resistor("R1", "a", "b", R_RESISTOR))
        elif s.element == "two_series":
            parts += [CD.as_element(self.filaments["L1"], "L1", "a", "m"),
                      CD.as_element(self.filaments["L2"], "L2", "m", "b")]
        else:
            parts += [CD.as_element(self.filaments["L1"], "L1", "a", "b"),
                      CD.as_element(self.filaments["L2"], "L2", "a", "b")]
        parts.append(K.Wire("W2", "b", "0", **lead))
        if s.ammeter == "across":
            parts += self.meter.ammeter("AM", "a", "b", terminal=s.input)
            self.am_in = "a"
        if s.voltmeter == "lamp":
            parts += self.meter.voltmeter("VM", "a", "b", capacitance=False)
        elif s.voltmeter == "lamp_ammeter":
            parts += self.meter.voltmeter("VM", self.am_in or "a", "b", capacitance=False)
        if s.ohmmeter:
            parts += self.meter.ohmmeter("OM", "o", "b", range=600.0)
            parts.append(K.Switch("SO", "o", "a", r_on=R_SO, r_off=R_OFF_OHM, schedule=[(s.t_on, False)],
                                  closed=True))
        self.parts = parts
        self.netlist = {e.name: list(e.nodes) for e in parts}
        self.has = {e.name for e in parts}
        self.circuit = K.Circuit()
        self.circuit.add(*parts)
        self.ts = sample_times(s.t_on)
        self.tr = self.circuit.transient(T_END, t0=-T_PRE, start="dc", t_points=self.ts, iabstol=IABSTOL)
        self.iT = {n: self.circuit.node(f"{n}.T") for n in s.lamps}
        # the run so far
        self.t = np.zeros(0)
        self.v: dict = {}
        self.i: dict = {}
        self.T: dict = {n: np.zeros(0) for n in s.lamps}
        self.events: list = []
        self.disp = {"VM": np.zeros(0), "AM": np.zeros(0)}
        self.q_lead = np.zeros(0)  # the charge through the first lead since t = −T_PRE (C)
        self.tau = self.meter.response_tau("dc")
        self._pull(0.0)

    # --- the run -------------------------------------------------------------------------------------------------------
    @property
    def t_done(self) -> float:
        return float(self.t[-1]) if self.t.size else -T_PRE

    def _pull(self, t_until: float):
        """Compute the circuit to the first sample at or after ``t_until``."""
        t_until = min(float(t_until), T_END)
        if self.t.size and self.t[-1] >= t_until - 1e-12:
            return
        k = int(np.searchsorted(self.ts, t_until - 1e-12))
        target = float(self.ts[min(k, self.ts.size - 1)])
        ch = self.tr.advance(target)
        ts = np.asarray(ch["t"], float)
        if not ts.size:
            return
        x = np.asarray(ch["x"])
        new_v = {k2: np.asarray(v, float) for k2, v in ch["v"].items()}
        new_i = {k2: np.asarray(v, float).reshape(ts.size, -1)[:, 0] for k2, v in ch["i"].items()}
        first = not self.t.size
        t_prev = None if first else float(self.t[-1])
        for nm, col in self.iT.items():
            self.T[nm] = np.concatenate((self.T[nm], x[:, col]))
        for key in ("VM", "AM"):
            if key not in self.has:
                continue
            sig = self._meter_signal(key, new_v, new_i)
            if first:
                y = M.first_order(ts, sig, self.tau)  # the meter on long before: its display at its input
            else:
                tt = np.concatenate(([t_prev], ts))
                ss = np.concatenate(([self._meter_signal_last(key)], sig))
                y = M.first_order(tt, ss, self.tau, y0=float(self.disp[key][-1]))[1:]
            self.disp[key] = np.concatenate((self.disp[key], y))
        iw = new_i["S"]
        if first:
            q = np.concatenate(([0.0], np.cumsum(np.diff(ts) * (iw[:-1] + iw[1:]) / 2.0)))
        else:
            tt = np.concatenate(([t_prev], ts))
            ii = np.concatenate(([float(self.i["S"][-1])], iw))
            q = float(self.q_lead[-1]) + np.cumsum(np.diff(tt) * (ii[:-1] + ii[1:]) / 2.0)
        self.q_lead = np.concatenate((self.q_lead, q))
        self.t = np.concatenate((self.t, ts))
        for k2, v in new_v.items():
            self.v[k2] = np.concatenate((self.v.get(k2, np.zeros(0)), v))
        for k2, v in new_i.items():
            self.i[k2] = np.concatenate((self.i.get(k2, np.zeros(0)), v))
        self.events += ch["events"]

    def _meter_signal(self, key, v, i):
        if key == "AM":
            return i["AM"]
        a, b = self.netlist["VM"]
        return v[a] - (v[b] if b != "0" else 0.0)

    def _meter_signal_last(self, key):
        if key == "AM":
            return float(self.i["AM"][-1])
        a, b = self.netlist["VM"]
        return float(self.v[a][-1]) - (float(self.v[b][-1]) if b != "0" else 0.0)

    def advance(self, t: float):
        self._pull(t)

    def index_at(self, t: float) -> int:
        """The last sample at or before t (within 10⁻⁹ s)."""
        self._pull(t)
        return max(0, int(np.searchsorted(self.t, t + 1e-9, side="right")) - 1)

    # --- quantities at a sample ------------------------------------------------------------------------------------------
    def volt(self, node: str, k: int) -> float:
        return 0.0 if node == "0" else float(self.v[node][k])

    def element_current(self, k: int) -> float:
        e = self.s.element
        if e == "resistor":
            return float(self.i["R1"][k])
        if e == "two_parallel":
            return float(self.i["L1"][k] + self.i["L2"][k])
        return float(self.i["L1"][k])

    def supply_current(self, k: int) -> float:
        return -float(self.i["PS"][k])

    def reading(self, key: str, k: int):
        """A meter's display at sample k (``instruments_electric.Reading``)."""
        y = float(self.disp[key][k])
        q = "A" if key == "AM" else "V"
        return self.meter.read_dc([0.0, 1.0], [y, y], quantity=q, terminal=self.s.input, response=False)

    def ohm_reading(self, k: int):
        """The ohmmeter's display (part 2): live while it is on the element (t < t_on), then the reading held at the
        last sample before the switch closed (the 87V's HOLD)."""
        if not self.s.ohmmeter:
            return None
        k_hold = max(0, int(np.searchsorted(self.t, self.s.t_on + 1e-12, side="right")) - 1)
        kk = min(k, k_hold)
        i_out = -float(self.i["OM"][kk])
        v_ab = self.volt("o", kk) - self.volt("b", kk)
        return self.meter.read_ohms(v_ab, i_out, range=600.0)

    def peak_reading(self, k: int):
        """Peak MIN MAX's maximum since the switch closed (None for the first 250 µs or without an ammeter)."""
        if "AM" not in self.has:
            return None
        t1 = float(self.t[k])
        t0 = self.s.t_on
        if t1 - t0 < 250e-6:
            return None
        sel = (self.t >= t0 - 1e-12) & (self.t <= min(t1, t0 + 1.0) + 1e-12)
        tt, ii = self.t[sel], self.i["AM"][sel]
        return self.meter.read_peak(tt, ii, float(tt[0]), float(tt[-1]), quantity="A", terminal=self.s.input)[0]

    def inrush_peak(self, k: int):
        """The largest supply current since the switch closed, and its moment after the closing."""
        sel = np.nonzero(self.t[: k + 1] >= self.s.t_on - 1e-12)[0]
        if not sel.size:
            return None, None
        ii = -self.i["PS"][sel]
        j = int(np.argmax(ii))
        return float(ii[j]), float(self.t[sel][j] - self.s.t_on)

    def drift_shift_um(self, k: int) -> float:
        """The electrons' mean displacement along the first lead (the supply's + to the switch) since t = −T_PRE (µm;
        negative: towards the supply's +, against the current): −Q/(n e A)."""
        return -float(self.q_lead[k]) / (N_CU * FE.E * LEAD_AREA) * 1e6

    def drift_velocity_um_s(self, k: int) -> float:
        return float(FE.drift_velocity(float(self.i["S"][k]), LEAD_AREA, N_CU)) * 1e6

    # --- the bench's own numbers (the drawer) ------------------------------------------------------------------------------
    def describe(self) -> dict:
        f = CD.lamp(LAMP).describe()
        return {"lamp": {k: float(v) for k, v in f.items()}, "r_lead": self.r_lead, "r_out": self.supply.r_out(self.s.U),
                "i_limit": self.i_limit, "range": supply_range(self.s.U)[0]}


def thevenin_inrush(b: Bench, T_of: dict) -> float:
    """The supply's current just after the switch closes with the filaments at the temperatures ``T_of`` (K), the
    network solved as resistors by its own nodal equations (numpy.linalg.solve; a second method beside the engine's
    TR-BDF2): every element at its resistance (a lamp at R(T), a meter's input or burden, a lead, the switch closed, an
    ohmmeter disconnected), the supply's EMF behind its output resistance, its current limit applied if exceeded."""
    s = b.s
    res = []
    for e in b.parts:
        n = e.name
        if n in ("PS", "OM", "SO"):
            continue
        if n == "S":
            res.append((e.nodes[0], e.nodes[1], b.r_lead))
        elif n in b.filaments:
            res.append((e.nodes[0], e.nodes[1], b.filaments[n].resistance(T_of[n])))
        elif n == "AM":
            res.append((e.nodes[0], e.nodes[1], b.meter.d["burden"][s.input]))
        else:
            res.append((e.nodes[0], e.nodes[1], float(e.R)))
    nodes = sorted({x for a, c, _r in res for x in (a, c)} - {"0"})
    idx = {n: k for k, n in enumerate(nodes)}

    def solve(src):
        G = np.zeros((len(nodes), len(nodes)))
        rhs = np.zeros(len(nodes))
        for a, c, r in res:
            g = 1.0 / r
            for x, y in ((a, c), (c, a)):
                if x != "0":
                    G[idx[x], idx[x]] += g
                    if y != "0":
                        G[idx[x], idx[y]] -= g
        kind, val = src
        p = idx["p"]
        if kind == "cv":
            g = 1.0 / b.supply.r_out(s.U)
            G[p, p] += g
            rhs[p] += val * g
        else:
            rhs[p] += val
        vv = np.linalg.solve(G, rhs)
        return (val - vv[p]) / b.supply.r_out(s.U) if kind == "cv" else val

    i = solve(("cv", s.U))
    return i if i <= b.i_limit else solve(("cc", b.i_limit))


def thermal_time(f, T_K: float, U: float, R_series: float) -> float:
    """The small-signal thermal time of a filament at T_K fed by an EMF U through R_series: m c_p / (dP_rad/dT −
    d(I²R)/dT), its derivatives by central differences."""
    def net(Tk):
        R = f.resistance(Tk)
        i = U / (R + R_series)
        return i * i * R - f.radiated_power(Tk)
    h = 1e-3 * T_K
    lo = max(T_K - h, T_AMB)   # the data begin at 293.15 K: one-sided at the ambient
    d = -(net(T_K + h) - net(lo)) / (T_K + h - lo)
    return f.mass * D.tungsten_cp(T_K) / d if d > 0 else math.inf

