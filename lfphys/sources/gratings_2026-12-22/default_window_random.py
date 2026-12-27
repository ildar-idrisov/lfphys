# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The default window of ``core.optics.gratings.solve`` (orders=None) on random gratings, against explicit windows of
601 orders (review AB3-E-FIX F-1: on chosen gratings, all with four fills, it had looked better than it was). Sets, each
with its own seed: metal ridges in p light (18 round complex indices of the kind of Al, Ag, Au, Cu, Cr, Ni, W, Pt, Ti
between 0.40 and 1.55 um; a third with fills k/q, q up to 13, the others 0.02-0.98; periods 0.4-5 and depths 0.02-1.5
wavelengths; from the air or from glass; on glass, silicon, the air or the metal), dielectric ridges on a metal in p
light, stacks of one to three layers with two blocks in p light, dielectrics in p light, all of these materials in s
light. For each set: how many came back ``converged``, how many of these with an error above the tolerance, the largest
error among them, how often and by how much the error is above the estimate, how many of the unconverged ones have an
error above the tolerance (the others are false alarms), their orders and errors. «Reference»: how much the reference
itself moves between 421 and 601 orders in the converged cases. Then every case above its tolerance or estimate, and
the converged ones whose reference moves by more than the tolerance. The seeds were not used to choose the rule; the
seeds 9002-9006 (350 gratings) served the rule before it, the first try compared with +9 and +14 only: one of its 292
converged cases was above the tolerance (2.1e-3, estimate 1.1e-3). About an hour of CPU.
Output: default_window_random.txt beside this script (run in Docker:
OMP_NUM_THREADS=1 python sources/gratings_2026-12-22/default_window_random.py --jobs 2)."""

import argparse
import math
import multiprocessing
import os
import time

import numpy as np

from lfphys.core.optics import gratings as G

METALS = {"Al 400": (0.5 + 4.9j, 0.40), "Al 630": (1.4 + 7.6j, 0.63), "Al 1550": (1.4 + 15.0j, 1.55),
          "Ag 400": (0.05 + 2.1j, 0.40), "Ag 530": (0.06 + 3.3j, 0.53), "Ag 630": (0.06 + 4.2j, 0.63),
          "Ag 1550": (0.14 + 11.4j, 1.55), "Au 450": (1.5 + 1.9j, 0.45), "Au 530": (0.5 + 2.2j, 0.53),
          "Au 630": (0.18 + 3.4j, 0.63), "Au 1550": (0.55 + 11.5j, 1.55), "Cu 530": (1.1 + 2.6j, 0.53),
          "Cu 650": (0.25 + 3.4j, 0.65), "Cr 630": (3.1 + 3.3j, 0.63), "Ni 630": (2.0 + 3.9j, 0.63),
          "W 630": (3.6 + 2.9j, 0.63), "Pt 630": (2.3 + 4.3j, 0.63), "Ti 630": (2.7 + 3.4j, 0.63)}
DIELECTRICS = {f"n {n}": (n, 0.60) for n in (1.3, 1.5, 1.8, 2.0, 2.4, 3.0, 3.5, 4.0)}
SETS = {"metal ridges, p": (9102, 300), "ridges on a metal, p": (9106, 40), "stacks, p": (9105, 40),
        "dielectrics, p": (9103, 40), "s light": (9104, 40)}


def cases(what):
    """(description, the arguments of ``solve``) of the set ``what``."""
    seed, count = SETS[what]
    rng = np.random.default_rng(seed)
    media = DIELECTRICS if what == "dielectrics, p" else {**METALS, **DIELECTRICS} if what == "s light" else METALS
    for _ in range(count):
        name = str(rng.choice(list(media)))
        n, lam = media[name]
        q = int(rng.integers(2, 14))
        f = int(rng.integers(1, q)) / q if rng.random() < 1 / 3 else float(rng.uniform(0.02, 0.98))
        d, h = float(rng.uniform(0.4, 5.0)) * lam, math.exp(rng.uniform(math.log(0.02), math.log(1.5))) * lam
        nin = 1.5 if rng.random() < 0.2 else 1.0
        th = 0.0 if rng.random() < 0.4 else float(rng.uniform(0, 1.2))
        nout = [1.5, n, 1.0, 3.5][int(rng.choice(4, p=[0.45, 0.4, 0.05, 0.1]))]
        lay, more = G.lamellar(h, f, n, nin), ""
        if what == "ridges on a metal, p":
            r, nout = [1.45, 1.6, 2.1, 3.5][int(rng.integers(4))], n
            lay, more = G.lamellar(h, f, r, nin), f"ridges {r}, "
        if what == "stacks, p":
            lay = []
            for _k in range(int(rng.integers(1, 4))):
                x = np.sort(rng.uniform(0, 1, 4))
                lay.append(G.Layer(float(rng.uniform(0.03, 0.5)) * lam, nin,
                                   ((x[0], x[1], n), (x[2], x[3], [n, 1.5, 2.4][int(rng.integers(3))]))))
            more = "blocks " + " | ".join(", ".join(f"{a:.4f}-{b:.4f} {m:g}" for a, b, m in L.blocks)
                                          + f", {L.thickness:.4f} thick" for L in lay) + ", "
        text = f"{name}, {more}fill {f:.4f}, d {d:.4f}, h {h:.4f}, theta {th:.4f}, from {nin:g} into {nout:g}"
        yield text, (lay, d, lam, nin, nout, th, "s" if what == "s light" else "p")


def farthest(a, b):
    lo, hi = max(a["window"][0], b["window"][0]), min(a["window"][1], b["window"][1])
    return max(abs(G.order(a, m, side) - G.order(b, m, side)) for m in range(lo, hi + 1) for side in "RT")


def one(job):
    what, text, args = job
    t0 = time.process_time()
    try:
        r = G.solve(*args)
    except ValueError as e:
        return what, text, str(e)
    cpu = time.process_time() - t0
    lo, hi = r["window"]
    M = max(300, -lo + 10, hi + 10)
    ref, less = G.solve(*args, orders=M), G.solve(*args, orders=max(210, int(0.7 * M)))
    return what, text, dict(N=r["orders"].size, est=r["truncation"], conv=r["converged"], err=farthest(r, ref),
                            drift=farthest(less, ref), cpu=cpu)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=1)
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--out", default=os.path.join(here, "default_window_random.txt"))
    a = ap.parse_args()
    lines = []

    def p(s=""):
        print(s, flush=True)
        lines.append(s)

    jobs = [(what, *c) for what in SETS for c in cases(what)]
    if a.jobs > 1:
        with multiprocessing.get_context("spawn").Pool(a.jobs) as pool:
            rows = []
            for n, row in enumerate(pool.imap(one, jobs, chunksize=1), 1):
                rows.append(row)
                if n % 25 == 0:
                    print(f"  {n} of {len(jobs)}", flush=True)
    else:
        rows = [one(j) for j in jobs]
    p(f"tolerance {G.TOLERANCE:g}, first window +{G.MARGIN}, looking back {G.LOOK_BACK}, cap {G.MAX_ORDERS}")
    p(f"{'set':22s} cases | converged  error > tol  largest | above the estimate, by at most | unconverged  error > tol "
      " orders     largest error  estimates | reference")
    for what in SETS:
        q = [r for w, _, r in rows if w == what and isinstance(r, dict)]
        c, u = [r for r in q if r["conv"]], [r for r in q if not r["conv"]]
        over = [r["err"] / r["est"] for r in q if r["err"] > r["est"] and r["err"] > 1e-4]
        p(f"{what:22s} {len(q):5d} | {len(c):9d} {sum(r['err'] > G.TOLERANCE for r in c):12d}  "
          f"{max(r['err'] for r in c):7.1e} | {len(over):18d}  {max(over, default=0):13.2f} | {len(u):11d}"
          + (f"  {sum(r['err'] > G.TOLERANCE for r in u):11d}  {min(r['N'] for r in u)}-{max(r['N'] for r in u)}  "
             f"{max(r['err'] for r in u):13.1e}  {min(r['est'] for r in u):.0e}-{max(r['est'] for r in u):.0e}" if u else " " * 56)
          + f" | {max(r['drift'] for r in c):.0e}")
    p("(«above the estimate»: errors above 1e-4 only)")
    cpu = [r["cpu"] for _, _, r in rows if isinstance(r, dict)]
    p(f"CPU of the default window: the median {np.median(cpu):.2f} s, the largest {max(cpu):.1f} s")
    p("\ncases above the tolerance (converged) or the estimate, or converged with a reference that moves by more than the "
      "tolerance")
    for what, text, r in rows:
        if not isinstance(r, dict):
            p(f"  {what}: {text}: refused, {r}")
        elif r["conv"] and max(r["err"], r["drift"]) > G.TOLERANCE or r["err"] > r["est"] and r["err"] > 1e-4:
            p(f"  {what}: {text}: {r['N']} orders, estimate {r['est']:.1e}, error {r['err']:.1e} "
              f"(the reference moves by {r['drift']:.0e}), converged {r['conv']}")
    with open(a.out, "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
