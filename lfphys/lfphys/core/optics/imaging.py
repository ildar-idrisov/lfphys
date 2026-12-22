# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The image of a backlit picture on a screen at any place along a lens bench: the radiance theorem applied ray by ray
to exact rays (EX3, design ``sources/explore_EX3_lenses_2026-11-29_design.md`` §3.3, §3.4, §3.5, §4.1). Units: mm for
lengths, nm for wavelengths; the irradiance is in the picture's radiance unit times sr (a radiance in W m^-2 sr^-1
nm^-1 gives W m^-2 nm^-1).

**The picture** (``LambertianPicture``) is a plane z = z_obj of pixels of spectral radiance L_lam(pixel), each a
uniform Lambertian emitter (a transparency on a diffuser: stated). The picture's points are mutually incoherent, so
the images of its points add in power (incoherent imaging, stated).

**The direct trace** (``image_planes``). Rays leave every lit pixel, each from a point of the pixel and towards a point
of a disc in a plane z_s in front of the first surface (the *sampling disc*: a plane first stop itself, else a disc
that contains every ray from that point which can reach the first surface's clear aperture: the rim's own disc
where the rim is the surface's outline seen from the point, (|o| + semi) |dz/dr|_rim <= z_min - z_o — every point of
a bench —, else the bound |xy - o (1 - s_mid)| <= semi + |o| (1 - s_min) / 2 of a straight line from o to the
aperture on the plane z_min, s the line's parameter; a ray of the disc that does not reach the surface is lost, as
in the bench). Both points are stratified and jittered: the disc's N cells are
equal-area (rho = R sqrt((i + u) / n_r), phi = 2 pi (j + v) / n_a), the pixel's N cells a k1 x k2 grid, and every
pixel pairs them in its own random order. A ray from the pixel element dA to the disc's cell carries the power

    dP = L dA cos(theta) dOmega w,   dOmega = (A_disc / N) cos(theta) / r^2 = (A_disc / N) dz^2 / r^4 / cos(theta)

(r the distance from the start to the disc's point, dz the distance between their planes), so that dP = L dA (A_disc /
N) dz^2 / r^4 w, with w the ray's Fresnel and bulk weight from ``core.optics.rays`` (exact unpolarised, or the s/p
mean). This is the radiance theorem ray by ray: the brightness follows from the étendue, and the cos^4 fall-off, the
vignetting, the oblique Fresnel losses and the absorption are not added — they happen. Behind any surface the rays
are straight, so one trace serves every screen in a gap between two surfaces (or behind the last): a screen's
irradiance is the power that lands in each of its pixels divided by the pixel's area (a pixel average). A ray that
leaves a surface going backwards (D_z <= 0: a steep ray out of a strongly curved surface near its rim) never reaches a
screen behind that surface, as in ``Rays.to_plane``; behind the last surface it leaves the bench beside the lens (the
mounts are opaque) and is not counted in ``flux_out`` (its power per wavelength: ``info["flux_backward"]``). A screen
before the first surface sees the whole half-space and is ``free_space_planes``'s.

**The sampling error.** Every pixel's rays are two independent jittered samples (halves) of N / 2 cells each, the
image their mean; ``ImagePlanes.half_diff`` = (A - B) / 2 is per pixel an unbiased estimate of the image's own
sampling error in quadrature (E[((A - B) / 2)^2] = Var((A + B) / 2)); it is signed, so that the error of any linear
combination (a colour's X, Y, Z) is the same combination of it. The tests check this estimate against an
independent sample four times larger.

**Ghosts and arrival times.** With ``ghosts=True`` the same rays are traced along ``rays.ghost_paths`` (two Fresnel
reflections) and their light is added on the screens behind the last surface (``ImagePlanes.E_ghost`` keeps it
apart); with ``arrival=True`` every screen pixel keeps the earliest group path sum n_g L of the light reaching it
(the arrival time of a pulse of the backlight, t = path / c).

**The second method** (``image_psf_sum``): the image as a sum of point-spread functions. For heights h_k on the y
axis and every wavelength, the rays of a point (``spot``) are traced once per half; an object point at the height h
and the azimuth psi uses the rays of the node k or k + 1 chosen at random with the linear-interpolation weights, their
offsets from the node's centroid, the centroid and the power interpolated linearly in h, all rotated by psi (the
system is centred: rotational symmetry). Its own error (the interpolation between heights) is measured by the tests
against the direct trace.

**Before the first surface** (``free_space_planes``) a screen at the distance z from the picture receives the
irradiance E(p) = sum over pixels of L pi F(p, pixel), with F the exact view factor of a parallel rectangle from a
point, F = Phi(x2, y2) - Phi(x1, y2) - Phi(x2, y1) + Phi(x1, y1), Phi(a, b) = (1 / 2 pi) [A / sqrt(1 + A^2)
atan(B / sqrt(1 + A^2)) + B / sqrt(1 + B^2) atan(A / sqrt(1 + B^2))], A = a / z, B = b / z (the integral of
z^2 / (pi (r^2 + z^2)^2) over the rectangle, derived from Lambert's law; the tests check it against a quadrature). It
is exact for the pixelated picture (a linear convolution by FFT, no wrap-around): the design's sampled kernel and its
«captured fraction» are replaced by the exact pixel integral (the sampled kernel erred by 7e-4 of pi at z = 0.5 mm on
0.31 mm pixels). The values are the irradiance at the pixel centres of the picture's own lattice.

**Checks** (``etendue_irradiance``): the on-axis image irradiance of a uniform object in the closed form of the
étendue, E' / L = pi sin^2 U T / m^2, and the same with T and the bulk factor of each meridional angle,
E' / L = (2 pi / m^2) int_0^U w(theta) cos(theta) sin(theta) dtheta (Gauss-Legendre over theta; U by bisection on
the rays that pass). ``airy_radius``: 0.61 lam / (n' sin U'), the image-space cone from the axial point's rays;
``image_planes`` refuses (``imaging.diffraction_limited``) a set-up whose Airy radius exceeds a quarter of the
screen's pixel (diffraction would show: ``core.optics.pupil_psf``'s).

**Colour** (``to_xyz``): sum over lam of E_lam cmf(lam) dlam with the band each sample stands for (the midpoints
between samples; the ends half a spacing out); the colour-matching functions are the caller's (``tools.colour``: the
core does not import tools).

