# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""core.em.geomagnetic (AB3 step E-MAG-A): the World Magnetic Model WMM2025 against its authors' printed test values,
against IGRF-14 (other coefficients of the same field) and against what any potential field obeys."""

import hashlib
import math
from pathlib import Path

import numpy as np
import pytest

from lfphys.codes import code_of, data_of
from lfphys.core.em import geomagnetic as geo
from lfphys.core.em import magnetic_field as mf

# WMM2025_TEST_VALUES.txt (NOAA NCEI): date, height km, latitude, longitude, X, Y, Z, H, F nT, I, D deg, and the
# changes a year of X, Y, Z in nT
TEST = np.array([
    [2025.0, 0, 80, 0, 6521.6, 145.9, 54791.5, 6523.2, 55178.5, 83.21, 1.28, -8.3, 59.5, 31.1],
    [2025.0, 0, 0, 120, 39677.8, -109.6, -10580.2, 39677.9, 41064.3, -14.93, -0.16, 9.5, -23.1, 79.4],
    [2025.0, 0, -80, 240, 6117.5, 15751.9, -52022.5, 16898.1, 54698.2, -72.00, 68.78, 33.3, -8.6, 95.5],
    [2025.0, 100, 80, 0, 6216.0, 92.4, 52598.8, 6216.7, 52964.9, 83.26, 0.85, -7.7, 56.5, 28.7],
    [2025.0, 100, 0, 120, 37688.6, -96.2, -10152.1, 37688.7, 39032.1, -15.08, -0.15, 9.2, -21.0, 72.9],
    [2025.0, 100, -80, 240, 5907.6, 14780.3, -49540.7, 15917.1, 52035.0, -72.19, 68.21, 30.6, -8.0, 89.2],
    [2027.5, 0, 80, 0, 6500.8, 294.5, 54869.4, 6507.5, 55253.9, 83.24, 2.59, -8.3, 59.5, 31.1],
    [2027.5, 0, 0, 120, 39701.6, -167.4, -10381.8, 39702.0, 41036.9, -14.65, -0.24, 9.5, -23.1, 79.4],
    [2027.5, 0, -80, 240, 6200.7, 15730.3, -51783.7, 16908.3, 54474.2, -71.92, 68.49, 33.3, -8.6, 95.5],
    [2027.5, 100, 80, 0, 6196.7, 233.8, 52670.5, 6201.1, 53034.3, 83.29, 2.16, -7.7, 56.5, 28.7],
    [2027.5, 100, 0, 120, 37711.5, -148.7, -9969.8, 37711.8, 39007.4, -14.81, -0.23, 9.2, -21.0, 72.9],
    [2027.5, 100, -80, 240, 5984.0, 14760.1, -49317.7, 15927.0, 51825.7, -72.10, 67.93, 30.6, -8.0, 89.2]])


def test_the_models_own_test_values():
    """All twelve to the last printed digit (0.1 nT, 0.01°), and the change over a year."""
    y, h, la, lo = TEST[:, :4].T
    e = geo.earth_field(la, lo, 1e3 * h, y)
    for k, name in enumerate("XYZHF"):
        assert np.max(np.abs(1e9 * e[name] - TEST[:, 4 + k])) < 0.0501, name
    for k, name in enumerate("ID"):
        assert np.max(np.abs(e[name] - TEST[:, 9 + k])) < 0.00501, name
    later = geo.earth_field(la, lo, 1e3 * h, y + 1.0)
    for k, name in enumerate("XYZ"):
        assert np.max(np.abs(1e9 * (later[name] - e[name]) - TEST[:, 11 + k])) < 0.0501, name


def test_the_coefficients_are_the_published_file():
    data = (Path(geo.__file__).parent / "data" / "WMM2025.COF").read_bytes()
    assert hashlib.sha256(data).hexdigest() == geo.COF_SHA256 == "06791cd95faba7bdf4a709808f2715a53fe689b29c23b9886bc2196fa9b3eb13"
    epoch, c = geo._coefficients()
    assert epoch == 2025.0 and c[0, 1, 0] == -29351.8 and c[1, 1, 1] == 4545.4 and np.count_nonzero(c[0]) == 90
    assert np.array_equal(np.nonzero(c[0].any(axis=1))[0], np.arange(1, 13))


def test_another_file_of_coefficients_is_refused(tmp_path, monkeypatch):
    """The recordings' keys read the engine's ``*.py`` only: other coefficients must come with a change of the module."""
    src = Path(geo.__file__).parent / "data" / "WMM2025.COF"
    monkeypatch.setattr(geo, "__file__", str(tmp_path / "geomagnetic.py"))
    (tmp_path / "data").mkdir()
    cof = tmp_path / "data" / "WMM2025.COF"
    try:
        geo._coefficients.cache_clear()
        cof.write_bytes(src.read_bytes().replace(b"\n", b"\r\n"))  # a checkout with Windows line ends: the same numbers
        assert geo._coefficients()[1][0, 1, 0] == -29351.8
        geo._coefficients.cache_clear()
        cof.write_bytes(src.read_bytes().replace(b"-29351.8", b"-29351.9"))
        with pytest.raises(RuntimeError) as e:
            geo.earth_field(55.75, 37.62)
        assert e.value.code == "geomagnetic.changed_file"
    finally:
        geo._coefficients.cache_clear()


def test_the_package_carries_the_file():
    import tomllib
    p = Path(__file__).resolve().parents[1] / "pyproject.toml"
    if not p.exists():
        pytest.skip("no pyproject.toml beside the tests")
    globs = tomllib.loads(p.read_text())["tool"]["setuptools"]["package-data"]["lfphys"]
    root = p.parent / "lfphys"
    assert any(f.name == "WMM2025.COF" for g in globs for f in root.glob(g))


def test_against_igrf14():
    """The designs' places (IGRF-14, end of 2026: Moscow H 16.65, Z 50.47, Nicosia 28.22, 36.90 µT): within 0.03."""
    for la, lo, H, Z in ((55.75, 37.62, 16.65, 50.47), (35.17, 33.36, 28.22, 36.90)):
        e = geo.earth_field(la, lo, 0.0, 2026.98)
        assert 1e6 * e["H"] == pytest.approx(H, abs=0.03) and 1e6 * e["Z"] == pytest.approx(Z, abs=0.03)
    m = geo.earth_field(55.75, 37.62, 150.0, 2027.0)
    assert isinstance(m["H"], float)
    assert (1e6 * m["H"], 1e6 * m["Z"], m["D"], m["I"]) == pytest.approx((16.645, 50.452, 12.16, 71.74), abs=6e-3)


