# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""u34's EX2b screens (design ``lfphys/sources/explore_EX2b_2026-11-27_design.md`` §4.5, §5.5, with the engine steps'
corrections E34K and E34R): Explore «Spinning hole» against the design's table; Lab «Frame dragging» and «The
inspiral»: every way of the bench on the built points (the readings rounded by the instruments, the formula columns by
``lfviz.expr``, the fit by ``lfphys.tools.stats.linear_fit``) with its outcome, the laws' references against independent
computations; Explore «Inspiral» against the engine step's grid; the refusals of a spin or a mass ratio where they do
not apply; the inspiral's windowed trail. Everything here is deterministic (no random numbers): one seed is the bench.
(Every point of every atlas building with its checks ✓ and stopping by its rule: test_u34_screens.py.)"""

from __future__ import annotations

import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest
from lfviz import expr, headless, registry
from lfviz.errors import Refusal

from lfphys.core.gravity import kerr, kerr_orbits
from lfphys.theories.approx import inspiral
from lfphys.tools.stats import linear_fit

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "site"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests"))
import atlas as AT  # noqa: E402
from harness import Harness  # noqa: E402

W = "u34_orbits"
VIZ = registry.load(W)
SCREENS = {s["id"]: s for s in VIZ["screens"]}
ATLASES = {a["id"]: a for a in registry.atlases_of(VIZ)}
LAB = SCREENS["lab"]
INS, STEPS = LAB["instruments"], {s["id"]: s for s in LAB["steps"]}
SPIN_DIR = {v: (a, d) for v, a, d in zip(SCREENS["kerr"]["controls"][0]["values"],
                                        SCREENS["kerr"]["controls"][0]["sets"]["spin"],
                                        SCREENS["kerr"]["controls"][0]["sets"]["direction"])}


@lru_cache(None)
def _point(aid: str, values: tuple):
    msgs, oc = AT.run_point(W, ATLASES[aid], dict(values), log=lambda *a: None)
    return msgs, oc


def _run(aid, **values):
    """The point's messages, its frames and its header."""
    msgs, _oc = _point(aid, tuple(sorted(values.items())))
    return msgs, [m for m, _b in msgs if m["type"] == "frame"], next(m for m, _b in msgs if m["type"] == "header")


def _grid(aid):
    return [dict(zip([c["param"] for c in ATLASES[aid]["controls"]], combo))
            for combo in AT.grid(ATLASES[aid]["controls"])]


# --- Explore «Spinning hole» (design §4.5) ----------------------------------------------------------------------------
# the design's table: (spin and direction, r0) at speed 1.1 -> advance per radial period (°), apoapsis (M), T_r (GM/c³)
DESIGN_BOUND = {
    ("a0", 7): (182.6, 24.5, 521), ("a0", 10): (120.4, 22.0, 515), ("a0", 15): (73.2, 27.5, 730),
    ("a05p", 5): (218.3, 17.5, 333), ("a05p", 7): (147.7, 15.8, 329), ("a05p", 10): (96.8, 19.0, 435),
    ("a05p", 15): (61.2, 26.1, 680), ("a05r", 7): (200.3, 64.9, 1564), ("a05r", 10): (143.4, 27.3, 652),
    ("a05r", 15): (86.3, 29.5, 795), ("a09p", 3): (323.7, 8.4, 151), ("a09p", 5): (169.3, 10.2, 194),
    ("a09p", 7): (115.8, 13.1, 265), ("a09p", 10): (79.2, 17.5, 393), ("a09p", 15): (52.4, 25.2, 649),
    ("a09r", 10): (159.0, 34.9, 850), ("a09r", 15): (97.3, 31.6, 862), ("a099p", 3): (292.8, 6.3, 117),
    ("a099p", 5): (156.6, 9.5, 180), ("a099p", 7): (108.9, 12.6, 255), ("a099p", 10): (75.6, 17.3, 386),
    ("a099p", 15): (50.5, 25.0, 643), ("a099r", 10): (162.0, 37.3, 914), ("a099r", 15): (99.8, 32.1, 880)}
ESCAPES = {("a0", 5), ("a05p", 3), ("a05r", 5), ("a09r", 5), ("a09r", 7), ("a099r", 5), ("a099r", 7)}
NO_CIRCLE = {"a0", "a05r", "a09r", "a099r"}  # r0 = 3 M lies inside (a = 0: on) the photon orbit of that direction


