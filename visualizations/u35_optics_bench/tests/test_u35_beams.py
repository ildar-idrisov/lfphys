# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""u35's Explore screen «Beam shifts» (design ``lfphys/sources/explore_EX2b_2026-11-27_design.md`` §6.5, with the
corrections of the engine step E35G):

* every grid point (θ × polarisation × waist = 80) builds with all its checks ✓ and stops at 10 s of world time;
* the world's numbers against independent computations: the whole beam's centroid against ``beam_reflection.reflect``
  called here, Artmann's closed form written out here from the Fresnel phases, the circular light's IF shift
  ∓(cot θ/k)(1 + cos(φ_p − φ_s)) from ``interfaces.stack``'s phases, the plane wave's R, the block's internal
  transmittance against ``materials.internal_transmittance`` (V53 (ag)), the curved face's images and the injected
  beam against closed forms (V53 (ah), its focusing part);
* what the design says changes visibly (§6.5 «What changes visibly»), on the built atlas (seed 1) and, where it is a
  statement about the photons, also on seeds 2–4: p shifted more than s below 51.17° and less above it; the circular
  light's sideways shift; the near-critical shifts (41.3°: 3.0 µm and 7.4 µm for 100 µm; less for 20 µm; 41.0°: none
  for 100 µm, some for 20 µm); the s–p difference measured in standard errors at 45° and 60°;
* the clicks' mean against its expectation for this detector, and the information-only rows: no check compares the
  sample with the distribution it was drawn from as if it were physics.
