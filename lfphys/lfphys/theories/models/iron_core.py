# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""A hysteretic laminated iron core: the energy-based (dry-friction) hysteresis model fitted to LD Didactic's published
loop of the U-core 562 11, the laminations' eddy currents, and the core as a transformer's state (EX4 design
``sources/explore_EX4_2026-12-07_design.md`` §2.1, §2.7, §7 item 2; step E-K).

**Why not the classic Jiles–Atherton equations.** The design named the Jiles–Atherton model (J. Magn. Magn. Mater. 61,
48 (1986); its full text could not be obtained, so nothing is taken from it). Its known defects are those this bench
would show: its minor loops do not close and can have negative slopes (Carpenter, IEEE Trans. Magn. 27, 4404 (1991):
direct solutions give «negative slopes, which is a nonphysical behavior», quoted from the abstract's record at OSTI),
and its energy balance «is actually closer to a balance of coenergies, thereby depriving the resulting JA phenomenology
of physical meaning» (Zirka, Moroz, Harrison & Chwastek, J. Appl. Phys. 112, 043916 (2012), abstract). The model used
here keeps Jiles and Atherton's physical picture — domain walls pinned by defects, a pinning force that opposes their
motion, an anhysteretic curve reached without pinning — but writes the pinning literally as a dry friction (Bergqvist,
Physica B 233, 342 (1997); Henrotte & Hameyer, IEEE Trans. Magn. 42, 899 (2006); François-Lavet, Henrotte, Stainier,
Noels & Geuzaine, J. Comput. Appl. Math. 246, 243 (2013), author's postprint read: its eqs. (6)–(9), (19)–(23)). With it
the stored energy and the dissipated energy «are known at all times, and not solely after the completion of closed
hysteresis loops» (François-Lavet et al., abstract), the dissipation is ≥ 0 on every path, and minor loops close after
one cycle (each cell is a play operator: the model wipes out its history between a pair of extrema). The classic
equations' behaviour on this core is computed beside it (``sources/explore_EX4_2026-12-07/ek_ja_compare.py`` and
its ``.txt``: fitted to the same loop, their minor loops drift by 0.185 T over about eight cycles), not used.

**The model** (scalar, along the core's mean path). B = µ₀H + J, the polarisation J = Σ_k J_k of K cells. Cell k has
a pinning field κ_k ≥ 0 and its own anhysteretic law J_k = J_s,k L(h_k/a_k) with Langevin's function L(x) = coth x −
1/x (the anhysteretic of Jiles and Atherton); h_k, the cell's reversible field, moves only when the applied field
pulls it by more than κ_k (dry friction): h_k = clip(h_k,prev, H − κ_k, H + κ_k) for a monotone change of H from the
previous state — exact for any monotone path, so the update is made once per accepted time step. The energy density
(J/m³) is w = µ₀H²/2 + Σ_k u_k, u_k = ∫ h_k dJ_k = J_s,k a_k (x L(x) − ln(sinh x/x)), x = h_k/a_k; the dissipated
density in a step Σ_k κ_k |ΔJ_k|; so H dB = dw + Σ κ_k |dJ_k| holds exactly (François-Lavet et al. eqs. (7)–(9)).
κ_k = 0 cells are reversible. The flux-driven circuit needs H(B): B(H) is strictly increasing (slope ≥ µ₀), so H(B) is
found by Newton's method kept inside a bracket that the slope bound gives, for any number of points at once.

**The fit** (``fit_cells``). LD's loop (instruction sheet 562 11, the figure «Hysteresis curve of the U core with
yoke», read from its vector outlines with the outlines densified (``ek_core_loop_dense.py``), to 3.4 A/m and
0.0042 T: the descending and ascending branches and the initial curve, ``LD_LOOP``) is fitted with κ on a grid of 5
A/m (0 and 50 … 595 A/m) and a_k on a grid of factors of two (10 … 1280 A/m), below κ = 50 A/m a uniform density of
pinning fields (``RAYLEIGH``: Rayleigh's law at small amplitudes, review R-E4a K1), the J_s of every (κ, a) pair and
of every uniform block by non-negative least squares on B at the digitised H, each point weighted by its distance from
the model curve in units of the digitisation's resolution (iterated four times); the loop's tips at ±H_m, the mean of
the four branches' end fields. The fitted model is a fitted model: its residuals per branch are stated (``LD_FIT``),
its minor loops are its prediction (the sheet prints only the major loop), and so is its small-amplitude loss:
Rayleigh's (4/3)νĤ³ with ν from its own initial curve, an assumed uniform density whose amplitude the loop fixes only
to about ±50 % (``LD_FIT["rayleigh"]``).

**The eddy currents.** A lamination of thickness d and conductivity σ in a uniform flux density B(t) dissipates
σd²(dB/dt)²/12 per unit volume (the classical lamination formula; for a sine P = π²σd²f²B̂²/6), which is a shorted
one-turn winding of resistance R_e = 12A/(σd²l_e) on the core (``IronCore.R_eddy``): any waveform, the energy in the
ledger. It holds while the lamination is thin against the skin depth; the exact factor for a linear lamination,
(3/X)(sinh X − sin X)/(cosh X − cos X) with X = d/δ (``eddy_skin_factor``), states how far it holds at a frequency.

**In the circuit** (``IronTransformer``: windings on the core as ``circuit_devices.Transformer``, the eddy winding an
internal unknown). The core's mmf F(Φ) = H(Φ/A)·l_e is a function of the flux given the cells' state at the last
accepted step; the state advances when a step is accepted (``commit``), which returns the step's hysteresis energy for
the ledger. ``theories.approx.circuits.Transient`` commits the state at the start and after every accepted step
(``commits_states``); its periodic steady state continues the state from period to period with ``method="run"``
(``snapshot``/``restore``; shooting is refused for a hysteretic core, ``circuit.periodic_held_state``: the cells'
history is not among its unknowns). ``IronCoreElement`` carries the calls. The committed hysteresis energy depends on
the run's tolerance, because each accepted step is taken as one monotone move of H (review R-E4a S2; 500 turns
through 100 Ω at 230 V peak, 50 Hz, 0.1 s from the demagnetised core, against reltol 1e-7: −2.0·10⁻⁴ at reltol 1e-5,
−1.1·10⁻³ at 1e-4, −8.3·10⁻³ at 1e-3), and the run's ledger does not show this part (the commit's energy is
consistent with its own state): a world that shows the core's loss per cycle runs at reltol ≤ 1e-5 (2·10⁻⁴) or states
the loss's accuracy.

**An electromagnet** (``GappedCore``; AB3 S29, step E-MAG-B, design ``sources/explore_AB3_2026-12-25_design.md`` §4.3). The core
closed by its yoke over two equal air gaps, H l_e + 2 g B/µ₀ = N I, with the iron's state followed along any path of the current
and of the gap; the yoke's pull k B²A/µ₀ of the two faces together, k(g, B) the fringing's and the leakage's share, from the 3-D
solver (``LD_GAP_PULL``, made by ``sources/explore_AB3_2026-12-25/emagb_gap_factor.py``).

