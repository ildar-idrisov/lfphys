# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""R-W31: S31's numbers computed without any lfphys import and without the engine's formulas.

The magnet is a pair of charged discs (an axial cylinder: sigma_m = +-Br on its faces) or a side charged Br cos(phi) (the
diametric one). The flux of one magnetic charge q through a loop is the line integral of the monopole potential with its
Dirac string laid back through the magnet (the two faces' strings cancel beyond it, what is left inside is the flux of
mu0 M), so no elliptic integral, no surface current and no A_phi enters. The wall's drag takes B_r of a charged ring
(elliptic integrals of the electrostatic ring) summed over the faces. The motions are integrated here.

Inputs taken from the world: sizes, masses, B_r, conductivities, the winding's section (p, t of LD_WINDING: an assumption
of EX4, given below as the header prints it). usage: indep.py --out indep.json [--ring]"""
import argparse
import json
import math

import numpy as np
from scipy.integrate import solve_ivp
from scipy.interpolate import CubicSpline, RectBivariateSpline
from scipy.special import ellipe, ellipk

BR = 1.30
G = 9.81571
MU0 = 4e-7 * math.pi
gl = np.polynomial.legendre.leggauss


def disc(a, nr=8, na=16):
    x, w = gl(nr)
    r = a * (x + 1) / 2
    ph = 2 * np.pi * (np.arange(na) + 0.5) / na
    R, P = np.meshgrid(r, ph, indexing="ij")
    W = np.repeat((w * a / 2 * r)[:, None], na, 1) * 2 * np.pi / na
    return np.column_stack([(R * np.cos(P)).ravel(), (R * np.sin(P)).ravel()]), W.ravel()


def basis(m):
    m = np.asarray(m, float) / np.linalg.norm(m)
    h = np.array([0, 1.0, 0]) if abs(m[1]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(h, m); u /= np.linalg.norm(u)
    return u, np.cross(m, u), m


def axial_charges(d, l, centre, axis, nr=8, na=16):
    u, v, m = basis(axis)
    xy, w = disc(d / 2, nr, na)
    f = np.asarray(centre, float) + xy[:, :1] * u + xy[:, 1:] * v
    return np.vstack([f + m * l / 2, f - m * l / 2]), np.concatenate([BR * w, -BR * w]), -m


def flux(Q, q, s, P, D):
    """Sum over charges and path points of A.dl; P, D (..., 3)."""
    p = P.reshape(-1, 3); d = D.reshape(-1, 3)
    out = np.zeros(len(p))
    for k in range(0, len(p), 4000):
        R = p[k:k + 4000, None, :] - Q[None]
        n = np.sqrt((R ** 2).sum(-1))
        cr = np.cross(R, s)                                        # R x s
        A = (q / (4 * np.pi))[None, :, None] * cr / (n * (n - R @ s))[..., None]
        out[k:k + 4000] = (A.sum(1) * d[k:k + 4000]).sum(-1)
    return out.reshape(P.shape[:-1])


def wound_path(p, d, n=14, nc=6):
    """A turn wound at the depth d on a square former of half-side p: straight sides at p + d, corners of radius d."""
    x, w = gl(n)
    xc, wc = gl(nc)
    P, D = [], []
    for k in range(4):
        c, s = math.cos(k * math.pi / 2), math.sin(k * math.pi / 2)
        Rm = np.array([[c, -s], [s, c]])
        side = np.column_stack([np.full(n, p + d), p * x]); ds = np.column_stack([np.zeros(n), p * w])
        th = (xc + 1) * math.pi / 4
        cor = np.column_stack([p + d * np.cos(th), p + d * np.sin(th)])
        dc = np.column_stack([-np.sin(th), np.cos(th)]) * (d * wc * math.pi / 4)[:, None]
        P += [side @ Rm.T, cor @ Rm.T]; D += [ds @ Rm.T, dc @ Rm.T]
    return np.vstack(P), np.vstack(D)


def coil_paths(p, t, length, nt=6, nz=14):
    xt, wt = gl(nt); xz, wz = gl(nz)
    P, D, W = [], [], []
    for a, wa in zip(t * (xt + 1) / 2, wt / 2):
        pp, dd = wound_path(p, a)
        for z, wb in zip(length * xz / 2, wz / 2):
            P.append(np.column_stack([pp, np.full(len(pp), z)])); D.append(np.column_stack([dd, np.zeros(len(dd))]))
            W.append(wa * wb)
    return np.array(P), np.array(D), np.array(W)


COILS = {}


def psi_axial(N, C, z, d=0.015, l=0.030):
    P, D, W = C
    Q, q, s = axial_charges(d, l, (0, 0, z), (0, 0, 1))
    return N * float((flux(Q, q, s, P, D).sum(-1) * W).sum())


def ring_field(r, z, a):
    """B_r at (r, z) of a unit magnetic charge spread on a circle of radius a (z = 0)."""
    al2 = (r - a) ** 2 + z ** 2; be2 = (r + a) ** 2 + z ** 2
    m = 1 - al2 / be2
    return (ellipk(m) - (a * a - r * r + z * z) / al2 * ellipe(m)) / (4 * np.pi) / (np.pi * r * np.sqrt(be2))


def wall_K(d, l, r1, r2, zlo=-0.4, zhi=0.4, nz=6000, nr=24, na=60):
    """integral of 2 pi r B_r^2 over the wall / 1 (per sigma), the magnet's centre at 0."""
    a = d / 2
    x, w = gl(na)                    # graded to the rim: r' = a (1 - u^2)
    u = (x + 1) / 2
    rs = a * (1 - u ** 2); wr = w / 2 * 2 * a * u * 2 * np.pi * rs
    xr, wrr = gl(nr); r = (r2 - r1) / 2 * xr + (r1 + r2) / 2
    # Gauss panels along z, refined at the faces
    cuts = np.unique(np.clip(np.concatenate([[zlo, zhi], *[c + s * np.geomspace(2e-4, 0.4, 22) for c in (-l / 2, l / 2) for s in (-1, 1)], [-l / 2, l / 2]]), zlo, zhi))
    xz, wz = gl(16); K = 0.0
    for z0, z1 in zip(cuts[:-1], cuts[1:]):
        if z1 - z0 < 1e-12:
            continue
        z = (z1 - z0) / 2 * xz + (z0 + z1) / 2
        R, Z = np.meshgrid(r, z, indexing="ij")
        B = sum(BR * wq * (ring_field(R, Z - l / 2, rq) - ring_field(R, Z + l / 2, rq)) for rq, wq in zip(rs, wr))
        K += (2 * np.pi * R * B ** 2 * (wrr * (r2 - r1) / 2)[:, None] * (wz * (z1 - z0) / 2)[None]).sum()
    return K


