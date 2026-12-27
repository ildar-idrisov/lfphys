# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""3-D nonlinear magnetostatics of coils and iron: flux linkages, inductance matrices, the field's energy (EX4, E-B).

**The law.** curl H = J, div B = 0, B = µ(|H|) H in isotropic iron (a single-valued curve), B = µ₀H in air and in the
windings; the field vanishes at infinity. Everything here is quasi-static magnetostatics: no eddy currents (the
laminations' are the circuit's, ``theories.models.iron_core``), no hysteresis (a single-valued curve: the static
operating point on it).

**The method: the finite integration technique (FIT) with a scalar potential on a tensor grid.** The unknowns are a
magnetic scalar potential φ at the nodes of a Cartesian grid with non-uniform spacing (every boundary of iron and of
the windings is a grid plane: no staircase for box-shaped parts). On every edge the magnetic voltage is
h_e = ∫_e H·dl = t_e − (φ_end − φ_start), where t is a *source field* given as edge circulations whose discrete curl is
exactly the windings' current through every grid face (for a winding around a grid axis, t on the axial edges is
N I/ℓ times the edge's axial overlap times the fraction of the winding's turns outside the edge: the «T field»
of a coil; for a toroidal winding the line integral of N I/(2πr) along the edge; for a uniform applied field H₀·Δx).
The flux through the dual faces is b̃ = ∂W'/∂h, W' the coenergy, and div B = 0 is Gᵀb̃ = 0 at every free node (G the
node-to-edge incidence). Why this and not the alternatives:

* *Reduced potential with a Biot–Savart source* (H = H_s − ∇φ everywhere): in iron of µr ≈ 2500 the reaction field
  cancels H_s to one part in µr, so a discretisation error of ε in ∇φ becomes µr·ε in H and in the flux (the classical
  cancellation error, Simkin & Trowbridge, Int. J. Numer. Meth. Eng. 14, 423 (1979) — named, not read). Here the
  discrete solution depends on t only through its discrete curl (t + G g gives φ + g and the same h), so there is no
  cancellation: in iron the computed h is the small physical field itself.
* *Volume integral (moment) methods* with uniform magnetisation per cell: no air mesh and an exact open boundary, but
  at high µ the flux through the cells' faces is not conserved, and their error grows with µ (Chadebec, Coulomb &
  Janet, IEEE Trans. Magn. 42, 515 (2006), a review — named, not read); a closed core is their worst case.
* *Edge-element vector potential*: also free of cancellation, but three unknowns per node, a gauge, and a curl–curl
  operator that no preconditioner available here (NumPy/SciPy only, no algebraic multigrid in the image) handles well.

**The material at the corners.** Each cell is split into its eight corner octants; an octant's field is the vector
(h_x/l_x, h_y/l_y, h_z/l_z) of the three edges meeting at that corner and the coenergy is
W' = Σ_cells Σ_octants (V/8) w'(|H|), w'(H) = ∫₀^H B dH; the material is assigned per octant (by the octant's
centre: a half-cell staircase for a curved body). For a linear material this is exactly the standard diagonal
FIT material matrix (each edge in two octants of each of its four cells: µ V/(4 l²) per cell); for an isotropic
nonlinear curve it is an energy-consistent extension: b̃ is the gradient of a convex functional, the tangent operator
µ_s I + (µ_d − µ_s) ĤĤᵀ (µ_s = B/H, µ_d = dB/dH) is symmetric positive definite, and Newton's method with a line
search on W' converges from any start (W' is convex in φ because B(H) is increasing).

**The linear solver.** Each Newton step solves Gᵀ K G δφ = Gᵀ b̃ by conjugate gradients preconditioned with a
geometric multigrid V-cycle built by Galerkin products (trilinear interpolation on the tensor grid, damped Jacobi
smoothing, a sparse LU on the coarsest grid).

**The open boundary.** The grid is graded geometrically away from the parts to a box far from them; on each face of
the box either φ = 0 (H tangential to the face vanishes: a wall of infinite permeability, the field's lines enter it
normally) or the natural condition b·n = 0 (a superconducting wall). The first raises an inductance, the second lowers
it: the two bracket the open-space value, and for a dipole's far field in a sphere they err by +2δ and −δ (the images
of a dipole in a permeable and in a superconducting sphere), so (L_D + 2 L_N)/3 cancels the leading term there
(``bracket``; for a box that weight is not verified, so the bracket's half-width is quoted as the box's error only).
A grid face may also be a symmetry plane (b·n = 0 there), with ``symmetry`` the factor for the whole.

**The far grid's floor.** The graded cells far from the parts do not shrink with h (``axis``): their error stays
when h is refined and passes unchanged through Richardson's extrapolation in h. It is measured per problem by one
more solve with a smaller growth (1.15) and quoted beside the Richardson value: for LD's 562 15 in air +9.2e-4 at
the default growth 1.3, +2.1e-4 at 1.15, +4.8e-5 at 1.08 (review R-E4b N1).

**Permanent magnets** (AB3 step E-MAG-B: ``PermanentMagnet``, a box or a cylinder with a straight recoil line). The remanent flux
stands on the magnet's own octants; the solver sees it as a source field on their axial edges, and H (``Solution.h_true``) is
the field without it.

**Forces.** ``Solution.pull`` is Maxwell's stress over a layer of cells in air, the exact derivative of the discrete coenergy with
that layer's thickness; so stress and −∂W′/∂g agree on any grid, and a grid too coarse at the poles' edges makes both wrong together
(``u_core_problem``: ``h_edge``). A magnet pulls itself on a coarse grid: a lone N42 bar of 60 × 15 × 6 mm shows −0.21, −0.05, −0.015,
−0.005 N at 5, 10, 20, 30 mm before its pole on 3 mm cells (half of it on 1.5 mm; true: 0). Subtract the same grid's solution without the
other body: the force of two magnets is then the same in every layer between them and converges to second order (tests).

**B at a point** (``Solution.B_at``): interpolated between the edges, second order in the *local* spacing. The far cells grow
(``axis``: by 1.3 a cell), and a field that falls over their size comes out too high: keep the points where the grid is fine, or refine it
there. In S30's yoke (gap 26 mm) 400 points of the gap change by 0.3 % r.m.s. (1.1 % the worst) from 1.5 to 0.75 mm cells.

**Outputs.** Flux linkages Ψ_k = t_kᵀ b̃ (t_k per ampere: N times the mean flux through the turns), the field's energy
W = Σ (V/8)(B·H − w') = hᵀb̃ − W' and coenergy W' (W + W' = Σ Ψ_k I_k at a solved field: the difference is the
residual of div B = 0 weighted by φ), the incremental inductance matrix
∂Ψ_k/∂I_l (the tangent operator) and the secant («frozen permeability») matrix with Ψ = L_sec I at the operating
point, the leakage inductances of a pair of windings, B in every cell (a slice for a picture).

**Closed forms used as checks** (``lorenz_solenoid``: the current-sheet solenoid by Lorenz's formula as Nagaoka's
coefficient with complete elliptic integrals; ``maxwell_loops``: coaxial circles; ``square_sheet_solenoid``: a
solenoid of square turns by Neumann's formula over parallel straight segments; ``square_coil``,
``square_mutual``: thick windings of square turns, their self and mutual inductances; ``toroid``;
``sphere_in_field``; ``gapped_core``: the magnetic circuit).

**Verified** (``tests/test_magnetostatics.py``, 2026-12-07, after review R-E4b 2026-12-08; each against a closed
form or a second method). Air coils: a circular current sheet (non-conforming: the circle cuts the cells) against
Lorenz's formula −6.99 %, −1.37 % at a/5, a/10 cells, of which the far grid's floor is +0.21 % at a/10 (growth 1.3
against 1.15); the error stalls near −0.3 % at a/15…a/20, so no order is claimed; LD's 562 15 as square turns (a
conforming grid) against Neumann's formula: second order (three-grid orders 2.04, 1.81), Richardson from 5 and 3.33 mm
+9.2e-4 with the far grid graded by 1.3 and +2.1e-4 by 1.15; two coaxial square windings' mutual inductance against
Neumann's formula −0.07 % at 5 mm cells. Linear iron: a µr = 1000 sphere in a uniform field and a µr = 1000 toroid,
both staircased, first order (observed orders 0.95–1.05), Richardson (p = 1) of the two finest of three grids within
2e-4 and 3e-3; a gapped frame against the magnetic circuit: above it by the fringing (sign), tending to it as the gap
closes, 1.03–1.04 times the textbook fringing factor. Nonlinear iron: a gapped column whose field is exactly
one-dimensional against its magnetic circuit to 1e-9 (Ψ, both inductances, W) from 0.02 T to 1.9 T in 3–8 Newton
steps; a saturated ring against N h ∫B(NI/2πr) dr, Richardson within 0.8 %. Energy and identities: W from the
octants' B·H − w' against Σ Ψ I − W' at a solved field 1e-15 (1.2e-3 off it), Ψ = L_sec I to 1e-14, the incremental
matrix against central differences 3e-11, the energy against the sources' work along a ramp (quadrature-limited,
4e-4), the box's bracket closing as its size cubed. Magnets, forces, points (2026-12-26): a cuboid's field against its closed form
at eight points 0.42 % r.m.s. at 1.25 mm cells, second order; the force of two such magnets 48.98 N by Richardson against 48.996; the pull
against −∂W′/∂g of a stretched layer with magnets of µ_rec 3.7 and with saturated iron 1e-6; a one-dimensional column's pull and
B at points 1e-8; an eighth of a problem through its mirror planes against the whole 1e-7.

**Cost** (Docker, four CPU threads; review R-E4b N6, X2): LD's U-core with two coils, a half model, a nonlinear solve
and both inductance matrices (wall, peak memory): 5 mm cells (87 000 nodes) 8 s, 0.26 GB; 2.5 mm (325 000) 57 s, 0.88
GB; 1.6 mm (792 000) 4 min, 2.5 GB; 1.3 mm (1.36 million) 8 min, 4.5 GB; 1.15 mm (1.70 million) 11 min, 6.0 GB (measured
with other jobs on the host). The memory grows by ~1.6 kB per node and ~1.5 kB per octant of nonlinear iron
(``memory_estimate``, an upper envelope of the measurements); a problem whose estimate exceeds ``MAX_BYTES`` (6 GB,
under the 8 GB container) is refused before its operators are assembled (``magnetostatics.grid_too_large``): for LD's
two-coil core that is cells below about 1.2 mm. The multigrid's iteration count grows with the grid's grading and size
(400–1100 CG iterations per nonlinear solve): a world tabulates offline (``u_core_problem`` per set-up, matrices per
operating point), never at run time.

