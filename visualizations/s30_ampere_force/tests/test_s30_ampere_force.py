# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S30's benches (design ``lfphys/sources/explore_AB3_2026-12-25_design.md`` Part C; RULES.md §10): the stored fields against
a closed form without iron, a coarser solve and the numbers of a finer one; every readout and drawn number of each bench from the
engine's functions; every bench against its closed-form limit (a uniform field, a wire of no
weight, endless wires, a motor's line); the directions by I dl × B and q v × B, each with its vectors named; every way of the six
lab parts with its computed outcome; what the texts, the captions and the READMEs say (EN and RU) read from the engine.

The tests named «built» read the atlases and the recordings of a private build (``site/record.py --world
s30_ampere_force``) named by ``LFVIZ_S30_ATLAS=<its folder>``: every point's checks, the lab's readings as the build gives
them, its sizes, its recordings' captions."""

import ast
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
from scipy import constants as sc

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "site"))
import atlas as A  # noqa: E402

from lfphys import registry as catalogue  # noqa: E402
from lfphys.core.data import COPPER_IACS  # noqa: E402
from lfphys.core.data_alloys import CU_ETP  # noqa: E402
from lfphys.core.em import magnetic_field as mf  # noqa: E402
from lfphys.i18n import english  # noqa: E402
from lfphys.theories.approx import dc_motor as DM  # noqa: E402
from lfviz import expr, headless, protocol, registry  # noqa: E402
from lfviz.errors import Refusal  # noqa: E402
from s30_ampere_force import lab as LB  # noqa: E402
from s30_ampere_force import viz as VZ  # noqa: E402
from s30_ampere_force import worlds as WD  # noqa: E402
from s30_ampere_force.engine import beam as E  # noqa: E402
from s30_ampere_force.engine import force as F  # noqa: E402
from s30_ampere_force.engine import hoist as H  # noqa: E402
from s30_ampere_force.engine import kit as K  # noqa: E402
from s30_ampere_force.engine import motor as C  # noqa: E402
from s30_ampere_force.engine import swing as S  # noqa: E402
from s30_ampere_force.engine import table_fine as FINE  # noqa: E402
from s30_ampere_force.engine import tables as TB  # noqa: E402
from s30_ampere_force.engine import wires as W  # noqa: E402

V = "s30_ampere_force"
ATLAS_DIR = os.environ.get("LFVIZ_S30_ATLAS")
ENGINE = Path(catalogue.__file__).parent
SPECS = {s["id"]: s for s in registry.atlases_of(registry.load(V))}
NO_ATLAS = "LFVIZ_S30_ATLAS=<recordings folder of a private build>"
README = {lang: " ".join((HERE.parents[1] / f).read_text(encoding="utf-8").split())
          for lang, f in (("en", "README.md"), ("ru", "README.ru.md"))}
RU = json.loads((HERE.parents[1] / "locales" / "ru.json").read_text(encoding="utf-8"))
MASSES = [20, 50, 100, 150, 200]


def _in_readmes(*parts):
    """Every number's English form in README.md and the Russian one (the decimal comma) in README.ru.md."""
    miss = [s for s in parts if s not in README["en"] or s.replace(".", ",") not in README["ru"]]
    return not miss or pytest.fail(f"not in the READMEs: {miss}")


def _run(preset, **over):
    """A world: (sim, header, [(message, blobs)])."""
    p, errs = VZ.SCHEMA.resolve(preset, over)
    assert not errs, errs
    msgs = []
    sim = VZ.Simulation(p, 1, lambda m, b=None: msgs.append((m, b or {})))
    h, _b = sim.header()
    sim.after_header()
    return sim, h, msgs


def _checks(msgs):
    return {m["id"]: m for m, _b in msgs if m["type"] == "check"}


def _ok(c):
    return c.get("info") or (c["ok"] if "ok" in c else abs(c["rel"]) <= c["tol"])


def _rows(sim, end=None):
    """A run's frames as the site records them: on its axis, or its last state."""
    if hasattr(sim, "axis_values"):
        out = []
        for x in sim.axis_values():
            sim.advance(x)
            out.append(sim.frame()[0])
        return out
    sim.advance(getattr(sim, "end", 0.0) if end is None else end)
    return [sim.frame()[0]]


def slope0(x, y):
    """A straight line through the origin, as the lab's fit «line0» without weights."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    return float(x @ y / (x @ x))


X, Y, Z = np.eye(3)                       # the section's frame: right, into the screen, up


# --- the stored fields ------------------------------------------------------------------------------------------------------
def test_the_stored_fields_are_the_solver_s():
    """The table says which grid it was solved on: the module's own; its size; each map's frame (B along +x in the middle, across
    x = 0 at right angles) and its iron far from saturation, as the drawer says."""
    t = K.tables()
    assert t["grid"] == {"h": TB.H, "h_edge": TB.H_EDGE, "growth": TB.GROWTH, "box": TB.BOX}
    assert (HERE.parents[1] / "engine" / "table_data.py").stat().st_size < 400e3
    for yid, d in t["yokes"].items():
        for part in ("wire", "loop") + (("coil",) if K.YOKES[yid][0] == 1 else ()):
            m = K.yoke_map(yid, part)
            x, y, z = (float(a[len(a) * q // 4]) for a, q in zip(m.axes, (3, 1, 3)))
            b = m.B([[0, 0, 0], [0, y, z], [x, y, z], [-x, y, z], [x, -y, z]])
            assert b[0, 0] == pytest.approx(d["B0"], rel=3e-3) and np.abs(b[:2, 1:]).max() < 1e-7
            assert b[3] * [1, -1, -1] == pytest.approx(b[2], abs=1e-15) and b[4] * [1, -1, 1] == pytest.approx(b[2], abs=1e-15)
        assert d["iron_B"] <= 1.0 + 5e-3
    assert "about 1 T at the most" in english(WD.YOKE_APPROX[0])
    y = max(F.profile("2x40")[0])
    assert y == pytest.approx(K.WIRE["half"]) and K.yoke_map("2x40", "wire").axes[1][-1] > y  # the clamps lie in the table


def test_a_yoke_without_iron_is_two_cuboid_magnets():
    """The solver with µ_r = 1 against the closed form of two uniformly magnetised blocks, inside the gap and up to 2.5 mm from the
    magnets' faces: the same frame, sign and size, within 2 % of the middle's field (cells of 2 mm)."""
    s = TB.yoke("1x40", h=2e-3, growth=1.2, box=0.25, mu_r=1.0 + 1e-9)
    m, x = K.MAGNADUR, K.YOKE["inner"] / 2 - K.MAGNADUR["thick"] / 2
    pair = mf.Field([mf.Magnet(mf.Cuboid((m["a"], m["b"], m["thick"]), K.BR), (sx, 0.0, 0.0), (1.0, 0.0, 0.0), side=(0.0, 1.0, 0.0))
                     for sx in (-x, x)])
    P = np.array([[0, 0, 0], [0, 0.01, 0.005], [0.008, 0.005, 0.0], [0.0155, 0.003, 0.004], [0.0, 0.03, 0.0]])
    a, b = s.B_at(P, mirror=("x-", "y-")), pair.B(P)
    assert np.abs(a - b).max() < 0.02 * b[0, 0], (a, b)
    assert b[0, 0] > 0


def test_the_stored_fields_against_a_coarser_solve():
    """The refinement test: a grid of 1.6 mm cells growing by 1.2 in a box of 0.35 m gives the yoke's ∫B dl, B in the middle and
    the coil's torque within 1.5 %, so the stored 1 mm one is nearer still (its own difference from 0.8 mm: README)."""
    s = TB.yoke("1x40", h=1.6e-3, growth=1.2, box=0.35)
    y, w = np.polynomial.legendre.leggauss(80)
    P = np.stack([0 * y, 0.1 * y, 0 * y], -1)
    coarse = 0.1 * float(w @ s.B_at(P, mirror=("x-", "y-"))[:, 0])
    assert coarse == pytest.approx(F.per_ampere("1x40"), rel=0.015)
    m = mf.FieldMap.from_solution(s, *TB.COIL_BOX, TB.SYM)
    assert C.DM.CoilTorque.of(C.COIL, m.B, n=36, nodes=12).peak() == pytest.approx(C.torque("40").peak(), rel=0.015)


def test_the_stored_fields_against_a_finer_solve():
    """What the benches take from the stored tables — B in the middle, the forces per ampere on the wire at three heights and on the
    loops, the coil's largest and mean torque, the swing's force — against the same numbers of a solution with cells of 0.8 mm
    (0.4 mm at the edges, growth 1.10; ``tables.py --fine``): within 0.15 %, the swing's within 0.2 %."""
    f, t = FINE.FINE, TB.numbers(K.tables())
    assert f["grid"]["h"] < TB.H and f["grid"]["h_edge"] < TB.H_EDGE and f["grid"]["growth"] < TB.GROWTH and f["grid"]["box"] == TB.BOX
    assert set(f["yokes"]) == set(K.YOKES) == set(t["yokes"]) and set(f["swing"]) == {"20", "50"}
    for yid, row in f["yokes"].items():
        assert set(row) == {"B0", "wire", "loop20", "loop10"} | ({"coil"} if K.YOKES[yid][0] == 1 else set())
        for key, x in row.items():
            assert t["yokes"][yid][key] == pytest.approx(x, rel=1.5e-3), (yid, key)
        assert (row["wire"][0], row["B0"]) == pytest.approx((1e3 * F.per_ampere(yid), 1e3 * F.middle(yid)), rel=1.5e-3)
    assert f["yokes"]["1x40"]["coil"] == pytest.approx([1e3 * C.torque("40").peak(), 1e3 * float(DM.mean_torque(
        C.torque("40"), 1.0, C.commutator("commutator")))], rel=1.5e-3)
    for pole, x in f["swing"].items():
        assert t["swing"][pole] == pytest.approx(x, rel=2e-3), pole


def test_the_drawn_lines_of_the_magnets():
    """The field's lines drawn between the magnets run along the solved field (within 1.2° in the coil's box, chords of the polyline
    included) and stand as close as it is strong: between two neighbours in the middle plane there is the same flux."""
    for y in K.YOKES:
        lines = [np.array(p, float) for p in K.yoke_lines(y)]
        assert len(lines) == 14 and all(p[0][0] == 0.0 for p in lines)
        for part, tol in (("wire", 0.3), ("coil", 1.2)):
            box = K.tables()["yokes"][y].get(part)
            if box is None:
                continue
            m, ax = K.yoke_map(y, part), [1e3 * np.array(a) for a in box["axes"]]
            c, d = (np.concatenate([f(p[:-1], p[1:]) for p in lines]) for f in (lambda a, b: 0.5 * (a + b), lambda a, b: b - a))
            ok = (np.abs(c[:, 0]) < ax[0][-1]) & (c[:, 1] > ax[2][0]) & (c[:, 1] < ax[2][-1])
            B = m.B(1e-3 * np.stack([c[ok][:, 0], 0 * c[ok][:, 0], c[ok][:, 1]], -1))
            off = np.degrees(np.arctan2(d[ok][:, 0] * B[:, 2] - d[ok][:, 1] * B[:, 0], d[ok][:, 0] * B[:, 0] + d[ok][:, 1] * B[:, 2]))
            assert ok.sum() >= (5 if part == "wire" else 30) and np.abs(off).max() < tol, (y, part, np.abs(off).max())
        z0 = sorted(p[0][1] for p in lines)
        z = np.linspace(*[1e3 * K.tables()["yokes"][y]["wire"]["axes"][2][k] for k in (0, -1)], 2001)
        flux = np.concatenate([[0.0], np.cumsum(np.diff(z) * K.yoke_map(y, "wire").B(1e-3 * np.stack([0 * z, 0 * z, z], -1))[1:, 0])])
        share = np.diff(np.interp([q for q in z0 if z[0] < q < z[-1]], z, flux))
        assert len(share) >= 5 and share == pytest.approx(share.mean(), rel=0.01), (y, share)


def test_the_interpolation_s_divergence():
    """The READMEs: a cubic spline of each component, not free of divergence: r.m.s. below 2 % of the gradient over each stored box, below
    0.5 % where the loops and the coil's turns are: central differences at random places."""
    rng, h, box, used = np.random.default_rng(1), 1e-5, [], []

    def share(m, P):
        g = np.stack([(m.B(P + h * e) - m.B(P - h * e)) / (2 * h) for e in np.eye(3)], 1)  # g[:, i, j] = dB_j/dx_i
        return float(np.sqrt(np.mean(np.trace(g, axis1=1, axis2=2) ** 2) / np.mean((g ** 2).sum((1, 2)))))

    for yid in K.YOKES:
        for part in ("wire", "loop") + (("coil",) if K.YOKES[yid][0] == 1 else ()):
            m = K.yoke_map(yid, part)
            assert m.method == "cubic"
            hi = np.array([a[-1] for a in m.axes])
            u = rng.random((2000, 3))
            P = (2 * u - 1) * (hi - 2 * h)
            P[:, 2] = m.axes[2][0] + h + u[:, 2] * (hi[2] - m.axes[2][0] - 2 * h)
            box.append(share(m, P))
            r, a = {"loop": 0.010, "coil": 0.0144, "wire": 0.0}[part] * u[:, 0], 2 * math.pi * u[:, 1]
            if part == "loop":
                used.append(share(m, np.stack([r * np.cos(a), r * np.sin(a), 0 * r], 1)))
            elif part == "coil":
                used.append(share(m, np.stack([r * np.cos(a), (2 * u[:, 2] - 1) * C.LENGTH / 2, r * np.sin(a)], 1)))
    assert 0.01 < max(box) < 0.02 and max(used) < 0.005, (box, used)
    assert "below 2 % of the gradient over each stored box and below 0.5 % where the conductors are" in README["en"]
    assert "меньше 2 % градиента по каждой сохранённой области и меньше 0,5 %" in README["ru"]  # i18n-ok: README.ru.md's words


# --- A: the wire on the balance -----------------------------------------------------------------------------------------------
def _area(p):
    """The area under a drawn profile, mT·m."""
    y, b = 1e-3 * np.array(p["y"]), np.array(p["B"])
    return float(np.sum(0.5 * (b[1:] + b[:-1]) * np.diff(y)))


def test_the_wire_s_readouts():
    """Every number and every drawn length of the bench at a set-up of each kind: from the engine's force per ampere and B where the
    wire is, by hand from there on; the area under the drawn profile is the ∫B dl shown, the profile's middle is the B shown."""
    f, i = F.per_ampere, 6.0
    for over, S0, B0, L, z in (({}, f("2x40"), F.middle("2x40"), 40.0, 0.0), ({"along": "25", "sides": 1}, f("1x25"), F.middle("1x25"), 25.0, 0.0),
                               ({"height_mm": 5.0}, f("2x40", 5.0), F.middle("2x40", 5.0), 40.0, 5.0),
                               ({"height_mm": 10.0, "way": "into"}, f("2x40", 10.0), F.middle("2x40", 10.0), 40.0, 10.0)):
        sim, h, _m = _run("wire", **over)
        m, b = _rows(sim)[0]["meas"], h["bench"]
        s = -1 if over.get("way") == "into" else 1
        assert (m["F"], m["S"], m["B0"]) == pytest.approx((s * 1e3 * i * S0, 1e3 * S0, 1e3 * B0), rel=1e-6)
        assert (m["Leff"], m["Bm"]) == pytest.approx((1e3 * S0 / B0, 1e6 * S0 / L), rel=1e-6)
        assert (m["L"], m["z"], m["angle"], m["sin"], m["share"], m["cur"]) == (L, z, 90.0, 1.0, 1.0, i)
        n = int(over.get("sides", 2))
        assert b["gap"] == pytest.approx(0.050 - 2 * n * 0.006) and (b["along"], b["up"]) == pytest.approx((1e-3 * L, 0.065 - 1e-3 * L))
        assert b["magnets"] == n and b["z"] == pytest.approx(1e-3 * z) and b["d"] == K.WIRE["d"] and b["thick"] == 0.006
        assert (b["B0"], b["S"]) == pytest.approx((B0, S0), rel=1e-6)
        assert _area(b["profile"]) == pytest.approx(m["S"], rel=2e-3) and max(b["profile"]["B"]) < 1.2 * m["B0"]
        assert np.interp(0.0, b["profile"]["y"], b["profile"]["B"]) == pytest.approx(m["B0"], rel=1e-3)
    assert 1.0 < b["F_max"] / (6 * f("2x40")) < 1.2  # the arrows' scale: the largest force of the bench fills its place
    assert WD.ForceSteps.steps({}) == [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]


