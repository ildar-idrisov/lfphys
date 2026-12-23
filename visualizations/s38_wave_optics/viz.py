# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S38: interference, diffraction and polarisation of light (school, FRP grades 9 and 11; AB4 design
``lfphys/sources/explore_AB4_2026-12-19_design.md`` §3.4 with its notes after the implementation, step W38).

What the run computes (README.md of this folder has the model in full; ``engine/kit.py`` names the parts,
``engine/optics.py`` computes on the engine, ``engine/worlds.py`` runs the benches):

* a laser (LD's He-Ne 471 830 or diode 471 791) through LD's slit diaphragms 469 85 and 469 86 onto a screen: the
  beam's Gaussian field in the slits propagated by the exact angular spectrum, checked by the Rayleigh–Sommerfeld
  integral; the fringes an eye counts;
* a laser or the lamp through LD's ruled grating 469 98 or model gratings of 100, 300 and 600 lines/mm (aluminium lines,
  a sinusoidal or a lamellar relief): the orders by the rigorous coupled-wave analysis, s and p, through the plate's back
  face onto a screen 1.20 m wide; the thin-grating theory beside them;
* a soap film (water by IAPWS) in daylight or the lamp's light: the reflected spectrum and colour at every thickness;
* polariser sheets (ideal, or Knight Optical's HN38 type with its printed k₁, k₂), the light straight into an
  analyser, and the light reflected by a glass plate at Brewster's angle (for 550 nm) or at 50°, read by a light meter
  behind a turning analyser.

The screens: Watch (``turning``: the analyser turns, stops crossed, a third sheet goes in), Explore «Slits» (static),
«Gratings» (static), «Soap film» (an axis over the thickness), «Polarisers» (an axis over the analyser's angle), and
Lab work in three parts, nothing hidden and nothing judged, with a task sheet the teacher may change. No law parameter
(school).
"""

from __future__ import annotations

import math

from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from lfphys.i18n import T

from .engine import kit
from .engine import optics as O
from .engine.worlds import SETUP_TEXT, FilmWorld, GratingWorld, PolarWorld, SlitsWorld, TurningWorld

WORLDS = {"slits": SlitsWorld, "grating": GratingWorld, "film": FilmWorld, "polar": PolarWorld,
          "turning": TurningWorld}

SCHEMA = Schema([
    Param("bench", T("Bench"), "select", "slits",
          options=[("slits", T("a laser and slits")), ("grating", T("a diffraction grating")),
                   ("film", T("a soap film")), ("polar", T("polarisers")),
                   ("turning", T("the analyser turning (in time)"))]),
    Param("laser", T("Laser"), "select", "diode", options=list(kit.LASER_TEXT.items()), show_if={"bench": ["slits"]},
          help=T("LD's He-Ne laser 471 830 (632.8 nm, a beam 0.48 mm across) or diode laser 471 791 (635 nm, 2 mm).")),
    Param("diaphragm", T("Diaphragm"), "select", "d85_050", options=list(kit.DIAPHRAGM_TEXT.items()),
          show_if={"bench": ["slits"]},
          help=T("LD's photographic diaphragms: 469 85 with four double slits, 469 86 with 2, 3, 4, 5 and 40 slits; "
                 "every slit 0.20 mm wide.")),
    Param("L_m", T("Screen's distance"), "float", 1.0, unit=T("m"), min=0.3, max=3.0,
          show_if={"bench": ["slits", "grating"]},
          help=T("From the diaphragm or from the grating's grooved face to the screen.")),
    Param("positions", T("The screen"), "select", "one",
          options=[("one", T("at one distance")), ("steps", T("moved along the bench in steps"))],
          show_if={"bench": ["slits", "grating"]},
          help=T("In Lab work the screen is moved along the bench: 1.0–2.0 m behind the slits, 0.5–1.0 m behind a "
                 "grating.")),
    Param("grating", T("Grating"), "select", "g300", options=list(kit.GRATING_TEXT.items()),
          show_if={"bench": ["grating"]}),
    Param("profile", T("Grating's profile"), "select", "lines", options=list(kit.PROFILE_TEXT.items()),
          show_if={"bench": ["grating"]},
          help=T("No maker prints a grating's profile: these are model profiles. LD 469 98 is drawn as lines.")),
    Param("light", T("Light"), "select", "he_ne",
          options=[("he_ne", kit.LASER_TEXT["he_ne"]), ("diode", kit.LASER_TEXT["diode"]),
                   ("lamp", T("the lamp (2856 K) through a slit"))], show_if={"bench": ["grating"]}),
    Param("diode_nm", T("This diode's actual wavelength"), "float", 635.0, unit="nm", min=625.0, max=645.0,
          show_if={"bench": ["grating"]},
          help=T("LD prints 635 nm without a tolerance; a laser diode lases a few nanometres from its nominal "
                 "wavelength (an assumption of ±5 nm).")),
    Param("film_light", T("Light on the film"), "select", "daylight",
          options=[("daylight", T("daylight (6504 K)")), ("lamp", T("the lamp (2856 K)"))],
          show_if={"bench": ["film"]}),
    Param("film_angle", T("Seen at"), "float", 0.0, unit="°", min=0.0, max=60.0, show_if={"bench": ["film"]},
          help=T("The angle between the line of sight and the film's normal.")),
    Param("setup", T("Set-up"), "select", "two", options=list(SETUP_TEXT.items()), show_if={"bench": ["polar"]}),
    Param("sheet", T("Sheets"), "select", "hn38", options=[("ideal", T("ideal sheets")),
                                                            ("hn38", T("real sheets (HN38 type)"))],
          show_if={"bench": ["polar", "turning"]}),
    Param("plight", T("Light"), "select", "lamp", options=[("laser", T("the diode laser (100 : 1, vertical)")),
                                                            ("lamp", T("the lamp (2856 K)"))],
          show_if={"bench": ["polar"]}),
], presets={
    "slits": {"label": T("The diode laser through two slits 0.50 mm apart, screen at 1 m"),
              "params": {"bench": "slits", "laser": "diode", "diaphragm": "d85_050", "L_m": 1.0}},
    "grating": {"label": T("A He-Ne laser through 300 lines/mm, screen at 1 m"),
                "params": {"bench": "grating", "grating": "g300", "profile": "lines", "light": "he_ne", "L_m": 1.0}},
    "film": {"label": T("A soap film in daylight"), "params": {"bench": "film", "film_light": "daylight",
                                                                "film_angle": 0.0}},
    "polar": {"label": T("A polariser and an analyser in the lamp's light"),
              "params": {"bench": "polar", "setup": "two", "sheet": "hn38", "plight": "lamp"}},
    "turning": {"label": T("The analyser turns behind a polariser; then a third sheet"),
                "params": {"bench": "turning", "sheet": "hn38"}},
    "lab_lambda": {"label": T("The wavelength of a laser"),
                   "params": {"bench": "grating", "grating": "g300", "profile": "sine", "light": "he_ne",
                              "positions": "steps"}},
    "lab_young": {"label": T("Young's slits"),
                  "params": {"bench": "slits", "laser": "diode", "diaphragm": "d85_050", "positions": "steps"}},
})


class Simulation(BaseSimulation):
    """Dispatches to the bench's world (RULES.md §10, «A different simulation per set-up»)."""
    default_speed = 1.0

    def __new__(cls, params=None, seed=1, emit=None):
        if cls is Simulation and isinstance(params, dict):
            return WORLDS[params.get("bench", "slits")](params, seed, emit)
        return super().__new__(cls)

    @classmethod
    def check_params(cls, params):
        return None

    @classmethod
    def lab_reference(cls, step_id, fixed, values, reference=None):
        """The world's computed values for the lab steps' laws (the drawer's «Computed for this bench»)."""
        return lab_reference(step_id, fixed, values, reference)


def lab_reference(step_id, fixed, values, reference=None):
    if step_id == "lambda" and reference and reference.startswith("lam_"):
        key = reference[4:]
        lam = kit.LASERS["he_ne"]["lam"] * 1e9 if key == "he_ne" else float(key)
        what = kit.LASER_TEXT["he_ne"] if key == "he_ne" else T("the diode unit lasing at {l:.0f} nm", l=lam)
        r = O.grating_orders("g600", "sine", lam)
        o1 = next(o for o in r["orders"] if o["m"] == 1)
        small = 100.0 * (math.tan(o1["th"]) / math.sin(o1["th"]) - 1.0)
        return {"value": lam / 1000.0, "unit": T("µm"), "label": T("slope of sin θ against 1/d: λ of {w}", w=what),
                "how": T("the grating equation d·sin θ = mλ at normal incidence, m = 1: the slope of sin θ against "
                         "1/d is λ = {l:.2f} nm; x/L in place of sin θ makes it {s:.2f} % larger at 600 lines/mm "
                         "(θ = {t:.2f}°)", l=lam, s=small, t=math.degrees(o1["th"])),
                "kind": "closed form"}
    if step_id == "young" and reference and reference.startswith("young_"):
        laser = reference[6:]
        lam = kit.LASERS[laser]["lam"]
        return {"value": lam * 1e6, "unit": T("µm"),
                "label": T("slope of w/L against 1/g: λ of the {l}", l=kit.LASER_SHORT[laser]),
                "how": T("Young's fringe spacing w = λL/g of two narrow slits in the far field: w/L in mrad against 1/g "
                         "in 1/mm has the slope λ = {lam:.1f} nm; the computed maxima lie a few per cent from it where "
                         "one slit's pattern pulls them, and a missing fringe miscounted moves w", lam=lam * 1e9),
                "kind": "closed form"}
    raise ValueError(T("no law {ref} for the step {step}", ref=str(reference), step=step_id))


# --- the screens ------------------------------------------------------------------------------------------------------
def _sel(cid, label, values, labels, sets, default):
    return {"id": cid, "label": label, "values": [str(v) for v in values], "labels": labels, "sets": sets,
            "default": str(default)}


_DIA = _sel("dia", T("Diaphragm"), list(kit.DIAPHRAGM_IDS), [kit.DIAPHRAGM_TEXT[k] for k in kit.DIAPHRAGM_IDS],
            {"diaphragm": list(kit.DIAPHRAGM_IDS)}, "d85_050")
_LASER = _sel("las", T("Laser"), ["diode", "he_ne"], [kit.LASER_TEXT["diode"], kit.LASER_TEXT["he_ne"]],
              {"laser": ["diode", "he_ne"]}, "diode")
_GRAT = _sel("gr", T("Grating"), list(kit.GRATING_IDS), [kit.GRATING_TEXT[k] for k in kit.GRATING_IDS],
             {"grating": list(kit.GRATING_IDS)}, "g300")
_PROF = _sel("pr", T("Grating's profile"), ["lines", "sine", "steps"], [kit.PROFILE_TEXT[k] for k in ("lines", "sine",
                                                                                                    "steps")],
             {"profile": ["lines", "sine", "steps"]}, "lines")
_LIGHT = _sel("li", T("Light"), ["he_ne", "diode", "lamp"],
              [kit.LASER_TEXT["he_ne"], kit.LASER_TEXT["diode"], T("the lamp (2856 K) through a slit")],
              {"light": ["he_ne", "diode", "lamp"]}, "he_ne")
_FILM_LIGHT = _sel("fl", T("Light on the film"), ["daylight", "lamp"], [T("daylight (6504 K)"), T("the lamp (2856 K)")],
                   {"film_light": ["daylight", "lamp"]}, "daylight")
_SETUP = _sel("su", T("Set-up"), ["two", "three", "brewster", "fifty", "analyser"],
              [T("a polariser and an analyser"), T("three sheets, the middle one at 45°"),
               T("light reflected by glass at Brewster's angle"), T("light reflected by glass at 50°"),
               T("the light straight into an analyser")],
              {"setup": ["two", "three", "brewster", "fifty", "analyser"]}, "two")
_SHEET = _sel("sh", T("Sheets"), ["hn38", "ideal"], [T("real sheets (HN38 type)"), T("ideal sheets")],
              {"sheet": ["hn38", "ideal"]}, "hn38")
_PLIGHT = _sel("pl", T("Light"), ["lamp", "laser"], [T("the lamp (2856 K)"), T("the diode laser (100 : 1, vertical)")],
               {"plight": ["lamp", "laser"]}, "lamp")
# Lab work part 1: the gratings (LD 469 98 as lines; the others as sinusoidal reliefs, a replica's usual profile) and
# the lasers, the diode's unit set by the teacher
_GRAT_LAB = _sel("gl", T("Grating"), list(kit.GRATING_IDS), [kit.GRATING_TEXT[k] for k in kit.GRATING_IDS],
                 {"grating": list(kit.GRATING_IDS), "profile": ["lines", "sine", "sine", "sine"]}, "g300")
_LASER_LAB = _sel("ll", T("Laser"), ["he_ne", "d630", "d635", "d640"],
                  [kit.LASER_TEXT["he_ne"], T("diode LD 471 791, this unit at 630 nm"),
                   T("diode LD 471 791, this unit at 635 nm"), T("diode LD 471 791, this unit at 640 nm")],
                  {"light": ["he_ne", "diode", "diode", "diode"], "diode_nm": [635.0, 630.0, 635.0, 640.0]}, "he_ne")
_DIA_LAB = _sel("dl", T("Diaphragm"), ["d85_025", "d85_050", "d85_075", "d85_100"],
                [kit.DIAPHRAGM_TEXT[k] for k in ("d85_025", "d85_050", "d85_075", "d85_100")],
                {"diaphragm": ["d85_025", "d85_050", "d85_075", "d85_100"]}, "d85_050")

INSTRUMENTS = {
    "tape": {"kind": "readout", "label": T("Tape: from the grating's face to the screen"), "unit": "m",
             "division": 0.001, "error": 0.002, "reads": "L",
             "error_note": T("a tape held across the bench: about 2 mm")},
    "rider": {"kind": "readout", "label": T("Bench scale: from the rider's mark to the screen"), "unit": "m",
              "division": 0.001, "error": 0.0005, "reads": "L_rider",
              "error_note": T("the rider's index mark is not the grating's face: the plate stands 15 mm behind it "
                              "(an assumption: 10–20 mm; the error of λ is proportional to it)")},
    "label_d": {"kind": "readout", "label": T("The grating's label: its period"), "unit": "µm", "division": 0.001,
                "error": 0.0, "reads": "d_um", "error_note": T("as the maker prints it")},
    "ruler1": {"kind": "readout", "label": T("Ruler on the screen: the centre to order +1"), "unit": "mm",
               "division": 1, "error": 0.5, "reads": "x1"},
    "ruler_m1": {"kind": "readout", "label": T("Ruler on the screen: the centre to order −1"), "unit": "mm",
                 "division": 1, "error": 0.5, "reads": "xm1"},
    "ruler_pm": {"kind": "readout", "label": T("Ruler on the screen: from order −1 to order +1"), "unit": "mm",
                 "division": 1, "error": 0.5, "reads": "dpm"},
    "tape_s": {"kind": "readout", "label": T("Tape: from the diaphragm to the screen"), "unit": "m",
               "division": 0.001, "error": 0.002, "reads": "L",
               "error_note": T("a tape held across the bench: about 2 mm")},
    "label_g": {"kind": "readout", "label": T("The diaphragm's label: the slit spacing g"), "unit": "mm",
                "division": 0.01, "error": 0.0, "reads": "g", "error_note": T("as the maker prints it")},
    "label_b": {"kind": "readout", "label": T("The diaphragm's label: the slit width b"), "unit": "mm",
                "division": 0.01, "error": 0.0, "reads": "b", "error_note": T("as the maker prints it")},
    "ruler_first": {"kind": "readout", "label": T("Ruler on the screen: the centre to the first bright fringe beside it"),
                    "unit": "mm", "division": 0.5, "error": 0.25, "reads": "x_first"},
    "ruler_last": {"kind": "readout", "label": T("Ruler on the screen: the centre to the last bright fringe seen"),
                   "unit": "mm", "division": 0.5, "error": 0.25, "reads": "x_last",
                   "error_note": T("the fringes counted as you see them: a fringe below 1 % of the brightest point, "
                                   "or not set off from a brighter one by a dark 1 % deeper, is not counted (an "
                                   "assumption on the eye; the drawer gives the counts at 0.3 % and 3 %)")},
    "count": {"kind": "readout", "label": T("Bright fringes counted to it"), "unit": "", "division": 1, "error": 0.0,
              "reads": "n_last"},
    "protractor": {"kind": "readout", "label": T("The analyser's scale"), "unit": "°", "division": 1, "error": 1.0,
                   "reads": "alpha"},
    "meter": {"kind": "readout", "label": T("Light meter: the light behind the analyser"), "unit": "%",
              "division": 0.0001, "error": 0.0, "reads": "I",
              "error_note": T("the meter reads the light it receives relative to the light without the sheets")},
}

# The texts of STEPS and WORKSHEET (titles, goals, hints, the FRP names, the task sheet's goal, bench, procedure, record
# and variants) and their translations in locales/ are Site Materials: CC BY-NC-SA 4.0 (LICENSE.md §1 item 8, §9). The
# code and the other data around them stay under LicenseRef-lfphys-Research-1.0.
_STATIC = {"frame_dt": 1.0, "stop": {"world_s": 1.0}}
#: Lab work's benches: the screen moved along the bench, each position a computed point (an axis, RULES.md §10)
_AXIS_L = {"time": "axis", "axis": {"label": T("Screen's distance"), "unit": T("m"), "measurable": "screen"},
           "stop": {"frames": "all"}}
STEPS = [
    {"id": "lambda", "title": T("The wavelength of a laser"),
     "goal": T("Shine the laser through each grating at the screen, measure how far the first orders lie from the "
               "centre and how far the screen is, and find the laser's wavelength from d·sin θ = λ."),
     "hint": T("sin θ = x/√(x² + L²); x/L is tan θ, not sin θ; the distance between the orders −1 and +1 is 2x; the "
               "tape reads from the grating's face, the bench scale from the rider's mark; LD prints 635 nm for its "
               "diode laser, and a unit lases a few nanometres from it"),
     "preset": "lab_lambda", "fixed": {"positions": "steps"},
     "controls": [_GRAT_LAB, _LASER_LAB],
     **_AXIS_L,
     "instruments": ["label_d", "tape", "rider", "ruler1", "ruler_m1", "ruler_pm"],
     "columns": [{"id": "d", "label": T("d, µm"), "from": "label_d"},
                 {"id": "L", "label": T("L (tape), m"), "from": "tape"},
                 {"id": "Lr", "label": T("L (bench scale), m"), "from": "rider"},
                 {"id": "x", "label": T("x₁, mm"), "from": "ruler1"},
                 {"id": "xx", "label": T("x₋₁ to x₁, mm"), "from": "ruler_pm"},
                 {"id": "s", "label": T("sin θ = x/√(x² + L²)"), "expr": "x / sqrt(x^2 + (1000 * L)^2)"},
                 {"id": "lam", "label": T("λ = d·sin θ, nm"), "expr": "1000 * d * s"},
                 {"id": "lt", "label": T("λ = d·x/L, nm"), "expr": "d * x / L"},
                 {"id": "inv", "label": T("1/d, 1/µm"), "expr": "1 / d"}],
     "plot": {"x": "inv", "y": "s", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "inv", "y": "s", "model": "line0", "quantity": "slope",
               "label": T("slope of sin θ against 1/d: λ of {w}", w=w), "unit": T("µm"), "reference": ref}
              for w, ref in ((kit.LASER_TEXT["he_ne"], "lam_he_ne"),
                             (T("the diode unit lasing at {l:.0f} nm", l=630.0), "lam_630"),
                             (T("the diode unit lasing at {l:.0f} nm", l=635.0), "lam_635"),
                             (T("the diode unit lasing at {l:.0f} nm", l=640.0), "lam_640"))],
     "readouts": ["x1", "dpm", "th1", "P1"]},
    {"id": "young", "title": T("Young's slits"),
     "goal": T("Shine the laser through each double slit of LD 469 85, measure the fringes' spacing w on the screen and "
               "find the wavelength from w = λL/g."),
     "hint": T("measure across several fringes and divide; where one slit's dark band falls on a fringe that fringe is "
               "missing and the count jumps; g is the slits' spacing, b their width; the He-Ne's narrow beam may not "
               "reach both slits"),
     "preset": "lab_young", "fixed": {"positions": "steps"},
     "controls": [_DIA_LAB, _LASER],
     **_AXIS_L, "quantize": {"pattern.I": "u16", "pattern.Iy": "u16"},
     "instruments": ["label_g", "label_b", "tape_s", "ruler_first", "ruler_last", "count"],
     "columns": [{"id": "g", "label": T("g, mm"), "from": "label_g"},
                 {"id": "b", "label": T("b, mm"), "from": "label_b"},
                 {"id": "L", "label": T("L, m"), "from": "tape_s"},
                 {"id": "w1", "label": T("w (first), mm"), "from": "ruler_first"},
                 {"id": "xl", "label": T("x to the last, mm"), "from": "ruler_last"},
                 {"id": "n", "label": T("n counted"), "from": "count"},
                 {"id": "wl", "label": T("w = x/n, mm"), "expr": "xl / n"},
                 {"id": "lam", "label": T("λ = w·g/L (w = x/n), nm"), "expr": "1000 * wl * g / L"},
                 {"id": "lam1", "label": T("λ = w·g/L (the first fringe), nm"), "expr": "1000 * w1 * g / L"},
                 {"id": "inv", "label": T("1/g, 1/mm"), "expr": "1 / g"},
                 {"id": "a", "label": T("w/L, mrad"), "expr": "wl / L"}],
     "plot": {"x": "inv", "y": "a", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "inv", "y": "a", "model": "line0", "quantity": "slope",
               "label": T("slope of w/L against 1/g: λ of the {l}", l=kit.LASER_SHORT[k]),
               "unit": T("µm"), "reference": f"young_{k}"} for k in ("diode", "he_ne")],
     "readouts": ["x_first", "w_ref", "x_last", "n_last", "I_c"]},
    {"id": "malus", "title": T("Malus's law"),
     "goal": T("Turn the analyser in steps behind a polariser and read the light meter; plot the reading against cos²α "
               "and compare real sheets with ideal ones, the lamp with the laser, and three sheets with two."),
     "hint": T("an ideal pair passes half the lamp's light when parallel and nothing when crossed; a real sheet passes "
               "less than all the light along its axis and a little across it; with three sheets set the analyser "
               "crossed with the polariser; the laser's own light is polarised, but not wholly"),
     "atlas": "polar",
     "instruments": ["protractor", "meter"],
     "columns": [{"id": "a", "label": T("α, °"), "from": "protractor"},
                 {"id": "I", "label": T("I, %"), "from": "meter"},
                 {"id": "c2", "label": T("cos²α"), "expr": "cos(a * pi / 180)^2"}],
     # no law: the plot's x is a function of the axis; the closed form with ideal sheets is the screen's readout
     "plot": {"x": "c2", "y": "I", "fit": "line", "fits": ["line", "line0"]},
     "readouts": ["alpha", "I", "I_ideal", "I_max", "I_min"]},
]

