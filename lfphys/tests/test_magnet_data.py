# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The magnet materials of S29 and S30 (``core.data_alloys``, AB3 step E-MAG-B): the curves against the printed numbers that they
must reproduce, the ferrite's knee against its two coercivities and its maker's example curve, the refusals, the data sets' records."""

import math

import numpy as np
import pytest
from scipy.interpolate import PchipInterpolator

from lfphys import registry
from lfphys.codes import code_of
from lfphys.core import data_alloys as A

MU0 = 4e-7 * math.pi * (1 + 5e-10)


def _energy(H, B, cubic):
    h = np.linspace(H[0], 0.0, 20001)
    b = PchipInterpolator(H, B)(h) if cubic else np.interp(h, H, B)
    i = int(np.argmax(-b * h))
    return float(-b[i] * h[i]), float(b[i]), float(h[i])


def test_cast_alnico_5_as_read_gives_the_printed_row():
    """The points of Arnold's drawn curve against the printed row, which was not used to read them: B_r 1.2454 T («1250» mT), H_c 51.25
    («51») kA/m, (BH)max 43.65 kJ/m³ («43.8») at 1.008 T («1000» mT) and B/µ₀H = 18.5 there («19.0»), each within the half-width
    of the line or the printed digits; B and J rise with H everywhere."""
    H, B, mu = A.magnet_curve("alnico5_cast")
    c = A.ALNICO5_CAST
    assert mu == c["mu_rec"] == 3.7 and H[-1] == 0.0 and B[0] == 0.0
    assert np.all(np.diff(H) > 0) and np.all(np.diff(B) > 0) and np.all(np.diff(B - MU0 * H) > 0)
    assert abs(B[-1] - c["Br"]) < 0.005 and abs(-H[0] - c["HcB"]) < 0.5e3
    e, b, h = _energy(H, B, True)
    assert e == pytest.approx(c["BHmax"], rel=0.005) and b == pytest.approx(1.0, abs=0.012)
    assert -b / (MU0 * h) == pytest.approx(19.0, rel=0.035)
    assert e / (1e5 / (4 * math.pi)) == pytest.approx(5.50, abs=0.02)      # kJ/m³ to MGOe, the row's other column


def test_the_drawn_alnico_curves_bend_one_way():
    """A demagnetisation curve of Alnico is concave: from point to point dB/dH falls as H rises to 0, for both read curves. On the flat part a
    point read 10 mT too high or too low breaks it."""
    for pts in (A.ALNICO5_CAST["demag"], A.ALNICO5_EXAMPLE["demag"]):
        H, B = np.array(pts).T
        slope = np.diff(B) / np.diff(H)
        assert np.all(np.diff(slope) < 0) and slope[0] > 20 * slope[-1]


def test_sintered_alnico_5_between_two_scaled_shapes():
    """The cast curve and the maker's example, both scaled to the printed 1.15 T and 48 kA/m, bracket the printed 34 kJ/m³: 37.7 (11 % above) and
    31.2 (8 % below), as the data set says (either shape is an assumption). The example as read has 36.4 kJ/m³."""
    e = {}
    for name, own in (("alnico5_sintered", A.ALNICO5_CAST), ("alnico5_sintered_low", A.ALNICO5_EXAMPLE)):
        H, B, mu = A.magnet_curve(name)
        assert (H[0], B[0], H[-1], B[-1], mu) == (pytest.approx(-48e3, rel=1e-12), 0.0, 0.0, pytest.approx(1.15, rel=1e-12), 3.7)
        assert np.all(np.diff(H) > 0) and np.all(np.diff(B - MU0 * H) > 0)
        H0, B0 = np.array(own["demag"]).T
        assert np.allclose(H / H[0], H0 / H0[0]) and np.allclose(B / B[-1], B0 / B0[-1])
        e[name] = _energy(H, B, True)[0]
    assert e["alnico5_sintered"] == pytest.approx(37.7e3, abs=0.1e3) and e["alnico5_sintered_low"] == pytest.approx(31.23e3, abs=0.1e3)
    assert e["alnico5_sintered_low"] < A.ALNICO5_SINTERED["BHmax"] < e["alnico5_sintered"]
    H, B = np.array(A.ALNICO5_EXAMPLE["demag"]).T
    assert (-H[0], B[-1]) == (51.8, 1.243) and _energy(1e3 * H, B, True)[0] == pytest.approx(36.4e3, abs=0.1e3)


