# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""``theories.models.drag_cylinder`` (AB4 E-OSC): the cross-flow correlation as printed, its two checks against
independent sources (Lamb's Oseen formula at small Re, White's table value on the plateau), Lamb's own check values,
the disc's constant and the refusals."""

import math

import numpy as np
import pytest
from scipy import integrate

from lfphys.codes import code_of
from lfphys.theories.models import drag_cylinder as DC


def test_the_correlation_is_the_printed_one():
    """Martin (2002) prints 1.18 - 1/(2500/Re + Re/1100); the module writes 0.0004 Re / (1 + Re^2/2.75e6): the same."""
    re = np.logspace(-1, 5, 61)
    printed = 6.8 / re ** 0.89 + 1.96 / re ** 0.5 + (1.18 - 1.0 / (2500.0 / re + re / 1100.0))
    assert np.max(np.abs(DC.cd_cross(re) / printed - 1.0)) < 1e-14
    assert isinstance(DC.cd_cross(10.0), float) and DC.cd_cross(10.0) == pytest.approx(2.6718, abs=5e-4)


def test_lamb_check_values_and_the_small_re_band():
    # Lamb 1916, Art. 343: «for ka = 1/10 we find 4·31μU, and, for ka = 1/20, 3·48μU»
    assert round(DC.lamb_resistance(0.1), 2) == 4.31 and round(DC.lamb_resistance(0.05), 2) == 3.48
    # the same as a drag coefficient on the diameter: F' = C_D (1/2) rho U^2 d with Re = 4 ka
    for ka in (0.1, 0.05, 0.01):
        assert DC.cd_lamb(4 * ka) * 0.5 * (4 * ka) == pytest.approx(DC.lamb_resistance(ka), rel=1e-14)
    # the correlation against Lamb's leading term: +3.05 % at Re 0.1, +13.2 % at 0.01 (the stated band)
    assert DC.cd_cross(0.1) / DC.cd_lamb(0.1) - 1 == pytest.approx(0.0305, abs=5e-4)
    assert DC.cd_cross(0.01) / DC.cd_lamb(0.01) - 1 == pytest.approx(0.132, abs=1e-3)
    with pytest.raises(ValueError):
        DC.cd_lamb(8.0)


def test_the_plateau_against_whites_table():
    """White's Table 7.2: a circular cylinder 1.2 at Re >= 1e4; the correlation 8.8 % below at 1e4, 2.1 % at 1e5."""
    assert DC.cd_cross(1e4) / DC.CD_CYLINDER_WHITE - 1 == pytest.approx(-0.088, abs=1e-3)
    assert DC.cd_cross(1e5) / DC.CD_CYLINDER_WHITE - 1 == pytest.approx(-0.0205, abs=1e-3)
    re = np.logspace(4, 5, 21)
    assert np.all(np.abs(DC.cd_cross(re) / 1.2 - 1) < 0.1)


def test_refusals_and_the_disc():
    with pytest.raises(ValueError) as e:
        DC.cd_cross(2e5)
    assert code_of(e.value) == "drag_cylinder.re_range"
    with pytest.raises(ValueError):
        DC.cd_cross(0.0)
    assert DC.cd_disc() == 1.17 == DC.CD_DISC and np.all(DC.cd_disc(np.array([10.0, 1e5])) == 1.17)
    assert DC.RE_DISC[0] == 1e4


def test_a_thread_elements_quadrature():
    """The pendulum's thread integral int_0^L C_D(s w d / nu) s^3 ds by Gauss-Legendre (48 nodes) against adaptive
    quadrature, at the bench's speeds (Re up to ~100)."""
    from lfphys.core.mechanics import Medium
    from lfphys.core.mechanics import oscillators as O
    air = Medium.air(20.0)
    p = O.Pendulum(O.Bob.sphere(0.0254, 7850.0), 1.0, medium=air, line_cd=DC.cd_cross,
                   suspension=O.Suspension.thread(0.3e-3))
    nu = air.mu / air.rho
    for w in (1e-3, 0.05, 0.5, 3.0):
        ref, _ = integrate.quad(lambda s: DC.cd_cross(s * w * 0.3e-3 / nu) * s ** 3 if s > 0 else 0.0, 0.0, p.L,
                                epsabs=0.0, epsrel=1e-12, limit=200)
        assert p.line_torque_factor(w) == pytest.approx(ref, rel=1e-6)


def test_keulegan_and_carpenter_s_plates():
    """Review R-S12 (AB4 PA3), S-4: K&C 1958 Table 4 as read (36 runs, U_mT/D 1.7–118.2); the band of the oscillating
    over the steady drag at U_mT/D 1.7–6.1 (runs 42–51, 55, 56: C_d 5.50–11.55 over 1.81–2.03); none below 1.7."""
    T4 = DC.KC_PLATES_1958
    assert len(T4) == 36 and [r[0] for r in T4] == list(range(42, 78))
    assert (min(r[3] for r in T4), max(r[3] for r in T4)) == DC.KC_PLATES_RANGE == (1.7, 118.2)
    assert {r[0]: r[2] for r in T4}[46] == 11.55 and {r[0]: r[2] for r in T4}[47] == 5.50
    assert DC.KC_PLATES_STEADY == ({r[0]: r[2] for r in T4}[73], {r[0]: r[2] for r in T4}[74])
    b = DC.plate_drag_ratio(1.7, 6.1)
    assert b["runs"] == [42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 55, 56] and b["kc"] == (1.7, 6.1)
    assert b["lo"] == pytest.approx(5.50 / 2.03, rel=1e-15) and b["hi"] == pytest.approx(11.55 / 1.81, rel=1e-15)
    # the trend K&C state: the drag larger at the smaller period parameters
    assert DC.plate_drag_ratio(1.7, 2.2)["lo"] > DC.plate_drag_ratio(5.0, 6.6)["hi"]
    assert DC.plate_drag_ratio(0.3, 1.6) is None
    with pytest.raises(ValueError):
        DC.plate_drag_ratio(2.0, 1.0)
