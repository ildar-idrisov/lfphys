# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""u35's beam-shift experiment (design ``lfphys/sources/explore_EX2b_2026-11-27_design.md`` §6.5; the Explore screen
«Beam shifts»): a He–Ne beam focused through the D-shaped block's curved face so that its waist lies on the flat face,
reflected there (total reflection beyond the critical angle, partial below it), and the plane through the reflection
point perpendicular to the reflected beam imaged onto a photon-counting position-sensitive detector. The world of a
set-up whose ``experiment`` is ``beam_shifts`` (``viz.Simulation`` hands it this class).

What the run computes (``engine/beam.py``; every number by the engine lfphys):
* the reflected beam's exact centroid across the beam (the Goos–Hänchen shift D) and sideways (the Imbert–Fedorov
  shift), its reflected power R and its intensity at the imaged plane, by the vectorial angular spectrum
  (``core.optics.beam_reflection``: every plane-wave component reflected with its own r_s, r_p in its own plane of
  incidence); the first-order closed forms (Aiello and Woerdman; Artmann's for s and p at total reflection) where
  their own expansion says they apply; the plane wave's R;
* the curved face's focusing: the injected beam per plane (it is astigmatic) and the image of the reflection point
  through the face (magnified n times in the plane of incidence, not across it), by the face's ray matrices;
* the photons: a Poisson stream from the source, each photon through the block's way in (curved face, glass), reflected
  with the beam's R, through the reflection arm's crossing, landing where the reflected intensity puts it (the Born rule
  on the computed density), counted by the detector with its efficiency, dark counts and dead time
  (``theories.models.photodetector``, as the bench's detectors) when it lands in the detector's read-out window;
* the measured centroid of the clicks with its standard error, and its expectation for this detector (the window's
  centroid, pulled toward the window's centre by the dark counts).
"""

from __future__ import annotations

import math

import numpy as np
from lfviz.errors import Refusal
from lfviz.sim import Simulation as BaseSimulation

from lfphys.i18n import T, join

from .engine import beam as BM
from .engine.bench import (DETECTORS, MATERIAL_NAME, SHORT, DetectorState, blocks, build_structure, crossing_T,
                           detector_of, rng_for)

#: what the header sends as its measurables (the readouts of the screen «Beam shifts»); lengths in nm
BEAM_MEASURABLES = [
    {"id": "t_c", "label": T("Counting time"), "unit": "s"},
    {"id": "n_hits", "label": T("Clicks in the detector's window"), "unit": ""},
    {"id": "n_dark", "label": T("Dark counts among the clicks (known in the simulation)"), "unit": ""},
    {"id": "D_meas", "label": T("GH shift D, measured"), "unit": "nm",
     "sigma": "D_se", "ref": "D_det", "ref_label": T("expected for this detector")},
    {"id": "D_se", "label": T("Standard error of the clicks' mean position along D"), "unit": "nm"},
    {"id": "D_det", "label": T("GH shift D expected for this detector (its window, its dark counts)"), "unit": "nm"},
    {"id": "D_beam", "label": T("GH shift D of the whole beam"), "unit": "nm", "ref": "D_closed",
     "ref_label": T("closed form")},
    {"id": "D_closed", "label": T("GH shift D by the first-order closed form (where it applies)"), "unit": "nm"},
    {"id": "Y_meas", "label": T("IF shift, measured"), "unit": "nm", "sigma": "Y_se",
     "ref": "Y_det", "ref_label": T("expected for this detector")},
    {"id": "Y_se", "label": T("Standard error of the clicks' mean position sideways"), "unit": "nm"},
    {"id": "Y_det", "label": T("IF shift expected for this detector (its window, its dark counts)"), "unit": "nm"},
    {"id": "Y_beam", "label": T("IF shift of the whole beam"), "unit": "nm", "ref": "Y_closed",
     "ref_label": T("closed form")},
    {"id": "Y_closed", "label": T("IF shift by the first-order closed form (where it applies)"), "unit": "nm"},
    {"id": "R_beam", "label": T("Reflected power R of the beam"), "unit": "", "ref": "R_plane",
     "ref_label": T("plane wave")},
    {"id": "R_plane", "label": T("Reflected power fraction of a plane wave at the beam's angle"), "unit": ""},
]
HITS_SHOWN = 24  # the latest clicks in the window sent per frame (the view's dots); the sums are exact anyway
STAT_AT = (1e4, 1e5, 1e6, 1e7)  # the number of clicks at which the sample is compared with its expectation


def _same(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return math.isclose(float(a), float(b), rel_tol=1e-12, abs_tol=0.0)
    return a == b


def _nm(x):
    """A computed length (nm) for a readout: to 10⁻⁶ nm (the quadrature's error is about 10⁻⁸ nm; what is below a
    femtometre is round-off: the IF shift of s or p light, 0 by symmetry, comes out 10⁻¹⁰ nm)."""
    return None if x is None else round(float(x), 6) + 0.0


class BeamSimulation(BaseSimulation):
    speed_range = (1e-3, 1e3)

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.params = dict(params)
        self.rng = rng_for(seed, self.params)  # an independent sample per set-up (bench.rng_for)
        self._buf = []
        self.seg = -1
        try:
            self._apply(self._compute(self.params), T("start"))
        except ValueError:
            raise
        except Exception as e:  # reported as a refused world (the runner catches ValueError), never a crash
            err = f"{type(e).__name__}: {e}"
            raise Refusal(T("internal error of the world: {err}", err=type(e).__name__), detail=err) from e
        self.default_speed = 1.0  # one world second per played second: 2·10⁵ photons per played second

    # --- the set-up's numbers -------------------------------------------------------------------------------------
    @classmethod
    def check_params(cls, params):
        """The beam needs k w0 ≥ 30 in the incidence medium (``beam_reflection.MIN_KW0``) and a spectrum that reaches
        neither normal nor grazing incidence (the engine's own refusal, when the world is built)."""
        lam, w0 = float(params["lam_nm"]), float(params["w0_um"]) * 1e3
        st = build_structure(params)
        kw0 = 2 * math.pi * st.n_in / lam * w0
        if kw0 < BM.BR.MIN_KW0:
            raise Refusal(T("k w₀ = {kw0:.3g} is below {lim:g}: a waist of {w:g} µm is not a paraxial Gaussian beam",
                            kw0=kw0, lim=BM.BR.MIN_KW0, w=float(params["w0_um"])),
                          T("choose a larger waist w₀"))

    def _compute(self, p) -> dict:
        """Everything the set-up p fixes (no state of the world is touched): the beam's numbers, the curves, the block's
        crossings, the focusing, the detector and the expectations of a measurement."""
        st = build_structure(p)
        lam, th, w0, pol = float(p["lam_nm"]), float(p["theta_deg"]), float(p["w0_um"]) * 1e3, p["beam_pol"]
        ns, ds = [complex(n) for n in st.ns], [float(d) for d in st.ds]
        try:
            b = BM.beam_numbers(ns, ds, lam, th, w0, pol)
            cv = BM.curves(tuple(ns), tuple(ds), lam, w0, pol)
        except ValueError as e:  # the engine's refusals (k w0, the spectrum reaching normal or grazing incidence)
            raise Refusal(T("the beam cannot be computed here: {why}", why=e.args[0] if e.args else str(e)),
                          T("choose another angle or waist")) from None
        bl = blocks(p, lam)
        p_in, t_R = crossing_T(bl["in"]), crossing_T(bl["R"])
        foc = None
        if p["med_in"] != "air" and float(p["block_mm"]) > 0:
            foc = BM.focusing(st.n_in, lam, w0, float(p["block_mm"]) * 1e6)
        det = detector_of(p)
        rate = float(p["rate"]) if p["shutter"] == "open" else 0.0
        p_reach = p_in * b["R"] * t_R * b["p_window"]
        lam_ph = rate * p_reach * det.eta  # photon clicks per second before the dead time
        lam_d = det.dark_rate
        share = lam_ph / (lam_ph + lam_d) if lam_ph + lam_d > 0 else 0.0  # dead time takes both kinds alike
        cdf = np.cumsum(b["cells_p"])
        cdf /= cdf[-1]
        return {"p": dict(p), "st": st, "ns": ns, "ds": ds, "lam": lam, "th": th, "w0": w0, "pol": pol, "b": b,
                "cv": cv, "bl": bl, "p_in": p_in, "t_R": t_R, "foc": foc, "det": det, "rate": rate,
                "p_reach": p_reach, "lam_ph": lam_ph, "share": share, "cdf": cdf,
                "D_det": b["D_window"] * share, "Y_det": b["Y_window"] * share}

    def _apply(self, c, reason):
        """Make the computed set-up the world's (a new segment: the counters start anew) and say so."""
        self.c = c
        self.params = c["p"]
        self.seg += 1
        old = getattr(self, "dstate", None)
        self.dstate = old if old is not None and old.d == c["det"] else DetectorState(c["det"], self.rng, self.t)
        self.dstate.t = self.t  # no dark counts are owed to the time before this segment
        self.t0 = self.t
        self.acc = {"emit": 0, "arr": 0, "n": 0, "dark": 0, "sx": 0.0, "sy": 0.0, "sxx": 0.0, "syy": 0.0,
                    "hx": np.zeros(BM.HIST_BINS), "hy": np.zeros(BM.HIST_BINS), "px": np.zeros(0), "py": np.zeros(0)}
        self.stat_next = 0
        self._segment_message(reason)
        self._checks()

    # --- messages ---------------------------------------------------------------------------------------------------
    def _msg(self, meta, blobs=None):
        if self._buf is not None:
            self._buf.append((meta, blobs))
        else:
            self.emit(meta, blobs)

    def after_header(self):
        buf, self._buf = self._buf, None
        for meta, blobs in buf:
            self.emit(meta, blobs)

    def _check(self, cid, label, value, ref, unit="", note="", tol=1e-9, ok=None, info=False):
        rel = None
        if ref is not None and value is not None and ref != 0 and math.isfinite(value):
            rel = (value - ref) / abs(ref)
        d = {"type": "check", "t": self.t, "id": f"{cid}{self.seg}", "label": label, "value": value, "ref": ref,
             "unit": unit, "rel": rel, "group": T("Segment {seg:d}: the beam", seg=self.seg), "note": note, "tol": tol}
        if info:
            d["info"] = True
        elif ok is not None:
            d["ok"] = bool(ok)
        self._msg(d)

    def _segment_message(self, reason):
        c, b, p = self.c, self.c["b"], self.c["p"]
        det = c["det"]
        cf = b["closed"]
        foc = c["foc"]
        setup = {
            "experiment": "beam_shifts", "lam": c["lam"], "theta": float(p["theta_deg"]), "w0": c["w0"],
            "pol": c["pol"], "pol_label": BM.POL_NAME[c["pol"]], "n_in": c["st"].n_in, "n_out": c["st"].n_out,
            "med_in": p["med_in"], "med_out": p["med_out"],
            "med_in_name": MATERIAL_NAME.get(p["med_in"], p["med_in"]),
            "med_out_name": MATERIAL_NAME.get(p["med_out"], p["med_out"]),
            "theta_c": b["theta_c"], "kw0": b["kw0"], "rate": float(p["rate"]), "shutter": p["shutter"],
            "det": {"id": p["det"], "eta": det.eta, "dark": det.dark_rate, "dead": det.dead_time,
                    "title": dict(DETECTORS)[p["det"]]},
            "window": b["window"], "n_grid": b["n_grid"], "dx": b["dx"], "p_window": b["p_window"],
            "p_in": c["p_in"], "t_R": c["t_R"], "p_reach": c["p_reach"], "rate_clicks": c["lam_ph"],
            "block_mm": float(p["block_mm"]),
            "tau": None if c["bl"]["in"] is None else c["bl"]["in"]["tau"],
            "Tc": None if c["bl"]["in"] is None else c["bl"]["in"]["Tc"]["s"],
            "D": _nm(b["D"]), "Y": _nm(b["Y"]), "D_surface": _nm(b["D_surface"]), "R": b["R"], "R_plane": b["R_plane"],
            "D_window": _nm(b["D_window"]), "Y_window": _nm(b["Y_window"]), "D_det": _nm(c["D_det"]),
            "Y_det": _nm(c["Y_det"]),
            "closed": cf, "artmann": b["artmann"], "critical_in_band": b["critical_in_band"],
            "focus": None if foc is None else {pl: {k: foc[pl][k] for k in ("waist_beyond_face", "w_air",
                                                                             "image_from_face", "magnification")}
                                               for pl in ("tangential", "sagittal")},
        }
        blobs = {"spot": np.asarray(b["spot"], np.float64), "spot_x": np.asarray(b["spot_x"], np.float64),
                 "fin": np.asarray(c["cv"]["finite"], np.float64).ravel(),
                 "cl": np.asarray(c["cv"]["closed"], np.float64).ravel()}
        meta = {"type": "beam", "t": self.t, "seg": self.seg, "reason": reason, "setup": setup}
        if self.seg > 0:  # the first segment's are the header's (the same in every point of an atlas: no bytes)
            meta["approx"] = self._approximations()
        self._msg(meta, blobs)

    def _approximations(self):
        c = self.c
        out = [T("A Gaussian beam of one wavelength with its waist w₀ on the flat face, reflected component by "
                 "component (the vectorial angular spectrum: each plane wave with its own r_s, r_p in its own plane "
                 "of incidence, lfphys beam_reflection): exact for that beam, with the quadrature's error in the "
                 "checks. The source's line (0.002 nm) would change the shifts by a few parts in a million."),
               T("The centroid is that of the energy flux through the plane perpendicular to the reflected beam at the "
                 "reflection point (Aiello and Woerdman); the transverse field's centroid differs by (1/k)·O((k w₀)⁻⁴) "
                 "(lfphys beam_reflection). The incidence glass is taken by the real part of its index (κ changes the "
                 "shifts by less than 10⁻⁶ of them)."),
               T("The detector images that plane: the block's curved face magnifies it {n:.4f} times in the plane of "
                 "incidence and not across it, at two depths (computed in the set-up); an ideal lens and the "
                 "calibration bring every click's position back to the imaged plane, its zero on the geometric "
                 "reflection's axis (an idealisation: a real magnification scales s and p alike).",
                 n=c["st"].n_in),
               T("The detector counts photons with a position: the SPCM-AQRH-14's efficiency and dead time, and its "
                 "dark-count rate (100 s⁻¹) spread evenly over the read-out window of ±{k:g} w₀ (no data sheet of an "
                 "imaging photon counter was read: stated); a click's position is exact within the intensity grid's "
                 "cell (π w₀/12 = {d:.3g} w₀), uniform within it.", k=BM.WINDOW_W0, d=math.pi / 12),
               T("The window cuts the reflected beam's slowly decaying tail near the critical angle: the expected "
                 "centroid of this measurement (the window's, with the dark counts) is computed and shown beside the "
                 "whole beam's."),
               T("Near the critical angle the measured IF shifts reported in the literature are about 1.5 times the "
                 "Schilling formula (Bliokh and Aiello 2013): not resolved by theory.")]
        if c["foc"] is not None:
            out.append(T("The source's optics put the waist on the flat face: through the cylindrical face the beam "
                         "in air must be astigmatic (a spherical lens with a cylindrical one, ideal lenses; the waists "
                         "they must make are computed in the set-up). The curved face is crossed along a radius at "
                         "normal incidence (Fresnel, s and p alike) and the glass absorbs along the radius "
                         "(materials.internal_transmittance); the ghost the curved face reflects is not followed."))
        return out

    def _checks(self):
        c, b = self.c, self.c["b"]
        w0 = c["w0"]
        cf = b["closed"]
        self._check("quad", T("The centroid's quadrature: its own error estimate"), b["quad_error"], 0.0, "nm",
                    tol=1e-3, ok=b["quad_error"] <= 1e-3,
                    note=T("the change of the four centroid coordinates and of R·w₀ from half the nodes "
                           "(lfphys beam_reflection.reflect)"))
        crit = b["critical_in_band"]
        tolg = 5e-3 if crit else 1e-6  # near θ_c the grid's aliasing ∝ 1/n: at most 3.2·10⁻³ of D on the screen's grid
        dg = abs(b["grid_D"] - b["D"])
        self._check("grid", T("The photons' landing density (the intensity grid) has the beam's exact centroid"),
                    b["grid_D"], b["D"], "nm", tol=tolg,
                    ok=dg <= tolg * max(abs(b["D"]), 1.0) and abs(b["grid_R"] - b["R"]) <= tolg,
                    note=T("{n:d} × {n:d} points summed by FFT against the quadrature (its reflected power {rg:.8f} "
                           "against R = {r:.8f}); {why}", n=b["n_grid"], rg=b["grid_R"], r=b["R"],
                           why=T("the beam straddles the critical angle: the grid's centroid converges only as 1/n "
                                 "(the reflected field's slow tail), tolerance 0.5 %") if crit else
                           T("tolerance 10⁻⁶ (relative)")))
        applies = cf["applies"]
        if cf["gh"] is not None:
            eps = cf["eps"]
            note = (T("Aiello and Woerdman, first order in 1/(k w₀); expansion parameter ε = {e:.3g}, tolerance 3ε² "
                      "(their neglected order)", e=eps) if applies else
                    T("the closed form does not apply here: ε = {e:.3g} ≥ 0.05 (near the critical angle the first "
                      "order diverges; the finite beam does not)", e=eps))
            tol = 3 * eps * eps
            self._check("cfD", T("The finite beam's GH shift D against the first-order closed form"), b["D"],
                        cf["gh"], "nm", tol=tol, ok=abs(b["D"] - cf["gh"]) <= tol * abs(cf["gh"]) + 1e-6,
                        info=not applies, note=note)
            self._check("cfY", T("The finite beam's IF shift against the first-order closed form"), b["Y"],
                        cf["if"], "nm", tol=tol, ok=abs(b["Y"] - cf["if"]) <= tol * abs(cf["if"]) + 1e-6,
                        info=not applies, note=note)
            if b["artmann"] is not None:
                self._check("art", T("Aiello and Woerdman's D at total reflection is Artmann's closed form"), cf["gh"],
                            b["artmann"], "nm", tol=1e-9, ok=abs(cf["gh"] - b["artmann"]) <= 1e-9 * abs(b["artmann"]),
                            note=T("k₁D_s = 2 sin θ/√(sin²θ − n²), D_p = D_s n²/((1 + n²) sin²θ − n²) against the "
                                   "derivative of the engine's r (lfphys beam_reflection)"))
        self._check("Rpl", T("The beam's reflected power against the plane wave's at its angle"), b["R"],
                    b["R_plane"], "", info=True,
                    note=T("a finite beam's components meet the face at angles around θ: near the critical angle some "
                           "of them are only partly reflected"))
        bl = c["bl"]
        if bl["in"] is not None:
            n = bl["in"]["n"]
            Tc = bl["in"]["Tc"]["s"]
            self._check("face", T("The curved face at normal incidence: T = 4n/(n + 1)²"), Tc, 4 * n / (n + 1) ** 2, "",
                        tol=1e-12, ok=abs(Tc - 4 * n / (n + 1) ** 2) <= 1e-12,
                        note=T("the engine's transfer matrices against Fresnel's closed form"))
            tau = bl["in"]["tau"]
            self._check("tau", T("The glass along the block's radius: internal transmittance τᵢ"), tau, None, "",
                        info=True, note=T("lfphys materials.internal_transmittance of {mat} over {d:g} mm at {lam:g} nm "
                                          "(κ = {k:.3g}); the way in and the reflection arm cross it once each",
                                          mat=SHORT.get(c["p"]["med_in"], c["p"]["med_in"]), d=bl["in"]["L_mm"],
                                          lam=c["lam"], k=bl["in"]["kappa"]))
        foc = c["foc"]
        if foc is not None:
            R, n = foc["radius"], foc["n"]
            t_img, s_img = foc["tangential"]["image_from_face"], foc["sagittal"]["image_from_face"]
            self._check("imgT", T("The reflection point seen through the curved face, in the plane of incidence: its "
                                  "image at the centre of curvature"), t_img / 1e6, R / 1e6, "mm", tol=1e-12,
                        ok=abs(t_img - R) <= 1e-12 * R,
                        note=T("the face's ray matrices (lfphys beam_reflection.curved_face_abcd) against the closed "
                               "form: rays from the centre meet the face along its normal; magnification {m:.6f} "
                               "(closed form n = {n:.6f})", m=foc["tangential"]["magnification"], n=n))
            self._check("imgS", T("The reflection point seen through the curved face, across the plane of incidence: "
                                  "its image at R/n"), s_img / 1e6, R / n / 1e6, "mm", tol=1e-12,
                        ok=abs(s_img - R / n) <= 1e-12 * R,
                        note=T("across the plane of incidence the face is flat; magnification {m:.6f} (closed form 1)",
                               m=foc["sagittal"]["magnification"]))
            wt, ws = foc["tangential"]["w_air"], foc["sagittal"]["w_air"]
            self._check("inj", T("The injected beam (astigmatic): its waists in air, in and across the plane of "
                                 "incidence"), wt / 1e3, None, "µm", info=True,
                        note=T("in the plane of incidence a waist of {wt:.4g} µm {dt:.4g} mm beyond the curved face, "
                               "across it {ws:.4g} µm {ds:.4g} mm beyond it, for a waist of {w0:g} µm on the flat face "
                               "(q through the face's matrices backwards, lfphys gaussian_beam)",
                               wt=wt / 1e3, dt=foc["tangential"]["waist_beyond_face"] / 1e6, ws=ws / 1e3,
                               ds=foc["sagittal"]["waist_beyond_face"] / 1e6, w0=w0 / 1e3))

    def _stat_check(self):
        """The sample against the distribution it was drawn from (information only: a check of the sampling, not of
        the physics): the clicks' mean position against its expectation for this detector, in standard errors."""
        a, c = self.acc, self.c
        n = a["n"]
        if n < 2:
            return
        m = self._means()
        zD = (m["D_meas"] - c["D_det"]) / m["D_se"] if m["D_se"] else 0.0
        zY = (m["Y_meas"] - c["Y_det"]) / m["Y_se"] if m["Y_se"] else 0.0
        self._check("stat", T("The clicks' mean position against its expectation for this detector"), m["D_meas"],
                    c["D_det"], "nm", info=True,
                    note=T("{n:d} clicks ({d:d} dark): along D z = {zd:+.2f}, sideways z = {zy:+.2f} (a check of the "
                           "sampling, not of the physics)", n=int(n), d=int(a["dark"]), zd=zD, zy=zY))

    # --- the photons ------------------------------------------------------------------------------------------------
    def max_step(self):
        return 1.0

    def next_event_time(self):
        return None

    def _land(self, k):
        """Positions (nm) of k photons landing in the window: a cell by the computed density, uniform within it."""
        c = self.c
        xs = c["b"]["cells_x"]
        m = len(xs)
        d = c["b"]["dx"]
        idx = np.searchsorted(c["cdf"], self.rng.random(k), side="right")
        idx = np.minimum(idx, m * m - 1)
        x = xs[idx // m] + (self.rng.random(k) - 0.5) * d
        y = xs[idx % m] + (self.rng.random(k) - 0.5) * d
        return x, y

    def advance(self, t_target):
        c, a = self.c, self.acc
        dt = t_target - self.t
        if dt <= 0:
            return
        if c["rate"] > 0:
            k = int(self.rng.poisson(c["rate"] * dt))
            n_arr = int(self.rng.binomial(k, c["p_reach"])) if k else 0
            a["emit"] += k
            times = np.sort(self.rng.uniform(self.t, t_target, n_arr))
            x, y = self._land(n_arr)
        else:
            times, x, y = np.zeros(0), np.zeros(0), np.zeros(0)
        a["arr"] += len(times)
        _t, _tags, dark, used, _n_det, _n_dark = self.dstate.step(t_target, times)
        nd = int(np.sum(dark))
        W = c["b"]["window"]
        cx = np.empty(len(dark))
        cy = np.empty(len(dark))
        cx[~dark], cy[~dark] = x[used], y[used]
        cx[dark], cy[dark] = self.rng.uniform(-W, W, nd), self.rng.uniform(-W, W, nd)
        a["n"] += len(cx)
        a["dark"] += nd
        a["sx"] += float(np.sum(cx))
        a["sy"] += float(np.sum(cy))
        a["sxx"] += float(np.sum(cx * cx))
        a["syy"] += float(np.sum(cy * cy))
        L = BM.SPOT_W0 * c["w0"]
        a["hx"] += np.histogram(-cx, BM.HIST_BINS, (-L, L))[0]  # along D: forward = −x_r (beam_reflection's frame)
        a["hy"] += np.histogram(cy, BM.HIST_BINS, (-L, L))[0]
        if len(cx):
            a["px"] = np.concatenate([a["px"], -cx[-HITS_SHOWN:]])[-HITS_SHOWN:]
            a["py"] = np.concatenate([a["py"], cy[-HITS_SHOWN:]])[-HITS_SHOWN:]
        self.t = t_target
        crossed = False
        while self.stat_next < len(STAT_AT) and a["n"] >= STAT_AT[self.stat_next]:
            self.stat_next += 1
            crossed = True
        if crossed:  # once per step, however many marks it passed
            self._stat_check()

    def _means(self):
        """The clicks' mean position (forward along D = −x_r, sideways y) and the standard errors of the means."""
        a = self.acc
        n = a["n"]
        if n == 0:
            return {"D_meas": None, "D_se": None, "Y_meas": None, "Y_se": None}
        mx, my = a["sx"] / n, a["sy"] / n
        if n < 2:
            return {"D_meas": -mx, "D_se": None, "Y_meas": my, "Y_se": None}
        vx = max(a["sxx"] - n * mx * mx, 0.0) / (n - 1)
        vy = max(a["syy"] - n * my * my, 0.0) / (n - 1)
        return {"D_meas": -mx, "D_se": math.sqrt(vx / n), "Y_meas": my, "Y_se": math.sqrt(vy / n)}

    # --- frames ------------------------------------------------------------------------------------------------------
    def frame(self):
        c, a, b = self.c, self.acc, self.c["b"]
        t_c = self.t - self.t0
        started = t_c > 0
        cf = b["closed"]
        ok = cf["applies"] and cf["gh"] is not None
        meas = {"t_c": t_c if started else None, "n_hits": int(a["n"]) if started else None,
                "n_dark": int(a["dark"]) if started else None,
                "D_det": _nm(c["D_det"]), "Y_det": _nm(c["Y_det"]), "D_beam": _nm(b["D"]), "Y_beam": _nm(b["Y"]),
                "D_closed": _nm(cf["gh"]) if ok else None, "Y_closed": _nm(cf["if"]) if ok else None,
                "R_beam": b["R"], "R_plane": b["R_plane"]}
        if started:
            meas.update(self._means())
        else:
            meas.update({"D_meas": None, "D_se": None, "Y_meas": None, "Y_se": None})
        blobs = {"hist": np.stack([a["hx"], a["hy"]]).astype(np.float64)}
        if len(a["px"]):  # the latest clicks (x along D, y sideways; none before the first)
            blobs["hits"] = np.stack([a["px"], a["py"]], axis=1).astype(np.float64)
        return ({"seg": self.seg, "meas": meas, "counts": {"emit": int(a["emit"]), "arr": int(a["arr"]),
                                                          "n": int(a["n"]), "dark": int(a["dark"])}}, blobs)

    def header(self):
        return {
            "title": T("Optical bench: the shifts of a reflected beam"),
            "text": T("A He–Ne beam is focused through the curved face of a D-shaped glass block so that its waist lies "
                      "on the flat face, and is reflected there. The run computes the reflected beam component by "
                      "component (each plane wave with its own Fresnel coefficients): its centroid is shifted along "
                      "the surface (Goos–Hänchen) and, for circular or oblique linear light, sideways (Imbert–Fedorov). "
                      "The reflection point is imaged onto a detector that counts photons with their positions; their "
                      "mean position measures the shifts, with its error."),
            "modifications": [],
            "actions": self._actions(),
            "experiment": "beam_shifts",
            "measurables": BEAM_MEASURABLES,
            "approx": self._approximations(),
        }, {}

    def engine_modules(self):
        return ["core.optics.beam_reflection", "core.optics.interfaces", "core.optics.materials",
                "theories.approx.gaussian_beam", "theories.models.photodetector"]

    # --- live changes and actions -----------------------------------------------------------------------------------
    def _actions(self):
        return [{"name": "clear", "label": T("Reset the counters (new segment)"), "args": [],
                 "help": T("The same set-up; the statistics start anew")}]

    def live_values(self):
        from .schema import SCHEMA  # noqa: PLC0415 - the schema imports the engine, not this module
        return {k: self.params[k] for k in SCHEMA.live_ids()}

    def set_live(self, values):
        """A change of the set-up applies at once: everything is computed for the new set-up first (a refusal leaves
        the world as it was), then the counters start anew (a new segment)."""
        from .schema import SCHEMA  # noqa: PLC0415
        new, errors = SCHEMA.coerce_live(self.params, values)
        if errors:
            raise Refusal(join(errors))
        changed = [k for k in SCHEMA.live_ids() if not _same(new[k], self.params[k])]
        if not changed:
            return T("no changes")
        type(self).check_params(new)
        c = self._compute(new)
        by = SCHEMA.by_id
        desc = join([T("{label}: {old} → {new}", label=by[k].label, old=_val(by[k], self.params[k]),
                       new=_val(by[k], new[k])) for k in changed])
        self._apply(c, T("set-up changed: {changes}", changes=desc))
        return desc

    def action(self, name, args):
        if name == "clear":
            self._apply(self.c, T("new segment: the counters reset"))
            return T("new segment: the counters reset, the set-up as it was")
        raise ValueError(f"unknown action {name!r}")


def _val(p, v):
    """A parameter's value for a text: an option's label (a T) or the number itself (as ``viz._val``)."""
    if p.type == "select":
        return dict(p.options).get(v, v)
    return v
