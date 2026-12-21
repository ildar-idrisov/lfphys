# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Sorkin's third-order interference term of a three-aperture set-up from its eight closures, and where it comes from
(RB1 design §3.1, §3.3, §3.5: R03-E1).

**The closures.** Apertures A, B, C; a closure is named by its open apertures: "0" (the closed plate), "A", "B", "C",
"AB", "BC", "AC", "ABC" (any order of the letters is accepted: "CA" is "AC"). Every quantity is computed point by
point on the closures' common grid: positions on a screen or a line, far-field angles — the last axis; leading axes
(energies, say) are carried along, and a "row" is everything at one index of the leading axes.

**From the intensities** P_S (a probability density, a flux through a plane, a count; real):

* ε = P_ABC − P_AB − P_BC − P_AC + P_A + P_B + P_C − P_0 (Sinha et al. 2010, Eq. 4; their equations are numbered
  here as in arXiv:1007.4193v1, Sawant et al. 2014's as in arXiv:1308.2022v2 — the journals' typeset numbering was not
  checked): ``epsilon``;
* the pairwise terms I_jk = P_jk − P_j − P_k + P_0 (Sinha et al. 2010, Eq. 6; their Eq. 2 omits P_0, which vanishes
  for ideal closures without a background): ``pair_terms``. Both are inclusion–exclusion sums over the closures inside
  a set T of apertures, I_T = Σ_{S ⊆ T} (−1)^{|T|−|S|} P_S (``interference_term``), ε = I_ABC;
* κ normalised by the triple pattern's central maximum, κ = ε / I_max (Sawant et al. 2014, Eq. 3: «δ = I_max,
  where I_max is the intensity at the central maximum of the triple slit interference pattern», later «δ = |K_ABC(0)|²,
  where |K_ABC(0)|² is the value of |K_ABC|² at the central maximum»: the peak of the central fringe, which their
  symmetric thin-slit pattern has at the detector position 0; not the pattern's largest value; the ε here is Sinha et
  al.'s, with P_0 — Sawant et al.'s own ε, their Eq. 2, has none, and exceeds it by P_0): ``kappa_sawant``, I_max either
  P_ABC at the centre the caller gives or, with ``peak``, the central fringe's peak found from it
  (``central_maximum``: a thick plate's pattern can be dark at its centre, its central maximum then the peak nearest
  the centre);
* κ normalised point by point by the pairwise terms, κ = ε / δ, δ = |I_AB| + |I_BC| + |I_CA| (Sinha et al. 2010,
  Eqs. 5, 6: «δ is the sum of the absolute values of the double slit interference terms»): ``kappa_sinha``.

**From the amplitudes** A_S (a stationary wave at a point, a far-field amplitude, a wave on a grid; complex or real).
The intensity is a sesquilinear Hermitian form of the amplitude, P_S = Q(A_S, A_S): |A|² by default
(``form=None``), or any form the caller passes (a current through a plane, a flux integrated over time) that is
additive in each argument, Q(a + b, c) = Q(a, c) + Q(b, c), and Hermitian, Q(b, a) = Q(a, b)*: ``intensities``. The
decomposition below needs both; a form that is only Hermitian (Q(a, b) = |a| |b| gives the Born intensities) is
refused by the polarisation check Q(a + b, a + b) = Q(a, a) + Q(b, b) + Q(a, b) + Q(b, a) on two of the given
amplitudes (``sorkin.bad_input``).

* The connected amplitudes c_T, the Möbius inversion over the closures (``connected``; its inverse ``amplitudes``):
  A_S = Σ_{T ⊆ S} c_T, c_T = Σ_{U ⊆ T} (−1)^{|T|−|U|} A_U, T ranging over every subset including the empty one
  (c₀ = A₀, what passes the closed plate). c_j = A_j − A₀ is aperture j's own amplitude; c_jk = A_jk − A_j − A_k + A₀
  is what opening j changes in what passes k (and vice versa) beyond adding its own — the pair's connected ("looped")
  amplitude; c_ABC likewise for the three. On waves (arrays over a grid) c_AB is the looped wave ψ_AB − ψ_A − ψ_B + ψ₀.
