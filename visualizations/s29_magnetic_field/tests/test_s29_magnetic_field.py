# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S29's benches (design ``lfphys/sources/explore_AB3_2026-12-25_design.md`` Part B; RULES.md §10): the side to which the
needle's pole goes by the cross product, its rest by a torque summed here, the rules a student reads it with; the map, the
filings and the lines round a current against closed forms written here, the Earth's switch on all three together; the coil
against the turns' closed form; the magnets' forces against charge sheets summed here, their history, the refusal; what the
balance shows in every way of its use; the electromagnet's branches and where it lets go; the coil over the magnet; every
column and every law of the five lab parts; the captions', the hints' and the READMEs' numbers (EN and RU).

The tests named «built» read the atlases and the recordings of a private build (``site/record.py --world
s29_magnetic_field``) named by ``LFVIZ_S29_ATLAS=<its folder>``: every point's checks, the lab's readings as the build
gives them, its sizes, its recordings."""

import gzip
import importlib.util
import json
import math
import os
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "site"))
import atlas as A  # noqa: E402

from lfphys.core.em import magnetic_field as mf  # noqa: E402
from lfphys.i18n import english  # noqa: E402
from lfphys.theories.models import iron_core as ic  # noqa: E402
from lfviz import expr, headless, protocol, registry  # noqa: E402
from lfviz.errors import Refusal  # noqa: E402
from s29_magnetic_field import b_card as BF  # noqa: E402
from s29_magnetic_field import b_core as BI  # noqa: E402
from s29_magnetic_field import b_magnets as BM  # noqa: E402
from s29_magnetic_field import lab as LB  # noqa: E402
from s29_magnetic_field import viz as VZ  # noqa: E402
from s29_magnetic_field.engine import card as F  # noqa: E402
from s29_magnetic_field.engine import coil as C  # noqa: E402
from s29_magnetic_field.engine import core as I  # noqa: E402
from s29_magnetic_field.engine import kit as K  # noqa: E402
from s29_magnetic_field.engine import magnets as G  # noqa: E402
from s29_magnetic_field.engine import maps as M  # noqa: E402
from s29_magnetic_field.engine import needle as N  # noqa: E402

V = "s29_magnetic_field"
ATLAS_DIR = os.environ.get("LFVIZ_S29_ATLAS")
SPECS = {s["id"]: s for s in registry.atlases_of(registry.load(V))}
NO_ATLAS = "LFVIZ_S29_ATLAS=<recordings folder of a private build>"
README = {lang: " ".join((HERE.parents[1] / f).read_text(encoding="utf-8").split())
          for lang, f in (("en", "README.md"), ("ru", "README.ru.md"))}
MU0, G0 = 4e-7 * math.pi, 9.80665


def _in_readmes(s):
    """A number's English form in README.md and the Russian one (the decimal comma) in README.ru.md."""
    return s in README["en"] and s.replace(".", ",") in README["ru"]


def _run(preset, **over):
    """A world: (sim, header, [(message, blobs)]); in every one a reading and the value it is compared with have one unit."""
    p, errs = VZ.SCHEMA.resolve(preset, over)
    assert not errs, errs
    msgs = []
    sim = VZ.Simulation(p, 1, lambda m, b=None: msgs.append((m, b or {})))
    h, _b = sim.header()
    sim.after_header()
    unit = {m["id"]: english(m["unit"]) for m in h["measurables"]}
    assert all(unit[m["ref"]] == unit[m["id"]] for m in h["measurables"] if "ref" in m), unit
    return sim, h, msgs


def _checks(msgs):
    return {m["id"]: m for m, _b in msgs if m["type"] == "check"}


def _ok(c):
    return c.get("info") or (c["ok"] if "ok" in c else abs(c["rel"]) <= c["tol"])


def _data(msgs, what):
    return next(b for m, b in msgs if m["type"] == "data" and m["what"] == what)


def _rows(sim):
    out = []
    for x in sim.axis_values():
        sim.advance(x)
        out.append(sim.frame()[0])
    return out


def _text(h):
    return " ".join(english(a) for a in h["approximations"])


def _polylines(b):
    xy = 1e-5 * b["xy"].reshape(-1, 2).astype(float)
    return [xy[i:j] for i, j in zip(b["first"][:-1], b["first"][1:])]


# --- the needle --------------------------------------------------------------------------------------------------------
def _piece(P, a, b, cur):
    """B (T) of a straight piece a → b at the places P (n, 3): µ₀I/4π · (cos α₁ + cos α₂)/ρ along the current × the way."""
    e = (b - a) / np.linalg.norm(b - a)
    r = P - a
    along = r @ e
    rho = r - np.outer(along, e)
    d2 = np.sum(rho * rho, 1)
    L = np.linalg.norm(b - a)
    k = along / np.sqrt(d2 + along ** 2) + (L - along) / np.sqrt(d2 + (L - along) ** 2)
    return (MU0 * cur / (4 * math.pi) * k / d2)[:, None] * np.cross(e, rho)


def _torque(phi, way, cur, d, place, length=0.05):
    """The torque per moment (T, clockwise from above) on a flat rhombus magnetised evenly, at the angle ``phi`` (rad): its
    poles are spread evenly over its two halves, so every piece of it at s from the pivot counts with |s|; the wire's pieces
    summed here."""
    x, w = np.polynomial.legendre.leggauss(40)
    s = np.concatenate([0.25 * length * (x + 1), -0.25 * length * (x + 1)])
    w = np.concatenate([w, w]) * np.abs(s)
    m = np.array([math.sin(phi), math.cos(phi), 0.0])
    c = N.path(way, d)
    B = sum(_piece(np.outer(s, m), a, b, cur) for a, b in zip(c, [*c[1:], c[0]])) + [0.0, K.horizontal(place), 0.0]
    return float(np.sum(w * (B[:, 0] * m[1] - B[:, 1] * m[0])) / np.sum(w))


def _tapped(way, cur, d=0.03, place="moscow", needle="50"):
    return N.deg(N.still(way, cur, d, place, needle)["tapped"])


@pytest.mark.parametrize("place", ["moscow", "nicosia"])
def test_the_side_the_pole_goes_to(place):
    """Oersted's lesson: seen from above, the north pole goes to the side of (the current) × (the way from the wire to the
    needle): over it, 3 A to the north, to the west (−); under it to the east (+); reversed with the current. At rest, after
    taps, at the first turn of the swing, in every point's own drawn arrow."""
    for way, h in (("over", 1), ("under", -1), ("beside", 1), ("lead_under", 1)):
        for cur in (3.0, -3.0, 1.0, -5.0):
            east = np.cross([0, math.copysign(1.0, cur), 0], [0, 0, -h])[0]  # the current's direction × (needle − wire)
            assert abs(east) == 1.0 and east == -h * math.copysign(1.0, cur)
            assert math.copysign(1.0, _tapped(way, cur, place=place)) == east, (way, cur)
            assert math.copysign(1.0, N.at_centre(way, cur, 0.03)[0]) == east
    for way, cur, east in (("over", 3.0, -1), ("under", 3.0, 1), ("over", -3.0, 1), ("under", -3.0, -1)):
        sim, h, msgs = _run("needle", wire=way, amps=cur, place=place)
        assert all(_ok(c) for c in _checks(msgs).values())
        assert math.copysign(1.0, h["bench"]["Bw"][0]) == east
        p = np.array(h["bench"]["path"])
        assert p[1][1] > p[0][1] and (p[0][2] > 0) == (way == "over") and abs(p[0][2]) == 0.03  # the wire's own order: north
        sim.advance(1.0)
        first = sim.frame()[0]["meas"]["phi"]
        sim.advance(200.0)
        rest = sim.frame()[0]["meas"]["rest"]
        assert first * east > 20 and rest * east > 20, (way, cur, first, rest)


def test_the_check_of_the_side_can_fail(monkeypatch):
    real = N.at_centre
    monkeypatch.setattr(N, "at_centre", lambda way, cur, d: -real(way, cur, d))
    _s, _h, msgs = _run("needle")
    assert not _ok(_checks(msgs)["side"])


def test_the_needle_s_rest_by_a_torque_summed_here():
    """The tapped needle stands where the torque of the pieces of the wire and of the Earth on its rhombus, summed here,
    is zero; the pivot's band is where that torque is no more than the pivot's."""
    for way, cur, d, place, needle in (("over", 3.0, 0.03, "moscow", "50"), ("under", -5.0, 0.02, "nicosia", "100"),
                                       ("beside", 3.0, 0.03, "moscow", "50"), ("lead_under", 3.0, 0.03, "moscow", "50"),
                                       ("across", 3.0, 0.03, "moscow", "50"), ("across", -5.0, 0.03, "moscow", "50")):
        L = K.NEEDLES[needle]
        s = N.still(way, cur, d, place, needle)
        assert abs(_torque(s["tapped"], way, cur, d, place, L)) < 1e-10, (way, cur)  # of 16.6 µT
        lo, hi = N.band_at(s["bands"], s["tapped"])
        t = K.pivot().torque_per_moment
        assert t == pytest.approx(K.horizontal("moscow") * math.sin(math.radians(1.3)), rel=1e-9)
        assert _torque(lo, way, cur, d, place, L) == pytest.approx(t, rel=1e-3)
        assert _torque(hi, way, cur, d, place, L) == pytest.approx(-t, rel=1e-3)


def test_the_needle_s_numbers():
    """§S29.5.3, Lab 1: 20.8, 35.4, 45.4, 58.0° at 1, 2, 3, 5 A, in Nicosia 12.9, 32.5, 45.0° at 1, 3, 5 A; 62.7, 58.0, 47.4,
    27.7° at 2, 3, 5, 10 cm; the long needle's rule; the leads near the wire; the wire across."""
    assert 1e6 * K.horizontal("moscow") == pytest.approx(16.65, abs=0.005)  # the lab's own H in its formula
    assert [round(-_tapped("over", i), 1) for i in (1.0, 2.0, 3.0, 5.0)] == [20.8, 35.4, 45.4, 58.0]
    assert [round(-_tapped("over", i, place="nicosia"), 1) for i in (1.0, 3.0, 5.0)] == [12.9, 32.5, 45.0]
    assert [round(-_tapped("over", 5.0, d), 1) for d in (0.02, 0.03, 0.05, 0.10)] == [62.7, 58.0, 47.4, 27.7]

    def low(needle):
        return [100 * (1 - abs(N.tangent_rule(N.still("over", i, 0.03, "moscow", needle)["tapped"], "moscow"))
                             / abs(N.at_centre("over", i, 0.03)[0])) for i in (1.0, 2.0, 3.0, 5.0)]  # of the wire's own field
    assert low("50") == pytest.approx([4, 10, 14.5, 19], abs=0.6) and low("100") == pytest.approx([13, 25, 33, 41], abs=0.6)
    q = [abs(N.tangent_rule(N.still("over", 5.0, d, "moscow", "50")["tapped"], "moscow")) / (MU0 * 5 / (2 * math.pi * d))
         for d in (0.02, 0.03, 0.05, 0.10)]
    assert [round(v, 2) for v in q] == [0.65, 0.80, 0.90, 0.87]
    b = float(np.linalg.norm(N.at_centre("over", 5.0, 0.10)[:2])) / N.endless(5.0, 0.10)
    assert b == pytest.approx(0.894, abs=0.02)  # 0.894 = l/√(l² + d²) for the wire alone, its leads take a little off
    assert [round(-_tapped(w, 3.0), 1) for w in ("beside", "lead_under")] == [6.7, 58.3]
    assert [round(_tapped("across", i), 1) for i in (1.0, 3.0, 5.0)] == [0.5, 0.9, 1.2]
    assert [round(_tapped("across", -i), 1) for i in (1.0, 2.0)] == [-0.9, -3.0]
    assert round(_tapped("across", -3.0)) == -130
    # … and without taps the pivot already holds it where it has hardly turned
    assert round(N.deg(N.swung("across", -3.0, 0.03, "moscow", "50").rest)) == -10 and _in_readmes("−10")


def test_a_very_short_needle():
    """Far from the wire the tapped 50 mm needle stands along the whole field at its middle, as the tangent rule takes it; near
    the wire it stays behind. The wire's field with its leads, and an endless wire's."""
    for d, near in ((0.02, False), (0.10, True)):
        sim, _h, _m = _run("needle", amps=5.0, dist_cm=100 * d)
        sim.advance(1.0)
        m = sim.frame()[0]["meas"]
        c = N.path("over", d)
        B = sum(_piece(np.zeros((1, 3)), a, b, 5.0) for a, b in zip(c, [*c[1:], c[0]]))[0]
        rule = math.degrees(math.atan2(B[0], K.horizontal("moscow") + B[1]))
        assert m["Bw"] == pytest.approx(1e6 * np.hypot(B[0], B[1]), rel=1e-4)
        assert m["endless"] == pytest.approx(100.0 / (100 * d), rel=1e-4)  # 20·I/d: 5 A
        assert (abs(m["tapped"] - rule) < 0.5) == near and abs(m["tapped"]) < abs(rule), (d, rule, m)


def fixed_(a: float) -> float:
    """An angle (rad) as the readouts give it (degrees, two places)."""
    return round(math.degrees(a), 2)


def test_the_first_swing_and_the_rest():
    """3 A over it: the first turn at −92.2° after 1.06 s, where the field's work by the torque summed here is the friction's;
    back to −3.6°; rest at −45.9° after 28.6 s, between the band's two ends 44.6 and 46.2°; every rest on the way is inside its
    band. Reversed from there it rests on the other side; then the current off."""
    s = N.swung("over", 3.0, 0.03, "moscow", "50")
    (t1, a1), (_t2, a2) = s.turns[:2]
    assert (round(N.deg(a1), 1), round(t1, 2), round(N.deg(a2), 1)) == (-92.2, 1.06, -3.6)
    x, w = np.polynomial.legendre.leggauss(30)
    work = 0.5 * a1 * sum(wi * _torque(0.5 * a1 * (xi + 1), "over", 3.0, 0.03, "moscow") for xi, wi in zip(x, w))
    assert work == pytest.approx(K.pivot().torque_per_moment * abs(a1), rel=2e-3)
    assert N.deg(s.rest) == pytest.approx(-45.85, abs=0.03) and s.rest_time == pytest.approx(28.6, abs=0.1)
    lo, hi = N.band_at(N.still("over", 3.0, 0.03, "moscow", "50")["bands"], s.rest)
    assert [round(-N.deg(v), 1) for v in (hi, lo)] == [44.6, 46.2] and lo <= s.rest <= hi
    sim, _h, msgs = _run("needle")
    f = sim.frame()[0]  # the current is being switched on: nothing it brings about has a value yet
    assert f["meas"]["phi"] == 0.0 and "meas_note" not in f
    assert all(f["meas"][k] is None for k in ("rest", "t_rest", "tapped", "hold_lo", "hold_hi"))
    sim.advance(20.0)
    f = sim.frame()[0]
    assert f["meas"]["tapped"] == -45.42 and all(f["meas"][k] is None and english(f["meas_note"][k]) == "still swinging"
                                                 for k in ("rest", "t_rest", "hold_lo", "hold_hi"))
    assert not [m for m, _b in msgs if m["type"] == "event"]
    sim.advance(28.7)
    f = sim.frame()[0]["meas"]
    assert f["rest"] == f["phi"] == -45.85 and f["t_rest"] == pytest.approx(28.56, abs=0.03) and f["tapped"] == -45.42
    assert (f["hold_lo"], f["hold_hi"]) == (fixed_(lo), fixed_(hi)) and f["hold_lo"] < f["rest"] < f["tapped"] < f["hold_hi"]
    ev = [m for m, _b in msgs if m["type"] == "event"]
    assert len(ev) == 1 and ev[0]["kind"] == "rest" and english(ev[0]["text"]) == "the needle rests at -45.8°"
    nl = N.nd.Needle(0.05)
    worn = N.nd.rests(nl, N.nd.torque(nl, N.field("over", 3.0, 0.03, "moscow")), K.pivot(5.0))
    b = N.band_at([(r.lo, r.hi, r.stable) for r in worn], math.radians(-45.4))
    assert [round(-N.deg(v), 1) for v in b[::-1]] == [42.4, 48.5]


