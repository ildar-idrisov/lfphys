# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""u37's part 5, «A loophole-free test», and the other EX2b items of the world (EX2b design
``lfphys/sources/explore_EX2b_2026-11-27_design.md`` §2.6, §2.7, §3, §11): every point of the part's atlas builds with
every check ✓ and stops at the N_χ fixed in advance (or is refused with its reason); the set-ups' trial tables against
an independent computation of §2.3's formula; every way of §2.6 (20–31) on the atlas's own points (seed 1, the points
``site/atlas.py`` packs) and on seeds 2–4 (``WAYS`` holds the seed-1 outcomes W37b reports); the p-values against
``tools.bell_pvalues``; the heralding statistic aimed at η (STATUS V53 (aj)); the direction rule of the fixed settings'
locality check (V53 (ak)); Gisin and Gisin's slot table from ``bell_stats`` (V53 (f))."""

from __future__ import annotations

import itertools
import math
import sys
from pathlib import Path

import numpy as np
import pytest
from lfviz import headless, registry

from lfphys.core.constants import C
from lfphys.core.quantum import qubits as Q
from lfphys.i18n import render
from lfphys.theories.models import photodetector as PD
from lfphys.tools import bell_pvalues as BP
from lfphys.tools import bell_stats as BS

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests"))
from harness import Harness  # noqa: E402

V = "u37_bell_test"
VIZ = registry.load(V)
ATL = {a["id"]: a for a in registry.atlases_of(VIZ)}
SPEC = ATL["lab.loophole_free"]
KEYS = [registry.control_key(c) for c in SPEC["controls"]]
EXP = __import__("u37_bell_test.engine.experiment", fromlist=["Law"])
MOD = __import__("u37_bell_test.viz", fromlist=["Simulation"])

#: the points the ways use, run on seeds 2–4 as well
WAY_POINTS = [("vienna_tes", "published", "published"), ("vienna_spcm", "published", "published"),
              ("vienna_tes", "phi", "published"), ("vienna_tes", "gisin", "published"),
              ("nist1", "published", "published"), ("nist3", "published", "published"),
              ("nist5", "published", "published"), ("nist7", "published", "published"),
              ("nist5", "published", "x3"), ("nist5", "published", "third"), ("nist5", "published", "spacing"),
              ("nist5", "phi", "published"), ("nist5", "gisin", "published")]


def run_point(combo, seed=1):
    """One point as ``site/atlas.py`` runs it: (outcome, frames) or None when the world refuses it."""
    params = {**SPEC["fixed"], **registry.expand_values(SPEC["controls"], dict(zip(KEYS, combo)))}
    msgs = []
    try:
        out = headless.run_spec(V, SPEC["preset"], params, seed, {"fps": SPEC["fps"], "speed": None}, SPEC["stop"],
                                None, lambda m, b=None: msgs.append((m, b)), end_reason="atlas")
    except headless.PointRefused as e:
        return ("refused", str(e))
    return out, [m for m, _b in msgs if m["type"] == "frame"]


@pytest.fixture(scope="module")
def atlas():
    return {combo: run_point(combo) for combo in itertools.product(*[c["values"] for c in SPEC["controls"]])}


@pytest.fixture(scope="module")
def seeds():
    """The ways' points on seeds 2–4."""
    return {s: {combo: run_point(combo, s) for combo in WAY_POINTS} for s in (2, 3, 4)}


def last(pts, combo):
    return pts[combo][1][-1]["meas"]


# --- the grid -------------------------------------------------------------------------------------------------------
def test_the_part_is_on_its_own_atlas_with_its_grid():
    assert registry.check(VIZ) == []
    assert sorted(ATL) == ["explore", "lab.correlation", "lab.detectors", "lab.loophole_free"]
    assert [len(c["values"]) for c in SPEC["controls"]] == [6, 3, 4]
    assert SPEC["stop"]["events"] == {"nchi_reached": 1}


REFUSED = {(e, s, w) for e in ("vienna_tes", "vienna_spcm") for s in ("published", "phi", "gisin")
           for w in ("x3", "spacing")} | {("vienna_tes", s, "third") for s in ("published", "phi", "gisin")}


