# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""A moving or turning magnet and its coil as one element of a lumped circuit (AB4 design
``lfphys/sources/explore_AB4_2026-12-19_design.md`` §1.2 (c), §4.1; step E-IND).

``MagnetCoil`` is a two-terminal element of ``theories.approx.circuits`` whose own unknowns are the coil's current i
and, for a free body, the body's coordinate s (m, or rad for a turning magnet) and its rate v. With the linkage table
Ψ(s) of ``core.em.induction`` (``axial_table`` or ``rotation_table``), the coil's inductance L and resistance R
(the printed or computed values of the winding without the magnet: a permanent magnet of µ_rec ≈ 1 does not change
them, an idealisation stated in ``core.em.induction``):

    d/dt [L i + Ψ(s)] + R i − (v_a − v_b) = 0          (the coil: i from a through the turns' positive sense to b)
    ds/dt − v = 0,   d/dt [m v] − (i Ψ'(s) − K(s) v + m g + F_ext(t, s, v)) = 0     (the body)

so the motional EMF −Ψ'(s)·v and the force i·Ψ'(s) (a torque for θ) use the same derivative of the same table and the
element conserves energy: its absorbed power v_ab·i equals R i² + K v² + d/dt(½Li² + ½mv² − m g s) − F_ext v (the
circuit's ledger: ``stored``, ``dissipated``, ``generated``). With ``motion`` = (s(t), v(t)) the body's motion is
prescribed (a hand or a motor) and the only unknown is i, the EMF entering the coil's row as a source
(L di/dt + R i + Ψ'(s(t)) v(t) − (v_a − v_b) = 0, so that the charges depend on the unknowns only); the work the driver
does on the magnet against the coil's force, −i Ψ' v, is the element's «generated» power, and ``drive_force`` the force
(torque) it must give (the magnet's inertia apart).

At a DC operating point (``mode == "dc"``) the body is held at its start (s0, v0) and the coil carries the EMF of that
motion (−Ψ'(s0) v0), as a steady state of the same motion. Outside the table's range Ψ is held at its end value
(Ψ' = 0: the magnet far away, as the table should reach) and an event «left the table» fires when s crosses an end.
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.i18n import T
from lfphys.theories.approx.circuits_elements import Element, _bad, _positive

__all__ = ["MagnetCoil"]

ABOUT = {
    "layer": "theories", "kind": "approximation",
    "title": T("A moving magnet and its coil as an element of a lumped circuit"),
    "statement": T("The coil's flux linkage Ψ(s) from a linkage table of core.em.induction, its inductance and "
                   "resistance, and a body (a mass on a line or a magnet turning about an axis) solved together "
                   "with any lumped circuit: the motional EMF −Ψ'(s)v drives the circuit, the force iΨ'(s) acts on "
                   "the body with gravity, a wall's eddy drag and an external force; or the motion prescribed and "
                   "the driving force computed; the energy ledger of the circuit includes the body's kinetic and "
                   "potential energy."),
    "validity": T("as the circuit's lumped approximation and core.em.induction's quasi-static magnet (rigid uniform "
                  "magnetisation, the coil's L unchanged by the magnet); the table's interpolation and quadrature "
                  "errors as the table measures them; outside the table's range the flux is held at its end value"),
    "basis": [T("core.em.induction (the flux linkage, the force from the coenergy); theories.approx.circuits "
                "(modified nodal analysis, TR-BDF2)")],
    "conflicts": [T("lfphys.core.em.fdtd: a real coil has a capacitance between its turns and radiates; the lumped "
                    "element has neither"),
                  T("lfphys.core.em.induction.move: the same physics for a resistive loop by DOP853 (the second "
                    "method); here the circuit's integration with its own error control")],
}


def _num(f, x, h):
    return (f(x + h) - f(x - h)) / (2 * h)


class MagnetCoil(Element):
    """The coil of ``table`` (``core.em.induction.LinkageTable``) between ``a`` and ``b`` with inductance ``L`` (H)
    and resistance ``R`` (Ω), and its magnet: free (``mass`` kg or kg m², start ``s0``, ``v0``, acceleration ``g`` along
    +s, wall drag ``drag`` (N s/m, a number or K(s)), ``force(t, s, v)``) or prescribed (``motion(t) -> (s, v)`` and its
    corners ``breaks``). Unknowns "<name>.i" and, if free, "<name>.s", "<name>.v"."""

    linear = False

    def __init__(self, name, a, b, table, *, L: float, R: float, mass: float | None = None, s0: float = 0.0,
                 v0: float = 0.0, g: float = 0.0, drag=None, force=None, motion=None, breaks=(), s_abstol=1e-9,
                 v_abstol=1e-9):
        super().__init__(name, a, b)
        self.table = table
        self.L = _positive(self.name, "L", L)
        self.R = _positive(self.name, "R", R, zero=True)
        self.motion = motion
        self.breaks = sorted(float(t) for t in breaks)
        self.g = float(g)
        self._drag_const = not callable(drag)
        self.drag = (lambda s: 0.0) if drag is None else (drag if callable(drag) else (lambda s, k=float(drag): k))
        self.force = force
        self.s0, self.v0 = float(s0), float(v0)
        self.lo, self.hi = table.range
        self.ds = (self.hi - self.lo) * 1e-7 if math.isfinite(self.hi - self.lo) else 1e-7
        if motion is None:
            if mass is None:
                raise _bad(self.name, "mass", float("nan"), "> 0 for a free body, or a prescribed motion")
            self.m = _positive(self.name, "mass", mass)
            self.internal = (("i", "i", None), ("s", "x", float(s_abstol)), ("v", "x", float(v_abstol)))
        else:
            self.m = None
            self.internal = (("i", "i", None),)

    # the table, held at its ends
    def _psi(self, s, der=0):
        if s < self.lo:
            return float(self.table(self.lo)) if der == 0 else 0.0
        if s > self.hi:
            return float(self.table(self.hi)) if der == 0 else 0.0
        return float(self.table(s, der))

    def _state(self, x, t):
        if self.motion is None:
            return x[3], x[4]
        s, v = self.motion(t)
        return float(s), float(v)

    def evaluate(self, x, t, ctx):
        va, vb, i = x[0], x[1], x[2]
        dc = ctx.mode == "dc"
        if self.motion is None:
            s, v = (self.s0, self.v0) if dc else (x[3], x[4])
            d1, d2 = self._psi(s, 1), self._psi(s, 2)
            K = self.drag(s)
            Fx = 0.0 if self.force is None else float(self.force(t, s, v))
            q = np.array([0.0, 0.0, self.L * i + self._psi(s), x[3], self.m * x[4]])
            f = np.array([i, -i, -(va - vb) + self.R * i + (d1 * v if dc else 0.0), 0.0, 0.0])
            Jq = np.zeros((5, 5))
            Jf = np.zeros((5, 5))
            Jf[0, 2], Jf[1, 2] = 1.0, -1.0
            Jf[2, 0], Jf[2, 1], Jf[2, 2] = -1.0, 1.0, self.R
            if dc:
                f[3], f[4] = x[3] - self.s0, x[4] - self.v0
                Jf[3, 3] = Jf[4, 4] = 1.0
            else:
                Jq[2, 2], Jq[2, 3] = self.L, d1
                Jq[3, 3], Jq[4, 4] = 1.0, self.m
                f[3] = -v
                f[4] = -(i * d1 - K * v + self.m * self.g + Fx)
                Jf[3, 4] = -1.0
                dK = 0.0 if self._drag_const else _num(self.drag, s, self.ds)
                Fs = Fv = 0.0
                if self.force is not None:
                    Fs = _num(lambda y: float(self.force(t, y, v)), s, self.ds)
                    Fv = _num(lambda y: float(self.force(t, s, y)), v, 1e-7 * max(1.0, abs(v)))
                Jf[4, 2] = -d1
                Jf[4, 3] = -(i * d2 - dK * v + Fs)
                Jf[4, 4] = K - Fv
            return q, f, Jq, Jf
        s, v = self.motion(t)
        d1 = self._psi(s, 1)
        # the prescribed motion's EMF as a source in the coil's row (q = L i: the charges depend on the unknowns only)
        q = np.array([0.0, 0.0, self.L * i])
        f = np.array([i, -i, -(va - vb) + self.R * i + d1 * v])
        Jq = np.zeros((3, 3))
        Jq[2, 2] = self.L
        Jf = np.zeros((3, 3))
        Jf[0, 2], Jf[1, 2] = 1.0, -1.0
        Jf[2, 0], Jf[2, 1], Jf[2, 2] = -1.0, 1.0, self.R
        return q, f, Jq, Jf

    def next_break(self, t):
        for b in self.breaks:
            if b > t:
                return b
        return math.inf

    def events(self, x, t):
        s = self._state(x, t)[0]
        return (s - self.hi, self.lo - s) if math.isfinite(self.hi) else ()

    def fire(self, k, t):
        return {"kind": "left the table", "end": "upper" if k == 0 else "lower", "restart": False}

    # what the run reports
    def emf(self, x, t):
        """The motional EMF −Ψ'(s)·v (V) in the turns' positive sense."""
        s, v = self._state(x, t)
        return -self._psi(s, 1) * v

    def coil_force(self, x, t):
        """The coil's force (torque) on the magnet i·Ψ'(s)."""
        return x[2] * self._psi(self._state(x, t)[0], 1)

    def drive_force(self, x, t):
        """The force (torque) a driver of a prescribed motion must add against the coil's (−iΨ'; inertia apart)."""
        return -self.coil_force(x, t)

    # energy
    def stored(self, x):
        e = 0.5 * self.L * x[2] ** 2
        if self.motion is None:
            e += 0.5 * self.m * x[4] ** 2 - self.m * self.g * x[3]
        return e

    def dissipated(self, x, t, left=False):
        p = self.R * x[2] ** 2
        if self.motion is None:
            p += self.drag(x[3]) * x[4] ** 2
        return p

    def generated(self, x, t, left=False):
        if self.motion is None:
            return 0.0 if self.force is None else float(self.force(t, x[3], x[4])) * x[4]
        s, v = self.motion(t)
        return -x[2] * self._psi(s, 1) * v

    def links(self):
        return {"dc": [(0, 1)], "short": [] if self.R > 0 else [(0, 1)], "vsrc": [], "cap": [], "any": [(0, 1)]}

