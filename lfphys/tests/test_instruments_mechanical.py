# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""``theories.models.instruments_mechanical`` and ``core.data_friction`` (AB4 E-RIG): the dynamometers' printed values,
their stiffness k = F_max / L_s, the reading's dependence on how it is held (F + w (cos psi - cos psi_0), w = (m_h +
m_s/2) g) against the spring's own static profile, the rounding, the stops and the band; LD's zero slide; a block
dragged through a dynamometer (the start's reading against the static friction plus the zero's offset); the friction
data as read.

After review R-RIG (2026-12-23): both friction pairs from one measurement and the felt band as the bench's assumption
(S-4, N-5), the coded refusal of an unknown pair (N-7); every printed part (S-7) and their translatable titles (N-2);
LD zeroed as used by default (N-3); the overload flag and the trace's zero angle (S-7); the drag's start reading equal to
the static chain's, along the board and at an angle above it (S-6, S-8)."""

import math

import numpy as np
import pytest

from lfphys.codes import code_of
from lfphys.i18n import T
from lfphys.core import data_friction as DF
from lfphys.core.mechanics import oscillators as O
from lfphys.core.mechanics import rigid as R
from lfphys.theories.models import instruments_mechanical as IM

G = 9.81


def test_printed_values_and_stiffness():
    ld1, ld5 = IM.Dynamometer("ld_314141", g=G), IM.Dynamometer("ld_314161", g=G)
    assert (ld1.range, ld1.division, ld1.error, ld1.scale_length) == (1.0, 0.01, 0.005, 0.10)
    assert (ld5.range, ld5.division, ld5.error, ld5.scale_length) == (5.0, 0.05, 0.025, 0.10)
    assert ld1.k == pytest.approx(10.0, rel=1e-15) and ld5.k == pytest.approx(50.0, rel=1e-15)
    assert IM.Dynamometer("school_4n", scale_length=0.08, g=G).k == pytest.approx(50.0, rel=1e-15)
    s4 = IM.Dynamometer("school_4n", g=G)
    assert (s4.range, s4.division, s4.error) == (4.0, 0.1, 0.05) and s4.k == pytest.approx(40.0, rel=1e-15)
    # LD's ±0.5 % of the maximum value
    for key in ("ld_314141", "ld_314161"):
        d = IM.INSTRUMENTS[key]["data"]
        assert d["error"] == pytest.approx(0.005 * d["range"], rel=1e-15)
    assert IM.INSTRUMENTS["school_1n"]["data"]["division"] == 0.02
    for key, a in IM.ASSUMED.items():
        for v, lo, hi in a.values():
            assert lo <= v <= hi


def test_reading_depends_on_how_it_is_held():
    """Zeroed hanging: horizontal it reads low by w, hook upwards by 2 w; w from the moving parts and half the
    spring (the spring's own stretch at its end, oscillators.Spring.self_stretch, checked by integrating its static
    tension along the coil)."""
    mh, ms = 0.008, 0.003
    d = IM.Dynamometer("school_4n", moving_mass=mh, spring_mass=ms, g=G)
    w = (mh + ms / 2) * G
    s = np.linspace(0, 1, 100001)
    stretch = np.trapezoid(ms * G * (1 - s) / d.k, s)          # int T(s)/k ds over the coil, no end load
    assert d.spring.self_stretch(G) == pytest.approx(stretch, rel=1e-9)
    assert d.w == pytest.approx(w, rel=1e-14)
    F = 1.234
    assert d.indicated(F, 0.0) == pytest.approx(F, rel=1e-15)
    assert d.indicated(F, 90.0) == pytest.approx(F - w, rel=1e-14)
    assert d.indicated(F, 180.0) == pytest.approx(F - 2 * w, rel=1e-14)
    assert d.indicated(F, 60.0) == pytest.approx(F - w / 2, rel=1e-13)
    # zeroed horizontally (LD: «set to zero ... while the spring balance is suspended for use»)
    dh = IM.Dynamometer("school_4n", moving_mass=mh, spring_mass=ms, zero_tilt=90.0, g=G)
    assert dh.indicated(F, 90.0) == pytest.approx(F, rel=1e-15) and dh.indicated(F, 0.0) == pytest.approx(F + w)


