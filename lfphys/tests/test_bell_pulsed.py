# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The pulsed loophole-free photon tests of 2015 with the engine's devices and sources (EX2b design §2.2–§2.5): the
published numbers of Giustina et al. (PRL 115, 250401 and its supplemental material) and Shalm et al. (PRL 115,
250402 and its supplementary material) reproduced with ``photodetector.DEVICES``/``SOURCES`` and
``bell_stats.source_trial``: Giustina's quoted optimum and J from the counts, Shalm's threshold «from 2/3 to 72.5 %»,
the pair probabilities derived from the published singles, the trials to each stopping criterion of Table I, the
cells of Table S-II, the invalid trials of the blind digitizers; the wrong ways of the bench (EX2b §2.6) fail for
their computed reasons."""

import math

import numpy as np
import pytest
from scipy import optimize

from lfphys.core.quantum import qubits as Q
from lfphys.theories.models import photodetector as PD
from lfphys.tools import bell_stats as BS

rng = np.random.default_rng(250401)
V, N = PD.SOURCES["vienna_2015"], PD.SOURCES["nist_2015"]


def test_giustinas_quoted_optimum():
    """«For the pure state (2), the above mentioned detection efficiencies, and 3 500 down-conversion pairs produced
    per second …, quantum mechanics predicts an optimal J-value of about 4 × 10−5»: 3.93·10⁻⁵ per 1 µs trial at the
    paper's angles read from H (within 5 %; 3.73·10⁻⁵ with the bound 10⁻⁶ of background per trial); the same numbers
    read from V give J < 0, so the paper's angles are from H."""
    rho = PD.source_state("vienna_2015", 1.0)
    ang = PD.source_settings("vienna_2015")
    J = BS.j_polarisers(rho, ang, 0.786, 0.762, 0.0, 0.0, V["pairs_quoted"])
    assert J == pytest.approx(4e-5, rel=0.05) and J == pytest.approx(3.929e-5, rel=1e-3)
    assert BS.j_polarisers(rho, ang, 0.786, 0.762, 1e-6, 1e-6, V["pairs_quoted"]) == pytest.approx(3.729e-5, rel=1e-3)
    from_v = tuple(x + math.pi / 2 for x in ang)
    assert BS.j_polarisers(rho, from_v, 0.786, 0.762, 0.0, 0.0, V["pairs_quoted"]) < -5e-4


def test_giustinas_counts_give_the_published_j():
    """(S2)–(S6): J = N++11/N11 − N+0 12/N12 − N0+ 21/N21 − N++22/N22 = 7.27·10⁻⁶ («a J-value of 7.27 × 10−6») and
    the Eberhard value 4(N++11 − N+0 12 − N0+ 21 − N++22) = 25 456; the i.i.d. z of the multinomial error 12.10."""
    n, c = V["trials_per_pair"], V["counts"]
    tab = [[np.array([[c[0], 0], [0, n[(0, 0)] - c[0]]]), np.array([[0, c[1]], [0, n[(0, 1)] - c[1]]])],
           [np.array([[0, 0], [c[2], n[(1, 0)] - c[2]]]), np.array([[c[3], 0], [0, n[(1, 1)] - c[3]]])]]
    J, se = BS.j_estimate(tab)
    assert round(J, 8) == V["j_published"] and J == pytest.approx(7.2681e-6, abs=1e-10)
    assert 4 * (c[0] - c[1] - c[2] - c[3]) == V["eberhard_value"] == 25456
    assert J / se == pytest.approx(12.10, abs=0.005)