* The exact decomposition of ε (``decompose``). Put A_S = Σ_{T ⊆ S} c_T into ε = Σ_S (−1)^{3−|S|} Q(A_S, A_S) and
  exchange the sums: ε = Σ_{T, U} Q(c_T, c_U) Σ_{S ⊇ T ∪ U} (−1)^{3−|S|}; the inner sum is (1 − 1)^{3 − |T ∪ U|}, zero
  unless T ∪ U = ABC. So ε = Σ_{T ∪ U = ABC} Q(c_T, c_U), 27 ordered pairs in 14 terms, four groups::

      ε = |c_ABC|²                                                    "triple"
        + 2 Re Q(c_ABC, c₀ + c_A + c_B + c_C + c_AB + c_BC + c_AC)    "triple_cross"
        + 2 Re [Q(c_A, c_BC) + Q(c_B, c_AC) + Q(c_C, c_AB)]           "looped_pairs"
        + 2 Re [Q(c_AB, c_AC) + Q(c_AB, c_BC) + Q(c_AC, c_BC)]        "pair_pairs"

  Two sets of at most one aperture each cannot cover three: **every term holds a connected amplitude c_T with
  |T| ≥ 2**, and ε vanishes identically for amplitudes affine in the closures (A_S = c₀ + Σ_{j ∈ S} c_j). That includes
  leaky closures: a closed aperture j that still passes ℓ_j, whatever the others do, and a coherent background b give
  A_S = (b + Σ_j ℓ_j) + Σ_{j ∈ S} (a_j − ℓ_j), affine. An incoherent background added to the intensities cancels in ε
  whenever it depends on the states of at most two of the three apertures (the same in every closure, set by one
  aperture, or by a pair, or a sum of such): ε is the third-order inclusion–exclusion sum, and grouping the eight
  closures by their intersection with {j, k} turns it into ± pairs that differ only in the third aperture's state.
  Only a background that depends on all three apertures jointly survives, as its own third-order term. A background
  that depends on both j and k changes I_jk, hence Sinha et al.'s δ; any background changes Sawant et al.'s
  normaliser P_ABC(centre) (review R-E3, E3-6: RB1 design §3.4 (3) said a two-aperture background would not cancel).
  RB1 design §3.3: a mask's leak alone makes no κ; its scattering into the open neighbours, c_jk, does. The same
  argument on a pair's four closures gives
  I_jk = 2 Re Q(c_j, c_k) (the two-path term of ideal closures) + |c_jk|² + 2 Re Q(c_jk, c₀ + c_j + c_k)
  (``decompose(...)["pairs"]``); for any set of apertures ``from_connected``.
* The closures' quality, reported with every κ (``closure_quality``): the leak |c₀|/|c_j| (what passes the closed
  plate against aperture j's own amplitude), the scattering |c_jk|/|c_j| (a pair's connected amplitude against an
  aperture's own), and |c_ABC|/|c_j|.

``analyse`` computes all of it for one set of eight closures. An energy-integrated record (a time-integrated flux of
a packet) has no single amplitude: its κ comes from its intensities, its closures' quality from an amplitude analysis
of the same runs (per energy, e.g. the far field). ε and the decomposition are linear in the form, so an energy
integral of per-energy decompositions decomposes the integrated ε.

**Near-zero denominators.** A quotient whose denominator is not above ``floor`` × its row's scale (the largest
|P_ABC|, or |A_ABC| for the amplitude ratios, along the last axis) is not computed: it is NaN (``np.isfinite`` is the
mask). δ passes near zero where the pairwise terms do (Sawant et al.: Sinha's normalisation «can sometimes lead to false
peaks in the κ as a function of detector position due to the denominator becoming very small»); a slit's own amplitude
vanishes at its diffraction minima. Sawant's normaliser is one value per row that the caller chose: a centre not
above the floor is refused (``sorkin.dark_centre``). The default floor ``FLOOR`` = 10⁻⁶ keeps the round-off a quotient
takes from its inputs (~10⁻¹⁵ of the row's scale) below ~10⁻⁹; inputs known to a worse relative error (one TDSE
run's pattern errs ~10⁻⁴ of its peak, RB1 design §3.2) pass that error as ``floor``. Malformed input (an unknown,
repeated or missing closure, arrays of different shapes, non-finite values, complex intensities, a centre off the axis)
is refused (``sorkin.bad_input``).

