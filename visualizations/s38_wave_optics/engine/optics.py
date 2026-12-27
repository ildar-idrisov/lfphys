# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S38's computations on the engine (AB4 design §3.4, step W38). Orchestration only: every law is the engine's.

* **Slits** (``slit_pattern``): a laser's Gaussian beam (``kit.LASERS``, its complex beam parameter at the diaphragm)
  through LD's slits, Kirchhoff's boundary values (the beam inside the slits, nothing on the film), propagated to the
  screen by the engine's exact angular spectrum in 2-D (``core.optics.angular_spectrum.propagate_field``, fp64, a
  window four times the screen's half-width on each side, 0.5 µm samples whose cells at a slit's edge take their open
  fraction). The beam's factor along the slits is the free beam's own (the slits are longer than the beam): the screen's
  image is the product of the two profiles; the coupling of the two directions in the propagation (k_z is not a sum)
  changes the phase by less than (q_y² L / 2k)·θ_x²/2, computed per point (below 3·10⁻⁴ rad on the benches: at most
  2.1·10⁻⁴ rad over the Explore grid, review R-S38 F9). Kirchhoff's boundary values are the model's own error, not
  estimated by a second model: of the order λ/b ≈ 3·10⁻³ of the field, near the slits' edges. The second method: the
  exact Rayleigh–Sommerfeld integral of the same boundary values with the engine's kernel
  (``core.optics.scalar.rs_kernel``) by composite Gauss–Legendre quadrature over each slit, at 81 points of the screen.