def test_shalms_threshold_from_two_thirds_to_72_5_percent():
    """«These background counts in our system raise the efficiency needed to violate a Bell inequality from 2/3 to
    72.5 %»: the smallest equal efficiency at which some Eberhard state and angles give J > 0 with 8.9·10⁻⁷ (Alice)
    and 3.2·10⁻⁷ (Bob) of background per window and ≈ 5·10⁻⁴ pairs per pulse is 0.7265 (± 0.002). Without the
    background it approaches 2/3 as r → 0 (J per trial of order 10⁻¹² there: |r| = 0.005 violates at η = 0.668, below
    the design's 0.6698, which is the threshold of the fixed state r = −0.02: its search stopped at |r| = 0.02)
    [error in earlier]."""
    th = BS.threshold_efficiency("eberhard", 8.9e-7, 5e-4, lo=0.70, hi=0.75, tol=5e-4, starts=3, p_dark_b=3.2e-7)
    assert th == pytest.approx(0.7265, abs=0.002)
    assert BS.best_j(Q.eberhard_state(-0.005), 0.668, 0.668, 0.0, 0.0, 5e-4, starts=4)[0] > 5e-12
    assert BS.best_j(Q.eberhard_state(-0.02), 0.669, 0.669, 0.0, 0.0, 5e-4, starts=4)[0] < 0
    th_r = BS.threshold_efficiency(Q.eberhard_state(-0.02), 0.0, 5e-4, lo=0.66, hi=0.68, tol=2e-4, starts=3)
    assert th_r == pytest.approx(0.6698, abs=5e-4)


def test_pair_probabilities_derived_from_the_published_singles():
    """Vienna: one mean per trial fits the four singles of (S18) to +3, −8, +3.5, +0.7 %: 2.80·10⁻³ (± 2 %; the quoted
    «about 3 500 pairs» per second, 3.5·10⁻³, gives singles 25 % high); Boulder: Alice's singles at a in Table S-II
    give 7.06·10⁻⁴ per pulse (± 2 %; the quoted ≈ 5·10⁻⁴ gives them 29 % low). The other three Boulder singles
    imply 6.9–7.5·10⁻⁴ (stated)."""
    mv, mn = BS.pairs_from_singles("vienna_2015"), BS.pairs_from_singles("nist_2015")
    assert mv == pytest.approx(2.80e-3, rel=0.02) and mn == pytest.approx(7.06e-4, rel=0.02)
    sA, sB = V["singles"]["A"], V["singles"]["B"]
    meas = np.array([(sA[(0, 0)] + sA[(0, 1)]) / 2, (sA[(1, 0)] + sA[(1, 1)]) / 2, (sB[(0, 0)] + sB[(1, 0)]) / 2,
                     (sB[(0, 1)] + sB[(1, 1)]) / 2])

    def singles(t):
        return np.array([t[0][0][0].sum(), t[1][0][0].sum(), t[0][0][:, 0].sum(), t[0][1][:, 0].sum()])

    res = singles(BS.source_trial("vienna_2015")["tables"]) / meas - 1
    assert res == pytest.approx([0.031, -0.083, 0.035, 0.007], abs=0.004)
    hi = singles(BS.source_trial("vienna_2015", mu=V["pairs_quoted"])["tables"]) / meas - 1
    assert np.mean(hi) == pytest.approx(0.25, abs=0.03)
    t2 = N["table_s2"]
    s_a = sum(t2[k][0] + t2[k][1] for k in ((0, 0), (0, 1))) / sum(sum(t2[k]) for k in ((0, 0), (0, 1)))
    lo = BS.source_trial("nist_2015", 5, mu=N["pairs_quoted"])["tables"][0][0][0].sum() / s_a - 1
    assert lo == pytest.approx(-0.29, abs=0.02)
    assert BS.source_trial("nist_2015", 5)["tables"][0][0][0].sum() == pytest.approx(s_a, rel=1e-9)