def test_the_loop_s_readouts():
    """The loop: the force, the share, F/(I·L), sin θ of both sides and all angles; along the field every one of them is 0, not a
    rounding's rest; the drawn curve is the magnets' field's, not the sine."""
    for side, want in (("20", {90.0: 1.0, 60.0: 0.916, 30.0: 0.587, 0.0: 0.0}), ("10", {90.0: 1.0, 60.0: 0.878, 30.0: 0.521, 0.0: 0.0})):
        for a, share in want.items():
            sim, h, _m = _run("loop", side=side, angle=a)
            f, b, L = _rows(sim)[0], h["bench"], float(side)
            m = f["meas"]
            assert m["share"] == pytest.approx(share, abs=5.1e-4) and m["sin"] == pytest.approx(math.sin(math.radians(a)), abs=1e-7)
            assert m["S"] == pytest.approx(share * 1e3 * F.loop_per_ampere("1x40", side, 90.0), rel=1.1e-3) and m["F"] == pytest.approx(6 * m["S"], rel=1e-6)
            assert (m["L"], m["angle"], b["side"], b["angle"]) == (L, a, pytest.approx(1e-3 * L), a)
            assert (m["Leff"], m["Bm"]) == pytest.approx((1e3 * m["S"] / m["B0"], 1e3 * m["S"] / L), rel=1e-5)
            assert f["bodies"]["Lp"]["phi"] == f["bodies"]["La"]["phi"] == pytest.approx(math.radians(a), abs=1e-8)
            assert np.interp([30.0, 60.0, 90.0], b["turn"]["angle"], b["turn"]["share"]) == pytest.approx([want[30.0], want[60.0], 1.0], abs=5.1e-4)
            if a == 0.0:
                assert [m[k] for k in ("F", "S", "Leff", "Bm", "share", "sin", "m")] == [0.0] * 7 and f["bodies"]["Fw"]["v"] == [0.0, 0.0]
            label = {x["id"]: english(x["label"]) for x in h["measurables"]}
            assert "loop" in label["B0"] and "loop" in label["F"] and "loop" in label["L"]
    assert WD._nil(np.array([1e-12, -2e-10, 2e-9, -1.0]), 1.0).tolist() == [0.0, 0.0, 2e-9, -1.0]


def test_the_thin_wire_s_readouts():
    """The thin wire at 6 A bows out of the strongest field: B «at the wire's middle» is the field where the middle is, and so the
    effective length, the profile and the rectangle of the same area agree; its temperature, its lost force."""
    for way, bow, z_mT, short in (("out", 4.77, 59.84, -4.6), ("into", -4.78, None, -5.4)):
        sim, h, _m = _run("thin", way=way)
        m, b = _rows(sim)[0]["meas"], h["bench"]
        r = F.thin("2x40", -6.0 if way == "out" else 6.0)
        assert m["bow"] == pytest.approx(bow, abs=0.06) and m["B0"] == pytest.approx(1e3 * F.middle("2x40", m["bow"]), rel=1e-4)
        assert z_mT is None or m["B0"] == pytest.approx(z_mT, abs=0.02)
        assert m["B0"] < 0.96 * 1e3 * F.middle("2x40") and b["B0"] == pytest.approx(1e-3 * m["B0"], rel=1e-6)
        assert np.interp(0.0, b["profile"]["y"], b["profile"]["B"]) == pytest.approx(m["B0"], rel=1e-3)
        assert _area(b["profile"]) == pytest.approx(m["S"], rel=2e-3) and m["Leff"] * m["B0"] == pytest.approx(1e3 * m["S"], rel=1e-6)
        assert m["rise"] == pytest.approx(r["rise"], rel=1e-3) and 81 < m["rise"] < 83
        assert m["short"] == pytest.approx(short, abs=0.06) and b["d"] == K.THIN["d"]
        assert np.interp(0.0, b["bow"]["x"], b["bow"]["w"]) == pytest.approx(1e-3 * m["bow"], rel=1e-3)
    assert _rows(_run("thin")[0])[0]["meas"]["Leff"] == pytest.approx(44.3, abs=0.06)
    down = [round(100 * (F.thin("2x40", i)["F"] / F.force("2x40", i) - 1), 1) for i in (1.0, 2.0, 3.0, 6.0)]
    assert down == [-0.2, -0.7, -1.4, -5.4]
    assert "−0.2, −0.7, −1.4 and −5.4 %" in README["en"] and "−0,2, −0,7, −1,4 и −5,4 %" in README["ru"] and _in_readmes("59.8")  # i18n-ok: README.ru.md's words
    steps, h, _m = _run("balance", conductor="thin")
    fr = _rows(steps)  # the area's rectangle follows the wire from step to step
    for f in fr:
        assert f["bench"]["B0"] == pytest.approx(1e-3 * f["meas"]["B0"], rel=1e-6) and f["bench"]["S"] == pytest.approx(1e-3 * f["meas"]["S"], rel=1e-6)
    assert fr[0]["bench"]["B0"] > 1.05 * fr[-1]["bench"]["B0"]


def test_which_way_the_wire_and_the_balance_go():
    """F = I dl × B with its vectors named: the field to the right, the current out of the screen (−y): up. The magnets then feel
    the opposite, down: the balance reads a positive mass; the ammeter's + is that current."""
    assert np.cross(X, Y) == pytest.approx(Z)  # a right-handed frame
    for way, d in (("out", -Y), ("into", Y)):
        up = float(np.cross(d, X) @ Z)
        for preset, over in (("wire", {}), ("thin", {}), ("loop", {"angle": 90.0}), ("loop", {})):
            sim, h, msgs = _run(preset, way=way, current=4.0, **over)
            f = _rows(sim)[0]
            m, b = f["meas"], f["bodies"]
            assert np.sign(m["F"]) == np.sign(up) and np.sign(m["m"]) == np.sign(up) and np.sign(m["I_A"]) == np.sign(up)
            assert b["Fw"]["v"] == [0.0, pytest.approx(1e-3 * m["F"], rel=1e-6)]
            assert b["Fm"]["v"] == [0.0, pytest.approx(-1e-3 * m["F"], rel=1e-6)]
            i = b["Lp" if preset == "loop" else "W"]["i"]
            assert i == h["bench"]["i"] == 4.0 * (1 if way == "into" else -1)  # + goes into the screen
            if preset == "thin":  # drawn where it bows to, in both views
                assert b["W"]["d"][1] == pytest.approx(1e-3 * m["bow"], rel=1e-6) and np.sign(m["bow"]) == np.sign(up)
            assert abs(1e-3 * m["m"] * K.G - 1e-3 * m["F"]) <= 0.5001e-5 * K.G
            assert all(_ok(c) for c in _checks(msgs).values())
    f = _rows(_run("wire", current=0.0)[0])[0]
    assert f["meas"]["F"] == f["meas"]["m"] == 0.0 and f["meas"]["Bm"] is None and "Bm" in f["meas_note"]


def test_the_wire_in_a_uniform_field(monkeypatch):
    """The bench's own code in a field that is the same everywhere: ∫B dl = B·20 cm at any height, the loop's share is the sine of
    its angle, along the field nothing; F/(I·L) is B."""
    B = 0.05
    monkeypatch.setattr(F.K, "yoke_map", lambda *_a: mf.Uniform((B, 0.0, 0.0)))
    for fn in (F.per_ampere, F.middle, F.loop_per_ampere):
        fn.cache_clear()
    try:
        assert F.per_ampere("2x40", 5.0) == pytest.approx(B * 0.2, rel=1e-12)
        assert F.force("2x40", 6.0) == pytest.approx(-6 * B * 0.2, rel=1e-12)
        for side, L in F.LOOPS.items():
            for a in (0.0, 30.0, 60.0, 90.0):
                assert F.loop_per_ampere("1x40", side, a) == pytest.approx(B * L * math.sin(math.radians(a)), abs=1e-15)
    finally:
        for fn in (F.per_ampere, F.middle, F.loop_per_ampere):
            fn.cache_clear()


def test_the_loop_s_share_and_the_sine():
    """In the magnets' real field the short loop's force at an angle is more than the sine's share, the shorter loop nearer to it;
    along the field nothing (its closed-form limit: the test above)."""
    s = {side: [F.loop_per_ampere("1x40", side, a) / F.loop_per_ampere("1x40", side, 90.0) for a in (60.0, 30.0, 0.0)]
         for side in F.LOOPS}
    assert [round(x, 3) for x in s["20"]] == [0.916, 0.587, 0.0] and [round(x, 3) for x in s["10"]] == [0.878, 0.521, 0.0]
    for k, a in enumerate((60.0, 30.0)):
        assert math.sin(math.radians(a)) < s["10"][k] < s["20"][k]
    _in_readmes("0.916", "0.587", "0.878", "0.521")


def test_the_forces_of_the_design_s_table():
    """Slope over the magnets' length, height: the READMEs' table."""
    want = {("2x40", 0.0): (63.3, 2.782, 43.9), ("2x25", 0.0): (62.8, 2.067, 32.9), ("1x40", 0.0): (28.2, 1.306, 46.3),
            ("1x25", 0.0): (27.7, 0.999, 36.0), ("2x40", 5.0): (59.5, 2.625, 44.1), ("2x40", 10.0): (48.2, 2.150, 44.6)}
    for (yid, z), (b, s, leff) in want.items():
        got = 1e3 * F.middle(yid, z), 1e3 * F.per_ampere(yid, z)
        assert got == (pytest.approx(b, abs=0.051), pytest.approx(s, abs=5.1e-4)), (yid, z, got)
        assert 1e3 * got[1] / got[0] == pytest.approx(leff, abs=0.051), (yid, z)
        _in_readmes(f"{b:.1f}", f"{s:.3f}", f"{leff:.1f}")
    assert F.per_ampere("2x40") / F.per_ampere("2x25") == pytest.approx(1.345, abs=1e-3)  # the magnets are 1.6 times as long
    a, b = (1e3 * F.per_ampere(y) / K.YOKES[y][1] for y in ("2x40", "2x25"))
    assert (round(a, 1), round(b, 1)) == (69.5, 82.7)
    _in_readmes("1.35", "69.5", "82.7", "16.7", "1.70")


def test_the_thin_wire():
    """Without a field and without weight a clamped wire that lengthens by α ΔT bows by (2L/π)·√(α ΔT) well past its buckling:
    the bench's bow at 6 A lies on it within 3 %; the force loses what the field loses there."""
    b = F.thin("2x40", 0.0)
    q = COPPER_IACS["density"] * K.G / CU_ETP["E_soft"]
    sag = 16 * q * 0.2 ** 4 / (384 * K.THIN["d"] ** 2)  # clamped at both ends, only its weight: q L⁴/(384 E I), and it stiffens as it stretches
    assert b["F"] == 0.0 and b["rise"] == 0.0 and (1 + (b["w"].min() / K.THIN["d"]) ** 2) * b["w"].min() == pytest.approx(-sag, rel=0.02)
    for i, bow, off in ((-1.0, 0.8, -0.1), (-2.0, 1.6, -0.4), (-3.0, 2.3, -1.0), (-6.0, 4.8, -4.6)):
        b = F.thin("2x40", i)
        assert 1e3 * np.abs(b["w"]).max() == pytest.approx(bow, abs=0.051) and b["F"] > 0 and b["w"].max() > 0
        assert 100 * (b["F"] / F.force("2x40", i) - 1) == pytest.approx(off, abs=0.051)
        _in_readmes(f"{bow:.1f}")
        assert f"−{-off:.1f}" in README["en"] and f"−{-off:.1f}".replace(".", ",") in README["ru"]
    assert b["rise"] == pytest.approx(82, abs=0.5)
    e = CU_ETP["expansion"] * b["rise"]
    assert b["w"].max() == pytest.approx(2 * 0.2 / math.pi * math.sqrt(e), rel=0.03)
    down = F.thin("2x40", 6.0)
    assert down["w"].min() < 0 and down["F"] < 0  # the other way: down


def test_the_balance():
    r = F.balance("2x40", 6 * F.per_ampere("2x40"))
    assert r.shown == pytest.approx(1.70, abs=1e-9) and r.err_high == pytest.approx(0.035, abs=1e-9)
    assert F.balance("2x40", 0.0, 0.02).shown == pytest.approx(0.02, abs=1e-12)
    assert F.balance("2x40", -6 * F.per_ampere("2x40")).shown == pytest.approx(-1.70, abs=1e-9)
    y = K.YOKE  # the yoke's own steel and magnets, by their boxes
    steel = (0.056 * 0.05 - 0.05 * 0.047) * y["depth"] * 7850
    assert K.yoke_mass("2x40") == pytest.approx(steel + 4 * 40e-3 * 25e-3 * 6e-3 * 4900, rel=1e-12)
    assert K.yoke_mass("2x40") < 0.6


# --- C: the coil ----------------------------------------------------------------------------------------------------------------
def test_the_coil_in_a_uniform_field():
    """In a uniform field the coil's torque is −N I A B sin θ for a current right-handed about its normal: µ × B with
    µ = N I A n, n at θ from the field, by its component along the axis −y (counterclockwise on the screen)."""
    B = 0.03
    ct = DM.CoilTorque.of(C.COIL, mf.Uniform((B, 0.0, 0.0)).B, n=36)
    for a in np.radians([0.0, 20.0, 90.0, 200.0]):
        n = math.cos(a) * X + math.sin(a) * Z
        torque = float(np.cross(C.TURNS * C.AREA * n, B * X) @ -Y)
        assert ct.dPsi(float(a)) == pytest.approx(torque, abs=1e-12)
        assert ct.dPsi(float(a)) == pytest.approx(-C.TURNS * C.AREA * B * math.sin(a), abs=1e-12)
        assert C.uniform("40", 1.0, a) * B / C.b0("40") == pytest.approx(torque, abs=1e-12)


@pytest.mark.parametrize("feed", ["leads", "commutator"])
def test_which_way_the_coil_turns(feed):
    """The drawn forces on the coil's two sides are I dl × B with the current's own sense (⊗ on one side, ⊙ on the other), opposite
    each other; their torque is the one shown, and the commutator keeps it counterclockwise at every angle. (They are not quite equal: the yoke is open at the
    top and closed below.)"""
    sim, h, msgs = _run("coil", feed=feed)
    assert all(_ok(c) for c in _checks(msgs).values())
    for f in _rows(sim)[2::6]:
        m, b = f["meas"], f["bodies"]
        th = b["Ar"]["theta"]
        assert b["Cm"]["theta"] == th and b["Ar"]["i"] == m["i"]
        n = math.cos(th) * X + math.sin(th) * Z
        r0 = -math.sin(th) * X + math.cos(th) * Z  # side 0: 90° counterclockwise of the normal
        arm = 0.0
        for k, r in (("F0", r0), ("F1", -r0)):
            sense = np.cross(m["i"] * n, r)          # a current right-handed about n runs along n × r at the side r
            want = np.cross(sense, X)
            v = b[k]["v"][0] * X + b[k]["v"][1] * Z
            if m["i"] and np.linalg.norm(v) > 1e-3:
                assert v @ want > 0.8 * np.linalg.norm(v) * np.linalg.norm(want), (feed, m["theta"], k)
            arm += float(np.cross(C.HALF_WIDTH * r, v) @ -Y)
        assert np.linalg.norm(np.add(b["F0"]["v"], b["F1"]["v"])) <= 0.1 * np.linalg.norm(b["F0"]["v"])
        ends = 1e3 * m["i"] * C.ends_torque("40", m["theta"] % 360.0)  # in the field past the magnets the coil's ends turn it back
        assert m["T"] * ends <= 0.0
        if 60 <= m["theta"] % 180 <= 120:            # elsewhere the layers' offsets along the normal count
            assert 1e3 * arm + ends == pytest.approx(m["T"], rel=0.06), m["theta"]
        if feed == "commutator":
            assert m["T"] >= 0.0 and m["i"] in (0.0, 3.0, -3.0)
        elif 20 < m["theta"] < 160:
            assert m["T"] < 0 and m["i"] == 3.0