**Idealisations, stated.** Isotropic iron: a laminated core is anisotropic across its sheets (its stacking factor and
the insulation between sheets lower µ normal to them, to the order of µr 30), and about half the leakage flux of LD's
transformer enters the legs' faces normal to the sheets. Bounded by isotropic solves of 562 14 → 562 14 on LD's core
(linear, 3.33 mm cells; review R-E4b L6): L_σ1 = 63.99 mH at µr 2500, 61.26 mH at 270 (the geometric mean of 2500 and
30: −4.3 %), 56.71 mH at 100, 44.87 mH at 30 (the normal permeability everywhere, an extreme lower bound: −30 %); a µ
above 2500 adds at most +0.8 % (µr 1e5, the E-B notes). A single-valued curve (no hysteresis, no history in a static
solve). A published loop is a core's apparent curve: its H axis is N i/l_e with some path length l_e, and the same curve
taken as the steel's local law in 3-D gives the frame's own effective path instead (LD's U-core with yoke: about 0.41 m
against the centre line's 0.48 m, +17–19 % flux in linear iron, 9–25 % with the nonlinear curve; review R-E4b L1), so
the magnetising inductance of a 3-D solve is not the circuit's: LD's l_e is an unprinted datum (0.41, 0.48 or 0.56 m),
shown as a sensitivity of the circuit. Windings as uniform current densities along their turns (no wire structure, no
leads); the box's boundary at a finite distance (its error bracketed) and the far grid's floor (measured).
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field

import numpy as np
import scipy.sparse as sp
from scipy import constants as sc
from scipy.sparse.linalg import splu

from ...codes import coded
from ...i18n import T

ABOUT = {
    "layer": "core", "kind": "numerical solution",
    "title": T("3-D nonlinear magnetostatics of coils and iron (finite integration with a scalar potential)"),
    "statement": T("curl H = J, div B = 0 with B = µ(|H|)H in isotropic iron, solved for a magnetic scalar potential "
                   "on a non-uniform Cartesian grid whose source field carries the windings' currents exactly (no "
                   "cancellation in high-permeability iron); the coenergy minimised by Newton's method with a line "
                   "search, conjugate gradients with a multigrid preconditioner; flux linkages, incremental and secant "
                   "inductance matrices, leakage inductances, the field's energy and coenergy, B in every cell; the "
                   "open boundary bracketed by a permeable and a superconducting box; permanent magnets, B at any point "
                   "and the force between two parts by Maxwell's stress."),
    "validity": T("magnetostatics (no eddy currents, no displacement current); isotropic iron with a single-valued "
                  "B(H) curve (no hysteresis, no anisotropy of laminations); windings as uniform current densities; "
                  "parts aligned with the grid's planes are exact in shape, curved parts are staircased (first order "
                  "in the cell), and so is a face between two grid planes: iron that fills half a cell acts across its "
                  "face as if it filled the whole; the discretisation error and the box's error are measured per problem (convergence "
                  "and the boundary bracket); a permanent magnet by a straight recoil line (no knee: whether its field stays "
                  "above the material's knee is the caller's check)"),
    "basis": ["Weiland, Archiv für Elektronik und Übertragungstechnik 31, 116 (1977) (the finite integration "
              "technique; named, not read)",
              "Lorenz (1879) and Nagaoka, J. Coll. Sci. Tokyo 27, art. 6 (1909) (the current-sheet solenoid), as "
              "restated by Rosa & Grover, Bull. Bur. Stand. 8, 1 (1912)",
              "Grover, Inductance Calculations (1946) (parallel straight filaments)",
              T("closed forms: the toroid of rectangular section, a permeable sphere in a uniform field, the "
                "magnetic circuit of a gapped core")],
    "conflicts": [],
}

MU0 = sc.mu_0
_EPS = np.finfo(float).eps
#: the memory model of a problem (bytes): MEM_BASE + MEM_PER_NODE·nodes + MEM_PER_NL_OCTANT·(octants of nonlinear
#: materials), measured (review R-E4b N6; Docker, 4 CPU threads; peak RSS of a solve and both inductance matrices of
#: LD's U-core with two coils, one process per case): 12 cases from 87 000 to 1.70 million nodes, air, linear and
#: LD's curve, least squares 77 MB + 1572 B/node + 1514 B/nonlinear octant; the constants are its upper envelope
#: (1.02–1.11 times every measured peak; 6.01 GB measured at 1.70 million nodes and 2.15 million nonlinear octants).
#: The octants' set-up costs ~1.6 kB per node, the nonlinear tangent and its multigrid ~1.5 kB per nonlinear octant.
MEM_BASE, MEM_PER_NODE, MEM_PER_NL_OCTANT = 1.0e8, 1600.0, 1600.0
#: the largest memory estimate a problem may have (bytes): a margin under the 8 GB container this project runs in
MAX_BYTES = 6.0e9
#: the largest number of grid nodes (the grid's own arrays and the octants' set-up before the materials are known:
#: MEM_BASE + MEM_PER_NODE·nodes, 3.3 GB at the limit)
MAX_NODES = 2_000_000


def memory_estimate(n_nodes: int, n_nonlinear_octants: int = 0) -> float:
    """The peak memory (bytes) of a problem with ``n_nodes`` grid nodes and ``n_nonlinear_octants`` octants of
    nonlinear materials through a solve and both inductance matrices (the measured model above; linear materials and
    air cost what the set-up costs)."""
    return MEM_BASE + MEM_PER_NODE * float(n_nodes) + MEM_PER_NL_OCTANT * float(n_nonlinear_octants)


def _bad(msg):
    return coded(ValueError(msg), "magnetostatics.bad_input")


# ------------------------------------------------------------------------------------------------------------------
# Langevin's function for the cells' curve (core: the same mathematics as theories.models.iron_core.langevin, written
# here because the core imports nothing from the theories; tested against mpmath)

def _langevin(x):
    """(L(x), L'(x), G(x) = ln(sinh x / x), L(x)/x) for x ≥ 0, elementwise; series below 0.5, closed forms above."""
    x = np.asarray(x, float)
    small = x < 0.5
    xs = np.where(small, x, 0.0)
    xl = np.where(small, 1.0, x)
    x2 = xs * xs
    # series (x/π)² per term ≈ 0.025 at 0.5: twelve terms reach the last bit
    # L/x = 1/3 − x²/45 + 2x⁴/945 − x⁶/4725 + 2x⁸/93555 − 1382 x¹⁰/638512875 + …  (2^{2n} B_{2n}/(2n)!)
    c = _LX_SERIES
    Lx_s = c[-1]
    for cc in c[-2::-1]:
        Lx_s = Lx_s * x2 + cc
    dL_s = _DL_SERIES[-1]
    for cc in _DL_SERIES[-2::-1]:
        dL_s = dL_s * x2 + cc
    G_s = _G_SERIES[-1]
    for cc in _G_SERIES[-2::-1]:
        G_s = G_s * x2 + cc
    G_s = G_s * x2
    e = np.exp(-2.0 * xl)
    coth = (1.0 + e) / (1.0 - e)
    L_l = coth - 1.0 / xl
    sinh_inv2 = 4.0 * e / (1.0 - e) ** 2
    dL_l = 1.0 / (xl * xl) - sinh_inv2
    G_l = xl - math.log(2.0) - np.log(xl) + np.log1p(-e)
    L = np.where(small, xs * Lx_s, L_l)
    dL = np.where(small, dL_s, dL_l)
    G = np.where(small, G_s, G_l)
    Lx = np.where(small, Lx_s, L_l / xl)
    return L, dL, G, Lx


def _series():
    """Coefficients in x² of L(x)/x, L'(x) and G(x)/x² from the Bernoulli numbers:
    coth x − 1/x = Σ_{n≥1} 2^{2n} B_{2n} x^{2n−1}/(2n)!."""
    from fractions import Fraction
    from math import comb, factorial
    B = [Fraction(1)]
    for m in range(1, 30):
        B.append(-sum(comb(m + 1, k) * B[k] for k in range(m)) / (m + 1))
    # coth x − 1/x = Σ_{n≥1} a_n x^{2n−1}, a_n = 2^{2n} B_{2n}/(2n)!
    a = [Fraction(2 ** (2 * n)) * B[2 * n] / factorial(2 * n) for n in range(1, 14)]
    Lx = [float(v) for v in a]                                   # L/x = Σ a_n x^{2n−2}
    dL = [float((2 * n - 1) * v) for n, v in zip(range(1, 14), a)]  # L' = Σ (2n−1) a_n x^{2n−2}
    G = [float(v / (2 * n)) for n, v in zip(range(1, 14), a)]   # G = Σ a_n x^{2n}/(2n)  → G/x² = Σ a_n/(2n) x^{2n−2}
    return Lx, dL, G


_LX_SERIES, _DL_SERIES, _G_SERIES = (np.array(v) for v in _series())


# ------------------------------------------------------------------------------------------------------------------
# materials: isotropic, single-valued; eval(H ≥ 0) -> (B, µ_s = B/H, µ_d = dB/dH, w' = ∫₀^H B dH)

class Linear:
    """A linear isotropic material of relative permeability µr ≥ 1 (B = µ₀µr H)."""
    linear = True

    def __init__(self, mu_r: float, title=None):
        if not (np.isfinite(mu_r) and mu_r >= 1.0):
            raise _bad(T("a linear material needs a relative permeability ≥ 1"))
        self.mu_r = float(mu_r)
        self.title = title

    def eval(self, H):
        H = np.asarray(H, float)
        mu = MU0 * self.mu_r
        return mu * H, np.full(H.shape, mu), np.full(H.shape, mu), 0.5 * mu * H * H


class LangevinCurve:
    """The single-valued curve of a sum of pinned Langevin cells taken from the demagnetised state:
    B(H) = µ₀H + Σ_k J_s,k L(max(H − κ_k, 0)/a_k) for H ≥ 0 (isotropic: B along H).

    For the energy-based (dry-friction) hysteresis model of ``theories.models.iron_core`` this is its initial curve,
    and also the locus of the tips of its symmetric loops (a cell with κ_k < H_m sits at H_m − κ_k at a tip, as on the
    initial curve), i.e. the normal magnetisation curve: the static curve for an amplitude. Pass the fitted cells
    (``ld_material().kappa, .a, .Js``). Coenergy w'(H) = µ₀H²/2 + Σ J_s,k a_k ln(sinh u/u), u = (H − κ_k)/a_k > 0,
    in closed form. The slope jumps where H crosses a κ_k (a cell starts to move): Newton's method is damped.

    The tips' locus gives amplitudes: Ψ/I on it is the secant inductance for a cycle of that amplitude. Its slope (the
    «incremental» matrix of a solve on this curve) is the slope of the tips' locus, not the reversible (small-signal)
    permeability at a point of a loop (there, for a small reversal, only the cells with κ_k = 0 move): a 3-D
    incremental value is no small-signal AC inductance of a hysteretic core (review R-E4b L7)."""
    linear = False

    def __init__(self, kappa, a, Js, title=None):
        self.kappa = np.asarray(kappa, float).ravel()
        self.a = np.asarray(a, float).ravel()
        self.Js = np.asarray(Js, float).ravel()
        if (self.kappa.size < 1 or self.a.size != self.kappa.size or self.Js.size != self.kappa.size
                or np.any(~(self.kappa >= 0)) or np.any(~(self.a > 0)) or np.any(~(self.Js > 0))):
            raise _bad(T("a curve of Langevin cells needs pinning fields ≥ 0, scales > 0 and polarisations > 0, as "
                         "many of each"))
        self.title = title

    def eval(self, H):
        H = np.asarray(H, float)
        Hc = H[..., None]
        u = np.maximum(Hc - self.kappa, 0.0) / self.a
        L, dL, G, Lx = _langevin(u)
        moving = Hc > self.kappa
        J = np.sum(self.Js * L, axis=-1)
        B = MU0 * H + J
        mu_d = MU0 + np.sum(np.where(moving | (self.kappa == 0.0), self.Js * dL / self.a, 0.0), axis=-1)
        # µ_s = B/H; the reversible cells (κ = 0) as J_s L(H/a)/H = (J_s/a) (L(x)/x), finite at H → 0
        rev = self.kappa == 0.0
        Hsafe = np.where(H > 0, H, 1.0)
        mu_s = MU0 + np.sum(np.where(rev, self.Js * Lx / self.a, 0.0), axis=-1) \
            + np.where(H > 0, np.sum(np.where(rev, 0.0, self.Js * L), axis=-1) / Hsafe, 0.0)
        wp = 0.5 * MU0 * H * H + np.sum(self.Js * self.a * G, axis=-1)
        return B, mu_s, mu_d, wp

    def B(self, H):
        return self.eval(H)[0]


# ------------------------------------------------------------------------------------------------------------------
# the grid

def axis(points, h: float, lo: float, hi: float, growth: float = 1.3, h_max: float | None = None, refine=()):
    """Node coordinates along one axis: every coordinate in ``points`` (and ``lo``, ``hi``) is a node. The target
    spacing is s(x) = min(h_max, min_k (s_k + (growth − 1) dist(x, feature k))) over the features: the span of the
    points (s = h) and every ``refine`` entry ((x0, x1), h_local); so the spacing is at most h between the points, at
    most h_local in a refined interval, and grows geometrically (by about ``growth`` per cell) away from a refined
    interval and outside the points. Each interval between neighbouring points gets ⌈∫dx/s⌉ cells placed at equal
    steps of ∫dx/s (between the points without refinement: equal cells, so grids of h and h/2 are nested where the
    points allow, as Richardson's extrapolation assumes).

    **The far grid's floor** (review R-E4b N1): away from the parts s ≈ (growth − 1)·dist does not depend on h, so the
    far grid's error stays when h is refined, and Richardson's extrapolation in h carries it through unchanged. Measured
    for LD's 562 15 in air (square turns, against Neumann's formula after Richardson from 5 and 3.33 mm): +9.2e-4,
    +2.1e-4, +4.8e-5 at growth 1.3, 1.15, 1.08 (falling as (growth − 1)^2.2); a circular current sheet at a/10: +0.21 %
    between growth 1.3 and 1.15. A result quotes it from one more solve with growth 1.15."""
    p = np.unique(np.asarray(points, float))
    if p.size < 1 or not (h > 0 and lo < p[0] and hi > p[-1] and growth > 1.0):
        raise _bad(T("an axis needs points inside (lo, hi), a spacing > 0 and a growth > 1"))
    h_max = math.inf if h_max is None else float(h_max)
    feats = [(p[0], p[-1], h)]
    for (r0, r1), hr in refine:
        if not (hr > 0 and r1 >= r0):
            raise _bad(T("an axis needs points inside (lo, hi), a spacing > 0 and a growth > 1"))
        feats.append((r0, r1, hr))
    F = np.array(feats)

    def spacing(x):
        d = np.maximum(np.maximum(F[:, 0][:, None] - x, x - F[:, 1][:, None]), 0.0)
        return np.minimum(h_max, np.min(F[:, 2][:, None] + (growth - 1.0) * d, axis=0))

    knots = np.concatenate([[lo], p, [hi]])
    out = [lo]
    for a, b in zip(knots[:-1], knots[1:]):
        xs = np.linspace(a, b, 4001)
        inv = 1.0 / spacing(xs)
        cum = np.concatenate([[0.0], np.cumsum(0.5 * (inv[1:] + inv[:-1]) * np.diff(xs))])
        n = max(1, int(math.ceil(cum[-1] - 1e-6)))
        nodes = np.interp(np.arange(1, n) * cum[-1] / n, cum, xs)
        out.extend(nodes.tolist())
        out.append(b)
    return np.array(out)


class Grid:
    """A tensor-product grid of nodes x, y, z (strictly increasing; metres). Nodes, edges along x, y, z and cells are
    numbered in C order (x slowest)."""

    def __init__(self, x, y, z):
        self.x, self.y, self.z = (np.asarray(v, float) for v in (x, y, z))
        for v in (self.x, self.y, self.z):
            if v.ndim != 1 or v.size < 3 or np.any(np.diff(v) <= 0) or not np.all(np.isfinite(v)):
                raise _bad(T("a grid's coordinates must be finite and strictly increasing, at least three per axis"))
        self.shape = (self.x.size, self.y.size, self.z.size)
        nx, ny, nz = self.shape
        self.n_nodes = nx * ny * nz
        if self.n_nodes > MAX_NODES:
            raise coded(MemoryError(T("the grid has {n} nodes, more than the limit {m}", n=self.n_nodes,
                                      m=MAX_NODES)), "magnetostatics.grid_too_large")
        self.ex_shape = (nx - 1, ny, nz)
        self.ey_shape = (nx, ny - 1, nz)
        self.ez_shape = (nx, ny, nz - 1)
        self.n_ex = (nx - 1) * ny * nz
        self.n_ey = nx * (ny - 1) * nz
        self.n_ez = nx * ny * (nz - 1)
        self.n_edges = self.n_ex + self.n_ey + self.n_ez
        self.cell_shape = (nx - 1, ny - 1, nz - 1)
        self.dx, self.dy, self.dz = np.diff(self.x), np.diff(self.y), np.diff(self.z)
        self.xc = 0.5 * (self.x[1:] + self.x[:-1])
        self.yc = 0.5 * (self.y[1:] + self.y[:-1])
        self.zc = 0.5 * (self.z[1:] + self.z[:-1])

    def node(self, i, j, k):
        nx, ny, nz = self.shape
        return (np.asarray(i) * ny + np.asarray(j)) * nz + np.asarray(k)

    def edge_x(self, i, j, k):
        nx, ny, nz = self.shape
        return (np.asarray(i) * ny + np.asarray(j)) * nz + np.asarray(k)

    def edge_y(self, i, j, k):
        nx, ny, nz = self.shape
        return self.n_ex + (np.asarray(i) * (ny - 1) + np.asarray(j)) * nz + np.asarray(k)

    def edge_z(self, i, j, k):
        nx, ny, nz = self.shape
        return self.n_ex + self.n_ey + (np.asarray(i) * ny + np.asarray(j)) * (nz - 1) + np.asarray(k)

    def edge_lengths(self):
        nx, ny, nz = self.shape
        lx = np.broadcast_to(self.dx[:, None, None], self.ex_shape).ravel()
        ly = np.broadcast_to(self.dy[None, :, None], self.ey_shape).ravel()
        lz = np.broadcast_to(self.dz[None, None, :], self.ez_shape).ravel()
        return np.concatenate([lx, ly, lz])

    def incidence(self):
        """G (edges × nodes): (Gφ)_e = φ(end) − φ(start), the edge oriented along its axis."""
        nx, ny, nz = self.shape
        rows, cols, vals = [], [], []
        I, J, K = np.meshgrid(np.arange(nx - 1), np.arange(ny), np.arange(nz), indexing="ij")
        e = self.edge_x(I, J, K).ravel()
        rows += [e, e]; cols += [self.node(I + 1, J, K).ravel(), self.node(I, J, K).ravel()]
        I, J, K = np.meshgrid(np.arange(nx), np.arange(ny - 1), np.arange(nz), indexing="ij")
        e = self.edge_y(I, J, K).ravel()
        rows += [e, e]; cols += [self.node(I, J + 1, K).ravel(), self.node(I, J, K).ravel()]
        I, J, K = np.meshgrid(np.arange(nx), np.arange(ny), np.arange(nz - 1), indexing="ij")
        e = self.edge_z(I, J, K).ravel()
        rows += [e, e]; cols += [self.node(I, J, K + 1).ravel(), self.node(I, J, K).ravel()]
        n = rows[0].size
        vals = [np.ones(n), -np.ones(n), np.ones(rows[2].size), -np.ones(rows[2].size), np.ones(rows[4].size),
                -np.ones(rows[4].size)]
        return sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                             shape=(self.n_edges, self.n_nodes))

    def edge_midpoints(self):
        """(x, y, z) of every edge's midpoint and its axis (0, 1, 2), as flat arrays in edge order."""
        out = []
        for ax, shape in enumerate((self.ex_shape, self.ey_shape, self.ez_shape)):
            cs = [self.x, self.y, self.z]
            cs[ax] = 0.5 * (cs[ax][1:] + cs[ax][:-1])
            X, Y, Z = np.meshgrid(*cs, indexing="ij")
            out.append((X.ravel(), Y.ravel(), Z.ravel(), np.full(X.size, ax)))
        return tuple(np.concatenate([o[i] for o in out]) for i in range(4))


