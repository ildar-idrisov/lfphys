# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Exact (real) rays through a centred sequential system of quadric surfaces: Snell's law in 3-D, apertures, total
internal reflection, the Fresnel power factors of every surface with the polarisation carried exactly, the bulk
absorption of every glass path, the optical and the group path (EX3, design
``sources/explore_EX3_lenses_2026-11-29_design.md`` §3.1, §3.5, §4.1). Units: mm for lengths, nm for wavelengths.

**Surfaces.** A surface is a quadric of revolution about the z axis with its vertex at z_v; in vertex coordinates
(x, y, z - z_v) it is F = c (x^2 + y^2 + (1 + K) z^2) - 2 z = 0 with c = 1/R (R > 0: the centre of curvature to the
right, +z; R = inf a plane) and K the conic constant (0 a sphere, -1 a paraboloid, < -1 a hyperboloid, between -1 and
0 a prolate and > 0 an oblate ellipsoid). Only the sheet through the vertex is the surface: the points with
1 - (1 + K) c z >= 0, where z = c r^2 / (1 + sqrt(1 - (1 + K) c^2 r^2)) is the sag at the height r. A clear
semi-diameter limits it; the surface must exist up to it, 1 - (1 + K) c^2 semi^2 > 0 (for a sphere |R| > semi; refused
otherwise, ``rays.radius_small``). Outside its clear aperture a ray is stopped (the lens's mount is opaque: stated).

**The intersection.** A ray p + t d meets the quadric where a t^2 + b t + q = 0 with a = c (d_x^2 + d_y^2 + (1 + K)
d_z^2), b = 2 c (p_x d_x + p_y d_y + (1 + K) p_z d_z) - 2 d_z, q = c (p_x^2 + p_y^2 + (1 + K) p_z^2) - 2 p_z (vertex
coordinates). Both roots are formed without cancellation, t_1 = 2 q / (-b - sgn(b) sqrt(b^2 - 4 a q)) and
t_2 = (-b - sgn(b) sqrt(b^2 - 4 a q)) / (2 a) (t_1 tends to -p_z / d_z as c -> 0); the ray meets the surface at the
smallest t >= -1e-9 mm whose point lies on the vertex sheet. [The design's prototype took t_1 always: the root
nearest the start, which for a concave surface met from outside its sphere is on the far sheet; tests.] No root on
the sheet ahead of the ray: the ray misses (``MISSED``).

**Refraction.** The unit normal N = grad F / |grad F|, grad F = (c x, c y, c (1 + K) z - 1), is oriented along the
ray (N . d > 0); with mu = n_1 / n_2, cos i = N . d, sin^2 i = |d x N|^2 (exact for small angles):
d' = mu d + (cos t - mu cos i) N, cos t = sqrt(1 - mu^2 sin^2 i); mu^2 sin^2 i > 1 is total internal reflection
(the ray stops there, ``TIR``, unless a ghost path reflects it). A reflection: d' = d - 2 cos i N.

**The polarisation and the Fresnel factors.** At every surface s = d x N / |d x N| is normal to the plane of
incidence, and every wave's p unit vector is p = s x k (incident, transmitted and reflected): with these vectors the
amplitude ratios are Born & Wolf's (§1.5.2) r_s = (n_1 cos i - n_2 cos t) / (n_1 cos i + n_2 cos t),
t_s = 2 n_1 cos i / (n_1 cos i + n_2 cos t), r_p = (n_2 cos i - n_1 cos t) / (n_2 cos i + n_1 cos t),
t_p = 2 n_1 cos i / (n_2 cos i + n_1 cos t) (derived here from the continuity of the tangential E and H, as
``interfaces``' docstring; the tests check the continuity on random skew rays). A transmitted amplitude is scaled by
sqrt(n_2 cos t / (n_1 cos i)), so that its square is the power factor T = n_2 cos t |t|^2 / (n_1 cos i) of a ray tube
(T_s = 4 n_1 n_2 cos i cos t / (n_1 cos i + n_2 cos t)^2 and likewise T_p: no cancellation); a reflected one is r.
Each ray carries two such fields, started as two orthonormal vectors normal to it; the unpolarised lamp's power
factor is the mean of their squared norms at the end (``Rays.T``), exact for skew rays, whose plane of incidence turns
from surface to surface. ``Rays.Ts`` and ``Rays.Tp`` are the products of every surface's own T_s and T_p; their mean
is the exact value for meridional rays only (``polarization="sp"`` uses it: faster, its error measured in the tests and
stated by the design's worlds). The indices in these factors are the real parts n of n + i kappa (in the engine's
glasses kappa / n < 1.1e-6 at 400-700 nm and < 1e-5 at the ends of their data, N-SF66 at 400 nm and N-LAK9 at
2500 nm: an error O((kappa / n)^2)); the absorption is the bulk factor exp(-4 pi kappa L / lam) of every path L in
a medium (``Rays.tau``, as ``materials.internal_transmittance``). A ``mirror`` surface is an ideal reflector (R = 1;
r_s = -1, r_p = +1, a perfect conductor's: stated).

**Media.** ``Medium``: the real index n(lam), dn/dlam (per nm) and kappa(lam); the group index n_g = n - lam dn/dlam.
``Material`` takes them from ``core.optics.materials`` (the SCHOTT glasses: lam in air and n relative to air, so the
bench stands in air of n = 1, ``AIR``; the 2.7e-4 of air itself is inside that convention, stated by the design);
``Constant`` is a medium without dispersion (an idealisation where it is used for a real glass; the tests' reference
media). ``ModelGlass`` is a declared glass of a chosen n_d and Abbe number nu_d (Buchdahl's quadratic dispersion
formula through them and SCHOTT's normal line of P_g,F; EX3 E-L4): an idealisation, flagged by ``idealised``, never a
real material. A theory's medium (the eye's Cauchy media, ``theories.models``) subclasses ``Medium``.

**Paths.** ``trace`` follows the system's forward path (every surface once, in order: refraction, a ``stop`` that
only clips — an iris, a screen, a retina —, or a ``mirror``) or any ``Path``; ``ghost_paths`` gives the two-reflection
paths (reflected at surface i, back to surface j < i, reflected forward again), each with its Fresnel reflection
factors, so that a ghost image is traced as its own light. Paths of four or more reflections carry <= R^4 ~ 3e-6 of
the light of an uncoated glass and are not built (stated). Every ray carries its optical path sum n L (mm; the
wavefront, the wave PSF) and its group path sum n_g L (mm; the arrival time t = group path / c).

**Results** (``Rays``): the ray's last position and direction, ``alive``, ``fate`` (``ALIVE``, ``VIGNETTED`` — outside a
clear aperture —, ``TIR``, ``MISSED``) and ``where`` (the step of the path where it stopped), the weights ``T``, ``Ts``,
``Tp``, ``tau`` and ``w = T tau``, ``opl``, ``gpl``, and with ``record=True`` every intersection (the polylines of a
drawing). ``Rays.to_plane(z)`` carries the live rays to a plane in the last medium (straight lines).

**Aiming** (``aim``): the directions (or the start points, for a parallel beam) for which rays reach given points of a
given surface (an iris inside the system, the eye's pupil), by Newton's method with a finite-difference Jacobian on
every ray (converged to 1e-10 mm; tests). ``meridional_fan``: the rays of the meridional plane from an object point
(or a parallel beam at a field angle) through a chosen aperture, with their polylines.

**Surfaces in any pose and the non-sequential trace** (AB4-b, step E-RP; design
``sources/explore_AB4_2026-12-19_design.md`` §3.1). The centred tracer above is unchanged. A ``PosedSurface`` is a
shape in its own local frame — a ``Quadric`` (the same quadric and vertex sheet as ``Surface``) with a clear aperture
in local x, y (``Circle``, ``Annulus``, ``Rect``, ``Polygon``, ``CircularSegment``), a whole ``Sphere`` (a drop, a
flask's walls), a ``Cylinder`` (a plate's or a lens's edge) or a sector of one (a half-cylinder's round face, a bent
bar's walls), a ``Torus`` or a sector of one (the wall of a bent rod or fibre) — placed by a ``Pose`` (a vertex and an
axis, the local z; ``up`` fixes the
roll): tilted and decentred planes, spheres and conics; a prism's faces, a mirror on an optical disc, a mirror turned
by 10 degrees. Every surface separates a *minus* and a *plus* medium (a quadric's minus side is the side its axis
comes from, ``Surface``'s medium before it; a sphere's, a cylinder's and a torus's minus side is the inside). Its
``kind``:
"refract", "mirror" (one side or both; the light reaching a side that does not reflect is absorbed by the mirror's
opaque back) or "stop" (an opaque screen, an iris's plate, a blackened edge, which absorbs).

``trace_scene`` follows each ray to the nearest surface it meets in a ``Scene`` (both roots of every shape, on its
sheet and inside its aperture, at least 1e-9 mm ahead; the root at a ray's own start is not counted on the surface it
leaves), whatever the order; there it is refracted with Fresnel's split into a transmitted and a reflected ray (one ray
under total reflection), each carrying its two fields scaled as above (T_s + R_s = T_p + R_p = 1 for every field), or
reflected by a mirror, or absorbed by a stop, until it leaves the scene; a child — Fresnel's transmitted or
reflected ray or a mirror's reflected one — whose power is below a floor (a share of its launched ray's) is not
followed, as the ghost paths of a centred system are cut at two reflections. So a prism's internal reflections, a
back-silvered mirror's ghosts, a flask's concentric shells and the chain between two metal mirrors are traced as they
are. The arithmetic of a quadric with a trivial pose is that of the centred tracer: on a centred system without stops
the forward path (``split=False``) gives the centred trace's points, directions and paths bit for bit; with an iris,
which the centred trace steps to and the posed one passes in a single step, they agree to round-off (1.8e-15 mm;
tests). The result
(``SceneRays``) is every straight segment with its parent, its power at both ends and the bulk absorption between,
and a ledger: the launched power is the escaped plus the absorbed (bulk, coatings, stops) plus the dropped (below the
floor, beyond the most events, Fresnel reflections not followed) plus the light that met a side whose declared
medium is not its own (a scene to fix), to round-off.

**Real metal mirrors** (``Coating``): a thick metal (aluminium, silver, gold of ``core.optics.materials``) under
dielectric films (a protective SiO2 or MgF2 layer); r_s and r_p of each ray at its own angle from the layers'
characteristic matrices, those of ``interfaces.stack`` (tests to 1e-13), applied with their phases to the two
carried fields; the incidence medium's index is its real part (as above); the metal transmits nothing (a thick
coating, stated). A back-silvered mirror is glass and metal: ``plate(..., back="mirror")``. A mirror without a coating
is the ideal mirror above (R = 1), an idealisation (``PosedSurface.idealised``, ``Scene.idealisations``).

**Sectors and the torus** (AB3, step E-OPT; design ``sources/explore_AB3_2026-12-25_design.md`` §S35.4; the shapes
above are unchanged). ``Cylinder(..., sector=(phi0, phi1))`` is the wall between two polar angles about its axis: the
round face of a ``half_cylinder``, the walls of a ``half_cylinder_cell`` or of a bent flat bar. ``Torus(major, radius,
sector)`` is a round tube of radius a bent along a circle of radius R about the local z axis: (rho - R)^2 + z^2 = a^2,
rho^2 = x^2 + y^2. A ray q + t d (|d| = 1) meets it where t^4 + c_3 t^3 + c_2 t^2 + c_1 t + c_0 = 0 with, for w = rho
- R at the start, m = w^2 + z^2 - a^2 (zero on the wall), p = x d_x + y d_y and b = p + z d_z,

    c_3 = 4 b,  c_2 = 4 b^2 + 4 R^2 d_z^2 + 2 (2 R w + m),
    c_1 = 4 [p (2 R w + m) + z d_z (2 R w + m + 2 R^2)],  c_0 = m (4 R^2 + 4 R w + m)

(``torus_quartic``: |q|^2 + R^2 - a^2 = 2 R^2 + 2 R w + m put into (|q + t d|^2 + R^2 - a^2)^2 = 4 R^2 rho^2, so that
no large terms cancel for a thin tube, a << R). For a ray that starts on the wall c_0 = 0: the root t = 0 is divided out
and the other three are those of a cubic whose last coefficient is 8 R rho a (N . d). The roots come from
``core.numerics.real_roots`` (between the turning points; the tests compare them with the companion matrix's
eigenvalues, with bisection and with two circles in the torus's plane), then one Newton step on the distance to the
wall. A ray that reflects in a torus keeps rho d_phi, its angular momentum about the torus's axis (the normal has no
part around it), and one that refracts keeps n rho d_phi (tests; ``core.optics.light_guide`` rests on it).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from lfphys.codes import coded
from lfphys.core import numerics
from lfphys.core.optics import materials
from lfphys.i18n import T

ABOUT = {
    "layer": "core", "kind": "law",
    "title": T("Exact rays through lenses: Snell's law in 3-D at curved surfaces"),
    "statement": T("Real rays through a centred system of spheres, planes and conic surfaces (lenses, an iris, a "
                   "screen, mirrors): the exact intersection with every surface, Snell's law in vector form, total "
                   "internal reflection, the clear apertures; every ray's share of the power by the Fresnel factors "
                   "of every surface with the polarisation carried exactly and by the absorption of every glass path; "
                   "its optical and group paths; the ghost paths of two reflections; aiming rays at a pupil; a model "
                   "glass of a chosen n_d and Abbe number ν_d (Buchdahl's quadratic dispersion through them and "
                   "SCHOTT's normal line), an idealisation beside the real glasses. Surfaces in any pose (tilted and "
                   "decentred planes, spheres, conics, whole spheres, cylinders and tori or sectors of them; prisms, "
                   "plates, half-cylinders and a cell for a liquid) traced "
                   "non-sequentially: each ray to the nearest surface it meets, split by Fresnel's equations into a "
                   "transmitted and a reflected ray down to a power floor, with a ledger of where the light goes; "
                   "real metal mirrors (aluminium, silver, gold under protective films) by their complex r_s and r_p."),
    "validity": T("geometrical optics: sizes ≫ λ (no diffraction); homogeneous isotropic media; a centred system's "
                  "surfaces met in order (ghosts: two reflections, more not traced), a posed scene's in any order "
                  "down to the chosen power floor; the Fresnel factors with the real part of the index (κ/n < "
                  "1.1·10⁻⁶ in the glasses at 400–700 nm, < 10⁻⁵ at the ends of their data: an error of order "
                  "(κ/n)²); the indices relative to air as SCHOTT gives them (the bench in air of n = 1); a lens's "
                  "mount opaque outside its clear aperture; an ideal mirror reflects all; a metal coating is thick "
                  "(opaque) and its films flat and uniform; ground edges and stops absorb (no scattering)"),
    "basis": ["Born & Wolf, Principles of Optics, §1.5, §3.2",
              T("the vector form of Snell's law and the p unit vector s × k of every wave derived in the module's "
                "docstring; checked against the boundary conditions, the paraxial matrices and Seidel's sums"),
              T("the posed surfaces checked against the centred tracer, a prism's minimum deviation, a plate's "
                "lateral shift and Coddington's astigmatic foci; the half-cylinder against its plane closed form, the "
                "torus's roots against bisection and two circles; the coatings against the transfer matrices of "
                "core.optics.interfaces")],
    "conflicts": [T("wave optics (core.optics.angular_spectrum and the pupil's wave field): diffraction, which rays "
                    "do not give; it decides where the Airy radius is not small against the rays' blur")],
}

