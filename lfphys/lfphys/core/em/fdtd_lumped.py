# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Thin wires of a given radius and lumped circuit elements in the FDTD solver (``lfphys.core.em.fdtd``, 3-D).

**Thin wires** (``ThinWire``): a perfectly conducting (or resistive) wire of radius a smaller than half a cell, along
the grid's edges (a polyline of grid nodes, each segment along one axis). A wire made of one-cell PEC edges alone has
the radius the grid gives it: the transverse problem of a long wire is the square lattice's Laplacian, whose Green's
function far from the source is -(1/2 pi)(ln r + gamma + (3/2) ln 2) + const (Cserti, Am. J. Phys. 68, 896 (2000),
arXiv:cond-mat/9909120, eqs. (33) and (B9)), i.e. that of a circular wire of radius

    r_lat = exp(-gamma) / (2 sqrt 2) dx = 0.198506 dx        (``LATTICE_RADIUS``)

(the design of EX3 measured 0.199 dx from a two-wire line's Z0 [useful]). A radius a is given to the wire by the
modified assigned material parameters (MAMPs) of Railton, Paul & Dumanli (IEEE Trans. EMC 48, 654 (2006), eqs. (5),
(11)-(12)): the permittivity of the four radial E nodes next to every node of the wire is multiplied by m and the
permeability of the four circulating H nodes around every edge of the wire is divided by m, so that the product
eps mu, and with it the speed along the wire, is unchanged. The paper derives m = (pi/2) / ln(dx/a) from the wire's
asymptotic field inside the cell (m = 1 at a = dx exp(-pi/2) = 0.2079 dx, the paper's «0.203 dx» for the unmodified
wire). Here m is fixed by the lattice instead: changing the conductance of the four links from the wire's node by the
factor m leaves the rest of the lattice seeing the same four symmetric injections, so the wire's potential (its
charge, for the electric links; its flux, for the magnetic ones) changes by (Q/4)(1/m - 1) exactly; equating that to
the continuum's (Q / 2 pi) ln(r_lat / a) gives

    1/m = 1 + (2/pi) ln(r_lat / a),   i.e.  m = (pi/2) / ln(0.954908 dx / a)

(``constant="lattice"``, the default: the wire's capacitance and inductance per length are those of radius a, up to
O((dx/D)^2) for a neighbour at distance D); ``constant="railton"`` uses the paper's dx. Both differ by 4.7 % in the
equivalent radius (0.7 % in a 828 ohm line's Z0). For a < r_lat (m < 1) the permeability of the four axial H nodes at
every node of the wire and of the circulating H nodes half a cell beyond its free ends is also divided by m, and for
a > r_lat (m > 1) the permittivity of the four nearest axial E edges is multiplied by m (Taniguchi, Baba, Nagaoka &
Ametani, IPST 2009, §III.B: otherwise the radial speed next to the wire exceeds c; ``stabilise=True``, the default);
the TEM mode of a line has no axial fields, so neither changes it. Where the node is conducting or dispersive the whole
of eps(omega) and sigma is scaled (the paper's eq. (5): only the coefficient of curl H changes). The model of
Umashankar, Taflove & Beker (IEEE TAP 35, 1248 (1987)) rescales only the axial-E term of the circulating H nodes; a
TEM line has no axial E off the wire, so it leaves a line's Z0 at the grid's radius (derived here; the paper itself was
not obtained). A wire's own resistance per length (``resistance``: a DC value, e.g. copper's 1/(sigma pi a^2)) makes
its edges conductors of that resistance instead of PEC; the skin effect is not modelled.

**Lumped elements** on a grid edge (Piket-May, Taflove & Baron, IEEE MTT 42, 1514 (1994), as their scheme is
generally restated: the element's current enters Ampere's law of the edge, its voltage taken at t_{n+1/2} as the mean of
E^n and E^{n+1}): with the element's voltage v = phi(+) - phi(-) = -E dx (the + end at the larger coordinate along the
edge) and its current i (passive convention: into its + end, through it, out of its - end),

    eps (E^{n+1} - E^n) / dt + sigma E^{n+1/2} = curl H^{n+1/2} + i(v^{n+1/2}, t_{n+1/2}) / dx^2,

