# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""A thin round wire between two rigid clamps, pushed sideways and warmed (AB3 design S30 §4.3, step E-LOR), SI units: the
bow of the wire in the gap of a magnet that carries a current, bears its own weight and has lengthened by its heat.

**Equation.** The deflection w(x) in one plane, −L/2 ≤ x ≤ L/2, of an elastic beam of small slope whose clamps do not
move (Euler and Bernoulli's bending with von Kármán's stretching):

    E I_b w⁗ − N w″ = q(x, w),     w = w′ = 0 at both clamps,     N = E A (½⟨w′²⟩ − ε),

I_b = πd⁴/64, A = πd²/4, q the load per length (N/m, + along w), ε the free strain the wire would take if it were loose
(its thermal expansion α ΔT for the mean temperature; negative: pulled tight), ⟨·⟩ the mean over the span, N the tension
(constant along the wire). Without a load the straight wire buckles at ε_c = π² d²/(4 L²) (N = −4π²EI_b/L²); above it the
bow is (2L/π)√(ε − ε_c), either way: the load chooses.

**Method.** Cubic Hermite elements; the generalised eigenproblem of bending against stretching, K φ_j = λ_j G φ_j (G-normed;
λ₁ the buckling load), turns the beam into (λ_j + N) c_j = f_j, N = EA(Σc_j²/(2L) − ε), whose right side for a given load
falls monotonically with N above −λ₁: one root, the stable branch. A buckled wire's side is that of the load's part in the
first mode, f₁; a load without one (none at all, or as much up as down on the two halves) leaves both sides open and is
refused. A load that depends on w (a wire that leaves the middle of the gap) is iterated, first damped, then by Newton's
method with ∂q/∂w by differences; the result must balance and be stable (the stiffness with the load's own gradient
positive definite).