# ------------------------------------------------------------------------------------------------------------------
# regions (which octants are iron: by the octant's centre, a half-cell staircase for curved bodies)

@dataclass(frozen=True)
class Box:
    """An axis-aligned box [x0, x1] × [y0, y1] × [z0, z1] (m)."""
    x0: float
    x1: float
    y0: float
    y1: float
    z0: float
    z1: float

    def contains(self, X, Y, Z):
        return (X > self.x0) & (X < self.x1) & (Y > self.y0) & (Y < self.y1) & (Z > self.z0) & (Z < self.z1)

    def planes(self):
        return (self.x0, self.x1), (self.y0, self.y1), (self.z0, self.z1)


@dataclass(frozen=True)
class Sphere:
    """A ball of radius r about c (staircased by the octants' centres: half cells)."""
    c: tuple
    r: float

    def contains(self, X, Y, Z):
        return (X - self.c[0]) ** 2 + (Y - self.c[1]) ** 2 + (Z - self.c[2]) ** 2 < self.r ** 2


@dataclass(frozen=True)
class Ring:
    """A ring a < r < b about the axis through (cx, cy) along z, z0 < z < z1 (staircased by the octants' centres: half
    cells)."""
    cx: float
    cy: float
    a: float
    b: float
    z0: float
    z1: float

    def contains(self, X, Y, Z):
        r2 = (X - self.cx) ** 2 + (Y - self.cy) ** 2
        return (r2 > self.a ** 2) & (r2 < self.b ** 2) & (Z > self.z0) & (Z < self.z1)


@dataclass(frozen=True)
class Cylinder:
    """A solid cylinder of radius r along the grid axis ``axis`` (0, 1, 2), its axis through the transverse point
    ``centre`` (the two other coordinates in x, y, z order), over the axial range ``span`` (staircased by the octants'
    centres: half cells)."""
    axis: int
    centre: tuple
    r: float
    span: tuple

    def __post_init__(self):
        if self.axis not in (0, 1, 2) or len(self.centre) != 2 or len(self.span) != 2 \
                or not (np.all(np.isfinite([*self.centre, *self.span, self.r])) and self.r > 0 and self.span[0] < self.span[1]):
            raise _bad(T("a cylinder needs a grid axis, the two finite coordinates of its axis, a radius > 0 and a rising range along it"))

    def contains(self, X, Y, Z):
        P = (X, Y, Z)
        u, v = (P[i] - c for i, c in zip([i for i in (0, 1, 2) if i != self.axis], self.centre))
        a = P[self.axis]
        return (u * u + v * v < self.r ** 2) & (a > self.span[0]) & (a < self.span[1])


# ------------------------------------------------------------------------------------------------------------------
# permanent magnets

@dataclass(frozen=True)
class PermanentMagnet:
    """A permanent magnet for ``Magnetostatics(..., magnets=[...])``: the body ``region`` (a ``Box`` or a ``Cylinder``
    along the magnetisation), magnetised along the grid axis ``axis`` (0, 1, 2; towards +axis for ``Br`` > 0), with the
    straight recoil line B = µ₀µ_rec H + B_r along its axis and B = µ₀µ_rec H across it (``Br`` T, ``mu_rec`` ≥ 1).

    **How it enters the solver.** Every octant of the body has the material ``Linear(mu_rec)`` and its remanent flux: the
    coenergy density is ½µ₀µ_rec H² + B_r H_axis, so an axial edge carries the remanent flux B_r × (the part of its dual
    face inside the body). In linear surroundings this equals a source field t = b_r/K on those edges (K the edge's
    material coefficient): no change of the solver, and the total moment is B_r V/µ₀ to the last digits. H is the true H
    (−∇φ and the windings' field), so B is right on both sides of every face of the body; the body's planes should be grid
    planes. A round body is a staircase of octants whose volume misses πr²ℓ (by a few per cent at r/h ≈ 7): its
    remanence is scaled by the ratio of the volumes (``Magnetostatics.magnet_scale``), which keeps the moment; the
    staircase's shape stays and falls with h.

    **Why not a current sheet.** A magnet can also be written as a ``Winding`` of thickness 0 with the current
    B_r ℓ/(µ₀µ_rec) around a ``Box`` of ``Linear(mu_rec)``. Its edges on the body's surface then carry half of the sheet, i.e. the
    sheet lies between two cells: right to second order for µ_rec = 1, but first order in h for µ_rec > 1. The flux through a bar of
    60 × 15 × 6 mm with µ_rec 3.7, against magnetised cells in open space (a second method): −30, −17, −9 % by the sheet at cells of 3,
    1.5 and 0.75 mm, +0.26, +0.13, +0.08 % by this class (``sources/explore_AB3_2026-12-25/emagb_magnet_grid.py``).

    **Refused** (``magnetostatics.bad_input``): a body that meets no octant; two magnets that overlap (each would keep its own
    moment in half of its place); a round body that is neither inside the grid
    nor cut by a symmetry plane through its axis; an axial edge of the magnet shared with an octant of nonlinear
    iron (iron against the magnet's side; against its poles is no obstacle): leave a cell of air, or use linear iron."""
    region: object
    axis: int
    Br: float
    mu_rec: float = 1.0
    name: str = ""

    def __post_init__(self):
        r = self.region
        if self.axis not in (0, 1, 2) or not isinstance(r, (Box, Cylinder)) or (isinstance(r, Cylinder) and r.axis != self.axis) \
                or not (np.isfinite(self.Br) and np.isfinite(self.mu_rec) and self.mu_rec >= 1.0):
            raise _bad(T("a permanent magnet needs a box or a cylinder along its magnetisation, a grid axis, a finite "
                         "remanence and a recoil permeability ≥ 1"))

    def volume(self, grid) -> float:
        """The body's true volume inside the grid's box (m³): of a round one the whole circle, or its half or quarter where
        the grid begins (or ends) at a plane through the axis."""
        cs = (grid.x, grid.y, grid.z)
        cut = lambda c, a, b: max(0.0, min(b, c[-1]) - max(a, c[0]))
        r = self.region
        if isinstance(r, Box):
            return math.prod(cut(c, a, b) for c, (a, b) in zip(cs, r.planes()))
        A = math.pi * r.r ** 2
        for c, m in zip((cs[i] for i in (0, 1, 2) if i != r.axis), r.centre):
            tol = 1e-9 * r.r
            if abs(c[0] - m) <= tol or abs(c[-1] - m) <= tol:
                A *= 0.5
            elif not (c[0] <= m - r.r and c[-1] >= m + r.r):
                raise _bad(T("a round magnet must lie inside the grid or be cut by a symmetry plane through its axis"))
        return A * cut(cs[r.axis], *r.span)


