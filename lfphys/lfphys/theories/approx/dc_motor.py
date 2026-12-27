# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Direct-current motors with permanent magnets (AB3 design S30 §4.3, step E-LOR), SI units: a small motor from its data
sheet, the weight it lifts, the motor as an element of a lumped circuit; and a model motor's coil in a given field with
its commutator, its dead position and a flick.

**The motor line** (``MotorLine``). One winding of resistance R turning at ω in a constant flux, k the EMF per ω and the
torque per ampere (one number in SI units, by the conservation of energy):

    V = R I + k ω,          M = k I − M_loss(ω).

A data sheet prints the no-load speed and current (ω₀, I₀) and one loaded point (ω₁, I₁) at one voltage V; both lie on
the first line, so

    k = V (I₁ − I₀)/(I₁ ω₀ − I₀ ω₁),        R = (V − k ω₀)/I₀.

The no-load torque k I₀ is what the motor's own losses take at ω₀. The two operating points do not say how it depends on
the speed; ``loss`` = "constant" (brushes and bearings as dry friction, the same at rest) or "viscous" (∝ ω) are the two
ends, a number from 0 to 1 the viscous share of k I₀ between them:

    M_loss(ω) = k I₀ [(1 − share) sgn ω + share ω/ω₀].

The numbers a sheet prints beside the points (the torque, the power) are not used in the fit: ``predict`` compares them,
and with the rounding of the printed digits they bound the share (``open_shares``). PHYWE's 09475-01: the torque printed as
5.0 mN m excludes the purely viscous loss (at least 5.12 mN m) and leaves a viscous share up to 0.78 open; the constant loss,
the default, is the simplest one it admits, not the only one. ``rounding_band`` gives the lines left open at one share.

**The lift** (``hoist``). A weight on a thread of a pulley of radius r on the shaft, standing on the table until the
torque lifts it:

    L I′ = V − R I − k ω,       (J + m r²) ω′ = k I − M_loss − m g r.

At rest I = (V/R)(1 − e^{−Rt/L}) until k I = m g r + the loss's dry part (it holds as much as it brakes); from there on
the equations are linear with constant coefficients and are solved in closed form (``_Linear``: the exponential of a
2 × 2 matrix), the arrival at the height by Brent's method on x(t). An integrator that switches the sign of the friction
at ω = 0 chatters and does not end there. The speed does not change its sign during a lift with constant loss: from the
lift-off (I at its final value, ω = 0) the energy ½L(I − I∞)² + ½J(ω − ω∞)² only falls.

**The element** (``MotorElement``, an element of ``lfphys.theories.approx.circuits`` with the internal unknowns i, ω
and the shaft's angle φ), so that a supply's output resistance and current limit, meters, switches and other loads act
on the motor. Dry friction is a set of states, not a sign function: *held* (ω = 0 while the torque lies between two
thresholds), *forward*, *backward*, changed by the circuit's located events (``starts``, ``stops``), and the weight is
on the thread or stands on the table (``lands``; then the rotor turns alone and the thread hangs loose). The DC operating
point is the steady running state (the weight rising at constant speed), or the held rotor.

**A model motor's coil** (``RectCoil``, ``CoilTorque``, ``Commutator``, ``rotor_run``). N turns lie in layers at offsets
along the coil's normal n(θ) = cos θ · ref + sin θ · (axis × ref) (right-handed about the shaft ``axis``). The flux
linkage Ψ(θ) = (N/n_layers) Σ ∫∫ B·n dA over the layers' rectangles; the torque about the axis of the current I (sense
right-handed about n)

    M = I dΨ/dθ         (the virtual work of a rigid coil at constant current),

which ``RectCoil.torque_path`` computes a second way, as ∮ r × (I dl × B). One mean turn instead of layers is a
different curve where the field is not uniform (the design's §6.3). The commutator gives the current the sign that keeps
the torque's sense, none within ``dead_arc`` of the two positions where it changes; ``brush_angle`` turns the brushes.
``rotor_run`` integrates J ω′ = s I dΨ/dθ − M_friction sgn ω − (drag) ω from edge to edge of the commutator, with a rest
wherever ω = 0 and the torque does not exceed the friction, and at an edge without a dead arc towards which the current turns
the coil from both sides.

**Not modelled**: the torque's ripple and the winding's inductance's dependence on the angle, the armature's reaction on
the flux, iron losses as such (inside ``loss``), the contact voltage of brushes, the winding's warming (``MotorLine.warmer``
gives the line of a warmer one), thread mass and stretch; in ``rotor_run`` the coil's inductance (a time of L/R ~ 0.1 ms
against 100 ms) and sparks.

Design: lfphys/sources/explore_AB3_2026-12-25_design.md, S30 §3 (benches C, D), §6.3, §6.4; its prototypes: s30_lift.py,
s30_motor.py in lfphys/sources/explore_AB3_2026-12-25/.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import NamedTuple

import numpy as np
from scipy import constants as sc
from scipy.integrate import solve_ivp
from scipy.optimize import brentq, minimize_scalar

from lfphys.codes import coded
from lfphys.core.data import COPPER_IACS
from lfphys.i18n import T
from lfphys.theories.approx.circuits_elements import Element

ABOUT = {
    "layer": "theories", "kind": "approximation",
    "title": T("A direct-current motor from its data sheet, the weight it lifts, and a coil turning in a field"),
    "statement": T("The motor line V = RI + kω, M = kI − M_loss exactly through two printed points of a data sheet; "
                   "the steady speed, current and efficiency under a load; the start and the lift of a weight in "
                   "closed form with the energy ledger; the motor as a circuit element with the speed as an unknown "
                   "and dry friction as located states; a flat coil given in layers: its flux linkage and torque "
                   "I dΨ/dθ in any static field, a commutator with a dead arc, rest, the dead position and a flick."),
    "validity": T("a permanent-magnet motor with one constant k and one constant R (no saturation, no armature "
                  "reaction, no brush voltage, no warming, no torque ripple); the loss torque constant, "
                  "proportional to the speed or a mixture of the two (two operating points do not say which); a "
                  "massless thread on one radius; the coil's own field and inductance left out of its motion"),
    "basis": [T("Newton's second law and Kirchhoff's voltage law for a rotor and its winding; the virtual work of a "
                "rigid circuit in a static field, M = I dΨ/dθ"),
              T("PHYWE: motor 12 V DC, 09475-01 (product page) and experiment P9501400 (the lift's bench)")],
    "conflicts": [T("lfphys.core.em.induction: a real winding's current also changes the flux it turns in; here the "
                    "field is given"),
                  T("a real motor's losses are neither constant nor proportional to the speed: the two loss models "
                    "are the ends of what two operating points allow, and near the stall their efficiencies differ by "
                    "more than a factor 2; a torque printed beside the points narrows this (PHYWE 09475-01: it excludes "
                    "the purely viscous loss and leaves a viscous share of up to 0.78)")],
}

RPM = 2.0 * math.pi / 60.0       # rad/s per turn a minute
LOSSES = ("constant", "viscous")
MAX_OFF = 0.10                   # a sheet's own numbers further apart than this are refused

#: Motors by their makers' pages. PHYWE «Motor, 12 V DC» 09475-01 (item 1646, phywe.com, read 2026-12-25, sha256
#: 6e4f36b08dea4d8c…): «nominal voltage: 12. 0 V», «voltage range: 6...24 V», «idle-running speed: 5800 rpm», «no load
#: current: 0.08 A», «rotation speed at max. efficiency: 4750 rpm», «current: 0.35 A», «moment: 5.0 mNm», «engine
#: performance: 2.5 Watt». Not printed: the winding's resistance and inductance, the rotor's inertia, the pulley, how the
#: loss depends on the speed (``open_shares``: a viscous share of 0 to 0.78 fits the printed torque and power).
MOTORS = {
    "phywe_09475_01": {
        "title": T("PHYWE motor 09475-01, 12 V DC"),
        "sheet": {"V": 12.0, "n0_rpm": 5800.0, "I0": 0.08, "n1_rpm": 4750.0, "I1": 0.35, "torque": 5.0e-3, "power": 2.5},
        "voltage_range": (6.0, 24.0),
    },
}