def _cartesian(P):
    """B in geocentric axes (x to 0° E, z to the north pole) at Cartesian places, through the geodetic coordinates."""
    a, f = 6378137.0, 1 / 298.257223563
    e2 = f * (2 - f)
    p, lon = np.hypot(P[:, 0], P[:, 1]), np.arctan2(P[:, 1], P[:, 0])
    phi = np.arctan2(P[:, 2], p * (1 - e2))
    for _ in range(8):
        N = a / np.sqrt(1 - e2 * np.sin(phi) ** 2)
        phi = np.arctan2(P[:, 2] + e2 * N * np.sin(phi), p)
    N = a / np.sqrt(1 - e2 * np.sin(phi) ** 2)
    h = p * np.cos(phi) + P[:, 2] * np.sin(phi) - a * a / N
    e = geo.earth_field(np.degrees(phi), np.degrees(lon), h, 2026.0)
    s, c, sl, cl = np.sin(phi), np.cos(phi), np.sin(lon), np.cos(lon)
    north, east = np.stack([-s * cl, -s * sl, c], -1), np.stack([-sl, cl, 0 * sl], -1)
    down = -np.stack([c * cl, c * sl, s], -1)
    return e["X"][:, None] * north + e["Y"][:, None] * east + e["Z"][:, None] * down


def test_it_is_a_potential_field():
    """div B = 0 and curl B = 0 in Cartesian coordinates, 300 km up: a wrong rotation from the geocentric to the
    geodetic vertical, a wrong power of a/r or a sign of one component would show."""
    rng = np.random.default_rng(1)
    u = rng.normal(size=(12, 3))
    u /= np.linalg.norm(u, axis=1)[:, None]
    d = 2e4
    J = np.zeros((12, 3, 3))
    for k in range(3):
        E = np.eye(3)[k] * d
        f = lambda s: _cartesian(6.67e6 * u + s * E)                            # noqa: B023, E731
        J[:, :, k] = (8 * (f(1) - f(-1)) - (f(2) - f(-2))) / (12 * d)
    size = np.max(np.abs(J), axis=(1, 2))
    assert np.max(np.abs(np.trace(J, axis1=1, axis2=2)) / size) < 1e-6
    assert np.max(np.abs(J - np.swapaxes(J, 1, 2)) / size[:, None, None]) < 1e-6