so E^{n+1} = E* + (dt / (den dx^2)) i, E* the edge's ordinary update. ``Resistor`` (i = v / R; the same coefficients as
a conducting cell of sigma = 1/(R dx)), ``VoltageSource`` (an EMF V(t) behind an internal resistance R: i = (v - V)/R;
R = 0 sets E^{n+1} = -V(t_{n+1}) / dx, a hard source), ``NonlinearElement`` (any i(v, t) with its conductance di/dv,
solved by Newton's method per step; a caller's state, e.g. a filament's temperature, updated after every step by its
``after_step``). Every element records v, i and the power p = v i it absorbs at t_{n+1/2}. Units: the solver's (eps0 =
mu0 = c = 1, so a resistance is in units of eta0 = 376.73 ohm, a current in units of H times length); ``Units`` of
``fdtd`` converts.

**Measured** (``tests/test_fdtd_lumped.py``, 2026-11-29): a two-wire line 10 cells apart has Z0 = (eta0/pi)
acosh(D/2a) to -0.006...-0.027 % for a = 0.01...0.3 dx and -0.019 % for the one-cell wire, -0.0017 % at 20 cells per D
(a = 0.02 dx; Railton's constant: +0.66 % at a = 0.01 dx) [review EX3-lines E5: the -0.04...-0.05 % stated before were
stale, the code is better]; its
TEM wave keeps the grid's axial speed (the residual in an open line, +3e-3 in k at 10 cells per D, is the radiating
current the source launches: the one-cell wire shows +5e-3); a centre-fed dipole (a = 0.004 L) has its resistance at
resonance within 1 % of Hallen's equation with the exact kernel, while its resonance lies 4.2 % (25 cells per length)
and 1.6 % (51 cells) low: a free end acts about half a cell beyond its last node (the end node's dual cell holds the
end's charge), first order in dx — shorten a wire by that where its length matters.

**Stability.** With m < 1 the radial E nodes have eps < 1, so the solver's node-map bounds do not apply to them; every
wire's neighbourhood (its bounding box and three cells) is checked by the Lanczos method on the update's operator
eps^-1/2 C^T mu^-1 C eps^-1/2 (its largest eigenvalue times dt^2 must stay below 4): a measured check of the actual
coefficients, not a proof (the absorbing layers are left out of it; they are stable by construction).
"""

from __future__ import annotations

import math

import numpy as np

from ...codes import coded
from ...i18n import T

ABOUT = {
    "layer": "core", "kind": "numerical solution",
    "title": T("FDTD: thin wires of a given radius and lumped circuit elements"),
    "statement": T("Wires thinner than a cell along the grid's edges, with the radius given by modified permittivities "
                   "of the radial E nodes and permeabilities of the circulating H nodes (the speed along the wire "
                   "unchanged), perfectly conducting or with a resistance per length; lumped resistors, voltage "
                   "sources with an internal resistance and nonlinear elements on single edges, their current entering "
                   "Ampère's law semi-implicitly; their voltage, current and power recorded every step."),
    "validity": T("a wire's radius between 10⁻⁴ and 0.5 of the cell; the wire's field near it the logarithmic field "
                  "of a long straight wire (bends, ends and junctions first order in the cell), the current on its "
                  "surface (no internal inductance, no skin effect: a resistance per length is a DC value); the "
                  "equivalent radius of an unmodified one-cell wire from the square lattice's Green's function, "
                  "0.198506 dx (Railton et al.'s local estimate 0.2079 dx is offered as an option); a lumped element "
                  "is a point in the grid (its own length and inductance are not modelled); the stability of a wire's "
                  "neighbourhood checked by the Lanczos method on the actual coefficients, the absorbing layers left "
                  "out of that check"),
    "basis": [T("Railton, Paul & Dumanli, IEEE Trans. Electromagn. Compat. 48, 654 (2006), eqs. (5), (11)–(12) — the "
                "modified material parameters of a thin wire"),
              T("Taniguchi, Baba, Nagaoka & Ametani, IPST 2009, paper 09IPST003, §III.B — the axial nodes that keep "
                "the scheme stable for very thin and thick wires"),
              T("Cserti, Am. J. Phys. 68, 896 (2000), arXiv:cond-mat/9909120, eqs. (33), (B9) — the square lattice's "
                "Green's function, which fixes the equivalent radius of a one-cell wire"),
              T("Piket-May, Taflove & Baron, IEEE Trans. Microw. Theory Tech. 42, 1514 (1994) — lumped elements in "
                "FDTD (the paper was not obtained; the semi-implicit update as derived here from Ampère's law)")],
    "conflicts": [],
}

EULER_GAMMA = 0.57721566490153286
#: the radius of a one-cell PEC wire in units of the cell: exp(-gamma) / (2 sqrt 2) (Cserti 2000, eq. (B9))
LATTICE_RADIUS = math.exp(-EULER_GAMMA) / (2.0 * math.sqrt(2.0))
#: Railton et al.'s (2006) radius of the unmodified wire: exp(-pi/2)
RAILTON_RADIUS = math.exp(-math.pi / 2.0)
AXES = "xyz"
MIN_RADIUS = 1e-4       # in cells
MAX_RADIUS = 0.5        # in cells
NEWTON_TOL = 1e-13
NEWTON_MAX = 60


def lattice_wire_radius(dx: float) -> float:
    """The radius of a wire made of one-cell PEC edges on a grid of cell ``dx``: 0.198506 dx."""
    return LATTICE_RADIUS * float(dx)


def wire_factor(radius: float, dx: float, constant: str = "lattice") -> float:
    """m of a wire of ``radius`` on a grid of cell ``dx``: (pi/2) / (pi/2 + ln(r0 / a)), r0 = 0.198506 dx
    ("lattice") or exp(-pi/2) dx ("railton")."""
    if constant not in ("lattice", "railton"):
        raise ValueError(T("the wire's constant: lattice or railton"))
    r0 = (LATTICE_RADIUS if constant == "lattice" else RAILTON_RADIUS) * dx
    return (math.pi / 2.0) / (math.pi / 2.0 + math.log(r0 / radius))


def _profile(p):
    from .fdtd_sources import _as_profile
    return _as_profile(p)


class ThinWire:
    """A wire through the grid's nodes ``points`` (a polyline; consecutive points differ along one axis; each point is
    taken at the nearest node). ``radius``: the wire's radius (None: the grid's own one-cell wire, 0.198506 dx);
    ``resistance``: the wire's resistance per length (solver units, None: perfectly conducting); ``constant``:
    "lattice" or "railton" (module docstring); ``stabilise``: Taniguchi et al.'s axial nodes."""

    def __init__(self, points, radius: float | None = None, resistance: float | None = None,
                 constant: str = "lattice", stabilise: bool = True, label: str = ""):
        pts = [tuple(float(v) for v in p) for p in points]
        if len(pts) < 2 or any(len(p) != 3 for p in pts):
            raise ValueError(T("a wire: at least two points of three coordinates"))
        self.points = pts
        self.radius = None if radius is None else float(radius)
        if self.radius is not None and not self.radius > 0:
            raise ValueError(T("the wire's radius must be positive"))
        self.resistance = None if resistance is None else float(resistance)
        if self.resistance is not None and not self.resistance > 0:
            raise ValueError(T("the wire's resistance per length must be positive"))
        if constant not in ("lattice", "railton"):
            raise ValueError(T("the wire's constant: lattice or railton"))
        self.constant = constant
        self.stabilise = bool(stabilise)
        self.label = str(label)

    def params(self) -> dict:
        return {"type": "thin_wire", "points": [list(p) for p in self.points], "radius": self.radius,
                "resistance": self.resistance, "constant": self.constant, "stabilise": self.stabilise,
                "label": self.label}

    @classmethod
    def from_params(cls, d):
        return cls(d["points"], d["radius"], d["resistance"], d["constant"], d["stabilise"], d.get("label", ""))


