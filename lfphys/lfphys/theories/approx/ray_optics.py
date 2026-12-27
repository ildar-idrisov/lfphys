# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Geometrical (ray) optics in the paraxial matrix form: a ray is (height y, angle theta); elements act by 2x2 ray
transfer (ABCD) matrices. Snell's law n1 sin t1 = n2 sin t2 exactly; the matrices use small angles.

**Systems of ``core.optics.rays``** (EX3, design ``sources/explore_EX3_lenses_2026-11-29_design.md`` §3.8): the first-
and third-order optics of the same centred systems the core traces exactly — the school's laws as references.

* ``paraxial_matrix``: the matrix of a system (angles in the media, ``interface``, ``free``) between two planes; a conic
  surface acts by its vertex curvature; a stop by nothing. For the matrix M = [[A, B], [C, D]] from the first to the
  last vertex (det M = n / n'): the power P = -n' C; the rear focal length f' = n' / P (from H' to F'), the front one
  f = n / P (from F to H); BFL = -A / C (last vertex to F'), FFL = -D / C (F to the first vertex, positive when F lies
  before it); the nodal points N, N' lie (n' - n) / P beyond H, H' (``cardinal_points``).
* ``image``: the paraxial image of an object plane, by the matrix from it to the last vertex: the image lies -B / D
  beyond the last vertex (before it: a virtual image), the transverse magnification is the matrix's A there.
