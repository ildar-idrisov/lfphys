# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""r03's apparatus, worlds and screens (RB1 design ``lfphys/sources/explore_RB1_2026-12-14_design.md`` §3; README.md
of this folder).

Fast (always, a tiny geometry): the registry's checks; the apparatus R03-E4 as the design asks (§3.5): a plug of the
wall's material is the plate built without that slit, bit for bit, and the eight configurations' potentials differ only
inside the closed apertures (with their masks), for every closure mode, wall and the window; the closures' heights as
the README states them (a mask of the wall's material, the other plug's W and V, the window's V_B); the null test (the
closures applied to the initial wave, one potential: |κ| < 10⁻¹³ near and far, C4's common end); a family of the eight
closures with its companions ends at one time (1.1 × the slowest run's time) with every check ✓, and the run in time on
r12's bench gives the same κ; independent routes to what a point shows (review R-W3, W3-7): the screen's κ from the
runs' raw fluxes over the central maximum found by hand, the far field's κ, its largest |κ| over |θ| ≤ 30°, the
connected amplitudes and the energy-integrated far field from the raw line spectra, the stationary recorder's phase on
a known wave, the companion's error at x = 0, the distance route at the screen's own L; the checks that must be able to
fail, on negative cases (a broken mirror, a family ended too early for its leftover, a companion's error above 5 %);
nothing below a threshold is a value (every far-field quantity of the message and the readouts, R-W3, W3-1); the tiny
family's numbers pinned; a line inside a back mask or a light sheet's tail is refused; the resolution rule refuses a
wall the grid does not resolve; the screens' compound controls set Bach et al.'s ratios; the κ_far(0, E) curve's band;
the thin-slit bound of D-R03's table.

With ``LFVIZ_R03_ATLAS=<a recordings folder>`` (a private build of ``site/record.py --world r03_sorkin_plate_2d``, or
CI's record job): the files of the keys this code expects (``index.json`` and ``sitelib.planned_world``; a missing or
stale one fails); every built atlas's points end with every check ✓; no far-field value below its point's threshold in
any message or readout of the atlases and the recordings; the README's five result tables are the build's
(``r03_tables.py``, EN and RU); the Watch recordings' captions against the recordings' own results."""

from __future__ import annotations

import gzip
import importlib.util
import json
import math
import os
from pathlib import Path

import numpy as np
import pytest
from lfviz import protocol, registry
from lfviz.errors import Refusal

V = "r03_sorkin_plate_2d"
VIZ = registry.load(V)
MOD = __import__("r03_sorkin_plate_2d.viz", fromlist=["Simulation"])
AP = __import__("r03_sorkin_plate_2d.engine.apparatus", fromlist=["Plate"])
SP = __import__("r03_sorkin_plate_2d.engine.species", fromlist=["thin_slit"])
S = __import__("lfphys.core.quantum.schrodinger_nd", fromlist=["Grid"])
RF = __import__("lfphys.core.quantum.run_family", fromlist=["common_end"])
LS = __import__("lfphys.core.quantum.line_spectrum", fromlist=["LineRun"])
SK = __import__("lfphys.core.quantum.sorkin", fromlist=["analyse"])
ATL = {a["id"]: a for a in registry.atlases_of(VIZ)}
ATLAS_DIR = os.environ.get("LFVIZ_R03_ATLAS")
#: a tiny geometry (a family in about a minute): d = 2.5 λ, L = 5 λ, the packet 2 λ × 1 λ, the free half-width 7 λ
TINY = {"a": 1.0, "d": 2.5, "w": 1.0, "L": 5.0, "sigma_x": 2.0, "sigma_z": 1.0, "x_free": 7.0, "grid": "8"}


def checks_of(msgs):
    out = {}
    for m in msgs:
        m = m[0] if isinstance(m, tuple) else m
        if m.get("type") == "check":
            out[m["id"]] = m
    return out


def assert_checks_pass(msgs):
    for cid, c in checks_of(msgs).items():
        if c.get("info"):
            continue
        ok = c.get("ok")
        if ok is None:
            ok = c.get("rel") is not None and c.get("tol") is not None and abs(c["rel"]) <= c["tol"]
        assert ok, (cid, c["value"], c.get("ref"), str(c["label"]))


def tiny_grid(h=1 / 8):
    return S.Grid((int(2 * 9 / h) | 1, int(16 / h)), h, center=(0.0, 0.0))


# --- the registry ---------------------------------------------------------------------------------------------------
def test_the_world_passes_the_registry():
    assert registry.check(VIZ) == []
    assert VIZ["status"] == "hypothesis" and VIZ["audience"] == "research" and VIZ["prior_art"]
    assert set(ATL) == {"closing", "width", "wall", "window"}
    assert [s["kind"] for s in VIZ["screens"]] == ["watch", "explore", "explore", "explore", "explore"]
    # no lab work for a research world (design §3.6), and every control a select: a point takes minutes of a processor
    assert all(c.get("labels") for s in VIZ["screens"] if s["kind"] == "explore" for c in s["controls"])
    # the design's budget (§3.6): 12, 7, 12 and 21 points
    n = {s["id"]: math.prod(len(c["values"]) for c in s["controls"]) for s in VIZ["screens"] if s["kind"] == "explore"}
    assert n == {"closing": 12, "width": 7, "wall": 12, "window": 21}


def test_the_slit_width_screen_sets_bach_et_al_ratios():
    c = [s for s in VIZ["screens"] if s["id"] == "width"][0]["controls"][0]
    sets = c["sets"]
    for i, a in enumerate(sets["a"]):
        assert sets["d"][i] == pytest.approx(4.4 * a) and sets["w"][i] == pytest.approx(1.6 * a)
        assert sets["L"][i] == pytest.approx(max(8.0, 8.8 * a)) and sets["x_free"][i] == pytest.approx(5.4 * a + 8.0)


# --- the apparatus R03-E4 --------------------------------------------------------------------------------------------
PLATES = [
    dict(wall="reflecting", V0=2.5, closure="plug"),
    dict(wall="black", Ww=2.0, closure="plug"),
    dict(wall="sheet", V0=6.0, w=0.5, edge=0.4, closure="plug"),
    dict(wall="reflecting", V0=2.5, closure="plug", window_V=1.0),
    dict(wall="sheet", V0=6.0, w=0.5, edge=0.4, closure="plug", window_V=0.6, aB=2.0),
]


@pytest.mark.parametrize("kw", PLATES)
def test_a_plug_of_the_walls_material_is_the_plate_without_that_slit_bit_for_bit(kw):
    """Design §3.5: closing an aperture with a plug of the wall's own material gives the plate built without it."""
    g = tiny_grid()
    full = AP.Plate(a=1.0, d=2.5, **{"w": 1.0, "edge": 0.5, **kw})
    for c in AP.CLOSURES:
        opened = "" if c == "0" else c
        # the plate that has only the open apertures (a window B stays a window when it is open)
        part = AP.Plate(a=1.0, d=2.5, **{"w": 1.0, "edge": 0.5, **kw}, apertures=opened)
        V1, W1 = full.potentials(g, c)
        V2, W2 = part.potentials(g, c)
        assert np.array_equal(V1, V2) and np.array_equal(W1, W2), c


@pytest.mark.parametrize("kw", [dict(wall="reflecting", closure="plug"), dict(wall="reflecting", closure="other"),
                                dict(wall="black", closure="other"), dict(wall="reflecting", closure="plugvw",
                                                                          plug_V=1.0, plug_W=0.5),
                                dict(wall="reflecting", closure="front"), dict(wall="black", closure="back"),
                                dict(wall="reflecting", closure="plug", window_V=1.0),
                                dict(wall="sheet", V0=6.0, w=0.5, edge=0.4, closure="plug", window_V=1.0)])
def test_the_eight_configurations_differ_only_inside_the_closed_apertures(kw):
    """Design §3.5: outside the closed apertures (and their masks), six edge widths around them, the eight
    configurations' potentials agree to 10⁻¹² E₀; inside each closed aperture the closure changes them."""
    g = tiny_grid()
    pl = AP.Plate(a=1.0, d=2.5, **{"w": 1.0, "edge": 0.5, **kw})
    X, Z = (np.broadcast_to(a, g.shape) for a in g.mesh())
    V0, W0 = pl.potentials(g, "ABC")
    for c in AP.CLOSURES:
        V, W = pl.potentials(g, c)
        inside = np.zeros(g.shape, bool)
        for s in AP.APERTURES:
            if c != "0" and s in c:
                continue
            x0, x1, z0, z1 = pl.region(s)
            inside |= (X >= x0) & (X <= x1) & (Z >= z0) & (Z <= z1)
            # the closure acts inside the closed aperture's own region
            x0, x1, z0, z1 = pl.region(s, 0.0)
            box = (X >= x0) & (X <= x1) & (Z >= z0) & (Z <= z1)
            assert np.max(np.abs(V - V0)[box]) + np.max(np.abs(W - W0)[box]) > 0.1 * AP.E0, (c, s)
        out = ~inside
        assert np.max(np.abs(V - V0)[out]) <= 1e-12 * AP.E0, c
        assert np.max(np.abs(W - W0)[out]) <= 1e-12 * AP.E0, c


def test_the_closures_heights_are_the_readmes():
    """The README's closures (review R-W3, W3-7), their heights the README's numbers and their shapes the plate's
    error-function steps (``scene.smooth_interval``), at the middle of each, to round-off: a mask is a strip of the
    wall's material (V₀ = 2.5 E₀ of a reflecting wall, W = 2 E₀ of a black one), the other plug absorbs with W = 2 E₀
    in a reflecting wall and reflects with V = 2.5 E₀ in a black one, the window B is the wall lowered to V_B."""
    from lfphys.core.quantum.scene import smooth_interval as si
    g = tiny_grid()
    E0 = AP.E0
    xs, zs = g.axes
    for wall, closure in (("reflecting", "front"), ("reflecting", "back"), ("black", "front"), ("reflecting", "other"),
                          ("black", "other")):
        pl = AP.Plate(a=1.0, d=2.5, w=1.0, edge=0.5, wall=wall, V0=2.5, Ww=2.0, closure=closure)
        V, W = pl.potentials(g, "AB")  # C closed
        if closure == "other":
            ix, iz = int(np.argmin(np.abs(xs - pl.d))), int(np.argmin(np.abs(zs)))
            h, pz = float(pl.hole(xs[ix], "C")), float(pl.profile_z(zs[iz]))
            wall_vw = (2.5 * E0, 0.0) if wall == "reflecting" else (0.0, 2.0 * E0)
            plug_vw = (0.0, 2.0 * E0) if wall == "reflecting" else (2.5 * E0, 0.0)
            want = [wall_vw[n] * pz * (1 - h) + plug_vw[n] * h * pz for n in (0, 1)]
        else:
            x0, x1, z0, z1 = pl.mask_box("C")
            ix, iz = int(np.argmin(np.abs(xs - 0.5 * (x0 + x1)))), int(np.argmin(np.abs(zs - 0.5 * (z0 + z1))))
            strip = float(si(xs[ix], x0, x1, 0.5) * si(zs[iz], z0, z1, 0.5))
            mat = (2.5 * E0, 0.0) if wall == "reflecting" else (0.0, 2.0 * E0)
            # the wall's own error-function tail reaches the mask's middle at ~10⁻¹⁰ of its height
            want = [mat[n] * strip for n in (0, 1)]
        assert (V[ix, iz], W[ix, iz]) == pytest.approx(want, rel=1e-9, abs=1e-8 * E0), (wall, closure)
    for wall, V0, w, vb in (("reflecting", 2.5, 1.0, 1.0), ("sheet", 6.0, 0.5, 0.6)):
        pl = AP.Plate(a=1.0, d=2.5, w=w, edge=0.4, wall=wall, V0=V0, closure="plug", window_V=vb)
        ix, iz = int(np.argmin(np.abs(xs))), int(np.argmin(np.abs(zs)))
        h, pz = float(pl.hole(xs[ix], "B")), float(pl.profile_z(zs[iz]))
        V, _W = pl.potentials(g, "ABC")
        assert V[ix, iz] == pytest.approx(V0 * E0 * pz * (1 - h) + vb * E0 * h * pz, rel=1e-12), wall
        V, _W = pl.potentials(g, "AC")  # B closed: the wall itself
        assert V[ix, iz] == pytest.approx(V0 * E0 * pz, rel=1e-12), wall


def test_the_stationary_recorder_integrates_the_wave_at_plus_e():
    """``FieldRecorder`` (the looped waves' stationary images): ψ_E = ∫ ψ e^{+iEt/ħ} dt, line_spectrum's convention. A
    wave φ e^{−iE₁t} sampled over [0, T] gives φ T at E₁ (the trapezoid rule exact for a constant), and at −E₁ only the
    oscillating integral's |sin(E₁T)| / E₁ (R-W3, W3-7)."""
    g = S.Grid((5, 4), 0.25, center=(0.0, 0.0))
    phi = (np.arange(20.0) + 1j * np.arange(20.0)[::-1]).reshape(5, 4)
    E1, dt, n = 3.7, 0.01, 400
    for E, want in ((E1, phi * n * dt), (-E1, None)):
        rec = AP.FieldRecorder(g, E, (slice(None), slice(None)))
        for i in range(n + 1):
            rec.sample(phi * np.exp(-1j * E1 * i * dt), i * dt)
        if want is not None:
            assert np.allclose(rec.F, want, rtol=1e-12, atol=0)
        else:
            assert np.max(np.abs(rec.F)) < 0.2 * np.max(np.abs(phi)) * n * dt


def test_the_mirror_check_sees_a_broken_mirror():
    """``apparatus.symmetry`` (R-W3, W3-7, W3-8): zero for closures that mirror each other near and far (A ↔ C, AB ↔ BC;
    ABC, B, AC, 0 symmetric), the deviation of a broken one, on the screen and in the far field, for every pair."""
    x = np.linspace(-3.0, 3.0, 61)
    P = {c: np.exp(-x ** 2) * (1 + 0.1 * len(c)) for c in AP.CLOSURES}
    P["A"], P["AB"] = np.exp(-(x + 1) ** 2), np.exp(-(x + 0.5) ** 2)
    P["C"], P["BC"] = P["A"][::-1].copy(), P["AB"][::-1].copy()
    A = {c: np.stack([np.sqrt(P[c]), 2 * np.sqrt(P[c])]).astype(complex) for c in AP.CLOSURES}
    assert AP.symmetry({"P": P}, {"A": A}) < 1e-15
    for c in AP.CLOSURES:
        bent = dict(P)
        bent[c] = P[c] * (1 + 0.01 * x)
        assert AP.symmetry({"P": bent}, {"A": A}) > 1e-3, ("near", c)
        bentA = dict(A)
        bentA[c] = A[c] * (1 + 0.01 * x)[None, :]
        assert AP.symmetry({"P": P}, {"A": bentA}) > 1e-3, ("far", c)


def test_the_far_field_curve_spans_the_designs_band():
    """RB1 F3: κ_far(0, E) swings ±10⁻³ over 0.8–1.2 E₀ for a long packet (0.65–1.35 for a short one): the curve and the
    faces' check cover that band (R-W3, W3-7)."""
    for sz, lo, hi in ((2.0, 0.8, 1.2), (0.6, 0.65, 1.35)):
        geo = AP.Geometry(AP.Plate(a=1.0, d=2.5, w=1.0, edge=0.5), L=6.0, sx=2.0, sz=sz, x_free=7.0, h=1 / 8)
        ce = AP.curve_energies(sz, geo.energies())
        assert (ce[0], ce[-1]) == pytest.approx((lo, hi)), sz


def test_a_light_sheets_line_lies_beyond_its_tail():
    """The window's line 3.8 w + 0.5 λ behind the sheet's middle passes line_spectrum's whole-width check; a line
    1 w + 0.5 λ behind it lies in the Gaussian's tail and is refused (R-W3, W3-7; P-E3)."""
    params, errors = VIZ["schema"].resolve("window", {"x_free": 7.0, "sigma_x": 2.0})
    assert not errors
    geo = MOD._geometry(params)
    assert geo.z_line == pytest.approx(3.8 * 0.5 + 0.5)
    AP.Bench(geo, geo.h, AP.DT_E0 / AP.E0, geo.energies(), None).member("ABC")  # passes
    geo.z_line = 1.0 * 0.5 + 0.5
    with pytest.raises(ValueError) as e:
        AP.Bench(geo, geo.h, AP.DT_E0 / AP.E0, geo.energies(), None).member("ABC")
    assert getattr(e.value, "code", None) == "line.not_free"


def test_masks_and_the_other_plug_are_refused_on_a_light_sheet():
    for closure in ("front", "back", "other"):
        with pytest.raises(Refusal):
            AP.Plate(wall="sheet", V0=6.0, w=0.5, closure=closure)
    with pytest.raises(Refusal):
        AP.Plate(a=2.0, d=1.5)  # overlapping apertures


def test_a_line_inside_a_back_mask_is_refused():
    """line_spectrum's check: the far-field line must lie in free space (D-R03's first back-mask run put it inside
    the mask: a void far field). The world's rule puts it behind the mask; a line moved into the mask is refused."""
    pl = AP.Plate(a=1.0, d=2.5, w=1.0, edge=0.5, closure="back")
    geo = AP.Geometry(pl, L=7.0, sx=2.0, sz=1.0, x_free=7.0, h=1 / 8)
    assert geo.z_line == pytest.approx(0.5 + 1.0 + 1.0 + AP.LINE_GAP)
    b = AP.Bench(geo, geo.h, AP.DT_E0 / AP.E0, [0.9, 1.0, 1.1], None)
    b.member("A")  # passes
    geo.z_line = 0.5 + 1.0 + 0.5  # inside the mask
    b = AP.Bench(geo, geo.h, AP.DT_E0 / AP.E0, [0.9, 1.0, 1.1], None)
    with pytest.raises(ValueError) as e:
        b.member("A")
    assert getattr(e.value, "code", None) == "line.not_free"


def test_the_resolution_rule_refuses_a_wall_the_grid_does_not_resolve():
    params, errors = VIZ["schema"].resolve("closing", {**TINY, "V0": 6.0})
    assert not errors
    with pytest.raises(Refusal):
        MOD.Simulation.check_params(params)
    params, _ = VIZ["schema"].resolve("closing", {**TINY, "V0": 6.0, "grid": "10"})
    MOD.Simulation.check_params(params)


def test_the_thin_slit_bound_of_the_species_table():
    """Sinha, Vijay & Sinha's 0.03 λ^{3/2}/(d^{1/2} a) at Bach et al.'s plate: 3.3×10⁻⁷ (D-R03's species_floor.txt)."""
    rows = {r["id"]: r for r in SP.table()}
    assert rows["bach"]["thin"] == pytest.approx(3.3e-7, rel=0.02)
    assert rows["photon"]["thin"] == pytest.approx(7.3e-5, rel=0.02)
    assert rows["he"]["thin"] is None and rows["he"]["lit"][0]["value"] == 2.9e-5


# --- the null test (C4 with the closures on the initial wave) -------------------------------------------------------
def test_the_null_test_gives_kappa_at_round_off():
    """Design §3.2, C4: one potential (all three open), the eight runs' initial waves the sums of packets aimed at the
    open apertures: the evolution is linear, so ε vanishes exactly and κ is the pipeline's round-off (3×10⁻¹⁵ in
    D-R03's record): < 10⁻¹³ near and far, every run ended at one time."""
    pl = AP.Plate(a=1.0, d=2.5, w=1.0, edge=0.5)
    geo = AP.Geometry(pl, L=5.0, sx=2.0, sz=1.0, x_free=7.0, h=1 / 8)
    bench = AP.Bench(geo, geo.h, AP.DT_E0 / AP.E0, geo.energies(0.02), None)
    g = bench.g
    H = bench.hamiltonian("ABC")
    cx = {"A": -pl.d, "B": 0.0, "C": pl.d}
    runs = []
    for c in AP.CLOSURES:
        psi = np.zeros(g.shape, complex)
        for s in ("" if c == "0" else c):
            psi = psi + g.free_gaussian(-geo.tau_back, (cx[s], geo.z_waist), (0.0, AP.K0), (0.6 * pl.a + 0.5, geo.sz))
        op = S.SplitOperator(H, bench.dt, track_absorbed=True, force_cpu=True)
        rec = LS.LineRecorder(g, 1, bench.iF, bench.energies * AP.E0, span=bench.span, order=0)
        rec.check_free(H)  # the line in free space (line_spectrum refuses the far field of an unchecked line)
        runs.append(LS.LineRun(op, psi, lines=[rec], planes=[(1, bench.iL)], order=AP.FLUX_ORDER, name=c))
    end = RF.common_end(runs, 1e-9, 4 * geo.t_end_estimate(), factor=AP.END_FACTOR)
    assert all(abs(i["t"] - end["t_end"]) <= bench.dt * (1 + 1e-9) for i in end["runs"])
    R = {r.name: r for r in runs}
    near = AP.near_field(bench, R)
    far = AP.far_field(bench, R, [0.9, 1.0, 1.1])
    assert np.max(np.abs(near["kappa"])) < 1e-13
    assert np.max(np.abs(far["kappa"][:, np.abs(far["theta"]) <= 30])) < 1e-13


# --- a family and a run ----------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def tiny_family():
    params, errors = VIZ["schema"].resolve("closing", dict(TINY))
    assert not errors
    msgs = []
    sim = MOD.Simulation(params, 1, lambda m, b=None: msgs.append((m, b)))
    h, _ = sim.header()
    sim.after_header()
    frames = []
    for z in sim.axis_values():
        sim.advance(z)
        frames.append(sim.frame()[0])
    return sim, h, frames, msgs


def _point(msgs):
    return [(m, b) for m, b in msgs if m["type"] == "r03_point"][0]


def test_a_family_ends_at_one_time_with_every_check(tiny_family):
    sim, h, frames, msgs = tiny_family
    assert_checks_pass(msgs)
    fam = sim.fam
    assert len(fam.runs) == 16
    assert all(abs(r.t - fam.end["t_end"]) <= r.dt * (1 + 1e-9) for r in fam.runs.values())
    # C4 (the design's rule): the end is 1.1 × the slowest run's time to a norm below 10⁻⁹ (R-W3, W3-7)
    slow = max(i["t_tol"] for i in fam.end["runs"])
    assert all(i["reached"] for i in fam.end["runs"]) and fam.end["tol"] == 1e-9
    assert fam.end["t_end"] == pytest.approx(1.1 * slow, rel=1e-12)
    assert [f["meas"]["energy"] for f in frames] == pytest.approx(list(sim.positions))
    pt = [m for m, _ in msgs if m["type"] == "r03_point"][0]
    assert pt["kn0"] == pytest.approx(frames[0]["meas"]["kn0"], rel=1e-4)
    # every frame's far-field readout is the point's own row
    for k, f in enumerate(frames):
        if f["meas"].get("kf_max") is not None:
            assert f["meas"]["kf_max"] == pytest.approx(pt["kf_max"][k], rel=1e-4)
    assert h["measurables"][0]["id"] == "energy"


def test_the_run_and_the_family_compute_the_same_kappa(tiny_family):
    """The world in time on r12's bench (its ABC run is r12's main run, the seven others and the companions stepped
    beside it, the end rule C4 looked at every 25 pairs) and the family (``run_family.common_end``) are two ways through
    one computation: the same κ to the leftover's scale."""
    sim, _h, _frames, msgs = tiny_family
    params, errors = VIZ["schema"].resolve("eight", {**TINY, "n_bohm": 100, "n_tracks": 10})
    assert not errors
    out = []
    run = MOD.Simulation(params, 1, lambda m, b=None: out.append((m, b)))
    run.header()
    run.after_header()
    t = 0.0
    while not run.done:
        t += 20 * run.pair * run.tunit
        run.advance(t)
    assert_checks_pass(out)
    res = [m for m, _ in out if m["type"] == "r03_result"][-1]
    pt = [m for m, _ in msgs if m["type"] == "r03_point"][0]
    assert res["kn0"] == pytest.approx(pt["kn0"], rel=1e-4)
    assert res["kf0"] == pytest.approx(pt["kf0"], rel=1e-3, abs=1e-7)
    assert run.prop.device == run.comp.device == "cpu" and all(m.op.device == "cpu" for m in run.M.values())
    assert res["leftover"]["ok"] and res["leftover"]["runs"] == 16


# --- independent routes to what a point shows (review R-W3, W3-7) ----------------------------------------------------
def _climb(P, i0):
    """The central maximum by hand: from i0 uphill on each side, the larger of the two peaks."""
    best_v, best_i = P[i0], i0
    for step in (-1, 1):
        i = i0
        while 0 <= i + step < len(P) and P[i + step] > P[i]:
            i += step
        if P[i] > best_v:
            best_v, best_i = P[i], i
    return best_i


def _eps(P):
    return P["ABC"] - P["AB"] - P["BC"] - P["AC"] + P["A"] + P["B"] + P["C"] - P["0"]


def test_the_screens_kappa_from_the_raw_fluxes(tiny_family):
    """κ(x) = ε(x) / I_max of the eight runs' time-integrated fluxes through the screen, I_max the triple pattern's
    central maximum found by hand (Sawant et al.), against the point's κ(x) and κ(0) (mutant M2)."""
    sim, _h, _f, msgs = tiny_family
    pt, b = _point(msgs)
    bench = sim.fam.main
    P = {c: np.asarray(sim.fam.runs[c].flux[0])[bench.free] for c in AP.CLOSURES}
    ic = _climb(P["ABC"], bench.i0)
    k = _eps(P) / P["ABC"][ic]
    assert pt["kn0"] == pytest.approx(k[bench.i0], rel=1e-6)
    assert pt["norm"]["x"] == pytest.approx(bench.xs[ic], abs=1e-9)
    assert np.allclose(b["kn"], k, rtol=0, atol=1e-6 * np.max(np.abs(k)))


def test_the_far_field_from_the_raw_line_spectra(tiny_family):
    """The far field from the eight recorders' spectra (``LineRecorder.far_field``, the 4 λ taper) by hand at every
    axis energy: ε(θ), κ_far = ε / |A_ABC|² at the central maximum (θ = 0 here: a local maximum), κ_far(0), the largest
    |κ_far| over |θ| ≤ 30°, the connected amplitudes |c_A|, |c_AB|, |c_ABC| ÷ |A_ABC| and ε(0)'s share of looped pairs;
    the energy-integrated far field Σ_E w_E |A_E|² / 2π and its κ(0) — against the point (mutants M1, M8, M16, M18)."""
    sim, _h, _f, msgs = tiny_family
    pt, b = _point(msgs)
    th = np.radians(AP.THETA_DEG)
    j0 = int(np.argmin(np.abs(th)))
    in30 = np.abs(AP.THETA_DEG) <= 30.0 + 1e-9
    recs = {c: sim.fam.runs[c].lines[0] for c in AP.CLOSURES}
    Es = recs["ABC"].energies / AP.E0
    nth = len(th)
    kf = np.asarray(b["kf"], float).reshape(len(pt["E"]), nth)
    for k, e in enumerate(pt["E"]):
        i = int(np.argmin(np.abs(Es - e)))
        A = {c: recs[c].far_field(i, th, taper=4.0) for c in AP.CLOSURES}
        I = {c: np.abs(v) ** 2 for c, v in A.items()}
        assert I["ABC"][j0] >= max(I["ABC"][j0 - 1], I["ABC"][j0 + 1])  # θ = 0 the central maximum
        kap = _eps(I) / I["ABC"][j0]
        assert np.allclose(kf[k], kap, rtol=0, atol=1e-6 * np.max(np.abs(kap[in30])))
        r0 = pt["res_far0"]
        assert (pt["kf0"][k] is None) == (abs(kap[j0]) < r0)
        if pt["kf0"][k] is not None:
            assert pt["kf0"][k] == pytest.approx(kap[j0], rel=1e-6)
        m30 = float(np.max(np.abs(kap[in30])))
        assert sim.res["kf_max"][k] == pytest.approx(m30, rel=1e-9)
        a0 = abs(A["ABC"][j0])
        c = {"A": A["A"] - A["0"], "AB": A["AB"] - A["A"] - A["B"] + A["0"],
             "ABC": A["ABC"] - A["AB"] - A["BC"] - A["AC"] + A["A"] + A["B"] + A["C"] - A["0"]}
        for T_ in ("A", "AB", "ABC"):
            got = pt["connected"][T_][k]
            assert got is None or got == pytest.approx(abs(c[T_][j0]) / a0, rel=1e-4), T_
    wE = LS.energy_weights(recs["ABC"].energies)
    Pint = {c: sum(wE[i] / (2 * math.pi) * np.abs(recs[c].far_field(i, th, taper=4.0)) ** 2
                   for i in range(len(wE))) for c in AP.CLOSURES}
    kint = _eps(Pint) / Pint["ABC"][j0]
    assert np.allclose(b["kint"], kint, rtol=0, atol=1e-6 * np.max(np.abs(kint)))
    assert pt["kint0"] is None or pt["kint0"] == pytest.approx(kint[j0], rel=1e-6)


def test_the_largest_far_field_kappa_is_taken_over_thirty_degrees(tiny_family, monkeypatch):
    """The largest |κ_far| a point shows is over |θ| ≤ 30° (the screens' «Largest |κ| in the far field, |θ| ≤ 30°»):
    with the far field's κ made 1 beyond 45° (the tiny family's own κ is largest within 30°, so its data cannot tell),
    the analysis still reports its own values (mutant M18)."""
    sim, *_ = tiny_family
    real = AP.far_field

    def wide(bench, runs, energies_E0, theta_deg=AP.THETA_DEG):
        f = real(bench, runs, energies_E0, theta_deg)
        if len(theta_deg) == len(AP.THETA_DEG):
            f["kappa"] = np.where(np.abs(f["theta"]) > 45.0, 1.0, f["kappa"])
        return f
    monkeypatch.setattr(AP, "far_field", wide)
    fam = sim.fam
    res = AP.analyse(fam.main, {c: fam.runs[c] for c in AP.CLOSURES}, None, None, fam.end, fam.axis_E)
    assert np.allclose(res["kf_max"], sim.res["kf_max"], rtol=1e-12, atol=0)


def test_the_companions_error_at_the_centre(tiny_family):
    """The error at x = 0 is the companion's κ against the run's there: both grids sample x = 0, so it is the error
    curve's value at the centre (the cubic spline passes through the companion's samples) and not zero (mutant M13)."""
    sim, _h, _f, msgs = tiny_family
    res = sim.res
    i0 = sim.fam.main.i0
    assert res["err_near0"] > 0
    assert res["err_near0"] == pytest.approx(abs(res["kn0"] - res["comp"]["kn0"]), rel=1e-12)
    assert res["err_near0"] == pytest.approx(res["err_near"][i0], rel=1e-9, abs=1e-18)
    assert _point(msgs)[0]["err_near0"] == pytest.approx(res["err_near0"], rel=1e-2)


def test_the_distance_route_meets_the_screen(tiny_family):
    """κ by Parseval from the line's spectrum at the screen's own L against the time-domain screen (the second route):
    within 2 % of the largest |κ| on the screen and the triple pattern within 6×10⁻³ of its peak — twice the tiny
    geometry's 0.97 % and 3.0×10⁻³ (2026-12-20; its line spans only ±7 λ); mutant M9 moves the route λ/2."""
    sim, _h, _f, _m = tiny_family
    pv = sim.res["parseval"]
    assert pv["k_dev"] < 0.02 * sim.res["kn_max"], (pv, sim.res["kn_max"])
    assert pv["P_dev"] < 6e-3, pv


def test_the_leftover_check_fails_a_family_ended_too_early():
    """A family whose runs end when 10⁻³ is left in the window (not 10⁻⁹) leaves far more than 10⁻² κ²: the leftover
    check fails, with the world's rule (mutant M10 widens the rule until nothing fails)."""
    pl = AP.Plate(a=1.0, d=2.5, w=1.0, edge=0.5)
    geo = AP.Geometry(pl, L=5.0, sx=2.0, sz=1.0, x_free=7.0, h=1 / 8)
    fam = AP.Family(geo, companion=False, image_E=None, tol=1e-3, energies=geo.energies(0.05))
    fam.run()
    res = fam.analyse()
    assert all(i["reached"] for i in fam.end["runs"])
    assert res["end"]["limit"] == pytest.approx(1e-2 * res["kappa_scale"] ** 2)
    assert not any(c["ok"] for c in res["end"]["check"])
    msgs = []
    MOD.family_checks(lambda m, b=None: msgs.append(m), 0.0, res, geo, pl, 8)
    assert checks_of(msgs)["r03_leftover"]["ok"] is False


def test_the_companions_check_fails_above_five_percent(tiny_family):
    """The near field's numerics check: the companion's largest difference must stay below 5 % of the largest |κ|; at
    10 % it fails (mutant M20)."""
    sim, *_ = tiny_family
    for share, ok in ((0.01, True), (0.10, False)):
        res = {**sim.res, "err_near_max": share * sim.res["kn_max"]}
        msgs = []
        MOD.family_checks(lambda m, b=None: msgs.append(m), 0.0, res, sim.geo, sim.plate, 16)
        c = checks_of(msgs)["r03_numerics_near"]
        assert c["ok"] is ok and c["tol"] == pytest.approx(0.05 * sim.res["kn_max"])


def test_nothing_below_a_threshold_is_a_value(tiny_family):
    """Review R-W3, W3-1: with thresholds between the point's own values, every far-field quantity of the message and of
    the readouts is a value exactly where it clears its threshold — κ_far(0), ε(0) and its groups (÷ |A_ABC|²) and the
    energy-integrated κ_far(0) against ``res_far0``, the largest |κ_far| and its ratio to the thin-slit bound against
    ``res_far``, the connected amplitudes and the quality ratios against ``res_far0`` on their numerators, the looped
    pairs' share on both its terms — and null with the note «below the far field's resolution» elsewhere (mutant M4)."""
    sim, *_ = tiny_family
    res = sim.res
    far = res["far"]
    j0 = far["j0"]
    A0 = far["A0"]
    k0 = np.abs(res["kf0"])
    r0 = float(np.median(k0))
    r = float(np.median(res["kf_max"]))
    f0 = MOD.far0_values(res, r, r0)
    eps0 = far["epsilon"][:, j0] / A0 ** 2
    grp = {k: v[:, j0] / A0 ** 2 for k, v in far["decomposition"]["groups"].items()}
    con = {T_: np.abs(far["connected"][T_][:, j0]) / A0 for T_ in AP.CLOSURES}
    shown = lambda v: np.isfinite(v)  # noqa: E731
    assert np.array_equal(shown(f0["kf0"]), k0 >= r0) and 0 < np.sum(k0 >= r0) < len(k0)
    assert np.array_equal(shown(f0["kf_max"]), res["kf_max"] >= r)
    assert np.array_equal(shown(f0["eps0"]), np.abs(eps0) >= r0)
    for g_, v in grp.items():
        assert np.array_equal(shown(f0["groups"][g_]), np.abs(v) >= r0), g_
    lim = float(np.median(np.concatenate([v for v in con.values()])))
    f1 = MOD.far0_values(res, r, lim)
    for T_, v in con.items():
        assert np.array_equal(shown(f1["connected"][T_]), v >= lim), T_
    for s_ in "ABC":
        assert np.array_equal(shown(f1["leak"][s_]), con["0"] >= lim)
        assert np.array_equal(shown(f1["triple"][s_]), con["ABC"] >= lim)
    assert np.array_equal(shown(f1["scattering"]["AB"]["A"]), con["AB"] >= lim)
    assert np.array_equal(shown(f1["c_b"]), con["B"] >= lim)
    assert np.array_equal(shown(f0["pairs"]), (np.abs(eps0) >= r0) & (np.abs(grp["looped_pairs"]) >= r0))
    # the message and the readouts carry nulls, and nothing below the thresholds
    meta, _b = MOD.point_message(res, sim.geo, "family", r, r0)
    for k in range(len(k0)):
        assert (meta["kf0"][k] is None) == (k0[k] < r0) and (meta["eps0"][k] is None) == (abs(eps0[k]) < r0)
        assert all((meta["groups"][g_][k] is None) == (abs(v[k]) < r0) for g_, v in grp.items())
    old = (sim.res_far, sim.res_far0, sim.f0)
    try:
        sim.res_far, sim.res_far0, sim.f0 = r, r0, f0
        for k in range(len(k0)):
            meas, note = sim._meas(k)
            for key in ("kf0", "kf_max", "pairs", "thin_ratio"):
                assert (meas.get(key) is None) == (key in note), (k, key)
            assert (meas["kf0"] is None) == (k0[k] < r0) and (meas["kf_max"] is None) == (res["kf_max"][k] < r)
            if meas.get("kint0") is not None:
                assert abs(meas["kint0"]) >= r0
    finally:
        sim.res_far, sim.res_far0, sim.f0 = old


#: the tiny family's numbers (2026-12-20, this code; a change of the computation moves them: the tolerance is far above
#: the round-off a CPU changes, far below any physics)
TINY_PINS = {"kn0": 1.437249e-3, "kn_max": 1.841248e-3, "kf0(E0)": 2.6494292519e-4, "kf_max(E0)": 3.6746049560e-4,
             "kint0": -4.564755e-5, "c_AB(E0)": 1.6607e-3, "dist k0 (first)": 1.572204e-4,
             "dist k0 (last)": -7.778134e-5, "img_AB max": 165, "img_ABC_c mean": 52.501474926,
             "err_near0": 1.6225875e-6, "t_end": 10.476610388618}


def test_the_tiny_familys_numbers_are_pinned(tiny_family):
    sim, _h, _f, msgs = tiny_family
    pt, b = _point(msgs)
    E1 = min(range(len(pt["E"])), key=lambda n: abs(pt["E"][n] - 1.0))
    got = {"kn0": pt["kn0"], "kn_max": pt["kn_max"], "kf0(E0)": sim.res["kf0"][E1], "kf_max(E0)": sim.res["kf_max"][E1],
           "kint0": float(b["kint"][len(b["kint"]) // 2]), "c_AB(E0)": pt["connected"]["AB"][E1],
           "dist k0 (first)": pt["dist"]["k0"][0], "dist k0 (last)": pt["dist"]["k0"][-1],
           "img_AB max": int(np.max(b["img_AB"])), "img_ABC_c mean": float(np.mean(b["img_ABC_c"])),
           "err_near0": sim.res["err_near0"], "t_end": sim.fam.end["t_end"]}
    print("TINY_PINS", got)
    assert TINY_PINS, "pin the numbers printed above"
    for key, want in TINY_PINS.items():
        assert got[key] == pytest.approx(want, rel=1e-6, abs=1e-15), (key, got[key], want)


# --- with a built atlas ----------------------------------------------------------------------------------------------
def _read(path):
    data = gzip.decompress(Path(path).read_bytes())
    return [m for _off, m in protocol.iter_stream(data, len(protocol.MAGIC))]


def _sitelib():
    """``site/sitelib.py`` (the keys this code expects: ``planned_world``), loaded by its path as the framework's tests
    do."""
    p = Path(__file__).resolve().parents[2] / "site" / "sitelib.py"
    spec = importlib.util.spec_from_file_location("sitelib_r03", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def built():
    """The build's index and the keys this code expects (the files of those keys, not the last name in glob order; a
    key missing from the build fails the test, it does not skip)."""
    idx = json.loads((Path(ATLAS_DIR) / V / "index.json").read_text(encoding="utf-8"))
    plan = _sitelib().planned_world(V)
    want = _sitelib().expected(plan)
    have_r = {r["id"]: r for r in idx.get("recordings") or []}
    have_a = {a["id"]: a for a in idx.get("atlases") or []}
    stale = [rid for rid, key in want["recordings"].items() if (have_r.get(rid) or {}).get("key") != key] + \
        [aid for aid, key in want["atlases"].items() if (have_a.get(aid) or {}).get("key") != key]
    assert not stale, f"the build at {ATLAS_DIR} has no current file of {stale} (code {want['code_hash']})"
    return {"recordings": have_r, "atlases": have_a}


def _points(built, atlas_id):
    folder = Path(ATLAS_DIR) / V
    man_file = folder / built["atlases"][atlas_id]["file"]
    man = json.loads(man_file.read_text(encoding="utf-8"))
    return man, [(i, [protocol.peek_meta(m) for m in _read(man_file.parent / p[0])])
                 for i, p in enumerate(man["points"]) if p]


@pytest.mark.skipif(not ATLAS_DIR, reason="LFVIZ_R03_ATLAS=<recordings folder of a private build>")
@pytest.mark.parametrize("atlas_id", ["closing", "width", "wall", "window"])
def test_built_atlases_end_with_every_check(built, atlas_id):
    man, pts = _points(built, atlas_id)
    n = math.prod(len(c["values"]) for c in man["controls"])
    assert len(pts) == n, (atlas_id, len(pts), n)  # every point built, none refused
    for i, msgs in pts:
        assert any(m.get("type") == "r03_point" for m in msgs), (atlas_id, i)
        assert_checks_pass(msgs)


def _no_value_below(pt, msgs, where):
    """Every far-field scalar of a point's message (``r03_point`` or ``r03_result``) and of its frames' readouts clears
    the point's thresholds or is null (review R-W3, W3-1): κ_far(0), ε(0) and its groups, the energy-integrated
    κ_far(0), the connected amplitudes (the bars) against ``res_far0``; the largest |κ_far| against ``res_far``; a
    quality ratio only with its numerator's amplitude; the readouts null exactly with their note."""
    r0, r = pt["res_far0"], pt["res_far"]
    nE = len(pt["E"])
    for k in range(nE):
        for key in ("kf0", "eps0"):
            v = pt[key][k]
            assert v is None or abs(v) >= r0, (where, key, k, v)
        assert pt["kf_max"][k] is None or pt["kf_max"][k] >= r, (where, "kf_max", k)
        for g_, vals in pt["groups"].items():
            assert vals[k] is None or abs(vals[k]) >= r0, (where, g_, k)
        con = {T_: vals[k] for T_, vals in pt["connected"].items()}
        assert all(v is None or v >= r0 for v in con.values()), (where, "connected", k)
        q = pt["quality"]
        assert all((q["leak"][s_][k] is None) == (con["0"] is None) for s_ in "ABC"), (where, "leak", k)
        assert all((q["triple"][s_][k] is None) == (con["ABC"] is None) for s_ in "ABC"), (where, "triple", k)
        assert all((q["scattering"][pr][s_][k] is None) == (con[pr] is None) for pr in ("AB", "AC", "BC")
                   for s_ in pr), (where, "scattering", k)
    assert pt.get("kint0") is None or abs(pt["kint0"]) >= r0, (where, "kint0")
    for m in msgs:
        meas, note = m.get("meas") or {}, m.get("meas_note") or {}
        k = m.get("k", -1)
        if not meas or k is None or k < 0:
            continue
        for key in ("kf0", "kint0"):
            assert meas.get(key) is None or abs(meas[key]) >= r0, (where, k, key)
        assert meas.get("kf_max") is None or meas["kf_max"] >= r, (where, k)
        for key in ("kf0", "kf_max", "kint0", "leak", "scat", "scat_AB", "triple", "c_b", "pairs", "thin_ratio"):
            if key in meas:
                assert (meas[key] is None) == (key in note), (where, k, key)
        assert (meas.get("kf0") is None) == (pt["kf0"][k] is None), (where, k)
        assert meas.get("kf0") is None or meas["kf0"] == pytest.approx(pt["kf0"][k], rel=1e-4)
        for key, num in (("leak", "0"), ("scat", "AC"), ("scat_AB", "AB"), ("triple", "ABC"), ("c_b", "B")):
            if key in meas:
                assert (meas[key] is None) == (pt["connected"][num][k] is None), (where, k, key)


@pytest.mark.skipif(not ATLAS_DIR, reason="LFVIZ_R03_ATLAS=<recordings folder of a private build>")
@pytest.mark.parametrize("atlas_id", ["closing", "width", "wall", "window"])
def test_built_atlases_show_no_far_field_value_below_the_screens_threshold(built, atlas_id):
    """Nothing below a screen's far-field threshold is shown as a value (review R-E3, E3-2; P-E3's rule; review R-W3,
    W3-1: every far-field quantity, ``_no_value_below``); the thresholds are the screen's, for «Closing a slit» the
    closure's (``RES_FAR_SCREEN``)."""
    man, pts = _points(built, atlas_id)
    vals = [c["values"] for c in man["controls"]]
    for i, msgs in pts:
        want = MOD.RES_FAR_SCREEN[atlas_id]
        if atlas_id == "closing":
            want = want[vals[1][i % len(vals[1])]]
        r0, r = want
        pt = [m for m in msgs if m.get("type") == "r03_point"][0]
        assert (pt["res_far0"], pt["res_far"]) == (r0, r), (atlas_id, i)
        _no_value_below(pt, msgs, (atlas_id, i))


@pytest.mark.skipif(not ATLAS_DIR, reason="LFVIZ_R03_ATLAS=<recordings folder of a private build>")
def test_built_readme_tables_are_the_builds(built):
    """The README's five result tables (EN and RU) are ``r03_tables.py``'s output for the build: every row of every
    table is in the README of its language (review R-W3, W3-3, W3-7)."""
    spec = importlib.util.spec_from_file_location("r03_tables", Path(__file__).with_name("r03_tables.py"))
    tab = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tab)
    t = tab.tables(ATLAS_DIR)
    folder = Path(__file__).resolve().parents[1]
    for lang, name in (("en", "README.md"), ("ru", "README.ru.md")):
        text = (folder / name).read_text(encoding="utf-8")
        missing = [(tname, line) for tname, tt in t.items() for line in tt[lang].splitlines() if line not in text]
        assert not missing, (name, missing[:3], len(missing))


@pytest.mark.skipif(not ATLAS_DIR, reason="LFVIZ_R03_ATLAS=<recordings folder of a private build>")
@pytest.mark.parametrize("rid", ["eight", "looped"])
def test_built_recording_captions(built, rid):
    """The captions' numbers are the recordings' own results (κ at the centre to its four printed digits and its error
    to two; the masks' and the plugs' |c_AB|/|c_A| at θ = 0 and E₀, both runs of «looped»: review R-W3, W3-5), and no
    far-field value below the run's thresholds in a result."""
    msgs = [protocol.peek_meta(m) for m in _read(Path(ATLAS_DIR) / V / built["recordings"][rid]["file"])]
    res = [m for m in msgs if m.get("type") == "r03_result"]
    assert res, rid
    assert all(m.get("ok", True) is not False for m in msgs if m.get("type") == "check" and not m.get("info"))
    for n, r in enumerate(res):
        _no_value_below(r, [], (rid, n))
    caps = [c for c in VIZ["recordings"] if c["id"] == rid][0]["captions"]
    if rid == "eight":
        r = res[-1]
        args = caps[3]["text"].args
        assert args["k"] == pytest.approx(r["kn0"], rel=2e-4)
        assert args["e"] == pytest.approx(r["err_near0"], rel=0.05)
    else:
        # the plugs' world reaches its end before the switch (its result first), then the masks' world ends
        assert len(res) == 2, "both worlds end within the recording"
        plug, mask = res
        assert plug["kn_max"] < 1e-2 < mask["kn_max"]
        E = mask["E"]
        k = min(range(len(E)), key=lambda i: abs(E[i] - 1.0))
        args = caps[3]["text"].args
        assert args["m"] == pytest.approx(mask["connected"]["AB"][k] / mask["connected"]["A"][k], abs=0.005)
        assert args["p"] == pytest.approx(plug["connected"]["AB"][k] / plug["connected"]["A"][k], rel=0.05)
