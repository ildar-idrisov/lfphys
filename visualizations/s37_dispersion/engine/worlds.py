# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S37's three benches as worlds (``viz.Simulation.__new__`` dispatches by ``bench``; RULES §10, «A different
simulation per set-up»): the prism (``PrismWorld``: an axis over the prism table's angle, an axis over the slit's
width, or a flash in time), the colours through filters (``ColourWorld``, static) and the rainbow (``RainbowWorld``,
static). Every number they send is computed here by the engine (``prism_bench``, ``colour_bench``,
``rainbow_bench``); the closed forms appear only in the checks."""

from __future__ import annotations

import math

import numpy as np

from lfphys.i18n import T
from lfphys.tools import colour
from lfviz.errors import Refusal
from lfviz.sim import Simulation as BaseSimulation

from . import colour_bench as CB
from . import prism_bench as PB
from . import rainbow_bench as RB

# --- the prism -------------------------------------------------------------------------------------------------------------
#: the wavelengths the readouts name (nm, in air): mercury's h, g, e lines and yellow pair, helium's d, hydrogen's C
LINES = {"405": 404.6563, "436": 435.8328, "546": 546.0735, "577": 576.9598, "579": 579.0663, "588": 587.5618,
         "656": 656.2725}
LINE_NAMES = {"405": T("violet"), "436": T("blue"), "546": T("green"), "577": T("yellow"), "579": T("yellow"),
              "588": T("yellow, d"), "656": T("red, C")}
#: the mercury lines as the goniometer's labels name them
LINE_TITLES = {"405": T("the violet line"), "436": T("the blue line"), "546": T("the green line"),
               "577": T("the yellow line")}
FAN = (404.6563, 435.8328, 486.1327, 546.0735, 587.5618, 656.2725, 700.0)  # the drawn chief rays
MARGIN = (450.0, 550.0, 650.0)  # the drawn rays through the iris's edges
INCIDENCES = [float(x) for x in range(25, 86)]
SLITS = [0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.7, 1.0, 1.4, 2.0]
PAIRS = {"hg": (576.9598, 579.0663), "na": (588.995, 589.592)}

PRISM_MEAS = [
    {"id": "inc", "label": T("Incidence on the prism's first face"), "unit": "°"},
    *[{"id": f"dev_{k}", "label": T("Deviation at {lam:.1f} nm ({name})", lam=float(v), name=LINE_NAMES[k]), "unit": "°"}
      for k, v in LINES.items()],
    {"id": "spread", "label": T("Spectrum on the screen, 404.7 to 656.3 nm"), "unit": T("mm")},
    {"id": "light", "label": T("Light on the screen, of what passes the iris"), "unit": "%"},
    {"id": "slit", "label": T("Slit width"), "unit": T("mm")},
    {"id": "sep", "label": T("The yellow pair on the screen: distance between the lines"), "unit": T("mm")},
    {"id": "dip", "label": T("The yellow pair: the light between the lines, below the fainter line's peak"),
     "unit": "%"},
]


def _r(x, digits: int = 7):
    if x is None or not math.isfinite(float(x)):
        return None
    return float(f"{float(x):.{digits}g}")


class _Base(BaseSimulation):
    def _check(self, cid, label, value, ref, unit, note, tol=None, ok=None, info=False):
        rel = None
        if ref is not None and value is not None and ref != 0 and ok is None:
            rel = (value - ref) / abs(ref)
        d = {"type": "check", "t": self.t, "id": cid, "label": label, "value": value, "ref": ref, "unit": unit,
             "rel": rel, "tol": tol, "group": "", "note": note}
        if ok is not None:
            d["ok"] = bool(ok)
        if info:
            d["info"] = True
        self.emit(d)

    def max_step(self):
        return None


class PrismWorld(_Base):
    """The prism bench (``prism_bench``): ``mode`` "turn" (an axis over the table's angle: the incidence, 25–85° by
    1°, and the d line's minimum exactly), "slit" (an axis over the slit's width at the d line's minimum) or "flash"
    (the light of a 10 ps flash of the lamp, in time)."""

    default_speed = 10.0  # turn: degrees of the table per second (a live run, played in time)
    speed_range = (1.0, 100.0)

    @classmethod
    def check_params(cls, params):
        try:
            PB.build(params)
        except PB.BenchError as e:
            raise Refusal(e.text, e.hint) from None

    @classmethod
    def estimate_bytes(cls, params):
        return None

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.mode = p.get("mode", "turn")
        self.light = p.get("light", "lamp")
        try:
            self.ref = PB.build({**p, "incidence": None})
        except PB.BenchError as e:
            raise Refusal(e.text, e.hint) from None
        b0 = self.ref
        self.m_v = PB.image_height(b0)
        if self.m_v is None:
            raise Refusal(T("the d line's ray from the slit's end misses the screen"))
        if self.mode == "turn":
            pos = sorted(set(INCIDENCES) | {round(b0["i_min"], 4)})
            if p.get("turn_range", "all") == "lit":
                pos = self._lit(p, pos)
            self.incs = self.positions = pos
            self.benches = [PB.build({**p, "incidence": x}) for x in pos]
        elif self.mode == "slit":
            self.positions = list(SLITS)
            self.benches = [PB.build({**p, "incidence": None, "slit_mm": x}) for x in SLITS]
        elif self.mode == "flash":
            self.positions = [0.0]
            self.benches = [b0]
            self.default_speed = 4e-10
            self.speed_range = (1e-13, 1e-8)
        else:
            raise Refusal(T("unknown mode {m}", m=self.mode))
        self.shots = [self._compute(b) for b in self.benches]
        self.t = self.positions[0] if self.mode != "flash" else 0.0
        self.shown = None

    @staticmethod
    def _lit(p, pos):
        """The table's angles where every lab line (404.7, 435.8, 546.1, 577.0 nm) that reaches the screen at some
        angle reaches it: the longest run of such angles (Lab work part 1: «Measure» reads every goniometer, and the
        lab's harness measures at the axis's first and last positions; the lines vanishing at the total-reflection
        edge are on the «Prism» screen; review AB4-S37 S9, STATUS V59)."""
        keys = ("405", "436", "546", "577")
        fates = []
        for x in pos:
            b = PB.build({**p, "incidence": x})
            fates.append({k: PB.chief(b, LINES[k])["fate"] == "screen" for k in keys})
        some = [k for k in keys if any(f[k] for f in fates)]
        ok = [all(f[k] for k in some) for f in fates]
        best, cur = (0, 0), None
        for i, o in enumerate(ok + [False]):
            if o and cur is None:
                cur = i
            elif not o and cur is not None:
                if i - cur > best[1] - best[0]:
                    best = (cur, i)
                cur = None
        if best[1] <= best[0]:
            raise Refusal(T("no angle of the table brings the lines to the screen"))
        return pos[best[0]:best[1]]

    # --- the computation ----------------------------------------------------------------------------------------------
    def _compute(self, b):
        sp = PB.spectrum(b, self.light, m_v=self.m_v)
        ch = {k: PB.chief(b, lam) for k, lam in LINES.items()}
        fan = [PB.chief(b, lam) for lam in FAN]
        fan += [PB.chief(b, lam, y_iris=s * 0.95 * PB.IRIS_R) for lam in MARGIN for s in (1.0, -1.0)]
        fan_lams = list(FAN) + [lam for lam in MARGIN for _s in (1.0, -1.0)]
        V = max(len(c["poly"]) for c in fan)
        rays = np.full((len(fan), V, 2), np.nan, np.float32)
        gp = np.full((len(fan), V), np.nan, np.float32)
        for i, c in enumerate(fan):
            rays[i, :len(c["poly"])] = c["poly"][:, [2, 1]]
            gp[i, :len(c["gp"])] = c["gp"]
        lines_here = self._light_lines()
        meas, note = {}, {}
        for k, lam in LINES.items():
            c = ch[k]
            if lines_here is not None and not any(abs(lam - x) < 0.05 for x in lines_here):
                meas[f"dev_{k}"] = None
                note[f"dev_{k}"] = T("no such line in this lamp's light")
            elif c["fate"] != "screen":
                meas[f"dev_{k}"] = None
                note[f"dev_{k}"] = (T("totally reflected inside the prism") if c["fate"] == "trapped"
                                    else T("misses the screen"))
            else:
                meas[f"dev_{k}"] = _r(c["dev"], 8)
        if ch["405"]["fate"] == "screen" and ch["656"]["fate"] == "screen" and lines_here is None:
            meas["spread"] = _r(abs(ch["405"]["u"] - ch["656"]["u"]), 6)
        else:
            meas["spread"] = None
            note["spread"] = (T("only for the lamp's white light") if lines_here is not None else
                              T("part of it does not reach the screen"))
        meas["light"] = _r(self._luminous_share(sp), 6)
        meas["slit"] = b["w"]
        meas["inc"] = _r(b["incidence"], 8)
        sep = dip = None
        if self.light in PAIRS and sp["lit"]:
            sep, dip = self._pair(sp)
        if sep is None:
            note["sep"] = note["dip"] = T("only for the mercury and sodium lamps' yellow pairs")
        meas["sep"], meas["dip"] = _r(sep, 6), _r(dip, 5)
        rgb = PB.to_rgb(sp["xyz"]).astype(np.float32)[None, :, :] if sp["lit"] else np.zeros((1, 1, 3), np.float32)
        return {"b": b, "sp": sp, "rgb": rgb, "u0": sp["u0"], "n": sp["n"], "rays": rays, "gp": gp,
                "fan_lams": fan_lams, "meas": meas, "note": note, "chief": ch,
                "arr": np.where(np.isfinite(sp["arr"]), sp["arr"], np.nan).astype(np.float32)}

    def _light_lines(self):
        if self.light == "lamp":
            return None
        return [x["lam"] for x in PB.lines_of(self.light)]

    @staticmethod
    def _luminous_share(sp):
        """The light on the screen as a share of what passes the iris (%), luminous: each traced wavelength weighted
        by the light's own spectral radiance there (``L``: the lamp's continuum, or a line's assumed radiance) times
        the eye's sensitivity V(λ) times its share of the wavelength axis (``dlam``; 1 for a line)."""
        from lfphys.tools import colour  # noqa: PLC0415
        num = den = 0.0
        for r in sp["traced"]:
            v = float(colour.cmf(np.array([r["lam"]]), "y")[0]) * r["L"] * r["dlam"]
            num += v * (r["share"] + r["ghost"])
            den += v
        return 100.0 * num / den if den > 0 else None

    def _pair(self, sp):
        """The yellow pair's two centroids' distance and the dip of the luminance between them: the lowest light
        between the centroids below the lower of the highest lights on its two sides (within half the distance beyond
        each centroid), % (0 when the light does not rise again on both sides: one line seen)."""
        l1, l2 = PAIRS[self.light]
        cs = {round(r["lam"], 2): r["c"] for r in sp["traced"]}
        c1, c2 = cs.get(round(l1, 2)), cs.get(round(l2, 2))
        if c1 is None or c2 is None:
            return None, None
        Y = sp["xyz"][:, 1]
        u = sp["u0"] + (np.arange(sp["n"]) + 0.5) * sp["bin"]
        a, b_ = sorted((c1, c2))
        half = 0.5 * (b_ - a)
        btw = np.flatnonzero((u >= a) & (u <= b_))
        if not len(btw):
            return abs(c2 - c1), 0.0
        j = btw[int(np.argmin(Y[btw]))]  # the lowest light between the two lines' centroids
        left = (u >= a - half) & (u <= u[j])
        right = (u >= u[j]) & (u <= b_ + half)
        peak = min(Y[left].max(), Y[right].max())  # a dip needs light rising on both sides of it
        dip = max(0.0, 100.0 * (1.0 - Y[j] / peak)) if peak > 0 else 0.0
        return abs(c2 - c1), dip

    def engine_modules(self):
        mods = ["core.optics.rays", "core.optics.materials", f"core.data:{self.params.get('glass', 'schott_n_bk7')}",
                "core.data:schott_n_bk7", "core.optics.pupil_psf", "core.optics.radiation", "tools.colour"]
        if self.light != "lamp":
            mods.append("core.data_optics:lamp_lines_nist")
        return list(dict.fromkeys(mods))

    # --- messages -----------------------------------------------------------------------------------------------------
    def header(self):
        b = self.ref
        approx = [
            T("the lamp a black body at 2856 K behind a condenser (the slit's luminance set to {L:g} cd/m²); the slit "
              "Lambertian, its image's profile from its middle height (a long slit: every hit counted whatever its "
              "height)", L=PB.L_SLIT),
            T("white light traced every 10 nm from 380 to 780 nm and between them wherever the interpolation "
              "differs from a direct trace (down to {d:g} nm); between the traced wavelengths the line image's place "
              "and shape interpolated", d=PB.MIN_DLAM),
            T("ray optics, but for the iris's diffraction: each line image's profile convolved with the line-spread "
              "function of a round aperture (the engine's Airy pattern) at the beam's own aperture across the table "
              "(about 0.05 mm wide on the screen; an approximation where the rays' blur and the diffraction are "
              "comparable); the light meter reads 0.05 mm bins"),
            T("the colours by the CIE 1931 functions; colours outside sRGB (every pure spectral colour) brought to "
              "its edge"),
            T("the prism's base and ends ground and blackened, the lens's rim too: they absorb (no scattering); the "
              "glasses' indices relative to air, the bench's air n = 1"),
            T("light split off by reflections (the faces' ghosts, about 0.1 %) counted in the light on the screen and "
              "drawn where it falls within the spectrum's window, not beyond it"),
        ]
        if self.light == "lamp" and b["glass"] == "schott_n_sf66":
            approx.append(T("N-SF66's data begin at 390 nm: the lamp's light below it is not traced"))
        if self.light != "lamp":
            approx.append(T("the lamp's lines only (no continuum), each one wavelength; their powers by NIST's strength "
                            "classes: a strong line 1, a medium line 0.2 (an assumption within the classes); the "
                            "sodium doublet D2 : D1 = 2 : 1 (an optically thin lamp; self-absorption lowers it toward "
                            "1 : 1)"))
        h = {
            "title": T("Dispersion: a prism and a screen"),
            "text": T("The lamp's light through a slit, a lens and a 60° prism of a real glass to a screen 1 m away. "
                      "Every ray is refracted by Snell's law at each face with the glass's index at its own "
                      "wavelength, partly reflected by Fresnel's law and absorbed in the glass; the colours on the "
                      "screen are where that light lands."),
            "bench_kind": "prism", "mode": self.mode,
            "bench": self._bench_geometry(),
            "measurables": PRISM_MEAS,
            "units": ({"t": "°", "x": T("mm")} if self.mode == "turn" else
                      {"t": T("mm"), "x": T("mm")} if self.mode == "slit" else
                      {"t": T("s"), "x": T("mm"), "t_show": {"unit": T("ns"), "s": 1e-9}}),
            "approximations": approx, "actions": [],
            "positions": self.positions,
        }
        return h, {}

    def _bench_geometry(self):
        b = self.ref
        zl = b["z_lens"]
        prisms = [[[[_r(z, 6), _r(y, 6)] for z, y in tri] for tri in PB.prism_outlines(bb)] for bb in self.benches]
        sc = b["screen"]
        ends = [sc.pose.points_to_global(np.array([[0.0, s * PB.SCREEN_W / 2, 0.0]]))[0] for s in (-1, 1)]
        return {"glass": b["glass_name"], "n_d": _r(b["n_d"]), "i_min": _r(b["i_min"], 8), "layout": b["layout"],
                "slit_z": _r(b["z_slit"]), "slit_w": b["w"], "iris": {"z": b["z_iris"], "a": PB.IRIS_R},
                "lens": {"z": zl, "t": PB.LENS_T, "semi": PB.LENS_SEMI, "R": PB.LENS_R},
                "prisms": prisms, "screen": [[_r(e[2]), _r(e[1])] for e in ends], "u_sign": b["u_sign"],
                "screen_c": [_r(b["sc_c"][2]), _r(b["sc_c"][1])], "screen_d": [_r(b["D_exit"][2]), _r(b["D_exit"][1])],
                "L": PB.L_SCREEN, "light": self.light}

    def after_header(self):
        for k, s in enumerate(self.shots):
            blobs = {"img": s["rgb"], "rays": s["rays"]}
            if self.mode == "flash":
                blobs["arr"] = s["arr"][None, :]
                blobs["gp"] = s["gp"]
            self.emit({"type": "shot", "t": self.t, "k": k, "u0": _r(s["u0"], 9), "bin": PB.BIN, "n": s["n"],
                       "lams": s["fan_lams"], "inc": _r(s["b"]["incidence"], 8)}, blobs)
        self._checks()

    def _checks(self):
        b = self.ref
        c = PB.chief(b, PB.LAM_D)
        self._check("min_dev", T("deviation of the d line at its minimum"), c["dev"], PB.min_deviation_closed(b["n_d"]),
                    "°", T("the traced ray through the prism set at the symmetric passage, against δ = 2 asin(n sin "
                           "A/2) − A with n = {n:.6f} at 587.56 nm", n=b["n_d"]), tol=1e-9) \
            if b["layout"] == "one" else None
        bal = max(abs(r["balance"]) for s in self.shots for r in s["sp"].get("raw", []))
        self._check("ledger", T("light accounted for"), bal, None, "",
                    T("the trace's ledger: the launched light is the sum of what reaches the screen, leaves, is "
                      "absorbed or falls below the floor, to round-off (the largest relative remainder over the "
                      "traced wavelengths)"), ok=bal < 1e-9)
        if self.light == "lamp":
            n_dir, n_out, worst = 0, 0, 0.0
            for s_ in self.shots:
                sp = s_["sp"]
                n_dir += len(sp["refined"])
                tr = {round(x["lam"], 6): x for x in sp["traced"]}
                V = {k: float(colour.cmf(np.array([x["lam"]]), "y")[0]) * x["L"] for k, x in tr.items()}
                tot = sum(V[k] * x["share"] * x["dlam"] for k, x in tr.items())
                bad = [x for x in sp["refined"] if not x[5] and x[4] < 3 * PB.MIN_DLAM]
                n_out += len(bad)
                if bad and tot > 0:
                    lost = sum(V[round(x[0], 6)] * tr[round(x[0], 6)]["share"] * x[4] for x in bad)
                    worst = max(worst, 100.0 * lost / tot)
            self._check("interp", T("white light between the traced wavelengths: light outside the interpolation's "
                                    "tolerance"), worst, None, "%",
                        T("every interval between two traced wavelengths that reach the screen traced at its middle "
                          "({n} direct traces over the positions) and compared with the interpolation: the place "
                          "within half a bin ({b} mm) or 1/20 of the line image's rms width where it is wider, the "
                          "power within {p:g} %; else halved, down to {d:g} nm. {k} intervals at that step stay "
                          "outside (next to a total-reflection edge); the light in them, of the image's at that "
                          "position: below 1 %", n=n_dir, b=PB.BIN / 2, p=100 * PB.REFINE_P, d=PB.MIN_DLAM, k=n_out),
                        ok=worst < 1.0)
        mv = self.m_v
        self._check("image_h", T("height of the slit's image over the slit's"), mv, None, "",
                    T("the d line's ray from the slit's end on the screen: the vertical magnification of the lens "
                      "(the slit about {s:.0f} mm before it, the screen about {L:.0f} mm after it along the ray)",
                      s=-b["z_slit"] + b["z_lens"], L=PB.L_SCREEN + PB.LENS_GAP), info=True)

    def _k_at(self, t):
        if self.mode == "flash":
            return 0
        k = int(np.searchsorted(np.asarray(self.positions), t + 1e-9, side="right")) - 1
        return max(0, min(len(self.positions) - 1, k))

    def advance(self, t_target):
        self.t = float(t_target)

    def frame(self):
        k = self._k_at(self.t)
        s = self.shots[k]
        out = {"k": k, "meas": s["meas"]}
        if s["note"]:
            out["meas_note"] = s["note"]
        if self.mode == "flash":
            out["front"] = _r(self.t * PB.C_MM_S)
        return out, {}

    def axis_values(self):
        if self.mode == "flash":
            raise ValueError("a flash is a recording in time, not an axis")
        return list(self.positions)


# --- colours through filters -----------------------------------------------------------------------------------------
COLOUR_MEAS = [
    {"id": "Y", "label": T("Brightness seen, of the white paper without a filter"), "unit": "%"},
    {"id": "x", "label": T("Chromaticity x")},
    {"id": "y", "label": T("Chromaticity y")},
    {"id": "Yt", "label": T("The filter passes, of the light's brightness"), "unit": "%"},
]


class ColourWorld(_Base):
    default_speed = 1.0

    @classmethod
    def check_params(cls, params):
        for k, opts in (("clight", CB.LIGHTS), ("paper", CB.PAPERS), ("filter", CB.FILTERS)):
            if params.get(k) not in opts:
                raise Refusal(T("unknown {what}: {v}", what=k, v=params.get(k)))

    @classmethod
    def estimate_bytes(cls, params):
        return None

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.check_params(p)
        L, P, F = p["clight"], p["paper"], p["filter"]
        self.s = CB.seen(L, P, F)
        self.direct = CB.seen(L, P, "none")
        self.white = CB.seen(L, "white", F)
        self.fl = CB.filter_light(L, F)
        self.t = 0.0

    def engine_modules(self):
        mods = ["core.data_optics:colorchecker_liu", "core.optics.radiation", "tools.colour"]
        if self.params["filter"] != "none":
            mods.insert(0, "core.data_optics:filter_glasses_schott")
        return mods

    def header(self):
        approx = [
            T("the eye as the CIE 1931 standard observer, without chromatic adaptation: a white paper in the lamp's "
              "light is shown orange, as a camera set for daylight shows it; an eye adapted to the lamp sees it "
              "white"),
            T("400–700 nm, the colour chart's measured range (the rest adds {a:.2f} % to the white paper's "
              "brightness in the lamp's light, {b:.2f} % in sunlight)", a=100 * CB.ends_share("lamp"),
              b=100 * CB.ends_share("sun")),
            T("sunlight as a black body at the Sun's 5772 K (its shape only: the atmosphere's absorption not counted)"),
            T("the filters {d:g} mm thick, light through them at normal incidence", d=CB.FILTER_MM),
        ]
        from lfphys.tools import colour  # noqa: PLC0415
        lin = {k: np.clip(np.asarray(v["XYZ"]) @ colour.XYZ_TO_SRGB.T, 0, None)
               for k, v in (("seen", self.s), ("direct", self.direct), ("white", self.white))}
        # one exposure: the white paper without a filter in this light has its largest channel at 1
        top = float(np.max(np.clip(CB.seen(self.params["clight"], "white", "none")["XYZ"] @ colour.XYZ_TO_SRGB.T,
                                   0, None)))
        rgb = {k: (v / top).tolist() for k, v in lin.items()}
        h = {"title": T("Colours and filters"),
             "text": T("A coloured paper in the lamp's light or in sunlight, seen through a colour filter: the light "
                       "that reaches the eye at each wavelength is the light's spectrum times the paper's reflectance "
                       "times the filter's transmittance; its colour by the CIE 1931 functions."),
             "bench_kind": "colours", "measurables": COLOUR_MEAS, "units": {"t": T("s")}, "approximations": approx,
             "actions": [],
             "colours": {"light": self.params["clight"], "paper": self.params["paper"], "filter": self.params["filter"],
                         "filter_glass": CB.FILTERS[self.params["filter"]], "rgb": rgb,
                         "below_limit": self.s["below_limit"], "lam0": float(CB.LAMS[0]), "dlam": 1.0}}
        spec = np.stack([self.s["S"] / self.s["S"].max(), self.s["rho"], self.s["tau"], self.s["E"] / self.s["S"].max()])
        return h, {"spec": spec.astype(np.float32)}

    def after_header(self):
        F = self.params["filter"]
        if F != "none":
            (x, y), (xs, ys) = CB.schott_A(F)
            self._check("schott_A", T("the filter's colour under a 2856 K lamp against SCHOTT's"), x, xs, "",
                        T("chromaticity x of the {g} filter at {d:g} mm in a 2856 K black body's light (380–780 nm), "
                          "against SCHOTT's printed x under illuminant A (y {y:.4f} against {ys}): within 0.005, the "
                          "colour functions' fit and the printed three decimals", g=CB.FILTERS[F], d=CB.FILTER_MM,
                          y=y, ys=ys), ok=abs(x - xs) < 0.005 and abs(y - ys) < 0.005)
        self._check("white", T("white paper without a filter"), float(CB.seen(self.params["clight"], "white",
                                                                               "none")["XYZ"][1]), 100.0, "%",
                    T("the reference of the brightness scale"), tol=1e-12)

    def advance(self, t_target):
        self.t = float(t_target)

    def frame(self):
        return {"meas": {"Y": _r(self.s["XYZ"][1], 6), "x": _r(self.s["x"], 6), "y": _r(self.s["y"], 6),
                         "Yt": _r(self.fl["Yt"], 6)}}, {}


# --- the rainbow -----------------------------------------------------------------------------------------------------
RAINBOW_MEAS = [
    {"id": "bow_w", "label": T("Primary bow at 550 nm: light reflected at the water's surface"), "unit": "°"},
    {"id": "bow_g", "label": T("Primary bow at 550 nm: light reflected at the glass's outer surface"), "unit": "°"},
    {"id": "bow_400", "label": T("Primary bow at 400 nm (violet edge)"), "unit": "°"},
    {"id": "bow_700", "label": T("Primary bow at 700 nm (red edge)"), "unit": "°"},
    {"id": "sec", "label": T("Secondary bow at 550 nm"), "unit": "°"},
    {"id": "band", "label": T("Alexander's dark band at 550 nm"), "unit": "°"},
]


class RainbowWorld(_Base):
    default_speed = 1.0

    @classmethod
    def check_params(cls, params):
        if params.get("body") not in RB.BODIES or params.get("rlight") not in RB.LIGHTS:
            raise Refusal(T("unknown body or light"))

    @classmethod
    def estimate_bytes(cls, params):
        return None

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.check_params(p)
        self.body, self.rl = p["body"], p["rlight"]
        self.sky = RB.sky(self.body, self.rl)
        self.edges = {lam: RB.sky_edges(self.body, lam) for lam in (400.0, 550.0, 700.0)}
        self.t = 0.0

    def engine_modules(self):
        mods = ["core.optics.rays", "core.data:water", "theories.approx.rainbow", "tools.colour"]
        if self.body != "drop":
            mods.insert(2, "core.data:schott_borofloat33")
        if self.rl == "na":
            mods.append("core.data_optics:lamp_lines_nist")
        return mods

    def header(self):
        approx = [
            T("ray optics: the drop and the flask much larger than the wavelength (no supernumerary bows, no glory)"),
            T("water at 20 °C by IAPWS R9-97, relative to air taken as n = 1; water's absorption not counted"),
            T("a parallel beam; the Sun's disc as a uniform disc of 0.266° radius (its limb's darkening not "
              "counted), the lamps as points"),
        ]
        if self.body != "drop":
            approx.append(T("the flask: a water sphere of {r:g} mm radius in a glass wall of {w:g} mm (a stated size), "
                            "n_d of the wall {n:.4f} (the borosilicate's band 1.4714–1.4735; DURAN's dispersion taken "
                            "as BOROFLOAT 33's)", r=RB.FLASK_RI, w=RB.FLASK_WALL,
                            n=RB.ND_BAND[0] if self.body == "flask_bf33" else RB.ND_BAND[1]))
        h = {"title": T("The rainbow: a drop and a flask"),
             "text": T("A parallel beam on a sphere of water (a raindrop) or on a round flask of water: every ray is "
                       "refracted and reflected at each surface by Snell's and Fresnel's laws and followed through "
                       "every reflection inside; the sky's colour at each angle from the point opposite the Sun is "
                       "the light that leaves the drop in that direction."),
             "bench_kind": "rainbow", "measurables": RAINBOW_MEAS, "units": {"t": T("s")}, "approximations": approx,
             "actions": [],
             "rainbow": {"body": self.body, "light": self.rl, "alpha0": 0.0, "dalpha": RB.DALPHA,
                         "R": self.sky["R"], "drop": self.body == "drop"}}
        from lfphys.tools import colour  # noqa: PLC0415
        sk = np.stack([np.clip(self.sky[k] @ colour.XYZ_TO_SRGB.T, 0, None) for k in ("k1", "k2", "other")])
        top = float(np.percentile(sk[0].max(axis=1), 99.9)) or 1.0
        return h, {"sky": (sk / top).astype(np.float32)}

    def after_header(self):
        e = self.edges[550.0]
        if self.body == "drop":
            m = RB.Water().n(550.0)
            for lam in (400.0, 550.0, 700.0):
                d = RB.descartes_alpha(RB.Water().n(lam), 2)
                self._check(f"descartes_{int(lam)}", T("primary bow at {lam:g} nm: traced and Descartes'", lam=lam),
                            self.edges[lam]["edge_water"], d, "°",
                            T("the largest angle of the light reflected once inside ({n} rays), against Descartes' "
                              "closed form for n = {m:.6f}", n=RB.N_B, m=RB.Water().n(lam)), tol=1e-6)
            self._check("descartes_sec", T("secondary bow at 550 nm: traced and Descartes'"), e["sec"],
                        RB.descartes_alpha(m, 3), "°", T("the smallest angle of the light reflected twice inside, "
                                                         "against Descartes' closed form"), tol=1e-6)
            a = RB.sky_edges("drop", 550.0, air_rel=1.00028)["edge_water"]
            self._check("air", T("the bow at 550 nm with air's own index"), a, e["edge_water"], "°",
                        T("the drop in air of n = 1.00028 (Ciddor's formula, about 1 + 2.8·10⁻⁴: the engine's "
                          "interfaces module) against n = 1: the shift this world leaves out"), info=True)
        else:
            thin = RB.sky_edges(self.body, 550.0, wall=1e-4)["edge_water"]
            drop = RB.sky_edges("drop", 550.0)["edge_water"]
            self._check("thin_wall", T("a vanishing wall gives the drop's bow"), thin, drop, "°",
                        T("the flask's bow by reflection at the water's surface with a wall of 0.1 µm, against the "
                          "drop's at 550 nm"), tol=1e-4)
            for w in (1.0, 2.0):
                v = RB.sky_edges(self.body, 550.0, wall=w)["edge_ga"]
                self._check(f"wall_{int(w)}", T("the glass bow at 550 nm with a {w:g} mm wall", w=w), v,
                            e["edge_ga"], "°", T("the wall's thickness is a stated size: its sensitivity"), info=True)
        worst = max(abs(x["balance"]) for x in self.sky["edges"])
        self._check("ledger", T("light accounted for"), worst, None, "",
                    T("the trace's ledger: the launched light is what leaves plus what falls below the floor, to "
                      "round-off"), ok=worst < 1e-9)

    def advance(self, t_target):
        self.t = float(t_target)

    def frame(self):
        e4, e5, e7 = (self.edges[x] for x in (400.0, 550.0, 700.0))
        meas = {"bow_w": _r(e5.get("edge_water"), 7), "bow_g": _r(e5.get("edge_ga"), 7),
                "bow_400": _r(e4.get("edge_ga", e4.get("edge_water")) if self.body != "drop" else e4["edge_water"], 7),
                "bow_700": _r(e7.get("edge_ga", e7.get("edge_water")) if self.body != "drop" else e7["edge_water"], 7),
                "sec": _r(e5.get("sec"), 7) if self.body == "drop" else None}
        meas["band"] = _r(meas["sec"] - meas["bow_w"], 6) if meas["sec"] is not None else None
        note = {}
        if self.body == "drop":
            note["bow_g"] = T("a drop has no glass")
        else:
            note["sec"] = note["band"] = T("the flask's light reflected twice comes from many paths through the wall: "
                                           "no single secondary bow is read")
        return {"meas": meas, "meas_note": note}, {}
