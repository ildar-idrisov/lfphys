# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""lfphys.theories.models.photodetector (EX2 §4.7, EX2b §2.5): every closed form against a Monte Carlo of the time
stream (5σ), the limits of an ideal detector, the devices' values against their data sheets and papers; the pulsed
trials (the window's share, the background of n pulses, the blind digitizer's invalid trials, thermal pair numbers)
against the time-stream Monte Carlo of pulsed trials."""

import math

import numpy as np
import pytest

from lfphys.core.quantum import qubits as Q
from lfphys.theories.models import photodetector as PD
from lfphys.tools import bell_stats as BS

rng = np.random.default_rng(2015)


def _sequential(t, td):
    """The non-paralysable rule, one count after another (the plain definition)."""
    keep, last = [], -math.inf
    for x in t:
        if x - last >= td:
            keep.append(True)
            last = x
        else:
            keep.append(False)
    return np.array(keep, bool)


@pytest.mark.parametrize("n_td", [0.01, 0.3, 2.0])
def test_dead_time_scan_equals_the_plain_rule(n_td):
    td = 50e-9
    t = PD.poisson_times(n_td / td, 0.0, 2e-3, rng)
    assert np.array_equal(PD._nonparalysable(t, td), _sequential(t, td))


@pytest.mark.parametrize("R,eta,d,td", [(2e6, 0.7, 1e4, 22e-9), (2e7, 0.65, 100.0, 22e-9), (5e6, 1.0, 0.0, 50e-9),
                                        (1e5, 0.68, 250.0, 20e-9)])
def test_observed_rate_against_the_time_stream(R, eta, d, td):
    det = PD.Detector(eta, d, td, 0.15e-9)
    dur = 4e5 / max(R * eta, 1.0)
    tags = PD.detect(PD.poisson_times(R, 0.0, dur, rng), det, 0.0, dur, rng)
    m = float(PD.detector_rate(R, det))
    assert m == pytest.approx((eta * R + d) / (1 + (eta * R + d) * td), rel=1e-15)
    assert abs(len(tags) - m * dur) < 5 * math.sqrt(m * dur)  # the dead-time count is sub-Poissonian: 5σ is generous
    assert float(PD.true_rate(m, td)) == pytest.approx(eta * R + d, rel=1e-12)
    # the live fraction: the share of time not covered by dead intervals after recorded counts
    tol = 5 * math.sqrt(m * dur) * td / dur
    assert float(PD.live_fraction(m, td)) == pytest.approx(1 - len(tags) * td / dur, abs=tol)


def test_data_sheet_dead_time_correction():
    """SPCM-AQRH Rev 2023-1, Figure 1: Correction Factor = 1/(1 - t_d C_R); Table 1: 1.02 at 1 Mc/s (22 ns gives
    1.0225). The tabulated factors at 5, 10, 20 and 25 Mc/s (1.16, 1.40, 2.35, 3.32) follow the same form to 2.5 % with
    one effective dead time of 28.2 ns (each alone implies 27.6-28.7 ns), not with the nominal 22 ns (2.22 instead of
    3.32 at 25 Mc/s): the form holds, the dead time at high rates is longer than the nominal one."""
    assert float(PD.true_rate(1e6, 22e-9)) / 1e6 == pytest.approx(1.02, abs=0.005)
    table = ((5e6, 1.16), (10e6, 1.40), (20e6, 2.35), (25e6, 3.32))
    implied = [(1 - 1 / cf) / m for m, cf in table]
    assert min(implied) == pytest.approx(27.6e-9, abs=0.1e-9) and max(implied) == pytest.approx(28.7e-9, abs=0.1e-9)
    for m, cf in table:
        assert float(PD.true_rate(m, 28.2e-9)) / m == pytest.approx(cf, rel=0.025)
    assert float(PD.true_rate(25e6, 22e-9)) / 25e6 == pytest.approx(2.22, abs=0.005)
    with pytest.raises(ValueError):
        PD.true_rate(5e7, 22e-9)


@pytest.mark.parametrize("ra,rb,w", [(1e5, 2e5, 25e-9), (3e5, 3e5, 2e-9)])
def test_accidental_rate_against_the_time_stream(ra, rb, w):
    dur = 0.5
    ta, tb = PD.poisson_times(ra, 0, dur, rng), PD.poisson_times(rb, 0, dur, rng)
    n = PD.coincidences(ta, tb, w, delay=100e-9)
    ref = float(PD.accidental_rate(w, ra, rb)) * dur
    assert abs(n - ref) < 5 * math.sqrt(ref)


@pytest.mark.parametrize("w,sa,sb", [(2e-9, 0.5e-9, 0.5e-9), (0.5e-9, 0.5e-9, 0.5e-9), (0.5e-9, 0.1486e-9, 0.1486e-9),
                                     (1e-9, 0.1e-9, 0.4e-9)])
def test_window_share_against_the_time_stream(w, sa, sb):
    n = 200_000
    t = np.sort(rng.uniform(0, 1.0, n))
    a = PD.detect(t, PD.Detector(jitter_sigma=sa), 0, 1.0, rng)
    b = PD.detect(t, PD.Detector(jitter_sigma=sb), 0, 1.0, rng)
    p = PD.window_share(w, sa, sb)
    if sa == sb:
        assert p == pytest.approx(math.erf(w / (4 * sa)), rel=1e-15)
    k = PD.coincidences(a, b, w)
    assert abs(k / n - p) < 5 * math.sqrt(p * (1 - p) / n) + 1e-4  # + the accidental pairs of neighbours (< 1e-5)


def test_ideal_detector_limits():
    t = PD.poisson_times(1e6, 0, 1e-2, rng)
    assert np.array_equal(PD.detect(t, PD.IDEAL, 0, 1e-2, rng), t)
    assert float(PD.observed_rate(3e6, 0.0)) == 3e6
    assert PD.window_share(1e-9, 0.0) == 1.0 and PD.window_share(0.0, 0.0) == 0.0
    assert PD.dark_click_probability(0.0, 1e-6) == 0.0
    assert PD.slot_coupling(0.0, 0.0, 1e-6) == 0.0
    # approaching the limits continuously
    assert float(PD.observed_rate(1e6, 1e-15)) == pytest.approx(1e6, rel=1e-8)
    assert PD.window_share(2e-9, 1e-13) == pytest.approx(1.0, abs=1e-15)
    with pytest.raises(ValueError):
        PD.Detector(eta=1.2)
    with pytest.raises(ValueError):
        PD.Detector(dark_rate=-1.0)


@pytest.mark.parametrize("mean,eta,d", [(0.05, 0.7, 300.0), (0.8, 0.68, 5e4), (0.0, 0.7, 1e5)])
def test_slot_click_probability_against_the_time_stream(mean, eta, d):
    slot, n = 1e-6, 200_000
    det = PD.Detector(eta, d, 22e-9, 0.15e-9)
    t = PD.poisson_times(mean / slot, 0, n * slot, rng)
    clicks = PD.slot_clicks(PD.detect(t, det, 0, n * slot, rng), slot, n)
    p = float(PD.click_probability(mean, det, slot))
    assert p == pytest.approx(-math.expm1(-(eta * mean + d * slot)), rel=1e-15)
    if mean == 0.0:
        assert p == pytest.approx(PD.dark_click_probability(d, slot), rel=1e-15)
    eps = PD.slot_coupling(det.dead_time, det.jitter_sigma, slot)
    assert eps < 0.03
    assert abs(clicks.mean() - p) < 5 * math.sqrt(p * (1 - p) / n) + eps * p


def test_coincidence_rates_against_the_time_stream():
    """A continuous pair source (|Phi+>, polarisers at 0 and 30 degrees, two detectors per station: real devices with
    a bright background) counted with a 25 ns window: per detector pair, the counted coincidences equal the true ones
    in the window plus the accidentals."""
    R, dur, w = 1e5, 1.0, 25e-9
    PA, PB = Q.polarizer_projectors(0.0), Q.polarizer_projectors(math.radians(30))
    P = Q.joint_probabilities(Q.PHI_PLUS, PA, PB)
    da = [PD.Detector(0.7, 2e5, 22e-9, 0.5e-9), PD.Detector(0.65, 1e5, 22e-9, 0.5e-9)]
    db = [PD.Detector(0.68, 1.5e5, 20e-9, 0.15e-9), PD.Detector(0.7, 3e4, 50e-9, 0.15e-9)]
    ref = PD.coincidence_rates(R, P, da, db, w)
    te = PD.poisson_times(R, 0, dur, rng)
    k = rng.choice(4, size=len(te), p=P.ravel())
    ia, ib = k // 2, k % 2
    ta = [PD.detect(te[ia == i], d, 0, dur, rng) for i, d in enumerate(da)]
    tb = [PD.detect(te[ib == j], d, 0, dur, rng) for j, d in enumerate(db)]
    for i in range(2):
        assert abs(len(ta[i]) - ref["singles_a"][i] * dur) < 5 * math.sqrt(ref["singles_a"][i] * dur)
        for j in range(2):
            exp = (ref["true"][i, j] + ref["accidental"][i, j]) * dur
            assert ref["accidental"][i, j] * dur > 100  # the background matters here
            assert abs(PD.coincidences(ta[i], tb[j], w) - exp) < 5 * math.sqrt(exp)


def test_pair_slots_respects_each_stations_clock_and_settings():
    """Slots on each station's own clock (delays 1.7 µs and 0.4 µs): with ideal detectors and |Phi+> at equal settings
    every pair clicks the same port at both stations in its own slot; the settings switch per slot."""
    n, slot = 2000, 1e-6
    pp = [[Q.joint_probabilities(Q.PHI_PLUS, Q.polarizer_projectors(a), Q.polarizer_projectors(b)) for b in (0.0, 0.5)]
          for a in (0.0, 0.5)]
    sa = rng.integers(0, 2, n)
    (ca, cb), (ta, tb) = PD.pair_slots(n, slot, 3e5, pp, sa, sa, [PD.IDEAL, PD.IDEAL], [PD.IDEAL, PD.IDEAL], rng,
                                       delay_a=1.7e-6, delay_b=0.4e-6)
    assert len(ta[0]) + len(ta[1]) == len(tb[0]) + len(tb[1]) > 0.9 * 3e5 * n * slot
    for i in range(2):
        assert np.array_equal(ca[i], cb[i])
    # the absorbed port of a polariser has no detector: one detector per station sees only its port
    (ca1, cb1), _ = PD.pair_slots(n, slot, 3e5, pp, sa, sa, [PD.IDEAL], [PD.IDEAL], rng)
    assert np.array_equal(ca1[0], cb1[0]) and 0.1 < ca1[0].mean() < 0.2


def test_devices_quote_their_data_sheets():
    """SPCM-AQRH Rev 2023-1 Table 1 (650 nm: PDE 65 % typ.; grade -X4: at most 100 counts/s; dead time 22 ns; timing
    resolution 350 ps) and SPCM-NIR Rev 2018-09 Table 2 (800 nm: 68 % typ.; W3: at most 250 counts/s; dead time 20 ns
    typ.; 350 ps)."""
    a = PD.DEVICES["spcm_aqrh_14_650nm"]["detector"]
    b = PD.DEVICES["spcm_nir_800_13"]["detector"]
    assert (a.eta, a.dark_rate, a.dead_time) == (0.65, 100.0, 22e-9)
    assert (b.eta, b.dark_rate, b.dead_time) == (0.68, 250.0, 20e-9)
    for det in (a, b):
        assert 2 * math.sqrt(2 * math.log(2)) * det.jitter_sigma == pytest.approx(350e-12, rel=1e-12)
    for key in ("spcm_aqrh_14_650nm", "spcm_nir_800_13"):
        dev = PD.DEVICES[key]
        assert dev["basis"].startswith("Excelitas") and str(dev["title"]) and str(dev["values"])
    assert (PD.DEVICES["spcm_aqrh_14_650nm"]["wavelength_nm"], PD.DEVICES["spcm_nir_800_13"]["wavelength_nm"]) == (
        650.0, 800.0)



# --- EX2b: the devices of the loophole-free tests and pulsed trials (design §2.2–§2.5) ----------------------------
def test_superconducting_devices_quote_their_papers():
    """Giustina et al. 2015 (main text and supplement): system heralding efficiencies 78.6 % and 76.2 %, detection
    efficiency «over 95%», background «less than one count per second» with the laser blocked, the digitizer «up to
    2 176 ns» blind; Shalm et al. 2015: 91 ± 2 %, system 74.7 % and 75.6 %, background 8.9e-7 and 3.2e-7 per window of
    about 625 and 781 ps; Marsili et al. 2013: jitter ≈ 150 ps FWHM, reset 40 ns, device dark counts ≈ 0.01 per
    second."""
    tes = PD.DEVICES["tes_vienna_2015"]
    assert (tes["stations"]["A"].eta, tes["stations"]["B"].eta, tes["detector"].eta) == (0.786, 0.762, 0.95)
    assert tes["blind_time"] == 2176e-9 == tes["stations"]["A"].dead_time and tes["reset_time"] is None
    assert tes["stations"]["A"].dark_rate * 1e-6 == pytest.approx(1e-6, rel=1e-6) and tes["wavelength_nm"] == 810.0
    sn = PD.DEVICES["snspd_nist_wsi_2015"]
    a, b = sn["stations"]["A"], sn["stations"]["B"]
    assert (a.eta, b.eta, sn["detector"].eta, sn["detector"].dark_rate) == (0.747, 0.756, 0.91, 0.01)
    assert a.dead_time == b.dead_time == sn["reset_time"] == 40e-9 and sn["wavelength_nm"] == 1550.0
    assert 2 * math.sqrt(2 * math.log(2)) * a.jitter_sigma == pytest.approx(150e-12, rel=1e-12)
    # the background rates that reproduce the published per-window probabilities: 1 424 and 410 per second
    assert (a.dark_rate, b.dark_rate) == pytest.approx((1424.0, 409.73), abs=0.01)
    assert PD.dark_click_probability(a.dark_rate, 625e-12) == pytest.approx(8.9e-7, rel=1e-12)
    assert PD.dark_click_probability(b.dark_rate, 781e-12) == pytest.approx(3.2e-7, rel=1e-12)
    for key in ("tes_vienna_2015", "snspd_nist_wsi_2015"):
        assert str(PD.DEVICES[key]["title"]) and str(PD.DEVICES[key]["values"]) and PD.DEVICES[key]["basis"]


def test_sources_quote_their_papers():
    """The published trial structures, states and settings (Giustina's main text and (S2)–(S6), (S18); Shalm's main
    text, Table I and Table S-II), and their conversion to angles from H."""
    v, n = PD.SOURCES["vienna_2015"], PD.SOURCES["nist_2015"]
    assert (v["repetition_rate"], v["pulse_fwhm"], v["pairs_quoted"], v["visibility"]) == (1e6, 12e-9, 3.5e-3, 0.99)
    assert sum(v["trials_per_pair"].values()) == v["valid_trials"] == 3502784150
    assert v["laser_pulses"] - v["valid_trials"] == 7848298
    assert (n["repetition_rate"], n["pairs_quoted"], n["slots"]) == (79.3e6, 5e-4, 15)
    assert 1.0 / n["trial"] == pytest.approx(99.1e3, rel=1e-3)           # «99,100 trials/s (79.3 MHz/800)»
    assert n["trial"] / n["pulse_period"] == pytest.approx(800, rel=1e-12)
    assert n["pulse_period"] == pytest.approx(12.6e-9, rel=2e-3)          # «the 12.6 ns pulse-to-pulse separation»
    assert sum(sum(c) for c in n["table_s2"].values()) == n["table_1"][5][2] == 177358351
    t = n["table_s2"]
    assert t[(0, 0)][0] + t[(0, 1)][1] + t[(1, 0)][2] + t[(1, 1)][0] == n["table_1"][5][1] == 12127
    assert t[(0, 0)][0] == n["table_1"][5][0] == 6378
    assert [len(x) for x in n["aggregates"].values()] == [1, 3, 5, 7] and all(6 in x for x in n["aggregates"].values())
    assert PD.source_settings("nist_2015") == pytest.approx(tuple(math.radians(90 + x) for x in (4.2, -25.9, -4.2,
                                                                                               25.9)), abs=1e-15)
    assert PD.source_settings("vienna_2015") == pytest.approx(tuple(math.radians(x) for x in (94.4, 62.4, -6.5,
                                                                                             25.5)), abs=1e-15)
    rho = PD.source_state("nist_2015")
    assert np.trace(rho).real == pytest.approx(1.0, abs=1e-15)
    assert rho[0, 0].real / rho[3, 3].real == pytest.approx((0.961 / 0.276) ** 2, rel=1e-12)
    assert PD.source_state("vienna_2015", 1.0) == pytest.approx(Q.dm(Q.eberhard_state(-2.9)), abs=1e-15)


def test_background_of_pulsed_trials():
    """R = −ln(1 − p_w)/w and p = 1 − exp(−R w n): n read pulses multiply the exposure; Shalm's five-pulse trial
    1 − (1 − 8.9e-7)^5; a window three times wider triples R w; refusals."""
    assert PD.pulse_trial_background((8.9e-7, 625e-12), 625e-12, 5) == pytest.approx(1 - (1 - 8.9e-7) ** 5, rel=1e-12)
    assert PD.pulse_trial_background(1424.0, 3 * 625e-12, 1) == pytest.approx(-math.expm1(-1424.0 * 1875e-12),
                                                                              rel=1e-15)
    assert PD.pulse_trial_background(0.0, 1e-6) == 0.0
    for bad in ((1e3, 0.0, 1), (1e3, -1e-9, 1), (1e3, 1e-9, 0), (1e3, 1e-9, 1.5), (-1.0, 1e-9, 1)):
        with pytest.raises(ValueError):
            PD.pulse_trial_background(*bad)
    with pytest.raises(ValueError):
        PD.background_rate(1.0, 1e-9)


def test_blind_trials_of_giustinas_digitizer():
    """«up to 2 176 ns may pass before the next trigger can occur»; «the next two or three trials»: 2 after a trigger
    before 824 ns of a 1 µs trial, 3 after; a uniform trigger time gives 2 with probability 0.824, 3 with 0.176."""
    assert PD.blind_trials(2176e-9, 1e-6, 0.1e-6) == {2: 1.0}
    assert PD.blind_trials(2176e-9, 1e-6, 0.823e-6) == {2: 1.0}
    assert PD.blind_trials(2176e-9, 1e-6, 0.825e-6) == {3: 1.0}
    u = PD.blind_trials(2176e-9, 1e-6)
    assert u[2] == pytest.approx(0.824, abs=1e-12) and u[3] == pytest.approx(0.176, abs=1e-12)
    assert PD.blind_trials(2e-6, 1e-6) == {2: 1.0} and PD.blind_trials(0.0, 1e-6, 0.5e-6) == {0: 1.0}
    with pytest.raises(ValueError):
        PD.blind_trials(2176e-9, 1e-6, 1e-6)


def _trigger_train(n, table, arrival, q_noise, T, rng):
    """Per trial the photon triggers of the two digitizers drawn from the 2 × 2 table at ``arrival`` and independent
    noise triggers (probability q per trial, uniform in time): the candidate trigger times of A and B."""
    k = rng.choice(4, size=n, p=np.asarray(table, float).ravel())
    ta = np.flatnonzero((k == 0) | (k == 1)) * T + arrival
    tb = np.flatnonzero((k == 0) | (k == 2)) * T + arrival
    na = np.flatnonzero(rng.random(n) < q_noise[0])
    nb = np.flatnonzero(rng.random(n) < q_noise[1])
    ta = np.sort(np.concatenate([ta, (na + rng.random(len(na))) * T]))
    tb = np.sort(np.concatenate([tb, (nb + rng.random(len(nb))) * T]))
    return ta, tb


@pytest.mark.parametrize("table,arrival,noise", [
    ([[0.004, 0.006], [0.005, 0.985]], 0.1e-6, (0.0, 0.0)),
    ([[0.004, 0.006], [0.005, 0.985]], 0.9e-6, (0.003, 0.002)),
    ([[0.0, 0.02], [0.0, 0.98]], 0.5e-6, (0.0, 0.0)),
    ([[0.0, 0.0], [0.0, 1.0]], 0.3e-6, (0.01, 0.0))])
def test_invalid_trials_against_the_blind_digitizers_in_time(table, arrival, noise):
    """The Markov chain of the two countdowns against the digitizers simulated in time (``flag_invalid``: each blind
    for 2 176 ns after a trigger, triggers only when armed): the fraction of invalid trials within 5σ (the invalid
    trials come in runs of 2–3: σ from the number of runs). One digitizer: q n̄/(1 + q n̄) exactly."""
    T, tb_, n = 1e-6, 2176e-9, 1_000_000
    ref = PD.invalid_trials(table, tb_, T, arrival, noise)
    ta, tb = _trigger_train(n, table, arrival, noise, T, rng)
    inv = PD.flag_invalid(ta, tb, tb_, T, n)
    runs = int(np.sum(np.diff(inv.astype(np.int8)) == 1)) + int(inv[0])
    assert abs(inv.mean() - ref) < 5 * 3 * math.sqrt(max(runs, 1)) / n
    if noise == (0.0, 0.0) and table[0][0] == 0.0 and table[1][0] == 0.0:
        q = table[0][1]
        m = PD.blind_trials(tb_, T, arrival)
        nbar = sum(k * p for k, p in m.items())
        assert ref == pytest.approx(q * nbar / (1 + q * nbar), rel=1e-12)


def test_arrival_window_share_against_the_time_stream():
    """One detector, picosecond pulses, no background: the share of trials whose detection falls in a window of
    full width w centred on the expected arrival is erf(w/(2√2 σ)) for jitters σ (5σ)."""
    assert PD.arrival_window_share(None, 1e-10) == 1.0 and PD.arrival_window_share(1e-9, 0.0) == 1.0
    assert PD.arrival_window_share(625e-12, 3e-11, 4e-11) == pytest.approx(math.erf(625e-12 / (2 * math.sqrt(2) *
                                                                                                 5e-11)), rel=1e-15)
    with pytest.raises(ValueError):
        PD.arrival_window_share(0.0, 1e-10)
    n = 1_000_000
    P = [[np.array([[1.0, 0.0], [0.0, 0.0]])]]
    sig = 150e-12 * PD.FWHM_TO_SIGMA
    for w in (625e-12 / 3, 625e-12, 100e-12):
        det = PD.Detector(1.0, 0.0, 0.0, sig)
        (ca, cb), _ = PD.pulse_trials(n, 1e-6, 12.6e-9, P, np.zeros(n, int), np.zeros(n, int), det, det, rng, mu=1e-2,
                                      pulses=(3,), windows=(w, None), offset=0.2e-6)
        # the trials with a pair: those where B (no window) clicked; two pairs in one trial (0.5 %) bias the share
        # by at most μ/2 (1 − share)
        share = ca[cb].mean()
        ref = PD.arrival_window_share(w, sig)
        assert cb.sum() > 9000
        assert abs(share - ref) < 5 * math.sqrt(ref * (1 - ref) / cb.sum()) + 0.005 * (1 - ref)


def _pulsed_reference(rho, angles, da, db, mu, n_agg, windows, T, modes=None):
    """The closed form of a pulsed trial (EX2b §2.3): slot_probabilities of one detector per station, η times the
    window's share, the background of the n read windows (or of the trial), n μ pairs (n K modes)."""
    eta, pbg = [], []
    for d, w in zip((da, db), windows):
        eta.append(d.eta * PD.arrival_window_share(w, d.jitter_sigma))
        pbg.append(PD.pulse_trial_background(d.dark_rate, T, 1) if w is None
                   else PD.pulse_trial_background(d.dark_rate, w, n_agg))
    return BS.polariser_tables(rho, angles, eta[0], eta[1], pbg[0], pbg[1], mu * n_agg,
                               "poisson" if modes is None else "thermal", None if modes is None else modes * n_agg)