#: a ray's fate
ALIVE, VIGNETTED, TIR, MISSED = 0, 1, 2, 3
FATES = ("alive", "vignetted", "tir", "missed")
_T_TOL = 1e-9  # mm: a surface this far behind the ray's start still counts as ahead (round-off of touching surfaces)


# --- media -------------------------------------------------------------------------------------------------------
class Medium:
    """A homogeneous isotropic medium: ``n(lam)`` (real part of the index), ``dn(lam)`` (per nm), ``kappa(lam)`` (lam
    in nm). Subclasses override them; ``group_index`` = n - lam dn/dlam. ``idealised`` is True for a declared medium
    that is not a real material (``ModelGlass``): a world flags it."""

    name = "medium"
    idealised = False

    def n(self, lam_nm: float) -> float:
        raise NotImplementedError

    def dn(self, lam_nm: float) -> float:
        return 0.0

    def kappa(self, lam_nm: float) -> float:
        return 0.0

    def group_index(self, lam_nm: float) -> float:
        return self.n(lam_nm) - lam_nm * self.dn(lam_nm)

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.name})"


@dataclass(frozen=True, repr=False)
class Constant(Medium):
    """A medium of a fixed index n + i kappa at every wavelength (no dispersion: n_g = n)."""

    index: float
    absorption: float = 0.0
    name: str = "constant"

    def __post_init__(self):
        if not (math.isfinite(self.index) and self.index > 0 and math.isfinite(self.absorption)
                and self.absorption >= 0):
            raise ValueError(T("an index n > 0 and κ ≥ 0 are needed (n = {n}, κ = {kappa})", n=self.index,
                               kappa=self.absorption))

    def n(self, lam_nm):
        return self.index

    def kappa(self, lam_nm):
        return self.absorption


@dataclass(frozen=True, repr=False)
class Material(Medium):
    """A material of ``core.optics.materials`` (its id): n, dn/dlam and kappa from its data at every wavelength (a
    wavelength outside its range: ``material.out_of_range``)."""

    material: str
    name: str = ""

    def __post_init__(self):
        materials.info(self.material)  # an unknown id is refused here, not at the first ray
        if not self.name:
            object.__setattr__(self, "name", self.material)

    def n(self, lam_nm):
        return float(materials.index(self.material, lam_nm).real)

    def dn(self, lam_nm):
        return float(materials.dindex(self.material, lam_nm).real)

    def kappa(self, lam_nm):
        return float(materials.index(self.material, lam_nm).imag)


@dataclass(frozen=True, repr=False)
class ModelGlass(Medium):
    """A model glass of a chosen n_d and Abbe number nu_d (EX3 step E-L4, the owner's decision of 2026-12-04): an
    idealisation, not a real material (``idealised``), whose dispersion follows a law of the optical-design literature
    through n_d and nu_d.

    The law: Buchdahl's quadratic dispersion formula n(lam) = n_d + nu_1 omega + nu_2 omega^2 in the chromatic
    coordinate omega = dlam / (1 + 2.5 dlam), dlam = lam - lam_d in um (lam_d = 587.5618 nm, the d line in air of
    SCHOTT's TIE-29, Tab. 1), as R. I. Mercado's US patent 4,765,727 (1988) states it (the power series in omega,
    «ω=δλ/(1+αδλ)», «The value of α calculated by Buchdahl was α=2.5»; in P. N. Robb's and R. I. Mercado's analysis
    of 813 glasses of five catalogues the series' «first three terms», each glass with its own coefficients, gave «a
    resulting maximum absolute error of only 0.0001 in the visible spectral range from 0.4 μm to 0.7 μm»). Its two
    coefficients are fixed by the glass's own two numbers and SCHOTT's normal line: n_F - n_C =
    (n_d - 1)/nu_d and (n_g - n_F)/(n_F - n_C) = P_g,F = 0.6438 - 0.001682 nu_d + dPgF (TIE-29, eq. (9); dPgF = 0 is a
    "normal glass", the default). So n(lam_d) = n_d exactly and (n_d - 1)/(n_F - n_C) = nu_d to round-off; the lines'
    wavelengths are in air and the index is relative to air, as for the SCHOTT glasses (the bench in air of n = 1).
    How far this is from a real glass (tests, against SCHOTT's formula over 400-700 nm for the thirteen SCHOTT glasses
    of the bench): with the glass's own n_d, nu_d and dPgF within 2e-5 (N-BK7) to 3.0e-4 (N-SF66), median 5e-5, near
    the 1e-4 of the quoted fits; as a normal glass (dPgF = 0) within 4.3e-5 (N-BK7) to 4.3e-3 (N-SF66, dPgF = +0.031),
    median 2.8e-4: the anomalous partial dispersion of a real glass is what a normal model glass leaves out. A delivered
    melt's n_d itself lies within 1e-4 to 5e-4 of the catalogue's (TIE-29, Tab. 3).

    Defined for 400-700 nm (the range of the quoted accuracy; outside, ``material.out_of_range``), for 1.30 <= n_d <=
    2.20, 10 <= nu_d <= 100, -0.02 <= dPgF <= 0.06 (SCHOTT's catalogue of June 2025 spans n_d 1.43385 to 2.02204, nu_d
    20.36 to 95.23 and dPgF -0.012 to +0.055 at the lines of TIE-29; outside: ``glass.model_parameters``); within these
    the dispersion is normal over 400-700 nm (n falls and curves upwards; checked exactly for every model glass, since
    dn/domega and the curvature are linear in omega). No absorption unless the internal transmittance tau10 of 10 mm is
    given (0 < tau10 <= 1; then the same at every wavelength: kappa = -lam ln(tau10) / (4 pi 10 mm))."""

    nd: float
    vd: float
    dPgF: float = 0.0
    tau10: float = 1.0
    name: str = ""

    idealised = True
    ALPHA = 2.5  # per um: Buchdahl's constant
    LAM_RANGE_NM = (400.0, 700.0)
    ND_RANGE = (1.30, 2.20)
    VD_RANGE = (10.0, 100.0)
    DPGF_RANGE = (-0.02, 0.06)

    def __post_init__(self):
        try:
            vals = tuple(float(v) for v in (self.nd, self.vd, self.dPgF, self.tau10))
        except (TypeError, ValueError):
            vals = (math.nan,)
        if not (all(math.isfinite(v) for v in vals)
                and self.ND_RANGE[0] <= self.nd <= self.ND_RANGE[1] and self.VD_RANGE[0] <= self.vd <= self.VD_RANGE[1]
                and self.DPGF_RANGE[0] <= self.dPgF <= self.DPGF_RANGE[1] and 0.0 < self.tau10 <= 1.0):
            raise coded(ValueError(T(
                "a model glass needs {n0} ≤ n_d ≤ {n1}, {v0} ≤ ν_d ≤ {v1}, {p0} ≤ ΔP_g,F ≤ {p1} and 0 < τᵢ(10 mm) ≤ 1 "
                "(given: n_d = {nd}, ν_d = {vd}, ΔP_g,F = {dp}, τᵢ = {tau})", n0=self.ND_RANGE[0], n1=self.ND_RANGE[1],
                v0=self.VD_RANGE[0], v1=self.VD_RANGE[1], p0=self.DPGF_RANGE[0], p1=self.DPGF_RANGE[1],
                nd=self.nd, vd=self.vd, dp=self.dPgF, tau=self.tau10)), "glass.model_parameters")
        lines = materials.LINES_NM
        wF, wC, wg = (self._omega(lines[k]) for k in ("F", "C", "g"))
        a, b = materials.PGF_NORMAL_LINE
        dfc = (self.nd - 1.0) / self.vd
        pgf = a + b * self.vd + self.dPgF
        a11, a12, a21, a22 = wF - wC, wF * wF - wC * wC, wg - wF, wg * wg - wF * wF
        det = a11 * a22 - a12 * a21
        nu1 = (dfc * a22 - a12 * pgf * dfc) / det
        nu2 = (a11 * pgf * dfc - a21 * dfc) / det
        object.__setattr__(self, "_nu", (float(nu1), float(nu2)))
        object.__setattr__(self, "_pgf", float(pgf))
        for lam in self.LAM_RANGE_NM:  # dn/domega < 0 and the curvature > 0 are linear in omega: the ends decide
            w = self._omega(lam)
            if not (nu1 + 2 * nu2 * w < 0 and nu2 - self.ALPHA * nu1 - 3 * self.ALPHA * nu2 * w > 0):
                raise coded(ValueError(T("a model glass of n_d = {nd}, ν_d = {vd} and ΔP_g,F = {dp} has no normal "
                                         "dispersion over {lo}–{hi} nm", nd=float(self.nd), vd=float(self.vd),
                                         dp=float(self.dPgF), lo=self.LAM_RANGE_NM[0], hi=self.LAM_RANGE_NM[1])),
                            "glass.model_parameters")
        if not self.name:
            object.__setattr__(self, "name", f"model glass n_d {self.nd:.5f}, nu_d {self.vd:.2f}")

    @classmethod
    def _omega(cls, lam_nm):
        d = (np.asarray(lam_nm, float) - materials.LINES_NM["d"]) / 1000.0
        return d / (1.0 + cls.ALPHA * d)

    def _check(self, lam_nm):
        lam = np.asarray(lam_nm, float)
        lo, hi = self.LAM_RANGE_NM
        bad = ~((lam >= lo) & (lam <= hi))
        if np.any(bad):
            raise coded(ValueError(T("the model glass is defined for {lo}–{hi} nm; λ = {lam} nm", lo=lo, hi=hi,
                                     lam=float(lam[bad].flat[0]))), "material.out_of_range")
        return lam

    @staticmethod
    def _out(v):
        return float(v) if np.ndim(v) == 0 else v

    @property
    def coefficients(self) -> tuple:
        """(nu_1, nu_2): Buchdahl's coefficients of this glass."""
        return self._nu

    def n(self, lam_nm):
        w = self._omega(self._check(lam_nm))
        nu1, nu2 = self._nu
        return self._out(self.nd + w * (nu1 + nu2 * w))

    def dn(self, lam_nm):
        lam = self._check(lam_nm)
        w = self._omega(lam)
        d = (lam - materials.LINES_NM["d"]) / 1000.0
        nu1, nu2 = self._nu
        return self._out((nu1 + 2 * nu2 * w) / (1.0 + self.ALPHA * d) ** 2 / 1000.0)

    def kappa(self, lam_nm):
        lam = self._check(lam_nm)
        return self._out(lam * 1e-9 * (0.0 - math.log(self.tau10)) / (4 * math.pi * 10e-3))  # +0.0 at tau10 = 1

    def info(self) -> dict:
        """The record a world shows: n_d, nu_d, dPgF and P_g,F, tau10, Buchdahl's coefficients, the range, the law and
        the idealisation (translatable texts)."""
        return {"nd": self.nd, "vd": self.vd, "dPgF": self.dPgF, "PgF": self._pgf, "tau10": self.tau10,
                "coefficients": self._nu, "range_nm": self.LAM_RANGE_NM, "idealised": True,
                "law": T("n(λ) = n_d + ν₁ω + ν₂ω², ω = δλ/(1 + 2.5 δλ), δλ = λ − 587.5618 nm in µm (Buchdahl's "
                         "quadratic dispersion formula, Robb and Mercado), with n_F − n_C = (n_d − 1)/ν_d and P_g,F "
                         "on SCHOTT's normal line 0.6438 − 0.001682 ν_d (TIE-29) shifted by ΔP_g,F"),
                "idealisation": T("a model glass: n_d and ν_d set freely, the dispersion a law of lens design through "
                                  "them, not a measured glass; no absorption unless τᵢ(10 mm) is given")}


#: air as the SCHOTT data's reference: n = 1
AIR = Constant(1.0, name="air")


# --- surfaces, lenses, systems ----------------------------------------------------------------------------------
def _sag(c: float, K: float, r):
    r = np.asarray(r, float)
    if c == 0.0:
        return np.zeros_like(r)
    root = 1.0 - (1.0 + K) * c * c * r * r
    return c * r * r / (1.0 + np.sqrt(np.maximum(root, 0.0)))


@dataclass(frozen=True)
class Surface:
    """A centred quadric surface: vertex at ``z`` (mm), radius ``R`` at the vertex (math.inf: a plane; > 0: the centre
    of curvature at +z), clear semi-diameter ``semi`` (math.inf only where the surface exists at every height: a plane,
    a paraboloid or a hyperboloid), ``after`` the medium on its +z side (None: unchanged — a stop or a mirror), conic
    constant ``K``; ``stop``: an aperture only (an iris, a screen, a retina: clips and records, no refraction);
    ``mirror``: an ideal mirror."""

    z: float
    R: float
    semi: float
    after: Medium | None = None
    K: float = 0.0
    stop: bool = False
    mirror: bool = False
    name: str = ""

    def __post_init__(self):
        if not (math.isfinite(self.z) and self.semi > 0 and self.R != 0 and not math.isnan(self.R)
                and math.isfinite(self.K) and not math.isnan(self.semi)):
            raise ValueError(T("a surface needs a positive clear semi-diameter and a non-zero radius (semi = {semi} "
                               "mm, R = {R} mm)", semi=self.semi, R=self.R))
        if self.stop and self.mirror:
            raise ValueError("a surface is either a stop or a mirror")
        if not (self.stop or self.mirror) and self.after is None:
            raise ValueError("a refracting surface needs the medium after it")
        c = self.c
        if c != 0.0 and not (1.0 - (1.0 + self.K) * c * c * self.semi ** 2 > 0.0
                             if math.isfinite(self.semi) else (1.0 + self.K) <= 0.0):
            raise coded(ValueError(T("the surface at z = {z} mm does not reach its clear semi-diameter {semi} mm "
                                     "(R = {R} mm, K = {K}): a sphere needs |R| above the semi-diameter",
                                     z=self.z, semi=self.semi, R=self.R, K=self.K)), "rays.radius_small")

    @property
    def c(self) -> float:
        return 0.0 if math.isinf(self.R) else 1.0 / self.R

    def sag(self, r):
        """The surface's z - z_v at the height r (mm): c r^2 / (1 + sqrt(1 - (1 + K) c^2 r^2))."""
        return _sag(self.c, self.K, r)


