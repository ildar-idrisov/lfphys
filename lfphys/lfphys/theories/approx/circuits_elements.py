# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The elements and source waveforms of ``lfphys.theories.approx.circuits`` (EX3 design §2.1; split from it by its
size, §2.8), and the junction limiting the device models use.

**The element interface.** An element has terminals (node names) and optional internal unknowns ``internal`` =
((suffix, kind, abstol), ...), kind "v" (an internal node: its row is Kirchhoff's current law), "i" (a branch
current: its row is the element's own equation) or "x" (another state with its abstol). Its local vector x holds the
terminals' voltages (ground 0) and then its internal unknowns. A linear element returns constant local matrices
``matrices() -> (C, G)`` (q = C x, f = G x + s(t)) and its sources ``source(t, left) -> s``; a nonlinear one
``evaluate(x, t, ctx) -> (q, f, dq/dx, df/dx)`` (local arrays). ``ctx`` (``Ctx``) carries ``left`` (evaluate a source
at the left limit of t), ``scale`` (source stepping), ``first`` (the first Newton iteration of a solve: no limiting,
remember this iterate), ``nolimit`` (a bookkeeping evaluation: do not limit and do not remember) and ``limited`` (set
True when a junction was limited: Newton does not stop on that iteration). ``links()`` declares the element's terminal
pairs: "dc" (a DC path), "short" (zero resistance at DC: an ideal source, an inductor without resistance), "vsrc" (an
ideal voltage source: an algebraic voltage), "cap" (an ideal capacitance), "any" (any coupling at all), for the
refusals ``circuit.floating_node`` and ``circuit.loop_of_sources``. ``next_break(t)`` (its next corner),
``update(t, left)`` (a piecewise-linear element's state for the interval after t), ``events(x, t)`` (functions whose
crossing of zero from below is an event) and ``fire(k, t)`` (a dict for the run's record; ``"restart": False`` when the
event changes no equation, so the run is not re-initialised there), ``waveforms()`` (the independent waveforms that drive it,
which the transient resolves between their corners), ``stored(x)``, ``dissipated(x, t, left)``,
``generated(x, t, left)`` (the energy ledger) complete it (defaults: none).

**Current convention.** An element's terminal current is the current flowing into it at that terminal; for a
two-terminal element the reported current is the one from its first terminal through it to the second (a source
delivering power has i < 0; ``VSource``'s unknown "<name>.i" is the current out of its + terminal).

**Junction limiting** (``pnjlim``, ``v_crit``): SPICE2's (Nagel 1975, ERL-M520, §5.6, the Colon–Kao method): a
junction voltage above V_crit = V_t ln(V_t/(I_S √2)) (eq. (5.23)) is iterated on its current,
V̂ = V_k + V_t ln(1 + (V_{k+1} − V_k)/V_t) while the linearised current is positive, else V_crit.
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.codes import coded
from lfphys.i18n import T

__all__ = ["Element", "Ctx", "Resistor", "Capacitor", "Inductor", "Coupled", "VSource", "ISource", "Switch", "Fuse",
           "Wire", "Ground", "Waveform", "DC", "Sine", "Step", "PWM", "Table", "as_waveform", "pnjlim", "v_crit"]

ABOUT = {
    "layer": "theories", "kind": "approximation",
    "title": T("Lumped circuit elements and source waveforms"),
    "statement": T("Ideal and lumped elements as charge–flux stamps for the circuit solver: resistors, wires (ρ(T)l/A), "
                   "capacitors with ESR, ESL and leakage, inductors with their winding resistance, coupled windings "
                   "(a positive definite inductance matrix), voltage sources with an output resistance and a current "
                   "limit, current sources, switches, fuses (the melting integral I²t); DC, sine, step, PWM (dead time, "
                   "complement) and tabulated waveforms with their corners; SPICE2's junction limiting for devices."),
    "validity": T("lumped: each element far smaller than c times the fastest time of interest; linear R, L, C with "
                  "constant values; switches and fuses change at once (no bounce, no arc); a supply's current limit "
                  "as an ideal crossover"),
    "basis": ["Nagel, SPICE2, ERL-M520, UC Berkeley (1975), §5.6 eq. (5.23)",
              "Ho, Ruehli & Brennan, IEEE Trans. Circuits Syst. 22, 504 (1975) (element stamps)"],
    "conflicts": [T("lfphys.core.em.fdtd: a real component has a size, stray capacitance and inductance and radiates; "
                    "a lumped element has none of them unless they are added as elements")],
}

SQRT2 = math.sqrt(2.0)

def _bad(element, name, value, rule):
    return coded(ValueError(T("{element}: {name} = {value:.6g} is outside its range ({rule})", element=element,
                              name=name, value=float(value), rule=rule)), "circuit.bad_element")


def _positive(element, name, value, *, zero=False, inf=False):
    v = float(value)
    ok = (v >= 0.0 if zero else v > 0.0) and (inf or math.isfinite(v)) and not math.isnan(v)
    if not ok:
        raise _bad(element, name, v if not math.isnan(v) else float("nan"),
                   ("≥ 0" if zero else "> 0") + ("" if inf else ", < ∞"))
    return v



# ------------------------------------------------------------------------------------------------ junction limiting
def v_crit(vt: float, i_s: float) -> float:
    """Nagel (1975) eq. (5.23): V_crit = V_t ln(V_t / (I_S √2)), the point of a junction's I(V) = I_S(e^(V/V_t) − 1)
    of minimum radius of curvature; V_t here is the junction's N·kT/q."""
    return vt * math.log(vt / (i_s * SQRT2))


def pnjlim(v_new: float, v_old: float, vt: float, vcrit: float) -> tuple[float, bool]:
    """The Colon–Kao junction limiting that SPICE2 uses (Nagel 1975, §5.6): above V_crit the next iterate is taken on
    the current of the linearised junction, V̂ = V_old + V_t ln(1 + (V_new − V_old)/V_t), while that current is
    positive (V̂ > 0); if it is not, V̂ = V_crit; below V_crit the voltage is taken as it is. Returns (V̂, limited)."""
    if v_new > vcrit:
        arg = 1.0 + (v_new - v_old) / vt
        v = v_old + vt * math.log(arg) if arg > 0.0 else -math.inf
        if not v > 0.0:
            v = vcrit
        return v, v != v_new
    return v_new, False


# ------------------------------------------------------------------------------------------------ waveforms
class Waveform:
    """A source's value in time; right-continuous: ``value(t)`` is the value just after t, ``value(t, left=True)`` just
    before. ``next_break(t)`` is the first corner strictly after t (inf: none)."""

    def value(self, t: float, left: bool = False) -> float:
        raise NotImplementedError

    def next_break(self, t: float) -> float:
        return math.inf

    def slope(self, t: float, h: float) -> float:
        """dV/dt just after t. Here the difference over h, which the caller takes from its own run (over half the way
        to the next corner where that is nearer); a waveform that knows its slope gives it."""
        h = min(h, 0.5 * (self.next_break(t) - t))
        return (self.value(t + h) - self.value(t)) / h


class DC(Waveform):
    def __init__(self, value: float):
        self.v = float(value)

    def value(self, t, left=False):
        return self.v

    def slope(self, t, h=0.0):
        return 0.0


class Sine(Waveform):
    """offset + peak·sin(2πf(t − start) + phase) from ``start`` on (before it: ``offset``; ``start=None``: always on,
    t measured from 0); peak = √2·rms when ``rms`` is given; ``phase_deg`` in degrees."""

    def __init__(self, f: float, *, peak: float | None = None, rms: float | None = None, phase_deg: float = 0.0,
                 offset: float = 0.0, start: float | None = None):
        if (peak is None) == (rms is None):
            raise coded(ValueError(T("a sine needs exactly one of its peak and RMS values")), "circuit.bad_element")
        self.f = _positive("Sine", "f", f)
        self.peak = float(peak) if peak is not None else SQRT2 * float(rms)
        self.phase = math.radians(float(phase_deg))
        self.offset = float(offset)
        self.start = None if start is None else float(start)

    def value(self, t, left=False):
        if self.start is not None and (t < self.start or (left and t == self.start)):
            return self.offset
        t0 = 0.0 if self.start is None else self.start
        return self.offset + self.peak * math.sin(2.0 * math.pi * self.f * (t - t0) + self.phase)

    def next_break(self, t):
        return self.start if self.start is not None and self.start > t else math.inf

    def slope(self, t, h=0.0):
        if self.start is not None and t < self.start:
            return 0.0
        w = 2.0 * math.pi * self.f
        return self.peak * w * math.cos(w * (t - (self.start or 0.0)) + self.phase)


class Step(Waveform):
    """v0 before t0, v1 after t0 + rise, linear in between (rise = 0: a jump at t0)."""

    def __init__(self, t0: float, v0: float, v1: float, rise: float = 0.0):
        self.t0, self.v0, self.v1 = float(t0), float(v0), float(v1)
        self.rise = _positive("Step", "rise", rise, zero=True)

    def value(self, t, left=False):
        if t < self.t0 or (left and t == self.t0):
            return self.v0
        if self.rise == 0.0 or t >= self.t0 + self.rise:
            return self.v1
        return self.v0 + (self.v1 - self.v0) * (t - self.t0) / self.rise

    def next_break(self, t):
        for b in (self.t0, self.t0 + self.rise):
            if b > t:
                return b
        return math.inf

    def slope(self, t, h=0.0):
        return (self.v1 - self.v0) / self.rise if self.t0 <= t < self.t0 + self.rise else 0.0


class PWM(Waveform):
    """A pulse train of frequency f: ``high`` during [dead, duty·T) of each period and ``low`` otherwise; the period
    starts at t0 = phase_deg/360·T. ``complement=True``: the other switch of a leg, ``high`` during [duty·T + dead, T).
    Ideal edges (each a breakpoint)."""

    def __init__(self, f: float, duty: float, *, high: float = 1.0, low: float = 0.0, phase_deg: float = 0.0,
                 dead: float = 0.0, complement: bool = False):
        self.f = _positive("PWM", "f", f)
        self.T = 1.0 / self.f
        self.duty = float(duty)
        if not 0.0 <= self.duty <= 1.0:
            raise _bad("PWM", "duty", self.duty, "0 ≤ duty ≤ 1")
        self.dead = _positive("PWM", "dead", dead, zero=True)
        self.high, self.low = float(high), float(low)
        self.t0 = float(phase_deg) / 360.0 * self.T
        self.complement = bool(complement)
        on, off = ((self.duty * self.T + self.dead, self.T) if self.complement else (self.dead, self.duty * self.T))
        if on >= off:
            raise _bad("PWM", "dead", self.dead, "dead < the on-time")
        self.on, self.off = on, off

    def _edges(self, k):
        base = self.t0 + k * self.T
        return base + self.on, base + self.off

    def value(self, t, left=False):
        k = math.floor((t - self.t0) / self.T)
        for j in (k - 1, k, k + 1):
            a, b = self._edges(j)
            if (a <= t < b) if not left else (a < t <= b):
                return self.high
        return self.low

    def next_break(self, t):
        k = math.floor((t - self.t0) / self.T) - 1
        while True:
            for e in self._edges(k):
                if e > t:
                    return e
            k += 1

    def slope(self, t, h=0.0):
        return 0.0


class Table(Waveform):
    """Piecewise linear through (times, values), constant beyond the ends; a repeated time is a jump (the first value
    is the left limit)."""

    def __init__(self, times, values):
        self.t = np.asarray(times, float)
        self.v = np.asarray(values, float)
        if self.t.ndim != 1 or self.t.size < 1 or self.t.size != self.v.size or np.any(np.diff(self.t) < 0):
            raise coded(ValueError(T("a table needs times in order, one value per time")), "circuit.bad_element")

    def value(self, t, left=False):
        i = int(np.searchsorted(self.t, t, side="left" if left else "right"))
        if i == 0:
            return float(self.v[0])
        if i >= self.t.size:
            return float(self.v[-1])
        t0, t1 = self.t[i - 1], self.t[i]
        if t1 == t0:
            return float(self.v[i])
        return float(self.v[i - 1] + (self.v[i] - self.v[i - 1]) * (t - t0) / (t1 - t0))

    def next_break(self, t):
        i = int(np.searchsorted(self.t, t, side="right"))
        return float(self.t[i]) if i < self.t.size else math.inf

    def slope(self, t, h=0.0):
        i = int(np.searchsorted(self.t, t, side="right"))
        return float((self.v[i] - self.v[i - 1]) / (self.t[i] - self.t[i - 1])) if 0 < i < self.t.size else 0.0


def as_waveform(w) -> Waveform:
    return w if isinstance(w, Waveform) else DC(float(w))


# ------------------------------------------------------------------------------------------------ elements
class Ctx:
    """What a nonlinear element's ``evaluate`` is told (see the module's docstring)."""

    __slots__ = ("left", "scale", "first", "nolimit", "limited", "mode")

    def __init__(self, left=False, scale=1.0, first=False, nolimit=False, mode="tran"):
        self.left, self.scale, self.first, self.nolimit, self.limited, self.mode = left, scale, first, nolimit, False, mode


class Element:
    """The base of every element (see the module's docstring for the interface)."""

    linear = True
    piecewise = False       # linear, but its matrices change at its breakpoints (``update``)
    internal: tuple = ()    # ((suffix, kind "v" | "i" | "x", abstol or None), ...)
    energy_accounted = True  # stored/dissipated/generated describe all its energy

    def __init__(self, name, *nodes):
        self.name = str(name)
        self.nodes = tuple(str(n) for n in nodes)
        self.idx = None

    @property
    def n_term(self) -> int:
        return len(self.nodes)

    # linear
    def matrices(self):
        raise NotImplementedError

    def source(self, t, left=False):
        return None

    def ac_source(self):
        return None

    # nonlinear
    def evaluate(self, x, t, ctx):
        raise NotImplementedError

    # time structure
    def next_break(self, t):
        return math.inf

    def update(self, t, left=False) -> bool:
        return False

    def events(self, x, t):
        return ()

    def fire(self, k, t) -> dict:
        return {}

    def waveforms(self) -> tuple:
        """The independent waveforms that drive the element, ((waveform, kind "v" | "i"), ...): the transient resolves
        each between its corners to its tolerance (``circuits.Transient``, the sources' test)."""
        return ()

    # energy
    def stored(self, x):
        return 0.0

    def dissipated(self, x, t, left=False):
        return 0.0

    def generated(self, x, t, left=False):
        return 0.0

    # topology (local terminal indices)
    def links(self) -> dict:
        pairs = [(0, j) for j in range(1, self.n_term)]
        return {"dc": pairs, "short": [], "vsrc": [], "cap": [], "any": pairs}

    def currents(self, i_loc):
        """The element's reported current(s) from its local terminal currents (into the element)."""
        return float(i_loc[0]) if self.n_term == 2 else np.asarray(i_loc[:self.n_term], float).copy()


class Ground:
    """Makes ``node`` the reference (0 V), as node "0" is."""

    def __init__(self, node="0"):
        self.node = str(node)
        self.name = "ground:" + self.node


class Resistor(Element):
    def __init__(self, name, a, b, R: float):
        super().__init__(name, a, b)
        self.R = _positive(self.name, "R", R)

    def matrices(self):
        g = 1.0 / self.R
        return np.zeros((2, 2)), np.array([[g, -g], [-g, g]])

    def dissipated(self, x, t, left=False):
        return (x[0] - x[1]) ** 2 / self.R


class Wire(Resistor):
    """A wire of length l and cross-section A: R = ρ(T) l / A, ρ(T) = ρ_ref (1 + α (T − T_ref)) (the material's
    resistivity and temperature coefficient are the caller's, from ``lfphys.core.data``)."""

    def __init__(self, name, a, b, *, length: float, area: float, resistivity: float, alpha: float = 0.0,
                 t_ref_K: float = 293.15, temperature_K: float = 293.15):
        self.length = _positive(str(name), "length", length)
        self.area = _positive(str(name), "area", area)
        rho = _positive(str(name), "resistivity", resistivity) * (1.0 + float(alpha) * (temperature_K - t_ref_K))
        self.resistivity = _positive(str(name), "ρ(T)", rho)
        super().__init__(name, a, b, self.resistivity * self.length / self.area)


class Capacitor(Element):
    """C between a and b, with an equivalent series resistance ``esr``, series inductance ``esl`` and a leakage
    resistance ``r_leak`` across C: a —[esl, esr]— m —[C ∥ r_leak]— b (internal node m when esr or esl > 0)."""

    def __init__(self, name, a, b, C: float, *, esr: float = 0.0, esl: float = 0.0, r_leak: float = math.inf):
        super().__init__(name, a, b)
        self.C = _positive(self.name, "C", C)
        self.esr = _positive(self.name, "ESR", esr, zero=True)
        self.esl = _positive(self.name, "ESL", esl, zero=True)
        self.r_leak = _positive(self.name, "r_leak", r_leak, inf=True)
        self.series = self.esr > 0.0 or self.esl > 0.0
        self.internal = ((("m", "v", None),) if self.series else ()) + ((("i", "i", None),) if self.esl > 0 else ())

    def matrices(self):
        n = 2 + len(self.internal)
        C, G = np.zeros((n, n)), np.zeros((n, n))
        m = 2 if self.series else 0          # the capacitor's upper plate
        gl = 0.0 if math.isinf(self.r_leak) else 1.0 / self.r_leak
        for (i, j), s in (((m, m), 1), ((m, 1), -1), ((1, m), -1), ((1, 1), 1)):
            C[i, j] += s * self.C
            G[i, j] += s * gl
        if self.esl > 0.0:                   # a —(esl, esr)— m: current k = 3 from a to m
            G[0, 3] += 1.0
            G[2, 3] -= 1.0
            C[3, 3] = self.esl               # d(esl i)/dt − (v_a − v_m) + esr i = 0
            G[3, 0], G[3, 2], G[3, 3] = -1.0, 1.0, self.esr
        elif self.esr > 0.0:
            g = 1.0 / self.esr
            for (i, j), s in (((0, 0), 1), ((0, 2), -1), ((2, 0), -1), ((2, 2), 1)):
                G[i, j] += s * g
        return C, G

    def _vc(self, x):
        return (x[2] if self.series else x[0]) - x[1]

    def stored(self, x):
        e = 0.5 * self.C * self._vc(x) ** 2
        return e + (0.5 * self.esl * x[3] ** 2 if self.esl > 0 else 0.0)

    def dissipated(self, x, t, left=False):
        p = 0.0 if math.isinf(self.r_leak) else self._vc(x) ** 2 / self.r_leak
        if self.esl > 0:
            p += self.esr * x[3] ** 2
        elif self.esr > 0:
            p += (x[0] - x[2]) ** 2 / self.esr
        return p

    def links(self):
        cap = [] if self.series else [(0, 1)]
        dc = [] if math.isinf(self.r_leak) else [(0, 1)]
        return {"dc": dc, "short": [], "vsrc": [], "cap": cap, "any": [(0, 1)]}


class Inductor(Element):
    """L between a and b with the winding's resistance ``dcr``; unknown "<name>.i" from a to b."""

    internal = (("i", "i", None),)

    def __init__(self, name, a, b, L: float, *, dcr: float = 0.0):
        super().__init__(name, a, b)
        self.L = _positive(self.name, "L", L)
        self.dcr = _positive(self.name, "DCR", dcr, zero=True)

    def matrices(self):
        C, G = np.zeros((3, 3)), np.zeros((3, 3))
        C[2, 2] = self.L                       # d(L i)/dt − (v_a − v_b) + dcr i = 0
        G[0, 2], G[1, 2] = 1.0, -1.0
        G[2, 0], G[2, 1], G[2, 2] = -1.0, 1.0, self.dcr
        return C, G

    def stored(self, x):
        return 0.5 * self.L * x[2] ** 2

    def dissipated(self, x, t, left=False):
        return self.dcr * x[2] ** 2

    def links(self):
        return {"dc": [(0, 1)], "short": [] if self.dcr > 0 else [(0, 1)], "vsrc": [], "cap": [], "any": [(0, 1)]}


class Coupled(Element):
    """Magnetically coupled windings j = 1..m between (a_j, b_j): fluxes λ = M i, M_ij = K_ij √(L_i L_j) (K symmetric,
    K_ii = 1; a scalar K for two windings), the windings' resistances ``dcr``; M must be positive definite (|K| < 1:
    perfect coupling is the ideal transformer's limit, not an element here). Unknowns "<name>.i1", ... from a_j to b_j.
    Terminals in the order a_1, b_1, a_2, b_2, ..."""

    def __init__(self, name, windings, L, K, *, dcr=None):
        windings = [tuple(w) for w in windings]
        super().__init__(name, *[n for w in windings for n in w])
        m = len(windings)
        if m < 2 or any(len(w) != 2 for w in windings):
            raise coded(ValueError(T("{element}: coupled windings need two or more pairs of terminals",
                                     element=self.name)), "circuit.bad_element")
        self.L = np.array([_positive(self.name, f"L{j + 1}", v) for j, v in enumerate(L)])
        if self.L.size != m:
            raise _bad(self.name, "len(L)", self.L.size, "= the number of windings")
        Kmat = np.array([[1.0, float(K)], [float(K), 1.0]]) if np.ndim(K) == 0 else np.asarray(K, float)
        if Kmat.shape != (m, m) or not np.allclose(Kmat, Kmat.T, rtol=0, atol=0) or np.any(np.diag(Kmat) != 1.0):
            raise coded(ValueError(T("{element}: the coupling matrix must be symmetric with ones on its diagonal",
                                     element=self.name)), "circuit.bad_element")
        self.K = Kmat
        self.M = Kmat * np.sqrt(np.outer(self.L, self.L))
        lam = float(np.linalg.eigvalsh(self.M).min())
        if not lam > 1e-12 * float(self.L.max()):
            raise coded(ValueError(T("{element}: the inductance matrix is not positive definite (smallest "
                                     "eigenvalue {lam:.3g} H)", element=self.name, lam=lam)), "circuit.bad_element")
        self.dcr = np.zeros(m) if dcr is None else np.array([_positive(self.name, f"DCR{j + 1}", v, zero=True)
                                                             for j, v in enumerate(dcr)])
        self.m = m
        self.internal = tuple((f"i{j + 1}", "i", None) for j in range(m))

    def matrices(self):
        m, n = self.m, 3 * self.m
        C, G = np.zeros((n, n)), np.zeros((n, n))
        for j in range(m):
            a, b, k = 2 * j, 2 * j + 1, 2 * m + j
            G[a, k], G[b, k] = 1.0, -1.0
            G[k, a], G[k, b], G[k, k] = -1.0, 1.0, self.dcr[j]
            C[k, 2 * m:] = self.M[j]
        return C, G

    def stored(self, x):
        i = x[2 * self.m:]
        return 0.5 * float(i @ self.M @ i)

    def dissipated(self, x, t, left=False):
        return float(self.dcr @ x[2 * self.m:] ** 2)

    def links(self):
        dc = [(2 * j, 2 * j + 1) for j in range(self.m)]
        short = [p for j, p in enumerate(dc) if self.dcr[j] == 0.0]
        return {"dc": dc, "short": short, "vsrc": [], "cap": [], "any": dc}

    def currents(self, i_loc):
        return np.asarray(i_loc[0:2 * self.m:2], float).copy()


class VSource(Element):
    """An EMF V(t) between a (+) and b (−) with an output resistance ``r_out``: v_a − v_b = V(t) − r_out·i, i the
    current out of the + terminal (unknown "<name>.i"). ``i_limit``: a supply's current limit, i ≤ i_limit (the
    constant-voltage/constant-current crossover: min(V − r_out i − v_ab, i_limit − i) = 0, in ohms·amperes scaled by
    ``r_scale``); a supply cannot sink current through the limit. ``ac``: the AC phasor amplitude."""

    internal = (("i", "i", None),)
    #: "cv" or "cc": the mode a re-initialisation holds the supply in (``Transient._reinit``); None: its own state's
    held_mode = None

    def __init__(self, name, a, b, waveform, *, r_out: float = 0.0, i_limit: float | None = None, ac: complex = 0.0,
                 r_scale: float = 1.0):
        super().__init__(name, a, b)
        self.w = as_waveform(waveform)
        self.r_out = _positive(self.name, "r_out", r_out, zero=True)
        self.i_limit = None if i_limit is None else _positive(self.name, "i_limit", i_limit)
        self.linear = self.i_limit is None
        self.ac = complex(ac)
        self.r_scale = _positive(self.name, "r_scale", r_scale)

    def matrices(self):
        C, G = np.zeros((3, 3)), np.zeros((3, 3))
        G[0, 2], G[1, 2] = -1.0, 1.0
        G[2, 0], G[2, 1], G[2, 2] = 1.0, -1.0, self.r_out
        return C, G

    def source(self, t, left=False):
        return np.array([0.0, 0.0, -self.w.value(t, left)])

    def ac_source(self):
        return np.array([0.0, 0.0, -self.ac])

    def evaluate(self, x, t, ctx):
        V = self.w.value(t, ctx.left) * ctx.scale
        vab, i = x[0] - x[1], x[2]
        a = V - self.r_out * i - vab
        b = self.r_scale * (self.i_limit * ctx.scale - i)
        f = np.array([-i, i, 0.0])
        Jf = np.zeros((3, 3))
        Jf[0, 2], Jf[1, 2] = -1.0, 1.0
        if a <= b if self.held_mode is None else self.held_mode == "cv":   # constant voltage: f_row = −a
            f[2] = -a
            Jf[2] = [1.0, -1.0, self.r_out]
        else:        # constant current
            f[2] = -b
            Jf[2] = [0.0, 0.0, self.r_scale]
        return np.zeros(3), f, np.zeros((3, 3)), Jf

    def mode(self, x, t, left=False) -> str:
        """"cv" or "cc" at the local state x (a supply with a current limit)."""
        if self.i_limit is None:
            return "cv"
        a = self.w.value(t, left) - self.r_out * x[2] - (x[0] - x[1])
        return "cv" if a <= self.r_scale * (self.i_limit - x[2]) else "cc"

    def next_break(self, t):
        return self.w.next_break(t)

    def events(self, x, t, left=False):
        """An ideal supply at its current limit (< 0) reaches its voltage (≥ 0): its current jumps there from the limit
        to what the circuit asks (the charge at its node is full), so a transient locates the moment and re-initialises
        [error in earlier] (review circuit-newton, U-1, U-2: it stalled there again and again, or stepped over the whole
        charging at constant current). Behind an output resistance the current is continuous."""
        if self.i_limit is None or self.r_out > 0.0:
            return ()
        return (self.r_scale * (self.i_limit - x[2]) - (self.w.value(t, left) - (x[0] - x[1])),)

    def fire(self, k, t) -> dict:
        return {"kind": "cv", "record": False}

    def waveforms(self):
        return ((self.w, "v"),)

    def generated(self, x, t, left=False):
        return (x[0] - x[1] + self.r_out * x[2]) * x[2]

    def dissipated(self, x, t, left=False):
        return self.r_out * x[2] ** 2

    def links(self):
        ideal = [] if self.r_out > 0 else [(0, 1)]
        return {"dc": [(0, 1)], "short": ideal, "vsrc": ideal, "cap": [], "any": [(0, 1)]}


class ISource(Element):
    """A current I(t) driven from a through the source to b (SPICE's convention): it leaves node a and enters node
    b. ``ac``: the AC phasor amplitude."""

    def __init__(self, name, a, b, waveform, *, ac: complex = 0.0):
        super().__init__(name, a, b)
        self.w = as_waveform(waveform)
        self.ac = complex(ac)

    def matrices(self):
        return np.zeros((2, 2)), np.zeros((2, 2))

    def source(self, t, left=False):
        i = self.w.value(t, left)
        return np.array([i, -i])

    def ac_source(self):
        return np.array([self.ac, -self.ac])

    def next_break(self, t):
        return self.w.next_break(t)

    def waveforms(self):
        return ((self.w, "i"),)

    def generated(self, x, t, left=False):
        return (x[1] - x[0]) * self.w.value(t, left)

    def links(self):
        return {"dc": [], "short": [], "vsrc": [], "cap": [], "any": []}


class Switch(Element):
    """A switch of resistance r_on (closed) or r_off (open; ``math.inf``: an ideal open circuit), changed at the times
    of ``schedule`` [(t, closed), ...] or while ``control`` (a waveform) is above ``threshold``; ``closed`` before the
    first change. Instantaneous (no contact bounce, no arc)."""

    piecewise = True

    def __init__(self, name, a, b, *, r_on: float, r_off: float, schedule=None, control=None,
                 threshold: float = 0.5, closed: bool = False):
        super().__init__(name, a, b)
        self.r_on = _positive(self.name, "r_on", r_on)
        self.r_off = _positive(self.name, "r_off", r_off, inf=True)
        self.schedule = sorted((float(t), bool(s)) for t, s in (schedule or ()))
        self.control = None if control is None else as_waveform(control)
        self.threshold = float(threshold)
        self.closed0 = bool(closed)
        self.closed = self.closed0

    def state_at(self, t, left=False) -> bool:
        if self.control is not None:
            return self.control.value(t, left) > self.threshold
        s = self.closed0
        for tk, sk in self.schedule:
            if tk < t or (tk == t and not left):
                s = sk
        return s

    def set(self, closed: bool):
        """Change the switch now (a world's action between chunks: ``Transient.act``)."""
        self.closed0, self.schedule, self.control = bool(closed), [], None
        self.closed = self.closed0

    def update(self, t, left=False):
        new = self.state_at(t, left)
        changed = new != self.closed
        self.closed = new
        return changed

    def _g(self):
        return 1.0 / self.r_on if self.closed else (0.0 if math.isinf(self.r_off) else 1.0 / self.r_off)

    def matrices(self):
        g = self._g()
        return np.zeros((2, 2)), np.array([[g, -g], [-g, g]])

    def next_break(self, t):
        if self.control is not None:
            return self.control.next_break(t)
        for tk, _ in self.schedule:
            if tk > t:
                return tk
        return math.inf

    def dissipated(self, x, t, left=False):
        return self._g() * (x[0] - x[1]) ** 2

    def links(self):
        p = [(0, 1)] if self._g() > 0 else []
        return {"dc": p, "short": [], "vsrc": [], "cap": [], "any": p}


class Fuse(Element):
    """A fuse: resistance r until its melting integral ∫i² dt (state "<name>.s", A²s) reaches ``i2t``, then r_open
    (an event "blown"; the arc after melting not modelled). At a DC operating point (no time) the integral is held at
    its value ``s0`` (0 for a new fuse)."""

    linear = False

    def __init__(self, name, a, b, *, r: float, i2t: float, r_open: float):
        super().__init__(name, a, b)
        self.r = _positive(self.name, "r", r)
        self.i2t = _positive(self.name, "I²t", i2t)
        self.r_open = _positive(self.name, "r_open", r_open)
        self.blown = False
        self.s0 = 0.0
        self.internal = (("s", "x", 1e-12 * self.i2t),)

    def _g(self):
        return 1.0 / (self.r_open if self.blown else self.r)

    def evaluate(self, x, t, ctx):
        g = self._g()
        v = x[0] - x[1]
        i = g * v
        f = np.array([i, -i, 0.0 if self.blown else -i * i])
        Jf = np.zeros((3, 3))
        Jf[0, :2], Jf[1, :2] = [g, -g], [-g, g]
        if ctx.mode == "dc":
            f[2] = x[2] - self.s0
            Jf[2, 2] = 1.0
        elif not self.blown:
            Jf[2, :2] = [-2.0 * g * i, 2.0 * g * i]
        Jq = np.zeros((3, 3))
        Jq[2, 2] = 1.0
        return np.array([0.0, 0.0, x[2]]), f, Jq, Jf

    def events(self, x, t):
        return () if self.blown else (x[2] - self.i2t,)

    def fire(self, k, t):
        self.blown = True
        return {"kind": "blown"}

    def dissipated(self, x, t, left=False):
        return self._g() * (x[0] - x[1]) ** 2