def test_rounding_stops_and_band():
    d = IM.Dynamometer("school_4n", moving_mass=0.0, spring_mass=0.0, g=G)
    r = d.read(1.26)
    assert r.shown == pytest.approx(1.3) and r.text == "1.3" and r.unit == "N"
    assert r.err_low == r.err_high == pytest.approx(0.1, rel=1e-15)     # FIPI's ±0.1 N: 0.05 + half of 0.1
    assert d.read(1.24).shown == pytest.approx(1.2)
    assert d.read(5.0).flags == ("overload",) and d.read(5.0).shown == 4.0
    assert d.read(-0.2).flags == ("below_zero",) and d.read(-0.2).shown == 0.0
    ld = IM.Dynamometer("ld_314141", moving_mass=0.0, spring_mass=0.0, g=G)
    r = ld.read(0.4237)
    assert r.shown == pytest.approx(0.42) and r.err_low == pytest.approx(0.01, rel=1e-14)
    assert r.text == "0.42"


def test_ld_zero_slide_takes_off_a_pulley():
    """LD's zero slide (up to +2 cm of the scale: 0.2 N on the 1 N model) compensates a hung pulley's weight; a
    school dynamometer has no such slide."""
    ld = IM.Dynamometer("ld_314141", zero_offset=0.02 * G, moving_mass=0.0, spring_mass=0.0, g=G)
    assert ld.indicated(0.5 + 0.02 * G) == pytest.approx(0.5, rel=1e-14)
    # zeroed at a given angle, the slide's offset as well (the reading F + w (cos psi - cos psi_0) - offset)
    ldz = IM.Dynamometer("ld_314141", zero_tilt=0.0, zero_offset=0.02 * G, moving_mass=0.01, spring_mass=0.0, g=G)
    assert ldz.indicated(0.5 + 0.02 * G, 90.0) == pytest.approx(0.5 - 0.01 * G, rel=1e-13)
    with pytest.raises(ValueError) as e:
        IM.Dynamometer("ld_314141", zero_offset=0.25, g=G)
    assert code_of(e.value) == "instrument.bad_setting"
    with pytest.raises(ValueError):
        IM.Dynamometer("school_4n", zero_offset=0.05, g=G)
    with pytest.raises(ValueError):
        IM.Dynamometer("no_such", g=G)


def test_drag_through_the_dynamometer():
    """A 50 g block (mu 0.40 / 0.30, a classroom's wood: a set-up whose thread stays taut) dragged horizontally at 5
    cm/s through the school 5 N dynamometer zeroed hanging: the reading at the slip's start is mu_s N less w (held
    horizontally); its peak the closed form's, the mean over whole cycles mu_k N - w."""
    mu_s, mu_k = 0.40, 0.30
    d = IM.Dynamometer("school_5n", g=G)
    blk = R.Block(0.05, R.Friction(mu_s, mu_k))
    sl = d.drag(R.Incline(0.0, G), blk, 0.05, 3.0)
    slips = [t for k, t in sl.events if k == "slip"]
    N = 0.05 * G
    tr = d.trace(sl, slips[:2])
    assert tr == pytest.approx([mu_s * N - d.w] * 2, rel=1e-9)
    M = 0.05 + d.moving_mass + d.spring_mass / 3
    cyc = R.stick_slip_cycle(M, d.k, 0.05, N, mu_s, mu_k)
    assert cyc["taut"]
    assert np.diff(slips)[1] == pytest.approx(cyc["period"], rel=1e-8)
    assert sl.mean_force(slips[1], slips[3]) == pytest.approx(mu_k * N, rel=1e-8)
    # the same reading by the static read() of the force on the hook, held horizontally
    assert d.read(mu_s * N, 90.0).value == pytest.approx(tr[0], rel=1e-12)


