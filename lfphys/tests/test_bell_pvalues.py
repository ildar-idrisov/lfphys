# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""lfphys.tools.bell_pvalues (EX2b design §3): the two loophole-free photon tests' p-values to their printed digits,
the binomial tail against an exact sum in mpmath, the exact supremum over local models with memory against a direct
recursion written here and against the bounds, and the design's finding on Giustina et al.'s Hoeffding bound
(§3.3) reproduced by an explicit local model.

The published numbers were read in the papers' texts (EX2b design, Appendix B): Shalm et al., PRL 115, 250402 (2015),
Table I and its supplement's Tables S-I and S-II, (S2)-(S4); Giustina et al., PRL 115, 250401 (2015), its
supplement's (S2)-(S17) and Fig. S2, and the main text's «11.5 standard deviation».
"""

import itertools
import math
from functools import lru_cache

import mpmath as mp
import numpy as np
import pytest
from scipy import optimize

from lfphys.tools import bell_pvalues as BP


def _printed(x: float, sig: int) -> float:
    """x rounded to ``sig`` significant digits, as a table prints it."""
    return float(f"{x:.{sig - 1}e}")


# --- Shalm et al. / Bierhorst ------------------------------------------------------------------------------------
STRATS = list(itertools.product((1, 0), repeat=4))  # (A(a), A(a'), B(b), B(b')): 1 "+", 0 "0"


def _events(st, x):
    """(P(++ab), P(+0ab' or 0+a'b or ++a'b')) of a deterministic strategy at the setting distribution x."""
    Aa, Aa2, Bb, Bb2 = st
    x11, x12, x21, x22 = x
    return (x11 * (Aa and Bb),
            x12 * (Aa and not Bb2) + x21 * ((not Aa2) and Bb) + x22 * (Aa2 and Bb2))


def _corners(eps):
    lo, hi = (1 - eps) / 2, (1 + eps) / 2
    return [(pa * pb, pa * (1 - pb), (1 - pa) * pb, (1 - pa) * (1 - pb)) for pa in (lo, hi) for pb in (lo, hi)]


def _joint_vertices(eps):
    """Giustina et al.'s (S9): every p(a_i b_j) in [(1 - eps-)/4, (1 + eps+)/4], summing to 1 (eps_A = eps_B)."""
    lo, hi = (1 - (2 * eps - eps * eps)) / 4, (1 + 2 * eps + eps * eps) / 4
    out = []
    for x in itertools.product((lo, hi), repeat=4):
        for k in range(4):
            y = list(x)
            y[k] = 1 - (sum(x) - x[k])
            if lo - 1e-15 <= y[k] <= hi + 1e-15:
                out.append(tuple(y))
    return out


@pytest.mark.parametrize("eps", [0.0, 1e-3, 3e-3, 4.8e-4, 0.05, 0.3])
def test_success_bound_is_the_largest_success_over_strategies_and_settings(eps):
    """Shalm et al. (S3)-(S4): the largest P(J = +1 | T) over the 16 local deterministic strategies and the corners of
    the settings' box equals 1/2 + eps/(1 + eps^2), reached by "both always +" at pa = pb = (1 + eps)/2."""
    best = 0.0
    for st in STRATS:
        for x in _corners(eps):
            s, f = _events(st, x)
            if s + f > 0:
                best = max(best, s / (s + f))
    pa = (1 + eps) / 2
    assert BP.success_bound(eps) == pytest.approx(best, abs=1e-12)
    assert BP.success_bound(eps) == pytest.approx(pa * pa / (pa * pa + (1 - pa) ** 2), abs=1e-15)


# Table I of Shalm et al.: aggregate pulses -> (N(++|ab), N_stop, p, adjusted p at eps 3e-3)
TABLE_I = {1: (1257, 2376, 2.5e-3, 5.9e-3), 3: (3800, 7211, 2.4e-6, 2.4e-5), 5: (6378, 12127, 5.9e-9, 2.3e-7),
           7: (8820, 16979, 2.0e-7, 9.2e-6)}


