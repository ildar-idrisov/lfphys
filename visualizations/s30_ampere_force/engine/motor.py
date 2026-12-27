# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Bench C: the Westminster model motor, its coil in the solved field of the yoke with one magnet a side.

The angle θ goes from the field to the coil's normal, counterclockwise on the screen (the section is seen along +y, so
the engine's axis of rotation is −y: x to the right turns into z, up); the current is positive right-handed about the normal.
0° is the dead point: the coil lies across the field and the torque is nothing. The torque is I dΨ/dθ of the coil given as
five layers (``dc_motor.RectCoil``, ``CoilTorque``); the forces on its two sides are ``force_on_current`` on their wires."""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from lfphys.core.data import COPPER_IACS
from lfphys.core.data_alloys import CU_ETP
from lfphys.core.em import magnetic_field as mf
from lfphys.theories.approx import dc_motor as DM
from lfphys.theories.models.instruments_mechanical import TopPanBalance

from . import kit as K

TURNS = 10
HALF_WIDTH, LENGTH, OFFSETS = 0.0135, 0.041, (-0.005, -0.0025, 0.0, 0.0025, 0.005)
ARMATURE = {"length": 0.044, "width": 0.030, "thick": 0.012, "mass": 0.010}
WIRE_AREA = 0.164e-6                       # 26 swg, 0.457 mm
DEAD = math.radians(15.0)
FRICTIONS = (0.1e-3, 0.2e-3, 0.4e-3)       # N m, assumed
ARM = 0.050                                # m: the arm that presses on the balance
FLICK = 200.0                              # rpm
#: the coil's feed: (label's id, its commutator)
FEEDS = {"leads": None, "commutator": 0.0, "brush45": 45.0, "brush90": 90.0, "brush180": 180.0}
YOKE_OF = {"40": "1x40", "25": "1x25"}     # the magnets' length along the shaft, mm → the yoke

COIL = DM.RectCoil(HALF_WIDTH, LENGTH, TURNS, OFFSETS, axis=(0.0, -1.0, 0.0), ref=(1.0, 0.0, 0.0))
AREA = 2 * HALF_WIDTH * LENGTH             # m² of a turn


def commutator(feed: str):
    b = FEEDS[feed]
    return None if b is None else DM.Commutator(DEAD, math.radians(b))


@lru_cache(None)
def torque(magnets: str) -> DM.CoilTorque:
    f = K.yoke_map(YOKE_OF[magnets], "coil")
    return DM.CoilTorque.of(COIL, f.B, n=180)


@lru_cache(None)
def inertia() -> float:
    """The armature's moment of inertia (kg m²): a uniform block of 10 g (assumed) and the turns of copper."""
    a = ARMATURE
    return a["mass"] * (a["width"] ** 2 + a["thick"] ** 2) / 12 + COIL.inertia(WIRE_AREA * COPPER_IACS["density"])


@lru_cache(None)
def b0(magnets: str) -> float:
    """B (T) in the middle of the gap."""
    return float(K.yoke_map(YOKE_OF[magnets], "coil").B([[0.0, 0.0, 0.0]])[0, 0])


def uniform(magnets: str, current: float, theta):
    """The torque (N m) of the same coil in a uniform field of the middle's strength, −N I A B₀ sin θ for a current
    right-handed about the normal: it turns the normal towards the field."""
    return -TURNS * current * AREA * b0(magnets) * np.sin(theta)


@lru_cache(None)
def side_forces(magnets: str, theta_deg: float) -> tuple:
    """((F_x, F_z) of side 0, of side 1) per ampere (N/A), all turns; side 0 is the one 90° counterclockwise of the
    normal. The coil's two ends lie along e: in a uniform field their forces act along the shaft and turn nothing; in the field that
    spreads past the magnets' ends they turn the coil back (``ends_torque``), so the sides alone make more than the torque."""
    f = K.yoke_map(YOKE_OF[magnets], "coil")
    out = np.zeros((2, 2))
    for c in COIL.corners(math.radians(theta_deg)):
        # the corners run a e − l s, a e + l s, −a e + l s, −a e − l s: sides 0→1 and 2→3
        for k, (p, q) in enumerate(((0, 1), (2, 3))):
            F = mf.force_on_current(mf.Filament([c[p].tolist(), c[q].tolist()], 1.0), f, rtol=1e-6).F
            out[k] += np.array([F[0], F[2]])
    out *= TURNS / len(COIL.offsets)
    e, _, _ = COIL.frame(math.radians(theta_deg))
    n = np.array([math.cos(math.radians(theta_deg)), math.sin(math.radians(theta_deg))])
    left = np.array([-n[1], n[0]])                       # 90° counterclockwise of the normal on the screen (x, z)
    if left @ np.array([e[0], e[2]]) < 0:
        out = out[::-1]
    return tuple(map(tuple, out.tolist()))


def ends_torque(magnets: str, theta_deg: float) -> float:
    """The torque (N m per ampere, about the axis of θ) of the coil's two ends alone, all turns."""
    f = K.yoke_map(YOKE_OF[magnets], "coil")
    t = sum(float(np.dot(mf.force_on_current(mf.Filament([c[p].tolist(), c[q].tolist()], 1.0), f, rtol=1e-6).T, COIL.axis))
            for c in COIL.corners(math.radians(theta_deg)) for p, q in ((1, 2), (3, 0)))
    return t * TURNS / len(COIL.offsets)


