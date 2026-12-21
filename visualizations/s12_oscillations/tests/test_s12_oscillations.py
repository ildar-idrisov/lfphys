# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S12's bench (AB4 design §2.2 with the integrator's decision on the forced oscillations; RULES.md §10; review R-S12
processed): the kit's printed and derived values (the thread's mass, the springs' coils from LD's measuring example and
photographs); the worlds against the engine's closed forms and second methods; the stroboscope drawn from the support;
the refusals with the engine's reasons and the bench's times; every way of the bench with its computed outcome, read as
the instruments read it and pinned to the digits the README prints (EN and RU); the Watch captions' numbers.

A way's points are read from a built atlas when ``LFVIZ_S12_ATLAS=<a recordings folder>`` names one (a private build
of ``site/record.py --world s12_oscillations``) with the keys this code expects — the tests named «built» then also
check every point of every atlas (its checks all ✓), the README's ranges over the atlases' points and the recordings'
captions; otherwise the points are computed by the atlas's own runner (``site/atlas.py run_point``), which gives the
same numbers."""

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

from lfphys.core.mechanics import oscillators as O  # noqa: E402
from lfphys.theories.models import drag_cylinder as DC  # noqa: E402
from lfviz import headless, protocol, registry  # noqa: E402
from s12_oscillations import viz as VZ  # noqa: E402
from s12_oscillations.engine import kit  # noqa: E402
from s12_oscillations.engine import worlds as WD  # noqa: E402
from s12_oscillations.engine.worlds import DrivenWorld, PendulumWorld, ResonanceWorld, SpringWorld  # noqa: E402

V = "s12_oscillations"
ATLAS_DIR = os.environ.get("LFVIZ_S12_ATLAS")
SPECS = {s["id"]: s for s in registry.atlases_of(registry.load(V))}
NO_ATLAS = "LFVIZ_S12_ATLAS=<recordings folder of a private build>"
README = {lang: (HERE.parents[1] / f).read_text(encoding="utf-8") for lang, f in (("en", "README.md"),
                                                                                  ("ru", "README.ru.md"))}


def _world(cls, preset, **over):
    p, err = VZ.SCHEMA.resolve(preset, over)
    assert not err, err
    msgs = []
    return cls(p, 1, lambda m, b=None: msgs.append((m, b))), msgs


def _printed(x, fmt, unit=""):
    """A number as the README prints it in English (the minus sign U+2212)."""
    s = format(x, fmt).replace("-", "−")
    return s + unit


def _in_readmes(s):
    """The English form in README.md and the Russian (the decimal comma) in README.ru.md."""
    return s in README["en"] and s.replace(".", ",") in README["ru"]


#: README §5's ranges over the built grid (review R-S12, S-6): Basset's share of the drags' work min (%), max (%), the
#: bound over the drags min, max, the points above 2×; the power balance's worst over Explore «Resonance» (measured on
#: the build, PA3)
README_RANGES = {"history": ["1.5", "108", "0.18", "17.7", 22], "power_worst": 0.061}


# --- the kit ---------------------------------------------------------------------------------------------------------
def test_the_kit_s_printed_and_assumed_values():
    assert kit.bob("steel").mass == pytest.approx(0.06735, abs=5e-6)          # 1 inch at 7850 kg/m³
    assert kit.bob("wood").mass == pytest.approx(0.006006, abs=5e-6)
    assert kit.bob("ld").mass == 0.8 and kit.bob("ld").diameter == 0.060       # LD 346 39 as printed
    assert kit.g_at("moscow") == pytest.approx(9.81571, abs=5e-6)              # the design's WGS 84 values
    assert kit.g_at("nicosia") == pytest.approx(9.79748, abs=5e-6)
    assert {k: (s["k"], s["max"]) for k, s in kit.SPRINGS.items()} == \
        {"352_10": (3.0, 2.0), "352_07": (10.0, 5.0), "352_08": (25.0, 5.0)}
    assert kit.disc("water").added_mass == pytest.approx(8 / 3 * kit.water().rho * 0.025 ** 3, rel=1e-12)
    assert kit.disc("water", 3.0).cd == pytest.approx(3.0 * DC.CD_DISC, rel=1e-15)


def test_the_thread_has_its_own_mass():
    """Review R-S12, S-1: the thread from the pivot to the knot is polyamide (assumed, 1140 kg/m³) 0.3 mm thick, LD's
    ball's steel wire 7850 kg/m³; the engine's suspension carries its mass: the small swing's period shortened by
    the README's 100 ppm (steel) and 1127 ppm (wood) at 1 m (with the thread's own buoyancy and air carried)."""
    for b, rho in (("steel", 1140.0), ("wood", 1140.0), ("ld", 7850.0)):
        P = kit.pendulum(b, 1.0, "moscow")
        assert P.suspension.mass == pytest.approx(rho * math.pi * 0.3e-3 ** 2 / 4 * 1.0, rel=1e-12)
    ppm = {b: 1e6 * (1 - kit.pendulum(b, 1.0, "moscow", drag=False).T0
                     / kit.pendulum(b, 1.0, "moscow", thread_rho=0.0, drag=False).T0) for b in ("steel", "wood")}
    assert (round(ppm["steel"]), round(ppm["wood"])) == (100, 1127)
    # the reviewer's own closed form −(λL³/3, λgL²/2): −101 and −1133 ppm without the thread's buoyancy and added mass
    assert 0.99 < ppm["wood"] / 1132.56 < 1.0


def test_the_springs_coils_from_ld_s_measuring_example_and_photographs():
    """Review R-S12, S-2: 352 07 and 352 08 close-wound, their closed coil from LD's measured unloaded length (P1.2.1.1,
    Table 1: 9.7 and 8.8 cm) less their own stretch hung, their wire from k = Gd⁴/(8D³N); no initial tension (LD's line
    through the origin; the band's top 0.12 and 0.14 N); 352 10 an open coil of 40 turns."""
    for sid in ("352_07", "352_08"):
        c, s = kit.COILS[sid], kit.SPRINGS[sid]
        sp = O.Spring(s["k"], mass=c["mass"])
        assert c["closed_length"] + sp.self_stretch(kit.G_LEAFLET) == pytest.approx(s["hanging"], rel=1e-12)
        assert O.helical_coil(s["k"], s["diameter"], closed_length=c["closed_length"])["mass"] == \
            pytest.approx(c["mass"], rel=1e-12)
        assert c["hooks"] == pytest.approx(s["length"] - c["closed_length"], rel=1e-12)
        assert kit.spring(sid).initial_tension == 0.0 and kit.spring(sid).wound == "close"
    assert kit.INITIAL_TENSION == 0.0
    assert [kit.COILS[s]["tension_band"][1] for s in ("352_07", "352_08")] == [0.12, 0.14]
    c10 = kit.COILS["352_10"]
    assert kit.spring("352_10").wound == "open" and c10["turns"] == 40.0 and c10["hooks"] == 0.0
    # the README's numbers: 27.7 / 20.6 / 12.4 g, closed 8.34 / 8.40 cm, up to 42.6 / 31.4 g, 35–45 turns 10.2–14.8 g
    got = [round(1e3 * kit.COILS[s]["mass"], 1) for s in ("352_07", "352_08", "352_10")]
    assert got == [27.7, 20.6, 12.4]
    assert [round(1e2 * kit.COILS[s]["closed_length"], 2) for s in ("352_07", "352_08")] == [8.34, 8.40]
    assert [round(1e3 * kit.COILS[s]["mass_band"][1], 1) for s in ("352_07", "352_08")] == [42.6, 31.4]
    assert [round(1e3 * x, 1) for x in c10["mass_band"]] == [10.2, 14.8]


def test_the_sweep_resolves_both_peaks():
    for damper, Y in (("air", 5e-5), ("air", 2e-4), ("water", 5e-5), ("water", 1e-2)):
        o = kit.resonance_oscillator(damper)
        pk = kit.hb_peak(o, Y)
        fs = kit.sweep_frequencies(pk)
        assert len(fs) == 41 and all(b > a for a, b in zip(fs, fs[1:]))
        # the README's «spread over 0.6–1.6 × f₀»: the span's ends, to the motor's 0.1 mHz
        assert fs[0] == round(0.6 * pk["f0"], 4) and fs[-1] == round(1.6 * pk["f0"], 4)
        hw = 0.5 * (pk["f_hi"] - pk["f_lo"])
        assert sum(abs(f - pk["f_peak"]) <= hw for f in fs) >= 5, (damper, Y)   # the peak itself is sampled
        # the half-power points are where the harmonic balance's amplitude is 1/√2 of the peak
        for f in (pk["f_lo"], pk["f_hi"]):
            assert kit.hb_amplitude(o, f, Y) == pytest.approx(pk["X_peak"] / math.sqrt(2), rel=1e-9)
        assert pk["Q"] == pytest.approx(pk["f_peak"] / (pk["f_hi"] - pk["f_lo"]), rel=1e-15)


def test_the_release_s_setting_error_spans_both_sides():
    """The protractor's half division: the real angle within ±0.5° of the mark, both signs, the set-up's own draw."""
    p = {"theta0": 5.0, "angle_error_deg": 0.5, "thread_m": 1.0}
    errs = [WD.real_angle({**p, "thread_m": 0.1 * k}, 1) - 5.0 for k in range(1, 201)]
    assert max(errs) <= 0.5 and min(errs) >= -0.5 and max(errs) > 0.4 and min(errs) < -0.4
    assert abs(float(np.mean(errs))) < 0.08
    assert WD.real_angle({**p, "angle_error_deg": 0.0}, 1) == 5.0


# --- the worlds against the engine -------------------------------------------------------------------------------------
def test_the_pendulum_world_s_gate_is_the_engine_s_crossings():
    w, _ = _world(PendulumWorld, "lab_length")
    per = w.S[0].periods("zero")
    n, Tl, Tm = w._gate(0, w.t_end)
    assert n == (len(w.cross[0]) - 1) // 2 and n >= 12
    assert Tl == pytest.approx(per["T"][2 * n - 2], rel=1e-15)           # every second crossing ends a period
    assert Tm == pytest.approx((w.cross[0][2 * n] - w.cross[0][0]) / n, rel=1e-15)
    P = w.P[0]
    assert P.l == pytest.approx(1.0 + 0.0127, rel=1e-12)
    assert abs(Tl / P.period(w.specs[0][1]) - 1.0) < 1e-3                 # the drag changes the period by < 0.1 %


def test_the_spring_world_s_coil_and_gate():
    w, msgs = _world(SpringWorld, "spring")
    o = w.o
    # the coil's static extension: the engine's static profile, at the end the static stretch
    assert float(o.static_profile(1.0)) == pytest.approx(o.static_stretch, rel=1e-12)
    # the ruler reads from the unloaded spring's end: with no initial tension W'/k exactly (LD's line through 0)
    fr, _ = w.frame()
    assert fr["meas"]["x_static"] == pytest.approx(o.W_end / o.spring.k, rel=1e-12)
    # the end's height from the coil's points against the engine's z
    L0 = kit.COILS["352_07"]["free_length"]
    for t in (0.0, 1.234, 7.5):
        w.t = t
        fr, _ = w.frame()
        end = fr["coil"][-1]
        assert -(end - L0 - o.static_stretch) * 1e3 == pytest.approx(fr["z"], abs=6e-3)   # 5-digit rounding, mm
    # the gate's period against the coil's fundamental 2π/ω₁ (the pulled start excites the higher modes a little)
    n, Tl, _ = w._gate(w.t_end)
    # (measured −3.0·10⁻⁴ with the coil's 27.7 g: the heavier coil's higher modes shift the crossings; 0.2 ms, below the
    # gate's 1 ms)
    assert n >= 25 and abs(Tl / o.period - 1.0) < 5e-4
    w.advance(w.t_end)
    checks = {m["id"]: m for m, _b in msgs if m.get("type") == "check"}
    assert {"energy", "fund", "rule", "air", "load", "coil"} <= set(checks)
    # the slotted masses' air loss: the engine's (16/3)·c·X/M
    c = 0.5 * kit.air().rho * DC.CD_DISC * math.pi * kit.SLOTTED_D ** 2 / 4.0
    assert checks["air"]["value"] == pytest.approx(16 / 3 * c * w.pull / o.M, rel=1e-12)


@pytest.mark.parametrize("over,code", [({"spring": "352_10", "mass_g": 250.0}, "oscillator.max_load"),
                                       ({"spring": "352_10", "mass_g": 200.0, "pull_cm": 2.0}, "oscillator.max_load"),
                                       ({"spring": "352_08", "mass_g": 50.0, "pull_cm": 5.0}, "oscillator.coils_closed"),
                                       ({"spring": "352_08", "mass_g": 100.0, "pull_cm": 5.0}, "oscillator.coils_closed")])
def test_the_spring_bench_refuses_with_the_engine_s_reason(over, code):
    with pytest.raises(headless.PointRefused) as e:
        _world(SpringWorld, "spring", **over)
    msg = str(e.value.text if hasattr(e.value, "text") else e.value)
    hint = str(e.value.hint)
    assert ("max. load" in msg) == (code == "oscillator.max_load")
    assert ("closes" in msg) == (code == "oscillator.coils_closed")
    # LD prints «approx. 2 N» for 352 10: the hint says so (review R-S12, N-7)
    assert ("approx." in hint) == (over["spring"] == "352_10")


def test_an_open_coil_is_refused_where_its_tension_falls_to_zero():
    """352 10 is an open coil: pulled far enough it would push on its hooks; the engine's own reason."""
    with pytest.raises(headless.PointRefused) as e:
        _world(SpringWorld, "spring", spring="352_10", mass_g=50.0, pull_cm=20.0)
    assert "falls to zero" in str(e.value.text) and "push" in str(e.value.hint)


@pytest.mark.parametrize("drive,t_close", [(0.5, 94.97), (2.0, 12.0), (5.0, 4.739), (10.0, 2.734)])
def test_the_air_disc_refuses_the_drives_that_close_the_coils(drive, t_close):
    """The integrator's decision on E-OSC's open item 1: a disc in air at 0.5–10 mm would swing the end past the
    coils' closing; the bench refuses with the engine's own message at the bench's time — the motor started at the
    resonance with the mass at rest (review R-S12, N-2) — and says the harmonic balance's peak and the plates' band."""
    with pytest.raises(headless.PointRefused) as e:
        _world(ResonanceWorld, "resonance", damper="air", drive_mm=drive)
    msg, hint = str(e.value.text), str(e.value.hint)
    assert f"closes at t = {t_close:.4g} s" in msg
    assert "the motor started at" in hint and "with the mass at rest" in hint and "flat plates" in hint


def test_the_resonance_s_sharpness_is_the_damping_s():
    """Way 10 (README §1, §2): Q_eff of the same spring with the disc in air at 0.05–0.2 mm and in water at 0.05–10 mm,
    by harmonic balance; the peaks; f₀ in air and with the water's added mass; the air's widths in millihertz."""
    Q, X = {}, {}
    for damper, ys in (("air", (0.05, 0.1, 0.2)), ("water", (0.05, 0.1, 0.2, 0.5, 2.0, 5.0, 10.0))):
        o = kit.resonance_oscillator(damper)
        pks = [kit.hb_peak(o, y * 1e-3) for y in ys]
        Q[damper] = [p["Q"] for p in pks]
        X[damper] = [1e3 * p["X_peak"] for p in pks]
        assert all(a > b for a, b in zip(Q[damper], Q[damper][1:]))
        if damper == "air":
            assert [round(1e3 * (p["f_hi"] - p["f_lo"]), 1) for p in pks] == [2.8, 3.9, 5.5]
    assert [round(q) for q in Q["air"]] == [547, 387, 274]
    assert [round(x, 1) for x in X["air"]] == [34.9, 49.4, 69.8]
    assert round(Q["water"][0]) == 45 and [round(q, 1) for q in Q["water"][-3:]] == [7.1, 4.4, 3.1]
    assert [round(x, 1) for x in X["water"][-3:]] == [17.9, 28.5, 40.6]
    f0 = [float(kit.resonance_oscillator(d).omega[0]) / (2 * math.pi) for d in ("air", "water")]
    assert [round(f, 3) for f in f0] == [1.519, 1.295]
    o = kit.resonance_oscillator("water")
    pk = kit.hb_peak(o, 0.01)
    assert pk["f_peak"] < 0.975 * pk["f0"]                               # the quadratic drag moves the peak down
    for s in ("547", "387", "274", "34.9", "49.4", "69.8", "17.9", "28.5", "40.6", "7.1", "4.4", "3.1", "1.519",
              "1.295"):
        assert _in_readmes(s), s


def test_a_steady_state_frame_against_its_second_method():
    w, msgs = _world(ResonanceWorld, "resonance", damper="water", drive_mm=5.0)
    f = min(w.positions, key=lambda x: abs(x - w.pk["f_peak"]))
    w.advance(f)
    fr, _ = w.frame()
    m = fr["meas"]
    ss = w.ss
    assert m["X"] == pytest.approx(28.5, abs=0.1)
    # the lag shown is the run's own first harmonic's, near the harmonic balance's at the peak
    assert m["lag"] == pytest.approx(math.degrees(ss["lag"]), abs=1e-12)
    assert abs(m["lag"] - math.degrees(w.o.harmonic_balance(2 * math.pi * f, w.Y)["lag"])) < 1.0
    # the power shown is the disc's (the steady state's dissipation, review R-S12 N-1)
    assert m["P"] == pytest.approx(-1e3 * ss["P_drag"], rel=1e-12)
    checks = {mm["id"]: mm for mm, _b in msgs if mm.get("type") == "check"}
    for cid in ("hb", "settled", "power"):
        c = checks[cid]
        assert (c["ok"] if "ok" in c else abs(c["rel"]) <= c["tol"]), (cid, c)
    assert checks["power"]["tol"] == WD.TOL_POWER == 0.1 and checks["power"]["value"] < 1e-3
    assert checks["power"]["value"] == pytest.approx(abs(ss["P_support"] + ss["P_drag"]) / abs(ss["P_drag"]), rel=1e-12)
    # the disc's drag band (review R-S12, S-4): Keulegan & Carpenter's plates within 1.3× of this peak's KC
    b = w.band
    band = DC.plate_drag_ratio(b["kc"] / WD.KC_WINDOW, b["kc"] * WD.KC_WINDOW)
    assert not b["below"] and b["ratio"] == (band["lo"], band["hi"])
    assert [round(x, 1) for x in b["X"]] == [13.3, 14.7] and [round(q, 2) for q in b["Q"]] == [1.93, 2.16]
    assert checks["cd_band"]["info"] and checks["cd_band"]["value"] == band["hi"]


def test_the_stroboscope_draws_the_coil_from_the_support():
    """Review R-S12, E-1: the strobe's depths are below the coil's top in the support's frame (the view adds the
    support's height): the top at 0, the end at L0 + x_static + (y − z) at each of its eight phases — the run's own
    heights of the support and the mass in the same message."""
    w, msgs = _world(ResonanceWorld, "resonance", damper="water", drive_mm=10.0)
    f = min(w.positions, key=lambda x: abs(x - w.pk["f_peak"]))
    w.advance(f)
    cyc = [(m, b) for m, b in msgs if m.get("type") == "cycle"][-1][1]
    rows = np.asarray(cyc["s"], float).reshape(-1, 3)
    prof = np.asarray(cyc["prof"], float).reshape(8, -1)
    ysup = np.asarray(cyc["ysup"], float)
    assert np.all(np.abs(prof[:, 0]) < 1e-12)
    for j in range(8):
        r = rows[64 + 8 * j]                                 # the phase j/8 of the last period
        assert ysup[j] == pytest.approx(r[1], abs=1e-9)
        assert prof[j, -1] == pytest.approx(w.L0 + w.o.static_stretch + (r[1] - r[2]) / 1e3, abs=1e-9)


def test_the_driven_world_builds_up_to_the_harmonic_balance():
    w, _ = _world(DrivenWorld, "driven", f_Hz=1.3, t_end=12.0)
    assert w._swing_now(12.0) == pytest.approx(1e3 * w.hb["X"], rel=2e-3)


def test_the_tank_s_estimates():
    """Review R-S12, S-5: the water unbounded, a tank 60 cm across with 20 cm of water above and below the disc: the
    walls' speed-up 1.4 %, the images ~8·10⁻⁴ of the added mass, the waves' damping below 10⁻² of the drag's."""
    w, _ = _world(ResonanceWorld, "resonance", damper="water", drive_mm=5.0)
    t = w._tank()
    assert round(100 * t["walls"], 1) == 1.4 and 5e-4 < t["image"] < 1e-3 and t["waves"] < 1e-2
    assert (0.025 / 0.3) ** 2 == pytest.approx(1 - (1 + t["walls"]) ** -0.5, rel=1e-12)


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
    """The build's index and the keys this code expects (a key missing from the build fails the test; as r01's)."""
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


def _point(built, aid, values):
    """The messages [(meta, blobs)] of a point: the built atlas's, or computed now by the atlas's runner; None when the
    point is refused."""
    spec = SPECS[aid]
    vals = {**A.defaults(spec), **values}
    if built is not None:
        mf, man, pool = _manifest(built, aid)
        i = A.point_index(spec, vals) if hasattr(A, "point_index") else _index(spec, vals)
        p = man["points"][i]
        if not p or not p[0]:
            return None
        return list(headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool))
    try:
        msgs, _oc = A.run_point(V, spec, vals)
    except headless.PointRefused:
        return None
    return msgs