@pytest.mark.parametrize("pulses", sorted(TABLE_I))
def test_shalm_table_I_to_the_printed_digits(pulses):
    """Table I's p-values (two significant digits). The main text's Fig. 5 prints 5.8 × 10⁻⁹ for five pulses where
    Table I has 5.9 × 10⁻⁹; the bound is 5.852 × 10⁻⁹ (Table S-I: 5.85 × 10⁻⁹)."""
    ns, nchi, p, padj = TABLE_I[pulses]
    assert _printed(BP.binomial_martingale_p(ns, nchi), 2) == p
    assert _printed(BP.binomial_martingale_p(ns, nchi, 3e-3), 2) == padj


# Table S-I of Shalm et al.'s supplement: run -> ([(N_chi, N_S) for pulses 6, 5-7, 4-8, 3-9],
# [p at eps 0, 1e-4, 1e-3, 1e-2 for the four groupings])
TABLE_S_I = {
    "02-54": ([(2528, 1263), (7659, 3842), (12753, 6460), (17854, 9057)],
              [[.5238, .3920, .0708, .0263], [.5278, .3987, .0739, .0280], [.5637, .4605, .1067, .0473],
               [.8566, .9300, .7848, .7685]]),
    "03-43": ([(1213, 618), (3678, 1893), (6192, 3190), (8668, 4471)],
              [[.2638, .0388, .0087, .0017], [.2661, .0399, .0091, .0018], [.2871, .0502, .0132, .0030],
               [.5259, .2906, .2110, .1422]]),
    "19-45": ([(2455, 1246), (7304, 3692), (11891, 6016), (16648, 8465)],
              [[.2337, .1776, .0996, .0148], [.2368, .1821, .1035, .0157], [.2652, .2256, .1433, .0274],
               [.6043, .7837, .8151, .6564]]),
    "XOR 1": ([(2332, 1179), (7108, 3617), (11917, 6034), (16684, 8503)],
              [[.3023, .0691, .0847, .0065], [.3057, .0714, .0881, .0070], [.3368, .0944, .1239, .0130],
               [.6730, .5806, .7908, .5390]]),
    "XOR 2": ([(2384, 1215), (7120, 3616), (11921, 6087), (16690, 8546)],
              [[.1784, .0942, .0105, 9.54e-4], [.1809, .0970, .0111, .0010], [.2050, .1257, .0183, .0022],
               [.5219, .6451, .4504, .3013]]),
    "XOR 3": ([(2376, 1257), (7211, 3800), (12127, 6378), (16979, 8820)],
              [[.0025, 2.44e-6, 5.85e-9, 2.03e-7], [.0025, 2.64e-6, 6.66e-9, 2.33e-7],
               [.0033, 5.40e-6, 2.08e-8, 7.73e-7], [.0331, .0020, 2.31e-4, .0069]]),
}
S_I_EPS = (0.0, 1e-4, 1e-3, 1e-2)
# two printed values that are not the bound rounded (each checked against an exact mpmath sum, 2026-11-27):
# 19-45, pulses 3-9, eps 0: 0.014708 printed .0148; XOR 2, pulses 3-9, eps 0.01: 0.301362 printed .3013 [neutral]
S_I_SLIPS = {("19-45", 0, 3): 0.014708, ("XOR 2", 3, 3): 0.301362}


def test_shalm_table_S_I_to_the_printed_digits():
    """All 96 p-values of Table S-I (six runs, four groupings of pulses, four bounds on the predictability): 94 are
    the binomial bound rounded as printed (four decimals, or three significant digits in powers of ten); the other
    two differ in the last printed digit (``S_I_SLIPS``), which the test keeps visible."""
    agree, slips = 0, {}
    for run, (cells, table) in TABLE_S_I.items():
        for ie, eps in enumerate(S_I_EPS):
            for k, (nchi, ns) in enumerate(cells):
                p, printed = BP.binomial_martingale_p(ns, nchi, eps), table[ie][k]
                ok = round(p, 4) == printed if printed >= 1e-3 else _printed(p, 3) == printed
                if ok:
                    agree += 1
                else:
                    slips[(run, ie, k)] = p
    assert agree == 94 and set(slips) == set(S_I_SLIPS)
    for key, p in slips.items():
        assert p == pytest.approx(S_I_SLIPS[key], abs=1e-6)