def sag(surface: Surface, r):
    """The sag z - z_v of ``surface`` at the height r (mm; a number or an array)."""
    out = surface.sag(r)
    return float(out) if np.ndim(out) == 0 else out


@dataclass(frozen=True)
class Lens:
    """A singlet: front vertex at ``z`` (mm), radii ``R1``, ``R2`` (math.inf: flat; the sign convention of
    ``Surface``: a biconvex lens has R1 > 0 > R2), centre thickness ``t``, clear semi-diameter ``semi``, the ``glass``
    (a ``Medium``), the medium ``after`` it, conic constants ``K1``, ``K2``. Refused: |R| not above the semi-diameter
    (``rays.radius_small``), an edge thinner than ``min_edge`` (0.5 mm: the design's school bench; ``rays.edge_thickness``)."""

    z: float
    R1: float
    R2: float
    t: float
    semi: float
    glass: Medium
    after: Medium = AIR
    K1: float = 0.0
    K2: float = 0.0
    min_edge: float = 0.5
    name: str = ""

    def __post_init__(self):
        if not (math.isfinite(self.t) and self.t > 0 and self.semi > 0 and math.isfinite(self.semi)):
            raise ValueError(T("a lens needs a positive centre thickness and a positive clear semi-diameter (t = {t} "
                               "mm, semi = {semi} mm)", t=self.t, semi=self.semi))
        s1, s2 = self.surfaces()
        edge = edge_thickness(self)
        if not edge >= self.min_edge:
            raise coded(ValueError(T("the lens at z = {z} mm has an edge {edge:.4g} mm thick, below {min:.4g} mm",
                                     z=self.z, edge=edge, min=self.min_edge)), "rays.edge_thickness")

    def surfaces(self) -> tuple[Surface, Surface]:
        return (Surface(self.z, self.R1, self.semi, self.glass, self.K1, name=self.name and self.name + ":1"),
                Surface(self.z + self.t, self.R2, self.semi, self.after, self.K2, name=self.name and self.name + ":2"))


def edge_thickness(lens: Lens) -> float:
    """The thickness of a lens at its clear semi-diameter: t + sag_2(semi) - sag_1(semi) (mm)."""
    return float(lens.t + _sag(1 / lens.R2 if math.isfinite(lens.R2) else 0.0, lens.K2, lens.semi)
                 - _sag(1 / lens.R1 if math.isfinite(lens.R1) else 0.0, lens.K1, lens.semi))


@dataclass(frozen=True)
class Step:
    """One step of a path: the surface's index ``k``, the ``action`` ("refract", "reflect" — Fresnel's reflection at a
    refracting surface —, "stop", "mirror"), the media ``before`` and ``after`` it (equal for a reflection) and, for
    "reflect", the medium ``across`` the surface (Fresnel's coefficients need it)."""

    k: int
    action: str
    before: Medium
    after: Medium
    across: Medium | None = None


@dataclass(frozen=True)
class Path:
    """A sequence of steps (``Step``) through a system; ``reflections``: the surfaces where it reflects (ghosts)."""

    label: str
    steps: tuple
    reflections: tuple = ()

    @property
    def medium_in(self) -> Medium:
        return self.steps[0].before

    @property
    def medium_out(self) -> Medium:
        return self.steps[-1].after


class System:
    """A centred sequential system: ``elements`` are ``Surface`` and ``Lens`` objects in the order the light meets
    them; ``medium_in`` the medium of the object space. Refused: surfaces that cross or are out of order within their
    common clear aperture (``rays.overlap``). ``surfaces``: the flattened tuple; ``forward``: the forward ``Path``."""

    def __init__(self, elements, medium_in: Medium = AIR):
        surfs = []
        for e in elements:
            surfs.extend(e.surfaces() if isinstance(e, Lens) else [e])
        if not surfs or not all(isinstance(s, Surface) for s in surfs):
            raise ValueError("a system needs one or more Surface or Lens elements")
        self.surfaces: tuple[Surface, ...] = tuple(surfs)
        self.medium_in = medium_in
        steps, med, sense = [], medium_in, 1
        senses = []
        for k, s in enumerate(surfs):
            senses.append(sense)
            if s.stop or s.mirror:
                if s.after is not None and s.after != med:
                    raise ValueError(f"surface {k}: a stop or a mirror does not change the medium")
                steps.append(Step(k, "stop" if s.stop else "mirror", med, med))
                if s.mirror:
                    sense = -sense
            else:
                steps.append(Step(k, "refract", med, s.after))
                med = s.after
        self.forward = Path("forward", tuple(steps))
        self._senses = tuple(senses)
        self._check_order()

    def __len__(self):
        return len(self.surfaces)

    @property
    def medium_out(self) -> Medium:
        return self.forward.medium_out

    @property
    def has_mirrors(self) -> bool:
        return any(s.mirror for s in self.surfaces)

    def _check_order(self):
        for i in range(len(self.surfaces) - 1):
            a, b = self.surfaces[i], self.surfaces[i + 1]
            sense = self._senses[i + 1]  # the travel direction from a to b
            rmax = min(a.semi, b.semi)
            r = np.linspace(0.0, rmax, 65) if math.isfinite(rmax) else np.zeros(1)
            gap = sense * ((b.z + b.sag(r)) - (a.z + a.sag(r)))
            j = int(np.argmin(gap))
            if gap[j] < -1e-12 * max(1.0, abs(a.z), abs(b.z)):
                raise coded(ValueError(T("surfaces {i:d} and {j:d} cross or are out of order (by {gap:.3g} mm at "
                                         "the height {r:.4g} mm)", i=i, j=i + 1, gap=float(-gap[j]), r=float(r[j]))),
                            "rays.overlap")


def ghost_paths(system: System, max_reflections: int = 2) -> list[Path]:
    """The two-reflection paths of a system without mirrors: for every pair of refracting surfaces j < i, the light
    refracted through 0 … i-1, reflected at i (Fresnel), back through i-1 … j+1, reflected at j, and forward through
    j+1 … the last surface. ``max_reflections`` 0 gives no ghost; 2 the pairs (more are not built: ≤ R^4 of the
    light, the module docstring)."""
    if max_reflections not in (0, 2):
        raise ValueError("max_reflections is 0 or 2 (paths of four reflections are not built)")
    if system.has_mirrors:
        raise ValueError("ghost paths are built for systems without mirrors")
    if max_reflections == 0:
        return []
    S = system.surfaces
    media = [system.medium_in]  # media[k]: before surface k; media[k + 1]: after it
    for s in S:
        media.append(media[-1] if s.stop else s.after)

    def fwd(k):
        return Step(k, "stop" if S[k].stop else "refract", media[k], media[k + 1])

    def back(k):
        return Step(k, "stop" if S[k].stop else "refract", media[k + 1], media[k])

    refr = [k for k, s in enumerate(S) if not s.stop]
    out = []
    for i in refr:
        for j in refr:
            if j >= i:
                continue
            steps = [fwd(k) for k in range(i)]
            steps.append(Step(i, "reflect", media[i], media[i], media[i + 1]))
            steps += [back(k) for k in range(i - 1, j, -1)]
            steps.append(Step(j, "reflect", media[j + 1], media[j + 1], media[j]))
            steps += [fwd(k) for k in range(j + 1, len(S))]
            out.append(Path(f"ghost {i}-{j}", tuple(steps), (i, j)))
    return out


# --- tracing ------------------------------------------------------------------------------------------------------
@dataclass
class Rays:
    """The result of ``trace`` (N rays; module docstring). ``P``, ``D``: the last position and the direction after it
    (a stopped ray: where it stopped); ``alive``, ``fate``, ``where`` (the step index where it stopped, -1 alive);
    ``T`` (the unpolarised Fresnel power factor), ``Ts``, ``Tp``, ``tau`` (bulk), ``w`` = T tau; ``opl``, ``gpl`` (mm);
    ``medium_out`` and ``n_out``, ``ng_out`` at ``lam``; ``history`` (N, steps + 1, 3: the start and every
    intersection; NaN after a ray stopped) with ``record=True``; ``fields`` (N, 2, 3): the two carried fields of the
    exact polarisation, scaled so that their squared norms are the power factors."""

    lam: float
    P: np.ndarray
    D: np.ndarray
    alive: np.ndarray
    fate: np.ndarray
    where: np.ndarray
    T: np.ndarray
    Ts: np.ndarray
    Tp: np.ndarray
    tau: np.ndarray
    opl: np.ndarray
    gpl: np.ndarray
    medium_out: Medium
    n_out: float
    ng_out: float
    history: np.ndarray | None = None
    fields: np.ndarray | None = None
    path: Path | None = field(default=None, repr=False)

    @property
    def w(self) -> np.ndarray:
        return self.T * self.tau

    def to_plane(self, z: float, backward: bool = False) -> dict:
        """The live rays carried in straight lines to the plane z (mm): dict(P (N, 3), opl, gpl, ok); a ray that
        is stopped, parallel to the plane or would have to go back to reach it (unless ``backward``: a virtual
        extension, e.g. a virtual image) has ok False and NaN."""
        dz = self.D[:, 2]
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (z - self.P[:, 2]) / dz
        ok = self.alive & np.isfinite(t) & (dz != 0)
        if not backward:
            ok &= t >= -_T_TOL
        t = np.where(ok, t, np.nan)
        P = self.P + t[:, None] * self.D
        P[:, 2] = np.where(ok, z, np.nan)
        return {"P": P, "opl": self.opl + self.n_out * t, "gpl": self.gpl + self.ng_out * t, "ok": ok}


def _orthonormal_to(D):
    """A unit vector normal to every row of D (N, 3)."""
    a = np.zeros_like(D)
    use_x = np.abs(D[:, 0]) < 0.9
    a[use_x, 0] = 1.0
    a[~use_x, 1] = 1.0
    e = np.cross(D, a)
    return e / np.linalg.norm(e, axis=1)[:, None]


def _intersect(P, D, s: Surface):
    """(t, ok): the distance along each ray to the surface's vertex sheet (module docstring) and whether there is one
    ahead."""
    qx, qy, qz = P[:, 0], P[:, 1], P[:, 2] - s.z
    dx, dy, dz = D[:, 0], D[:, 1], D[:, 2]
    c = s.c
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        if c == 0.0:
            t = -qz / dz
            ok = np.isfinite(t) & (t >= -_T_TOL)
            return np.where(ok, t, np.nan), ok
        k1 = 1.0 + s.K
        a = c * (dx * dx + dy * dy + k1 * dz * dz)
        b = 2.0 * c * (qx * dx + qy * dy + k1 * qz * dz) - 2.0 * dz
        q = c * (qx * qx + qy * qy + k1 * qz * qz) - 2.0 * qz
        disc = b * b - 4.0 * a * q
        real = disc >= 0
        den = -b - np.where(b >= 0, 1.0, -1.0) * np.sqrt(np.where(real, disc, 0.0))
        t1 = 2.0 * q / den
        t2 = den / (2.0 * a)
        best = np.full(len(P), np.inf)
        for tt in (t1, t2):
            zz = qz + tt * dz
            good = real & np.isfinite(tt) & (tt >= -_T_TOL) & (1.0 - k1 * c * zz >= -1e-12)
            best = np.where(good & (tt < best), tt, best)
        ok = np.isfinite(best)
        # one Newton step on F along the ray, F evaluated at the hit (small vertex coordinates): the root's error from
        # the coefficients' round-off at a distant start (cancellation in q) drops to the hit's own round-off
        tb = np.where(ok, best, 0.0)
        x, y, z = qx + tb * dx, qy + tb * dy, qz + tb * dz
        F = c * (x * x + y * y + k1 * z * z) - 2.0 * z
        dF = 2.0 * c * (x * dx + y * dy + k1 * z * dz) - 2.0 * dz
        corr = np.where(ok & (dF != 0), F / dF, 0.0)
        best = np.where(np.abs(corr) <= 1e-9 * (1.0 + np.abs(tb)), best - corr, best)
    return np.where(ok, best, np.nan), ok


def _normal(Pv, s: Surface, D):
    """Unit normals at points Pv (vertex coordinates) oriented along the rays D."""
    c = s.c
    if c == 0.0:
        N = np.zeros_like(Pv)
        N[:, 2] = np.where(D[:, 2] < 0, -1.0, 1.0)
        return N
    N = np.stack([c * Pv[:, 0], c * Pv[:, 1], c * (1.0 + s.K) * Pv[:, 2] - 1.0], axis=1)
    N /= np.sqrt(_dot(N, N))[:, None]
    return N * np.where(_dot(N, D) < 0, -1.0, 1.0)[:, None]


def _dot(a, b):
    return a[:, 0] * b[:, 0] + a[:, 1] * b[:, 1] + a[:, 2] * b[:, 2]


def _cross(a, b):
    return np.stack([a[:, 1] * b[:, 2] - a[:, 2] * b[:, 1], a[:, 2] * b[:, 0] - a[:, 0] * b[:, 2],
                     a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]], axis=1)


