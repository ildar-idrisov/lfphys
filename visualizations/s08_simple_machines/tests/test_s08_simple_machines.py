# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S08's bench (AB4 design §4.3, step W08; RULES.md §10): the kit's printed values; the three worlds against closed forms
written here (not the engine's own); the refusals; every way of the bench with its computed outcome, read as the
instruments read it and pinned to the digits the README prints (EN and RU); the Watch captions' numbers.

A way's points are read from a built atlas when ``LFVIZ_S08_ATLAS=<a recordings folder>`` names one (a private build of
``site/record.py --world s08_simple_machines``) with the keys this code expects — the tests named «built» then also
check every point of every atlas (its checks all ✓) and the recordings; otherwise the points are computed by the
atlas's own runner (``site/atlas.py run_point``), which gives the same numbers."""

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

from lfviz import headless, protocol, registry  # noqa: E402
from s08_simple_machines import viz as VZ  # noqa: E402
from s08_simple_machines.engine import kit  # noqa: E402
from s08_simple_machines.engine.worlds import InclineWorld, LeverWorld, PulleyWorld  # noqa: E402

V = "s08_simple_machines"
ATLAS_DIR = os.environ.get("LFVIZ_S08_ATLAS")
SPECS = {s["id"]: s for s in registry.atlases_of(registry.load(V))}
NO_ATLAS = "LFVIZ_S08_ATLAS=<recordings folder of a private build>"
README = {lang: (HERE.parents[1] / f).read_text(encoding="utf-8") for lang, f in (("en", "README.md"),
                                                                                  ("ru", "README.ru.md"))}
G = 9.80665
#: the school dynamometers' assumed moving parts and spring (kg): w = (m_h + m_s/2)·g, written here independently
M_H, M_S = 0.006, 0.002
W_DYN = (M_H + M_S / 2) * G


RU_UNITS = ((" N·m", " Н·м"), (" N", " Н"), (" m", " м"), (" J", " Дж"))  # i18n-ok: README.ru.md's text


def _ru(s):
    """A number with its unit as README.ru.md writes it: the decimal comma, the units in Russian."""
    s = s.replace(".", ",")
    for en, ru in RU_UNITS:
        if s.endswith(en):
            return s[: -len(en)] + ru
    return s


def _in_readmes(s):
    """The English form in README.md and the Russian (the decimal comma, the units) in README.ru.md."""
    return s in README["en"] and _ru(s) in README["ru"]


def _world(cls, preset, **over):
    p, err = VZ.SCHEMA.resolve(preset, over)
    assert not err, err
    msgs = []
    return cls(p, 1, lambda m, b=None: msgs.append(m)), msgs


def _reading(x, division=0.1):
    return division * round(x / division)


def _checks(msgs):
    return {m["id"]: m for m in msgs if m.get("type") == "check"}


def _ok(c):
    return c["ok"] if "ok" in c else (c.get("rel") is None or abs(c["rel"]) <= c["tol"])


# --- the kit ---------------------------------------------------------------------------------------------------------
def test_the_kit_s_printed_values():
    assert kit.LEVER["length"] == 1.0 and kit.LEVER["mass"] == 0.458 and kit.LEVER["holes"] == 21
    assert kit.HOLES[0] == -0.5 and kit.HOLES[-1] == 0.5 and len(kit.HOLES) == 21
    assert np.allclose(np.diff(kit.HOLES), 0.05)                           # «Separation of holes: 50 mm»
    assert kit.PIVOTS == {"centre": 0.0, "end": -0.5} and kit.DYN_HOLE == 0.5
    assert kit.WEIGHT == 0.050 and kit.LOAD == 0.100
    assert kit.BLOCK["mass"] == 0.110 and kit.BLOCK["length"] == 0.13       # PASCO ME-9807
    assert kit.PULLEY["radius"] == 0.025 and kit.PULLEY["max_load"] == 5.0  # LD 340 911, 342 23
    assert kit.PULLEY["journal_r"] == 0.002 and kit.PULLEY["mu"] == (0.3, 0.2, 0.4)
    assert kit.TAU0 == (0.002, 0.0, 0.005)
    d5, d4 = kit.dynamometer("school_5n"), kit.dynamometer("school_4n")
    assert d5.k == pytest.approx(50.0, rel=1e-12) and d4.k == pytest.approx(40.0, rel=1e-12)
    assert d4.division == 0.1 and d4.range == 4.0 and d5.range == 5.0
    assert d4.w == pytest.approx(W_DYN, rel=1e-12)
    assert kit.friction("wood").mu_s == 0.28 and kit.friction("wood").mu_k == 0.17
    assert kit.friction("felt").mu_s == 0.29 and kit.friction("felt").mu_k == 0.22
    assert kit.friction("wood", "high").mu_k == 0.48
    assert kit.S0 == 0.05 and "5 cm from the board's lower end" in README["en"]                 # the assumed start
    assert "5 см от нижнего конца доски" in README["ru"]  # i18n-ok: README.ru.md's text
    assert kit.SHEAVE == (0.010, 0.005, 0.020) and kit.split(0.05) == (0.010, pytest.approx(0.040, abs=1e-15))
    assert kit.split(0.004) == (0.004, 0.0)                                  # the sheave at most the whole pulley


# --- the lever ---------------------------------------------------------------------------------------------------------
def _lever_cf(pivot, a, m, phi, tau0=0.002):
    xp = {"centre": 0.0, "end": -0.5}[pivot]
    l = 0.5 - xp
    c = math.cos(math.radians(phi))
    F0 = (m * G * a + 0.458 * G * (0.0 - xp)) / (l * c)
    return F0, tau0 / (l * c), l


@pytest.mark.parametrize("pivot", ["centre", "end"])
@pytest.mark.parametrize("a,m,phi", [(0.1, 0.1, 0.0), (0.3, 0.2, 0.0), (0.2, 0.15, 25.0), (0.4, 0.05, 40.0)])
def test_the_lever_against_the_moments(pivot, a, m, phi):
    w, msgs = _world(LeverWorld, "lever", pivot=pivot, arm_m=a, load_g=1e3 * m, phi_deg=phi)
    w.after_header()
    F0, half, l = _lever_cf(pivot, a, m, phi)
    s = w.st[phi]
    assert s["balance"] == pytest.approx(F0, rel=1e-12)
    assert s["hi"] == pytest.approx(F0 + half, rel=1e-12) and s["lo"] == pytest.approx(F0 - half, rel=1e-12)
    # zeroed hanging and held at φ: its own parts add w·(cos φ − 1)
    assert s["ind"] == pytest.approx(F0 + half + W_DYN * (math.cos(math.radians(phi)) - 1.0), rel=1e-12)
    fr = w.frame()[0]
    assert fr["meas"]["F"] == pytest.approx(s["ind"], rel=1e-7)
    assert fr["meas"]["F_div"] == pytest.approx(_reading(s["ind"]), abs=1e-9)
    assert fr["meas"]["l_dyn"] == l and fr["meas"]["arm"] == a
    assert fr["meas"]["M_F"] == pytest.approx(_reading(s["ind"]) * l, rel=1e-7)          # the reading's moment
    assert fr["meas"]["F_naive"] == pytest.approx(m * G * a / l, rel=1e-12)
    # the schematic's convention: the dynamometer's axis from the hook to the handle, π/2 − φ (RULES.md's table)
    assert fr["bodies"]["D"]["axis_rad"] == pytest.approx(math.pi / 2 - math.radians(phi), abs=1e-15)
    # the drawn pointer stands on the reading (review R-W08 F-5 (d)), its error the instrument's
    assert fr["bodies"]["D"]["F"] == fr["meas"]["F"]
    assert fr["meas"]["F_err"] == pytest.approx(0.1, abs=1e-12)
    assert all(_ok(c) for c in _checks(msgs).values())


