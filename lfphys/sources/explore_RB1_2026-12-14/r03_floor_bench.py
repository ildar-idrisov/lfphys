# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 R03, step F3: the bench of the far-field floor investigation. Geometry S1 of the design (§3.2: Bach et al.'s
ratios d = 4.4a, w = 1.6a at a = lambda, a reflecting wall 2.5 E0 with 0.5-lambda edges, plugs of the wall's material,
screen L = 8 lambda, packet sigma_z = 2 lambda, sigma_x = 5 lambda), built exactly as D-R03's prototype
``kappa_tdse.py`` builds it (checked array for array at the start of every run), with knobs that change one thing at
a time:

  zwin       explicit window ends (zlo, zhi) along z on a grid whose samples sit at multiples of h (the prototype
             rounds its ends with ceil and a fast FFT length, so they move with h), the high absorbing layer then of
             fixed width ``abs_wh`` at the top
  faces      the z absorbing layers' inner faces (lo, hi) independent of the window's ends (ramps of abs_wz (default
             abs_w) and abs_wh, height abs_Wz (default abs_W) E0, W0 beyond them); the x layers keep abs_w, abs_W
  src_shift  the packet's start moved along z (with the prototype's window rule the low end moves with it)
  back_time  the packet started earlier by its exact free evolution (``Grid.free_gaussian``): its waist stays at the
             start position of src_shift, the wave starts v t further back
  X, abs_w, abs_W, h, dtE, tol, t_factor, sx   as the prototype (t_factor: the common end's factor, 1.1)

Each run is the eight closures A, B, C, AB, BC, AC, ABC, 0 to one common end time (RB1 C4: pass 1 to norm < tol,
t_end = 1.1 x the slowest, pass 2 resumed from each closure's checkpoint), each a
``lfphys.core.quantum.line_spectrum.LineRun`` recording (i) the time-integrated flux through the screen z = L
(finite difference of order 16, as the prototype) and (ii) the line spectrum F_E and its normal derivative on lines
z_f = w/2 + g for every g in ``zf_gaps``, at every energy of ``energies`` (units of E0). Saves <out>.npz and
<out>.json (in the working directory's ``runs/``; run data, not kept in the repository) and prints a summary.

Usage: python r03_floor_bench.py --name h8 [--h 0.125] [--zwin -25 17] [--energies 0.8 1.2 81] ... (see --help)
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.normpath(os.path.join(_HERE, "..", "..", ".."))
for _p in ("lfphys", "visualizations", os.path.join("visualizations", "server")):
    _p = os.path.join(_REPO, _p)
    if _p not in sys.path:
        sys.path.append(_p)
sys.path.insert(0, _HERE)

CONFIGS = ["ABC", "AB", "BC", "AC", "A", "B", "C", "0"]
SIGN = {"ABC": 1, "AB": -1, "BC": -1, "AC": -1, "A": 1, "B": 1, "C": 1, "0": -1}
K0 = 2 * math.pi
E0 = 0.5 * K0 * K0


def params(**kw):
    """The prototype's defaults with set S1's base (``kappa_convergence.SETS['S1']``) at h = 1/8, plus this bench's
    knobs (None: the prototype's rule)."""
    import kappa_convergence as KC
    import kappa_tdse as K
    p = K.defaults()
    p.update(KC.SETS["S1"]["base"])
    p.update(h=1 / 8, zwin=None, abs_wh=None, src_shift=0.0, t_factor=1.1, zf_gaps=[1.5, 4.0],
             energies=[1.0], taper=4.0, faces=None, abs_wz=None, abs_Wz=None, abs_pz=2, abs_px=2, back_time=0.0)
    for k, v in kw.items():
        if k not in p:
            raise KeyError(k)
        p[k] = v
    return p


def build(p):
    """(grid, z_src). Without ``zwin`` the prototype's rule (``kappa_tdse.build``) with the packet moved by
    ``src_shift``; with ``zwin`` = (zlo, zhi) the z samples are zlo + i h, i < (zhi - zlo)/h, the x axis as the
    prototype's."""
    from lfphys.core.quantum import schrodinger_nd as S
    import kappa_tdse as K
    h = float(p["h"])
    z_src = -(4.5 * p["sz"] + 0.5 * p["w"] + p["gap_src"]) + p["src_shift"]
    if p["zwin"] is None:
        X = p["X"]
        nx = K.smooth_size(int(math.ceil(2 * X / h)) | 1, odd=True)
        zlo = z_src - 4.0 * p["sz"] - p["abs_w"]
        zhi = p["L"] + p["screen_gap"] + p["abs_w"]
        nb = int(math.ceil((p["L"] - zlo) / h))
        na = int(math.ceil((zhi - p["L"]) / h))
        nz = K.smooth_size(nb + na + 1)
        zc = p["L"] - (nb - nz // 2) * h
        return S.Grid((nx, nz), h, m=1.0, hbar=1.0, center=(0.0, zc)), z_src
    zlo, zhi = (float(v) for v in p["zwin"])
    nz = int(round((zhi - zlo) / h))
    if abs(nz * h - (zhi - zlo)) > 1e-9 or abs(round(zlo / h) * h - zlo) > 1e-9:
        raise ValueError("zwin: the ends must be multiples of h")
    X = p["X"]
    nx = K.smooth_size(int(math.ceil(2 * X / h)) | 1, odd=True)
    zc = zlo + (nz // 2) * h
    return S.Grid((nx, nz), h, m=1.0, hbar=1.0, center=(0.0, zc)), z_src


def potentials(p, g, config):
    """The prototype's plate and plugs (``kappa_tdse.potentials``); absorbers: x faces and the low z face of width
    abs_w, the high z face from L + screen_gap to the top (the prototype) or of width ``abs_wh`` at the top."""
    from lfphys.core.quantum import schrodinger_nd as S
    import kappa_tdse as K
    if p["zwin"] is None and p["abs_wh"] is None and p["faces"] is None and int(p["abs_px"]) == 2:
        return K.potentials(p, g, config)
    q = dict(p, abs_W=0.0)
    V, W = K.potentials(q, g, config)  # the plate, with zero absorbers
    top = g.axes[1][-1]
    wh = p["abs_wh"] if p["abs_wh"] is not None else top - (p["L"] + p["screen_gap"])
    if p["faces"] is None:
        W = W + S.absorbing_layer(g, 1, "high", wh, p["abs_W"] * E0)
        W = W + S.absorbing_layer(g, 1, "low", p["abs_w"], p["abs_W"] * E0)
    else:  # layers with their inner faces at given z, independent of the window's ends (W0 beyond the ramp)
        lo, hi = (float(v) for v in p["faces"])
        z = g.axes[1]
        wl = p["abs_w"] if p["abs_wz"] is None else p["abs_wz"]
        Wz = p["abs_W"] if p["abs_Wz"] is None else p["abs_Wz"]
        pz = int(p["abs_pz"])
        wz = Wz * E0 * (np.clip((lo - z) / wl, 0, 1) ** pz + np.clip((z - hi) / wh, 0, 1) ** pz)
        W = W + wz[None, :]
    for side in ("low", "high"):
        W = W + S.absorbing_layer(g, 0, side, p["abs_w"], p["abs_W"] * E0, int(p["abs_px"]))
    return np.ascontiguousarray(V), np.ascontiguousarray(W)


def member(p, config):
    """One closure's ``LineRun``: the packet, the split operator (fp64, CPU), the screen plane and the lines."""
    from lfphys.core.quantum import line_spectrum as LS
    from lfphys.core.quantum import schrodinger_nd as S
    g, z_src = build(p)
    V, W = potentials(p, g, config)
    H = S.Hamiltonian(g, V=V, W=W)
    op = S.SplitOperator(H, p["dtE"] / E0, force_cpu=True, why="RB1 F3 floor bench")
    if p["back_time"] > 0:  # the same packet (waist at z_src) taken back in time by its exact free evolution
        psi = g.free_gaussian(-p["back_time"], (0.0, z_src), (0.0, K0), (p["sx"], p["sz"]))
    else:
        psi = g.gaussian((0.0, z_src), (0.0, K0), (p["sx"], p["sz"]))
    x, z = g.axes
    iL = int(np.argmin(np.abs(z - p["L"])))
    X_in = p["X"] - p["abs_w"]
    recs = []
    for gap in p["zf_gaps"]:
        i_f = int(np.argmin(np.abs(z - (0.5 * p["w"] + gap))))
        rec = LS.LineRecorder(g, 1, i_f, np.asarray(p["energies"], float) * E0, span=(-X_in - 1e-9, X_in + 1e-9),
                              order=16)
        rec.check_free(H)
        recs.append(rec)
    return LS.LineRun(op, psi, lines=recs, planes=[(1, iL)], order=16, name=config), recs, g


def _pass1(args):
    p, config = args
    os.environ.setdefault("LFPHYS_NO_GPU", "1")
    t0 = time.time()
    run, recs, g = member(p, config)
    nmax = int(math.ceil(p["t_max"] / run.dt))
    while run.op.n < nmax:
        run.advance(min(200, nmax - run.op.n))
        if run.norm() < p["tol"]:
            break
    return {"config": config, "t_tol": run.t, "reached": run.norm() < p["tol"], "state": run.checkpoint(),
            "seconds": time.time() - t0}


def _pass2(args):
    p, config, st, t_end = args
    t0 = time.time()
    run, recs, g = member(p, config)
    run.restore(st["state"])
    n = int(math.ceil(t_end / run.dt - 1e-9))
    while run.op.n < n:
        run.advance(min(200, n - run.op.n))
    return {"config": config, "J": run.flux[0], "F": [r.F for r in recs], "dF": [r.dF for r in recs],
            "zf": [r.z for r in recs], "x": recs[0].x, "xg": g.axes[0], "t": run.t, "steps": run.op.n,
            "norm_left": run.norm(), "t_tol": st["t_tol"], "reached": st["reached"],
            "seconds": st["seconds"] + time.time() - t0, "shape": list(g.shape),
            "z0": float(g.axes[1][0]), "z1": float(g.axes[1][-1])}


def check_against_prototype(p):
    """Every closure's V and W equal kappa_tdse's (only meaningful without zwin/abs_wh)."""
    import kappa_tdse as K
    g, _ = build(p)
    g2, _ = K.build(p) if p["src_shift"] == 0 else (None, None)
    if g2 is None or p["zwin"] is not None or p["abs_wh"] is not None:
        return None
    same = g.shape == g2.shape and all(np.array_equal(a, b) for a, b in zip(g.axes, g2.axes))
    for c in CONFIGS:
        V, W = potentials(p, g, c)
        V2, W2 = K.potentials(p, g2, c)
        same = same and np.array_equal(V, V2) and np.array_equal(W, W2)
    return bool(same)


def run_family(p, jobs=6):
    from multiprocessing import get_context
    with get_context("fork").Pool(jobs) as pool:
        first = pool.map(_pass1, [(p, c) for c in CONFIGS])
        t_end = p["t_factor"] * max(r["t_tol"] for r in first)  # the family starts at t = 0
        res = pool.map(_pass2, [(p, r["config"], r, t_end) for r in first])
    return t_end, {r["config"]: r for r in res}


def save(name, p, t_end, res, outdir="runs"):
    os.makedirs(outdir, exist_ok=True)
    arr = {"x": res["ABC"]["x"], "xg": res["ABC"]["xg"], "energies": np.asarray(p["energies"], float),
           "zf": np.asarray(res["ABC"]["zf"])}
    for c in CONFIGS:
        r = res[c]
        arr[f"J_{c}"] = r["J"]
        for j in range(len(r["F"])):
            arr[f"F{j}_{c}"] = r["F"][j]
            arr[f"dF{j}_{c}"] = r["dF"][j]
    np.savez_compressed(os.path.join(outdir, name + ".npz"), **arr)
    meta = {"name": name, "params": p, "t_end": t_end, "shape": res["ABC"]["shape"], "z0": res["ABC"]["z0"],
            "z1": res["ABC"]["z1"],
            "runs": {c: {k: res[c][k] for k in ("t", "steps", "norm_left", "t_tol", "reached", "seconds")}
                     for c in CONFIGS}}
    with open(os.path.join(outdir, name + ".json"), "w") as f:
        json.dump(meta, f, indent=1)
    return meta


def load(name, outdir="runs"):
    z = np.load(os.path.join(outdir, name + ".npz"))
    meta = json.load(open(os.path.join(outdir, name + ".json")))
    return z, meta


def kappa_far(z, meta, line=0, E_index=None, thetas=(0.0,), taper=None, use_outgoing=False, span=None):
    """kappa_far(theta) per energy from a saved run: A_S(theta) by ``line_spectrum.far_field`` with a raised-cosine
    taper anchored at the line's span ends (+-X_in, as the prototype; ``span`` narrows it), eps / P_ABC(0)."""
    from lfphys.core.quantum import line_spectrum as LS
    p = meta["params"]
    x = z["x"]
    X_in = p["X"] - p["abs_w"] if span is None else span
    tp = p["taper"] if taper is None else taper
    w = LS.raised_cosine(x, -X_in, X_in, tp)
    th = np.radians(np.atleast_1d(np.asarray(thetas, float)))
    Es = z["energies"]
    idx = range(len(Es)) if E_index is None else np.atleast_1d(E_index)
    out = []
    for i in idx:
        k = K0 * math.sqrt(Es[i])
        A = {c: LS.far_field(z[f"F{line}_{c}"][i], x, k, np.concatenate([[0.0], th]), w,
                             z[f"dF{line}_{c}"][i] if use_outgoing else None) for c in CONFIGS}
        P = {c: np.abs(A[c]) ** 2 for c in CONFIGS}
        eps = sum(SIGN[c] * P[c] for c in CONFIGS)
        out.append(eps[1:] / P["ABC"][0])
    return np.array(out)


def kappa_near(z, meta, xs=None):
    x = z["xg"]
    i0 = int(np.argmin(np.abs(x)))
    eps = sum(SIGN[c] * z[f"J_{c}"] for c in CONFIGS)
    kap = eps / z["J_ABC"][i0]
    if xs is None:
        return kap
    return np.array([kap[int(np.argmin(np.abs(x - q)))] for q in xs])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", required=True, help="the run's name (runs/<name>.npz, .json)")
    ap.add_argument("--h", type=float, default=1 / 8)
    ap.add_argument("--zwin", type=float, nargs=2, default=None, help="explicit window ends zlo zhi (multiples of h)")
    ap.add_argument("--abs-wh", type=float, default=None, help="width of the high z absorbing layer (with --zwin)")
    ap.add_argument("--faces", type=float, nargs=2, default=None,
                    help="inner faces (z) of the low and high absorbing layers, independent of the window's ends")
    ap.add_argument("--abs-wz", type=float, default=None, help="with --faces: the low z layer's width")
    ap.add_argument("--abs-Wz", type=float, default=None, help="with --faces: the z layers' height (units of E0)")
    ap.add_argument("--abs-pz", type=int, default=2, help="with --faces: the z layers' power (W0 (s/w)^p)")
    ap.add_argument("--abs-px", type=int, default=2, help="the x layers' power")
    ap.add_argument("--src-shift", type=float, default=0.0)
    ap.add_argument("--back-time", type=float, default=0.0, help="start the packet this time earlier (free evolution)")
    ap.add_argument("--X", type=float, default=24.0)
    ap.add_argument("--abs-w", type=float, default=6.0)
    ap.add_argument("--abs-W", type=float, default=2.0)
    ap.add_argument("--dtE", type=float, default=0.1)
    ap.add_argument("--tol", type=float, default=1e-7)
    ap.add_argument("--t-factor", type=float, default=1.1)
    ap.add_argument("--sx", type=float, default=5.0)
    ap.add_argument("--zf-gaps", type=float, nargs="+", default=[1.5, 4.0])
    ap.add_argument("--energies", type=float, nargs=3, default=[0.8, 1.2, 81],
                    help="first, last, count of the energy grid (units of E0)")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--outdir", default="runs")
    a = ap.parse_args()
    Es = list(np.linspace(a.energies[0], a.energies[1], int(a.energies[2])))
    p = params(h=a.h, zwin=a.zwin, abs_wh=a.abs_wh, faces=a.faces, abs_wz=a.abs_wz, abs_Wz=a.abs_Wz, abs_pz=a.abs_pz,
               abs_px=a.abs_px, back_time=a.back_time,
               src_shift=a.src_shift, X=a.X, abs_w=a.abs_w, abs_W=a.abs_W, dtE=a.dtE, tol=a.tol, t_factor=a.t_factor,
               sx=a.sx, zf_gaps=a.zf_gaps, energies=Es)
    same = check_against_prototype(p)
    t0 = time.time()
    t_end, res = run_family(p, a.jobs)
    meta = save(a.name, p, t_end, res, a.outdir)
    z, meta = load(a.name, a.outdir)
    i1 = int(np.argmin(np.abs(np.asarray(Es) - 1.0)))
    kf = kappa_far(z, meta, 0, i1, thetas=np.arange(-30, 31, 1.0))[0]
    kn = kappa_near(z, meta, np.arange(-6.0, 6.5, 1.0))
    print(json.dumps({"name": a.name, "same_as_prototype": same, "grid": meta["shape"], "z_ends": [meta["z0"],
                      meta["z1"]], "t_end": t_end, "wall_s": round(time.time() - t0, 1),
                      "s_per_run": round(sum(r["seconds"] for r in meta["runs"].values()) / 8, 1),
                      "norm_left_max": max(r["norm_left"] for r in meta["runs"].values()),
                      "kappa_near_0": float(kn[6]), "kappa_near_maxabs": float(np.max(np.abs(kn))),
                      "E_far": Es[i1], "kappa_far_0": float(kf[30]), "kappa_far_maxabs30": float(np.max(np.abs(kf)))}))


if __name__ == "__main__":
    main()