class _Element:
    kind = ""

    def __init__(self, position, axis: str, label: str = ""):
        if axis not in AXES:
            raise ValueError(T("a lumped element's axis: x, y or z"))
        self.position = tuple(float(v) for v in position)
        if len(self.position) != 3:
            raise ValueError(T("a lumped element: a point of three coordinates"))
        self.axis = axis
        self.label = str(label)

    def _base(self):
        return {"type": self.kind, "position": list(self.position), "axis": self.axis, "label": self.label}


class Resistor(_Element):
    """A resistor R (solver units, eta0 = 1) on the grid edge along ``axis`` nearest to ``position``."""
    kind = "resistor"

    def __init__(self, position, axis: str, R: float, label: str = ""):
        super().__init__(position, axis, label)
        self.R = float(R)
        if not self.R > 0:
            raise ValueError(T("a resistance must be positive"))

    def params(self):
        return {**self._base(), "R": self.R}


class VoltageSource(_Element):
    """An EMF V(t) = amplitude profile(t) behind an internal resistance R >= 0 on an edge: the open-circuit voltage
    phi(+) - phi(-) is V (the + end at the larger coordinate along ``axis``). R = 0: an ideal source (E set)."""
    kind = "voltage_source"

    def __init__(self, position, axis: str, profile, amplitude: float = 1.0, R: float = 0.0, label: str = ""):
        super().__init__(position, axis, label)
        self.profile = _profile(profile)
        self.amplitude = float(amplitude)
        self.R = float(R)
        if not self.R >= 0:
            raise ValueError(T("a source's internal resistance must not be negative"))

    def emf(self, t):
        return self.amplitude * float(self.profile(t))

    def params(self):
        return {**self._base(), "profile": self.profile.params(), "amplitude": self.amplitude, "R": self.R}


