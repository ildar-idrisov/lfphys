# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S46's Explore «Power line»: LD Didactic's own «Overhead line model» VP3.4.5.8 (EX4 design §3.2, FRP «Модель линии
электропередачи»; step W46b, the owner's choice of 2026-12-12). The bench's parts by second methods; the direct line
against its closed form (computed by default: seconds a point); LD's three observations; the line through the
transformers against three closed forms and every grid point with every check ✓ (the built atlas, or
``LFVIZ_S46_SLOW=1``: about 15 min of one CPU for the 16 transformed points).

The closed forms (``bench.line_closed_form``) are written by hand from the parts' own laws, with the lamp as its
filament's resistance at the quasi-static balance U²/R(T) = P_rad(T): «network» (the direct line, a nodal solve),
«ideal» (ideal transformers), «series» (the windings' resistance and 3-D leakage), «magnetising» (plus each core's
magnetising branch from the fitted loop at its own flux). What each leaves out is what separates it from the run."""

import math
import os
import subprocess
import sys

import numpy as np
import pytest

from lfviz.headless import PointRefused
from s46_oscillating_circuit.engine import bench as B
from s46_oscillating_circuit.engine import kit
from test_s46_screens import SLOW, SPECS, _built, _frames, _grid, _point, _run

LINE = "line"
R_ALL = ("0.0", "10.0", "47.0", "100.0")
U_ALL = ("6.0", "8.0")


def _xfmr():
    if _built(LINE) is None and not SLOW:
        pytest.skip("the line through the transformers: needs the built atlas or LFVIZ_S46_SLOW=1")


def _end(tr, rl, us):
    """The point's readouts (its last frame: the steady state's rms values and powers)."""
    return _frames(LINE, tr=tr, rl=rl, us=us)[-1]["meas"]


def _refused(tr, rl, us) -> bool:
    """Whether the point is refused (the lamp burns out): from the built atlas, or by running it."""
    built = _built(LINE)
    if built is not None:
        i = next(j for j, g in enumerate(_grid(SPECS[LINE])) if g == {"tr": tr, "rl": rl, "us": us})
        return built[i] is None
    try:
        _point(LINE, tr=tr, rl=rl, us=us)
    except PointRefused:
        return True
    return False


def _checks(tr, rl, us):
    return {m["id"]: m for m, _b in _point(LINE, tr=tr, rl=rl, us=us) if m.get("type") == "check"}


# --- the parts ---------------------------------------------------------------------------------------------------------
def test_the_grid_is_lds_experiment_with_a_sweep_of_the_line():
    """LD's VP3.4.5.8: directly, 250 : 1000 and 125 : 1000; the supply at 6 or 8 V; LD's 47 Ω in each conductor among
    0, 10, 47, 100 Ω; one lamp (LD's set has one)."""
    spec = SPECS[LINE]
    assert [c["values"] for c in spec["controls"]] == [["direct", "x4", "x8"], list(R_ALL), list(U_ALL)]
    assert len(_grid(spec)) == 24
    assert B.LAMP_RATING == {"V": 2.5, "P": 0.25, "T_op": 2500.0} and B.TAP["turns"] == 125


def test_the_lamp_is_sized_from_lds_rating():
    """LD 505 11: 2.5 V, 0.1 A, 0.25 W. The filament sized from it draws its rated power at its rated voltage at the
    assumed 2500 K (its own steady state), and its cold resistance follows from tungsten's resistivity."""
    f = B.lamp_filament()
    T = f.steady_temperature(2.5)
    assert abs(T / 2500.0 - 1) < 1e-6 and abs(2.5 ** 2 / f.resistance(T) / 0.25 - 1) < 1e-6
    assert 1.5 < f.describe()["R_cold"] < 2.1


def test_the_step_down_pair_takes_the_step_up_pairs_leakage_exchanged():
    """The 3-D table has no 1000-turn primary: T2 takes the step-up pair's values with the windings exchanged. The
    table's own exchanged pairs agree within 0.1 %, well inside its numerical uncertainty (±1.5 %). The A–M tap's pairs
    are the table's own solves: the inner half of 562 13's layers (taken) and the outer half (3 % less leakage)."""
    for a, b in (("562_13", "562_14"), ("562_14", "562_18"), ("562_13", "562_18")):
        la, lb = kit.leakage(a, b), kit.leakage(b, a)
        assert abs(la[0] / lb[1] - 1) < 1.2e-3 and abs(la[1] / lb[0] - 1) < 1.2e-3, (a, b, la, lb)
    assert B.line_leakage("562_15", "562_13_AM") == tuple(reversed(kit.leakage("562_13_AM", "562_15")))
    inner, outer = kit.leakage("562_13_AM", "562_15")[0], kit.leakage("562_13_ME", "562_15")[0]
    full = kit.leakage("562_13", "562_15")[0]
    assert 0.9 < outer / inner < 1.0 and 0.2 < inner / full < 0.3, (inner, outer, full)


def test_the_lines_capacitance_and_leads_by_hand():
    """The line's two conductors (each two 100 cm leads of 2.5 mm²) 5 cm apart (assumed): C = πε₀l/acosh(D/d); a 50 cm
    lead's resistance: 2.5 mm² of copper plus LD's printed 1.8 mΩ contact resistance."""
    d = math.sqrt(4 * 2.5e-6 / math.pi)
    c = math.pi * 8.8541878128e-12 * 2.0 / math.log(0.05 / d + math.sqrt((0.05 / d) ** 2 - 1))
    assert abs(B.line_capacitance() / c - 1) < 1e-9 and 13e-12 < c < 15e-12
    assert abs(B.ld_lead(0.5) - (1.7241e-8 * 0.5 / 2.5e-6 + 1.8e-3)) < 2e-6


def test_the_cores_fundamental_by_a_sweep():
    """``core_branch``: the symmetric loop's tip at H_m by a sweep of the fitted material against B̂."""
    for Bh in (0.07, 0.15):
        cb = B.core_branch(Bh)
        m = kit.iron_core().material
        Hm = cb["H_m"]
        path = np.concatenate([np.linspace(0, Hm, 50), np.linspace(Hm, -Hm, 100), np.linspace(-Hm, Hm, 100)])
        Bs, _ = m.sweep(path)
        assert abs(Bs[-1] / Bh - 1) < 1e-6, (Bh, Bs[-1])
        assert abs(cb["mu_a"] - Bh / (4e-7 * math.pi * Hm)) < 1e-9 * cb["mu_a"] and cb["P"] > 0


def test_the_closed_forms_through_ideal_transformers():
    """The ideal transformers' closed form by hand: the ideal source through the low sides' four 50 cm leads, the high
    side (four 50 cm leads, the line's two conductors) referred by (N_low/1000)², the lamp (the probe and the line's
    14 pF left out here: below 10⁻⁵)."""
    for tr, n in (("x4", 250), ("x8", 125)):
        for R in (0, 47):
            c = B.line_closed_form(tr, R, 8.0, "ideal")
            f = B.lamp_filament()
            Rl = f.resistance(c["T"])
            r50, r100 = B.ld_lead(0.5), B.ld_lead(1.0)
            a = n / 1000
            U = 8.0 * Rl / abs(4 * r50 + (4 * r50 + 2 * (2 * r100 + R)) * a * a + Rl)
            assert abs(U / c["U"] - 1) < 2e-5, (tr, R, U, c["U"])


def test_the_burnt_out_set_up_is_refused():
    """Directly with no resistor at 8 V the 2.5 V lamp gets the whole 8 V: its filament's steady temperature would
    pass tungsten's melting point. The point is refused with that reason (LD: «At 8 V, the lamp may burn out»)."""
    c = B.line_closed_form("direct", 0, 8.0, "network")
    from lfphys.theories.models import circuit_devices as CD
    assert c["T"] >= CD.Filament.T_MELT - 1e-6
    with pytest.raises(B.LampBurnsOut):
        B.PowerLine("direct", 0, 8.0)
    built = _built(LINE)
    if built is not None:
        i = next(j for j, g in enumerate(_grid(SPECS[LINE])) if g == {"tr": "direct", "rl": "0.0", "us": "8.0"})
        assert built[i] is None
    else:
        with pytest.raises(PointRefused):
            _run(LINE, {"tr": "direct", "rl": "0.0", "us": "8.0"})


#: the shown set-ups with the state «a real bulb may burn out …» (the owner's choice of 2026-12-13, review R-E4c P1):
#: the shorter end of the filament's life estimate over the assumed operating temperature (2700 K, by the second method)
#: melts or lasts under the demonstration time (``bench.LIFE_DEMO_S``, 10 min). Measured: melts at 2700 K directly at
#: 0 Ω 6 V and 10 Ω 8 V, through 1 : 4 at 0, 10 and 47 Ω and 8 V, through 1 : 8 at 0 and 10 Ω and 6 V; under 10 min
#: directly at 10 Ω 6 V (6.7 min), through 1 : 4 at 0, 10, 47 Ω and 6 V (30 s, 42 s, 2.5 min) and 100 Ω 8 V (14 s), through
#: 1 : 8 at 47 and 100 Ω and 6 V (9 s, 15 s); not: directly at 47 and 100 Ω, 1 : 4 at 100 Ω and 6 V (17 min)
SHORT_LIFE = {("direct", "0.0", "6.0"), ("direct", "10.0", "6.0"), ("direct", "10.0", "8.0"),
              ("x4", "0.0", "6.0"), ("x4", "0.0", "8.0"), ("x4", "10.0", "6.0"), ("x4", "10.0", "8.0"),
              ("x4", "47.0", "6.0"), ("x4", "47.0", "8.0"), ("x4", "100.0", "8.0"),
              ("x8", "0.0", "6.0"), ("x8", "10.0", "6.0"), ("x8", "47.0", "6.0"), ("x8", "100.0", "6.0")}

#: the set-ups refused because the lamp burns out (review R-S4d T1: pinned, not «a mean above 3400 K»)
BURNS = {("direct", "0.0", "8.0"), ("x8", "0.0", "8.0"), ("x8", "10.0", "8.0"), ("x8", "47.0", "8.0"),
         ("x8", "100.0", "8.0")}


def test_the_refused_set_is_exactly_the_burn_outs():
    """Every grid point by the second method alone (``ripple_closed_form``: the network's Thevenin equivalent driving
    the filament's own equations, no run): the five set-ups in ``BURNS`` reach tungsten's melting point, and the bench
    refuses them before any run (directly at 0 Ω and 8 V already by the quasi-static mean); every other point reaches a
    periodic state whose peak stays at least 10 K under the melting point (the hottest, 1 : 4 at 0 Ω and 8 V, 13 K at
    the assumed 2500 K; how the class moves with the assumption is in the READMEs)."""
    from lfphys.theories.models import circuit_devices as CD
    for g in _grid(SPECS[LINE]):
        key = (g["tr"], g["rl"], g["us"])
        r = B.ripple_closed_form(g["tr"], float(g["rl"]), float(g["us"]))
        if key in BURNS:
            assert r["burns"], (key, r)
            with pytest.raises(B.LampBurnsOut) as burn:
                B.PowerLine(*key[:1], float(key[1]), float(key[2]))
            assert burn.value.by == ("closed" if key[0] == "direct" else "ripple"), (key, burn.value.by)
        else:
            assert not r["burns"] and r["converged"], (key, r)
            assert CD.Filament.T_MELT - r["T_max"] >= 10.0, (key, r["T_max"])
            # the life's shorter end (2700 K) by the same method: melting or under the demonstration time exactly at
            # ``SHORT_LIFE``; the longer end (2300 K) never melts on a shown point
            lo = B.ripple_closed_form(g["tr"], float(g["rl"]), float(g["us"]), T_op=B.LAMP_T_SENS[1])
            assert (lo["burns"] or lo["life_s"] < B.LIFE_DEMO_S) == (key in SHORT_LIFE), (key, lo.get("life_s"))


def test_the_life_readouts_are_the_engines_estimates():
    """Directly at 0 Ω and 6 V: the bench's 2500 K life is ``Filament.life_bound`` over the run's own period samples
    (its end sample, a repeat of its start, left out); the ends of the range are the second method's at 2300 and
    2700 K (here 2700 K melts: the readout gives its reason); the ratio to the rated life is the readout's; the header
    carries the range for the screen's state; the glass is drawn brighter than at the rating (level above 1: review
    R-S4d V1); a cold point's lives are «over a million minutes»."""
    pl = B.PowerLine("direct", 0.0, 6.0)
    sm = pl.summary()
    assert sm["life_s"] == pl.filament.life_bound(pl.T_lamp[:-1]) and sm["life_rated_s"] == pl.filament.life_at_rating()
    hi = B.ripple_closed_form("direct", 0.0, 6.0, T_op=B.LAMP_T_SENS[0])
    assert sm["life_ends"][B.LAMP_T_SENS[0]]["s"] == hi["life_s"] and sm["life_ends"][B.LAMP_T_SENS[1]] == {"melts": True}
    msgs = _point(LINE, tr="direct", rl="0.0", us="6.0")
    head = next(m for m, _b in msgs if m.get("type") == "header")["bench"]["life"]
    assert head["lo_melts"] and head["hi_s"] == pytest.approx(hi["life_s"], rel=1e-3) and head["demo_s"] == B.LIFE_DEMO_S
    fr = _frames(LINE, tr="direct", rl="0.0", us="6.0")
    m = fr[-1]["meas"]
    assert m["life_hi_min"] == pytest.approx(hi["life_s"] / 60.0, rel=1e-3) and "life_lo_min" not in m
    assert m["life_ratio"] == pytest.approx(sm["life_s"] / sm["life_rated_s"], rel=1e-3)
    assert max(f["lamps"]["LP1"]["level"] for f in fr) > 1.0
    cold = _frames(LINE, tr="direct", rl="100.0", us="6.0")[-1]
    assert "life_lo_min" not in cold["meas"] and cold["meas_note"]["life_lo_min"]


# --- the direct line (no iron: computed by default) ---------------------------------------------------------------
@pytest.mark.parametrize("rl,us", [(r, u) for r in R_ALL for u in U_ALL if (r, u) != ("0.0", "8.0")])
def test_the_direct_line_against_its_closed_form(rl, us):
    """The run against the nodal closed form with the quasi-static lamp: the lamp's voltage within ``LINE_CF_TOL`` (the
    run's filament ripples at 100 Hz, which the closed form leaves out); the line's loss from the ledger equals
    I²·2(R + 2 r_100cm) of the run's own rms current (the scope's one ground lead closes no loop); the supply's power is
    what the leads, the line, the lamp and the probe take."""
    m = _end("direct", rl, us)
    c = _checks("direct", rl, us)
    cf = B.line_closed_form("direct", float(rl), float(us), "network")
    assert abs(m["U_lamp"] / cf["U"] - 1) <= B.LINE_CF_TOL, (rl, us, m["U_lamp"], cf["U"])
    assert c["lamp_closed"]["ok"] and c["steady"]["ok"] and c["closure"]["ok"]
    assert c["lamp_ripple"]["ok"] and c["lamp_T_ripple"]["ok"] and c["lamp_Tmax_ripple"]["ok"]
    assert c["lamp_life"]["ok"] and c["lamp_life_law"].get("info")
    note = _frames(LINE, tr="direct", rl=rl, us=us)[-1].get("meas_note", {}).get("life_lo_min")
    lo = m.get("life_lo_min")
    short = (lo is None and "melts" in str(note)) or (lo is not None and lo * 60 < B.LIFE_DEMO_S)
    assert short == (("direct", rl, us) in SHORT_LIFE), (rl, us, lo, note)
    R = 2 * (float(rl) + 2 * B.ld_lead(1.0))
    assert abs(m["P_line"] / (m["I_line"] ** 2 * R) - 1) < 1e-4, (m["P_line"], m["I_line"])
    assert m["P_supply"] >= m["P_line"] + m["P_lamps"]
    assert (m["P_supply"] - m["P_line"] - m["P_lamps"]) / m["P_supply"] < 0.02


@pytest.mark.parametrize("rl,us", [("100.0", "6.0"), ("47.0", "6.0"), ("100.0", "8.0")])
def test_the_coolest_filaments_are_steady(rl, us):
    """Review R-S4c N1: the slowest filaments at their steady temperature: the run's mean against the filament's own
    periodic state by SciPy (``ripple_closed_form``: the network's Thevenin equivalent driving the filament's
    equations) within 2·10⁻⁵, and the check's distance within ``TOL_LAMP``."""
    m = _end("direct", rl, us)
    c = _checks("direct", rl, us)
    cf = B.ripple_closed_form("direct", float(rl), float(us))
    assert abs(m["T_lamp"] / cf["T"] - 1) < 2e-5, (rl, us, m["T_lamp"], cf["T"])
    assert c["steady"]["ok"] and c["steady"]["value"] <= B.TOL_LAMP


def test_lds_first_observation_the_direct_line_glows_dimly():
    """LD: «If the lamp is connected to a “long line” without “high-voltage transformation”, it only glows dimly.» At
    8 V with 47 Ω in each conductor the 2.5 V lamp gets about 1.3 V, under 40 % of its rated power; the line takes
    five times what the lamp gets."""
    m = _end("direct", "47.0", "8.0")
    assert 1.2 < m["U_lamp"] < 1.5 and m["P_rated"] < 0.45 and m["P_line"] > 4 * m["P_lamps"], m


# --- through the transformers --------------------------------------------------------------------------------------
@pytest.mark.parametrize("tr", ("x4", "x8"))
@pytest.mark.parametrize("rl", R_ALL)
@pytest.mark.parametrize("us", U_ALL)
def test_the_transformed_line_against_three_closed_forms(tr, rl, us):
    """The ideal transformers' closed form promises more than the bench gives; the windings' resistance and leakage
    take part of the difference, the cores' magnetising current (through the leakage reactance) the rest. The closed
    form with the magnetising branches at the filament's steady mean is within 3 % (the over-driven 0.25 W filament
    ripples by up to ±240 K at 100 Hz); with the filament's ripple integrated by SciPy (``ripple_closed_form``) within
    0.3 % — that one a check of every point (``LINE_RIPPLE_TOL``: 0.3 %), so the record job asserts it (reviews R-S4c
    T1, R-S4d T2)."""
    _xfmr()
    # exactly the set-ups in ``BURNS`` are refused (in the atlas, or by the run); the rest are shown
    assert _refused(tr, rl, us) == ((tr, rl, us) in BURNS), (tr, rl, us)
    if (tr, rl, us) in BURNS:
        assert B.ripple_closed_form(tr, float(rl), float(us))["burns"]
        return
    m = _end(tr, rl, us)
    c = _checks(tr, rl, us)
    u = m["U_lamp"]
    ideal, series, mag, rip = (c[f"lamp_{k}"]["ref"] for k in ("ideal", "series", "magnetising", "ripple"))
    assert ideal > series and ideal > u, (tr, rl, us, ideal, series, u)
    assert abs(u / rip - 1) < 3e-3, (tr, rl, us, u, rip)          # measured ≤ 0.16 % on the dev builds
    assert abs(u / mag - 1) < 0.03, (tr, rl, us, u, mag)          # the ripple left out: up to 1.9 %
    assert c["lamp_ripple"]["ok"] and not c["lamp_ripple"].get("info")
    assert c["lamp_T_ripple"]["ok"] and c["lamp_Tmax_ripple"]["ok"], (c["lamp_T_ripple"], c["lamp_Tmax_ripple"])
    assert c["lamp_life"]["ok"] and c["lamp_life_law"].get("info"), c["lamp_life"]
    lo = m.get("life_lo_min")
    assert ((lo is None) or lo * 60 < B.LIFE_DEMO_S) == ((tr, rl, us) in SHORT_LIFE), (tr, rl, us, lo)
    assert c["steady"]["ok"] and c["closure"]["ok"] and c["energy"]["ok"] and c["tellegen"]["ok"]


def test_lds_second_and_third_observations():
    """LD: «The lamp glows brightly» through 250 : 1000 at 8 V; «Even at just 6 V, the lamp glows just as brightly as
    before at 8 V» through 125 : 1000; «Note: At 8 V, the lamp may burn out». With LD's 47 Ω in each conductor: through
    1:4 at 8 V the lamp gets about four times the direct line's voltage, well above its rating (the check
    «lamp_rating»); through 1:8 at 6 V within 15 % of that voltage; through 1:8 at 8 V the run's filament reaches
    tungsten's melting point (its steady mean by the closed form about 3570 K, the 100 Hz ripple on top): the point is
    refused with that reason, by the second method before any run (``ripple_closed_form``; the run's own burn-out event
    a second guard)."""
    with pytest.raises(B.LampBurnsOut) as burn:
        B.PowerLine("x8", 47.0, 8.0)
    assert burn.value.by == "ripple" and 0 < burn.value.ripple["t_melt"] < 0.1, vars(burn.value)
    _xfmr()
    d, x4, x86 = (_end(*k) for k in (("direct", "47.0", "8.0"), ("x4", "47.0", "8.0"), ("x8", "47.0", "6.0")))
    assert x4["U_lamp"] > 3 * d["U_lamp"] and x4["P_rated"] > 2, (d, x4)
    assert "lamp_rating" in _checks("x4", "47.0", "8.0")
    assert abs(x86["U_lamp"] / x4["U_lamp"] - 1) < 0.15, (x86, x4)
    assert B.line_closed_form("x8", 47, 8.0, "magnetising")["T"] > 3400
    built = _built(LINE)
    if built is not None:
        i = next(j for j, g in enumerate(_grid(SPECS[LINE])) if g == {"tr": "x8", "rl": "47.0", "us": "8.0"})
        assert built[i] is None
    else:
        with pytest.raises(PointRefused):
            _run(LINE, {"tr": "x8", "rl": "47.0", "us": "8.0"})


# --- a point is a pure function of its inputs (step W46c) -------------------------------------------------------------
_FINGERPRINT = """
import hashlib, sys
from s46_oscillating_circuit.engine import bench as B
def fingerprint(tr, R, U):
    try:
        pl = B.PowerLine(tr, R, U)
    except B.LampBurnsOut as e:
        nums = sorted((k, repr(v)) for k, v in e.closed.items() if isinstance(v, float))
        return ("refused", e.by, repr(nums), repr((e.ripple or {}).get("t_melt")))
    return ("shown", hashlib.sha256(pl.X.tobytes()).hexdigest(), repr(pl.summary()["U_lamp"]), repr(pl.info["tight"]))
"""


def _fingerprint_fn():
    ns: dict = {}
    exec(_FINGERPRINT, ns)  # noqa: S102  (the same code in this process and in a fresh one)
    return ns["fingerprint"]


def test_a_point_does_not_depend_on_what_ran_before_it():
    """A shown point (directly, 47 Ω, 6 V: its every state at every sample) and the refusal of LD's set-up through 1 : 8
    at 8 V (its guard and its numbers) are the same whatever ran before them in the process, and the same in a fresh
    process: no state is carried from point to point (a filament, the solver's start, a cache). The benches are made
    directly (``bench.PowerLine``), not through the world's cache of benches."""
    fp = _fingerprint_fn()
    shown, burn = fp("direct", 47.0, 6.0), fp("x8", 47.0, 8.0)
    assert shown[0] == "shown" and burn[:2] == ("refused", "ripple"), (shown, burn)
    for other in (("direct", 100.0, 8.0), ("direct", 0.0, 8.0), ("direct", 10.0, 6.0)):
        fp(*other)
    assert fp("x8", 47.0, 8.0) == burn and fp("direct", 47.0, 6.0) == shown
    code = _FINGERPRINT + "print(repr(fingerprint('x8', 47.0, 8.0)))\nprint(repr(fingerprint('direct', 47.0, 6.0)))\n"
    env = os.environ.copy()  # the fresh process gets this one's import path (conftest.py builds it, PYTHONPATH may not)
    env["PYTHONPATH"] = os.pathsep.join(p for p in sys.path if p)
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env)
    assert out.returncode == 0, out.stderr[-4000:]
    assert out.stdout.split("\n")[:2] == [repr(burn), repr(shown)], (out.stdout, out.stderr[-2000:])