def test_oersted_s_stages():
    """The recording's needle starts every stage where it rested before; west, east, back, east under the wire, hardly at all
    across."""
    st = N.story()
    assert [(s["way"], s["I"]) for s in st] == [q[:2] for q in N.STAGES]
    for a, b in zip(st, st[1:]):
        assert b["swing"].start == a["swing"].rest and b["t0"] == pytest.approx(a["t1"])
        assert a["swing"].rest_time <= a["t1"] - a["t0"]
    r = [N.deg(s["swing"].rest) for s in st]
    assert r[1] < -44 and r[2] > 44 and abs(r[3]) < 1.3 and r[5] > 44 and abs(r[6]) < 1.3 and abs(r[8]) < 1.5
    sim, h, msgs = _run("oersted")
    assert _ok(_checks(msgs)["margin"]) and len(h["bench"]["stages"]) == 9
    sim.advance(36.0)
    assert sim.frame()[0]["stage"] == 2
    for s in h["bench"]["stages"]:  # the arrow that is drawn is the wire's own, and it stands to the side of the pole
        if s["I"] and s["way"] != "across":
            up = s["path"][0][2] > 0
            assert math.copysign(1, s["Bw"][0]) == (-1 if up else 1) * math.copysign(1, s["I"])


# --- the card ----------------------------------------------------------------------------------------------------------
def _wire_B(P, cur, earth):
    """The straight 40 cm wire up through the card's middle and the Earth's field to the north, written here."""
    r = np.hypot(P[:, 0], P[:, 1])
    b = MU0 * cur / (2 * math.pi * r) * 0.2 / np.sqrt(0.2 ** 2 + r * r)
    return np.stack([-b * P[:, 1] / r, b * P[:, 0] / r + (K.horizontal("moscow") if earth else 0.0)], 1)


def _turns_B(P, cur, places, a=0.04):
    """Round turns about the x axis, summed as 360 short pieces each (B in the plane z = 0)."""
    ph = (np.arange(360) + 0.5) / 360 * 2 * math.pi
    q = np.stack([0 * ph, a * np.cos(ph), a * np.sin(ph)], 1)
    dl = np.stack([0 * ph, -a * np.sin(ph), a * np.cos(ph)], 1) * 2 * math.pi / 360
    out = np.zeros((len(P), 3))
    for x0 in places:
        r = np.column_stack([P, np.zeros(len(P))])[:, None, :] - (q + [x0, 0, 0])[None]
        out += np.sum(np.cross(dl[None], r) / np.linalg.norm(r, axis=2)[..., None] ** 3, axis=1)
    return MU0 * cur / (4 * math.pi) * out[:, :2]


def _whole(source, P, cur, earth):
    if source == "wire":
        return _wire_B(P, cur, earth)
    places = [0.0] if source == "loop" else (np.arange(30) - 14.5) * 0.15 / 30
    return _turns_B(P, cur, places) + [0.0, K.horizontal("moscow") if earth else 0.0]


def _map(msgs, h):
    b = _data(msgs, "map")
    n = [round(v / h["bench"]["step"]) for v in h["bench"]["half"]]
    size, ang = M.unpack(b["lb"], b["dir"])
    shape = (2 * n[1] + 1, 2 * n[0] + 1)
    x, y = (h["bench"]["step"] * np.arange(-k, k + 1) for k in n)
    X, Y = np.meshgrid(x, y)
    return np.column_stack([X.ravel(), Y.ravel()]), size, ang, shape


@pytest.mark.parametrize("source", ["wire", "loop", "coil"])
@pytest.mark.parametrize("cur, earth", [(10.0, "on"), (-10.0, "off"), (-20.0, "on"), (0.5, "off")])
def test_the_card_s_three_pictures_show_one_field(source, cur, earth):
    """The compasses and the probe (the map), the filings and the lines, each against the field written here with the Earth's in
    it or not: the map at every node outside the conductor; the filings, where the field is strong, turned along it; the
    lines along it at every piece."""
    sim, h, msgs = _run("card", source=source, amps=cur, earth=earth)
    assert all(_ok(c) for c in _checks(msgs).values()), _checks(msgs)
    on = earth == "on"
    P, size, ang, _shape = _map(msgs, h)
    if source == "wire":
        clear = np.hypot(P[:, 0], P[:, 1]) > 2.5e-3
    else:
        places = [0.0] if source == "loop" else (np.arange(30) - 14.5) * 0.15 / 30
        clear = np.min([np.hypot(P[:, 0] - x, np.abs(P[:, 1]) - 0.04) for x in places], axis=0) > 3.5e-3
    B = _whole(source, P[clear], cur, on)
    assert np.isfinite(size[clear]).all() and size[clear] == pytest.approx(np.hypot(B[:, 0], B[:, 1]), rel=2e-3)
    assert np.abs(np.angle(np.exp(1j * (ang[clear] - np.arctan2(B[:, 1], B[:, 0]))))).max() < 2e-3
    k = int(np.argmin(np.hypot(P[:, 0], P[:, 1])))
    assert np.isnan(size[k]) == (source == "wire")  # inside the wire there is no value
    xy = 1e-5 * _data(msgs, "places")["xy"].reshape(-1, 2)
    th = np.asarray(_data(msgs, "rods")["angle"], float) / 256 * math.pi
    assert len(th) == 3000 and np.abs(xy[:, 0]).max() <= 0.09 and np.abs(xy[:, 1]).max() <= 0.06
    far = np.hypot(xy[:, 0], xy[:, 1]) > 3e-3 if source == "wire" else np.abs(np.abs(xy[:, 1]) - 0.04) > 4e-3
    B = _whole(source, xy[far], cur, on)
    b, off = np.hypot(B[:, 0], B[:, 1]), np.abs(np.sin(th[far] - np.arctan2(B[:, 1], B[:, 0])))
    strong, weak = b > 4 * F.half_field(30), b < 0.25 * F.half_field(30)
    assert abs(cur) < 10 or strong.sum() >= 3  # (at 0.5 A without the Earth's field no filing here is held strongly, no line drawn round the wire; the map must be right all the same)
    if strong.any():
        assert np.mean(off[strong] < math.sin(math.radians(10))) > 0.9, (source, np.mean(off[strong] < 0.17))
    if weak.sum() > 200:
        assert np.mean(np.cos(2 * np.arcsin(off[weak]))) < 0.25
    got = sim.frame()[0]["meas"]
    all_ = np.abs(np.sin(th - np.arctan2(*_whole(source, np.where(np.abs(xy) < 1e-9, 1e-9, xy), cur, on).T[::-1])))
    assert got["turned"] == pytest.approx(100 * np.mean(all_ <= math.sin(math.radians(10))), abs=1.5)
    assert got["random"] == pytest.approx(100 / 9, abs=0.06)
    n = 0
    for q in _polylines(_data(msgs, "lines")):
        mid, d = 0.5 * (q[1:] + q[:-1]), np.diff(q, axis=0)
        near = np.hypot(mid[:, 0], mid[:, 1]) > 4e-3 if source == "wire" else np.abs(np.abs(mid[:, 1]) - 0.04) > 6e-3
        ok = near & (np.hypot(*d.T) > 1.5e-3)
        if not ok.any():
            continue
        B = _whole(source, mid[ok], cur, on)
        c = np.sum(B * d[ok], 1) / np.hypot(*B.T) / np.hypot(*d[ok].T)
        assert c.min() > 0.985, (source, c.min())  # along the field, and in its own direction
        n += ok.sum()
    assert n > 60 or abs(cur) < 1


def test_the_earth_s_switch_is_one_for_all_three():
    """Off: the field round the wire is the same in every direction for the compasses, the lines are circles; on: the
    three change together."""
    _s, h1, m1 = _run("card", amps=5.0)
    _s, h0, m0 = _run("card", amps=5.0, earth="off")
    for what in ("map", "rods", "lines"):
        a, b = _data(m1, what), _data(m0, what)
        assert any(len(a[k]) != len(b[k]) or np.any(a[k] != b[k]) for k in a), what
    P, size, ang, _ = _map(m0, h0)
    r = np.hypot(*P.T)
    ok = r > 3e-3
    round_ = np.angle(np.exp(1j * (ang[ok] - np.arctan2(P[ok, 1], P[ok, 0]) - math.pi / 2)))
    assert np.abs(round_).max() < 1e-3
    for q in _polylines(_data(m0, "lines")):
        assert np.ptp(np.hypot(*q.T)) < 1.2e-4
    # with it a compass 5 cm from the wire stands up to asin(H/B) off the circle: 56° at 5 A, and beyond 6 cm the wire is weaker
    H = K.horizontal("moscow")
    P, size, ang, _ = _map(m1, h1)
    r = np.hypot(*P.T)
    ok = np.abs(r - 0.05) < 1e-3
    turn = np.degrees(np.abs(np.angle(np.exp(1j * (ang[ok] - np.arctan2(P[ok, 1], P[ok, 0]) - math.pi / 2)))))
    b = MU0 * 5 / (2 * math.pi * 0.05) * 0.2 / math.hypot(0.2, 0.05)
    assert 40 < turn.max() < math.degrees(math.asin(min(1.0, H / b))) + 6
    assert "as in Moscow" in english(VZ.SCHEMA.by_id["earth"].options[0][1]) if hasattr(VZ.SCHEMA, "by_id") else True
    assert "alike" in _text(h1) and "alike" in _text(h0) and "no real card is without it" in _text(h0)


def test_the_circles_stand_at_equal_steps_of_the_flux():
    """Round the wire alone the lines' density is the strength: between neighbouring circles runs the same flux, the same at
    every current (at 5 A each radius twice the one before it, less by the wire's finite length); twice the current, twice
    the lines."""
    count = {}
    for cur in (5.0, 10.0, -20.0):
        _s, _h, msgs = _run("card", amps=cur, earth="off")
        r = sorted(max(np.hypot(*q.T)) for q in _polylines(_data(msgs, "lines")) if np.allclose(q[0], q[-1], atol=2e-5))
        flux = [MU0 * abs(cur) / (2 * math.pi) * (math.asinh(0.2 / a) - math.asinh(0.2 / b)) for a, b in zip(r, r[1:])]
        assert r[0] == pytest.approx(5e-3, abs=2e-5) and np.ptp(flux) < 0.01 * flux[0], cur
        assert flux[0] == pytest.approx(MU0 * 5 / (2 * math.pi) * math.log(2), rel=5e-3)
        count[cur] = len(r)
    assert count[10.0] == pytest.approx(2 * count[5.0], abs=1) and count[-20.0] == pytest.approx(4 * count[5.0], abs=3)
    _s, h, _m = _run("card")
    assert "same step at every current" in _text(h)
    _s, h, _m = _run("card", source="coil")
    assert "direction only" in _text(h)


@pytest.mark.parametrize("cur", [5.0, -10.0])
def test_the_lines_with_the_earth_s_field_stand_at_equal_steps_too(cur):
    """The wire's lines in the whole field are level lines of ψ(x, y) = µ₀I/2π·arsinh(h/r) − H·x, written here (the flux
    past a unit of height across the card): each at a whole number of the steps the circles stand at, and every level that
    crosses the west–east line through the wire inside the picture is drawn."""
    _s, _h, msgs = _run("card", amps=cur)
    H = K.horizontal("moscow")

    def psi(x, y=0.0, h=H):
        return MU0 * cur / (2 * math.pi) * np.arcsinh(0.2 / np.hypot(x, y)) - h * np.asarray(x, float)
    step, zero = MU0 * 5 / (2 * math.pi) * (math.asinh(0.2 / 5e-3) - math.asinh(0.2 / 10e-3)), psi(5e-3, h=0.0)
    got = set()
    for q in _polylines(_data(msgs, "lines")):
        k = (psi(*q.T) - zero) / step
        assert np.ptp(k) < 0.03 and abs(k.mean() - round(k.mean())) < 0.01, k.mean()
        got.add(round(k.mean()))
    want = set()
    for side in (-1, 1):
        v = (psi(side * np.linspace(5e-3, 0.0899, 4000)) - zero) / step
        want |= set(range(math.ceil(v.min() + 0.02), math.floor(v.max() - 0.02) + 1))
    assert want <= got and len(want) >= 5, (sorted(want), sorted(got))


@pytest.mark.parametrize("source", ["loop", "coil"])
@pytest.mark.parametrize("cur, earth", [(5.0, "on"), (10.0, "on"), (-10.0, "on"), (20.0, "on"), (10.0, "off")])
def test_no_line_ends_in_empty_space(source, cur, earth):
    """A line of B has no end: a drawn one stops only at the card's edge, in a turn's copper or where it has come back to itself,
    and it does not run beside itself before that. Without the Earth's field the closed ones go round once."""
    _s, h, msgs = _run("card", source=source, amps=cur, earth=earth)
    turns = [0.0] if source == "loop" else h["bench"]["places"]
    wire, lines, middle = 0.5 * h["bench"]["d"], _polylines(_data(msgs, "lines")), 0
    for q in lines:
        way = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
        loop = np.hypot(*(q[0] - q[-1])) < 3e-5
        for k in (0, -1):
            edge = 0.09 - abs(q[k][0]) < 1e-4 or 0.06 - abs(q[k][1]) < 1e-4
            copper = min(math.hypot(q[k][0] - x, abs(q[k][1]) - 0.04) for x in turns) < wire + 6e-4
            far = np.abs(way - way[k]) > 6e-3
            itself = loop or far.any() and np.hypot(*(q[far] - q[k]).T).min() < 2.5e-3  # (its corners stand up to 2 mm apart)
            # (a closed line that leaves the card and comes back is two pieces: they meet where it was begun)
            goes_on = any(o is not q and min(np.hypot(*(o[e] - q[k])) for e in (0, -1)) < 3e-5 for o in lines)
            assert edge or copper or itself or goes_on, (source, cur, earth, 1e3 * q[k])
        for i in range(1, len(q) - 1):  # nor does it retrace itself
            back = way[i] - way > 9e-3
            if loop:
                back &= way - way[i] + way[-1] > 9e-3
            assert not back.any() or np.hypot(*(q[back] - q[i]).T).min() > 1e-3, (source, cur, earth, 1e3 * q[i])
        if loop and earth == "off":
            around = [np.ptp(np.unwrap(np.arctan2(q[:, 1] - s * 0.04, q[:, 0] - x))) for x in turns for s in (1, -1)]
            assert max(around) < 2.02 * math.pi
        middle += abs(q[:, 1]).min() < 0.03 and np.ptp(q[:, 0]) > 0.05
    assert len(lines) >= 8 and middle >= 3, (len(lines), middle)
    if earth == "on":  # the Earth's field has lines everywhere: no part of the card's northern and southern edges is left empty
        ink = np.vstack([a + (b - a) * np.linspace(0, 1, 8)[:, None] for q in lines for a, b in zip(q, q[1:])])
        for e in (-0.06, 0.06):
            far = [np.hypot(*(ink - (x, e)).T).min() for x in np.arange(-0.085, 0.086, 0.005)]
            assert max(far) < 0.012, (source, cur, e, 1e3 * max(far))
    said = "a line of B has no end" in _text(h)
    assert said == (earth == "on") and ("wind round the turn" in _text(h)) == said