def _index(spec, vals):
    i = 0
    for c in spec["controls"]:
        k = c["values"].index(vals[c["param"]])
        i = i * len(c["values"]) + k
    return i


def _last(msgs):
    return [m for m, _b in msgs if m.get("type") == "frame"][-1]["meas"]


def _samples(msgs, kind="swing", p=0):
    rows = [np.asarray(b["s"], float).reshape(-1, 2)
            for m, b in msgs if m.get("type") == kind and m.get("p", 0) == p and b and "s" in b]
    s = np.concatenate(rows)
    return s[:, 0], s[:, 1]


def _reading(x, division):
    return division * round(x / division)


def _g_from(L, d_mm, T, to="centre"):
    l = L + {"knot": 0.0, "centre": 0.5, "bottom": 1.0}[to] * d_mm / 1000.0
    return 4 * math.pi ** 2 * l / T ** 2


def test_ways_of_the_period_and_length(built):
    """Ways 0–4 and 7 on part 1's points (steel, 1.0 m of thread to the knot), read as the instruments read: the gate's
    last period (its twelfth: part 1 stops there) to 1 ms, the calipers to 0.1 mm. README §1: way 1 −1.3 %, way 2
    +1.2 %, way 0 −0.08 %, way 3 the period +1.5 % and g −3.0 % (2K(m)/π at the release: +1.69 % and −3.3 %), way 4
    +23 %, way 7 the gate reads the wooden bob's period as the steel bob's (+0.011 % by the run)."""
    g = kit.g_at("moscow")
    assert SPECS["lab.length"]["stop"]["events"] == {"period": 12}
    m5 = _point(built, "lab.length", {"thread_m": 1.0, "bb": "steel", "theta0": 5.0})
    meas = _last(m5)
    assert meas["n_gate"] == 12                                          # README: «until the gate's twelfth period»
    T = _reading(meas["T_gate"], 0.001)
    d = _reading(meas["d_bob"], 0.1)
    out = {to: 100 * (_g_from(1.0, d, T, to) / g - 1.0) for to in ("knot", "centre", "bottom")}
    assert [_printed(out["knot"], "+.1f"), _printed(out["bottom"], "+.1f"), _printed(out["centre"], "+.2f")] == \
        ["−1.3", "+1.2", "−0.08"]
    m30 = _last(_point(built, "lab.length", {"thread_m": 1.0, "bb": "steel", "theta0": 30.0}))
    r30 = 100 * (_g_from(1.0, d, _reading(m30["T_gate"], 0.001)) / g - 1.0)
    p30 = 100 * (_reading(m30["T_gate"], 0.001) / T - 1.0)
    assert [_printed(p30, "+.1f"), _printed(r30, "+.1f")] == ["+1.5", "−3.0"]
    P = kit.pendulum("steel", 1.0, "moscow", drag=False)
    k30 = 100 * (P.period(30.0) / P.period(5.0) - 1.0)
    assert [_printed(k30, "+.2f"), _printed(100 * ((P.period(5.0) / P.period(30.0)) ** 2 - 1), "+.1f")] == \
        ["+1.69", "−3.3"]
    # the stopwatch: the release counted as «one», stopped at «ten» (nine returns), T = t/10
    t, a = _samples(m5)
    k = [i for i in range(1, len(a) - 1) if a[i] >= a[i - 1] and a[i] > a[i + 1] and a[i] > 0]
    t9 = t[k[8]]                                                           # the ninth return to the release side
    r_count = 100 * (4 * math.pi ** 2 * (1.0 + d / 2000) / (t9 / 10) ** 2 / g - 1.0)
    assert round(r_count) == 23                                            # (10/9)² − 1 = +23.5 %
    mw = _last(_point(built, "lab.length", {"thread_m": 1.0, "bb": "wood", "theta0": 5.0}))
    assert _reading(mw["T_gate"], 0.001) == _reading(meas["T_gate"], 0.001)   # the same reading
    assert _printed(100 * (mw["T_gate"] / meas["T_gate"] - 1.0), "+.3f") == "+0.011"
    for s in ("−1.3", "+1.2", "−0.08", "+1.5", "−3.0", "+1.69", "−3.3", "+23", "+0.011"):
        assert _in_readmes(s), s


