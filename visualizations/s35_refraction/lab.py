# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S35's Lab work «Refraction and total internal reflection» (design ``lfphys/sources/explore_AB3_2026-12-25_design.md``
§S35.5; RULES §10 «Lab work»): four narrow benches, the right and the wrong ways alike, nothing hidden, no grading. The
angle of refraction (FRP 9's lab), the index of glass on a sheet of paper (FRP 11's lab), the critical angle, the light
guide's acceptance and loss.

Beyond the critical angle there is no refracted ray to read, so the critical angle's bench reads what always gives a
number: the reflected light on the scale and two light meters (a dark one shows a true 0).

``lab_reference``: the world's computed values of the laws, computed when a step's atlas is built, with the two reading
errors a student's own result has: an even error within ±0.5° and the 1.5° (root mean square) of the drawings in a
maker's guide.

The texts of INSTRUMENTS, STEPS and WORKSHEET and their translations are Site Materials: CC BY-NC-SA 4.0 (LICENSE.md §1
item 8, §9); the code around them LicenseRef-lfphys-Research-1.0.
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.i18n import T

from .engine import disc as D
from .engine import fibre as F
from .engine import glass as G
from .engine import kit as K

EVEN, DRAWN = 0.5, 1.5  # degrees: an even reading error within ± this; a class's drawing (root mean square)

INSTRUMENTS = {
    "set": {"kind": "readout", "label": T("Scale: the line the light is set along"), "unit": "°", "division": 1,
            "error": 0.5, "reads": "alpha",
            "error_note": T("half a division; + and − are the two sides of the normal")},
    "scale_in": {"kind": "readout", "label": T("Scale: the incident light's middle"), "unit": "°", "division": 1,
                 "error": 0.5, "reads": "alpha_scale",
                 "error_note": T("half a division: where the light's middle crosses the scale; the line it is set "
                                 "along, unless it misses the centre")},
    "scale_out": {"kind": "readout", "label": T("Scale: the refracted light's middle"), "unit": "°", "division": 1,
                  "error": 0.5, "reads": "refr",
                  "error_note": T("half a division: where the light's middle crosses the scale")},
    "scale_edge": {"kind": "readout", "label": T("Scale: the refracted light's edge"), "unit": "°", "division": 1,
                   "error": 0.5, "reads": "refr_near",
                   "error_note": T("half a division: the edge nearer the normal")},
    "scale_far": {"kind": "readout", "label": T("Scale: the refracted light's other edge"), "unit": "°", "division": 1,
                  "error": 0.5, "reads": "refr_far",
                  "error_note": T("half a division: the edge farther from the normal")},
    "scale_mirror": {"kind": "readout", "label": T("Scale: the reflected light's middle"), "unit": "°", "division": 1,
                     "error": 0.5, "reads": "refl",
                     "error_note": T("half a division: where the light's middle crosses the scale")},
    "meter_pass": {"kind": "readout", "label": T("Light meter in the refracted light"), "unit": "%", "division": 0.1,
                   "reads": "P_pass",
                   "error_note": T("of the light sent; 0.0: no refracted ray")},
    "meter_refl": {"kind": "readout", "label": T("Light meter in the reflected light"), "unit": "%", "division": 0.1,
                   "reads": "P_refl", "error_note": T("of the light sent; the last digit")},
    "protractor_in": {"kind": "readout", "label": T("Protractor: the angle of incidence"), "unit": "°", "division": 1,
                      "error": 0.5, "reads": "alpha", "error_note": T("half a division")},
    "protractor_out": {"kind": "readout", "label": T("Protractor: the angle of refraction"), "unit": "°",
                       "division": 1, "error": 0.5, "reads": "gamma",
                       "error_note": T("half a division; in a maker's own examples the drawn angles are off by 1.6° "
                                       "(root mean square)")},
    "ruler_in": {"kind": "readout", "label": T("Ruler: the incident ray's half-chord"), "unit": "mm", "division": 1,
                 "error": 0.5, "reads": "chord_in",
                 "error_note": T("a circle of 40 mm radius round the point of entry; from where the ray crosses it "
                                 "to the normal")},
    "ruler_out": {"kind": "readout", "label": T("Ruler: the refracted ray's half-chord"), "unit": "mm", "division": 1,
                  "error": 0.5, "reads": "chord_out",
                  "error_note": T("on the same circle, the drawn ray carried on to it if need be")},
    "ruler_shift": {"kind": "readout", "label": T("Ruler: from the incident ray's line to the ray that leaves"),
                    "unit": "mm", "division": 1, "error": 0.5, "reads": "shift",
                    "error_note": T("measured across the two parallel lines")},
    "caliper": {"kind": "readout", "label": T("Caliper: the block between its faces"), "unit": "mm", "division": 0.1,
                "error": 0.05, "reads": "thick"},
    "turntable": {"kind": "readout", "label": T("Turntable: the light's angle to the fibre's axis"), "unit": "°",
                  "division": 0.1, "error": 0.05, "reads": "theta"},
    "meter_rel": {"kind": "readout", "label": T("Light meter at the far end, 100 at 0°"), "unit": "%", "division": 0.1,
                  "reads": "P_rel", "error_note": T("the light is not touched while the turntable turns: the last "
                                                    "digit")},
    "meter_abs": {"kind": "readout", "label": T("Light meter at the far end, of the light on the end"), "unit": "%",
                  "division": 0.01, "reads": "P_abs", "sigma": "P_err",
                  "error_note": T("±5 % of the reading: the light set anew on every piece of the fibre (assumed)")},
    "tape": {"kind": "readout", "label": T("Tape: the fibre's length"), "unit": "m", "division": 0.01, "error": 0.005,
             "reads": "length"},
}

