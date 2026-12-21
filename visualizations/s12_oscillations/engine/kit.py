# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S12's kit: the bobs and their thread, LD Didactic's helical springs, the slotted masses, the damping discs, the
motor's eccentric, the bench's place with its air and water (AB4 design ``lfphys/sources/explore_AB4_2026-12-19_design.md``
§2.2, step W12; the engine and its sources: ``lfphys.core.mechanics.oscillators``,
``lfphys/sources/oscillators_2026-12-19.md``).

Orchestration only (``RULES.md`` §1): every equation of motion is the engine's; this module names the parts, builds the
engine's objects from them and finds, by the engine's own harmonic balance, the frequencies a resonance sweep visits.

**Printed data** (LD Didactic's shop pages, read 2026-12-19 by the design; their texts are kept outside the
repository):

* LD 352 10 «Spring constant: 3 Nm -1 max. load: approx. 2 N Length: 15 cm Diameter: 3 cm»
  (https://www.leybold-shop.com/en/35210);
* LD 352 07 «Spring constant: 10 Nm - 1 max. load: 5 N Length: 12 cm Diameter: 2 cm»
  (https://www.leybold-shop.com/en/35207);
* LD 352 08 «Spring constant: 25 Nm - 1 max. load: 5 N Length: 12 cm Diameter: 1.5 cm»
  (https://www.leybold-shop.com/en/35208);
* LD 346 39 «Ball diameter: 60 mm Weight: 0.8 kg Steel wire: 20 m» (https://www.leybold-shop.com/en/34639).

**The springs' own mass and initial tension** (review R-S12, S-2; LD prints neither): LD's measuring example for 352 07
and 352 08 (LD Physics Leaflets P1.2.1.1 «Expansion of a helical spring», Tables 1 and 2, read 2026-12-20: the unloaded
hanging lengths 9.7 and 8.8 cm, the stretches s(n) of 1-7 weights of 50 g; «the calculated values lie on the straight
lines through the origin») puts their line F(s) through the origin within its readings: the initial tension is taken
as 0, a band of 0–0.12 N (352 07) and 0–0.14 N (352 08), the intercept's two standard deviations; LD's shop photographs show both close-wound (a hook and an
eye on straight wire ends) and 352 10 with its turns apart (an open coil, about 40 turns: no initial tension). The
coils' wire and mass follow from k, the outer diameter and the closed length (or the turns) by the engine's
``helical_coil`` (k = G d⁴/(8 D³ N), steel): 352 07 and 352 08 close-wound with the closed coil that, hung under its own
weight, is as long as LD's measured unloaded spring (8.34 and 8.40 cm closed, 27.7 and 20.6 g; up to 42.6 and 31.4 g if
the printed length were the closed coil; the rest of the printed 12 cm is the hook and the eye), 352 10 an open coil of
40 turns (12.4 g; 35–45 turns: 10.2–14.8 g). The hooks' and loops' own wire
(a few tenths of a gram) is not in the coil's mass.

**Assumptions** (no maker prints them; each is stated in the drawer and the README with its band):

* a steel bob: a bearing ball of 1 inch (25.4 mm) at 7850 kg/m³ (67.35 g); a wooden bob of the same size at 700 kg/m³
  (beech or oak: a band of 600–800 kg/m³); LD's ball 346 39 as printed (its 7.07 g/cm³ suggests cast iron or a hollow
  ball: only its printed mass and size are used);
* the thread 0.3 mm thick (a band of 0.2–0.5 mm, design question 4) of polyamide, 1140 kg/m³ (a band to cotton,
  1540 kg/m³), its mass uniform from the pivot to the knot (the engine's ``Suspension.thread(d, mass)``: review R-S12,
  S-1); LD's ball on LD's steel wire (7850 kg/m³), 0.3 mm assumed likewise; the thread's drag by Sucker & Brauer's
  cylinder correlation (``drag_cylinder.cd_cross``); the bob's drag by Morrison's sphere curve
  (``drag_quadratic.cd_standard``);
* a disc of 1 mm sheet, 10 cm across in air or 5 cm across in water, fixed under the end mass (its own mass is part of
  the 100 g), its drag the measured steady value C_D = 1.17 of a disc broadside (White, Table 7.3, Re ≥ 10⁴:
  ``drag_cylinder.CD_DISC``) — in oscillating flow a stated model, its band from Keulegan & Carpenter's plates
  (``drag_cylinder.plate_drag_ratio``) —, its added mass 8ρa³/3 (Lamb), the water unbounded (a tank 60 cm across, the
  disc 20 cm or more from its surface and its bottom);
* the motor's eccentric: a pure Y·cos ωt of the support, its frequency held and counted exactly;
* the bench at sea level in Moscow (55.75° N) or Nicosia (35.17° N): g the WGS 84 normal gravity there; air at 20 °C
  and 101 325 Pa, water at 20 °C (``core.data``).
"""

from __future__ import annotations

import math

import numpy as np
from scipy import optimize

from lfphys.core import data
from lfphys.core.mechanics import Medium
from lfphys.core.mechanics import oscillators as O
from lfphys.core.mechanics.earth_frame import normal_gravity
from lfphys.theories.models import drag_cylinder as DC
from lfphys.theories.models.drag_quadratic import cd_standard

#: the bench's places: the latitude (°) on the ellipsoid at sea level, where g is the WGS 84 normal gravity
PLACES = {"moscow": 55.75, "nicosia": 35.17}
AIR_T_C = 20.0
WATER_T_C = 20.0


def g_at(place: str) -> float:
    """The WGS 84 normal gravity (m/s²) at the bench's place, at sea level."""
    return float(normal_gravity(PLACES[place]))


def air() -> Medium:
    """Dry air at 20 °C and 101 325 Pa (``core.data``: U.S. Standard Atmosphere 1976), a sphere's C_A = ½."""
    return Medium.air(AIR_T_C)


def water() -> Medium:
    """Liquid water at 20 °C and 1 atm (``core.data``: IAPWS through the NIST WebBook), a sphere's C_A = ½."""
    w = data.fluid_properties("water", WATER_T_C)
    return Medium(rho=float(w["rho"]), added_mass=0.5, mu=float(w["mu"]), name="water")


# --- the pendulum ---------------------------------------------------------------------------------------------------
STEEL_DENSITY = 7850.0   # kg/m³: the design's nominal steel (a bearing ball of AISI 52100 is about 7810: a band)
WOOD_DENSITY = 700.0     # kg/m³: an assumption (beech or oak; a band of 600–800)
BOB_D = 0.0254           # m: a ball of 1 inch
LD_BALL = (0.060, 0.8)   # m, kg: LD 346 39 as printed
THREAD_D = 0.3e-3        # m: the thread's (and LD's steel wire's) diameter, an assumption (a band of 0.2–0.5 mm)
THREAD_BAND = (0.2e-3, 0.5e-3)
POLYAMIDE = 1140.0       # kg/m³: the thread's material, an assumption (polyamide; cotton 1540 kg/m³ the band's other end)
COTTON = 1540.0
#: the thread's material per bob: the bearing balls on a polyamide thread, LD's ball on LD's steel wire
THREAD_RHO = {"steel": POLYAMIDE, "wood": POLYAMIDE, "ld": STEEL_DENSITY}
#: the band's light and heavy ends per bob: (diameter, density) — the thinnest polyamide and the thickest cotton (LD's
#: steel wire: 0.2 and 0.5 mm of steel)
THREAD_ENDS = {"steel": ((0.2e-3, POLYAMIDE), (0.5e-3, COTTON)), "wood": ((0.2e-3, POLYAMIDE), (0.5e-3, COTTON)),
               "ld": ((0.2e-3, STEEL_DENSITY), (0.5e-3, STEEL_DENSITY))}
WOOD_BAND = (600.0, 800.0)
BOB_IDS = ("steel", "wood", "ld")


def thread_mass(bob_id: str, thread_m: float, thread_d: float = THREAD_D, rho: float | None = None) -> float:
    """The thread's mass (kg) from the pivot to the knot: ρ·(π d²/4)·L."""
    r = THREAD_RHO[bob_id] if rho is None else rho
    return r * math.pi * thread_d ** 2 / 4.0 * thread_m


def bob(bob_id: str, wood_density: float = WOOD_DENSITY) -> O.Bob:
    if bob_id == "steel":
        return O.Bob.sphere(BOB_D, STEEL_DENSITY, "steel")
    if bob_id == "wood":
        return O.Bob.sphere(BOB_D, wood_density, "wood")
    if bob_id == "ld":
        return O.Bob(LD_BALL[0], LD_BALL[1], "ld")
    raise ValueError(f"unknown bob {bob_id!r}")


def pendulum(bob_id: str, thread_m: float, place: str, *, thread_d: float = THREAD_D, thread_rho: float | None = None,
             drag: bool = True, wood_density: float = WOOD_DENSITY, medium: bool = True) -> O.Pendulum:
    """The bob on a thread of ``thread_m`` from the pivot to the knot at the bob's top (the length a ruler reads), in
    the bench's air, at the place's g: the length to the bob's centre is l = thread_m + r; the thread's own mass (its
    material ``thread_rho``, by default the bob's ``THREAD_RHO``) uniform along it, with its buoyancy and the air it
    carries (the engine's rod-like suspension of a mass). ``drag`` False: the same pendulum without any drag (the
    buoyancy and the added mass kept), the closed form's own model; ``medium`` False also without the air (vacuum)."""
    b = bob(bob_id, wood_density)
    sus = O.Suspension.thread(thread_d, thread_mass(bob_id, thread_m, thread_d, thread_rho))
    if not medium:
        return O.Pendulum(b, thread_m + b.radius, suspension=sus, latitude=PLACES[place])
    if not drag:
        return O.Pendulum(b, thread_m + b.radius, suspension=sus, medium=air(), latitude=PLACES[place])
    return O.Pendulum(b, thread_m + b.radius, suspension=sus, medium=air(), bob_cd=cd_standard, line_cd=DC.cd_cross,
                      latitude=PLACES[place])


# --- the springs ----------------------------------------------------------------------------------------------------
#: LD's printed data: k (N/m), the max. load (N), the length and the outer diameter (m); «approx.» where LD says so; how
#: each is wound (LD's photographs) and what fixes its coil: the unloaded hanging length of LD's measuring example
#: (P1.2.1.1, Table 1, n = 0) for the close-wound ones, the turns counted on the photograph for the open one
SPRINGS = {"352_10": {"k": 3.0, "max": 2.0, "length": 0.15, "diameter": 0.03, "approx": True, "wound": "open",
                      "turns": 40.0, "turns_band": (35.0, 45.0)},
           "352_07": {"k": 10.0, "max": 5.0, "length": 0.12, "diameter": 0.02, "approx": False, "wound": "close",
                      "hanging": 0.097, "tension_max": 0.12},
           "352_08": {"k": 25.0, "max": 5.0, "length": 0.12, "diameter": 0.015, "approx": False, "wound": "close",
                      "hanging": 0.088, "tension_max": 0.14}}
SPRING_IDS = tuple(SPRINGS)
#: the initial tension of the close-wound springs: none (LD's line through the origin); each band's top (``tension_max``)
#: is what two standard deviations of the readings' intercept allow (review R-S12 processing, ``leaflet_fit.py``: the
#: intercept F₀²/(2 m_s g) 0.000 ± 0.012 N on 352 07, −0.017 ± 0.025 N on 352 08)
INITIAL_TENSION = 0.0
G_LEAFLET = 9.81               # m/s²: the leaflet's own g («with g = 9,81 m/s²»)
MODES = 6                      # the coil's modes kept (the fundamental exact by x·tan x = m_s/M; the rest small)
SLOTTED_D = 0.03               # m: a slotted mass's diameter for the size of the air's drag on it (not modelled)


def _close_coil_from_hanging(k: float, diameter: float, hanging: float) -> dict:
    """The close-wound coil (the engine's ``helical_coil``) whose closed length plus its own stretch hung without a load
    (``Spring.self_stretch``, F₀ = 0) is LD's measured unloaded length: a fixed point (the stretch a few mm)."""
    Lc = hanging
    for _ in range(60):
        c = O.helical_coil(k, diameter, closed_length=Lc)
        Ln = hanging - O.Spring(k, mass=c["mass"]).self_stretch(G_LEAFLET)
        if abs(Ln - Lc) < 1e-13:
            break
        Lc = Ln
    return {**O.helical_coil(k, diameter, closed_length=Lc), "closed_length": Lc}


def _coil(sid: str) -> dict:
    s = SPRINGS[sid]
    if s["wound"] == "open":
        c = O.helical_coil(s["k"], s["diameter"], turns=s["turns"])
        band = tuple(O.helical_coil(s["k"], s["diameter"], turns=n)["mass"] for n in s["turns_band"])
        return {**c, "free_length": s["length"], "hooks": 0.0, "mass_band": band, "tension_band": (0.0, 0.0)}
    c = _close_coil_from_hanging(s["k"], s["diameter"], s["hanging"])
    top = O.helical_coil(s["k"], s["diameter"], closed_length=s["length"])["mass"]
    return {**c, "free_length": c["closed_length"], "hooks": s["length"] - c["closed_length"],
            "mass_band": (c["mass"], top), "tension_band": (0.0, s["tension_max"])}


#: each spring's coil: its wire, its mass (``mass``), its closed (or free) length drawn, the hooks' straight wire (the
#: printed length less the closed coil), the bands of its mass and initial tension
COILS = {sid: _coil(sid) for sid in SPRING_IDS}


def spring(spring_id: str, *, mass: float | None = None, initial_tension: float | None = None) -> O.Spring:
    s, c = SPRINGS[spring_id], COILS[spring_id]
    ms = c["mass"] if mass is None else mass
    f0 = (INITIAL_TENSION if s["wound"] == "close" else 0.0) if initial_tension is None else initial_tension
    return O.Spring(s["k"], mass=ms, initial_tension=f0, max_load=s["max"], length=c["free_length"],
                    name=spring_id, wound=s["wound"])


# --- the forced oscillations: LD 352 07 with 100 g, a disc in air or in water ------------------------------------------
RES_SPRING = "352_07"
RES_MASS = 0.100               # kg: the slotted masses, the disc and its rod together
DISCS = {"air": {"d": 0.10, "thickness": 0.001}, "water": {"d": 0.05, "thickness": 0.001}}
#: the water's tank (unbounded in the model; review R-S12, S-5): its diameter and the disc's least distance from its
#: surface and its bottom (m), for the drawer's estimate of the confinement
TANK_D = 0.60
TANK_CLEAR = 0.20
DAMPER_IDS = tuple(DISCS)
RES_MODES = 4
SETTLE = 40                    # periods integrated from the harmonic-balance state to the steady state shown


def disc(damper: str, cd_factor: float = 1.0) -> O.Disc:
    """The disc in its medium; ``cd_factor`` scales its steady C_D (the band of Keulegan & Carpenter's plates)."""
    d = DISCS[damper]
    med = air() if damper == "air" else water()
    return O.Disc(d["d"], DC.CD_DISC * cd_factor, med, thickness=d["thickness"], re_range=DC.RE_DISC, name="disc")


def oscillator(spring_id: str, mass: float, place: str, *, damper: str | None = None, modes: int = MODES,
               spring_mass: float | None = None, initial_tension: float | None = None,
               cd_factor: float = 1.0) -> O.SpringOscillator:
    """The spring with its end mass (and a disc), hung at the place's g. Refuses as the engine does: a static load
    above the max. load (``oscillator.max_load``)."""
    dampers = (disc(damper, cd_factor),) if damper else ()
    return O.SpringOscillator(spring(spring_id, mass=spring_mass, initial_tension=initial_tension), mass,
                              latitude=PLACES[place], dampers=dampers, modes=modes)


def resonance_oscillator(damper: str, place: str = "moscow", cd_factor: float = 1.0) -> O.SpringOscillator:
    return oscillator(RES_SPRING, RES_MASS, place, damper=damper, modes=RES_MODES, cd_factor=cd_factor)


def hb_amplitude(o: O.SpringOscillator, f: float, Y: float) -> float:
    """The end's first-harmonic amplitude (m) at the drive Y·cos(2πft) by the engine's harmonic balance."""
    return float(o.harmonic_balance(2.0 * math.pi * f, Y)["X"])


def hb_peak(o: O.SpringOscillator, Y: float) -> dict:
    """The resonance by the engine's harmonic balance: the frequency of the largest amplitude (Brent's bounded search
    on 0.6–1.4 × f₀ after a scan), the amplitude there, the half-power frequencies (where the amplitude is 1/√2 of the
    peak, by Brent's method on each side; None where the amplitude does not fall so far) and Q_eff = f_peak / (f_hi −
    f_lo) (None without both); f₀ = ω₁/2π the coil's fundamental."""
    f0 = float(o.omega[0]) / (2.0 * math.pi)
    fs = f0 * np.linspace(0.6, 1.4, 801)
    X = np.array([hb_amplitude(o, f, Y) for f in fs])
    i = int(np.argmax(X))
    a, b = fs[max(i - 1, 0)], fs[min(i + 1, fs.size - 1)]
    res = optimize.minimize_scalar(lambda f: -hb_amplitude(o, f, Y), bounds=(a, b), method="bounded",
                                   options={"xatol": 1e-9 * f0})
    fp = float(res.x)
    Xp = hb_amplitude(o, fp, Y)
    lvl = Xp / math.sqrt(2.0)

    def half(side):
        """The half-power frequency on one side, searched from 0.6 (1.4) × f₀ outwards to 0.02 (4) × f₀; None when the
        amplitude does not fall to 1/√2 of the peak there (a resonance so broad that the end follows the support at
        low frequencies: no Q_eff)."""
        for far in ((0.6, 0.3, 0.1, 0.02) if side < 0 else (1.4, 2.0, 4.0)):
            a, b = (far * f0, fp) if side < 0 else (fp, far * f0)
            if (hb_amplitude(o, far * f0, Y) - lvl) < 0:
                return float(optimize.brentq(lambda f: hb_amplitude(o, f, Y) - lvl, a, b, xtol=1e-12 * f0))
        return None
    lo, hi = half(-1), half(+1)
    Q = fp / (hi - lo) if lo is not None and hi is not None else None
    return {"f0": f0, "f_peak": fp, "X_peak": Xp, "f_lo": lo, "f_hi": hi, "Q": Q}


def sweep_frequencies(pk: dict, n: int = 41, span: tuple = (0.6, 1.6)) -> list:
    """The ``n`` frequencies (Hz, to 0.1 mHz: the motor's counter) a resonance sweep visits over ``span`` × f₀: the
    quantiles of a density that is half even in log f over the span and half a Lorentzian of the resonance's own
    half-width at its peak, so that a sharp peak (a disc in air: a few millihertz wide) and a broad one (in water: a
    tenth of a hertz) are both resolved; the span's ends included; strictly increasing."""
    fp, hw = pk["f_peak"], 0.5 * (pk["f_hi"] - pk["f_lo"])
    a, b = span[0] * pk["f0"], span[1] * pk["f0"]
    x = np.linspace(0.0, 1.0, 200001)
    f = a * (b / a) ** x                                   # a log grid over the span
    dens = 0.5 / (f * math.log(b / a))
    lor = hw / math.pi / ((f - fp) ** 2 + hw * hw)
    lor /= np.trapezoid(lor, f)
    cdf = np.concatenate([[0.0], np.cumsum(0.5 * ((dens + 0.5 * lor)[1:] + (dens + 0.5 * lor)[:-1]) * np.diff(f))])
    cdf /= cdf[-1]
    fs = np.interp(np.linspace(0.0, 1.0, n), cdf, f)
    return sorted({round(float(v), 4) for v in fs})


#: the steady states' relative tolerance: at 1e-9 the amplitudes, the settling and the power balance agree with 1e-10's
#: to the digits the checks read (W12, 2026-12-19: the same maxima on a quarter of the sweep's frequencies, in air and in
#: water), for 30–40 % less CPU
STEADY_RTOL = 1e-9


def steady(o: O.SpringOscillator, f: float, Y: float, *, settle: int = SETTLE, samples: int = 256) -> dict:
    """The driven steady state at f (Hz) by the engine's time integration from the harmonic-balance state
    (``SpringOscillator.steady_state``)."""
    return o.steady_state(O.Eccentric(Y, 2.0 * math.pi * f), settle=settle, samples=samples, rtol=STEADY_RTOL)


def down_crossings(fn, t0: float, t1: float, dt: float) -> list:
    """The times in (t0, t1] where fn(t) crosses zero downwards (from + to −): a scan at ``dt``, each crossing refined
    by Brent's method to 1e-12 s (the light gate at the rest position: fn the end's height above it)."""
    ts = np.arange(t0, t1 + 0.5 * dt, dt)
    ts = ts[ts <= t1]
    if ts.size < 2:
        return []
    z = np.asarray(fn(ts), float)
    out = []
    for k in np.flatnonzero((z[:-1] > 0) & (z[1:] <= 0)):
        a, b = float(ts[k]), float(ts[k + 1])
        out.append(float(optimize.brentq(lambda t: float(fn(t)), a, b, xtol=1e-12)) if z[k + 1] < 0 else b)
    return out