# ------------------------------------------------------------------------------------------------------------------
# sources: edge circulations per ampere (or per A/m for a uniform field) whose discrete curl is the current

def _overlap(e0, e1, s0, s1):
    return np.clip(np.minimum(e1, s1) - np.maximum(e0, s0), 0.0, None)


@dataclass(frozen=True)
class Winding:
    """N turns wound around a grid axis (``axis`` 0, 1, 2 for x, y, z), centred on the transverse point ``centre``
    (the two other coordinates in x, y, z order), over the axial range ``span`` = (s0, s1). Turns are rectangles with
    the bore's half-sides ``bore`` = (p, q) (the two transverse axes in x, y, z order) grown by their offset d,
    0 ≤ d ≤ ``thickness`` (``shape="rect"``: square corners, the turn of offset d the rectangle of half-sides
    (p + d, q + d)), the curves at distance d from the bore's rectangle (``shape="wound"``: straight sides and corners
    of radius d, as a wire laid layer on layer over a sharp-cornered former), or circles of radius p + d
    (``shape="circle"``, q ignored). The offset ρ is a distance (|∇ρ| = 1), so the current density is uniform over the
    winding's section, N I/(thickness·length), and the source field's discrete curl is the exact current through every
    grid face (``thickness`` 0: a current sheet). Positive current circulates counter-clockwise seen from the axis's
    positive end (right-handed about +axis)."""
    axis: int
    centre: tuple
    span: tuple
    bore: tuple
    thickness: float
    turns: float
    shape: str = "rect"
    name: str = ""

    def __post_init__(self):
        if self.axis not in (0, 1, 2) or self.shape not in ("rect", "wound", "circle") \
                or not (self.span[1] > self.span[0]) \
                or not (self.thickness >= 0 and self.bore[0] > 0 and (self.shape == "circle" or self.bore[1] > 0)) \
                or not self.turns > 0:
            raise _bad(T("a winding needs an axis, a span of positive length, a bore > 0, a thickness ≥ 0 and turns "
                         "> 0"))

    def turn_length(self, d):
        """The length (m) of the turn at offset d: 4(p + q) + 8d (rect), 4(p + q) + 2πd (wound), 2π(p + d) (circle)."""
        p, q = self.bore[0], self.bore[-1]
        if self.shape == "circle":
            return 2 * math.pi * (p + d)
        return 4 * (p + q) + (2 * math.pi if self.shape == "wound" else 8.0) * d

    def offset(self, u, v):
        """The offset function ρ (m): the turn of offset d passes through the points with ρ = d."""
        p, q = self.bore[0], self.bore[-1]
        if self.shape == "circle":
            return np.hypot(u, v) - p
        du, dv = np.abs(u) - p, np.abs(v) - q
        if self.shape == "wound":
            return np.where((du > 0) | (dv > 0), np.hypot(np.maximum(du, 0.0), np.maximum(dv, 0.0)),
                            np.maximum(du, dv))
        return np.maximum(du, dv)

    def t(self, grid: Grid):
        """The source field per ampere on every edge: on the edges along the axis, (N/ℓ) × axial overlap × the
        fraction of the turns whose offset exceeds the edge's (½ on a current sheet itself); zero elsewhere."""
        out = np.zeros(grid.n_edges)
        cs = [grid.x, grid.y, grid.z]
        a = self.axis
        tr = [i for i in (0, 1, 2) if i != a]
        ca = cs[a]
        ov = _overlap(ca[:-1], ca[1:], *self.span)                        # per axial edge index
        U, V = np.meshgrid(cs[tr[0]] - self.centre[0], cs[tr[1]] - self.centre[1], indexing="ij")
        rho = self.offset(U, V)
        if self.thickness > 0:
            f = np.clip(1.0 - rho / self.thickness, 0.0, 1.0)
        else:
            f = np.where(rho < 0, 1.0, np.where(rho == 0, 0.5, 0.0))
        g = self.turns / (self.span[1] - self.span[0])
        shape = [grid.shape[0], grid.shape[1], grid.shape[2]]
        shape[a] -= 1
        vals = np.empty(shape)
        # axis order of the edge array is x, y, z; put the axial index at position a
        F = np.expand_dims(f, a)
        O = ov.reshape([-1 if i == a else 1 for i in range(3)])
        vals[...] = g * F * O
        off = (0, grid.n_ex, grid.n_ex + grid.n_ey)[a]
        out[off:off + vals.size] = vals.ravel()
        return out


@dataclass(frozen=True)
class ToroidalWinding:
    """N turns uniformly wound on the ring a ≤ r ≤ b, z0 ≤ z ≤ z1 about the z-axis through (cx, cy): H = N I/(2πr) φ̂
    inside the ring and zero outside, exactly. Its source field per ampere is the line integral of N/(2πr) φ̂ along
    the part of each x and y edge inside the ring (the change of the azimuth, exact)."""
    cx: float
    cy: float
    a: float
    b: float
    z0: float
    z1: float
    turns: float
    name: str = ""

    def t(self, grid: Grid):
        out = np.zeros(grid.n_edges)
        zin = np.where((grid.z > self.z0) & (grid.z < self.z1), 1.0,
                       np.where((grid.z == self.z0) | (grid.z == self.z1), 0.5, 0.0))
        k = self.turns / (2 * math.pi)
        # x-edges: (i, j, k) from x_i to x_{i+1} at y_j
        X0, Y = np.meshgrid(grid.x[:-1] - self.cx, grid.y - self.cy, indexing="ij")
        X1 = np.broadcast_to((grid.x[1:] - self.cx)[:, None], X0.shape)
        dphi = self._dphi_along(X0, X1, Y)
        out[:grid.n_ex] = (k * dphi[:, :, None] * zin[None, None, :]).ravel()
        Xy, Y0 = np.meshgrid(grid.x - self.cx, grid.y[:-1] - self.cy, indexing="ij")
        Y1 = np.broadcast_to((grid.y[1:] - self.cy)[None, :], Y0.shape)
        dphi = -self._dphi_along(Y0, Y1, Xy)       # along a y-edge the azimuth is atan2(y, x) = π/2 − atan2(x, y)
        out[grid.n_ex:grid.n_ex + grid.n_ey] = (k * dphi[:, :, None] * zin[None, None, :]).ravel()
        return out

    def _dphi_along(self, s0, s1, c):
        """The change of the azimuth along the segment (s, c), s from s0 to s1 (s1 > s0), over its part with
        a ≤ r ≤ b; the azimuth of (s, c) increases by −c ds/r² ... integrated exactly as atan differences."""
        a2, b2 = self.a ** 2, self.b ** 2
        c2 = c * c
        sb = np.sqrt(np.clip(b2 - c2, 0.0, None))
        sa = np.sqrt(np.clip(a2 - c2, 0.0, None))
        total = np.zeros(np.broadcast(s0, s1, c).shape)
        # the ring's chord along the line: |s| in [sa, sb] (two pieces when |c| < a, one piece [−sb, sb] otherwise)
        pieces = [(-sb, -sa), (sa, sb)]
        for lo, hi in pieces:
            u0 = np.maximum(s0, lo)
            u1 = np.minimum(s1, hi)
            ok = (u1 > u0) & (sb > 0)
            # d(azimuth) along +s at fixed c: azimuth = atan2(c, s) → dφ = −c ds/(s² + c²)
            d = np.arctan2(c, u1) - np.arctan2(c, u0)
            d = np.where(d > math.pi, d - 2 * math.pi, np.where(d < -math.pi, d + 2 * math.pi, d))
            total += np.where(ok, d, 0.0)
        return total


@dataclass(frozen=True)
class UniformField:
    """An applied uniform field H₀ (A/m, a 3-vector): its source field is H₀·Δx on every edge (no current inside the
    grid; with φ = 0 on the box the field far away is H₀)."""
    H0: tuple
    name: str = "H0"

    def t(self, grid: Grid):
        L = grid.edge_lengths()
        return np.concatenate([np.full(grid.n_ex, self.H0[0]), np.full(grid.n_ey, self.H0[1]),
                               np.full(grid.n_ez, self.H0[2])]) * L


# ------------------------------------------------------------------------------------------------------------------
# multigrid-preconditioned conjugate gradients

def _prolong_1d(xf):
    """Linear interpolation from every other node (and the last) of xf to all of them."""
    n = xf.size
    keep = list(range(0, n, 2))
    if keep[-1] != n - 1:
        keep.append(n - 1)
    keep = np.array(keep)
    rows, cols, vals = [], [], []
    pos = {int(f): c for c, f in enumerate(keep)}
    for i in range(n):
        if i in pos:
            rows.append(i); cols.append(pos[i]); vals.append(1.0)
        else:
            c = np.searchsorted(keep, i) - 1
            i0, i1 = keep[c], keep[c + 1]
            w = (xf[i] - xf[i0]) / (xf[i1] - xf[i0])
            rows += [i, i]; cols += [c, c + 1]; vals += [1.0 - w, w]
    return sp.csr_matrix((vals, (rows, cols)), shape=(n, keep.size)), xf[keep]


class _Multigrid:
    """A Galerkin V-cycle on the tensor grid: P = Px ⊗ Py ⊗ Pz, A_c = Pᵀ A P, damped Jacobi (ω = 0.6, two sweeps
    before and after: a symmetric preconditioner), sparse LU on the coarsest level."""

    def __init__(self, A, coords, coarse_n: int = 3000, omega: float = 0.6, sweeps: int = 2):
        self.levels = []
        self.omega, self.sweeps = omega, sweeps
        xs = [np.asarray(c) for c in coords]
        while A.shape[0] > coarse_n and max(c.size for c in xs) > 3:
            Ps, xs2 = [], []
            for c in xs:
                if c.size > 3:
                    P1, c2 = _prolong_1d(c)
                else:
                    P1, c2 = sp.identity(c.size, format="csr"), c
                Ps.append(P1); xs2.append(c2)
            P = sp.kron(sp.kron(Ps[0], Ps[1]), Ps[2], format="csr")
            d = A.diagonal()
            self.levels.append((A, 1.0 / d, P))
            A = (P.T @ A @ P).tocsr()
            xs = xs2
        self.coarse = splu(A.tocsc())

    def __call__(self, r):
        return self._cycle(0, r)

    def _cycle(self, lev, r):
        if lev == len(self.levels):
            return self.coarse.solve(r)
        A, dinv, P = self.levels[lev]
        w = self.omega
        x = w * dinv * r
        for _ in range(self.sweeps - 1):
            x = x + w * dinv * (r - A @ x)
        rc = P.T @ (r - A @ x)
        x = x + P @ self._cycle(lev + 1, rc)
        for _ in range(self.sweeps):
            x = x + w * dinv * (r - A @ x)
        return x


def _pcg(A, b, M, x0=None, rtol=1e-10, maxit=5000):
    """Preconditioned conjugate gradients; stops when ‖r‖ ≤ rtol ‖b‖. Returns (x, iterations, relative residual)."""
    nb = float(np.linalg.norm(b))
    if nb == 0.0:
        return np.zeros_like(b), 0, 0.0
    x = np.zeros_like(b) if x0 is None else x0.copy()
    r = b - A @ x
    z = M(r)
    p = z.copy()
    rz = float(r @ z)
    for it in range(1, maxit + 1):
        Ap = A @ p
        alpha = rz / float(p @ Ap)
        x += alpha * p
        r -= alpha * Ap
        res = float(np.linalg.norm(r)) / nb
        if res <= rtol:
            return x, it, res
        z = M(r)
        rz2 = float(r @ z)
        p = z + (rz2 / rz) * p
        rz = rz2
    raise coded(RuntimeError(T("the linear solver did not converge in {n} iterations (relative residual {r:.3g})",
                               n=maxit, r=res)), "magnetostatics.no_convergence")


# ------------------------------------------------------------------------------------------------------------------
# the problem

_OCT = [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)]
_FACES = ("x-", "x+", "y-", "y+", "z-", "z+")


