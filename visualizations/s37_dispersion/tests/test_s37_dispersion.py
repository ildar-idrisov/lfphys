# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S37's benches, worlds and screens (AB4 design ``lfphys/sources/explore_AB4_2026-12-19_design.md`` §3.3; README.md of
this folder).

Fast (always): the registry's checks and the bench as a bench (a task sheet, no questions, the variants on the grid);
the processing of review AB4-S37 (2026-12-23) added: N-SF66's violet and blue lines over the turn (E1), the Watch's
lag from the arrival map and the two prisms' white image (S1, E3), the slit's distance (S2), the sodium doublet's 2:1
and its band (S3), the iris's diffraction against the 1-D MTF of a round pupil (S4), the luminous share weighted by
the light (S5), the white light's refinement at total-reflection edges against direct traces (S10), the README's
colours, rainbow and prism numbers that no test pinned (S8);
the prism bench against closed forms (the minimum deviation for the five glasses; the design's spreads at the d line's
minimum to their printed digits; N-SF66's h line totally reflected); the white light's interpolation against direct
traces between the nodes; the light's ledger; a line's power on the screen kept by the binning; the yellow pairs'
ways (resolved with a narrow slit, merged with a wide one); the rainbow against Descartes (the drop's primary at 400,
550, 700 nm and its secondary) and the flask's limits (a vanishing wall gives the drop's bow; the design's 42.946°);
the filters against SCHOTT's printed colours; one point of each atlas as the builder runs it, every check ✓; the
Watch captions' numbers against runs of their presets; the README's numbers.

With ``LFVIZ_S37_ATLAS=<a recordings folder>`` (a private build of ``site/record.py --world s37_dispersion``, or CI's
record job): the files of the keys this code expects; every built point's checks ✓; the bench's ways on the built
atlases (the minimum read on the turning table and the wrong n away from it; the slit's widest resolving width per glass;
the colours through filters); the README's printed numbers against the built atlases."""

from __future__ import annotations

import gzip
import itertools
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
import sitelib  # noqa: E402

from lfviz import headless, registry  # noqa: E402
from s37_dispersion import viz as VZ  # noqa: E402
from s37_dispersion.engine import colour_bench as CB  # noqa: E402
from s37_dispersion.engine import prism_bench as PB  # noqa: E402
from s37_dispersion.engine import rainbow_bench as RB  # noqa: E402
from s37_dispersion.engine import worlds as W  # noqa: E402

V = "s37_dispersion"
VIZ = registry.load(V)
SPECS = {s["id"]: s for s in registry.atlases_of(VIZ)}
ATLAS_DIR = os.environ.get("LFVIZ_S37_ATLAS")
BUILT = pytest.mark.skipif(not ATLAS_DIR, reason="LFVIZ_S37_ATLAS=<recordings folder of a private build>")
README = (HERE.parents[1] / "README.md").read_text(encoding="utf-8")
README_RU = (HERE.parents[1] / "README.ru.md").read_text(encoding="utf-8")
MM_RU = "\u043c\u043c"  #: «mm» in README.ru.md (no Cyrillic in code lines: test_i18n)
#: the READMEs with every run of white space as one space (a phrase may be broken across lines)
FLAT = re.sub(r"\s+", " ", README)
FLAT_RU = re.sub(r"\s+", " ", README_RU)


def _ru_(x: str) -> str:
    return x.replace(".", ",").replace(" mm", " " + MM_RU)


def _both(*texts):
    """Each text in README.md and, with a decimal comma and the Russian «mm», in README.ru.md."""
    for t in texts:
        assert t in FLAT, t
        assert _ru_(t) in FLAT_RU, _ru_(t)


def _sgn(x: float, digits: int = 3) -> str:
    """+0.396 / −0.383 (a true minus sign, as the READMEs print it)."""
    return f"{x:+.{digits}f}".replace("-", "−")


def _run(aid, values, spec=None):
    spec = spec or SPECS[aid]
    msgs = []
    oc = headless.run_spec(V, spec["preset"], A.params_of(spec, values), spec["seed"], A.clock_of(spec), spec["stop"],
                           emit=lambda m, b=None: msgs.append(m), end_reason="atlas")
    return oc, msgs


def _checks(msgs):
    return {m["id"]: m for m in msgs if m.get("type") == "check"}


def _assert_checks(msgs):
    c = _checks(msgs)
    failed = [k for k, m in c.items() if m.get("ok") is False
              or (m.get("ok") is None and not m.get("info") and m.get("rel") is not None
                  and abs(m["rel"]) > (m.get("tol") or 1e-9))]
    assert not failed, [(k, c[k].get("value"), c[k].get("ref")) for k in failed]
    return c


def _frames(msgs):
    return [m for m in msgs if m.get("type") == "frame"]


# --- the registry, the task sheet -----------------------------------------------------------------------------------
def test_the_world_passes_the_registry_and_its_bench_is_a_bench():
    assert registry.check(VIZ) == [] and not registry.check_screens(VIZ)
    ws = VZ.WORKSHEET
    assert not {"questions", "teacher", "grading", "equipment"} & set(ws)
    assert ws["goal"] and ws["bench"] and ws["procedure"] and ws["record"]
    for v in ws["variants"]:
        for sid, vals in v.get("values", {}).items():
            st = next(s for s in VZ.STEPS if s["id"] == sid)
            for k, x in vals.items():
                assert x in next(c for c in st["controls"] if (c.get("param") or c.get("id")) == k)["values"]
    # the task sheet's bench is the code's
    b0 = ws["bench"][0].msgid
    assert "f = 500 mm" in b0 and "faces 50 mm" in b0 and "10 mm high" in b0 and "iris of 12 mm" in b0
    assert PB.PRISM_FACE == 50.0 and PB.SLIT_H == 10.0 and 2 * PB.IRIS_R == 12.0
    lens = PB.build({"glass": "schott_n_bk7"})
    n = float(PB.glass_n(PB.LENS_GLASS, PB.LAM_D))
    f = 1.0 / ((n - 1) * (2 / PB.LENS_R - (n - 1) * PB.LENS_T / (n * PB.LENS_R ** 2)))
    assert abs(f - 500.0) < 1.0, f  # Gullstrand's thick lens: the bench's «f = 500 mm»
    assert lens["screen"] is not None
    assert "2 mm thick" in ws["bench"][1].msgid and CB.FILTER_MM == 2.0
    for st in VZ.STEPS:
        assert not st.get("laws")  # the references live in the README and the drawer, never beside the fit


# --- the prism against closed forms -----------------------------------------------------------------------------------
#: the design's (P): n_d, δ_min(d), and at d's minimum the h–r and F–C spreads (degrees), printed to their digits
DESIGN_P = {"sio2_malitson": (1.45846, 33.644, 1.218, 0.567), "schott_n_bk7": (1.51680, 38.647, 1.537, 0.710),
            "schott_n_f2": (1.62005, 48.197, 3.873, 1.676), "schott_n_sf11": (1.78472, 66.343, 10.249, 4.001),
            "schott_n_sf66": (1.92286, 88.070, None, 11.639)}


@pytest.mark.parametrize("glass", list(PB.GLASSES))
def test_the_prism_gives_the_closed_form_minimum_and_the_designs_spreads(glass):
    b = PB.build({"glass": glass, "slit_mm": 0.5})
    nd, dmin, hr, fc = DESIGN_P[glass]
    assert f"{b['n_d']:.5f}" == f"{nd:.5f}"
    c = PB.chief(b, PB.LAM_D)
    assert c["fate"] == "screen"
    assert abs(c["dev"] - PB.min_deviation_closed(b["n_d"])) < 1e-10
    assert f"{c['dev']:.3f}" == f"{dmin:.3f}"
    lines = {k: PB.chief(b, v) for k, v in (("h", 404.6561), ("r", 706.5188), ("F", 486.1327), ("C", 656.2725))}
    assert f"{lines['F']['dev'] - lines['C']['dev']:.3f}" == f"{fc:.3f}"
    if hr is None:
        assert lines["h"]["fate"] == "trapped"  # n_h sin 30° ≥ 1: total reflection at the second face
    else:
        assert f"{lines['h']['dev'] - lines['r']['dev']:.3f}" == f"{hr:.3f}"


def test_the_screen_is_at_one_metre_and_the_slit_is_focused():
    b = PB.build({"glass": "schott_n_f2", "slit_mm": 0.5})
    assert np.linalg.norm(b["sc_c"] - b["P_exit"]) == pytest.approx(PB.L_SCREEN, abs=1e-9)
    # the slit's image: two rays from its centre through the iris at ±0.5 mm meet on the screen
    sc = b["screen"]
    us = []
    for y in (0.5, -0.5):
        c = PB.chief(b, PB.LAM_D, y_iris=y)
        us.append(c["u"])
    assert abs(us[0] - us[1]) < 1e-6
    assert PB.chief(b, PB.LAM_D)["u"] == pytest.approx(0.0, abs=1e-9)
    assert sc.pose.origin is not None


@pytest.mark.parametrize("glass,inc,lams", [("schott_n_sf66", None, (471.0, 475.0, 485.0, 505.0, 655.0)),
                                            ("schott_n_sf11", 52.0, (531.0, 535.0, 545.0, 575.0)),
                                            ("schott_n_bk7", 30.0, (421.0, 425.0, 435.0, 585.0)),
                                            ("schott_n_sf11", None, (405.0, 455.0, 545.0, 635.0, 725.0))])
def test_white_light_refinement_agrees_with_direct_traces(glass, inc, lams):
    """S10: near a total-reflection edge (N-SF66 at its minimum: 469 nm; N-SF11 at 52°: 529 nm; N-BK7 at 30°: 420 nm)
    and away from one, the place the drawn spectrum interpolates through its refined nodes agrees with direct traces
    at wavelengths between them within twice the refinement's tolerance (half a bin, or 1/20 of the image's rms width),
    which the refinement checks at the intervals' middles."""
    from lfphys.core.optics import materials
    b = PB.build({"glass": glass, "slit_mm": 0.5, "incidence": inc})
    sp = PB.spectrum(b, "lamp", m_v=PB.image_height(b))
    tr = [x for x in sp["traced"] if x["c"] is not None]
    pc = materials.Pchip(np.array([x["lam"] for x in tr]), np.array([x["c"] for x in tr]))
    errs = []
    for lam in lams:
        r = PB.trace_lambda(b, lam, n_iris=PB.N_IRIS_WHITE)
        m = ~r["ghost"]
        W_ = r["w"][m].sum()
        c = float(np.sum(r["u"][m] * r["w"][m]) / W_)
        rms = float(np.sqrt(np.sum((r["u"][m] - c) ** 2 * r["w"][m]) / W_))
        errs.append((lam, abs(float(pc(lam)) - c) / PB.tol_place(rms)))
    assert all(e <= 2.0 for _l, e in errs), errs
    # the refinement's own record: an interval outside the tolerance was halved and both halves checked, down to the
    # finest step
    mids = {round(x[0], 6) for x in sp["refined"]}
    for x in sp["refined"]:
        if not x[5] and x[4] >= 3 * PB.MIN_DLAM:
            assert round(x[0] - x[4] / 4, 6) in mids and round(x[0] + x[4] / 4, 6) in mids, x
    assert PB.tol_place(0.0) == PB.BIN / 2 and PB.tol_place(2.0) == pytest.approx(0.1)
    assert PB.REFINE_P == 0.02 and PB.MIN_DLAM == 0.3125
    assert "the power within 2 %" in FLAT and "down to 0.3125 nm" in FLAT
    _both("0.3125")


def test_the_watch_and_the_two_prisms_are_the_runs():
    """S1, E3: the Watch's captions against the runs of their presets — the lag from the run's arrival map (the
    earliest light in each bin, which the view draws), the two prisms' spread, their slit image's width at half its
    brightness, white in its middle (the chromaticity of all the light on the screen within 0.01) and coloured at its
    edges."""
    from lfphys.tools import colour
    sims = {}
    for pre in ("newton", "recombine"):
        sims[pre] = VZ.Simulation(dict(VZ.SCHEMA.presets[pre]["params"]), 1, lambda m, b=None: None).shots[0]
    s = sims["newton"]
    sp, ch = s["sp"], s["chief"]
    j = lambda x: int(np.floor((x - sp["u0"]) / PB.BIN))  # noqa: E731
    lag = (sp["arr"][j(ch["405"]["u"])] - sp["arr"][j(ch["656"]["u"])]) / PB.C_MM_S * 1e12
    assert f"{lag:.1f}" == f"{VZ.WATCH['lag_ps']:.1f}", lag
    s2 = sims["recombine"]
    sp2, ch2 = s2["sp"], s2["chief"]
    assert f"{abs(ch2['405']['u'] - ch2['656']['u']):.1f}" == f"{VZ.WATCH['spread2']:.1f}"
    Y = sp2["xyz"][:, 1]
    lit = np.flatnonzero(Y >= 0.5 * Y.max())
    assert f"{(lit[-1] - lit[0] + 1) * PB.BIN:.1f}" == f"{VZ.WATCH['img2']:.1f}"
    xy_all = colour.chromaticity(sp2["xyz"].sum(axis=0))
    mid = (lit[0] + lit[-1]) // 2
    for k in range(mid - 10, mid + 11):  # the middle 1 mm
        assert np.abs(colour.chromaticity(sp2["xyz"][k]) - xy_all).max() < 0.01, k
    for k in (lit[0] - 2, lit[-1] + 2):  # just beyond the half-brightness edges: coloured
        assert np.abs(colour.chromaticity(sp2["xyz"][k]) - xy_all).max() > 0.1, k
    # the captions print these numbers
    caps = {r["id"]: [c["text"] for c in r["captions"]] for r in VZ.VIZ["recordings"]}
    assert any(f"{VZ.WATCH['lag_ps']:.1f} ps" in str(c) for c in caps["newton"])
    assert any(f"{VZ.WATCH['spread2']:.1f} mm apart" in str(c) and f"{VZ.WATCH['img2']:.1f} mm wide" in str(c)
               for c in caps["recombine"])


def test_the_ledger_closes_and_the_binning_keeps_a_lines_power():
    b = PB.build({"glass": "schott_n_bk7", "slit_mm": 0.3, "light": "na"})
    sp = PB.spectrum(b, "na", m_v=1.0)
    for r in sp["raw"]:
        assert abs(r["balance"]) < 1e-12
    # the luminance summed over the bins: the lines' power deposited (more than the diffraction kernel's half-width
    # inside the window, so that its blur stays in the window), through the CIE y
    from lfphys.tools import colour
    tot = 0.0
    for r, ln in zip(sp["raw"], PB.lines_of("na")):
        J = (len(r["K"]) - 1) // 2
        Jm = max((len(x["K"]) - 1) // 2 for x in sp["raw"])
        inw = (r["u"] > sp["u0"] + (Jm + 1) * PB.BIN) & (r["u"] < sp["u0"] + (sp["n"] - Jm - 2) * PB.BIN)
        assert J >= 1
        tot += float(np.sum(r["w"][inw])) * ln["L"] / (1.0 * PB.BIN) * PB.KM * float(colour.cmf(np.array([ln["lam"]]), "y")[0])
    assert float(sp["xyz"][:, 1].sum()) == pytest.approx(tot, rel=1e-12)
    assert sp["Y_main"] + sp["Y_ghost"] == pytest.approx(tot, rel=1e-12) and sp["Y_ghost"] > 0


def test_white_lights_ghosts_are_drawn():
    """The ghosts of white light (light split off by a partial reflection) are deposited where they fall: the drawn
    ghost luminance equals what the traced ghost hits carry inside the window (review S8, C6)."""
    b = PB.build({"glass": "schott_n_bk7", "slit_mm": 0.5})
    sp = PB.spectrum(b, "lamp", m_v=1.0, refine=False)
    from lfphys.tools import colour
    lam = np.array([r["lam"] for r in sp["raw"]])
    dl = PB._trapezoid(lam)
    Jm = max((len(x["K"]) - 1) // 2 for x in sp["raw"])
    lo, hi = sp["u0"] + (Jm + 1) * PB.BIN, sp["u0"] + (sp["n"] - Jm - 2) * PB.BIN
    want = 0.0
    for r, d in zip(sp["raw"], dl):
        gh = r["ghost"] & (r["u"] > lo) & (r["u"] < hi)
        want += float(r["w"][gh].sum()) * float(PB.lamp_radiance(r["lam"])) * d / PB.BIN * PB.KM * \
            float(colour.cmf(np.array([r["lam"]]), "y")[0])
    assert want > 0 and sp["Y_ghost"] == pytest.approx(want, rel=1e-9)
    assert float(sp["xyz"][:, 1].sum()) == pytest.approx(sp["Y_main"] + sp["Y_ghost"], rel=1e-9)
    # the main light is smooth: no comb of line images between the traced wavelengths (the interpolation's grid)
    Y = sp["xyz"][:, 1]
    core = Y > 0.3 * Y.max()
    d2 = np.abs(np.diff(Y, 2))[core[1:-1]]
    assert d2.max() < 0.02 * Y.max(), d2.max() / Y.max()


def test_the_luminous_share_is_weighted_by_the_light():
    """S5: «Light on the screen» weighs each traced wavelength by the light's radiance × V(λ) × its share of the axis,
    and counts the ghosts that reach the screen (C3)."""
    from lfphys.tools import colour
    tr = [{"lam": 450.0, "share": 0.5, "ghost": 0.1, "L": 1.0, "dlam": 10.0},
          {"lam": 555.0, "share": 0.8, "ghost": 0.0, "L": 3.0, "dlam": 5.0}]
    v = [float(colour.cmf(np.array([x["lam"]]), "y")[0]) * x["L"] * x["dlam"] for x in tr]
    want = 100 * (v[0] * 0.6 + v[1] * 0.8) / (v[0] + v[1])
    assert W.PrismWorld._luminous_share({"traced": tr}) == pytest.approx(want, rel=1e-12)


def test_the_irises_diffraction_is_a_round_pupils():
    """S4: the line-spread table built from the engine's Airy pattern has the Fourier transform of the 1-D MTF of a
    round pupil, (2/π)(acos s − s√(1 − s²)), s = π f (f per unit of v), within 0.005 (its tails beyond v = 120 put
    back); the kernel on the screen at the bench's aperture is about 0.05 mm wide and keeps the light."""
    v, L, inside = PB._lsf_table()
    assert 0.99 < inside < 1.0
    for f in (0.05, 0.1, 0.2, 0.3):
        ft = 2 * float(np.trapezoid(L * np.cos(2 * math.pi * f * v), v)) / inside
        s_ = math.pi * f
        assert ft == pytest.approx((2 / math.pi) * (math.acos(s_) - s_ * math.sqrt(1 - s_ * s_)), abs=0.005), f
    b = PB.build({"glass": "schott_n_bk7", "slit_mm": 0.1})
    na, tc = PB._cone(b, 578.0)
    assert na == pytest.approx(PB.IRIS_R / (b["z_lens"] - b["z_slit"]) / PB.image_height(b), rel=0.05)
    K = PB.diffraction_kernel(578.0, na, tc)
    assert K.sum() == pytest.approx(1.0, rel=1e-12) and 0.6 < K.max() < 0.75
    assert PB.diffraction_kernel(578.0, None).tolist() == [1.0]


def test_line_lamps_lines_and_their_assumed_powers():
    hg = PB.lines_of("hg")
    lams = [round(x["lam"], 2) for x in hg]
    assert 404.66 in lams and 435.83 in lams and 546.07 in lams and 576.96 in lams and 579.07 in lams
    assert {x["strength"] for x in hg} <= set(PB.CLASS_POWER)
    na = PB.lines_of("na")
    assert [round(x["lam"], 3) for x in na] == [588.995, 589.592]
    # S3: the doublet at the optically thin 2 : 1 (g·A of the upper levels), a medium Hg line 0.2 of a strong one
    assert na[0]["L"] / na[1]["L"] == pytest.approx(2.0, rel=1e-12)
    by = {round(x["lam"], 2): x for x in hg}
    assert by[576.96]["L"] / by[546.07]["L"] == pytest.approx(PB.CLASS_POWER["medium"] / PB.CLASS_POWER["strong"])
    assert PB.CLASS_POWER == {"strong": 1.0, "medium": 0.2} and PB.NA_D2_D1 == 2.0
    assert "a strong line 1, a medium line 0.2" in FLAT
    _both("D2 : D1 = 2 : 1", "1000 : 500", "4 · 0.616 : 2 · 0.614")
    # the readouts' and the goniometers' wavelengths are the lamp data's lines (C12)
    from lfphys.core import data_optics as DO
    data = {round(x["lambda_nm"], 4) for el in ("Hg",) for x in DO.lamp_lines(el, 380.0, 780.0)}
    for k in ("405", "436", "546", "577", "579"):
        assert round(W.LINES[k], 4) in data, k
    assert W.LINES["577"] < W.LINES["579"]


def test_the_sodium_doublets_band():
    """S3: the widest slit that still shows the sodium doublet as two lines (a dip of 1 % or more) through N-SF11 and
    N-SF66, at D2 : D1 = 2 : 1 (drawn) and 1 : 1 (a self-absorbed lamp): the README's band."""
    sim = W.PrismWorld.__new__(W.PrismWorld)
    sim.light = "na"
    widest = {}
    try:
        for ratio in (2.0, 1.0):
            PB.NA_D2_D1 = ratio
            for g in ("schott_n_sf11", "schott_n_sf66"):
                mv = PB.image_height(PB.build({"glass": g}))
                ok = [w for w in W.SLITS if sim._pair(PB.spectrum(PB.build({"glass": g, "slit_mm": w, "light": "na"}),
                                                               "na", m_v=mv))[1] >= 1.0]
                widest[(g, ratio)] = max(ok)
    finally:
        PB.NA_D2_D1 = 2.0
    _both(f"N-SF11 (≤ {widest[('schott_n_sf11', 2.0)]:g}–{widest[('schott_n_sf11', 1.0)]:g} mm)",
          f"N-SF66 (≤ {widest[('schott_n_sf66', 2.0)]:g}–{widest[('schott_n_sf66', 1.0)]:g} mm)")


def test_the_pairs_dip_looks_beyond_each_centroid():
    """The dip's search window: the highest light on each side within half the pair's distance beyond each centroid
    (line images whose peaks lie outside their centroids, C2)."""
    sim = W.PrismWorld.__new__(W.PrismWorld)
    sim.light = "hg"
    u0, n = -2.0, 80
    u = u0 + (np.arange(n) + 0.5) * PB.BIN
    # two lines at centroids ±0.5 mm whose peaks lie 0.2 mm further out, the light between them half the peaks
    Y = 0.5 + 0.5 * np.exp(-((np.abs(u) - 0.725) / 0.05) ** 2)  # the peaks at bins' centres
    Y[np.abs(u) > 1.0] = 0.0
    sp = {"traced": [{"lam": 576.9598, "c": -0.5}, {"lam": 579.0663, "c": 0.5}], "xyz": np.stack([Y, Y, Y], 1),
          "u0": u0, "n": n, "bin": PB.BIN}
    sep, dip = sim._pair(sp)
    assert sep == pytest.approx(1.0) and dip == pytest.approx(50.0, abs=1.0)


def test_n_sf66_violet_and_blue_over_the_turn():
    """E1: N-SF66's violet line (n_h 2.009 ≥ 2) is totally reflected at every angle of the table; its blue line
    (n_g 1.983) is too below about 79°, and above it leaves the prism at grazing incidence and misses the screen."""
    for inc in W.INCIDENCES:
        b = PB.build({"glass": "schott_n_sf66", "incidence": inc})
        assert PB.chief(b, W.LINES["405"])["fate"] == "trapped", inc
        g = PB.chief(b, W.LINES["436"])["fate"]
        assert g == ("trapped" if inc < 80 else "missed"), (inc, g)
    assert "its blue line (n_g 1.983) leaves it only at grazing incidence (from 80°)" in FLAT
    assert "the blue beside the screen from 80°" in FLAT
    _both("(n_g 1.983)", "(n_h 2.009, n sin 30° ≥ 1)", "80°")


def test_the_benchs_numbers_in_the_readme():
    """S2, N3, N4, S8 (R10, C18): the slit's distance before the lens, the incidence of each glass's minimum, the
    vertical magnification, the goniometer's 0.05° in n, and the violet's own minimum beyond the green's."""
    d, mv, dn, iv = [], [], [], {}
    for g in PB.GLASSES:
        b = PB.build({"glass": g, "slit_mm": 0.5})
        d.append(b["z_lens"] - b["z_slit"])
        mv.append(PB.image_height(b))
        _both(f"| {b['n_d']:.5f} | {b['i_min']:.2f}° |")
        dmin = PB.min_deviation_closed(b["n_d"])
        dn.append(math.cos(math.radians((60 + dmin) / 2)) / (2 * math.sin(math.radians(30))) * math.radians(0.05))
        n4, n5 = float(PB.glass_n(g, W.LINES["405"])), float(PB.glass_n(g, W.LINES["546"]))
        if n4 / 2 < 1:
            iv[g] = PB.min_dev_incidence(n4) - PB.min_dev_incidence(n5)
    _both(f"{min(d):.0f}–{max(d):.0f} mm", f"{min(mv):.2f}–{max(mv):.2f}",
          f"{min(dn) * 1e4:.1f}–{max(dn) * 1e4:.1f}·10⁻⁴",
          f"{iv['schott_n_bk7']:.2f}° (N-BK7), {iv['schott_n_f2']:.2f}° (N-F2), {iv['schott_n_sf11']:.2f}° (N-SF11)")


# --- the rainbow ------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("lam,design", [(400.0, 40.567), (550.0, 41.834), (700.0, 42.440)])
def test_the_drops_primary_bow_is_descartes(lam, design):
    e = RB.sky_edges("drop", lam)
    d = RB.descartes_alpha(RB.Water().n(lam), 2)
    assert abs(e["edge_water"] - d) < 1e-5
    assert f"{e['edge_water']:.3f}" == f"{design:.3f}"


def test_the_drops_secondary_bow_and_alexanders_band():
    e = RB.sky_edges("drop", 550.0)
    assert abs(e["sec"] - RB.descartes_alpha(RB.Water().n(550.0), 3)) < 1e-5
    assert f"{e['sec'] - e['edge_water']:.3f}" == "9.497"  # the design's Alexander's band at 550 nm


def test_the_flask_against_its_limits_and_the_design():
    thin = RB.sky_edges("flask_bf33", 550.0, wall=1e-4)
    assert abs(thin["edge_water"] - RB.sky_edges("drop", 550.0)["edge_water"]) < 1e-3
    e = RB.sky_edges("flask_bf33", 550.0)
    hi = RB.sky_edges("flask_hi", 550.0)
    assert f"{e['edge_ga']:.3f}" == "42.946" and f"{e['edge_water']:.3f}" == "46.131"
    assert e["edge_ga"] < hi["edge_ga"] < e["edge_ga"] + 0.03  # the band's upper end: a few hundredths further
    # the bow by the glass's outer surface carries some twenty times the light of the one by the water's surface
    assert f"{100 * e['share_ga']:.2f}" == "5.10" and f"{100 * e['share_water']:.2f}" == "0.23"
    # the README's numbers of the flask: the shares, the wall's sensitivity, air's index (S8: R5, R6)
    w1, w2 = (RB.sky_edges("flask_bf33", 550.0, wall=w)["edge_ga"] for w in (1.0, 2.0))
    d = RB.sky_edges("drop", 550.0)["edge_water"]
    a = RB.sky_edges("drop", 550.0, air_rel=1.00028)["edge_water"]
    _both(f"(42.946°, {100 * e['share_ga']:.2f} %", f"({e['edge_water']:.3f}°, {100 * e['share_water']:.2f} %)",
          f"{w1 - d:.3f}°", f"{w2 - d:.3f}°", f"{_sgn(w1 - e['edge_ga'])}°", f"{_sgn(w2 - e['edge_ga'])}°",
          f"{_sgn(a - d)}°")


def test_the_suns_disc_and_the_skys_solid_angle():
    """C8, C9: the Sun's disc is the IAU's nominal radius over the astronomical unit (0.266°); the sky's radiance times
    each bin's solid angle, summed, gives back the light that leaves the drop (relative to the launched beam)."""
    assert RB.SUN_RADIUS_DEG == pytest.approx(math.degrees(math.asin(695700.0 / 149597870.7)), rel=1e-9)
    _both(f"{RB.SUN_RADIUS_DEG:.3f}°")
    lam = 550.0
    r = RB.trace_lambda("drop", lam, n_b=600)
    sky = RB.sky("drop", "lamp", lams=np.array([lam, lam + 10.0]), n_b=600)
    edges = np.linspace(0.0, RB.ALPHA_MAX, len(sky["alpha"]) + 1)
    solid = 2 * math.pi * (np.cos(np.radians(edges[:-1])) - np.cos(np.radians(edges[1:])))
    from lfphys.tools import colour
    cy = float(colour.cmf(np.array([lam]), "y")[0]) * RB.KM
    cy2 = float(colour.cmf(np.array([lam + 10.0]), "y")[0]) * RB.KM
    r2 = RB.trace_lambda("drop", lam + 10.0, n_b=600)
    src = RB.source("lamp", np.array([lam, lam + 10.0])) * 10.0
    inside = lambda rr: float(rr["w"][rr["alpha"] < RB.ALPHA_MAX].sum())  # noqa: E731
    want = src[0] * cy * inside(r) + src[1] * cy2 * inside(r2)
    got = float(sum(((sky[k][:, 1]) * solid).sum() for k in ("k1", "k2", "other")))
    assert got == pytest.approx(want, rel=1e-9)


def test_the_sodium_lamps_rainbow_uses_the_doublets_ratio():
    """C17: the rainbow's sodium lamp weighs its lines as the prism bench does (2 : 1): the sky's luminance times the
    bins' solid angles is the two lines' light leaving the drop, each by its power."""
    from lfphys.core import data_optics as DO
    from lfphys.tools import colour
    lines = DO.lamp_lines("Na", 580.0, 600.0)
    assert [PB.line_power("na", x) for x in lines] == [2.0, 1.0]
    sky = RB.sky("drop", "na", n_b=600)
    edges = np.linspace(0.0, RB.ALPHA_MAX, len(sky["alpha"]) + 1)
    solid = 2 * math.pi * (np.cos(np.radians(edges[:-1])) - np.cos(np.radians(edges[1:])))
    want = 0.0
    for x in lines:
        r = RB.trace_lambda("drop", x["lambda_nm"], n_b=600)
        want += PB.line_power("na", x) * float(colour.cmf(np.array([x["lambda_nm"]]), "y")[0]) * RB.KM * \
            float(r["w"][r["alpha"] < RB.ALPHA_MAX].sum())
    got = float(sum((sky[k][:, 1] * solid).sum() for k in ("k1", "k2", "other")))
    assert got == pytest.approx(want, rel=1e-9)


def test_part_1s_range_and_its_axis():
    """S9 (C13): Lab part 1's table for N-BK7 in the mercury lamp's light turns over 31–82° (every goniometer reads at
    every position, the first and the last too: the cut the README states), the longest such run, with the minimum."""
    sim = W.PrismWorld({**VZ.SCHEMA.presets["prism"]["params"], "light": "hg", "turn_range": "lit"}, 1,
                       lambda m, b=None: None)
    assert sim.incs[0] == 31.0 and sim.incs[-1] == 82.0 and sim.positions == sim.incs
    assert all(a < b for a, b in zip(sim.positions, sim.positions[1:]))
    for s_ in sim.shots:
        assert all(s_["meas"][f"dev_{k}"] is not None for k in ("405", "436", "546", "577"))
    assert any(abs(x - sim.ref["i_min"]) < 1e-3 for x in sim.positions)
    assert "N-BK7 31–82°" in FLAT


def test_the_interpolation_check_fails_where_light_is_left_out():
    """C14: the world's check «interp» fails when the light in the intervals left outside the tolerance at the finest
    step reaches 1 % of the image's."""
    sim = W.PrismWorld.__new__(W.PrismWorld)
    sim.ref = PB.build({"glass": "schott_n_bk7"})
    sim.light, sim.mode, sim.m_v, sim.t = "lamp", "turn", 1.13, 0.0
    sim.positions = sim.incs = [49.0]
    got = []
    sim.emit = lambda m, b=None: got.append(m)
    tr = [{"lam": 500.0, "share": 0.5, "dlam": 10.0, "L": 1.0}, {"lam": 500.3125, "share": 0.5, "dlam": 0.625, "L": 1.0},
          {"lam": 510.0, "share": 0.5, "dlam": 10.0, "L": 1.0}]
    for left, ok in ((0.625, False), (0.0, True)):
        got.clear()
        refined = [(500.3125, 1.0, 0.025, 0.0, 0.625, False)] if left else []
        sim.shots = [{"sp": {"traced": tr, "refined": refined, "raw": [{"balance": 0.0}]}, "b": sim.ref}]
        sim._checks()
        c = next(m for m in got if m.get("id") == "interp")
        assert c["ok"] is ok, c


def test_the_blend_of_two_line_images():
    """C5: between two traced wavelengths the drawn image blends their line images by the interpolation's fraction (the
    nearer node's shape weighs more): N-SF66 at its minimum from 480 to 500 nm, where the image narrows from about 8 to
    3 mm rms. The drawn light's second moment is the blend's, not the reversed blend's."""
    from lfphys.tools import colour
    b = PB.build({"glass": "schott_n_sf66", "slit_mm": 0.5})
    sp = PB.spectrum(b, "lamp", lams=[480.0, 500.0], m_v=1.0, refine=False, diffraction=False)
    r0, r1 = sp["raw"]
    u = sp["u0"] + (np.arange(sp["n"]) + 0.5) * PB.BIN
    lo = min(r0["c"], r1["c"]) - 4 * max(r0["rms"], r1["rms"])
    hi = max(r0["c"], r1["c"]) + 4 * max(r0["rms"], r1["rms"])
    Y = np.where((u > lo) & (u < hi), sp["xyz"][:, 1], 0.0)  # the main light's region (the ghosts fall far from it)
    M0 = Y.sum()
    C = float((u * Y).sum() / M0)
    m2 = float(((u - C) ** 2 * Y).sum() / M0)
    steps = int(math.ceil(abs(r1["c"] - r0["c"]) / (PB.BIN / 4)))
    f = (np.arange(steps) + 0.5) / steps
    lam = 480.0 + 20.0 * f
    c = r0["c"] + f * (r1["c"] - r0["c"])  # a monotone cubic through two nodes is the straight line
    w = PB.lamp_radiance(lam) * ((1 - f) * r0["P"] + f * r1["P"]) * colour.cmf(lam, "y")
    v0, v1 = r0["rms"] ** 2, r1["rms"] ** 2
    def moment(var):
        cc = float((w * c).sum() / w.sum())
        return float((w * ((c - cc) ** 2 + var)).sum() / w.sum())
    right, wrong = moment((1 - f) * v0 + f * v1), moment(f * v0 + (1 - f) * v1)
    assert abs(m2 - right) < 0.2 * abs(wrong - right), (m2, right, wrong)


# --- colours ------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("filt", ["red", "green", "blue", "yellow"])
def test_the_filters_colours_are_schotts(filt):
    (x, y), (xs, ys) = CB.schott_A(filt)
    assert abs(x - xs) < 0.005 and abs(y - ys) < 0.005


def test_the_colours_readme_tables():
    """S8 (C10, C11; R2, R3, R4): the brightness tables of both lights, every row (the white paper's too), the white
    paper's chromaticity and the blue filter's luminous transmittance as the run computes them."""
    for light in ("lamp", "sun"):
        for paper in ("white", "red", "green", "blue"):
            cells = [f"{CB.seen(light, paper, f)['XYZ'][1]:.2f}" for f in ("none", "red", "green", "blue", "yellow")]
            if paper == "white":
                cells[0] = "100"
            row = f"| {paper} | " + " | ".join(cells) + " |"
            assert row in README, row
        w = CB.seen(light, "white", "none")
        assert CB.LIGHTS["sun"] == pytest.approx(5772.0)
        _both(f"{w['x']:.4f}, {w['y']:.4f}" if light == "sun" else f"x {w['x']:.4f}, y {w['y']:.4f}")
    a_, b_ = CB.filter_light("lamp", "blue")["Yt"], CB.filter_light("sun", "blue")["Yt"]
    assert f"{a_:.2f} % of the lamp's light and {b_:.2f} % of sunlight" in FLAT
    _both(f"{a_:.2f} %", f"{b_:.2f} %")


def test_colours_ways():
    # a red paper through the green filter is darker than through the red filter, in both lights
    for light in CB.LIGHTS:
        assert CB.seen(light, "red", "green")["XYZ"][1] < CB.seen(light, "red", "red")["XYZ"][1]
        assert CB.seen(light, "white", "none")["XYZ"][1] == pytest.approx(100.0, rel=1e-12)
    assert CB.ends_share("lamp") < 0.002 and CB.ends_share("sun") < 0.002


# --- one point of each atlas, as the builder runs it -----------------------------------------------------------------------
@pytest.mark.parametrize("aid,values", [("colours", {"filter_c": "green", "paper_c": "red", "clight_c": "lamp"}),
                                        ("rainbow", {"body_c": "drop", "rlight_c": "sun"}),
                                        ("lab.slit", {"slit_glass": "schott_n_sf66", "slit_light": "na"})])
def test_a_point_of_each_atlas_runs_with_its_checks(aid, values):
    oc, msgs = _run(aid, values)
    _assert_checks(msgs)
    assert len(_frames(msgs)) >= 2


def test_the_watch_captions_are_the_runs():
    msgs = []
    sim = VZ.Simulation(dict(VZ.SCHEMA.presets["newton"]["params"]), 1, lambda m, b=None: msgs.append(m))
    s = sim.shots[0]
    assert f"{s['meas']['dev_588']:.3f}" == f"{VZ.WATCH['dev_d']:.3f}"
    assert f"{s['meas']['spread']:.1f}" == f"{VZ.WATCH['spread']:.1f}"


# --- the built atlases --------------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def built():
    """The build's index and the keys this code expects (a key missing from the build fails the test, it does not
    skip)."""
    idx = json.loads((Path(ATLAS_DIR) / V / "index.json").read_text(encoding="utf-8"))
    want = sitelib.expected(sitelib.planned_world(V))
    have_r = {r["id"]: r for r in idx.get("recordings") or []}
    have_a = {a["id"]: a for a in idx.get("atlases") or []}
    stale = [rid for rid, key in want["recordings"].items() if (have_r.get(rid) or {}).get("key") != key] + \
        [aid for aid, key in want["atlases"].items() if (have_a.get(aid) or {}).get("key") != key]
    assert not stale, f"the build at {ATLAS_DIR} has no current file of {stale} (code {want['code_hash']})"
    return {"recordings": have_r, "atlases": have_a}


def _grid(spec):
    return [dict(zip([c.get("param") or c["id"] for c in spec["controls"]], v))
            for v in itertools.product(*[c["values"] for c in spec["controls"]])]


def _built_points(built, aid):
    folder = Path(ATLAS_DIR) / V
    mf = folder / built["atlases"][aid]["file"]
    man = json.loads(mf.read_text(encoding="utf-8"))
    pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
    out = {}
    for i, p in enumerate(man["points"]):
        if p and p[0]:
            out[i] = [m for m, _b in headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool)]
    return man, out


@BUILT
@pytest.mark.parametrize("aid", ["prism", "colours", "rainbow", "lab.minimum", "lab.slit"])
def test_built_atlases_end_with_every_check(built, aid):
    man, pts = _built_points(built, aid)
    grid = _grid(SPECS[aid])
    assert len(man["points"]) == len(grid) and len(pts) == len(grid)  # none refused
    for msgs in pts.values():
        _assert_checks(msgs)


def _nf(d):
    return math.sin(math.radians((60 + d) / 2)) / math.sin(math.radians(30))


def _ru(x: str) -> str:
    return x.replace(".", ",").replace(" mm", " " + MM_RU)


def _in_readmes(*texts):
    for t in texts:
        assert t in FLAT, t
        assert _ru(t) in FLAT_RU, _ru(t)


def _sci(x: float) -> str:
    """3.4e-05 → «3.4·10⁻⁵» (two digits)."""
    m, e = f"{x:.1e}".split("e")
    sup = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
    return f"{m}·10{str(int(e)).translate(sup)}"


@BUILT
def test_built_prism_table_and_the_ways_of_part_1(built):
    """README §1 «Prism» (the table at the d line's minimum) and §2 ways 1–4 on the built «Prism» atlas."""
    _man, pts = _built_points(built, "prism")
    err1, dd3 = [], []
    for i, v in enumerate(_grid(SPECS["prism"])):
        fr = [m["meas"] for m in pts[i] if m.get("type") == "frame"]
        g = v["prism_glass"]
        b = PB.build({"glass": g})
        f = min(fr, key=lambda m: abs(m["inc"] - b["i_min"]))
        assert abs(f["inc"] - b["i_min"]) < 1e-4  # the d minimum is a position of the axis
        lit = [m["inc"] for m in fr if m.get("dev_546") is not None]
        if v["prism_light"] == "lamp":
            cells = [f"{f['dev_588']:.3f}°", f"{f['dev_546']:.3f}", f"{f['dev_656']:.3f}°", f"{f['light']:.1f} %",
                     f"{min(lit):.0f}–{max(lit):.0f}°"]
            if f["dev_405"] is not None:
                cells.append(f"{f['dev_405']:.3f} /")
            cells.append(f"| {f['spread']:.1f} mm |" if f["spread"] is not None else "| — |")
            _in_readmes(*cells)
        else:
            # way 1: each line at its own smallest deviation on the 1° grid gives n within the printed precision
            for k in ("405", "436", "546", "577"):
                dv = [m[f"dev_{k}"] for m in fr if m.get(f"dev_{k}") is not None]
                if not dv:
                    assert g == "schott_n_sf66" and k in ("405", "436")  # way 4: never on the screen
                    continue
                err1.append(abs(_nf(min(dv)) - float(PB.glass_n(g, W.LINES[k]))))
            # way 2: every line read at the green's minimum: the violet's n too high
            fmin = min((m for m in fr if m.get("dev_546") is not None), key=lambda m: m["dev_546"])
            if fmin.get("dev_405") is not None:
                err = _nf(fmin["dev_405"]) - float(PB.glass_n(g, W.LINES["405"]))
                want = {"schott_n_bk7": "6.4·10⁻⁵", "schott_n_f2": "5.2·10⁻⁴", "schott_n_sf11": "2.9·10⁻³"}.get(g)
                if want:
                    assert _sci(err) == want, (g, err)
            # way 3: 10° beyond the green's minimum
            fa = min(fr, key=lambda m: abs(m["inc"] - (fmin["inc"] + 10)))
            dd3.append(fa["dev_546"] - fmin["dev_546"])
            _in_readmes(f"{_nf(fa['dev_546']) - float(PB.glass_n(g, W.LINES['546'])):+.4f}")
    _in_readmes(_sci(max(err1)), f"{min(dd3):.2f}–{max(dd3):.2f}°")


@BUILT
def test_built_parabola_of_part_1(built):
    """E2: the lab's quadratic fit (``tools.stats.linear_fit``, the player's fit) of the green line's δ against the
    table's i, on the readings as the instruments give them (i to 1°, δ to 0.05°): over every row of the turn at which
    all four lines are read, its vertex lies beyond the green's minimum (the closed form's incidence); over the rows
    within ±5° of the smallest reading, close to it. The README prints both ranges."""
    from lfphys.tools import stats
    _man, pts = _built_points(built, "lab.minimum")
    far, near = [], []
    for i, v in enumerate(_grid(SPECS["lab.minimum"])):
        fr = [m["meas"] for m in pts[i] if m.get("type") == "frame"]
        rows = [(round(m["inc"]), round(m["dev_546"] / 0.05) * 0.05) for m in fr
                if all(m.get(f"dev_{k}") is not None for k in ("405", "436", "546", "577"))]
        rows = sorted(set(rows))
        x, y = np.array([r[0] for r in rows], float), np.array([r[1] for r in rows])
        i0 = PB.min_dev_incidence(float(PB.glass_n(v["min_glass"], W.LINES["546"])))
        f_all = stats.linear_fit(x, y, 0.5, 0.05, "quadratic")
        far.append(f_all["vertex"] - i0)
        j = int(np.argmin(y))
        sel = np.abs(x - x[j]) <= 5
        f5 = stats.linear_fit(x[sel], y[sel], 0.5, 0.05, "quadratic")
        near.append(abs(f5["vertex"] - i0))
    assert min(far) > 0.2  # beyond the minimum, toward grazing incidence
    assert f"its vertex {min(far):.1f}–{max(far):.1f}° beyond the minimum" in FLAT
    assert f"within {max(near):.2f}° of it" in FLAT
    _in_readmes(f"{min(far):.1f}–{max(far):.1f}°", f"{max(near):.2f}°")


@BUILT
def test_built_slit_table(built):
    """README §2 way 5: the dip by the slit's width for every glass and lamp, and the pairs' distances."""
    _man, pts = _built_points(built, "lab.slit")
    names = {"schott_n_bk7": "N-BK7", "schott_n_f2": "N-F2", "schott_n_sf11": "N-SF11", "schott_n_sf66": "N-SF66"}
    for i, v in enumerate(_grid(SPECS["lab.slit"])):
        fr = [m["meas"] for m in pts[i] if m.get("type") == "frame"]
        cells = " | ".join("0" if f["dip"] < 0.05 else ("100" if round(f["dip"], 1) == 100.0 else f"{f['dip']:.1f}")
                           for f in fr)
        row = f"| {names[v['slit_glass']]}, {'Hg' if v['slit_light'] == 'hg' else 'Na'} ({fr[0]['sep']:.3f} mm) | {cells} |"
        assert row in README, row


@BUILT
def test_built_colours_and_rainbow_tables(built):
    _man, pts = _built_points(built, "colours")
    vals = {}
    for i, v in enumerate(_grid(SPECS["colours"])):
        vals[(v["clight_c"], v["paper_c"], v["filter_c"])] = [m["meas"] for m in pts[i] if m.get("type") == "frame"][-1]
    for light, title in (("lamp", "the lamp"), ("sun", "sunlight")):
        for paper in ("red", "green", "blue"):
            row = f"| {paper} | " + " | ".join(f"{vals[(light, paper, f)]['Y']:.2f}" for f in
                                                ("none", "red", "green", "blue", "yellow")) + " |"
            assert row in README, row
    _man, pts = _built_points(built, "rainbow")
    for i, v in enumerate(_grid(SPECS["rainbow"])):
        m = [x["meas"] for x in pts[i] if x.get("type") == "frame"][-1]
        if v["body_c"] == "drop":
            _in_readmes(f"{m['bow_400']:.3f} / {m['bow_w']:.3f} / {m['bow_700']:.3f}°", f"{m['sec']:.3f}°",
                        f"{m['band']:.3f}°")
        else:
            _in_readmes(f"{m['bow_400']:.3f} / {m['bow_g']:.3f} / {m['bow_700']:.3f}°")


@BUILT
def test_built_part_1_turns_over_the_lit_angles(built):
    """README §1 Lab work part 1: the table's range per glass, every goniometer reading at every position (S9: the
    cut kept, its reason stated)."""
    _man, pts = _built_points(built, "lab.minimum")
    names = {"sio2_malitson": "fused silica", "schott_n_bk7": "N-BK7", "schott_n_f2": "N-F2", "schott_n_sf11": "N-SF11"}
    for i, v in enumerate(_grid(SPECS["lab.minimum"])):
        fr = [m["meas"] for m in pts[i] if m.get("type") == "frame"]
        assert all(f[f"dev_{k}"] is not None for f in fr for k in ("405", "436", "546", "577"))
        assert f"{names[v['min_glass']]} {fr[0]['inc']:.0f}–{fr[-1]['inc']:.0f}°" in FLAT
        _in_readmes(f"{fr[0]['inc']:.0f}–{fr[-1]['inc']:.0f}°")
