# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Hall probes of a school laboratory from their maker's data (AB3 S29, design
``lfphys/sources/explore_AB3_2026-12-25_design.md`` §4.3; step E-MAG-B; the sources: ``lfphys/sources/magnets_2026-12-26.md``).

**The probe** (``HallProbe``) has a stem and one or two Hall elements at its tip. An element measures one component of B: the
*axial* one along the stem, the *tangential* one across it, along the element's normal. LD's axial B-sensor S 524 0382 has the
first, the combi B-sensor S 524 0381 both, with a switch. Turned by an angle it shows the component along its new direction: B
cos(angle) in a uniform field, nothing at a right angle. What it shows:

    net = (1 + e_g) n·<B> + e_z + z - c,

<B> the mean of B over the element, n its direction, e_g and e_z the device's errors, z its zero before compensation, c what
«Compensation» took off: the whole reading at that moment (the zeros z and e_z *and* the field that was there: compensated in the
Earth's field, the Earth's field is gone from the readings, as long as the probe is not turned). So the same field read again shows
exactly 0, and a compensated probe keeps its gain error alone; e_z is seen only before the button is pressed.

**The errors belong to the device, not to the reading.** LD prints «Measurement error: ±2 % plus 0.5 % of the range limit value»
as bounds, without a distribution. Here e_g (within ±2 %) and e_z (within ±0.5 % of the range) are two numbers fixed for one
device and one range: repeating a measurement does not average them out, a ratio of two readings in one range is free of e_g, and
another range has other errors. ``serial`` draws them once, uniformly within the printed bounds (an assumption; the same
number gives the same device), or they are given. The band of a reading is the printed bound plus half a digit, before and after the
compensation: what of the maker's 0.5 % of the range is left once the display was set to 0 (a drift, a curved characteristic) the
maker does not say; it is in the band and not in the reading.

**Assumptions** (the maker prints none of them; ``ASSUMED``): the element's size, 1 × 1 mm across the stem and 3 mm along it; the
zero before compensation, 0.3 mT; the digit, 0.05 % of the range (LD prints it as the «Resolution» of another probe of
the series, the magnetic field sensor M 524 436). Not modelled: noise, drift, temperature, the planar Hall effect, and a disturbance of the field by the probe.
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.codes import coded
from lfphys.i18n import T, join

from .instruments_electric import Reading

__all__ = ["ABOUT", "INSTRUMENTS", "ASSUMED", "HallProbe"]

ABOUT = {
    "layer": "theories", "kind": "model",
    "title": T("Hall probes: the component along the sensor, its errors, its zero"),
    "statement": T("An axial or a tangential Hall element at a probe's tip: the component of B along the element's direction, "
                   "averaged over the element, with one gain error and one zero error for a device and a range (the maker's ±2 % "
                   "and ±0.5 % of the range), a zero before compensation, the compensation that takes the present reading "
                   "off, the digit and the range; LD Didactic's axial B-sensor S 524 0382 and combi B-sensor S 524 0381."),
    "validity": T("static fields up to the range (10, 30, 100, 300, 1000 mT); the element's size (1 × 1 × 3 mm), the zero before "
                  "compensation (0.3 mT) and the digit (0.05 % of the range) are assumptions; the errors' distribution within the "
                  "printed bounds is not known (uniform, assumed); after the compensation the reading's zero error is gone and only "
                  "the band keeps the maker's ±0.5 % of the range; no noise, drift, temperature or planar Hall effect"),
    "basis": [T("LD Didactic: shop pages of the axial B-sensor S 524 0382 and the combi B-sensor S 524 0381, instruction sheet "
                "524 0382 (06/05)")],
    "conflicts": [T("the maker's two texts: the shop page prints five ranges (±10, ±30, ±100, ±300, ±1000 mT), the older "
                    "instruction sheet three (±10, ±100, ±1000 mT); the shop page is taken")],
}

_LD_ERROR = "«Measurement error: ±2 % plus 0.5 % of the range limit value», «Compensation: up to 1000 mT in each measuring range»"

