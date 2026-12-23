# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S34's three benches as simulations (``viz.Simulation`` returns the one of the set-up's ``bench``: RULES §10, «A
different simulation per set-up»):

* ``DiscSimulation`` — the optical disc (``bench`` «disc», static: Explore «Law of reflection», Lab part 1) and its
  flash (``bench`` «flash»: Watch «A flash in the mirrors», in time: the light's front on every computed ray);
* ``StripSimulation`` — the mirror bench (``bench`` «mirror»: Explore «Plane mirror», «Concave and
  convex», Lab part 3), an axis screen over the screen's position along the reflected axis;
* ``CandleSimulation`` — the glass plate and the second candle (``bench`` «candle»: Lab part 2), an axis screen over
  the second candle's place.

Every number shown is the run's (``engine/``); the school's laws (the law of reflection, the mirror formula,
Coddington's equations, Fresnel's normal reflectance) are references in the checks, never in place of the computed
values.
"""

from __future__ import annotations

import json
import math

import numpy as np

from lfphys.core.optics import interfaces as IF
from lfphys.i18n import T
from lfviz.errors import Refusal
from lfviz.sim import Simulation as BaseSimulation

from .engine import bench as B
from .engine import candle as C
from .engine import disc as DS
from .engine import kit as K

C_MM_S = 299_792_458_000.0


def _r(x, digits: int = 7):
    """A value only drawn or shown, to ``digits`` significant digits (the atlases' size)."""
    if x is None or not math.isfinite(float(x)):
        return None
    return float(f"{float(x):.{digits}g}")


class _Checks:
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


def film_note() -> str:
    fb = K.film_band()
    return T("the protective SiO₂ film's thickness is not printed by makers: taken as a half wave at 550 nm ({h:g} "
             "nm); its band at normal incidence, 450 / 550 / 650 nm: bare aluminium {b0:.1f} / {b1:.1f} / {b2:.1f} %, "
             "a quarter wave ({q:g} nm) {q0:.1f} / {q1:.1f} / {q2:.1f} %, the half wave {h0:.1f} / {h1:.1f} / "
             "{h2:.1f} %",
             h=K.AL_FILM_NM, q=K.AL_QUARTER_NM,
             b0=100 * fb["bare"]["R"][0], b1=100 * fb["bare"]["R"][1], b2=100 * fb["bare"]["R"][2],
             q0=100 * fb["quarter"]["R"][0], q1=100 * fb["quarter"]["R"][1], q2=100 * fb["quarter"]["R"][2],
             h0=100 * fb["half"]["R"][0], h1=100 * fb["half"]["R"][1], h2=100 * fb["half"]["R"][2])


def _common_approx(kind: str) -> list:
    out = [T("geometric optics: the rays of the engine's non-sequential trace (Snell's law, Fresnel's factors with "
             "the polarisation carried, the metals' complex r_s and r_p, the glass's absorption); no diffraction "
             "(checked where an image forms: the Airy radius below a quarter of a pixel)"),
           T("the metals' and the glasses' constants as published (Rakić's aluminium, Johnson and Christy's silver "
             "and gold, Gao's SiO₂ film, Rubin's soda-lime glass): a real mirror's film differs with its making"),
           T("the mirrors' edges ground and blackened: they absorb (a ground edge scatters: stated)")]
    if kind in ("al", "concave", "parabolic", "convex"):
        out.append(film_note())
    if kind == "silvered":
        out.append(T("the back-silvered mirror: a thick silver layer (it transmits nothing) on soda-lime float glass; "
                     "a real mirror's copper and paint behind the silver do not matter to the light"))
    return out


# --- the disc ---------------------------------------------------------------------------------------------------------
MEASURABLES_DISC = [
    {"id": "alpha_in", "label": T("Incident ray on the disc's scale"), "unit": "°"},
    {"id": "refl", "label": T("Reflected ray on the disc's scale (its middle; a back-silvered mirror: the silver's ray)"),
     "unit": "°"},
    {"id": "refl_edge", "label": T("Reflected ray on the disc's scale (its edge nearer the normal)"), "unit": "°"},
    {"id": "refl_face", "label": T("Reflected ray counted from the mirror's face"), "unit": "°"},
    {"id": "refl_dir", "label": T("Direction of the reflected ray from the normal"), "unit": "°"},
    {"id": "faint", "label": T("Ray from the glass's front face on the disc's scale (its middle)"), "unit": "°"},
    {"id": "P_main", "label": T("Light of the reflected ray (a back-silvered mirror: the silver's), of the incident"),
     "unit": "%"},
    {"id": "P_faint", "label": T("Light of the ray from the glass's front face, of the incident"), "unit": "%"},
    {"id": "P_ghosts", "label": T("Light of the further reflections in the glass, of the incident"), "unit": "%"},
    {"id": "sep", "label": T("Distance between the two reflected rays"), "unit": T("mm")},
]


SWEEP = [float(a) for a in range(0, 81, 10)]  # the angles of a sweep (Lab parts 1a and 1b: the axis)


class DiscSimulation(_Checks, BaseSimulation):
    """The optical disc: one angle of incidence (static), every angle of ``SWEEP`` (``sweep``: an axis screen over the
    angle of incidence), or the flash (in time)."""

    default_speed = 1.0
    speed_range = (0.1, 10.0)

    @classmethod
    def check_params(cls, params):
        kind = params.get("mirror", "al")
        if kind not in ("al", "silvered", "gold", "glass"):
            raise Refusal(T("the disc holds a plane mirror or the glass plate: «{m}» is not one",
                            m=K.MIRRORS.get(kind, kind)), T("choose aluminium, back-silvered glass, gold or the "
                                                             "glass plate"))
        a = float(params.get("alpha", 30.0))
        if not 0.0 <= a <= 85.0:
            raise Refusal(T("the angle of incidence {a:g}° is outside the disc's 0–85°", a=a))

    @classmethod
    def estimate_bytes(cls, params):
        return None

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.check_params(p)
        self.flash = p.get("bench") == "flash"
        self.sweep = bool(p.get("sweep")) and not self.flash
        self.kind = p.get("mirror", "al")
        self.alphas = SWEEP if self.sweep else [float(p.get("alpha", 30.0))]
        self.results = [DS.trace(self.kind, a, float(p.get("t_mm", 4.0))) for a in self.alphas]
        self.t = self.alphas[0] if self.sweep else 0.0
        if self.flash:  # the light crosses the disc in about 0.7 ns: world seconds per played second
            self.default_speed = 3e-11
            self.speed_range = (1e-13, 1e-9)

    def engine_modules(self):
        mods = ["core.optics.rays", "core.optics.interfaces", "core.optics.materials", "core.optics.radiation",
                "tools.colour"]
        data = {"al": ["al_rakic", "sio2_film_gao"], "gold": ["au_johnson_christy"],
                "silvered": ["ag_johnson_christy", K.GLASS_ID], "glass": [K.GLASS_ID]}[self.kind]
        return mods + [f"core.data:{d}" for d in data]

    @staticmethod
    def _groups(r):
        out = {}
        for g, e in r["groups"].items():
            out[g] = {k: _r(e[k], 6) for k in ("share", "dir", "rim", "rim_lo", "rim_hi", "offset", "width")}
            out[g]["rgb"] = [_r(v, 4) for v in e["rgb"]]
        return out

    def header(self):
        r = self.results[0]
        approx = _common_approx(self.kind) + [
            T("the ray box's ray: {n:d} parallel rays across its {w:g} mm slit (its lens makes the light parallel: a "
              "real ray box's ray spreads by its filament's size over the lens's focal length), unpolarised, the "
              "lamp's spectrum at nine wavelengths 440–680 nm", n=DS.N_RAYS, w=DS.SLIT),
            T("the colours drawn: the reflected light's colour against the lamp's own (the eye adapts to the lamp's "
              "white); the brightness: its share of the incident light, weighted by the eye's sensitivity")]
        h = {"title": T("Mirrors: the optical disc"),
             "text": T("A ray from the ray box meets a plane mirror at the disc's centre. The light is traced by the "
                       "engine: the metal's reflection, or the glass's front face, the silver behind it and the "
                       "reflections inside the glass; the scale reads where each reflected ray crosses the disc's "
                       "rim."),
             "mode": "flash" if self.flash else "disc",
             "bench": {"rho": DS.RHO, "slit": DS.SLIT, "kind": self.kind, "t": r["t"], "alphas": self.alphas,
                       "semi": K.SEMI, "plate": self.kind in ("silvered", "glass"),
                       "lam": float(K.LAMS[len(K.LAMS) // 2])},
             "measurables": [] if self.flash else MEASURABLES_DISC,
             "units": ({"t": T("s"), "x": T("mm"), "t_show": {"unit": T("ps"), "s": 1e-12}} if self.flash else
                       {"t": "°" if self.sweep else T("s"), "x": T("mm")}),
             "approximations": approx, "actions": []}
        return h, {}

    def after_header(self):
        for k, r in enumerate(self.results):  # every angle's rays, once (a frame names the one it shows)
            tr = r["tree"]
            grp = np.array([DS.GROUP_CODES[DS.segment_group(int(m), int(q), int(g), self.kind)]
                            for m, q, g in zip(tr["mirror"], tr["partial"], tr["gen"])], np.int8)
            self.emit({"type": "tree", "t": self.t, "k": k, "alpha": r["alpha"], "groups": self._groups(r)},
                      {"p0": tr["p0"], "p1": tr["p1"], "gp0": tr["gp0"].astype(np.float32),
                       "ng": tr["ng"].astype(np.float32), "w": tr["w"], "origin": tr["origin"], "grp": grp})
        kind, lam = self.kind, K.LAM_MID
        il = list(K.LAMS).index(lam)
        n = len(self.results)
        over = T(" (the largest over the {n:d} angles)", n=n) if n > 1 else ""
        bal = max(r["balance"] for r in self.results)
        self._check("ledger", T("light accounted for"), bal, None, "",
                    T("the trace's ledger: the launched light less what left, was absorbed or fell below the floor, "
                      "of {n:d} launched rays{over}", n=DS.N_RAYS, over=over), ok=bal < 1e-12)
        dev = max(abs(r["groups"]["main"]["dir"] - r["alpha"]) for r in self.results if "main" in r["groups"])
        self._check("law", T("angle of reflection: the traced direction"), dev, None, "°",
                    T("the reflected ray's direction from the normal less the angle of incidence (the law of "
                      "reflection, here a reference: the engine reflects by d′ = d − 2(d·n)n){over}", over=over),
                    ok=dev < 1e-9)

        def worst(fn):
            vals = [fn(r) for r in self.results]
            return max(vals, key=lambda v: abs(v[0] - v[1]) / abs(v[1]) if v[1] else 0.0)

        if kind in ("al", "gold"):
            metal = {"al": K.AL, "gold": K.GOLD}[kind]
            ns = [1.0] + [complex(m.n(lam), m.kappa(lam)) for m, _ in metal.layers] + \
                 [complex(metal.metal.n(lam), metal.metal.kappa(lam))]
            ds = [d for _, d in metal.layers]

            def refl(r):
                th = math.radians(r["alpha"])
                return r["groups"]["main"]["power"][il], 0.5 * sum(IF.stack(ns, ds, lam, th, pol)["R"]
                                                                   for pol in ("s", "p"))
            v, ref = worst(refl)
            self._check("reflectance", T("reflected light at {lam:g} nm", lam=lam), v, ref, "",
                        T("the traced share against the transfer matrices of the film and the metal "
                          "(core.optics.interfaces), unpolarised{over}", over=over), tol=1e-10)
        if kind in ("silvered", "glass"):
            nn = float(K.GLASS.n(lam))

            def fr(r):
                th = math.radians(r["alpha"])
                return r["groups"]["front"]["power"][il], 0.5 * sum(IF.fresnel(1.0, nn, th, pol)[2]
                                                                    for pol in ("s", "p"))
            v, ref = worst(fr)
            self._check("front", T("front face's reflection at {lam:g} nm", lam=lam), v, ref, "",
                        T("Fresnel's reflectance of the glass (n = {n:.5f}) for unpolarised light{over}", n=nn,
                          over=over), tol=1e-10)
        if kind == "silvered":
            kap = float(K.GLASS.kappa(lam))
            nag = complex(K.SILVER.metal.n(lam), K.SILVER.metal.kappa(lam))

            def silver(r):
                th = math.radians(r["alpha"])
                tht = math.asin(math.sin(th) / nn)
                tau = math.exp(-4 * math.pi * kap * (2 * r["t"] / math.cos(tht)) * 1e6 / lam)
                ref = 0.0
                for pol in ("s", "p"):
                    T1 = IF.fresnel(1.0, nn, th, pol)[3]
                    ref += 0.5 * T1 * IF.stack([nn, nag], [], lam, tht, pol)["R"] * T1
                return r["groups"]["main"]["power"][il], ref * tau

            def sep(r):
                th = math.radians(r["alpha"])
                tht = math.asin(math.sin(th) / nn)
                g = r["groups"]
                return g["main"]["offset"] - g["front"]["offset"], 2.0 * r["t"] * math.tan(tht) * math.cos(th)
            v, ref = worst(silver)
            self._check("silver", T("silver's reflection through the glass at {lam:g} nm", lam=lam), v, ref, "",
                        T("closed form: the front face's transmittance, the silver's reflectance in the glass "
                          "(core.optics.interfaces), the transmittance again, per polarisation, times the glass's "
                          "absorption over 2t/cos θ_t{over}", over=over), tol=1e-10)
            if any(r["alpha"] > 0 for r in self.results):  # at 0° the two rays coincide (no separation to compare)
                vals = [sep(r) for r in self.results if r["alpha"] > 0]
                v, ref = max(vals, key=lambda x: abs(x[0] - x[1]) / abs(x[1]))
                self._check("separation", T("distance between the two reflected rays"), v, ref, T("mm"),
                            T("closed form 2t·tan θ_t·cos α, θ_t by Snell's law at {lam:g} nm{over}", lam=lam,
                              over=over), tol=1e-9)

    def advance(self, t_target):
        self.t = float(t_target)

    def max_step(self):
        return None

    def axis_values(self):
        if not self.sweep:
            raise ValueError("a single angle is static, not an axis")
        return list(self.alphas)

    def _k(self) -> int:
        if not self.sweep:
            return 0
        k = int(np.searchsorted(np.asarray(self.alphas), self.t + 1e-9, side="right")) - 1
        return max(0, min(len(self.alphas) - 1, k))

    def frame(self):
        if self.flash:
            return {"k": 0, "front": _r(self.t * C_MM_S, 6)}, {}
        k = self._k()
        r = self.results[k]
        g = r["groups"]
        main, front = g.get("main"), g.get("front")
        meas = {"alpha_in": r["alpha"], "refl": _r(main["rim"], 6) if main else None,
                "refl_edge": _r(min(abs(main["rim_lo"]), abs(main["rim_hi"])), 6) if main else None,
                "refl_face": _r(90.0 - main["rim"], 6) if main else None,
                "refl_dir": _r(main["dir"], 6) if main else None,
                "faint": _r(front["rim"], 6) if front else None,
                "P_main": _r(100 * main["share"], 6) if main else None,
                "P_faint": _r(100 * front["share"], 6) if front else None,
                "P_ghosts": _r(100 * g["ghosts"]["share"], 6) if "ghosts" in g else 0.0,
                "sep": _r(main["offset"] - front["offset"], 6) if (main and front) else None}
        out = {"k": k, "meas": meas}
        if front is None:
            out["meas_note"] = {"faint": T("a metal mirror reflects one ray"),
                                "P_faint": T("a metal mirror reflects one ray"),
                                "sep": T("a metal mirror reflects one ray")}
        if self.sweep:
            out["z"] = r["alpha"]
        return out, {}


# --- the mirror bench -------------------------------------------------------------------------------------------------
MEASURABLES_STRIP = [
    {"id": "screen_s", "label": T("Screen from the mirror"), "unit": T("mm")},
    {"id": "light", "label": T("Light on the screen"), "unit": T("mlm")},
    {"id": "blur", "label": T("Blur of the picture's centre (RMS)"), "unit": T("mm")},
    {"id": "blur_x", "label": T("Blur across (RMS along the screen's width)"), "unit": T("mm")},
    {"id": "blur_y", "label": T("Blur along (RMS along the screen's height)"), "unit": T("mm")},
    {"id": "image_h", "label": T("Height of the «F» on the screen"), "unit": T("mm")},
    {"id": "picture_h", "label": T("Height of the «F» on the picture"), "unit": T("mm")},
    {"id": "s_best", "label": T("Sharpest image"), "unit": T("mm"), "ref": "s_formula",
     "ref_label": T("mirror formula")},
    {"id": "s_bx", "label": T("Sharpest across"), "unit": T("mm")},
    {"id": "s_by", "label": T("Sharpest along"), "unit": T("mm")},
    {"id": "s_t", "label": T("Image of near-axis rays, in the plane of the tilt"), "unit": T("mm"), "ref": "s_formula",
     "ref_label": T("mirror formula")},
    {"id": "s_s", "label": T("Image of near-axis rays, across it"), "unit": T("mm")},
    {"id": "s_formula", "label": T("Image by the mirror formula"), "unit": T("mm")},
    {"id": "m_img", "label": T("Magnification"), "ref": "m_formula", "ref_label": T("mirror formula")},
    {"id": "m_formula", "label": T("Magnification by the mirror formula")},
    {"id": "s_front", "label": T("Image by the glass's front face"), "unit": T("mm")},
    {"id": "sep2", "label": T("Distance between the two images, across"), "unit": T("mm")},
]


ESTIMATE_SEED = 1  # the seed the memory estimate lays out the positions with (the screens' seed: the run then reuses it)
_LAYOUTS: dict = {}


def _layout(b: dict, params: dict, seed: int) -> tuple:
    """The near-pole image, the sharpest places and the screen's positions of a bench (``bench.positions``), kept for
    the run that follows its memory estimate in the same process (a small cache: the scan costs 1–3 s)."""
    keys = ("mirror", "d_mm", "tilt", "t_mm", "iris_mm", "screen", "strip")
    key = (json.dumps({k: params.get(k) for k in keys}, sort_keys=True, default=str), int(seed))
    if key not in _LAYOUTS:
        near = B.near_pole_image(b)
        best = B.smallest_blur(b, near, seed=int(seed))
        pos, left = B.positions(b, near, best, params.get("strip") == "fine")
        if len(_LAYOUTS) >= 8:
            _LAYOUTS.clear()
        _LAYOUTS[key] = (near, best, pos, left)
    near, best, pos, left = _LAYOUTS[key]
    return near, dict(best), list(pos), dict(left)


class StripSimulation(_Checks, BaseSimulation):
    """The mirror bench: the screen's image at every computed position along the reflected axis."""

    default_speed = 20.0  # played in time: mm of the reflected axis per second
    speed_range = (1.0, 400.0)

    @classmethod
    def check_params(cls, params):
        try:
            B.build(params)
        except B.BenchError as e:
            raise Refusal(e.text, e.hint) from None

    @classmethod
    def estimate_bytes(cls, params):
        """The memory of the set-up's own screen positions (``bench.positions``, computed here as the run computes
        them: the near-pole image and the scan for the sharpest place, 1–3 s; review AB4-S34 F-2), so that a live point
        the server's budget cannot hold is refused at once with the world's words, before its minutes of tracing."""
        try:
            b = B.build(params)
            _near, _best, pos, _left = _layout(b, params, ESTIMATE_SEED)
        except B.BenchError:
            return None
        n = len(pos)
        return (B.memory_estimate(n), T("the images of the screen at {n:d} positions", n=n),
                T("put the picture farther from the mirror's focus, so that the image forms nearer and spreads over "
                  "fewer positions; or a plane or a convex mirror"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        try:
            self.b = B.build(p)
        except B.BenchError as e:
            raise Refusal(e.text, e.hint) from None
        b = self.b
        self.laws = B.school_laws(b)
        self.front = B.near_pole_image(b, which="front") if b["kind"] == "silvered" else None
        self.near, self.best, self.positions, self.left = _layout(b, p, self.seed)
        if not self.positions:
            raise Refusal(T("no screen position is left on this bench (the lightbox or the picture's direct light "
                            "takes them all)"), T("turn the mirror, or put the picture farther"))
        if len(self.positions) > B.MAX_POSITIONS:
            raise Refusal(T("the image spreads over {n:d} screen positions ({a:g}–{b:g} mm from the mirror), more than "
                            "the bench computes at once ({m:d})", n=len(self.positions), a=self.positions[0],
                            b=self.positions[-1], m=B.MAX_POSITIONS),
                          T("put the picture farther from the mirror's focus, so that the image forms nearer"))
        self._compute()
        self.t = self.positions[0]
        self.shown = None

    def _compute(self):
        b = self.b
        rays = B.RAYS.get(self.params.get("quality", "atlas"), B.RAYS["atlas"])
        st = B.trace_strip(b, self.positions, rays=rays, seed=[int(self.seed), 34, 1])
        pts = [(0.0, 0.0), *K.F_MARKS]
        sp = B.spots(b, pts, self.positions, seed=self.seed)
        wy = K.luminous_weights()
        self.st_info = {k: st[k] for k in ("flux_out", "flux_launched", "flux_ghost", "flux_missed", "balance")}
        lum = (st["flux_window"] * wy).sum(axis=1) * 1e-3  # W/nm × lm/W·nm × mm² → mlm (1e-6 m² × 1e3)
        planes = []
        self.white = B.strip_white(st)  # the strip's one exposure (the view's), in lux at 64²
        for iz, s in enumerate(self.positions):
            rms = float(sp["rms"][0, iz])
            n, err, disp, img = B.plane_image(st, iz, rms if math.isfinite(rms) else float("inf"), b["window"],
                                              self.white)
            h = abs(sp["cy"][1, iz] - sp["cy"][2, iz]) if np.isfinite(sp["cy"][1:, iz]).all() else None
            planes.append({"s": s, "n": n, "err": err, "disp": disp, "img": img, "light": float(lum[iz]),
                           "blur": rms if math.isfinite(rms) else None,
                           "bx": float(sp["rx"][0, iz]) if math.isfinite(sp["rx"][0, iz]) else None,
                           "by": float(sp["ry"][0, iz]) if math.isfinite(sp["ry"][0, iz]) else None,
                           "image_h": h})
        self.planes = planes
        self.m_img = None
        sb = self.best.get("s_best")
        if sb is not None:
            c2 = B.spots(b, list(K.F_MARKS), [sb], seed=self.seed + 1, shadow=False)
            self.m_img = float((c2["cy"][0, 0] - c2["cy"][1, 0]) / (K.F_MARKS[0][1] - K.F_MARKS[1][1]))
        # no light reaches the card at any position (straight, a card wider than the mirror stands across all the light
        # going to it): no readout describes the light no card receives (review AB4-S34 F-3)
        self.dark = all(pl["light"] <= 0.0 for pl in planes)
        if self.dark:  # no image on any card: no magnification, no Airy disc to resolve
            self.m_img = None
        self.fan = self._fan()
        self.light_mirror = float((st["flux_out"] * wy).sum() * 1e-3)
        self.airy = None
        if sb is not None and not self.dark:
            finest = max(pl["n"] for pl in planes)
            self.airy = B.airy_ratio(b, finest)

    def _fan(self, n: int = 7) -> dict:
        """The rays drawn in the side view (the plane of the tilt): from the picture's top, middle and bottom of the
        F's stem (y = +12, 0, −12 mm at x = 0) to n points across the mirror, at 560 nm, the main image's path,
        continued to the farthest screen (or to the lightbox). Returns pts (n_rays, 3, 2: z, y; NaN where none) and
        stop (n_rays, n_positions, 2): for the card at each position, where it stops the ray — the share of the way
        from the picture to the mirror at which the card's back stands in it (its shadow), and the share of the way
        from the mirror to the drawn end at which the light lands on the card's face; NaN where the card is not in the
        ray's way (the card a square of ``window`` about the reflected axis, as in ``bench.spots``)."""
        from lfphys.core.optics import rays as R  # noqa: PLC0415

        b = self.b
        a = B._aperture(b)
        uy = np.linspace(-0.95 * a, 0.95 * a, n)
        s_end = self.positions[-1] + 10.0
        _o, ex, ey, ax = B.screens(b, [1.0]).frame
        half = b["window"] / 2.0
        dist = np.asarray(self.positions, float)

        def crossing(P, Q):
            """The share of the way P → Q where it crosses each card (NaN where it misses it)."""
            d = Q - P
            den = float(d @ ax)
            if abs(den) < 1e-12:
                return np.full(len(dist), np.nan)
            f = (dist - float(P @ ax)) / den
            X = P[None, :] + f[:, None] * d[None, :]
            hit = (f > 0) & (f < 1) & (np.abs(X @ ex) <= half) & (np.abs(X @ ey) <= half)
            return np.where(hit, f, np.nan)

        out, stop = [], []
        for y in (12.0, 0.0, -12.0):
            O = np.repeat(np.array([[0.0, y, b["z_pic"]]]), n, 0)
            D, _ = B._toward_mirror(b, O, np.zeros(n), uy)
            r = R.trace_scene(b["scene"], K.LAM_MID, O, D, floor=1e-9)
            for i in range(n):
                segs = np.flatnonzero((r.origin == i) & B.path_ok(b["kind"], r.n_mirror, r.n_partial, r.gen))
                ok = [k for k in segs if r.medium[k] == 0 and r.D[k] @ b["rd"] > 0]
                if not ok:
                    out.append([[np.nan, np.nan]] * 3)
                    stop.append(np.full((len(dist), 2), np.nan))
                    continue
                k = ok[0]
                P = r.P0[k]
                L = r.length[k]
                if not math.isfinite(L):
                    L = (s_end - P @ b["rd"]) / max(r.D[k] @ b["rd"], 1e-9)
                Q = P + L * r.D[k]
                out.append([[O[i, 2], O[i, 1]], [P[2], P[1]], [Q[2], Q[1]]])
                stop.append(np.stack([crossing(O[i], P), crossing(P, Q)], axis=1))
        return {"pts": np.array(out, np.float32), "stop": np.array(stop, np.float32)}

    def engine_modules(self):
        kind = self.b["kind"]
        data = {"silvered": ["ag_johnson_christy", K.GLASS_ID], "gold": ["au_johnson_christy"]}.get(
            kind, ["al_rakic", "sio2_film_gao"])
        return ["core.optics.rays", "core.optics.imaging", "core.optics.materials", "core.optics.radiation",
                "theories.approx.ray_optics", "tools.colour", *[f"core.data:{d}" for d in data]]

    def header(self):
        b, L, nr = self.b, self.laws, self.near
        approx = _common_approx(b["kind"]) + [
            T("the picture: S36's transparency on a diffuser (Lambertian), its three filters smooth curves and its "
              "lamp a black body at 2856 K, its white set to 1000 cd/m²; nine wavelengths 440–680 nm; the colours by "
              "the CIE 1931 functions, colours outside sRGB brought to its edge"),
            T("the screen: a white card {w:g} mm square that casts its own shadow on the light going to the mirror; "
              "its image shown as seen from the mirror's side", w=b["window"]),
            T("the lightbox around the picture absorbs the light that comes back to it; the picture's direct light on "
              "a screen is not computed: a position where the card would see the picture is left out ({n:d} here)",
              n=self.left["direct"]),
            T("the light below 10⁻⁴ of each ray's (the fourth and later reflections inside a glass) is not followed: "
              "booked in the ledger")]
        mirror_pts = self._outline()
        h = {"title": T("Mirrors: the image on a screen"),
             "text": T("A backlit picture faces a mirror; the screen slides along the light reflected by it. The light "
                       "of every point of the picture is traced by the engine — the mirror's metal (and the glass of "
                       "a back-silvered mirror), the screen's own shadow — at nine wavelengths; the screen's image at "
                       "every position is where that light lands. The mirror formula is shown beside it."),
             "mode": "strip",
             "bench": {"kind": b["kind"], "d": b["d"], "tilt": b["tilt"], "t": b["t"], "iris": b["iris"],
                       "window": b["window"], "rd": [_r(v) for v in b["rd"]], "s_min": B.s_min(b),
                       "positions": self.positions, "left": self.left, "outline": mirror_pts,
                       "lightbox": B.LIGHTBOX, "picture": {"z": b["z_pic"], "size": K.PICTURE_SIZE},
                       "R": b["R"], "K": b["K"],
                       "laws": {k: _r(v) for k, v in L.items()},
                       "near": {"s_t": _r(nr["s_t"]), "s_s": _r(nr["s_s"]),
                                "X_t": None if (nr["X_t"] is None or self.dark) else [_r(v) for v in nr["X_t"]]},
                       "dark": self.dark,
                       "front": None if self.front is None else {"s_t": _r(self.front["s_t"]),
                                                                 "X_t": [_r(v) for v in self.front["X_t"]]},
                       "best": {**{k: _r(v) for k, v in self.best.items() if k != "why"},
                                "why": self.best.get("why")}},
             "measurables": MEASURABLES_STRIP,
             "units": {"t": T("mm"), "x": T("mm")},
             "approximations": approx, "actions": []}
        pic = K.to_rgb(K.picture_radiance() * math.pi, K.LAMS, axis=0).astype(np.float32)  # π L: the exitance, lux
        return h, {"picture": pic, "rays": self.fan["pts"], "stop": self.fan["stop"]}

    def _outline(self, n: int = 33) -> list:
        """The mirror's section in the plane of the tilt (z, y) for drawing: its surface (and a plate's back)."""
        b = self.b
        shape = b["scene"].surfaces[0].shape
        v = np.linspace(-K.SEMI, K.SEMI, n)
        front = b["pose"].points_to_global(np.stack([np.zeros(n), v, shape.sag(np.abs(v))], axis=1))
        out = [[_r(q[2], 6), _r(q[1], 6)] for q in front]
        if b["kind"] == "silvered":
            back = b["pose"].points_to_global(np.stack([np.zeros(n), v[::-1], np.full(n, b["t"])], axis=1))
            out += [[_r(q[2], 6), _r(q[1], 6)] for q in back]
        return out

    def after_header(self):
        b, L, nr = self.b, self.laws, self.near
        for k, pl in enumerate(self.planes):
            self.emit({"type": "plane", "t": self.t, "k": k, "z": pl["s"], "n": pl["n"],
                       "window": [-b["window"] / 2, b["window"] / 2, -b["window"] / 2, b["window"] / 2]},
                      {"img": pl["img"]})
        tilt0 = b["tilt"] == 0.0
        if tilt0 or b["R"] is None:
            self._check("paraxial", T("image of near-axis rays: the mirror formula"), nr["s_t"], L["s_formula"],
                        T("mm"),
                        T("pairs of exact rays near the pole crossed and extrapolated to it, against 1/d + 1/d′ = 2/R "
                          "(a plane mirror: d′ = −d); for a tilted plane mirror it holds exactly, for the "
                          "back-silvered one only the front face's image is the formula's"),
                        tol=1e-6 if b["kind"] != "silvered" else None,
                        info=b["kind"] == "silvered")
        else:
            self._check("coddington_t", T("tangential image: Coddington"), nr["s_t"], L["s_t"], T("mm"),
                        T("near-pole rays in the plane of the tilt against 1/d + 1/s_t = 2/(R cos θ), θ = {a:g}°",
                          a=b["tilt"]), tol=1e-6)
            self._check("coddington_s", T("sagittal image: Coddington"), nr["s_s"], L["s_s"], T("mm"),
                        T("near-pole rays across the plane of the tilt against 1/d + 1/s_s = 2 cos θ/R"), tol=1e-6)
        if self.front is not None:
            self._check("front_image", T("the front face's image: a plane mirror's"), self.front["s_t"], -b["d"],
                        T("mm"), T("the glass's front face reflects as a plane mirror: its image lies d behind it"),
                        tol=1e-9)
        self._check("ledger", T("light accounted for"), self.st_info["balance"], None, "",
                    T("the traces' ledgers: the launched light less what left, was absorbed, stopped or fell below "
                      "the floor, the largest relative remainder over the wavelengths"),
                    ok=self.st_info["balance"] < 1e-9)
        if self.airy is not None:
            self._check("airy", T("Airy radius over the screen's pixel"), self.airy, None, "",
                        T("the Airy radius at 680 nm over the finest pixel shown: diffraction is negligible below a "
                          "quarter of a pixel"), ok=self.airy < 0.25)
        if self.best.get("s_best") is not None and not self.dark:  # a dark strip has no image to compare (F-3)
            self._check("best_focus", T("smallest blur and the mirror formula"), self.best["s_best"], L["s_formula"],
                        T("mm"), T("where the white light of the picture's centre is gathered most tightly, against "
                                   "the mirror formula (spherical aberration and the tilt move it): for information"),
                        info=True)
        w = K.luminous_weights()
        fl = float((self.st_info["flux_launched"] * w).sum())
        self._check("light_mirror", T("light reflected towards the screens, of the picture's light that meets the "
                                      "mirror"),
                    float((self.st_info["flux_out"] * w).sum()) / max(fl - float((self.st_info["flux_missed"]
                                                                                   * w).sum()), 1e-300),
                    None, "", T("the luminous share leaving the mirror (the metal's reflectance at the rays' angles; "
                                "for the back-silvered mirror the glass's two faces and absorption): for "
                                "information"), info=True)

    def _plane_at(self, s: float) -> int:
        k = int(np.searchsorted(np.asarray(self.positions), s, side="right")) - 1
        return max(0, min(len(self.positions) - 1, k))

    def advance(self, t_target):
        self.t = float(t_target)

    def max_step(self):
        return None

    def axis_values(self):
        return list(self.positions)

    def frame(self):
        k = self._plane_at(self.t)
        pl = self.planes[k]
        if k != self.shown:
            self.shown = k
            if pl["err"] is not None and math.isfinite(pl["err"]):
                self._check("sampling", T("sampling error of the image"), pl["err"], None, "",
                            T("the relative rms difference of the two independent halves of the rays on the lit "
                              "pixels, at the shown {n:d}²: within 3 %, or at the coarsest 8² within 1 % of the "
                              "strip's white as the screen shows it (here {d:.2g} %)", n=pl["n"], d=100 * pl["disp"]),
                            ok=pl["err"] <= B.SAMPLING_TOL or pl["disp"] <= B.DISPLAY_TOL)
        L, nr = self.laws, self.near
        sep2 = None
        if self.front is not None and nr["X_t"] is not None:
            rd = self.b["rd"]
            dv = nr["X_t"] - self.front["X_t"]
            sep2 = float(np.linalg.norm(dv - (dv @ rd) * rd))
        meas = {"screen_s": pl["s"], "light": _r(pl["light"], 6), "blur": _r(pl["blur"], 6), "blur_x": _r(pl["bx"], 6),
                "blur_y": _r(pl["by"], 6), "image_h": _r(pl["image_h"], 6), "picture_h": K.F_HEIGHT,
                "s_best": _r(self.best.get("s_best"), 6), "s_bx": _r(self.best.get("s_bx"), 6),
                "s_by": _r(self.best.get("s_by"), 6), "s_t": _r(nr["s_t"]), "s_s": _r(nr["s_s"]),
                "s_formula": _r(L["s_formula"]), "m_img": _r(self.m_img, 6), "m_formula": _r(L["m_formula"]),
                "s_front": _r(self.front["s_t"]) if self.front else None, "sep2": _r(sep2, 6)}
        notes = {}
        if pl["blur"] is None:
            for key in ("blur", "blur_x", "blur_y", "image_h"):
                notes[key] = T("no light of the point lands here: the card's shadow")
        if self.front is None:
            notes["s_front"] = notes["sep2"] = T("one image: a metal mirror")
        why = self.best.get("why")
        if why == "stopped":  # review AB4-S34 F-1
            for key in ("s_best", "s_bx", "s_by", "m_img"):
                if meas[key] is None:
                    notes[key] = T("the light is stopped at {s:g} mm by the picture's lightbox, before it gathers: no "
                                   "sharpest place in front of it", s=_r(self.best["stop_at"], 6))
        if self.dark:  # review AB4-S34 F-3: nothing described that no card receives
            b = self.b
            text = (T("no light reaches the card at any position: straight, the {w:g} mm card stands across all the "
                      "light going to the {m:g} mm mirror", w=b["window"], m=2 * K.SEMI) if b["tilt"] == 0.0 else
                    T("no light reaches the card at any position: its own shadow"))
            for key in ("s_best", "s_bx", "s_by", "s_t", "s_s", "m_img", "s_front", "sep2"):
                meas[key] = None
                notes[key] = text
        out = {"z": pl["s"], "k": k, "n_px": pl["n"], "meas": meas}
        if notes:
            out["meas_note"] = notes
        return out, {}


# --- the glass plate and the second candle ----------------------------------------------------------------------------
MEASURABLES_CANDLE = [
    {"id": "b", "label": T("Second candle from the plate's front face"), "unit": T("mm")},
    {"id": "a", "label": T("Candle from the plate's front face"), "unit": T("mm")},
    {"id": "t_plate", "label": T("The plate's thickness"), "unit": T("mm")},
    {"id": "par_front", "label": T("Parallax: the brighter image against the second candle"), "unit": T("arcmin")},
    {"id": "par_back", "label": T("Parallax: the fainter image against the second candle"), "unit": T("arcmin")},
    {"id": "z_front", "label": T("Where the brighter image appears, behind the front face"), "unit": T("mm")},
    {"id": "z_back", "label": T("Where the fainter image appears, behind the front face"), "unit": T("mm")},
    {"id": "z_wick", "label": T("Where the second candle appears, behind the front face"), "unit": T("mm")},
    {"id": "P_front", "label": T("Light of the brighter image, of the flame's towards the eye"), "unit": "%"},
    {"id": "P_back", "label": T("Light of the fainter image, of the flame's towards the eye"), "unit": "%"},
    {"id": "P_wick", "label": T("Light of the second candle through the plate"), "unit": "%"},
]


class CandleSimulation(_Checks, BaseSimulation):
    """The glass plate, the candle and the second candle: an axis over the second candle's place."""

    default_speed = 4.0
    speed_range = (0.5, 40.0)

    @classmethod
    def check_params(cls, params):
        t, a = float(params.get("t_mm", 4.0)), float(params.get("a_mm", 100.0))
        th = float(params.get("view_deg", 15.0))
        if not (1.0 <= t <= 10.0 and 50.0 <= a <= 200.0 and 5.0 <= th <= 50.0):
            raise Refusal(T("the plate 1–10 mm, the candle 50–200 mm before it and the eye 5–50° from its normal"))

    @classmethod
    def estimate_bytes(cls, params):
        return None

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.check_params(p)
        self.tt, self.a = float(p.get("t_mm", 4.0)), float(p.get("a_mm", 100.0))
        self.th = float(p.get("view_deg", 15.0))
        self.positions = [round(self.a - 10.0 + 0.5 * k, 3) for k in range(int(2 * (30.0 + self.tt)) + 1)]
        self.cache = {}
        try:
            self.views = [C.view(self.tt, self.a, b, self.th, self.cache) for b in self.positions]
        except ValueError:
            raise Refusal(T("from an eye {th:g}° from the normal the second candle is not seen through the plate at "
                            "every place {b0:g}–{b1:g} mm (the plate {d:g} mm across)", th=self.th,
                            b0=self.positions[0], b1=self.positions[-1], d=2 * C.PLATE_SEMI),
                          T("look at the plate more nearly along its normal")) from None
        self.b0 = {path: C.no_parallax(self.tt, self.a, self.th, path) for path in ("front", "back")}
        self.t = self.positions[0]
        self.shown = None

    def engine_modules(self):
        return ["core.optics.rays", "core.optics.interfaces", "core.optics.materials", f"core.data:{K.GLASS_ID}"]

    def header(self):
        v0 = self.views[0]
        imgs = {p: {"x": _r(v0[p]["x"], 6), "z": _r(v0[p]["z"], 6), "power": [_r(x, 6) for x in v0[p]["power"]],
                    "rays": [x.round(4).tolist() for x in v0[p]["pts"]]} for p in ("front", "back")}
        h = {"title": T("Mirrors: the image in a glass plate"),
             "text": T("A burning candle before an upright glass plate, a second candle behind it and the observer's "
                       "two eyes. The rays from the flame reflected by the plate's two faces and from the second "
                       "candle through the plate are found by the engine for each eye; where the images appear and "
                       "how they move against the second candle as the head moves (the parallax) follow."),
             "mode": "candle",
             "bench": {"t": self.tt, "a": self.a, "theta": self.th, "semi": C.PLATE_SEMI, "eyes": v0["eyes"].tolist(),
                       "images": imgs, "positions": self.positions,
                       "b0": {k: _r(v, 6) for k, v in self.b0.items()}},
             "measurables": MEASURABLES_CANDLE,
             "units": {"t": T("mm"), "x": T("mm")},
             "approximations": [
                 T("the flame and the second candle's wick as points; the eyes as points 65 mm apart (or the head "
                   "moved by that much), 400 mm from the middle of the plate's front face; the rays in the horizontal "
                   "plane through them"),
                 T("the plate: uncoated soda-lime float glass (Rubin's index and absorption) at 560 nm, its faces "
                   "flat and parallel; geometric optics with Fresnel's factors"),
                 T("the parallax as the change of the angle between an image and the second candle from one eye to "
                   "the other; the eye's acuity, about 1′, decides what a student notices (an assumption)")],
             "actions": []}
        return h, {}

    def after_header(self):
        v0 = self.views[0]
        self._check("front_place", T("the front face's image: a plane mirror's"), v0["front"]["z"], self.a, T("mm"),
                    T("the two eyes' lines to the brighter image crossed, against the candle's distance (the plane "
                      "mirror's image lies as far behind the face as the candle before it)"), tol=1e-9)
        n = float(K.GLASS.n(C.LAM))
        R0 = 0.5 * sum(IF.fresnel(1.0, n, math.radians(0.0), pol)[2] for pol in ("s", "p"))
        self._check("front_light", T("brighter image's light"), v0["front"]["power"][0], None, "",
                    T("Fresnel's reflectance at the ray's own angle (at normal incidence {r:.4f}): for information",
                      r=R0), info=True)
        miss = max(max(v[p]["miss"] for p in C.PATHS) for v in self.views)
        self._check("aim", T("aimed rays through the eyes"), miss, None, T("mm"),
                    T("the largest distance by which an aimed ray passes an eye's point"), ok=miss < 1e-6)

    def _at(self, b: float) -> int:
        k = int(np.searchsorted(np.asarray(self.positions), b, side="right")) - 1
        return max(0, min(len(self.positions) - 1, k))

    def advance(self, t_target):
        self.t = float(t_target)

    def max_step(self):
        return None

    def axis_values(self):
        return list(self.positions)

    def frame(self):
        k = self._at(self.t)
        v = self.views[k]
        meas = {"b": self.positions[k], "a": self.a, "t_plate": self.tt,
                "par_front": _r(v["front"]["parallax"], 6), "par_back": _r(v["back"]["parallax"], 6),
                "z_front": _r(v["front"]["z"], 6), "z_back": _r(v["back"]["z"], 6), "z_wick": _r(v["wick"]["z"], 6),
                "P_front": _r(100 * v["front"]["power"][0], 6), "P_back": _r(100 * v["back"]["power"][0], 6),
                "P_wick": _r(100 * v["wick"]["power"][0], 6)}
        wick = {"x": _r(v["wick"]["x"], 6), "z": _r(v["wick"]["z"], 6),
                "rays": [x.round(4).tolist() for x in v["wick"]["pts"]],
                "az": [_r(x, 6) for x in v["wick"]["az"]], "az_front": [_r(x, 6) for x in v["front"]["az"]],
                "az_back": [_r(x, 6) for x in v["back"]["az"]]}
        return {"z": self.positions[k], "k": k, "meas": meas, "wick": wick}, {}
