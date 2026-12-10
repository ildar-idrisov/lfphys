# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""R14: the light-second circuit — where the lamp's energy comes from (research; EX3 electricity design
``lfphys/sources/explore_EX3_electricity_2026-11-29_design.md`` §5, as corrected by the engine steps E-W, E-F, E-T;
README.md of this folder has the model in full).

The owner's set-up (2026-11-29): a very long circuit, the source below, the lamp above, the wires running far to the
left and right. Three set-ups (parameter ``stage``), each computed by the engine (``engine/bench.py`` arranges it):

* ``history``: the lamp's current from 1 ns to 10⁴ s (8 times per decade) by the thin-wire solution of the two wires
  (``theories.approx.thin_wires``: the antenna and the line modes; infinite wires up to 1 s, the finite light-second
  loop after), the line theory of the same loop (``theories.approx.tline``) and Kirchhoff's lumped laws
  (``theories.approx.circuits``) beside it; the frames are the times (an axis screen, EX3 F-L1).
* ``field``: the first 53 ns by Maxwell's equations on a grid (``core.em.fdtd``, thin wires and lumped elements): the
  Poynting vector in the plane of the wires, the currents along the wires, the lamp's current, with the thin-wire
  solution of the same bench beside it (Watch).
* ``lenz``: Lenz's miniature of 2025 by the line theory, against the paper's recursion and its measured levels.
"""

from __future__ import annotations

import math

import numpy as np
from lfviz.errors import Refusal
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from lfphys.i18n import T

from .engine import bench as B

C0 = B.C0
ETA0 = B.ETA0
#: the field run's frames: the Poynting map's colour range, log₁₀ of |S| in W/m² for a 12 V source (a display range,
#: the same for every frame; values outside are drawn at its ends) and the arrows' spacing in cells
S_LOG = (-5.0, 1.0)
ARROW_EVERY = 4
#: the field run's samples (the plot's points): every 0.1 m/c (0.334 ns)
FIELD_SAMPLE = 0.1
#: the field run's hand-over check: the grid's lamp current against the thin wires' from 4 m/c (13.3 ns) on
HANDOVER_FROM = 4.0
HANDOVER_TOL = 5e-3
#: Poynting's theorem on the box round the lamp: |energy in − lamp's − field's| ÷ energy in (the grid's exact sums)
BOX_TOL = 1e-9
#: the lamp's current before the light's time across the gap, ÷ the line theory's: the thin wires (causal: the
#: inversion's error near the front only, measured 2.7e-9) and the grid (the Yee stencil's precursor, measured 3.7e-5;
#: review EX3-lines W2)
CAUSAL_TOL = 1e-7
PRECURSOR_TOL = 1e-3
#: Lenz's samples: every nanosecond, half-way between whole nanoseconds (no sample on a reflection's corner)
LENZ_DT = 1e-9
LENZ_END = 880e-9
#: Lenz's measurements (arXiv:2501.03896): «from 0 to 1.5 V», then «to approximately 2.5 V» (150 Ω)
LENZ_MEASURED = {"first": 1.5, "final": 2.5}

WIRE_LABELS = {"copper": T("copper"), "lossless": T("lossless (zero resistance)")}
LOAD_LABELS = {"lamp": T("the 12 V 5 W lamp (cold at the start)"), "hot": T("28.8 Ω (the lamp's hot resistance)"),
               "matched": T("2Z₀ (Abbott's matched load)"), "tenth": T("0.2Z₀ (Abbott's second case)")}

SCHEMA = Schema([
    Param("stage", T("Set-up"), "select", "history",
          options=[("history", T("the whole history: thin wires, line theory, Kirchhoff (1 ns – 10⁴ s)")),
                   ("field", T("the first 53 ns: Maxwell's equations on a grid")),
                   ("lenz", T("Lenz's coaxial miniature (2025)"))]),
    Param("wires", T("Wires"), "select", "copper", options=[(k, v) for k, v in WIRE_LABELS.items()],
          show_if={"stage": ["history"]}),
    Param("load", T("Load"), "select", "lamp", options=[(k, v) for k, v in LOAD_LABELS.items()],
          show_if={"stage": ["history", "field"]}),
    Param("gap_m", T("Distance between the wires"), "float", 1.0, unit=T("m"), min=0.2, max=5.0,
          show_if={"stage": ["history"]}),
    Param("radius_mm", T("Wire radius"), "float", 1.0, unit=T("mm"), min=0.1, max=20.0,
          show_if={"stage": ["history", "field"]}),
    Param("volts", T("Source EMF"), "float", 12.0, unit=T("V"), min=0.1, max=1000.0,
          show_if={"stage": ["history", "field"]}),
    Param("r_source", T("Source's internal resistance"), "float", 0.0, unit=T("Ω"), min=0.0, max=1000.0,
          show_if={"stage": ["history", "field"]}),
    Param("t_end", T("History's last time"), "float", 1e4, unit=T("s"), min=1e-7, max=1e4, log=True,
          show_if={"stage": ["history"]}),
    Param("field_ns", T("Length of the field run"), "float", 53.4, unit=T("ns"), min=3.4, max=53.4,
          show_if={"stage": ["field"]}),
    Param("lenz_load", T("Lenz's load resistor"), "select", "150",
          options=[("150", T("150 Ω")), ("30", T("30 Ω"))], show_if={"stage": ["lenz"]}),
], presets={
    "copper": {"label": T("The light-second circuit: copper wires and a 12 V 5 W lamp"),
               "params": {"stage": "history", "wires": "copper", "load": "lamp"}},
    "lossless": {"label": T("The light-second circuit: lossless wires and the lamp"),
                 "params": {"stage": "history", "wires": "lossless", "load": "lamp"}},
    "abbott_matched": {"label": T("Abbott's matched load, R = 2Z₀, lossless wires"),
                       "params": {"stage": "history", "wires": "lossless", "load": "matched"}},
    "abbott_tenth": {"label": T("Abbott's second case, R = 0.2Z₀, lossless wires"),
                     "params": {"stage": "history", "wires": "lossless", "load": "tenth"}},
    "field": {"label": T("The first 53 ns: the field crosses the gap"),
              "params": {"stage": "field", "load": "lamp"}},
    "lenz150": {"label": T("Lenz's miniature, 150 Ω"), "params": {"stage": "lenz", "lenz_load": "150"}},
    "lenz30": {"label": T("Lenz's miniature, 30 Ω"), "params": {"stage": "lenz", "lenz_load": "30"}},
})

MEASURABLES_HISTORY = [
    {"id": "lg_t", "label": T("log₁₀ of the time after switching on, in s"), "unit": ""},
    {"id": "i_lamp", "label": T("Lamp's current"), "unit": T("mA")},
    {"id": "i_tl", "label": T("Lamp's current by the line theory"), "unit": T("mA")},
    {"id": "i_lumped", "label": T("Lamp's current by Kirchhoff's lumped laws"), "unit": T("mA")},
    {"id": "ratio", "label": T("Lamp's current ÷ the line theory's"), "unit": ""},
    {"id": "i_diff", "label": T("Differential (line) current at the gaps"), "unit": T("mA")},
    {"id": "i_comm", "label": T("Common (antenna) current at the gaps"), "unit": T("mA")},
    {"id": "v_lamp", "label": T("Lamp's voltage"), "unit": T("mV")},
    {"id": "e_lamp", "label": T("Energy the lamp has received"), "unit": T("µJ")},
    {"id": "dT_lamp", "label": T("Filament's warming, at most"), "unit": T("mK")},
    {"id": "T_fil", "label": T("Filament's temperature by the line theory"), "unit": T("K")},
    {"id": "lumens", "label": T("Lamp's light by the line theory"), "unit": T("lm")},
    {"id": "i_far_tl", "label": T("Current at the far end by the line theory"), "unit": T("mA")},
    {"id": "i_far_tw", "label": T("Current at the far end by the thin wires"), "unit": T("mA")},
]
MEASURABLES_FIELD = [
    {"id": "t_ns", "label": T("Time after switching on"), "unit": T("ns")},
    {"id": "i_lamp", "label": T("Lamp's current"), "unit": T("mA"), "ref": "i_tw",
     "ref_label": T("thin wires")},
    {"id": "i_tw", "label": T("Lamp's current by the thin wires"), "unit": T("mA")},
    {"id": "ratio", "label": T("Lamp's current ÷ the line theory's"), "unit": ""},
    {"id": "p_cross", "label": T("Power crossing between the wires (3 × 3 m of the mid-plane)"), "unit": T("mW")},
    {"id": "p_box", "label": T("Power into the box round the lamp"), "unit": T("mW")},
    {"id": "i_top2", "label": T("Upper wire's current 2 m from the lamp"), "unit": T("mA")},
]
MEASURABLES_LENZ = [
    {"id": "t_ns", "label": T("Time after switching on"), "unit": T("ns")},
    {"id": "v_load", "label": T("Load's voltage"), "unit": T("V"), "ref": "v_rec",
     "ref_label": T("the paper's recursion")},
    {"id": "v_rec", "label": T("Load's voltage by the paper's recursion"), "unit": T("V")},
]


def _r(x, digits: int = 7):
    """A number for a frame's JSON to ``digits`` significant digits (None and non-finite → None)."""
    if x is None:
        return None
    x = float(x)
    if not math.isfinite(x):
        return None
    return 0.0 if x == 0.0 else float(f"{x:.{digits}g}")