**What κ ≠ 0 means here.** The algebra holds for any linear wave equation with the Born rule: a κ ≠ 0 computed by the
engine measures the apparatus's connected amplitudes (closures that change what the other apertures pass), the floor
a test of the Born rule must beat (RB1 design §3.1, rival P2), not a violation of the rule. The eight runs' errors
local to one aperture cancel in ε; what reaches κ is the error of the connected amplitudes (relative) and anything
numerical that couples apertures (§3.4) — the caller's runs share one grid, one time step and one end
(``core.quantum.run_family``).
"""

from __future__ import annotations

import itertools
from typing import Callable

import numpy as np

from lfphys.codes import coded
from lfphys.i18n import T

from .. import backend

ABOUT = {
    "layer": "core", "kind": "method",
    "title": T("Sorkin's third-order interference term from the eight closures of three apertures"),
    "statement": T("From the eight closures of three apertures (A, B, C, AB, BC, AC, ABC and the closed plate): "
                   "ε = P_ABC − P_AB − P_BC − P_AC + P_A + P_B + P_C − P_0; κ = ε / P_ABC(centre) (Sawant et al.) and "
                   "κ = ε / (|I_AB| + |I_BC| + |I_CA|) point by point (Sinha et al. 2010), with the pairwise terms "
                   "I_jk = P_jk − P_j − P_k + P_0. From the amplitudes: the connected amplitudes c_T (A_S = Σ_{T⊆S} "
                   "c_T) and the exact decomposition ε = Σ_{T∪U=ABC} c_T* c_U, every term of which holds a "
                   "connected amplitude of two or three apertures, so ε = 0 exactly for amplitudes affine in the "
                   "closures, leaks included; with every κ the closures' quality: the leak |c₀|/|c_j| and the "
                   "scattering |c_jk|/|c_j|."),
    "validity": T("exact algebra of the eight closures for intensities that are a sesquilinear Hermitian form of the "
                  "amplitudes "
                  "(the Born rule); a κ ≠ 0 of a linear wave equation is the apparatus's (its connected amplitudes), "
                  "not a violation of the Born rule; a quotient whose denominator is not above the floor (10⁻⁶ of its "
                  "row's scale by default) is flagged as not computed; the inputs' own errors are the caller's"),
    "basis": ["Sorkin, Mod. Phys. Lett. A 9, 3119 (1994)",
              T("Sinha, Couteau, Jennewein, Laflamme, Weihs, Science 329, 418 (2010); Eqs. 4–6 as numbered in "
                "arXiv:1007.4193v1, where they were read (ε, κ = ε/δ, δ the sum of the pairwise terms' absolute "
                "values)"),
              T("Sawant, Samuel, Sinha, Sinha, Sinha, PRL 113, 120406 (2014); Eq. 3 as numbered in arXiv:1308.2022v2, "
                "where it was read (κ normalised by the triple pattern's central maximum)"),
              T("RB1 design (2026-12-14), §3.1, §3.3, §3.5: the connected amplitudes and the closures' quality")],
    "conflicts": [],
}

APERTURES = "ABC"
FLOOR = 1e-6
_HERMITIAN = 1e-10  # the largest |Im Q(A, A)| a Hermitian form may leave, relative to the largest |Re Q(A, A)|


def _subsets(apertures: str) -> list[str]:
    """Every subset of the apertures by its name: by size, then in the apertures' order; "0" for the empty one."""
    return ["".join(c) or "0" for k in range(len(apertures) + 1) for c in itertools.combinations(apertures, k)]


CLOSURES = tuple(_subsets(APERTURES))  # ("0", "A", "B", "C", "AB", "AC", "BC", "ABC")
PAIRS = ("AB", "AC", "BC")


def _bad(text) -> ValueError:
    return coded(ValueError(text), "sorkin.bad_input")


def _members(name: str) -> frozenset:
    return frozenset() if name == "0" else frozenset(name)