def trace(system: System, lam_nm: float, P, D, *, path: Path | None = None, record: bool = False,
          polarization: str = "exact") -> Rays:
    """Trace rays starting at points ``P`` (N, 3; mm) with directions ``D`` (N, 3; normalised here) in the object
    medium through ``system`` at the wavelength ``lam_nm`` (nm), along ``path`` (default: the forward path; a ghost
    from ``ghost_paths``). ``polarization``: "exact" (the two carried fields: the unpolarised power factor exact for
    skew rays) or "sp" (the mean of the s and p products: exact for meridional rays, faster). Returns ``Rays``."""
    if polarization not in ("exact", "sp"):
        raise ValueError("polarization is 'exact' or 'sp'")
    lam = float(lam_nm)
    path = system.forward if path is None else path
    P = np.array(P, float).reshape(-1, 3)
    D = np.array(D, float).reshape(-1, 3)
    if P.shape != D.shape:
        raise ValueError("P and D need the same shape (N, 3)")
    D = D / np.linalg.norm(D, axis=1)[:, None]
    N = len(P)
    alive = np.ones(N, bool)
    fate = np.zeros(N, np.int8)
    where = np.full(N, -1, np.int64)
    Ts, Tp, tau = np.ones(N), np.ones(N), np.ones(N)
    opl, gpl = np.zeros(N), np.zeros(N)
    exact = polarization == "exact"
    complex_fields = any(st.action == "reflect" for st in path.steps)
    E = None
    if exact:
        e1 = _orthonormal_to(D)
        E = np.stack([e1, _cross(D, e1)], axis=1).astype(complex if complex_fields else float)
    hist = None
    if record:
        hist = np.full((N, len(path.steps) + 1, 3), np.nan)
        hist[:, 0] = P
    # the live rays' state, compacted when rays stop (their final values are written out then)
    st_ = {"i": np.arange(N), "P": P.copy(), "D": D.copy(), "Ts": Ts.copy(), "Tp": Tp.copy(), "tau": tau.copy(),
           "opl": opl.copy(), "gpl": gpl.copy()}
    if exact:
        st_["E"] = E.copy()
    outs = {"P": P, "D": D, "Ts": Ts, "Tp": Tp, "tau": tau, "opl": opl, "gpl": gpl, "E": E}

    def retire(mask, code, m):
        if not mask.any():
            return
        j = st_["i"][mask]
        for k, v in st_.items():
            if k != "i":
                outs[k][j] = v[mask]
        alive[j], fate[j], where[j] = False, code, m
        keep = ~mask
        for k in list(st_):
            st_[k] = st_[k][keep]

    medium = path.medium_in
    for m, st in enumerate(path.steps):
        if st_["i"].size == 0:
            break
        s = system.surfaces[st.k]
        n1, ng1, k1 = medium.n(lam), medium.group_index(lam), medium.kappa(lam)
        t, hit = _intersect(st_["P"], st_["D"], s)
        retire(~hit, MISSED, m)
        if not hit.all():
            t = t[hit]
        Pa = st_["P"] + t[:, None] * st_["D"]
        st_["P"] = Pa
        st_["opl"] += n1 * t
        st_["gpl"] += ng1 * t
        if k1 > 0:
            st_["tau"] *= np.exp(-4.0 * math.pi * k1 * (t * 1e6) / lam)
        if record:
            hist[st_["i"], m + 1] = Pa
        if math.isfinite(s.semi):
            retire(Pa[:, 0] ** 2 + Pa[:, 1] ** 2 > s.semi ** 2 * (1.0 + 1e-12), VIGNETTED, m)
        if st.action == "stop" or st_["i"].size == 0:
            continue
        Pa, Da = st_["P"], st_["D"]
        Pv = Pa.copy()
        Pv[:, 2] -= s.z
        Nn = _normal(Pv, s, Da)
        cosi = _dot(Nn, Da)
        cr = _cross(Da, Nn)
        sin2i = _dot(cr, cr)
        if st.action == "refract":
            n2 = st.after.n(lam)
            mu = n1 / n2
            cos2t = 1.0 - mu * mu * sin2i
            tir = cos2t < 0
            if tir.any():
                retire(tir, TIR, m)
                keep = ~tir
                Da, Nn, cosi, cr, sin2i, cos2t = Da[keep], Nn[keep], cosi[keep], cr[keep], sin2i[keep], cos2t[keep]
            cost = np.sqrt(cos2t)
            Dn = mu * Da + (cost - mu * cosi)[:, None] * Nn
            Dn /= np.sqrt(_dot(Dn, Dn))[:, None]
            g = 2.0 * np.sqrt(n1 * cosi * n2 * cost)
            amp_s, amp_p = g / (n1 * cosi + n2 * cost), g / (n2 * cosi + n1 * cost)  # scaled to the power factor
            st_["Ts"] *= amp_s * amp_s
            st_["Tp"] *= amp_p * amp_p
        else:  # "reflect" (Fresnel) or "mirror" (ideal)
            Dn = Da - 2.0 * cosi[:, None] * Nn
            Dn /= np.sqrt(_dot(Dn, Dn))[:, None]
            if st.action == "mirror":
                amp_s, amp_p = -np.ones(len(Da)), np.ones(len(Da))
            else:
                n2 = st.across.n(lam)
                ct = np.sqrt((1.0 - (n1 / n2) ** 2 * sin2i).astype(complex))  # Im >= 0: the decaying branch
                amp_s = (n1 * cosi - n2 * ct) / (n1 * cosi + n2 * ct)
                amp_p = (n2 * cosi - n1 * ct) / (n2 * cosi + n1 * ct)
                if not complex_fields:
                    amp_s, amp_p = amp_s.real, amp_p.real
            st_["Ts"] *= np.abs(amp_s) ** 2
            st_["Tp"] *= np.abs(amp_p) ** 2
        if exact:
            nrm = np.sqrt(sin2i)
            ok = nrm > 1e-15
            sv = cr / np.where(ok, nrm, 1.0)[:, None]
            if not ok.all():
                sv[~ok] = _orthonormal_to(Nn[~ok])
            p_in, p_out = _cross(sv, Da), _cross(sv, Dn)
            Ea = st_["E"]
            es = np.einsum("ikj,ij->ik", Ea, sv)
            ep = np.einsum("ikj,ij->ik", Ea, p_in)
            st_["E"] = (amp_s[:, None] * es)[:, :, None] * sv[:, None, :] + \
                (amp_p[:, None] * ep)[:, :, None] * p_out[:, None, :]
        st_["D"] = Dn
        medium = st.after
    j = st_["i"]
    for k, v in st_.items():
        if k != "i":
            outs[k][j] = v
    if exact:
        Tu = 0.5 * np.einsum("ikj,ikj->i", E, E.conj()).real
    else:
        Tu = 0.5 * (Ts + Tp)
    mo = path.medium_out
    return Rays(lam=lam, P=P, D=D, alive=alive, fate=fate, where=where, T=Tu, Ts=Ts, Tp=Tp, tau=tau, opl=opl,
                gpl=gpl, medium_out=mo, n_out=mo.n(lam), ng_out=mo.group_index(lam), history=hist,
                fields=E, path=path)


def trace_to_plane(system: System, lam_nm: float, P, D, z: float, **kw) -> tuple[Rays, dict]:
    """``trace`` and then ``Rays.to_plane(z)``: (rays, at the plane)."""
    r = trace(system, lam_nm, P, D, **kw)
    return r, r.to_plane(z)


# --- aiming and fans ----------------------------------------------------------------------------------------------
def _partial(system: System, k: int) -> Path:
    return Path(f"to {k}", system.forward.steps[: k + 1])


def aim(system: System, lam_nm: float, P, targets, surface: int, *, D=None, vary: str = "direction",
        tol: float = 1e-10, max_iter: int = 40) -> dict:
    """Rays that reach the points ``targets`` (N, 2: x, y in mm) of the system's surface ``surface`` (its index):
    ``vary="direction"`` finds the directions from the start points ``P`` (N, 3); ``vary="position"`` keeps the
    directions ``D`` (N, 3; a parallel beam) and finds the start points on the planes z = P_z. Newton's method with a
    finite-difference Jacobian per ray. Returns dict(P, D, ok (converged within tol mm), miss (mm)). No ray reaches
    the surface at all: ``rays.no_light``."""
    if vary not in ("direction", "position"):
        raise ValueError("vary is 'direction' or 'position'")
    P = np.array(P, float).reshape(-1, 3)
    tg = np.array(targets, float).reshape(-1, 2)
    if len(P) == 1 and len(tg) > 1:
        P = np.repeat(P, len(tg), axis=0)
    s = system.surfaces[surface]
    path = _partial(system, surface)
    if vary == "direction":
        zt = s.z + s.sag(np.hypot(tg[:, 0], tg[:, 1]))
        dz = zt - P[:, 2]
        uv = np.stack([(tg[:, 0] - P[:, 0]) / dz, (tg[:, 1] - P[:, 1]) / dz], axis=1)
        sense = np.where(dz >= 0, 1.0, -1.0)
    else:
        D0 = np.array(D, float).reshape(-1, 3)
        if len(D0) == 1:
            D0 = np.repeat(D0, len(P), axis=0)
        D0 = D0 / np.linalg.norm(D0, axis=1)[:, None]
        zt = s.z + s.sag(np.hypot(tg[:, 0], tg[:, 1]))
        uv = np.stack([tg[:, 0] - D0[:, 0] / D0[:, 2] * (zt - P[:, 2]),
                       tg[:, 1] - D0[:, 1] / D0[:, 2] * (zt - P[:, 2])], axis=1)

    def rays_of(uv_, idx):
        if vary == "direction":
            Dd = np.stack([uv_[:, 0] * sense[idx], uv_[:, 1] * sense[idx], sense[idx]], axis=1)
            return P[idx], Dd / np.linalg.norm(Dd, axis=1)[:, None]
        Pp = P[idx].copy()
        Pp[:, 0], Pp[:, 1] = uv_[:, 0], uv_[:, 1]
        return Pp, D0[idx]

    def hit(uv_, idx):
        Pp, Dd = rays_of(uv_, idx)
        r = trace(system, lam_nm, Pp, Dd, path=path, polarization="sp")
        ok = r.alive | (r.fate == VIGNETTED) & (r.where == len(path.steps) - 1)  # the target may lie at the rim
        return r.P[:, :2], ok

    ok_all = np.zeros(len(P), bool)
    miss = np.full(len(P), np.inf)
    act = np.arange(len(P))
    prev = np.full_like(uv, np.nan)  # the last state from which the ray reached the surface
    halvings = np.zeros(len(P), int)
    for _ in range(max_iter):
        if act.size == 0:
            break
        h, ok = hit(uv[act], act)
        res = h - tg[act]
        err = np.hypot(res[:, 0], res[:, 1])
        miss[act] = np.where(ok, err, miss[act])
        done = ok & (err <= tol)
        ok_all[act[done]] = True
        # a step that lost the ray is halved back towards the last state that reached the surface (at most 30 times)
        lost = ~ok & np.isfinite(prev[act, 0]) & (halvings[act] < 30)
        il = act[lost]
        uv[il] = 0.5 * (uv[il] + prev[il])
        halvings[il] += 1
        keep = ok & ~done
        act_n, res = act[keep], res[keep]
        prev[act_n] = uv[act_n]
        if act_n.size:
            step = 1e-7 * (1.0 + np.abs(uv[act_n]))
            J = np.empty((act_n.size, 2, 2))
            good = np.ones(act_n.size, bool)
            for col in range(2):
                uv2 = uv[act_n].copy()
                uv2[:, col] += step[:, col]
                h2, ok2 = hit(uv2, act_n)
                good &= ok2
                J[:, :, col] = (h2 - (res + tg[act_n])) / step[:, col][:, None]
            det = J[:, 0, 0] * J[:, 1, 1] - J[:, 0, 1] * J[:, 1, 0]
            good &= np.abs(det) > 0
            dx = np.zeros((act_n.size, 2))
            dx[good, 0] = (J[good, 1, 1] * res[good, 0] - J[good, 0, 1] * res[good, 1]) / det[good]
            dx[good, 1] = (-J[good, 1, 0] * res[good, 0] + J[good, 0, 0] * res[good, 1]) / det[good]
            uv[act_n] -= dx
            act_n = act_n[good]
        act = np.concatenate([act_n, il])
    Pf, Df = rays_of(uv, np.arange(len(P)))
    if not np.any(np.isfinite(miss)):
        raise coded(ValueError(T("no ray reaches surface {k:d}: nothing to aim at", k=surface)), "rays.no_light")
    return {"P": Pf, "D": Df, "ok": ok_all, "miss": miss}


@dataclass
class Fan:
    """The rays of ``meridional_fan``: ``points`` (n, steps + 2, 3: the start, every intersection, the end plane;
    NaN where a ray no longer goes), ``heights`` (the aimed heights at the aperture), and the ``rays``."""

    points: np.ndarray
    heights: np.ndarray
    rays: Rays


def meridional_fan(system: System, lam_nm: float, obj_y: float, obj_z: float, n: int = 9, *,
                   field_angle: float = 0.0, aperture: int | None = None, fill: float = 0.999,
                   z_end: float | None = None) -> Fan:
    """``n`` rays in the meridional plane (x = 0) from the object point (0, obj_y, obj_z) — or, for obj_z = -inf, a
    parallel beam at ``field_angle`` (rad, in the y-z plane) — aimed at heights from -fill to +fill of the clear
    semi-diameter of the surface ``aperture`` (default: the first stop, else the first surface), traced with their
    polylines; the live rays continued to the plane ``z_end``. For drawing (the 2-D view)."""
    S = system.surfaces
    if aperture is None:
        aperture = next((k for k, s in enumerate(S) if s.stop), 0)
    semi = S[aperture].semi
    if not math.isfinite(semi):
        raise ValueError("the fan's aperture needs a finite clear semi-diameter")
    h = np.linspace(-fill * semi, fill * semi, n) if n > 1 else np.zeros(1)
    tg = np.stack([np.zeros(n), h], axis=1)
    if math.isfinite(obj_z):
        a = aim(system, lam_nm, [[0.0, obj_y, obj_z]], tg, aperture)
    else:
        z0 = min(s.z + min(0.0, float(s.sag(min(s.semi, 1e6)))) for s in S) - 1.0
        P0 = np.zeros((n, 3))
        P0[:, 2] = z0
        a = aim(system, lam_nm, P0, tg, aperture, D=[[0.0, math.sin(field_angle), math.cos(field_angle)]],
                vary="position")
    r = trace(system, lam_nm, a["P"], a["D"], record=True)
    pts = np.full((n, r.history.shape[1] + 1, 3), np.nan)
    pts[:, :-1] = r.history
    if z_end is not None:
        pts[:, -1] = r.to_plane(z_end)["P"]
    return Fan(points=pts, heights=h, rays=r)


# --- posed surfaces and the non-sequential trace (AB4-b, step E-RP) ------------------------------------------------
#: how a segment of a non-sequential trace began (``SceneRays.born``) and ended (``SceneRays.end``)
LAUNCH, TRANSMIT, REFLECT, TIR_REFLECT, MIRROR_REFLECT = 0, 1, 2, 3, 4
BORN = ("launch", "transmit", "reflect", "tir", "mirror")
END_ESCAPE, END_REFRACT, END_MIRROR, END_STOP, END_BACK, END_MISMATCH = 0, 1, 2, 3, 4, 5
ENDS = ("escape", "refract", "mirror", "stop", "back", "mismatch")
_T_AHEAD = 1e-9  # mm: a root of a non-sequential trace must lie this far ahead of the ray's start
_SIDES = {"minus": "minus", "plus": "plus", "both": "both", "before": "minus", "after": "plus", "inside": "minus",
          "outside": "plus"}