def test_poles_and_meridians():
    """At a pole nothing is divided by zero: the vector is the limit along every meridian."""
    for s in (90.0, -90.0):
        a, b, near = geo.earth_field(s, 0.0), geo.earth_field(s, 90.0), geo.earth_field(s * (1 - 1e-9), 0.0)
        assert (a["X"], a["Y"], a["Z"]) == pytest.approx((near["X"], near["Y"], near["Z"]), rel=1e-6)
        assert b["Z"] == pytest.approx(a["Z"], rel=1e-14) and b["H"] == pytest.approx(a["H"], rel=1e-12)
    assert geo.earth_field(90.0, 90.0)["X"] == pytest.approx(-geo.earth_field(90.0, 0.0)["Y"], rel=1e-9)
    g = geo.earth_field(np.zeros((2, 3)), [0.0, 180.0, 360.0])
    assert g["F"].shape == (2, 3) and np.allclose(g["F"][:, 0], g["F"][:, 2], rtol=1e-14)
    assert geo.earth_field(10, 200)["F"] == pytest.approx(geo.earth_field(10, -160)["F"], rel=1e-14)


def test_refusals():
    for args in ((91, 0), (0, 361), (0, -181), (0, 0, -2e3), (0, 0, 9e5), (math.nan, 0), ([0, 95], 0), ("N", 0),
                 (0, None)):
        with pytest.raises(ValueError) as e:
            geo.earth_field(*args)
        assert code_of(e.value) == "geomagnetic.bad_input"
    for year in (2024.99, 2030.01, math.nan, "now", [2026.0, 2031.0]):
        with pytest.raises(ValueError) as e:
            geo.earth_field(0, 0, 0, year)
        assert code_of(e.value) == "geomagnetic.outside_epoch"
    assert data_of(e.value)["year"] == 2031.0 and geo.earth_field(0, 0, 0, 2030.0)["F"] > 0
    assert geo.earth_field(0, 0, -1e3)["F"] > geo.earth_field(0, 0, 850e3)["F"] > 0             # the calculator's range
    for h in (-1000.1, 850_000.1):
        with pytest.raises(ValueError) as e:
            geo.earth_field(0, 0, h)
        assert code_of(e.value) == "geomagnetic.bad_input"
    e = geo.earth_field(10.0, 20.0)
    for junk in (None, "abc", 3.0, [1, 2, 3], {}, {**e, "Z": None}, {**e, "X": "north"}, {**e, "Y": math.nan}):
        with pytest.raises(ValueError) as r:
            geo.lab_vector(junk)
        assert code_of(r.value) == "geomagnetic.bad_input"


def test_the_error_model():
    """NOAA's page «Accuracy, Limitations, and Error Model» of WMM2025: X 137, Y 89, Z 141, H 133, F 138 nT, I 0.20°."""
    assert geo.SIGMA == {"X": 137e-9, "Y": 89e-9, "Z": 141e-9, "H": 133e-9, "F": 138e-9, "I": 0.20}


def test_the_benchs_vector():
    """x to the east: north lies along y; a needle turned to B points north and down in the northern hemisphere."""
    e = geo.earth_field(55.75, 37.62, 150.0, 2027.0)
    assert np.allclose(geo.lab_vector(e), [e["Y"], e["X"], -e["Z"]], atol=1e-20)
    assert np.allclose(geo.lab_vector(e, 0.0), [e["X"], -e["Y"], -e["Z"]], atol=1e-20)
    v = geo.lab_vector(e, e["D"])                                               # x along the compass needle
    assert np.allclose(v, [e["H"], 0.0, -e["Z"]], atol=1e-18)
    assert np.allclose(mf.Uniform(v).B((1.0, 2.0, 3.0)), v)
    many = geo.lab_vector(geo.earth_field([0.0, 10.0], 0.0), 30.0)
    assert many.shape == (2, 3) and np.allclose(np.linalg.norm(many, axis=1), geo.earth_field([0.0, 10.0], 0.0)["F"])
    # S29's card: 5 A up a long wire in Moscow, B = 0 at 60.1 mm to the west
    f = mf.Field([mf.Filament([[0, 0, -1e4], [0, 0, 1e4]], 5.0), mf.Uniform([0.0, e["H"], 0.0])])
    assert np.linalg.norm(f.B((-0.0601, 0, 0))) < 2e-3 * e["H"]
