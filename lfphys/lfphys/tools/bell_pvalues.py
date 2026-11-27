# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""p-values of a Bell test without the i.i.d. assumption (EX2b design ``sources/explore_EX2b_2026-11-27_design.md``
§3).

A local model with memory may choose its behaviour in every trial knowing the whole past, so the trials of a Bell test
are neither independent nor identically distributed under the hypothesis to be rejected. The two loophole-free photon
tests of 2015 computed p-values valid against such models; this module computes both as published, with the i.i.d.
normal approximation beside them for comparison, and the exact supremum over local models with memory on small samples
as their second method.

Counts are given as ``bell_stats`` keeps them: ``counts[i][j]`` is the 2 x 2 table ("+", "0") x ("+", "0") (first
index side A) of the setting pair (a_{i+1}, b_{j+1}) in the order of J = p++(a1 b1) - p+0(a1 b2) - p0+(a2 b1) -
p++(a2 b2) (Giustina et al. 2015, eq. (1)); Shalm et al.'s a, a', b, b' are a1, a2, b1, b2 (their (S1): P(++|ab) -
P(+0|ab') - P(0+|a'b) - P(++|a'b') <= 0). Two-detector tables are reduced by ``bell_stats.plus_table``.

* ``success_bound(eps)``: the largest probability, under local realism, that a trial of Shalm's sequence T (outcome
  ++ab, +0ab', 0+a'b or ++a'b') is ++ab, when each party's setting predictability is at most (1 + eps)/2:
  1/2 + eps/(1 + eps^2) (Shalm et al., supplement (S3), (S4); Bierhorst 2015).
* ``binomial_martingale_p(n_s, n_chi, eps)``: Bierhorst's bound P(N_S >= n_s) <= P(Bin(N_chi, success_bound(eps)) >=
  n_s), where N_chi, the length of T analysed, is fixed before the data are seen (Shalm et al., supplement (S2));
  ``binomial_martingale_log10p`` gives its logarithm where p underflows (below 1e-290 by a sum of the tail's terms in
  logarithms; relative error of p about 1e-16 N_chi ln N_chi).
* ``contributing(counts)``: (N_S, N_chi) from the tables of the trials up to the stopping point.
* ``hoeffding_ch_p(counts, n_trials, eps, q_fail, streak)``: Giustina et al.'s bound (supplement (S8)-(S17)): the
  CH-Eberhard process Z with increments +4/(1 + eps+) for ++ at a1 b1 and -4/(1 - eps-) for +0 at a1 b2, 0+ at a2 b1,
  ++ at a2 b2 (eps+- = eps_A + eps_B +- eps_A eps_B), concentrated on its M = (contributing trials) + 1 stopping times,
  r the range of the increments, c = Z / sqrt(M) and p <= exp(-2 c^2 / r^2); with a failure probability q_f of the
  settings' bound, Z_K = Z - N q_f / (1 - eps-) and r_K = r + s q_f / (1 - eps-) with the streak rule s. **Caveat
  (EX2b design §3.3, a finding of the design and a hypothesis until review):** M is the realised number of contributing
  trials, which a local model with memory can influence (it may stop producing contributing events once Z / sqrt(M) is
  large); the exact supremum over such models exceeds exp(-2 c^2 / r^2) in samples of 160 and 320 trials
  (``tests/test_bell_pvalues.py`` reproduces this). The value is therefore given as published, beside the binomial one.
* ``exact_local_sup(stat, n_trials, ...)``: the exact supremum of a statistic's tail probability over all local models
  with memory (every deterministic strategy and every setting distribution within the predictability bound, chosen
  before each trial knowing the past) by dynamic programming over the counts; small samples only (the tests' second
  method and a teaching tool). By linearity the best choice in each trial is an extreme point of the set of the
  trial's (P(+ event), P(- event)), so only the vertices of its convex hull are searched.
* ``iid_z(counts)``, ``iid_p(counts)``: J / se with the multinomial standard error of ``bell_stats.j_estimate`` and its
  one-sided normal p-value: valid only for independent, identically distributed trials (named so).