def test_way_7_over_the_thread_s_band():
    """Way 7's sign is the thread's (review R-S12, S-1): the small-swing periods, wood over steel, with the thread's
    mass: +0.015 % (0.3 mm polyamide), +0.072 % (0.2 mm polyamide), −0.26 % (0.5 mm cotton); +0.118 % massless."""
    def r(d, rho):
        return 100 * (kit.pendulum("wood", 1.0, "moscow", thread_d=d, thread_rho=rho, drag=False).T0
                      / kit.pendulum("steel", 1.0, "moscow", thread_d=d, thread_rho=rho, drag=False).T0 - 1)
    got = [r(kit.THREAD_D, kit.POLYAMIDE), r(0.2e-3, kit.POLYAMIDE), r(0.5e-3, kit.COTTON), r(kit.THREAD_D, 0.0)]
    want = ["+0.015", "+0.072", "−0.26", "+0.118"]
    assert [_printed(x, "+.3f" if i != 2 else "+.2f") for i, x in enumerate(got)] == want
    for s in want:
        assert _in_readmes(s), s


def test_the_wooden_bob_s_swing_halves():
    """README way 7: the wooden bob's swing halves in 18 periods from 30° and in 57 from 5° (the quasi-steady drags'
    numbers); the steel bob's 30° falls to 24.8° in 90 s."""
    w, _ = _world(PendulumWorld, "decay")
    tt, th = (np.array([r[k] for r in w.S[1].events["high"]]) for k in ("t", "theta"))
    assert round(tt[int(np.argmax(th <= 15.0))] / w.P[1].T0) == 18
    Pw = kit.pendulum("wood", 1.0, "moscow")
    S = Pw.release(5.0, 200.0)
    tt, th = (np.array([r[k] for r in S.events["high"]]) for k in ("t", "theta"))
    assert round(tt[int(np.argmax(th <= 2.5))] / Pw.T0) == 57
    assert round(w._amp(0, 90.0), 1) == 24.8


