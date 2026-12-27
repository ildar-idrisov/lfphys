# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S37: dispersion — the prism, the spectrum, colour and the rainbow (school, FRP grades 9 and 11; design
``lfphys/sources/explore_AB4_2026-12-19_design.md`` §3.3, step W37).

Three benches in one world (``engine/worlds.py``; ``Simulation.__new__`` dispatches by ``bench``):

* **the prism** (``engine/prism_bench.py``): Newton's arrangement — the lamp (a 2856 K black body) behind a slit, an
  iris, a lens of N-BK7 that images the slit, a 60° prism of a real glass (fused silica, N-BK7, N-F2, N-SF11, N-SF66)
  turning on its table (or two prisms, the second inverted) and a screen 1 m away, fixed in the room. Traced by the
  engine's non-sequential tracer (``core.optics.rays.trace_scene``). Its modes: «turn», an axis over the table's angle
  (Explore «Prism»); «slit», an axis over the slit's width (Lab work); «flash», the light of a 10 ps flash in time
  (Watch).
* **colours through filters** (``engine/colour_bench.py``): SCHOTT's filter glasses, the ColorChecker's papers, the
  lamp's light or sunlight, the colour by CIE 1931.
* **the rainbow** (``engine/rainbow_bench.py``): a water drop in sunlight, a round flask of water in a lamp's light.