def _bad(msg, **kw):
    return coded(ValueError(msg), "motor.bad_input", **kw)


def _num(x, what):
    x = float(x)
    if not math.isfinite(x):
        raise _bad(T("{what} must be a finite number", what=what))
    return x


def _pos(x, what, zero=False):
    x = float(x)
    if not (math.isfinite(x) and (x >= 0.0 if zero else x > 0.0)):
        raise _bad(T("{what} must be ≥ 0 (it is {x:.4g})", what=what, x=x) if zero
                   else T("{what} must be > 0 (it is {x:.4g})", what=what, x=x))
    return x


# ------------------------------------------------------------------------------------------------------------------
# the motor line

def _share(loss) -> float:
    """The viscous share of the no-load torque of a loss model: a name or a number from 0 to 1."""
    if isinstance(loss, str):
        if loss in LOSSES:
            return float(LOSSES.index(loss))
    elif 0.0 <= float(loss) <= 1.0:
        return float(loss)
    raise _bad(T("a motor's loss is \"constant\", \"viscous\" or a viscous share from 0 to 1"))


class Steady(NamedTuple):
    """A steady state: the current I (A), the speed ω (rad/s, > 0 against the load) and the efficiency (the mechanical
    power given to the load over the electrical power taken; 0 when either of them is not positive)."""
    I: float
    omega: float
    eta: float


@dataclass(frozen=True)
class MotorLine:
    """V = R I + k ω, M = k I − M_loss(ω): ``k`` (V s = N m/A), ``R`` (Ω), the no-load current ``I0`` (A) at the no-load
    speed ``w0`` (rad/s); ``loss``: "constant" (M_loss = k I0 against the motion, and as much static friction),
    "viscous" (k I0 ω/w0) or a number from 0 to 1, the viscous share of k I0 (the rest constant). ``sheet``: the printed
    numbers it was made from."""
    k: float
    R: float
    I0: float
    w0: float
    loss: str | float = "constant"
    sheet: dict | None = field(default=None, compare=False)

    def __post_init__(self):
        _pos(self.k, T("the motor constant k"))
        _pos(self.R, T("the winding's resistance"))
        _pos(self.I0, T("the no-load current"), zero=True)
        _pos(self.w0, T("the no-load speed"))
        _share(self.loss)

    @classmethod
    def from_sheet(cls, V: float, n0_rpm: float, I0: float, n1_rpm: float, I1: float, *, torque: float | None = None,
                   power: float | None = None, loss: str | float = "constant") -> "MotorLine":
        """The line through a sheet's no-load point (n₀, I₀) and one loaded point (n₁, I₁), both at the voltage ``V``
        (speeds in turns a minute). ``torque`` (N m) and ``power`` (W) printed at the loaded point are not used in the
        fit; a sheet whose own numbers differ from the line by more than 10 % is refused
        (``motor.sheet_inconsistent``)."""
        V, I0 = _pos(V, T("the sheet's voltage")), _pos(I0, T("the no-load current"))
        w0, w1 = _pos(n0_rpm, T("the no-load speed")) * RPM, _pos(n1_rpm, T("the loaded speed")) * RPM
        if not (I1 > I0 and w1 < w0):
            raise _bad(T("a loaded motor runs slower and takes more current than without a load: check the sheet's two "
                         "points"))
        k = V * (I1 - I0) / (I1 * w0 - I0 * w1)
        line = cls(k, (V - k * w0) / I0, I0, w0, loss,
                   {"V": V, "n0_rpm": float(n0_rpm), "I0": I0, "n1_rpm": float(n1_rpm), "I1": float(I1),
                    "torque": torque, "power": power})
        for name, p in line.predict().items():
            if p["sheet"] is not None and abs(p["off"]) > MAX_OFF:
                raise coded(ValueError(T("the sheet's numbers do not fit one motor line: {name} is printed as {sheet:.4g}, "
                                         "the line through the two points gives {model:.4g}", name=p["title"],
                                         sheet=p["sheet"], model=p["model"])), "motor.sheet_inconsistent", quantity=name)
        return line

    def predict(self) -> dict:
        """What the line gives at the sheet's loaded point beside what the sheet prints: {"torque" (N m), "power"
        (W): {title, sheet, model, off (relative)}}."""
        s = self.sheet
        if s is None:
            raise _bad(T("this motor was not made from a data sheet"))
        w1 = s["n1_rpm"] * RPM
        M = self.k * s["I1"] - self.loss_torque(w1)
        out = {}
        for name, title, val in (("torque", T("the torque"), M), ("power", T("the power"), M * w1)):
            printed = s.get(name)
            out[name] = {"title": title, "sheet": printed, "model": val,
                         "off": None if printed is None else val / printed - 1.0}
        return out

    # the loss: M_c (dry, also at rest) and b (N m s) with M_loss = M_c sgn ω + b ω
    @property
    def dry(self) -> float:
        return self.k * self.I0 * (1.0 - _share(self.loss))

    @property
    def viscous(self) -> float:
        return self.k * self.I0 / self.w0 * _share(self.loss)

    def loss_torque(self, omega: float) -> float:
        """M_loss(ω) (N m), against the motion (0 at rest: there it is whatever holds, up to ``dry``)."""
        return math.copysign(self.dry, omega) * (omega != 0.0) + self.viscous * omega

    def with_loss(self, loss: str | float) -> "MotorLine":
        """The same line with another loss model (a name or a viscous share)."""
        return replace(self, loss=loss)

    def warmer(self, dT: float) -> "MotorLine":
        """The motor with its copper winding ``dT`` (K) warmer than at the sheet's measurement (taken as 20 °C):
        R (1 + α₂₀ dT); the magnets' own weakening with temperature is left out."""
        return replace(self, R=_pos(self.R * (1.0 + COPPER_IACS["alpha20"] * float(dT)), T("the winding's resistance")))

    def steady(self, V: float, torque: float = 0.0, *, hanging: bool = False, R_ext: float = 0.0) -> Steady | None:
        """The steady state at the supply voltage ``V`` (through ``R_ext``, 0: directly) with the load ``torque`` ≥ 0
        (N m) against the forward sense; None when the rotor stays at rest (stalled; its current is V/(R + R_ext)).

        ``hanging``: False, the load only resists a forward motion (a weight standing on the table, a brake); True, it
        acts always (a weight in the air): it may turn the motor backwards, which is then a generator."""
        torque, R = _pos(torque, T("a load's torque"), zero=True), self.R + _pos(R_ext, T("a series resistance"), zero=True)
        V = _num(V, T("the supply voltage"))
        drive = self.k * V / R
        up, down = torque + self.dry, (torque if hanging else 0.0) - self.dry
        if drive > up:
            load, net = torque, drive - up
        elif drive < down:
            load, net = (torque if hanging else 0.0), drive - down
        else:
            return None
        w = net / (self.k ** 2 / R + self.viscous)
        I = (V - self.k * w) / R
        p_in, p_out = V * I, load * w
        return Steady(I, w, p_out / p_in if p_in > 0.0 and p_out > 0.0 else 0.0)

    def stall(self, V: float) -> dict:
        """The rotor held at ``V``: {"I": V/R (A), "torque": the torque it gives beyond its own friction (N m), "heat":
        V²/R (W)}."""
        I = _num(V, T("the supply voltage")) / self.R
        return {"I": I, "torque": max(self.k * abs(I) - self.dry, 0.0) * (1.0 if I >= 0 else -1.0), "heat": I * I * self.R}

    def best(self, V: float) -> dict:
        """The load of the largest efficiency at ``V`` > 0: {"I", "torque", "omega", "eta"}. With ω = (V − RI)/k and
        M = kI − M_c − bω the efficiency Mω/(VI) = (c − aI − d/I)/V has its maximum at I = √(d/a); constant loss:
        I = √(I₀V/R), η = (1 − √(I₀R/V))². A motor without losses (I₀ = 0) has no such load: refused."""
        V = _pos(V, T("the supply voltage"))
        if self.I0 == 0.0:
            raise _bad(T("a motor without losses has no load of the best efficiency: it only grows as the load falls"))
        h = self.viscous / self.k ** 2
        a = self.R * (1.0 + h * self.R)
        d = V * (self.dry / self.k + h * V)
        I = math.sqrt(d / a)
        w = (V - self.R * I) / self.k
        if not w > 0.0:
            raise _bad(T("at {V:.4g} V the motor does not overcome its own friction", V=V))
        M = self.k * I - self.loss_torque(w)
        return {"I": I, "torque": M, "omega": w, "eta": M * w / (V * I)}