def test_the_lever_s_axis_over_the_angles():
    w, msgs = _world(LeverWorld, "lab_lever", pivot="end", arm_m=0.3, load_g=200.0)
    assert w.axis_values() == [0.0, 10.0, 20.0, 30.0, 40.0]
    w.after_header()
    for phi in w.axis_values():
        w.advance(phi)
        assert w.t == phi and w.frame()[0]["meas"]["phi"] == phi
    assert len([c for c in msgs if c.get("type") == "check" and c["id"] == "balance"]) == 5


def test_the_lever_refuses_what_the_bench_cannot_hold():
    with pytest.raises(headless.PointRefused):
        _world(LeverWorld, "lever", arm_m=0.12)                             # no hole there
    with pytest.raises(headless.PointRefused):
        _world(LeverWorld, "lever", pivot="centre", arm_m=0.5)              # the dynamometer's own hole
    with pytest.raises(headless.PointRefused):
        _world(LeverWorld, "lever", pivot="end", arm_m=0.95, load_g=400.0)  # beyond the 5 N range
    w, _ = _world(LeverWorld, "lever", pivot="end", arm_m=0.75, load_g=50.0)  # the hole 0.25 m right of the middle
    assert w.st[0.0]["moment_load"] == pytest.approx(0.05 * G * 0.75, rel=1e-12)


# --- the pulleys ---------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("machine,n", [("fixed", 1), ("movable", 2), ("tackle", 4)])
@pytest.mark.parametrize("mp", [20.0, 50.0])
@pytest.mark.parametrize("zero", ["used", "hanging"])
def test_the_pulleys_against_closed_forms(machine, n, mp, zero):
    w, msgs = _world(PulleyWorld, "pulleys", machine=machine, load_g=200.0, pulley_g=mp, zero=zero)
    w.after_header()
    W = 0.2 * G
    moving = {"fixed": 0, "movable": 1, "tackle": 2}[machine] * mp * 1e-3 * G
    n_mov = {"fixed": 0, "movable": 1, "tackle": 2}[machine]
    m_sh = min(0.010, mp * 1e-3)
    assert w.tk.block_mass == pytest.approx(n_mov * (mp * 1e-3 - m_sh), abs=1e-15)
    assert all(s.mass == m_sh for s in w.tk.moving + w.tk.fixed)
    assert w.n == n
    assert w.pl["ideal"] == pytest.approx(W / n, rel=1e-12)
    F = w.pl["F"]
    assert F > (W + moving) / n                                              # the axles only add
    # the single movable pulley in closed form: T1 − T0 = τ_f/R with the axle carrying the load and the frame (not the
    # sheave's own weight, which the rope carries), T0 + T1 = W + W_p
    if machine == "movable":
        mu = 0.3
        rho = 0.002 * mu / math.sqrt(1 + mu * mu)
        D = rho * (W + (mp * 1e-3 - m_sh) * G) / 0.025
        assert F == pytest.approx(0.5 * (W + moving + D), rel=1e-12)
    # a fixed pulley: T1 − T0 = τ_f/R with the axle carrying both segments and the sheave, T0 = W
    if machine == "fixed":
        rho = 0.002 * 0.3 / math.sqrt(1 + 0.09)
        assert F == pytest.approx(W * (0.025 + rho) / (0.025 - rho) + rho * m_sh * G / (0.025 - rho), rel=1e-12)
    # hook upwards (pulled down over a fixed pulley), zeroed hanging: 2w low
    hook_up = machine in ("fixed", "tackle")
    off = -2.0 * W_DYN if (hook_up and zero == "hanging") else 0.0
    assert w.ind == pytest.approx(F + off, rel=1e-12)
    frm = w.frame()[0]
    fr = frm["meas"]
    assert frm["bodies"]["D"]["F"] == fr["F"] and fr["F"] == pytest.approx(w.ind, rel=1e-7)   # the pointer: the reading
    assert fr["F_div"] == pytest.approx(_reading(w.ind), abs=1e-9) and fr["F_err"] == pytest.approx(0.1, abs=1e-12)
    assert fr["s"] == pytest.approx(n * fr["h"], rel=1e-15)
    assert fr["eta"] == pytest.approx(100.0 * W * fr["h"] / (F * fr["s"]), rel=1e-12)
    assert fr["lost_block"] == pytest.approx(100.0 * moving / (n * F), rel=1e-12)
    assert fr["eta"] + fr["lost_block"] + fr["lost_axle"] == pytest.approx(100.0, rel=1e-12)
    assert all(_ok(c) for c in _checks(msgs).values())


def test_the_pulleys_lab_axis_is_the_load_s_rise():
    w, _ = _world(PulleyWorld, "lab_pulleys")
    assert w.axis_values() == [0.02, 0.04, 0.06, 0.08, 0.10]
    w, _ = _world(PulleyWorld, "pulleys")
    assert w.axis_values() == [0.05]


def test_the_pulleys_draw_the_hand_and_the_load_moving():
    for machine, sign, n in (("fixed", -1, 1), ("movable", 1, 2), ("tackle", -1, 4)):
        w, _ = _world(PulleyWorld, "lab_pulleys", machine=machine)
        w.after_header()
        w.advance(0.08)
        b = w.frame()[0]["bodies"]
        assert b["D"]["d"] == [0.0, pytest.approx(sign * n * 0.08, rel=1e-15)]
        key = "W" if machine == "fixed" else "Mv"
        assert b[key]["d"] == [0.0, 0.08]


def test_the_pulleys_refuse_a_load_over_the_kit_s_limit():
    with pytest.raises(headless.PointRefused):
        _world(PulleyWorld, "pulleys", machine="fixed", load_g=600.0)