* ``thick_lens_f``: Gullstrand's formula for a lens in air, 1 / f = (n - 1) [1/R1 - 1/R2 + (n - 1) t / (n R1 R2)];
  ``lensmaker_f``: the thin lens, 1 / f = (n - 1) (1/R1 - 1/R2) (the school's formula).
* ``seidel``: Seidel's sums S_I … S_V of a centred system of spheres and conics in the form of Welford (Aberrations of
  Optical Systems, 1986; the book's text was not read for EX3: the forms were compared with the open implementation of
  rayoptics 0.9.8, parax/thirdorder.py, BSD-3, and every coefficient is verified against exact rays): with the paraxial marginal ray (y, u) from the axial object point to the rim of the
  aperture stop and the chief ray (ybar, ubar) from the object's height (or field angle, ubar = tan) through the stop's
  centre, A = n (u + y c), Abar = n (ubar + ybar c), the Lagrange invariant H = n (ubar y - u ybar), per refracting
  surface S_I = -A^2 y D(u/n), S_II = -A Abar y D(u/n), S_III = -Abar^2 y D(u/n), S_IV = -H^2 c D(1/n),
  S_V = -Abar^3 y D(1/n^2) + Abar c ybar (H + Abar y) D(1/n) (the form (Abar / A)(S_III + S_IV) rewritten without A,
  derived in the docstring of ``seidel``; D(x) = x' - x), and a conic's terms K c^3 y^4 (n' - n) times 1, ybar / y,
  (ybar / y)^2, 0, (ybar / y)^3. ``seidel_transverse``: the third-order ray aberrations in the paraxial image plane,
  d_eta = [S_I rho^3 cos phi + S_II H rho^2 (2 + cos 2 phi) + (3 S_III + S_IV) H^2 rho cos phi + S_V H^3] / (2 n' u'),
  d_xi = [S_I rho^3 sin phi + S_II H rho^2 sin 2 phi + (S_III + S_IV) H^2 rho sin phi] / (2 n' u') (rho, phi the
  normalised pupil coordinates at the stop, H the normalised field, u' the marginal ray's last slope dy/dz: with the
  slope as the angle the overall sign is +, as the real rays give it: a marginal ray crossing the axis LSA before the
  paraxial focus meets the paraxial plane at u' LSA, and LSA = S_I rho^2 / (2 n' u'^2)). Checked against the exact
  rays of ``core.optics.rays``: every coefficient by the small-aperture and small-field limit of real rays agrees to
  < 1e-9 (tests).

**Flat boundaries, exactly** (AB3, design ``sources/explore_AB3_2026-12-25_design.md`` §S35.4; angles here in degrees,
as their arguments' names say; no small angles): ``lateral_shift``, a ray through a plate with parallel faces;
``apparent_depth``, where a point under a flat surface is seen: narrow pencils of rays at an angle cross in two
places, the tangential and the sagittal image (Coddington's equations at a plane). """

from __future__ import annotations

import math

import numpy as np

from lfphys.codes import coded
from lfphys.core.optics import rays as _rays
from lfphys.i18n import T

ABOUT = {
    "layer": "theories", "kind": "approximation",
    "title": T("Ray (geometrical) optics: Snell's law and ABCD matrices"),
    "statement": T("A ray is a height and an angle; free space, a thin lens and refraction at an interface are 2×2 "
                   "matrices; the lens formula 1/s + 1/s' = 1/f. For a system of real lenses: the focal lengths, "
                   "the focal, principal and nodal points, the paraxial image and its magnification, Gullstrand's "
                   "thick-lens formula and the thin lens's lensmaker formula, Seidel's third-order aberration sums. At "
                   "flat boundaries: the lateral shift by a plate and the apparent depth of a point seen at an angle."),
    "validity": T("sizes ≫ λ (no diffraction); the matrices: small angles (paraxiality); Seidel's sums: the third "
                  "order in the aperture and the field; the lateral shift: any angle; the apparent depth: any angle, a "
                  "pupil small against the distance"),
    "basis": [T("Born & Wolf, Principles of Optics, ch. 3–4"),
              T("Seidel's sums in the form used by Welford (Aberrations of Optical Systems, 1986) and by rayoptics "
                "(parax/thirdorder.py); every coefficient verified against exact rays")],
    "conflicts": [T("lfphys.core.optics: wave optics: diffraction and interference, which rays do not give"),
                  T("lfphys.core.optics.rays: the exact rays, of which these are the first- and third-order terms "
                    "(the aberrations of higher orders; a thick lens compared with the thin one)")],
}


def snell(n1: float, n2: float, theta1: float) -> float | None:
    s = n1 * math.sin(theta1) / n2
    return math.asin(s) if abs(s) <= 1 else None  # None: total internal reflection


def _refracted(n_from: float, n_to: float, alpha_deg: float) -> tuple[float, float]:
    """(alpha, gamma) in radians: the incidence and the refracted angle behind a flat boundary; refused from the
    critical angle on (at it, to round-off, the refracted ray runs along the boundary)."""
    if not (0 < n_from < math.inf and 0 < n_to < math.inf and 0.0 <= alpha_deg < 90.0):
        raise coded(ValueError(T("finite indices > 0 and an angle of incidence from 0 to below 90° are needed (given: "
                                 "{alpha}°)", alpha=float(alpha_deg))), "refraction.bad_input")
    a = math.radians(alpha_deg)
    g = snell(n_from, n_to, a)
    if g is None or math.cos(g) < 1e-7:
        raise coded(ValueError(T("at {alpha}° the light is totally reflected: no refracted ray",
                                 alpha=float(alpha_deg))), "refraction.total_reflection")
    return a, g


def lateral_shift(n: float, t: float, alpha_deg: float) -> float:
    """The distance between a ray's straight continuation and the ray that has gone through a plate of thickness ``t``
    with parallel faces, of index ``n`` relative to its surroundings, at the incidence ``alpha_deg`` (degrees): t
    sin(alpha - gamma) / cos gamma, sin gamma = sin alpha / n (t's unit; exact at any angle; negative for n < 1: to
    the other side)."""
    if not (t >= 0 and math.isfinite(t)):
        raise coded(ValueError(T("a finite thickness t ≥ 0 is needed")), "refraction.bad_input")
    a, g = _refracted(1.0, n, alpha_deg)
    return t * math.sin(a - g) / math.cos(g)


def apparent_depth(H: float, n1: float, n2: float, theta_deg: float) -> tuple[float, float, float]:
    """Where an eye in a medium of index ``n2`` sees a point at the depth ``H`` below the flat surface of a medium
    ``n1``, along a ray that leaves the surface at ``theta_deg`` (degrees, in n2, from the normal): (tangential,
    sagittal, offset), the depths below the surface (H's unit) of the two places where narrow pencils of the rays,
    produced backwards, cross, and the sideways shift of the tangential one from the point towards the eye.

    With n = n1 / n2 and sin alpha = sin theta / n the angle in n1: the tangential image (rays spread in the plane of
    incidence: two eyes one above the other) at H cos^3 theta / (n cos^3 alpha), offset H tan alpha - tangential tan
    theta; the sagittal one (rays spread across it: two eyes side by side) at H tan alpha / tan theta on the normal
    through the point (offset 0). Both are H / n at 0 degrees, the school's formula. Exact at any angle for a pupil
    small against the distance; seen from the denser medium (n2 > n1) below the critical angle."""
    if not (H > 0 and math.isfinite(H)):
        raise coded(ValueError(T("a finite depth H > 0 is needed")), "refraction.bad_input")
    th, al = _refracted(n2, n1, theta_deg)
    n = n1 / n2
    if th == 0.0:
        return H / n, H / n, 0.0
    tang = H * math.cos(th) ** 3 / (n * math.cos(al) ** 3)
    return tang, H * math.tan(al) / math.tan(th), H * math.tan(al) - tang * math.tan(th)


def free(d: float) -> np.ndarray:
    return np.array([[1.0, d], [0.0, 1.0]])


def thin_lens(f: float) -> np.ndarray:
    return np.array([[1.0, 0.0], [-1.0 / f, 1.0]])


def interface(n1: float, n2: float, R: float = math.inf) -> np.ndarray:
    """Refraction at a spherical surface of radius R (inf: plane); angles in the media."""
    return np.array([[1.0, 0.0], [(n1 - n2) / (n2 * R) if math.isfinite(R) else 0.0, n1 / n2]])


def system(*mats) -> np.ndarray:
    """Matrices in the order the light meets them."""
    M = np.eye(2)
    for m in mats:
        M = m @ M
    return M


def image_distance(f: float, s: float) -> float:
    return 1.0 / (1.0 / f - 1.0 / s)


# --- systems of core.optics.rays (EX3) ----------------------------------------------------------------------------
def _steps(sys_):
    if sys_.has_mirrors:
        raise ValueError("the paraxial functions take systems without mirrors")
    return sys_.forward.steps


def paraxial_matrix(sys_, lam: float, z_from: float | None = None, z_to: float | None = None) -> np.ndarray:
    """The ray transfer matrix (angles in the media) of a ``core.optics.rays.System`` at the wavelength lam (nm)
    from the plane z_from (default: the first vertex) to the plane z_to (default: the last vertex)."""
    S = sys_.surfaces
    steps = _steps(sys_)
    z0 = S[0].z if z_from is None else z_from
    mats, zprev = [], z0
    for st in steps:
        s = S[st.k]
        mats.append(free(s.z - zprev))
        zprev = s.z
        if st.action == "refract":
            mats.append(interface(st.before.n(lam), st.after.n(lam), s.R))
    mats.append(free((S[-1].z if z_to is None else z_to) - zprev))
    return system(*mats)


def cardinal_points(sys_, lam: float) -> dict:
    """The cardinal points of a system at lam (nm), positions z in mm: dict(P (power, 1/mm), efl = 1/P, f (front
    focal length n/P, from F to H), fp (rear, n'/P, from H' to F'), bfl, ffl, z_F, z_Fp, z_H, z_Hp, z_N, z_Np, n, np
    (the object and image media's indices), M (the matrix between the vertices)). An afocal system (P = 0) has no
    focal points: their entries are inf."""
    S = sys_.surfaces
    M = paraxial_matrix(sys_, lam)
    A, B, C, D = M[0, 0], M[0, 1], M[1, 0], M[1, 1]
    n, n_ = sys_.medium_in.n(lam), sys_.medium_out.n(lam)
    P = -n_ * C
    if P == 0:
        inf = math.inf
        return dict(P=0.0, efl=inf, f=inf, fp=inf, bfl=inf, ffl=inf, z_F=-inf, z_Fp=inf, z_H=math.nan,
                    z_Hp=math.nan, z_N=math.nan, z_Np=math.nan, n=n, np=n_, M=M)
    bfl, ffl = -A / C, -D / C
    f, fp = n / P, n_ / P
    z_Fp, z_F = S[-1].z + bfl, S[0].z - ffl
    z_Hp, z_H = z_Fp - fp, z_F + f
    shift = (n_ - n) / P
    return dict(P=P, efl=1.0 / P, f=f, fp=fp, bfl=bfl, ffl=ffl, z_F=z_F, z_Fp=z_Fp, z_H=z_H, z_Hp=z_Hp,
                z_N=z_H + shift, z_Np=z_Hp + shift, n=n, np=n_, M=M)


def image(sys_, lam: float, z_obj: float) -> dict:
    """The paraxial image of the object plane z_obj (mm; -inf: an object at infinity) at lam (nm): dict(z (the image
    plane), m (the transverse magnification; None for an object at infinity, whose image lies in the rear focal
    plane), virtual (the image lies before the last vertex: the rays leave diverging), M (the matrix from the object
    plane, or from the first vertex, to the last vertex))."""
    S = sys_.surfaces
    if math.isinf(z_obj):
        cp = cardinal_points(sys_, lam)
        return dict(z=cp["z_Fp"], m=None, virtual=cp["bfl"] < 0, M=cp["M"])
    M = paraxial_matrix(sys_, lam, z_from=z_obj)
    if M[1, 1] == 0:  # the object in the front focal plane: the image at infinity
        return dict(z=math.inf, m=math.inf, virtual=False, M=M)
    d_ = -M[0, 1] / M[1, 1]
    return dict(z=S[-1].z + d_, m=M[0, 0] + d_ * M[1, 0], virtual=d_ < 0, M=M)


def thick_lens_f(n: float, R1: float, R2: float, t: float) -> float:
    """Gullstrand's thick-lens focal length of a lens of index n in air (mm): 1/f = (n - 1)[1/R1 - 1/R2 + (n - 1) t /
    (n R1 R2)] (R = inf: flat)."""
    c1 = 0.0 if math.isinf(R1) else 1.0 / R1
    c2 = 0.0 if math.isinf(R2) else 1.0 / R2
    P = (n - 1.0) * (c1 - c2 + (n - 1.0) * t * c1 * c2 / n)
    return math.inf if P == 0 else 1.0 / P


def lensmaker_f(n: float, R1: float, R2: float) -> float:
    """The thin lens's focal length in air (mm): 1/f = (n - 1)(1/R1 - 1/R2) (the school's lensmaker formula)."""
    return thick_lens_f(n, R1, R2, 0.0)


def _par_trace(sys_, lam, y, u, z_start):
    """A paraxial ray (y, u in the object medium at the plane z_start) through the forward path: per step the height
    at the vertex, the angle and index before and after, the curvature, the conic constant and the action."""
    S = sys_.surfaces
    out, zprev = [], z_start
    for st in _steps(sys_):
        s = S[st.k]
        y = y + u * (s.z - zprev)
        zprev = s.z
        n1 = st.before.n(lam)
        if st.action == "refract":
            n2 = st.after.n(lam)
            u2 = (n1 * u - y * s.c * (n2 - n1)) / n2
        else:
            n2, u2 = n1, u
        out.append((y, u, u2, n1, n2, s.c, s.K, st.action))
        u = u2
    return out, y, u


def aperture_stop(sys_, lam: float, z_obj: float) -> int:
    """The index of the surface that limits the axial beam from the object plane z_obj (-inf: infinity): the
    smallest ratio of the clear semi-diameter to the paraxial marginal ray's height."""
    S = sys_.surfaces
    if math.isinf(z_obj):
        rows, _, _ = _par_trace(sys_, lam, 1.0, 0.0, S[0].z)
    else:
        rows, _, _ = _par_trace(sys_, lam, 0.0, 1.0, z_obj)
    ratios = [S[k].semi / abs(r[0]) if r[0] != 0 else math.inf for k, r in enumerate(rows)]
    return int(np.argmin(ratios))


def seidel(sys_, lam: float, z_obj: float, h_obj: float = 0.0, field_angle: float = 0.0,
           stop: int | None = None) -> dict:
    """Seidel's sums of a ``core.optics.rays.System`` at lam (nm) for the object plane z_obj (-inf: infinity), the
    full field h_obj (mm; for an object at infinity ``field_angle`` in rad, ubar = tan) and the aperture stop ``stop``
    (default: ``aperture_stop``; the marginal ray fills it). Returns dict(S (S_I … S_V), per_surface (rows of the
    five), H (the Lagrange invariant), n_img, u_img (the marginal ray's last angle), y_m, u_m (the marginal ray at the
    first vertex), ybar, ubar (the chief ray there), stop, z_img (the paraxial image plane)).

    S_V without A in a denominator: with D(u/n) = A D(1/n^2) - y c D(1/n) (from A = n(u + y c) = n'(u' + y c)) and
    Abar y - A ybar = H, (Abar / A)(S_III + S_IV) = -Abar^3 y D(1/n^2) + (Abar / A) c D(1/n) (Abar^2 y^2 - H^2), and
    Abar^2 y^2 - H^2 = A ybar (Abar y + H)."""
    S = sys_.surfaces
    stop = aperture_stop(sys_, lam, z_obj) if stop is None else stop
    semi = S[stop].semi
    if math.isinf(z_obj):
        z0 = S[0].z
        rows, _, _ = _par_trace(sys_, lam, 1.0, 0.0, z0)
        ym, um = semi / rows[stop][0], 0.0
        ub = math.tan(field_angle)
        rb, _, _ = _par_trace(sys_, lam, 0.0, 1.0, z0)
        yb = -ub * rb[stop][0] / rows[stop][0]  # the chief ray at z0 through the stop's centre (heights are linear)
    else:
        z0 = z_obj
        rows, _, _ = _par_trace(sys_, lam, 0.0, 1.0, z0)
        ym, um = 0.0, semi / rows[stop][0]
        ra, _, _ = _par_trace(sys_, lam, h_obj, 0.0, z0)
        rb, _, _ = _par_trace(sys_, lam, 0.0, 1.0, z0)
        yb, ub = h_obj, -ra[stop][0] / rb[stop][0]
    mar, y_end, u_end = _par_trace(sys_, lam, ym, um, z0)
    chi, _, _ = _par_trace(sys_, lam, yb, ub, z0)
    n0 = sys_.medium_in.n(lam)
    H = n0 * (ub * ym - um * yb)
    per = []
    for (y, u, u2, n1, n2, c, K, act), (yb_, ubr, ub2, _, _, _, _, _) in zip(mar, chi):
        if act != "refract":
            per.append((0.0, 0.0, 0.0, 0.0, 0.0))
            continue
        A, Ab = n1 * (u + y * c), n1 * (ubr + yb_ * c)
        d_un = u2 / n2 - u / n1
        d_1n = 1.0 / n2 - 1.0 / n1
        d_1n2 = 1.0 / n2 ** 2 - 1.0 / n1 ** 2
        s1, s2, s3 = -A * A * y * d_un, -A * Ab * y * d_un, -Ab * Ab * y * d_un
        s4 = -H * H * c * d_1n
        s5 = -Ab ** 3 * y * d_1n2 + Ab * c * yb_ * (H + Ab * y) * d_1n
        if K != 0.0 and c != 0.0:
            a4 = K * c ** 3 * (n2 - n1)
            s1 += a4 * y ** 4
            s2 += a4 * yb_ * y ** 3
            s3 += a4 * yb_ ** 2 * y ** 2
            s5 += a4 * yb_ ** 3 * y
        per.append((s1, s2, s3, s4, s5))
    per = np.array(per)
    n_img = sys_.medium_out.n(lam)
    return dict(S=per.sum(axis=0), per_surface=per, H=H, n_img=n_img, u_img=u_end, y_m=ym, u_m=um, ybar=yb, ubar=ub,
                stop=stop, z_img=S[-1].z - y_end / u_end if u_end != 0 else math.inf)


def seidel_transverse(sd: dict, rho, phi, H) -> tuple:
    """The third-order transverse ray aberrations (d_xi, d_eta) in the paraxial image plane (mm) of ``seidel``'s sums
    ``sd`` for the normalised pupil coordinates rho (0 … 1), phi (from the meridional y axis) and the normalised field
    H (module docstring)."""
    S1, S2, S3, S4, S5 = sd["S"]
    k = 1.0 / (2.0 * sd["n_img"] * sd["u_img"])
    rho, phi, H = np.asarray(rho, float), np.asarray(phi, float), np.asarray(H, float)
    d_eta = k * (S1 * rho ** 3 * np.cos(phi) + S2 * H * rho ** 2 * (2 + np.cos(2 * phi))
                 + (3 * S3 + S4) * H ** 2 * rho * np.cos(phi) + S5 * H ** 3)
    d_xi = k * (S1 * rho ** 3 * np.sin(phi) + S2 * H * rho ** 2 * np.sin(2 * phi) + (S3 + S4) * H ** 2 * rho * np.sin(phi))
    return d_xi, d_eta
