# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Which-path marks and the axis of a mirror-symmetric two-part wave (RB1 design §2.2 (vi); r12's crossing test,
STATUS V57 (c)): psi = phi(x, z) |m_A> + phi(-x, z) |m_B> evolved by a spin-free H that is mirror symmetric in x.

The density and the current depend on the marks only through the overlap <m_A|m_B>. When it is real -- a turn of the
spin about any axis perpendicular to it, by any angle -- a spin map U = u.sigma swaps the marks (U|m_A> = |m_B>,
U|m_B> = |m_A>; u a unit vector bisecting their Bloch vectors, fixed by their relative phase when they are orthogonal)
and makes U psi(-x, z) = psi(x, z) at all times: the density is even and the Bohm-Schiller-Tiomno current j_x odd in
x, j_x(0, z, t) = 0, so no Bohm trajectory crosses the axis even when the marks are orthogonal and the fringes are
gone. A lost interference does not make trajectories cross. Holland's current adds, for a state uniform along y, the
spin term -(hbar/2m) d_z s_y; it vanishes on the axis only when U flips s_y (u_y = 0, which for a turn about an axis
perpendicular to the spin means a turn about y, the axis along the slits, as r12's field makes); after a turn about
another axis perpendicular to the spin s_y is not odd in x and Holland's trajectories cross where
Bohm-Schiller-Tiomno's do not. Crossings of both (the negative controls): a complex overlap (a turn about an axis
tilted towards the spin: the fringes move as well), parts of unequal weight, and a mark that also acts on one part's
spatial wave differently per spin component (here its two sigma_y components displaced along z in opposite directions,
as a static field region crossed by the beam delays them).