class Magnetostatics:
    """A magnetostatic problem on ``grid``: ``iron`` a list of (region, material) assigned per corner octant of each
    cell (the last region containing an octant's centre wins; octants in none are air: a half-cell staircase),
    ``sources`` a list of windings (each with a current) and optionally a ``UniformField``; ``boundary`` maps each box
    face ("x-", …, "z+") to "dirichlet" (φ = 0, the default) or "neumann" (b·n = 0: a superconducting wall or a
    symmetry plane); ``symmetry`` multiplies flux linkages and energies (2 for a half model on one symmetry plane).
    A material is ``Linear``, ``LangevinCurve`` or any object with ``eval(H)`` → (B, B/H, dB/dH, w'); a curve that is
    not increasing (dB/dH ≤ 0) or not finite where the field goes is refused (``magnetostatics.bad_input``). A problem
    whose memory estimate (``memory_estimate``) exceeds ``MAX_BYTES`` is refused before it is assembled
    (``magnetostatics.grid_too_large``).

    ``magnets``: a list of ``PermanentMagnet`` (each wins over iron at the same octants). They need no current: ``solve``
    takes the windings' currents only (``solve([])`` with none), and Ψ of a winding then contains the magnets' flux. With
    magnets the coenergy ``Wco`` contains a constant of the magnets' own edges: its changes with a current, or with a
    grid layer that touches no magnet, are the physical ones, its value is not."""

    def __init__(self, grid: Grid, iron=(), sources=(), boundary=None, symmetry: float = 1.0, magnets=()):
        t0 = time.process_time()
        self.grid = g = grid
        self.sources = list(sources)
        self.symmetry = float(symmetry)
        bnd = {f: "dirichlet" for f in _FACES}
        for k, v in (boundary or {}).items():
            if k not in bnd or v not in ("dirichlet", "neumann"):
                raise _bad(T("a box face is one of x-, x+, y-, y+, z-, z+ and its condition dirichlet or neumann"))
            bnd[k] = v
        self.boundary = bnd
        # the corner octants of every cell (cell-major, eight each): their three edges, lengths, volume/8, centres
        nx, ny, nz = g.shape
        I, J, K = (v.ravel() for v in np.meshgrid(np.arange(nx - 1), np.arange(ny - 1), np.arange(nz - 1),
                                                    indexing="ij"))
        A = np.array([o[0] for o in _OCT]); Bo = np.array([o[1] for o in _OCT]); C = np.array([o[2] for o in _OCT])
        I8, J8, K8 = (np.repeat(v, 8) for v in (I, J, K))
        A8, B8, C8 = (np.tile(v, I.size) for v in (A, Bo, C))
        self._E = (g.edge_x(I8, J8 + B8, K8 + C8), g.edge_y(I8 + A8, J8, K8 + C8), g.edge_z(I8 + A8, J8 + B8, K8))
        self._l = (g.dx[I8], g.dy[J8], g.dz[K8])
        self._V8 = self._l[0] * self._l[1] * self._l[2] / 8.0
        Xo = g.x[I8] + (0.25 + 0.5 * A8) * g.dx[I8]
        Yo = g.y[J8] + (0.25 + 0.5 * B8) * g.dy[J8]
        Zo = g.z[K8] + (0.25 + 0.5 * C8) * g.dz[K8]
        # materials per octant (the last region containing the octant's centre)
        mat = np.zeros(I8.size, dtype=np.int32)
        self.materials = [None]
        for region, m in iron:
            if not hasattr(m, "eval"):
                raise _bad(T("a material needs an eval(H) method"))
            self.materials.append(m)
            mat[region.contains(Xo, Yo, Zo)] = len(self.materials) - 1
        self.magnets, self._first_magnet = list(magnets), len(self.materials)
        for m in self.magnets:
            self.materials.append(Linear(m.mu_rec))
            own = m.region.contains(Xo, Yo, Zo)
            if np.any(mat[own] >= self._first_magnet):
                raise _bad(T("two permanent magnets overlap: a part of the space would belong to both"))
            mat[own] = len(self.materials) - 1
        self.mat = mat
        mu = np.full(mat.size, MU0)
        nonlin = []
        for idx, m in enumerate(self.materials):
            if idx and getattr(m, "linear", False):
                mu[mat == idx] = MU0 * m.mu_r
            elif idx:
                nonlin.append(idx)
        self.mu_lin = mu
        is_nl = np.isin(mat, nonlin)
        self.nl = np.flatnonzero(is_nl)
        self.memory_bytes = memory_estimate(g.n_nodes, self.nl.size)
        if self.memory_bytes > MAX_BYTES:            # refused before the operators are assembled (review R-E4b N6)
            raise coded(MemoryError(T("the problem needs about {gb:.3g} GB of memory, more than the limit {lim:.3g} GB",
                                      gb=self.memory_bytes / 1e9, lim=MAX_BYTES / 1e9)),
                        "magnetostatics.grid_too_large")
        w = np.where(is_nl, 0.0, mu) * self._V8
        kd = np.zeros(g.n_edges)
        for E, l in zip(self._E, self._l):
            kd += np.bincount(E, weights=w / l ** 2, minlength=g.n_edges)
        self.K_lin = kd
        self._remanence()
        self.L = g.edge_lengths()
        self.G = g.incidence()
        # free nodes (not on a Dirichlet face)
        free = np.ones(g.shape, dtype=bool)
        sl = {"x-": (0, slice(None), slice(None)), "x+": (-1, slice(None), slice(None)),
              "y-": (slice(None), 0, slice(None)), "y+": (slice(None), -1, slice(None)),
              "z-": (slice(None), slice(None), 0), "z+": (slice(None), slice(None), -1)}
        for f, cond in bnd.items():
            if cond == "dirichlet":
                free[sl[f]] = False
        self.free = free.ravel()
        if self.free.all():
            self.free[0] = False         # no Dirichlet face: the potential's constant fixed at one corner (a gauge)
        self._D = sp.diags(self.free.astype(float))
        self._Dc = sp.diags((~self.free).astype(float))
        self._t = [s.t(g) for s in self.sources]
        self.setup_cpu = time.process_time() - t0

    def _remanence(self):
        """The magnets' source field ``_tm`` on the axial edges (A: the remanent flux over the edge's coefficient), the
        remanence per magnet as used (``_Br_used``, T) and its scale ``magnet_scale`` (the body's volume over its octants')."""
        self.magnet_scale, self._Br_used, self._tm = [], [], None
        if not self.magnets:
            return
        tm = np.zeros(self.grid.n_edges)
        touched = np.zeros(self.grid.n_edges, dtype=bool)
        for E in self._E:
            touched[E[self.nl]] = True                     # the edges of nonlinear iron: their K is not in K_lin
        for k, m in enumerate(self.magnets):
            o = np.flatnonzero(self.mat == self._first_magnet + k)
            V = float(np.sum(self._V8[o]))
            if not V > 0:
                raise _bad(T("a permanent magnet lies in no cell of the grid"))
            e = self._E[m.axis][o]
            if np.any(touched[e]):
                raise _bad(T("a permanent magnet's side touches nonlinear iron: leave a cell of air between them or take "
                             "linear iron"))
            q = m.volume(self.grid) / V
            q = 1.0 if abs(q - 1.0) < 1e-9 else float(q)
            self.magnet_scale.append(q)
            self._Br_used.append(q * m.Br)
            tm += np.bincount(e, weights=self._V8[o] * q * m.Br / self._l[m.axis][o], minlength=tm.size)
        self._tm = np.divide(tm, self.K_lin, out=np.zeros_like(tm), where=tm != 0)

    # --- the material at the nonlinear octants ---------------------------------------------------------------
    def _octant_H(self, h, sel=None):
        """H vectors (n, 3) at the octants ``sel`` (default: the nonlinear ones)."""
        o = self.nl if sel is None else sel
        return np.stack([h[E[o]] / l[o] for E, l in zip(self._E, self._l)], axis=-1)

    def _eval_nl(self, h):
        Hv = self._octant_H(h)
        Hm = np.sqrt(np.sum(Hv * Hv, axis=-1))
        B = np.empty(Hm.shape); mus = np.empty(Hm.shape); mud = np.empty(Hm.shape); wp = np.empty(Hm.shape)
        mats = self.mat[self.nl]
        for idx in np.unique(mats):
            sel = mats == idx
            B[sel], mus[sel], mud[sel], wp[sel] = self.materials[idx].eval(Hm[sel])
        # a user's material: the convexity of W' (and Newton's global convergence) needs an increasing curve
        if not (np.all(np.isfinite(B)) and np.all(np.isfinite(wp)) and np.all(mus > 0) and np.all(mud > 0)
                and np.all(np.isfinite(mus)) and np.all(np.isfinite(mud))):
            raise _bad(T("a material's curve must give a finite B and coenergy, B/H > 0 and dB/dH > 0 (a single-valued "
                         "increasing curve)"))
        return Hv, Hm, B, mus, mud, wp

    def _flux(self, h, nl=None):
        """b̃ = ∂W'/∂h (Wb through the dual faces) and W' (J)."""
        bt = self.K_lin * h
        Wc = 0.5 * float(h @ bt)
        if self.nl.size:
            Hv, Hm, B, mus, mud, wp = nl if nl is not None else self._eval_nl(h)
            o = self.nl
            V8 = self._V8[o]
            for d in range(3):
                bt += np.bincount(self._E[d][o], weights=V8 * mus * Hv[:, d] / self._l[d][o], minlength=bt.size)
            Wc += float(np.sum(V8 * wp))
        return bt, Wc

    def _tangent(self, nl, secant=False):
        """K (edges × edges): the diagonal linear part plus the nonlinear octants' µ_s I + (µ_d − µ_s) ĤĤᵀ
        (``secant``: µ_s I)."""
        n = self.grid.n_edges
        Kd = self.K_lin.copy()
        if not self.nl.size:
            return sp.diags(Kd).tocsr()
        Hv, Hm, B, mus, mud, wp = nl
        o = self.nl
        V8 = self._V8[o]
        ls = [l[o] for l in self._l]
        Es = [E[o] for E in self._E]
        u = np.where(Hm[:, None] > 0, Hv / np.where(Hm > 0, Hm, 1.0)[:, None], 0.0)
        dm = np.zeros_like(mus) if secant else (mud - mus)
        rows, cols, vals = [], [], []
        for i in range(3):
            Kd += np.bincount(Es[i], weights=V8 * (mus + dm * u[:, i] ** 2) / ls[i] ** 2, minlength=n)
            if secant:
                continue
            for j in range(3):
                if i != j:
                    rows.append(Es[i]); cols.append(Es[j]); vals.append(V8 * dm * u[:, i] * u[:, j] / (ls[i] * ls[j]))
        K = sp.diags(Kd).tocsr()
        if rows:
            K = K + sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n))
        return K

    def _system(self, K):
        """A = Gᵀ K G on the free nodes (identity rows/columns on the fixed ones) and its preconditioner."""
        A = (self.G.T @ K @ self.G).tocsr()
        A = (self._D @ A @ self._D + self._Dc).tocsr()
        g = self.grid
        return A, _Multigrid(A, (g.x, g.y, g.z))

    # --- solve ------------------------------------------------------------------------------------------------
    def source(self, currents):
        currents = np.atleast_1d(np.asarray(currents, float))
        if currents.size != len(self.sources):
            raise _bad(T("one current (or field factor) per source"))
        if not np.all(np.isfinite(currents)):
            raise _bad(T("the sources' currents (and field factors) must be finite numbers"))
        tt = sum((I * t for I, t in zip(currents, self._t)), np.zeros(self.grid.n_edges))
        return (tt if self._tm is None else tt + self._tm), currents

    def solve(self, currents, tol: float = 1e-8, max_newton: int = 60, phi0=None, verbose=False):
        """The field for the sources' currents (A; a UniformField's factor scales its H₀): Newton's method on the
        coenergy W'(φ) with a backtracking (Armijo) line search; stops when the Newton decrement δᵀAδ (twice the
        coenergy the step would still gain, to second order) is at most tol² |W'|, i.e. the step's energy norm is a
        fraction tol of the field's. The linear solves: conjugate gradients to a relative residual of 1e-4 while far
        from the solution, 1e-11 near it (and for a linear problem). Returns a ``Solution``."""
        t0 = time.process_time()
        w0 = time.perf_counter()
        tt, currents = self.source(currents)
        phi = np.zeros(self.grid.n_nodes) if phi0 is None else np.asarray(phi0, float).copy()
        if phi.shape != (self.grid.n_nodes,) or not np.all(np.isfinite(phi)):
            raise _bad(T("a starting potential needs one finite value per grid node"))
        history = []
        linear = self.nl.size == 0
        cg_total = 0
        near = False
        for it in range(1, max_newton + 1):
            h = tt - self.G @ phi
            nl = self._eval_nl(h) if self.nl.size else None
            bt, Wc = self._flux(h, nl)
            r = self.free * (self.G.T @ bt)
            K = self._tangent(nl) if nl is not None else sp.diags(self.K_lin).tocsr()
            A, M = self._system(K)
            scale = abs(Wc) + 1e-300
            rtol = 1e-11 if (linear or near) else 1e-4
            delta, ncg, res = _pcg(A, r, M, rtol=rtol)
            cg_total += ncg
            dec = float(r @ delta)                    # Newton decrement²: δᵀAδ
            if linear:
                phi = phi + delta
                history.append({"it": it, "W'": Wc, "decrement": dec, "alpha": 1.0, "cg": ncg})
                break
            if dec <= (tol ** 2) * scale:              # converged: the step is below the coenergy's resolution
                phi = phi + delta
                history.append({"it": it, "W'": Wc, "decrement": dec, "alpha": 1.0, "cg": ncg})
                break
            near = dec <= 1e-8 * scale
            alpha = 1.0
            while dec > 1e-12 * scale:                 # backtracking (Armijo) on the convex coenergy; below 1e-12 the
                                                       # coenergy's change is under its rounding: Newton's full step
                _, Wn = self._flux(tt - self.G @ (phi + alpha * delta))
                if Wn <= Wc - 0.25 * alpha * dec:
                    break
                alpha *= 0.5
                if alpha < 1e-10:
                    raise coded(RuntimeError(T("Newton's method found no descent (decrement {d:.3g} of the "
                                               "coenergy)", d=dec / scale)), "magnetostatics.no_convergence")
            phi = phi + alpha * delta
            history.append({"it": it, "W'": Wc, "decrement": dec, "alpha": alpha, "cg": ncg})
            if verbose:
                print(f"newton {it}: W' {Wc:.12e} dec/W' {dec / scale:.3e} alpha {alpha} cg {ncg}")
        else:
            raise coded(RuntimeError(T("Newton's method did not converge in {n} steps (decrement {d:.3g} of the "
                                       "coenergy)", n=max_newton, d=dec / scale)), "magnetostatics.no_convergence")
        sol = Solution(self, phi, tt, currents, history)
        sol.cpu = time.process_time() - t0
        sol.wall = time.perf_counter() - w0
        sol.cg_iterations = cg_total
        return sol


