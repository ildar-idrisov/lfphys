# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""A resistance wire heated by its current in still air (EX4 design §2.3, §2.7, step E-W): the wires of 3B
Scientific's resistance apparatus 1009949 (constantan as ISOTAN, brass as CuZn37), and copper wires (Cu-ETP; AB3 design
S30 §3, step E-LOR: the wire pushed by a magnet's field, ``lfphys/sources/explore_AB3_2026-12-25_design.md``).

**The law.** The wire's mean temperature T is the device's internal unknown (the circuit's element interface of
``lfphys.theories.models.circuit_devices``: rows ``f + dq/dt = 0``):

    d/dt H(T) = v·i − P_conv(T) − P_rad(T) − P_end(T),      i = v / R(T),

* H(T) = m·[h(T) − h(T_a)], m = ρ_alloy·πd²/4·l: ISOTAN's specific heat at +20 °C (the only printed value) as a
  constant, CuZn37's fitted to the DKI's true and mean specific heats, copper's linear between the DKI's values
  (``lfphys.core.data_alloys``);
* R(T) = R20·r(T): ISOTAN's curve 1 (or a straight line of a chosen coefficient, the band's ends), CuZn37's coefficient
  0.0017 K⁻¹ to 100 °C and its 200 °C resistivity above, copper's 0.00393 K⁻¹ (``core.data_alloys``);
* P_conv = π l k_f Nu (T − T_a): natural convection from a horizontal isothermal cylinder in unbounded still air,
  Nu(Ra, Pr) by Churchill and Chu's correlation (the default: their equation for all Ra; the laminar one, Kuehn and
  Goldstein's and Morgan's for comparison), Ra = g β (T − T_a) d³/(ν α) with the air's properties at the film
  temperature (T + T_a)/2 and β = 1/T_film (ideal gas) (``core.data_alloys.air_at``);
* P_rad = ε σ π d l (T⁴ − T_a⁴): grey radiation to surroundings at the air's temperature, ε a band (no wire data;
  copper has its own, 0.02 polished to 0.76 black);