class NonlinearElement(_Element):
    """An element with the current i = current(v, t) (passive convention, solver units) and its conductance
    di/dv = conductance(v, t) (None: a central difference); ``after_step(t, v, i)`` is called after every step (with
    t = t_{n+1/2}), for a caller's state (a filament's temperature). Not kept in a saved state."""
    kind = "nonlinear"

    def __init__(self, position, axis: str, current, conductance=None, after_step=None, label: str = ""):
        super().__init__(position, axis, label)
        if not callable(current):
            raise ValueError(T("a nonlinear element needs its current as a function i(v, t)"))
        self.current = current
        self.conductance = conductance
        self.after_step = after_step

    def params(self):
        raise ValueError(T("a nonlinear element (functions) is not saved in the state"))


def element_from_params(d):
    from .fdtd_sources import profile_from_params
    k = d["type"]
    if k == "resistor":
        return Resistor(d["position"], d["axis"], d["R"], d.get("label", ""))
    if k == "voltage_source":
        return VoltageSource(d["position"], d["axis"], profile_from_params(d["profile"]), d["amplitude"], d["R"],
                             d.get("label", ""))
    raise ValueError(T("unknown lumped element {kind}", kind=k))


# --- geometry on the grid ---------------------------------------------------------------------------------------------
def node_of(sim, p):
    """The grid node (integer indices of the E lattice's corners) nearest to point p."""
    idx = []
    for u in range(3):
        i = int(math.floor(sim.index_of(p[u], u) + 0.5))
        if not (0 <= i < sim.shape[u]):
            raise coded(ValueError(T("the point is outside the grid along axis {axis}", axis=AXES[u])),
                        "fdtd.outside_grid")
        idx.append(i)
    return tuple(idx)


def edge_of(sim, p, axis: str):
    """The (component, index) of the E edge along ``axis`` nearest to point p."""
    a = AXES.index(axis)
    idx = []
    for u in range(3):
        off = 0.5 if u == a else 0.0
        i = int(math.floor(sim.index_of(p[u], u, off) + 0.5))
        if not (0 <= i < sim.shape[u]):
            raise coded(ValueError(T("the point is outside the grid along axis {axis}", axis=AXES[u])),
                        "fdtd.outside_grid")
        idx.append(i)
    return "e" + axis, tuple(idx)


def _segments(sim, wire: ThinWire):
    nodes = [node_of(sim, p) for p in wire.points]
    segs = []
    for n0, n1 in zip(nodes[:-1], nodes[1:]):
        diff = [u for u in range(3) if n0[u] != n1[u]]
        if len(diff) != 1:
            raise ValueError(T("a wire runs along the grid's axes: consecutive points must differ along one axis "
                               "(after rounding to the nearest nodes)"))
        segs.append((diff[0], n0, n1))
    return segs