def test_friction_data_as_read():
    """S-4: both nominal pairs from the one measurement of both surfaces (Elert's table, «average value measured by
    spx-02, October 2003»: wood – felt 0.29 / 0.22, wood – wood 0.28 / 0.17; felt the rougher); the wood band every
    value read; N-5: the felt band (read once) is the bench's assumption in the model, not in the core; N-7: a coded
    refusal of an unknown pair or band end."""
    ww, wf = DF.FRICTION["wood_wood"], DF.FRICTION["wood_felt"]
    assert ww["morin"] == (0.25, 0.50) and ww["soapy"] == 0.20
    assert (ww["mu_s"], ww["mu_k"]) == (0.28, 0.17) and (wf["mu_s"], wf["mu_k"]) == (0.29, 0.22)
    assert wf["mu_s"] > ww["mu_s"] and wf["mu_k"] > ww["mu_k"]           # the one measured ordering
    assert ww["mu_s_band"] == (0.25, 0.62) and ww["mu_k_band"] == (0.17, 0.48)
    assert wf["mu_s_band"] == (0.29, 0.29) and wf["mu_k_band"] == (0.22, 0.22)
    for d in (ww, wf):
        assert d["mu_s_band"][0] <= d["mu_s"] <= d["mu_s_band"][1]
        assert d["mu_k_band"][0] <= d["mu_k"] <= d["mu_k_band"][1] and d["mu_k"] <= d["mu_s"]
    assert DF.pair("wood_felt", "high") == (0.29, 0.22) and DF.pair("wood_wood", "high") == (0.62, 0.48)
    assert DF.FIPI_KIT == {"guide_a": 0.2, "strip_b": 0.6}
    assert O.Spring is IM.O.Spring and R.Friction(*DF.pair("wood_wood", "low")).mu_k == 0.17
    for args in (("wood_wood", "mid"), ("wood_glass",)):
        with pytest.raises(ValueError) as e:
            DF.pair(*args)
        assert code_of(e.value) == "rigid.bad_input"
    # the bench's felt band: the wood spread about the same class's wood value carried over
    lo, hi = IM.friction_band("wood_felt", "low"), IM.friction_band("wood_felt", "high")
    assert lo == pytest.approx((0.29 * 0.25 / 0.28, 0.22), rel=1e-14)
    assert hi == pytest.approx((0.29 * 0.62 / 0.28, 0.22 * 0.48 / 0.17), rel=1e-14)
    assert IM.friction_band("wood_wood", "high") == DF.pair("wood_wood", "high")
    assert IM.friction_band("wood_felt") == DF.pair("wood_felt")
    for v, lo_, hi_ in (IM.ASSUMED_FRICTION["wood_felt"]["mu_s"], IM.ASSUMED_FRICTION["wood_felt"]["mu_k"]):
        assert lo_ <= v <= hi_


def test_parts_as_printed():
    """Every printed number of ``PARTS`` against the record (``lfphys/sources/rigid_2026-12-23.md`` §3)."""
    P = IM.PARTS
    assert P["ld_34260"]["length"] == 1.04 and P["ld_34260"]["hole_pitch"] == 0.04
    assert P["ld_34260"]["threshold_torque"] == pytest.approx(0.2 * 0.01)       # «0.2 N/cm» read as N cm
    assert P["ld_340911"]["effective_diameter"] == 0.050 and P["ld_340921"]["effective_diameter"] == 0.100
    assert P["ld_34223"]["max_load"] == 5.0 and P["pasco_me9807"]["surfaces"] == ("wood", "felt")
    assert P["ld_337110"]["equivalent_roller_mass"] == 0.005 and P["ld_33700"]["mass"] == 0.085
    assert math.isclose(P["fipi_kit"]["block_mass"][0], 0.05)
    # S-7 (M47) and the rest, as printed
    assert P["ld_34260"]["holes_each_side"] == 12
    assert (P["ld_340831"]["bores"], P["ld_340831"]["bore_pitch"]) == (27, 0.015)
    assert (P["ld_340841"]["length"], P["ld_340841"]["tube_diameter"], P["ld_340841"]["wall"],
            P["ld_340841"]["centre_hole"]) == (0.40, 0.008, 0.001, 0.004)
    assert P["ld_340811"]["axle_diameter"] == 0.004
    assert P["ld_340911"]["pin_diameter"] == P["ld_340921"]["pin_diameter"] == 0.004
    assert (P["ld_34085"]["mass"], P["ld_34085"]["count"]) == (0.050, 6)
    assert (P["ld_315417"]["mass"], P["ld_315425"]["mass"], P["ld_315417"]["diameter"]) == (0.010, 0.050, 0.028)
    assert P["ld_342101"]["size"] == (0.05, 0.05, 0.10) and P["ld_342102"]["size"] == (0.025, 0.05, 0.10)
    assert "velour" in P["ld_342101"]["surfaces"] and "felt" not in P["ld_342101"]["surfaces"]
    assert (P["phywe_0224001"]["mass"], P["phywe_0224002"]["mass"]) == (0.083, 0.280)
    assert (P["pasco_me9807"]["mass"], P["pasco_me9807"]["size"]) == (0.110, (0.13, 0.05, 0.017))
    assert (P["ld_33700"]["mass_tolerance"], P["ld_33700"]["size"]) == (0.001, (0.106, 0.056, 0.042))
    assert P["ld_337110"]["mass"] == 0.495
    f = P["fipi_kit"]
    assert (f["block_mass"], f["load_mass"], f["mu_guide_a"], f["mu_strip_b"], f["lever_min_length"]) == (
        (0.050, 0.005), (0.100, 0.002), 0.2, 0.6, 0.40)
    assert f["spring_k"] == ((50.0, 2.0), (10.0, 2.0))
    # N-2: the titles and notes a user reads are translatable
    assert all(isinstance(v["title"], T) for v in P.values())
    assert isinstance(P["ld_34260"]["note"], T) and isinstance(P["ld_340911"]["bearing"], T)