def test_way_of_the_place(built):
    """Way 6 on part 2's points: T² against l through the six lengths gives g of each place; the two differ by 0.19 %,
    and neither is «9.81»."""
    gs = {}
    for pl in ("moscow", "nicosia"):
        ls, T2 = [], []
        for L in SPECS["lab.g"]["controls"][0]["values"]:
            m = _last(_point(built, "lab.g", {"thread_m": L, "bb": "steel", "pl": pl}))
            T = _reading(m["T_gate"], 0.001)
            ls.append(L + _reading(m["d_bob"], 0.1) / 2000)
            T2.append(T * T)
        slope = np.polyfit(ls, T2, 1)[0]
        gs[pl] = 4 * math.pi ** 2 / slope
        assert abs(gs[pl] / kit.g_at(pl) - 1.0) < 3e-3
    assert 1.2e-3 < gs["moscow"] / gs["nicosia"] - 1.0 < 2.6e-3
    assert round(100 * (kit.g_at("nicosia") / kit.g_at("moscow") - 1), 2) == -0.19


def test_ways_of_the_spring_s_k(built):
    """Ways 8 and 9 on part 3's points, read as the instruments read (the ruler from the unloaded spring's end to
    1 mm, the gate to 1 ms): F/x from one load is k within the ruler's 1 mm on these springs (no initial tension:
    −1.8 … +0.7 %, the smallest stretches the worst); the slope of F against x gives each spring's k; k = 4π²m/T²
    without the spring's own mass is low, −16.1 % at 50 g on 352 07 (its coil 27.7 g), with m_s/3 −0.6 %."""
    g = kit.g_at("moscow")
    fx = []
    for sid in kit.SPRING_IDS:
        xs, Fs, ks3 = [], [], []
        for mg in next(c for c in SPECS["lab.spring"]["controls"] if c["param"] == "mass_g")["values"]:
            msgs = _point(built, "lab.spring", {"sp": sid, "mass_g": mg})
            if msgs is None:
                assert sid == "352_10" and mg * 1e-3 * g > 2.0           # over LD's max. load: refused
                continue
            m = _last(msgs)
            x = _reading(m["x_static"], 0.001)
            T = _reading(m["T_gate"], 0.001)
            F = mg * g / 1000
            xs.append(x)
            Fs.append(F)
            fx.append(100 * (F / x / kit.SPRINGS[sid]["k"] - 1.0))
            ks3.append(4 * math.pi ** 2 * (mg + m["m_spring"] / 3) / 1000 / T ** 2)
            if sid == "352_07" and mg == 50.0:
                k2 = 100 * (4 * math.pi ** 2 * mg / 1000 / T ** 2 / 10.0 - 1.0)
                k3 = 100 * (ks3[-1] / 10.0 - 1.0)
                assert [_printed(k2, "+.1f"), _printed(k3, "+.1f")] == ["−16.1", "−0.6"]
        k = np.polyfit(xs, Fs, 1)[0]
        assert abs(k / kit.SPRINGS[sid]["k"] - 1.0) < 0.03, (sid, k)      # the ruler's millimetres
        assert max(abs(v / kit.SPRINGS[sid]["k"] - 1.0) for v in ks3) < 0.007
    assert [_printed(min(fx), "+.1f"), _printed(max(fx), "+.1f")] == ["−1.8", "+0.7"]
    # over the coil's mass band (its top 42.6 g, if the printed length were the closed coil): way 9's other end
    T42 = kit.oscillator("352_07", 0.05, "moscow", spring_mass=kit.COILS["352_07"]["mass_band"][1]).period
    assert _printed(100 * (4 * math.pi ** 2 * 0.05 / T42 ** 2 / 10.0 - 1.0), "+.1f") == "−22.9"
    for s in ("−16.1", "−0.6", "−1.8", "+0.7", "27.7", "20.6", "12.4", "−22.9", "42.6"):
        assert _in_readmes(s), s


