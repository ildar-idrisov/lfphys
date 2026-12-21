# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""[Superseded by ``r03_w_floor2.py`` (review R-W3, W3-6: one point per screen did not bound the screen; the world's
thresholds now come from that script). Kept as the record of the first build's thresholds.]

RB1 R03, step W3: the far field's resolution of each Explore screen of the world ``r03_sorkin_plate_2d`` (RB1 F3's
open item (b); review R-E3, E3-2; P-E3's rule): S1's resolution (``r03_pe3_resolution.txt``: 1.3×10⁻⁶ at θ = 0,
5.7×10⁻⁶ over |θ| ≤ 30° at E₀dt = 0.1) was measured for S1 only; the masks, the light sheet, the wider slits and the
thick or high walls have other distances and scattering.

For one point per screen (for «Closing a slit», whose thresholds go with the closure: every closure on the reflecting
walls or the black one — a mask before or behind on both reflecting walls and the black one, the own plug on the higher
wall and the black one, the other plug), the eight closures run three times
on the world's own bench (``visualizations/r03_sorkin_plate_2d``: the screen's preset and control values, the world's
window, packet and line, no companion): as the screen runs them; with both of the window's faces normal to the beam
moved outwards by λ/8; and with half the time step, E₀dt = 0.05 (the split operator is second order: the error at
E₀dt = 0.1 is 4/3 of the change). Printed per point, at θ = 0 and over |θ| ≤ 30° separately, at the screen's axis
energies and at the κ_far(0, E) curve's energies: the largest change of κ_far for each variation, and the screen's
thresholds = 10 × (4/3 × the time step's change + the faces' change + what this script does not vary, taken from S1:
6×10⁻⁷ at θ = 0, 1.7×10⁻⁶ over |θ| ≤ 30° — the line's truncation, the grid, the run's length, the side layers, the
packet's start), at least S1's (1.3×10⁻⁵, 5.7×10⁻⁵), rounded up to two significant digits (the values of
``RES_FAR_SCREEN`` in the world's ``viz.py``); the near field's changes (κ at x = 0 and the largest over |x| ≤ d + a)
for comparison, and where the largest far-field change sits (energy, angle) with the families' end times.

Writes the table (the kept output is ``r03_w_floor.txt``). Heavy: about an hour of 4 cores (under the host's lock).
Usage: python3 r03_w_floor.py [--jobs 4] [--only closing_front ...]
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.normpath(os.path.join(_HERE, "..", "..", ".."))
for _p in ("lfphys", "visualizations", os.path.join("visualizations", "server")):
    _p = os.path.join(_REPO, _p)
    if _p not in sys.path:
        sys.path.append(_p)

#: (name, screen, the screen's control values)
POINTS = [("closing_front", "closing", {"wallkind": "r25", "how": "front"}),
          ("closing_r5", "closing", {"wallkind": "r5", "how": "plug"}),
          ("closing_back", "closing", {"wallkind": "r25", "how": "back"}),
          ("closing_front_r5", "closing", {"wallkind": "r5", "how": "front"}),
          ("closing_back_r5", "closing", {"wallkind": "r5", "how": "back"}),
          ("closing_front_black", "closing", {"wallkind": "black", "how": "front"}),
          ("closing_black", "closing", {"wallkind": "black", "how": "plug"}),
          ("closing_other", "closing", {"wallkind": "r25", "how": "other"}),
          ("width_a2", "width", {"size": "2"}),
          ("wall_V5_w3.2", "wall", {"height": "5", "thick": "3.2"}),
          ("window_VB1_w2", "window", {"vb": "1", "awin": "2"})]
SHIFT = 1 / 8
#: what this script does not vary (S1's line truncation, grid, run length, side layers, packet start) and S1's
#: thresholds, at θ = 0 and over |θ| ≤ 30° (P-E3, r03_pe3_resolution.txt)
FIXED0, FIXED30 = 6e-7, 1.7e-6
LEAST0, LEAST30 = 1.3e-5, 5.7e-5


def params_of(screen: str, values: dict) -> dict:
    from lfviz import registry
    viz = registry.load("r03_sorkin_plate_2d")
    sc = [s for s in viz["screens"] if s["id"] == screen][0]
    vals = registry.expand_values(sc["controls"], values)
    params, errors = viz["schema"].resolve(sc["preset"], {**sc.get("fixed", {}), **vals})
    assert not errors, errors
    return params


def family(args):
    name, screen, values, kind = args
    moved = kind == "faces"
    os.environ.setdefault("LFPHYS_NO_GPU", "1")
    import numpy as np
    from r03_sorkin_plate_2d import viz as W
    from r03_sorkin_plate_2d.engine import apparatus as AP
    t0 = time.time()
    p = params_of(screen, values)
    plate = W._plate(p)
    geo = W._geometry(p, plate)
    if moved:
        geo = AP.Geometry(plate, L=geo.L, sx=geo.sx, sz=geo.sz, x_free=geo.x_free, h=geo.h,
                          faces=(geo.face_lo - SHIFT, geo.face_hi + SHIFT))
    fam = AP.Family(geo, companion=False, image_E=None, dt_E0=AP.DT_E0 / 2 if kind == "dt" else AP.DT_E0)
    fam.run()
    res = fam.analyse()
    th = res["far"]["theta"]
    m = np.abs(th) <= AP.THETA_MAX + 1e-9
    return {"name": name, "kind": kind, "grid": list(fam.main.g.shape), "faces": [geo.face_lo, geo.face_hi],
            "kf": res["far"]["kappa"][:, m], "E": res["far"]["E"], "curve": res["curve"]["kappa"], "th": th[m],
            "curve_E": res["curve"]["E"], "kn": res["near"]["kappa"], "x": res["near"]["x"], "kn0": res["kn0"],
            "kn_max": res["kn_max"], "kf_max": res["kf_max"], "core": geo.d + geo.a, "t_end": res["end"]["t_end"],
            "leftover_ok": all(c["ok"] for c in res["end"]["check"]), "cpu_s": time.time() - t0}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", nargs="*", default=None)
    a = ap.parse_args()
    import numpy as np
    from multiprocessing import get_context
    todo = [(n, s, v, kd) for n, s, v in POINTS if not a.only or n in a.only for kd in ("base", "faces", "dt")]
    # the longest first: the halved time step, the reflecting masks (their closures ring between mask and plate)
    todo.sort(key=lambda t: (t[3] != "dt", not (("front" in t[0] or "back" in t[0]) and "black" not in t[0])))
    t0 = time.time()
    with get_context("fork").Pool(a.jobs) as pool:
        res = pool.map(family, todo, chunksize=1)
    by = {(r["name"], r["kind"]): r for r in res}
    print(f"# r03_w_floor.py (RB1 R03, step W3; Docker lfphys-viz, CPU, one FFT thread per process); wall "
          f"{time.time() - t0:.0f} s; the faces moved outwards by {SHIFT:g} λ each, the time step halved (E0 dt 0.1 -> "
          f"0.05)")
    print("# columns: the largest change of kappa_far over the screen's axis energies and the curve's energies, at "
          "theta = 0 (0) and over |theta| <= 30 deg (30), when the faces move (faces) and when the time step is halved "
          "(dt); thresholds: 10 x (4/3 dt + faces + fixed), fixed = 6e-7 (0) / 1.7e-6 (30) from S1 "
          "(r03_pe3_resolution.txt), at least 1.3e-5 / 5.7e-5; d kn: the screen's kappa (x = 0 / the largest over "
          "|x| <= d + a), faces / dt")
    print(f"{'point':15s} {'grid':>9s} {'t_end':>7s} {'max|kf|':>9s} {'faces 0':>9s} {'dt 0':>9s} {'faces 30':>9s} "
          f"{'dt 30':>9s} {'thr 0':>8s} {'thr 30':>8s} {'d kn0 f/dt':>19s} {'d kn max f/dt':>19s} {'left ok':>7s} "
          f"{'cpu s':>7s}")
    where = []
    for n, _s, _v in POINTS:
        if (n, "base") not in by:
            continue
        r0 = by[(n, "base")]
        core = np.abs(r0["x"]) <= r0["core"] + 1e-9
        j0 = int(np.argmin(np.abs(r0["th"])))
        d = {}
        for kd in ("faces", "dt"):
            r1 = by[(n, kd)]
            df, dc = np.abs(r1["kf"] - r0["kf"]), np.abs(r1["curve"] - r0["curve"])
            i, j = np.unravel_index(int(np.argmax(dc)), dc.shape)
            d[kd] = {"30": max(float(np.max(df)), float(np.max(dc))),
                     "0": max(float(np.max(df[:, j0])), float(np.max(dc[:, j0]))),
                     "kn0": abs(r1["kn0"] - r0["kn0"]), "knm": float(np.max(np.abs(r1["kn"] - r0["kn"])[core])),
                     "E": r0["curve_E"][i], "th": r0["th"][j], "k": r0["curve"][i, j], "t_end": r1["t_end"],
                     "faces": r1["faces"], "cpu": r1["cpu_s"], "ok": r1["leftover_ok"]}
        thr = {}
        for key, fixed, least in (("0", FIXED0, LEAST0), ("30", FIXED30, LEAST30)):
            v = max(least, 10 * (4.0 / 3.0 * d["dt"][key] + d["faces"][key] + fixed))
            e = math.floor(math.log10(v)) - 1  # rounded up to two significant digits
            thr[key] = math.ceil(v / 10 ** e - 1e-9) * 10 ** e
        ok = r0["leftover_ok"] and d["faces"]["ok"] and d["dt"]["ok"]
        cpu = r0["cpu_s"] + d["faces"]["cpu"] + d["dt"]["cpu"]
        print(f"{n:15s} {'x'.join(map(str, r0['grid'])):>9s} {r0['t_end']:7.3f} {float(np.max(r0['kf_max'])):9.2e} "
              f"{d['faces']['0']:9.2e} {d['dt']['0']:9.2e} {d['faces']['30']:9.2e} {d['dt']['30']:9.2e} "
              f"{thr['0']:8.2g} {thr['30']:8.2g} {d['faces']['kn0']:9.2e}/{d['dt']['kn0']:9.2e} "
              f"{d['faces']['knm']:9.2e}/{d['dt']['knm']:9.2e} {str(ok):>7s} {cpu:7.0f}")
        for kd in ("faces", "dt"):
            q = d[kd]
            where.append(f"  {n} ({kd}): the largest change at E = {q['E']:.2f} E0, theta = {q['th']:+.1f} deg "
                         f"(kappa there {q['k']:+.3e}); t_end {r0['t_end']:.3f} -> {q['t_end']:.3f}; the faces "
                         f"{r0['faces'][0]:.3f}, {r0['faces'][1]:.3f} -> {q['faces'][0]:.3f}, {q['faces'][1]:.3f}")
    print("\n" + "\n".join(where))


if __name__ == "__main__":
    main()