def test_what_a_tap_does():
    """The half-order fields and how far from the wire they reach, by the wire's closed form; the band of the tap's assumed
    20 ms; more taps reach farther; without a tap only friction's threshold; what the drawer says of it."""
    b = [1e3 * F.half_field(n) for n in (0, 10, 30, 100)]
    assert b == pytest.approx([1.509, 0.161, 0.0931, 0.0509], rel=5e-3)
    for cur, want in ((5.0, 10.7), (10.0, 21.4), (20.0, 42.1)):
        m = _run("card", amps=cur)[0].frame()[0]["meas"]
        assert m["reach"] == pytest.approx(want, abs=0.06) and m["reach_lo"] < m["reach"] < m["reach_hi"]
        r = 1e-3 * m["reach"]
        assert MU0 * cur / (2 * math.pi * r) * 0.2 / math.hypot(0.2, r) == pytest.approx(1e-3 * m["half"], rel=6e-3)
    m = _run("card", amps=10.0)[0].frame()[0]["meas"]
    assert [m["reach_lo"], m["reach_hi"]] == pytest.approx([10.7, 42.1], abs=0.1)  # a hop twice as short, twice as long
    m = _run("card", amps=20.0, taps=0)[0].frame()[0]
    assert m["meas"]["reach"] == pytest.approx(2.65, abs=0.02) and english(m["meas_note"]["reach_lo"]) == "no taps"
    # at 5 and 10 A no place outside the copper has that field: no distance, and the reason with the field at the surface
    for cur in (5.0, -10.0, 10.0):
        sim, h, msgs = _run("card", amps=cur, taps=0)
        f, b = sim.frame()[0], MU0 * abs(cur) / (2 * math.pi * 2e-3)
        assert b < 1e-3 * f["meas"]["half"] and f["meas"]["reach"] is None
        assert english(f["meas_note"]["reach"]) == f"nowhere: at the wire's surface B is only {1e3 * b:.2f} mT"
        assert 10.5 < f["meas"]["turned"] < 13  # … and the filings lie as they were thrown
    label = {q["id"]: (english(q["label"]), english(q["unit"])) for q in _run("card")[1]["measurables"]}
    assert label["half"] == ("Half of the full order where B is above", "mT")
    assert label["reach"] == ("… that is, up to this far from the middle of the wire", "mm")
    # the two thresholds, each with its own distance (READMEs): one rod begins to turn, half of the full order
    one = F.fil.Filing().threshold()
    for b, mT, mm in ((one, "1.14", "3.5"), (F.half_field(0), "1.51", "2.65")):
        assert f"{1e3 * b:.2f}" == mT and f"{1e3 * F.reach(20.0, b):.3g}" == mm and _in_readmes(f"{mT} ") and _in_readmes(f"{mm} "), mT
    r = np.random.default_rng(2).uniform(-math.pi / 2, math.pi / 2, 4000)  # the same by rods thrown at random
    f = F.fil.Filing()
    th = f.slide(r, np.full(4000, F.half_field(10)))
    for _ in range(10):
        th = f.slide(f.hop(th, np.full(4000, F.half_field(10)), F.HOP), np.full(4000, F.half_field(10)))
    assert np.mean(np.cos(2 * th)) == pytest.approx(0.5, abs=0.03)
    t = _text(_run("card")[1])
    assert "assumed; no source gives it" in t and "here there are none" in t and "chains" in t
    t = _text(_run("card", taps=0)[1])
    assert "a rod begins to turn only" in t and "above 1.14 mT" in t and "0.4–2.6 mT" in t and "half of the full order only in the stronger field" in t


def test_what_the_leads_would_do():
    """The drawer: at 5 A a return wire 0.5 m away turns a compass 5 cm from the wire by up to some 20° (the design's 56° to
    the circle becomes 78° for a return to the east)."""
    H = K.horizontal("moscow")
    a = np.linspace(0, 2 * math.pi, 721)[:-1]
    P = 0.05 * np.stack([np.cos(a), np.sin(a)], 1)
    B0, worst = _wire_B(P, 5.0, True), 0.0
    for q in ((0.5, 0), (-0.5, 0), (0, 0.5), (0, -0.5)):
        B = B0 + _wire_B(P - q, -5.0, False)
        worst = max(worst, np.degrees(np.abs(np.angle((B[:, 0] + 1j * B[:, 1]) / (B0[:, 0] + 1j * B0[:, 1])))).max())
    assert 15 < worst < 25 and H > 0, worst
    assert "by up to some 20°" in _text(_run("card")[1])


def test_the_card_s_readings():
    for source, want in (("wire", 0.1 * 0.2 / math.hypot(0.2, 0.02)), ("loop", 1e3 * MU0 * 10 / 0.08),
                         ("coil", 1e3 * float(np.linalg.norm(_turns_B(np.zeros((1, 2)), 10.0, (np.arange(30) - 14.5) * 5e-3))))):
        m = _run("card", source=source)[0].frame()[0]["meas"]
        assert m["at"] == pytest.approx(want, rel=2e-4), source
        assert m["formula"] == pytest.approx({"wire": 0.1, "loop": 0.157080, "coil": 2.51327}[source], rel=1e-4)
        assert (m["reach"] is None) == (source != "wire")


def test_a_probe_inside_the_wire_has_no_value():
    f = F.source("wire", 10.0)
    m = F.card_map(f)
    k = tuple(np.argwhere(np.hypot(*np.meshgrid(m["x"], m["y"])) < 1e-9)[0])
    assert m["inside"][k] and m["inside"].sum() == 1
    for name in ("loop", "coil"):  # and at no node of the other two pictures but in a turn's copper
        m = F.card_map(F.source(name, 10.0))
        x, y = np.meshgrid(m["x"], m["y"])
        turns = [0.0] if name == "loop" else (np.arange(30) - 14.5) * 0.15 / 30
        copper = np.min([np.hypot(x - q, np.abs(y) - 0.04) for q in turns], axis=0) < 0.5 * (K.LOOP if name == "loop" else K.COIL)["wire"]
        assert np.array_equal(m["inside"], copper) and np.array_equal(np.isnan(m["B"][..., 0]), copper), name


# --- the coil ----------------------------------------------------------------------------------------------------------
def _axis(L, cur, x):
    s = (np.arange(30) - 14.5) * L / 30
    return 1e3 * float(np.sum(0.5 * MU0 * cur * 0.04 ** 2 / (0.04 ** 2 + (x - s) ** 2) ** 1.5))


def test_the_coil_against_its_turns():
    """B at every place of the axis by the turns' closed form written here; the sign with the current; the long coil's value and
    the shares; at the end about half."""
    for L in (10.0, 15.0, 40.0):
        for cur in (10.0, -4.0):
            sim, h, msgs = _run("coil", length_cm=L, amps=cur)
            assert all(_ok(c) for c in _checks(msgs).values())
            rows = [f["meas"] for f in _rows(sim)]
            assert [r["x"] for r in rows] == pytest.approx([0.5 * k for k in range(61)])
            for r in rows:
                assert r["B"] == pytest.approx(_axis(0.01 * L, cur, 0.01 * r["x"]), rel=6e-6)
                assert r["long"] == pytest.approx(1e3 * MU0 * 30 * cur / (0.01 * L), rel=6e-6)
                assert r["share"] == pytest.approx(100 * r["B"] / r["long"], rel=1e-4)
                assert r["middle"] == pytest.approx(100 * r["B"] / rows[0]["B"], rel=1e-4)
            end = next(r for r in rows if r["x"] == 0.5 * L)["middle"]
            assert end == pytest.approx({10.0: 59.4, 15.0: 54.7, 40.0: 50.7}[L], abs=0.06)
            assert h["bench"]["curve"] == [r["B"] for r in rows] and len(h["bench"]["places"]) == 30
            assert h["bench"]["places"][0] == pytest.approx(-0.01 * L * 14.5 / 30, abs=1e-6)


def test_the_coil_s_lines_run_along_its_field():
    _s, h, msgs = _run("coil", length_cm=20.0)
    places, n = np.array(h["bench"]["places"]), 0
    for q in _polylines(_data(msgs, "lines")):
        assert np.abs(q[:, 0]).max() < 0.3201 and np.abs(q[:, 1]).max() < 0.0901
        mid, d = 0.5 * (q[1:] + q[:-1]), np.diff(q, axis=0)
        ok = (np.abs(np.abs(mid[:, 1]) - 0.04) > 9e-3) & (np.hypot(*d.T) > 2e-3)
        if ok.any():
            B = _turns_B(mid[ok], 1.0, places)
            c = np.sum(B * d[ok], 1) / np.hypot(*B.T) / np.hypot(*d[ok].T)
            assert c.min() > 0.98
            n += ok.sum()
    assert n > 100
    # the coil's two halves are alike: every line has its image on the other side of the axis, one lies on it
    key = lambda q: tuple(np.round(1e4 * q).astype(int).ravel() + 0)
    lines = _polylines(_data(msgs, "lines"))
    have, images = {key(q) for q in lines}, {key(q * (1.0, -1.0)) for q in lines}
    assert have == images and len(have) == len(lines) >= 13
    sides = [np.sign(np.round(1e4 * q[:, 1].mean())) for q in lines]
    assert sides.count(1.0) == sides.count(-1.0) >= 6 and sides.count(0.0) == 1


def test_ways_of_part_4():
    """§S29.5.3 Lab 4: µ₀ by the long coil's formula 0.781, 0.882, 0.929, 0.966, 0.981 of the true one, by √(L² + D²) 1.000; the
    probe turned 10° and 30°: 0.985 and 0.866 of these; not zeroed: 0.3 mT more at every current; the tangential sensor: 0."""
    mu = 0.4 * math.pi
    for L, want in ((10.0, 0.781), (15.0, 0.882), (20.0, 0.929), (30.0, 0.966), (40.0, 0.981)):
        _st, rows = _table("coil", length_cm=L)
        k = {x: LB.slope0([r[x] for r in rows], [r["B"] for r in rows]) / mu for x in ("h", "hd")}
        assert (k["h"], k["hd"]) == pytest.approx((want, 1.000), abs=1.6e-3), L  # read to the probe's digit, 0.005 mT
        assert _in_readmes(f"{want:.3f}")
    base = _table("coil")[1]
    for held, q in (("tilt10", math.cos(math.radians(10))), ("tilt30", math.cos(math.radians(30)))):
        r = _table("coil", set_probe=held)[1]
        assert r[-1]["B"] / base[-1]["B"] == pytest.approx(q, abs=2e-3), held
    raw = _table("coil", set_probe="raw")[1]
    assert [a["B"] - b["B"] for a, b in zip(raw, base)] == pytest.approx([0.3] * 11, abs=1e-6)
    x, y = [r["h"] for r in raw], [r["B"] for r in raw]
    # not zeroed: through zero the line is too steep, 0.882 µ₀ and 0.3 mT·Σh/Σh²; with a free start the slope is the right one
    assert LB.slope0(x, y) / mu == pytest.approx(0.882 + 0.3 * sum(x) / sum(v * v for v in x) / mu, abs=2e-3)
    assert float(np.polyfit(x, y, 1)[0]) == pytest.approx(0.882 * mu, abs=2e-3)
    assert max(abs(r["B"]) for r in _table("coil", set_probe="tangential")[1]) < 1e-9
    off = _table("coil", length_cm=10.0, set_spot="off2")[1][-1]
    assert off["x"] == 2.0 and off["B"] / _table("coil", length_cm=10.0)[1][-1]["B"] == pytest.approx(0.940, abs=2e-3)
    end = _table("coil", length_cm=10.0, set_spot="end")[1][-1]
    assert end["x"] == 5.0 and end["B"] == pytest.approx(_axis(0.10, 10.0, 0.05), rel=2e-3)
    for r in base:
        # (half of the probe's digit, 0.005 mT, over a small current is a wide share)
        assert r["m"] == pytest.approx(0.882 * mu, abs=2e-3 + 0.0026 / r["h"]) if r["I"] else math.isnan(r["m"])
    for f in _rows(_run("coil_lab")[0]):  # the maker's accuracy, ±2 % of the reading ± 0.5 % of 10 mT
        assert f["meas"]["err"] == pytest.approx(0.02 * abs(f["meas"]["shown"]) + 0.05, abs=6e-4)


# --- the magnets -------------------------------------------------------------------------------------------------------
def _sheets(ends_a, ends_b, axis):
    """The force along ``axis`` on b's pole faces in the field of a's: charge sheets J of 15 × 6 mm summed as 30 × 12 points
    each; an end is (its middle, J with its sign)."""
    u, v = np.meshgrid((np.arange(30) + 0.5) / 30 * 0.015 - 0.0075, (np.arange(12) + 0.5) / 12 * 0.006 - 0.003)
    f = np.stack([0 * u, u, v], -1).reshape(-1, 3)
    dA, total = 0.015 * 0.006 / len(f), 0.0
    for ca, Ja in ends_a:
        for cb, Jb in ends_b:
            r = (f + cb)[:, None, :] - (f + ca)[None]
            total += Ja * Jb * dA * dA * float(np.sum(r[..., axis] / np.linalg.norm(r, axis=2) ** 3)) / (4 * math.pi * MU0)
    return total


@pytest.mark.parametrize("arrangement, gap", [("ns", 10.0), ("nn", 10.0), ("ns", 30.0), ("alike", 10.0), ("opposite", 20.0)])
def test_the_force_by_charge_sheets(arrangement, gap):
    """A neodymium bar is magnetised almost evenly: the force from its pole faces alone, summed here with J from the bar's own
    moment, is the engine's within 1 %; its sign: unlike poles pull (+), like ones push (−)."""
    bars = G.pair("ndfeb", arrangement, gap)
    ends = []
    assert np.subtract(bars[1].centre, bars[0].centre) == pytest.approx(
        [0.060 + 1e-3 * gap, 0, 0] if arrangement in ("ns", "nn") else [0, 0.015 + 1e-3 * gap, 0], abs=1e-9)
    for b in bars:
        J = MU0 * float(b.moment[0]) / (0.006 * 0.015 * 0.060)
        ends.append([(np.array(b.centre) + [s * 0.03, 0, 0], s * J) for s in (1, -1)])
    k = 0 if arrangement in ("ns", "nn") else 1
    want = -_sheets(ends[0], ends[1], k)
    got = G.force(bars, arrangement)
    assert got == pytest.approx(want, rel=0.012) and (got > 0) == (arrangement in ("ns", "opposite"))


def test_the_magnets_numbers():
    """§S29.5.3 Lab 2 and 5.2 at 10 mm, recomputed: N to S, N to N for the first time and after they were pushed together;
    side by side; the far field of the moment."""
    want = {("alnico", "ns"): 2.20, ("alnico", "nn"): -1.64, ("alnico", "nn_after"): -1.29, ("alnico", "alike"): -1.97,
            ("ferrite", "ns"): 0.461, ("ferrite", "nn"): -0.458, ("ferrite", "nn_after"): -0.449,
            ("ndfeb", "ns"): 5.41, ("ndfeb", "nn"): -5.38, ("ndfeb", "nn_after"): -5.38, ("ndfeb", "alike"): -3.19}
    for (m, a), f in want.items():
        assert float(f"{G.force(G.pair(m, a, 10.0), a):.3g}") == f, (m, a)
        assert _in_readmes(f"{abs(f):.3g}" if m != "alnico" else f"{abs(f):.2f}"), (m, a)
    for m, moment in (("alnico", 4.312), ("ferrite", 1.626), ("ndfeb", 5.568)):
        assert G.moment(G.fresh(m)) == pytest.approx(moment, abs=1.1e-3), m
    assert G.beyond((G.fresh("alnico"),))[1] == pytest.approx(2.123e-3, abs=1e-6)


def test_the_history_control():
    """What pushing like poles together costs a bar: AlNiCo weaker for good, ferrite by a little, neodymium by nothing; the two
    «first time» points of one gap and the bar taken away; the pulled pair is not hurt."""
    def left(m, a, g):
        return 100 * G.left(G.pair(m, a, g)[0]) / G.moment(G.fresh(m))
    assert left("alnico", "nn_after", 10.0) == pytest.approx(93.3, abs=0.06)
    assert left("alnico", "nn", 10.0) == pytest.approx(97.3, abs=0.06)
    assert 98.0 < left("ferrite", "nn_after", 10.0) < 99.9 and left("ndfeb", "nn_after", 10.0) == pytest.approx(100, abs=1e-6)
    assert left("alnico", "ns", 10.0) == pytest.approx(100, abs=0.01)
    away = G.pair("alnico", "nn_after", 0.0)
    assert len(away) == 1 and 100 * G.moment(away[0]) / G.moment(G.fresh("alnico")) == pytest.approx(93.3, abs=0.06)
    assert len(G.pair("alnico", "nn", 0.0)) == 1
    assert G.moment(G.pair("alnico", "nn", 0.0)[0]) == G.moment(G.fresh("alnico"))
    f = {a: abs(G.force(G.pair("alnico", a, 10.0), a)) for a in ("ns", "nn", "nn_after")}
    assert 0.77 < f["nn_after"] / f["nn"] < 0.80 and f["nn"] < f["ns"]


def test_the_nearest_like_poles():
    """Like poles of the neodymium bars end to end below 2 mm are refused with the reason: there their field comes to the end
    of the maker's curve; no other point of the screen's grid is; the history's nearest distance is told to the view."""
    screen = next(s for s in VZ.SCREENS if s["id"] == "magnets")
    pair, gap, mat = screen["controls"]
    refused = []
    for a in pair["values"]:
        for g in gap["sets"]["gap_mm"]:
            for m in mat["values"]:
                p = {**VZ.SCHEMA.resolve("magnets", {})[0], "pair": a, "gap_mm": g, "material": m}
                try:
                    VZ.Simulation.check_params(p)
                except Refusal as e:
                    refused.append((a, g, m))
                    assert "2 mm" in english(e.reason if hasattr(e, "reason") else e.args[0])
    assert refused == [("nn", 1.0, "ndfeb"), ("nn_after", 1.0, "ndfeb")]
    assert [G.near(m, a) for m in ("alnico", "ndfeb") for a in ("nn_after", "alike_after")] == [1.0, 1.0, 2.0, 1.0]
    lowest = min(float(np.min(b.H)) for b in G.pair("ndfeb", "nn", 5.0))
    assert -860e3 < lowest < -400e3
    for bad in ({"material": "steel"}, {"pair": "cross"}, {"gap_mm": 200.0}):
        with pytest.raises(Refusal):
            VZ.Simulation.check_params({**VZ.SCHEMA.resolve("magnets", {})[0], **bad})