def rotation(axis, angle: float) -> np.ndarray:
    """The 3 x 3 matrix of a rotation by ``angle`` (rad, right-handed) about ``axis`` (Rodrigues' formula)."""
    k = np.asarray(axis, float)
    k = k / np.linalg.norm(k)
    K = np.array([[0.0, -k[2], k[1]], [k[2], 0.0, -k[0]], [-k[1], k[0], 0.0]])
    return np.eye(3) + math.sin(angle) * K + (1.0 - math.cos(angle)) * (K @ K)


@dataclass(frozen=True)
class Pose:
    """Where a surface stands: its ``vertex`` (x, y, z in mm) and its own z axis ``axis`` (any non-zero vector; the
    surface's local +z), with ``up`` fixing its local y axis (the component of ``up`` normal to the axis; default the
    global y, so that the frame turns continuously with the axis, or the global x for an axis within 1e-6 of +-y,
    i.e. within 0.08 degrees). The local x axis is y x z (right-handed). A pose with the axis
    (0, 0, 1) and the default ``up`` is *trivial*: its local coordinates are P - vertex with no rotation, the same
    arithmetic as the centred surfaces (``Pose.trivial``; the tests compare the two bit for bit)."""

    vertex: tuple = (0.0, 0.0, 0.0)
    axis: tuple = (0.0, 0.0, 1.0)
    up: tuple | None = None

    def __post_init__(self):
        v = np.array(self.vertex, float).reshape(3)
        a = np.array(self.axis, float).reshape(3)
        if not (np.all(np.isfinite(v)) and np.all(np.isfinite(a)) and np.linalg.norm(a) > 0):
            raise ValueError("a pose needs a finite vertex and a non-zero finite axis")
        ez = a / np.linalg.norm(a)
        u = np.array(self.up, float).reshape(3) if self.up is not None else (
            np.array([0.0, 1.0, 0.0]) if abs(ez[1]) < 1.0 - 1e-6 else np.array([1.0, 0.0, 0.0]))
        ey = u - np.dot(u, ez) * ez
        if not np.linalg.norm(ey) > 1e-9 * max(1.0, np.linalg.norm(u)):
            raise ValueError("a pose's up vector must not be parallel to its axis")
        ey = ey / np.linalg.norm(ey)
        ex = np.cross(ey, ez)
        trivial = bool(np.array_equal(ez, [0.0, 0.0, 1.0]) and np.array_equal(ey, [0.0, 1.0, 0.0]))
        M = np.eye(3) if trivial else np.stack([ex, ey, ez], axis=1)
        object.__setattr__(self, "_v", v)
        object.__setattr__(self, "_M", M)
        object.__setattr__(self, "_trivial", trivial)

    @classmethod
    def rotated(cls, vertex=(0.0, 0.0, 0.0), rx: float = 0.0, ry: float = 0.0, rz: float = 0.0) -> "Pose":
        """A pose whose axes are the global ones turned by ``rx`` about x, then ``ry`` about y, then ``rz`` about z
        (degrees, right-handed): e.g. a mirror on the axis turned by 10 degrees about x is ``Pose.rotated((0, 0, z),
        rx=10)``."""
        M = rotation((0, 0, 1), math.radians(rz)) @ rotation((0, 1, 0), math.radians(ry)) @ \
            rotation((1, 0, 0), math.radians(rx))
        return cls(tuple(vertex), tuple(M[:, 2]), tuple(M[:, 1]))

    @property
    def trivial(self) -> bool:
        return self._trivial

    @property
    def matrix(self) -> np.ndarray:
        """The columns are the local x, y, z axes in global coordinates."""
        return self._M.copy()

    @property
    def origin(self) -> np.ndarray:
        return self._v.copy()

    def to_local(self, P, D=None):
        """Local coordinates of points P (N, 3) (and of directions D)."""
        q = P - self._v
        if not self._trivial:
            q = q @ self._M
            D = None if D is None else D @ self._M
        return q if D is None else (q, D)

    def vectors_to_global(self, d):
        return d if self._trivial else d @ self._M.T

    def points_to_global(self, q):
        return self._v + self.vectors_to_global(np.asarray(q, float))


# apertures in a surface's local x, y ------------------------------------------------------------------------------
@dataclass(frozen=True)
class Circle:
    """A clear aperture of radius ``semi`` about the local axis (mm)."""
    semi: float

    def __post_init__(self):
        if not self.semi > 0:
            raise ValueError("a circular aperture needs semi > 0")

    def contains(self, u, v):
        return u * u + v * v <= self.semi ** 2 * (1.0 + 1e-12)

    @property
    def rmax(self) -> float:
        return float(self.semi)

    def bounds(self) -> tuple:
        return (0.0, 0.0), float(self.semi)


@dataclass(frozen=True)
class Annulus:
    """The ring inner < r <= outer (mm; outer may be math.inf): an iris's opaque plate around its opening."""
    inner: float
    outer: float = math.inf

    def __post_init__(self):
        if not (self.inner >= 0 and self.outer > self.inner):
            raise ValueError("an annulus needs 0 <= inner < outer")

    def contains(self, u, v):
        r2 = u * u + v * v
        return (r2 > self.inner ** 2) & (r2 <= self.outer ** 2 * (1.0 + 1e-12))

    @property
    def rmax(self) -> float:
        return float(self.outer)

    def bounds(self) -> tuple:
        return (0.0, 0.0), float(self.outer)


@dataclass(frozen=True)
class Rect:
    """The rectangle |u - cx| <= hx, |v - cy| <= hy (mm)."""
    hx: float
    hy: float
    cx: float = 0.0
    cy: float = 0.0

    def __post_init__(self):
        if not (self.hx > 0 and self.hy > 0 and math.isfinite(self.hx) and math.isfinite(self.hy)):
            raise ValueError("a rectangle needs finite half-sizes > 0")

    def contains(self, u, v):
        tol = 1e-12 * max(self.hx, self.hy)
        return (np.abs(u - self.cx) <= self.hx + tol) & (np.abs(v - self.cy) <= self.hy + tol)

    @property
    def rmax(self) -> float:
        return math.hypot(abs(self.cx) + self.hx, abs(self.cy) + self.hy)

    def bounds(self) -> tuple:
        return (self.cx, self.cy), math.hypot(self.hx, self.hy)


@dataclass(frozen=True)
class Polygon:
    """A simple polygon of vertices ((u, v), ...) (mm; the even-odd rule): a prism's face."""
    points: tuple

    def __post_init__(self):
        p = np.asarray(self.points, float)
        if p.ndim != 2 or p.shape[1] != 2 or len(p) < 3 or not np.all(np.isfinite(p)):
            raise ValueError("a polygon needs three or more finite (u, v) vertices")
        object.__setattr__(self, "points", tuple(map(tuple, p)))

    def contains(self, u, v):
        p = np.asarray(self.points)
        u, v = np.asarray(u, float), np.asarray(v, float)
        inside = np.zeros(np.broadcast(u, v).shape, bool)
        tol = 1e-12 * max(1.0, self.rmax)
        on_edge = np.zeros_like(inside)
        for (x1, y1), (x2, y2) in zip(p, np.roll(p, -1, axis=0)):
            cond = (y1 > v) != (y2 > v)
            with np.errstate(divide="ignore", invalid="ignore"):
                xc = x1 + (v - y1) * (x2 - x1) / (y2 - y1)
            inside ^= cond & (u < xc)
            ex, ey = x2 - x1, y2 - y1
            L2 = ex * ex + ey * ey
            s = np.clip(((u - x1) * ex + (v - y1) * ey) / L2, 0.0, 1.0)
            on_edge |= (u - x1 - s * ex) ** 2 + (v - y1 - s * ey) ** 2 <= tol * tol
        return inside | on_edge

    @property
    def rmax(self) -> float:
        p = np.asarray(self.points)
        return float(np.max(np.hypot(p[:, 0], p[:, 1])))

    def bounds(self) -> tuple:
        p = np.asarray(self.points)
        c = 0.5 * (p.min(0) + p.max(0))
        return (float(c[0]), float(c[1])), float(np.max(np.hypot(p[:, 0] - c[0], p[:, 1] - c[1])))


@dataclass(frozen=True)
class CircularSegment:
    """The part u >= ``cut`` of the circle of radius ``semi`` about the local axis (mm; -semi < cut < semi; cut = 0: a
    half-disc): the top of a half-cylinder."""
    semi: float
    cut: float = 0.0

    def __post_init__(self):
        if not (self.semi > 0 and math.isfinite(self.semi) and -self.semi < self.cut < self.semi):
            raise ValueError("a circular segment needs a finite semi > 0 and -semi < cut < semi")

    def contains(self, u, v):
        return (u * u + v * v <= self.semi ** 2 * (1.0 + 1e-12)) & (u >= self.cut - 1e-12 * self.semi)

    @property
    def rmax(self) -> float:
        return float(self.semi)

    def bounds(self) -> tuple:
        if self.cut <= 0:
            return (0.0, 0.0), float(self.semi)
        return (float(self.cut), 0.0), math.sqrt(self.semi ** 2 - self.cut ** 2)


# shapes in local coordinates ---------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Quadric:
    """The quadric of revolution of ``Surface`` in its local coordinates (vertex at the origin, the local z its axis):
    radius ``R`` at the vertex (math.inf: a plane), conic constant ``K``; only the sheet through the vertex. Its
    *plus* side is the local +z side at the vertex (``Surface``'s ``after``), the *minus* side the other."""
    R: float = math.inf
    K: float = 0.0

    def __post_init__(self):
        if self.R == 0 or math.isnan(self.R) or not math.isfinite(self.K):
            raise ValueError("a quadric needs a non-zero radius and a finite conic constant")

    @property
    def c(self) -> float:
        return 0.0 if math.isinf(self.R) else 1.0 / self.R

    def sag(self, r):
        return _sag(self.c, self.K, r)


@dataclass(frozen=True)
class Sphere:
    """A whole sphere of ``radius`` (mm) about its pose's vertex (a drop, a flask's wall): *minus* inside, *plus*
    outside."""
    radius: float

    def __post_init__(self):
        if not (self.radius > 0 and math.isfinite(self.radius)):
            raise ValueError("a sphere needs a finite radius > 0")


def _checked_sector(sector):
    """(phi0, phi1) in degrees as floats, None for a whole turn."""
    if sector is None:
        return None
    p0, p1 = (float(v) for v in sector)
    if not (math.isfinite(p0) and math.isfinite(p1) and 0.0 < p1 - p0 <= 360.0):
        raise ValueError("a sector needs two finite angles phi0 < phi1 <= phi0 + 360 (degrees)")
    return (p0, p1)


def _in_sector(x, y, sector):
    """Whether the polar angle of the local (x, y) lies in the sector (its ends included to 1e-12 rad, so that two
    neighbouring sectors leave no gap)."""
    if sector[1] - sector[0] >= 360.0:
        return np.ones(np.shape(x), bool)
    mid, half = math.radians(0.5 * (sector[0] + sector[1])), math.radians(0.5 * (sector[1] - sector[0]))
    c, s = math.cos(mid), math.sin(mid)
    return np.abs(np.arctan2(y * c - x * s, x * c + y * s)) <= half + 1e-12


@dataclass(frozen=True)
class Cylinder:
    """A circular cylinder of ``radius`` about the local z axis, |z| <= ``half_length`` (mm; the ground edge of a
    plate or a lens): *minus* inside, *plus* outside. ``sector`` (phi0, phi1): only the wall between these polar
    angles (degrees, from the local x axis towards the local y; phi0 < phi1 <= phi0 + 360): the round face of a
    half-cylinder, a wall of a bent flat bar. None: the whole cylinder."""
    radius: float
    half_length: float
    sector: tuple | None = None

    def __post_init__(self):
        if not (self.radius > 0 and self.half_length > 0 and math.isfinite(self.radius)
                and math.isfinite(self.half_length)):
            raise ValueError("a cylinder needs a finite radius and half-length > 0")
        object.__setattr__(self, "sector", _checked_sector(self.sector))


@dataclass(frozen=True)
class Torus:
    """A round tube of ``radius`` a whose centre line runs on the circle of radius ``major`` R about the local z axis
    (mm; the wall of a bent rod or fibre): *minus* inside the tube, *plus* outside. ``sector`` (phi0, phi1): only the
    wall between these polar angles (degrees, as ``Cylinder``'s); None: the whole ring. R > a: a tube that cuts
    through itself is refused (``rays.torus_radius``)."""
    major: float
    radius: float
    sector: tuple | None = None

    def __post_init__(self):
        if not (self.radius > 0 and math.isfinite(self.radius) and math.isfinite(self.major)):
            raise ValueError("a torus needs finite radii > 0")
        if not self.major > self.radius:
            raise coded(ValueError(T("a tube of radius {a} mm cannot be bent to the radius {R} mm: the bend's radius "
                                     "must exceed the tube's", a=float(self.radius), R=float(self.major))),
                        "rays.torus_radius")
        object.__setattr__(self, "sector", _checked_sector(self.sector))


def torus_quartic(R: float, a: float, w, z, p, dz, on_wall=False):
    """The coefficients (c0, c1, c2, c3), a (4, N) array, of the monic quartic for the points where a ray of unit
    direction meets the torus of radii R, a (module docstring): at its start w = rho - R, z the height above the
    bend's plane, ``p`` = x d_x + y d_y, ``dz``. ``on_wall`` (N,): the ray starts on the wall, w^2 + z^2 = a^2 is
    taken as exact (c0 = 0; the other three are the cubic of the remaining roots)."""
    rho = R + w
    m = np.where(on_wall, 0.0, w * w + z * z - a * a)
    g = 2.0 * R * w + m
    b = p + z * dz
    return np.stack([m * (4.0 * R * R + 4.0 * R * w + m),
                     np.where(on_wall, 8.0 * R * (w * p + z * dz * rho), 4.0 * (p * g + z * dz * (g + 2.0 * R * R))),
                     4.0 * b * b + 4.0 * R * R * dz * dz + 2.0 * g, 4.0 * b])