def _check_tables(clicks, sa, sb, ref, mask=None, slack=0.0):
    ca, cb = clicks
    m0 = np.ones(len(ca), bool) if mask is None else mask
    for x in (0, 1):
        for y in (0, 1):
            m = m0 & (sa == x) & (sb == y)
            f = np.array([[np.mean(ca[m] & cb[m]), np.mean(ca[m] & ~cb[m])], [np.mean(~ca[m] & cb[m]),
                                                                              np.mean(~ca[m] & ~cb[m])]])
            r = ref[x][y]
            assert np.all(np.abs(f - r) < 5 * np.sqrt(r * (1 - r) / m.sum()) + slack * r + 1e-12), (x, y, f, r)


@pytest.mark.parametrize("modes", [None, 2.0])
def test_pulse_trials_against_the_pulsed_trial_probabilities(modes):
    """Boulder-like trials (picosecond pulses every 12.6 ns, 9 pulses emitted, 5 read through windows of 625 and
    781 ps; detectors with jitter and a bright background; μ raised to 0.02 per pulse for statistics; no dead time):
    the outcome frequencies of each setting pair equal the closed form within 5σ, Poisson or 2-mode thermal pairs per
    pulse (5 pulses: 10 modes)."""
    n = 300_000
    rho = Q.dm(np.array([0.961, 0, 0, 0.276], complex) / math.hypot(0.961, 0.276))
    angles = PD.source_settings("nist_2015")
    sig = 150e-12 * PD.FWHM_TO_SIGMA
    da, db = PD.Detector(0.747, 2e5, 0.0, sig), PD.Detector(0.756, 5e4, 0.0, sig)
    pp = [[Q.joint_probabilities(rho, Q.polarizer_projectors(a), Q.polarizer_projectors(b)) for b in angles[2:]]
          for a in angles[:2]]
    sa, sb = rng.integers(0, 2, n), rng.integers(0, 2, n)
    T, tau = 800 / 79.3e6, 1 / 79.3e6
    clicks, _ = PD.pulse_trials(n, T, tau, pp, sa, sb, da, db, rng, mu=0.02, pulses=range(2, 11),
                                aggregate=range(4, 9), windows=(625e-12, 781e-12), pulse_sigma=1e-12,
                                offset=50e-9, delay_a=3e-7, delay_b=1e-7, modes=modes)
    _check_tables(clicks, sa, sb, _pulsed_reference(rho, angles, da, db, 0.02, 5, (625e-12, 781e-12), T, modes))