@pytest.mark.parametrize("arrangement, material", [("ns", "ferrite"), ("nn", "ferrite"), ("opposite", "ferrite"), ("nn", "alnico"), ("ns", "alnico")])
def test_the_magnets_picture(arrangement, material):
    """The bars lie where the force was computed, their north poles as the lines leave them; the map is the bars' field at
    the card; the filings are turned along it; every line runs along the field in the middle plane, out of a north pole."""
    sim, h, msgs = _run("magnets", pair=arrangement, material=material)
    assert all(_ok(c) for c in _checks(msgs).values())
    bench, bars = h["bench"], sim.bars
    a, b = bench["bars"]
    if arrangement == "opposite":
        assert (b["c"][1] - a["c"][1] - 0.015) == pytest.approx(0.010, abs=1e-6)
    else:
        assert (b["c"][0] - a["c"][0] - 0.060) == pytest.approx(0.010, abs=1e-6) and a["c"][1] == b["c"][1] == 0
    assert [q["north"] % 360 for q in (a, b)] == [0, 0 if arrangement == "ns" else 180]
    f = mf.Field(list(bars))
    P, size, ang, _ = _map(msgs, h)
    B = f.B(np.column_stack([P, np.full(len(P), bench["above"])]))
    assert bench["above"] == 0.006 and size == pytest.approx(np.hypot(B[:, 0], B[:, 1]), rel=1e-3, abs=4e-8)
    xy, th = 1e-5 * _data(msgs, "places")["xy"].reshape(-1, 2), np.asarray(_data(msgs, "rods")["angle"], float) / 256 * math.pi
    Bx, By = f.B(np.column_stack([xy, np.full(len(xy), 0.006)]))[:, :2].T
    q = np.hypot(Bx, By)  # between them a rod that lands askew is held by friction: up to 45° off where it only just slides
    strong = (q > 0.2e-3) & (q < 0.9e-3) | (q > 4e-3)
    assert np.mean(np.abs(np.sin(th - np.arctan2(By, Bx)))[strong] < 0.1) > 0.95
    starts = 0
    for q in _polylines(_data(msgs, "lines")):
        for s in (a, b):  # a line begins at the northern half of a bar or at the picture's edge
            e = np.array([math.cos(math.radians(s["north"])), math.sin(math.radians(s["north"]))])
            r = q[0] - s["c"][:2]
            if abs(r @ e) < 0.0305 and abs(r @ [-e[1], e[0]]) < 0.0078:
                assert r @ e > -1e-4
                starts += 1
        mid, d = 0.5 * (q[1:] + q[:-1]), np.diff(q, axis=0)
        ok = np.hypot(*d.T) > 2e-3
        ok &= ~f.inside(np.column_stack([mid, 0 * mid[:, 0]]))
        if ok.any():
            B = f.B(np.column_stack([mid[ok], 0 * mid[ok, 0]]))[:, :2]
            assert (np.sum(B * d[ok], 1) / np.hypot(*B.T) / np.hypot(*d[ok].T)).min() > 0.97
    assert starts == 26
    m, t = sim.frame()[0]["meas"], _text(h)
    assert f"here {100 * sim.stand:.0f} % of them would stand" in t and f"{100 * sim.move:.0f} % would stand up or slide" in t
    assert m["move"] == pytest.approx(100 * sim.move, abs=0.06) and sim.stand <= sim.move
    assert "Earth's field is left out here" in t and ("made to order" in t) == (material != "alnico")


@pytest.mark.parametrize("name", ["nn 20", "nn 10", "nn_after 50", "ns 20", "halves", "end2"])
def test_the_magnets_lines_on_both_sides_of_the_axis(name):
    """Bars end to end are alike above and below their axis: every drawn line has its image there. Between like poles the
    line along the axis ends where B vanishes (what it did behind that place only the rounding of the last digits decided), and
    where a pole's face is covered by the other bar no line starts at one edge of the joint alone."""
    arr, _, gap = name.partition(" ")
    bars = G.pair("alnico", arr, float(gap)) if gap else G.pieces("ndfeb", arr)
    lines = G.lines(bars)
    image = lambda q: q * (1.0, -1.0)
    far = lambda p, q: max(np.hypot(*(p[0] - q[0])), np.hypot(*(p[-1] - q[-1])), abs(np.hypot(*np.diff(p, axis=0).T).sum() - np.hypot(*np.diff(q, axis=0).T).sum()))
    assert max(min(far(image(p), q) for q in lines) for p in lines) < 2e-4, name
    axis = [q for q in lines if np.abs(q[:, 1]).max() < 2e-5]
    sides = [np.sign(q[np.argmax(np.abs(q[:, 1])), 1]) for q in lines if not any(q is x for x in axis)]
    assert sides.count(1.0) == sides.count(-1.0) >= 12, name
    if arr.startswith("nn"):
        assert len(axis) == 4  # two to the place without a field, two from outside to the far poles
        assert sum(np.hypot(*q[-1]) < 3e-5 for q in axis) == 2


def test_the_magnets_readouts():
    """AlNiCo, like poles end to end for the first time, 10 mm: the push, the sintered grade's, B 50 mm beyond the right end, the
    bar's moment beside the other one and when it is taken away: each its own number."""
    sim = _run("magnets", pair="nn", gap_mm=10.0, material="alnico")[0]
    m, a = sim.frame()[0]["meas"], sim.bars[0]
    assert (m["force"], m["force2"]) == (-1.64, -1.42)
    B = mf.Field(list(sim.bars)).B((0.005 + 0.060 + 0.050, 0.0, 0.0))[0]  # the pair's middle at 0, half a gap, a bar, 50 mm
    assert m["B50"] == pytest.approx(1e3 * B, rel=5e-3) and m["B50"] < 0  # a south pole's side: B towards the magnet
    one = float(G.fresh("alnico").moment[0])
    alone = 100 * float(G.pm.equilibrate(a.at((0, 0, 0)))[0].moment[0]) / one
    assert m["now"] == pytest.approx(100 * float(a.moment[0]) / one, abs=0.06) and m["left"] == pytest.approx(alone, abs=0.06)
    assert m["now"] < m["left"] - 1.0 and m["left"] == 97.3 and 96.5 < m["left2"] < 100
    assert m["force"] != m["force2"] and abs(m["left2"] - m["left"]) < 1.0


def test_b_beyond_a_pair_with_opposite_poles():
    """Beside such a pair B on the axis has no part along it, but it is there: across it. The readout gives that part and says so;
    of every other set-up it is the part along the axis, and the label says that."""
    for mat, gap, want in (("alnico", 10.0, "1.07"), ("ferrite", 10.0, "0.43"), ("ndfeb", 10.0, "1.47"), ("ferrite", 1.0, None)):
        sim, h, _m = _run("magnets", pair="opposite", gap_mm=gap, material=mat)
        B = 1e3 * mf.Field(list(sim.bars)).B((0.030 + 0.050, 0.0, 0.0))
        assert abs(B[0]) < 1e-9 and abs(B[2]) < 1e-9
        got = sim.frame()[0]["meas"]["B50"]
        assert got == pytest.approx(abs(B[1]), rel=5e-3) and (want is None or f"{got:.2f}" == want)
        label = {q["id"]: english(q["label"]) for q in h["measurables"]}["B50"]
        assert label == "B 50 mm beyond the right end, across the axis (none along it)"
    assert _in_readmes("1.07 mT".replace(" mT", ""))
    for v in ({"pair": "alike"}, {"pair": "nn"}, {"pair": "opposite", "gap_mm": 0.0}):
        sim, h, _m = _run("magnets", material="ferrite", **v)
        b = mf.Field(list(sim.bars)).B((G.east_end(sim.bars) + 0.050, 0.0, 0.0))
        assert sim.frame()[0]["meas"]["B50"] == pytest.approx(1e3 * b[0], rel=5e-3) and abs(b[0]) > 5 * abs(b[1])
        assert {q["id"]: english(q["label"]) for q in h["measurables"]}["B50"] == "B 50 mm beyond the right end, along the axis"
    sim, h, _m = _run("pieces", piece="opposite2")  # Lab part 3: the axial probe reads 0 there, and why stands beside it
    ids = {q["id"]: english(q["label"]) for q in h["measurables"]}
    assert ids["B"] == "B along the axis there" and "which this probe does not feel" in ids["across"]
    for f in _rows(sim):
        m = f["meas"]
        assert m["shown"] == 0 and m["across"] == pytest.approx(1e3 * abs(mf.Field(list(sim.bars)).B((0.030 + 1e-3 * m["dist"], 0, 0))[1]), rel=5e-3)
    at = {f["meas"]["dist"]: f["meas"]["across"] for f in _rows(sim)}
    assert (at[50.0], at[30.0]) == (0.685, 2.83) and _in_readmes("0.685")
    assert all("across" not in {q["id"] for q in _run("pieces", piece=p, material="ferrite")[1]["measurables"]} for p in ("one", "side2"))
    assert "feels the part of B along the magnet's axis only" in _text(h)


def test_the_card_lies_over_every_set():
    """3 mm above the upper faces, for two bars flat on flat too: the map is the field there; as many taps as the drawer says."""
    for piece in ("one", "flat2", "side2"):
        sim, h, msgs = _run("pieces", piece=piece, material="ferrite")
        top = max(b.centre[2] + 0.5 * b.size[0] for b in sim.bars)
        assert h["bench"]["above"] == pytest.approx(top + 0.003, abs=1e-9) == {"flat2": 0.009}.get(piece, 0.006), piece
        P, size, _a, _s = _map(msgs, h)
        B = mf.Field(list(sim.bars)).B(np.column_stack([P, np.full(len(P), top + 0.003)]))
        assert size == pytest.approx(np.hypot(B[:, 0], B[:, 1]), rel=1e-3, abs=4e-8), piece
        assert sim.rods.X[:, 2] == pytest.approx(np.full(3000, top + 0.003), abs=1e-3)  # (a rod's middle lies a little higher)
    assert "3 mm above the bars" in _text(h) and "after 30 taps of 20 ms" in _text(h)
    other = F.fil.settle(mf.Field(list(sim.bars)), 3000, 30, 0.020, 0.0, G.SEED, size=(0.24, 0.16), centre=(0, 0, top + 0.003))
    assert np.array_equal(other.angle, sim.rods.angle)


def test_what_the_magnets_screen_says():
    _s, h, _m = _run("magnets", gap_mm=0.0)
    t = _text(h)
    assert "a hypothesis until a real bar is measured" in t and "sintered Alnico 5" in t
    f = _s.frame()[0]
    assert f["meas"]["force"] is None and english(f["meas_note"]["force"]) == "one bar" and f["meas"]["now"] == 100


def test_where_the_earth_s_field_is_left_out():
    """«nearly everywhere on this card the magnets' own field is the stronger one»: of the nodes of the weakest sets' maps fewer than
    1 in 100 are below the Earth's horizontal field; on the balance it is left out because it is even there."""
    H, low = K.horizontal("moscow"), {}
    sets = {"quarter": G.pieces("ferrite", "quarter"), "half": G.pieces("ferrite", "half"), "opposite2": G.pieces("ferrite", "opposite2"),
            "one": G.pieces("ferrite", "one"), "opposite": G.pair("ferrite", "opposite", 1.0), "alnico": G.pieces("alnico", "quarter")}
    for k, bars in sets.items():
        low[k] = float(np.mean(np.linalg.norm(G.card_map(bars)["B"], axis=-1) < H))
    assert max(low.values()) < 0.01, low
    t = _text(_run("magnets", material="ferrite")[1])
    assert "nearly everywhere on this card the magnets' own field is the stronger one" in t and "to 20 cm" not in t
    assert "an even field turns a magnet but does not pull it" in _text(_run("balance", material="ferrite")[1])


# --- the balance -------------------------------------------------------------------------------------------------------
def test_what_the_balance_shows():
    """A pull takes weight off the pan (−), a push adds to it (+), 1 g for 9.81 mN; the bar that only stood on the block jumps when
    the pull passes its weight, the block without ballast is lifted when it passes theirs; a push beyond 2000 g: no
    number, «overload»; a lifted magnet's weight is what the display then lacks."""
    load = 0.25 + 0.037 + 0.55
    assert BM.weigh(load, -1.0, None) == (pytest.approx(-1e3 / G0, abs=0.006), "stands")
    assert BM.weigh(load, 1.0, None) == (pytest.approx(1e3 / G0, abs=0.006), "stands")
    assert BM.weigh(load, -(load * G0 - 1e-4), None)[1] == "stands"
    s, st = BM.weigh(load, -(load * G0 + 1e-3), None)
    assert st == "jumped" and s == pytest.approx(-1e3 * load, abs=0.006)
    s, st = BM.weigh(load, -0.037 * G0 - 1e-3, 0.037)
    assert st == "jumped" and s == pytest.approx(-37.0, abs=0.006)
    assert BM.weigh(load, -0.037 * G0 + 1e-3, 0.037)[1] == "stands"
    assert BM.weigh(load, (2.0 - load) * G0 + 0.01, None) == (None, "overload")
    assert (K.BLOCK_MASS, K.BALLAST_MASS, K.BAR_MASS["alnico"]) == (0.25, 0.55, 0.037)


@lru_cache(maxsize=None)
def _balance(**v):
    return _rows(_run("balance", **v)[0])


def test_ways_of_part_2():
    """§S29.5.3 Lab 2 (ferrite here: the build's test reads the others): the pull and the push of a pair, the display's sign, the
    loose bar, the block without ballast, no single power of the gap."""
    held, push = _balance(material="ferrite"), _balance(material="ferrite", poles="repel")
    after = _balance(material="ferrite", poles="repel_after")
    assert [f["meas"]["gap"] for f in held] == list(BM.LAB_GAPS)
    for f in held:
        m = f["meas"]
        assert m["force"] > 0 and m["shown"] == pytest.approx(-1e3 * m["force"] / G0, abs=0.006) and m["state"] == 0
    for a, b in zip(push, after):
        assert a["meas"]["force"] < 0 < a["meas"]["shown"] and a["meas"]["shown"] >= b["meas"]["shown"] > 0
    loose = [f["meas"] for f in _balance(material="ferrite", hold="loose")]
    w = 0.0265 * G0
    for m, h in zip(loose, held):
        assert m["state"] == (1 if h["meas"]["force"] > w else 0)
        assert m["shown"] == (pytest.approx(-26.5, abs=0.006) if m["state"] else h["meas"]["shown"])
        assert m["force"] == (None if m["state"] else h["meas"]["force"])  # after the jump the magnets touch: another force
    assert [m["gap"] for m in loose if m["state"]] == [5, 6, 7, 8, 10, 12]
    sim, h, _m = _run("balance", material="ferrite", hold="loose")
    for f, up, whole in zip(_rows(sim), h["bench"]["lift"], held):
        F_ = whole["meas"]["force"]
        assert (up is None) == (f["meas"]["state"] == 0) and (up is None or up == pytest.approx(F_, rel=5e-3))
        assert up is None or english(f["meas_note"]["force"]) == f"not computed after the jump; at this place {F_:.3g} N lifted it"
    tips = "would tip over or turn round under a like pole"
    assert [tips in _text(_run("balance", material="ferrite", hold=a, poles=b)[1])
            for a, b in (("loose", "repel"), ("loose", "repel_after"), ("loose", "attract"), ("held", "repel"))] == [True, True, False, False]
    ends = {f["meas"]["gap"]: f["meas"]["force"] for f in held}
    k = [math.log(ends[a] / ends[b]) / math.log(b / a) for a, b in ((5, 6), (40, 50))]
    assert 1.0 < k[0] < 1.4 and 2.2 < k[1] < 2.6  # neither is 2 and no one is all along
    for hold, kg in (("held", 0.8265), ("no_ballast", 0.2765), ("loose", 0.8265)):  # block, bar, ballast
        b = _run("balance", material="ferrite", hold=hold)[1]["bench"]
        assert b["load"] == pytest.approx(kg, abs=1e-9) and b["ballast"] == (hold != "no_ballast"), hold