def _seg(aid, **v):
    msgs, _F, _h = _run(aid, **v)
    return next(m for m, _b in msgs if m["type"] == "segment")


def test_the_spinning_hole_s_grid_is_the_design_s_table():
    refused = set()
    for v in _grid("kerr"):
        sd, r0, k = v["spin_dir"], v["r0"], v["speed"]
        if r0 == 3.0 and sd in NO_CIRCLE:
            with pytest.raises(headless.PointRefused):
                _point("kerr", tuple(sorted(v.items())))
            refused.add((sd, r0, k))
            continue
        seg = _seg("kerr", **v)
        a, d = SPIN_DIR[sd]
        isco = kerr.isco(a, d == "prograde")
        if k == 1.0:  # the circles: stable outside this direction's ISCO, unstable inside it (EX2b E34K: some with E > 1)
            assert seg["kind"] == "circular", v
            if a > 0:
                assert seg["stable"] == (r0 > isco), v
            continue
        if (sd, int(r0)) in ESCAPES:
            assert seg["kind"] == "escape", v
            continue
        adv, ra, T = DESIGN_BOUND[(sd, int(r0))]
        assert seg["kind"] == "bound", v
        assert round(math.degrees(seg["adv_exact"]), 1) == adv and round(seg["r_apo"], 1) == ra, v
        assert round(seg["period_t_ref"] / _run("kerr", **v)[2]["units"]["T_s"]) == T, v
    assert len(refused) == 8
    # E34K's correction of the design (§4.5's «escape (inside r_mb)» at speed 1.0): unstable circles with E > 1
    for sd in ("a09r", "a099r"):
        seg = _seg("kerr", spin_dir=sd, r0=5.0, speed=1.0)
        assert seg["kind"] == "circular" and not seg["stable"] and seg["e"] > 1.0


def test_the_spinning_hole_s_readouts_and_their_references():
    """The advance per orbit and the radial period against KerrOrbit's closed forms (Schwarzschild's elliptic integral
    and quadrature at a = 0); the ISCO of the launch's direction; the launch's ring-frame speed (at a = 0 the static
    observer's: Schwarzschild's √(M/(r − 2M)))."""
    seen = set()
    for v in _grid("kerr"):
        if v["r0"] == 3.0 and v["spin_dir"] in NO_CIRCLE:
            continue
        _msgs, F, _h = _run("kerr", **v)
        m = F[-1]["meas"]
        a, d = SPIN_DIR[v["spin_dir"]]
        pro = d == "prograde"
        assert m["isco_this"] == pytest.approx(kerr.isco(a, pro), rel=1e-15)
        vc = abs(kerr_orbits.circular_ring_speed(a, v["r0"], pro)) if a > 0 else math.sqrt(1.0 / (v["r0"] - 2.0))
        assert m["v_ring_launch"] == pytest.approx(v["speed"] * vc, rel=1e-12)
        for x, ref, tol in (("adv_deg", "adv_ref_deg", 1e-8), ("T_r", "T_r_ref", 1e-9)):
            if m[x] is not None:
                assert abs(m[x] - m[ref]) <= tol * abs(m[ref]), (v, x, m[x], m[ref])
                seen.add(x)
    assert seen == {"adv_deg", "T_r"}


def test_the_spin_drags_the_periapsis_with_it():
    """Frame dragging on Explore's own points: at each r₀ with a bound orbit, the advance with the spin is smaller and
    against it larger than at a = 0, more so for a larger spin (design §4.1)."""
    for r0 in (10.0, 15.0):
        adv = {sd: math.degrees(_seg("kerr", spin_dir=sd, r0=r0, speed=1.1)["adv_exact"])
               for sd in ("a0", "a05p", "a05r", "a09p", "a09r", "a099p", "a099r")}
        assert adv["a099p"] < adv["a09p"] < adv["a05p"] < adv["a0"] < adv["a05r"] < adv["a09r"] < adv["a099r"]


