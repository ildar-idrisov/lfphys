# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""A toy school demonstration for the tests of the axis screens (EX3 step F-L, design
``lfphys/sources/explore_EX3_lenses_2026-11-29_design.md`` §5.3: frames that are positions, not times; the view switch
«2D | 3D»; images in a point; found only through ``LFVIZ_EXTRA``, never in the catalogue). Its atlases are built by the
browser tests' fixtures (``site/fixtures.py --world s97_axis_toy``).

A laser's Gaussian beam (TEM₀₀, its waist of radius ``w_laser_mm`` at the laser's exit, z = 0) passes a thin lens of
focal length ``f_mm`` at z = 60 mm and is caught on a screen at a position z along the bench. It is a test world: its
beam is the closed form of a Gaussian beam (the complex beam parameter q: q(z) = q₀ + z in free space, 1/q′ = 1/q − 1/f
at a thin lens, w² = −λ / (π·Im 1/q)), not an engine module. The screen's image is the beam's irradiance averaged over
each pixel exactly (the products of differences of erf over the pixel's edges) in a fixed window of 2 × 2 mm, times the
laser's colour (a display choice, stated: red for 632.8 nm, green for 532 nm); its pixels are 96² near the focus (within
1.5 Rayleigh ranges) and 48² elsewhere, so that the strip has images of two sizes.