def test_ways_of_the_resonance(built):
    """Way 10 on Explore «Resonance»: the disc in air resonates within millihertz (Q_eff > 200), in water within a
    tenth of a hertz (Q_eff < 50); the refused set-ups are the air's drives of 0.5 mm and more. With a built atlas its
    points' frames are read (every swing below the coils' closing); without one the worlds are built."""
    refused = []
    for dm in ("air", "water"):
        for y in VZ.DRIVES:
            if built is None:
                try:
                    w, _ = _world(ResonanceWorld, "resonance", damper=dm, drive_mm=y)
                except headless.PointRefused:
                    refused.append((dm, y))
                    continue
                Q, X = w.pk["Q"], 1e3 * w.pk["X_peak"]
            else:
                msgs = _point(built, "resonance", {"dm": dm, "dr": str(y)})
                if msgs is None:
                    refused.append((dm, y))
                    continue
                meas = [m["meas"] for m, _b in msgs if m.get("type") == "frame"]
                Q, X = meas[-1]["Q"], max(m["X"] for m in meas)
            assert X < 1e3 * kit.resonance_oscillator(dm).W_end / 10.0
            assert (Q > 200) if dm == "air" else (Q < 50)
    assert refused == [("air", 0.5), ("air", 2.0), ("air", 5.0), ("air", 10.0)]