_OUTLINES = {"id": "outline", "label": T("The block and its outline"),
             "values": ["true", "wide05", "wide1", "plus2", "minus2", "moved"],
             "labels": [T("the outline touches the block"), T("drawn 0.5 mm wide of both faces"),
                        T("drawn 1 mm wide of both faces"), T("the block turned by +2° after it was drawn"),
                        T("the block turned by −2° after it was drawn"), T("the block moved back by 3 mm after it "
                                                                           "was drawn")],
             "sets": {"gap_mm": [0.0, 0.5, 1.0, 0.0, 0.0, 0.0], "turn_deg": [0.0, 0.0, 0.0, 2.0, -2.0, 0.0],
                      "moved_mm": [0.0, 0.0, 0.0, 0.0, 0.0, 3.0]}, "default": "true"}
_ALL = {"frames": "all"}


def named(param: str, label, names: dict, default: str) -> dict:
    """A control of the parameter ``param`` whose values are shown by their names (a select's own values are no words of
    the student's language: only a compound control names them)."""
    return {"id": f"set_{param}", "label": label, "values": list(names), "labels": list(names.values()),
            "sets": {param: list(names)}, "default": default}


WAY = {"into": T("into the block"), "out": T("out of the block")}
GLASSES = {k: K.MEDIA_NAMES[k] for k in ("acrylic", "crown")}
LIGHTS = {k: K.LIGHT_NAMES[k] for k in ("lamp", "laser")}
STEPS = [
    {"id": "refraction", "title": T("The angle of refraction"),
     "goal": T("Send a light at 10°, 20°, … 80° to the middle of the flat face of an acrylic half-cylinder, read both "
               "angles on the scale and find what stays the same as the angle changes: the difference, the ratio of the "
               "angles, or the ratio of their sines."),
     "hint": T("the light is 2 mm wide; it can miss the centre; turned round, the block shows refracted light only up "
               "to about 40° (part 3 looks there)"),
     "preset": "exam", "fixed": {},
     "controls": [{"param": "off_mm", "values": [0.0, 1.0, 2.0, 5.0], "default": 0.0},
                  named("way", T("The light goes"), WAY, "into")],
     "time": "axis", "axis": {"label": T("Angle of incidence"), "unit": T("°"), "measurable": "alpha"}, "stop": _ALL,
     "instruments": ["set", "scale_in", "scale_out", "scale_edge", "scale_far"],
     "columns": [{"id": "a", "label": T("α, °"), "from": "set"},
                 {"id": "as", "label": T("α by the scale, °"), "from": "scale_in"},
                 {"id": "g", "label": T("γ, °"), "from": "scale_out"},
                 {"id": "ge", "label": T("γ by the edge, °"), "from": "scale_edge"},
                 {"id": "gf", "label": T("γ by the other edge, °"), "from": "scale_far"},
                 {"id": "r", "label": T("α/γ"), "expr": "a / g"},
                 {"id": "sg", "label": T("sin γ"), "expr": "sind(g)"},
                 {"id": "sa", "label": T("sin α"), "expr": "sind(a)"},
                 {"id": "q", "label": T("sin α/sin γ"), "expr": "sind(a) / sind(g)"},
                 {"id": "sas", "label": T("sin α by the scale"), "expr": "sind(as)"},
                 {"id": "sge", "label": T("sin γ by the edge"), "expr": "sind(ge)"},
                 {"id": "sgf", "label": T("sin γ by the other edge"), "expr": "sind(gf)"},
                 {"id": "fg", "label": T("sin of γ from the face"), "expr": "sind(90 - g)"},
                 {"id": "fa", "label": T("sin of α from the face"), "expr": "sind(90 - a)"}],
     "plot": {"x": "sg", "y": "sa", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "sg", "y": "sa", "model": "line0", "quantity": "slope",
               "label": T("n: the slope of sin α against sin γ"), "unit": "", "reference": "n"}],
     "overlays": ["shares"], "readouts": ["refr", "P_pass", "P_refl"]},
    {"id": "index", "title": T("The index of glass"),
     "goal": T("Draw the block's outline and the ray before and behind it, take the block away, join the two points and "
               "find the refractive index in three ways: with a protractor, with a ruler on a circle, and from the "
               "ray's shift."),
     "hint": T("the ray inside the block is your own drawing: what if the outline is not where the block stood?"),
     "preset": "paper", "fixed": {},
     "controls": [named("material", T("Material"), GLASSES, "acrylic"), _OUTLINES],
     "time": "axis", "axis": {"label": T("Angle of incidence"), "unit": T("°"), "measurable": "alpha"}, "stop": _ALL,
     "instruments": ["protractor_in", "protractor_out", "ruler_in", "ruler_out", "ruler_shift", "caliper"],
     "columns": [{"id": "a", "label": T("α, °"), "from": "protractor_in"},
                 {"id": "g", "label": T("γ, °"), "from": "protractor_out"},
                 {"id": "ca", "label": T("half-chord in, mm"), "from": "ruler_in"},
                 {"id": "cg", "label": T("half-chord out, mm"), "from": "ruler_out"},
                 {"id": "d", "label": T("shift, mm"), "from": "ruler_shift"},
                 {"id": "h", "label": T("thickness, mm"), "from": "caliper"},
                 {"id": "np", "label": T("n by the protractor"), "expr": "sind(a) / sind(g)"},
                 {"id": "nc", "label": T("n by the ruler"), "expr": "ca / cg"},
                 {"id": "nd", "label": T("n by the shift"),
                  "expr": "sind(a) / sind(atand(tand(a) - d / (h * cosd(a))))"}],
     "plot": {"x": "cg", "y": "ca", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "cg", "y": "ca", "model": "line0", "quantity": "slope",
               "label": T("n: the slope of one half-chord against the other"), "unit": "", "reference": "n"}],
     "overlays": ["lines"], "readouts": ["gamma", "shift"]},
    {"id": "critical", "title": T("The critical angle"),
     "goal": T("Send the light through the round face to the flat one, turn the block and find the angle at which the "
               "refracted light is gone. Compute n = 1/sin of it. Do it on both sides of the normal."),
     "hint": T("the light does not go out at one angle: decide what you call gone and write it down; which colour goes "
               "last?"),
     "preset": "critical", "fixed": {},
     "controls": [named("block", T("Block"), {k: K.BLOCK_NAMES[k] for k in ("acrylic", "exam", "water")}, "acrylic"),
                  named("light", T("Light"), LIGHTS, "lamp"),
                  {"param": "off_mm", "values": [0.0, 1.0], "default": 0.0}],
     "time": "axis", "axis": {"label": T("Angle of incidence"), "unit": T("°"), "measurable": "alpha"}, "stop": _ALL,
     "instruments": ["set", "scale_mirror", "meter_pass", "meter_refl"],
     "columns": [{"id": "a", "label": T("α, °"), "from": "set"},
                 {"id": "b", "label": T("reflected light, °"), "from": "scale_mirror"},
                 {"id": "P", "label": T("refracted, %"), "from": "meter_pass"},
                 {"id": "R", "label": T("reflected, %"), "from": "meter_refl"},
                 {"id": "n", "label": T("1/sin α"), "expr": "1 / abs(sind(a))"}],
     "plot": {"x": "a", "y": "P"},
     "overlays": ["shares"], "readouts": ["P_pass", "P_refl", "P_blue", "P_green", "P_red"]},
    {"id": "guide", "title": T("The light guide"),
     "goal": T("Turn the light at the entrance of a plastic fibre and find the largest angle it still guides; then "
               "measure the light at the far end of 1, 2, 10 and 50 m and find its loss per metre."),
     "hint": T("a wide beam lights a tilted end less; the two ends take light too; how well can the loss be found from "
               "1 and 2 m?"),
     "preset": "fibre", "fixed": {"span": "lab4"},
     "controls": [{"param": "length_m", "values": [1.0, 2.0, 10.0, 50.0], "default": 1.0},
                  named("fibre_light", T("Light on the fibre's end"),
                        {"beam": T("a beam wider than the fibre"), "spot": T("a spot of 0.2 mm in the middle")}, "beam")],
     "time": "axis", "axis": {"label": T("Light from the axis"), "unit": T("°"), "measurable": "theta"}, "stop": _ALL,
     "instruments": ["turntable", "meter_rel", "meter_abs", "tape"],
     "columns": [{"id": "th", "label": T("θ, °"), "from": "turntable"},
                 {"id": "P", "label": T("of that at 0°, %"), "from": "meter_rel"},
                 {"id": "Pa", "label": T("of the light sent, %"), "from": "meter_abs"},
                 {"id": "L", "label": T("L, m"), "from": "tape"},
                 {"id": "NA", "label": T("sin θ"), "expr": "sind(th)"},
                 {"id": "c", "label": T("100·cos θ"), "expr": "100 * cosd(th)"},
                 {"id": "dB", "label": T("light, dB"), "expr": "10 * ln(Pa / 100) / ln(10)"}],
     "plot": {"x": "L", "y": "dB", "fit": "line", "fits": ["line", "line0"]},
     "laws": [{"x": "L", "y": "dB", "model": "line", "quantity": "slope",
               "label": T("the light at 0° in dB against the length: its slope"), "unit": T("dB/m"),
               "reference": "loss"},
              {"x": "L", "y": "dB", "model": "line", "quantity": "intercept",
               "label": T("the light at 0° in dB for no length at all"), "unit": T("dB"), "reference": "ends"}],
     "overlays": ["lines"], "readouts": ["P_end", "P_sides"]},
]

