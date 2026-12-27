# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S36: lenses — the image on a screen (school, FRP grades 9 and 11; design
``lfphys/sources/explore_EX3_lenses_2026-11-29_design.md``, step W-S36a: the bench and the strip, the 2-D view,
Explore «Lens and screen» and Watch «A flash through the lens»; the eye, the 3-D view and Lab work are step W-S36b).

The bench, left to right (``engine/bench.py``): a backlit picture (a spectral transparency, 40 × 40 mm, on a lamp of
2856 K), an iris, one to three lenses whose every surface is convex, flat or concave with its own radius, of a real
glass (the engine's SCHOTT glasses and fused silica, each with its dispersion and absorption), and a screen anywhere
along the bench. What the run computes:

* **mode «strip»** (Explore; an axis screen, EX3 F-L1): the screen's image at every position of the strip, before the
  lens (the picture's light from the whole half-space: ``core.optics.imaging.free_space_planes``, exact) and behind it
  (one trace of exact rays per wavelength, ``imaging.image_planes``: Snell's law at every surface, Fresnel's losses and
  the glass's absorption on every ray, the two-reflection ghosts), in lux, with its light, the blur of the picture's
  centre and the height of the «F»'s image (``imaging.spot``); the school's laws (the paraxial matrices and the
  thin-lens formula, ``theories.approx.ray_optics``) beside them, never in their place. ``axis_values()`` are the
  screen's positions (mm on the bench, from the first lens's middle); ``advance(z)`` moves the screen there; a live
  run, played in time, moves it along the computed positions at ``default_speed`` mm per second (it stays at the last
  position reached: nothing between the computed positions is shown).
* **mode «flash»** (Watch): the same bench and strip, and when the light of a 10 ps flash of the backlight reaches
  every pixel of every screen (the earliest group path n_g L, ``imaging.image_planes(arrival=True)``), and the
  meridional rays with the group path at every vertex: world time in seconds, the light's front on every ray at
  c·t of group path.

In both modes the screens' images are sent once, right after the header, as accumulative messages ``plane`` (``img``:
H × W × 3 linear sRGB in lux; the flash's also ``arr``: the earliest group path per pixel, mm); a frame names the
plane it shows (``k``) and carries the readouts, so a live run's record holds every image once.

No law parameter (school, rule 4). The glasses (the owner's decision of 2026-12-04): the engine's catalogue of real
glasses, each named, and the «model glass» of a chosen n_d and V_d, an idealisation listed among the header's
approximations wherever a lens is of it (``engine/bench.py`` ``GLASSES``, ``MODEL_GLASS``).
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.i18n import T, text_of
from lfviz.errors import Refusal
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from .engine import bench as B
from .engine import eye_bench as EB
from .eye_world import ACC_LABELS, EYE_PARAMS, MEASURABLES_EYE, EyeSimulation

MODES = {"strip": T("the screens along the bench"), "flash": T("a flash of the backlight"),
         "eye": T("the eye looking at the picture")}
LIGHTS = {"white": T("white"), "green": T("through the green filter")}
PICTURES = {"chart": T("the chart"), "lamp": T("a small lamp (a disc of 3 mm)")}
STRIPS = {"bench": T("the bench's positions"), "fine": T("every half millimetre around the image")}
QUALITY = {"atlas": T("1152 rays per pixel and wavelength"), "preview": T("288 rays per pixel and wavelength (a "
                                                                          "quicker, noisier preview)")}


def _lens_schema(k: int) -> list[Param]:
    show = {"n_lenses": [n for n in range(k, B.MAX_LENSES + 1)]} if k > 1 else None
    front, r1, back, r2, t, diam, glass, gap = B.DEFAULT_LENS
    g = T("Lens {k:d}", k=k)
    out = [Param(f"l{k}_front", T("Lens {k:d}: side to the picture", k=k), "select", front, group=g,
                 options=list(B.SHAPES.items()), show_if=show),
           Param(f"l{k}_r1", T("Lens {k:d}: radius of the side to the picture", k=k), "float", r1, group=g,
                 unit=T("mm"), min=5.0, max=5000.0, show_if=show),
           Param(f"l{k}_back", T("Lens {k:d}: side to the screen", k=k), "select", back, group=g,
                 options=list(B.SHAPES.items()), show_if=show),
           Param(f"l{k}_r2", T("Lens {k:d}: radius of the side to the screen", k=k), "float", r2, group=g,
                 unit=T("mm"), min=5.0, max=5000.0, show_if=show),
           Param(f"l{k}_t", T("Lens {k:d}: thickness in the middle", k=k), "float", t, group=g, unit=T("mm"),
                 min=0.5, max=40.0, show_if=show),
           Param(f"l{k}_diam", T("Lens {k:d}: clear diameter", k=k), "float", diam, group=g, unit=T("mm"), min=5.0,
                 max=60.0, show_if=show),
           Param(f"l{k}_glass", T("Lens {k:d}: glass", k=k), "select", glass, group=g,
                 options=list(B.GLASSES.items()), show_if=show,
                 help=T("A real glass: its refractive index and its absorption at every wavelength from the "
                        "manufacturer's data (SCHOTT) or the published formula (fused silica, Malitson). The model "
                        "glass is an idealisation, not a real material: its index follows from the n_d and the Abbe "
                        "number V_d you choose (Buchdahl's dispersion formula), without absorption.")),
           Param(f"l{k}_nd", T("Lens {k:d}: model glass, n_d", k=k), "float", B.MODEL_DEFAULT[0], group=g,
                 min=1.40, max=2.00, show_if={**(show or {}), f"l{k}_glass": [B.MODEL_GLASS]},
                 help=T("The model glass's refractive index at the helium d line, 587.6 nm.")),
           Param(f"l{k}_vd", T("Lens {k:d}: model glass, Abbe number V_d", k=k), "float", B.MODEL_DEFAULT[1], group=g,
                 min=20.0, max=90.0, show_if={**(show or {}), f"l{k}_glass": [B.MODEL_GLASS]},
                 help=T("The model glass's Abbe number V_d = (n_d − 1)/(n_F − n_C): the smaller, the stronger its "
                        "dispersion (a crown about 60, a dense flint about 25)."))]
    if k > 1:
        out.append(Param(f"l{k}_gap", T("Lens {k:d}: distance from the previous lens (middle to middle)", k=k),
                         "float", gap, group=g, unit=T("mm"), min=1.0, max=1000.0, show_if=show))
    return out


_BENCH = {"mode": "strip", "d_mm": 300.0, "iris_mm": 10.0, **B.set_params("biconvex")}
SCHEMA = Schema([
    Param("mode", T("What is computed"), "select", "strip", options=list(MODES.items())),
    Param("d_mm", T("Picture from the lens"), "float", 300.0, unit=T("mm"), min=20.0, max=5000.0,
          help=T("The distance of the picture from the middle of the first lens (the bench's zero mark).")),
    Param("iris_mm", T("Iris radius"), "float", 10.0, unit=T("mm"), min=1.0, max=30.0,
          help=T("The iris stands just before the first lens; a radius above the lens's own opens the lens fully.")),
    Param("n_lenses", T("Number of lenses"), "int", 1, min=1, max=B.MAX_LENSES),
    *[p for k in range(1, B.MAX_LENSES + 1) for p in _lens_schema(k)],
    Param("quality", T("Rays"), "select", "atlas", options=list(QUALITY.items())),
    Param("light", T("Light"), "select", "white", options=list(LIGHTS.items()),
          help=T("The lamp's white light, or through a green filter: a band of 30 nm around 535 nm (a smooth curve, "
                 "an idealisation of a real filter).")),
    Param("picture", T("The picture"), "select", "chart", options=list(PICTURES.items())),
    Param("strip", T("Screen positions"), "select", "bench", options=list(STRIPS.items())),
    *EYE_PARAMS,
], presets={
    "bench": {"label": T("A biconvex lens, the picture at 300 mm"), "params": dict(_BENCH)},
    "flash": {"label": T("A flash through the lens"), "params": {**_BENCH, "mode": "flash"}},
    "eye": {"label": T("The eye and the picture"), "params": {**_BENCH, "mode": "eye", "eye_axis": "accommodation"}},
    "far": {"label": T("A far picture: the focal length"), "params": {**_BENCH, "d_mm": 3000.0, "strip": "fine"}},
    "glasses": {"label": T("The eye and glasses"),
                "params": {**_BENCH, "mode": "eye", "eye_scene": "far", "eye_axis": "spectacles",
                           "accommodation": "0", "pupil_mm": 3.0}},
})
MEASURABLES = [
    {"id": "screen_z", "label": T("Screen from the lens"), "unit": T("mm")},
    {"id": "light", "label": T("Light on the screen"), "unit": T("mlm")},
    {"id": "light_c", "label": T("Light on the screen's central 5 mm"), "unit": T("mlm")},
    {"id": "blur", "label": T("Blur of the picture's centre (RMS)"), "unit": T("mm")},
    {"id": "image_h", "label": T("Height of the «F» on the screen"), "unit": T("mm")},
    {"id": "picture_h", "label": T("Height of the «F» on the picture"), "unit": T("mm")},
    {"id": "d_best", "label": T("Sharpest image"), "unit": T("mm"), "ref": "d_par", "ref_label": T("paraxial")},
    {"id": "d_par", "label": T("Paraxial image"), "unit": T("mm")},
    {"id": "d_thin", "label": T("Image by the thin-lens formula"), "unit": T("mm")},
    {"id": "m_img", "label": T("Magnification"), "ref": "m_par", "ref_label": T("paraxial")},
    {"id": "m_par", "label": T("Paraxial magnification")},
    {"id": "f_lens", "label": T("Focal length"), "unit": T("mm"), "ref": "f_thin",
     "ref_label": T("thin-lens formula")},
    {"id": "f_thin", "label": T("Focal length by the thin-lens formula"), "unit": T("mm")},
    {"id": "trans", "label": T("Light through the lenses, of what enters the iris"), "unit": "%"},
]


def _r(x, digits: int = 7):
    """A value only drawn or shown, to ``digits`` significant digits (the atlases' size)."""
    if x is None or not math.isfinite(float(x)):
        return None
    return float(f"{float(x):.{digits}g}")


class Simulation(BaseSimulation):
    default_speed = 20.0  # strip, played in time: mm of the bench per second
    speed_range = (1.0, 400.0)

    def __new__(cls, params=None, seed=1, emit=None):
        """The eye's world (mode «eye», ``eye_world.EyeSimulation``) or the bench's (RULES §10, «A different
        simulation per set-up»)."""
        if cls is Simulation and isinstance(params, dict) and params.get("mode") == "eye":
            return EyeSimulation(params, seed, emit)
        return super().__new__(cls)

    @classmethod
    def lab_reference(cls, step_id, fixed, values, reference=None):
        from .lab import lab_reference  # noqa: PLC0415
        return lab_reference(step_id, fixed, values, reference)

    @classmethod
    def check_params(cls, params):
        if params.get("mode") == "eye":
            return EyeSimulation.check_params(params)
        try:
            B.build(params)
        except B.BenchError as e:
            raise Refusal(e.text, e.hint) from None

    @classmethod
    def estimate_bytes(cls, params):
        """The strip's memory (``bench.memory_estimate``) for this set-up's screens behind the lenses (their positions
        cost a paraxial computation and a scan of spots: well under a second)."""
        if params.get("mode") == "eye":
            return EyeSimulation.estimate_bytes(params)
        try:
            b = B.build(params)
            laws = B.school_laws(b)
            _before, behind = B.screen_positions(b, laws, B.smallest_blur(b, laws), params.get("strip") == "fine")
        except (B.BenchError, ValueError):
            return None  # refused by check_params, with its own words
        flash = params.get("mode") == "flash"
        return (B.memory_estimate(len(behind), flash), T("the images of the screens"),
                T("fewer lenses or a nearer image"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.mode = p.get("mode", "strip")
        try:
            self.bench = B.build(p)
        except B.BenchError as e:
            raise Refusal(e.text, e.hint) from None
        self.laws = B.school_laws(self.bench)
        self.best = B.smallest_blur(self.bench, self.laws, seed=self.seed)
        self.before, self.behind = B.screen_positions(self.bench, self.laws, self.best, p.get("strip") == "fine")
        self.positions = self.before + self.behind
        self.z_end = self.positions[-1] + 10.0
        self.fan = B.fans(self.bench, self.z_end)
        self._compute()
        self.t = self.positions[0] if self.mode == "strip" else 0.0
        self.shown = None
        if self.mode == "flash":  # world seconds per played second: the light crosses the bench in about 2 ns
            self.default_speed = 8e-11
            self.speed_range = (1e-13, 1e-8)

    # --- the computation ------------------------------------------------------------------------------------------
    def _compute(self):
        b = self.bench
        flash = self.mode == "flash"
        rays = B.RAYS.get(self.params.get("quality", "atlas"), B.RAYS["atlas"])
        st = B.trace_strip(b, self.behind, rays=rays, seed=B.seed_of(self.seed, self.params, 1), arrival=flash)
        wy = B.luminous_weights(b["lams"])
        Ey = np.einsum("zlyx,l->zyx", st["E"], wy)
        hy = np.einsum("zlyx,l->zyx", st["half"], wy)
        cen, rms = B.white_spots(b, [(0.0, 0.0), *B.F_MARKS], self.behind, seed=self.seed)
        self.st_info = {k: st[k] for k in ("flux_out", "flux_launched", "flux_ghost", "fates")}
        self.airy = B.airy_radius(b, self.laws)
        planes = []
        fs = B.free_space(b, self.before)
        for z, pl in zip(self.before, fs["planes"]):
            img = B.to_rgb(pl["E"], b["lams"]).astype(np.float32)
            d = {"z": z, "kind": "free", "n": pl["n"], "img": img, "err": None,
                 "light": float((pl["flux"] * wy).sum() * 1e-3), "blur": None, "image_h": pl["image_h"],
                 "light_c": B.central_light(pl["E"], wy)}
            if flash:
                d["arr"] = B.free_arrival(b, z, pl["n"]).astype(np.float32)
            planes.append(d)
        self.kernel_share = [float(v) for v in fs["kernel_share"]]
        lum = (st["flux_window"] * wy).sum(axis=1) * 1e-3  # W/nm·mm² × lm/W·nm → mlm (1e-6 m² × 1e3)
        for iz, z in enumerate(self.behind):
            n, err = B.choose_resolution(Ey[iz], hy[iz], float(rms[0, iz]))
            k = B.BASE // n
            E = B._block(st["E"][iz], k) / (k * k)
            d = {"z": z, "kind": "lens", "n": n, "img": B.to_rgb(E, b["lams"]).astype(np.float32), "err": err,
                 "light": float(lum[iz]), "blur": float(rms[0, iz]),
                 "image_h": float(abs(cen[1, iz, 1] - cen[2, iz, 1])), "light_c": B.central_light(st["E"][iz], wy)}
            if flash:
                d["arr"] = B._block(st["arrival"][iz], k, "min").astype(np.float32)
            planes.append(d)
        self.planes = planes
        fl = float((st["flux_launched"] * wy).sum())  # the picture's own light, weighted by the eye's sensitivity
        self.trans = 100.0 * float((st["flux_out"] * wy).sum()) / fl if fl > 0 else None
        zb = self.best["z_best"]
        self.m_img = None
        if zb is not None:
            c2, _ = B.white_spots(b, B.F_MARKS, [zb], seed=self.seed + 1)
            self.m_img = float((c2[0, 0, 1] - c2[1, 0, 1]) / (B.F_MARKS[0][1] - B.F_MARKS[1][1]))
        self.lam_ghost = float(b["lams"][4])  # the middle of the nine: 560 nm in white light, 535 nm in green
        self.ghost_share = float(st["flux_ghost"][4] / st["flux_out"][4]) if st["flux_out"][4] > 0 else 0.0

    def engine_modules(self):
        glasses = sorted({ln["glass"] for ln in self.bench["lenses"]} - {B.MODEL_GLASS})  # the model glass: in rays
        return ["core.optics.rays", "core.optics.imaging", "core.optics.interfaces", "core.optics.materials",
                "core.optics.radiation", "theories.approx.ray_optics", "tools.colour",
                *[f"core.data:{g}" for g in glasses]]

    # --- messages ---------------------------------------------------------------------------------------------------
    def _lens_info(self):
        out = []
        for ln in self.bench["lenses"]:
            med = ln["medium"]
            n_d, nF, nC = (float(med.n(lam)) for lam in (B.LAM_D, 486.1327, 656.2725))
            out.append({"k": ln["k"], "z_front": ln["z_front"], "z_mid": ln["z_mid"], "t": ln["t"], "semi": ln["semi"],
                        "R1": ln["R1"] if math.isfinite(ln["R1"]) else None,
                        "R2": ln["R2"] if math.isfinite(ln["R2"]) else None,
                        "glass": B.GLASSES[ln["glass"]], "model": bool(getattr(med, "idealised", False)),
                        "n_d": _r(n_d),
                        "V_d": _r((n_d - 1) / (nF - nC), 4),
                        "outline": [[_r(z, 6), _r(y, 6)] for z, y in B.lens_outline(ln)]})
        return out

    def header(self):
        b, L = self.bench, self.laws
        approx = [
            T("the picture: a transparency on a diffuser (Lambertian), its three filters smooth curves and its lamp a "
              "black body at 2856 K (the bench's definitions), its white set to 1000 cd/m²"),
            T("nine wavelengths, 440 to 680 nm by 30 nm; the colours by the CIE 1931 functions, colours outside sRGB "
              "brought to its edge"),
            T("the Fresnel losses for unpolarised light as the mean of the s and p products along each ray (exact for "
              "rays in the plane of the axis; for skew rays within 4.5·10⁻⁵, measured in the engine's tests)"),
            T("uncoated lenses; ghosts of two reflections traced, of more reflections (below 3·10⁻⁶ of the light) not"),
            T("the lenses' mounts opaque; the glasses' indices relative to air, the bench's air n = 1; the "
              "micro-roughness of the polish and dust not modelled"),
            T("geometric optics: the Airy radius stays below a quarter of a pixel of the screen (checked)"),
        ]
        if self.before:
            approx.append(T("the readout of the «F»'s height on a screen before the lens is the picture's own "
                            "{h:g} mm, not an image's: there the light of every point spreads symmetrically about it, "
                            "so the centres of the light of the F's two ends stay where they are; behind the lens it "
                            "is the distance between the traced centres of that light",
                            h=abs(B.F_MARKS[0][1] - B.F_MARKS[1][1])))
        for ln in self.bench["lenses"]:
            if getattr(ln["medium"], "idealised", False):  # the model glass: the engine's own words of what it is
                info = ln["medium"].info()
                approx.append(T("lens {k:d}: a model glass of n_d {nd:.4f} and V_d {vd:.2f}, an idealisation, not a "
                                "real material: {what}; {law}", k=ln["k"], nd=ln["nd"], vd=ln["vd"],
                                what=info["idealisation"], law=info["law"]))
            elif ln["glass"] == "sio2_malitson":
                approx.append(T("lens {k:d}: fused silica's absorption is not in the engine's data (none counted)",
                                k=ln["k"]))
        h = {
            "title": T("Lenses: the image on a screen"),
            "text": T("A backlit picture, an iris, the lenses and a screen along the bench. The light from every point "
                      "of the picture is traced through the real lenses by Snell's law at every surface, with the "
                      "losses by reflection and absorption, at nine wavelengths; the screen's image at every position "
                      "is where that light lands. The thin-lens formula and the paraxial image are shown beside it as "
                      "the school's law."),
            "mode": self.mode,
            "bench": {"lenses": self._lens_info(), "iris": {"z": _r(b["iris"]["z"]), "a": b["iris"]["a"]},
                      "picture": {"z": b["z_pic"], "size": B.PICTURE_SIZE, "d": b["d"]},
                      "window": B.WINDOW, "z_end": _r(self.z_end), "z_back": _r(b["z_back"]),
                      "positions": self.positions, "before": len(self.before),
                      "fan_points": list(B.FAN_POINTS),
                      "laws": {"z_par": _r(L["z_par"]), "m_par": _r(L["m_par"]), "virtual": L["virtual"],
                               "z_thin": _r(L["z_thin"]), "m_thin": _r(L["m_thin"]), "efl": _r(L["efl"]),
                               "f_thin": _r(L["f_thin"]),
                               "z_F": _r(L["z_F"]), "z_Fp": _r(L["z_Fp"]), "z_H": _r(L["z_H"]),
                               "z_Hp": _r(L["z_Hp"])},
                      "z_best": _r(self.best["z_best"]), "ghost_share": _r(self.ghost_share, 4)},
            "measurables": MEASURABLES if self.mode == "strip" else [],
            "units": ({"t": T("mm"), "x": T("mm")} if self.mode == "strip" else
                      {"t": T("s"), "x": T("mm"), "t_show": {"unit": T("ns"), "s": 1e-9}}),
            "approximations": approx, "actions": [],
            "scene3d": B.scene3d(b["z_pic"] - 5.0, self.z_end),
        }
        pic = B.to_rgb(B.picture_radiance(b["lams"], b["light"], b["picture"]) * math.pi, b["lams"],
                       axis=0).astype(np.float32)  # π L: the exitance, lux
        blobs = {"picture": pic, "rays": self.fan["pts"]}
        h["bench"]["ray_point"] = self.fan["point"].tolist()
        h["bench"]["ray_lam"] = self.fan["lam"].tolist()
        if self.mode == "flash":
            blobs["gp"] = self.fan["gp"]
            h["bench"]["flash_ps"] = 10.0
        return h, blobs

    def _check(self, cid, label, value, ref, unit, note, tol=None, ok=None, info=False, t=None):
        rel = None
        if ref is not None and value is not None and ref != 0 and ok is None:
            rel = (value - ref) / abs(ref)
        d = {"type": "check", "t": self.t if t is None else t, "id": cid, "label": label, "value": value, "ref": ref,
             "unit": unit, "rel": rel, "tol": tol, "group": "", "note": note}
        if ok is not None:
            d["ok"] = bool(ok)
        if info:
            d["info"] = True
        self.emit(d)

    def after_header(self):
        b, L = self.bench, self.laws
        # the screens' images, once: the set-up's computed strip (a frame names the one it shows)
        for k, pl in enumerate(self.planes):
            blobs = {"img": pl["img"], **({"arr": pl["arr"]} if self.mode == "flash" else {})}
            self.emit({"type": "plane", "t": self.t, "k": k, "z": pl["z"], "kind": pl["kind"], "n": pl["n"],
                       "window": [-B.WINDOW / 2, B.WINDOW / 2, -B.WINDOW / 2, B.WINDOW / 2]}, blobs)
        # the paraxial limit of the exact rays against the matrices (the image distance from the last vertex)
        za = B.near_axis_focus(b)
        z_last = b["system"].surfaces[-1].z
        self._check("paraxial", T("image of near-axis real rays"), za - z_last, L["z_par"] - z_last, T("mm"),
                    T("two exact rays 10⁻³ of the iris's radius from the axis, d line, against the paraxial matrices; "
                      "the difference is the aberration of such rays, of order 10⁻⁷"), tol=1e-5)
        if "f_gullstrand" in L:
            self._check("gullstrand", T("focal length: matrices and Gullstrand's formula"), L["efl"],
                        L["f_gullstrand"], T("mm"),
                        T("1/f = (n − 1)[1/R₁ − 1/R₂ + (n − 1)t/(nR₁R₂)], n = {n:.6f} at the d line", n=L["n_d"]),
                        tol=1e-12)
        w, wref = B.axial_weight(b, 560.0)
        self._check("axial_light", T("light along the axis through the lenses"), w, wref, "",
                    T("the traced weight against Π(1 − ((n − 1)/(n + 1))²)² · τᵢ: Fresnel's normal reflection at "
                      "every surface and the glass's absorption over the centre thickness, 560 nm"), tol=1e-12)
        if self.airy is not None:  # against the finest pixel shown behind the lenses
            finest = max(pl["n"] for pl in self.planes if pl["kind"] == "lens")
            q = self.airy / (B.WINDOW / finest)
            self._check("airy", T("Airy radius over the screen's pixel"), q, None, "",
                        T("the Airy radius {r:.3g} µm at {lam:g} nm (the longest wavelength of the light) over the "
                          "finest pixel shown, {p:.3g} µm: diffraction is negligible below a quarter of a pixel, and "
                          "the geometric image holds",
                          r=self.airy * 1e3, lam=float(b["lams"][-1]), p=B.WINDOW / finest * 1e3), ok=q < 0.25)
        self._check("thin_lens", T("image: thin-lens formula and paraxial"), L["z_thin"], L["z_par"], T("mm"),
                    T("the school's thin-lens formula with the lensmaker's f, distances from each lens's middle, "
                      "against the paraxial image of the thick lenses: shown for information"), info=True)
        if self.best["z_best"] is not None:
            self._check("best_focus", T("smallest blur and the paraxial image"), self.best["z_best"], L["z_par"],
                        T("mm"), T("where the white light of the picture's centre is gathered most tightly, against "
                                   "the paraxial image (spherical aberration and colour move it): for information"),
                        info=True)
        if len(b["lenses"]) == 1:
            n = float(b["lenses"][0]["medium"].n(self.lam_ghost))
            R0 = ((n - 1) / (n + 1)) ** 2
            self._check("ghost", T("ghost light (two reflections), of the light through the lens"), self.ghost_share,
                        R0 * R0, "",
                        T("traced at {lam:g} nm against R² at normal incidence at the same wavelength; the ghost's "
                          "rays are partly stopped by the rims: for information", lam=self.lam_ghost), info=True)
        if self.mode == "flash":
            dl, dref = B.glass_delay(b, 550.0)
            self._check("glass_delay", T("delay of the axial ray by the glass"), dl * 1e12, dref * 1e12, T("ps"),
                        T("the traced group path less the length, over c, against Σ(n_g − 1)t/c with n_g = n − λ "
                          "dn/dλ at 550 nm"), tol=1e-9)
            g = self.fan["gpl_engine"]
            ok = np.isfinite(g)
            diff = float(np.max(np.abs(self.fan["gp_last"][ok] - g[ok]))) if ok.any() else 0.0
            self._check("fan_paths", T("group paths of the drawn rays"), diff, None, T("mm"),
                        T("each drawn ray's group path summed segment by segment against the engine's trace: the "
                          "largest difference"), ok=diff < 1e-9)

    def _plane_at(self, z: float) -> int:
        k = int(np.searchsorted(np.asarray(self.positions), z, side="right")) - 1
        return max(0, min(len(self.positions) - 1, k))

    def advance(self, t_target):
        self.t = float(t_target)

    def frame(self):
        if self.mode == "flash":
            return {"front": _r(self.t * B.C_MM_S)}, {}
        k = self._plane_at(self.t)
        pl = self.planes[k]
        if k != self.shown:
            self.shown = k
            if pl["err"] is not None:
                self._check("sampling", T("sampling error of the image"), pl["err"], None, "",
                            T("the relative rms difference of the two independent halves of the rays on the lit "
                              "pixels, at the shown {n:d}²: within 3 %", n=pl["n"]), ok=pl["err"] <= B.SAMPLING_TOL)
        L = self.laws
        meas = {"screen_z": pl["z"], "light": _r(pl["light"], 6), "light_c": _r(pl["light_c"], 6),
                "picture_h": 24.0,
                "blur": _r(pl["blur"], 6),
                "image_h": _r(pl["image_h"], 6), "d_best": _r(self.best["z_best"], 6), "d_par": _r(L["z_par"]),
                "d_thin": _r(L["z_thin"]), "m_img": _r(self.m_img, 6), "m_par": _r(L["m_par"]),
                "f_lens": _r(L["efl"]), "f_thin": _r(L["f_thin"]), "trans": _r(self.trans, 6)}
        return {"z": pl["z"], "k": k, "kind": pl["kind"], "n_px": pl["n"], "meas": meas}, {}

    def axis_values(self):
        if self.mode != "strip":
            raise ValueError("a flash is a recording in time, not an axis")
        return list(self.positions)

    def max_step(self):
        return None


# --- the screens (design §2.3, §2.4) ----------------------------------------------------------------------------------
_SET_IDS = list(B.LENS_SETS)
_LENS_CONTROL = {
    "id": "lens", "label": T("Lens"), "values": _SET_IDS, "labels": [B.LENS_SETS[s]["label"] for s in _SET_IDS],
    "sets": {k: [B.set_params(s)[k] for s in _SET_IDS] for k in B.set_params("biconvex")},
    "default": "biconvex"}
_AXIS = {"label": T("Screen"), "unit": T("mm"), "measurable": "screen_z"}
_QUANT = {"plane.img": "rgb6", "header.picture": "rgb6"}
_FLASH_SPEEDS = (1.6e-10, 6e-12, 5.2e-11)  # world seconds per played second: to the lens, through it, beyond
_SCENE_IDS = ["direct", "mag80", "mag90", "aerial", "screen"]
_SCENE_CONTROL = {"id": "scene", "label": T("The eye looks at"), "values": _SCENE_IDS,
                  "labels": [EB.SCENES[k]["label"] for k in _SCENE_IDS], "sets": {"eye_scene": _SCENE_IDS},
                  "default": "direct"}
_LIGHT_CONTROL = {"id": "filter", "label": T("Light"), "values": ["white", "green"],
                  "labels": [LIGHTS["white"], LIGHTS["green"]], "sets": {"light": ["white", "green"]},
                  "default": "white"}
_QUANT_EYE = {"retina.img|field": "rgb6", "header.picture": "rgb6"}

# --- Lab work «Lenses» (design §2.5): a bench, nothing hidden, no grading ----------------------------------------------
# The texts of STEPS and WORKSHEET and their translations are Site Materials: CC BY-NC-SA 4.0 (LICENSE.md §1 item 8,
# §9); the code around them LicenseRef-lfphys-Research-1.0.
INSTRUMENTS = {
    "picture_scale": {"kind": "readout", "label": T("Bench scale: the picture"), "unit": "mm", "division": 1,
                      "error": 0.5, "reads": "control:d_mm",
                      "error_note": T("the picture's distance from the lens holder's mark, the lens's middle")},
    "bench_scale": {"kind": "readout", "label": T("Bench scale: the screen"), "unit": "mm", "division": 1,
                    "error": 0.5, "reads": "screen_z",
                    "error_note": T("the screen's distance from the lens holder's mark, the lens's middle")},
    "screen_ruler": {"kind": "readout", "label": T("Ruler on the screen: the «F»'s height"), "unit": "mm",
                     "division": 1, "error": 0.5, "reads": "image_h"},
    "picture_height": {"kind": "readout", "label": T("The «F»'s height on the picture"), "unit": "mm",
                       "division": 0.1, "error": 0.0, "reads": "picture_h",
                       "error_note": T("printed on the transparency")},
    "eye_scale": {"kind": "readout", "label": T("The eye's extra length"), "unit": "mm", "division": 0.1,
                  "error": 0.0, "reads": "eye_length", "error_note": T("a set-up of the model eye")},
    "lens_box": {"kind": "readout", "label": T("Spectacle lens"), "unit": "D", "division": 0.25, "error": 0.0,
                 "reads": "lens_power", "error_note": T("the lens's power is marked on it")},
    "retina_blur": {"kind": "readout", "label": T("Blur on the retina (RMS)"), "unit": "µm", "division": 0.1,
                    "error": 0.1, "reads": "retina_blur",
                    "error_note": T("the white light's spot of the picture's centre on the retina, from the exact "
                                    "rays")},
}
_D, _DP = {"id": "d", "label": T("d, mm"), "from": "picture_scale"}, {"id": "dp", "label": T("d′, mm"),
                                                                       "from": "bench_scale"}
STEPS = [
    {"id": "images", "atlas": "explore", "title": T("The image with a converging lens"),
     "goal": T("Put the picture at each distance from the biconvex lens, move the screen to the sharpest image and "
               "write the distances, the image's height and what the image is like: upright or inverted, larger or "
               "smaller, real or none."),
     "hint": T("with the picture nearer than the focal length no screen shows a sharp image: the light only spreads "
               "behind the lens"),
     "instruments": ["picture_scale", "bench_scale", "screen_ruler"],
     "columns": [_D, _DP, {"id": "h", "label": T("h′, mm"), "from": "screen_ruler"},
                 {"id": "G", "label": T("Γ = h′/24"), "expr": "h / 24"}],
     "plot": {"x": "d", "y": "dp", "fit": "quadratic", "fits": ["quadratic", "line"]},
     "readouts": ["screen_z", "blur", "image_h"]},
    {"id": "far", "title": T("The focal length from a far picture"),
     "goal": T("Put the picture 1, 3 and 5 m from the lens, find the sharpest image and take its distance as the "
               "focal length; then compute f by the lens formula from the same readings. Do it with the iris open "
               "and at 10 mm, in white light and through the green filter."),
     "hint": T("a far picture is not infinitely far: its image lies beyond the focus by f²/(d − f); the lens formula "
               "takes the distance into account; a thick lens's principal planes are not at its middle"),
     "preset": "far", "fixed": {"strip": "fine"},
     "controls": [{"param": "d_mm", "values": [1000.0, 3000.0, 5000.0], "default": 3000.0,
                   "label": T("Picture from the lens"), "unit": T("mm")},
                  {"param": "iris_mm", "values": [10.0, 25.0], "default": 10.0, "label": T("Iris radius"),
                   "unit": T("mm")},
                  _LIGHT_CONTROL],
     "time": "axis", "axis": _AXIS, "stop": {"frames": "all"}, "quantize": _QUANT,
     "instruments": ["picture_scale", "bench_scale"],
     "columns": [_D, _DP, {"id": "inv_d", "label": T("1/d, 1/mm"), "of": "d", "op": "inverse"},
                 {"id": "f1", "label": T("f₁ = d′, mm"), "expr": "dp"},
                 {"id": "f2", "label": T("f₂ = d·d′/(d + d′), mm"), "expr": "d * dp / (d + dp)"},
                 {"id": "D", "label": T("D = 1000/f₂, dioptres"), "expr": "1000 / f2"}],
     "plot": {"x": "inv_d", "y": "f1", "fit": "line", "fits": ["line", "line0"]},
     "laws": [{"x": "inv_d", "y": "f1", "model": "line", "quantity": "intercept",
               "label": T("f₁ for an infinitely far picture"), "unit": T("mm"), "reference": "f_far"}],
     "readouts": ["screen_z", "blur", "light_c"]},
    {"id": "formula", "atlas": "explore", "title": T("The lens formula"),
     "goal": T("With the biconvex lens and the iris at 10 mm, find the sharpest image for each distance of the "
               "picture, plot 1/d′ against 1/d and fit a line: its intercept is 1/f and its slope −1 for a thin "
               "lens."),
     "hint": T("the distances are read from the lens's middle; a thick lens's principal planes are not there"),
     "instruments": ["picture_scale", "bench_scale"],
     "columns": [_D, _DP, {"id": "inv_d", "label": T("1/d, 1/mm"), "of": "d", "op": "inverse"},
                 {"id": "inv_dp", "label": T("1/d′, 1/mm"), "of": "dp", "op": "inverse"},
                 {"id": "D", "label": T("1/d + 1/d′, 1/mm"), "expr": "inv_d + inv_dp"}],
     "plot": {"x": "inv_d", "y": "inv_dp", "fit": "line", "fits": ["line"]},
     "laws": [{"x": "inv_d", "y": "inv_dp", "model": "line", "quantity": "intercept", "label": T("1/f"),
               "unit": T("1/mm"), "reference": "inv_f"},
              {"x": "inv_d", "y": "inv_dp", "model": "line", "quantity": "slope",
               "label": T("the slope of 1/d′ against 1/d"), "unit": "", "reference": "slope"}],
     "readouts": ["screen_z", "blur"]},
    {"id": "magnification", "atlas": "explore", "title": T("The magnification"),
     "goal": T("Measure the «F»'s height on the screen at the sharpest image for each distance and plot the "
               "magnification Γ = h′/h against d′/d."),
     "hint": T("for a thin lens Γ = d′/d: a line through the origin with the slope 1; against d/d′ the points lie "
               "on a hyperbola"),
     "instruments": ["picture_scale", "bench_scale", "screen_ruler", "picture_height"],
     "columns": [_D, _DP, {"id": "h", "label": T("h′, mm"), "from": "screen_ruler"},
                 {"id": "h0", "label": T("h, mm"), "from": "picture_height"},
                 {"id": "G", "label": T("Γ = h′/h"), "expr": "h / h0"},
                 {"id": "r", "label": T("d′/d"), "expr": "dp / d"},
                 {"id": "q", "label": T("d/d′"), "expr": "d / dp"}],
     "plot": {"x": "r", "y": "G", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "r", "y": "G", "model": "line0", "quantity": "slope", "label": T("the slope of Γ against d′/d"),
               "unit": "", "reference": "slope_one"}],
     "readouts": ["screen_z", "image_h"]},
    {"id": "glasses", "title": T("The eye and glasses"),
     "goal": T("An eye longer than the normal one by 0 to 1.5 mm looks at the picture 5 m away. For each eye, put the "
               "spectacle lenses −4 … 0 D before it and find the lens that makes the retinal image sharpest, with the "
               "accommodation relaxed and then free."),
     "hint": T("the optometrist's rule: the weakest lens that gives a sharp image with the eye relaxed; a stronger one "
               "is also sharp when the eye accommodates"),
     "preset": "glasses", "fixed": {},
     "controls": [{"param": "eye_extra", "values": [0.0, 0.5, 1.0, 1.5], "default": 1.0,
                   "label": T("Eye longer by"), "unit": T("mm")},
                  {"param": "pupil_mm", "values": [3.0, 5.0], "default": 3.0, "label": T("Pupil"),
                   "unit": T("mm")},
                  {"id": "relax", "label": T("Accommodation"), "values": ["0", "auto"],
                   "labels": [ACC_LABELS["0"], ACC_LABELS["auto"]], "sets": {"accommodation": ["0", "auto"]},
                   "default": "0"}],
     "time": "axis", "axis": {"label": T("Spectacle lens"), "unit": T("D"), "measurable": "lens_power"},
     "stop": {"frames": "all"}, "quantize": _QUANT_EYE,
     "instruments": ["eye_scale", "lens_box", "retina_blur"],
     "columns": [{"id": "dL", "label": T("ΔL, mm"), "from": "eye_scale"},
                 {"id": "P", "label": T("P, D"), "from": "lens_box"},
                 {"id": "b", "label": T("blur, µm"), "from": "retina_blur"}],
     "plot": {"x": "P", "y": "b", "fit": "quadratic", "fits": ["quadratic", "line"]},
     "laws": [{"x": "P", "y": "b", "model": "quadratic", "quantity": "vertex",
               "label": T("the sharpest lens, the eye longer by {d:g} mm", d=dl), "unit": T("D"),
               "reference": f"p_star_{tag}"} for dl, tag in ((0.0, "0"), (0.5, "05"), (1.0, "10"), (1.5, "15"))],
     "readouts": ["acc", "retina_blur", "lens_power"]},
]
WORKSHEET = {
    "frp": [
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 9, "kind": "lab", "part": "images",
         "name": T("“Obtaining images with a converging lens”")},
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 9, "kind": "lab", "part": "far",
         "name": T("“Determining the focal length and the optical power of a converging lens”")},
        {"system": "FRP-SOO-2025-base", "programme": T("Russian federal programme, basic level, grades 10–11 (2025)"),
         "grade": 11, "kind": "lab", "part": "magnification",
         "name": T("“Studying the properties of images in lenses”")},
    ],
    "goal": T("Find where and how a lens forms images: their kind, distance and size, the lens's focal length and "
              "optical power, the magnification, and how glasses correct a myopic eye."),
    "bench": [
        T("A backlit picture (a white «F» 24 mm high, three coloured squares and gratings, 40 × 40 mm), an iris and "
          "a lens on an optical bench with a scale in millimetres from the lens holder's mark (the lens's middle), and "
          "a screen that slides along the bench. The default lens: biconvex, N-BK7 glass, radii 100 mm, 8 mm thick, "
          "50 mm across."),
        T("A green filter (a band of 30 nm around 535 nm) can be put before the lamp. Part 4: a model eye (the Arizona "
          "eye) looks at the picture 5 m away through spectacle lenses of −4 … 0 D, 12 mm before the eye."),
    ],
    "procedure": [
        T("Part 1: for each distance of the picture, move the screen to the sharpest image, read d and d′ on the bench "
          "and the «F»'s height on the screen, and write what the image is like. With the picture at 60 mm look for "
          "an image all along the bench."),
        T("Part 2a: with the picture at 1, 3 and 5 m, read the distance of the sharpest image and take it as f; "
          "compute f by the lens formula f = d·d′/(d + d′) from the same readings, and plot f₁ = d′ against 1/d. "
          "Repeat with the iris open and through the green filter."),
        T("Part 2b: plot 1/d′ against 1/d for the distances of part 1 and fit a line: its intercept is 1/f."),
        T("Part 3: plot Γ = h′/h against d′/d and fit a line through the origin; try Γ against d/d′ too."),
        T("Part 4: for each eye, find the lens with the sharpest retinal image with the accommodation at 0, then with "
          "it free; plot the lens's power against the eye's extra length."),
    ],
    "record": [
        T("the table of each part with every reading and its error"),
        T("each plot with its fit: the model, the points used, the parameters with their errors"),
        T("the focal length and the optical power of the lens with their errors, from part 2a and from part 2b"),
        T("your conclusion for each part: what the measurements show, and how the ways of processing them differ"),
    ],
    "record_rows": 12,
    "variants": [
        {"id": "plano", "grade": 9, "label": T("A plano-convex lens, both ways round"),
         "steps": ["formula", "magnification"], "values": {"formula": {"lens": "plano_curved"},
                                                            "magnification": {"lens": "plano_curved"}},
         "text": {"goal": T("Do parts 2b and 3 with the plano-convex lens, its curved side to the picture, then turned "
                            "round, and compare the focal lengths and the sharpness of the images."),
                  "procedure": [T("Measure with the lens «plano-convex N-BK7, curved side to the picture», then «flat "
                                  "side to the picture»; with the iris open compare how sharp the images are.")]}},
        {"id": "flint", "grade": 9, "label": T("A lens of dense flint glass"),
         "steps": ["formula"], "values": {"formula": {"lens": "dense_flint"}},
         "text": {"goal": T("Do part 2b with the biconvex lens of N-SF11 dense flint and compare its focal length and "
                            "the colours of its images with those of the N-BK7 lens.")}},
        {"id": "diverging", "grade": 11, "label": T("A converging and a diverging lens"),
         "steps": ["formula"], "values": {"formula": {"lens": "two"}},
         "text": {"goal": T("Do part 2b with the biconvex lens and the biconcave lens 40 mm behind it, and compare "
                            "the system's optical power with that of the biconvex lens alone.")}},
        {"id": "grade9", "grade": 9, "label": T("Grade 9: images without the formula"),
         "steps": ["images"], "values": {},
         "text": {"goal": T("Do part 1 only: find the images, measure their distances and heights and describe "
                            "them."),
                  "record": [T("the table of distances and heights with their errors"),
                             T("your description of the images at each distance")]}},
    ],
}

VIZ = {
    "id": "s36_lenses",
    "title": T("Lenses: the image on a screen and in the eye"),
    "summary": T("A picture, an iris, real lenses and a screen: the image along the bench computed by exact rays "
                 "through real glasses — its size, its turning over, its blur, its brightness and its colours — "
                 "with the thin-lens formula beside it."),
    "purpose": T("The school's lens bench, computed: move the screen and see where the image forms, how large, how "
                 "sharp and how bright it is, and why the lens formula holds only nearly."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "school",
    "section": "optics",
    "ui": "school",
    "teaser": T("A picture, a lens and a screen: slide the screen and watch the image form, turn over and blur."),
    "curriculum": [{"system": "FRP-OOO-2025-base", "grade": 9}, {"system": "FRP-SOO-2025-base", "grade": 11},
                   {"system": "AP2", "unit": 13}],
    "related": ["u35_optics_bench", "S35", "s35_refraction", "S37", "s37_dispersion", "s34_mirrors", "p05"],
    "recordings": [
        {"id": "flash", "preset": "flash", "seconds": 30, "fps": 20, "speed": _FLASH_SPEEDS[0], "seed": 1,
         "poster": 27.0,
         "script": [{"at": 6.0, "cmd": "speed", "args": {"value": _FLASH_SPEEDS[1]}},
                    {"at": 16.0, "cmd": "speed", "args": {"value": _FLASH_SPEEDS[2]}}],
         "captions": [
             {"at": 0.0, "text": T("The picture flashes for 10 ps: light leaves every point in every direction."),
              "hold": 2.5},
             {"at": 6.0, "text": T("In the glass the light is slower: the middle of the lens, the thickest part, holds "
                                   "it back most, by {ps:.1f} ps for green light. Slow motion: watch the front.",
                                   ps=14.6)},
             {"at": 16.0, "text": T("Behind the lens the light from each point of the picture converges to one "
                                    "point: the image, upside down and reversed.")},
             {"at": 26.0, "text": T("Beyond the image the light spreads again: a screen there shows a blur.")}],
         "quantize": {"plane.img": "rgb6", "plane.arr": "u16", "header.picture": "rgb6"}},
    ],
    "screens": [
        {"id": "watch", "kind": "watch", "recording": "flash"},
        {"id": "explore", "kind": "explore", "label": T("Lens and screen"), "preset": "bench", "fixed": {},
         "controls": [{"param": "d_mm", "values": [60.0, 150.0, 200.0, 300.0, 500.0, 1000.0], "default": 300.0,
                       "label": T("Picture from the lens"), "unit": T("mm")},
                      _LENS_CONTROL,
                      {"param": "iris_mm", "values": [5.0, 10.0, 25.0], "default": 10.0, "label": T("Iris radius"),
                       "unit": T("mm")}],
         "time": "axis", "axis": _AXIS, "stop": {"frames": "all"}, "quantize": _QUANT,
         "overlays": ["rays", "school", "cardinal"], "traces": 0,
         "readouts": ["screen_z", "light", "blur", "d_best", "m_img", "f_lens"]},
        {"id": "eye", "kind": "explore", "label": T("The eye"), "preset": "eye", "fixed": {},
         "controls": [_SCENE_CONTROL,
                      {"param": "pupil_mm", "values": [2.0, 4.0, 6.0], "default": 4.0, "label": T("Pupil"),
                       "unit": T("mm")},
                      _LIGHT_CONTROL],
         "time": "axis", "axis": {"label": T("Accommodation"), "unit": T("D"), "measurable": "acc"},
         "stop": {"frames": "all"}, "quantize": _QUANT_EYE,
         "overlays": ["rays", "school", "cardinal"], "traces": 0,
         "readouts": ["acc", "acc_auto", "angle", "f_retina", "retina_blur", "blur_arcmin"]},
        {"id": "lab", "kind": "lab", "instruments": INSTRUMENTS, "steps": STEPS, "worksheet": WORKSHEET},
    ],
}
