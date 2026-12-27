# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S36's Lab work «Lenses»: the world's computed values of the laws (design §2.5; RULES §10 «Lab work»: data, listed
in the drawer under «Computed for this bench», never set beside the student's fit). Each is computed when the step's
atlas is built, from the step's own set-up (its preset, fixed values and the controls' values)."""

from __future__ import annotations

import math

from lfphys.i18n import T
from lfphys.theories.models import eye as E

from .engine import bench as B
from .engine import eye_bench as EB
from .eye_world import EYE_MODELS


def _bench(fixed, values):
    from .viz import SCHEMA  # noqa: PLC0415 - the schema's defaults under the step's set-up
    p = {**SCHEMA.defaults(), **dict(fixed)}
    for k, v in (values or {}).items():
        if k in p and not isinstance(v, (list, tuple)):
            p[k] = v
    return p


def _correcting(p, extra):
    """The spectacle lens (back-vertex power, D) 12 mm before the relaxed eye that puts the picture 5 m away
    paraxially on the retina at 555 nm (secant iteration on the focus error, ``eye.spectacle_lens``)."""
    eye = EB.make_eye(dict(p, eye_extra=extra), 0.0, 0.0)
    z_obj = eye.z0 - 5000.0
    zb = eye.z0 - EB.SPECTACLE_VERTEX

    def err(P):
        return eye.focus_error(EB.LAM_REF, z_obj, [E.spectacle_lens(P, zb)])

    p0, p1 = -2.6 * extra - 0.01, -2.6 * extra + 0.2
    e0, e1 = err(p0), err(p1)
    for _ in range(60):
        if e1 == e0:
            break
        p0, p1, e0 = p1, p1 - e1 * (p1 - p0) / (e1 - e0), e1
        e1 = err(p1)
        if abs(p1 - p0) < 1e-12:
            break
    inf = E.correcting_power(eye, 12.0)
    return p1, inf


def lab_reference(step_id, fixed, values, reference=None):
    p = _bench(fixed, values)
    if step_id == "far" and reference == "f_far":
        b = B.build(p)
        L = B.school_laws(b)
        return {"value": L["z_Fp"], "unit": T("mm"), "label": T("the rear focal point from the lens's middle"),
                "how": T("the paraxial matrices of the thick lens at the d line: the rear focal point lies {z:.3f} mm "
                         "from the lens's middle (the back focal length {bfl:.3f} mm plus half the thickness), while "
                         "the focal length, from the rear principal plane, is {f:.3f} mm", z=L["z_Fp"], bfl=L["bfl"],
                         f=L["efl"]), "kind": "closed form"}
    if step_id == "formula" and reference in ("inv_f", "slope"):
        b = B.build(p)
        L = B.school_laws(b)
        if reference == "inv_f":
            f = {k: B.school_laws(B.build({**p, **B.set_params(k)}))["efl"] for k in B.LENS_SETS}
            own = next((k for k in B.LENS_SETS if all(p[q] == v for q, v in B.set_params(k).items())), None)
            # the site asks once, for the screen's default lens, and shows the answer beside every other: it is named
            return {"value": 1.0 / L["efl"], "unit": T("1/mm"),
                    "label": T("1/f of one lens: {lens}", lens=B.LENS_SETS[own]["label"]) if own else T("1/f"),
                    "how": T("the paraxial matrices of the lens at the d line: f = {f:.3f} mm from the principal "
                             "planes; measured from the lens's middle, the intercept of the line differs by the "
                             "principal planes' offset. The other lenses of the screen: f = {pc:.2f} mm (plano-convex), "
                             "{sf:.2f} mm (biconvex N-SF11), {cc:.2f} mm (biconcave), {two:.1f} mm (the biconvex with "
                             "the biconcave 40 mm behind it)", f=L["efl"], pc=f["plano_curved"], sf=f["dense_flint"],
                             cc=f["biconcave"], two=f["two"]), "kind": "closed form"}
        return {"value": -1.0, "unit": "", "label": T("the slope for a thin lens"),
                "how": T("the thin-lens formula 1/d + 1/d′ = 1/f: 1/d′ = 1/f − 1/d"), "kind": "closed form"}
    if step_id == "magnification" and reference == "slope_one":
        return {"value": 1.0, "unit": "", "label": T("the slope for a thin lens"),
                "how": T("a thin lens's magnification is Γ = d′/d (similar triangles through its centre)"),
                "kind": "closed form"}
    if step_id == "glasses" and reference and reference.startswith("p_star_"):
        extra = {"p_star_0": 0.0, "p_star_05": 0.5, "p_star_10": 1.0, "p_star_15": 1.5}[reference]
        P5, Pinf = _correcting(p, extra)
        return {"value": P5, "unit": T("D"), "label": T("the correcting lens, the eye longer by {d:g} mm", d=extra),
                "how": T("the paraxial model eye ({model}) relaxed, at 555 nm: the spectacle lens 12 mm before "
                         "the cornea that images the picture 5 m away on the retina, {p:.3f} D ({q:.3f} D for a "
                         "picture at infinity, the optometrist's far-point correction at the d line)",
                         model=EYE_MODELS[p.get("eye_model", "arizona")], p=P5, q=Pinf),
                "kind": "engine"}
    raise ValueError(T("no law {ref} for the step {step}", ref=str(reference), step=step_id))