"""

from __future__ import annotations

import cmath
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests"))
from u35_lab import SPECS, V, A  # noqa: E402

from lfphys.core.optics import beam_reflection as BR, interfaces, materials  # noqa: E402

from harness import Harness  # noqa: E402

from u35_optics_bench import screens as S  # noqa: E402
from u35_optics_bench.engine import beam as BM, bench  # noqa: E402

SPEC = SPECS["beams"]
LAM = 632.8
N_BK7 = float(materials.index("schott_n_bk7", LAM).real)
THC = math.degrees(math.asin(1.0 / N_BK7))
SEEDS = (2, 3, 4)


def _grid():
    import itertools
    names = [c["param"] if "param" in c else c["id"] for c in SPEC["controls"]]
    return [dict(zip(names, combo)) for combo in itertools.product(*[c["values"] for c in SPEC["controls"]])]


@lru_cache(maxsize=None)
def _run(key: tuple, seed: int = 1):
    msgs, oc = A.run_point(V, SPEC, dict(key), seed=seed)
    frames = [m for m, _b in msgs if m["type"] == "frame"]
    beam = next(m for m, _b in msgs if m["type"] == "beam")
    checks = [m for m, _b in msgs if m["type"] == "check"]
    return frames, beam, checks, oc


def point(theta, light, w0, seed=1):
    return _run(tuple(sorted({"theta_deg": float(theta), "beam_light": light, "w0_um": float(w0)}.items())), seed)


def last(theta, light, w0, seed=1):
    return point(theta, light, w0, seed)[0][-1]["meas"]


def m_closed(theta, light, w0):
    return last(theta, light, w0)["D_closed"]


# --- every grid point ------------------------------------------------------------------------------------------------
def test_the_grid_is_the_designs():
    """§6.5: θ {41.0, 41.3, 41.5, 42, 43, 45, 50, 55, 60, 70}° × (s, p, σ⁺, linear 45°) × w₀ {20, 100} µm = 80 points,
    10 s of world time each."""
    c = {x.get("param") or x["id"]: x["values"] for x in SPEC["controls"]}
    assert c["theta_deg"] == [41.0, 41.3, 41.5, 42.0, 43.0, 45.0, 50.0, 55.0, 60.0, 70.0]
    assert c["beam_light"] == ["s", "p", "sigma_plus", "lin45"] and c["w0_um"] == [20.0, 100.0]
    assert SPEC["stop"] == {"world_s": 10.0} and len(_grid()) == 80
    assert S.SCREENS.index(S.SCREEN_BEAMS) == 4  # Watch, Boundary, Coatings, Polarisation, Beam shifts, Lab work


def test_every_grid_point_builds_with_its_checks_and_stops_at_ten_seconds():
    for values in _grid():
        frames, beam, checks, oc = _run(tuple(sorted(values.items())))
        counts = oc.check_counts()
        assert counts["failed"] == 0 and counts["ok"] >= 5, (values, counts)
        assert oc.t_end == pytest.approx(10.0, rel=1e-12) and len(frames) == 11, (values, oc.t_end, len(frames))
        assert frames[0]["meas"]["D_meas"] is None and frames[0]["meas"]["n_hits"] is None  # nothing before t = 0
        m = frames[-1]["meas"]
        assert isinstance(m["n_hits"], int) and m["n_hits"] > 3e5, (values, m["n_hits"])  # p at 41.0°: R = 0.41
        assert m["D_se"] > 0 and m["Y_se"] > 0
        # the readouts' references: the closed form only where it applies (none below θ_c), the detector's expectation
        # always
        cf = beam["setup"]["closed"]
        assert (m["D_closed"] is not None) == bool(cf["applies"]), values
        if values["theta_deg"] < THC:
            assert m["D_closed"] is None and not cf["applies"]
        # the sampling checks are information, never a pass or a failure
        for ch in checks:
            if str(ch["id"]).startswith(("stat", "Rpl", "tau", "inj")):
                assert ch.get("info") is True and "ok" not in ch, ch["id"]


# --- the world's numbers against independent computations -----------------------------------------------------------
def _artmann(theta_deg, pol):
    """k₁D_s = 2 sin θ/√(sin²θ − n²), D_p = D_s n²/((1 + n²) sin²θ − n²), n = 1/n₁ (written out here)."""
    n, s = 1.0 / N_BK7, math.sin(math.radians(theta_deg))
    kd = 2 * s / math.sqrt(s * s - n * n)
    if pol == "p":
        kd *= n * n / ((1 + n * n) * s * s - n * n)
    return kd * LAM / (2 * math.pi * N_BK7)


def test_the_whole_beam_against_the_engine_called_here_and_the_closed_forms():
    for th in S.BEAM_TH:
        for light in S.BEAM_LIGHTS:
            for w0 in (20.0, 100.0):
                _f, beam, _c, _o = point(th, light, w0)
                su = beam["setup"]
                r = BR.reflect([complex(N_BK7), 1.0], [], LAM, math.radians(th), w0 * 1e3, BM.JONES[light])
                assert su["D"] == pytest.approx(r["gh"], rel=0, abs=5.1e-7)  # shown to 10⁻⁶ nm (beam_world._nm)
                assert su["Y"] == pytest.approx(r["if"], rel=0, abs=5.1e-7)
                assert su["R"] == pytest.approx(r["R"], rel=1e-12)
                rs, rp = (interfaces.stack([N_BK7, 1.0], [], LAM, math.radians(th), q)["R"] for q in ("s", "p"))
                f = np.asarray(BM.JONES[light], complex)
                assert su["R_plane"] == pytest.approx(abs(f[1]) ** 2 * rs + abs(f[0]) ** 2 * rp, rel=1e-12)
                if light in ("s", "p") and th > THC:
                    assert su["artmann"] == pytest.approx(_artmann(th, light), rel=1e-12)
                    if su["closed"]["applies"]:  # Aiello and Woerdman's D at total reflection is Artmann's
                        assert su["closed"]["gh"] == pytest.approx(_artmann(th, light), rel=1e-9)
                        assert su["D"] == pytest.approx(_artmann(th, light), rel=3 * su["closed"]["eps"] ** 2)
                        assert m_closed(th, light, w0) == pytest.approx(su["closed"]["gh"], abs=5.1e-7)
                if light == "sigma_plus" and th > THC and su["closed"]["applies"]:
                    # circular light at total reflection: −(cot θ/k₁)(1 + cos(φ_p − φ_s)) (design §6.2's reduction)
                    tp = interfaces.stack([N_BK7, 1.0], [], LAM, math.radians(th), "p")["r"]
                    ts = interfaces.stack([N_BK7, 1.0], [], LAM, math.radians(th), "s")["r"]
                    k1 = 2 * math.pi * N_BK7 / LAM
                    want = -(1 / math.tan(math.radians(th)) / k1) * (1 + math.cos(cmath.phase(tp) - cmath.phase(ts)))
                    assert su["closed"]["if"] == pytest.approx(want, rel=1e-9)
                    assert su["Y"] == pytest.approx(want, rel=3 * su["closed"]["eps"] ** 2)


def test_the_design_and_e35g_numbers_near_the_critical_angle():
    """E35G's corrected numbers (nm, exact to their printed digits): 41.0° 20 µm 316.005, 1108.742; 41.3° 20 µm
    1473.134, 3782.994; 41.3° 100 µm 3035.522, 7439.526; 41.5° 20 µm 1579.820, 3644.581; 41.5° 100 µm 1527.003,
    3418.354; 42° 20 µm 836.525 against Artmann's 808.72 (3.4 % above)."""
    want = {(41.0, 20.0): (316.005, 1108.742), (41.3, 20.0): (1473.134, 3782.994), (41.3, 100.0): (3035.522, 7439.526),
            (41.5, 20.0): (1579.820, 3644.581), (41.5, 100.0): (1527.003, 3418.354), (42.0, 20.0): (836.525, 1766.451)}
    for (th, w0), (ds, dp) in want.items():
        assert point(th, "s", w0)[1]["setup"]["D"] == pytest.approx(ds, abs=6e-4)
        assert point(th, "p", w0)[1]["setup"]["D"] == pytest.approx(dp, abs=6e-4)
    su = point(42.0, "s", 20.0)[1]["setup"]
    assert su["D"] / su["artmann"] - 1 == pytest.approx(0.0344, abs=5e-4) and not su["closed"]["applies"]


