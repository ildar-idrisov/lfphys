# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S38's bench (AB4 design §3.4 with its notes after the implementation; RULES.md §10): the kit's printed values; the
slits' pattern against the far field and the Rayleigh–Sommerfeld integral, its missing orders; the gratings' orders
against step E-GR's table and the back face's Fresnel transmission; the soap film against the single film's closed form
and the design's colours; the polarisers against the closed forms and the real sheet's crossed light; the Watch's
numbers; every way of the bench with its computed outcome, read as the instruments read it.

A way's points are read from a built atlas when ``LFVIZ_S38_ATLAS=<a recordings folder>`` names one (a private build of
``site/record.py --world s38_wave_optics``) with the keys this code expects — the tests named «built» then also check
every point of every atlas (its checks all ✓) and the recording's captions; otherwise the points are computed by the
atlas's own runner (``site/atlas.py run_point``), which gives the same numbers."""

import cmath
import gzip
import importlib.util
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "site"))
import atlas as A  # noqa: E402

from lfphys.core import data as D  # noqa: E402
from lfphys.core.optics import gratings as G  # noqa: E402
from lfphys.core.optics import interfaces as IF  # noqa: E402
from lfphys.core.optics import materials as Mt  # noqa: E402
from lfviz import headless, protocol, registry  # noqa: E402
from s38_wave_optics import viz as VZ  # noqa: E402
from s38_wave_optics.engine import kit  # noqa: E402
from s38_wave_optics.engine import optics as O  # noqa: E402
from s38_wave_optics.engine import worlds as WD  # noqa: E402

V = "s38_wave_optics"
ATLAS_DIR = os.environ.get("LFVIZ_S38_ATLAS")
SPECS = {s["id"]: s for s in registry.atlases_of(registry.load(V))}
NO_ATLAS = "LFVIZ_S38_ATLAS=<recordings folder of a private build>"
README = {lang: (HERE.parents[1] / f).read_text(encoding="utf-8") for lang, f in (("en", "README.md"),
                                                                                  ("ru", "README.ru.md"))}


def _in_readmes(s):
    """The English form in README.md and the Russian (the decimal comma, the millimetre's Russian symbol) in README.ru.md."""
    return s in README["en"] and s.replace(".", ",").replace(" mm", " \u043c\u043c") in README["ru"]


# --- the kit ---------------------------------------------------------------------------------------------------------
def test_the_kit_s_printed_values():
    he, di = kit.LASERS["he_ne"], kit.LASERS["diode"]
    assert (he["beam"], he["div"], he["ratio"]) == (0.48e-3, 1.7e-3, 500.0)          # LD 471 830's sheet
    assert he["lam"] == pytest.approx(632.81646e-9, abs=1e-15)
    assert (di["lam"], di["beam"], di["div"], di["ratio"]) == pytest.approx((635e-9, 2e-3, 0.5e-3, 100.0),
                                                                            rel=1e-14)   # LD 471 791
    assert kit.SLIT_B == 0.20e-3
    assert sorted({v["g"] for v in kit.DIAPHRAGMS.values()}) == [0.25e-3, 0.50e-3, 0.75e-3, 1.00e-3]
    assert [v["N"] for k, v in kit.DIAPHRAGMS.items() if k.startswith("d86")] == [2, 3, 4, 5, 40]
    assert kit.GRATINGS["ld_46998"]["d_um"] == 125.0                                  # «80 cm -1 / 125 µm»


def test_the_he_ne_beam_is_the_tem00_beam_of_its_printed_diameter():
    """A TEM00 beam of 0.48 mm spreads by 2λ/(πw₀) = 1.68 mrad: the printed 1.7 mrad within 1.3 %; the diode's 0.5 mrad
    is 1.24 times a Gaussian beam's of 2 mm."""
    b = O.beam("he_ne")
    assert b["div_tem00"] == pytest.approx(1.6785e-3, rel=1e-3) and abs(b["div_tem00"] / 1.7e-3 - 1) < 0.013
    d = O.beam("diode")
    assert d["div_printed"] / d["div_tem00"] == pytest.approx(1.237, abs=0.002)


# --- slits -----------------------------------------------------------------------------------------------------------
def test_the_slits_pattern_against_the_rayleigh_sommerfeld_integral():
    r = O.slit_pattern("diode", "d85_100", 1.0)
    assert r["dev_rs"] < 2e-5
    assert r["free_as"] == pytest.approx(r["free_closed"], rel=1e-6)


def test_the_far_field_maxima_of_forty_slits():
    """The diode's 2 mm beam lights about eight of the 40 slits: at 2 m their principal maximum lies at the grating
    equation's λL/g within 0.1 % (the far field); at 1 m the near field moves it 3 % inwards."""
    r2 = O.slit_pattern("diode", "d86_40", 2.0)
    assert r2["x1"] == pytest.approx(r2["L"] * math.tan(math.asin(r2["lam"] / 0.25e-3)), rel=1e-3)
    r1 = O.slit_pattern("diode", "d86_40", 1.0)
    assert -0.04 < r1["x1"] / r1["w_ref"] - 1 < -0.02


def test_the_missing_orders_where_g_is_five_b():
    """LD 469 85's 1.00 mm pair (g/b = 5): one slit's zeros at λL/b fall on the fringes 5 and 10, which are not seen; the
    fourth bright fringe seen is the fourth fringe, the fifth seen is the sixth (the band of two humps near the missing
    fifth, counted once at its higher hump: ``test_the_seen_rule_counts_a_band_of_two_humps_once``)."""
    r = O.slit_pattern("diode", "d85_100", 1.0)
    w = r["w_ref"]
    xs = [x for x, _h, _p in r["seen"] if x > 1e-6]
    assert not [x for x in xs if abs(x - 5 * w) < 0.3 * w or abs(x - 10 * w) < 0.3 * w]
    assert round(xs[3] / w) == 4 and round(xs[4] / w) == 6
    x5 = np.interp(5 * w, r["x"], r["I"]) / r["peak"]
    assert x5 < 2e-3