class Solution:
    """The field of a solved problem: flux linkages ``psi`` (Wb-turns, per source; for a UniformField the flux
    through its «circuit» is meaningless and left out of the matrices), the field's energy ``W`` = Σ (V/8)(B·H − w')
    and coenergy ``Wco`` = Σ (V/8) w' over the octants (J; within the box, times ``symmetry``; for windings alone
    W + W' = Σ Ψ_k I_k at a solved field), the inductance matrices, B per cell."""

    def __init__(self, prob: Magnetostatics, phi, tt, currents, history):
        self.prob, self.phi, self.currents, self.history = prob, phi, currents, history
        self.h = tt - prob.G @ phi
        self.nlv = prob._eval_nl(self.h) if prob.nl.size else None
        bt, Wc = prob._flux(self.h, self.nlv)
        self.bt = bt
        s = prob.symmetry
        self.Wco = s * Wc
        self.psi = s * np.array([float(t @ bt) for t in prob._t])
        # the field's energy from the field itself: W = Σ_octants (V/8)(B·H − w'(H)) = hᵀb̃ − W' (b̃ is the octants'
        # flux, so hᵀb̃ = Σ (V/8) B·H exactly); W + W' = Σ Ψ_k I_k then holds only for a solved field (the difference
        # is −φᵀGᵀb̃, the residual of div B = 0 weighted by the potential): a check of the solve, not a definition
        self.W = s * float(self.h @ bt) - self.Wco
        self.residual = float(np.linalg.norm(prob.free * (prob.G.T @ bt)))

    def inductance(self, kind: str = "incremental"):
        """The inductance matrix (H) of the windings at this operating point: "incremental" ∂Ψ_k/∂I_l (the tangent
        µ_d along H, µ_s across it) or "secant" (the frozen secant permeability µ_s = B/H of every octant: Ψ = L I).
        On a ``LangevinCurve`` (the tips' locus of symmetric loops) the secant matrix is the amplitude's; the
        incremental one is the locus's slope, not a small-signal inductance at a point of a loop (review R-E4b L7)."""
        prob = self.prob
        if kind not in ("incremental", "secant"):
            raise _bad(T("an inductance is incremental or secant"))
        K = prob._tangent(self.nlv, secant=(kind == "secant")) if self.nlv is not None else sp.diags(prob.K_lin).tocsr()
        A, M = prob._system(K)
        n = len(prob._t)
        L = np.empty((n, n))
        KT = [K @ t for t in prob._t]
        for l in range(n):
            rhs = prob.free * (prob.G.T @ KT[l])
            x, _, _ = _pcg(A, rhs, M, rtol=1e-11)
            hl = prob._t[l] - prob.G @ x
            KH = K @ hl
            for k in range(n):
                L[k, l] = prob.symmetry * float(prob._t[k] @ KH)
        return 0.5 * (L + L.T), float(np.max(np.abs(L - L.T)) / np.max(np.abs(L)))

    @property
    def h_true(self):
        """The line integral of H along every edge (A): ``h`` without the magnets' source field (``PermanentMagnet``)."""
        return self.h if self.prob._tm is None else self.h - self.prob._tm

    def _octant_B(self, sel=None):
        """B (T) at the octants ``sel`` (all by default)."""
        prob = self.prob
        o = np.arange(prob.mat.size) if sel is None else sel
        Bo = prob.mu_lin[o, None] * prob._octant_H(self.h_true, o)
        for k, (m, Br) in enumerate(zip(prob.magnets, prob._Br_used)):
            Bo[prob.mat[o] == prob._first_magnet + k, m.axis] += Br
        return Bo

    def octant_B(self):
        """B (T, shape (n_octants, 3)) at every octant."""
        Bo = self._octant_B()
        if self.nlv is not None:
            Hn, Hm, B, mus, mud, wp = self.nlv
            Bo[self.prob.nl] = mus[:, None] * Hn
        return Bo

    def cell_B(self):
        """B (T) in every cell (the mean over its eight octants), shape cells + (3,)."""
        return self.octant_B().reshape(-1, 8, 3).mean(axis=1).reshape(self.grid.cell_shape + (3,))

    @property
    def grid(self):
        return self.prob.grid

    def slice_B(self, axis: int, value: float):
        """B (T) on the layer of cells nearest to the plane ``axis`` = value: (two coordinate arrays of the cells'
        centres, B with shape (n1, n2, 3))."""
        g = self.grid
        cs = (g.xc, g.yc, g.zc)
        i = int(np.argmin(np.abs(cs[axis] - value)))
        Bc = np.take(self.cell_B(), i, axis=axis)
        rest = [cs[k] for k in range(3) if k != axis]
        return rest[0], rest[1], Bc

    def pull(self, axis: int, at: float, symmetry: float | None = None) -> float:
        """The force (N) with which everything beyond the plane ``axis`` = ``at`` and everything before it draw each other,
        > 0 for an attraction: Maxwell's stress ∫(B_a² − B_t²)/(2µ₀) dA over the layer of cells that contains the plane (a
        plane on a grid plane: the layer beyond it), the whole box's section, B from the layer's octants.

        This is the exact derivative of the discrete coenergy: −∂W′/∂g when that one layer is stretched by dg at fixed
        currents (test). So it is as good as the grid's own field: another layer of the same gap, or a finer
        grid at the poles' edges (``u_core_problem``'s ``h_edge``), shows its error. The layer must hold neither iron nor
        a magnet (``magnetostatics.bad_input``); a winding may cross it (the force then counts the winding's parts on either side).
        A magnet's own field leaves a spurious force on its own grid (a lone magnet pulls itself; see the module's docstring):
        for a small force between a magnet and something else subtract the pull of the same grid without the other body.

        ``symmetry``: the factor for the whole, by default the problem's (right when the symmetry planes contain ``axis``; a
        plane of symmetry normal to ``axis`` does not double a force: give the factor of the others)."""
        g = self.grid
        cs = (g.x, g.y, g.z)
        if axis not in (0, 1, 2) or not (cs[axis][0] < at < cs[axis][-1]):
            raise _bad(T("a force needs a grid axis and a plane inside the grid"))
        i = int(np.searchsorted(cs[axis], at, side="right")) - 1
        cells = np.take(np.arange(np.prod(g.cell_shape)).reshape(g.cell_shape), i, axis=axis)
        o = (cells.ravel()[:, None] * 8 + np.arange(8)).ravel()
        if np.any(self.prob.mat[o] != 0):
            raise _bad(T("the plane of a force must lie in a layer of air, clear of iron and magnets"))
        B = self._octant_B(o).reshape(-1, 8, 3)
        s = np.mean(2 * B[..., axis] ** 2 - np.sum(B * B, axis=-1), axis=1) / (2 * MU0)
        d = [v for k, v in enumerate((g.dx, g.dy, g.dz)) if k != axis]
        return float(self.prob.symmetry if symmetry is None else symmetry) * float(np.sum(s.reshape(cells.shape) * np.outer(*d)))

    def _dual_B(self):
        """The flux density (T) on every edge's dual face: the edge's flux b̃ over the face's area. Across a body's face that divides the
        edge this is the one flux the discrete field conserves; µH of either half is not (the edge has one H for both)."""
        if getattr(self, "_Bd", None) is None:
            prob, A = self.prob, np.zeros(self.grid.n_edges)
            for E, l in zip(prob._E, prob._l):
                A += np.bincount(E, weights=prob._V8 / l, minlength=A.size)
            self._Bd = self.bt / A
        return self._Bd

    def B_at(self, points, mirror=()):
        """B (T) at ``points`` (…, 3) (m), from the true H of the edges: each component is linear along its own direction
        between the middles of the edges and bilinear across it, then B = µH (+ B_r) with the material at the point. Where
        the neighbouring cell is another material (iron's or a magnet's face) the component along that normal, which jumps
        there, is continued from the point's own side; the tangential ones are continuous. Second order in h where the field is
        smooth; within a cell of an iron edge it is the grid's own first-order field; beside a current sheet (a
        ``Winding`` of thickness 0) the jump is spread over the two cells next to it. A point on a grid plane belongs to the
        cell beyond it.

        **A cell divided by a body's face** (a face off the grid planes; all over a round body). An edge that crosses the
        face has one H for two materials, so µH is right on neither side. There the component is the edge's flux over its
        dual face (``_dual_B``), which is what the normal component has in common on both sides, and in iron the edges that
        run through the air beside it count only by the ratio of the permeabilities. So B_at keeps the discrete field's flux
        through such a cell; the field itself is of first order there: iron that fills half a cell acts on a flux across its
        face as if it filled the whole (its face lies h/2 further out), and which side of a round face a point within h/2 of
        it lies on is the octants' word. An iron ball of µ_r 1000 in a uniform field, 3 B₀ inside: 10–16 % too much in its
        middle at R/h = 10 and 5; in the outermost 1.5 h a median error of 13–19 %, 60 % at 95 of 100 points, up to 1.4 times
        B at the worst ones. Put the planes of iron and of the poles on grid planes, and take no reading from inside a round
        iron body's skin. A round *magnet* of µ_rec 1–1.1 has only the last trouble, the octants' word within h/2 of its side;
        otherwise 1.5 % of B in the median there at R/h = 7.5.

        ``mirror``: the box faces (of ``Magnetostatics``'s ``boundary``) that are symmetry planes: points beyond them are
        answered by the mirror image (φ = 0: the field is normal to the plane; b·n = 0: along it). Other points outside
        the grid are refused (``magnetostatics.outside_grid``): the open space is not extrapolated."""
        prob, g = self.prob, self.grid
        P = np.asarray(points, float)
        if P.shape[-1:] != (3,) or not np.all(np.isfinite(P)):
            raise _bad(T("points are finite triples x, y, z"))
        X = P.reshape(-1, 3).copy()
        sign = np.ones_like(X)
        cs = (g.x, g.y, g.z)
        for f in mirror:
            if f not in _FACES:
                raise _bad(T("a box face is one of x-, x+, y-, y+, z-, z+ and its condition dirichlet or neumann"))
            a, p = "xyz".index(f[0]), cs["xyz".index(f[0])][0 if f[1] == "-" else -1]
            out = X[:, a] < p if f[1] == "-" else X[:, a] > p
            X[out, a] = 2 * p - X[out, a]
            odd = [a] if prob.boundary[f] == "neumann" else [k for k in range(3) if k != a]
            for k in odd:
                sign[out, k] *= -1.0
        for a in range(3):
            if np.any(X[:, a] < cs[a][0]) or np.any(X[:, a] > cs[a][-1]):
                raise coded(ValueError(T("a point lies outside the solved grid")), "magnetostatics.outside_grid")
        idx = [np.clip(np.searchsorted(c, X[:, a], side="right") - 1, 0, c.size - 2) for a, c in enumerate(cs)]
        frac = [(X[:, a] - cs[a][idx[a]]) / (cs[a][idx[a] + 1] - cs[a][idx[a]]) for a in range(3)]
        half = [(q >= 0.5).astype(int) for q in frac]
        mat = prob.mat.reshape(g.cell_shape + (2, 2, 2))
        here = mat[tuple(idx) + tuple(half)]
        flat = mat.reshape(g.cell_shape + (8,))
        whole = np.all(flat == flat[..., :1], axis=-1)            # the cells of one material
        mus = prob.mu_lin.copy()
        if self.nlv is not None:
            mus[prob.nl] = self.nlv[3]
        mus = mus.reshape(mat.shape)
        mu_p, Br_p = mus[tuple(idx) + tuple(half)], np.zeros_like(X)
        for k, (m, Br) in enumerate(zip(prob.magnets, prob._Br_used)):
            Br_p[here == prob._first_magnet + k, m.axis] = Br
        cut = [g.n_ex, g.n_ex + g.n_ey]
        parts, flux = np.split(self.h_true, cut), np.split(self._dual_B(), cut)
        H, by_flux = np.empty_like(X), []
        for a, (arr, dual, shape) in enumerate(zip(parts, flux, (g.ex_shape, g.ey_shape, g.ez_shape))):
            d = (g.dx, g.dy, g.dz)[a]
            mid = (g.xc, g.yc, g.zc)[a]
            arr, dual = arr.reshape(shape), dual.reshape(shape)
            t = [k for k in range(3) if k != a]
            n = d.size

            def at(i, q=slice(None), end=None):
                """The index of the cells ``i`` along ``a`` for the points ``q`` (``end``: the octant, its half along ``a`` and
                across it)."""
                c = tuple(i if k == a else idx[k][q] for k in range(3))
                return c if end is None else c + tuple(end[0] if k == a else end[1 + t.index(k)] for k in range(3))

            def edges():
                """The four edges along ``a`` of a cell: (b, c), their ends across it, and the points' bilinear weights."""
                for b in (0, 1):
                    for c in (0, 1):
                        yield b, c, (frac[t[0]] if b else 1 - frac[t[0]]) * (frac[t[1]] if c else 1 - frac[t[1]])

            def edge(i, b, c, q=slice(None)):
                e = [None] * 3
                e[a], e[t[0]], e[t[1]] = i, idx[t[0]][q] + b, idx[t[1]][q] + c
                return tuple(e)

            def line(i):
                """The component of H in the cells ``i`` along ``a``, bilinear across it."""
                return sum(w * arr[edge(i, b, c)] for b, c, w in edges()) / d[i]

            def flux_line(i, near, q):
                """The component of B in the cells ``i`` of the points ``q`` in their own material, where a cell may hold
                several: an edge that a face divides gives its flux (``_dual_B``), another µH + B_r with the µ of the octant on
                the point's side (``near``), and an edge counts by its own µ over that one where this is less than 1."""
                m = mus[at(i, q, (near, half[t[0]][q], half[t[1]][q]))]
                num, den = 0.0, 0.0
                for b, c, w in edges():
                    o = [at(i, q, (f, b, c)) for f in (0, 1)]     # the two halves of the edge, on the point's side of it
                    e = edge(i, b, c, q)
                    v = np.where(mat[o[0]] != mat[o[1]], dual[e], m * arr[e] / d[i] + Br_p[q, a])
                    w = w[q] * np.minimum(1.0, 0.5 * (mus[o[0]] + mus[o[1]]) / m)
                    num, den = num + w * v, den + w
                return num / den

            def same(i, near):
                """Whether the cells ``i`` along ``a`` (their half facing the point) hold the point's material."""
                q, r = list(idx), list(half)
                q[a], r[a] = np.clip(i, 0, n - 1), near
                return (i >= 0) & (i < n) & (mat[tuple(q) + tuple(r)] == here)

            i = idx[a]
            x = X[:, a]
            s = np.where(x >= mid[i], 1, -1)
            ahead, behind = same(i + s, (s < 0).astype(int)), same(i - s, (s > 0).astype(int)) & same(i, 1 - half[a])
            j = np.where(ahead, i + s, np.where(behind, i - s, i))
            face = np.where(s > 0, cs[a][-1], cs[a][0])           # the box's own faces mirror the field: a ghost cell
            ghost, odd = np.zeros(x.size, dtype=bool), np.ones(x.size)
            for name, end, side in ((_FACES[2 * a], 0, -1), (_FACES[2 * a + 1], n - 1, 1)):
                q = (i == end) & (s == side)
                ghost |= q
                odd[q] = -1.0 if prob.boundary[name] == "neumann" else 1.0
            dx = np.where(ghost, 2 * face - mid[i], mid[j]) - mid[i]
            r = np.where(dx != 0, (x - mid[i]) / np.where(dx != 0, dx, 1.0), 0.0)
            v = line(i)
            H[:, a] = v + (np.where(ghost, odd * v, line(j)) - v) * r
            q = np.flatnonzero(~(whole[at(i)] & whole[at(j)]))
            if q.size:
                v = flux_line(i[q], half[a][q], q)
                vj = flux_line(j[q], np.where(j == i, half[a], j < i)[q].astype(int), q)
                v = v + (np.where(ghost[q], odd[q] * v, vj) - v) * r[q]
                H[q, a] = (v - Br_p[q, a]) / mu_p[q]
                by_flux.append((q, a, v))
        mu = np.full(here.shape, MU0)
        for m in np.unique(here):
            if m:
                q = here == m
                M = prob.materials[m]
                mu[q] = MU0 * M.mu_r if getattr(M, "linear", False) else M.eval(np.sqrt(np.sum(H[q] ** 2, axis=-1)))[1]
        B = mu[:, None] * H + Br_p
        for q, a, v in by_flux:
            B[q, a] = v
        return (sign * B).reshape(P.shape)


