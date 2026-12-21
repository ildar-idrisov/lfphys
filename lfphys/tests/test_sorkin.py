# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""lfphys.core.quantum.sorkin (RB1 design §3.5, R03-E1): Sorkin's ε and κ of three apertures in both normalisations,
the pairwise terms, the Möbius inversion into connected amplitudes and the exact grouped decomposition of ε, and the
closures' quality. Checked against hand-computed cases (Sinha et al. 2010's κ = ε/δ, Eqs. 4–6, verified against the
arXiv text), the explicit alternating sums (a second route to the fast transform), the round trip of the inversion,
random amplitudes (the decomposition equals ε to round-off) and affine amplitudes (leaky closures and backgrounds: ε = 0
to round-off; RB1 design §3.3, D-R03b's inline check), incoherent backgrounds of one, two and three apertures, and a
hand case with every group of the decomposition non-zero. Tolerances are 10⁻¹² of the inputs' scale or more (CI's CPUs
change round-off at 10⁻¹⁵), except where ε of affine amplitudes must vanish to 10⁻¹³ (3×10⁻¹³ in D-R03b's check): there
the round-off measured on the development host is 37 times or more below the limit (Sinha's κ: 2.7×10⁻¹⁴ against
10⁻¹²)."""

from __future__ import annotations

import itertools
import math
import warnings

import numpy as np
import pytest

from lfphys.codes import code_of, data_of
from lfphys.core.quantum import sorkin as S


def _names(apertures: str) -> list[str]:
    return ["".join(c) or "0" for k in range(len(apertures) + 1) for c in itertools.combinations(apertures, k)]


def _set(name: str) -> set:
    return set() if name == "0" else set(name)


def _cplx(rng, shape, scale=1.0):
    return scale * (rng.normal(size=shape) + 1j * rng.normal(size=shape))


def _peak(d: dict) -> float:
    return max(float(np.max(np.abs(v))) for v in d.values())


def test_the_closures_are_named_by_their_open_apertures():
    assert S.CLOSURES == ("0", "A", "B", "C", "AB", "AC", "BC", "ABC")
    # any order of the letters, "" for the closed plate
    P = dict(zip(["", "A", "B", "C", "BA", "CA", "CB", "CBA"], [np.full(3, float(i)) for i in range(8)]))
    assert np.all(S.epsilon(P) == 7 - 4 - 6 - 5 + 1 + 2 + 3 - 0)
    I = S.pair_terms(P)
    assert np.all(I["AB"] == 4 - 1 - 2 + 0) and np.all(I["AC"] == 5 - 1 - 3) and np.all(I["BC"] == 6 - 2 - 3)
    assert np.all(S.interference_term(P, "ABC") == S.epsilon(P))
    assert np.all(S.interference_term(P, "A") == 1 - 0) and np.all(S.interference_term(P, "0") == 0)


# --- Sinha et al. 2010 and Sawant et al. 2014: the two normalisations -------------------------------------------------
def test_sinha_2010_normalisation_on_a_hand_computed_case():
    """κ = ε/δ, δ = |I_AB| + |I_BC| + |I_CA|, I_jk = p_jk − p_j − p_k + p_0 (Sinha et al. 2010, Eqs. 4–6,
    arXiv:1007.4193v1 p. 5). Intensities with a destructive pair (I_AB < 0), a background p_0 and the key "CA" as in the
    paper: ε = 2.75 − 0.2 − 3.5 − 2.0 + 1 + 1 + 1 − 0.01 = 0.04; I_AB = 0.2 − 2 + 0.01 = −1.79,
    I_BC = 3.5 − 2 + 0.01 = 1.51, I_CA = 2.0 − 2 + 0.01 = 0.01; δ = 3.31, κ = 0.04/3.31. Without the absolute values
    δ would be −0.27; with Eq. 2's I_jk (no p_0) 3.3, κ = 0.04/3.3: both differ from Eq. 6's far beyond the
    tolerance."""
    p = {"0": 0.01, "A": 1.0, "B": 1.0, "C": 1.0, "AB": 0.2, "BC": 3.5, "CA": 2.0, "ABC": 2.75}
    P = {k: np.array([v]) for k, v in p.items()}
    assert S.epsilon(P)[0] == pytest.approx(0.04, rel=1e-12)
    I = S.pair_terms(P)
    assert (I["AB"][0], I["BC"][0], I["AC"][0]) == pytest.approx((-1.79, 1.51, 0.01), rel=1e-12)
    assert S.delta_sinha(P)[0] == pytest.approx(3.31, rel=1e-12)
    k = S.kappa_sinha(P)[0]
    assert k == pytest.approx(0.04 / 3.31, rel=1e-12)
    assert abs(k - 0.04 / 3.3) > 1e-6 and abs(k - 0.04 / -0.27) > 0.1
    # Sawant et al.'s κ at the same point: ε / P_ABC(centre)
    assert S.kappa_sawant(P, 0)[0] == pytest.approx(0.04 / 2.75, rel=1e-12)


def test_sawant_normalisation_takes_the_centre_of_each_row():
    """κ = ε / P_ABC(centre), one normaliser per row (energies × positions); the leading axes are carried along and a
    row's κ equals the 1-D computation on that row; a negative centre counts from the end."""
    rng = np.random.default_rng(7)
    A = {s: _cplx(rng, (4, 21)) + (2.0 if s == "ABC" else 0.0) for s in S.CLOSURES}
    P = S.intensities(A)
    k = S.kappa_sawant(P, 10)
    assert k.shape == (4, 21)
    eps = S.epsilon(P)
    for r in range(4):
        row = {s: P[s][r] for s in S.CLOSURES}
        assert np.allclose(S.kappa_sawant(row, 10), eps[r] / P["ABC"][r, 10], rtol=1e-12, atol=0)
        assert np.allclose(k[r], S.kappa_sawant(row, 10), rtol=1e-12, atol=0)
    assert np.array_equal(S.kappa_sawant(P, -11), k)
    k3 = S.kappa_sawant({s: np.stack([v, v]) for s, v in P.items()}, 10)  # three axes: 2 × 4 × 21
    assert k3.shape == (2, 4, 21) and np.allclose(k3[1], k, rtol=1e-12, atol=0)


def test_the_central_maximum_is_the_central_fringes_peak():
    """Sawant et al.'s I_max is «the intensity at the central maximum of the triple slit interference pattern» (2014,
    Eq. 3, arXiv:1308.2022v2; later «δ = |K_ABC(0)|², where |K_ABC(0)|² is the value of |K_ABC|² at the central
    maximum»): ``central_maximum`` climbs from the centre to the central fringe's peak, row by row. Hand cases on
    x = −4 … 4 (81 samples, x = 0 the centre, index 40): a bright centre stays the centre (κ with ``peak`` bit for bit
    the κ at the centre); a dark centre 0.02 + x² e^{−x²} flanked by peaks at x = ±1 (0.02 + e^{−1}) with brighter
    outer fringes 3 e^{−4(|x| − 3)²} takes the flanking peak (index 30, x = −1; the lower index on the mirror tie), not
    the outer fringes' larger value 3; a plateau keeps the centre; a slope climbs to its end."""
    x = np.linspace(-4.0, 4.0, 81)
    dark = 0.02 + x * x * np.exp(-x * x) + 3.0 * np.exp(-4.0 * (np.abs(x) - 3.0) ** 2)
    bright = np.exp(-x * x) + 3.0 * np.exp(-4.0 * (np.abs(x) - 3.0) ** 2)
    assert S.central_maximum(bright, 40) == 40
    assert S.central_maximum(dark, 40) == 30 and x[30] == -1.0
    assert dark[30] == dark[50] and abs(dark[30] - 0.02 - math.exp(-1.0)) < 1e-6 and dark.max() > 2.9
    assert S.central_maximum(np.ones(9), 4) == 4                      # a plateau: neither neighbour exceeds it
    assert S.central_maximum(np.arange(9.0), 4) == 8                  # a slope: uphill to its end
    rows = np.stack([bright, dark, bright[::-1]])
    assert S.central_maximum(rows, 40).tolist() == [40, 30, 40]
    assert S.central_maximum(rows[None], -41).shape == (1, 3)         # leading axes kept; a negative centre
    # κ: the rows' ε over their central maxima; a bright row unchanged bit for bit
    rng = np.random.default_rng(11)
    P = {s: rng.uniform(0.1, 0.2, size=(3, 81)) for s in S.CLOSURES}
    P["ABC"] = rows.copy()
    eps = S.epsilon(P)
    k_peak, k_centre = S.kappa_sawant(P, 40, peak=True), S.kappa_sawant(P, 40)
    assert np.array_equal(k_peak[0], k_centre[0]) and np.array_equal(k_peak[2], k_centre[2])
    assert np.allclose(k_peak[1], eps[1] / dark[30], rtol=1e-14, atol=0)
    assert np.all(np.abs(k_peak[1]) < np.abs(k_centre[1]))        # the dark centre's κ is a false peak (Sawant et al.)
    an = S.analyse(P=P, centre=40, peak=True)
    assert an["norm_index"].tolist() == [40, 30, 40] and np.array_equal(an["kappa"], k_peak) and an["centre"] == 40
    assert S.analyse(P=P, centre=40)["norm_index"].tolist() == [40, 40, 40]
    # a row dark everywhere is refused with peak too; malformed input is refused
    P["ABC"] = np.vstack([rows[:2], np.zeros(81)])
    assert code_of(_raises(S.kappa_sawant, P, 40, peak=True)) == "sorkin.dark_centre"
    for bad in (np.float64(1.0), np.array([]), np.array([1.0, np.nan, 1.0]), np.array(["a", "b"])):
        assert code_of(_raises(S.central_maximum, bad, 0)) == "sorkin.bad_input"
    assert code_of(_raises(S.central_maximum, bright, 81)) == "sorkin.bad_input"


def _raises(fn, *args, **kw):
    with pytest.raises(ValueError) as e:
        fn(*args, **kw)
    return e.value


# --- the Möbius inversion ---------------------------------------------------------------------------------------------
@pytest.mark.parametrize("apertures", ["A", "AB", "ABC", "ABCD"])
def test_mobius_inversion_round_trip_and_the_explicit_sums(apertures):
    """c_T by the fast transform equals the explicit alternating sum Σ_{U⊆T} (−1)^{|T|−|U|} A_U, and ``amplitudes``
    (A_S = Σ_{T⊆S} c_T) gives the amplitudes back, to round-off, for any number of apertures."""
    rng = np.random.default_rng(len(apertures))
    names = _names(apertures)
    A = {s: _cplx(rng, (3, 17)) for s in names}
    c = S.connected(A, apertures)
    assert list(c) == names
    scale = _peak(A)
    for t in names:
        ref = sum((-1) ** (len(_set(t)) - len(_set(u))) * A[u] for u in names if _set(u) <= _set(t))
        assert np.max(np.abs(c[t] - ref)) <= 1e-12 * scale, t
    back = S.amplitudes(c, apertures)
    assert max(float(np.max(np.abs(back[s] - A[s]))) for s in names) <= 1e-12 * scale
    # and the other way round: connected amplitudes chosen first
    c0 = {s: _cplx(rng, (5,)) for s in names}
    c1 = S.connected(S.amplitudes(c0, apertures), apertures)
    assert max(float(np.max(np.abs(c1[s] - c0[s]))) for s in names) <= 1e-12 * _peak(c0)


def test_connected_amplitudes_of_waves_are_the_looped_waves():
    """On waves (arrays over a 2-D grid) c_AB is the looped wave ψ_AB − ψ_A − ψ_B + ψ₀ and c₀ the closed plate's."""
    rng = np.random.default_rng(11)
    psi = {s: _cplx(rng, (6, 8)) for s in S.CLOSURES}
    c = S.connected(psi)
    assert np.array_equal(c["0"], psi["0"])
    assert np.allclose(c["AB"], psi["AB"] - psi["A"] - psi["B"] + psi["0"], rtol=0, atol=1e-12 * _peak(psi))
    assert np.allclose(c["ABC"], psi["ABC"] - psi["AB"] - psi["BC"] - psi["AC"] + psi["A"] + psi["B"] + psi["C"]
                       - psi["0"], rtol=0, atol=1e-12 * _peak(psi))


# --- the decomposition of ε -------------------------------------------------------------------------------------------
def test_the_decomposition_reproduces_epsilon_for_random_amplitudes():
    """ε = Σ_{T∪U=ABC} c_T* c_U (14 terms in four groups) and I_jk = 2 Re c_j* c_k + |c_jk|² + 2 Re c_jk*(c₀ + c_j +
    c_k) equal the intensities' alternating sums to round-off, for 200 random sets whose connected amplitudes span five
    decades of size (energies × positions)."""
    rng = np.random.default_rng(2026)
    worst = 0.0
    for _ in range(200):
        mags = 10.0 ** rng.uniform(-4.0, 1.0, size=len(S.CLOSURES))
        c = {t: _cplx(rng, (2, 40), m) for t, m in zip(S.CLOSURES, mags)}
        A = S.amplitudes(c)
        P = S.intensities(A)
        scale = _peak(P)
        eps = S.epsilon(P)
        d = S.decompose(S.connected(A))
        assert len(d["terms"]) == 14 and set(d["groups"]) == {"triple", "triple_cross", "looped_pairs", "pair_pairs"}
        worst = max(worst, float(np.max(np.abs(d["total"] - eps))) / scale)
        assert np.max(np.abs(sum(d["terms"].values()) - d["total"])) <= 1e-12 * scale
        assert np.max(np.abs(S.from_connected(c) - eps)) <= 1e-12 * scale
        I = S.pair_terms(P)
        for p in S.PAIRS:
            assert np.max(np.abs(d["pairs"][p]["total"] - I[p])) <= 1e-12 * scale
            assert np.max(np.abs(S.from_connected(c, p) - I[p])) <= 1e-12 * scale
    assert worst <= 1e-12


def test_the_identity_holds_for_four_apertures():
    """The fourth-order term I_ABCD = Σ_{S⊆ABCD} (−1)^{4−|S|} P_S equals Σ_{T∪U=ABCD} c_T* c_U (the same exchange of
    sums)."""
    rng = np.random.default_rng(4)
    names = _names("ABCD")
    A = {s: _cplx(rng, (30,)) for s in names}
    P = {s: np.abs(a) ** 2 for s, a in A.items()}
    c = S.connected(A, "ABCD")
    lhs = S.interference_term(P, "ABCD", "ABCD")
    assert np.max(np.abs(S.from_connected(c, "ABCD", "ABCD") - lhs)) <= 1e-12 * _peak(P)
    assert np.max(np.abs(lhs)) > 1.0  # not trivially zero


def test_every_term_of_epsilon_holds_a_connected_amplitude_of_two_or_three_apertures():
    """Structure: the 14 terms are the unordered pairs (T, U) covering ABC, and in each max(|T|, |U|) ≥ 2; with every
    c_T of |T| ≥ 2 set to zero every term, and ε, is zero — exactly in the decomposition's arithmetic."""
    d = S.decompose({t: np.ones(3, complex) for t in S.CLOSURES})
    assert len(d["terms"]) == 14
    for key in d["terms"]:
        u, v = key.split(",")
        assert _set(u) | _set(v) == set("ABC") and max(len(_set(u)), len(_set(v))) >= 2, key
    rng = np.random.default_rng(5)
    c = {t: (_cplx(rng, (50,)) if len(_set(t)) < 2 else np.zeros(50, complex)) for t in S.CLOSURES}
    d = S.decompose(c)
    assert all(np.all(v == 0.0) for v in d["terms"].values()) and np.all(d["total"] == 0.0)
    for p in S.PAIRS:
        assert np.all(d["pairs"][p]["connected"] == 0.0)
    P = S.intensities(S.amplitudes(c))
    assert np.max(np.abs(S.epsilon(P))) <= 1e-13 * _peak(P)


def test_a_hand_computed_decomposition():
    """c_A = c_B = c_C = 1, c_AB = 0.1, every other c_T = 0: A_AB = 2.1, A_BC = A_AC = 2, A_ABC = 3.1;
    ε = 9.61 − 4.41 − 4 − 4 + 3 = 0.2 = 2 Re c_C* c_AB (the looped pair C·AB alone);
    I_AB = 4.41 − 2 = 2.41 = 2 (direct) + 0.01 + 0.4 (connected); the leak 0, the scattering |c_AB|/|c_A| = 0.1."""
    c = {t: np.array([0.0 + 0.0j]) for t in S.CLOSURES}
    for t, v in (("A", 1.0), ("B", 1.0), ("C", 1.0), ("AB", 0.1)):
        c[t] = np.array([v + 0.0j])
    A = S.amplitudes(c)
    assert (A["AB"][0], A["BC"][0], A["AC"][0], A["ABC"][0]) == pytest.approx((2.1, 2.0, 2.0, 3.1), rel=1e-12)
    r = S.analyse(A=A, centre=0)
    assert r["epsilon"][0] == pytest.approx(0.2, rel=1e-12)
    g = r["decomposition"]["groups"]
    assert g["looped_pairs"][0] == pytest.approx(0.2, rel=1e-12)
    assert r["decomposition"]["terms"]["C,AB"][0] == pytest.approx(0.2, rel=1e-12)
    assert g["triple"][0] == 0.0 and g["triple_cross"][0] == 0.0 and g["pair_pairs"][0] == 0.0
    pab = r["decomposition"]["pairs"]["AB"]
    assert (pab["direct"][0], pab["connected"][0], r["pairs"]["AB"][0]) == pytest.approx((2.0, 0.41, 2.41), rel=1e-12)
    q = r["quality"]
    assert q["leak"]["A"][0] == 0.0 and q["scattering"]["AB"]["A"][0] == pytest.approx(0.1, rel=1e-12)
    assert q["scattering"]["AC"]["C"][0] == 0.0 and q["triple"]["B"][0] == 0.0
    assert r["kappa"][0] == pytest.approx(0.2 / 3.1 ** 2, rel=1e-12)


def test_a_hand_computed_decomposition_with_every_group_non_zero():
    """c₀ = 0.1, c_A = c_B = c_C = 1, c_AB = 0.1, c_AC = 0.2, c_BC = 0, c_ABC = 0.05 (review R-E3, E3-3):
    A_0 = 0.1, A_j = 1.1, A_AB = 2.2, A_AC = 2.3, A_BC = 2.1, A_ABC = 3.45;
    ε = 11.9025 − 4.84 − 5.29 − 4.41 + 3 × 1.21 − 0.01 = 0.9825 = triple 0.0025 (|c_ABC|²) + triple_cross 0.34
    (2 × 0.05 × 3.4) + looped_pairs 0.6 (2 (c_B c_AC + c_C c_AB)) + pair_pairs 0.04 (2 c_AB c_AC), four different
    values; I_AB = 2 + 0.01 + 0.42 = 2.43, I_AC = 2 + 0.04 + 0.84 = 2.88, I_BC = 2."""
    vals = {"0": 0.1, "A": 1.0, "B": 1.0, "C": 1.0, "AB": 0.1, "AC": 0.2, "BC": 0.0, "ABC": 0.05}
    c = {t: np.array([v + 0.0j]) for t, v in vals.items()}
    A = S.amplitudes(c)
    assert [A[s][0].real for s in ("0", "A", "AB", "AC", "BC", "ABC")] == pytest.approx([0.1, 1.1, 2.2, 2.3, 2.1, 3.45],
                                                                                        rel=1e-12)
    r = S.analyse(A=A, centre=0)
    d = r["decomposition"]
    g = {k: float(v[0]) for k, v in d["groups"].items()}
    assert g == pytest.approx({"triple": 0.0025, "triple_cross": 0.34, "looped_pairs": 0.6, "pair_pairs": 0.04},
                              rel=1e-12)
    assert r["epsilon"][0] == pytest.approx(0.9825, rel=1e-12) and d["total"][0] == pytest.approx(0.9825, rel=1e-12)
    terms = {k: float(v[0]) for k, v in d["terms"].items()}
    assert terms["0,ABC"] == pytest.approx(0.01, rel=1e-12) and terms["B,AC"] == pytest.approx(0.4, rel=1e-12)
    assert terms["C,AB"] == pytest.approx(0.2, rel=1e-12) and terms["AB,AC"] == pytest.approx(0.04, rel=1e-12)
    assert terms["A,BC"] == 0.0 and terms["AB,BC"] == 0.0
    for p, ref in (("AB", 2.43), ("AC", 2.88), ("BC", 2.0)):
        assert r["pairs"][p][0] == pytest.approx(ref, rel=1e-12) and d["pairs"][p]["total"][0] == pytest.approx(ref)
    q = r["quality"]
    assert q["leak"]["B"][0] == pytest.approx(0.1, rel=1e-12) and q["triple"]["C"][0] == pytest.approx(0.05, rel=1e-12)
    assert q["scattering"]["AC"]["C"][0] == pytest.approx(0.2, rel=1e-12)


def test_the_flags_follow_the_floor_relative_to_the_triple_pattern():
    """The quality ratios: a slit's own amplitude at 10⁻⁹ of the row's scale (not exactly zero) is flagged (NaN) at the
    default floor 10⁻⁶ and computed at a floor of 10⁻¹². Sinha's κ: δ is compared with the row's largest |P_ABC|, not
    with the largest δ — a row whose pairwise terms are all tiny against the pattern is flagged throughout."""
    c = {t: np.zeros(3, complex) for t in S.CLOSURES}
    c["A"] = np.array([1.0, 1e-9, 1.0]) + 0j
    c["B"], c["C"] = np.ones(3) + 0j, np.ones(3) + 0j
    c["0"], c["AB"] = np.full(3, 0.01 + 0j), np.full(3, 0.02 + 0j)
    q = S.closure_quality(c)
    assert np.isnan(q["leak"]["A"][1]) and np.isfinite(q["leak"]["A"][[0, 2]]).all()
    q12 = S.closure_quality(c, floor=1e-12)
    assert q12["leak"]["A"][1] == pytest.approx(0.01 / 1e-9, rel=1e-9)
    assert q12["scattering"]["AB"]["A"][1] == pytest.approx(0.02 / 1e-9, rel=1e-9)
    P = {s: np.full(2, 1.0 if len(_set(s)) == 1 else 0.0) for s in S.CLOSURES}
    P["ABC"] = np.full(2, 9.0)
    P["AB"], P["AC"], P["BC"] = np.array([2.0 + 1e-7, 2.0 + 1e-6]), np.full(2, 2.0), np.full(2, 2.0)
    assert S.delta_sinha(P) == pytest.approx([1e-7, 1e-6], rel=1e-6)
    assert np.isnan(S.kappa_sinha(P)).all()  # both δ ≤ 10⁻⁶ × max P_ABC = 9×10⁻⁶
    assert np.isfinite(S.kappa_sinha(P, floor=1e-8)).all()


def test_incoherent_backgrounds_of_at_most_two_apertures_cancel():
    """A background added to ideal-closure intensities that depends on the states of one aperture, of two, or of each
    pair (any function of S ∩ {j, k}) cancels in ε to round-off; one that depends on all three apertures jointly
    survives as its own third-order term (review R-E3, E3-6: RB1 design §3.4 (3) said a two-aperture background would
    not cancel). A two-aperture background changes that pair's I_jk."""
    rng = np.random.default_rng(19)
    a = {j: 1.0 + _cplx(rng, 40, 0.3) for j in "ABC"}
    A = {s: 0.1 + sum((a[j] for j in _set(s)), np.zeros(40, complex)) for s in S.CLOSURES}
    P0 = S.intensities(A)
    scale = _peak(P0)

    def background(groups):
        tables = []
        for grp in groups:
            tab = {frozenset(sub): rng.uniform(0.0, 0.5, 40) for k in range(len(grp) + 1)
                   for sub in itertools.combinations(grp, k)}
            tables.append((set(grp), tab))
        return {s: sum(tab[frozenset(_set(s) & g)] for g, tab in tables) for s in S.CLOSURES}

    for groups in (["A"], ["AB"], ["AB", "BC", "AC"], ["A", "BC"]):
        bg = background(groups)
        assert np.max(np.abs(S.epsilon({s: P0[s] + bg[s] for s in S.CLOSURES}))) <= 1e-13 * scale, groups
    bg = background(["AB"])
    I = S.pair_terms({s: P0[s] + bg[s] for s in S.CLOSURES})
    assert np.max(np.abs(I["AB"] - S.pair_terms(P0)["AB"])) > 1e-3
    bg3 = background(["ABC"])
    third = sum((-1) ** (3 - len(_set(s))) * bg3[s] for s in S.CLOSURES)
    eps3 = S.epsilon({s: P0[s] + bg3[s] for s in S.CLOSURES})
    assert np.max(np.abs(third)) > 1e-2 and np.max(np.abs(eps3 - third)) <= 1e-13 * scale


def test_a_form_that_is_not_sesquilinear_is_refused():
    """Q(a, b) = |a| |b| is Hermitian and gives the Born intensities, but it is not additive: the decomposition would be
    3.3 times |ε| off (review R-E3, E3-7). The polarisation check refuses it in ``intensities``, ``decompose`` and
    ``from_connected``; a real symmetric bilinear form, Re(a* b), passes and decomposes ε exactly."""
    rng = np.random.default_rng(23)
    c = {t: _cplx(rng, 30) for t in S.CLOSURES}
    A = S.amplitudes(c)

    def absform(p, q):
        return np.abs(p) * np.abs(q)

    for call in (lambda: S.intensities(A, form=absform), lambda: S.decompose(c, form=absform),
                 lambda: S.from_connected(c, form=absform)):
        with pytest.raises(ValueError) as e:
            call()
        assert code_of(e.value) == "sorkin.bad_input"

    def re_form(p, q):
        return np.real(np.conj(p) * q)

    P = S.intensities(A, form=re_form)
    assert np.max(np.abs(S.decompose(c, form=re_form)["total"] - S.epsilon(P))) <= 1e-12 * _peak(P)


# --- affine amplitudes: leaky closures and backgrounds make no κ (RB1 design §3.3) ------------------------------------
def test_leaky_closures_with_backgrounds_give_no_kappa():
    """D-R03b's inline check as a test: 1000 random closures, each aperture's open amplitude a_j(x) and a leak ℓ_j(x)
    that its closure still passes (0–2.5 of |a_j|, any phase), a coherent background b(x), and incoherent backgrounds
    (one common to all closures, one per aperture while open and one while closed): the amplitudes are affine in the
    closures, so ε = 0 to round-off: |ε|/|A_ABC|² ≤ 3×10⁻¹³ at every point, |κ| ≤ 3×10⁻¹³ in Sawant et al.'s
    normalisation and ≤ 10⁻¹² in Sinha et al.'s (point by point, a smaller denominator);
    the connected amplitudes of two or three apertures vanish to round-off and the leak c₀/c_j is what was put in."""
    rng = np.random.default_rng(1000)
    n = 32
    worst = {"point": 0.0, "sawant": 0.0, "sinha": 0.0, "c2": 0.0, "leak": 0.0}
    for _ in range(1000):
        a = {j: 1.0 + _cplx(rng, n, 0.3) for j in "ABC"}
        leak = {j: rng.uniform(0.0, 2.5) * np.abs(a[j]) * np.exp(2j * math.pi * rng.uniform(size=n)) for j in "ABC"}
        b = _cplx(rng, n, 0.3)
        A = {s: b + sum(a[j] if j in s else leak[j] for j in "ABC") for s in S.CLOSURES}
        common = rng.uniform(0.0, 1.0, n)
        when_open = {j: rng.uniform(0.0, 0.5, n) for j in "ABC"}
        when_closed = {j: rng.uniform(0.0, 0.5, n) for j in "ABC"}
        P = S.intensities(A)
        P = {s: P[s] + common + sum(when_open[j] if j in s else when_closed[j] for j in "ABC") for s in S.CLOSURES}
        eps = S.epsilon(P)
        worst["point"] = max(worst["point"], float(np.max(np.abs(eps) / np.abs(A["ABC"]) ** 2)))
        r = S.analyse(P=P, centre=int(np.argmax(P["ABC"])))
        assert "connected" not in r and "quality" not in r  # intensities alone: no amplitudes to invert
        worst["sawant"] = max(worst["sawant"], float(np.max(np.abs(r["kappa"]))))
        worst["sinha"] = max(worst["sinha"], float(np.nanmax(np.abs(r["kappa_sinha"]))))
        c = S.connected(A)
        worst["c2"] = max(worst["c2"], max(float(np.max(np.abs(c[t]))) for t in ("AB", "AC", "BC", "ABC")) / _peak(A))
        q = S.closure_quality(c)
        for j in "ABC":  # c₀ = b + Σ ℓ, c_j = a_j − ℓ_j
            ref = np.abs(b + leak["A"] + leak["B"] + leak["C"]) / np.abs(a[j] - leak[j])
            ok = np.isfinite(q["leak"][j])
            worst["leak"] = max(worst["leak"], float(np.max(np.abs(q["leak"][j][ok] / ref[ok] - 1.0))))
    assert worst["point"] <= 3e-13, worst
    assert worst["sawant"] <= 3e-13 and worst["sinha"] <= 1e-12, worst
    assert worst["c2"] <= 1e-12 and worst["leak"] <= 1e-10, worst


def test_a_two_aperture_set_up():
    """The two-slit limit. (a) Three apertures of which C changes nothing (A_{S∪C} = A_S: C blocked in both states):
    every connected amplitude holding C is exactly zero, ε = 0, κ = 0 however strongly A and B interact (c_AB ≠ 0), and
    Sinha's δ is |I_AB| alone. (b) Two apertures on their own lattice of four closures: I_AB from the intensities equals
    2 Re c_A* c_B + |c_AB|² + 2 Re c_AB*(c₀ + c_A + c_B); with ideal closures (c₀ = c_AB = 0), c_A = 1 and
    c_B = 2 e^{iπ/3} it is the textbook two-path term 2 |c_A||c_B| cos(π/3) = 2."""
    rng = np.random.default_rng(2)
    base = {s: _cplx(rng, (3, 25)) for s in ("0", "A", "B", "AB")}
    A = {s: base[s.replace("C", "") or "0"] for s in S.CLOSURES}
    c = S.connected(A)
    for t in ("C", "AC", "BC", "ABC"):
        assert np.all(c[t] == 0.0), t
    assert np.min(np.abs(c["AB"])) > 0.0
    P = S.intensities(A)
    r = S.analyse(A=A, centre=12)
    assert np.max(np.abs(r["epsilon"])) <= 1e-13 * _peak(P)
    assert np.max(np.abs(r["kappa"])) <= 1e-12
    tol = 1e-12 * _peak(P)
    assert np.max(np.abs(r["pairs"]["BC"])) <= tol and np.max(np.abs(r["pairs"]["AC"])) <= tol
    assert np.max(np.abs(r["delta_sinha"] - np.abs(r["pairs"]["AB"]))) <= 2 * tol
    # (b) the pair's own lattice
    c2 = S.connected(base, "AB")
    P2 = {s: np.abs(v) ** 2 for s, v in base.items()}
    I = S.interference_term(P2, "AB", "AB")
    ref = 2 * np.real(np.conj(c2["A"]) * c2["B"]) + np.abs(c2["AB"]) ** 2 + \
        2 * np.real(np.conj(c2["AB"]) * (c2["0"] + c2["A"] + c2["B"]))
    assert np.max(np.abs(I - ref)) <= 1e-12 * _peak(P2)
    assert np.max(np.abs(S.from_connected(c2, "AB", "AB") - I)) <= 1e-12 * _peak(P2)
    ideal = S.amplitudes({"0": [0.0], "A": [1.0], "B": [2 * np.exp(1j * math.pi / 3)], "AB": [0.0]}, "AB")
    assert S.interference_term({s: np.abs(v) ** 2 for s, v in ideal.items()}, "AB", "AB")[0] == \
        pytest.approx(2.0, rel=1e-12)


# --- inputs: shapes, real and complex, near-zero denominators ---------------------------------------------------------
def test_real_amplitudes_and_integer_counts():
    """Real amplitudes are amplitudes with a zero imaginary part; integer intensities (counts) are intensities."""
    rng = np.random.default_rng(9)
    Ar = {s: rng.normal(size=12) + (3.0 if s == "ABC" else 0.0) for s in S.CLOSURES}
    Ac = {s: v + 0j for s, v in Ar.items()}
    r, rc = S.analyse(A=Ar, centre=6), S.analyse(A=Ac, centre=6)
    for k in ("epsilon", "kappa", "delta_sinha"):
        assert np.array_equal(r[k], rc[k])
    assert np.array_equal(r["decomposition"]["total"], rc["decomposition"]["total"])
    counts = {s: rng.integers(100, 1000, size=9) for s in S.CLOSURES}
    eps = S.epsilon(counts)
    assert eps.dtype == np.float64
    ref = (counts["ABC"] - counts["AB"] - counts["BC"] - counts["AC"] + counts["A"] + counts["B"] + counts["C"]
           - counts["0"])
    assert np.array_equal(eps, ref.astype(float))  # integers below 2⁵³: exact either way


def test_scalars_and_single_points():
    """A single point per closure (0-D values) for ε, the inversion and the decomposition; Sawant's κ needs an axis."""
    rng = np.random.default_rng(3)
    A = {s: complex(*rng.normal(size=2)) for s in S.CLOSURES}
    P = S.intensities(A)
    eps = S.epsilon(P)
    assert np.ndim(eps) == 0
    assert abs(S.decompose(S.connected(A))["total"] - eps) <= 1e-12 * _peak(P)
    assert np.ndim(S.kappa_sinha(P)) == 0
    with pytest.raises(ValueError) as e:
        S.kappa_sawant(P, 0)
    assert code_of(e.value) == "sorkin.bad_input"


def test_near_zero_denominators_are_flagged_without_warnings():
    """Sinha's δ and a slit's own amplitude may vanish at points: the quotient is NaN there (the flag) and computed
    elsewhere, with no floating-point warning; Sawant's normaliser at a dark centre is refused with its rows."""
    x = np.linspace(-2.0, 2.0, 41)
    # three ideal slits with phases ±x, plus a looped c_AB; slit A's own amplitude vanishes at x = 0.5
    c = {t: np.zeros(41, complex) for t in S.CLOSURES}
    c["A"], c["B"], c["C"] = (x - 0.5) * np.exp(-1j * x), np.ones(41) + 0j, np.exp(1j * x)
    c["AB"] = np.full(41, 0.01 * np.exp(0.3j))
    A = S.amplitudes(c)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        q = S.closure_quality(c)
        P = S.intensities(A)
        P0 = {s: v.copy() for s, v in P.items()}
        for s in ("AB", "BC", "AC"):  # make every pairwise term vanish at x[7]: δ = 0 there
            P0[s][7] = P0[s[0]][7] + P0[s[1]][7] - P0["0"][7]
        k = S.kappa_sinha(P0)
    i = int(np.argmin(np.abs(x - 0.5)))
    assert np.isnan(q["scattering"]["AB"]["A"][i]) and np.isnan(q["leak"]["A"][i])
    assert np.all(np.isfinite(np.delete(q["scattering"]["AB"]["A"], i)))
    assert np.isfinite(q["scattering"]["AB"]["B"]).all()
    assert np.isnan(k[7]) and np.isfinite(np.delete(k, 7)).all()
    # the floor is relative to the row's scale: a larger floor flags more points
    assert np.isnan(S.kappa_sinha(P, floor=0.5)).sum() > np.isnan(S.kappa_sinha(P)).sum()
    # Sawant: the triple pattern's centre dark in one row of two → refused, the row named
    P2 = {s: np.stack([v, v]) for s, v in P.items()}
    P2["ABC"][1, 20] = 0.0
    with pytest.raises(ValueError) as e:
        S.kappa_sawant(P2, 20)
    assert code_of(e.value) == "sorkin.dark_centre" and data_of(e.value)["rows"] == [[1]]
    assert data_of(e.value)["centre"] == 20
    assert np.isfinite(S.kappa_sawant(P2, 19)).all()


def test_malformed_input_is_refused():
    good = {s: np.ones(4) for s in S.CLOSURES}

    def refused(fn, *a, **k):
        with pytest.raises(ValueError) as e:
            fn(*a, **k)
        assert code_of(e.value) == "sorkin.bad_input", str(e.value)

    refused(S.epsilon, {s: v for s, v in good.items() if s != "BC"})  # missing
    refused(S.epsilon, {**good, "CA": np.ones(4)})  # AC twice
    refused(S.epsilon, {**good, "D": np.ones(4)})  # unknown aperture
    refused(S.epsilon, {**good, "AA": np.ones(4)})
    refused(S.epsilon, {**good, "AB": np.ones(5)})  # shape
    refused(S.epsilon, {**good, "AB": np.array([1.0, np.nan, 1.0, 1.0])})
    refused(S.epsilon, {**good, "AB": np.ones(4) + 1j})  # complex intensities
    refused(S.epsilon, {**good, "AB": np.array(["a"] * 4)})
    refused(S.epsilon, {**good, "AB": np.ones(0)})
    refused(S.epsilon, [np.ones(4)] * 8)
    refused(S.kappa_sawant, good, 4)
    refused(S.kappa_sawant, good, 1.0)
    refused(S.kappa_sawant, good, True)
    refused(S.kappa_sinha, good, floor=0.0)
    refused(S.kappa_sinha, good, floor=1.0)
    refused(S.connected, good, "AB")  # closures of C given to a two-aperture lattice
    refused(S.connected, good, "abc")
    refused(S.analyse, centre=0)
    refused(S.analyse, A=good, P=good, centre=0)
    refused(S.intensities, good, form=lambda a, b: 1j * np.conj(a) * b)  # not Hermitian
    assert np.all(S.epsilon(good) == 0.0)


# --- other Hermitian forms: a current through a plane -----------------------------------------------------------------
def test_a_current_decomposes_like_an_intensity():
    """ε of a current j = Im(ψ* ∂ψ) (a Hermitian form, Q(φ, χ) = (φ* Dχ − (Dφ)* χ)/2i with D a central difference)
    decomposes by the same identity, and vanishes for affine waves; a form summing over an axis (a flux integrated over
    time) reduces the shape."""
    rng = np.random.default_rng(12)
    xs = np.linspace(0.0, 6.0, 60)

    def D(f):
        return np.gradient(f, xs, axis=-1)

    def current(p, q):
        return (np.conj(p) * D(q) - np.conj(D(p)) * q) / 2j

    def fluence(p, q):  # the current at one point summed over the first axis (time)
        return current(p, q)[..., 30].sum(axis=0)

    psi = {s: _cplx(rng, (7, 60)) * np.exp(1j * rng.uniform(1, 3) * xs) for s in S.CLOSURES}
    for Q in (current, fluence):
        P = S.intensities(psi, form=Q)
        d = S.decompose(S.connected(psi), form=Q)
        assert np.shape(d["total"]) == np.shape(P["ABC"])
        assert np.max(np.abs(d["total"] - S.epsilon(P))) <= 1e-12 * _peak(P)
    # affine waves: no ε in the current either
    a = {j: _cplx(rng, 60) * np.exp(2j * xs) for j in "ABC"}
    leak = {j: 0.3 * _cplx(rng, 60) for j in "ABC"}
    aff = {s: sum(a[j] if j in s else leak[j] for j in "ABC") for s in S.CLOSURES}
    P = S.intensities(aff, form=current)
    assert np.max(np.abs(S.epsilon(P))) <= 1e-13 * _peak(P)


def test_a_modified_born_rule_makes_a_third_order_term():
    """What a Sorkin test looks for: with ideal closures (affine amplitudes) the Born rule gives κ = 0 to round-off,
    and the alternative P ∝ |ψ|^p (``theories.alternatives.born_rule``, p ≠ 2) gives κ ≠ 0 — the module reads a genuine
    third-order term from intensities alone."""
    from lfphys.theories.alternatives import born_rule
    th = np.linspace(-0.3, 0.3, 61)
    c = {t: np.zeros(61, complex) for t in S.CLOSURES}
    c["A"], c["B"], c["C"] = np.exp(-5j * th), np.ones(61) + 0j, np.exp(5j * th)
    A = S.amplitudes(c)
    I2 = S.intensities(A)
    k2 = S.kappa_sawant({s: born_rule.weight(v, 2.0) for s, v in I2.items()}, 30)
    k3 = S.kappa_sawant({s: born_rule.weight(v, 2.2) for s, v in I2.items()}, 30)
    assert np.max(np.abs(k2)) <= 1e-12 and np.max(np.abs(k3)) > 1e-2