def test_the_seen_rule_counts_a_band_of_two_humps_once():
    """The rule (``kit.SEEN``, review R-S38 E1): a maximum is seen when its height and its prominence reach 1 % of the
    brightest point. Two humps with a shallower dip between them are one band: near the 1.00 mm pair's missing fifth
    fringe (the diode at 1 m) humps of 1.72 % and 1.74 % with a dip of 1.34 % between them, about 0.27 % on either side;
    only the higher one is counted (its prominence 1.47 %, the lower's 0.38 %)."""
    # a made-up profile: a centre, a band of two humps (dip 0.4 % of the brightest), a lone faint fringe of 0.8 %
    mx = [(0.0, 1.0, 1.0), (1.0, 0.0172, 0.0038), (1.2, 0.0174, 0.0147), (2.0, 0.008, 0.008)]
    assert O.seen_maxima(mx, 0.01) == [(0.0, 1.0, 1.0), (1.2, 0.0174, 0.0147)]
    assert [p[0] for p in O.seen_maxima(mx, 0.003)] == [0.0, 1.0, 1.2, 2.0]
    r = O.slit_pattern("diode", "d85_100", 1.0)
    pair = [p for p in r["maxima"] if 3.3e-3 < p[0] < 4.0e-3]
    assert [round(100 * p[1], 2) for p in pair] == [1.72, 1.74]
    assert [round(100 * p[2], 2) for p in pair] == [0.38, 1.47]
    seen = [p[0] for p in r["seen"]]
    assert pair[1][0] in seen and pair[0][0] not in seen


#: README §1 Lab part 2's table: the diode at 1 m, the fringes seen on one side and λ from the last one (%) at 0.3, 1 and
#: 3 % of the brightest point, for g 0.25, 0.50, 0.75, 1.00 mm
BAND = {"d85_025": ((3, 3, 2), (1.0, 1.0, -3.9)), "d85_050": ((6, 5, 3), (14.6, 20.4, 31.8)),
        "d85_075": ((8, 6, 5), (24.5, 50.2, 19.5)), "d85_100": ((12, 9, 5), (8.3, 44.4, 59.8))}


@pytest.mark.parametrize("dia", list(BAND))
def test_the_band_of_the_eye(dia):
    """The counts and the «last fringe» errors at 0.3, 1 and 3 % (review R-S38 F3, F4): computed, and in both READMEs'
    table."""
    r = O.slit_pattern("diode", dia, 1.0)
    got = [r["band"][s] for s in kit.SEEN_BAND]
    assert tuple(v["n"] for v in got) == BAND[dia][0]
    assert tuple(round(100 * (v["ratio"] - 1), 1) for v in got) == BAND[dia][1]
    assert r["band"][kit.SEEN]["n"] == len(r["right"])
    g = kit.DIAPHRAGMS[dia]["g"]
    row = (f"| {1e3 * g:.2f} mm | " + " / ".join(str(n) for n in BAND[dia][0]) + " | "
           + " / ".join(f"{x:+.1f}" for x in BAND[dia][1]).replace("-", "−") + " % |")
    assert row in README["en"], row
    assert row.replace(".", ",").replace(" mm", " \u043c\u043c") in README["ru"], row


def test_the_he_ne_s_narrow_beam_misses_the_wide_pair():
    """The He-Ne's beam, 0.29 mm wide (1/e² half-width) at the diaphragm, lights the slits 1.00 mm apart with 0.63 % of
    its power (erf's closed form 0.6262 %: each cell passes its open fraction, review R-S38 N1); the diode's 2 mm beam
    19.36 %."""
    assert 100 * O.slit_pattern("he_ne", "d85_100", 1.0)["frac"] == pytest.approx(0.6262, abs=2e-4)
    assert 100 * O.slit_pattern("diode", "d85_100", 1.0)["frac"] == pytest.approx(19.357, abs=0.002)


def test_the_coupling_bound_and_the_screens_width():
    """The coupling bound (q_y²L/2k)·θ_x²/2, q_y = 2/w at the diaphragm, θ_x at the screen's edge, written out; at most
    2.1·10⁻⁴ rad on the Explore grid (the He-Ne at 2 m on LD 469 85's pair 1.00 mm apart is near it)."""
    r = O.slit_pattern("he_ne", "d85_100", 2.0)
    B = O.beam("he_ne")
    wd = B["w0"] * math.sqrt(1 + (kit.Z_DIAPHRAGM / B["zR"]) ** 2)
    want = (2 / wd) ** 2 * 2.0 / (2 * B["k"]) * (r["half"] / 2.0) ** 2 / 2
    assert r["coupling"] == pytest.approx(want, rel=1e-12)
    assert 1e-5 < r["coupling"] < 3e-4


# --- gratings --------------------------------------------------------------------------------------------------------
#: step E-GR's table (``lfphys/sources/gratings_2026-12-22/s38_gratings.txt``) at 632.8 nm: T in the glass, s and p
EGR = {("g600", "sine", 0): (0.0264, 0.1324), ("g600", "sine", 1): (0.4253, 0.3680),
       ("g600", "steps", 1): (0.3892, 0.3730), ("g300", "sine", 1): (0.3383, 0.3419),
       ("g100", "steps", 1): (0.3880, 0.3881), ("ld_46998", "lines", 1): (0.0970, 0.0970),
       ("g600", "lines", 1): (0.1016, 0.0916)}