def test_ways_of_part_3():
    """§S29.5.3 Lab 3: moments and fields of the nine sets, the cut bar's two poles; every joining undone without a trace but for
    AlNiCo's like-poled pair; ferrite's and neodymium's halves and quarters near their share."""
    one = G.moment(G.fresh("alnico"))
    want = {"one": (1.0, 2.12), "end2": (2.12, 2.56), "side2": (1.76, 3.58), "flat2": (1.55, 3.27), "opposite2": (0.0, 0.0),
            "half": (0.296, 0.996), "halves": (0.663, 1.44), "quarter": (0.0810, 0.369), "taken": (0.910, 1.93)}
    for p, (m, b) in want.items():
        bars = G.pieces("alnico", p)
        got = G.total(bars) / one
        assert got == pytest.approx(m, abs=6e-3 if m > 0.2 else 6e-5), p
        assert 1e3 * G.beyond(bars)[1] == pytest.approx(b, abs=6e-3), p
        assert not m or (_in_readmes(f"{m:.3g}") and _in_readmes(f"{b:.3g}")), p
    for m, half, quarter in (("ferrite", 0.498, 0.248), ("ndfeb", 0.499, 0.248)):
        o = G.moment(G.fresh(m))
        assert G.total(G.pieces(m, "half")) / o == pytest.approx(half, abs=6e-4), m
        assert G.total(G.pieces(m, "quarter")) / o == pytest.approx(quarter, abs=6e-4), m
    assert G.total(G.pieces("ndfeb", "taken")) / G.moment(G.fresh("ndfeb")) == pytest.approx(1, abs=1e-9)
    # a quarter still has a north and a south end: the field leaves one and enters the other
    q, = G.pieces("ferrite", "quarter")
    f = mf.Field([q])
    assert f.B((0.0085, 0, 0))[0] > 1e-3 and f.B((-0.0085, 0, 0))[0] > 1e-3 and f.B((0, 0.0085, 0))[0] < -1e-4


def test_part_3_s_readings():
    """The balance, the ruler and the probe of the pieces: a half weighs and measures half of a bar; the probe shows the field
    along the magnet, with its maker's error."""
    for p, mass, length in (("one", 37.0, 60.0), ("half", 18.5, 30.0), ("quarter", 9.25, 15.0), ("end2", 74.0, 120.0),
                            ("side2", 74.0, 60.0), ("halves", 37.0, 60.0)):
        sim, h, _m = _run("pieces", piece=p, material="alnico" if p == "one" else "ferrite")
        rows = [q["meas"] for q in _rows(sim)]
        m = next(q for q in rows if q["dist"] == 50.0)
        assert (m["mass"], m["length"]) == (mass if p == "one" else pytest.approx(mass * 26.5 / 37, abs=1e-6), length), p
        assert (m["moment2"] is None) == (p != "one")
        if p == "one":  # the sintered bar is counted in fresh bars of its own grade
            assert m["moment"] == m["moment2"] == 1.0
        right = max(b["c"][0] + 0.5 * b["L"] for b in h["bench"]["bars"])
        assert h["bench"]["end"] == pytest.approx(right, abs=1e-6) and h["bench"]["probe"] is True
        f = mf.Field(list(sim.bars))
        for q in rows:
            assert q["B"] == pytest.approx(1e3 * f.B((right + 1e-3 * q["dist"], 0, 0))[0], rel=6e-3), q
            if abs(q["B"]) > 10:  # over the probe's range: no number
                assert q["shown"] is None and q["err"] is None, q
            else:
                assert q["shown"] == pytest.approx(q["B"], abs=6e-3 + 6e-3 * q["B"]) and q["err"] == pytest.approx(0.02 * q["shown"] + 0.05, rel=6e-3), q
    strong = _run("pieces", piece="side2", material="ndfeb")[0]  # beyond the probe's range there is no number
    f = [q for q in _rows(strong) if q["meas"]["dist"] == 30.0][0]
    assert f["meas"]["shown"] is None and f["meas"]["B"] > 10 and "over ±10 mT" in english(f["meas_note"]["shown"])


# --- the electromagnet -------------------------------------------------------------------------------------------------
def test_the_electromagnet_s_branches():
    """The pull at contact is B²A/µ₀ of its two faces of 16 cm²; the current's way up, back and backwards; after 2.5 A the iron pulls
    harder at every current than before it; above 0.99 T the curve is carried on, and the graph is told."""
    sim, h, msgs = _run("core")
    assert _ok(_checks(msgs)["ampere"])
    rows = [f["meas"] for f in _rows(sim)]
    # a point names only the readings its set-up has: there is no yoke, and no B in the iron, before the bar's end
    of = {m["id"]: (english(m["label"]), english(m["unit"]), m.get("ref")) for m in h["measurables"]}
    assert of["pull"][2] == "weight" and of["B"] == ("B in the iron", "T", None) and "alone" not in of
    assert (of["lo"][0], of["hi"][0]) == ("… by the length of the iron's path from", "… to")
    assert all(r["weight"] == pytest.approx(1.88 * G0, abs=2e-3) for r in rows)
    for kind in ("bar", "air"):
        of = {m["id"]: (english(m["label"]), english(m["unit"]), m.get("ref")) for m in _run("core", core=kind)[1]["measurables"]}
        assert of["B"] == ("B 10 mm in front of the end", "mT", "alone") and set(of) == {"amp", "branch", "B", "alone"}
    axis = next(x for x in VZ.SCREENS if x["id"] == "core")["axis"]  # the slider says the current itself, not the way walked
    assert axis["measurable"] == "amp" and rows[-1]["amp"] == -0.4
    amp = [r["amp"] for r in rows]
    top = amp.index(2.5)
    assert amp[0] == 0 and amp[-1] == -0.4 and all(b > a for a, b in zip(amp[:top], amp[1:top + 1]))
    assert all(b < a for a, b in zip(amp[top:], amp[top + 1:]))
    assert sim.axis_values() == pytest.approx([0.0, *np.cumsum(np.abs(np.diff(amp)))], abs=2e-3)  # the way walked
    assert h["bench"]["curve"] == [r["pull"] for r in rows] and h["bench"]["currents"] == amp
    for r, far in zip(rows, h["bench"]["beyond"]):
        assert r["pull"] == pytest.approx(r["B"] ** 2 * 1.6e-3 / MU0, rel=2e-3) and r["mass"] == pytest.approx(r["pull"] / G0, rel=1e-3)
        assert bool(far) == (abs(r["B"]) > 0.99), r
        if r["amp"] == 0:  # at contact, without a current, H = 0 whatever the path's length is: the band would shut
            assert r["lo"] is None and r["hi"] is None
        else:
            assert r["lo"] <= r["pull"] * 1.001 and r["pull"] <= r["hi"] * 1.001 and r["lo"] < r["hi"]
    note = _rows(sim)[0]["meas_note"]
    assert {english(note[k]) for k in ("lo", "hi")} == {"the path plays no part without a current"}
    paper = [f["meas"] for f in _rows(_run("core", core="g0.1")[0])]
    off = [r for r in paper if r["amp"] == 0][-1]
    assert (off["lo"], off["pull"], off["hi"]) == (pytest.approx(28, abs=0.5), pytest.approx(34.2, abs=0.05), pytest.approx(42, abs=0.5))
    assert {r["branch"] for r in rows[:top + 1]} == {0} and rows[top + 1]["branch"] == 1 and rows[-1]["branch"] == 2
    up = {r["amp"]: r["pull"] for r in rows[:top]}
    assert all(r["pull"] > 1.02 * up[r["amp"]] for r in rows[top + 1:] if r["amp"] in up and r["amp"] < 2.3)
    at = {r["amp"]: r for r in rows[:top + 1]}
    off = next(r for r in rows[top + 1:] if r["amp"] == 0)
    assert (round(at[1.0]["pull"]), round(at[2.5]["pull"]), round(off["pull"])) == (1301, 2309, 200)


def test_what_ld_s_own_loop_leaves():
    """After 0.94 A LD's drawn loop leaves 160 N (its remanence 0.354 T on the two faces of 16 cm²), the fitted model 164: the
    caption says LD's, the drawer and the READMEs both. The drawer's words for the band: the path's length, no error."""
    d = ic.LD_LOOP["descending"]
    H = [q[1] for q in d]
    k = next(i for i in range(len(d) - 1) if min(H[i], H[i + 1]) <= 0 <= max(H[i], H[i + 1]))
    (B0, H0), (B1, H1) = d[k], d[k + 1]
    b = B0 + (B1 - B0) * (0 - H0) / (H1 - H0) if H1 != H0 else B0
    assert b == pytest.approx(0.354, abs=1e-3) and b * b * 1.6e-3 / MU0 == pytest.approx(I.drawn_loop(), rel=1e-9)
    assert (round(I.drawn_loop()), round(I.after_loop())) == (160, 164) and VZ.FACTS["loop_off"] == 160
    assert _in_readmes("164 ") and _in_readmes("160")
    t = _text(_run("core")[1])
    assert "with 164 N at contact, LD's own drawn loop with 160 N" in t and "no bound of the error" in t and "409–560 mm" in t
    assert f"itself weighs {1.88 * G0:.1f} N" in t


def test_the_pull_through_a_gap():
    """§S29.6 by the processed engine: at 1 A rising 319, 104, 29.5, 5.57 N at 0.5, 1, 2, 5 mm, and with the current off after
    2.5 A 34.3, 2.27, 0.368, 0.0522 N at 0.1, 0.5, 1, 2 mm."""
    amps = I.way()[1]
    k1, k0 = amps.index(1.0), len(amps) - 1 - amps[::-1].index(0.0)
    for g, want in ((0.5, "319"), (1.0, "104"), (2.0, "29.5"), (5.0, "5.57")):
        assert f"{I.pulls(g)[k1][1]:.3g}" == want and _in_readmes(want), g
    for g, want in ((0.0, "200"), (0.1, "34.2"), (0.5, "2.27"), (1.0, "0.368"), (2.0, "0.0522")):
        assert f"{I.pulls(g)[k0][1]:.3g}" == want and _in_readmes(want), g
    lo, hi = I.pulls(0.1)[k0][2]
    assert (round(lo), round(hi)) == (28, 42)


def test_where_it_lets_go():
    """At the current where the yoke falls the pull is its weight; just before it holds, just after it does not; at contact and
    through paper backwards, through the card still forwards; before B itself is 0."""
    W = 1.88 * G0
    assert I.YOKE_WEIGHT == pytest.approx(W, rel=1e-9)
    for g, mA in ((0.0, -60.5), (0.1, -21.3), (0.5, 137.0)):
        i, (lo, hi) = I.lets_go(g)
        assert 1e3 * i == pytest.approx(mA, abs=0.1) and lo < i < hi, g
        for step, holds in ((1e-3, True), (-1e-3, False)):
            c = ic.GappedCore(gap=1e-3 * g)
            c.advance(1250.0)
            c.advance(500 * (i + step))
            assert (c.pull() > W) == holds, (g, step)
    c = ic.GappedCore()
    c.advance(1250.0)
    c.advance(500 * I.lets_go(0.0)[0])
    assert c.B > 0.05


def test_the_bar_in_the_coil():
    """B 10 mm in front of the bar's end by the tables; without the bar the coil's own closed form (square turns summed); the table
    made anew on a coarse grid; both signs of the current."""
    rows = [f["meas"] for f in _rows(_run("core", core="bar")[0])]
    r1 = next(r for r in rows if r["amp"] == 1.0)
    assert (round(r1["B"], 2), round(r1["alone"], 3)) == (6.68, 0.527) and "pull" not in r1
    assert r1["B"] / r1["alone"] == pytest.approx(12.7, abs=0.05) and _in_readmes("12.7")
    b = _run("core", core="bar")[1]["bench"]  # the graph draws what the readings say, for the bar and for the coil alone
    assert b["curve"] == [r["B"] for r in rows] and b["alone"] == [r["alone"] for r in rows] and b["currents"] == [r["amp"] for r in rows]
    b = _run("core", core="air")[1]["bench"]
    assert b["curve"] == b["alone"] == [r["alone"] for r in rows]
    back = next(r for r in rows if r["amp"] == -0.4)
    assert back["B"] < 0 and back["alone"] == pytest.approx(-0.4 * 0.5268, abs=1e-4)
    # the coil by itself: square turns summed here over its depth and its length, each four straight pieces
    P, air = np.array([[0.0, 0.0, 0.085]]), 0.0
    w = ic.ld_winding("562_14")
    p, tk = w["p"], w["t"]
    for a in p + tk * (np.arange(6) + 0.5) / 6:
        for z in 0.07 * ((np.arange(20) + 0.5) / 20 - 0.5):
            c = [np.array([x, y, z]) for x, y in ((a, -a), (a, a), (-a, a), (-a, -a))]
            air += sum(_piece(P, u, v, 500 / 120) for u, v in zip(c, [*c[1:], c[0]]))[0, 2]
    assert 1e3 * abs(air) == pytest.approx(r1["alone"], rel=5e-3)
    from s29_magnetic_field.engine import tables as TB  # noqa: PLC0415
    t = TB.in_coil(h=0.008, edge=0.004, currents=(0.0, 1.0), log=lambda *_: None)
    assert 1e3 * t["bar"][1][0] == pytest.approx(r1["B"], rel=0.05) and 1e3 * t["air"][1][0] == pytest.approx(r1["alone"], rel=0.03)
    alone = [f["meas"] for f in _rows(_run("core", core="air")[0])]
    assert all(r["B"] == r["alone"] for r in alone)


def test_the_electromagnet_lets_go_in_time():
    """The recording's bench: demagnetised at each stage's start, 2.5 A at 5.5 s, the stand down at 6.5 s; the yoke falls when the pull
    is its weight; no field and no pull are shown after it; the drawn fall is free and ends on the stand 4 cm lower."""
    sim, h, msgs = _run("lets_go")
    st = h["bench"]["stages"]
    assert _ok(_checks(msgs)["falls"]) and [s["gap"] for s in st] == [0.0, 1e-4, 5e-4]
    t, seen = 0.0, {}
    while t < sim.stop:
        sim.advance(t)
        f = sim.frame()[0]
        s = st[f["stage"]]
        u = t - s["t0"]
        m = f["meas"]
        if u < 1.5:
            assert m["amp"] == 0 and abs(m["pull"]) < 1e-9 and f["stand"]
        if 5.6 < u < min(7.4, s["falls"]):
            assert m["amp"] == 2.5 and m["pull"] > 1000
        assert f["stand"] == (u < 6.5)
        assert (m["pull"] is None) == (u >= s["falls"])
        if m["pull"] is not None and u > 6.5:
            assert m["pull"] > m["weight"] - 0.5 and f["drop"] == 0
        if u > s["falls"] + 0.2:
            assert f["drop"] == 0.04
        elif u > s["falls"]:
            assert f["drop"] == pytest.approx(min(0.04, 0.5 * G0 * (u - s["falls"]) ** 2), abs=1e-4)
        if u > s["falls"] + 0.6:
            assert m["amp"] == 0
        seen[f["stage"]] = m
        t = round(t + 0.05, 6)
    ev = [m for m, _b in msgs if m["type"] == "event"]
    assert [english(e["text"]) for e in ev] == ["the yoke falls at -60 mA", "the yoke falls at -21 mA", "the yoke falls at 137 mA"]
    assert [e["t"] for e in ev] == pytest.approx([s["t0"] + s["falls"] for s in st]) and len(seen) == 3


# --- the coil over the magnet ------------------------------------------------------------------------------------------
def _coil_rows(**v):
    return [f["meas"] for f in _rows(_run("coil_magnet", **v)[0])]