def _apertures(apertures) -> str:
    if not (isinstance(apertures, str) and apertures and apertures.isalpha() and apertures.isupper()
            and len(set(apertures)) == len(apertures)):
        raise _bad(T("Sorkin's κ: the apertures are distinct capital letters, at least one (got {got})",
                     got=str(apertures)))
    return apertures


def _name(key, apertures: str) -> str:
    """The canonical name of a closure: its open apertures in the apertures' order, "0" for none."""
    k = key if isinstance(key, str) else None
    if k is not None and k in ("0", ""):
        return "0"
    if k is None or len(set(k)) != len(k) or any(ch not in apertures for ch in k):
        raise _bad(T("Sorkin's κ: unknown closure {key} (a closure is named by its open apertures among {apertures}, "
                     "“0” for none)", key=str(key), apertures=apertures))
    return "".join(a for a in apertures if a in k)


def _floor(floor) -> float:
    f = float(floor) if isinstance(floor, (int, float, np.floating, np.integer)) and not isinstance(floor, bool) \
        else float("nan")
    if not 0.0 < f < 1.0:
        raise _bad(T("Sorkin's κ: the floor of a denominator is a number between 0 and 1 (got {floor})",
                     floor=str(floor)))
    return f


def _closures(data, apertures: str, kind: str, need=None) -> dict:
    """{canonical name: ndarray} of a mapping of closures: ``kind`` "amplitude" (complex128) or "intensity" (float64);
    every closure of ``need`` (default: every subset of the apertures) present, all arrays of one shape and finite."""
    if not hasattr(data, "items"):
        raise _bad(T("Sorkin's κ: the closures are a mapping of their names to arrays"))
    out, first = {}, None
    for key, val in data.items():
        name = _name(key, apertures)
        if name in out:
            raise _bad(T("Sorkin's κ: the closure {key} is given twice", key=name))
        a = backend.to_numpy(val)
        if a.dtype.kind not in "iufc":
            raise _bad(T("Sorkin's κ: the values of the closure {key} are not numbers", key=name))
        if kind == "intensity":
            if a.dtype.kind == "c":
                raise _bad(T("Sorkin's κ: intensities are real (the closure {key} is complex)", key=name))
            a = a.astype(np.float64)
        else:
            a = a.astype(np.complex128)
        if a.size == 0:
            raise _bad(T("Sorkin's κ: the closure {key} has no values", key=name))
        if first is None:
            first = (name, a.shape)
        elif a.shape != first[1]:
            raise _bad(T("Sorkin's κ: the closures' arrays differ in shape ({key}: {shape}; {first}: {shape0})",
                         key=name, shape=str(a.shape), first=first[0], shape0=str(first[1])))
        if not np.all(np.isfinite(a)):
            raise _bad(T("Sorkin's κ: the values of the closure {key} are not finite", key=name))
        out[name] = a
    need = _subsets(apertures) if need is None else list(need)
    missing = [n for n in need if n not in out]
    if missing:
        raise _bad(T("Sorkin's κ: the closures {missing} are missing", missing=missing))
    return out


def _scale(a: np.ndarray) -> np.ndarray:
    """The row's scale: the largest |a| along the last axis (kept for broadcasting); |a| for a single value."""
    m = np.abs(a)
    return m if m.ndim == 0 else m.max(axis=-1, keepdims=True)


def _quotient(num, den, ok):
    """num / den where ``ok``, NaN elsewhere (no warning from the flagged points)."""
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(ok, np.divide(num, np.where(ok, den, 1.0)), np.nan)


# --- from the intensities --------------------------------------------------------------------------------------------
def interference_term(P, of: str = "ABC", apertures: str = APERTURES) -> np.ndarray:
    """The inclusion–exclusion sum over the closures inside the set ``of``: I_T = Σ_{S ⊆ T} (−1)^{|T|−|S|} P_S
    (T = "ABC": ε; T = "AB": I_AB = P_AB − P_A − P_B + P_0). ``P``: a mapping of closure names to real arrays of one
    shape (closures outside T are checked and ignored)."""
    apertures = _apertures(apertures)
    t = _name(of, apertures)
    inside = [s for s in _subsets(apertures) if _members(s) <= _members(t)]
    P = _closures(P, apertures, "intensity", need=inside)
    n = len(_members(t))
    out = np.zeros_like(P[t])
    for s in inside:
        out = out + P[s] if (n - len(_members(s))) % 2 == 0 else out - P[s]
    return out


