# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S08's kit: the lever, the pulleys, the board, the block and the dynamometers, with the values their makers print and
the bench's assumptions with their bands (AB4 design ``lfphys/sources/explore_AB4_2026-12-19_design.md`` §4.3, step
W08; the engine and its sources: ``lfphys.core.mechanics.rigid``, ``lfphys.core.data_friction``,
``lfphys.theories.models.instruments_mechanical``, ``lfphys/sources/rigid_2026-12-23.md``).

Orchestration only (``RULES.md`` §1): every force, band and motion is the engine's; this module names the parts and
builds the engine's objects from them.

**Printed data** (read 2026-12-23; the texts are kept outside the repository):

* **the lever**: 3B Scientific 1008539 [U8552001] «Law of the Lever Apparatus» (shop page sha256 47a6c4867d6f7c09…;
  instruction sheet 01/13 «Lever 1008539», sha256 0e55a33db4a5fc67…): «Length of lever: 1 m», «Mass of lever: 0.458
  kg», «Number of holes: 21», «Separation of holes: 50 mm», «Set of weights: 10x 50 g»; «a lever arm is mounted on a
  ball bearing», «drilled holes in the middle of the arm running along the arm's axis. These are used to suspend
  weights from in order to shift the fulcrum's position», «Slide the balance weight along the arm to make sure the arm
  is balanced»; its experiment 5.2: «Fasten the lever arm to the ball bearing in the last bore hole», «In this
  experiment the weight of the lever arm must be taken into consideration (0.458 kg corresponds to 4.49 N).» [neutral]
  The sheet's «Hang 5 50 g weights (each approx. 2.5 N)» means the five together (5 × 50 g weigh 2.45 N).
* **the dynamometers** (``instruments_mechanical.INSTRUMENTS``): FIPI's school dynamometer 4 N (division 0.1 N, the
  2015 frontal kits) for the incline and the plate dynamometer 5 N (division 0.1 N, the 2026 kit of the lever and the
  pulleys: «динамометр | предел измерения 5 Н (С = 0,1 Н)»), each ±0.05 N plus half a division (±0.1 N, FIPI's tasks);
* **the pulleys**: LD 340 911 «Pulley Ø 50 mm, plug-in» («Effective pulley diameter: 50 mm», «friction bearing»,
  «Plug and socket diameter: 4 mm each», plastic) in LD 342 23 «Block and tackle P» («Max. load: 5 N»);
* **the block**: PASCO ME-9807 «The wooden Friction Block has felt on two sides», «Dimensions: 13 cm x 5 cm x 1.7 cm»,
  «Approximate Mass: 110 g»; the loads FIPI's «три груза ... массой по (100 ± 2) г»;
* **friction** (``core.data_friction``, ``instruments_mechanical.friction_band``): wood on wood 0.28 / 0.17 and wood on
  felt 0.29 / 0.22 (one class measurement of both, Elert's spx-02), the bands of every value read for wood (μ_s
  0.25–0.62, μ_k 0.17–0.48) and the bench's assumed band for felt (μ_s 0.26–0.64, μ_k 0.22–0.62).

**Assumptions** (printed by no maker; each in the drawer and the README with its band):

* the lever's ball bearing: a starting torque τ₀ = 2 mN·m, band 0–5 mN·m (3B prints none; LD's comparable
  ball-bearing lever 342 60 «only reacts at a torque of approx. 0.2 N/cm», read as 0.2 N·cm), independent of the load;
  the arm's centre of mass at its middle hole on the holes' line (the balance weight set, as the sheet asks, with the
  pivot at the middle); the arm drawn 1.02 m long and 20 mm high (the holes span the printed 1 m);
