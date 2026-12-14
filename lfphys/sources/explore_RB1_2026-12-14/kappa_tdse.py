# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 design, step D-R03: Sorkin's kappa of a three-slit plate from the exact 2-D time-dependent Schroedinger
equation, solved by the engine's split operator (lfphys.core.quantum.schrodinger_nd), eight runs per kappa (all
closures A, B, C, AB, BC, AC, ABC and the closed plate).

Units: lengths in the de Broglie wavelength lambda of the packet's mean momentum, hbar = m = 1 (as r12):
k0 = 2 pi, E0 = 2 pi^2. The plate: thickness w about z = 0, three slits of width a at x = -d, 0, +d (A, B, C), edges
the engine's error-function steps (``scene.smooth_interval``) of a stated 10-90 % width. The wall is a complex
potential V0 E0 - i Ww E0 (a reflecting wall: Ww = 0; an absorbing one: V0 = 0, Ww > 0).

How a slit is closed (``--closure``):
  plug     the slit filled with the wall's own material (= a separate mask without that slit: Cotter et al. 2017)
  plugvw   the slit filled with a plug of its own V and W (--plug-V, --plug-W; e.g. an absorbing plug in a
           reflecting wall)
  front    a separate blocking strip (the wall's material, thickness --mask-t, overlap --mask-over on each side) at a
           gap --mask-gap before the plate's entrance face (Sinha et al. 2010)
  back     the same strip at the gap behind the exit face (Bach et al. 2013)
A tunnelling window instead of slit B (``--open-V-B`` > 0): B "open" is the wall lowered to that height over B's
width (``--aB``), "closed" is the wall itself; a light sheet (``--profile gauss``: V0 exp(-2 z^2/w^2)) for the
ultracold-atom case. ``--null 1``: the round-off floor of the eight-run combination (the closures applied to the
initial wave, three packets, one potential: eps = 0 exactly for the linear equation).

Measurables (both linear-quadratic in the wave, the same procedure in every run):
  near   P(x) = int j_z(x, L, t) dt through the screen's face z = L (16th-order centred difference, trapezoid in t)
  far    for each energy E in --energies (units of E0): F_E(x) = int psi(x, z_f, t) e^{iEt} dt on a line z_f behind the
         plate (the stationary response at E times the packet's amplitude at E, the same in every run); its angular
         spectrum gives the far field P_E(theta) ~ cos^2(theta) |F^_E(k sin theta)|^2 (exact for a line that catches
         all of the outgoing wave: the window's width is a convergence parameter).
kappa = eps / P_ABC(centre), eps = P_ABC - P_AB - P_BC - P_AC + P_A + P_B + P_C - P_0 (Sawant et al. 2014's
normalisation: the triple pattern's central value).

Output: a JSON summary and an .npz with every run's patterns (for the convergence comparisons).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import time

import numpy as np

import os as _os  # noqa: E402
import sys as _sys  # noqa: E402
_REPO = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..")  # lfphys/sources/<this>/
for _p in ("lfphys", "visualizations", _os.path.join("visualizations", "server")):  # the engine, read-only
    _p = _os.path.normpath(_os.path.join(_REPO, _p))
    if _p not in _sys.path:
        _sys.path.append(_p)

CONFIGS = ["ABC", "AB", "BC", "AC", "A", "B", "C", "0"]
SIGN = {"ABC": 1, "AB": -1, "BC": -1, "AC": -1, "A": 1, "B": 1, "C": 1, "0": -1}
K0 = 2 * math.pi
E0 = 0.5 * K0 * K0


def smooth_size(n, odd=False):
    """The smallest m >= n whose prime factors are 2, 3, 5, 7 (odd: no factor 2): fast FFT lengths."""
    m = int(n)
    while True:
        r = m
        for q in (2, 3, 5, 7):
            while r % q == 0:
                r //= q
        if r == 1 and (not odd or m % 2 == 1):
            return m
        m += 1


def build(p, h=None):
    from lfphys.core.quantum import schrodinger_nd as S
    h = float(h or p["h"])
    X = p["X"]
    nx = smooth_size(int(math.ceil(2 * X / h)) | 1, odd=True)
    z_src = -(4.5 * p["sz"] + 0.5 * p["w"] + p["gap_src"])
    zlo = z_src - 4.0 * p["sz"] - p["abs_w"]
    zhi = p["L"] + p["screen_gap"] + p["abs_w"]
    nb = int(math.ceil((p["L"] - zlo) / h))
    na = int(math.ceil((zhi - p["L"]) / h))
    nz = smooth_size(nb + na + 1)
    na = nz - nb - 1
    zc = p["L"] - (nb - nz // 2) * h
    g = S.Grid((nx, nz), h, m=1.0, hbar=1.0, center=(0.0, zc))
    return g, z_src


def potentials(p, g, config):
    from lfphys.core.quantum import schrodinger_nd as S
    from lfphys.core.quantum.scene import smooth_interval
    x, z = g.axes
    e = p["edge"]
    centres = {"A": -p["d"], "B": 0.0, "C": p["d"]}
    if p.get("profile", "slab") == "gauss":     # a light sheet: intensity exp(-2 z^2 / w0^2), w0 = w (1/e^2 radius)
        slab = np.exp(-2.0 * z**2 / p["w"] ** 2)[None, :]
    else:
        slab = smooth_interval(z, -0.5 * p["w"], 0.5 * p["w"], e)[None, :]
    widths = {"A": p["a"], "B": p.get("aB") or p["a"], "C": p["a"]}
    holes_all = {s: smooth_interval(x, c - 0.5 * widths[s], c + 0.5 * widths[s], e)[:, None]
                 for s, c in centres.items()}
    open_ = set(config) - {"0"}
    solid = slab * (1.0 - sum(holes_all.values()))      # the plate with all three slits open
    V = p["V0"] * E0 * solid
    W = p["Ww"] * E0 * solid
    if "B" in open_ and (p.get("open_V_B", 0.0) or p.get("open_W_B", 0.0)):
        # B "open" is a window of lowered height in the wall (the tunnelling path), not a hole
        V = V + p.get("open_V_B", 0.0) * E0 * holes_all["B"] * slab
        W = W + p.get("open_W_B", 0.0) * E0 * holes_all["B"] * slab
    for s in "ABC":
        if s in open_:
            continue
        hole = holes_all[s] * slab
        if p["closure"] == "plug":
            V = V + p["V0"] * E0 * hole
            W = W + p["Ww"] * E0 * hole
        elif p["closure"] == "plugvw":
            V = V + p["plug_V"] * E0 * hole
            W = W + p["plug_W"] * E0 * hole
        elif p["closure"] in ("front", "back"):
            c = centres[s]
            half = 0.5 * p["a"] + p["mask_over"]
            if p["closure"] == "front":
                z1 = -0.5 * p["w"] - p["mask_gap"]
                z0 = z1 - p["mask_t"]
            else:
                z0 = 0.5 * p["w"] + p["mask_gap"]
                z1 = z0 + p["mask_t"]
            strip = smooth_interval(x, c - half, c + half, e)[:, None] * smooth_interval(z, z0, z1, e)[None, :]
            V = V + p["V0"] * E0 * strip
            W = W + p["Ww"] * E0 * strip
        else:
            raise ValueError(p["closure"])
    W = W + S.absorbing_layer(g, 1, "high", g.axes[1][-1] - (p["L"] + p["screen_gap"]), p["abs_W"] * E0)
    W = W + S.absorbing_layer(g, 1, "low", p["abs_w"], p["abs_W"] * E0)
    for side in ("low", "high"):
        W = W + S.absorbing_layer(g, 0, side, p["abs_w"], p["abs_W"] * E0)
    return np.ascontiguousarray(V), np.ascontiguousarray(W)


def run_one(args):
    """One closure's run. ``args`` = (p, config) or (p, config, state): with a state (from an earlier call) the run
    continues from it, bit for bit as if it had not stopped. Without ``p["_t_end"]`` it stops at the first multiple
    of 200 steps where its norm is below ``tol`` (or at ``t_max``) and returns its state."""
    p, config = args[0], args[1]
    state = args[2] if len(args) > 2 else None
    os.environ.setdefault("LFPHYS_NO_GPU", "1")
    from lfphys.core.quantum import schrodinger_nd as S
    t0 = time.time()
    g, z_src = build(p)
    null = bool(p.get("null", 0))
    # the null test: one potential (all slits open) for every run, the closure done on the initial wave instead (three
    # packets, one aimed at each slit, the closed ones left out): the evolution is linear, so eps vanishes exactly
    # and what the eight-run combination returns is the pipeline's round-off floor
    V, W = potentials(p, g, "ABC" if null else config)
    dt = p["dtE"] / E0
    H = S.Hamiltonian(g, V=V, W=W)
    so = S.SplitOperator(H, dt, force_cpu=True, why="design D-R03")
    if null:
        cx = {"A": -p["d"], "B": 0.0, "C": p["d"]}
        psi = np.zeros(g.shape, complex)
        for s in set(config) - {"0"}:
            psi = psi + g.gaussian((cx[s], z_src), (0.0, K0), (0.6 * p["a"] + 0.5, p["sz"]))
    else:
        psi = g.gaussian((0.0, z_src), (0.0, K0), (p["sx"], p["sz"]))
    x, z = g.axes
    iL = int(np.argmin(np.abs(z - p["L"])))
    i_f = int(np.argmin(np.abs(z - (0.5 * p["w"] + p["zf_gap"]))))
    zf = float(z[i_f])
    energies = np.asarray(p["energies"], float) * E0
    if state is None:
        J = np.zeros(g.shape[0])
        F = np.zeros((len(energies), g.shape[0]), complex)
        jprev = so.flux(psi, 1, iL, order=16)
        lprev = psi[:, i_f].copy()
        n = 0
    else:
        psi, J, F, jprev, lprev, n = (state[k] for k in ("psi", "J", "F", "jprev", "lprev", "n"))
    t = n * dt
    fixed = p.get("_t_end", 0.0) > 0       # the eight runs of one kappa share one end time (no norm-based stop)
    nmax = int(round(p["_t_end"] / dt)) if fixed else int(math.ceil(p["t_max"] / dt))
    settled = False
    norm = 1.0
    while n < nmax:
        psi = so.step(psi, 1)
        n += 1
        t = n * dt
        jn = so.flux(psi, 1, iL, order=16)
        J += 0.5 * dt * (jprev + jn)
        ln = psi[:, i_f]
        ph0 = np.exp(1j * energies * (t - dt))[:, None]
        ph1 = np.exp(1j * energies * t)[:, None]
        F += 0.5 * dt * (ph0 * lprev[None, :] + ph1 * ln[None, :])
        jprev, lprev = jn, ln.copy()
        if n % 200 == 0 and not fixed:
            norm = so.norm(psi)
            if norm < p["tol"]:
                settled = True
                break
    norm = so.norm(psi)
    out = {"config": config, "J": J, "F": F, "x": x, "zf": zf, "zL": float(z[iL]), "steps": n, "t": t,
           "norm_left": norm, "seconds": time.time() - t0 + (state["seconds"] if state else 0.0), "shape": g.shape,
           "settled": settled or norm < p["tol"]}
    if not fixed:
        out["state"] = {"psi": psi, "J": J.copy(), "F": F.copy(), "jprev": jprev, "lprev": lprev, "n": n,
                        "seconds": out["seconds"]}
    return out


def far_field(F, x, k, thetas, X_in, taper=4.0):
    """The far-field amplitude cos(th) F^(k sin th) (its square is P_E(theta)) by a direct sum over the line's
    samples |x| <= X_in, the last ``taper`` lambda before X_in rolled off by a raised cosine. A hard cut of the line
    leaks the slowly decaying grazing waves along the plate into every angle (measured on S1/h8: kappa_far(0) moved by
    1.3e-5 between cuts at 10 and 18 lambda; with the taper by 4e-8 between 15 and 18 lambda)."""
    m = np.abs(x) <= X_in
    xs, Fs = x[m], F[m]
    ax = np.abs(xs)
    if taper > 0:
        Fs = Fs * np.where(ax < X_in - taper, 1.0, 0.5 * (1 + np.cos(math.pi * np.clip(ax - (X_in - taper), 0, taper)
                                                                        / taper)))
    kx = k * np.sin(thetas)
    return np.cos(thetas) * (np.exp(-1j * np.outer(kx, xs)) @ Fs) * (xs[1] - xs[0])


def combine(p, res):
    by = {r["config"]: r for r in res}
    x = by["ABC"]["x"]
    X_in = p["X"] - p["abs_w"]
    i0 = int(np.argmin(np.abs(x)))
    near = {c: by[c]["J"] for c in CONFIGS}
    eps = sum(SIGN[c] * near[c] for c in CONFIGS)
    kappa_near = eps / near["ABC"][i0]
    thetas = np.radians(np.linspace(-60, 60, 241))
    out = {"x": x, "near": near, "kappa_near": kappa_near, "thetas": thetas, "zf": by["ABC"]["zf"],
           "F": {E: {c: by[c]["F"][ie] for c in CONFIGS} for ie, E in enumerate(p["energies"])}}
    far = {}
    for ie, E in enumerate(p["energies"]):
        k = K0 * math.sqrt(E)
        A = {c: far_field(by[c]["F"][ie], x, k, thetas, X_in) for c in CONFIGS}
        P = {c: np.abs(A[c]) ** 2 for c in CONFIGS}
        epsf = sum(SIGN[c] * P[c] for c in CONFIGS)
        j0 = int(np.argmin(np.abs(thetas)))
        far[E] = {"P": P, "A": A, "kappa": epsf / P["ABC"][j0]}
    out["far"] = far
    return out


def summary(p, res, comb):
    x = comb["x"]
    i0 = int(np.argmin(np.abs(x)))
    kn = comb["kappa_near"]
    core = np.abs(x) <= p["d"] + p["a"]
    s = {"params": p, "grid": list(res[0]["shape"]), "steps": max(r["steps"] for r in res),
         "seconds_per_run": [round(r["seconds"], 1) for r in res], "norm_left": max(r["norm_left"] for r in res),
         "t_end": res[0].get("t_end", 0.0),
         "kappa_near_centre": float(kn[i0]), "kappa_near_maxabs_core": float(np.max(np.abs(kn[core]))),
         "P_ABC_centre": float(comb["near"]["ABC"][i0])}
    th = comb["thetas"]
    j0 = int(np.argmin(np.abs(th)))
    scale = s["kappa_near_maxabs_core"]
    for E, f in comb["far"].items():
        s[f"kappa_far_E{E:g}_centre"] = float(f["kappa"][j0])
        s[f"kappa_far_E{E:g}_maxabs_30deg"] = float(np.max(np.abs(f["kappa"][np.abs(th) <= math.radians(30)])))
        scale = max(scale, s[f"kappa_far_E{E:g}_maxabs_30deg"])
    s["leftover"] = {r["config"]: {"norm_left": r["norm_left"], "ratio_to_kappa2": r["norm_left"] / scale**2,
                                   "pass1_t": (r.get("pass1") or {}).get("t"),
                                   "pass1_settled": (r.get("pass1") or {}).get("settled")} for r in res}
    s["leftover_ok"] = bool(all(v["ratio_to_kappa2"] <= 1e-2 for v in s["leftover"].values()))
    return s


def defaults():
    return dict(a=2.0, d=8.77, w=3.23, V0=2.5, Ww=0.0, edge=0.5, L=12.0, h=1 / 8, dtE=0.1, sx=10.0, sz=3.0,
                X=48.0, abs_w=6.0, abs_W=2.0, screen_gap=2.0, gap_src=1.0, zf_gap=1.5, closure="plug", plug_V=0.0,
                plug_W=1.0, mask_gap=1.0, mask_t=1.0, mask_over=1.0, t_max=40.0, tol=1e-7, energies=[1.0],
                profile="slab", aB=0.0, open_V_B=0.0, open_W_B=0.0, null=0.0, t_end=0.0)


def compute(p, jobs=4):
    """The eight runs of one kappa, all to one common end time (a norm-based stop per run truncates the eight time
    integrals at different moments, and that error does not cancel in eps: the null test found 2e-9 near and 8e-7 far).
    The end time is ``t_end`` if given; else pass 1 runs every closure until its own norm is below ``tol`` (keeping
    its state), the end time is 1.1 times the slowest closure's (a closed slit with a mask before it can ring in the
    gap long after the open plate has emptied: the open plate's time alone left 3e-4 of the norm in W1's mask runs),
    and pass 2 continues every run from its state to that time. Every run's leftover norm is recorded and checked
    against the computed kappa: norm_left <= 1e-2 kappa_scale^2 (its amplitude a tenth of kappa), kappa_scale the
    largest |kappa| near (core) or far (|theta| <= 30 deg)."""
    from multiprocessing import get_context
    p = dict(p)

    def pool_map(tasks):
        if jobs > 1:
            with get_context("fork").Pool(jobs) as pool:
                return pool.map(run_one, tasks)
        return [run_one(t) for t in tasks]

    if p.get("t_end", 0.0) > 0:
        p["_t_end"] = p["t_end"]
        res = pool_map([(p, c) for c in CONFIGS])
        p1 = {}
    else:
        first = pool_map([(dict(p, _t_end=0.0), c) for c in CONFIGS])
        p1 = {r["config"]: {"t": r["t"], "settled": r["settled"]} for r in first}
        p["_t_end"] = 1.1 * max(r["t"] for r in first)
        res = pool_map([(p, r["config"], r["state"]) for r in first])
    for r in res:
        r["t_end"] = p["_t_end"]
        r["pass1"] = p1.get(r["config"])
    return res, combine(p, res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    d = defaults()
    for k, v in d.items():
        if k == "energies":
            ap.add_argument("--energies", type=float, nargs="+", default=v, help="far-field energies, units of E0")
        elif k == "closure":
            ap.add_argument("--closure", choices=["plug", "plugvw", "front", "back"], default=v)
        elif k == "profile":
            ap.add_argument("--profile", choices=["slab", "gauss"], default=v,
                            help="the wall across z: a slab of thickness w, or a light sheet of 1/e^2 radius w")
        else:
            ap.add_argument("--" + k.replace("_", "-"), type=float, default=v, help=f"(default {v:g})")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--out", default="", help="output stem (writes <stem>.json and <stem>.npz)")
    a = ap.parse_args()
    p = {k: getattr(a, k) for k in d}
    res, comb = compute(p, a.jobs)
    s = summary(p, res, comb)
    print(json.dumps(s, indent=1))
    if a.out:
        with open(a.out + ".json", "w") as f:
            json.dump(s, f, indent=1)
        np.savez_compressed(a.out + ".npz", x=comb["x"], thetas=comb["thetas"],
                            **{f"near_{c}": comb["near"][c] for c in CONFIGS},
                            **{f"farA{E:g}_{c}": comb["far"][E]["A"][c] for E in comb["far"] for c in CONFIGS},
                            **{f"F{E:g}_{c}": comb["F"][E][c] for E in comb["F"] for c in CONFIGS}, zf=comb["zf"])


if __name__ == "__main__":
    main()