@pytest.mark.parametrize("key", list(EGR))
def test_the_orders_in_the_glass_are_e_gr_s(key):
    g, prof, m = key
    r = O.grating_orders(g, prof, 632.8)
    o = next(x for x in r["orders"] if x["m"] == m)
    assert (o["Ts"], o["Tp"]) == pytest.approx(EGR[key], abs=6e-4)


def test_the_back_face_and_the_trapped_order():
    """Order +1 of 600 lines/mm leaves the back face at asin(λ/d) with the glass–air Fresnel transmission of its glass
    angle (written out here); order +3 propagates in the glass (sin = 3λ/nd < 1) and is trapped (3λ/d > 1)."""
    r = O.grating_orders("g600", "sine", 632.8)
    o1 = next(x for x in r["orders"] if x["m"] == 1)
    n = Mt.index("schott_n_bk7", 632.8).real
    sg = 0.6328 / (10 / 6) / n
    cg, ca = math.sqrt(1 - sg * sg), math.sqrt(1 - (n * sg) ** 2)
    rs, rp = (n * cg - ca) / (n * cg + ca), (cg - n * ca) / (cg + n * ca)
    assert o1["Ps"] == pytest.approx(o1["Ts"] * (1 - rs * rs), rel=1e-12)
    assert o1["Pp"] == pytest.approx(o1["Tp"] * (1 - rp * rp), rel=1e-12)
    assert math.degrees(o1["th"]) == pytest.approx(22.314, abs=5e-4)
    o3 = next(x for x in r["orders"] if x["m"] == 3)
    assert o3["trapped"] and o3["Ts"] > 0


def test_x_over_l_for_sin_theta_at_600_lines_per_mm():
    """The design's +8.09 % (1/cos θ − 1): λ from x/L instead of sin θ at 600 lines/mm, the screen 1 m from the grooved
    face; the first millimetre of the path runs in the plate at the glass's angle, so the spot lies 0.15 mm nearer the
    centre (t·(tan θ − tan θ_g)) and the bench's x/L gives +8.05 %."""
    r = O.grating_orders("g600", "sine", kit.LASERS["he_ne"]["lam"] * 1e9)
    o1 = next(x for x in r["orders"] if x["m"] == 1)
    x = O.x_on_screen(o1, 1.0)
    shift = 1e-3 * (math.tan(o1["th"]) - math.tan(o1["th_g"]))
    assert math.tan(o1["th"]) - x == pytest.approx(shift, rel=1e-9) and round(1e3 * shift, 2) == 0.15
    lam_small = 10 / 6 * x / 1.0 * 1000
    assert 100 * (lam_small / 632.81646 - 1) == pytest.approx(8.05, abs=0.006)
    assert 100 * (1 / math.cos(o1["th"]) - 1) == pytest.approx(8.09, abs=0.005)


def test_the_metal_lines_window_is_wide_enough():
    """The aluminium lines' window (at least −80…80) against ±400 orders at 632.8 nm, s and p (review R-S38 F6): every
    efficiency within 1·10⁻³ (measured 8.6·10⁻⁴ at 100 lines/mm in p light; response_checks/truncation_400.py over the
    lamp's wavelengths too), where 20 orders beyond the propagating ones leave 9.3·10⁻³ at 300 lines/mm in p light."""
    worst = 0.0
    for g in ("g100", "g300", "g600"):
        r = O.grating_orders(g, "lines", 632.8)
        assert r["trunc"] < 1e-3
        layers, ng = O.grating_layers(g, "lines", 632.8)
        lo, hi = r["res"]["s"]["window"]
        assert (lo, hi) == (-kit.METAL_ORDERS, kit.METAL_ORDERS)
        for pol in "sp":
            rb = G.solve(layers, kit.GRATINGS[g]["d_um"], 0.6328, 1.0, ng, 0.0, pol, orders=400)
            worst = max(worst, max(abs(G.order(r["res"][pol], m, side) - G.order(rb, m, side))
                                   for m in range(lo, hi + 1) for side in "RT"))
    assert 5e-4 < worst < 1e-3


@pytest.mark.parametrize("g,lam_nm", [("ld_46998", 632.8), ("g100", 700.0), ("g300", 400.0), ("g600", 550.0)])
def test_the_default_window_without_a_solve(g, lam_nm):
    """``optics.default_window`` is the first window ``gratings.solve`` tries by default (review R-S38 N7: LD 469 98's
    window no longer costs a whole solve); a tolerance of 1 keeps it from widening it."""
    layers, ng = O.grating_layers(g, "lines", lam_nm)
    d = kit.GRATINGS[g]["d_um"]
    if g == "ld_46998":   # the window only (the solve at 600–1000 orders is the cost N7 removes): its documented rule
        n_max = max(1.0, ng.real, complex(Mt.index("al_rakic", lam_nm)).real)
        m = math.floor(n_max * d / (lam_nm / 1000))
        assert O.default_window(layers, d, lam_nm / 1000, ng) == (-m - G.MARGIN, m + G.MARGIN)
        return
    assert O.default_window(layers, d, lam_nm / 1000, ng) == G.solve(layers, d, lam_nm / 1000, 1.0, ng, 0.0, tol=1.0)["window"]


def _grating_world(**kw):
    p = {"bench": "grating", "grating": "g600", "profile": "sine", "light": "he_ne", "L_m": 1.0, **kw}
    msgs = []
    w = VZ.Simulation(p, 1, lambda m, b=None: msgs.append((m, b)))
    w.header()
    w.advance(0.0)
    return w, w.frame()[0], msgs