def wire_geometry(sim, wire: ThinWire):
    """{"edges": [(comp, idx)], "radial": [...], "circ": [...], "axial_h": [...], "axial_e": [...], "m": m} of a
    wire's nodes on the grid (indices as tuples)."""
    if sim.dim != 3:
        raise ValueError(T("thin wires and lumped elements need a 3-D world"))
    segs = _segments(sim, wire)
    m = 1.0
    if wire.radius is not None:
        a_c = wire.radius / sim.dx
        if not (MIN_RADIUS <= a_c <= MAX_RADIUS):
            raise coded(ValueError(T("a thin wire's radius must lie between {lo} and {hi} of the cell (here {a:.4g}); "
                                     "a thicker wire is a body, a thinner one needs a finer grid", lo=MIN_RADIUS,
                                     hi=MAX_RADIUS, a=float(a_c))), "fdtd.wire_radius")
        m = wire_factor(wire.radius, sim.dx, wire.constant)
    edges, radial, circ, axial_h, axial_e = [], [], [], [], []
    ends = []
    for (a, n0, n1) in segs:
        p, q = (a + 1) % 3, (a + 2) % 3
        lo, hi = min(n0[a], n1[a]), max(n0[a], n1[a])
        for i in range(lo, hi + 1):
            N = list(n0)
            N[a] = i
            for t in (p, q):
                for d in (-1, 0):
                    r = list(N)
                    r[t] += d
                    radial.append(("e" + AXES[t], tuple(r)))
            for dp in (-1, 0):
                for dq in (-1, 0):
                    h = list(N)
                    h[p] += dp
                    h[q] += dq
                    axial_h.append(("h" + AXES[a], tuple(h)))
        for i in range(lo, hi):
            e = list(n0)
            e[a] = i
            edges.append(("e" + AXES[a], tuple(e)))
            circ.extend(_circ_of(a, tuple(e)))
            for t in (p, q):
                for d in (-1, 1):
                    x = list(e)
                    x[t] += d
                    axial_e.append(("e" + AXES[a], tuple(x)))
        ends.append((a, (lo, hi), n0))
    # the free ends: a segment's end not continued along the same axis by the next or previous segment
    beyond = []
    for k, (a, (lo, hi), n0) in enumerate(ends):
        for side, i_end in ((-1, lo), (+1, hi)):
            cont = False
            for k2, (a2, (lo2, hi2), n02) in enumerate(ends):
                if k2 != k and a2 == a and all(n02[u] == n0[u] for u in range(3) if u != a) and (
                        (side < 0 and hi2 == lo) or (side > 0 and lo2 == hi)):
                    cont = True
            if cont:
                continue
            e = list(n0)
            e[a] = i_end if side > 0 else i_end - 1
            beyond.extend(_circ_of(a, tuple(e)))
    return {"edges": edges, "radial": radial, "circ": circ, "axial_h": axial_h, "axial_e": axial_e,
            "beyond": beyond, "m": m}


def _circ_of(a: int, e):
    """The four H nodes circulating around the E edge along axis a at index e."""
    p, q = (a + 1) % 3, (a + 2) % 3
    out = []
    for d in (-1, 0):
        h = list(e)
        h[p] += d
        out.append(("h" + AXES[q], tuple(h)))
        h = list(e)
        h[q] += d
        out.append(("h" + AXES[p], tuple(h)))
    return out


def loop_of(a: int, e):
    """[(H component, index, sign)] of Ampère's loop around the E edge along axis a at index e:
    I = dx sum sign H (positive along +a)."""
    p, q = (a + 1) % 3, (a + 2) % 3
    out = []
    for d, s in ((0, 1.0), (-1, -1.0)):
        h = list(e)
        h[p] += d
        out.append(("h" + AXES[q], tuple(h), s))
        h = list(e)
        h[q] += d
        out.append(("h" + AXES[p], tuple(h), -s))
    return out