# --- the Watch captions --------------------------------------------------------------------------------------------------
def test_the_watch_numbers_are_the_worlds():
    """The captions' numbers (viz.WATCH) are the recordings' worlds' own, rounded as the captions show them."""
    w, _ = _world(PendulumWorld, "decay")
    c0, c1 = w.cross
    W = VZ.WATCH["decay"]
    assert round(c0[2] - c0[0], 4) == W["T1_s"] and round(c1[2] - c1[0], 4) == W["T1_w"]
    assert round(100 * abs((c1[2] - c1[0]) / (c0[2] - c0[0]) - 1), 1) == W["dT"]
    assert round(w.P[0].T_simple, 4) == W["Ts"]
    assert round(w.P[0].bob.mass / w.P[1].bob.mass) == W["heavier"]
    assert round(w._amp(0, 90.0), 1) == W["a_s"] and round(w._amp(1, 90.0), 1) == W["a_w"]
    assert round(w._gate(1, 90.0)[1], 4) == W["T_w"]
    led = w.S[0].ledger(90.0)
    assert round(100 * led["lost_line_drag"] / (led["lost_line_drag"] + led["lost_bob_drag"])) == W["share"]
    w, _ = _world(PendulumWorld, "amplitudes")
    got = [100 * ((c[2] - c[0]) / P.T0 - 1.0) for c, P in zip(w.cross, w.P)]
    W = VZ.WATCH["amplitudes"]
    assert [round(got[0], 3), round(got[1], 2), round(got[2], 1)] == [W["p5"], W["p45"], W["p90"]]
    W = VZ.WATCH["resonance"]
    assert VZ.SCHEMA.presets["driven"]["params"]["f_Hz"] == W["f"][0]
    for f, x, xs, lag in zip(W["f"], W["X"], W["X_steady"], W["lag"]):
        d, _ = _world(DrivenWorld, "driven", f_Hz=f)
        # the recording's last frame of each 12 s world is at 11.95 s (20 frames a second)
        assert round(d._swing_now(11.95), 1) == x and round(1e3 * d.hb["X"], 1) == xs
        assert round(math.degrees(d.hb["lag"])) == lag
    for s in ("2.0532", "2.0511", "2.0182", "24.8", "8.0", "2.0211", "41", "0.048", "3.96", "17.6", "8.2", "28.2",
              "3.8", "3.9", "92"):
        assert _in_readmes(s), s