def test_the_blocks_internal_transmittance_is_the_engines():
    """V53 (ag): ``bench.block_crossing`` takes τᵢ from ``materials.internal_transmittance``; the bench's three glasses
    and fused silica along 25 mm at the He–Ne line and at 450 nm."""
    for mid in ("schott_n_bk7", "schott_n_f2", "schott_n_sf11", "sio2_malitson"):
        for lam in (632.8, 450.0):
            cr = bench.block_crossing(mid, 1.0, lam, 25.0, True)
            assert cr["tau"] == materials.internal_transmittance(mid, lam, 25.0)
            kap = materials.index(mid, lam).imag
            assert cr["tau"] == pytest.approx(math.exp(-4 * math.pi * kap * 25e6 / lam), rel=1e-13)
    assert bench.block_crossing("model", 1.5, 632.8, 25.0, True)["tau"] == 1.0


def test_the_curved_faces_focusing_against_closed_forms():
    """V53 (ah), the focusing: the reflection point seen through the curved face lies at the centre of curvature in the
    plane of incidence (rays from the centre meet the face along its normal), magnified n times, and at R/n across it
    (the face is flat there), magnified once; the injected beam across the plane of incidence is the waist itself
    moved to R/n beyond the face (a flat interface keeps the waist and divides the distance by n), and in either plane
    the beam in air, through the face and the radius, has its waist w₀ on the flat face."""
    R = 25e6
    for w0 in (20e3, 100e3):
        f = BM.focusing(N_BK7, LAM, w0, R)
        assert f["tangential"]["image_from_face"] == pytest.approx(R, rel=1e-13)
        assert f["tangential"]["magnification"] == pytest.approx(N_BK7, rel=1e-13)
        assert f["sagittal"]["image_from_face"] == pytest.approx(R / N_BK7, rel=1e-13)
        assert f["sagittal"]["magnification"] == pytest.approx(1.0, rel=1e-13)
        assert f["sagittal"]["w_air"] == pytest.approx(w0, rel=1e-12)
        assert f["sagittal"]["waist_beyond_face"] == pytest.approx(R / N_BK7, rel=1e-12)
        zr_g = math.pi * w0 * w0 * N_BK7 / LAM
        for pl in ("tangential", "sagittal"):
            # forwards from the air side by Kogelnik's law written out here: refraction at the face, then the radius
            z, zr = f[pl]["q_air"]
            q = complex(z, -zr)
            n1, n2 = 1.0, N_BK7
            curv = (n1 - n2) / (n2 * R) if pl == "tangential" else 0.0
            q2 = q / (curv * q + n1 / n2) + R  # the face, then the radius to the flat face
            assert q2.real == pytest.approx(0.0, abs=1e-6 * R)  # the waist on the flat face
            assert -q2.imag == pytest.approx(zr_g, rel=1e-10)  # of size w₀ in the glass