def test_every_point_builds_with_every_check_ok_and_stops_at_the_nchi_fixed_in_advance(atlas):
    refused = {k for k, v in atlas.items() if v[0] == "refused"}
    assert refused == REFUSED
    for combo, v in atlas.items():
        if combo in refused:
            continue
        o, frames = v
        assert o.check_counts()["failed"] == 0, (combo, o.check_counts())
        assert o.stop_event == "nchi_reached" and o.t_end < SPEC["stop"]["max_world_s"]
        m = frames[-1]["meas"]
        assert m["n_chi"] == m["nchi_stop"] == m["n11pp"] + m["n12p0"] + m["n21_0p"] + m["n22pp"]
        assert m["n_s"] == m["n11pp"]
        assert 18 <= len(frames) <= 30, (combo, len(frames))  # about twenty frames to the stop
        # the counts stop at N_χ: the last two frames read the same (the stop event's frame is never the last)
        assert frames[-2]["meas"]["n_chi"] == m["n_chi"] and frames[-2]["meas"]["p_trials"] == m["p_trials"]


def test_the_refusals_say_why():
    for combo, words in ((("vienna_tes", "published", "x3"), "longer than the trial"),
                         (("vienna_spcm", "phi", "spacing"), "published window itself"),
                         (("vienna_tes", "gisin", "third"), "jitter is not given")):
        r = run_point(combo)
        assert r[0] == "refused" and words in r[1], r


# --- the set-ups against an independent computation of §2.3 ----------------------------------------------------------
def _tables_by_hand(S):
    """§2.3 directly: P(0·) = G(Tr ρ (I − η_A Π_a) ⊗ I)(1 − p_A), …, G(q) = exp(−μ(1 − q)), one detector behind
    each polariser's transmitted port (numpy only, not bell_stats)."""
    rho, (ea, eb), (pa, pb), mu = S["rho"], S["eta"], S["p_bg"], S["mu"]
    out = []
    for i in (0, 1):
        row = []
        for j in (0, 1):
            Pa, Pb = (Q.polarizer_projectors(x)[0] for x in (S["settings_rad"][i], S["settings_rad"][2 + j]))
            I2 = np.eye(2)
            tr = lambda M: float(np.real(np.trace(rho @ M)))  # noqa: E731
            G = lambda q: math.exp(-mu * (1.0 - q))  # noqa: E731
            p00 = G(tr(np.kron(I2 - ea * Pa, I2 - eb * Pb))) * (1 - pa) * (1 - pb)
            p0x = G(tr(np.kron(I2 - ea * Pa, I2))) * (1 - pa)
            px0 = G(tr(np.kron(I2, I2 - eb * Pb))) * (1 - pb)
            row.append(np.array([[1 - p0x - px0 + p00, px0 - p00], [p0x - p00, p00]]))
        out.append(row)
    return out


@pytest.mark.parametrize("combo", [("vienna", "published", 1, "published", "published"),
                                   ("vienna", "spcm", 1, "published", "third"),
                                   ("nist", "published", 5, "published", "published"),
                                   ("nist", "published", 3, "max", "x3"), ("nist", "published", 7, "published", "spacing")])
def test_the_trial_tables_against_the_formula_by_hand(combo):
    setup, det, n, state, window = combo
    S = EXP.pulsed_setup(setup, det, n, state, "quantum", window)
    hand = _tables_by_hand(S)
    for i in (0, 1):
        for j in (0, 1):
            assert np.max(np.abs(S["tables"][i][j] - hand[i][j])) < 1e-14
    Jh = hand[0][0][0, 0] - hand[0][1][0, 1] - hand[1][0][1, 0] - hand[1][1][0, 0]
    assert S["J"] == pytest.approx(Jh, abs=1e-18)


