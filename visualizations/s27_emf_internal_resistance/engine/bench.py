# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The school bench of ``s27_emf_internal_resistance`` (EX4 design ``lfphys/sources/explore_EX4_2026-12-07_design.md``
§4, §4.3; step W27): a source, a switch, an ammeter, a load and the leads in one loop, a voltmeter across the source
(or across the source and the ammeter), computed by the engine's network solver, and what the meters show.

The bench (every part's values are the engine's, from the documents its modules quote):

* **the source** (``SOURCES``): an Energizer E91 AA alkaline cell fresh or half discharged
  (``lfphys.theories.models.cell``: the fitted equivalent circuit, its EMF E(Q) a nonlinear capacitor of the charge
  drawn, an ohmic R0 and three polarisation branches), the same fresh cell with a Vishay PR02 4.7 Ω resistor in series
  (the Institute of Physics' Episode 121: «'cells' with artificially high internal resistance»;
  ``circuit_parts.PR02Resistor`` at its marked value), or the laboratory
  supply Agilent E3610A set to 1.5 V on its 8 V range with the range's 3 A current limit
  (``instruments_electric.LabSupply``: its output resistance bounded by its load regulation);
* **the switch** with an ideal contact on the first copper lead (0.5 m of 0.5 mm², ``core.data.COPPER_IACS``), one
  element with it (as in ``s26_lamp_circuit``);
* **the ammeter**: a Fluke 87V on its A input (0.03 Ω behind the 11 A fuse) or its mA input (1.8 Ω behind the 0.44 A
  fuse) (``instruments_electric.MeterPart``);
* **the load** (``LOADS``): a PHYWE slide rheostat 06112-03 (33 Ω, constantan, 2.2 A) used as a variable resistor between
  its end a and its slider, the slider set so that 20, 10, 5, 2, 1 or 0.5 Ω of its winding are in the loop
  (``circuit_parts.Rheostat``; a continuous slider at its marked 33 Ω), or no load: the ammeter itself is the short;
* **the second lead** of the same copper back to the source's − terminal;
* **the voltmeter**: a second Fluke 87V on its voltage input (10 MΩ) across the source's terminals, or across the
  source and the ammeter (from the ammeter's COM side to the source's −).

The world's clock: t = 0 is the moment the switch closes. The circuit is computed from 1 ms before, from its DC
operating point with the switch open (``theories.approx.circuits``: TR-BDF2 with error control, ``RELTOL``), which for
the cell is the rested cell (its polarisation and its charge at rest: ``cell`` docstring, review R-E4a C2), so the cell
is connected at t = 0 as a rested cell. ``t_open`` opens the switch again (the Watch's recovery). Each meter's display follows its input with the manual's one pole (80 % of a step in 100 ms;
``instruments_electric.Display``) and reads on the smallest range that holds it in 6000 counts with the manual's
accuracy (``Multimeter.read_dc``).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.linalg import expm

from lfphys.core import data as D
from lfphys.i18n import T
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import cell as CE
from lfphys.theories.models import circuit_parts as CP
from lfphys.theories.models import instruments_electric as M

METER = "fluke_87v"
SUPPLY = "agilent_e3610a"
RHEOSTAT = "phywe_06112_03"      # PHYWE 06112-03: 33 Ω, 2.2 A (its operating instructions' table)
R_ART = 4.7                      # Ω: the artificial cell's PR02 in series (IOP Episode 121)
V_SUPPLY = 1.5                   # V: the E3610A's setting («the lab supply as the source», design §4.3 way 6)
I_LIMIT = 3.0                    # A: its 8 V range's full current, the current limit set
LEAD_LENGTH, LEAD_AREA = 0.5, 0.5e-6
T_PRE = 1e-3                     # s: the circuit starts this long before the switch closes, from its DC point
START = "dc"                     # the transient's start (the rested cell; "zero" gives the same run, a test)
T_END = 60.0                     # s: the longest run (the design's «time 0–60 s»)
T_ROOM = 21.0                    # °C: the room's and the cell's default temperature (the handbook's discharges «at 21C»)
TEMPS = (-20.0, 0.0, 21.0, 40.0)  # °C: the cell's temperatures of Explore (bulletin fig. 2's range; the model's −20…50)
RELTOL = 1e-7                    # the transient's relative tolerance
IABSTOL = 1e-15                  # A: a voltmeter passes 0.16 µA
ENERGY_TOL = 3e-6                # the energy ledger's relative tolerance at RELTOL (measured ≤ 1e-6 over the atlases)