def test_the_coil_s_ends(monkeypatch):
    """«About a ninth off the sides' torque at 90°»: 11.1 and 10.6 %; sides and ends together are the torque, for both magnets; in a
    uniform field the ends turn nothing (their forces act along the shaft)."""
    for m, off in (("40", 11.1), ("25", 10.65)):
        T = C.torque(m).dPsi(math.pi / 2)
        ends = C.ends_torque(m, 90.0)
        assert 100 * -ends / (T - ends) == pytest.approx(off, abs=0.11) and -ends / (T - ends) == pytest.approx(1 / 9, abs=0.006)
        (_, a), (_, b) = C.side_forces(m, 90.0)  # at 90° the sides lie left and right: only the vertical parts turn
        assert C.HALF_WIDTH * (abs(a) + abs(b)) + C.ends_torque(m, 90.0) * -1 == pytest.approx(-T, rel=0.06)  # the layers off the middle: 5 %
    for preset in ("coil", "motor"):
        assert "about a ninth off the sides' torque at 90°" in " ".join(english(a) for a in _run(preset)[1]["approximations"])
    monkeypatch.setattr(C.K, "yoke_map", lambda *_a: mf.Uniform((0.03, 0.0, 0.0)))
    assert all(abs(C.ends_torque("40", a)) < 1e-15 for a in (90.0, 60.0, 10.0))
    _in_readmes("1/9")


def test_the_torque_table():
    """The READMEs' torque at the angles, its mean, the uniform field's beside it, the brushes' effect; the small reversed torque that
    a map gives near the dead point is below what the maps know (1 % of the peak): not claimed."""
    ct = C.torque("40")
    T = [3e3 * -ct.dPsi(math.radians(a)) for a in (90, 75, 60, 45, 30, 15)]
    assert [round(x, 2) for x in T] == [1.15, 1.01, 0.69, 0.34, 0.10, 0.01]
    u = [1e3 * -float(C.uniform("40", 3.0, math.radians(a))) for a in (90, 60, 30)]
    assert [round(x, 2) for x in u] == [0.94, 0.81, 0.47]
    _in_readmes("1.15", "0.69", "0.34", "0.94", "0.81", "0.47")
    com = {f: float(DM.mean_torque(ct, 3.0, C.commutator(f))) for f in C.FEEDS}
    assert 1e3 * com["commutator"] == pytest.approx(0.455, abs=5e-4) and abs(com["leads"]) < 1e-12
    assert com["brush45"] / com["commutator"] == pytest.approx(0.850, abs=2e-3)
    assert abs(com["brush90"]) < 1e-9 and com["brush180"] == pytest.approx(-com["commutator"], rel=1e-9)
    _in_readmes("0.455", "15 %")
    small = np.radians(np.linspace(0, 15, 61))
    assert -3e3 * ct.dPsi(small).max() > -0.01 * T[0]
    peaks = [3e3 * C.torque(m).peak() for m in ("40", "25")]
    assert [round(x, 2) for x in peaks] == [1.15, 0.83]


def test_the_coil_s_readouts():
    """The bench's numbers at 90° and past the dead point, its curve and its uniform field beside it, −N I A B sin θ with the coil's own
    current (its sign too: with a constant current it goes down first); the balance, the warming; where the torque is nothing the
    readout is 0; its geometry is the yoke's."""
    for feed, s in (("commutator", 1), ("leads", -1)):
        sim, h, _m = _run("coil", feed=feed)
        rows, b = {f["meas"]["theta"]: f for f in _rows(sim)}, h["bench"]
        m = rows[90.0]["meas"]
        assert (m["T"], m["Tu"], m["peak"]) == pytest.approx((s * 1.154, s * 0.936, 1.154), abs=6e-4)
        assert m["mean"] == pytest.approx(0.455 if s > 0 else 0.0, abs=5e-4) and m["m"] == pytest.approx(s * 1.154 / 0.05 / K.G, abs=0.0051)
        assert (m["I"], m["arm"], m["warm"]) == (3.0, 50.0, pytest.approx(C.time_to(70.0, 3.0), rel=1e-2)) and 26 < m["warm"] < 29
        for a, f in rows.items():
            q, k = f["meas"], b["curve"]["theta"].index(a)
            assert q["Tu"] == pytest.approx(-1e3 * 10 * q["i"] * C.AREA * C.b0("40") * math.sin(math.radians(a)), abs=1e-7), (feed, a)
            assert (b["curve"]["T"][k], b["curve"]["Tu"][k]) == pytest.approx((q["T"], q["Tu"]), rel=1e-4), (feed, a)
        for a in (0.0, 180.0, 360.0):
            assert (rows[a]["meas"]["T"], rows[a]["meas"]["Tu"], rows[a]["meas"]["m"]) == (0.0, 0.0, 0.0), (feed, a)
        assert b["mean"] == m["mean"] and (b["along"], b["up"], b["magnets"], b["feed"]) == (0.040, pytest.approx(0.025), 1, feed)
    label = {x["id"]: english(x["label"]) for x in h["measurables"]}
    assert "−N I A B sin θ" in label["Tu"] and "−N·I·A·B·sin θ" in README["en"] and "−N·I·S·B·sin θ" in README["ru"]
    assert _rows(_run("coil", coil_current=1.0)[0])[0]["meas"]["warm"] == pytest.approx(C.time_to(70.0, 1.0), rel=1e-2)


def test_where_the_motor_starts():
    """E-LOR's 30°, 37° and 48° from the dead point against a friction of 0.1, 0.2 and 0.4 mN·m with the magnets 40 mm along
    the shaft: there the torque equals the friction, and a coil let go just beyond moves, just short of it stands."""
    got = {m: [C.dead_angle(m, 3.0, "commutator", f) for f in C.FRICTIONS] for m in ("40", "25")}
    assert [round(x) for x in got["40"]] == [30, 37, 48] and [round(x) for x in got["25"]] == [19, 30, 46]
    assert all(re.search(r"30°, 37° \w+ 48°", README[lang]) for lang in README)
    for a, f in zip(got["40"], C.FRICTIONS):
        assert 3 * -C.torque("40").dPsi(math.radians(a)) == pytest.approx(f, rel=1e-3)
    far = [C.run("40", 3.0, "commutator", 0.2e-3, math.radians(got["40"][1] + d), 0.0, 0.4).theta[-1] for d in (-1.0, 1.0)]
    assert far[0] == pytest.approx(math.radians(got["40"][1] - 1.0), abs=1e-9) and far[1] > math.radians(180)
    m = _rows(_run("coil")[0])[0]["meas"]
    assert [round(m[k]) for k in ("s1", "s2", "s4")] == [30, 37, 48]
    for feed in ("leads", "brush90", "brush180"):
        assert C.dead_angle("40", 3.0, feed, 0.2e-3) is None


def test_how_far_a_coil_let_go_gets():
    """``reach``, by the work alone, against the run in time: where the coil first stands and that it goes on, for both magnets, with
    right and turned brushes; a start inside a step of the sum."""
    for mag, i, feed, fr, a, turns in (("40", 1.0, "commutator", 0.2, 57.0, 0.335), ("40", 3.0, "commutator", 0.4, 90.0, 0.284), ("25", 3.0, "commutator", 0.4, 60.0, 0.436),
                                       ("40", 3.0, "brush45", 0.4, 60.02, None), ("40", 3.0, "commutator", 0.4, 60.013, math.inf), ("40", 3.0, "commutator", 0.2, 90.0, math.inf),
                                       ("25", 3.0, "commutator", 0.1, 140.0, None), ("40", 3.0, "commutator", 0.2, 30.0, 0.0)):
        got = C.reach(mag, i, feed, 1e-3 * fr, math.radians(a))
        r = C.run(mag, i, feed, 1e-3 * fr, math.radians(a), 0.0, 1.5)
        if got == math.inf:
            assert r.rest is None and r.theta[-1] - math.radians(a) > 3 * 2 * math.pi, (mag, i, feed, fr, a)
        else:
            assert r.rest is not None and (r.rest["theta"] - math.radians(a)) / (2 * math.pi) == pytest.approx(got, abs=3e-4), (mag, i, feed, fr, a)
        assert turns is None or got == (turns if turns in (0.0, math.inf) else pytest.approx(turns, abs=1e-3))


def test_what_the_screen_says_of_starting():
    """Every angle «starts by itself from» of the 24 points of Explore: a coil let go a little beyond it makes whole turns, and stops where
    the text says it does; where there is no angle the reason is the right one: the friction above the torque at every angle, moved but
    stopped, a constant current that turns it back, brushes that drive it to and fro."""
    seen = {}
    for mag in ("40", "25"):
        for i in (1.0, 2.0, 3.0):
            for feed in ("leads", "commutator", "brush45", "brush90", "brush180"):
                sim, h, _m = _run("coil", along=mag, coil_current=i, feed=feed)
                f, ap = _rows(sim)[0], " ".join(english(a) for a in h["approximations"])
                last = 0
                for key, fr in zip(("s1", "s2", "s4"), C.FRICTIONS):
                    s, why = C.starting(mag, i, feed, fr), f.get("meas_note", {}).get(key)
                    weak = i * C.torque(mag).peak() < fr
                    if s["why"] is None:
                        assert f["meas"][key] == pytest.approx(s["first"], rel=1e-3) and why is None and not weak
                        far = [C.reach(mag, i, feed, fr, math.radians(a)) for a in (s["first"] + 0.1, s["last"] - 0.1, s["last"] + 0.1)]
                        assert far[0] == far[1] == math.inf and far[2] < 1.0, (mag, i, feed, fr, far)
                        assert f"against {1e3 * fr:.1f} mN·m the coil let go at rest runs from the angle shown up to {s['last']:.0f}°" in ap
                        last += 1
                        continue
                    assert f["meas"][key] is None and s["first"] is s["last"] is None
                    want = "weak" if weak else {"leads": "back", "brush90": "fro", "brush180": "other"}.get(feed, "stops")
                    assert s["why"] == want and english(why) == english(WD.SAY[want]), (mag, i, feed, fr, s)
                    assert f"against {1e3 * fr:.1f} mN·m there is no such angle: the coil {english(WD.WHY[want])}" in ap, (mag, i, feed, fr)
                    if want == "stops":  # it moves from the best angle, and stands within a turn
                        best = [C.reach(mag, i, feed, fr, math.radians(a)) for a in range(30, 121, 5)]
                        assert 0.0 < max(best) < 1.0, (mag, i, feed, fr)
                    seen[want] = seen.get(want, 0) + 1
                assert ("let go beyond it, the coil gathers too little speed" in ap) == (last > 0) and "—" not in ap, (mag, i, feed)
    assert set(seen) == {"weak", "stops", "back", "fro", "other"}
    assert {k: english(v) for k, v in WD.WHY.items()} == {
        "weak": "does not move: the friction is larger than the torque at every angle", "stops": "moves, but stops before a whole turn",
        "back": "does not run: it turns back", "fro": "does not run: to and fro", "other": "is driven the other way"}
    assert {k: english(v) for k, v in WD.SAY.items()} == {"weak": "does not move", "stops": "moves, then stops", "back": "turns back",
                                                          "fro": "to and fro", "other": "the other way"}
    assert max(len(RU[english(v)]) for v in WD.SAY.values()) <= 18  # one line of a phone beside its label
    assert [round(C.starting("40", 3.0, "commutator", f)["last"]) for f in C.FRICTIONS] == [126, 110, 77] and _in_readmes("0.28")
    assert "past 126°, 110° and 77°" in README["en"] and "дальше 126°, 110° и 77°" in README["ru"]  # i18n-ok: README.ru.md's words
    assert C.reach("40", 3.0, "commutator", 0.4e-3, math.pi / 2) == pytest.approx(0.284, abs=1e-3)
    assert [C.starting("40", 1.0, "commutator", f)["why"] for f in C.FRICTIONS] == [None, "stops", "weak"]  # the READMEs' two reasons


def test_the_motor_s_first_turn():
    """The run behind «The model motor starts» and Lab part 3: the first half turn and turn, at 0° nothing without a flick, with one it
    passes; the friction decides. In a run without friction the magnetic work is the kinetic energy: J ω²/2 = I ∫ s dΨ."""
    r = C.run("40", 3.0, "commutator", 0.2e-3, math.pi / 2, 0.0, 0.6)
    half, turn = r.time_at(1.5 * math.pi), r.time_at(2.5 * math.pi)
    assert (round(1e3 * half), round(1e3 * turn)) == (134, 204) and _in_readmes("134", "204")
    q = [C.run("40", 3.0, "commutator", f, math.pi / 2, 0.0, 0.6) for f in (0.1e-3, 0.4e-3)]
    assert (round(1e3 * q[0].time_at(1.5 * math.pi)), round(1e3 * q[0].time_at(2.5 * math.pi))) == (116, 175)
    assert q[1].time_at(1.5 * math.pi) is None and q[1].rest is not None
    still = C.run("40", 3.0, "commutator", 0.2e-3, 0.0, 0.0, 0.6)
    assert still.rest is not None and abs(still.theta[-1]) < 1e-12
    f = C.run("40", 3.0, "commutator", 0.2e-3, 0.0, C.FLICK * DM.RPM, 0.6)
    assert (round(1e3 * f.time_at(math.pi)), round(1e3 * f.time_at(2 * math.pi))) == (115, 180)
    free = C.run("40", 3.0, "commutator", 1e-12, math.pi / 2, 0.0, 0.05)
    th, w = (float(x[0]) for x in free.at([0.05]))
    assert th < math.pi - C.DEAD  # within one segment: the sign −1
    work = -3.0 * (C.torque("40").Psi(th) - C.torque("40").Psi(math.pi / 2))
    assert 0.5 * C.inertia() * w * w == pytest.approx(work, rel=1e-5)
    b = C.ARMATURE
    copper = 10 * 0.164e-6 * COPPER_IACS["density"]
    assert C.inertia() > b["mass"] * (b["width"] ** 2 + b["thick"] ** 2) / 12 + 2 * copper * C.LENGTH * C.HALF_WIDTH ** 2
    assert 1e7 * C.inertia() == pytest.approx(11.6, abs=0.05)


def test_the_winding_held_still():
    """It warms by ρI²/(A²cρ_m), its resistance rising: at 3 A 70 °C within half a minute, as the task sheet says; for a constant
    resistance the time is ΔT over the first rate."""
    t = C.time_to(70.0, 3.0)
    assert 26 < t < 30 and t < 50 / C.warming(3.0)
    assert C.time_to(20.001, 3.0) == pytest.approx(0.001 / C.warming(3.0), rel=1e-5)
    ohm, kg = COPPER_IACS["rho20"] / C.WIRE_AREA, C.WIRE_AREA * COPPER_IACS["density"]  # of a metre
    assert 9 * ohm / (kg * float(np.interp(20.0, *zip(*CU_ETP["cp"])))) == pytest.approx(C.warming(3.0), rel=1e-12)
    assert any("70 °C within half a minute" in english(x) for x in LB.WORKSHEET["bench"])