def test_the_published_values_reproduced_by_the_set_ups():
    """EX2b §2.3 and E37P's notes: Boulder (five pulses, derived μ) J = 1.575·10⁻⁵, f = 0.5288; Vienna (V = 0.99) J =
    1.588·10⁻⁵, f = 0.5247, and V ≈ 0.984 would give the measured J (shown, not used); the SPCM swap's efficiencies
    0.5626 and 0.5454; windows ×3: J = 3.65·10⁻⁶; a third: the jitter keeps 0.898, 0.959; the pulse spacing: J =
    −9.37·10⁻⁵; |Φ+⟩ at its best angles: Vienna −1.57·10⁻⁴, Boulder −2.53·10⁻⁴."""
    from u37_bell_test.pulsed import visibility_for_measured_j
    b = EXP.pulsed_setup("nist", "published", 5, "published", "quantum", "published")
    assert b["J"] == pytest.approx(1.5748e-5, rel=1e-3) and b["f"] == pytest.approx(0.5288, abs=2e-4)
    v = EXP.pulsed_setup("vienna", "published", 1, "published", "quantum", "published")
    assert v["J"] == pytest.approx(1.588e-5, rel=3e-3) and v["f"] == pytest.approx(0.5247, abs=2e-4)
    assert visibility_for_measured_j() == pytest.approx(0.984, abs=0.001)
    sp = EXP.pulsed_setup("vienna", "spcm", 1, "published", "quantum", "published")
    assert [d.eta for d in sp["stations"]] == pytest.approx([0.5626, 0.5454], abs=1e-4)
    assert sp["J"] == pytest.approx(-5.94e-4, rel=0.01)
    assert EXP.pulsed_setup("nist", "published", 5, "published", "quantum", "x3")["J"] == pytest.approx(3.65e-6,
                                                                                                       rel=0.02)
    th = EXP.pulsed_setup("nist", "published", 5, "published", "quantum", "third")
    assert [e / d.eta for e, d in zip(th["eta"], th["stations"])] == pytest.approx([0.898, 0.959], abs=5e-4)
    assert EXP.pulsed_setup("nist", "published", 5, "published", "quantum", "spacing")["J"] == pytest.approx(
        -9.37e-5, rel=0.01)
    assert EXP.pulsed_setup("vienna", "published", 1, "max", "quantum", "published")["J"] == pytest.approx(
        -1.57e-4, rel=0.02)
    assert EXP.pulsed_setup("nist", "published", 5, "max", "quantum", "published")["J"] == pytest.approx(
        -2.53e-4, rel=0.02)
    # Gisin and Gisin's local model: J ≤ 0 exactly at every set-up (a local model keeps the inequality)
    for setup, det, n in (("vienna", "published", 1), ("vienna", "spcm", 1), ("nist", "published", 1),
                          ("nist", "published", 3), ("nist", "published", 5), ("nist", "published", 7)):
        for w in ("published",) + (("x3", "third", "spacing") if setup == "nist" else ()):
            assert EXP.pulsed_setup(setup, det, n, "published", "gg", w)["J"] < 0


def test_the_stops_are_the_published_ones():
    assert [EXP.pulsed_stop("nist", n) for n in (1, 3, 5, 7)] == [2376, 7211, 12127, 16979]
    assert EXP.pulsed_stop("vienna", 1) == 276514


def test_the_p_values_of_a_point_are_bell_pvalues_of_its_counts(atlas):
    for combo in (("nist5", "published", "published"), ("vienna_tes", "published", "published"),
                  ("nist5", "gisin", "published")):
        m = last(atlas, combo)
        # the published refs: Table I and Giustina's 3.74·10⁻³¹ at the published set-ups only
        if combo == ("nist5", "published", "published"):
            assert m["lp_binom_pub"] == pytest.approx(math.log10(5.9e-9), rel=1e-5)  # (frames: 6 significant digits)
            assert m["lp_binom_eps_pub"] == pytest.approx(math.log10(2.3e-7), rel=1e-5)
            assert m["lp_hoeff_pub"] is None
        if combo[0] == "vienna_tes" and combo[1] == "published":
            assert m["lp_hoeff_pub"] == pytest.approx(math.log10(3.74e-31), rel=1e-5) and m["lp_binom_pub"] is None
        if combo[1] == "gisin":
            assert m["lp_binom_pub"] is None and m["lp_hoeff_pub"] is None
        assert m["lp_binom"] == pytest.approx(BP.binomial_martingale_log10p(m["n_s"], m["n_chi"], 0.0), rel=1e-5,
                                              abs=1e-9)
        assert m["lp_binom_eps"] == pytest.approx(BP.binomial_martingale_log10p(m["n_s"], m["n_chi"], m["eps"]),
                                                  rel=1e-5, abs=1e-9)