SOURCES = ("fresh", "half", "art", "supply")
LOADS = ("r20", "r10", "r5", "r2", "r1", "r05", "short")
R_LOAD = {"r20": 20.0, "r10": 10.0, "r5": 5.0, "r2": 2.0, "r1": 1.0, "r05": 0.5, "short": None}
VOLTMETER = ("cell", "cell_am")
INPUTS = ("A", "mA")

#: the moments the screens show (s after the switch closes): 0 (the switch still open: the frame at the closing's own
#: moment shows the state just before it) and 1-2-5 from 1 ms to 50 s, then 60 s
T_POS = [0.0] + [m * 10.0 ** e for e in range(-3, 2) for m in (1.0, 2.0, 5.0)] + [60.0]
T_POS = [float(f"{x:.6g}") for x in T_POS]
#: moments every run lands on exactly (the checks' moments)
LANDMARKS = (1e-6, 1e-3, 1.0)


def lead_resistance() -> float:
    return D.copper_wire_resistance(LEAD_LENGTH, LEAD_AREA, 20.0)


def _lead_kw() -> dict:
    cu = D.COPPER_IACS
    return dict(length=LEAD_LENGTH, area=LEAD_AREA, resistivity=cu["rho20"], alpha=cu["alpha20"], t_ref_K=293.15,
                temperature_K=293.15)


@dataclass(frozen=True)
class Setup:
    source: str = "fresh"
    load: str = "r10"
    vm: str = "cell"
    input: str = "A"
    T_C: float = T_ROOM
    t_open: float | None = None

    @classmethod
    def of(cls, p: dict) -> "Setup":
        t_open = p.get("t_open")
        t_open = None if (t_open is None or float(t_open) <= 0.0) else float(t_open)
        return cls(str(p.get("source", "fresh")), str(p.get("load", "r10")), str(p.get("vm", "cell")),
                   str(p.get("input", "A")), float(p.get("T_C", T_ROOM)), t_open)

    @property
    def is_cell(self) -> bool:
        return self.source in ("fresh", "half", "art")