@pytest.mark.parametrize("n", [1, 3, 5, 7])
def test_trials_to_each_stopping_criterion_agree_with_table_1(n):
    """Table I: the trials up to N_stop (2 376, 7 211, 12 127, 16 979 contributing trials) were 1.757, 1.757, 1.774,
    1.778·10⁸; the engine's expected N_stop/p_χ with the derived pairs: 1.737, 1.757, 1.772, 1.771·10⁸ (within 3 %).
    The success fraction N(++|ab)/N_stop of Table I lies 0.03, 0.34, 0.63 and 2.36 binomial σ from the engine's f
    (the design said 0.0, 0.5, 0.6, 1.4 σ [error in earlier]; Shalm et al. attribute the seven-pulse value to
    slot-to-slot variation of the experiment, which the bench does not have)."""
    ns, nstop, total = N["table_1"][n][:3]
    r = BS.source_trial("nist_2015", n)
    assert nstop / r["p_chi"] == pytest.approx(total, rel=0.03)
    assert nstop / r["p_chi"] == pytest.approx({1: 1.737e8, 3: 1.757e8, 5: 1.772e8, 7: 1.771e8}[n], rel=1e-3)
    assert r["f"] == pytest.approx({1: 0.5293, 3: 0.5290, 5: 0.5288, 7: 0.5285}[n], abs=1e-4)
    sig = math.sqrt(r["f"] * (1 - r["f"]) / nstop)
    assert (r["f"] - ns / nstop) / sig == pytest.approx({1: 0.03, 3: 0.34, 5: 0.63, 7: 2.36}[n], abs=0.02)


def test_table_s2_and_boulders_j():
    """Table S-II (five pulses): with the derived pairs the engine gives eleven of the twelve detection cells within
    8 % (the design quoted 0.3–10 % for 6.9·10⁻⁴ per pulse), the small «++» cell at a′b′ (106 counts; J subtracts
    it) 50 % high; J per trial 1.575·10⁻⁵ against the table's 1.415·10⁻⁵ (and 9.45·10⁻⁶ with the quoted pairs)."""
    t2 = N["table_s2"]
    r = BS.source_trial("nist_2015", 5)
    devs = []
    for (i, j), c in t2.items():
        n = sum(c)
        t = r["tables"][i][j]
        for got, cnt in zip((t[0, 0], t[0, 1], t[1, 0]), c[:3]):
            devs.append(((i, j), got / (cnt / n) - 1))
    big = [d for d in devs if abs(d[1]) > 0.10]
    assert len(big) == 1 and big[0][0] == (1, 1) and big[0][1] == pytest.approx(0.50, abs=0.05)
    assert max(abs(d[1]) for d in devs if d not in big) < 0.081
    J_table = t2[(0, 0)][0] / sum(t2[(0, 0)]) - t2[(0, 1)][1] / sum(t2[(0, 1)]) - t2[(1, 0)][2] / sum(t2[(1, 0)]) \
        - t2[(1, 1)][0] / sum(t2[(1, 1)])
    assert J_table == pytest.approx(1.4152e-5, abs=1e-9)
    assert r["J"] == pytest.approx(1.575e-5, rel=2e-3)
    assert BS.source_trial("nist_2015", 5, mu=N["pairs_quoted"])["J"] == pytest.approx(9.447e-6, rel=2e-3)