# --- the task sheet -----------------------------------------------------------------------------------------------------
def test_the_bench_is_a_bench_with_a_task_sheet():
    viz = registry.load(V)
    assert not registry.check(viz) and not registry.check_screens(viz)
    ws = VZ.WORKSHEET
    assert not {"questions", "teacher", "grading", "equipment"} & set(ws)
    assert ws["goal"] and ws["bench"] and ws["procedure"] and ws["record"]
    for v in ws["variants"]:
        for sid, vals in v.get("values", {}).items():
            st = next(s for s in VZ.STEPS if s["id"] == sid)
            for k, x in vals.items():
                assert x in next(c for c in st["controls"] if (c.get("param") or c.get("id")) == k)["values"]
    for st in VZ.STEPS:
        vals = {}
        if "controls" in st:
            vals = {(c.get("param") or c.get("id")): c["values"] for c in st["controls"]}
        else:
            sc = next(s for s in VZ.VIZ["screens"] if s["id"] == st["atlas"])
            vals = {(c.get("param") or c.get("id")): c["values"] for c in sc["controls"]}
        for law in st.get("laws", []):
            ref = VZ.Simulation.lab_reference(st["id"], {}, vals, law["reference"])
            assert ref["kind"] in ("closed form", "engine") and ref["value"] > 0
    # part 4 offers only a parabola (its vertex the peak's frequency; review R-S12 N-6)
    assert next(s for s in VZ.STEPS if s["id"] == "resonance")["plot"]["fits"] == ["quadratic"]