def arm_reading(T: float):
    """The balance's display with the shaft's 50 mm arm fastened to a weight on its pan (tared without a current): a torque that
    presses the arm down reads positive."""
    b = TopPanBalance(K.BALANCE, g=K.G)
    b.tare(0.050)
    return b.read(0.050, T / ARM)


def starts(magnets: str, current: float, feed: str, friction: float) -> list:
    return DM.self_start(torque(magnets), current, friction, commutator(feed))


def dead_angle(magnets: str, current: float, feed: str, friction: float):
    """How far (degrees) from the dead point the coil must be turned forward to move by itself; None if it moves from
    nowhere forward in the first half turn, or if what drives it forward drives it back again (its mean torque over a turn is not
    forward: the brushes turned by 90° or more). Whether it then runs: ``starting``."""
    com = commutator(feed)
    if DM.mean_torque(torque(magnets), current, com) < 1e-6 * current * torque(magnets).peak():
        return None
    s = [p for p in starts(magnets, current, feed, friction) if p[0] < math.pi]
    return math.degrees(s[0][0]) if s else None


GRID = 7200                                # places of a turn (0.05°) at which the work is summed


@lru_cache(None)
def _drive(magnets: str, feed: str):
    """The torque per ampere (N m/A) forward, the commutator's sense counted, at ``GRID`` places of a turn and once more at its end."""
    th = 2 * math.pi * np.arange(GRID + 1) / GRID
    com = commutator(feed)
    return th, np.array([1.0 if com is None else com.sign(a) for a in th]) * torque(magnets).dPsi(th)


def reach(magnets: str, current: float, feed: str, friction: float, theta0: float) -> float:
    """How far forward (turns) the coil let go at rest at ``theta0`` (rad) gets before it stands for the first time; inf: it goes on for
    ever, 0: it does not move forward. The coil has at θ the energy ∫(T − friction) dθ from θ₀ on, and both parts of it depend on the
    place alone, so the first place where that is spent is where it stands, whatever its inertia (``run`` gives the same: a test)."""
    th, k = _drive(magnets, feed)
    d = th[1]
    j = theta0 / d
    a = int(math.floor(j + 1e-9))
    f = current * k[:-1] - friction
    if np.interp(j % GRID, np.arange(GRID + 1), np.append(f, f[0])) <= 0.0:
        return 0.0
    turn = np.roll(f, -a)                                          # one turn from the place of the start on
    gain = float(np.sum(turn)) * d
    w = np.cumsum(0.5 * (turn + np.roll(turn, -1))) * d - (j - a) * d * turn[0]
    n = 0
    while True:
        low = np.nonzero(w + n * gain <= 0.0)[0]
        low = low[low > 0] if n == 0 else low                      # (a start inside the first step has gained nothing yet)
        if len(low):
            return n + (low[0] + 1 - (j - a)) / GRID
        if gain >= 0.0:
            return math.inf
        n += 1


def starting(magnets: str, current: float, feed: str, friction: float) -> dict:
    """Where the coil let go at rest starts to run: ``first`` and ``last``, the angles (degrees from the dead point) between which it does,
    or None with ``why``: "weak" (the friction is larger than the torque at every angle), "stops" (it moves, but spends at the next dead
    point more than it has), "back" (a constant current turns it back), "fro" (its commutator drives it forward and back alike), "other"
    (backwards). The coil let go earlier has gained more at every later place, so the first angle decides whether it runs at all."""
    ct, com = torque(magnets), commutator(feed)
    out = {"first": None, "last": None, "why": None}
    mean, peak = float(DM.mean_torque(ct, current, com)), current * ct.peak()
    if peak <= friction:
        return {**out, "why": "weak"}
    if com is None:
        return {**out, "why": "back"}
    if mean < 1e-6 * peak:
        return {**out, "why": "fro" if mean > -1e-6 * peak else "other"}
    a = dead_angle(magnets, current, feed, friction)
    runs = lambda x: reach(magnets, current, feed, friction, math.radians(x)) == math.inf  # noqa: E731
    lo, hi = a + 0.02, 180.0
    if not runs(lo):
        return {**out, "why": "stops"}
    while hi - lo > 0.02:
        x = 0.5 * (lo + hi)
        lo, hi = (x, hi) if runs(x) else (lo, x)
    return {"first": a, "last": lo, "why": None}


def run(magnets: str, current: float, feed: str, friction: float, theta0: float, omega0: float, t_end: float):
    return DM.rotor_run(torque(magnets), inertia(), friction, current, commutator=commutator(feed), theta0=theta0,
                        omega0=omega0, t_end=t_end)


# --- the winding held still -------------------------------------------------------------------------------------------------
def warming(current: float) -> float:
    """How fast (K/s) the winding warms from 20 °C with the current held and no cooling: ρ I²/(A² c ρ_m)."""
    cp = float(np.interp(20.0, *zip(*CU_ETP["cp"])))
    return current ** 2 * COPPER_IACS["rho20"] / (WIRE_AREA ** 2 * cp * COPPER_IACS["density"])


def time_to(t_C: float, current: float) -> float:
    """The time (s) in which it comes from 20 °C to ``t_C``, its resistance rising with it: dT/dt = rate (1 + α ΔT)."""
    a = COPPER_IACS["alpha20"]
    return math.log1p(a * (t_C - 20.0)) / (a * warming(current))
