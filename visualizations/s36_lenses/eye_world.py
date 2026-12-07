# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S36's eye (mode «eye»; design ``lfphys/sources/explore_EX3_lenses_2026-11-29_design.md`` §2.4 «The eye», §2.5
part 4, §3.7; EX3 step W-S36b): a model eye (``lfphys.theories.models.eye``: the Arizona eye, or the Navarro eye) on
the bench's axis, looking at the picture directly, through the lens as a magnifier, at the real image in the air or at
the screen, or at the picture 5 m away through a spectacle lens (``engine/eye_bench.py``).

What the run computes: the accommodation (the control's, or «auto»: the A in 0–10 D whose exact rays from the
picture's centre are gathered most tightly on the retina), the retinal image at every wavelength (the chief rays'
map and the wave PSF of the axial point: diffraction, defocus and every aberration, in lux), the same in the visual
field (degrees, upright), the retinal blur of the white light of the picture's centre (exact rays), the F's size on
the retina and the angle it fills. Lab work's part 4 (``eye_axis`` «spectacles»): the frames are the spectacle lenses
of −4 … 0 D, each computed with its own accommodation (an axis screen, EX3 F-L1: the slider chooses the lens).

Messages: the header (the scene: the eye's surfaces, the front optics, the picture; the meridional rays through the
eye), one ``retina`` message per frame after it (blobs ``img``: the retinal image, rows from the top, the retina's +y
up — inverted, as it lies; ``field``: the visual field, upright), and frames naming the one they show (``k``) with the
readouts.
"""

from __future__ import annotations

import functools
import json
import math

import numpy as np

from lfphys.i18n import T
from lfphys.core.optics import rays as R
from lfphys.theories.models import eye as E
from lfviz.errors import Refusal
from lfviz.params import Param
from lfviz.sim import Simulation as BaseSimulation

from .engine import bench as B
from .engine import eye_bench as EB

SPECTACLES = (-4.0, -3.0, -2.0, -1.0, 0.0)  # D: Lab work's part 4 (the axis)
EYE_MODELS = {"arizona": T("the Arizona eye (Schwiegerling 2004)"),
              "navarro": T("the Navarro eye (Escudero-Sanz & Navarro 1999)")}
ACC_LABELS = {"auto": T("auto (the sharpest)"), "0": T("0 D (relaxed)"), "2": T("2 D"), "4": T("4 D"), "8": T("8 D")}
EYE_PARAMS = [
    Param("eye_scene", T("What the eye looks at"), "select", "direct",
          options=[(k, v["label"]) for k, v in EB.SCENES.items()]),
    Param("accommodation", T("Accommodation"), "select", "auto", options=list(ACC_LABELS.items()),
          help=T("How strongly the eye's lens is curved for a near object, in dioptres (0–10 D in the model). «auto»: "
                 "the value at which the run finds the retinal image of the picture's centre sharpest.")),
    Param("pupil_mm", T("Pupil"), "float", 4.0, unit=T("mm"), min=1.0, max=8.0,
          help=T("The entrance pupil's diameter: the iris as seen through the cornea.")),
    Param("eye_model", T("Model eye"), "select", "arizona", options=list(EYE_MODELS.items())),
    Param("eye_extra", T("Eye longer by"), "float", 0.0, unit=T("mm"), min=0.0, max=3.0,
          help=T("The vitreous lengthened: axial myopia (a stated model, not a published myopic eye).")),
    Param("spectacles_D", T("Spectacle lens"), "float", 0.0, unit=T("D"), min=-10.0, max=10.0,
          help=T("A plano lens of N-BK7 12 mm before the cornea, of this back-vertex power; 0: none. A minus lens is "
                 "plano-concave, 2 mm thick at the centre; a plus lens plano-convex, 2 mm thick at the centre or "
                 "thicker, so that its edge stays 1 mm.")),
    Param("eye_axis", T("Frames"), "select", "none",
          options=[("none", T("one view")), ("spectacles", T("the spectacle lenses −4 … 0 D")),
                   ("accommodation", T("the accommodation 0 … 10 D"))]),
]
MEASURABLES_EYE = [
    {"id": "acc", "label": T("Accommodation"), "unit": T("D")},
    {"id": "acc_auto", "label": T("The sharpest accommodation"), "unit": T("D")},
    {"id": "angle", "label": T("The «F» seen at an angle of"), "unit": "°"},
    {"id": "f_retina", "label": T("The «F» on the retina"), "unit": T("mm")},
    {"id": "retina_blur", "label": T("Blur on the retina (RMS)"), "unit": T("µm")},
    {"id": "blur_arcmin", "label": T("Blur, as an angle"), "unit": T("arcmin")},
    {"id": "lens_power", "label": T("Spectacle lens"), "unit": T("D")},
    {"id": "eye_length", "label": T("Eye longer by"), "unit": T("mm")},
]


def _r(x, digits: int = 6):
    if x is None or not math.isfinite(float(x)):
        return None
    return float(f"{float(x):.{digits}g}")


EYE_ONLY = {"eye_scene", "accommodation", "pupil_mm", "eye_model", "eye_extra", "spectacles_D", "eye_axis", "mode"}


@functools.lru_cache(maxsize=4)
def _screen_image(bench_json: str, seed: int):
    """The screen's image at the sharpest image of the bench (``bench.trace_strip`` at 128², one plane), seeded by the
    run's seed and the bench's parameters alone: the same for every eye that looks at it (kept for the next points of
    an atlas; the result does not depend on whether it was kept)."""
    p = json.loads(bench_json)
    b = B.build(p)
    laws = B.school_laws(b)
    best = B.smallest_blur(b, laws, seed=seed)
    zs = float(round(best["z_best"]))
    st = B.trace_strip(b, [zs], rays=B.RAYS["atlas"], seed=B.seed_of(seed, p, 2))
    k = B.BASE // B.PICTURE_PX
    return B._block(st["E"][0], k) / (k * k), zs


class EyeSimulation(BaseSimulation):
    default_speed = 1.0
    speed_range = (0.1, 10.0)

    @classmethod
    def check_params(cls, params):
        if params.get("eye_scene") not in EB.SCENES:
            raise Refusal(T("unknown scene {s}", s=str(params.get("eye_scene"))))
        if params.get("eye_scene") in ("mag80", "mag90", "aerial", "screen"):
            try:
                B.build(dict(params, n_lenses=1))
            except B.BenchError as e:
                raise Refusal(e.text, e.hint) from None
        try:
            EB.make_eye(params, 0.0, 0.0)
        except ValueError as e:
            raise Refusal(e.args[0] if e.args else T("the eye cannot be built"),
                          T("choose the pupil within 1–8 mm")) from None
        try:  # the front optics: the bench's lens (built above) and the spectacle lens
            EB.scene_of(params)
        except ValueError as e:
            raise Refusal(e.args[0] if e.args else T("the spectacle lens cannot be built"),
                          T("choose a spectacle lens within −10 … +10 D")) from None
        # the accommodations the run builds: a fixed one, or the frames 0 … 10 D («auto» stays within the model's
        # range by itself: ``eye.accommodate``)
        acc = str(params.get("accommodation", "auto"))
        top = E.A_MAX if params.get("eye_axis") == "accommodation" else (None if acc == "auto" else float(acc))
        if top is not None:
            try:
                EB.make_eye(params, top, 0.0)
            except ValueError:
                lim = E.accommodation_limit(lambda A: EB.make_eye(params, A, 0.0))
                raise Refusal(T("with a pupil of {d:g} mm the model eye can accommodate only up to {lim:.2f} D (a "
                                "stronger accommodation would put its iris beyond the lens), not {A:g} D",
                                d=float(params.get("pupil_mm", 4.0)), lim=lim, A=top),
                              T("a smaller pupil, or a weaker accommodation")) from None

    @classmethod
    def estimate_bytes(cls, params):
        if params.get("eye_scene") == "screen":  # one screen of the strip: the bench's trace
            return (B.memory_estimate(1), T("the screen's image"), T("another scene"))
        return None

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.params = p = dict(params)
        self.mode = "eye"
        self.light = p.get("light", "white")
        self.lams = B.lams_of(self.light)
        self.kind = p.get("eye_axis", "none")
        self.axis = self.kind in ("spectacles", "accommodation")
        self.auto_A = None
        if self.kind == "spectacles":  # Lab work's part 4: the frames are the spectacle lenses
            self.values = list(SPECTACLES)
            self.views = [self._view(dict(p, spectacles_D=P)) for P in self.values]
        elif self.kind == "accommodation":  # Explore «The eye»: the frames are the accommodation, 0 … 10 D, and the
            # sharpest one the run finds (the «auto» value) among them
            sc = EB.scene_of(p)
            rad, size, z_pic, z_eye, front, _zs = self._picture(p, sc)
            self.auto_A = EB.accommodation(dict(p, accommodation="auto"), dict(sc, z_eye=z_eye, front=front),
                                           z_pic)["A"]
            self.values = sorted({float(a) for a in range(0, 11)} | {round(self.auto_A, 3)})
            self.views = [self._view(dict(p, accommodation=repr(A))) for A in self.values]
        else:
            self.values = [0.0]
            self.views = [self._view(p)]
        self.t = self.values[0] if self.axis else 0.0
        self.shown = None

    # --- the computation ------------------------------------------------------------------------------------------
    def _picture(self, p, sc):
        """The picture the eye sees: the bench's (its radiance, size, plane), or the screen's image as a Lambertian
        translucent screen (radiance = irradiance / π) with the eye behind it."""
        if sc["id"] != "screen":
            rad = B.picture_radiance(self.lams, self.light, p.get("picture", "chart"))
            return rad, B.PICTURE_SIZE, sc["z_pic"], sc["z_eye"], sc["front"], None
        bp = {k: v for k, v in p.items() if k not in EYE_ONLY}  # the screen's image depends on the bench alone
        E_, zs = _screen_image(json.dumps(dict(bp, n_lenses=1, d_mm=-sc["z_pic"]), sort_keys=True), self.seed)
        return E_ / math.pi, B.WINDOW, zs, zs + EB.SCREEN_VIEW, [], zs

    def _view(self, p):
        sc = EB.scene_of(p)
        rad, size, z_pic, z_eye, front, z_screen = self._picture(p, sc)
        sc = dict(sc, z_eye=z_eye, front=front, z_pic=z_pic)
        acc = EB.accommodation(p, sc, z_pic)
        eye = EB.make_eye(p, acc["A"], z_eye)
        ri = EB.retinal_image(eye, front, rad, self.lams, size, z_pic)
        blur = EB.white_blur(eye, front, z_pic, self.lams, self.light)
        mpd = E.mm_per_degree(eye, EB.LAM_REF)
        rgb = B.to_rgb(ri["E"], self.lams)[::-1].astype(np.float32)  # rows from the top: the retina's +y up
        ext = ri["ext"]
        # the visual field: the retinal image read at the chief-ray points of an upright grid of visual angles
        cmap = E.chief_ray_map(eye, EB.LAM_REF, min(30.0, max(3.0, 1.5 * ext / mpd)), 121)
        half = min(abs(float(E.visual_direction(eye, ext * 0.98, 0.0, EB.LAM_REF, cmap)[0])), 25.0)
        lin = B.to_rgb(ri["E"], self.lams)
        field = np.stack([E.visual_field(eye, lin[..., c], ri["x"], ri["y"], half_field_deg=half, n=EB.N_RETINA,
                                         lam=EB.LAM_REF)["image"] for c in range(3)], axis=-1)[::-1]
        marks = ri["marks"]
        f_ret, angle = None, None
        if marks is not None and np.isfinite(marks).all():
            f_ret = float(abs(marks[0, 1] - marks[1, 1]))
            ay = E.visual_direction(eye, marks[:, 0], marks[:, 1], EB.LAM_REF, cmap)[1]
            angle = float(abs(ay[0] - ay[1]))
        par = E.paraxial_accommodation(lambda A: EB.make_eye(p, A, z_eye), z_pic, front=front, lam=EB.LAM_REF)
        return {"p": p, "scene": sc, "A": acc, "eye": eye, "img": rgb, "field": field.astype(np.float32),
                "quad": ri["quad"], "z_pic": ri["z_pic"], "lam_check": ri["lam_check"],
                "ext": ext, "half": half, "blur": blur, "mpd": mpd, "f_ret": f_ret, "angle": angle,
                "methods": ri["methods"], "powers": ri["powers"], "par_A": par, "z_screen": z_screen,
                "system": ri["system"], "k_iris": ri["k_iris"]}

    def engine_modules(self):
        mods = ["theories.models.eye", "core.optics.rays", "core.optics.pupil_psf", "core.optics.imaging",
                "core.optics.interfaces", "core.optics.materials", "core.optics.radiation", "tools.colour"]
        glasses = set()
        if self.kind == "spectacles" or float(self.params.get("spectacles_D", 0.0)) != 0.0:
            glasses.add("schott_n_bk7")  # the spectacle lens
        if EB.SCENES[self.params.get("eye_scene", "direct")]["lens"]:  # the bench's lens (the screen's too)
            glasses.add(B.lenses_of(dict(self.params, n_lenses=1))[0]["glass"])
        return mods + [f"core.data:{g}" for g in sorted(glasses - {B.MODEL_GLASS})]  # the model glass: in rays

    # --- messages ---------------------------------------------------------------------------------------------------
    def header(self):
        v = self.views[-1]
        eye, sc = v["eye"], v["scene"]
        fronts = []
        for el in sc["front"]:
            if isinstance(el, R.Lens):
                ln = {"z_front": el.z, "R1": el.R1, "R2": el.R2, "t": el.t, "semi": el.semi}
                fronts.append({"outline": [[_r(z), _r(y)] for z, y in B.lens_outline(ln)],
                               "z_mid": _r(el.z + el.t / 2)})
        rays_all, ray_lam, ray_pt = [], [], []
        k_iris = v["k_iris"]
        z_end = eye.z_retina
        lams = (470.0, 560.0, 650.0) if self.light == "white" else B.FAN_LAMS_GREEN
        for ip, y in enumerate((B.FAN_POINTS[0] if v["z_screen"] is None else 5.0, 0.0)):
            for lam in lams:
                try:
                    f = R.meridional_fan(v["system"], lam, y, sc["z_pic"], 7, aperture=k_iris, fill=0.95)
                except ValueError:
                    continue
                rays_all.append(f.points[..., [2, 1]])
                ray_lam += [lam] * len(f.points)
                ray_pt += [ip] * len(f.points)
        V = max((a.shape[1] for a in rays_all), default=2)
        pts = np.full((len(ray_lam), V, 2), np.nan, np.float32)
        r0 = 0
        for a in rays_all:
            pts[r0:r0 + len(a), :a.shape[1]] = a
            r0 += len(a)
        approx = [T("the model eye: population-mean parameters (no individual eye); no gradient-index lens, no "
                    "Stiles–Crawford effect, no neural processing"),
                  T("the retinal image: the PSF of the picture's centre for every point of the picture "
                    "(isoplanatic over its few degrees); the retina's curvature in its transverse coordinates"),
                  T("the visual field at the image's resolution, coarser than the cone mosaic (cone spacing "
                    "{s:.2f} µm, Nyquist {nq:.0f} cycles per degree)", s=E.ConeMosaic().spacing * 1e3,
                    nq=E.ConeMosaic().nyquist_cpd(v["mpd"]))]
        if v["scene"]["id"] == "screen":
            approx.append(T("the screen: a translucent Lambertian diffuser, seen from behind at 250 mm"))
        powers = list(SPECTACLES) if self.kind == "spectacles" else [float(self.params.get("spectacles_D", 0.0))]
        if any(P < 0 for P in powers):
            approx.append(T("the spectacle lens: plano-concave N-BK7, 2 mm thick, 12 mm before the cornea"))
        for el in sc["front"]:
            if isinstance(el, R.Lens) and el.name.endswith("plano-convex"):  # ``eye.spectacle_lens``'s name
                approx.append(T("the spectacle lens: plano-convex N-BK7, {t:.2f} mm thick at the centre (its edge "
                                "1 mm), 12 mm before the cornea", t=el.t))
        lim = v["A"].get("A_limit")
        if lim is not None and lim < E.A_MAX:
            approx.append(T("the model eye with a pupil of {d:g} mm can accommodate only up to {lim:.2f} D (a "
                            "stronger accommodation would put its iris beyond the lens): the sharpest accommodation "
                            "is sought within that range (a real eye's pupil narrows as it accommodates)",
                            d=eye.pupil_mm, lim=lim))
        h = {"title": T("Lenses: the image in the eye"),
             "text": T("A model eye on the bench's axis looks at the picture. The light of every point of the picture "
                       "is traced exactly through the front optics and the eye's cornea and lens to the retina; the "
                       "retinal image is the sum of the points' wave images (diffraction included), and the same is "
                       "shown in the visual field, upright. Optics of the eye only: the brain's processing is not "
                       "modelled."),
             "mode": "eye",
             "eye": {"outline": [[[_r(z), _r(y)] for z, y in s] for s in EB.eye_outline(eye)],
                     "z_eye": _r(eye.z0), "z_retina": _r(eye.z_retina), "model": EYE_MODELS[eye.model],
                     "pupil_mm": eye.pupil_mm, "fronts": fronts, "z_pic": _r(sc["z_pic"]),
                     "picture_size": B.WINDOW if v["z_screen"] is not None else B.PICTURE_SIZE,
                     "z_screen": v["z_screen"], "ray_lam": ray_lam, "ray_point": ray_pt,
                     "positions": self.values, "axis": self.kind if self.axis else None, "scene": sc["id"],
                     "auto_A": _r(self.auto_A)},
             "measurables": MEASURABLES_EYE,
             "units": {"t": T("D") if self.axis else T("s"), "x": T("mm")},
             "approximations": approx, "actions": [],
             "scene3d": B.scene3d(sc["z_pic"] - 5.0, eye.z_retina + 2.0, 30.0)}
        return h, {"rays": pts}

    def _check(self, cid, label, value, ref, unit, note, tol=None, ok=None, info=False):
        rel = (value - ref) / abs(ref) if (ref not in (None, 0) and value is not None and ok is None) else None
        d = {"type": "check", "t": self.t, "id": cid, "label": label, "value": value, "ref": ref, "unit": unit,
             "rel": rel, "tol": tol, "group": "", "note": note}
        if ok is not None:
            d["ok"] = bool(ok)
        if info:
            d["info"] = True
        self.emit(d)

    def after_header(self):
        for k, v in enumerate(self.views):
            self.emit({"type": "retina", "t": self.t, "k": k, "v": self.values[k] if self.axis else 0.0,
                       "ext": _r(v["ext"]), "half": _r(v["half"]), "n": int(v["img"].shape[0])},
                      {"img": v["img"], "field": v["field"]})
        v = self.views[0]
        self._check("accommodation", T("accommodation: the sharpest and the paraxial"),
                    self.auto_A if self.auto_A is not None else v["A"]["A"],
                    v["par_A"]["A"], T("D"),
                    T("the accommodation used against the one whose paraxial image of the picture lies on the retina "
                      "(at 555 nm; spherical aberration and the pupil part them): for information"), info=True)
        vw = next((x for x in self.views if x["quad"] is not None), None)  # a view with a wave PSF
        if vw is not None:
            self._check("point_light", T("the light of a point: the wave image and the cone's quadrature"),
                        EB.wave_power(vw["system"], vw["lam_check"], vw["z_pic"]), vw["quad"], "",
                        T("the power of the picture centre's point image on the retina at {lam:g} nm, per unit area "
                          "and radiance: the wave PSF's (the pupil's field from rays aimed at a grid of {n}² "
                          "directions) against the quadrature of the point's cone with every ray's Fresnel and bulk "
                          "weight, which sets the image's power; they agree within 2 % (the grid of the image's PSFs, "
                          "{m}², gives their shape: it samples the pupil's edge seen through a front lens to a few "
                          "per cent)",
                          lam=vw["lam_check"], n=EB.PSF_CHECK_GRID, m=EB.PSF_GRID), tol=2e-2)
        else:  # every wavelength's image from the rays: their spot's power against the quadrature
            v0 = self.views[0]
            sf, qd = EB.spot_power(v0["system"], EB.LAM_REF, v0["z_pic"])
            self._check("point_light", T("the light of a point: the exact rays' spot and the cone's quadrature"),
                        sf, qd, "",
                        T("the power of the picture centre's point image on the retina at {lam:g} nm, per unit area "
                          "and radiance: the exact rays' spot (a jittered grid over the first surface) against the "
                          "quadrature of the point's cone, both with every ray's Fresnel and bulk weight; they agree "
                          "within 2 %", lam=EB.LAM_REF), tol=2e-2)
        waves = sum(1 for m in v["methods"] if m == "wave")
        self._check("psf", T("wave images of a point"), float(waves), float(len(v["methods"])), "",
                    T("of the wavelengths, those whose point image is the wave PSF; the others' defocus is too large "
                      "for the pupil's grid, and their exact rays' spot is used (geometric optics holds there)"),
                    info=True)

    def advance(self, t_target):
        self.t = float(t_target)

    def _k(self):
        if not self.axis:
            return 0
        return int(np.argmin(np.abs(np.asarray(self.values) - self.t)))

    def frame(self):
        k = self._k()
        v = self.views[k]
        if k != self.shown:
            self.shown = k
        meas = {"acc": _r(v["A"]["A"]), "angle": _r(v["angle"]), "f_retina": _r(v["f_ret"]),
                "retina_blur": _r(v["blur"] * 1e3), "blur_arcmin": _r(v["blur"] / v["mpd"] * 60.0),
                "lens_power": float(v["p"].get("spectacles_D", 0.0)), "eye_length": float(v["p"].get("eye_extra", 0.0)),
                "acc_auto": _r(self.auto_A)}
        return {"k": k, "meas": meas}, {}

    def axis_values(self):
        if not self.axis:
            raise ValueError("this eye's view has no axis")
        return list(self.values)

    def max_step(self):
        return None
