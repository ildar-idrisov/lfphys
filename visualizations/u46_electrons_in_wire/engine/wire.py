# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The u46 bench (EX3 electricity design ``lfphys/sources/explore_EX3_electricity_2026-11-29_design.md`` §4.2): the
apparatus and the bookkeeping around the engine's free-electron model (``lfphys.theories.models.free_electrons``); no
physics of its own.

* ``copper(t_C)``: standard annealed copper (``core.data.COPPER_IACS``: NBS Handbook 100) as the engine's ``Metal`` at a
  temperature (its resistivity by the IEC coefficient 0.00393 /K; the density at 20 °C, thermal expansion left out).
* ``TaggedElectrons``: N tagged electrons released together at one cross-section of a long wire carrying a current.
  Their displacements along the wire are followed from one sampled moment to the next by the engine's normal law of a
  tagged electron (``free_electrons.sample_displacements`` for the electrons kept one by one, at most ``KEEP`` = 10⁶,
  ``sample_mean_displacement`` for the mean of the others): each increment over Δt ≥ 1000 τ is independent of the
  earlier ones (the flights renew in τ; their correlation over one τ changes a variance by a relative τ/Δt ≤ 10⁻³, and
  by at most 2.4·10⁻⁸ on this bench's shortest step of 1 µs). So the path is consistent from moment to moment, the
  N − KEEP others are counted exactly in the mean, and the distribution sampled (normal, mean v_d t, the variances of the
  increments added: ``var``) is known exactly and drawn beside the histogram.
* the Hall bench: PHYWE's copper foil (LEP 5.3.03) with the coefficient it measured (``HALL_PHYWE``), or the
  free-electron coefficient −1/(ne) (a model, flagged as modified physics), and the Hall voltage V_H = R_H·I·B/d
  (``free_electrons.hall_voltage``) read through PHYWE's amplifier (×10⁵) by a Fluke 87V.
"""

from __future__ import annotations

import hashlib
import json
import math

import numpy as np

from lfphys.core import data as D
from lfphys.i18n import T
from lfphys.theories.models import free_electrons as FE
from lfphys.theories.models import instruments_electric as M

#: the electrons kept one by one (their histogram); the mean of the others is drawn from its exact law
KEEP = 1_000_000
#: electrons drawn one by one as ticks when there are at most this many
TICKS_MAX = 100
#: the histogram's bins
BINS = 64
#: the multimeter of the bench (its manual's ranges and accuracies: ``instruments_electric``)
METER = "fluke_87v"

#: PHYWE, «Hall effect in metals», Laboratory Experiments Physics LEP 5.3.03 (PHYWE SYSTEME GMBH, Göttingen; the
#: copy at nikhef.nl, sha256 6e426a4eaa86d509…): the copper foil of the carrier board 11803.00, «with d = 18 · 10-6 m and
#: B = 0.25 T, we derive the Hall coefficient RH = – (0.554 ± 0.004) · 10-10 m3/As» (the slope of U_H against I,
#: «b = – 0.770 · 10-6 V/A and standard deviation sb = 0.005 · 10-6 V/A»: 0.770e-6 · 18e-6 / 0.25 = 5.544e-11, the value
#: reproduced). The same text gives «RH = –(0.576 ± 0.006) · 10-10 m3/As» from U_H against B at I = 10 A, but its
#: printed slope «b = -0.0384 · 10-6m2/s» gives b·d/I = 6.9·10⁻¹⁴ m³/C, so that value cannot be checked from the text and
#: is not used. The temperature is not stated (the room's); the amplifier's gain «amplification = 10^5». The measured
#: values are the engine's (``core.data.COPPER_HALL_PHYWE``, the same quotation); the gain and the current's limit are
#: the bench's.
HALL_PHYWE = {"R_H": D.COPPER_HALL_PHYWE["R_H"], "sigma": D.COPPER_HALL_PHYWE["sigma"],
              "thickness": D.COPPER_HALL_PHYWE["thickness"], "gain": 1e5, "I_max": 15.0,
              "source": T("PHYWE, «Hall effect in metals», Laboratory Experiments Physics LEP 5.3.03: «with d = 18 · "
                          "10-6 m and B = 0.25 T, we derive the Hall coefficient RH = – (0.554 ± 0.004) · 10-10 m3/As» "
                          "(copper foil, room temperature)")}


def copper(t_C: float = 20.0) -> FE.Metal:
    """Standard annealed copper at ``t_C`` °C as the engine's metal: NBS Handbook 100's density (at 20 °C) and molar mass,
    its resistivity at 20 °C times the IEC temperature ratio (``core.data.copper_resistance_ratio``), one conduction
    electron per atom."""
    c = D.COPPER_IACS
    return FE.Metal(key="copper", density=c["density"], molar_mass=c["A_r"] * FE.M_U, valence=1,
                    resistivity=c["rho20"] * float(D.copper_resistance_ratio(t_C)), temperature=273.15 + float(t_C),
                    title=T("annealed copper at {t:.4g} °C", t=float(t_C)),
                    source=T("NBS Handbook 100 (1966): «Volume resistivity of annealed copper at 20 °C=100/58=1.7241 "
                             "microhm-cm», «Density of copper at 20 °C=8.89 g/cm3», the temperature coefficient «0.00393 "
                             "at 20 °C»; CIAAW: A_r(Cu) = 63.546(3)"))


def rng_for(seed: int, params: dict, stream: str = "") -> np.random.Generator:
    """A generator seeded by the seed and the set-up together (``RULES.md`` §10: the set-up's parameters as sorted JSON,
    hashed to 64 bits), and by ``stream`` for a second, independent stream of the same set-up (the flights' check)."""
    key = json.dumps({"p": params, "s": stream}, sort_keys=True, default=str)
    h = int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "big")
    return np.random.default_rng([int(seed), h])


def nice_ceil(x: float) -> float:
    """The smallest 1, 2 or 5 × 10ⁿ at or above x > 0 (a window's half-width that changes only in steps)."""
    e = math.floor(math.log10(x))
    for m in (1.0, 2.0, 5.0, 10.0):
        v = m * 10.0 ** e
        if v >= x * (1.0 - 1e-12):
            return v
    return 10.0 ** (e + 1)


def area_diameter(area_m2: float) -> float:
    """The diameter (m) of a round wire of cross-section A: √(4A/π)."""
    return math.sqrt(4.0 * area_m2 / math.pi)


class TaggedElectrons:
    """N tagged electrons released at x = 0 at t = 0 in a wire with the given electron gas (``nums``: ``wire_numbers``),
    followed by the engine's normal law (the module's docstring). ``step(t)`` moves them to the time t; ``mean``,
    ``var`` (the variance of one electron's displacement, the increments' variances added) and ``kept`` (the
    displacements of the electrons kept one by one) describe them at ``t``."""

    def __init__(self, n_tagged: float, nums: dict, rng: np.random.Generator):
        self.N = float(n_tagged)
        self.M = int(min(self.N, KEEP))
        self.rest = self.N - self.M
        self.tau, self.v_f, self.v_d = float(nums["tau"]), float(nums["v_F"]), float(nums["v_d"])
        self.rng = rng
        self.t = 0.0
        self.kept = np.zeros(self.M)
        self.rest_sum = 0.0
        self.var = 0.0
        self.steps = 0
        self.shortest = math.inf

    def can_step(self, t: float) -> bool:
        """Whether t is far enough ahead (1000 τ, the engine's normal law) to sample the next moment."""
        return t - self.t >= FE.MIN_COLLISIONS * self.tau

    def step(self, t: float) -> None:
        dt = float(t) - self.t
        self.kept += FE.sample_displacements(dt, self.M, self.tau, self.v_f, self.v_d, self.rng)
        if self.rest > 0.0:
            self.rest_sum += self.rest * FE.sample_mean_displacement(dt, self.rest, self.tau, self.v_f, self.v_d,
                                                                     self.rng)
        self.var += FE.displacement_moments(dt, self.tau, self.v_f, self.v_d)["var_parallel"]
        self.shortest = min(self.shortest, dt)
        self.steps += 1
        self.t = float(t)

    @property
    def mean(self) -> float:
        """The mean displacement of all N (m)."""
        return (float(self.kept.sum()) + self.rest_sum) / self.N

    @property
    def mean_sd(self) -> float:
        """The standard deviation of the mean of N under the law sampled: √(var/N) (m)."""
        return math.sqrt(self.var / self.N)

    def histogram(self, half: float):
        """The kept electrons' histogram on [−half, half] in ``BINS`` bins, the expected counts of the law sampled
        (normal, mean v_d t, variance ``var``) in the same bins, and the number of kept electrons outside."""
        edges = np.linspace(-half, half, BINS + 1)
        counts, _ = np.histogram(self.kept, bins=edges)
        outside = int(self.M - counts.sum())
        if self.var > 0.0:
            z = (edges - self.v_d * self.t) / math.sqrt(2.0 * self.var)
            cdf = 0.5 * (1.0 + np.array([math.erf(float(v)) for v in z]))
            law = self.M * np.diff(cdf)
        else:
            law = np.zeros(BINS)
        return counts.astype(np.float64), law, outside


def ammeter_reading(current: float):
    """A Fluke 87V reading a steady current (its mA input up to 0.4 A, else its A input; auto range): the manual's
    display and accuracy (``instruments_electric.Multimeter.read_dc``)."""
    m = M.Multimeter(METER)
    terminal = "mA" if abs(current) <= 0.4 else "A"
    r = m.read_dc([0.0, 1.0], [current, current], quantity="A", terminal=terminal, response=False)
    return r, terminal


def hall_output_reading(v_hall: float, gain: float):
    """PHYWE's amplifier (gain ``gain``) and a Fluke 87V on its output (DC volts, auto range): the reading and its
    accuracy referred back to the Hall voltage (÷ gain)."""
    m = M.Multimeter(METER)
    r = m.read_dc([0.0, 1.0], [v_hall * gain] * 2, quantity="V", response=False)
    return r
