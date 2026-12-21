# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""r03: higher-order interference in real slits — Sorkin's κ for matter waves, a bench for the systematic floor
(research; RB1 design ``lfphys/sources/explore_RB1_2026-12-14_design.md`` §3, R03; the owner accepted its defaults
§3.8 on 2026-12-15).

Three apertures in a plate of finite thickness and height (or a light sheet), the eight closures A, B, C, AB, BC, AC,
ABC and the closed plate each run by the exact two-dimensional time-dependent Schrödinger equation, every numerical
choice shared and all eight ended at one time (``lfphys.core.quantum.run_family``); Sorkin's ε and κ of the screen's
time-integrated flux (the near field, energy-integrated) and of the far field per energy (``line_spectrum``), the
connected ("looped") amplitudes and the closures' quality (``sorkin``). A linear wave equation with the Born rule gives
κ ≠ 0 only through closures that change what the other apertures pass: the world computes that floor, which a test of
the Born rule must beat, at scaled size (a ≈ λ); it computes no real species' κ. README.md of this folder has the
model in full; every result is a hypothesis until it is reproduced (AGENTS.md rule 11).

Two kinds of world (parameter ``mode``):

* ``run``: the eight closures in time on r12's bench (``r12_double_slit_2d``'s ``Simulation``: its packet, companion
  run, Bohm ensemble and checks for the closure ABC), the other seven and the companion family stepped beside it; the
  full player and Watch;