def build_wires(sim):
    """Per component, the multiplying factor of eps (E) or of 1/mu (H) at the nodes of every wire, the wire edges
    (PEC or resistive), and the windows for the stability check. Refuses nodes claimed by two wires of different m."""
    shape = sim.shape
    fac = {}
    owner = {}
    pec, resist = {}, {}
    windows = []
    lumped_edges = set()
    for rec in sim._lumped.values():
        lumped_edges.add((rec["comp"], rec["idx"]))

    def put(comp, idx, val, wid):
        if not all(0 <= idx[u] < shape[u] for u in range(3)):
            return
        key = (comp, idx)
        if key in owner and owner[key][1] != val:
            raise coded(ValueError(T("two wires of different radii meet at a node or come closer than two cells: "
                                     "give them one radius or move them apart")), "fdtd.wire_overlap")
        owner[key] = (wid, val)
        a = fac.setdefault(comp, np.ones(shape))
        a[idx] = val

    for wid in sorted(sim._wires):
        w = sim._wires[wid]["wire"]
        g = wire_geometry(sim, w)
        m = g["m"]
        for comp, idx in g["edges"]:
            if not all(0 <= idx[u] < shape[u] for u in range(3)):
                raise coded(ValueError(T("the wire leaves the grid")), "fdtd.outside_grid")
            if (comp, idx) in lumped_edges:
                continue
            if w.resistance is None:
                pec.setdefault(comp, []).append(idx)
            else:
                resist.setdefault(comp, []).append((idx, w.resistance))
        if m != 1.0:
            for comp, idx in g["radial"]:
                put(comp, idx, m, wid)
            for comp, idx in g["circ"]:
                put(comp, idx, m, wid)
            if w.stabilise and m < 1.0:
                for comp, idx in g["axial_h"] + g["beyond"]:
                    put(comp, idx, m, wid)
            if w.stabilise and m > 1.0:
                for comp, idx in g["axial_e"]:
                    put(comp, idx, m, wid)
            nodes = [node_of(sim, p) for p in w.points]
            lo = [max(0, min(n[u] for n in nodes) - 4) for u in range(3)]
            hi = [min(shape[u], max(n[u] for n in nodes) + 5) for u in range(3)]
            windows.append((tuple(lo), tuple(hi)))
    # wire edges are conductors, whatever a factor says
    for comp, lst in list(pec.items()) + [(c, [i for i, _ in v]) for c, v in resist.items()]:
        if comp in fac:
            for idx in lst:
                fac[comp][idx] = 1.0
    return {"fac": fac, "pec": pec, "resist": resist, "windows": windows}


# --- stability of a wire's neighbourhood --------------------------------------------------------------------------------
def _curl_window(sim, F, kind_e: bool):
    """The engine's curl (backward differences for E, forward for H; the solver's signs) on window arrays, with
    zero beyond the window (the arrays carry a zero frame)."""
    out = {}
    for c in sim.comps:
        if (c[0] == "e") != kind_e:
            continue
        acc = np.zeros_like(next(iter(F.values())))
        for (v, s, sign) in sim._terms[c]:
            S = F[s]
            d = (S - np.roll(S, 1, axis=v)) if kind_e else (np.roll(S, -1, axis=v) - S)
            acc += sign * d
        out[c] = acc * sim.rd
    return out