def _torus_distances(sh: Torus, q, d, departing):
    """The distances (4, N) from the local points q along the unit directions d to every crossing of the whole torus
    ahead (NaN: none); for the rays ``departing`` from it the root at their start is divided out."""
    b0 = _dot(q, d)
    disc = b0 * b0 - _dot(q, q) + (sh.major + sh.radius) ** 2 * (1.0 + 1e-12)  # the ball around the torus
    out = np.full((4, len(q)), np.nan)
    root = np.sqrt(np.maximum(disc, 0.0))
    near = (disc > 0) & (root - b0 > 0)
    for sel, on in ((np.flatnonzero(near & ~departing), False), (np.flatnonzero(near & departing), True)):
        if not len(sel):
            continue
        qs, ds = q[sel], d[sel]
        t0 = np.zeros(len(sel)) if on else np.maximum(-b0[sel] - root[sel], 0.0)  # from afar: from the ball's surface
        qs = qs + t0[:, None] * ds
        w = np.hypot(qs[:, 0], qs[:, 1]) - sh.major
        c = torus_quartic(sh.major, sh.radius, w, qs[:, 2], qs[:, 0] * ds[:, 0] + qs[:, 1] * ds[:, 1], ds[:, 2], on)
        hi = root[sel] - b0[sel] - t0
        out[1 if on else 0:, sel] = numerics.real_roots(c[1:] if on else c, 0.0, hi) + t0
    return out


@dataclass(frozen=True)
class Coating:
    """A real mirror's reflecting layers: the ``metal`` (a ``Medium`` with its kappa: ``Material("al_rakic")``,
    ``"ag_johnson_christy"``, ``"au_johnson_christy"``), taken as thick (opaque: nothing is transmitted), under the
    dielectric ``layers`` ((medium, thickness in nm), ...) counted from the side of the light (a protective SiO2 or
    MgF2 film). Its amplitude reflection coefficients r_s, r_p for each ray's angle are those of
    ``interfaces.stack`` (the characteristic matrices of the layers; Born & Wolf's sign for p; the tests compare
    them), with the real part of the incidence medium's index (the module docstring's convention); at exactly grazing
    incidence both are -1 (the limit; the p admittance diverges there). ``Coating(None)``
    is not allowed: an ideal mirror is a mirror surface without a coating (``PosedSurface.idealised``)."""
    metal: Medium
    layers: tuple = ()
    name: str = ""

    def __post_init__(self):
        if not isinstance(self.metal, Medium):
            raise ValueError("a coating needs the metal's medium")
        lay = tuple((m, float(d)) for m, d in self.layers)
        if not all(isinstance(m, Medium) and math.isfinite(d) and d >= 0 for m, d in lay):
            raise ValueError("a coating's layers are (medium, thickness >= 0 nm) pairs")
        object.__setattr__(self, "layers", lay)
        if not self.name:
            object.__setattr__(self, "name", "+".join([self.metal.name] + [m.name for m, _ in lay]))

    def r(self, n0, sin2, lam_nm: float) -> tuple:
        """(r_s, r_p) (complex arrays) for incidence from a medium of real index ``n0`` at sin^2(i) = ``sin2``."""
        lam = float(lam_nm)
        sin2 = np.asarray(sin2, float)
        n0 = np.broadcast_to(np.asarray(n0, float), sin2.shape)
        kx2 = n0 * n0 * sin2
        q0 = n0 * np.sqrt(np.maximum(1.0 - sin2, 0.0))

        def q_of(m):
            nc = complex(m.n(lam), m.kappa(lam))
            arg = nc * nc - kx2
            return nc, np.sqrt(arg.real + 1j * np.abs(arg.imag))  # the forward root: Im >= 0, Re >= 0

        nm, qm = q_of(self.metal)
        out = []
        with np.errstate(divide="ignore", invalid="ignore"):
            for pol in ("s", "p"):
                eta0 = q0 if pol == "s" else n0 * n0 / q0
                B = np.ones(sin2.shape, complex)
                C = qm if pol == "s" else nm * nm / qm
                for m, d in reversed(self.layers):
                    nj, qj = q_of(m)
                    eta = qj if pol == "s" else nj * nj / qj
                    delta = 2.0 * math.pi * qj * d / lam
                    cd, sd = np.cos(delta), np.sin(delta)
                    B, C = cd * B - 1j * sd / eta * C, -1j * eta * sd * B + cd * C
                r = (eta0 * B - C) / (eta0 * B + C)
                out.append(r if pol == "s" else -r)
        # at exactly grazing incidence (q0 = 0) the p admittance n0^2 / q0 is infinite: r_p's limit is -1 (r_s's too)
        out[1] = np.where(q0 == 0.0, -1.0 + 0.0j, out[1])
        return out[0], out[1]


@dataclass(frozen=True)
class PosedSurface:
    """A surface of a ``Scene``: its ``shape`` (``Quadric``, ``Sphere``, ``Cylinder``, ``Torus``) at its ``pose``; for
    a quadric its clear ``aperture`` in local x, y (``Circle``, ``Annulus``, ``Rect``, ``Polygon``,
    ``CircularSegment``; None: unbounded, only where the quadric exists at every height); ``kind``: "refract"
    (Fresnel's split between the media ``minus`` and ``plus``), "mirror" (reflects on the side(s) ``reflects`` —
    "minus", "plus" or "both", also "before"/"after", "inside"/"outside" — with the ``coating``'s r_s, r_p, or as an
    ideal mirror without one: R = 1, r_s = -1, r_p = +1, a perfect conductor's, an idealisation; light reaching a side
    that does not reflect is absorbed by the mirror's opaque back), or "stop" (absorbs: a screen, an iris's plate, a
    lens's blackened mount or edge). The medium of a side is checked against the ray's own where it is given (None:
    not checked; a mirror's or a stop's other side)."""
    shape: object
    pose: Pose = Pose()
    aperture: object = None
    kind: str = "refract"
    minus: Medium | None = None
    plus: Medium | None = None
    coating: Coating | None = None
    reflects: str = "minus"
    name: str = ""

    def __post_init__(self):
        if not isinstance(self.shape, (Quadric, Sphere, Cylinder, Torus)):
            raise ValueError("a posed surface's shape is a Quadric, a Sphere, a Cylinder or a Torus")
        if not isinstance(self.pose, Pose):
            raise ValueError("a posed surface needs a Pose")
        if self.kind not in ("refract", "mirror", "stop"):
            raise ValueError("a posed surface's kind is 'refract', 'mirror' or 'stop'")
        if self.reflects not in _SIDES:
            raise ValueError("reflects is 'minus', 'plus' or 'both' (or 'before'/'after', 'inside'/'outside')")
        object.__setattr__(self, "reflects", _SIDES[self.reflects])
        if self.kind == "refract" and (self.minus is None or self.plus is None):
            raise ValueError("a refracting surface needs the media on both sides")
        if self.coating is not None and self.kind != "mirror":
            raise ValueError("only a mirror carries a coating")
        if self.aperture is not None and not isinstance(self.shape, Quadric):
            raise ValueError("an aperture belongs to a quadric (a sphere is whole, a cylinder and a torus take a "
                             "sector)")
        if isinstance(self.shape, Quadric):
            c, K = self.shape.c, self.shape.K
            rmax = math.inf if self.aperture is None else self.aperture.rmax
            if c != 0.0 and not (1.0 - (1.0 + K) * c * c * rmax ** 2 > 0.0 if math.isfinite(rmax)
                                 else (1.0 + K) <= 0.0 or isinstance(self.aperture, Annulus)):
                raise coded(ValueError(T("the surface {name} does not reach its clear aperture {semi} mm (R = {R} "
                                         "mm, K = {K}): a sphere needs |R| above the aperture's radius",
                                         name=self.name or "-", semi=rmax, R=self.shape.R, K=K)),
                            "rays.radius_small")

    @property
    def idealised(self) -> bool:
        """True for an ideal mirror (R = 1 without absorption: an idealisation a world flags)."""
        return self.kind == "mirror" and self.coating is None


def surface(vertex=(0.0, 0.0, 0.0), axis=(0.0, 0.0, 1.0), *, R: float = math.inf, K: float = 0.0, aperture=None,
            kind: str = "refract", before: Medium | None = None, after: Medium | None = None, coating=None,
            reflects: str = "before", up=None, name: str = "") -> PosedSurface:
    """A posed quadric (a plane, a spherical cap, a conic): ``before`` the medium on its minus side (the side the
    local axis comes from), ``after`` on its plus side, as ``Surface``'s ``after``."""
    return PosedSurface(Quadric(R, K), Pose(tuple(vertex), tuple(axis), up), aperture, kind, before, after, coating,
                        reflects, name)


def sphere(centre, radius: float, *, kind: str = "refract", inside: Medium | None = None,
           outside: Medium | None = None, coating=None, reflects: str = "outside", name: str = "") -> PosedSurface:
    """A whole sphere (a drop, the walls of a round flask)."""
    return PosedSurface(Sphere(radius), Pose(tuple(centre)), None, kind, inside, outside, coating, reflects, name)


class Scene:
    """Posed surfaces met in any order (``trace_scene``): ``surfaces`` (``PosedSurface``), ``ambient`` the medium
    around them (where the rays start unless told otherwise). ``media``: every medium of the scene once (by
    equality); ``idealisations``: the names of its ideal mirrors."""

    def __init__(self, surfaces, ambient: Medium = AIR):
        surfs = tuple(surfaces)
        if not surfs or not all(isinstance(s, PosedSurface) for s in surfs):
            raise ValueError("a scene needs one or more PosedSurface objects")
        self.surfaces = surfs
        self.ambient = ambient
        media = [ambient]
        for s in surfs:
            for m in (s.minus, s.plus):
                if m is not None and m not in media:
                    media.append(m)
        self.media = tuple(media)
        self._sides = tuple((-1 if s.minus is None else media.index(s.minus),
                             -1 if s.plus is None else media.index(s.plus)) for s in surfs)

    def medium_id(self, medium: Medium) -> int:
        if medium not in self.media:
            raise ValueError(f"{medium!r} is not a medium of the scene")
        return self.media.index(medium)

    @property
    def idealisations(self) -> list:
        return [s.name or f"surface {k}" for k, s in enumerate(self.surfaces) if s.idealised]

    @classmethod
    def from_system(cls, system: System) -> "Scene":
        """The posed form of a centred ``System`` (trivial poses): each refracting surface or mirror with its clear
        aperture as a ``Circle``, each stop as an opaque ``Annulus`` from its clear semi-diameter outwards. A centred
        trace stops a ray outside a lens's clear aperture (the opaque mount); here it misses that surface (no mount
        is built): the two agree on every ray that stays inside the clear apertures."""
        out = []
        for k, (s, st) in enumerate(zip(system.surfaces, system.forward.steps)):
            q = Quadric(s.R, s.K)
            pose = Pose((0.0, 0.0, float(s.z)))
            ap = None if not math.isfinite(s.semi) else Circle(s.semi)
            if s.stop:
                out.append(PosedSurface(q, pose, Annulus(s.semi), "stop", name=s.name or f"stop {k}"))
            elif s.mirror:
                out.append(PosedSurface(q, pose, ap, "mirror", st.before, st.before, None, "both", s.name))
            else:
                out.append(PosedSurface(q, pose, ap, "refract", st.before, st.after, name=s.name))
        return cls(out, system.medium_in)


def _quadric_roots(q, d, sh: Quadric):
    """The roots t1, t2 and their realness for a quadric in local coordinates (the arithmetic of ``_intersect``)."""
    qx, qy, qz = q[:, 0], q[:, 1], q[:, 2]
    dx, dy, dz = d[:, 0], d[:, 1], d[:, 2]
    c = sh.c
    if c == 0.0:
        t = -qz / dz
        return (t,), np.isfinite(t)
    k1 = 1.0 + sh.K
    a = c * (dx * dx + dy * dy + k1 * dz * dz)
    b = 2.0 * c * (qx * dx + qy * dy + k1 * qz * dz) - 2.0 * dz
    qq = c * (qx * qx + qy * qy + k1 * qz * qz) - 2.0 * qz
    disc = b * b - 4.0 * a * qq
    real = disc >= 0
    den = -b - np.where(b >= 0, 1.0, -1.0) * np.sqrt(np.where(real, disc, 0.0))
    return (2.0 * qq / den, den / (2.0 * a)), real


def _round_roots(q, d, a, b, cc):
    """The roots of a t^2 + 2 b t + cc = 0 without cancellation, and their realness."""
    disc = b * b - a * cc
    real = disc >= 0
    s = -b - np.where(b >= 0, 1.0, -1.0) * np.sqrt(np.where(real, disc, 0.0))
    return (s / a, cc / s), real


def _hit_distance(srf: PosedSurface, P, D, departing):
    """The distance along each ray (global P, D) to the surface's nearest valid point ahead (inf: none); for the rays
    ``departing`` from this surface the root at their start (the smallest |t|) is not counted."""
    q, d = srf.pose.to_local(P, D)
    sh = srf.shape
    best = np.full(len(P), np.inf)
    if isinstance(sh, Torus):
        return _torus_hit(sh, q, d, departing)
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        if isinstance(sh, Quadric):
            roots, real = _quadric_roots(q, d, sh)
        elif isinstance(sh, Sphere):
            roots, real = _round_roots(q, d, _dot(d, d), _dot(q, d), _dot(q, q) - sh.radius ** 2)
        else:
            roots, real = _round_roots(q, d, d[:, 0] ** 2 + d[:, 1] ** 2, q[:, 0] * d[:, 0] + q[:, 1] * d[:, 1],
                                       q[:, 0] ** 2 + q[:, 1] ** 2 - sh.radius ** 2)
        excl = [np.zeros(len(P), bool) for _ in roots]
        if departing.any():
            if len(roots) == 1:
                excl[0] = departing
            else:
                first = np.abs(roots[0]) <= np.abs(np.where(np.isnan(roots[1]), np.inf, roots[1]))
                excl = [departing & first, departing & ~first]
        for tt, ex in zip(roots, excl):
            good = real & np.isfinite(tt) & (tt > _T_AHEAD) & ~ex
            x, y, z = q[:, 0] + tt * d[:, 0], q[:, 1] + tt * d[:, 1], q[:, 2] + tt * d[:, 2]
            if isinstance(sh, Quadric):
                if sh.c != 0.0:
                    good &= 1.0 - (1.0 + sh.K) * sh.c * z >= -1e-12
                if srf.aperture is not None:
                    good &= srf.aperture.contains(x, y)
            elif isinstance(sh, Cylinder):
                good &= np.abs(z) <= sh.half_length * (1.0 + 1e-12)
                if sh.sector is not None:
                    good &= _in_sector(x, y, sh.sector)
            best = np.where(good & (tt < best), tt, best)
        if isinstance(sh, Quadric) and sh.c != 0.0:  # the Newton step of ``_intersect``
            c, k1 = sh.c, 1.0 + sh.K
            ok = np.isfinite(best)
            tb = np.where(ok, best, 0.0)
            x, y, z = q[:, 0] + tb * d[:, 0], q[:, 1] + tb * d[:, 1], q[:, 2] + tb * d[:, 2]
            F = c * (x * x + y * y + k1 * z * z) - 2.0 * z
            dF = 2.0 * c * (x * d[:, 0] + y * d[:, 1] + k1 * z * d[:, 2]) - 2.0 * d[:, 2]
            corr = np.where(ok & (dF != 0), F / dF, 0.0)
            best = np.where(np.abs(corr) <= 1e-9 * (1.0 + np.abs(tb)), best - corr, best)
    return best


