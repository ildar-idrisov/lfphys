# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX2b design (2026-11-27), E37M: the p-values without the i.i.d. assumption that the two loophole-free photon tests
computed, checked by exact enumeration over every local model with memory on small samples.

* Shalm et al. 2015 (supplement §I A, B; Bierhorst 2015): among the trials whose outcome is ++ab, +0ab', 0+a'b or
  ++a'b' (the sequence T), the number N_S of ++ab in the first N_chi has P(N_S >= n) <= P(Bin(N_chi, p_eps) >= n),
  p_eps = 1/2 + eps/(1 + eps^2) for setting predictability <= (1 + eps)/2 (their (S2), (S4)).
* Giustina et al. 2015 (supplement §VII): the CH-Eberhard process Z with increments +4/(1 + eps_+) (++ at a1b1) and
  -4/(1 - eps_-) (+0 a1b2, 0+ a2b1, ++ a2b2), concentrated on the contributing trials (M of them, plus the last
  trial); Hoeffding: P(Z >= c sqrt(M)) <= exp(-2 c^2 / r^2), r the increments' range (their (S12)-(S14)).

The enumeration: a local model chooses, before each trial and knowing the whole past, one of the 16 deterministic
strategies (outcomes "+"/"0" for both settings of both sides) and, within the predictability bound, the settings'
probabilities; by linearity the best choice is a deterministic strategy at a corner of the settings' box. Dynamic
programming over the counts gives the exact supremum of the tail probability over all such models. Pure Python; run
in Docker (image lfphys-viz) with argv[1] the report file."""
import itertools
import math
import sys
from functools import lru_cache

from scipy import stats as sps

out = open(sys.argv[1], "w")


def say(*a):
    print(*a, flush=True)
    print(*a, file=out, flush=True)


STRATS = list(itertools.product((1, 0), repeat=4))   # (A(a), A(a'), B(b), B(b')): 1 "+", 0 "0"


def corners(eps):
    lo, hi = (1 - eps) / 2, (1 + eps) / 2
    return [(pa, pb) for pa in (lo, hi) for pb in (lo, hi)]


def event_probs(st, pa, pb):
    """per trial: P(++ab) (a success of Shalm's T, Giustina's +4 event), P(other T events) for strategy st and the
    settings' probabilities pa = P(a), pb = P(b)."""
    Aa, Aa2, Bb, Bb2 = st
    s = pa * pb * (Aa and Bb)
    f = pa * (1 - pb) * (Aa and not Bb2) + (1 - pa) * pb * ((not Aa2) and Bb) + (1 - pa) * (1 - pb) * (Aa2 and Bb2)
    return s, f


say("== 1. the largest P(J = +1 | T) over the 16 strategies and the settings' box corners (Shalm (S4))")
for eps in (0.0, 1e-3, 3e-3, 2.4e-4 * 2, 0.05):
    best = 0.0
    for st in STRATS:
        for pa, pb in corners(eps):
            s, f = event_probs(st, pa, pb)
            if s + f > 0:
                best = max(best, s / (s + f))
    say(f"   eps {eps:g}: max {best:.12f}; 1/2 + eps/(1 + eps^2) = {0.5 + eps / (1 + eps * eps):.12f}")


def sup_shalm(n_trials, n_chi, n_s, eps):
    """the exact supremum over local models with memory of P(at least n_s successes among the first n_chi T events
    within n_trials trials)."""
    choices = [event_probs(st, pa, pb) for st in STRATS for pa, pb in corners(eps)]

    @lru_cache(maxsize=None)
    def V(i, j, s):
        if s >= n_s:
            return 1.0
        if j >= n_chi or i >= n_trials or s + (n_chi - j) < n_s:
            return 0.0
        return max(ps * V(i + 1, j + 1, s + 1) + pf * V(i + 1, j + 1, s) + (1 - ps - pf) * V(i + 1, j, s)
                   for ps, pf in choices)
    return V(0, 0, 0)