@pytest.mark.parametrize("name, Br, HcB, HcJ, knee, e", [("ferrite_y30_low", .370, 175e3, 180e3, 171.88e3, 25.69e3),
                                                         ("ferrite_y30", .380, 191e3, 199e3, 186.80e3, 27.10e3),
                                                         ("ferrite_y30_high", .400, 210e3, 220e3, 205.43e3, 30.03e3)])
def test_the_ferrites_curve_meets_its_coercivities(name, Br, HcB, HcJ, knee, e):
    """B = 0 at the printed H_cB, J = 0 at H_cJ, the recoil slope above the knee, the knee between them; the energy product
    (the recoil line's B_r²/4µ₀µ_rec) within 1.3 % of the printed 26.0, 27.0, 30.0 kJ/m³, which was not used (µ_rec 1.1 would miss them by 3.5–4.5 %)."""
    H, B, mu = A.magnet_curve(name)
    J = B - MU0 * H
    f = lambda h: float(np.interp(h, H, B))
    assert f(-HcB) == pytest.approx(0.0, abs=1e-9) and J[0] == pytest.approx(0.0, abs=1e-9) and H[0] == -HcJ and B[-1] == Br
    assert -H[2] == pytest.approx(knee, abs=10.0) and (B[3] - B[2]) / (H[3] - H[2]) == pytest.approx(mu * MU0, rel=1e-9)
    assert np.all(np.diff(H) > 0) and np.all(np.diff(J) > 0)
    got = _energy(H, B, False)[0]
    assert got == pytest.approx(Br ** 2 / (4 * MU0 * mu), rel=1e-6)
    printed = {"ferrite_y30_low": 26.0e3, "ferrite_y30": 27.0e3, "ferrite_y30_high": 30.0e3}[name]
    assert got == pytest.approx(printed, rel=0.013) and got == pytest.approx(e, rel=5e-4)


def test_the_ferrites_recoil_permeability_and_its_makers_example():
    """µ_rec 1.06 two ways: the straight part of the sheet's example curve (its points from −140 kA/m to −20) and B_r²/(4µ₀(BH)max) of the three
    printed rows, all within the band (to the rows' last digits). The example against ``ferrite_curve`` of its own four numbers: within 5 mT down to −180 kA/m, a rounder corner beyond
    (26 mT below at −191 kA/m)."""
    f = A.FERRITE_Y30
    H, B = np.array(f["example"]).T
    H = 1e3 * H
    m = H >= -145e3
    slope, Br = np.polyfit(H[m], B[m], 1)
    own = f["example_row"]
    assert slope / MU0 == pytest.approx(own["mu_rec"], abs=0.006) and Br == pytest.approx(own["Br"], abs=5e-4)
    rows = [f["Br"] ** 2 / (4 * MU0 * f["BHmax"])] + [f["Br_band"][k] ** 2 / (4 * MU0 * f["BHmax_band"][k]) for k in (0, 1)]
    assert rows == pytest.approx([1.064, 1.048, 1.061], abs=1e-3) and f["mu_rec"] == 1.06
    assert np.mean(rows + [own["mu_rec"]]) == pytest.approx(f["mu_rec"], abs=0.003)
    lo, hi = f["mu_rec_band"]
    assert all(lo - 0.005 <= v <= hi for v in rows) and lo <= own["mu_rec"] <= hi      # 0.005: the rows' own last digits
    for k in ("Br", "HcB", "HcJ"):                          # beside the row C5: 0.1, 2.7 and 1.3 %
        assert own[k] == pytest.approx(f[k], rel=0.03)
    h, b = A.ferrite_curve(own["Br"], own["HcB"], own["HcJ"], own["mu_rec"])
    d = B - np.interp(H, h, b)
    assert np.all(np.abs(d[H >= -181e3]) < 5e-3) and d.min() == pytest.approx(-26e-3, abs=1.5e-3) and H[np.argmin(d)] == -191.4e3
    assert np.array_equal(A.ferrite_curve(.38, 191e3, 199e3), A.ferrite_curve(.38, 191e3, 199e3, 1.06))