def test_the_check_of_the_truncation_says_whose_number_it_is():
    """A relief shows the solver's own estimate of its error at every wavelength, the lamp's too (it was shown the change
    with 3/4 of the window, and with the lamp nothing); the aluminium lines, whose window is stated here, the change with
    3/4 of it, and in the lamp's light that it was not estimated (step E-FIX)."""
    def check(**kw):
        w, _fr, msgs = _grating_world(**kw)
        w._checks()
        return w, [m for m, _b in msgs if m.get("id") == "truncation"][-1]
    w, c = check()
    r = w.run["res"]
    assert c["value"] == max(r["s"]["truncation"], r["p"]["truncation"]) > 0 and c["ok"] is True and c["tol"] == G.TOLERANCE
    assert "narrower windows" in str(c["note"]) and r["p"]["converged"] and r["s"]["converged"]
    w, c = check(profile="steps", light="lamp")
    runs = w.strips[w.Ls[0]]["runs"]
    assert len(runs) == 31 and c["value"] == max(q["trunc"] for q in runs) > 0 and c["ok"] is True and "info" not in c
    w, c = check(profile="lines")
    assert "3/4" in str(c["note"]) and "converged" not in w.run["res"]["p"] and 0 < c["value"] < 1e-3
    w, c = check(profile="lines", light="lamp")
    assert c["value"] is None and c["info"] is True and "not estimated" in str(c["note"])


def test_an_order_s_power_is_the_mean_of_s_and_p():
    """An order's power on the screen is the mean of its s and p powers after the back face (the lasers at 45° to the
    grooves, the lamp unpolarised); the frame's P1 is that of order +1 (review R-S38 F7)."""
    w, fr, _m = _grating_world()
    o1 = w.raw[1]
    assert o1["P"] == pytest.approx(0.5 * (o1["Ps"] + o1["Pp"]), rel=1e-15)
    assert o1["P"] == pytest.approx(0.5 * (o1["Ts"] * o1["ts"] + o1["Tp"] * o1["tp"]), rel=1e-15)
    assert fr["meas"]["P1"] == pytest.approx(100 * o1["P"], rel=1e-5)
    assert fr["meas"]["P0"] == pytest.approx(100 * w.raw[0]["P"], rel=1e-5)
    assert fr["meas"]["R_back"] == pytest.approx(100 * w.run["R"], rel=1e-5)          # not the absorbed light
    assert fr["meas"]["R_back"] != pytest.approx(100 * w.run["A"], rel=1e-2)
    # each spot's footprint: the beam's width at that distance over cos²θ
    wz = O.beam_width(w.B, kit.Z_DIAPHRAGM + 1.0)
    assert fr["spots"]["1"][2] == pytest.approx(1e3 * wz / math.cos(o1["th"]) ** 2, rel=1e-5)


def test_the_orders_on_the_screen_and_the_trapped_ones():
    """The orders kept: |m| ≤ 3, or 10⁻³ of the brightest order; 300 lines/mm's aluminium lines keep −5…5 (orders ±4 at
    5.3·10⁻³ of the brightest), five of them on the screen 1.20 m wide at 1 m, and list +6 as trapped in the plate."""
    w, fr, _m = _grating_world(grating="g300", profile="lines")
    assert sorted(w.raw) == list(range(-5, 6)) and fr["meas"]["n_on"] == 5
    assert min(o["P"] for o in w.raw.values()) < 1e-2 * max(o["P"] for o in w.raw.values())
    assert [o["m"] for o in w.orders if o.get("trapped")] == [6]


def test_the_lamp_s_slit_image_and_a_laser_s_colour():
    """The lamp's slit image is 2 mm wide on the screen (order 0 of 100 lines/mm at 1 m: its pixels within half its peak
    span 2 mm within a pixel); the He-Ne's line is drawn in its CIE colour (review R-S38 N5)."""
    st = O.lamp_strip("g100", "lines", 1.0)
    Y, x = st["Y"], st["x"]
    c = np.abs(x) < 0.01
    width = float(np.ptp(x[c][Y[c] >= 0.5 * Y[c].max()])) + float(x[1] - x[0])
    assert width == pytest.approx(kit.LAMP_SLIT_IMAGE_M, abs=float(x[1] - x[0]) + 1e-12)
    assert O.line_rgb(632.8) == O.line_rgb(632.81646) and O.line_rgb(632.8)[0] > 200 > O.line_rgb(632.8)[1]
    assert O.line_rgb(632.8) == [255, 0, 0]
    # the lasers' lines (625–645 nm) saturate the red at any exposure that keeps the line visible; the rule (ȳ = 0.9,
    # exposure 8) pinned where it shows: a 550 nm line is drawn full green, not 248
    assert O.line_rgb(550.0) == [0, 255, 0]


# --- the soap film ---------------------------------------------------------------------------------------------------
def _single_film(n, d, lam, th):
    """R of a film n, d between air on both sides, unpolarised, by the closed form r = (r₀₁ + r₁₂e^{2iβ}) /
    (1 + r₀₁r₁₂e^{2iβ})."""
    c0 = math.cos(th)
    c1 = math.sqrt(1 - (math.sin(th) / n) ** 2)
    beta = 2 * math.pi * n * d * c1 / lam
    out = 0.0
    for pol in "sp":
        if pol == "s":
            r01 = (c0 - n * c1) / (c0 + n * c1)
        else:
            r01 = (n * c0 - c1) / (n * c0 + c1)
        r12 = -r01
        e = cmath.exp(2j * beta)
        out += 0.5 * abs((r01 + r12 * e) / (1 + r01 * r12 * e)) ** 2
    return out