say("\n== 2. Shalm's binomial bound against the exact supremum (small samples)")
worst = 0.0
for eps in (0.0, 3e-3):
    pe = 0.5 + eps / (1 + eps * eps)
    for n_chi in (4, 8, 12):
        for n_trials in (n_chi, 3 * n_chi):
            for n_s in range(n_chi // 2, n_chi + 1):
                sup = sup_shalm(n_trials, n_chi, n_s, eps)
                bound = sps.binom.sf(n_s - 1, n_chi, pe)
                worst = max(worst, sup / bound)
                if n_s in (n_chi // 2 + 1, n_chi):
                    say(f"   eps {eps:g}, N_chi {n_chi:2d}, trials {n_trials:2d}, N_S >= {n_s:2d}: exact sup {sup:.6e}, "
                        f"binomial {bound:.6e}")
say(f"   largest (exact sup)/(binomial bound) over all cases: {worst:.12f} (<= 1: the bound holds; = 1: tight)")


def sup_giustina(n_trials, c, eps=0.0):
    """the exact supremum over local models with memory of P(Z >= c sqrt(M)) after n_trials trials, Z the CH-E
    process with Giustina's increments, M = number of contributing trials + 1."""
    ep, em = 2 * eps + eps * eps, 2 * eps - eps * eps
    up, dn = 4 / (1 + ep), 4 / (1 - em)
    choices = [event_probs(st, pa, pb) for st in STRATS for pa, pb in corners(eps)]

    @lru_cache(maxsize=None)
    def V(i, u, d):
        if i == n_trials:
            M = u + d + 1
            return 1.0 if up * u - dn * d >= c * math.sqrt(M) - 1e-12 else 0.0
        return max(ps * V(i + 1, u + 1, d) + pf * V(i + 1, u, d + 1) + (1 - ps - pf) * V(i + 1, u, d)
                   for ps, pf in choices)
    return V(0, 0, 0), (up + dn)


say("\n== 3. Giustina's Hoeffding bound against the exact supremum (small samples, eps = 0)")
worst = 0.0
for n in (5, 10, 20, 40):
    for c in (0.5, 1.0, 2.0, 3.0, 4.0, 6.0):
        sup, r = sup_giustina(n, c)
        bound = math.exp(-2 * c * c / r / r)
        worst = max(worst, sup / bound)
        say(f"   trials {n:2d}, c {c:3.1f}: exact sup {sup:.4e}, Hoeffding exp(-2c^2/r^2) {bound:.4e}")
say(f"   largest (exact sup)/(Hoeffding bound): {worst:.6f}")

say("\n== 4. Shalm's Table I with the binomial bound (eps 0 and 3e-3)")
for n, (ns, nchi) in {1: (1257, 2376), 3: (3800, 7211), 5: (6378, 12127), 7: (8820, 16979)}.items():
    p0 = sps.binom.sf(ns - 1, nchi, 0.5)
    pe = sps.binom.sf(ns - 1, nchi, 0.5 + 3e-3 / (1 + 9e-6))
    say(f"   {n} pulse(s): N_S {ns}, N_chi {nchi}: p {p0:.3e}, adjusted {pe:.3e}")
out.close()


# appended: Giustina's published counts analysed with Shalm's binomial method (the four contributing counts; N_chi
# fixed afterwards here, which the method requires in advance: an illustration of the size, not a valid analysis)
out = open(sys.argv[1], "a")
say("\n== 5. Giustina's counts (S3)-(S6) with the binomial bound (illustration: N_chi was not fixed in advance)")
ns, nchi = 141439, 141439 + 67941 + 58742 + 8392
for eps in (0.0, 2.4e-4):  # eps per party, as Shalm (S4); Giustina eps_A = eps_B = 2.4e-4
    pe = 0.5 + eps / (1 + eps * eps)
    p = sps.binom.sf(ns - 1, nchi, pe)
    say(f"   eps {eps:.3e}: N_S {ns}, N_chi {nchi}: p {p:.3e} (normal-equivalent {sps.norm.isf(p):.1f} sigma)")
out.close()
