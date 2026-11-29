# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX3 lenses design (2026-11-29): a design-time PROTOTYPE of the sequential tracer proposed for the engine (design
section 3: `core.optics.lens_trace`). Not engine code: it exists to compute the design's expected numbers, and the
engine step E-L1 rewrites it with tests. Units: mm and nm.

* Surfaces are centred quadrics about the z axis, vertex at z_v: c (x^2 + y^2 + (1 + K) z^2) - 2 z = 0 in vertex
  coordinates (c = 1/R, K the conic constant; c = 0 a plane); a clear semi-diameter clips rays (vignetting).
* Exact real rays in 3-D: the intersection by the quadratic's stable root, Snell's law in vector form
  d' = mu d + (mu cos_i - cos_t) N, total internal reflection flagged.
* Each ray carries the unpolarised Fresnel power transmittance (Rs + Rp)/2 of every surface it crosses (from the
  Fresnel formulas of `lfphys.core.optics.interfaces`, vectorised here and checked against `interfaces.fresnel` in
  `s36_design_numbers.py`) and the bulk internal transmittance exp(-4 pi kappa L / lambda) along its path in glass.
* Paraxial quantities by the engine's ABCD matrices (`lfphys.theories.approx.ray_optics`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from lfphys.core.optics import materials as M
from lfphys.theories.approx import ray_optics as RO


# --- media -----------------------------------------------------------------------------------------------------------
class Medium:
    """n(lambda) (real part) and kappa(lambda). kind: 'air' (n = 1, the SCHOTT reference), 'engine' (a
    `core.optics.materials` id) or 'cauchy' (A + B / lambda^2 from n_d and Abbe V_d: the eye's media)."""

    def __init__(self, kind, ident=None, nd=None, vd=None):
        self.kind, self.ident = kind, ident
        if kind == "cauchy":
            lf, ld, lc = 486.1327, 587.5618, 656.2725
            self.B = (nd - 1.0) / vd / (1 / lf ** 2 - 1 / lc ** 2)
            self.A = nd - self.B / ld ** 2

    def n(self, lam):
        if self.kind == "air":
            return 1.0
        if self.kind == "engine":
            return float(np.real(M.index(self.ident, lam)))
        return self.A + self.B / lam ** 2

    def kappa(self, lam):
        if self.kind == "engine":
            return float(np.imag(M.index(self.ident, lam)))
        return 0.0

    def __repr__(self):
        return self.ident or self.kind


AIR = Medium("air")


@dataclass
class Surface:
    z: float            # vertex position on the axis
    R: float            # radius (inf: plane); > 0 centre of curvature to the right
    semi: float         # clear semi-diameter
    after: Medium       # medium to the right of the surface
    K: float = 0.0      # conic constant
    stop: bool = False  # an aperture only (no refraction), e.g. the iris

    @property
    def c(self):
        return 0.0 if not math.isfinite(self.R) else 1.0 / self.R


def lens(z0, R1, R2, t, semi, glass, after=AIR):
    return [Surface(z0, R1, semi, glass), Surface(z0 + t, R2, semi, after)]


# --- paraxial (engine ABCD) -----------------------------------------------------------------------------------------
def paraxial(surfs, lam, n_obj=1.0):
    """Ray transfer matrix from the first vertex to the last; EFL, BFL (from the last vertex), FFL (to the first
    vertex), principal planes. ray_optics.interface uses angles in the media (reduced form is not used)."""
    mats, n_prev, zprev = [], n_obj, surfs[0].z
    for s in surfs:
        mats.append(RO.free(s.z - zprev))
        if not s.stop:
            n2 = s.after.n(lam)
            mats.append(RO.interface(n_prev, n2, s.R))
            n_prev = n2
        zprev = s.z
    Mx = RO.system(*mats)
    A, B, C, D = Mx[0, 0], Mx[0, 1], Mx[1, 0], Mx[1, 1]
    n_img = n_prev
    # y_out = A y + B u, u_out = C y + D u (real angles): a ray parallel to the axis (u = 0) at height y leaves with
    # slope C y, so the rear focal length (a distance in the image medium) is f' = -1/C and BFL = -A/C.
    fprime = -1.0 / C
    bfl = -A / C
    # object side: a ray from the front focus leaves parallel: u_out = C y + D u = 0 with y = -FFL*u -> FFL = D/C
    ffl = -D / C  # distance from the first vertex to the front focus, positive to the left
    return dict(M=Mx, efl=fprime, bfl=bfl, ffl=ffl, n_img=n_img,
                H2=surfs[-1].z + bfl - fprime,   # rear principal plane (z), image focal length measured from it
                F2=surfs[-1].z + bfl, F1=surfs[0].z - ffl)


def image_plane(surfs, lam, z_obj):
    """Paraxial image position (z) of an on-axis point at z_obj (object in air), by the matrices."""
    s = surfs[0].z - z_obj
    mats = [RO.free(s)]
    n_prev, zprev = 1.0, surfs[0].z
    for sf in surfs:
        mats.append(RO.free(sf.z - zprev))
        if not sf.stop:
            n2 = sf.after.n(lam)
            mats.append(RO.interface(n_prev, n2, sf.R))
            n_prev = n2
        zprev = sf.z
    Mx = RO.system(*mats)
    # ray from the axis point (y = 0, u = 1) -> y_out = B, u_out = D; crosses the axis at -B/D after the last vertex
    return surfs[-1].z - Mx[0, 1] / Mx[1, 1], Mx