def _rounded_sets(sheet, dn, dI, n):
    """The sets of printed numbers within their rounding (n values each): (k, R, I₀, I₁, ω₀, ω₁) as arrays."""
    q = np.linspace(-1.0, 1.0, int(n))
    n0, I0, n1, I1 = np.meshgrid(sheet["n0_rpm"] + dn * q, sheet["I0"] + dI * q, sheet["n1_rpm"] + dn * q,
                                 sheet["I1"] + dI * q, indexing="ij")
    w0, w1 = n0 * RPM, n1 * RPM
    k = sheet["V"] * (I1 - I0) / (I1 * w0 - I0 * w1)
    return k, (sheet["V"] - k * w0) / I0, I0, I1, w0, w1


def rounding_band(sheet: dict, *, dn: float = 25.0, dI: float = 0.005, dM: float = 5e-5, dP: float = 0.05,
                  n: int = 11, loss: str | float = "constant") -> list[MotorLine]:
    """The motor lines that a sheet's printed digits leave open at one loss model (a name or a viscous share): n₀ and n₁
    within ±``dn`` (rpm), I₀ and I₁ within ±``dI`` (A) on a grid of ``n`` values each, kept when the torque and the power
    at the loaded point still print as the sheet's (within ±``dM`` N m, ±``dP`` W). ``sheet``: ``from_sheet``'s arguments
    with torque and power. The digits are taken as one motor's readings, rounded: a maker's spread is not in them.

    A loss model that no set fits is excluded by the sheet: refused (``motor.sheet_inconsistent``), not an empty list. The
    whole band of a sheet runs over the shares that ``open_shares`` gives, not over one model."""
    share = _share(loss)
    k, R, I0, I1, w0, w1 = _rounded_sets(sheet, dn, dI, n)
    M = k * (I1 - I0 * (1.0 - share + share * w1 / w0))
    ok = (np.abs(M - sheet["torque"]) <= dM * (1 + 1e-9)) & (np.abs(M * w1 - sheet["power"]) <= dP * (1 + 1e-9)) & (R > 0)
    if not ok.any():
        raise coded(ValueError(T("the sheet's printed torque and power exclude a loss with a viscous share of {share:.3g}: "
                                 "within the rounding of its speeds and currents the torque lies between {lo:.4g} and "
                                 "{hi:.4g} N m", share=share, lo=float(M.min()), hi=float(M.max()))),
                    "motor.sheet_inconsistent")
    return [MotorLine(*map(float, v), loss) for v in zip(k[ok], R[ok], I0[ok], w0[ok])]


def open_shares(sheet: dict, *, dn: float = 25.0, dI: float = 0.005, dM: float = 5e-5, dP: float = 0.05,
                n: int = 11) -> tuple[float, float] | None:
    """(least, largest) viscous share of the no-load torque with which a sheet's printed torque and power still agree within
    their rounding (``rounding_band``'s arguments); None: with none. For every set of the grid the torque k(I₁ − I₀) +
    share·k I₀(1 − ω₁/ω₀) grows linearly with the share, so its bounds are exact there."""
    k, R, I0, I1, w0, w1 = _rounded_sets(sheet, dn, dI, n)
    lo = np.maximum(sheet["torque"] - dM, (sheet["power"] - dP) / w1)
    hi = np.minimum(sheet["torque"] + dM, (sheet["power"] + dP) / w1)
    base, slope = k * (I1 - I0), k * I0 * (1.0 - w1 / w0)
    a, b = np.maximum((lo - base) / slope, 0.0), np.minimum((hi - base) / slope, 1.0)
    ok = (a <= b) & (R > 0)
    return (float(a[ok].min()), float(b[ok].max())) if ok.any() else None


# ------------------------------------------------------------------------------------------------------------------
# the linear motion between two changes of state

class _Linear:
    """L I′ = V − R I − k ω, J ω′ = k I − τ − b ω from (I, ω) at t = 0, in closed form (τ constant; L = 0: I follows ω).
    ``state(t)`` → (I, ω), ``integral(t)`` → (∫I dt, ∫ω dt)."""

    def __init__(self, k, R, b, tau, V, L, J, I, w):
        self.L = L
        det = R * b + k * k                                    # of [[R, k], [−k, b]]
        self.zs = np.array([(b * V + k * tau) / det, (k * V - R * tau) / det])          # the steady (I, ω)
        self.k, self.R, self.V = k, R, V
        if L > 0.0:
            self.A = np.array([[-R / L, -k / L], [k / J, -b / J]])
            self.Ai = np.array([[-b * L, k * J], [-k * L, -R * J]]) / det               # A⁻¹
            self.d0 = np.array([I, w]) - self.zs
            s = 0.5 * (self.A[0, 0] + self.A[1, 1])
            disc = (0.5 * (self.A[0, 0] - self.A[1, 1])) ** 2 + self.A[0, 1] * self.A[1, 0]
            self.s, self.disc = s, disc
            if disc >= 0.0:                                    # two real rates, the slow one without cancellation
                fast = s - math.sqrt(disc)
                self.rates = (det / (L * J) / fast, fast)
            self.slow = -1.0 / (self.rates[0] if disc >= 0.0 else s)
        else:
            self.rate = -(b + k * k / R) / J
            self.dw = w - self.zs[1]
            self.slow = -1.0 / self.rate

    def _phi_d(self, t):
        """exp(A t) d0 (…, 2): e^{st}[c(t) d0 + σ(t)(A − s)d0], c = cosh(δt), σ = sinh(δt)/δ, δ² = disc."""
        t = np.asarray(t, float)
        if self.disc >= 0.0:
            r1, r2 = self.rates
            e1, e2 = np.exp(r1 * t), np.exp(r2 * t)
            c = 0.5 * (e1 + e2)
            dt = 0.5 * (r1 - r2) * t
            sig = np.where(dt < 1e-3, np.exp(self.s * t) * t * (1.0 + dt * dt / 6.0 * (1.0 + dt * dt / 20.0)),
                           0.5 * (e1 - e2) / np.where(r1 > r2, 0.5 * (r1 - r2), 1.0))
        else:
            dl = math.sqrt(-self.disc)
            c, sig = np.exp(self.s * t) * np.cos(dl * t), np.exp(self.s * t) * np.sin(dl * t) / dl
        m = (self.A - self.s * np.eye(2)) @ self.d0
        return c[..., None] * self.d0 + sig[..., None] * m

    def state(self, t):
        t = np.asarray(t, float)
        if self.L > 0.0:
            z = self.zs + self._phi_d(t)
            return z[..., 0], z[..., 1]
        w = self.zs[1] + self.dw * np.exp(self.rate * t)
        return (self.V - self.k * w) / self.R, w

    def integral(self, t):
        t = np.asarray(t, float)
        if self.L > 0.0:
            z = self.zs * t[..., None] + (self._phi_d(t) - self.d0) @ self.Ai.T
            return z[..., 0], z[..., 1]
        W = self.zs[1] * t + self.dw * np.expm1(self.rate * t) / self.rate
        return (self.V * t - self.k * W) / self.R, W