An axis screen's point (EX3 F-L1): the frames are the screen's positions, ``axis_values()``: four before the lens (the
same images for every lens: the pool keeps them once), then around the focus at multiples of the Rayleigh range
(``planes`` "strip"), or finer (``planes`` "fine", the lab's own atlas). ``advance(z)`` moves the screen to z (mm from the
laser) and sets the world's t to z; a recording, played in time, moves the screen at ``default_speed`` mm per second.
Every frame carries the image (blob ``img``, H × W × 3, mW/mm² per colour weight, quantised by ``rgb6``: EX3 F-L3), its
window (``window``: [x0, x1, y0, y1] mm) and ``meas``: the screen's distance from the lens (``screen_z``, the axis's
measurable), the spot's 1/e² radius from the image's second moment (``spot_w``) with its formula (``spot_w_ref``) and the
light in the window (``light``). Its checks at every position: the light in the window against P·erf(√2·a/w)² (the
image's sum against the closed form) and the spot radius from the image against w(z) (the image's second moment, less
the pixel's Δ²/12, against the formula; the sampling's error, of the order of exp(−2π²σ²/Δ²) with σ = w/2, is at most
4.6·10⁻⁶ here, for green light at the focus of the 50 mm lens, and below 10⁻¹³ for the 100 mm lens). The header carries the
envelope w(z) along the bench (blob ``env``) for the side view and a ``scene3d`` for the 3-D view (the envelope drawn
with its transverse scale × 25, said on its axes)."""

from __future__ import annotations

import math

import numpy as np

from lfviz.i18n import T
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as Base

Z_LENS = 60.0  # the lens's position, mm from the laser
HALF = 1.0  # the screen's window: ±1 mm
BEFORE = (0.0, 15.0, 30.0, 45.0)  # the planes before the lens, mm
STRIP = (-3.0, -2.0, -1.5, -1.0, -0.5, -0.25, 0.0, 0.25, 0.5, 1.0, 1.5, 2.0, 3.0)  # after it: Rayleigh ranges from focus
FINE = tuple(k / 4 for k in range(-8, 9))  # the lab's own atlas: −2 … 2 Rayleigh ranges by a quarter
XS = 25.0  # the 3-D view's transverse scale (a display scale, said on its axes)
COLOURS = {632.8: (1.0, 0.08, 0.02), 532.0: (0.12, 1.0, 0.1)}  # the laser's colour on the screen (a display choice)

SCHEMA = Schema([
    Param("f_mm", T("Focal length of the lens"), "float", 100.0, unit=T("mm"), min=20.0, max=300.0),
    Param("wl_nm", T("Wavelength"), "float", 632.8, unit="nm", min=400.0, max=700.0),
    Param("w_laser_mm", T("Beam radius at the laser"), "float", 0.25, unit=T("mm"), min=0.05, max=0.5),
    Param("power_mw", T("Laser power"), "float", 1.0, unit=T("mW"), min=0.1, max=5.0),
    Param("planes", T("Screen positions"), "select", "strip",
          options=[("strip", T("before the lens and around the focus")), ("fine", T("around the focus, finer"))]),
], presets={"bench": {"label": T("A laser, a lens and a screen"), "params": {"f_mm": 100.0, "wl_nm": 632.8}}})

MEASURABLES = [{"id": "screen_z", "label": T("Screen from the lens"), "unit": T("mm")},
               {"id": "spot_w", "label": T("Spot radius"), "unit": T("mm"), "ref": "spot_w_ref",
                "ref_label": T("formula")},
               {"id": "spot_w_ref", "label": T("Spot radius by the formula"), "unit": T("mm")},
               {"id": "light", "label": T("Light in the window"), "unit": T("mW")}]


def _erf(x: np.ndarray) -> np.ndarray:
    return np.array([math.erf(float(v)) for v in np.ravel(x)]).reshape(np.shape(x))


class Simulation(Base):
    default_speed = 40.0  # mm of the bench per second, when a recording moves the screen in time
    speed_range = (1.0, 400.0)

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.f = float(params["f_mm"])
        self.wl = float(params["wl_nm"])
        self.lam = self.wl * 1e-6  # mm
        self.wL = float(params["w_laser_mm"])
        self.P = float(params["power_mw"])
        self.q0 = 1j * math.pi * self.wL ** 2 / self.lam  # the waist at the laser's exit
        q1 = self.q0 + Z_LENS
        self.q2 = 1.0 / (1.0 / q1 - 1.0 / self.f)  # just behind the lens
        self.z_focus = Z_LENS - self.q2.real
        self.z_r = self.q2.imag
        self.rgb = np.array(COLOURS.get(self.wl, (1.0, 1.0, 1.0)))

    def q(self, z: float) -> complex:
        """The beam parameter at z (mm from the laser)."""
        return self.q0 + z if z <= Z_LENS else self.q2 + (z - Z_LENS)

    def w(self, z: float) -> float:
        """The beam's 1/e² radius at z (mm): w² = −λ / (π·Im 1/q)."""
        return math.sqrt(-self.lam / (math.pi * (1.0 / self.q(z)).imag))

    def axis_values(self) -> list[float]:
        """The screen's positions (EX3 F-L1), mm from the laser: before the lens, then around the focus."""
        ks = FINE if self.params.get("planes") == "fine" else STRIP
        after = [self.z_focus + k * self.z_r for k in ks]
        before = [] if self.params.get("planes") == "fine" else list(BEFORE)
        return before + [z for z in after if z > Z_LENS + 1.0]

    def n_px(self, z: float) -> int:
        return 96 if z > Z_LENS and abs(z - self.z_focus) <= 1.5 * self.z_r * (1 + 1e-9) else 48

    def image(self, z: float):
        """The screen's image at z: the irradiance averaged over each pixel (mW/mm²), times the laser's colour."""
        n, w = self.n_px(z), self.w(z)
        edges = np.linspace(-HALF, HALF, n + 1)
        m = np.diff(_erf(math.sqrt(2.0) * edges / w)) / 2.0  # the fraction of the beam in each pixel's column
        d = edges[1] - edges[0]
        irr = self.P * np.outer(m, m) / (d * d)
        return irr[:, :, None] * self.rgb[None, None, :], irr, edges, d

    def header(self):
        zs = self.axis_values()
        z_end = zs[-1] + 10.0
        zz = np.linspace(0.0, z_end, 241)
        env = np.column_stack([zz, [self.w(z) for z in zz]])
        box = [[-HALF * XS * 1.2, -HALF * XS * 1.2, 0.0], [HALF * XS * 1.2, HALF * XS * 1.2, z_end]]
        return {"title": T("A laser beam and a screen for the tests of the axis screens"),
                "bench": {"z_lens": Z_LENS, "f": self.f, "z_focus": self.z_focus, "z_r": self.z_r,
                          "w_laser": self.wL, "window": [-HALF, HALF, -HALF, HALF], "z_end": z_end, "xs": XS,
                          "rgb": self.rgb.tolist()},
                "measurables": MEASURABLES, "units": {"t": T("mm"), "x": T("mm")}, "actions": [],
                "scene3d": {"box": box, "units": T("mm"), "objects": [], "layers": [],
                            "coord_names": [T("x × 25"), T("y × 25"), "z"],
                            "planes": {"max": 0, "center": [0.0, 0.0, z_end / 2],
                                       "defaults": {"1": [0, 1, 0], "2": [1, 0, 0], "3": [0, 0, 1]}}}}, \
            {"env": env}

    def advance(self, t_target):
        self.t = float(t_target)  # the screen moves to z = t (an axis point: one call per position)

    def frame(self):
        z = self.t
        img, irr, edges, d = self.image(z)
        w = self.w(z)
        light = float(irr.sum() * d * d)
        light_ref = self.P * math.erf(math.sqrt(2.0) * HALF / w) ** 2
        c = 0.5 * (edges[1:] + edges[:-1])
        mx = irr.sum(axis=0)
        var = float((c * c * mx).sum() / mx.sum()) - d * d / 12.0  # the pixel's own width taken out
        w_img = 2.0 * math.sqrt(var)
        for cid, label, value, ref, tol, unit, note in (
                ("light", T("light in the window"), light, light_ref, 1e-12, T("mW"),
                 T("the image's sum against P·erf(√2·a/w)²")),
                ("spot", T("spot radius from the image"), w_img, w, 1e-5, T("mm"),
                 T("the image's second moment against w(z) of the beam parameter"))):
            self.emit({"type": "check", "t": z, "id": cid, "label": label, "value": value, "ref": ref, "unit": unit,
                       "rel": (value - ref) / ref, "tol": tol, "group": "", "note": note})
        meta = {"z": z, "window": [-HALF, HALF, -HALF, HALF], "n_px": int(img.shape[0]),
                "meas": {"screen_z": z - Z_LENS, "spot_w": w_img, "spot_w_ref": w, "light": light}}
        return meta, {"img": img.astype(np.float32)}

    def max_step(self):
        return None

    @classmethod
    def lab_reference(cls, step_id, fixed, values, reference):
        """The lab's law: the vertex of w² against the screen's position is the focus (``fine``: the lens of 100 mm)."""
        if step_id == "fine" and reference == "focus":
            sim = cls(dict(fixed), 1, lambda *a: None)  # the step's parameters (its preset and fixed values)
            return {"value": sim.z_focus - Z_LENS, "unit": T("mm"), "label": T("the focus behind the lens"),
                    "how": T("closed form of a Gaussian beam through a thin lens"), "kind": "closed form"}
        raise ValueError(T("no law for the step {step}", step=step_id))