def _torus_hit(sh: Torus, q, d, departing):
    """``_hit_distance`` for a torus: the nearest of its up to four crossings ahead inside the sector, then one Newton
    step on the distance to the wall (it takes up the start's own round-off off the wall)."""
    t = _torus_distances(sh, q, d, np.broadcast_to(np.asarray(departing, bool), (len(q),)))
    with np.errstate(divide="ignore", invalid="ignore"):
        good = t > _T_AHEAD
        if sh.sector is not None:
            good &= _in_sector(q[:, 0] + t * d[:, 0], q[:, 1] + t * d[:, 1], sh.sector)
        best = np.min(np.where(good, t, np.inf), axis=0)
        ok = np.isfinite(best)
        X = q + np.where(ok, best, 0.0)[:, None] * d
        rho = np.hypot(X[:, 0], X[:, 1])
        far = np.hypot(rho - sh.major, X[:, 2])
        slope = ((rho - sh.major) * (X[:, 0] * d[:, 0] + X[:, 1] * d[:, 1]) / rho + X[:, 2] * d[:, 2]) / far
        corr = np.where(ok, (far - sh.radius) / slope, 0.0)
        return np.where(np.abs(corr) <= 1e-9 * (1.0 + np.where(ok, best, 0.0)), best - corr, best)


def _oriented_normal(srf: PosedSurface, Pa, Da):
    """(N, plus_going): the unit normal at the global points Pa oriented along the rays Da (as ``_normal``) and
    whether each ray crosses from the minus to the plus side."""
    q, d = srf.pose.to_local(Pa, Da)
    sh = srf.shape
    if isinstance(sh, Quadric):
        c = sh.c
        if c == 0.0:
            N = np.zeros_like(q)
            N[:, 2] = np.where(d[:, 2] < 0, -1.0, 1.0)
            plus = d[:, 2] > 0
        else:
            N = np.stack([c * q[:, 0], c * q[:, 1], c * (1.0 + sh.K) * q[:, 2] - 1.0], axis=1)
            N /= np.sqrt(_dot(N, N))[:, None]
            s = _dot(N, d)
            plus = s < 0  # this N is -grad F's opposite: the plus side is where -N points
            N = N * np.where(s < 0, -1.0, 1.0)[:, None]
    else:
        N = q.copy()
        if isinstance(sh, Cylinder):
            N[:, 2] = 0.0
        elif isinstance(sh, Torus):  # from the tube's centre line: (rho - R) e_rho + z e_z
            N[:, :2] *= (1.0 - sh.major / np.hypot(q[:, 0], q[:, 1]))[:, None]
        N /= np.sqrt(_dot(N, N))[:, None]
        s = _dot(N, d)
        plus = s > 0
        N = N * np.where(s < 0, -1.0, 1.0)[:, None]
    return srf.pose.vectors_to_global(N), plus


def _new_fields(E, Da, Dn, Nn, cr, sin2i, amp_s, amp_p):
    """The carried fields after a surface (the s and p components of ``trace``)."""
    nrm = np.sqrt(sin2i)
    ok = nrm > 1e-15
    sv = cr / np.where(ok, nrm, 1.0)[:, None]
    if not ok.all():
        sv[~ok] = _orthonormal_to(Nn[~ok])
    p_in, p_out = _cross(sv, Da), _cross(sv, Dn)
    es = np.einsum("ikj,ij->ik", E, sv)
    ep = np.einsum("ikj,ij->ik", E, p_in)
    return (amp_s[:, None] * es)[:, :, None] * sv[:, None, :] + (amp_p[:, None] * ep)[:, :, None] * p_out[:, None, :]


@dataclass
class SceneRays:
    """The result of ``trace_scene``: every straight segment of every ray, in the order of their generations (a
    parent before its children). Per segment: ``P0``, ``D`` (the start and the direction), ``length`` (mm; inf for
    a ray that leaves the scene), ``P1`` (the end; NaN when escaping), ``power0``, ``power1`` (the ray's power at the
    start and the end, the bulk absorption between: the mean of the two carried fields' squared norms times the bulk
    factor, in the unit of the launched ``fields`` — with the default unit fields, a share of its launched ray's),
    ``opl0``, ``gpl0`` (the optical and group paths at the start, mm), ``medium`` (an index into ``media``),
    ``origin`` (the launched ray), ``parent`` (-1 for a launched ray), ``gen``, ``born`` (``BORN``), ``end``
    (``ENDS``), ``surface`` (the surface at the end, -1 when escaping), ``n_fresnel`` (the Fresnel and total
    reflections at refracting surfaces on its way), ``n_partial`` (of these, the partial Fresnel reflections only:
    the light a refracting surface splits off, a ghost's; a total reflection is not one), ``n_mirror`` (the mirror
    reflections), ``fields0`` (S, 2, 3, complex: the carried fields at the start; with ``keep_fields``). ``ledger``:
    where the launched power went (``trace_scene``)."""

    lam: float
    P0: np.ndarray
    D: np.ndarray
    length: np.ndarray
    P1: np.ndarray
    power0: np.ndarray
    power1: np.ndarray
    opl0: np.ndarray
    gpl0: np.ndarray
    medium: np.ndarray
    origin: np.ndarray
    parent: np.ndarray
    gen: np.ndarray
    born: np.ndarray
    end: np.ndarray
    surface: np.ndarray
    n_fresnel: np.ndarray
    n_mirror: np.ndarray
    n_partial: np.ndarray
    media: tuple
    ledger: dict
    fields0: np.ndarray | None = None

    @property
    def escaping(self) -> np.ndarray:
        """The segments that leave the scene (its outgoing light)."""
        return self.end == END_ESCAPE

    def path(self, seg: int) -> list:
        """[(surface, born), ...] of the segments from the launched ray to ``seg`` (the surface each began at, -1 for
        the launch)."""
        chain = []
        k = int(seg)
        while k >= 0:
            chain.append(k)
            k = int(self.parent[k])
        chain.reverse()
        out = []
        for i, k in enumerate(chain):
            out.append((-1 if i == 0 else int(self.surface[chain[i - 1]]), BORN[int(self.born[k])]))
        return out


def trace_scene(scene: Scene, lam_nm: float, P, D, *, medium: Medium | None = None, fields=None, split: bool = True,
                floor: float = 1e-6, max_events: int = 64, keep_fields: bool = False) -> SceneRays:
    """The non-sequential trace (module docstring): rays from ``P`` (N, 3; mm) along ``D`` (normalised here) in
    ``medium`` (default the scene's ambient) at ``lam_nm``, each to the nearest surface it meets, there refracted
    with Fresnel's split into a transmitted and a reflected ray (one ray under total reflection), reflected by a
    mirror (its coating's r_s, r_p or the ideal mirror's) or absorbed by a stop, until it leaves the scene.
    ``fields`` (N, 2, 3): the two carried fields (default two orthonormal unit fields: unpolarised light of unit
    power). ``split=False`` follows only the transmitted ray at a refracting surface (the reflected one under total
    reflection): the forward path, its reflected power booked as ``unsplit``. ``floor``: with ``split``, a child (a
    Fresnel or a mirror's) whose power is below floor times its launched ray's power is not followed (booked as
    ``floor``);
    ``max_events``: the most surfaces a ray meets (the rest ``truncated``).

    ``ledger`` (powers summed over the rays, in the launched rays' unit): ``launched``; ``escaped`` (leaving the
    scene in the ambient medium), ``escaped_in_medium`` (leaving it inside another medium: an open model),
    ``bulk`` (absorbed along the paths), ``mirror`` (absorbed by mirrors' coatings), ``stopped`` (by stops and the
    mirrors' backs; ``stopped_by_surface`` per surface), ``floor``, ``unsplit``, ``truncated``, ``mismatch`` (rays
    reaching a side whose declared medium is not their own: a scene to fix); ``balance`` = launched minus the rest
    (zero to round-off: Fresnel's T + R = 1 for every carried field)."""
    lam = float(lam_nm)
    P = np.array(P, float).reshape(-1, 3)
    D = np.array(D, float).reshape(-1, 3)
    if P.shape != D.shape:
        raise ValueError("P and D need the same shape (N, 3)")
    if not (0.0 <= floor < 1.0) or int(max_events) < 1:
        raise ValueError("0 <= floor < 1 and max_events >= 1")
    D = D / np.linalg.norm(D, axis=1)[:, None]
    n_rays = len(P)
    media = scene.media
    n_of = np.array([m.n(lam) for m in media])
    ng_of = np.array([m.group_index(lam) for m in media])
    k_of = np.array([m.kappa(lam) for m in media])
    m0 = scene.medium_id(scene.ambient if medium is None else medium)
    if fields is None:
        e1 = _orthonormal_to(D)
        E = np.stack([e1, _cross(D, e1)], axis=1).astype(complex)
    else:
        E = np.array(fields, complex).reshape(n_rays, 2, 3)
    p_launch = 0.5 * np.einsum("ikj,ikj->i", E, E.conj()).real
    st = {"P": P.copy(), "D": D.copy(), "E": E, "tau": np.ones(n_rays), "opl": np.zeros(n_rays),
          "gpl": np.zeros(n_rays), "med": np.full(n_rays, m0, np.int64), "last": np.full(n_rays, -1, np.int64),
          "origin": np.arange(n_rays), "parent": np.full(n_rays, -1, np.int64), "born": np.zeros(n_rays, np.int8),
          "nfr": np.zeros(n_rays, np.int64), "nmir": np.zeros(n_rays, np.int64), "npr": np.zeros(n_rays, np.int64)}
    led = {k: 0.0 for k in ("escaped", "escaped_in_medium", "bulk", "mirror", "floor", "unsplit", "truncated",
                            "mismatch")}
    stopped = np.zeros(len(scene.surfaces))
    segs = []
    offset = 0
    sides = scene._sides
    for gen in range(int(max_events) + 1):
        n = len(st["P"])
        if n == 0:
            break
        Pc, Dc, Ec = st["P"], st["D"], st["E"]
        pw0 = st["tau"] * 0.5 * np.einsum("ikj,ikj->i", Ec, Ec.conj()).real
        if gen == max_events:
            led["truncated"] += float(pw0.sum())
            break
        t = np.full(n, np.inf)
        hit = np.full(n, -1, np.int64)
        for j, srf in enumerate(scene.surfaces):
            tj = _hit_distance(srf, Pc, Dc, st["last"] == j)
            better = tj < t
            t = np.where(better, tj, t)
            hit = np.where(better, j, hit)
        esc = hit < 0
        kap = k_of[st["med"]]
        tt = np.where(esc, 0.0, t)
        att = np.where(kap > 0, np.exp(-4.0 * math.pi * kap * (tt * 1e6) / lam), 1.0)
        att = np.where(esc & (kap > 0), 0.0, att)
        P1 = Pc + tt[:, None] * Dc
        P1[esc] = np.nan
        seg = {"P0": Pc, "D": Dc, "length": t, "P1": P1, "power0": pw0, "power1": pw0 * att, "opl0": st["opl"],
               "gpl0": st["gpl"], "medium": st["med"], "origin": st["origin"], "parent": st["parent"],
               "gen": np.full(n, gen, np.int64), "born": st["born"], "end": np.full(n, END_ESCAPE, np.int8),
               "surface": hit, "n_fresnel": st["nfr"], "n_mirror": st["nmir"], "n_partial": st["npr"]}
        if keep_fields:
            seg["fields0"] = Ec
        segs.append(seg)
        amb = st["med"] == scene.media.index(scene.ambient)
        led["escaped"] += float(pw0[esc & amb].sum())
        led["escaped_in_medium"] += float(pw0[esc & ~amb].sum())
        h = ~esc
        led["bulk"] += float((pw0[h] - pw0[h] * att[h]).sum())
        # carry the hitting rays to their surfaces
        with np.errstate(invalid="ignore"):  # the escaping rays' inf is not used
            Pa = Pc + t[:, None] * Dc  # the centred tracer's arithmetic: P + t D
            opl = st["opl"] + n_of[st["med"]] * t
            gpl = st["gpl"] + ng_of[st["med"]] * t
        tau = np.where(kap > 0, st["tau"] * att, st["tau"])
        kids = []
        for j in np.unique(hit[h]):
            srf = scene.surfaces[int(j)]
            sel = np.flatnonzero(hit == j)
            seg["end"][sel] = {"refract": END_REFRACT, "mirror": END_MIRROR, "stop": END_STOP}[srf.kind]
            pw1 = pw0[sel] * att[sel]
            if srf.kind == "stop":
                stopped[j] += float(pw1.sum())
                continue
            Pj, Dj, Ej = Pa[sel], Dc[sel], Ec[sel]
            Nn, plus_going = _oriented_normal(srf, Pj, Dj)
            in_side = np.where(plus_going, sides[j][0], sides[j][1])  # the medium the ray comes from
            out_side = np.where(plus_going, sides[j][1], sides[j][0])
            med = st["med"][sel]
            if srf.kind == "mirror":
                refl = np.ones(len(sel), bool) if srf.reflects == "both" else (  # the side the light comes from
                    plus_going if srf.reflects == "minus" else ~plus_going)
                back = ~refl
                seg["end"][sel[back]] = END_BACK
                stopped[j] += float(pw1[back].sum())
                bad = refl & (in_side >= 0) & (in_side != med)
            else:
                bad = in_side != med
            if bad.any():
                seg["end"][sel[bad]] = END_MISMATCH
                led["mismatch"] += float(pw1[bad].sum())
            keep = ~bad if srf.kind == "refract" else (refl & ~bad)
            if not keep.any():
                continue
            sel, Pj, Dj, Ej, Nn, in_side, out_side, med = (x[keep] for x in (sel, Pj, Dj, Ej, Nn, in_side, out_side,
                                                                             med))
            cosi = _dot(Nn, Dj)
            cr = _cross(Dj, Nn)
            sin2i = _dot(cr, cr)
            Dr = Dj - 2.0 * cosi[:, None] * Nn
            Dr /= np.sqrt(_dot(Dr, Dr))[:, None]
            base = {"P": Pj, "tau": tau[sel], "opl": opl[sel], "gpl": gpl[sel], "origin": st["origin"][sel],
                    "parent": offset + sel, "last": np.full(len(sel), j, np.int64), "nfr": st["nfr"][sel],
                    "nmir": st["nmir"][sel], "npr": st["npr"][sel]}
            if srf.kind == "mirror":
                if srf.coating is None:
                    rs, rp = -np.ones(len(sel), complex), np.ones(len(sel), complex)
                else:
                    rs, rp = srf.coating.r(n_of[med], sin2i, lam)
                En = _new_fields(Ej, Dj, Dr, Nn, cr, sin2i, rs, rp)
                kid = dict(base, D=Dr, E=En, med=med, born=np.full(len(sel), MIRROR_REFLECT, np.int8))
                kid["nmir"] = base["nmir"] + 1
                p = kid["tau"] * 0.5 * np.einsum("ikj,ikj->i", En, En.conj()).real
                led["mirror"] += float((pw1[keep] - p).sum())
                if split:  # the floor, as for Fresnel's children: a chain between metal mirrors ends there
                    low = p < p_launch[kid["origin"]] * floor
                    led["floor"] += float(p[low].sum())
                    kid = {k: v[~low] for k, v in kid.items()}
                kids.append(kid)
                continue
            n1, n2 = n_of[in_side], n_of[out_side]
            mu = n1 / n2
            cos2t = 1.0 - mu * mu * sin2i
            tir = cos2t < 0
            ct = np.sqrt((1.0 - (n1 / n2) ** 2 * sin2i).astype(complex))  # Im >= 0: the decaying branch
            rs = (n1 * cosi - n2 * ct) / (n1 * cosi + n2 * ct)
            rp = (n2 * cosi - n1 * ct) / (n2 * cosi + n1 * ct)
            Er = _new_fields(Ej, Dj, Dr, Nn, cr, sin2i, rs, rp)
            rkid = dict(base, D=Dr, E=Er, med=in_side, born=np.where(tir, TIR_REFLECT, REFLECT).astype(np.int8))
            rkid["nfr"] = base["nfr"] + 1
            rkid["npr"] = base["npr"] + (~tir).astype(np.int64)
            tr = ~tir
            if tr.any():
                cost = np.sqrt(np.where(tr, cos2t, 0.0))
                Dn = mu[:, None] * Dj + (cost - mu * cosi)[:, None] * Nn
                Dn /= np.sqrt(_dot(Dn, Dn))[:, None]
                g = 2.0 * np.sqrt(n1 * cosi * n2 * cost)
                amp_s, amp_p = g / (n1 * cosi + n2 * cost), g / (n2 * cosi + n1 * cost)
                Et = _new_fields(Ej, Dj, Dn, Nn, cr, sin2i, amp_s.astype(complex), amp_p.astype(complex))
                tkid = dict(base, D=Dn, E=Et, med=out_side, born=np.full(len(sel), TRANSMIT, np.int8))
                tkid = {k: v[tr] for k, v in tkid.items()}
            else:
                tkid = None
            if split:
                for kid in ([rkid] if tkid is None else [rkid, tkid]):
                    p = kid["tau"] * 0.5 * np.einsum("ikj,ikj->i", kid["E"], kid["E"].conj()).real
                    low = p < floor * p_launch[kid["origin"]]
                    led["floor"] += float(p[low].sum())
                    kids.append({k: v[~low] for k, v in kid.items()})
            else:
                pr = rkid["tau"] * 0.5 * np.einsum("ikj,ikj->i", Er, Er.conj()).real
                led["unsplit"] += float(pr[tr].sum())
                kids.append({k: v[tir] for k, v in rkid.items()})
                if tkid is not None:
                    kids.append(tkid)
        offset += n
        kids = [k for k in kids if len(k["P"])]
        if not kids:
            st = {"P": np.zeros((0, 3))}
            continue
        st = {k: np.concatenate([kd[k] for kd in kids]) for k in kids[0]}
    cat = {k: np.concatenate([s[k] for s in segs]) if segs else np.zeros(0) for k in (segs[0] if segs else {})}
    led["launched"] = float(p_launch.sum())
    led["stopped"] = float(stopped.sum())
    led["stopped_by_surface"] = stopped
    led["balance"] = led["launched"] - sum(led[k] for k in ("escaped", "escaped_in_medium", "bulk", "mirror",
                                                            "stopped", "floor", "unsplit", "truncated", "mismatch"))
    return SceneRays(lam=lam, media=media, ledger=led, fields0=cat.pop("fields0", None), **cat)