def mutual(a, b, z):
    m = 4 * a * b / ((a + b) ** 2 + z ** 2)
    k = np.sqrt(m)
    return MU0 * np.sqrt(a * b) * ((2 / k - k) * ellipk(m) - 2 / k * ellipe(m))


def ring_L(a, width, wall, n=400):
    """Mean mutual inductance of the ring's filaments (strip: the wall's thickness by its GMD in the diagonal term)."""
    z = (np.arange(n) + 0.5) * width / n
    dz = np.abs(z[:, None] - z[None])
    h = width / n
    g = 0.2235 * (h + wall)                           # self term of a small rectangle; negligible weight 1/n
    sep = np.where(dz < h / 2, g, np.sqrt(dz ** 2 + (wall / 3) ** 2 * 0 + 0))
    # thin-wall correction: average over the two filaments' radii at +-wall/sqrt(12)
    r = [a - wall / math.sqrt(12), a + wall / math.sqrt(12)]
    return float(np.mean([mutual(r1, r2, np.sqrt(sep ** 2)).mean() for r1 in r for r2 in r]))


def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("--out", required=True)
    ap.add_argument("--ring", action="store_true"); ap.add_argument("--wind", required=True, help="json {coil: [p, t]} from the header")
    a = ap.parse_args()
    wind = json.load(open(a.wind)); O = {}
    spec = {"562_13": (250, 0.6, 2.2e-3), "562_14": (500, 2.5, 9e-3), "562_15": (1000, 9.5, 36e-3)}
    # flux check: the magnet deep in a big loop = Br A + closure is covered by the dipole limit
    P, D = wound_path(0.5, 0.0, 200, 4); P = np.column_stack([P, np.zeros(len(P))]); D = np.column_stack([D, np.zeros(len(D))])
    Q, q, s = axial_charges(0.015, 0.030, (0, 0, 0.0), (0, 0, 1))
    mom = BR / MU0 * math.pi * 0.0075 ** 2 * 0.030
    O["big_loop_vs_dipole"] = [float(flux(Q, q, s, P, D).sum()), MU0 * mom * 2 * math.sqrt(2) / (math.pi * 1.0)]
    z = np.linspace(-0.25, 0.25, 501)
    tau = 0.1 / math.log(5)
    for c, (N, R, L) in spec.items():
        C = coil_paths(*wind[c], 0.07); COILS[c] = C
        h = np.array([psi_axial(N, C, x) for x in z[:251]]); psi = np.concatenate([h, h[-2::-1]])
        S = CubicSpline(z, psi); dS = S.derivative()
        zz = np.linspace(-0.25, 0.25, 50001); dd = dS(zz)
        o = O[c] = {"psi0": float(psi[250]), "dpsi_max": float(dd.max()), "z_at": float(zz[dd.argmax()]),
                    "lobe": float(S(0) - S(-0.25))}
        for v in (0.1, 0.3, 1.0):
            t = np.linspace(0, 0.5 / v, 200001); e = -dS(-0.25 + v * t) * v
            for name, Rm, Lx in (("open", 5e6, 0.0), ("closed", 1.8, L), ("short", 0.0, L)):
                Rt = R + Rm
                if Lx:
                    A = -Rt / Lx; dt = t[1] - t[0]; ex = math.exp(A * dt); i = np.zeros(len(t))
                    em = (e[1:] + e[:-1]) / 2
                    for k in range(len(em)):
                        i[k + 1] = i[k] * ex + em[k] / Rt * (1 - ex)
                else:
                    i = e / Rt
                y = i * Rm if name == "open" else i
                dt = t[1] - t[0]; ex = math.exp(-dt / tau); disp = np.zeros(len(t)); ym = (y[1:] + y[:-1]) / 2
                for k in range(len(ym)):
                    disp[k + 1] = disp[k] * ex + ym[k] * (1 - ex)
                F = i * dS(-0.25 + v * t)
                o[f"{name}_{v}"] = {"peak": float(np.abs(y).max()), "ymin": float(y.min()), "ymax": float(y.max()), "disp_share": float(np.abs(disp).max() / np.abs(y).max()),
                                    "disp_max": float(disp.max()), "disp_min": float(disp.min()),
                                    "F": float(np.abs(F).max()), "W_hand": float(-(F * v).sum() * dt), "heat": float((Rt * i ** 2).sum() * dt),
                                    "area+": float(np.clip(y, 0, None).sum() * dt), "area-": float(np.clip(y, None, 0).sum() * dt),
                                    "argmin_before_max": bool(y.argmin() < y.argmax())}
        for h0 in (0.05, 0.10, 0.15, 0.20, 0.25):
            for name, Rt, Lx in (("open", R + 5e6, 0.0), ("closed", R + 1.8, L)):
                m = 39.761e-3; sg = -1.0          # the north pole down: Psi -> -Psi
                def rhs(t, y):
                    zc, v = y[0], y[1]; dp = sg * float(dS(max(min(zc, 0.25), -0.25)))
                    i = y[2] if Lx else -dp * v / Rt
                    return [v, -G + i * dp / m] + ([(-dp * v - Rt * i) / Lx] if Lx else [0.0])
                ev = lambda t, y: y[0] + 0.25
                ev.terminal = True
                r = solve_ivp(rhs, (0, 1), [h0, 0, 0], rtol=1e-10, atol=1e-13, events=ev, max_step=2e-4)
                e = -sg * dS(r.y[0]) * r.y[1]; k = int(np.argmin(np.abs(r.y[0])))
                vc = float(np.interp(0, -r.y[0], r.y[1])); i = r.y[2] if Lx else e / Rt
                o[f"drop_{h0}_{name}"] = {"emf_max": float(e.max()), "emf_min": float(e.min()), "ratio": float(-e.min() / e.max()), "v_centre": vc, "i_max": float(np.abs(i).max()),
                                          "area+": float(np.trapezoid(np.clip(e, 0, None), r.t)), "area-": float(np.trapezoid(np.clip(e, None, 0), r.t)), "t_land": float(r.t[-1]), "v_land": float(r.y[1][-1])}
    # the diametric magnet spinning about its own axis (y): side charge Br cos(phi)
    rad, ln = 0.00635, 0.0254; ctr = 0.035 + 0.010 + rad
    nph, ny = 64, 24; ph = 2 * np.pi * (np.arange(nph) + 0.5) / nph; xy, wy = gl(ny); yy = xy * ln / 2
    PH, YY = np.meshgrid(ph, yy, indexing="ij"); WW = np.repeat((wy * ln / 2)[None], nph, 0) * rad * 2 * np.pi / nph
    for c in ("562_13", "562_15"):
        N, R, L = spec[c]; P, D, W = COILS[c]
        for th in (0.0, 0.7):
            # charge Br cos(phi - th), phi from +z to +x; the loop lies outside the magnet: strings along +z, away from the coil
            Q = np.column_stack([(rad * np.sin(PH)).ravel(), YY.ravel(), ctr + (rad * np.cos(PH)).ravel()])
            q = (BR * np.cos(PH - th) * WW).ravel()
            O.setdefault("gen_" + c, {})[f"psi_{th}"] = N * float((flux(Q, q, np.array([0, 0, 1.0]), P, D).sum(-1) * W).sum())
        g = O["gen_" + c]; p0 = abs(g["psi_0.0"]); g["cos_ratio"] = g["psi_0.7"] / g["psi_0.0"] / math.cos(0.7)
        for f in (5, 10, 20):
            w = 2 * math.pi * f
            g[f"emf_{f}"] = p0 * w
            for nme, Rl in (("short", 0.03), ("r10", 11.8)):
                I = p0 * w / abs(R + Rl + 1j * w * L); g[f"{nme}_{f}"] = {"I": I, "rms": I / math.sqrt(2), "P": (R + Rl) * I * I / 2, "torque": (R + Rl) * I * I / 2 / w}
    # the tubes
    for key, (d, l, r1, r2, m, sigs) in {"d12/cu10": (.012, .012, .0065, .0075, 10.179e-3, (43e6, 46e6, 49.3e6)), "d10/cu10": (.010, .020, .0065, .0075, 11.781e-3, (43e6, 46e6, 49.3e6)),
                                        "d10/cu15": (.010, .020, .0060, .0075, 11.781e-3, (46e6,)), "d12/al10": (.012, .012, .0065, .0075, 10.179e-3, (31e6, 31.25e6, 38e6)),
                                        "d10/al10": (.010, .020, .0065, .0075, 11.781e-3, (31.25e6,))}.items():
        K1 = wall_K(d, l, r1, r2); mom = BR / MU0 * math.pi * (d / 2) ** 2 * l
        Kd = 45 * MU0 ** 2 * mom ** 2 * (r1 ** -3 - r2 ** -3) / 3072
        o = O[key] = {"K/sigma": K1, "v_cm_s": {s: 100 * m * G / (K1 * s) for s in sigs}, "dipole_over": K1 and Kd / K1}
        s0 = sigs[len(sigs) // 2]
        dz = np.linspace(-0.12, 0.12, 241); prof = np.array([wall_K(d, l, r1, r2, zlo=-x, zhi=0.4) for x in dz]) / K1
        fS = CubicSpline(dz, prof); f = lambda x: float(fS(min(max(x, -0.12), 0.12)))
        def rhs(t, y):
            return [y[1], -G - K1 * s0 * (f(y[0]) + f(1.0 - y[0]) - 1) * y[1] / m]
        ev = lambda t, y: y[0] - l / 2; ev.terminal = True
        ev2 = lambda t, y: y[0] - l / 2 - 1.0
        r = solve_ivp(rhs, (0, 40), [1.02, 0], rtol=1e-9, atol=1e-12, events=[ev, ev2], max_step=0.01, method="LSODA")
        ins = r.y[0] <= 1.0
        o.update({"gate": float(r.t_events[0][0] - r.t_events[1][0]), "vmax_in": float(np.abs(r.y[1][ins]).max()), "Rm_entry": float(MU0 * s0 * np.abs(r.y[1][ins]).max() * (r2 - r1)), "Rm_term": float(MU0 * s0 * m * G / (K1 * s0) * (r2 - r1))})
    for nm, l in (("d12", .012), ("d10", .020)):
        s0 = 1.02 - l / 2; O[nm + "/pmma"] = math.sqrt(2 * s0 / G) - math.sqrt(2 * (s0 - 1) / G)
    # the ring
    ar, wd, wl = 0.027, 0.017, 0.001
    O["ring"] = {"R": 2 * math.pi * ar / (34.5e6 * wd * wl), "L_filaments": ring_L(ar, wd, wl)}
    if a.ring:
        O["ring"].update(ring_runs(O["ring"]))
    json.dump(O, open(a.out, "w"), indent=1)


def ring_runs(rg):
    ar, wd, wl, arm = 0.027, 0.017, 0.001, 0.1075
    al = np.linspace(-0.45, 0.6, 43); ys = np.linspace(-0.16, 0.012, 87)
    nph = 48; th = 2 * np.pi * (np.arange(nph) + 0.5) / nph; xz, wz = gl(6)
    Phi = np.full((len(al), len(ys)), np.nan)
    for ia, A in enumerate(al):
        er = np.array([math.cos(A), math.sin(A), 0]); n = np.array([-math.sin(A), math.cos(A), 0]); ez = np.array([0, 0, 1.0])
        # right-handed about n: e1 x e2 = n with e1 = ez, e2 = er -> ez x er = n
        P = np.array([arm * er + ar * (np.cos(th)[:, None] * ez + np.sin(th)[:, None] * er) + wd / 2 * x * n for x in xz])
        D = np.array([ar * (-np.sin(th)[:, None] * ez + np.cos(th)[:, None] * er) * 2 * np.pi / nph for _ in xz])
        for iy, y in enumerate(ys):
            Q, q, s = axial_charges(0.015, 0.030, (arm, y, 0), (0, 1, 0), 6, 12)
            Phi[ia, iy] = (flux(Q, q, s, P, D).sum(-1) * wz / 2).sum()
    S = RectBivariateSpline(al, ys, Phi, s=0)
    rho = 2700.0; mr = rho * 2 * math.pi * ar * wd * wl; out = {"Phi_00": float(S(0, 0)[0, 0])}
    for lab, tb, armI in (("taken", 0.002, arm), ("low", 0.0015, 0.08), ("high", 0.003, arm)):
        mb = rho * 0.16 * 0.01 * tb
        I = mb * (0.16 ** 2 + 0.01 ** 2) / 12 + 2 * mr * (ar ** 2 / 2 + wd ** 2 / 12 + armI ** 2); out["I_" + lab] = I * 1e7
        for mv in ("in", "out"):
            for v in (0.2, 1.0):
                y0, sg = (-0.15, 1) if mv == "in" else (0.0, -1); T1 = 0.15 / v
                def rhs(t, y, moving):
                    ym = y0 + sg * v * min(t, T1); vm = sg * v if moving else 0.0
                    pa = float(S(y[0], ym, dx=1)[0, 0]); py = float(S(y[0], ym, dy=1)[0, 0])
                    return [y[1], y[2] * pa / I, (-pa * y[1] - py * vm - rg["R"] * y[2]) / rg["L_filaments"], -y[2] * py * vm, rg["R"] * y[2] ** 2]
                ev = lambda t, y, m: y[0] + 0.35
                ev.terminal = False
                e2 = lambda t, y, m: y[0] + 0.449; e2.terminal = True
                r1 = solve_ivp(rhs, (0, T1), [0] * 5, args=(True,), rtol=1e-8, atol=1e-12, max_step=1e-3, events=[ev, e2], method="LSODA")
                r2 = solve_ivp(rhs, (T1, T1 + 2), r1.y[:, -1], args=(False,), rtol=1e-8, atol=1e-12, max_step=5e-3, events=[ev, e2], method="LSODA")
                w = np.concatenate([r1.y, r2.y], 1); t = np.concatenate([r1.t, r2.t]); k = int(np.abs(w[0]).argmax())
                te = [float(x) for x in np.concatenate([r1.t_events[0], r2.t_events[0]])]
                out[f"{lab}_{mv}_{v}"] = {"alpha_stop_deg": math.degrees(r1.y[0, -1]), "alpha_end_deg": math.degrees(w[0, -1]), "alpha_max_deg": math.degrees(w[0, k]), "i_max": float(np.abs(w[2]).max()),
                                          "omega_end": float(w[1, -1]), "omega_max": float(np.abs(w[1]).max()), "Ek_max_uJ": 5e5 * I * float((w[1] ** 2).max()), "W_hand_uJ": 1e6 * float(w[3, -1]), "heat_uJ": 1e6 * float(w[4, -1]), "t_-0.35": te[:1], "t_end": float(t[-1])}
    return out


if __name__ == "__main__":
    main()