_OOO = T("Russian federal programme, basic level, grades 7–9 (2025)")
_SOO = T("Russian federal programme, basic level, grades 10–11 (2025)")
WORKSHEET = {
    "frp": [
        {"system": "FRP-OOO-2025-base", "programme": _OOO, "grade": 9, "kind": "lab", "part": "refraction",
         "name": T("“Investigating how the angle of refraction of a light ray depends on the angle of incidence at the "
                   "air–glass boundary”")},
        {"system": "FRP-SOO-2025-base", "programme": _SOO, "grade": 11, "kind": "lab", "part": "index",
         "name": T("“Measuring the refractive index of glass”")},
        {"system": "FRP-SOO-2025-base", "programme": _SOO, "grade": 11, "kind": "demonstration", "part": "critical",
         "name": T("“Total internal reflection. A model of a light guide”")},
    ],
    "goal": T("Find the law of refraction, measure the refractive index in several ways and see how far each can be "
              "trusted, find where the refracted light vanishes and what a light guide keeps."),
    "bench": [
        T("An acrylic half-cylinder of 25 mm radius on a sheet with a printed scale of 1° divisions (its radius, 60 mm, "
          "is assumed), a red light 2 mm wide."),
        T("Blocks with parallel faces: acrylic, 30 mm, and crown glass, 50 mm; a sheet of paper, a pencil, a protractor, "
          "a ruler and a pair of compasses."),
        T("Half-cylinders of acrylic (radii 45 and 25 mm) and a cell of water (30 mm) on a disc; a ray box with a slit "
          "of 2 mm and a laser with a beam of 1 mm; two light meters."),
        T("A plastic fibre with a core of 0.98 mm and a numerical aperture of 0.5: pieces of 1, 2, 10 and 50 m; a light "
          "on a turntable and a light meter."),
    ],
    "procedure": [
        T("Part 1: set the light at 10°, 20°, … 80° on both sides of the normal and read the refracted light by its "
          "middle and by either edge; plot sin α against sin γ. Repeat with the light missing the centre and with the "
          "round side towards the light."),
        T("Part 2: for each block draw the outline and the rays at three angles or more; find n by the protractor, by "
          "the half-chords and by the shift. Repeat with an outline drawn wide and with the block turned or moved."),
        T("Part 3: say what you call gone — the last light you see, or the meter below 1 % — and find that angle on "
          "both sides of the normal, for each block and each light; compute n = 1/sin α."),
        T("Part 4: for each length turn the light until the meter falls to half; at 0° note the light of each piece and "
          "plot it in decibels against the length."),
    ],
    "record": [
        T("the table of each part with every reading and its error"),
        T("each plot with its fit: the model, the points used, the parameters with their errors"),
        T("the refractive index by each way, with its error, and which ways agree"),
        T("the critical angle on both sides of the normal and what you called gone"),
        T("your conclusion for each part: what the measurements show, and how the ways of measuring differ"),
    ],
    "record_rows": 14,
    "variants": [
        {"id": "round", "grade": 9, "label": T("The round side first"),
         "steps": ["refraction"], "values": {"refraction": {"set_way": "out"}},
         "text": {"goal": T("Do part 1 with the round side towards the light and compare the ratio of the sines with the "
                            "first one.")}},
        {"id": "crown", "grade": 11, "label": T("Crown glass"),
         "steps": ["index"], "values": {"index": {"set_material": "crown"}},
         "text": {"goal": T("Do part 2 with the crown glass block: which way gives n with the smallest error, and at "
                            "which angle?")}},
        {"id": "water", "grade": 11, "label": T("Water"),
         "steps": ["critical"], "values": {"critical": {"set_block": "water", "set_light": "laser"}},
         "text": {"goal": T("Do part 3 with the cell of water and the laser and compare n with the table's value for "
                            "water, 1.33.")}},
    ],
}