**For the 3-D field** (``core.em.magnetostatics``; step E-B). ``ld_winding`` makes one of LD's coils a winding under
the assumptions ``LD_WINDING`` (the winding's own dimensions are not printed), ``ld_field_problem`` the U-core with its
windings as a 3-D magnetostatic problem with the fitted model's initial curve as an isotropic single-valued law.
"""

from __future__ import annotations

import functools
import math
from dataclasses import dataclass
from fractions import Fraction

import numpy as np
from scipy import constants as sc
from scipy.optimize import brentq, nnls

from lfphys.codes import coded
from lfphys.i18n import T, join
from lfphys.theories.models.circuit_devices import DeviceElement, Transformer

ABOUT = {
    "layer": "theories", "kind": "model",
    "title": T("A hysteretic laminated iron core: energy-based hysteresis fitted to a published loop, eddy currents"),
    "statement": T("The magnetisation of a laminated iron core as the energy-based (dry-friction pinning) hysteresis "
                   "model: cells with a pinning field and a Langevin anhysteretic each, the stored and the dissipated "
                   "energy known at every step, minor loops closed; fitted to the major loop and initial curve that LD "
                   "Didactic prints for its U-core 562 11; the laminations' classical eddy-current loss as a shorted "
                   "winding; the core as a transformer's state for the circuit solver; the core closed by its yoke over two "
                   "air gaps as an electromagnet (GappedCore), its pull with the factor for leakage and fringing that a "
                   "3-D solution gives."),
    "validity": T("uniform flux density along a mean path (H = N·i/l_e), no leakage and no corner effects (but the pull across "
                  "gaps: GappedCore's factor from the 3-D solver); the loop "
                  "taken as quasi-static (its measuring frequency is not printed); within the drawn loop (|B| ≤ 0.99 "
                  "T): fitted, beyond it extrapolated by the fitted Langevin cells (at 10 kA/m 1.73 T, 2–6 % below "
                  "typical 0.50 mm grades); minor loops are the model's prediction; below 50 A/m a uniform density of "
                  "pinning fields is assumed (Rayleigh's law, its coefficient fitted, within 9 % from 0.5 to 40 A/m), "
                  "lossless below 0.12 A/m (B̂ 0.2 mT); the laminations' thickness (0.5 mm) and resistivity "
                  "(30 µΩ·cm) are assumptions, the classical eddy formula holds while the lamination is thin "
                  "against the skin depth (its exact linear factor is given); scalar (one direction), no temperature "
                  "dependence, no excess loss"),
    "basis": ["François-Lavet, Henrotte, Stainier, Noels & Geuzaine, J. Comput. Appl. Math. 246, 243 (2013), eqs. "
              "(6)–(9), (19)–(23) (author's postprint)",
              "Bergqvist, Physica B 233, 342 (1997) (dry-friction pinning)",
              "Lord Rayleigh, Phil. Mag. (5) 23, 225 (1887) (the law of feeble fields)",
              "Jiles & Atherton, J. Magn. Magn. Mater. 61, 48 (1986) (pinning picture, Langevin anhysteretic; full "
              "text not obtained)",
              "Zirka, Moroz, Harrison & Chwastek, J. Appl. Phys. 112, 043916 (2012) (the classic model's energy "
              "balance)",
              "Carpenter, IEEE Trans. Magn. 27, 4404 (1991) (the classic model's minor loops)",
              T("LD Didactic: instruction sheet 562 11 «U core with yoke» (06/05-W97-Sel) and the shop pages of 562 11, "
                "562 13, 562 14, 562 15, 562 18"),
              T("Cogent Power: Electrical Steel Non Oriented Fully Processed (the resistivity of 0.50 mm grades)")],
    "conflicts": [T("the classic Jiles–Atherton equations: on the same loop their minor loops do not close and their "
                    "energy balance is not that of a state function (this model's dissipation is ≥ 0 on every path)"),
                  T("lfphys.theories.models.circuit_devices.FerriteCore: a single-valued mean curve with the loss "
                    "from the iGSE afterwards; here the loop itself is the state and its loss is in the ledger"),
                  T("a real core: the flux crowds at the corners and the joints of the yoke, the laminations' "
                    "insulation and stacking factor, the excess (domain-wall) eddy loss and the temperature "
                    "dependence are not modelled; LD's printed «approx. 2200 at H = 120 A/m» disagrees with its own "
                    "curve (2539)"),
                  T("the 3-D solver of the same frame (GappedCore): with the centre line's path, which returns LD's loop from its "
                    "curve, the circuit's pull lies 1–7 % under the solver's at gaps of 0.5–5 mm and 8–18 % under it "
                    "at 0.1 mm; the path length is not printed: a band of the pull (GappedCore.pull_band) and a wider one of "
                    "the current at which the yoke falls (GappedCore.release_band)")],
}

MU0 = sc.mu_0
_EPS = np.finfo(float).eps


def _bad(msg, **kw):
    return coded(ValueError(msg), "device.bad_parameter", **kw)


# ------------------------------------------------------------------------------------------------------------------
# Langevin's function

def _coth_series(nterms: int = 22):
    """The coefficients c_n of x coth x = Σ_n c_n x^{2n}: c_n = 2^{2n} B_{2n}/(2n)! (Bernoulli numbers, exact)."""
    m = 2 * nterms
    A = [Fraction(0)] * (m + 1)
    B = []
    for j in range(m + 1):                     # Akiyama–Tanigawa: B_j with B_1 = +1/2
        A[j] = Fraction(1, j + 1)
        for i in range(j, 0, -1):
            A[i - 1] = i * (A[i - 1] - A[i])
        B.append(A[0])
    return [float(Fraction(2) ** (2 * n) * B[2 * n] / math.factorial(2 * n)) for n in range(nterms)]


_C = np.array(_coth_series())
_X_SERIES = 0.5           # below |x| = 0.5 the series (12 terms, ratio (x/π)² ≈ 0.025 per term), above the closed forms
_NS = 12
_POW = np.arange(_NS, dtype=float)
_n = np.arange(1, _NS + 1)
#: columns: L/x, L', G/x² as polynomials in x² (coefficients of x^{2(n−1)}, n = 1 … 12)
_SER = np.stack([_C[1:_NS + 1], (2 * _n - 1) * _C[1:_NS + 1], _C[1:_NS + 1] / (2 * _n)], axis=1)


def langevin(x):
    """L(x) = coth x − 1/x, its derivative L'(x) and its integral G(x) = ∫₀^x L = ln(sinh x / x), for an array x.

    Below |x| = 0.5 from the Taylor series of x coth x (Bernoulli numbers, 12 terms: the omitted ones are below 10⁻¹⁹
    relative), above it from the closed forms written with e^(−2|x|) (no overflow; their cancellation costs at most a
    factor of 13 in rounding, at |x| = 0.5)."""
    x = np.asarray(x, float)
    ax = np.abs(x)
    small = ax < _X_SERIES
    x2 = np.where(small, x * x, 0.0)
    P = (x2[..., None] ** _POW) @ _SER
    xl = np.where(small, 1.0, ax)
    e = np.exp(-2.0 * xl)
    sg = np.where(x < 0, -1.0, 1.0)
    Ll = sg * ((1.0 + e) / (1.0 - e) - 1.0 / xl)
    dLl = 1.0 / (xl * xl) - 4.0 * e / ((1.0 - e) ** 2)
    Gl = xl + np.log1p(-e) - np.log(2.0 * xl)
    return (np.where(small, x * P[..., 0], Ll), np.where(small, P[..., 1], dLl),
            np.where(small, x2 * P[..., 2], Gl))


_SER_ROWS = tuple(tuple(float(v) for v in row) for row in _SER[::-1])
_SER_ROWS2 = tuple(row[:2] for row in _SER_ROWS)


def _langevin1(x: float):
    """``langevin`` for one float (the same formulas, Horner's scheme in x²; within a few ulps of the array path)."""
    ax = abs(x)
    if ax < _X_SERIES:
        x2 = x * x
        p = d = g = 0.0
        for c0, c1, c2 in _SER_ROWS:
            p = p * x2 + c0
            d = d * x2 + c1
            g = g * x2 + c2
        return x * p, d, x2 * g
    e = math.exp(-2.0 * ax)
    L = (1.0 + e) / (1.0 - e) - 1.0 / ax
    return (-L if x < 0 else L), 1.0 / (ax * ax) - 4.0 * e / ((1.0 - e) ** 2), ax + math.log1p(-e) - math.log(2.0 * ax)


def _langevin_ld1(x: float):
    """(L, L') of ``_langevin1`` without the integral G (the same operations, so the same bits): the circuit's
    evaluations need only these, and the logarithms of G cost a third of the time."""
    ax = abs(x)
    if ax < _X_SERIES:
        x2 = x * x
        p = d = 0.0
        for c0, c1 in _SER_ROWS2:
            p = p * x2 + c0
            d = d * x2 + c1
        return x * p, d
    e = math.exp(-2.0 * ax)
    L = (1.0 + e) / (1.0 - e) - 1.0 / ax
    return (-L if x < 0 else L), 1.0 / (ax * ax) - 4.0 * e / ((1.0 - e) ** 2)


# ------------------------------------------------------------------------------------------------------------------
# the energy-based hysteresis model

class PinningHysteresis:
    """K cells, each with a pinning field κ_k (A/m, ≥ 0), an anhysteretic field scale a_k (A/m, > 0) and a saturation
    polarisation J_s,k (T, > 0): J_k = J_s,k L(h_k/a_k), the cell's field h_k moved by dry friction (module docstring).

    States are arrays of the cells' fields h with a last axis of length K; fields and flux densities may have any
    leading shape (many points at once: a field solver's elements). Nothing is kept here: the caller owns the state."""

    def __init__(self, kappa, a, Js, title=None):
        self.kappa = np.asarray(kappa, float).ravel()
        self.a = np.asarray(a, float).ravel()
        self.Js = np.asarray(Js, float).ravel()
        K = self.kappa.size
        if K < 1 or self.a.size != K or self.Js.size != K or np.any(self.kappa < 0) or np.any(~(self.a > 0)) \
                or np.any(~(self.Js > 0)) or not np.all(np.isfinite(self.kappa)):
            raise _bad(T("a hysteresis model needs cells with pinning fields ≥ 0, anhysteretic scales > 0 and "
                         "saturation polarisations > 0, as many of each"))
        self.title = title
        self.reversible = self.kappa == 0.0
        self.J_sat = float(self.Js.sum())
        self._cells = tuple(zip(self.kappa.tolist(), self.a.tolist(), self.Js.tolist(), self.reversible.tolist()))

    @property
    def K(self) -> int:
        return self.kappa.size

    def demagnetised(self, shape=()) -> np.ndarray:
        """The state of a demagnetised core (every cell's field 0) at points of the given shape."""
        return np.zeros(np.empty(shape, dtype=bool).shape + (self.K,))

    def update(self, H, h):
        """The cells' fields after the applied field moves monotonically from the state h to H (exact)."""
        H = np.asarray(H, float)[..., None]
        return np.clip(np.asarray(h, float), H - self.kappa, H + self.kappa)

    def _B(self, H, h_prev):
        """B, dB/dH (the cells that move: those the field drags, and the reversible ones) and the new fields."""
        hn = self.update(H, h_prev)
        L, dL, _ = langevin(hn / self.a)
        moving = (hn != h_prev) | self.reversible
        B = MU0 * np.asarray(H, float) + np.sum(self.Js * L, axis=-1)
        dB = MU0 + np.sum(np.where(moving, self.Js * dL / self.a, 0.0), axis=-1)
        return B, dB, hn

    def _B1(self, H: float, h, Lh):
        """``_B`` for one point (pure Python over the cells: a circuit's core is one point, and numpy's call overhead
        on K-element arrays costs ten times more); ``Lh`` the cells' (L, L') at the state h, so that only the cells
        the field drags are evaluated; within a few ulps of the array path (tests)."""
        B = MU0 * H
        dB = MU0
        hn = []
        for (kap, a, js, rev), hp, (Lp, dLp) in zip(self._cells, h, Lh):
            lo, hi = H - kap, H + kap
            v = lo if hp < lo else (hi if hp > hi else hp)
            hn.append(v)
            if v == hp:
                L, dL = Lp, dLp
            else:
                L, dL = _langevin_ld1(v / a)
            B += js * L
            if rev or v != hp:
                dB += js * dL / a
        return B, dB, hn

    def state_cache(self, h):
        """The cells' (L, L') at a state h (one point): ``_H_of_B1``'s cache, kept by a core between its commits."""
        return [_langevin_ld1(float(v) / c[1]) for v, c in zip(h, self._cells)]

    def _H_of_B1(self, B: float, h, H: float, maxit: int = 200, Lh=None):
        """``H_of_B`` for one point (the same iteration as the array path)."""
        hl = [float(v) for v in h]
        Lh = self.state_cache(hl) if Lh is None else Lh
        Bm, dB, hn = self._B1(H, hl, Lh)
        g = Bm - B
        tolB = 8 * _EPS * (abs(B) + self.J_sat)
        lo, hi = (H - g / MU0, H) if g > 0 else (H, H - g / MU0)
        it = 0
        while abs(g) > tolB and hi - lo > 4 * _EPS * (abs(H) + 1.0):
            it += 1
            if it > maxit:
                raise coded(RuntimeError(T("the inverse hysteresis model did not converge (largest residual {r:.3g} "
                                           "T)", r=abs(g))), "hysteresis.no_convergence")
            Hn = H - g / dB
            if not lo < Hn < hi:
                Hn = 0.5 * (lo + hi)
            Bm, dB, hn = self._B1(Hn, hl, Lh)
            H, g = Hn, Bm - B
            if g < 0:
                lo = H
            elif g > 0:
                hi = H
        return H, 1.0 / dB, np.array(hn)

    def B_of_H(self, H, h):
        """(B, dB/dH, new state) for the applied field H from the state h (the forward model)."""
        return self._B(H, np.asarray(h, float))

    def H_of_B(self, B, h, H0=None, maxit: int = 200):
        """(H, dH/dB, new state) for the flux density B from the state h (the inverse model, for flux-driven circuits).

        B(H) is strictly increasing with slope ≥ µ₀ (and piecewise smooth: a cell starts to move at a kink), so the
        root lies within |B(H₀) − B|/µ₀ of any H₀: Newton's step from H₀ (default 0, or the state's own field) is taken
        when it stays inside that bracket, else the bracket is halved; converged when the residual in B is within a few
        ulps of the flux densities involved or the bracket is a few ulps wide. dH/dB is the slope at the root with the
        moving cells (at the state's own point: the reversible slope, the incremental permeability of a small signal)."""
        B = np.asarray(B, float)
        h = np.asarray(h, float)
        if B.ndim == 0 and h.ndim == 1 and (H0 is None or np.ndim(H0) == 0):
            return self._H_of_B1(float(B), h, 0.0 if H0 is None else float(H0), maxit)
        shape = np.broadcast_shapes(B.shape, h.shape[:-1])
        B = np.broadcast_to(B, shape).astype(float)
        h = np.broadcast_to(h, shape + (self.K,))
        H = np.zeros(shape) if H0 is None else np.broadcast_to(np.asarray(H0, float), shape).astype(float)
        Bm, dB, hn = self._B(H, h)
        g = Bm - B
        tolB = 8 * _EPS * (np.abs(B) + self.J_sat)
        lo = np.where(g > 0, H - g / MU0, H)
        hi = np.where(g > 0, H, H - g / MU0)
        done = np.abs(g) <= tolB
        for _ in range(maxit):
            if np.all(done):
                break
            Hn = H - g / dB
            inside = (Hn > lo) & (Hn < hi)
            Hn = np.where(inside, Hn, 0.5 * (lo + hi))
            Hn = np.where(done, H, Hn)
            Bm2, dB2, hn2 = self._B(Hn, h)
            g2 = Bm2 - B
            lo = np.where(~done & (g2 < 0), Hn, lo)
            hi = np.where(~done & (g2 > 0), Hn, hi)
            H, g, dB, hn = Hn, np.where(done, g, g2), np.where(done, dB, dB2), np.where(done[..., None], hn, hn2)
            done = done | (np.abs(g) <= tolB) | (hi - lo <= 4 * _EPS * (np.abs(H) + 1.0))
        if not np.all(done):
            raise coded(RuntimeError(T("the inverse hysteresis model did not converge (largest residual {r:.3g} T)",
                                       r=float(np.max(np.abs(g))))), "hysteresis.no_convergence")
        if H.ndim == 0:
            return float(H), float(1.0 / dB), hn
        return H, 1.0 / dB, hn

    def polarisation(self, h):
        """J = Σ_k J_s,k L(h_k/a_k) of a state (T)."""
        return np.sum(self.Js * langevin(np.asarray(h, float) / self.a)[0], axis=-1)

    def energy_density(self, H, h):
        """The stored energy density w = µ₀H²/2 + Σ_k J_s,k a_k (x L(x) − ln(sinh x/x)), x = h_k/a_k (J/m³), of a
        state h at the field H (h the state *at* H)."""
        x = np.asarray(h, float) / self.a
        L, _, G = langevin(x)
        H = np.asarray(H, float)
        return 0.5 * MU0 * H * H + np.sum(self.Js * self.a * (x * L - G), axis=-1)

    def dissipation(self, h_old, h_new):
        """The energy density dissipated by the pinning from h_old to h_new along a monotone path: Σ κ_k |ΔJ_k|."""
        Lo = langevin(np.asarray(h_old, float) / self.a)[0]
        Ln = langevin(np.asarray(h_new, float) / self.a)[0]
        return np.sum(self.kappa * self.Js * np.abs(Ln - Lo), axis=-1)

    def anhysteretic(self, H):
        """B on the anhysteretic curve (every cell at h_k = H: the model without pinning)."""
        H = np.asarray(H, float)
        return MU0 * H + np.sum(self.Js * langevin(H[..., None] / self.a)[0], axis=-1)

    def cycle_loss(self, H_lo: float, H_hi: float) -> float:
        """The energy density dissipated per cycle between the fields H_lo < H_hi once the cycle repeats (closed form,
        any minor loop): a cell with 2κ_k < H_hi − H_lo moves between H_lo + κ_k and H_hi − κ_k, the others stay;
        Σ 2κ_k J_s,k (L((H_hi − κ_k)/a_k) − L((H_lo + κ_k)/a_k))."""
        if not H_hi >= H_lo:
            raise _bad(T("a cycle needs H_lo ≤ H_hi"))
        m = 2 * self.kappa < H_hi - H_lo
        k, a, j = self.kappa[m], self.a[m], self.Js[m]
        return float(np.sum(2 * k * j * (langevin((H_hi - k) / a)[0] - langevin((H_lo + k) / a)[0])))

    def major_loop_loss(self, H_m: float) -> float:
        """``cycle_loss(−H_m, H_m)``: Σ 4κ_k J_s,k L((H_m − κ_k)/a_k) over the cells with κ_k < H_m."""
        return self.cycle_loss(-H_m, H_m)

    def sweep(self, H_path, h0=None):
        """B along a path of applied fields (each sample a monotone move from the previous one) from the state h0
        (default demagnetised): (B array, final state)."""
        h = self.demagnetised() if h0 is None else np.asarray(h0, float).copy()
        H_path = np.asarray(H_path, float)
        out = np.empty(H_path.shape)
        for i, Hv in enumerate(H_path):
            Bv, _, h = self._B(Hv, h)
            out[i] = Bv
        return out, h

    def branch_state(self, branch: str, H_m: float):
        """The state from which a branch of the symmetric loop between ±H_m starts: "initial" (demagnetised),
        "descending" (after +H_m, reached from −H_m), "ascending" (after −H_m, reached from +H_m)."""
        top = np.where(self.kappa < H_m, H_m - self.kappa, 0.0)
        if branch == "initial":
            return self.demagnetised()
        if branch == "descending":
            return top
        if branch == "ascending":
            return -top
        raise _bad(T("a loop's branch is initial, descending or ascending"))

    def branch(self, branch: str, H, H_m: float):
        """B on a branch of the symmetric loop between ±H_m at the fields H (each from the branch's start, exact)."""
        return self._B(np.asarray(H, float), np.broadcast_to(self.branch_state(branch, H_m),
                                                            np.shape(H) + (self.K,)))[0]


# ------------------------------------------------------------------------------------------------------------------
# LD Didactic's U-core 562 11: the published loop, the geometry, the coils

#: LD Didactic, instruction sheet 562 11 (06/05-W97-Sel, sha256 600bc0739b6de815…), the figure «Hysteresis curve of the
#: U core with yoke», read from its vector outlines by ``sources/explore_EX4_2026-12-07/ek_core_loop_dense.py`` (each
#: outline densified to segments of at most 0.02 pt before the binning; step E-K; 0.005 pt changes no value by more
#: than 0.1 A/m): each branch's centre line per 0.01 T bin as (B in T, H in A/m); resolution the stroke's half-width,
#: 3.4 A/m and 0.0042 T. [error in earlier] The design's reading took the outlines' points as drawn, so the steep
#: parts (straight segments) left bins empty (B 0.284–0.426 T on the descending branch): its remanence +0.350/−0.354 T
#: was interpolated across that gap and its coercivity −79.8/+81.2 A/m read off sparse points; densified, both
#: branches give −80.4/+80.5 A/m and +0.3545/−0.3544 T, and the loop's area 395.4 J/m³ (395 before). The sheet:
#: «Cross section: 4 cm × 4 cm», «Width of U core and length of yoke: 15 cm», «Heigth of U core: 13 cm», «Material:
#: Iron, laminated», «Max. relative permeability µr at the initial curve: approx. 2200 at H = 120 A m-1» (the drawn
#: initial curve gives 2539 there, its largest 2577 at 106.5 A/m: the printed number and the printed curve disagree).
LD_LOOP = {
    "descending": ((-0.990, -978.7), (-0.985, -966.8), (-0.975, -943.1), (-0.965, -909.9), (-0.955, -878.4),
        (-0.945, -851.4), (-0.935, -823.1), (-0.925, -799.1), (-0.915, -774.9), (-0.905, -751.1), (-0.895, -730.4),
        (-0.885, -708.6), (-0.875, -687.0), (-0.865, -668.5), (-0.855, -648.2), (-0.845, -631.4), (-0.835, -613.4),
        (-0.825, -595.1), (-0.815, -577.0), (-0.805, -562.3), (-0.795, -547.6), (-0.785, -533.2), (-0.775, -515.8),
        (-0.765, -502.1), (-0.755, -488.8), (-0.745, -475.4), (-0.735, -462.1), (-0.725, -450.9), (-0.715, -438.0),
        (-0.705, -426.0), (-0.695, -414.6), (-0.685, -404.3), (-0.675, -393.7), (-0.665, -383.0), (-0.655, -372.4),
        (-0.645, -361.7), (-0.635, -351.4), (-0.625, -342.5), (-0.615, -334.4), (-0.605, -325.4), (-0.595, -316.5),
        (-0.585, -307.6), (-0.575, -299.6), (-0.565, -292.2), (-0.555, -284.7), (-0.545, -277.0), (-0.535, -269.8),
        (-0.525, -262.2), (-0.515, -255.2), (-0.505, -248.9), (-0.495, -242.4), (-0.485, -235.9), (-0.475, -229.6),
        (-0.465, -223.7), (-0.455, -217.8), (-0.445, -211.6), (-0.435, -206.2), (-0.425, -201.2), (-0.415, -196.3),
        (-0.405, -190.9), (-0.395, -185.7), (-0.385, -181.0), (-0.375, -176.7), (-0.365, -171.7), (-0.355, -167.8),
        (-0.345, -163.7), (-0.335, -159.7), (-0.325, -155.5), (-0.315, -152.1), (-0.305, -148.2), (-0.295, -144.5),
        (-0.285, -141.7), (-0.275, -137.9), (-0.265, -134.2), (-0.255, -131.1), (-0.245, -128.5), (-0.235, -125.5),
        (-0.225, -122.8), (-0.215, -119.9), (-0.205, -116.8), (-0.195, -114.0), (-0.185, -111.7), (-0.175, -110.0),
        (-0.165, -107.3), (-0.155, -104.9), (-0.145, -103.2), (-0.135, -101.7), (-0.125, -100.1), (-0.115, -98.4),
        (-0.105, -96.6), (-0.095, -95.0), (-0.085, -93.3), (-0.075, -91.5), (-0.065, -89.5), (-0.055, -87.6),
        (-0.045, -85.8), (-0.035, -84.4), (-0.025, -83.3), (-0.015, -82.2), (-0.003, -80.8), (0.005, -79.9),
        (0.015, -78.6), (0.025, -76.7), (0.035, -74.2), (0.045, -72.7), (0.055, -71.4), (0.065, -70.1),
        (0.075, -68.4), (0.085, -66.0), (0.095, -64.1), (0.105, -62.8), (0.115, -60.7), (0.125, -58.2),
        (0.135, -56.6), (0.145, -54.9), (0.155, -52.4), (0.165, -50.3), (0.175, -48.6), (0.185, -45.9),
        (0.195, -43.1), (0.205, -40.6), (0.215, -38.7), (0.225, -37.1), (0.235, -34.2), (0.245, -31.3),
        (0.255, -28.5), (0.265, -25.5), (0.275, -23.1), (0.285, -21.2), (0.295, -18.7), (0.305, -15.8),
        (0.315, -12.7), (0.325, -9.4), (0.335, -6.2), (0.345, -3.1), (0.355, 0.2), (0.365, 3.3), (0.375, 6.6),
        (0.385, 9.9), (0.395, 13.4), (0.405, 16.7), (0.415, 20.4), (0.425, 24.7), (0.435, 29.3), (0.445, 32.8),
        (0.455, 36.5), (0.465, 40.1), (0.475, 44.8), (0.485, 49.7), (0.495, 53.7), (0.505, 57.9), (0.515, 63.0),
        (0.525, 67.5), (0.535, 72.6), (0.545, 77.7), (0.555, 82.4), (0.565, 88.5), (0.575, 94.7), (0.585, 99.9),
        (0.595, 105.8), (0.605, 111.5), (0.615, 117.5), (0.625, 124.2), (0.635, 131.1), (0.645, 138.2),
        (0.655, 146.1), (0.665, 153.6), (0.675, 160.5), (0.685, 167.8), (0.695, 175.8), (0.705, 184.2),
        (0.715, 193.7), (0.725, 202.2), (0.735, 211.9), (0.745, 222.7), (0.755, 231.7), (0.765, 243.7),
        (0.775, 254.4), (0.785, 266.2), (0.795, 278.4), (0.805, 291.2), (0.815, 305.9), (0.825, 320.4),
        (0.835, 334.6), (0.845, 350.5), (0.855, 369.4), (0.865, 386.0), (0.875, 406.9), (0.885, 428.5),
        (0.895, 452.7), (0.906, 479.3), (0.915, 504.8), (0.925, 537.2), (0.935, 572.0), (0.945, 616.3),
        (0.955, 665.8), (0.965, 726.0), (0.975, 829.7), (0.984, 895.3), (0.991, 964.4)),
    "ascending": ((-0.991, -951.7), (-0.984, -889.6), (-0.976, -824.6), (-0.966, -724.0), (-0.955, -663.7),
        (-0.945, -611.0), (-0.935, -572.0), (-0.925, -537.0), (-0.916, -504.6), (-0.905, -476.7), (-0.895, -451.2),
        (-0.885, -427.2), (-0.875, -406.4), (-0.865, -385.9), (-0.855, -367.6), (-0.845, -350.5), (-0.835, -334.5),
        (-0.825, -319.2), (-0.815, -304.8), (-0.805, -291.0), (-0.795, -277.2), (-0.785, -266.1), (-0.776, -253.9),
        (-0.765, -242.3), (-0.755, -231.6), (-0.745, -221.3), (-0.735, -211.4), (-0.725, -202.2), (-0.715, -193.0),
        (-0.705, -183.8), (-0.695, -175.8), (-0.685, -167.8), (-0.675, -159.8), (-0.665, -152.7), (-0.655, -145.7),
        (-0.645, -138.2), (-0.635, -131.1), (-0.625, -124.1), (-0.615, -117.6), (-0.605, -112.3), (-0.595, -105.9),
        (-0.585, -99.8), (-0.575, -93.4), (-0.565, -88.1), (-0.555, -82.4), (-0.545, -77.7), (-0.535, -72.6),
        (-0.525, -67.5), (-0.515, -62.7), (-0.505, -57.3), (-0.495, -53.5), (-0.485, -49.6), (-0.475, -44.3),
        (-0.465, -39.9), (-0.455, -36.5), (-0.445, -32.7), (-0.435, -29.4), (-0.425, -24.4), (-0.415, -19.9),
        (-0.405, -16.5), (-0.395, -13.0), (-0.385, -9.8), (-0.375, -6.5), (-0.365, -3.4), (-0.355, -0.2),
        (-0.345, 3.1), (-0.335, 6.2), (-0.325, 9.4), (-0.315, 12.7), (-0.305, 15.9), (-0.295, 19.0), (-0.285, 21.7),
        (-0.275, 23.2), (-0.265, 25.5), (-0.255, 28.5), (-0.245, 31.3), (-0.235, 34.2), (-0.225, 37.1),
        (-0.215, 38.7), (-0.205, 40.6), (-0.195, 43.5), (-0.185, 46.4), (-0.175, 48.9), (-0.165, 50.3),
        (-0.155, 52.3), (-0.145, 54.9), (-0.135, 56.6), (-0.125, 58.2), (-0.115, 60.7), (-0.105, 62.8),
        (-0.095, 64.1), (-0.085, 66.1), (-0.075, 68.7), (-0.065, 70.2), (-0.055, 71.5), (-0.045, 72.8),
        (-0.035, 74.4), (-0.025, 76.7), (-0.015, 78.6), (-0.003, 80.2), (0.005, 81.1), (0.015, 82.2), (0.025, 83.3),
        (0.035, 84.4), (0.045, 85.8), (0.055, 87.9), (0.065, 89.7), (0.075, 91.6), (0.085, 93.3), (0.095, 95.1),
        (0.105, 96.8), (0.115, 98.5), (0.125, 100.3), (0.135, 101.9), (0.145, 103.5), (0.155, 105.2), (0.165, 107.5),
        (0.175, 110.0), (0.185, 111.7), (0.195, 114.4), (0.205, 117.4), (0.215, 120.1), (0.225, 122.8),
        (0.235, 125.5), (0.245, 128.6), (0.255, 131.5), (0.265, 134.3), (0.275, 137.9), (0.285, 141.7),
        (0.295, 144.5), (0.305, 148.2), (0.315, 152.1), (0.325, 155.5), (0.335, 159.7), (0.345, 163.7),
        (0.355, 168.2), (0.365, 172.4), (0.375, 176.8), (0.385, 181.2), (0.395, 186.4), (0.405, 191.3),
        (0.415, 196.3), (0.425, 201.5), (0.435, 206.4), (0.445, 211.6), (0.455, 218.2), (0.465, 224.2),
        (0.475, 229.7), (0.485, 236.0), (0.495, 242.4), (0.505, 248.9), (0.515, 256.0), (0.525, 263.1),
        (0.535, 270.1), (0.545, 277.0), (0.555, 284.7), (0.565, 292.9), (0.575, 301.0), (0.585, 307.6),
        (0.595, 316.5), (0.605, 325.5), (0.615, 335.1), (0.625, 344.3), (0.635, 353.1), (0.645, 362.3),
        (0.655, 372.4), (0.665, 383.1), (0.675, 393.7), (0.685, 404.4), (0.695, 415.6), (0.705, 427.8),
        (0.715, 439.6), (0.725, 452.3), (0.735, 462.2), (0.745, 475.5), (0.755, 490.0), (0.765, 504.1),
        (0.775, 519.1), (0.785, 533.8), (0.795, 547.7), (0.805, 562.3), (0.815, 579.3), (0.825, 597.3),
        (0.835, 613.3), (0.845, 631.6), (0.855, 650.2), (0.865, 668.5), (0.875, 688.8), (0.885, 708.6),
        (0.895, 730.4), (0.905, 751.1), (0.915, 777.6), (0.925, 799.4), (0.935, 828.0), (0.945, 851.7),
        (0.955, 881.0), (0.965, 909.9), (0.975, 943.1), (0.985, 966.8), (0.990, 978.7)),
    "initial": ((-0.001, 2.3), (0.005, 3.7), (0.015, 10.1), (0.025, 15.9), (0.035, 20.5), (0.045, 26.0),
        (0.055, 30.0), (0.065, 34.8), (0.075, 39.0), (0.085, 42.3), (0.095, 46.3), (0.105, 49.8), (0.115, 52.7),
        (0.125, 55.1), (0.135, 58.0), (0.145, 60.6), (0.155, 62.2), (0.165, 64.9), (0.175, 67.6), (0.185, 70.0),
        (0.195, 72.3), (0.205, 74.3), (0.215, 75.8), (0.225, 77.4), (0.235, 79.4), (0.245, 82.2), (0.255, 84.1),
        (0.265, 86.0), (0.275, 88.8), (0.285, 90.7), (0.295, 92.4), (0.305, 95.0), (0.315, 97.8), (0.325, 100.9),
        (0.335, 103.8), (0.345, 106.5), (0.355, 109.7), (0.365, 114.0), (0.375, 116.8), (0.385, 120.9),
        (0.395, 125.3), (0.405, 129.3), (0.415, 133.4), (0.425, 138.2), (0.435, 143.5), (0.445, 148.8),
        (0.455, 153.7), (0.465, 158.8), (0.475, 165.3), (0.485, 171.1), (0.496, 178.7), (0.504, 182.1),
        (0.515, 190.4), (0.525, 197.4), (0.535, 204.4), (0.545, 212.0), (0.555, 219.2), (0.565, 227.2),
        (0.575, 235.0), (0.585, 242.2), (0.595, 250.8), (0.605, 259.6), (0.615, 269.2), (0.625, 277.4),
        (0.635, 286.7), (0.645, 295.6), (0.655, 305.0), (0.665, 315.3), (0.675, 325.8), (0.685, 337.2),
        (0.695, 346.7), (0.705, 358.9), (0.715, 371.4), (0.725, 382.0), (0.735, 393.2), (0.745, 406.3),
        (0.755, 419.4), (0.765, 432.3), (0.775, 445.5), (0.785, 459.3), (0.795, 473.9), (0.805, 488.7),
        (0.815, 505.4), (0.825, 522.5), (0.835, 538.5), (0.845, 556.7), (0.855, 575.9), (0.865, 593.4),
        (0.875, 614.7), (0.885, 633.8), (0.895, 657.9), (0.905, 680.7), (0.915, 707.1), (0.925, 734.2),
        (0.935, 761.8), (0.945, 793.7), (0.955, 827.6), (0.965, 867.1), (0.975, 919.5), (0.985, 954.0),
        (0.990, 980.0)),
}
#: the digitisation's resolution (the stroke's half-width, ``ex4_core_loop.txt``)
LD_LOOP_RESOLUTION = {"H": 3.4, "B": 0.0042}
#: the loop's tips: the mean |H| of the four branch ends (descending −978.7 and +964.4, ascending −951.7 and +978.7 A/m)
LD_LOOP_HM = 0.25 * (978.7 + 964.4 + 951.7 + 978.7)
#: the largest |B| of the drawn loop (T): beyond it the model is extrapolated (the transformer's «saturation» event)
LD_LOOP_BMAX = 0.991


@dataclass(frozen=True)
class CoreGeometry:
    """A closed core of uniform cross-section A_e (m²) along a mean magnetic path l_e (m); V_e = A_e l_e."""
    key: str
    Ae: float
    le: float
    basis: str

    @property
    def Ve(self) -> float:
        return self.Ae * self.le


def u_core_geometry(height: float = 0.13) -> CoreGeometry:
    """LD's U-core with its yoke as a rectangular frame of 4 cm × 4 cm limbs: the U «Width … 15 cm», its height
    ``height`` (the sheet's «Heigth of U core: 13 cm»; the shop page's «Height: 17 cm» as the alternative), the 4 cm
    yoke on top; the mean path through the limbs' centres 2((0.15 − 0.04) + height): 0.48 m (13 cm) or 0.56 m (17 cm).

    [neutral] The shop page lists «Height: 17 cm» for the product «U-core with yoke», which is the sheet's 13 cm U plus
    the 4 cm yoke: the two sources probably agree (an assembled height) and 0.48 m is the path; read so, not proven."""
    if not 0.05 <= height <= 0.5:
        raise _bad(T("the U-core's height must be within 5–50 cm"))
    return CoreGeometry(f"ld_562_11_h{round(height * 100)}", Ae=0.04 * 0.04, le=2 * ((0.15 - 0.04) + height),
                        basis="LD Didactic, instruction sheet 562 11 (06/05-W97-Sel); shop page 562 11")


LD_U_CORE = u_core_geometry(0.13)

#: LD's coils for the U-core, the shop pages' «Technical data» (sha256 prefixes in the design's
#: ``sources_checked.txt``): «Number of turns», «Max. continuous current», «DC resistance: … Ω approx.», «Inductance
#: without iron core», «Wire diameter»; «Printed on each coil casing are the number of turns, DC resistance,
#: inductance and max. continuous current.» (562 16 is not used: its page prints 562 13's values).
LD_COILS = {
    "562_18": {"turns": 50, "R": 0.08, "L_air": 0.1e-3, "I_max": 15.0, "wire": 2.0e-3},
    "562_13": {"turns": 250, "R": 0.6, "L_air": 0.0022, "I_max": 5.0, "wire": 1.5e-3},
    "562_14": {"turns": 500, "R": 2.5, "L_air": 0.009, "I_max": 2.5, "wire": 1.0e-3},
    "562_15": {"turns": 1000, "R": 9.5, "L_air": 0.036, "I_max": 1.25, "wire": 0.7e-3},
}

#: the laminations (assumed; the sheet prints neither): 0.5 mm thick (a typical value: design §2.1, §8 question 2);
#: resistivity 30 µΩ·cm, read off the loop: its coercivity (80.5 A/m; a yoke's air gap does not change H at B = 0) lies
#: between the typical DC coercivities of M530-50A («70» A/m) and M600-50A («85»), whose resistivities are «36» and
#: «30» µΩcm, the grade nearest in coercivity taken (Cogent Power, «Electrical Steel Non Oriented Fully Processed»,
#: Surahammars Bruks AB; nofp.pdf sha256 fbb6deddf75136f6…, «Typical magnetic properties at 50 Hz» and «Typical
#: physical and mechanical properties»); the band of its 0.50 mm grades, M700-50A «25» … M250-50A «59» µΩcm, is the
#: sensitivity (stated, not proven: «Iron, laminated» names no grade)
LAMINATION = {"d": 0.5e-3, "rho": 30e-8, "rho_band": (25e-8, 59e-8)}

LD_KIT = {"core": LD_U_CORE, "loop": LD_LOOP, "coils": LD_COILS, "lamination": LAMINATION}


# ------------------------------------------------------------------------------------------------------------------
# LD's coils as windings for the 3-D field (core.em.magnetostatics; step E-B)

#: The coils' casing: LD Didactic, instruction sheet 562 13-16/18 (9/85-Kp; a scanned page without a text layer, read
#: by eye; labdocs.leylab.de/doc/en/GA/PDF/5/562/56213de.pdf, linked from the shop page of 562 14, sha256
#: f447f313ad71ac42…): «Coil casing of plastic material (approx. 8 cm x 8.5 cm x 11 cm) with ventilation slits». The
#: winding's own dimensions are not printed; assumed (EX4 step E-B; the computed values' sensitivity to each is an
#: open item of STATUS): the 8 cm side along the leg (the one that fits the core's 9 cm window), the winding 7 cm long (that side
#: less two 5 mm walls), copper fill 0.6, all four coils wound layer on layer on one square former (each turn straight
#: sides with corners of radius equal to its offset from the former), the former's half-side from 562 15's printed
#: «9.5 Ω approx.» with standard annealed copper at 20 °C (the coil whose leads and sockets matter least): 2.291 cm;
#: each casing resting on the core's bottom bar, its winding centred in it.
LD_WINDING = {"length": 0.07, "fill": 0.6, "shape": "wound", "casing_along_leg": 0.08, "rest": 0.04,
              "bore_from": "562_15"}


def ld_winding(coil: str, leg: str = "left", length: float | None = None, fill: float | None = None,
               shape: str | None = None) -> dict:
    """A coil of ``LD_COILS`` as a winding for ``core.em.magnetostatics.u_core_problem`` under ``LD_WINDING``'s
    assumptions (each may be overridden for a sensitivity): its bore half-side p, thickness t, axial span, turns, and
    the DC resistance its geometry implies (``R_geometry``, to set beside the printed one)."""
    from lfphys.core.em.magnetostatics import coil_section
    if coil not in LD_COILS or leg not in ("left", "right"):
        raise _bad(T("an LD coil is one of 562_18, 562_13, 562_14, 562_15 on the left or right leg"))
    w = LD_WINDING
    length = w["length"] if length is None else float(length)
    fill = w["fill"] if fill is None else float(fill)
    shape = w["shape"] if shape is None else shape
    ref = LD_COILS[w["bore_from"]]
    p = coil_section(ref["turns"], ref["wire"], length, fill, shape=shape, R=ref["R"])["p"]
    c = LD_COILS[coil]
    sec = coil_section(c["turns"], c["wire"], length, fill, shape=shape, bore=p)
    y0 = w["rest"] + (w["casing_along_leg"] - length) / 2
    return {"leg": leg, "p": sec["p"], "t": sec["t"], "span": (y0, y0 + length), "turns": c["turns"],
            "shape": shape, "name": coil, "R_geometry": sec["R"]}


def ld_field_problem(windings, h: float = 0.0025, yoke: bool = True, gap: float = 0.0, material=None,
                     height: float = 0.13, **kw):
    """LD's U-core 562 11 with ``windings`` (``ld_winding`` dicts) as a 3-D magnetostatic problem: the U 15 cm wide and
    ``height`` high (the sheet's 13 cm), 4 cm × 4 cm limbs, the 4 cm yoke (``yoke``; lifted by ``gap``); the material,
    by default, the fitted model's initial curve (which is also its normal curve, the tips of symmetric loops) as an
    isotropic law B = f(|H|) H/|H| — an idealisation: the laminations are anisotropic, and the published loop's H axis
    is N i/l_e with a path length LD does not print. The 1-D model with the centre line (0.48 m) reproduces the loop
    by construction; this 3-D model with the same curve as the local law gives the frame's effective path instead
    (about 0.41 m: +17–19 % flux in linear iron, 9–25 % with the curve; review R-E4b L1). So take the leakage, open-core
    and gapped inductances from here (insensitive to µ) as secant values, and the magnetising branch from the 1-D model
    with l_e ∈ {0.41, 0.48, 0.56 m} as its sensitivity; the incremental matrix on this curve is the tips' locus slope,
    not a small-signal inductance (L7; STATUS).

    **With a gap this grid is too coarse at the poles' edges** (AB3 step E-MAG-B): at gaps of 0.5–5 mm and 1 A in 562 14 the flux
    linkage is 0.6–2.4 % and the yoke's pull 2–5 % too high (h = 5 mm: 1–7 %, 7–12 %). Pass ``h_edge`` (``magnetostatics.
    u_core_problem``, with the numbers) for a gapped inductance or a force; ``GappedCore`` has the pull from refined grids."""
    from lfphys.core.em import magnetostatics as ms
    if material is None:
        m = ld_material()
        material = ms.LangevinCurve(m.kappa, m.a, m.Js, title=m.title)
    return ms.u_core_problem(list(windings), material, h, width=0.15, height=height, limb=0.04, depth=0.04, yoke=yoke,
                             gap=gap, **kw)


# ------------------------------------------------------------------------------------------------------------------
# the fit

FIT_KAPPA = tuple(5.0 * k for k in range(120))                 # 0, 5, …, 595 A/m
FIT_A = tuple(10.0 * 2 ** k for k in range(8))                 # 10, 20, …, 1280 A/m

#: The Rayleigh region (review R-E4a K1). A free grid of pinning fields 5 A/m apart leaves the core lossless below its
#: smallest κ > 0 and makes the small-amplitude loss a staircase of single cells (the fit before had cells at κ 0, 5,
#: 30, 55 … A/m: no loss below Ĥ = 5 A/m, then ∝ Ĥ^1.1). Below ``kappa_R`` the pinning fields are therefore taken as
#: spread with a uniform density (one fitted amplitude per a ≥ ``a_min``), discretised on a geometric sub-grid (each
#: cell at the midpoint of an interval of ratio ``ratio``, the lowest interval from 0 to just below ``lowest``). For
#: cells in their linear range (h ≪ a) a uniform density χ_κ (polarisation per unit field per unit κ) gives Rayleigh's
#: law (Lord Rayleigh, «On the behaviour of iron and steel under the operation of feeble magnetic forces», Phil. Mag.
#: (5) 23, 225 (1887), doi 10.1080/14786448708628000): from the demagnetised state each cell with κ < H has moved by H −
#: κ, so the initial curve is B = µ_i H + ν H² with ν = χ_κ/2; a symmetric cycle ±Ĥ moves each cell with κ < Ĥ between
#: ±(Ĥ − κ) and dissipates ∫₀^Ĥ 4κ(Ĥ − κ) χ_κ dκ = (4/3) ν Ĥ³ — the same ν (derived here; the tests compute the initial
#: curve and the loss from the model independently). Assumed, not measured: the uniform density and its extent
#: ``kappa_R`` = 50 A/m (the drawn initial curve's µ = B/H rises linearly with H from 10 to about 50 A/m, which is
#: Rayleigh's form, and faster above); the amplitude is fitted with everything else (``LD_FIT["rayleigh"]``).
RAYLEIGH = {"kappa_R": 50.0, "ratio": 2.0 ** (1.0 / 3.0), "lowest": 0.3, "a_min": 20.0}


def rayleigh_subgrid(kappa_R: float, ratio: float, lowest: float):
    """The Rayleigh region's cells: (midpoints, widths) of the intervals 0, κ_R/r^n, …, κ_R/r, κ_R (n the first with
    κ_R/r^n < ``lowest``)."""
    if not (kappa_R > 0 and ratio > 1 and 0 < lowest < kappa_R):
        raise _bad(T("the Rayleigh region needs κ_R > 0, a ratio > 1 and a lowest field between 0 and κ_R"))
    e = [float(kappa_R)]
    while e[-1] >= lowest:
        e.append(e[-1] / ratio)
    edges = np.array([0.0] + e[::-1])
    return 0.5 * (edges[1:] + edges[:-1]), np.diff(edges)


def fit_cells(loop=None, H_m: float = LD_LOOP_HM, kappa_grid=FIT_KAPPA, a_grid=FIT_A, iterations: int = 4,
              resolution=None, rayleigh=RAYLEIGH):
    """Fit J_s on the grid of (κ, a) pairs to a digitised loop by non-negative least squares (module docstring).
    With ``rayleigh`` (``RAYLEIGH``; None: the free grid alone, as before K1) the grid's κ inside (0, κ_R) are replaced
    by uniform-density blocks on [0, κ_R], one column per a ≥ a_min, each expanded into its sub-grid's cells.

    Returns dict(model (the cells with J_s > 0), residual_B {branch: (rms, max) in T}, residual_n (the rms of the
    weighted residuals: 1 is the digitisation's resolution), points, H_m, rayleigh_J {a: the block's ΣJ_s})."""
    loop = LD_LOOP if loop is None else loop
    res = LD_LOOP_RESOLUTION if resolution is None else resolution
    kap = np.asarray(kappa_grid, float)
    av = np.asarray(a_grid, float)
    if rayleigh is not None:
        kap = kap[(kap == 0) | (kap >= rayleigh["kappa_R"])]
    kk = np.repeat(kap[None, :], av.size, axis=0).ravel()
    aa = np.repeat(av[:, None], kap.size, axis=1).ravel()
    nf = kk.size
    blocks, bk, ba, bw, bid = [], np.empty(0), np.empty(0), np.empty(0), np.empty(0, int)
    if rayleigh is not None:
        mids, wid = rayleigh_subgrid(rayleigh["kappa_R"], rayleigh["ratio"], rayleigh["lowest"])
        blocks = [a for a in av if a >= rayleigh["a_min"]]
        nb = mids.size
        bk = np.tile(mids, len(blocks))
        ba = np.repeat(np.asarray(blocks, float), nb)
        bw = np.tile(wid / rayleigh["kappa_R"], len(blocks))            # a block of unit ΣJ_s, uniform in κ
        bid = np.repeat(np.arange(len(blocks)), nb)
    ka, al = np.concatenate([kk, bk]), np.concatenate([aa, ba])
    probe = PinningHysteresis(ka, al, np.ones(ka.size))
    rows, y, Hs, br = [], [], [], []
    for name in ("descending", "ascending", "initial"):
        pts = np.asarray(loop[name], float)
        sel = np.abs(pts[:, 1]) <= H_m
        H = pts[sel, 1]
        h = probe.update(H, np.broadcast_to(probe.branch_state(name, H_m), H.shape + (probe.K,)))
        Lc = langevin(h / al)[0]
        cols = [Lc[:, :nf]] + [(Lc[:, nf:][:, bid == b] @ bw[bid == b])[:, None] for b in range(len(blocks))]
        rows.append(np.hstack(cols))
        y.append(pts[sel, 0] - MU0 * H)
        Hs.append(H)
        br += [name] * int(sel.sum())
    A, y, Hs, br = np.vstack(rows), np.concatenate(y), np.concatenate(Hs), np.array(br)
    wt = np.full(y.size, 1.0 / res["B"])
    for _ in range(iterations):
        w, _ = nnls(A * wt[:, None], y * wt, maxiter=50 * A.shape[1])
        wf, wb = w[:nf], w[nf:]
        cells = {}
        for k, a, j in zip(kk[wf > 0], aa[wf > 0], wf[wf > 0]):
            cells[(float(k), float(a))] = cells.get((float(k), float(a)), 0.0) + float(j)
        for b in np.nonzero(wb > 0)[0]:
            s = bid == b
            for k, a, f in zip(bk[s], ba[s], bw[s]):
                cells[(float(k), float(a))] = cells.get((float(k), float(a)), 0.0) + float(wb[b] * f)
        keys = sorted(cells, key=lambda q: (q[1], q[0]))
        m = PinningHysteresis([q[0] for q in keys], [q[1] for q in keys], [cells[q] for q in keys])
        slope = np.empty(y.size)
        for name in ("descending", "ascending", "initial"):
            s = br == name
            slope[s] = (m.branch(name, Hs[s] + 0.5, H_m) - m.branch(name, Hs[s] - 0.5, H_m))
        wt = 1.0 / np.sqrt(res["B"] ** 2 + (slope * res["H"]) ** 2)
    r = A @ w - y
    out = {"model": m, "H_m": H_m, "points": int(y.size),
           "residual_n": float(np.sqrt(np.mean((r * wt) ** 2))),
           "residual_B": {name: (float(np.sqrt(np.mean(r[br == name] ** 2))), float(np.max(np.abs(r[br == name]))))
                          for name in ("descending", "ascending", "initial")},
           "rayleigh_J": {float(blocks[b]): float(w[nf + b]) for b in range(len(blocks)) if w[nf + b] > 0}}
    return out


def rayleigh_constants(model: PinningHysteresis, H: float = 1.0) -> dict:
    """Rayleigh's constants of a model's initial curve at small H: µ_i = µ₀ + Σ_(κ=0) J_s/(3a) (the reversible cells'
    slope at the origin) and ν = (B_initial(H) − µ_i H)/H² at the field H (T·m/A, T·m²/A²)."""
    mu_i = MU0 + float(np.sum(np.where(model.kappa == 0, model.Js / (3.0 * model.a), 0.0)))
    B = float(model.branch("initial", np.array([H]), 1.0)[0])
    return {"mu_i": mu_i, "nu": (B - mu_i * H) / (H * H)}


#: the cells fitted to ``LD_LOOP`` by ``fit_cells()`` (κ A/m, a A/m, J_s T): 34 of the free grid's pairs and the
#: Rayleigh region's block with a = 20 A/m (ΣJ_s 0.0621 T spread uniformly over κ 0–50 A/m in 24 cells; ``RAYLEIGH``),
#: 58 cells; the tests refit and compare. [error in earlier] The fit before review R-E4a K1 (35 cells on the free grid
#: alone) had pinning fields 0, 5, 30, 55 … A/m: lossless below Ĥ = 5 A/m and a loss ∝ Ĥ^1.1 from 5 to 30 A/m, a
#: staircase of the grid, not a law. The κ grid ends at 595 A/m (0.61 H_m): a grid to H_m fits the tips by a cell that
#: moves only in the last 8 A/m before them (κ 960 A/m, where the branches merge within the stroke) with J_s 3.3 T and
#: ΣJ_s 4.5 T, far above the polarisation of any lamination steel (Cogent's 0.50 mm grades: 1.77–1.85 T at 10 kA/m), so
#: its extrapolation would be unphysical (``sources/explore_EX4_2026-12-07/ek_fit_grids.py``/``.txt``: the fits with
#: κ ≤ 600, 800, 965 A/m side by side).
LD_CELLS = ((55.0, 10.0, 0.03400139275104337), (70.0, 10.0, 0.03830191291169321), (75.0, 10.0, 0.01487996929802696),
    (80.0, 10.0, 0.019567941468857184), (90.0, 10.0, 0.007134830202155483), (95.0, 10.0, 0.03316232357397644),
    (100.0, 10.0, 0.01488078151879669), (115.0, 10.0, 0.004029629599855322), (120.0, 10.0, 0.012780401355219876),
    (145.0, 10.0, 0.006198844244871239), (150.0, 10.0, 0.005781027259930835), (165.0, 10.0, 0.0026132724821394514),
    (180.0, 10.0, 0.0077904222317755276), (190.0, 10.0, 0.001981722185401197), (370.0, 10.0, 0.0006343703735996398),
    (375.0, 10.0, 0.00198905580025983), (410.0, 10.0, 0.002050167422014259), (425.0, 10.0, 0.001925208831328561),
    (440.0, 10.0, 0.00041902692006296334), (465.0, 10.0, 0.004083059881783107), (495.0, 10.0, 0.0003407189149784679),
    (515.0, 10.0, 0.003137214486700293), (595.0, 10.0, 0.012606332779999613),
    (0.12303916502879618, 20.0, 0.0003054897999098884), (0.27805879901006564, 20.0, 7.940322952475292e-05),
    (0.3503321339812694, 20.0, 0.00010004180030787025), (0.4413908300575923, 20.0, 0.0001260447700772652),
    (0.5561175980201313, 20.0, 0.00015880645904950584), (0.7006642679625388, 20.0, 0.0002000836006157405),
    (0.8827816601151846, 20.0, 0.0002520895401545304), (1.1122351960402626, 20.0, 0.0003176129180990117),
    (1.4013285359250776, 20.0, 0.000400167201231481), (1.765563320230369, 20.0, 0.0005041790803090608),
    (2.224470392080525, 20.0, 0.0006352258361980234), (2.802657071850155, 20.0, 0.000800334402462962),
    (3.531126640460738, 20.0, 0.0010083581606181217), (4.44894078416105, 20.0, 0.0012704516723960467),
    (5.60531414370031, 20.0, 0.001600668804925924), (7.062253280921476, 20.0, 0.0020167163212362433),
    (8.8978815683221, 20.0, 0.0025409033447920935), (11.21062828740062, 20.0, 0.003201337609851848),
    (14.124506561842953, 20.0, 0.004033432642472487), (17.7957631366442, 20.0, 0.005081806689584187),
    (22.42125657480124, 20.0, 0.006402675219703701), (28.249013123685913, 20.0, 0.008066865284944973),
    (35.59152627328841, 20.0, 0.01016361337916838), (44.842513149602496, 20.0, 0.012805350439407401),
    (595.0, 20.0, 8.969510496223102e-05), (0.0, 40.0, 0.003839009025419107), (220.0, 40.0, 0.023489057406960192),
    (225.0, 40.0, 0.000664321280006075), (285.0, 40.0, 0.00903742382366547), (0.0, 80.0, 0.2742550460078978),
    (250.0, 80.0, 0.03920212001959172), (0.0, 160.0, 0.33414325450534166), (205.0, 1280.0, 0.1058233287177607),
    (210.0, 1280.0, 0.05597759686385282), (595.0, 1280.0, 0.6953861668820999))

#: the fit's numbers (``fit_cells()`` on ``LD_LOOP``, recomputed by the tests; H residuals at the digitised B):
#: weighted rms 1.131 (1 = the digitisation's resolution; 1.127 without the Rayleigh region); in B (rms, max):
#: descending 0.0053, 0.0193 T, ascending 0.0055, 0.0193 T, initial 0.0127, 0.0309 T; in H: descending 6.9, 29.6 A/m,
#: ascending 7.7, 32.8 A/m, initial 18.9, 56.9 A/m (at 0.835 T: the fitted initial curve runs below the drawn one above
#: 0.6 T); coercivity 77.9 A/m (drawn 80.4/80.5), remanence 0.357 T (drawn 0.3545), area 384.7 J/m³ (drawn 395.4:
#: −2.7 %, within the ±13.6 J/m³ a 3.4 A/m shift of each branch over 2 T gives), µr at 120 A/m 2465 (drawn 2539,
#: printed «approx. 2200»). Rayleigh's constants of the fitted initial curve (``rayleigh_constants``): µ_i = 1490 µ₀,
#: ν = 1.03·10⁻⁵ T·m²/A²; the drawn initial curve's least squares B = µ_i H + ν H² over 10–50 A/m (10 points): µ_i
#: 1079 ± 262 µ₀, ν (1.5 ± 0.8)·10⁻⁵ T·m²/A² (1σ from the resolution), the model 4–10 mT above the drawn points there
#: (``ek_rayleigh.txt``). The loss per symmetric cycle follows (4/3)νĤ³ from 0.5 to 40 A/m within −8.4/+6.8 % (the
#: sub-grid's cells, up to ±5 %, and the a = 20 A/m cells' Langevin curvature, −6 % at 40 A/m; ``LD_FIT["rayleigh"]
#: ["band"]`` allows 9 %); below the smallest pinning field, 0.123 A/m (B̂ 0.23 mT), the core is lossless (a
#: discretisation of the uniform density).
LD_FIT = {"residual_n": 1.131, "points": 498, "Hc": 77.91, "Br": 0.3572, "area": 384.70, "mu_120": 2464.6,
          "residual_B": {"descending": (0.0053, 0.0193), "ascending": (0.0055, 0.0193), "initial": (0.0127, 0.0309)},
          "residual_H": {"descending": (6.9, 29.6), "ascending": (7.7, 32.8), "initial": (18.9, 56.9)},
          "rayleigh": {"mu_i": 1489.8, "nu": 1.0327e-5, "J": 0.0621, "a": 20.0, "lossless_below": 0.123,
                       "band": (0.5, 40.0, 0.09), "drawn_10_50": {"mu_i": (1079.0, 262.0), "nu": (1.507e-5, 0.80e-5)}}}


def ld_material() -> PinningHysteresis:
    """The fitted model of LD's U-core material (``LD_CELLS``)."""
    k, a, j = (np.array(v, float) for v in zip(*LD_CELLS))
    return PinningHysteresis(k, a, j, title=T("LD U-core 562 11 (fitted to the published loop)"))


def loop_characteristics(model: PinningHysteresis, H_m: float, n: int = 20001) -> dict:
    """The symmetric loop between ±H_m of a model: coercivity and remanence of both branches, the loop's area ∮H dB
    by the trapezoidal rule on n points per branch (a second method to ``major_loop_loss``), B at the tips, the
    largest µr = B/(µ₀H) on the initial curve and µr at H = 120 A/m."""
    H = np.linspace(-H_m, H_m, n)
    Bd = model.branch("descending", H, H_m)
    Ba = model.branch("ascending", H, H_m)
    Bi = model.branch("initial", H[H > 0], H_m)
    Hi = H[H > 0]
    area = float(np.trapezoid(H, Ba) - np.trapezoid(H, Bd))      # ∮ H dB: up the ascending, down the descending
    mu = Bi / (MU0 * Hi)
    k = int(np.argmax(mu))
    return {"Hc_desc": float(np.interp(0.0, Bd, H)), "Hc_asc": float(np.interp(0.0, Ba, H)),
            "Br_desc": float(np.interp(0.0, H, Bd)), "Br_asc": float(np.interp(0.0, H, Ba)),
            "area": area, "B_tip": float(Bd[-1]), "mu_max": float(mu[k]), "H_mu_max": float(Hi[k]),
            "mu_120": float(np.interp(120.0, Hi, Bi) / (MU0 * 120.0))}


# ------------------------------------------------------------------------------------------------------------------
# the core

def eddy_skin_factor(f: float, mu_r: float, d: float, rho: float) -> float:
    """P_exact/P_classical for a linear lamination of thickness d, resistivity ρ and relative permeability µ_r at the
    frequency f with a sinusoidal mean flux density: (3/X)(sinh X − sin X)/(cosh X − cos X), X = d/δ, δ = √(2ρ/(ωµ))
    (1 − X⁴/630 + O(X⁸) for a thin lamination; the classical formula is the limit X → 0)."""
    if not (f > 0 and mu_r > 0 and d > 0 and rho > 0):
        raise _bad(T("the skin factor needs f, µr, d and ρ > 0"))
    delta = math.sqrt(2 * rho / (2 * math.pi * f * MU0 * mu_r))
    X = d / delta
    if X < 0.1:
        return 1.0 - X ** 4 / 630.0
    return (3.0 / X) * (math.sinh(X) - math.sin(X)) / (math.cosh(X) - math.cos(X))


class IronCore:
    """A laminated iron core: the hysteresis model (default LD's fitted material), a geometry (default LD's U-core with
    yoke), the laminations' thickness and resistivity (default ``LAMINATION``; d = 0 leaves the eddy currents out).

    The state is the cells' fields at the last accepted step (``h``) with its field ``H_c`` and flux density ``B_c``;
    ``mmf``, ``energy`` evaluate a trial flux from it; ``commit`` accepts a flux (the step's end) and returns the
    hysteresis energy (J) dissipated in the step; ``hysteresis_loss`` is their sum since ``demagnetise``. ``shape``
    (with ``Ae``, ``le``, ``Ve``) and ``B_end`` (the drawn loop's largest |B|) are the attributes
    ``circuit_devices.Transformer`` reads of a core."""

    def __init__(self, material: PinningHysteresis | None = None, geometry: CoreGeometry = LD_U_CORE,
                 lamination: float = LAMINATION["d"], resistivity: float = LAMINATION["rho"],
                 B_data: float = LD_LOOP_BMAX, title=None):
        if not (lamination >= 0 and resistivity > 0 and B_data > 0):
            raise _bad(T("a laminated core needs a lamination thickness ≥ 0, a resistivity > 0 and a data range > 0"))
        self.material = ld_material() if material is None else material
        self.shape = geometry
        self.d, self.rho = float(lamination), float(resistivity)
        self.B_end = float(B_data)
        self.title = title
        self.demagnetise()

    # the eddy currents: a shorted one-turn winding
    @property
    def k_eddy(self) -> float:
        """N_e²/R_e of the equivalent shorted winding: σd²l_e/(12A_e) (S); 0 without laminations' eddy currents."""
        return self.d ** 2 * self.shape.le / (12.0 * self.rho * self.shape.Ae)

    @property
    def R_eddy(self) -> float:
        return math.inf if self.k_eddy == 0 else 1.0 / self.k_eddy

    def eddy_loss_sine(self, f: float, B_hat: float) -> float:
        """The classical eddy loss (W) of the whole core at a sinusoidal flux density of amplitude B̂ (T) and
        frequency f (Hz): π²σd²f²B̂²V_e/6."""
        return math.pi ** 2 * self.d ** 2 * f ** 2 * B_hat ** 2 * self.shape.Ve / (6.0 * self.rho)

    def skin_factor(self, f: float, mu_r: float) -> float:
        return eddy_skin_factor(f, mu_r, self.d, self.rho) if self.d > 0 else 1.0

    # the hysteresis state
    def demagnetise(self) -> None:
        self.h = self.material.demagnetised()
        self.H_c = 0.0
        self.B_c = 0.0
        self.hysteresis_loss = 0.0
        self._Lh = self.material.state_cache(self.h)

    def _solve(self, B: float):
        """(H, dH/dB, the cells' fields) at a trial flux density B (T) from the state."""
        return self.material._H_of_B1(float(B), self.h, self.H_c, Lh=self._Lh)

    def snapshot(self):
        return (self.h.copy(), self.H_c, self.B_c, self.hysteresis_loss)

    def restore(self, s) -> None:
        h, self.H_c, self.B_c, self.hysteresis_loss = s
        self.h = np.array(h, float)
        self._Lh = self.material.state_cache(self.h)

    def mmf(self, phi: float):
        """F(Φ) = H(Φ/A_e)·l_e (A·turns) and dF/dΦ for a trial flux Φ (Wb) from the state."""
        sh = self.shape
        H, dHdB, _ = self._solve(phi / sh.Ae)
        return H * sh.le, dHdB * sh.le / sh.Ae

    def energy(self, phi: float) -> float:
        """The magnetic energy stored in the core (J) at a trial flux Φ from the state: V_e·w (zero when
        demagnetised)."""
        sh = self.shape
        H, _, hn = self._solve(phi / sh.Ae)
        return float(sh.Ve * self.material.energy_density(H, hn))

    def commit(self, phi: float) -> float:
        """Accept the flux Φ (the end of a step): the state moves to it; returns the hysteresis energy dissipated (J)."""
        sh = self.shape
        B = float(phi) / sh.Ae
        H, _, hn = self._solve(B)
        dE = float(sh.Ve * self.material.dissipation(self.h, hn))
        self.h, self.H_c, self.B_c = np.array(hn, float), float(H), B
        self._Lh = self.material.state_cache(self.h)
        self.hysteresis_loss += dE
        return dE


# ------------------------------------------------------------------------------------------------------------------
# the electromagnet: the core closed by its yoke over two air gaps (AB3 S29, step E-MAG-B)

#: The pull (N) of LD's yoke on the U-core 562 11 in the 3-D solver: by gap (m), (magnetomotive force N I (A), pull) on the rising
#: curve from the demagnetised state; coil 562 14 on the left leg (its turns halved over both legs: 0.5 % less at 1 mm, 3.5 % at 5 mm), the iron the fitted
#: model's initial curve, the pole faces' edges refined. Made by ``sources/explore_AB3_2026-12-25/emagb_gap_factor.py`` (its
#: docstring: how to remake it; about an hour of one CPU), not by hand. Its grid error, against the limit of refined edges at 500 A
#: (``emagb_gap_grid.txt``): −0.2 % at 0.1 mm, +0.1, +0.4, +0.3, +0.8 % at 0.5, 1, 2, 5 mm (the design's grids were 5 % high at 5 mm, which it
#: laid to the closed form's missing corners; the limit lies 0.4 % from that form). The box and the cells elsewhere: 0.1 %.
LD_GAP_PULL = {
    1e-4: ((50.0, 28.926), (125.0, 216.78), (250.0, 578.44), (500.0, 1092.0), (875.0, 1665.9), (1250.0, 2132.3)),
    5e-4: ((50.0, 3.1568), (125.0, 20.789), (250.0, 89.353), (500.0, 334.2), (875.0, 760.27), (1250.0, 1145.1)),
    1e-3: ((50.0, 0.98252), (125.0, 6.2763), (250.0, 25.925), (500.0, 107.36), (875.0, 310.87), (1250.0, 559.6)),
    2e-3: ((50.0, 0.28699), (125.0, 1.8126), (250.0, 7.3351), (500.0, 30.019), (875.0, 92.988), (1250.0, 186.19)),
    5e-3: ((50.0, 0.055172), (125.0, 0.34625), (250.0, 1.3919), (500.0, 5.6106), (875.0, 17.354), (1250.0, 35.58)),
}

#: The path (m) of the 3-D frame in unsaturated iron, on which ``LD_GAP_PULL`` is turned into k: the centre line less 0.441 of a limb's
#: width at each of the four corners (the resistance of a square bend is 0.559 squares, the centre line counts one)
LD_GAP_PATH = 2 * ((0.15 - 0.04) + 0.13) - 4 * 0.441 * 0.04

#: The path lengths (m) between which a frame's own lies: the 3-D solver's and the centre line of the shop page's «Height: 17 cm»
LD_PATH_BAND = (LD_GAP_PATH, 0.56)


def _no_factor(gap):
    return coded(ValueError(T("the pull's factor is tabulated for LD's U-core at gaps of {gaps} mm: give k for another",
                              gaps=join([T("{v:.4g}", v=1e3 * v) for v in LD_GAP_PULL]))), "gapped_core.no_factor", gap=gap)


def gap_factor(gap: float):
    """(B (T), k): the pull's factor over B²A/µ₀ at a gap (m) of ``LD_GAP_PULL``, by the circuit's flux density B, ascending (read-only
    arrays). B is that of the circuit with the 3-D frame's own path ``LD_GAP_PATH``: k then holds the fringing and the leakage alone, not
    the difference of two path lengths, which belongs to the calibration of the curve. Another gap: ``gapped_core.no_factor``."""
    g = next((g for g in LD_GAP_PULL if math.isclose(g, gap, rel_tol=1e-9)), None)
    if g is None:
        raise _no_factor(gap)
    return _gap_table(g)


@functools.lru_cache(maxsize=None)
def _gap_table(gap: float):
    core = GappedCore(CoreGeometry("ld_562_11_3d", Ae=LD_U_CORE.Ae, le=LD_GAP_PATH, basis="LD_GAP_PATH"), gap, k=1.0)
    rows = LD_GAP_PULL[gap]
    B = np.array([core.advance(F) for F, _ in rows])
    k = np.array([P for _, P in rows]) * MU0 / (B * B * LD_U_CORE.Ae)
    for v in (B, k):                                           # one pair for every caller
        v.setflags(write=False)
    return B, k


class GappedCore:
    """An electromagnet: a hysteretic core of ``geometry`` closed by its yoke over two equal air gaps ``gap`` (m) in series,

        H l_e + 2 g B/µ₀ = N I,      B the hysteretic B(H) of the material (default LD's fitted iron).

    ``advance`` moves the current and ``set_gap`` the gap; the state is the cells' fields, at every gap (a gap does not make iron
    single-valued: it only leaves less remanence, −2gB/(µ₀l_e) working against it). At a fixed gap H is a rising function of N I, at
    a fixed N I a monotone function of g, so one step of either, however long, is exact (``PinningHysteresis.update``): only the
    reversals matter, and they are kept (``path``).

    ``pull`` is the force (N) between core and yoke, both faces together: k B²A/µ₀, which with k = 1 is −∂W/∂g of the
    circuit (test). ``k``: None — for LD's core at a gap of ``LD_GAP_PULL``, from ``gap_factor``, linear in |B| and constant below its
    first point, and 1 at contact (g = 0; an ideal joint: what gap a real one has is in LD's loop, which was measured
    through it); a number, or a function of |B|. Another gap or frame without a given k is refused, and so is a |B| beyond the
    table (``gapped_core.no_factor``); the state itself is computed at any gap. The table ends at 1250 A on the rising curve: every
    cycle within ±1250 A at a fixed gap stays inside it, but **a gap opened at the full current does not**: the iron then keeps more
    flux than the rising curve has at that gap (0.3 to 11 % beyond the table's last B, from contact at 1250 A to each of the five
    gaps), and ``pull`` and ``pull_band`` are refused there; at 1000 A from contact they answer at every gap.

    **How good the pull is.** (1) The absolute value: LD does not print the path length on which its loop's H axis rests.
    ``pull_band`` runs the same history with the two ends of ``LD_PATH_BAND``, and so does ``release_band`` for the current at
    which a weight falls, which hangs on the path much more: −60 mA at contact after 2.5 A in 500 turns is −52 to −71, −21 mA
    through 0.1 mm is −12 to −31, while the pull held at contact has no band at all (B at H = 0 does not know the path). With
    0.409 m the circuit reproduces the 3-D solver's pull on the rising curve (by construction); the default 0.48 m, which
    returns LD's loop from its curve, pulls 1–7 % less at 0.5–5 mm and 8–18 % less at 0.1 mm.
    (2) The grid of the 3-D table: see ``LD_GAP_PULL``. (3) k is made on the rising curve. On the way
    back the design's second method (the descending branch as the local law in 3-D, its ``s29_gap_factor_2.txt``) finds the same k at
    the same flux within 1 % with a current of 0.25 A or more in 500 turns; with the current off less flux leaks and k is 2–13 % too
    low (0.1–2 mm). (4) Beyond |B| = 0.99 T the material is extrapolated (``extrapolated``). Left out: eddy currents (a slow
    current), the yoke's tilt, unequal gaps, the friction of the joint."""

    def __init__(self, geometry: CoreGeometry = LD_U_CORE, gap: float = 0.0, k=None, material: PinningHysteresis | None = None):
        if not (k is None or callable(k) or (np.isscalar(k) and math.isfinite(k) and k > 0)):
            raise _bad(T("the pull's factor is a number > 0 or a function of the flux density"))
        self.shape, self.k, self._ld = geometry, k, material is None
        self.material = ld_material() if material is None else material
        self.demagnetise(gap)

    def demagnetise(self, gap: float | None = None) -> None:
        """The demagnetised state without a current (at ``gap``; default the present one)."""
        if gap is not None and not (math.isfinite(gap) and gap >= 0):
            raise _bad(T("an electromagnet's gap must be ≥ 0"))
        self.gap = self.gap if gap is None else float(gap)
        self.h = self.material.demagnetised()
        self.H = self.B = self.NI = 0.0
        self._cache = self.material.state_cache(self.h)
        self.path = [(0.0, self.gap)]

    def _move(self, NI: float, gap: float) -> float:
        le, c = self.shape.le, 2.0 * gap / MU0
        m, h = self.material, self.h.tolist()
        H = self.H
        B, dB, hn = m._B1(H, h, self._cache)
        f = H * le + c * B - NI
        s = le + 2.0 * gap                                     # the least slope of f: B rises at least by µ₀H
        lo, hi = (H - f / s, H) if f > 0 else (H, H - f / s)
        tol = 8 * _EPS * (abs(NI) + abs(H) * le + c * (abs(B) + m.J_sat))
        for _ in range(200):
            if abs(f) <= tol or hi - lo <= 4 * _EPS * (abs(H) + 1.0):
                break
            Hn = H - f / (le + c * dB)
            H = Hn if lo < Hn < hi else 0.5 * (lo + hi)
            B, dB, hn = m._B1(H, h, self._cache)
            f = H * le + c * B - NI
            if f > 0:
                hi = H
            else:
                lo = H
        else:
            raise coded(RuntimeError(T("the inverse hysteresis model did not converge (largest residual {r:.3g} T)",
                                       r=abs(f) / max(c, le))), "hysteresis.no_convergence")
        self.h, self.H, self.B, self.NI, self.gap = np.array(hn, float), float(H), float(B), float(NI), float(gap)
        self._cache = m.state_cache(self.h)
        self.path.append((self.NI, self.gap))
        if len(self.path) > 2:                                 # a point passed on the way is no reversal
            (a, p), (b, q), (d, r) = self.path[-3:]
            if p == q == r and (b - a) * (d - b) >= 0:
                del self.path[-2]
        return self.B

    def advance(self, NI: float) -> float:
        """Bring the magnetomotive force to ``NI`` (A, the turns times the current) monotonically; returns B (T)."""
        if not math.isfinite(NI):
            raise _bad(T("an electromagnet needs a finite magnetomotive force"))
        return self._move(float(NI), self.gap)

    def set_gap(self, gap: float) -> float:
        """Open or close the gaps to ``gap`` (m) at the present current; returns B (T)."""
        if not (math.isfinite(gap) and gap >= 0):
            raise _bad(T("an electromagnet's gap must be ≥ 0"))
        return self._move(self.NI, float(gap))

    def sweep(self, NI_path):
        """(B, pull): along a path of magnetomotive forces from the present state."""
        out = [(self.advance(F), self.pull()) for F in np.asarray(NI_path, float).ravel()]
        return tuple(np.array(v) for v in zip(*out)) if out else (np.zeros(0), np.zeros(0))

    def factor(self, B: float | None = None) -> float:
        """k at |B| (default the present one) and the present gap."""
        b = abs(self.B if B is None else B)
        if callable(self.k):
            return float(self.k(b))
        if self.k is not None:
            return float(self.k)
        if self.gap == 0.0:
            return 1.0
        if not (self._ld and self._ld_frame()):
            raise _no_factor(self.gap)
        x, k = gap_factor(self.gap)
        if b > x[-1] * (1 + 1e-9):
            raise coded(ValueError(T("{B:.3g} T is beyond the table of the pull's factor (up to {m:.3g} T)", B=b, m=float(x[-1]))),
                        "gapped_core.no_factor", B=b, gap=self.gap)
        return float(np.interp(b, x, k))

    def pull(self, B: float | None = None) -> float:
        """The force (N) that holds the yoke, both faces together, in the present state (or at another flux density B)."""
        b = self.B if B is None else B
        return self.factor(b) * b * b * self.shape.Ae / MU0

    def _ld_frame(self) -> bool:
        """Whether the frame is LD's: its section, and a path within ``LD_PATH_BAND``."""
        lo, hi = LD_PATH_BAND
        return math.isclose(self.shape.Ae, LD_U_CORE.Ae) and lo - 1e-9 <= self.shape.le <= hi + 1e-9

    def _band_frames(self) -> list:
        """The same history on the frames of ``LD_PATH_BAND``'s two paths."""
        if not self._ld_frame():
            raise _bad(T("the band of the path length is the one of LD's U-core: this core has another section or path"))
        out = []
        for le in LD_PATH_BAND:
            c = GappedCore(CoreGeometry(self.shape.key, self.shape.Ae, le, self.shape.basis), self.path[0][1], self.k,
                           None if self._ld else self.material)
            for NI, gap in self.path[1:]:
                c._move(NI, gap)
            out.append(c)
        return out

    def pull_band(self) -> tuple:
        """(low, high) of the pull (N): the same history on the frames of ``LD_PATH_BAND``'s paths (LD's core only: another frame is
        refused). At contact without a current it closes to one number, but the current that then releases the yoke does
        not: ``release_band``."""
        F = [self.pull(), *(c.pull() for c in self._band_frames())]
        return min(F), max(F)

    def release_band(self, weight: float) -> tuple:
        """(low, high) of ``release`` (A) over ``LD_PATH_BAND`` (LD's core only), the same history on each path. Where one of the two
        frames does not hold the weight now, the yoke has fallen there on the way: that end is the present magnetomotive force."""
        F = [self.release(weight), *(c.release(weight) if c.pull() >= weight else c.NI for c in self._band_frames())]
        return min(F), max(F)

    @property
    def extrapolated(self) -> bool:
        """Whether |B| lies beyond the drawn loop (``LD_LOOP_BMAX``): the fitted cells continue it."""
        return abs(self.B) > LD_LOOP_BMAX

    def release(self, weight: float) -> float:
        """The magnetomotive force (A) at which the pull has fallen to ``weight`` (N) when the current is taken back from the
        present state (and on through zero): against the present B, so < 0 where the remanence alone holds the weight. The state is
        not changed. Refused when the yoke is not held now."""
        W = float(weight)
        if not (0.0 < W <= self.pull()):
            raise _bad(T("a weight > 0 that the electromagnet holds now is needed"))
        b = brentq(lambda x: self.pull(x) - W, 0.0, abs(self.B), xtol=1e-14, rtol=4 * _EPS)
        B = math.copysign(b, self.B)
        H, _, _ = self.material._H_of_B1(B, self.h, self.H, Lh=self._cache)
        return H * self.shape.le + 2.0 * self.gap * B / MU0


# ------------------------------------------------------------------------------------------------------------------
# the transformer on an iron core, and its element

class IronTransformer(Transformer):
    """Windings on an ``IronCore`` (``circuit_devices.Transformer``'s equations: v_ak − v_bk = R_k i_k + d/dt(L_σk i_k
    + N_k Φ)) with the core's hysteretic mmf and its eddy currents as a shorted one-turn winding, internal unknown
    i_e after Φ: 0 = R_e i_e + dΦ/dt, and the mmf balance F(Φ) = Σ N_k i_k + i_e. The hysteresis state advances by
    ``commit`` (an accepted step); the ledger's dissipation is Σ R_k i_k² + R_e i_e² as a power and the hysteresis
    energy from ``commit``."""

    def __init__(self, turns, resistances, leakages, core: IronCore, title=None):
        if not isinstance(core, IronCore):
            raise _bad(T("an iron-core transformer needs an IronCore"))
        super().__init__(turns, resistances, leakages, core=core, title=title)
        self.eddy = core.k_eddy > 0
        if self.eddy:
            self.internal = self.internal + ("ie",)
            self.internal_kinds = self.internal_kinds + (("ie", "i", None),)

    def evaluate(self, x, t: float = 0.0):
        x = np.asarray(x, float)
        W = len(self.N)
        p = 3 * W                       # the flux's row and column
        n = p + 1 + (1 if self.eddy else 0)
        f, q = np.zeros(n), np.zeros(n)
        jf, jq = np.zeros((n, n)), np.zeros((n, n))
        phi = x[p]
        F, dF = self.core.mmf(phi)
        for k in range(W):
            ia, ib, ii = 2 * k, 2 * k + 1, 2 * W + k
            cur = x[ii]
            f[ia], f[ib] = cur, -cur
            jf[ia, ii], jf[ib, ii] = 1.0, -1.0
            f[ii] = self.R[k] * cur - (x[ia] - x[ib])
            jf[ii, ii], jf[ii, ia], jf[ii, ib] = self.R[k], -1.0, 1.0
            q[ii] = self.Ls[k] * cur + self.N[k] * phi
            jq[ii, ii], jq[ii, p] = self.Ls[k], self.N[k]
        f[p] = F - sum(self.N[k] * x[2 * W + k] for k in range(W))
        jf[p, p] = dF
        for k in range(W):
            jf[p, 2 * W + k] = -self.N[k]
        if self.eddy:
            e = p + 1
            f[p] -= x[e]
            jf[p, e] = -1.0
            f[e] = self.core.R_eddy * x[e]
            jf[e, e] = self.core.R_eddy
            q[e] = phi
            jq[e, p] = 1.0
        return f, q, jf, jq

    def dissipated_power(self, x, t: float = 0.0) -> float:
        x = np.asarray(x, float)
        W = len(self.N)
        p = sum(self.R[k] * x[2 * W + k] ** 2 for k in range(W))
        if self.eddy:
            p += self.core.R_eddy * x[3 * W + 1] ** 2
        return float(p)

    def commit(self, x) -> float:
        return self.core.commit(float(np.asarray(x, float)[3 * len(self.N)]))

    def snapshot(self):
        return self.core.snapshot()

    def restore(self, s) -> None:
        self.core.restore(s)

    def core_loss(self, t, phi) -> float:
        raise _bad(T("an iron core's losses are in the run's ledger (hysteresis by commit, eddy currents as a "
                     "winding), not from a loss formula"))


class IronCoreElement(DeviceElement):
    """``circuit_devices.DeviceElement`` with the hysteretic state's calls for the solver: ``commit(x, t)`` (an
    accepted step: returns the energy dissipated by the hysteresis in it, J), ``snapshot()``, ``restore(s)``."""

    def commit(self, x, t: float = 0.0) -> float:
        return float(self.device.commit(np.asarray(x, float)))

    def snapshot(self):
        return self.device.snapshot()

    def restore(self, s) -> None:
        self.device.restore(s)


def as_iron_element(device: IronTransformer, name: str, *nodes) -> IronCoreElement:
    if len(nodes) != len(device.terminals):
        raise _bad(T("a device needs one node per terminal"))
    return IronCoreElement(device, name, *nodes)


def ld_coil_on_core(coil: str = "562_15", height: float = 0.13, lamination: float = LAMINATION["d"],
                    resistivity: float = LAMINATION["rho"]) -> IronTransformer:
    """One of LD's coils on the closed U-core with yoke: its printed turns and DC resistance, no leakage (stated)."""
    if coil not in LD_COILS:
        raise _bad(T("unknown LD coil {name}", name=str(coil)))
    c = LD_COILS[coil]
    core = IronCore(geometry=u_core_geometry(height), lamination=lamination, resistivity=resistivity)
    return IronTransformer((c["turns"],), (c["R"],), (0.0,), core,
                           title=T("LD coil {name} on the U-core 562 11", name=coil.replace("_", " ")))