def _geometry(params):
    D = float(params.get("gap_m", 1.0)) if params.get("stage", "history") == "history" else 1.0
    a = float(params.get("radius_mm", 1.0)) * 1e-3
    return D, a


class Simulation(BaseSimulation):
    default_speed = 1.0
    speed_range = (1e-12, 1e4)

    @classmethod
    def check_params(cls, params):
        stage = params.get("stage", "history")
        D, a = _geometry(params)
        if stage == "history" and a > D / 20.0:
            raise Refusal(T("The thin-wire model needs the wires much thinner than their distance: a radius of {a:.3g} "
                            "mm at {d:.3g} m apart is too thick", a=a * 1e3, d=D),
                          T("make the radius at most a twentieth of the distance"))
        if stage == "field" and a >= 0.5 * B.FIELD["dx"]:
            raise Refusal(T("The grid's thin wire must be thinner than half a cell ({h:.3g} mm)",
                            h=0.5 * B.FIELD["dx"] * 1e3), T("choose a radius below {h:.3g} mm",
                                                           h=0.5 * B.FIELD["dx"] * 1e3))

    @classmethod
    def estimate_bytes(cls, params):
        stage = params.get("stage", "history")
        if stage == "field":
            return int(1.0e9), T("the 3-D grid of 2 million cells"), T("nothing: the grid is fixed")
        if stage == "history" and params.get("wires", "copper") == "copper":
            return int(1.3e9), T("the method of moments on the light-second loop"), T("nothing: the loop is fixed")
        return int(3e8)

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.params = dict(params)
        self.stage = self.params.get("stage", "history")
        self.V = float(self.params.get("volts", 12.0))
        self.rs = float(self.params.get("r_source", 0.0))
        self.D, self.a = _geometry(self.params)
        self.sent = 0
        self.done_checks = set()
        if self.stage == "history":
            self.default_speed = 0.5   # (a recording in time: half a decade per second is not meaningful; the axis is)
            t_end = float(self.params.get("t_end", 1e4))
            times = B.TIMES[B.TIMES <= t_end * (1 + 1e-9)]
            self.h = B.History(wires=self.params.get("wires", "copper"), load=self.params.get("load", "lamp"),
                               D=self.D, a=self.a, V=self.V, rise=B.FIELD["rise"] / C0, r_source=self.rs, times=times)
            self.res = self.h.compute()
            self.times = self.res["t"]
        elif self.stage == "field":
            self.default_speed = 0.5 / C0          # 0.5 m/c of the world per second: 53 ns in 32 s
            self.R = B.load_resistance(self.params.get("load", "lamp"), 1.0, self.a)
            self.run = B.FieldRun(a=self.a, R_ohm=self.R, r_source_ohm=self.rs)
            t_end = min(B.FIELD["t_end"], float(self.params.get("field_ns", 53.4)) * 1e-9 * C0)
            n = int(math.floor(t_end / FIELD_SAMPLE + 1e-9))
            self.times = np.arange(1, n + 1) * FIELD_SAMPLE / C0
            self.tw = B.field_thin_wire(self.a, self.R, self.times, copper=False, r_source_ohm=self.rs)
            self.tw_cu = B.field_thin_wire(self.a, self.R, self.times, copper=True, r_source_ohm=self.rs)
            self.trace = {"t": [], "v": [], "i": [], "pc": [], "it2": [], "ib2": []}
            self.z0 = B.z0(1.0, self.a)
        else:
            self.default_speed = 50e-9             # 50 ns per second: Lenz's 880 ns in 17.6 s
            self.R = float(self.params.get("lenz_load", "150"))
            n = int(round(LENZ_END / LENZ_DT))
            self.times = (np.arange(n) + 0.5) * LENZ_DT
            self.v, self.tellegen = B.lenz_run(self.R, LENZ_END, self.times)
            self.rec = B.lenz_recursion(self.R, int(math.ceil(LENZ_END / (2 * B.LENZ["delay"]))) + 1)
            k = np.floor(self.times / (2 * B.LENZ["delay"])).astype(int)
            self.v_rec = np.array([self.rec[j] for j in k])

    def engine_modules(self):
        if self.stage == "history":
            return ["theories.approx.thin_wires", "theories.approx.tline", "theories.approx.circuits",
                    "theories.models.circuit_devices", "core.data:copper_iacs"]
        if self.stage == "field":
            return ["core.em.fdtd", "core.em.fdtd_lumped", "theories.approx.thin_wires", "core.data:copper_iacs"]
        return ["theories.approx.tline", "theories.approx.circuits"]

    # --- the axis (EX3 F-L1): the history's times ---------------------------------------------------------------------
    def axis_values(self) -> list[float]:
        if self.stage != "history":
            raise ValueError(T("only the whole history is an axis of times"))
        return [float(x) for x in self.times]

    # --- the header ----------------------------------------------------------------------------------------------------
    def header(self):
        if self.stage == "history":
            return self._history_header()
        if self.stage == "field":
            return self._field_header()
        return self._lenz_header()

    def _history_header(self):
        r, h = self.res, self.h
        wires, load = self.params.get("wires", "copper"), self.params.get("load", "lamp")
        appr = [
            T("thin wires: radius {a:g} mm, {d:g} m apart, straight; the circuit isolated in vacuum: no ground and no "
              "other conductors (the common mode charges the wires against the rest of space; near the ground it "
              "would charge against the ground, with several times the capacitance: not computed); the current "
              "uniform round each wire (the proximity effect inside the metal, of order (a/D)², neglected); each gap "
              "{g:g} cm wide (a Gaussian of the same rms width)", a=self.a * 1e3, d=self.D, g=B.GAP * 100),
            T("the source an EMF of {v:g} V rising in 1.67 ns (a raised cosine) behind {r:g} Ω", v=self.V, r=self.rs),
            T("the load linear: a resistor of {r:.4g} Ω for the whole run", r=h.R),
        ]
        if wires == "copper":
            appr.append(T("copper of standard annealed resistivity at 20 °C with its exact internal impedance (the skin "
                          "effect); the wires' heating not computed"))
            appr.append(T("infinite wires up to {ts:.3g} s, the first round trip 2L/c: exact there, the far ends cannot "
                          "act at the gaps before it; the finite light-second loop (the method of moments, {n:g} elements "
                          "per diffusion length) after it", ts=h.t_switch, n=B.MOM["n_per_length"]))
        else:
            appr.append(T("lossless wires (zero resistance): an idealisation, no laboratory has superconducting wires a "
                          "light-second long; the thin-wire solution only up to 1 s, when the first reflection returns "
                          "from the far ends; after it only the line theory (the circuit solver with Branin's lossless "
                          "lines, its relative tolerance 10⁻⁸: the filament within 0.03 K of a method-of-characteristics "
                          "solution)"))
        if load == "lamp":
            appr.append(T("the lamp: the engine's straight tungsten filament of a 12 V 5 W lamp, its cold resistance at the "
                          "start; in the thin-wire solution it stays a resistor of that value, and the run bounds its "
                          "warming; in the line theory and Kirchhoff's lumped circuit it is the filament with its "
                          "temperature"))
        appr.append(T("Kirchhoff's lumped circuit: the loop's DC resistance {r:.4g} Ω and external inductance {l:.4g} H "
                      "in series with the load (no capacitance between the wires, no propagation), driven by the same source", r=h.r_loop,
                      l=h.l_loop))
        hd = {
            "title": T("The light-second circuit: {w} wires, {l}", w=WIRE_LABELS[wires], l=LOAD_LABELS[load]),
            "text": T("A source in the lower wire and a lamp in the upper wire {d:g} m above it; the two wires run half a "
                      "light-second to the left and to the right and are joined there. The lamp's current from 1 ns to "
                      "10⁴ s by the thin-wire solution of Maxwell's equations (the antenna and the line modes), with "
                      "the line theory and Kirchhoff's lumped laws beside it.", d=self.D),
            "stage": "history", "wires": wires, "load": load,
            "bench": {"D": self.D, "a": self.a, "V": self.V, "R": h.R, "z0": h.z0, "r_loop": h.r_loop,
                      "l_loop": h.l_loop, "L": h.L, "dc": r.get("dc"), "gap": B.GAP,
                      "monitor_x": r.get("monitor_x"), "t_switch": h.t_switch, "n": int(self.times.size)},
            "measurables": MEASURABLES_HISTORY, "units": {"t": T("s")}, "actions": [], "approximations": appr,
        }
        return hd, {}

    def _field_header(self):
        p = B.FIELD
        appr = [
            T("Maxwell's equations on a cubic grid of {dx:g} cm (FDTD), the box {lx:g} × {ly:g} × {lz:g} m inside "
              "{n:d} absorbing cells; the wires run into the absorbing layers on both sides, which act as a matched "
              "continuation: for the 53 ns shown they are as long as the light-second's", dx=p["dx"] * 100,
              lx=p["lx"], ly=p["ly"], lz=p["lz"], n=p["pml"]),
            T("the grid's thin wires (radius {a:g} mm) are perfect conductors: the engine's grid wire has no skin "
              "effect; real copper is computed beside it by the thin-wire solution", a=self.a * 1e3),
            T("the source and the lamp each one cell (5 cm) of their wire: a hard source and a lumped resistor of "
              "{r:.4g} Ω (the lamp's cold filament)", r=self.R),
            T("the map is the slice of the 3-D computation through the cells' centres half a cell (2.5 cm) beside the "
              "plane of the wires; the arrows are the direction of the Poynting vector in that slice; in the cells "
              "next to a wire the colour is the grid's sub-cell field of the thin wire (the potential difference "
              "across the cell), not the field at that point: there the map is qualitative"),
            T("the powers shown are the grid's own Poynting sums, exact for the grid: through a closed box round the "
              "lamp (25 × 30 × 30 cm) they balance the lamp's energy and the box's field energy to the rounding (a "
              "check); the power crossing between the wires is that through a window of 3 × 3 m of the mid-plane, "
              "not through the whole plane"),
            T("the grid's stencil lets an exponentially small signal run ahead of light: before the light's time "
              "across the gap the grid's lamp current is a numerical precursor, not physics (a check bounds it); "
              "causality is shown by the thin-wire solution, zero there to the accuracy of its inversion"),
        ]
        hd = {
            "title": T("The first 53 ns: the field crosses the gap"),
            "text": T("Maxwell's equations on a grid: a {v:g} V source switched on in the lower wire, the lamp in the "
                      "upper wire 1 m above. The colour is the energy flux |S| (the Poynting vector) in the plane of "
                      "the wires, the arrows its direction, the wires' width their current.", v=self.V),
            "stage": "field",
            "bench": {"D": 1.0, "a": self.a, "V": self.V, "R": self.R, "z0": self.z0, "xc": self.run.XC,
                      "zb": self.run.ZB, "zt": self.run.ZT, "xs": self.run.xs.tolist(), "zs": self.run.zs.tolist(),
                      "along": B.ALONG.tolist(), "s_log": list(S_LOG), "arrow_every": ARROW_EVERY,
                      "slice_y": None, "i_unit_mA": self.V / ETA0 * 1e3, "t_end": B.FIELD["t_end"] / C0,
                      "tem_mA": self.V / (self.R + self.rs + 2 * self.z0) * 1e3},
            "measurables": MEASURABLES_FIELD, "units": {"t": T("s")}, "actions": [], "approximations": appr,
        }
        return hd, {}

    def _lenz_header(self):
        appr = [
            T("the paper's network: two lossless lines of 50 Ω and 44 ns (10 m of coaxial cable at 2.27·10⁸ m/s), "
              "shorted at their far ends; the supply an ideal 2.5 V step (the paper's MOSFET switches in about 10 ns; "
              "its supply's collapse under load, which the paper names for 30 Ω, is not modelled)"),
            T("a coaxial cable keeps its field inside: no antenna mode, the line theory is the whole answer here"),
        ]
        hd = {
            "title": T("Lenz's miniature: two 10 m cables, {r:g} Ω", r=self.R),
            "text": T("Lenz's bench of 2025 (arXiv:2501.03896): a 2.5 V supply and a load resistor of {r:g} Ω between "
                      "two 10 m coaxial cables shorted at their far ends. The load's voltage by the line theory in the "
                      "circuit solver, the paper's own recursion and the paper's measured levels.", r=self.R),
            "stage": "lenz",
            "bench": {"R": self.R, "V": B.LENZ["V"], "z0": B.LENZ["z0"], "delay": B.LENZ["delay"], "end": LENZ_END,
                      "measured": LENZ_MEASURED if self.R == 150.0 else None, "recursion": self.rec},
            "measurables": MEASURABLES_LENZ, "units": {"t": T("s")}, "actions": [], "approximations": appr,
        }
        return hd, {}

    # --- checks --------------------------------------------------------------------------------------------------------
    def _check(self, cid, label, value, ref, unit, tol, note, ok=None, info=False):
        value = None if value is None else float(value)
        ref = None if ref is None else float(ref)
        rel = (value - ref) / ref if (ref not in (None, 0.0) and value is not None) else None
        m = {"type": "check", "t": self.t, "id": cid, "label": label, "value": value, "ref": ref, "unit": unit,
             "rel": rel, "tol": tol, "group": "", "note": note}
        if ok is not None:
            m["ok"] = bool(ok)
        if info:
            m["info"] = True
        self.emit(m)

    def after_header(self):
        if self.stage == "history":
            h = self.h
            self._check("z0", T("characteristic impedance of the two wires"), h.z0, None, T("Ω"), None,
                        T("(η₀/π)·acosh(D/2a) for D = {d:g} m and a = {a:g} mm (exact for perfect conductors)",
                          d=self.D, a=self.a * 1e3), info=True)
            if h.rho:
                self._check("r_loop", T("loop's DC resistance"), h.r_loop, None, T("Ω"), None,
                            T("four wires of half a light-second, {r:.4g} mΩ/m each: no lamp can match it, so the DC "
                              "current is {i:.4g} µA", r=h.r_wire * 1e3, i=self.res["dc"] * 1e6), info=True)
        elif self.stage == "field":
            ch = self.run.checks()
            if ch:
                self._check("wire_stability", T("grid's stability next to the thin wires (λ·dt²)"),
                            ch.get("max_eigenvalue_dt2"), ch.get("limit"), "", None,
                            T("the largest eigenvalue of the update's operator near the wires times dt², by the "
                              "Lanczos method: below 4 the scheme is stable there"), ok=bool(ch.get("ok")))
        else:
            self._check("tellegen", T("power balance of the circuit (Tellegen)"), self.tellegen, None, "", None,
                        T("the largest |Σ v·i| over the run against its largest power: the circuit's own check"),
                        ok=self.tellegen < 1e-9)

    # --- time ----------------------------------------------------------------------------------------------------------
    def advance(self, t_target):
        t_target = float(t_target)
        if self.stage == "field":
            # the grid is stepped to each sample's time in turn, so that a sample is the state at its own time
            while self.sent < self.times.size and self.times[self.sent] <= t_target * (1 + 1e-12):
                self.run.advance_to(self.times[self.sent] * C0)
                self.t = self.run.t / C0
                self.sent += 1
                self._field_sample(self.sent - 1)
            self.run.advance_to(t_target * C0)
            self.t = max(self.run.t / C0, t_target)
            return
        self.t = t_target
        while self.sent < self.times.size and self.times[self.sent] <= self.t * (1 + 1e-12):
            k = self.sent
            self.sent += 1
            if self.stage == "history":
                self._history_sample(k)
            elif self.stage == "field":
                self._field_sample(k)
            else:
                self._lenz_sample(k)

    def max_step(self):
        return None

    # history -------------------------------------------------------------------------------------------------------
    def _hist_values(self, k):
        r = self.res
        g = lambda key, s=1.0: _r(r[key][k] * s) if key in r else None  # noqa: E731
        il, it = r["I_load"][k], r["I_tem"][k]
        out = {"lg_t": _r(math.log10(r["t"][k]), 9), "i_lamp": g("I_load", 1e3), "i_tl": g("I_tem", 1e3),
               "i_lumped": g("I_lumped", 1e3), "ratio": _r(il / it) if np.isfinite(il) and it != 0 else None,
               "i_diff": g("I_differential", 1e3), "i_comm": g("I_common", 1e3), "v_lamp": g("V_load", 1e3),
               "e_lamp": g("E_lamp", 1e6)}
        if "T_bound" in r:
            out["dT_lamp"] = _r((r["T_bound"][k] - 293.15) * 1e3, 4)
        if "T_tem" in r:
            out["T_fil"] = _r(r["T_tem"][k], 6)
            out["lumens"] = _r(r["lumens_tem"][k], 4)
        if "I_far_tem" in r:
            out["i_far_tl"] = g("I_far_tem", 1e3)
            out["i_far_tw"] = g("I_far_tw", 1e3)
        return {kk: v for kk, v in out.items() if v is not None}

    def _history_sample(self, k):
        r = self.res
        v = self._hist_values(k)
        extra = {"mid_tl": _r(r["I_mid_tem"][k] * 1e3), "mid_tw": _r(r["I_mid_tw"][k] * 1e3),
                 "far_tl": _r(r["I_far_tem"][k] * 1e3), "far_tw": _r(r["I_far_tw"][k] * 1e3)}
        if "T_lumped" in r:
            extra["T_lumped"] = _r(r["T_lumped"][k], 6)
        self.emit({"type": "sample", "t": float(r["t"][k]), "k": k, "v": v, "x": extra,
                   "method": str(r["method"][k])})
        tk = float(r["t"][k])
        self._history_checks(k, tk)

    def _history_checks(self, k, tk):
        r = self.res
        ok_tw = np.isfinite(r["I_load"][k])
        if ok_tw and (k % 8 == 0 or k == self.times.size - 1):      # once a decade (an identity: no need for more)
            dc = r["I_differential"][k] - r["I_common"][k]
            self._check("modes", T("lamp's current = differential − common"), r["I_load"][k] * 1e3, dc * 1e3,
                        T("mA"), 1e-9, T("the lamp's wire carries the line current less the antenna current (an "
                                         "identity of the decomposition)"), info=True)
        if "euler" in r:
            for j, te in enumerate(r["euler"]["t"]):
                if abs(tk - te) / te < 1e-9 or (tk > te and f"euler{j}" not in self.done_checks):
                    if f"euler{j}" in self.done_checks:
                        continue
                    self.done_checks.add(f"euler{j}")
                    self._check(f"euler{j}", T("lamp's current at {t} by a second inversion (Abate–Whitt)",
                                               t=_ttext(te)), r["euler"]["euler"][j] * 1e3, r["euler"]["dehoog"][j] * 1e3,
                                T("mA"), 5e-5, T("the same Laplace-domain solution inverted by Euler's algorithm "
                                                 "against de Hoog's (the shown curve); Euler's algorithm holds about "
                                                 "five digits in double precision"))
        if "talbot" in r:
            for j, tt in enumerate(r["talbot"]["t"]):
                if tk >= tt * (1 - 1e-9) and f"talbot{j}" not in self.done_checks:
                    self.done_checks.add(f"talbot{j}")
                    self._check(f"talbot{j}", T("line theory at {t} by the line module's own inversion (Talbot)",
                                                t=_ttext(tt)), r["talbot"]["talbot"][j] * 1e3,
                                r["talbot"]["dehoog"][j] * 1e3, T("mA"), 1e-4,
                                T("tline.step_response (an ideal step, Talbot's contour) against the curve shown (de "
                                  "Hoog's inversion of the same loop with the 1.67 ns rise)"))
        if "talbot_refused" in r and k == 0:
            self._check("talbot", T("line theory by the line module's own inversion (Talbot)"), None, None, "", None,
                        T("not made: {why}", why=r["talbot_refused"]), info=True)
        if "overlap" in r and tk >= max(r["overlap"]["t"]) and "overlap" not in self.done_checks:
            self.done_checks.add("overlap")
            o = r["overlap"]
            self._check("handover", T("hand-over at {a:g} s and {b:g} s: the finite loop against the infinite wires",
                                      a=o["t"][0], b=o["t"][1]), o["max_rel"], None, "", 1e-4,
                        T("the largest relative difference of the lamp's current computed both ways ({s:.6g} and "
                          "{m:.6g} mA at {a:g} s)", s=o["spectral"][0] * 1e3, m=o["moments"][0] * 1e3, a=o["t"][0]),
                        ok=o["max_rel"] <= 1e-4)
        if k == self.times.size - 1:
            dc = r.get("dc")
            if dc is not None:
                rest = np.nonzero(np.abs(r["I_tem"] / dc - 1.0) < 1e-5)[0]
                if rest.size == 0:
                    self._check("not_at_rest", T("line theory at {t} ÷ the DC loop's current", t=_ttext(tk)),
                                r["I_tem"][k] / dc, None, "", None,
                                T("the loop has not reached its DC current by the last time computed: the DC checks "
                                  "are not made"), info=True)
                else:
                    j = int(rest[0])
                    tj = float(r["t"][j])
                    self._check("dc", T("lamp's current at {t} against the DC loop", t=_ttext(tj)),
                                r["I_load"][j] * 1e6, dc * 1e6, T("µA"), 1e-4,
                                T("V/(R + R_loop + R_source) at the first time the line theory is within 10⁻⁵ of it "
                                  "(the loop at rest)"))
                    if np.isfinite(r["I_far_tw"][j]):
                        self._check("far_dc", T("far end's current at {t}: thin wires against the line theory",
                                                t=_ttext(tj)), r["I_far_tw"][j] * 1e6, r["I_far_tem"][j] * 1e6,
                                    T("µA"), 1e-4, T("the method of moments' current {x:.6g} m from the gaps against "
                                                     "the line theory's at the same place", x=r["monitor_x"][1]))
                    late = np.abs(r["I_load"][j:] / r["I_tem"][j:] - 1.0)
                    self._check("late", T("thin wires against the line theory from {t} to {t2}", t=_ttext(tj),
                                          t2=_ttext(tk)), float(np.max(late)), None, "", None,
                                T("the largest relative difference after the loop is at rest: the rounding floor of the "
                                  "method of moments' inversion at these times, about 10⁻⁴ (the engine's thin_wires: "
                                  "10⁻⁵–6·10⁻⁵ measured; the value differs between computers); shown, not a pass or a "
                                  "failure"), info=True)
            if "R_change" in r:
                E = r["E_lamp"]
                kk = int(np.nonzero(np.isfinite(E))[0][-1])
                eff = abs(r["R_change"][kk]) * h_R(self) / (h_R(self) + self.rs + 2.0 * self.h.z0)
                self._check("lamp_linear", T("lamp's current changed by the filament's warming, at most"), eff, None, "",
                            1e-4,
                            T("{e:.4g} µJ to {t}, all kept by the filament (none radiated): it warms by at most {d:.4g} mK "
                              "and its resistance changes by {x:.3g}; the current, set by the lamp's {r:.4g} Ω in series "
                              "with the wires' 2Z₀ = {z:.4g} Ω, by at most that × R/(R + 2Z₀): the lamp may be taken as "
                              "a resistor", e=E[kk] * 1e6, t=_ttext(float(r["t"][kk])),
                              d=(r["T_bound"][kk] - 293.15) * 1e3, x=float(r["R_change"][kk]), r=h_R(self),
                              z=2.0 * self.h.z0), ok=eff <= 1e-4)
            for key, what in (("burnt", T("the line theory's filament")), ("burnt_lumped", T("the lumped circuit's filament"))):
                if key in r and self.params.get("load", "lamp") == "lamp":
                    self._check(key, T("{what}: intact at {t}", what=what, t=_ttext(tk)), 0.0 if r[key] else 1.0, None,
                                "", None, T("1: the filament never reached its melting point; 0: it burnt out"),
                                info=True)
            if "tellegen" in r:
                self._check("tellegen", T("power balance of the line theory's circuit (Tellegen)"), r["tellegen"],
                            None, "", None, T("the circuit solver's own check over the run"),
                            ok=r["tellegen"] < 1e-9)

    # field ---------------------------------------------------------------------------------------------------------
    def _field_sample(self, k):
        st = self.run.state()
        u = self.V / ETA0 * 1e3       # mA per grid unit of current
        i_tw = self.tw["I_load"][k] * u
        i_cu = self.tw_cu["I_load"][k] * u
        i_tem = self.tw["I_tem"][k] * u
        j2 = int(np.argmin(np.abs(B.ALONG - 2.0)))
        self.emit({"type": "sample", "t": float(self.times[k]), "k": k,
                   "v": {"i_lamp": _r(st["i_lamp"] * u), "i_tw": _r(i_tw), "i_cu": _r(i_cu), "i_tem": _r(i_tem),
                         "i_comm_tw": _r(self.tw["I_common"][k] * u), "i_diff_tw": _r(self.tw["I_differential"][k] * u),
                         "p_cross": _r(st["p_cross"] * self.V ** 2 / ETA0 * 1e3),
                         "p_lamp": _r(st["p_lamp"] * self.V ** 2 / ETA0 * 1e3),
                         "p_box": _r(st["p_box"] * self.V ** 2 / ETA0 * 1e3),
                         "i_top2": _r(st["top"][j2] * u), "i_bot2": _r(st["bottom"][j2] * u)}})
        self._field_causality(k, st["i_lamp"] * u, i_tw, i_tem)
        if k % 10 == 9 or k == self.times.size - 1:
            ein, el, eu = st["box_in"], st["box_lamp"], st["box_field"]
            res = abs(ein - el - eu) / abs(ein) if ein else 0.0
            nj = self.V ** 2 / ETA0 / C0 * 1e9           # nJ per grid unit of energy (power × m/c)
            self._check("lamp_box", T("Poynting's theorem on a box round the lamp (the grid's own sums)"), res, None, "",
                        BOX_TOL, T("the energy in through the box's faces, {e:.6g} nJ, = the lamp's {l:.6g} nJ + the "
                                   "field's in the box {u:.6g} nJ: the lamp's energy came through the field round it",
                                   e=ein * nj, l=el * nj, u=eu * nj), ok=res <= BOX_TOL)
        tmc = self.times[k] * C0
        if tmc >= HANDOVER_FROM - 1e-9 and abs(i_tw) > 0:
            rel = st["i_lamp"] * u / i_tw - 1.0
            worst = max(abs(rel), getattr(self, "worst", 0.0))
            self.worst = worst
            if k % 10 != 9 and k != self.times.size - 1 and tmc > HANDOVER_FROM + 1e-9:
                return
            self._check("handover", T("grid against the thin wires, from 13.3 ns on (largest difference)"), worst, None,
                        "", HANDOVER_TOL, T("the lamp's current by Maxwell's equations on the grid against the "
                                            "thin-wire solution of the same bench (lossless, the grid's one-cell gap)"),
                        ok=worst <= HANDOVER_TOL)

    def _field_causality(self, k, i_grid, i_tw, i_tem):
        """The lamp's current before the light's time across the gap, (D − 2a)/c, on the grid (its precursor) and in the
        thin-wire solution (causal), relative to the line theory's current: checked at the first sample after it."""
        t_light = (1.0 - 2.0 * self.a) / C0
        if self.times[k] < t_light:
            self.pre = (max(abs(i_grid), getattr(self, "pre", (0.0, 0.0))[0]),
                        max(abs(i_tw), getattr(self, "pre", (0.0, 0.0))[1]))
            return
        if "causal" in self.done_checks or not hasattr(self, "pre") or not i_tem:
            return
        self.done_checks.add("causal")
        g, w = self.pre[0] / abs(i_tem), self.pre[1] / abs(i_tem)
        self._check("causal", T("thin wires: the lamp's current before the light's time across the gap ({t:.4g} ns)",
                                t=t_light * 1e9), w, None, "", CAUSAL_TOL,
                    T("the largest, relative to the line theory's current: nothing can reach the lamp earlier; zero to "
                      "the accuracy of the inversion near the front"), ok=w <= CAUSAL_TOL)
        self._check("precursor", T("grid: the lamp's current before the light's time across the gap ({t:.4g} ns)",
                                   t=t_light * 1e9), g, None, "", PRECURSOR_TOL,
                    T("the largest, relative to the line theory's current: the Yee stencil lets an exponentially small "
                      "signal run ahead of light (a numerical precursor, not physics)"), ok=g <= PRECURSOR_TOL)

    # lenz ----------------------------------------------------------------------------------------------------------
    def _lenz_sample(self, k):
        self.emit({"type": "sample", "t": float(self.times[k]), "k": k,
                   "v": {"v_load": _r(self.v[k], 9), "v_rec": _r(self.v_rec[k], 9)}})
        dev = abs(self.v[k] - self.v_rec[k])
        self.lenz_worst = max(dev, getattr(self, "lenz_worst", 0.0))
        T88 = 2 * B.LENZ["delay"]
        if k == self.times.size - 1 or int(self.times[k] / T88) != int(self.times[min(k + 1, self.times.size - 1)] / T88):
            self._check("recursion", T("load's voltage against the paper's recursion (largest difference so far)"),
                        self.lenz_worst, None, T("V"), 1e-9,
                        T("the circuit solver with Branin's lossless lines against the paper's Appendix C"),
                        ok=self.lenz_worst <= 1e-9)
        if self.R == 150.0 and k == int(B.LENZ["delay"] / LENZ_DT):
            self._check("measured_first", T("first level against the measured «1.5 V»"), self.v[k],
                        LENZ_MEASURED["first"], T("V"), 0.02, T("the paper: «increases almost instantly from 0 to 1.5 "
                                                                "V and remains at this value»"))
        if self.R == 150.0 and k == self.times.size - 1:
            self._check("measured_final", T("last level against the measured «approximately 2.5 V»"), self.v[k],
                        LENZ_MEASURED["final"], T("V"), 0.02, T("the paper: «increases from 1.5 V to approximately 2.5 "
                                                                "V»"))

    # --- frames --------------------------------------------------------------------------------------------------------
    def frame(self):
        k = self.sent - 1
        if self.stage == "history":
            meta = {"stage": "history", "k": k}
            if k >= 0:
                meta["meas"] = self._hist_values(k)
                meta["ts"] = float(self.times[k])
            return meta, {}
        if self.stage == "lenz":
            meta = {"stage": "lenz", "k": k}
            if k >= 0:
                meta["meas"] = {"t_ns": _r(self.times[k] * 1e9), "v_load": _r(self.v[k], 9),
                                "v_rec": _r(self.v_rec[k], 9)}
            return meta, {}
        return self._field_frame()

    def _field_frame(self):
        st = self.run.state()
        sx, sz, y_at = self.run.slice()
        scale = self.V ** 2 / ETA0                     # W/m² per grid unit of S (lengths in m)
        mag = np.hypot(sx, sz) * scale
        with np.errstate(divide="ignore"):
            lg = np.log10(np.maximum(mag, 1e-300))
        lg = np.clip(lg, S_LOG[0], S_LOG[1]).astype(np.float32)
        e = ARROW_EVERY
        ax_ = sx[e // 2::e, e // 2::e]
        az_ = sz[e // 2::e, e // 2::e]
        m = np.hypot(ax_, az_)
        live = m * scale > 10 ** (S_LOG[0] + 2)       # arrows only where the flux is above 10⁻³ W/m²
        ux = np.where(live, ax_ / np.where(m > 0, m, 1.0), 0.0).astype(np.float32)
        uz = np.where(live, az_ / np.where(m > 0, m, 1.0), 0.0).astype(np.float32)
        u = self.V / ETA0 * 1e3
        k = self.sent - 1
        meas = {"t_ns": _r(self.t * 1e9)}
        if k >= 0:
            i_tw = self.tw["I_load"][k] * u
            i_tem = self.tw["I_tem"][k] * u
            meas.update({"i_lamp": _r(st["i_lamp"] * u), "i_tw": _r(i_tw),
                         "ratio": _r(st["i_lamp"] * u / i_tem) if i_tem else None,
                         "p_cross": _r(st["p_cross"] * scale * 1e3), "p_box": _r(st["p_box"] * scale * 1e3),
                         "i_top2": _r(st["top"][int(np.argmin(np.abs(B.ALONG - 2.0)))] * u)})
        meta = {"stage": "field", "k": k, "ny": int(lg.shape[0]), "nx": int(lg.shape[1]), "y_at": y_at,
                "bottom": [_r(x * u, 5) for x in st["bottom"]], "top": [_r(x * u, 5) for x in st["top"]],
                "an": [int(ux.shape[0]), int(ux.shape[1])],
                "meas": {kk: v for kk, v in meas.items() if v is not None}}
        return meta, {"map": lg.ravel(), "ux": ux.ravel(), "uz": uz.ravel()}


def h_R(sim) -> float:
    """The load's resistance of a history world (Ω)."""
    return float(sim.h.R)


def _ttext(t):
    """A time for a check's label, as a text with its unit (a T)."""
    if t < 1e-6:
        return T("{x:g} ns", x=_r(t * 1e9, 4))
    if t < 1e-3:
        return T("{x:g} µs", x=_r(t * 1e6, 4))
    if t < 1:
        return T("{x:g} ms", x=_r(t * 1e3, 4))
    return T("{x:g} s", x=_r(t, 4))


# ------------------------------------------------------------------------------------------------ screens
_TIME_AXIS = {"label": T("Time after switching on"), "unit": T("log₁₀ s"), "measurable": "lg_t"}
_WIRES = {"id": "wire_kind", "label": T("Wires"), "values": ["copper", "lossless"],
          "labels": [WIRE_LABELS["copper"], WIRE_LABELS["lossless"]], "sets": {"wires": ["copper", "lossless"]},
          "default": "copper"}
_LOADS = {"id": "load_kind", "label": T("Load"), "values": ["lamp", "hot", "matched", "tenth"],
          "labels": [T("the lamp"), T("28.8 Ω"), T("2Z₀"), T("0.2Z₀")],
          "sets": {"load": ["lamp", "hot", "matched", "tenth"]}, "default": "lamp"}
_LENZ = {"id": "lenz_r", "label": T("Load resistor"), "values": ["150", "30"], "labels": [T("150 Ω"), T("30 Ω")],
         "sets": {"lenz_load": ["150", "30"]}, "default": "150"}
_READ_HISTORY = ["i_lamp", "i_tl", "ratio", "i_comm", "i_lumped", "e_lamp"]
# the geometry's values as selects (each point takes 6–15 min of one CPU: no off-grid value is offered to compute live)
_GAP = {"id": "gap", "label": T("Distance between the wires"), "values": ["0.5", "1", "2"],
        "labels": [T("{x:g} m", x=0.5), T("{x:g} m", x=1), T("{x:g} m", x=2)], "sets": {"gap_m": [0.5, 1.0, 2.0]},
        "default": "1"}
_RADIUS = {"id": "radius", "label": T("Wire radius"), "values": ["0.5", "1", "5"],
           "labels": [T("{x:g} mm", x=0.5), T("{x:g} mm", x=1), T("{x:g} mm", x=5)],
           "sets": {"radius_mm": [0.5, 1.0, 5.0]}, "default": "1"}

#: the Watch story's captions; their numbers are the recording's (tests/test_r14_long_circuit.py checks them)
FIELD_CAPTIONS = [
    {"at": 0, "hold": 4,
     "text": T("A {v:g} V source is switched on in the lower wire; the lamp sits in the upper wire {d:g} m above. The wires "
               "run on to the left and right (here into absorbing layers that continue them).", v=12, d=1)},
    {"at": 1.4, "text": T("The field leaves the source at the speed of light; bright colour marks where energy flows. "
                          "Nothing has reached the upper wire yet.")},
    {"at": 2.2, "hold": 3,
     "text": T("At {start:g} ns the lamp's current passes a thousandth of the line theory's: the field reaches the upper "
               "wire at the light's time across the 1 m gap, 3.33 ns, and the source takes 1.67 ns to rise. The energy "
               "came across the gap; nothing has gone round the loop.", start=3.67)},
    {"at": 4.6, "hold": 3,
     "text": T("At {top2:g} ns the upper wire carries current 2 m from the lamp: the field came straight from the "
               "source, √5 = 2.24 m away, not along the wire through the lamp.", top2=7.67)},
    {"at": 8.0,
     "text": T("From 13 ns on, Maxwell's equations on the grid and the thin-wire solution of the same wires agree "
               "within {h:g} %; real copper would lower the lamp's current by {cu:g} % by the end.", h=0.16, cu=0.34)},
    {"at": 31.4, "hold": 4,
     "text": T("At 53 ns the lamp has {ma:g} mA, {pct:g} % of the line theory's {tem:g} mA: a common (antenna) current flows the "
               "same way in both wires and subtracts in the lamp's wire. Explore shows how long it lasts.",
               ma=3.3, pct=45.6, tem=7.24)},
]

SCREENS = [
    {"id": "watch", "kind": "watch", "recording": "field"},
    {"id": "circuit", "kind": "explore", "label": T("Light-second circuit"), "preset": "copper", "fixed": {},
     "controls": [_WIRES, _LOADS], "time": "axis", "axis": _TIME_AXIS, "stop": {"frames": "all"},
     "overlays": ["line", "lumped", "modes", "far"], "traces": 0, "readouts": _READ_HISTORY},
    {"id": "geometry", "kind": "explore", "label": T("Gap and wire"), "preset": "copper", "fixed": {"load": "lamp"},
     "controls": [_GAP, _RADIUS],
     "time": "axis", "axis": _TIME_AXIS, "stop": {"frames": "all"},
     "overlays": ["line", "lumped", "modes", "far"], "traces": 0, "readouts": _READ_HISTORY},
    {"id": "lenz", "kind": "explore", "label": T("Lenz's cables"), "preset": "lenz150", "fixed": {},
     "controls": [_LENZ], "time": "flight", "acts": "now", "frame_dt": 4e-9, "speed": "world",
     "stop": {"world_s": LENZ_END}, "overlays": ["line"], "traces": 0, "readouts": ["v_load"]},
]

VIZ = {
    "id": "r14_long_circuit",
    "title": T("The light-second circuit: where the lamp's energy comes from"),
    "summary": T("A source below, a lamp 1 m above, the wires running half a light-second to the left and right: the "
                 "lamp's current from the first nanoseconds to hours by the thin-wire solution of Maxwell's equations "
                 "(the antenna and the line modes), by Maxwell's equations on a grid for the first 53 ns, with the "
                 "line theory and Kirchhoff's lumped laws beside it; real copper and a real lamp."),
    "purpose": T("To see when and through where the lamp gets its energy: across the gap at the light's time, long "
                 "before any current has gone round the loop; how long the antenna current keeps the lamp below the "
                 "line theory; what real copper and a real filament change."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "research",
    "section": "electromagnetism",
    "ui": "full",
    "teaser": T("The lamp's current starts 3.3 ns after the switch, when the field has crossed the gap, while the "
                "current along the copper wires takes minutes to reach their far ends."),
    "question": T("In the light-second circuit with real wires and a real lamp, when does the lamp get energy, how much, "
                  "and through where — and how long does the field-coupled (antenna) current, which flows in the wires "
                  "besides the line current, keep the lamp below the line theory's prediction?"),
    "prior_art": [
        {"ref": "Veritasium, «The Big Misconception About Electricity» (video, 2021)",
         "url": "https://www.veritasium.com/videos/2021/11/19/the-big-misconception-about-electricity"},
        {"ref": "Veritasium, «How Electricity Actually Works» (video, 2022: simulations with Ansys and Richard Abbott's "
                "modelling; its numbers are in the video only, none taken)",
         "url": "https://www.veritasium.com/videos/2022/5/5/how-electricity-actually-works"},
        {"ref": "Lenz, «The Cable to the Moon», arXiv:2501.03896 (2025)", "url": "https://arxiv.org/abs/2501.03896"},
        {"ref": "Pejović, «Transmission Lines and Light Bulbs: A Case Study» (slides, 2022)",
         "url": "https://doi.org/10.5281/zenodo.6087979"},
        {"ref": "Frei, «How Long Does It Take an Engineer to Turn on a Light Bulb?» (COMSOL blog, 2022)",
         "url": "https://www.comsol.com/blogs/how-long-does-it-take-an-engineer-to-turn-on-a-light-bulb"},
        {"ref": "Marin, Sensor and Simulation Note 173 (1973): two parallel wires, the modes",
         "url": "https://summa.unm.edu/notes/SSN/note173.pdf"},
        {"ref": "Latham & Lee, Sensor and Simulation Note 83 (1969): an infinite antenna with uniform resistive "
                "loading, its radiated field after a step (the mechanism of the long antenna current, one wire)",
         "url": "https://summa.unm.edu/notes/SSN/note83.pdf"},
        {"ref": "Marin, Sensor and Simulation Note 101 (1970): a resistive tubular antenna excited by a step voltage",
         "url": "https://summa.unm.edu/notes/SSN/note101.pdf"},
        {"ref": "Wu & King, IEEE Trans. Antennas Propag. 13, 369 (1965): the cylindrical antenna with nonreflecting "
                "resistive loading", "url": "https://doi.org/10.1109/TAP.1965.1138429"},
        {"ref": "Liu & Sengupta, IEEE Trans. Antennas Propag. 22, 212 (1974): transient radiation from a linear antenna "
                "with nonreflecting resistive loading", "url": "https://doi.org/10.1109/TAP.1974.1140747"},
        {"ref": "Richmond, IEEE Trans. Antennas Propag. 27, 264 (1979): the admittance of an infinitely long wire of "
                "finite conductivity", "url": "https://doi.org/10.1109/TAP.1979.1142075"},
    ],
    "status": "hypothesis",
    # EX4 (I4): the planned ids S24, S25, S27 replaced by their worlds
    "related": ["s24_ohms_law", "s25_connections", "s27_emf_internal_resistance", "S28", "U12", "p06",
                "s26_lamp_circuit", "u46_electrons_in_wire"],
    "recordings": [
        {"id": "field", "preset": "field", "seconds": 32, "fps": 5, "speed": None, "seed": 1, "script": [],
         "poster": 20, "captions": FIELD_CAPTIONS,
         "quantize": {"frame.map": "u8", "frame.ux|uz": "u8"}},
    ],
    "screens": SCREENS,
}