# --- the computed values of the laws ------------------------------------------------------------------------------------
def slope_error(n: float, alphas, sd: float, both: bool) -> float:
    """The standard error of the slope of sin α against sin γ (a line through zero, equal weights) when every angle of
    refraction — and with ``both`` every angle of incidence — is read with a standard deviation of ``sd`` degrees."""
    a = np.radians(np.asarray(alphas, float))
    x = np.sin(a) / n
    s = math.radians(sd)
    dy = s * np.cos(a) if both else 0.0 * a
    dx = s * np.sqrt(1.0 - x ** 2)
    return float(np.sqrt(np.sum(x ** 2 * (dy ** 2 + (n * dx) ** 2)))) / float(x @ x)


def _defaults(step_id, fixed, values):
    from .viz import SCHEMA  # noqa: PLC0415 - the schema's defaults under the step's set-up

    step = next(s for s in STEPS if s["id"] == step_id)
    p = {**SCHEMA.defaults(), **SCHEMA.presets[step["preset"]]["params"], **dict(fixed or {})}
    for c in step["controls"]:
        if "param" in c:
            p[c["param"]] = c["default"]
        else:
            at = (values or {}).get(c["id"], c["default"])  # the site gives a control's whole list: its default stands
            k = c["values"].index(c["default"] if isinstance(at, (list, tuple)) else at)
            p.update({name: v[k] for name, v in c["sets"].items()})
    for k, v in (values or {}).items():
        if k in p and not isinstance(v, (list, tuple)):
            p[k] = v
    return p