def test_ld_is_zeroed_as_used_and_the_school_dynamometer_hanging():
    """N-3: LD's instruction («set to "zero" ... while the spring balance is suspended for use») is the default for
    LD's dynamometers: the reading is the force at any angle; a school dynamometer is zeroed hanging by default; both
    can be set otherwise."""
    ld = IM.Dynamometer("ld_314141", moving_mass=0.01, spring_mass=0.001, g=G)
    assert ld.zero_tilt is None
    for tilt in (0.0, 60.0, 90.0, 180.0):
        assert ld.indicated(0.4, tilt) == 0.4
    ld0 = IM.Dynamometer("ld_314141", zero_tilt=0.0, moving_mass=0.01, spring_mass=0.001, g=G)
    assert ld0.indicated(0.4, 90.0) == pytest.approx(0.4 - 0.0105 * G, rel=1e-14)
    assert IM.Dynamometer("school_4n", g=G).zero_tilt == 0.0
    with pytest.raises(ValueError) as e:
        IM.Dynamometer("school_4n", zero_tilt="hanging")
    assert code_of(e.value) == "instrument.bad_setting"


def test_overload_flag_and_trace_zero_angle():
    """S-7 (M40): a force just above the range rests on the overload stop; (M43): a dynamometer zeroed horizontally
    and dragging along a horizontal board reads the spring's force exactly (no w taken off)."""
    d = IM.Dynamometer("school_4n", moving_mass=0.0, spring_mass=0.0, g=G)
    assert d.read(4.04).flags == ("overload",) and d.read(4.04).shown == 4.0 and d.read(3.99).flags == ()
    dz = IM.Dynamometer("school_4n", zero_tilt=90.0, g=G)
    sl = dz.drag(R.Incline(0.0, G), R.Block(0.1, R.Friction(0.4, 0.3)), 0.05, 1.0)
    ts = np.linspace(0.0, 1.0, 11)
    assert dz.trace(sl, ts) == pytest.approx([sl.spring_force(t) for t in ts], rel=1e-15, abs=1e-15)
    dh = IM.Dynamometer("school_4n", g=G)
    assert dh.trace(sl, ts) == pytest.approx([sl.spring_force(t) - dh.w for t in ts], rel=1e-15, abs=1e-15)


@pytest.mark.parametrize("key,alpha,beta", [("ld_314141", 45.0, 0.0), ("school_4n", 30.0, 0.0),
                                            ("school_4n", 10.0, 25.0), ("ld_314161", 20.0, 15.0)])
def test_drag_reading_at_the_start_is_the_static_reading(key, alpha, beta):
    """S-6, S-8 (b): the moving parts' weight along the axis with the static share m_h + m_s/2 (``moving_weight``) and
    their inertia with m_h + m_s/3: the reading when the block starts (thread tension T_up = m g (sin a + mu_s cos a) /
    (cos b + mu_s sin b), held at 90° - a - b from the downward vertical) equals ``read``'s static chain exactly (the
    review's LD 314 141 at 45°: −0.116 of a division before)."""
    d = IM.Dynamometer(key, zero_tilt=0.0, g=G)
    m, ms, mk = 0.11, 0.4, 0.3
    sl = d.drag(R.Incline(alpha, G), R.Block(m, R.Friction(ms, mk)), 0.05, 1.5, pull_angle=beta)
    a, b = math.radians(alpha), math.radians(beta)
    T_up = m * G * (math.sin(a) + ms * math.cos(a)) / (math.cos(b) + ms * math.sin(b))
    t0 = [t for k, t in sl.events if k == "slip"][0]
    assert d.trace(sl, [t0])[0] == pytest.approx(d.read(T_up, 90.0 - alpha - beta).value, rel=1e-12)
    assert IM.Dynamometer.tilt_of(sl) == 90.0 - alpha - beta
    assert sl.m_weight == pytest.approx(d.moving_mass + d.spring_mass / 2, rel=1e-15)
    assert sl.m_mov == pytest.approx(d.moving_mass + d.spring_mass / 3, rel=1e-15)