def test_the_start_s_readouts():
    """The run's numbers from its own angles: the turns since the release, the speed as the angle's change, the torque, the times only
    once they have passed; the drawn forces are those on the sides at that angle, between the computed 5° too."""
    sim, h, _m = _run("motor")
    r, dt = sim.run, 1e-5
    assert h["bench"]["trace"]["turned"][0] == 0.0 and h["bench"]["end"] == pytest.approx(600.0)
    for t in (0.0, 0.05, 0.1340, 0.1342, 0.2035, 0.31):
        sim.advance(t)
        f = sim.frame()[0]
        m, th = f["meas"], float(r.at([t])[0][0])
        assert m["turned"] == pytest.approx((th - math.pi / 2) / (2 * math.pi), abs=1e-4) and f["bodies"]["Ar"]["theta"] == pytest.approx(th, rel=1e-8)
        if t:
            w = float(r.at([t + dt])[0][0] - r.at([t - dt])[0][0]) / (2 * dt)
            assert m["rpm"] == pytest.approx(w * 30 / math.pi, rel=1e-3) and m["rpm"] > 0
        s = C.commutator("commutator").sign(th)
        assert m["i"] == 3.0 * s and m["T"] == pytest.approx(1e3 * 3.0 * s * C.torque("40").dPsi(th), rel=1e-5, abs=1e-6) and m["T"] >= 0.0
        side = C.side_forces("40", math.degrees(th) % 360.0)
        got = np.array([f["bodies"][k]["v"] for k in ("F0", "F1")])
        assert np.abs(got - m["i"] * np.array(side)).max() < 0.02 * 3.0 * np.abs(C.side_forces("40", 90.0)).max(), t
        for key, at in (("t_half", 0.134097), ("t_turn", 0.203525)):
            assert (m[key] is None) == (t < at) and (m[key] is not None or key in f["meas_note"]), (key, t)
        assert m["t_half"] in (None, pytest.approx(134.1, abs=0.05)) and m["turns"] is None
    assert (m["release"], m["flick"], m["brush"]) == (90.0, 0.0, 0.0)


# --- D: the motor lifts a weight --------------------------------------------------------------------------------------------------
def test_the_hoist_against_the_motor_s_line():
    """From the sheet's two points by hand: k = V(I₁ − I₀)/(I₁ω₀ − I₀ω₁), R = (V − kω₀)/I₀. The steady lift: I = (mgr + kI₀)/k
    whatever the voltage, ω = (V − RI)/k; the run tends to it, and its ledger closes."""
    s = H.SHEET
    w0, w1 = s["n0_rpm"] * DM.RPM, s["n1_rpm"] * DM.RPM
    k = s["V"] * (s["I1"] - s["I0"]) / (s["I1"] * w0 - s["I0"] * w1)
    R = (s["V"] - k * w0) / s["I0"]
    assert (H.motor().k, H.motor().R) == pytest.approx((k, R), rel=1e-12) and round(R, 2) == 7.64
    _in_readmes("7.64")
    M = 0.1 * K.G * H.RADIUS
    for U in (5.0, 6.0):
        I = (M + k * s["I0"]) / k
        w = (U - R * I) / k
        r = H.lift(U, 100)
        assert (r.steady.I, r.steady.omega) == pytest.approx((I, w), rel=1e-12)
        assert H.steady_eta(H.motor(), U, 100) == pytest.approx(M * w / (U * I), rel=1e-12)
        assert r.eta == pytest.approx(0.1 * K.G * 0.8 / r.ledger["electrical"], rel=1e-9)
        assert abs(r.ledger["residual"]) < 1e-9 and r.x[-1] == pytest.approx(0.8)
    assert H.motor(20.0).R == pytest.approx(R * (1 + 20 * COPPER_IACS["alpha20"]), rel=1e-12)
    for U in (4.0, 6.0):  # what it just holds
        g = H.greatest_mass(U)
        assert g == pytest.approx(1e3 * k * (U / R - s["I0"]) / (K.G * H.RADIUS), rel=1e-12)
        assert H.motor().steady(U, 0.999e-3 * g * K.G * H.RADIUS).omega > 0
        assert H.motor().steady(U, 1.001e-3 * g * K.G * H.RADIUS) is None


def test_the_efficiencies_and_their_bands():
    """The READMEs' table and bands: from the sheet's rounding at every loss share it leaves open (0 … ``open_shares``), not only from
    «constant or viscous»; the drum's radius beside it. 4 V rests on the loss model most: its band is the widest."""
    want = {4.0: (33.8, 34.6, 12.1, 0, 0), 5.0: (36.6, 41.6, 26.1, 3.3, 0), 6.0: (38.5, 46.3, 35.4, 17.3, 0),
            8.0: (40.8, 52.1, 47.1, 34.8, 20.2), 12.0: (43.1, 57.9, 58.8, 52.3, 43.5)}
    for U, row in want.items():
        got = [100 * H.steady_eta(H.motor(), U, m) for m in MASSES]
        assert got == pytest.approx(row, abs=0.051), (U, got)
        assert all(_in_readmes(f"{x:.1f}") for x in row if x)
    bands = {4.0: (7, 21), 5.0: (22, 34), 6.0: (32, 43)}
    for U, (a, b) in bands.items():
        lo, hi = H.eta_band(U, 100)
        assert (round(100 * lo), round(100 * hi)) == (a, b), (U, lo, hi)
        assert lo < H.steady_eta(H.motor(), U, 100) < hi and f"{a}–{b} %" in README["en"] and f"{a}–{b} %" in README["ru"]
    width = [np.subtract(*H.eta_band(U, 100)[::-1]) / H.steady_eta(H.motor(), U, 100) for U in bands]
    assert width == sorted(width, reverse=True) and width[0] > 1.0
    lo, hi = DM.open_shares(H.SHEET, n=11)
    assert lo == 0.0 and 0 < hi < 1  # a wholly viscous loss does not fit the sheet
    m = H.open_motors()
    assert {round(float(x.loss), 4) for x in m} >= {0.0} and max(x.loss for x in m) > 0.8 * hi
    assert [round(x, 2) for x in H.r_band()] == [7.34, 8.21]
    assert [round(100 * x, 1) for x in H.radius_band(6.0, 100)] == [25.5, 43.3] and _in_readmes("25.5", "43.3")
    r = H.lift(6.0, 100)
    assert (round(100 * r.eta, 1), round(r.time, 2)) == (27.8, 0.96) or (round(100 * r.eta, 1), round(r.time, 2)) == (27.9, 0.96)
    g = [round(H.greatest_mass(U)) for U in (4.0, 5.0, 6.0)]
    assert g == [121, 157, 193] and _in_readmes(*[str(x) for x in g])


def test_what_the_drawer_says_of_the_hoist():
    """The assumed inertia and inductance: doubled they lengthen a lift by up to the printed 9 % (the inertia) and by nothing seen (the
    inductance), the steady state not at all; the supply holds every voltage of the bench on its range."""
    worst = {"J": 0.0, "L": 0.0}
    for U in (4.0, 6.0, 12.0):
        for m in (20, 50, 100):
            r = H.lift(U, m)
            for key, j, q in (("J", 2 * H.J, H.L), ("L", H.J, 2 * H.L)):
                x = DM.hoist(H.motor(), H.RADIUS, 1e-3 * m, H.HEIGHT, U, j, q, g=K.G)
                worst[key] = max(worst[key], x.time / r.time - 1)
                assert x.steady == r.steady
    assert round(100 * worst["J"]) == 9 and worst["L"] < 1e-3
    _s, h, _m = _run("hoist")
    ap = " ".join(english(a) for a in h["approximations"])
    assert "up to 9 % longer" in ap and "7.64 Ω" in ap and "7.34–8.21 Ω" in ap and "7 mm" in ap and "5–9 mm" in ap
    assert "4 to 6 V" in ap and "6 to 24 V" in ap  # what the lab's voltages rest on
    from lfphys.theories.models.instruments_electric import LabSupply  # noqa: PLC0415
    for U in (4.0, 5.0, 6.0, 8.0, 12.0):
        s = LabSupply(H.SUPPLY, H.supply_range(U))
        i = max(H.lift(U, m).I.max() for m in MASSES)
        assert U <= s.V_max and i <= s.I_max, (U, i)


def test_the_hoist_s_run():
    """The world: the meters' displays four times a second, the first after a quarter; the weight up at the end; a weight too heavy
    stays; the energy adds up on the way."""
    sim, h, msgs = _run("hoist")
    assert all(_ok(c) for c in _checks(msgs).values())
    sim.advance(0.2)
    f = sim.frame()[0]
    assert f["meas"]["I_A"] is None and f["readings"]["AM"] == "—" and f["meas"]["time"] is None
    sim.advance(sim.end)
    f = sim.frame()[0]
    assert f["meas"]["x"] == pytest.approx(80.0, abs=1e-6) and f["meas"]["time"] == pytest.approx(0.956, abs=5e-4)
    assert f["meas"]["I_A"] == pytest.approx(0.448, abs=1.1e-3)
    assert f["meas"]["W"] / f["meas"]["E"] == pytest.approx(1e-2 * f["meas"]["eta"], rel=2e-3)
    i = f["circuit"]["i"]                                                # the voltmeter's own current goes through the ammeter
    assert i["AM"] == -i["GS"] == pytest.approx(i["M"] + i["VM"], abs=1.1e-9) and i["M"] > 0 and 0 < i["VM"] < 1e-6
    kinds = [m["kind"] for m, _b in msgs if m["type"] == "event"]
    assert kinds == ["off", "end"]
    s2, _h, m2 = _run("hoist", voltage=4.0, mass_g=200)
    f = _rows(s2)[0]
    assert f["meas"]["x"] == 0.0 and f["meas"]["time"] is None and f["meas"]["I"] == pytest.approx(4.0 / H.motor().R, rel=1e-4)
    assert all(_ok(c) for c in _checks(m2).values())
    with pytest.raises(Refusal):
        _run("hoist", mass_g=70)
    shown = [x["shown"] for x in (_run("hoist", voltage=5.0)[1]["bench"],)][0]
    assert [round(a, 9) for a, _ in shown] == [0.25 * (j + 1) for j in range(len(shown))]
    now = float(H.lift(5.0, 100).at(np.array([0.25]))[0][0])  # the current falls while the motor speeds up: the display is behind it
    assert 0.005 < shown[0][1] - now < 0.03, (shown[0], now)
    # «gets through 80 % of a change in 0.1 s»
    from lfphys.theories.models.instruments_electric import Multimeter  # noqa: PLC0415
    t = np.linspace(0.0, 0.5, 501)
    r = Multimeter("fluke_87v").read_dc(t, np.where(t > 0.15, 0.5, 0.0), at=0.25, quantity="A", terminal="A", y0=0.0)
    assert r.shown == pytest.approx(0.4, abs=2e-3) and "80 % of a change in 0.1 s" in english(LB.INSTRUMENTS["amps"]["error_note"])


def test_the_hoist_s_readouts():
    """The bench's numbers at 6 V and 100 g: the thread's speed is the height's change and the drum's turn, which winds the thread up
    on the side where it hangs (the left edge: clockwise); the bands, the curves of the steady lift in the units they are drawn in."""
    sim, h, _m = _run("hoist")
    b, r, dt = h["bench"], sim.run, 1e-5
    for x_mm in (2.0, 300.0, 700.0):
        t = float(np.interp(1e-3 * x_mm, r.x, r.t))
        sim.advance(t)
        f = sim.frame()[0]
        m, x = f["meas"], float(r.at(t)[2])
        v = float(r.at(t + dt)[2] - r.at(t - dt)[2]) / (2 * dt)
        assert m["x"] == pytest.approx(100 * x, rel=1e-4) and m["v"] == pytest.approx(100 * v, rel=1e-3)
        assert f["bodies"]["W"]["d"] == [0.0, pytest.approx(x, rel=1e-5)]
        phi = f["bodies"]["D"]["phi"]
        assert phi == f["bodies"]["Di"]["phi"] and phi < 0.0
        assert math.cos(-x / H.RADIUS - phi) == pytest.approx(1.0, abs=1e-9)  # the same place of the drum, its whole turns aside
        if x_mm == 2.0:  # the thread's edge of the drum, at −r on the left: an angle φ carries it by −r φ, up by what the weight went
            edge = np.array([-H.RADIUS, 0.0])
            way = np.array([math.cos(phi) * edge[0], math.sin(phi) * edge[0]]) - edge
            assert way[1] == pytest.approx(x, rel=0.02)
    assert (m["eta_lo"], m["eta_s"], m["eta_hi"]) == pytest.approx((32, 35.4, 43), abs=0.5) and b["band"] == [m["eta_lo"], m["eta_hi"]]
    for key, radius in (("eta_r9", 9e-3), ("eta_r5", 5e-3)):  # by hand: the torque of the weight on that drum, on the motor's line
        M, k, R = 0.1 * K.G * radius, H.motor().k, H.motor().R
        i = M / k + H.SHEET["I0"]
        assert m[key] == pytest.approx(100 * M * (6.0 - R * i) / k / (6.0 * i), rel=1e-3), key
    ln = b["lines"]
    assert [float(np.interp(100.0, ln["m"], ln[k])) for k in ("eta", "I", "v")] == pytest.approx([35.4, b["steady"]["I"], b["steady"]["v"]], rel=5e-3)
    assert b["steady"]["v"] == pytest.approx(97.0, abs=1.0) and b["steady"]["eta"] == pytest.approx(35.4, abs=0.06)
    speed = [H.motor().steady(6.0, 1e-3 * g * K.G * H.RADIUS).omega * H.RADIUS for g in (20, 100, 150)]
    assert [round(x, 2) for x in speed] == [1.80, 0.97, 0.44] and _in_readmes("1.80", "0.97", "0.44")  # it depends on the weight too
    assert speed[1] < H.motor().steady(8.0, 0.1 * K.G * H.RADIUS).omega * H.RADIUS  # … and on the voltage
    for g, d in H.DISCS.items():
        assert g == b["hanger"] + sum(d), g
    assert [H.supply_range(U) for U in (4.0, 8.0, 8.5, 12.0)] == ["8V", "8V", "15V", "15V"]


# --- E: the electron beam -----------------------------------------------------------------------------------------------------------
def test_the_beam_in_an_even_field(monkeypatch):
    """The bench's own trace in a uniform field: a circle of 2p/(eB) in T = 2πγm/(eB), the speed from the voltage by the closed
    relativistic form, and electrons turning up for a field towards the viewer (F = q v × B with q < 0)."""
    U, B = 300.0, 1.1e-3
    g = 1 + sc.e * U / (sc.m_e * sc.c ** 2)
    v = sc.c * math.sqrt(1 - 1 / g ** 2)
    assert E.speed(U) == pytest.approx(v, rel=1e-10) and round(1e-6 * v, 2) == 10.27
    monkeypatch.setattr(E, "field", lambda *_a: mf.Uniform((0.0, 0.0, B)))
    E.path.cache_clear()
    try:
        p = E.path(U, 1.5, "north")
        assert p["diameter"] == pytest.approx(2 * g * sc.m_e * v / (sc.e * B), rel=1e-9)
        assert p["turn"] == pytest.approx(2 * math.pi * g * sc.m_e / (sc.e * B), rel=1e-9) and p["closed"]
        assert float(np.cross(-X, np.cross(X, Y))[1]) == 1.0  # x right, y up, z = x × y to the viewer: −e v × B is up
        assert p["r"][5, 1] > E.GUN_Y and p["r"][5, 0] > 0
    finally:
        E.path.cache_clear()


