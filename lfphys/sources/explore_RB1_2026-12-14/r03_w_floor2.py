# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 R03, processing of review R-W3 (W3-6, W3-1): the far field's resolution of every Explore screen of the world
``r03_sorkin_plate_2d`` measured at the points that bound it, and for every far-field quantity it shows at θ = 0.

``r03_w_floor.py`` (kept output ``r03_w_floor.txt``) measured one point per screen (per closure in «Closing a slit»);
review R-W3 (W3-6) found that one point does not bound a screen: the time step's change grows with the point's own
far-field κ and with its ringing, and the terms that script did not vary were S1's absolute numbers. This script
measures, per screen, its points of the largest far-field κ and of the longest ringing, and in «Closing a slit» every
closure on every wall; at each the eight closures run on the world's own bench (the screen's preset and control
values; no companion) as the screen runs them (base), with the window's faces normal to the beam moved outwards by λ/8
(faces), with half the time step, E₀dt = 0.05 (dt: the split operator is second order, so the error at E₀dt = 0.1 is
4/3 of the change), and where the far-field κ is large (above ~2×10⁻³) on the next finer grid of the world's choices,
λ/8 → λ/10, λ/10 → λ/12 (grid); the line's truncation by the base run's far field with the line's taper 6 λ instead of
4 λ (taper; no run). Measured for every quantity the screens show at θ = 0 as well as κ: ε(0)'s four groups
(÷ |A_ABC|², ``sorkin.decompose``) and the connected amplitudes |c_T| / |A_ABC| (the bars, the quality ratios'
numerators), each at the screen's axis energies.