# ------------------------------------------------------------------------------------------- balances (AB3 E-MAG-B)
def test_the_balances_printed_values():
    for key, mx, lin, plate in (("kern_emb_2000_2", 2000.0, 0.05, 0.150), ("kern_emb_600_2", 600.0, 0.03, 0.105)):
        b = IM.TopPanBalance(key)
        assert (b.max, b.digit, b.linearity, b.d["plate"], b.d["reproducibility"]) == (mx, 0.01, lin, plate, 0.01)
        assert f"maximum {mx:.0f} g" in str(IM.INSTRUMENTS[key]["values"]) and f"±{lin} g" in str(IM.INSTRUMENTS[key]["values"])


def test_a_balance_shows_forces_in_grams():
    """A 287 g yoke tared, then pushed down by 2.84 mN: 0.29 g, F = g·m with the place's own g (at 9.780 and 9.832 m/s² the same 1 N
    shows 102.25 and 101.71 g: 0.5 %); lifted by the same force: −0.29; the band ±(0.03 + 0.005) g."""
    b = IM.TopPanBalance("kern_emb_600_2", g=G)
    b.tare(0.287)
    r = b.read(0.287, 2.84e-3)
    assert (r.shown, r.text, r.unit) == (pytest.approx(0.29), "0.29", "g") and r.value == pytest.approx(2.84 / G, rel=1e-9)
    assert (r.err_low, r.err_high) == (pytest.approx(0.035), pytest.approx(0.035))
    assert b.read(0.287, -2.84e-3).text == "-0.29" and b.read(0.287).text == "0.00"
    assert b.force(r.value) == pytest.approx(2.84e-3, rel=1e-9)
    q = b.read(0.287, -4e-6 * G)                             # 4 mg up, less than half a digit: no «-0.00»
    assert (q.text, str(q.shown)) == ("0.00", "0.0") and q.value == pytest.approx(-0.004, rel=1e-6)
    b.tare(0.287, 0.1 * G)                                   # tared under a force: both are gone from the display
    assert b.read(0.287, 0.1 * G).text == "0.00" and b.read(0.287).text == "-100.00" and b.read(0.287, 0.15 * G).text == "50.00"
    for g, t in ((9.780, "102.25"), (9.832, "101.71")):
        assert IM.TopPanBalance(g=g).read(0.0, 1.0).text == t
        q = IM.TopPanBalance(g=g)
        assert q.read(0.1).text == "100.00"                 # a mass shows itself anywhere: adjusted at the place


def test_a_balance_refuses_an_overload_and_a_lifted_body():
    """The range counts the gross load (the tare does not extend it); a body leaves the pan when the force reaches its own weight, not
    that of the ballast it lies on (``loose``)."""
    b = IM.TopPanBalance("kern_emb_600_2", g=G)
    assert b.read(0.6).shown == pytest.approx(600.0)
    b.tare(0.5)
    with pytest.raises(ValueError) as e:
        b.read(0.5, 0.101 * G)
    assert code_of(e.value) == "instrument.overload" and e.value.data["m"] == pytest.approx(601.0)
    assert IM.TopPanBalance("kern_emb_2000_2", g=G).read(0.5, 0.101 * G).shown == pytest.approx(601.0)
    assert b.read(0.5, -0.4 * G).shown == pytest.approx(-400.0)
    for load, F, loose in ((0.5, -0.5 * G, None), (0.5, -0.05 * G, 0.04), (0.0, -1e-3, None)):
        with pytest.raises(ValueError) as e:
            b.read(load, F, loose)
        assert code_of(e.value) == "instrument.lifted"
    assert b.read(0.5, -0.03 * G, 0.04).shown == pytest.approx(-30.0)
    for bad in (lambda: IM.TopPanBalance("school_4n"), lambda: IM.TopPanBalance(g=0.0), lambda: b.read(-0.1), lambda: b.read(0.1, 0.0, 0.2),
                lambda: b.read(0.1, float("nan"))):
        with pytest.raises(ValueError) as e:
            bad()
        assert code_of(e.value) == "instrument.bad_setting"
    with pytest.raises(ValueError) as e:
        IM.Dynamometer("kern_emb_600_2")
    assert code_of(e.value) == "instrument.bad_setting"
