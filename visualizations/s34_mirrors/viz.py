# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S34: mirrors — the law of reflection, plane and curved mirrors (school, FRP grades 9 and 11, AP 2 unit 13; design
``lfphys/sources/explore_AB4_2026-12-19_design.md`` §3.2, step W34).

Three benches in one world (``bench``; ``worlds.py``, RULES §10 «A different simulation per set-up»):

* **the optical disc** (``disc``; static) and its flash (``flash``; in time): a ray box's ray meets a plane mirror —
  front-surface aluminium, back-silvered glass or gold — at the disc's centre; the engine traces the light with the
  metal's complex reflectance, or the glass's two faces and the silver, and the disc's scale reads where each reflected
  ray crosses its rim (Explore «Law of reflection», Lab part 1, Watch «A flash in the mirrors»);
* **the mirror bench** (``mirror``; an axis screen over the screen's position): S36's backlit picture faces a plane, a
  concave or a convex mirror (a sphere or a paraboloid, R = 200 mm), turned by 0° or 10°; the screen slides along the
  reflected light and shows the image the engine's rays form there, with the card's own shadow (Explore «Image in a
  plane mirror» (its tab «Plane mirror»), «Concave and convex mirror» («Concave and convex»), Lab part 3);
* **the glass plate and the second candle** (``candle``; an axis screen over the second candle's place, FRP 9's lab):
  the two images in the plate's faces, the second candle seen through the plate and their parallax for an observer's
  two eyes (Lab part 2).

No law parameter (school, rule 4); every benches' set-up is a world parameter (a change is a new world).
"""

from __future__ import annotations

from lfphys.i18n import T
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from .engine import kit as K
from .worlds import (MEASURABLES_CANDLE, MEASURABLES_DISC, MEASURABLES_STRIP, CandleSimulation, DiscSimulation,
                     StripSimulation)

BENCHES = {"disc": T("the optical disc"), "flash": T("a flash on the optical disc"), "mirror": T("the mirror bench"),
           "candle": T("the glass plate and the second candle")}
SCREENS = {"card": T("a card 60 mm square"), "small": T("a card 10 mm square")}
STRIPS = {"bench": T("the bench's positions"), "fine": T("every half millimetre around the image")}
QUALITY = {"atlas": T("1152 rays per pixel and wavelength"),
           "coarse": T("512 rays per pixel and wavelength (no sharp image to resolve)")}

SCHEMA = Schema([
    Param("bench", T("The bench"), "select", "disc", options=list(BENCHES.items())),
    Param("mirror", T("Mirror"), "select", "al", options=list(K.MIRRORS.items()),
          help=T("Plane mirrors: front-surface aluminium (under a protective film), back-silvered soda-lime glass, "
                 "gold; curved mirrors of R = 200 mm at the vertex, aluminised: a concave and a convex sphere and a "
                 "concave paraboloid; the uncoated glass plate (the disc and the candle bench).")),
    Param("t_mm", T("Glass thickness"), "float", 4.0, unit=T("mm"), min=1.0, max=10.0,
          show_if={"mirror": ["silvered", "glass"]}),
    Param("alpha", T("Angle of incidence"), "float", 30.0, unit="°", min=0.0, max=85.0,
          show_if={"bench": ["disc", "flash"]}),
    Param("sweep", T("Every angle from 0° to 80°"), "bool", False, show_if={"bench": ["disc"]}),
    Param("d_mm", T("Picture from the mirror"), "float", 300.0, unit=T("mm"), min=40.0, max=10000.0,
          show_if={"bench": ["mirror"]},
          help=T("The distance of the picture's plane from the mirror's vertex (its pole), along the bench.")),
    Param("tilt", T("Mirror turned by"), "float", 0.0, unit="°", min=0.0, max=20.0, show_if={"bench": ["mirror"]},
          help=T("The mirror turned about the horizontal axis: the reflected light goes back beside the picture, "
                 "turned by twice this angle, and the screen stands in it.")),
    Param("iris_mm", T("Iris radius (0: none)"), "float", 0.0, unit=T("mm"), min=0.0, max=24.0,
          show_if={"bench": ["mirror"]}),
    Param("screen", T("Screen"), "select", "card", options=list(SCREENS.items()), show_if={"bench": ["mirror"]}),
    Param("strip", T("Screen positions"), "select", "bench", options=list(STRIPS.items()),
          show_if={"bench": ["mirror"]}),
    Param("quality", T("Rays"), "select", "atlas", options=list(QUALITY.items()), show_if={"bench": ["mirror"]}),
    Param("a_mm", T("Candle from the plate"), "float", 100.0, unit=T("mm"), min=50.0, max=200.0,
          show_if={"bench": ["candle"]}),
    Param("view_deg", T("The eye from the plate's normal"), "float", 15.0, unit="°", min=5.0, max=50.0,
          show_if={"bench": ["candle"]}),
], presets={
    "disc": {"label": T("The optical disc"), "params": {"bench": "disc", "mirror": "al", "alpha": 30.0}},
    "flash": {"label": T("A flash on the back-silvered mirror"),
              "params": {"bench": "flash", "mirror": "silvered", "t_mm": 4.0, "alpha": 45.0}},
    "plane": {"label": T("A plane mirror on the bench"),
              "params": {"bench": "mirror", "mirror": "al", "d_mm": 100.0, "tilt": 10.0, "quality": "coarse"}},
    "curved": {"label": T("A concave mirror on the bench"),
               "params": {"bench": "mirror", "mirror": "concave", "d_mm": 300.0, "tilt": 10.0}},
    "far": {"label": T("A far picture: the focal length"),
            "params": {"bench": "mirror", "mirror": "concave", "d_mm": 3000.0, "tilt": 0.0, "screen": "small",
                       "strip": "fine"}},
    "candle": {"label": T("The glass plate and the second candle"),
               "params": {"bench": "candle", "mirror": "glass", "t_mm": 4.0, "a_mm": 100.0, "view_deg": 15.0}},
})
MEASURABLES = MEASURABLES_STRIP + MEASURABLES_DISC + MEASURABLES_CANDLE


class Simulation(BaseSimulation):
    """The world's simulation: the one of the set-up's bench (``worlds``)."""

    def __new__(cls, params=None, seed=1, emit=None):
        if cls is Simulation and isinstance(params, dict):
            return _kind(params)(params, seed, emit)
        return super().__new__(cls)

    @classmethod
    def lab_reference(cls, step_id, fixed, values, reference=None):
        from .lab import lab_reference  # noqa: PLC0415
        return lab_reference(step_id, fixed, values, reference)

    @classmethod
    def check_params(cls, params):
        return _kind(params).check_params(params)

    @classmethod
    def estimate_bytes(cls, params):
        return _kind(params).estimate_bytes(params)


def _kind(params):
    b = (params or {}).get("bench", "disc")
    return {"disc": DiscSimulation, "flash": DiscSimulation, "candle": CandleSimulation}.get(b, StripSimulation)


# --- the screens ------------------------------------------------------------------------------------------------------
_DISC_MIRRORS = ["al", "silvered", "gold"]
_DISC_KIND = {"id": "kind", "label": T("Mirror"), "values": _DISC_MIRRORS,
              "labels": [K.MIRRORS[k] for k in _DISC_MIRRORS], "sets": {"mirror": _DISC_MIRRORS}, "default": "al"}
_ALPHAS = [float(a) for a in range(0, 81, 10)]
_PLANE_IDS = ["al", "s2", "s4", "s6"]
_PLANE_KIND = {"id": "plane", "label": T("Mirror"), "values": _PLANE_IDS,
               "labels": [K.MIRRORS["al"], T("back-silvered, 2 mm glass"), T("back-silvered, 4 mm glass"),
                          T("back-silvered, 6 mm glass")],
               "sets": {"mirror": ["al", "silvered", "silvered", "silvered"], "t_mm": [4.0, 2.0, 4.0, 6.0]},
               "default": "al"}
_CURVED_IDS = ["concave", "parabolic", "convex"]
_CURVED_KIND = {"id": "curve", "label": T("Mirror"), "values": _CURVED_IDS,
                "labels": [K.MIRRORS[k] for k in _CURVED_IDS], "sets": {"mirror": _CURVED_IDS},
                "default": "concave"}
# Explore «Concave and convex»: the picture at five distances with the mirror turned by 10°, and once straight (review
# AB4-S34 F-3: straight, the 60 mm card stands across all the light going to the 50.8 mm mirror at every position and
# every distance of the picture — one straight point per mirror shows it; the other fourteen were the same black strip)
_CURVED_D = [60.0, 150.0, 200.0, 300.0, 500.0]
_CURVED_SETUP = {"id": "setup", "label": T("Picture from the mirror"),
                 "values": ["d60", "d150", "d200", "d300", "d500", "straight"],
                 "labels": [T("{d:g} mm, the mirror turned by 10°", d=d) for d in _CURVED_D]
                 + [T("300 mm, the mirror straight")],
                 "sets": {"d_mm": _CURVED_D + [300.0], "tilt": [10.0] * len(_CURVED_D) + [0.0]},
                 "default": "d300"}
_AXIS = {"label": T("Screen"), "unit": T("mm"), "measurable": "screen_s"}
_QUANT = {"plane.img": "rgb6", "header.picture": "rgb6"}
_FLASH_SPEED = 3e-11  # world seconds per played second
#: the flash's captions' numbers: the run's (``flash_delay_ps``, the recording's tree; tests/test_s34_mirrors.py)
FLASH = {"front_pct": 5.4, "sep_mm": 2.96, "delay_ps": 37.0}


def flash_delay_ps(alpha: float = 45.0, t: float = 4.0) -> float:
    """How much later the silver's ray passes a plane normal to the reflected rays than the front face's ray (ps): the
    middle ray's two outgoing segments' group paths at their starts, less their starts' distance along the rays, over
    c (the engine's trace of the flash's set-up at 560 nm)."""
    import numpy as np  # noqa: PLC0415

    from .engine import disc as DS  # noqa: PLC0415

    tr = DS.trace("silvered", alpha, t)["tree"]
    sel = tr["origin"] == 1  # the slit's middle ray
    out = [(k, int(tr["mirror"][k]), int(tr["partial"][k])) for k in np.flatnonzero(sel)
           if tr["p1"][k][1] < tr["p0"][k][1] and tr["p0"][k][1] <= 1e-9]  # leaving the glass's front face
    kf = next(k for k, m, p in out if m == 0 and p == 1)
    ks = next(k for k, m, p in out if m == 1 and p == 0)
    u = tr["p1"][kf] - tr["p0"][kf]
    u = u / np.linalg.norm(u)
    dg = float(tr["gp0"][ks] - tr["gp0"][kf] - (tr["p0"][ks] - tr["p0"][kf]) @ u)
    return dg / 299_792_458_000.0 * 1e12

# --- Lab work «Mirrors» (design §3.2): a bench, nothing hidden, no grading --------------------------------------------
# The texts of STEPS and WORKSHEET and their translations are Site Materials: CC BY-NC-SA 4.0 (LICENSE.md §1 item 8,
# §9); the code around them LicenseRef-lfphys-Research-1.0.
INSTRUMENTS = {
    "disc_in": {"kind": "readout", "label": T("Disc's scale: the incident ray"), "unit": "°", "division": 1,
                "error": 0.5, "reads": "alpha_in",
                "error_note": T("half a division: where the ray's middle crosses the rim")},
    "disc_out": {"kind": "readout", "label": T("Disc's scale: the reflected ray's middle"), "unit": "°",
                 "division": 1, "error": 0.5, "reads": "refl",
                 "error_note": T("half a division; a back-silvered mirror: the ray from the silver")},
    "disc_edge": {"kind": "readout", "label": T("Disc's scale: the reflected ray's edge"), "unit": "°", "division": 1,
                  "error": 0.5, "reads": "refl_edge",
                  "error_note": T("the edge of the ray nearer the normal, where it crosses the rim")},
    "disc_face": {"kind": "readout", "label": T("Disc's scale: the reflected ray from the mirror's face"), "unit": "°",
                  "division": 1, "error": 0.5, "reads": "refl_face",
                  "error_note": T("the angle between the reflected ray and the mirror's face, counted on the scale")},
    "disc_faint": {"kind": "readout", "label": T("Disc's scale: the ray from the glass's front face"), "unit": "°",
                   "division": 1, "error": 0.5, "reads": "faint"},
    "meter": {"kind": "readout", "label": T("Light meter in the reflected ray"), "unit": "%", "division": 0.1,
              "reads": "P_main",
              "error_note": T("a photometer set to 100 % in the incident ray; the last digit; a back-silvered mirror: "
                              "the ray from the silver")},
    "meter_faint": {"kind": "readout", "label": T("Light meter in the ray from the glass's front face"), "unit": "%",
                    "division": 0.1, "reads": "P_faint",
                    "error_note": T("a photometer set to 100 % in the incident ray; the last digit")},
    "gap": {"kind": "readout", "label": T("Ruler: the distance between the two reflected rays"), "unit": "mm",
            "division": 0.5, "error": 0.25, "reads": "sep",
            "error_note": T("measured across the rays on the disc, half a division")},
    "ruler_b": {"kind": "readout", "label": T("Ruler: the second candle from the plate's front face"), "unit": "mm",
                "division": 1, "error": 0.5, "reads": "b"},
    "ruler_a": {"kind": "readout", "label": T("Ruler: the candle from the plate's front face"), "unit": "mm",
                "division": 1, "error": 0.5, "reads": "a"},
    "caliper": {"kind": "readout", "label": T("Caliper: the plate's thickness"), "unit": "mm", "division": 0.1,
                "error": 0.05, "reads": "t_plate"},
    "par1": {"kind": "readout", "label": T("Parallax seen moving the head: the brighter image"), "unit": "′",
             "division": 0.1, "error": 1.0, "reads": "par_front",
             "error_note": T("the eye notices about 1′ (an assumption of the bench): + when the image moves to the "
                             "right of the second candle as the head moves to the right")},
    "par2": {"kind": "readout", "label": T("Parallax seen moving the head: the fainter image"), "unit": "′",
             "division": 0.1, "error": 1.0, "reads": "par_back",
             "error_note": T("the eye notices about 1′ (an assumption of the bench)")},
    "picture_scale": {"kind": "readout", "label": T("Bench scale: the picture"), "unit": "mm", "division": 1,
                      "error": 0.5, "reads": "control:d_mm",
                      "error_note": T("the picture's distance from the mirror holder's mark, the mirror's pole")},
    "bench_scale": {"kind": "readout", "label": T("Bench scale: the screen"), "unit": "mm", "division": 0.5,
                    "error": 0.25, "reads": "screen_s",
                    "error_note": T("the screen's distance from the mirror's pole along the reflected light, half a "
                                    "division")},
    "blur_x": {"kind": "readout", "label": T("Computed by the bench: the spot's RMS width across"), "unit": "mm",
               "division": 0.001, "error": 0.001, "reads": "blur_x",
               "error_note": T("not an instrument a student has: the bench's own value, the RMS of the white light's "
                               "spot of the picture's centre on the screen, from the exact rays; on a real bench one "
                               "judges the sharpness on the card")},
    "blur_y": {"kind": "readout", "label": T("Computed by the bench: the spot's RMS width along"), "unit": "mm",
               "division": 0.001, "error": 0.001, "reads": "blur_y",
               "error_note": T("not an instrument a student has: the bench's own value, the RMS of the white light's "
                               "spot of the picture's centre on the screen, from the exact rays; on a real bench one "
                               "judges the sharpness on the card")},
}
STEPS = [
    {"id": "angle", "title": T("The angle of reflection"),
     "goal": T("Send the ray at 0°, 10°, … 80° to each mirror, read the reflected ray on the disc's scale and plot "
               "the angle of reflection against the angle of incidence."),
     "hint": T("the scale counts from the normal; a ray is 2 mm wide; a back-silvered mirror reflects more than one "
               "ray"),
     "preset": "disc", "fixed": {"sweep": True, "t_mm": 4.0},
     "controls": [_DISC_KIND],
     "time": "axis", "axis": {"label": T("Angle of incidence"), "unit": T("°"), "measurable": "alpha_in"},
     "stop": {"frames": "all"},
     "instruments": ["disc_in", "disc_out", "disc_edge", "disc_face", "meter"],
     "columns": [{"id": "a", "label": T("α, °"), "from": "disc_in"},
                 {"id": "b", "label": T("β, °"), "from": "disc_out"},
                 {"id": "be", "label": T("β by the edge, °"), "from": "disc_edge"},
                 {"id": "bf", "label": T("β′ from the face, °"), "from": "disc_face"},
                 {"id": "P", "label": T("light, %"), "from": "meter"}],
     "plot": {"x": "a", "y": "b", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "a", "y": "b", "model": "line0", "quantity": "slope", "label": T("the slope of β against α"),
               "unit": "", "reference": "one"}],
     "readouts": ["refl", "P_main"]},
    {"id": "double", "title": T("Two rays from a back-silvered mirror"),
     "goal": T("With the back-silvered mirrors of 2, 4 and 6 mm glass, read both reflected rays on the scale, their "
               "light and the distance between them, plot the distance against the angle of incidence and find the "
               "angle at which the two rays are farthest apart."),
     "hint": T("one ray comes from the glass's front face, the other from the silver behind it: which is the brighter "
               "depends on the angle"),
     "preset": "disc", "fixed": {"mirror": "silvered", "sweep": True},
     "controls": [{"param": "t_mm", "values": [2.0, 4.0, 6.0], "default": 4.0, "label": T("Glass thickness"),
                   "unit": T("mm")}],
     "time": "axis", "axis": {"label": T("Angle of incidence"), "unit": T("°"), "measurable": "alpha_in"},
     "stop": {"frames": "all"},
     "instruments": ["disc_in", "disc_out", "disc_faint", "meter", "meter_faint", "gap"],
     "columns": [{"id": "a", "label": T("α, °"), "from": "disc_in"},
                 {"id": "b1", "label": T("β silver, °"), "from": "disc_out"},
                 {"id": "b2", "label": T("β front face, °"), "from": "disc_faint"},
                 {"id": "P1", "label": T("silver, %"), "from": "meter"},
                 {"id": "P2", "label": T("front face, %"), "from": "meter_faint"},
                 {"id": "s", "label": T("gap, mm"), "from": "gap"}],
     "plot": {"x": "a", "y": "s", "fit": "quadratic", "fits": ["quadratic", "line"]},
     "laws": [{"x": "a", "y": "s", "model": "quadratic", "quantity": "vertex",
               "label": T("the angle of the widest gap (the parabola's vertex)"), "unit": "°",
               "reference": "a_widest"}],
     "readouts": ["refl", "faint", "sep"]},
    {"id": "plate", "title": T("The image in a glass plate"),
     "goal": T("Put the second candle behind the plate where the flame's image seems to stand on it: move it until "
               "the image and the candle do not move against each other as you move your head. Read the distances "
               "of both candles from the plate."),
     "hint": T("the plate has two faces and gives two images; is the distance read from the front face, from the "
               "middle or from the back of the glass?"),
     "preset": "candle", "fixed": {},
     "controls": [{"param": "t_mm", "values": [2.0, 4.0, 6.0], "default": 4.0, "label": T("Plate's thickness"),
                   "unit": T("mm")},
                  {"param": "view_deg", "values": [15.0, 30.0], "default": 15.0,
                   "label": T("The eye from the plate's normal"), "unit": "°"}],
     "time": "axis", "axis": {"label": T("Second candle"), "unit": T("mm"), "measurable": "b"},
     "stop": {"frames": "all"},
     "instruments": ["ruler_a", "ruler_b", "caliper", "par1", "par2"],
     "columns": [{"id": "a", "label": T("a, mm"), "from": "ruler_a"},
                 {"id": "b", "label": T("b, mm"), "from": "ruler_b"},
                 {"id": "t", "label": T("t, mm"), "from": "caliper"},
                 {"id": "p1", "label": T("parallax, bright, ′"), "from": "par1"},
                 {"id": "p2", "label": T("parallax, faint, ′"), "from": "par2"},
                 {"id": "bm", "label": T("b from the middle, mm"), "expr": "b - t / 2"}],
     "plot": {"x": "p1", "y": "b", "fit": "line", "fits": ["line"]},
     "laws": [{"x": "p1", "y": "b", "model": "line", "quantity": "intercept",
               "label": T("b without parallax, the brighter image"), "unit": T("mm"), "reference": "b0_front"},
              {"x": "p2", "y": "b", "model": "line", "quantity": "intercept",
               "label": T("b without parallax, the fainter image"), "unit": T("mm"), "reference": "b0_back"}],
     "readouts": ["b", "par_front", "par_back"]},
    {"id": "focal", "title": T("The focal length of a concave mirror"),
     "goal": T("Put the picture 1, 3 and 5 m from the concave mirror, find where the small screen shows the sharpest "
               "image and take its distance as the focal length; compute f by the mirror formula from the same "
               "readings. Do it with the mirror's full face and with the iris, with the mirror straight and turned "
               "by 10°."),
     "hint": T("a far picture is not infinitely far; a sphere's edge focuses nearer than its middle; a turned mirror "
               "makes the lines across sharp at one place and the lines along at another"),
     "preset": "far", "fixed": {"strip": "fine", "screen": "small"},
     "controls": [{"param": "d_mm", "values": [1000.0, 3000.0, 5000.0], "default": 3000.0,
                   "label": T("Picture from the mirror"), "unit": T("mm")},
                  {"param": "iris_mm", "values": [0.0, 12.7], "default": 0.0, "label": T("Iris radius (0: none)"),
                   "unit": T("mm")},
                  {"param": "tilt", "values": [0.0, 10.0], "default": 0.0, "label": T("Mirror turned by"),
                   "unit": "°"}],
     "time": "axis", "axis": _AXIS, "stop": {"frames": "all"}, "quantize": _QUANT,
     "instruments": ["picture_scale", "bench_scale", "blur_x", "blur_y"],
     "columns": [{"id": "d", "label": T("d, mm"), "from": "picture_scale"},
                 {"id": "s", "label": T("d′, mm"), "from": "bench_scale"},
                 {"id": "bx", "label": T("blur across, mm"), "from": "blur_x"},
                 {"id": "by", "label": T("blur along, mm"), "from": "blur_y"},
                 {"id": "inv_d", "label": T("1/d, 1/mm"), "of": "d", "op": "inverse"},
                 {"id": "f1", "label": T("f₁ = d′, mm"), "expr": "s"},
                 {"id": "f2", "label": T("f₂ = d·d′/(d + d′), mm"), "expr": "d * s / (d + s)"}],
     "plot": {"x": "inv_d", "y": "f1", "fit": "line", "fits": ["line", "line0"]},
     "laws": [{"x": "inv_d", "y": "f1", "model": "line", "quantity": "intercept",
               "label": T("f₁ for an infinitely far picture"), "unit": T("mm"), "reference": "f_far"}],
     "readouts": ["screen_s", "blur_x", "blur_y"]},
]
WORKSHEET = {
    "frp": [
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 9, "kind": "lab", "part": "angle",
         "name": T("“Investigating how the angle of reflection of a light ray depends on the angle of incidence”")},
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 9, "kind": "lab", "part": "plate",
         "name": T("“Studying the characteristics of the image of an object in a plane mirror”")},
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 9, "kind": "demonstration", "part": "focal",
         "name": T("“Obtaining images in plane, concave and convex mirrors”")},
    ],
    "goal": T("Find how light is reflected by plane mirrors, where a plane mirror's image stands, and where a concave "
              "mirror focuses light."),
    "bench": [
        T("An optical disc with a scale of 1° divisions, a ray box with a 2 mm slit and three plane mirrors at the "
          "disc's centre: front-surface aluminium, back-silvered glass of 2, 4 or 6 mm, and gold."),
        T("An upright glass plate (2, 4 or 6 mm) with a burning candle 100 mm before it and a second, unlit candle "
          "behind it on a ruler."),
        T("A concave mirror of R = 200 mm, 50.8 mm across, aluminised, on an optical bench with a backlit picture "
          "(a white «F» 24 mm high, coloured squares and gratings, 40 × 40 mm) 1, 3 or 5 m away, a small screen "
          "(a 10 mm card) and an iris of 12.7 mm radius."),
    ],
    "procedure": [
        T("Part 1a: for each mirror send the ray at 0°, 10°, … 80°; read the incident and the reflected ray on the "
          "scale (by their middles), then by the reflected ray's edge and from the mirror's face; plot β against α."),
        T("Part 1b: with the back-silvered mirrors read both reflected rays — the one from the glass's front face and "
          "the one from the silver — their light and the distance between them; plot the distance against α for each "
          "thickness."),
        T("Part 2: for each plate and both directions of view, move the second candle until neither image moves "
          "against it as you move your head; read a and b and plot b against the parallax for each image."),
        T("Part 3: for each distance of the picture find the sharpest image, read d and d′, compute f₁ = d′ and "
          "f₂ = d·d′/(d + d′), and plot f₁ against 1/d; repeat with the iris and with the mirror turned by 10°, "
          "reading where the lines across and the lines along are sharpest."),
    ],
    "record": [
        T("the table of each part with every reading and its error"),
        T("each plot with its fit: the model, the points used, the parameters with their errors"),
        T("the image's distance behind the plate compared with the candle's, for each plate and view"),
        T("the focal length of the concave mirror with its error, and how the iris and the turn change it"),
        T("your conclusion for each part: what the measurements show, and how the ways of reading them differ"),
    ],
    "record_rows": 12,
    "variants": [
        {"id": "gold", "grade": 9, "label": T("The gold mirror"),
         "steps": ["angle"], "values": {"angle": {"kind": "gold"}},
         "text": {"goal": T("Do part 1a with the gold mirror and compare its reflected light and colour with the "
                            "aluminium mirror's.")}},
        {"id": "thick", "grade": 9, "label": T("A thick plate"),
         "steps": ["plate"], "values": {"plate": {"t_mm": 6.0}},
         "text": {"goal": T("Do part 2 with the 6 mm plate, looking at 15° and at 30°, and compare where the second "
                            "candle stands without parallax.")}},
        {"id": "grade11", "grade": 11, "label": T("Grade 11: the focal length with an iris"),
         "steps": ["focal"], "values": {"focal": {"iris_mm": 12.7}},
         "text": {"goal": T("Do part 3 with the iris and compare the focal length with the full mirror's.")}},
    ],
}

VIZ = {
    "id": "s34_mirrors",
    "title": T("Mirrors: the law of reflection, plane and curved mirrors"),
    "summary": T("A ray on an optical disc, a picture before plane, concave and convex mirrors, a glass plate and a "
                 "second candle: the reflected light computed by exact rays on real metal and glass — its angle, its "
                 "brightness and colour, the double image of a back-silvered mirror, where the images form and how "
                 "sharp they are — with the law of reflection and the mirror formula beside it."),
    "purpose": T("The school's mirror benches, computed: read the law of reflection on the disc, find a plane "
                 "mirror's image behind it, and see where a concave mirror focuses and why the formula holds only "
                 "nearly."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "school",
    "section": "optics",
    "ui": "school",
    "teaser": T("A ray on a mirror, a candle in a glass plate and a picture before a concave mirror: the reflected "
                "light computed, its angle, its brightness and its images."),
    "curriculum": [{"system": "FRP-OOO-2025-base", "grade": 9}, {"system": "FRP-SOO-2025-base", "grade": 11},
                   {"system": "AP2", "unit": 13}],
    "related": ["S37", "S38", "s37_dispersion", "s38_wave_optics", "s36_lenses", "s35_refraction"],
    "recordings": [
        {"id": "flash", "preset": "flash", "seconds": 28, "fps": 20, "speed": _FLASH_SPEED, "seed": 1,
         "poster": 26.0,
         "captions": [
             {"at": 0.0, "text": T("The ray box flashes: a short pulse of light runs along the ray towards the mirror "
                                   "at the disc's centre."), "hold": 2.5},
             {"at": 11.5, "text": T("The glass's front face reflects {p:.1f} % at once; the rest enters the glass, "
                                    "slower there.", p=FLASH["front_pct"])},
             {"at": 14.0, "text": T("The silver behind the glass reflects the main ray: it leaves {d:.2f} mm beside "
                                    "the first and {ps:.0f} ps later.", d=FLASH["sep_mm"], ps=FLASH["delay_ps"])},
             {"at": 18.0, "text": T("Inside the glass the light is reflected again and again: fainter rays, each "
                                    "farther aside. Every ray leaves at the angle the light came in.")}],
         "quantize": {}},
    ],
    "screens": [
        {"id": "watch", "kind": "watch", "recording": "flash"},
        {"id": "disc", "kind": "explore", "label": T("Law of reflection"), "preset": "disc", "fixed": {},
         "controls": [_DISC_KIND,
                      {"param": "alpha", "values": _ALPHAS, "default": 30.0, "label": T("Angle of incidence"),
                       "unit": "°"}],
         "acts": "now", "time": "none", "frame_dt": 1.0, "stop": {"world_s": 1.0}, "overlays": ["rays"], "traces": 0,
         "readouts": ["refl", "P_main", "faint", "P_faint", "sep"]},
        {"id": "plane", "kind": "explore", "label": T("Plane mirror"), "preset": "plane", "fixed": {},
         "controls": [_PLANE_KIND,
                      {"param": "d_mm", "values": [50.0, 100.0, 200.0], "default": 100.0,
                       "label": T("Picture from the mirror"), "unit": T("mm")}],
         "time": "axis", "axis": _AXIS, "stop": {"frames": "all"}, "quantize": _QUANT,
         "overlays": ["rays", "images"], "traces": 0,
         "readouts": ["screen_s", "light", "s_t", "s_front", "sep2"]},
        {"id": "curved", "kind": "explore", "label": T("Concave and convex"), "preset": "curved", "fixed": {},
         "controls": [_CURVED_KIND, _CURVED_SETUP],
         "time": "axis", "axis": _AXIS, "stop": {"frames": "all"}, "quantize": _QUANT,
         "overlays": ["rays", "images"], "traces": 0,
         "readouts": ["screen_s", "light", "blur", "s_best", "s_t"]},
        {"id": "lab", "kind": "lab", "instruments": INSTRUMENTS, "steps": STEPS, "worksheet": WORKSHEET},
    ],
}