def test_the_temperature_coefficients_and_the_bars_sides():
    """As printed: ferrite −0.2 %/°C in B_r, +0.27 %/°C in H_cJ, Alnico −0.02 %/°C; at −20 °C the ferrite's H_cJ is 11 % lower and its B_r 8 % higher. EDU-7:
    6 × 15 × 60 mm, magnetised along the length."""
    f = A.FERRITE_Y30
    assert (f["Br_tc_per_K"], f["HcJ_tc_per_K"], A.ALNICO5_SINTERED["Br_tc_per_K"]) == (-0.002, 0.0027, -0.0002)
    assert (1 + f["HcJ_tc_per_K"] * -40, 1 + f["Br_tc_per_K"] * -40) == pytest.approx((0.892, 1.08))
    assert "−0.2 %/K and +0.27 %/K" in str(registry.about("core.data_alloys:ferrite_y30")["statement"])
    assert A.SCHOOL_BAR_EDU7["size"] == (0.006, 0.015, 0.060) and A.SCHOOL_BAR_EDU7["mass"] == 0.037


def test_ndfeb_and_refusals():
    """N42's recoil line ends at the least H_cB that its sheets print, −860 kA/m, before the least H_cJ, 955: B there is 0.165 T, J 1.246 T, while the
    printed coercivity itself guarantees J ≥ 1.081 T only; S29's lowest field, −852 kA/m, is inside. The refusals of both functions."""
    H, B, mu = A.magnet_curve("ndfeb_n42")
    c = A.NDFEB_N42_MU_REC
    assert B[-1] == A.NDFEB_N42["Br_estimate"] and mu == c["mu_rec"] == 1.05
    assert A.NDFEB_N42["Br_band"][0] <= B[-1] <= A.NDFEB_N42["Br_eclipse"][1]
    assert -H[0] == c["HcB_min"] == 860e3 < c["HcB_typical"] < A.NDFEB_N42["Hcj_min"] == 955e3 and -H[0] > 852e3
    J = B - MU0 * H
    assert B[0] == pytest.approx(0.1653, abs=1e-4) and J[0] == pytest.approx(1.246, abs=1e-3)
    assert MU0 * c["HcB_min"] == pytest.approx(1.081, abs=1e-3) and J[0] > 1.15 * MU0 * c["HcB_min"]
    knee = -A.ferrite_curve(B[-1], c["HcB_min"], A.NDFEB_N42["Hcj_min"], mu)[0][2]
    assert knee == pytest.approx(845.4e3, abs=50.0)           # a straight fall between the two least coercivities
    for bad in (lambda: A.magnet_curve("alnico"), lambda: A.ferrite_curve(.38, 199e3, 191e3), lambda: A.ferrite_curve(.38, 150e3, 400e3),
                lambda: A.ferrite_curve(.38, 191e3, 199e3, 0.9), lambda: A.ferrite_curve(float("nan"), 191e3, 199e3)):
        with pytest.raises(ValueError) as ei:
            bad()
        assert code_of(ei.value) == "data.bad_magnet"


def test_the_bands_and_the_records():
    f = A.FERRITE_Y30
    for k in ("Br", "HcB", "HcJ", "BHmax", "mu_rec"):
        assert f[k + "_band"][0] <= f[k] <= f[k + "_band"][1]
    a, b, c = A.SCHOOL_BAR_EDU7["size"]
    rho = A.SCHOOL_BAR_EDU7["mass"] / (a * b * c)           # 37 g to the gram: 6759…6944 kg/m³ against 6900…7310
    assert 0.92 * A.ALNICO5_CAST["density"] < rho < A.ALNICO5_SINTERED["density_band"][0] * 1.01
    for key in ("alnico5", "ferrite_y30"):
        d = registry.about(f"core.data_alloys:{key}")
        assert d["title"] and d["validity"] and d["basis"] and d["checked"]