def test_ways_of_part_5():
    """§S29.5.3 Lab 5: 0.366 N/A towards the coil with the north pole up and a positive current, by the coil's axis field over the
    cylinder's two faces summed here; reversed with the current and with the pole; ∝ turns; the coil lower and higher; the loose
    magnet jumps when the pull passes its weight."""
    r = _coil_rows()
    assert [m["amp"] for m in r] == [-2.5, -2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 2.5]
    k = r[-1]["force"] / 2.5
    assert k == pytest.approx(0.3658, abs=1e-4)
    c = mf.Coil(K.winding("562_14"), 1.0)
    x, w = np.polynomial.legendre.leggauss(6)
    s, w = 0.5 * 0.0075 * (x + 1), 0.5 * 0.0075 * w

    def face(z):  # the coil's flux through the magnet's face
        ph = (np.arange(8) + 0.5) / 8 * 2 * math.pi
        return sum(wi * si * 2 * math.pi * np.mean([c.B((si * math.cos(p), si * math.sin(p), z))[2] for p in ph])
                   for si, wi in zip(s, w))
    want = 1.30 / MU0 * (face(-0.045) - face(-0.075))
    assert abs(want) == pytest.approx(k, rel=2e-3) and want > 0  # north up: the upper face's pull is the stronger one
    for m in r:
        assert m["force"] == pytest.approx(k * m["amp"], abs=1e-4) and m["shown"] == pytest.approx(-1e3 * k * m["amp"] / G0, abs=0.02)
    assert _coil_rows(pole="s")[-1]["force"] == pytest.approx(-2.5 * k, rel=1e-3)
    for coil, turns, top in (("562_13", 250, 5.0), ("562_15", 1000, 1.25)):
        q = _coil_rows(coil=coil)[-1]
        assert (q["amp"], q["turns"]) == (top, turns) and q["force"] / top / turns == pytest.approx(k / 500, rel=8e-3), coil
    assert _coil_rows(setup="lower")[-1]["force"] / r[-1]["force"] == pytest.approx(1.046, abs=1e-3)
    assert _coil_rows(setup="higher")[-1]["force"] / 2.5 == pytest.approx(0.226, abs=1e-3)
    jump = [m["amp"] for m in _coil_rows(setup="loose") if m["state"]]
    assert jump == [1.5, 2.0, 2.5] and 0.0398 * G0 / k == pytest.approx(1.07, abs=0.005) and _in_readmes("1.07")
    assert _coil_rows(setup="loose")[-1]["shown"] == pytest.approx(-39.8, abs=0.006)
    sim, h, _m = _run("coil_magnet", setup="loose")  # up in the coil it feels another force than the one that lifted it
    for f, up, m in zip(_rows(sim), h["bench"]["lift"], r):
        assert f["meas"]["force"] == (None if f["meas"]["state"] else m["force"]) and (up is None) == (f["meas"]["state"] == 0)
        if up is not None:
            assert up == pytest.approx(m["force"], rel=5e-3)
            assert english(f["meas_note"]["force"]) == f"not computed after the jump; at this place {k * m['amp']:.3g} N lifted it"
    assert _run("coil_magnet")[0].load == pytest.approx(0.25 + 0.55 + 0.0398, abs=1e-9)
    # with the south pole up the currents against the bar come last: what it keeps falls from there on
    left = {m["amp"]: m["left"] for m in _coil_rows(setup="alnico", pole="s")}
    assert left[-2.5] == left[0.0] == pytest.approx(100, abs=0.02) and left[2.5] == pytest.approx(98.1, abs=0.06)
    assert left[2.5] < left[1.5] <= 100
    # the AlNiCo bar after 2.5 A against it: what it has left once it is taken away, not under the current
    (pull, kept), = I._alnico((-1250.0,), True)
    assert pull < 0 and kept == pytest.approx(0.981, abs=1e-3)


def test_the_iron_bar_left_in_the_coil():
    """With iron the magnet is drawn without a current, the line is steeper and misses 0; 10 mm away the reversed current does not
    push it off; the magnet turned over is drawn too; the two readings of the force stand within their band; the tables made anew
    on a coarse grid."""
    r = {end: {m["amp"]: m for m in _coil_rows(setup=f"iron{end}")} for end in (10, 20, 30)}
    at0 = [r[e][0.0]["force"] for e in (10, 20, 30)]
    assert at0 == pytest.approx([4.344, 0.797, 0.242], abs=2e-3)
    assert min(m["force"] for m in r[10].values()) == pytest.approx(1.163, abs=2e-3)
    assert min(m["force"] for m in r[20].values()) < 0 and min(m["force"] for m in r[30].values()) < 0
    assert all((r[e][0.5]["force"] - r[e][-0.5]["force"]) > 0.3658 for e in r)
    s = {m["amp"]: m for m in _coil_rows(setup="iron20", pole="s")}
    assert s[0.0]["force"] == r[20][0.0]["force"] and s[-2.5]["force"] == r[20][2.5]["force"]
    assert all(0 < m["band"] < 0.35 for m in r[10].values())
    row = next(q for q in I.TABLES["over_magnet"] if q["end"] == 0.010)  # the force's two readings, half their difference
    for amp, q, t in zip(I.TABLES["currents"], row["charges"], row["stress"]):
        assert r[10][amp]["band"] == pytest.approx(0.5 * abs(q - t), rel=0.06) and r[10][amp]["force"] == pytest.approx(0.5 * (q + t), rel=1e-3)
    zero = {e: float(np.interp(0.0, [r[e][a]["force"] for a in sorted(r[e])], sorted(r[e]))) for e in (20, 30)}
    assert zero[20] == pytest.approx(-0.80, abs=0.03) and zero[30] == pytest.approx(-0.33, abs=0.03)
    _s, h, _m = _run("coil_magnet", setup="iron20")
    label = {q["id"]: english(q["label"]) for q in h["measurables"]}["band"]
    assert label == "… its two readings lie off it by ±" and "no bound of the error" in _text(h) and "about 3 % more" in _text(h)
    assert "read from the field in two ways, their mean is shown" in _text(h)  # (as compared with the table above)
    from s29_magnetic_field.engine import tables as TB  # noqa: PLC0415
    t = TB.over_magnet(0.020, currents=(1.0,), h=0.006, fine=0.0025, log=lambda *_: None)
    assert 0.5 * (t["charges"][0] + t["stress"][0]) == pytest.approx(r[20][1.0]["force"], rel=0.05)


def _patch(P, C, U, V):
    """∫dS/r over rectangles of the middles C and the half-sides U, V, at the places P."""
    u, v = np.linalg.norm(U, axis=1), np.linalg.norm(V, axis=1)
    eu, ev = U / u[:, None], V / v[:, None]
    x, y, z = (np.einsum("ijk,jk->ij", P[:, None] - C[None], e) for e in (eu, ev, np.cross(eu, ev)))

    def log_(a, o):  # ln(a + r), o = r² − a²
        return np.where(a < 0, np.log(o / (np.sqrt(o + a * a) - a)), np.log(a + np.sqrt(o + a * a)))
    out = 0.0
    with np.errstate(divide="ignore", invalid="ignore"):
        for su in (1, -1):
            for sv in (1, -1):
                a, b = su * u - x, sv * v - y
                w = np.sqrt(a * a + b * b + z * z)
                out = out + su * sv * (np.where(np.abs(a) > 1e-15, a * log_(b, a * a + z * z), 0) + np.where(np.abs(b) > 1e-15, b * log_(a, b * b + z * z), 0)
                                       - np.where(np.abs(z) > 1e-12, z * np.arctan(a * b / (z * w)), 0))
    return out


def _iron_bar(phi, n=10, m=30):
    """The charge (A/m) on the surface of a bar 4 × 4 × 15 cm of iron (µ → ∞: one potential all over it, no charge in all) that lies
    along z from 0 in the potential ``phi`` (A), alike in x and in y: rectangles of its quarter, solved for the potential."""
    a, L = 0.02, 0.15
    e, z = a * np.sin(np.linspace(0, 1, n + 1) * math.pi / 2), 0.5 * L * (1 - np.cos(np.linspace(0, 1, m + 1) * math.pi))
    c, h, zc, zh = 0.5 * (e[1:] + e[:-1]), 0.5 * np.diff(e), 0.5 * (z[1:] + z[:-1]), 0.5 * np.diff(z)
    q = [((c[i], c[j], z0), (h[i], 0, 0), (0, h[j], 0)) for i in range(n) for j in range(n) for z0 in (0.0, L)]
    q += [((a, c[i], zc[k]), (0, h[i], 0), (0, 0, zh[k])) for i in range(n) for k in range(m)]
    q += [((c[i], a, zc[k]), (h[i], 0, 0), (0, 0, zh[k])) for i in range(n) for k in range(m)]
    C_, U, V_ = (np.array([t[j] for t in q], float) for j in range(3))
    area = 4 * np.linalg.norm(U, axis=1) * np.linalg.norm(V_, axis=1)
    A_ = np.zeros((len(C_) + 1, len(C_) + 1))
    A_[:-1, :-1] = sum(_patch(C_, C_ * [sx, sy, 1], U, V_) for sx in (1, -1) for sy in (1, -1)) / (4 * math.pi)
    A_[:-1, -1], A_[-1, :-1] = -1.0, area
    return C_, U, V_, area, np.linalg.solve(A_, np.append(-phi(C_), 0.0))[:-1]


def test_the_iron_bar_s_table_by_charges_on_its_surface():
    """The force on the N42 cylinder under the iron bar without a current, by a solution of our own (one potential, charges on the
    bar's surface): 4.50, 0.822, 0.248 N at 10, 20, 30 mm. The table is 2–4 % lower, as the drawer says; its band, the difference of
    its two readings, is less than that. And the field that the iron's coercive force keeps before the bar's end: 0.05–0.2 mT."""
    top, L, R = K.CYLINDER["Br"] / MU0, K.CYLINDER["length"], K.CYLINDER["radius"]
    x, w = np.polynomial.legendre.leggauss(12)
    rho, f = 0.5 * R * (x + 1), (np.arange(24) + 0.5) / 24 * 2 * math.pi
    D = np.stack([np.outer(rho, np.cos(f)).ravel(), np.outer(rho, np.sin(f)).ravel()], -1)
    W = np.repeat(0.5 * R * w * rho, 24) * 2 * math.pi / 24
    for end, want in ((0.010, 4.50), (0.020, 0.822), (0.030, 0.248)):
        def phi(P, end=end):  # the cylinder's two pole faces
            return sum(k * top / (4 * math.pi) * np.sum(W / np.sqrt((P[:, None, 0] - D[:, 0]) ** 2 + (P[:, None, 1] - D[:, 1]) ** 2 + (P[:, 2] - z)[:, None] ** 2), 1)
                       for k, z in ((1, -end), (-1, -end - L)))
        C_, _U, _V, area, sig = _iron_bar(phi)
        d = 1e-5  # the pull on the bar is −Σσ·(its field); by Newton's third law it is the pull on the cylinder
        Bz = -MU0 * (phi(C_ + [0, 0, d]) - phi(C_ - [0, 0, d])) / (2 * d)
        F_ = abs(4 * float(np.sum(sig * area * Bz)))
        assert F_ == pytest.approx(want, rel=5e-3), end
        got, band = (float(v[0]) for v in I._iron(round(1e3 * end), np.array([0.0])))
        assert 1.02 < F_ / got < 1.04 and band < F_ - got, (end, F_ / got)
    # in an even field of the iron's own coercive force, 80 A/m, it is magnetised about as its remanence leaves it
    C_, U, V_, _area, sig = _iron_bar(lambda P: -80.0 * P[:, 2])
    z = np.array([[0, 0, 0.160 + v] for v in (-1e-4, 1e-4)])
    p = sum(_patch(z, C_ * [sx, sy, 1], U, V_) @ sig for sx in (1, -1) for sy in (1, -1)) / (4 * math.pi)
    b = 1e3 * MU0 * abs(p[1] - p[0]) / 2e-4
    assert 0.05 < b < 0.2 and "0.05–0.2 mT there when the current is off" in _text(_run("core", core="bar")[1]), b


# --- the lab's tables --------------------------------------------------------------------------------------------------
def _table(step_id, **values):
    """A lab part as the student has it: its columns at every position of one of its points, read by its instruments (their
    ``reads``) and computed by its own formulas (``expr``); values by the controls' names."""
    step = next(s for s in LB.STEPS if s["id"] == step_id)
    p = LB._defaults(step_id, step["fixed"], values)
    sim = VZ.Simulation(p, 1, lambda *_a, **_k: None)
    rows = []
    for x in sim.axis_values() if step.get("time") == "axis" else [135.0]:
        sim.advance(x)
        f = sim.frame()[0]
        row = {}
        for c in step["columns"]:
            if "from" in c:
                assert c["from"] in step["instruments"], c
                reads = LB.INSTRUMENTS[c["from"]]["reads"]
                v = p[reads.split(":")[1]] if reads.startswith("control:") else f["meas"][reads]
                row[c["id"]] = v if v is not None else math.nan
            else:
                try:
                    row[c["id"]] = expr.evaluate(expr.parse(c["expr"], list(row)), row)[0]
                except expr.Undefined:
                    row[c["id"]] = math.nan
        rows.append(row)
    return step, rows


def test_every_part_s_columns():
    """Each column through its instrument and its formula."""
    _s, (r,) = _table("needle", amps=-5.0, dist_cm=2.0)
    assert (r["I"], r["d"], r["aI"], r["u"]) == (-5.0, 2.0, 5.0, 0.5) and r["ft"] == pytest.approx(62.7, abs=0.06)
    assert r["tg"] == pytest.approx(math.tan(math.radians(r["ft"]))) and r["B"] == pytest.approx(16.65 * r["tg"])
    assert r["Bnow"] == pytest.approx(16.65 * math.tan(math.radians(r["f"]))) and r["Bw"] == pytest.approx(50.0)
    assert 0.63 < r["B"] / r["Bw"] < 0.67
    step, rows = _table("balance", set_material="ferrite")
    k = np.polyfit([q["lg"] for q in rows], [q["lF"] for q in rows], 1)[0]
    ref = LB.lab_reference("balance", {}, {"set_material": "ferrite"}, "power")
    assert k == pytest.approx(ref["value"], abs=5e-3) and -2.0 < k < -1.5
    assert rows[0]["F"] == pytest.approx(1.12, abs=0.02) and rows[0]["u"] == pytest.approx(4.0)
    assert {(w["x"], w["y"]) for w in step["laws"]} == {("lg", "lF")}
    r = next(q for q in _table("pieces", set_piece="half", set_material="ferrite")[1] if q["x"] == 50.0)
    assert (r["m"], r["L"]) == (13.25, 30.0) and r["q"] == pytest.approx(r["B"] / 13.25)
    _s, rows = _table("coil")
    assert rows[-1]["h"] == pytest.approx(2.0) and rows[-1]["hd"] == pytest.approx(30 / 17.0) and rows[-1]["u"] == pytest.approx(100 / 15)
    _s, rows = _table("coil_magnet", set_coil="562_13")
    fit = np.polyfit([q["I"] for q in rows], [q["F"] for q in rows], 1)
    ref = LB.lab_reference("coil_magnet", {}, {"set_coil": "562_13"}, "ampere")["value"]
    assert fit[0] == pytest.approx(ref, abs=1e-3) and abs(fit[1]) < 1e-3 and ref == pytest.approx(0.182, abs=6e-4)
    assert rows[-1]["NI"] == 1250.0
    t = LB.lab_reference("coil_magnet", {}, {"set_coil": "562_13"}, "turn")["value"]
    assert t == pytest.approx(ref / 250, rel=1e-9)


def test_lab_references():
    """«Computed for this bench»: each law's value and what it says."""
    r = LB.lab_reference("needle", {}, {}, "wire")
    assert r["value"] == pytest.approx(20 / 3, rel=1e-6)
    how = english(r["how"])
    k = LB.slope0((1, 2, 3, 5), [16.646 * math.tan(math.radians(a)) for a in (20.8, 35.4, 45.4, 58.0)])
    assert float(how.split("slope of ")[1].split()[0]) == pytest.approx(k, abs=0.02) and "0.988" in how, how
    r = LB.lab_reference("coil", {}, {}, "mu0")
    assert r["value"] == pytest.approx(1.256637, rel=1e-6) and "0.882" in english(r["how"])
    assert "1.000 of" in english(LB.lab_reference("coil", {}, {}, "mu0d")["how"])
    r = LB.lab_reference("coil_magnet", {}, {}, "ampere")
    assert r["value"] == pytest.approx(0.36575, abs=1e-5) and "0.328 and 0.397" in english(r["how"]), english(r["how"])
    r = LB.lab_reference("balance", {}, {"set_material": "ferrite", "set_poles": ["attract", "repel"]}, "power")
    assert "between 5 and 6 mm" in english(r["how"]) and "between 40 and 50 mm" in english(r["how"])
    with pytest.raises(ValueError):
        LB.lab_reference("pieces", {}, {}, "power")
    for s in LB.STEPS:
        for w in s.get("laws", []):
            assert LB.lab_reference(s["id"], s["fixed"], {"set_material": "ferrite"} if s["id"] == "balance" else {}, w["reference"])