#: the task sheet: what the bench is, one suggested procedure, what to record and hand in (no questions, no answers)
_FRP11 = T("Russian federal programme, basic level, grades 10–11 (2025)")
WORKSHEET = {
    "frp": [
        {"system": "FRP-SOO-2025-base", "programme": _FRP11, "grade": 11, "kind": "demonstration", "part": "lambda",
         "name": T("“Determining the wavelength of a laser”")},
        {"system": "FRP-SOO-2025-base", "programme": _FRP11, "grade": 11, "kind": "demonstration", "part": "lambda",
         "name": T("“Obtaining a spectrum with a diffraction grating”")},
        {"system": "FRP-SOO-2025-base", "programme": _FRP11, "grade": 11, "kind": "demonstration", "part": "young",
         "name": T("“Observing the interference of light”")},
        {"system": "FRP-SOO-2025-base", "programme": _FRP11, "grade": 11, "kind": "demonstration", "part": "young",
         "name": T("“Observing the diffraction of light”")},
        {"system": "FRP-SOO-2025-base", "programme": _FRP11, "grade": 11, "kind": "demonstration", "part": "malus",
         "name": T("“Observing the polarisation of light”")},
    ],
    "goal": T("Measure a laser's wavelength with gratings and with Young's slits, and check Malus's law with real "
              "polariser sheets."),
    "bench": [
        T("Part 1: LD's ruled grating 469 98 (80 lines/cm) and gratings of 100, 300 and 600 lines/mm (a model "
          "sinusoidal relief), LD's He-Ne laser 471 830 (632.8 nm) or a diode laser LD 471 791 (LD prints 635 nm; the "
          "teacher sets this unit's wavelength), a screen moved from 0.5 to 1 m, a tape, the bench's scale and a ruler on "
          "the screen."),
        T("Part 2: LD's diaphragm 469 85 (two slits 0.20 mm wide, 0.25–1.00 mm apart), the same lasers, a screen moved "
          "from 1 to 2 m, a tape and a ruler on the screen."),
        T("Part 3: a lamp or the diode laser, a polariser, an analyser on a scale, real (Knight Optical's HN38 type) or "
          "ideal sheets, a third sheet, a glass plate at Brewster's angle for 550 nm or at 50°, a light meter."),
    ],
    "procedure": [
        T("Part 1: for each grating read the distance of order +1 (and −1) from the centre and the screen's distance; "
          "find sin θ and λ = d·sin θ; plot sin θ against 1/d."),
        T("Part 2: for each double slit measure across several bright fringes and divide; find λ = w·g/L; plot w/L "
          "against 1/g."),
        T("Part 3: turn the analyser in steps of 15° from 0° to 180°, read the meter, plot it against cos²α."),
    ],
    "record": [
        T("the table of each part with every reading and its error"),
        T("each plot with its fit: the model, the points used, the parameters with their errors"),
        T("the wavelengths found by each method and the slope of Malus's plot, with their errors"),
        T("your conclusion for each part: what the measurements show, and how the ways of processing them differ"),
    ],
    "record_rows": 16,
    "variants": [
        {"id": "lambda11", "grade": 11, "label": T("Grade 11: the wavelength of a laser with a grating"),
         "steps": ["lambda"], "values": {"lambda": {"ll": "he_ne"}},
         "text": {"goal": T("Find the He-Ne laser's wavelength with the four gratings; compare sin θ with x/L.")}},
        {"id": "diode11", "grade": 11, "label": T("Grade 11: is this diode laser at 635 nm?"),
         "steps": ["lambda"], "values": {"lambda": {"ll": "d640"}},
         "text": {"goal": T("Measure this diode laser's wavelength with the gratings and compare it with LD's printed "
                            "635 nm.")}},
        {"id": "malus11", "grade": 11, "label": T("Grade 11: Malus's law"), "steps": ["malus"],
         "text": {"goal": T("Check Malus's law with real sheets in the lamp's light, then with ideal ones.")}},
    ],
}