def epsilon(P) -> np.ndarray:
    """ε = P_ABC − P_AB − P_BC − P_AC + P_A + P_B + P_C − P_0 (Sinha et al. 2010, Eq. 4), point by point."""
    return interference_term(P, "ABC")


def pair_terms(P) -> dict:
    """The pairwise interference terms {"AB", "AC", "BC"}: I_jk = P_jk − P_j − P_k + P_0 (Sinha et al. 2010, Eq. 6)."""
    return {p: interference_term(P, p) for p in PAIRS}


def delta_sinha(P) -> np.ndarray:
    """Sinha et al.'s normaliser δ = |I_AB| + |I_BC| + |I_CA| (2010, Eq. 6), point by point."""
    I = pair_terms(P)
    return np.abs(I["AB"]) + np.abs(I["BC"]) + np.abs(I["AC"])


def _centre(centre, n: int) -> int:
    if isinstance(centre, bool) or not isinstance(centre, (int, np.integer)) or not -n <= int(centre) < n:
        raise _bad(T("Sorkin's κ: the centre {i} is not an index of the last axis (length {n})", i=str(centre), n=n))
    return int(centre) % n


def central_maximum(p_abc, centre) -> np.ndarray:
    """The index of the triple pattern's central maximum in each row of ``p_abc`` (P_ABC; rows on the leading axes,
    positions or angles on the last): the peak of the central fringe, found from ``centre`` (an index of the last axis:
    the sample nearest x = 0 or θ = 0) by climbing — ``centre`` itself where neither neighbour exceeds it, else the
    local maximum reached by stepping uphill on each side (a dark centre: the larger of the two peaks that flank it; a
    symmetric pattern's two are equal, the lower index kept on a tie). Sawant et al.'s I_max (2014, Eq. 3) is «the
    intensity at the central maximum of the triple slit interference pattern»: this peak, not the row's largest value
    (a pattern whose central fringe is not its brightest keeps its central fringe). An integer array of the leading
    shape (0-d for one row)."""
    a = np.asarray(backend.to_numpy(p_abc))
    if a.dtype.kind not in "iuf":
        raise _bad(T("Sorkin's κ: the values of the closure {key} are not numbers", key="ABC"))
    if a.ndim == 0 or a.size == 0:
        raise _bad(T("Sorkin's κ: a centre needs arrays with at least one axis"))
    if not np.all(np.isfinite(a)):
        raise _bad(T("Sorkin's κ: the values of the closure {key} are not finite", key="ABC"))
    a = a.astype(np.float64)
    n = a.shape[-1]
    i0 = _centre(centre, n)
    rows = a.reshape(-1, n)
    out = np.empty(rows.shape[0], dtype=np.int64)
    for r, row in enumerate(rows):
        best, bv = i0, row[i0]
        for step in (-1, 1):
            i = i0
            while 0 <= i + step < n and row[i + step] > row[i]:
                i += step
            if row[i] > bv:
                best, bv = i, row[i]
        out[r] = best
    return out.reshape(a.shape[:-1])


