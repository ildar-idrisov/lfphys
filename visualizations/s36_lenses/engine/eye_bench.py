# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The eye on the lens bench of S36 (design ``lfphys/sources/explore_EX3_lenses_2026-11-29_design.md`` §2.4 «The
eye», §2.5 part 4, §3.7; EX3 step W-S36b): the apparatus and the orchestration over the engine's model eyes
(``lfphys.theories.models.eye``), the exact rays (``core.optics.rays``) and the wave PSF (``core.optics.pupil_psf``).

**The scenes** (``SCENES``): the eye on the axis to the right, looking left, its corneal vertex at ``z_eye`` (mm on the
bench, from the lens's middle): the picture directly at 250 mm; through the biconvex N-BK7 lens as a magnifier, the
picture 80 or 90 mm before the lens's middle and the eye 20 mm behind it; the real image in the air, the picture at
300 mm and the eye 400 mm behind the lens; the screen at the image (a translucent screen, a Lambertian diffuser
whose radiance is its irradiance over π, seen from behind at 250 mm: the screen's image is the strip's, computed by
``bench.trace_strip``); and for Lab work's part 4 the picture 5 m before the eye, through a spectacle lens of the
power chosen 12 mm before the cornea (``eye.spectacle_lens``, plano-concave N-BK7, 2 mm).

**The retinal image** of the picture: for every wavelength the irradiance on the retina (transverse coordinates, the
model's spherical retina) is the sum over the picture's pixels of their radiance times their area times the point-
spread function of the axial object point, centred where the pixel's chief ray (through the iris's centre) meets the
retina: an isoplanatic image over the picture's few degrees (stated in the header's approximations). The PSF is the
wave PSF of the exact rays' pupil field on the
retina (``pupil_psf.pupil_field`` with the reference point at the retina's vertex, ``psf``): diffraction, defocus and
every aberration of the eye and the front optics; where the defocus is too large for the pupil's grid (``psf.sampling``)
it is the exact rays' spot instead, geometric optics being then exact to far better than the image's pixel (said by
the point's check). The PSF integrates to the power a unit area of unit radiance sends into the eye, so the image is
absolute (lux on the retina, as the screens'). The chief rays' map is computed for the picture's points and
read at its pixels by interpolation (the system is centred: the map is radial, 33 heights, each
chief ray found by a scan and the secant method).

**What the eye takes in**: the same image mapped to the visual field (``eye.visual_field``: degrees, upright), at the
image's resolution, which is coarser than the cone mosaic's (stated with the mosaic's Nyquist frequency). Optics of the
eye only: no neural processing.
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.codes import code_of
from lfphys.core.optics import imaging as I
from lfphys.core.optics import pupil_psf as PSF
from lfphys.core.optics import rays as R
from lfphys.i18n import T
from lfphys.theories.models import eye as E

from . import bench as B

SCENES = {  # scene id: picture's z, the eye's corneal vertex z, the lens (the bench's biconvex) or None
    "direct": {"label": T("the picture directly, 250 mm away"), "z_pic": -250.0, "z_eye": 0.0, "lens": False},
    "mag80": {"label": T("through the lens as a magnifier, the picture at 80 mm"), "z_pic": -80.0, "z_eye": 20.0,
              "lens": True},
    "mag90": {"label": T("through the lens as a magnifier, the picture at 90 mm"), "z_pic": -90.0, "z_eye": 20.0,
              "lens": True},
    "aerial": {"label": T("the real image in the air, the eye 400 mm behind the lens"), "z_pic": -300.0,
               "z_eye": 400.0, "lens": True},
    "screen": {"label": T("the screen at the image, seen from behind at 250 mm"), "z_pic": -300.0, "z_eye": None,
               "lens": True},
    "far": {"label": T("the picture 5 m away"), "z_pic": -5000.0, "z_eye": 0.0, "lens": False},
}
ACCOMMODATIONS = ("auto", "0", "2", "4", "8")
SPECTACLE_VERTEX = 12.0  # mm before the cornea
SCREEN_VIEW = 250.0  # mm: the eye behind the translucent screen
MAP_NODES = 33
N_RETINA = 96  # the retinal image's pixels across
SUB = 3  # each picture pixel splatted as SUB × SUB points
PSF_GRID = 64
PSF_CHECK_GRID = 384  # the pupil grid of the check of a point's light (the wave PSF's power against the quadrature)
LAM_REF = 555.0  # the wavelength of the auto accommodation and the readouts' geometry (the eye's peak sensitivity)


def eye_lams(light: str) -> np.ndarray:
    return B.lams_of(light)


def make_eye(params: dict, A: float, z_eye: float):
    return E.make_eye(params.get("eye_model", "arizona"), float(A), float(params.get("pupil_mm", 4.0)), z0=z_eye,
                      extra_length=float(params.get("eye_extra", 0.0)))


def scene_of(params: dict) -> dict:
    """The scene's geometry: the front elements (the lens, a spectacle lens), the picture's plane, the eye's z."""
    sc = SCENES[params.get("eye_scene", "direct")]
    front = []
    if sc["lens"]:
        L = B.lenses_of(dict(params, n_lenses=1))[0]
        L["medium"] = B.medium_of(L["glass"], L["nd"], L["vd"])
        front.append(R.Lens(L["z_front"], L["R1"], L["R2"], L["t"], L["semi"], L["medium"], name="lens"))
    z_eye = sc["z_eye"]
    P = float(params.get("spectacles_D", 0.0))
    if P != 0.0:
        front.append(E.spectacle_lens(P, z_eye - SPECTACLE_VERTEX))
    return {"id": params.get("eye_scene", "direct"), "front": front, "z_pic": sc["z_pic"], "z_eye": z_eye,
            "lens": sc["lens"], "spectacles": P}


def chief_rho(system, lam, z_pic, k_iris, r_max, n_r=MAP_NODES, n_h=601):
    """The chief rays of the picture's points at the heights r (0 … r_max, ``n_r`` of them) in the meridional plane:
    the height on the first surface's vertex plane from which a ray of the point passes the iris's centre (a scan of
    ``n_h`` heights over the first surface's aperture, refined by the secant method to 1e-9 mm at the iris), traced to
    the retina. Returns (r, rho): rho the signed retinal height (negative: inverted), NaN where no ray of the point
    passes the iris's centre (the point is not seen). The system is centred: a point at (x, y) lands at
    rho(r) (x, y) / r."""
    S = system.surfaces[0]
    semi = float(S.semi) if math.isfinite(S.semi) else 30.0
    rs = np.linspace(0.0, r_max, n_r)
    hs = np.linspace(-semi, semi, n_h)

    def shoot(r, h):  # rays from (0, r, z_pic) towards (0, h, z of the first vertex): y at the iris, y at the retina
        P = np.column_stack([np.zeros(len(r)), r, np.full(len(r), z_pic)])
        D = np.column_stack([np.zeros(len(r)), h - r, np.full(len(r), S.z - z_pic)])
        D /= np.linalg.norm(D, axis=1)[:, None]
        t = R.trace(system, lam, P, D, record=True, polarization="sp")
        yi = np.where(t.alive, t.history[:, k_iris + 1, 1], np.nan)
        return yi, np.where(t.alive, t.P[:, 1], np.nan)

    RR, HH = np.meshgrid(rs, hs, indexing="ij")
    yi, _ = shoot(RR.ravel(), HH.ravel())
    yi = yi.reshape(RR.shape)
    rho = np.full(n_r, np.nan)
    for k in range(n_r):
        f = yi[k]
        good = np.isfinite(f[:-1]) & np.isfinite(f[1:]) & (np.sign(f[:-1]) != np.sign(f[1:]))
        if not good.any():
            continue
        j = int(np.argmax(good))
        a, b, fa, fb = hs[j], hs[j + 1], f[j], f[j + 1]
        for _ in range(40):  # the secant method within the bracket
            c = b - fb * (b - a) / (fb - fa) if fb != fa else 0.5 * (a + b)
            fc, _ = shoot(np.array([rs[k]]), np.array([c]))
            fc = float(fc[0])
            if not math.isfinite(fc):
                break
            if abs(fc) < 1e-9:
                a = b = c
                break
            if np.sign(fc) == np.sign(fa):
                a, fa = c, fc
            else:
                b, fb = c, fc
        _, yr = shoot(np.array([rs[k]]), np.array([0.5 * (a + b) if a != b else a]))
        rho[k] = float(yr[0])
    return rs, rho


def map_points(rs, rho, x, y):
    """Retinal points of the picture's points (x, y) from the radial chief-ray map (rs, rho)."""
    r = np.hypot(x, y)
    rr = np.interp(r, rs, rho, left=np.nan, right=np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        s = np.where(r > 0, rr / np.where(r > 0, r, 1.0), (rho[1] / rs[1]) if np.isfinite(rho[1]) else np.nan)
    return s * x, s * y


def _psf_kernel(system, lam, obj, q, pix, n_out):
    """The PSF of the object point ``obj`` on the retina's plane at ``q`` (its vertex), as power per kernel pixel of
    side ``pix`` (n_out², centred): the wave PSF, or the exact rays' spot where the pupil's grid cannot sample the
    defocus. Returns (kernel, how, power)."""
    try:
        pu = PSF.pupil_field(system, lam, obj, image_point=q, n_grid=PSF_GRID, polarization="sp")
        ps = PSF.psf(pu, 0.0)
        I_ = ps.I[0] * ps.dx ** 2  # power per PSF sample
        x = ps.x if ps.x.ndim == 1 else ps.x[0]
        X, Y = np.meshgrid(x, x)
        # the shape from the 64² pupil grid; the power from the cone's quadrature (the grid samples the pupil's edge,
        # seen through a front lens, to a few per cent: the check ``point_light`` compares the two on a finer grid)
        how, power = "wave", float(I.etendue_irradiance(system, lam, obj[2], 1.0)["flux_per_area"])
        xs, ys, w = X.ravel(), Y.ravel(), I_.ravel()
    except ValueError as e:
        if code_of(e) != "psf.sampling":
            raise
        sp = I.spot(system, lam, obj, (), rays=(48, 96), seed=1, polarization="sp")
        # the spot gives the shape; the power is the cone's quadrature with every ray's weight (the rays launched over
        # a front lens's whole aperture reach the eye's small pupil too seldom to count its light to a per cent)
        how, power = "rays", float(I.etendue_irradiance(system, lam, obj[2], 1.0)["flux_per_area"])
        xs, ys, w = sp.P[:, 0] - q[0], sp.P[:, 1] - q[1], sp.power
    h = n_out // 2
    ix = np.floor(xs / pix + 0.5).astype(int) + h
    iy = np.floor(ys / pix + 0.5).astype(int) + h
    ok = (ix >= 0) & (ix < n_out) & (iy >= 0) & (iy < n_out)
    K = np.zeros((n_out, n_out))
    np.add.at(K, (iy[ok], ix[ok]), w[ok])
    if K.sum() > 0:
        K *= power / K.sum()  # the light outside the kernel's window (a blur wider than the image) is spread back
    return K, how, power


def _convolve(img, K):
    """img ⊛ K (both 2-D, K centred), zero-padded linear convolution by FFT, cut to img's shape."""
    ny, nx = img.shape
    ky, kx = K.shape
    sy, sx = ny + ky, nx + kx
    F = np.fft.rfft2(img, s=(sy, sx)) * np.fft.rfft2(K, s=(sy, sx))
    full = np.fft.irfft2(F, s=(sy, sx))
    return full[ky // 2: ky // 2 + ny, kx // 2: kx // 2 + nx]


def accommodation(params: dict, scene: dict, picture_z: float, lam: float = LAM_REF) -> dict:
    """The accommodation used: the control's value, or «auto» — the A in 0–10 D whose exact rays from the picture's
    centre give the smallest RMS blur on the retina (``eye.accommodate``)."""
    acc = str(params.get("accommodation", "auto"))
    z_eye = scene["z_eye"]
    if acc != "auto":
        return {"A": float(acc), "auto": False, "at_bound": False}
    fac = lambda A: make_eye(params, A, z_eye)  # noqa: E731
    r = E.accommodate(fac, [(0.0, 0.0, picture_z)], front=scene["front"], lam=lam)
    return {"A": r["A"], "auto": True, "at_bound": r["at_bound"]}


def retinal_image(eye, front, radiance, lams, size, z_pic, *, seed=0) -> dict:
    """The retinal spectral image of a picture (``radiance`` (n_lam, ny, nx) over ``size`` mm at ``z_pic``) through
    ``front`` and the eye (module docstring). Returns E (n_lam, n, n; W m⁻² nm⁻¹ on the retina, transverse), x, y
    (ascending, mm), pix, the methods per wavelength, the marks' retinal points, the PSF's power per wavelength."""
    system = eye.with_front(front)
    k_iris = len(system.surfaces) - len(eye.surfaces) + E.ModelEye.IRIS
    nl, ny, nx = radiance.shape
    u = (np.arange(nx) + 0.5) / nx * size - size / 2
    v = size / 2 - (np.arange(ny) + 0.5) / ny * size  # row 0 at the top
    q = np.array([0.0, 0.0, eye.z_retina])
    r_max = size / math.sqrt(2.0) * 1.001
    maps = [chief_rho(system, float(lam), z_pic, k_iris, r_max) for lam in lams]
    il0 = int(np.argmin(np.abs(np.asarray(lams) - LAM_REF)))
    mx, my = map_points(*maps[il0], np.array([-size / 2, size / 2]), np.array([size / 2, -size / 2]))
    seen = np.abs(maps[il0][1])
    ext = float(np.nanmax(seen)) / math.sqrt(2.0) * 1.15 if np.isfinite(seen).any() else 1.0
    ext = max(ext, float(np.nanmax(np.abs(np.r_[mx, my]))) * 1.05) if np.isfinite(np.r_[mx, my]).any() else ext
    pix = 2.0 * ext / N_RETINA
    xs = -ext + (np.arange(N_RETINA) + 0.5) * pix
    Eout = np.zeros((nl, N_RETINA, N_RETINA))
    methods, powers = [], []
    dA = (size / nx) * (size / ny)
    # every picture pixel as SUB × SUB points of its area, each splatted bilinearly into the retina's grid: the
    # pixels' images tile the retina without the gaps and doubles of one point per pixel (aliasing)
    off_ = ((np.arange(SUB) + 0.5) / SUB - 0.5)
    ox, oy = np.meshgrid(off_ * size / nx, off_ * size / ny)
    UX = (u[None, :, None] + ox.ravel()[None, None, :]) * np.ones((ny, 1, 1))
    VY = (v[:, None, None] + oy.ravel()[None, None, :]) * np.ones((1, nx, 1))
    for il, lam in enumerate(lams):
        rx, ry = map_points(*maps[il], UX, VY)
        L = np.repeat(radiance[il][:, :, None], SUB * SUB, axis=2) * (dA / (SUB * SUB))
        ok = np.isfinite(rx) & np.isfinite(ry) & (L > 0)
        fx = (rx[ok] + ext) / pix - 0.5
        fy = (ry[ok] + ext) / pix - 0.5
        w = L[ok]
        ix, iy = np.floor(fx).astype(int), np.floor(fy).astype(int)
        tx, ty = fx - ix, fy - iy
        G = np.zeros((N_RETINA, N_RETINA))
        for dx_, dy_, ww in ((0, 0, (1 - tx) * (1 - ty)), (1, 0, tx * (1 - ty)), (0, 1, (1 - tx) * ty), (1, 1, tx * ty)):
            jx, jy = ix + dx_, iy + dy_
            inside = (jx >= 0) & (jx < N_RETINA) & (jy >= 0) & (jy < N_RETINA)
            np.add.at(G, (jy[inside], jx[inside]), (w * ww)[inside])  # radiance × area: per unit PSF power
        K, how, power = _psf_kernel(system, float(lam), (0.0, 0.0, z_pic), q, pix, 2 * (N_RETINA // 2) + 1)
        Eout[il] = _convolve(G, K) / (pix * pix)
        methods.append(how)
        powers.append(power)
    fm = np.array(B.F_MARKS)  # the F's marks, from the map nearest 555 nm
    marks = np.column_stack(map_points(*maps[il0], fm[:, 0], fm[:, 1])) if size >= 30 else None
    # the second method of a point's light, at the wave PSF's wavelength nearest 555 nm: the quadrature of the axial
    # point's cone with every ray's weight (``imaging.etendue_irradiance``)
    waves = [i for i, m in enumerate(methods) if m == "wave"]
    ic = min(waves, key=lambda i: abs(float(lams[i]) - LAM_REF)) if waves else None
    quad = float(powers[ic]) if ic is not None else None
    return {"E": Eout, "x": xs, "y": xs, "pix": pix, "ext": ext, "methods": methods, "powers": powers,
            "marks": marks, "system": system, "k_iris": k_iris, "quad": quad,
            "z_pic": z_pic,
            "lam_check": float(lams[ic]) if ic is not None else None}


def wave_power(system, lam, z_pic):
    """The power of the axial point's wave image (the pupil's field on the fine grid ``PSF_CHECK_GRID``), per unit
    area and radiance: the check of a point's light compares it with the cone's quadrature."""
    return float(PSF.pupil_field(system, lam, (0.0, 0.0, z_pic), n_grid=PSF_CHECK_GRID, polarization="sp").power)


def spot_power(system, lam, z_pic):
    """The power of the axial point's image from the exact rays' spot (a jittered grid over the first surface's
    aperture, every ray with its Fresnel and bulk weight), per unit area and radiance, and the cone's quadrature:
    the check of a point's light where no wavelength has a wave image."""
    sp = I.spot(system, lam, (0.0, 0.0, z_pic), (), rays=(96, 192), seed=3, polarization="sp")
    return float(sp.flux), float(I.etendue_irradiance(system, lam, z_pic, 1.0)["flux_per_area"])


def white_blur(eye, front, z_pic, lams, light, n_grid=15) -> float:
    """The RMS radius (mm) on the retina of the white (or green) light of the picture's centre: the exact rays'
    spots at every wavelength (``eye.retinal_spots``) weighted by the light's luminous power, about their common
    centroid."""
    w = B.white_light(lams, light) * B.luminous_weights(lams)
    S0, S1, S2 = 0.0, np.zeros(2), 0.0
    for il, lam in enumerate(lams):
        sp = E.retinal_spots(eye, float(lam), [(0.0, 0.0, z_pic)], front=front, n_grid=n_grid)[0]
        if not sp["n"]:
            continue
        ww = sp["w"] * w[il]
        S0 += float(ww.sum())
        S1 += np.array([np.dot(ww, sp["x"]), np.dot(ww, sp["y"])])
        S2 += float(np.dot(ww, sp["x"] ** 2 + sp["y"] ** 2))
    if S0 <= 0:
        return math.inf
    c = S1 / S0
    return math.sqrt(max(S2 / S0 - float(c @ c), 0.0))


def eye_outline(eye) -> list:
    """The eye's surfaces in section (z, y), each a polyline up to its clear semi-diameter (``rays.sag``)."""
    out = []
    for s in eye.surfaces:
        semi = min(float(s.semi), 12.0)
        y = np.linspace(-semi, semi, 41)
        out.append([[float(s.z + s.sag(abs(v))), float(v)] for v in y])
    return out
