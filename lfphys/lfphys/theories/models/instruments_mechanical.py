# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Spring dynamometers from their makers' data, and the parts of the simple-machines bench (AB4 design
``lfphys/sources/explore_AB4_2026-12-19_design.md`` §4.1 «Instruments», §4.3; step E-RIG; the sources:
``lfphys/sources/rigid_2026-12-23.md``).

**A spring dynamometer** (``Dynamometer``) is a spring in a housing: the hand holds the housing, the load pulls the
hook, and the hook's rod (with the pointer, or with the scale tube of LD's precision dynamometers) moves with the
spring's lower end. Its stiffness is the range over the scale's length, k = F_max / L_s. What it shows (``read``):
the pointer's displacement from the zero mark times k, rounded to the nearest division. The pointer is at the spring's
end, whose extension under a force F on the hook along the axis is

    u = (F + w cos(psi)) / k,      w = (m_h + m_s / 2) g,

psi the angle of the axis (housing to hook) from the downward vertical (0 hanging, 90 horizontal, 180 hook upwards),
m_h the moving parts (hook, rod, pointer or scale tube), m_s the spring's own mass (its weight stretches the spring by
m_s g / (2 k) at the end: ``oscillators.Spring.self_stretch``). The zero mark is set with no load at the angle
``zero_tilt`` psi_0, so the reading is F + w (cos psi - cos psi_0): held otherwise than zeroed it is off by up to 2 w
(``read``; a reading below the zero mark rests on the stop at 0, a force above the range on the overload stop). The
default follows each instrument's instruction: LD's precision dynamometers are zeroed as they are used («while the
spring balance is suspended for use», LD's sheet 342 60: ``zero_tilt`` None, the reading F at any angle it is used
at); the school dynamometers, for which no instruction was read, hanging (``zero_tilt`` 0, an assumption of the
habit: a world shows the other way as a student's choice). LD's
«zero-point slide adjustment to compensate for the weights of accessories ..., e.g. balance pans or pulleys» also
takes a hung pulley's weight off the reading (``zero_offset``).

The band of a reading (``Reading.err_low``/``err_high``) is the maker's accuracy plus half a division (the rounding
to the nearest mark), so that the true force lies inside it as for the micrometer of ``instruments_electric``: LD's
«Precision: ± 0.5 % of max. value»; the school dynamometers' error is printed by no maker found: a textbook's table
gives the school dynamometer of 0.1 N divisions ±0.05 N (half a division), so the band is ±0.1 N, the value FIPI's
exam tasks set for their 5 N dynamometer of 0.1 N divisions (``INSTRUMENTS`` quotes each).

**Assumptions** (printed by no maker; each with a band a world shows): the school dynamometers' scale length (so their
k), the moving parts' and the spring's masses of every dynamometer (``ASSUMED``). The housing's friction on the rod
or the pointer's on the plate (a dead band of the reading), the spring's hysteresis and its temperature are not
modelled.

**Dynamics** (``Dynamometer.drag``): a block pulled through the dynamometer over a plane by a hand moving at a
constant speed, along the board or at an angle above it, is ``core.mechanics.rigid.Incline.drag`` with the
dynamometer's k, its moving parts' inertia m_h + m_s / 3 (Rayleigh's share of the spring's kinetic energy, a stated
approximation) and their weight m_h + m_s / 2 along the dynamometer's axis (the static share: so a block held at rest
reads exactly as ``read`` says); the reading is the spring's force less the zero's offset (``trace``).

**A top-pan balance** (``TopPanBalance``; AB3 S29 and S30, step E-MAG-B: ``lfphys/sources/magnets_2026-12-26.md``) reads the
force on its pan, not a mass: the display is (m g + F)/g in grams, F a further downward force (a magnet's, a current's), g
the place's own (the balance is adjusted there with a weight). Rounded to the readability, less the tare; the band is the
printed linearity plus half a digit. It refuses a gross load above the range (the tare does not extend it) and a body that the
force has lifted off the pan: then it no longer stands on the balance and no reading means anything.

