# EX2b: real detectors and pulsed sources in u37, Kerr orbits and radiation reaction in u34, beam shifts in u35, p-values without i.i.d. — design (2026-11-27)

This document supplements the EX2 design `explore_EX2_2026-11-18_design.md` (below «EX2») and, through it, EX1. It
says only what is new for batch **EX2b**: the owner's decisions of 2026-11-20 (approved to start on 2026-11-27), which
are `STATUS.md` V53 (a)–(e): (1) u37 gets the superconducting detectors and the pulsed sources of the two loophole-free
photon tests, so that its bench shows a violation of the CH–Eberhard inequality with real devices and can be done the
wrong way too; (2) the four large capabilities sketched in EX2 §9 and §11 items 28, 31, 32 and 33: **E34K** Kerr orbits
in u34, **E34R** radiation reaction in u34, **E35G** finite beams with the Goos–Hänchen and Imbert–Fedorov shifts in u35,
**E37M** p-values without the i.i.d. assumption in u37. Everything not mentioned here is as in EX2 and as the code keeps
it (`visualizations/RULES.md` §10). This is the design only: it changes no code.

The owner's standard (`AGENTS.md` §1, 2026-11-18): «мы делаем достоверные и точные симуляции. это суть движка и всего
проекта. это не анимация и не упрощения, все должно строго считаться и соответствовать известным законам физики», real
devices and materials «до реальных физических явлений»; Lab work is a narrow bench used in right and wrong ways, nothing
hidden, no grading; every remaining idealisation is stated in the drawer and in STATUS.

**How the numbers were obtained.** Every number marked *computed* was computed for this design by the scripts in
`explore_EX2b_2026-11-27/` (each with its SPDX lines; their outputs beside them as `*.txt`), run in Docker (image
`lfphys-viz`, `LFPHYS_NO_GPU=1`, `--memory=4g`, containers `lf-ex2b-d-*`, the repository mounted read-only at HEAD
3ddc6af, `PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys`), with the engine's own functions where
they exist (named in each script) and the closed forms quoted in the sources otherwise. Every device value and every
quotation was read in a text downloaded for this design (Appendix B: URL, sha256 prefix; no e-mail address or personal
identifier was sent in any request); where a source could not be fetched it is said, and no value is taken from it.
Numbers marked *estimate* are derived from measured parts and say how. Status tags: [useful], [neutral], [weakens],
[error in earlier].

## 0. Decisions in brief

1. **u37 gets a fifth bench part, «A loophole-free test»** (§2): the two published set-ups as they were — Vienna
   (Giustina et al. 2015: transition-edge sensors, a 405 nm diode laser pulsed at 1 MHz with 12 ns pulses, one trial
   per pulse, the Eberhard state r ≈ −2.9) and Boulder (Shalm et al. 2015: superconducting nanowire detectors, a
   mode-locked laser at 79.3 MHz, trials at 99.1 kHz each holding 15 pump pulses, 1, 3, 5 or 7 of them aggregated,
   windows of 625 and 781 ps). Their device values are quoted (§2.2); the bench reproduces the published violations:
   *computed*, Boulder with five pulses J = 1.58·10⁻⁵ per trial against the measured 1.42·10⁻⁵ and, at the published
   stopping criterion N_χ = 12 127, an expected p of 1.3·10⁻¹⁰ against the published 5.9·10⁻⁹ (the success fraction
   0.5288 against the measured 0.5259, 0.6 σ apart); Vienna J = 1.6·10⁻⁵ against the measured 7.27·10⁻⁶ with the quoted
   «visibilities of over 99%» (the measured J corresponds to V ≈ 0.984 in this model, stated). The same benches done the
   wrong way fail for computed reasons: the Excelitas SPCM-NIR in place of the TES (system efficiency 0.56 < 2/3: J < 0
   for every state), a window three times the published (Boulder: p 0.08, no significant violation) or a third of it
   (the jitter drops the efficiency below the threshold: J < 0), the maximally entangled state at these efficiencies
   (J < 0), the i.i.d. z-score instead of a p-value without i.i.d., and a stopping point chosen after looking. Part 4
   (the CW source and the SPCM-NIR) stays as it is, with its idealisation «none» named (§2.7).
2. **The pair probabilities come from the published data** (§2.3): the papers quote «about 3 500 pairs» per second at
   1 MHz (Vienna) and «≈ 5 × 10⁻⁴» per pulse (Boulder); the published singles imply 2.80·10⁻³ per trial and
   7.06·10⁻⁴ per pulse with the quoted efficiencies (*computed*), and with these the engine reproduces eleven of the
   twelve detection cells of Shalm's Table S-II to within 0.3–10 % (the small ++ cell at a′b′, which J subtracts, is
   46 % high) and the trials needed to reach each N_χ to 1–2 %. The
   quoted values are shown beside the derived ones; the derivation is the drawer's.
