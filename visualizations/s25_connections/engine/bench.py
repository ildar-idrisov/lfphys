# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The school bench of ``s25_connections`` (EX4 design ``lfphys/sources/explore_EX4_2026-12-07_design.md`` §4 and §4.2):
two or three resistors connected in series, in parallel or mixed, one circuit per set-up, built from real parts and
computed by the engine's network solver, and what its two meters show.

The bench (design §4, «Common bench»): a laboratory supply Agilent E3610A (its 8 V / 3 A range up to 8 V, its 15 V / 2 A
range above; the current limit at the range's full current; its output resistance bounded by its load regulation), a
copper lead of 0.5 m and 0.5 mm² from its + terminal to a switch (one element with the switch, as in ``s26``), the
resistors, a second lead of the same copper back to the supply's − terminal, and two Fluke 87V multimeters placed by the
set-up: one as a voltmeter (its voltage input, 10 MΩ in parallel with its < 100 pF), one as an ammeter (its µA input:
100 Ω burden, its mA input: 1.8 Ω, both behind the 0.44 A fuse; its A input: 0.03 Ω behind the 11 A fuse)
(``instruments_electric.MeterPart``). The resistors are Vishay PR02 (2 W, ±5 %) at their marked values: the sheet's
tolerance and its temperature coefficient (a bound of either sign) are a band, not a value (design §2.3, §7 row 6); each
resistor's film temperature, its derated power and its voltage limit are the sheet's at the settled operating point
(``circuit_parts.PR02Resistor.steady``: the set-up is refused where the film would pass 250 °C). In the transient each
resistor is the part at its marked value (``PR02Resistor.element``): the sheet's self-heated element is quasi-static
(its film at the steady temperature of the instantaneous power, no thermal time constant being printed), and the
nanosecond in which the voltmeter's 100 pF takes its charge would put the whole supply across one resistor of a pair and
«heat» its film past 250 °C (6 V on 10 Ω: 3.6 W) — a film that cannot heat in a nanosecond; with its TCR taken as 0
(the band's middle) the element's resistance is the marked value at any temperature, so nothing else changes.

The sets (design §4.2): 10, 20 and 47 Ω; 100, 200 and 470 kΩ; three of 1 MΩ. The connections: R1 and R2 in series;
R1 and R2 in parallel; R1 in series with R2 ∥ R3 (mixed). The meters' places: the voltmeter across R1, R2, R3 or the
whole connection (between its two ends a and b), or not connected; the ammeter in the main line (between the switch and
a), in the branch of R1, R2 or R3 (in series with that resistor, between the branch's junction and the resistor), or not
connected. A place that does not exist in a connection is refused with the reason (``place_refusal``).

The world's clock: t = 0 is the moment the switch closes. The circuit is computed from 1 ms before from its operating
point with the switch open (``theories.approx.circuits``: TR-BDF2 with error control) and reported at fixed sample
times (``sample_times``); a meter's display follows its input with the manual's response (one pole, 80 % of a step in
100 ms; ``instruments_electric.Display``), on the smallest range that holds it in 6000 counts, rounded to the range's
resolution, «OL» beyond; the error of a reading is the manual's accuracy.

A second method (``closed_form``): the same network solved by the rules of series and parallel connection — every
resistance of the bench, the meters' and the leads' included, reduced to the supply's load, the current divided among
the branches and the voltage among the parts in series — and the same without the meters (``closed_form(...,
meters=False)``, the reference of a reading «without the meters»).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from lfphys.core import data as D
from lfphys.i18n import T
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import circuit_parts as CP
from lfphys.theories.models import instruments_electric as M

LEAD_LENGTH = 0.5          # m, each of the two leads
LEAD_AREA = 0.5e-6         # m²
METER = "fluke_87v"
SUPPLY = "agilent_e3610a"
TOLERANCE = 0.05           # the PR02's ±5 %: the sheet offers «± 1 %; ± 5 %», ±5 % on E24 values (all of the sets'),
                           # the school kit's one tolerance with s24 and s27 (review R-S4a X1; ±1 % before)
T_PRE = 1e-3               # s: the circuit starts this long before the switch closes, from its operating point
T_END = 10.0               # s: the longest run computed (later frames show the last sample)
T_AMB = 20.0               # °C: the room (the resistors' ambient)
IABSTOL = 1e-15            # A: the solver's absolute current tolerance (a 1 MΩ chain carries microamperes)

SETS = {"low": (10.0, 20.0, 47.0), "mid": (100e3, 200e3, 470e3), "high": (1e6, 1e6, 1e6)}
TOPOLOGIES = ("series", "parallel", "mixed")
VM_PLACES = ("R1", "R2", "R3", "all", "none")
AM_PLACES = ("main", "R1", "R2", "R3", "none")
INPUTS = ("mA", "A", "uA")

#: the resistors of each connection
RESISTORS = {"series": ("R1", "R2"), "parallel": ("R1", "R2"), "mixed": ("R1", "R2", "R3")}
#: the branches an ammeter can be put in (a resistor of a parallel group)
BRANCHES = {"series": (), "parallel": ("R1", "R2"), "mixed": ("R2", "R3")}


def supply_range(U: float) -> tuple[str, float]:
    """The E3610A's range for the set voltage and the current limit used: its 8 V / 3 A range up to 8 V, its 15 V / 2 A
    range above, the limit at the range's full current."""
    return ("8V", 3.0) if U <= 8.0 else ("15V", 2.0)


def lead_resistance() -> float:
    return D.copper_wire_resistance(LEAD_LENGTH, LEAD_AREA, 20.0)


@dataclass(frozen=True)
class Setup:
    U: float
    topology: str = "series"
    set: str = "low"
    vm: str = "none"
    am: str = "none"
    inp: str = "mA"

    @classmethod
    def of(cls, p: dict) -> "Setup":
        return cls(float(p["U"]), str(p.get("topology", "series")), str(p.get("set", "low")),
                   str(p.get("voltmeter", "none")), str(p.get("ammeter", "none")), str(p.get("input", "mA")))

    @property
    def values(self) -> dict:
        """The resistors' marked values (Ω)."""
        r = SETS[self.set]
        return {n: r[k] for k, n in enumerate(RESISTORS[self.topology])}


def place_refusal(s: Setup):
    """None when the meters' places exist in the connection, else (text, hint) as ``T``s."""
    if s.topology not in TOPOLOGIES or s.set not in SETS or s.vm not in VM_PLACES or s.am not in AM_PLACES \
            or s.inp not in INPUTS:
        return (T("unknown set-up"), T("choose the set-up's values from the lists"))
    rs = RESISTORS[s.topology]
    if s.vm in ("R1", "R2", "R3") and s.vm not in rs:
        return (T("this connection has no {r}: it has {rs}", r=s.vm, rs=list(rs)),
                T("put the voltmeter across a resistor of the connection or across the whole of it"))
    if s.am in ("R1", "R2", "R3") and s.am not in BRANCHES[s.topology]:
        if s.topology == "series":
            return (T("a series connection has no branches: one current flows through R1, R2 and the main line"),
                    T("put the ammeter in the main line"))
        if s.am == "R1":
            return (T("in this connection R1 lies in the main line: its current is the main line's"),
                    T("put the ammeter in the main line, or in the branch of R2 or R3"))
        return (T("this connection has no {r}: it has {rs}", r=s.am, rs=list(rs)),
                T("put the ammeter in the main line or in a branch of the connection"))
    return None


# ------------------------------------------------------------------------------------------------------------------
# the network: its parts, nodes and their resistances

@dataclass(frozen=True)
class Part:
    name: str
    kind: str          # "supply", "switch", "lead", "resistor", "ammeter", "voltmeter"
    a: str
    b: str


def layout(s: Setup, meters: bool = True) -> list:
    """The bench's parts with their nodes (``Part``): the supply p → 0, the switch with the first lead p → s (s = a
    without an ammeter in the main line), the ammeter in the main line s → a, the connection between a and b, the
    voltmeter across its place, the return lead b → 0. ``meters=False``: the same bench without the two meters."""
    vm = s.vm if meters else "none"
    am = s.am if meters else "none"
    parts = [Part("PS", "supply", "p", "0")]
    top = "s" if am == "main" else "a"
    parts.append(Part("S", "switch", "p", top))
    if am == "main":
        parts.append(Part("AM", "ammeter", "s", "a"))
    if s.topology == "series":
        parts += [Part("R1", "resistor", "a", "m"), Part("R2", "resistor", "m", "b")]
    else:
        j = "a" if s.topology == "parallel" else "m"
        if s.topology == "mixed":
            parts.append(Part("R1", "resistor", "a", "m"))
        for r in BRANCHES[s.topology]:
            if am == r:
                x = "x" + r[1]
                parts += [Part("AM", "ammeter", j, x), Part(r, "resistor", x, "b")]
            else:
                parts.append(Part(r, "resistor", j, "b"))
    if vm != "none":
        if vm == "all":
            a, b = "a", "b"
        else:
            p = next(q for q in parts if q.name == vm)
            a, b = p.a, p.b
        parts.append(Part("VM", "voltmeter", a, b))
    parts.append(Part("W2", "lead", "b", "0"))
    return parts


class Bench:
    """The circuit of one set-up (``Setup``), its run, and what the meters show."""

    def __init__(self, s: Setup, *, t_end: float = T_END):
        refused = place_refusal(s)
        if refused is not None:
            raise ValueError(refused[0])
        self.s = s
        self.meter = M.Multimeter(METER)
        rng, i_lim = supply_range(s.U)
        self.supply = M.LabSupply(SUPPLY, rng)
        self.range = rng
        self.i_limit = i_lim
        self.r_lead = lead_resistance()
        self.r_out = self.supply.r_out(s.U)
        self.t_end = float(t_end)
        self.resistors = {n: CP.PR02Resistor(R, TOLERANCE, deviation=0.0, tcr=0.0) for n, R in s.values.items()}
        self.parts = layout(s)
        self.netlist = {p.name: [p.a, p.b] for p in self.parts}
        self.has = {p.name for p in self.parts}
        self.meters = {}
        els = []
        cu = D.COPPER_IACS
        lead = dict(length=LEAD_LENGTH, area=LEAD_AREA, resistivity=cu["rho20"], alpha=cu["alpha20"],
                    t_ref_K=293.15, temperature_K=293.15)
        self.elements = {}
        for p in self.parts:
            if p.kind == "supply":
                new = self.supply.elements("PS", p.a, p.b, v_set=s.U, i_limit=i_lim)
            elif p.kind == "switch":
                # the switch with an ideal contact on the first lead: closed, it is the lead's copper (one element, as
                # in s26: no node between two resistances of very different size)
                new = [K.Switch("S", p.a, p.b, r_on=self.r_lead, r_off=math.inf, schedule=[(0.0, True)], closed=False)]
            elif p.kind == "lead":
                new = [K.Wire("W2", p.a, p.b, **lead)]
            elif p.kind == "resistor":
                new = [self.resistors[p.name].element(p.name, p.a, p.b, T_AMB)]
            elif p.kind == "ammeter":
                mp = M.MeterPart(self.meter, "AM", p.a, p.b, role="ammeter", terminal=s.inp)
                self.meters["AM"] = mp
                new = mp.elements()
            else:
                mp = M.MeterPart(self.meter, "VM", p.a, p.b, role="voltmeter", capacitance=True)
                self.meters["VM"] = mp
                new = mp.elements()
            for e in new:
                self.elements[e.name] = e
            els += new
        self.circuit = K.Circuit()
        self.circuit.add(*els)
        self.ts = sample_times(self.t_end)
        self.tr = self.circuit.transient(self.t_end, t0=-T_PRE, start="dc", t_points=self.ts, iabstol=IABSTOL)
        self.displays = {k: M.Display(self.meter.response_tau("dc")) for k in self.meters}
        self.t = np.zeros(0)
        self.v: dict = {}
        self.i: dict = {}
        self.events: list = []
        self._pull(0.0)

    # --- the run -------------------------------------------------------------------------------------------------------
    def _pull(self, t_until: float):
        """Compute the circuit to the first sample at or after ``t_until``."""
        t_until = min(float(t_until), self.t_end)
        if self.t.size and self.t[-1] >= t_until - 1e-12:
            return
        k = int(np.searchsorted(self.ts, t_until - 1e-12))
        target = float(self.ts[min(k, self.ts.size - 1)])
        ch = self.tr.advance(target)
        ts = np.asarray(ch["t"], float)
        if not ts.size:
            return
        new_v = {k2: np.asarray(v, float) for k2, v in ch["v"].items()}
        new_i = {k2: np.asarray(v, float).reshape(ts.size, -1)[:, 0] for k2, v in ch["i"].items()}
        for key, mp in self.meters.items():
            sig = mp.signal(new_v, new_i)
            if key == "VM":                        # the meter's own current: its input resistance and capacitance
                new_i["VM"] = new_i["VM"] + new_i["VM.C"]
            self.displays[key].push(ts, sig)
        new_i.pop("VM.C", None)
        self.t = np.concatenate((self.t, ts))
        for k2, v in new_v.items():
            self.v[k2] = np.concatenate((self.v.get(k2, np.zeros(0)), v))
        for k2, v in new_i.items():
            self.i[k2] = np.concatenate((self.i.get(k2, np.zeros(0)), v))
        self.events += ch["events"]

    def advance(self, t: float):
        self._pull(t)

    def index_at(self, t: float) -> int:
        """The last sample at or before t (within 10⁻⁹ s)."""
        self._pull(t)
        return max(0, int(np.searchsorted(self.t, t + 1e-9, side="right")) - 1)

    # --- quantities at a sample ------------------------------------------------------------------------------------------
    def volt(self, node: str, k: int) -> float:
        return 0.0 if node == "0" else float(self.v[node][k])

    def across(self, name: str, k: int) -> float:
        a, b = self.netlist[name]
        return self.volt(a, k) - self.volt(b, k)

    def current(self, name: str, k: int) -> float:
        return float(self.i[name][k])

    def supply_current(self, k: int) -> float:
        return -float(self.i["PS"][k])

    def signal(self, key: str, k: int) -> float:
        """What the meter measures at sample k: the current into its red lead, or the voltage between its leads."""
        return self.current("AM", k) if key == "AM" else self.across("VM", k)

    def display(self, key: str, k: int) -> float:
        return float(self.displays[key].y[k])

    def reading(self, key: str, k: int):
        """A meter's display at sample k (``instruments_electric.Reading``)."""
        return self.meters[key].reading(self.display(key, k))

    # --- the bench's own numbers (the drawer) ------------------------------------------------------------------------------
    def sheet(self, name: str, k: int) -> dict:
        """A resistor's state by its data sheet at sample k: power, film temperature, flags, the drift band."""
        st = self.resistors[name].steady(U=self.across(name, k), T_amb=T_AMB)
        lo, hi = self.resistors[name].drift_band(st["P"], T_AMB)
        st["band"] = (lo, hi)
        st["P_max"] = self.resistors[name].limits(T_AMB)["P_max"]
        return st


def sample_times(t_end: float = T_END) -> np.ndarray:
    """The reported samples (s): 1 ms before the switch closes, then after it closes at 0: 1 µs, every 20 µs to 2 ms (the
    voltmeter's 100 pF charges through up to 0.5 MΩ: 50 µs), every 0.1 ms to 20 ms, every 1 ms to 0.25 s, every 10 ms to
    1 s (every frame of the screens falls on one), every 50 ms after."""
    pre = np.array([-T_PRE, 0.0])
    fine = np.concatenate(([1e-6], np.arange(1, 101) * 20e-6, 2e-3 + np.arange(1, 181) * 1e-4,
                           0.02 + np.arange(1, 231) * 1e-3, 0.25 + np.arange(1, 76) * 0.01))
    tail = 1.0 + np.arange(1, int(round((t_end - 1.0) / 0.05)) + 1) * 0.05
    ts = np.unique(np.round(np.concatenate((pre, fine, tail)), 12))
    keep = np.concatenate(([True], np.diff(ts) > 1e-9))
    return ts[keep & (ts <= t_end + 1e-12)]


# ------------------------------------------------------------------------------------------------------------------
# the second method: the rules of series and parallel connection

def _par(*rs):
    return 1.0 / sum(1.0 / r for r in rs)


def closed_form(s: Setup, *, meters: bool = True) -> dict:
    """The bench solved by the rules of series and parallel connection, every part a resistance (the resistors at their
    marked values, the meters' input or burden, the leads, the supply's output resistance), the supply in constant
    voltage or, beyond its limit, constant current: dict(I (from the supply), U_ab (across the whole connection), U
    (each resistor's voltage), I_R (each resistor's current), VM (the voltage across the voltmeter's place), AM (the
    current at the ammeter's place)). ``meters=False``: the same bench without the meters, ``VM`` and ``AM`` then the
    voltage and the current at the places the set-up names (None for a place «none»)."""
    meter = M.INSTRUMENTS[METER]["data"]
    RV = meter["R_in"]
    RA = meter["burden"][s.inp]
    vm = s.vm if meters else "none"
    am = s.am if meters else "none"
    R = s.values
    sup = M.LabSupply(SUPPLY, supply_range(s.U)[0])
    r_out = sup.r_out(s.U)
    r_lead = lead_resistance()

    def z(r):  # the resistor with the voltmeter across it
        return _par(R[r], RV) if vm == r else R[r]

    def zb(r):  # a branch: the ammeter in series with the resistor
        return (RA if am == r else 0.0) + z(r)

    if s.topology == "series":
        z_net = z("R1") + z("R2")
    elif s.topology == "parallel":
        z_net = _par(zb("R1"), zb("R2"))
    else:
        z_net = z("R1") + _par(zb("R2"), zb("R3"))
    z_ab = _par(z_net, RV) if vm == "all" else z_net
    z_tot = r_out + r_lead + (RA if am == "main" else 0.0) + z_ab + r_lead
    I = s.U / z_tot
    if I > supply_range(s.U)[1]:
        I = supply_range(s.U)[1]
    U_ab = I * z_ab
    I_net = U_ab / z_net
    Ur, Ir = {}, {}
    if s.topology == "series":
        for r in ("R1", "R2"):
            Ur[r] = I_net * z(r)
            Ir[r] = Ur[r] / R[r]
        branch = {}
    elif s.topology == "parallel":
        branch = {r: U_ab / zb(r) for r in ("R1", "R2")}
        for r in ("R1", "R2"):
            Ur[r] = branch[r] * z(r)
            Ir[r] = Ur[r] / R[r]
    else:
        z23 = _par(zb("R2"), zb("R3"))
        Ur["R1"] = I_net * z("R1")
        Ir["R1"] = Ur["R1"] / R["R1"]
        u23 = I_net * z23
        branch = {r: u23 / zb(r) for r in ("R2", "R3")}
        for r in ("R2", "R3"):
            Ur[r] = branch[r] * z(r)
            Ir[r] = Ur[r] / R[r]
    out = {"I": I, "U_ab": U_ab, "U": Ur, "I_R": Ir, "VM": None, "AM": None}
    place_v = s.vm
    if place_v == "all":
        out["VM"] = U_ab
    elif place_v in Ur:
        out["VM"] = Ur[place_v]
    place_a = s.am
    if place_a == "main":
        out["AM"] = I
    elif place_a in branch:
        out["AM"] = branch[place_a]
    return out