def test_the_twin_at_zero_spin_is_the_mirror_image_and_with_spin_it_is_not():
    """The twin (the same launch the other way round, EX2b §4.5): at a = 0 its periapses turn exactly as the body's
    (the mirror image); at a = 0.9 the retrograde twin's turn is larger."""
    _m, F, _h = _run("kerr", spin_dir="a0", r0=10.0, speed=1.1)
    m = F[-1]["meas"]
    assert m["twin_peri_shift"] == pytest.approx(m["peri_shift"], abs=1e-9) and m["twin_r_apo"] == pytest.approx(m["r_apo"])
    _m, F, _h = _run("kerr", spin_dir="a09p", r0=15.0, speed=1.1)
    m = F[-1]["meas"]
    assert m["twin_r_peri"] == pytest.approx(15.0, rel=1e-9)
    t = _seg("kerr", spin_dir="a09r", r0=15.0, speed=1.1)
    assert m["twin_r_apo"] == pytest.approx(t["r_apo"], rel=1e-9)


def test_a_retrograde_body_inside_the_reversal_radius_is_dragged_round():
    """Inside r = 2M + 2aE/|L| a retrograde body's angle turns with the spin (E34K's event «reverse»): a plunge against
    the spin of a = 0.99 from 7 M at 0.9 of its circular speed."""
    h = Harness(W, "default", {"spin": 0.99, "direction": "retrograde", "r0": 7.0, "speed": 0.9, "ghost": False})
    h.run_to(50 * h.sim.track.dyn * h.sim.T_s)
    ev = [m for m in h.of("event") if m["kind"] == "reverse"]
    assert ev and h.sim.track.end_event["kind"] == "horizon"
    L, E = h.sim.track.l, h.sim.track.e
    assert L < 0
    c = {x["id"].split(".")[1]: x for x in h.checks().values()}
    assert abs(c["fall_tau"]["rel"]) <= 1e-9 and c["outcome"]["ok"]
    r_rev = 2.0 + 2.0 * 0.99 * E / abs(L)
    assert any(abs(float(m["text"].args["r"]) - r_rev) <= 1e-9 * r_rev for m in ev)


# --- Lab «Frame dragging» (design §4.5; the ways on the built points) ------------------------------------------------
def _read(i, v):
    if i["kind"] == "counter":
        return (int(round(v)), float(i["error"]))
    d = i["division"]
    return (math.floor(v / d + 0.5) * d, i["error"] if i.get("error") is not None else d / 2)


def _row(step, values):
    """One row of the table as the lab writes it at the point's end: the instruments rounded by their divisions, the
    formula columns by the lab's grammar with the errors propagated."""
    _m, F, hdr = _run(f"lab.{step}", **values)
    f = F[-1]
    st = STEPS[step]
    rd = {}
    for iid in st["instruments"]:
        src = INS[iid]["reads"]
        v = hdr["params"][src[8:]] if src.startswith("control:") else f["meas"][src]
        assert v is not None, (step, values, iid)  # every instrument reads on every point
        rd[iid] = _read(INS[iid], v)
    cols = {}
    for c in st["columns"]:
        if "from" in c:
            cols[c["id"]] = rd[c["from"]]
        else:
            try:
                cols[c["id"]] = tuple(expr.evaluate(c["expr"], {k: v for k, v in cols.items() if v is not None})[:2])
            except expr.Undefined:
                cols[c["id"]] = None
    return cols


def _fit(rows, x, y, model):
    pts = [(r[x], r[y]) for r in rows if r.get(x) and r.get(y)]
    return linear_fit([p[0][0] for p in pts], [p[1][0] for p in pts], [p[0][1] for p in pts], [p[1][1] for p in pts],
                      model)


R3 = STEPS["dragging"]["controls"][0]["values"]
R4 = STEPS["inspiral"]["controls"][0]["values"]


def _part3(a, rmin=0.0):
    return [_row("dragging", {"spin": a, "r0": r}) for r in R3 if r >= rmin]


def test_the_ten_orbit_turns_are_the_design_s():
    """The fine scales after ten orbits of each body (E34K reproduced the design's u34_kerr_bench with the stream)."""
    want = {20.0: (393.49, 670.58, 521.55), 100.0: (82.10, 102.62, 92.03), 300.0: (28.18, 32.00, 30.06),
            1000.0: (8.65, 9.27, 8.95)}
    for r0, (pro, retro, zero) in want.items():
        r9, r0row = _row("dragging", {"spin": 0.9, "r0": r0}), _row("dragging", {"spin": 0.0, "r0": r0})
        assert r9["sp"][0] == pytest.approx(pro, abs=1e-9) and r9["sr"][0] == pytest.approx(retro, abs=1e-9)
        assert r0row["sp"][0] == pytest.approx(zero, abs=1e-9) == r0row["sr"][0]


