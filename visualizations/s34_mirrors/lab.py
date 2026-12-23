# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S34's Lab work «Mirrors»: the world's computed values of the laws (design §3.2; RULES §10 «Lab work»: data, listed
in the drawer under «Computed for this bench», never set beside the student's fit). Each is computed when the step's
atlas is built, from the step's own set-up (its preset, fixed values and the controls' defaults)."""

from __future__ import annotations

import math

from lfphys.i18n import T

from .engine import bench as B
from .engine import candle as C
from .engine import disc as D
from .engine import kit as K


def _bench(step_id, fixed, values):
    from .viz import SCHEMA, STEPS  # noqa: PLC0415 - the schema's defaults under the step's set-up

    step = next(s for s in STEPS if s["id"] == step_id)
    p = {**SCHEMA.defaults(), **SCHEMA.presets.get(step.get("preset"), {}).get("params", {}), **dict(fixed or {})}
    for c in step.get("controls", []):
        if "param" in c:
            p[c["param"]] = c["default"]
    for k, v in (values or {}).items():
        if k in p and not isinstance(v, (list, tuple)):
            p[k] = v
    return p


def widest_gap(t: float, lo: float = 0.0, hi: float = 85.0, tol: float = 1e-4) -> tuple[float, float]:
    """The angle of incidence (°) at which the back-silvered mirror's two rays — the glass's front face's and the
    silver's — leave farthest apart, and that distance (mm): a golden-section search on the disc's traced distance
    (``disc.trace``, the rays' middles at 560 nm)."""
    def gap(a):
        g = D.trace("silvered", a, t, lams=[K.LAM_MID])["groups"]
        return g["main"]["offset"] - g["front"]["offset"]
    r = (math.sqrt(5.0) - 1.0) / 2.0
    x1, x2 = hi - r * (hi - lo), lo + r * (hi - lo)
    f1, f2 = gap(x1), gap(x2)
    while hi - lo > tol:
        if f1 > f2:
            hi, x2, f2 = x2, x1, f1
            x1 = hi - r * (hi - lo)
            f1 = gap(x1)
        else:
            lo, x1, f1 = x1, x2, f2
            x2 = lo + r * (hi - lo)
            f2 = gap(x2)
    a = 0.5 * (lo + hi)
    return a, gap(a)


def lab_reference(step_id, fixed, values, reference=None):
    if step_id == "angle" and reference == "one":
        return {"value": 1.0, "unit": "", "label": T("the slope by the law of reflection"),
                "how": T("the law of reflection β = α, both counted from the normal: a line through the origin with "
                         "the slope 1"), "kind": "closed form"}
    if step_id == "double" and reference == "a_widest":
        p = _bench(step_id, fixed, values)
        t = float(p["t_mm"])
        a, gap = widest_gap(t)
        return {"value": a, "unit": "°", "label": T("the angle at which the two rays leave farthest apart"),
                "how": T("the engine's rays for the back-silvered mirror of {t:g} mm glass: the angle of incidence at "
                         "which the silver's ray and the front face's leave farthest apart ({g:.3f} mm), by a "
                         "golden-section search on the traced distance at 560 nm", t=t, g=gap),
                "kind": "engine"}
    if step_id == "plate" and reference in ("b0_front", "b0_back"):
        p = _bench(step_id, fixed, values)
        path = "front" if reference == "b0_front" else "back"
        b0 = C.no_parallax(float(p["t_mm"]), float(p["a_mm"]), float(p["view_deg"]), path)
        what = T("the brighter image (the front face)") if path == "front" else T("the fainter image (the back face)")
        return {"value": b0, "unit": T("mm"),
                "label": T("b without parallax, {what}", what=what),
                "how": T("the engine's rays for the two eyes, a secant iteration on b until the parallax of {what} "
                         "against the second candle vanishes: the plate {t:g} mm, the candle {a:g} mm before it, the "
                         "eye {th:g}° from its normal", what=what, t=float(p["t_mm"]), a=float(p["a_mm"]),
                         th=float(p["view_deg"])),
                "kind": "engine"}
    if step_id == "focal" and reference == "f_far":
        p = _bench(step_id, fixed, values)
        p = dict(p, d_mm=1e7)
        b = B.build(p)
        near = B.near_pole_image(b)
        best = B.smallest_blur(b, near)
        return {"value": best["s_best"], "unit": T("mm"), "label": T("the sharpest image of an infinitely far picture"),
                "how": T("the engine's exact rays for a picture 10 km away, the mirror straight and without the iris: "
                         "the white light's smallest spot at {s:.3f} mm from the pole, while near-axis rays focus at "
                         "{p:.3f} mm (R/2: the mirror formula's focal length)", s=best["s_best"], p=near["s_t"]),
                "kind": "engine"}
    raise ValueError(T("no law {ref} for the step {step}", ref=str(reference), step=step_id))