def test_pulse_trials_with_the_real_reset_time():
    """The same with Shalm's devices as they are (background, 40 ns reset) at μ 7·10⁻⁴: the reset after a detection of
    an earlier pulse (all 15 slots emitted) loses at most 3.2 μ η of the detections, within 5σ of the closed form."""
    n = 400_000
    rho = PD.source_state("nist_2015")
    angles = PD.source_settings("nist_2015")
    st = PD.DEVICES["snspd_nist_wsi_2015"]["stations"]
    pp = [[Q.joint_probabilities(rho, Q.polarizer_projectors(a), Q.polarizer_projectors(b)) for b in angles[2:]]
          for a in angles[:2]]
    sa, sb = rng.integers(0, 2, n), rng.integers(0, 2, n)
    T, tau, mu = 800 / 79.3e6, 1 / 79.3e6, 7e-4
    clicks, _ = PD.pulse_trials(n, T, tau, pp, sa, sb, st["A"], st["B"], rng, mu=mu, pulses=range(15),
                                aggregate=range(4, 9), windows=(625e-12, 781e-12), offset=50e-9)
    _check_tables(clicks, sa, sb, _pulsed_reference(rho, angles, st["A"], st["B"], mu, 5, (625e-12, 781e-12), T),
                  slack=3.2 * mu)