def test_the_coils_and_the_earth():
    """B/I in the middle from the turns' radii by the closed form averaged over the winding's section; the makers' two constants
    beside it; the Earth's part in the bench's frame."""
    c = E.COILS
    x, w = np.polynomial.legendre.leggauss(12)
    R = 0.5 * (c["r_in"] + c["r_out"]) + 0.5 * (c["r_out"] - c["r_in"]) * x
    z = c["spacing"] / 2 + 0.5 * c["width"] * x
    b = 2 * c["turns"] * K.MU0 / 2 * np.einsum("i,j,ij->", w / 2, w / 2, R[:, None] ** 2 / (R[:, None] ** 2 + z[None] ** 2) ** 1.5)
    assert E.constant() == pytest.approx(b, rel=1e-8) and round(1e3 * E.constant(), 4) == 0.7442
    assert (round(1e3 * E.K_TUBE, 3), round(1e3 * E.K_COILS, 3)) == (0.756, 0.743)
    _in_readmes("0.744", "0.756", "0.743", "16.6", "50.4")
    H0, Z0 = E.earth()
    assert (round(1e6 * H0, 1), round(1e6 * Z0, 1)) == (16.6, 50.4)
    assert E.earth_vector(True) == (0.0, -Z0, H0) and E.earth_vector(False) == (0.0, -Z0, -H0)
    f = E.field(2.0, "opposed").B(np.zeros(3))
    assert f == pytest.approx([0, -Z0, H0], abs=1e-12)  # the coils cancel in the middle
    assert E.field(2.0, "reversed").B(np.zeros(3))[2] == pytest.approx(-2 * E.constant() + H0, rel=1e-12)


def test_the_currents_of_the_marks():
    """The READMEs' table: with the axis to the north and to the south; their mean is the current without the Earth's part along the
    axis; at that current the beam passes the mark; the turn's time does not depend on the voltage."""
    want = {("north", 300.0): (2.60, 1.95, 1.55), ("north", 250.0): (2.37, 1.77, 1.42), ("north", 200.0): (2.12, 1.58, 1.26),
            ("south", 300.0): (2.65, 1.99, 1.60), ("south", 250.0): (2.42, 1.82, 1.46), ("south", 200.0): (2.16, 1.63, 1.31)}
    for (a, U), row in want.items():
        got = [E.crossing(U, m, a) for m in (0.06, 0.08, 0.10)]
        assert got == pytest.approx(row, abs=0.0062), (a, U, got)
        assert all(_in_readmes(f"{x:.2f}") for x in row)
        assert E.path(U, got[2], a)["diameter"] == pytest.approx(0.1, abs=1e-6)
    d = [E.crossing(300.0, 0.1, a) for a in ("south", "north")]
    assert (d[0] - d[1]) / 2 == pytest.approx(E.earth()[0] / E.constant(), rel=0.02)
    B = [E.path(U, 1.5, "north")["turn"] for U in (200.0, 300.0)]
    assert B[0] == pytest.approx(B[1], rel=0.01)
    assert not E.path(300.0, 1.12, "north")["closed"] and E.path(300.0, 1.13, "north")["closed"]
    assert not E.path(300.0, 1.17, "south")["closed"] and E.path(300.0, 1.18, "south")["closed"]
    _in_readmes("1.13", "1.18")


def test_which_way_the_beam_turns():
    """The four ways of the coils: the field towards the viewer, the beam up; reversed, down (into the glass at once: the gun is low);
    one coil the wrong way round: hardly bent; the speed is the same everywhere."""
    for a, s in (("north", 1), ("south", 1), ("reversed", -1)):
        sim, h, msgs = _run("beam", coils=a, beam_current=2.0)
        f = _rows(sim)[0]
        P = np.array(f["beam"]["p"])
        assert np.sign(P[8, 1] - P[0, 1]) == s and P[8, 0] > 0 and np.sign(sum(h["bench"]["signs"])) == s
        assert f["beam"]["closed"] == (s > 0) and (f["beam"]["hit"] is None) == (s > 0)
        assert f["meas"]["drift"] < 1e-7 and all(_ok(c) for c in _checks(msgs).values())
    f = _rows(_run("beam", coils="opposed", beam_current=2.0)[0])[0]
    assert f["beam"]["hit"] and f["meas"]["d"] is None and "d" in f["meas_note"] and "T" in f["meas_note"]
    hit = E.path(300.0, 2.0, "opposed")["hit"]
    assert np.linalg.norm(hit) == pytest.approx(E.BULB, abs=1e-6)  # on the bulb's wall, and out of the drawn plane by a centimetre
    assert f["beam"]["hit"] == pytest.approx([1e3 * hit[0], 1e3 * hit[1]], abs=1e-2) and 0.008 < abs(hit[2]) < 0.013
    m = _rows(_run("beam", beam_current=0.0)[0])[0]["meas"]
    assert m["d"] is None and m["U_err"] == 12.5 and m["U87_err"] < 1.5


def test_the_beam_s_readouts():
    """The bench's numbers for every way of the coils: the field in the middle with the Earth's, the time of a turn by it, the force on the
    electron by its size and its direction (−e v × B: to the inside of the circle), the ways of the axis, the coils' drawn radius."""
    H0, Z0 = E.earth()
    for a, bz in (("north", E.constant() * 1.5 + H0), ("south", E.constant() * 1.5 - H0), ("reversed", -E.constant() * 1.5 + H0), ("opposed", H0)):
        sim, h, _m = _run("beam", coils=a)
        f, b = _rows(sim)[0], h["bench"]
        m, d = f["meas"], f["beam"]
        assert m["B"] == pytest.approx(1e3 * math.hypot(bz, Z0), rel=1e-4) and b["north"] == (a != "south"), a
        assert b["coil_r"] == pytest.approx(1e3 * 0.5 * (E.COILS["r_in"] + E.COILS["r_out"])) and (b["bulb"], b["gun"], b["marks"]) == (80.0, -60.0, [20.0, 40.0, 60.0, 80.0, 100.0, 120.0])
        assert b["mark"] == 0.0 and not {"off", "mark", "r"} & set(m)  # Explore has no control of a mark
        v, F0 = np.array(d["v"]), np.array(d["F"])
        assert np.linalg.norm(v) == pytest.approx(m["v"], rel=1e-3) and np.linalg.norm(F0) == pytest.approx(m["F"], rel=2e-3)
        assert abs(v @ F0) < 1e-3 * np.linalg.norm(v) * np.linalg.norm(F0) and m["U"] == 300.0
        P = np.array(d["p"])
        k = int(np.argmin(np.hypot(*(P - d["at"]).T)))
        assert np.hypot(*(P[k] - d["at"])) < 0.02 and v[:2] @ (P[k + 1] - P[k - 1]) > 0.99 * np.hypot(*v[:2]) * np.hypot(*(P[k + 1] - P[k - 1]))
        n = min(k, len(P) - 1 - k)
        bend = P[k + n] - 2 * P[k] + P[k - n]  # towards the inside of the curve
        if a != "opposed":
            assert bend @ F0[:2] > 0.9 * np.hypot(*bend) * np.hypot(*F0[:2]), a
        assert (m["T"] is None) == (d["hit"] is not None) == (m["zg"] is not None), a
        if m["T"]:
            g = 1 / math.sqrt(1 - (1e6 * m["v"] / sc.c) ** 2)
            assert m["T"] == pytest.approx(1e9 * 2 * math.pi * g * sc.m_e / (sc.e * 1e-3 * m["B"]), rel=0.03)
            here = float(np.linalg.norm(E.field(1.5, a).B(1e-3 * np.array([*d["at"], 0.0]))))
            assert m["F"] == pytest.approx(1e15 * sc.e * 1e6 * m["v"] * here, rel=5e-3)  # the drawn place is in the plane, the field there almost along the axis
    more = [_rows(_run("beam", beam_current=i)[0])[0]["meas"]["F"] for i in (1.0, 2.0, 3.0)]
    assert more[2] / more[0] == pytest.approx(3.0, rel=0.05) and more == sorted(more)  # the arrow grows with the field
    sim, h, _m = _run("charge", mark_mm=80.0)
    q = [f["meas"] for f in _rows(sim)]
    assert len(q) == 11 and q[0]["off"] > 0 > q[-1]["off"] and all(x["off"] == pytest.approx(x["d"] - 80.0, abs=1e-3) for x in q)
    assert h["bench"]["mark"] == 80.0 and {(x["mark"], x["r"]) for x in q} == {(80.0, 40.0)}


def test_one_coil_the_wrong_way_round():
    """The opposed coils: nothing of them in the middle, at the gun a field along the radius that pushes the beam out of the plane, by
    the glass 8.4 mm at 300 V and 1.5 A, 17.0 mm at 200 V and 3 A, towards the viewer; read from the frame and said in the drawer."""
    for U, i, z in ((300.0, 1.5, 8.4), (200.0, 3.0, 17.0)):
        sim, h, _m = _run("beam", coils="opposed", anode=U, beam_current=i)
        f = _rows(sim)[0]
        p = E.path(U, i, "opposed")
        assert f["meas"]["zg"] == pytest.approx(z, abs=0.051) == pytest.approx(1e3 * p["hit"][2], abs=0.051)
        own = E.field(i, "opposed").B([[0.0, 0.0, 0.0], [0.0, E.GUN_Y, 0.0]]) - np.array(E.earth_vector(True))
        assert np.abs(own[0]).max() < 1e-12 and abs(own[1][1]) > 0.1 * E.constant() * i > 1e3 * abs(own[1][2])  # along the radius
        push = -np.cross(p["vel"], E.field(i, "opposed").B(np.array(p["at"])))
        assert push[2] > 0 and f["beam"]["F"][2] > 0 and _in_readmes(f"{z:.1f}")
        assert any("cancel in the middle only" in english(a) and "out of the picture's plane" in english(a) for a in h["approximations"])
    for a in ("north", "south"):
        _s, h, _m = _run("beam", coils=a)
        m = _rows(_s)[0]
        assert not any("cancel in the middle" in english(x) for x in h["approximations"]) and m["meas"]["zg"] is None and "zg" in m["meas_note"]


def test_the_positive_charge():
    """The path beside the electrons': a charge +e of the same mass and speed, turned the other way by the same field, and it ends where it
    first meets the glass (the gun is low in the bulb), never beyond it."""
    for a, i in (("north", 1.5), ("south", 3.0), ("reversed", 1.5), ("north", 0.0), ("opposed", 2.0)):
        f = _rows(_run("beam", coils=a, beam_current=i)[0])[0]
        pos, e = f["beam"]["pos"], np.array(f["beam"]["p"])
        P = np.array(pos["p"])
        assert P[0] == pytest.approx(e[0], abs=0.1) and np.hypot(*P.T).max() <= 80.05
        if i:
            n = min(8, len(P) - 1)
            assert np.sign(P[n, 1] - P[0, 1]) == -np.sign(np.interp(P[n, 0], e[:30, 0], e[:30, 1]) - e[0, 1]) or a == "opposed", a
        q = E.path(300.0, i, a, positive=True)
        assert (pos["hit"] is None) == (q["hit"] is None) and q["v"] == E.path(300.0, i, a)["v"]
        if a in ("north", "south") and i:
            assert pos["hit"] == pytest.approx(P[-1], abs=0.2) and np.hypot(*pos["hit"]) == pytest.approx(80.0, abs=0.1) and pos["hit"][1] < -60.0
        if a == "reversed":
            assert pos["hit"] is None and P[:, 1].max() > 0  # it turns up now, and closes as the electrons did
    assert any("+e, with the electron's mass and speed" in english(x) for x in _run("beam")[1]["approximations"])


# --- F: two wires -------------------------------------------------------------------------------------------------------------------
def test_two_wires():
    """Two finite wires: µ₀I₁I₂/(2π)·(√(L² + r²) − r)/r, by hand; one way they attract, against each other they push; the lower one
    feels the Earth's horizontal field upwards when its current goes east; the sensor's steps; the supply's display."""
    for r in (0.004, 0.02):
        want = 4e-7 * math.pi * 400 / (2 * math.pi) * (math.hypot(0.3, r) - r) / r
        assert W.force(20.0, 20.0, r) == pytest.approx(want, rel=1e-8) and W.force(20.0, -20.0, r) == pytest.approx(-want, rel=1e-8)
        assert W.infinite(20.0, 20.0, r) == pytest.approx(2e-7 * 400 * 0.3 / r, rel=1e-8)
    assert W.force(20.0, 20.0, 1e-3 * 2.001) / W.infinite(20.0, 20.0, 1e-3 * 2.001) == pytest.approx(1.0, abs=0.007)
    f = [1e3 * W.force(20.0, 20.0, 1e-3 * r) for r in (4, 5, 10, 20)]
    assert [round(x, 2) for x in f] == [5.92, 4.72, 2.32, 1.12] and _in_readmes("5.92", "4.72", "2.32", "1.12")
    H0 = E.earth()[0]
    up = float(np.cross(Y, H0 * -X) @ Z)  # y (into the screen) is the east, so north is −x
    assert W.earth(20.0) == pytest.approx(20 * 0.3 * up, rel=1e-9) and up > 0
    assert [round(1e3 * W.earth(i), 3) for i in (12.0, 20.0)] == [0.060, 0.100]
    assert W.sensor(4.7249e-3) == {"shown": pytest.approx(4.72e-3), "over": False} and W.sensor(-4.726e-3)["shown"] == pytest.approx(-4.73e-3)
    assert W.sensor(10.1e-3)["over"] and W.supply_error(20.0) == pytest.approx(0.34, abs=1e-9)
    with pytest.raises(Refusal):
        _run("wires", distance_mm=2.0)


def test_the_wires_worlds():
    """What is drawn: the forces on both wires towards each other (or apart), equal; the field's lines along B; both currents reversed:
    the pull stays, the Earth's part changes sign."""
    for cur, s in (("same", 1), ("opposite", -1)):
        sim, h, msgs = _run("wires", currents=cur)
        f = _rows(sim)[0]
        b = f["bodies"]
        assert b["FB"]["v"][1] == -b["FA"]["v"][1] and np.sign(b["FB"]["v"][1]) == s  # FB: on the lower wire, up is towards the other
        assert b["A"]["i"] == b["As"]["i"] == 20.0 and b["Bw"]["i"] == b["Bs"]["i"] == 20.0 * s
        assert all(_ok(c) for c in _checks(msgs).values()) and f["meas"]["F"] == pytest.approx(s * 4.721, abs=1e-3)
        fld = W.section_field(b["A"]["i"], b["Bw"]["i"], 5e-3)
        for z, i in ((5e-3, b["A"]["i"]), (0.0, b["Bw"]["i"])):  # clockwise round a current away from the viewer: down at its right
            assert np.sign(fld.B([[1e-3, 0.0, z]])[0][2]) == -np.sign(i)
        lines = h["bench"]["lines"]
        assert 8 <= len(lines) <= 24
        for p in lines:
            q = 1e-3 * np.array(p)
            k = len(q) // 2
            mid, d = 0.5 * (q[k] + q[k - 1]), q[k] - q[k - 1]
            B = fld.B([[mid[0], 0.0, mid[1]]])[0][[0, 2]]
            assert d @ B > 0.95 * np.hypot(*d) * np.hypot(*B)
    a, b = (_rows(_run("pair", currents=c)[0])[-1]["meas"] for c in ("same", "back"))
    assert a["F"] == pytest.approx(b["F"], rel=1e-9) and a["Fe"] == -b["Fe"] > 0
    assert 0.5 * (a["Fs"] + b["Fs"]) == pytest.approx(a["F"], abs=0.006)