# --- exact tracing -------------------------------------------------------------------------------------------------
def _fresnel_T(n1, n2, cosi, cost):
    rs = (n1 * cosi - n2 * cost) / (n1 * cosi + n2 * cost)
    rp = (n2 * cosi - n1 * cost) / (n2 * cosi + n1 * cost)
    return 1.0 - 0.5 * (rs * rs + rp * rp), 0.5 * (rs * rs + rp * rp)


def trace(surfs, lam, P, Dv, n_obj=1.0, fresnel=True, bulk=True):
    """Trace rays (P: N x 3 start points, Dv: N x 3 unit directions, in n_obj) through the surfaces. Returns the
    positions on the last surface, directions after it, the power weight, the alive mask, and the optical path."""
    P = np.array(P, float)
    Dv = np.array(Dv, float)
    N = len(P)
    w = np.ones(N)
    alive = np.ones(N, bool)
    opl = np.zeros(N)
    n1 = n_obj
    med = None
    for s in surfs:
        c = s.c
        q = P - np.array([0.0, 0.0, s.z])
        if c == 0.0:
            t = -q[:, 2] / Dv[:, 2]
        else:
            k1 = 1.0 + s.K
            a = c * (Dv[:, 0] ** 2 + Dv[:, 1] ** 2 + k1 * Dv[:, 2] ** 2)
            b = 2 * c * (q[:, 0] * Dv[:, 0] + q[:, 1] * Dv[:, 1] + k1 * q[:, 2] * Dv[:, 2]) - 2 * Dv[:, 2]
            cc = c * (q[:, 0] ** 2 + q[:, 1] ** 2 + k1 * q[:, 2] ** 2) - 2 * q[:, 2]
            disc = b * b - 4 * a * cc
            alive &= disc >= 0
            disc = np.where(disc >= 0, disc, 0.0)
            den = -b - np.sign(b) * np.sqrt(disc)
            t = np.where(den != 0, 2 * cc / np.where(den != 0, den, 1.0), 0.0)
        opl += n1 * t
        if bulk and med is not None and med.kappa(lam) > 0:
            w *= np.exp(-4 * math.pi * med.kappa(lam) * (t * 1e6) / lam)
        P = P + t[:, None] * Dv
        q = P - np.array([0.0, 0.0, s.z])
        r2 = q[:, 0] ** 2 + q[:, 1] ** 2
        alive &= r2 <= s.semi ** 2 * (1 + 1e-12)
        if s.stop:
            continue
        Nn = np.stack([c * q[:, 0], c * q[:, 1], c * (1.0 + s.K) * q[:, 2] - 1.0], axis=1)
        Nn /= np.linalg.norm(Nn, axis=1)[:, None]
        cosi = -(Nn * Dv).sum(1)
        Nn = np.where(cosi[:, None] < 0, -Nn, Nn)
        cosi = np.abs(cosi)
        n2 = s.after.n(lam)
        mu = n1 / n2
        sin2t = mu * mu * (1 - cosi * cosi)
        tir = sin2t > 1
        alive &= ~tir
        cost = np.sqrt(np.where(tir, 0.0, 1 - sin2t))
        Dv = mu * Dv + (mu * cosi - cost)[:, None] * Nn
        Dv /= np.linalg.norm(Dv, axis=1)[:, None]
        if fresnel:
            T, _ = _fresnel_T(n1, n2, cosi, cost)
            w *= T
        n1 = n2
        med = s.after
    return P, Dv, w, alive, opl


def to_plane(P, Dv, z):
    t = (z - P[:, 2]) / Dv[:, 2]
    return P + t[:, None] * Dv


def marginal_intercept(surfs, lam, h, z_obj=-math.inf):
    """Axial intercept (z) of a meridional ray at entrance height h (object at infinity or at z_obj on the axis)."""
    h = np.atleast_1d(np.asarray(h, float))
    if math.isinf(z_obj):
        P = np.stack([np.zeros_like(h), h, np.full_like(h, surfs[0].z - 1.0)], 1)
        Dv = np.tile([0.0, 0.0, 1.0], (len(h), 1))
    else:
        # aim at height h on the first vertex plane
        P = np.tile([0.0, 0.0, z_obj], (len(h), 1))
        Dv = np.stack([np.zeros_like(h), h, np.full_like(h, surfs[0].z - z_obj)], 1)
        Dv /= np.linalg.norm(Dv, axis=1)[:, None]
    Pe, De, w, alive, _ = trace(surfs, lam, P, Dv)
    z = Pe[:, 2] - Pe[:, 1] * De[:, 2] / De[:, 1]
    return np.where(alive, z, np.nan), w


def seidel_SI(surfs, lam, y1, u1=0.0, n_obj=1.0):
    """Third-order spherical-aberration sum S_I = -sum A^2 y Delta(u/n) (Welford, Aberrations of Optical Systems,
    ch. 7-8; A = n i = n (u + y c), paraxial marginal ray; spherical surfaces; for a conic add the aspheric term
    K c^3 y^4 (n' - n)). Returns S_I and the final paraxial (n', u')."""
    y, u, n, S = y1, u1, n_obj, 0.0
    zprev = surfs[0].z
    for s in surfs:
        y = y + u * (s.z - zprev)
        zprev = s.z
        if s.stop:
            continue
        c = s.c
        n2 = s.after.n(lam)
        A = n * (u + y * c)
        u2 = (n * u - y * c * (n2 - n)) / n2
        S += -A * A * y * (u2 / n2 - u / n)
        S += s.K * c ** 3 * y ** 4 * (n2 - n)
        u, n = u2, n2
    return S, n, u