* P_end: heat conducted along the wire into its two terminals, held at the air's temperature (the 4 mm sockets on the
  apparatus's metal base taken as ideal heat sinks). Modelled by the steady fin solution of the linearised wire: with
  the lateral loss per length and kelvin H = (P_conv + P_rad)/(l (T − T_a)) (the secant at the present mean
  temperature), m_f = √(H/(k A)), x = m_f l/2, a uniformly heated wire whose ends are held at T_a has a mean excess
  temperature θ̄ = θ∞ (1 − tanh x / x) and loses 2 k A m_f θ∞ tanh x through its ends, so
  P_end = G_end (T − T_a), G_end = 2 k A m_f tanh x / (1 − tanh x / x) (→ 12 k A / l for a short wire). The profile is
  taken as quasi-steady during a transient (the end zones, ~1/m_f long, settle with the wire's own time constant) and
  the temperature dependence of the heating along the wire is left out of m_f (tests: against the nonlinear 1-D
  boundary-value problem the mean temperature rise is within 0.2 % and R within 0.012 % for the bench's wires, while
  the end losses themselves lower the rise by 0.9–3.7 %; a copper wire of 0.376 mm at 6 A, 5–30 cm long, whose ends
  matter much more: within 1.5 % and 0.3 %).

The steady state (``steady``) is the root of the energy balance; the small-signal time constant (``time_constant``)
is C/(dP_loss/dT − I² dR/dT) at a constant current and C/(dP_loss/dT + U² R'/R²) at a constant voltage.

**The circuit's ledger** (review R-E4a W1). The circuit books the wire's electric power v·i as dissipated
(``dissipated_power``) and the wire stores no electric or magnetic energy, so its row in the run's ledger balances
identically (relative 0): it cannot catch an error in the thermal balance. That balance is checked separately — the
transient against an independent Radau integration of the same equation (1e-4 K) and the steady state against an
energy balance computed beside it (tests). A world that shows the ledger for this element says so.
"""

from __future__ import annotations

import math

import numpy as np
from scipy import constants as sc

from lfphys.codes import coded
from lfphys.core import data as D
from lfphys.core import data_alloys as A
from lfphys.i18n import T
from lfphys.theories.models.circuit_devices import Device

ABOUT = {
    "layer": "theories", "kind": "model",
    "title": T("A resistance wire heated by its current (constantan, brass, copper)"),
    "statement": T("The wire's mean temperature as a state: its heat capacity from the alloy's density and specific "
                   "heat, heated by its current and cooled by natural convection (Churchill and Chu's correlation "
                   "for a horizontal cylinder, the air's properties at the film temperature), by grey radiation and "
                   "by conduction to its terminals (the steady fin solution); its resistance R(T) from the alloy's "
                   "data sheet. The wires of 3B Scientific's resistance apparatus 1009949: constantan (ISOTAN) 1.0, "
                   "0.7 (two), 0.5 and 0.35 mm and brass (CuZn37) 0.5 mm, each 1 m long; copper wires (Cu-ETP) of "
                   "any diameter and length."),
    "validity": T("a straight horizontal wire in still, unbounded air at atmospheric pressure, far from other "
                  "bodies (the apparatus's base and the neighbouring wires are not modelled); one temperature for "
                  "the whole wire, the end losses from the fin solution taken as quasi-steady; the correlation's "
                  "own spread (at the bench's Rayleigh numbers, 0.01–10, the published correlations give Nu from "
                  "14 % below to 31 % above Churchill and Chu's: computed); the emittance a band 0.03–0.56 (copper 0.02–0.76); ISOTAN's "
                  "resistance curve to +300 °C and its reference values to +500 °C, CuZn37's to 200 °C, copper's data "
                  "to 300 °C; no thermal expansion of the dimensions; "
                  "constantan as ISOTAN and brass as CuZn37 (the apparatus states only «constantan» and «brass»)"),
    "basis": ["Churchill and Chu, Int. J. Heat Mass Transfer 18, 1049 (1975), as printed by Lienhard and Lienhard, "
              "A Heat Transfer Textbook, 6th ed. (v6.00, 2024), eqs. (8.28), (8.29)",
              "Cieśliński, Smolen and Sawicka, Energies 14, 559 (2021), Table 1 (Morgan; Kuehn and Goldstein)",
              T("3B Scientific: resistance apparatus 1009949 (product page)"),
              T("the alloys and air: lfphys.core.data_alloys")],
    "conflicts": [T("an empirical correlation for an isolated isothermal cylinder (Churchill and Chu fitted it to "
                    "data over more than twenty decades of Ra; at Ra between 0.01 and 10 their own laminar equation "
                    "gives 8–14 % less, Morgan's up to 25 % and Kuehn and Goldstein's 26–31 % more, so the wire's "
                    "temperature rise is uncertain by some −20 to +15 %); the original paper was not obtained "
                    "(closed access) and the equations are taken from a textbook and a review; a "
                    "lumped wire: the temperature along the wire is not resolved, its ends enter through a "
                    "linearised, quasi-steady fin solution"),
                  T("the emittance of the wires is not printed anywhere: a band from polished to oxidised brass is "
                    "assumed for both alloys")],
}

SIGMA_SB = sc.Stefan_Boltzmann
G_N = sc.g                     # standard gravity 9.80665 m/s²
CORRELATIONS = ("churchill_chu", "churchill_chu_laminar", "kuehn_goldstein", "morgan")


def _bad(msg, **kw):
    return coded(ValueError(msg), "device.bad_parameter", **kw)


# ------------------------------------------------------------------------------------------------------------------
# natural convection from a horizontal cylinder

def nusselt(Ra: float, Pr: float, correlation: str = "churchill_chu") -> float:
    """The mean Nusselt number Nu_D of an isothermal horizontal cylinder in a fluid of Prandtl number Pr at Rayleigh
    number Ra_D = gβΔT D³/(να):

    * "churchill_chu" (Lienhard and Lienhard eq. (8.29), «10⁻⁶ ⩽ Ra_D»): Nu = {0.60 + 0.387 [Ra/f(Pr)]^(1/6)}²,
      f(Pr) = [1 + (0.559/Pr)^(9/16)]^(16/9);
    * "churchill_chu_laminar" (their eq. (8.28), «10⁻⁶ ⩽ Ra_D ⩽ 10⁹»): Nu = 0.36 + 0.518 Ra^(1/4)/[1 +
      (0.559/Pr)^(9/16)]^(4/9);
    * "kuehn_goldstein" (Cieśliński et al. 2021, Table 1, eq. (3), «any Ra»): 2/Nu = ln(1 + 2/[(0.518 Ra^(1/4) [1 +
      (0.559/Pr)^(3/5)]^(−5/12))^15 + (0.1 Ra^(1/3))^15]^(1/15));
    * "morgan" (ibid., eq. (2), 10⁻² ≤ Ra ≤ 10¹²): Nu = B Ra^m, (B, m) = (1.02, 0.148), (0.85, 0.188), (0.48, 0.25),
      (0.125, 0.333) above 10⁻², 10², 10⁴, 10⁷.

    Below Ra = 10⁻⁶ Churchill and Chu's equations are continued (they tend to 0.36 as Ra → 0, where the convective loss
    of a wire a few millikelvin above the air is negligible)."""
    Ra, Pr = float(Ra), float(Pr)
    if not (Ra >= 0.0 and Pr > 0.0):
        raise _bad(T("a convection correlation needs Ra ≥ 0 and Pr > 0"))
    if correlation == "churchill_chu":
        f = (1.0 + (0.559 / Pr) ** (9.0 / 16.0)) ** (16.0 / 9.0)
        return (0.60 + 0.387 * (Ra / f) ** (1.0 / 6.0)) ** 2
    if correlation == "churchill_chu_laminar":
        return 0.36 + 0.518 * Ra ** 0.25 / (1.0 + (0.559 / Pr) ** (9.0 / 16.0)) ** (4.0 / 9.0)
    if correlation == "kuehn_goldstein":
        if Ra == 0.0:
            return 0.0
        lam = 0.518 * Ra ** 0.25 * (1.0 + (0.559 / Pr) ** 0.6) ** (-5.0 / 12.0)
        tur = 0.1 * Ra ** (1.0 / 3.0)
        # (lam^15 + tur^15)^(1/15) in a form that does not overflow
        big = max(lam, tur)
        s = big * ((lam / big) ** 15 + (tur / big) ** 15) ** (1.0 / 15.0)
        return 2.0 / math.log1p(2.0 / s)
    if correlation == "morgan":
        if not 1e-2 <= Ra <= 1e12:
            raise D._out_of_range(T("Morgan's correlation"), Ra, 1e-2, 1e12, "")
        B, m = ((1.02, 0.148) if Ra <= 1e2 else (0.85, 0.188) if Ra <= 1e4 else (0.48, 0.25) if Ra <= 1e7
                else (0.125, 0.333))
        return B * Ra ** m
    raise _bad(T("unknown convection correlation {name}", name=str(correlation)))


# ------------------------------------------------------------------------------------------------------------------
# the alloys

ALLOYS = {
    "isotan": {"title": T("constantan (ISOTAN, CuNi44)"), "density": A.ISOTAN["density"],
               "data_max_C": A.ISOTAN["data_range_C"][1], "data_min_C": A.ISOTAN["data_range_C"][0]},
    "cuzn37": {"title": T("brass (CuZn37)"), "density": A.CUZN37["density"],
               "data_max_C": A.CUZN37["data_range_C"][1], "data_min_C": A.CUZN37["data_range_C"][0]},
    "copper": {"title": T("copper (Cu-ETP)"), "density": A.CU_ETP["density"],
               "data_max_C": A.CU_ETP["data_range_C"][1], "data_min_C": A.CU_ETP["data_range_C"][0]},
}


def resistivity20(alloy: str) -> float:
    """The nominal resistivity at +20 °C (Ω m): ISOTAN 49 µΩ cm; CuZn37 1/(15 MS/m); copper 1/(58 MS/m) (IACS)."""
    if alloy == "isotan":
        return A.ISOTAN["rho20"]
    if alloy == "cuzn37":
        return 1.0 / A.CUZN37["sigma20"]
    if alloy == "copper":
        return D.COPPER_IACS["rho20"]
    raise _bad(T("unknown alloy {name}", name=str(alloy)))


class ResistanceWire(Device):
    """A straight horizontal wire of ``alloy`` ("isotan", "cuzn37" or "copper"), diameter ``d`` and length ``l`` (m) between
    terminals ``a`` and ``b``, its mean temperature ``T`` (K) the internal unknown, in still air at ``T_ambient`` (K)
    and pressure ``p_air`` (Pa).

    ``emissivity``: a number, or "low" / "high" (the band's ends, 0.03 and 0.56; copper: 0.02 and 0.76, and "dull", 0.135);
    None: "high" for the alloys, "dull" for copper; ``tcr``: "typical" (the alloy's
    curve) or a temperature coefficient (1/K) for a straight line R20(1 + α(t − 20 °C)) (ISOTAN's band ends:
    ``A.ISOTAN["tcr_din"]``); ``R20``: the resistance at +20 °C (default: the nominal resistivity × l/A; a wire table's
    limits for the tolerance); ``correlation``: one of ``CORRELATIONS`` except "morgan"; ``ends``: "terminals" (heat
    conducted into terminals at the air's temperature) or "none" (an idealisation: no end losses)."""

    LIMIT_STEP = 50.0   # K: the largest Newton step of the temperature

    def __init__(self, alloy: str, d: float, l: float, *, T_ambient: float = 293.15, emissivity=None,
                 tcr="typical", R20: float | None = None, correlation: str = "churchill_chu", ends: str = "terminals",
                 p_air: float = D.P_ATM, name: str = ""):
        if alloy not in ALLOYS:
            raise _bad(T("unknown alloy {name}", name=str(alloy)))
        if not (d > 0 and l > 0 and 273.15 <= T_ambient <= 313.15 and p_air > 0):
            raise _bad(T("a wire needs d > 0, l > 0, an air temperature of 0–40 °C and a pressure > 0"))
        if correlation not in CORRELATIONS[:3]:
            raise _bad(T("unknown convection correlation {name}", name=str(correlation)))
        if ends not in ("terminals", "none"):
            raise _bad(T("a wire's ends are \"terminals\" or \"none\""))
        if emissivity is None:
            emissivity = "dull" if alloy == "copper" else "high"
        if isinstance(emissivity, str):
            if alloy == "copper":
                eps = A.EMITTANCE_COPPER[emissivity] if emissivity in ("low", "dull", "high") else None
            else:
                eps = A.EMITTANCE_COPPER_ALLOYS[emissivity] if emissivity in ("low", "high") else None
        else:
            eps = float(emissivity)
        if eps is None or not 0.0 <= eps <= 1.0:
            raise _bad(T("an emissivity is a number from 0 to 1, \"low\" or \"high\""))
        if tcr != "typical":
            tcr = float(tcr)
        self.alloy, self.d, self.l, self.Ta = alloy, float(d), float(l), float(T_ambient)
        self.eps, self.tcr, self.correlation, self.ends, self.p_air = eps, tcr, correlation, ends, float(p_air)
        self.area_x = math.pi * self.d ** 2 / 4.0          # cross-section (m²)
        self.area_s = math.pi * self.d * self.l             # lateral surface (m²)
        self.mass = ALLOYS[alloy]["density"] * self.area_x * self.l
        self.R20 = float(R20) if R20 is not None else resistivity20(alloy) * self.l / self.area_x
        if not self.R20 > 0:
            raise _bad(T("a wire's resistance at 20 °C must be > 0"))
        self.name = name
        self.terminals = ("a", "b")
        self.internal = ("T",)
        self.internal_kinds = (("T", "x", 1e-6),)
        self.events_without_restart = ("beyond_data",)
        self.T_data_max = ALLOYS[alloy]["data_max_C"] + 273.15
        self.beyond_data = False
        self._h_amb = self._enthalpy_per_kg(self.Ta)

    # material laws ------------------------------------------------------------------------------------------------
    def ratio(self, T_K):
        """(R/R20, d(R/R20)/dT) at T (K); beyond the data the last segment continued (the caller flags it)."""
        t = np.asarray(T_K, float) - 273.15
        f = (A.isotan_resistance_ratio if self.alloy == "isotan" else A.cu_etp_resistance_ratio
             if self.alloy == "copper" else A.cuzn37_resistance_ratio)
        return f(t, self.tcr, extrapolate=True)

    def resistance(self, T_K):
        """R(T) (Ω)."""
        r, _ = self.ratio(T_K)
        return self.R20 * r

    def _enthalpy_per_kg(self, T_K):
        if self.alloy == "isotan":
            return A.ISOTAN["cp20"] * (T_K - 293.15), A.ISOTAN["cp20"]
        if self.alloy == "copper":
            return A.cu_etp_enthalpy(T_K - 273.15)
        return A.cuzn37_enthalpy(T_K - 273.15)

    def heat(self, T_K) -> float:
        """The enthalpy m·[h(T) − h(T_a)] (J): the state's charge."""
        return self.mass * (self._enthalpy_per_kg(T_K)[0] - self._h_amb[0])

    def heat_capacity(self, T_K) -> float:
        """m·c_p(T) (J/K)."""
        return self.mass * self._enthalpy_per_kg(T_K)[1]

    def k_wire(self, T_K) -> float:
        """The alloy's thermal conductivity (W/(m K)): ISOTAN's +20 °C value; CuZn37's between 20 and 200 °C,
        copper's between −100 and 300 °C."""
        if self.alloy == "copper":
            return A.cu_etp_conductivity(T_K - 273.15)
        return A.ISOTAN["k20"] if self.alloy == "isotan" else A.cuzn37_conductivity(T_K - 273.15)

    # losses -------------------------------------------------------------------------------------------------------
    def convection(self, T_K, correlation: str | None = None) -> dict:
        """Natural convection at the wire's temperature: Ra, Nu, h, the power P_conv (W) and the film's air."""
        dT = float(T_K) - self.Ta
        Tf = 0.5 * (float(T_K) + self.Ta)
        air = A.air_at(min(max(Tf, A.AIR_RANGE_K[0]), A.AIR_RANGE_K[1]), self.p_air)
        Ra = G_N * air["beta"] * abs(dT) * self.d ** 3 / (air["nu"] * air["alpha"])
        Nu = nusselt(Ra, air["Pr"], correlation or self.correlation)
        h = Nu * air["k"] / self.d
        return {"Ra": Ra, "Nu": Nu, "h": h, "P": h * self.area_s * dT, "air": air}

    def radiation(self, T_K) -> float:
        """ε σ π d l (T⁴ − T_a⁴) (W)."""
        return self.eps * SIGMA_SB * self.area_s * (float(T_K) ** 4 - self.Ta ** 4)

    def end_conductance(self, T_K, _lateral: float | None = None) -> float:
        """G_end (W/K): the two terminals' share of the losses per kelvin of the mean excess temperature (the module's
        docstring); 0 with ends = "none". ``_lateral``: P_conv + P_rad at T if already computed."""
        if self.ends == "none":
            return 0.0
        dT = float(T_K) - self.Ta
        if abs(dT) < 1e-6:
            dT, _lateral = 1e-6, None
        if _lateral is None:
            T1 = self.Ta + dT
            _lateral = self.convection(T1)["P"] + self.radiation(T1)
        H = _lateral / (self.l * dT)   # W/(m K), lateral
        kA = self.k_wire(T_K) * self.area_x
        m = math.sqrt(H / kA)
        x = 0.5 * m * self.l
        if x < 1e-3:
            return 12.0 * kA / self.l * (1.0 + x * x / 15.0)    # the series of the closed form
        t = math.tanh(x)
        return 2.0 * kA * m * t / (1.0 - t / x)

    def losses(self, T_K) -> dict:
        """The powers leaving the wire at T (W): convection, radiation, ends, total."""
        c = self.convection(T_K)
        r = self.radiation(T_K)
        e = self.end_conductance(T_K, c["P"] + r) * (float(T_K) - self.Ta)
        return {"conv": c["P"], "rad": r, "ends": e, "total": c["P"] + r + e, "Ra": c["Ra"], "Nu": c["Nu"],
                "h": c["h"]}

    def loss_power(self, T_K) -> float:
        return self.losses(T_K)["total"]

    def _dloss(self, T_K, h: float = 1e-3) -> float:
        """dP_loss/dT by a central difference (the loss is smooth; δ = 1 mK: truncation ~1e-9, rounding ~1e-12)."""
        return (self.loss_power(T_K + h) - self.loss_power(T_K - h)) / (2.0 * h)

    # steady state and time constant ---------------------------------------------------------------------------------
    def steady(self, I: float | None = None, U: float | None = None, T_hi: float = 1600.0) -> dict:
        """The steady state at a constant current I (A) or a constant voltage U (V): the root of P_in(T) = P_loss(T)
        (bisection to the rounding: 200 halvings), with the powers, R, Ra, Nu and whether T is beyond the alloy's
        data."""
        if (I is None) == (U is None):
            raise _bad(T("give the wire's current or its voltage"))
        if I is not None:
            P_in = lambda T_: I * I * self.resistance(T_)
        else:
            P_in = lambda T_: U * U / self.resistance(T_)
        bal = lambda T_: P_in(T_) - self.loss_power(T_)
        lo, hi = self.Ta, float(T_hi)
        if bal(lo) <= 0.0:
            Ts = self.Ta
        elif bal(hi) > 0.0:
            raise _bad(T("the wire would exceed {t:.0f} K (no steady state below it)", t=hi))
        else:
            for _ in range(200):
                mid = 0.5 * (lo + hi)
                if mid in (lo, hi):
                    break
                lo, hi = (mid, hi) if bal(mid) > 0.0 else (lo, mid)
            Ts = 0.5 * (lo + hi)
        out = self.losses(Ts)
        R = self.resistance(Ts)
        out.update({"T": Ts, "R": R, "I": (I if I is not None else U / R), "U": (U if U is not None else I * R),
                    "P_in": P_in(Ts), "beyond_data": Ts > self.T_data_max})
        return out

    def time_constant(self, T_K: float, I: float | None = None, U: float | None = None) -> float:
        """The small-signal time constant (s) about a steady state at T: C/(P_loss' − I² R') at a constant current,
        C/(P_loss' + U² R'/R²) at a constant voltage (R' = dR/dT)."""
        if (I is None) == (U is None):
            raise _bad(T("give the wire's current or its voltage"))
        r, dr = self.ratio(T_K)
        dR = self.R20 * dr
        src = I * I * dR if I is not None else -U * U * dR / (self.R20 * r) ** 2
        return self.heat_capacity(T_K) / (self._dloss(T_K) - src)

    # the element interface ------------------------------------------------------------------------------------------
    def initial_internal(self) -> np.ndarray:
        return np.array([self.Ta])

    def evaluate(self, x, t: float = 0.0):
        va, vb, Tw = (float(v) for v in x)
        v = va - vb
        r, dr = self.ratio(Tw)
        R, dR = self.R20 * r, self.R20 * dr
        P, dP = self.loss_power(Tw), self._dloss(Tw)
        i = v / R
        di_dT = -v * dR / R ** 2
        f = np.array([i, -i, P - v * i])
        jf = np.array([[1 / R, -1 / R, di_dT], [-1 / R, 1 / R, -di_dT], [-2 * i, 2 * i, dP - v * di_dT]])
        q = np.array([0.0, 0.0, self.heat(Tw)])
        jq = np.zeros((3, 3))
        jq[2, 2] = self.heat_capacity(Tw)
        return f, q, jf, jq

    def describes_energy(self) -> bool:
        return True

    def dissipated_power(self, x, t: float = 0.0) -> float:
        """The electric power the wire takes, v·i (it heats the wire, which loses it to the air and the terminals: the
        circuit's view, as for the filament). The ledger therefore balances for this element by construction and does
        not test the thermal balance (module docstring, «The circuit's ledger»)."""
        x = np.asarray(x, float)
        return float((x[0] - x[1]) ** 2 / self.resistance(x[2]))

    def limit(self, x_new, x_old):
        x_new = np.array(x_new, float)
        dT = x_new[2] - x_old[2]
        if abs(dT) > self.LIMIT_STEP:
            x_new[2] = x_old[2] + math.copysign(self.LIMIT_STEP, dT)
        # below the air's temperature only by a Newton overshoot: keep the iterate inside the air table
        x_new[2] = max(x_new[2], self.Ta - 20.0)
        return x_new

    def event_values(self, x, t: float = 0.0) -> dict:
        return {} if self.beyond_data else {"beyond_data": float(x[2]) - self.T_data_max}

    def event_names(self) -> tuple:
        return () if self.beyond_data else ("beyond_data",)

    def on_event(self, name: str, x=None, t: float = 0.0) -> None:
        if name == "beyond_data":
            self.beyond_data = True

    def describe(self) -> dict:
        """The numbers a world's drawer shows."""
        return {"alloy": self.alloy, "d": self.d, "l": self.l, "R20": self.R20, "mass": self.mass,
                "C20": self.heat_capacity(293.15), "emissivity": self.eps, "tcr": self.tcr,
                "correlation": self.correlation, "ends": self.ends, "T_data_max": self.T_data_max}


# ------------------------------------------------------------------------------------------------------------------
# 3B Scientific's resistance apparatus 1009949 (product page, 3bscientific.com, sha256 d9e50d7517441a92…): «Apparatus
# to investigate the dependency of electrical resistance on conductor length, conductor cross-section and material. Six
# wires are laid out side by side on a metal base and both ends connect to 4 mm sockets.» «Constantan: 1.0 mm dia. 0.7
# mm dia. (2x) 0.5 mm dia. 0.35 mm dia. Brass: 0.5 mm dia.» «Wire lengths: 1000 mm». The page names no alloy beyond
# «constantan» and «brass»: ISOTAN and CuZn37 are assumptions (stated); the length between the sockets' contacts is
# taken as 1000 mm.
WIRES_3B = {
    "constantan_1_0": ("isotan", 1.0e-3), "constantan_0_7": ("isotan", 0.7e-3),
    "constantan_0_5": ("isotan", 0.5e-3), "constantan_0_35": ("isotan", 0.35e-3), "brass_0_5": ("cuzn37", 0.5e-3),
}
WIRE_LENGTH_3B = 1.0


def wire_3b(key: str, **kw) -> ResistanceWire:
    """A wire of the apparatus (a new object each call); keyword arguments as ``ResistanceWire``."""
    if key not in WIRES_3B:
        raise _bad(T("unknown wire {name}", name=str(key)))
    alloy, d = WIRES_3B[key]
    return ResistanceWire(alloy, d, WIRE_LENGTH_3B, name=key, **kw)


def r20_band(key: str) -> tuple:
    """(nominal, minimum, maximum) resistance at +20 °C (Ω) of a wire of the apparatus: ISOTAN's wire table (its
    printed limits); CuZn37 from 15 MS/m (DKI, Matthey) to 16 MS/m (Aurubis, soft) — no tolerance is printed."""
    alloy, d = WIRES_3B[key]
    if alloy == "isotan":
        nom = A.ISOTAN["rho20"] * WIRE_LENGTH_3B / (math.pi * d * d / 4.0)
        _, lo, hi = A.ISOTAN["wire_table"][d]
        return nom, lo * WIRE_LENGTH_3B, hi * WIRE_LENGTH_3B
    k = WIRE_LENGTH_3B / (math.pi * d * d / 4.0)
    lo_rho, hi_rho = A.CUZN37["rho20_band"]
    return resistivity20("cuzn37") * k, lo_rho * k, hi_rho * k