# --- the ways (§2.6, ways 20–31) -------------------------------------------------------------------------------------
#: the outcomes on the built atlas (seed 1), as W37b reports them
WAYS = {20: {"J": 1.4706e-5, "f": 0.52660, "lp_binom": -8.608}, 21: {1: -6.335, 3: -3.964, 7: -12.917},
        22: {"J": 4.6616e-6, "f": 0.50808, "lp_binom": -1.425}, 23: {"J": -1.2776e-5}, 24: {"J": -9.3791e-5},
        25: {"J": 1.5133e-5, "f": 0.52354, "lp_binom": -134.947, "lp_hoeff": -130.224, "lp_iid": -135.007,
             "lp_binom_eps": -132.243},
        26: {"J": -5.9404e-4}, 27: {"vienna": -1.5736e-4, "nist": -2.5940e-4}}


def _ways(pts) -> dict:
    W = {}
    m = last(pts, ("nist5", "published", "published"))
    W[20] = m
    W[21] = {n: last(pts, (f"nist{n}", "published", "published")) for n in (1, 3, 7)}
    W[22] = last(pts, ("nist5", "published", "x3"))
    W[23] = last(pts, ("nist5", "published", "third"))
    W[24] = last(pts, ("nist5", "published", "spacing"))
    W[25] = last(pts, ("vienna_tes", "published", "published"))
    W[26] = last(pts, ("vienna_spcm", "published", "published"))
    W[27] = {"vienna": last(pts, ("vienna_tes", "phi", "published")), "nist": last(pts, ("nist5", "phi", "published"))}
    W[30] = [last(pts, c) for c in pts if c[1] == "gisin" and pts[c][0] != "refused"]
    W[31] = {c: last(pts, c) for c in (("nist5", "published", "published"), ("nist5", "gisin", "published"))}
    return W


def _check_ways(W, exact=None):
    """The ways' stated outcomes; ``exact`` (the seed-1 numbers) also pins the built atlas's values."""
    m = W[20]  # 20: right, the published set-up: J > 0 near the engine's, f near 0.5288, p far below 10⁻⁵
    assert abs(m["j_trial"] - m["j_trial_ref"]) < 4 * m["j_trial_se"] and m["j_trial"] > 3 * m["j_trial_se"]
    assert abs(m["f_s"] - 0.5288) < 4 * m["f_s_se"] and m["lp_binom"] < -5
    for n, mm in W[21].items():  # 21: more pulses, a larger f − ½ in the same N_χ budget
        assert abs(mm["f_s"] - mm["f_s_ref"]) < 4 * mm["f_s_se"] and mm["j_trial"] > 0
    assert W[21][7]["lp_binom"] < -8
    m = W[22]  # 22: a window three times wider: f near 0.5064, J four times smaller, no 10⁻⁵ evidence
    assert abs(m["f_s"] - 0.5064) < 4 * m["f_s_se"] and m["lp_binom"] > -5
    assert W[23]["j_trial"] < 0 and W[23]["lp_binom"] > -0.5  # 23: a third of it: the jitter, J < 0
    assert W[24]["j_trial"] < 0 and abs(W[24]["j_trial"] + 9.37e-5) < 4 * W[24]["j_trial_se"]  # 24: the spacing
    m = W[25]  # 25: Vienna, right
    assert abs(m["j_trial"] - m["j_trial_ref"]) < 4 * m["j_trial_se"] and m["lp_binom"] < -100
    assert m["lp_hoeff"] > m["lp_binom_eps"] > m["lp_binom"]  # Hoeffding's bound the weakest, ε loosens the binomial
    assert abs(W[26]["j_trial"] + 5.94e-4) < 4 * W[26]["j_trial_se"] and W[26]["lp_binom"] > -0.5  # 26: the SPCM
    for k, ref in (("vienna", -1.57e-4), ("nist", -2.53e-4)):  # 27: |Φ+⟩ at these efficiencies
        assert abs(W[27][k]["j_trial"] - ref) < 4 * W[27][k]["j_trial_se"] + 0.02 * abs(ref)
    # 28: the i.i.d. normal p against the bounds: at ε = 0 within a decade of the binomial one, smaller than the
    # binomial at the paper's ε and than Hoeffding's
    m = W[25]
    assert abs(m["lp_iid"] - m["lp_binom"]) < 1.0 and m["lp_iid"] < m["lp_binom_eps"] - 1 and m["lp_iid"] < m["lp_hoeff"]
    for mm in W[30]:  # 30: Gisin and Gisin's local model: J ≤ 0, p ≈ 1
        assert mm["j_trial"] < 0 and mm["lp_binom"] > -0.5
    good, local = W[31][("nist5", "published", "published")], W[31][("nist5", "gisin", "published")]
    for mm in (good, local):  # 31: without the «+0», «0+» terms: positive for the local model too
        assert mm["n11pp"] / mm["t11"] - mm["n22pp"] / mm["t22"] > 0
    assert local["j_trial"] < 0
    if exact:
        for k in (20, 22, 25):
            for q, x in exact[k].items():
                key = {"J": "j_trial", "f": "f_s"}.get(q, q)
                assert W[k][key] == pytest.approx(x, rel=1e-3, abs=1e-12), (k, q)
        for n, x in exact[21].items():
            assert W[21][n]["lp_binom"] == pytest.approx(x, abs=1e-3)