@pytest.mark.parametrize("d,th", [(100.0, 0.0), (300.0, 0.0), (1000.0, 45.0)])
def test_the_film_against_the_single_film_formula(d, th):
    R = O.film_spectrum(d, th)
    lam = np.asarray(kit.FILM_LAM_NM, float)
    nw = np.asarray(D.water_index(lam, 20.0), float)
    want = [_single_film(n, d, l, math.radians(th)) for n, l in zip(nw, lam)]
    assert np.max(np.abs(R - want)) < 1e-13


def test_the_film_s_colours_are_the_design_s():
    """AB4 design §3.4 (T): 100 nm #858684, 200 nm purple #4e0062 in 6504 K light, 100 nm #ac7c41 under the lamp."""
    hexes = lambda c: "#" + "".join(f"{v:02x}" for v in c)   # noqa: E731
    assert hexes(O.film_colour(O.film_spectrum(100, 0), 6504.0)[0]) == "#858684"
    assert hexes(O.film_colour(O.film_spectrum(200, 0), 6504.0)[0]) == "#4e0062"
    assert hexes(O.film_colour(O.film_spectrum(100, 0), 2856.0)[0]) == "#ac7c41"


# --- polarisers ------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("setup", ["two", "three", "brewster", "fifty", "analyser"])
@pytest.mark.parametrize("sheet", ["ideal", "hn38"])
@pytest.mark.parametrize("light", ["laser", "lamp"])
def test_the_matrices_against_the_closed_forms(setup, sheet, light):
    for a in (0.0, 20.0, 45.0, 90.0, 133.0):
        assert O.polar_reading(setup, sheet, light, a)["I"] == pytest.approx(O.polar_closed(setup, sheet, light, a),
                                                                             abs=1e-14)


def test_the_real_sheets_crossed_and_the_third():
    """E-DATA's crossed pair of the real sheet at 635 nm (0.0021 %, the laser 100 : 1 along the polariser); ideal sheets:
    half the lamp's light parallel, none crossed, 12.5 % with the third at 45°."""
    assert 100 * O.polar_reading("two", "hn38", "laser", 90.0)["I"] == pytest.approx(0.0021, abs=5e-5)
    v = O.polar_reading("three", "ideal", "lamp", 90.0)
    assert v["I"] == pytest.approx(0.125, abs=1e-14)
    assert O.polar_reading("two", "ideal", "lamp", 0.0)["I"] == pytest.approx(0.5, abs=1e-14)


def test_brewster_s_plate_stands_at_one_angle():
    """The plate stands at Brewster's angle for 550 nm (56.63°) for every colour and light (review R-S38 F5): an ideal
    analyser across the reflected light reads 7.6·10⁻⁶ % of the lamp's light (its other colours' p light, written out
    here by Fresnel's R_p at that one angle) and 4.2·10⁻⁷ % of the laser's, not 0."""
    th = O.plate_angle("brewster")
    assert math.degrees(th) == pytest.approx(56.6337, abs=1e-4)
    lam = O.LAMP_NM
    from lfphys.core.optics import radiation
    from lfphys.tools import colour
    w = radiation.planck_lambda(lam * 1e-9, kit.LAMP_T) * colour.cmf(lam, "y")
    w = w / w.sum()
    rp = np.array([IF.fresnel(1.0, Mt.index(kit.PLATE_GLASS, float(x)).real, th, "p")[2] for x in lam])
    lamp = O.polar_reading("brewster", "ideal", "lamp", 90.0)["I"]
    assert lamp == pytest.approx(float(np.sum(w * rp)) / 2, rel=1e-9)
    assert round(100 * lamp, 7) == 7.6e-6
    laser = O.polar_reading("brewster", "ideal", "laser", 90.0)["I"]
    assert round(100 * laser, 8) == 4.2e-7
    w = WD.PolarWorld({"bench": "polar", "setup": "brewster", "sheet": "ideal", "plight": "laser"}, 1,
                      lambda m, b=None: None)
    assert w.header()[0]["bench"]["glass_deg"] == pytest.approx(math.degrees(th), abs=1e-12)


def test_the_laser_straight_into_the_analyser():
    """No polariser (review R-S38 F2, STATUS V59 (ac)): the diode laser 100 : 1 into the real analyser gives at most
    74.43 % and at least 0.75 % (the laser's own ratio sets the minimum, not the sheet's k₂); the lamp's light reads
    the same at every angle."""
    k1, k2 = O.sheet_k("hn38", np.array([635.0]))
    hi = 100 * O.polar_reading("analyser", "hn38", "laser", 0.0)["I"]
    lo = 100 * O.polar_reading("analyser", "hn38", "laser", 90.0)["I"]
    assert hi == pytest.approx(100 * (100 * k1[0] + k2[0]) / 101, rel=1e-12) and round(hi, 2) == 74.43
    assert lo == pytest.approx(100 * (k1[0] + 100 * k2[0]) / 101, rel=1e-12) and round(lo, 2) == 0.75
    lamp = [O.polar_reading("analyser", "hn38", "lamp", a)["I"] for a in (0.0, 37.0, 90.0)]
    assert max(lamp) - min(lamp) < 1e-15 and round(100 * lamp[0], 2) == 38.70
    # the lamp's colour behind the analyser alone: half of each wavelength, the same at every angle
    assert O.polar_reading_mono("analyser", "ideal", 550.0, 90.0) == pytest.approx(0.5, abs=1e-15)
    assert O.polar_colour("analyser", "hn38", 0.0) == O.polar_colour("analyser", "hn38", 90.0)