**Mirrors, tilted surfaces, screens on any side** (``image_screens``; AB4-b, step E-RP). ``image_planes`` takes centred
systems without mirrors (unchanged). ``image_screens`` takes a ``rays.Scene`` of posed surfaces traced
non-sequentially (``rays.trace_scene``: Fresnel's split down to a floor, real metal mirrors): the same radiance
theorem ray by ray, each pixel's rays aimed at a disc normal to the line from its point to a sphere that bounds the
entrance surface (dP = L dA cos(theta) (A_disc / N) cos(theta_d) / r^2, theta_d the ray's angle to the disc's
normal; every ray that can meet the entrance passes the disc), two independent halves as above. The screens
(``Screens``) stand along any axis — on the reflected side of a mirror, where the light travels back and the image's
sense is reversed, or beside an off-axis object when a bench tilts its mirror — and each screen position is its own
set-up: its opaque area catches every segment that crosses it, from the front (its image) or from the back (its own
shadow on the incoming light), and the light it intercepts is removed with every ray that light would have become.
Only the light that meets the entrance surface first is followed: the launch samples the cone to the entrance's
bounding sphere, so the light that passes beside the entrance (and any other light of the picture that meets no
surface) is sampled only in a margin of that cone, and keeping it would put a ring of computed-looking light on the
screens. It is taken as stopped by an opaque mount around the entrance, as ``image_planes``' lens mounts: the
picture's direct light on the screens is not included (a mirror's screens face the mirror, so it would reach only
their backs; behind a lens the mount stops it; where a world needs it and nothing stands between, it is the exact
view factor of ``free_space_planes``). With an ``entrance`` sphere (a caller's opening) the light that meets no
surface is left out likewise. The image of the light split off by Fresnel reflections at refracting surfaces is kept
apart (``E_ghost``; a total reflection is not a ghost: a prism used as a mirror forms the main image). The tests: a
concave mirror's point and extended images against the étendue's closed form, the shadow against the view factor of
the screen's rectangle, a lens against ``image_planes`` (on a window wider than its image: no light outside it), a
plane mirror's fold against the unfolded image.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from lfphys.codes import coded
from lfphys.core.optics import rays as R
from lfphys.i18n import T

ABOUT = {
    "layer": "core", "kind": "law",
    "title": T("The image of a picture through lenses: radiometry ray by ray"),
    "statement": T("A backlit picture is a plane of Lambertian pixels of spectral radiance; the power of every exact "
                   "ray is the radiance times its projected solid angle times its Fresnel and bulk weights (the "
                   "radiance theorem), and a screen's irradiance is the power landing in each pixel over its area. "
                   "One trace gives every screen position behind a surface; the image's sampling error is estimated "
                   "from two independent half-samples; a second method sums point-spread functions. Before the "
                   "lens a screen receives light from the whole picture: the exact view factor of every pixel. "
                   "Through mirrors and tilted surfaces (a posed scene) the screens stand on any side — on the "
                   "reflected side, beside an off-axis object — each casting its own shadow on the incoming light."),
    "validity": T("incoherent light (the picture's points add in power); geometrical optics, valid while the Airy "
                  "radius is small against the screen's pixel (checked; else the wave PSF); the picture a perfect "
                  "Lambertian emitter; a centred system without mirrors (ghosts of two reflections on screens behind "
                  "the last surface), or a posed scene with mirrors and screens on any side traced non-sequentially "
                  "down to a power floor, each screen opaque over its stated area, only the light that first meets "
                  "the entrance surface followed (the picture's direct light on the screens not included)"),
    "basis": [T("the radiance theorem (conservation of the étendue) and Lambert's law; Born & Wolf, Principles of "
                "Optics, §4.8"),
              T("the view factor of a rectangle from a point in a parallel plane, derived from Lambert's law and "
                "checked by quadrature")],
    "conflicts": [T("wave optics (core.optics.pupil_psf): diffraction blurs a point to at least the Airy disc, "
                    "which rays do not give")],
}


# --- the picture --------------------------------------------------------------------------------------------------
@dataclass
class LambertianPicture:
    """A backlit picture: ``radiance`` (n_lam, ny, nx; row 0 at the top, +y up, +x to the right; any non-negative
    unit of spectral radiance) at the wavelengths ``lams`` (nm), ``size`` (width, height in mm), on the plane
    ``z`` (mm), centred at ``centre`` (x, y). ``radiance`` may also be a function of the wavelength returning the
    (ny, nx) array."""

    radiance: object
    lams: object
    size: tuple
    z: float
    centre: tuple = (0.0, 0.0)

    def __post_init__(self):
        self.lams = np.atleast_1d(np.asarray(self.lams, float))
        if callable(self.radiance):
            self.radiance = np.stack([np.asarray(self.radiance(float(l)), float) for l in self.lams])
        L = np.asarray(self.radiance, float)
        if L.ndim == 2:
            L = L[None]
        if L.ndim != 3 or L.shape[0] != len(self.lams):
            raise ValueError("radiance needs the shape (n_lam, ny, nx) with one plane per wavelength")
        if not (np.all(np.isfinite(L)) and np.all(L >= 0)):
            raise ValueError("radiance must be finite and non-negative")
        self.radiance = L
        w, h = (float(self.size), float(self.size)) if np.ndim(self.size) == 0 else map(float, self.size)
        if not (w > 0 and h > 0 and math.isfinite(self.z)):
            raise ValueError("a picture needs a positive size and a finite plane")
        self.size = (w, h)
        self.centre = (float(self.centre[0]), float(self.centre[1]))

    @property
    def shape(self) -> tuple:
        return self.radiance.shape[1:]

    @property
    def pixel(self) -> tuple:
        """(dx, dy): the pixel's width and height (mm)."""
        ny, nx = self.shape
        return self.size[0] / nx, self.size[1] / ny

    def pixel_centres(self) -> tuple:
        """(x (nx,), y (ny,)): the pixel centres (mm; y from the top row down)."""
        ny, nx = self.shape
        dx, dy = self.pixel
        x = self.centre[0] - self.size[0] / 2 + (np.arange(nx) + 0.5) * dx
        y = self.centre[1] + self.size[1] / 2 - (np.arange(ny) + 0.5) * dy
        return x, y


# --- sampling -----------------------------------------------------------------------------------------------------
def _grid2(n: int) -> tuple:
    """(k1, k2) with k1 k2 = n and k1 the largest divisor <= sqrt(n)."""
    k1 = int(math.isqrt(n))
    while n % k1:
        k1 -= 1
    return k1, n // k1


def disc_cells(n_r: int, n_a: int, rng, n_sets: int = 1, jitter: bool = True) -> tuple:
    """Equal-area stratified points on the unit disc: (x, y) of shape (n_sets, n_r n_a); cell (i, j) holds
    rho = sqrt((i + u) / n_r), phi = 2 pi (j + v) / n_a with u, v uniform in [0, 1) (0.5 without jitter)."""
    i = np.repeat(np.arange(n_r), n_a)
    j = np.tile(np.arange(n_a), n_r)
    shape = (n_sets, n_r * n_a)
    u = rng.random(shape) if jitter else np.full(shape, 0.5)
    v = rng.random(shape) if jitter else np.full(shape, 0.5)
    rho = np.sqrt((i + u) / n_r)
    phi = 2.0 * math.pi * (j + v) / n_a
    return rho * np.cos(phi), rho * np.sin(phi)


def _first_extent(system: R.System) -> tuple:
    """(z_min, z_max, semi, z_rim, slope) of the first surface over its clear aperture: its leftmost and rightmost z,
    the clear semi-diameter, the rim's plane and |dz/dr| at the rim."""
    s = system.surfaces[0]
    if not math.isfinite(s.semi):
        raise ValueError("the first surface needs a finite clear semi-diameter (it bounds the light accepted)")
    zr = s.z + float(s.sag(s.semi))
    c, K = s.c, s.K
    slope = abs(c * s.semi / math.sqrt(1.0 - (1.0 + K) * c * c * s.semi ** 2)) if c != 0.0 else 0.0
    return min(s.z, zr), max(s.z, zr), s.semi, zr, slope


def sampling_discs(system: R.System, O) -> tuple:
    """For start points O (N, 3) in front of the first surface: the sampling discs' plane z_s, centres (N, 2) and
    radii (N,) that contain every straight ray from O to the first surface's clear aperture. Where
    (|O_xy| + semi) |dz/dr|_rim <= z_min - O_z (every bench point: the lines from O cross the surface once and the
    rim is its outline seen from O), the rim's own disc in the rim's plane — exact, no ray wasted; the same disc
    for every point then; otherwise the bound |xy - o (1 - s_mid)| <= semi + |o| (1 - s_min) / 2 on the plane z_min
    (module docstring)."""
    O = np.asarray(O, float).reshape(-1, 3)
    z0, z1, semi, zr, slope = _first_extent(system)
    if np.any(O[:, 2] >= z0):
        raise ValueError("the object points must lie in front of the first surface")
    rad = np.hypot(O[:, 0], O[:, 1])
    if np.all((rad + semi) * slope <= z0 - O[:, 2]):
        return zr, np.zeros((len(O), 2)), np.full(len(O), semi)
    s_min = (z0 - O[:, 2]) / (z1 - O[:, 2])
    s_mid = 0.5 * (1.0 + s_min)
    return z0, O[:, :2] * (1.0 - s_mid)[:, None], semi + rad * (1.0 - s_min) / 2.0


def _launch(system, O, ux, uy):
    """Rays from O (N, 3) towards the unit-disc points (ux, uy) (N,) mapped onto each start's sampling disc: P, D and
    the geometric factor g = cos(theta) dOmega * N_cells (per unit area of the start: multiply by 1 / N_cells)."""
    zs, c, rad = sampling_discs(system, O)
    Q = np.empty_like(O)
    Q[:, 0] = c[:, 0] + rad * ux
    Q[:, 1] = c[:, 1] + rad * uy
    Q[:, 2] = zs
    d = Q - O
    r2 = np.einsum("ij,ij->i", d, d)
    dz = zs - O[:, 2]
    g = math.pi * rad * rad * dz * dz / (r2 * r2)
    return O, d / np.sqrt(r2)[:, None], g


# --- gaps between surfaces ----------------------------------------------------------------------------------------
def _gap_of(system: R.System, z: float) -> int:
    """The index k of the last surface before the screen plane z (the screen lies between surface k and k + 1, or
    behind the last for k = len - 1); -1 before the first. Refused: a plane that cuts a surface's clear aperture."""
    S = system.surfaces
    k = -1
    for i, s in enumerate(S):
        r = np.linspace(0.0, s.semi, 33) if math.isfinite(s.semi) else np.zeros(1)
        zz = s.z + s.sag(r)
        if z > zz.max():
            k = i
        elif z >= zz.min():
            raise ValueError(f"the screen plane z = {z} mm cuts surface {i} (z {zz.min():.6g} … {zz.max():.6g} mm)")
        else:
            break
    return k


# --- results ------------------------------------------------------------------------------------------------------
@dataclass
class ImagePlanes:
    """The images on the screens: ``E`` (n_z, n_lam, py, px) the spectral irradiance (pixel averages; the picture's
    radiance unit times sr), ``half_diff`` the signed half difference of the two half-samples (its rms is the
    sampling error of ``E``), ``z`` the screens, ``lams``, ``x`` (px,) and ``y`` (py,) the pixel centres (mm; y
    from the top row down), ``pixel`` (dx, dy); the flux balance per wavelength: ``flux_launched`` (the power of
    every launched ray before its weights), ``flux_out`` (the power of the rays alive behind the last surface, the
    ghosts' excluded; the rays that leave it going backwards excluded too), ``flux_ghost`` (the ghosts' light behind
    the last surface), ``flux_window`` (n_z, n_lam: the
    power landing in each screen's window); ``fates`` (counts of the forward rays by fate, all wavelengths);
    ``E_ghost`` (n_z, n_lam, py, px; with ghosts only, included in ``E``); ``airy_ratio`` (the Airy radius at the
    longest wavelength over the smaller pixel side; None if not computed); ``rays`` (per pixel and wavelength);
    ``arrival`` (n_z, py, px; with ``arrival=True``): the earliest group path (mm) of the light in each pixel, NaN
    where none arrives."""

    E: np.ndarray
    half_diff: np.ndarray
    z: np.ndarray
    lams: np.ndarray
    x: np.ndarray
    y: np.ndarray
    pixel: tuple
    flux_launched: np.ndarray
    flux_out: np.ndarray
    flux_ghost: np.ndarray
    flux_window: np.ndarray
    fates: dict
    rays: int
    E_ghost: np.ndarray | None = None
    airy_ratio: float | None = None
    arrival: np.ndarray | None = None
    method: str = "direct"
    info: dict = field(default_factory=dict)

    def sampling_error(self, weights=None, lit: float = 0.05) -> np.ndarray:
        """Per screen (n_z,): the relative rms sampling error on the lit pixels of sum_lam weights_lam E_lam
        (default: every weight 1) — pixels above ``lit`` of that screen's maximum."""
        wts = np.ones(len(self.lams)) if weights is None else np.asarray(weights, float)
        img = np.einsum("zlyx,l->zyx", self.E, wts)
        err = np.einsum("zlyx,l->zyx", self.half_diff, wts)
        out = np.full(len(self.z), np.nan)
        for i in range(len(self.z)):
            m = img[i] > lit * img[i].max() if img[i].max() > 0 else np.zeros_like(img[i], bool)
            if m.any():
                out[i] = float(np.sqrt(np.mean((err[i][m] / img[i][m]) ** 2)))
        return out


def _screen_grid(window, pixels, centre=(0.0, 0.0)) -> tuple:
    wx, wy = (float(window), float(window)) if np.ndim(window) == 0 else map(float, window)
    px, py = (int(pixels), int(pixels)) if np.ndim(pixels) == 0 else map(int, pixels)
    if not (wx > 0 and wy > 0 and px > 0 and py > 0):
        raise ValueError("the screen needs a positive window and pixel count")
    x0, y1 = centre[0] - wx / 2, centre[1] + wy / 2
    x = x0 + (np.arange(px) + 0.5) * wx / px
    y = y1 - (np.arange(py) + 0.5) * wy / py
    return wx, wy, px, py, x0, y1, x, y


def _bin(H, pw, plane_offset, wx, wy, px, py, x0, y1):
    """Flat indices into (planes x lam) x py x px and weights of the rays landing in the windows: H (k, n, 2) the
    positions on k planes, ``plane_offset`` (k,) each plane's index in the (planes x lam) stack."""
    ix = np.floor((H[..., 0] - x0) * (px / wx))
    iy = np.floor((y1 - H[..., 1]) * (py / wy))
    ok = (ix >= 0) & (ix < px) & (iy >= 0) & (iy < py)
    flat = (plane_offset[:, None] * (py * px) + iy.astype(np.int64) * px + ix.astype(np.int64))
    return flat[ok], np.broadcast_to(pw, ok.shape)[ok]


def _bin_rays(acc, P, D, pw, zs, plane_offset, wx, wy, px, py, x0, y1, arrival=None):
    """Add the power ``pw`` of straight rays (P, D) to ``acc`` ((planes x lam) * py * px) on the planes zs (k,), each
    plane at its index ``plane_offset`` in the stack: the pixel coordinate is linear in z, u = A + B z (one plane at
    a time, so that the arrays stay in the cache). ``arrival``: (arr (planes * py * px), plane indices (k,), group
    paths at P, n_g of the last medium): the earliest group path per pixel is kept in arr. The planes lie ahead of P
    (behind the surface the rays left): a ray going backwards (D_z <= 0) reaches none of them and is not binned."""
    fwd = D[:, 2] > 0.0
    if not fwd.all():
        P, D, pw = P[fwd], D[fwd], pw[fwd]
        if arrival is not None:
            arrival = (arrival[0], arrival[1], arrival[2][fwd], arrival[3])
    tz = 1.0 / D[:, 2]
    sx, sy = px / wx, py / wy
    Bx = D[:, 0] * tz * sx
    By = -D[:, 1] * tz * sy
    Ax = (P[:, 0] - x0) * sx - Bx * P[:, 2]
    Ay = (y1 - P[:, 1]) * sy - By * P[:, 2]
    npix = py * px
    u = np.empty_like(Ax)
    v = np.empty_like(Ax)
    for z, off in zip(np.asarray(zs, float), plane_offset):
        np.multiply(Bx, z, out=u)
        u += Ax
        np.multiply(By, z, out=v)
        v += Ay
        ok = (u >= 0) & (u < px) & (v >= 0) & (v < py)
        idx = v[ok].astype(np.int64) * px + u[ok].astype(np.int64)
        acc[off * npix:(off + 1) * npix] += np.bincount(idx, pw[ok], minlength=npix)
        if arrival is not None:
            arr, planes, gpl, ng = arrival
            k = planes[list(plane_offset).index(off)]
            g = gpl[ok] + ng * (z - P[ok, 2]) * tz[ok]
            np.minimum.at(arr[k * npix:(k + 1) * npix], idx, g)


def _carry(P, D, zs):
    """Positions (k, n, 2) of straight rays (P, D) on the planes zs (k,); NaN where a ray would have to go back to
    reach the plane (t < -1e-9 mm, as ``Rays.to_plane``) or runs parallel to it."""
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (np.asarray(zs, float)[:, None] - P[None, :, 2]) / D[None, :, 2]
    t = np.where(np.isfinite(t) & (t >= -R._T_TOL), t, np.nan)
    return np.stack([P[None, :, 0] + t * D[None, :, 0], P[None, :, 1] + t * D[None, :, 1]], axis=-1)


# --- the direct trace ---------------------------------------------------------------------------------------------
def image_planes(system: R.System, picture: LambertianPicture, z_screens, *, window, pixels, rays=(24, 48),
                 seed: int = 0, ghosts: bool = False, polarization: str = "exact", object_sampling: str = "area",
                 window_centre=(0.0, 0.0), check_diffraction: bool = True, arrival: bool = False,
                 chunk: int = 200_000) -> ImagePlanes:
    """The spectral images of ``picture`` on the screen planes ``z_screens`` (mm; behind the first surface, in any
    gap between surfaces or behind the last) by the direct trace (module docstring): ``window`` (mm; a number or
    (wx, wy)) centred at ``window_centre``, ``pixels`` (a number or (px, py)); ``rays`` = (n_r, n_a): the disc's
    cells per pixel and wavelength, split into two independent halves of n_r x n_a / 2 (n_a even); ``seed``;
    ``ghosts``: add the two-reflection ghost paths' light on the screens behind the last surface; ``polarization``
    as ``rays.trace``; ``object_sampling``: "area" (the start points stratified over each pixel) or "centre" (the
    pixel's centre); ``arrival``: also the earliest group path (mm; the arrival time t = path / c of a pulse
    leaving the whole picture at t = 0) per screen pixel over every ray and wavelength (``ImagePlanes.arrival``).
    Refused: ``imaging.window`` (no light in any window while light passes), and with
    ``check_diffraction`` ``imaging.diffraction_limited`` (the Airy radius above a quarter of a pixel)."""
    if system.has_mirrors:
        raise ValueError("image_planes takes systems without mirrors")
    n_r, n_a = map(int, rays)
    if n_r < 1 or n_a < 2 or n_a % 2:
        raise ValueError("rays = (n_r, n_a) with n_a even (two halves of n_r x n_a / 2 cells)")
    if object_sampling not in ("area", "centre"):
        raise ValueError("object_sampling is 'area' or 'centre'")
    zsc = np.atleast_1d(np.asarray(z_screens, float))
    gaps = np.array([_gap_of(system, z) for z in zsc])
    if np.any(gaps < 0):
        raise ValueError("a screen before the first surface sees the whole picture: free_space_planes")
    wx, wy, px, py, x0, y1, xs, ys = _screen_grid(window, pixels, window_centre)
    lams = picture.lams
    nz, nl = len(zsc), len(lams)
    last = len(system.surfaces) - 1
    airy_ratio = None
    if check_diffraction and np.any(gaps == last):
        lam_max = float(lams.max())
        rA = airy_radius(system, lam_max, picture.z)
        airy_ratio = rA / min(wx / px, wy / py)
        if airy_ratio > 0.25:
            raise coded(ValueError(T("the Airy radius {r:.3g} mm is {q:.2g} of the screen's pixel (above 0.25): "
                                     "diffraction shows, the image needs the wave PSF", r=rA, q=airy_ratio)),
                        "imaging.diffraction_limited")
    paths = {k: (system.forward if k == last else R.Path(f"to {k}", system.forward.steps[: k + 1]))
             for k in sorted(set(gaps.tolist()))}
    ghost_list = R.ghost_paths(system) if ghosts else []
    acc = np.zeros((2, nz * nl * py * px))
    accg = np.zeros((nz * nl * py * px)) if ghosts else None
    arr = np.full(nz * py * px, np.inf) if arrival else None
    f_launch, f_out, f_ghost, f_back = np.zeros(nl), np.zeros(nl), np.zeros(nl), np.zeros(nl)
    fates = {name: 0 for name in R.FATES}
    L = picture.radiance
    lit = np.argwhere(L.max(axis=0) > 0)
    xc, yc = picture.pixel_centres()
    dxp, dyp = picture.pixel
    dA = dxp * dyp
    n_half = n_r * n_a // 2
    k1, k2 = _grid2(n_half)
    rng = np.random.default_rng(seed)
    per = max(1, chunk // n_half)
    plane_lam = np.arange(nz)  # plane index; the flat offset adds the wavelength below
    for c0 in range(0, len(lit), per):
        idx = lit[c0:c0 + per]
        npx = len(idx)
        for h in range(2):
            ux, uy = disc_cells(n_r, n_a // 2, rng, n_sets=npx)
            O = np.empty((npx, n_half, 3))
            if object_sampling == "area":
                cell = np.argsort(rng.random((npx, n_half)), axis=1)  # each pixel pairs its cells in its own order
                a, b = cell // k2, cell % k2
                O[..., 0] = xc[idx[:, 1]][:, None] - dxp / 2 + (a + rng.random(a.shape)) / k1 * dxp
                O[..., 1] = yc[idx[:, 0]][:, None] - dyp / 2 + (b + rng.random(b.shape)) / k2 * dyp
            else:
                O[..., 0] = xc[idx[:, 1]][:, None]
                O[..., 1] = yc[idx[:, 0]][:, None]
            O[..., 2] = picture.z
            P0, D0, g = _launch(system, O.reshape(-1, 3), ux.ravel(), uy.ravel())
            g = g * (dA / n_half)
            for il, lam in enumerate(lams):
                Lp = np.repeat(L[il, idx[:, 0], idx[:, 1]], n_half)
                p0 = Lp * g
                f_launch[il] += 0.5 * p0.sum()
                for k, path in paths.items():
                    r = R.trace(system, lam, P0, D0, path=path, polarization=polarization)
                    sel = r.alive
                    pw = p0[sel] * r.w[sel]
                    if k == last:
                        fwd = r.D[sel, 2] > 0.0  # a ray going backwards leaves beside the lens (module docstring)
                        f_out[il] += 0.5 * pw[fwd].sum()
                        f_back[il] += 0.5 * pw[~fwd].sum()
                        for code, name in enumerate(R.FATES):
                            fates[name] += int(np.count_nonzero(r.fate == code)) if il == 0 else 0
                    iz = np.nonzero(gaps == k)[0]
                    _bin_rays(acc[h], r.P[sel], r.D[sel], pw, zsc[iz], iz * nl + il, wx, wy, px, py, x0, y1,
                              None if arr is None else (arr, iz, r.gpl[sel], r.ng_out))
                for gp in ghost_list:
                    r = R.trace(system, lam, P0, D0, path=gp, polarization=polarization)
                    sel = r.alive
                    pw = p0[sel] * r.w[sel]
                    f_ghost[il] += 0.5 * pw[r.D[sel, 2] > 0.0].sum()
                    iz = np.nonzero(gaps == last)[0]
                    add = np.zeros(acc.shape[1])
                    _bin_rays(add, r.P[sel], r.D[sel], pw, zsc[iz], iz * nl + il, wx, wy, px, py, x0, y1)
                    acc[h] += add
                    accg += 0.5 * add
    area = (wx / px) * (wy / py)
    A = acc.reshape(2, nz, nl, py, px) / area
    E = 0.5 * (A[0] + A[1])
    half = 0.5 * (A[0] - A[1])
    flux_window = E.sum(axis=(2, 3)) * area
    if f_out.sum() + f_ghost.sum() > 0 and not np.any(flux_window > 0):
        raise coded(ValueError(T("no light reaches the screen's window on any plane (window {w:.4g} mm)",
                                 w=max(wx, wy))), "imaging.window")
    Eg = None if accg is None else accg.reshape(nz, nl, py, px) / area
    if arr is not None:
        arr = arr.reshape(nz, py, px)
        arr[~np.isfinite(arr)] = np.nan
    return ImagePlanes(E=E, half_diff=half, z=zsc, lams=lams.copy(), x=xs, y=ys, pixel=(wx / px, wy / py),
                       flux_launched=f_launch, flux_out=f_out, flux_ghost=f_ghost, flux_window=flux_window,
                       fates=fates, rays=n_r * n_a, E_ghost=Eg, airy_ratio=airy_ratio, arrival=arr, method="direct",
                       info={"gaps": gaps, "object_sampling": object_sampling, "polarization": polarization,
                             "flux_backward": f_back})


# --- points: spots and the PSF sum --------------------------------------------------------------------------------
@dataclass
class Spot:
    """The rays of one object point behind the last surface: ``P``, ``D`` (n, 3) of the live rays that go on forwards
    (a ray leaving the last surface backwards reaches no plane behind it: not among them), ``power`` (n,)
    per unit area of the object and unit radiance (cos(theta) dOmega w), ``flux`` (their sum), ``launched`` (the sum
    before the weights), ``z`` (the planes), ``H`` (n_z, n, 2) the positions on them, ``centroid`` (n_z, 2) and
    ``rms`` (n_z,): the power-weighted centroid and rms radius about it."""

    P: np.ndarray
    D: np.ndarray
    power: np.ndarray
    flux: float
    launched: float
    z: np.ndarray
    H: np.ndarray
    centroid: np.ndarray
    rms: np.ndarray


def spot(system: R.System, lam_nm: float, obj_point, z_screens=(), *, rays=(64, 64), seed: int = 0,
         jitter: bool = True, polarization: str = "exact") -> Spot:
    """The rays of the object point ``obj_point`` (x, y, z) through the system to the planes ``z_screens``
    (behind the last surface): a stratified (jittered) grid of n_r x n_a cells over the sampling disc."""
    rng = np.random.default_rng(seed)
    n_r, n_a = map(int, rays)
    ux, uy = disc_cells(n_r, n_a, rng, jitter=jitter)
    O = np.repeat(np.asarray(obj_point, float).reshape(1, 3), n_r * n_a, axis=0)
    P0, D0, g = _launch(system, O, ux[0], uy[0])
    g = g / (n_r * n_a)
    r = R.trace(system, lam_nm, P0, D0, polarization=polarization)
    a = r.alive & (r.D[:, 2] > 0.0)  # a ray going backwards reaches no plane behind the last surface (Rays.to_plane)
    pw = g[a] * r.w[a]
    zs = np.atleast_1d(np.asarray(z_screens, float))
    for z in zs:
        if _gap_of(system, z) != len(system.surfaces) - 1:
            raise ValueError("spot: the planes must lie behind the last surface")
    H = _carry(r.P[a], r.D[a], zs)
    tot = pw.sum()
    if tot > 0:
        cen = np.einsum("kni,n->ki", H, pw) / tot
        rms = np.sqrt(np.einsum("kn,n->k", ((H - cen[:, None, :]) ** 2).sum(-1), pw) / tot)
    else:
        cen = np.full((len(zs), 2), np.nan)
        rms = np.full(len(zs), np.nan)
    return Spot(P=r.P[a], D=r.D[a], power=pw, flux=float(tot), launched=float(g.sum()), z=zs, H=H, centroid=cen,
                rms=rms)


def image_psf_sum(system: R.System, picture: LambertianPicture, z_screens, *, window, pixels, heights=33,
                  rays_per_height=(64, 64), samples=1152, seed: int = 0, polarization: str = "exact",
                  window_centre=(0.0, 0.0), chunk: int = 200_000) -> ImagePlanes:
    """The second method (module docstring): the images as a sum of point-spread functions on screens behind the
    last surface. ``heights``: the number of nodes from 0 to the picture's farthest corner (or an array of heights,
    increasing from 0); ``rays_per_height`` the spot's grid; ``samples`` per pixel and wavelength (two halves, each
    with its own spots)."""
    zsc = np.atleast_1d(np.asarray(z_screens, float))
    last = len(system.surfaces) - 1
    if any(_gap_of(system, z) != last for z in zsc):
        raise ValueError("image_psf_sum: the screens must lie behind the last surface")
    wx, wy, px, py, x0, y1, xs, ys = _screen_grid(window, pixels, window_centre)
    xc, yc = picture.pixel_centres()
    dxp, dyp = picture.pixel
    corner = math.hypot(max(abs(xc[0]), abs(xc[-1])) + dxp / 2, max(abs(yc[0]), abs(yc[-1])) + dyp / 2)
    hk = (np.linspace(0.0, corner * (1 + 1e-9), int(heights)) if np.ndim(heights) == 0
          else np.asarray(heights, float))
    if hk[0] != 0.0 or np.any(np.diff(hk) <= 0) or hk[-1] < corner:
        raise ValueError("heights must increase from 0 to the picture's farthest corner")
    lams = picture.lams
    nz, nl, nh = len(zsc), len(lams), len(hk)
    L = picture.radiance
    lit = np.argwhere(L.max(axis=0) > 0)
    dA = dxp * dyp
    n_half = int(samples) // 2
    k1, k2 = _grid2(n_half)
    rng = np.random.default_rng(seed)
    acc = np.zeros((2, nz * nl * py * px))
    f_launch, f_out = np.zeros(nl), np.zeros(nl)
    per = max(1, chunk // n_half)
    for il, lam in enumerate(lams):
        for h in range(2):
            nodes = [spot(system, lam, (0.0, hh, picture.z), zsc, rays=rays_per_height, seed=int(rng.integers(2 ** 62)),
                          polarization=polarization) for hh in hk]
            flux = np.array([s.flux for s in nodes])
            launched = np.array([s.launched for s in nodes])
            cen = np.stack([s.centroid for s in nodes])  # (nh, nz, 2)
            M = np.array([len(s.power) for s in nodes])
            q = [s.power / s.flux if s.flux > 0 else s.power for s in nodes]
            offs = [s.H - s.centroid[:, None, :] for s in nodes]  # (nz, n, 2)
            sub = np.random.default_rng(int(rng.integers(2 ** 62)))
            for c0 in range(0, len(lit), per):
                idx = lit[c0:c0 + per]
                npx = len(idx)
                cell = np.argsort(sub.random((npx, n_half)), axis=1)
                a, b = cell // k2, cell % k2
                ox = (xc[idx[:, 1]][:, None] - dxp / 2 + (a + sub.random(a.shape)) / k1 * dxp).ravel()
                oy = (yc[idx[:, 0]][:, None] - dyp / 2 + (b + sub.random(b.shape)) / k2 * dyp).ravel()
                Lp = np.repeat(L[il, idx[:, 0], idx[:, 1]], n_half) * (dA / n_half)
                hh = np.hypot(ox, oy)
                k = np.clip(np.searchsorted(hk, hh, side="right") - 1, 0, nh - 2)
                t = (hh - hk[k]) / (hk[k + 1] - hk[k])
                fl = (1 - t) * flux[k] + t * flux[k + 1]
                f_launch[il] += 0.5 * float((Lp * ((1 - t) * launched[k] + t * launched[k + 1])).sum())
                f_out[il] += 0.5 * float((Lp * fl).sum())
                cc = (1 - t)[None, :, None] * cen[k].transpose(1, 0, 2) + t[None, :, None] * cen[k + 1].transpose(1, 0, 2)
                kk = np.where(sub.random(len(hh)) < t, k + 1, k)
                cs, sn = np.where(hh > 0, oy / np.where(hh > 0, hh, 1), 1.0), np.where(hh > 0, -ox / np.where(hh > 0, hh, 1), 0.0)
                H = np.zeros((nz, len(hh), 2))
                pw = np.zeros(len(hh))
                for node in np.unique(kk):
                    m = kk == node
                    if M[node] == 0:
                        continue
                    j = sub.integers(0, M[node], int(m.sum()))
                    H[:, m] = offs[node][:, j]
                    pw[m] = Lp[m] * fl[m] * M[node] * q[node][j]
                H += cc
                # rotate the node frame (object on +y) to the object's azimuth: (0, h) -> (x, y)
                Hx = cs[None] * H[..., 0] - sn[None] * H[..., 1]
                Hy = sn[None] * H[..., 0] + cs[None] * H[..., 1]
                H = np.stack([Hx, Hy], axis=-1)
                iz = np.arange(nz)
                flt, ww = _bin(H, pw, iz * nl + il, wx, wy, px, py, x0, y1)
                acc[h] += np.bincount(flt, ww, minlength=acc.shape[1])
    area = (wx / px) * (wy / py)
    A = acc.reshape(2, nz, nl, py, px) / area
    E = 0.5 * (A[0] + A[1])
    return ImagePlanes(E=E, half_diff=0.5 * (A[0] - A[1]), z=zsc, lams=lams.copy(), x=xs, y=ys,
                       pixel=(wx / px, wy / py), flux_launched=f_launch, flux_out=f_out, flux_ghost=np.zeros(nl),
                       flux_window=E.sum(axis=(2, 3)) * area, fates={}, rays=2 * n_half, method="psf_sum",
                       info={"heights": hk})


# --- before the first surface -------------------------------------------------------------------------------------
def view_factor_corner(a, b, z):
    """Phi(a, b): the view factor from a point to the rectangle [0, a] x [0, b] of a parallel plane at the distance
    z (the foot of the normal at the corner; odd in a and in b): the integral of z^2 / (pi (r^2 + z^2)^2)."""
    A = np.asarray(a, float) / z
    B = np.asarray(b, float) / z
    sa, sb = np.sqrt(1.0 + A * A), np.sqrt(1.0 + B * B)
    return (A / sa * np.arctan(B / sa) + B / sb * np.arctan(A / sb)) / (2.0 * math.pi)


def view_factor_rect(px, py, x1, x2, y1, y2, z):
    """The view factor from the point (px, py) to the rectangle [x1, x2] x [y1, y2] of a parallel plane at the
    distance z: E = pi L F for a Lambertian rectangle of radiance L."""
    f = view_factor_corner
    return (f(x2 - px, y2 - py, z) - f(x1 - px, y2 - py, z) - f(x2 - px, y1 - py, z) + f(x1 - px, y1 - py, z))


@dataclass
class FreeSpacePlanes:
    """``E`` (n_z, n_lam, ny + 2 m, nx + 2 m): the irradiance at the pixel centres ``x``, ``y`` of the picture's
    lattice extended by ``margin`` pixels, on the planes at the distances ``dz`` (mm) in front of the picture;
    ``kernel_share`` (n_z,): the share of the hemisphere's projected solid angle that the kernel's support covers
    (information: the picture is finite, so the convolution is exact whatever it is)."""

    E: np.ndarray
    dz: np.ndarray
    lams: np.ndarray
    x: np.ndarray
    y: np.ndarray
    margin: int
    kernel_share: np.ndarray


def free_space_planes(picture: LambertianPicture, dz_list, margin: int = 0) -> FreeSpacePlanes:
    """The irradiance on screens parallel to the picture at the distances ``dz_list`` (mm, > 0) in front of it,
    nothing between (module docstring): exact for the pixelated picture, by a linear FFT convolution with the
    pixels' view factors. ``margin``: pixels added around the picture's lattice."""
    L = picture.radiance
    nl, ny, nx = L.shape
    m = int(margin)
    if m < 0:
        raise ValueError("margin >= 0")
    dzs = np.atleast_1d(np.asarray(dz_list, float))
    if np.any(~(dzs > 0)):
        raise ValueError("the screens lie in front of the picture (dz > 0)")
    dxp, dyp = picture.pixel
    Ny, Nx = ny + 2 * m, nx + 2 * m  # the output lattice
    # offsets (output - source) in pixels: -(ny - 1 + m) .. (ny - 1 + m)
    oy = np.arange(-(ny - 1 + m), ny + m)
    ox = np.arange(-(nx - 1 + m), nx + m)
    fy, fx = len(oy) + ny - 1, len(ox) + nx - 1
    Fy = 1 << int(math.ceil(math.log2(fy)))
    Fx = 1 << int(math.ceil(math.log2(fx)))
    out = np.zeros((len(dzs), nl, Ny, Nx))
    share = np.zeros(len(dzs))
    Lf = np.fft.rfft2(L, s=(Fy, Fx))
    for iz, dz in enumerate(dzs):
        # kernel G[o] = pi F(point at offset o from a source pixel's centre, that pixel); rows count downwards
        X = ox * dxp
        Y = -oy * dyp
        G = math.pi * view_factor_rect(X[None, :], Y[:, None], -dxp / 2, dxp / 2, -dyp / 2, dyp / 2, dz)
        share[iz] = G.sum() / math.pi
        Gf = np.fft.rfft2(G, s=(Fy, Fx))
        full = np.fft.irfft2(Lf * Gf[None], s=(Fy, Fx))
        # output pixel (i, j) of the extended lattice is source index (i - m, j - m); the offset index of o = 0 is
        # ny - 1 + m: the full convolution's index i_src + i_off maps to (i - m) + (o + ny - 1 + m) = i + ny - 1
        out[iz] = full[:, ny - 1: ny - 1 + Ny, nx - 1: nx - 1 + Nx]
    xc, yc = picture.pixel_centres()
    x = xc[0] + (np.arange(Nx) - m) * dxp
    y = yc[0] - (np.arange(Ny) - m) * dyp
    return FreeSpacePlanes(E=out, dz=dzs, lams=picture.lams.copy(), x=x, y=y, margin=m, kernel_share=share)


# --- checks -------------------------------------------------------------------------------------------------------
def _axial_alive(system, lam, z_obj, sin_t):
    """Whether the meridional ray from the axial point at the angle asin(sin_t) passes the system, and its weight."""
    st = np.atleast_1d(np.asarray(sin_t, float))
    D = np.stack([np.zeros_like(st), st, np.sqrt(1 - st * st)], axis=1)
    P = np.zeros_like(D)
    P[:, 2] = z_obj
    r = R.trace(system, lam, P, D)
    return r.alive, r.w, r


def _cone(system, lam, z_obj):
    """sin U: the largest meridional angle from the axial point that passes (bisection to 1e-13)."""
    z0, z1, semi, _, _ = _first_extent(system)
    hi = semi / math.hypot(semi, z0 - z_obj) * 1.5
    hi = min(hi, 1.0 - 1e-12)
    lo = 0.0
    if not _axial_alive(system, lam, z_obj, [0.0])[0][0]:
        raise coded(ValueError(T("no ray of the axial point passes the system")), "rays.no_light")
    if _axial_alive(system, lam, z_obj, [hi])[0][0]:
        raise ValueError("the cone of the axial point is not bounded by the system's apertures")
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if _axial_alive(system, lam, z_obj, [mid])[0][0]:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-13:
            break
    return lo


def etendue_irradiance(system: R.System, lam_nm: float, z_obj: float, m: float, n_quad: int = 64) -> dict:
    """The on-axis image irradiance per unit object radiance of a uniform Lambertian object at z_obj imaged with the
    (paraxial, caller's) magnification m: ``E_over_L`` = (2 pi / m^2) int_0^U w(theta) cos sin dtheta with each
    meridional ray's own weight (Gauss-Legendre, ``n_quad`` nodes); ``E_over_L_T0`` = pi sin^2 U T0 / m^2 with the
    weight of the axial ray; ``sinU``, ``T0`` (the axial ray's weight), ``flux_per_area`` (the integral without
    1/m^2)."""
    sinU = _cone(system, lam_nm, z_obj)
    U = math.asin(sinU)
    xg, wg = np.polynomial.legendre.leggauss(int(n_quad))
    th = 0.5 * U * (xg + 1.0)
    alive, w, _ = _axial_alive(system, lam_nm, z_obj, np.sin(th))
    if not alive.all():
        raise ValueError("a quadrature node inside the cone was stopped (an aperture not of the cone's edge)")
    integral = 2.0 * math.pi * 0.5 * U * float(np.sum(wg * w * np.cos(th) * np.sin(th)))
    T0 = float(_axial_alive(system, lam_nm, z_obj, [0.0])[1][0])
    return {"E_over_L": integral / m ** 2, "E_over_L_T0": math.pi * sinU ** 2 * T0 / m ** 2, "sinU": sinU, "T0": T0,
            "flux_per_area": integral}


def airy_radius(system: R.System, lam_nm: float, z_obj: float) -> float:
    """0.61 lam / (n' sin U') (mm) for the axial point at z_obj: U' the largest angle to the axis of the rays that
    leave the last surface (the meridional rays up to the cone's edge)."""
    sinU = _cone(system, lam_nm, z_obj)
    s = np.linspace(0.0, sinU, 257)
    alive, _, r = _axial_alive(system, lam_nm, z_obj, s)
    sinUp = float(np.max(np.hypot(r.D[alive, 0], r.D[alive, 1])))
    return 0.61 * lam_nm * 1e-6 / (r.n_out * sinUp)


# --- colour -------------------------------------------------------------------------------------------------------
def band_weights(lams) -> np.ndarray:
    """The band (nm) each wavelength sample stands for: from the midpoint with its lower neighbour to the midpoint
    with its upper one; the end samples extend half their neighbour's spacing outwards (the midpoint rule on a
    uniform grid)."""
    l = np.asarray(lams, float)
    if l.size == 1:
        return np.ones(1)
    if np.any(np.diff(l) <= 0):
        raise ValueError("wavelengths must increase")
    mid = 0.5 * (l[1:] + l[:-1])
    lo = np.concatenate([[l[0] - (mid[0] - l[0])], mid])
    hi = np.concatenate([mid, [l[-1] + (l[-1] - mid[-1])]])
    return hi - lo


def to_xyz(E, lams, cmf, axis: int = 1) -> np.ndarray:
    """X, Y, Z (last axis) of spectral images E (the wavelengths along ``axis``) with the caller's colour-matching
    functions ``cmf`` (n_lam, 3) at ``lams``: sum E_lam cmf_lam dlam (``band_weights``)."""
    E = np.moveaxis(np.asarray(E, float), axis, -1)
    c = np.asarray(cmf, float) * band_weights(lams)[:, None]
    return E @ c


# --- posed scenes: mirrors, tilted surfaces, screens on any side (AB4-b, step E-RP) ---------------------------------
@dataclass(frozen=True)
class Screens:
    """A line of screen positions: the planes through ``origin`` + s ``axis`` for s in ``distances`` (mm), normal to
    ``axis``, which is the direction the light travels when it reaches them (a mirror's screens: the reflected
    axis). The pixels' x, y are the screen's local axes seen against the light (from behind a translucent screen):
    y along ``up`` (its part normal to the axis; default the global y, or x for an axis within 0.08 degrees of y:
    ``rays.Pose``) and x = y x axis — for the axis (0, 0, 1) the global x, y of ``image_planes``. Where the image's
    orientation is shown and the axis may pass near y, give ``up``. A mirror reverses the sense of the light, so the
    image on a reflected screen is the mirror image of the one an unfolded system gives (tests)."""
    origin: tuple
    axis: tuple
    distances: tuple
    up: tuple | None = None

    def __post_init__(self):
        pose = R.Pose(tuple(self.origin), tuple(self.axis), self.up)
        object.__setattr__(self, "distances", tuple(float(s) for s in np.atleast_1d(self.distances)))
        if not self.distances or not all(math.isfinite(s) for s in self.distances):
            raise ValueError("screens need one or more finite distances")
        object.__setattr__(self, "_pose", pose)

    @property
    def frame(self) -> tuple:
        """(origin, ex, ey, axis): the screens' frame in global coordinates."""
        M = self._pose.matrix
        return self._pose.origin, M[:, 0], M[:, 1], M[:, 2]

    def centres(self) -> np.ndarray:
        o, _, _, a = self.frame
        return o[None, :] + np.asarray(self.distances)[:, None] * a[None, :]


def _bounding_sphere(srf: R.PosedSurface) -> tuple:
    """(centre (3,), radius): a sphere that contains the surface's part that light can meet (its aperture region)."""
    sh = srf.shape
    if isinstance(sh, R.Sphere):
        return srf.pose.origin, sh.radius
    if isinstance(sh, R.Cylinder):
        return srf.pose.origin, math.hypot(sh.radius, sh.half_length)
    if srf.aperture is None or not math.isfinite(srf.aperture.rmax):
        raise coded(ValueError(T("the entrance surface needs a finite clear aperture (it bounds the light "
                                 "accepted)")), "imaging.entrance")
    (cu, cv), ra = srf.aperture.bounds()
    r = np.linspace(0.0, math.hypot(cu, cv) + ra, 257)
    z = sh.sag(r)
    if sh.c != 0.0:
        ok = 1.0 - (1.0 + sh.K) * sh.c ** 2 * r ** 2 > 0
        z = z[ok]
    zc = 0.5 * (float(np.min(z)) + float(np.max(z)))
    rad = math.hypot(ra, 0.5 * (float(np.max(z)) - float(np.min(z)))) * (1.0 + 1e-9) + 1e-9
    return srf.pose.points_to_global(np.array([[cu, cv, zc]]))[0], rad


def _entrance_sphere(scene: R.Scene, entrance) -> tuple:
    """(centre, radius) of the sphere the rays are aimed at: the bounding sphere of the surface of index
    ``entrance``, or ``entrance`` itself as (centre (x, y, z), radius) (an opening the caller knows, e.g. an iris's)."""
    if isinstance(entrance, (int, np.integer)):
        return _bounding_sphere(scene.surfaces[int(entrance)])
    c, rho = entrance
    c = np.asarray(c, float).reshape(3)
    if not (np.all(np.isfinite(c)) and float(rho) > 0 and math.isfinite(float(rho))):
        raise ValueError("entrance is a surface index or ((x, y, z), radius > 0)")
    return c, float(rho)


def _scene_launch(C, rho, O, ux, uy):
    """Rays from the points O (n, 3) towards a disc normal to C - O through C that contains the cone tangent to the
    sphere (C, rho): P, D and g = cos(theta) dOmega times the cells' number (the picture emits into +z)."""
    a = C[None, :] - O
    Dc = np.sqrt(np.einsum("ij,ij->i", a, a))
    if np.any(Dc <= rho):
        raise coded(ValueError(T("the picture must lie outside the entrance surface's bounding sphere (radius "
                                 "{r:.4g} mm)", r=rho)), "imaging.entrance")
    a /= Dc[:, None]
    rd = Dc * rho / np.sqrt(Dc * Dc - rho * rho)
    e1 = R._orthonormal_to(a)
    e2 = R._cross(a, e1)
    Q = C[None, :] + rd[:, None] * (ux[:, None] * e1 + uy[:, None] * e2)
    d = Q - O
    r = np.sqrt(np.einsum("ij,ij->i", d, d))
    D = d / r[:, None]
    g = math.pi * rd * rd * Dc / (r * r * r) * np.maximum(D[:, 2], 0.0)
    return O, D, g


def _followed(r: R.SceneRays, entrance) -> np.ndarray:
    """The segments of the rays ``image_screens`` follows: those whose launched segment ends on the entrance surface
    (an index; any other first meeting passes beside the entrance), or, for an ``entrance`` sphere, those whose
    launched segment meets a surface (the rest is the picture's direct light, not included)."""
    first = r.gen == 0  # the launched segments, one per ray, in the launch order
    if isinstance(entrance, (int, np.integer)):
        ok = r.surface[first] == int(entrance)
    else:
        ok = r.surface[first] >= 0
    keep = np.zeros(int(r.origin.max()) + 1 if len(r.origin) else 0, bool)
    keep[r.origin[first]] = ok
    return keep[r.origin]


def airy_radius_scene(scene: R.Scene, lam_nm: float, point, entrance: int = 0, rays=(16, 32)) -> float:
    """0.61 lam / (n' sin U') (mm) for an object point: U' the largest angle between the forward path's outgoing rays
    of the point (a stratified grid over the entrance; the light followed as by ``image_screens``) and their
    power-weighted mean direction (the image-space cone)."""
    C, rho = _entrance_sphere(scene, entrance)
    ux, uy = disc_cells(int(rays[0]), int(rays[1]), np.random.default_rng(0), jitter=False)
    O = np.repeat(np.asarray(point, float).reshape(1, 3), ux.shape[1], axis=0)
    P, D, g = _scene_launch(C, rho, O, ux[0], uy[0])
    r = R.trace_scene(scene, lam_nm, P, D, split=False)
    e = r.escaping & (r.medium == 0) & _followed(r, entrance)  # the light that met the entrance first
    if not e.any():
        raise coded(ValueError(T("no ray of the axial point passes the system")), "rays.no_light")
    w = r.power0[e] * g[r.origin[e]]
    m = (r.D[e] * w[:, None]).sum(0)
    m /= np.linalg.norm(m)
    sinU = float(np.max(np.linalg.norm(np.cross(r.D[e], m), axis=1)))
    return 0.61 * lam_nm * 1e-6 / (scene.ambient.n(lam_nm) * sinU)


def image_screens(scene: R.Scene, picture: LambertianPicture, screens: Screens, *, window, pixels, rays=(24, 48),
                  seed: int = 0, entrance: int = 0, split: bool = True, floor: float = 1e-6, max_events: int = 64,
                  shadow="window", window_centre=(0.0, 0.0), check_diffraction: bool = True, arrival: bool = False,
                  chunk: int = 100_000) -> ImagePlanes:
    """The spectral images of ``picture`` on the screens of ``screens`` through a ``rays.Scene`` (mirrors, tilted and
    decentred surfaces; the module docstring's radiance theorem ray by ray, by the non-sequential trace
    ``rays.trace_scene``). Every pixel's rays are aimed (stratified, two independent halves) at a disc that contains
    the cone from the pixel's point to a sphere bounding the surface ``entrance`` (the first the light meets), or to
    the sphere ``entrance`` = ((x, y, z), radius) itself (an opening that bounds every ray that matters, e.g. an
    iris's: the light outside it is the caller's to have stopped); the picture emits into +z. Only the light whose
    first surface (in the trace without the screens) is the entrance is followed; with an ``entrance`` sphere, only
    the light that meets a surface: the rest of the launched light passes beside the entrance and is sampled only in
    the margin of the cone, so it is taken as stopped (an opaque mount around the entrance, as ``image_planes``' lens
    mounts; the picture's direct light on the screens is not included — module docstring); its power per wavelength
    is ``info["flux_missed"]``. ``split``, ``floor``, ``max_events``: as ``trace_scene`` (the light split off by
    Fresnel reflections at refracting surfaces is in ``E`` and apart in ``E_ghost``: the light of the rays with one
    or more partial Fresnel reflections, ``SceneRays.n_partial``; a total reflection makes no ghost).

    **The screens.** Each screen position is its own set-up: its plane (``Screens``) catches every segment of every
    ray that crosses its opaque area — ``shadow``: "window" (the screen is as large as its window), (width, height)
    in mm about the window's centre, or None (an idealisation: a screen that casts no shadow, which catches the light
    only in its window) — and nothing of that ray goes on: the light from the front side (moving along the axis)
    lands on it (binned when inside the window), the light from the back side is its shadow (a screen between the
    picture and a mirror shades the mirror). The segments are those of the trace without the screen; the light a
    screen intercepts is removed with every ray it would have become, so a screen anywhere — before a mirror, beside
    an off-axis object — is exact. Light that does not reach the screen's plane through its area is not affected.

    ``ImagePlanes`` as ``image_planes`` (``z`` the screens' distances; ``flux_out`` the followed light that leaves
    the scene), with ``info``: ``ledger`` (per wavelength, the trace's balance in the picture's power unit, the light
    not followed included), ``flux_shadow`` (n_z, n_lam: the followed light — launched toward the entrance and meeting
    it — that each screen stops from its back), ``flux_missed`` (n_lam: the light not followed), ``screens``,
    ``entrance``. Refused: ``imaging.entrance`` (a picture point inside the entrance's bounding sphere),
    ``imaging.window`` (no followed light reaches any screen, from either side), ``imaging.diffraction_limited``
    (with ``check_diffraction``)."""
    n_r, n_a = map(int, rays)
    if n_r < 1 or n_a < 2 or n_a % 2:
        raise ValueError("rays = (n_r, n_a) with n_a even (two halves of n_r x n_a / 2 cells)")
    wx, wy, px, py, x0, y1, xs, ys = _screen_grid(window, pixels, window_centre)
    if shadow is None:
        sh = None
    elif isinstance(shadow, str):
        if shadow != "window":
            raise ValueError("shadow is 'window', (width, height) or None")
        sh = (wx, wy)
    else:
        sh = tuple(float(v) for v in shadow)
        if not (len(sh) == 2 and sh[0] >= wx and sh[1] >= wy):
            raise ValueError("a screen's shadow (width, height) covers at least its window")
    O_s, ex, ey, ax = screens.frame
    dist = np.asarray(screens.distances)
    lams = picture.lams
    nz, nl = len(dist), len(lams)
    airy_ratio = None
    C, rho = _entrance_sphere(scene, entrance)
    if check_diffraction:
        rA = airy_radius_scene(scene, float(lams.max()), (picture.centre[0], picture.centre[1], picture.z), entrance)
        airy_ratio = rA / min(wx / px, wy / py)
        if airy_ratio > 0.25:
            raise coded(ValueError(T("the Airy radius {r:.3g} mm is {q:.2g} of the screen's pixel (above 0.25): "
                                     "diffraction shows, the image needs the wave PSF", r=rA, q=airy_ratio)),
                        "imaging.diffraction_limited")
    acc = np.zeros((2, nz * nl * py * px))
    accg = np.zeros(nz * nl * py * px)
    arr = np.full(nz * py * px, np.inf) if arrival else None
    f_launch, f_out, f_ghost, f_missed = np.zeros(nl), np.zeros(nl), np.zeros(nl), np.zeros(nl)
    f_shadow = np.zeros((nz, nl))
    ledgers = [dict() for _ in range(nl)]
    L = picture.radiance
    lit = np.argwhere(L.max(axis=0) > 0)
    xc, yc = picture.pixel_centres()
    dxp, dyp = picture.pixel
    dA = dxp * dyp
    n_half = n_r * n_a // 2
    k1, k2 = _grid2(n_half)
    rng = np.random.default_rng(seed)
    per = max(1, chunk // n_half)
    wcx, wcy = float(window_centre[0]), float(window_centre[1])
    npix = py * px
    for c0 in range(0, len(lit), per):
        idx = lit[c0:c0 + per]
        npx = len(idx)
        for h in range(2):
            ux, uy = disc_cells(n_r, n_a // 2, rng, n_sets=npx)
            O = np.empty((npx, n_half, 3))
            cell = np.argsort(rng.random((npx, n_half)), axis=1)
            a_, b_ = cell // k2, cell % k2
            O[..., 0] = xc[idx[:, 1]][:, None] - dxp / 2 + (a_ + rng.random(a_.shape)) / k1 * dxp
            O[..., 1] = yc[idx[:, 0]][:, None] - dyp / 2 + (b_ + rng.random(b_.shape)) / k2 * dyp
            O[..., 2] = picture.z
            P0, D0, g = _scene_launch(C, rho, O.reshape(-1, 3), ux.ravel(), uy.ravel())
            g = g * (dA / n_half)
            for il, lam in enumerate(lams):
                p0 = np.repeat(L[il, idx[:, 0], idx[:, 1]], n_half) * g
                f_launch[il] += 0.5 * p0.sum()
                keep = p0 > 0  # a ray the picture does not emit (backwards, or a dark wavelength) carries nothing
                e1 = R._orthonormal_to(D0[keep])
                Ef = np.stack([e1, R._cross(D0[keep], e1)], axis=1) * np.sqrt(p0[keep])[:, None, None]
                r = R.trace_scene(scene, lam, P0[keep], D0[keep], fields=Ef, split=split, floor=floor,
                                  max_events=max_events)
                led = ledgers[il]
                for k, v in r.ledger.items():  # the trace's powers are the picture's: its ledger is in that unit
                    led[k] = led.get(k, 0.0) + 0.5 * v
                pw_seg = r.power0
                fol = _followed(r, entrance)  # the light that met the entrance first (the rest: module docstring)
                esc = r.escaping & (r.medium == 0) & fol  # the followed light that left the scene
                ghost = r.n_partial > 0
                f_out[il] += 0.5 * pw_seg[esc].sum()
                f_missed[il] += 0.5 * pw_seg[(r.gen == 0) & ~fol].sum()
                f_ghost[il] += 0.5 * pw_seg[esc & ghost].sum()
                kap = np.array([m.kappa(lam) for m in r.media])[r.medium]
                ng = np.array([m.group_index(lam) for m in r.media])[r.medium]
                s0 = (r.P0 - O_s) @ ax
                da = r.D @ ax
                u0, v0 = (r.P0 - O_s) @ ex, (r.P0 - O_s) @ ey
                du, dv = r.D @ ex, r.D @ ey
                gen, par = r.gen, r.parent
                gmax = int(gen.max()) if len(gen) else 0
                has_kid = np.zeros(len(gen), bool)
                has_kid[par[par >= 0]] = True
                for kz, s in enumerate(dist):
                    with np.errstate(divide="ignore", invalid="ignore"):
                        t = (s - s0) / da
                    ci = np.flatnonzero(fol & np.isfinite(t) & (t > R._T_AHEAD) & (t <= r.length))  # the crossings
                    if ci.size == 0:
                        continue
                    tt = t[ci]
                    u, v = u0[ci] + tt * du[ci] - wcx, v0[ci] + tt * dv[ci] - wcy
                    in_win = (np.abs(u) <= wx / 2) & (np.abs(v) <= wy / 2)
                    front = da[ci] > 0
                    cut_c = (in_win & front) if sh is None else ((np.abs(u) <= sh[0] / 2) & (np.abs(v) <= sh[1] / 2))
                    excl_c = np.zeros(ci.size, bool)
                    if (cut_c & has_kid[ci]).any():  # the light a screen intercepts never becomes its children
                        cut = np.zeros(len(gen), bool)
                        cut[ci] = cut_c
                        excl = np.zeros(len(gen), bool)
                        for gg in range(1, gmax + 1):
                            sel = gen == gg
                            pp = par[sel]
                            excl[sel] = excl[pp] | cut[pp]
                        excl_c = excl[ci]
                    land = in_win & front & ~excl_c
                    back = cut_c & ~front & ~excl_c
                    kc = kap[ci]
                    att = np.where(kc > 0, np.exp(-4.0 * math.pi * kc * (tt * 1e6) / lam), 1.0)
                    pw = pw_seg[ci] * att
                    f_shadow[kz, il] += 0.5 * pw[back].sum()
                    if not land.any():
                        continue
                    ix = np.floor((u[land] + wx / 2) * (px / wx)).astype(np.int64).clip(0, px - 1)
                    iy = np.floor((wy / 2 - v[land]) * (py / wy)).astype(np.int64).clip(0, py - 1)
                    flat = iy * px + ix
                    off = (kz * nl + il) * npix
                    acc[h, off:off + npix] += np.bincount(flat, pw[land], minlength=npix)
                    gl = ghost[ci][land]
                    if gl.any():
                        accg[off:off + npix] += 0.5 * np.bincount(flat[gl], pw[land][gl], minlength=npix)
                    if arr is not None:
                        gp = r.gpl0[ci][land] + ng[ci][land] * tt[land]
                        np.minimum.at(arr[kz * npix:(kz + 1) * npix], flat, gp)
    area = (wx / px) * (wy / py)
    A = acc.reshape(2, nz, nl, py, px) / area
    E = 0.5 * (A[0] + A[1])
    half = 0.5 * (A[0] - A[1])
    flux_window = E.sum(axis=(2, 3)) * area
    if f_out.sum() > 0 and not np.any(flux_window > 0) and not np.any(f_shadow > 0):  # a total shadow is an image
        raise coded(ValueError(T("no light reaches the screen's window on any plane (window {w:.4g} mm)",
                                 w=max(wx, wy))), "imaging.window")
    if arr is not None:
        arr = arr.reshape(nz, py, px)
        arr[~np.isfinite(arr)] = np.nan
    fates = {k: float(np.sum([l.get(k, 0.0) for l in ledgers], axis=0).sum()) for k in ledgers[0]} if ledgers[0] else {}
    return ImagePlanes(E=E, half_diff=half, z=dist.copy(), lams=lams.copy(), x=xs, y=ys, pixel=(wx / px, wy / py),
                       flux_launched=f_launch, flux_out=f_out, flux_ghost=f_ghost, flux_window=flux_window,
                       fates=fates, rays=n_r * n_a, E_ghost=accg.reshape(nz, nl, py, px) / area,
                       airy_ratio=airy_ratio, arrival=arr, method="scene",
                       info={"ledger": ledgers, "flux_shadow": f_shadow, "flux_missed": f_missed, "screens": screens,
                             "entrance": entrance,
                             "shadow": sh})