def test_the_wires_readouts():
    """The two wires' numbers and curves at 20 A and 5 mm, for the three ways of the currents: the sensor feels the other wire's pull
    and, in Lab work, the Earth's; the curve is that of these two currents; the scale and its zero."""
    fe = 1e3 * W.earth(20.0)
    for c, s, e in (("same", 1, 1), ("back", 1, -1), ("opposite", -1, -1)):
        sim, h, _m = _run("wires", currents=c, on_sensor=True, zero_mm=0.2)
        m, b = _rows(sim)[0]["meas"], h["bench"]
        assert (m["F"], m["Fi"]) == pytest.approx((s * 4.721, s * 4.8), abs=1e-3) and m["ratio"] == pytest.approx(4.721 / 4.8, abs=1e-3)
        assert m["Fe"] == pytest.approx(e * fe, rel=1e-3) and m["Fs"] == pytest.approx(s * 4.721 + e * fe, abs=0.0051), c
        assert (m["r"], m["scale"], m["dia"], m["cur"]) == pytest.approx((5.0, 2.8, 2.0, 20.0)) and b["i"][0] * b["i"][1] == s * 400.0
        for r, f in ((5.0, 4.721), (20.0, 1.12)):
            assert np.interp(r, b["curve"]["r"], b["curve"]["F"]) == pytest.approx(s * f, abs=0.03), (c, r)
            assert np.interp(r, b["curve"]["r"], b["curve"]["Fi"]) == pytest.approx(s * 24.0 / r, abs=0.05), (c, r)
        assert 1.0 < 1e3 * b["F_max"] / 5.92 < 1.2 and (b["r"], b["L"], b["d"]) == (5e-3, 0.30, 2e-3)
    assert "Fe" not in {x["id"] for x in _run("wires")[1]["measurables"]} and _rows(_run("wires")[0])[0]["meas"]["Fs"] == pytest.approx(4.72)


def test_what_the_drawer_says_of_the_wires():
    """The leads left out: 0.2 m straight up from the upper wire's ends; the magnets' field is not there; the force on the lower
    wire's own upright leads has no vertical part."""
    for r, p in ((0.005, 5), (0.020, 13)):
        low = mf.Filament([(0, -0.15, 0), (0, 0.15, 0)], 1.0)
        up = mf.Filament([(0, -0.15, r + 0.2), (0, -0.15, r), (0, 0.15, r), (0, 0.15, r + 0.2)], 1.0)
        got = float(mf.force_on_current(low, up).F[2]) / W.force(1.0, 1.0, r) - 1
        assert round(-100 * got) == p, (r, got)
    _s, h, _m = _run("pair")
    ap = " ".join(english(a) for a in h["approximations"])
    assert "take 5 % off at 5 mm and 13 % at 20 mm" in ap and "±0.34 A" in ap and "16.6 µT" in ap
    assert "2 mm»" in english(LB.WORKSHEET["bench"][4]) and "«Wire diameter: 1 mm»" in english(LB.WORKSHEET["bench"][4])


# --- B: the conductor swing -------------------------------------------------------------------------------------------------------------
def test_the_swing():
    """One remanence, set at the 50 mm pole pieces on the stored table and inside the maker's 1.0–1.3 T, gives the 20 mm ones within
    2 %; at rest the force along the arc is the weight's part; the small free swing's period; which way it goes: a current into the
    screen, the field up: into × up = to the left or right by the frame of the drawing."""
    assert round(K.br_3b(), 2) == 1.12 and K.BR_3B_BAND[0] < K.br_3b() < K.BR_3B_BAND[1] and _in_readmes("1.12")
    a, b = float(S.per_ampere(0.0, 20)), K.sheet_slope(20)
    assert (round(1e3 * a, 2), round(1e3 * b, 2)) == (3.99, 3.95) and _in_readmes("3.99", "3.95")
    for i in (0.5, 1.0, 2.0, 6.0, -1.0):
        p = S.rest(i)
        assert i * float(S.per_ampere(p)) == pytest.approx(K.SWING["m"] * K.G * math.sin(p), rel=1e-8) and np.sign(p) == np.sign(i)
    x = [1e3 * K.SWING["s"] * math.sin(S.rest(i)) for i in (0.5, 1.0, 2.0, 6.0)]
    assert [round(v, 1) for v in x] == [10.1, 13.6, 17.0, 23.5] and _in_readmes("10.1", "13.6", "17.0", "23.5")
    # the drawing's frame: right, into the screen, up (X, Y, Z): I along +Y in B along +Z is pushed to +X (right, out of the magnet)
    assert np.cross(Y, Z) == pytest.approx(X)
    sim, h, msgs = _run("swing")
    assert all(_ok(c) for c in _checks(msgs).values())
    for t, s in ((6.9, 1), (26.9, -1)):
        sim.advance(t)
        f = sim.frame()[0]
        assert np.sign(f["meas"]["I"]) == np.sign(f["meas"]["x"]) == np.sign(f["bodies"]["F"]["v"][0]) == s
        assert f["bodies"]["W"]["theta"] * s > 0
    sol, _c = S.run([(0.0, 1e-3)], 4.0)
    t = np.linspace(0.5, 4.0, 7001)
    y = sol(t)[0] - S.rest(1e-3)
    z = t[1:][(y[:-1] < 0) & (y[1:] >= 0)]
    w = 2 * math.pi / S.period()
    k = float(S.per_ampere(1e-4) - S.per_ampere(-1e-4)) / 2e-4 * 1e-3 / (K.SWING["m"] * K.SWING["s"])
    assert np.diff(z).mean() == pytest.approx(2 * math.pi / math.sqrt(w * w - S.BETA ** 2 - k), rel=2e-3)


def test_the_swing_s_readouts():
    """The swing's frames: the force along its path by the current and the place, its arrow along the arc (to the right and up on the
    right), its share of the middle's force; the magnet's drawn sizes are those of the solved one."""
    sim, h, _m = _run("swing")
    for t in (4.0, 9.0, 14.0, 21.5, 26.9):
        sim.advance(t)
        f = sim.frame()[0]
        m, th = f["meas"], f["bodies"]["W"]["theta"]
        per = float(S.per_ampere(th))
        assert m["F"] == pytest.approx(1e3 * m["I"] * per, rel=1e-3) and m["x"] == pytest.approx(1e3 * K.SWING["s"] * math.sin(th), rel=1e-4)
        assert m["field"] == pytest.approx(100 * per / float(S.per_ampere(0.0)), rel=1e-3)
        assert f["bodies"]["F"]["v"] == pytest.approx([1e-3 * m["F"] * math.cos(th), 1e-3 * m["F"] * math.sin(th)], rel=1e-4)
        assert f["bodies"]["F"]["v"][1] > 0  # whichever way it swings the arc rises
    b, k = h["bench"], K.MAGNET_3B
    assert (b["base"], b["iron"], b["wide"], b["inner"], b["gap"]) == tuple(k[x] for x in ("base", "iron", "wide", "inner", "gap"))
    # the current is up after 50 ms: a step seen at the caption's moment is complete
    _sol, cur = S.run([(0.0, 1.0)], 0.2)
    assert (cur(0.025), cur(0.05), cur(0.1)) == pytest.approx((0.5, 1.0, 1.0))
    label = {x["id"]: english(x["label"]) for x in h["measurables"]}
    assert "away from you" in label["I"] and "out of the magnet" in label["x"]


# --- every world, its messages -------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("preset", list(VZ.SCHEMA.presets))
def test_every_preset_runs(preset):
    """Its checks hold; every reading is in the header with a unit; a reading that is missing says why; nothing shown is not a number."""
    sim, h, msgs = _run(preset)
    rows = _rows(sim)
    ids = [m["id"] for m in h["measurables"]]
    assert len(ids) == len(set(ids)) and h["title"] and h["text"] and h["approximations"]
    for f in rows:
        for m in h["measurables"]:
            v = f["meas"].get(m["id"], math.nan)
            if v is None:
                assert m["id"] in f.get("meas_note", {}) or m["id"].endswith("_err"), (preset, m["id"])
            else:
                assert math.isfinite(v), (preset, m["id"])
    c = _checks(msgs)
    assert all(_ok(x) for x in c.values()), [k for k, x in c.items() if not _ok(x)]
    assert json.loads(json.dumps(rows[-1])) == rows[-1]  # plain numbers only


def test_the_checks_can_fail(monkeypatch):
    """A force of the wrong size, a balance that reads the wrong way and a torque that is not the forces' are each marked ✗."""
    real = F.per_ampere
    monkeypatch.setattr(F, "force", lambda y, i, z=0.0: -1.02 * i * real(y, z))
    c = _checks(_run("wire")[2])
    assert not _ok(c["path"]) and _ok(c["reaction"])
    monkeypatch.undo()
    bal = F.balance
    monkeypatch.setattr(F, "balance", lambda y, f, d=0.0: bal(y, -f, d))
    c = _checks(_run("wire")[2])
    assert not _ok(c["reaction"]) and _ok(c["path"])
    monkeypatch.undo()
    monkeypatch.setattr(C, "torque", lambda m: C.DM.CoilTorque.of(C.COIL, mf.Uniform((0.03, 0, 0)).B, n=36))
    assert not _ok(_checks(_run("coil")[2])["path"])
    monkeypatch.undo()
    monkeypatch.setattr(W, "force", lambda a, b, r: 1.001 * W.infinite(a, b, r))
    assert not _ok(_checks(_run("wires")[2])["path"])


def test_refusals():
    with pytest.raises(Refusal):
        _run("loop", height_mm=5.0)
    for name, bad in (("wires", {"distance_mm": 25.0}), ("beam", {"anode": 100.0}), ("wire", {"current": 9.0})):
        assert VZ.SCHEMA.resolve(name, bad)[1], (name, bad)


# --- the lab ------------------------------------------------------------------------------------------------------------------------------
def _step(step_id):
    return next(s for s in LB.STEPS if s["id"] == step_id)


def _table(step_id, frames):
    """The rows a student has: the instruments' readings (``reads``) of frames, then the columns' own formulas (``expr``)."""
    out = []
    for f in frames:
        row = {}
        for c in _step(step_id)["columns"]:
            if "from" in c:
                assert c["from"] in _step(step_id)["instruments"], c
                v = f["meas"][LB.INSTRUMENTS[c["from"]]["reads"]]
                row[c["id"]] = v if v is not None else math.nan
            else:
                try:
                    row[c["id"]] = expr.evaluate(expr.parse(c["expr"], list(row)), row)[0]
                except expr.Undefined:
                    row[c["id"]] = math.nan
        out.append(row)
    return out


def _lab(step_id, **values):
    """A lab part at one of its points, values by its controls' ids."""
    spec = SPECS[{"torque": "coil"}.get(step_id, f"lab.{step_id}")]
    vals = {**A.defaults(spec), **values}
    p = {}
    for c in spec["controls"]:
        v = vals[c.get("param", c.get("id"))]
        k = c["values"].index(v)
        p |= {q: x[k] for q, x in c["sets"].items()} if "sets" in c else {c["param"]: v}
    sim, h, msgs = _run(spec["preset"], **{**spec.get("fixed", {}), **p})
    assert all(_ok(c) for c in _checks(msgs).values())
    return _table(step_id, _rows(sim, 0.6 if step_id == "motor" else None))


def test_the_lab_s_set_ups():
    """Part 1's ten set-ups are what their names say, by the ruler, the protractor and the balance at 6 A; the hint's 0.19 g and 0.09 g;
    the READMEs' 17 % and 4 % of the loops by the sine; parts 3, 4, 5 and 6 likewise."""
    want = {"w40": (40.0, 90.0, 0.0, 1.70), "w25": (25.0, 90.0, 0.0, 1.26), "up5": (40.0, 90.0, 5.0, 1.605), "up10": (40.0, 90.0, 10.0, 1.31),
            "thin": (40.0, 90.0, 0.0, 1.62), "l90": (20.0, 90.0, 0.0, 0.33), "l30": (20.0, 30.0, 0.0, 0.19), "s90": (10.0, 90.0, 0.0, 0.17),
            "s30": (10.0, 30.0, 0.0, 0.09), "drift": (40.0, 90.0, 0.0, 1.72)}
    assert set(want) == set(LB.SETUPS)
    got = {}
    for key, (L, a, z, g) in want.items():
        q = _lab("balance", setup=key)[-1]
        assert (q["L"], q["a"], q["z"]) == (L, a, z) and q["m"] == pytest.approx(g, abs=0.0051), (key, q["m"])
        got[key] = q
    hint = english(_step("balance")["hint"])
    assert "0.19 g and 0.09 g" in hint and "±0.035 g" in hint and _in_readmes("0.19", "0.09", "17 %", "4 %", "0.035")
    by_sine = [100 * (2 * F.loop_per_ampere("1x40", s, 30.0) / F.loop_per_ampere("1x40", s, 90.0) - 1) for s in ("20", "10")]
    assert [round(x) for x in by_sine] == [17, 4]
    warm = _lab("efficiency", voltage=6.0, wind="warm")[0]["I"], _lab("efficiency", voltage=6.0)[0]["I"]
    assert _run("hoist", warmer=20.0)[0].motor.R == pytest.approx(H.motor().R * (1 + 20 * COPPER_IACS["alpha20"])) and warm[0] <= warm[1]
    c = {x.get("id", x.get("param")): x for x in _step("efficiency")["controls"]}["wind"]
    assert c["sets"]["warmer"] == [0.0, 20.0] and "20 K" in english(c["labels"][1])


def test_the_instruments_errors():
    """What the bench's instruments say of themselves: the declared errors are those of the texts beside them, the ones read from a frame
    those of the makers' figures."""
    ins, text = LB.INSTRUMENTS, {k: english(v["error_note"]) for k, v in LB.INSTRUMENTS.items()}
    for key, div, err in (("rule_l", 1, 0.5), ("protractor", 1, 1), ("rule_z", 1, 0.5), ("coil_angle", 5, 1), ("arm", 1, 0.5), ("release", 5, 1),
                          ("brushes", 5, 1), ("counted", 0.05, 0.05), ("stopwatch", 0.01, 0.2), ("tape", 0.1, 0.2), ("mark", 1, 0.5), ("sensor", 0.01, 0.01),
                          ("scale", 0.2, 0.1), ("micrometer", 0.01, 0.007)):
        assert (ins[key]["division"], ins[key]["error"]) == (div, err), key
    assert ins["stopwatch"]["error"] == H.STOPWATCH and 0.007 == pytest.approx(math.hypot(0.004, 0.005), abs=7e-4)  # a class 1 micrometer
    m = _rows(_run("charge")[0])[0]["meas"]
    assert f"±{m['U_err']:g} V" in text["anode_own"] and m["U_err"] == 0.025 * 500
    r = _rows(_run("balance")[0])[0]["meas"]
    assert r["m_err"] == pytest.approx(0.035) and "±0.03 g" in text["balance"]
    p = _rows(_run("pair")[0])[-1]["meas"]
    assert p["I_err"] == pytest.approx(0.34) and "1.7 % at 20 A" in text["supply_amps"]
    assert "+ is a current towards you" in text["ammeter"]


def test_the_references_words():
    """How a law's computed value is explained: B where the wire is, the effective length and the slope over the magnets' length."""
    for key, b, leff, per in (("w40", 63.3, 43.9, 69.5), ("w25", 62.8, 32.9, 82.7), ("up5", 59.5, 44.1, 65.6), ("up10", 48.2, 44.6, 53.8)):
        how = english(LB.lab_reference("balance", {}, {}, f"slope_{key}")["how"])
        assert f"{b:.1f} mT, so an effective length of {leff:.1f} mm" in how and f"reads as {per:.1f} mT" in how, (key, how)


