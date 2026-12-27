# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The plastic optical fibre Mitsubishi Eska CK-40 (design ``lfphys/sources/explore_AB3_2026-12-25_design.md`` §S35.5,
Explore 4, 5 and Lab part 4): the apparatus over ``core.optics.light_guide``, no physics of its own. Core 0.98 mm,
cladding 1.00 mm, n = 1.49, NA 0.5, at most 200 dB/km at 650 nm, bent no tighter than 25 mm (the maker's sheet of 3
April 2019).

* **Straight** (``straight``): parallel light at an angle to the end's normal, wider than the fibre or in a spot of 0.2
  mm in the end's middle: closed forms of the engine (``straight_transmission``).
* **Bent** (``turn``): one turn of a radius, followed by exact rays (``trace_guide``, a Monte Carlo of ``N_RAYS`` rays),
  its loss at every angle up to 360° — the bend ends there and the jacketed fibre goes on —, for three launches: the
  aperture filled evenly, a Gaussian far field 30° wide at half height, one of 18° at 1/e² (weights of the same rays).
  Two limits, because no source says what the light in the cladding meets outside: a **black jacket** takes all of it;
  a fibre **bare in the bend** keeps it until the jacketed part behind the bend.
* **Measured** (``MEASURED``): M. A. Losada, A. López, J. Mateo, Opt. Express 24, 15710 (2016), Fig. 7 (CC BY 3.0), one
  turn, a wide LED source, 660 nm, read off the plot (one pixel of its picture is 0.01 dB). ``MEASURED_ERROR``: the
  standard deviations it shows as bars; at 25 and 35 mm no bar stands out of the marker, ±0.05 dB is taken there. That a
  point lies near the model is no validation: the launch and the surroundings are not given, and the measured dependence
  on the angle of the light is not reproduced.
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.core.optics import light_guide as LG
from lfphys.core.optics.rays import AIR

LAM = 650.0  # nm: the wavelength of the sheet's loss
TAIL = 100.0  # mm: the jacketed straight part behind a bare bend
N_RAYS = 16000
STEP = 5.0  # degrees between the turn's positions
MIN_RADIUS = 25.0  # mm: the maker's minimum bend radius
STRETCH_R = 0.5  # mm: the fibre's radius (its outer side is stretched by this over the bend's radius)
LAUNCHES = ("even", "wide", "narrow")
MEASURED = {3.0: 1.95, 6.0: 1.08, 13.0: 0.28, 25.0: 0.06, 35.0: 0.03}  # dB, one turn
MEASURED_ERROR = {3.0: 0.28, 6.0: 0.16, 13.0: 0.10, 25.0: 0.05, 35.0: 0.05}  # dB: the paper's standard deviations
SPOT_MM = 0.2  # mm across


def guide(*sections, loss: bool = True) -> LG.Guide:
    return LG.fibre_ck40(sections or (LG.Straight(1000.0, LG.ABSORBER),), loss=loss)


def weights(theta) -> dict:
    """The three launches as weights of rays that fill the aperture evenly, by their angle outside (degrees)."""
    th = np.asarray(theta, float)
    return {"even": np.ones_like(th), "wide": np.exp(-4.0 * math.log(2.0) * (th / 30.0) ** 2),
            "narrow": np.exp(-2.0 * (th / 18.0) ** 2)}


def straight(length_mm: float, theta: float, spot: bool) -> dict:
    """The engine's ``straight_transmission`` of ``length_mm`` at ``theta`` degrees, with ``out``: the light that leaves
    the far end as a share of what the end (or the spot) takes in at 0°."""
    g = guide(loss=True)
    s = LG.straight_transmission(g, LAM, float(length_mm), float(theta),
                                 spot=0.5 * SPOT_MM / g.core_radius if spot else 1.0)
    return {**s, "out": s["power"] if spot else s["beam"]}


def losses(light, launch_theta) -> dict:
    """The loss (dB) of the light at a station for the three launches, and its statistical error (one standard
    deviation of the rays' sample)."""
    out = {}
    kept = light.power * light.guided
    for k, w in weights(launch_theta).items():
        w = w / w.sum()
        p = float(w @ kept)
        var = float(w ** 2 @ (kept - p) ** 2)
        out[k] = (-10.0 * math.log10(p), 10.0 / math.log(10.0) * math.sqrt(var) / p) if p > 0 else (math.inf, math.inf)
    return out


def turn(radius: float, outside: str, *, n: int = N_RAYS, seed: int = 1, step: float = STEP, polylines: int = 0) -> dict:
    """One turn of ``radius`` mm, its light at every ``step`` degrees: ``loss`` and ``err`` ({launch: array}),
    ``shares`` ({fate: array}, the evenly filled aperture: ``guided`` (goes on in the fibre behind the bend),
    ``absorbed`` (taken by the jacket), ``cladding`` (still in the cladding or beyond the core's limit at the bend's
    end: lost in the jacketed part), ``escaped``, ``bulk``), the balance; ``outside``: «jacket» or «bare»."""
    outer = LG.ABSORBER if outside == "jacket" else AIR
    sections = [LG.Bend(float(radius), 360.0, outer)] + ([LG.Straight(TAIL, LG.ABSORBER)] if outside == "bare" else [])
    g = guide(*sections, loss=False)  # the bend's own loss: the material's over a few centimetres is under 0.04 dB
    lt = LG.launch(g, LAM, n, seed=seed)
    angles = np.arange(0.0, 360.0 + 1e-9, step)
    tr = LG.trace_guide(g, LAM, lt["P"], lt["D"], seed=seed, at=[(0, float(a)) for a in angles])
    loss = {k: np.zeros(len(angles)) for k in LAUNCHES}
    err = {k: np.zeros(len(angles)) for k in LAUNCHES}
    sh = {k: np.zeros(len(angles)) for k in ("guided", "absorbed", "waiting", "escaped", "unfinished")}
    gap = 0.0
    for i, st in enumerate(tr.stations):
        for k, (v, e) in losses(st, lt["theta"]).items():
            loss[k][i], err[k][i] = v, e
        s = st.shares()
        gap = max(gap, abs(s["balance"]))
        for k in ("guided", "absorbed", "escaped", "unfinished"):
            sh[k][i] = s[k]
        sh["waiting"][i] = s["core"] + s["cladding"] - s["guided"]
    end = tr.end.shares()
    return {"angles": angles, "loss": loss, "err": err, "shares": sh, "gap": gap, "end": end, "guide": g,
            "stretch": STRETCH_R / radius, "rays": n}


def drawn(radius: float, outside: str, rays: int = 12, pieces: int = 3, seed: int = 1, turn_deg: float = 360.0) -> list:
    """The ways of a fan of rays in the plane of the bend, for the unrolled cut: ``rays`` directions spread over the
    aperture from the middle of the end; [(angle along the turn (degrees), distance from the axis (mm), fate)]."""
    outer = LG.ABSORBER if outside == "jacket" else AIR
    g = guide(LG.Bend(float(radius), float(turn_deg), outer), loss=False)
    n1, _ = g.indices(LAM)
    s = np.linspace(-0.96, 0.96, rays) * g.na(LAM) / n1
    x = np.linspace(-0.8, 0.8, rays)[np.argsort(np.arange(rays) % 3, kind="stable")] * g.core_radius
    P = np.stack([x, 0 * s, 0 * s], 1)
    D = np.stack([s, np.sqrt(1 - s * s), 0 * s], 1)
    tr = LG.trace_guide(g, LAM, P, D, seed=seed, polylines=rays, pieces=pieces)
    return [(np.degrees(p.s / radius), p.x, p.fate) for p in tr.polylines]
