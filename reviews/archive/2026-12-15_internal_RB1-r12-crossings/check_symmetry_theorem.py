# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-F2: the conditions of the no-crossing statement, on a mirror-symmetric bench of the same kind as
``lfphys/tests/test_bohm_mark_axis.py`` (built here independently: two Gaussian parts at x = -+2 moving along z towards
an obstacle on the axis, odd grid).

Statement checked (derivation in REVIEW.md, section 1): if the spinor obeys psi(x, z) = U psi(-x, z) with one
x-independent unitary U and H commutes with (x -> -x) (x) U, then psi^dag d_x psi = 0 on x = 0 at all times, so the
Bohm-Schiller-Tiomno current j_x(0, z, t) vanishes; Holland's 2-D term -1/2 d_z s_y vanishes there too iff
U^dag sigma_y U = -sigma_y. Two uniform parts with marks m_A, m_B admit such a U iff <m_A|m_B> is real (and the parts
are mirror images of equal weight).

Printed for every case: C_BST (8th-order plane difference, ``Grid.flux``), C_BST by a spectral x-derivative, C_Holland,
and the largest density asymmetry. Cases: the engine test's own parametrisation (its margins), and cases the test does
not cover -- an x-dependent (tanh) mark of the whole state at 90 and 120 degrees about y and about x; a real overlap
with an asymmetric Hamiltonian, with parts of unequal shape; a relative phase on part B (a complex overlap, and the
real overlap -1); a spin-dependent but (x -> -x) (x) sigma_z-symmetric field.

