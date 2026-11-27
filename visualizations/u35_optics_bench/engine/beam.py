# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""u35's beam-shift experiment (design ``lfphys/sources/explore_EX2b_2026-11-27_design.md`` §6.5): a focused He–Ne
beam reflected inside the D-shaped block at its flat face, imaged onto a photon-counting position-sensitive detector.

Every number comes from the engine: the reflected beam's exact centroid, its reflected power and its intensity at the
plane through the reflection point perpendicular to the reflected beam (``lfphys.core.optics.beam_reflection``:
``reflect``, ``reflected_image``, the vectorial angular spectrum), the first-order closed forms of Aiello and Woerdman
(``aiello_woerdman_shift``, which at total reflection are Artmann's for s and p light) with their own statement of
where they apply, the plane wave's R (``interfaces.stack``), the glass's index and internal transmittance
(``materials``), the block's crossings (``bench.blocks``: the curved face at normal incidence and the glass along the
radius) and the curved face's ray matrices for the beam's focusing (``beam_reflection.curved_face_abcd`` with
``theories.approx.gaussian_beam.transform_q``). Nothing here adds physics of its own: this module chooses the grids,
the detector's read-out window and the drawn picture, and adds up the expectations of a measurement with that window.
"""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from lfphys.core.optics import beam_reflection as BR, interfaces
from lfphys.i18n import T
from lfphys.theories.approx import gaussian_beam as GB

S2 = 1.0 / math.sqrt(2.0)
#: the beam's polarisations: Jones vectors (E_p, E_s) in the incident beam's frame (``beam_reflection``'s frames: σ⁺ =
#: (1, i)/√2 has the helicity +1, which is S3 = −1 in ``polarization``'s Shurcliff convention; E35G's note)
JONES = {"s": (0.0, 1.0), "p": (1.0, 0.0), "sigma_plus": (S2, 1j * S2), "sigma_minus": (S2, -1j * S2),
         "lin45": (S2, S2)}
BEAM_POLS = [("s", T("s (TE)")), ("p", T("p (TM)")), ("sigma_plus", T("circular σ⁺ (E_s = i E_p)")),
             ("sigma_minus", T("circular σ⁻ (E_s = −i E_p)")), ("lin45", T("linear at 45° between p and s"))]
POL_NAME = dict(BEAM_POLS)
#: the detector's read-out window: a square of ±WINDOW_W0 waists around the geometric reflection point (the centroid
#: is taken of the clicks inside it); the beam's intensity at ±8 w0 is exp(−128) of its peak, but near the critical
#: angle the reflected beam has a slowly decaying tail (|x|^(−3/2)) that the window cuts: the expected centroid of this
#: measurement is computed with the window (``beam_numbers``: ``x_win``)
WINDOW_W0 = 8.0
SPOT_W0 = 4.0  # the drawn spot and the hit histograms: ±4 w0
HIST_BINS = 40
#: the intensity grid the photons land by (``reflected_image``): n × n points over the spectrum's ±6·2/w0; where the
#: beam straddles the critical angle the grid's centroid converges as 1/n (E35G: 7.6 nm at 128, 0.8 nm at 1024 for
#: 41.3° and 100 µm), so 1024 there, 256 elsewhere (where it equals the quadrature to round-off)
N_GRID_CRITICAL, N_GRID = 1024, 256
#: the finite beam's curve D(θ), IF(θ) of the run's beam (its waist and polarisation): the grid's angles and more near
#: the critical angle (degrees)
CURVE_TH = (41.0, 41.1, 41.2, 41.3, 41.4, 41.5, 41.6, 41.8, 42.0, 42.5, 43.0, 44.0, 45.0, 47.5, 50.0, 52.5, 55.0,
            57.5, 60.0, 65.0, 70.0, 75.0, 80.0)
#: the closed forms' curves: from just above the critical angle to 85°, denser near it (degrees above θ_c)
CLOSED_DTH = tuple(float(x) for x in np.concatenate([np.geomspace(0.01, 2.0, 30), np.linspace(2.2, 44.0, 40)]))


def jones_of(pol: str) -> tuple:
    return JONES[pol]


def mixture(pol: str, s_val: float, p_val: float) -> float:
    """|E_s|² s_val + |E_p|² p_val: a power quantity (R) of the beam's polarisation from those of s and p."""
    f = np.asarray(JONES[pol], complex)
    return float(abs(f[1]) ** 2 * s_val + abs(f[0]) ** 2 * p_val)