**Checks** (tests): the buckled bow above; the cold sag qL⁴/(384 E I_b); the sag of a taut wire in closed form (qL²/(8N)
less its clamps' zones); a load that depends on the place and on the bow against ``scipy.integrate.solve_bvp``; the
convergence with the elements.

**Not modelled**: slopes of order 1 (a bow over a tenth of the span is refused), yielding clamps, slack, plastic
bending of soft copper, the wire's temperature profile (only its mean enters N), motion.

Design: lfphys/sources/explore_AB3_2026-12-25_design.md, S30 §3 (bench A), §6.2; its prototype: s30_wirebow.py in
lfphys/sources/explore_AB3_2026-12-25/.
"""

from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np
from scipy.linalg import eigh
from scipy.optimize import brentq

from lfphys.codes import coded
from lfphys.i18n import T

ABOUT = {
    "layer": "theories", "kind": "approximation",
    "title": T("The bow of a thin wire between rigid clamps under a load along it and its own heating"),
    "statement": T("A round elastic wire clamped at both ends: bending, the tension from its stretching minus its free "
                   "thermal strain, a transverse load per length that may depend on the place and on the bow; the "
                   "bow w(x) and the tension on the stable branch, by Hermite elements in the basis of the buckling "
                   "modes."),
    "validity": T("small slopes (a bow up to a tenth of the span), one plane, linear elasticity, clamps that neither "
                  "move nor yield, a wire straight and free of stress at zero strain; statics only"),
    "basis": [T("Euler–Bernoulli bending with von Kármán's mean stretching of a beam with fixed ends"),
              "Timoshenko and Gere, Theory of Elastic Stability, 2nd ed. (1961) (named, not read)"],
    "conflicts": [T("a real soft copper wire yields at strains near 10⁻³ and keeps a bend; a school's clamps give way: "
                    "the computed bow holds for an elastic wire and rigid clamps")],
}

MAX_BOW = 0.1          # of the span


def _bad(msg, **kw):
    return coded(ValueError(msg), "clamped_wire.bad_input", **kw)


class Bow(NamedTuple):
    """The nodes ``x`` (m, from −L/2 to L/2), the deflection ``w`` there (m, + along the load's positive sense) and the
    tension ``N`` (N; < 0: compression)."""
    x: np.ndarray
    w: np.ndarray
    N: float


def buckling_strain(diameter: float, length: float) -> float:
    """The free strain at which the straight clamped wire buckles, π² d²/(4 L²)."""
    d, L = float(diameter), float(length)
    if not (d > 0.0 and L > 0.0 and math.isfinite(d) and math.isfinite(L)):
        raise _bad(T("a wire needs a diameter and a length > 0"))
    return (math.pi * d / (2.0 * L)) ** 2


class _Beam:
    """Hermite elements of a clamped wire: the matrices, the modes, the load's quadrature."""

    def __init__(self, d, L, E, n):
        self.L, self.EA = L, E * math.pi * d * d / 4.0
        h = L / n
        kb = np.array([[12, 6 * h, -12, 6 * h], [6 * h, 4 * h * h, -6 * h, 2 * h * h], [-12, -6 * h, 12, -6 * h],
                       [6 * h, 2 * h * h, -6 * h, 4 * h * h]]) * (E * math.pi * d ** 4 / 64.0 / h ** 3)
        kg = np.array([[36, 3 * h, -36, 3 * h], [3 * h, 4 * h * h, -3 * h, -h * h], [-36, -3 * h, 36, -3 * h],
                       [3 * h, -h * h, -3 * h, 4 * h * h]]) / (30.0 * h)
        m = 2 * n + 2
        K, G = np.zeros((m, m)), np.zeros((m, m))
        for e in range(n):
            i = slice(2 * e, 2 * e + 4)
            K[i, i] += kb
            G[i, i] += kg
        self.lam, Phi = eigh(K[2:-2, 2:-2], G[2:-2, 2:-2])
        self.Phi = np.zeros((m, m - 4))
        self.Phi[2:-2] = Phi
        # the first mode is even in x; the eigenvector's round-off is not, and would give an odd load a side (5·10⁻¹² of the
        # load with 80 elements, 5·10⁻⁹ with 400)
        w, dw = self.Phi[::2, 0], self.Phi[1::2, 0]
        self.Phi[::2, 0], self.Phi[1::2, 0] = 0.5 * (w + w[::-1]), 0.5 * (dw - dw[::-1])
        g, w = np.polynomial.legendre.leggauss(4)
        s = 0.5 * (g + 1.0)
        shape = np.stack([1 - 3 * s ** 2 + 2 * s ** 3, h * (s - 2 * s ** 2 + s ** 3), 3 * s ** 2 - 2 * s ** 3,
                          h * (s ** 3 - s ** 2)], 1)
        self.x = np.linspace(-L / 2.0, L / 2.0, n + 1)
        self.gx = (self.x[:-1, None] + h * s).ravel()
        self.gw = np.tile(0.5 * h * w, n)
        S = np.zeros((self.gx.size, m))
        for e in range(n):
            S[4 * e:4 * e + 4, 2 * e:2 * e + 4] = shape
        self.S = S @ self.Phi                                  # the modes at the quadrature points

    def respond(self, f, strain, noise=0.0):
        """(c, N): the modes' amplitudes and the tension for the modal load ``f``, whose part in the first mode counts as none
        up to ``noise`` (the round-off of its quadrature)."""
        # the unknown is s = λ₁ + N > 0: near the buckling load it is tiny and carries the bow (c₁ = f₁/s)
        L, EA, l1 = self.L, self.EA, self.lam[0]
        mu = self.lam - l1
        g = lambda s: EA * (np.sum((f / (mu + s)) ** 2) / (2.0 * L) - strain) - s + l1  # noqa: E731
        lo = 0.5 * abs(f[0]) / math.sqrt(2.0 * L * (abs(strain) + l1 / EA))
        if abs(f[0]) > noise and lo > 1e-250:
            while g(lo) <= 0.0:
                lo *= 0.5
        else:                                                  # no load on the first mode
            f = np.concatenate([[0.0], f[1:]])
            lo = 1e-13 * l1
            if g(lo) <= 0.0:
                raise coded(RuntimeError(T("a buckled wire may bow either way: give it a load that pushes it to one side")),
                            "clamped_wire.no_solution")
        hi = 2.0 * lo + l1
        while g(hi) > 0.0:
            hi *= 2.0
        s = brentq(g, lo, hi, xtol=1e-300, rtol=8.9e-16, maxiter=500)
        return f / (mu + s), s - l1


def bow(diameter: float, length: float, load, strain: float, *, E: float, n: int = 80) -> Bow:
    """The bow of a round wire of ``diameter`` between rigid clamps ``length`` apart (m) under ``load`` (N/m: a number, or a
    callable q(x, w) of arrays, x from the middle; the Ampère force per length minus the weight) with the free
    ``strain`` (the thermal expansion of its mean temperature, or a pre-tension if negative); ``E`` (Pa): Young's
    modulus (copper: ``core.data_alloys.CU_ETP``); ``n``: elements (the bow's error falls as n⁻⁴: 1·10⁻⁵ of a buckled
    bow with 20, 5·10⁻⁸ with 80; a wire in tension bends within √(E I_b/N) of its clamps, which L/n must resolve).

    Refuses (``clamped_wire.*``) a bow over a tenth of the span, a buckled wire without a load or under one that pushes it to
    neither side (it may bow either way) and a load for which no stable equilibrium is found."""
    d, L, E, eps = (float(v) for v in (diameter, length, E, strain))
    if not (d > 0.0 and L > 0.0 and E > 0.0 and all(map(math.isfinite, (d, L, E, eps)))):
        raise _bad(T("a wire needs a diameter, a length and a Young's modulus > 0 and a finite strain"))
    if d > 0.1 * L:
        raise _bad(T("a wire thicker than a tenth of its length is not a thin beam"))
    if int(n) < 4:
        raise _bad(T("a wire needs at least 4 elements"))
    q_of = load if callable(load) else (lambda x, w, q=float(load): np.full(np.shape(x), q))
    b = _Beam(d, L, E, int(n))

    def modal(c):
        """(the load on the modes, the round-off of its part in the first one)."""
        q = np.asarray(q_of(b.gx, b.S @ c), float)
        if q.shape != b.gx.shape:
            q = np.broadcast_to(q, b.gx.shape)
        if not np.all(np.isfinite(q)):
            raise _bad(T("the load has no finite value somewhere on the wire"))
        q = b.gw * q
        return b.S.T @ q, 1e-12 * float(np.sum(np.abs(q * b.S[:, 0])))

    def balance(c):
        N = b.EA * (float(c @ c) / (2.0 * L) - eps)
        return (b.lam + N) * c - modal(c)[0], N

    def tangent(c, N):
        """The stiffness ∂(balance)/∂c with the load's gradient by central differences."""
        w, dw = b.S @ c, 1e-6 * max(d, float(np.max(np.abs(b.S @ c))))
        dq = (np.asarray(q_of(b.gx, w + dw), float) - np.asarray(q_of(b.gx, w - dw), float)) / (2.0 * dw)
        return np.diag(b.lam + N) + b.EA / L * np.outer(c, c) - b.S.T @ ((b.gw * dq)[:, None] * b.S)

    def answer(c):
        f, noise = modal(c)
        return b.respond(f, eps, noise)

    c, N = answer(np.zeros(b.lam.size))
    tol = 1e-10 * max(d, 1e-9 * L)
    size = lambda v: float(np.max(np.abs(b.S @ v)))  # noqa: E731
    if callable(load):
        for _ in range(60):
            c1, _ = answer(c)
            step = size(c1 - c)
            c = 0.5 * (c + c1)
            if step < 1e-3 * d:
                break
        for _ in range(30):
            F, N = balance(c)
            dc = np.linalg.solve(tangent(c, N), -F)
            c = c + dc
            if size(dc) < tol:
                break
        else:
            raise coded(RuntimeError(T("the bow under this load did not settle")), "clamped_wire.no_solution")
        N = balance(c)[1]
        J = tangent(c, N)
        if np.min(np.linalg.eigvalsh(0.5 * (J + J.T))) <= 0.0:
            raise coded(RuntimeError(T("the bow under this load is not stable")), "clamped_wire.no_solution")
    w = (b.Phi @ c)[::2]
    big = max(size(c), float(np.max(np.abs(w))))
    if big > MAX_BOW * L:
        raise coded(ValueError(T("the wire bows by {w:.3g} m, more than a tenth of its span {L:.3g} m: the beam of small "
                                 "slope does not hold", w=big, L=L)), "clamped_wire.large_bow")
    return Bow(b.x, w, float(N))