@dataclass
class HoistRun:
    """A lift: times ``t`` (s) from the switch, the current ``I`` (A), the speed ``omega`` (rad/s) and the height ``x``
    (m); ``ledger`` (J, over the whole run): electrical = heat + friction + lifted + kinetic + field + residual (heat
    and friction by quadrature of the closed forms' squares); ``stalled``: the weight never left the table (the run then
    shows the current's rise); ``t_start``: the moment the weight lifts off; ``time``: the moment it reaches the height
    (None if stalled); ``eta``: the weight's energy over the electrical energy of the whole run; ``steady``: the
    steady state it tends to. ``at(t)`` → (I, ω, x) at any time of the run."""
    t: np.ndarray
    I: np.ndarray
    omega: np.ndarray
    x: np.ndarray
    ledger: dict
    stalled: bool
    t_start: float | None
    time: float | None
    eta: float
    steady: Steady | None
    at: object = field(repr=False, default=None)


def hoist(motor: MotorLine, radius: float, mass: float, height: float, V: float, J: float, L: float, *, g: float = sc.g,
          n: int = 400) -> HoistRun:
    """The motor switched on at t = 0 at the voltage ``V`` > 0 lifts ``mass`` (kg), which stands on the table with a
    taut thread on the pulley's ``radius`` (m), up to ``height`` (m). ``J`` (kg m²): the rotor's and the pulley's
    inertia; ``L`` ≥ 0 (H): the winding's inductance. Closed forms (module docstring); ``n``: the number of reported
    times (more densely over the start)."""
    r, m = _pos(radius, T("the pulley's radius")), _pos(mass, T("the mass"), zero=True)
    h, V = _pos(height, T("the height")), _pos(V, T("the supply voltage"))
    J, L, g = _pos(J, T("the rotor's inertia")), _pos(L, T("the inductance"), zero=True), _pos(g, T("the gravitational acceleration"))
    k, R, b = motor.k, motor.R, motor.viscous
    load, hold = m * g * r, m * g * r + motor.dry
    te = L / R
    st = motor.steady(V, load)
    if st is None:
        tf = 10.0 * te if te > 0.0 else 1.0
        ts, ph = tf, None
    else:
        ts, ph = (-te * math.log1p(-hold * R / (k * V)) if te > 0.0 else 0.0), None
        ph = _Linear(k, R, b, hold, V, L, J + m * r * r, hold / k, 0.0)
        phi = h / r
        hi = phi / ph.zs[1]
        while ph.integral(hi)[1] < phi:
            hi *= 2.0
        tf = ts + brentq(lambda t: float(ph.integral(t)[1]) - phi, 0.0, hi, xtol=1e-16 * hi, rtol=8.9e-16)

    def rest(t):
        return -V / R * np.expm1(-t / te) if te > 0.0 else np.full(np.shape(t), V / R)

    def at(t):
        t = np.asarray(t, float)
        if np.any(t < 0.0) or np.any(t > tf * (1 + 1e-12)):
            raise _bad(T("a time outside the run"))
        I0, w0, x0 = rest(t), np.zeros(t.shape), np.zeros(t.shape)
        if ph is None:
            return I0, w0, x0
        u = np.maximum(t - ts, 0.0)
        (I1, w1), (_, a1) = ph.state(u), ph.integral(u)
        on = t >= ts
        return np.where(on, I1, I0), np.where(on, w1, w0), np.where(on, r * a1, x0)

    t = np.linspace(0.0, tf, max(int(n), 8))
    if ph is not None:
        t = np.union1d(t, np.linspace(0.0, min(tf, ts + 8.0 * ph.slow), max(int(n) // 2, 4)))
        t = np.union1d(t, [ts])
    I, w, x = at(t)
    # the ledger: the electrical energy from the closed ∫I dt, the losses by Gauss–Legendre on panels
    q_rest = V / R * (ts + te * math.expm1(-ts / te)) if te > 0.0 else (V / R * ts)
    q, wl = np.polynomial.legendre.leggauss(12)

    def quad(f, a, b_, scale):
        if b_ <= a:
            return 0.0
        e = np.linspace(a, b_, int(min(max(8, 4 * (b_ - a) / scale), 4000)) + 1)
        s = 0.5 * (e[1:] + e[:-1])[:, None] + 0.5 * np.diff(e)[:, None] * q
        return float(np.sum(f(s) * wl * 0.5 * np.diff(e)[:, None]))

    heat = quad(lambda s: R * rest(s) ** 2, 0.0, ts, te if te > 0 else ts or 1.0)
    fric, charge = 0.0, q_rest
    if ph is not None:
        fast = min(te, ph.slow) if te > 0 else ph.slow
        heat += quad(lambda s: R * ph.state(s)[0] ** 2, 0.0, tf - ts, fast)
        fric = motor.dry * h / r + quad(lambda s: b * ph.state(s)[1] ** 2, 0.0, tf - ts, fast)
        charge += float(ph.integral(tf - ts)[0])
    led = {"electrical": V * charge, "heat": heat, "friction": fric, "lifted": m * g * float(x[-1]),
           "kinetic": 0.5 * (J + m * r * r) * float(w[-1]) ** 2, "field": 0.5 * L * float(I[-1]) ** 2}
    led["residual"] = led["electrical"] - sum(v for a, v in led.items() if a != "electrical")
    return HoistRun(t, I, w, x, led, ph is None, None if ph is None else ts, None if ph is None else tf,
                    led["lifted"] / led["electrical"], st, at)


# ------------------------------------------------------------------------------------------------------------------
# the motor as an element of a circuit

@dataclass(frozen=True)
class Weight:
    """A weight on a thread wound on the motor's pulley: ``mass`` (kg), the pulley's ``radius`` (m), its height
    ``start`` above the table at the beginning (m; 0: standing on it with a taut thread), the ``height`` whose passing
    is recorded as the event "top" (None: none).

    With ``start`` > 0 a transient begins in one of two ways: held at that height and let go at t₀,
    ``start=element.at_rest(circuit)`` (``MotorElement.at_rest``), or already moving at the steady speed there,
    ``start="dc"``. ``start="zero"`` would put it on the table and is refused."""
    mass: float
    radius: float
    start: float = 0.0
    height: float | None = None
    g: float = sc.g

    def __post_init__(self):
        _pos(self.mass, T("the mass"))
        _pos(self.radius, T("the pulley's radius"))
        _pos(self.start, T("the weight's height at the start"), zero=True)
        _pos(self.g, T("the gravitational acceleration"))
        if self.height is not None:
            _pos(self.height, T("the height"))


class MotorElement(Element):
    """A motor (``MotorLine``) between the nodes ``a`` (+) and ``b`` of a lumped circuit; the internal unknowns: the
    winding's current "<name>.i" (A, from a to b), the speed "<name>.w" (rad/s) and the shaft's angle "<name>.phi"
    (rad; the weight's height is radius × phi):

        d/dt(L i) + R i + k ω − (v_a − v_b) = 0,   d/dt(J* ω) − k i + τ + M_loss = 0,   dφ/dt − ω = 0,

    J* = ``J`` + m r² and τ = m g r while the ``weight`` hangs on the thread. ``brake`` (N m): a further dry friction on
    the shaft (a Prony brake). ``L`` ≥ 0: take 0 where a supply may reach its current limit (a constant-current source in
    series with an inductance fixes a current that the inductance also stores: the solver refuses the index-2 problem,
    ``circuit.singular_restart``; a capacitor across the supply's terminals removes it too); with L = 0 the current
    follows the speed without delay (L/R is some 0.4 ms).

    The states and events ("starts", "backs", "stops", "lands", "top") are in the module's docstring. The weight's kinetic
    energy lost when it lands is booked as dissipated. A thread that hangs loose and is wound up again would jerk the
    weight up: refused (``motor.thread_jerk``).

    The DC operating point (``Circuit.dc``, a transient's start="dc") is the steady running state at the sources'
    values: the weight rises (or, hanging, sinks) at constant speed, or the rotor is held; φ is the start's. ``at_rest``
    gives the first state of a run that lets the rotor and its weight go from rest.

    A motor turning faster than its supply drives it sends its current back into the supply, and the circuit's sources take
    it (the E3610A turned from 6 to 3 V under a running motor: −0.31 A); a real series-regulated supply does not, its motor
    runs down on its own friction. Where that matters put a diode in series (``theories.models.circuit_devices.Diode``)
    or a resistor across the supply; ``rotor_run``'s supply takes nothing back."""

    linear = False
    #: speeds (rad/s) and angles (rad) below which the rotor counts as at rest, the weight as on the table
    W_TOL, PHI_TOL = 1e-7, 1e-7
    EVENTS = ("starts", "backs", "stops", "lands", "top")

    def __init__(self, name, a, b, motor: MotorLine, *, J: float, L: float = 0.0, weight: Weight | None = None,
                 brake: float = 0.0):
        super().__init__(name, a, b)
        self.motor, self.weight = motor, weight
        self.J = _pos(J, T("the rotor's inertia"))
        self.L = _pos(L, T("the inductance"), zero=True)
        self.dry = motor.dry + _pos(brake, T("a brake's torque"), zero=True)
        self.tau = weight.mass * weight.g * weight.radius if weight else 0.0
        self.Jm = weight.mass * weight.radius ** 2 if weight else 0.0
        self.phi0 = weight.start / weight.radius if weight else 0.0
        self.internal = (("i", "i", None), ("w", "x", 1e-9), ("phi", "x", 1e-9))
        self._lost = 0.0
        self._reset()

    def at_rest(self, circuit) -> np.ndarray:
        """The first state of a run of ``circuit`` (which holds this element) that starts from rest: every unknown 0 but the
        shaft's angle, which has the weight at its ``start``; a transient's ``start``."""
        return np.array([self.phi0 if nm == f"{self.name}.phi" else 0.0 for nm in circuit.unknowns])

    # the state: dir ∈ {0 held, +1, −1}, loose (the thread hangs loose: the weight on the table)
    def _reset(self):
        self.dir, self.loose = None, False       # None: to be read from the next state (``_adopt``)
        self._first = True                       # the next accepted state is a run's first

    def _adopt(self, w, phi):
        self.dir = 0 if abs(w) <= self.W_TOL else (1 if w > 0 else -1)
        self.loose = bool(self.weight) and (phi < -self.PHI_TOL or (phi <= self.PHI_TOL and self.dir < 0))

    def _on_table(self, phi):
        return self.weight is None or self.loose or phi <= self.PHI_TOL

    def _thresholds(self, phi):
        """The torque k i above which a held rotor starts forward, below which it starts backward."""
        up = (0.0 if self.loose else self.tau) + self.dry
        return up, (0.0 if self._on_table(phi) else self.tau) - self.dry

    def evaluate(self, x, t, ctx):
        va, vb, i, w, phi = (float(v) for v in x)
        m = self.motor
        q, f = np.zeros(5), np.zeros(5)
        Jq, Jf = np.zeros((5, 5)), np.zeros((5, 5))
        f[0], f[1] = i, -i
        Jf[0, 2], Jf[1, 2] = 1.0, -1.0
        q[2], Jq[2, 2] = self.L * i, self.L
        f[2] = m.R * i + m.k * w - (va - vb)
        Jf[2] = [-1.0, 1.0, m.R, m.k, 0.0]
        if ctx.mode == "dc":
            # the steady state as one equation: ω = max(0, ω + ρ(ki − bω − up)) + min(0, ω + ρ(ki − bω − down))
            self._reset()
            self.loose = False
            up, down = self._thresholds(self.phi0)
            rho = m.R / m.k ** 2
            for thr, sg in ((up, 1.0), (down, -1.0)):
                z = w + rho * (m.k * i - m.viscous * w - thr)
                if sg * z > 0.0:
                    f[3] = -rho * (m.k * i - m.viscous * w - thr)
                    Jf[3, 2], Jf[3, 3] = -rho * m.k, rho * m.viscous
                    break
            else:
                f[3], Jf[3, 3] = w, 1.0
            f[4], Jf[4, 4] = phi - self.phi0, 1.0
            return q, f, Jq, Jf
        if self.dir is None:
            self._adopt(w, phi)
        q[4], Jq[4, 4] = phi, 1.0
        f[4], Jf[4, 3] = -w, -1.0
        if self.dir == 0:
            f[3], Jf[3, 3] = w, 1.0
        else:
            Js = self.J + (0.0 if self.loose else self.Jm)
            q[3], Jq[3, 3] = Js * w, Js
            f[3] = -m.k * i + (0.0 if self.loose else self.tau) + self.dir * self.dry + m.viscous * w
            Jf[3, 2], Jf[3, 3] = -m.k, m.viscous
        return q, f, Jq, Jf

    def events(self, x, t):
        # every unknown zero (the circuit's left limit of a run's start, or a motor left alone): held, and the state is
        # read again from whatever comes next, so that a second run on the same circuit does not inherit the first's
        blank = not np.any(x)
        if blank:
            self._reset()
        _, _, i, w, phi = (float(v) for v in x)
        if self.dir is None and not blank:
            self._adopt(w, phi)
        g = [-1.0] * 5
        kt = self.motor.k
        if blank or self.dir == 0:
            self._held_phi = phi
            up, down = self._thresholds(phi)
            # the least torque that counts: it would turn the rotor at W_TOL. Without it a rotor free of dry friction would
            # stand at 0 = its threshold, never below it, and no current would start it
            tol = self.W_TOL * kt * kt / self.motor.R
            s = up + self.tau + self.dry + tol
            g[0], g[1] = (kt * i - up - tol) / s, (down - kt * i - tol) / s
        else:
            g[2] = -self.dir * w - self.W_TOL
        if self.weight is not None:
            if self.dir == -1 and not self.loose:
                g[3] = -phi
            if self.dir == 1 and self.loose:
                g[3] = phi
            if self.weight.height is not None:
                g[4] = phi - self.weight.height / self.weight.radius
        return tuple(g)

    def fire(self, k, t) -> dict:
        nm = self.EVENTS[k]
        if nm == "starts":
            self.dir = 1
        elif nm == "backs":
            self.dir = -1
            # a weight that stands on the table stays there: the thread goes loose
            self.loose = self.loose or (self.weight is not None and self._held_phi <= self.PHI_TOL)
        elif nm == "stops":
            self.dir = 0
        elif nm == "lands":
            if self.dir > 0:
                raise coded(ValueError(T("the thread hung loose and is pulled taut at {t:.4g} s: the jerk on the weight "
                                         "is not modelled", t=float(t))), "motor.thread_jerk")
            self.loose = True
            self._lost += 0.5 * self.Jm * self._last_w ** 2
        rec = {"kind": nm}
        if nm == "top":
            rec["restart"] = False
        return rec

    def commit(self, x, t) -> float:
        """After every accepted step: the state the next event starts from; the landing's loss into the ledger."""
        if self._first and self.phi0 > 0.0 and x[3] == 0.0 and x[4] == 0.0:
            raise _bad(T("the run begins with the weight on the table, but its start is {h:.4g} m above it: begin from the "
                         "motor's state at rest (at_rest) or from the operating point", h=self.weight.start))
        self._first = False
        self._last_w = float(x[3])
        lost, self._lost = self._lost, 0.0
        return lost

    _last_w = 0.0        # at the last accepted step
    _held_phi = 0.0      # where the rotor is held

    def stored(self, x):
        _, _, i, w, phi = (float(v) for v in x)
        on = self.weight is not None and not self.loose
        return (0.5 * self.L * i * i + 0.5 * (self.J + (self.Jm if on else 0.0)) * w * w
                + (self.tau * max(phi, 0.0) if self.weight else 0.0))

    def dissipated(self, x, t, left=False):
        i, w = float(x[2]), float(x[3])
        m = self.motor
        return m.R * i * i + self.dry * abs(w) + m.viscous * w * w


# ------------------------------------------------------------------------------------------------------------------
# a flat coil turning in a field

@dataclass(frozen=True)
class RectCoil:
    """A rectangular coil of ``turns`` turns turning about ``axis`` through ``centre``: ``half_width`` (m) from the axis to
    a long side, ``length`` (m) along the axis, the turns shared equally by layers at ``offsets`` (m) along the coil's
    normal n(θ) = cos θ ref + sin θ (axis × ref)."""
    half_width: float
    length: float
    turns: float
    offsets: tuple = (0.0,)
    axis: tuple = (0.0, 0.0, 1.0)
    ref: tuple = (1.0, 0.0, 0.0)
    centre: tuple = (0.0, 0.0, 0.0)

    def __post_init__(self):
        _pos(self.half_width, T("a coil's half width"))
        _pos(self.length, T("a coil's length"))
        _pos(self.turns, T("the number of turns"))
        s, c = (np.asarray(v, float) for v in (self.axis, self.ref))
        if not (np.linalg.norm(s) > 0 and np.linalg.norm(c) > 0) or abs(s @ c) > 1e-12 * np.linalg.norm(s) * np.linalg.norm(c):
            raise _bad(T("a coil's axis and its reference direction must be perpendicular"))
        if len(self.offsets) < 1:
            raise _bad(T("a coil needs at least one layer"))

    def frame(self, theta: float):
        """(e, s, n) at the angle θ: the in-plane direction across the axis, the axis, the normal (e × s = n)."""
        s = np.asarray(self.axis, float) / np.linalg.norm(self.axis)
        c = np.asarray(self.ref, float) / np.linalg.norm(self.ref)
        n = math.cos(theta) * c + math.sin(theta) * np.cross(s, c)
        return np.cross(s, n), s, n

    def corners(self, theta: float) -> np.ndarray:
        """The corners of every layer (layers, 4, 3), in the sense right-handed about n."""
        e, s, n = self.frame(theta)
        a, l = self.half_width, self.length / 2
        flat = np.array([a * e - l * s, a * e + l * s, -a * e + l * s, -a * e - l * s])
        return np.asarray(self.centre, float) + flat[None] + np.multiply.outer(np.asarray(self.offsets, float), n)[:, None, :]

    def linkage(self, B, theta, nodes: int = 24):
        """Ψ(θ) (V s) in the field ``B(r)`` (T; positions (..., 3) in m), by Gauss–Legendre on every layer's
        rectangle (``nodes`` × ``nodes``); θ a number or an array."""
        x, w = np.polynomial.legendre.leggauss(int(nodes))
        U, V = np.meshgrid(self.half_width * x, self.length / 2 * x, indexing="ij")
        W = np.multiply.outer(w, w) * self.half_width * self.length / 2
        out = []
        for th in np.atleast_1d(np.asarray(theta, float)):
            e, s, n = self.frame(float(th))
            P = (np.asarray(self.centre, float) + U[..., None] * e + V[..., None] * s
                 + np.multiply.outer(np.asarray(self.offsets, float), n)[:, None, None, :])
            out.append(np.sum(W * (np.asarray(B(P), float) @ n)))
        out = self.turns / len(self.offsets) * np.array(out)
        return out if np.ndim(theta) else float(out[0])

    def torque_path(self, B, theta: float, I: float, nodes: int = 48) -> float:
        """The torque about the axis (N m) on the coil with the current ``I`` (right-handed about n) by the path integral
        s · ∮ r × (I dl × B): the second method beside I dΨ/dθ."""
        x, w = np.polynomial.legendre.leggauss(int(nodes))
        _, s, _ = self.frame(float(theta))
        total = 0.0
        for c in self.corners(float(theta)):
            for A, Q in zip(c, np.roll(c, -1, axis=0)):
                P = 0.5 * (A + Q) + 0.5 * x[:, None] * (Q - A)
                F = np.cross(0.5 * w[:, None] * (Q - A), np.asarray(B(P), float))
                total += float(np.sum(np.cross(P - np.asarray(self.centre, float), F) @ s))
        return self.turns * float(I) * total / len(self.offsets)

    def wire_length(self) -> float:
        """The wire in the turns (m), without leads."""
        return self.turns * 2.0 * (2.0 * self.half_width + self.length)

    def inertia(self, line_density: float) -> float:
        """The moment of inertia of the turns about the axis (kg m²) for a wire of ``line_density`` (kg/m)."""
        a, o2 = self.half_width, float(np.mean(np.square(self.offsets)))
        lam = _pos(line_density, T("the wire's mass per metre"))
        return self.turns * lam * (2.0 * self.length * (a * a + o2) + 4.0 * a * (a * a / 3.0 + o2))


class CoilTorque:
    """The torque per ampere dΨ/dθ of a coil from its linkage at equally spaced angles over one turn: a trigonometric
    interpolation, differentiated exactly. ``theta`` (rad): n equal steps from 0 (the end 2π may be repeated); ``Psi``
    (V s); ``harmonics``: the highest kept (default: all that n samples define). ``tail``: the largest amplitude among the
    top tenth of the harmonics over the largest of all (a check that n resolves the curve)."""

    def __init__(self, theta, Psi, harmonics: int | None = None):
        th, P = np.asarray(theta, float), np.asarray(Psi, float)
        if th.ndim != 1 or th.shape != P.shape or th.size < 8 or not np.all(np.isfinite(P)):
            raise _bad(T("a coil's linkage needs at least eight finite samples over one turn"))
        if abs(th[-1] - th[0] - 2 * math.pi) < 1e-9:
            th, P = th[:-1], P[:-1]
        n = th.size
        if abs(th[0]) > 1e-9 or np.max(np.abs(th - 2 * math.pi * np.arange(n) / n)) > 1e-9:
            raise _bad(T("a coil's linkage must be given at equal steps from 0 to a full turn"))
        c = np.fft.rfft(P) / n
        c[1:] *= 2.0
        top = (n - 1) // 2
        amp = np.abs(c[1:top + 1])
        self.tail = float(np.max(amp[-max(1, top // 10):]) / np.max(amp)) if np.max(amp) > 0 else 0.0
        kmax = top if harmonics is None else min(int(harmonics), top)
        self._c = c[:kmax + 1]
        self._k = np.arange(kmax + 1)

    @classmethod
    def of(cls, coil: RectCoil, B, n: int = 180, nodes: int = 24, harmonics: int | None = None) -> "CoilTorque":
        """The table of a coil in the field ``B``: ``n`` angles."""
        th = 2.0 * math.pi * np.arange(int(n)) / int(n)
        return cls(th, coil.linkage(B, th, nodes), harmonics)

    def Psi(self, theta):
        """The flux linkage Ψ(θ) (V s)."""
        e = np.exp(1j * np.multiply.outer(np.asarray(theta, float), self._k))
        v = (e @ self._c).real
        return v if np.ndim(theta) else float(v)

    def dPsi(self, theta):
        """dΨ/dθ (N m/A): the torque of 1 A, and the EMF per rad/s."""
        e = np.exp(1j * np.multiply.outer(np.asarray(theta, float), self._k))
        v = (e @ (1j * self._k * self._c)).real
        return v if np.ndim(theta) else float(v)

    def peak(self) -> float:
        """max|dΨ/dθ| over a turn (N m/A)."""
        th = np.linspace(0.0, 2.0 * math.pi, 1441)
        g = np.abs(self.dPsi(th))
        j = int(np.argmax(g))
        r = minimize_scalar(lambda t: -abs(self.dPsi(t)), bounds=(th[max(j - 1, 0)], th[min(j + 1, 1440)]),
                            method="bounded", options={"xatol": 1e-9})
        return max(float(g[j]), -float(r.fun))


@dataclass(frozen=True)
class Commutator:
    """A split ring with two brushes: the current's sign in the coil is −1 for θ in (0, π) and +1 for (π, 2π), which
    turns a coil whose Ψ is largest at θ = 0 forward at every angle; no contact within ``dead_arc`` (rad, to each side)
    of θ = 0 and π; ``brush_angle`` (rad): the brushes turned forward by this angle, π exchanges them."""
    dead_arc: float = 0.0
    brush_angle: float = 0.0

    def __post_init__(self):
        if not 0.0 <= self.dead_arc < math.pi / 2:
            raise _bad(T("a commutator's dead arc must lie between 0 and a quarter of a turn to each side"))
        _num(self.brush_angle, T("the brushes' angle"))

    def edges(self):
        """The angles in one turn where the contact changes, from the first, and the sign after each."""
        d, b = self.dead_arc, self.brush_angle
        if d == 0.0:
            return [(b, -1), (b + math.pi, 1)]
        return [(b + d, -1), (b + math.pi - d, 0), (b + math.pi + d, 1), (b + 2 * math.pi - d, 0)]

    def sign(self, theta):
        """The current's sign at θ (at an edge: the sign after it)."""
        e = self.edges()
        p = np.mod(np.asarray(theta, float) - e[0][0], 2.0 * math.pi)
        s = np.zeros(p.shape)
        for a, sg in e:
            s = np.where(p >= a - e[0][0], sg, s)
        return s if np.ndim(theta) else float(s)


class _Leads:
    """Flexible leads instead of a commutator: the current keeps its sense."""

    @staticmethod
    def edges():
        return [(0.0, 1)]

    @staticmethod
    def sign(theta):
        return np.ones(np.shape(theta)) if np.ndim(theta) else 1.0


def mean_torque(coil: CoilTorque, I: float, commutator: Commutator | None = None) -> float:
    """The torque's mean over a turn at the constant current ``I`` (N m): (I/2π) Σ s ΔΨ over the commutator's sectors
    (0 with flexible leads)."""
    e = (commutator or _Leads).edges()
    a = [x[0] for x in e] + [e[0][0] + 2.0 * math.pi]
    return _num(I, T("the current")) / (2.0 * math.pi) * sum(s * (coil.Psi(q) - coil.Psi(p)) for (p, s), q in zip(e, a[1:]))


def self_start(coil: CoilTorque, I: float, friction: float, commutator: Commutator | None = None, n: int = 3600) -> list:
    """The angles from which the coil at rest starts forward by itself, s I dΨ/dθ > ``friction``: intervals (from, to) in
    [0, 2π), their ends to 1e-9 rad (an interval through 0 is given in two parts)."""
    com, fr, I = commutator or _Leads, _pos(friction, T("the friction"), zero=True), _num(I, T("the current"))
    cut = sorted({0.0, 2.0 * math.pi, *(float(np.mod(a, 2.0 * math.pi)) for a, _ in com.edges())})
    out = []
    for a, b in zip(cut, cut[1:]):
        s = com.sign(0.5 * (a + b))
        g = lambda t: s * I * coil.dPsi(t) - fr  # noqa: E731
        th = np.linspace(a, b, max(3, int(n * (b - a) / (2 * math.pi))))
        v = g(th)
        knots = [a] + [brentq(g, p, q, xtol=1e-12) for p, q, x, y in zip(th, th[1:], v, v[1:]) if x * y < 0] + [b]
        for p, q in zip(knots, knots[1:]):
            if g(0.5 * (p + q)) > 0.0:
                if out and abs(out[-1][1] - p) < 1e-12:
                    out[-1] = (out[-1][0], q)
                else:
                    out.append((p, q))
    return out


def flick_speed(coil: CoilTorque, J: float, I: float, friction: float, commutator: Commutator | None = None, *,
                theta0: float = 0.0, theta1: float = math.pi, n: int = 3600) -> float:
    """The least angular speed (rad/s) at ``theta0`` with which the coil passes on to ``theta1`` > ``theta0``: ½Jω² = the
    largest of ∫(friction − s I dΨ/dθ)dθ on the way (exact in Ψ between the commutator's edges)."""
    com, fr, J = commutator or _Leads, _pos(friction, T("the friction"), zero=True), _pos(J, T("the rotor's inertia"))
    I = _num(I, T("the current"))
    theta0, theta1 = _num(theta0, T("the coil's angle")), _num(theta1, T("the coil's angle"))
    if not theta1 > theta0:
        raise _bad(T("a flick turns the coil forward"))
    inner = [a + 2.0 * math.pi * m for a, _ in com.edges() for m in range(math.floor(theta0 / (2 * math.pi)) - 1,
                                                                          math.ceil(theta1 / (2 * math.pi)) + 1)]
    cut = [theta0] + sorted(a for a in inner if theta0 < a < theta1) + [theta1]
    W, best = 0.0, 0.0
    for a, b in zip(cut, cut[1:]):
        si = com.sign(0.5 * (a + b)) * I
        f = lambda t: fr * (t - a) - si * (coil.Psi(t) - coil.Psi(a))  # noqa: E731
        th = np.linspace(a, b, max(3, int(n * (b - a) / (2 * math.pi))))
        v = f(th)
        j = int(np.argmax(v))
        r = minimize_scalar(lambda t: -f(t), bounds=(th[max(j - 1, 0)], th[min(j + 1, th.size - 1)]), method="bounded",
                            options={"xatol": 1e-10})
        best = max(best, W + float(v[j]), W - float(r.fun))
        W += float(v[-1])
    return math.sqrt(2.0 * best / J)


@dataclass
class RotorRun:
    """The coil's motion: the integrator's times ``t``, angles ``theta`` (not reduced), speeds ``omega`` and the coil's
    current ``I`` with its sign; ``events``: {"t", "theta", "kind"} ("contact": the commutator's edge passed, "turns
    back", "rest"); ``rest``: None (still moving at ``t_end``) or {"theta", "why": "dead" (no contact) | "friction" | "edge"
    (held at the commutator's edge, towards which the current turns the coil from both sides)}; ``ledger`` (J): work of the
    magnetic torque = kinetic + friction + drag + residual. ``at(t)`` → (θ, ω) at the run's times, and after its end for a
    coil that has come to rest; ``time_at(theta)``: the first moment the angle is reached (None: never)."""
    t: np.ndarray
    theta: np.ndarray
    omega: np.ndarray
    I: np.ndarray
    events: list
    rest: dict | None
    ledger: dict
    pieces: list = field(repr=False, default_factory=list)

    def at(self, t):
        t = np.atleast_1d(np.asarray(t, float))
        if not (np.all(t >= 0.0) and (self.rest is not None or np.all(t <= self.t[-1]))):
            raise _bad(T("a time outside the run"))
        out = np.empty((t.size, 2))
        for j, x in enumerate(t):
            for a, b, sol in self.pieces:
                if x <= b:
                    out[j] = sol(max(x, a))[:2]
                    break
            else:
                out[j] = self.theta[-1], self.omega[-1]
        return out[:, 0], out[:, 1]

    def time_at(self, theta: float):
        for a, b, sol in self.pieces:
            fa, fb = sol(a)[0] - theta, sol(b)[0] - theta
            if fa * fb <= 0.0:
                return float(brentq(lambda t: sol(t)[0] - theta, a, b, xtol=1e-14)) if fa * fb < 0 else (a if fa == 0 else b)
        return None


EDGE_SWING = 1e-9        # rad: a coil trapped at a commutator's edge whose next swing is smaller than this rests there


def rotor_run(coil: CoilTorque, J: float, friction: float, I: float, *, commutator: Commutator | None = None,
              theta0: float = 0.0, omega0: float = 0.0, t_end: float = 1.0, V: float | None = None,
              R: float | None = None, drag: float = 0.0, rtol: float = 1e-9, max_events: int = 20_000) -> RotorRun:
    """The coil let go at ``theta0`` (rad) with the speed ``omega0`` (rad/s; a flick, or 0) under the current ``I`` (A):
    J ω′ = s i dΨ/dθ − ``friction`` sgn ω − ``drag`` ω, s the commutator's sign (None: flexible leads, s = 1).

    The current: i = I (a supply at its current limit), or with ``V`` and ``R`` (Ω, the whole circuit) i = (V − s ω
    dΨ/dθ)/R between 0 and I (a supply of voltage V that limits at I and takes no current back). The coil rests where
    ω = 0 and |s i dΨ/dθ| ≤ friction (static friction as large as the running one), for good, since nothing changes any
    more. ``t_end`` (s); at most ``max_events`` changes of state (``motor.max_events``).

    A commutator without a dead arc whose brushes are turned back can hold the coil at an edge: on both sides the current
    drives it towards the edge by more than the friction. It swings about the edge, each swing a fixed fraction of the last
    (√((M − f)/(M + f)) in speed), infinitely many of them in a finite time; the run ends there (``rest`` "edge") when the next
    swing would be smaller than ``EDGE_SWING``, its kinetic energy booked as friction. In a real motor the brushes' width
    makes a dead arc, and the coil rests in it."""
    J, fr, I = _pos(J, T("the rotor's inertia")), _pos(friction, T("the friction"), zero=True), _num(I, T("the current"))
    theta0, omega0 = _num(theta0, T("the coil's angle")), _num(omega0, T("the coil's speed"))
    drag, t_end = _pos(drag, T("a drag coefficient"), zero=True), _pos(t_end, T("the run's duration"))
    if (V is None) != (R is None):
        raise _bad(T("a supply's voltage and the circuit's resistance are given together"))
    if V is not None and not (V > 0 and R > 0 and I > 0):
        raise _bad(T("a supply with a current limit needs V > 0, R > 0 and I > 0"))
    com = commutator or _Leads
    edges = com.edges()
    base, sign = [a for a, _ in edges], [s for _, s in edges]
    ne = len(edges)

    def edge(j):
        return base[j % ne] + 2.0 * math.pi * (j // ne)

    def current(s, th, w):
        if V is None:
            return I
        return min(max((V - s * w * coil.dPsi(th)) / R, 0.0), I)

    def trap(e, th):
        """The torque (N m) that drives a resting coil at the edge e towards it from both sides, 0 if it does not exceed the
        friction on either."""
        g = coil.dPsi(th)
        s0, s1 = sign[(e - 1) % ne], sign[e % ne]
        M = min(s0 * current(s0, th, 0.0) * g, -s1 * current(s1, th, 0.0) * g)
        return M if M > fr else 0.0

    # the sector j: edge(j) ≤ θ < edge(j + 1)
    j = ne * math.floor((theta0 - base[0]) / (2.0 * math.pi))
    while edge(j + 1) <= theta0:
        j += 1
    t, th, w = 0.0, float(theta0), float(omega0)
    W = D = F = 0.0
    ts, ys, cur, events, pieces, rest = [0.0], [(th, w)], [], [], [], None
    cur.append(sign[j % ne] * current(sign[j % ne], th, w))
    ke0 = 0.5 * J * w * w
    for _ in range(int(max_events)):
        s = sign[j % ne]
        held = max((trap(e, th) for e in (j, j + 1) if th == edge(e)), default=0.0)
        if held > 0.0 and 0.5 * J * w * w <= EDGE_SWING * (held + fr):
            F += 0.5 * J * w * w
            w = 0.0
            ys[-1] = (th, w)
            rest = {"theta": th, "why": "edge"}
            events.append({"t": t, "theta": th, "kind": "rest"})
            break
        if w == 0.0:
            M = s * current(s, th, 0.0) * coil.dPsi(th)
            if abs(M) <= fr:
                rest = {"theta": th, "why": "dead" if s == 0 else "friction"}
                events.append({"t": t, "theta": th, "kind": "rest"})
                break
            d = 1.0 if M > 0 else -1.0
        else:
            d = 1.0 if w > 0 else -1.0
        if d < 0 and th == edge(j):            # going back across the edge it stands on
            j -= 1
            s = sign[j % ne]
        goal = edge(j + 1) if d > 0 else edge(j)
        if commutator is None:
            goal = math.inf * d

        def rhs(_, y, s=s, d=d):
            g = coil.dPsi(y[0])
            m = s * current(s, y[0], y[1]) * g
            return [y[1], (m - d * fr - drag * y[1]) / J, m * y[1], drag * y[1] * y[1]]

        def at_edge(_, y, d=d, goal=goal):
            return d * (y[0] - goal) if math.isfinite(goal) else -1.0

        def halts(_, y, d=d):
            return d * y[1]

        at_edge.terminal = halts.terminal = True
        at_edge.direction, halts.direction = 1.0, -1.0
        ws = max(abs(w), math.sqrt(2.0 * max(abs(I) * coil.peak(), fr) / J))
        sol = solve_ivp(rhs, (t, t_end), [th, w, 0.0, 0.0], method="DOP853", rtol=rtol,
                        atol=[rtol, rtol * ws, rtol * J * ws * ws, rtol * J * ws * ws], events=(at_edge, halts),
                        dense_output=True, max_step=0.5 / ws)
        pieces.append((t, float(sol.t[-1]), sol.sol))
        y = sol.y[:, -1]
        F += fr * abs(y[0] - th)
        W, D = W + y[2], D + y[3]
        ts += list(sol.t[1:])
        ys += [(a, b) for a, b in zip(sol.y[0, 1:], sol.y[1, 1:])]
        cur += [s * current(s, a, b) for a, b in zip(sol.y[0, 1:], sol.y[1, 1:])]
        t, th, w = float(sol.t[-1]), float(y[0]), float(y[1])
        if sol.status == 0:
            break
        if sol.t_events[1].size:               # ω = 0
            w = 0.0
            events.append({"t": t, "theta": th, "kind": "turns back"})
        else:
            th = goal
            j += 1 if d > 0 else -1
            events.append({"t": t, "theta": th, "kind": "contact"})
    else:
        raise coded(RuntimeError(T("the coil changed its state {n:d} times before {t_end:.4g} s", n=int(max_events),
                                   t_end=float(t_end))), "motor.max_events")
    if rest is not None and len(events) > 1 and events[-2]["kind"] == "turns back" and events[-2]["t"] == t:
        del events[-2]                         # it stopped there and stayed
    Y = np.array(ys)
    kin = 0.5 * J * w * w - ke0
    led = {"work": W, "kinetic": kin, "friction": F, "drag": D, "residual": W - kin - F - D}
    return RotorRun(np.array(ts), Y[:, 0], Y[:, 1], np.array(cur), events, rest, led, pieces)