Usage (Docker, the repository snapshot at /lf): python -I check_symmetry_theorem.py --out FILE.json
"""
import argparse
import json
import math
import os
import sys

sys.path[:0] = [p for p in os.environ.get("PYTHONPATH", "").split(":") if p]

import numpy as np  # noqa: E402

from lfphys.core.quantum import schrodinger_nd as S  # noqa: E402

SIG = (np.array([[0, 1], [1, 0]], complex), np.array([[0, -1j], [1j, 0]]), np.array([[1, 0], [0, -1]], complex))
UP = np.array([1.0, 0.0], complex)


def rot(theta_deg, axis):
    n = np.asarray(axis, float) / np.linalg.norm(axis)
    th = math.radians(theta_deg)
    return math.cos(th / 2) * np.eye(2) - 1j * math.sin(th / 2) * sum(ni * s for ni, s in zip(n, SIG))


g = S.Grid((129, 96), 0.2, center=(0.0, -0.1))
X, Z = g.mesh()
OBST = lambda dx=0.0: np.broadcast_to(30.0 * np.exp(-((X - dx) ** 2 + (Z - 1.0) ** 2) / (2 * 0.6 ** 2)), g.shape)  # noqa
I0 = int(np.argmin(np.abs(g.axes[0])))


def run(psi0, V=None, b=None, steps=220, dt=0.01):
    H = S.Hamiltonian(g, V=OBST() if V is None else V, b=np.zeros((3,) + g.shape) if b is None else b)
    pr = S.SplitOperator(H, dt, force_cpu=True, why="review")
    psi = pr.put(psi0)
    kx = g.k[0][:, None]
    c_fd = c_sp = c_h = asym = 0.0
    for _ in range(steps):
        psi = pr.step(psi, 1)
        jx = g.flux(psi, 0, I0)
        d = np.fft.ifft(1j * kx[None] * np.fft.fft(psi, axis=1), axis=1)[:, I0, :]
        jsp = np.imag(np.sum(np.conj(psi[:, I0, :]) * d, axis=0))
        sy = S.spin_density(psi[:, I0, :])[1]
        dsy = np.real(np.fft.ifft(1j * g.k[1] * np.fft.fft(sy)))
        c_fd += float(np.sum(np.abs(jx))) * g.d[1] * dt
        c_sp += float(np.sum(np.abs(jsp))) * g.d[1] * dt
        c_h += float(np.sum(np.abs(jx - 0.5 * dsy))) * g.d[1] * dt
        rho = g.density(psi)
        asym = max(asym, float(np.max(np.abs(rho - rho[::-1])) / np.max(rho)))
    return {"C_BST": c_fd, "C_BST_spectral": c_sp, "C_Holland": c_h, "asym": asym}


def parts(mA, mB, wB=1.0, sB=(0.6, 1.2)):
    phiA = g.gaussian((-2.0, -3.0), (0.0, 3.0), (0.6, 1.2))
    phiB = g.gaussian((2.0, -3.0), (0.0, 3.0), sB)
    psi = phiA[None] * np.asarray(mA)[:, None, None] + wB * phiB[None] * np.asarray(mB)[:, None, None]
    return psi / math.sqrt(g.norm(psi))


def tanh_mark(theta, axis, edge=0.3):
    """exp(-i theta f(x) n.sigma / 2) applied to the unmarked two-part state (spin up), f(-x) = 1 - f(x)."""
    psi = parts(UP, UP)
    f = np.broadcast_to(0.5 * (1 + np.tanh(X / edge)), g.shape)
    n = np.asarray(axis, float) / np.linalg.norm(axis)
    c, s = np.cos(0.5 * math.radians(theta) * f), np.sin(0.5 * math.radians(theta) * f)
    ns = sum(ni * si for ni, si in zip(n, SIG))  # (2, 2)
    up = psi[0]
    return np.stack([c * up - 1j * s * ns[0, 0] * up, -1j * s * ns[1, 0] * up])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    assert abs(g.axes[0][I0]) < 1e-15 and np.allclose(g.axes[0], -g.axes[0][::-1])
    cases = {}
    for th, ax in ((0.0, (0, 1, 0)), (60.0, (0, 1, 0)), (180.0, (0, 1, 0)), (90.0, (1, 0, 0)), (180.0, (1, 0, 0)),
                   (130.0, (math.cos(0.7), math.sin(0.7), 0))):
        cases[f"engine test: two parts, turn {th:g} about {np.round(ax, 3).tolist()}"] = (parts(UP, rot(th, ax) @ UP),)
    cases["engine test control: 180 about (0,1,1) (overlap -i/sqrt2)"] = (parts(UP, rot(180, (0, 1, 1)) @ UP),)
    cases["engine test control: 180 about y, w_B 0.8"] = (parts(UP, rot(180, (0, 1, 0)) @ UP, wB=0.8),)
    for th in (90.0, 120.0):
        cases[f"tanh mark of the whole state, {th:g} about y"] = (tanh_mark(th, (0, 1, 0)),)
        cases[f"tanh mark of the whole state, {th:g} about x"] = (tanh_mark(th, (1, 0, 0)),)
    cases["real overlap (90 about y), obstacle moved by +0.1 in x"] = (parts(UP, rot(90, (0, 1, 0)) @ UP),
                                                                       OBST(0.1))
    cases["real overlap (90 about y), part B sigma_x 0.7 (equal weight, other shape)"] = (
        parts(UP, rot(90, (0, 1, 0)) @ UP, sB=(0.7, 1.2)),)
    cases["90 about y, part B's mark times e^{i 0.3} (complex overlap)"] = (
        parts(UP, np.exp(0.3j) * (rot(90, (0, 1, 0)) @ UP)),)
    cases["no mark, part B times -1 (overlap -1, real: a half flux quantum)"] = (parts(UP, -UP),)
    cases["no mark, part B times i (overlap i: a quarter quantum)"] = (parts(UP, 1j * UP),)
    fsym = np.broadcast_to(np.tanh(X / 0.3) * np.exp(-((Z + 1.0) ** 2) / 2.0), g.shape)  # odd in x, before the obstacle
    bsym = np.zeros((3,) + g.shape)
    bsym[1] = 3.0 * fsym
    cases["field b_y odd in x (symmetry (x->-x) x sigma_z), spin up"] = (parts(UP, UP), None, bsym)
    bx = np.zeros((3,) + g.shape)
    bx[0] = 3.0 * fsym
    cases["field b_x odd in x (symmetry (x->-x) x sigma_z), spin up"] = (parts(UP, UP), None, bx)
    cases["field b_y only at x > 0 (no mirror symmetry, as r12's field in slit B)"] = (
        parts(UP, UP), None, np.stack([np.zeros(g.shape), 3.0 * np.clip(fsym, 0, None), np.zeros(g.shape)]))
    out = {}
    for name, args in cases.items():
        r = run(*args)
        out[name] = r
        print(f"{name}: C_BST {r['C_BST']:.3e} (spectral {r['C_BST_spectral']:.3e}), C_Holland {r['C_Holland']:.3e},"
              f" asym {r['asym']:.2e}", flush=True)
    json.dump(out, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