INSTRUMENTS = {
    "ld_5240382": {
        "kind": "hall_probe",
        "title": T("LD Didactic axial B-sensor S 524 0382"),
        "values": T("the component along the stem; ranges ±10, ±30, ±100, ±300, ±1000 mT; error ±2 % plus 0.5 % of the range; "
                    "compensation up to 1000 mT"),
        "basis": "LD Didactic, page of 524 0382 (sha256 19879dc7ae8d8196…): «Measuring ranges: ±10/±30/±100/±300/±1000 mT», "
                 + _LD_ERROR,
        "data": {"ranges": (0.01, 0.03, 0.1, 0.3, 1.0), "gain": 0.02, "zero": 0.005, "compensation": 1.0, "elements": ("axial",)},
    },
    "ld_5240381": {
        "kind": "hall_probe",
        "title": T("LD Didactic combi B-sensor S 524 0381"),
        "values": T("two elements with a switch: the component along the stem or across it; ranges ±10, ±30, ±100, ±300, "
                    "±1000 mT; error ±2 % plus 0.5 % of the range; compensation up to 1000 mT"),
        "basis": "LD Didactic, page of 524 0381 (sha256 2699663728c08d87…): «Measuring direction: switchable», " + _LD_ERROR,
        "data": {"ranges": (0.01, 0.03, 0.1, 0.3, 1.0), "gain": 0.02, "zero": 0.005, "compensation": 1.0,
                 "elements": ("axial", "tangential")},
    },
}

#: What the maker does not print: the element's extent along the stem and across it (m), the zero before compensation (T), the
#: digit over the range
ASSUMED = {"size": (0.003, 0.001), "offset": 0.3e-3, "digit": 5e-4}

_GAUSS = tuple(np.polynomial.legendre.leggauss(3))


def _bad(msg):
    return coded(ValueError(msg), "instrument.bad_setting")


def _unit(v, what):
    v = np.asarray(v, float)
    if v.shape != (3,) or not np.all(np.isfinite(v)) or not float(np.linalg.norm(v)) > 0:
        raise _bad(what)
    return v / np.linalg.norm(v)


