# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-GR (AB4-b, E-GR): an independent RCWA, written for this review from Maxwell's equations, compared with
``core.optics.gratings`` on the builder's benchmarks and on cases the builder did not run.

The independent solver shares no code with the engine: its own Fourier coefficients of a piecewise-constant layer, its
own slicing of the sinusoid, and a different algorithm to join the layers, the enhanced transmittance matrix (bottom-up:
the exit admittance carried up through each layer with only decaying exponentials, then the amplitudes back down),
instead of the engine's top-down scattering-matrix recursion. Same physics: s light E_y with U'' = -(E - Kx^2) U, p light
H_y with Li's rules ([eps E_x] = A^-1 [E_x], [eps E_z] = E [E_z]), exp(-i omega t).

Cases (output out/indep_rcwa.txt):
  A  Granet's metal lamellar grating (Demesy et al., ch. 5, Table 5.1): R0, R-1 and the absorbed fraction, s and p;
  B  Maystre & Popov's aluminium sinusoid (ch. 4, Table 4.4) in p light: the staircase at more orders than the builder ran;
  C  Maystre & Popov's elliptic rods (Table 4.6);
  D  a random lossy multi-layer grating, both polarisations, an asymmetric window: the largest |difference| of r, t, R, T;
  B' the engine alone on the aluminium sinusoid in p light at 401 and 601 orders;
  E  the blaze's direction: a glass sawtooth of a 2 pi phase step, d = 20 lambda, against the scalar sawtooth (m = +1).