* the pulleys' masses 20 or 50 g each (the design's band, each with its share of a bridge and the hook: LD 342 23's
  movable block is a pulley bridge 340 930 with the load hook 340 87), split into the turning sheave's own mass, 10 g
  (band 5–20 g, at most the pulley's), and the rest, the frame (the bridge's and the hook's share): a movable block's
  frame hangs on the sheave's axle with the load (``Tackle``'s ``block_mass``), a fixed bridge hangs from the stand, so
  only its sheave's weight loads its axle; their axle
  LD's 4 mm plug pin taken as the journal (r 2 mm) with plastic on steel μ = 0.3 (band 0.2–0.4), a line contact; the
  2 + 2 tackle of four 340 911 in two blocks (LD 342 23 has two 50 mm and two 100 mm pulleys: here two more 340 911 in
  their place, so that every rope's segment is vertical and every sheave the same);
* the board 1.0 m long and 20 mm thick (wood), its lower end on the table; the felt a strip on the board (the block's
  wooden face on it; the pair is the same as the block's felt face on wood);
* the dynamometers' scale lengths and moving masses (``instruments_mechanical.ASSUMED``: the school 4 N 100 mm, k 40
  N/m, band 60–120 mm; moving parts 6 g, spring 2 g); the hand's pull at 5 cm/s along the board (band 2–10 cm/s);
* g the standard 9.806 65 m/s² (the bench's place moves it by at most 0.3 %, far below a division).
"""

from __future__ import annotations

import math

from lfphys.core.mechanics import rigid as RB
from lfphys.core.mechanics.particle import G_STANDARD
from lfphys.theories.models import instruments_mechanical as IM

G = G_STANDARD

# --- the lever: 3B Scientific 1008539 ---------------------------------------------------------------------------------
LEVER = {"length": 1.0, "mass": 0.458, "holes": 21, "pitch": 0.05, "weights": (10, 0.050),
         "draw_length": 1.02, "draw_height": 0.02, "hole_d": 0.006, "pin_r": 0.004}
#: the holes' places along the arm from its middle (m), numbered 0 … 20 from the left end
HOLES = tuple(round(-0.5 + 0.05 * k, 10) for k in range(LEVER["holes"]))
#: where the ball bearing goes: the middle hole (the sheet's two-arm lever, 5.1) or the last hole (its 5.2)
PIVOTS = {"centre": 0.0, "end": -0.5}
#: the dynamometer's hole: the arm's right end (1.0 m from the end pivot, 0.5 m from the middle)
DYN_HOLE = 0.5
TAU0 = (0.002, 0.0, 0.005)            # the bearing's starting torque (N m): ASSUMED, band
WEIGHT = 0.050                         # one weight of the set (kg)

# --- dynamometers -----------------------------------------------------------------------------------------------------
DYN_LEVER = "school_5n"
DYN_PULLEY = "school_5n"
DYN_INCLINE = "school_4n"

# --- pulleys: LD 340 911 in LD 342 23 -----------------------------------------------------------------------------------
PULLEY = {"radius": 0.025, "journal_r": 0.002, "mu": (0.3, 0.2, 0.4), "max_load": IM.PARTS["ld_34223"]["max_load"]}
PULLEY_MASSES = (0.020, 0.050)         # ASSUMED ends of the design's band (kg each, the sheave with its frame's share)
SHEAVE = (0.010, 0.005, 0.020)         # ASSUMED: the turning sheave's own mass of each pulley (kg), band (at most the pulley's)
MACHINES = ("fixed", "movable", "tackle")

# --- the incline -------------------------------------------------------------------------------------------------------
BOARD = {"length": 1.0, "thick": 0.02}
BLOCK = {"mass": IM.PARTS["pasco_me9807"]["mass"], "length": 0.13, "height": 0.017, "width": 0.05}
LOAD = 0.100                           # FIPI's (100 ± 2) g
S0 = 0.05                              # ASSUMED: the block's back face from the board's lower end at the start (m)
SPEED = (0.05, 0.02, 0.10)             # the hand's speed along the board (m/s): ASSUMED, band
T_END = 10.0                           # a drag's duration (s)
SURFACES = ("wood", "felt")
PAIR = {"wood": "wood_wood", "felt": "wood_felt"}


def friction(surface: str, which: str = "nominal") -> RB.Friction:
    """The block's friction on the board (``instruments_mechanical.friction_band``: read values, felt's band assumed)."""
    mu_s, mu_k = IM.friction_band(PAIR[surface], which)
    return RB.Friction(mu_s, mu_k)


def dynamometer(key: str, zero: str = "used") -> IM.Dynamometer:
    """A dynamometer zeroed as it is used (``zero`` "used") or hanging (``zero`` "hanging", the habit)."""
    return IM.Dynamometer(key, zero_tilt=None if zero == "used" else 0.0, g=G)


# --- the lever ---------------------------------------------------------------------------------------------------------
def lever(pivot: str, arm: float, load_kg: float, phi_deg: float = 0.0, tau0: float = TAU0[0]) -> RB.Lever:
    """The 3B arm on its ball bearing at ``pivot``: the load hung ``arm`` m to the right of the pivot, the dynamometer
    at the arm's right end pulling up at ``phi_deg`` from the vertical, away from the pivot (its force to be found:
    the Pull's force is a placeholder). The bar's centre of mass at its middle; the bearing a starting torque only."""
    xp = PIVOTS[pivot]
    bar = RB.Bar(LEVER["mass"], LEVER["length"], com=(0.0 - xp, 0.0))
    piv = RB.Pivot(radius=0.0, threshold=float(tau0))
    loads = [RB.Weight(float(arm), float(load_kg), name="load"),
             RB.Pull(DYN_HOLE - xp, 1.0, direction=float(phi_deg), name="dynamometer")]
    return RB.Lever(bar, piv, loads, g=G)


def lever_pull(pivot: str, arm: float, load_kg: float, phi_deg: float = 0.0, tau0: float = TAU0[0]) -> dict:
    """The dynamometer's pull on the level lever (N): ``balance`` without friction, the static band ``lo`` … ``hi``
    (below lo the load side sinks, above hi it rises) and the closed forms beside them."""
    L = lever(pivot, arm, load_kg, phi_deg, tau0)
    b = L.band(1, "force")
    xp = PIVOTS[pivot]
    l = DYN_HOLE - xp
    c = math.cos(math.radians(phi_deg))
    moment = load_kg * G * arm + LEVER["mass"] * G * (0.0 - xp)
    return {"balance": b["balance"], "lo": b["lo"], "hi": b["hi"], "l": l, "cf": moment / (l * c),
            "cf_band": tau0 / (l * c), "moment_load": load_kg * G * arm, "moment_bar": LEVER["mass"] * G * (0.0 - xp),
            "naive": load_kg * G * arm / l}


# --- the pulleys -------------------------------------------------------------------------------------------------------
def sheave(mass: float, mu: float = PULLEY["mu"][0]) -> RB.Sheave:
    return RB.Sheave(PULLEY["radius"], float(mass), RB.Pivot(PULLEY["journal_r"], RB.Friction(float(mu))))


def split(mass: float, sheave_kg: float = SHEAVE[0]) -> tuple[float, float]:
    """A pulley's assumed mass (kg) as its turning sheave's own (``sheave_kg``, at most the whole) and its frame's
    share (the bridge and the hook)."""
    m_sh = min(float(sheave_kg), float(mass))
    return m_sh, float(mass) - m_sh


def tackle(machine: str, mass: float, mu: float = PULLEY["mu"][0], sheave_kg: float = SHEAVE[0]) -> RB.Tackle:
    """The pulleys of ``mass`` (kg each, the sheave and its frame's share; ``split``): a fixed pulley's frame hangs from
    the stand (only its sheave's weight on its axle); a movable block's frame (its pulleys' shares) hangs on the axles
    with the load (``Tackle``'s ``block_mass``)."""
    m_sh, m_fr = split(mass, sheave_kg)
    s = sheave(m_sh, mu)
    if machine == "fixed":
        return RB.Tackle(fixed=[s], g=G, max_load=PULLEY["max_load"])
    if machine == "movable":
        return RB.Tackle(moving=[s], block_mass=m_fr, g=G, max_load=PULLEY["max_load"])
    if machine == "tackle":
        return RB.Tackle(moving=[s, s], fixed=[s, s], block_mass=2.0 * m_fr, g=G, max_load=PULLEY["max_load"])
    raise ValueError(machine)


#: the dynamometer's axis from the downward vertical (degrees): the pull down over a fixed pulley holds it hook
#: upwards (180), the pull up from a movable one hook downwards (0)
PULL_TILT = {"fixed": 180.0, "movable": 0.0, "tackle": 180.0}


# --- the incline -------------------------------------------------------------------------------------------------------
def block(surface: str, load_kg: float, which: str = "nominal") -> RB.Block:
    return RB.Block(BLOCK["mass"] + float(load_kg), friction(surface, which))