def _asked(step, law):
    """A law's reference as the site takes it: once for a step, with every control's whole list."""
    q = A.reference(registry.load(V), SPECS[f"lab.{step}"], {}, law)
    return q["value"], english(q["label"]), english(q["how"])


def test_lab_references_name_their_set_up():
    """The drawer shows a law's value beside every set-up of the step, but it is computed for one: the label names that one, and the
    text gives the others' values."""
    v, label, how = _asked("coil_magnet", "ampere")
    k = {c: I.per_ampere(c, 0.060) for c in K.COILS}
    assert v == pytest.approx(k["562_14"], rel=1e-9)
    assert label == "500 turns, the N42 cylinder with its pole N up, the centres 60 mm apart, no iron"
    three = [f"{k[c]:.3g}" for c in ("562_13", "562_14", "562_15")]
    assert three == ["0.182", "0.366", "0.732"] and "250, 500 and 1000 turns give 0.182, 0.366 and 0.732 N/A" in how
    assert f"500 turns 10 mm higher {I.per_ampere('562_14', 0.070):.3g} N/A" in how and "with the other pole up the sign turns" in how
    v, label, how = _asked("coil_magnet", "turn")
    assert label.startswith("500 turns, ") and v == pytest.approx(k["562_14"] / 500, rel=1e-9)
    assert "give 0.000729, 0.000732 and 0.000732 N/A" in how
    q = LB.lab_reference("coil_magnet", {}, {"set_coil": "562_15", "set_pole": "s"}, "ampere")
    assert q["value"] == pytest.approx(-k["562_15"], rel=1e-9) and english(q["label"]).startswith("1000 turns, the N42 cylinder with its pole S up")
    v, label, how = _asked("balance", "power")
    assert label == "AlNiCo, N to S: a line through all the gaps" and how.startswith("computed for AlNiCo, N to S; no single power holds")
    x, own = np.log(BM.LAB_GAPS), {}
    for m in ("alnico", "ferrite", "ndfeb"):
        for a in ("ns", "nn", "nn_after"):
            y = np.log([abs(G.force(G.pair(m, a, g), a)) for g in BM.LAB_GAPS])
            own[m, a] = np.polyfit(x, y, 1)[0], (y[1] - y[0]) / (x[1] - x[0]), (y[-1] - y[-2]) / (x[-1] - x[-2])
    assert v == pytest.approx(own["alnico", "ns"][0], abs=1e-9)
    assert f"between 5 and 6 mm it is {own['alnico', 'ns'][1]:.1f}, between 40 and 50 mm {own['alnico', 'ns'][2]:.1f}" in how
    assert abs(own["alnico", "ns"][1] - own["alnico", "ns"][2]) > 0.5
    for m, name in (("alnico", "AlNiCo"), ("ferrite", "ferrite"), ("ndfeb", "neodymium")):
        assert f"{name} " + "; ".join(f"{own[m, a][0]:.2f}" for a in ("ns", "nn", "nn_after")) in how, m
    q = LB.lab_reference("balance", {}, {"set_material": "alnico", "set_poles": "repel_after"}, "power")
    assert q["value"] == pytest.approx(own["alnico", "nn_after"][0], abs=1e-9)
    v, label, how = _asked("needle", "wire")
    assert v == pytest.approx(20 / 3, rel=1e-6) and label.endswith("at 3 cm") and "50 mm needle" in how
    for law in ("mu0", "mu0d"):
        assert "80 mm wide and 15 cm long" in _asked("coil", law)[2]


def test_the_variants_and_the_instruments():
    """A variant sets what its name says; an instrument's error is its maker's; every choice's label says the value it sets."""
    of = {v["id"]: v for v in LB.WORKSHEET["variants"]}
    assert K.COILS[of["thousand"]["values"]["coil_magnet"]["set_coil"]]["turns"] == 1000 and "1000 turns" in english(of["thousand"]["label"])
    assert K.NEEDLES[of["hundred"]["values"]["needle"]["set_needle"]] == 0.100 and "100 mm" in english(of["hundred"]["text"]["goal"])
    assert {k: v["set_material"] for k, v in of["ferrite"]["values"].items()} == {"balance": "ferrite", "pieces": "ferrite"}
    assert of["short"]["values"] == {"coil": {"length_cm": 10.0}} and "at 10 cm" in english(of["short"]["text"]["goal"])
    for k in ("balance", "balance_coil", "scales"):  # KERN EMB 2000-2: ±0.05 g, a digit of 0.01 g
        q = LB.INSTRUMENTS[k]
        assert (q["division"], q["error"]) == (0.01, pytest.approx(0.05 + 0.5 * 0.01)) and "±0.05 g" in english(q["error_note"])
    for k, q in LB.INSTRUMENTS.items():
        note = english(q.get("error_note") or "")
        if "half a division at each end" in note:
            assert q["error"] == pytest.approx(q["division"]), k
        elif "half a division" in note:
            assert q["error"] == pytest.approx(0.5 * q["division"]), k
    gap = next(c for c in next(x for x in VZ.SCREENS if x["id"] == "magnets")["controls"] if c["id"] == "gap")
    for name, value in zip(gap["labels"], gap["sets"]["gap_mm"]):
        assert english(name) == (f"{value:g} mm" if value else "the second bar taken away")
    assert [c["values"] for x in VZ.SCREENS if x["id"] == "card" for c in x["controls"] if c.get("param") == "taps"] == [[0, 10, 30, 100]]
    wire = LB.STEPS[0]["controls"][0]
    where = dict(zip(wire["values"], map(english, wire["labels"])))
    assert list(where) == ["over", "under", "beside", "lead_under", "across"]  # the sheet asks for the wire over and under the needle
    assert where["under"].startswith("under the needle") and "over and under it" in " ".join(map(english, LB.WORKSHEET["record"]))
    assert f"{100 * N.UNDER:g} cm under the needle" in where["lead_under"] and f"{100 * N.BESIDE:g} cm beside" in where["beside"]
    assert _in_readmes("5.5 ")


def test_the_drawer_s_numbers():
    """Numbers that stand in words: a gram's weight, the maker's curve, the slope of the winding, the end of the coil, the kit."""
    for preset in ("balance", "coil_magnet"):
        h = _run(preset, **({"material": "ferrite"} if preset == "balance" else {}))[1]
        assert f"1 g on the display is {G0:.2f} mN" in english(h["text"]), preset
    sheet = " ".join(english(t) for t in (*LB.WORKSHEET["bench"], *(q[k] for q in LB.STEPS for k in ("goal", "hint"))))
    assert f"1 g is {G0:.2f} mN" in sheet
    assert f"a neodymium cylinder of {2e3 * K.CYLINDER['radius']:g} × {1e3 * K.CYLINDER['length']:g} mm" in sheet
    assert "Coils of 250, 500 and 1000 turns" in sheet and "60 × 15 × 6 mm" in sheet and tuple(1e3 * v for v in K.BAR) == (6, 15, 60)
    end = float(G.fresh("ndfeb").material.H_min)  # the end of the maker's curve
    assert end == pytest.approx(-860e3, abs=1) and "a straight line down to −860 kA/m" in english(BM.GRADE["ndfeb"])
    # a helix of 30 turns against 30 rings of the same many-sided shape, at the middle
    a, n, L = np.linspace(-30 * math.pi, 30 * math.pi, 30 * 90 + 1), 90, 0.15
    P = np.stack([a / (60 * math.pi) * L, 0.04 * np.cos(a), 0.04 * np.sin(a)], 1)
    Q = P.copy()
    for k in range(30):
        Q[k * n:(k + 1) * n, 0] = (k - 14.5) * L / 30

    def axial(X, dl):
        mid = X[:-1] + 0.5 * dl
        return float(np.sum(np.cross(dl, -mid)[:, 0] / np.linalg.norm(mid, axis=1) ** 3))
    ring = np.diff(P, axis=0) * [0, 1, 1]
    b = axial(P, np.diff(P, axis=0)) / axial(np.column_stack([Q[:, 0], P[:, 1:]]), ring) - 1
    assert 3e-5 < abs(b) < 2e-4 and "(0.01 % at the middle)" in _text(_run("coil")[1]), b
    h = _run("coil")[1]
    assert "only about half of the field is left" in english(h["text"]) and 0.5 < _axis(0.15, 1.0, 0.075) / _axis(0.15, 1.0, 0.0) < 0.6
    ten = next(english(c["text"]) for q in VZ.RECORDINGS for c in q["captions"] if "times its weight" in english(c["text"]))
    assert "more than ten times its weight" in ten and 10 < VZ.FACTS["off"] / VZ.FACTS["weight"] < 11
    stand, move = 0.123, 0.456  # the drawer's two shares in their order
    sim = _run("magnets", material="ndfeb", gap_mm=0.0)[0]
    sim.stand, sim.move = stand, move
    assert "here 12 % of them would stand up and 46 % would stand up or slide" in " ".join(english(q) for q in sim.card_approximations("ndfeb"))


def test_the_hints_claims():
    """What the lab's hints say: the needle swings for up to two minutes; a millimetre counts; the coil's size."""
    text = " ".join(english(s["hint"]) + english(s["goal"]) for s in LB.STEPS)
    assert "for up to two minutes" in text and "a millimetre counts" in text and "H = 16.65 µT" in text
    s = N.swung("over", 5.0, 0.02, "moscow", "50")
    assert s.rest_time < 130


# --- the texts ---------------------------------------------------------------------------------------------------------
def test_the_captions_numbers():
    """``viz.FACTS`` from the engine, and the moments of the captions."""
    f = VZ.FACTS
    st = N.story()
    assert round(st[2]["swing"].rest_time, 1) == f["east_s"]
    s = st[1]["swing"]
    (t1, a1), (_t, a2) = s.turns[:2]
    assert (round(-N.deg(a1)), round(t1, 2), round(-N.deg(a2))) == (f["first"], f["first_s"], f["back"])
    assert (round(-N.deg(s.rest), 1), round(s.rest_time, 1)) == (pytest.approx(f["rest"], abs=0.051), f["rest_s"])
    assert round(-_tapped("over", 3.0), 1) == f["tapped"]
    assert round(N.deg(st[2]["swing"].rest), 1) == pytest.approx(f["east"], abs=0.051)
    assert round(N.deg(st[5]["swing"].rest), 1) == pytest.approx(f["under"], abs=0.051)
    turned = N.deg(st[8]["swing"].rest) - N.deg(st[8]["swing"].start)
    assert abs(turned) == pytest.approx(f["along"], abs=0.1)
    assert 1e6 * float(np.linalg.norm(N.at_centre("over", 3.0, 0.03)[:2])) == pytest.approx(f["wire_ut"], abs=0.06)
    assert round(1e6 * K.horizontal("moscow"), 1) == f["earth_ut"]
    amps = I.way()[1]
    top, k0 = amps.index(2.5), len(amps) - 1 - amps[::-1].index(0.0)
    p = {g: I.pulls(g) for g in (0.0, 0.1, 0.5)}
    assert [f["at_max"], f["paper_max"], f["card_max"]] == [pytest.approx(p[g][top][1], rel=0.03) for g in p]
    assert [f["off"], f["paper_off"], f["card_off"]] == [pytest.approx(p[g][k0][1], rel=0.02) for g in p]
    assert (round(p[0.1][k0][2][0]), round(p[0.1][k0][2][1])) == (f["paper_lo"], f["paper_hi"])
    # LD's drawn loop: the current of its tips, and what it leaves with the current off
    assert round(I.drawn_loop()) == f["loop_off"] and f["loop_end"] == I.LOOP_END
    assert I.LOOP_END == round(max(abs(q[1]) for q in ic.LD_LOOP["descending"]) * ic.LD_U_CORE.le / 500, 2)
    for g, k in ((0.0, "falls"), (0.1, "paper_falls"), (0.5, "card_falls")):
        assert round(1e3 * I.lets_go(g)[0]) == pytest.approx(f[k], abs=0.6), g
    assert [round(1e3 * v) for v in sorted(I.lets_go(0.0)[1])] == [f["falls_lo"], f["falls_hi"]]
    assert round(I.YOKE_WEIGHT, 1) == f["weight"] and f["off"] / f["weight"] > 10
    c = ic.GappedCore()
    c.advance(1250.0)
    lo, hi = -0.2, 0.0
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        q = ic.GappedCore()
        q.advance(1250.0)
        q.advance(500 * mid)
        lo, hi = (lo, mid) if q.B > 0 else (mid, hi)
    assert round(1e3 * lo) == f["zero"] and c.B > 0.9


def test_the_captions_stand_where_the_run_is():
    rec = {r["id"]: r for r in VZ.RECORDINGS}
    parts = VZ.played(VZ._OERSTED)
    assert rec["oersted"]["seconds"] == round(parts[-1][0]) and parts[-1][0] <= rec["oersted"]["seconds"] + 0.5
    assert sum(q[2] for q in N.STAGES) == VZ._OERSTED[-1][1]
    st, t0 = N.story(), {}
    for k, s in enumerate(st):
        t0[k] = VZ.played_at(VZ._OERSTED, s["t0"])
    caps = {english(c["text"]): c["at"] for c in rec["oersted"]["captions"]}
    for start, k in (("3 A to the north. The north pole swings to the west", 1), ("The current is reversed", 2),
                     ("The current is off: the needle goes back", 3), ("The same wire 3 cm under", 4),
                     ("3 A to the north again, and the needle turns to the east", 5), ("The wire over the needle again", 7),
                     ("3 A to the east.", 8)):
        at = next(v for q, v in caps.items() if q.startswith(start))
        assert at == pytest.approx(t0[k], abs=1e-6), start
    # what a caption says has happened has happened, and it stays to be seen: the needle at rest for 2 s and more
    rests = [(q, v) for q, v in caps.items() if q.startswith("It rests")]
    assert len(rests) == 1
    done = VZ.played_at(VZ._OERSTED, st[2]["t0"] + st[2]["swing"].rest_time)
    assert done - 0.05 <= rests[0][1] < t0[3] - 2.0 and "51.6 s after the reversal" in rests[0][0]
    swings = next(v for q, v in caps.items() if q.startswith("The swings die away in the pivot's friction (shown six times faster)"))
    assert t0[2] < swings < done and next(v for a, v in reversed(parts) if a <= swings + 0.5) == 6.0
    at = rec["oersted"]["captions"]
    assert all(b["at"] - a["at"] >= 1.4 for a, b in zip(at, at[1:]))
    sim, _h, _m = _run("lets_go")
    caps = rec["lets_go"]["captions"]
    at = {english(c["text"]): c["at"] for c in caps}
    s = sim.stages
    assert rec["lets_go"]["seconds"] == pytest.approx(sim.stop, abs=0.6)
    assert next(v for q, v in at.items() if q.startswith("The stand goes down")) == pytest.approx(6.5, abs=0.2)
    fall = [q["t0"] + q["falls"] for q in s]
    order = [c["at"] for c in caps]
    assert order == sorted(order) and all(b - a >= 1.0 for a, b in zip(order, order[1:]))
    assert next(v for q, v in at.items() if q.startswith("Now a small current")) <= fall[0]
    assert fall[1] <= next(v for q, v in at.items() if q.startswith("It falls already")) <= fall[1] + 0.5
    off = next(v for q, v in at.items() if q.startswith("With the current off only"))
    assert s[1]["t0"] < off < s[1]["t0"] + s[1]["falls"] and sim.current(s[1], off - s[1]["t0"]) == 0
    off = next(v for q, v in at.items() if "the yoke still hangs" in q)
    assert abs(sim.current(s[0], off + 0.5 - s[0]["t0"])) < 0.05 and off + 0.5 < fall[0]
    assert s[1]["t0"] <= next(v for q, v in at.items() if q.startswith("Again, with a sheet of paper")) <= s[1]["t0"] + 1.0
    assert s[2]["t0"] <= next(v for q, v in at.items() if q.startswith("Again, with a card")) <= s[2]["t0"] + 1.0


@pytest.mark.parametrize("preset", [p for p in VZ.SCHEMA.presets if p not in ("oersted",)])
def test_every_bench(preset):
    """Its checks ✓, its positions rising, every reading declared and sent, a reason for every reading it has not."""
    over = {"material": "ferrite"} if preset in ("magnets", "balance", "pieces") else {}
    sim, h, msgs = _run(preset, **over)
    c = _checks(msgs)
    assert c and all(_ok(x) for x in c.values()), [k for k, x in c.items() if not _ok(x)]
    ids, xs = {m["id"] for m in h["measurables"]}, sim.axis_values()
    if preset in ("needle", "lets_go"):
        sim.advance(1.0)
        fs = [sim.frame()[0]]
    else:
        assert all(b > a for a, b in zip(xs, xs[1:]))
        fs = _rows(sim)
    for f in fs:
        assert set(f["meas"]) == ids
        for k, v in f["meas"].items():
            assert (v is None) == (k in f.get("meas_note", {})), k
            assert v is None or math.isfinite(v)
    for m in h["measurables"]:
        assert "ref" not in m or m["ref"] in ids


