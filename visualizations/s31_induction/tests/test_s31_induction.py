# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S31's bench (AB4 design §4.2; RULES.md §10): the kit's printed and assumed values; the engine's tables recomputed
at their nodes; the worlds against the engine's closed forms and second methods, each test failing when a sign, a
factor 2 or a unit changes (a pole, a ground clip, a direction, the meter's input, a ring's slit); the refusals; every
way of the bench with its computed outcome, read as the instruments read it and pinned to the digits the README prints
(EN and RU); the Watch captions' numbers; and what a student reads (review R-W31 F-9): the frames' units, signs and
causality by balances rebuilt from the frames alone, the labels against what they set, every number of the README's
section 1, the Lab's columns evaluated on its points, no text with an unfilled place.

A way's points are read from a built atlas when ``LFVIZ_S31_ATLAS=<a recordings folder>`` names one (a private build
of ``site/record.py --world s31_induction``) with the keys this code expects — the tests named «built» then also check
every point of every atlas (its checks all ✓) and the recordings' captions; otherwise the points are computed by the
atlas's own runner (``site/atlas.py run_point``), which gives the same numbers."""

import gzip
import importlib.util
import json
import math
import os
import re
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "site"))
import atlas as A  # noqa: E402

from lfphys.core.em import induction as ind  # noqa: E402
from lfphys.theories.models.iron_core import LD_COILS  # noqa: E402
from lfviz import expr, headless, registry  # noqa: E402
from s31_induction import viz as VZ  # noqa: E402
from s31_induction.engine import kit  # noqa: E402
from s31_induction.engine import worlds as WD  # noqa: E402
from s31_induction.engine.table_data import TABLES  # noqa: E402

V = "s31_induction"
ATLAS_DIR = os.environ.get("LFVIZ_S31_ATLAS")
SPECS = {s["id"]: s for s in registry.atlases_of(registry.load(V))}
NO_ATLAS = "LFVIZ_S31_ATLAS=<recordings folder of a private build>"
README = {lang: (HERE.parents[1] / f).read_text(encoding="utf-8") for lang, f in (("en", "README.md"),
                                                                                  ("ru", "README.ru.md"))}


def _world(preset, **over):
    p, err = VZ.SCHEMA.resolve(preset, over)
    assert not err, err
    msgs = []
    return VZ.Simulation(p, 1, lambda m, b=None: msgs.append((m, b))), msgs


def _run(preset, **over):
    w, msgs = _world(preset, **over)
    w.header()
    w.advance(w.t_end if hasattr(w, "t_end") else 1.0)
    return w, msgs


_ONCE = {}


def _once(preset, **over):
    """``_run``, each world computed once for all the tests that only read it (a frame depends on ``t`` alone)."""
    key = (preset, tuple(sorted(over.items())))
    if key not in _ONCE:
        _ONCE[key] = _run(preset, **over)
    return _ONCE[key]


def _checks(msgs):
    return {m["id"]: m for m, _b in msgs if m.get("type") == "check"}


def _printed(x, fmt, unit=""):
    return format(x, fmt).replace("-", "−") + unit


def _in_readmes(s):
    """The English form in README.md and the Russian (the decimal comma) in README.ru.md."""
    return s in README["en"] and s.replace(".", ",") in README["ru"]


# --- the kit ---------------------------------------------------------------------------------------------------------
def test_the_kit_s_printed_and_assumed_values():
    assert {c: (kit.coil_data(c)["turns"], kit.coil_data(c)["R"], kit.coil_data(c)["L"]) for c in kit.COIL_IDS} == \
        {"562_13": (250, 0.6, 0.0022), "562_14": (500, 2.5, 0.009), "562_15": (1000, 9.5, 0.036)}
    assert kit.MAGNETS["d8x0dia"] == {"item": "ALB-D8X0DIA", "d": 0.0127, "l": 0.0254, "mass": 24.1e-3,
                                      "diametric": True}
    # the sellers' printed masses are the nominal volume × 7.5 g/cm³ to their digits (ALB's, E-IND's test likewise)
    for mid, m in kit.MAGNETS.items():
        vol = math.pi * (m["d"] / 2) ** 2 * m["l"]
        assert m["mass"] == pytest.approx(vol * kit.NDFEB_RHO, rel=2e-3), mid
    assert kit.BR == 1.30 and kit.BR_BAND == (1.29, 1.33)
    assert kit.G == pytest.approx(9.81571, abs=5e-6)
    # the generator's place: the winding's face (35 mm) + 10 mm + the magnet's radius
    assert kit.GEN_CENTRE == pytest.approx(0.035 + 0.010 + 0.00635, abs=1e-12)
    # the tubes: bores and walls as the catalogues print them
    assert {t: (round(2e3 * kit.TUBES[t]["r_in"], 3), round(1e3 * (kit.TUBES[t]["r_out"] - kit.TUBES[t]["r_in"]), 3))
            for t in kit.TUBE_IDS} == {"cu10": (13.0, 1.0), "cu15": (12.0, 1.5), "al10": (13.0, 1.0), "pmma": (16.0, 3.0)}
    # the names on the drawing: a metal tube's outer diameter × wall, the acrylic one's outer × inner diameter (mm)
    for t in kit.TUBE_IDS:
        ro, ri = 1e3 * kit.TUBES[t]["r_out"], 1e3 * kit.TUBES[t]["r_in"]
        assert kit.TUBES[t]["name"] == (f"{2 * ro:.0f} × {2 * ri:.0f}" if t == "pmma" else f"{2 * ro:.0f} × {ro - ri:.1f}")
    assert not kit.fits("d12x12", "cu15") and kit.fits("d10x20", "cu15") and kit.fits("d12x12", "cu10")
    # Lenz's rings at Labbox's printed minimums, the seller's photograph (review R-W31 F-2): one strip 160 mm over all,
    # its ends curled into the rings, whose centres are then (160 − 55)/2 mm from the needle; R = 2πa/(σA), the
    # rectangle's GMD, the inertia of the strip between the rings' centres and of the two rings by hand
    a = 0.027
    assert kit.RING_A == pytest.approx(a, abs=1e-15)
    assert kit.ring_R() == pytest.approx(2 * math.pi * a / (34.5e6 * 0.017 * 0.001), rel=1e-12)
    assert 6.6e-8 < kit.ring_L() < 6.9e-8
    mr = 2700 * 2 * math.pi * a * 0.017 * 0.001

    def inertia(arm):
        return 2700 * 2 * arm * 0.017 * 0.001 * (4 * arm ** 2 + 0.017 ** 2) / 12 + \
            2 * mr * (a * a / 2 + 0.017 ** 2 / 12 + arm ** 2)
    assert kit.ARM == pytest.approx(0.0525, abs=1e-15) and kit.ARM_BAND == pytest.approx((0.0525, 0.075), abs=1e-15)
    assert kit.bar_inertia() == pytest.approx(inertia(0.0525), rel=1e-12)
    assert kit.bar_inertia(0.075) == pytest.approx(inertia(0.075), rel=1e-12)
    assert (round(1e7 * kit.bar_inertia()), round(1e7 * kit.bar_inertia(0.075))) == (535, 1067)
    assert kit.BAR["overall"] == 0.160 and kit.BAR["width"] == kit.RING["width"] and kit.BAR["thick"] == kit.RING["wall"]
    assert kit.R_LOAD == 10.0 and kit.TUBE_LENGTH == 1.0
    assert (kit.TUBES["al10"]["sigma"], kit.TUBES["al10"]["band"]) == (31.25e6, (31.0e6, 38.0e6))
    assert kit.skin_depth(100.0, 34.5e6) == pytest.approx(math.sqrt(2 / (100.0 * kit.MU0 * 34.5e6)), rel=1e-12)


def test_the_tables_are_the_engine_s_at_their_nodes():
    """engine/table_data.py against core.em.induction now: Ψ and dΨ/dz of 562 15 at 0 and 36 mm, the ring's Φ at a
    tilted node, the wall's K∞/σ, the generator's Ψ₀ (and that the stored grids are the module's)."""
    from s31_induction.engine import tables as TB
    assert TABLES["grids"] == {"z": list(TB.Z_GRID), "ring_alpha": list(TB.RING_ALPHA), "ring_y": list(TB.RING_Y),
                               "end_d": list(TB.END_D)}
    mag = kit.magnet("d15x30")
    w = kit.winding("562_15")
    tab = WD.coil_table("562_15")
    for zz, k in ((0.0, 250), (0.036, 286)):
        assert float(tab.psi[k]) == pytest.approx(ind.flux_linkage(mag, w, (0, 0, zz)), rel=1e-10)
        assert float(tab.dpsi[k]) == pytest.approx(ind.dlinkage_dz(mag, w, zz), rel=1e-9)
    assert float(tab(0.0)) == pytest.approx(0.0727061, rel=1e-6)          # wound turns: +0.118 % over E-IND's square
    rt = WD.ring_table()
    ia, iy = 22, 40
    assert float(rt.phi[ia, iy]) == pytest.approx(
        ind.bar_ring_flux(mag, kit.ring_winding(), kit.ARM, float(rt.alpha[ia]), float(rt.y[iy])), rel=1e-10)
    assert TABLES["walls"]["d12x12/13"]["k_inf"] == pytest.approx(
        ind.wall_drag(kit.magnet("d12x12"), 0.0065, 0.0075, 1.0), rel=1e-10)
    assert TABLES["walls"]["d12x12/13"]["k_inf"] == pytest.approx(4.09634e-8, rel=1e-5)   # E-IND's record
    g = TABLES["generator"]["562_15"]["psi"]
    assert g[0] == pytest.approx(ind.flux_linkage(kit.magnet("d8x0dia"), kit.winding("562_15"),
                                                  (0, 0, kit.GEN_CENTRE), (0, 0, 1), body_axis=(0, 1, 0)), rel=1e-10)
    assert np.allclose(g, g[0] * np.cos(2 * np.pi * np.arange(len(g)) / len(g)), rtol=0, atol=1e-12 * abs(g[0]))