* ``family``: the eight closures and their companions run to one end when the world is built; an axis screen over
  the energy (the far field per energy; the screen's near field and the distance curve at every position): the
  Explore screens «Closing a slit», «Slit width», «Wall», «Window in a light sheet».
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.core import backend
from lfphys.core.quantum import schrodinger_nd as S
from lfphys.core.quantum.scene import EdgeLayers
from lfphys.i18n import T
from lfphys.theories.interpretations import bohm
from lfviz.errors import Refusal
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation
from r12_double_slit_2d import viz as V12

from .engine import apparatus as AP
from .engine import species as SP

LAM, E0_UNIT = V12.LAM, V12.E0_UNIT
TU = T("mλ²/ħ")                     # the computation's time unit (the scaled plate has no particle of its own)
R12_FIXED = {"particle": "electron", "lam_pm": 100.0, "mark": "none", "mark_deg": 0.0, "flux": 0.0, "grid": "fine"}
WAVE_EVERY = 40        # pairs of steps between the eight closures' images (r01: 40)
TRACK_EVERY = 6        # pairs of steps between points of the drawn Bohm trajectories
SCREEN_EVERY = 25      # pairs of steps between the screen's updates (ε so far) and the end rule's look at the norms
MAX_PX = 64            # an image of a closure: at most this many pixels along an axis
LOG_FLOOR = 6.0        # the looped waves' images: log10 of the amplitude over 6 decades below the triple wave's peak
RATE_CPU = 1.0e-7      # seconds per grid point per split step of one run, the line and the screen recorded (measured)
COST_LIMIT = 3 * 3600.0  # seconds of one processor a world may take (an atlas point is minutes)
# a family's length against the geometry's estimate of the flight (Geometry.t_end_estimate): its largest ratio over the
# 52 built points of 2026-12-20 is 4.27 (a = 2 λ at Bach et al.'s ratios, ringing in the slits' channels; the masks 3.8,
# the 3.2 λ walls 3.2, the plugs 1.2), times 1.1 (review R-W3, W3-13: 1.6 was low by up to 2.7 times)
LENGTH_FACTOR = 4.7
GRIDS = [("8", T("λ/8")), ("10", T("λ/10")), ("12", T("λ/12")), ("16", T("λ/16"))]
H_OF = {"8": 1 / 8, "10": 1 / 10, "12": 1 / 12, "16": 1 / 16}
WALL_OPTS = [("reflecting", T("reflecting: a barrier V₀ (optical barriers, gates of a 2-D electron gas)")),
             ("black", T("black: absorbing, W (a Kirchhoff screen: neutrons on boron, atoms that stick)")),
             ("sheet", T("a light sheet: a Gaussian barrier V₀ exp(−2z²/w²) (ultracold atoms)"))]
CLOSURE_OPTS = [("plug", T("a plug of the wall's own material")),
                ("other", T("a plug of the other material (absorbing in a reflecting wall, reflecting in a black "
                            "one)")),
                ("plugvw", T("a plug of its own V and W")),
                ("front", T("a mask before the plate")), ("back", T("a mask behind the plate"))]
MODES = [("run", T("the eight closures in time: the waves, the screen, the Bohm trajectories of ABC")),
         ("family", T("the eight closures run to one end: κ near and far against the energy"))]
SHOW = [("eight", T("the eight closures side by side")),
        ("looped", T("the looped waves: what a closure changes in the neighbours"))]
EXPERIMENT, PLATE, WALL, CLOSE, SCREEN, PACKET = T("Experiment"), T("Plate"), T("Wall"), T("Closing a slit"), \
    T("Screen"), T("Packet")
COMPUTATION, COMPARISON = V12.COMPUTATION, V12.COMPARISON

# the far field's thresholds (θ = 0, |θ| ≤ 30°) per screen, and for «Closing a slit» per closure (its masks ring between
# mask and plate, and the time step's error grows with the ringing), in this one place: ten times the resolution
# measured at the points that bound each screen — its points of the largest far-field κ and of the longest ringing, in
# «Closing a slit» every closure on every wall (review R-W3, W3-6: one point per screen did not bound it) — by
# lfphys/sources/explore_RB1_2026-12-14/r03_w_floor2.py and .txt: 10 × (4/3 × the change when the time step is halved +
# the change when the window's faces move by λ/8 + the change on the next finer grid (where κ is large; else S1's) +
# the change with a 6 λ taper of the line (at least S1's line term) + S1's run length, x layers and start), at least
# S1's, rounded up to two digits; at θ = 0 the larger of κ_far(0)'s and ε(0)'s groups' (they hold the same terms; the
# connected amplitudes, shown above it too, each clear ten times their own measured change there by 2.3 times or more);
# the largest over the screen's (the closure's) points
RES_FAR_SCREEN = {"closing": {"plug": (1.7e-5, 5.7e-5), "other": (5.7e-5, 8.4e-5), "front": (5.9e-3, 5.6e-3),
                              "back": (9.6e-3, 2.5e-2)},
                  "width": (2.5e-4, 2.9e-4), "wall": (2.1e-5, 1.1e-4), "window": (2.3e-4, 3.7e-4)}


SCHEMA = Schema([
    Param("mode", T("Experiment"), "select", "run", group=EXPERIMENT, options=MODES,
          help=T("the eight closures in time with the waves and the screen, or a family of the eight run to one end "
                 "and shown against the energy (the Explore screens)")),
    Param("show", T("What the run shows"), "select", "eight", group=EXPERIMENT, options=SHOW,
          show_if={"mode": ["run"]}),
    Param("a", T("Width of slits A and C a, λ"), "float", 1.0, unit=LAM, group=PLATE, min=0.25, max=4.0),
    Param("aB", T("Width of the middle aperture B, λ (0: as a)"), "float", 0.0, unit=LAM, group=PLATE, min=0.0,
          max=4.0),
    Param("d", T("Distance between neighbouring apertures d, λ"), "float", 4.4, unit=LAM, group=PLATE, min=1.0,
          max=20.0),
    Param("w", T("Wall thickness w (a light sheet: its 1/e² radius), λ"), "float", 1.6, unit=LAM, group=PLATE, min=0.2,
          max=6.0),
    Param("edge", T("Width of the edges (10–90 %), λ"), "float", 0.5, unit=LAM, group=PLATE, min=0.1, max=1.0,
          help=T("the wall's potential rises over this length (an error-function step); not less than about three grid "
                 "steps")),
    Param("wall", T("The wall"), "select", "reflecting", group=WALL, options=WALL_OPTS),
    Param("V0", T("Wall height V₀, in E₀"), "float", 2.5, unit=E0_UNIT, group=WALL, min=0.5, max=25.0,
          show_if={"wall": ["reflecting", "sheet"]},
          help=T("the particle's potential energy in the wall, in units of its kinetic energy E₀")),
    Param("Ww", T("Absorption of a black wall W, in E₀"), "float", 2.0, unit=E0_UNIT, group=WALL, min=0.5, max=10.0,
          show_if={"wall": ["black"]}),
    Param("closure", T("How a slit is closed"), "select", "plug", group=CLOSE, options=CLOSURE_OPTS),
    Param("plug_V", T("The plug's V, in E₀"), "float", 0.0, unit=E0_UNIT, group=CLOSE, min=0.0, max=25.0,
          show_if={"closure": ["plugvw"]}),
    Param("plug_W", T("The plug's W, in E₀"), "float", 2.0, unit=E0_UNIT, group=CLOSE, min=0.0, max=10.0,
          show_if={"closure": ["plugvw"]}),
    Param("mask_gap", T("Gap between a mask and the plate, λ"), "float", 1.0, unit=LAM, group=CLOSE, min=0.25, max=5.0,
          show_if={"closure": ["front", "back"]}),
    Param("mask_t", T("Mask thickness, λ"), "float", 1.0, unit=LAM, group=CLOSE, min=0.25, max=3.0,
          show_if={"closure": ["front", "back"]}),
    Param("mask_over", T("Overlap of a mask beyond the slit on each side, λ"), "float", 0.5, unit=LAM, group=CLOSE,
          min=0.0, max=2.0, show_if={"closure": ["front", "back"]}),
    Param("window", T("B is a window in the wall (lowered, not cut)"), "bool", False, group=CLOSE,
          help=T("open, the middle aperture is the wall lowered to V_B over its width (a tunnelling window; V_B = 0 is "
                 "the hole); closed, the wall itself")),
    Param("window_V", T("Height of the window V_B, in E₀"), "float", 1.0, unit=E0_UNIT, group=CLOSE, min=0.0, max=10.0,
          show_if={"window": [True]}),
    Param("L", T("Distance to the screen L, λ"), "float", 8.0, unit=LAM, group=SCREEN, min=3.0, max=40.0),
    Param("x_free", T("Half-width of the screen and of the far-field line, λ"), "float", 18.0, unit=LAM, group=SCREEN,
          min=5.0, max=40.0, help=T("the window's free half-width; absorbing layers of 6 λ beyond it")),
    Param("sigma_x", T("Packet: width along x σx, λ"), "float", 5.0, unit=LAM, group=PACKET, min=1.0, max=20.0),
    Param("sigma_z", T("Packet: length along z σz, λ"), "float", 2.0, unit=LAM, group=PACKET, min=0.5, max=6.0,
          help=T("the momentum spread Δk/k = 1/(4π σz/λ): a short packet carries a wide band of energies")),
    Param("grid", T("Grid"), "select", "8", group=COMPUTATION, options=GRIDS),
    Param("res_far0", T("The far field's threshold at θ = 0"), "float", AP.RES_FAR0, group=COMPUTATION, min=1e-8,
          max=1.0, log=True, hidden=True,
          help=T("κ_far(0) below this is shown as not resolved: ten times the far field's resolution at θ = 0 (the "
                 "time step, the window's faces, the line's truncation, the grid), measured per screen")),
    Param("res_far", T("The far field's threshold over |θ| ≤ 30°"), "float", AP.RES_FAR, group=COMPUTATION, min=1e-8,
          max=1.0, log=True, hidden=True,
          help=T("the largest |κ_far| over |θ| ≤ 30° below this is shown as not resolved: ten times the far field's "
                 "resolution there, measured per screen")),
    Param("companion", T("Companion runs (the error of κ)"), "bool", True, group=COMPUTATION,
          help=T("the eight closures again on a grid 1.2 times coarser with twice the time step: the difference of κ "
                 "estimates its numerical error from above")),
    Param("n_bohm", T("Number of Bohm particles in the ensemble"), "int", 300, group=V12.BOHM_TRAJECTORIES, min=100,
          max=4000, show_if={"mode": ["run"]}),
    Param("n_tracks", T("Trajectories to draw"), "int", 40, group=V12.BOHM_TRAJECTORIES, min=10, max=200,
          show_if={"mode": ["run"]}),
    Param("sigma_y", T("Packet: width along y σy, λ"), "float", 3.0, unit=LAM, group=PACKET, min=0.5, max=40.0,
          show_if={"mode": ["run"]}, help=T("nothing changes along the slits: the wave is the exact product "
                                            "ψ(x, z, t)·η(y, t) with a free Gaussian η")),
], presets={
    "eight": {"label": T("Eight runs for one number: Bach et al.'s ratios at a = λ, slits closed by plugs of the wall"),
              "params": {}},
    "looped": {"label": T("Where κ comes from: the looped waves of plugs of the wall's material"),
               "params": {"show": "looped"}},
    # the masks' and the black wall's worlds carry their screens' thresholds (review R-W3, W3-9)
    "looped_mask": {"label": T("Where κ comes from: the looped waves of masks 1 λ before the plate"),
                    "params": {"show": "looped", "closure": "front", "companion": False,
                               "res_far0": RES_FAR_SCREEN["closing"]["front"][0],
                               "res_far": RES_FAR_SCREEN["closing"]["front"][1]}},
    "black": {"label": T("A black wall, slits closed by plugs of the wall's material"),
              "params": {"wall": "black", "res_far0": RES_FAR_SCREEN["closing"]["plug"][0],
                         "res_far": RES_FAR_SCREEN["closing"]["plug"][1]}},
    "closing": {"label": T("Closing a slit: a family of the eight closures (reflecting wall 2.5 E₀, plugs)"),
                "params": {"mode": "family"}},
    "width": {"label": T("Slit width: a family at Bach et al.'s ratios with a short packet"),
              "params": {"mode": "family", "sigma_z": 0.6, "a": 1.0, "d": 4.4, "w": 1.6, "sigma_x": 5.28,
                         "L": 8.8, "x_free": 13.4}},
    "wall": {"label": T("Wall: a family of the eight closures (plugs)"), "params": {"mode": "family"}},
    "window": {"label": T("Window in a light sheet: slits A and C, B a lowered window"),
               "params": {"mode": "family", "wall": "sheet", "V0": 6.0, "a": 1.0, "aB": 1.0, "d": 2.0, "w": 0.5,
                          "edge": 0.4, "L": 6.0, "sigma_x": 3.0, "sigma_z": 2.0, "x_free": 11.0, "grid": "10",
                          "window": True, "window_V": 1.0}},
})

TITLE = T("Higher-order interference in real slits: Sorkin's κ for matter waves — a bench for the systematic floor")
QUESTION = T("How large is the κ that a real plate's boundary conditions give matter waves under the Born rule — the "
             "floor a Sorkin test must beat — and how do the way a slit is closed, the wall, a/λ and the distance move "
             "it?")
APPROX = [
    T("two dimensions: the slits are infinitely long along y (the wave on the plane (x, z) is the exact reduction of "
      "that 3-D set-up)"),
    T("one particle, no interaction (for a condensate the scattering length tuned to zero; an interacting condensate "
      "has a third-order term of its own)"),
    T("a static wall without recoil, phonons or surface decoherence; a black wall re-emits nothing; no incoherent "
      "background is modelled (one that depends on the states of at most two apertures cancels in ε, one set by all "
      "three would not)"),
    T("the size: real plates have a/λ = 10³–10⁵; this world computes a/λ = 0.5–2 at E₀ (a/λ_E = 0.42–2.3 over the "
      "energies) with the species' ratios d/a, w/a (no real-species κ is computed)"),
    T("edges of a set width (an error-function step); they shift the slit channels' cut-off energies"),
    T("finite walls: the hard-wall limit is not computed here (the grid's resolution rule caps V₀; an offline record "
      "at λ/16 is in the README)"),
    T("a finite packet: the far field per energy is the stationary response; the screen's flux is integrated over the "
      "packet's band of energies"),
    T("the detectors are absorbing layers and a flux plane; the far field is the exact continuation of a line's "
      "stationary spectrum: a far-field value is shown only where it is at least ten times its measured resolution "
      "(at θ = 0 κ_far, ε with its groups and the connected amplitudes; the largest |κ_far| over |θ| ≤ 30°): for S1 at "
      "E₀dt = 0.1 1.3×10⁻⁵ and 5.7×10⁻⁵, the time step's error the largest part; each screen its own, measured at its "
      "points of the largest κ and the longest ringing"),
    T("non-relativistic (the Schrödinger equation)"),
]


def _plate(p, apertures=AP.APERTURES) -> AP.Plate:
    return AP.Plate(a=float(p.get("a", 1.0)), d=float(p.get("d", 4.4)), w=float(p.get("w", 1.6)),
                    edge=float(p.get("edge", 0.5)), wall=p.get("wall", "reflecting"), V0=float(p.get("V0", 2.5)),
                    Ww=float(p.get("Ww", 2.0)), aB=float(p.get("aB", 0.0)) or None, closure=p.get("closure", "plug"),
                    plug_V=float(p.get("plug_V", 0.0)), plug_W=float(p.get("plug_W", 2.0)),
                    mask_gap=float(p.get("mask_gap", 1.0)), mask_t=float(p.get("mask_t", 1.0)),
                    mask_over=float(p.get("mask_over", 0.5)),
                    window_V=float(p.get("window_V", 1.0)) if p.get("window", False) else None, apertures=apertures)


def _geometry(p, plate=None) -> AP.Geometry:
    plate = plate or _plate(p)
    return AP.Geometry(plate, L=float(p.get("L", 8.0)), sx=float(p.get("sigma_x", 5.0)),
                       sz=float(p.get("sigma_z", 2.0)), x_free=float(p.get("x_free", 18.0)),
                       h=H_OF[str(p.get("grid", "8"))])


def _check_resolution(plate, geo):
    res = AP.resolution(plate, geo, geo.h)
    if res["ratio"] >= 1.0:
        raise Refusal(T("the grid λ/{n:.3g} does not resolve the wave next to a wall of {v:.3g} E₀: its largest "
                        "wavenumber "
                        "there ({k:.3g}/λ) passes 2/3 of the grid's band ({b:.3g}/λ; the engine's rule)", n=1 / geo.h,
                        v=max(plate.wall_values()[0], (plate.plug_values() or (0.0, 0.0))[0]), k=res["K_loc"],
                        b=res["band"]),
                      T("choose a finer grid, or a wall of at most {m:.3g} E₀ on this one", m=res["V_cap"]))
    return res


def _cost(geo, companion: bool) -> float:
    """Seconds of one processor for the family: the runs' grid points × steps to an upper estimate of the end."""
    g = geo.grid()
    steps = LENGTH_FACTOR * geo.t_end_estimate() / (AP.DT_E0 / AP.E0)
    cost = 8 * g.size * steps * RATE_CPU
    if companion:
        cost *= 1.0 + (geo.h / geo.companion_step()) ** 2 / 2.0
    return cost


def _r(x, digits: int = 7):
    """A number for a frame's JSON to ``digits`` significant digits (None and non-finite → None)."""
    if x is None:
        return None
    x = float(x)
    if not math.isfinite(x):
        return None
    return 0.0 if x == 0.0 else float(f"{x:.{digits}g}")


def _check(emit, t, cid, label, value, ref, unit="", tol=None, note="", ok=None, info=False, group=None):
    rel = None
    if ref is not None and value is not None and ref != 0:
        rel = (float(value) - float(ref)) / abs(float(ref))
    d = {"type": "check", "t": t, "id": cid, "label": label, "value": None if value is None else float(value),
         "ref": None if ref is None else float(ref), "unit": unit, "rel": rel, "tol": tol,
         "group": group if group is not None else COMPARISON, "note": note}
    if ok is not None:
        d["ok"] = bool(ok)
    if info:
        d["info"] = True
    emit(d)


# ======================================================================================================================
# the dispatch
# ======================================================================================================================
class Simulation(BaseSimulation):
    """``mode`` chooses the world (RULES §10 «A different simulation per set-up»): ``RunSimulation`` or
    ``FamilySimulation``, built here (they are not subclasses of this class)."""

    def __new__(cls, params=None, seed=1, emit=None):
        if cls is Simulation and params is not None:
            target = FamilySimulation if params.get("mode", "run") == "family" else RunSimulation
            return target(params, seed, emit)
        return super().__new__(cls)

    def __init__(self, params, seed, emit):  # never reached for a world (``__new__`` returns another class)
        super().__init__(params, seed, emit)

    @classmethod
    def check_params(cls, params):
        plate = _plate(params)
        geo = _geometry(params, plate)
        _check_resolution(plate, geo)
        est = _cost(geo, bool(params.get("companion", True)))
        if est > COST_LIMIT:
            raise Refusal(T("the family is too heavy: ~{m:.0f} min of one processor (the limit is {lim:.0f} min)",
                            m=est / 60, lim=COST_LIMIT / 60),
                          T("choose a coarser grid, a narrower window or a shorter screen distance"))

    @classmethod
    def estimate_bytes(cls, params):
        geo = _geometry(params)
        n = geo.grid().size
        # sixteen runs (the eight closures and their companions), each ~200 bytes a grid point (the operator's
        # factors, the wave and its checkpoint, the records; measured ~130 for a run without the stationary image)
        return int(n * 16 * 200 + 3e8)


# ======================================================================================================================
# the analysis as messages and checks (both kinds of world)
# ======================================================================================================================
def far0_values(res: dict, res_far: float, res_far0: float) -> dict:
    """The far field at θ = 0 per axis energy as the frames and the message show it: every quantity whose far-field
    amplitude or term is below the point's threshold is None (not a value: review R-W3, W3-1). κ_far(0) and ε(0)'s
    four groups (÷ |A_ABC|², A_ABC at the triple pattern's central maximum: θ = 0 at every built point) need
    |·| ≥ ``res_far0``; the connected amplitudes |c_T| / |A_ABC| (the bars) and the quality ratios built on them (the
    leak |c₀|/|c_j|, the scattering |c_jk|/|c_j|, |c_ABC|/|c_j|, |c_B|/|c_A|) need their numerator's |c_T| / |A_ABC| ≥
    ``res_far0`` (r03_w_floor2.txt: at its 22 points every amplitude so shown is at least 2.3 times ten times its own
    measured change); the looped pairs' share of ε(0) needs both its terms; the largest |κ_far| over |θ| ≤ 30° needs ≥
    ``res_far``. Arrays over the axis energies."""
    far = res["far"]
    j0 = far["j0"]
    A0 = far["A0"]
    con = {T_: np.abs(far["connected"][T_][:, j0]) / A0 for T_ in AP.CLOSURES}
    ok = {T_: v >= res_far0 for T_, v in con.items()}
    grp = {k: v[:, j0] / A0 ** 2 for k, v in far["decomposition"]["groups"].items()}
    eps0 = far["epsilon"][:, j0] / A0 ** 2
    q = far["quality"]

    def keep(v, good):
        return np.where(good, v, np.nan)
    out = {"kf0": keep(res["kf0"], np.abs(res["kf0"]) >= res_far0),
           "kf_max": keep(res["kf_max"], res["kf_max"] >= res_far),
           "eps0": keep(eps0, np.abs(eps0) >= res_far0),
           "groups": {k: keep(v, np.abs(v) >= res_far0) for k, v in grp.items()},
           "connected": {T_: keep(v, ok[T_]) for T_, v in con.items()},
           "leak": {s: keep(q["leak"][s][:, j0], ok["0"]) for s in "ABC"},
           "scattering": {pr: {s: keep(q["scattering"][pr][s][:, j0], ok[pr]) for s in pr}
                          for pr in ("AB", "AC", "BC")},
           "triple": {s: keep(q["triple"][s][:, j0], ok["ABC"]) for s in "ABC"},
           "c_b": keep(con["B"] / np.maximum(con["A"], 1e-300), ok["B"])}
    lp = grp["looped_pairs"]
    out["pairs"] = keep(lp / np.where(eps0 != 0, eps0, 1.0), (np.abs(eps0) >= res_far0) & (np.abs(lp) >= res_far0))
    fi = res.get("far_int")
    if fi is not None:
        k0 = float(fi["kappa"][fi["centre"]])  # θ = 0
        out["kint0"] = k0 if abs(k0) >= res_far0 else float("nan")
    return out


def point_message(res: dict, geo: AP.Geometry, kind: str, res_far: float = AP.RES_FAR,
                  res_far0: float = AP.RES_FAR0) -> tuple[dict, dict]:
    """The analysis of a family (``apparatus.analyse``) as one message: the screen's κ(x), the far field's κ(θ) per
    energy, the connected amplitudes and the closures' quality at θ = 0, the distance curve, the images. Every scalar
    the view prints from the far field is None below the point's thresholds (``far0_values``); the curves it plots
    (κ_far(θ), κ_far(0, E), the distance curve) are the run's arrays, drawn over the thresholds' shaded bands."""
    near, far = res["near"], res["far"]
    E = far["E"]
    A0 = far["A0"]
    f0 = far0_values(res, res_far, res_far0)
    pk = near["P"]["ABC"]
    core = np.abs(near["x"]) <= geo.d + geo.a + 1e-9
    i_n = int(np.argmin(np.abs(near["x"] - near["x_norm"])))
    in30 = np.abs(far["theta"]) <= AP.THETA_MAX + 1e-9
    PF = np.abs(far["A"]["ABC"]) ** 2
    meta = {"type": "r03_point", "t": 0.0, "kind": kind, "nE": int(E.size), "E": [float(e) for e in E],
            "theta": [float(far["theta"][0]), float(far["theta"][1] - far["theta"][0]), int(far["theta"].size)],
            "x": [float(near["x"][0]), float(near["x"][1] - near["x"][0]), int(near["x"].size)],
            "kn0": _r(res["kn0"]), "kn_max": _r(res["kn_max"]), "res_far": float(res_far),
            "res_far0": float(res_far0),
            # Sawant et al.'s normaliser, the triple pattern's central maximum: where it is on the screen, its share of
            # the pattern's largest value over |x| ≤ d + a; in the far field per energy its angle and share over
            # |θ| ≤ 30° (review R-W3, W3-2)
            "norm": {"x": _r(near["x_norm"], 6), "share": _r(pk[i_n] / np.max(pk[core]), 4),
                     "theta": [_r(far["theta"][i], 6) for i in far["norm_index"]],
                     "far_share": [_r(PF[k, far["norm_index"][k]] / np.max(PF[k, in30]), 4) for k in range(E.size)]},
            "kf0": [_r(v) for v in f0["kf0"]], "kf_max": [_r(v) for v in f0["kf_max"]],
            "connected": {T_: [_r(v, 5) for v in f0["connected"][T_]] for T_ in AP.CLOSURES},
            "quality": {"leak": {s: [_r(v, 5) for v in f0["leak"][s]] for s in "ABC"},
                        "scattering": {pr: {s: [_r(v, 5) for v in f0["scattering"][pr][s]] for s in pr}
                                       for pr in ("AB", "AC", "BC")},
                        "triple": {s: [_r(v, 5) for v in f0["triple"][s]] for s in "ABC"}},
            "groups": {k: [_r(v, 5) for v in f0["groups"][k]] for k in f0["groups"]},
            "eps0": [_r(v, 6) for v in f0["eps0"]],
            "a": geo.a, "d": geo.d}
    blobs = {"P_ABC": near["P"]["ABC"].astype(np.float32), "eps": near["epsilon"].astype(np.float32),
             "kn": near["kappa"].astype(np.float32),
             "kf": far["kappa"].astype(np.float32).ravel(),
             "PfABC": (PF / (A0[:, None] ** 2)).astype(np.float32).ravel()}
    cv = res.get("curve")
    if cv is not None:
        meta["curve"] = {"E": [float(e) for e in cv["E"]], "k0": [_r(v) for v in cv["k0"]],
                         "kmax": [_r(v) for v in cv["kmax"]]}
        if "err_curve" in res:
            meta["curve"]["err"] = [_r(v, 3) for v in res["err_curve"]]
    if "comp" in res:
        meta.update({"err_near0": _r(res["err_near0"], 3), "err_near_max": _r(res["err_near_max"], 3),
                     "err_far": [_r(v, 3) for v in res["err_far"]], "comp_kn0": _r(res["comp"]["kn0"])})
        blobs["kn_err"] = res["err_near"].astype(np.float32)
        blobs["kf_err"] = np.abs(far["kappa"] - res["comp"]["kappa_far"]).astype(np.float32).ravel()
    fi = res.get("far_int")
    if fi is not None:
        blobs["kint"] = fi["kappa"].astype(np.float32)
        meta["kint0"] = _r(f0["kint0"])
    dist = res.get("dist") or {}
    if "L" in dist:
        meta["dist"] = {"L": [float(v) for v in dist["L"]], "k0": [_r(v) for v in dist["k0"]],
                        "kmax": [_r(v) for v in dist["kmax"]], "zL": geo.L, "z_line": geo.z_line}
    img = res.get("images")
    if img is not None:
        meta["images"] = {k: img[k] for k in ("shape", "ds", "x", "z", "E")}
        for k in ("ABC", "AB", "AC", "ABC_c"):
            v = np.clip((img[k] + LOG_FLOOR) / LOG_FLOOR, 0.0, 1.0)
            blobs["img_" + k] = np.round(v * 255).astype(np.uint8).ravel()
    if "end" in res:
        ck = res["end"]["check"]
        meta["leftover"] = {"max": _r(max(c["leftover"] for c in ck), 3), "limit": _r(res["end"]["limit"], 3),
                            "ok": all(c["ok"] for c in ck), "t_end": _r(res["end"]["t_end"], 6),
                            "runs": len(ck)}
    if res.get("parseval"):
        meta["parseval"] = {k: _r(v, 3) for k, v in res["parseval"].items()}
    th = SP.thin_slit
    meta["thin"] = [_r(th(geo.a * math.sqrt(e), geo.d * math.sqrt(e)), 4) for e in E]
    return meta, blobs


def family_checks(emit, t, res: dict, geo: AP.Geometry, plate: AP.Plate, n_runs: int, res_far: float = AP.RES_FAR,
                  res_far0: float = AP.RES_FAR0):
    """The checks of a family's analysis (both kinds of world)."""
    nd = res["norm_dev"]
    _check(emit, t, "r03_norm", T("Norm + absorbed = 1, the worst run of the family"), nd, 0.0, "", 1e-9,
           T("the splitting steps are unitary; the absorption is counted at every point; {n:d} runs", n=n_runs),
           ok=nd < 1e-9, group=COMPUTATION)
    if "end" in res:
        ck = res["end"]["check"]
        lo = max(c["leftover"] for c in ck)
        bad = [c["name"] for c in ck if not c["ok"]]
        _check(emit, t, "r03_leftover", T("One common end: the probability left in the window against κ²"), lo, None,
               "", res["end"]["limit"],
               T("every run ends at {te:.4g} mλ²/ħ, {f} × the slowest one's time to {tol:.0e} left in the window "
                 "(core.quantum.run_family); what is left must be below {s:.0e} κ² = {lim:.1e} (κ the largest |κ| near "
                 "or far): its amplitude a tenth of κ{bad}", te=res["end"]["t_end"], f=AP.END_FACTOR, tol=AP.END_TOL,
                 s=AP.LEFTOVER_SHARE, lim=res["end"]["limit"],
                 bad=T("; not met: {w}", w=", ".join(bad)) if bad else ""), ok=not bad, group=COMPUTATION)
    sym = res["symmetry"]
    _check(emit, t, "r03_symmetry", T("Mirror symmetry of the closures: P_A(x) = P_C(−x), P_AB(x) = P_BC(−x), ABC, B, "
                                      "AC and 0 symmetric"), sym, 0.0, "", 1e-10,
           T("the grid is symmetric in x (x = 0 a sample) and the plate's closures mirror each other; the largest "
             "deviation as a fraction of the triple pattern's peak, near and far; tolerance: round-off"),
           ok=sym < 1e-10, group=COMPUTATION)
    dd = res["decomp_dev"]
    _check(emit, t, "r03_decomposition", T("The connected amplitudes' 14 terms sum to ε (far field)"), dd, 0.0, "",
           1e-12, T("ε = Σ over T ∪ U = ABC of c_T* c_U (core.quantum.sorkin): an identity; the largest difference "
                    "as a "
                    "fraction of the triple pattern's peak; tolerance: round-off"), ok=dd < 1e-12, group=COMPUTATION)
    if "comp" in res:
        e0, em = res["err_near0"], res["err_near_max"]
        lim = 0.05 * max(res["kn_max"], 1e-300)
        _check(emit, t, "r03_numerics_near", T("Grid and time step: the error of κ on the screen (the companion runs)"),
               em, None, "", lim,
               T("the eight closures again on the grid λ/{nc:.3g} with 2 dt; the largest difference of κ(x) over |x| ≤ "
                 "d + a estimates its error from above ({e0:.1e} at x = 0); the target is below 5 % of the largest "
                 "|κ| there", nc=1 / geo.companion_step(), e0=e0), ok=em < lim, group=COMPUTATION)
        ef = float(np.max(res["err_far"]))
        _check(emit, t, "r03_numerics_far", T("Grid and time step: the error of κ in the far field (the companion "
                                              "runs)"),
               ef, None, "", None,
               T("the largest difference of κ(θ) over |θ| ≤ 30° and the energies shown, between the run and the "
                 "companion (λ/{nc:.3g}, 2 dt): an upper estimate; far-field values below {r0:.1e} at θ = 0 and "
                 "{r:.1e} over |θ| ≤ 30° are not resolved and are shown as such (ten times this screen's measured "
                 "resolution: the time step, the window's faces, the line's truncation, the grid)",
                 nc=1 / geo.companion_step(), r0=res_far0, r=res_far), info=True, group=COMPUTATION)
    if res.get("parseval"):
        pv = res["parseval"]
        _check(emit, t, "r03_parseval", T("The screen by a second route: the line's spectrum propagated to z = L"),
               pv["k_dev"], None, "", None,
               T("κ(x) of the time-integrated flux through the screen against κ of Σ_E w_E j_E(x, L) / 2πħ, the line's "
                 "stationary fluxes propagated exactly to the screen (Parseval): the largest difference over |x| ≤ d + "
                 "a; the triple pattern differs by {p:.1e} of its peak (the zero padding of the angular spectrum folds "
                 "back near-grazing waves, and the line spans the free width only)", p=pv["P_dev"]),
               info=True, group=COMPUTATION)
    rs = AP.resolution(plate, geo, geo.h)
    _check(emit, t, "r03_resolution", T("The grid resolves the wave next to the wall"), rs["ratio"], None, "", 1.0,
           T("the largest wavenumber K = k₀ + 6σ_k raised by the wall's potential energy, √(K² + 2mV), against 2/3 of "
             "the grid's band π/h (the engine's rule): {k:.3g} of {b:.3g} per λ; a wall up to {m:.3g} E₀ passes on "
             "this "
             "grid", k=rs["K_loc"], b=rs["band"], m=rs["V_cap"]), ok=rs["ratio"] < 1.0, group=COMPUTATION)


def static_checks(emit, t, geo: AP.Geometry, plate: AP.Plate, g: S.Grid, psi0, H=None):
    """Checks of the set-up: the packet clear of the plate (in every one of the eight configurations: a front mask
    stands only in the closed ones) at t = 0, the faces' reflection, the line in free space."""
    on = np.zeros(g.shape, dtype=bool)
    for c in AP.CLOSURES:
        V, Wp = plate.potentials(g, c)
        on |= (np.abs(V) + np.abs(Wp)) > 1e-6 * AP.E0
    a = np.abs(np.asarray(psi0))
    amp = float(np.max(a[on]) / np.max(a)) if np.any(on) else 0.0
    _check(emit, t, "r03_start", T("The packet starts clear of the plate"), amp, None, "", 1e-5,
           T("its largest amplitude where the plate's potential exceeds 10⁻⁶ E₀ in any of the eight closures, relative "
             "to its peak, at t = 0: it is taken back {b:.3g} λ from its waist by its exact free evolution (its waist "
             "where D-R03 put it, z = {zw:.3g} λ)", b=geo.back, zw=geo.z_waist), ok=amp < 1e-5, group=COMPUTATION)
    lay = EdgeLayers(width=geo.faces_layer[0], strength=geo.faces_layer[1] * AP.E0, power=int(geo.faces_layer[2]))
    R, _ = lay.reflection(AP.K0 * np.array([0.85, 1.0, 1.15]), 1.0)
    r = float(np.sqrt(np.max(R)))
    _check(emit, t, "r03_faces", T("The window's faces: the amplitude they reflect"), r, None, "", None,
           T("the layers normal to the beam, {W:.3g} E₀ (s/{w:.3g} λ)^{p:d}, by transfer matrices at 0.85–1.15 k₀ "
             "(normal incidence): the largest reflected amplitude (RB1 F3: the prototype's quadratic faces reflected "
             "1.8×10⁻⁴ at k₀ and set the far field's floor)", W=geo.faces_layer[1], w=geo.faces_layer[0],
             p=int(geo.faces_layer[2])), info=True, group=COMPUTATION)
    ce = AP.curve_energies(geo.sz, geo.energies())
    _check(emit, t, "r03_line", T("The far-field line lies in free space"), None, None, "", None,
           T("the line z = {z:.3g} λ (behind the plate's exit face or a back mask) passed core.quantum.line_spectrum's "
             "check for every run: no potential on it or beyond it across the whole width up to the window's absorbing "
             "face, and both faces reflect below {r:.0e} (amplitude) over {lo:.3g}–{hi:.3g} E₀; otherwise the point "
             "is refused", z=geo.z_line, r=AP.MAX_REFLECTION, lo=float(ce[0]), hi=float(ce[-1])),
           ok=True, group=COMPUTATION)


# ======================================================================================================================
# mode "run": the eight closures in time on r12's bench
# ======================================================================================================================
class RunSimulation(V12.Simulation):
    """r12's experiment for the closure ABC (its packet, companion, Bohm ensemble, checks) with the other seven
    closures and the companion family stepped beside it, every run ended at one time (C4)."""
    SCHEMA = SCHEMA
    label_slits = True
    BACK_LABEL = V12.Simulation.BACK_LABEL

    @property
    def FIXED_LIVE(self):  # noqa: N802 - r12's hook: its set-up values, fixed in this world (no live parameter)
        p = self.params
        return {"a": float(p.get("a", 1.0)), "d": float(p.get("d", 4.4)), "w": float(p.get("w", 1.6)),
                "V0": float(p.get("V0", 2.5)), "slit_a": True, "slit_b": True, "mark_deg": 0.0, "flux": 0.0}

    def __init__(self, params, seed, emit):
        p = {**SCHEMA.defaults(), **R12_FIXED, **dict(params)}
        self.plate = _plate(p)
        self.geo_r03 = _geometry(p, self.plate)
        _check_resolution(self.plate, self.geo_r03)
        super().__init__(p, seed, emit)
        self.params = {k: v for k, v in self.params.items() if k in SCHEMA.by_id}
        geo = self.geo
        # the clock in the computation's unit mλ²/ħ (a scaled plate has no particle): r12's world seconds = units
        self.tunit = 1.0
        # the upper estimate of the flight in 20 played seconds: the common end comes at ~1.3 of it (S1: 14.3 of 10.9)
        self.default_speed = self.t_end_est / 20.0
        self.speed_range = (self.default_speed / 100, self.default_speed * 20)
        self.hit_t = np.full(len(self.fate), np.nan)
        # the family: the main run (r12's operator, closure ABC) and the seven others on its grid; the companion family
        # on r12's companion grid (2 dt), its ABC r12's companion operator
        self.axis_E = AP.axis_energies(geo.sz)
        energies = geo.energies()
        self.bench = AP.Bench(geo, geo.h, self.dt, energies, None, grid=self.g, W_window=self.W)
        self.M = {"ABC": self.bench.member("ABC", psi0=geo.packet(self.g), op=self.prop)}
        for c in AP.CLOSURES:
            if c != "ABC":
                self.M[c] = self.bench.member(c)
        self.psi = self.M["ABC"].psi
        # r12's companion always runs (its checks of the triple pattern need it); with ``companion`` the whole companion
        # family runs with it (the error of κ)
        self.companion = bool(self.params.get("companion", True))
        self.bench_c = AP.Bench(geo, float(self.g_c.d[0]), 2 * self.dt, energies, None, grid=self.g_c,
                                W_window=self.W_c)
        self.MC = {"ABC": self.bench_c.member("ABC", psi0=geo.packet(self.g_c), op=self.comp)}
        if self.companion:
            for c in AP.CLOSURES:
                if c != "ABC":
                    self.MC[c] = self.bench_c.member(c)
        self.psi_c = self.MC["ABC"].psi
        self.t_tol: dict[str, float] = {}
        self.t_done = None
        self.r03 = None
        # the images' crop: the free width, from 3 σz before the packet's start to just behind the screen
        x, z = self.g.axes
        ix = np.flatnonzero(np.abs(x) <= geo.x_free + 1e-9)
        iz = np.flatnonzero((z >= geo.z_src - 3.0 * geo.sigma_t(geo.tau_back)[1]) & (z <= geo.L + 1.0))
        self.crop = (slice(int(ix[0]), int(ix[-1]) + 1), slice(int(iz[0]), int(iz[-1]) + 1))
        nx, nz = len(ix), len(iz)
        self.ds8 = max(1, int(math.ceil(max(nx, nz) / MAX_PX)))
        self.img_x = [float(x[ix[0]]), float(x[ix[0] + (nx // self.ds8) * self.ds8 - 1])]
        self.img_z = [float(z[iz[0]]), float(z[iz[0] + (nz // self.ds8) * self.ds8 - 1])]
        self._static_r03()

    # --- r12's hooks -------------------------------------------------------------------------------------------------
    def _geometry(self, p):
        return self.geo_r03

    def _t_end_estimate(self) -> float:
        return self.geo.t_end_estimate()

    def _hamiltonian(self, live, g, W) -> S.Hamiltonian:
        V, Wp = self.plate.potentials(g, "ABC")
        return S.Hamiltonian(g, V=V, W=Wp + W)

    def _packet(self, H, g) -> np.ndarray:
        return self.geo.packet(g)

    def _starts(self, N: int) -> np.ndarray:
        """Bohm starts drawn from |ψ₀|²: the free Gaussian a time back/v₀ before its waist is exactly normal, centred at
        z_src with the widths of that time (seeded)."""
        sx, sz = self.geo.sigma_t(self.geo.tau_back)
        return np.column_stack([self.rng.normal(0.0, sx, N), self.rng.normal(self.geo.z_src, sz, N)])

    def _companion_step(self) -> float:
        return self.geo.companion_step()

    def _cost_guard(self):
        """r12 calls this right after it has built the run's operator: the family's runs are on the CPU (the
        comparison of eight runs to round-off), so the main run is too."""
        if self.prop.device != "cpu":
            self.prop = S.SplitOperator(self.prop.H, self.dt, track_absorbed=True, force_cpu=True,
                                        why=T("a family of runs compared"))
        g = self.g
        pairs = self.t_end_est / self.pair
        r = (self.geo.h / self.geo.companion_step()) ** 2
        est = (pairs * 2 * g.size * 8 * (1 + r / 2) * RATE_CPU * LENGTH_FACTOR
               + int(self.params["n_bohm"]) * pairs * 4.2e-5)
        if est > COST_LIMIT:
            raise Refusal(T("the experiment is too heavy: ~{m:.0f} min of one processor (the limit is {lim:.0f} min)",
                            m=est / 60, lim=COST_LIMIT / 60), T("choose a coarser grid or a smaller window"))
        self.est_cost = est

    def cost_estimate(self) -> float:
        return getattr(self, "est_cost", 0.0)

    def _static_checks(self):
        g = self.g
        kmax = math.pi / g.d[0]
        self._check("grid_k", T("The grid resolves the wave: k_max / k₀"), kmax / AP.K0, None, "",
                    ok=kmax / AP.K0 >= 2.4, group=COMPUTATION,
                    note=T("grid step λ/{n:.3g}; k_max = π/step; at least {r}·k₀ is needed", n=1 / g.d[0], r=2.4))
        self.R_layer = 1e-12
        self.T_layer = 0.0

    def _static_r03(self):
        static_checks(self._msg, self.t, self.geo, self.plate, self.g, self.geo.packet(self.g), self.prop.H)

    def set_live(self, values):
        raise Refusal(T("nothing in this world changes on the fly: a κ compares eight runs prepared alike"),
                      T("set the plate and start a new world"))

    def live_values(self):
        return {}

    def _references(self, xs):
        return {}

    def _reference_checks(self, xs, P):
        pass

    def _plate_obj(self):
        geo, yh = self.geo, self.y_half
        holes = [{"rect": [c - 0.5 * wd, c + 0.5 * wd, -0.97 * yh, 0.97 * yh]}
                 for c, wd in zip(geo.centers, [self.plate.widths[s] for s in AP.APERTURES])]
        return {"id": "plate", "label": T("Plate with three slits (along y)"), "kind": "plate", "z": 0.0,
                "size": [2 * geo.x_half, 2 * yh], "holes": holes, "visible": True}

    # --- time --------------------------------------------------------------------------------------------------------
    def _pair(self):
        """Two steps of every main run, one of every companion (2 dt), r12's Bohm step for ABC, the end rule (C4)."""
        M, MC = self.M, self.MC
        a = M["ABC"].psi
        M["ABC"].advance(1)
        b = M["ABC"].psi
        Jb = M["ABC"]._J[0]
        M["ABC"].advance(1)
        c = M["ABC"].psi
        Jc = M["ABC"]._J[0]
        for k, m in M.items():
            if k != "ABC":
                m.advance(2)
        for m in MC.values():
            m.advance(1)
        self._acc_y(Jb, self.tau + self.dt)
        self._acc_y(Jc, self.tau + 2 * self.dt)
        self.psi = c
        self.flux = M["ABC"].flux[0] * self.g.d[0]
        if MC:
            self.psi_c = MC["ABC"].psi
            self.flux_c = MC["ABC"].flux[0] * self.g_c.d[0]
        self._bohm(a, b, c)
        self._bohm_control(a, b, c)
        self.n_pairs += 1
        self.tau += self.pair
        if self.n_pairs % TRACK_EVERY == 0:
            self._tracks()
        if self.n_pairs % WAVE_EVERY == 0:
            self._wave()
        if self.n_pairs % SCREEN_EVERY == 0:
            self._screen()
            self._end_rule()

    def _bohm(self, a, b, c):
        """r12's step of the ensemble, the slit a particle went through being the nearest of the three (1 A, 2 B, 3 "
          "C)."""
        act = np.flatnonzero(self.fate == 0)
        if not len(act):
            return
        X0 = self.X[act]
        X1, nsub = bohm.advance_ensemble(self.g, (a, b, c), X0, self.pair, self.prop.H, xp=self.prop.xp)
        self.max_sub = max(self.max_sub, int(nsub.max()))
        geo = self.geo
        z0, z1 = X0[:, 1], X1[:, 1]
        cross = (z0 < 0) & (z1 >= 0) & (self.slit[act] == 0)
        if np.any(cross):
            xc = X0[cross, 0] + (X1[cross, 0] - X0[cross, 0]) * (-z0[cross]) / (z1[cross] - z0[cross])
            cen = np.asarray(geo.centers)
            self.slit[act[cross]] = 1 + np.argmin(np.abs(xc[:, None] - cen[None, :]), axis=1)
            self.side0[act[cross]] = np.where(xc < 0, -1, 1)
        behind = (self.side0[act] != 0) & (z1 > 0.5 * geo.w)
        flip = behind & (np.sign(X1[:, 0]) * self.side0[act] < 0)
        self.crossed_axis[act[flip]] = True
        hit = z1 >= self.zL
        if np.any(hit):
            f = (self.zL - z0[hit]) / (z1[hit] - z0[hit])
            self.hit_x[act[hit]] = X0[hit, 0] + f * (X1[hit, 0] - X0[hit, 0])
            self.hit_t[act[hit]] = (self.tau + f * self.pair) * self.tunit
            self.hit_y[act[hit]] = self._y_of(self.Y0[act[hit]], self.tau + f * self.pair)
            self.fate[act[hit]] = 1
        back = (~hit) & (z1 < geo.face_lo)
        side = (~hit) & (~back) & (np.abs(X1[:, 0]) > geo.screen_half)
        self.fate[act[back]] = 2
        self.fate[act[side]] = 3
        self.X[act] = X1
        if np.any(hit):
            idx = act[hit]
            self._msg({"type": "hits", "t": self.t, "count": int(len(idx))},
                      {"x": self.hit_x[idx].astype(np.float32), "slit": self.slit[idx].astype(np.int8),
                       "idx": idx.astype(np.int32), "t": self.hit_t[idx].astype(np.float32),
                       "y": self.hit_y[idx].astype(np.float32)})

    def _end_rule(self):
        """C4 (``run_family``) for runs stepped together: every run's time to a norm below END_TOL, then the common end
        1.1 × the slowest (looked at every SCREEN_EVERY pairs: harmless, every leftover is checked)."""
        norms = {k: m.norm() for k, m in self.M.items()} | {k + "_c": m.norm() for k, m in self.MC.items()}
        for k, v in norms.items():
            if v < AP.END_TOL and k not in self.t_tol:
                self.t_tol[k] = self.tau
        if self.t_done is None and len(self.t_tol) == len(norms):
            self.t_done = AP.END_FACTOR * max(self.t_tol.values())
        if self.t_done is not None and self.tau >= self.t_done and (not np.any(self.fate == 0)
                                                                    or max(norms.values()) < 1e-2 * AP.END_TOL):
            self._finish(T("every run has left the window (one common end)"))

    def advance(self, t_target):
        self.t = t_target
        tau_t = t_target / self.tunit
        while not self.done and self.tau + self.pair <= tau_t + 1e-12:
            self._pair()
        if not self.done and self.tau >= self.t_end_est * 6:
            self._finish(T("time is up: the wave lingered in the window"))

    # --- the messages ------------------------------------------------------------------------------------------------
    def _msg(self, meta, blobs=None):
        if meta.get("type") in ("target", "wave", "screen"):  # r12's 3-D screen, wave and pattern: this view draws its
            return                                            # own (``_wave``, ``_screen``)
        super()._msg(meta, blobs)

    def _wave(self):
        """The eight closures' waves |ψ_S|² on the crop (one scale: the triple run's peak now, √-encoded u8) and the
        looped waves c_AB, c_AC, c_ABC (exact by linearity: ψ_AB − ψ_A − ψ_B + ψ₀, …) as log10 of their amplitude over
        that peak's (LOG_FLOOR decades, u8)."""
        if not hasattr(self, "M"):
            return
        ds = self.ds8
        psi = {c: np.asarray(backend.to_numpy(m.psi))[self.crop] for c, m in self.M.items()}
        nx, nz = psi["ABC"].shape
        mx, mz = (nx // ds) * ds, (nz // ds) * ds

        def red(a):
            return (np.abs(a[:mx, :mz]) ** 2).reshape(mx // ds, ds, mz // ds, ds).mean(axis=(1, 3))
        rho = {c: red(v) for c, v in psi.items()}
        ref = float(np.max(rho["ABC"])) or 1.0
        blobs = {f"w_{c}": np.round(np.sqrt(np.clip(rho[c] / ref, 0, 1)) * 255).astype(np.uint8) for c in AP.CLOSURES}
        from lfphys.core.quantum import sorkin as SK
        con = SK.connected(psi)
        for k in ("AB", "AC", "ABC"):
            lg = 0.5 * np.log10(np.maximum(red(con[k]) / ref, 1e-30))
            blobs["c_" + k] = np.round(np.clip((lg + LOG_FLOOR) / LOG_FLOOR, 0, 1) * 255).astype(np.uint8)
        norms = {c: _r(m.norm(), 4) for c, m in self.M.items()}
        self._msg({"type": "waves8", "t": self.t, "tau": self.tau, "shape": [mx // ds, mz // ds], "x": self.img_x,
                   "z": self.img_z, "norms": norms}, blobs)

    def _screen(self):
        """ε(x) of the eight time-integrated fluxes so far and the triple pattern so far (ε builds up as the waves
        arrive)."""
        P = {c: np.asarray(m.flux[0])[self.bench.free] for c, m in self.M.items()}
        eps = P["ABC"] - P["AB"] - P["BC"] - P["AC"] + P["A"] + P["B"] + P["C"] - P["0"]
        self._msg({"type": "r03_screen", "t": self.t, "x0": float(self.bench.xs[0]), "dx": float(self.g.d[0]),
                   "n": int(self.bench.xs.size)}, {"P": P["ABC"].astype(np.float32), "eps": eps.astype(np.float32)})

    def _finish(self, why):
        if self.done:
            return
        self._screen()
        info = []
        for k, m in list(self.M.items()) + [(k + "_c", m) for k, m in self.MC.items()]:
            info.append({"name": k, "t_tol": self.t_tol.get(k, self.tau), "reached": k in self.t_tol,
                         "leftover": m.norm(), "steps": m.op.n})
        end = {"t_start": 0.0, "t_end": self.tau, "tol": AP.END_TOL, "factor": AP.END_FACTOR, "runs": info}
        res = AP.analyse(self.bench, self.M, self.MC if self.companion else None, self.bench_c, end, self.axis_E)
        super()._finish(why)
        self.r03 = res
        rf, rf0 = float(self.params.get("res_far", AP.RES_FAR)), float(self.params.get("res_far0", AP.RES_FAR0))
        meta, blobs = point_message(res, self.geo, "run", rf, rf0)
        meta["type"] = "r03_result"
        meta["t"] = self.t
        self._msg(meta, blobs)
        family_checks(self._msg, self.t, res, self.geo, self.plate, len(self.M) + len(self.MC), rf, rf0)

    def frame(self):
        meta, blobs = super().frame()
        return meta, blobs

    def engine_modules(self):
        return ["core.quantum.schrodinger_nd", "core.quantum.run_family", "core.quantum.line_spectrum",
                "core.quantum.sorkin", "core.quantum.scene", "core.backend", "theories.interpretations.bohm"]

    def header(self):
        hd, extra = super().header()
        geo, p = self.geo, self.params
        hd["title"] = TITLE
        hd["text"] = T("Three slits in a plate of finite thickness and height; the eight closures (A, B, C, AB, BC, "
                       "AC, "
                       "ABC and the closed plate) run side by side from one packet, each by the exact Schrödinger "
                       "equation, all ended at one time. The screen records each closure's time-integrated flux; "
                       "Sorkin's "
                       "ε = P_ABC − P_AB − P_BC − P_AC + P_A + P_B + P_C − P_0 builds up as the waves arrive, and κ = "
                       "ε / P_ABC(0) is the floor this plate sets for a test of the Born rule. The closure ABC carries "
                       "Bohm trajectories (r12's bench).")
        hd["mode"] = "run"
        hd.pop("particle", None)  # a scaled plate has no particle of its own (the clock is mλ²/ħ)
        hd["approximations"] = list(APPROX)
        hd["units"] = {"x": LAM, "t": TU, "t_show": {"unit": TU, "s": 1.0}}
        hd["r03"] = {"show": p.get("show", "eight"), "closures": list(AP.CLOSURES), "plate": self.plate.params(),
                     "geometry": {k: v for k, v in geo.params().items() if k != "plate"}, "E": list(self.axis_E),
                     "log_floor": LOG_FLOOR, "img": {"x": self.img_x, "z": self.img_z},
                     "companion": self.companion, "species": SP.table(),
                     "res_far": float(p.get("res_far", AP.RES_FAR)),
                     "res_far0": float(p.get("res_far0", AP.RES_FAR0))}
        return hd, extra


# ======================================================================================================================
# mode "family": the eight closures run to one end, an axis screen over the energy
# ======================================================================================================================
FAMILY_MEASURABLES = [
    {"id": "energy", "label": T("Energy E/E₀"), "unit": ""},
    {"id": "a_lam", "label": T("Slit width in wavelengths at this energy a/λ_E"), "unit": ""},
    {"id": "kf0", "label": T("κ in the far field at θ = 0"), "unit": "", "sigma": "kf_err"},
    {"id": "kf_max", "label": T("Largest |κ| in the far field, |θ| ≤ 30°"), "unit": "", "sigma": "kf_err"},
    {"id": "kf_err", "label": T("Error of the far-field κ (the companion runs)"), "unit": ""},
    {"id": "kn0", "label": T("κ on the screen at x = 0"), "unit": "", "sigma": "kn0_err"},
    {"id": "kn0_err", "label": T("Error of the screen's κ at x = 0 (the companion runs)"), "unit": ""},
    {"id": "kn_max", "label": T("Largest |κ| on the screen, |x| ≤ d + a"), "unit": "", "sigma": "kn_err"},
    {"id": "kn_err", "label": T("Error of the screen's κ (the companion runs)"), "unit": ""},
    {"id": "leak", "label": T("Leak of a closed slit |c₀|/|c_A| (θ = 0)"), "unit": ""},
    {"id": "scat", "label": T("Scattering into an open neighbour |c_AC|/|c_A| (θ = 0)"), "unit": ""},
    {"id": "scat_AB", "label": T("Looped amplitude of a pair of neighbours |c_AB|/|c_A| (θ = 0)"), "unit": ""},
    {"id": "triple", "label": T("Three-aperture looped amplitude |c_ABC|/|c_A| (θ = 0)"), "unit": ""},
    {"id": "c_b", "label": T("The middle aperture's own amplitude |c_B|/|c_A| (θ = 0)"), "unit": ""},
    {"id": "pairs", "label": T("Looped-pair terms ÷ ε (θ = 0)"), "unit": ""},
    {"id": "thin", "label": T("Thin-slit estimate 0.03 λ^(3/2)/(√d a) at this energy"), "unit": ""},
    {"id": "thin_ratio", "label": T("Largest far-field |κ| ÷ the thin-slit estimate"), "unit": ""},
    {"id": "kint0", "label": T("κ of the energy-integrated far field at θ = 0"), "unit": ""},
]
BELOW = T("below the far field's resolution")


class FamilySimulation(BaseSimulation):
    """The eight closures and their companions run to one end when the world is built (``apparatus.Family``); the
    frames reveal one energy at a time (an axis screen, RULES §10): the far field at that energy, the screen's near
    field and the distance curve at every position."""
    default_speed = 1.0
    speed_range = (1e-30, 1e30)

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.params = p = {**SCHEMA.defaults(), **dict(params)}
        self.plate = _plate(p)
        self.geo = geo = _geometry(p, self.plate)
        _check_resolution(self.plate, geo)
        self.fam = AP.Family(geo, companion=bool(p.get("companion", True)), image_E=1.0)
        self.psi0 = geo.packet(self.fam.main.g)
        self.H0 = self.fam.main.hamiltonian("ABC")
        self.fam.run()
        self.res = self.fam.analyse()
        self.positions = [float(e) for e in self.fam.axis_E]
        self.res_far = float(p.get("res_far", AP.RES_FAR))
        self.res_far0 = float(p.get("res_far0", AP.RES_FAR0))
        self.f0 = far0_values(self.res, self.res_far, self.res_far0)
        self.k = -1

    def axis_values(self) -> list[float]:
        return list(self.positions)

    def max_step(self):
        return None

    def advance(self, t_target):
        self.t = float(t_target)
        k = -1
        for i, z in enumerate(self.positions):
            if z <= self.t * (1 + 1e-12):
                k = i
        self.k = k

    def _meas(self, k):
        """The readouts at the k-th axis energy. A far-field quantity below the point's threshold is not a value: null,
        with the note «below the far field's resolution» (``far0_values``; review R-W3, W3-1)."""
        if k < 0:
            return {}, {}
        res, geo, f0 = self.res, self.geo, self.f0
        far = res["far"]
        E = float(far["E"][k])
        thin = SP.thin_slit(geo.a * math.sqrt(E), geo.d * math.sqrt(E))
        kfm = float(res["kf_max"][k])
        raw = {"kf0": f0["kf0"][k], "kf_max": f0["kf_max"][k], "leak": f0["leak"]["A"][k],
               "scat": f0["scattering"]["AC"]["A"][k], "scat_AB": f0["scattering"]["AB"]["A"][k],
               "triple": f0["triple"]["A"][k], "c_b": f0["c_b"][k], "pairs": f0["pairs"][k],
               "thin_ratio": kfm / thin if kfm >= self.res_far else float("nan"), "kint0": f0.get("kint0")}
        digits = {"kf0": 5, "kf_max": 5, "kint0": 5}
        out = {"energy": _r(E, 9), "a_lam": _r(geo.a * math.sqrt(E), 5), "kn0": _r(res["kn0"], 5),
               "kn_max": _r(res["kn_max"], 5), "thin": _r(thin, 4)}
        notes = {}
        for key, v in raw.items():
            if key == "kint0" and v is None:
                continue
            if v is None or not math.isfinite(float(v)):
                out[key] = None
                notes[key] = BELOW
            else:
                out[key] = _r(v, digits.get(key, 4))
        if "comp" in res:
            out["kf_err"] = _r(res["err_far"][k], 3)
            out["kn0_err"] = _r(res["err_near0"], 3)
            out["kn_err"] = _r(res["err_near_max"], 3)
        return out, notes

    def frame(self):
        meas, notes = self._meas(self.k)
        meta = {"k": self.k, "meas": meas}
        if notes:
            meta["meas_note"] = notes
        return meta, {}

    def next_event_time(self):
        return None

    def engine_modules(self):
        return ["core.quantum.schrodinger_nd", "core.quantum.run_family", "core.quantum.line_spectrum",
                "core.quantum.sorkin", "core.quantum.scene", "core.backend"]

    def header(self):
        geo, pl = self.geo, self.plate
        wall = dict(WALL_OPTS)[pl.wall]
        clo = dict(CLOSURE_OPTS)[pl.closure]
        hd = {
            "title": TITLE,
            "text": T("The eight closures of a plate with three apertures (a = {a:g} λ, d = {d:g} λ, w = {w:g} λ; the "
                      "wall {wall}; a closed slit: {clo}) run by the exact Schrödinger equation from one packet (σx = "
                      "{sx:g} λ, σz = {sz:g} λ, its waist at z = {zw:.3g} λ: part of the set-up) to one end, with "
                      "their "
                      "companions on a second grid. At each energy of the axis: κ in the far field against the angle, "
                      "the connected amplitudes and the closures' quality at θ = 0; at every position the screen's "
                      "κ(x) "
                      "at L = {L:g} λ, κ_far(0) against the energy and κ against the screen's distance.",
                      a=geo.a, d=geo.d, w=geo.w, wall=wall, clo=clo, sx=geo.sx, sz=geo.sz, zw=geo.z_waist, L=geo.L),
            "mode": "family", "actions": [], "units": {"t": T("E/E₀")},
            "approximations": list(APPROX),
            # a point without the companion runs has no error estimate: its readouts declare none
            "measurables": FAMILY_MEASURABLES if self.fam.comp is not None else
            [{k: v for k, v in m.items() if k != "sigma"} for m in FAMILY_MEASURABLES
             if m["id"] not in ("kf_err", "kn0_err", "kn_err")],
            "r03": {"plate": pl.params(), "geometry": {k: v for k, v in geo.params().items() if k != "plate"},
                    "E": [float(e) for e in self.positions], "log_floor": LOG_FLOOR, "res_far": self.res_far,
                    "res_far0": self.res_far0,
                    "companion": self.fam.comp is not None, "species": SP.table(),
                    "grid": list(self.fam.main.g.shape), "t_end": float(self.fam.end["t_end"])},
        }
        return hd, {}

    def after_header(self):
        meta, blobs = point_message(self.res, self.geo, "family", self.res_far, self.res_far0)
        self.emit(meta, blobs)
        static_checks(self.emit, 0.0, self.geo, self.plate, self.fam.main.g, self.psi0, self.H0)
        family_checks(self.emit, 0.0, self.res, self.geo, self.plate, len(self.fam.runs), self.res_far, self.res_far0)


# ======================================================================================================================
# the screens and the registry
# ======================================================================================================================
#: the Watch recordings' captions; their numbers are the recordings' (tests/test_r03_sorkin_plate_2d.py checks them)
CAPTIONS_EIGHT = [
    {"at": 0, "hold": 4,
     "text": T("One packet, eight plates: the same three slits with every combination open and the others closed by "
               "plugs of the wall's own material. Each runs by the exact Schrödinger equation; all share one grid and "
               "one end.")},
    {"at": 5.5, "hold": 3,
     "text": T("At the plate the eight waves part: a closed slit reflects; what passes an open slit spreads to its "
               "neighbours.")},
    {"at": 11, "hold": 3,
     "text": T("On the screen ε = P_ABC − P_AB − P_BC − P_AC + P_A + P_B + P_C − P_0 builds up: with ideal closures it "
               "would be zero.")},
    {"at": 27.5, "hold": 5,
     "text": T("κ = ε / P_ABC(0) = {k:.4g} at the centre of a screen 8 λ behind the plate (the companion runs: "
               "±{e:.2g}): this plate's floor there for a test of the Born rule, from the exact wave equation and the "
               "Born rule alone.", k=-3.184e-4, e=1.2e-7)},
]
CAPTIONS_LOOPED = [
    {"at": 0, "hold": 4,
     "text": T("The looped waves: c_AB = ψ_AB − ψ_A − ψ_B + ψ₀ is what opening A changes in what passes B beyond "
               "adding its own wave (exact by linearity). Every term of ε holds one.")},
    {"at": 4.5, "hold": 3,
     "text": T("Plugs of the wall's material: the looped waves stay orders of magnitude below the triple wave (the "
               "colour scale): κ is a small residual of cancelling loops.")},
    {"at": 13, "hold": 4,
     "text": T("Masks 1 λ before the plate: a mask scatters the wave round the slit it closes into its open "
               "neighbours; the looped waves grow by orders of magnitude, and κ with them.")},
    {"at": 32, "hold": 4,
     "text": T("At θ = 0 the masks' |c_AB|/|c_A| = {m:.2f} against {p:.1e} for the plugs (both runs of this "
               "recording): a mask a wavelength from the plate is not a closure.", m=0.302, p=2.377e-3)},
]
#: the «looped» recording: the plugs' world at 0.6 mλ²/ħ per played second until 8 s (its looped waves form and pass
#: the screen), then at 3 per second to its end and its result (world time ~14.7, played ~11.3 s; review R-W3, W3-5:
#: the caption's plugs' number is this run's), then from 12.5 s the masks' world, whose closures ring between the mask
#: and the plate (its common end at ~38 mλ²/ħ), at 2 per played second (its end at played ~31.5 s)
LOOPED_SPEED, PLUG_FAST_AT, PLUG_FAST, MASK_AT, MASK_SPEED = 0.6, 8.0, 3.0, 12.5, 2.0


def _res(screen: str) -> dict:
    r0, r = RES_FAR_SCREEN[screen]
    return {"res_far0": r0, "res_far": r}


_WALLS = {"id": "wallkind", "label": T("Wall"), "values": ["r25", "r5", "black"],
          "labels": [T("reflecting 2.5 E₀"), T("reflecting 5 E₀"), T("black 2 E₀")],
          "sets": {"wall": ["reflecting", "reflecting", "black"], "V0": [2.5, 5.0, 2.5], "Ww": [2.0, 2.0, 2.0]},
          "default": "r25"}
_HOW = {"id": "how", "label": T("Closing a slit"), "values": ["plug", "other", "front", "back"],
        "labels": [T("own plug"), T("other plug"), T("mask 1 λ before"), T("mask 1 λ behind")],
        "sets": {"closure": ["plug", "other", "front", "back"], "companion": [True, False, True, True],
                 "res_far0": [RES_FAR_SCREEN["closing"][c][0] for c in ("plug", "other", "front", "back")],
                 "res_far": [RES_FAR_SCREEN["closing"][c][1] for c in ("plug", "other", "front", "back")]},
        "default": "plug"}
SIZES = (0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0)


def _size_sets():
    """Bach et al.'s ratios at each slit width (design §3.6 «Slit width»): d = 4.4a, w = 1.6a, σx = 1.2d, the screen
    at max(8, 2d) and the free half-width d + a + 8 (set A of D-R03)."""
    out = {"a": [], "d": [], "w": [], "sigma_x": [], "L": [], "x_free": [], "companion": []}
    for a in SIZES:
        out["companion"].append(a == 1.0)
        d = round(4.4 * a, 6)
        out["a"].append(a)
        out["d"].append(d)
        out["w"].append(round(1.6 * a, 6))
        out["sigma_x"].append(round(1.2 * d, 6))
        out["L"].append(round(max(8.0, 2 * d), 6))
        out["x_free"].append(round(d + a + 8.0, 6))
    return out


_SIZE = {"id": "size", "label": T("Slit width a (Bach et al.'s ratios)"), "values": [f"{a:g}" for a in SIZES],
         "labels": [T("{x:g} λ", x=a) for a in SIZES], "sets": _size_sets(), "default": "1"}
_HEIGHT = {"id": "height", "label": T("Wall height V₀"), "values": ["1.5", "2.5", "3.5", "5"],
           "labels": [T("{x:g} E₀", x=v) for v in (1.5, 2.5, 3.5, 5.0)], "sets": {"V0": [1.5, 2.5, 3.5, 5.0],
           "companion": [False, True, False, False]}, "default": "2.5"}
_THICK = {"id": "thick", "label": T("Wall thickness w"), "values": ["0.8", "1.6", "3.2"],
          "labels": [T("{x:g} λ", x=v) for v in (0.8, 1.6, 3.2)], "sets": {"w": [0.8, 1.6, 3.2]}, "default": "1.6"}
_VB = {"id": "vb", "label": T("Window height V_B"), "values": ["0", "0.6", "1", "1.5", "2", "3", "4.5"],
       "labels": [T("0 (a hole)")] + [T("{x:g} E₀", x=v) for v in (0.6, 1.0, 1.5, 2.0, 3.0, 4.5)],
       "sets": {"window_V": [0.0, 0.6, 1.0, 1.5, 2.0, 3.0, 4.5],
                "companion": [False, False, True, False, False, False, False]}, "default": "1"}
_AB = {"id": "awin", "label": T("Window width"), "values": ["0.5", "1", "2"],
       "labels": [T("{x:g} λ", x=v) for v in (0.5, 1.0, 2.0)], "sets": {"aB": [0.5, 1.0, 2.0]}, "default": "1"}
_AXIS = {"label": T("Energy E/E₀"), "measurable": "energy"}
SCREENS = [
    {"id": "watch", "kind": "watch", "recording": "eight", "more": ["looped"]},
    {"id": "closing", "kind": "explore", "label": T("Closing a slit"), "preset": "closing",
     "controls": [_WALLS, _HOW], "time": "axis", "axis": _AXIS, "stop": {"frames": "all"},
     "overlays": ["comp", "looped"], "traces": 0, "readouts": ["kn0", "kf_max", "leak", "scat"]},
    {"id": "width", "kind": "explore", "label": T("Slit width"), "preset": "width",
     "fixed": _res("width"),
     "controls": [_SIZE], "time": "axis", "axis": _AXIS, "stop": {"frames": "all"},
     "overlays": ["comp", "looped"], "traces": 0, "readouts": ["a_lam", "kf_max", "thin_ratio", "kn_max"]},
    {"id": "wall", "kind": "explore", "label": T("Wall"), "preset": "wall",
     "fixed": _res("wall"),
     "controls": [_HEIGHT, _THICK], "time": "axis", "axis": _AXIS, "stop": {"frames": "all"},
     "overlays": ["comp", "looped"], "traces": 0, "readouts": ["kn0", "kf_max", "leak", "scat"]},
    {"id": "window", "kind": "explore", "label": T("Window in a light sheet"), "preset": "window",
     "fixed": _res("window"),
     "controls": [_VB, _AB], "time": "axis", "axis": _AXIS, "stop": {"frames": "all"},
     "overlays": ["comp", "looped"], "traces": 0, "readouts": ["c_b", "kf_max", "kn_max", "pairs"]},
]

QUANTIZE = {"frame.pos|y": "u16", "tracks.xz|y": "u16"}

VIZ = {
    "id": "r03_sorkin_plate_2d",
    "title": TITLE,
    "summary": T("Three slits in a plate of finite thickness and height (or a light sheet); the eight closures run "
                 "by the "
                 "exact Schrödinger equation to one end give Sorkin's κ on a screen and in the far field per "
                 "energy, with "
                 "the connected (looped) amplitudes that carry it and the closures' quality: how the way a slit is "
                 "closed, the wall, a/λ and the distance move the floor a Born-rule test must beat, at scaled size."),
    "purpose": T("A bench for the systematic floor of Sorkin tests with matter waves: choose the closure, the wall and "
                 "the energy, and see κ's floor and which connected amplitude carries it, at scaled size (no real "
                 "species' κ). A hypothesis until it is reproduced."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "research",
    "section": "quantum",
    "ui": "full",
    "teaser": T("Eight runs for one number: close a slit of a reflecting wall with a mask 1 λ from the plate instead "
                "of a plug and, in this world's runs (a hypothesis until reproduced), κ grows by two orders of "
                "magnitude."),
    "question": QUESTION,
    "prior_art": [
        {"ref": "Sorkin, Mod. Phys. Lett. A 9, 3119 (1994)", "url": "https://doi.org/10.1142/S021773239400294X"},
        {"ref": "Sinha, Couteau, Jennewein, Laflamme & Weihs, Science 329, 418 (2010)",
         "url": "https://arxiv.org/abs/1007.4193"},
        {"ref": "De Raedt, Michielsen & Hess, Phys. Rev. A 85, 012101 (2012)",
         "url": "https://arxiv.org/abs/1112.2665"},
        {"ref": "Sawant, Samuel, Sinha, Sinha & Sinha, Phys. Rev. Lett. 113, 120406 (2014)",
         "url": "https://arxiv.org/abs/1308.2022"},
        {"ref": "Sinha, Vijay & Sinha, Sci. Rep. 5, 10304 (2015)", "url": "https://arxiv.org/abs/1412.2198"},
        {"ref": "Cotter, Brand, Knobloch, Lilach, Cheshnovsky & Arndt, Sci. Adv. 3, e1602478 (2017)",
         "url": "https://doi.org/10.1126/sciadv.1602478"},
        {"ref": "Barnea, Cheshnovsky & Even, Phys. Rev. A 97, 023601 (2018)",
         "url": "https://doi.org/10.1103/PhysRevA.97.023601"},
        {"ref": "Bach, Pope, Liou & Batelaan, New J. Phys. 15, 033018 (2013)",
         "url": "https://doi.org/10.1088/1367-2630/15/3/033018"},
        {"ref": "de Brito et al., Phys. Rev. A 103, 033707 (2021)", "url": "https://arxiv.org/abs/2103.02674"},
        {"ref": "Rozenman & Bush, arXiv:2611.40334 (2026)", "url": "https://arxiv.org/abs/2611.40334"},
    ],
    "status": "hypothesis",
    "related": ["u32_double_slit"],  # mutual: u32_double_slit names this world (the integrator adds it beside "R03")
    "recordings": [
        {"id": "eight", "preset": "eight", "seconds": 32, "fps": 10, "speed": None, "seed": 1, "script": [],
         "poster": 20, "captions": CAPTIONS_EIGHT, "quantize": QUANTIZE},
        {"id": "looped", "preset": "looped", "seconds": 36, "fps": 10, "speed": LOOPED_SPEED, "seed": 1,
         "script": [{"at": PLUG_FAST_AT, "cmd": "speed", "args": {"value": PLUG_FAST}},
                    {"at": MASK_AT, "cmd": "new_world", "args": {"preset": "looped_mask", "params": {}}},
                    {"at": MASK_AT, "cmd": "speed", "args": {"value": MASK_SPEED}}],
         "poster": 30, "captions": CAPTIONS_LOOPED, "quantize": QUANTIZE},
    ],
    "screens": SCREENS,
}