# --- the incline ----------------------------------------------------------------------------------------------------------
def _cycle(m_block, alpha, mu_s, mu_k, k=40.0, V=0.05):
    """The stick–slip limit cycle written here: M x'' = k u − W_t − μ_k N during the slip."""
    M = m_block + M_H + M_S / 3
    N = m_block * G * math.cos(math.radians(alpha))
    Wt = (m_block + M_H + M_S / 2) * G * math.sin(math.radians(alpha))
    w = math.sqrt(k / M)
    D = (mu_s - mu_k) * N / k
    A_ = math.hypot(D, V / w)
    return {"period": (math.pi + 2 * math.atan(V / (w * D))) / w + 2 * D / V, "start": Wt + mu_s * N,
            "mean": Wt + mu_k * N, "jump": k * (A_ - D), "trough": Wt + mu_k * N - k * A_}


@pytest.mark.parametrize("angle", [20.0, 30.0, 45.0])
@pytest.mark.parametrize("surface", ["wood", "felt"])
@pytest.mark.parametrize("zero", ["used", "hanging"])
def test_the_incline_against_the_stick_slip_closed_form(angle, surface, zero):
    w, msgs = _world(InclineWorld, "incline", angle_deg=angle, surface=surface, block_load_g=100.0, zero=zero)
    w.advance(10.0)
    mu = {"wood": (0.28, 0.17), "felt": (0.29, 0.22)}[surface]
    c = _cycle(0.21, angle, *mu)
    zero_off = W_DYN * (math.sin(math.radians(angle)) if zero == "used" else 1.0)
    assert w.F_start == pytest.approx(c["start"] - zero_off, rel=1e-9)
    assert w.F_peak - w.F_start == pytest.approx(c["jump"], rel=1e-7)
    assert float(np.mean(np.diff(w.slips[1:]))) == pytest.approx(c["period"], rel=1e-8)
    frm = w.frame()[0]
    fr = frm["meas"]
    assert fr["F_mean"] == pytest.approx(c["mean"] - zero_off, rel=1e-7)
    sa, ca = math.sin(math.radians(angle)), math.cos(math.radians(angle))
    # the references are the block's closed forms whatever the zero (review R-W08 F-1): μ·N + W·sin α, W the block's
    # weight; zeroed hanging the reading is w·(1 − sin α) below them, and that closed form is a readout of its own
    Wb, N = 0.21 * G, 0.21 * G * ca
    assert fr["F_start_cf"] == pytest.approx(mu[0] * N + Wb * sa, rel=1e-7)
    assert fr["F_mean_cf"] == pytest.approx(mu[1] * N + Wb * sa, rel=1e-7)
    assert fr["F_mean_zh"] == pytest.approx(mu[1] * N + Wb * sa - W_DYN * (1 - sa), rel=1e-7)
    near = fr["F_mean_cf"] if zero == "used" else fr["F_mean_zh"]
    assert fr["F_mean"] == pytest.approx(near, rel=1e-6)
    assert w.F_start == pytest.approx(fr["F_start_cf"] if zero == "used" else fr["F_start_cf"] - W_DYN * (1 - sa),
                                      rel=1e-7)
    # the drawing: the block at S0 + its travel, the pointer on the reading (clipped at its stops)
    assert frm["bodies"]["B"]["s"] == pytest.approx(0.05 + fr["s"], rel=1e-7)
    assert min(max(frm["bodies"]["D"]["F"], 0.0), 4.0) == pytest.approx(fr["F"], abs=1e-7)
    # the middle of the swing over the last second (written here from the run's pointer)
    seg = w.ptr[(w.ts >= 9.0 - 1e-9) & (w.ts <= 10.0 + 1e-9)]
    assert fr["F_mid"] == pytest.approx(0.5 * (seg.max() + seg.min()), rel=1e-7)
    assert fr["eta_cf"] == pytest.approx(100 * sa / (sa + mu[1] * ca), rel=1e-6)
    assert fr["eta"] == pytest.approx(100 * 0.21 * G * sa / (c["mean"] - zero_off), rel=1e-6)
    if zero == "used":       # zeroed as it is used the mean reading gives exactly sin α/(sin α + μ_k cos α)
        assert fr["eta"] == pytest.approx(fr["eta_cf"], rel=1e-6)
    assert fr["H_end"] == pytest.approx(1.0 * sa + 0.02 * ca, rel=1e-15)
    assert fr["h"] == pytest.approx(fr["s"] * sa, rel=1e-7)
    assert all(_ok(c) for c in _checks(msgs).values())


def test_the_incline_s_mean_needs_two_whole_cycles_after_the_first():
    """The mean is the hand's work over whole cycles from the second slip on: none before the fourth slip."""
    w, _ = _world(InclineWorld, "incline", angle_deg=30.0)
    w.advance(w.slips[2] + 1e-6)
    assert w.frame()[0]["meas"]["F_mean"] is None
    w.advance(w.slips[3] + 1e-6)
    assert w.frame()[0]["meas"]["F_mean"] is not None


def test_the_incline_says_nothing_before_it_happens():
    w, _ = _world(InclineWorld, "incline", angle_deg=30.0)
    w.advance(0.0)
    m = w.frame()[0]["meas"]
    assert m["F_start"] is None and m["F_peak"] is None and m["F_mean"] is None and m["eta"] is None
    w.advance(w.t_slip + 1e-6)
    m = w.frame()[0]["meas"]
    assert m["F_start"] is not None and m["F_peak"] is None
    w.advance(w.t_peak + 1e-6)
    assert w.frame()[0]["meas"]["F_peak"] == pytest.approx(w.F_peak, rel=1e-7)


@pytest.mark.parametrize("zero", ["used", "hanging"])
def test_the_incline_starts_with_the_thread_just_taut_where_the_block_holds_by_itself(zero):
    """10°, 110 g on wood: the block holds by itself (μ_s > tan α). A thread cannot push, so the spring carries at least
    the dynamometer's own moving parts along the board (review R-W08 F-4): zeroed along the board it reads exactly 0 at
    the start; zeroed hanging the indication is −w·(1 − sin α) and the pointer rests on its stop. The first slip then
    comes when the spring's pull grows from w·sin α to μ_s·N + W_t at the hand's speed. The slip's harmonic trough stays
    above zero (no set-up of the bench lets the thread go slack in a slip)."""
    c = _cycle(0.11, 10.0, 0.28, 0.17)
    assert c["trough"] > 0
    w, msgs = _world(InclineWorld, "incline", angle_deg=10.0, block_load_g=0.0, zero=zero)
    w.advance(10.0)
    sa = math.sin(math.radians(10.0))
    assert w.holds_itself and w.sl.u0 == pytest.approx(W_DYN * sa / 40.0, rel=1e-12)
    assert w.sl.spring_force(0.0) == pytest.approx(W_DYN * sa, rel=1e-12)
    if zero == "used":
        assert w.ind[0] == pytest.approx(0.0, abs=1e-12) and w.ptr[0] == pytest.approx(0.0, abs=1e-12)
    else:
        assert w.ind[0] == pytest.approx(-W_DYN * (1 - sa), rel=1e-9) and w.ptr[0] == 0.0
    assert w.t_slip == pytest.approx((c["start"] - W_DYN * sa) / (40.0 * 0.05), rel=1e-9)
    ev = [m for m in msgs if m.get("type") == "event" and m.get("kind") == "pull"][0]["text"]
    assert "holds by itself" in ev.msgid and ev.args["F"] == pytest.approx(0.0, abs=1e-12)
    assert ("stop" in ev.msgid) == (zero == "hanging")
    if zero == "hanging":
        assert ev.args["i"] == pytest.approx(-W_DYN * (1 - sa), rel=1e-5)
    ch = _checks(msgs)
    assert "period" in ch and "slack" not in ch
    assert w.cyc["F_trough"] == pytest.approx(c["trough"], rel=1e-9)
    assert ch["reading"]["value"] == pytest.approx(0.0 if zero == "used" else -W_DYN * (1 - sa), abs=1e-12)


