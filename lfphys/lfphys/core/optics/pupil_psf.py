# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The wave point-spread function of a point through lenses: the pupil's field from exact rays and its scalar Debye
integral (EX3, design ``sources/explore_EX3_lenses_2026-11-29_design.md`` §3.6, §4.1). Units: mm, nm.

**The pupil's field.** Behind the last surface the light of a point is a bundle of rays of directions
s = (alpha, beta, gamma) (direction cosines) in a medium of index n'. Near a chosen image point Q the field is the
superposition of plane waves (Debye's integral in its scalar form; Born & Wolf, Principles of Optics, §8.8):

    U(x) = (n' / lam) int int A(alpha, beta) exp(i k n' s . (x - Q)) d alpha d beta,
    A = a / gamma exp(i k W),   |a|^2 = dP / dOmega (the power per unit solid angle of image space),

k = 2 pi / lam. The phase of each plane wave at Q is the optical path of its ray to the plane through Q normal to
it, W = [sum n L] + n' s . (Q - P) (P the ray's point on the last surface; this is Hamilton's angle characteristic
referred to Q, the optical path difference to the reference sphere about Q up to terms of the second order in the
ray's miss distance). |a|^2 follows from the power of the ray's tube and the solid angle it fills: a ray from the
entrance cell du dv carries dP = (power per du dv) w (Fresnel and bulk, ``core.optics.rays``) and fills
dOmega = |d(alpha, beta) / d(u, v)| du dv / gamma. A point source is a Lambertian element of unit area and unit
radiance (power per du dv on its sampling disc dz^2 / r^4, ``core.optics.imaging``); a point at infinity is a plane
wave of unit irradiance (power per du dv |D_z|).

**Two methods.** (1) ``psf``: the field on a uniform grid of (alpha, beta) — every node's ray aimed there by Newton's
method on exact traces (the inverse of the map from the entrance grid; converged to 1e-10 of the spacing), its |a|^2
from the exact map's Jacobian by finite differences — and the integral as a zero-padded FFT; a plane at the distance
dz behind Q multiplies A by exp(i k n' gamma dz) (exact in Debye's integral). The entrance grid lies over the first
surface's sampling disc; where the light that passes fills less than half of its diameter (a spectacle lens before
an eye's pupil), it is redrawn over that light (its live nodes and two spacings round them), else the aimed grid's
nodes far from every entrance ray would be left empty (a comb of a pupil: through a −4 D spectacle lens before a
3 mm pupil about 10 entrance rays fell across the pupil, a halo held 88 % of the PSF's light). (2) ``psf_direct``: the
same integral
as a direct sum over the rays of the entrance grid (no aiming, no FFT), each term sqrt(dP dOmega) exp(i k (W + n' s .
(x - Q))) with its own dOmega from the entrance grid's Jacobian. A third check: the field at Q's plane propagated by
``core.optics.angular_spectrum.propagate_field`` equals ``psf`` at dz (the same plane-wave phases). The tests compare
(1) and (2) on real lenses and (1) with the closed forms: the Airy pattern of a uniform circular pupil, its first
zero 3.8317 lam / (2 pi n' NA) and its encircled energy 1 - J_0^2 - J_1^2 (0.838 at the zero), the Strehl ratio of a
defocus W_20 rho^2, sinc^2(pi W_20 / lam), and that of a plane dz off focus for a pupil of uniform power per solid
angle, sinc^2(pi n' dz (1 - cos U) / lam) (exact in Debye's integral: the 1 / gamma of A cancels the Jacobian of
gamma).

**Normalisation.** The scalar irradiance |U|^2 integrates to sum dP / gamma over the pupil, not to the power: the
scalar theory's error of order NA^2 (NA^2 / 4 = 2.5e-3 at NA 0.1). The PSF is scaled so that it integrates to the
traced power (a stated choice); its shape keeps the 1 / gamma. The polarisation is not carried into the image (the
scalar approximation: errors of order NA^2, stated).

**Sampling.** The FFT's window is lam / (n' d) for the pupil spacing d; a PSF wider than half of it wraps. Refused
(``psf.sampling``): a phase step k (W + n' gamma dz) above pi / 2 between neighbouring pupil nodes (the geometric
blur then exceeds a quarter of the window). The pupil's edge is resolved to one node (the nodes whose aimed ray
passes); its effect is measured by the tests (method (1) against (2) and against finer grids).

**Bessel functions** for the closed forms: J_n(x) = (1 / 2 pi) int_0^{2 pi} cos(n t - x sin t) dt by the trapezoid
rule on |x| + 64 + n points (exponentially convergent for a periodic analytic integrand; checked against SciPy in
the tests).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from lfphys.codes import coded
from lfphys.core.optics import imaging
from lfphys.core.optics import rays as R
from lfphys.i18n import T

ABOUT = {
    "layer": "core", "kind": "numerical solution",
    "title": T("The wave image of a point through lenses (the pupil's field and Debye's integral)"),
    "statement": T("From the exact rays of a point: the field over the image-space directions, its amplitude from "
                   "the power of every ray tube and its phase from the optical paths to a reference point; the "
                   "point-spread function near focus as the sum of these plane waves, by FFT on an aimed grid and "
                   "by a direct sum over the rays; the Airy pattern and the Strehl ratio as closed-form checks."),
    "validity": T("scalar waves (errors of order NA², 0.25 % in the power's 1/cos weighting at NA 0.1; no "
                  "polarisation in the image); Debye's integral: a Fresnel number of the converging wave ≫ 1; the "
                  "pupil's edge resolved to one node of the grid; a point source (the image of an extended picture "
                  "adds PSFs within an isoplanatic patch, checked by the caller)"),
    "basis": ["Born & Wolf, Principles of Optics, §8.8 (Debye's integral), §8.5.2 (Airy), §9.1 (Strehl)",
              T("the angle characteristic as the phase of each plane wave at the reference point, derived in the "
                "module's docstring")],
    "conflicts": [T("vector diffraction (Richards–Wolf): the polarisation's effect on the focus, of order NA²")],
}


# --- Bessel functions and closed forms ----------------------------------------------------------------------------
def bessel_j(n: int, x):
    """J_n(x) (integer n >= 0) by the trapezoid rule on Bessel's integral (module docstring)."""
    x = np.asarray(x, float)
    m = int(np.max(np.abs(x), initial=0.0)) + 64 + abs(int(n))
    t = 2.0 * math.pi * np.arange(m) / m
    return np.mean(np.cos(int(n) * t - x[..., None] * np.sin(t)), axis=-1)


def _j1_zero(k: int = 1) -> float:
    """The k-th positive zero of J_1 by Newton's method (J_1' = J_0 - J_1 / x)."""
    x = math.pi * (k + 0.25) - 3.0 / (8.0 * math.pi * (k + 0.25))  # McMahon's start
    for _ in range(50):
        j1 = float(bessel_j(1, x))
        dx = j1 / (float(bessel_j(0, x)) - j1 / x)
        x -= dx
        if abs(dx) < 1e-15 * x:
            break
    return x


J1_ZERO = _j1_zero(1)  #: the first zero of J_1 (3.83170597...)


def airy_pattern(r, lam_nm: float, NA: float, n_img: float = 1.0):
    """The Airy pattern [2 J_1(v) / v]^2, v = 2 pi n' NA r / lam (r in mm), normalised to 1 at the centre."""
    v = 2.0 * math.pi * n_img * NA * np.asarray(r, float) / (lam_nm * 1e-6)
    out = np.ones_like(v)
    nz = v != 0
    out[nz] = (2.0 * bessel_j(1, v[nz]) / v[nz]) ** 2
    return out


def airy_encircled(r, lam_nm: float, NA: float, n_img: float = 1.0):
    """The share of the Airy pattern's power within the radius r (mm): 1 - J_0(v)^2 - J_1(v)^2."""
    v = 2.0 * math.pi * n_img * NA * np.asarray(r, float) / (lam_nm * 1e-6)
    return 1.0 - bessel_j(0, v) ** 2 - bessel_j(1, v) ** 2


def airy_first_zero(lam_nm: float, NA: float, n_img: float = 1.0) -> float:
    """The radius (mm) of the Airy pattern's first dark ring: j_{1,1} lam / (2 pi n' NA) = 0.60983 lam / (n' NA)."""
    return J1_ZERO * lam_nm * 1e-6 / (2.0 * math.pi * n_img * NA)


def defocus_strehl(W20_mm: float, lam_nm: float) -> float:
    """The Strehl ratio of a uniform circular pupil with the defocus W_20 rho^2 (mm of optical path):
    [sin(pi W_20 / lam) / (pi W_20 / lam)]^2."""
    a = math.pi * W20_mm / (lam_nm * 1e-6)
    return 1.0 if a == 0 else (math.sin(a) / a) ** 2


# --- the pupil ----------------------------------------------------------------------------------------------------
@dataclass
class Pupil:
    """The pupil's field on a uniform grid of direction cosines: ``alpha`` (n,), ``beta`` (n,) (node i at
    centre + (i - n // 2) d), ``A`` (n, n; [beta, alpha]) = a / gamma exp(i k W) (zero outside), ``W`` (n, n; mm of
    optical path, NaN outside, the power-weighted mean removed), ``lam`` (nm), ``n_img``, ``Q`` (3,) the reference
    point, ``power`` (the traced power), ``rays`` (the entrance grid's rays for ``psf_direct``: dict alpha, beta,
    gamma, W, amp = sqrt(dP dOmega); None for a synthetic pupil), ``info``."""

    alpha: np.ndarray
    beta: np.ndarray
    A: np.ndarray
    W: np.ndarray
    lam: float
    n_img: float
    Q: np.ndarray
    power: float
    rays: dict | None = None
    info: dict = field(default_factory=dict)
    cover: np.ndarray | None = None

    @property
    def d(self) -> float:
        return float(self.alpha[1] - self.alpha[0])

    @property
    def gamma(self) -> np.ndarray:
        a, b = np.meshgrid(self.alpha, self.beta)
        return np.sqrt(np.maximum(1.0 - a * a - b * b, 0.0))

    @property
    def inside(self) -> np.ndarray:
        return self.A != 0

    def scalar_power(self) -> float:
        """The integral of |U|^2 over a focal plane before scaling: (the pupil's) sum |A|^2 / cover d^2 — the field's
        cell integral is A = (cell's share inside) x the value, its power the share x |value|^2."""
        cov = np.ones(self.A.shape) if self.cover is None else self.cover
        m = self.inside & (cov > 0)
        return float(np.sum(np.abs(self.A[m]) ** 2 / cov[m]) * self.d ** 2)

    def rms_wavefront(self) -> float:
        """The rms of W (mm) over the pupil, weighted by |A|^2 gamma (the power per node)."""
        w = np.abs(self.A) ** 2 * self.gamma
        m = self.inside
        Wm = self.W[m]
        mean = np.sum(w[m] * Wm) / w[m].sum()
        return float(np.sqrt(np.sum(w[m] * (Wm - mean) ** 2) / w[m].sum()))


def circular_pupil(lam_nm: float, NA: float, n_grid: int = 128, *, n_img: float = 1.0, W=None,
                   apodization: str = "uniform_field", power: float = 1.0, supersample: int = 16) -> Pupil:
    """A synthetic circular pupil of radius NA in (alpha, beta) (the reference cases): ``apodization``
    "uniform_field" (A uniform: Airy's case) or "uniform_radiance" (a uniform: A = 1 / gamma); ``W(rho, theta)`` an
    optical path (mm) over the normalised pupil; the edge nodes weighted by the cell's share inside the circle
    (``supersample``^2 points per cell)."""
    n = int(n_grid)
    if n < 8 or n % 2:
        raise ValueError("n_grid: an even number >= 8")
    if not (0 < NA * 1.0 < 1.0):
        raise ValueError("0 < NA < 1 (direction cosines)")
    d = NA / (n // 2 - 1)
    ax = (np.arange(n) - n // 2) * d
    a, b = np.meshgrid(ax, ax)
    s = int(supersample)
    off = ((np.arange(s) + 0.5) / s - 0.5) * d
    frac = np.zeros((n, n))
    for ox in off:
        for oy in off:
            frac += (a + ox) ** 2 + (b + oy) ** 2 <= NA * NA
    frac /= s * s
    g = np.sqrt(np.maximum(1 - a * a - b * b, 0.0))
    amp = np.ones((n, n)) if apodization == "uniform_field" else 1.0 / g
    if apodization not in ("uniform_field", "uniform_radiance"):
        raise ValueError("apodization: 'uniform_field' or 'uniform_radiance'")
    rho = np.hypot(a, b) / NA
    Wm = np.zeros((n, n)) if W is None else np.asarray(W(rho, np.arctan2(b, a)), float) * np.ones((n, n))
    k = 2.0 * math.pi / (lam_nm * 1e-6)
    A = frac * amp * np.exp(1j * k * Wm) * (frac > 0)  # the Riemann sum's cell share inside the circle
    # power: sum |a|^2 dOmega = sum (share) |A / share|^2 gamma d^2; scaled to ``power``
    m = frac > 0
    p = float(np.sum(np.abs(A[m]) ** 2 / frac[m] * g[m]) * d * d)
    A *= math.sqrt(power / p)
    return Pupil(alpha=ax, beta=ax.copy(), A=A, W=np.where(m, Wm, np.nan), lam=float(lam_nm),
                 n_img=float(n_img), Q=np.zeros(3), power=float(power), info={"synthetic": True, "NA": NA},
                 cover=frac)


def _entrance(system, lam, obj_point, field_angle, n0):
    """The entrance grid: start points P (N, 3), directions D, the power per du dv, the grid's (u, v) indices and
    spacing du; for a point a grid on its sampling disc, for a plane wave a grid on a plane in front."""
    z0, z1, semi, _, _ = imaging._first_extent(system)
    if obj_point is not None:
        O = np.asarray(obj_point, float).reshape(1, 3)
        zs, c, rad = imaging.sampling_discs(system, O)
        cx, cy, rad = float(c[0, 0]), float(c[0, 1]), float(rad[0])
        zstart = None
    else:
        ax, ay = (float(field_angle), 0.0) if np.ndim(field_angle) == 0 else map(float, field_angle)
        Dw = np.array([math.tan(ax), math.tan(ay), 1.0])
        Dw /= np.linalg.norm(Dw)
        zstart = z0 - 1.0
        tx, ty = Dw[0] / Dw[2], Dw[1] / Dw[2]
        zc = 0.5 * (z0 + z1)
        cx, cy = -tx * (zc - zstart), -ty * (zc - zstart)
        rad = semi + math.hypot(tx, ty) * (z1 - z0) / 2.0 + 1e-9
        zs = zstart
    du = 2.0 * rad / (n0 - 1)
    g1 = (np.arange(n0) - (n0 - 1) / 2) * du
    U, V = np.meshgrid(g1, g1)
    keep = U ** 2 + V ** 2 <= (rad + du) ** 2
    iu, iv = np.meshgrid(np.arange(n0), np.arange(n0))
    return {"cx": cx, "cy": cy, "zs": zs, "du": du, "n0": n0, "keep": keep, "iu": iu[keep], "iv": iv[keep],
            "u": U[keep], "v": V[keep], "point": None if obj_point is None else O[0],
            "dir": None if obj_point is not None else Dw, "rad": rad}


def _zoom(ent, alive):
    """The entrance grid redrawn over the light that passes: a disc centred on the live nodes' bounding box, of the
    radius that holds every live node plus two of the old spacings (the passing region's edge lies within one
    spacing, a diagonal sqrt(2), of its outermost live node), with as many nodes across as before."""
    u, v = ent["u"][alive], ent["v"][alive]
    mu, mv = 0.5 * (u.min() + u.max()), 0.5 * (v.min() + v.max())
    rad = float(np.max(np.hypot(u - mu, v - mv))) + 2.0 * ent["du"]
    n0 = ent["n0"]
    du = 2.0 * rad / (n0 - 1)
    g1 = (np.arange(n0) - (n0 - 1) / 2) * du
    U, V = np.meshgrid(g1, g1)
    keep = U ** 2 + V ** 2 <= (rad + du) ** 2
    iu, iv = np.meshgrid(np.arange(n0), np.arange(n0))
    return dict(ent, cx=ent["cx"] + mu, cy=ent["cy"] + mv, du=du, keep=keep, iu=iu[keep], iv=iv[keep], u=U[keep],
                v=V[keep], rad=rad)


def _rays_at(system, lam, ent, u, v, polarization):
    """Trace rays of the entrance coordinates (u, v): returns (rays, power per du dv)."""
    u = np.asarray(u, float)
    v = np.asarray(v, float)
    if ent["point"] is not None:
        O = ent["point"]
        Q = np.stack([ent["cx"] + u, ent["cy"] + v, np.full(u.shape, ent["zs"])], axis=-1)
        d = Q - O
        r2 = np.einsum("ij,ij->i", d, d)
        dz = ent["zs"] - O[2]
        P = np.repeat(O[None], len(u), axis=0)
        D = d / np.sqrt(r2)[:, None]
        dens = dz * dz / (r2 * r2)
    else:
        Dw = ent["dir"]
        P = np.stack([ent["cx"] + u, ent["cy"] + v, np.full(u.shape, ent["zs"])], axis=-1)
        D = np.repeat(Dw[None], len(u), axis=0)
        dens = np.full(len(u), abs(Dw[2]))
    return R.trace(system, lam, P, D, polarization=polarization), dens


def _best_focus(P, D, p):
    """The plane z of the smallest power-weighted rms spot of straight rays (closed form: quadratic in z) and the
    centroid there."""
    tx, ty = D[:, 0] / D[:, 2], D[:, 1] / D[:, 2]
    x0, y0 = P[:, 0] - tx * P[:, 2], P[:, 1] - ty * P[:, 2]  # x = x0 + tx z
    w = p / p.sum()

    def cov(a, b):
        return np.sum(w * a * b) - np.sum(w * a) * np.sum(w * b)
    num = cov(x0, tx) + cov(y0, ty)
    den = cov(tx, tx) + cov(ty, ty)
    z = -num / den
    return z, np.array([np.sum(w * (x0 + tx * z)), np.sum(w * (y0 + ty * z)), z])


def _jacobian_grid(F, iu, iv, n0, alive_grid):
    """d(alpha, beta)/d(u, v) per entrance node (in grid steps) by central differences (one-sided at the edge)."""
    out = np.full((len(iu), 2, 2), np.nan)
    for axis, (di, dj) in enumerate(((1, 0), (0, 1))):  # du: along iu (columns), dv: along iv (rows)
        ip, jp = iu + di, iv + dj
        im, jm = iu - di, iv - dj
        okp = (ip < n0) & (jp < n0)
        okm = (im >= 0) & (jm >= 0)
        okp[okp] = alive_grid[jp[okp], ip[okp]]
        okm[okm] = alive_grid[jm[okm], im[okm]]
        Fp = np.full((len(iu), 2), np.nan)
        Fm = np.full((len(iu), 2), np.nan)
        Fp[okp] = F[jp[okp], ip[okp]]
        Fm[okm] = F[jm[okm], im[okm]]
        Fc = F[iv, iu]
        both = okp & okm
        out[both, :, axis] = (Fp[both] - Fm[both]) / 2.0
        only_p = okp & ~okm
        out[only_p, :, axis] = Fp[only_p] - Fc[only_p]
        only_m = okm & ~okp
        out[only_m, :, axis] = Fc[only_m] - Fm[only_m]
    return out


def pupil_field(system: R.System, lam_nm: float, obj_point=None, *, field_angle=None, image_point=None,
                n_grid: int = 64, entrance_factor: int = 2, polarization: str = "exact", tol: float = 1e-10,
                max_iter: int = 30) -> Pupil:
    """The pupil's field of a point (``obj_point`` (x, y, z) in front of the first surface, or a point at infinity
    in the direction of ``field_angle`` (rad: a number, the angle in the x-z plane; or (ax, ay), the direction
    (tan ax, tan ay, 1))), on an
    n_grid x n_grid grid of image-space direction cosines (module docstring). ``image_point``: Q as (x, y, z), or a
    plane z (Q the rays' centroid there), or None (the plane of the smallest rms spot and its centroid).
    ``entrance_factor``: the entrance grid is that many times finer than n_grid. Refused: ``rays.no_light``."""
    if (obj_point is None) == (field_angle is None):
        raise ValueError("give obj_point or field_angle")
    n = int(n_grid)
    if n < 8 or n % 2:
        raise ValueError("n_grid: an even number >= 8")
    lam = float(lam_nm)
    k = 2.0 * math.pi / (lam * 1e-6)
    n0 = entrance_factor * n + 1
    ent = _entrance(system, lam, obj_point, field_angle, n0)
    for _ in range(4):
        r, dens = _rays_at(system, lam, ent, ent["u"], ent["v"], polarization)
        al = r.alive
        if not al.any():
            raise coded(ValueError(T("no ray of the point passes the system")), "rays.no_light")
        # a first surface much wider than the light that passes (a spectacle lens before an eye's pupil): the grid is
        # redrawn over that light, so that every node of the aimed grid has entrance rays near it
        span = max(np.ptp(ent["u"][al]), np.ptp(ent["v"][al])) + 4.0 * ent["du"]
        if span >= ent["rad"]:
            break
        ent = _zoom(ent, al)
    n_out = r.n_out
    pw = dens * r.w * ent["du"] ** 2  # power of each entrance cell
    S, P = r.D, r.P
    if image_point is None:
        _, Q = _best_focus(P[al], S[al], pw[al])
    elif np.ndim(image_point) == 0:
        zq = float(image_point)
        t = (zq - P[al, 2]) / S[al, 2]
        Hx, Hy = P[al, 0] + t * S[al, 0], P[al, 1] + t * S[al, 1]
        Q = np.array([np.sum(pw[al] * Hx) / pw[al].sum(), np.sum(pw[al] * Hy) / pw[al].sum(), zq])
    else:
        Q = np.asarray(image_point, float).reshape(3)
    phase = r.opl + n_out * np.einsum("ij,ij->i", S, Q[None] - P)  # mm of optical path

    # -- the entrance grid's map (u, v) -> (alpha, beta) and the direct method's rays
    F = np.full((n0, n0, 2), np.nan)
    F[ent["iv"], ent["iu"]] = S[:, :2]
    alive_grid = np.zeros((n0, n0), bool)
    alive_grid[ent["iv"], ent["iu"]] = al
    F[~alive_grid] = np.nan
    J = _jacobian_grid(F, ent["iu"], ent["iv"], n0, alive_grid)  # per grid step
    detJ = np.abs(J[:, 0, 0] * J[:, 1, 1] - J[:, 0, 1] * J[:, 1, 0])  # d alpha d beta per cell
    gam = S[:, 2]
    good = al & np.isfinite(detJ) & (detJ > 0)
    dOm = detJ / np.abs(gam)
    wmean = np.sum(pw[good] * phase[good]) / pw[good].sum()
    rays_direct = {"alpha": S[good, 0], "beta": S[good, 1], "gamma": gam[good], "W": phase[good] - wmean,
                   "amp": np.sqrt(pw[good] * dOm[good]), "power": pw[good]}

    # -- the uniform (alpha, beta) grid and the aimed rays
    ac = np.sum(pw[al] * S[al, 0]) / pw[al].sum()
    bc = np.sum(pw[al] * S[al, 1]) / pw[al].sum()
    if obj_point is not None and abs(obj_point[0]) == 0.0 and abs(obj_point[1]) == 0.0:
        ac = bc = 0.0
    hw = max(np.max(np.abs(S[al, 0] - ac)), np.max(np.abs(S[al, 1] - bc)))
    d = hw / (n // 2 - 1)
    alpha = ac + (np.arange(n) - n // 2) * d
    beta = bc + (np.arange(n) - n // 2) * d
    TA, TB = np.meshgrid(alpha, beta)
    ta, tb = TA.ravel(), TB.ravel()
    # initial guesses: for every node the nearest live entrance ray (each ray offered to its nearest node and the
    # 8 around it; the entrance grid is finer than the nodes), corrected by that ray's grid Jacobian
    live = np.nonzero(good)[0]
    fi = (S[live, 0] - alpha[0]) / d
    fj = (S[live, 1] - beta[0]) / d
    best = np.full(n * n, -1)
    bestd = np.full(n * n, np.inf)
    for oi in (-1, 0, 1):
        for oj in (-1, 0, 1):
            ni = np.rint(fi).astype(int) + oi
            nj = np.rint(fj).astype(int) + oj
            ok_ = (ni >= 0) & (ni < n) & (nj >= 0) & (nj < n)
            node = nj[ok_] * n + ni[ok_]
            dist = (fi[ok_] - ni[ok_]) ** 2 + (fj[ok_] - nj[ok_]) ** 2
            order = np.argsort(-dist)  # the nearest written last
            node, dist, cand = node[order], dist[order], live[ok_][order]
            upd = dist < bestd[node]
            # among duplicates of a node the last (nearest) wins in fancy assignment
            bestd[node[upd]] = dist[upd]
            best[node[upd]] = cand[upd]
    u0 = np.full(ta.shape, np.nan)
    v0 = np.full(ta.shape, np.nan)
    has = (best >= 0) & (bestd <= 1.5 ** 2)
    jj = best[has]
    Jm = J[jj] / ent["du"]
    res = np.stack([ta[has] - S[jj, 0], tb[has] - S[jj, 1]], axis=1)
    det = Jm[:, 0, 0] * Jm[:, 1, 1] - Jm[:, 0, 1] * Jm[:, 1, 0]
    u0[has] = ent["u"][jj] + (Jm[:, 1, 1] * res[:, 0] - Jm[:, 0, 1] * res[:, 1]) / det
    v0[has] = ent["v"][jj] + (-Jm[:, 1, 0] * res[:, 0] + Jm[:, 0, 0] * res[:, 1]) / det
    act = np.nonzero(np.isfinite(u0))[0]
    uu, vv = u0[act], v0[act]
    conv = np.zeros(len(act), bool)
    h = 1e-6 * ent["du"]
    for _ in range(max_iter):
        todo = ~conv
        if not todo.any():
            break
        ii = np.nonzero(todo)[0]
        r0, _ = _rays_at(system, lam, ent, uu[ii], vv[ii], "sp")
        r1, _ = _rays_at(system, lam, ent, uu[ii] + h, vv[ii], "sp")
        r2, _ = _rays_at(system, lam, ent, uu[ii], vv[ii] + h, "sp")
        ok = r0.alive & r1.alive & r2.alive
        res = np.stack([r0.D[:, 0] - ta[act[ii]], r0.D[:, 1] - tb[act[ii]]], axis=1)
        Jx = np.stack([(r1.D[:, 0] - r0.D[:, 0]) / h, (r1.D[:, 1] - r0.D[:, 1]) / h], axis=1)
        Jy = np.stack([(r2.D[:, 0] - r0.D[:, 0]) / h, (r2.D[:, 1] - r0.D[:, 1]) / h], axis=1)
        det = Jx[:, 0] * Jy[:, 1] - Jy[:, 0] * Jx[:, 1]
        ok &= np.isfinite(det) & (det != 0)
        done = ok & (np.hypot(res[:, 0], res[:, 1]) <= tol * d)
        conv[ii[done]] = True
        st = ok & ~done
        dd = (Jy[st, 1] * res[st, 0] - Jy[st, 0] * res[st, 1]) / det[st]
        ee = (-Jx[st, 1] * res[st, 0] + Jx[st, 0] * res[st, 1]) / det[st]
        uu[ii[st]] -= dd
        vv[ii[st]] -= ee
        dead = ~ok
        uu[ii[dead]] = np.nan  # a node whose ray is stopped lies outside the pupil
        conv[ii[dead]] = True
    fin = np.isfinite(uu)
    a_idx, uu, vv = act[fin], uu[fin], vv[fin]
    rr, dens_n = _rays_at(system, lam, ent, uu, vv, polarization)
    r1, _ = _rays_at(system, lam, ent, uu + h, vv, "sp")
    r2, _ = _rays_at(system, lam, ent, uu, vv + h, "sp")
    ok = rr.alive & r1.alive & r2.alive
    miss = np.hypot(rr.D[:, 0] - ta[a_idx], rr.D[:, 1] - tb[a_idx])
    ok &= miss <= 1e3 * tol * d
    det = np.abs((r1.D[:, 0] - rr.D[:, 0]) * (r2.D[:, 1] - rr.D[:, 1])
                 - (r2.D[:, 0] - rr.D[:, 0]) * (r1.D[:, 1] - rr.D[:, 1])) / (h * h)
    g_n = rr.D[:, 2]
    I_out = dens_n * rr.w * np.abs(g_n) / np.where(ok, det, 1.0)  # dP / dOmega
    ph = rr.opl + n_out * np.einsum("ij,ij->i", rr.D, Q[None] - rr.P)
    A = np.zeros(n * n, complex)
    Wg = np.full(n * n, np.nan)
    sel = a_idx[ok]
    Wg[sel] = ph[ok] - wmean
    A[sel] = np.sqrt(I_out[ok]) / np.abs(g_n[ok]) * np.exp(1j * k * Wg[sel])
    A = A.reshape(n, n)
    Wg = Wg.reshape(n, n)
    power = float(pw[al].sum())
    info = {"nodes_inside": int(ok.sum()), "nodes_lost": int((~ok).sum()), "max_miss": float(miss[ok].max()) if ok.any() else np.nan,
            "entrance_rays": int(len(al)), "entrance_alive": int(al.sum()), "power_grid": float(np.sum(I_out[ok] * d * d / np.abs(g_n[ok])))}
    return Pupil(alpha=alpha, beta=beta, A=A, W=Wg, lam=lam, n_img=float(n_out), Q=Q, power=power,
                 rays=rays_direct, info=info)


# --- the PSF ------------------------------------------------------------------------------------------------------
@dataclass
class PSF:
    """``I`` (n_dz, m, m): the irradiance (power per mm^2; the traced power of the source integrates to ``power``)
    on the planes z = Q_z + dz normal to the axis, at x = Q_x + ``x``, y = Q_y + ``y`` (mm; node j at
    (j - m // 2) dx); ``strehl`` (n_dz,): the irradiance at Q's normal over that of the same pupil without
    aberration in focus; ``dz``, ``dx``, ``Q``, ``power``, ``lam``."""

    I: np.ndarray
    x: np.ndarray
    y: np.ndarray
    dx: float
    dz: np.ndarray
    Q: np.ndarray
    power: float
    strehl: np.ndarray
    lam: float
    window: float


def _phase_check(pupil: Pupil, dz: float, limit: float):
    k = 2.0 * math.pi / (pupil.lam * 1e-6)
    m = pupil.inside
    Phi = np.where(m, k * np.nan_to_num(pupil.W) + k * pupil.n_img * pupil.gamma * dz, np.nan)
    steps = []
    for ax in (0, 1):
        dP = np.diff(Phi, axis=ax)
        steps.append(np.nanmax(np.abs(dP)) if np.isfinite(dP).any() else 0.0)
    worst = max(steps)
    if worst > limit:
        raise coded(ValueError(T("the pupil grid is too coarse for the wavefront: a phase step of {s:.3g} rad between "
                                 "neighbouring nodes (at most {lim:.3g}); use about {n:d} nodes",
                                 s=float(worst), lim=float(limit),
                                 n=int(2 * math.ceil(len(pupil.alpha) * worst / limit / 2)))), "psf.sampling")
    return worst


def psf(pupil: Pupil, dz=0.0, *, M: int | None = None, crop: int | None = None, check: bool = True) -> PSF:
    """The PSF on the planes ``dz`` (mm, a number or a list) behind Q, by a zero-padded FFT of the pupil (module
    docstring): ``M`` the FFT size (default 4 n; the sampling dx = lam / (n' M d), the window lam / (n' d) whatever
    M), ``crop`` the central part returned. ``check``: refuse an undersampled phase (``psf.sampling``)."""
    n = len(pupil.alpha)
    M = 4 * n if M is None else int(M)
    if M < n:
        raise ValueError("M >= the pupil's grid")
    dzs = np.atleast_1d(np.asarray(dz, float))
    lam_mm = pupil.lam * 1e-6
    k = 2.0 * math.pi / lam_mm
    d = pupil.d
    dx = lam_mm / (pupil.n_img * M * d)
    g = pupil.gamma
    inside = pupil.inside
    p_scal = pupil.scalar_power()  # the integral of |U|^2 before scaling
    scale = pupil.power / p_scal if p_scal > 0 else 0.0
    c = crop if crop is not None else M
    out = np.empty((len(dzs), c, c))
    st = np.empty(len(dzs))
    for i, z in enumerate(dzs):
        if check:
            _phase_check(pupil, z, math.pi / 2)
        Az = pupil.A * np.exp(1j * k * pupil.n_img * g * z) * inside
        buf = np.zeros((M, M), complex)
        # node i (index i - n//2 from the centre) goes to FFT frequency index (i - n//2) mod M
        idx = (np.arange(n) - n // 2) % M
        buf[np.ix_(idx, idx)] = Az
        U = np.fft.fftshift(np.fft.ifft2(buf)) * (M * M) * (pupil.n_img / lam_mm) * d * d
        I = np.abs(U) ** 2 * scale
        h0 = M // 2 - c // 2
        out[i] = I[h0:h0 + c, h0:h0 + c]
        st[i] = float(np.abs(np.sum(Az)) ** 2 / np.sum(np.abs(pupil.A)) ** 2) if inside.any() else np.nan
    xs = (np.arange(c) - c // 2) * dx
    return PSF(I=out, x=xs, y=xs.copy(), dx=dx, dz=dzs, Q=pupil.Q.copy(), power=pupil.power, strehl=st,
               lam=pupil.lam, window=lam_mm / (pupil.n_img * d))


def psf_field(pupil: Pupil, dz: float = 0.0, M: int | None = None) -> tuple:
    """The complex field U (M, M) of ``psf`` on one plane (same scale: |U|^2 = I) and its spacing dx; the carrier
    exp(i k n' (alpha_c x + beta_c y)) of an off-axis pupil's centre is left out."""
    n = len(pupil.alpha)
    M = 4 * n if M is None else int(M)
    lam_mm = pupil.lam * 1e-6
    k = 2.0 * math.pi / lam_mm
    d = pupil.d
    g = pupil.gamma
    scale = pupil.power / pupil.scalar_power()
    Az = pupil.A * np.exp(1j * k * pupil.n_img * g * dz) * pupil.inside
    buf = np.zeros((M, M), complex)
    idx = (np.arange(n) - n // 2) % M
    buf[np.ix_(idx, idx)] = Az
    U = np.fft.fftshift(np.fft.ifft2(buf)) * (M * M) * (pupil.n_img / lam_mm) * d * d * math.sqrt(scale)
    return U, lam_mm / (pupil.n_img * M * d)


def psf_direct(pupil: Pupil, x, y, dz: float = 0.0, chunk: int = 2_000_000) -> np.ndarray:
    """The second method: the irradiance at the points (Q_x + x, Q_y + y, Q_z + dz) (x, y arrays of one shape, mm)
    as a direct sum over the entrance grid's rays (module docstring), scaled to the traced power like ``psf``."""
    if pupil.rays is None:
        raise ValueError("psf_direct needs a pupil traced from a system (pupil_field)")
    rd = pupil.rays
    lam_mm = pupil.lam * 1e-6
    k = 2.0 * math.pi / lam_mm
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    shp = x.shape
    xf, yf = x.ravel(), y.ravel()
    base = rd["amp"] * np.exp(1j * k * (rd["W"] + pupil.n_img * rd["gamma"] * dz))
    kn = k * pupil.n_img
    U = np.empty(len(xf), complex)
    per = max(1, chunk // len(base))
    for c0 in range(0, len(xf), per):
        ph = kn * (np.outer(xf[c0:c0 + per], rd["alpha"]) + np.outer(yf[c0:c0 + per], rd["beta"]))
        U[c0:c0 + per] = np.exp(1j * ph) @ base
    U *= pupil.n_img / lam_mm
    # the same scaling as psf: power / sum (dP / gamma) — here sum over rays of dP / gamma
    p_scal = float(np.sum(rd["power"] / rd["gamma"]))
    scale = float(np.sum(rd["power"])) / p_scal
    return (np.abs(U) ** 2 * scale).reshape(shp)


def strehl(pupil: Pupil, dz: float = 0.0) -> float:
    """The Strehl ratio at Q's normal on the plane dz: |sum A exp(i k n' gamma dz)|^2 / (sum |A|)^2."""
    k = 2.0 * math.pi / (pupil.lam * 1e-6)
    Az = pupil.A * np.exp(1j * k * pupil.n_img * pupil.gamma * dz) * pupil.inside
    return float(np.abs(Az.sum()) ** 2 / np.sum(np.abs(pupil.A)) ** 2)