* ``normal_equivalent(p)``: the one-sided normal quantile of a p-value (the papers' "sigma").
"""

from __future__ import annotations

import itertools
import math

import numpy as np
from scipy import special
from scipy import stats as sps

from lfphys.i18n import T
from lfphys.tools import bell_stats as BS

ABOUT = {
    "layer": "tools", "kind": "statistics",
    "title": T("p-values of a Bell test without the i.i.d. assumption"),
    "statement": T("p-values without the i.i.d. assumption: Bierhorst's binomial martingale bound (as Shalm et al. "
                   "2015) and Giustina et al.'s Hoeffding bound as published; the i.i.d. z-score and its normal "
                   "p-value for comparison; the exact supremum of a tail probability over every local model with "
                   "memory on small samples."),
    "validity": T("a tool, not physics; the binomial bound holds for any local model with memory when the number of "
                  "analysed events N_χ is fixed before the data are seen and each party's setting predictability is "
                  "at most (1 + ε)/2; the Hoeffding bound is computed as published, with the realised number of "
                  "contributing trials, which a local model with memory can influence; the i.i.d. values assume "
                  "independent, identically distributed trials; the exact supremum is computed for at most 1000 "
                  "trials"),
    "basis": ["Shalm et al., PRL 115, 250402 (2015), supplement (S1)-(S4), Table I, Tables S-I and S-II",
              "Bierhorst, J. Phys. A 48, 195302 (2015)",
              "Giustina et al., PRL 115, 250401 (2015), supplement (S2)-(S17)",
              T("Hoeffding, J. Am. Stat. Assoc. 58, 13 (1963); Azuma, Tohoku Math. J. 19, 357 (1967): the bound for "
                "martingales with bounded increments")],
    "conflicts": [T("the prediction-based ratio of Zhang, Glancy and Knill (Shalm et al.'s other method) is not "
                    "implemented"),
                  T("Giustina et al.'s Hoeffding bound uses the realised number M of contributing trials; an exact "
                    "enumeration over local models with memory finds it exceeded by up to 26 % in samples of 320 "
                    "trials, reached by a model that stops producing contributing events once it is ahead (a "
                    "finding of this engine's design of 2026-11-27, a hypothesis until an independent review); the "
                    "binomial bound with N_χ fixed in advance holds")],
}

#: the largest number of trials ``exact_local_sup`` accepts (its cost grows as the cube of the trials)
EXACT_MAX_TRIALS = 1000

_LOG_SWITCH = 1e-290  # below this the binomial tail is summed in logarithms


# --- checks ------------------------------------------------------------------------------------------------------
def _eps(eps) -> float:
    e = float(eps)
    if not (math.isfinite(e) and 0.0 <= e < 1.0):
        raise ValueError(T("the excess predictability ε must lie in [0, 1)"))
    return e


def _count(x) -> int:
    v = float(x)
    if not (math.isfinite(v) and v >= 0.0 and v == math.floor(v)):
        raise ValueError(T("counts must be non-negative integers"))
    return int(v)


def _tables(counts) -> list:
    t = [[np.asarray(BS.plus_table(counts[i][j]), float) for j in (0, 1)] for i in (0, 1)]
    for row in t:
        for x in row:
            if x.shape != (2, 2):
                raise ValueError(T("counts must be four 2 × 2 tables (or two-detector tables)"))
            for v in x.ravel():
                _count(v)
    return t


# --- Shalm et al. / Bierhorst ------------------------------------------------------------------------------------
def success_bound(eps: float = 0.0) -> float:
    """The largest P(J_k = +1) of a trial in Shalm's sequence T under local realism with each party's setting
    predictability at most (1 + eps)/2: 1/2 + eps/(1 + eps^2) (their (S4); from (S3), pa pb / (pa pb + pa' pb') at
    pa = pb = (1 + eps)/2)."""
    e = _eps(eps)
    return 0.5 + e / (1.0 + e * e)


def _log_binom_tail(k0: int, n: int, q: float) -> float:
    """ln P(Bin(n, q) >= k0) for k0 > n q (the terms decrease): log-sum-exp of the terms until they fall by e^-50."""
    lg_n = special.gammaln(n + 1.0)
    total = -math.inf
    first = None
    k = k0
    chunk = 4096
    while k <= n:
        ks = np.arange(k, min(n, k + chunk - 1) + 1, dtype=float)
        lt = (lg_n - special.gammaln(ks + 1.0) - special.gammaln(n - ks + 1.0)
              + special.xlogy(ks, q) + special.xlog1py(n - ks, -q))
        if first is None:
            first = float(lt[0])
        total = float(np.logaddexp(total, special.logsumexp(lt)))
        if lt[-1] < first - 50.0:
            break
        k += chunk
    return total


def _ns_nchi(n_s, n_chi) -> tuple[int, int]:
    ns, n = _count(n_s), _count(n_chi)
    if ns > n:
        raise ValueError(T("N_S cannot exceed N_χ"))
    return ns, n


def binomial_martingale_p(n_s: int, n_chi: int, eps: float = 0.0) -> float:
    """Shalm et al.'s p-value (supplement (S2), (S4); Bierhorst 2015): P(Bin(N_chi, 1/2 + eps/(1 + eps^2)) >= N_S),
    an upper bound on the probability of at least N_S successes (++ab) among the first N_chi trials of the sequence T
    for any local model with memory, valid when N_chi is fixed before the data are seen. Exact in floating point down
    to 1e-300; a smaller value underflows (use ``binomial_martingale_log10p``)."""
    ns, n = _ns_nchi(n_s, n_chi)
    q = success_bound(eps)
    if ns == 0:
        return 1.0
    return float(sps.binom.sf(ns - 1, n, q))


def binomial_martingale_log10p(n_s: int, n_chi: int, eps: float = 0.0) -> float:
    """log10 of ``binomial_martingale_p``, also where p underflows (the tail summed in logarithms below 1e-290)."""
    ns, n = _ns_nchi(n_s, n_chi)
    q = success_bound(eps)
    if ns == 0:
        return 0.0
    p = float(sps.binom.sf(ns - 1, n, q))
    if p >= _LOG_SWITCH:
        return math.log10(p)
    return _log_binom_tail(ns, n, q) / math.log(10.0)


def contributing(counts) -> tuple[int, int]:
    """(N_S, N_chi): the number of ++ at a1 b1 and the number of trials in Shalm's sequence T (++ a1 b1, +0 a1 b2,
    0+ a2 b1, ++ a2 b2) in the tables ``counts`` (of the trials up to the stopping point)."""
    t = _tables(counts)
    n_s = int(t[0][0][0, 0])
    return n_s, int(n_s + t[0][1][0, 1] + t[1][0][1, 0] + t[1][1][0, 0])


# --- Giustina et al. ---------------------------------------------------------------------------------------------
def _eps_pm(eps) -> tuple[float, float]:
    if np.ndim(eps) == 0:
        ea = eb = _eps(eps)
    else:
        ea, eb = (_eps(x) for x in eps)
    return ea + eb + ea * eb, ea + eb - ea * eb


def hoeffding_ch_p(counts, n_trials: int, eps=0.0, q_fail: float = 0.0, streak: int | None = None,
                   streak_stops: int = 0) -> dict:
    """Giustina et al.'s p-value bound as published (supplement (S8)-(S17)).

    ``eps``: the excess predictability of each party (one number for both, or (eps_A, eps_B)); ``n_trials``: the
    number N of valid trials; ``q_fail``: the probability that a trial's setting probabilities leave the bound (S9),
    with ``streak`` s the length of a run of non-contributing trials after which the concentrated process also stops
    (published: 10**6) and ``streak_stops`` the number of such extra stops in the data (published: none, the longest
    streak being 165 190). Returns {"Z", "M", "r", "c", "p", "eps_plus", "eps_minus"}: the process value (Z_J, or Z_K
    with q_fail > 0), the number of stopping times, the increments' range, c = Z / sqrt(M) and p = exp(-2 c^2 / r^2)
    (1 when Z <= 0).

    Caveat (EX2b design §3.3; a finding of the design and a hypothesis until review): M is the realised number of
    contributing trials, not a number fixed in advance; the exact supremum over local models with memory exceeds this
    bound in samples of 160 and 320 trials (``exact_local_sup("hoeffding", ...)``)."""
    t = _tables(counts)
    ep, em = _eps_pm(eps)
    n = _count(n_trials)
    plus = t[0][0][0, 0]
    minus = t[0][1][0, 1] + t[1][0][1, 0] + t[1][1][0, 0]
    if n < plus + minus:
        raise ValueError(T("the number of trials cannot be less than the number of contributing trials"))
    qf = float(q_fail)
    if not (math.isfinite(qf) and 0.0 <= qf <= 1.0):
        raise ValueError(T("{name} must lie in [0, 1]", name="q_f"))
    up, dn = 4.0 / (1.0 + ep), 4.0 / (1.0 - em)
    Z = plus * up - minus * dn
    r = up + dn
    M = int(plus + minus) + 1 + _count(streak_stops)
    if qf > 0.0:
        if streak is None:
            raise ValueError(T("with q_f > 0 the streak length s is needed (Giustina et al.: 10⁶)"))
        s = _count(streak)
        Z -= n * qf / (1.0 - em)
        r += s * qf / (1.0 - em)
    c = Z / math.sqrt(M)
    p = math.exp(-2.0 * c * c / (r * r)) if Z > 0.0 else 1.0
    return {"Z": Z, "M": M, "r": r, "c": c, "p": p, "eps_plus": ep, "eps_minus": em}


# --- the i.i.d. comparison -------------------------------------------------------------------------------------
def iid_z(counts):
    """J / se from the counts (``bell_stats.j_estimate``: the multinomial error of each setting pair); a z-score that
    assumes independent, identically distributed trials. None when a setting pair has no trials or se = 0."""
    J, se = BS.j_estimate(_tables(counts))
    if J is None or not se:
        return None
    return J / se


def iid_p(counts):
    """The one-sided normal p-value of ``iid_z`` (assumes i.i.d. trials and the normal approximation)."""
    z = iid_z(counts)
    return None if z is None else float(sps.norm.sf(z))


def normal_equivalent(p: float) -> float:
    """The one-sided standard normal quantile z with P(N(0, 1) >= z) = p (the "number of standard deviations" the
    papers quote beside a p-value)."""
    x = float(p)
    if not (0.0 <= x <= 1.0):
        raise ValueError(T("{name} must lie in [0, 1]", name="p"))
    return float(sps.norm.isf(x))


# --- the exact supremum over local models with memory ----------------------------------------------------------
_STRATEGIES = tuple(itertools.product((1, 0), repeat=4))  # (A at a1, A at a2, B at b1, B at b2): 1 "+", 0 "0"


def _settings(eps: float, joint: bool) -> list[tuple[float, float, float, float]]:
    """The extreme setting distributions (x11, x12, x21, x22). Independent parties (Shalm et al.): each party's
    probability of its first setting in [(1 - eps)/2, (1 + eps)/2]. Joint (Giustina et al.'s (S9)): every x_ij in
    [(1 - eps-)/4, (1 + eps+)/4] with sum 1, eps_A = eps_B = eps."""
    if not joint:
        lo, hi = (1.0 - eps) / 2.0, (1.0 + eps) / 2.0
        return [(pa * pb, pa * (1 - pb), (1 - pa) * pb, (1 - pa) * (1 - pb)) for pa in (lo, hi) for pb in (lo, hi)]
    ep, em = 2 * eps + eps * eps, 2 * eps - eps * eps
    lo, hi = (1.0 - em) / 4.0, (1.0 + ep) / 4.0
    out = []
    for free in range(4):
        for rest in itertools.product((lo, hi), repeat=3):
            xf = 1.0 - sum(rest)
            if lo - 1e-15 <= xf <= hi + 1e-15:
                x = list(rest)
                x.insert(free, xf)
                out.append(tuple(x))
    return out


def _hull(points) -> list[tuple[float, float]]:
    """The vertices of the convex hull of 2-D points (Andrew's monotone chain)."""
    pts = sorted({(round(a, 15), round(b, 15)) for a, b in points})
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def trial_choices(eps: float = 0.0, joint: bool = False) -> list[tuple[float, float]]:
    """The extreme points (P(+ event), P(- event)) of one trial over the 16 deterministic local strategies and the
    extreme setting distributions: the + event is ++ at a1 b1, the - events +0 at a1 b2, 0+ at a2 b1, ++ at a2 b2.
    ``joint``: Giustina et al.'s bound on the joint setting probabilities instead of independent parties."""
    e = _eps(eps)
    pts = []
    for a1, a2, b1, b2 in _STRATEGIES:
        for x11, x12, x21, x22 in _settings(e, joint):
            pts.append((x11 * a1 * b1, x12 * a1 * (1 - b2) + x21 * (1 - a2) * b1 + x22 * a2 * b2))
    return _hull(pts)


def _step(V, choices, shift_plus, shift_minus):
    best = None
    for s, f in choices:
        cand = (1.0 - s - f) * V + s * shift_plus + f * shift_minus
        best = cand if best is None else np.maximum(best, cand)
    return best


def exact_local_sup(stat: str, n_trials: int, *, n_s: int | None = None, n_chi: int | None = None,
                    c: float | None = None, m: int | None = None, eps: float = 0.0) -> float:
    """The exact supremum, over every local model with memory, of a tail probability after ``n_trials`` trials.

    ``stat``:
    * "binomial" (``n_s``, ``n_chi``): P(at least n_s ++ a1 b1 among the first n_chi trials of Shalm's sequence T),
      settings of independent parties (Shalm et al.); never above ``binomial_martingale_p`` and tending to it as the
      trials grow;
    * "hoeffding" (``c``): P(Z >= c sqrt(M)), Z Giustina et al.'s process and M the realised number of contributing
      trials + 1, as the published bound is applied (settings bounded jointly, their (S9));
    * "hoeffding_n" (``c``): P(Z >= c sqrt(n_trials)), the number of steps fixed (Azuma-Hoeffding applies);
    * "hoeffding_m" (``c``, ``m``): P(Z >= c sqrt(m)) with Z taken at the m-th contributing trial (or at the end if
      fewer occur), m fixed in advance (Azuma-Hoeffding applies to the concentrated process).

    A local model chooses before each trial, knowing the past, a deterministic strategy (each side's outcome for each
    of its settings) and setting probabilities within the predictability bound ``eps``; the value is linear in that
    choice, so dynamic programming over the counts with the trial's extreme points (``trial_choices``) gives the
    supremum exactly."""
    n = _count(n_trials)
    if not 1 <= n <= EXACT_MAX_TRIALS:
        raise ValueError(T("exact_local_sup: between 1 and {limit:d} trials (the cost grows as their cube)",
                           limit=EXACT_MAX_TRIALS))
    e = _eps(eps)
    need = {"binomial": ("n_s", "n_chi"), "hoeffding": ("c",), "hoeffding_n": ("c",), "hoeffding_m": ("c", "m")}
    if stat not in need:
        raise ValueError(T("exact_local_sup: unknown statistic {stat}", stat=str(stat)))
    given = {"n_s": n_s, "n_chi": n_chi, "c": c, "m": m}
    missing = [k for k in need[stat] if given[k] is None]
    if missing:
        raise ValueError(T("exact_local_sup: {stat} needs {what}", stat=stat, what=missing))

    if stat == "binomial":
        ns, nchi = _ns_nchi(n_s, n_chi)
        if ns == 0:
            return 1.0
        choices = trial_choices(e, joint=False)
        # V[j, s]: j events of T so far (0..n_chi), s successes (0..n_s, n_s absorbing)
        V = np.zeros((nchi + 1, ns + 1))
        V[:, ns] = 1.0
        for _ in range(n):
            sp = np.zeros_like(V)
            sp[:-1, :-1] = V[1:, 1:]
            sp[:-1, -1] = V[1:, -1]
            sm = np.zeros_like(V)
            sm[:-1, :] = V[1:, :]
            new = _step(V, choices, sp, sm)
            new[-1, :] = V[-1, :]  # N_chi reached: the outcome is decided
            V = new
        return float(V[0, 0])

    cc = float(c)
    if not math.isfinite(cc):
        raise ValueError(T("exact_local_sup: {stat} needs {what}", stat=stat, what=["c"]))
    ep, em = 2 * e + e * e, 2 * e - e * e
    up, dn = 4.0 / (1.0 + ep), 4.0 / (1.0 - em)
    u = np.arange(n + 1, dtype=float)[:, None]
    d = np.arange(n + 1, dtype=float)[None, :]
    Z = up * u - dn * d
    if stat == "hoeffding":
        thr = cc * np.sqrt(u + d + 1.0)
    elif stat == "hoeffding_n":
        thr = np.full_like(Z, cc * math.sqrt(n))
    else:
        mm = _count(m)
        if mm < 1:
            raise ValueError(T("exact_local_sup: {stat} needs {what}", stat=stat, what=["m"]))
        thr = np.full_like(Z, cc * math.sqrt(mm))
    tol = 1e-9 * np.maximum(1.0, np.abs(thr))
    V = (Z >= thr - tol).astype(float)
    frozen = (u + d >= _count(m)) if stat == "hoeffding_m" else None
    choices = trial_choices(e, joint=True)
    for i in range(n - 1, -1, -1):
        # the states after i trials have u + d <= i; their successors lie in V[: i + 2, : i + 2]
        k = i + 1
        new = _step(V[:k, :k], choices, V[1:k + 1, :k], V[:k, 1:k + 1])
        if frozen is not None:
            new = np.where(frozen[:k, :k], V[:k, :k], new)
        V = new
    return float(V[0, 0])