@pytest.mark.parametrize("angle,zero", [(20.0, "used"), (30.0, "hanging"), (16.0, "hanging")])
def test_the_incline_keeps_the_engine_s_start_where_the_spring_holds_the_block(angle, zero):
    """Where the block would slide by itself the start is Incline.drag's default (the least that holds the block), bit
    for bit; the start's text says so, the pointer on its stop where zeroed hanging the indication is below zero."""
    w, msgs = _world(InclineWorld, "incline", angle_deg=angle, block_load_g=0.0, zero=zero)
    w.advance(0.0)
    assert not w.holds_itself and w.u0 is None
    ref = w.dyn.drag(w.inc, w.block, w.V, w.t_end, rtol=1e-13)
    assert w.sl.u0 == ref.u0 and w.sl.events == ref.events
    ev = [m for m in msgs if m.get("type") == "event" and m.get("kind") == "pull"][0]["text"]
    assert "holds the block" in ev.msgid and ev.args["F"] == pytest.approx(max(float(w.ind[0]), 0.0), rel=1e-5, abs=1e-12)
    assert ("stop" in ev.msgid) == (float(w.ind[0]) < 0)


# --- the Watch numbers -------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("surface", ["wood", "felt"])
def test_the_watch_numbers(surface):
    w, _ = _world(InclineWorld, "watch" if surface == "wood" else "watch_felt")
    w.advance(10.0)
    m = w.frame()[0]["meas"]
    W = VZ.WATCH[surface]
    assert round(w.t_slip, 3) == W["t_slip"]
    assert round(w.F_start, 2) == W["F_start"] and round(w.F_peak, 2) == W["F_peak"]
    assert round(w.F_peak - w.F_start, 3) == W["jump"]
    assert round(m["F_mean"], 2) == W["mean"] and round(m["eta"], 1) == W["eta"]
    wu, _ = _world(InclineWorld, "watch" if surface == "wood" else "watch_felt", zero="used")
    wu.advance(10.0)
    assert round(wu.frame()[0]["meas"]["eta"], 1) == W["eta_used"]
    if surface == "wood":
        assert round(100 * (w.F_peak - w.F_start) / w.F_start) == W["rel"]
        steady = w.ptr[int(2 * 250):]
        assert round(float(steady.min()), 2) == W["lo"] and round(float(steady.max()), 2) == W["hi"]
        assert round(float(np.mean(np.diff(w.slips[1:]))), 2) == W["period"]
        assert round(m["eta_start"], 1) == W["eta_start"]
        assert round(W_DYN * (1 - math.sin(math.radians(30.0))), 3) == W["low_by"]
    # what the instruments read (review R-W08 F-3): the dynamometer to 0.1 N, the block's weight hung on it, h/l = sin 30°
    mid = m["F_mid"]
    assert round(_reading(mid), 1) == W["mid_read"] and round(m["F_mean"], 3) == W["mean3"]
    wood = _world(InclineWorld, "watch")[0]
    wood.advance(10.0)
    eta_read = 100 * _reading(wood.W) * 0.5 / _reading(mid)
    assert round(eta_read, 1) == W["eta_read"]
    if surface == "wood":
        assert round(_reading(w.W), 1) == W["W_read"] and round(_reading(w.F_start), 1) == W["start_read"]
        assert round(100 * _reading(w.W) * 0.5 / _reading(w.F_start), 1) == W["eta_start_read"]
        assert round(w.F_start, 3) == W["start3"]
        assert round(_reading(wu.frame()[0]["meas"]["F_mid"]), 1) == W["mid_used_read"]
        assert round(W_DYN * (1 - 0.5) / 0.1, 2) == W["low_div"]
    for k in ("t_slip", "F_start", "F_peak", "mean", "eta", "eta_used", "eta_read"):
        fmt = {"t_slip": ".3f", "eta": ".1f", "eta_used": ".1f", "eta_read": ".1f"}.get(k, ".2f")
        assert _in_readmes(format(W[k], fmt)), (k, W[k])


def _caption(rid, at):
    rec = next(r for r in VZ.VIZ["recordings"] if r["id"] == rid)
    return next(c for c in rec["captions"] if c["at"] == at)["text"]


def test_the_watch_captions_say_what_the_runs_compute():
    """The captions' numbers against the worlds run here (not only against WATCH): the recording at half speed as its
    first caption says, the efficiencies by the read values first, the unrounded ones beside them (EN and RU)."""
    from lfphys.i18n import render
    ru = json.loads((HERE.parents[1] / "locales" / "ru.json").read_text(encoding="utf-8"))
    for rid in ("pulled", "pulled_felt"):
        rec = next(r for r in VZ.VIZ["recordings"] if r["id"] == rid)
        assert rec["speed"] == 0.5 and rec["fps"] == 25 and rec["seconds"] == 20
    assert "half speed" in _caption("pulled", 0.0).msgid
    assert "Замедление: вдвое" in ru[_caption("pulled", 0.0).msgid]  # i18n-ok: the Russian catalogue's text
    out = {}
    for sf, preset in (("wood", "watch"), ("felt", "watch_felt")):
        w, _ = _world(InclineWorld, preset)
        w.advance(10.0)
        u, _ = _world(InclineWorld, preset, zero="used")
        u.advance(10.0)
        out[sf] = (w, w.frame()[0]["meas"], u.frame()[0]["meas"])
    w, m, mu = out["wood"]
    a = _caption("pulled", 11.0).args
    assert a["m"] == round(_reading(m["F_mid"]), 1) and a["f"] == round(_reading(w.F_start), 1)
    assert a["W"] == round(_reading(w.W), 1)
    assert a["e"] == round(100 * a["W"] * 0.5 / a["m"], 1) and a["s"] == round(100 * a["W"] * 0.5 / a["f"], 1)
    assert a["mu"] == round(m["F_mean"], 3) and a["fu"] == round(w.F_start, 3)
    assert a["eu"] == round(m["eta"], 1) and a["su"] == round(m["eta_start"], 1) and a["u"] == round(mu["eta"], 1)
    assert a["lo"] == round(w.zero_off - W_DYN * 0.5, 3) and a["mz"] == round(_reading(mu["F_mid"]), 1)
    b = _caption("pulled", 0.6).args
    assert b["t"] == round(w.t_slip, 3) and b["f"] == round(w.F_start, 2) and b["p"] == round(w.F_peak, 2)
    wf, mf, muf = out["felt"]
    c = _caption("pulled_felt", 11.0).args
    assert c["m"] == round(_reading(mf["F_mid"]), 1) and c["e"] == round(100 * _reading(wf.W) * 0.5 / c["m"], 1)
    assert c["mu"] == round(mf["F_mean"], 3) and c["mw"] == round(m["F_mean"], 3)
    assert c["eu"] == round(mf["eta"], 1) and c["ew"] == round(m["eta"], 1) and c["u"] == round(muf["eta"], 1)
    for cap in (_caption("pulled", 11.0), _caption("pulled_felt", 11.0), _caption("pulled", 0.6)):
        en, r = render(cap, None, "en", numbers=True), render(cap, ru, "ru", numbers=True)
        assert "{" not in en and "{" not in r and r != en