# ------------------------------------------------------------------------------------------------------------------
# set-ups: a winding of copper wire, a U-core with coils on its legs

def coil_section(turns: float, wire_d: float, length: float, fill: float, shape: str = "wound", bore=None,
                 R=None, t_C: float = 20.0):
    """The section of a winding of ``turns`` of copper wire of bare diameter ``wire_d`` over the axial ``length`` with
    the copper fill factor ``fill`` (copper area / winding section): thickness t = N πd²/4 / (fill ℓ). The bore's
    half-side p is given (``bore``) or found from the DC resistance ``R`` (standard annealed copper, ρ₂₀ =
    1.7241 µΩ·cm, ``core.data.COPPER_IACS``, at t_C), whose wire length N × (the turn at the mid-offset t/2) fixes it.
    Returns {"p", "t", "R"} (R predicted from the geometry when the bore is given)."""
    from ..data import COPPER_IACS, copper_resistance_ratio
    if not (turns > 0 and wire_d > 0 and length > 0 and 0 < fill <= 0.9069):
        raise _bad(T("a winding needs turns, a wire diameter and a length > 0 and a fill factor in (0, 0.907]"))
    A = math.pi * wire_d ** 2 / 4
    t = turns * A / (fill * length)
    rho = COPPER_IACS["rho20"] * copper_resistance_ratio(t_C)
    k = 2 * math.pi if shape == "wound" else 8.0
    if shape == "circle":
        raise _bad(T("a winding's section from its resistance is for square bores (rect or wound)"))
    if bore is None:
        if R is None or not R > 0:
            raise _bad(T("a winding's bore is given or found from its resistance > 0"))
        p = (R * A / (rho * turns) - k * t / 2) / 8
        if not p > 0:
            raise _bad(T("the resistance is too small for the winding's thickness: no bore"))
        return {"p": p, "t": t, "R": float(R)}
    p = float(bore)
    return {"p": p, "t": t, "R": rho * turns * (8 * p + k * t / 2) / A}


def u_core(width: float, height: float, limb: float, depth: float, yoke: bool = True, gap: float = 0.0):
    """The boxes of a U-core of square limbs (x across, y up, z through its depth): legs [0, limb] and
    [width − limb, width] from y = 0 to ``height``, the bottom bar y ∈ [0, limb]; with ``yoke`` a bar across the top at
    y ∈ [height + gap, height + gap + limb] (``gap`` ≥ 0: the yoke lifted, two gaps in series)."""
    if not (width > 2 * limb > 0 and height > 2 * limb and depth > 0 and gap >= 0):
        raise _bad(T("a U-core needs width > 2 limbs, height > 2 limbs, a depth > 0 and a gap ≥ 0"))
    b = [Box(0, limb, 0, height, 0, depth), Box(width - limb, width, 0, height, 0, depth),
         Box(0, width, 0, limb, 0, depth)]
    if yoke:
        b.append(Box(0, width, height + gap, height + gap + limb, 0, depth))
    return b


def u_core_problem(coils, material, h: float, width: float = 0.15, height: float = 0.13, limb: float = 0.04,
                   depth: float = 0.04, yoke: bool = True, gap: float = 0.0, ext: float = 0.6, growth: float = 1.3,
                   boundary: str = "dirichlet", h_gap=None, h_edge=None):
    """A U-core (``u_core``) of ``material`` with windings on its legs, as a half model on the core's mid-plane
    z = depth/2 (a symmetry plane: b·n = 0 there, ``symmetry`` 2). ``coils``: dicts with "leg" ("left" or "right"),
    "p", "t" (bore half-side and thickness), "span" (y0, y1), "turns", optional "shape" ("wound") and "name". Every
    boundary of iron and windings is a grid plane; the spacing is at most h there and grows by ``growth`` to the box
    ``ext`` beyond the parts, whose faces have the condition ``boundary``; a gap is resolved by at least two cells
    (``h_gap``, default min(h, gap/2)), the cells growing from it by at most ``growth`` per cell.

    ``h_edge``: the spacing at the edges of the pole faces (the legs' sides in x and z), where the field of a gap is
    singular and the default grid does not resolve it: take 0.25 mm at gaps of 0.5–2 mm, g/8 at 5 mm; ``h_gap`` is then at
    most h_edge/2 by default (the cells across the gap matter little). The default (None) keeps the grid as it was. **How wrong the default is** (LD's core 562 11, coil
    562 14 at 1 A; AB3 step E-MAG-B, ``sources/explore_AB3_2026-12-25/emagb_gap_grid.txt``): the pull is 3.5, 4.8, 3.8 and 2.3 % too high
    at gaps of 0.5, 1, 2 and 5 mm with h = 2.5 mm (LD's default) and 6.9, 11.6, 10.2 and 6.6 % with 5 mm; the coil's flux linkage, so
    a gapped inductance, 2.4, 2.3, 1.3 and 0.6 %, with 5 mm 6.3, 6.7, 4.5 and 1.3 %. Against: the limit of refined edges (333.8, 107.0,
    29.9, 5.57 N), within 1 % of two flush poles' closed form (µ₀U²A/2g²)(1 + P g/πA), U the magnetomotive force at mid-pole. With
    h_edge = 0.25 mm the pull is 0.1, 0.4 and 0.3 % high at 0.5, 1 and 2 mm, with g/8 at 5 mm 0.8 %. The stress and −∂W′/∂g of
    the stretched gap agree on every grid, so their agreement says nothing about this error."""
    zc = depth / 2
    xs, ys, zs = [0.0, limb, width - limb, width], [0.0, limb, height], [zc, depth]
    if yoke:
        ys += [height + gap, height + gap + limb]
    wins = []
    for c in coils:
        xc = limb / 2 if c["leg"] == "left" else width - limb / 2
        p, t = c["p"], c["t"]
        if not (p >= limb / 2 and t > 0):
            raise _bad(T("a winding on a leg needs a bore at least the leg's half-side and a thickness > 0"))
        xs += [xc - p, xc + p, xc - p - t, xc + p + t]
        zs += [zc + p, zc + p + t]
        ys += list(c["span"])
        wins.append(Winding(1, (xc, zc), tuple(c["span"]), (p, p), t, c["turns"], shape=c.get("shape", "wound"),
                            name=c.get("name", "")))
    refine = []
    if yoke and gap > 0:
        refine.append(((height, height + gap), h_gap or (min(h, gap / 2) if h_edge is None else min(h, gap / 2, h_edge / 2))))
    ex, ez = [], []
    if h_edge is not None:
        ex = [((x, x), h_edge) for x in (0.0, limb, width - limb, width)]
        ez = [((z, z), h_edge) for z in (0.0, depth)]
    gx = axis(xs, h, min(xs) - ext, max(xs) + ext, growth, refine=ex)
    gy = axis(ys, h, min(ys) - ext, max(ys) + ext, growth, refine=refine)
    gz = axis(zs + [zc - (max(zs) - zc)], h, zc - ext, max(zs) + ext, growth, refine=ez)
    gz = gz[gz >= zc - 1e-12 * max(1.0, abs(zc))]
    grid = Grid(gx, gy, gz)
    iron = [(b, material) for b in u_core(width, height, limb, depth, yoke, gap)] if material is not None else []
    bnd = {f: boundary for f in _FACES}
    bnd["z-"] = "neumann"
    return Magnetostatics(grid, iron=iron, sources=wins, boundary=bnd, symmetry=2.0)