3. **p-values without i.i.d. (E37M, §3)**: the engine computes Shalm's binomial martingale bound (Bierhorst; a
   stopping criterion N_χ fixed in advance) as the benches' p-value, and Giustina's Hoeffding bound exactly as
   published (both papers' numbers reproduced to the printed digits, *computed*). Exact enumeration over every local
   model with memory confirms the binomial bound (tight: the supremum reaches 0.9957 of it) and Giustina's bound in
   samples of up to 80 trials, but finds it exceeded (by up to 26 % in 320 trials) when the number of contributing
   trials M is the realised one, as the published formula uses it [weakens] — a finding of this design, a hypothesis
   for the review R3-E; the bench therefore shows the Hoeffding value as «as published» beside the binomial one.
4. **Kerr orbits in u34 (E34K, §4)**: **[error in earlier]** EX2 §11 item 32 called `core.gravity.kerr_orbits` a new
   module; it exists (generic bound Kerr geodesics in Mino time, Schmidt 2002 and Fujita & Hikida 2009, with
   frequencies). E34K adds what u34 needs: a launch in the ring frame (Exploring Black Holes' zero angular momentum
   frame; checked against its Table 19.1 to nine digits, *computed*), the turning points and the classification of
   any equatorial launch, and a chunked orbit stream with events like `orbit_stream` (plunges and escapes included,
   which `KerrOrbit` does not cover). u34 gains a spin and a direction, an Explore «Spinning hole» (70 points) and a
   Lab part «Frame dragging»: the difference of the retrograde and prograde advances gives 16πa (*computed*: 45.18 ±
   0.33 against 45.24 from r₀ ≥ 300 M), the prograde orbit alone mistaken for Schwarzschild's gives 17.98 for 6π.
5. **Radiation reaction in u34 (E34R, §5)**: the adiabatic inspiral of a small body of mass ratio q around a
   Schwarzschild hole: the geodesic's (p, e) drained by the orbit-averaged quadrupole fluxes (Peters and Mathews,
   `theories.approx.peters_mathews`, which exists) through the Jacobian of the exact geodesic constants; it stops at the
   separatrix p = 6 + 2e, after which the body plunges on its last geodesic. Tested against Peters's decay time
   (exact to the printed digits with Newton's energy, *computed*); the leading-order flux is 4–7 % above the test-mass
   3.5PN flux at p = 10–30 M (*computed* from Blanchet's series) — stated in the drawer at every point, the exact
   (Teukolsky) fluxes and the conservative self-force recorded. u34 gains a mass ratio, an Explore «Inspiral» and a Lab
   part «The inspiral» (the period's decrease per turn against p^(−5/2) gives (192π/5) q).
6. **Beam shifts in u35 (E35G, §6)**: a new engine module `core.optics.beam_reflection`: a Gaussian beam reflected
   component by component with each plane wave's own r_s, r_p in its own plane of incidence (vectorial), the centroid
   of the reflected beam; *computed* for N-BK7 at 632.8 nm, it agrees with Artmann's closed form of the Goos–Hänchen
   shift and with Aiello & Woerdman's Imbert–Fedorov formula to 0.28 %, which is the central difference's h² error of
   the check itself; near the critical angle it gives the finite beam's shift where the closed forms diverge (3.0 µm
   for s and 7.3 µm for p at 41.3° with a 100 µm waist). A new Explore «Beam shifts» (96 points) with an imaging
   position-sensitive detector counting photons. The same step adds `materials.internal_transmittance` (V53 (ag)) and
   the curved face's focusing of a finite beam (V53 (ah), its focusing part).
7. **What EX2b closes in STATUS V53** (§11): (a)–(e) as above; (f) Gisin and Gisin's slot table into
   `tools.bell_stats`; (aj) the timed check gets a statistic aimed at η; (ak) the direction rule of `st_loc` for fixed
   settings; (ag); the focusing part of (ah); (p) u34's phone readouts (W34b touches the view anyway). Not closed, by
   their reasons: (h) a real spin read-out, (j) the optimal local model, (l), (m), (n), (q)–(t), (u), (v), (y), (ac),
   (ae), (al), (am).
8. **Sizes** (§8, *estimate*): u34 5.9 → 12.0 MB, u35 11.2 → 12.4 MB (over the 12 MB target by 0.4 MB, accepted with
   its reason, or the pool's shared beam pictures bring it under), u37 9.8 → 10.9 MB.
9. **Plan** (§10): engine steps E37P (pulsed devices), E37M, E34K, E34R, E35G in parallel (disjoint files); a small
   framework step F3 (a select for more than five tabs, a readout given as a logarithm); then W34b, W35b, W37b; then I; then four
   reviews R3-E, R3-F, R3-P, R3-W. About 22 agent-days.
10. **Nothing needs the owner's decision** under «strict real physics» except two choices listed in §12 with my
    recommendation: whether u37's Vienna set-up uses the quoted visibility (recommended) or the value that reproduces
    the measured J, and whether u34's inspiral stays Schwarzschild-only in EX2b (recommended; Kerr inspirals recorded).

---

## 1. What is common

### 1.1 What EX2b reuses, and what EX2 said wrongly

- The framework of EX2 (§5 F1–F12) carries the new screens; F3 (§7) adds three small things.
- Every world keeps its seeding by the set-up's key (`setup_key`, EX2 §4.8 notes of 2026-11-19), so every new atlas
  point is an independent sample.
- **[error in earlier]** EX2 §8's row «the owner's schedule» and §11 item 32 named `core/gravity/kerr_orbits.py` a new
  module: it exists (451 lines, `KerrOrbit`, `constants`, `frequencies`), with `core/gravity/kerr.py` (ISCO, horizons,
  photon orbits, circular E and L), `kerr_geodesics.py` (the geodesic equations in proper time) and
  `theories/approx/peters_mathews.py` (the orbit-averaged fluxes, `coalescence_time`); E34K and E34R build on them.
- Checked, no error: u37's `GIUSTINA` preset lists a = 62.4°, a′ = 94.4°, the reverse of the paper's a₁ = 94.4°,
  a₂ = 62.4°, but `viz.py _j_tables` puts a′ first in J's tables («index 0 = a′»), so the world's J is Giustina's
  (*computed*: with the paper's order the engine gives J = +3.93·10⁻⁵ per trial at the paper's efficiencies and pair
  rate, «about 4 × 10⁻⁵» in the paper; the other order −8.3·10⁻⁴) [neutral].

### 1.2 Recordings

The registry allows four recordings per demonstration; u34 (`story`, `rosette`, `mercury`, `plunge`) and u37 (`story`,
`chsh`, `local_model`, `scan`) are full, u35 (`story`, `tir`, `brewster`, `spr`) too. EX2b adds no recording: each new
phenomenon is on an Explore screen whose points play in the browser, and every Watch story stays true as it is (§2.8,
§4.6, §5.6, §6.6 say why each story needs no new caption).

### 1.3 Lab work

As EX2 §1.4: the bench is the world on a narrow topic; every way a student can take lies inside the computed atlases;
each world lists its ways with their computed outcomes; the drawer's «Computed for this bench» lists the world's own
values; the task sheet is one suggestion that the teacher may change, with variants computed in the atlases.

---

## 2. u37: real superconducting detectors and pulsed sources (E37P, W37b)

### 2.1 Why part 4 cannot show the violation with its real detector, and what the two experiments did

EX2's part 4 counts in locally defined slots of 1 µs of a continuous source with the Excelitas SPCM-NIR (η 0.68,
250 dark counts per second); a dark-click probability of 2.5·10⁻⁴ per slot against 0.01 pairs per slot raises the
efficiency threshold of J from 0.829 to 0.876 (|Φ⁺⟩) and from 0.726 to 0.902 (Eberhard's state), so J < 0 at every
efficiency the silicon detector has (EX2 §4.8; `STATUS.md` V53 (e)). The two loophole-free photon tests avoided this
with detectors that have almost no background and with short trials gated to a pulsed source. Quoted from the
downloaded texts (Appendix B):

- Giustina et al., PRL 115, 250401 (2015), arXiv:1511.03190v2: the source was «pumped with a 405 nm pulsed diode laser
  (pulse length: 12 ns FWHM) at 1 MHz repetition rate»; «We found visibilities of over 99% in both the H/V and diagonal
  bases and system heralding efficiencies of approximately 78.6% in the Alice arm and approximately 76.2% in the Bob
  arm.»; «For the pure state (2), the above mentioned detection efficiencies, and 3 500 down-conversion pairs produced
  per second (see supplemental material), quantum mechanics predicts an optimal J-value of about 4 × 10−5 [42]. That
  the measured value is smaller can be explained mostly by non-unity state visibility and nonzero background.»
- Its supplemental material (the arXiv ancillary file): «Background counts seen by each detector when the laser is
  blocked have been estimated at less than one count per second.»; «we can expect detection efficiencies over 95% for
  these detectors [5, 12], including coupling from the SMF-28 fiber to the detector.»; «The amplified “photon” pulse has
  a height on the order of a few 100 mV with a rising edge of around 100 ns and a relaxation time of around 2 µs.»;
  «After each trigger, the digitizer requires time to re-arm: up to 2 176 ns may pass before the next trigger can occur
  and in this time, the digitizer is blind.»; «after either digitizer triggers, it is not able to record data for the
  next two or three trials. These trials are flagged as invalid and are not considered.»; «We assign a timestamp to
  each TES signal based on only local information and do not scan for coincidences anywhere in our experiment.»; and
  the counts of the evaluated block, N = 3 502 784 150 valid trials of 3 510 632 448 laser pulses, N₁₁⁺⁺ = 141 439,
  N₁₂⁺⁰ = 67 941, N₂₁⁰⁺ = 58 742, N₂₂⁺⁺ = 8 392 (its eqs. (S2)–(S6)).
- Giustina et al., Nature 497, 227 (2013), arXiv:1212.0533: transition-edge sensors «which not only offer high
  efficiency but also are intrinsically free of dark counts».
- Shalm et al., PRL 115, 250402 (2015), arXiv:1511.03189v2: «a mode-locked Ti:Sapphire laser running at repetition rate
  of approximately 79.3 MHz produces picosecond pulses centered at a wavelength of 775 nm»; the photons are «sent to
  superconducting nanowire single-photon detectors, each with a detection efficiency of 91 ± 2 % [35].»; «Alice and Bob
  have system detection efficiencies of 74.7 ± 0.3 % and 75.6 ± 0.3 %, respectively.»; «the only detection events
  considered are those that occur within a window of approximately 625 ps at Alice and 781 ps at Bob, centered around
  the expected arrival times of photons from the source. The probability of observing a background count during a single
  window is 8.9 × 10−7 for Alice and 3.2 × 10−7 for Bob, while the probability that a single pump pulse downconverts into
  a photon pair is ≈ 5 × 10−4. These background counts in our system raise the efficiency needed to violate a Bell
  inequality from 2/3 to 72.5 %.»; «The synchronization signal runs at a frequency of 99.1 kHz, allowing Alice and Bob to
  perform 99,100 trials/s (79.3 MHz/800).»; the Pockels cells «stay on for ≈ 200 ns. This is more than 15 times longer
  than the 12.6 ns pulse-to-pulse separation of the pump laser. Therefore photons generated by the source can arrive in
  one of 15 slots while both Alice’s and Bob’s Pockels cells are on.»; the state 0.961|HH⟩ + 0.276|VV⟩ and the angles
  «relative to a vertical polarizer» a = 4.2°, a′ = −25.9°, b = −4.2°, b′ = 25.9°; Table I (N(++|ab), N_stop, total
  trials, p, adjusted p for 1, 3, 5, 7 aggregated pulses) and the supplement's Table S-II (all sixteen outcome counts of
  the four setting pairs for five pulses).
- Marsili et al., Nature Photonics 7, 210 (2013), arXiv:1209.5774 (Shalm's ref. [35], the WSi detectors): «device dark
  count rate (measured with the device shielded from room-temperature blackbody radiation) of ≈ 0.01 cps; timing jitter
  of ≈ 150 ps FWHM; and reset time of 40 ns.»; and the system «dark count rate of ~ 1 kcps (due to the room-temperature
  blackbody radiation)».

Not available: Lita, Miller & Nam, Opt. Express 16, 3032 (2008) (the TES efficiency paper, Giustina's refs. [27], [5]):
the publisher's site answered the automated request with a challenge page, so its numbers are not used; the TES
values below are the ones Giustina's texts give. Shalm's Alice used a MoSi detector (supplement §II: «the MoSi SNSPD at
Alice and the WSi SNSPD at Bob»), for which no data sheet was read: its jitter is taken as the WSi detector's, stated.

### 2.2 The devices and sources (values of `photodetector.DEVICES` and of the new `SOURCES`)

| item | value used | quoted from | note |
|---|---|---|---|
| TES (Vienna), detector efficiency | ≥ 0.95 (used for the SPCM swap only, §2.6 way 26) | Giustina supplement §V | the paper's lower bound; the system values below include it |
| TES, system heralding efficiency | 0.786 (Alice), 0.762 (Bob) | Giustina main text | «a ratio of two-fold coincidence events divided by singles counts … not corrected for any losses» |
| TES, background | < 1 count per second with the laser blocked: 1·10⁻⁶ per 1 µs trial, an upper bound used as the value | supplement §I | intrinsically free of dark counts (2013) |
| TES, blind time | the digitizer re-arms in up to 2 176 ns: the next 2 trials invalid after a trigger early in a trial, 3 after one later than 824 ns | supplement §VI | 3 510 632 448 − 3 502 784 150 = 7 848 298 invalid (0.2236 %); *estimate*: the published singles give 8.5·10⁻⁴ photon triggers per trial, 1.7·10⁻³ invalid trials, the rest (2.5·10⁻⁴ noise triggers per trial at 2.18 invalid each) derived from the published count and stated |
| TES, timing | rising edge ≈ 100 ns, relaxation ≈ 2 µs; time tag at 20 % of the pulse height | supplement §VI | the trial is the whole 1 µs: no coincidence window; the jitter does not enter the outcome |
| Vienna source | pulses of 12 ns FWHM at 1 MHz, 405 nm pump, pairs at 810 nm; «about 3 500 pairs» per second: 3.5·10⁻³ per trial quoted, 2.80·10⁻³ derived from the four published singles (S18) (*computed*, residuals +3.1, −8.3, +3.5, +0.7 %) | main text, supplement | the bench uses the derived value, the drawer shows both |
| Vienna state and settings | (\|VH⟩ + r\|HV⟩)/√(1 + r²), r = −2.9; a₁ 94.4°, a₂ 62.4°, b₁ −6.5°, b₂ 25.5°; visibility «over 99%»: V = 0.99 as a Werner admixture (a stated model of the imperfection) | main text | the measured J = 7.27·10⁻⁶ corresponds to V ≈ 0.984 in this model (*computed*, §12 item 1) |
| SNSPD (Boulder), detector efficiency | 0.91 ± 0.02 | Shalm main text | |
| SNSPD, system efficiency | 0.747 (Alice), 0.756 (Bob) | Shalm | Klyshko's method |
| SNSPD, background | 8.9·10⁻⁷ (Alice, window 625 ps) and 3.2·10⁻⁷ (Bob, 781 ps) per window: rates 1 424 s⁻¹ and 410 s⁻¹ (*computed*), scaled with any other window | Shalm | Marsili's system dark count of about 1 kcps is the same order |
| SNSPD, jitter and reset | 150 ps FWHM (σ 63.7 ps), reset 40 ns | Marsili (WSi) | Alice's MoSi detector: the WSi values, stated; the reset is shorter than a trial's spacing (10.1 µs) and longer than the pulse spacing (12.6 ns): within one trial a second detection cannot change the outcome «+» |
| Boulder source | 79.3 MHz, pairs at 1 550 nm; ≈ 5·10⁻⁴ pairs per pulse quoted, 7.06·10⁻⁴ derived from Alice's singles at a in Table S-II (*computed*) | Shalm | with 7.06·10⁻⁴ the expected trials to reach N_χ are 1.737, 1.757, 1.772, 1.771·10⁸ for 1, 3, 5, 7 pulses against Table I's 1.757, 1.757, 1.774, 1.778·10⁸ |
| Boulder trials | 99.1 kHz; 15 pulse slots per trial; 1, 3, 5 or 7 aggregated (pulses 6, 5–7, 4–8, 3–9) | Shalm | |
| Boulder state and settings | 0.961\|HH⟩ + 0.276\|VV⟩ (normalised); a 4.2°, a′ −25.9°, b −4.2°, b′ 25.9° from V | Shalm | *computed*: read from V the engine gives J > 0; read from H, J < 0 |
| SPCM-NIR (the existing device) | η 0.68 at 800 nm, 250 s⁻¹, 20 ns, 350 ps | the product brief (EX2) | its Table 2 stops at 900 nm: at 1 550 nm the brief gives no efficiency, so the SPCM is offered only on the Vienna bench (810 nm) |

**Pair-number statistics.** The engine counts a Poisson number of pairs per trial (independent pairs: a source with
many temporal modes per trial). A single-mode source has a thermal number. Neither paper states the number of modes, so
the Poisson law is the stated choice and the engine offers the K-mode thermal law as well
(G(q) = (1 + μ(1 − q)/K)^(−K)): *computed* at Vienna's set-up, J = 3.73·10⁻⁵ (Poisson), 3.725·10⁻⁵ (K = 10),
3.69·10⁻⁵ (K = 1): the bracket is 1 %, shown in the drawer.

### 2.3 The physics of a pulsed trial (what E37P computes)

One trial: Alice's polariser at a_i, Bob's at b_j (each station's own random bit per trial), one detector behind the
transmitted port (both experiments), outcome «+» if the detector records at least one count inside the trial's
measurement window, «0» otherwise. With ρ the pair state, Π_a the polariser's projector, η the system efficiency,
p_A, p_B the background-click probabilities per trial and G the pair-number generating function of mean μ per trial,

    P(00) = G(Tr[ρ (I − η_A Π_a) ⊗ (I − η_B Π_b)]) (1 − p_A)(1 − p_B),
    P(0·) = G(Tr[ρ (I − η_A Π_a) ⊗ I]) (1 − p_A),   P(·0) = G(Tr[ρ I ⊗ (I − η_B Π_b)]) (1 − p_B),
    P(+0) = P(·0) − P(00),  P(0+) = P(0·) − P(00),  P(++) = 1 − P(0·) − P(·0) + P(00),

which is `bell_stats.slot_probabilities` with one detector per station (*computed*: this script's form against the
engine's, maximal difference 0.0). A trial of n aggregated pulses has μ_n = n μ (Poisson pulses add) and
p = 1 − (1 − p₁)ⁿ; a window w gives p₁ = 1 − exp(−R_bg w) and keeps erf(w/(2√2 σ_j)) of the true detections
(`photodetector`'s coincidence share, here for one detector and the expected arrival time). J = p₊₊(a₁b₁) −
p₊₀(a₁b₂) − p₀₊(a₂b₁) − p₊₊(a₂b₂) ≤ 0 (Giustina's eq. (1); Shalm's eq. (1) in the form P(++|ab) ≤ P(+0|ab′) +
P(0+|a′b) + P(++|a′b′)).

**Checks against the published data** (*computed*, `u37_pulsed.txt`, `u37_bench.txt`):

| check | the engine | published |
|---|---|---|
| Giustina's optimal J for the pure state at the quoted μ and efficiencies | 3.93·10⁻⁵ per trial | «about 4 × 10−5» |
| Giustina's J from the paper's counts | 7.2681·10⁻⁶; Eberhard value 25 456 | 7.27 × 10⁻⁶; 25 456 |
| Shalm's efficiency threshold with the quoted background and μ, best Eberhard state and angles | 0.7265 | «from 2/3 to 72.5 %» |
| the same without background | 0.6698 | → 2/3 as μ → 0 |
| Table S-II's twelve detection cells, five pulses, μ 6.9·10⁻⁴ per pulse | eleven within 0.3–10 %; ++ at a′b′ 3.50·10⁻⁶ against 2.39·10⁻⁶ (46 % high) | the table |
| Boulder's J per trial, five pulses | 1.58·10⁻⁵ (μ 7.06·10⁻⁴); 0.94·10⁻⁵ at the quoted 5·10⁻⁴ | 1.415·10⁻⁵ (Table S-II) |
| P(++ab \| T), the binomial success fraction | 0.5293, 0.5290, 0.5288, 0.5285 (1, 3, 5, 7 pulses) | 0.5290, 0.5270, 0.5259, 0.5195 (Table I); 0.0, 0.5, 0.6, 1.4 binomial σ |
| Vienna's singles per trial (S18) with V 0.99, μ 3.5·10⁻³ | 3.16, 7.63 (A); 3.21, 6.79 (B) ·10⁻⁴ | 2.45, 6.67; 2.48, 5.40 ·10⁻⁴: the quoted μ is 25 % too high for the singles, hence the derived 2.80·10⁻³ |
| Vienna's J with μ 2.80·10⁻³ | 2.96·10⁻⁵ (V 1), 1.59·10⁻⁵ (0.99), 9.1·10⁻⁶ (0.985), 2.3·10⁻⁶ (0.98) | 7.27·10⁻⁶ |

### 2.4 The engine (E37P)

| function | layer, module | contract | validity, ABOUT, codes |
|---|---|---|---|
| `DEVICES["tes_vienna_2015"]`, `["snspd_nist_wsi_2015"]` | theories/models `photodetector` | each with its quoted values (§2.2), `values`, `basis`; new optional fields `wavelength_nm` (the band the values hold for), `blind_time`, `reset_time`, `background_per_window` (a measured system value with its window) | a device model with measured parameters; the conflicts row gains «TES timing jitter not given in the sources read (not needed: no coincidence window)» and «MoSi values taken as WSi» |
| `SOURCES` (new) in `photodetector` | theories/models | `vienna_2015`, `nist_2015`: repetition rate, pulse length, pairs per trial or per pulse (quoted and derived, both), state, settings, trial structure (slots, aggregation), visibility | the derived values computed by the tests from the published singles (§2.5), not typed in |
| `pulse_trial_background(device, window, n_pulses)` | `photodetector` | p = 1 − exp(−R_bg w n) from a per-window measured probability | `detector.bad_window` for w ≤ 0 |
| `window_share(w, sigma_j)` | `photodetector` | erf(w/(2√2σ)) for one detector at its expected arrival | — |
| `invalid_trials(trigger_prob, blind_time, trial, arrival)` | `photodetector` | the expected fraction of trials flagged invalid after triggers (2 + [t_arrival + t_blind > 3 T], per trigger) and its sampler | `detector.blind_exceeds_run` |
| `slot_probabilities(…, pairs="poisson" \| "thermal", modes=K)` | tools `bell_stats` (extended) | the generating function G(q) = exp(−μ(1 − q)) or (1 + μ(1 − q)/K)^(−K); `mu=None` keeps one pair | `bell_stats.bad_modes` |
| `gisin_slot_table(…)` | `bell_stats` | Gisin and Gisin's three Poisson-split streams combined by OR, moved from `u37_bell_test/engine/experiment.py` (V53 (f)) | identical tables to the world's (test) |
| `heralding_efficiency(counts_ab, singles_b)` | `bell_stats` | Klyshko's C/S with its binomial error, for V53 (aj) | — |
| `threshold_efficiency(…, p_dark_a, p_dark_b)` | `bell_stats` | per-side backgrounds (Shalm's are unequal) | as today |

### 2.5 Tests (E37P)

- Giustina's quoted optimum: J of the pure state at μ 3.5·10⁻³, η 0.786/0.762, the paper's angles, within 5 % of
  4·10⁻⁵ («about»); the paper's counts give J = 7.27·10⁻⁶ and 25 456 exactly.
- Shalm's threshold: `threshold_efficiency` with 8.9·10⁻⁷/3.2·10⁻⁷ and μ 5·10⁻⁴ gives 0.7265 ± 0.002 («72.5 %»).
- The derived pair probabilities: the four Vienna singles fitted by one μ give 2.80·10⁻³ (± 0.02); Alice's Table S-II
  singles give 7.06·10⁻⁴ (± 0.02); with them the trials to each N_χ agree with Table I within 3 %.
- The thermal generating function against a Monte Carlo of K-mode thermal pair numbers in the time stream
  (`photodetector.pair_slots` extended), 5σ; K → ∞ equals the Poisson law to 10⁻¹².
- `window_share` against the time stream with Gaussian jitter (5σ); `invalid_trials` against a simulated trigger train
  with Giustina's blind time (5σ), and against the published 7 848 298 invalid trials of 3 510 632 448 within 10 % when
  the noise-trigger rate is taken from the published count (a consistency check, stated as such).
- `gisin_slot_table` equal to the world's previous `Law.slot_table(…, "gg")` to 10⁻¹⁵ on 50 random set-ups.

### 2.6 The world (W37b): part 5 «A loophole-free test»

**Counting.** A third counting mode `pulsed` beside «stream» and «slots» (`engine/experiment.py`): per frame, the trials
of the frame (99 100 per second at Boulder, 10⁶ at Vienna) split among the setting pairs by each station's fair bit
(a multinomial of ¼), their outcome counts drawn from the engine's exact multinomial of §2.3; Vienna's invalid trials
removed before the split (`invalid_trials`), as the published analysis did. The **timed check** (V53 (aj)): N_TIME
trials per step simulated in time (pump pulses of 12 ns FWHM or picoseconds, the pair's emission time inside it, the
flights, each detector's efficiency, background, jitter, blind or reset time; `photodetector.pair_slots` extended to
pulses), compared with the engine's trial probabilities by χ² (as today) and by the new statistic aimed at η, Klyshko's
heralding efficiency C/S per side (`bell_stats.heralding_efficiency`), which has more power for an efficiency error
than an omnibus χ² over sixteen cells: *estimate* with part 4's devices (μ 0.01 per slot, η 0.68): 10⁵ timed slots give
σ(η) ≈ √(η(1 − η)/S_B) = 0.018, so a 5 % error (0.034) is 1.9σ; N_TIME = 4·10⁵ gives 3.8σ, at about 1.5 times part 4's
present CPU per point (the timed sample costs half of it today). EX2b raises N_TIME to 4·10⁵ for parts 4 and 5 and
states the resolved efficiency error in the drawer (closes (aj): «a statistic aimed at η»).

**The stop.** Both published analyses fix their sample in advance: Shalm a number N_χ of contributing trials («Before
analyzing the data a stopping criteria, Nstop , was chosen.», Table I's caption), Giustina a number of trials. The
bench stops a Boulder point at N_χ (Table I's values: 2 376, 7 211, 12 127, 16 979 for 1, 3, 5, 7 pulses) and a Vienna
point at N_χ = 276 514 (the evaluated block's contributing trials), with the world's own event «N_χ reached» (the existing events stop, §7).
World time to the stop: about 1 770 s at Boulder, about 3 500 s at Vienna (*computed* from the expected rates); twenty
frames per point.

**Instruments**: `trials` (counter: valid trials, Vienna's invalid ones separately), `n11pp`, `n12p0`, `n21_0p`,
`n22pp` (counters of the four contributing outcomes, Poisson errors shown but exact counts), `singles_a`, `singles_b`
(per setting), `j_trial` (readout: J per trial and its i.i.d. standard error, the run's), `z_iid` (readout: J/σ),
`p_iid` (readout: the one-sided normal p of z, so named), `p_binom` (readout: the binomial martingale p of the counts so
far against the stop's N_χ, §3), `p_hoeffding` (readout: Giustina's bound «as published», §3), `eps` (readout of the
set-up: the excess predictability used, 0 or the paper's: 2.4·10⁻⁴ at Vienna, 3·10⁻³ at Boulder).
**Columns**: N, N_χ = n11pp + n12p0 + n21_0p + n22pp, N_S = n11pp, f = N_S/N_χ, J = n11pp/N₁₁ − n12p0/N₁₂ − n21_0p/N₂₁ −
n22pp/N₂₂ (the four setting pairs' trial counts from `trials` and the bits), z, the three p-values.
**Computed for this bench** (the drawer): J per trial and f of the world's devices and source at each set-up; the
thresholds of §2.3; the published values (J, f, N_χ, p) of each experiment; the quoted and derived pair probabilities.

**The grid** (`lab.loophole_free`, own atlas): «Experiment and detectors» (compound, 6): Vienna with its TES; Vienna with
the SPCM-NIR in place of the TES (wrong way 26); Boulder with its SNSPDs aggregating 1, 3, 5, 7 pulses × «State and
settings» (compound, 3): the published ones; |Φ⁺⟩ at the angles that maximise J for these devices; Gisin and Gisin's
local model (flagged «modified physics») × «Window» (compound, 3): the published one (Boulder 625/781 ps; Vienna the
whole 1 µs trial, as the published analysis used no window), three times wider, a third of it (Vienna: 1 µs, 600 ns,
200 ns, which matter only for the SPCM's dark counts) = **54 points**.

**The ways** (*computed* in `u37_bench.txt`; the world's own sample replaces them after W37b, seeds 1–4 as EX2):

| # | what the student does | what follows | why |
|---|---|---|---|
| 20 | Boulder, SNSPD, five pulses, the published state, settings and windows; J from all trials; p by the binomial martingale at the fixed N_χ = 12 127 | J = +1.58·10⁻⁵ per trial, f = 0.5288, expected p 1.3·10⁻¹⁰ (published: f 0.5259, p 5.9·10⁻⁹) | right: the published set-up |
| 21 | the same with 1, 3, 7 pulses | p 2.2·10⁻³, 4.2·10⁻⁷, 5.4·10⁻¹⁴ (published 2.5·10⁻³, 2.4·10⁻⁶, 2.0·10⁻⁷) | right; more pulses, more contributing trials in the same run; the published 7-pulse value is larger than the 5-pulse one, which Shalm attributes to slot-to-slot fluctuations of the experiment (the bench has none) |
| 22 | Boulder, windows three times wider (1.9/2.3 ns) | J = +3.6·10⁻⁶, f = 0.5064, p 0.08: no significant violation at N_χ | more background per trial: the window must be no wider than the photons' arrival spread |
| 23 | Boulder, windows a third of the published (208/260 ps) | the jitter (150 ps FWHM) keeps only 0.898 and 0.959 of the detections: J = −1.2·10⁻⁵, p ≈ 1 | a window narrower than the jitter lowers the efficiency below the threshold |
| 24 | Boulder, the whole pulse spacing (12.6 ns) as the window | J = −9.4·10⁻⁵ | background ×20 |
| 25 | Vienna, TES, published state and settings; p by the binomial martingale at N_χ = 276 514 | J = +1.59·10⁻⁵ per trial (V 0.99), f = 0.5247, p 1.4·10⁻¹⁴⁹ (published: J 7.27·10⁻⁶, f 0.5115, p 3.74·10⁻³¹ by Hoeffding; the binomial bound on the published counts 1.1·10⁻³²) | right; the bench's source is cleaner than the real one (§12 item 1) |
| 26 | Vienna with the SPCM-NIR in place of the TES | system efficiency 0.786·0.68/0.95 = 0.563 and 0.545, dark clicks 2.5·10⁻⁴ per trial: J = −5.9·10⁻⁴ (published state), at every state and angle J ≤ −5.0·10⁻⁴ (best found) | below 2/3 no state violates J; a silicon detector's efficiency |
| 27 | the maximally entangled state at these devices (both benches), best angles for J | Vienna −1.6·10⁻⁴, Boulder −2.5·10⁻⁴ per trial | |Φ⁺⟩ needs η > 2/(1 + √2) = 0.828 |
| 28 | the i.i.d. z-score of J instead of the martingale p | Giustina's counts: z = 12.10, normal p 5.0·10⁻³⁴, against 1.1·10⁻³² (binomial) and 3.74·10⁻³¹ (Hoeffding, as published) | the normal approximation of i.i.d. trials overstates the evidence; the martingale bounds hold for any local model with memory (§3) |
| 29 | the p-value read at the frame where it is smallest, instead of at the fixed N_χ | for a local model with J = 0 exactly, 20 frames: P(smallest p ≤ 0.05) = 0.206, P(≤ 0.01) = 0.055 (*computed*, 2·10⁵ runs), against 0.049 and 0.0095 at the fixed end | stopping after looking: Shalm's supplement, «To obtain the lowest p-value, we could stop after 63 583 981 trials (approximately 642 s) and discard the rest of the trials. This yields a p-value that is nearly two orders of magnitude lower than the p-value computed at our Nχ stopping criterion that is chosen blind.» |
| 30 | Gisin and Gisin's local model on either bench | J ≤ 0 at every set-up (a local model satisfies the inequality); p ≈ 1 | the control |
| 31 | «J without the no-detection terms», p₊₊(a₁b₁) − p₊₊(a₂b₂) | +1.0·10⁻⁴ at Boulder (5 pulses) — and positive for local models too | dropping the «+0», «0+» events is the fair-sampling assumption again |

**Variants**: A «Boulder, five pulses» (the published analysis), B «Vienna» (a different detector and analysis), C
«the window» (Boulder, three windows), D «the detector» (Vienna, TES or SPCM-NIR), E «the statistics» (one point,
three p-values).

**Basis** (`worksheet.basis`, verbatim): Shalm et al.: «These background counts in our system raise the efficiency
needed to violate a Bell inequality from 2/3 to 72.5 %.»; Shalm et al.: «We use a martingale binomial technique from
[27] for computing the p-value that makes no assumptions about the distribution of events and does not require that
the data be independent and identically distributed [30] as long as appropriate stopping criteria are determined in
advance.»; Giustina et al.: «Our analysis uses neither Gaussian approximation nor the IID assumption, but for
comparison, for a large-sample experiment that allows these two, an 11.5 sigma violation gives this p-value.»

**Task sheet** (EN / RU):

| field | text |
|---|---|
| goal | Test the CH–Eberhard inequality J ≤ 0 with the detectors and pulsed sources of the two loophole-free photon experiments of 2015, and compute its p-value without assuming independent trials. / Проверить неравенство Клаузера — Хорна — Эберхарда J ≤ 0 с детекторами и импульсными источниками двух опытов 2015 года без лазеек и вычислить его p-значение, не предполагая независимости испытаний. |
| bench | Two set-ups as published: Vienna (transition-edge sensors, a laser pulsed at 1 MHz, one trial per pulse) and Boulder (superconducting nanowire detectors, a laser at 79.3 MHz, 99 100 trials per second of 1–7 pulses). At each station a polariser set at random for every trial and one detector; counters of the four outcomes of J, the trials and the singles; three ways of computing a p-value. / Две установки, как в публикациях: Вена (сверхпроводящие детекторы на краю перехода, лазер с импульсами 1 МГц, одно испытание на импульс) и Боулдер (сверхпроводящие нанопроволочные детекторы, лазер 79,3 МГц, 99 100 испытаний в секунду по 1–7 импульсов). На каждой станции поляризатор, устанавливаемый случайно в каждом испытании, и один детектор; счётчики четырёх исходов J, испытаний и одиночных отсчётов; три способа вычислить p-значение. |
| procedure (one suggestion) | Choose N_χ before you start. Run the Boulder set-up with five pulses to that N_χ, compute J with its error and the binomial p-value; repeat with other windows and with the maximally entangled state. Then the Vienna set-up with each detector. Compare the three p-values of one run. / Выберите N_χ до начала. Проведите опыт Боулдера с пятью импульсами до этого N_χ, вычислите J с погрешностью и биномиальное p-значение; повторите с другими окнами и с максимально запутанным состоянием. Затем — венская установка с каждым детектором. Сравните три p-значения одного прогона. |
| record and hand in | the set-ups, your N_χ chosen in advance, the four counts and the trials of each setting pair, J with its error, f = N_S/N_χ and the p-values, and your conclusion. / установки, заранее выбранное N_χ, четыре числа отсчётов и испытания каждой пары установок, J с погрешностью, f = N_S/N_χ и p-значения, свой вывод. |

### 2.7 Part 4 and the rest of u37

- Part 4 keeps the continuous source and the SPCM-NIR, its three background choices and «none (an idealisation)»: that
  choice remains the only way to show the thresholds 2/(1 + √2) and 2/3 themselves with a continuous source (ways
  13–15); the drawer's idealisation row now points to part 5 for the real-device violation. Its p-values gain the
  binomial bound and the i.i.d. z beside each other (E37M).
- `st_loc` with fixed settings (V53 (ak)): the same direction rule as the random branch — the station whose detection
  is later is the one whose setting must be space-like to it — for fixed settings «the setting» is the moment the
  analyser was set (the run's start or the last change), so Δt = t_det − t_set + (L_Y − L_X)/v for each direction;
  the atlases keep L_A = L_B (no number changes); a unit test with L_A 100 m, L_B 500 m.
- Gisin and Gisin's slot table moves to `bell_stats` (V53 (f)); the world calls it.
- Not in EX2b: a real spin read-out (V53 (h): Hensen et al.'s read-out fidelities as a POVM when the owner wants real
  spin detectors); the optimal local model for given settings (V53 (j)).

### 2.8 What folds away, Watch, and the drawer

Part 5 uses Explore's drawing of part 4 (the set-up line with the trials shown, the J bar chart as Giustina's Fig. 3,
the p-value plot against the trials) plus the new readouts. Watch's story is unchanged: its captions are about S, the
coincidences and a local model with the default (continuous, silicon) devices, which stay true. The drawer's «Devices»
group lists each device's quoted values and its source.

### 2.9 Sizes and cost of u37's change

| item | grid | size | CPU |
|---|---|---|---|
| part 5 `lab.loophole_free` | 6 × 3 × 3 = 54 | 1.1 MB *estimate* (part 4's points 17.7 kB at twenty frames; the timed sample adds the same shown slots) | about 70 s (part 4's 44 s for 189 points, ×1.5 for N_TIME 4·10⁵, ×54/189, ×2 for the twenty frames' larger trial counts) |
| part 4 with N_TIME 4·10⁵ | 189 | unchanged (the shown slots are 40) | 44 → about 65 s |
| **u37 world** | | 9.75 → **10.9 MB** (target 12) | |

---

## 3. p-values without the i.i.d. assumption (E37M)

### 3.1 What the two experiments computed

- **Shalm et al. (supplement §I A, B; Bierhorst, J. Phys. A 48, 195302 (2015)).** T is the sequence of trials whose
  outcome is one of ++ab, +0ab′, 0+a′b, ++a′b′; J_k = +1 if T_k = ++ab, −1 otherwise; N_S the number of +1 among the
  first N_χ, N_χ «chosen by the experimenter» in advance. «It was shown in [S6] that under local realism, the sequence J
  is a supermartingale and that P (at least NS of the elements of J equal +1) ≤ P (BNχ ≥ NS ), (S2) where BNχ is a
  binomial random variable corresponding to Nχ trials with a probability of success 1/2.» With a predictability bound
  P_A, P_B ≤ (1 + ε)/2 the success probability becomes 1/2 + ε/(1 + ε²) (their (S4); the fraction is garbled in the
  PDF's text layer and was re-derived here from their (S3), pa pb/(pa pb + pa′ pb′) at pa = pb = (1 + ε)/2, which gives
  exactly this).
- **Giustina et al. (supplement §VII).** The process Z with increments 4/(1 + ε₊) for ++ at a₁b₁ and −4/(1 − ε₋) for
  +0 a₁b₂, 0+ a₂b₁, ++ a₂b₂ (ε± = ε_A + ε_B ± ε_Aε_B), «a supermartingale»; concentrated on the M contributing trials
  and the last; «The Hoeffding inequality then has the form» p(Z ≥ c√M) ≤ exp(−2c²/r²), r the range of the
  increments (their (S14), rendered here from the garbled text layer); a failure probability q_f of the setting bound handled by the process Z_K (S15)–(S17).

### 3.2 Reproduced (*computed*, `u37_pulsed.txt`, `e37m.txt`)

| quantity | computed | published |
|---|---|---|
| Giustina: Z_Jε, M, r, c | 24 925.1, 276 515, 8.000 001 382, 47.40 | 24 925.1, 276 515, 8.000 001 382, 47.40 |
| Giustina: p ≤ exp(−2c²/r²) | 3.219·10⁻³¹ | 3.22 × 10⁻³¹ |
| Giustina: with q_f = 4·10⁻⁹ (Z_K 24 911.1, r_K 8.004 003 303, c 47.37) | 3.737·10⁻³¹ | 3.74 × 10⁻³¹ |
| Giustina: the one-sided normal equivalent | 11.55 σ | «an 11.5 sigma violation» |
| Giustina's counts with the binomial bound (ε 0; ε 2.4·10⁻⁴ per party) | 5.2·10⁻³⁴; 1.1·10⁻³² (an illustration: N_χ was not fixed in advance there) | — |
| Shalm Table I, p (ε 0) | 2.467·10⁻³, 2.436·10⁻⁶, 5.852·10⁻⁹, 2.034·10⁻⁷ | 2.5·10⁻³, 2.4·10⁻⁶, 5.9·10⁻⁹ (5.8 in Fig. 5), 2.0·10⁻⁷ |
| Shalm Table I, adjusted p (ε 3·10⁻³) | 5.887·10⁻³, 2.445·10⁻⁵, 2.287·10⁻⁷, 9.178·10⁻⁶ | 5.9·10⁻³, 2.4·10⁻⁵, 2.3·10⁻⁷, 9.2·10⁻⁶ |

### 3.3 The exact check over local models with memory (*computed*, `e37m_martingale.py`, `e37m_hoeffding_scan.py`)

A local model chooses before each trial, knowing the whole past, one of the sixteen deterministic strategies and,
within the predictability bound, the settings' probabilities; by linearity the supremum of any tail probability is
reached by deterministic strategies at the corners of the settings' box, so dynamic programming over the counts gives
the exact supremum over all such models.

- The largest P(J = +1 | T) over strategies and corners equals 1/2 + ε/(1 + ε²) to twelve digits for ε = 0, 10⁻³,
  3·10⁻³, 4.8·10⁻⁴, 0.05.
- Shalm's binomial bound holds in every case enumerated (N_χ 4, 8, 12; trials N_χ and 3N_χ; every N_S; ε 0 and
  3·10⁻³), and is tight: the supremum reaches 0.9957 of it as the trials grow [useful].
- Giustina's Hoeffding bound holds for samples of 5–80 trials (largest ratio of the supremum to the bound 0.91), but
  with the realised M, as the published formula is applied, the supremum exceeds it from 160 trials on: 1.06 (c = 6)
  at 160 trials; 1.06, 1.20, 1.26, 1.16 (c = 4, 6, 8, 10) at 320 trials [weakens]. The reason is plain once seen: a
  local model may stop contributing (choose the strategy that makes no ++ and no «+0/0+» events) once Z/√M is large, so
  M is not a fixed number of steps and Azuma–Hoeffding's fixed-length bound does not apply to Z/√M at a random M; by the
  law of the iterated logarithm the supremum tends to 1 for any c as the trials grow. Giustina's Z_K process stops also
  at streaks of 10⁶ non-contributing trials, which at the real experiment's size limits idling but does not remove it.
  How large the excess is at 3.5·10⁹ trials is not decided here; a union bound over the possible values of M (at most
  N) would bound it by a factor N, i.e. p ≤ 1.3·10⁻²¹ for Giustina's data, still overwhelming. **Status: a finding of
  this design, a hypothesis until the review R3-E examines it** (`AGENTS.md` rule 11). The bench's primary p-value is
  therefore the binomial one with N_χ fixed in advance; Giustina's value is shown «as published» with this note.

### 3.4 The engine (E37M; a new module `tools.bell_pvalues`, beside `tools.bell_stats`)

| function | contract | tests |
|---|---|---|
| `binomial_martingale_p(n_s, n_chi, eps=0.0)` | P(Bin(N_χ, 1/2 + ε/(1 + ε²)) ≥ N_S) by `scipy.stats.binom.sf`, exact in floating point to 10⁻³⁰⁰ (logarithms beyond) | Shalm's Table I to the printed digits (ε 0 and 3·10⁻³); against the exact dynamic programme for N_χ ≤ 12 (never below the supremum, ratio ≥ 0.99 at 3N_χ trials) |
| `success_bound(eps)` | 1/2 + ε/(1 + ε²) | the enumeration over 16 strategies × 4 corners to 10⁻¹² |
| `contributing(counts)` | (N_S, N_χ) from the four setting pairs' 2 × 2 tables, in J's order | Table S-II → 6 378, 12 127 |
| `hoeffding_ch_p(counts, n_trials, eps=0.0, q_fail=0.0, streak=None)` | Giustina's Z_Jε (or Z_K with q_f and the streak rule), M, r, c and exp(−2c²/r²), the published method, documented with §3.3's caveat | Giustina's (S12)–(S17) to the printed digits |
| `exact_local_sup(stat, n_trials, …)` | the dynamic programme of §3.3 (small samples), the tests' second method and a teaching tool | the binomial tail as its large-N limit |
| `iid_z(counts)`, `iid_p(counts)` | J/σ and its one-sided normal p (named as assuming i.i.d. trials) | the multinomial error against a Monte Carlo of runs (coverage) |
| ABOUT (of `bell_pvalues`; `bell_stats`' validity row then points to it) | the statement «p-values without the i.i.d. assumption: Bierhorst's binomial martingale bound (as Shalm et al. 2015) and Giustina et al.'s Hoeffding bound as published»; the conflicts row: «the prediction-based ratio of Zhang, Glancy and Knill (Shalm's other method) is not implemented» | |

The worlds: u37's parts 4 and 5 read `p_binom`, `p_hoeffding` (part 5 only), `z_iid`, `p_iid`; part 4's J readouts get
the binomial p at the run's own N_χ fixed by the stop (`STATUS.md` V53 (d) closes).

---

## 4. u34: equatorial Kerr orbits (E34K, W34b)

### 4.1 The physics and its sources

The hole of mass M and spin a = J/(Mc) (0 ≤ a < M); the body in the equatorial plane; Boyer–Lindquist coordinates;
G = c = M = 1. What exists in the engine (`core.gravity.kerr`, Bardeen, Press & Teukolsky 1972 as quoted there): the
horizons r± = 1 ± √(1 − a²), the ISCOs, the photon and marginally bound orbits, E and L of circular orbits, the
equatorial radial potential R(r) = [E(r² + a²) − aL]² − Δ[r² + (L − aE)²]; and `kerr_orbits.KerrOrbit` with the
fundamental frequencies of bound orbits. What u34 needs in addition:

- **A launch in a local frame.** u34 launches «at a fraction of the circular speed measured by the static observer»;
  inside the ergosphere (r < 2M on the equator) no static observer exists. Exploring Black Holes (2nd ed., ch. 19,
  Appendix B) launches in the ring frame: «The ring frame is the local rest frame of a ring rider who circles the black
  hole with map angular speed» dΦ/dT = ω ≡ 2Ma/(rR²) (its eq. (18)), the zero-angular-momentum frame; and of the
  book's four local frames «only the ring frame exists both outside the event horizon and inside the Cauchy horizon».
  With A = (r² + a²)² − a²Δ, the lapse α = r√(Δ/A), ϖ = √A/r and ω = 2ar/A, a body with ring-frame velocity
  (v_r, v_φ) has E = γ(α + ωϖv_φ) and L = γϖv_φ. *Computed* against the book's Table 19.1 (a = (3/4)^½): at r = 20M
  v_ring = 0.229120545 (table 0.229120545), L = 4.71249561 (4.71249561), E = 0.975638130 (0.975638130); at the ISCO
  2.53733195 M (table 2.537 331 95) v_ring = 0.620784510 (0.620784509), L = 2.20853040, E = 0.858636605 (both as the
  table). At a = 0 the ring frame is the static frame, so u34's Schwarzschild launches are unchanged.
- **Frame dragging, as the book puts it** (ch. 17): «The spin of the black hole has a similar effect, a phenomenon
  sometimes called dragging of inertial frames.»
- **The circular and epicyclic frequencies** (Stella, Vietri & Morsink 1999, arXiv:astro-ph/9907346, citing Bardeen et
  al. 1972 and Okazaki, Kato & Fukue 1987): «νφ = ±M 1/2 r −3/2 [2π(1 ± aM 1/2 r −3/2 )]−1 (1)» and «νr2 = νφ2 (1 −
  6M r −1 ± 8aM 1/2 r −3/2 − 3a2 r −2 ) , (2)», the upper sign prograde. The advance per radial period of a nearly
  circular orbit is 2π(ν_φ/ν_r − 1) ≈ 6πM/r ∓ 8πaM^½/r^{3/2} (+ higher orders): the prograde orbit advances less,
  the retrograde more.

### 4.2 Computed for the design (`u34_kerr.txt`, `u34_kerr_bench.txt`)

| quantity | a = 0 | 0.5 | 0.9 | 0.99 |
|---|---|---|---|---|
| r₊ (M) | 2.0000 | 1.8660 | 1.4359 | 1.1411 |
| ISCO prograde / retrograde (M) | 6 / 6 | 4.2330 / 7.5546 | 2.3209 / 8.7174 | 1.4545 / 8.9719 |
| photon orbit prograde / retrograde (M) | 3 / 3 | 2.3473 / 3.5321 | 1.5579 / 3.9103 | 1.1676 / 3.9911 |
| ring-frame speed at the ISCO, pro / retro (c) | 0.5 / 0.5 | 0.5616 / 0.4563 | 0.6245 / 0.4291 | 0.5969 / 0.4237 |

Nearly circular orbits (speed 1.001, so e ≈ 2–5·10⁻³) against the epicyclic limit (2): e.g. a = 0.9 at 20 M,
prograde 48.968° per radial period (limit at r₀ 49.085°), retrograde 99.164° (99.644°); the differences are the
orbits' finite e and their larger mean radius (the test of §4.4 takes e → 0).

### 4.3 The engine

| function | module (layer) | contract | validity, codes |
|---|---|---|---|
| `ring_frame(chi, r)` | `core.gravity.kerr_orbits` (core) | (α, ϖ, ω) on the equator | r > r₊ (`kerr.inside_horizon`); the book's ring frame also inside r₋, not used |
| `ring_to_constants(chi, r, v_r, v_phi)` | `kerr_orbits` | (E, L) per unit mass | \|v\| < 1 (`kerr.superluminal`) |
| `circular_ring_speed(chi, r, prograde)` | `kerr_orbits` | v_φ of the circular orbit (signed) from `kerr.circular_e_l` | outside the photon orbit of that direction (`kerr.no_circular`) |
| `equatorial_launch(chi, r0, v_r, v_phi)` | `kerr_orbits` | the kind (bound, circular, plunge, escape), the turning points from R(r)'s real roots, p and e, and for bound orbits the `KerrOrbit` with its frequencies (advance per radial period 2π(\|Υ_φ\|/Υ_r − 1), radial period 2πΓ/Υ_r) | equatorial; a plunge when no turning point lies between r₀ and r₊ |
| `KerrOrbitStream(chi, r0, v_r, v_phi, phi0=0, r_stop=None)` | `core.gravity.kerr_orbit_stream` (new, core, numerical) | as `orbit_stream.OrbitStream`: `advance(t_until)` chunk by chunk, the samples (t, r, φ, τ, the clock rate dτ/dt) and the events periapsis, apoapsis, turn (Δφ = 2πn), horizon (r₊(1 + 10⁻⁶)), escape; integrated in Mino time λ: d²r/dλ² = R′(r)/2 (the second-order form passes the turning points), dt/dλ, dφ/dλ (Fujita & Hikida's eqs. 1–2, as `KerrOrbit.dt_dlam`, `dphi_dlam`), dτ/dλ = r²; DOP853 with dense-output events; the drift of (dr/dλ)² − R(r) reported | a test body on a geodesic; outside r₊ (the stream stops above the outer horizon in both clocks: beyond it lies the inner horizon, a Cauchy horizon, which this bench does not model; the body's clock stops there too, stated, unlike Schwarzschild's interior of EX2 §11 item 34); ABOUT «Kerr equatorial orbit streamed with events» |

### 4.4 Tests (E34K)

- Exploring Black Holes' Table 19.1, both columns, to 10⁻⁸.
- a = 0: `KerrOrbitStream` against `orbit_stream.OrbitStream` (the same launch) — periapsis times and angles to 10⁻⁹
  relative.
- Bound orbits: the stream's advance per radial period and radial period against `KerrOrbit.frequencies` (closed
  form, and its «average» method) to 10⁻⁹; prograde and retrograde at a = 0.5, 0.9, 0.99.
- Circular orbits: Ω = ±1/(r^{3/2} ± a) (eq. (1)) to 10⁻¹²; the epicyclic limit (2) by extrapolating the advance of
  speeds 1 + 10⁻³, 1 + 2·10⁻³ in e² to e = 0, to 10⁻⁵.
- ISCO: launches at r_ISCO(1 ± 10⁻³) at speed 1 − 10⁻⁴ (outside: bound; inside: plunge).
- A second method: `kerr_geodesics.integrate` (the geodesic equations in proper time) for plunges and escapes, the
  horizon crossing's τ to 10⁻⁸.
- Codes: a launch inside the photon orbit of that direction at «speed × circular» is refused with `kerr.no_circular`
  (u34's existing rule — there the speed is a fraction of c — is kept and extended).

### 4.5 The world (W34b, Kerr part)

**Schema**: `spin` (a/M; «Central body»; 0 default; any value in [0, 0.999] live, the screens use 0, 0.5, 0.9, 0.99;
not modified physics — a property of the hole), `direction` (prograde | retrograde), the speed's help «measured in the
ring frame (the zero-angular-momentum frame); at a = 0 the static observer's». `ghost` gains a choice: «Newton» (as
today) or «the same launch the other way round» (the twin: the retrograde orbit beside the prograde one, dashed).
Measurables gain `twin_peri_shift`, `twin_r_peri`, `twin_r_apo`, `isco_this`, `v_ring_launch`. Overlays: r₊, the
equatorial ergosphere r = 2M (shaded between r₊ and 2M), both ISCOs (solid this direction, dashed the other), the
photon orbits. Readouts on Explore: advance per orbit (ref: `KerrOrbit`'s closed form), radial period, the ISCO of this
direction, the launch's ring-frame speed.

**Explore «Spinning hole»** (`kerr`, a second Explore screen): preset `default` with `{ghost: "twin", time_units:
"geo"}`; controls «Spin and direction» (compound, 7: 0; 0.5 prograde; 0.5 retrograde; 0.9 prograde; 0.9 retrograde;
0.99 prograde; 0.99 retrograde) × r₀ {3, 5, 7, 10, 15} M × speed {1.0, 1.1} = **70 points**; stop `{events:
{periapsis: 3, turn: 2, horizon: 1}, max_world_s: 1}`; `fps: 5`, the radial period in 8 played seconds. What changes
visibly (*computed*; advance per radial period, apoapsis, T_r in GM/c³):

| spin, direction (ISCO) | r₀ = 3 | 5 | 7 | 10 | 15 |
|---|---|---|---|---|---|
| 0 (6.000) | no circular orbit (the photon orbit) | circle unstable; 1.1: escape | stable; 1.1: 182.6°, 24.5 M, 521 | stable; 120.4°, 22.0, 515 | stable; 73.2°, 27.5, 730 |
| 0.5 pro (4.233) | circle unstable; escape | stable; 218.3°, 17.5, 333 | stable; 147.7°, 15.8, 329 | stable; 96.8°, 19.0, 435 | stable; 61.2°, 26.1, 680 |
| 0.5 retro (7.555) | no circular orbit | unstable; escape | unstable; 200.3°, 64.9, 1 564 | stable; 143.4°, 27.3, 652 | stable; 86.3°, 29.5, 795 |
| 0.9 pro (2.321) | stable; 323.7°, 8.4, 151 | stable; 169.3°, 10.2, 194 | stable; 115.8°, 13.1, 265 | stable; 79.2°, 17.5, 393 | stable; 52.4°, 25.2, 649 |
| 0.9 retro (8.717) | no circular orbit | escape (inside r_mb = 5.66); escape | unstable; escape | stable; 159.0°, 34.9, 850 | stable; 97.3°, 31.6, 862 |
| 0.99 pro (1.454) | stable; 292.8°, 6.3, 117 | stable; 156.6°, 9.5, 180 | stable; 108.9°, 12.6, 255 | stable; 75.6°, 17.3, 386 | stable; 50.5°, 25.0, 643 |
| 0.99 retro (8.972) | no circular orbit | escape; escape | unstable; escape | stable; 162.0°, 37.3, 914 | stable; 99.8°, 32.1, 880 |

«No circular orbit» points launch at the stated fraction of c (u34's rule below the photon orbit); «unstable» circles
leave their radius within the stop (the stream shows the departure, as u34's `plunge` recording does). The 6 M point of
EX2's grid is avoided again (the marginal circle at a = 0).

**Lab part 3 «Frame dragging»** (`lab.dragging`, own atlas): fixed `{speed: 1.1, angle: 0, ghost: "twin", time_units:
"geo"}`; controls spin {0, 0.9} × r₀ {20, 50, 100, 200, 300, 500, 700, 1000} M = **16 points**; stop `{events:
{periapsis: 11}}` (ten orbits of the body; the twin's ten orbits are latched at its own eleventh periapsis); `fps: 2`.
**Instruments**: `radius`, `spin` (readouts of the console), `peri_count`, `fine_scale` (the body's periapsis rays,
0.01°), `fine_scale_twin` (the twin's), `r_peri_scale`, `r_apo_scale` and the twin's (1 M, ±0.5 M). **Columns**:
s_pro, s_retro (the turns after ten orbits), p_pro = 2r_p r_a/(r_p + r_a) and p_retro, p̄ = (p_pro + p_retro)/2,
Δ = (s_retro − s_pro)·π/1800 (rad per orbit), Σ = (s_retro + s_pro)·π/3600, x = 1/p̄, y₁ = Δ·p̄^{3/2}, y₂ = Σ·p̄,
x₃ = p̄^{−3/2}. **Computed for this bench**: 16πa = 45.239 (a = 0.9), 6π = 18.850, the world's exact advances.
**The ways** (*computed* with the fine scale's rounding and `tools.stats.linear_fit`; deterministic, so every student
gets these numbers):

| # | what the student does | what follows | why |
|---|---|---|---|
| K1 | a = 0.9, r₀ ≥ 300 M: y₁ = (Δφ_retro − Δφ_pro)p̄^{3/2} against M/p̄, line | intercept 45.18 ± 0.33 (16πa = 45.24), slope 396 ± 130, χ²/ν 0.03 | right: the frame-dragging term ∓8πa/p^{3/2} doubled by the difference |
| K2 | the difference against p̄^{−3/2}, line through 0 | 46.15 ± 0.13, χ²/ν 3.05 | data precise enough to see the next order (2 % at 300 M) |
| K3 | the mean of the two directions, Σ·p̄ against M/p̄, line | intercept 18.847 ± 0.007 (6π = 18.850), χ²/ν 1.26 | right: the spin cancels in the mean; Schwarzschild's 6π |
| K4 | the prograde orbit alone, Δφ against M/p, line through 0, taken for Einstein's 6πM/p | 17.98 ± 0.07, χ²/ν 843 | wrong: the spin's term is in it (the prograde advance is smaller) |
| K5 | K1 from r₀ = 20 M | intercept 43.64 ± 0.21, χ²/ν 1 040 | an expansion outside its range: at 20 M the difference is 37 % above 16πa/p^{3/2} |
| K6 | a = 0 | the twin's turn equals the body's at every r₀: Δ = 0 | the control: no spin, no dragging |

**Variants**: A «the difference of the two directions» (K1), B «a single direction» (K4), C «the strong field» (from
20 M).

**Basis** (verbatim): EBH ch. 19 «The ring frame is the local rest frame of a ring rider who circles the black hole
with map angular speed»; EBH ch. 17 «The spin of the black hole has a similar effect, a phenomenon sometimes called
dragging of inertial frames.»; Stella, Vietri & Morsink 1999, eq. (2) as quoted in §4.1.

**Task sheet** (EN / RU):

| field | text |
|---|---|
| goal | Measure how the spin of a black hole changes the advance of the periapsis: compare orbits that go round with the spin and against it. / Измерить, как вращение чёрной дыры меняет смещение перицентра: сравнить орбиты, идущие по вращению и против него. |
| bench | A black hole of spin 0 or 0.9; two bodies launched from the same r₀ (20–1 000 M) at 1.1 of the circular speed in the ring frame, one with the spin and one against it; fine scales (0.01°) on both bodies' periapsis rays; radius scales at the periapsis and the apoapsis. / Чёрная дыра со спином 0 или 0,9; два тела, запущенные с одного r₀ (20–1 000 M) со скоростью 1,1 от круговой в кольцевой системе — одно по вращению, другое против; точные шкалы (0,01°) на лучах перицентров обоих тел; шкалы радиусов в перицентре и апоцентре. |
| procedure (one suggestion) | For each r₀ from 300 M read both turns after ten orbits and both orbits' p. Plot the difference of the two advances times p^{3/2} against M/p; plot their mean times p against M/p. Then repeat from 20 M. / Для каждого r₀ от 300 M снимите оба поворота после десяти оборотов и p обеих орбит. Постройте разность двух смещений, умноженную на p^{3/2}, в зависимости от M/p; постройте их среднее, умноженное на p, в зависимости от M/p. Затем повторите с 20 M. |
| record and hand in | the readings with their errors, each fit (model, points, parameters, χ²), your values of 16πa and 6π, and your conclusion. / отсчёты с погрешностями, каждую аппроксимацию (модель, точки, параметры, χ²), полученные 16πa и 6π, свой вывод. |

### 4.6 Watch and what stays

Watch's story is a non-spinning hole of 10 M☉ and stays true (the default spin is 0). The view below 1000 px folds the
Explore readouts beside the plane (V53 (p)).

### 4.7 Not modelled (stated)

Inclined (non-equatorial) orbits — `KerrOrbit` has them, but u34 draws a plane; the interior beyond r₊; the small body's
own spin; the hole's spin changing (a test body). Recorded in STATUS.

---

## 5. u34: radiation reaction of a small mass ratio (E34R, W34b)

### 5.1 The physics and its sources

A body of mass m = qM (q ≪ 1) on a Schwarzschild geodesic loses energy and angular momentum to gravitational waves.
To first order in q and averaged over an orbit (the orbit changes little within a period: the adiabatic regime), the
geodesic's constants change at the orbit-averaged rates of the emitted fluxes. EX2b uses the leading-order (quadrupole)
fluxes of Peters and Mathews, which the engine has (`theories.approx.peters_mathews`, quoting Blanchet, Living Rev.
Relativ. 17, 2 (2014), eqs. (9)–(13)); per unit mass of the small body (μ/M = q/(1 + q)), with a = p/(1 − e²),

    ⟨dE/dt⟩ = −(32/5) q (1 − e²)^{3/2} p⁻⁵ (1 + 73e²/24 + 37e⁴/96),
    ⟨dL/dt⟩ = −(32/5) q (1 − e²)^{3/2} p^{−7/2} (1 + 7e²/8),

the factor in e being «known as the Peters and Mathews (1963) “enhancement” factor» (Blanchet, arXiv:1310.1528v5, the
2024 edition read). The geodesic's constants in (p, e) (`kerr_orbits`, a = 0 closed forms, Schmidt 2002 as quoted
there): E² = ((p − 2)² − 4e²)/(p(p − 3 − e²)), L² = p²/(p − 3 − e²). The rates of (p, e) follow from the Jacobian
∂(E, L)/∂(p, e); it is singular on the separatrix p = 6 + 2e, where the adiabatic evolution ends and the body plunges
on its last geodesic (the transition region of width O(q^{2/5}) around it — Ori and Thorne — is not modelled; stated).

The teaching sources (Exploring Black Holes, ch. 16): «As the two objects orbit, they emit gravitational waves, so the
orbiting objects gradually spiral in toward one another.» and «Newton tells us that as the separation r between the
orbiting masses decreases, their orbiting frequency increases.»

**The size of what is left out** (*computed*, `u34_inspiral.txt`). The leading-order flux is the first term of a
post-Newtonian series; in the test-mass limit the circular-orbit flux to 3.5PN (Blanchet's quasi-circular flux with
ν → 0: 1 − (1247/336)x + 4πx^{3/2} − (44711/9072)x² − (8191/672)πx^{5/2} + [6643739519/69854400 + 16π²/3 − (1712/105)γ_E
− (856/105) ln(16x)]x³ − (16285/504)πx^{7/2}) gives F/F_N = 0.958 at p = 10, 0.936 at 15–20, 0.944 at 30, 0.958 at 50,
0.975 at 100 (and the series itself is unreliable below about 10 M: 1.08 at 3.5PN against 1.27 at 3PN at p = 6). So
the bench's leading-order fluxes are 3–7 % too large wherever the inspiral is watched, and the inspiral times as much
too short; the drawer shows this ratio at the point's p (`peters_mathews.pn_flux_ratio`, below). The exact fluxes
(Teukolsky's equation) and the conservative self-force (an O(q) change of the advance) are research-level and
recorded.

### 5.2 Computed for the design

| quantity | value |
|---|---|
| Peters's decay time with Newton's energy, q = 10⁻³ | the quadrature equals 5p₀⁴/(256q) to the printed digits: 1.953125·10⁵ (p₀ 10), 3.125·10⁶ (20), 1.220703·10⁸ (50) GM/c³ |
| to the ISCO with the GR energy (the same flux) / with Newton's, q = 10⁻³ | 0.527 (p₀ 10), 0.833 (20), 0.951 (50), 0.978 (100), 0.998 (1 000) |
| turns to the ISCO, q = 10⁻³ | 560 (from 10 M), 6 703 (20 M), 81 690 (50 M) |
| eccentric, q = 10⁻² (per radial period) | (p, e) = (20, 0.2): Δp −1.23·10⁻², Δe −1.92·10⁻⁴, the separatrix after 372 initial radial periods at (6.134, 0.066); (12, 0.1): −3.58·10⁻², −4.53·10⁻⁴, 66 periods, (6.145, 0.072); (30, 0.3): −6.18·10⁻³, −9.5·10⁻⁵, 1 133 periods, (6.112, 0.055) |
| the turn period's change, circular, q = 10⁻³ | dP/dt = −7.55·10⁻⁵ at p = 20 (Peters's −(192π/5)q p^{−5/2}: −6.74·10⁻⁵, ratio 1.120), 1.067 at 30, 1.036 at 50, 1.016 at 100; per turn −0.042 M at 20 M (q = 10⁻²: −0.42 M) |

The ratio of the GR rate to Peters's is exact: dE/dp of the circular geodesic gives
Ṗ = −(192π/5) q p^{−5/2} (p − 3)^{3/2}/(p^{1/2}(p − 6)) = −(192π/5) q p^{−5/2}(1 + 3/(2p) + …) with the same flux.

### 5.3 The engine

| function | module (layer) | contract | validity, codes |
|---|---|---|---|
| `adiabatic_rates(p, e, q)` | `theories.approx.inspiral` (new; theories/approx) | (dp/dt, de/dt) from Peters–Mathews' (Ė, L̇) through the exact Jacobian of the Schwarzschild constants (closed-form derivatives, not differences); e = 0 kept exactly circular | q ≪ 1, p > 6 + 2e (`inspiral.separatrix`); ABOUT: «the adiabatic inspiral of a small body: geodesic constants drained by the leading-order quadrupole fluxes»; conflicts: «leading-order flux (the 3.5PN test-mass series differs by 3–7 % at 10–30 M); no conservative self-force; no transition to plunge» |
| `InspiralStream(q, r0, v_r, v_phi)` | `theories.approx.inspiral` | as `orbit_stream.OrbitStream` (the same `advance`, samples, events, plus `separatrix`): the equations of motion of the geodesic in Mino time with (E, L) drained continuously at the averaged rates times dt/dλ (the standard adiabatic scheme: the averages are exact, the oscillation within an orbit is the geodesic's); after the separatrix the geodesic plunge of `OrbitStream` with the last constants, including EX2's proper time to r = 0 | q = 0 is `OrbitStream` exactly; `inspiral.q_range` for q > 0.1 (the averaging no longer holds: the orbit changes by more than its period's share) |
| `pn_flux_ratio(x)` | `theories.approx.peters_mathews` (extended) | F/F_N of the circular test-mass flux to 3.5PN (the coefficients above, with their source) — a stated error estimate, not used in the evolution | x = M/p ≤ 1/6 |
| `circular_pdot(p, q)` | `theories.approx.inspiral` | the closed form of §5.2 | p > 6 |

### 5.4 Tests (E34R)

- With Newton's energy E = −1/(2p) in place of the geodesic's, `adiabatic_rates` integrated from p₀ gives Peters's
  5p₀⁴/(256q) (`peters_mathews.coalescence_time`, e₀ = 0) to 10⁻⁹, and for e₀ > 0 Peters's a(e) relation to 10⁻⁸.
- The circular GR inspiral time against the quadrature ∫ (dE/dp)/F dp to 10⁻⁸ (§5.2's values).
- In the weak field (p ≥ 10⁴) the GR rates of (p, e) against Peters's da/dt, de/dt mapped to (p, e), to 10⁻³ relative
  (the GR corrections are O(1/p)).
- `InspiralStream` over one radial period: the change of (E, L) equals the averaged flux times T_r to 10⁻⁶ of the
  change; q = 0 reproduces `OrbitStream` to 10⁻¹².
- `pn_flux_ratio` against the series evaluated with `mpmath` at 50 digits.

### 5.5 The world (W34b, inspiral part)

**Schema**: `q` (mass ratio of the body, 0 = a test body; group «Body»; values 0 … 0.1 live; the screens use 0,
10⁻³, 10⁻², 3·10⁻²), not modified physics (radiation reaction is GR's own; the approximation is named in the drawer).
Measurables: `p_osc`, `e_osc` (the osculating geodesic's), `P_turn` (the coordinate time of the latest turn, latched
at each turn, division 0.001 GM/c³), `flux_ratio_pn` (§5.1), `t_separatrix`. Overlays: the plots p(t) and e(t), the
separatrix line p = 6 + 2e on a (p, e) plot.

**Explore «Inspiral»** (`inspiral`): controls q {10⁻³, 10⁻², 3·10⁻²} × start {circle at 10, 15, 20 M; speed 1.1 at
10, 15, 20 M} = **18 points**; stop at the horizon (after the plunge); about 200 frames per point at a speed chosen
per point (the whole inspiral in 25 played seconds), the trail drawn for the last two turns of each frame and the plots
for the whole history. What changes visibly (*computed*, §5.2): q = 10⁻³ from 10 M spirals in over 560 turns, from
20 M over 6 703; with q = 3·10⁻² from 10 M in about 19 turns (q times shorter), the averaging still holding; eccentric
starts circularise (e from 0.1–0.3 to 0.055–0.072 at the separatrix) and plunge from p ≈ 6.11–6.15.

**Lab part 4 «The inspiral»** (`lab.inspiral`, own atlas): circular starts; controls q {0, 10⁻³, 10⁻²} × r₀ {20, 30,
50, 100, 200} M = **15 points**; stop at the eleventh turn. **Instruments**: `radius`, `q` (readouts), `turns`,
`period_turn` (the latched turn period, 0.001 GM/c³, ±0.0005), `clock_far` (latched at each turn, 0.1 GM/c³).
**Columns**: P₁, P₁₁, t₁, t₁₁, Ṗ = (P₁₁ − P₁)/(t₁₁ − t₁), x = r₀^{−5/2}, y = Ṗ r₀^{5/2}, z = M/r₀. **Computed for this
bench**: −(192π/5)q and the exact GR ratio (p − 3)^{3/2}/(p^{1/2}(p − 6)); the flux ratio of §5.1. **The ways**
(*computed* with the division's rounding and `linear_fit`):

| # | what the student does | what follows | why |
|---|---|---|---|
| I1 | q = 10⁻², r₀ ≥ 50 M, Ṗ against r₀^{−5/2}, line through 0 | slope −1.2439 ± 0.0077 against −(192π/5)q = −1.2064 (ratio 1.031), χ²/ν 244 | the GR energy's 1 + 3/(2p) is visible at this precision |
| I2 | the same data, y = Ṗ r₀^{5/2} against M/r₀, line | the intercept → −(192π/5)q, the slope ≈ 1.5 × that (the exact ratio's expansion) | right: Peters's law as the weak-field limit |
| I3 | from r₀ = 20 M, line through 0 | ratio 1.100, χ²/ν 1.6·10⁴ | the strong field |
| I4 | q = 10⁻³ | the same law ten times smaller; from 50 M slope ratio 1.030, χ²/ν 2.96 (the readings' rounding matters more) | the law is linear in q |
| I5 | q = 0 | Ṗ = 0 at every r₀ | a test body does not radiate (the control) |
| I6 | the turn clock of 0.1 GM/c³ instead of the 0.001 one, q = 10⁻³, r₀ = 100 M | ΔP over ten turns 0.077 M < one division: Ṗ reads 0 or 0.1/Δt | too coarse an instrument |

**Variants**: A «Peters's law» (I2), B «the strong field» (I3), C «a smaller mass ratio» (I4).

**Basis** (verbatim): EBH ch. 16 «As the two objects orbit, they emit gravitational waves, so the orbiting objects
gradually spiral in toward one another.»; Blanchet: «is known as the Peters and Mathews (1963) “enhancement” factor».

**Task sheet** (EN / RU):

| field | text |
|---|---|
| goal | Measure how fast the period of a circular orbit shrinks when the orbiting body radiates gravitational waves, and compare it with Peters's law. / Измерить, как быстро уменьшается период круговой орбиты, когда тело излучает гравитационные волны, и сравнить с законом Питерса. |
| bench | A black hole of 10 M☉ and a small body of mass ratio q (0, 10⁻³ or 10⁻²) on a circular orbit at r₀ from 20 to 200 M; a turn clock latched at each turn (0.001 GM/c³) and the distant observer's clock. The radiated fluxes are the leading order (Peters and Mathews); the drawer gives the size of the next orders. / Чёрная дыра в 10 M☉ и небольшое тело с отношением масс q (0, 10⁻³ или 10⁻²) на круговой орбите при r₀ от 20 до 200 M; часы оборота, фиксируемые на каждом обороте (0,001 GM/c³), и часы далёкого наблюдателя. Излучаемые потоки — в главном порядке (Питерс и Мэтьюз); в справочной панели указана величина следующих порядков. |
| procedure (one suggestion) | For each r₀ read the period of the first and of the eleventh turn and the time between them; compute dP/dt; plot it against r₀^(−5/2); then plot dP/dt · r₀^(5/2) against M/r₀. / Для каждого r₀ снимите период первого и одиннадцатого оборотов и время между ними; вычислите dP/dt; постройте его в зависимости от r₀^(−5/2); затем постройте dP/dt · r₀^(5/2) в зависимости от M/r₀. |
| record and hand in | the readings, each fit (model, points, parameters, χ²), your value of 192π/5 and of q, and your conclusion. / отсчёты, каждую аппроксимацию (модель, точки, параметры, χ²), полученные 192π/5 и q, свой вывод. |

### 5.6 Watch, sizes, what is not modelled

Watch's story has q = 0 and stays true. Sizes (*estimate*, from u34's measured 0.41 kB per frame with trails u16):
Explore «Inspiral» 18 × 200 frames ≈ 1.5 MB; part 4 15 points of eleven turns at fps 4 (circles, 20 kB each as part
1's) ≈ 0.3 MB. Not modelled (stated, recorded): the exact (Teukolsky) fluxes; the conservative self-force; the
transition to plunge; Kerr inspirals (the Jacobian of `KerrOrbit`'s constants exists, but no published Kerr inspiral was read
for this design to test one against: §12 item 2); the hole's growth by the absorbed flux.

---

## 6. u35: finite Gaussian beams and their shifts (E35G, W35b)

### 6.1 The physics and its sources

A beam is not a plane wave: each of its plane-wave components meets the surface at its own angle and in its own plane
of incidence and is reflected with its own r_s, r_p. At total reflection the phase of r depends on the angle, which
shifts the reflected beam along the surface (Goos–Hänchen, GH); the polarisation-dependent geometric phases of the
components shift it sideways (Imbert–Fedorov, IF). Sources (Appendix B):

- Aiello & Woerdman, «Role of beam propagation in Goos–Hänchen and Imbert–Fedorov shifts», Opt. Lett. 33, 1437 (2008),
  arXiv:0804.1895 (read in its LaTeX source): the centroid of the reflected Gaussian beam, in units of 1/k,
  ⟨X_r⟩ = (ϕ_P R_P² a_P² + ϕ_S R_S² a_S²)/(R_P² a_P² + R_S² a_S²) − (Z_r/Λ)(ρ_P R_P² a_P² + ρ_S R_S² a_S²)/(…) and
  ⟨Y_r⟩ = −(a_P a_S cot θ_i/(R_P² a_P² + R_S² a_S²)){[(R_P² + R_S²) sin η + 2R_P R_S sin(η − φ_P + φ_S)] −
  (Z_r/Λ)(R_P² − R_S²) cos η}, with r_A = R_A exp(iφ_A) (φ_A the phase), f_P = a_P, f_S = a_S exp(iη),
  ρ_A = Re(∂ ln r_A/∂θ_i), ϕ_A = Im(∂ ln r_A/∂θ_i) (the source's \phi_A and \varphi_A), Λ = kL the Rayleigh range
  (their eqs. (GH) and (IF), rendered from the LaTeX); «when $Z_r=0$, Eq. (\ref{GH}) is a straightforward
  generalization of the well known Artmann formula».
- Bliokh & Aiello, «Goos–Hänchen and Imbert–Fedorov beam shifts: an overview», J. Opt. 15, 014001 (2013),
  arXiv:1210.8236: «The angular shifts depend on the beam waist and vanish in the paraxial limit w0 → ∞, whereas the
  spatial shifts are independent of the beam profile.» (the PDF's text layer garbles the symbols: «w0   »), and on the
  critical angle: «the situation is more complicated for the near-critical incidence, where the theoretical and
  experimental results are still far from good agreement.» and «we have found that the previously reported
  measurements of the IF shift near the critical angle [35,38,44,47,49] have values about 1.5 times larger than those
  predicted by the Schilling formulae (3.20).»
- Artmann's closed form (Ann. Phys. 2, 87 (1948), not read: German, paywalled) is used as derived here from the phase
  of the engine's r: for n = n₂/n₁ < sin θ, dφ_s/dθ = −2 sin θ/√(sin²θ − n²) and dφ_p/dθ = dφ_s/dθ ·
  n²/((1 + n²) sin²θ − n²), the beam-perpendicular shifts D = −(1/k₁) dφ/dθ; both checked against the engine's
  Fresnel phases by finite differences to the printed digits (*computed*, below).

### 6.2 Computed for the design (`u35_beam_shifts.txt`; N-BK7 at 632.8 nm, n₁ = 1.515089, θ_c = 41.3019°, 1/k₁ = 66.47 nm)

| θ (°) | D_s (nm) Artmann = engine | D_p (nm) | D_p − D_s | IF, σ⁺ (nm) | IF, linear 45° (nm) |
|---|---|---|---|---|---|
| 41.5 | 1 504.28 | 3 365.74 | +1 861.47 | −148.8 | — |
| 42 | 808.72 | 1 700.74 | +892.02 | −142.89 | −26.09 |
| 45 | 370.55 | 572.05 | +201.51 | −117.78 | −42.26 |
| 50 | 261.92 | 280.47 | +18.55 | −94.43 | −40.22 |
| 60 | 205.35 | 139.54 | −65.81 | −67.35 | −25.17 |
| 70 | 186.78 | 97.79 | −88.99 | −45.35 | −11.75 |
| 80 | 179.13 | 81.57 | −97.56 | — | — |

(σ⁻ gives the opposite IF shift; for circular light the closed form reduces to ∓(cot θ/k₁)(1 + cos(φ_p − φ_s)), the
same numbers.)

**The vectorial angular spectrum** (route 3 of the script: each component of a Gaussian beam of waist w₀ at the
interface, made transverse as Aiello & Woerdman's eq. (70), reflected with its own r_s, r_p in its own plane of
incidence, the centroid of the reflected transverse field from x = i∂/∂κ): it agrees with the closed forms to 0.28 %
at every angle from 42° to 60° for w₀ = 20 µm (k₁w₀ = 301) and 100 µm (1 504) — e.g. 45°: s 369.83 / 369.52 nm against
370.55, IF −117.47 against −117.78 — and the 0.28 % is the check's own error: the central difference of a Gaussian
spectrum with step h has the relative error −(hw₀)²/8 = −0.0028 at hw₀ = 0.15, derived and matching (E35G's
spectral derivative removes it). **Near the critical angle** the closed forms diverge and the finite beam does not:

| θ (°) | w₀ 20 µm: s, p (nm), R_s, R_p | w₀ 100 µm: s, p (nm), R_s, R_p |
|---|---|---|
| 41.0 (below θ_c) | 314, 1 076; 0.705, 0.458 | 0, 0; 0.682, 0.411 (the whole spectrum partially reflected: no spatial GH) |
| 41.3 | 1 461, 3 723; 0.890, 0.787 | 3 013, 7 344; 0.944, 0.882 |
| 41.5 | 1 578, 3 626; 0.974, 0.947 | 1 523, 3 409; 1.000, 1.000 (Artmann 1 504, 3 366) |

The angular half-width of the spectrum is 2/(k₁w₀) = 0.38° for 20 µm and 0.076° for 100 µm: the narrower the beam,
the farther from θ_c its components straddle the critical angle.

**Counting photons on an imaging position-sensitive detector.** The intensity profile at the waist has a standard
deviation w₀/2 per axis, so N photons locate the centroid to w₀/(2√N): 35 nm for w₀ = 100 µm and 2·10⁶ photons (10 s
at the benches' 2·10⁵ s⁻¹), 7 nm for 20 µm. At 45° the s–p difference (201.5 nm) is 4.0σ with 100 µm and 20σ with
20 µm; at 60° (−65.8 nm) 1.3σ and 6.6σ.

### 6.3 The engine (E35G)

| function | module (layer) | contract | validity, codes |
|---|---|---|---|
| `gaussian_spectrum(w0, k, jones, kappa_grid)` | `core.optics.beam_reflection` (new, core) | the vector angular spectrum of a Gaussian beam with its waist at the interface, transverse by Aiello & Woerdman's construction | paraxial to O(1/(kw₀)²) in the construction; `beam.waist_small` for k w₀ < 30 |
| `reflect(ns, ds, lam, theta0, w0, jones, z_r=0.0, n_kappa=…, derivative="spectral")` | `beam_reflection` | every component through `interfaces.stack` (so coatings, metals and absorbing incidence work as for plane waves), the reflected transverse field, its centroid (x_r, y_r) at the waist plane and at distance z_r, the reflected power fraction, the s and p parts | exact for the given beam within the grid's band (as `angular_spectrum`'s contract); the derivative spectral (no h² error) |
| `artmann_shift(n1, n2, theta, pol)` | `beam_reflection` | the closed forms of §6.1 | total reflection only (`beam.not_tir`) |
| `aiello_woerdman_shift(ns, ds, lam, theta, jones, z_r, w0)` | `beam_reflection` | eqs. (GH), (IF) with ∂ ln r/∂θ from `interfaces` by complex-step differentiation | first order in 1/(kw₀); diverges at θ_c and (IF) at Brewster's angle: the function says so (`beam.closed_form_diverges`) |
| `curved_face_abcd(radius, n_out, n_in)` | `beam_reflection` | the in-plane ray matrix of refraction at the D-shaped block's curved face, applied to the Gaussian beam's q parameter (astigmatic: the face is a cylinder) | paraxial; the block of u35 (25 mm) — closes the focusing part of V53 (ah) |
| `internal_transmittance(material, lam_nm, d_mm)` | `core.optics.materials` (extended) | τᵢ = exp(−4πκd/λ) from `index`'s κ | SCHOTT's printed τᵢ(10 mm), τᵢ(25 mm) — closes V53 (ag); u35's `bench.block_crossing` calls it |

ABOUT of the new module: «the reflection of a finite Gaussian beam: its spatial and angular Goos–Hänchen and
Imbert–Fedorov shifts by the vectorial angular spectrum, with the closed forms of Artmann and of Aiello and Woerdman as
references»; conflicts: «near the critical angle the measured IF shifts reported in the literature are about 1.5
times the Schilling formula (Bliokh & Aiello 2013): not resolved by theory; the beam's centroid is defined by the
transverse field (the Poynting flux's centroid differs at O(1/(kw₀)²))».

### 6.4 Tests (E35G)

- Route 3 against Artmann's closed form (s, p) and Aiello & Woerdman's (IF for σ±, linear 45°, elliptical) at
  θ ∈ [42°, 80°], k₁w₀ ≥ 300, to 10⁻⁴ relative (spectral derivative); against the 1/(kw₀) convergence as w₀ grows.
- Partial reflection from air on N-BK7: the angular GH shift −(Z_r/Λ)ρ against route 3 at Z_r = 2Λ, and the spatial IF
  (spin Hall) shift near Brewster's angle.
- Total reflection conserves power: R = 1 to 10⁻¹² away from θ_c; σ⁺ and σ⁻ mirror each other exactly.
- The engine's `interfaces` derivatives by complex step against finite differences.
- `curved_face_abcd` against an exact ray trace of paraxial rays through the cylinder (`theories.approx.ray_optics`)
  to 10⁻⁶; `internal_transmittance` against SCHOTT's printed τᵢ (the data files E35 part 2 already holds).

### 6.5 The world (W35b): Explore «Beam shifts»

**The set-up**: N-BK7 «inside» as on the bench (the D-shaped block of 25 mm, the beam entering its curved face along a
radius and meeting the flat face from inside), a He–Ne beam focused so that its waist lies on the flat face (the
source's lens chosen with the curved face's `curved_face_abcd`; at total reflection the spatial shifts do not depend
on the focus, §6.1); an imaging position-sensitive detector: a lens images the flat face onto a quadrant detector at
magnification 1 (an ideal imaging lens: a stated idealisation; any real magnification scales s and p alike and is a
calibration), photons counted one by one, each landing where the reflected beam's intensity puts it (the Born rule),
2·10⁵ s⁻¹ with the SPCM-AQRH-14's efficiency and dark counts (the bench's detector).
**Controls**: θ {41.0, 41.3, 41.5, 42, 43, 45, 50, 55, 60, 70}° × polarisation (compound: s, p, σ⁺, linear 45°) ×
waist w₀ {20, 100} µm = **80 points**, 10 s of world time each (2·10⁶ photons).
**Overlays**: the reflected spot (an image of the intensity, u8), the geometric reflection point, the centroid with
its error bars, the closed forms' positions (where they apply), the photon hits (a histogram).
**Readouts**: the shift along the surface (GH) ± σ, the transverse shift (IF) ± σ, R, and the closed forms as their
references (none below θ_c).
**What changes visibly** (*computed*, §6.2): s and p shifts of 0.1–3.4 µm, growing towards θ_c; p shifted more than s
below 51.17° and less above it (D_p = D_s where sin²θ = 2n²/(1 + n²)); σ⁺ moves the spot sideways by −0.15 to −0.05 µm, linear
45° light by up to −0.04 µm; at 41.3° the 100 µm beam shifts by 3.0 µm (s) and 7.3 µm (p), the 20 µm beam by less, and
at 41.0° the 100 µm beam not at all while the 20 µm one does — the finite beam's spectrum straddles θ_c.

**Why no Lab part in EX2b**: the experiments that measure these shifts modulate the polarisation and detect the
centroid's difference with a lock-in amplifier (a chain of devices whose data sheets were not read for this design);
a bench of that chain is recorded in STATUS for a later batch, with this Explore's engine ready for it.

**Tabs**: u35 then has six (Watch, Boundary, Coatings, Polarisation, Beam shifts, Lab work); framework F3-1 (§7) folds
the Explore screens into a select below 1000 px and at six tabs in Russian at 1280 px (EX2 §9's stated fallback).

### 6.6 Sizes, Watch, what is not modelled

80 points × about 15 kB (the spot image u8 64 × 64 shared per θ and w₀ through the pool, the hit histogram, readouts)
≈ **1.2 MB** *estimate*; u35 11.2 → 12.4 MB. Watch's story is about counting photons at a surface and stays true. Not
modelled (stated): the IF shift's near-critical disagreement in the literature (above); the ghost reflection of V53
(ah) (still followed only as a drawer value); the polarisation-modulation and lock-in chain (recorded).

---

## 7. Framework changes (step F3, small)

| item | what | owner files |
|---|---|---|
| F3-1 | the Explore screens fold into a select («Explore: Boundary ▾») when a world has more than five tabs at the viewport's width (u35's six; u34's Watch, Explore, «Spinning hole», «Inspiral», Lab work are five) or below 1000 px for any world with two or more Explore screens; `demo_screens.mjs` checks the select at 390 and 1280 px in EN and RU | `player/js/demo.js`, `player/js/explore.js`, `player/assets/demo.css`, `tests/browser/demo_screens.mjs`, the framework's msgids |
| F3-2 | a readout of a measurable given as its base-10 logarithm (`"log10": true` in `measurables`), written «10^−149.9»: u37's p-values reach below the double's 10⁻³⁰⁸ when V = 1 (EX2's F11 did it for the fit's p) | `player/js/explore.js`, `player/js/lab.js`, `server/lfviz/registry.py` (`_check_measurables`), `player/js/tests/**` |

Not needed: a counted stop on a measurable — u37's part 5 stops on the world's own event «N_χ reached» (the world knows
its target from the set-up), the existing `{events: {…}}` stop (EX2 §5 F2). u34's twin is an ordinary measurable.

## 8. Atlases and budgets (`RULES.md` §10: 12 MB per world as the target)

| world | new screens and grids | new size (*estimate*) | world total |
|---|---|---|---|
| u34 | Explore «Spinning hole» 70 points (fps 5, two radial periods: about 33 kB each from 0.41 kB per frame); Lab «Frame dragging» 16 points (ten orbits with the twin, fps 2: about 128 kB each as part 2's 13 points of 1.67 MB); Explore «Inspiral» 18 × 200 frames; Lab «The inspiral» 15 points | 2.3 + 2.0 + 1.5 + 0.3 = 6.1 MB | 5.9 → **12.0 MB** (at the target; the frame-dragging part at fps 1.5 brings it to 11.5 MB if the rebuild measures more) |
| u35 | Explore «Beam shifts» 80 points | 1.2 MB | 11.2 → **12.4 MB** (0.4 MB over: accepted with its reason — six screens of real optics — as EX2 accepted 12.9 MB, or the beam pictures pooled per (θ, w₀) bring it under) |
| u37 | Lab part 5 54 points | 1.1 MB | 9.75 → **10.9 MB** |

The site grows by about 8.4 MB. CPU of the builds: u34 +1 min (the Kerr streams are closed-form-checked integrations
as cheap as Schwarzschild's), u35 +1 min (80 angular spectra of 161² components and 2·10⁶ photon draws), u37 +2 min.

## 9. Tests (summary)

Engine: §2.5 (E37P), §3.4 (E37M), §4.4 (E34K), §5.4 (E34R), §6.4 (E35G) — each function against a closed form or a
second method, the published numbers to their printed digits. Worlds: each way of §2.6, §4.5, §5.5 asserted on the
built atlas (seed 1) and checked on seeds 2–4 (`tests/test_u3x_screens.py`), the stochastic ones stated as hypotheses
until then (`AGENTS.md` rule 11); the drawer rows of every stated idealisation present (a test lists them); the
browser checks of F3-1 and the new screens in EN and RU at 1280 and 390 px.

## 10. Implementation plan

Every agent works in Docker (`--memory` ≤ 8g, `LFPHYS_NO_GPU=1`, containers named `lf-ex2b-<step>-*`), on its own
private port (never 8479, never the container `lf-viz`), stops containers by name (never `pkill -f` or `pgrep -f`),
puts no e-mail address or personal identifier in any external request, and keeps its notes in the scratchpad. The
engine steps share only `lfphys/locales/*.json` and `lfphys/README.md`'s catalogue rows (load-merge-sorted-write right
before writing, as in EX2).

| step | agents | owns (only these files) | after | done when | agent-days |
|---|---|---|---|---|---|
| **E37P** pulsed devices | 1 | `lfphys/lfphys/theories/models/photodetector.py` (`DEVICES`, `SOURCES`, the window and trial functions, `pair_slots` with pulses and thermal pairs), `lfphys/lfphys/tools/bell_stats.py` (`slot_probabilities`' pair law, `gisin_slot_table`, `heralding_efficiency`, per-side thresholds), `lfphys/tests/test_photodetector.py`, `lfphys/tests/test_bell_stats.py`, `lfphys/tests/test_bell_pulsed.py` (new) | now | §2.5 passes; the published numbers reproduced | 2 |
| **E37M** p-values | 1 | `lfphys/lfphys/tools/bell_pvalues.py` (new: a module of its own so that it runs beside E37P; §3.4's functions), `lfphys/tests/test_bell_pvalues.py` (new) | now | §3.4 passes; the Hoeffding finding reproduced in the test (documented, not asserted as a bug) | 1 |
| **E34K** Kerr orbits | 1 | `lfphys/lfphys/core/gravity/kerr_orbits.py` (the ring frame and the launch), `lfphys/lfphys/core/gravity/kerr_orbit_stream.py` (new), `lfphys/tests/test_kerr_orbits.py`, `lfphys/tests/test_kerr_orbit_stream.py` (new) | now | §4.4 passes | 2 |
| **E34R** inspiral | 1 | `lfphys/lfphys/theories/approx/inspiral.py` (new), `lfphys/lfphys/theories/approx/peters_mathews.py` (`pn_flux_ratio`), `lfphys/tests/test_inspiral.py` (new), `lfphys/tests/test_peters_mathews.py` | now | §5.4 passes | 2 |
| **E35G** beams | 1 | `lfphys/lfphys/core/optics/beam_reflection.py` (new), `lfphys/lfphys/core/optics/materials.py` (`internal_transmittance`), `lfphys/tests/test_beam_reflection.py` (new), `lfphys/tests/test_materials.py` | now | §6.4 passes | 3 |
| **F3** framework | 1 | as §7 | now | the framework's suites and browser checks pass | 0.5 |
| **W37b** | 1 | `visualizations/u37_bell_test/**` | E37P, E37M, F3 | part 5's ways measured and asserted; V53 (aj), (ak), (f) closed in the world; atlases within budget | 2 |
| **W34b** | 1 | `visualizations/u34_orbits/**` | E34K, E34R, F3 | the two Explore screens and parts 3–4 built, ways asserted | 3 |
| **W35b** | 1 | `visualizations/u35_optics_bench/**` | E35G, F3 | «Beam shifts» built; `block_crossing` calls `internal_transmittance` | 1.5 |
| **I** integration | the lead | `visualizations/RULES.md` (§10: the pulsed counting, the log readout, the select of screens), `STATUS.md` (V53 items closed or narrowed, a new V54 for EX2b's open items), `lfphys/PLAN.md`, `lfphys/LAYERS.md` §3 (the new modules), `lfphys/README.md` and the visualizations' READMEs (EN, RU) and their catalogue, `docs/images/`, this design (notes after the implementation) | the worlds | the full suites green; the site built and checked locally; the browser checks in EN and RU | 1 |
| reviews **R3-E**, **R3-F**, **R3-P**, **R3-W** | 4 (none an author) | `reviews/2026-xx-xx_EX2b_*` | I | as EX2 §8's four reviews; R3-E reproduces every engine number of this design and examines §3.3's Hoeffding finding | 2 |
| processing | 2–3 (none a reviewer) | per finding, `RESPONSE_*.md` | the reviews | every finding fixed or rejected with its evidence | 3 |
| **total** | | | | | **22** |

Order: E37P, E37M, E34K, E34R, E35G and F3 together now (disjoint files); W37b, W34b, W35b as their steps land; then I;
then the four reviews and their processing; then the report to the owner (in Russian, with the status per item and
the links on the local server). The site is deployed only on the owner's go.

## 11. STATUS V53: what EX2b closes

| item | EX2b | by |
|---|---|---|
| (a) Kerr orbits | closed | E34K, W34b |
| (b) radiation reaction | closed (leading-order fluxes, stated; the exact fluxes and the self-force recorded anew) | E34R, W34b |
| (c) finite beams, GH and IF | closed (Explore; a Lab part recorded) | E35G, W35b |
| (d) p-values without i.i.d. | closed | E37M, W37b |
| (e) real devices spoil J | closed: part 5 with the published devices; part 4's «none» stays named | E37P, W37b |
| (f) Gisin and Gisin's slot table in the world | closed | E37P, W37b |
| (aj) the timed check's power | closed: a statistic aimed at η and N_TIME 4·10⁵ (resolves a 5 % efficiency error at about 3.8σ, *estimate*) | W37b |
| (ak) `st_loc` with fixed settings | closed | W37b |
| (ag) `materials.internal_transmittance` | closed | E35G, W35b |
| (ah) ghost and focusing | narrowed: the focusing (`curved_face_abcd`); the ghost stays a drawer value | E35G, W35b |
| (p) u34's phone readouts | closed (W34b touches the view) | W34b |
| (h), (j), (l), (m), (n), (q)–(t), (u), (v), (y), (ac), (ae), (al), (am) | not in EX2b (each for its reason in V53) | — |

## 12. Decisions made on the owner's standard, and the two items for the owner

**Decided here** (each by «strict real physics»; none is a simplification of what the bench shows):

1. Part 5 is new rather than part 4 changed: the continuous source with silicon detectors is a real set-up whose
   failure the student should see; the pulsed set-ups are the real ones that succeeded.
2. The pair probabilities are derived from the published singles (§2.2), not the quoted round values: with the quoted
   ones the engine contradicts the published singles by 25 % (Vienna) and 30 % (Boulder).
3. The bench's p-value is the binomial martingale bound at a fixed N_χ; Giustina's Hoeffding bound is shown as
   published with §3.3's finding.
4. The Kerr launch is in the ring frame (the only local frame that exists everywhere the orbits do, as Exploring Black
   Holes argues); at a = 0 it is u34's static frame.
5. The inspiral uses the leading-order fluxes the owner approved; their error is computed at every point from the
   3.5PN series and shown, not hidden.
6. The beam-shift detector is an imaging position-sensitive detector counting photons with the bench's real detector;
   the imaging lens is ideal (stated).
7. The SPCM-NIR is offered only where its data sheet covers the wavelength (810 nm).

**For the owner** (truly open; my recommendation first):

1. **Vienna's source visibility.** The paper gives «visibilities of over 99%»; with V = 0.99 the bench's J is 2.2 times
   the measured 7.27·10⁻⁶ and its p-value far smaller than the published one; V ≈ 0.984 (a Werner admixture)
   reproduces the measured J. *Recommendation*: keep the quoted 0.99 (a value from the source) and show the measured
   J and the V that would reproduce it in the drawer; a fitted V would be a value from our model, not from the paper.
2. **Kerr inspirals.** E34R is Schwarzschild-only in EX2b; a Kerr inspiral with the same leading-order fluxes needs
   only the Jacobian of `KerrOrbit`'s constants, but no published Kerr inspiral was read to test it against.
   *Recommendation*: record it (STATUS) and do it with the exact fluxes when a source with tabulated Teukolsky fluxes is
   chosen.

## 13. The audit: what EX2b still does not model

| # | where | what | status |
|---|---|---|---|
| 1 | u37 | the number of modes of the pair sources (Poisson used; thermal bracket 1 % of J) | **stated** in the drawer |
| 2 | u37 | Vienna's background with the laser on (only «< 1 per second» blocked is given) and the visibility as a Werner admixture | **stated**; §12 item 1 |
| 3 | u37 | the TES's timing jitter (not given; not needed without a coincidence window); Alice's MoSi detector at Boulder taken as the WSi one | **stated** |
| 4 | u37 | the settings' predictability (Giustina's ε 2.4·10⁻⁴, Shalm's 3·10⁻³) enters the p-values as published; the random-number generators themselves are not simulated (EX2 §11 item 16) | **justified** (as EX2) |
| 5 | u37 | the prediction-based-ratio p-value (Zhang, Glancy, Knill) | **record** |
| 6 | u37 | the Hoeffding bound with a random M (§3.3) | **finding**, for R3-E |
| 7 | u37 | a real spin read-out (V53 (h)); the optimal local model (V53 (j)) | **record** (unchanged) |
| 8 | u34 | inclined Kerr orbits; the interior beyond r₊ of a spinning hole | **record** (the stream stops above r₊, stated) |
| 9 | u34 | the exact (Teukolsky) fluxes; the conservative self-force; the transition to plunge; Kerr inspirals; the hole's growth | **record**; the flux error shown per point |
| 10 | u35 | the near-critical IF disagreement reported in the literature | **stated** (ABOUT's conflicts) |
| 11 | u35 | the ideal imaging lens of the beam-shift detector; the polarisation-modulation and lock-in chain of real GH experiments | **stated**; a Lab part **record** |
| 12 | u35 | the ghost reflection (V53 (ah)) | **record** (unchanged) |

---

## Appendix A. Computations made for this design (2026-11-27)

Docker image `lfphys-viz`, CPU, `LFPHYS_NO_GPU=1`, `--memory=4g`, containers `lf-ex2b-d-u37a`, `-u37b`, `-u34k`,
`-u34kb`, `-u34r`, `-u35a`, `-e37m`, `-e37h`, the repository mounted read-only at HEAD 3ddc6af, e.g.

    docker run --rm --name lf-ex2b-d-u37b --memory=4g -e LFPHYS_NO_GPU=1 \
      -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys --user "$(id -u):$(id -g)" \
      -v "$PWD":/lf:ro -v <out>:/out -w /lf lfphys-viz \
      python lfphys/sources/explore_EX2b_2026-11-27/u37_bench.py /out/u37_bench.txt

| script (in `explore_EX2b_2026-11-27/`) | what it computes | output |
|---|---|---|
| `u37_pulsed.py` | the one-detector trial table against `bell_stats.slot_probabilities`; Giustina's J, the angle order, the best state, the thermal bracket, the Werner visibility; the paper's counts' J, i.i.d. z and Hoeffding p (S12)–(S17); Shalm's J and Table I's p-values; the threshold 0.7265; the wrong ways | `u37_pulsed.txt` |
| `u37_bench.py` | Table S-II against the engine; the pair probabilities from the published singles; part 5's grid and ways; the window and jitter ways; the stopping point chosen after looking | `u37_bench.txt` |
| `e37m_martingale.py` | the exact supremum over local models with memory against Shalm's binomial and Giustina's Hoeffding bounds (small samples); Table I's p-values; Giustina's counts with the binomial bound | `e37m.txt` |
| `e37m_hoeffding_scan.py` | the same for Giustina's bound in 40–320 trials | `e37m_hoeffding.txt` |
| `u34_kerr.py` | the ring frame against Exploring Black Holes' Table 19.1; ISCOs, photon orbits, ring speeds; the epicyclic limit; the launch grid; the frame-dragging series | `u34_kerr.txt` |
| `u34_kerr_bench.py` | Explore «Spinning hole»'s grid; Lab «Frame dragging»'s ways with the fine scale's rounding and `linear_fit` | `u34_kerr_bench.txt` |
| `u34_inspiral.py` | Peters's time; the GR-energy inspiral; the 3.5PN flux ratio; eccentric inspirals; dP/dt; Lab «The inspiral»'s fits | `u34_inspiral.txt` |
| `u35_beam_shifts.py` | Artmann against the engine's Fresnel phases; Aiello & Woerdman's IF; the vectorial angular spectrum near and away from θ_c | `u35_beam_shifts.txt` |

`sources_checked.txt` lists every downloaded text with its URL and sha256 (the texts themselves are not kept in the
repository).

## Appendix B. Sources checked for this design

Each file was downloaded into its own scratch folder (no e-mail address or personal identifier in the requests),
converted with `pdftotext` (LaTeX sources read directly), and every quotation above was found in the text (line breaks
removed; where the text layer garbles mathematics the design says so and renders the formula from the source's
structure).

| source | file | sha256 (first 16) | used for |
|---|---|---|---|
| M. Giustina et al., «Significant-loophole-free test of Bell's theorem with entangled photons», PRL 115, 250401 (2015) | `arxiv.org/pdf/1511.03190v2` | f2eea302004982f4 | §2.1–§2.3, §3 |
| the same, supplemental material (arXiv ancillary file, dated 2015-12-20) | `arxiv.org/src/1511.03190v2/anc/supplemental_material_Vienna_20151220.pdf` | a44ad4c28a7d4cb6 | the TES, the trials, the counts (S2)–(S6), the Hoeffding analysis (S8)–(S17), the singles (S18) |
| M. Giustina et al., «Bell violation using entangled photons without the fair-sampling assumption», Nature 497, 227 (2013) | `arxiv.org/pdf/1212.0533` | f439d2ba754d21e8 | the TES «free of dark counts» |
| L. K. Shalm et al., «A strong loophole-free test of local realism», PRL 115, 250402 (2015) | `arxiv.org/pdf/1511.03189v2` | e4f16a8d1ea736ca | §2.1–§2.3, Table I, §3 |
| the same, supplementary material (arXiv ancillary file) | `arxiv.org/src/1511.03189v2/anc/LHFSupplementary.pdf` | 61f6d34c0347fea9 | the binomial method (S1)–(S4), the stopping criteria, Table S-II, the MoSi and WSi detectors |
| F. Marsili et al., «Detecting single infrared photons with 93% system efficiency», Nature Photonics 7, 210 (2013) | `arxiv.org/pdf/1209.5774` | f76f0a28687069e2 | the SNSPD's dark counts, jitter, reset time |
| A. E. Lita, A. J. Miller, S. W. Nam, Opt. Express 16, 3032 (2008) | `opg.optica.org/oe/viewmedia.cfm?uri=oe-16-5-3032&seq=0` | — (a challenge page, not the paper) | **not available**; nothing taken from it |
| E. F. Taylor, J. A. Wheeler, E. Bertschinger, *Exploring Black Holes*, 2nd ed., chapters 16, 17, 18, 19 (drafts) | `eftaylor.com/exploringblackholes/Ch16GravWaves171018v1.pdf`, `Ch17SpinBH200224v1.pdf`, `Ch18CircleOrbitsSpin170905v3.pdf`, `Ch19OrbitingSpin180113v1.pdf` | 68746c897497042d, aefa2159e17f9863, 71c1e1e17079f51a, 44abdd0fc35cb748 | the ring frame, Table 19.1, frame dragging, the inspiral's teaching quotes |
| L. Stella, M. Vietri, S. M. Morsink, «Correlations in the QPO frequencies of low mass X-ray binaries and the relativistic precession model», ApJ 524, L63 (1999) | `arxiv.org/pdf/astro-ph/9907346` | dc199f9bbf199d86 | eqs. (1), (2) |
| L. Stella, M. Vietri, «Lense-Thirring precession and QPOs in low mass X-ray binaries» (1997) | `arxiv.org/pdf/astro-ph/9709085v1` | 80dd15d190549e08 | read, not used (nodal precession only) |
| E. Poisson, «Gravitational radiation from a particle in circular orbit around a black hole. VI» (erratum and addendum) | `arxiv.org/pdf/gr-qc/9505030v2` | 98d348638fb1be84 | read, not used (signal-to-noise reductions, not the flux ratio sought) |
| L. Blanchet, «Post-Newtonian theory for gravitational waves», Living Rev. Relativ. (arXiv:1310.1528v5, the 2024 edition) | `arxiv.org/pdf/1310.1528v5` | 2bbd7d913c7fc6d5 | the quasi-circular flux's coefficients, the «enhancement» factor |
| K. Y. Bliokh, A. Aiello, «Goos–Hänchen and Imbert–Fedorov beam shifts: an overview», J. Opt. 15, 014001 (2013) | `arxiv.org/pdf/1210.8236` | 97b6f7a414f2dfbf | §6.1 (text quotations; its equations are garbled in the text layer and were not used) |
| A. Aiello, J. P. Woerdman, «Role of beam propagation in Goos–Hänchen and Imbert–Fedorov shifts», Opt. Lett. 33, 1437 (2008) | `arxiv.org/e-print/0804.1895v1` (LaTeX source) | 307379ea17645240 | eqs. (70), (GH), (IF) |
| A. Aiello, J. P. Woerdman, «The reflection of a Maxwell-Gaussian beam by a planar surface» (arXiv:0710.1643) | `arxiv.org/e-print/0710.1643` (LaTeX source) | bde6d2a167d7f524 | read, not used (the 2008 letter gives the closed forms) |
| K. Artmann, Ann. Phys. 2, 87 (1948) | — | — | not read (paywalled, German); the closed form is derived here from the Fresnel phase and checked against the engine |
| refractiveindex.info's SCHOTT data and the SPCM data sheets | as EX2 Appendix B and `detectors_bell_2026-11-18.md` | as there | N-BK7's index; the SPCM-NIR, SPCM-AQRH values |