# --- the ways (README §3's table), on the built atlas or computed by the atlas's runner --------------------------------------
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
        i = i * len(c["values"]) + c["values"].index(vals[c["param"]])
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
    msgs, _oc = A.run_point(V, spec, vals)
    return msgs


def _frames(msgs):
    return [m for m, _b in msgs if m.get("type") == "frame"]


def test_way_the_dynamometer_at_an_angle(built):
    rows = [f["meas"] for f in _frames(_point(built, "lab.lever", {"ar": "0.3", "ld": "200.0", "pv": "end"}))]
    phis = [r["phi"] for r in rows]
    assert phis == [0.0, 10.0, 20.0, 30.0, 40.0]
    F = [round(_reading(r["F"]), 1) for r in rows]
    assert F == [2.8, 2.9, 3.0, 3.3, 3.7]
    Fc = [f * r["l_dyn"] * math.cos(math.radians(r["phi"])) for f, r in zip(F, rows)]
    assert round(min(Fc), 2) == 2.80 and round(max(Fc), 2) == 2.86
    m0 = rows[0]["M_load"] + rows[0]["M_bar"]
    assert round(m0, 3) == 2.834
    for s in ("2.8, 2.9, 3.0, 3.3, 3.7 N", "2.80–2.86 N·m", "2.834 N·m"):
        assert s in README["en"], s
    assert "2,8, 2,9, 3,0, 3,3, 3,7 Н" in README["ru"] and "2,80–2,86 Н·м" in README["ru"]  # i18n-ok: README.ru.md's text


def test_way_the_arm_s_own_weight(built):
    out = {}
    for pv in ("centre", "end"):
        xs, ys, Fs = [], [], []
        for a in VZ.ARMS:
            r = _frames(_point(built, "lab.lever", {"ar": str(a), "ld": "100.0", "pv": pv}))[0]["meas"]
            F = _reading(r["F"])
            xs.append(r["M_load"]); ys.append(F * r["l_dyn"]); Fs.append(F)
        b, a0 = np.polyfit(xs, ys, 1)
        out[pv] = (a0, Fs)
    assert abs(out["centre"][0]) < 0.005 and round(out["end"][0], 2) == 2.23
    assert round(min(out["end"][1]), 1) == 2.3 and round(max(out["end"][1]), 1) == 2.6
    r = _frames(_point(built, "lab.lever", {"ar": "0.1", "ld": "100.0", "pv": "end"}))[0]["meas"]
    assert round(r["M_bar"], 4) == 2.2457 and round(r["F_naive"], 3) == 0.098
    for s in ("2.23 N·m", "2.2457 N·m", "0.098–0.392 N", "2.3–2.6 N"):
        assert _in_readmes(s), s


def test_way_the_pulley_s_mass_forgotten(built):
    r = _frames(_point(built, "lab.pulleys", {"lp": "100.0", "mc": "movable", "pulley_g": 50.0, "zr": "used"}))[-1]["meas"]
    F = _reading(r["F"])
    assert round(F, 1) == 0.8 and r["s"] == pytest.approx(2 * r["h"])
    eta_read = 100 * 0.1 * G * r["h"] / (F * r["s"])
    assert round(eta_read) == 61 and round(r["eta"], 1) == 65.3
    assert round(r["lost_block"], 1) == 32.6 and round(r["lost_axle"], 1) == 2.1
    # the pull just above the half mark: over the axles' assumed μ the reading is 0.7 or 0.8 N (70 or 61 %)
    f0, f1 = (kit.tackle("movable", 0.05, mu).pull(0.1)["F"] for mu in (0.2, 0.4))
    assert (round(_reading(f0), 1), round(_reading(f1), 1)) == (0.7, 0.8)
    assert (round(100 * 0.1 * G / (2 * 0.7)), round(100 * 0.1 * G / (2 * 0.8))) == (70, 61)
    assert (round(f0, 4), round(f1, 4)) == (0.7463, 0.7559)
    r20 = _frames(_point(built, "lab.pulleys", {"lp": "100.0", "mc": "movable", "pulley_g": 20.0, "zr": "used"}))[-1]["meas"]
    assert round(r20["eta"], 1) == 81.6 and round(r20["F_pull"], 4) == 0.6008
    assert round(_reading(r20["F"]), 1) == 0.6 and round(100 * 0.1 * G / (2 * _reading(r20["F"]))) == 82
    for s in ("65.3 %", "32.6 %", "2.1 %", "81.6 %", "0.7513 N", "0.6008 N", "0.7463–0.7559 N", "82 %"):
        assert _in_readmes(s), s
    assert "0.7 or 0.8 N (70 or 61 %)" in README["en"] and "0,7 или 0,8 Н (70 или 61 %)" in README["ru"]  # i18n-ok: README.ru.md's text


def test_way_the_zero_over_a_fixed_pulley(built):
    r = _frames(_point(built, "lab.pulleys", {"lp": "100.0", "mc": "fixed", "pulley_g": 50.0, "zr": "hanging"}))[-1]["meas"]
    F = _reading(r["F"])
    assert round(F, 1) == 0.9 and round(r["F_pull"], 4) == 1.0291
    assert round(100 * 0.1 * G * r["h"] / (F * r["s"])) == 109
    t = _frames(_point(built, "lab.pulleys", {"lp": "100.0", "mc": "tackle", "pulley_g": 20.0, "zr": "hanging"}))[-1]["meas"]
    Ft = _reading(t["F"])
    assert round(Ft, 1) == 0.2 and round(100 * 0.1 * G * t["h"] / (Ft * t["s"])) == 123
    for s in ("109 %", "123 %", "1.0291 N"):
        assert _in_readmes(s), s