def test_the_colour_behind_three_sheets():
    """The lamp's colour behind the analyser is computed for the set-up shown (review R-S38 F7): behind three ideal
    sheets (0°, 45°, 90°) one wavelength passes 1/8, behind two crossed nothing; the Polarisers' frame and the Watch's
    frame at 13 s (the third sheet in) carry the three sheets' colour, not the crossed pair's."""
    assert O.polar_reading_mono("three", "ideal", 550.0, 90.0, 45.0) == pytest.approx(0.125, abs=1e-15)
    assert O.polar_reading_mono("two", "ideal", 550.0, 90.0) == pytest.approx(0.0, abs=1e-15)
    three, two = O.polar_colour("three", "hn38", 90.0), O.polar_colour("two", "hn38", 90.0)
    assert three != two and sum(three) > 100 > sum(two)
    w = WD.PolarWorld({"bench": "polar", "setup": "three", "sheet": "hn38", "plight": "lamp"}, 1, lambda m, b=None: None)
    w.advance(90.0)
    assert w.frame()[0]["rgb"] == three
    tw = WD.TurningWorld({"bench": "turning", "sheet": "hn38"}, 1, lambda m, b=None: None)
    tw.advance(13.0)
    assert tw.frame()[0]["rgb"] == three
    assert tw.header()[0]["bench"]["I_max"] == pytest.approx(VZ.WATCH["par"], abs=0.005)


def test_the_watch_numbers_are_the_world_s():
    w = WD.TurningWorld({"bench": "turning", "sheet": "hn38"}, 1, lambda m, b=None: None)
    assert round(w._value(0.0), 2) == VZ.WATCH["par"] == round(w._value(5.0), 2)
    assert round(w._value(2.5), 4) == VZ.WATCH["crossed"]
    rec = VZ.VIZ["recordings"][0]
    assert [c["at"] for c in rec["captions"]][1:3] == [2.5, 5.0]
    # the poster frame: the middle sheet at 45° to both, the light back (review R-S38, the builder's open item 5)
    assert rec["poster"] == 16.5 and round(w._value(16.5), 2) == VZ.WATCH["third"]
    assert round(w._value(13.0), 2) == VZ.WATCH["third"]
    assert 100 * O.polar_reading("three", "ideal", "lamp", 90.0)["I"] == pytest.approx(VZ.WATCH["ideal"], abs=1e-9)


# --- the bench's lab references ------------------------------------------------------------------------------------------
def test_the_lab_references():
    r = VZ.lab_reference("lambda", {}, {}, "lam_640")
    assert r["value"] == pytest.approx(0.640, abs=1e-12)
    assert VZ.lab_reference("lambda", {}, {}, "lam_he_ne")["value"] == pytest.approx(0.63281646, abs=1e-12)
    assert VZ.lab_reference("young", {}, {}, "young_diode")["value"] == pytest.approx(0.635, abs=1e-12)


# --- the ways of the bench ---------------------------------------------------------------------------------------------
def _sitelib():
    if "lfsite_sitelib" in sys.modules:
        return sys.modules["lfsite_sitelib"]
    spec = importlib.util.spec_from_file_location("lfsite_sitelib", registry.ROOT / "site" / "sitelib.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def built():
    """The build's index and the keys this code expects (a key missing from the build fails the test)."""
    if not ATLAS_DIR:
        return None
    idx = json.loads((Path(ATLAS_DIR) / V / "index.json").read_text(encoding="utf-8"))
    plan = _sitelib().planned_world(V)
    want = _sitelib().expected(plan)
    have_r = {r["id"]: r for r in idx.get("recordings") or []}
    have_a = {a["id"]: a for a in idx.get("atlases") or []}
    stale = [rid for rid, key in want["recordings"].items() if (have_r.get(rid) or {}).get("key") != key] + \
        [aid for aid, key in want["atlases"].items() if (have_a.get(aid) or {}).get("key") != key]
    assert not stale, f"the build at {ATLAS_DIR} has no current file of {stale} (code {want['code_hash']})"
    return {"recordings": have_r, "atlases": have_a}


_MAN = {}


def _manifest(built, aid):
    if aid not in _MAN:
        mf = Path(ATLAS_DIR) / V / built["atlases"][aid]["file"]
        man = json.loads(mf.read_text(encoding="utf-8"))
        pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
        _MAN[aid] = (mf, man, pool)
    return _MAN[aid]


def _index(spec, vals):
    i = 0
    for c in spec["controls"]:
        k = c["values"].index(vals[c["param"]])
        i = i * len(c["values"]) + k
    return i


def _point(built, aid, values):
    """The messages [(meta, blobs)] of a point: the built atlas's, or computed now by the atlas's runner; None when the
    point is refused."""
    spec = SPECS[aid]
    vals = {**A.defaults(spec), **values}
    if built is not None:
        mf, man, pool = _manifest(built, aid)
        p = man["points"][_index(spec, vals)]
        if not p or not p[0]:
            return None
        return list(headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool))
    try:
        msgs, _oc = A.run_point(V, spec, vals)
    except headless.PointRefused:
        return None
    return msgs


def _last(msgs, L=None):
    """The last frame's measurables, or on an axis over the screen's distance those of the position L."""
    fr = [m for m, _b in msgs if m.get("type") == "frame"]
    if L is not None:
        fr = [m for m in fr if abs(m["meas"]["L"] - L) < 1e-9]
    return fr[-1]["meas"]


def _reading(x, division):
    return division * round(x / division)


def _lam_sin(d_um, x_mm, L_m):
    return 1000 * d_um * x_mm / math.hypot(x_mm, 1000 * L_m)


#: README §1's ways of part 1 (the He-Ne, the screen at 1 m, read to the ruler's millimetre and the tape's millimetre):
#: λ by sin θ (%), by x/L at 600 lines/mm (%), by the bench scale's L at 600 lines/mm (%), the diode unit at 640 nm
#: taken as 635 nm (%)
WAYS_LAMBDA = {"sin": 0.3, "xl_600": 8.05, "rider_600": -1.30, "nominal_640": -0.75}