The measure: C = int dt int dz |j_x(0, z, t)|, the mean number of axis crossings per Bohm particle (equivariance;
the norm is 1), with j_x from the engine's flux through the plane x = 0 (``Grid.flux``). Round-off gives ~1e-15; the
vanishing ones are held to 1e-10; the others are 2e-3 - 7e-2 here and must exceed 1e-4."""

from __future__ import annotations

import math

import numpy as np
import pytest

from lfphys.core.quantum import schrodinger_nd as S

SIG = (np.array([[0, 1], [1, 0]], complex), np.array([[0, -1j], [1j, 0]]), np.array([[1, 0], [0, -1]], complex))


def turn(theta_deg, axis):
    """exp(-i theta n.sigma / 2) for a unit vector n."""
    n = np.asarray(axis, float) / np.linalg.norm(axis)
    th = math.radians(theta_deg)
    return math.cos(th / 2) * np.eye(2) - 1j * math.sin(th / 2) * sum(ni * s for ni, s in zip(n, SIG))


@pytest.fixture(scope="module")
def bench():
    # odd nx: x = 0 is a sample and the periodic grid is mirror symmetric (its wavenumbers too)
    g = S.Grid((129, 96), 0.2, center=(0.0, -0.1))
    X, Z = g.mesh()
    V = np.broadcast_to(30.0 * np.exp(-(X ** 2 + (Z - 1.0) ** 2) / (2 * 0.6 ** 2)), g.shape)  # an obstacle on the axis
    H = S.Hamiltonian(g, V=V, b=np.zeros((3,) + g.shape))
    phi = g.gaussian((-2.0, -3.0), (0.0, 3.0), (0.6, 1.2))   # part A; part B is its mirror image
    return g, H, phi


def run(g, H, psi0, steps=220, dt=0.01):
    """Evolve; return the crossing measures (BST, Holland's 2-D) and the largest asymmetry of the density."""
    pr = S.SplitOperator(H, dt, force_cpu=True, why="test")
    i0 = int(np.argmin(np.abs(g.axes[0])))
    psi = pr.put(psi0)
    c_bst = c_hol = asym = 0.0
    for _ in range(steps):
        psi = pr.step(psi, 1)
        jx = g.flux(psi, 0, i0)                                  # j_x(0, z)
        sy = S.spin_density(psi[:, i0, :])[1]
        dsy = np.real(np.fft.ifft(1j * g.k[1] * np.fft.fft(sy)))
        c_bst += float(np.sum(np.abs(jx))) * g.d[1] * dt
        c_hol += float(np.sum(np.abs(jx - 0.5 * dsy))) * g.d[1] * dt
        rho = g.density(psi)
        asym = max(asym, float(np.max(np.abs(rho - rho[::-1])) / np.max(rho)))
    return c_bst, c_hol, asym


def two_parts(g, phi, mA, mB, wB=1.0, shift=0.0):
    """phi |m_A> + w_B phi(-x, z) |m_B>, normalised; ``shift``: part B's sigma_y components displaced along z by
    +-shift/2, the +y one ahead (towards +z) and the -y one behind (a spin-dependent side effect on its spatial
    wave)."""
    pA = phi[None] * np.asarray(mA)[:, None, None]
    phiB = phi[::-1]
    if shift:
        k = g.k[1][None, :]
        ahead = np.fft.ifft(np.fft.fft(phiB, axis=1) * np.exp(-1j * k * 0.5 * shift), axis=1)   # phi_B(z - shift/2)
        behind = np.fft.ifft(np.fft.fft(phiB, axis=1) * np.exp(1j * k * 0.5 * shift), axis=1)   # phi_B(z + shift/2)
        yp, ym = np.array([1, 1j]) / math.sqrt(2), np.array([1, -1j]) / math.sqrt(2)
        cp, cm = np.vdot(yp, mB), np.vdot(ym, mB)  # |m_B> = c_+ |+y> + c_- |-y>
        pB = ahead[None] * (cp * yp)[:, None, None] + behind[None] * (cm * ym)[:, None, None]
    else:
        pB = phiB[None] * np.asarray(mB)[:, None, None]
    psi = pA + wB * pB
    return psi / math.sqrt(g.norm(psi))


UP = np.array([1.0, 0.0], complex)


@pytest.mark.parametrize("theta,axis", [(0.0, (0, 1, 0)), (60.0, (0, 1, 0)), (180.0, (0, 1, 0)), (90.0, (1, 0, 0)),
                                        (180.0, (1, 0, 0)), (130.0, (math.cos(0.7), math.sin(0.7), 0))])
def test_a_real_overlap_keeps_every_trajectory_on_its_side(bench, theta, axis):
    """Marks whose overlap <up|U|up> = cos(theta/2) is real: the density stays even and no Bohm-Schiller-Tiomno
    current crosses the axis -- also at 180 degrees, where the parts no longer interfere. Holland's 2-D spin term
    -(1/2) d_z s_y vanishes on the axis only when the spin map that swaps the marks, U = u.sigma (u a unit vector
    bisecting their Bloch vectors), flips s_y: u_y = 0, which for a turn about an axis perpendicular to the spin
    means a turn about y, the axis along the slits (it keeps the spinors real); after a turn about any other axis
    perpendicular to the spin s_y is not odd in x, so Holland's trajectories cross where Bohm-Schiller-Tiomno's do
    not."""
    g, H, phi = bench
    mB = turn(theta, axis) @ UP
    assert abs(np.vdot(UP, mB).imag) < 1e-15
    c_bst, c_hol, asym = run(g, H, two_parts(g, phi, UP, mB))
    assert c_bst < 1e-10, c_bst
    assert asym < 1e-10, asym
    holland_free = abs(axis[0]) < 1e-12 or theta == 0.0
    if holland_free:
        assert c_hol < 1e-10, c_hol
    else:
        assert c_hol > 1e-4, c_hol


def test_crossings_need_a_complex_overlap_or_an_asymmetry(bench):
    """Negative controls on the same bench: a turn by 180 degrees about an axis tilted towards the spin (overlap
    -i/sqrt 2), parts of unequal weight under orthogonal marks, and an orthogonal mark that also displaces part B's
    two sigma_y components along z by +-0.25 (the +y one ahead; a field region crossed by the beam delays its
    components by different amounts): each lets trajectories cross. The unmarked wave (no crossing) and the
    orthogonal ideal mark bound them from below."""
    g, H, phi = bench
    down = turn(180.0, (0, 1, 0)) @ UP
    ref = run(g, H, two_parts(g, phi, UP, UP))[0]
    ideal = run(g, H, two_parts(g, phi, UP, down))[0]
    tilted = run(g, H, two_parts(g, phi, UP, turn(180.0, (0, 1, 1)) @ UP))
    unequal = run(g, H, two_parts(g, phi, UP, down, wB=0.8))
    side = run(g, H, two_parts(g, phi, UP, down, shift=0.5))
    assert ref < 1e-10 and ideal < 1e-10, (ref, ideal)
    for name, (c_bst, c_hol, asym) in (("tilted axis", tilted), ("unequal parts", unequal), ("side effect", side)):
        assert c_bst > 1e-4 and c_hol > 1e-4 and asym > 1e-3, (name, c_bst, c_hol, asym)