def test_ways_K1_to_K6_frame_dragging():
    weak, strong = _part3(0.9, 300.0), _part3(0.9)
    k1 = _fit(weak, "x", "y1", "line")  # K1: the difference times p̄^{3/2} against M/p̄: 16πa
    assert k1["params"][0] == pytest.approx(45.17, abs=0.01) and k1["sigma"][0] == pytest.approx(0.335, abs=0.005)
    assert abs(k1["params"][0] - 16 * math.pi * 0.9) < k1["sigma"][0] and k1["chi2_dof"] < 0.1
    assert k1["params"][1] == pytest.approx(405, abs=2) and k1["sigma"][1] == pytest.approx(138, abs=2)
    k2 = _fit(weak, "x3", "D", "line0")  # K2: the next order is visible at this precision
    assert k2["params"][0] == pytest.approx(46.13, abs=0.01) and k2["chi2_dof"] == pytest.approx(2.91, abs=0.02)
    assert (k2["params"][0] - 16 * math.pi * 0.9) / k2["sigma"][0] > 5
    k3 = _fit(weak, "x", "y2", "line")  # K3: the mean: Schwarzschild's 6π
    assert k3["params"][0] == pytest.approx(18.854, abs=0.002) and abs(k3["params"][0] - 6 * math.pi) < k3["sigma"][0]
    k4 = _fit(weak, "xp", "dpro", "line0")  # K4: the prograde orbit alone taken for 6π: wrong
    assert k4["params"][0] == pytest.approx(18.15, abs=0.01) and k4["chi2_dof"] > 50
    assert (6 * math.pi - k4["params"][0]) / k4["sigma"][0] > 9
    k5 = _fit(strong, "x", "y1", "line")  # K5: from 20 M, with the 1 M radius scales (the design's χ² needs exact p)
    assert k5["params"][0] == pytest.approx(45.12, abs=0.01) and k5["chi2_dof"] == pytest.approx(0.50, abs=0.02)
    k5b = _fit(strong, "x3", "D", "line0")  # the same data as K2 from 20 M: the leading term alone fails there
    assert k5b["params"][0] == pytest.approx(46.89, abs=0.02) and k5b["chi2_dof"] == pytest.approx(98.5, abs=0.5)
    zero = _part3(0.0)  # K6: no spin, no dragging
    assert all(r["D"][0] == 0.0 for r in zero)


def test_the_frame_dragging_laws_against_the_epicyclic_frequencies():
    """16πa and 6π (lab_reference) against the engine's exact circular orbits: the difference of the two directions'
    epicyclic advances times p^{3/2} and their mean times p, at r = 10³ and 2·10³ M (KerrOrbit's frequencies; farther
    out their closed form loses digits, E34K), extrapolated linearly in M/p to M/p = 0."""
    ref = {k: AT.reference(VIZ, ATLASES["lab.dragging"], headless.resolve(VIZ, "default",
                                                                           ATLASES["lab.dragging"]["fixed"]), k)
           for k in ("drag", "drag_slope", "mean")}
    a = 0.9
    d, m = {}, {}
    for r in (1e3, 2e3):
        adv = {pro: kerr_orbits.equatorial_launch(a, r, 0.0, kerr_orbits.circular_ring_speed(a, r, pro))["advance"]
               for pro in (True, False)}
        d[r], m[r] = (adv[False] - adv[True]) * r ** 1.5, 0.5 * (adv[False] + adv[True]) * r
    lim = lambda f: 2 * f[2e3] - f[1e3]  # noqa: E731 - linear in 1/r through 1/1000 and 1/2000, at 0
    assert lim(d) == pytest.approx(ref["drag"]["value"], rel=2e-3)
    assert ref["drag"]["value"] == ref["drag_slope"]["value"] == pytest.approx(16 * math.pi * 0.9, rel=1e-15)
    assert lim(m) == pytest.approx(ref["mean"]["value"], rel=2e-3)