class HallProbe:
    """One Hall probe of ``INSTRUMENTS`` on one range (module docstring).

    ``range`` (T): one of the printed ones; ``element`` "axial" (the default) or "tangential" (the combi sensor only);
    ``tilt`` (degrees): the element's own direction turned from the nominal one in the plane of the stem and the normal (axial: from
    the stem towards the normal; tangential: from the normal towards the stem); ``offset`` (T): the zero before compensation;
    ``serial``: a device, a whole number ≥ 0, drawn within the printed bounds (None: a device without errors), or ``gain_error``
    (a fraction) and ``zero_error`` (T) given, each within its printed bound."""

    def __init__(self, key: str = "ld_5240382", *, range: float = 0.01, element: str = "axial", tilt: float = 0.0,
                 offset: float = ASSUMED["offset"], serial: int | None = None, gain_error: float | None = None,
                 zero_error: float | None = None, size=ASSUMED["size"]):
        if key not in INSTRUMENTS:
            raise _bad(T("unknown Hall probe {key}", key=str(key)))
        d = INSTRUMENTS[key]["data"]
        k = [i for i, r in enumerate(d["ranges"]) if math.isclose(r, range, rel_tol=1e-9)]
        if not k:
            raise _bad(T("this probe's ranges are {ranges} mT", ranges=join([T("{v:.4g}", v=1e3 * r) for r in d["ranges"]])))
        if element not in d["elements"]:
            raise _bad(T("this probe has no such element: {e}", e=str(element)))
        self.key, self.d, self.range, self.element = key, d, d["ranges"][k[0]], element
        g = z = 0.0
        if serial is not None:
            if isinstance(serial, bool) or not isinstance(serial, (int, np.integer)) or serial < 0:
                raise _bad(T("a probe's serial number is a whole number ≥ 0"))
            u = np.random.default_rng([int(serial), k[0], d["elements"].index(element)]).uniform(-1.0, 1.0, 2)
            g, z = d["gain"] * float(u[0]), d["zero"] * self.range * float(u[1])
        self.gain_error = g if gain_error is None else float(gain_error)
        self.zero_error = z if zero_error is None else float(zero_error)
        if not (abs(self.gain_error) <= d["gain"] * (1 + 1e-12) and abs(self.zero_error) <= d["zero"] * self.range * (1 + 1e-12)):
            raise _bad(T("a probe's own errors lie within the maker's bounds"))
        if not (math.isfinite(tilt) and math.isfinite(offset) and len(size) == 2 and all(math.isfinite(s) and s >= 0 for s in size)):
            raise _bad(T("a Hall probe needs a finite tilt and zero and an element of two sizes ≥ 0"))
        self.tilt, self.offset, self.size = float(tilt), float(offset), (float(size[0]), float(size[1]))
        self.digit = ASSUMED["digit"] * self.range
        self.compensated = None

    def direction(self, stem, normal=None):
        """(n, the stem's unit vector, the normal's): the direction whose component the element measures. ``normal`` is made
        perpendicular to the stem; the axial element without a tilt does not need it."""
        s = _unit(stem, T("a probe's stem needs a direction"))
        if normal is None:
            if self.element == "tangential" or self.tilt:
                raise _bad(T("a tangential or a tilted element needs the direction of its normal"))
            a = np.eye(3)[int(np.argmin(np.abs(s)))]
        else:
            a = np.asarray(normal, float)
        if a.shape != (3,):
            raise _bad(T("a probe's normal needs a direction across the stem"))
        a = a - s * float(a @ s)
        if not float(np.linalg.norm(a)) > 1e-9 * max(1.0, float(np.linalg.norm(np.asarray(normal if normal is not None else s, float)))):
            raise _bad(T("a probe's normal needs a direction across the stem"))
        m = a / np.linalg.norm(a)
        c, q = math.cos(math.radians(self.tilt)), math.sin(math.radians(self.tilt))
        return (c * s + q * m if self.element == "axial" else c * m + q * s), s, m

    def component(self, B, at=None, stem=(1.0, 0.0, 0.0), normal=None) -> float:
        """n·<B> (T), without the device's errors: ``B`` a vector (T), or a function of points (…, 3) in metres that is averaged
        over the element round ``at`` (three Gauss points a side)."""
        n, s, m = self.direction(stem, normal)
        if callable(B):
            if at is None:
                raise _bad(T("a field given as a function needs the place of the probe"))
            x, w = _GAUSS
            l, t = 0.5 * self.size[0] * x, 0.5 * self.size[1] * x
            P = (np.asarray(at, float) + l[:, None, None, None] * s + t[None, :, None, None] * m
                 + t[None, None, :, None] * np.cross(s, m))
            W = 0.125 * w[:, None, None] * w[None, :, None] * w[None, None, :]
            B = np.einsum("ijk,ijkl->l", W, np.asarray(B(P), float))
        B = np.asarray(B, float)
        if B.shape != (3,) or not np.all(np.isfinite(B)):
            raise _bad(T("a Hall probe reads a finite field vector"))
        return float(n @ B)

    def _raw(self, b: float) -> float:
        return (1.0 + self.gain_error) * b + self.zero_error + self.offset

    def compensate(self, B=(0.0, 0.0, 0.0), at=None, stem=(1.0, 0.0, 0.0), normal=None) -> None:
        """Take the present reading as zero (LD's «0» button): both zeros and whatever field is there now. Read again at once
        the probe shows 0."""
        c = self._raw(self.component(B, at, stem, normal))
        if abs(c) > self.d["compensation"]:
            raise _bad(T("the compensation reaches {m:.4g} mT", m=1e3 * self.d["compensation"]))
        self.compensated = c

    def read(self, B, at=None, stem=(1.0, 0.0, 0.0), normal=None) -> Reading:
        """The reading (mT): ``value`` unrounded, ``shown`` to the digit (None beyond the range: "overload"), the band the
        maker's ±2 % of the reading and ±0.5 % of the range (as a bound on the field) plus half a digit; "not_compensated" while the
        zero has not been taken off (the band does not contain the offset)."""
        net = self._raw(self.component(B, at, stem, normal)) - (self.compensated or 0.0)
        flags = () if self.compensated is not None else ("not_compensated",)
        R, q = 1e3 * self.range, 1e3 * self.digit
        x = 1e3 * net
        e = (self.d["gain"] * abs(x) + self.d["zero"] * R + 0.5 * q) / (1.0 - self.d["gain"])
        if abs(net) > self.range:
            return Reading(x, None, "OL", "mT", R, q, None, None, flags + ("overload",))
        shown = round(x / q) * q
        nd = next(k for k in (0, 1, 2, 3, 4) if abs(q * 10 ** k - round(q * 10 ** k)) < 1e-9)
        text = f"{shown:.{nd}f}"
        return Reading(x, float(text), f"{0.0:.{nd}f}" if float(text) == 0.0 else text, "mT", R, q, e, e, flags)
