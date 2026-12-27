# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Hall probes (``theories.models.instruments_magnetic``, AB3 S29, step E-MAG-B): the component along the element, its mean over the
element against exact integrals, one error per device and range, the compensation, the digit, the band, the refusals."""

import math

import numpy as np
import pytest

from lfphys.codes import code_of
from lfphys.theories.models import instruments_magnetic as M

X, Y, Z = np.eye(3)


def _probe(**kw):
    return M.HallProbe(kw.pop("key", "ld_5240381"), **{"offset": 0.0, **kw})


def test_the_printed_values():
    for key in ("ld_5240382", "ld_5240381"):
        row = M.INSTRUMENTS[key]
        assert row["data"]["ranges"] == (0.01, 0.03, 0.1, 0.3, 1.0)
        assert "±2 % plus 0.5 % of the range" in str(row["values"]) and (row["data"]["gain"], row["data"]["zero"]) == (0.02, 0.005)
        assert "up to 1000 mT" in str(row["values"]) and row["data"]["compensation"] == 1.0
    assert M.INSTRUMENTS["ld_5240382"]["data"]["elements"] == ("axial",)


def test_the_component_along_the_element():
    """Axial: B·stem; tangential: B·normal; a stem turned by an angle: the cosine; a tilted element: towards the other direction; the
    sign follows the stem; the normal is taken across the stem."""
    B = np.array([3e-3, -2e-3, 1e-3])
    assert _probe().component(B, stem=X) == pytest.approx(3e-3, rel=1e-14)
    assert _probe().component(B, stem=-2 * X) == pytest.approx(-3e-3, rel=1e-14)
    assert _probe(element="tangential").component(B, stem=X, normal=Y) == pytest.approx(-2e-3, rel=1e-14)
    assert _probe(element="tangential").component(B, stem=X, normal=Z + 5 * X) == pytest.approx(1e-3, rel=1e-13)
    for d in (10.0, 30.0, 90.0):
        c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
        assert _probe().component([5e-3, 0, 0], stem=(c, s, 0)) == pytest.approx(5e-3 * c, abs=1e-17)
        assert _probe(tilt=d).component(B, stem=X, normal=Y) == pytest.approx(3e-3 * c - 2e-3 * s, rel=1e-13)
        assert _probe(tilt=d, element="tangential").component(B, stem=X, normal=Y) == pytest.approx(-2e-3 * c + 3e-3 * s, rel=1e-13)


def test_the_mean_over_the_element():
    """B_x = b(1 + αx² + βyz + γx⁴ + δy²): the mean over 3 mm along the stem and 1 mm across it in closed form (three Gauss points are
    exact to the fifth degree), for a stem along x and along y."""
    a, d, g = 4e4, 3e4, 7e8
    B = lambda P: 1e-3 * (1 + a * P[..., 0] ** 2 + 1e5 * P[..., 1] * P[..., 2] + g * P[..., 0] ** 4 + d * P[..., 1] ** 2)[..., None] * np.array([1.0, 1.0, 0.0])
    l, t = 3e-3, 1e-3
    along = lambda u, w: 1e-3 * (1 + a * u * u / 12 + g * u ** 4 / 80 + d * w * w / 12)
    assert _probe().component(B, at=(0, 0, 0), stem=X) == pytest.approx(along(l, t), rel=1e-12)
    assert _probe().component(B, at=(0, 0, 0), stem=Y) == pytest.approx(along(t, l), rel=1e-12)
    x0 = 2e-3
    assert _probe(size=(0.0, 0.0)).component(B, at=(x0, 0, 0), stem=X) == pytest.approx(1e-3 * (1 + a * x0 ** 2 + g * x0 ** 4), rel=1e-12)


def test_one_error_per_device_and_range():
    """The same serial number is the same device; its readings of 3 and 6 mT have one gain error (their difference over 3 mT) and one zero
    error, both within the printed bounds, on every range; another range or number has others; over many devices the errors fill
    the bounds."""
    e = {}
    for n in (1, 2):
        for r in (0.01, 0.1):
            p, q = (_probe(serial=n, range=r) for _ in range(2))
            assert (p.gain_error, p.zero_error) == (q.gain_error, q.zero_error)
            lo, hi = (p.read(np.array([b, 0, 0])).value for b in (3e-3, 6e-3))
            assert (hi - lo) / 3.0 - 1 == pytest.approx(p.gain_error, abs=1e-12)
            assert 2 * lo - hi == pytest.approx(1e3 * p.zero_error, abs=1e-12)
            e[n, r] = (p.gain_error, p.zero_error / r)
    assert len({v for v in e.values()}) == 4
    g = np.array([(p.gain_error, p.zero_error) for p in (_probe(serial=n) for n in range(300))])
    assert 0.019 < np.abs(g[:, 0]).max() <= 0.02 and 0.0475e-3 < np.abs(g[:, 1]).max() <= 0.05e-3
    assert abs(g[:, 0].mean()) < 0.003 and abs(g[:, 1].mean()) < 0.0075e-3 and g[:, 1].min() < -0.045e-3 < 0.045e-3 < g[:, 1].max()


def test_the_band_contains_the_field_and_not_an_uncompensated_zero():
    """200 devices on the ranges ±10 and ±100 mT, compensated in zero field: the true component lies within shown ± band; not
    compensated, the 0.3 mT zero does not (10 mT range) and the reading says so. The compensation takes both zeros off, the 0.3 mT and the device's
    own error, and leaves the gain error alone."""
    rng = np.random.default_rng(5)
    for n in range(200):
        r = (0.01, 0.1)[n % 2]
        b = rng.uniform(-0.97, 0.97) * r
        p = M.HallProbe("ld_5240382", range=r, serial=n)
        assert p.offset == 0.3e-3
        raw = p.read([b, 0, 0])
        assert raw.flags[0] == "not_compensated"
        p.compensate()
        q = p.read([b, 0, 0])
        assert q.flags == () and q.shown - q.err_low <= 1e3 * b <= q.shown + q.err_high
        assert q.value == pytest.approx(1e3 * (1 + p.gain_error) * b, abs=1e-12)
        if raw.shown is not None:
            assert raw.value - q.value == pytest.approx(0.3 + 1e3 * p.zero_error, abs=1e-12)
    p = M.HallProbe("ld_5240382")
    q = p.read([0.0, 0, 0])
    assert q.shown == 0.3 and q.shown - q.err_low > 0


def test_a_compensated_probe_shows_zero():
    """LD's «0» button: the field it was pressed in reads exactly 0 when it is read again, on every range and for every device, and the band still
    has the maker's 0.5 % of the range (what of it is left the maker does not say). The button reaches 1000 mT on every range."""
    B = np.array([0.4e-3, 0, 0])
    for r in M.INSTRUMENTS["ld_5240382"]["data"]["ranges"]:
        for n in range(1, 9):
            p = M.HallProbe("ld_5240382", range=r, serial=n)
            assert p.zero_error != 0
            p.compensate(B)
            q = p.read(B)
            assert (q.value, q.shown, q.flags) == (0.0, 0.0, ()) and q.err_high > 1e3 * 0.005 * r
    p = M.HallProbe("ld_5240382", range=0.01, serial=3)      # the pole's field taken off on the most sensitive range
    p.compensate([0.5, 0, 0])
    assert p.read([0.502, 0, 0]).value == pytest.approx(2 * (1 + p.gain_error), rel=1e-9)
    with pytest.raises(ValueError) as e:
        p.compensate([1.03, 0, 0])
    assert code_of(e.value) == "instrument.bad_setting"