def test_the_ways_on_the_built_atlas(atlas):
    _check_ways(_ways(atlas), WAYS)


def test_the_ways_on_three_more_seeds(seeds):
    for s, pts in seeds.items():
        for combo, v in pts.items():
            assert v[0] != "refused" and v[0].check_counts()["failed"] == 0, (s, combo)
        _check_ways(_ways(pts))


def test_way_29_the_p_value_read_where_it_is_smallest(atlas):
    """A local model with J = 0 exactly (each contributing trial a success with probability ½), the binomial p read
    at the frames of the built Boulder point (its N_χ at each frame) or at the fixed end: the smallest over the frames
    is ≤ 0.05 in about 0.21 of the runs and ≤ 0.01 in about 0.055, against 0.05 and 0.01 at the fixed end (EX2b §2.6
    way 29, 2·10⁵ runs there; Shalm et al.'s supplement: stopping where p is lowest gives «a p-value that is nearly two
    orders of magnitude lower»)."""
    from scipy import stats as sps
    frames = atlas[("nist5", "published", "published")][1]
    nchi = sorted({f["meas"]["n_chi"] for f in frames if f["meas"]["n_chi"]})
    assert nchi[-1] == 12127 and len(nchi) >= 18
    rng = np.random.default_rng(29)
    R = 40000
    succ = np.zeros(R, np.int64)
    minp = np.ones(R)
    prev = 0
    for c in nchi:
        succ += rng.binomial(c - prev, 0.5, R)
        prev = c
        minp = np.minimum(minp, sps.binom.sf(succ - 1, c, 0.5))
    pend = sps.binom.sf(succ - 1, nchi[-1], 0.5)
    assert np.mean(pend <= 0.05) == pytest.approx(0.05, abs=0.006)
    assert np.mean(minp <= 0.05) == pytest.approx(0.206, abs=0.02)
    assert np.mean(minp <= 0.01) == pytest.approx(0.055, abs=0.01)
    # the bench's own readout at each frame is that p of its counts so far, and the check says it is not the test's
    m = [f["meas"] for f in frames]
    assert all(x["lp_binom"] == pytest.approx(BP.binomial_martingale_log10p(x["n_s"], x["n_chi"]), rel=1e-5, abs=1e-9)
               for x in m if x["n_chi"])


# --- V53 (aj): the heralding statistic aimed at η ----------------------------------------------------------------------
def test_the_heralding_statistic_resolves_a_five_percent_efficiency_error(monkeypatch):
    """Part 4's trials simulated in time (4·10⁵ per step, ten steps) against slot tables made with η 5 % too low: the
    heralding of each side fails at more than 5σ (the χ² of all the outcomes resolved a 10 % error, not 5 %, with 10⁶
    slots; review R2-W F2); with the right tables both pass."""
    def run(preset):
        h = Harness(V, preset)
        for k in range(1, 11):
            h.run_to(100.0 * k)
        return h
    ok = run("detectors").checks()
    assert ok["heraldA"]["ok"] is True and ok["heraldB"]["ok"] is True
    real = EXP.Law.slot_table

    def wrong(self, a, b, eta_a, eta_b, pd_a, pd_b, mu):
        return real(self, a, b, 0.95 * eta_a, 0.95 * eta_b, pd_a, pd_b, mu)
    monkeypatch.setattr(EXP.Law, "slot_table", wrong)
    bad = run("detectors").checks()
    assert bad["heraldA"]["ok"] is False and bad["heraldB"]["ok"] is False