def test_the_task_sheet():
    """The table's rows are said, and a part's angles are set for them; the bench text's figures are the bench's."""
    pr = [english(x) for x in LB.WORKSHEET["procedure"]]
    assert LB.WORKSHEET["record_rows"] == 14 and pr[0].startswith("The table of each part has 14 rows") and "copy that page" in pr[0]
    assert "every 15° from 0° to 180°" in pr[2] and "every 30° from 0° to 360°" in pr[2]
    assert max(180 // 15, 360 // 30) + 1 <= LB.WORKSHEET["record_rows"]
    lab = {s["id"]: {c.get("id", c.get("param")): c["values"] for c in s.get("controls", [])} for s in LB.STEPS}
    assert "at 5 mm measure the force at five currents, at 20 A at seven distances" in pr[6]
    assert len(WD.WiresSteps.steps({})) == 5 and WD.WiresSteps.steps({})[-1] == 20.0 and len(lab["pair"]["distance_mm"]) == 7
    assert "with the brushes at 45°, 90° and 180°" in pr[3] and lab["motor"]["br"] == ["0", "45", "90", "180"] and lab["motor"]["release"] == [90.0, 50.0, 30.0, 0.0]
    assert "90°, 50°, 30° and 0°" in english(_step("motor")["goal"])
    bench = " ".join(english(x) for x in LB.WORKSHEET["bench"])
    for x in ("1.63 mm and 0.376 mm", "loops of 1 and 2 cm", "10 turns on a former of 44 × 30 × 12 mm", "an arm of 50 mm", "7 mm radius (assumed)", "two coils of 124 turns",
              "marks every 20 mm", "0.30 m", "passes 70 °C within half a minute"):
        assert x in bench, x
    assert 25 < C.time_to(70.0, 3.0) < 30 and E.COILS["turns"] == 124 and C.TURNS == 10


def test_lab_1_the_wire():
    """Every way of part 1 through its own columns: the slope for each set-up, B by it over the magnets' length for both ways they
    stand, the loops' sine, the balance's drift that a line through the origin takes into the slope and a free line leaves in its
    intercept."""
    want = {"w40": 2.78, "w25": 2.07, "up5": 2.62, "up10": 2.15}
    for setup, s in want.items():
        r = _lab("balance", setup=setup)
        got = slope0([q["I"] for q in r], [q["F"] for q in r])
        assert got == pytest.approx(s, abs=0.012), (setup, got)
        ref = LB.lab_reference("balance", {}, {}, f"slope_{setup}")
        assert ref["value"] == pytest.approx(s, abs=0.0051) and ref["kind"] == "engine"
    assert {w["reference"] for w in _step("balance")["laws"]} == {f"slope_{k}" for k in want}
    a, b = _lab("balance", setup="w40")[-1], _lab("balance", setup="w25")[-1]
    assert (a["B"], b["B"]) == pytest.approx((69.5, 82.7), abs=0.3) and (a["L"], b["L"]) == (40.0, 25.0)
    back = _lab("balance", setup="w40", set_way="into")[-1]
    assert back["I"] == pytest.approx(-6.0, abs=0.011) and back["F"] == pytest.approx(-a["F"], abs=1e-9)  # the slope stays
    l90, l30 = _lab("balance", setup="l90")[-1], _lab("balance", setup="l30")[-1]
    assert l30["a"] == 30.0 and l30["Bs"] / l90["Bs"] == pytest.approx(1.17, abs=0.04)  # by the sine 17 % too much
    r = _lab("balance", setup="drift")
    k0 = slope0([q["I"] for q in r], [q["F"] for q in r])
    k1, c1 = np.polyfit([q["I"] for q in r], [q["F"] for q in r], 1)
    assert k0 > 2.82 and k1 == pytest.approx(2.78, abs=0.012) and c1 == pytest.approx(0.02 * K.G, abs=0.04)
    t = _lab("balance", setup="thin")
    assert t[-1]["F"] / a["F"] == pytest.approx(1 - 0.046, abs=0.004) and t[0]["F"] == pytest.approx(_lab("balance", setup="w40")[0]["F"], abs=0.06)


def test_lab_2_the_torque():
    """Part 2's torque from the balance under the arm is the torque shown, to the balance's step on 50 mm."""
    r = _lab("torque")
    assert len(r) == 73 and [q["th"] for q in r[:3]] == [0.0, 5.0, 10.0]
    for q, f in zip(r, _rows(_run("coil")[0])):
        assert q["M"] == pytest.approx(f["meas"]["T"], abs=0.0026) and q["s"] == pytest.approx(math.sin(math.radians(q["th"])), abs=1e-12)
    assert max(r, key=lambda q: q["M"])["th"] in (90.0, 270.0) and min(q["M"] for q in r) >= 0
    leads = _lab("torque", set_feed="leads")
    assert sum(q["M"] for q in leads[:-1]) == pytest.approx(0.0, abs=0.02) and min(q["M"] for q in leads) < -1.1


def _runs(n):
    """What a run came to: 1 it runs, -1 the other way, 0 it stands within half a turn."""
    assert abs(n) < 0.5 or abs(n) > 3
    return 0 if abs(n) < 0.5 else int(math.copysign(1, n))


def test_lab_3_the_motor():
    """Which of part 3's 32 ways run, as the READMEs say it: at rest from 90° and 50°, flicked from all four; brushes at 45° (their gap from
    30° to 60°): at rest from 90° only, flicked from all four, more slowly; at 90° from nowhere; at 180° from 90° the other way, from the
    others not a fifth of a turn. A hand's degree at the release and at the brushes changes none of it."""
    A4 = (90.0, 50.0, 30.0, 0.0)
    want = {("none", "0"): (1, 1, 0, 0), ("flick", "0"): (1, 1, 1, 1), ("none", "45"): (1, 0, 0, 0), ("flick", "45"): (1, 1, 1, 1),
            ("none", "90"): (0, 0, 0, 0), ("flick", "90"): (0, 0, 0, 0), ("none", "180"): (-1, 0, 0, 0), ("flick", "180"): (-1, 0, 0, 0)}
    n = {}
    for (p, b), row in want.items():
        for a, w in zip(A4, row):
            q = _lab("motor", release=a, push=p, br=b)[0]
            assert (q["a"], q["f"], q["b"]) == (a, 200.0 if p == "flick" else 0.0, float(b))
            n[a, p, b] = q["n"]
            assert _runs(q["n"]) == w, (a, p, b, q["n"])
    assert n[0.0, "none", "0"] == n[50.0, "none", "45"] == n[90.0, "none", "90"] == 0.0  # no contact there
    assert all(0 < n[a, "flick", "45"] < n[a, "flick", "0"] for a in A4) and n[90.0, "none", "45"] < n[90.0, "none", "0"]
    assert all(abs(n[a, p, "180"]) < 0.2 for a in A4[1:] for p in ("none", "flick"))
    ct = C.torque("40")
    for (p, b), row in want.items():
        for a, w in zip(A4, row):
            for da in (-1.0, 1.0):
                for db in (-1.0, 1.0):
                    r = DM.rotor_run(ct, C.inertia(), 0.2e-3, 3.0, commutator=DM.Commutator(C.DEAD, math.radians(float(b) + db)), theta0=math.radians(a + da),
                                     omega0=(C.FLICK if p == "flick" else 0.0) * DM.RPM, t_end=0.6)
                    last = r.rest["theta"] if r.rest else float(r.theta[-1])
                    assert _runs((last - math.radians(a + da)) / (2 * math.pi)) == w, (a + da, p, float(b) + db)


def test_lab_4_the_efficiency():
    """Part 4: the efficiency from the meters' last displays and the clock is near that of the whole lift, below the steady one; the
    best weight; the warm motor's is lower; with the stopwatch's 0.2 s it is known no better than the lift is long."""
    for U in (5.0, 6.0):
        r = _lab("efficiency", voltage=U, mass_g=100)[0]
        run = H.lift(U, 100)
        assert (r["U"], r["h"], r["m"]) == (pytest.approx(U, abs=2e-3), 80.0, 100.0) and r["t"] == pytest.approx(run.time, rel=1e-4)
        assert run.eta < 1e-2 * r["eta"] < H.steady_eta(H.motor(), U, 100)  # the start takes more current than the last display
        assert r["eta"] == pytest.approx(100 * r["A"] / r["E"], rel=1e-9) and r["A"] == pytest.approx(0.1 * K.G * 0.8, rel=1e-5)
    assert _lab("efficiency", voltage=6.0, wind="warm")[0]["eta"] < _lab("efficiency", voltage=6.0)[0]["eta"]
    got = _lab("efficiency", voltage=6.0)[0]["eta"]  # the READMEs' «the student finds»
    assert _in_readmes(f"{got:.1f} %", "27.9 %", "35.4 %")
    e = {m: _lab("efficiency", voltage=5.0, mass_g=m)[0]["eta"] for m in (20, 50, 100, 150)}
    assert max(e, key=e.get) == 50
    assert math.isnan(_lab("efficiency", voltage=5.0, mass_g=200)[0]["t"])


def test_lab_5_the_charge():
    """Part 5: at the position nearest to the mark the columns give e/m; by the tube's sheet north and south, their mean 3.7 % low, by
    the coils' sheet 0.4 % low; the reference says the same; the supply's voltmeter ±12.5 V."""
    em = {}
    for a in ("north", "south"):
        x1, x2, y = [], [], []
        for U in (200.0, 250.0, 300.0):
            for m in (60.0, 80.0, 100.0):
                spec = _rows(_run("charge", anode=U, mark_mm=m, coils=a)[0])
                k = min(range(11), key=lambda j: abs(spec[j]["meas"]["off"]) if spec[j]["meas"]["off"] is not None else 1e9)
                q = _table("charge", spec)[k]
                assert abs(spec[k]["meas"]["off"]) < 0.8 and q["r"] == m / 2 and q["Uo"] == U and spec[k]["meas"]["U_err"] == 12.5
                x1.append(q["x1"]), x2.append(q["x2"]), y.append(q["y"])
                assert q["em"] == pytest.approx(q["y"] / q["x1"], rel=1e-3)
        em[a] = slope0(x1, y) / 10, slope0(x2, y) / 10
    want = {"north": (1.735, 1.794), "south": (1.652, 1.708)}
    for a, row in want.items():
        assert em[a] == pytest.approx(row, rel=0.006), (a, em[a])
        exact = [1e-11 * LB.em_reading(a, k) for k in (E.K_TUBE, E.K_COILS)]
        assert exact == pytest.approx(row, abs=6e-4)
    # why the coils' sheet comes nearer: its constant is right, the tube's is not; what is left is the field's fall over the circle
    off = [100 * (k / E.constant() - 1) for k in (E.K_TUBE, E.K_COILS)]
    assert off == pytest.approx([1.58, -0.12], abs=0.02) and 100 * ((E.constant() / E.K_TUBE) ** 2 - 1) == pytest.approx(-3.1, abs=0.05)
    true = 100 * (0.5 * sum(LB.em_reading(a, E.constant()) for a in ("north", "south")) / E.EM - 1)
    assert true == pytest.approx(-0.68, abs=0.02) and _in_readmes("0.12 %", "1.6 %", "3.1 %")
    mean = [0.5 * (want["north"][k] + want["south"][k]) for k in (0, 1)]
    assert (round(100 * (mean[0] / 1.7588 - 1), 1), round(100 * (mean[1] / 1.7588 - 1), 1)) == (-3.7, -0.4)
    _in_readmes("1.735", "1.652", "1.794", "1.708", "3.7 %", "0.4 %")
    r = LB.lab_reference("charge", {}, {}, "em")
    assert r["value"] == pytest.approx(17.588, abs=1e-3) and r["kind"] == "accepted"
    how = english(r["how"])
    assert all(s in how for s in ("0.756", "1.735", "1.652", "0.743", "1.794", "1.708", "0.7442"))


def test_lab_6_two_wires():
    """Part 6: k from the slope at seven distances with both directions averaged; one direction only; the scale taken as r; 1 mm
    wires assumed; a zero 0.2 mm too high; what the supply's display leaves open."""
    r = [4.0, 5.0, 6.0, 8.0, 10.0, 15.0, 20.0]
    q = {(c, z): [_lab("pair", distance_mm=d, set_currents=c, zero=z)[-1] for d in r] for c in ("same", "back", "opposite")
         for z in ("true", "off")}
    k = {}
    for key, rows in q.items():
        assert [x["r"] for x in rows] == pytest.approx([d - (0.2 if key[1] == "off" else 0.0) for d in r], abs=1e-9)
        assert {x["I"] for x in rows} == {20.0} and {x["d"] for x in rows} == {2.0}
        k[key] = 10 * slope0([x["x"] for x in rows], [x["F"] for x in rows]) / 10
    ref = LB.lab_reference("pair", {}, {}, "k")["value"]
    assert ref == pytest.approx(1.961, abs=5e-4) and 0.5 * (k["same", "true"] + k["back", "true"]) == pytest.approx(ref, abs=2e-3)
    assert k["same", "true"] - ref == pytest.approx(ref - k["back", "true"], abs=2e-3) and k["opposite", "true"] < -1.8
    x = np.array([[a["F"], b["F"], a["s"]] for a, b in zip(q["same", "true"], q["back", "true"])])
    f = 0.5 * (x[:, 0] + x[:, 1])
    kk = lambda dist: slope0(400 * 300 / dist / 1e4, f)  # noqa: E731
    got = [round(kk(x[:, 2]), 2), round(kk(x[:, 2] + 1.0), 2)]
    assert got == [1.13, 1.57]
    off = 0.5 * (k["same", "off"] + k["back", "off"])
    assert round(off, 2) == 1.88 or round(off, 2) == 1.89
    _in_readmes("1.96", "1.13", "1.57", f"{off:.2f}")
    s, w = _rows(_run("pair")[0])[-1]["meas"], LB.INSTRUMENTS["supply_amps"]
    assert s["I_err"] == pytest.approx(0.34) and w["sigma"] == "I_err" and "1.7 % at 20 A" in english(w["error_note"])
    for a in q["same", "true"]:
        assert a["k"] == pytest.approx(a["F"] / a["x"], rel=1e-9) and a["ks"] == pytest.approx(a["k"] * a["s"] / (a["s"] + a["d"]), rel=1e-9)


def test_the_lab_s_references_are_known():
    for s in LB.STEPS:
        for w in s.get("laws", []):
            r = LB.lab_reference(s["id"], {}, {}, w["reference"])
            assert math.isfinite(r["value"]) and english(r["how"]) and english(r["label"])
        # what the drawer puts before a value tells the part's laws apart (it does not show a law's own label: lab.js computedFor)
        said = [(w["quantity"], w["x"], w["y"], english(LB.lab_reference(s["id"], {}, {}, w["reference"])["label"])) for w in s.get("laws", [])]
        assert len(set(said)) == len(said), said
    with pytest.raises(ValueError):
        LB.lab_reference("pair", {}, {}, "slope")


# --- the texts --------------------------------------------------------------------------------------------------------------------------
def test_the_captions_numbers():
    """``viz.FACTS`` from the engine, in the captions, and at the moments the captions stand."""
    f = VZ.FACTS
    x = {i: 1e3 * K.SWING["s"] * math.sin(S.rest(i)) for i in (0.5, 1.0, 2.0, 6.0)}
    assert [round(x[i], 1) for i in x] == [f["rest05"], f["rest1"], f["rest2"], f["rest6"]]
    assert round(x[6.0] / x[1.0], 1) == f["ratio"]
    assert round(100 * float(S.per_ampere(S.rest(6.0)) / S.per_ampere(0.0))) == pytest.approx(f["left"], abs=0.5)
    r = C.run("40", 3.0, "commutator", 0.2e-3, math.pi / 2, 0.0, 0.6)
    assert (round(1e3 * r.time_at(1.5 * math.pi)), round(1e3 * r.time_at(2.5 * math.pi))) == (f["half"], f["turn"])
    p = E.path(300.0, f["close"], "north")
    assert p["closed"] and not E.path(300.0, f["close"] - 0.01, "north")["closed"] and round(1e3 * p["diameter"]) == f["close_mm"]
    assert round(E.crossing(300.0, 0.10), 2) == pytest.approx(f["at100"], abs=0.006) and round(E.crossing(300.0, 0.06), 2) == f["at60"]
    assert round(1e9 * E.path(300.0, E.crossing(300.0, 0.10), "north")["turn"], 1) == f["ns"]
    text = {rec["id"]: [(c["at"], english(c["text"])) for c in rec["captions"]] for rec in VZ.RECORDINGS}
    for (t, i), (at, s) in zip(WD.SwingSimulation.STEPS, text["swing"][1:]):
        assert at - t == pytest.approx(0.2) and f"{abs(i):g} A" in s
    sweep = dict(text["sweep"])
    cur = lambda at: WD.SweepSimulation.I_END * at / WD.SweepSimulation.T_END  # noqa: E731
    assert cur(3.5) > 0.3 and cur(11.3) == pytest.approx(f["close"], abs=0.01) and cur(15.5) == pytest.approx(f["at100"], abs=0.01)
    assert cur(26.0) == pytest.approx(f["at60"], abs=0.01) and "1.13 A" in sweep[11.3] and "139 mm" in sweep[11.3]
    start = dict(text["start"])
    slow = 1 / f["slow"]
    th = {at: math.degrees(float(r.at([at * slow])[0][0])) for at in (3.6, 6.0)}
    gap = math.degrees(C.DEAD)
    assert abs(th[3.6] - 180) < gap and 180 + gap < th[6.0] < 270, th  # «the gap cuts the current» stands in the gap
    assert "will take" in start[6.0] and 6.0 * slow < r.time_at(1.5 * math.pi)  # told before the picture has come there
    rec = {q["id"]: q for q in VZ.RECORDINGS}
    assert rec["start"]["speed"] == pytest.approx(slow) and {c["args"]["value"] for c in rec["start"]["script"] if c["cmd"] == "speed"} == {rec["start"]["speed"]}
    assert "electron is negative and turns up" in sweep[3.5] and "positive charge would turn down" in sweep[3.5]
    for i, at in ((1.0, 7.0), (2.0, 12.0)):  # the picture still swings at its tick
        assert "comes to rest" in dict(text["swing"])[at] and f"{i:g} A" in dict(text["swing"])[at]
    assert "134 ms" in start[6.0] and "204 ms" in start[6.0] and "50 times slower" in start[0.0] and "200 turns" in start[17.0]


def test_the_texts_translations():
    """Every number of an English text stands in its Russian one with the decimal comma; no letter of a quantity is translated."""
    num = re.compile(r"\d+(?:[.,]\d+)?")
    for en, ru in RU.items():
        a, b = ({x.replace(",", ".") for x in num.findall(re.sub(r"\{[^}]*\}", "", s))} for s in (en, ru))
        if en == "the thin 28 swg wire":  # the gauge is not in use in Russia: the wire's diameter stands there
            assert b == {f"{1e3 * K.THIN['d']:.2f}"}, ru
            continue
        assert a == b, (en, ru, a ^ b)
        assert set(re.findall(r"\{[^}]*\}", en)) == set(re.findall(r"\{[^}]*\}", ru)), en


def test_every_unit_is_translated():
    """A unit on a screen, in a check or on an instrument has its Russian form (the shared texts' or this world's)."""
    ru = json.loads((HERE.parents[2] / "locales" / "ru.json").read_text(encoding="utf-8")) | RU
    units = {str(i["unit"]) for i in LB.INSTRUMENTS.values()}
    for preset in VZ.SCHEMA.presets:
        _s, h, msgs = _run(preset)
        units |= {english(m.get("unit") or "") for m in h["measurables"]} | {english(c["unit"]) for c in _checks(msgs).values() if c.get("unit")}
    miss = {u for u in units - {"", "%", "°"} if u not in ru}
    assert not miss, miss


def test_the_names_of_the_controls():
    """A choice's name says what it sets: Explore's five conductors, the brushes; «out of the page» is nowhere, the ways are said from the
    reader's place; no bench's own magnet is called by another's size."""
    c = {x.get("id", x.get("param")): x for x in SPECS["force"]["controls"]}["cond"]
    for v, name, a in zip(c["values"], c["labels"], c["sets"]["angle"]):
        t = english(name)
        assert a == {"wire": 90.0, "l90": 90.0, "l60": 60.0, "l30": 30.0, "l0": 0.0}[v] and (v == "wire" or (f"{a:.0f}°" in t if a else "along the field" in t)), t
    assert [english(x) for x in LB.WAY.values()] == ["towards you", "away from you"]
    br = {x.get("id"): x for x in _step("motor")["controls"]}["br"]
    assert [english(x) for x in br["labels"]] == ["in their place", "turned by 45°", "turned by 90°", "turned by 180°"]
    assert RU["in their place"] == "на месте" and RU["The mark"] == "Метка" and RU["Time after the switch is closed"] == "Время после включения"  # i18n-ok: the Russian catalogue's words
    assert _step("torque")["overlays"] == ["lines"]  # Lab work draws no chart of the uniform field: no tick for it


def test_the_physics_of_this_world():
    """The panel «Physics of this world»: every bench names the engine's modules its physics comes from, each with its statement and its
    limits in the catalogue; together the benches of a file name every module that the file takes from the engine."""
    named_by = {}
    for preset, x in VZ.SCHEMA.presets.items():
        sim = _run(preset)[0]
        info = catalogue.describe(sim.engine_modules())
        assert info and len({d["id"] for d in info}) == len(info) == len(sim.engine_modules()), preset
        assert all(d["layer"] in ("core", "theories") and d["statement"] and d["validity"] for d in info), preset
        named_by.setdefault(x["params"]["bench"].split("_")[0], set()).update(d["id"] for d in info)
    turns = "theories.approx.dc_motor"
    assert {k for k, v in named_by.items() if turns in v} == {"coil", "start", "hoist"}
    named_by["motor"] = named_by.pop("coil") | named_by.pop("start")
    assert named_by.pop("sweep") == named_by["beam"]
    assert set(named_by) == {"force", "motor", "hoist", "beam", "wires", "swing"}
    for file, ids in named_by.items():
        tree = ast.parse((HERE.parents[1] / "engine" / f"{file}.py").read_text(encoding="utf-8"))
        took = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom) and (n.module or "").startswith("lfphys."):
                m = n.module.removeprefix("lfphys.")
                if m == "core.data":
                    took |= {f"core.data:{q.name.lower()}" for q in n.names}
                elif (ENGINE / m.replace(".", "/")).is_dir():
                    took |= {f"{m}.{q.name}" for q in n.names}
                else:
                    took.add(m)
        assert took <= ids, (file, took - ids)
    solved = "core.em.magnetostatics"  # the stored tables of the magnets' fields: where a bench stands in one
    assert {k for k, v in named_by.items() if solved in v} == {"force", "motor", "swing"}