def _table_s_ii():
    """Shalm et al.'s Table S-II (five aggregate pulses, Classical XOR 3) as bell_stats' tables [[++, +0], [0+, 00]]
    per setting pair (a, a') x (b, b')."""
    rows = {"ab": (6378, 3289, 3147, 44336240), "ab'": (6794, 2825, 23230, 44311018),
            "a'b": (6486, 21358, 2818, 44302570), "a'b'": (106, 27562, 30000, 44274530)}
    t = {k: [[v[0], v[1]], [v[2], v[3]]] for k, v in rows.items()}
    return [[t["ab"], t["ab'"]], [t["a'b"], t["a'b'"]]]


def test_contributing_counts_of_table_S_II():
    counts = _table_s_ii()
    assert BP.contributing(counts) == (6378, 12127)
    assert int(np.sum(counts)) == 177_358_351  # Table I's «total trials» for five pulses
    assert _printed(BP.binomial_martingale_p(*BP.contributing(counts)), 2) == 5.9e-9


def _mp_tail(k0, n, q, dps=60):
    """P(Bin(n, q) >= k0) summed exactly in mpmath (terms by their ratio)."""
    with mp.workdps(dps):
        q = mp.mpf(q)
        t = mp.binomial(n, k0) * q ** k0 * (1 - q) ** (n - k0)
        total, k, r = mp.mpf(0), k0, q / (1 - q)
        while k <= n:
            total += t
            if t < total * mp.mpf(10) ** (-dps + 5):
                break
            t = t * (n - k) / (k + 1) * r
            k += 1
        return total


@pytest.mark.parametrize("ns,nchi,eps", [(1257, 2376, 0.0), (6378, 12127, 3e-3), (141439, 276514, 0.0),
                                         (141439, 276514, 2.4e-4), (7000, 12127, 0.0)])
def test_binomial_tail_against_an_exact_sum(ns, nchi, eps):
    """SciPy's survival function against the exact sum (the last case: 2.3·10⁻⁶⁵; Giustina's counts as an illustration
    of the size, 5.2 × 10⁻³⁴: N_χ was not fixed in advance there)."""
    q = BP.success_bound(eps)
    ref = _mp_tail(ns, nchi, q)
    assert BP.binomial_martingale_p(ns, nchi, eps) == pytest.approx(float(ref), rel=1e-10)
    assert BP.binomial_martingale_log10p(ns, nchi, eps) == pytest.approx(float(mp.log10(ref)), abs=1e-10)


@pytest.mark.parametrize("ns,nchi", [(12000, 12127), (200000, 276514), (9500, 12127), (8000, 12127)])
def test_binomial_log10_beyond_the_floating_point_range(ns, nchi):
    """Where p underflows, its logarithm from the tail summed in logarithms against mpmath (10⁻³³⁴⁶, 10⁻¹²⁴¹¹,
    10⁻⁹⁰⁰); the last case (10⁻²⁷⁵, above the switch at 10⁻²⁹⁰) computed both ways."""
    ref = float(mp.log10(_mp_tail(ns, nchi, 0.5)))
    assert BP.binomial_martingale_log10p(ns, nchi) == pytest.approx(ref, abs=1e-7)
    via_log = BP._log_binom_tail(ns, nchi, 0.5) / math.log(10)
    assert via_log == pytest.approx(ref, abs=1e-7)
    assert BP.binomial_martingale_p(0, 10) == 1.0 and BP.binomial_martingale_log10p(0, 10) == 0.0


# --- the exact supremum ------------------------------------------------------------------------------------------
def _direct_sup(stat, n, eps, joint, **kw):
    """A direct recursion over every strategy and every extreme setting distribution (no convex hull, no arrays):
    the second method for ``exact_local_sup``."""
    xs = _joint_vertices(eps) if joint else _corners(eps)
    choices = [_events(st, x) for st in STRATS for x in xs]
    if stat == "binomial":
        ns, nchi = kw["n_s"], kw["n_chi"]

        @lru_cache(maxsize=None)
        def V(i, j, s):
            if s >= ns:
                return 1.0
            if j >= nchi or i >= n:
                return 0.0
            return max(a * V(i + 1, j + 1, s + 1) + b * V(i + 1, j + 1, s) + (1 - a - b) * V(i + 1, j, s)
                       for a, b in choices)
        return V(0, 0, 0)
    ep, em = 2 * eps + eps * eps, 2 * eps - eps * eps
    up, dn, c = 4 / (1 + ep), 4 / (1 - em), kw["c"]

    @lru_cache(maxsize=None)
    def W(i, u, d):
        if i == n:
            return 1.0 if up * u - dn * d >= c * math.sqrt(u + d + 1) - 1e-9 else 0.0
        return max(a * W(i + 1, u + 1, d) + b * W(i + 1, u, d + 1) + (1 - a - b) * W(i + 1, u, d)
                   for a, b in choices)
    return W(0, 0, 0)