def window_radius(sim, cb, db, lo, hi, iterations: int = 90, seed: int = 1) -> float:
    """The largest eigenvalue of the step's operator cb C_b db C_f on the E nodes of the window [lo, hi) (a zero
    frame around it), by Lanczos: the scheme is stable there while it stays below 4 (cb = dt/eps, db = dt/mu)."""
    sl = tuple(slice(l, h) for l, h in zip(lo, hi))
    shp = tuple(h - l + 2 for l, h in zip(lo, hi))
    inner = tuple(slice(1, -1) for _ in range(3))
    sq, dbw, mask = {}, {}, {}
    for c in sim.comps:
        if c[0] == "e":
            a = np.zeros(shp)
            cbv = cb[c]
            a[inner] = cbv[sl] if isinstance(cbv, np.ndarray) else cbv
            mask[c] = a > 0
            sq[c] = np.sqrt(a)
        else:
            a = np.full(shp, sim.dt)
            dbv = db[c]
            a[inner] = dbv[sl] if isinstance(dbv, np.ndarray) else dbv
            dbw[c] = a

    def op(x):
        E = {c: sq[c] * x[c] for c in x}
        H = _curl_window(sim, E, False)
        H = {c: dbw[c] * H[c] for c in H}
        Y = _curl_window(sim, H, True)
        return {c: sq[c] * Y[c] * mask[c] for c in Y}  # E'' = -cb C_E db C_H E: K = cb C_E db C_H is >= 0

    def dot(a, b):
        return sum(float(np.vdot(a[c], b[c]).real) for c in a)

    rng = np.random.default_rng(seed)
    x = {c: rng.standard_normal(shp) * mask[c] for c in mask}
    nrm = math.sqrt(dot(x, x))
    if nrm == 0:
        return 0.0
    x = {c: x[c] / nrm for c in x}
    prev = None
    beta = 0.0
    alphas, betas = [], []
    for _ in range(iterations):
        w = op(x)
        alpha = dot(w, x)
        w = {c: w[c] - alpha * x[c] - (beta * prev[c] if prev is not None else 0.0) for c in w}
        alphas.append(alpha)
        beta = math.sqrt(max(dot(w, w), 0.0))
        if beta < 1e-14:
            break
        betas.append(beta)
        prev, x = x, {c: w[c] / beta for c in w}
    n = len(alphas)
    Tm = np.diag(alphas) + np.diag(betas[:n - 1], 1) + np.diag(betas[:n - 1], -1)
    return float(np.linalg.eigvalsh(Tm).max())


# --- lumped elements during a step --------------------------------------------------------------------------------------
def lumped_record(sim, el) -> dict:
    """The solver's record of an element on its edge."""
    comp, idx = edge_of(sim, el.position, el.axis)
    return {"el": el, "comp": comp, "idx": idx, "flat": int(np.ravel_multi_index(idx, sim.shape)),
            "t": [], "v": [], "i": []}


def lumped_step(sim, e_old: dict, t_half: float, t_new: float):
    """After the ordinary E update (E* on the elements' edges), impose every element: E^{n+1} and its v, i."""
    dx = sim.dx
    for lid in sorted(sim._lumped):
        rec = sim._lumped[lid]
        el = rec["el"]
        Fr = sim.F[rec["comp"]].reshape(-1)
        k = rec["flat"]
        e0 = e_old[lid]
        es = float(Fr[k])
        cbv = sim.coef[rec["comp"]]["cb"]
        cb = float(cbv.reshape(-1)[k]) if not isinstance(cbv, float) else cbv
        if isinstance(el, VoltageSource) and el.R == 0.0:
            e1 = -el.emf(t_new) / dx
            i = (e1 - es) * dx * dx / cb
        elif isinstance(el, (Resistor, VoltageSource)):
            kk = cb / (2.0 * el.R * dx)
            vs = el.emf(t_half) if isinstance(el, VoltageSource) else 0.0
            e1 = (es - kk * e0 - 2.0 * kk * vs / dx) / (1.0 + kk)
            i = (e1 - es) * dx * dx / cb
        else:
            c2 = cb / (dx * dx)
            e1 = es
            for _ in range(NEWTON_MAX):
                v = -dx * (e1 + e0) / 2.0
                cur = float(el.current(v, t_half))
                if el.conductance is not None:
                    gv = float(el.conductance(v, t_half))
                else:
                    h = 1e-7 * max(abs(v), 1e-12)
                    gv = (float(el.current(v + h, t_half)) - float(el.current(v - h, t_half))) / (2 * h)
                f = e1 - es - c2 * cur
                fp = 1.0 + c2 * gv * dx / 2.0
                de = f / fp
                e1 -= de
                if abs(de) <= NEWTON_TOL * max(abs(e1), abs(es), 1e-300):
                    break
            else:
                raise coded(RuntimeError(T("the nonlinear element's equation did not converge at t = {t:.6g}",
                                           t=float(t_half))), "fdtd.lumped_newton")
            i = (e1 - es) * dx * dx / cb
        Fr[k] = e1
        v = -dx * (e1 + e0) / 2.0
        rec["t"].append(t_half)
        rec["v"].append(v)
        rec["i"].append(i)
        if isinstance(el, NonlinearElement) and el.after_step is not None:
            el.after_step(t_half, v, i)
