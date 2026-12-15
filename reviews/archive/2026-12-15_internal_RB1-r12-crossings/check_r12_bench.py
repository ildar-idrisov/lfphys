# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-F2: an independent re-computation of step F2's numbers on r12's own bench (the world built by the tests'
Harness: its grid, plate, absorbers, packet, time step and calibrated coupling), written without F2's scripts.

For each run it records, every time step, the current across the axis x = 0 behind the plate (w/2 < z < z_L) by two
methods -- the engine's 8th-order plane difference (``Grid.flux``) and a spectral derivative along x of the whole
field (independent of the difference stencil) -- and the flux into the screen's face. It reports
  C   = int dt int |j_x(0, z, t)| dz   (BST current; mean number of axis crossings per Bohm particle),
  N   = int dt int j_x(0, z, t) dz      (signed, left -> right positive),
  C_H = the same with Holland's 2-D spin term -1/2 d_z s_y added (spinor runs),
  V_F = r12's own visibility measure (``apparatus.fringes`` on the normalised screen pattern, period (L - w/2)/d),
at two horizons: the packet centre's arrival at the screen (the new r12 test's t_end) and the world's own end
estimate (the wave has left the window).

Runs: unmarked; r12's mark (180, 90); its sigma_y decomposition (two scalar waves under V +- b0 f_B); the ideal
half-packet mark of the new r12 test at 180 and an x-dependent ideal mark at 90 (exp(-i theta f(x) sigma_y / 2));
the "one-slit pair" ideal mark (spin up sees slit B closed, spin down slit A closed: a perfect which-path mark with
no interference left); the symmetric in-channel field (+-b0(90) in the two slits); the scalar barrier / well alone;
slit B alone (slit A closed) with 0, +b0, -b0 (transmitted probability); the channel's transverse modes (1-D finite
differences on a fine grid across slit B's middle plane, an independent method from F2's sinc-DVR); optionally the
world's own Bohm run (``--bohm``).

Usage (Docker, the repository snapshot at /lf):  python -I check_r12_bench.py [--geometry small|preset]
          [--runs NAME,...|modes] [--bohm | --bohm-only PRESET] [--ab FLUX] [--set KEY=VALUE] [--no-spectral] --out FILE.json
