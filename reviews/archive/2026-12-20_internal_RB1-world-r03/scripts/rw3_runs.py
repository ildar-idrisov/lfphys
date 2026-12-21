# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-W3 (RB1, world r03_sorkin_plate_2d): an independent reproduction of built points, and two measurements
the world's floor script did not make.

The world's bench is used for what it sets up (``Plate.potentials``, ``Geometry``: the grid, the window's absorbers,
the packet, the screen and the line), and each of these is first compared with this script's own construction from
the README's definitions (error-function steps of 10–90 % width ``edge``, the faces 4 E₀ (s/8)⁴ over 8 λ and the sides
2 E₀ (s/6)² over 6 λ, the waist −(4.5σz + w/2 + 1) and the start rule). Everything after it is this script's own: each
closure is stepped by the engine's split operator (``schrodinger_nd.SplitOperator``, reviewed) for a fixed number of
steps to the build's common end (its ``t_end``; no ``run_family``), the current through z = L by this script's own
centred difference of order 16 and the trapezoid rule in t, the line's spectrum F_E(x) = Σ trapezoid ψ e^{iEt} on the
line, the far field A(θ) ∝ k cosθ Σ_x w(x) F_E(x) e^{−ik sinθ x} with a 4 λ raised-cosine taper, Sorkin's ε and κ
(Sawant et al.'s normalisation at x = 0 / θ = 0), the connected amplitudes by inclusion–exclusion — none of
``apparatus.analyse``, ``line_spectrum`` or ``sorkin`` is called for them.

Points (the screens' control values) and variants:
  S1      «Closing a slit», reflecting 2.5 E₀, own plug: base, the companion (1.2 h, 2 dt);
  mask    «Closing a slit», reflecting 2.5 E₀, mask 1 λ before: base, the companion, dt/2, dt/4 (the order of the
          masks' time-step error, which the world's floor measured by one halving and converted by 4/3);
  wall25  «Wall», 2.5 E₀, w = 3.2 λ (its closures ring to t ≈ 36): base, dt/2;
  wall15  «Wall», 1.5 E₀, w = 3.2 λ (likewise): base, dt/2 — the «Wall» screen's threshold was measured on 5 E₀,
          3.2 λ only (t_end 14.7);
  width05 «Slit width», a = 0.5 λ (the screen's largest far-field κ, 6.8×10⁻³; its threshold was measured at a = 2 λ):
          base, dt/2;
  window061 «Window in a light sheet», V_B = 0.6 E₀, width 1 λ (the screen's largest far-field κ, 8.8×10⁻³; its
          threshold was measured at V_B = 1 E₀, width 2 λ): base, dt/2;
  world   S1 through the world's own path (``FamilySimulation``: ``apparatus.Family`` with its companions), its point
          message compared with the build's.

Writes ``--out``/rw3_runs.json (every number) and prints the tables (the kept output is out/rw3_runs.txt). Heavy: about
2–3 CPU-hours (run under the host's lock).

Usage: python3 rw3_runs.py --dump runs/build_dump.json --out runs/rw3 [--jobs 6] [--only S1 mask ...]
(``--smoke T``: every run ends at T, to test the script; its numbers mean nothing.)
"""
from __future__ import annotations

import argparse
import json
import math
import os
import time
from pathlib import Path

import numpy as np

POINTS = {"S1": ("closing", {"wallkind": "r25", "how": "plug"}, ("base", "comp")),
          "mask": ("closing", {"wallkind": "r25", "how": "front"}, ("base", "comp", "dt2", "dt4")),
          "wall25": ("wall", {"height": "2.5", "thick": "3.2"}, ("base", "dt2")),
          "wall15": ("wall", {"height": "1.5", "thick": "3.2"}, ("base", "dt2")),
          "width05": ("width", {"size": "0.5"}, ("base", "dt2")),
          "window061": ("window", {"vb": "0.6", "awin": "1"}, ("base", "dt2"))}
CLOSURES = ("0", "A", "B", "C", "AB", "AC", "BC", "ABC")
DT_FACTOR = {"base": 1.0, "comp": 2.0, "dt2": 0.5, "dt4": 0.25}
THETA = np.round(np.arange(-60, 61) * 0.5, 6)              # −30° … 30° every 0.5° (the world's grid within 30°)


def energies_for(sz: float):
    """The κ_far(0, E) curve's and the axis's energies (E₀): 0.80–1.20 and 0.85–1.15 for a long packet (σz ≥ 1.5 λ),
    0.65–1.35 and 0.70–1.30 for a short one (the README)."""
    if sz >= 1.5:
        return np.round(np.arange(80, 121) * 0.01, 10), np.round(np.arange(17, 24) * 0.05, 10)
    return np.round(np.arange(65, 136) * 0.01, 10), np.round(np.arange(14, 27) * 0.05, 10)




def params_of(screen: str, values: dict) -> dict:
    from lfviz import registry
    viz = registry.load("r03_sorkin_plate_2d")
    sc = [s for s in viz["screens"] if s["id"] == screen][0]
    vals = registry.expand_values(sc["controls"], values)
    params, errors = viz["schema"].resolve(sc["preset"], {**sc.get("fixed", {}), **vals})
    assert not errors, errors
    return params


# --- this script's own constructions ---------------------------------------------------------------------------------
def step_interval(x, lo, hi, w):
    """The Gaussian-blurred indicator of [lo, hi] with a 10–90 % rise over w (written here from the README)."""
    from scipy.special import erfc, erfinv
    eps = w / (2.0 * float(erfinv(0.8)))
    return 0.5 * (erfc((x - hi) / eps) - erfc((x - lo) / eps))


def own_potentials(p: dict, g, config: str):
    """V, W (absolute) of the plate for the closures this script runs: a reflecting slab or a light sheet
    V₀ exp(−2z²/w²), closed by plugs of its own material or by masks of its material 1 λ thick, 0.5 λ wider on each
    side, mask_gap before the entrance face; a window B: the wall lowered to V_B over B's width when B is open."""
    E0 = 2 * math.pi ** 2
    x, z = g.axes
    a, d, w, e, V0 = float(p["a"]), float(p["d"]), float(p["w"]), float(p["edge"]), float(p["V0"])
    aB = float(p.get("aB") or 0.0) or a
    assert p["wall"] in ("reflecting", "sheet") and p["closure"] in ("plug", "front")
    opened = set(config) - {"0"}
    centres = {"A": -d, "B": 0.0, "C": d}
    widths = {"A": a, "B": aB, "C": a}
    cut = [s for s in "ABC" if s in opened or p["closure"] == "front"]
    hole = {s: step_interval(x, centres[s] - widths[s] / 2, centres[s] + widths[s] / 2, e) for s in "ABC"}
    solid = 1.0 - sum(hole[s] for s in cut) if cut else np.ones_like(x)
    pz = np.exp(-2 * z * z / (w * w)) if p["wall"] == "sheet" else step_interval(z, -w / 2, w / 2, e)
    V = V0 * E0 * solid[:, None] * pz[None, :]
    if p.get("window") and "B" in opened:
        V = V + float(p["window_V"]) * E0 * hole["B"][:, None] * pz[None, :]
    if p["closure"] == "front":
        gap, t, over = float(p["mask_gap"]), float(p["mask_t"]), float(p["mask_over"])
        z1 = -w / 2 - gap
        for s in "ABC":
            if s not in opened:
                V = V + V0 * E0 * step_interval(x, centres[s] - a / 2 - over, centres[s] + a / 2 + over, e)[:, None] \
                    * step_interval(z, z1 - t, z1, e)[None, :]
    return V, np.zeros_like(V)


def own_window(geo, g):
    E0 = 2 * math.pi ** 2
    x, z = g.axes
    sx = np.clip(((x[0] + 6.0) - x) / 6.0, 0, None) ** 2 * (x < x[0] + 6.0) + \
        np.clip((x - (x[-1] - 6.0)) / 6.0, 0, None) ** 2 * (x > x[-1] - 6.0)
    sz = np.clip((geo.face_lo - z) / 8.0, 0, 1) ** 4 + np.clip((z - geo.face_hi) / 8.0, 0, 1) ** 4
    return 2.0 * E0 * np.minimum(sx, 1.0)[:, None] + 4.0 * E0 * sz[None, :]


def own_packet_geometry(p: dict):
    """z_waist, the distance taken back and the faces, from the README's rules."""
    sz, w, e = float(p["sigma_z"]), float(p["w"]), float(p["edge"])
    zw = -(4.5 * sz + w / 2 + 1.0)
    front = -3.1 * w if p["wall"] == "sheet" else -w / 2 - 2.5 * e
    if p["closure"] == "front":
        front = min(front, -w / 2 - float(p["mask_gap"]) - float(p["mask_t"]) - 2.5 * e)
    D = 2 * sz * math.sqrt(math.log(1e6))
    back = zw - min(zw, front - D)
    return zw, back


def fd_weights(order: int):
    """Centred first-derivative weights w_j (j = 1 … h, w_{-j} = −w_j) of order 2h: (−1)^{j+1} (h!)² / (j (h−j)! (h+j)!)."""
    h = order // 2
    return np.array([(-1) ** (j + 1) * math.factorial(h) ** 2 / (j * math.factorial(h - j) * math.factorial(h + j))
                     for j in range(1, h + 1)])


def run_task(task):
    point, variant, closure, t_end = task
    os.environ.setdefault("LFPHYS_NO_GPU", "1")
    from lfphys.core.quantum import schrodinger_nd as S
    from r03_sorkin_plate_2d import viz as W
    t0 = time.time()
    screen, values, _v = POINTS[point]
    p = params_of(screen, values)
    plate = W._plate(p)
    geo = W._geometry(p, plate)
    E0 = 2 * math.pi ** 2
    h = geo.h if variant != "comp" else geo.companion_step()
    dt = 0.1 / E0 * DT_FACTOR[variant]
    g = geo.grid(h)
    V, Wp = plate.potentials(g, closure)
    Wwin = geo.absorbers(g)
    out = {"point": point, "variant": variant, "closure": closure, "grid": list(g.shape), "h": float(g.d[0])}
    if variant in ("base", "comp"):
        Vo, Wo = own_potentials(p, g, closure)
        out["dV_own_E0"] = float(np.max(np.abs(V - Vo))) / E0
        out["dW_own_E0"] = float(np.max(np.abs(Wp - Wo))) / E0
        out["dWwin_own_E0"] = float(np.max(np.abs(Wwin - own_window(geo, g)))) / E0
        zw, back = own_packet_geometry(p)
        out["d_waist"], out["d_back"] = zw - geo.z_waist, back - geo.back
    H = S.Hamiltonian(g, V=V, W=Wp + Wwin)
    op = S.SplitOperator(H, dt, track_absorbed=True, force_cpu=True)
    psi = geo.packet(g)
    x, z = g.axes
    iL = int(np.argmin(np.abs(z - geo.L)))
    iF = int(np.argmin(np.abs(z - geo.z_line)))
    free = np.abs(x) <= geo.x_free + 1e-9
    wts = fd_weights(16)
    e_curve, e_axis = energies_for(float(p["sigma_z"]))
    E = e_curve * E0

    def current(ps):
        d = sum(wj * (ps[:, iL + j] - ps[:, iL - j]) for j, wj in zip(range(1, 9), wts)) / h
        return np.imag(np.conj(ps[:, iL]) * d)[free]

    def line(ps, t):
        return np.exp(1j * E * t)[:, None] * ps[free, iF][None, :]

    n = int(math.ceil(t_end / dt - 1e-9))
    J0, L0 = current(psi), line(psi, 0.0)
    P = np.zeros_like(J0)
    F = np.zeros_like(L0)
    for i in range(n):
        psi = op.step(psi, 1)
        t = (i + 1) * dt
        J1, L1 = current(psi), line(psi, t)
        P += 0.5 * dt * (J0 + J1)
        F += 0.5 * dt * (L0 + L1)
        J0, L0 = J1, L1
    out.update({"n": n, "t": n * dt, "op_t": float(op.t), "left": float(op.norm(psi)), "x": x[free].tolist(),
                "zL": float(z[iL]), "zF": float(z[iF]), "P": P.tolist(), "F_re": F.real.tolist(),
                "F_im": F.imag.tolist(), "core": geo.d + geo.a, "e_curve": e_curve.tolist(),
                "e_axis": e_axis.tolist(), "cpu_s": time.time() - t0})
    return out


def world_task(task):
    """S1 through the world's own path: the point message of ``FamilySimulation`` (with its companions)."""
    os.environ.setdefault("LFPHYS_NO_GPU", "1")
    from r03_sorkin_plate_2d import viz as W
    t0 = time.time()
    p = params_of("closing", {"wallkind": "r25", "how": "plug"})
    msgs = []
    sim = W.Simulation(p, 1, lambda m, b=None: msgs.append(m))
    sim.header()
    sim.after_header()
    pt = [m for m in msgs if m.get("type") == "r03_point"][0]
    checks = [{"id": m["id"], "value": m.get("value"), "ok": m.get("ok"), "info": m.get("info", False)}
              for m in msgs if m.get("type") == "check"]
    keep = {k: pt[k] for k in ("kn0", "kn_max", "kf0", "kf_max", "connected", "quality", "eps0", "curve", "dist",
                                "leftover", "err_near0", "err_near_max", "err_far", "kint0", "parseval")
            if k in pt}
    return {"point": "world", "meta": json.loads(json.dumps(keep, default=str)), "checks": checks,
            "t_end": float(sim.fam.end["t_end"]), "cpu_s": time.time() - t0}


# --- the analysis (this script's own) --------------------------------------------------------------------------------
def far_amplitudes(r: dict) -> np.ndarray:
    """A(θ, E) of one run's line: √(1/2π) k cosθ Σ_x w F e^{−ik sinθ x} Δx, the 4 λ raised-cosine taper."""
    x = np.asarray(r["x"])
    F = np.asarray(r["F_re"]) + 1j * np.asarray(r["F_im"])
    dx = x[1] - x[0]
    s = np.minimum(x - x[0], x[-1] - x)
    w = np.where(s >= 4.0, 1.0, 0.5 * (1 - np.cos(math.pi * np.clip(s, 0, 4.0) / 4.0)))
    th = np.radians(THETA)
    ec = np.asarray(r["e_curve"])
    k = np.sqrt(2 * ec * 2 * math.pi ** 2)
    out = np.empty((ec.size, th.size), complex)
    for i, kk in enumerate(k):
        out[i] = math.sqrt(1 / (2 * math.pi)) * kk * np.cos(th) * (np.exp(-1j * kk * np.outer(np.sin(th), x))
                                                                    @ (w * F[i])) * dx
    return out


def eps_of(I: dict):
    return I["ABC"] - I["AB"] - I["BC"] - I["AC"] + I["A"] + I["B"] + I["C"] - I["0"]


def analyse(runs: dict) -> dict:
    x = np.asarray(runs["ABC"]["x"])
    i0 = int(np.argmin(np.abs(x)))
    core = runs["ABC"]["core"]
    P = {c: np.asarray(runs[c]["P"]) for c in CLOSURES}
    kn = eps_of(P) / P["ABC"][i0]
    A = {c: far_amplitudes(runs[c]) for c in CLOSURES}
    I = {c: np.abs(A[c]) ** 2 for c in CLOSURES}
    j0 = int(np.argmin(np.abs(THETA)))
    kf = eps_of(I) / I["ABC"][:, j0:j0 + 1]
    ec = np.asarray(runs["ABC"]["e_curve"])
    e1 = int(np.argmin(np.abs(ec - 1.0)))
    a0 = {c: A[c][e1, j0] for c in CLOSURES}
    con = {"0": a0["0"]}
    for s in ("A", "B", "C"):
        con[s] = a0[s] - a0["0"]
    for s in ("AB", "AC", "BC"):
        con[s] = a0[s] - a0[s[0]] - a0[s[1]] + a0["0"]
    con["ABC"] = eps_c = a0["ABC"] - a0["AB"] - a0["AC"] - a0["BC"] + a0["A"] + a0["B"] + a0["C"] - a0["0"]
    del eps_c
    AABC = abs(a0["ABC"])
    return {"x": x, "i0": i0, "kn": kn, "kn0": float(kn[i0]), "kn_max": float(np.max(np.abs(kn[np.abs(x) <= core + 1e-9]))),
            "kf": kf, "kf0": kf[:, j0], "kf_max": np.max(np.abs(kf), axis=1),
            "connected": {c: abs(v) / AABC for c, v in con.items()},
            "leak": abs(con["0"]) / abs(con["A"]), "cAC": abs(con["AC"]) / abs(con["A"]),
            "cAB": abs(con["AB"]) / abs(con["A"]), "cABC": abs(con["ABC"]) / abs(con["A"]),
            "left": max(runs[c]["left"] for c in CLOSURES), "core": core, "e_curve": ec,
            "e_axis": np.asarray(runs["ABC"]["e_axis"])}


def axis_idx(r):
    return [int(np.argmin(np.abs(r["e_curve"] - e))) for e in r["e_axis"]]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dump", required=True, help="rw3_dump_build.py's JSON of the build")
    ap.add_argument("--out", required=True, help="a folder for rw3_runs.json")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--only", nargs="*", default=None, help="points (S1 mask wall25 wall15 world)")
    ap.add_argument("--smoke", type=float, default=None, help="a smoke test: every run ends at this time instead")
    a = ap.parse_args()
    dump = json.load(open(a.dump, encoding="utf-8"))
    built = {}
    for name, (screen, values, _v) in POINTS.items():
        p = [q for q in dump["atlases"][screen]["points"] if q["values"] == values][0]
        built[name] = p["point"]
    todo = []
    for name, (_s, _vals, variants) in POINTS.items():
        if a.only and name not in a.only:
            continue
        t_end = a.smoke or float(built[name]["leftover"]["t_end"])
        for v in variants:
            for c in CLOSURES:
                todo.append((name, v, c, t_end))
    cost = {"dt4": 0, "dt2": 1, "base": 2, "comp": 3}
    todo.sort(key=lambda t: (cost[t[1]], -t[3]))
    from multiprocessing import get_context
    t0 = time.time()
    res, world = [], None
    with get_context("fork").Pool(a.jobs) as pool:
        wjob = pool.apply_async(world_task, (None,)) if (not a.only or "world" in a.only) else None
        res = pool.map(run_task, todo, chunksize=1)
        world = wjob.get() if wjob is not None else None
    wall = time.time() - t0
    runs = {}
    for r in res:
        runs.setdefault((r["point"], r["variant"]), {})[r["closure"]] = r
    print(f"# rw3_runs.py (review R-W3; Docker lfphys-viz, CPU, one FFT thread per process, {a.jobs} processes); wall "
          f"{wall:.0f} s, CPU {sum(r['cpu_s'] for r in res) + (world['cpu_s'] if world else 0):.0f} s")
    print("\n## 1. The bench against this script's own construction (largest differences over the eight closures)")
    for (pt, v), rr in sorted(runs.items()):
        if v not in ("base", "comp"):
            continue
        print(f"  {pt:6s} {v:5s} grid {rr['ABC']['grid']}: V {max(r['dV_own_E0'] for r in rr.values()):.1e} E0, "
              f"W(plate) {max(r['dW_own_E0'] for r in rr.values()):.1e} E0, the window's absorbers "
              f"{max(r['dWwin_own_E0'] for r in rr.values()):.1e} E0; waist {rr['ABC']['d_waist']:+.1e} λ, "
              f"taken back {rr['ABC']['d_back']:+.1e} λ; steps {rr['ABC']['n']}, t {rr['ABC']['t']:.6f} "
              f"(op.t {rr['ABC']['op_t']:.6f})")
    an = {k: analyse(v) for k, v in runs.items()}
    Path(a.out).mkdir(parents=True, exist_ok=True)
    np.savez_compressed(Path(a.out) / "rw3_kappa.npz", **{f"{pt}_{v}_{key}": np.asarray(r[key])
                                                          for (pt, v), r in an.items()
                                                          for key in ("x", "kn", "kf", "e_curve", "e_axis")},
                        theta=THETA)
    out = {"wall_s": wall, "world": world, "points": {}}
    print("\n## 2. This script's numbers against the build's (base variant; the build's message rounds to 7 digits)")
    for pt in POINTS:
        if (pt, "base") not in an:
            continue
        r, b = an[(pt, "base")], built[pt]
        ia = axis_idx(r)
        EA = r["e_axis"]
        assert np.allclose(EA, b["E"]), (EA, b["E"])
        rows = [("kn0", r["kn0"], b["kn0"]), ("kn_max", r["kn_max"], b["kn_max"])]
        rows += [(f"kf0@{EA[i]:.2f}", r["kf0"][j], b["kf0"][i]) for i, j in enumerate(ia)]
        rows += [(f"kf_max@{EA[i]:.2f}", r["kf_max"][j], b["kf_max"][i]) for i, j in enumerate(ia)]
        bc = b.get("curve") or {}
        if bc:
            dk = max(abs(r["kf0"][i] - v) for i, v in enumerate(bc["k0"]))
            dm = max(abs(r["kf_max"][i] - v) for i, v in enumerate(bc["kmax"]))
            rows += [("curve k0 (41 E) max|diff|", dk, 0.0), ("curve kmax (41 E) max|diff|", dm, 0.0)]
        k = min(range(len(b["E"])), key=lambda i: abs(b["E"][i] - 1.0))
        q = b["quality"]
        rows += [("leak", r["leak"], q["leak"]["A"][k]), ("|c_AC|/|c_A|", r["cAC"], q["scattering"]["AC"]["A"][k]),
                 ("|c_AB|/|c_A|", r["cAB"], q["scattering"]["AB"]["A"][k]),
                 ("|c_ABC|/|c_A|", r["cABC"], q["triple"]["A"][k])]
        rows += [(f"|c_{c}|/|A_ABC|", r["connected"][c], b["connected"][c][k]) for c in CLOSURES]
        print(f"  {pt}: (t_end {b['leftover']['t_end']}, leftover here {r['left']:.2e})")
        for nm, mine, theirs in rows:
            rel = abs(mine - theirs) / abs(theirs) if theirs else float("nan")
            print(f"    {nm:28s} here {mine:+.9e}   build {theirs:+.7e}   |diff| {abs(mine - theirs):.2e}  rel {rel:.1e}")
        out["points"][pt] = {"kn0": r["kn0"], "kn_max": r["kn_max"], "kf0": r["kf0"].tolist(),
                             "kf_max": r["kf_max"].tolist(), "leak": r["leak"], "cAB": r["cAB"], "cAC": r["cAC"],
                             "cABC": r["cABC"], "connected": r["connected"]}
    print("\n## 3. The companion (1.2 h, 2 dt) against the build's error of κ on the screen")
    from scipy.interpolate import CubicSpline
    for pt in POINTS:
        if (pt, "comp") not in an or (pt, "base") not in an:
            continue
        r, c, b = an[(pt, "base")], an[(pt, "comp")], built[pt]
        ia = axis_idx(r)
        kc = CubicSpline(c["x"], c["kn"])(r["x"])
        m = np.abs(r["x"]) <= r["core"] + 1e-9
        e0, em = abs(r["kn0"] - c["kn0"]), float(np.max(np.abs(r["kn"] - kc)[m]))
        ef = np.max(np.abs(r["kf"] - c["kf"]), axis=1)
        print(f"  {pt}: err at x = 0 here {e0:.3e} build {b.get('err_near0')}; largest over |x| <= d + a here "
              f"{em:.3e} build {b.get('err_near_max')}; far (axis energies) here "
              f"{[float('%.3g' % ef[j]) for j in ia]} build {b.get('err_far')}")
        out["points"][pt]["comp"] = {"err0": e0, "errmax": em, "err_far": [float(ef[j]) for j in ia]}
    print("\n## 4. The time step: κ at dt, dt/2, dt/4 to one fixed end (the build's t_end)")
    for pt in POINTS:
        if (pt, "dt2") not in an:
            continue
        r1, r2 = an[(pt, "base")], an[(pt, "dt2")]
        r4 = an.get((pt, "dt4"))
        ia = axis_idx(r1)
        d12f = np.abs(r1["kf"] - r2["kf"])
        j0 = int(np.argmin(np.abs(THETA)))
        rep = {"d12_far30": float(np.max(d12f)), "d12_far0": float(np.max(d12f[:, j0])),
               "d12_kn0": abs(r1["kn0"] - r2["kn0"]), "d12_knmax": float(np.max(np.abs(r1["kn"] - r2["kn"])
                                                                                [np.abs(r1["x"]) <= r1["core"] + 1e-9]))}
        line = (f"  {pt}: dt -> dt/2 changes κ_far by {rep['d12_far30']:.3e} (|θ| <= 30°, E {r1['e_curve'][0]:.2f}–"
                f"{r1['e_curve'][-1]:.2f}), "
                f"{rep['d12_far0']:.3e} at θ = 0; κ_near(0) by {rep['d12_kn0']:.3e}, max over |x| <= d + a "
                f"{rep['d12_knmax']:.3e}")
        if r4 is not None:
            d24f = np.abs(r2["kf"] - r4["kf"])
            ratio = (r1["kf"] - r2["kf"]) / np.where(np.abs(r2["kf"] - r4["kf"]) > 0, r2["kf"] - r4["kf"], np.nan)
            big = d12f > 0.1 * np.max(d12f)
            rich = r4["kf"] + (r4["kf"] - r2["kf"]) / 3.0  # Richardson limit from dt/2, dt/4 (second order)
            err1 = np.abs(r1["kf"] - rich)
            rep.update({"d24_far30": float(np.max(d24f)), "d24_far0": float(np.max(d24f[:, j0])),
                        "ratio_median": float(np.nanmedian(ratio[big])),
                        "ratio_p10_p90": [float(np.nanpercentile(ratio[big], 10)),
                                          float(np.nanpercentile(ratio[big], 90))],
                        "p_global": float(math.log2(np.max(d12f) / np.max(d24f))),
                        "err_dt_vs_limit_far30": float(np.max(err1)), "err_dt_vs_limit_far0": float(np.max(err1[:, j0])),
                        "four_thirds_d12_far30": 4 / 3 * float(np.max(d12f)),
                        "d24_kn0": abs(r2["kn0"] - r4["kn0"]),
                        "kn0_limit": r4["kn0"] + (r4["kn0"] - r2["kn0"]) / 3.0})
            line += (f"\n      dt/2 -> dt/4: κ_far by {rep['d24_far30']:.3e} ({rep['d24_far0']:.3e} at θ = 0), κ_near(0) by "
                     f"{rep['d24_kn0']:.3e}; ratio of the changes (median over the points whose first change exceeds "
                     f"a tenth of its largest) {rep['ratio_median']:.2f} [10–90 %: {rep['ratio_p10_p90'][0]:.2f}, "
                     f"{rep['ratio_p10_p90'][1]:.2f}], p from the largest changes {rep['p_global']:.2f}"
                     f"\n      the run at dt against the Richardson limit: {rep['err_dt_vs_limit_far30']:.3e} "
                     f"(|θ| <= 30°), {rep['err_dt_vs_limit_far0']:.3e} (θ = 0); 4/3 × the first change "
                     f"{rep['four_thirds_d12_far30']:.3e}; κ_near(0) at dt {r1['kn0']:+.6e}, limit "
                     f"{rep['kn0_limit']:+.6e}")
        # the screen's rule: 10 × (4/3 Δdt + faces + fixed) with this script's Δdt (faces not varied here: the
        # world's floor measured them ≤ 5.5×10⁻⁷ on every point)
        thr0 = max(1.3e-5, 10 * (4 / 3 * rep["d12_far0"] + 6e-7))
        thr30 = max(5.7e-5, 10 * (4 / 3 * rep["d12_far30"] + 1.7e-6))
        rep["thr_rule"] = [thr0, thr30]
        b = built[pt]
        rep["built_thr"] = [b["res_far0"], b["res_far"]]
        under = int(sum(1 for i, j in enumerate(ia) if b["res_far0"] <= abs(r1["kf0"][j]) < thr0))
        under30 = int(sum(1 for i, j in enumerate(ia) if b["res_far"] <= r1["kf_max"][j] < thr30))
        line += (f"\n      the rule with this Δdt (faces' ≤ 5.5×10⁻⁷ neglected): thresholds ≥ {thr0:.2g} / {thr30:.2g} "
                 f"against the screen's {b['res_far0']} / {b['res_far']}; axis readouts shown but below the rule's "
                 f"threshold: κ_far(0) {under}, largest |κ_far| {under30} of {len(ia)}")
        print(line)
        out["points"].setdefault(pt, {})["dt"] = rep
    # the grid's share of the companion's far-field difference at the mask, from the Richardson limit in dt:
    # κ_comp − κ_lim − 4 (κ_dt − κ_lim) (the companion's 2 dt carries four times the dt error, second order)
    if all((pt, v) in an for pt, v in (("mask", "base"), ("mask", "comp"), ("mask", "dt2"), ("mask", "dt4"))):
        r1, r2, r4, c = an[("mask", "base")], an[("mask", "dt2")], an[("mask", "dt4")], an[("mask", "comp")]
        lim = r4["kf"] + (r4["kf"] - r2["kf"]) / 3.0
        grid = c["kf"] - lim - 4.0 * (r1["kf"] - lim)
        j0 = int(np.argmin(np.abs(THETA)))
        g30, g0 = float(np.max(np.abs(grid))), float(np.max(np.abs(grid[:, j0])))
        print(f"\n## 4b. mask: the grid's share of the companion's far-field difference (1.2 h; the dt part removed by "
              f"Richardson): {g30:.3e} over |θ| <= 30°, {g0:.3e} at θ = 0; the companion's whole difference "
              f"{float(np.max(np.abs(c['kf'] - r1['kf']))):.3e}; S1's grid term in the world's rule: 2.6×10⁻⁷ "
              f"(|θ| <= 30°), 1.3×10⁻⁷ (θ = 0) for h 1/10 … 1/16 against 1/8")
        out["points"]["mask"]["grid_share"] = {"far30": g30, "far0": g0}
    if world is not None:
        print("\n## 5. S1 through the world's own path (FamilySimulation) against the build's point message")
        b = built["S1"]
        wm = world["meta"]
        diffs = []
        for key in ("kn0", "kn_max", "err_near0", "err_near_max", "kint0"):
            if key in wm and key in b:
                diffs.append((key, wm[key], b[key]))
        for key in ("kf0", "kf_max", "err_far", "eps0"):
            if key in wm and key in b:
                diffs.append((key, max(abs(x - y) for x, y in zip(wm[key], b[key])), 0.0))
        for key in ("k0", "kmax"):
            diffs.append((f"curve.{key}", max(abs(x - y) for x, y in zip(wm["curve"][key], b["curve"][key])), 0.0))
            diffs.append((f"dist.{key}", max(abs(x - y) for x, y in zip(wm["dist"][key], b["dist"][key])), 0.0))
        for nm, x1, x2 in diffs:
            print(f"    {nm:14s} here {x1!s:>24s} build {x2!s:>24s}")
        bad = [c for c in world["checks"] if not c.get("info") and c.get("ok") is False]
        print(f"    t_end {world['t_end']:.9f} (build {b['leftover']['t_end']}); checks failed: {len(bad)}; "
              f"{world['cpu_s']:.0f} s")
    (Path(a.out) / "rw3_runs.json").write_text(json.dumps(out, default=float, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