# --- the coil --------------------------------------------------------------------------------------------------------
def test_pushed_through_the_lobes_and_their_signs():
    """At a constant speed the EMF is −Ψ'(z)v: its peak the table's steepest slope × v × the 5 MΩ share, its two
    lobes each Ψ(0) − Ψ(−0.25 m) and opposite; the other pole and the other ground clip each invert the trace."""
    w, m = _once("coil", coil="562_15", v=0.3)
    tab = WD.coil_table("562_15")
    share = WD.R_IN_OPEN / (WD.R_IN_OPEN + 9.5)
    assert float(np.max(w.ch1)) == pytest.approx(float(np.max(np.abs(tab.dpsi))) * 0.3 * share, rel=1e-4)
    lobe = float(tab(0.0) - tab(-0.25)) * share
    assert 1e-3 * w.s_pos[-1] * 1e3 == pytest.approx(lobe, rel=3e-4)
    assert w.s_neg[-1] == pytest.approx(-w.s_pos[-1], rel=1e-3)
    # the north pole first: the flux along +z grows as it enters, so the EMF in the turns' positive sense (counter-
    # clockwise about +z, terminal 1 → 2) is negative: with the clip on terminal 1 the entering lobe is below zero
    k_max, k_min = int(np.argmax(w.ch1)), int(np.argmin(w.ch1))
    assert k_min < k_max and float(np.interp(-0.036, w.rs, w.remf)) < 0
    # the readout «the first lobe's peak»: null until the earlier extreme is reached, then that extreme (negative here)
    w.t = 0.5 * float(w.ts[k_min])
    assert "lobe1" not in w.frame()[0]["meas"]
    w.t = w.t_end
    assert w.frame()[0]["meas"]["lobe1"] == pytest.approx(float(w.ch1[k_min]), rel=1e-6) and w.frame()[0]["meas"]["lobe1"] < 0
    s, _ = _once("coil", coil="562_15", v=0.3, pole="S")
    assert np.allclose(s.ch1, -w.ch1, rtol=0, atol=1e-9)
    g, _ = _once("coil", coil="562_15", v=0.3, ground="t2")
    assert np.allclose(g.ch1, -w.ch1, rtol=0, atol=1e-9)
    assert all(c.get("ok", True) for c in _checks(m).values())


def test_speed_doubles_the_peak_not_the_area():
    """Way of part 2: from 0.3 to 0.6 m/s the peak doubles and the lobe's area stays N ΔΦ."""
    a, _ = _once("coil", coil="562_14", v=0.3)
    b, _ = _once("coil", coil="562_14", v=0.6)
    assert float(np.max(b.ch1)) / float(np.max(a.ch1)) == pytest.approx(2.0, rel=1e-4)
    assert b.s_pos[-1] == pytest.approx(a.s_pos[-1], rel=5e-4)


def test_the_meter_s_display_lags_a_fast_pulse():
    """The 87V's MIN MAX (its display's response: one pole, 80 % in 100 ms) on the open coil: 81 % of the peak at
    0.3 m/s (the design's 81 %), about half at 1 m/s; its Peak MIN MAX (250 µs) is the peak itself."""
    w3, _ = _once("coil", coil="562_15", v=0.3)
    w1, _ = _once("coil", coil="562_15", v=1.0)
    for w, lo, hi in ((w3, 0.80, 0.82), (w1, 0.40, 0.55)):
        share = max(abs(w.mm_max[-1]), abs(w.mm_min[-1])) / float(np.max(np.abs(w.v_ba)))
        assert lo < share < hi, share
        assert float(np.nanmax(w.pk_max)) == pytest.approx(float(np.max(w.v_ba)), rel=2e-3)