def test_pulse_trials_with_a_blind_digitizer_and_its_invalid_trials():
    """Vienna-like trials (1 µs, 12 ns FWHM pulses, no window, the TES stations with the digitizer blind for
    2 176 ns; μ raised to 0.03 and a background of 2·10⁻³ per trial for statistics): the valid trials' outcome
    frequencies equal the closed form within 5σ (a valid trial is armed throughout), and the fraction of invalid trials
    equals ``invalid_trials`` with the trials' photon table and the background as noise triggers."""
    n = 300_000
    rho = PD.source_state("vienna_2015")
    angles = PD.source_settings("vienna_2015")
    st = PD.DEVICES["tes_vienna_2015"]["stations"]
    da = PD.Detector(st["A"].eta, 2e3, st["A"].dead_time)
    db = PD.Detector(st["B"].eta, 2e3, st["B"].dead_time)
    pp = [[Q.joint_probabilities(rho, Q.polarizer_projectors(a), Q.polarizer_projectors(b)) for b in angles[2:]]
          for a in angles[:2]]
    sa, sb = rng.integers(0, 2, n), rng.integers(0, 2, n)
    T, mu = 1e-6, 0.03
    clicks, (ta, tb) = PD.pulse_trials(n, T, T, pp, sa, sb, da, db, rng, mu=mu, pulse_sigma=12e-9 * PD.FWHM_TO_SIGMA,
                                       offset=0.1e-6, delay_a=2e-7, delay_b=1e-7)
    inv = PD.flag_invalid(ta, tb, 2176e-9, T, n, 2e-7, 1e-7)
    _check_tables(clicks, sa, sb, _pulsed_reference(rho, angles, da, db, mu, 1, (None, None), T), mask=~inv)
    photon = sum(t for row in _pulsed_reference(rho, angles, PD.Detector(da.eta), PD.Detector(db.eta), mu, 1,
                                                (None, None), T) for t in row) / 4
    q = PD.dark_click_probability(2e3, T)
    ref = PD.invalid_trials(photon, 2176e-9, T, 0.1e-6, (q, q))
    runs = int(np.sum(np.diff(inv.astype(np.int8)) == 1))
    assert abs(inv.mean() - ref) < 5 * 3 * math.sqrt(runs) / n


