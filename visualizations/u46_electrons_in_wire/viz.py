# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""U46: electrons in a wire, I = nqvA (university; EX3 electricity design
``lfphys/sources/explore_EX3_electricity_2026-11-29_design.md`` §2.6, §4.2, §6, §7, §9).

What the run computes (README.md of this folder has the model in full), by the engine's free-electron model
(``lfphys.theories.models.free_electrons``) on standard annealed copper (``lfphys.core.data.COPPER_IACS``):

* ``experiment: drift``: a steady current I in a long copper wire of cross-section A; N electrons are tagged where they
  are at t = 0 and followed: each one's displacement along the wire is the engine's normal law of a tagged electron (mean
  v_d t, variance → 2Dt), sampled from moment to moment so that the path is consistent (``engine/wire.py``); the
  histogram of up to 10⁶ of them, the exact law beside it, and the mean of all N (for N above 10⁶ the mean of the
  others drawn from its exact law). The drift v_d = I/(nqA) is 74 µm/s at 1 A in 1 mm², while each electron moves at
  the Fermi speed, 1570 km/s (the model's simplification: every tagged electron a Fermi-surface electron; the
  Sommerfeld gas's speeds fill 0 … v_F), and wanders √(2Dt) = 0.20 m in a second: one electron shows nothing of the current, the
  mean of many does. The electrons' density, Fermi speed, relaxation time, mean free path and diffusion constant are
  the engine's from copper's measured density and resistivity; the ammeter is a Fluke 87V by its manual.
* ``experiment: hall``: PHYWE's copper foil (18 µm) in a field B across it, a current I along it; the Hall voltage
  V_H = R_H·I·B/d with copper's measured coefficient (PHYWE LEP 5.3.03: −0.554·10⁻¹⁰ m³/C) or the free-electron
  −1/(ne) (a model, flagged as modified physics), read through PHYWE's amplifier (×10⁵) by a Fluke 87V.

The screens: Watch (``story``: 10⁸ tagged electrons from 1 µs to twenty minutes), Explore «Drift and diffusion» (an axis
screen over time, 1 µs to 1 h: current × cross-section × tagged electrons), and Lab work, a narrow bench in two parts
(n from the mean drift of tagged electrons, on Explore's points; n from the Hall voltage), nothing hidden and nothing
judged, with a task sheet the teacher may change.
"""

from __future__ import annotations

import math

import numpy as np
from lfviz.errors import Refusal
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from lfphys.i18n import T
from lfphys.theories.models import free_electrons as FE

from .engine import wire as W

E = FE.E
#: the time positions of Explore's axis (s): 1, 2, 5 × 10ⁿ from 1 µs to 2000 s, with one minute and one hour
TIMES = sorted({round(m * 10.0 ** k, 12) for k in range(-6, 4) for m in (1.0, 2.0, 5.0)
                if m * 10.0 ** k <= 2000.0} | {60.0, 3600.0})
#: the magnetic fields of the Hall bench's axis (T)
FIELDS = [round(0.025 * k, 3) for k in range(13)]
#: the span of the log-log plot's curves (s) and their samples per decade
CURVE_SPAN = (1e-7, 1e4)
CURVE_PER_DECADE = 4
#: the flights' check (the second method): electrons and their time in mean free times
FLIGHT_N = 20_000
FLIGHT_TAUS = 2000.0
#: the Hall voltage's tolerance in the weak-field check (ω_c τ at the largest field)
WEAK_FIELD = 0.01

R_H_LABELS = {"measured": T("copper's measured coefficient (PHYWE)"), "free": T("the free-electron −1/(ne)")}

SCHEMA = Schema([
    Param("experiment", T("Experiment"), "select", "drift",
          options=[("drift", T("tagged electrons in a wire")), ("hall", T("the Hall voltage of a copper foil"))],
          help=T("Tagged electrons drifting and wandering in a long copper wire, or PHYWE's copper foil in a "
                 "magnetic field.")),
    Param("current", T("Current"), "float", 1.0, unit=T("A"), min=0.001, max=20.0,
          help=T("The steady current along the wire or the foil.")),
    Param("area_mm2", T("Cross-section"), "float", 1.0, unit=T("mm²"), min=0.05, max=10.0,
          help=T("The wire's cross-section (a round wire).")),
    Param("n_tagged", T("Tagged electrons"), "float", 1e8, min=1.0, max=1e12,
          help=T("How many electrons are tagged at one cross-section at t = 0 and followed.")),
    Param("temp_C", T("Wire's temperature"), "float", 20.0, unit=T("°C"), min=10.0, max=100.0,
          help=T("The wire is held at this temperature (its resistivity by the IEC coefficient 0.00393 per kelvin, "
                 "measured from 10 to 100 °C).")),
    Param("B_T", T("Magnetic field"), "float", 0.25, unit=T("T"), min=0.0, max=0.5,
          help=T("The field across the foil (the Hall bench).")),
    Param("r_h", T("Hall coefficient"), "select", "measured", options=list(R_H_LABELS.items()), standard="measured",
          help=T("Copper's coefficient as PHYWE measured it, or the free-electron model's −1/(ne) in its place "
                 "(modified physics).")),
], presets={
    "story": {"label": T("10⁸ tagged electrons, 1 A in 1 mm²"),
              "params": {"experiment": "drift", "current": 1.0, "area_mm2": 1.0, "n_tagged": 1e8}},
    "drift": {"label": T("Tagged electrons in a copper wire"),
              "params": {"experiment": "drift", "current": 1.0, "area_mm2": 1.0, "n_tagged": 1e10}},
    "hall": {"label": T("The Hall voltage of PHYWE's copper foil"),
             "params": {"experiment": "hall", "current": 10.0, "B_T": 0.25, "r_h": "measured"}},
})

MEASURABLES = [
    {"id": "t_s", "label": T("Time since the electrons were tagged"), "unit": "s"},
    {"id": "x_mean", "label": T("Mean displacement of the tagged electrons"), "unit": T("mm"), "sigma": "x_mean_sd",
     "ref": "drift_mm", "ref_label": T("drift v_d·t")},
    {"id": "x_mean_sd", "label": T("Spread of the mean, √(Var/N)"), "unit": T("mm")},
    {"id": "drift_mm", "label": T("Drift v_d·t"), "unit": T("mm")},
    {"id": "spread_mm", "label": T("One electron's spread √Var"), "unit": T("mm")},
    {"id": "v_d", "label": T("Drift velocity"), "unit": T("µm/s")},
    {"id": "ratio", "label": T("Drift ÷ spread of the mean"), "unit": ""},
    {"id": "q_c", "label": T("Charge through a cross-section, I·t"), "unit": T("C")},
    {"id": "per_m", "label": T("Conduction electrons per metre of wire"), "unit": T("10²² 1/m")},
    {"id": "i_a", "label": T("Ammeter"), "unit": T("A"), "sigma": "i_a_err"},
    {"id": "i_a_err", "label": T("Ammeter's accuracy"), "unit": T("A")},
    {"id": "d_mm", "label": T("Wire's diameter"), "unit": T("mm")},
    {"id": "vf_kms", "label": T("Fermi speed of the electrons"), "unit": T("km/s")},
    {"id": "b_t", "label": T("Magnetic field"), "unit": T("T")},
    {"id": "u_h", "label": T("Hall voltage"), "unit": T("µV"), "sigma": "u_h_err"},
    {"id": "u_h_err", "label": T("Hall voltmeter's accuracy"), "unit": T("µV")},
    {"id": "d_um", "label": T("Foil's thickness"), "unit": T("µm")},
    {"id": "r_h_set", "label": T("Hall coefficient of the set-up"), "unit": T("10⁻¹¹ m³/C")},
    {"id": "n_rh", "label": T("n read as −1/(e·R_H)"), "unit": T("10²⁸ m⁻³")},
    {"id": "n_atoms", "label": T("n, one electron per atom"), "unit": T("10²⁸ m⁻³")},
]
_DRIFT_IDS = ["t_s", "x_mean", "x_mean_sd", "drift_mm", "spread_mm", "v_d", "ratio", "q_c", "per_m", "i_a", "i_a_err",
              "d_mm", "vf_kms"]
_HALL_IDS = ["b_t", "u_h", "u_h_err", "i_a", "i_a_err", "d_um", "r_h_set", "n_rh", "n_atoms"]


def _r(x, digits: int = 7):
    """A number for a frame's JSON, to ``digits`` significant digits (None stays None)."""
    if x is None:
        return None
    x = float(x)
    return 0.0 if x == 0.0 else float(f"{x:.{digits}g}")


def _numbers(params) -> dict:
    """The wire's electron gas and current (``free_electrons.wire_numbers``) for the parameters."""
    metal = W.copper(float(params.get("temp_C", 20.0)))
    area = float(params.get("area_mm2", 1.0)) * 1e-6
    nums = FE.wire_numbers(metal, float(params["current"]), area)
    nums["metal"] = metal
    nums["area"] = area
    return nums


class Simulation(BaseSimulation):
    default_speed = 1e-6
    speed_range = (1e-9, 1e4)

    @classmethod
    def check_params(cls, params):
        if params.get("experiment", "drift") == "hall":
            if float(params["current"]) > W.HALL_PHYWE["I_max"]:
                raise Refusal(T("PHYWE's foil takes at most {i:g} A, and only for short periods",
                                i=W.HALL_PHYWE["I_max"]), T("lower the current"))
            if float(params["current"]) > 10.0:
                raise Refusal(T("The Fluke 87V's A input carries at most 10 A continuously (20 A for 30 s)"),
                              T("lower the current to 10 A or less"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.params = dict(params)
        self.mode = self.params.get("experiment", "drift")
        self.axis = False
        self.sent_steps = 0
        self.checked_shortest = math.inf
        if self.mode == "drift":
            self.nums = _numbers(self.params)
            key = {k: self.params[k] for k in ("experiment", "current", "area_mm2", "n_tagged", "temp_C")}
            self.key = key
            self.tagged = W.TaggedElectrons(float(self.params["n_tagged"]), self.nums, W.rng_for(seed, key))
            self.amm, self.amm_terminal = W.ammeter_reading(float(self.params["current"]))
        else:
            self.default_speed = 1.0
            self.n_atoms = FE.electron_density(W.copper(20.0))
            self.r_free = FE.hall_coefficient(self.n_atoms)
            self.r_h = W.HALL_PHYWE["R_H"] if self.params.get("r_h", "measured") == "measured" else self.r_free
            self.d = W.HALL_PHYWE["thickness"]
            self.amm, self.amm_terminal = W.ammeter_reading(float(self.params["current"]))
            self.B = float(self.params.get("B_T", 0.25))

    def engine_modules(self):
        return ["theories.models.free_electrons", "core.data:copper_iacs", "theories.models.instruments_electric"]

    # --- the axis (EX3 F-L1) ---------------------------------------------------------------------------------------
    def axis_values(self) -> list[float]:
        """The positions of an axis point: the times of the drift (s) or the fields of the Hall bench (T). A run
        that asks for them is an axis run: then the Hall bench's field is the position."""
        self.axis = True
        return list(TIMES) if self.mode == "drift" else list(FIELDS)

    # --- the header --------------------------------------------------------------------------------------------------
    def header(self):
        if self.mode == "hall":
            return self._hall_header()
        n = self.nums
        N = float(self.params["n_tagged"])
        tc = float(self.params.get("temp_C", 20.0))
        appr = [
            T("a long straight wire: the electrons far from its ends (in an hour one of them wanders about 12 m either "
              "way) and from its surface (the wire is {k:.3g} mean free paths across)",
              k=W.area_diameter(n["area"]) / n["mean_free_path"]),
            T("the engine's free-electron gas: a spherical Fermi surface, one isotropic relaxation time, one conduction "
              "electron per atom; the relaxation time from copper's measured resistivity"),
            T("each tagged electron moves at the Fermi speed between collisions, with the Fermi surface's "
              "relaxation time: a simplification of the Sommerfeld gas, whose electrons' speeds fill 0 … v_F (mean "
              "¾ v_F) and of which only those within about k_BT of the Fermi energy can scatter; D = v_F²τ/3 is the "
              "Fermi-surface electrons' diffusion constant, the one that enters the conductivity (σ = e²·g(E_F)·D)"),
            T("the wire held at {t:.4g} °C: its own heating by the current is not computed", t=tc),
            T("tagged electrons are a thought experiment: the electrons are indistinguishable"),
            T("each step of the electrons' paths, at least 1000 mean free times long, is drawn from the engine's normal "
              "law independently of the earlier steps (their correlation over one mean free time changes a variance by "
              "a relative τ/Δt, below 2.4·10⁻⁸ on the axis's shortest step)"),
            T("the current's noise is the Johnson–Nyquist noise of the whole wire, not a count of electrons crossing a "
              "plane: the tagged electrons' wandering does not make the current fluctuate"),
        ]
        h = {
            "title": T("Electrons in a wire: {i:g} A in {a:g} mm² of copper, {N:.3g} tagged",
                       i=float(self.params["current"]), a=float(self.params["area_mm2"]), N=N),
            "text": T("A steady current flows in a long copper wire. At t = 0 the electrons at one cross-section are "
                      "tagged and followed by the engine's free-electron model: each one moves at the Fermi speed in a "
                      "random direction between collisions (the model's simplification: a Fermi-surface electron) and "
                      "drifts against the current by v_d = I/(n e A). The "
                      "histogram is of the tagged electrons' displacements along the wire (up to 10⁶ of them), the "
                      "curve the law they are drawn from, and the mean is of all N."),
            "mode": "drift",
            "wire": {"I": float(self.params["current"]), "A_mm2": float(self.params["area_mm2"]),
                     "d_mm": W.area_diameter(n["area"]) * 1e3, "n": n["n"], "v_F": n["v_F"], "tau": n["tau"],
                     "mfp": n["mean_free_path"], "D": n["D"], "v_d": n["v_d"], "field": n["field"],
                     "per_m": n["electrons_per_metre"], "C_per_m": n["charge_per_metre"], "T_C": tc,
                     "E_F_eV": n["E_F_eV"]},
            "N": N, "kept": int(self.tagged.M), "ticks": N <= W.TICKS_MAX, "bins": W.BINS,
            "measurables": [m for m in MEASURABLES if m["id"] in _DRIFT_IDS],
            "units": {"t": T("s")}, "actions": [], "approximations": appr,
        }
        lo, hi = (math.log10(x) for x in CURVE_SPAN)
        ts = np.logspace(lo, hi, int(round((hi - lo) * CURVE_PER_DECADE)) + 1)
        mom = FE.displacement_moments(ts, n["tau"], n["v_F"], n["v_d"])
        sd1 = np.sqrt(mom["var_parallel"])
        curves = np.column_stack([np.log10(ts), np.log10(np.abs(n["v_d"]) * ts), np.log10(sd1),
                                  np.log10(sd1 / math.sqrt(N))]).astype(np.float32)
        return h, {"curves": curves.ravel()}

    def _hall_header(self):
        free = self.params.get("r_h", "measured") != "measured"
        appr = [
            T("the coefficient: PHYWE's measured value for its copper foil at room temperature, the same at every "
              "current and field (the weak-field regime: ω_c τ ≤ 1.3·10⁻³ at 0.3 T)"),
            T("the bench's parasitic voltages (the contacts' offset, thermal and induced voltages, which PHYWE's "
              "procedure compensates) and the amplifier's noise and gain error are not modelled: no source read gives "
              "them; the foil's heating by the current is not computed"),
            T("the amplifier's output read by a Fluke 87V by its manual (PHYWE's multimeter's specification was not "
              "read); the teslameter's accuracy was not read: half its division is its error"),
        ]
        if free:
            appr.append(T("the free-electron coefficient −1/(ne) in place of copper's measured one: a model of copper, "
                          "not copper"))
        h = {
            "title": T("The Hall voltage of a copper foil: {i:g} A, {c}", i=float(self.params["current"]),
                       c=R_H_LABELS[self.params.get("r_h", "measured")]),
            "text": T("PHYWE's copper foil, 18 µm thick, carries a current along it in a magnetic field across it. "
                      "The Lorentz force pushes the electrons to one edge until the transverse field holds them: the "
                      "Hall voltage V_H = R_H·I·B/d, amplified 10⁵ times and read by a multimeter."),
            "mode": "hall",
            "foil": {"d_um": self.d * 1e6, "R_H": self.r_h, "R_free": self.r_free, "n_atoms": self.n_atoms,
                     "I": float(self.params["current"]), "gain": W.HALL_PHYWE["gain"], "free": free,
                     "B_max": FIELDS[-1]},
            "measurables": [m for m in MEASURABLES if m["id"] in _HALL_IDS],
            "units": {"t": T("T") if self.axis else T("s")}, "actions": [], "approximations": appr,
        }
        if free:
            h["modifications"] = SCHEMA.modifications(self.params)
        return h, {}

    # --- checks ------------------------------------------------------------------------------------------------------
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
        if self.mode == "hall":
            self._hall_checks()
            return
        n = self.nums
        # the second method: the exact flights of FLIGHT_N electrons for FLIGHT_TAUS mean free times against the normal
        # law's exact variances (an independent random stream of this set-up)
        tf = FLIGHT_TAUS * n["tau"]
        rng = W.rng_for(self.seed, self.key, "flights")
        acc = n["v_d"] / n["tau"]
        xyz = FE.flights(tf, FLIGHT_N, n["tau"], n["v_F"], acc, rng)
        mom = FE.displacement_moments(tf, n["tau"], n["v_F"], n["v_d"])
        k = float(mom["excess_kurtosis"])
        se = math.sqrt((2.0 + k) / (FLIGHT_N - 1))
        s_par = float(np.var(xyz[:, 0], ddof=1))
        self._check("flights_par", T("tagged electron's variance along the wire, by exact flights"), s_par,
                    mom["var_parallel"], T("m²"), 5.0 * se,
                    T("{n:d} electrons' exact flights (a Poisson clock of mean τ, each flight at v_F in a random "
                      "direction, accelerated by the field) for {k:g} τ = {t:.3g} s, against the normal law's exact "
                      "variance; tolerance five standard errors of a sample variance, {e:.2g} %", n=FLIGHT_N,
                      k=FLIGHT_TAUS, t=tf, e=500.0 * se))
        se2 = math.sqrt((2.0 + k) / (2 * FLIGHT_N - 1))
        s_perp = float(np.var(xyz[:, 1:].ravel(), ddof=1))
        self._check("flights_perp", T("tagged electron's variance across the wire, by exact flights"), s_perp,
                    mom["var_perp"], T("m²"), 5.0 * se2,
                    T("the same flights' two transverse components, against the exact variance without the drift; "
                      "tolerance five standard errors, {e:.2g} %", e=500.0 * se2))
        g = 3.0 * n["n"] / (2.0 * n["E_F"])
        self._check("einstein", T("conductivity by Einstein's relation e²·g(E_F)·D"), E * E * g * n["D"],
                    1.0 / n["metal"].resistivity, T("S/m"), 1e-12,
                    T("the density of states at the Fermi level g = 3n/(2E_F) times e² and the diffusion constant, "
                      "against 1/ρ, the measured resistivity it came from (an identity of the model)"), info=True)
        self._check("drift_two_ways", T("drift velocity as mobility × field"), -n["mobility"] * n["field"], n["v_d"],
                    T("m/s"), 1e-12, T("−µE with µ = eτ/m and E = ρJ, against I/(nqA) (an identity of the model)"),
                    info=True)
        dd = W.area_diameter(n["area"])
        self._check("wire_vs_path", T("wire's diameter in mean free paths"), dd / n["mean_free_path"], None, "", None,
                    T("the bulk resistivity holds in a wire far wider than the mean free path ({l:.3g} nm); a thin "
                      "film or a nanowire would need its surface scattering", l=n["mean_free_path"] * 1e9),
                    ok=dd / n["mean_free_path"] > 1e3)
        self._check("fermi_vs_classical", T("Fermi speed ÷ Drude's classical thermal speed"),
                    n["v_F"] / n["classical_thermal_speed"], None, "", None,
                    T("v_F = {v:.4g} km/s against √(3k_BT/m) = {c:.4g} km/s at {T_K:.5g} K: the conduction electrons "
                      "move at the Fermi speed, not at a thermal speed", v=n["v_F"] / 1e3,
                      c=n["classical_thermal_speed"] / 1e3, T_K=n["metal"].temperature), info=True)

    def _hall_checks(self):
        bmax = FIELDS[-1]
        wct = FE.cyclotron_parameter(bmax, FE.relaxation_time(self.n_atoms, W.copper(20.0).resistivity))
        self._check("weak_field", T("ω_c·τ at the largest field"), wct, None, "", None,
                    T("eBτ/m at {b:g} T with copper's relaxation time: below {w:g}, an electron is scattered long "
                      "before it turns, so the Hall coefficient is the weak-field one", b=bmax, w=WEAK_FIELD),
                    ok=wct < WEAK_FIELD)
        i = float(self.params["current"])
        vh = FE.hall_voltage(i, bmax, self.d, self.r_h)
        j = i / (self.d * 0.01)  # any width: E_y·w = R_H·(I/(w·d))·B·w
        vh2 = FE.hall_field(j, bmax, self.r_h) * 0.01
        self._check("hall_two_ways", T("Hall voltage as the transverse field × the width"), vh2, vh, T("V"), 1e-12,
                    T("E_y = R_H·J·B times the width, against R_H·I·B/d (an identity)"), info=True)
        if self.params.get("r_h", "measured") != "measured":
            tau = FE.relaxation_time(self.n_atoms, W.copper(20.0).resistivity)
            rho = FE.drude_resistivity_tensor(self.n_atoms, tau, bmax)
            self._check("drude_tensor", T("ρ_yx from Drude's steady state in the field"), rho[1, 0],
                        self.r_free * bmax, T("Ω·m"), 1e-12,
                        T("the steady state m·v/τ = q(E + v × B) solved for the resistivity tensor, against "
                          "B/(nq) (the free-electron coefficient)"), info=True)
        self._check("coefficient", T("copper's measured Hall coefficient ÷ the free-electron −1/(ne)"),
                    W.HALL_PHYWE["R_H"] / self.r_free, None, "", None,
                    T("PHYWE's −(0.554 ± 0.004)·10⁻¹⁰ m³/C against −1/(ne) = {r:.4g}·10⁻¹⁰ m³/C with one electron per "
                      "atom: n read from the measured coefficient is {k:.3f} times the atoms' number; the Fermi "
                      "surface of copper is not a sphere", r=self.r_free * 1e10, k=self.r_free / W.HALL_PHYWE["R_H"]),
                    info=True)
        out = W.hall_output_reading(vh, W.HALL_PHYWE["gain"])
        self._check("meter_range", T("amplifier's output at the largest field on the multimeter"),
                    out.value, None, T("V"), None,
                    T("{v:.4g} V on its {r:g} V range: read, not overloaded", v=out.value, r=out.range),
                    ok=out.shown is not None)

    # --- time --------------------------------------------------------------------------------------------------------
    def advance(self, t_target):
        self.t = float(t_target)
        if self.mode == "hall":
            if self.axis:
                self.B = self.t
            return
        tg = self.tagged
        if self.t > tg.t and tg.can_step(self.t):
            tg.step(self.t)
            self.emit({"type": "mean", "t": tg.t, "x": tg.mean, "sd": tg.mean_sd})
            if tg.shortest < self.checked_shortest:
                self.checked_shortest = tg.shortest
                self._check("normal_law", T("shortest step of the electrons' paths, in mean free times"),
                            tg.shortest / tg.tau, None, "", None,
                            T("the engine's normal law of a tagged electron holds from 1000 mean free times on (its "
                              "excess kurtosis −1.2τ/t)"), ok=tg.shortest >= FE.MIN_COLLISIONS * tg.tau)

    def max_step(self):
        return None

    # --- frames ------------------------------------------------------------------------------------------------------
    def frame(self):
        if self.mode == "hall":
            return self._hall_frame()
        tg, n = self.tagged, self.nums
        ts = tg.t
        meas = {"t_s": _r(ts, 9), "v_d": _r(n["v_d"] * 1e6), "q_c": _r(float(self.params["current"]) * ts),
                "per_m": _r(n["electrons_per_metre"] / 1e22), "i_a": self.amm.shown, "i_a_err": _r(self.amm.err_high, 3),
                "d_mm": _r(W.area_diameter(n["area"]) * 1e3), "vf_kms": _r(n["v_F"] / 1e3),
                "drift_mm": _r(n["v_d"] * ts * 1e3)}
        meta = {"ts": ts, "mode": "drift"}
        blobs = {}
        if tg.steps:
            sd1 = math.sqrt(tg.var)
            half = W.nice_ceil(4.5 * sd1 + abs(n["v_d"]) * ts)
            counts, law, outside = tg.histogram(half)
            meta.update({"half": half, "outside": outside, "mean": tg.mean, "mean_sd": tg.mean_sd, "sd1": sd1})
            blobs = {"hist": counts.astype(np.float32), "law": law.astype(np.float32)}
            if tg.N <= W.TICKS_MAX:
                blobs["ticks"] = tg.kept.astype(np.float32)
            meas.update({"x_mean": _r(tg.mean * 1e3), "x_mean_sd": _r(tg.mean_sd * 1e3, 4),
                         "spread_mm": _r(sd1 * 1e3), "ratio": _r(abs(n["v_d"]) * ts / tg.mean_sd, 4)})
        meta["meas"] = {k: v for k, v in meas.items() if v is not None}
        return meta, blobs

    def _hall_frame(self):
        i = float(self.params["current"])
        vh = FE.hall_voltage(i, self.B, self.d, self.r_h)
        out = W.hall_output_reading(vh, W.HALL_PHYWE["gain"])
        g = W.HALL_PHYWE["gain"]
        u = None if out.shown is None else out.shown / g * 1e6
        meas = {"b_t": _r(self.B, 6), "u_h": _r(u, 7), "u_h_err": _r(out.err_high / g * 1e6, 3),
                "i_a": self.amm.shown, "i_a_err": _r(self.amm.err_high, 3), "d_um": _r(self.d * 1e6),
                "r_h_set": _r(self.r_h * 1e11), "n_rh": _r(-1.0 / (E * self.r_h) / 1e28),
                "n_atoms": _r(self.n_atoms / 1e28)}
        meta = {"mode": "hall", "B": self.B, "V_H": vh, "out_V": out.value, "range_V": out.range,
                "meas": {k: v for k, v in meas.items() if v is not None}}
        return meta, {}

    # --- Lab work's computed values ------------------------------------------------------------------------------------
    @classmethod
    def lab_reference(cls, step_id, fixed, values, reference=None):
        """The world's computed values for the lab's laws (the drawer's «Computed for this bench», never beside the
        student's fit): part 1 the slope of the mean displacement against I·t/A, 1/(nq) with the engine's n; part 2 the
        slope of the Hall voltage against I·B/d, R_H measured (PHYWE) or −1/(ne)."""
        n = FE.electron_density(W.copper(20.0))
        if step_id == "drift" and reference == "inv_nq":
            v = 1e12 / (n * -E)
            return {"value": v, "unit": "mm·mm²/kC", "label": T("slope of ⟨x⟩ against I·t/A: 1/(nq)"),
                    "how": T("the engine's n = ρ_m·N_A/M = {n:.4g}·10²⁸ m⁻³ for copper (one electron per atom) and "
                             "q = −e: 1/(nq) = {r:.4g}·10⁻¹¹ m³/C, in the table's units mm per kC/mm²", n=n / 1e28,
                             r=1e11 / (n * -E)),
                    "kind": "closed form"}
        if step_id == "hall" and reference == "slope_measured":
            v = W.HALL_PHYWE["R_H"] * 1e12
            return {"value": v, "unit": "µV·µm/(A·T)", "label": T("slope of U_H against I·B/d, copper's measured R_H"),
                    "how": T("V_H = R_H·I·B/d with PHYWE's measured R_H = −(0.554 ± 0.004)·10⁻¹⁰ m³/C, in the table's "
                             "units µV per A·T/µm; n read from it as −1/(e·R_H) = {n:.4g}·10²⁸ m⁻³",
                             n=-1.0 / (E * W.HALL_PHYWE["R_H"]) / 1e28),
                    "kind": "closed form"}
        if step_id == "hall" and reference == "slope_free":
            v = 1e12 / (n * -E)
            return {"value": v, "unit": "µV·µm/(A·T)",
                    "label": T("slope of U_H against I·B/d, the free-electron −1/(ne)"),
                    "how": T("V_H = R_H·I·B/d with the free-electron R_H = −1/(ne) = {r:.4g}·10⁻¹¹ m³/C (n = "
                             "{n:.4g}·10²⁸ m⁻³, one electron per atom), in the table's units", r=1e11 / (n * -E),
                             n=n / 1e28),
                    "kind": "closed form"}
        raise ValueError(T("no law {ref} for the step {step}", ref=str(reference), step=step_id))


# --- the screens (design §4.2) --------------------------------------------------------------------------------------
_TAGGED = ["1", "1e2", "1e4", "1e6", "1e8", "1e10"]
_TAGGED_CONTROL = {"id": "tagged", "label": T("Tagged electrons"), "values": _TAGGED,
                   "labels": [T("1 electron"), T("10² electrons"), T("10⁴ electrons"), T("10⁶ electrons"),
                              T("10⁸ electrons"), T("10¹⁰ electrons")],
                   "sets": {"n_tagged": [float(x) for x in _TAGGED]}, "default": "1e10"}
_TIME_AXIS = {"label": T("Time"), "unit": T("s"), "measurable": "t_s"}
_FIELD_AXIS = {"label": T("Magnetic field"), "unit": T("T"), "measurable": "b_t"}
_COEF = {"id": "coef", "label": T("Hall coefficient"), "values": ["measured", "free"],
         "labels": [R_H_LABELS["measured"], R_H_LABELS["free"]], "sets": {"r_h": ["measured", "free"]},
         "default": "measured"}

INSTRUMENTS = {
    "clock": {"kind": "readout", "label": T("Clock: the time since the electrons were tagged"), "unit": "s",
              "division": 1e-6, "error": 0.0, "error_note": T("the thought experiment's clock: the moment shown"),
              "reads": "t_s"},
    "tracker": {"kind": "readout", "label": T("Mean displacement of the tagged electrons, ± the spread of the mean"),
                "unit": "mm", "division": 1e-9, "reads": "x_mean", "sigma": "x_mean_sd"},
    "micrometer": {"kind": "readout", "label": T("Micrometer on the wire's diameter"), "unit": "mm",
                   "division": 0.01, "error": 0.005, "reads": "d_mm"},
    "ammeter": {"kind": "readout", "label": T("Ammeter (Fluke 87V, current input)"), "unit": "A",
                "division": 0.0001, "reads": "i_a", "sigma": "i_a_err"},
    "fermi": {"kind": "readout", "label": T("Speed of an electron between collisions in the model (the Fermi speed: a Fermi-surface electron)"),
              "unit": "km/s", "division": 1.0, "error": 0.0,
              "error_note": T("the model's Fermi speed ħ(3π²n)^⅓/m, computed from copper's density"), "reads": "vf_kms"},
    "teslameter": {"kind": "readout", "label": T("Teslameter"), "unit": "T", "division": 0.001,
                   "error_note": T("the teslameter's own accuracy was not read: half its division"), "reads": "b_t"},
    "hall_v": {"kind": "readout", "label": T("Hall voltmeter (amplifier ×10⁵ and a Fluke 87V)"), "unit": "µV",
               "division": 0.001, "reads": "u_h", "sigma": "u_h_err"},
    "foil": {"kind": "readout", "label": T("Foil's thickness"), "unit": "µm", "division": 1.0, "error": 0.0,
             "error_note": T("the sample's thickness as PHYWE gives it"), "reads": "d_um"},
}

# The texts of STEPS and WORKSHEET (titles, goals, hints, the task sheet's goal, bench, procedure, record and variants)
# and their translations in locales/ are Site Materials: CC BY-NC-SA 4.0 (LICENSE.md §1 item 8, §9). The code and the
# other data around them stay under LicenseRef-lfphys-Research-1.0.
STEPS = [
    {"id": "drift", "atlas": "explore", "title": T("n from the mean drift"),
     "goal": T("Find the density of conduction electrons n from the mean displacement of tagged electrons: choose the "
               "current, the wire and how many electrons are tagged, move the time and read the mean displacement with "
               "its spread, the time, the current and the wire's diameter."),
     "hint": T("n = I·t/(e·|⟨x⟩|·A); the cross-section from the diameter, the charge per area I·t/A and n are columns of "
               "the table; try one electron, a few, and many, short times and long"),
     "instruments": ["clock", "tracker", "micrometer", "ammeter", "fermi"],
     "columns": [{"id": "t", "label": T("t, s"), "from": "clock"},
                 {"id": "x", "label": T("⟨x⟩, mm"), "from": "tracker"},
                 {"id": "d", "label": T("d, mm"), "from": "micrometer"},
                 {"id": "I", "label": T("I, A"), "from": "ammeter"},
                 {"id": "vF", "label": T("v_F, km/s"), "from": "fermi"},
                 {"id": "A", "label": T("A = π·d²/4, mm²"), "expr": "pi * d^2 / 4"},
                 {"id": "qA", "label": T("I·t/A, kC/mm²"), "expr": "I * t / A / 1000"},
                 {"id": "v", "label": T("v = ⟨x⟩/t, mm/s"), "expr": "x / t"},
                 {"id": "n", "label": T("n = −I·t/(e·⟨x⟩·A), 10²⁸ m⁻³"), "expr": "-qA / (0.001602176634 * x)"},
                 {"id": "Ar", "label": T("A = π·d², mm²"), "expr": "pi * d^2"},
                 {"id": "nr", "label": T("n with A = π·d², 10²⁸ m⁻³"), "expr": "-I * t / Ar / 1000 / (0.001602176634 * x)"},
                 {"id": "nF", "label": T("n = I/(e·v_F·A), 10²⁸ m⁻³"), "expr": "I / (1602176.634 * vF * A)"}],
     "plot": {"x": "qA", "y": "x", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "qA", "y": "x", "model": "line0", "quantity": "slope", "label": T("slope of ⟨x⟩ against I·t/A: 1/(nq)"),
               "unit": "mm·mm²/kC", "reference": "inv_nq"}],
     "readouts": ["x_mean", "spread_mm", "ratio"]},
    {"id": "hall", "title": T("n from the Hall voltage"),
     "goal": T("Find n from the Hall voltage of a copper foil: set the current, move the field and read the Hall "
               "voltage, the current, the field and the foil's thickness."),
     "hint": T("V_H = R_H·I·B/d with R_H = 1/(nq) for one kind of carrier; I·B/d and n = −I·B/(e·d·U_H) are columns of "
               "the table; compare copper's measured coefficient with the free-electron one"),
     "preset": "hall", "fixed": {},
     "controls": [{"param": "current", "values": [1.0, 2.5, 5.0, 7.5, 10.0], "default": 10.0, "label": T("Current"),
                   "unit": T("A")}, dict(_COEF)],
     "time": "axis", "axis": _FIELD_AXIS, "stop": {"frames": "all"},
     "instruments": ["ammeter", "teslameter", "foil", "hall_v"],
     "columns": [{"id": "I", "label": T("I, A"), "from": "ammeter"},
                 {"id": "B", "label": T("B, T"), "from": "teslameter"},
                 {"id": "d", "label": T("d, µm"), "from": "foil"},
                 {"id": "U", "label": T("U_H, µV"), "from": "hall_v"},
                 {"id": "X", "label": T("I·B/d, A·T/µm"), "expr": "I * B / d"},
                 {"id": "R", "label": T("R_H = U_H/(I·B/d), 10⁻¹² m³/C"), "expr": "U / X"},
                 {"id": "n", "label": T("n = −I·B/(e·d·U_H), 10²⁸ m⁻³"), "expr": "-X / (0.001602176634 * U)"}],
     "plot": {"x": "X", "y": "U", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "X", "y": "U", "model": "line0", "quantity": "slope",
               "label": T("slope of U_H against I·B/d, copper's measured R_H"), "unit": "µV·µm/(A·T)",
               "reference": "slope_measured"},
              {"x": "X", "y": "U", "model": "line0", "quantity": "slope",
               "label": T("slope of U_H against I·B/d, the free-electron −1/(ne)"), "unit": "µV·µm/(A·T)",
               "reference": "slope_free"}],
     "readouts": ["u_h", "r_h_set", "n_rh", "n_atoms"]},
]

WORKSHEET = {
    "basis": [
        {"text": T("The free-electron model: the current density of n electrons per unit volume drifting at δv, and "
                   "conduction by the electrons at the Fermi surface"),
         "source": "King Saud University, Physics, lecture notes «Chapter 6: The Free Electron Model», lecture 3, "
                   "eqs. (11)–(13)",
         "quote": "If we assume that the metal contains n electrons per unit volume, then the current density is given "
                  "by the following relation", "quote_lang": "en"},
        {"text": T("The Hall effect in a copper foil on PHYWE's bench: the Hall voltage against the current and the "
                   "field, and the Hall coefficient"),
         "source": "PHYWE, «Hall effect in metals», Laboratory Experiments Physics, LEP 5.3.03",
         "quote": "The Hall effect in thin zinc and copper foils is studied and the Hall coefficient determined.",
         "quote_lang": "en"}],
    "goal": T("Find the density of conduction electrons in copper twice: from the mean drift of tagged electrons and "
              "from the Hall voltage, and compare both with one electron per atom"),
    "bench": [T("Part 1: a long copper wire of 0.5, 1 or 2.5 mm² carries 0.1, 1 or 10 A; 1 to 10¹⁰ electrons are tagged "
                "at one cross-section and followed from 1 µs to 1 h; a clock, the mean displacement with the spread "
                "of the mean, a micrometer, a Fluke 87V ammeter and the electrons' Fermi speed."),
              T("Part 2: PHYWE's copper foil, 18 µm thick, carries 1 to 10 A in a field of 0 to 0.3 T; a teslameter, a "
                "Fluke 87V ammeter and the Hall voltmeter (an amplifier ×10⁵ and a Fluke 87V); copper's measured "
                "coefficient or the free-electron one.")],
    "procedure": [T("Part 1: for several set-ups and times read the mean displacement, the time, the current and the "
                    "diameter; plot ⟨x⟩ against I·t/A and fit a line through the origin; its slope is 1/(nq)."),
                  T("Part 2: at a fixed current read the Hall voltage at several fields, and at a fixed field at "
                    "several currents; plot U_H against I·B/d; its slope is R_H, and n = −1/(e·R_H).")],
    "record": [T("the table of your readings with their errors and the set-up of each row"),
               T("each fit: the model, the rows used, the slope with its error, χ² and p"),
               T("n from each part, and your reasons for the rows you used")],
    "record_rows": 10,
    "variants": [
        {"id": "few", "label": T("Few electrons: 10⁶ for one second"),
         "values": {"drift": {"current": 1.0, "area_mm2": 1.0, "tagged": "1e6"}},
         "text": {"goal": T("Find n from 10⁶ tagged electrons at 1 A in 1 mm², and say from how many it can be found")}},
        {"id": "phywe", "label": T("PHYWE's measurement: 10 A, copper's coefficient"),
         "steps": ["hall"], "values": {"hall": {"current": 10.0, "coef": "measured"}},
         "text": {"goal": T("Repeat PHYWE's measurement of copper's Hall coefficient at 10 A and find n from it")}},
    ],
}

VIZ = {
    "id": "u46_electrons_in_wire",
    "title": T("Electrons in a wire: I = nqvA"),
    "summary": T("A current in a copper wire from its electrons: their number per cubic metre, their charge, their "
                 "drift of micrometres per second and their wandering at the Fermi speed, followed for tagged "
                 "electrons; and the density read again from the Hall voltage of a copper foil."),
    "purpose": T("Shows why one electron's path says nothing about the current and the mean of many does, how many "
                 "are needed for how long, and how the Hall voltage of real copper departs from the free-electron "
                 "model."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "university",
    "section": "electromagnetism",
    "ui": "standard",
    "teaser": T("74 µm a second along the wire, 20 cm either way at random: the current is the mean of 10¹⁰"),
    # EX4 (I4): the planned ids S24, S25, S27 replaced by their worlds, and s46 (which lists u46)
    "related": ["s24_ohms_law", "s25_connections", "s27_emf_internal_resistance", "S28", "s46_oscillating_circuit",
                "U12", "p06", "s26_lamp_circuit", "s32_ac_filter", "u45_power_electronics", "r14_long_circuit"],
    "courses": [{"text": T("N. W. Ashcroft, N. D. Mermin, Solid State Physics (1976)"), "chapters": "1–2"},
                {"text": T("E. M. Purcell, D. J. Morin, Electricity and Magnetism, 3rd ed. (2013)"), "chapters": "4"}],
    "recordings": [
        {"id": "story", "preset": "story", "seconds": 40, "fps": 8, "speed": None, "seed": 1, "poster": 27.0,
         "script": [{"at": 6.0, "cmd": "speed", "args": {"value": 1e-3}},
                    {"at": 12.0, "cmd": "speed", "args": {"value": 0.1}},
                    {"at": 22.0, "cmd": "speed", "args": {"value": 3.0}},
                    {"at": 30.0, "cmd": "speed", "args": {"value": 119.0}}],
         "captions": [
             {"at": 0.0, "text": T("1 A flows in 1 mm² of copper. 10⁸ of its conduction electrons are tagged where "
                                   "they are now, and followed.")},
             {"at": 3.0, "text": T("In a microsecond each one has wandered about 0.2 mm either way, at 1570 km/s "
                                   "between collisions 24 fs apart; the current has moved them 74 pm."), "hold": 2.0},
             {"at": 12.0, "text": T("In a second: the drift is 74 µm against the current, while each electron "
                                    "wanders 0.2 m either way. One electron's path shows nothing of the current.")},
             {"at": 22.0, "text": T("The mean of all 10⁸ is spread only 20 µm after a second: the drift of 74 µm already "
                                    "stands out of it, and more so later, the spread growing as √t, the drift as t.")},
             {"at": 30.0, "text": T("Faster now, about two minutes a second. At twenty minutes the mean has drifted "
                                    "89 mm, its spread 0.7 mm; each electron wanders about 7 m either way.")}],
         "quantize": {"frame.hist": "u16", "frame.law": "u16", "frame.ticks": "u16"}},
    ],
    "screens": [
        {"id": "watch", "kind": "watch", "recording": "story"},
        {"id": "explore", "kind": "explore", "label": T("Drift and diffusion"), "preset": "drift", "fixed": {},
         "controls": [{"param": "current", "values": [0.1, 1.0, 10.0], "default": 1.0, "label": T("Current"),
                       "unit": T("A")},
                      {"param": "area_mm2", "values": [0.5, 1.0, 2.5], "default": 1.0, "label": T("Cross-section"),
                       "unit": T("mm²")},
                      dict(_TAGGED_CONTROL)],
         "time": "axis", "axis": _TIME_AXIS, "stop": {"frames": "all"},
         "quantize": {"frame.hist": "u16", "frame.law": "u16", "frame.ticks": "u16"},
         "overlays": ["law", "plot"], "traces": 0,
         "readouts": ["x_mean", "spread_mm", "v_d", "ratio", "q_c", "per_m"]},
        {"id": "lab", "kind": "lab", "instruments": INSTRUMENTS, "steps": STEPS, "worksheet": WORKSHEET},
    ],
}