def test_the_drawer_s_figures():
    """The figures in the approximations' texts are the engine's: the commutator's gap, the coil, the coils of the beam, the motor's
    sheet, the wire between its clamps."""
    ap = {p: " ".join(english(a) for a in _run(p)[1]["approximations"]) for p in ("wire", "coil", "motor", "hoist", "beam", "swing")}
    c, s = E.COILS, H.SHEET
    assert f"within {math.degrees(C.DEAD):.0f}° of its dead point" in ap["coil"] and _run("coil")[1]["bench"]["dead"] == pytest.approx(math.degrees(C.DEAD))
    assert "10 turns in the grooves of a 44 × 30 × 12 mm former, 27 × 41 mm, in five layers over 10 mm" in ap["coil"]
    assert (C.TURNS, len(C.OFFSETS)) == (10, 5) and 2 * max(C.OFFSETS) == pytest.approx(0.010) and C.AREA == pytest.approx(27e-3 * 41e-3)
    assert f"radii {1e3 * c['r_in']:.1f}–{1e3 * c['r_out']:.1f} mm, {1e3 * c['spacing']:.0f} mm apart" in ap["beam"] and f"({c['turns']} turns each" in ap["beam"]
    assert f"(12 V: {s['n0_rpm']:.0f} turns a minute at {s['I0']:g} A without a load; {s['n1_rpm']:.0f} at {s['I1']:g} A)" in ap["hoist"] and s["V"] == 12.0
    assert f"({1e3 * K.WIRE['d']:.2f} mm): straight and rigid, {200 * K.WIRE['half']:.0f} cm between its clamps" in ap["wire"]
    assert "0.1, 0.2 and 0.4 mN·m (assumed)" in ap["coil"] and [round(1e3 * f, 3) for f in C.FRICTIONS] == [0.1, 0.2, 0.4]
    assert f"a wire of {1e3 * K.SWING['m']:.2f} g on strands of {1e3 * K.SWING['s']:.0f} mm" in ap["swing"]


def test_the_assumed_is_said_where_the_number_stands():
    """The magnets' chosen remanence with its band, the drum's radius and the resistance, the friction, the gun's place, the supply's
    error: each in the drawer of its bench."""
    for preset, needles in (("wire", ("0.20 T", "0.14–0.40 T", "chosen")), ("coil", ("0.14–0.40 T", "assumed")),
                            ("motor", ("0.2 mN·m (assumed)", "no speed is offered")), ("beam", ("assumed", "not computed")),
                            ("swing", ("1.12 T", "1.0–1.3 T", "assumed")), ("thin", ("upper bound",))):
        ap = " ".join(english(a) for a in _run(preset)[1]["approximations"])
        assert all(n in ap for n in needles), (preset, ap)
    k = round(WD._wire_rise())
    assert f"it warms by {k} K at 6 A" in " ".join(english(a) for a in _run("wire")[1]["approximations"])


# --- a private build --------------------------------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def built():
    if not ATLAS_DIR:
        pytest.skip(NO_ATLAS)
    spec = importlib.util.spec_from_file_location("sitelib_s30", HERE.parents[2] / "site" / "sitelib.py")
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
        f = Path(ATLAS_DIR) / V / built["atlases"][aid]["file"]
        man = json.loads(f.read_text(encoding="utf-8"))
        pool = headless.read_pool_file((f.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
        _MAN[aid] = (f, man, pool)
    return _MAN[aid]


def _point(built, aid, **values):
    """A built point's frames."""
    spec = SPECS[aid]
    keys = {c.get("param", c.get("id")) for c in spec["controls"]}
    vals, i = {**A.defaults(spec), **values}, 0
    assert set(vals) == keys, set(vals) ^ keys
    for c in spec["controls"]:
        i = i * len(c["values"]) + c["values"].index(vals[c.get("param", c.get("id"))])
    f, man, pool = _manifest(built, aid)
    p = man["points"][i]
    assert p and p[0], (aid, values)
    msgs = headless.read_stream(gzip.decompress((f.parent / p[0]).read_bytes()), pool=pool)
    return [m for m, _b in msgs if m.get("type") == "frame"]


def test_built_ways_of_the_lab(built):
    """The labs as the built points give them, through the columns' own formulas: part 1's slopes, part 2's torque, part 3's times,
    part 4's efficiency, part 5's e/m, part 6's k — the numbers the READMEs print."""
    for setup, s in {"w40": "2.78", "w25": "2.07", "up5": "2.62", "up10": "2.15"}.items():
        r = _table("balance", _point(built, "lab.balance", setup=setup))
        assert slope0([q["I"] for q in r], [q["F"] for q in r]) == pytest.approx(float(s), abs=0.012) and _in_readmes(s)
    r = {q["th"]: q["M"] for q in _table("torque", _point(built, "coil"))}
    assert (r[90.0], r[60.0], r[45.0], r[30.0]) == pytest.approx((1.15, 0.69, 0.34, 0.10), abs=0.006)
    q = _point(built, "lab.motor")[-1]["meas"]
    assert (round(q["t_half"]), round(q["t_turn"])) == (134, 204)
    eta = _table("efficiency", _point(built, "lab.efficiency", voltage=6.0)[-1:])[0]["eta"]
    assert _in_readmes(f"{eta:.1f} %")
    for a, row in {"north": (1.735, 1.794), "south": (1.652, 1.708)}.items():
        x1, x2, y = [], [], []
        for U in (200.0, 250.0, 300.0):
            for m in (60.0, 80.0, 100.0):
                fr = _point(built, "lab.charge", anode=U, mark_mm=m, set_coils=a)
                b = min((f for f in fr if f["meas"]["off"] is not None), key=lambda f: abs(f["meas"]["off"]))
                q = _table("charge", [b])[0]
                x1.append(q["x1"]), x2.append(q["x2"]), y.append(q["y"])
        assert (slope0(x1, y) / 10, slope0(x2, y) / 10) == pytest.approx(row, rel=0.006), a
    k = {}
    for c in ("same", "back"):
        rows = [_table("pair", _point(built, "lab.pair", distance_mm=d, set_currents=c)[-1:])[0] for d in (4.0, 5.0, 6.0, 8.0, 10.0, 15.0, 20.0)]
        k[c] = slope0([x["x"] for x in rows], [x["F"] for x in rows])
    assert 0.5 * (k["same"] + k["back"]) == pytest.approx(1.96, abs=0.006)


@pytest.mark.parametrize("aid", list(SPECS))
def test_built_atlases_end_with_every_check(built, aid):
    f, man, _pool = _manifest(built, aid)
    for i, p in enumerate(man["points"]):
        assert p and p[0], (aid, i)
        last = {}
        for _off, m in protocol.iter_stream(gzip.decompress((f.parent / p[0]).read_bytes()), len(protocol.MAGIC)):
            m = protocol.peek_meta(m)
            if m.get("type") == "check":
                last[m["id"]] = m
        assert last and all(_ok(c) for c in last.values()), (aid, i, [k for k, c in last.items() if not _ok(c)])


def test_built_sizes(built):
    """The budgets: a point under 150 kB, an atlas under 6 MB, the world under 12 MB; the READMEs' total and largest point."""
    total = sum(x["bytes_gz"] for k in built.values() for x in k.values())
    top = 0
    for aid, a in built["atlases"].items():
        _f, man, _pool = _manifest(built, aid)
        assert a["bytes_gz"] < 6e6, aid
        top = max(top, *(p[1] for p in man["points"]))
        # the printed size to half a unit more than its rounding: a header's text or another processor moves some bytes
        x = a["bytes_gz"] / 1e6
        assert any(f"| {v:.2f} |" in README["en"] and f"| {v:.2f} |".replace(".", ",") in README["ru"] for v in (x, x - 0.005, x + 0.005)), (aid, x)
    assert total < 12e6 and top < 150e3 and _in_readmes(f"{total / 1e6:.1f} MB".replace(" MB", "")), (total, top)


def _recorded(built, rid):
    path = Path(ATLAS_DIR) / V / built["recordings"][rid]["file"]
    return [m for m, _b in headless.read_stream(gzip.decompress(path.read_bytes())) if m.get("type") == "frame"]


def test_built_recordings(built):
    """What the captions say, in the frames beside them: the swing's rests before the next step and their directions; the motor's
    second half turn after its caption begins, still in the dead point without a flick, past it with one; the beam closed from
    1.13 A, 100 mm at 15.5 s, 60 mm at 26 s, up from the first."""
    f = VZ.FACTS
    fr = _recorded(built, "swing")
    assert len(fr) == 540
    for t, x, i in ((6.7, f["rest05"], 0.5), (11.7, f["rest1"], 1.0), (16.7, f["rest2"], 2.0), (21.7, f["rest6"], 6.0), (26.9, -f["rest1"], -1.0)):
        m = fr[round(20 * t)]["meas"]
        assert m["I"] == i and m["x"] == pytest.approx(x, abs=0.25), (t, m)
    fr = _recorded(built, "start")
    th = [math.degrees(x["bodies"]["Ar"]["theta"]) for x in fr]
    assert len(fr) == 540 and th[0] == pytest.approx(90.0, abs=1.0) and th[round(20 * 6.7)] >= 268 and th[round(20 * 10.3)] >= 448
    assert max(abs(x) for x in th[round(20 * 13.2):round(20 * 16.8)]) < 1e-6 and th[-1] > 360
    fr = _recorded(built, "sweep")
    d = [x["meas"]["d"] for x in fr]
    assert len(fr) == 270 and fr[1]["beam"]["hit"] and not fr[round(10 * 11.5)]["beam"]["hit"] and fr[round(10 * 10.8)]["beam"]["hit"]
    assert d[155] == pytest.approx(100, abs=1.0) and d[260] == pytest.approx(60, abs=0.6)
    y = np.array(fr[60]["beam"]["p"])[:, 1]
    assert y[-1] > y[0]