def test_ways_of_the_wavelength(built):
    """Part 1: with sin θ every grating gives λ within the readings' rounding (within 0.3 % but for LD 469 98, whose
    order +1 lies 5 mm from the centre: a 0.5 mm reading is 10 %); x/L for sin θ at 600 lines/mm gives +8.05 %; the
    bench scale's L (15 mm too long) −1.30 %; a unit at 640 nm taken as LD's printed 635 nm is 0.75 % off."""
    for g, tol in (("g100", 0.01), ("g300", 0.004), ("g600", 0.003)):
        m = _last(_point(built, "lab.lambda", {"gl": g, "ll": "he_ne"}), 1.0)
        lam = _lam_sin(m["d_um"], _reading(m["x1"], 1), _reading(m["L"], 0.001))
        assert abs(lam / 632.81646 - 1) < tol, (g, lam)
    m = _last(_point(built, "lab.lambda", {"gl": "g600", "ll": "he_ne"}), 1.0)
    lam_xl = 1000 * m["d_um"] * m["x1"] / (1000 * m["L"])
    assert 100 * (lam_xl / 632.81646 - 1) == pytest.approx(WAYS_LAMBDA["xl_600"], abs=0.02)
    lam_r = _lam_sin(m["d_um"], m["x1"], m["L_rider"])
    assert 100 * (lam_r / 632.81646 - 1) == pytest.approx(WAYS_LAMBDA["rider_600"], abs=0.02)
    m = _last(_point(built, "lab.lambda", {"gl": "g600", "ll": "d640"}), 1.0)
    assert m["lam"] == 640.0
    assert 100 * (635.0 / _lam_sin(m["d_um"], m["x1"], m["L"]) - 1) == pytest.approx(WAYS_LAMBDA["nominal_640"],
                                                                                    abs=0.02)
    m = _last(_point(built, "lab.lambda", {"gl": "g300", "ll": "he_ne"}), 1.0)
    assert m["dpm"] == pytest.approx(2 * m["x1"], rel=1e-5)        # the pair's distance is 2x, not x (6 digits)


#: README §1's ways of part 2 (the diode, the screen at 1 m): λ from the first fringe beside the centre (%) and from the
#: last fringe seen over the fringes counted (%), for g 0.25, 0.50, 0.75, 1.00 mm
WAYS_YOUNG = {"first": [-20.4, -4.8, -1.7, -0.6], "last": [1.0, 20.4, 50.2, 44.4], "n": [3, 5, 6, 9]}


def test_ways_of_young_s_slits(built):
    """Part 2: the fringes as an eye counts them. The first fringe beside the centre gives λ within 2 % only where the
    slits are far apart (g ≥ 0.75 mm); at g = 0.25 mm one slit's pattern pulls it 20 % inwards. Over the fringes
    counted to the last one seen, a missing fringe (g/b = 5: the fifth) makes w too large."""
    firsts, lasts, ns = [], [], []
    for g in ("d85_025", "d85_050", "d85_075", "d85_100"):
        m = _last(_point(built, "lab.young", {"dl": g, "las": "diode"}), 1.0)
        lam1 = 1000 * m["x_first"] * m["g"] / m["L"]
        laml = 1000 * m["x_last"] / m["n_last"] * m["g"] / m["L"]
        firsts.append(round(100 * (lam1 / 635.0 - 1), 1))
        lasts.append(round(100 * (laml / 635.0 - 1), 1))
        ns.append(m["n_last"])
    assert firsts == WAYS_YOUNG["first"]
    assert lasts == WAYS_YOUNG["last"] and ns == WAYS_YOUNG["n"]
    for x in WAYS_YOUNG["first"][:3] + WAYS_YOUNG["last"][1:]:
        assert _in_readmes(f"{abs(x):.1f} %"), x
    m = _last(_point(built, "lab.young", {"dl": "d85_100", "las": "he_ne"}), 1.0)
    assert m["I_c"] < 0.3                                         # the He-Ne's beam barely reaches the slits


def test_ways_of_malus_s_law(built):
    """Part 3 on Explore «Polarisers»: with real sheets in the lamp's light the parallel pair passes 29.96 % (not 50 %)
    and the crossed 0.0049 %; three real sheets crossed 5.72 % (ideal 12.5 %)."""
    def at(vals, a):
        msgs = _point(built, "polar", vals)
        return [m for m, _b in msgs if m.get("type") == "frame" and m["meas"]["alpha"] == a][-1]["meas"]
    assert round(at({"su": "two", "sh": "hn38", "pl": "lamp"}, 0.0)["I"], 2) == 29.96
    assert round(at({"su": "two", "sh": "hn38", "pl": "lamp"}, 90.0)["I"], 4) == 0.0049
    assert round(at({"su": "three", "sh": "hn38", "pl": "lamp"}, 90.0)["I"], 2) == 5.72
    assert round(at({"su": "three", "sh": "ideal", "pl": "lamp"}, 90.0)["I"], 2) == 12.5
    assert round(at({"su": "analyser", "sh": "hn38", "pl": "laser"}, 90.0)["I"], 2) == 0.75   # the laser not wholly polarised


def test_the_bench_is_a_bench_with_a_task_sheet():
    lab = next(s for s in VZ.VIZ["screens"] if s["kind"] == "lab")
    assert [s["id"] for s in lab["steps"]] == ["lambda", "young", "malus"]
    assert not {"questions", "teacher", "grading"} & set(lab["worksheet"])


# --- with a built atlas ------------------------------------------------------------------------------------------------
def _read(path: Path):
    data = gzip.decompress(path.read_bytes())
    return [m for _off, m in protocol.iter_stream(data, len(protocol.MAGIC))]


