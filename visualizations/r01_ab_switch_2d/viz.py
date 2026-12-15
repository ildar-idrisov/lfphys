# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""r01: when is the Aharonov-Bohm phase acquired? A flux switched during the flight (research; RB1 design
``lfphys/sources/explore_RB1_2026-12-14_design.md`` §1, R01; the owner accepted its defaults on 2026-12-15).

r12's double slit (``r12_double_slit_2d``: the plate, the absorbers, the packet, the companion run, the Bohm ensemble,
the fringe estimator) with the flux tube between the slits switched on, switched off or ramped at a set time relative
to the packet's passage. The run solves the time-dependent Schroedinger equation with A(r, t) = s(t) A_1(r) outside the
thin solenoid (``lfphys.core.quantum.schrodinger_nd``, a ``DrivenHamiltonian``: the induced field E = -dA/dt is the
quasistatic field of a long thin solenoid); the fringe shift F (a fraction of the static one) and the visibility V/V0
come from the runs, beside the first-order line integral of A along the paths and four literal readings of published
formulas (``lfphys.theories.approx.ab_line_integral``). README.md of this folder has the model in full. Every claim is a
hypothesis until it is reproduced (AGENTS.md rule 11).

Four kinds of world (parameter ``mode``):

* ``run``: one experiment in time on r12's bench (the wave, the Bohm trajectories guided with A(t), the screen), with
  the run without flux and the run with the flux static beside it (and r12's companion run); the full player and Watch;
* ``switch``: the family of runs switched at 11 times about the passage, with the run without flux and the static one,
  run to one common end; an axis screen over the switch time (Explore «Switch time»);
* ``ramp``: the same for 5 linear ramps centred on the passage (Explore «Ramp»);
* ``real``: real electron interferometers by the line integral at their scale (closed form, marked as the
  approximation), beside the scaled computation's family; an axis screen over the switch's rise in units of d/2v
  (Explore «Real interferometers»).
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.core.quantum import schrodinger_nd as S
from lfphys.i18n import T, join
from lfphys.theories.approx import ab_line_integral as LI
from lfphys.theories.interpretations import bohm
from lfviz.errors import Refusal
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation
from r12_double_slit_2d import viz as V12

from .engine import bench as B

R12_FIXED = {"particle": "electron", "mark": "none", "mark_deg": 0.0, "flux": 0.0}  # r12's set-up this world fixes
LAM, PM, E0_UNIT, DV = V12.LAM, V12.PM, V12.E0_UNIT, T("d/v")
WAVE_EVERY = 40        # pairs of steps between the wave's images (r12: 16): the recordings' size (design: ~1 MB each)
TRACK_EVERY = 6        # pairs of steps between points of the drawn trajectories (r12: 3)
SCREEN_EVERY = 25      # pairs of steps between updates of the screen's pattern (r12's)
TARGET_EVERY = 4       # screen updates between the 3-D screen's images P(x, y) (r12: every one), and the last
MAX_PX = 110           # the wave's image: at most this many pixels along an axis (r12: 200)
QUANTIZE = {"wave.amp": "u8", "target.img": "u8", "frame.pos|y": "u16", "tracks.xz|y": "u16"}  # the recordings
RATE_CPU = 3.0e-7      # r12's measured CPU rate: seconds per grid point per split step
CPU_WHY = T("this world runs on the CPU: the driven split operator's GPU path has not been checked on a GPU")
FLUX, PACKET, PLATE, SCREEN = T("Flux"), V12.PACKET, V12.PLATE, V12.SCREEN
COMPUTATION, COMPARISON = V12.COMPUTATION, V12.COMPARISON
SCHEDULES = [("switch", T("switched on at a set time")), ("off", T("switched off at a set time")),
             ("ramp", T("ramped up linearly, centred on the passage")), ("static", T("static (present before the packet)")),
             ("none", T("no flux"))]
MODES = [("run", T("one run in time: the wave, the Bohm trajectories, the screen")),
         ("switch", T("a family of runs switched at 11 times about the passage")),
         ("ramp", T("a family of runs ramped over 5 durations centred on the passage")),
         ("real", T("real interferometers: the line integral at their scale, beside the scaled computation"))]

SCHEMA = Schema([
    Param("mode", T("Experiment"), "select", "run", group=T("Experiment"), options=MODES,
          help=T("a run in time with the wave and the Bohm trajectories, or a family of runs compared at one end "
                 "(the screens «Switch time», «Ramp» and «Real interferometers»)")),
    Param("schedule", T("The flux"), "select", "switch", group=FLUX, options=SCHEDULES, show_if={"mode": ["run"]},
          help=T("how the flux between the slits changes; the packet is prepared at t = 0 in the flux present then")),
    Param("s1", T("Flux after the change Φ₁/Φ₀"), "float", 0.25, group=FLUX, min=-2.0, max=2.0,
          help=T("in flux quanta Φ₀ = h/e; a whole quantum, static, changes nothing; F, the shift as a fraction of "
                 "the static one, is defined modulo 1/(Φ₁/Φ₀)")),
    Param("ts_dv", T("Switch time after the passage, in d/v"), "float", 0.0, unit=DV, group=FLUX, min=-8.0, max=8.0,
          show_if={"schedule": ["switch", "off"]},
          help=T("the moment of the switch minus the passage t_p (the packet's centre at the plate's middle at the "
                 "mean speed v), in units of d/v; negative: before the passage")),
    Param("tau_dv", T("Ramp duration τ, in d/v"), "float", 1.0, unit=DV, group=FLUX, min=0.05, max=12.0,
          show_if={"schedule": ["ramp"]}, help=T("the flux rises linearly from 0 to Φ₁ over τ, centred on the passage")),
    Param("lam_pm", T("de Broglie wavelength λ, pm"), "float", 100.0, unit=PM, group=T("Particle"), min=20.0,
          max=5000.0, log=True, help=T("the electron; sets the physical scale: every length is in λ, every time in "
                                       "units of mλ²/ħ")),
    Param("a", T("Slit width a, λ"), "float", 2.0, unit=LAM, group=PLATE, min=0.5, max=20.0),
    Param("d", T("Distance between the slits d (centre to centre), λ"), "float", 8.0, unit=LAM, group=PLATE, min=2.0,
          max=60.0),
    Param("w", T("Plate thickness w, λ"), "float", 2.0, unit=LAM, group=PLATE, min=0.5, max=10.0),
    Param("V0", T("Wall height V₀, in E₀"), "float", 4.0, unit=E0_UNIT, group=PLATE, min=1.5, max=8.0),
    Param("edge", T("Width of the wall's edges, λ"), "float", 0.2, unit=LAM, group=PLATE, min=0.1, max=1.0,
          help=T("the wall's potential rises over this length (tanh); not less than the grid step")),
    Param("L", T("Distance to the screen L, λ"), "float", 30.0, unit=LAM, group=SCREEN, min=5.0, max=120.0),
    Param("sigma_x", T("Packet: width along x σx, λ"), "float", 8.0, unit=LAM, group=PACKET, min=1.0, max=40.0),
    Param("sigma_z", T("Packet: length along z σz, λ"), "float", 5.0, unit=LAM, group=PACKET, min=2.0, max=20.0,
          help=T("the momentum spread Δk/k = 1/(4π σz/λ); a longer packet spans more of the time over which the "
                 "flux acts")),
    Param("sigma_y", T("Packet: width along y σy, λ"), "float", 3.0, unit=LAM, group=PACKET, min=0.5, max=40.0,
          show_if={"mode": ["run"]},
          help=T("nothing changes along the slits, so the wave is the exact product ψ(x, z, t)·η(y, t): η is a free "
                 "Gaussian packet, it only spreads")),
    Param("lead", T("Packet's start before the plate, in d"), "float", B.LEAD_D, group=PACKET, min=0.0, max=12.0,
          help=T("the packet's centre starts at least this many d before the plate's middle, so that the screens' "
                 "earliest switch, 4 d/v before the passage, comes after the packet is prepared; 0: r12's own start "
                 "(4.5σz + w/2 + 1 before the plate)")),
    Param("family", T("Runs in a family"), "select", "full", group=COMPUTATION,
          options=[("full", T("the screens' runs: 11 switch times or 5 ramps")),
                   ("quick", T("a quick look: 3 switch times or 2 ramps"))],
          show_if={"mode": ["switch", "ramp", "real"]},
          help=T("each run of a family takes minutes of one processor; the quick look computes fewer of them")),
    Param("grid", T("Grid"), "select", "coarse", group=COMPUTATION, options=V12.GRIDS),
    Param("n_bohm", T("Number of Bohm particles in the ensemble"), "int", 1000, group=V12.BOHM_TRAJECTORIES, min=100,
          max=8000, show_if={"mode": ["run"]}),
    Param("n_tracks", T("Trajectories to draw"), "int", 80, group=V12.BOHM_TRAJECTORIES, min=10, max=400,
          show_if={"mode": ["run"]}),
    Param("static_ref", T("Run the static flux beside it"), "bool", True, group=COMPUTATION,
          show_if={"mode": ["run"]},
          help=T("a third run with the flux Φ₁ present from before the packet: its pattern beside the others and the "
                 "check of the static shift; off: one run less")),
], presets={
    "quantum_switched": {"label": T("A whole flux quantum switched on as the packet passes the slits"),
                         "params": {"schedule": "switch", "s1": 1.0, "ts_dv": 0.0, "n_tracks": 50}},
    "at_passage": {"label": T("A quarter of a flux quantum switched on as the packet passes the slits"),
                   "params": {"schedule": "switch", "s1": 0.25, "ts_dv": 0.0}},
    "after": {"label": T("Switched on {n:g} d/v after the passage: almost nothing", n=3),
              "params": {"schedule": "switch", "s1": 0.25, "ts_dv": 3.0, "static_ref": False, "n_tracks": 50}},
    "before": {"label": T("Switched on {n:g} d/v before the passage: almost the static shift", n=3),
               "params": {"schedule": "switch", "s1": 0.25, "ts_dv": -3.0, "static_ref": False, "n_tracks": 50}},
    "ramp": {"label": T("A ramp over {n:g} d/v centred on the passage", n=2),
             "params": {"schedule": "ramp", "s1": 0.25, "tau_dv": 2.0}},
    "switch_family": {"label": T("The switch times: a family of runs"), "params": {"mode": "switch"}},
    "ramp_family": {"label": T("The ramp durations: a family of runs"), "params": {"mode": "ramp"}},
    "real": {"label": T("Real interferometers: the line integral at their scale"),
             "params": {"mode": "real", "sigma_z": 2.5}},
})

TITLE = T("When is the Aharonov–Bohm phase acquired? A flux switched during the flight")
QUESTION = T("When an enclosed magnetic flux between two slits changes while a charged particle is in flight, which "
             "flux sets the fringe shift on the screen — and is anything lost?")
F_TEXT = T("the fringe shift F as a fraction of the static one")
APPROX_COMMON = [
    T("the flux tube's field is quasistatic: outside the thin solenoid A = s(t)·Φ₀/(2πr) in the Coulomb gauge and the "
      "induced field E = −∂A/∂t (no retardation — the window's light-crossing time is far below every change —, no "
      "radiation, no back-action on the solenoid's current): the model every published reading shares"),
    T("two dimensions: the slits and the solenoid are infinitely long along y (a finite toroid is a 3-D problem)"),
    T("the scaled geometry: d of a few λ (real interferometers have d of 10⁴–10⁷ λ: the screen «Real interferometers» "
      "uses the line integral there, not this equation)"),
    T("the flux switches instantly or ramps linearly (a real coil follows its L/R and its driver)"),
    T("the packet is prepared at once at t = 0, 4.5 d before the plate (or farther), in the flux present then (a real "
      "source emits from far away): a switch before that moment is a static flux for the whole flight, so the curves "
      "of the screen «Switch time» step there (the line integral from 1 to about 1 − d/(2π·4.5 d) ≈ 0.965, «no "
      "time-dependent shift» and «flux at emission» from 1 to 0)"),
    T("non-relativistic kinematics (the Schrödinger equation: for keV electrons the times are off by ~β²/2)"),
    V12.APPROX_WALL,
    T("the plate is a potential wall without charge, image forces or decoherence; the detectors are absorbing layers"),
]


# --- the dispatch ----------------------------------------------------------------------------------------------------
class Simulation(BaseSimulation):
    """``mode`` chooses the world (RULES §10 «A different simulation per set-up»): ``RunSimulation``,
    ``FamilySimulation`` or ``RealSimulation``, built here (they are not subclasses of this class, so Python does not call
    its ``__init__`` on them)."""

    def __new__(cls, params=None, seed=1, emit=None):
        if cls is Simulation and params is not None:
            mode = params.get("mode", "run")
            target = RunSimulation if mode == "run" else (RealSimulation if mode == "real" else FamilySimulation)
            return target(params, seed, emit)
        return super().__new__(cls)

    def __init__(self, params, seed, emit):  # never reached for a world (``__new__`` returns another class)
        super().__init__(params, seed, emit)

    @classmethod
    def check_params(cls, params):
        mode = params.get("mode", "run")
        if float(params.get("a", 2.0)) >= float(params.get("d", 8.0)):
            raise Refusal(T("the slits overlap: the slit width must be smaller than the distance between them"),
                          T("make a smaller than d"))
        if float(params.get("L", 30.0)) <= float(params.get("w", 2.0)):
            raise Refusal(T("the screen must stand behind the plate"))
        if mode == "run":
            geo = _geometry(params)
            B.check_schedule(_schedule(params, geo))
        if mode in ("switch", "ramp", "real") and not float(params.get("s1", 0.25)):
            raise Refusal(T("a family of runs compares the shift with the static one: the flux Φ₁ must not be 0"),
                          T("choose a flux Φ₁/Φ₀ other than 0"))

    @classmethod
    def estimate_bytes(cls, params):
        geo = _geometry(params)
        g = geo.grid()
        n = g.size
        mode = params.get("mode", "run")
        runs = {"run": 5, "switch": 18, "ramp": 12, "real": 18}.get(mode, 5)
        return int(n * 16 * 12 * runs + 3e8)


def _geometry(p) -> B.Geometry:
    return B.Geometry(float(p.get("a", 2.0)), float(p.get("d", 8.0)), float(p.get("w", 2.0)), float(p.get("L", 30.0)),
                      float(p.get("sigma_x", 8.0)), float(p.get("sigma_z", 5.0)), V12.H_OF[p.get("grid", "coarse")],
                      edge=float(p.get("edge", 0.2)), lead=float(p.get("lead", B.LEAD_D)))


def _schedule(p, geo) -> S.Profile:
    return B.schedule(p.get("schedule", "switch"), float(p.get("s1", 0.25)), geo, ts_dv=float(p.get("ts_dv", 0.0)),
                      tau_dv=float(p.get("tau_dv", 1.0)))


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


READING_LABELS = {k: v["label"] for k, v in LI.READINGS.items()}
READING_SHORT = {"no_change": T("no time-dependent shift (Singleton & Vagenas; Macdougall & Singleton)"),
                 "detection": T("the flux at detection (Jing et al. 2017)"),
                 "emission": T("the flux at emission (Gao 2025; Wakamatsu 2026)"),
                 "flight_average": T("the flux averaged over the flight (Wakamatsu 2025, read literally)")}


# ======================================================================================================================
# mode "run": one experiment in time on r12's bench
# ======================================================================================================================
class RunSimulation(V12.Simulation):
    """r12's experiment with the flux on a schedule, the run without flux and the static one beside it."""
    SCHEMA = SCHEMA

    @property
    def FIXED_LIVE(self):  # noqa: N802 - r12's hook: its set-up values, fixed in this world (no live parameter)
        p = self.params
        return {"a": float(p["a"]), "d": float(p["d"]), "w": float(p["w"]), "V0": float(p["V0"]), "slit_a": True,
                "slit_b": True, "mark_deg": 0.0, "flux": 0.0}

    def __init__(self, params, seed, emit):
        p = {**R12_FIXED, **dict(params)}
        p["sigma_y"] = float(p.get("sigma_y", 3.0))
        self.sched = None
        self.geo_r01 = _geometry(p)
        self.sched = _schedule(p, self.geo_r01)
        B.check_schedule(self.sched)
        self.s1 = float(p["s1"])
        super().__init__(p, seed, emit)
        self.params = {k: v for k, v in self.params.items() if k in SCHEMA.by_id}
        self.ds = max(1, int(math.ceil(max(self.g.shape) / MAX_PX)))
        # the whole upper estimate of the flight in 30 played seconds (r12: 40): the runs end at ~0.7 of it, so a
        # recording of 34 s shows the result
        self.default_speed = self.t_end_est * self.tunit / 30.0
        self.speed_range = (self.default_speed / 100, self.default_speed * 20)
        geo = self.geo
        self.drive = self.prop.drive
        # the references, stepped with the run (C4: one end): no flux, the flux static; on the companion's grid no flux
        self.rb = B.Bench(geo, geo.h, self.dt, self.part.charge, float(p["V0"]))
        self.rb_c = B.Bench(geo, float(self.g_c.d[0]), 2 * self.dt, self.part.charge, float(p["V0"]))
        self.refs = {"none": B.Member("none", self.rb, S.constant(0.0), "none"),
                     "none_c": B.Member("none_c", self.rb_c, S.constant(0.0), "none")}
        if bool(self.params.get("static_ref", True)):
            self.refs["static"] = B.Member("static", self.rb, S.constant(self.s1), "static")
        self.near, self.x_near = self.rb.near, self.rb.x_near
        self.near_c = self.rb_c.near
        self.bins_main: dict[int, np.ndarray] = {}
        self.bins_sent = 0
        self.t_tol: dict[str, float] = {}
        self.t_done = None
        self.r01 = None
        self.n_steps = 0

    # --- r12's hooks ---------------------------------------------------------------------------------------------------
    def _geometry(self, p):
        return _geometry(p)

    def _hamiltonian(self, live, g, W) -> S.DrivenHamiltonian:
        geo = self.geo
        V = float(live["V0"]) * V12.AP.E0 * geo.plate(g, (True, True))
        A1 = S.flux_tube(2 * math.pi * np.sign(self.part.charge), (0.0, 0.0), self._tube_radius(), axes=(0, 1))
        return S.DrivenHamiltonian(S.Hamiltonian(g, V=V, W=W, q=1.0), A_terms=[(A1, self.sched)])

    def _packet(self, H, g) -> np.ndarray:
        geo = self.geo
        c = (0.0, geo.z_src)
        phi = g.gaussian(c, (0.0, V12.AP.K0), (geo.sx, geo.sz))
        s0 = float(self.sched(0.0))
        if s0:  # prepared in the flux present at t = 0: its kinetic momentum is hbar k0 along z
            A1 = H.A_terms[0][0]
            phi = phi * np.exp(1j * H.q * s0 * A1.gauge(g, c))
        return phi

    def _cost_guard(self):
        """r12 calls this right after it has built the run's operator, before the companion's and before the packet is
        put. On a server with a GPU the backend may have chosen it; the driven split operator's GPU path has not been
        run on a GPU (design §6, review R-W, W-8), so the run is rebuilt on the CPU here, and r12 then builds the
        companion on the CPU too (``force_cpu=self.prop.device == "cpu"``): the whole run in time, its references and
        its Bohm ensemble on the CPU on every server, priced at the CPU's rate."""
        if self.prop.device != "cpu":
            self.prop = S.SplitOperator(self.prop.drive, self.dt, track_absorbed=True, force_cpu=True,
                                        why=CPU_WHY)
        super()._cost_guard()

    def cost_estimate(self) -> float:
        """r12's estimate with this world's runs, all on the CPU (``_cost_guard``; the references are ``bench.Member``s,
        always on the CPU): the run and its companion (2 dt), the run without flux, the static one (when it runs) and
        the companion without flux, at r12's measured CPU rate per grid point and split step."""
        pairs = self.t_end_est / self.pair
        per_point, per_particle = V12.RATES["cpu"]
        r = (self.geo.h / self._companion_step()) ** 2
        steps = 2 + r + 2 + (2 if bool(self.params.get("static_ref", True)) else 0) + r
        return pairs * (self.g.size * steps * per_point + int(self.params["n_bohm"]) * per_particle)

    def set_live(self, values):
        raise Refusal(T("nothing in this world changes on the fly: the flux follows its schedule"),
                      T("set the schedule and start a new world"))

    def live_values(self):
        return {}

    # --- time ----------------------------------------------------------------------------------------------------------
    def _record(self, psi, J, tau):
        """After every step of the run: the references' step, the near-axis current per arrival bin."""
        self.n_steps += 1
        R = self.refs
        R["none"].step()
        if "static" in R:
            R["static"].step()
        if self.n_steps % 2 == 0:
            R["none_c"].step()
        k = int(self.prop.t / B.BIN)
        row = self.bins_main.get(k)
        if row is None:
            row = self.bins_main[k] = np.zeros(int(self.near.sum()))
        row += J[self.near] * self.dt

    def _pair(self):
        """r12's pair of steps (``V12.Simulation._pair``) with this world's guidance, images and end (C4)."""
        pr, g = self.prop, self.g
        a = self.psi
        t_a = pr.t
        b = pr.step(a, 1)
        Jb = pr.flux(b, 1, self.iL, V12.FLUX_ORDER)
        self.flux += Jb * self.dt * (g.d[0])
        self._acc_y(Jb, self.tau + self.dt)
        self._record(b, Jb, self.tau + self.dt)
        c = pr.step(b, 1)
        Jc = pr.flux(c, 1, self.iL, V12.FLUX_ORDER)
        self.flux += Jc * self.dt * (g.d[0])
        self._acc_y(Jc, self.tau + 2 * self.dt)
        self._record(c, Jc, self.tau + 2 * self.dt)
        self.psi_c = self.comp.step(self.psi_c, 1)
        self.flux_c += self.comp.flux(self.psi_c, 1, self.iL_c, V12.FLUX_ORDER) * 2 * self.dt * self.g_c.d[0]
        self._bohm(a, b, c, t_a)
        self._bohm_control(a, b, c, t_a)
        self.psi = c
        self.n_pairs += 1
        self.tau += self.pair
        if self.n_pairs % TRACK_EVERY == 0:
            self._tracks()
        if self.n_pairs % WAVE_EVERY == 0:
            self._wave()
        if self.n_pairs % SCREEN_EVERY == 0:
            self._screen()
            self._r01_progress()
            self._end_rule()

    def _screen(self):
        """r12's screen update; its 3-D image P(x, y) only every TARGET_EVERY-th time and at the end (its size)."""
        self._n_screen = getattr(self, "_n_screen", 0) + 1
        self._drop_target = not self.done and self._n_screen % TARGET_EVERY != 1
        try:
            super()._screen()
        finally:
            self._drop_target = False

    def _msg(self, meta, blobs=None):
        if meta.get("type") == "target" and getattr(self, "_drop_target", False):
            return
        super()._msg(meta, blobs)

    def _end_rule(self):
        """C4 (``run_family``): every run's time to a norm below END_TOL, then the common end 1.1 × the slowest. The
        rule of ``run_family.common_end`` re-implemented for runs stepped together, sampled every SCREEN_EVERY pairs (the
        times to END_TOL are up to 2 × SCREEN_EVERY steps late, the end with them: harmless, every leftover is checked)."""
        norms = {"run": self.prop.norm(self.psi), "comp": self.comp.norm(self.psi_c),
                 **{k: m.norm() for k, m in self.refs.items()}}
        for k, v in norms.items():
            if v < B.END_TOL and k not in self.t_tol:
                self.t_tol[k] = self.tau
        if self.t_done is None and len(self.t_tol) == len(norms):
            self.t_done = B.END_FACTOR * max(self.t_tol.values())
        if self.t_done is not None and self.tau >= self.t_done and not np.any(self.fate == 0):
            self._finish(T("every run has left the window (one common end)"))
        elif self.t_done is not None and self.tau >= self.t_done and max(norms.values()) < 1e-2 * B.END_TOL:
            self._finish(T("every run has left the window (one common end)"))

    def advance(self, t_target):
        self.t = t_target
        tau_t = t_target / self.tunit
        while not self.done and self.tau + self.pair <= tau_t + 1e-12:
            self._pair()
        if not self.done and self.tau >= self.t_end_est * 4:
            self._finish(T("time is up: the wave lingered in the window"))

    def _bohm(self, a, b, c, t_a=0.0):
        """r12's step of the ensemble with the guidance of A(t) at every stage's own time (``bohm.advance_ensemble``
        with the drive and t0; r12 passes the Hamiltonian at the interval's end)."""
        act = np.flatnonzero(self.fate == 0)
        if not len(act):
            return
        X0 = self.X[act]
        X1, nsub = bohm.advance_ensemble(self.g, (a, b, c), X0, self.pair, self.drive, xp=self.prop.xp, t0=t_a)
        self.max_sub = max(self.max_sub, int(nsub.max()))
        geo = self.geo
        z0, z1 = X0[:, 1], X1[:, 1]
        cross = (z0 < 0) & (z1 >= 0) & (self.slit[act] == 0)
        if np.any(cross):
            xc = X0[cross, 0] + (X1[cross, 0] - X0[cross, 0]) * (-z0[cross]) / (z1[cross] - z0[cross])
            self.slit[act[cross]] = np.where(xc < 0, 1, 2)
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
        back = (~hit) & (z1 < geo.z_min + V12.AP.ABS_W)
        side = (~hit) & (~back) & (np.abs(X1[:, 0]) > geo.screen_half)
        self.fate[act[back]] = 2
        self.fate[act[side]] = 3
        # the induced field's kick: the mean speed along z of the particles of each slit behind the plate, now
        vz = (X1[:, 1] - X0[:, 1]) / self.pair
        self._vz = {s: float(np.mean(vz[(self.slit[act] == s) & (z1 > 0.5 * geo.w) & ~hit]))
                    if np.any((self.slit[act] == s) & (z1 > 0.5 * geo.w) & ~hit) else None for s in (1, 2)}
        self.X[act] = X1
        if np.any(hit):
            idx = act[hit]
            self._msg({"type": "hits", "t": self.t, "count": int(len(idx))},
                      {"x": self.hit_x[idx].astype(np.float32), "slit": self.slit[idx].astype(np.int8),
                       "idx": idx.astype(np.int32), "t": self.hit_t[idx].astype(np.float32),
                       "y": self.hit_y[idx].astype(np.float32)})

    def _bohm_control(self, a, b, c, t_a=0.0):
        act = np.flatnonzero(self.fate_c == 0)
        if not len(act):
            return
        step = float(min(self.g.d))
        X0 = self.Xc[act]
        X1, _ = bohm.advance_ensemble(self.g, (a, b, c), X0, self.pair, self.drive, xp=self.prop.xp, t0=t_a,
                                      rtol=1e-5 / V12.CONTROL_TIGHT, atol=1e-6 * step / V12.CONTROL_TIGHT)
        z0, z1 = X0[:, 1], X1[:, 1]
        hit = z1 >= self.zL
        if np.any(hit):
            f = (self.zL - z0[hit]) / (z1[hit] - z0[hit])
            self.hit_c[act[hit]] = X0[hit, 0] + f * (X1[hit, 0] - X0[hit, 0])
            self.fate_c[act[hit]] = 1
        back = (~hit) & (z1 < self.geo.z_min + V12.AP.ABS_W)
        side = (~hit) & (~back) & (np.abs(X1[:, 0]) > self.geo.screen_half)
        self.fate_c[act[back]] = 2
        self.fate_c[act[side]] = 3
        self.Xc[act] = X1

    # --- what R01 measures ---------------------------------------------------------------------------------------------
    def _near_main(self):
        return self.flux[self.near] / self.g.d[0]

    def _r01_progress(self):
        """The near-axis patterns so far, and every arrival bin that is complete (the run's time is past its end):
        its weight and the shifts in it (revealed as the run's time reaches them)."""
        R = self.refs
        blobs = {"main": self._near_main().astype(np.float32),
                 "none": (R["none"].P[self.near] / self.rb.h).astype(np.float32)}
        if "static" in R:
            blobs["static"] = (R["static"].P[self.near] / self.rb.h).astype(np.float32)
        self._msg({"type": "r01_screen", "t": self.t}, blobs)
        done = int(self.prop.t / B.BIN)  # bins before this one are complete
        if done <= self.bins_sent:
            return
        rows = []
        for k in range(self.bins_sent, done):
            Jm = self.bins_main.get(k)
            Jn = R["none"].bins.get(k)
            if Jm is None or Jn is None:
                continue
            wn = float(np.sum(Jn))
            Vn, pn = B.fringes(self.x_near, Jn, self.geo.period)
            Vm, pm = B.fringes(self.x_near, Jm, self.geo.period)
            tb = (k + 0.5) * B.BIN
            li = LI.shift(self.sched, LI.bench_paths(self.geo.d, self.zL), tb, B.V0_SPEED, self.s1, t_emit=0.0) \
                if self.s1 else float("nan")
            Fm = B.shift(pm, pn, self.s1, np.sign(self.part.charge), li) if self.s1 else float("nan")
            rows.append([tb, wn, Fm, Vm / Vn if Vn > 0 else float("nan"), li,
                         *[LI.reading(n, self.sched, 0.0, tb, self.s1) if self.s1 else float("nan")
                           for n in LI.READINGS]])
        self.bins_sent = done
        if rows:
            A = np.asarray(rows, np.float64)
            self._msg({"type": "r01_bins", "t": self.t, "n": len(rows),
                       "cols": ["t_arr", "w", "F", "V_rel", "F_li", *LI.READINGS]},
                      {"rows": A.astype(np.float32).ravel()})

    def _finish(self, why):
        if self.done:
            return
        self._r01_progress()
        super()._finish(why)
        self._r01_result()

    def _r01_result(self):
        """F and V/V0 of the run against the run without flux, the companion's estimate of their error, the line
        integral and the literal readings on the run's own arrivals."""
        R, geo, s1 = self.refs, self.geo, self.s1
        sign = float(np.sign(self.part.charge))
        V0n, ph0 = B.fringes(self.x_near, R["none"].P[self.near] / self.rb.h, geo.period)
        Vm, pm = B.fringes(self.x_near, self._near_main(), geo.period)
        Vs, ps = B.fringes(self.x_near, R["static"].P[self.near] / self.rb.h, geo.period) if "static" in R \
            else (float("nan"), float("nan"))
        kk = sorted(k for k in R["none"].bins)
        Jn = np.array([R["none"].bins[k] for k in kk])
        w = np.clip(Jn.sum(axis=1), 0.0, None)
        keep = w >= B.BIN_MIN * w.max()
        t_bins = (np.asarray(kk) + 0.5) * B.BIN
        res = {"type": "r01_result", "t": self.t, "s1": s1, "V0": V0n, "V_static_rel": Vs / V0n}
        if s1:
            li = LI.pattern(self.sched, t_bins[keep], w[keep], LI.bench_paths(geo.d, self.zL), B.V0_SPEED, s1,
                             t_emit=0.0)
            lit = LI.readings_pattern(self.sched, 0.0, t_bins[keep], w[keep], s1)
            F = B.shift(pm, ph0, s1, sign, li["F_mix"])
            # the companion: the run on the companion's grid (2 dt) against the companion without flux
            xc = self.g_c.axes[0][self.near_c]
            V0c, ph0c = B.fringes(xc, R["none_c"].P[self.near_c] / self.rb_c.h, geo.period)
            Vc, pc = B.fringes(xc, self.flux_c[self.near_c] / self.g_c.d[0], geo.period)
            Fc = B.shift(pc, ph0c, s1, sign, F)
            res.update({"F": F, "V_rel": Vm / V0n, "F_err": abs(F - Fc), "V_err": abs(Vm / V0n - Vc / V0c),
                        "F_li": float(li["F_mix"]), "V_li": float(li["V_rel"]),
                        "F_static": B.shift(ps, ph0, s1, sign, 1.0) if "static" in R else None,
                        "readings": {k: {"F": float(v["F_mix"]), "V_rel": float(v["V_rel"])} for k, v in lit.items()}})
        res["t_tol"] = {k: v * self.tunit for k, v in self.t_tol.items()}
        res["leftover"] = {k: m.norm() for k, m in R.items()} | {"run": self.prop.norm(self.psi),
                                                                 "comp": self.comp.norm(self.psi_c)}
        self.r01 = res
        self._msg(res)
        self._r01_checks(res)

    def _r01_checks(self, res):
        emit, t = self._msg, self.t
        R = self.refs
        for k, m in R.items():
            lost = abs(m.norm() + m.absorbed() - 1.0)
            _check(emit, t, f"norm_{k}", T("Norm + absorbed = 1: {run}", run=RUN_LABEL[k]), lost, 0.0, "", 1e-9,
                   T("the splitting steps are unitary; the absorption is counted at every point"), ok=lost < 1e-9,
                   group=COMPUTATION)
        lo = max(res["leftover"].values())
        _check(emit, t, "leftover", T("One common end: the probability left in the window, the largest of the runs"),
               lo, None, "", B.LEFTOVER_LIMIT,
               T("every run (with the flux, without it, static, and the companions) ends at the same time, {f} × the "
                 "slowest one's time to {tol:.0e} left in the window (the engine's rule for runs that are compared); "
                 "what is left there must be below {lim:.0e}", f=B.END_FACTOR, tol=B.END_TOL, lim=B.LEFTOVER_LIMIT),
               ok=lo < B.LEFTOVER_LIMIT, group=COMPUTATION)
        Pn = R["none"].P[self.near]
        asym = float(np.max(np.abs(Pn - Pn[::-1])) / max(float(np.max(np.abs(Pn))), 1e-300))
        _check(emit, t, "symmetry_none", T("The run without flux is symmetric: P(x) = P(−x) near the axis"), asym, 0.0,
               "", 1e-8, T("the grid is symmetric in x (x = 0 is a node); tolerance: round-off; so its fringes' phase, "
                           "the zero of F, is exact"), ok=asym < 1e-8, group=COMPUTATION)
        if "F" not in res:
            return
        tolF = max(5e-3, 3 * res["F_err"])
        if res["F_static"] is not None:
            _check(emit, t, "static_ab",
                   T("The static flux shifts the fringes by Φ₁/Φ₀ of a period: F of the static run"), res["F_static"],
                   1.0, "", tolF,
                   T("the two-path model: a static flux moves the fringes by 2πΦ₁/Φ₀ (F = 1; a whole quantum: F ≡ 0, "
                     "the same pattern); the estimator's bias under the envelope and the grid's error: tolerance "
                     "{tol:.1e}", tol=tolF), ok=abs(res["F_static"] - 1.0) < tolF)
        _check(emit, t, "numerics_F", T("Grid and time step: the error of F (the companion run)"), res["F_err"], None,
               "", 2e-2, T("F of the run on the companion's grid with 2 dt, against its own run without flux; the "
                           "difference estimates F's error from above; the target is < 0.02 (the effects are 0.03–1)"),
               ok=res["F_err"] < 2e-2, group=COMPUTATION)
        _check(emit, t, "li_F", T("F against the line integral of A along the paths (first order)"), res["F"],
               res["F_li"], "", None,
               T("the line integral along r12's two paths (each point at its own time; Rai Choudhury & Mahajan 2019), "
                 "mixed over this run's arrival times; an approximation, shown for information: the difference is "
                 "this world's result (diffraction at the slits, the transit through the slits' channels, the spread "
                 "of speeds)"), info=True)
        _check(emit, t, "li_V", T("V/V₀ against the line integral's mixture of arrival times"), res["V_rel"],
               res["V_li"], "", None,
               T("the visibility relative to the run without flux: a flux that changes while the packet passes gives "
                 "its front and its back different shifts, and a screen that integrates over the arrival times sees "
                 "their mixture"), info=True)
        for k, v in res["readings"].items():
            _check(emit, t, f"reading_{k}", T("F against a literal reading: {r}", r=READING_SHORT[k]), res["F"],
                   v["F"], "", None,
                   T("{label}; mixed over this run's arrival times as the line integral; read literally for this "
                     "geometry (a hypothesis: the papers' own set-ups differ)", label=READING_LABELS[k]), info=True)

    # --- r12's checks that assume a static set-up ----------------------------------------------------------------------
    def _symmetric(self):
        return False

    def _references(self, xs):
        return {}

    def _reference_checks(self, xs, P):
        pass

    # --- messages ------------------------------------------------------------------------------------------------------
    def frame(self):
        meta, blobs = super().frame()
        s_now = float(self.sched(self.tau))
        meta["meas"] = {"s_now": _r(s_now), "vz_A": _r(getattr(self, "_vz", {}).get(1)),
                        "vz_B": _r(getattr(self, "_vz", {}).get(2))}
        meta["meas"] = {k: v for k, v in meta["meas"].items() if v is not None}
        meta["s_now"] = s_now
        return meta, blobs

    def engine_modules(self):
        return ["core.quantum.schrodinger_nd", "core.quantum.run_family", "core.quantum.particles",
                "core.quantum.transfer", "core.backend", "theories.interpretations.bohm",
                "theories.approx.ab_line_integral"]

    def header(self):
        hd, extra = super().header()
        geo, p = self.geo, self.params
        hd["title"] = TITLE
        hd["text"] = T("r12's double slit with a thin flux tube between the slits whose flux changes in time: {how}. The "
                       "run solves the Schrödinger equation with the tube's vector potential A(r, t) (its induced field "
                       "kicks the two paths along the beam in opposite directions); beside it the same experiment "
                       "without flux and with the flux static. The fringe shift F, as a fraction of the static one, and "
                       "the visibility V/V₀ come from the runs; beside them the line integral of A along the paths and "
                       "four literal readings of published formulas.", how=dict(SCHEDULES)[p["schedule"]])
        hd["mode"] = "run"
        sched = self.sched
        tk = B.first_knot(sched)
        hd["r01"] = {"schedule": p["schedule"], "s1": self.s1, "t_pass": geo.t_pass, "d_v": geo.d / B.V0_SPEED,
                     "ts": tk, "ts_dv": float(p.get("ts_dv", 0.0)), "tau_dv": float(p.get("tau_dv", 1.0)),
                     "s0": float(sched(0.0)), "s_end": float(sched(1e9)), "x_near": self.x_near.astype(float).tolist(),
                     "period": geo.period, "bin": B.BIN, "tube_radius": self._tube_radius(),
                     "readings": {k: READING_SHORT[k] for k in LI.READINGS}, "lead": geo.lead,
                     "t_end_est": self.t_end_est, "s_curve": B.profile_samples(sched, 0.0, self.t_end_est)}
        approx = [a for a in hd["approximations"]]
        hd["approximations"] = approx[:1] + APPROX_COMMON
        objs = hd["scene3d"]["objects"]
        objs.append({"id": "tube", "label": T("Flux tube between the slits (its flux follows the schedule)"),
                     "kind": "box", "center": [0.0, 0.0, 0.0],
                     "size": [max(4 * self._tube_radius(), 0.2), 1.94 * self.y_half, max(4 * self._tube_radius(), 0.2)],
                     "color": "#5ab0ff", "opacity": 0.5, "visible": True})
        hd["measurables"] = [
            {"id": "s_now", "label": T("Flux now Φ/Φ₀"), "unit": ""},
            {"id": "vz_A", "label": T("Mean speed along z of the Bohm particles from slit A behind the plate"),
             "unit": T("λ per unit of time")},
            {"id": "vz_B", "label": T("Mean speed along z of the Bohm particles from slit B behind the plate"),
             "unit": T("λ per unit of time")},
        ]
        return hd, extra


RUN_LABEL = {"none": T("the run without flux"), "static": T("the run with the flux static"),
             "none_c": T("the companion without flux"), "run": T("the run")}


# ======================================================================================================================
# modes "switch" and "ramp": a family of runs, an axis screen over the switch time or the ramp's duration
# ======================================================================================================================
FAMILY_MEASURABLES = [
    {"id": "ts_dv", "label": T("Switch time after the passage"), "unit": DV},
    {"id": "tau_dv", "label": T("Ramp duration τ"), "unit": DV},
    {"id": "F", "label": T("Fringe shift F (a fraction of the static one)"), "unit": "", "sigma": "F_err",
     "ref": "F_li", "ref_label": T("line integral")},
    {"id": "F_err", "label": T("Error of F (the companion run)"), "unit": ""},
    {"id": "F_li", "label": T("F by the line integral along the paths"), "unit": ""},
    {"id": "V", "label": T("Visibility relative to no flux V/V₀"), "unit": "", "sigma": "V_err", "ref": "V_li",
     "ref_label": T("line integral")},
    {"id": "V_err", "label": T("Error of V/V₀ (the companion run)"), "unit": ""},
    {"id": "V_li", "label": T("V/V₀ by the line integral's mixture of arrival times"), "unit": ""},
    {"id": "dF", "label": T("F minus the line integral's"), "unit": ""},
    {"id": "F_no_change", "label": T("F: no time-dependent shift (literal)"), "unit": ""},
    {"id": "F_detection", "label": T("F: the flux at detection (literal)"), "unit": ""},
    {"id": "F_emission", "label": T("F: the flux at emission (literal)"), "unit": ""},
    {"id": "F_flight_average", "label": T("F: the flux averaged over the flight (literal)"), "unit": ""},
]


class FamilySimulation(BaseSimulation):
    """A family of runs (``bench.Family``) on an axis: each position is one switched (or ramped) run, the run without
    flux and the static one are drawn at every position. Everything is computed when the world is built; the frames
    reveal one position at a time (an axis screen, RULES §10)."""
    default_speed = 1.0
    speed_range = (1e-30, 1e30)

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.params = p = dict(params)
        self.mode = p.get("mode", "switch")
        from lfphys.core.quantum import particles
        self.part = particles.make("electron", "lambda", float(p.get("lam_pm", 100.0)) * 1e-12)
        self.tunit = V12.AP.time_unit(self.part.mass, self.part.lam)
        self.geo = geo = _geometry(p)
        self.s1 = float(p.get("s1", 0.25))
        quick = p.get("family", "full") == "quick"
        if self.mode == "ramp":
            self.values = list(B.QUICK_RAMPS_DV if quick else B.RAMPS_DV)
            specs = [(f"r{x:g}", B.schedule("ramp", self.s1, geo, tau_dv=x), f"{x:g}") for x in self.values]
            comp = tuple(f"{x:g}" for x in B.COMP_RAMPS_DV)
            # the positions: the ramps' durations in world seconds
            self.positions = [x * geo.d / B.V0_SPEED * self.tunit for x in self.values]
        else:
            self.values = list(B.QUICK_SWITCHES_DV if quick else B.SWITCHES_DV)
            specs = [(f"s{x:+g}", B.schedule("switch", self.s1, geo, ts_dv=x), f"{x:g}") for x in self.values]
            comp = tuple(f"{x:g}" for x in (B.QUICK_COMP_DV if quick else B.COMP_SWITCHES_DV))
            # the positions: the switch moments after the preparation, in world seconds (increasing, all > 0)
            self.positions = [(geo.t_pass + x * geo.d / B.V0_SPEED) * self.tunit for x in self.values]
        self.names = [s[0] for s in specs]
        self.fam = B.Family(geo, self.s1, specs, comp_keys=comp, charge_sign=self.part.charge,
                            V0=float(p.get("V0", 4.0)))
        self.fam.run()
        self.res = self.fam.analyse()
        self.curves = self._curves() if self.mode == "switch" else None
        self.k = -1

    def _curves(self):
        """The line integral's and the literal readings' F(t_s), V/V0(t_s) on a fine grid of switch times, mixed over
        the run without flux's arrivals (closed form)."""
        geo, s1 = self.geo, self.s1
        tb, w = self.res["t_bins"], self.res["w"]
        paths = LI.bench_paths(geo.d, self.fam.main.zL)
        out = {"ts_dv": B.CURVE_DV.astype(float), "F_li": [], "V_li": [], **{f"F_{k}": [] for k in LI.READINGS}}
        for x in B.CURVE_DV:
            p = B.schedule("switch", s1, geo, ts_dv=float(x))
            li = LI.pattern(p, tb, w, paths, B.V0_SPEED, s1, t_emit=0.0)
            out["F_li"].append(li["F_mix"])
            out["V_li"].append(li["V_rel"])
            for k, v in LI.readings_pattern(p, 0.0, tb, w, s1).items():
                out[f"F_{k}"].append(v["F_mix"])
        out = {k: np.asarray(v, float) for k, v in out.items()}
        out["F_li"] = B.continuous_branch(out["F_li"], s1, start=1.0)  # one branch along t_s (F is modulo 1/s1)
        return out

    def axis_values(self) -> list[float]:
        return [float(x) for x in self.positions]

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
        if k < 0:
            return {}
        rec = self.res["members"][self.names[k]]
        rd = rec["readings"]
        key = "tau_dv" if self.mode == "ramp" else "ts_dv"
        out = {key: _r(self.values[k], 9), "F": _r(rec["F"], 6), "F_li": _r(rec["F_li"], 6),
               "F_err": _r(self.res["F_err"], 3), "V": _r(rec["V_rel"], 6), "V_li": _r(rec["V_li"], 6),
               "V_err": _r(self.res["V_err"], 3), "dF": _r(rec["F"] - rec["F_li"], 4),
               **{f"F_{n}": _r(v["F"], 6) for n, v in rd.items()}}
        return {kk: v for kk, v in out.items() if v is not None}

    def frame(self):
        return {"k": self.k, "meas": self._meas(self.k)}, {}

    def next_event_time(self):
        return None

    def engine_modules(self):
        return ["core.quantum.schrodinger_nd", "core.quantum.run_family", "core.quantum.particles",
                "theories.approx.ab_line_integral"]

    def header(self):
        geo, p, res = self.geo, self.params, self.res
        ramp = self.mode == "ramp"
        what = T("{n:d} runs with linear ramps of the flux from 0 to Φ₁ = {s:g} Φ₀ centred on the passage",
                 n=len(self.values), s=self.s1) if ramp else \
            T("{n:d} runs with the flux switched on from 0 to Φ₁ = {s:g} Φ₀ at times about the passage",
              n=len(self.values), s=self.s1)
        hd = {
            "title": T("The ramp durations: a family of runs") if ramp else T("The switch times: a family of runs"),
            "text": T("{what}, the run without flux and the run with the flux static, on r12's bench (a = {a:g} λ, "
                      "d = {d:g} λ, w = {w:g} λ, L = {L:g} λ, σz = {sz:g} λ), all run to one end. For each: the fringe "
                      "shift F as a fraction of the static one and the visibility V/V₀, against the line integral of A "
                      "along the paths and four literal readings of published formulas.", what=what, a=geo.a, d=geo.d,
                      w=geo.w, L=geo.L, sz=geo.sz),
            "mode": self.mode, "actions": [], "units": {"t": T("s")},
            "approximations": APPROX_COMMON,
            "measurables": [m for m in FAMILY_MEASURABLES if m["id"] != ("ts_dv" if ramp else "tau_dv")],
            "family": {"s1": self.s1, "values": [float(x) for x in self.values], "names": self.names,
                       "t_pass": geo.t_pass, "d_v": geo.d / B.V0_SPEED, "period": geo.period, "bin": B.BIN,
                       "geometry": {"a": geo.a, "d": geo.d, "w": geo.w, "L": geo.L, "sigma_z": geo.sz,
                                    "sigma_x": geo.sx, "lead": geo.lead, "z_src": geo.z_src, "h": geo.h},
                       "comp": [n for n in self.names if (n + "_c") in self.fam.runs],
                       "readings": {k: READING_SHORT[k] for k in LI.READINGS}, "t_end": self.fam.end["t_end"]},
        }
        return hd, {}

    def after_header(self):
        self._emit_family()
        self._family_checks()

    def _emit_family(self):
        res = self.res
        M = [res["members"][n] for n in self.names]
        st = res["members"]["static"]
        nb, nx = len(res["t_bins"]), len(res["x_near"])
        meta = {"type": "family", "t": 0.0, "n": len(M), "nb": nb, "nx": nx,
                "F": [_r(m["F"], 7) for m in M], "V": [_r(m["V_rel"], 7) for m in M],
                "F_li": [_r(m["F_li"], 7) for m in M], "V_li": [_r(m["V_li"], 7) for m in M],
                "F_static": _r(st["F"], 7), "V_static": _r(st["V_rel"], 7), "V0": _r(res["V0"], 7),
                "F_err": _r(res["F_err"], 3), "V_err": _r(res["V_err"], 3),
                "readings": {k: [_r(m["readings"][k]["F"], 7) for m in M] for k in LI.READINGS},
                "comp": {n: {"F": _r(res["members"][n]["F_comp"], 7), "V": _r(res["members"][n]["V_rel_comp"], 7)}
                         for n in self.names if "F_comp" in res["members"][n]}}
        blobs = {"x": res["x_near"].astype(np.float32), "t_bins": res["t_bins"].astype(np.float32),
                 "w": res["w"].astype(np.float32),
                 "P": np.stack([m["P_near"] for m in M]).astype(np.float32).ravel(),
                 "P_none": res["P_none"].astype(np.float32), "P_static": st["P_near"].astype(np.float32),
                 "F_bins": np.stack([m["F_bins"] for m in M]).astype(np.float32).ravel(),
                 "V_bins": np.stack([m["V_bins"] for m in M]).astype(np.float32).ravel(),
                 "F_li_bins": np.stack([m["F_li_bins"] for m in M]).astype(np.float32).ravel()}
        if self.curves is not None:
            meta["curve_keys"] = [k for k in self.curves if k != "ts_dv"]
            blobs["curve_ts"] = self.curves["ts_dv"].astype(np.float32)
            for k in meta["curve_keys"]:
                blobs["c_" + k] = self.curves[k].astype(np.float32)
        self.emit(meta, blobs)

    def _family_checks(self):
        emit, t, fam, res = self.emit, 0.0, self.fam, self.res
        worst = max(abs(r.norm() + r.absorbed() - 1.0) for r in fam.runs.values())
        _check(emit, t, "norm", T("Norm + absorbed = 1, the worst run of the family"), worst, 0.0, "", 1e-9,
               T("the splitting steps are unitary; the absorption is counted at every point; {n:d} runs",
                 n=len(fam.runs)), ok=worst < 1e-9, group=COMPUTATION)
        lo = max(i["leftover"] for i in fam.end["runs"])
        bad = [i["name"] for i in fam.leftover if not i["ok"]]
        _check(emit, t, "leftover", T("One common end: the probability left in the window, the largest of the runs"),
               lo, None, "", B.LEFTOVER_LIMIT,
               T("every run ends at {te:.4g} time units, {f} × the slowest one's time to {tol:.0e} left in the window "
                 "(the engine's rule for runs that are compared, core.quantum.run_family); what is left must be below "
                 "{lim:.0e}", te=fam.end["t_end"], f=B.END_FACTOR, tol=B.END_TOL, lim=B.LEFTOVER_LIMIT),
               ok=not bad, group=COMPUTATION)
        Pn = res["P_none"]
        asym = float(np.max(np.abs(Pn - Pn[::-1])) / max(float(np.max(np.abs(Pn))), 1e-300))
        _check(emit, t, "symmetry_none", T("The run without flux is symmetric: P(x) = P(−x) near the axis"), asym, 0.0,
               "", 1e-8, T("the grid is symmetric in x (x = 0 is a node); tolerance: round-off; so its fringes' phase, "
                           "the zero of F, is exact"), ok=asym < 1e-8, group=COMPUTATION)
        st = res["members"]["static"]
        tolF = max(5e-3, 3 * res["F_err"])
        _check(emit, t, "static_ab", T("The static flux shifts the fringes by Φ₁/Φ₀ of a period: F of the static run"),
               st["F"], 1.0, "", tolF,
               T("the two-path model: a static flux moves the fringes by 2πΦ₁/Φ₀ (F = 1; a whole quantum: F ≡ 0, the "
                 "same pattern); the estimator's bias under the envelope and the grid's error: tolerance {tol:.1e}",
                 tol=tolF), ok=abs(st["F"] - 1.0) < tolF)
        _check(emit, t, "numerics_F", T("Grid and time step: the error of F (the companion runs)"), res["F_err"], None,
               "", 2e-2, T("the runs {which} again on the companion's grid with 2 dt, each against the companion without "
                           "flux; the largest difference of F estimates its error from above for every run of the "
                           "family; the target is < 0.02 (the effects are 0.03–1)",
                           which=join([n for n in self.names if (n + "_c") in fam.runs])),
               ok=res["F_err"] < 2e-2, group=COMPUTATION)
        _check(emit, t, "numerics_V", T("Grid and time step: the error of V/V₀ (the companion runs)"), res["V_err"],
               None, "", 2e-2, T("as for F"), ok=res["V_err"] < 2e-2, group=COMPUTATION)
        M = [res["members"][n] for n in self.names]
        dev = max(abs(m["F"] - m["F_li"]) for m in M)
        _check(emit, t, "li_F", T("F against the line integral, the largest difference over the family"), dev, None,
               "", None, T("the line integral along r12's two paths, mixed over the arrival times of the run without "
                           "flux; an approximation, shown for information: the difference is this world's result"),
               info=True)
        for k in LI.READINGS:
            dk = max(abs(m["F"] - m["readings"][k]["F"]) for m in M)
            _check(emit, t, f"reading_{k}", T("F against a literal reading, the largest difference: {r}",
                                              r=READING_SHORT[k]), dk, None, "", None,
                   T("{label}; read literally for this geometry and mixed over the arrival times as the line integral "
                     "(a hypothesis: the papers' own set-ups differ)", label=READING_LABELS[k]), info=True)


# ======================================================================================================================
# mode "real": real interferometers by the line integral (closed form), beside the scaled family
# ======================================================================================================================
REAL_MEASURABLES = [
    {"id": "lg_ratio", "label": T("log₁₀ of the switch's rise ÷ d/2v"), "unit": ""},
    {"id": "half_fs", "label": T("d/2v, the time over which the flux acts"), "unit": T("fs")},
    {"id": "tp_ns", "label": T("Passage after the emission t_p"), "unit": T("ns")},
    {"id": "td_ns", "label": T("Detection after the emission t_d"), "unit": T("ns")},
    {"id": "gap_detection", "label": T("Largest difference of F: line integral − flux at detection"), "unit": ""},
    {"id": "gap_emission", "label": T("Largest difference of F: line integral − flux at emission"), "unit": ""},
    {"id": "gap_flight_average", "label": T("Largest difference of F: line integral − flux averaged over the flight"),
     "unit": ""},
    {"id": "gap_no_change", "label": T("Largest difference of F: line integral − no time-dependent shift"), "unit": ""},
]


class RealSimulation(FamilySimulation):
    """The line integral and the literal readings for real interferometers at their own scale (closed form, marked as
    the approximation), on an axis over the 12 set-ups and switches ordered by the switch's rise over d/2v, and beside
    it the scaled computation's family of switch times (``FamilySimulation`` with mode "switch")."""

    def __init__(self, params, seed, emit):
        q = dict(params)
        q["mode"] = "switch"
        super().__init__(q, seed, emit)
        self.mode = "real"
        self.params["mode"] = "real"
        self.combos = real_combos()
        self.real_positions = [float(math.log10(r)) for r, *_ in self.combos]

    def axis_values(self) -> list[float]:
        return list(self.real_positions)

    def advance(self, t_target):
        self.t = float(t_target)
        k = -1
        for i, z in enumerate(self.real_positions):
            if z <= self.t + 1e-12 * max(1.0, abs(self.t)):
                k = i
        self.k = k

    def frame(self):
        k = self.k
        meas = {}
        if k >= 0:
            ratio, sid, sw, c = self.combos[k]
            st = c["setup"]
            meas = {"lg_ratio": _r(math.log10(ratio), 9), "half_fs": _r(st["half"] * 1e15, 4),
                    "tp_ns": _r(st["t_p"] * 1e9, 4), "td_ns": _r(st["t_d"] * 1e9, 4)}
            for n in LI.READINGS:  # over the dense delays with the readings' corners (bench.real_curves; W-1)
                meas[f"gap_{n}"] = _r(c["gaps"][n], 4)
        return {"k": k, "meas": meas}, {}

    def header(self):
        hd, extra = super().header()
        hd["title"] = T("Real interferometers: the line integral at their scale")
        hd["text"] = T("Six electron interferometers (their energy, the paths' separation d at the flux, the distances "
                       "from the source to the flux and on to the detector, from the design's table; estimates marked) "
                       "and two switches of the flux: F against the delay of the switch after the emission, by the "
                       "line integral of A along the paths (an approximation: the Schrödinger equation cannot be "
                       "solved at d of 10⁴–10⁷ λ) and by the four literal readings. Beside it the scaled computation: "
                       "the family of switch times on r12's bench, where the equation is solved and the line integral "
                       "is compared with it.")
        hd["mode"] = "real"
        hd["measurables"] = REAL_MEASURABLES + [m for m in FAMILY_MEASURABLES if m["id"] in ("F", "F_err", "F_li", "V",
                                                                                              "V_err", "V_li")]
        hd["approximations"] = [T("the real interferometers by the line integral of A along the two paths from the "
                                  "source past the flux at ±d/2 to the detector (straight pieces, first order) and the "
                                  "four literal readings: closed forms, not the Schrödinger equation; the set-ups' "
                                  "energies, separations and distances partly estimated (the design's table, D-R01's "
                                  "r01_scales.py; each set-up's label names what is estimated)"),
                                T("the switch a linear ramp of its rise from 0 to the whole flux, which then stays on (a "
                                  "real coil follows its L/R and its driver)"),
                                T("the photoconductive switch's 3 ps is the length of a current pulse guided through a "
                                  "coplanar waveguide (Wang et al. 2008), not the rise of an enclosed flux: taken here "
                                  "as the edge of a flux that stays on, the fastest change known for such a current"),
                                T("the electron's speed relativistic (the line integral is kinematic); one speed, no "
                                  "energy spread")] + APPROX_COMMON
        hd["real"] = {"combos": [{"id": sid, "switch": sw, "label": c["setup"]["label"],
                                  "switch_label": B.REAL_SWITCHES[sw][0], "rise": c["rise"], "ratio": r,
                                  "E_eV": c["setup"]["E_eV"], "d": c["setup"]["d"], "t_p": c["setup"]["t_p"],
                                  "t_d": c["setup"]["t_d"], "half": c["setup"]["half"],
                                  "segments": [[a, b, kind, ev] for a, b, kind, ev in c["segments"]],
                                  "gaps": c["gaps"], "gap_at": c["gap_at"]}
                                 for r, sid, sw, c in self.combos],
                      "readings": {k: READING_SHORT[k] for k in LI.READINGS}}
        return hd, extra

    def after_header(self):
        super().after_header()
        n = len(self.combos)
        off = np.cumsum([0] + [len(c["delays"]) for *_, c in self.combos])
        blobs = {"delays": np.concatenate([c["delays"] for *_, c in self.combos]).astype(np.float64),
                 "li": np.concatenate([c["li"] for *_, c in self.combos]).astype(np.float32)}
        for k in LI.READINGS:
            blobs["r_" + k] = np.concatenate([c["readings"][k] for *_, c in self.combos]).astype(np.float32)
        self.emit({"type": "real", "t": 0.0, "n": n, "off": [int(x) for x in off], "keys": list(LI.READINGS)}, blobs)
        # the curves drawn against the line integral's exact closed form at every drawn delay of every set-up (W-5)
        worst, nd = 0.0, 0
        for _r_, _sid, _sw, c in self.combos:
            cl = np.array([B.li_closed(c["setup"], c["rise"], t0) for t0 in c["delays"]])
            worst = max(worst, float(np.max(np.abs(cl - c["li"]))))
            nd += len(cl)
        _check(self.emit, 0.0, "real_closed", T("Line integral at a real scale: the curves drawn against the closed form"),
               worst, 0.0, "", 1e-6,
               T("the engine's quadrature (in the angle about the flux) at all {n:d} delays drawn for the 12 set-ups and "
                 "switches, against the exact integral by parts on each straight piece of the two paths (source → flux "
                 "at ±d/2 → detector; the flux a linear ramp, taken from the emission on): the largest difference of F; "
                 "tolerance 10⁻⁶", n=nd), ok=worst < 1e-6, group=COMPARISON)


def real_combos() -> list[tuple]:
    """The 12 set-up–switch pairs with their curves (``bench.real_curves``), ordered by the switch's rise over d/2v (the
    axis): [(ratio, set-up id, switch id, curves)]."""
    combos = []
    for sid, *_ in B.REAL_SETUPS:
        for sw in B.REAL_SWITCHES:
            c = B.real_curves(sid, sw)
            combos.append((c["rise"] / c["setup"]["half"], sid, sw, c))
    combos.sort(key=lambda x: x[0])
    return combos


# ======================================================================================================================
# the screens and the registry
# ======================================================================================================================
#: the Watch recordings' captions; their numbers are the recordings' (tests/test_r01_ab_switch_2d.py checks them)
CAPTIONS_QUANTUM = [
    {"at": 0, "hold": 4,
     "text": T("An electron's packet flies to two slits; between them, inside the plate, a thin tube of magnetic flux. "
               "The flux is 0 now: a whole flux quantum will be switched on as the packet's centre crosses the slits.")},
    {"at": 6.8, "hold": 3,
     "text": T("The switch: the wave does not change at that moment, but the induced field kicks the two paths along "
               "the beam in opposite directions, and from now on the tube's vector potential acts on it.")},
    {"at": 26, "hold": 4,
     "text": T("On the screen: a static whole quantum changes nothing (F = {fs:.2f}); the switched one moves the fringes "
               "by F = {f:.2f} of a period and leaves V/V₀ = {v:.2f} of their contrast — the line integral of A along the "
               "paths gives {fl:.2f} and {vl:.2f}.", fs=0.0, f=0.52, v=0.14, fl=0.56, vl=0.12)},
    {"at": 30, "hold": 4,
     "text": T("Sorted by arrival time the fringes stay sharp and drift through most of a period: the front of the "
               "packet saw less of the flux than its back. A mixture of shifted patterns, not a loss of coherence.")},
]
CAPTIONS_AFTER = [
    {"at": 0, "hold": 3,
     "text": T("A quarter of a flux quantum switched on {n:g} d/v after the packet's centre has crossed the slits.", n=3)},
    {"at": 26, "hold": 4,
     "text": T("The fringes hardly move: F = {f:.3f} of the static shift (line integral {fl:.3f}); V/V₀ = {v:.3f}. Only "
               "the part of the paths' winding round the tube still to come counts.", f=0.014, fl=0.015, v=1.0)},
]
CAPTIONS_BEFORE = [
    {"at": 0, "hold": 3,
     "text": T("A quarter of a flux quantum switched on {n:g} d/v before the packet's centre reaches the slits.", n=3)},
    {"at": 26, "hold": 4,
     "text": T("Almost the static shift: F = {f:.3f} (line integral {fl:.3f}); what is missing is the part of the "
               "paths' winding round the tube made before the switch, about d/(2πD) for the packet's distance D then.",
               f=0.941, fl=0.945)},
]

_SZ = {"id": "packet", "label": T("Packet length σz"), "values": ["10", "5", "2.5"],
       "labels": [T("{x:g} λ", x=10), T("{x:g} λ", x=5), T("{x:g} λ", x=2.5)],
       "sets": {"sigma_z": [10.0, 5.0, 2.5]}, "default": "5"}
_S1 = {"id": "flux_q", "label": T("Flux after the switch"), "values": ["0.25", "1"],
       "labels": [T("Φ₀/4"), T("Φ₀, a whole quantum")], "sets": {"s1": [0.25, 1.0]}, "default": "0.25"}
_D = {"id": "slits", "label": T("Scaled computation: d"), "values": ["4", "8"],
      "labels": [T("{x:g} λ", x=4), T("{x:g} λ", x=8)], "sets": {"d": [4.0, 8.0]}, "default": "8"}
SCREENS = [
    {"id": "watch", "kind": "watch", "recording": "quantum_switched", "more": ["after", "before"]},
    {"id": "switch", "kind": "explore", "label": T("Switch time"), "preset": "switch_family", "fixed": {},
     "controls": [_SZ, _S1], "time": "axis",
     "axis": {"label": T("Switch time after the passage"), "unit": T("d/v"), "measurable": "ts_dv"},
     "stop": {"frames": "all"}, "overlays": ["readings", "bins"], "traces": 0, "readouts": ["F", "V", "dF"]},
    {"id": "ramp", "kind": "explore", "label": T("Ramp"), "preset": "ramp_family", "fixed": {},
     "controls": [_S1], "time": "axis",
     "axis": {"label": T("Ramp duration τ"), "unit": T("d/v"), "measurable": "tau_dv"},
     "stop": {"frames": "all"}, "overlays": ["readings", "bins"], "traces": 0, "readouts": ["F", "V", "dF"]},
    {"id": "real", "kind": "explore", "label": T("Real interferometers"), "preset": "real", "fixed": {},
     "controls": [_D], "time": "axis",
     "axis": {"label": T("log₁₀ of the switch's rise ÷ d/2v"), "measurable": "lg_ratio"},
     "stop": {"frames": "all"}, "overlays": ["readings"], "traces": 0,
     "readouts": ["half_fs", "tp_ns", "gap_detection", "gap_emission"]},
]

VIZ = {
    "id": "r01_ab_switch_2d",
    "title": TITLE,
    "summary": T("A thin flux tube between two slits is switched on, switched off or ramped while an electron's packet "
                 "is in flight; the exact time-dependent Schrödinger equation gives the fringe shift and the visibility, "
                 "beside the line integral of A along the paths and four literal readings of published formulas; real "
                 "interferometers by the line integral at their scale."),
    "purpose": T("To compute the observable that the published formulas disagree on, for this geometry: the fringe "
                 "shift of a flux switched during the flight. The computation agrees with the first-order line "
                 "integral; four literal readings are excluded here. A hypothesis until it is reproduced."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "research",
    "section": "quantum",
    "ui": "full",
    "teaser": T("Switch the flux as the packet passes: in this world's runs (a hypothesis until reproduced) the "
                "fringes move by about half the static shift and lose contrast, as the line integral along the paths "
                "says."),
    "question": QUESTION,
    "prior_art": [
        {"ref": "Singleton & Vagenas, Phys. Lett. B 723, 241 (2013)", "url": "https://arxiv.org/abs/1305.1498"},
        {"ref": "Macdougall & Singleton, J. Math. Phys. 55, 042101 (2014)", "url": "https://arxiv.org/abs/1312.1405"},
        {"ref": "Macdougall, Singleton & Vagenas, Phys. Lett. A 379, 1689 (2015)",
         "url": "https://arxiv.org/abs/1505.01510"},
        {"ref": "Jing et al., Phys. Lett. B 774, 87 (2017)", "url": "https://doi.org/10.1016/j.physletb.2017.09.041"},
        {"ref": "Rai Choudhury & Mahajan, Phys. Lett. A 383, 2467 (2019)", "url": "https://arxiv.org/abs/1903.04138"},
        {"ref": "Wakamatsu, Ann. Phys. 477, 169984 (2025)", "url": "https://arxiv.org/abs/2406.18046"},
        {"ref": "Wakamatsu, arXiv:2511.07775 (2025)", "url": "https://arxiv.org/abs/2511.07775"},
        {"ref": "Wakamatsu, arXiv:2612.07025 (2026)", "url": "https://arxiv.org/abs/2612.07025"},
        {"ref": "Gao, Found. Phys. 55, 85 (2025)", "url": "https://arxiv.org/abs/2601.17659"},
        {"ref": "Chirkov & Ageev, arXiv:quant-ph/0201133", "url": "https://arxiv.org/abs/quant-ph/0201133"},
        {"ref": "Möllenstedt & Lenz, J. Phys. Soc. Jpn. 17 Suppl. B-II, 183 (1962)",
         "url": "https://www.jps.or.jp/books/jpsjs/17BII/jpsj.17sbII.183.pdf"},
        {"ref": "Caprez, Barwick & Batelaan, Phys. Rev. Lett. 99, 210401 (2007)",
         "url": "https://arxiv.org/abs/0708.2428"},
        {"ref": "Pawliszak, Tekielak & Zgirski, arXiv:1406.5901", "url": "https://arxiv.org/abs/1406.5901"},
    ],
    "status": "hypothesis",
    "related": ["u32_double_slit"],  # mutual: u32_double_slit names this world (the integrator adds it beside "R01")
    "recordings": [
        {"id": "quantum_switched", "preset": "quantum_switched", "seconds": 34, "fps": 10, "speed": None, "seed": 1,
         "script": [], "poster": 12, "captions": CAPTIONS_QUANTUM, "quantize": QUANTIZE},
        {"id": "after", "preset": "after", "seconds": 34, "fps": 10, "speed": None, "seed": 1, "script": [],
         "poster": 18, "captions": CAPTIONS_AFTER, "quantize": QUANTIZE},
        {"id": "before", "preset": "before", "seconds": 34, "fps": 10, "speed": None, "seed": 1, "script": [],
         "poster": 18, "captions": CAPTIONS_BEFORE, "quantize": QUANTIZE},
    ],
    "screens": SCREENS,
}