def critical_deg(ns) -> float | None:
    """The critical angle of the exit medium (degrees), None when the exit medium is not the rarer one."""
    n0, ne = complex(ns[0]).real, complex(ns[-1]).real
    return math.degrees(math.asin(ne / n0)) if 0 < ne < n0 else None


def closed_form(ns, ds, lam: float, theta_rad: float, w0: float, pol: str) -> dict:
    """Aiello and Woerdman's first-order centroid at the waist plane (z_r = 0) with its expansion parameter and whether
    it applies (``beam_reflection.aiello_woerdman_shift``); at total reflection their D for s and p light is Artmann's
    (``artmann_shift``, compared in ``beam_numbers``). None where the closed form cannot be evaluated (r = 0)."""
    try:
        aw = BR.aiello_woerdman_shift(ns, ds, lam, theta_rad, JONES[pol], 0.0, w0)
    except ValueError:
        return {"gh": None, "if": None, "eps": None, "applies": False}
    return {"gh": float(aw["gh"]), "if": float(aw["if"]), "eps": float(aw["expansion"]), "applies": bool(aw["applies"])}


@lru_cache(maxsize=64)
def curves(ns: tuple, ds: tuple, lam: float, w0: float, pol: str) -> dict:
    """The run's curves for a beam of waist w0 and polarisation pol at the structure (ns, ds): the finite beam's exact
    D and IF at ``CURVE_TH`` (``reflect``; NaN where the beam's spectrum reaches normal or grazing incidence) and the
    closed forms' D and IF from θ_c + 0.01° to 85° where they apply (NaN elsewhere). A pure function of its arguments,
    kept per process: the ten angles of one beam on the screen share it (and the atlas's pool stores it once)."""
    fin = []
    for th in CURVE_TH:
        try:
            r = BR.reflect(list(ns), list(ds), lam, math.radians(th), w0, JONES[pol])
            fin.append((th, r["gh"], r["if"]))
        except ValueError:
            fin.append((th, math.nan, math.nan))
    thc = critical_deg(ns)
    cl = []
    if thc is not None:
        for d in CLOSED_DTH:
            th = thc + d
            if th >= 85.0:
                break
            c = closed_form(list(ns), list(ds), lam, math.radians(th), w0, pol)
            ok = c["applies"] and c["gh"] is not None
            cl.append((th, c["gh"] if ok else math.nan, c["if"] if ok else math.nan))
    return {"finite": np.asarray(fin, np.float64), "closed": np.asarray(cl, np.float64).reshape(-1, 3)}


def beam_numbers(ns, ds, lam: float, theta_deg: float, w0: float, pol: str) -> dict:
    """What the run computes for one beam (lengths in nm, as ``lam``): the exact reflection (``reflect``: the
    centroid D = gh across the reflected beam, the IF shift, R and its s and p parts, the quadrature's error), the
    closed form, the plane wave's R, and the intensity grid at the plane through the reflection point perpendicular
    to the reflected beam (``reflected_image``, the flux S·z_r; its few negative round-off values set to 0) cut to the
    detector's window: the cells' probabilities the photons land by, the window's share of the reflected power and
    the window's centroid (the expectation of the photons' mean position), and the spot drawn (±``SPOT_W0`` w0)."""
    th = math.radians(theta_deg)
    f = JONES[pol]
    ex = BR.reflect(ns, ds, lam, th, w0, f)
    n_grid = N_GRID_CRITICAL if ex["critical_in_band"] else N_GRID
    im = BR.reflected_image(ns, ds, lam, th, w0, f, n_kappa=n_grid)
    x = np.asarray(im["x"], float)
    S = np.clip(np.asarray(im["intensity"], float), 0.0, None)
    tot = float(S.sum())
    # the grid's whole-plane centroid (the photons' density without a window): the second method of E35G's tests
    gx, gy = (float(np.sum(x[:, None] * S)) / tot, float(np.sum(x[None, :] * S)) / tot)
    win = np.abs(x) <= WINDOW_W0 * w0
    xw = x[win]
    Sw = S[np.ix_(win, win)]
    pw = float(Sw.sum()) / tot
    cxw, cyw = float(np.sum(xw[:, None] * Sw)) / float(Sw.sum()), float(np.sum(xw[None, :] * Sw)) / float(Sw.sum())
    spot = np.abs(x) <= SPOT_W0 * w0
    img = S[np.ix_(spot, spot)]
    rs, rp = (interfaces.stack(ns, ds, lam, th, q)["R"] for q in ("s", "p"))
    cf = closed_form(ns, ds, lam, th, w0, pol)
    art = None
    thc = critical_deg(ns)
    if pol in ("s", "p") and not ds and thc is not None and theta_deg > thc:
        art = BR.artmann_shift(complex(ns[0]).real, complex(ns[-1]).real, th, pol, lam)
    return {
        # the exact finite beam (the centroid across the reflected beam: D = gh; along the surface gh / cos θ; IF = y)
        "D": float(ex["gh"]), "Y": float(ex["if"]), "D_surface": float(ex["gh_surface"]), "R": float(ex["R"]),
        "R_s_part": float(ex["R_s_part"]), "R_p_part": float(ex["R_p_part"]), "quad_error": float(ex["quad_error"]),
        "kw0": float(ex["kw0"]), "critical_in_band": bool(ex["critical_in_band"]),
        "D_transverse": -float(ex["x_r_transverse"]), "Y_transverse": float(ex["y_r_transverse"]),
        "closed": cf, "artmann": art, "R_plane": mixture(pol, float(rs), float(rp)), "R_plane_s": float(rs),
        "R_plane_p": float(rp), "theta_c": thc,
        # the grid the photons land by: whole-plane centroid, its R, the window
        "n_grid": n_grid, "dx": float(x[1] - x[0]), "grid_D": -gx, "grid_Y": gy, "grid_R": float(im["R"]),
        "window": WINDOW_W0 * w0, "p_window": pw, "D_window": -cxw, "Y_window": cyw,
        "cells_x": xw, "cells_p": (Sw / Sw.sum()).ravel(), "spot_x": x[spot], "spot": img / float(img.max()),
    }