def test_thermal_pair_numbers():
    """K-mode thermal numbers: mean μ, variance μ + μ²/K, generating function (1 + μ(1 − q)/K)^(−K) (5σ); K → ∞ the
    Poisson law; the CW slots of ``pair_slots`` with thermal numbers against ``slot_probabilities`` (5σ)."""
    for mu, K in ((0.3, 1.0), (0.05, 4.0), (2.0, 10.0)):
        x = PD.thermal_numbers(mu, K, 400_000, rng)
        assert abs(x.mean() - mu) < 5 * math.sqrt((mu + mu * mu / K) / len(x))
        assert x.var() == pytest.approx(mu + mu * mu / K, rel=0.03)
        q = 0.4
        ref = float(BS.pair_pgf(q, mu, "thermal", K))
        assert abs(np.mean(q ** x) - ref) < 5 * math.sqrt(np.var(q ** x) / len(x))
    with pytest.raises(ValueError):
        PD.thermal_numbers(0.1, 0.0, 10, rng)
    n, slot, R, K = 300_000, 1e-6, 2e5, 1.5
    state = Q.werner(Q.eberhard_state(-0.6), 0.95)
    angles_a, angles_b = (0.1, 0.9), (-0.3, 0.5)
    da, db = [PD.Detector(0.7, 3e4)], [PD.Detector(0.68, 5e4)]
    pp = [[Q.joint_probabilities(state, Q.polarizer_projectors(a), Q.polarizer_projectors(b)) for b in angles_b]
          for a in angles_a]
    sa, sb = rng.integers(0, 2, n), rng.integers(0, 2, n)
    (ca, cb), _ = PD.pair_slots(n, slot, R, pp, sa, sb, da, db, rng, modes=K)
    ref = BS.polariser_tables(state, angles_a + angles_b, 0.7, 0.68, PD.dark_click_probability(3e4, slot),
                              PD.dark_click_probability(5e4, slot), R * slot, "thermal", K)
    _check_tables((ca[0], cb[0]), sa, sb, ref)