# --- Lab «The inspiral» (design §5.5) ---------------------------------------------------------------------------------
def _part4(q, rmin=0.0):
    return [_row("inspiral", {"q": q, "r0": r}) for r in R4 if r >= rmin]


def test_ways_I1_to_I6_the_inspiral():
    pet = -192 * math.pi / 5
    i1 = _fit(_part4(0.01, 50.0), "x", "Pd", "line0")  # I1: Peters's law from 50 M, the GR energy's 1 + 3/(2p) seen
    assert i1["params"][0] == pytest.approx(-1.2439, abs=2e-4) and i1["sigma"][0] == pytest.approx(0.0077, abs=2e-4)
    assert i1["params"][0] / (pet * 0.01) == pytest.approx(1.031, abs=5e-4) and i1["chi2_dof"] == pytest.approx(244, abs=1)
    i2 = _fit(_part4(0.01, 50.0), "z", "y", "line")  # I2: the weak-field limit
    assert i2["params"][0] / (pet * 0.01) == pytest.approx(0.9985, abs=5e-4)
    assert abs(i2["params"][0] - pet * 0.01) < i2["sigma"][0]
    assert i2["params"][1] / (pet * 0.01) == pytest.approx(1.88, abs=0.01)  # 3/2 plus the next term over 50–200 M
    i3 = _fit(_part4(0.01), "x", "Pd", "line0")  # I3: the strong field
    assert i3["params"][0] / (pet * 0.01) == pytest.approx(1.100, abs=5e-4) and i3["chi2_dof"] > 1.5e4
    i4 = _fit(_part4(0.001, 50.0), "x", "Pd", "line0")  # I4: ten times smaller
    assert i4["params"][0] / (pet * 0.001) == pytest.approx(1.030, abs=5e-4) and i4["chi2_dof"] == pytest.approx(2.96, abs=0.01)
    assert all(r["Pd"][0] == 0.0 for r in _part4(0.0))  # I5: a test body does not radiate
    r6 = _row("inspiral", {"q": 0.001, "r0": 100.0})  # I6: the coarse turn clock
    assert (r6["P1c"][0], r6["Pnc"][0]) == pytest.approx((6283.2, 6283.1))
    assert 0.0 < r6["P1"][0] - r6["Pn"][0] < 0.1


def test_the_inspiral_laws_against_the_exact_circular_rate():
    """−(192π/5)q (lab_reference) against the exact circular rate (inspiral.circular_pdot) far out, and its slope 3/2
    against the rate's expansion in M/p."""
    spec = ATLASES["lab.inspiral"]
    res = headless.resolve(VIZ, "default", spec["fixed"])
    ref = {k: AT.reference(VIZ, spec, res, k)["value"] for k in ("peters", "peters_y", "gr_next")}
    p = 1e8
    assert inspiral.circular_pdot(p, 0.01) * p ** 2.5 == pytest.approx(ref["peters"], rel=1e-7) == ref["peters_y"]
    z = 1e-5
    slope = (inspiral.circular_pdot(1 / z, 0.01) * z ** -2.5 - ref["peters"]) / z
    assert slope == pytest.approx(ref["gr_next"], rel=1e-3)


# --- Explore «Inspiral» (design §5.5 with E34R's corrections) --------------------------------------------------------
# E34R's grid (…/ex2b/e34r/explore_grid.txt): the turns to the end and the osculating p at the transition
E34R_GRID = {(0.001, "c10"): (564, 6.6390), (0.001, "e10"): (1991, 6.8266), (0.001, "c15"): (2730, 6.6390),
             (0.001, "e15"): (6033, 6.7161), (0.001, "c20"): (6706, 6.6390), (0.001, "e20"): (12989, 6.6826),
             (0.01, "c10"): (58, 7.7132), (0.01, "e10"): (199, 7.8419), (0.01, "c15"): (275, 7.7132),
             (0.01, "e15"): (604, 7.7691), (0.01, "c20"): (672, 7.7132), (0.01, "e20"): (1300, 7.7458),
             (0.03, "c10"): (20, 8.7801), (0.03, "e10"): (67, 8.8889), (0.03, "c15"): (92, 8.7801),
             (0.03, "e15"): (203, 8.8282), (0.03, "c20"): (225, 8.7801), (0.03, "e20"): (434, 8.8084)}