"""
import argparse
import json
import math
import os
import sys
import time

sys.path[:0] = [p for p in os.environ.get("PYTHONPATH", "").split(":") if p]
sys.path.insert(0, "/lf/visualizations/tests")

import numpy as np  # noqa: E402

from harness import Harness  # noqa: E402
from lfphys.core.quantum import schrodinger_nd as S  # noqa: E402
from r12_double_slit_2d.engine import apparatus as AP  # noqa: E402

V_ID = "r12_double_slit_2d"
SMALL = {"a": 1.5, "d": 4.0, "w": 1.0, "L": 12.0, "sigma_x": 3.0, "sigma_z": 2.0, "grid": "coarse", "n_bohm": 300,
         "n_tracks": 20}
PRESET = {}  # the presets' geometry (the schema's defaults: a 2, d 8, w 2, L 50, sigma_x 8, sigma_z 5, lambda/6)
YP, YM = np.array([1, 1j]) / math.sqrt(2), np.array([1, -1j]) / math.sqrt(2)  # sigma_y eigenvectors (+1, -1)


class Bench:
    def __init__(self, params, preset="mark180"):
        self.h = Harness(V_ID, preset, params)
        s = self.s = self.h.sim
        self.g, self.geo, self.dt = s.g, s.geo, s.dt
        H = s.prop.H
        self.V, self.W, self.b = np.asarray(H.V), np.asarray(H.W), np.asarray(H.b)
        self.V0 = float(s.live["V0"]) * AP.E0
        self.phi = s._packet(H, self.g)[0]
        self.i0 = int(np.argmin(np.abs(self.g.axes[0])))
        assert abs(self.g.axes[0][self.i0]) < 1e-12
        z = self.g.axes[1]
        self.m = (z > 0.5 * self.geo.w) & (z < s.zL)
        self.iL = s.iL
        self.iM = int(np.argmin(np.abs(z - (0.5 * self.geo.w + 5 * self.geo.edge + 0.5))))
        self.t_test = (self.geo.L - self.geo.z_src) / AP.V0_SPEED
        self.t_full = s.t_end_est
        self.fB = np.asarray(self.geo.slit_channel(self.g, 1))
        self.fA = np.asarray(self.geo.slit_channel(self.g, 0))
        self.b0 = {th: s.mark_cal.coupling(math.radians(th)) for th in (90.0, 180.0)}

    def plate(self, open_slits):
        return self.V0 * np.asarray(self.geo.plate(self.g, open_slits))

    def prop(self, V, b=None):
        return S.SplitOperator(S.Hamiltonian(self.g, V=V, W=self.W, b=b), self.dt, force_cpu=True, why="review")

    spectral = True

    def evolve(self, comps, spin_axis=None):
        """comps: list of (psi0, propagator), components orthogonal in the internal space (their BST currents add).
        spin_axis: for a single spinor component, also Holland's term. Returns the measures at both horizons."""
        g, i0, m, dz, dt = self.g, self.i0, self.m, self.g.d[1], self.dt
        kx = g.k[0][:, None]
        psis = [pr.put(p0) for p0, pr in comps]
        n_test, n_full = int(round(self.t_test / dt)), int(round(self.t_full / dt))
        acc = dict(C_fd=0.0, C_sp=0.0, N=0.0, C_H=0.0, Lr=0.0, Rl=0.0)
        P = np.zeros(g.shape[0])
        out = {}
        for n in range(1, n_full + 1):
            jfd = np.zeros(g.shape[1])
            jsp = np.zeros(g.shape[1])
            sy = None
            for k, (p0, pr) in enumerate(comps):
                psi = psis[k] = pr.step(psis[k], 1)
                jfd += g.flux(psi, 0, i0)
                P += g.flux(psi, 1, self.iL) * dt
                if self.spectral:
                    c = psi if psi.ndim == 3 else psi[None]
                    dc = np.fft.ifft(1j * kx[None] * np.fft.fft(c, axis=1), axis=1)[:, i0, :]
                    jsp += np.imag(np.sum(np.conj(c[:, i0, :]) * dc, axis=0))
                if spin_axis is not None and psi.ndim == 3:
                    sy = S.spin_density(psi[:, i0, :])[1]
            acc["C_fd"] += float(np.sum(np.abs(jfd[m]))) * dz * dt
            acc["C_sp"] += float(np.sum(np.abs(jsp[m]))) * dz * dt
            acc["N"] += float(np.sum(jfd[m])) * dz * dt
            acc["Lr"] += float(np.sum(np.clip(jfd[m], 0, None))) * dz * dt
            acc["Rl"] += float(np.sum(np.clip(-jfd[m], 0, None))) * dz * dt
            if sy is not None:
                dsy = np.real(np.fft.ifft(1j * g.k[1] * np.fft.fft(sy)))
                acc["C_H"] += float(np.sum(np.abs(jfd[m] - 0.5 * dsy[m]))) * dz * dt
            if n == n_test:
                out["at_t_test"] = dict(acc)
        out["at_t_full"] = dict(acc)
        out["V_F"] = self.visibility(P)
        out["P_screen"] = float(np.sum(P) * g.d[0])
        out["norm_left"] = float(sum(pr.norm(p) for p, (_, pr) in zip(psis, comps)))
        return out

    def visibility(self, P):
        xs = self.g.axes[0]
        on = self.s.on_screen
        Pn = np.zeros_like(P)
        Pn[on] = P[on] / np.trapezoid(P[on], xs[on])
        return float(AP.fringes(xs, Pn, (self.geo.L - 0.5 * self.geo.w) / self.geo.d)[0])

    def transmitted(self, V):
        """Probability through the plane z_M (r12's mark plane behind the plate), all x, until the end estimate."""
        pr = self.prop(V)
        psi = pr.put(self.phi)
        T = 0.0
        for _ in range(int(round(self.t_full / self.dt))):
            psi = pr.step(psi, 1)
            T += float(np.sum(self.g.flux(psi, 1, self.iM))) * self.g.d[0] * self.dt
        return T

    def channel_modes(self, sign, theta=180.0, h=0.005, n=6):
        """Transverse levels E_perp/E0 of slit B's channel in the plate's middle plane z = 0: 1-D second-order finite
        differences (Richardson-extrapolated from h and h/2) of -1/2 d^2/dx^2 + V(x, 0) + sign b0 f_B(x, 0) on
        x in [d/2 - a/2 - 0.45 (d - a), d/2 + a/2 + 0.45 (d - a)] with hard walls (the wall V0 is high; the levels below E0 are far from the
        box edges)."""
        geo = self.geo
        c = geo.centers[1]
        half = 0.5 * geo.a + 0.45 * (geo.d - geo.a)  # inside the wall between the slits: slit A stays outside the box
        res = []
        for hh in (h, h / 2):
            nx = int(round(2 * half / hh)) + 1
            g1 = S.Grid((nx, 3), (hh, hh), center=(c, 0.0))
            row = 1
            V = self.V0 * np.asarray(geo.plate(g1, (True, True)))[:, row]
            f = np.asarray(geo.slit_channel(g1, 1))[:, row]
            U = V + sign * self.b0[theta] * f
            main = 1.0 / hh ** 2 + U
            off = -0.5 / hh ** 2 * np.ones(nx - 1)
            Hm = np.diag(main) + np.diag(off, 1) + np.diag(off, -1)
            res.append(np.linalg.eigvalsh(Hm)[:n] / AP.E0)
        return list((4 * res[1] - res[0]) / 3)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--geometry", choices=["small", "preset"], default="small")
    ap.add_argument("--runs", default="all", help="comma-separated run names, 'all', 'modes' (only the channel modes) or 'none'")
    ap.add_argument("--bohm", action="store_true", help="also the world's own mark180 and observer runs, 600 Bohm")
    ap.add_argument("--bohm-only", default=None, help="the world's own run of this one preset (600 Bohm), as --bohm")
    ap.add_argument("--ab", type=float, default=None, help="also the world's own 'ab' run at this flux (Phi/Phi0), 600 Bohm")
    ap.add_argument("--set", action="append", default=[], help="override a world parameter, e.g. --set w=4")
    ap.add_argument("--no-spectral", action="store_true", help="skip the spectral x-derivative (C_sp reads 0)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    params = dict(SMALL if a.geometry == "small" else PRESET)
    for kv in a.set:
        k, v = kv.split("=", 1)
        params[k] = float(v)
    bn = Bench(params)
    bn.spectral = not a.no_spectral
    g, phi, V = bn.g, bn.phi, bn.V
    X, _ = g.mesh()
    f = np.broadcast_to(0.5 * (1 + np.tanh(X / bn.geo.edge)), g.shape)
    zero_b = np.zeros_like(bn.b)
    b90 = np.zeros_like(bn.b)
    b90[1] = bn.b0[90.0] * bn.fB
    sym = np.zeros_like(bn.b)
    sym[1] = bn.b0[90.0] * (bn.fB - bn.fA)
    up = np.stack([phi, np.zeros_like(phi)])
    VA, VB = bn.plate((True, False)), bn.plate((False, True))   # slit B closed / slit A closed
    b0 = bn.b0[180.0]
    runs = {
        "unmarked": lambda: bn.evolve([(phi, bn.prop(V))]),
        "r12_mark180": lambda: bn.evolve([(up, bn.prop(V, bn.b))], spin_axis="y"),
        "r12_mark180_sigma_y_pair": lambda: bn.evolve([(phi / math.sqrt(2), bn.prop(V + b0 * bn.fB)),
                                                       (phi / math.sqrt(2), bn.prop(V - b0 * bn.fB))]),
        "r12_mark90": lambda: bn.evolve([(up, bn.prop(V, b90))], spin_axis="y"),
        "ideal180_half_packet": lambda: bn.evolve(
            [(np.stack([np.cos(0.5 * math.pi * f) * phi, np.sin(0.5 * math.pi * f) * phi]), bn.prop(V, zero_b))],
            spin_axis="y"),
        "ideal90_half_packet": lambda: bn.evolve(
            [(np.stack([np.cos(0.25 * math.pi * f) * phi, np.sin(0.25 * math.pi * f) * phi]), bn.prop(V, zero_b))],
            spin_axis="y"),
        "ideal_one_slit_pair": lambda: bn.evolve([(phi / math.sqrt(2), bn.prop(VA)), (phi / math.sqrt(2), bn.prop(VB))]),
        "symmetric_field_180": lambda: bn.evolve([(up, bn.prop(V, sym))], spin_axis="y"),
        "scalar_barrier_B": lambda: bn.evolve([(phi, bn.prop(V + b0 * bn.fB))]),
        "scalar_well_B": lambda: bn.evolve([(phi, bn.prop(V - b0 * bn.fB))]),
    }
    names = list(runs) if a.runs == "all" else ([] if a.runs in ("modes", "none") else a.runs.split(","))
    out = {"geometry": a.geometry, "grid": list(g.shape), "h": float(g.d[0]), "dt": bn.dt, "t_test": bn.t_test,
           "t_full": bn.t_full, "b0_over_E0": {str(k): v / AP.E0 for k, v in bn.b0.items()}, "runs": {}}
    for name in names:
        t0 = time.time()
        r = runs[name]()
        r["seconds"] = round(time.time() - t0, 1)
        out["runs"][name] = r
        tt, tf = r["at_t_test"], r["at_t_full"]
        print(f"{name}: C(t_test) fd {tt['C_fd']:.4e} sp {tt['C_sp']:.4e} | C(full) fd {tf['C_fd']:.4e} "
              f"sp {tf['C_sp']:.4e} N {tf['N']:+.3e} (L->R {tf['Lr']:.3e}, R->L {tf['Rl']:.3e}) C_H {tf['C_H']:.4e} "
              f"V_F {r['V_F']:.4f} screen {r['P_screen']:.4f} left {r['norm_left']:.1e} [{r['seconds']} s]", flush=True)
    if a.runs in ("all", "modes"):
        modes = {lab: bn.channel_modes(sg) for lab, sg in (("unmarked", 0), ("barrier +b0", +1), ("well -b0", -1))}
        out["channel_modes_E_perp_over_E0"] = modes
        for lab, ev in modes.items():
            print(f"channel modes (slit B, z = 0, 180 deg) {lab}: " + ", ".join(f"{e:.3f}" for e in ev), flush=True)
    if a.runs == "all":
        P0, Pp, Pm = bn.transmitted(VB), bn.transmitted(VB + b0 * bn.fB), bn.transmitted(VB - b0 * bn.fB)
        out["slit_B_alone"] = {"P0": P0, "P+/P0 (barrier)": Pp / P0, "P-/P0 (well)": Pm / P0}
        print(f"slit B alone (A closed), through z_M: P0 {P0:.5f}, P+/P0 {Pp / P0:.4f}, P-/P0 {Pm / P0:.4f}", flush=True)
    if a.bohm or a.bohm_only:
        sys.path.insert(0, "/lf/visualizations/r12_double_slit_2d/tests")
        from test_r12_double_slit_2d import run_out  # noqa: E402  (the world's tests' own driver)
        for pre in ((a.bohm_only,) if a.bohm_only else ("mark180", "observer")):
            t0 = time.time()
            h = run_out(Harness(V_ID, pre, {**params, "n_bohm": 600}))
            s = h.sim
            cr = s.crossed_axis
            res = {"crossed": int(cr.sum()), "from_A": int(np.sum(cr & (s.slit == 1))),
                   "from_B": int(np.sum(cr & (s.slit == 2))), "through_slits": int(np.sum(s.slit > 0)),
                   "visibility_check": h.checks()["visibility"]["value"], "seconds": round(time.time() - t0, 1)}
            out[f"bohm_{pre}_600_seed1"] = res
            print(f"world's {pre} run, 600 Bohm, seed 1: {res}", flush=True)
    if a.ab is not None:
        sys.path.insert(0, "/lf/visualizations/r12_double_slit_2d/tests")
        from test_r12_double_slit_2d import run_out  # noqa: E402
        for fl in (a.ab,):
            t0 = time.time()
            h = run_out(Harness(V_ID, "ab", {**params, "n_bohm": 600, "flux": fl}))
            s = h.sim
            cr = s.crossed_axis
            ck = h.checks()
            res = {"crossed": int(cr.sum()), "from_A": int(np.sum(cr & (s.slit == 1))),
                   "from_B": int(np.sum(cr & (s.slit == 2))), "through_slits": int(np.sum(s.slit > 0)),
                   "checks": sorted(ck), "seconds": round(time.time() - t0, 1)}
            out[f"bohm_ab_flux_{fl}_600_seed1"] = res
            print(f"world's 'ab' run, flux {fl}, 600 Bohm, seed 1: {res}", flush=True)
    json.dump(out, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