def leakage(L, turns):
    """The leakage inductances of two coupled windings referred by their turns ratio a = N1/N2 (the T-equivalent with
    an ideal transformer of ratio a): L_σ1 = L11 − a|M|, L_σ2 = L22 − |M|/a, the magnetising inductance a|M| on side 1,
    and the coupling |M|/√(L11 L22) *of this matrix*. A circuit that keeps L_σ1, L_σ2 from here but takes its
    magnetising inductance from elsewhere (LD's core: the 1-D model, review R-E4b L1, L4) has its own coupling:
    ``coupling(L_σ1, L_σ2, L_m1, turns)`` with its L_m1, at its operating point."""
    L = np.asarray(L, float)
    a = turns[0] / turns[1]
    M = abs(L[0, 1])                 # the windings' senses: the sign of M is the choice of terminals
    return {"Ls1": L[0, 0] - a * M, "Ls2": L[1, 1] - M / a, "Lm1": a * M, "k": M / math.sqrt(L[0, 0] * L[1, 1])}


def coupling(Ls1: float, Ls2: float, Lm1: float, turns) -> float:
    """The coupling coefficient of the T-equivalent (leakages L_σ1, L_σ2, the magnetising inductance L_m1 on side 1,
    the ratio a = N1/N2): L11 = L_σ1 + L_m1, L22 = L_σ2 + L_m1/a², M = L_m1/a, so k = L_m1/√((L_σ1 + L_m1)(a²L_σ2 +
    L_m1)) — the inverse of ``leakage``."""
    a = turns[0] / turns[1]
    return Lm1 / math.sqrt((Ls1 + Lm1) * (a * a * Ls2 + Lm1))


# ------------------------------------------------------------------------------------------------------------------
# closed forms (the checks)

def nagaoka(diameter_over_length: float) -> float:
    """Nagaoka's coefficient k_N of a current-sheet solenoid (Lorenz's formula): with k² = d²/(d² + ℓ²),
    k_N = (4/(3π k')) [ (k'²/k²)(K(k) − E(k)) + E(k) − k ], k' = √(1 − k²); L = k_N µ₀ N² π a²/ℓ."""
    from scipy.special import ellipe, ellipk
    q = float(diameter_over_length)
    m = q * q / (1.0 + q * q)
    k = math.sqrt(m)
    kp = math.sqrt(1.0 - m)
    K, E = float(ellipk(m)), float(ellipe(m))
    return 4.0 / (3.0 * math.pi * kp) * ((kp * kp / m) * (K - E) + E - k)


def lorenz_solenoid(a: float, length: float, N: float) -> float:
    """The inductance (H) of a current-sheet solenoid of radius a, length ℓ and N turns: k_N µ₀ N² π a²/ℓ."""
    return nagaoka(2 * a / length) * MU0 * N * N * math.pi * a * a / length


def maxwell_loops(a: float, b: float, d: float) -> float:
    """The mutual inductance (H) of coaxial circles of radii a, b at axial distance d (Maxwell):
    M = µ₀ √(ab) [(2/k − k) K(k) − (2/k) E(k)], k² = 4ab/((a + b)² + d²)."""
    from scipy.special import ellipe, ellipk
    m = 4 * a * b / ((a + b) ** 2 + d * d)
    k = math.sqrt(m)
    return MU0 * math.sqrt(a * b) * ((2 / k - k) * float(ellipk(m)) - (2 / k) * float(ellipe(m)))


def _par_seg(l: float, d):
    """Mutual inductance of two equal parallel straight filaments of length l, side by side at distance d (Grover):
    (µ₀/2π) [l asinh(l/d) − √(l² + d²) + d]."""
    d = np.asarray(d, float)
    return MU0 / (2 * math.pi) * (l * np.arcsinh(l / d) - np.sqrt(l * l + d * d) + d)


def square_loops(s: float, d) -> float:
    """The mutual inductance (H) of two coaxial square loops of half-side s at axial distance d (Neumann's formula over
    the parallel sides: 4 [M_par(d) − M_par(√(d² + 4s²))])."""
    d = np.asarray(d, float)
    return 4.0 * (_par_seg(2 * s, d) - _par_seg(2 * s, np.sqrt(d * d + 4 * s * s)))


def square_sheet_solenoid(s: float, length: float, N: float) -> float:
    """The inductance (H) of a current sheet of square turns (half-side s, axial length ℓ, N turns uniformly):
    (N/ℓ)² ∫∫ M_sq(|z − z'|) dz dz' = 2 (N/ℓ)² ∫₀^ℓ (ℓ − u) M_sq(u) du (the integrable log singularity at u = 0 by
    adaptive quadrature)."""
    from scipy.integrate import quad
    f = lambda u: (length - u) * float(square_loops(s, u))
    val, err = quad(f, 0.0, length, limit=400, epsabs=0.0, epsrel=1e-13)
    return 2.0 * (N / length) ** 2 * val


def _G(w, d):
    """The double antiderivative of 1/√(w² + d²): w asinh(w/d) − √(w² + d²)."""
    return w * np.arcsinh(w / d) - np.sqrt(w * w + d * d)


def square_loops_general(s1: float, s2: float, u) -> float:
    """The mutual inductance (H) of coaxial square loops of half-sides s1, s2 (parallel sides) at axial distance u:
    (µ₀/4π) 4 [I(|s1 − s2|) − I(s1 + s2)], I(e) = 2G(s1 + s2) − 2G(s1 − s2) at the distance d = √(e² + u²) of the
    parallel sides (Neumann's formula for centred parallel straight filaments; perpendicular sides do not couple)."""
    u = np.asarray(u, float)

    def I(e):
        d = np.sqrt(e * e + u * u)
        return 2 * _G(s1 + s2, d) - 2 * _G(s1 - s2, d)
    return MU0 / (4 * math.pi) * 4 * (I(abs(s1 - s2)) - I(s1 + s2))


def _square_axial(s1: float, s2: float, span1, span2) -> float:
    """∫_{span1} ∫_{span2} M_sq(s1, s2, z₂ − z₁) dz₁ dz₂ = ∫ w(u) M_sq(s1, s2, |u|) du, w(u) the length of the z₁ in
    span1 with z₁ + u in span2 (a trapezoid); adaptive quadrature between its corners, u = 0 (the logarithmic end when
    the spans overlap and s1 = s2) and ±|s1 − s2|, ±10|s1 − s2| (where M_sq bends)."""
    from scipy.integrate import quad
    a0, a1 = (float(v) for v in span1)
    b0, b1 = (float(v) for v in span2)
    lo, hi = b0 - a1, b1 - a0
    e = abs(s1 - s2)
    same = a0 == b0 and a1 == b1

    def f(u):
        return (min(a1, b1 - u) - max(a0, b0 - u)) * float(square_loops_general(s1, s2, abs(u)))
    if same:                                       # symmetric in u: twice the half [0, ℓ]
        lo = 0.0
    cuts = sorted({lo, hi} | {c for c in (b0 - a0, b1 - a1, 0.0, e, -e, 10 * e, -10 * e) if lo < c < hi})
    val = sum(quad(f, c0, c1, limit=400, epsabs=0.0, epsrel=1e-12)[0] for c0, c1 in zip(cuts[:-1], cuts[1:]))
    return 2.0 * val if same else val


def square_mutual(p1: float, t1: float, span1, N1: float, p2: float, t2: float, span2, N2: float,
                  n: int = 12) -> float:
    """The mutual inductance (H) of two coaxial windings of square turns with sharp corners (parallel sides): winding
    k has half-sides p_k + d, 0 ≤ d ≤ t_k (t_k > 0), the axial range ``span_k`` and N_k turns at a uniform current
    density. Neumann's formula: N₁N₂/(t₁ℓ₁t₂ℓ₂) ∫∫ dd₁ dd₂ ∫∫ dz₁ dz₂ M_sq(p₁ + d₁, p₂ + d₂, z₂ − z₁). The offsets by
    Gauss–Legendre with n points, the inner one split where p₂ + d₂ = p₁ + d₁ (the logarithmic kink of overlapping
    windings: two panels make the rule converge geometrically), the axial integral by ``_square_axial``. With the same
    winding twice it is the winding's self-inductance (``square_coil``)."""
    x, w = np.polynomial.legendre.leggauss(n)

    def gl(a, b):
        return a + (b - a) * 0.5 * (x + 1), (b - a) * 0.5 * w
    if not (t1 > 0 and t2 > 0 and span1[1] > span1[0] and span2[1] > span2[0]):
        raise _bad(T("a winding needs an axis, a span of positive length, a bore > 0, a thickness ≥ 0 and turns > 0"))
    tot = 0.0
    for d1, w1 in zip(*gl(0.0, t1)):
        k = p1 + d1 - p2                            # the kink: p₂ + d₂ = p₁ + d₁
        panels = [(0.0, k), (k, t2)] if 0.0 < k < t2 else [(0.0, t2)]
        for a, b in panels:
            for d2, w2 in zip(*gl(a, b)):
                tot += w1 * w2 * _square_axial(p1 + d1, p2 + d2, span1, span2)
    return N1 * N2 / (t1 * (span1[1] - span1[0]) * t2 * (span2[1] - span2[0])) * tot


def square_coil(p: float, thickness: float, length: float, N: float, n: int = 12) -> float:
    """The inductance (H) of a winding of square turns with sharp corners (half-sides p + d, 0 ≤ d ≤ thickness, axial
    length ℓ, N turns, uniform current density), by Neumann's formula: (N/(tℓ))² ∫∫ dd₁dd₂ 2∫₀^ℓ (ℓ − u) M(u) du
    (``square_mutual`` of the winding with itself: the inner offset integral split at d₂ = d₁, the logarithmic kink,
    so the Gauss rule converges geometrically in n: LD's 562 15 to 1e-8 at n = 8)."""
    return square_mutual(p, thickness, (0.0, length), N, p, thickness, (0.0, length), N, n=n)


def toroid(mu_r: float, N: float, h: float, a: float, b: float) -> float:
    """The inductance (H) of N turns on a ring of rectangular section (radii a, b, height h) of linear µr:
    µ₀µr N² h ln(b/a)/(2π)."""
    return MU0 * mu_r * N * N * h * math.log(b / a) / (2 * math.pi)


def sphere_in_field(mu_r: float, H0: float) -> dict:
    """A sphere of linear µr in a uniform field H₀: inside H = 3H₀/(µr + 2), B = µ₀µr H (uniform); outside the field of
    a dipole m = 4πR³ (µr − 1)/(µr + 2) H₀."""
    Hin = 3.0 * H0 / (mu_r + 2.0)
    return {"H_in": Hin, "B_in": MU0 * mu_r * Hin, "m_over_R3": 4 * math.pi * (mu_r - 1) / (mu_r + 2) * H0}


def gapped_core(N: float, area: float, path: float, gap: float, mu_r: float) -> float:
    """The magnetic circuit of a core of section A, iron path l and one gap g: L = N² / (l/(µ₀µr A) + g/(µ₀ A))
    (no leakage, no fringing: a real gapped core's fringing makes L larger)."""
    return N * N / (path / (MU0 * mu_r * area) + gap / (MU0 * area))


def bracket(L_dirichlet, L_neumann):
    """The open-space estimate from the permeable (φ = 0) and the superconducting (b·n = 0) box: (L_D + 2L_N)/3, and
    the bracket's half-width (L_D − L_N)/2. The 2 : 1 weight is exact for a dipole's far field in a sphere (its images
    err by +2δ and −δ); for a box it is not verified (review R-E4b N4: for 562 15 in air the ratio of the two boxes'
    errors came out 1.28, 0.74, −0.29 for boxes 0.3, 0.6, 1.2 m beyond the parts), so the half-width bounds the box's
    error only. The graded far grid's own error (``axis``: its floor, measured by a solve with a smaller growth) is
    apart and is reported beside it."""
    L_dirichlet, L_neumann = np.asarray(L_dirichlet, float), np.asarray(L_neumann, float)
    return (L_dirichlet + 2 * L_neumann) / 3.0, 0.5 * np.abs(L_dirichlet - L_neumann)
