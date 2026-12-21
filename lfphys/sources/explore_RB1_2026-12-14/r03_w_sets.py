# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 R03, step W3: two run sets on the world's own bench (``visualizations/r03_sorkin_plate_2d/engine/
apparatus.py``), kept as fixed records (not in CI).

  t1conv    the convergence of D-R03's T1 (design §3.3 T1, §3.8 item 7: the light-sheet window is kept as a screen
            after this check): the screen «Window in a light sheet»'s set-up (slits A, C of 1 λ at ∓2 λ, B a window
            of width 1 λ lowered to V_B in a Gaussian sheet of 1/e² radius 0.5 λ and height 6 E₀, edges 0.4 λ, L = 6 λ,
            σz = 2 λ, σx = 3 λ, the free half-width 11 λ) for V_B ∈ {0, 1, 3} E₀ at the screen's grid λ/10 and
            E₀dt = 0.1, at λ/14, and at λ/10 with E₀dt = 0.05; κ on the screen (x = 0 and the largest |κ| over
            |x| ≤ d + a) and in the far field (θ = 0 and the largest |κ| over |θ| ≤ 30°) at E/E₀ = 0.85, 1, 1.15;
  hardwall  the hard-wall limit beyond the grid's reach on CI (design §3.8 item 4): S1's plate (Bach et al.'s ratios at
            a = λ, plugs of the wall's material) with a reflecting wall of V₀ = 5, 10, 20 E₀ at λ/16, and V₀ = 5, 10 E₀
            at λ/12 (20 E₀ is not resolved there by the engine's rule): the same readouts.

Each variant is the eight closures to one common end (``apparatus.Family``: tol 1e-9, the end 1.1 × the slowest),
without the companion runs (the grids are the comparison). Prints a table (the kept outputs are ``r03_w_t1conv.txt``
and ``r03_w_hardwall.txt``) and writes each variant's numbers as JSON into ``--out`` (run data, not kept). Heavy: about
40 min of 4 cores for t1conv, 50 min for hardwall (run under the host's lock).

Usage: python3 r03_w_sets.py --set t1conv [--jobs 4] [--out runs]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.normpath(os.path.join(_HERE, "..", "..", ".."))
for _p in ("lfphys", "visualizations", os.path.join("visualizations", "server")):
    _p = os.path.join(_REPO, _p)
    if _p not in sys.path:
        sys.path.append(_p)

T1 = dict(a=1.0, aB=1.0, d=2.0, w=0.5, edge=0.4, wall="sheet", V0=6.0, L=6.0, sx=3.0, sz=2.0, x_free=11.0)
S1 = dict(a=1.0, d=4.4, w=1.6, edge=0.5, wall="reflecting", V0=2.5, L=8.0, sx=5.0, sz=2.0, x_free=18.0)
SETS = {
    "t1conv": [(f"VB{vb:g}_{tag}", dict(T1, window_V=vb, h=h, dtE=dtE))
               for vb in (0.0, 1.0, 3.0) for tag, h, dtE in (("h10", 0.1, 0.1), ("h14", 1 / 14, 0.1),
                                                             ("h10dt", 0.1, 0.05))],
    "hardwall": [(f"V{v:g}_h{n}", dict(S1, V0=v, h=1 / n, dtE=0.1)) for v, n in
                 ((5.0, 16), (10.0, 16), (20.0, 16), (5.0, 12), (10.0, 12))],
}
ENERGIES = (0.85, 1.0, 1.15)


def variant(args) -> dict:
    name, q, outdir = args
    os.environ.setdefault("LFPHYS_NO_GPU", "1")
    import numpy as np
    from r03_sorkin_plate_2d.engine import apparatus as AP
    t0 = time.time()
    plate = AP.Plate(a=q["a"], d=q["d"], w=q["w"], edge=q["edge"], wall=q["wall"], V0=q["V0"], aB=q.get("aB"),
                     window_V=q.get("window_V"))
    geo = AP.Geometry(plate, L=q["L"], sx=q["sx"], sz=q["sz"], x_free=q["x_free"], h=q["h"])
    rs = AP.resolution(plate, geo, geo.h)
    fam = AP.Family(geo, companion=False, image_E=None, dt_E0=q["dtE"])
    fam.axis_E = np.asarray(ENERGIES)
    fam.run()
    res = fam.analyse()
    far = res["far"]
    j0 = far["j0"]
    q0 = far["quality"]
    out = {"name": name, "params": {k: v for k, v in q.items()}, "grid": list(fam.main.g.shape),
           "t_end": res["end"]["t_end"], "resolution": rs["ratio"], "kn0": res["kn0"], "kn_max": res["kn_max"],
           "kf0": [float(v) for v in res["kf0"]], "kf_max": [float(v) for v in res["kf_max"]],
           "leak_A": [float(v) for v in q0["leak"]["A"][:, j0]],
           "scat_AC": [float(v) for v in q0["scattering"]["AC"]["A"][:, j0]],
           "cB_cA": [float(abs(far["connected"]["B"][i, j0]) / abs(far["connected"]["A"][i, j0]))
                     for i in range(len(ENERGIES))],
           "leftover_ok": all(c["ok"] for c in res["end"]["check"]),
           "leftover_max": max(c["leftover"] for c in res["end"]["check"]), "norm_dev": res["norm_dev"],
           "symmetry": res["symmetry"], "cpu_s": time.time() - t0}
    if outdir:
        os.makedirs(outdir, exist_ok=True)
        with open(os.path.join(outdir, f"r03w_{name}.json"), "w") as f:
            json.dump(out, f, indent=1)
    return out


def report(set_name: str, res: list[dict], wall: float):
    print(f"# r03_w_sets.py --set {set_name} (RB1 R03, step W3; Docker lfphys-viz, CPU, one FFT thread per process); "
          f"wall {wall:.0f} s; energies E/E0 = {', '.join(f'{e:g}' for e in ENERGIES)}")
    print("# kn0: kappa on the screen at x = 0; kn_max: largest |kappa| over |x| <= d + a; kf0, kf_max: the far field "
          "at theta = 0 and the largest over |theta| <= 30 deg, per energy; cB/cA: the middle aperture's own amplitude "
          "over slit A's at theta = 0; res: the grid's resolution ratio (< 1 passes)")
    hdr = f"{'variant':12s} {'grid':>10s} {'t_end':>7s} {'res':>5s} {'kn0':>12s} {'kn_max':>10s}"
    hdr += "".join(f" {'kf0@' + format(e, 'g'):>11s}" for e in ENERGIES)
    hdr += "".join(f" {'kfmax@' + format(e, 'g'):>10s}" for e in ENERGIES)
    hdr += f" {'cB/cA@1':>8s} {'left ok':>7s} {'cpu s':>6s}"
    print(hdr)
    for r in res:
        line = f"{r['name']:12s} {'x'.join(map(str, r['grid'])):>10s} {r['t_end']:7.3f} {r['resolution']:5.2f} " \
               f"{r['kn0']: .5e} {r['kn_max']:.4e}"
        line += "".join(f" {v: .4e}" for v in r["kf0"])
        line += "".join(f" {v:.4e}" for v in r["kf_max"])
        line += f" {r['cB_cA'][1]:8.4f} {str(r['leftover_ok']):>7s} {r['cpu_s']:6.0f}"
        print(line)
    # the differences against each group's reference (the first variant of the group: the screen's or λ/16's grid)
    print("\n# differences against the reference variant of each group (absolute)")
    groups = {}
    for r in res:
        groups.setdefault(r["name"].split("_")[0], []).append(r)
    for gname, rr in groups.items():
        ref = rr[0]
        for r in rr[1:]:
            dn0 = r["kn0"] - ref["kn0"]
            dnm = r["kn_max"] - ref["kn_max"]
            df0 = max(abs(a - b) for a, b in zip(r["kf0"], ref["kf0"]))
            dfm = max(abs(a - b) for a, b in zip(r["kf_max"], ref["kf_max"]))
            print(f"  {r['name']:12s} vs {ref['name']:12s}: kn0 {dn0: .2e} ({dn0 / ref['kn0']: .1e} rel), kn_max "
                  f"{dnm: .2e}, far kf0 {df0:.2e}, far kf_max {dfm:.2e} (largest over the energies)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", required=True, choices=sorted(SETS))
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--out", default="runs", help="a folder for each variant's JSON (run data, not kept)")
    ap.add_argument("--only", nargs="*", default=None, help="run only these variants (names)")
    a = ap.parse_args()
    from multiprocessing import get_context
    todo = [(n, q, a.out) for n, q in SETS[a.set] if not a.only or n in a.only]
    t0 = time.time()
    with get_context("fork").Pool(a.jobs) as pool:
        res = pool.map(variant, todo, chunksize=1)
    report(a.set, res, time.time() - t0)


if __name__ == "__main__":
    main()