@pytest.mark.parametrize("eps", [0.0, 3e-3, 0.05])
def test_exact_local_sup_against_a_direct_recursion(eps):
    for n, nchi, ns in ((6, 4, 3), (9, 4, 4), (10, 6, 4)):
        assert BP.exact_local_sup("binomial", n, n_s=ns, n_chi=nchi, eps=eps) == pytest.approx(
            _direct_sup("binomial", n, eps, False, n_s=ns, n_chi=nchi), abs=1e-13)
    for n, c in ((6, 1.0), (8, 2.0), (9, 3.0)):
        assert BP.exact_local_sup("hoeffding", n, c=c, eps=eps) == pytest.approx(
            _direct_sup("hoeffding", n, eps, True, c=c), abs=1e-13)


def test_binomial_bound_holds_and_is_tight():
    """EX2b design §3.3 [useful]: Shalm's bound is never exceeded (N_χ 4, 8, 12; N_χ and 3 N_χ trials; every N_S;
    ε 0 and 3·10⁻³), its largest ratio 0.995 729 018 158; with more trials the supremum reaches the bound (Bierhorst:
    tight)."""
    worst = 0.0
    for eps in (0.0, 3e-3):
        for nchi in (4, 8, 12):
            for n in (nchi, 3 * nchi):
                for ns in range(nchi // 2, nchi + 1):
                    ratio = (BP.exact_local_sup("binomial", n, n_s=ns, n_chi=nchi, eps=eps)
                             / BP.binomial_martingale_p(ns, nchi, eps))
                    assert ratio <= 1 + 1e-12
                    worst = max(worst, ratio)
    assert worst == pytest.approx(0.995729018158, abs=1e-12)
    ratios = [BP.exact_local_sup("binomial", k * 8, n_s=7, n_chi=8) / BP.binomial_martingale_p(7, 8)
              for k in (1, 3, 10, 30)]
    assert ratios == sorted(ratios) and 0.9999 < ratios[-1] <= 1 + 1e-12


# --- Giustina et al. ---------------------------------------------------------------------------------------------
N_G = 3_502_784_150  # (S2)


def _giustina():
    """(S3)-(S6): the four contributing counts and the trials of each setting pair (the other cells, which no
    statistic here uses, put in 00)."""
    pp11, p012, p021, pp22 = 141_439, 67_941, 58_742, 8_392
    n11, n12, n21, n22 = 875_683_790, 875_518_074, 875_882_007, 875_700_279
    return [[[[pp11, 0], [0, n11 - pp11]], [[0, p012], [0, n12 - p012]]],
            [[[0, 0], [p021, n21 - p021]], [[pp22, 0], [0, n22 - pp22]]]]


def test_giustina_hoeffding_bound_as_published():
    """(S11)-(S17) to the printed digits: Z_Jε 24 925.1, M 276 515, r 8.000 001 382, c 47.40, p 3.22 × 10⁻³¹; with
    q_f = 4·10⁻⁹ and the streak s = 10⁶: Z_K 24 911.1, r_K 8.004 003 303, c 47.37, p 3.74 × 10⁻³¹, «an 11.5 standard
    deviation effect»."""
    g = BP.hoeffding_ch_p(_giustina(), N_G, eps=2.4e-4)
    assert round(g["Z"], 1) == 24925.1 and g["M"] == 276515 and round(g["r"], 9) == 8.000001382
    assert round(g["c"], 2) == 47.40 and _printed(g["p"], 3) == 3.22e-31
    k = BP.hoeffding_ch_p(_giustina(), N_G, eps=(2.4e-4, 2.4e-4), q_fail=4e-9, streak=10 ** 6)
    assert round(k["Z"], 1) == 24911.1 and k["M"] == 276515 and round(k["r"], 9) == 8.004003303
    assert round(k["c"], 2) == 47.37 and _printed(k["p"], 3) == 3.74e-31
    assert round(BP.normal_equivalent(k["p"]), 1) == 11.5
    assert BP.contributing(_giustina()) == (141439, 276514)
    assert 4 * (141439 - 67941 - 58742 - 8392) == 25456  # (S7)


def test_giustina_fig_S2_predictability_at_p_one_in_a_million():
    """Fig. S2: «the p-value remains below 10⁻⁶ … up to the remarkably large excess predictability of about 0.65 %»
    (q_f and s kept as published)."""
    def log_p(eps):
        return math.log(BP.hoeffding_ch_p(_giustina(), N_G, eps=eps, q_fail=4e-9, streak=10 ** 6)["p"])
    eps = optimize.brentq(lambda e: log_p(e) - math.log(1e-6), 1e-3, 2e-2, xtol=1e-12)
    assert round(100 * eps, 2) == 0.65  # 0.6501 %


def test_iid_values_of_giustinas_counts():
    """The i.i.d. comparison (EX2b design §3.2, u37_pulsed.txt): J/se 12.10, one-sided normal p 5.01 × 10⁻³⁴."""
    assert round(BP.iid_z(_giustina()), 2) == 12.10
    assert _printed(BP.iid_p(_giustina()), 3) == 5.01e-34


def test_iid_p_is_uniform_for_iid_local_trials():
    """Coverage: i.i.d. trials of a local model at the boundary J = 0 (each trial "both +" or "both 0" with
    probability 1/2, settings uniform) give iid_p uniform: P(p <= 0.05) = 0.05 and z of mean 0, spread 1."""
    rng = np.random.default_rng(1993)
    runs, n = 4000, 4000
    zs, ps = [], []
    for _ in range(runs):
        nij = rng.multinomial(n, [0.25] * 4)
        plus = rng.binomial(nij, 0.5)
        t = [[[[plus[0], 0], [0, nij[0] - plus[0]]], [[plus[1], 0], [0, nij[1] - plus[1]]]],
             [[[plus[2], 0], [0, nij[2] - plus[2]]], [[plus[3], 0], [0, nij[3] - plus[3]]]]]
        zs.append(BP.iid_z(t))
        ps.append(BP.iid_p(t))
    ps, zs = np.array(ps), np.array(zs)
    sd = math.sqrt(0.05 * 0.95 / runs)
    assert abs(np.mean(ps <= 0.05) - 0.05) < 4 * sd
    assert abs(zs.mean()) < 4 / math.sqrt(runs) and zs.std() == pytest.approx(1.0, abs=0.05)


# --- EX2b design §3.3: the Hoeffding bound with the realised M -------------------------------------------------
def _click_until_ahead(n, c):
    """An explicit local model with memory: both detectors click in every trial (whatever the settings) until
    Z >= c sqrt(M); from then on neither clicks. Its exact P(Z >= c sqrt(M)) after n trials by a forward recursion
    over (u, d) (settings uniform: ++ at a1 b1 with 1/4 raises Z by 4, ++ at a2 b2 with 1/4 lowers it by 4)."""
    p = np.zeros((n + 1, n + 1))
    p[0, 0] = 1.0
    u = np.arange(n + 1)[:, None]
    d = np.arange(n + 1)[None, :]
    ahead = 4.0 * (u - d) >= c * np.sqrt(u + d + 1.0) - 1e-9
    stopped = 0.0
    for _ in range(n):
        q = 0.5 * p
        q[1:, :] += 0.25 * p[:-1, :]
        q[:, 1:] += 0.25 * p[:, :-1]
        stopped += q[ahead].sum()
        q[ahead] = 0.0
        p = q
    return stopped


def test_hoeffding_with_the_realised_M_the_designs_finding():
    """EX2b design §3.3 (a finding of the design, a hypothesis for the review R3-E, not a claim about the paper's
    conclusion): Giustina et al. apply exp(-2c²/r²) to P(Z >= c sqrt(M)) with M the realised number of contributing
    trials + 1. The exact supremum over local models with memory (ε = 0, r = 8) stays below it in samples of 5–80
    trials (largest ratio 0.9128, 80 trials, c = 2) but exceeds it at 160 trials (1.0602, c = 6) and at 320 (1.0576,
    1.2021, 1.2562, 1.1579 for c = 4, 6, 8, 10). The supremum is reached by an explicit model that stops producing
    contributing events once it is ahead (computed here independently), and the same model never beats the bound
    when the number of steps or of contributing trials is fixed in advance, where Azuma–Hoeffding applies."""
    def bound(c):
        return math.exp(-2 * c * c / 64.0)

    small = max(BP.exact_local_sup("hoeffding", n, c=c) / bound(c)
                for n in (5, 10, 20, 40, 80) for c in (0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 10.0))
    assert round(small, 4) == 0.9128
    assert round(BP.exact_local_sup("hoeffding", 160, c=6.0) / bound(6.0), 4) == 1.0602
    at320 = [round(BP.exact_local_sup("hoeffding", 320, c=c) / bound(c), 4) for c in (4.0, 6.0, 8.0, 10.0)]
    assert at320 == [1.0576, 1.2021, 1.2562, 1.1579]
    for n, c in ((160, 6.0), (320, 8.0)):
        assert _click_until_ahead(n, c) == pytest.approx(BP.exact_local_sup("hoeffding", n, c=c), rel=1e-12)
    for c in (2.0, 4.0, 6.0, 8.0, 10.0):
        assert BP.exact_local_sup("hoeffding_n", 320, c=c) <= bound(c)
        for m in (20, 80, 160):
            assert BP.exact_local_sup("hoeffding_m", 320, c=c, m=m) <= bound(c)


def test_published_formula_under_the_explicit_model_by_monte_carlo():
    """The click-until-ahead model run trial by trial (random settings, outcomes from the model) and analysed by
    ``hoeffding_ch_p`` as published: in 320 trials the reported p is at most e⁻² = 0.1353 (c = 8) in 17.0 % of the
    runs, more often than a p-value may be (design §3.3; a hypothesis for review R3-E)."""
    rng = np.random.default_rng(2015)
    runs, n, c = 20000, 320, 8.0
    sa, sb = rng.integers(0, 2, (runs, n)), rng.integers(0, 2, (runs, n))
    u, d = np.zeros(runs), np.zeros(runs)
    running = np.ones(runs, bool)
    pp = np.zeros((runs, 2, 2), int)  # ++ per setting pair while running
    zz = np.zeros((runs, 2, 2), int)  # 00 after the stop
    idx = np.arange(runs)
    for k in range(n):
        i, j = sa[:, k], sb[:, k]
        np.add.at(pp, (idx[running], i[running], j[running]), 1)
        np.add.at(zz, (idx[~running], i[~running], j[~running]), 1)
        u += running & (i == 0) & (j == 0)
        d += running & (i == 1) & (j == 1)
        running &= ~(4.0 * (u - d) >= c * np.sqrt(u + d + 1.0) - 1e-9)
    alpha = math.exp(-2 * c * c / 64.0)
    hits = 0
    for r in range(runs):
        t = [[[[pp[r, a, b], 0], [0, zz[r, a, b]]] for b in (0, 1)] for a in (0, 1)]
        hits += BP.hoeffding_ch_p(t, n)["p"] <= alpha * (1 + 1e-12)
    f = hits / runs
    sd = math.sqrt(f * (1 - f) / runs)
    assert f > alpha + 8 * sd
    assert f == pytest.approx(_click_until_ahead(n, c), abs=4 * sd)


# --- refusals ----------------------------------------------------------------------------------------------------
def test_refusals():
    with pytest.raises(ValueError):
        BP.success_bound(1.0)
    with pytest.raises(ValueError):
        BP.binomial_martingale_p(5, 4)
    with pytest.raises(ValueError):
        BP.binomial_martingale_p(2.5, 4)
    with pytest.raises(ValueError):
        BP.hoeffding_ch_p(_giustina(), N_G, q_fail=4e-9)  # the streak length is needed
    with pytest.raises(ValueError):
        BP.hoeffding_ch_p(_giustina(), 1000)  # fewer trials than contributing ones
    with pytest.raises(ValueError):
        BP.contributing([[[[1, -1], [0, 0]]] * 2] * 2)
    with pytest.raises(ValueError):
        BP.exact_local_sup("chsh", 10)
    with pytest.raises(ValueError):
        BP.exact_local_sup("hoeffding_m", 10, c=1.0)
    with pytest.raises(ValueError):
        BP.exact_local_sup("hoeffding", BP.EXACT_MAX_TRIALS + 1, c=1.0)
    assert BP.hoeffding_ch_p([[[[0, 0], [0, 5]]] * 2] * 2, 20)["p"] == 1.0