def kappa_sawant(P, centre, floor: float = FLOOR, peak: bool = False) -> np.ndarray:
    """κ = ε / I_max: Sinha et al.'s ε (2010, Eq. 4, with P_0) over Sawant et al.'s normaliser (2014, Eq. 3: the
    triple pattern's central maximum; their own ε, Eq. 2, has no P_0 and exceeds this one by P_0, so with a closed
    plate that passes P_0 the two κ differ by P_0 / I_max). ``centre`` an index of the last axis (the sample nearest
    x = 0 or θ = 0), one normaliser per row: with ``peak`` False (the default) I_max = P_ABC(centre), the caller knowing
    the centre to be the central maximum; with ``peak`` True the central fringe's peak found from the centre row by row
    (``central_maximum``: P_ABC(centre) where the centre is a maximum, the peak nearest it where the centre is dark).
    Refused (``sorkin.dark_centre``, data ``rows``: the rows' indices) when I_max is not above ``floor`` × the row's
    largest |P_ABC|."""
    P = _closures(P, APERTURES, "intensity")
    f = _floor(floor)
    eps = epsilon(P)
    pabc = P["ABC"]
    if pabc.ndim == 0:
        raise _bad(T("Sorkin's κ: a centre needs arrays with at least one axis"))
    i = _centre(centre, pabc.shape[-1])
    if peak:
        norm = np.take_along_axis(pabc, central_maximum(pabc, i)[..., None], axis=-1)
    else:
        norm = pabc[..., i:i + 1]
    scale = _scale(pabc)
    dark = ~(norm > f * scale)
    if dark.any():
        rows = [list(map(int, r)) for r in np.argwhere(dark[..., 0])] if dark.ndim > 1 else []
        k = (tuple(rows[0]) if rows else ()) + (0,)
        raise coded(ValueError(T("Sorkin's κ: the triple pattern at the centre, {p:.3g}, is not above {floor:.2g} of "
                                 "its row's largest value {scale:.3g} ({n} of {m} rows): κ would not be resolved; "
                                 "choose a bright centre", p=float(norm[k]), floor=f, scale=float(scale[k]),
                                 n=max(1, len(rows)), m=int(np.prod(pabc.shape[:-1])))),
                    "sorkin.dark_centre", rows=rows, centre=i)
    return eps / norm


def kappa_sinha(P, floor: float = FLOOR) -> np.ndarray:
    """κ = ε / δ point by point, δ = |I_AB| + |I_BC| + |I_CA| (Sinha et al. 2010, Eqs. 5, 6); NaN where δ is not above
    ``floor`` × the row's largest |P_ABC| (a denominator near zero: «false peaks», Sawant et al.)."""
    P = _closures(P, APERTURES, "intensity")
    f = _floor(floor)
    delta = delta_sinha(P)
    return _quotient(epsilon(P), delta, delta > f * _scale(P["ABC"]))


# --- from the amplitudes ---------------------------------------------------------------------------------------------
def _born(a, b):
    return np.conj(a) * b


def _check_form(Q, arrays):
    """Refuse a form that is not additive (the identity behind the decomposition needs Q(Σ c_T, Σ c_U) =
    Σ Q(c_T, c_U)): the polarisation identity Q(a + b, a + b) = Q(a, a) + Q(b, b) + Q(a, b) + Q(b, a) on the two
    largest of the given arrays, to 10⁻¹⁰ of Q(a, a) + Q(b, b). The default |A|² needs no check."""
    if Q is _born:
        return
    big = sorted(arrays, key=lambda v: -float(np.max(np.abs(v), initial=0.0)))[:2]
    if len(big) < 2:
        return
    a, b = big

    def q(u, v):
        return np.asarray(backend.to_numpy(Q(u, v)))
    lhs = q(a + b, a + b)
    rhs = q(a, a) + q(b, b) + q(a, b) + q(b, a)
    scale = float(np.max(np.abs(q(a, a)), initial=0.0)) + float(np.max(np.abs(q(b, b)), initial=0.0))
    dev = float(np.max(np.abs(lhs - rhs), initial=0.0))
    if dev > 1e-10 * scale:
        raise _bad(T("Sorkin's κ: the form is not sesquilinear: Q(a + b, a + b) differs from Q(a, a) + Q(b, b) + "
                     "Q(a, b) + Q(b, a) by {dev:.2e} against {scale:.2e} (the decomposition needs a form additive in "
                     "each argument)", dev=dev, scale=scale))


