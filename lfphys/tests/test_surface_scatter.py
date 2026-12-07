# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""theories.models.surface_scatter (EX3 E-L2; design §3.5 (ii)): Harvey et al.'s reflected TIS and the transmitted
TIS of Simonsen et al.'s phase-perturbation result, their smooth-surface limits and the design's number."""

import math

import numpy as np
import pytest

from lfphys.core.optics import materials
from lfphys.theories.models import surface_scatter as SS


def test_reflection_is_harveys_formula():
    """TIS = 1 - exp[-(4 pi cos(theta) sigma / lam)^2] (eq. (5)) and its smooth limit (eq. (6))."""
    for s, lam, th in ((2.0, 550.0, 0.0), (10.0, 633.0, 0.5), (60.0, 500.0, 0.2)):
        x = 4 * math.pi * math.cos(th) * s / lam
        # the reference by expm1: 1 - exp(-x^2) loses digits for small x (1.5e-14 at sigma = 2 nm, 550 nm)
        assert SS.tis_reflect(s, lam, th) == pytest.approx(-math.expm1(-x * x), rel=1e-14, abs=0.0)
    assert SS.tis_reflect(1.0, 550.0) == pytest.approx((4 * math.pi / 550.0) ** 2, rel=1e-3)


def test_transmission_limits():
    """Normal incidence from air: [2 pi (n - 1) sigma / lam]^2 for sigma << lam (the design's phase screen); an
    index-matched interface scatters nothing; at oblique incidence the momentum transfer n cos(theta_t) - cos(theta)
    with Snell's law; total internal reflection refused."""
    n = 1.5185
    assert SS.tis_transmit(2.0, n, 550.0) == pytest.approx((2 * math.pi * (n - 1) * 2.0 / 550.0) ** 2, rel=1e-4)
    assert SS.tis_transmit(5.0, 1.0, 550.0, 0.3) == pytest.approx(0.0, abs=1e-30)
    th = 0.4
    ct = math.sqrt(1 - (math.sin(th) / n) ** 2)
    x = 2 * math.pi * 3.0 * (n * ct - math.cos(th)) / 600.0
    assert SS.tis_transmit(3.0, n, 600.0, th) == pytest.approx(-math.expm1(-x * x), rel=1e-14, abs=0.0)
    with pytest.raises(ValueError):
        SS.tis_transmit(3.0, 1.0, 600.0, 0.9, n0=1.5)


def test_the_designs_number():
    """sigma = 2 nm on N-BK7 at 550 nm: 1.4e-4 per surface (design §3.5), 300 times below the Fresnel loss."""
    n = float(np.real(materials.index("schott_n_bk7", 550.0)))
    t = float(SS.tis_transmit(2.0, n, 550.0))
    assert t == pytest.approx(1.40e-4, rel=1e-2)
    R0 = ((n - 1) / (n + 1)) ** 2
    assert 250 < R0 / t < 350