_COLS = [{"id": "z", "label": T("z, mm"), "from": "bench"},
         {"id": "w", "label": T("w, mm"), "from": "spot"},
         {"id": "w2", "label": T("w², mm²"), "of": "w", "op": "square"}]
_AXIS = {"label": T("Screen"), "unit": T("mm"), "measurable": "screen_z"}

VIZ = {
    "id": "s97_axis_toy", "title": T("A laser beam and a screen for the tests of the axis screens"), "summary": "",
    "purpose": "", "version": "1.0", "schema": SCHEMA, "simulation": Simulation, "audience": "school",
    "section": "optics", "teaser": T("Slide the screen along the beam: the spot shrinks to the focus and grows again."),
    "related": [],
    "curriculum": [{"system": "FRP-OOO-2025-base", "grade": 9}, {"system": "AP2", "unit": 13}],
    "recordings": [{"id": "sweep", "preset": "bench", "seconds": 4, "fps": 5, "speed": None, "seed": 1, "poster": 2.0,
                    "quantize": {"frame.img": "rgb6", "header.env": "u16"}}],
    "screens": [
        {"id": "explore", "kind": "explore", "label": T("Beam and screen"), "preset": "bench", "fixed": {},
         "controls": [{"param": "f_mm", "values": [50.0, 100.0], "default": 100.0, "label": T("Lens"),
                       "unit": T("mm")},
                      {"id": "laser", "label": T("Laser"), "values": ["red", "green"],
                       "labels": [T("red, 632.8 nm"), T("green, 532 nm")], "sets": {"wl_nm": [632.8, 532.0]},
                       "default": "red"}],
         "time": "axis", "axis": _AXIS, "stop": {"frames": "all"},
         "quantize": {"frame.img": "rgb6", "header.env": "u16"}, "overlays": ["envelope", "focus"], "traces": 0,
         "readouts": ["screen_z", "spot_w", "light"]},
        {"id": "lab", "kind": "lab",
         "instruments": {
             "bench": {"kind": "readout", "label": T("Bench scale"), "unit": "mm", "division": 0.1,
                       "reads": "screen_z"},
             "spot": {"kind": "readout", "label": T("Spot gauge"), "unit": "mm", "division": 0.001, "error": 0.002,
                      "reads": "spot_w"}},
         "steps": [{"id": "focus", "atlas": "explore", "title": T("The spot along the beam"),
                    "goal": T("Measure the spot's radius at the screen's positions and find where the focus is"),
                    "instruments": ["bench", "spot"], "columns": _COLS,
                    "plot": {"x": "z", "y": "w2", "fit": "quadratic", "fits": ["quadratic", "line"]},
                    "readouts": ["spot_w"]},
                   {"id": "fine", "title": T("Around the focus, finer"),
                    "goal": T("Find the focus of the 100 mm lens from the vertex of w² against the position"),
                    "preset": "bench", "fixed": {"f_mm": 100.0, "planes": "fine"},
                    "controls": [{"param": "power_mw", "values": [0.5, 1.0], "default": 1.0, "label": T("Laser power"),
                                  "unit": T("mW")}],
                    "time": "axis", "axis": _AXIS, "stop": {"frames": "all"},
                    "quantize": {"frame.img": "rgb6", "header.env": "u16"},
                    "instruments": ["bench", "spot"], "columns": _COLS,
                    "plot": {"x": "z", "y": "w2", "fit": "quadratic", "fits": ["quadratic"]},
                    "laws": [{"x": "z", "y": "w2", "model": "quadratic", "quantity": "vertex",
                              "label": T("the focus: the vertex of w² against z"), "unit": T("mm"),
                              "reference": "focus"}]}],
         "worksheet": {"frp": [{"system": "FRP-OOO-2025-base", "grade": 9,
                                "programme": T("A programme for the tests of the site"),
                                "name": T("Testing the hypothesis: a lens gathers a beam into a focus")}],
                       "goal": T("Find where a lens gathers a laser beam into its focus"),
                       "bench": [T("A laser beam passes a lens 60 mm from the laser; a screen moves along the bench; "
                                   "a bench scale and a spot gauge.")],
                       "procedure": [T("Move the screen, measure the spot's radius at each position and plot its "
                                       "square against the position.")],
                       "record": [T("the table of your readings with their errors"),
                                  T("each fit: the model, the points used, the parameters with their errors")],
                       "record_rows": 8}},
    ],
}