def test_viennas_bench():
    """With the derived pairs and the quoted visibility 0.99 (a Werner admixture): J = 1.59·10⁻⁵ per trial, f =
    0.5247, an expected N_χ within 2 % of the evaluated block's 276 514 over its 3 502 784 150 valid trials; the
    measured J = 7.27·10⁻⁶ corresponds to V ≈ 0.984 in this model (EX2b §12 item 1). The pair-number law: J =
    3.73·10⁻⁵ (Poisson), 3.725·10⁻⁵ (10 modes), 3.69·10⁻⁵ (one mode) at the quoted 3.5·10⁻³: a 1 % bracket."""
    r = BS.source_trial("vienna_2015")
    assert r["J"] == pytest.approx(1.588e-5, rel=3e-3) and r["f"] == pytest.approx(0.5247, abs=2e-4)
    nchi = sum(V["counts"])
    assert nchi == 276514 and V["valid_trials"] * r["p_chi"] == pytest.approx(nchi, rel=0.02)
    v_fit = optimize.brentq(lambda v: BS.source_trial("vienna_2015", visibility=v)["J"] - 7.2681e-6, 0.97, 0.995)
    assert v_fit == pytest.approx(0.984, abs=0.001)
    rho, ang = PD.source_state("vienna_2015", 1.0), PD.source_settings("vienna_2015")
    j = {K: BS.j_polarisers(rho, ang, 0.786, 0.762, 1e-6, 1e-6, 3.5e-3, *(("thermal", K) if K else ()))
         for K in (None, 10.0, 1.0)}
    assert (j[None], j[10.0], j[1.0]) == pytest.approx((3.729e-5, 3.725e-5, 3.691e-5), rel=5e-4)
    assert j[1.0] < j[10.0] < j[None] and (j[None] - j[1.0]) / j[None] < 0.011


def test_the_wrong_ways_fail_for_computed_reasons():
    """EX2b §2.6, ways 22–27, 31: Boulder (five pulses) with windows three times wider: J = +3.6·10⁻⁶, f = 0.5064; a
    third of them: the jitter keeps 0.898 and 0.959 of the detections, J = −1.2·10⁻⁵; the whole pulse spacing:
    J = −9.4·10⁻⁵; the SPCM-NIR in place of the TES at Vienna (system efficiency 0.786·0.68/0.95, 250 dark counts per
    second over the 1 µs trial): J = −5.9·10⁻⁴ at the published state, no state and no angles give J > 0; |Φ+⟩ at its
    best angles: Vienna −1.6·10⁻⁴, Boulder −2.5·10⁻⁴; p++(ab) − p++(a′b′) without the no-detection terms is positive
    (+1.4·10⁻⁴ with the derived pairs; the design's +1.0·10⁻⁴ is at the quoted 5·10⁻⁴)."""
    w = N["windows"]
    x3 = BS.source_trial("nist_2015", 5, windows=(3 * w[0], 3 * w[1]))
    assert x3["J"] == pytest.approx(3.65e-6, rel=0.02) and x3["f"] == pytest.approx(0.5064, abs=2e-4)
    third = BS.source_trial("nist_2015", 5, windows=(w[0] / 3, w[1] / 3))
    keep = [e / d.eta for e, d in zip(third["eta"], PD.DEVICES["snspd_nist_wsi_2015"]["stations"].values())]
    assert keep == pytest.approx([0.898, 0.959], abs=5e-4) and third["J"] == pytest.approx(-1.216e-5, rel=0.01)
    assert BS.source_trial("nist_2015", 5, windows=(N["pulse_period"],) * 2)["J"] == pytest.approx(-9.37e-5, rel=0.01)
    swap = 0.68 / PD.DEVICES["tes_vienna_2015"]["detector"].eta
    spcm = [PD.Detector(d.eta * swap, PD.DEVICES["spcm_nir_800_13"]["detector"].dark_rate)
            for d in PD.DEVICES["tes_vienna_2015"]["stations"].values()]
    r = BS.source_trial("vienna_2015", stations=spcm)
    assert [d.eta for d in spcm] == pytest.approx([0.5626, 0.5454], abs=1e-4) and r["J"] == pytest.approx(-5.94e-4,
                                                                                                         rel=0.01)
    assert BS.best_eberhard_j(*r["eta"], *r["p_bg"], r["mu"], starts=3)[0] < 0
    phi = Q.dm(Q.PHI_PLUS)
    for key, n, ref in (("vienna_2015", 1, -1.57e-4), ("nist_2015", 5, -2.53e-4)):
        s = BS.source_trial(key, n)
        jb = BS.best_j(Q.werner(phi, PD.SOURCES[key]["visibility"]), *s["eta"], *s["p_bg"], s["mu"], starts=4,
                       x0=(0.0, math.pi / 4, math.pi / 8, 3 * math.pi / 8))[0]
        assert jb == pytest.approx(ref, rel=0.02)
    t = BS.source_trial("nist_2015", 5)["tables"]
    assert t[0][0][0, 0] - t[1][1][0, 0] == pytest.approx(1.40e-4, rel=0.01)
    tq = BS.source_trial("nist_2015", 5, mu=N["pairs_quoted"])["tables"]
    assert tq[0][0][0, 0] - tq[1][1][0, 0] == pytest.approx(1.00e-4, rel=0.01)