@pytest.mark.skipif(not ATLAS_DIR, reason=NO_ATLAS)
@pytest.mark.parametrize("aid", ["slits", "gratings", "film", "polar", "lab.lambda", "lab.young"])
def test_built_atlases_end_with_every_check(built, aid):
    mf, man, _pool = _manifest(built, aid)
    n_ok = 0
    for i, p in enumerate(man["points"]):
        if not p or not p[0]:
            continue
        msgs = [protocol.peek_meta(m) for m in _read(mf.parent / p[0])]
        last = {}
        for m in msgs:
            if m.get("type") == "check":
                last[m["id"]] = m
        for cid, c in last.items():
            if c.get("info"):
                continue
            ok = c["ok"] if "ok" in c else (c.get("rel") is None or abs(c["rel"]) <= c["tol"])
            assert ok, (aid, i, cid, c.get("value"), c.get("ref"))
        n_ok += 1
    expected_refused = {"slits": 0, "gratings": 6, "film": 0, "polar": 0, "lab.lambda": 0, "lab.young": 0}
    assert len(man["points"]) - n_ok == expected_refused[aid]


@pytest.mark.skipif(not ATLAS_DIR, reason=NO_ATLAS)
def test_built_recording_captions(built):
    """Every number of the Watch's captions is the recording's own frame's."""
    msgs = [protocol.peek_meta(m) for m in _read(Path(ATLAS_DIR) / V / built["recordings"]["turning"]["file"])]
    frames = {round(m["t"], 2): m["meas"] for m in msgs if m.get("type") == "frame"}
    assert round(frames[0.0]["I"], 2) == VZ.WATCH["par"] == round(frames[5.0]["I"], 2)
    assert round(frames[2.5]["I"], 4) == VZ.WATCH["crossed"]
    assert round(frames[13.0]["I"], 2) == VZ.WATCH["third"]


def test_the_readme_s_numbers_are_the_bench_s():
    """README §1's numbers, computed here and found in both READMEs (the Russian with the decimal comma)."""
    he = O.slit_pattern("he_ne", "d85_100", 1.0)
    di = O.slit_pattern("diode", "d85_100", 1.0)
    d50 = O.slit_pattern("diode", "d85_050", 1.0)
    d25 = O.slit_pattern("diode", "d85_025", 1.0)
    want = {
        f"{1e3 * he['w_diaphragm']:.2f} mm": "0.29 mm", f"{100 * he['frac']:.2f} %": "0.63 %",
        f"{100 * he['peak']:.2f} %": "0.25 %", f"{100 * di['frac']:.1f} %": "19.4 %",
        f"{100 * (1 - d50['x1'] / d50['w_ref']):.1f} %": "4.8 %",
        f"{100 * (1 - d25['x1'] / d25['w_ref']):.0f} %": "20 %",
    }
    g = O.grating_orders("g600", "sine", 632.8)
    o1 = next(x for x in g["orders"] if x["m"] == 1)
    want[f"{100 * o1['Ts']:.1f} %"] = "42.5 %"
    want[f"{100 * o1['Tp']:.1f} %"] = "36.8 %"
    want[f"{100 * float(O.scalar_values('sine', 632.8, [1])[0]):.1f} %"] = "33.9 %"
    gh = O.grating_orders("g600", "sine", kit.LASERS["he_ne"]["lam"] * 1e9)
    oh = next(x for x in gh["orders"] if x["m"] == 1)
    want[f"{math.degrees(oh['th']):.2f}°"] = "22.31°"
    want[f"{1e3 * O.x_on_screen(oh, 1.0):.0f} mm"] = "410 mm"
    want[f"{1e3 * (math.tan(oh['th']) - O.x_on_screen(oh, 1.0)):.2f} mm"] = "0.15 mm"
    g1 = {o["m"]: o for o in O.grating_orders("g100", "lines", 632.8)["orders"]}
    want[f"{100 * (1 - g1[0]['Ts'] / 0.25):.1f} %"] = "6.6 %"
    st = O.lamp_strip("g600", "sine", 1.0)
    a, b = st["ends"][1]
    want[f"{1e3 * (b - a):.0f} mm"] = "215 mm"
    pol = {"10.39 %": 100 * O.polar_reading("three", "hn38", "laser", 90.0)["I"],
           "24.75 %": 100 * O.polar_reading("three", "ideal", "laser", 90.0)["I"],
           "0.19 %": 100 * O.polar_reading("fifty", "ideal", "lamp", 90.0)["I"],
           "74.43 %": 100 * O.polar_reading("analyser", "hn38", "laser", 0.0)["I"],
           "0.75 %": 100 * O.polar_reading("analyser", "hn38", "laser", 90.0)["I"],
           "38.70 %": 100 * O.polar_reading("analyser", "hn38", "lamp", 0.0)["I"]}
    for s, v in pol.items():
        want[f"{v:.2f} %"] = s
    for got, s in want.items():
        assert got == s, (got, s)
        assert _in_readmes(s), s
    for s in ("29.96 %", "0.0049 %", "5.72 %", "0.0021 %", "8.05 %", "8.09 %", "−1.30 %", "0.75 %", "20.4 %", "1.7 %",
              "0.6 %", "#858684", "#4e0062", "#ac7c41", "7.6·10⁻⁶ %", "4.2·10⁻⁷ %", "56.6°", "1.47 %", "1.34 %",
              "−0.88 %", "−1.72 %"):
        assert _in_readmes(s), s
    rider = {f"{100 * (10 / 6 * 1000 * x / math.hypot(x, 1.0 + off) / 632.81646 - 1):.2f} %".replace("-", "−")
             for off in (0.010, 0.020) for x in [O.x_on_screen(oh, 1.0)]}
    assert rider == {"−0.88 %", "−1.72 %"}