#: the Watch captions' numbers, computed by the recording (tests/test_s38_wave_optics.py checks them against the worlds)
WATCH = {"par": 29.96, "crossed": 0.0049, "third": 5.72, "ideal": 12.5}

VIZ = {
    "id": "s38_wave_optics",
    "title": T("Interference, diffraction and polarisation of light"),
    "summary": T("A laser through LD's slits and gratings, a soap film's colours and polariser sheets: Young's fringes "
                 "and their missing orders, a grating's orders by the rigorous theory beside the thin-grating one, "
                 "Malus's law with real sheets."),
    "purpose": T("The school laboratory work on a computed bench: a laser's wavelength by a grating and by Young's "
                 "slits, Malus's law; the teacher judges the results."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "school",
    "section": "optics",
    "ui": "school",
    "teaser": T("Hardly any light passes two crossed polariser sheets; a third sheet between them brings the light "
                "back."),
    "curriculum": [{"system": "FRP-OOO-2025-base", "grade": 9}, {"system": "FRP-SOO-2025-base", "grade": 11},
                   {"system": "IB-2025", "topic": "C.3"}, {"system": "AP2", "unit": 14},
                   {"system": "AQA-7408", "section": "3.3.1.2"}, {"system": "AQA-7408", "section": "3.3.2.1"},
                   {"system": "AQA-7408", "section": "3.3.2.2"}],
    # the mutual links to the folders of S34, S37 (built in parallel) and to u32, u38, r12 (whose own VIZ must link back)
    # are made at the integration (design §9 Q7); here the planned items, which link back in planned.json
    "related": ["S34", "S37", "s34_mirrors", "s37_dispersion", "u32_double_slit", "u38_wave_3d", "r12_double_slit_2d"],
    "recordings": [
        {"id": "turning", "preset": "turning", "seconds": 24, "fps": 20, "speed": 1.0, "seed": 1, "poster": 16.5,
         "quantize": {"trace.s": "u16:col"},
         "captions": [
             {"at": 0.0, "text": T("A lamp's light passes a polariser with its axis vertical, then an analyser that "
                                   "turns once in 10 s; a light meter reads what passes."), "hold": 2.0},
             {"at": 2.5, "text": T("Crossed, they pass {c:.4f} %, not 0: a real sheet lets a little light through "
                                   "across its axis.", c=WATCH["crossed"]), "hold": 2.0},
             {"at": 5.0, "text": T("Parallel again, the two real sheets pass {p:.2f} % of the lamp's light, not the "
                                   "ideal 50 %.", p=WATCH["par"]), "hold": 2.0},
             {"at": 12.5, "text": T("The analyser stops crossed with the polariser: almost dark."), "hold": 1.5},
             {"at": 13.0, "text": T("A third sheet goes in between them at 45°: the light comes back, {m:.2f} % (ideal "
                                    "sheets: {i:.1f} %).", m=WATCH["third"], i=WATCH["ideal"]), "hold": 2.0},
             {"at": 15.0, "text": T("The middle sheet turns: the light is greatest whenever it stands at 45° to both, "
                                    "and goes out whenever it lines up with either.")}]},
    ],
    "screens": [
        {"id": "watch", "kind": "watch", "recording": "turning"},
        {"id": "slits", "kind": "explore", "label": T("Slits"), "preset": "slits", "fixed": {},
         "controls": [_DIA, _LASER, {"param": "L_m", "values": [1.0, 2.0], "default": 1.0}],
         "acts": "now", "time": "none", **_STATIC, "quantize": {"pattern.I": "u16", "pattern.Iy": "u16"},
         "traces": 0, "overlays": ["plot"],
         "readouts": ["x1", "w_ref", "x_last", "n_last", "I_c", "P_pass"]},
        {"id": "gratings", "kind": "explore", "label": T("Gratings"), "preset": "grating", "fixed": {"L_m": 1.0},
         "controls": [_GRAT, _PROF, _LIGHT],
         "acts": "now", "time": "none", **_STATIC, "traces": 0, "overlays": ["plot"],
         "readouts": ["x1", "th1", "P0", "P1", "P1s", "P1p", "P1_scalar", "n_on", "x1_400", "x1_700"]},
        {"id": "film", "kind": "explore", "label": T("Soap film"), "preset": "film", "fixed": {},
         "controls": [_FILM_LIGHT, {"param": "film_angle", "values": [0.0, 45.0], "default": 0.0}],
         "acts": "now", "time": "axis", "axis": {"label": T("Film thickness"), "unit": T("nm"), "measurable": "d"},
         "stop": {"frames": "all"}, "quantize": {"film.R": "u16"}, "traces": 0, "overlays": ["plot"],
         "readouts": ["d", "R_Y", "R450", "R550", "R650"]},
        {"id": "polar", "kind": "explore", "label": T("Polarisers"), "preset": "polar", "fixed": {},
         "controls": [_SETUP, _SHEET, _PLIGHT],
         "acts": "now", "time": "axis", "axis": {"label": T("Analyser"), "unit": T("°"), "measurable": "alpha"},
         "stop": {"frames": "all"}, "traces": 0, "overlays": ["plot"],
         "readouts": ["alpha", "I", "I_ideal", "I_max", "I_min"]},
        {"id": "lab", "kind": "lab", "instruments": INSTRUMENTS, "steps": STEPS, "worksheet": WORKSHEET},
    ],
}
