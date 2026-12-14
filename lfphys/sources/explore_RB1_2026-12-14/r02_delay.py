# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""D-R02 feasibility (RB1 design, 2026-12-14): a delayed which-path mark and its delayed removal in the exact 2-D
double slit (r12's plate, the engine's split operator), computed with the repository's engine read-only.

Units of r12: lengths in the de Broglie wavelength lambda, hbar = m = 1, k0 = 2 pi, v0 = 2 pi, E0 = 2 pi^2.

The set-up: a spin-1/2 packet (spin up along z) through r12's plate (two slits of width a at x = -+d/2, wall of height
V0 and thickness w); the screen's face at z = L. The mark: a spin rotation by theta about y acting on the half-plane
x > 0 (beam B's side; profile f(x) = (1 + tanh(x / e_m)) / 2, e_m the field's edge), either
  * instantaneous ("kick": U(x) = exp(-i theta f(x) sigma_y / 2) applied at time t, the limit of a short pulse), or
  * a pulse b(x, t) = b0 f(x) e_y for t in [t_on, t_on + tau], b0 = theta / (2 tau), through the engine's Pauli step
    (``SplitOperator.rebuild(b=...)`` at the switching moments: the time-dependent coupling the R02 extension needs).
The moments are given as the packet centre's free-flight position z_c = z_src + v0 t.