def focusing(n_glass: float, lam: float, w0: float, radius: float) -> dict | None:
    """The curved face's focusing (V53 (ah)): the beam that has its waist w0 on the flat face inside the block (its
    Rayleigh range there π w0² n/λ) crosses the curved face (radius ``radius``, the same unit as lam and w0) along a
    radius. Backwards through ``curved_face_abcd`` (from air into the glass) and the glass's radius, per plane: the
    beam in air at the face, q = z − i z_R (``gaussian_beam``'s convention), and the waist it converges to (its distance
    beyond the face and its size). Forwards, the reflected beam leaves through the curved face from the reflection
    point at the face's centre: the image of that point (where the imaging lens must focus) and its lateral
    magnification, per plane, by the face's matrices (from the glass into air) after the radius. The two planes differ
    (the face is a cylinder): the injected beam is astigmatic, and the image of the reflection point is magnified n
    times in the plane of incidence (the GH direction) and not across it (the IF direction), at two depths. None
    without a block (radius 0)."""
    if not radius > 0:
        return None
    n = float(n_glass)
    k0 = 2 * math.pi / lam
    zr_g = math.pi * w0 * w0 * n / lam
    q_face_g = -radius - 1j * zr_g  # in the glass at the curved face, the waist a radius ahead
    inject = BR.curved_face_abcd(radius, 1.0, n)  # air -> glass, the centre of curvature in the glass
    leave = BR.curved_face_abcd(-radius, n, 1.0)  # glass -> air, the centre of curvature behind (in the glass)
    prop = np.array([[1.0, radius], [0.0, 1.0]])  # the radius in the glass
    out = {"radius": radius, "n": n, "zR_glass": zr_g}
    for plane in ("tangential", "sagittal"):
        M = inject[plane]
        Minv = np.linalg.inv(M)
        q_air = GB.transform_q(q_face_g, Minv)  # the beam in air just before the face
        z, zr = float(q_air.real), float(-q_air.imag)
        w_air = math.sqrt(2 * zr / k0)  # the waist in air, z_R = k w²/2 with k = 2π/λ
        back = GB.transform_q(q_air, M)  # forwards again: the beam in the glass at the face (an identity, info)
        # the image of the reflection point through the radius and the face, glass -> air: a ray (h, a) at the point
        # leaves the face as L (h, a); a further distance s in air gives the height (A + s C) h + (B + s D) a, the
        # same for every a at s = -B/D (the image; negative: behind the face, virtual), with the magnification A + s C
        L = leave[plane] @ prop
        (A, B), (C, D) = L
        s_img = -B / D  # the image's distance from the face along the beam (negative: behind it, in the glass)
        m = A + C * s_img  # the image's height per unit object height
        out[plane] = {"q_air": [z, zr], "waist_beyond_face": -z, "w_air": w_air, "q_back": [float(back.real),
                      float(back.imag)], "image_from_face": float(-s_img), "magnification": float(m),
                      "matrix_in": M.tolist(), "matrix_out": leave[plane].tolist()}
    return out