def test_the_refusals():
    for preset, bad in (("needle", {"wire": "round"}), ("needle", {"dist_cm": 0.1}), ("needle", {"amps": 0.0}), ("card", {"source": "ring"}),
                        ("card", {"amps": 0.1}), ("coil", {"length_cm": 50.0}), ("coil", {"amps": 0.0}), ("coil", {"amps": 12.0}),
                        ("coil_lab", {"probe": "none"}), ("balance", {"hold": "glued"}), ("pieces", {"piece": "third"}), ("core", {"core": "g9"}),
                        ("coil_magnet", {"coil": "562_12"})):
        with pytest.raises(Refusal):
            VZ.Simulation.check_params({**VZ.SCHEMA.resolve(preset, {})[0], **bad})


def test_what_is_assumed_is_said():
    said = {"needle": ("0.30 MA/m, assumed", "1.3° off the meridian in Moscow (assumed", "iron in the building is not modelled", "0.5 m to the side"),
            "coil": ("so are its leads", "30 round turns"), "coil_lab": ("0.3 mT (assumed)",),
            "core": ("70 mm long (assumed", "an ideal one", "carried on beyond its end at 0.99 T"),
            "coil_magnet": ("a school's own slope may differ by a tenth", "550 g (assumed)"), "lets_go": ("demagnetised", "drawn as a free one")}
    for preset, parts in said.items():
        t = _text(_run(preset)[1])
        assert all(p in t for p in parts), (preset, t)
    t = _text(_run("balance", material="ferrite")[1])
    assert "made to order" in t and "550 g (assumed)" in t and "iron parts inside it would pull too" in t
    t = _text(_run("coil_magnet")[1])  # «10 % smaller or 8 % larger»
    lo, hi = (I.per_ampere("562_14", 0.060, v) / I.per_ampere("562_14", 0.060) for v in (0.060, 0.078))
    assert "10 % smaller or 8 % larger" in t and (round(100 * (1 - lo)), round(100 * (hi - 1))) == (10, 8)


def test_no_text_has_an_open_placeholder():
    for r in VZ.RECORDINGS:
        for c in r["captions"]:
            assert "{" not in english(c["text"])
    for p in VZ.SCHEMA.presets:
        over = {"material": "ferrite"} if p in ("magnets", "balance", "pieces") else {}
        h = _run(p, **over)[1]
        assert "{" not in _text(h) + english(h["title"]) + english(h["text"])


# --- a private build ----------------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def built():
    if not ATLAS_DIR:
        pytest.skip(NO_ATLAS)
    spec = importlib.util.spec_from_file_location("sitelib_s29", HERE.parents[2] / "site" / "sitelib.py")
    sl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sl)
    idx = json.loads((Path(ATLAS_DIR) / V / "index.json").read_text(encoding="utf-8"))
    want = sl.expected(sl.planned_world(V))
    have_r = {r["id"]: r for r in idx.get("recordings") or []}
    have_a = {a["id"]: a for a in idx.get("atlases") or []}
    stale = [rid for rid, key in want["recordings"].items() if (have_r.get(rid) or {}).get("key") != key] + \
        [aid for aid, key in want["atlases"].items() if (have_a.get(aid) or {}).get("key") != key]
    assert not stale, f"the build at {ATLAS_DIR} has no current file of {stale} (code {want['code_hash']})"
    return {"recordings": have_r, "atlases": have_a}


_MAN = {}


def _manifest(built, aid):
    if aid not in _MAN:
        mf_ = Path(ATLAS_DIR) / V / built["atlases"][aid]["file"]
        man = json.loads(mf_.read_text(encoding="utf-8"))
        pool = headless.read_pool_file((mf_.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
        _MAN[aid] = (mf_, man, pool)
    return _MAN[aid]


def _built_index(aid, values):
    spec = SPECS[aid]
    keys = {c.get("param", c.get("id")) for c in spec["controls"]}
    vals, i = {**A.defaults(spec), **{k if k in keys else f"set_{k}": v for k, v in values.items()}}, 0
    assert set(vals) == keys, set(vals) ^ keys
    for c in spec["controls"]:
        i = i * len(c["values"]) + c["values"].index(vals[c.get("param", c.get("id"))])
    return i


@lru_cache(maxsize=None)
def _messages(aid, i):
    mf_, man, pool = _MAN[aid]
    return headless.read_stream(gzip.decompress((mf_.parent / man["points"][i][0]).read_bytes()), pool=pool)


def _head(built, aid, **values):
    """A built point's header, put together from the atlas's common one and the point's own part, as the player does."""
    mf_, man, _pool = _manifest(built, aid)
    base = headless.read_stream(gzip.decompress((mf_.parent / man["base"]["file"]).read_bytes()))[0]
    return headless.merge_header(base, next(q for q in _messages(aid, _built_index(aid, values)) if q[0].get("type") == "header"))[0]


def _point(built, aid, **values):
    """A built point's frames' readings."""
    _manifest(built, aid)
    return [m["meas"] for m, _b in _messages(aid, _built_index(aid, values)) if m.get("type") == "frame"]


def test_built_side_of_every_point(built):
    """All points of «Wire and needle» and of Lab part 1 with the wire along the meridian: the pole rests on the side of the
    cross product, inside the band that is printed, before the point's end; the tapped angle inside it too."""
    n, longest = 0, 0.0
    for aid, wires in (("needle", ("over", "under")), ("lab.needle", ("over", "under", "beside", "lead_under"))):
        spec = SPECS[aid]
        c = {q.get("param", q.get("id")): q["values"] for q in spec["controls"]}
        for w in (*wires, "across"):
            for d in c["dist_cm"]:
                for amp in c["amps"]:
                    for needle in c["set_needle"]:
                        for place in c.get("set_place", ["moscow"]):
                            v = {"wire": w, "dist_cm": d, "amps": amp, "needle": needle}
                            if "set_place" in c:
                                v["place"] = place
                            m = _point(built, aid, **v)[-1]
                            assert m["rest"] is not None and m["hold_lo"] - 0.02 <= m["rest"] <= m["hold_hi"] + 0.02, v
                            longest, n = max(longest, m["t_rest"]), n + 1
                            if w != "across":
                                east = (1 if w == "under" else -1) * math.copysign(1, amp)
                                assert m["tapped"] * east > 0, v
    assert n == 288 + 320 and 100 < longest < 130 and "for up to two minutes" in english(LB.STEPS[0]["hint"])
    assert _in_readmes(f"{longest:.0f} ")


def test_built_ways_of_the_lab(built):
    """The labs as the built points give them, the numbers of the READMEs' tables."""
    def F_(material, poles, gap, hold="held"):
        return next(m for m in _point(built, "lab.balance", material=material, poles=poles, hold=hold) if m["gap"] == gap)
    table = {("alnico", "attract"): ("0.120", "0.356", "0.756", "1.22", "2.20", "5.02"),
             ("alnico", "repel"): ("0.117", "0.338", "0.679", "1.03", "1.64", "2.75"),
             ("alnico", "repel_after"): ("0.0934", "0.263", "0.523", "0.794", "1.29", "2.32"),
             ("ferrite", "attract"): ("0.0191", "0.0614", "0.140", "0.238", "0.461", "1.12"),
             ("ferrite", "repel"): ("0.0191", "0.0613", "0.140", "0.237", "0.458", "1.10"),
             ("ferrite", "repel_after"): ("0.0189", "0.0607", "0.138", "0.234", "0.449", "1.07"),
             ("ndfeb", "attract"): ("0.224", "0.720", "1.64", "2.79", "5.41", "13.1"),
             ("ndfeb", "repel"): ("0.223", "0.719", "1.64", "2.79", "5.38", "13.0")}
    for (m, p), row in table.items():
        for gap, s in zip((50.0, 30.0, 20.0, 15.0, 10.0, 5.0), row):
            got = F_(m, p, gap)["force"]
            if got is None:  # the block is lifted: the force that did it is the header's
                got = _head(built, "lab.balance", material=m, poles=p)["bench"]["lift"][BM.LAB_GAPS.index(gap)]
                assert (m, p, gap) == ("ndfeb", "attract", 5.0)
            got = abs(got)
            assert f"{got:#.3g}" == s, (m, p, gap, got)
            assert _in_readmes(s), (m, p, gap, s)
    for m in ("alnico", "ferrite", "ndfeb"):
        for p in ("attract", "repel", "repel_after"):
            for hold in ("held", "no_ballast", "loose"):
                load = 0.25 + K.BAR_MASS[m] + (0 if hold == "no_ballast" else 0.55)
                lift = _head(built, "lab.balance", material=m, poles=p, hold=hold)["bench"]["lift"]
                whole = {}
                for r, F0 in zip(_point(built, "lab.balance", material=m, poles=p, hold=hold), lift):
                    assert (r["force"] is None) == (F0 is not None) == (r["state"] == 1), r
                    up, body = r["force"] if F0 is None else F0, K.BAR_MASS[m] if hold == "loose" else load
                    state = 1 if up > body * G0 else 2 if load - up / G0 > 2.0 else 0
                    assert r["state"] == state, (m, p, hold, r)
                    want = {0: -1e3 * up / G0, 1: -1e3 * body, 2: None}[state]
                    digit = 1e3 / G0 * 0.5 * 10 ** (math.floor(math.log10(abs(up))) - 4)  # the force is given to five digits
                    assert (r["shown"] is None) if state == 2 else r["shown"] == pytest.approx(want, abs=0.0055 + digit), r
                    whole[r["gap"]] = up
                assert list(whole) == sorted(whole) and all(abs(a) > abs(b) for a, b in zip(list(whole.values()), list(whole.values())[1:]))
    lifted = {(m, h): [r["gap"] for r in _point(built, "lab.balance", material=m, hold=h) if r["state"] == 1]
              for m in ("alnico", "ndfeb") for h in ("held", "no_ballast", "loose")}
    assert [max(v, default=0) for v in lifted.values()] == [0, 8.0, 25.0, 7.0, 12.0, 30.0]
    assert F_("ndfeb", "repel", 5.0)["state"] == 2
    for p, s in (("one", "2.12"), ("end2", "2.56"), ("side2", "3.58"), ("flat2", "3.27"), ("half", "0.996"), ("halves", "1.44"),
                 ("quarter", "0.369"), ("taken", "1.93")):
        r = next(m for m in _point(built, "lab.pieces", piece=p) if m["dist"] == 50.0)
        assert f"{r['B']:.3g}" == s and _in_readmes(s), p
    r = next(m for m in _point(built, "lab.pieces", piece="opposite2") if m["dist"] == 50.0)
    assert (r["B"], r["shown"], r["across"]) == (0, 0, 0.685)
    # the wire under the needle (READMEs): the same angles to the other side
    for i, a in ((1.0, "20.8"), (2.0, "35.4"), (3.0, "45.4"), (5.0, "58.0")):
        both = [_point(built, "lab.needle", wire=w, amps=i, dist_cm=3.0)[-1]["tapped"] for w in ("over", "under")]
        assert both[0] < 0 < both[1] and [f"{abs(v):.1f}" for v in both] == [a, a], (i, both)
    north, south = ({m["amp"]: m for m in _point(built, "lab.coil_magnet", setup="alnico", pole=p)} for p in ("n", "s"))
    # grams per ampere about 0 A: a fresh AlNiCo bar (south pole up: every current so far has pushed its magnetization on) and the
    # bar that 2.5 A against it have weakened (north pole up: the row begins at -2.5 A)
    slope = [1e3 / G0 * abs(r[0.5]["force"] - r[-0.5]["force"]) for r in (south, north)]
    assert slope[0] == pytest.approx(31.5, abs=0.1) and 0.97 < slope[1] / slope[0] < 0.99
    assert all(m["left"] == pytest.approx(98.09, abs=0.02) for m in north.values())
    assert south[-2.5]["left"] > 99.9 and south[2.5]["left"] == pytest.approx(98.09, abs=0.02)


def test_built_magnets(built):
    """Every point of «Magnets»: the sign of the force, the history, the shares of filings that would not lie flat, and the points
    refused."""
    spec, none = SPECS["magnets"], []
    pair, gap, mat = (c["values"] for c in spec["controls"])
    mf_, man, _pool = _manifest(built, "magnets")
    move = {}
    for a in pair:
        for m in mat:
            for g in gap:
                i = _built_index("magnets", {"pair": a, "gap": g, "material": m})
                if not man["points"][i] or not man["points"][i][0]:
                    none.append((a, g, m))
                    continue
                r = _point(built, "magnets", pair=a, gap=g, material=m)[-1]
                assert (r["force"] is None) == (g == "away")
                if g != "away":
                    assert (r["force"] > 0) == (a in ("ns", "opposite")), (a, g, m, r)
                assert 60 < r["left"] <= 100 and r["left"] >= r["now"] - 2 or a in ("ns", "opposite")
                assert r["left"] == 100 or m != "ndfeb"
                move[a, g, m] = r["move"]
    assert none == [("nn", "1", "ndfeb"), ("nn_after", "1", "ndfeb")]
    assert max(move.values()) < 60 and min(move.values()) > 3
    first, after = (_point(built, "magnets", pair=a, gap="10", material="alnico")[-1] for a in ("nn", "nn_after"))
    assert abs(first["force"]) > 1.2 * abs(after["force"]) and _in_readmes("93.3")


@pytest.mark.parametrize("aid", list(SPECS))
def test_built_atlases_end_with_every_check(built, aid):
    mf_, man, _pool = _manifest(built, aid)
    for i, p in enumerate(man["points"]):
        if aid == "magnets" and not (p and p[0]):
            continue  # the two refused points: test_built_magnets
        assert p and p[0], (aid, i)
        data = gzip.decompress((mf_.parent / p[0]).read_bytes())
        last = {}
        for _off, m in protocol.iter_stream(data, len(protocol.MAGIC)):
            m = protocol.peek_meta(m)
            if m.get("type") == "check":
                last[m["id"]] = m
        assert last and all(_ok(c) for c in last.values()), (aid, i, [k for k, c in last.items() if not _ok(c)])


def test_built_sizes(built):
    """The budgets (design §4.3): a point under 150 kB, an atlas under 6 MB, the world under 12 MB; the READMEs' total."""
    total = sum(x["bytes_gz"] for k in built.values() for x in k.values())
    assert total < 12e6 and _in_readmes(f"{total / 1e6:.1f}"), total
    for aid, a in built["atlases"].items():
        _mf, man, _pool = _manifest(built, aid)
        assert a["bytes_gz"] < 6e6 and max(p[1] for p in man["points"] if p) < 150e3, aid


def test_built_recordings(built):
    """The frames of both recordings: the captions' moments as recorded."""
    fr = {}
    for rid in ("oersted", "lets_go"):
        path = Path(ATLAS_DIR) / V / built["recordings"][rid]["file"]
        fr[rid] = [m for m, _b in headless.read_stream(gzip.decompress(path.read_bytes())) if m.get("type") == "frame"]
    o = fr["oersted"]
    west = min(f["phi"] for f in o if f["stage"] == 1)
    assert -92.3 < west < -90 and o[0]["phi"] == 0
    ends = {k: [f["phi"] for f in o if f["stage"] == k][-1] for k in range(9)}
    assert ends[1] == pytest.approx(-VZ.FACTS["rest"], abs=0.06) and ends[2] == pytest.approx(VZ.FACTS["east"], abs=0.06)
    assert ends[5] == pytest.approx(VZ.FACTS["under"], abs=0.06) and abs(ends[8]) < 1.3
    g = fr["lets_go"]
    for k, i in enumerate((VZ.FACTS["falls"], VZ.FACTS["paper_falls"], VZ.FACTS["card_falls"])):
        q = [f for f in g if f["stage"] == k]
        hang = [f for f in q if f["meas"]["pull"] is not None]
        assert len(hang) < len(q) and 1e3 * hang[-1]["meas"]["amp"] == pytest.approx(i, abs=30 if k == 2 else 1), k
        assert max(f["meas"]["amp"] for f in q) == 2.5