def test_the_inspiral_grid_is_the_engine_step_s():
    """Every point spirals in to the horizon; its turns and the osculating p where the adiabatic stage ends are E34R's
    (the eccentric starts at 1.1 × circular are (p, e) = (13.75, 0.375), (19.42, 0.295), (25.33, 0.267): the design's
    §5.5 numbers came from §5.2's starts; at the transition e is 0.04–0.20)."""
    for v in _grid("inspiral"):
        msgs, F, _h = _run("inspiral", **v)
        seg = next(m for m, _b in msgs if m["type"] == "segment")
        assert seg["kind"] == "inspiral" and F[-1]["status"] == "horizon", v
        laps, p_tr = E34R_GRID[(v["q"], v["start"])]
        tr = next(m for m, _b in msgs if m["type"] == "event" and m["kind"] == "transition")
        assert F[-1]["meas"]["n_lap"] == laps, v
        assert round(float(tr["text"].args["p"]), 4) == p_tr, v
        assert 135 <= len(F) <= 175, (v, len(F))  # «the whole inspiral in 25 played seconds» at 6 frames per second
        if v["start"].startswith("e"):
            p0, e0 = seg["elements"]["p"], seg["elements"]["ecc"]
            assert (round(p0, 2), round(e0, 3)) in {(13.75, 0.375), (19.42, 0.295), (25.33, 0.267)}
        sep = F[-1]["meas"]["t_separatrix"]
        assert sep is not None and 0 < sep < F[-1]["t"] / _h["units"]["T_s"]
    # q = 3·10⁻² from 10 M is not adiabatic throughout (E34R): ε_sep = 0.044 at the start, the transition at p = 8.78
    msgs, _F, _h = _run("inspiral", q=0.03, start="c10")
    eps = next(m for m, _b in msgs if m["type"] == "check" and m["id"].endswith(".eps0"))
    assert eps["value"] == pytest.approx(0.0442, abs=1e-4) and eps["info"]


def test_the_drawer_states_the_flux_s_next_orders_at_every_inspiral_point():
    """The leading-order flux against the 3.5PN test-mass flux at the start's p (EX2b §5.1): an info row at every
    point, 0.958 at p = 10, 0.936 at 20 (E34R's pn_flux_ratio); the transition's energy balance as an info row."""
    msgs, _F, _h = _run("inspiral", q=0.01, start="c10")
    pn = next(m for m, _b in msgs if m["type"] == "check" and m["id"].endswith(".pn"))
    assert pn["info"] and pn["value"] == pytest.approx(0.958, abs=5e-4)
    msgs, _F, _h = _run("inspiral", q=0.01, start="c20")
    pn = next(m for m, _b in msgs if m["type"] == "check" and m["id"].endswith(".pn"))
    assert pn["value"] == pytest.approx(0.936, abs=5e-4)
    for v in _grid("inspiral"):
        msgs, _F, _h = _run("inspiral", **v)
        ids = {m["id"].split(".")[1] for m, _b in msgs if m["type"] == "check" and m.get("info")}
        assert {"pn", "eps0", "ebal"} <= ids, v


def test_an_inspiral_s_trail_is_its_last_two_turns_in_time_order():
    """The windowed trail (EX2b §5.5): each frame brings at most the newest two turns (32 samples per turn: t, x, y), the
    trail's samples stay in time order across the messages, and their span is two turns."""
    msgs, F, hdr = _run("inspiral", q=0.001, start="c20")
    tr = [(m, b) for m, b in msgs if m["type"] == "trail"]
    assert len(tr) <= len(F) + 1
    last = -math.inf
    for k, (m, b) in enumerate(tr):
        t = np.asarray(b["t"])
        assert t[0] > last and np.all(np.diff(t) > 0)
        last = float(t[-1])
        assert m["win"] > 0 and set(b) == {"t", "x", "y"}
        if k < len(tr) - 4:  # (the transition's and the plunge's last frames: denser samples near the horizon)
            assert m["n"] <= 2 * 32 * 1.05 + 3, (k, m["n"])
    T_s = hdr["units"]["T_s"]
    m0 = tr[5][0]
    assert m0["win"] / T_s == pytest.approx(2 * 2 * math.pi * m0["p"] ** 1.5, rel=0.02)