No law parameter (school, rule 4). The texts of STEPS and WORKSHEET and their translations are Site Materials: CC
BY-NC-SA 4.0 (LICENSE.md §1 item 8, §9); the code around them LicenseRef-lfphys-Research-1.0.
"""

from __future__ import annotations

from lfphys.i18n import T
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from .engine import colour_bench as CB
from .engine import prism_bench as PB
from .engine import rainbow_bench as RB
from .engine import worlds as W

BENCHES = {"prism": T("the prism and the screen"), "colours": T("colours and filters"), "rainbow": T("the rainbow")}
MODES = {"turn": T("turn the prism (its table's angle)"), "slit": T("change the slit's width"),
         "flash": T("a flash of the lamp")}
GLASS_LABELS = {"sio2_malitson": T("fused silica"), "schott_n_bk7": T("N-BK7 (crown)"), "schott_n_f2": T("N-F2 (flint)"),
                "schott_n_sf11": T("N-SF11 (dense flint)"), "schott_n_sf66": T("N-SF66 (densest flint)")}
LAYOUTS = {"one": T("one prism"), "two": T("two prisms, the second inverted")}
PLIGHTS = {"lamp": T("the lamp's white light"), "hg": T("a mercury lamp"), "na": T("a sodium lamp")}
CLIGHTS = {"lamp": T("the lamp (2856 K)"), "sun": T("sunlight")}
PAPERS = {"white": T("white paper"), "red": T("red paper"), "green": T("green paper"), "blue": T("blue paper")}
FILTERS = {"none": T("no filter"), "red": T("red filter (RG610)"), "green": T("green filter (VG9)"),
           "blue": T("blue filter (BG25)"), "yellow": T("yellow filter (GG495)")}
BODIES = {"drop": T("a raindrop"), "flask_bf33": T("a flask of water (wall n_d 1.4714)"),
          "flask_hi": T("a flask of water (wall n_d 1.4735)")}
TURN_RANGES = {"all": T("25–85° by 1°"), "lit": T("only where every mercury line reaches the screen")}
RLIGHTS = {"sun": T("sunlight"), "lamp": T("the lamp (2856 K)"), "na": T("a sodium lamp")}

_PRISM = {"bench": "prism", "mode": "turn", "glass": "schott_n_bk7", "layout": "one", "light": "lamp",
          "slit_mm": 0.5}
SCHEMA = Schema([
    Param("bench", T("Bench"), "select", "prism", options=list(BENCHES.items())),
    Param("mode", T("What changes"), "select", "turn", options=list(MODES.items()), show_if={"bench": ["prism"]}),
    Param("glass", T("Prism's glass"), "select", "schott_n_bk7", options=list(GLASS_LABELS.items()),
          show_if={"bench": ["prism"]},
          help=T("A real glass: its refractive index and absorption at every wavelength from SCHOTT's data (fused "
                 "silica: Malitson's formula).")),
    Param("layout", T("Prisms"), "select", "one", options=list(LAYOUTS.items()), show_if={"bench": ["prism"]}),
    Param("light", T("Light"), "select", "lamp", options=list(PLIGHTS.items()), show_if={"bench": ["prism"]}),
    Param("turn_range", T("Table angles"), "select", "all", options=list(TURN_RANGES.items()),
          show_if={"bench": ["prism"], "mode": ["turn"]}),
    Param("slit_mm", T("Slit width"), "float", 0.5, unit=T("mm"), min=0.05, max=5.0, show_if={"bench": ["prism"]}),
    Param("clight", T("Light"), "select", "lamp", options=list(CLIGHTS.items()), show_if={"bench": ["colours"]}),
    Param("paper", T("Paper"), "select", "red", options=list(PAPERS.items()), show_if={"bench": ["colours"]}),
    Param("filter", T("Colour filter"), "select", "green", options=list(FILTERS.items()), show_if={"bench": ["colours"]}),
    Param("body", T("Drop"), "select", "drop", options=list(BODIES.items()), show_if={"bench": ["rainbow"]}),
    Param("rlight", T("Light"), "select", "sun", options=list(RLIGHTS.items()), show_if={"bench": ["rainbow"]}),
], presets={
    "prism": {"label": T("A prism of N-BK7 turning on its table"), "params": dict(_PRISM)},
    "newton": {"label": T("Newton's experiment: a flash through a flint prism"),
               "params": {**_PRISM, "mode": "flash", "glass": "schott_n_f2"}},
    "recombine": {"label": T("Two prisms: the colours brought together again"),
                  "params": {**_PRISM, "mode": "flash", "glass": "schott_n_f2", "layout": "two", "slit_mm": 2.0}},
    "slit": {"label": T("The slit's width and the mercury lamp's yellow pair"),
             "params": {**_PRISM, "mode": "slit", "glass": "schott_n_sf11", "light": "hg"}},
    "colours": {"label": T("A red paper through a green filter"),
                "params": {"bench": "colours", "clight": "lamp", "paper": "red", "filter": "green"}},
    "rainbow": {"label": T("A raindrop in sunlight"), "params": {"bench": "rainbow", "body": "drop", "rlight": "sun"}},
})


class Simulation(BaseSimulation):
    """The world's entry: the bench's own simulation (``engine/worlds.py``)."""

    def __new__(cls, params=None, seed=1, emit=None):
        if cls is Simulation and isinstance(params, dict):
            kind = {"colours": W.ColourWorld, "rainbow": W.RainbowWorld}.get(params.get("bench"), W.PrismWorld)
            return kind(params, seed, emit)
        return super().__new__(cls)

    @classmethod
    def check_params(cls, params):
        kind = {"colours": W.ColourWorld, "rainbow": W.RainbowWorld}.get(params.get("bench"), W.PrismWorld)
        return kind.check_params(params)

    @classmethod
    def estimate_bytes(cls, params):
        return None


# --- the screens (design §3.3) -------------------------------------------------------------------------------------------
def _sel(cid, label, values, labels, param, default):
    return {"id": cid, "label": label, "values": list(values), "labels": [labels[v] for v in values],
            "sets": {param: list(values)}, "default": default}


_GLASSES = list(PB.GLASSES)
_GLASS = _sel("prism_glass", T("Glass"), _GLASSES, GLASS_LABELS, "glass", "schott_n_bk7")
_PLIGHT = _sel("prism_light", T("Light"), ["lamp", "hg"], PLIGHTS, "light", "lamp")
_AXIS_TURN = {"label": T("Incidence"), "unit": T("°"), "measurable": "inc"}
_AXIS_SLIT = {"label": T("Slit"), "unit": T("mm"), "measurable": "slit"}
_QUANT = {"shot.img": "rgb6sqrt"}
_FILTER = _sel("filter_c", T("Colour filter"), list(CB.FILTERS), FILTERS, "filter", "none")
_PAPER = _sel("paper_c", T("Paper"), list(CB.PAPERS), PAPERS, "paper", "red")
_CLIGHT = _sel("clight_c", T("Light"), list(CB.LIGHTS), CLIGHTS, "clight", "lamp")
_BODY = _sel("body_c", T("Drop"), list(RB.BODIES), BODIES, "body", "drop")
_RLIGHT = _sel("rlight_c", T("Light"), list(RB.LIGHTS), RLIGHTS, "rlight", "sun")

# --- Lab work «Dispersion and colour» (design §3.3): a bench, nothing hidden, no grading --------------------------------
INSTRUMENTS = {
    "table": {"kind": "readout", "label": T("The prism table's scale: the incidence"), "unit": "°", "division": 1,
              "error": 0.5, "reads": "inc",
              "error_note": T("the angle between the beam and the first face's normal, set on the table's scale")},
    **{f"gon_{k}": {"kind": "readout", "label": T("Goniometer: {name}, {lam:.1f} nm", name=W.LINE_TITLES[k],
                                                    lam=float(W.LINES[k])),
                    "unit": "°", "division": 0.05, "error": 0.05, "reads": f"dev_{k}",
                    "error_note": T("the angle between the beam and the line's ray, read on the goniometer's arm")}
       for k in ("405", "436", "546", "577")},
    "slit_scale": {"kind": "readout", "label": T("The slit's micrometer"), "unit": "mm", "division": 0.01,
                   "error": 0.01, "reads": "slit"},
    "ruler": {"kind": "readout", "label": T("Ruler on the screen: the yellow lines' distance"), "unit": "mm",
              "division": 0.1, "error": 0.1, "reads": "sep"},
    "meter": {"kind": "readout", "label": T("Light meter on the screen: the dip between the yellow lines"),
              "unit": "%", "division": 1, "error": 1, "reads": "dip",
              "error_note": T("the light between the two lines below the fainter line's peak, read by a narrow light "
                              "meter moved across the screen")},
    "lum": {"kind": "readout", "label": T("Luminance meter: brightness of the paper seen"), "unit": "%",
            "division": 0.1, "error": 0.1, "reads": "Y",
            "error_note": T("relative to the white paper without a filter in the same light")},
    "colorimeter_x": {"kind": "readout", "label": T("Colorimeter: x"), "unit": "", "division": 0.001,
                      "error": 0.001, "reads": "x"},
    "colorimeter_y": {"kind": "readout", "label": T("Colorimeter: y"), "unit": "", "division": 0.001,
                      "error": 0.001, "reads": "y"},
}
STEPS = [
    {"id": "minimum", "title": T("The deviation and its minimum"),
     "goal": T("With the mercury lamp, turn the prism on its table and read the deviation of the violet, blue, green "
               "and yellow lines at many angles of incidence; find each line's smallest deviation and compute the "
               "glass's refractive index for it. The table turns over the angles at which all four lines reach the "
               "screen; on the «Prism» screen they vanish one by one at the total-reflection edge. N-SF66 is on the "
               "«Prism» screen: its violet line never leaves the prism, its blue line leaves only at grazing incidence "
               "and passes beside the screen."),
     "hint": T("at the smallest deviation the ray passes the prism symmetrically and n = sin((A + δ_min)/2) / "
               "sin(A/2) with A = 60°; the formula used at another angle of incidence gives a wrong n"),
     "preset": "prism", "fixed": {"light": "hg", "turn_range": "lit"},
     "controls": [_sel("min_glass", T("Glass"), ["sio2_malitson", "schott_n_bk7", "schott_n_f2", "schott_n_sf11"],
                       GLASS_LABELS, "glass", "schott_n_bk7")],
     "time": "axis", "axis": _AXIS_TURN, "stop": {"frames": "all"}, "quantize": _QUANT,
     "instruments": ["table", "gon_405", "gon_436", "gon_546", "gon_577"],
     "columns": [{"id": "i", "label": T("i, °"), "from": "table"},
                 {"id": "d405", "label": T("δ violet, °"), "from": "gon_405"},
                 {"id": "d436", "label": T("δ blue, °"), "from": "gon_436"},
                 {"id": "d546", "label": T("δ green, °"), "from": "gon_546"},
                 {"id": "d577", "label": T("δ yellow, °"), "from": "gon_577"},
                 {"id": "n405", "label": T("n violet"), "expr": "sind((60 + d405) / 2) / sind(30)"},
                 {"id": "n546", "label": T("n green"), "expr": "sind((60 + d546) / 2) / sind(30)"},
                 {"id": "n577", "label": T("n yellow"), "expr": "sind((60 + d577) / 2) / sind(30)"}],
     "plot": {"x": "i", "y": "d546", "fit": "quadratic", "fits": ["quadratic", "line"]},
     "readouts": ["inc", "dev_405", "dev_546", "dev_577"]},
    {"id": "slit", "title": T("The slit's width and the yellow pair"),
     "goal": T("At the smallest deviation, open the slit from 0.1 to 2 mm and find the widest slit at which the "
               "mercury lamp's two yellow lines (577.0 and 579.1 nm) are still seen apart; do it for each glass, "
               "then with the sodium lamp's pair (589.0 and 589.6 nm)."),
     "hint": T("each line's image is as wide as the slit's image; two lines are seen apart only while their images "
               "are narrower than their distance"),
     "preset": "slit", "fixed": {},
     "controls": [_sel("slit_glass", T("Glass"), ["schott_n_bk7", "schott_n_f2", "schott_n_sf11", "schott_n_sf66"],
                       GLASS_LABELS, "glass", "schott_n_sf11"),
                  _sel("slit_light", T("Light"), ["hg", "na"], PLIGHTS, "light", "hg")],
     "time": "axis", "axis": _AXIS_SLIT, "stop": {"frames": "all"}, "quantize": _QUANT,
     "instruments": ["slit_scale", "ruler", "meter"],
     "columns": [{"id": "w", "label": T("w, mm"), "from": "slit_scale"},
                 {"id": "s", "label": T("distance, mm"), "from": "ruler"},
                 {"id": "m", "label": T("dip, %"), "from": "meter"}],
     "plot": {"x": "w", "y": "m", "fit": "line", "fits": ["line", "quadratic"]},
     "readouts": ["slit", "sep", "dip"]},
    {"id": "filters", "atlas": "colours", "title": T("Colours through filters"),
     "goal": T("Look at the white, red, green and blue papers through each filter, in the lamp's light and in "
               "sunlight; write the colour you see, the brightness and the colorimeter's x and y."),
     "hint": T("a filter passes only part of the light's wavelengths and a paper reflects only part of them: what "
               "reaches the eye is what both let through"),
     "instruments": ["lum", "colorimeter_x", "colorimeter_y"],
     "columns": [{"id": "Y", "label": T("brightness, %"), "from": "lum"},
                 {"id": "x", "label": T("x"), "from": "colorimeter_x"},
                 {"id": "y", "label": T("y"), "from": "colorimeter_y"}],
     "plot": {"x": "x", "y": "y", "fit": "line", "fits": ["line"]},
     "readouts": ["Y", "x", "y", "Yt"]},
]
WORKSHEET = {
    "frp": [
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 9, "kind": "lab", "part": "minimum",
         "name": T("“Experiments on splitting white light into a spectrum”")},
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 9, "kind": "lab", "part": "filters",
         "name": T("“Experiments on the perception of the colour of objects observed through colour filters”")},
        {"system": "FRP-SOO-2025-base", "programme": T("Russian federal programme, basic level, grades 10–11 (2025)"),
         "grade": 11, "kind": "lab", "part": "minimum", "name": T("“Observing the dispersion of light”")},
    ],
    "goal": T("Split the lamp's light into a spectrum with a prism, measure how much the prism turns each colour and "
              "find the glass's refractive index for it; see how the slit's width blurs the spectrum; see what colour "
              "papers have through colour filters."),
    "bench": [
        T("A lamp (a 2856 K filament) or a mercury or sodium lamp behind a slit 10 mm high, an iris of 12 mm, a "
          "biconvex N-BK7 lens of f = 500 mm that images the slit on a screen 1 m beyond the prism, and a 60° prism "
          "of fused silica, N-BK7, N-F2, N-SF11 or N-SF66 (faces 50 mm) on a turning table with a scale; a "
          "goniometer's arm reads the angle of each line's ray."),
        T("Part 3: papers of a colour chart (white, red, green, blue), SCHOTT filter glasses 2 mm thick (RG610 red, "
          "VG9 green, BG25 blue, GG495 yellow), the lamp's light or sunlight, a luminance meter and a colorimeter."),
    ],
    "procedure": [
        T("Part 1: with the mercury lamp, turn the table degree by degree and at each angle read the deviation of the "
          "violet, blue, green and yellow lines. Find each line's smallest deviation (plot δ against i) and compute "
          "n = sin((60° + δ_min)/2) / sin 30°. Compare the glasses."),
        T("Part 2: at the smallest deviation, open the slit step by step and read the distance between the yellow "
          "lines and the dip of light between them; note the widest slit that still shows two lines."),
        T("Part 3: for each paper, each filter and each light, note the colour seen, the brightness and x, y."),
    ],
    "record": [
        T("the table of each part with every reading and its error"),
        T("the plot of δ against i with its fit, and the refractive indices with their errors"),
        T("your conclusion for each part: what the measurements show, and how the ways of measuring differ"),
    ],
    "record_rows": 12,
    "variants": [
        {"id": "flint", "grade": 11, "label": T("A flint prism"), "steps": ["minimum"],
         "values": {"minimum": {"min_glass": "schott_n_f2"}},
         "text": {"goal": T("Do part 1 with the N-F2 prism and compare its refractive indices with N-BK7's.")}},
        {"id": "sodium", "grade": 11, "label": T("The sodium doublet"), "steps": ["slit"],
         "values": {"slit": {"slit_light": "na", "slit_glass": "schott_n_sf66"}},
         "text": {"goal": T("Do part 2 with the sodium lamp and the N-SF66 prism.")}},
        {"id": "grade9", "grade": 9, "label": T("Grade 9: colours"), "steps": ["filters"], "values": {},
         "text": {"goal": T("Do part 3 only: the colours of papers through filters.")}},
    ],
}

#: the Watch's captions' numbers, read off the presets' worlds (tests/test_s37_dispersion.py checks them against the
#: runs): the d line's deviation; the spectrum from 656.3 to 404.7 nm on the screen (the chief rays' places: one prism,
#: two prisms); how much later the screen's place of the violet light (404.7 nm) lights up than the red's (656.3 nm) in
#: the run's arrival map (the earliest light in each bin, which the Watch draws); the two prisms' slit image (its width
#: at half its brightness) and its chromaticity in the middle
WATCH = {"dev_d": 48.197, "spread": 63.2, "spread2": 0.6, "lag_ps": 13.2, "img2": 2.3}
#: world seconds per played second: to the prism, through it, to the screen, the colours' arrival (one prism; two)
_FLASH = ((8.0, 3.2e-11), (15.0, 5.54e-10), (21.0, 3e-12))
_FLASH2 = ((8.0, 6.5e-11), (15.0, 5.6e-10), (21.0, 5e-12))


def _speeds(table):
    return [{"at": at, "cmd": "speed", "args": {"value": v}} for at, v in table]


VIZ = {
    "id": "s37_dispersion",
    "title": T("Dispersion: the prism, the spectrum, colour and the rainbow"),
    "summary": T("A lamp, a slit, a lens and a prism of a real glass: the spectrum on the screen computed ray by ray "
                 "at every wavelength — how far each colour is turned, how the slit blurs the lines, what colour "
                 "papers have through filters, and where a raindrop and a flask of water put their rainbows."),
    "purpose": T("The school's experiments on the spectrum and colour on a computed bench: turn the prism, open the "
                 "slit, change the filter and the light, and see why the prism splits white light."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "school",
    "section": "optics",
    "ui": "school",
    "teaser": T("White light through a prism: the colours on the screen, each turned by its own angle."),
    "curriculum": [{"system": "FRP-OOO-2025-base", "grade": 9}, {"system": "FRP-SOO-2025-base", "grade": 11},
                   {"system": "AP2", "unit": 13}],
    "related": ["S34", "S38", "s34_mirrors", "s38_wave_optics", "s36_lenses", "u44_mie_scattering",
                "s35_refraction"],
    "recordings": [
        {"id": "newton", "preset": "newton", "seconds": 30, "fps": 20, "speed": 4.1e-10, "seed": 1, "poster": 29.0,
         "script": _speeds(_FLASH),
         "captions": [
             {"at": 0.0, "text": T("The lamp flashes for an instant behind the slit; the lens gathers the light toward "
                                   "an image of the slit on the screen."), "hold": 2.5},
             {"at": 8.0, "text": T("In the prism of N-F2 flint glass every colour has its own speed and its own "
                                   "refractive index: violet light is turned most. Slow motion.")},
             {"at": 15.0, "text": T("The colours leave the prism in different directions: the yellow d line turned by "
                                    "{d:.3f}°.", d=WATCH["dev_d"])},
             {"at": 21.0, "text": T("On the screen 1 m away the spectrum, {s:.1f} mm from red (656.3 nm) to violet "
                                    "(404.7 nm), each colour an image of the slit. The violet light's place lights up "
                                    "{lag:.1f} ps after the red's: in glass violet light is slower.", s=WATCH["spread"],
                                    lag=WATCH["lag_ps"]),
              "hold": 3.0}],
         "quantize": {"shot.img": "rgb6sqrt", "shot.arr": "u16"}},
        {"id": "recombine", "preset": "recombine", "seconds": 30, "fps": 20, "speed": 3.96e-10, "seed": 1,
         "poster": 29.0, "script": _speeds(_FLASH2),
         "captions": [
             {"at": 0.0, "text": T("Two prisms of the same glass, the second turned upside down and set close to the "
                                   "first: together a block of glass with parallel faces."), "hold": 2.5},
             {"at": 8.0, "text": T("The first prism spreads the colours; the second turns each of them back by as "
                                   "much.")},
             {"at": 21.0, "text": T("On the screen the colours fall together again: red and violet {s2:.1f} mm apart "
                                    "instead of {s:.1f} mm with one prism. The slit's image, {w:.1f} mm wide, is white "
                                    "in its middle and coloured only at its edges.", s2=WATCH["spread2"],
                                    s=WATCH["spread"], w=WATCH["img2"]), "hold": 3.0}],
         "quantize": {"shot.img": "rgb6sqrt", "shot.arr": "u16"}},
    ],
    "screens": [
        {"id": "watch", "kind": "watch", "recording": "newton", "more": ["recombine"]},
        {"id": "prism", "kind": "explore", "label": T("Prism"), "preset": "prism", "fixed": {},
         "controls": [_GLASS, _PLIGHT],
         "time": "axis", "axis": _AXIS_TURN, "stop": {"frames": "all"}, "quantize": _QUANT,
         "overlays": ["rays", "scale"], "traces": 0,
         "readouts": ["inc", "dev_405", "dev_546", "dev_656", "spread", "light"]},
        {"id": "colours", "kind": "explore", "label": T("Colours and filters"), "preset": "colours", "fixed": {},
         "controls": [_FILTER, _PAPER, _CLIGHT],
         "acts": "now", "time": "none", "frame_dt": 1.0, "stop": {"world_s": 1.0},
         "overlays": ["spectra"], "traces": 0, "readouts": ["Y", "x", "y", "Yt"]},
        {"id": "rainbow", "kind": "explore", "label": T("Rainbow"), "preset": "rainbow", "fixed": {},
         "controls": [_BODY, _RLIGHT],
         "acts": "now", "time": "none", "frame_dt": 1.0, "stop": {"world_s": 1.0},
         "overlays": ["orders"], "traces": 0, "readouts": ["bow_w", "bow_g", "bow_400", "bow_700", "sec", "band"]},
        {"id": "lab", "kind": "lab", "instruments": INSTRUMENTS, "steps": STEPS, "worksheet": WORKSHEET},
    ],
}