# --- what changes visibly (§6.5), on the built atlas and on more seeds ----------------------------------------------
def test_p_is_shifted_more_than_s_below_51_17_degrees_and_less_above():
    """D_p = D_s where sin²θ = 2n²/(1 + n²) (n = 1/n₁): 51.17° for N-BK7 at 632.8 nm; the whole beam's values."""
    n = 1 / N_BK7
    cross = math.degrees(math.asin(math.sqrt(2 * n * n / (1 + n * n))))
    assert cross == pytest.approx(51.17, abs=0.01)
    for th in S.BEAM_TH:
        if th <= THC:
            continue
        for w0 in (20.0, 100.0):
            ds, dp = (point(th, q, w0)[1]["setup"]["D"] for q in ("s", "p"))
            assert (dp > ds) == (th < cross), (th, w0, ds, dp)


def test_the_sideways_shift_of_circular_and_oblique_light():
    """σ⁺ moves the spot sideways by −0.15 to −0.05 µm (the whole beam); linear 45° light by up to −0.04 µm away from
    the critical angle; s and p not at all."""
    for th in S.BEAM_TH:
        for w0 in (20.0, 100.0):
            y = point(th, "sigma_plus", w0)[1]["setup"]["Y"]
            assert -152.0 < y < -45.0, (th, w0, y)
            assert point(th, "s", w0)[1]["setup"]["Y"] == 0.0 and point(th, "p", w0)[1]["setup"]["Y"] == 0.0
            yl = point(th, "lin45", w0)[1]["setup"]["Y"]
            if th >= 42.0:
                assert -43.0 < yl < -11.0, (th, w0, yl)


def test_the_near_critical_shifts_and_the_finite_beams_spectrum():
    """41.3°: the 100 µm beam shifts by 3.0 µm (s) and 7.4 µm (p), the 20 µm beam by less; 41.0° (below θ_c): the
    100 µm beam not at all, the 20 µm beam does (its spectrum straddles θ_c). Measured on seeds 1–4: at 41.0° the 100 µm
    beam's clicks agree with 0 and the 20 µm beam's are more than 5 standard errors from it."""
    s100, p100 = (point(41.3, q, 100.0)[1]["setup"]["D"] for q in ("s", "p"))
    s20, p20 = (point(41.3, q, 20.0)[1]["setup"]["D"] for q in ("s", "p"))
    assert round(s100 / 1e3, 1) == 3.0 and round(p100 / 1e3, 1) == 7.4 and s20 < s100 and p20 < p100
    assert abs(point(41.0, "s", 100.0)[1]["setup"]["D"]) < 1e-6 and point(41.0, "s", 20.0)[1]["setup"]["D"] > 300
    for seed in (1,) + SEEDS:
        m100, m20 = last(41.0, "p", 100.0, seed), last(41.0, "p", 20.0, seed)
        assert abs(m100["D_meas"]) < 4 * m100["D_se"], (seed, m100["D_meas"], m100["D_se"])
        assert m20["D_meas"] > 5 * m20["D_se"], (seed, m20["D_meas"], m20["D_se"])


def _sp_z(th, w0, seed):
    ms, mp = last(th, "s", w0, seed), last(th, "p", w0, seed)
    return (mp["D_meas"] - ms["D_meas"]) / math.hypot(ms["D_se"], mp["D_se"])