# --- refusals (EX2b §4.7, §5.6, §12 item 2) ---------------------------------------------------------------------------
@pytest.mark.parametrize("params, words", [
    ({"gravity": "newton", "spin": 0.5}, "frame dragging"),
    ({"gravity": "newton", "q": 0.01}, "gravitational waves"),
    ({"spin": 0.5, "radius_km": 1e3}, "Kerr's solution"),
    ({"q": 0.01, "radius_km": 1e3}, "into a black hole"),
    ({"q": 0.01, "spin": 0.5}, "not modelled"),
])
def test_a_spin_or_a_mass_ratio_where_they_do_not_apply_is_refused_with_its_reason(params, words):
    with pytest.raises(Refusal) as e:
        VIZ["simulation"].check_params({"gravity": "GR", "mass_msun": 10.0, "radius_km": 0.0, **params})
    assert words in str(e.value.text)


def test_an_unbound_radiating_body_is_refused():
    with pytest.raises(Refusal) as e:
        Harness(W, "default", {"q": 0.01, "r0": 20.0, "speed": 1.5})
    assert "bound start" in str(e.value.text)


def test_a_push_is_refused_to_a_radiating_body_and_a_kerr_push_starts_a_new_kerr_segment():
    h = Harness(W, "default", {"q": 0.01, "r0": 20.0, "speed": 1.0})
    h.run_to(100 * h.sim.T_s)
    with pytest.raises(Refusal):
        h.sim.action("boost", {"dv": 0.05})
    h = Harness(W, "default", {"spin": 0.9, "r0": 20.0, "speed": 1.0, "direction": "retrograde"})
    h.run_to(500 * h.sim.T_s)
    h.sim.action("boost", {"dv": 0.05})
    assert h.sim.seg == 1 and h.sim.info["kind"] == "bound" and not h.sim.init["prograde"]
    h.run_to(h.sim.t + 3 * h.sim.info["period_t_ref"])
    assert all(c.get("ok") is not False and (c.get("rel") is None or c.get("info") or abs(c["rel"]) <= max(c["tol"], 1e-12))
               for c in h.checks().values())


def test_the_schwarzschild_screens_launch_as_before():
    """q = 0 and a = 0 are the EX2 world (EX2b: «q = 0 is OrbitStream itself; a = 0 is the static frame»): the same
    track class and the same launch velocity to the last bit."""
    from u34_orbits.engine.body import GRTrack, InspiralTrack, KerrTrack
    h = Harness(W, "default", {"r0": 20.0, "speed": 1.1})
    assert type(h.sim.track) is GRTrack and h.sim.init["v_phi"] == 1.1 * math.sqrt(1.0 / 18.0)
    assert type(Harness(W, "default", {"spin": 0.5}).sim.track) is KerrTrack
    assert type(Harness(W, "default", {"q": 0.001, "speed": 1.0}).sim.track) is InspiralTrack


# --- CI 2026-11-27 (run 46045114207): Lab part 4 at r0 200 M, q 10⁻³ failed its checks on the AVX-512 runner ----------
@pytest.mark.parametrize("j", range(12))
def test_a_slow_inspiral_s_elements_are_checked_in_p_not_in_t_at_ulp_perturbed_starts(j):
    """The circular inspiral's check compared the time at a turn with the quadrature t(p) = ∫dp/|dp/dt|: at the first
    turn from 200 M with q = 10⁻³ the orbit has shrunk by Δp/p = 1.4·10⁻⁷, so p's rounding (10⁻¹⁵ of p) became 7·10⁻⁹
    in t, against a tolerance of 10⁻⁹ — starts perturbed by ulps failed it by up to 3.4 times (W34b's ci_fix). The check
    now compares p with the quadrature solved for p at the same time: within 10⁻¹¹ of p (measured ≤ 4·10⁻¹⁵)."""
    msgs, oc = AT.run_point(W, ATLASES["lab.inspiral"], {"r0": 200.0 * (1 + j * 2.2e-16), "q": 0.001},
                            log=lambda *a: None)
    assert oc.check_counts()["failed"] == 0
    osc = [m for m, _b in msgs if m["type"] == "check" and ".osc_p" in m["id"]]
    assert len(osc) == 5 and all(abs(m["rel"]) < 1e-13 for m in osc)
