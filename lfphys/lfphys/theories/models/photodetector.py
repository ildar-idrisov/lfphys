# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Single-photon detectors in time: efficiency, dark counts, dead time, timing jitter, the coincidence window and the
locally defined time slots of a Bell test (EX2 design §4.7). A device model with measured parameters: the values of
real devices are in ``DEVICES``, quoted from their data sheets.

The model of one detector (``Detector``):
* each photon reaching it is detected with probability ``eta`` (independently: a threshold detector does not resolve
  the photon number);
* dark counts form a Poisson process of rate ``dark_rate`` (the SPCM-AQRH data sheet, note 6: "In the dark, the module
  generates random counts that follow a Poisson distribution.");
* after each recorded count the detector is dead for ``dead_time`` (non-paralysable: a photon or dark count arriving
  while dead is lost and does not extend the dead time). For a Poisson input of rate n the observed rate is
  m = n / (1 + n t_d); inverted, n = m / (1 - m t_d), the data sheet's "Correction Factor = 1/(1 - (t_d x C_R))" with
  C_R the output count rate ("The theoretical value, at low count rate", SPCM-AQRH Rev 2023-1, Figure 1);
* each recorded count's time tag carries Gaussian jitter of standard deviation ``jitter_sigma`` (a stated shape: a
  silicon SPAD's response has a slower, non-Gaussian tail that is not modelled).

Two stations:
* a coincidence is a pair of tags with |t_B - t_A - delay| <= w/2 (a window of full width w). Two uncorrelated Poisson
  streams of rates R_A, R_B give accidental coincidences at the rate R_acc = w R_A R_B (Dehlinger and Mitchell 2002:
  N_acc = tau N_A N_B / T for a coincidence window tau); the true coincidences of one pair fall inside the window with
  probability erf(w / (2 sqrt 2 sigma_d)), sigma_d^2 = sigma_A^2 + sigma_B^2 (erf(w / (4 sigma)) for equal jitters);
* a locally defined slot k of length Ts is [t0 + k Ts, t0 + (k + 1) Ts) on the station's own clock; the slot's outcome
  for a detector is whether it recorded at least one tag in it. Slots are independent trials when the dead time and
  the jitter are far below the slot (``slot_coupling`` = (t_d + 5 sigma_j) / Ts << 1); then a slot's outcome
  probabilities are those of ``lfphys.tools.bell_stats.slot_probabilities``.

The time-stream Monte Carlo (``detect``, ``pair_slots``, ``coincidences``, ``slot_clicks``) is the second method
against which every closed form here is tested.

Pulsed trials (EX2b design §2.2–§2.5: the two loophole-free photon tests of 2015):
* the devices: Giustina et al.'s transition-edge sensors (``tes_vienna_2015``) and Shalm et al.'s superconducting
  nanowire detectors (``snspd_nist_wsi_2015``), each with the device alone (``detector``) and the measured system of
  each station (``stations``: the system efficiency, the background as a rate, the dead or reset time, the jitter);
  their sources in ``SOURCES`` (repetition rate, pulse, trial structure, state, settings, the published counts and
  singles from which ``lfphys.tools.bell_stats.pairs_from_singles`` derives the pair probability);
* a background measured as a probability p_w per window w is a Poisson rate R = −ln(1 − p_w)/w; a trial that reads
  n pulses through windows of width w has p = 1 − exp(−R w n) (``pulse_trial_background``);
* a window of full width w centred on a photon's expected arrival keeps erf(w/(2√2 σ)) of its detections, σ² the
  detector's jitter² plus the arrival spread² (``arrival_window_share``);
* a digitizer blind for t_b after each trigger (Giustina's re-arming time) flags every later trial that the blind
  interval overlaps as invalid: n(t) = ⌈(t + t_b)/T⌉ − 1 trials after a trigger at t in a trial of length T
  (``blind_trials``); the stationary fraction of invalid trials of two digitizers with the trials' trigger table
  (``invalid_trials``, a Markov chain of the two countdowns) and its time-stream sampler (``flag_invalid``);
* ``pulse_trials``: a time-stream Monte Carlo of pulsed trials (pairs per pulse Poisson or K-mode thermal, their
  emission times inside the pulse, the flights, each detector's efficiency, background, dead time and jitter, a window
  per aggregated pulse or the whole trial), the second method for the pulsed trial probabilities; ``pair_slots`` with
  K-mode thermal pair numbers per slot.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from lfphys.core.quantum import qubits as Q
from lfphys.codes import coded
from lfphys.i18n import T

ABOUT = {
    "layer": "theories", "kind": "model",
    "title": T("Single-photon detectors in time"),
    "statement": T("A threshold detector with efficiency η, Poisson dark counts, a non-paralysable dead time and "
                   "Gaussian timing jitter; the observed rate m = (ηR + d)/(1 + (ηR + d)t_d), the accidental "
                   "coincidences w·R_A·R_B in a window of full width w, the share erf(w/(4σ)) of true coincidences "
                   "inside it, locally defined time slots; a time-stream Monte Carlo of the counts."),
    "validity": T("a device model with measured parameters (the values of real devices quoted from their data "
                  "sheets); the observed rate is exact for a Poisson input and a non-paralysable dead time; the slots "
                  "are independent trials when (t_d + 5σ)/T_s ≪ 1; accidentals to first order in w·R; a pulsed trial's "
                  "window share holds when the photons' arrival spread is far below the window or there is no window, "
                  "and the background is uniform in time"),
    "basis": [T("Excelitas Technologies, SPCM-AQRH Series data sheet and operating manual, Rev 2023-1: Table 1, "
                "Table 4, Figure 1 (the dead-time correction factor), notes 6–8, 13–14"),
              T("Excelitas Technologies, SPCM-NIR product brief, Rev 2018-09: Table 2"),
              T("Dehlinger and Mitchell, Am. J. Phys. 70, 903 (2002): the accidental coincidences N_acc = τN_AN_B/T"),
              T("Giustina et al., PRL 115, 250401 (2015): locally defined time slots"),
              T("Giustina et al., PRL 115, 250401 (2015) and its supplemental material (arXiv:1511.03190v2, "
                "ancillary file of 2015-12-20): the transition-edge sensors, the pulsed source, the digitizer's blind "
                "time, the counts and singles (S2)–(S6), (S18)"),
              T("Shalm et al., PRL 115, 250402 (2015) and its supplementary material (arXiv:1511.03189v2): the "
                "nanowire detectors, the windows and their background, the trials of 15 pulse slots, Table I, "
                "Table S-II"),
              T("Marsili et al., Nature Photonics 7, 210 (2013): the WSi nanowire detector's dark count rate, "
                "timing jitter and reset time"),
              T("Pulsed trials (EX2b design §2): a window's share erf(w/(2√2σ)) of the detections at the expected "
                "arrival, the background 1 − exp(−R·w·n) of n read pulses, the trials a blind digitizer invalidates, "
                "a time-stream Monte Carlo of pulsed trials with Poisson or K-mode thermal pair numbers")],
    "conflicts": [T("not modelled: afterpulsing (0.5–1 % of the counts of a silicon SPAD module by its data sheet), "
                    "twilight events at the end of the dead time, a count-rate-dependent efficiency and the "
                    "non-Gaussian tail of the timing response; the data sheet's dead-time correction holds «at low "
                    "count rate»: its tabulated linearity factors at 5–25 Mc/s follow the same form to 2.5 % only "
                    "with an effective dead time of 28 ns instead of the nominal 22 ns; the ideal detector of the "
                    "core (η = 1, no dark counts, no dead time, no jitter) is the limit of this model"),
                  T("the TES timing jitter is not given in the sources read (not needed: the Vienna outcome has no "
                    "coincidence window); Alice's MoSi nanowire detector at Boulder is given the WSi detector's jitter "
                    "and reset time (no data sheet of it was read); the TES efficiency «over 95%» and the background "
                    "«less than one count per second» are bounds used as values; the system efficiencies were "
                    "measured in operation (Klyshko's method), so they include the reset losses of the trials; the "
                    "invalid-trial chain lets no trigger occur in a trial whose start is blind (the time-stream "
                    "sampler does: a correction of order the noise-trigger probability times the invalid fraction)")],
}

#: sigma of a Gaussian of full width at half maximum 1: 1 / (2 sqrt(2 ln 2))
FWHM_TO_SIGMA = 1.0 / (2.0 * math.sqrt(2.0 * math.log(2.0)))


@dataclass(frozen=True)
class Detector:
    """One single-photon detector: efficiency (0..1), dark-count rate (s^-1), non-paralysable dead time (s), Gaussian
    jitter of its time tags (standard deviation, s)."""
    eta: float = 1.0
    dark_rate: float = 0.0
    dead_time: float = 0.0
    jitter_sigma: float = 0.0

    def __post_init__(self):
        if not 0.0 <= self.eta <= 1.0:
            raise ValueError(T("detector efficiency η must lie in [0, 1], got {x:.4g}", x=float(self.eta)))
        for name, x in (("dark_rate", self.dark_rate), ("dead_time", self.dead_time),
                        ("jitter_sigma", self.jitter_sigma)):
            if not (math.isfinite(x) and x >= 0.0):
                raise ValueError(T("detector parameter {name} must be finite and non-negative, got {x:.4g}",
                                   name=name, x=float(x)))


IDEAL = Detector()

#: real devices, each value quoted from the data sheet named in ``basis`` (``values``: which number is typical and
#: which a maximum). The timing resolution is given by the data sheet as one number, 350 ps, without naming the width
#: measure; it is read as the full width at half maximum (the measure Excelitas's timing-resolution papers use).
DEVICES = {
    "spcm_aqrh_14_650nm": {
        "detector": Detector(eta=0.65, dark_rate=100.0, dead_time=22e-9, jitter_sigma=350e-12 * FWHM_TO_SIGMA),
        "title": T("Excelitas SPCM-AQRH-14 (silicon SPAD module) at 650 nm"),
        "values": T("photon detection efficiency 65 % typical at 650 nm (minimum 50 %); dark counts at most 100 per "
                    "second (grade -X4); dead time 22 ns typical (Table 1; Table 4 of the same revision: 24 ns); "
                    "timing resolution 350 ps typical at 825 nm, read as FWHM (σ = 149 ps); afterpulsing 0.5 % "
                    "typical, not modelled"),
        "basis": "Excelitas Technologies, SPCM-AQRH Series, Rev 2023-1, Table 1 and Table 4",
        "wavelength_nm": 650.0,
    },
    "spcm_nir_800_13": {
        "detector": Detector(eta=0.68, dark_rate=250.0, dead_time=20e-9, jitter_sigma=350e-12 * FWHM_TO_SIGMA),
        "title": T("Excelitas SPCM-NIR (SPCM-800-13, silicon SPAD module) at 800 nm"),
        "values": T("photon detection efficiency 68 % typical at 800 nm (minimum 62 %); dark counts at most 250 per "
                    "second (grade W3); dead time 20 ns typical (at most 40 ns); timing resolution 350 ps typical at "
                    "825 nm, read as FWHM (σ = 149 ps); afterpulsing 1.0 % typical, not modelled"),
        "basis": "Excelitas Technologies, SPCM-NIR product brief, Rev 2018-09, Table 2",
        "wavelength_nm": 800.0,
    },
}


def background_rate(p_window: float, window: float) -> float:
    """R = −ln(1 − p_w)/w: the Poisson rate of a background measured as the probability p_w of at least one count in
    a window of width w (s)."""
    if not 0.0 <= p_window < 1.0:
        raise ValueError(T("a background probability per window must lie in [0, 1), got {x:.4g}", x=float(p_window)))
    if not (math.isfinite(window) and window > 0.0):
        raise coded(ValueError(T("a window must be finite and longer than 0, got {w:.4g} s", w=float(window))),
                    "detector.bad_window")
    return -math.log1p(-p_window) / window


# the two loophole-free photon tests of 2015 (EX2b design §2.2): the device alone, and each station's measured system
_TES_DEAD = 2176e-9          # Giustina's supplement §VI: «up to 2 176 ns may pass before the next trigger can occur»
_SNSPD_RESET = 40e-9         # Marsili et al. 2013: «reset time of 40 ns» (the WSi detector)
_SNSPD_SIGMA = 150e-12 * FWHM_TO_SIGMA   # Marsili et al. 2013: «timing jitter of ≈ 150 ps FWHM»
_BG_NIST = {"A": (8.9e-7, 625e-12), "B": (3.2e-7, 781e-12)}   # Shalm et al.: per window, «approximately» 625/781 ps
_BG_VIENNA = {"A": (1e-6, 1e-6), "B": (1e-6, 1e-6)}           # «less than one count per second»: ≤ 1e-6 per 1 µs

DEVICES["tes_vienna_2015"] = {
    "detector": Detector(eta=0.95, dark_rate=1.0, dead_time=_TES_DEAD, jitter_sigma=0.0),
    "stations": {"A": Detector(eta=0.786, dark_rate=background_rate(*_BG_VIENNA["A"]), dead_time=_TES_DEAD),
                 "B": Detector(eta=0.762, dark_rate=background_rate(*_BG_VIENNA["B"]), dead_time=_TES_DEAD)},
    "title": T("Transition-edge sensors of the Vienna loophole-free test (Giustina et al. 2015) at 810 nm"),
    "values": T("detection efficiency over 95 % expected at 805 nm including the coupling from the fiber (a lower "
                "bound, used as the value); system heralding efficiencies 78.6 % (Alice) and 76.2 % (Bob), two-fold "
                "coincidences over singles not corrected for any losses; background with the laser blocked below one "
                "count per second (an upper bound, used as the value: 1·10⁻⁶ per 1 µs trial); the digitizer re-arms in "
                "up to 2 176 ns after a trigger and is blind meanwhile (used as the dead time), so the next two or "
                "three trials are invalid; the pulse rises in about 100 ns and relaxes in about 2 µs; intrinsically "
                "free of dark counts; the timing jitter is not given (not needed: no coincidence window)"),
    "basis": "Giustina et al., PRL 115, 250401 (2015) and supplemental material §§I, IV, VI (arXiv:1511.03190v2); "
             "Giustina et al., Nature 497, 227 (2013)",
    "wavelength_nm": 810.0,
    "blind_time": _TES_DEAD,
    "reset_time": None,
    "background_per_window": _BG_VIENNA,
}
DEVICES["snspd_nist_wsi_2015"] = {
    "detector": Detector(eta=0.91, dark_rate=0.01, dead_time=_SNSPD_RESET, jitter_sigma=_SNSPD_SIGMA),
    "stations": {s: Detector(eta=e, dark_rate=background_rate(*_BG_NIST[s]), dead_time=_SNSPD_RESET,
                             jitter_sigma=_SNSPD_SIGMA) for s, e in (("A", 0.747), ("B", 0.756))},
    "title": T("Superconducting nanowire detectors of the Boulder loophole-free test (Shalm et al. 2015) at 1 550 nm"),
    "values": T("detection efficiency 91 ± 2 % each; system detection efficiencies 74.7 ± 0.3 % (Alice) and "
                "75.6 ± 0.3 % (Bob), measured by Klyshko's method; background probability per window 8.9·10⁻⁷ at "
                "Alice (window about 625 ps) and 3.2·10⁻⁷ at Bob (about 781 ps): rates 1 424 and 410 per second; the "
                "WSi detector's device dark count rate about 0.01 per second shielded, the system's about 1 000 per "
                "second from room-temperature blackbody radiation; timing jitter about 150 ps FWHM (σ = 63.7 ps); "
                "reset time 40 ns; Alice's MoSi detector given the WSi values"),
    "basis": "Shalm et al., PRL 115, 250402 (2015) and supplementary material §II (arXiv:1511.03189v2); Marsili et "
             "al., Nature Photonics 7, 210 (2013)",
    "wavelength_nm": 1550.0,
    "blind_time": None,
    "reset_time": _SNSPD_RESET,
    "background_per_window": _BG_NIST,
}

#: the pulsed sources and trials of the two loophole-free photon tests (EX2b design §2.2), each value quoted from the
#: texts in ``basis``; the pair probability is quoted (``pairs_quoted``) and derived from the published singles by
#: ``lfphys.tools.bell_stats.pairs_from_singles`` (the singles are here; the derived value is not typed in). Settings in
#: degrees as published (``settings_from``: the polariser angle is measured from H or from V); ``settings_rad`` gives
#: them from H, the convention of ``qubits.polarizer_projectors``, in the order (a1, a2, b1, b2) of J's terms.
SOURCES = {
    "vienna_2015": {
        "title": T("Vienna 2015 (Giustina et al.): a 405 nm diode laser pulsed at 1 MHz with 12 ns pulses, pairs at "
                   "810 nm, one trial per pulse"),
        "device": "tes_vienna_2015",
        "repetition_rate": 1e6, "pulse_fwhm": 12e-9, "pump_nm": 405.0, "pair_nm": 810.0,
        "trial": 1e-6, "pulse_period": 1e-6, "slots": 1, "aggregates": {1: (0,)},
        "pairs_quoted": 3500.0 / 1e6, "pairs_per": "trial",
        "state": ("eberhard", -2.9), "settings_deg": (94.4, 62.4, -6.5, 25.5), "settings_from": "H",
        "visibility": 0.99, "windows": None,
        # (S18): the probability of «+» at each station given the setting pair (i, j) of (a_i, b_j)
        "singles": {"A": {(0, 0): 2.45328e-4, (0, 1): 2.45308e-4, (1, 0): 6.66077e-4, (1, 1): 6.67851e-4},
                    "B": {(0, 0): 2.48563e-4, (1, 0): 2.47842e-4, (0, 1): 5.40936e-4, (1, 1): 5.39428e-4}},
        # (S2)–(S6): N_ij, then N++(a1 b1), N+0(a1 b2), N0+(a2 b1), N++(a2 b2)
        "trials_per_pair": {(0, 0): 875683790, (0, 1): 875518074, (1, 0): 875882007, (1, 1): 875700279},
        "counts": (141439, 67941, 58742, 8392),
        "laser_pulses": 3510632448, "valid_trials": 3502784150,
        "j_published": 7.27e-6, "eberhard_value": 25456,
        "values": T("a 405 nm pulsed diode laser, pulse length 12 ns FWHM, at 1 MHz; pairs at 810 nm; about 3 500 "
                    "pairs per second in the collection mode (3.5·10⁻³ per trial); the state (|VH⟩ + r|HV⟩)/√(1 + r²) "
                    "with r ≈ −2.9; a1 = 94.4°, a2 = 62.4°, b1 = −6.5°, b2 = 25.5°; visibilities of over 99 % (used as "
                    "V = 0.99 of a Werner admixture, a stated model of the imperfection); 3 510 632 448 laser pulses, "
                    "3 502 784 150 valid trials; J = 7.27·10⁻⁶"),
        "basis": "Giustina et al., PRL 115, 250401 (2015), and supplemental material §§I, VI, VII, VIII, eqs. "
                 "(S2)–(S6), (S18)",
    },
    "nist_2015": {
        "title": T("Boulder 2015 (Shalm et al.): a mode-locked laser at 79.3 MHz, pairs at 1 550 nm, 99 100 trials per "
                   "second of 15 pulse slots, 1, 3, 5 or 7 of them read"),
        "device": "snspd_nist_wsi_2015",
        "repetition_rate": 79.3e6, "pulse_fwhm": None, "pump_nm": 775.0, "pair_nm": 1550.0,
        "trial": 800 / 79.3e6, "pulse_period": 1 / 79.3e6, "slots": 15,
        "aggregates": {1: (6,), 3: (5, 6, 7), 5: (4, 5, 6, 7, 8), 7: (3, 4, 5, 6, 7, 8, 9)},
        "pairs_quoted": 5e-4, "pairs_per": "pulse",
        "state": ("hh_vv", (0.961, 0.276)), "settings_deg": (4.2, -25.9, -4.2, 25.9), "settings_from": "V",
        "visibility": 1.0, "visibility_quoted": (0.999, 0.996), "windows": (625e-12, 781e-12),
        # Table S-II (five pulses): per setting pair (i, j) of (a_i, b_j): N(++), N(+0), N(0+), N(00)
        "table_s2": {(0, 0): (6378, 3289, 3147, 44336240), (0, 1): (6794, 2825, 23230, 44311018),
                     (1, 0): (6486, 21358, 2818, 44302570), (1, 1): (106, 27562, 30000, 44274530)},
        # Table I: aggregate -> (N(++|ab), N_stop, total trials, p-value, adjusted p-value)
        "table_1": {1: (1257, 2376, 175654992, 2.5e-3, 5.9e-3), 3: (3800, 7211, 175744824, 2.4e-6, 2.4e-5),
                    5: (6378, 12127, 177358351, 5.9e-9, 2.3e-7), 7: (8820, 16979, 177797650, 2.0e-7, 9.2e-6)},
        "values": T("a mode-locked Ti:sapphire laser at about 79.3 MHz with picosecond pulses at 775 nm; pairs at "
                    "1 550 nm, ≈ 5·10⁻⁴ per pump pulse; 99 100 trials per second (79.3 MHz/800), the Pockels cells on "
                    "for ≈ 200 ns: 15 pulse slots per trial, of which 1, 3, 5 or 7 around pulse 6 are read; windows of "
                    "about 625 ps (Alice) and 781 ps (Bob) at the expected arrivals; the state 0.961|HH⟩ + 0.276|VV⟩ "
                    "(normalised; the visibility of a maximally entangled state measured 0.999 in H/V and 0.996 in "
                    "D/A, the published state used pure); a = 4.2°, a′ = −25.9°, b = −4.2°, b′ = 25.9° relative to a "
                    "vertical polariser; Table I and Table S-II"),
        "basis": "Shalm et al., PRL 115, 250402 (2015), Table I, and supplementary material Table S-II "
                 "(arXiv:1511.03189v2)",
    },
}


def source_state(key: str, visibility: float | None = None) -> np.ndarray:
    """The density matrix of a published source: its state (Eberhard's (|VH⟩ + r|HV⟩)/√(1 + r²) or
    c_H|HH⟩ + c_V|VV⟩ normalised) as a Werner admixture of visibility V (``SOURCES[key]["visibility"]`` unless given:
    V|ψ⟩⟨ψ| + (1 − V) I/4)."""
    src = SOURCES[key]
    kind, x = src["state"]
    if kind == "eberhard":
        psi = Q.eberhard_state(x)
    else:
        psi = np.array([x[0], 0.0, 0.0, x[1]], complex)
        psi = psi / np.linalg.norm(psi)
    return Q.werner(psi, src["visibility"] if visibility is None else visibility)


def source_settings(key: str) -> tuple:
    """(a1, a2, b1, b2) in rad from H (``qubits.polarizer_projectors``' convention) of a published source; angles
    published from V are turned by 90°."""
    src = SOURCES[key]
    turn = 90.0 if src["settings_from"] == "V" else 0.0
    return tuple(math.radians(x + turn) for x in src["settings_deg"])


# --- closed forms ------------------------------------------------------------------------------------------------
def observed_rate(rate_in, dead_time: float):
    """m = n / (1 + n t_d): the recorded rate of a non-paralysable detector for a Poisson input of rate n (photons
    detected plus dark counts)."""
    n = np.asarray(rate_in, float)
    return n / (1.0 + n * dead_time)


def detector_rate(photon_rate, det: Detector):
    """The recorded rate of ``det`` for a Poisson stream of photons of rate R reaching it: (eta R + d)/(1 + (eta R +
    d) t_d)."""
    return observed_rate(det.eta * np.asarray(photon_rate, float) + det.dark_rate, det.dead_time)


def true_rate(observed, dead_time: float):
    """n = m / (1 - m t_d): the data sheet's dead-time correction (Correction Factor = 1/(1 - t_d C_R)); refused for
    m t_d >= 1."""
    m = np.asarray(observed, float)
    if np.any(m * dead_time >= 1.0):
        raise ValueError(T("an observed rate of {m:.4g} per second cannot come from a dead time of {td:.4g} s "
                           "(m·t_d ≥ 1)", m=float(np.max(m)), td=float(dead_time)))
    return m / (1.0 - m * dead_time)


def live_fraction(observed, dead_time: float):
    """1 - m t_d: the fraction of time a non-paralysable detector of recorded rate m is live (= the probability that a
    Poisson arrival finds it live)."""
    return 1.0 - np.asarray(observed, float) * dead_time


def accidental_rate(w: float, rate_a, rate_b):
    """w R_A R_B: coincidences of two uncorrelated Poisson streams within |t_B - t_A| <= w/2 (Dehlinger and
    Mitchell's N_acc = tau N_A N_B / T)."""
    return w * np.asarray(rate_a, float) * np.asarray(rate_b, float)


def window_share(w: float, sigma_a: float, sigma_b: float | None = None) -> float:
    """The probability that the two tags of one pair (arriving together) fall within |t_B - t_A| <= w/2 when each
    carries Gaussian jitter: erf(w / (2 sqrt 2 sigma_d)), sigma_d = sqrt(sigma_a^2 + sigma_b^2) (erf(w / (4 sigma))
    for equal jitters); 1 without jitter."""
    sb = sigma_a if sigma_b is None else sigma_b
    sd = math.hypot(sigma_a, sb)
    if sd == 0.0:
        return 1.0 if w > 0 else 0.0
    return math.erf(w / (2.0 * math.sqrt(2.0) * sd))


def dark_click_probability(dark_rate: float, window: float) -> float:
    """1 - exp(-d window): the probability of at least one dark count in a window (a slot, or the part of it the
    station reads)."""
    return -math.expm1(-dark_rate * window)


def click_probability(mean_photons, det: Detector, window: float):
    """1 - exp(-(eta n + d window)): at least one count in a window that a Poisson number of photons of mean n reaches
    (threshold detector, dead time and jitter far below the window)."""
    return -np.expm1(-(det.eta * np.asarray(mean_photons, float) + det.dark_rate * window))


def slot_coupling(dead_time: float, jitter_sigma: float, slot: float) -> float:
    """(t_d + 5 sigma_j) / Ts: the part of a slot that the previous slot's last count can reach (a dead detector at
    the slot's start, a tag jittered across the boundary). The slots are independent trials when it is << 1; the
    error of the independent-slot probabilities is at most of the order of this fraction times the click
    probability."""
    return (dead_time + 5.0 * jitter_sigma) / slot


def coincidence_rates(pair_rate: float, port_probs, dets_a, dets_b, w: float) -> dict:
    """Expected rates of a continuous source of pairs (a Poisson process of rate R) seen by two stations with fixed
    settings; ``port_probs[i][j]`` the probability that a pair's photon at A leaves by port i and its partner at B by
    port j (``lfphys.core.quantum.qubits.joint_probabilities`` of the analysers' projectors), detector i of A behind
    port i (``dets_a[i]``), j of B behind port j. Per detector pair (i, j):
    true coincidences in the window R P_ij eta_i eta_j L_i L_j erf(...) (L = live fraction), accidentals w m_i m_j
    (m the recorded singles), to first order in w m and in m t_d. Returns {"singles_a", "singles_b", "true",
    "accidental"} (arrays: rates per second)."""
    P = np.asarray(port_probs, float)
    ra = np.array([detector_rate(pair_rate * P[i].sum(), d) for i, d in enumerate(dets_a)], float)
    rb = np.array([detector_rate(pair_rate * P[:, j].sum(), d) for j, d in enumerate(dets_b)], float)
    true = np.empty(P.shape)
    for i, da in enumerate(dets_a):
        for j, db in enumerate(dets_b):
            true[i, j] = (pair_rate * P[i, j] * da.eta * db.eta * live_fraction(ra[i], da.dead_time)
                          * live_fraction(rb[j], db.dead_time) * window_share(w, da.jitter_sigma, db.jitter_sigma))
    return {"singles_a": ra, "singles_b": rb, "true": true, "accidental": accidental_rate(w, ra[:, None], rb[None, :])}


# --- pulsed trials (EX2b design §2.3) -----------------------------------------------------------------------------
def pulse_trial_background(background, window: float, n_pulses: int = 1) -> float:
    """p = 1 − exp(−R w n): the probability of at least one background count in a trial that reads n pulses, each
    through a window of width w (s; the whole trial for a station without windows, n = 1). ``background``: a rate R
    (s⁻¹), or a measured pair (p_w, w_measured) from which R = −ln(1 − p_w)/w_measured (``background_rate``): a
    background uniform in time scales with the window."""
    if not (math.isfinite(window) and window > 0.0):
        raise coded(ValueError(T("a window must be finite and longer than 0, got {w:.4g} s", w=float(window))),
                    "detector.bad_window")
    if int(n_pulses) != n_pulses or n_pulses < 1:
        raise ValueError(T("a trial reads at least one pulse, got {n:.4g}", n=float(n_pulses)))
    rate = background_rate(*background) if isinstance(background, (tuple, list)) else float(background)
    if not (math.isfinite(rate) and rate >= 0.0):
        raise ValueError(T("detector parameter {name} must be finite and non-negative, got {x:.4g}",
                           name="background", x=float(rate)))
    return -math.expm1(-rate * window * n_pulses)


def arrival_window_share(w, sigma_j: float, sigma_arrival: float = 0.0) -> float:
    """erf(w/(2√2 σ)), σ = √(σ_j² + σ_arrival²): the share of one detector's detections of a photon that fall inside a
    window of full width w centred on its expected arrival, with Gaussian jitter σ_j and a Gaussian spread of the
    arrival itself σ_arrival (the pump pulse's length); 1 for w None (no window) or for σ = 0. (``window_share`` is the
    share of a pair's two tags in a coincidence window, the jitters of both detectors combined.)"""
    if w is None:
        return 1.0
    if not (math.isfinite(w) and w > 0.0):
        raise coded(ValueError(T("a window must be finite and longer than 0, got {w:.4g} s", w=float(w))),
                    "detector.bad_window")
    s = math.hypot(sigma_j, sigma_arrival)
    return 1.0 if s == 0.0 else math.erf(w / (2.0 * math.sqrt(2.0) * s))


def blind_trials(blind_time: float, trial: float, arrival=None) -> dict:
    """{n: probability}: the number of later trials that a digitizer blind for t_b after a trigger at time t of its
    trial (0 ≤ t < T) overlaps, n(t) = ⌈(t + t_b)/T⌉ − 1 (all of them are flagged invalid: Giustina's supplement, «after
    either digitizer triggers, it is not able to record data for the next two or three trials»; t_b = 2 176 ns, T =
    1 µs: 2, or 3 when t > 824 ns). ``arrival`` None: the trigger time uniform in the trial (a noise trigger); then
    with x = t_b/T, n = ⌊x⌋ with probability 1 − (x − ⌊x⌋) and ⌊x⌋ + 1 otherwise (mean x)."""
    if not (math.isfinite(trial) and trial > 0.0) or not (math.isfinite(blind_time) and blind_time >= 0.0):
        raise coded(ValueError(T("the trial must be longer than 0 and the blind time finite and non-negative")),
                    "detector.bad_window", trial=float(trial), blind=float(blind_time))
    if arrival is not None:
        if not 0.0 <= arrival < trial:
            raise ValueError(T("a trigger's time must lie inside its trial [0, {T:.4g}) s, got {t:.4g} s",
                               T=float(trial), t=float(arrival)))
        return {max(math.ceil((arrival + blind_time) / trial) - 1, 0): 1.0}
    x = blind_time / trial
    m = math.floor(x)
    frac = x - m
    return {m: 1.0} if frac == 0.0 else {m: 1.0 - frac, m + 1: frac}


#: the most trials one blind interval may span in ``invalid_trials`` (its Markov chain has (n + 1)² states; Giustina's
#: digitizers: 2 or 3)
MAX_BLIND_TRIALS = 32


def invalid_trials(triggers, blind_time: float, trial: float, arrival=None, noise=(0.0, 0.0)) -> float:
    """The expected (stationary) fraction of trials flagged invalid by two digitizers, each blind for t_b after its
    trigger (``blind_trials``), a trial being invalid when either digitizer is blind in it. ``triggers``: the
    probabilities per trial of the triggers caused by the photons of a trial, as the outcome table of one detector per
    station [[P(++), P(+0)], [P(0+), P(00)]] (``bell_stats.slot_probabilities``), at the time ``arrival`` of the trial
    (None: uniform); a number q: one digitizer (Bob's never triggers). ``noise`` (q_A, q_B): independent triggers on
    noise, uniform in the trial, per armed trial (the supplement: «the digitizer can also trigger on noise»). A Markov
    chain of the two countdowns (the invalid trials still to come): a digitizer blind at a trial's start does not
    trigger in it; a trial with a photon trigger and a noise trigger takes the photon's (both errors of second order in
    the trigger probabilities). A blind time spanning more than ``MAX_BLIND_TRIALS`` trials is refused
    (``detector.blind_exceeds_run``)."""
    t = np.asarray(triggers, float)
    if t.ndim == 0:
        t = np.array([[0.0, float(t)], [0.0, 1.0 - float(t)]])
    if t.shape != (2, 2) or np.any(t < -1e-15) or abs(float(t.sum()) - 1.0) > 1e-9:
        raise ValueError(T("the trigger table must be 2 × 2 probabilities summing to 1"))
    qn = [float(x) for x in noise]
    if any(not 0.0 <= x <= 1.0 for x in qn):
        raise ValueError(T("{name} must lie in [0, 1]", name="noise"))
    n_ph = blind_trials(blind_time, trial, arrival)
    n_no = blind_trials(blind_time, trial, None)
    nmax = max(max(n_ph), max(n_no))
    if nmax > MAX_BLIND_TRIALS:  # the chain's (n + 1)² states and their dense (n + 1)⁴ transition matrix
        raise coded(ValueError(T("a blind time of {tb:.4g} s spans {n:d} trials of {T:.4g} s, more than the {lim:d} "
                                 "that the chain of invalid trials holds", tb=float(blind_time), n=int(nmax),
                                 T=float(trial), lim=MAX_BLIND_TRIALS)), "detector.blind_exceeds_run")
    S = nmax + 1
    M = np.zeros((S * S, S * S))
    pa1, pb1 = float(t[0].sum()), float(t[:, 0].sum())   # a station's photon trigger alone (the other side blind)

    def side_next(c, how):
        """[(next countdown, probability)] of one side: how = None (no trigger), "ph", "no"."""
        if how is None:
            return [(max(c - 1, 0), 1.0)]
        return list((n_ph if how == "ph" else n_no).items())

    def outcomes(armed, photon, q):
        """[(how, probability)] of one side given whether it is armed and its photon trigger occurred."""
        if not armed:
            return [(None, 1.0)]
        if photon:
            return [("ph", 1.0)]
        return [("no", q), (None, 1.0 - q)]

    for ca in range(S):
        for cb in range(S):
            arm_a, arm_b = ca == 0, cb == 0
            if arm_a and arm_b:
                pats = [((True, True), t[0, 0]), ((True, False), t[0, 1]), ((False, True), t[1, 0]),
                        ((False, False), t[1, 1])]
            elif arm_a:
                pats = [((True, False), pa1), ((False, False), 1.0 - pa1)]
            elif arm_b:
                pats = [((False, True), pb1), ((False, False), 1.0 - pb1)]
            else:
                pats = [((False, False), 1.0)]
            for (ph_a, ph_b), w in pats:
                if w == 0.0:
                    continue
                for how_a, wa in outcomes(arm_a, ph_a, qn[0]):
                    for how_b, wb in outcomes(arm_b, ph_b, qn[1]):
                        for na, pa in side_next(ca, how_a):
                            for nb, pb in side_next(cb, how_b):
                                M[ca * S + cb, na * S + nb] += w * wa * wb * pa * pb
    # the stationary distribution: pi (M - I) = 0 with sum pi = 1
    A = np.vstack([(M - np.eye(S * S)).T, np.ones(S * S)])
    rhs = np.zeros(S * S + 1)
    rhs[-1] = 1.0
    pi = np.linalg.lstsq(A, rhs, rcond=None)[0]
    return float(1.0 - pi[0])


def flag_invalid(tags_a, tags_b, blind_time: float, trial: float, n_trials: int, t0_a: float = 0.0,
                 t0_b: float = 0.0) -> np.ndarray:
    """The sampler of ``invalid_trials``: a boolean per trial k = 0 .. n_trials − 1 (trial k of station X is
    [t0_X + k T, t0_X + (k + 1) T) on its clock), True when a blind interval of either digitizer overlaps it. Each
    station's digitizer triggers on the sorted times ``tags_X`` (photons and noise) whenever it is armed: a trigger
    blinds it for t_b (non-paralysable), and a trigger at t invalidates the trials k + 1 .. ⌈(t − t0 + t_b)/T⌉ − 1 after
    its own trial k."""
    diff = np.zeros(n_trials + 1, np.int64)
    for tags, t0 in ((tags_a, t0_a), (tags_b, t0_b)):
        t = np.sort(np.asarray(tags, float))
        t = t[_nonparalysable(t, blind_time)] - t0
        k0 = np.floor(t / trial).astype(np.int64) + 1
        k1 = np.ceil((t + blind_time) / trial).astype(np.int64)  # exclusive end
        k0, k1 = np.clip(k0, 0, n_trials), np.clip(k1, 0, n_trials)
        m = k1 > k0
        np.add.at(diff, k0[m], 1)
        np.add.at(diff, k1[m], -1)
    return np.cumsum(diff[:-1]) > 0


# --- the time stream (Monte Carlo) ------------------------------------------------------------------------------
def poisson_times(rate: float, t0: float, t1: float, rng) -> np.ndarray:
    """Sorted times of a Poisson process of ``rate`` on [t0, t1)."""
    n = rng.poisson(rate * (t1 - t0)) if rate > 0 else 0
    return np.sort(rng.uniform(t0, t1, n))


def _nonparalysable(t: np.ndarray, dead_time: float) -> np.ndarray:
    """Indices of the sorted times ``t`` that a non-paralysable detector records: a count is recorded when it comes at
    least t_d after the last recorded one. A count more than t_d after its predecessor (recorded or not) is always
    recorded, so only the runs of close counts are scanned one by one."""
    keep = np.ones(len(t), bool)
    if dead_time <= 0.0 or len(t) < 2:
        return keep
    close = np.flatnonzero(np.diff(t) < dead_time) + 1  # counts within t_d of their predecessor
    last = -math.inf
    prev_close = -2
    for i in close:
        if i != prev_close + 1:  # a new run: its first count (i - 1) follows a gap >= t_d, so it was recorded
            last = t[i - 1]
        if t[i] - last >= dead_time:
            last = t[i]
        else:
            keep[i] = False
        prev_close = i
    return keep


def detect(arrivals, det: Detector, t0: float, t1: float, rng) -> np.ndarray:
    """The recorded time tags of ``det`` on [t0, t1): each photon arrival (times) detected with probability eta, dark
    counts added as a Poisson process, the non-paralysable dead time applied to the merged stream, then each recorded
    count's tag jittered by N(0, sigma). Sorted."""
    a = np.asarray(arrivals, float)
    a = a[(a >= t0) & (a < t1)]
    hits = a[rng.random(len(a)) < det.eta] if det.eta < 1.0 else a
    t = np.sort(np.concatenate([hits, poisson_times(det.dark_rate, t0, t1, rng)]))
    t = t[_nonparalysable(t, det.dead_time)]
    if det.jitter_sigma > 0.0:
        t = np.sort(t + rng.normal(0.0, det.jitter_sigma, len(t)))
    return t


def coincidences(tags_a, tags_b, w: float, delay: float = 0.0) -> int:
    """The number of tag pairs with |t_B - t_A - delay| <= w/2 (every pair counted)."""
    a = np.asarray(tags_a, float)
    b = np.sort(np.asarray(tags_b, float))
    hi = np.searchsorted(b, a + delay + 0.5 * w, side="right")
    lo = np.searchsorted(b, a + delay - 0.5 * w, side="left")
    return int(np.sum(hi - lo))


def slot_clicks(tags, slot: float, n_slots: int, t0: float = 0.0) -> np.ndarray:
    """A boolean per slot k = 0 .. n_slots - 1: at least one tag in [t0 + k Ts, t0 + (k + 1) Ts)."""
    k = np.floor((np.asarray(tags, float) - t0) / slot).astype(np.int64)
    k = k[(k >= 0) & (k < n_slots)]
    out = np.zeros(n_slots, bool)
    out[k] = True
    return out


def pair_slots(n_slots: int, slot: float, pair_rate: float, port_probs, settings_a, settings_b, dets_a, dets_b,
               rng, delay_a: float = 0.0, delay_b: float = 0.0, t0: float = 0.0, modes: float | None = None):
    """A time-stream Monte Carlo of a Bell test with locally defined slots. Pairs are emitted as a Poisson process of
    ``pair_rate`` on [t0, t0 + n_slots Ts) (``modes`` K given: the number of pairs in each slot is K-mode thermal of
    mean R Ts, a negative binomial with generating function (1 + μ(1 − q)/K)^(−K), at uniform times in the slot); a
    pair emitted at t reaches A at t + delay_a and B at t + delay_b, where it meets the setting of the slot containing its arrival (``settings_a[k]``, ``settings_b[k]``: indices); its ports
    (i at A, j at B) are drawn from ``port_probs[sa][sb]`` (a matrix: the joint Born probabilities of the pair's ports
    for that setting pair, e.g. ``qubits.joint_probabilities`` of (Pi, I - Pi) for a polariser). The photons of port i
    at A reach ``dets_a[i]`` (``detect``); a port without a detector (i >= len(dets_a): a polariser's absorbed light)
    loses its photon. Each station's clock starts its slots at t0 + its delay. Returns ((clicks_a, clicks_b), (tags_a,
    tags_b)): per detector a boolean array over the slots (at least one tag in the slot) and its recorded tags."""
    sa_all = np.asarray(settings_a, np.int64)
    sb_all = np.asarray(settings_b, np.int64)
    t_end = t0 + n_slots * slot
    if modes is None:
        te = poisson_times(pair_rate, t0, t_end, rng)
    else:
        counts = thermal_numbers(pair_rate * slot, modes, n_slots, rng)
        te = np.sort(t0 + (np.repeat(np.arange(n_slots), counts) + rng.random(int(counts.sum()))) * slot)
    ta, tb = te + delay_a, te + delay_b
    ka = np.clip(np.floor((ta - t0 - delay_a) / slot).astype(np.int64), 0, n_slots - 1)
    kb = np.clip(np.floor((tb - t0 - delay_b) / slot).astype(np.int64), 0, n_slots - 1)
    ports_a = np.empty(len(te), np.int64)
    ports_b = np.empty(len(te), np.int64)
    sa, sb = sa_all[ka], sb_all[kb]
    for x in np.unique(sa):
        for y in np.unique(sb):
            m = (sa == x) & (sb == y)
            if not m.any():
                continue
            P = np.asarray(port_probs[x][y], float)
            nb = P.shape[1]
            k = rng.choice(P.size, size=int(m.sum()), p=P.ravel() / P.sum())
            ports_a[m], ports_b[m] = k // nb, k % nb
    tags_a = [detect(ta[ports_a == i], d, t0 + delay_a, t_end + delay_a, rng) for i, d in enumerate(dets_a)]
    tags_b = [detect(tb[ports_b == j], d, t0 + delay_b, t_end + delay_b, rng) for j, d in enumerate(dets_b)]
    clicks_a = [slot_clicks(t, slot, n_slots, t0 + delay_a) for t in tags_a]
    clicks_b = [slot_clicks(t, slot, n_slots, t0 + delay_b) for t in tags_b]
    return (clicks_a, clicks_b), (tags_a, tags_b)


def thermal_numbers(mean: float, modes: float, size, rng) -> np.ndarray:
    """K-mode thermal numbers of pairs (the sum of K independent geometric numbers of mean μ/K each): a negative
    binomial with K and p = K/(K + μ), mean μ, generating function (1 + μ(1 − q)/K)^(−K) (K → ∞: Poisson; K = 1: a
    single-mode source's geometric law)."""
    if not (modes > 0.0 and math.isfinite(modes)):
        raise coded(ValueError(T("the number of modes must be finite and larger than 0, got {K:.4g}",
                                 K=float(modes))), "bell_stats.bad_modes")
    if not (math.isfinite(mean) and mean >= 0.0):
        raise ValueError(T("the mean number of pairs per slot must be finite and non-negative"))
    if mean == 0.0:
        return np.zeros(size, np.int64)
    return rng.negative_binomial(modes, modes / (modes + mean), size)


def pulse_trials(n_trials: int, trial: float, pulse_period: float, port_probs, settings_a, settings_b,
                 det_a: Detector, det_b: Detector, rng, *, mu: float, pulses=(0,), aggregate=None,
                 windows=(None, None), pulse_sigma: float = 0.0, offset: float = 0.0, delay_a: float = 0.0,
                 delay_b: float = 0.0, t0: float = 0.0, modes: float | None = None):
    """A time-stream Monte Carlo of pulsed trials (both loophole-free photon tests): trial k of the source is
    [t0 + k T, t0 + (k + 1) T); in it the pump pulses j of ``pulses`` peak at t0 + k T + offset + j τ (τ the pulse
    period); each pulse makes a Poisson number of pairs of mean ``mu`` (``modes`` K: K-mode thermal,
    ``thermal_numbers``), each emitted at the pulse's peak plus a Gaussian spread ``pulse_sigma`` (12 ns FWHM:
    σ = 5.1 ns). A pair's photons reach A at + delay_a and B at + delay_b and meet the trial's settings
    (``settings_a[k]``, ``settings_b[k]``), their ports drawn from ``port_probs[sa][sb]`` (2 × 2: the transmitted port 0
    and the absorbed port 1 of a polariser); each station has one detector behind port 0 (``detect``: efficiency,
    dark or background counts, the non-paralysable dead time, jitter). Each station counts trial k on its own clock,
    [t0 + delay + k T, t0 + delay + (k + 1) T): its outcome is «+» when a tag falls within ±w/2 of the expected arrival
    of one of the ``aggregate`` pulses (default: all of ``pulses``), w = ``windows[X]``, or anywhere in the trial for
    w None. Returns ((clicks_a, clicks_b), (tags_a, tags_b)): a boolean per trial and the recorded tags.

    For a window much wider than the pulse's spread (picosecond pulses) or without a window, the outcome probabilities
    of a trial are ``bell_stats.slot_probabilities`` of one detector per station with η·``arrival_window_share``, the
    background ``pulse_trial_background`` and n μ pairs (n aggregated pulses; thermal: n K modes), up to the losses
    to the dead time of the detections of earlier pulses."""
    sa_all = np.asarray(settings_a, np.int64)
    sb_all = np.asarray(settings_b, np.int64)
    pulses = np.asarray(pulses, float)
    agg = pulses if aggregate is None else np.asarray(aggregate, float)
    n_cells = n_trials * len(pulses)
    if modes is None:
        counts = rng.poisson(mu, n_cells) if mu > 0 else np.zeros(n_cells, np.int64)
    else:
        counts = thermal_numbers(mu, modes, n_cells, rng)
    cell = np.repeat(np.arange(n_cells), counts)
    k = cell // len(pulses)
    te = t0 + k * trial + offset + pulses[cell % len(pulses)] * pulse_period
    if pulse_sigma > 0.0:
        te = te + rng.normal(0.0, pulse_sigma, len(te))
    sa, sb = sa_all[k], sb_all[k]
    ports_a = np.empty(len(te), np.int64)
    ports_b = np.empty(len(te), np.int64)
    for x in np.unique(sa):
        for y in np.unique(sb):
            m = (sa == x) & (sb == y)
            if not m.any():
                continue
            P = np.asarray(port_probs[x][y], float)
            nb = P.shape[1]
            kk = rng.choice(P.size, size=int(m.sum()), p=P.ravel() / P.sum())
            ports_a[m], ports_b[m] = kk // nb, kk % nb
    t_end = t0 + n_trials * trial
    out_clicks, out_tags = [], []
    for det, ports, delay, w in ((det_a, ports_a, delay_a, windows[0]), (det_b, ports_b, delay_b, windows[1])):
        tags = detect(te[ports == 0] + delay, det, t0 + delay, t_end + delay, rng)
        if w is None:
            clicks = slot_clicks(tags, trial, n_trials, t0 + delay)
        else:
            kt = np.floor((tags - t0 - delay) / trial).astype(np.int64)
            u = tags - t0 - delay - kt * trial - offset
            hit = np.zeros(len(tags), bool)
            for j in agg:
                hit |= np.abs(u - j * pulse_period) <= 0.5 * w
            clicks = np.zeros(n_trials, bool)
            kt = kt[hit]
            clicks[kt[(kt >= 0) & (kt < n_trials)]] = True
        out_clicks.append(clicks)
        out_tags.append(tags)
    return (out_clicks[0], out_clicks[1]), (out_tags[0], out_tags[1])