"""

import argparse
import math
import os
import sys
import time

import numpy as np

DEG = math.pi / 180


# --- the independent solver ------------------------------------------------------------------------------------------
def fourier(steps, bg, harmonics, inverse=False):
    """c_h of f(x) on [0, 1) where f = g(bg) outside the steps [(x0, x1, n), ...] and g(n) inside; g = n^2 or 1/n^2."""
    g = (lambda n: 1 / n ** 2) if inverse else (lambda n: n ** 2)
    out = np.zeros(len(harmonics), complex)
    for i, h in enumerate(harmonics):
        if h == 0:
            v = g(bg)
            for x0, x1, n in steps:
                v += (g(n) - g(bg)) * (x1 - x0)
        else:
            v = 0j
            for x0, x1, n in steps:
                v += (g(n) - g(bg)) * (np.exp(-2j * np.pi * h * x1) - np.exp(-2j * np.pi * h * x0)) / (-2j * np.pi * h)
        out[i] = v
    return out


def toeplitz(steps, bg, N, inverse=False):
    c = fourier(steps, bg, list(range(-(N - 1), N)), inverse)
    idx = np.arange(N)
    return c[(idx[:, None] - idx[None, :]) + N - 1]


def branch(q):
    q = np.sqrt(q.astype(complex))
    bad = (q.imag < 0) | ((np.abs(q.imag) < 1e-12 * np.abs(q)) & (q.real < 0))
    return np.where(bad, -q, q)


def layer_modes(steps, bg, kx, pol):
    N = kx.size
    K = np.diag(kx)
    E = toeplitz(steps, bg, N)
    if pol == "s":
        w2, W = np.linalg.eig(E - K @ K)
        q = branch(w2)
        return W, W @ np.diag(q), q
    A = toeplitz(steps, bg, N, inverse=True)
    Ai = np.linalg.inv(A)
    Mx = Ai @ (np.eye(N) - K @ np.linalg.inv(E) @ K)
    w2, W = np.linalg.eig(Mx)
    q = branch(w2)
    return W, A @ W @ np.diag(q), q


def rcwa(layers, d, lam, nin, nout, theta, pol, lo, hi):
    """layers: [(thickness, background, steps)] from the incidence side. Returns m, R, T, r, t_H/t_E."""
    m = np.arange(lo, hi + 1)
    N = m.size
    kx = nin * math.sin(theta) + m * lam / d
    k0 = 2 * math.pi / lam
    bin_ = branch(nin ** 2 - kx ** 2 + 0j)
    bout = branch(nout ** 2 - kx ** 2 + 0j)
    if pol == "s":
        Yin, Yout = np.diag(bin_), np.diag(bout)
    else:
        Yin, Yout = np.diag(bin_ / nin ** 2), np.diag(bout / nout ** 2)
    f, g = np.eye(N, dtype=complex), Yout.astype(complex)
    saved = []
    for th, bg, steps in reversed(layers):
        W, V, q = layer_modes(steps, bg, kx, pol)
        X = np.diag(np.exp(1j * q * k0 * th))
        ab = np.linalg.solve(np.block([[W, W], [V, -V]]), np.vstack([f, g]))
        a, b = ab[:N], ab[N:]
        ai = np.linalg.inv(a)
        S = X @ b @ ai @ X
        f, g = W @ (np.eye(N) + S), V @ (np.eye(N) - S)
        saved.append((ai, X))
    delta = np.zeros(N, complex)
    delta[-lo] = 1
    sol = np.linalg.solve(np.block([[-np.eye(N), f], [Yin, g]]), np.concatenate([delta, Yin @ delta]))
    r, T = sol[:N], sol[N:]
    for ai, X in reversed(saved):
        T = ai @ X @ T
    t = T
    b0 = bin_[-lo].real
    R = np.abs(r) ** 2 * bin_.real / b0
    if pol == "s":
        Tt = np.abs(t) ** 2 * bout.real / b0
    else:
        Tt = np.abs(t) ** 2 * (bout / nout ** 2).real / (b0 / nin ** 2)
    return m, R, Tt, r, t


def sinus(depth, nr, ng, slices):
    out = []
    for k in range(slices):
        lvl = depth - (k + 0.5) * depth / slices  # mid-level of slice k from the top
        half = math.acos(2 * lvl / depth - 1) / (2 * math.pi)
        out.append((depth / slices, ng, [(0.5 - half, 0.5 + half, nr)]))  # ridge centred at 1/2 (a shift)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out",
                                                  "indep_rcwa.txt"))
    ap.add_argument("--quick", action="store_true", help="fewer orders in case B")
    a = ap.parse_args()
    from lfphys.core.optics import gratings as G
    lines = []

    def p(s):
        print(s, flush=True)
        lines.append(s)

    # A: Granet
    n = np.sqrt(-44.9757 + 2.9524j)
    lay = [(1.0, 1.0, [(0.25, 0.75, n)])]
    p("A  Granet's lamellar grating: d = h = lambda = 1, fill 1/2, 30 deg, eps = -44.9757 + 2.9524i (n = %.6f%+.6fi)"
      % (n.real, n.imag))
    for pol in "sp":
        for M in (20, 40, 80, 120):
            mm, R, T, r, t = rcwa(lay, 1, 1, 1.0, n, 30 * DEG, pol, -M, M)
            e = G.solve(G.lamellar(1.0, 0.5, n, 1.0, shift=0.25), 1, 1, 1, n, 30 * DEG, pol, M)
            p(f"  {pol} N={2*M+1}: indep R0 {R[M]:.6f} R-1 {R[M-1]:.6f} A {1-R.sum()-T.sum():.6f} | engine R0 "
              f"{G.order(e, 0, 'R'):.6f} R-1 {G.order(e, -1, 'R'):.6f} | max|dR| {np.max(np.abs(R - e['R'])):.1e}")
    # B: aluminium sinusoid, p
    nal = 4.2 + 21.5j
    p("B  aluminium sinusoid (d 0.4, h 0.1, 10 deg, lambda 0.3, n 4.2+21.5i), p: rho_-1 / sum rho (published 0.4320 / "
      "0.9518); s for reference (0.5204 / 0.9655)")
    Ms = (40, 60, 100, 150) if not a.quick else (40, 60)
    for pol in ("p", "s"):
        for sl in (20, 40, 80, 160):
            row = []
            for M in Ms if pol == "p" else (60,):
                t0 = time.time()
                mm, R, T, r, t = rcwa(sinus(0.1, nal, 1.0, sl), 0.4, 0.3, 1.0, nal, 10 * DEG, pol, -M, M)
                row.append(f"N={2*M+1}: {R[M-1]:.5f}/{R.sum():.5f}")
            if pol == "p":
                e = G.solve(G.sinusoidal(0.1, nal, 1.0, sl), 0.4, 0.3, 1.0, nal, 10 * DEG, pol, 60)
                row.append(f"engine N=121: {G.order(e, -1, 'R'):.5f}/{e['sum_R']:.5f}")
            p(f"  {pol} slices {sl}: " + ", ".join(row))
    p("B' the engine alone at more orders (p, rho_-1 / sum rho)")
    for sl in (20, 40):
        row = []
        for M in ((200, 300) if not a.quick else (200,)):
            e = G.solve(G.sinusoidal(0.1, nal, 1.0, sl), 0.4, 0.3, 1.0, nal, 10 * DEG, "p", M)
            row.append(f"N={2*M+1}: {G.order(e, -1, 'R'):.5f}/{e['sum_R']:.5f}")
        p(f"  p slices {sl}: " + ", ".join(row))
    # C: rods
    def rods(slices):
        out = []
        for k in range(slices):
            y = -0.2 + 0.4 * (k + 0.5) / slices
            hw = 0.3 * math.sqrt(1 - (2 * y / 0.4) ** 2) / 0.8
            out.append((0.4 / slices, 1.0, [(0.5 - hw, 0.5 + hw, 1.4)]))
        return out
    p("C  elliptic rods (Table 4.6): tau0 published TE 0.2070, TM 0.8187")
    for pol in "sp":
        for sl in (160, 640):
            mm, R, T, r, t = rcwa(rods(sl), 0.8, 0.6, 1.0, 1.0, 20 * DEG, pol, -40, 40)
            p(f"  {pol} slices {sl} N=81: tau0 {T[40]:.5f}, energy {R.sum() + T.sum() - 1:+.1e}")
    # D: random lossy structure
    rng = np.random.default_rng(7)
    worst = 0.0
    for trial in range(6):
        nl = rng.integers(1, 4)
        lays_i, lays_e = [], []
        for _ in range(nl):
            th = rng.uniform(0.05, 0.5)
            bg = complex(rng.uniform(1, 2.5), rng.uniform(0, 0.3))
            x0 = rng.uniform(0, 1)
            w = rng.uniform(0.1, 0.6)
            nb = complex(rng.uniform(0.2, 3), rng.uniform(0, 4))
            lays_i.append((th, bg, [(x0, x0 + w, nb)]))
            lays_e.append(G.Layer(th, bg, ((x0, x0 + w, nb),)))
        nin = rng.uniform(1, 1.6)
        nout = complex(rng.uniform(1, 3), rng.uniform(0, 1))
        theta = rng.uniform(-1.2, 1.2)
        lam, dd = rng.uniform(0.4, 0.9), rng.uniform(0.5, 2.0)
        lo, hi = -int(rng.integers(5, 12)), int(rng.integers(3, 14))
        for pol in "sp":
            mm, R, T, r, t = rcwa(lays_i, dd, lam, nin, nout, theta, pol, lo, hi)
            e = G.solve(lays_e, dd, lam, nin, nout, theta, pol, (lo, hi))
            tt = e["t"] if pol == "s" else e["t"] * nout / nin  # the engine reports t of E for p; back to H
            dev = max(np.max(np.abs(r - e["r"])), np.max(np.abs(t - tt)), np.max(np.abs(R - e["R"])),
                      np.max(np.abs(T - e["T"])))
            worst = max(worst, dev)
            p(f"  D trial {trial} {pol}: layers {nl}, window ({lo},{hi}), theta {theta:+.3f}: max |diff| {dev:.1e}; "
              f"A engine {e['A']:.4f}, min R,T engine {min(e['R'].min(), e['T'].min()):.1e}")
    p(f"D  worst |independent - engine| over r, t, R, T: {worst:.1e}")
    # E: blaze direction
    lam, dd = 1.0, 20.13  # off the Rayleigh anomalies of d = 20 (order 30 grazes in the glass)
    h = lam / 0.5  # (n - 1) h / lambda = 1: a 2 pi step in glass n = 1.5
    e = G.solve(G.triangular(h, 1.0, 1.5, 1.0, 60), dd, lam, 1.0, 1.5, 0.0, "s", 50)
    k = int(np.argmax(e["T"]))
    p(f"E  sawtooth (engine triangular apex 1: height rising with u), phase step 2 pi, d = 20.13 lambda: the brightest "
      f"transmitted order m = {e['orders'][k]:+d} ({e['T'][k]:.4f} of the light; m = -1: {G.order(e, -1):.4f}); "
      f"scalar sinc^2(m - 1): m = +1")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    sys.exit(main())