Records (time-integrated through the screen's face z = L, 8th-order centred differences):
  * the 2 x 2 flux matrix J_ab(x) = int (1/2i)(psi_a^* d_z psi_b - psi_b d_z psi_a^*) dt; the flux of the spin
    component |n> (Bloch vector s) is (j0 + s.S)/2 with j0 = tr J, S_k = sum_ab (sigma_k)_ab J_ab: every analyser
    basis from one record (the delayed choice of the analyser's basis is exact post-processing);
  * the arrival time's mean per analyser outcome (int t j_n dt / int j_n dt over the screen);
  * the Bohm crossing measure: int int |j_x(0, z, t)| dz dt behind the plate (z in (w/2, L)) = the mean number of axis
    crossings per particle (equivariance), for the Bohm-Schiller-Tiomno current and with the 2-D spin term
    -(1/2) d_z s_y added (Holland's current for a state uniform along y), and the crossings' mean z_c.
Path decomposition (for the fits): the unmarked wave split at x = 0 at the moment z_c = z_split (after the packet has
left the slits), psi = psi_A + psi_B, both propagated; P_A, P_B their flux patterns, I = P_0 - P_A - P_B the
interference term. A pattern P is fitted as c_A P_A + c_B P_B + gamma I (least squares over the screen); the fringe
visibility V = |gamma| / sqrt(c_A c_B) (= |<m_A|m_B>| in the two-path model), and the fit's relative residual says
how far the two-path form holds. The beams' separation at time t: s(t) = probability of psi_A on x > 0 over psi_A's
norm in the window.

Usage (Docker, the repository read-only at /lf): python -I r02_delay.py --mode quick|sweep|conv [--jobs 4] --out F
"""
import argparse
import math
import os
import sys
import time

import numpy as np

sys.path[:0] = [p for p in os.environ.get("PYTHONPATH", "").split(":") if p]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "visualizations",
                                "r12_double_slit_2d"))  # the repository's r12 world

import os as _os  # noqa: E402
import sys as _sys  # noqa: E402
_REPO = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..")  # lfphys/sources/<this>/
for _p in ("lfphys", "visualizations", _os.path.join("visualizations", "server")):  # the engine, read-only
    _p = _os.path.normpath(_os.path.join(_REPO, _p))
    if _p not in _sys.path:
        _sys.path.append(_p)
from lfphys.core.quantum import schrodinger_nd as S  # noqa: E402
from engine import apparatus as AP  # noqa: E402  (r12's apparatus: the plate, the absorbers)

K0, V0S, E0 = AP.K0, AP.V0_SPEED, AP.E0
SY = np.array([[0, -1j], [1j, 0]])
SIG = [np.array([[0, 1], [1, 0]], complex), SY, np.array([[1, 0], [0, -1]], complex)]
ORDER = 8


class Setup:
    def __init__(self, h, dtf, a=4.0, d=16.0, w=2.0, L=40.0, V0=3.0, sx=20.0, sz=1.5, edge=0.2, medge=1.0):
        sh = L * math.tan(math.radians(35.0)) + 0.5 * d + a
        self.geo = AP.Geometry(a, d, w, L, sx, sz, h, screen_half=sh, edge=edge)
        self.g = self.geo.grid()
        g = self.g
        self.V = V0 * E0 * self.geo.plate(g)
        self.W = self.geo.absorbers(g)
        self.dt = 0.1 / E0 * dtf
        self.iL = int(np.argmin(np.abs(g.axes[1] - L)))
        self.ix0 = int(np.argmin(np.abs(g.axes[0])))
        z = g.axes[1]
        self.zline = (z > 0.5 * w + 1.0) & (z < L)
        X, _ = g.mesh()
        self.f_half = np.broadcast_to(0.5 * (1 + np.tanh(X / medge)), g.shape).copy()
        self.xs = g.axes[0]
        self.on_screen = np.abs(self.xs) <= self.geo.screen_half
        self.medge = medge
        self.t_end = (abs(self.geo.z_src) + L + 2 * self.geo.screen_half + 8 * sz) / V0S

    def t_of(self, zc):
        return (zc - self.geo.z_src) / V0S

    def zc_of(self, t):
        return self.geo.z_src + V0S * t

    def prop(self, spinor, b=None):
        bb = None
        if spinor:
            bb = np.zeros((3,) + self.g.shape) if b is None else b
        H = S.Hamiltonian(self.g, V=self.V, W=self.W, b=bb, q=0.0)
        return S.SplitOperator(H, self.dt, track_absorbed=True, force_cpu=True, why="design")

    def packet(self, spinor):
        g, geo = self.g, self.geo
        phi = g.gaussian((0.0, geo.z_src), (0.0, K0), (geo.sx, geo.sz))
        return np.stack([phi, np.zeros_like(phi)]) if spinor else phi


def new_acc(st):
    n = st.g.shape[0]
    return {"J": np.zeros((2, 2, n), complex), "Jt": np.zeros((2, 2, n), complex), "cross": 0.0, "cross_s": 0.0,
            "cross_zc": 0.0, "t": 0.0}


def accumulate(st, psi, acc, dt):
    """Add one step's records (psi after the step, at time acc['t'])."""
    g = st.g
    p = psi if psi.ndim == 3 else psi[None]
    pc, dz = S.plane_values(g, p, 1, st.iL, ORDER)          # (nc, nx)
    nc = p.shape[0]
    J = np.zeros((2, 2, g.shape[0]), complex)
    for a_ in range(nc):
        for b_ in range(nc):
            J[a_, b_] = (np.conj(pc[a_]) * dz[b_] - pc[b_] * np.conj(dz[a_])) / 2j
    acc["J"] += J * dt
    acc["Jt"] += J * dt * acc["t"]
    # the Bohm crossing measure on the axis x = 0 behind the plate
    px, dx = S.plane_values(g, p, 0, st.ix0, ORDER)          # (nc, nz)
    jx = np.imag(np.sum(np.conj(px) * dx, axis=0))
    m = st.zline
    c = float(np.sum(np.abs(jx[m])) * g.d[1] * dt)
    acc["cross"] += c
    acc["cross_zc"] += c * st.zc_of(acc["t"])
    if nc == 2:
        sy = 2 * np.imag(np.conj(px[0]) * px[1])
        k = g.k[1]
        dsy = np.real(np.fft.ifft(1j * k * np.fft.fft(sy)))
        acc["cross_s"] += float(np.sum(np.abs(jx[m] - 0.5 * dsy[m])) * g.d[1] * dt)
    else:
        acc["cross_s"] += c


def kick(psi, theta, f, n=(0.0, 1.0, 0.0)):
    """U = exp(-i theta f(r) n.sigma / 2) applied point by point (n a unit vector; default the y axis)."""
    c, s = np.cos(0.5 * theta * f), np.sin(0.5 * theta * f)
    nx, ny, nz = n
    u, d = psi[0], psi[1]
    return np.stack([(c - 1j * s * nz) * u + (-1j * s * nx - s * ny) * d,
                     (-1j * s * nx + s * ny) * u + (c + 1j * s * nz) * d])


def evolve(st, psi, t0, events, spinor, acc=None, t_stop=None, snaps=(), abs0=0.0):
    """Steps from t0 to the end (norm < 1e-5 or t_end), applying ``events`` [(t, kind, data)] at the first step
    boundary at or after t: ('kick', (theta, f)), ('b', b-array or None for off). Returns the state, acc, snapshots."""
    pr = st.prop(spinor)
    acc = acc or new_acc(st)
    acc["t"] = t0
    ev = sorted(events, key=lambda e: e[0])
    out_snaps = {}
    snaps = sorted(snaps)
    si = 0
    t = t0
    n = 0
    t_stop = t_stop or st.t_end
    while t < t_stop - 1e-12:
        while ev and ev[0][0] <= t + 1e-12:
            _, kind, data = ev.pop(0)
            if kind == "kick":
                psi = kick(psi, *data)
            elif kind == "b":
                pr.rebuild(b=np.zeros((3,) + st.g.shape) if data is None else data)
        while si < len(snaps) and snaps[si] <= t + 1e-12:
            out_snaps[snaps[si]] = (psi.copy(), {k: (v.copy() if isinstance(v, np.ndarray) else v)
                                                 for k, v in acc.items()}, t, float(pr.absorbed().sum()))
            si += 1
        psi = pr.step(psi, 1)
        t += st.dt
        acc["t"] = t
        accumulate(st, psi, acc, st.dt)
        n += 1
        if n % 200 == 0 and pr.norm(psi) < 1e-5 and not ev and si >= len(snaps):
            break
    acc["norm_end"] = pr.norm(psi)
    acc["absorbed"] = abs0 + float(pr.absorbed().sum())
    acc["steps"] = n
    return psi, acc, out_snaps


def patterns(st, acc):
    """Total pattern and the analyser outcomes +-x, +-y, +-z (flux per x cell, on the screen)."""
    J = acc["J"]
    j0 = np.real(J[0, 0] + J[1, 1])
    Sv = [np.real(np.einsum("ab,abx->x", SIG[k], J)) for k in range(3)]
    out = {"tot": j0}
    for k, nm in enumerate("xyz"):
        out["+" + nm] = 0.5 * (j0 + Sv[k])
        out["-" + nm] = 0.5 * (j0 - Sv[k])
    Jt = acc["Jt"]
    t0 = np.real(Jt[0, 0] + Jt[1, 1])
    St = [np.real(np.einsum("ab,abx->x", SIG[k], Jt)) for k in range(3)]
    tm = {"tot": t0}
    for k, nm in enumerate("xyz"):
        tm["+" + nm] = 0.5 * (t0 + St[k])
        tm["-" + nm] = 0.5 * (t0 - St[k])
    m = st.on_screen
    mean_t = {k: float(np.sum(tm[k][m]) / np.sum(out[k][m])) if np.sum(out[k][m]) > 1e-12 else float("nan")
              for k in out}
    return out, mean_t


def fit(st, P, PA, PB, I):
    m = st.on_screen
    A = np.stack([PA[m], PB[m], I[m]], axis=1)
    c, *_ = np.linalg.lstsq(A, P[m], rcond=None)
    res = float(np.linalg.norm(A @ c - P[m]) / max(np.linalg.norm(P[m]), 1e-300))
    cA, cB, gam = (float(v) for v in c)
    V = abs(gam) / math.sqrt(cA * cB) if cA > 1e-6 and cB > 1e-6 else float("nan")
    return cA, cB, gam, V, res


# --- tasks for the pool --------------------------------------------------------------------------------------------
def task(spec):
    import copy
    st = Setup(*spec["setup"])
    t0 = time.process_time()
    # own copies: specs that share a snapshot arrive in one pickled chunk as the same objects (the first sweep summed
    # two runs' records into one dict this way; out/sweep_h5_v1_buggy.txt)
    psi, acc = spec["psi"].copy(), copy.deepcopy(spec["acc"])
    psi, acc, _ = evolve(st, psi, spec["t0"], spec["events"], True, acc=acc, abs0=spec.get("abs0", 0.0))
    acc["cpu"] = time.process_time() - t0
    acc.pop("Jt_keep", None)
    return spec["name"], acc


def scalar_task(spec):
    st = Setup(*spec["setup"])
    t0 = time.process_time()
    psi, acc, _ = evolve(st, spec["psi"], spec["t0"], [], False)
    acc["cpu"] = time.process_time() - t0
    return spec["name"], acc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=["quick", "sweep", "conv", "convs"], default="quick")
    ap.add_argument("--h", type=float, default=0.2, help="grid step (lambda)")
    ap.add_argument("--dtf", type=float, default=1.0, help="time step factor (E0 dt = 0.1 dtf)")
    ap.add_argument("--L", type=float, default=40.0)
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--theta", type=float, default=180.0, help="mark angle, degrees")
    ap.add_argument("--out", default="-")
    a = ap.parse_args()
    out = sys.stdout if a.out == "-" else open(a.out, "w")

    def pr(*s):
        print(*s, file=out, flush=True)

    setup = (a.h, a.dtf, 4.0, 16.0, 2.0, a.L)
    st = Setup(*setup)
    g = st.g
    th = math.radians(a.theta)
    pr(f"# r02_delay  mode={a.mode}  h={a.h}  E0 dt={0.1 * a.dtf}  grid {g.shape[0]}x{g.shape[1]} = {g.size} points; "
       f"a=4 d=16 w=2 V0=3E0 L={a.L} sx=20 sz=1.5 edge=0.2 mark edge e_m={st.medge}  theta={a.theta} deg")
    pr(f"# z_src={st.geo.z_src:.2f}  screen half-width {st.geo.screen_half:.2f}  t_end<= {st.t_end:.2f} "
       f"({st.t_end / st.dt:.0f} steps)")
    if a.mode == "quick":
        zks, zsplit = [3.0, 20.0], 6.0
        unmarks = [12.0]
        pulses = []
        uniform = False
    elif a.mode == "convs":  # a small convergence set (L = 20): marks, one unmark, the tilted axis
        zks, zsplit = [-2.0, 9.0, 18.0], 6.0
        unmarks = [12.0]
        pulses = []
        uniform = False
    elif a.mode == "conv":
        zks, zsplit = [-2.0, 9.0, 21.0, 32.0], 6.0
        unmarks = [12.0, 24.0]
        pulses = []
        uniform = False
    else:
        zks, zsplit = [-2.0, 3.0, 6.0, 9.0, 12.0, 15.0, 18.0, 21.0, 24.0, 28.0, 32.0, 36.0, 40.0], 6.0
        unmarks = [6.0, 9.0, 12.0, 15.0, 18.0, 21.0, 24.0, 28.0, 32.0, 36.0]
        pulses = [(-2.0, 0.25), (-2.0, 1.0), (12.0, 0.25), (12.0, 1.0)]
        uniform = True
    zmark = -2.0  # the early mark for the unmark runs: the packet centre 2 lambda before the plate's middle
    times = sorted(set([st.t_of(z) for z in zks + [zsplit, zmark] + unmarks] +
                       [st.t_of(z) - 0.5 * tau for z, tau in pulses]))
    # 1) the unmarked spinor run (spin up: a scalar wave in the first component) with snapshots
    c0 = time.process_time()
    psi0 = st.packet(True)
    psiE, acc0, snaps = evolve(st, psi0, 0.0, [], True, snaps=times)
    cpu_base = time.process_time() - c0
    P0, T0 = patterns(st, acc0)
    pr(f"base: steps {acc0['steps']}  cpu {cpu_base:.1f} s  norm+absorbed-1 = {acc0['norm_end'] + acc0['absorbed'] - 1:.2e}"
       f"  on screen {np.sum(P0['tot'][st.on_screen]) * g.d[0]:.6f}  crossings {acc0['cross']:.2e} (spin term {acc0['cross_s']:.2e})")
    # 2) the path decomposition at z_split
    ts = st.t_of(zsplit)
    ps, accs, tsv, _ = snaps[ts]
    X = np.broadcast_to(g.mesh()[0], g.shape)
    hA = np.where(X < 0, 1.0, np.where(X > 0, 0.0, 0.5))
    psiA, psiB = ps[0] * hA, ps[0] * (1 - hA)
    jobs = []
    jobs.append({"name": "A", "setup": setup, "psi": psiA, "t0": tsv})
    jobs.append({"name": "B", "setup": setup, "psi": psiB, "t0": tsv})
    specs = []
    for z in zks:
        t = st.t_of(z)
        p, ac, tv, a0 = snaps[t]
        specs.append({"name": f"mark@{z:g}", "setup": setup, "psi": p, "acc": ac, "t0": tv, "abs0": a0,
                      "events": [(tv, "kick", (th, st.f_half))]})
    if unmarks:
        p, ac, tv, a0 = snaps[st.t_of(zmark)]
        for z in unmarks:
            specs.append({"name": f"unmark@{z:g}", "setup": setup, "psi": p, "acc": ac, "t0": tv, "abs0": a0,
                          "events": [(tv, "kick", (th, st.f_half)), (st.t_of(z), "kick", (-th, st.f_half))]})
    for z, tau in pulses:
        t_on = st.t_of(z) - 0.5 * tau
        p, ac, tv, a0 = snaps[t_on]
        nst = max(1, int(round(tau / st.dt)))
        b = np.zeros((3,) + g.shape)
        b[1] = th / (2 * nst * st.dt) * st.f_half   # the angle exact: n whole steps (the extension integrates g per step)
        specs.append({"name": f"pulse@{z:g},tau={tau:g}", "setup": setup, "psi": p, "acc": ac, "t0": tv, "abs0": a0,
                      "events": [(tv, "b", b), (tv + (nst - 0.5) * st.dt, "b", None)]})
    if a.mode != "quick":  # a rotation axis between y and z: the overlap <up|U|up> = -i/sqrt 2 is complex
        q = snaps[st.t_of(-2.0)]
        specs.append({"name": "tilt@-2", "setup": setup, "psi": q[0], "acc": q[1], "t0": q[2], "abs0": q[3],
                      "events": [(q[2], "kick", (th, st.f_half, (0.0, 2 ** -0.5, 2 ** -0.5)))]})
    if uniform:
        p, ac, tv, a0 = snaps[st.t_of(12.0)]
        specs.append({"name": "half90@-2", "setup": setup, "psi": snaps[st.t_of(-2.0)][0], "acc": snaps[st.t_of(-2.0)][1],
                      "t0": snaps[st.t_of(-2.0)][2], "abs0": snaps[st.t_of(-2.0)][3],
                      "events": [(snaps[st.t_of(-2.0)][2], "kick", (0.5 * math.pi, st.f_half))]})
        specs.append({"name": "uniform@12", "setup": setup, "psi": p, "acc": ac, "t0": tv, "abs0": a0,
                      "events": [(tv, "kick", (th, np.ones(g.shape)))]})
    results = {}
    if a.jobs > 1:
        import multiprocessing as mp
        with mp.get_context("fork").Pool(a.jobs) as pool:
            r1 = pool.map_async(scalar_task, jobs)
            r2 = pool.map_async(task, specs)
            for nm, ac in r1.get() + r2.get():
                results[nm] = ac
    else:
        for j in jobs:
            nm, ac = scalar_task(j)
            results[nm] = ac
        for s_ in specs:
            nm, ac = task(s_)
            results[nm] = ac
    PA = np.real(results["A"]["J"][0, 0])
    PB = np.real(results["B"]["J"][0, 0])
    I = P0["tot"] - PA - PB
    pr(f"paths: cpu A {results['A']['cpu']:.1f} s, B {results['B']['cpu']:.1f} s; |I| / P0 (L2 over the screen) "
       f"{np.linalg.norm(I[st.on_screen]) / np.linalg.norm(P0['tot'][st.on_screen]):.3f}")
    cA, cB, gam, V, res = fit(st, P0["tot"], PA, PB, I)
    pr(f"unmarked self-fit: cA {cA:.6f} cB {cB:.6f} gamma {gam:.6f} V {V:.6f} res {res:.1e}")
    # the beams' separation at the snapshot times: psi_A's share on x > 0 (propagate psi_A again with snapshots)
    _, _, snA = evolve(st, psiA, tsv, [], False, snaps=[t for t in times if t >= tsv], t_stop=max(times) + st.dt)
    sep = {}
    for t, (p, _, _, _) in snA.items():
        rho = np.abs(p) ** 2
        sep[t] = float(np.sum(rho[X > 0]) / np.sum(rho))
    pr("separation s(t) = share of psi_A on x > 0 at z_c: " +
       ", ".join(f"{st.zc_of(t):.1f}: {v:.2e}" for t, v in sorted(sep.items())))
    xs = st.xs
    p_est = (a.L - 1.0) / 16.0  # lambda L / d (Fraunhofer estimate); the search stays near it, away from the envelope
    pers = np.linspace(0.6 * p_est, 1.6 * p_est, 501)
    amps = [AP.fringes(xs, P0["tot"], q_, 2.0)[0] for q_ in pers]
    period = float(pers[int(np.argmax(amps))])
    VF0, ph0 = AP.fringes(xs, P0["tot"], period, 2.0)
    pr(f"fringe period near the axis (unmarked, Hann window +-2 periods): {period:.3f} lambda, V_F0 = {VF0:.4f}")
    pr("")
    pr("run | V_F tot, +x, -x (windowed Fourier visibility near the axis / the unmarked one) | fringe phase shift tot (deg)")
    for nm in ["unmarked"] + [k for k in results if k not in ("A", "B")]:
        Pp, _ = patterns(st, acc0 if nm == "unmarked" else results[nm])
        vt, pht = AP.fringes(xs, Pp["tot"], period, 2.0)
        vp, _ = AP.fringes(xs, Pp["+x"], period, 2.0)
        vm, _ = AP.fringes(xs, Pp["-x"], period, 2.0)
        dph = (math.degrees(pht - ph0) + 180) % 360 - 180
        pr(f"{nm:20s} | {vt / VF0:.4f}, {vp / VF0:.4f}, {vm / VF0:.4f} | {dph:+.1f}")
    pr("")
    pr("run | z_c of the event(s) | s at the last event | V_tot (gamma) | V_+x (gamma) | V_-x (gamma) | fit residual tot | "
       "crossings BST / with spin term | crossings' mean z_c | <t>_tot - <t>_0, <t>_+x - <t>_-x | cpu s | norm+abs-1")
    rows = [("unmarked", acc0, None)] + [(nm, results[nm], nm) for nm in results if nm not in ("A", "B")]
    for nm, ac, _ in rows:
        Pp, Tm = patterns(st, ac)
        _, _, gt, Vt, rt = fit(st, Pp["tot"], PA, PB, I)
        _, _, gp, Vp, _ = fit(st, Pp["+x"], PA, PB, I)
        _, _, gm, Vm, _ = fit(st, Pp["-x"], PA, PB, I)
        zlast = None
        if "@" in nm:
            zlast = float(nm.split("@")[1].split(",")[0])
        sl = sep.get(st.t_of(zlast)) if zlast is not None and st.t_of(zlast) in sep else float("nan")
        cz = ac["cross_zc"] / ac["cross"] if ac["cross"] > 0 else float("nan")
        pr(f"{nm:20s} | {zlast if zlast is not None else '-'} | {sl:.2e} | {Vt:.4f} ({gt:+.4f}) | {Vp:.4f} ({gp:+.4f}) | "
           f"{Vm:.4f} ({gm:+.4f}) | {rt:.1e} | {ac['cross']:.3e} / {ac['cross_s']:.3e} | {cz:.1f} | "
           f"{Tm['tot'] - T0['tot']:+.2e}, {Tm['+x'] - Tm['-x']:+.2e} | {ac.get('cpu', cpu_base):.0f} | "
           f"{ac['norm_end'] + ac['absorbed'] - 1:.1e}")
    if uniform:
        ac = results["uniform@12"]
        Pp, _ = patterns(st, ac)
        m = st.on_screen
        # closed form: U = exp(-i theta sigma_y / 2) on spin up: |<+z|U|up>|^2 = cos^2(theta/2), <+x| : (1 + sin theta)/2
        e1 = np.max(np.abs(Pp["+z"][m] - math.cos(th / 2) ** 2 * P0["tot"][m])) / np.max(P0["tot"][m])
        e2 = np.max(np.abs(Pp["+x"][m] - 0.5 * (1 + math.sin(th)) * P0["tot"][m])) / np.max(P0["tot"][m])
        e3 = np.max(np.abs(Pp["tot"][m] - P0["tot"][m])) / np.max(P0["tot"][m])
        pr(f"uniform rotation vs closed form (max |diff| / peak): total {e3:.1e}, +z {e1:.1e}, +x {e2:.1e}")
    # the patterns themselves (for plots and the convergence comparison): a coarse table every 0.5 lambda
    np.savez_compressed((a.out if a.out != "-" else "r02_delay") + ".npz", xs=st.xs, P0=P0["tot"], PA=PA, PB=PB,
                        **{nm.replace("@", "_at_").replace(",", "_").replace("=", ""): patterns(st, results[nm])[0]["tot"]
                           for nm in results if nm not in ("A", "B")},
                        **{nm.replace("@", "_at_").replace(",", "_").replace("=", "") + "_px":
                           patterns(st, results[nm])[0]["+x"] for nm in results if nm not in ("A", "B")})
    pr(f"# total cpu (this process) {time.process_time():.0f} s")


if __name__ == "__main__":
    main()