def lab_reference(step_id, fixed, values, reference=None):
    p = _defaults(step_id, fixed, values)
    tens = [10.0 * k for k in range(1, 9)]
    if step_id == "refraction" and reference == "n":
        n = K.BLOCKS[p["block"]].n(K.LASER)
        r = D.measure(p["block"], "into", "slit", tens, draw=False)
        k0 = D.slope(np.sin(np.radians(r["refr"]["mid"])), np.sin(np.radians(tens)))[0]
        return {"value": k0, "unit": "", "label": T("n by the light's middle, eight angles 10–80°"),
                "how": T("the engine's rays read without an error; the block's index at 635 nm is {n:.4f} (other "
                         "acrylics 1.485–1.493 at 589 nm). Read to ±0.5° (evenly spread) both angles give n to "
                         "±{a:.3f}; with a refracted ray drawn as in a maker's own examples, 1.5° off (root mean "
                         "square), ±{b:.3f}. Turned round, the block gives 1/n = {m:.4f}", n=n, m=1.0 / n,
                         a=slope_error(n, tens, EVEN / math.sqrt(3.0), True),
                         b=slope_error(n, tens, DRAWN, False)), "kind": "engine"}
    if step_id == "index" and reference == "n":
        n = {m: K.MEDIA[m].n(K.SODIUM) for m in G.THICK}
        r = G.paper_point(p["material"], [10.0 * k for k in range(2, 8)])
        k0 = D.slope(r["chord_out"], r["chord_in"])[0]
        return {"value": k0, "unit": "", "label": T("n by the half-chords, the outline true"),
                "how": T("the engine's rays read without an error, 589 nm: acrylic {a:.4f}, crown glass {c:.4f} (the "
                         "glass is not named by its maker: SCHOTT N-BK7 stands in). A ruler read to ±0.5 mm (evenly "
                         "spread) gives n to ±0.022 at 60° and ±0.112 at 10°; a protractor to ±0.5° ±0.011 at 60°, "
                         "with a drawing 1.6° off (root mean square) ±0.06", a=n["acrylic"], c=n["crown"]),
                "kind": "engine"}
    if step_id == "guide" and reference in ("loss", "ends"):
        L = [1.0, 2.0, 10.0, 50.0]
        dB = [10.0 * math.log10(F.straight(1e3 * x, 0.0, False)["out"]) for x in L]
        _k0, k, c = D.slope(L, dB)
        if reference == "loss":
            return {"value": k, "unit": T("dB/m"), "label": T("the loss per metre at 0°"),
                    "how": T("the engine's closed form for the straight fibre with the maker's limit of 200 dB/km at "
                             "650 nm. With ±5 % on every piece (assumed) two pieces of 1 and 2 m give it to ±307 "
                             "dB/km, 1 and 10 m to ±34, 1 and 50 m to ±6"), "kind": "closed form"}
        return {"value": c, "unit": T("dB"), "label": T("the light the two ends take"),
                "how": T("Fresnel's reflection at both ends of the fibre, {r:.1f} % together: with one length of 1 m "
                         "and the ends forgotten the loss is read {x:.0f} dB/km too large",
                         r=100.0 * (1.0 - 10.0 ** (0.1 * c)), x=-1e3 * c), "kind": "closed form"}
    raise ValueError(T("no law {ref} for the step {step}", ref=str(reference), step=step_id))