The rule (the world's, R-W3's fix): a quantity's threshold = 10 × (4/3 dt + faces + max(grid, S1's grid) + max(taper,
S1's line) + S1's run length, x layers and start), S1's terms from P-E3's budget (``r03_pe3_resolution.txt`` (5): the
band 0.8–1.2 E₀ for a long packet, 0.65–1.35 E₀ for a short one), at least S1's own threshold in that band, rounded up
to two significant digits; θ = 0: the larger of κ_far(0)'s (axis and curve energies) and the groups' thresholds;
|θ| ≤ 30°: κ_far's. A screen's (a closure's) thresholds are the largest over its points: printed at the end as
``RES_FAR_SCREEN`` of the world's ``viz.py``. The connected amplitudes are shown under the θ = 0 threshold too: the
section «the connected amplitudes one by one» checks each against ten times its own measured change (the largest change
of any amplitude, «thr amp», is the large single-slit amplitudes' common change, which cancels in κ and in the quality
ratios: for information).

Heavy: ~19 CPU-h (one FFT thread per process; under the host's lock). Writes each run's numbers to ``--save`` (npz) and
the table to stdout (kept output ``r03_w_floor2.txt``); ``--load`` prints the table from saved runs without running.
Usage: python3 r03_w_floor2.py --save DIR [--jobs 11] [--only NAME ...]
       python3 r03_w_floor2.py --load DIR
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

#: (name, screen, the screen's control values, the variations besides the base run)
POINTS = [
    # «Closing a slit»: every closure on every wall (the thresholds go with the closure: the largest over the walls)
    ("closing_plug_r25", "closing", {"wallkind": "r25", "how": "plug"}, ("dt", "faces")),
    ("closing_plug_r5", "closing", {"wallkind": "r5", "how": "plug"}, ("dt", "faces")),
    ("closing_plug_black", "closing", {"wallkind": "black", "how": "plug"}, ("dt", "faces")),
    ("closing_other_r25", "closing", {"wallkind": "r25", "how": "other"}, ("dt", "faces")),
    ("closing_other_r5", "closing", {"wallkind": "r5", "how": "other"}, ("dt", "faces")),
    ("closing_other_black", "closing", {"wallkind": "black", "how": "other"}, ("dt", "faces", "grid")),
    ("closing_front_r25", "closing", {"wallkind": "r25", "how": "front"}, ("dt", "faces", "grid")),
    ("closing_front_r5", "closing", {"wallkind": "r5", "how": "front"}, ("dt", "faces", "grid")),
    ("closing_front_black", "closing", {"wallkind": "black", "how": "front"}, ("dt", "faces", "grid")),
    ("closing_back_r25", "closing", {"wallkind": "r25", "how": "back"}, ("dt", "faces", "grid")),
    ("closing_back_r5", "closing", {"wallkind": "r5", "how": "back"}, ("dt", "faces", "grid")),
    ("closing_back_black", "closing", {"wallkind": "black", "how": "back"}, ("dt", "faces", "grid")),
    # «Slit width»: the largest far-field κ (a = 0.5 λ; a = 1.5 λ the next) and the longest ringing (a = 2 λ)
    ("width_0.5", "width", {"size": "0.5"}, ("dt", "faces", "grid")),
    ("width_1.5", "width", {"size": "1.5"}, ("dt", "faces")),
    ("width_2", "width", {"size": "2"}, ("dt", "faces")),
    # «Wall»: the largest far-field κ (V₀ = 5 E₀) and the longest ringing (the 3.2 λ walls)
    ("wall_1.5_3.2", "wall", {"height": "1.5", "thick": "3.2"}, ("dt", "faces")),
    ("wall_2.5_3.2", "wall", {"height": "2.5", "thick": "3.2"}, ("dt", "faces")),
    ("wall_3.5_3.2", "wall", {"height": "3.5", "thick": "3.2"}, ("dt", "faces")),
    ("wall_5_3.2", "wall", {"height": "5", "thick": "3.2"}, ("dt", "faces")),
    # «Window in a light sheet»: the largest far-field κ (V_B = 0.6 E₀, 1 λ; V_B = 1 E₀, 1 λ the next) and the earlier
    # floor point (V_B = 1 E₀, 2 λ: the longest ringing of the screen)
    ("window_0.6_1", "window", {"vb": "0.6", "awin": "1"}, ("dt", "faces", "grid")),
    ("window_1_1", "window", {"vb": "1", "awin": "1"}, ("dt", "faces")),
    ("window_1_2", "window", {"vb": "1", "awin": "2"}, ("dt", "faces", "grid")),
]
SHIFT = 1 / 8                      # the faces moved outwards by this (λ)
FINER = {"8": "10", "10": "12"}    # the grid variation: the next finer of the world's grids
TAPER2 = 6.0                       # the line's taper for the truncation's estimate (the world's: 4 λ)
#: S1's terms this script does not vary (P-E3, r03_pe3_resolution.txt (5)), (θ = 0, |θ| ≤ 30°), by the curve's band:
#: the grid, the line's truncation, the rest (the run's length + the x layers + the packet's start), and S1's own
#: thresholds (the least a screen gets)
S1 = {"long": {"grid": (1.3e-7, 2.6e-7), "line": (3.9e-7, 1.2e-6), "rest": (7.7e-8, 2.1e-7),
               "least": (1.3e-5, 5.7e-5)},
      "short": {"grid": (3.4e-7, 4.7e-7), "line": (5.2e-7, 1.3e-6), "rest": (7.7e-8, 2.1e-7),
                "least": (1.7e-5, 6.1e-5)}}
GROUPS = ("triple", "triple_cross", "looped_pairs", "pair_pairs")


def params_of(screen: str, values: dict) -> dict:
    from lfviz import registry
    viz = registry.load("r03_sorkin_plate_2d")
    sc = [s for s in viz["screens"] if s["id"] == screen][0]
    vals = registry.expand_values(sc["controls"], values)
    params, errors = viz["schema"].resolve(sc["preset"], {**sc.get("fixed", {}), **vals})
    assert not errors, errors
    return params


def _theta0(far):
    import numpy as np
    m = np.abs(far["theta"]) <= 30.0 + 1e-9
    return m, int(np.argmin(np.abs(far["theta"])))


def _numbers(far, curve, axis_E):
    """The numbers compared: κ_far over |θ| ≤ 30° (axis energies) and the curve's κ over |θ| ≤ 30° (its energies);
    at θ = 0 and the axis energies: ε(0)'s groups ÷ |A_ABC|² and |c_T| / |A_ABC| (A_ABC at the central maximum)."""
    import numpy as np
    from lfphys.core.quantum import sorkin as SK
    m, j0 = _theta0(far)
    A0 = far["A0"]
    grp = far["decomposition"]["groups"]
    return {"kf": far["kappa"][:, m], "th": far["theta"][m], "curve": curve["kappa"], "curve_E": curve["E"],
            "groups": np.stack([grp[g][:, j0] / A0 ** 2 for g in GROUPS]),
            "amps": np.stack([np.abs(far["connected"][c][:, j0]) / A0 for c in SK.CLOSURES]),
            "camp": np.stack([far["connected"][c][:, j0] / A0 for c in SK.CLOSURES]),
            "central": np.asarray(far["norm_index"]) == j0, "E": np.asarray(axis_E, float)}


def family(args):
    name, screen, values, kind, save = args
    os.environ.setdefault("LFPHYS_NO_GPU", "1")
    import numpy as np
    from r03_sorkin_plate_2d import viz as W
    from r03_sorkin_plate_2d.engine import apparatus as AP
    t0 = time.time()
    p = params_of(screen, values)
    if kind == "grid":
        p = {**p, "grid": FINER[str(p["grid"])]}
    plate = W._plate(p)
    geo = W._geometry(p, plate)
    if kind == "faces":
        geo = AP.Geometry(plate, L=geo.L, sx=geo.sx, sz=geo.sz, x_free=geo.x_free, h=geo.h,
                          faces=(geo.face_lo - SHIFT, geo.face_hi + SHIFT))
    fam = AP.Family(geo, companion=False, image_E=None, dt_E0=AP.DT_E0 / 2 if kind == "dt" else AP.DT_E0)
    fam.run()
    res = fam.analyse()
    out = _numbers(res["far"], res["curve"], fam.axis_E)
    if kind == "base":  # the line's truncation: the same runs' far field with another taper
        runs = {c: fam.runs[c] for c in AP.CLOSURES}
        th30 = AP.THETA_DEG[np.abs(AP.THETA_DEG) <= AP.THETA_MAX + 1e-9]
        taper = AP.TAPER
        AP.TAPER = TAPER2
        try:
            t = _numbers(AP.far_field(fam.main, runs, fam.axis_E, th30),
                         AP.far_curve(fam.main, runs, res["curve"]["E"]), fam.axis_E)
        finally:
            AP.TAPER = taper
        out.update({"taper_" + k: v for k, v in t.items() if k in ("kf", "curve", "groups", "amps")})
    out.update({"kn0": res["kn0"], "kn_max": res["kn_max"], "x_norm": res["near"]["x_norm"],
                "kf_max": float(np.max(res["kf_max"])), "curve_max": float(np.max(np.abs(res["curve"]["kappa"]))),
                "t_end": res["end"]["t_end"], "ok": all(c["ok"] for c in res["end"]["check"]),
                "grid": list(fam.main.g.shape), "h": fam.main.h, "band": "long" if geo.sz >= 1.5 else "short",
                "cpu_s": time.time() - t0})
    np.savez(os.path.join(save, f"{name}.{kind}.npz"), **{k: np.asarray(v) for k, v in out.items()})
    return name, kind


def _round_up(v: float) -> float:
    e = math.floor(math.log10(v)) - 1
    return math.ceil(v / 10 ** e - 1e-9) * 10 ** e


def table(load: str):
    import numpy as np
    runs = {}
    for f in sorted(os.listdir(load)):
        if f.endswith(".npz"):
            name, kind = f[:-4].rsplit(".", 1)
            with np.load(os.path.join(load, f)) as z:
                runs[(name, kind)] = {k: z[k] for k in z.files}
    print("# columns: the largest change, over the axis energies (and for kappa_far also the curve's energies), of "
          "kappa_far at theta = 0 (k0) and over |theta| <= 30 deg (k30), of eps(0)'s four groups / |A_ABC|^2 (grp) and "
          "of |c_T| / |A_ABC| (amp, the eight connected amplitudes) at theta = 0, for each variation: dt (E0 dt 0.1 -> "
          "0.05), faces (+lambda/8), grid (the next finer grid; '-' not run: S1's term), taper (6 lambda against 4: "
          "the line's truncation; S1's term where larger)")
    print("# thresholds (thr): 10 x (4/3 dt + faces + max(grid, S1) + max(taper, S1 line) + S1 rest), at least S1's, "
          "rounded up to two digits; thr0 = the larger of k0's and grp's; thr30 = k30's; thr amp: the same rule on the "
          "largest change of any |c_T| / |A_ABC| (for information: the large single-slit amplitudes' common change, "
          "which "
          "cancels in kappa and in the ratios; each amplitude against its own change is the section below)")
    hdr = (f"{'point':20s} {'grid':>9s} {'t_end':>6s} {'max|kf|':>8s} {'centre':>6s} | "
           + " ".join(f"{q + ' ' + v:>10s}" for v in ("dt", "faces", "grid", "taper") for q in ("k0", "k30"))
           + " | " + " ".join(f"{q + ' ' + v:>9s}" for v in ("dt", "grid") for q in ("grp", "amp"))
           + f" | {'thr k0':>7s} {'thr grp':>7s} {'thr amp':>7s} {'thr0':>7s} {'thr30':>7s} {'ok':>3s} {'cpu s':>6s}")
    print(hdr)
    screens = {}
    for name, screen, values, kinds in POINTS:
        if (name, "base") not in runs:
            continue
        b = runs[(name, "base")]
        band = str(b["band"])
        s1 = S1[band]
        j0 = int(np.argmin(np.abs(b["th"])))
        d = {}

        def delta(o, pre=""):
            return {"k0": max(float(np.max(np.abs(o[pre + "kf"][:, j0] - b["kf"][:, j0]))),
                              float(np.max(np.abs(o[pre + "curve"][:, j0] - b["curve"][:, j0])))),
                    "k30": max(float(np.max(np.abs(o[pre + "kf"] - b["kf"]))),
                               float(np.max(np.abs(o[pre + "curve"] - b["curve"])))),
                    "grp": float(np.max(np.abs(o[pre + "groups"] - b["groups"]))),
                    "amp": float(np.max(np.abs(o[pre + "amps"] - b["amps"])))}
        for kd in ("dt", "faces", "grid"):
            if (name, kd) in runs:
                d[kd] = delta(runs[(name, kd)])
        d["taper"] = delta(b, "taper_")
        ok = all(bool(runs[(name, kd)]["ok"]) for kd in ("base",) + tuple(kinds) if (name, kd) in runs)
        centre = all(bool(np.all(runs[(name, kd)]["central"])) for kd in ("base",) + tuple(kinds)
                     if (name, kd) in runs)
        cpu = sum(float(runs[(name, kd)]["cpu_s"]) for kd in ("base",) + tuple(kinds) if (name, kd) in runs)
        thr = {}
        for q, ax in (("k0", 0), ("grp", 0), ("amp", 0), ("k30", 1)):
            g = d["grid"][q] if "grid" in d else 0.0
            v = 10 * (4.0 / 3.0 * d.get("dt", {}).get(q, float("nan")) + d.get("faces", {}).get(q, float("nan"))
                      + max(g, s1["grid"][ax]) + max(d["taper"][q], s1["line"][ax]) + s1["rest"][ax])
            thr[q] = _round_up(max(v, s1["least"][ax])) if math.isfinite(v) else float("nan")
        thr0 = max(thr["k0"], thr["grp"])
        cell = lambda kd, q: f"{d[kd][q]:10.2e}" if kd in d else f"{'-':>10s}"  # noqa: E731
        cell9 = lambda kd, q: f"{d[kd][q]:9.2e}" if kd in d else f"{'-':>9s}"  # noqa: E731
        print(f"{name:20s} {'x'.join(str(int(v)) for v in b['grid']):>9s} {float(b['t_end']):6.2f} "
              f"{float(b['curve_max']):8.2e} {str(centre):>6s} | "
              + " ".join(cell(v, q) for v in ("dt", "faces", "grid", "taper") for q in ("k0", "k30"))
              + " | " + " ".join(cell9(v, q) for v in ("dt", "grid") for q in ("grp", "amp"))
              + f" | {thr['k0']:7.2g} {thr['grp']:7.2g} {thr['amp']:7.2g} {thr0:7.2g} {thr['k30']:7.2g} "
                f"{'yes' if ok else 'NO':>3s} {cpu:6.0f}")
        key = (screen, values["how"]) if screen == "closing" else (screen, None)
        s = screens.setdefault(key, {"thr0": 0.0, "thr30": 0.0, "from0": "", "from30": ""})
        if thr0 > s["thr0"]:
            s["thr0"], s["from0"] = thr0, name
        if thr["k30"] > s["thr30"]:
            s["thr30"], s["from30"] = thr["k30"], name
    print("\n# the screens' thresholds (the largest over their points): RES_FAR_SCREEN of viz.py")
    for (screen, how), s in screens.items():
        print(f"  {screen:8s} {how or '':6s} theta = 0: {s['thr0']:.2g} ({s['from0']})   |theta| <= 30: "
              f"{s['thr30']:.2g} ({s['from30']})")
    print("\n# the connected amplitudes one by one: at every measured point and axis energy, |c_T| / |A_ABC| against "
          "ten "
          "times its own measured change (4/3 dt + faces + grid + taper, of that amplitude); the smallest ratio over "
          "the values at or above the point's thr0 (a value shown), and the largest of 10 x its change among the "
          "values below thr0 (hidden)")
    from lfphys.core.quantum import sorkin as SK
    worst_shown, worst_hidden = (float("inf"), ""), (0.0, "")
    for name, screen, values, kinds in POINTS:
        if (name, "base") not in runs:
            continue
        b = runs[(name, "base")]
        err = 4.0 / 3.0 * np.abs(runs[(name, "dt")]["amps"] - b["amps"]) if (name, "dt") in runs else 0.0
        for kd in ("faces", "grid"):
            if (name, kd) in runs:
                err = err + np.abs(runs[(name, kd)]["amps"] - b["amps"])
        err = 10 * (err + np.abs(b["taper_amps"] - b["amps"]))
        thr0 = None
        for (scr, how), sv in screens.items():
            if scr == screen and (how is None or how == values.get("how")):
                thr0 = sv["thr0"]
        line = []
        for t_, c in enumerate(SK.CLOSURES):
            v, e = b["amps"][t_], err[t_]
            shown = v >= thr0
            if np.any(shown):
                r = float(np.min(v[shown] / np.maximum(e[shown], 1e-300)))
                if r < worst_shown[0]:
                    worst_shown = (r, f"{name} c_{c}")
                line.append(f"c_{c} {r:7.1f}")
            else:
                line.append(f"c_{c}    -   ")
            if np.any(~shown) and float(np.max(e[~shown])) > worst_hidden[0]:
                worst_hidden = (float(np.max(e[~shown])), f"{name} c_{c}")
        print(f"  {name:20s} thr0 {thr0:.2g}: " + "  ".join(line))
    print(f"  the smallest ratio of a shown amplitude to 10 x its change: {worst_shown[0]:.1f} ({worst_shown[1]}); the "
          f"largest 10 x change of a hidden one: {worst_hidden[0]:.2g} ({worst_hidden[1]})")
    print("\n# the groups' and the amplitudes' changes against kappa_far(0)'s (dt), point by point")
    rg = [(n, runs[(n, "dt")], runs[(n, "base")]) for n, *_ in POINTS if (n, "dt") in runs and (n, "base") in runs]
    for n, o, b in rg:
        j0 = int(np.argmin(np.abs(b["th"])))
        dk = float(np.max(np.abs(o["kf"][:, j0] - b["kf"][:, j0])))
        dg = float(np.max(np.abs(o["groups"] - b["groups"])))
        da = float(np.max(np.abs(o["amps"] - b["amps"])))
        print(f"  {n:20s} d kappa0 {dk:9.2e}  d groups {dg:9.2e} ({dg / dk:6.2f} x)  d amps {da:9.2e} "
              f"({da / dk:6.2f} x)"
              f"  near: kn0 {float(b['kn0']):+.4e} (x_norm {float(b['x_norm']):+.3f}), d kn0 (dt) "
              f"{abs(float(o['kn0']) - float(b['kn0'])):.2e}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=11)
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--save", default=None, help="the folder for each run's numbers (npz); runs that are there are "
                                                  "not run again")
    ap.add_argument("--load", default=None, help="print the table from this folder's runs (no run)")
    a = ap.parse_args()
    if a.load:
        table(a.load)
        return
    if not a.save:
        ap.error("--save or --load")
    os.makedirs(a.save, exist_ok=True)
    from multiprocessing import get_context
    todo = [(n, s, v, kd, a.save) for n, s, v, kinds in POINTS if not a.only or n in a.only
            for kd in ("base",) + tuple(kinds) if not os.path.exists(os.path.join(a.save, f"{n}.{kd}.npz"))]
    # the longest first: the halved time step and the finer grid of the ringing set-ups
    weight = {"dt": 2.0, "grid": 1.6, "faces": 1.0, "base": 1.0}
    ring = {"closing_back_r25": 2.9, "closing_front_r25": 2.6, "width_2": 3.5, "wall_2.5_3.2": 2.5,
            "wall_1.5_3.2": 2.4, "closing_front_r5": 1.9, "wall_3.5_3.2": 1.8, "closing_back_r5": 1.7, "width_1.5": 1.5}
    todo.sort(key=lambda t: -weight[t[3]] * ring.get(t[0], 1.0))
    t0 = time.time()
    with get_context("fork").Pool(a.jobs) as pool:
        for name, kind in pool.imap_unordered(family, todo, chunksize=1):
            print(f"# {time.time() - t0:7.0f} s  {name} {kind} done", flush=True)
    print(f"# r03_w_floor2.py (RB1 R03, processing of R-W3; Docker lfphys-viz, CPU, one FFT thread per process); "
          f"{len(todo)} runs, wall {time.time() - t0:.0f} s, {a.jobs} processes")
    table(a.save)


if __name__ == "__main__":
    main()
