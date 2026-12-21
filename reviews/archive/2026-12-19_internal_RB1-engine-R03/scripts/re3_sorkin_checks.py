"""Review R-E3 (2026-12-19): checks of ``lfphys.core.quantum.sorkin`` beyond its unit tests.

1. Incoherent backgrounds: a background set by the states of TWO apertures (any function of S ∩ {j, k}) cancels in
   ε exactly like one set by a single aperture (the third-order alternating sum annihilates every function of the
   closure that does not depend on all three apertures); only a background that depends on all three survives.
   The module's docstring names only "the same in every closure or set by one aperture's state alone"; the design
   §3.4 (3) says «one depending on two apertures would not [cancel]».
2. The decomposition needs a sesquilinear form, not only Q(b, a) = Q(a, b)*: Q(a, b) = |a| |b| has the Hermitian
   symmetry and gives the Born intensities |A|², so ``intensities`` accepts it, and ``decompose`` returns a total that
   is not ε, without a refusal.
3. An independent evaluation of the 14 terms and four groups from their definitions (the explicit ordered sum over
   T ∪ U = ABC) against ``decompose``'s groups on random amplitudes.

Usage: python re3_sorkin_checks.py
"""
from __future__ import annotations

import argparse
import itertools

import numpy as np


def names():
    return ["".join(c) or "0" for k in range(4) for c in itertools.combinations("ABC", k)]


def members(s):
    return set() if s == "0" else set(s)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.parse_args()
    from lfphys.core.quantum import sorkin as S
    rng = np.random.default_rng(19)
    n = 50
    a = {j: 1.0 + 0.3 * (rng.normal(size=n) + 1j * rng.normal(size=n)) for j in "ABC"}
    A = {s: sum(a[j] for j in members(s)) + 0.1 for s in names()}  # affine: Born part gives eps = 0
    P0 = {s: np.abs(A[s]) ** 2 for s in names()}
    scale = max(float(np.max(v)) for v in P0.values())
    print("1. incoherent backgrounds added to affine (ideal-closure) intensities, max |eps| / max P:")
    for label, deps in (("one aperture (A)", ["A"]), ("two apertures (A, B)", ["A", "B"]),
                        ("each pair (AB, BC, AC)", ["AB", "BC", "AC"]), ("all three (A, B, C)", ["ABC"])):
        P = {s: P0[s].copy() for s in names()}
        for grp in deps:
            g = set(grp)
            table = {frozenset(sub): rng.uniform(0.0, 0.5, n) for k in range(len(g) + 1)
                     for sub in itertools.combinations(sorted(g), k)}
            for s in names():
                P[s] = P[s] + table[frozenset(members(s) & g)]
        print(f"   background set by {label:24s}: {float(np.max(np.abs(S.epsilon(P)))) / scale:.1e}")

    print("2. a Hermitian-symmetric but not sesquilinear form, Q(a, b) = |a| |b|:")
    c = {t: rng.normal(size=n) + 1j * rng.normal(size=n) for t in names()}
    Ac = S.amplitudes(c)

    def absform(p, q):
        return np.abs(p) * np.abs(q)
    Pq = S.intensities(Ac, form=absform)  # accepted: Q(A, A) = |A|^2 is real
    Pb = S.intensities(Ac)
    same = max(float(np.max(np.abs(Pq[s] - Pb[s]))) for s in names())
    eps = S.epsilon(Pq)
    d = S.decompose(S.connected(Ac), form=absform)
    print(f"   intensities accepted (equal to |A|^2 to {same:.1e}); decompose(form)['total'] - eps: "
          f"max {float(np.max(np.abs(d['total'] - eps))) / float(np.max(np.abs(eps))):.2f} of max|eps| (no refusal)")

    print("3. the groups from their definitions (explicit ordered sum) against decompose():")
    cc = {t: (rng.normal(size=n) + 1j * rng.normal(size=n)) * 10 ** rng.uniform(-2, 0) for t in names()}
    d = S.decompose(cc)
    full = set("ABC")
    ordered = {(u, v): np.real(np.conj(cc[u]) * cc[v]) for u in names() for v in names()
               if members(u) | members(v) == full}
    grp = {"triple": ordered[("ABC", "ABC")],
           "triple_cross": sum(ordered[(u, "ABC")] + ordered[("ABC", u)] for u in names() if u != "ABC"),
           "looped_pairs": sum(ordered[(j, k)] + ordered[(k, j)] for j, k in (("A", "BC"), ("B", "AC"), ("C", "AB"))),
           "pair_pairs": sum(ordered[(j, k)] + ordered[(k, j)] for j, k in (("AB", "AC"), ("AB", "BC"), ("AC", "BC")))}
    tot = sum(ordered.values())
    sc = float(np.max(np.abs(tot)))
    print(f"   {len(ordered)} ordered pairs; " + ", ".join(
        f"{k}: {float(np.max(np.abs(d['groups'][k] - grp[k]))) / sc:.1e}" for k in grp)
        + f"; total vs eps of the intensities: "
          f"{float(np.max(np.abs(tot - S.epsilon(S.intensities(S.amplitudes(cc)))))) / sc:.1e}")


if __name__ == "__main__":
    main()