* **Gratings** (``grating_orders``): the rigorous coupled-wave analysis (``core.optics.gratings.solve``; the reliefs
  with its default window, which the solver widens on its own estimate of the error; the aluminium lines with a stated
  one, at least −80…80: against a ±400 window their efficiencies change by at most 8.7·10⁻⁴ at the lasers' lines and
  1.7·10⁻³ over the lamp's 400–700 nm, in p light, where 20 orders beyond the propagating ones leave up to 9.9·10⁻³)
  of the plate's grooved face from the air, s and p; each order that leaves the plate's parallel back
  face into the air is multiplied by that face's Fresnel transmission (``core.optics.interfaces.fresnel``) for its own
  angle and polarisation; an order with |mλ/d| ≥ 1 propagates in the glass but is totally reflected at the back face
  (trapped: not on the screen); the light the back face reflects (about 4 %) is not followed further. The scalar
  thin-element values (``theories.approx.thin_gratings``) are shown beside the rigorous ones.
* **Soap film** (``film_reflectance``): Airy's formula of a lossless film (``core.optics.thin_films.airy``) of water
  (``core.data.water_index``, IAPWS R9-97 at 20 °C) in air, s and p averaged (unpolarised light); the second method the
  layers' matrices (``core.optics.interfaces.stack``). The colour of the reflected light by CIE 1931
  (``tools.colour``) under a black body at 6504 K or 2856 K (``core.optics.radiation.planck_lambda``).
* **Polarisers** (``polar_reading``): density matrices through Jones matrices (``core.optics.polarization``), the
  sheet's principal transmittances k₁(λ), k₂(λ) (``core.data_optics.polariser_principal``), the glass plate's Fresnel
  reflectances at its one angle (``plate_angle``: Brewster's angle for 550 nm, or 50°, for every wavelength); a laser
  at its line, the lamp weighted by its spectrum and the eye's sensitivity ȳ(λ) over the sheet's
  400–760 nm (a light meter that reads like the eye).
"""

from __future__ import annotations

import math

import numpy as np
from scipy.signal import find_peaks

from lfphys.core import data as D
from lfphys.core import data_optics as DO
from lfphys.core.optics import angular_spectrum as AS
from lfphys.core.optics import gratings as G
from lfphys.core.optics import interfaces as IF
from lfphys.core.optics import materials as Mt
from lfphys.core.optics import polarization as PZ
from lfphys.core.optics import radiation, scalar, thin_films
from lfphys.theories.approx import thin_gratings as TG
from lfphys.tools import colour

from . import kit

DX = 0.5e-6            # the angular spectrum's samples (m)
WINDOW = 4.0           # its half-width in screen half-widths
N_SHOW = 1601          # the screen's profile sent for drawing
N_RS = 81              # the second method's screen points
GL = np.polynomial.legendre.leggauss(48)


# ======================================================================================================================
# the lasers
# ======================================================================================================================
def beam(laser: str, lam: float | None = None) -> dict:
    """The laser's Gaussian beam: wavelength (m), waist w₀ (m), Rayleigh range z_R, its complex parameter q at the
    diaphragm (q = z − i z_R, so that the field's factor along one transverse axis is √(q₀/q)·exp(ikx²/2q))."""
    L = kit.LASERS[laser]
    lam = L["lam"] if lam is None else float(lam)
    w0 = 0.5 * L["beam"]
    zR = math.pi * w0 * w0 / lam
    return {"lam": lam, "k": 2 * math.pi / lam, "w0": w0, "zR": zR, "q0": -1j * zR, "div_tem00": 2 * lam / (math.pi * w0),
            "div_printed": L["div"]}


def beam_factor(B: dict, x, z: float):
    """The beam's field factor along one transverse axis at distance z from its waist (no e^{ikz})."""
    q = z + B["q0"]
    return np.sqrt(B["q0"] / q) * np.exp(1j * B["k"] * np.asarray(x) ** 2 / (2 * q))


def beam_width(B: dict, z: float) -> float:
    """The 1/e² half-width w(z) of the beam."""
    return B["w0"] * math.sqrt(1 + (z / B["zR"]) ** 2)


def line_rgb(lam_nm: float) -> list:
    """The colour of a monochromatic line on screen (CIE 1931, sRGB, at full brightness): for drawing a laser's light."""
    X = colour.cmfs(np.array([lam_nm]))[0]
    X = X / max(X[1], 1e-9) * 0.9
    return [int(v) for v in colour.to_display(X, exposure=8.0)]


# ======================================================================================================================
# slits
# ======================================================================================================================
def slit_edges(diaphragm: str) -> list:
    """[(a, b)] of the diaphragm's slits (m), centred on the beam."""
    d = kit.DIAPHRAGMS[diaphragm]
    c = (np.arange(d["N"]) - (d["N"] - 1) / 2) * d["g"]
    return [(float(ci - kit.SLIT_B / 2), float(ci + kit.SLIT_B / 2)) for ci in c]


def _open_fraction(x, edges, dx):
    m = np.zeros_like(x)
    for a, b in edges:
        m += np.clip((np.minimum(x + dx / 2, b) - np.maximum(x - dx / 2, a)) / dx, 0.0, 1.0)
    return m


def rs_field(B: dict, edges, L: float, xs, nodes=None):
    """The second method: the exact Rayleigh–Sommerfeld integral (the engine's kernel) of the beam's field in the slits,
    composite Gauss–Legendre with at most 25 rad of phase per panel."""
    t, w = GL if nodes is None else np.polynomial.legendre.leggauss(nodes)
    xs = np.asarray(xs, float)
    acc = np.zeros(xs.shape, complex)
    k = B["k"]
    for a, b in edges:
        xm = float(np.max(np.abs(xs))) + abs(a) + abs(b)
        ph = k * (b - a) * xm / math.hypot(xm, L) + k * (b - a) * max(abs(a), abs(b)) / kit.Z_DIAPHRAGM + 10.0
        P = int(math.ceil(ph / 25.0)) + 1
        e = np.linspace(a, b, P + 1)
        h, mid = 0.5 * np.diff(e), 0.5 * (e[1:] + e[:-1])
        xp = (mid[:, None] + h[:, None] * t[None, :]).ravel()
        wp = (h[:, None] * w[None, :]).ravel()
        R = np.hypot(xs[:, None] - xp[None, :], L)
        acc += scalar.rs_kernel(k, L, R) @ (beam_factor(B, xp, kit.Z_DIAPHRAGM) * wp)
    return acc


def seen_maxima(maxima, s: float) -> list:
    """The maxima an eye counts at the threshold s (a fraction of the brightest point): a maximum whose height and whose
    prominence both reach s (``kit.SEEN``'s rule: on each side the darkest gap between it and the next brighter point,
    or the screen's edge, lies at least s below it; two humps with a shallower dip between them are one band, counted
    at the higher hump). ``maxima``: [(x, height, prominence)], heights and prominences relative to the brightest point."""
    return [p for p in maxima if p[1] >= s and p[2] >= s]


def count_band(maxima, w_ref: float) -> dict:
    """The fringes seen on the right of the centre at each threshold of ``kit.SEEN_BAND``: their number, the last one's
    place (m) and the fringe spacing w = x_last / n over w_ref = λL/g (the error of the «last fringe» way)."""
    out = {}
    for s in kit.SEEN_BAND:
        right = sorted(p[0] for p in seen_maxima(maxima, s) if p[0] > 1e-6)
        n = len(right)
        out[s] = {"n": n, "x_last": right[-1] if n else None, "ratio": (right[-1] / n / w_ref) if n else None}
    return out


def screen_half(lam: float, L: float) -> float:
    """The screen's half-width shown (m): three zeros of one slit's pattern, λL/b each, rounded up to a millimetre."""
    return math.ceil(3e3 * lam * L / kit.SLIT_B) / 1e3


def slit_pattern(laser: str, diaphragm: str, L: float) -> dict:
    """The pattern on a screen at L (m) behind the diaphragm: the profile across the slits (relative to the open beam's
    centre on the screen), the profile along them, the maxima, the light through the diaphragm and the checks' values."""
    B = beam(laser)
    k, lam = B["k"], B["lam"]
    edges = slit_edges(diaphragm)
    half = screen_half(lam, L)
    n = int(round(2 * WINDOW * half / DX))
    n += n % 2
    x = (np.arange(n) - n // 2) * DX
    b0 = beam_factor(B, x, kit.Z_DIAPHRAGM)
    U0 = b0 * _open_fraction(x, edges, DX)
    U = AS.propagate_field(U0, DX, k, L, pad=2, check=True, band_limit=True)
    Uf = AS.propagate_field(b0, DX, k, L, pad=2, check=True, band_limit=True)
    I0 = float(abs(Uf[n // 2]) ** 2)
    I = np.abs(U) ** 2 / I0
    If = np.abs(Uf) ** 2 / I0
    on = np.abs(x) <= half + 1e-12
    xs, Is = x[on], I[on]
    step = max(1, (xs.size - 1) // (N_SHOW - 1))
    sel = np.arange(0, xs.size, step)
    # the free beam across (the profile along the slits): its own 1/e² half-width at the screen, ±3 w
    wz = beam_width(B, kit.Z_DIAPHRAGM + L)
    yon = np.abs(x) <= 3 * wz
    ystep = max(1, int(yon.sum() // 120))
    # the maxima: every local maximum of the computed intensity on the screen, with its height and its prominence
    # (SciPy's: the rise above the darkest gap to the next brighter point, on the side where that gap is less dark; a
    # maximum of prominence below 10⁻⁴ of the brightest, a flat top's round-off ripple, is not a maximum); a maximum is
    # seen when its height and its prominence reach kit.SEEN (``seen_maxima``)
    peak = float(Is.max())
    j, pr = find_peaks(Is, prominence=1e-4 * peak)
    mx = [(float(xs[i]), float(Is[i] / peak), float(q / peak)) for i, q in zip(j, pr["prominences"])]
    seen = seen_maxima(mx, kit.SEEN)
    # counted from the central maximum (on the axis: the beam and the slits are centred) to the right
    right = sorted([p for p in seen if p[0] > 1e-6], key=lambda p: p[0])
    g = kit.DIAPHRAGMS[diaphragm]["g"]
    w_ref = lam * L / g
    near = [p for p in mx if 0.5 * w_ref <= p[0] <= 1.5 * w_ref]
    x1 = max(near, key=lambda p: p[1])[0] if near else None
    # the light through the diaphragm: the beam's power in the slits over its whole power (the factor across them);
    # a cell at a slit's edge passes its open fraction of the power (the field there is the open fraction times the
    # beam's, the cell's area-mean)
    frac = float(np.sum(np.abs(b0) ** 2 * _open_fraction(x, edges, DX)) / np.sum(np.abs(b0) ** 2))
    # the second method at N_RS points of the screen (on the angular spectrum's own grid)
    ip = np.linspace(0, xs.size - 1, N_RS).round().astype(int)
    Ur = rs_field(B, edges, L, xs[ip])
    Ufr = rs_field(B, [(-40 * B["w0"] - 1e-3, 40 * B["w0"] + 1e-3)], L, np.array([0.0]))
    Ir = np.abs(Ur) ** 2 / float(abs(Ufr[0]) ** 2)
    dev = float(np.max(np.abs(Is[ip] - Ir)) / peak)
    # the closed form of the free beam's centre against its angular spectrum (|q₀/q| along one axis)
    zt = kit.Z_DIAPHRAGM + L
    free_closed = abs(B["q0"] / (zt + B["q0"]))
    free_as = float(abs(Uf[n // 2]) ** 2)
    # the coupling bound of the two directions: (q_y² L / 2k)·θ_x²/2 with q_y = 2/w at the diaphragm, θ_x at the edge
    wd = beam_width(B, kit.Z_DIAPHRAGM)
    coupling = (2.0 / wd) ** 2 * L / (2 * k) * (half / L) ** 2 / 2
    return {"lam": lam, "L": L, "half": half, "x": xs[sel], "I": Is[sel], "y": x[yon][::ystep], "Iy": If[yon][::ystep],
            "w_screen": wz, "w_diaphragm": wd, "maxima": mx, "seen": seen, "right": right, "x1": x1, "w_ref": w_ref,
            "band": count_band(mx, w_ref),
            "peak": peak, "frac": frac, "dev_rs": dev, "free_closed": free_closed, "free_as": free_as,
            "coupling": coupling, "edges": edges, "B": B}


# ======================================================================================================================
# gratings
# ======================================================================================================================
def grating_layers(grating: str, profile: str, lam_nm: float):
    """The model profile's layers at lam_nm (E-GR's profiles; the reliefs' depths fixed at 632.8 nm)."""
    ng = Mt.index(kit.PLATE_GLASS, lam_nm)
    if profile == "lines":
        return G.lamellar(kit.AL_THICK_UM, 0.5, Mt.index("al_rakic", lam_nm), 1.0, shift=0.25), ng
    n0 = Mt.index(kit.PLATE_GLASS, kit.LAMBDA_DESIGN_NM).real
    if profile == "sine":
        h = kit.SINE_PHI * kit.LAMBDA_DESIGN_NM / 1000 / (math.pi * (n0 - 1))
        return G.sinusoidal(h, ng, 1.0, 32), ng
    if profile == "steps":
        h = kit.LAMBDA_DESIGN_NM / 1000 / (2 * (n0 - 1))
        return G.lamellar(h, 0.5, ng, 1.0, shift=0.25), ng
    raise ValueError(profile)


def relief_depth_nm(profile: str) -> float | None:
    n0 = Mt.index(kit.PLATE_GLASS, kit.LAMBDA_DESIGN_NM).real
    if profile == "sine":
        return kit.SINE_PHI * kit.LAMBDA_DESIGN_NM / (math.pi * (n0 - 1))
    if profile == "steps":
        return kit.LAMBDA_DESIGN_NM / (2 * (n0 - 1))
    return None


def scalar_values(profile: str, lam_nm: float, m):
    """The scalar thin-element efficiencies (no Fresnel loss, no polarisation)."""
    m = np.asarray(m)
    if profile == "lines":
        return TG.binary_amplitude(m, 0.5)
    ng = Mt.index(kit.PLATE_GLASS, lam_nm).real
    h = relief_depth_nm(profile) / 1000
    phi = TG.relief_phase(h, ng, 1.0, lam_nm / 1000)
    if profile == "sine":
        return TG.sinusoidal_phase(m, phi / 2)
    return TG.binary_phase(m, 0.5, phi)


def default_window(layers, d_um: float, lam_um: float, ng) -> tuple:
    """The first window of orders ``gratings.solve`` tries by default, at normal incidence from the air, without solving:
    every order that propagates in the largest real index of the media (the air, the glass, the layers' blocks) and
    ``gratings.MARGIN`` more on each side (its module docstring; a test compares it with ``solve``'s own)."""
    n_max = max([1.0, complex(ng).real] + [complex(n).real for Ly in layers for n in [Ly.background] +
                                            [b[2] for b in Ly.blocks]])
    q = lam_um / d_um
    lo, hi = math.ceil(-n_max / q), math.floor(n_max / q)
    while abs(lo * q) >= n_max and lo <= hi:
        lo += 1
    while abs(hi * q) >= n_max and hi >= lo:
        hi -= 1
    return min(lo, 0) - G.MARGIN, max(hi, 0) + G.MARGIN


def grating_orders(grating: str, profile: str, lam_nm: float, estimate: bool = True) -> dict:
    """The orders at lam_nm: in the glass (RCWA, s and p) and after the back face into the air."""
    d = kit.GRATINGS[grating]["d_um"]
    layers, ng = grating_layers(grating, profile, lam_nm)
    lam = lam_nm / 1000
    # the aluminium lines' window: at least the orders −80…80 (E-GR's choice for a metal's lamellar edges: a window of
    # the propagating orders and 20 more leaves errors up to 9.9·10⁻³ against a ±400 window, in p light at 300 lines/mm;
    # at ±80 they are at most 8.7·10⁻⁴ at the lasers' lines and 1.7·10⁻³ over 400–700 nm: review R-S38 F6, its
    # response_checks/truncation_400.py)
    win = None
    if profile == "lines":
        lo0, hi0 = default_window(layers, d, lam, ng) if d > 50 else (0, 0)
        win = (min(lo0, -kit.METAL_ORDERS), max(hi0, kit.METAL_ORDERS))
    res = {pol: G.solve(layers, d, lam, 1.0, ng, 0.0, pol, orders=win, estimate=estimate) for pol in "sp"}
    lo, hi = res["s"]["window"]
    out = []
    for m in range(lo, hi + 1):
        sg = m * lam / d / ng.real
        if abs(sg) >= 1:
            continue
        Ts, Tp = G.order(res["s"], m), G.order(res["p"], m)
        sa = m * lam / d
        thg = math.asin(sg)
        if abs(sa) >= 1:
            out.append({"m": m, "Ts": Ts, "Tp": Tp, "trapped": True, "th_g": thg})
            continue
        ts = IF.fresnel(ng.real, 1.0, thg, "s")[3]
        tp = IF.fresnel(ng.real, 1.0, thg, "p")[3]
        out.append({"m": m, "Ts": Ts, "Tp": Tp, "trapped": False, "th_g": thg, "th": math.asin(sa),
                    "Ps": Ts * ts, "Pp": Tp * tp, "P": 0.5 * (Ts * ts + Tp * tp), "ts": ts, "tp": tp})
    return {"orders": out, "res": res, "ng": ng.real, "lam_nm": lam_nm, "d_um": d,
            "R": 0.5 * (res["s"]["sum_R"] + res["p"]["sum_R"]), "A": 0.5 * (res["s"]["A"] + res["p"]["A"]),
            "trunc": max(res["s"].get("truncation", 0.0) or 0.0, res["p"].get("truncation", 0.0) or 0.0),
            "anomaly": max(res["s"]["anomaly_spread"], res["p"]["anomaly_spread"])}


def x_on_screen(o: dict, L: float) -> float:
    """The order's spot centre on the screen (m): through the plate at its glass angle, then the air to L from the
    grooved face."""
    t = kit.PLATE_MM * 1e-3
    return t * math.tan(o["th_g"]) + (L - t) * math.tan(o["th"])


def lamp_strip(grating: str, profile: str, L: float, lam_step: float = 10.0, px: int = 1200) -> dict:
    """The lamp's spectra on the screen: the slit's image (a box 2 mm wide) of every wavelength at its order's place,
    weighted by the order's power (mean of s and p after the back face) and the lamp's black body; colours by CIE 1931,
    relative to the slit's image without the grating."""
    lam_c = np.arange(400.0, 700.0 + 0.5, lam_step)
    runs = [grating_orders(grating, profile, float(l), estimate=False) for l in lam_c]
    lam_f = np.arange(400.0, 700.0 + 0.5, 1.0)
    B = radiation.planck_lambda(lam_f * 1e-9, kit.LAMP_T)
    cm = colour.cmfs(lam_f)
    ms = sorted({o["m"] for r in runs for o in r["orders"] if not o["trapped"]})
    # the screen's span: every order whose power at some wavelength reaches 10⁻³ of the zeroth, within the screen
    P0 = max(next(o["P"] for o in r["orders"] if o["m"] == 0) for r in runs)
    xmax = 0.0
    per = {}
    for m in ms:
        P = np.array([next((o["P"] for o in r["orders"] if o["m"] == m and not o["trapped"]), 0.0) for r in runs])
        X = np.array([next((x_on_screen(o, L) for o in r["orders"] if o["m"] == m and not o["trapped"]), np.nan)
                      for r in runs])
        per[m] = (P, X)
        if np.nanmax(P) >= 1e-3 * P0:
            xs = X[np.isfinite(X) & (P >= 1e-3 * P0)]
            xmax = max(xmax, float(np.max(np.abs(xs))))
    half = min(kit.SCREEN_HALF_M, xmax + 0.01)
    xg = np.linspace(-half, half, px)
    dxp = xg[1] - xg[0]
    XYZ = np.zeros((px, 3))
    W = kit.LAMP_SLIT_IMAGE_M
    for m, (P, X) in per.items():
        ok = np.isfinite(X)
        if ok.sum() < 2:
            continue
        Pf = np.interp(lam_f, lam_c[ok], P[ok], left=0.0, right=0.0)
        Xf = np.interp(lam_f, lam_c[ok], X[ok], left=np.nan, right=np.nan)
        good = np.isfinite(Xf) & (Pf > 0)
        for li in np.where(good)[0]:
            a, b = Xf[li] - W / 2, Xf[li] + W / 2
            cover = np.clip((np.minimum(xg + dxp / 2, b) - np.maximum(xg - dxp / 2, a)) / dxp, 0, 1)
            if not cover.any():
                continue
            XYZ += np.outer(cover, Pf[li] * B[li] * cm[li])
    white = (B[:, None] * cm).sum(axis=0)   # the slit's image without the grating, per 1 nm, at one pixel
    XYZ = XYZ / white[1]
    # the strip's exposure: its brightest pixel at half the display's range after the tone map (the lamp's spectra
    # spread its light over the screen: a fixed exposure would leave a fine grating's spectra black)
    expo = 1.0 / max(float(XYZ[:, 1].max()), 1e-12)
    rgb = colour.to_display(XYZ, exposure=expo)
    ends = {}
    for m in (-1, 1):
        if m in per:
            P, X = per[m]
            ends[m] = (float(X[0]), float(X[-1]))
    return {"x": xg, "rgb": rgb, "half": half, "lam": lam_c, "per": per, "ends": ends, "runs": runs,
            "Y": XYZ[:, 1], "exposure": expo}


# ======================================================================================================================
# the soap film
# ======================================================================================================================
def film_spectrum(d_nm: float, theta_deg: float) -> np.ndarray:
    """R(λ) of the water film at kit.FILM_LAM_NM (unpolarised: the mean of s and p)."""
    lam = np.asarray(kit.FILM_LAM_NM, float)
    nw = np.asarray(D.water_index(lam, 20.0), float)
    th = math.radians(theta_deg)
    R = np.empty(lam.size)
    for i, (n, l) in enumerate(zip(nw, lam)):
        if d_nm <= 0:
            R[i] = 0.0
            continue
        Rs = 1.0 - thin_films.airy(1.0, float(n), 1.0, float(d_nm), float(l), th, "s")["T"]
        Rp = 1.0 - thin_films.airy(1.0, float(n), 1.0, float(d_nm), float(l), th, "p")["T"]
        R[i] = 0.5 * (Rs + Rp)
    return R


def film_check(d_nm: float, theta_deg: float) -> float:
    """The largest |R_Airy − R_matrices| at three wavelengths (the second method)."""
    th = math.radians(theta_deg)
    worst = 0.0
    for l in (450.0, 550.0, 650.0):
        n = float(D.water_index(np.array([l]), 20.0)[0])
        for pol in "sp":
            a = 1.0 - thin_films.airy(1.0, n, 1.0, float(max(d_nm, 1e-9)), l, th, pol)["T"]
            b = IF.stack([1.0, n, 1.0], [float(max(d_nm, 1e-9))], l, th, pol)
            Rb = float(b["R"])
            worst = max(worst, abs(a - Rb))
    return worst


def film_colour(R, T_light: float) -> tuple:
    """The colour of the reflected light (sRGB) and its luminous reflectance under a black body at T_light."""
    lam = np.asarray(kit.FILM_LAM_NM, float)
    Bl = radiation.planck_lambda(lam * 1e-9, T_light)
    white = colour.spectrum_xyz(lam, Bl)
    X = colour.spectrum_xyz(lam, Bl * np.asarray(R)) / white[1]
    return [int(v) for v in colour.to_display(X, exposure=4.0)], float(X[1])


# ======================================================================================================================
# polarisers
# ======================================================================================================================
LAMP_NM = np.arange(400.0, 760.0 + 0.5, 2.0)


def _alpha(beta_deg: float) -> float:
    """The engine's angle (from p, horizontal, towards s, vertical) of a bench angle from the vertical."""
    return math.pi / 2 - math.radians(beta_deg)


def sheet_k(sheet: str, lam_nm):
    if sheet == "ideal":
        z = np.ones_like(np.asarray(lam_nm, float))
        return z, 0.0 * z
    k1, k2 = DO.polariser_principal(kit.SHEET, lam_nm)
    return np.asarray(k1, float), np.asarray(k2, float)


def source_rho(light: str) -> np.ndarray:
    """The light's density matrix (unit power): the lamp unpolarised; the diode laser vertical with 1 % across (its
    printed 100 : 1, the cross part taken incoherent)."""
    if light == "lamp":
        return PZ.unpolarised(1.0)
    r = kit.LASERS["diode"]["ratio"]
    return np.diag([1.0 / (1 + r), r / (1 + r)]).astype(complex)   # (p: horizontal, s: vertical)


def plate_angle(setup: str) -> float:
    """The glass plate's angle of incidence (rad): ONE angle for every wavelength and every light, Brewster's angle of
    N-BK7 at ``kit.BREWSTER_NM`` (56.63°), or ``kit.PLATE_OTHER_DEG``."""
    if setup == "brewster":
        return math.atan(Mt.index(kit.PLATE_GLASS, kit.BREWSTER_NM).real)
    return math.radians(kit.PLATE_OTHER_DEG)


def _through(rho, elements):
    for M in elements:
        rho = M @ rho @ M.conj().T
    return float(np.real(np.trace(rho)))


def polar_reading(setup: str, sheet: str, light: str, alpha_deg: float, middle_deg: float = 45.0) -> dict:
    """The light meter's reading behind the analyser at alpha_deg (bench angles from the vertical), as a fraction of
    the light that reaches the first element; with it the same with ideal sheets."""
    lam = np.array([kit.LASERS["diode"]["lam"] * 1e9]) if light == "laser" else LAMP_NM
    if light == "laser":
        w = np.array([1.0])
    else:
        w = radiation.planck_lambda(lam * 1e-9, kit.LAMP_T) * colour.cmf(lam, "y")
        w = w / w.sum()
    rho0 = source_rho("laser" if light == "laser" else "lamp")
    out = {}
    for which, sh in (("I", sheet), ("I_ideal", "ideal")):
        k1, k2 = sheet_k(sh, lam)
        tot = 0.0
        for i, li in enumerate(lam):
            P = lambda b: PZ.polariser(_alpha(b), float(k1[i]), float(k2[i]))   # noqa: E731
            if setup == "two":
                els = [P(0.0), P(alpha_deg)]
            elif setup == "three":
                els = [P(0.0), P(middle_deg), P(alpha_deg)]
            elif setup == "analyser":
                els = [P(alpha_deg)]
            else:
                n = Mt.index(kit.PLATE_GLASS, float(li)).real
                th = plate_angle(setup)
                rs = math.sqrt(IF.fresnel(1.0, n, th, "s")[2])
                rp = math.sqrt(IF.fresnel(1.0, n, th, "p")[2])
                els = [np.diag([rp, rs]).astype(complex), P(alpha_deg)]
            tot += w[i] * _through(rho0, els)
        out[which] = tot
    return out


def polar_closed(setup: str, sheet: str, light: str, alpha_deg: float, middle_deg: float = 45.0) -> float:
    """The same reading by closed forms (the second method): each linear part of the light (the lamp: two incoherent
    halves, vertical and horizontal; the laser: its two parts 100 : 1) through each sheet in the sheet's own axes, the
    amplitudes √k₁ cos, √k₂ sin and the powers k₁E∥² + k₂E⊥² written out by trigonometry; for the plate Fresnel's
    R_s, R_p through one analyser."""
    lam = np.array([kit.LASERS["diode"]["lam"] * 1e9]) if light == "laser" else LAMP_NM
    if light == "laser":
        w = np.array([1.0])
        r = kit.LASERS["diode"]["ratio"]
        pv, ph = r / (1 + r), 1.0 / (1 + r)
    else:
        w = radiation.planck_lambda(lam * 1e-9, kit.LAMP_T) * colour.cmf(lam, "y")
        w = w / w.sum()
        pv = ph = 0.5
    k1, k2 = sheet_k(sheet, lam)
    a, m = math.radians(alpha_deg), math.radians(middle_deg)
    tot = 0.0
    for i, li in enumerate(lam):
        s1, s2 = math.sqrt(k1[i]), math.sqrt(k2[i])
        val = 0.0
        for psi, pw in ((0.0, pv), (math.pi / 2, ph)):
            if setup == "analyser":
                # no sheet before the analyser: the light's own part along ψ
                ev, eh = math.cos(psi), math.sin(psi)
            elif setup in ("two", "three"):
                # the first sheet (vertical): along it √k₁ cos ψ, across it √k₂ sin ψ, i.e. a linear field (e_v, e_h)
                ev, eh = s1 * math.cos(psi), s2 * math.sin(psi)
                if setup == "three":
                    # the middle sheet at m: the field's parts along and across its axis
                    al = ev * math.cos(m) + eh * math.sin(m)
                    ac = -ev * math.sin(m) + eh * math.cos(m)
                    al, ac = s1 * al, s2 * ac
                    ev, eh = al * math.cos(m) - ac * math.sin(m), al * math.sin(m) + ac * math.cos(m)
            else:
                n = Mt.index(kit.PLATE_GLASS, float(li)).real
                th = plate_angle(setup)
                ev = math.sqrt(IF.fresnel(1.0, n, th, "s")[2]) * math.cos(psi)
                eh = math.sqrt(IF.fresnel(1.0, n, th, "p")[2]) * math.sin(psi)
            # the analyser at a: its parallel and crossed parts
            ep = ev * math.cos(a) + eh * math.sin(a)
            ec = -ev * math.sin(a) + eh * math.cos(a)
            val += pw * (k1[i] * ep * ep + k2[i] * ec * ec)
        tot += w[i] * val
    return float(tot)


def polar_colour(setup: str, sheet: str, alpha_deg: float, middle_deg: float = 45.0) -> list:
    """The colour of the lamp's light behind the analyser (CIE 1931), relative to the lamp's light without sheets."""
    lam = LAMP_NM
    Bl = radiation.planck_lambda(lam * 1e-9, kit.LAMP_T)
    tr = np.array([polar_reading_mono(setup, sheet, float(li), alpha_deg, middle_deg) for li in lam])
    white = colour.spectrum_xyz(lam, Bl)
    X = colour.spectrum_xyz(lam, Bl * tr) / white[1]
    return [int(v) for v in colour.to_display(X, exposure=4.0)]


def polar_reading_mono(setup: str, sheet: str, lam_nm: float, alpha_deg: float, middle_deg: float = 45.0) -> float:
    """Unpolarised light of one wavelength through the set-up (for the lamp's colour)."""
    k1, k2 = sheet_k(sheet, np.array([lam_nm]))
    P = lambda b: PZ.polariser(_alpha(b), float(k1[0]), float(k2[0]))   # noqa: E731
    if setup == "two":
        els = [P(0.0), P(alpha_deg)]
    elif setup == "three":
        els = [P(0.0), P(middle_deg), P(alpha_deg)]
    elif setup == "analyser":
        els = [P(alpha_deg)]
    else:
        n = Mt.index(kit.PLATE_GLASS, lam_nm).real
        th = plate_angle(setup)
        els = [np.diag([math.sqrt(IF.fresnel(1.0, n, th, "p")[2]), math.sqrt(IF.fresnel(1.0, n, th, "s")[2])]).astype(complex),
               P(alpha_deg)]
    return _through(PZ.unpolarised(1.0), els)