def flat_face(points, inward, *, kind: str = "refract", inside: Medium | None = None,
              outside: Medium | None = None, coating=None, name: str = "") -> PosedSurface:
    """A plane face of a solid through the coplanar global ``points`` (k, 3; its outline, a polygon) with the normal
    ``inward`` into the solid: *minus* is ``outside``, *plus* is ``inside``; a mirror face reflects on the inside
    (a back-silvered face)."""
    p = np.asarray(points, float).reshape(-1, 3)
    w = np.asarray(inward, float)
    w = w / np.linalg.norm(w)
    if np.max(np.abs((p - p.mean(0)) @ w)) > 1e-9 * max(1.0, float(np.max(np.abs(p)))):
        raise ValueError("a flat face's points must lie in one plane normal to its inward normal")
    pose = Pose(tuple(p.mean(0)), tuple(w), tuple(p[1] - p[0]))
    q = pose.to_local(p)
    return PosedSurface(Quadric(), pose, Polygon(tuple(map(tuple, q[:, :2]))), kind, outside, inside, coating,
                        "plus" if kind == "mirror" else "minus", name)


def plate(pose: Pose, thickness: float, semi: float, glass: Medium, *, ambient: Medium = AIR, back: str = "glass",
          coating: Coating | None = None, edge: str = "stop", name: str = "plate") -> list:
    """A round plane-parallel plate: its front face at ``pose`` (the axis pointing into the glass), the back face
    ``thickness`` (mm) further, clear radius ``semi``; ``back``: "glass" (uncoated: the FRP's glass plate, two
    Fresnel faces) or "mirror" (a back-silvered mirror: the ``coating`` — e.g. ``Coating(Material(
    "ag_johnson_christy"))`` — seen through the glass, None for an ideal one); ``edge``: "stop" (ground and blackened:
    it absorbs, an idealisation of a ground edge, which scatters) or "refract" (polished). Returns its surfaces."""
    if not (thickness > 0 and semi > 0):
        raise ValueError("a plate needs a positive thickness and radius")
    if back not in ("glass", "mirror") or edge not in ("stop", "refract"):
        raise ValueError("back is 'glass' or 'mirror'; edge is 'stop' or 'refract'")
    ax = pose.matrix[:, 2]
    v = pose.origin
    up = tuple(pose.matrix[:, 1])
    front = PosedSurface(Quadric(), pose, Circle(semi), "refract", ambient, glass, name=name + ":front")
    p_back = Pose(tuple(v + thickness * ax), tuple(ax), up)
    if back == "mirror":
        rear = PosedSurface(Quadric(), p_back, Circle(semi), "mirror", glass, None, coating, "minus", name + ":back")
    else:
        rear = PosedSurface(Quadric(), p_back, Circle(semi), "refract", glass, ambient, name=name + ":back")
    rim = PosedSurface(Cylinder(semi, thickness / 2), Pose(tuple(v + 0.5 * thickness * ax), tuple(ax), up), None,
                       edge, glass if edge == "refract" else None, ambient if edge == "refract" else None,
                       name=name + ":edge")
    return [front, rear, rim]


def prism(pose: Pose, apex_deg: float, face: float, height: float, glass: Medium, *, ambient: Medium = AIR,
          base: str = "refract", ends: str = "stop", name: str = "prism") -> list:
    """A triangular prism, its principal section in the pose's local y-z plane and its edges along the local x
    (``height`` mm long): the apex angle ``apex_deg``, the two refracting faces ``face`` mm from the apex edge to the
    base; the apex up (+y) and the light along +z meets the first face (local z < 0); the section's centroid at the
    pose's vertex. ``base`` and ``ends`` (the triangles): "refract" (polished) or "stop" (ground, blackened: they
    absorb). Returns its five faces: first, second, base, the two ends."""
    A = math.radians(apex_deg)
    if not (0 < A < math.pi and face > 0 and height > 0):
        raise ValueError("a prism needs 0 < apex < 180 degrees and a positive face and height")
    h, w = face * math.cos(A / 2), 2 * face * math.sin(A / 2)
    tri = np.array([[2 * h / 3, 0.0], [-h / 3, -w / 2], [-h / 3, w / 2]])  # (y, z): apex, base left, base right
    hx = height / 2

    def g(x, yz):
        return pose.points_to_global(np.array([[x, yz[0], yz[1]]]))[0]

    centre = pose.origin
    faces = []
    for (i, j), kind, nm in (((0, 1), "refract", ":first"), ((0, 2), "refract", ":second"), ((1, 2), base, ":base")):
        pts = np.array([g(-hx, tri[i]), g(hx, tri[i]), g(hx, tri[j]), g(-hx, tri[j])])
        nrm = np.cross(pts[1] - pts[0], pts[3] - pts[0])
        nrm *= np.sign(np.dot(centre - pts.mean(0), nrm))
        faces.append(flat_face(pts, nrm, kind=kind, inside=glass if kind == "refract" else None,
                               outside=ambient if kind == "refract" else None, name=name + nm))
    for sx in (-1.0, 1.0):
        pts = np.array([g(sx * hx, p) for p in tri])
        faces.append(flat_face(pts, -sx * pose.matrix[:, 0], kind=ends, inside=glass if ends == "refract" else None,
                               outside=ambient if ends == "refract" else None, name=name + (":end-" if sx < 0 else
                                                                                           ":end+")))
    return faces


# half-cylinders (AB3, step E-OPT) ----------------------------------------------------------------------------------
def _half_ends(pose: Pose, radius: float, height: float, name: str) -> list:
    """The top and the bottom of a half-cylinder: half-discs that absorb."""
    ax = pose.matrix  # local x (along the flat face), y (the cylinder's axis), z (into the block)
    return [PosedSurface(Quadric(), Pose(tuple(pose.origin + s * 0.5 * height * ax[:, 1]), tuple(ax[:, 1]),
                                         tuple(ax[:, 0])), CircularSegment(radius, 0.0), "stop", name=name + nm)
            for s, nm in ((1.0, ":top"), (-1.0, ":bottom"))]


def _round_wall(pose: Pose, radius: float, height: float, half_angle: float, inside: Medium, outside: Medium,
                name: str) -> PosedSurface:
    """The round face of a half-cylinder about the pose's local y, from -half_angle to +half_angle (degrees) off its
    z."""
    ax = pose.matrix
    return PosedSurface(Cylinder(radius, 0.5 * height, (-half_angle, half_angle)),
                        Pose(tuple(pose.origin), tuple(ax[:, 1]), tuple(ax[:, 0])), None, "refract", inside, outside,
                        name=name)


def half_cylinder(pose: Pose, radius: float, height: float, glass: Medium, *, ambient: Medium = AIR,
                  name: str = "block") -> list:
    """A solid half-cylinder of ``radius`` and ``height`` (mm): the optical disc's block. The pose's vertex is the
    middle of its flat face, the pose's axis (local z) points into the block, its local y is the cylinder's axis: with
    the trivial pose the disc is the plane y = 0, the flat face the plane z = 0 and the round face lies at z > 0. The
    flat and the round face are polished; the top and the bottom absorb (LD's bodies stand on «one matt supporting
    surface»: a scatterer taken as black; rays in the disc's plane do not meet them). A turning disc is the same scene
    met by turned rays: many positions then go through one ``trace_scene``. Returns the flat face, the round one, the
    top, the bottom."""
    if not (radius > 0 and height > 0 and math.isfinite(radius) and math.isfinite(height)):
        raise ValueError("a half-cylinder needs a finite radius and height > 0")
    h = 0.5 * height
    ax = pose.matrix
    pts = [pose.origin + u * ax[:, 0] + v * ax[:, 1]
           for u, v in ((-radius, -h), (radius, -h), (radius, h), (-radius, h))]
    return [flat_face(pts, ax[:, 2], inside=glass, outside=ambient, name=name + ":flat"),
            _round_wall(pose, radius, height, 90.0, glass, ambient, name + ":round")] + \
        _half_ends(pose, radius, height, name)


def half_cylinder_cell(pose: Pose, radius: float, height: float, wall: float, liquid: Medium, wall_glass: Medium, *,
                       ambient: Medium = AIR, name: str = "cell") -> list:
    """A half-cylindrical cell filled with ``liquid``: outside a half-cylinder of ``radius`` and ``height`` (posed as
    ``half_cylinder``: the vertex in the middle of the flat outer face), walls of ``wall`` mm of ``wall_glass``, the
    round ones concentric about the outer flat face's middle line. The top and the bottom absorb. Returns the flat outer
    and inner faces, the round inner and outer walls, the top, the bottom. A ray through a plane wall leaves at Snell's
    angle for the liquid alone; the round walls turn a ray aimed at the vertex not at all."""
    if not (radius > 0 and height > 0 and math.isfinite(radius) and math.isfinite(height) and 0 < 2 * wall < radius):
        raise ValueError("a cell needs a finite radius and height > 0 and a wall thinner than half its radius")
    h = 0.5 * height
    ax = pose.matrix
    ri = radius - wall
    xi = math.sqrt(ri * ri - wall * wall)  # where the inner flat face meets the inner round one

    def face(x, z, inside, outside, nm):
        pts = [pose.origin + u * ax[:, 0] + v * ax[:, 1] + z * ax[:, 2]
               for u, v in ((-x, -h), (x, -h), (x, h), (-x, h))]
        return flat_face(pts, ax[:, 2], inside=inside, outside=outside, name=name + nm)

    return [face(radius, 0.0, wall_glass, ambient, ":flat outside"), face(xi, wall, liquid, wall_glass, ":flat inside"),
            _round_wall(pose, ri, height, math.degrees(math.acos(wall / ri)), liquid, wall_glass,
                        name + ":round inside"),
            _round_wall(pose, radius, height, 90.0, wall_glass, ambient, name + ":round outside")] + \
        _half_ends(pose, radius, height, name)