class Bench:
    """The circuit of one set-up (``Setup``), its run (pulled on demand to exact moments), and what the meters show.

    Nodes: ``p`` the source's + terminal (its − is ground "0"; the artificial cell's E91 sits between ``q`` and 0, its
    resistor between ``q`` and ``p``), ``a`` after the switch and the first lead, ``b`` after the ammeter, ``c`` after the
    load, then the second lead to 0 (with no load the lead starts at ``b``); the rheostat's free end ``x``."""

    def __init__(self, s: Setup):
        if s.source not in SOURCES or s.load not in LOADS or s.vm not in VOLTMETER or s.input not in INPUTS:
            raise ValueError(T("unknown set-up {s}", s=str(s)))
        self.s = s
        self.meter = M.Multimeter(METER)
        self.r_lead = lead_resistance()
        parts = []
        self.cell = None
        self.r_art = None
        if s.is_cell:
            self.cell = CE.e91("fresh" if s.source == "art" else s.source, s.T_C)
            if s.source == "art":
                self.r_art = CP.PR02Resistor(R_ART)       # at its marked value, α = 0 (the band's middle; stated)
                parts.append(CE.cell_element(self.cell, "E", "q", "0"))
                parts.append(self.r_art.element("RS", "q", "p"))
            else:
                parts.append(CE.cell_element(self.cell, "E", "p", "0"))
        else:
            self.supply = M.LabSupply(SUPPLY, "8V")
            parts += self.supply.elements("PS", "p", "0", v_set=V_SUPPLY, i_limit=I_LIMIT)
        sched = [(0.0, True)] + ([(s.t_open, False)] if s.t_open else [])
        # the switch with an ideal contact on the first lead: one element (s26_lamp_circuit's reason: no node between
        # two resistances of very different size)
        parts.append(K.Switch("S", "p", "a", r_on=self.r_lead, r_off=math.inf, schedule=sched, closed=False))
        self.am = M.MeterPart(self.meter, "AM", "a", "b", role="ammeter", terminal=s.input)
        parts += self.am.elements()
        R = R_LOAD[s.load]
        self.rheostat = None
        if R is None:
            parts.append(K.Wire("W2", "b", "0", **_lead_kw()))
        else:
            self.rheostat = CP.Rheostat("RL", "b", "c", "x", RHEOSTAT, x=R / CP.RHEOSTATS[RHEOSTAT]["R"])
            parts.append(self.rheostat)
            parts.append(K.Wire("W2", "c", "0", **_lead_kw()))
        self.vm = M.MeterPart(self.meter, "VM", "p" if s.vm == "cell" else "b", "0", role="voltmeter")
        parts += self.vm.elements()
        self.parts = parts
        self.netlist = {e.name: list(e.nodes) for e in parts}
        self.circuit = K.Circuit()
        self.circuit.add(*parts)
        self.xs: dict = {}
        self.cols = ({nm: self.circuit.node(f"E.{nm}") for nm in [f"v{j + 1}" for j in range(len(self.cell.C))] + ["dq"]}
                     if self.cell is not None else {})
        # the start: the solver's DC operating point with the switch open, which for the cell is the rested cell (its
        # branches and its charge held at rest: cell docstring, review R-E4a C2). [error in earlier] (review R-S4a D4)
        # the engine's DC balance test refused the artificial cell with the voltmeter across the source and the ammeter
        # (its node p carried only the resistor's rounding current), and this world started from rest («zero») instead;
        # the engine's per-node floor at its current tolerance admits it, and both starts give the same run to the last
        # bit (tests/test_s27_bench.py)
        self.tr = self.circuit.transient(T_END, t0=-T_PRE, start=START, reltol=RELTOL, iabstol=IABSTOL)
        self.disp = {"VM": M.Display(self.meter.response_tau("dc")), "AM": M.Display(self.meter.response_tau("dc"))}
        self.t = np.zeros(0)
        self.v: dict = {}
        self.i: dict = {}
        self.q_drawn = np.zeros(0)     # C drawn from the source since t0
        self.events: list = []
        self._pull(0.0)

    # --- the run ------------------------------------------------------------------------------------------------------
    @property
    def t_done(self) -> float:
        return float(self.t[-1]) if self.t.size else -T_PRE

    def _pull(self, t_until: float):
        """Compute the circuit to exactly ``t_until`` (landing on the landmarks and the switch's moments on the way)."""
        t_until = min(float(t_until), T_END)
        if self.t.size and self.t[-1] >= t_until - 1e-15 * max(1.0, abs(t_until)):
            return
        stops = [x for x in LANDMARKS if self.t_done < x < t_until] + [t_until]
        for ts in stops:
            self._chunk(ts)

    def _chunk(self, t_until: float):
        ch = self.tr.advance(t_until)
        ts = np.asarray(ch["t"], float)
        if not ts.size:
            return
        n = ts.size
        new_v = {k: np.asarray(x, float) for k, x in ch["v"].items()}
        new_i = {}
        for k, x in ch["i"].items():
            x = np.asarray(x, float)
            if x.ndim > 1 and k == "RL":
                for j, pin in enumerate(("a", "w", "b")):
                    new_i[f"RL.{pin}"] = x.reshape(n, -1)[:, j]
            else:
                new_i[k] = x.reshape(n, -1)[:, 0]
        i_src = self._source_current(new_i)
        if self.t.size:
            tt = np.concatenate(([self.t[-1]], ts))
            ii = np.concatenate(([self.source_current(self.t.size - 1)], i_src))
            q = float(self.q_drawn[-1]) + np.cumsum(np.diff(tt) * (ii[:-1] + ii[1:]) / 2.0)
        else:
            q = np.concatenate(([0.0], np.cumsum(np.diff(ts) * (i_src[:-1] + i_src[1:]) / 2.0)))
        self.q_drawn = np.concatenate((self.q_drawn, q))
        for key, mp in (("VM", self.vm), ("AM", self.am)):
            self.disp[key].push(ts, mp.signal(new_v, new_i))
        self.t = np.concatenate((self.t, ts))
        for k, x in new_v.items():
            self.v[k] = np.concatenate((self.v.get(k, np.zeros(0)), x))
        for k, x in new_i.items():
            self.i[k] = np.concatenate((self.i.get(k, np.zeros(0)), x))
        self.events += ch["events"]
        if self.cell is not None:
            x = np.asarray(ch["x"], float).reshape(n, -1)
            for nm, col in self.cols.items():
                self.xs[nm] = np.concatenate((self.xs.get(nm, np.zeros(0)), x[:, col]))

    def _source_current(self, i: dict) -> np.ndarray:
        """The current out of the source's + terminal."""
        if self.s.source == "supply":
            return -np.asarray(i["PS"], float)
        return -np.asarray(i["E"], float)

    def advance(self, t: float):
        self._pull(t)

    def run_all(self, moments=T_POS):
        """The whole run, landing on every moment of ``moments``."""
        for z in moments:
            self._pull(z)
        self._pull(T_END)

    def index_at(self, t: float) -> int:
        """The last sample at or before t (the left side of the switch's closing at t = 0 is its first sample there)."""
        self._pull(t)
        k = int(np.searchsorted(self.t, t + 1e-12 * max(1.0, abs(t)), side="right")) - 1
        if t <= 0.0:   # the closing's own moment: the first sample at t = 0 is the left state (the switch still open)
            z = np.flatnonzero(np.abs(self.t) <= 1e-15)
            if z.size:
                k = int(z[0])
        return max(0, k)

    # --- quantities at a sample ------------------------------------------------------------------------------------------
    def volt(self, node: str, k: int) -> float:
        return 0.0 if node == "0" else float(self.v[node][k])

    def source_current(self, k: int) -> float:
        return float(-self.i["PS"][k] if self.s.source == "supply" else -self.i["E"][k])

    def terminal_voltage(self, k: int) -> float:
        return self.volt("p", k)

    def load_power(self, k: int) -> float | None:
        if self.rheostat is None:
            return None
        return float(self.i["RL.a"][k]) * (self.volt("b", k) - self.volt("c", k))

    def open_circuit(self) -> float:
        """The source's terminal voltage before the switch closes (the operating point with only the voltmeter on it)."""
        return self.volt("p", self.index_at(0.0))

    def reading(self, key: str, k: int):
        """A meter's display at sample k (``instruments_electric.Reading``)."""
        mp = self.vm if key == "VM" else self.am
        return mp.reading(float(self.disp[key].y[k]))

    def reading_before(self):
        """The voltmeter's display just before the switch closes (what the student reads with the switch open)."""
        return self.reading("VM", self.index_at(0.0))

    def cell_states(self, k: int) -> dict | None:
        """The cell's own unknowns at sample k: E(Q) at its charge drawn now (V), the ohmic drop R0·i (V), the three
        polarisation branches' voltages (V) and the charge drawn (C)."""
        if self.cell is None:
            return None
        c = self.cell
        q = float(self.xs["dq"][k])
        E, _ = c.emf(c.Q0 + q)
        R, _ = c.resistances(c.Q0 + q)
        return {"E_now": E, "ohmic": R[0] * self.source_current(k), "v": [float(self.xs[f"v{j + 1}"][k])
                                                                          for j in range(len(c.C))], "dq": q}

    def supply_limited(self, k: int) -> bool:
        return self.s.source == "supply" and self.source_current(k) >= I_LIMIT * (1.0 - 1e-9)

    def limit_time(self) -> float | None:
        """The first sample at which the supply's current is at its limit (the constant-current mode)."""
        if self.s.source != "supply":
            return None
        cur = -self.i["PS"]
        on = np.flatnonzero((cur >= I_LIMIT * (1.0 - 1e-9)) & (self.t >= 0.0))
        return float(self.t[on[0]]) if on.size else None

    def rheostat_crossings(self, levels) -> list:
        """The moments the rheostat's winding current |i| (the section a → slider) crosses each level of ``levels`` (A)
        up or down, from the run's samples after the closing: a crossing at the closing's jump is at t = 0; any other is
        placed between the two solver steps that bracket it by linear interpolation (the steps are the run's own,
        adaptive to the current's changes). Returns [(t, level, "up" | "down"), …] in time order."""
        if self.rheostat is None:
            return []
        k0 = self.index_at(0.0)
        t, a = self.t[k0:], np.abs(self.i["RL.a"][k0:])
        out = []
        for lev in levels:
            above = a > lev
            for j in np.flatnonzero(above[1:] != above[:-1]):
                up = bool(above[j + 1])
                if j == 0:
                    tc = 0.0
                else:
                    tc = float(t[j] + (lev - a[j]) * (t[j + 1] - t[j]) / (a[j + 1] - a[j]))
                out.append((tc, float(lev), "up" if up else "down"))
        return sorted(out)

    # --- the second method: the linear network with the state of charge frozen -------------------------------------
    def external_resistance(self) -> float:
        """The resistance the source's terminals see with the switch closed (Ω): the bench's resistive network (the
        leads, the ammeter's burden, the rheostat's section, both voltmeters' 10 MΩ) reduced by a nodal solve written
        here with numpy (1 A injected at p, 0 grounded)."""
        res = []
        for e in self.parts:
            n = e.name
            if n in ("E", "PS", "RS"):
                continue
            if n == "S":
                res.append((e.nodes[0], e.nodes[1], self.r_lead))
            elif n == "AM":
                res.append((e.nodes[0], e.nodes[1], self.am.r))
            elif n == "VM":
                res.append((e.nodes[0], e.nodes[1], self.vm.r))
            elif n == "RL":
                res.append(("b", "c", self.rheostat.R1))
            else:
                res.append((e.nodes[0], e.nodes[1], float(e.R)))
        nodes = sorted({x for a, b, _r in res for x in (a, b)} - {"0"})
        idx = {nm: j for j, nm in enumerate(nodes)}
        G = np.zeros((len(nodes), len(nodes)))
        for a, b, r in res:
            g = 1.0 / r
            for x, y in ((a, b), (b, a)):
                if x != "0":
                    G[idx[x], idx[x]] += g
                    if y != "0":
                        G[idx[x], idx[y]] -= g
        rhs = np.zeros(len(nodes))
        rhs[idx["p"]] = 1.0
        return float(np.linalg.solve(G, rhs)[idx["p"]])

    def linear_state(self, t: float) -> tuple:
        """The source's current at t after the closing (A) and the charge drawn by then (C) by a second method: the cell
        as its linear network about the rested state (E(Q₀) + E′(Q₀)·q, R0 and the branches R_k ∥ C_k at Q₀, frozen) on
        ``external_resistance`` (plus the artificial cell's resistor), solved exactly by the matrix exponential of the
        state equations (v₁, v₂, v₃, q); the supply: its EMF behind its output resistance, or its current limit. The run
        differs from it by the resistances' change with the charge drawn (``dR_dQ_effect``) and the curvature of E(Q)."""
        Rx = self.external_resistance() + (self.r_art.R20 if self.r_art is not None else 0.0)
        if self.cell is None:
            i = min(V_SUPPLY / (self.supply.r_out(V_SUPPLY) + Rx), I_LIMIT)
            return i, i * float(t)
        c = self.cell
        E0, dE = c.emf(c.Q0)
        R, _dR = c.resistances(c.Q0)
        Rs = R[0] + Rx
        nb = len(c.C)
        # states x = (v_1 … v_nb, q); i = (E0 + dE·q − Σv)/Rs
        A = np.zeros((nb + 1, nb + 1))
        bvec = np.zeros(nb + 1)
        for k in range(nb):
            A[k, :nb] -= 1.0 / (Rs * c.C[k])
            A[k, nb] += dE / (Rs * c.C[k])
            A[k, k] -= 1.0 / (R[k + 1] * c.C[k])
            bvec[k] = E0 / (Rs * c.C[k])
        A[nb, :nb] = -1.0 / Rs
        A[nb, nb] = dE / Rs
        bvec[nb] = E0 / Rs
        # x(t) = ∫₀ᵗ e^{A s} ds · b, from the augmented exponential
        Aug = np.zeros((nb + 2, nb + 2))
        Aug[: nb + 1, : nb + 1] = A
        Aug[: nb + 1, nb + 1] = bvec
        x = expm(Aug * float(t))[: nb + 1, nb + 1]
        return float((E0 + dE * x[nb] - np.sum(x[:nb])) / Rs), float(x[nb])

    def linear_current(self, t: float) -> float:
        return self.linear_state(t)[0]

    def dR_dQ_effect(self, t: float) -> float:
        """The largest relative change of the cell's resistances over the charge the linear network draws by t,
        |dR/dQ|·q/R (the term the second method freezes; first order)."""
        if self.cell is None:
            return 0.0
        c = self.cell
        R, dR = c.resistances(c.Q0)
        q = abs(self.linear_state(t)[1])
        return max(abs(d) * q / r for r, d in zip(R, dR))

    # --- the bench's own numbers ---------------------------------------------------------------------------------------
    def describe(self) -> dict:
        d = {"r_lead": self.r_lead, "R_ext": self.external_resistance(), "burden": self.am.r,
             "R_load": R_LOAD[self.s.load]}
        if self.cell is not None:
            cd = self.cell.describe()
            d["cell"] = {k: cd[k] for k in ("E", "R0", "R_100ms", "R_1s", "R_60s", "R_dc", "tau", "Q0_Ah", "T_C")}
        if self.r_art is not None:
            d["r_art"] = self.r_art.R20
        if self.rheostat is not None:
            d["rheostat"] = {"R": self.rheostat.R, "x": self.rheostat.x, "R_aw": self.rheostat.R1,
                             "I_rated": self.rheostat.data["I_max"], "I_safety": self.rheostat.data.get("I_safety")}
        if self.s.source == "supply":
            d["supply"] = {"V": V_SUPPLY, "I_limit": I_LIMIT, "r_out": self.supply.r_out(V_SUPPLY)}
        return d