def test_viennas_invalid_trials_are_consistent_with_the_published_count():
    """3 510 632 448 − 3 502 784 150 = 7 848 298 invalid trials (0.2236 %). The photons' triggers, from the published
    singles (S18) and coincidences (S3)–(S6) averaged over the setting pairs (both digitizers together 7.20·10⁻⁴ per
    trial, not the 8.50·10⁻⁴ sum of the singles: a pair seen at both stations invalidates the same trials), give
    0.144 % if they arrive before 824 ns of the trial (two trials each) and 0.216 % after (three): both below the
    published fraction, the rest being the noise triggers the supplement mentions (3.7·10⁻⁴ or 3.6·10⁻⁵ per trial for
    both digitizers). A consistency check (the arrival time inside the trial is not in the texts read): with the noise
    taken from the published count the simulated digitizers reproduce it within 5σ."""
    sA, sB, n, c = V["singles"]["A"], V["singles"]["B"], V["trials_per_pair"], V["counts"]
    pp = {(0, 0): c[0] / n[(0, 0)], (1, 1): c[3] / n[(1, 1)], (0, 1): sA[(0, 1)] - c[1] / n[(0, 1)],
          (1, 0): sB[(1, 0)] - c[2] / n[(1, 0)]}
    tab = sum(np.array([[pp[k], sA[k] - pp[k]], [sB[k] - pp[k], 1 - sA[k] - sB[k] + pp[k]]]) for k in pp) / 4
    assert 1 - tab[1, 1] == pytest.approx(7.204e-4, rel=1e-3) and tab[0].sum() + tab[:, 0].sum() == pytest.approx(
        8.503e-4, rel=1e-3)
    f_pub = 1 - V["valid_trials"] / V["laser_pulses"]
    assert f_pub == pytest.approx(2.2356e-3, rel=1e-4)
    T, tb = V["trial"], PD.DEVICES["tes_vienna_2015"]["blind_time"]
    early, late = PD.invalid_trials(tab, tb, T, 0.1e-6), PD.invalid_trials(tab, tb, T, 0.9e-6)
    assert early == pytest.approx(1.4395e-3, rel=1e-3) and late == pytest.approx(2.1581e-3, rel=1e-3)
    assert early < late < f_pub
    q = optimize.brentq(lambda x: PD.invalid_trials(tab, tb, T, 0.1e-6, (x / 2, x / 2)) - f_pub, 0.0, 1e-2)
    assert q == pytest.approx(3.67e-4, rel=0.01)
    m = 2_000_000
    k = rng.choice(4, size=m, p=tab.ravel())
    na, nb = (np.flatnonzero(rng.random(m) < q / 2) for _ in range(2))
    ta = np.sort(np.concatenate([np.flatnonzero(k < 2) * T + 0.1e-6, (na + rng.random(len(na))) * T]))
    tbb = np.sort(np.concatenate([np.flatnonzero((k == 0) | (k == 2)) * T + 0.1e-6, (nb + rng.random(len(nb))) * T]))
    inv = PD.flag_invalid(ta, tbb, tb, T, m)
    runs = int(np.sum(np.diff(inv.astype(np.int8)) == 1))
    assert abs(inv.mean() - f_pub) < 5 * 3 * math.sqrt(runs) / m