**The parts** (``PARTS``): the lever, pulleys, weights, friction blocks and trolleys of LD Didactic, PHYWE and PASCO
and the exam kits of FIPI, each with the values its maker or the document prints, quoted; values not printed are
absent (a world states its assumption). The titles and notes a user reads are translatable texts; the surfaces are
keys (``wood``, ``felt``, ...) that a world labels in its own catalogue.

**The bench's friction assumption** (``ASSUMED_FRICTION``): ``core.data_friction`` holds only read values, and wood on
felt was read once (a class's 0.29 / 0.22), so its band is assumed here: the spread of the read wood-on-wood values
about the same class's wood value (mu_s × 0.89–2.21, mu_k × 1.00–2.82) carried over to felt, wide on purpose.
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.codes import coded
from lfphys.core import data_friction as DF
from lfphys.core.mechanics import oscillators as O
from lfphys.core.mechanics import rigid as RB
from lfphys.core.mechanics.particle import G_STANDARD
from lfphys.i18n import T

from .instruments_electric import Reading, _fmt

__all__ = ["ABOUT", "INSTRUMENTS", "ASSUMED", "ASSUMED_FRICTION", "PARTS", "Dynamometer", "TopPanBalance", "friction_band"]

ABOUT = {
    "layer": "theories", "kind": "model",
    "title": T("Spring dynamometers and the parts of the simple-machines bench"),
    "statement": T("A spring dynamometer from its maker's data: the range, the division, the accuracy and the scale's "
                   "length (k = F_max/L_s), its moving parts and its spring's own weight, so that the reading F + "
                   "w·(cos ψ − cos ψ₀), w = (m_h + m_s/2)·g, depends on how it is held against how it was zeroed; "
                   "the reading rounded to a division, the stops at zero and at the range, the band of the maker's "
                   "accuracy plus half a division; the dynamometer's spring pulling a block (the start's jump and the "
                   "stick–slip, core.mechanics.rigid). The lever, the pulleys, the weights, the friction blocks and "
                   "the trolleys of LD Didactic, PHYWE and PASCO and FIPI's exam kits, as printed. A top-pan school balance "
                   "(KERN EMB): the force on its pan in grams, less the tare, within its printed linearity."),
    "validity": T("the printed values of each instrument; the school dynamometers' scale length and every "
                  "dynamometer's moving and spring masses are assumptions with bands (no maker prints them), as is "
                  "the band of wood on felt (read once); the spring linear without hysteresis; the housing's friction "
                  "on the rod and the pointer's on the plate not modelled; the spring's weight by its static share "
                  "m_s/2 (exact), its inertia in a motion by Rayleigh's m_s/3"),
    "basis": [T("LD Didactic: precision dynamometers 314 141 (1.0 N) and 314 161 (5.0 N), shop pages as archived "
                "2025; the instruction sheet of the lever 342 60 (10/86)"),
              T("FIPI: methodological recommendations for the OGE in physics 2015 (Appendix 1, the kits) and the "
                "methodological materials of the OGE 2026 in physics (the kits' recommended characteristics, the "
                "tasks' errors)"),
              T("V. G. Bar'yakhtar et al., Physics 10 (Ranok, Kharkiv 2018), Table 2: the absolute errors of "
                "instruments"),
              T("KERN: product sheet of the school balances EMB (einzelprospekt_emb_2026_en)"),
              T("the makers' pages of the parts: LD Didactic (levers 342 60, 340 831, 340 841, axle 340 811, pulleys "
                "340 911, 340 921, block and tackle 342 23, weights 340 85, 315 417, 315 425, friction blocks 342 101, "
                "342 102, trolleys 337 00, 337 110), PHYWE (friction blocks 02240-01, 02240-02), PASCO (friction "
                "block ME-9807)")],
    "conflicts": [T("a dynamometer here is a linear spring with rigid moving parts: its housing's dry friction, the "
                    "spring's hysteresis and creep are not modelled, and its masses are assumptions; the reading is "
                    "the nearest division, the student's interpolation between marks is not modelled"),
                  T("a balance here is linear within its printed linearity and settled: its drift, its scatter (the "
                    "printed reproducibility, one digit), a load off the pan's centre and its own iron in a magnet's "
                    "field are not modelled")],
}


def _bad(msg):
    return coded(ValueError(msg), "instrument.bad_setting")


# ------------------------------------------------------------------------------------------------------------------
# the dynamometers
#
# LD 314 141 and 314 161: the shop pages as archived (web.archive.org 2025-06-14 and 2025-09-10; sha256
# 339b6e727eba84e5… and c4259e62f235e2de…), «Technical data / Precision: ± 0.5 % of max. value / Scale length: 10 cm / Zero-point
# displacement: up to +2 cm / Range: 1.0 N / Division: 10 mN / Length: 19 cm» and «... Range: 5.0 N / Division: 50 mN /
# Length: 21 cm»; «With zero-point slide adjustment to compensate for the weights of accessories required for the
# experiment, e.g. balance pans or pulleys.»; LD's instruction sheet 342 60 (sha256 4c93f3c4aab584e0…): «Prior to
# mounting the spring balances into the experimental assembly they should be set to "zero" by means of the zero slider
# while the spring balance is suspended for use.»
# The school dynamometers (FIPI; the Russian text is quoted in the sources file, lfphys/sources/rigid_2026-12-23.md):
# 2015, Appendix 1 (sha256 a5e6c3702e39313d…), the frontal kits: a school dynamometer of range 4 N, division 0.1 N;
# 2026 (sha256 3fd53d5827125435…), the kits: range 1 N with division 0.02 N, range 5 N with division 0.1 N; the tasks
# set the absolute error of the 5 N one ±0.1 N and of the 1 N one ±0.02 N. A textbook's table (Bar'yakhtar et al.
# 2018, Table 2; sha256 a65afd22fccba569…): the school dynamometer of division 0.1 N, absolute error ±0.05 N; for other
# instruments half a division. A seller's 5 N plate dynamometer (schools.ru, sha256 a21493701db55223…): 150 × 36 ×
# 20 mm, 0.03 kg.

_FIPI = ("FIPI, OGE in physics: methodological recommendations 2015, Appendix 1 (sha256 a5e6c3702e39313d…); "
         "methodological materials 2026 (sha256 3fd53d5827125435…)")
_TEXTBOOK = "Bar'yakhtar et al., Physics 10 (Ranok 2018), Table 2 (sha256 a65afd22fccba569…)"
_LD = ("LD Didactic shop pages 314 141 and 314 161 as archived 2025 (sha256 339b6e727eba84e5…, c4259e62f235e2de…); "
       "instruction sheet 342 60 (sha256 4c93f3c4aab584e0…)")

INSTRUMENTS = {
    "school_4n": {
        "kind": "dynamometer",
        "title": T("School laboratory dynamometer 4 N (division 0.1 N)"),
        "values": T("range 4 N, division 0.1 N (FIPI's frontal kits, 2015); absolute error ±0.05 N, half a division "
                    "(a textbook's table for the school dynamometer of 0.1 N divisions); the zero set with a screw"),
        "basis": _FIPI + "; " + _TEXTBOOK,
        "data": {"range": 4.0, "division": 0.1, "error": 0.05, "scale_length": None, "zero_shift": None,
                 "zero_tilt": 0.0},
    },
    "school_5n": {
        "kind": "dynamometer",
        "title": T("School plate dynamometer 5 N (division 0.1 N)"),
        "values": T("range 5 N, division 0.1 N (FIPI's kits, 2026); the exam tasks' error ±0.1 N; absolute error "
                    "±0.05 N, half a division (a textbook's table); a seller's plate model 150 × 36 × 20 mm, 0.03 kg"),
        "basis": _FIPI + "; " + _TEXTBOOK + "; schools.ru, the tribometer with a dynamometer (sha256 "
                 "a21493701db55223…)",
        "data": {"range": 5.0, "division": 0.1, "error": 0.05, "scale_length": None, "zero_shift": None,
                 "mass": 0.03, "zero_tilt": 0.0},
    },
    "school_1n": {
        "kind": "dynamometer",
        "title": T("School plate dynamometer 1 N (division 0.02 N)"),
        "values": T("range 1 N, division 0.02 N (FIPI's kits, 2026); the exam tasks' error ±0.02 N; the "
                    "instrument's own error taken as half a division, ±0.01 N (the textbook's rule)"),
        "basis": _FIPI + "; " + _TEXTBOOK,
        "data": {"range": 1.0, "division": 0.02, "error": 0.01, "scale_length": None, "zero_shift": None,
                 "zero_tilt": 0.0},
    },
    "ld_314141": {
        "kind": "dynamometer",
        "title": T("LD Didactic precision dynamometer 314 141, 1.0 N"),
        "values": T("range 1.0 N, division 10 mN, precision ±0.5 % of the maximum value, scale length 10 cm, "
                    "zero-point displacement up to +2 cm (a slide), length 19 cm; zeroed as it is used"),
        "basis": _LD,
        "data": {"range": 1.0, "division": 0.01, "error": 0.005, "scale_length": 0.10, "zero_shift": 0.02,
                 "length": 0.19, "zero_tilt": None},
    },
    "ld_314161": {
        "kind": "dynamometer",
        "title": T("LD Didactic precision dynamometer 314 161, 5.0 N"),
        "values": T("range 5.0 N, division 50 mN, precision ±0.5 % of the maximum value, scale length 10 cm, "
                    "zero-point displacement up to +2 cm (a slide), length 21 cm; zeroed as it is used"),
        "basis": _LD,
        "data": {"range": 5.0, "division": 0.05, "error": 0.025, "scale_length": 0.10, "zero_shift": 0.02,
                 "length": 0.21, "zero_tilt": None},
    },
    # KERN & SOHN, «School balance KERN EMB» (einzelprospekt_emb_2026_en, sha256 771318c5f2d44855…), the table's rows (Max g,
    # readability d g, reproducibility g, linearity ± g, plate): «EMB 600-2» 600, 0.01, 0.01, 0.03, plate B (Ø 105 mm,
    # plastic); «EMB 2000-2» 2000, 0.01, 0.01, 0.05, plate C (Ø 150 mm, plastic); a tare function; 5–35 °C.
    "kern_emb_600_2": {
        "kind": "balance",
        "title": T("KERN EMB 600-2 school balance, 600 g"),
        "values": T("maximum 600 g, readability 0.01 g, reproducibility 0.01 g, linearity ±0.03 g, a plastic plate Ø 105 mm, "
                    "tare"),
        "basis": "KERN, einzelprospekt_emb_2026_en (sha256 771318c5f2d44855…)",
        "data": {"max": 600.0, "d": 0.01, "reproducibility": 0.01, "linearity": 0.03, "plate": 0.105},
    },
    "kern_emb_2000_2": {
        "kind": "balance",
        "title": T("KERN EMB 2000-2 school balance, 2000 g"),
        "values": T("maximum 2000 g, readability 0.01 g, reproducibility 0.01 g, linearity ±0.05 g, a plastic plate Ø 150 mm, "
                    "tare"),
        "basis": "KERN, einzelprospekt_emb_2026_en (sha256 771318c5f2d44855…)",
        "data": {"max": 2000.0, "d": 0.01, "reproducibility": 0.01, "linearity": 0.05, "plate": 0.150},
    },
}

#: What no maker prints, assumed with a band (value, low, high): the scale's length of the school dynamometers (m; a
#: plate of 150-250 mm leaves 60-120 mm for the scale), the moving parts' mass m_h (kg: a steel hook and rod with a
#: pointer; LD's scale tube with its hook) and the spring's mass m_s (kg).
ASSUMED = {
    "school_4n": {"scale_length": (0.10, 0.06, 0.12), "moving_mass": (0.006, 0.003, 0.010),
                  "spring_mass": (0.002, 0.001, 0.004)},
    "school_5n": {"scale_length": (0.10, 0.06, 0.12), "moving_mass": (0.006, 0.003, 0.010),
                  "spring_mass": (0.002, 0.001, 0.004)},
    "school_1n": {"scale_length": (0.10, 0.06, 0.12), "moving_mass": (0.004, 0.002, 0.008),
                  "spring_mass": (0.001, 0.0005, 0.002)},
    "ld_314141": {"moving_mass": (0.010, 0.005, 0.020), "spring_mass": (0.001, 0.0005, 0.002)},
    "ld_314161": {"moving_mass": (0.010, 0.005, 0.020), "spring_mass": (0.002, 0.001, 0.004)},
}


#: The bench's friction assumption for a pair read once (``core.data_friction``: wood on felt, a class's 0.29 / 0.22):
#: (nominal, low, high) of mu_s and mu_k, the read wood-on-wood spread about the same class's wood value carried over
#: (mu_s 0.25–0.62 about 0.28: × 0.893–2.214; mu_k 0.17–0.48 about 0.17: × 1–2.824); ASSUMED, wide on purpose.
ASSUMED_FRICTION = {
    "wood_felt": {"mu_s": (0.29, 0.29 * 0.25 / 0.28, 0.29 * 0.62 / 0.28),
                  "mu_k": (0.22, 0.22 * 0.17 / 0.17, 0.22 * 0.48 / 0.17), "rule": "wood_wood spread carried over"},
}


def friction_band(name: str, which: str = "nominal"):
    """(mu_s, mu_k) of a pair of the bench's surfaces: ``core.data_friction.pair`` where the band was read (two or
    more values), else the bench's assumption ``ASSUMED_FRICTION``; ``which`` "nominal", "low" or "high"."""
    if name in ASSUMED_FRICTION and which in ("low", "high"):
        i = 1 if which == "low" else 2
        a = ASSUMED_FRICTION[name]
        return a["mu_s"][i], a["mu_k"][i]
    return DF.pair(name, which)


#: ``zero_tilt``'s default: each instrument's own (``INSTRUMENTS[key]["data"]["zero_tilt"]``)
MAKER = "maker"


class Dynamometer:
    """A spring dynamometer of ``INSTRUMENTS`` (module docstring). ``zero_tilt``: the axis's angle from the downward
    vertical (degrees) at which its zero was set with no load (0: hanging), None: zeroed in the orientation it is used
    in, whatever that is (LD's instruction), or ``MAKER`` (the default): the instrument's own (LD's: None; the school
    ones: 0); ``zero_offset``: a force (N) the zero setting takes off as well (LD's slide: a hung pulley's or pan's
    weight; at most k × the printed zero shift); ``scale_length``, ``moving_mass``, ``spring_mass`` replace the
    assumptions (``ASSUMED``) where given."""

    def __init__(self, key: str = "school_4n", *, zero_tilt: float | None | str = MAKER, zero_offset: float = 0.0,
                 scale_length: float | None = None, moving_mass: float | None = None,
                 spring_mass: float | None = None, g: float = G_STANDARD):
        if key not in INSTRUMENTS or INSTRUMENTS[key]["kind"] != "dynamometer":
            raise _bad(T("unknown dynamometer {key}", key=str(key)))
        d = INSTRUMENTS[key]["data"]
        a = ASSUMED[key]
        if isinstance(zero_tilt, str):
            if zero_tilt != MAKER:
                raise _bad(T("a dynamometer's zero angle is a number of degrees, None (as used) or «maker»"))
            zero_tilt = d["zero_tilt"]
        L = scale_length if scale_length is not None else (d["scale_length"] or a["scale_length"][0])
        mh = a["moving_mass"][0] if moving_mass is None else moving_mass
        ms = a["spring_mass"][0] if spring_mass is None else spring_mass
        if not (all(math.isfinite(v) for v in (L, mh, ms, zero_offset, g)) and L > 0 and mh >= 0
                and ms >= 0 and g > 0 and zero_offset >= 0) or (zero_tilt is not None and not math.isfinite(zero_tilt)):
            raise _bad(T("a dynamometer needs a scale length > 0, masses ≥ 0, a zero offset ≥ 0 and g > 0"))
        if zero_offset > 0 and (d["zero_shift"] is None or zero_offset > d["range"] / L * d["zero_shift"] + 1e-12):
            raise _bad(T("the zero cannot be shifted by {F:.4g} N on this dynamometer", F=float(zero_offset)))
        self.key, self.d, self.g = key, d, float(g)
        self.range, self.division, self.error = float(d["range"]), float(d["division"]), float(d["error"])
        self.scale_length, self.moving_mass, self.spring_mass = float(L), float(mh), float(ms)
        self.zero_tilt = None if zero_tilt is None else float(zero_tilt)
        self.zero_offset = float(zero_offset)
        self.spring = O.Spring(self.k, mass=self.spring_mass, wound="open", name=key)

    @property
    def k(self) -> float:
        """The spring's stiffness (N/m): the range over the scale's length."""
        return self.range / self.scale_length

    @property
    def w(self) -> float:
        """The weight that stretches the spring at its end when hanging, (m_h + m_s/2) g (N)."""
        return self.moving_mass * self.g + self.spring.self_stretch(self.g) * self.k

    def offset(self, tilt: float = 0.0) -> float:
        """What the reading adds to the force on the hook (N) when held at ``tilt`` (degrees of the axis from the
        downward vertical): w (cos psi - cos psi_0) less the zero offset (zeroed as used: the zero offset only)."""
        if self.zero_tilt is None:
            return -self.zero_offset
        return self.w * (math.cos(math.radians(tilt)) - math.cos(math.radians(self.zero_tilt))) - self.zero_offset

    def indicated(self, force: float, tilt: float = 0.0) -> float:
        """The unrounded indication (N) for a force on the hook along the axis, before the stops."""
        return float(force) + self.offset(tilt)

    def read(self, force: float, tilt: float = 0.0) -> Reading:
        """The dynamometer's reading of a force (N) on its hook along its axis, held at ``tilt``: rounded to the
        nearest division, the stops at 0 ("below_zero") and at the range ("overload"), the band of the maker's error
        plus half a division."""
        if not math.isfinite(force) or not math.isfinite(tilt):
            raise _bad(T("a reading needs a finite force and angle"))
        x = self.indicated(force, tilt)
        flags = []
        if x < 0.0:
            x, flags = 0.0, ["below_zero"]
        elif x > self.range:
            x, flags = self.range, ["overload"]
        n = math.floor(x / self.division + 0.5)
        shown = n * self.division
        e = self.error + 0.5 * self.division
        return Reading(float(self.indicated(force, tilt)), shown, _fmt(shown, self.division), "N", self.range,
                       self.division, e, e, tuple(flags))

    def drag(self, incline: RB.Incline, block: RB.Block, speed: float, t_end: float, *, pull_angle: float = 0.0,
             **kw) -> RB.Slide:
        """The block pulled up the incline through this dynamometer's spring by a hand at ``speed`` (m/s, parallel to
        the board), the dynamometer along the board or at ``pull_angle`` (degrees above it): the dynamometer's k, its
        moving parts riding with the block, their inertia m_h + m_s / 3 and their weight m_h + m_s / 2 along its axis
        (``core.mechanics.rigid.Incline.drag``)."""
        return incline.drag(block, self.k, speed, t_end, moving_mass=self.moving_mass + self.spring_mass / 3.0,
                            moving_weight=self.moving_mass + self.spring_mass / 2.0, pull_angle=pull_angle, **kw)

    @staticmethod
    def tilt_of(slide: RB.Slide) -> float:
        """The dynamometer's axis angle from the downward vertical (degrees) in a ``drag``: 90 - (alpha + beta), the
        hook towards the block down the slope."""
        return 90.0 - (slide.incline.angle + slide.beta)

    def trace(self, slide: RB.Slide, ts) -> np.ndarray:
        """The unrounded indication (N) along a ``drag`` at the times ``ts``: the spring's force k u (which carries
        the moving parts' weight along the axis) less what the zero setting took off, w cos(psi_0) and the zero
        offset (zeroed as used: psi_0 the drag's own axis angle, ``tilt_of``)."""
        psi0 = self.tilt_of(slide) if self.zero_tilt is None else self.zero_tilt
        zero = self.w * math.cos(math.radians(psi0)) + self.zero_offset
        return np.array([slide.spring_force(t) - zero for t in np.atleast_1d(ts)])


class TopPanBalance:
    """A top-pan balance of ``INSTRUMENTS`` (module docstring): ``kern_emb_2000_2`` (S29: magnets with their ballast) or
    ``kern_emb_600_2`` (S30: the yoke of a current balance). ``g``: the local acceleration it was adjusted at (m/s²).

    ``read(load, force)``: ``load`` is the mass (kg) standing on the pan, ``force`` a further vertical force on it (N, > 0
    down: attraction to something below, repulsion from something above; < 0 lifts). ``loose``: the mass (kg) of the body that
    the force acts on when it is not fastened to the rest of the load (a magnet laid on a ballast): it leaves the pan when the
    force exceeds *its* weight; by default the whole load moves as one. A set-up that pulls down on the pan is as good as one that
    pushes: the balance shows the force with its sign, in grams, F/g."""

    def __init__(self, key: str = "kern_emb_2000_2", *, g: float = G_STANDARD):
        if key not in INSTRUMENTS or INSTRUMENTS[key]["kind"] != "balance":
            raise _bad(T("unknown balance {key}", key=str(key)))
        if not (math.isfinite(g) and g > 0):
            raise _bad(T("a balance needs g > 0"))
        self.key, self.d, self.g = key, INSTRUMENTS[key]["data"], float(g)
        self.max, self.digit, self.linearity = float(self.d["max"]), float(self.d["d"]), float(self.d["linearity"])
        self.zero = 0.0

    def gross(self, load: float, force: float = 0.0, loose: float | None = None) -> float:
        """What presses on the pan, in grams: 1000 (load + force/g); refused above the range (``instrument.overload``) and
        when the force lifts the body it acts on (``instrument.lifted``)."""
        body = load if loose is None else loose
        if not (math.isfinite(load) and math.isfinite(force) and math.isfinite(body)) or not 0.0 <= body <= load:
            raise _bad(T("a balance needs a load ≥ 0, a loose body that is part of it, and a finite force"))
        if force < 0.0 and -force >= body * self.g:
            raise coded(ValueError(T("the force of {F:.3g} N lifts the body off the pan (its weight is {W:.3g} N)", F=float(-force),
                                     W=float(body * self.g))), "instrument.lifted", F=float(-force), W=float(body * self.g))
        m = 1e3 * (load + force / self.g)
        if m > self.max:
            raise coded(ValueError(T("{m:.4g} g on a balance for {max:.4g} g", m=float(m), max=self.max)), "instrument.overload",
                        m=float(m), max=self.max)
        return m

    def tare(self, load: float = 0.0, force: float = 0.0, loose: float | None = None) -> None:
        """Take what stands on the pan now as zero (nothing: the empty pan)."""
        self.zero = self.gross(load, force, loose) if load or force else 0.0

    def read(self, load: float = 0.0, force: float = 0.0, loose: float | None = None) -> Reading:
        """The display (g): the gross load less the tare, to the nearest digit, with the band linearity + half a digit."""
        x = (self.gross(load, force, loose) if load or force else 0.0) - self.zero
        shown = math.floor(x / self.digit + 0.5) * self.digit
        e = self.linearity + 0.5 * self.digit
        return Reading(x, shown, _fmt(shown, self.digit), "g", self.max, self.digit, e, e, ())

    def force(self, grams: float) -> float:
        """The force (N) that a change of the display by ``grams`` stands for: g · grams/1000."""
        return self.g * 1e-3 * float(grams)


# ------------------------------------------------------------------------------------------------------------------
# the parts of the bench, as printed (the makers' pages and sheets, fetched 2026-12-23; quotations in the sources file)

PARTS = {
    "ld_34260": {"title": T("LD 342 60 Lever, 1 m"), "length": 1.04, "hole_pitch": 0.04, "holes_each_side": 12,
                 "pivot": T("ball bearing at the centre of gravity"), "threshold_torque": 0.002,
                 "note": T("the sheet prints «reacts at a torque of approx. 0.2 N/cm»: read as 0.2 N cm (a torque)")},
    "ld_340831": {"title": T("LD 340 831 Lever 37.5 cm"), "bores": 27, "bore_pitch": 0.015,
                  "pivot": T("prism bearing, slidable calibrating rider")},
    "ld_340841": {"title": T("LD 340 841 Lever 40 cm, aluminium"), "length": 0.40, "tube_diameter": 0.008,
                  "wall": 0.001, "centre_hole": 0.004},
    "ld_340811": {"title": T("LD 340 811 Plug-in axle"), "axle_diameter": 0.004, "material": T("steel")},
    "ld_340911": {"title": T("LD 340 911 Pulley 50 mm, plug-in"), "effective_diameter": 0.050, "pin_diameter": 0.004,
                  "bearing": T("friction bearing"), "material": T("plastic")},
    "ld_340921": {"title": T("LD 340 921 Pulley 100 mm, plug-in"), "effective_diameter": 0.100, "pin_diameter": 0.004,
                  "bearing": T("friction bearing"), "material": T("plastic")},
    "ld_34223": {"title": T("LD 342 23 Block and tackle P"), "max_load": 5.0},
    "ld_34085": {"title": T("LD 340 85 Weights 50 g, set of 6"), "mass": 0.050, "count": 6},
    "ld_315417": {"title": T("LD 315 417 Slotted weight 10 g"), "mass": 0.010, "diameter": 0.028},
    "ld_315425": {"title": T("LD 315 425 Slotted weight 50 g"), "mass": 0.050, "diameter": 0.028},
    "ld_342101": {"title": T("LD 342 101 Friction block"), "size": (0.05, 0.05, 0.10),
                  "surfaces": ("wood", "rubber", "velour", "sandpaper")},
    "ld_342102": {"title": T("LD 342 102 Friction block"), "size": (0.025, 0.05, 0.10), "surfaces": ("wood", "rubber")},
    "phywe_0224001": {"title": T("PHYWE 02240-01 Friction block"), "mass": 0.083, "surfaces": ("wood", "rubber")},
    "phywe_0224002": {"title": T("PHYWE 02240-02 Friction block, large"), "mass": 0.280,
                      "surfaces": ("wood", "rubber")},
    "pasco_me9807": {"title": T("PASCO ME-9807 Friction block"), "mass": 0.110, "size": (0.13, 0.05, 0.017),
                     "surfaces": ("wood", "felt")},
    "ld_33700": {"title": T("LD 337 00 Trolley"), "mass": 0.085, "mass_tolerance": 0.001, "size": (0.106, 0.056, 0.042),
                 "bearing": T("point bearings")},
    "ld_337110": {"title": T("LD 337 110 Trolley"), "mass": 0.495, "equivalent_roller_mass": 0.005,
                  "bearing": T("ball bearings")},
    "fipi_kit": {"title": T("FIPI OGE kits (2015, 2026)"), "block_mass": (0.050, 0.005), "load_mass": (0.100, 0.002),
                 "mu_guide_a": 0.2, "mu_strip_b": 0.6, "lever_min_length": 0.40,
                 "spring_k": ((50.0, 2.0), (10.0, 2.0))},
}
