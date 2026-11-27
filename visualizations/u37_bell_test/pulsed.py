# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""u37's part 5, «A loophole-free test» (EX2b design ``lfphys/sources/explore_EX2b_2026-11-27_design.md`` §2.6, §3):
the counting of pulsed trials (``engine/experiment.py Pulsed``) in the world, its checks, frames and header.

The two published set-ups of 2015 as they were: Vienna (Giustina et al.: transition-edge sensors, a 405 nm laser pulsed
at 1 MHz, one trial per pulse, Eberhard's state r = −2.9, visibility 0.99 as quoted) and Boulder (Shalm et al.:
superconducting nanowire detectors, 79.3 MHz, 99 125 trials per second of 15 pulse slots, 1, 3, 5 or 7 of them read,
windows of 625 and 781 ps), every value from ``photodetector.DEVICES`` and ``SOURCES``; the pair probabilities derived
from the published singles (``bell_stats.pairs_from_singles``); the trials' outcome tables from
``bell_stats.source_trial`` (Gisin and Gisin's local model from ``bell_stats.gisin_slot_table``). The analysis stops at
the published N_χ (Shalm's Table I; Giustina's evaluated block), fixed before the run; the p-values from the counts so
far (``tools.bell_pvalues``): Shalm's binomial martingale bound (the bench's), Giustina's Hoeffding bound as published
(with the design's caveat, a hypothesis under review), the i.i.d. z and its normal p (named so). They are sent as
base-10 logarithms (``log10`` measurables, EX2b §7 F3-2): at Vienna with V = 0.99 the binomial p is near 10⁻¹⁴⁹."""

from __future__ import annotations

import functools
import math

import numpy as np
from scipy import optimize
from scipy import stats as sps

from lfphys.i18n import T
from lfphys.theories.models import photodetector as PD
from lfphys.tools import bell_pvalues as BP
from lfphys.tools import bell_stats as BS

from .engine.experiment import HOEFFDING_FAIL, PULSE_OFFSET, SPCM, TES, Pulsed, pulsed_noise_triggers

LN10 = math.log(10.0)
ZTOL = 5.0
WINDOWS = ("published", "x3", "third", "spacing")
G_PSET = T("The loophole-free set-up: the devices, the source and the published values")
G_PSAMP = T("Pulsed trials: the counts drawn from the engine's trial probabilities, against them (the bookkeeping, not "
            "the physics)")
G_PTIME = T("Pulsed trials: the trials simulated in time ↔ the engine's trial probabilities")
G_PSTAT = T("The test: J and its p-values")
#: Giustina et al., main text: «the probability of observing our measured J-value does not exceed a p-value of
#: 3.74 × 10−31»
VIENNA_P = 3.74e-31
NAMES = {"vienna": T("Vienna 2015 (Giustina et al.)"), "nist": T("Boulder 2015 (Shalm et al.)")}
WINDOW_TEXT = {"published": T("the published window"), "x3": T("three times the published window"),
               "third": T("a third of the published window"), "spacing": T("the pulse spacing as the window")}


def window_refusal(setup: str, detector: str, window: str):
    """(text, hint) when a window cannot be had at a set-up, else None."""
    if setup != "vienna" or window == "published":
        return None
    if window == "x3":
        return (T("Vienna's published analysis counts a detection anywhere in its 1 µs trial: a window three times "
                  "wider would be longer than the trial"), T("choose the published window or a third of it"))
    if window == "spacing":
        return (T("At Vienna the pulse spacing is the whole 1 µs trial: that is the published window itself"),
                T("choose the published window"))
    if detector == "published":
        return (T("The transition-edge sensors' timing jitter is not given in the sources read: a window narrower "
                  "than the trial cannot be computed for them"),
                T("choose the published window, or the SPCM-NIR, whose jitter its data sheet gives"))
    return None


@functools.lru_cache(maxsize=None)
def visibility_for_measured_j() -> float:
    """The visibility V of the Werner admixture at which the engine's Vienna set-up gives the measured J =
    7.2681·10⁻⁶ (the paper's counts): shown, never used (EX2b §12 item 1; the bench keeps the quoted 0.99)."""
    src = PD.SOURCES["vienna_2015"]
    c, n = src["counts"], src["trials_per_pair"]
    j_meas = c[0] / n[(0, 0)] - c[1] / n[(0, 1)] - c[2] / n[(1, 0)] - c[3] / n[(1, 1)]
    return float(optimize.brentq(lambda v: BS.source_trial("vienna_2015", visibility=v)["J"] - j_meas, 0.95, 0.999,
                                 xtol=1e-9))


@functools.lru_cache(maxsize=None)
def thermal_j(setup: str, n_pulses: int) -> float:
    """J per trial of the published set-up with a single-mode (thermal, K = 1) pair source in place of the Poisson
    law: the bracket of the pair-number statistics (EX2b §2.2)."""
    key = "vienna_2015" if setup == "vienna" else "nist_2015"
    return float(BS.source_trial(key, n_pulses, pairs="thermal", modes=1.0)["J"])


def log10_iid_p(z) -> float | None:
    return None if z is None else float(sps.norm.logsf(z) / LN10) + 0.0  # (no «−0»)


class PulsedMixin:
    """The pulsed counting's part of ``viz.Simulation`` (its ``self.PS`` is ``experiment.pulsed_setup``'s dict)."""

    def _pulsed_init(self, seed, key):
        P = self.params
        S = self.PS
        self.counter = Pulsed(S, self.rng, (seed, key))
        # twenty frames to the expected stop (Shalm's ≈ 1 770 s, Vienna's ≈ 3 450 s): the step's clock is fps = 1 at
        # the world's default speed (RULES §10, «The screen's time scale»)
        self.t_expect = S["stop"] / (S["p_chi"] * S["rate"] * (1.0 - S["f_invalid"]))
        self.default_speed = self.t_expect / 20.0
        self._pf = 0
        self._phist: list = []
        self.said = set()
        self._pulsed_setup_checks()
        self._pulsed_stat_checks()

    # --- the p-values of the counts so far ---------------------------------------------------------------------
    def _pulsed_stats(self) -> dict:
        S, c = self.PS, self.counter
        tabs = c.tables()
        n_valid = c.n_valid
        n_s, n_chi = BP.contributing(tabs)
        out = {"n_s": n_s, "n_chi": n_chi, "n_valid": n_valid}
        per = [int(np.sum(tabs[i][j])) for i in (0, 1) for j in (0, 1)]
        out["per_pair"] = per
        if min(per) > 0:
            J, se = BS.j_estimate(tabs)
        else:
            J, se = None, None
        out["J"], out["se"] = J, se
        z = BP.iid_z(tabs) if min(per) > 0 else None
        out["z"] = z
        out["lp_iid"] = log10_iid_p(z)
        out["lp_binom"] = BP.binomial_martingale_log10p(n_s, n_chi, 0.0) if n_chi else 0.0
        out["lp_binom_eps"] = BP.binomial_martingale_log10p(n_s, n_chi, S["eps"]) if n_chi else 0.0
        qf, streak = HOEFFDING_FAIL.get(S["setup"], (0.0, None))
        if n_chi:
            h = BP.hoeffding_ch_p(tabs, n_valid, S["eps"], qf, streak)
            out["hoeff"] = h
            out["lp_hoeff"] = -2.0 * h["c"] ** 2 / h["r"] ** 2 / LN10 if h["Z"] > 0 else 0.0
        else:
            out["hoeff"], out["lp_hoeff"] = None, 0.0
        out["f"] = n_s / n_chi if n_chi else None
        out["f_se"] = math.sqrt(S["f"] * (1 - S["f"]) / n_chi) if n_chi else None
        return out

    def _published(self) -> dict:
        """The published p-values of this point when it is the published set-up (its state, window and detectors)."""
        S, P = self.PS, self.params
        out = {"lp_binom": None, "lp_binom_eps": None, "lp_hoeff": None}
        if S["state"] != "published" or S["law"] != "quantum" or P["pulsed_window"] != "published" \
                or S["detector"] != "published":
            return out
        if S["setup"] == "nist":
            row = PD.SOURCES["nist_2015"]["table_1"][S["n_pulses"]]
            out["lp_binom"], out["lp_binom_eps"] = math.log10(row[3]), math.log10(row[4])
        else:
            out["lp_hoeff"] = math.log10(VIENNA_P)
        return out

    def _pulsed_meas(self, st: dict) -> dict:
        S, c = self.PS, self.counter
        tabs = c.tables()
        pub = self._published()
        m = {"p_trials": st["n_valid"], "p_invalid": int(c.invalid),
             "t11": st["per_pair"][0], "t12": st["per_pair"][1], "t21": st["per_pair"][2], "t22": st["per_pair"][3],
             "n11pp": int(tabs[0][0][0, 0]), "n12p0": int(tabs[0][1][0, 1]), "n21_0p": int(tabs[1][0][1, 0]),
             "n22pp": int(tabs[1][1][0, 0]),
             "s_a1": int(tabs[0][0][0].sum() + tabs[0][1][0].sum()), "s_a2": int(tabs[1][0][0].sum() + tabs[1][1][0].sum()),
             "s_b1": int(tabs[0][0][:, 0].sum() + tabs[1][0][:, 0].sum()),
             "s_b2": int(tabs[0][1][:, 0].sum() + tabs[1][1][:, 0].sum()),
             "n_chi": st["n_chi"], "n_s": st["n_s"], "f_s": st["f"], "f_s_se": st["f_se"], "f_s_ref": S["f"],
             "j_trial": st["J"], "j_trial_se": st["se"], "j_trial_ref": S["J"], "z_iid": st["z"],
             "lp_iid": st["lp_iid"], "lp_binom": st["lp_binom"], "lp_binom_pub": pub["lp_binom"],
             "lp_binom_eps": st["lp_binom_eps"], "lp_binom_eps_pub": pub["lp_binom_eps"], "lp_hoeff": st["lp_hoeff"],
             "lp_hoeff_pub": pub["lp_hoeff"], "eps": S["eps"], "nchi_stop": S["stop"]}
        return m

    # --- checks ------------------------------------------------------------------------------------------------
    def _pulsed_setup_checks(self):
        """Once per world: the set-up's devices, source, windows and backgrounds, the engine's J and f, the published
        values, the stop and the p-values' methods (the drawer's «Computed for this bench» of part 5)."""
        S, P, g = self.PS, self.params, G_PSET
        src = PD.SOURCES[S["key"]]
        dev = PD.DEVICES[src["device"]]
        if S["detector"] == "spcm":
            self._check("p_devices", T("Detectors: the Excelitas SPCM-NIR in place of the transition-edge sensors"),
                        None, None, "", g,
                        note=T("{values}; each station's system efficiency η_TES × 0.68/0.95: {ea:.4f} (Alice), "
                               "{eb:.4f} (Bob), with the SPCM's dark counts {d:.4g} per second, dead time {td:.4g} ns "
                               "and jitter {j:.4g} ps FWHM; the data sheet covers 810 nm (its Table 2 stops at 900 nm); "
                               "no blind digitizer", values=SPCM["values"], ea=S["stations"][0].eta,
                               eb=S["stations"][1].eta, d=S["stations"][0].dark_rate,
                               td=S["stations"][0].dead_time * 1e9, j=S["stations"][0].jitter_sigma / PD.FWHM_TO_SIGMA
                               * 1e12))
        else:
            self._check("p_devices", T("Detectors: {title}", title=dev["title"]), None, None, "", g,
                        note=T("{values}. Source: {basis}", values=dev["values"], basis=dev["basis"]))
        self._check("p_source", T("Source: {title}", title=src["title"]), None, None, "", g,
                    note=T("{values}. Source: {basis}", values=src["values"], basis=src["basis"]))
        quoted = src["pairs_quoted"]
        derived = BS.pairs_from_singles(S["key"])
        per = T("per trial") if src["pairs_per"] == "trial" else T("per pump pulse")
        self._check("p_mu", T("Pairs {per}: derived from the published singles (used) and quoted", per=per), derived,
                    quoted, "", g, info=True,
                    note=T("derived {d:.4g} by bell_stats.pairs_from_singles with the quoted efficiencies, background "
                           "and state; quoted {q:.4g} (EX2b §2.2: with the quoted value the engine contradicts the "
                           "published singles); this trial reads {n:d} pulse(s): μ = {mu:.4g} pairs per trial; a "
                           "Poisson number of pairs (independent pairs of a many-mode source); a single-mode (thermal) "
                           "source would give J = {jt:.4g} at the published set-up", d=derived, q=quoted,
                           n=S["n_pulses"], mu=S["mu"], jt=thermal_j(S["setup"], S["n_pulses"])))
        state_txt = (T("the published state") if S["state"] == "published" else
                     T("|Φ+⟩ at the angles that maximise J for these devices (bell_stats.best_j)"))
        if S["law"] == "gg":
            state_txt = T("Gisin and Gisin's local model at the published settings (modified physics)")
        a = S["settings_deg"]
        self._check("p_state", T("State and settings: {what}", what=state_txt), None, None, "", g,
                    note=T("polariser angles from H: a₁ = {a1:.4g}°, a₂ = {a2:.4g}°, b₁ = {b1:.4g}°, b₂ = {b2:.4g}° (J = "
                           "p₊₊(a₁b₁) − p₊₀(a₁b₂) − p₀₊(a₂b₁) − p₊₊(a₂b₂)); Boulder's published angles are given from V, "
                           "here turned by 90°", a1=a[0], a2=a[1], b1=a[2], b2=a[3]))
        if S["setup"] == "vienna":
            self._check("p_vis", T("Visibility of Vienna's source: the quoted «over 99 %», used as V = 0.99"),
                        src["visibility"], None, "", g, info=True,
                        note=T("a Werner admixture (a stated model of the imperfection); the measured J = 7.27·10⁻⁶ "
                               "would follow at V = {v:.4f} in this model (computed here, not used: a fitted V would be a "
                               "value of this model, not of the paper)", v=visibility_for_measured_j()))
        else:
            self._check("p_vis", T("Visibility of Boulder's source: the published state used pure"), 1.0, None, "", g,
                        info=True, note=T("the paper measured the visibility of a maximally entangled state at 0.999 "
                                          "(H/V) and 0.996 (D/A)"))
        wtxt = WINDOW_TEXT[P["pulsed_window"]]
        if S["windows"] is None:
            wnote = T("no window: a detection anywhere in the 1 µs trial counts (the published analysis)")
        else:
            keep = [e / d.eta for e, d in zip(S["eta"], S["stations"])]
            wnote = T("{wa:.4g} ps (Alice) and {wb:.4g} ps (Bob) at the expected arrivals; the jitter keeps {ka:.4f} and "
                      "{kb:.4f} of the detections (erf(w/(2√2σ)), photodetector.arrival_window_share)",
                      wa=S["windows"][0] * 1e12, wb=S["windows"][1] * 1e12, ka=keep[0], kb=keep[1])
        self._check("p_window", T("Window: {w}", w=wtxt), None, None, "", g, note=wnote)
        self._check("p_eta", T("System efficiency with the window's share: Alice"), S["eta"][0], None, "", g,
                    note=T("Bob {eb:.4f}; without background the threshold of J tends to 2/3 (Eberhard); Shalm et al.: "
                           "«These background counts in our system raise the efficiency needed to violate a Bell "
                           "inequality from 2/3 to 72.5 %.»", eb=S["eta"][1]))
        self._check("p_bg", T("Background per trial: Alice"), S["p_bg"][0], None, "", g,
                    note=T("Bob {pb:.4g}; 1 − exp(−R·w·n) over the read pulses' windows (photodetector."
                           "pulse_trial_background)", pb=S["p_bg"][1]))
        # the engine's J and f of this set-up and the published values
        pubJ = None
        if S["setup"] == "vienna":
            pubJ = PD.SOURCES["vienna_2015"]["j_published"]
            pnote = T("published: J = 7.27·10⁻⁶, f = N_S/N_χ = {f:.4f} (141 439 of 276 514), p ≤ 3.74·10⁻³¹ by the "
                      "Hoeffding bound", f=141439 / 276514)
        else:
            t2 = PD.SOURCES["nist_2015"]["table_s2"]
            row = PD.SOURCES["nist_2015"]["table_1"][S["n_pulses"]]
            jt = t2[(0, 0)][0] / sum(t2[(0, 0)]) - t2[(0, 1)][1] / sum(t2[(0, 1)]) - t2[(1, 0)][2] / sum(t2[(1, 0)]) \
                - t2[(1, 1)][0] / sum(t2[(1, 1)])
            pubJ = jt if S["n_pulses"] == 5 else None
            pnote = T("published ({n:d} pulse(s), Table I): N(++|ab) = {ns:d} of N_χ = {nc:d}, f = {f:.4f}, {tr:d} "
                      "trials, p = {p:.2g}, adjusted p = {pa:.2g}; five pulses (Table S-II): J = {j:.4g}",
                      n=S["n_pulses"], ns=row[0], nc=row[1], f=row[0] / row[1], tr=row[2], p=row[3], pa=row[4], j=jt)
        self._check("p_J", T("J per trial of this set-up (the engine)"), S["J"], pubJ, "", g, info=True,
                    note=T("{pub}; the engine's success fraction f = {f:.4f}, contributing trials {pc:.4g} per trial",
                           pub=pnote, f=S["f"], pc=S["p_chi"]))
        if S["setup"] == "vienna" and S["detector"] == "published":
            self._check("p_invalid", T("Vienna's invalid trials: the digitizers blind after a trigger"),
                        S["f_invalid"], 1 - PD.SOURCES["vienna_2015"]["valid_trials"] /
                        PD.SOURCES["vienna_2015"]["laser_pulses"], "", g, info=True,
                        note=T("photodetector.invalid_trials: blind {tb:.4g} ns after a trigger, the photons' triggers "
                               "from this set-up's table at {off:.2g} µs into the trial (not in the texts read: two "
                               "invalid trials each), noise triggers {q:.3g} per trial taken from the published count "
                               "7 848 298 of 3 510 632 448 (a consistency value, not a prediction); removed before the "
                               "trials are split, as the published analysis did", tb=TES["blind_time"] * 1e9,
                               off=PULSE_OFFSET["vienna"] * 1e6, q=pulsed_noise_triggers()))
        self._check("p_stop", T("The stop: N_χ = {n:d} contributing trials, fixed in advance", n=S["stop"]),
                    float(S["stop"]), None, "", g,
                    note=(T("Shalm et al.'s Table I for {k:d} pulse(s); «Before analyzing the data a stopping criteria, "
                            "Nstop, was chosen.»; expected after about {t:.4g} s of the source", k=S["n_pulses"],
                            t=self.t_expect) if S["setup"] == "nist" else
                          T("the contributing trials of Giustina et al.'s evaluated block; expected after about {t:.4g} "
                            "s of the source", t=self.t_expect)))
        qf, streak = HOEFFDING_FAIL.get(S["setup"], (0.0, None))
        self._check("p_methods", T("The p-values: Shalm's binomial martingale bound is the bench's"), None, None, "", g,
                    note=T("binomial: P(Bin(N_χ, ½ + ε/(1 + ε²)) ≥ N_S) at the N_χ fixed in advance, valid for any local "
                           "model with memory (Bierhorst 2015), with ε = 0 and with the paper's ε = {e:.2g}; Giustina et "
                           "al.'s Hoeffding bound exp(−2c²/r²) as published (ε = {e:.2g}, q_f = {qf:.2g}): it uses the "
                           "realised number of contributing trials, and an exact enumeration of local models with "
                           "memory in this engine's design found it exceeded in samples of 160–320 trials, a hypothesis "
                           "under independent review, not a claim that the paper is wrong; the i.i.d. z and its normal "
                           "p assume independent, identically distributed trials", e=S["eps"], qf=qf))

    def _pulsed_stat_checks(self):
        S, c = self.PS, self.counter
        st = self._pulsed_stats()
        g = G_PSAMP
        n = st["n_valid"]
        if n == 0 or st["J"] is None:
            for cid, lab in (("p_Jz", T("J per trial ↔ the engine")), ("p_fz", T("f = N_S/N_χ ↔ the engine")),
                             ("p_J_bound", T("J and the bound 0"))):
                self._check(cid, lab, None, None, "", G_PSTAT if cid == "p_J_bound" else g,
                            note=T("accumulating"))
        else:
            zJ = (st["J"] - S["J"]) / st["se"] if st["se"] else 0.0
            self._check("p_Jz", T("J per trial ↔ the engine"), st["J"], S["J"], "", g, ok=abs(zJ) < ZTOL,
                        note=T("± {se:.3g} (the multinomial error of each setting pair); z = {z:+.2f}; {n:d} valid "
                               "trials; drawn from the engine's trial tables", se=st["se"], z=zJ, n=n))
            if st["n_chi"]:
                zf = (st["f"] - S["f"]) / st["f_se"] if st["f_se"] else 0.0
                self._check("p_fz", T("f = N_S/N_χ ↔ the engine"), st["f"], S["f"], "", g, ok=abs(zf) < ZTOL,
                            note=T("N_S = {ns:d}, N_χ = {nc:d}; ± {se:.3g}; z = {z:+.2f}", ns=st["n_s"], nc=st["n_chi"],
                                   se=st["f_se"], z=zf))
            # no signalling from the counts: Alice's P(+) at each of her settings against Bob's two settings
            tabs = c.tables()
            for i, x in enumerate(("a₁", "a₂")):
                k1, n1 = int(tabs[i][0][0].sum()), int(tabs[i][0].sum())
                k2, n2 = int(tabs[i][1][0].sum()), int(tabs[i][1].sum())
                d, se = BS.difference(k1, n1, k2, n2)
                z = BS.zscore(d, 0.0, se)
                self._check(f"p_nsA{i}", T("P_A(+ | {x}, b₁) − P_A(+ | {x}, b₂)", x=x), d, 0.0, "", g,
                            ok=abs(z) < ZTOL, note=T("± {se:.3g}; z = {z:+.2f}", se=se, z=z))
            zb = st["J"] / st["se"] if st["se"] else 0.0
            if S["law"] == "gg":
                self._check("p_J_bound", T("A local model keeps J ≤ 0 (with a tolerance of {ztol}σ)", ztol=ZTOL),
                            st["J"], 0.0, "", G_PSTAT, ok=st["J"] < ZTOL * (st["se"] or 0.0),
                            note=T("J/σ = {x:+.2f}", x=zb))
            else:
                self._check("p_J_bound", T("J per trial against the bound 0 of local realism: J/σ"), zb, None, "σ",
                            G_PSTAT, note=T("the engine predicts J = {j:.4g} per trial for this set-up", j=S["J"]))
        self._check("p_binom", T("p-value: Shalm's binomial martingale bound (ε = 0), log₁₀"), st["lp_binom"], None, "",
                    G_PSTAT, note=(T("N_S = {ns:d} of N_χ = {nc:d}: the stop N_χ = {stop:d} chosen in advance is "
                                     "reached: this is the test's p-value", ns=st["n_s"], nc=st["n_chi"], stop=S["stop"])
                                   if c.stopped else
                                   T("N_S = {ns:d} of N_χ = {nc:d}: before the stop N_χ = {stop:d} this is not the "
                                     "test's p-value (a p read where it looks smallest is not valid)", ns=st["n_s"],
                                     nc=st["n_chi"], stop=S["stop"])))
        h = st["hoeff"]
        if h is not None:
            self._check("p_hoeff", T("p-value: Giustina et al.'s Hoeffding bound as published, log₁₀"), st["lp_hoeff"],
                        None, "", G_PSTAT,
                        note=T("Z = {Z:.4g}, M = {M:d}, r = {r:.10g}, c = {cc:.4g}: exp(−2c²/r²); M is the realised "
                               "number of contributing trials (see «The p-values»)", Z=h["Z"], M=h["M"], r=h["r"],
                               cc=h["c"]))
        if st["lp_iid"] is not None:
            self._check("p_iid", T("The i.i.d. z-score of J and its normal p, log₁₀ (assumes independent trials)"),
                        st["lp_iid"], None, "", G_PSTAT,
                        note=T("z = {z:.4g}; the normal approximation of independent, identically distributed trials",
                               z=st["z"]))
        self._pulsed_timed_check()

    def _pulsed_timed_check(self):
        """The independent check (as part 4's): the valid trials simulated in time (``Pulsed._in_time``) against the
        engine's tables, Pearson's χ² over the outcome classes expected at least 5 times (the rarer ones of each
        setting pair pooled), and Klyshko's heralding C/S per side against the engine's (STATUS V53 (aj))."""
        c = self.counter
        lab = T("The trials simulated in time ↔ the engine's trial tables: χ² of the outcomes")
        if c.timed_n < Pulsed.N_TIME // 2:
            self._check("p_timed", lab, None, None, "", G_PTIME,
                        note=T("accumulating: at least {n:d} trials simulated in time are needed", n=Pulsed.N_TIME // 2))
            return
        o_bins, e_bins = [], []
        for k in range(4):
            ob, ex = c.timed[4 * k:4 * k + 4].astype(float), c.timed_exp[4 * k:4 * k + 4]
            big = ex >= 5.0
            o_bins += ob[big].tolist()
            e_bins += ex[big].tolist()
            if ex[~big].sum() >= 5.0:
                o_bins.append(float(ob[~big].sum()))
                e_bins.append(float(ex[~big].sum()))
        o, e = np.array(o_bins), np.array(e_bins)
        x2 = float(np.sum((o - e) ** 2 / e))
        dof = max(1, len(o) - 4)
        p = float(sps.chi2.sf(x2, dof))
        self._check("p_timed", lab, x2, float(dof), "", G_PTIME, ok=p > 1e-6,
                    note=T("{n:d} valid trials simulated in time (photodetector.pulse_trials: the pump pulses, Poisson "
                           "pairs, the polarisers, each detector's efficiency, background, dead time and jitter, the "
                           "windows{inv}) against bell_stats.source_trial; {k:d} outcome classes, {dof:d} degrees of "
                           "freedom, p = {p:.3g}; reference: χ² ≈ the degrees of freedom", n=c.timed_n,
                           inv=T("; Vienna's digitizers flag their invalid trials") if self.PS["f_invalid"] > 0 else "",
                           k=len(o), dof=dof, p=p))
        self._herald_checks(c.herald, G_PTIME, "p_")

    def _herald_checks(self, acc: dict, group, prefix: str):
        """Klyshko's heralding efficiency of each side measured on the trials simulated in time, C/S of the other
        side, against the engine's expectation given those singles (``experiment.herald_add``), with the efficiency
        error it resolves at 5σ (STATUS V53 (aj): a statistic aimed at η, more powerful for it than the χ² of all
        the outcomes)."""
        for side, other in (("A", "B"), ("B", "A")):
            C, Sx, E, V = (float(x) for x in acc[side])
            lab = T("Heralding efficiency of {x}: C/S_{y} simulated in time ↔ the engine", x=side, y=other)
            if Sx < 25 or V <= 0:
                self._check(f"{prefix}herald{side}", lab, None, None, "", group, note=T("accumulating"))
                continue
            h, he = C / Sx, E / Sx
            z = (C - E) / math.sqrt(V)
            res = ZTOL * math.sqrt(V) / E if E > 0 else None
            self._check(f"{prefix}herald{side}", lab, h, he, "", group, ok=abs(z) < ZTOL,
                        note=T("C = {c:d} coincidences of S_{y} = {s:d} singles; z = {z:+.2f}; an error of the "
                               "efficiency η_{x} by {r:.2g} % would be {zt}σ here (bell_stats.heralding_efficiency's "
                               "C/S, not corrected for any loss)", c=int(C), s=int(Sx), y=other, x=side, z=z,
                               r=100 * res if res else float("nan"), zt=ZTOL))

    # --- time and frames ---------------------------------------------------------------------------------------
    def _pulsed_advance(self, t_target):
        got = self.counter.step(t_target)
        self.t = t_target
        if got.get("shown") is not None and len(got["shown"]):
            self._msg({"type": "slots", "t": t_target, "seg": 0}, {"slots": got["shown"]})
        self._pf += 1
        st = self._pulsed_stats()
        self._phist.append((float(st["n_valid"]), float(st["n_chi"]), float(st["lp_binom"]),
                            float(st["lp_iid"]) if st["lp_iid"] is not None else math.nan, float(st["lp_hoeff"])))
        if got.get("stop") is not None:
            self._msg({"type": "event", "kind": "count", "name": "nchi_reached", "t": float(got["stop"]),
                       "text": T("N_χ = {n:d} contributing trials reached, as fixed in advance: the analysis stops; "
                                 "N_S = {ns:d}, the binomial p = 10^{lp:.4g}", n=self.PS["stop"], ns=st["n_s"],
                                 lp=st["lp_binom"])})
        if self._pf in (1, 2, 5, 10, 15) or got.get("stop") is not None:
            self._pulsed_stat_checks()

    def _pulsed_frame(self):
        S, P, c = self.PS, self.params, self.counter
        st = self._pulsed_stats()
        meas = self._pulsed_meas(st)
        cells = []
        tabs = c.tables()
        for i in (0, 1):
            for j in (0, 1):
                ix = {(0, 0): (0, 0), (0, 1): (0, 1), (1, 0): (1, 0), (1, 1): (0, 0)}[(i, j)]  # J's term of the pair
                cells.append({"k": int(tabs[i][j][ix]), "n": st["per_pair"][2 * i + j],
                              "exp": float(S["tables"][i][j][ix])})
        frame = {"settings": {"counting": "pulsed", "setup": S["setup"], "n_pulses": S["n_pulses"],
                              "a": S["settings_deg"][0], "a2": S["settings_deg"][1], "b": S["settings_deg"][2],
                              "b2": S["settings_deg"][3], "windows": S["windows"], "etaA": S["eta"][0],
                              "etaB": S["eta"][1], "stop": S["stop"], "window": P["pulsed_window"]},
                 "pulsed": {"cells": cells, "n_valid": st["n_valid"], "n_chi": st["n_chi"], "n_s": st["n_s"],
                            "J": _r6(st["J"]), "se": _r6(st["se"]), "Jexp": _r6(S["J"]), "stopped": c.stopped,
                            "invalid": int(c.invalid), "lp_binom": _r6(st["lp_binom"]), "lp_iid": _r6(st["lp_iid"]),
                            "lp_hoeff": _r6(st["lp_hoeff"]), "z": _r6(st["z"]), "f": _r6(st["f"]), "fexp": _r6(S["f"])},
                 "meas": {k: _r6(v) for k, v in meas.items()}}
        rs = np.asarray(c.recent_slots, float)
        blobs = {"slots": rs[:, 1:5].astype(np.int8) if len(rs) else np.zeros((0, 4), np.int8),
                 "phist": np.asarray(self._phist, float).ravel() if self._phist else np.zeros(0)}
        return frame, blobs

    def _pulsed_header(self, base: dict) -> tuple:
        S, P = self.PS, self.params
        src = PD.SOURCES[S["key"]]
        pub = self._published()
        base.update({
            "title": T("Bell test: {setup}, pulsed trials", setup=NAMES[S["setup"]]),
            "text": T("A pulsed laser makes pairs in each trial; each station sets its polariser by its own random bit "
                      "per trial and records «+» if its detector clicks within the trial's window, «0» otherwise. J = "
                      "p₊₊(a₁b₁) − p₊₀(a₁b₂) − p₀₊(a₂b₁) − p₊₊(a₂b₂) ≤ 0 for any local model, whatever it detects; the "
                      "analysis stops at a number N_χ of contributing trials fixed in advance, and the p-value is "
                      "computed without assuming independent trials."),
            "counting": "pulsed",
            "device": (T("the Excelitas SPCM-NIR in place of the transition-edge sensors") if S["detector"] == "spcm"
                       else PD.DEVICES[src["device"]]["title"]),
            "pulsed": {"setup": S["setup"], "name": NAMES[S["setup"]], "n_pulses": S["n_pulses"], "stop": S["stop"],
                       "eps": S["eps"], "J": S["J"], "f": S["f"], "p_chi": S["p_chi"], "mu": S["mu"],
                       "eta": list(S["eta"]), "p_bg": list(S["p_bg"]), "trial": S["trial"],
                       "windows": list(S["windows"]) if S["windows"] else None, "window": P["pulsed_window"],
                       "window_text": WINDOW_TEXT[P["pulsed_window"]], "state": S["state"], "law": S["law"],
                       "detector": S["detector"], "lp_pub": pub["lp_binom"] if S["setup"] == "nist" else pub["lp_hoeff"],
                       "pub_kind": "binom" if S["setup"] == "nist" else "hoeff", "t_expect": self.t_expect},
        })
        return base


def _r6(x):
    if isinstance(x, (float, np.floating)) and math.isfinite(x):
        return float(f"{float(x):.6g}")
    return x
