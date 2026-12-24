# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-IND: independent second methods for core.em.induction (written by the reviewer, not the author's formulas).

Method M1 (flux): the magnet as magnetic surface charges sigma_m = M.n (charge model, not the current sheet); the flux
of H through a plane square turn from each point charge q is q*Omega/(4 pi) with Omega the signed solid angle of the
rectangle (closed form, arctan); B-flux = mu0 * (H-flux + M_z * area of the magnet's section inside the turn).
No elliptic integrals, no vector potential, no Biot-Savart.

Method M2 (eddy drag): Fourier-Bessel. For r > a the sheet's A_phi(r, k) = (mu0 Ks a / pi) I1(ka) K1(kr) * 2 sin(kh/2)/k
(cosine transform), so B_r(z) = int_0^inf g(k) sin(kz) dk, g = (2 mu0 Ks a/pi) I1(ka) K1(kr) sin(kh/2), and by Parseval
int B_r^2 dz = pi int_0^inf g^2 dk. K = sigma int 2 pi r (...) dr.

usage: python3 indep.py [--part NAME ...] [--out FILE]
"""
import argparse
import json
import math
import sys
import time

import numpy as np
from scipy import constants as sc
from scipy import integrate, special

MU0 = sc.mu_0
OUT = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    OUT.append(s)


# ---------------------------------------------------------------------------------------------- M1: charge model
def omega_rect(x0, y0, d, p):
    """Signed solid angle of the square [-p, p]^2 in the plane at signed height d above the points (x0, y0)."""
    tot = 0.0
    for sx in (1, -1):
        for sy in (1, -1):
            x = sx * p - x0
            y = sy * p - y0
            tot = tot + sx * sy * np.arctan(x * y / (d * np.sqrt(x * x + y * y + d * d)))
    return tot


def gl(n, a, b):
    x, w = np.polynomial.legendre.leggauss(n)
    return 0.5 * (a + b) + 0.5 * (b - a) * x, 0.5 * (b - a) * w


def basis(e):
    e = np.asarray(e, float) / np.linalg.norm(e)
    ref = np.array([1.0, 0, 0]) if abs(e[0]) < 0.9 else np.array([0, 1.0, 0])
    u = ref - (ref @ e) * e
    u /= np.linalg.norm(u)
    return u, np.cross(e, u), e


def charges_axial(a, h, Br, centre, axis, nr=40, nphi=128):
    """Point charges (positions (n,3), q (n,)) of an axially magnetised cylinder: faces sigma = +-M."""
    M = Br / MU0
    u, w, e = basis(axis)
    rr, wr = gl(nr, 0.0, a)
    ph = 2 * math.pi * np.arange(nphi) / nphi
    R, PH = np.meshgrid(rr, ph, indexing="ij")
    W = (wr * rr)[:, None] * np.full(nphi, 2 * math.pi / nphi)[None, :]
    loc = R[..., None] * (np.cos(PH)[..., None] * u + np.sin(PH)[..., None] * w)
    c = np.asarray(centre, float)
    P, Q = [], []
    for s in (1, -1):
        P.append((c + s * 0.5 * h * e + loc).reshape(-1, 3))
        Q.append((s * M * W).ravel())
    return np.concatenate(P), np.concatenate(Q)


def charges_diametric(a, h, Br, centre, cyl_axis, m_dir, ns=48, nphi=128):
    """A diametrically magnetised cylinder (geometric axis cyl_axis, M along m_dir normal to it): side charges M.n."""
    M = Br / MU0
    e = np.asarray(cyl_axis, float) / np.linalg.norm(cyl_axis)
    md = np.asarray(m_dir, float) / np.linalg.norm(m_dir)
    u = md - (md @ e) * e
    u /= np.linalg.norm(u)
    w = np.cross(e, u)
    ss, ws = gl(ns, -h / 2, h / 2)
    ph = 2 * math.pi * np.arange(nphi) / nphi
    S, PH = np.meshgrid(ss, ph, indexing="ij")
    n = np.cos(PH)[..., None] * u + np.sin(PH)[..., None] * w
    pos = np.asarray(centre, float) + S[..., None] * e + a * n
    q = M * (n @ md) * (ws[:, None] * a * 2 * math.pi / nphi)
    return pos.reshape(-1, 3), q.ravel()


def winding_nodes(p0, t, length, nt=10, nz=40, centre=0.0):
    pp, wp = gl(nt, p0, p0 + t) if t > 0 else (np.array([p0]), np.array([1.0]))
    zz, wz = gl(nz, centre - length / 2, centre + length / 2)
    wp = wp / wp.sum()
    wz = wz / wz.sum()
    return [(p, z, a * b) for p, a in zip(pp, wp) for z, b in zip(zz, wz)]


def psi_charges(P, Q, nodes, N, section=None):
    """Flux linkage of a square winding (nodes from winding_nodes) from point charges; section(z) the magnet's
    M_z * area inside the turn at plane z (or None)."""
    tot = 0.0
    for p, z, wt in nodes:
        om = omega_rect(P[:, 0], P[:, 1], z - P[:, 2], p)
        phi = MU0 * (np.sum(Q * om) / (4 * math.pi) + (section(z) if section else 0.0))
        tot += wt * phi
    return N * tot


def coax_section(a, h, Br, zc):
    M = Br / MU0
    return lambda z: M * math.pi * a * a if abs(z - zc) < h / 2 else 0.0


def H_charges(P, Q, X):
    d = X[None, :] - P
    r3 = np.linalg.norm(d, axis=1) ** 3
    return np.sum(Q[:, None] * d / r3[:, None], axis=0) / (4 * math.pi)


# ---------------------------------------------------------------------------------------------- M2: Fourier-Bessel
def A_loop_fourier(a, r, z, I=1.0):
    f = lambda k: special.ive(1, k * min(a, r)) * special.kve(1, k * max(a, r)) * math.exp(-k * abs(a - r)) * math.cos(k * z)
    val = integrate.quad(f, 0, np.inf, limit=2000, epsabs=0, epsrel=1e-12)[0]
    return MU0 * I * a / math.pi * val


def A_loop_maxwell(a, r, z, I=1.0):
    m = 4 * a * r / ((a + r) ** 2 + z * z)
    k = math.sqrt(m)
    return MU0 * I / (math.pi * k) * math.sqrt(a / r) * ((1 - m / 2) * special.ellipk(m) - special.ellipe(m))


def K_fourier(a, h, Br, r_in, r_out, sigma, b=0.0):
    """sigma * int 2 pi r * pi int_0^inf g^2 dk dr, g = (2 mu0 Ks a/pi) I1(ka) K1(kr) sin(kh/2) (a ring magnet: minus
    the inner sheet b)."""
    Ks = Br / MU0

    def gk(k, r):
        val = a * special.ive(1, k * a) * math.exp(-k * (r - a))
        if b > 0:
            val -= b * special.ive(1, k * b) * math.exp(-k * (r - b))
        return 2 * MU0 * Ks / math.pi * val * special.kve(1, k * r) * math.sin(k * h / 2)

    def inner(r):
        scale = 1.0 / (r - a)
        brk = [0, scale, 10 * scale, 100 * scale]
        s = 0.0
        for lo, hi in zip(brk[:-1], brk[1:]):
            s += integrate.quad(lambda k: gk(k, r) ** 2, lo, hi, limit=4000, epsabs=0, epsrel=1e-11)[0]
        s += integrate.quad(lambda k: gk(k, r) ** 2, brk[-1], np.inf, limit=4000, epsabs=0, epsrel=1e-11)[0]
        return math.pi * s

    xr, wr = gl(24, r_in, r_out)
    return sigma * sum(w * 2 * math.pi * r * inner(r) for r, w in zip(xr, wr))


# ---------------------------------------------------------------------------------------------- parts
P15, T15 = 0.02290791299572914, 0.009162978572970229


def part_flux():
    from lfphys.core.em import induction as ind
    say("== M1 charge model vs engine: 562 15 (square, N 1000), magnet Ø15 × 30 Br 1.30, on the axis")
    a, h, Br = 0.0075, 0.030, 1.30
    mag = ind.Cylinder(a, h, Br)
    w = ind.Winding("square", P15, T15, 0.07, 1000)
    nodes = winding_nodes(P15, T15, 0.07, nt=12, nz=48)
    nodes2 = winding_nodes(P15, T15, 0.07, nt=16, nz=64)
    res = {}
    for zc in (0.0, 0.020, 0.036, 0.0525, 0.0668, 0.12, -0.036):
        P, Q = charges_axial(a, h, Br, (0, 0, zc), (0, 0, 1))
        sec = coax_section(a, h, Br, zc)
        mine = psi_charges(P, Q, nodes, 1000, sec)
        mine2 = psi_charges(P, Q, nodes2, 1000, sec)
        P2, Q2 = charges_axial(a, h, Br, (0, 0, zc), (0, 0, 1), nr=60, nphi=192)
        mine3 = psi_charges(P2, Q2, nodes, 1000, sec)
        eng = ind.flux_linkage(mag, w, (0, 0, zc))
        say(f"   z {1000*zc:6.1f} mm: charges {mine*1e3:.7f} mWb (winding x1.3: {mine2*1e3:.7f}, discs x1.5: "
            f"{mine3*1e3:.7f}); engine {eng*1e3:.7f}; rel diff {eng/mine-1:+.2e}")
        res[zc] = mine
    say("   dPsi/dz by Richardson of central differences on the charge model vs dlinkage_dz:")
    for zc in (0.036, -0.036, 0.0525, 0.010):
        def f(z):
            P, Q = charges_axial(a, h, Br, (0, 0, z), (0, 0, 1))
            return psi_charges(P, Q, nodes, 1000, coax_section(a, h, Br, z))
        d1 = (f(zc + 2e-4) - f(zc - 2e-4)) / 4e-4
        d2 = (f(zc + 1e-4) - f(zc - 1e-4)) / 2e-4
        d = d2 + (d2 - d1) / 3
        eng = ind.dlinkage_dz(mag, w, zc)
        say(f"   z {1000*zc:6.1f} mm: charges {d:.7f} Wb/m, engine {eng:.7f}, rel diff {eng/d-1:+.2e}")
    return res


def part_tumble():
    from lfphys.core.em import induction as ind
    say("== tumbling axially magnetised Ø15 × 30 (axis (sin t, 0, cos t)) before 562 15: charges vs engine A-path")
    a, h, Br = 0.0075, 0.030, 1.30
    mag = ind.Cylinder(a, h, Br)
    w = ind.Winding("square", P15, T15, 0.07, 1000)
    nodes = winding_nodes(P15, T15, 0.07, nt=12, nz=48)
    for zc in (0.0525, 0.0668):
        th = np.linspace(0, math.pi, 13)
        mine = []
        for t in th:
            P, Q = charges_axial(a, h, Br, (0, 0, zc), (math.sin(t), 0, math.cos(t)))
            mine.append(psi_charges(P, Q, nodes, 1000))
        mine = np.array(mine)
        eng = np.array([ind.flux_linkage(mag, w, (0, 0, zc), (math.sin(t), 0, math.cos(t))) for t in th])
        say(f"   centre {1000*zc} mm: max |engine - charges| / Psi(0) = {np.max(np.abs(eng-mine))/abs(mine[0]):.2e}; "
            f"Psi(0) {mine[0]*1e3:.5f} mWb")
        # Fourier: harmonics over a full turn from 64 samples
        tt = 2 * math.pi * np.arange(64) / 64
        vals = []
        for t in tt:
            P, Q = charges_axial(a, h, Br, (0, 0, zc), (math.sin(t), 0, math.cos(t)), nr=24, nphi=64)
            vals.append(psi_charges(P, Q, winding_nodes(P15, T15, 0.07, nt=8, nz=32), 1000))
        c = np.fft.rfft(np.array(vals)) / 64 * 2
        dps = np.max(np.abs(np.real(np.exp(1j * np.outer(np.linspace(0, 2*math.pi, 2001), np.arange(33))) @ (1j * np.arange(33) * c))))
        say(f"   harmonics c1 {c[1].real*1e3:.5f}, c3/c1 {c[3].real/c[1].real:+.4f}, c5/c1 {c[5].real/c[1].real:+.5f}; "
            f"max|dPsi/dtheta| {dps*1e3:.5f} mWb/rad = {dps/vals[0]:.4f} Psi(0); 5 rev/s amplitude {dps*2*math.pi*5*1e3:.2f} mV")


def part_diametric():
    from lfphys.core.em import induction as ind
    say("== the design's (G) device read as a diametrically magnetised Ø15 × 30 spinning about its own axis (normal to the "
        "coil's axis); the flux is Psi_zz cos(theta) exactly (by the mirror symmetry the M_y part links nothing)")
    a, h, Br = 0.0075, 0.030, 1.30
    mag = ind.Cylinder(a, h, Br)
    from lfphys.theories.models.iron_core import ld_winding
    for coil in ("562_15", "562_13"):
        wd = ld_winding(coil)
        p, t, N = wd["p"], wd["t"], wd["turns"]
        nodes = winding_nodes(p, t, 0.07, nt=12, nz=48)
        w = ind.Winding("square", p, t, 0.07, N)
        for zc in (0.0525,):
            out = {}
            for lab, ax in (("axis along x (a side)", (1, 0, 0)), ("axis along a diagonal", (1, 1, 0))):
                P, Q = charges_diametric(a, h, Br, (0, 0, zc), ax, (0, 0, 1))
                out[lab] = psi_charges(P, Q, nodes, N)
                Py, Qy = charges_diametric(a, h, Br, (0, 0, zc), ax, np.cross(ax, (0, 0, 1)))
                out[lab + " M_perp"] = psi_charges(Py, Qy, nodes, N)
            eax = ind.flux_linkage(mag, w, (0, 0, zc))
            Pa, Qa = charges_axial(a, h, Br, (0, 0, zc), (0, 0, 1))
            mine_ax = psi_charges(Pa, Qa, nodes, N)
            say(f"   {coil} (N {N}, p {p*1e3:.3f} mm, t {t*1e3:.3f} mm), centre {zc*1e3} mm: axial magnet Psi {eax*1e3:.4f} "
                f"(charges {mine_ax*1e3:.4f}) mWb; diametric: " +
                "; ".join(f"{k} {v*1e3:.4f}" for k, v in out.items()))
            for f in (5.0, 20.0):
                for k in ("axis along x (a side)", "axis along a diagonal"):
                    amp = 2 * math.pi * f * out[k]
                    from lfphys.theories.models.iron_core import LD_COILS
                    Rc, Lc = LD_COILS[coil]["R"], LD_COILS[coil]["L_air"]
                    say(f"      {f:.0f} rev/s, {k}: EMF amplitude {amp*1e3:.2f} mV (design {2*math.pi*f*eax*1e3:.2f} "
                        f"= axial Psi omega; ratio {out[k]/eax:.4f}); into a short {amp/math.hypot(Rc, 2*math.pi*f*Lc)*1e3:.2f} mA")


def part_Br():
    from lfphys.core.em import induction as ind
    say("== B_r of the cylinder: engine (end loops) vs charge model H (discs, Gauss-Legendre)")
    a, h, Br = 0.006, 0.012, 1.30
    mag = ind.Cylinder(a, h, Br)
    P, Q = charges_axial(a, h, Br, (0, 0, 0), (0, 0, 1), nr=80, nphi=256)
    for r, z in ((0.0065, 0.0), (0.0065, 0.007), (0.0075, 0.0055), (0.007, -0.02), (0.01, 0.03), (0.003, 0.009)):
        H = H_charges(P, Q, np.array([r, 0, z]))
        say(f"   (r {r*1e3}, z {z*1e3}) mm: engine {float(mag.B_r(r, z)):+.9e} T, charges {MU0*H[0]:+.9e} T")


def part_K():
    from lfphys.core.em import induction as ind
    say("== M2 Fourier-Bessel: check the loop formula vs Maxwell's elliptic form first")
    for a, r, z in ((0.01, 0.015, 0.003), (0.006, 0.0065, 0.0)):
        say(f"   loop a {a} r {r} z {z}: Fourier {A_loop_fourier(a, r, z):.12e}, Maxwell {A_loop_maxwell(a, r, z):.12e}, "
            f"engine loop_A {float(ind.loop_A(a, r, z)):.12e}")
    say("== eddy drag K/sigma: Fourier-Bessel vs engine wall_drag (quadrature of the exact B_r)")
    cases = [("Ø12x12 in 6.5-7.5", 0.006, 0.012, 1.30, 0.0065, 0.0075),
             ("Ø10x20 in 6.5-7.5", 0.005, 0.020, 1.30, 0.0065, 0.0075),
             ("Ø12x12 in 6.5-8.5", 0.006, 0.012, 1.30, 0.0065, 0.0085),
             ("Ø10x20 in 6.0-7.5", 0.005, 0.020, 1.30, 0.0060, 0.0075),
             ("MacLatchy", 0.0063, 0.0064, MU0 * 0.67 / (math.pi * 0.0063 ** 2 * 0.0064), 0.00729, 0.00796)]
    for n, B in ((1, 0.393), (2, 0.501), (3, 0.516)):
        hh = n * 0.00635
        cases.append((f"Levin n={n}", 0.00635, hh, 2 * B * math.hypot(hh, 0.00635) / hh, 0.00785, 0.00785 + 0.0019))
    out = {}
    for name, a, h, Br, ri, ro in cases:
        t0 = time.time()
        kf = K_fourier(a, h, Br, ri, ro, 1.0)
        ke = ind.wall_drag(ind.Cylinder(a, h, Br), ri, ro, 1.0)
        out[name] = (kf, ke)
        say(f"   {name}: Br {Br:.4f} T; Fourier {kf:.8e}, engine {ke:.8e}, rel diff {ke/kf-1:+.2e} ({time.time()-t0:.0f} s)")
    say("== consequences")
    for n, (_, B, vexp) in zip((1, 2, 3), ((1, 0.393, 0.074), (2, 0.501, 0.064), (3, 0.516, 0.072))):
        kf = out[f"Levin n={n}"][0]
        v57 = n * 0.006 * 9.81 / (kf / 1.75e-8)
        v43 = n * 0.006 * 9.81 / (kf * 43e6)
        sig_fit = n * 0.006 * 9.81 / (kf * vexp)
        say(f"   Levin n={n}: v(57.1 MS/m) {v57*100:.3f} cm/s, v(43) {v43*100:.3f}, measured {vexp*100}; sigma that fits "
            f"{sig_fit/1e6:.1f} MS/m")
    kf = out["MacLatchy"][0]
    say(f"   MacLatchy: v = {0.060/(kf*5.08e7)*100:.3f} cm/s (Partovi & Morris 11.9 ± 0.5, measured 12.7 ± 0.4)")
    for name, mass in (("Ø12x12 in 6.5-7.5", 10.179e-3), ("Ø10x20 in 6.5-7.5", 11.781e-3), ("Ø10x20 in 6.0-7.5", 11.781e-3)):
        kf = out[name][0]
        say(f"   {name}: terminal speed at 1.30 T: 41 MS/m {mass*9.81/(kf*41e6)*100:.3f} cm/s, 46 {mass*9.81/(kf*46e6)*100:.3f}, "
            f"58 {mass*9.81/(kf*58e6)*100:.3f}")
    # dipole closed forms by my own direct quadrature of the dipole's B_r
    m = 1.4
    f = lambda z, r: 2 * math.pi * r * (3 * MU0 * m * r * z / (4 * math.pi * (r * r + z * z) ** 2.5)) ** 2
    val = integrate.dblquad(f, 0.0065, 0.0075, -np.inf, np.inf, epsabs=0, epsrel=1e-11)[0]
    say(f"   dipole thick wall: direct {val:.10e}, closed 45mu0^2m^2(r_in^-3 - r_out^-3)/3072 "
        f"{45*MU0**2*m*m*(0.0065**-3-0.0075**-3)/3072:.10e}, engine {ind.dipole_wall_drag(m, 0.0065, 0.0075):.10e}")


def part_ring():
    from lfphys.core.em import induction as ind
    say("== ring: GMD limits")
    say(f"   square: {ind.gmd_rectangle(1, 1):.6f} (classic 0.447049)")
    for e in (1e-2, 1e-3):
        say(f"   thin strip 1 x {e}: g = {ind.gmd_rectangle(1, e):.6f} (limit e^-3/2 = {math.exp(-1.5):.6f})")
    say(f"   circle b=1: {ind.gmd_circle(1.0):.6f} (e^-1/4 {math.exp(-0.25):.6f})")
    # L of a round ring of wire b = 1 mm, a = 25 mm against a direct average of Maxwell's M over the section (my own GL)
    a, b = 0.025, 0.001
    L = ind.ring_inductance(a, ind.gmd_circle(b))
    say(f"   ring a 25 mm, wire b 1 mm: engine {L*1e9:.4f} nH; Rosa mu0 a (ln(8a/b) - 7/4) {MU0*a*(math.log(8*a/b)-1.75)*1e9:.4f} nH")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--part", nargs="*", default=["flux", "Br", "K", "ring", "diametric", "tumble"])
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    t0 = time.time()
    for p in args.part:
        globals()["part_" + p]()
    say(f"total {time.time()-t0:.0f} s")
    if args.out:
        with open(args.out, "w") as fh:
            fh.write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