def _incline_last(built, **v):
    return _frames(_point(built, "lab.incline", v))[-1]["meas"]


def test_way_the_start_s_jerk(built):
    m = _incline_last(built, angle_deg=30.0, sf="wood", zr="used", lb="0.0")
    W, Fx, Fm = _reading(m["W"]), _reading(m["F_max"]), _reading(m["F_mid"])
    l, h = _reading(m["s"], 0.001), _reading(m["h"], 0.001)
    assert (round(W, 1), round(Fx, 1), round(Fm, 1)) == (1.1, 0.8, 0.7)
    assert round(100 * W * h / (Fx * l), 1) == 68.8 and round(100 * W * h / (Fm * l), 1) == 78.6
    assert _in_readmes("68.8 %") and _in_readmes("78.6 %")


def test_way_the_board_s_ends(built):
    for ang, more in ((10.0, 11.3), (45.0, 2.0)):
        m = _incline_last(built, angle_deg=ang, sf="wood", zr="used", lb="0.0")
        sa = math.sin(math.radians(ang))
        assert round(100 * (m["H_end"] / m["L"] / sa - 1), 1) == more
        assert m["h"] / m["s"] == pytest.approx(sa, rel=1e-6)
    assert round(_incline_last(built, angle_deg=10.0, sf="wood", zr="used", lb="0.0")["H_end"], 3) == 0.193
    for s in ("11.3 %", "2.0 %", "0.193 m"):
        assert _in_readmes(s), s


def test_way_the_zero_along_the_board(built):
    """Read as the instruments read (review R-W08 F-3): the middle to 0.1 N, the weight 1.1 N, l and h to 1 mm; the
    unrounded means beside them; the references the block's closed form and, separately, the zeroed-hanging one."""
    h = _incline_last(built, angle_deg=10.0, sf="wood", zr="hanging", lb="0.0")
    u = _incline_last(built, angle_deg=10.0, sf="wood", zr="used", lb="0.0")
    sa = math.sin(math.radians(10.0))
    assert u["F_mean"] - h["F_mean"] == pytest.approx(W_DYN * (1 - sa), rel=1e-6)
    assert round(W_DYN * (1 - sa), 3) == 0.057
    read = {}
    for k, m in (("h", h), ("u", u)):
        W, Fm = _reading(m["W"]), _reading(m["F_mid"])
        l, hh = _reading(m["s"], 0.001), _reading(m["h"], 0.001)
        read[k] = (round(Fm, 1), round(100 * W * hh / (Fm * l), 1))
    assert read == {"h": (0.3, 63.7), "u": (0.4, 47.8)}
    assert (round(h["F_mean"], 3), round(u["F_mean"], 3)) == (0.311, 0.368)
    assert (round(h["eta"], 1), round(u["eta"], 1)) == (60.2, 50.9)
    # F-1: the reference beside the mean is μ_k·N + W·sin α whatever the zero; the zeroed-hanging closed form apart
    assert h["F_mean_cf"] == u["F_mean_cf"] and round(h["F_mean_cf"], 5) == 0.36792
    assert h["F_mean_zh"] == pytest.approx(h["F_mean"], rel=1e-6) and h["F_start_cf"] == u["F_start_cf"]
    for s in ("0.311 N", "0.368 N", "60.2 %", "50.9 %", "0.057 N"):
        assert _in_readmes(s), s
    assert "0.3 N against 0.4 N" in README["en"] and "63.7 % against 47.8 %" in README["en"]
    assert "0,3 Н против 0,4 Н" in README["ru"] and "63,7 % против 47,8 %" in README["ru"]  # i18n-ok: README.ru.md's text
    st = next(s for s in VZ.STEPS if s["id"] == "incline")
    assert "F_mean_zh" in st["readouts"] and "F_mean" in st["readouts"]


def test_explore_s_numbers_in_the_readme(built):
    lev = _frames(_point(built, "lever", {"ar": "0.2", "ld": "100.0", "pv": "centre"}))[-1]["meas"]
    end = _frames(_point(built, "lever", {"ar": "0.2", "ld": "100.0", "pv": "end"}))[-1]["meas"]
    assert round(lev["F_pull"], 4) == 0.3963 and round(lev["F_div"], 1) == 0.4
    assert round(end["F_pull"], 4) == 2.4439 and round(end["F_naive"], 4) == 0.1961
    tk = _frames(_point(built, "pulleys", {"lp": "100.0", "mc": "tackle", "pulley_g": 50.0}))[-1]["meas"]
    assert round(tk["F_pull"], 4) == 0.5505 and round(tk["eta"], 1) == 44.5
    etas = {s: [] for s in ("wood", "felt")}
    starts = []
    for sf in ("wood", "felt"):
        for ang in (10.0, 20.0, 30.0, 45.0):
            m = _frames(_point(built, "incline", {"angle_deg": ang, "sf": sf, "lb": "0.0"}))[-1]["meas"]
            etas[sf].append(round(m["eta"], 1))
            if sf == "wood":
                starts.append(round(m["eta_start"], 1))
    assert etas["wood"] == [50.9, 68.2, 77.3, 85.5] and etas["felt"] == [44.5, 62.3, 72.4, 82.0]
    assert starts == [38.6, 56.5, 67.3, 78.1]
    for s in ("0.3963 N", "2.4439 N", "0.1961 N", "0.5505 N", "44.5 %", "50.9 / 68.2 / 77.3 / 85.5 %",
              "44.5 / 62.3 / 72.4 / 82.0 %", "38.6 / 56.5 / 67.3 / 78.1 %"):
        assert _in_readmes(s), s


def test_the_info_bands_in_the_readme():
    """The bearing's τ₀ band moves the pull by at most 0.1 of a division; the start's peak over the hand's speed band."""
    w, msgs = _world(LeverWorld, "lever", pivot="centre", arm_m=0.4, load_g=200.0)
    w.after_header()
    d = _checks(msgs)["tau0"]["note"]
    assert round(d.args["d"], 2) <= 0.10
    wi, mi = _world(InclineWorld, "incline", angle_deg=30.0)
    wi.advance(10.0)
    sp = _checks(mi)["speed"]["note"].args
    assert round(sp["a"], 3) == 0.009 and round(sp["b"], 2) == 0.14 and round(sp["d"], 3) == 0.046
    assert _in_readmes("0.009–0.14 N")
    assert "at most 0.1 of a division" in README["en"] and "не больше 0,1 деления" in README["ru"]  # i18n-ok: README.ru.md's text