def test_the_meter_s_display_as_it_reads():
    """The frame's 87V: on the mA input its display in mA, written as the meter writes it («12.11 mA», not «0.01211»),
    the value it shows the response at its last update (four a second), its accuracy the manual's; the MIN MAX the
    display's response, not its input; the Peak MIN MAX ±100 counts; the scope's error ±(3 % + 0.1 div + 1 mV)."""
    w, _ = _once("lab_dir", coil="562_15", motion="in", v=0.1)
    for t in (0.6, 1.3, 2.4):
        w.t = t
        f, _ = w.frame()
        m = f["meas"]
        j = int(t // 0.25)
        assert m["D"] == pytest.approx(round(float(np.interp(0.25 * j, w.ts, w.disp)), 2), abs=0.0051)
        txt = f["readings"]["AM"]
        assert txt.endswith(" mA") and float(txt.split()[0]) == pytest.approx(m["D"], abs=1e-9)
        assert 0.0 < m["D_err"] < 0.05 * abs(m["D"]) + 0.05
    k = len(w.ts) - 1
    assert w.mm_min[k] == pytest.approx(float(np.min(w.disp)), rel=1e-12) and w.mm_min[k] > float(np.min(w.meter_in))
    w.t = w.t_end
    m = w.frame()[0]["meas"]
    assert m["Pmin_err"] == pytest.approx(100 * 0.01, rel=1e-9)        # 60 mA range: 0.01 mA a count
    assert m["Vmax_err"] == pytest.approx(0.03 * abs(m["Vmax"]) + 0.1 * w.vdiv + 1e-3, rel=1e-6)
    assert all(m[k + "_err"] == pytest.approx(0.03 * abs(m[k]), rel=6e-3) for k in ("Spos", "Sneg"))      # the gain's 3 %
    o, _ = _once("coil", coil="562_15", v=0.3)
    o.t = 1.0
    fo = o.frame()[0]
    assert fo["readings"]["VM"].endswith(" V") and float(fo["readings"]["VM"].split()[0]) == fo["meas"]["D"]


def test_closed_coil_current_force_and_ledger():
    """Closed through the mA input (1.8 Ω): the current's peak below ε_max/R_total (the inductance lags it), the
    coil's force always against the hand's motion (Lenz), the hand's work = the heat + ½Li²; the scope shows 1.8 Ω × i."""
    w, m = _once("coil", coil="562_13", v=1.0, circuit="closed")
    R = 0.6 + 1.8
    assert 0.9 * float(np.max(np.abs(w.remf))) / R < float(np.max(np.abs(w.ri))) < float(np.max(np.abs(w.remf))) / R
    # the coil's force on the magnet, iΨ', opposes the motion (Lenz): the hand pushes against it; only where Ψ' changes
    # sign does the current, lagging by L/R ≈ 0.9 ms, briefly pull the magnet on (the field's stored energy returned)
    moving = np.abs(w.rv) > 0
    p = w.rF[moving] * w.rv[moving]
    assert np.mean(p <= 1e-15) > 0.95 and np.min(p) < -1e-2 and np.max(p) < 1e-2 * -np.min(p)
    assert w.work[-1] == pytest.approx(w.heat[-1], rel=1e-3)
    assert np.allclose(w.v_ba, 1.8 * w.i_s, rtol=0, atol=1e-15)
    assert _checks(m)["ledger"]["ok"]


def test_the_drop_lobes_and_free_fall():
    """Dropped open from 10 cm: the magnet falls freely (√(2gh) at the centre), its leaving lobe ×1.45 the entering
    one (it leaves faster), the entering lobe's area smaller (it starts inside the field); closed it is braked."""
    w, m = _once("lab_drop", coil="562_15", h=0.10)
    assert _checks(m)["freefall"]["value"] == pytest.approx(math.sqrt(2 * kit.G * 0.10), rel=1e-6)
    r = -float(np.min(w.ch1)) / float(np.max(w.ch1))
    assert r == pytest.approx(1.447, abs=0.003)
    assert -w.s_neg[-1] > w.s_pos[-1] * 1.0001
    c, mc = _once("lab_drop", coil="562_15", h=0.10, circuit="closed")
    assert _checks(mc)["braking"]["value"] < _checks(m)["freefall"]["value"]


def test_the_direction_of_the_induced_current():
    """FRP 8's lab: pushed in and pulled out give currents of opposite sign; so do the two poles; the 87V's red lead on
    terminal 2 reads the current positive when it leaves terminal 2."""
    def sign(**kw):
        w, _ = _once("lab_dir", **kw)
        k = int(np.argmax(np.abs(w.ri)))
        return math.copysign(1.0, float(w.ri[k])), w
    s_in, w_in = sign(motion="in", pole="N", v=0.1)
    s_out, w_out = sign(motion="out", pole="N", v=0.1)
    # pulled back out the way it came: from the centre to 25 cm before it, at −v (the EMF's sign alone would not show a
    # magnet pushed on through the far side, by the coil's symmetry)
    assert w_out.rs[0] == 0.0 and w_out.rs[-1] == pytest.approx(-0.25, abs=1e-12) and np.min(w_out.rv) == -0.1
    s_in_s, _ = sign(motion="in", pole="S", v=0.1)
    assert s_in == -s_out == -s_in_s
    # the meter shows that sign: its Peak MAX or MIN, whichever is larger, has it
    pk = w_in.pk_max[-1] if abs(w_in.pk_max[-1]) > abs(w_in.pk_min[-1]) else w_in.pk_min[-1]
    assert math.copysign(1.0, float(pk)) == s_in


# --- Lenz's rings ----------------------------------------------------------------------------------------------------
def test_lenz_rings_signs_and_the_cut_ring():
    """Pushed in, the closed ring is driven away (the bar turns to +α, along the magnet's motion); pulled out, it
    follows (−α); the cut ring does not move; the ledger closes."""
    a, ma = _once("rings", ring="closed", ring_move="in", ring_v=1.0)
    b, mb = _once("rings", ring="closed", ring_move="out", ring_v=0.2)
    c, mc = _once("rings", ring="cut", ring_move="in", ring_v=1.0)
    assert np.max(a.r["alpha"]) > 0.2 and np.min(a.r["alpha"]) > -1e-6
    assert np.min(b.r["alpha"]) < -0.2 and np.max(b.r["alpha"]) < 1e-6
    assert np.all(c.r["alpha"] == 0.0) and np.all(c.r["i"] == 0.0)
    for m in (ma, mb, mc):
        assert _checks(m)["ledger"]["ok"]
    # the skin depth in the unit it is given (review R-W31 F-4: metres were sent as mm)
    sk = _checks(ma)["skin"]
    assert sk["unit"] == "mm" and sk["value"] == pytest.approx(1e3 * kit.skin_depth(math.pi * 1.0 / 0.027, 34.5e6), rel=1e-9)
    assert sk["value"] == pytest.approx(19.9, abs=0.05) and sk["value"] > 10 * 1e3 * kit.RING["wall"]


# --- the pipe ----------------------------------------------------------------------------------------------------------
def test_pipe_terminal_speed_refusal_and_free_fall():
    """The copper tube's mid speed is m g / K of the engine's wall drag; the Ø12 magnet is refused in the 12.0 mm bore;
    the acrylic tube's gates time free fall; copper brakes more than aluminium (σ), and the 1.5 mm wall more than 1.0."""
    w, m = _once("pipe", tube="cu10", magnet="d12x12")
    c = _checks(m)
    assert c["terminal"]["value"] == pytest.approx(10.179e-3 * kit.G / (4.09634e-8 * 46e6), rel=2e-5)
    with pytest.raises(headless.PointRefused):
        _world("pipe", tube="cu15", magnet="d12x12")
    p, mp = _once("pipe", tube="pmma", magnet="d12x12")
    assert abs(_checks(mp)["free"]["rel"]) < 1e-8
    al, _ = _once("pipe", tube="al10", magnet="d10x20")
    cu, _ = _once("pipe", tube="cu10", magnet="d10x20")
    cu15, _ = _once("pipe", tube="cu15", magnet="d10x20")
    t = [x.runs[0]["t_bot"] - x.runs[0]["t_top"] for x in (al, cu, cu15)]
    assert t[0] < t[1] < t[2]
    assert t[1] / t[0] == pytest.approx(46.0 / 31.25, rel=0.02)
    assert _checks(m)["rm"]["ok"]


# --- the generator -----------------------------------------------------------------------------------------------------
def test_generator_amplitudes_and_the_motor_s_power():
    """The open coil's EMF Ψ₀ω (twice at twice the rate), the shorted current Ψ₀ω/|R + jωL|, the motor's mean power
    = the heat; the 87V reads the rms (amplitude/√2)."""
    o5, _ = _once("generator", gen_coil="562_15", rate=5.0, load="open")
    o10, _ = _once("generator", gen_coil="562_15", rate=10.0, load="open")
    psi0 = TABLES["generator"]["562_15"]["psi"][0]
    assert float(np.max(np.abs(o5.emf))) == pytest.approx(psi0 * 2 * math.pi * 5.0, rel=1e-4)
    assert float(np.max(np.abs(o10.emf))) == pytest.approx(2 * float(np.max(np.abs(o5.emf))), rel=1e-4)
    s, ms = _once("generator", gen_coil="562_13", rate=20.0, load="short")
    w = 2 * math.pi * 20.0
    amp = TABLES["generator"]["562_13"]["psi"][0] * w / abs(0.6 + 0.03 + 1j * w * 0.0022)
    assert _checks(ms)["amp"]["value"] == pytest.approx(amp, rel=2e-3)
    assert s.rd.value == pytest.approx(amp / math.sqrt(2), rel=5e-3)
    assert _checks(ms)["power"]["ok"]
    assert s.tq_mean > 0


# --- the Watch ---------------------------------------------------------------------------------------------------------
def test_watch_numbers_are_the_worlds():
    o, _ = _once("faraday")
    cl, _ = _once("faraday", circuit="closed")
    W = VZ.WATCH["faraday"]
    assert round(float(np.max(o.ch1)), 4) == W["peak"]
    assert round(float(o.s_pos[-1]) * 1e3, 2) == W["area"]
    tab = WD.coil_table("562_15")
    assert round(1e3 * float(tab(0.0) - tab(-0.25)), 2) == W["dpsi"]
    assert round(100 * float(max(o.mm_max[-1], -o.mm_min[-1])) / float(np.max(np.abs(o.v_ba)))) == W["disp"]
    assert round(1e3 * float(np.max(np.abs(cl.ri))), 2) == W["closed_peak"]
    assert round(1e3 * float(cl.heat[-1]), 3) == W["heat"]
    p, _ = _once("slow_fall")
    S = VZ.WATCH["slow_fall"]
    tc = p.runs[0]["t_bot"] - p.runs[0]["t_top"]
    tp = p.runs[1]["t_bot"] - p.runs[1]["t_top"]
    assert (round(tp, 3), round(tc, 2), round(100 * abs(p.runs[0]["v_mid"]), 2), round(tc / tp)) == \
        (S["free"], S["copper"], S["v"], S["ratio"])


# --- the built atlas ---------------------------------------------------------------------------------------------------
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


def _last(msgs):
    return [m for m, _b in msgs if m.get("type") == "frame"][-1]["meas"]


def _reading(x, division):
    return division * round(x / division)


def test_ways_of_part_1_the_display_and_the_ground(built):
    """Part 1 on its atlas: at 1 m/s the 87V's MIN MAX reads a fraction of the Peak MIN MAX (README: 562 15 pushed in,
    49 %; at 0.1 m/s 96 %; the current negative with the north pole first, so its MIN and Peak MIN); the scope's ground
    on terminal 2 swaps and inverts its Max and Min, the 87V reads the same."""
    a = _last(_point(built, "lab.direction", {"cl": "562_15", "dr": "in", "pl": "N", "v": 1.0, "gr": "t1"}))
    b = _last(_point(built, "lab.direction", {"cl": "562_15", "dr": "in", "pl": "N", "v": 1.0, "gr": "t2"}))
    slow = _last(_point(built, "lab.direction", {"cl": "562_15", "dr": "in", "pl": "N", "v": 0.1, "gr": "t1"}))
    assert a["Pmin"] < -100.0 and abs(a["Pmax"]) < 1e-2            # mA: the current flows one way only
    share = a["Dmin"] / a["Pmin"]
    share_slow = slow["Dmin"] / slow["Pmin"]
    assert 0.4 < share < 0.6 and share_slow > 0.95
    assert _in_readmes(f"MIN MAX reads {100 * share:.0f} %".replace("MIN MAX reads ", "")) and \
        f"its MIN MAX reads {100 * share:.0f} % of the Peak MIN MAX" in README["en"] and \
        f"MIN MAX показывает {100 * share:.0f} % от Peak MIN MAX" in README["ru"]  # i18n-ok: the Russian README's own words
    assert f"(at\n  0.1 m/s {100 * share_slow:.0f} %)" in README["en"] or f"0.1 m/s {100 * share_slow:.0f} %" in README["en"]
    assert b["Vmax"] == pytest.approx(-a["Vmin"], rel=1e-3) and b["Vmin"] == pytest.approx(-a["Vmax"], abs=1e-4)
    assert b["Pmin"] == a["Pmin"] and b["Dmin"] == a["Dmin"]
    # pulled out: the current reverses
    o = _last(_point(built, "lab.direction", {"cl": "562_15", "dr": "out", "pl": "N", "v": 1.0, "gr": "t1"}))
    assert o["Pmax"] > 100.0 and abs(o["Pmin"]) < 1e-2


def test_ways_of_part_2_line_and_area(built):
    """Part 2: the scope's Max against v is a line through 0 whose slope is the reference (each coil), the 87V's
    MIN MAX falls below it at high speed, the lobes' areas do not depend on v."""
    for cid in kit.COIL_IDS:
        vs, ys, areas = [], [], []
        for v in (0.1, 0.2, 0.3, 0.5, 0.7, 1.0):
            m = _last(_point(built, "lab.rate", {"v": v, "cl": cid}))
            vs.append(v); ys.append(m["Vmax"]); areas.append(m["Spos"])
        slope = float(np.dot(vs, ys) / np.dot(vs, vs))
        assert slope == pytest.approx(VZ.slope_ref(cid), rel=2e-4)
        assert max(areas) / min(areas) - 1 < 2e-3
    m1 = _last(_point(built, "lab.rate", {"v": 1.0, "cl": "562_15"}))
    assert m1["Dmax"] / m1["Vmax"] < 0.6


def test_ways_of_part_4_dipole_and_free_fall(built):
    """Part 4 on Explore «Pipe»: the dipole formula (the student's column, from the instruments' readings) is far below
    the measured speed for the long magnet (README ×{r}); the acrylic tube's gate time is shorter than free fall over
    1 m from rest (the magnet passes the top gate already moving)."""
    m = _last(_point(built, "pipe", {"tb": "cu10", "mg": "d10x20"}))
    v = 100 * m["L_g"] / _reading(m["gate"], 0.001)
    a = (m["bore"] + m["wall"]) / 2000
    vol = math.pi * (m["d_mm"] / 1000) ** 2 * m["l_mm"] / 1000 / 4
    vd = 100 * m["m_g"] / 1000 * float(f"{kit.G:.4f}") * 1024 * a ** 4 / (45 * m["Br"] ** 2 * vol ** 2 * m["sigma"] * 1e6
                                                                          * m["wall"] / 1000)
    assert 3.0 < v / vd < 4.5
    assert round(v / vd, 1) == 3.7                                # (the README's: test_every_number_of_the_readmes_section_1)
    p = _last(_point(built, "pipe", {"tb": "pmma", "mg": "d12x12"}))
    assert p["gate"] < math.sqrt(2 * 1.0 / kit.G)
    assert _point(built, "pipe", {"tb": "cu15", "mg": "d12x12"}) is None


# --- what the student reads (review R-W31 F-9) ---------------------------------------------------------------------------
def _frames(w, n=600, t0=0.0, t1=None):
    """The world's frames at n + 1 even times (its own ``frame``), as arrays by key; ``None`` where a value is absent."""
    ts = np.linspace(t0, w.t_end if t1 is None else t1, n + 1)
    out = []
    for t in ts:
        w.t = float(t)
        out.append(w.frame()[0])
    return ts, out


def _col(fr, key):
    return np.array([np.nan if f["meas"].get(key) is None else f["meas"][key] for f in fr])


def _cum(ts, y):
    return np.concatenate(([0.0], np.cumsum(np.diff(ts) * (y[1:] + y[:-1]) / 2)))


def _lag(ts, y, tau):
    """d' = (y − d)/τ from 0, y linear between its samples: the display's one pole, computed here."""
    d = np.zeros(len(ts))
    for k in range(1, len(ts)):
        h = ts[k] - ts[k - 1]
        s = (y[k] - y[k - 1]) / h
        d[k] = y[k] - s * tau + (d[k - 1] - y[k - 1] + s * tau) * math.exp(-h / tau)
    return d


@pytest.mark.parametrize("over", [dict(coil="562_14", v=1.0, circuit="closed"),
                                  dict(coil="562_15", v=0.3, circuit="closed", motion="inout"),
                                  dict(coil="562_13", motion="drop", h=0.10, circuit="closed", ground="t2", pole="S")])
def test_the_coil_bench_s_frames_balance_in_their_units(over):
    """From the frames alone, in the units their header prints: z's slope is v; L di/dt + R i = the EMF; the force opposes
    the motion and its work is W; Q = ∫R i² (and W − Q = ½Li² while the current flows); the scope's trace is 1.8 Ω · i with
    the clip's sign, its Max, Min and areas the trace's so far; MIN MAX the slow display's so far; the currents of the
    circuit drawn add up at the terminal."""
    w, _ = _once("coil", **over)
    B = w.header()[0]["bench"]
    ts, fr = _frames(w, 4000)
    z, v, i, emf, F = (_col(fr, k) for k in ("z", "v", "I", "emf", "F"))
    assert {m["id"]: m.get("unit") for m in w.header()[0]["measurables"]} | {"D": "mA"} == \
        {m["id"]: m.get("unit") for m in w.header()[0]["measurables"]}
    going = np.abs(v) > 0
    assert np.allclose(1e-2 * (z - z[0]), _cum(ts, v), rtol=0, atol=3e-4)                  # cm against m/s
    di = np.gradient(1e-3 * i, ts)
    smooth = np.ones(ts.size, bool)
    for k in np.flatnonzero(np.diff(going.astype(int)) != 0):
        smooth[max(0, k - 3):k + 5] = False
    smooth[:3] = smooth[-3:] = False
    assert np.allclose((B["L"] * di + (B["R"] + 1.8) * 1e-3 * i)[smooth], emf[smooth], rtol=0, atol=5e-3 * np.max(np.abs(emf)))
    W, Q = _col(fr, "W"), _col(fr, "Q")
    assert np.allclose(_cum(ts, -F * v), W, rtol=0, atol=2e-3 * W[-1])                     # mN · m/s · s = mJ
    assert np.allclose(1e-3 * _cum(ts, (B["R"] + 1.8) * i ** 2), Q, rtol=0, atol=2e-3 * Q[-1])
    assert np.allclose(W - Q, 1e3 * 0.5 * B["L"] * (1e-3 * i) ** 2, rtol=0, atol=2e-3 * W[-1])
    assert np.max(W - Q) > 0 and Q[-1] > 1.0
    side = 1.0 if B["ground"] == "t1" else -1.0
    ch = _col(fr, "V1")
    tc = np.array([f["circuit"]["t"] for f in fr])                   # (the scope's sample at or before the frame's time)
    assert np.all(tc <= ts + 1e-9) and np.max(ts - tc) < 1.01 * B["t_end"] / 2500
    assert np.allclose(ch, side * 1.8e-3 * np.interp(tc, ts, i), rtol=0, atol=5e-3 * np.max(np.abs(ch)))
    for key, run in (("Vmax", np.maximum.accumulate(ch)), ("Vmin", np.minimum.accumulate(ch))):
        assert np.allclose(_col(fr, key), run, rtol=0, atol=5e-3 * np.max(np.abs(ch))), key
    for key, y in (("Spos", np.clip(ch, 0, None)), ("Sneg", np.clip(ch, None, 0))):
        assert np.allclose(_col(fr, key), 1e3 * _cum(ts, y), rtol=0, atol=5e-3 * 1e3 * np.max(_cum(ts, np.abs(ch)))), key
    d = _lag(ts, i, 0.1 / math.log(5))
    for key, run in (("Dmax", np.maximum.accumulate(d)), ("Dmin", np.minimum.accumulate(d))):
        assert np.allclose(_col(fr, key), np.interp(tc, ts, run), rtol=0, atol=5e-3 * np.max(np.abs(d))), key
    shown = np.array([d[np.searchsorted(ts, 0.25 * math.floor(t / 0.25 + 1e-9) - 1e-9)] for t in ts])
    assert np.allclose(_col(fr, "D"), shown, rtol=0, atol=0.02 + 5e-3 * np.max(np.abs(d)))
    for key, run in (("Pmax", np.maximum.accumulate(i)), ("Pmin", np.minimum.accumulate(i))):
        y = _col(fr, key)
        assert np.allclose(y[5:], np.interp(tc, ts, run)[5:], rtol=0, atol=2e-2 * np.max(np.abs(i))), key
    # the circuit drawn: the coil's current enters at a and leaves at b into the meter and the probe (tip on b, or on a)
    for f in fr[::400] + [fr[int(np.argmax(np.abs(i)))]]:
        c, vb = f["circuit"]["i"], f["circuit"]["v"]["b"] - f["circuit"]["v"]["a"]
        assert c["L"] == pytest.approx(c["AM"] + side * c["P1"], abs=2e-9) and 1e3 * c["L"] == pytest.approx(f["meas"].get("I", 0.0), abs=1e-4)
        # the frame rounds i and v_b to 9 significant digits (v_a is 0): below 1 A and 1 V at most 1.8 × 0.5e-9 + 0.5e-9
        assert vb == pytest.approx(1.8 * c["L"], abs=2e-9) and f["bodies"]["M"]["z"] == pytest.approx(1e-2 * f["meas"]["z"], abs=1e-8)
        assert f["bodies"]["M"]["v"] == pytest.approx(f["meas"]["v"], abs=1e-5) and side * c["P1"] * vb >= 0


def test_the_open_coil_s_display_reads_volts():
    """Open, the 87V across the coil: its display, MIN MAX and Peak MIN MAX in volts, the header says so, the current a
    dash; the meter's own current v/10 MΩ."""
    w, _ = _once("coil", coil="562_14", v=0.3)
    unit = {m["id"]: m.get("unit") for m in w.header()[0]["measurables"]}
    assert {unit[k] for k in WD.METER_IDS} == {"V"} and unit["I"] == "mA"
    assert {m["id"]: m.get("unit") for m in _world("coil", circuit="closed")[0].header()[0]["measurables"]}["Dmax"] == "mA"
    ts, fr = _frames(w, 1500)
    d = _lag(ts, _col(fr, "V1"), 0.1 / math.log(5))
    assert np.allclose(_col(fr, "Dmax"), np.maximum.accumulate(d), rtol=0, atol=2e-3)
    assert np.all(np.isnan(_col(fr, "I")))
    f = fr[int(np.argmax(_col(fr, "V1")))]
    assert 1e7 * f["circuit"]["i"]["VM"] == pytest.approx(f["circuit"]["v"]["b"], rel=1e-6)
    assert f["circuit"]["v"]["b"] == pytest.approx(f["meas"]["emf"], rel=1e-5) and f["meas"]["emf"] > 0.2


def test_held_at_the_centre_the_current_decays_with_L_over_R():
    """Pushed in and held: the current left when the hand stops dies as exp(−R t/L), L/R = 36 mH / 11.3 Ω = 3.2 ms."""
    w, _ = _once("coil", coil="562_15", v=1.0, motion="inout", circuit="closed")
    r = []
    for t in (0.2505, 0.2505 + 0.036 / 11.3):
        w.t = t
        r.append(w.frame()[0]["meas"]["I"])
    assert abs(r[0]) > 1.0 and r[1] / r[0] == pytest.approx(math.exp(-1), rel=0.01)


def test_the_screen_holds_the_run_and_both_lobes():
    """The scope's ten divisions hold the whole motion and its eight the whole trace: the largest lobe under 3.6
    divisions and over one, also where the second is the larger (a drop)."""
    for over in (dict(v=0.1), dict(v=1.0), dict(motion="drop", h=0.10), dict(motion="drop", h=0.10, pole="S"),
                 dict(motion="drop", h=0.05, coil="562_13", circuit="closed"), dict(motion="inout", v=0.3, circuit="closed")):
        w, _ = _once("coil", **over)
        h = w.header()[0]
        per = h["scope"]["channels"][0]["perDiv"]
        assert 1.0 < float(np.max(np.abs(w.ch1))) / per <= 3.6, over
        assert 10 * h["scope"]["timeDiv"] == pytest.approx(h["bench"]["t_end"])
        w.t = w.t_end
        end = w.frame()[0]["meas"]
        assert abs(end["v"]) <= over.get("v", 0.0) and abs(end["z"]) == pytest.approx(25.0, abs=1e-6), over


def test_the_rings_frames_balance_in_their_units():
    """From the frames: ω is α's slope, the torque I dω/dt, E_k = ½Iω², the hand's work −∫F v = E_k + the heat (+ ½Li²)
    in µJ; the bar and the ring drawn are the readouts'; pushed in (the north pole first) the ring's current is
    negative — against the magnet's own sheet — and the bar turns to +α, pulled out both reversed (Lenz)."""
    for move, sgn in (("in", 1), ("out", -1)):
        w, _ = _once("rings", ring_move=move, ring_v=0.2)
        ts, fr = _frames(w, 6000, t1=0.86)
        a, om, i, y, v, tq, F, W, Ek, Q = (_col(fr, k) for k in ("alpha", "omega", "i", "y", "vm", "torque", "Fm", "Wh", "Ek", "Qr"))
        assert np.allclose(np.radians(a), _cum(ts, om), rtol=0, atol=1e-4) and np.allclose(1e-2 * (y - y[0]), _cum(ts, v), rtol=0, atol=1e-4)
        I = kit.bar_inertia()
        assert np.allclose(1e-6 * _cum(ts, tq) / I, om, rtol=0, atol=2e-3) and np.allclose(1e6 * 0.5 * I * om ** 2, Ek, rtol=1e-4, atol=1e-4)
        R, L = w.header()[0]["bench"]["R"], w.header()[0]["bench"]["L"]
        assert np.allclose(1e6 * _cum(ts, R * i ** 2), Q, rtol=0, atol=2e-3 * Q[-1])
        assert np.allclose(1e3 * _cum(ts, -F * v), W, rtol=0, atol=2e-3 * W[-1])          # mN · m = mJ, in µJ
        assert np.allclose(W, Ek + Q + 1e6 * 0.5 * L * i ** 2, rtol=0, atol=1e-3 * W[-1])
        early = np.abs(y) > 2.0                                                          # the magnet still outside the ring
        k = int(np.argmax(np.where(early, np.abs(i), 0)))
        assert np.sign(i[k]) == -sgn and sgn * a[-1] > 1 and F[k] * v[k] < 0
        for f in fr[::1500]:
            assert f["bodies"]["Rb"]["theta"] == pytest.approx(math.radians(f["meas"]["alpha"]), abs=2e-7)
            assert f["bodies"]["Rb"]["i"] == [f["meas"]["i"], 0.0] and f["bodies"]["M"]["z"] == pytest.approx(1e-2 * f["meas"]["y"], abs=1e-9)
            assert f["bodies"]["M"]["v"] == f["meas"]["vm"]


def test_the_bar_coasts_after_the_hand_s_stop():
    """Review R-W31 F-1: the bar does not stop with the hand. Pushed in: the hand stops at the ring's centre with the bar
    at 4.594° (0.2 m/s) or 0.959° (1.0 m/s), turning at its fastest; 10 s later it has turned 51.08° or 50.60° and still
    turns at 0.0137 or 0.0132 rad/s (the reviewer's independent integration gives 4.594° and 51.09°). Pulled out: −26.78°
    or −5.38° at the stop, the run cut at the table's end with the bar at its full speed; the check says each."""
    for (move, v), (stop, end, om) in {("in", 0.2): (4.594, 51.085, 0.01368), ("in", 1.0): (0.959, 50.604, 0.01316),
                                       ("out", 0.2): (-26.783, -31.472, -0.7440), ("out", 1.0): (-5.376, -31.480, -0.7408)}.items():
        w, m = _once("rings", ring_move=move, ring_v=v)
        T1 = 0.15 / v
        w.t = T1 - 1e-6
        assert "a_stop" not in w.frame()[0]["meas"]                                     # not before it happens
        w.t = T1
        f = w.frame()[0]["meas"]
        assert f["a_stop"] == pytest.approx(stop, abs=2e-3) and f["alpha"] == pytest.approx(f["a_stop"], abs=1e-6)
        assert f["y"] == pytest.approx(0.0 if move == "in" else -15.0, abs=1e-6)
        w.t = w.t_end
        f = w.frame()[0]["meas"]
        assert f["alpha"] == pytest.approx(end, abs=2e-3) and f["omega"] == pytest.approx(om, rel=2e-3)
        assert f["a_stop"] == pytest.approx(stop, abs=2e-3)
        assert f["t_s"] == pytest.approx(T1 + 10.0 if move == "in" else w.t_stop, abs=1e-6) and w.t_end == pytest.approx(T1 + 10.0)
        s = _checks(m)["swing"]
        assert s["value"] == pytest.approx(end, abs=2e-3) and s["unit"] == "°" and "hypothesis until a real bar" in s["note"].msgid
        assert s["note"].args["w"] == pytest.approx(abs(om), rel=2e-3)
        if move == "in":                                                                # the share of its largest rate
            share = s["note"].args["p"]
            assert share == pytest.approx(100 * abs(f["omega"]) / float(np.max(np.abs(w.r["omega"]))), rel=1e-3)
            assert round(share, 1) == {0.2: 1.9, 1.0: 1.8}[v]
        assert ("10" if move == "in" else "table") in s["label"].render() if hasattr(s["label"], "render") else True
        ev = [x for x, _b in m if x.get("type") == "event"]
        hand = [x for x in ev if x["kind"] == "hand"]
        assert len(hand) == 1 and hand[0]["t"] == pytest.approx(T1) and hand[0]["text"].args["a"] == pytest.approx(stop, abs=2e-3)
        assert (move == "out") == any(x["kind"] == "left" for x in ev)


@pytest.mark.parametrize("tube,mag", [("cu10", "d12x12"), ("al10", "d10x20"), ("pmma", "d10x20")])
def test_the_pipe_s_frames_balance_in_their_units(tube, mag):
    """From the frames: the speed (cm/s, downward) is the height's slope, m g h lost = E_k + the wall's heat (mJ); the
    magnet drawn falls as the height says; the gates are passed by the magnet's lower face, the time shown only after the
    second; the magnetic Reynolds number is taken at the largest speed inside, the entry included."""
    w, m = _once("pipe", tube=tube, magnet=mag)
    t1 = w.runs[0]["t_bot"] + 0.005
    ts, fr = _frames(w, 4000, t1=t1)
    h, v, Q, g = (_col(fr, k) for k in ("h", "v", "Q", "gate"))
    K = kit.MAGNETS[mag]
    assert h[0] == pytest.approx(102.0) and np.allclose(h[0] - h, _cum(ts, v), rtol=0, atol=0.06) and np.all(v >= 0)
    lost = 1e3 * K["mass"] * (kit.G * 1e-2 * (h[0] - h) - 0.5 * (1e-2 * v) ** 2)
    assert np.allclose(Q, lost, rtol=0, atol=2e-4 * 120)
    for f in fr[::800]:
        assert f["bodies"]["M0"]["z"] == pytest.approx(0.5 - 1e-2 * f["meas"]["h"], abs=1e-7)
        assert f["bodies"]["M0"]["v"] == pytest.approx(1e-2 * f["meas"]["v"], abs=1e-5)
    face = h - 50 * K["l"]
    cross = [float(np.interp(-lv, -face, ts)) for lv in (100.0, 0.0)]
    seen = ~np.isnan(g)
    assert not np.any(seen[face > 0.05]) and np.all(seen[face < -0.05])
    assert g[-1] == pytest.approx(cross[1] - cross[0], abs=2e-3)
    c = _checks(m)
    if tube != "pmma":
        _, ent = _frames(w, 2000, t1=0.2)
        s, wall = {"cu10": (46e6, 1e-3), "al10": (31.25e6, 1e-3)}[tube]
        assert c["rm"]["value"] == pytest.approx(4e-7 * math.pi * s * 1e-2 * np.max(_col(ent, "v")[_col(ent, "h") <= 100]) * wall, rel=5e-3)
        # (review R-W31 F-8) the constant speed is reached 2–4 cm down, 0.1–0.2 s after the top gate — not within
        # millimetres and milliseconds, as the hint and two notes said before
        vt = float(v[np.searchsorted(-h, -50.0)])
        late = np.flatnonzero(np.abs(v / vt - 1) > 0.01)
        k = int(late[ts[late] < 0.5 * t1][-1])
        assert 0.1 < ts[k] - cross[0] < 0.22 and 1.0 < 100 - h[k] < 3.5
        assert "0.1–0.2 s" in c["terminal"]["note"].msgid and "0.1–0.2 s" in c["rm"]["note"].msgid


@pytest.mark.parametrize("load", ["open", "r10", "short"])
def test_the_generator_s_frames_balance_in_their_units(load):
    """From the frames: the angle turns forward at the motor's rate and is the magnet's drawn; the EMF Ψ₀ω sin θ; its power
    the motor's (torque in mN·m × ω); the four turns alike (no transient); the 87V's reading the rms of the current or
    the voltage in the unit of the input used; the means only at the end; the node voltages by Ohm's law."""
    w, _ = _once("generator", gen_coil="562_15", rate=20.0, load=load)
    ts, fr = _frames(w, 2000, t1=0.2)
    om = 2 * math.pi * 20.0
    phi = np.unwrap([f["bodies"]["M"]["phi"] for f in fr])
    assert np.allclose(phi - phi[0], om * ts, rtol=0, atol=1e-5) and phi[0] == pytest.approx(om * 0.25 % (2 * math.pi), abs=1e-6)
    assert np.allclose(np.radians(_col(fr, "theta")), np.mod(phi, 2 * math.pi), rtol=0, atol=1e-5)
    emf, tq = _col(fr, "emf"), _col(fr, "torque")
    assert np.allclose(emf, 13.6654e-3 * om * np.sin(phi), rtol=0, atol=2e-4)
    i = np.array([f["circuit"]["i"]["G"] for f in fr])
    assert np.allclose(1e-3 * tq * om, emf * i, rtol=0, atol=2e-3 * np.max(np.abs(emf * i)))
    assert np.allclose(i[:1501], i[500:], rtol=0, atol=2e-3 * np.max(np.abs(i)))          # a turn is 500 of these samples
    vb = np.array([f["circuit"]["v"]["b"] for f in fr])
    y, unit = {"open": (vb, "V"), "r10": (1e3 * i, "mA"), "short": (i, "A")}[load]
    H = w.header()[0]
    assert {x["id"]: x.get("unit") for x in H["measurables"]}["D"] == unit
    D = fr[0]["meas"]["D"]
    assert D == pytest.approx(math.sqrt(_cum(ts, y ** 2)[-1] / 0.2), rel=5e-3)
    txt = fr[0]["readings"]["VM" if load == "open" else "AM"]
    assert txt.split() == [txt.split()[0], unit, "~"] and float(txt.split()[0]) == pytest.approx(D, abs=1e-12)
    assert np.allclose(_col(fr, "V1"), vb, rtol=0, atol=5e-3 * np.max(np.abs(vb)))
    if load != "open":
        assert np.allclose(_col(fr, "I"), 1e3 * i, rtol=0, atol=1e-3)
        assert np.allclose(vb, i * (11.8 if load == "r10" else 0.03), rtol=0, atol=2e-3 * np.max(np.abs(vb)))
        assert all(abs(f["circuit"]["i"]["AM"] + f["circuit"]["i"]["P1"] - f["circuit"]["i"]["G"]) < 1e-8 for f in fr)
    if load == "r10":
        assert all(f["circuit"]["v"]["c"] == pytest.approx(1.8 * f["circuit"]["i"]["AM"], abs=1e-5) for f in fr[::100])
    div = H["scope"]["channels"][0]["perDiv"]                               # the trace on the screen, and not a flat line
    assert 1.0 * div < np.max(np.abs(_col(fr, "V1"))) <= 4.0 * div
    assert all("tq_mean" not in f["meas"] and "P" not in f["meas"] for f in fr[:-1])
    end = fr[-1]["meas"]
    assert end["tq_mean"] == pytest.approx(_cum(ts, tq)[-1] / 0.2, rel=1e-3, abs=1e-9)
    assert end["P"] == pytest.approx(1e3 * _cum(ts, emf * i)[-1] / 0.2, rel=3e-3) and end["P"] == pytest.approx(end["tq_mean"] * om, rel=3e-3)


def test_the_generator_s_reading_says_it_has_no_accuracy():
    """Review R-W31 F-6: at 5–20 Hz the manual specifies neither AC volts (from 30 Hz) nor AC amperes (from 45 Hz): the
    reading stays, its accuracy absent with the engine's reason in its place, in the frame, the drawer and the README."""
    for load, lo in (("open", 30), ("r10", 45), ("short", 45)):
        w, m = _once("generator", rate=20.0, load=load)
        f = w.frame()[0]
        note = f["meas_note"]["D_err"]
        assert "D_err" not in f["meas"] and f["meas"]["D"] > 0
        assert "no specified accuracy" in note.msgid and 20.0 in note.args.values() and lo in note.args.values()
        c = _checks(m)["meter"]
        assert c["value"] == pytest.approx(f["meas"]["D"]) and "no specified accuracy" in c["note"].msgid and c.get("info")
    assert "D_err" in next(s for s in VZ.VIZ["screens"] if s["id"] == "generator")["readouts"]
    assert "sigma" not in next(m for m in WD.MEASURABLES_GEN if m["id"] == "D")      # no «±» the manual does not give
    assert any("not known from the manual" in t.msgid for t in WD.APPROX_GEN)


def _unfilled(x):
    """Texts whose template names a place its arguments do not fill."""
    if hasattr(x, "msgid"):
        bad = [x.msgid] if set(re.findall(r"\{(\w+)[:}]", x.msgid)) - set(x.args) else []
        return bad + [b for v in x.args.values() for b in _unfilled(v)]
    if isinstance(x, dict):
        msg = x.get("$t", x.get("msgid"))
        if isinstance(msg, str):
            args = x.get("args", x.get("a")) or {k: v for k, v in x.items() if k != "$t"}
            return ([msg] if set(re.findall(r"\{(\w+)[:}]", msg)) - set(args) else []) + [b for v in args.values() for b in _unfilled(v)]
        return [b for v in x.values() for b in _unfilled(v)]
    if isinstance(x, (list, tuple)):
        return [b for v in x for b in _unfilled(v)]
    return [x] if isinstance(x, str) and re.search(r"\{\w+(:[^}]*)?\}", x) else []


def test_no_text_has_an_unfilled_place():
    """Review R-W31 F-3: two notes reached the screen as «{i:.4g} mA» and «{I:.4g} g·cm²». Every message, header and frame
    of every kind of run has its places filled; the fuse's note is true (562 14 dropped from 20 cm: 316.5 mA of 440)."""
    assert _unfilled({"note": T_("{i:.4g} mA")}) and _unfilled("I = {I:.4g}") and not _unfilled(T_("{i:.4g} mA", i=1.0))
    runs = [("coil", dict(coil="562_14", motion="drop", h=0.20, circuit="closed")), ("coil", dict(motion="inout")),
            ("coil", dict(motion="out", circuit="closed", ground="t2")), ("rings", {}), ("rings", dict(ring_move="out")),
            ("rings", dict(ring="cut")), ("pipe", {}), ("slow_fall", {}), ("generator", {}), ("generator", dict(load="r10")),
            ("generator", dict(load="short"))]
    for preset, over in runs:
        w, m = _once(preset, **over)
        assert not _unfilled([x for x, _b in m] + [w.header()[0], w.frame()[0]]), (preset, over)
        if over.get("h") == 0.20:
            c = _checks(m)["fuse"]
            assert c["value"] == pytest.approx(316.5, abs=0.1) and c["note"].args["i"] == pytest.approx(316.5, abs=0.1)
            assert c["ok"] is True and "is below" in c["note"].msgid and "440" in c["note"].msgid


def T_(msgid, **args):
    from lfphys.i18n import T
    return T(msgid, **args)


def test_every_control_does_what_its_label_says():
    """The labels against the parameters they set: the speeds and heights, the coils, the terminals, the poles, the tubes,
    the magnets, the rings and the loads (review R-W31 F-9: two speeds or two terminals exchanged passed every test)."""
    words = {"motion": {"in": "pushed into", "out": "pulled out"}, "pole": {"N": "north", "S": "south"},
             "ground": {"t1": "terminal 1", "t2": "terminal 2"}, "ring": {"closed": "closed", "cut": "cut"},
             "ring_move": {"in": "pushed into", "out": "pulled out"}, "circuit": {"open": "open", "closed": "closed"},
             "tube": {"cu10": "copper 15 × 1.0", "cu15": "copper 15 × 1.5", "al10": "aluminium 15 × 1.0", "pmma": "acrylic 22 × 16"},
             "magnet": {"d12x12": "Ø12 × 12", "d10x20": "Ø10 × 20"}, "load": {"open": "open", "r10": "10 Ω", "short": "shorted"},
             "coil": {c: c.replace("_", " ") for c in kit.COIL_IDS}, "gen_coil": {c: c.replace("_", " ") for c in kit.COIL_IDS}}
    seen = set()
    controls = [c for s in VZ.VIZ["screens"] if s["kind"] == "explore" for c in s["controls"]] + \
        [c for s in VZ.STEPS for c in s.get("controls", [])]
    for c in controls:
        if c.get("id") == "mo":
            for lab, mo, v, h in zip(c["labels"], c["sets"]["motion"], c["sets"]["v"], c["sets"]["h"]):
                if mo == "push":
                    assert "pushed through" in lab.msgid and lab.args["v"] == v
                else:
                    assert "dropped" in lab.msgid and float(lab.args["h"]) == pytest.approx(100 * h)
            seen.add("mo")
        elif "sets" in c:
            (param, values), = c["sets"].items()
            for lab, val in zip(c["labels"], values):
                assert words[param][val] in lab.msgid, (c["id"], val, lab.msgid)
            seen.add(param)
    assert seen == set(words) | {"mo"}
    # what the clip on terminal 1 means: the probe's tip on terminal 2 (the node b), its ground clip on 1 (the node a)
    assert _world("coil", ground="t1")[0]._netlist()["P1"] == ["b", "a"] and _world("coil", ground="t2")[0]._netlist()["P1"] == ["a", "b"]
    # a hand's speed not chosen is the one the screen opens on (1.0 m/s for the rings)
    rings = next(s for s in VZ.VIZ["screens"] if s["id"] == "rings")["controls"]
    p, e = VZ.SCHEMA.resolve(None, {"bench": "rings"})
    assert not e and p["ring_v"] == next(c for c in rings if c.get("param") == "ring_v")["default"] == 1.0


def test_the_curriculum_s_grades():
    """FRP grade 8 (the lab of the current's value and direction) and grade 11 (the lab and the demonstration)."""
    assert [(c["system"], c.get("grade")) for c in VZ.VIZ["curriculum"] if c["system"].startswith("FRP")] == \
        [("FRP-OOO-2025-base", 8), ("FRP-SOO-2025-base", 11)]
    assert [(f["system"], f["grade"], f["kind"], f["part"]) for f in VZ.WORKSHEET["frp"]] == \
        [("FRP-OOO-2025-base", 8, "lab", "direction"), ("FRP-SOO-2025-base", 11, "lab", "rate"),
         ("FRP-SOO-2025-base", 11, "demonstration", "rate")]


# --- the README's section 1, number by number ----------------------------------------------------------------------------
@pytest.fixture(scope="module")
def pt(built):
    """The last frame's readings (or any frames' list with ``all=True``) of an atlas's point, each point read once."""
    memo = {}

    def get(aid, all=False, **vals):
        key = (aid, tuple(sorted(vals.items())))
        if key not in memo:
            memo[key] = [m["meas"] for m, _b in _point(built, aid, vals) if m.get("type") == "frame"]
        return memo[key] if all else memo[key][-1]
    return get


def _row(step_id, meas):
    """A Lab row as the player makes it: every instrument's reading at its division, then the formula columns."""
    st = next(s for s in VZ.STEPS if s["id"] == step_id)
    row = {}
    for c in st["columns"]:
        if "from" in c:
            ins = VZ.INSTRUMENTS[c["from"]]
            row[c["id"]] = _reading(meas[ins["reads"]], ins["division"])
        else:
            row[c["id"]] = expr.evaluate(c["expr"], row)[0]
    return row


def claims(pt):
    """(EN, RU, the numbers computed): the README's own phrases, their numbers put in from the points built. In a phrase
    «{a}» is a number already in its printed digits."""
    coil = lambda all=False, **k: pt("coil", all, **{"cl": "562_15", "mo": "p03", "pl": "N", "ci": "open", **k})  # noqa: E731
    f = lambda x, d: format(x, f".{d}f").replace("-", "−")  # noqa: E731
    out = []
    # Watch
    fo, fc = _once("faraday")[0], _once("faraday", circuit="closed")[0]
    fo.t = fc.t = 5.0
    a, b = fo.frame()[0]["meas"], fc.frame()[0]["meas"]
    v = dict(p=f(a["Vmax"], 4), a=f(a["Spos"], 2), d=f(1e3 * float(WD.coil_table("562_15")(0.0) - WD.coil_table("562_15")(-0.25)), 2),
             s=f(100 * max(a["Dmax"], -a["Dmin"]) / a["Vmax"], 0), i=f(1e3 * float(np.max(np.abs(fc.ri))), 2), q=f(b["Q"], 3))
    out += [("the EMF rises to {p} V and reverses", "ЭДС растёт до {p} В и меняет знак", v),  # i18n-ok: README.ru.md's words
            ("has the area {a} mV·s, the change of the flux linkage ({d} mWb)", "записи {a} мВ·с — изменение потокосцепления ({d} мВб)", v),  # i18n-ok: README.ru.md's words
            ("responds at most to {s} % of the peak", "не более чем на {s} % пика", v),  # i18n-ok: README.ru.md's words
            ("{i} mA flows", "течёт ток {i} мА", v), ("the hand's work, {q} mJ", "работа руки, {q} мДж", v)]  # i18n-ok: README.ru.md's words
    s = _once("slow_fall")[0]
    s.t = 20.0
    m = s.frame()[0]["meas"]
    v = dict(f=f(m["gate2"], 3), c=f(m["gate"], 2), v=f(100 * abs(s.runs[0]["v_mid"]), 2), r=f(m["gate"] / m["gate2"], 0))
    out += [("falls freely, {f} s between the gates", "свободно, {f} с между воротами", v),  # i18n-ok: README.ru.md's words
            ("brake it to {v} cm/s, {c} s between the gates, {r} times longer", "тормозят его до {v} см/с, {c} с между воротами — в {r} раз дольше", v)]  # i18n-ok: README.ru.md's words
    # Magnet and coil
    P = [coil(mo=mo) for mo in ("p01", "p03", "p10")]
    v = dict(s=f(WD.steepest(WD.coil_table("562_15")), 5), a=f(P[0]["Vmax"], 4), b=f(P[1]["Vmax"], 4), c=f(P[2]["Vmax"], 4))
    out += [("(562 15: {s} Wb/m, so {a} / {b} / {c} V on the scope at 0.1 / 0.3 / 1.0 m/s)",
             "(562 15: {s} Вб/м, т. е. {a} / {b} / {c} В на осциллографе при 0.1 / 0.3 / 1.0 м/с)", v)]  # i18n-ok: README.ru.md's words
    ar = lambda cl: sorted(abs(coil(cl=cl, mo=mo)[k]) for mo in ("p01", "p03", "p10") for k in ("Spos", "Sneg"))  # noqa: E731
    lo_hi = lambda x: f(x[0], 2) if f(x[0], 2) == f(x[-1], 2) else f"{f(x[0], 2)}–{f(x[-1], 2)}"  # noqa: E731
    v = dict(a=lo_hi(ar("562_15")), b=lo_hi(ar("562_14")), c=lo_hi(ar("562_13")))
    out += [("each lobe {a} mV·s at every speed (the record's trapezoids; 562 14: {b}, 562 13: {c} mV·s)",
             "площадь каждого импульса {a} мВ·с при любой скорости (трапеции записи; 562 14: {b}, 562 13: {c} мВ·с)", v)]  # i18n-ok: README.ru.md's words
    C = {c: coil(cl=c, mo="p01", ci="closed", all=True) for c in kit.COIL_IDS}
    v = {**{c[-2:]: f(max(C[c][-1]["Pmax"], -C[c][-1]["Pmin"]), 2) for c in C},
         **{"F" + c[-2:]: f(max(abs(q["F"]) for q in C[c]), 1) for c in C}}
    v = {("i" + k if k.isdigit() else k): x for k, x in v.items()}
    out += [("at 0.1 m/s is {i15} mA (562 15), {i14} mA (562 14) and {i13} mA (562 13), the coil's force {F15}, {F14} and {F13} mN",
             "при 0.1 м/с {i15} мА (562 15), {i14} мА (562 14) и {i13} мА (562 13), сила катушки {F15}, {F14} и {F13} мН", v)]  # i18n-ok: README.ru.md's words
    D = {c: coil(cl=c, mo="d10") for c in kit.COIL_IDS}
    r = sorted(-D[c]["Vmin"] / D[c]["Vmax"] for c in D)
    v = dict(r=f(r[1], 2), a=f(D["562_15"]["Vmax"], 3), b=f(D["562_15"]["Vmin"], 3), lo=f(r[0], 3), hi=f(r[2], 3),
             S=f(D["562_15"]["Spos"], 2), N=f(-D["562_15"]["Sneg"], 2))
    out += [("the leaving lobe is ×{r} the entering one (562 15: {a} V and {b} V; {lo}–{hi} on every coil), its area larger ({S} against {N} mV·s on 562 15",
             "выходной импульс в {r} раза больше входного (562 15: {a} В и {b} В; {lo}–{hi} на всех катушках), его площадь больше ({S} против {N} мВ·с на 562 15", v)]  # i18n-ok: README.ru.md's words
    # Lenz's rings
    N = lambda **k: pt("rings", **{"rg": "closed", **k})  # noqa: E731
    W = {(mv, vv): _once("rings", ring_move=mv, ring_v=vv)[0] for mv in ("in", "out") for vv in (0.2, 1.0)}

    def after(mv, vv, dt, key="alpha"):
        W[mv, vv].t = 0.15 / vv + dt
        return W[mv, vv].frame()[0]["meas"][key]
    I2, I1, O2, O1 = N(rm="in", ring_v=0.2), N(rm="in", ring_v=1.0), N(rm="out", ring_v=0.2), N(rm="out", ring_v=1.0)
    v = dict(R=f(1e3 * kit.ring_R(), 4), L=f(1e9 * kit.ring_L(), 2), I=f(1e7 * kit.bar_inertia(), 0), J=f(1e7 * kit.bar_inertia(0.075), 0),
             arm=f(1e3 * kit.ARM, 1), a=f(I2["a_stop"], 2), b=f(I1["a_stop"], 2), c=f(after("in", 0.2, 2.0), 1), d=f(after("in", 1.0, 2.0), 1),
             e=f(I2["alpha"], 1), g=f(I1["alpha"], 1), w=f(I2["omega"], 3), x=f(I1["omega"], 3),
             p=f(100 * I2["omega"] / float(np.max(np.abs(W["in", 0.2].r["omega"]))), 0), q=f(100 * I1["omega"] / float(np.max(np.abs(W["in", 1.0].r["omega"]))), 0),
             h=f(O2["a_stop"], 1), j=f(O1["a_stop"], 1), k=f(O2["alpha"], 1), l=f(O1["alpha"], 1), t2=f(W["out", 0.2].t_stop, 2), t1=f(W["out", 1.0].t_stop, 2),
             o=f(-O2["omega"], 2), o1=f(-O1["omega"], 2), A=f(float(np.max(np.abs(W["in", 1.0].r["i"]))), 1), B=f(float(np.max(np.abs(W["out", 1.0].r["i"]))), 1),
             H=f(I1["Wh"], 0), E=f(1e6 * float(np.max(W["in", 1.0].r["kinetic"])), 0))
    assert v["p"] == v["q"] and v["k"] == v["l"] and v["o"] == v["o1"]
    out += [("The rings' centres are then {arm} mm from the needle and the strip with its rings has I = {I} g·cm² (R = {R} mΩ, L = {L} nH)",
             "центры колец — в {arm} мм от иглы, а момент инерции полосы с кольцами I = {I} г·см² (R = {R} мОм, L = {L} нГн)", v),  # i18n-ok: README.ru.md's words
            ("the bar has turned by {a}° (0.2 m/s) or {b}° (1.0 m/s); it coasts on", "коромысло повернулось на {a}° (0.2 м/с) или {b}° (1.0 м/с); дальше", v),  # i18n-ok: README.ru.md's words
            ("{c}° or {d}° after 2 s, {e}° or {g}° after 10 s", "{c}° или {d}° через 2 с, {e}° или {g}° через 10 с", v),  # i18n-ok: README.ru.md's words
            ("turning at {w} or {x} rad/s, {p} % of its largest rate", "со скоростью {w} или {x} рад/с — {p} % от наибольшей", v),  # i18n-ok: README.ru.md's words
            ("by {h}° or {j}° when the hand stops", "на {h}° или {j}°", v),  # i18n-ok: README.ru.md's words
            ("at {k}° (after {t2} or {t1} s), the bar still turning at {o} rad/s", "на {k}° (через {t2} или {t1} с), а коромысло ещё вращается со скоростью {o} рад/с", v),  # i18n-ok: README.ru.md's words
            ("carries {A} A at most ({B} A as the magnet is pulled out); of the hand's {H} µJ at most {E} µJ",
             "не больше {A} А ({B} А при выдвигании); из {H} мкДж работы руки кинетическая энергия коромысла — не больше {E} мкДж", v),  # i18n-ok: README.ru.md's words
            ("({I} g·cm² here; {J} g·cm² with", "(здесь {I} г·см²; {J} г·см², если", v)]  # i18n-ok: README.ru.md's words
    # Pipe
    G = {(t, m): pt("pipe", tb=t, mg=m) for t in ("cu10", "cu15", "al10", "pmma") for m in ("d12x12", "d10x20") if (t, m) != ("cu15", "d12x12")}
    mid = lambda t, m, d: f(min(pt("pipe", True, tb=t, mg=m), key=lambda q: abs(q["h"] - 50.0))["v"], d)  # noqa: E731
    v = dict(a=f(G["cu10", "d12x12"]["gate"], 3), av=mid("cu10", "d12x12", 3), b=f(G["al10", "d12x12"]["gate"], 3), bv=mid("al10", "d12x12", 3),
             c=f(G["pmma", "d12x12"]["gate"], 3), d=f(G["cu10", "d10x20"]["gate"], 3), dv=mid("cu10", "d10x20", 2), e=f(G["cu15", "d10x20"]["gate"], 3),
             ev=mid("cu15", "d10x20", 2), g=f(G["al10", "d10x20"]["gate"], 3), gv=mid("al10", "d10x20", 2), h=f(G["pmma", "d10x20"]["gate"], 3))
    out += [("{a} s ({av} cm/s), in aluminium {b} s ({bv} cm/s), in acrylic {c} s; Ø10 × 20 in copper 15 × 1.0 {d} s ({dv} cm/s), in copper 15 × 1.5 {e} s ({ev} cm/s), in aluminium {g} s ({gv} cm/s), in acrylic {h} s.",
             "{a} с ({av} см/с), в алюминии — {b} с ({bv} см/с), в акриле — {c} с; Ø10 × 20 в меди 15 × 1.0 — {d} с ({dv} см/с), в меди 15 × 1.5 — {e} с ({ev} см/с), в алюминии — {g} с ({gv} см/с), в акриле — {h} с.", v)]  # i18n-ok: README.ru.md's words
    late = {k: _once("pipe", tube=k[0], magnet=k[1])[0].runs[0] for k in G if k[0] != "pmma"}
    entry = [R["Rm"] for R in late.values()]
    slow = [4e-7 * math.pi * kit.TUBES[k[0]]["sigma"] * abs(R["v_mid"]) * (kit.TUBES[k[0]]["r_out"] - kit.TUBES[k[0]]["r_in"]) for k, R in late.items()]
    assert 0.015 < max(entry) < 0.02 and 0.006 < max(slow) < 0.007
    out += [("stays below 0.02 at the entry and below 0.007 at the terminal speed", "остаётся меньше 0.02 при входе и меньше 0.007 при установившейся скорости", {})]  # i18n-ok: README.ru.md's words
    # Generator
    amp = lambda c, r_: f(max(abs(q["emf"]) for q in pt("generator", True, gc=c, rate=r_, ld="open")), 3)  # noqa: E731
    S = pt("generator", gc="562_13", rate=20.0, ld="short")
    short = _once("generator", gen_coil="562_13", rate=20.0, load="short")[0]
    v = dict(p=f(1e3 * TABLES["generator"]["562_15"]["psi"][0], 3), q=f(1e3 * TABLES["generator"]["562_13"]["psi"][0], 3),
             **{f"{k}{n}": f(TABLES["generator"][c]["psi"][0] * 2 * math.pi * r_, 3) for k, c in (("a", "562_15"), ("b", "562_13")) for n, r_ in enumerate((5.0, 10.0, 20.0))},
             i=f(1e3 * float(np.max(np.abs(short.i[short.tt >= 0.25]))), 0), D=f(S["D"], 3), t=f(S["tq_mean"], 2), P=f(S["P"], 1))
    assert all(abs(float(amp(c, r_)) - float(v[k])) < 0.02 * float(v[k]) for c, r_, k in (("562_15", 10.0, "a1"), ("562_13", 20.0, "b2")))
    out += [("Ψ₀ = {p} mWb (562 15) and {q} mWb (562 13)", "Ψ₀ = {p} мВб (562 15) и {q} мВб (562 13)", v),  # i18n-ok: README.ru.md's words
            ("The EMF's amplitude {a0} / {a1} / {a2} V (562 15) and {b0} / {b1} / {b2} V (562 13) at 5 / 10 / 20 rev/s",
             "Амплитуда ЭДС {a0} / {a1} / {a2} В (562 15) и {b0} / {b1} / {b2} В (562 13) при 5 / 10 / 20 об/с", v),  # i18n-ok: README.ru.md's words
            ("562 13 carries {i} mA at 20 rev/s (rms {D} A) and the motor gives {t} mN·m on average, its power the circuit's heat ({P} mW)",
             "в 562 13 при 20 об/с течёт {i} мА (действующее значение {D} А), мотор развивает в среднем {t} мН·м, его мощность — теплота в цепи ({P} мВт)", v)]  # i18n-ok: README.ru.md's words
    # Lab: the rows a student makes
    d_ = lambda vv: _row("direction", pt("lab.direction", cl="562_15", dr="in", pl="N", v=vv, gr="t1"))  # noqa: E731
    v = dict(a=f(100 * d_(1.0)["Imin"] / d_(1.0)["Pmin"], 0), b=f(100 * d_(0.1)["Imin"] / d_(0.1)["Pmin"], 0))
    out += [("its MIN MAX reads {a} % of the Peak MIN MAX (at 0.1 m/s {b} %)", "MIN MAX показывает {a} % от Peak MIN MAX (при 0.1 м/с {b} %)", v)]  # i18n-ok: README.ru.md's words
    rt = {(c, vv): _row("rate", pt("lab.rate", cl=c, v=vv)) for c in kit.COIL_IDS for vv in ((0.1, 0.3, 1.0) if c == "562_15" else ())}
    v = dict(**{"s" + c[-2:]: f(VZ.slope_ref(c), 5) for c in kit.COIL_IDS}, a=f(100 * rt["562_15", 0.3]["share"], 0), b=f(100 * rt["562_15", 1.0]["share"], 0))
    out += [("(slopes {s13}, {s14}, {s15} V·s/m:", "(наклоны {s13}, {s14}, {s15} В·с/м:", v),  # i18n-ok: README.ru.md's words
            ("({a} % of the scope's Max at 0.3 m/s, {b} % at 1.0 m/s)", "({a} % от Max осциллографа при 0.3 м/с, {b} % при 1.0 м/с)", v)]  # i18n-ok: README.ru.md's words
    dr = {h: _row("drop", pt("lab.drop", cl="562_15", h=h)) for h in (0.05, 0.10, 0.15, 0.20, 0.25)}
    v = {**{f"r{k}": f(dr[h]["ratio"], 2) for k, h in enumerate(dr)}, **{f"s{k}": f(dr[h]["sr"], 2) for k, h in enumerate(dr)}}
    out += [("the leaving lobe is ×{r0} / {r1} / {r2} / {r3} / {r4} the entering one from 5 / 10 / 15 / 20 / 25 cm (562 15)",
             "выходной в {r0} / {r1} / {r2} / {r3} / {r4} раза больше входного при падении с 5 / 10 / 15 / 20 / 25 см (562 15)", v),  # i18n-ok: README.ru.md's words
            ("its area is ×{s0} / {s1} / {s2} / {s3} / {s4}, larger", "его площадь больше в {s0} / {s1} / {s2} / {s3} / {s4} раза", v)]  # i18n-ok: README.ru.md's words
    B1, B2 = _row("braking", G["cu10", "d10x20"]), _row("braking", G["cu10", "d12x12"])
    v = dict(a=f(B1["vf"] / B1["vd"], 1), b=f(B2["vf"] / B2["vd"], 1), t=f(B1["tf"], 3), c=f(G["pmma", "d12x12"]["gate"], 3))
    out += [("gives for Ø10 × 20 in copper 15 × 1.0 a speed ×{a} too low (for Ø12 × 12 ×{b})", "даёт для Ø10 × 20 в меди 15 × 1.0 скорость в {a} раза меньше (для Ø12 × 12 — в {b} раза)", v),  # i18n-ok: README.ru.md's words
            ("√(2L/g) from rest ({t} s) is longer than the gates' time ({c} s)", "√(2L/g) из покоя ({t} с) больше времени между воротами ({c} с)", v)]  # i18n-ok: README.ru.md's words
    return out


#: what remains in section 1 once the computed phrases are taken out: set-ups, sizes, counts, names and dates
SETUP = frozenset("""
    0 0.05 0.1 0.2 0.3 0.5 0.6 0.7 1 1.0 1.5 1.6 10 100 11 12 12.0 12.7 13 14 15 16 160 17 18 2 2.14.84 20 22 24 25 25.4 2500
    3 30 31 4 42 45 48 5 55 562 60 7 75 8 80 838 87""".split())


def test_every_number_of_the_readmes_section_1(pt):
    """Every number the README's section 1 prints (EN and RU) is computed here from the points built, in its phrase and to
    its digits; what is left are the set-ups' own (a new number in the text must join either list)."""
    text = {lang: re.sub(r"\s+", " ", README[lang].split("\n## 1.")[1].split("\n## 2.")[0]) for lang in README}
    missing = []
    for en, ru, v in claims(pt):
        for lang, tpl in (("en", en), ("ru", ru)):
            s = tpl.format(**v)
            if lang == "ru":
                s = re.sub(r"(\d)\.(\d)", r"\1,\2", s)
            if s not in text[lang]:
                missing.append((lang, s))
            text[lang] = text[lang].replace(s, " ")
    assert not missing, "\n".join(f"{a}: {b}" for a, b in missing)
    for lang, s in text.items():
        left = {x.rstrip(".,").replace(",", ".") if lang == "ru" else x.rstrip(".,") for x in re.findall(r"\d[\d.,]*", s)}
        assert not left - SETUP, f"{lang}: " + " ".join(sorted(left - SETUP))


def test_the_lab_s_columns_and_units(pt):
    """Each part's instruments print the unit of the quantity they read on that part's bench; the formula columns are what
    their labels say, evaluated on a built point (review R-W31 F-9: a ratio's sign, an inverted share, the dipole
    column's radius, an instrument on another quantity passed)."""
    header = {"direction": _world("lab_dir")[0], "rate": _world("lab_rate")[0], "drop": _world("lab_drop")[0], "braking": _world("pipe")[0]}
    for st in VZ.STEPS:
        ms = {m["id"]: m for m in header[st["id"]].header()[0]["measurables"]}
        for iid in st["instruments"]:
            ins = VZ.INSTRUMENTS[iid]
            assert (ins["unit"] or None) == ms[ins["reads"]].get("unit"), (st["id"], iid)
            if "sigma" in ins:
                assert ins["sigma"] == ms[ins["reads"]]["sigma"], iid
        for c in st["columns"]:
            unit = VZ.INSTRUMENTS[c["from"]]["unit"] if "from" in c else None
            assert not unit or c["label"].msgid.endswith(f", {unit}"), (st["id"], c["id"])
        assert set(st["readouts"]) <= set(ms) and st["plot"]["y"] in {c["id"] for c in st["columns"]}
    m = pt("lab.direction", cl="562_14", dr="in", pl="N", v=1.0, gr="t1")
    r = _row("direction", m)
    assert r == pytest.approx({"N": 500, "vh": 1.0, "Imax": m["Dmax"], "Imin": m["Dmin"], "Pmax": m["Pmax"], "Pmin": m["Pmin"],
                               "Vmax": m["Vmax"], "Vmin": m["Vmin"]}, abs=0.006)
    # the set-up it opens on drives a negative current: the plot's Peak MIN is the reading, the MAX nearly zero
    assert next(s for s in VZ.STEPS if s["id"] == "direction")["plot"]["y"] == "Pmin" and r["Pmin"] < -100 and abs(r["Pmax"]) < 0.02
    m = pt("lab.rate", cl="562_15", v=0.3)
    r = _row("rate", m)
    assert r["share"] == pytest.approx(m["Dmax"] / m["Vmax"], rel=2e-3) and 0 < r["share"] < 1 and r["Sn"] == pytest.approx(-r["Sp"], rel=1e-3)
    m = pt("lab.drop", cl="562_15", h=0.05)
    r = _row("drop", m)
    assert r["hh"] == 5.0 and r["ratio"] == pytest.approx(-m["Vmin"] / m["Vmax"], rel=1e-3) and r["ratio"] > 2
    assert r["Sp"] == pytest.approx(46.95, abs=0.01) and r["Sn"] == pytest.approx(-72.49, abs=0.01) and r["sr"] == pytest.approx(72.49 / 46.95, rel=1e-3)
    m = pt("pipe", tb="cu10", mg="d10x20")
    r = _row("braking", m)
    assert r["vf"] == pytest.approx(100 / 8.218, rel=1e-6) and r["iv"] == pytest.approx(0.08218, rel=1e-6) and r["x"] == pytest.approx(46.0)
    # the thin wall's dipole formula v = 1024 m g a⁴/(45 B_r² V² σ w) with the mean radius a of the bore and the wall
    vol = math.pi * 0.010 ** 2 * 0.020 / 4
    assert r["vd"] == pytest.approx(100 * m["m_g"] / 1e3 * kit.G * 1024 * 0.007 ** 4 / (45 * 1.30 ** 2 * vol ** 2 * 46e6 * 1e-3), rel=1e-4)
    # (the engine's dipole wall of real thickness, K ∝ r_in⁻³ − r_out⁻³, agrees with it to the wall's (w/a)² ≈ 1–2 %)
    assert r["vd"] == pytest.approx(100 * kit.MAGNETS["d10x20"]["mass"] * kit.G / ind.dipole_wall_drag(kit.moment("d10x20"), 0.0065, 0.0075, 46e6), rel=0.02)
    assert r["tf"] == pytest.approx(math.sqrt(2 / kit.G), rel=1e-4)
    assert _row("braking", pt("pipe", tb="cu15", mg="d10x20"))["x"] == pytest.approx(46.0 * 1.5)        # σ·w, not σ/w


def test_the_captions_say_the_worlds_numbers():
    """The Watch captions carry the numbers of ``WATCH`` (checked against the worlds) in their places, EN and RU."""
    from lfviz import i18n
    recs = {r["id"]: r["captions"] for r in VZ.VIZ["recordings"]}
    en = " ".join(c["text"].msgid.format(**c["text"].args) for r in recs.values() for c in r)
    for s in ("0.4107 V", "72.51 mV·s", "72.49 mWb", "81 %", "36.31 mA", "3.560 mJ", "0.401 s", "5.30 cm/s", "18.69 s", "47 times"):
        assert s in en, s
    assert i18n is not None


def test_every_built_point_s_checks(built):
    if built is None:
        pytest.skip(NO_ATLAS)
    bad = []
    for aid in built["atlases"]:
        mf, man, pool = _manifest(built, aid)
        for k, p in enumerate(man["points"]):
            if not p or not p[0]:
                continue
            msgs = headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool)
            for meta, _b in msgs:
                if meta.get("type") == "check" and meta.get("ok") is False:
                    bad.append((aid, k, meta["id"]))
                if _unfilled(meta):          # (review R-W31 F-3) no «{i:.4g}» on the screen
                    bad.append((aid, k, _unfilled(meta)[0]))
    assert not bad, bad