def intensities(A, form: Callable | None = None) -> dict:
    """The intensities P_S = Q(A_S, A_S) of the eight closures' amplitudes (``form`` Q(a, b), sesquilinear and
    Hermitian: Q(b, a) = Q(a, b)*; default |A|²). Refused when a form leaves an imaginary part above 10⁻¹⁰ of the real
    one, or fails the polarisation check (``_check_form``)."""
    A = _closures(A, APERTURES, "amplitude")
    Q = form or _born
    _check_form(Q, [A[s] for s in CLOSURES])
    out = {}
    for s in CLOSURES:
        q = np.asarray(backend.to_numpy(Q(A[s], A[s])))
        if np.iscomplexobj(q):
            im, re = float(np.max(np.abs(q.imag), initial=0.0)), float(np.max(np.abs(q.real), initial=0.0))
            if im > _HERMITIAN * re:
                raise _bad(T("Sorkin's κ: the form is not Hermitian: Q(A, A) of the closure {key} has an imaginary "
                             "part {im:.2e} against {re:.2e}", key=s, im=im, re=re))
            q = q.real
        out[s] = np.asarray(q, dtype=np.float64)
    return out


def connected(A, apertures: str = APERTURES) -> dict:
    """The connected amplitudes, the Möbius inversion over the closures: {name: c_T} with A_S = Σ_{T ⊆ S} c_T,
    c_T = Σ_{U ⊆ T} (−1)^{|T|−|U|} A_U ("0": c₀ = A₀). ``A``: every closure of ``apertures`` (2ⁿ of them), complex
    or real arrays of one shape (values at points, or waves on a grid). Exact in its arithmetic: an aperture whose
    closure changes nothing gives connected amplitudes that are exactly zero."""
    apertures = _apertures(apertures)
    c = _closures(A, apertures, "amplitude")
    names = _subsets(apertures)
    for j in apertures:  # the fast Möbius transform: one aperture at a time, c[S] −= c[S without j]
        for s in names:
            if j in _members(s):
                c[s] = c[s] - c["".join(a for a in s if a != j) or "0"]
    return {s: c[s] for s in names}


def amplitudes(c, apertures: str = APERTURES) -> dict:
    """The inverse of ``connected``: A_S = Σ_{T ⊆ S} c_T for every closure S."""
    apertures = _apertures(apertures)
    A = _closures(c, apertures, "amplitude")
    names = _subsets(apertures)
    for j in apertures:
        for s in names:
            if j in _members(s):
                A[s] = A[s] + A["".join(a for a in s if a != j) or "0"]
    return {s: A[s] for s in names}


def _pairs_covering(names: list[str], whole: frozenset):
    """The unordered pairs (U, V), U before or equal to V in ``names``, with U ∪ V = whole."""
    for i, u in enumerate(names):
        for v in names[i:]:
            if _members(u) | _members(v) == whole:
                yield u, v


def _term(Q, cu, cv, same: bool) -> np.ndarray:
    q = Q(cu, cv)
    return np.real(q) if same else 2.0 * np.real(q)


def from_connected(c, of: str = "ABC", apertures: str = APERTURES, form: Callable | None = None) -> np.ndarray:
    """The inclusion–exclusion term I_T of the set ``of`` from the connected amplitudes: Σ_{U ∪ V = T} Q(c_U, c_V)
    (U, V ⊆ T; the identity behind ``decompose``; equal to ``interference_term`` of the intensities)."""
    apertures = _apertures(apertures)
    t = _name(of, apertures)
    inside = [s for s in _subsets(apertures) if _members(s) <= _members(t)]
    c = _closures(c, apertures, "amplitude", need=inside)
    Q = form or _born
    _check_form(Q, [c[s] for s in inside])
    return sum(_term(Q, c[u], c[v], u == v) for u, v in _pairs_covering(inside, _members(t)))