def test_the_compensation_takes_the_field_that_is_there():
    """Compensated in the Earth's field (45 µT along the stem) a coil's 2 mT reads 2 mT; turned round afterwards the Earth's field comes
    back twice."""
    earth = np.array([45e-6, 0, 0])
    p = M.HallProbe("ld_5240382")
    p.compensate(earth)
    assert p.read(earth + [2e-3, 0, 0]).value == pytest.approx(2.0, rel=1e-12)
    assert p.read(earth, stem=-X).value == pytest.approx(-0.09, rel=1e-9)
    with pytest.raises(ValueError) as e:
        p.compensate([1.2, 0, 0])
    assert code_of(e.value) == "instrument.bad_setting"


def test_digit_text_and_overload():
    p = _probe()                                           # ±10 mT, a digit of 5 µT
    q = p.read([1.2337e-3, 0, 0])
    assert (q.shown, q.text, q.unit, q.range, q.resolution) == (1.235, "1.235", "mT", 10.0, pytest.approx(0.005))
    assert q.err_low == pytest.approx((0.02 * 1.2337 + 0.05 + 0.0025) / 0.98, rel=1e-12)
    assert _probe(range=0.03).read([0.02e-3, 0, 0]).text == "0.015" and _probe(range=1.0).read([0.1234, 0, 0]).text == "123.5"
    assert _probe().read([-1e-6, 0, 0]).text == "0.000"
    over = p.read([10.1e-3, 0, 0])
    assert (over.shown, over.text, over.err_low, over.flags) == (None, "OL", None, ("not_compensated", "overload"))
    p.compensate([5e-3, 0, 0])
    assert p.read([14e-3, 0, 0]).shown == pytest.approx(9.0)  # the range counts after the compensation


def test_refusals():
    f = lambda P: 0 * P
    for bad in (lambda: M.HallProbe("ld_1"), lambda: _probe(range=0.02), lambda: M.HallProbe("ld_5240382", element="tangential"),
                lambda: _probe(gain_error=0.03), lambda: _probe(zero_error=1e-3), lambda: _probe(tilt=float("nan")),
                lambda: _probe(element="tangential").component([1, 0, 0], stem=X), lambda: _probe(tilt=5.0).component([1, 0, 0], stem=X),
                lambda: _probe(element="tangential").component([1, 0, 0], stem=X, normal=X), lambda: _probe().component([1, 0, 0], stem=0 * X),
                lambda: _probe(serial=-1), lambda: _probe(serial=1.5), lambda: _probe(serial=True), lambda: _probe().component(f), lambda: _probe().component([1.0, 0.0]), lambda: _probe().read([float("nan"), 0, 0])):
        with pytest.raises(ValueError) as e:
            bad()
        assert code_of(e.value) == "instrument.bad_setting"