def test_part_5s_trials_in_time_agree_with_the_tables_and_its_heralding_sees_an_efficiency_error():
    """Boulder's five pulses: 40 samples of 4·10⁵ trials simulated in time (``Pulsed._in_time``, 1.6·10⁷ trials) against
    the engine's tables: χ² and the heralding of each side within 5σ; the same time stream against tables made with η
    5 % too low moves each side's z by about 3 (measured 3.1 and 3.2): the polarisers near V transmit few of the mostly
    |HH⟩ photons, so the singles are few (P(+) ≈ 3·10⁻⁴ per trial), and a point of the bench, twenty samples, resolves
    an efficiency error of about 11 % at 5σ, not 5 % [weakens EX2b §2.6's estimate, made with part 4's devices]; the
    drawer states the error each point resolves."""
    from scipy import stats as sps
    S = EXP.pulsed_setup("nist", "published", 5, "published", "quantum", "published")
    st = tuple(PD.Detector(eta=d.eta * 0.95, dark_rate=d.dark_rate, dead_time=d.dead_time,
                           jitter_sigma=d.jitter_sigma) for d in S["stations"])
    wrong = dict(S, tables=BS.source_trial("nist_2015", 5, stations=st)["tables"])
    zs = {}
    for name, SS in (("right", S), ("wrong", wrong)):
        c = EXP.Pulsed(SS, np.random.default_rng(1), (1, 2))
        for _ in range(40):
            c._in_time()
        assert c.timed_n == 40 * EXP.Pulsed.N_TIME
        zs[name] = [(c.herald[s][0] - c.herald[s][2]) / math.sqrt(c.herald[s][3]) for s in "AB"]
        if name == "right":
            big = c.timed_exp >= 5
            x2 = float(np.sum((c.timed[big] - c.timed_exp[big]) ** 2 / c.timed_exp[big]))
            assert sps.chi2.sf(x2, int(big.sum()) - 4) > 1e-6
    shift = [w - r for w, r in zip(zs["wrong"], zs["right"])]
    assert max(abs(z) for z in zs["right"]) < 5 and min(shift) > 2.5, zs


# --- V53 (ak): the direction rule of the fixed settings ---------------------------------------------------------------
def test_fixed_settings_take_the_more_time_like_direction():
    """With fixed settings «the setting» is the moment the analyser was set; at L_A = 100 m, L_B = 500 m the check
    relates Alice's setting to Bob's later detection (the random branch's rule), mirrored at 500/100 m; the value is
    the interval of those events against the closed form, and as the settings age both directions turn time-like."""
    for LA, LB, x, y in ((100.0, 500.0, "A", "B"), (500.0, 100.0, "B", "A")):
        h = Harness(V, "scan", {"L_A_m": LA, "L_B_m": LB})
        ch = h.checks()["st_loc"]
        lab = render(ch["label"])
        assert lab.startswith(f"Fixed setting at {x} ↔ detection at {y} of the next pair: space-like"), lab
        far = max(LA, LB)
        assert ch["value"] == pytest.approx(far ** 2 - (LA + LB) ** 2, rel=1e-12)
        assert ch["ref"] == pytest.approx(ch["value"], rel=1e-12)
        h.run_to(5e-6)
        h.sim._spacetime_checks()
        ch = h.checks()["st_loc"]
        assert "OPEN" in render(ch["label"]) and ch["value"] == pytest.approx(
            (C * 5e-6 + far) ** 2 - (LA + LB) ** 2, rel=1e-9)


# --- V53 (f): Gisin and Gisin's slot table from bell_stats ------------------------------------------------------------
def test_gisin_and_gisins_slot_table_is_bell_stats():
    law = EXP.Law("photon", "gg")
    rng = np.random.default_rng(7)
    for _ in range(20):
        a, b = rng.uniform(-90, 90, 2)
        eta_a, eta_b, pa, pb, mu = rng.uniform(0.5, 1), rng.uniform(0.5, 1), *rng.uniform(0, 1e-3, 2), \
            rng.uniform(1e-3, 0.5)
        got = law.slot_table(float(a), float(b), eta_a, eta_b, pa, pb, mu)
        ref = BS.gisin_slot_table(law.port_table(float(a), float(b)), eta_a, eta_b, pa, pb, mu)
        assert np.array_equal(got, ref)
    assert not hasattr(EXP, "or_tables")