def decompose(c, form: Callable | None = None) -> dict:
    """ε grouped by the connected amplitudes (three apertures; ``c`` from ``connected``; ``form`` as in
    ``intensities``): {"terms": {"U,V": the term of the pair (U, V), U ∪ V = ABC: Q(c_U, c_U) when U = V, else
    2 Re Q(c_U, c_V); 14 terms}, "groups": {"triple", "triple_cross", "looped_pairs", "pair_pairs"} (the module's
    docstring), "total": their sum (= ε to round-off), "pairs": {"AB", "AC", "BC": {"direct": 2 Re Q(c_j, c_k),
    "connected": |c_jk|² + 2 Re Q(c_jk, c₀ + c_j + c_k), "total": I_jk}}}. Every term holds a c_T with |T| ≥ 2."""
    c = _closures(c, APERTURES, "amplitude")
    Q = form or _born
    _check_form(Q, [c[s] for s in CLOSURES])
    terms = {f"{u},{v}": _term(Q, c[u], c[v], u == v)
             for u, v in _pairs_covering(list(CLOSURES), frozenset(APERTURES))}
    groups = {
        "triple": terms["ABC,ABC"],
        "triple_cross": sum(terms[f"{s},ABC"] for s in CLOSURES if s != "ABC"),
        "looped_pairs": terms["A,BC"] + terms["B,AC"] + terms["C,AB"],
        "pair_pairs": terms["AB,AC"] + terms["AB,BC"] + terms["AC,BC"],
    }
    pairs = {}
    for p in PAIRS:
        j, k = p
        direct = _term(Q, c[j], c[k], False)
        conn = _term(Q, c[p], c[p], True) + _term(Q, c[p], c["0"] + c[j] + c[k], False)
        pairs[p] = {"direct": direct, "connected": conn, "total": direct + conn}
    total = groups["triple"] + groups["triple_cross"] + groups["looped_pairs"] + groups["pair_pairs"]
    return {"terms": terms, "groups": groups, "total": total, "pairs": pairs}


def closure_quality(c, floor: float = FLOOR) -> dict:
    """The closures' quality from the connected amplitudes ``c`` (three apertures): {"leak": {j: |c₀|/|c_j|},
    "scattering": {"AB": {"A": |c_AB|/|c_A|, "B": |c_AB|/|c_B|}, "AC": …, "BC": …}, "triple": {j: |c_ABC|/|c_j|}},
    point by point; NaN where |c_j| is not above ``floor`` × the row's largest |A_ABC| (a slit's diffraction
    minimum)."""
    c = _closures(c, APERTURES, "amplitude")
    f = _floor(floor)
    mag = {s: np.abs(c[s]) for s in CLOSURES}
    lim = f * _scale(sum(c[s] for s in CLOSURES))  # A_ABC = Σ_T c_T

    def ratio(num: str, j: str):
        return _quotient(mag[num], mag[j], mag[j] > lim)

    return {"leak": {j: ratio("0", j) for j in APERTURES},
            "scattering": {p: {j: ratio(p, j) for j in p} for p in PAIRS},
            "triple": {j: ratio("ABC", j) for j in APERTURES}}


def analyse(A=None, P=None, centre=None, floor: float = FLOOR, form: Callable | None = None,
            peak: bool = False) -> dict:
    """Everything for one set of eight closures, from their amplitudes ``A`` or their intensities ``P`` (one of the
    two), ``centre`` the index of the triple pattern's centre on the last axis, ``peak`` as in ``kappa_sawant`` (False:
    the centre is the central maximum; True: the central fringe's peak found from it):
    {"centre", "norm_index" (the central maximum's index per row: an integer array of the leading shape), "epsilon",
    "pairs" (I_jk), "delta_sinha", "kappa" (Sawant et al.'s), "kappa_sinha" (NaN where δ is flagged), and from
    amplitudes also "intensities", "connected", "decomposition" (``decompose``), "quality" (``closure_quality``)}."""
    if (A is None) == (P is None):
        raise _bad(T("Sorkin's κ: give either the amplitudes or the intensities of the eight closures"))
    f = _floor(floor)
    out = {}
    if A is not None:
        c = connected(A)
        P = intensities(A, form)
        out.update(intensities=P, connected=c, decomposition=decompose(c, form), quality=closure_quality(c, f))
    else:
        P = _closures(P, APERTURES, "intensity")
    kappa = kappa_sawant(P, centre, f, peak)
    i = _centre(centre, P["ABC"].shape[-1])
    norm_index = central_maximum(P["ABC"], i) if peak else np.full(P["ABC"].shape[:-1], i, dtype=np.int64)
    out.update(centre=i, norm_index=norm_index, epsilon=epsilon(P), pairs=pair_terms(P),
               delta_sinha=delta_sinha(P), kappa=kappa, kappa_sinha=kappa_sinha(P, f))
    return out