def test_lab_references():
    r = VZ.lab_reference("lever", {}, {}, "slope_one")
    assert r["value"] == 1.0
    b = VZ.lab_reference("lever", {}, {}, "bar_end")
    assert b["value"] == pytest.approx(0.458 * G * 0.5, rel=1e-12)
    with pytest.raises(ValueError):
        VZ.lab_reference("pulleys", {}, {}, "slope_one")


# --- the built atlases and recordings ----------------------------------------------------------------------------------------
def _read(path: Path):
    data = gzip.decompress(path.read_bytes())
    return [m for _off, m in protocol.iter_stream(data, len(protocol.MAGIC))]


@pytest.mark.skipif(not ATLAS_DIR, reason=NO_ATLAS)
@pytest.mark.parametrize("aid", ["lever", "pulleys", "incline", "lab.lever", "lab.pulleys", "lab.incline"])
def test_built_atlases_end_with_every_check(built, aid):
    mf, man, _pool = _manifest(built, aid)
    n_ok = 0
    for i, p in enumerate(man["points"]):
        assert p and p[0], (aid, i)                                           # nothing refused on this bench
        last = {}
        for m in (protocol.peek_meta(x) for x in _read(mf.parent / p[0])):
            if m.get("type") == "check":
                last[m["id"]] = m
        for cid, c in last.items():
            if not c.get("info"):
                assert _ok(c), (aid, i, cid, c.get("value"), c.get("ref"))
        n_ok += 1
    assert n_ok == {"lever": 24, "pulleys": 18, "incline": 24, "lab.lever": 48, "lab.pulleys": 36,
                    "lab.incline": 48}[aid]


@pytest.mark.skipif(not ATLAS_DIR, reason=NO_ATLAS)
@pytest.mark.parametrize("rid,surface", [("pulled", "wood"), ("pulled_felt", "felt")])
def test_built_recording_captions(built, rid, surface):
    """The recording's own start event carries the caption's numbers."""
    msgs = [protocol.peek_meta(m) for m in _read(Path(ATLAS_DIR) / V / built["recordings"][rid]["file"])]
    st = [m for m in msgs if m.get("type") == "event" and m.get("kind") == "start"][0]
    W = VZ.WATCH[surface]
    assert round(st["t"], 3) == W["t_slip"]
    assert round(st["data"]["F"], 2) == W["F_start"] and round(st["data"]["F_peak"], 2) == W["F_peak"]
    last = [m for m in msgs if m.get("type") == "frame"][-1]["meas"]
    assert round(last["F_mean"], 2) == W["mean"] and round(last["eta"], 1) == W["eta"]


def test_the_instruments_are_the_bench_s():
    """Lab work's dynamometers read to their division with the band the engine gives (±0.05 N plus half a division),
    the rulers to 1 mm with half a division; the formula columns use the bench's g."""
    I = VZ.INSTRUMENTS
    for key, dyn in (("dyn", kit.DYN_LEVER), ("dyn_max", kit.DYN_INCLINE), ("dyn_mid", kit.DYN_INCLINE),
                     ("dyn_w", kit.DYN_INCLINE)):
        d = kit.dynamometer(dyn)
        assert I[key]["division"] == d.division and I[key]["error"] == pytest.approx(d.error + d.division / 2)
    assert kit.DYN_LEVER == kit.DYN_PULLEY == "school_5n" and kit.DYN_INCLINE == "school_4n"
    for key in ("ruler_h", "ruler_s", "tape_s", "tape_h", "tape_board", "tape_end"):
        assert I[key]["division"] == 0.001 and I[key]["error"] == 0.0005
    assert I["arm_scale"]["reads"] == "arm" and I["dyn_arm"]["reads"] == "l_dyn" and I["tape_end"]["reads"] == "H_end"
    cols = {c["id"]: c for st in VZ.STEPS for c in st["columns"] if "expr" in c}
    assert cols["W"]["expr"] == f"m * {G:.5f} / 1000"
    lever = next(st for st in VZ.STEPS if st["id"] == "lever")
    assert {c["id"]: c.get("expr") for c in lever["columns"]}["MFc"] == "F * l * cosd(phi)"


# --- what the screens and the task sheet take from the computation (review R-W08 F-5) -----------------------------------
def test_explore_pulleys_read_the_rope_zeroed_as_used(built):
    """Explore «Pulleys» zeroes the dynamometer as it is used: at every point its reading to the division is the rope's
    pull read (a fixed pulley's or the tackle's hook upwards would read 2w low zeroed hanging)."""
    spec = SPECS["pulleys"]
    assert next(s for s in VZ.VIZ["screens"] if s["id"] == "pulleys")["fixed"] == {"zero": "used"}
    n = 0
    for vals in _grid(spec):
        m = _frames(_point(built, "pulleys", vals))[-1]["meas"]
        assert m["F"] == pytest.approx(m["F_pull"], rel=1e-7), vals
        assert m["F_div"] == pytest.approx(_reading(m["F_pull"]), abs=1e-9), vals
        n += 1
    assert n == 18


def _grid(spec):
    import itertools
    cs = spec["controls"]
    for combo in itertools.product(*[c["values"] for c in cs]):
        yield {c["param"]: v for c, v in zip(cs, combo)}


def test_the_instruments_read_what_they_say():
    """Each Lab instrument reads the measurable its label names."""
    want = {"arm_scale": "arm", "dyn_arm": "l_dyn", "weights": "m_load", "dyn": "F", "protractor": "phi",
            "ruler_h": "h", "ruler_s": "s", "dyn_max": "F_max", "dyn_mid": "F_mid", "dyn_w": "W", "tape_s": "s",
            "tape_h": "h", "tape_board": "L", "tape_end": "H_end"}
    assert {k: v["reads"] for k, v in VZ.INSTRUMENTS.items()} == want
    assert VZ.INSTRUMENTS["protractor"]["unit"] == "°" and VZ.INSTRUMENTS["tape_h"]["unit"] == "m"


def _eval(expr, row):
    return eval(expr, {"__builtins__": {}}, {"cosd": lambda x: math.cos(math.radians(x)), **row})  # noqa: S307


def _columns(step_id, inst):
    """A Lab step's table row: the instruments' columns from ``inst`` (instrument → reading), then its formulas."""
    st = next(s for s in VZ.STEPS if s["id"] == step_id)
    row = {}
    for c in st["columns"]:
        row[c["id"]] = inst[c["from"]] if "from" in c else _eval(c["expr"], row)
    return row