def test_the_s_p_difference_in_standard_errors_at_45_and_60_degrees():
    """The design's §6.2 counted every photon of the source (2·10⁶ in 10 s: 4.0σ and 20σ at 45°, 1.3σ and 6.6σ at
    60°); the bench's real detector clicks for about 0.59 of them (the block's crossings, its efficiency, the window),
    which makes the errors 1.3 times larger: expected about 3.0σ (100 µm) and 15σ (20 µm) at 45°, 1.0σ and 4.9σ at 60°
    (computed here from the expected difference and the standard errors). Each measured z within 3 of its expectation
    on seeds 1–4, and the 20 µm beam's above 9 at 45°."""
    for th, w0 in ((45.0, 100.0), (45.0, 20.0), (60.0, 100.0), (60.0, 20.0)):
        es, ep = (point(th, q, w0)[1]["setup"]["D_det"] for q in ("s", "p"))
        for seed in (1,) + SEEDS:
            ms, mp = last(th, "s", w0, seed), last(th, "p", w0, seed)
            z_exp = (ep - es) / math.hypot(ms["D_se"], mp["D_se"])
            z = _sp_z(th, w0, seed)
            assert abs(z - z_exp) < 3.0, (th, w0, seed, z, z_exp)
            if (th, w0) == (45.0, 20.0):
                assert z > 9 and 12 < z_exp < 18, (z, z_exp)
            if (th, w0) == (45.0, 100.0):
                assert 2.4 < z_exp < 3.6
            if (th, w0) == (60.0, 20.0):
                assert -6 < z_exp < -4


def test_the_clicks_mean_against_its_expectation_on_every_point():
    """The sample (seed 1) against the distribution it was drawn from: the mean within 4 standard errors of the
    expectation for this detector on all 80 points, and its error the beam's w₀/2 over √N (within 10 %, the window's
    dark counts and the cells widen it a little)."""
    zs = []
    for values in _grid():
        frames, beam, _c, _o = _run(tuple(sorted(values.items())))
        m, su = frames[-1]["meas"], beam["setup"]
        for key in ("D", "Y"):
            z = (m[key + "_meas"] - m[key + "_det"]) / m[key + "_se"]
            zs.append(z)
            assert abs(z) < 4.0, (values, key, z)
        se0 = su["w0"] / 2 / math.sqrt(m["n_hits"])
        if su["theta"] > 42.0:
            assert 1.0 <= m["Y_se"] / se0 < 1.10, (values, m["Y_se"] / se0)
    zs = np.asarray(zs)
    assert abs(zs.mean()) < 0.35 and 0.75 < zs.std() < 1.25, (zs.mean(), zs.std())


# --- the world itself: its preset, a live change, a refusal, the counters reset ---------------------------------------
def test_the_beam_world_live():
    """The preset «Beam shifts» runs without errors or failed checks and names its engine modules; a live change of the
    angle computes the new set-up and starts a new segment (the counters anew); a waist below k w₀ = 30 is refused and
    leaves the world as it was; the experiment itself is chosen when the world starts (not live)."""
    h = Harness(V, "beam_shifts")
    h.run_to(0.5)
    assert not h.errors()
    assert not [c for c in h.checks().values() if c.get("ok") is False]
    mods = {d["id"] for d in h.of("header")[0]["engine"]}
    assert {"core.optics.beam_reflection", "core.optics.materials", "theories.approx.gaussian_beam",
            "theories.models.photodetector"} <= mods
    n0 = h.sim.frame()[0]["counts"]["n"]
    assert n0 > 4e4
    h.set(theta_deg=60.0)
    beams = h.of("beam")
    assert len(beams) == 2 and beams[1]["seg"] == 1 and beams[1]["setup"]["theta"] == 60.0
    assert h.sim.frame()[0]["counts"]["n"] == 0  # a new segment counts anew
    h.run_to(h.sim.t + 0.2)
    assert h.sim.frame()[0]["meas"]["D_beam"] == pytest.approx(205.349, abs=2e-3)  # 60°, s, 100 µm (E35G)
    h.set(w0_um=1.0)  # k w₀ = 15 < 30
    assert len(h.of("beam")) == 2 and h.sim.params["w0_um"] == 100.0
    assert "experiment" not in h.sim.live_values()
    h.action("clear")
    assert len(h.of("beam")) == 3 and h.sim.frame()[0]["counts"]["n"] == 0