# --- with a built atlas ------------------------------------------------------------------------------------------------
def _read(path: Path):
    data = gzip.decompress(path.read_bytes())
    return [m for _off, m in protocol.iter_stream(data, len(protocol.MAGIC))]


@pytest.mark.skipif(not ATLAS_DIR, reason=NO_ATLAS)
@pytest.mark.parametrize("aid", ["pendulum", "spring", "resonance", "lab.length", "lab.g", "lab.spring"])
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
    expected_refused = {"pendulum": 0, "spring": 4, "resonance": 4, "lab.length": 0, "lab.g": 0, "lab.spring": 2}
    assert len(man["points"]) - n_ok == expected_refused[aid]


def _checks_of(built, aid):
    """{point index: {check id: its last message}} of an atlas's computed points."""
    mf, man, _pool = _manifest(built, aid)
    out = {}
    for i, p in enumerate(man["points"]):
        if p and p[0]:
            last = {}
            for m in (protocol.peek_meta(x) for x in _read(mf.parent / p[0])):
                if m.get("type") == "check":
                    last[m["id"]] = m
            out[i] = last
    return out


@pytest.mark.skipif(not ATLAS_DIR, reason=NO_ATLAS)
def test_built_the_readme_s_ranges_over_the_grid(built):
    """README §5 (review R-S12, S-6, N-4): over Explore «Pendulum»'s 48 points Basset's kernel does 1.5–108 % of the
    drags' work and bounds any smaller kernel's by 0.18–17.7 times, 22 of 48 points above 2 times; the energy balance
    ≤ 3·10⁻⁹. Over Explore «Resonance»'s frequencies the power balance's worst (≤ 6.1 %)."""
    hist = _checks_of(built, "pendulum")
    share = [c["history"]["note"]["a"]["b"] for c in hist.values()]
    bound = [c["history"]["value"] for c in hist.values()]
    energy = max(c[k]["value"] for c in hist.values() for k in c if k.startswith("energy"))
    assert len(share) == 48
    want = README_RANGES
    assert [_printed(min(share), ".1f"), _printed(max(share), ".0f"), _printed(min(bound), ".2f"),
            _printed(max(bound), ".1f"), sum(b > 2 for b in bound)] == want["history"]
    assert energy <= 3e-9
    mf, man, _pool = _manifest(built, "resonance")
    worst = 0.0
    for i, p in enumerate(man["points"]):
        if p and p[0]:
            for m in (protocol.peek_meta(x) for x in _read(mf.parent / p[0])):
                if m.get("type") == "check" and m["id"] == "power":
                    worst = max(worst, m["value"])
    assert worst <= want["power_worst"]
    for s in [str(x) for x in want["history"][:4]] + [_printed(100 * want["power_worst"], ".1f")]:
        assert _in_readmes(s), s


@pytest.mark.skipif(not ATLAS_DIR, reason=NO_ATLAS)
@pytest.mark.parametrize("rid", ["decay", "amplitudes", "resonance"])
def test_built_recording_captions(built, rid):
    """Every number of a Watch caption is the recording's own: the recording's events and frames."""
    msgs = [protocol.peek_meta(m) for m in _read(Path(ATLAS_DIR) / V / built["recordings"][rid]["file"])]
    frames = [m for m in msgs if m.get("type") == "frame"]
    if rid == "decay":
        per = [m for m in msgs if m.get("type") == "event" and m.get("kind") == "period"]
        assert round(per[0]["data"]["T"], 4) == VZ.WATCH["decay"]["T1_s"]
        last = frames[-1]
        assert round(last["pend"][0]["amp"], 1) == VZ.WATCH["decay"]["a_s"]
        assert round(last["pend"][1]["amp"], 1) == VZ.WATCH["decay"]["a_w"]
        # (the frame carries 7 digits: 2.021050 s, the caption's 2.0211 the world's 2.0210502 s rounded)
        assert abs(last["pend"][1]["T"] - VZ.WATCH["decay"]["T_w"]) <= 0.5e-4 + 1e-6
    elif rid == "amplitudes":
        assert len([m for m in msgs if m.get("type") == "header"]) == 1
    else:
        worlds, cur = [], None
        for m in msgs:          # the messages of each world: from its header to the next
            if m.get("type") == "header":
                cur = {"h": m, "frames": []}
                worlds.append(cur)
            elif m.get("type") == "frame" and cur is not None:
                cur["frames"].append(m)
        assert [w["h"]["bench"]["f"] for w in worlds] == VZ.WATCH["resonance"]["f"]
        for w, x in zip(worlds, VZ.WATCH["resonance"]["X"]):
            last = w["frames"][-1]
            assert last["t"] == pytest.approx(12.0, abs=0.06)
            assert round(last["meas"]["X_now"], 1) == pytest.approx(x, abs=0.11)