def test_the_lab_columns_compute_the_laws():
    """Each formula column on a set-up where the right and the wrong expression differ."""
    r = _columns("lever", {"arm_scale": 0.3, "dyn_arm": 1.0, "weights": 200.0, "dyn": 3.3, "protractor": 30.0})
    Wl = 0.2 * G
    assert r["W"] == pytest.approx(Wl, rel=1e-5) and r["MW"] == pytest.approx(Wl * 0.3, rel=1e-5)
    assert r["MF"] == pytest.approx(3.3 * 1.0) and r["MFc"] == pytest.approx(3.3 * math.cos(math.radians(30.0)))
    r = _columns("pulleys", {"weights": 100.0, "ruler_h": 0.04, "ruler_s": 0.08, "dyn": 0.8})
    assert r["Au"] == pytest.approx(0.1 * G * 0.04, rel=1e-5) and r["Ah"] == pytest.approx(0.8 * 0.08)
    assert r["eta"] == pytest.approx(100 * 0.1 * G * 0.04 / (0.8 * 0.08), rel=1e-5) and r["n"] == pytest.approx(2.0)
    r = _columns("incline", {"dyn_w": 1.1, "dyn_max": 0.8, "dyn_mid": 0.7, "tape_s": 0.4, "tape_h": 0.2,
                             "tape_board": 1.0, "tape_end": 0.517})
    assert r["eta"] == pytest.approx(100 * 1.1 * 0.2 / (0.7 * 0.4)) and r["sa"] == pytest.approx(0.5)
    assert r["eta_b"] == pytest.approx(100 * 1.1 * 0.517 / (0.7 * 1.0))


def test_the_lab_steps_stop_where_their_runs_end():
    st = {s["id"]: s for s in VZ.STEPS}
    assert st["lever"]["stop"] == {"frames": "all"} and st["pulleys"]["stop"] == {"frames": "all"}
    assert st["incline"]["stop"] == {"world_s": kit.T_END} and st["incline"]["frame_dt"] == 0.04
    inc = next(s for s in VZ.VIZ["screens"] if s["id"] == "incline")
    assert inc["stop"] == {"world_s": kit.T_END} and inc["fixed"] == {"zero": "used"}


def test_the_controls_label_what_they_set():
    """A weights control's labels count its pieces; the task sheet's variants set what their goals say."""
    for c in (VZ._LEVER_LOAD_X, VZ._LEVER_LOAD_L, VZ._PULLEY_LOAD, VZ._BLOCK_LOAD):
        piece = 50 if c in (VZ._LEVER_LOAD_X, VZ._LEVER_LOAD_L) else 100
        for v, lab in zip(c["values"], c["labels"]):
            g = float(v)
            if g == 0:
                assert lab.msgid == "no load"
            else:
                assert lab.args["m"] == piece and lab.args["n"] * piece == g, (c["id"], v)
    assert VZ._PULLEY_LOAD["values"] == ["100.0", "200.0", "300.0"]   # FIPI's three loads (review R-W08 F-15)
    assert [a.args["a"] for a in VZ._ARM["labels"]] == VZ.ARMS == [0.1, 0.15, 0.2, 0.25, 0.3, 0.4]
    var = {v["id"]: v for v in VZ.WORKSHEET["variants"]}
    assert var["incline7"]["values"]["incline"]["sf"] == "wood" and "on wood" in var["incline7"]["text"]["goal"].msgid
    assert var["lever7"]["values"]["lever"]["pv"] == "centre" and "middle hole" in var["lever7"]["text"]["goal"].msgid
    assert var["rigid10"]["values"]["lever"]["pv"] == "end" and "last hole" in var["rigid10"]["text"]["goal"].msgid
    assert var["pulleys9"]["values"]["pulleys"]["zr"] == "used"


def test_the_checks_tolerances():
    """The drawer's tolerances as README §4 states them."""
    w, msgs = _world(LeverWorld, "lever", pivot="end")
    w.after_header()
    ch = _checks(msgs)
    assert ch["balance"]["tol"] == 1e-9 and ch["reading"]["tol"] == 1e-9 and ch["band"]["tol"] == 1e-7
    w, msgs = _world(PulleyWorld, "pulleys")
    w.after_header()
    ch = _checks(msgs)
    assert ch["ledger"]["tol"] == 1e-9 and ch["frictionless"]["tol"] == 1e-9
    w, msgs = _world(InclineWorld, "incline")
    w.advance(10.0)
    ch = _checks(msgs)
    assert ch["start"]["tol"] == 1e-9 and ch["period"]["tol"] == 1e-6 and ch["mean"]["tol"] == 1e-6
    assert ch["peak"]["tol"] == 1e-8 and ch["ledger"]["tol"] == 1e-8


@pytest.mark.parametrize("surface", ["wood", "felt"])
def test_the_incline_s_ledger_at_10_degrees(surface):
    """The set-up that needed the drag's tolerance 1e-13 (worlds.RTOL_DRAG): 10°, 110 g, the spring carrying the
    dynamometer's parts at the start; the energy ledger well inside its 1e-8."""
    w, msgs = _world(InclineWorld, "incline", angle_deg=10.0, surface=surface)
    w.advance(10.0)
    c = _checks(msgs)["ledger"]
    assert abs(c["rel"]) < 1e-10, c["rel"]


@pytest.mark.parametrize("surface", ["wood", "felt"])
def test_the_info_rows_numbers(surface):
    """The friction band's efficiencies (μ_k's band, a closed form), the axles' and the sheave's bands."""
    w, msgs = _world(InclineWorld, "incline", angle_deg=30.0, surface=surface)
    w.advance(10.0)
    a = _checks(msgs)["friction"]["note"].args
    lo, hi = kit.friction(surface, "low").mu_k, kit.friction(surface, "high").mu_k
    assert (round(lo, 2), round(hi, 2)) == {"wood": (0.17, 0.48), "felt": (0.22, 0.62)}[surface]
    s, c = 0.5, math.cos(math.radians(30.0))
    assert a["k0"] == pytest.approx(lo, rel=1e-5) and a["k1"] == pytest.approx(hi, rel=1e-5)
    assert a["e0"] == pytest.approx(100 * s / (s + hi * c), rel=1e-5) and a["e1"] == pytest.approx(100 * s / (s + lo * c), rel=1e-5)
    wp, mp = _world(PulleyWorld, "pulleys")
    wp.after_header()
    ax = _checks(mp)["axle"]["note"].args
    sh = _checks(mp)["sheave"]["note"].args
    assert ax["f0"] < wp.pl["F"] < ax["f1"] and sh["a"] == 5 and sh["b"] == 20 and sh["s"] == 10
    for mu, f in ((0.2, ax["f0"]), (0.4, ax["f1"])):
        assert f == pytest.approx(kit.tackle("movable", 0.05, mu).pull(0.1)["F"], rel=1e-5)
    for msh, f in ((0.005, sh["f0"]), (0.020, sh["f1"])):
        assert f == pytest.approx(kit.tackle("movable", 0.05, 0.3, msh).pull(0.1)["F"], rel=1e-5)
