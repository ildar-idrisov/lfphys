# RB1, three research set-ups on the exact double-slit bench: R01 a time-dependent Aharonov–Bohm flux, R02 a delayed which-path mark, R03 Sorkin's κ of real plates — design (2026-12-14)

This document designs batch **RB1** = R01, R02 and R03 of `lfphys/sources/audiences_2026-11-12_plan.md` §3.3 (rows 1–3;
§6.3 row RB1: «the three best research set-ups»), on the owner's order of 2026-12-07 (`AGENTS.md` §1: «а, б, потом ж»;
а and б were EX4, `explore_EX4_2026-12-07_design.md`; ж is RB1) and the owner's go of 2026-12-14, «делай», answering
«Начинать проект RB1 (R01–R03)?». The three set-ups use the exact double-slit bench `visualizations/r12_double_slit_2d`
(the plan's v11) and its engine: `core.quantum.schrodinger_nd`, `core.quantum.scene`, `core.quantum.marks`,
`theories.interpretations.bohm`. This is the design only: it changes no code, no test and no world.

The owner's standard (`AGENTS.md` §1, 2026-11-18) applies throughout: strict physics, real devices and materials with
values quoted from sources, every remaining idealisation stated, never a law dropped for convenience, nothing tuned to a
published value; novelty first (only non-trivial set-ups); unreproduced claims are hypotheses (rule 11). Every result
and every novelty statement below is a **hypothesis until reproduced** by the world's own runs and reviewed, also
where the sentence does not repeat it.

**How the numbers were obtained.** Three design steps ran in parallel on 2026-12-14 — D-R01, D-R02, D-R03 — and a fourth,
D-R03b, finished R03; this document was assembled from their drafts by an integrator. Every number marked *computed*
comes from a script of `explore_RB1_2026-12-14/` (each with the repository's two SPDX lines and argparse `--help`;
outputs beside them as `*.txt`; Appendix A maps each number family to its script and output). The scripts import the
engine read-only. They ran in Docker (image `lfphys-viz`, `LFPHYS_NO_GPU=1`, CPU only, one FFT thread per process,
containers `lf-rb1-dr01-*`, `lf-rb1-dr02-*`, `lf-rb1-dr03-*`, `lf-rb1-dr03b-*` and the integrator's `lf-rb1-asm-*`,
`--memory` ≤ 8g, `--cpus` ≤ 4 with disjoint `--cpuset-cpus`, the repository mounted read-only); every run over 2 min
or 2 GB ran under one host-wide lock, one at a time. Costs are seconds measured on this host; the CI runner's speed is
not measured (*estimate* where a margin is applied). Numbers marked *estimate* say how they were obtained.

The copies in `explore_RB1_2026-12-14/` differ from the steps' scripts only as follows (no numerical code changed):
(1) the five scripts that import the engine at module level (`r01_tdab.py`, `r01_verify.py`, `r01_analyse.py`,
`r02_delay.py`, `kappa_tdse.py`) add the repository's `lfphys/`, `visualizations/` and `visualizations/server/` to
`sys.path` relative to their own place in the repository, so that `python3 -I` works without `PYTHONPATH`; the fixed
container paths of `r01_analyse.py` and `r02_delay.py` (`/lf/visualizations…`) are replaced by the same
repository-relative path; (2) the defaults `kappa_convergence.py --outdir` and `kappa_scaling_fit.py --runs` are
`runs/` in the working directory (they pointed to a run folder beside the step's script folder); (3) in two outputs a host path was
replaced: `r02_quotes_check.txt` (the path of r12's test file → its repository path) and `r01_compare.txt` (the
container's `/w/runs/` → `runs/`); (4) names: the two steps' `quotes_check.py` became `r01_quotes_check.py` and
`r02_quotes_check.py`; outputs copied from the steps' run folders carry the step's prefix (`r01_`, `r02_`, `r03_`);
(5) added by the integrator: `r03_trace_a2_ABC_spectrum.txt` (a re-run of `norm_trace.py`, §3.3 A), `r03_null_S1.txt`
(an extract of D-R03's null-test record) and `rb1_quotes_check.py` with its output. `python3 -I <script> --help` was
run for every copy in Docker (`--memory 2g --cpus 2`, the repository read-only): all print their usage without
computing. From the copies the integrator re-ran `r01_scales.py`, `r02_numbers.py`, `species_floor.py`,
`kappa_scaling_fit.py` (on D-R03's run records) and `r01_analyse.py` (on D-R01's runs of `r01_b1_summary.txt` and
`r01_b2_d16_summary.txt`): every output identical byte for byte to the kept one [useful]. Not copied: the shell launchers, the run data (`.npz`, `.json`), the downloaded texts (third-party,
copyrighted).

Prior art: each step re-checked its set-up wider than the 2026-11-12 check (R01: 18 arXiv-API queries, 15 web
searches and Crossref lookups, 67 verified quotations; R02: ~95 queries, 48; R03: 25 web searches, ~560 arXiv-API
hits, ~200 citing records of 11 seed papers). Every quotation «…» below was grep-checked by the steps in a text they
downloaded (or in the repository text it quotes), and again for this document by `rb1_quotes_check.py` over the three
steps' texts and the repository files quoted (34 of 34 found; 27 own names — worlds, screens, proposed wording —
listed apart; `rb1_quotes_check.txt`); where a source could not be fetched it is said, and nothing is taken from it
(Appendix B). No e-mail address or personal identifier was sent in
any request. Status tags: [useful], [neutral], [weakens], [error in earlier].

Units in the scaled computations: lengths in λ (the de Broglie wavelength of the packet's mean momentum), energies in
E₀ = ħ²k₀²/2m, times in mλ²/ħ; ħ = m = 1. Geometry: a slit width, d slit spacing, w plate thickness, L screen distance.

---

## 0. Decisions in brief

1. **All three set-ups are still not done — and each is narrower than the 2026-11-12 plan rated it.**
   * **R01** (plan: «medium–high», «settles a live dispute»): **medium–low as physics, medium as an experiment design**
     (§1). The exact time-dependent Schrödinger equation (TDSE) for a wave packet through r12's plate follows the
     first-order line integral of A along the actual paths (the form of Rai Choudhury & Mahajan 2019, Eq. 22) to
     0.04 → 0.0016 of the static shift as d grows from 4λ to 16λ (*computed*). For this set-up it excludes the
     published readings "no time-dependent shift" (Singleton–Vagenas, Macdougall–Singleton), "the flux at detection"
     (Jing et al.), "the flux at emission" (Gao 2025, Wakamatsu 2026, read at a fixed screen) and a uniform average over
     the flight — by 0.5–1 of the static shift. For electrons the regime "the flux changes while the packet passes"
     is out of reach (the time that matters is d/2v = 4 fs – 0.1 ps; an enclosed flux switches in ≥ 1 ps at best,
     ~10 ns in a micro-coil); what survives is **a ns-switched micro-coil between the beams of a biprism with a timed
     (fs-laser-triggered) electron**, an experiment no one has done, in which the formulas in print disagree by up to
     the whole static shift.
   * **R02** (plan: medium as numerics, high as an experiment proposal): **low as physics, narrow as numerics** (§2).
     The screen pattern is the textbook prediction of linear unitary evolution; Margalit et al. 2015, Wagner et al. 2023
     and Henke, Jeng, Sivis & Ropers (Nature Physics, 2026-12-09) cover its parts between them; Dürr & Rempe 2000 could
     not be read. Everything is set by one number, the two beams' overlap at the switching moment; "delayed" changes
     nothing in the pattern beyond a static mark at the same plane. Realistic only for neutrons.
   * **R03** (plan: medium): **medium–low as physics, medium as a bench for the systematic floor of Sorkin tests**
     (§3). De Raedt, Michielsen & Hess 2012 did the exact-wave-equation κ of a thick plate for light; a hard-wall
     matter-wave κ is the same scalar problem. Only scaled plates are computable (a real electron plate: ≥ 4 CPU-years
     per κ, *computed*); κ is **not** a power law in a/λ (a slow fall, (a/λ)^(−0.57 ± 0.17), under ±0.3-decade
     structure, *computed*), so **no real species' κ** follows. What is new and computable: how the closure mode, the
     wall's nature and a light-sheet window move κ, and which connected ("looped") amplitudes carry it.

2. **The integrator's recommendation.**
   * **RB1 = R01 now**, as a narrow research world «When is the Aharonov–Bohm phase acquired?» (`r01_ab_switch_2d`,
     §1.7). **R03 second**, after the far-field floor of its κ (~1×10⁻⁵–2×10⁻⁵ at one energy, unexplained, §3.2) is
     explained in its engine step E2. **R02 merged with R08** into one later world «Marks in space and time» (RB3, not
     in RB1; §2.8).
   * **Before any RB1 world**: (i) find why the engine's split-operator and Chebyshev routes differ by 1.7×10⁻⁴ (L²)
     for a *static* flux tube inside a post (*computed*, existing behaviour, h-independent; it touches r12, §1.8);
     (ii) check **the no-crossing finding**: in a mirror-symmetric set-up whose marks have a real overlap, no Bohm
     trajectory crosses the axis (the crossing measure ≤ 2×10⁻¹⁵ per particle, round-off, in every such run, while the
     fringes are gone; *computed*, and derived in one line, §2.2). r12's test
     `test_path_mark_lets_trajectories_cross_the_axis` explains its crossings by «the two parts of the wave no longer
     interfere», and R08's premise ("the share of trajectories that cross the symmetry axis vs the mark angle") rests on
     the same reading: both attribute the crossings to the wrong cause [error in earlier, hypothesis] — the crossings
     r12 measures must come from its in-channel mark's spin-dependent action on the waves' spatial parts. Check r12
     before R08 is designed.

3. **Corrections to the 2026-11-12 plan and prior-art check** (each [error in earlier]):
   * the plan's row R01 lists Gao 2025 under «the effect exists», but Gao's total phase is eΦ(0), the flux when the
     paths begin: for a flux switched on later it predicts *no* shift at the meeting point — the cancellation side as an
     observable statement (Wakamatsu 2026 makes the same link);
   * Barnea, Cheshnovsky & Even, PRA 97, 023601 (2018) was missed: metastable helium, |κ| ≤ 2.9×10⁻⁵, the tightest
     matter-wave Sorkin bound (abstract only; its λ not found);
   * «κ ~ 1e-8 for electrons» (the plan's row R03, from snippets) is Sawant et al.'s thin-slit Fraunhofer path-integral
     estimate for Bach et al.'s geometry (PRL 113, 120406 (2014), Fig. 3b), not a computation for a real plate; de Brito
     et al. 2021 quote the same as ≈10⁻⁹, Sinha's bound gives 3×10⁻⁷;
   * the thin-slit bound's coefficient is 0.03 (Sinha, Vijay & Sinha, Sci. Rep. 5, 10304 (2015), Eq. 15; Vieira et al.
     2017 misquote it as 0.003); the 2026-11-12 check had that paper from a search summary only and took Vieira et al.'s
     neutron "|κ| up to ~0.2" without its caveat (a model-specific two-slit quantity, not a hard-slit κ);
   * R01's «settles a live dispute» is overstated: within the quasistatic model every author shares, the TDSE is
     unambiguous and gauge invariant; the papers differ in which loop they evaluate a phase on (and Jing et al. in an
     added term of the Hamiltonian). The computation fixes the observable and shows which formula predicts it.

4. **Engine** (§4): what the three share — time-dependent potentials and couplings in `schrodinger_nd`, spin-resolved
   flux records, a line recorder with angular-spectrum propagation, and one rule for comparing runs (a common end time
   with a leftover check) — each with a verification against a closed form or a second method. R01 needs only the
   first and the last (about 4–6 agent-days with its world, *estimate*).

5. **Feasibility on CI's CPU** (4-CPU runner, ~2 h per world, ~12 MB per world; *estimate* from measured costs):
   R01 88 TDSE points, ~1.2 h, ~7.5 MB; R03 54 κ points, ~1.6 h with a ×2 margin, ~6–7 MB; R02 72 points, ~1–1.5 h,
   ~11 MB (over the target without a cut). In every case the effect is 10²–10³ times the method's error, except R03's
   far field at one energy (§3.2).

6. **For the owner** (§5): four questions — RB1's composition, fixing the two engine findings first, the wording of
   every claim, and whether the per-world details follow this design's defaults.

---

## 1. R01 «When is the Aharonov–Bohm phase acquired?» — a flux switched during the flight

### 1.1 The question, the rival readings, the measurables

**Open question.** When an enclosed magnetic flux between two slits changes while a charged particle is in flight,
which flux sets the fringe shift on the screen — and is anything lost?

**Rival readings** (for a flux switched on from 0 to Φ₁ at t_s; F = the shift as a fraction of the static one; regimes:
(i) long before the passage, (ii) during it, (iii) after it but before detection, (iv) a slow change seen by successive
particles):

| source | phase computed | (i) | (ii) | (iii) | (iv) |
|---|---|---|---|---|---|
| Singleton & Vagenas 2013; Macdougall & Singleton 2014; Macdougall, Singleton & Vagenas 2015 | the 2-form integrated in time at fixed points | 1 | 0 | 0 (by their per-arc argument) | 2013: follows Φ(t) when slow; 2014: no time dependence at all |
| Jing et al. 2017 | a spatial loop at one instant, with an added term in H | 1 | 1 | 1 | Φ(t) |
| Rai Choudhury & Mahajan 2019 | the line integral of A along both space-time paths, first order | 1 | partial, f(ωT) | contributes | Φ(t) at low frequency |
| Wakamatsu 2024–25 | a closed space-time loop, circular paths | 1 | the transit average Φ̄ | — | Φ(t) |
| Gao 2025; Wakamatsu 2026 | AB plus kinetic phase at the moving meeting point | 1 | Φ(0) | — | — |

On circular paths at constant angular speed a "transit average" and the line integral coincide; read literally for a
straight double slit (a uniform average over the flight) they do not. The design compares the TDSE with each formula
read literally and with the line integral on the run's own paths (LI).

**Measurables.** (1) F(t_s − t_p): the shift near the axis against the switch time relative to the passage of the
packet's centre through the slits, and F(τ) for a ramp of duration τ centred on the passage; (2) V/V₀, the visibility
relative to no flux (a flux changing during the passage gives the packet's front and back different phases: a
time-integrated screen sees a mixture); (3) F(t_arr), the arrival-time-resolved fringe phase (r13's time-resolved
current through the screen's face); (4) the Bohm trajectories' re-routing (guidance (ħ∇S − qA(t))/m) and each path's
energy change by the induced field (a betatron kick of opposite sign in the two slits). A researcher controls the
switch time, the ramp's duration and shape, the flux, the packet's length (the source's energy spread), d, a, w, L and
the species (electrons; any charged particle).

### 1.2 Prior art and verdict (D-R01's re-check; sources in Appendix B)

* **Theory, all analytic, none with a wave packet:** the papers of the table, plus Wakamatsu arXiv:2511.07775 and
  **arXiv:2612.07025 (new, 4 Dec 2026)**; Chirkov & Ageev 2002 (time-averaged visibility for an AC solenoid);
  Moulopoulos 2010 (exact gauge functions). Rai Choudhury & Mahajan write that a full calculation «is a formidable
  numerical task which is beyond the scope of this calculation». Known only from metadata: van Kampen 1984, Brown &
  Home 1992 (impulsive flux changes — the closest classic to a sudden switch; not read).
* **Experiments:** Möllenstedt and Bayh's 12 µm coil in a biprism (1962; the open text is Möllenstedt & Lenz's
  discussion, J. Phys. Soc. Jpn. 17 Suppl. B-II): «with increasing electric current through this coil, a continuous
  movement of the interference fringes can be observed» — regime (iv) only; da Silva et al.,
  PRX 8, 031052 (2018), femtosecond Lorentz microscopy of a demagnetising disc (flux not enclosed, quasi-static per
  electron); Ageev et al. 2000, the only purposeful time-dependent attempt, null and disputed, **not fetched** (nothing
  taken from it). No experiment changes the enclosed flux during the flight.
* **Numerics:** no TDSE with a time-dependent enclosed flux for a free particle (solid-state rings aside).
* [error in earlier] Gao 2025 in the plan's row R01 (§0 item 3).

**Verdict** [weakens]: still not done, but the answer the exact solution gives is the first-order line integral that
Rai Choudhury & Mahajan wrote down, and the Singleton–Vagenas "cancellation" was already diagnosed by Wakamatsu (Ann.
Phys. 477, 169984 (2025)) as an error in the 2-form step. What is new: (a) the exact, non-perturbative confirmation for
real slits, a finite packet and the induced field, with the size of its departure from the line integral; (b) the
visibility loss and the arrival-time drift of the fringes for a switch during the passage; (c) the time scale that
matters (d/2v, not the transit time) with real numbers; (d) a concrete ns-switch experiment whose outcome the formulas
in print disagree on. **Medium–low as physics, medium as an experiment design** (hypothesis until reproduced).

### 1.3 Physics, and what the exact solution gives

**Model and idealisations.** An electron (the computation uses q = +1; the sign enters as in r12) in the
non-relativistic Schrödinger equation iħ∂ψ/∂t = [(p − qA(r, t))²/2m + V(r)]ψ in r12's plane (x, z) (slits infinitely
long along y: the exact reduction of that 3-D set-up; keV electrons: times off by ~β²/2, stated as in r12). The flux:
r12's thin solenoid along y inside the plate between the slits (Gaussian field profile of radius
R = min(w, (d − a)/2)/6, ≤ e⁻⁹ of the peak at the plate's faces: the wave never meets B); outside A = Φ(t)/(2πr) e_θ in
the Coulomb gauge with no scalar potential, so E = −∂A/∂t = −Φ̇(t)/(2πr) e_θ — the induced field of a long thin
solenoid in the **quasistatic limit** (no retardation: the window's light-crossing time ~10⁻¹⁵ s for d ~ µm is far
below every ramp; no radiation; no back-action on the solenoid's current). These are the assumptions every disputant
makes. The plate: r12's wall (V₀ = 4E₀, thickness w, smooth edges); absorbing layers; the screen the flux of the
probability current through its face. The pattern must not depend on adding any single-valued χ(r, t) (checked below).

**What the TDSE predicts.** A sudden switch leaves ψ unchanged; afterwards the static-flux evolution acts, so each part
of the wave keeps the phase −qΦ₁θ(r)/2πħ relative to the "prepared in the flux" state (θ its azimuth about the tube at
the switch): the part that will still sweep the azimuth difference gets the shift in proportion to it. The gradient of
that phase is the induced field's kick −qΔA(r), along the beam and opposite in the two slits. To first order this is
the line integral F = ∫ s(t)(−df/dt) dt, with f the fraction of the paths' winding still to come; for paths along
x = ±d/2, f(z) = 1/2 − arctan(2z/d)/π and −df/dt = (1/π)(d/2v)/((t − t_p)² + (d/2v)²): **a Lorentzian of half-width d/2v
about the passage**, not the transit from source to screen. Hence: a switch at distance D before the slits leaves the
deficit d/(πD); after the passage, d/(πz) at distance z behind the slits → 0; a sinusoidal flux is followed with the
factor exp(−ωd/2v) and no lag; a whole flux quantum switched at the passage shifts the fringes by about half a period
although a static whole quantum does nothing.

**The runs** (*computed*, `r01_b1_summary.txt`; a = 2λ, d = 8λ, w = 2λ, V₀ = 4E₀, L = 30λ, σx = 8λ, σz = 5λ, grid λ/5,
E₀dt = 0.1, s₁ = Φ₁/Φ₀ = 0.25; d/v = 1.27, σz/v = 0.80):

| t_s − t_p | F (TDSE) | V/V₀ (TDSE) | F (LI) | V/V₀ (LI) | Singleton–Vagenas / Macdougall–Singleton | Jing | Wakamatsu, literal | Gao / Wakamatsu 2026 |
|---|---|---|---|---|---|---|---|---|
| static | 0.99947 | 1.003 | 1 | 1 | 1 | 1 | 1 | 1 |
| −3.0 | 0.923 | 1.002 | 0.929 | 0.999 | 0 | 1 | 0.896 | 0 |
| −0.75 | 0.699 | 0.954 | 0.711 | 0.951 | 0 | 1 | 0.637 | 0 |
| 0 | 0.489 | 0.927 | 0.502 | 0.923 | 0 | 1 | 0.550 | 0 |
| +0.75 | 0.272 | 0.947 | 0.282 | 0.943 | 0 | 1 | 0.464 | 0 |
| +3.0 | 0.0317 | 0.999 | 0.0330 | 0.999 | 0 | 0.989 | 0.205 | 0 |
| +8.0 (after detection) | 0.0000 | 1.000 | 0 | 1 | 0 | 0 | 0 | 0 |

(The −5.3×10⁻⁴ of the static row is the fringe estimator's bias under the envelope, common to all runs.)

* [useful] **The TDSE follows the line integral on the actual paths.** The departure F_TDSE − F_LI at t_s = t_p (and
  t_p + 0.75): −0.042 (−0.032) at d = 4λ, −0.012 (−0.010) at d = 8λ, −0.0016 (−0.0012) at d = 16λ (*computed*,
  `r01_b2_d4_summary.txt`, `r01_b1_summary.txt`, `r01_b2_d16_summary.txt`): it vanishes in the semiclassical limit
  d/λ → ∞, as it should; at d ≤ 8λ it is resolved and is the world's one number "beyond the formulas" (diffraction at
  the slits, the slower channel transit). [error in earlier, D-R01's own: the first evaluation of LI measured the
  distance behind the slits along z instead of along the slanted path, which left a difference of 0.02–0.035 that did
  not fall with d; found by the d = 16λ family, fixed in `r01_analyse.py`.]
* [useful] **The four literal readings are excluded for this set-up** by up to 0.5–1 of the static shift.
* [useful] **Visibility and arrival-time drift.** At t_s = t_p the arrival-time-resolved fringe phase drifts from
  F = 0.19 (the packet's front) to 0.69 (its back) within one packet; LI 0.20 → 0.72 (`r01_b1_analysis.txt`). A whole
  flux quantum switched at t_p (`r01_b2_q1_summary.txt`): the static quantum changes nothing (F = 0, V/V₀ = 1.0000), the
  switched one shifts the fringes by F = 0.52 (LI 0.56; the run prints −0.478 ≡ 0.522 mod 1) and **leaves 14 % of the
  time-integrated contrast** (V/V₀ = 0.144; LI 0.12), while the arrival-time-resolved fringes stay sharp and drift
  through a period: a mixture of shifted patterns, not decoherence. At t_p + 0.75: F = 0.194, V/V₀ = 0.48 (LI 0.46).
* [useful] **Ramps centred on the passage** (τ = 0.25 … 8 d/v, `r01_b2_ramp_summary.txt`): F = 0.490 → 0.486, V/V₀ =
  0.927 → 0.994 (LI alike): a slower ramp keeps the half shift and returns the contrast. A switch-off at t_p gives
  F = 0.509 against 0.489 for the switch-on (sum 0.998). **Packet length:** V/V₀ = 0.969, 0.927, 0.870 at σz = 2.5,
  5, 10λ — a longer packet spans more of the Lorentzian.

### 1.4 Experimental realism (real devices; parameters quoted in D-R01's prior-art record)

| set-up | E | d at the flux | d/2v | corner frequency 2v/(2πd) | source → flux, flux → detector |
|---|---|---|---|---|---|
| Bach et al., NJP 15, 033018 (2013) (no flux; arXiv text: «two 50-nm-wide slits with a center-to-center separation of 280 nm», «100-nm-thin silicon-nitride membrane») | 600 eV | 280 nm | 9.6 fs | 16.5 THz | 32 ns, 34 ns (*estimate*: the ~1 m system) |
| Möllenstedt–Bayh biprism with a 12 µm coil (1962) | 40 keV *est.* | 30 µm *est.* | 0.13 ps | 1.2 THz | 2.7 ns, 2.7 ns *est.* |
| Tonomura et al. 1986 toroid (~6 µm) | 150 keV *est.* | 10 µm *est.* | 26 fs | 6 THz | 1.6 ns, 2.6 ns *est.* |
| Becker et al. 2019 Ni rod (60 keV from the paper) | 60 keV | 2 µm *est.* | 7.5 fs | 21 THz | 2.2 ns, 3.7 ns *est.* |
| point projection, 1 µm ring | 100 eV *est.* | 1 µm | 84 fs | 1.9 THz | 17 ps, 17 ns *est.* |

(*computed* from the listed values by `r01_scales.py`, `r01_scales.txt`.) **How fast a real enclosed flux changes**: an
on-chip micro-coil «with the rise time of order of 10 ns» (Pawliszak et al., arXiv:1406.5901); photoconductive-switch
current «pulses of up to 20 A and as short as 3 ps» (Wang et al. 2008; a waveguide, not an enclosed solenoid); laser
demagnetisation, «The magnetization of the film drops rapidly during the first picosecond» (Beaurepaire et al. 1996,
abstract only; a quenched nanorod's flux is not a clean AB geometry). Switch time over d/2v: 10⁴–10⁶ for micro-coils,
4–700 for the 3 ps pulses, 1–230 for demagnetisation (*computed*). A cold field emitter's 0.3 eV spread (*estimate*)
makes the packet shorter still (ħ/ΔE = 2.2 fs). **Verdict** [weakens]: no realistic electron set-up reaches regime (ii);
a design window "ramp time against transit time" does not exist for electrons with any known switch.

**What survives** [useful, hypothesis]:
1. **The ns-switch, timed-electron experiment.** A micro-coil (the 10 µm scale of Möllenstedt and Bayh's coil) between
   the two beams of a biprism, switched in ~1–10 ns at a delay set relative to a fs-laser-triggered electron (Caprez,
   Barwick & Batelaan, PRL 99, 210401 (2007): «The scatter of the arrival times is ±0.1 ns.»); fringes accumulated
   electron by electron at a fixed delay. The line integral (and by §1.3 the TDSE) says: the shift is the flux when the
   electron passes the coil, to within d/(πD) — 4×10⁻⁵ for the biprism row 1 ns away (*computed*). The formulas read
   literally say otherwise over the flight's nanoseconds: Jing — the flux at detection; Gao/Wakamatsu 2026 — the flux at
   emission; Macdougall–Singleton — no time-dependent shift; Wakamatsu 2024 read as a uniform average — a linear ramp
   over the flight. Differences up to the whole static shift at ns delays, resolvable with ±0.1 ns timing: a test of
   *when and where* the AB phase is acquired. No such experiment was found. Its parameters are partly estimated (the
   biprism's energy, the beam separation at the coil, the coil's inductance and drive): a proposal needs an
   electron-optics collaborator's check.
2. A sinusoidally driven coil with a continuous beam: the pattern follows Φ(t) up to THz (factor > 0.999 at 1 GHz for
   every row, *computed*) and blurs as Chirkov & Ageev's J₀ visibility. Cheap to show, low novelty.
3. The scaled world: regime (ii) in units of d/v, stated as a scaled model (d = 4–16λ against 10⁴–10⁷λ in real
   interferometers); its dimensionless results carry over as far as the line integral does, which the d family tests.

### 1.5 Engine extensions for R01 (the shared ones in §4)

What exists: `schrodinger_nd`'s Strang split operator with A by gauge phases along the axes, `flux_tube`,
`SplitOperator.rebuild` (a live change between steps), the Chebyshev route; `scene` already allows a flux change while a
charged wave is in the window («a flux tube may be changed: its field is a thin solenoid»: the sudden switch's kick
−qΔA is physical there); r12's flux is a live hand switch, its screen time-integrated; r13 has the time-resolved screen.

| # | extension | where | verification | *computed* now (prototype `r01_tdab.py`, `r01_verify.py`) |
|---|---|---|---|---|
| — | time-dependent A and V (shared C1, §4) | `schrodinger_nd` | dt order, gauge invariance, a second route, the sudden switch against `rebuild` | ratios 4.02, 4.00, 4.01 per dt halving; gauge 1.9×10⁻⁵ → 4.8×10⁻⁶ → 1.2×10⁻⁶ (dt²), densities 4×10⁻⁹; Chebyshev midpoint route 1.70×10⁻⁴ (= the static tube's own two-route difference, §1.8); switch on a step boundary vs `rebuild` 4.6×10⁻¹⁵ (`r01_verify.txt`) |
| — | the probability current with A(t) (shared C2) | `schrodinger_nd` | flux through the screen = absorbed probability | in the prototype |
| R01-E3 | Bohm guidance with A(t) at the RK sub-steps | `theories.interpretations.bohm` | r12's equivariance check | not prototyped |
| R01-E4 | the line-integral reference F(t), V/V₀ for any s(t) on the run's paths with its arrival-time weights | `theories.approx` (an approximation of the core law; conflicts: the exact TDSE) | closed forms: the Lorentzian, f(z), exp(−ωd/2v); the static limit | `r01_analyse.py` |
| R01-E5 | r12 bench: a scheduled flux (switch, ramp, pulse, sinusoid; times relative to the computed passage), the arrival-time-resolved screen (r13's), F, V/V₀, F(t_arr) | world | the static limit (r12's AB phase: 8.3×10⁻⁴ rad deficit at λ/5, *computed* from the static row); a switch after detection gives 0 | `r01_tdab.py` |

The quasistatic induced field is an exact consequence of the Schrödinger equation with a given A(r, t); retardation and
radiation stay outside (stated in `validity`). Cost: one or two complex exponentials over the grid per step while the
flux changes (~10 % of a step). Size (*estimate*): C1 with C2 ~1.5 agent-days, E3 0.5, E4 0.5, E5 with the world
2–3 days; one review of the new parts.

### 1.6 Feasibility (*computed*: `r01_b2_*_summary.txt`, `r01_compare.txt`, `r01_batch*.log`, `r01_mem.txt`)

| quantity (s₁ = 0.25, d = 8λ, σz = 5λ) | λ/5, E₀dt 0.1 | λ/6 | λ/8 | λ/5, E₀dt 0.05 | spread |
|---|---|---|---|---|---|
| F, static | 0.99947 | 0.99947 | 0.99947 | 0.99947 | < 10⁻⁵ |
| F, switch at t_p | 0.48915 | 0.48918 | 0.48918 | 0.48993 | grid 3×10⁻⁵; step 7.8×10⁻⁴ |
| F, switch at t_p + 0.75 | 0.27184 | 0.27187 | 0.27188 | 0.27245 | grid 4×10⁻⁵; step 6.1×10⁻⁴ |
| V/V₀, switch at t_p | 0.9267 | 0.9267 | 0.9267 | 0.9267 | < 10⁻⁴ |

The step's part is the switch instant rounded to the step (dF/dt_s × dt/2 ≈ 8×10⁻⁴): the extension aligns a switch to a
step boundary, after which the scheme's own error is the static one (< 10⁻⁵). Gauge check on the double slit (the same
switch with A + g(t)∇Λ and −qġΛ, g = sin 2t): the pattern changes by 6.5×10⁻⁷ of its peak. **Effect against error:**
F from 0.03 to 1 and visibility losses of 0.6–86 % against an error ≤ 8×10⁻⁴: 40–10³ times. **Cost** (one core,
λ/5): 59 s (σz = 2.5λ), 93–140 s (σz = 5λ, 3000 steps, 1.9×10⁵ points: ~2×10⁻⁷ s per point and step), 272 s (σz = 10λ),
147 s (d = 16λ), ~290 s at λ/8; peak memory 116 MB at λ/5, 173 MB at λ/8. r12's companion run (1.2× coarser, 2dt)
adds ~35 %.

### 1.7 The world, its screens and atlas

**The world** (*proposal*): `r01_ab_switch_2d` «When is the Aharonov–Bohm phase acquired? A flux switched during the
flight» (research, on the r12 bench: its apparatus, checks, companion run and Bohm ensemble; `question`, `prior_art` and
`status: "hypothesis"` in the registry, `visualizations/RULES.md` §8). [error in earlier, D-R01's draft: it proposed
`r15_ab_switch` with the plan id in `plan_id`; the owner's rule of 2026-11-13 («Номер = id в плане») keeps R01–R10's
plan ids as folder numbers.] The full player stays (live: a switch time, a ramp, a flux, a packet length within the
cost limit); screens as r14 (Watch + Explore, no Lab work).

**Watch** (three recordings, wave images thinned to ~1 MB each, captions EN/RU with the recording's own numbers):
`quantum_switched` — a whole quantum switched as the packet's centre crosses the slits: the static quantum does nothing,
the switched one moves the fringes by about half a period and leaves 14 % of their time-integrated contrast, while the
arrival-resolved fringes stay sharp and drift; the two paths' Bohm trajectories speed up and slow down by the induced
field; `after` — switched when the packet has left the slits by 3d: almost nothing (F ≈ 0.03 at s₁ = 0.25); `before` —
switched 3 d/v before the passage: almost the static shift (F ≈ 0.92), the deficit the induced field's 1/r tail.

**Explore** (sliders snap to computed points):

| screen | axes × values | points | what it shows |
|---|---|---|---|
| «Switch time» | (t_s − t_p)·v/d ∈ {static, −4, −2, −1, −½, −¼, 0, ¼, ½, 1, 2, 4, after detection} (13) × s₁ ∈ {¼, 1} × σz ∈ {2.5, 5, 10}λ (d = 8λ) | 78 | the pattern against the static one and no flux; F, V/V₀ with the companion's error; F(t_s) with the line integral and the four literal readings as curves; F(t_arr) |
| «Ramp» | τ·v/d ∈ {¼, 1, 2, 4, 8} × s₁ ∈ {¼, 1} | 10 | F against τ (the line integral gives ½ for any τ by symmetry; the run shows how much the plate breaks it) |
| «Real interferometers» | set-up (Bach 2013 as scale only, biprism + 12 µm coil, Tonomura's toroid, Becker's rod 60/300 keV, 100 eV point projection) × switch (10 ns micro-coil, 3 ps pulse) | 12, closed form (R01-E4) | F against the switch's delay relative to emission over the whole flight (ns), by the line integral and the literal formulas; the scaled TDSE's F(t_s) beside it |

**Budget** (*estimate* from the measured costs): 88 TDSE points of 1–4.5 min of one core (12 800 s in all) plus the
companion: **~1.2 h on the 4-CPU runner** (`--jobs 4`); per point the near-axis pattern (~120 values) and J(x, t) near
the axis (~120 × 100 bins, float32 ≈ 48 kB): ~4.5 MB for Explore, ~3 MB for Watch, **~7.5 MB per world**. [error in
earlier, D-R01's draft: its summary said ~4 MB, its own budget 7.5 MB.]

### 1.8 Results' status, idealisations, open risks

* [useful] The TDSE follows the first-order line integral; departure 0.04 → 0.0016 of the static shift from d = 4λ to
  16λ; four literal readings excluded for this geometry by 0.5–1 of the static shift.
* [useful] Visibility loss and arrival-time drift for a switch during the passage (14 % contrast left for a whole
  quantum switched at the passage); the Lorentzian time scale d/2v.
* [weakens] Regime (ii) unreachable for electrons; the plan's «settles a live dispute» overstated.
* [useful] The ns-switch experiment design (parameters partly estimated).
* [neutral] The TDSE − LI departure at d ≤ 8λ (0.01–0.04) is not yet attributed (channel transit, speed spread, finite
  d/λ); if it does not fall with d/λ in the world's runs, the world shows it as an unexplained part, not as agreement.

Idealisations, stated in the drawer and `validity`: the quasistatic induced field (the disputants' own model); two
dimensions (a finite toroid is 3-D); the scaled geometry (d = 4–16λ); an instant switch or a linear ramp (a real coil
follows its L/R and driver; the ramp screen covers finite rise times); non-relativistic kinematics; the plate a
potential wall without charge, image forces or decoherence.

**Open risks.** (a) The engine's split operator and Chebyshev route differ by 1.70×10⁻⁴ (L²) for a **static** tube in a
post, at λ/5 and λ/10 alike (1.695×10⁻⁴, 1.778×10⁻⁴: `r01_verify_h.txt`, the re-run confirming `r01_verify_h_first.txt`;
1.702×10⁻⁴ in `r01_verify.txt` (5)): the time-dependent scheme adds nothing to it, but the cause is unknown and it
touches r12 already — §0 item 2 (i). (b) Brown & Home 1992 and Ageev et al. 2000 were not read; either could narrow the
novelty further. (c) The ns-switch experiment rests on partly estimated parameters.

### 1.9 Defaults the integrator recommends unless the owner says otherwise (D-R01's four questions)

1. **Form**: a narrow research world on the r12 bench (scaled TDSE atlas, arrival-time-resolved fringes, the
   line-integral reference and the published formulas side by side, a closed-form screen of real interferometers with
   the ns-switch experiment) — not merged with R05 (pulsed scalar AB, RB2), which can reuse the same extension later.
2. **Wording**: «computes the observable that the published formulas disagree on; the TDSE follows the first-order line
   integral; four literal readings are excluded for this geometry» — a hypothesis; no claim that the controversy is
   physical (global question Q3).
3. **«Real interferometers»** computes the line integral (`theories.approx`), not the TDSE (real d/λ cannot be gridded),
   marked as the approximation, with the scaled TDSE's agreement shown beside it.
4. **Atlas**: as §1.7 (88 TDSE points, ~1.2 h, ~7.5 MB), Explore without wave images (the wave only in Watch); a third
   flux value (½) only if the budget allows.

---

## 2. R02 «A delayed which-path mark and its erasure with massive particles in a spatial double slit» (for a later world with R08)

### 2.1 The question, the readings it separates, the measurables

**Open question.** When a which-path spin rotation acts on one slit's wave *after* the wave has passed the slits — or is
undone later, or the analyser's basis is chosen later — what does the screen show, how does it depend on the beams'
overlap at that moment and on the mark's field edges, and where do Bohm trajectories re-route?

**Readings separated** (none is a rival *theory*: all are readings of the same quantum mechanics): «the particle decided
at the slits» (a naive realist reading) — contradicted, V = |cos(θ/2)| while the beams are apart; «an unmark always
restores» — only while the beams are apart; «erasure is retrocausal» — the post-selected fringes and anti-fringes are
sub-ensembles of one record, the same for any time of the basis choice (no-signalling); Bohm with the
Bohm–Schiller–Tiomno (BST) current against Bohm with Holland's spin term — both equivariant, different trajectories.

**Measurables**: the total and spin-resolved patterns for any analyser direction n (P_n = (j₀ + n·S)/2 from the
recorded 2 × 2 flux matrix); V by a two-path fit P = c_A P_A + c_B P_B + γI with the run's own one-path patterns, and a
windowed Fourier visibility near the axis; s(t), the share of slit A's wave on beam B's side at the switch; the Bohm
crossing measure (mean axis crossings per particle, ∫∫|j_x(0, z, t)| dz dt); arrival-time means per outcome; the field
design numbers of a real experiment. Controls: species, slit width and spacing, plate thickness and height, packet
length, mark angle θ, the mark region and its field edge e_m, the switching moments, the pulse length τ, the analyser
direction, the screen distance (in units of the overlap length d·a/λ).

### 2.2 Physics and every idealisation

**Model.** r12's bench: the Pauli equation in the plane (x, z), a plate of finite height V₀ and thickness w with smooth
edges, absorbing layers as detectors, the spin ½ entering up along z. The mark is a coupling b(r, t)·σ = b₀ f(r) g(t) σ_y
(b = −μB for a neutron) on a region behind slit B (the computations: the half-plane x > 0 with a tanh edge of width
e_m = 1λ; a box in beam B is the world's default), g(t) a pulse of length τ (τ → 0: the kick U(x) = exp(−iθ f(x) σ_y/2)).

**What the exact solution shows** (derivation; the numbers of §2.4 are the check). Split the wave behind the plate as
ψ = ψ_A + ψ_B once while the beams are apart (linearity keeps it). A kick on the region R gives ψ_↑ = cos(θf/2)(ψ_A + ψ_B),
ψ_↓ = sin(θf/2)(ψ_A + ψ_B). (i) If ψ_A vanishes on R and ψ_B lives where f = 1 (s = 0), the state is ψ_A|↑⟩ + ψ_B|θ⟩:
**a mark switched after passage acts exactly as one at the slit**, V = |cos(θ/2)| (spin ½; spin 1 from m = +1:
cos²(θ/2)). (ii) An unmark at a later t′ with s(t′) = 0 restores ψ_A + ψ_B exactly. (iii) Once the beams overlap on R the
rotation is no longer a function of the path: a late mark separates two halves of an already formed interference field
(each keeps its fringes: V → 1 as the switch approaches detection), a late unmark fails. (iv) Some unitary on
space ⊗ spin can always undo the mark; what fails after overlap is the class of path-local rotations. (v) Post-selection:
P_n = (j₀ + n·S)/2, with J the time-integrated 2 × 2 flux matrix through the screen's face; the "delayed choice" of the
basis is exact post-processing of one record, and the total does not depend on it. (vi) **No crossing.** ψ†ψ and the
current depend on the marks only through the Gram matrix ⟨m_i|m_j⟩. In a mirror-symmetric set-up (ψ_B(x, z) = ψ_A(−x, z))
with a *real* overlap ⟨m_A|m_B⟩ — every rotation about an axis ⊥ to the incoming spin, any θ, at any moment while the
beams are apart — the density stays even and j_x odd in x, so j_x(0, z, t) = 0: **no Bohm trajectory crosses the axis,
although the fringes are gone**. Holland's spin term (in 2-D with ∂_y = 0 its x component is −(ħ/2m)∂_z s_y,
s_y = 2 Im(ψ_↑*ψ_↓)) vanishes on the axis too. Crossings need a complex overlap (a rotation axis with a component along
the spin: the fringes also shift) or a mark that changes the waves' spatial parts differently per spin component —
r12's in-channel mark, whose down share just behind slit B is 0.87 at 180° (`STATUS.md` V26). Wiseman (PRA 58, 1740
(1998)) on the two effects of a which-path measurement: «In the Bohmian analysis the former occurs at the time of the
measurement, while the latter occurs after the measurement». The no-crossing statement follows in one line and was not
found stated in the sources read (not a novelty claim: the Bohmian literature was not searched exhaustively for it).
(vii) A uniform region switched while the particle is wholly inside exerts no force (Lee et al., PRL 80, 3165 (1998):
«The pulsed B field is spatially uniform so it exerts no force on the neutrons»); a static region crossed by the beam
gives a spin-dependent delay θħ/(mv²) instead; the field's transverse edge kicks whatever sits on it (Δk ≈ θ/(2e_m)),
harmless while the beams are apart. Of the gradient mark, Margalit et al. write: «In this case a momentum kick to each
wave packet is inevitable, even if the two wave packets are well separated at the time when this clock rotation is
applied».

**Idealisations, stated**: the non-relativistic Pauli equation, spin coupled only through b·σ; a prescribed b(r, t)
with a smooth edge e_m (div B = 0 and curl B = μ₀j not solved; a strip line's fringe fields modelled by e_m); two
dimensions (Holland's term in its y-uniform reduction); absorbing layers as the screen and an ideal projective spin
analyser (real analysers' efficiency and acceptance not modelled); a single coherent packet of a few λ (real beams are
incoherent mixtures; the 1988 neutron double slit's measured visibility was 0.583); a geometry in wavelengths (real
slits are 10⁴λ wide: only dimensionless results transfer; real-scale numbers from closed forms or a paraxial
companion, R02-E6).

### 2.3 Realisation per species (*computed* by `r02_numbers.py`, `r02_numbers.txt`, from CODATA 2022 and the geometries of D-R02's prior-art record)

| | neutron (Zeilinger et al. 1988 double slit) | He* (Carnal & Mlynek 1991) | electron (Bach et al. 2013) |
|---|---|---|---|
| speed | 214 m/s | 997 m/s | 1.45×10⁷ m/s |
| gap between the beams at the slits | 104 µm | 7 µm | 0.21 µm |
| beams apart until z_ov (time) | 0.63 m (2.9 ms) | 3.5 cm (35 µs) | 0.13 mm (9 ps) |
| full overlap z_full = d·a/λ; screen | 1.5 m; 5 m = 3.3 z_full | 8 cm; ~0.64 m (*estimate*) = 8 z_full | 0.34 mm; far field |
| π rotation over 1 mm (10 mm) | 3.7 mT (0.37 mT) | 18 µT (1.8 µT), spin 1 | 4 T over 65 µm: cyclotron radius 21 µm |
| static-mark spin delay θħ/(mv²) against a 3 µs timing | 4.3×10⁻¹² s (1.4×10⁻⁶) | 5.0×10⁻¹⁴ s (1.7×10⁻⁸) | — |

* **Neutrons: realistic** [useful, *estimate* from these numbers and Wagner et al. 2023's hardware]. A strip line (two
  current sheets enclosing beam B, μ₀K inside) 1 mm long behind the boron wire: 3.7 mT, K ≈ 2.9 kA/m. Wagner et al.
  switched a 12.2 µH coil between ±2.25 A «to yield a τ of 2 µs» and chose the setting «at random with 100 µs
  interval»; placed ≥ 21 mm behind the slits, such a toggle is chosen after the neutron passed the slits for
  essentially every neutron; ~7 % of neutrons sit in the 1 mm region during a switch and get a partial turn (they
  lower the sub-ensembles' contrast by about that much). The 1988 double slit's count rate was not obtained.
* **He*: not realistic with a path-local field** [weakens] — 18 µT·(1 mm/ℓ) between beams 7–8 µm apart over cm; the
  practical mark is a uniform gradient (0.13 T/m over 18 µs), a different, kick-based mark (the Stern–Gerlach
  "Humpty-Dumpty" limit); He* 2³S₁ is spin 1 (V = cos²(θ/2); the engine has spin ½ only).
* **Electrons: not realistic** [weakens] — the beams overlap 0.13 mm (9 ps) behind the 2013 slits; a transverse field
  that turns the spin by π deflects the beam itself (4 T, 21 µm cyclotron radius). The electron route is a photon
  marker (Henke et al. 2026), outside the engine's physics.
* [weakens] **"Delayed" adds nothing to the pattern** beyond a static mark at the same plane: the two differ only by the
  longitudinal Stern–Gerlach delay, 10⁻⁶–10⁻⁸ of a 3 µs detector timing. Arrival-time effects visible in a λ-sized
  simulation are a scale artefact (their ratio to the flight time is θλ/(2πL): 1.3×10⁻² in the simulated geometry,
  ~10⁻¹⁰ in the real ones).

### 2.4 Feasibility and the computed results (`r02_delay.py`; `r02_sweep_h5.txt`, `r02_conv_h6.txt`, `r02_convs_L20_*.txt`)

**Set-up** (*computed*): r12's plate with a = 4λ, d = 16λ, w = 2λ, V₀ = 3E₀, edges 0.2λ, L = 40λ, σx = 20λ, σz = 1.5λ,
λ/5 (461 × 355 points), E₀dt = 0.1, e_m = 1λ, θ = 180°; the switch given by the packet centre's free-flight position
z_c. Overlap lengths z_ov = 23λ, z_full = 64λ: the screen stands at 0.62 z_full.

| z_c of the switch (λ) | s | delayed mark: V_tot | mark: V of the ±x outcomes | unmark (mark at −2λ): V_tot |
|---|---|---|---|---|
| −2, 3, 6 | < 0.007 | 0.0000 … 0.0001 | 1.000 / 1.000 | 1.0000 (at 6) |
| 12 | 0.015 | 0.0044 | 0.998 / 1.009 | 1.0031 |
| 15 | 0.029 | 0.014 | 1.015 / 0.995 | 1.0050 |
| 18 | 0.063 | 0.093 | 1.04 / 0.88 | 0.962 |
| 24 | 0.092 | 0.294 | 1.05 / 0.49 | 0.773 |
| 32 | 0.100 | 0.624 | 1.11 / 0.12 | 0.494 |
| 36 | 0.107 | 0.809 | 1.14 / 0.47 | 0.311 |
| 40 (the screen) | 0.118 | 0.938 | 1.11 / 0.76 | — |

* [useful] **The overlap rule**: while s ≲ 0.03 a delayed mark removes the fringes as fully as one at the slit
  (V ≤ 0.014) and an unmark restores them (V ≥ 0.997); once s ≳ 0.06 a late mark leaves fringes (0.94 at the screen) and
  a late unmark no longer restores them (0.96 → 0.31). Near the axis the late mark's fringes reappear later still
  (windowed Fourier V 0.04, 0.24, 0.56, 0.85 at z_c = 28, 32, 36, 40). A 90° mark gives V = 0.7071 (|cos 45°|); the
  tilted axis (n = (0, 1, 1)/√2) gives near-axis V = 0.711 and a fringe shift of −90.5° (closed form 0.7071, −90°).
* [useful] **No crossing, computed**: every mirror-symmetric run with a real overlap (unmarked, every mark and unmark
  moment, the pulses, the 90° mark, the uniform rotation) gives a crossing measure ≤ 1.9×10⁻¹⁵ per particle (BST and with
  Holland's term); the tilted axis gives 8.5×10⁻⁴ (BST) and 2.0×10⁻³ (with the spin term). Crossings are a signature of a
  complex overlap; the two guidance laws differ by ≈ 2.4 there.
* **Checks**: norm + absorbed − 1 within −5.2×10⁻¹³ … −4.7×10⁻¹³ in every run; the uniform rotation against its closed
  form 4×10⁻⁸ (+z), 1.3×10⁻⁶ (+x), 2.5×10⁻⁶ (total) of the peak — limited by the runs' stopping rule (base and
  continuation stopped at different steps), not by the rotation (the same lesson as R03's first pipeline: shared C4,
  §4); the unmarked self-fit γ = 1 to 10⁻¹⁵.
* **Convergence** (L = 20λ at λ/5, λ/6, dt/2; L = 40λ at λ/6): V by the fit changes ≤ 4×10⁻⁴ with the grid and
  ≤ 1.1×10⁻³ with dt; the BST crossing measure of the tilted axis is converged (3.988, 4.012, 3.989×10⁻⁴ at L = 20λ;
  8.457 → 8.484×10⁻⁴ at L = 40λ); **with Holland's term it is not** (1.155×10⁻³ at λ/5 against 6.32×10⁻⁴ at λ/6;
  1.99 → 1.23×10⁻³ at L = 40λ) [neutral]: R02-E3's verification must settle it before the world shows Holland's
  trajectories.
* **Cost**: 2.0×10⁻⁷ s per grid point per spinor step; the base 95 s, each continuation 64–128 s; the 33-run sweep
  16.5 min wall on 4 cores; ~0.5 GB for 4 processes. Per atlas point with 600 Bohm particles, the companion and the
  reference geometry ≈ 3–5 min of one core (*estimate*). **Effect against error**: V spans 0 … 1 against ≤ 1.1×10⁻³.
* [error in earlier, D-R02's own] the first sweep summed two runs' records where runs shared a snapshot in one pool
  chunk, and quantised the pulses' angle by dt (V 0.02 instead of 0); found by impossible numbers, fixed; consequence
  for the engine: a pulse's rotation must be exact per step (∫g over the step).
* [neutral] The two-path fit is exact only for real overlaps and marks applied while the beams are apart; otherwise it
  returns a summary (residual reported) and the windowed Fourier visibility is reported beside it.

### 2.5 Engine extensions for R02 (the shared ones in §4)

What exists: the Pauli step as an exact 2 × 2 exponential per point; `SplitOperator.rebuild(b=…)` (r12's live θ);
`plane_values`/`plane_flux`; Holland's term in 3-D only; `core.quantum.marks`; r12's `MarkCalibration`;
`bohm` for spinors; `scene.PathMarker`. The prototype `r02_delay.py` runs on these. To add: the time-dependent spin
coupling (shared C1: each half potential step uses ∫g over that half step, so the angle is exact for any dt and any
switching moment) and the spin-resolved record (shared C2); **R02-E3** Holland's term in 2-D (`Grid.current(spin_term=True)`
for a y-uniform state; verification: zero divergence spectrally, equal to the 3-D term on a y-periodic grid; 0.5
agent-day); **R02-E4** the world's apparatus (mark and unmark regions, moments, pulse length, the detector-qubit variant,
the gradient variant, the crossing measure with a check against the ensemble's counted crossings, the path split;
2–3 agent-days); **R02-E5** (optional) spin 1 for He* (Wigner d¹ as verification; 1–1.5 agent-days); **R02-E6**
(optional) a paraxial companion at real scale in `theories.approx` (no mark → the known pattern; a mark at the slit
plane → `marks.py`'s Born rule; 1 agent-day). No new solver.

### 2.6 The world (later, with R08): screens and atlas

`r02_…_2d` on r12's `Simulation` as r13 is (the folder keeps the plan id; if R02 and R08 become one world, R08's entry
must be marked as covered by it in the registry: `visualizations/RULES.md` §8 drops a planned item only when its folder
exists). Reference set-up (*estimate*): a = 3λ, d = 10λ, w = 2λ, V₀ = 3E₀, L = 60λ (2 z_full), σx = 20λ, σz = 1.5λ,
λ/5, the neutron at λ = 1 nm as a scaled geometry. **Watch**: «A mark switched after the slits» (Bohm trajectories
coloured by slit stay on their side) and «The same switch, late». **Explore**: «Moment of the mark» (15 moments × θ
{90°, 180°} = 30), «Moment of the unmark» (12), «Pulse and field edge» (τ {0, 0.25, 1, 4} × e_m {0.5, 1, 2}λ × 2
moments = 24), «Rotation axis» (6 tilts: where trajectories do cross and the fringes move) — 72 points, ≈ 1–1.5 h at
`--jobs 4` (*estimate*, tight), ≈ 11 MB with four wave images per point + ~3 MB of Watch: **over the 12 MB target**
unless cut (wave images on «Moment of the mark» only).

### 2.7 Results' status

[weakens] novelty narrow and computational; Dürr & Rempe 2000 unread. [weakens] "delayed" adds nothing beyond a static
mark at the same plane. [useful] the overlap rule with exact numbers on a real plate (textbook in kind). [useful] the
no-crossing result (≤ 2×10⁻¹⁵ in every symmetric real-overlap run; 8.5×10⁻⁴ with a tilted axis). [error in earlier,
hypothesis, for the r12/R08 check] r12's test and R08's premise (§0 item 2). [useful] a neutron experiment design
(count rates not obtained). [weakens] He* and electrons: no realistic path-local mark.

### 2.8 Why R02 merges with R08, and the defaults for that later world (D-R02's six questions)

R02 and R08 share every extension, and R08's premise — the share of trajectories that cross the axis against the mark
angle — is zero for an ideal symmetric mark at every θ: R08 becomes "what in a real mark makes trajectories cross" (the
rotation axis, the channel's side effects), which is exactly R02's «Rotation axis» screen. The integrator recommends
one world «Marks in space and time» in RB3 with R08 (global Q1). Defaults for it:
1. One world for R02 and R08 (not a separate R02; not R02 dropped), ranked after R01 and R03.
2. Claim: «an exact benchmark of the textbook prediction, with a design study for a neutron double-slit experiment» —
   not "the first exact computation of a delayed mark with massive particles"; Dürr & Rempe 2000 read before any claim.
3. Species: the neutron and r12's detector qubit (any particle); He* with spin 1 and the gradient mark only if the
   owner wants the atom route (its natural home a separate set-up); electrons refused with the reason (§2.3).
4. The analyser direction: detents every 15°, computed exactly from the stored flux matrix.
5. Site budget: wave images only on «Moment of the mark».
6. The paraxial real-scale companion R02-E6: yes (it gives the neutron experiment's numbers at true size).

---

## 3. R03 «Higher-order interference in real slits: Sorkin's κ for matter waves» — a bench for the systematic floor

### 3.1 The question, the rivals, the measurables

**Open question.** How large is the Born-rule-preserving κ that a real plate's boundary conditions produce for matter
waves — the floor a Sorkin test must beat — and how does it depend on the wall's nature, its thickness, a/λ, the
distance and how a slit is closed?

**Rivals.** (P1) κ = 0: closures assumed not to change the other slits' amplitudes (the naive test). (P2) κ ≠ 0 from
connected ("looped") amplitudes of the exact linear equation; thin-slit Fraunhofer estimate |κ| ≲ 0.03 λ^{3/2}/(d^{1/2}a)
(Sinha, Vijay & Sinha 2015: «In all examples we have numerically verified that this is a strict upper bound»). (P3) a
genuine third-order term (Born-rule violation), independent of the apparatus; the world gives (P2) as the floor to
exceed and cannot test (P3).

**Measurables.** Eight runs per point (A, B, C, AB, BC, AC, ABC and the closed plate), every numerical choice shared.
ε = P_ABC − P_AB − P_BC − P_AC + P_A + P_B + P_C − P_0, κ = ε / P_ABC(centre) (Sawant et al.'s normalisation). Near field:
the time-integrated flux through a screen plane (what a detector at finite distance records from a real packet); far
field and any distance at one energy: the stationary response on a line behind the plate, propagated by the exact
angular spectrum. The connected amplitudes c_T (Möbius inversion over the eight closures, A_S = Σ_{T⊆S} c_T), with the
closure's quality: the leak c₀/c_A and the scattering of a closed slit's surroundings into its neighbours, |c_AC|/|c_A|.
A researcher would use them before an experiment to choose the closure, the wall and the energy, and to see κ's floor
and which connected amplitude carries it, at scaled size.

### 3.2 Prior art, and the numerical floor

**Prior art** (D-R03's re-check) [weakens]: the exact-wave-equation κ of a thick plate exists for light — De Raedt,
Michielsen & Hess, PRA 85, 012101 (2012), 2-D FDTD, «κ (θ = 0) = 4 × 10−5» for an idealised Sinha device, and two plug
geometries whose angular distributions «differ on the one-percent level». For a hard (Dirichlet) wall the monochromatic
Schrödinger problem *is* the scalar Helmholtz problem, so a hard-wall matter-wave κ is new numbers, not new physics. A
2-D TDSE triple slit with a finite barrier appeared on 30 Nov 2026 (Rozenman & Bush, arXiv:2611.40334: «a rectangular
barrier Vmax = 400 of thickness 0.25 λF») without κ — the obvious next step of that group. Matter-wave experiments do
not plug slits: Cotter et al. 2017 explain that a blocking mask «would need to be in the vicinity of 100 nm of the
diffraction mask, where the strong Casimir interaction between the two masks would modify the transmission function»;
Tavabi et al. 2019 found their closing wire «not completely opaque to 300 kV electrons». The literature's matter-wave κ
values come from thin-screen path integrals and 1-D Gaussian-slit models and disagree by ×10; de Brito et al. 2021
call the multi-slit barrier an «overwhelmingly difficult problem even if treated numerically»; the main group's 2025
review ends «The search for a genuine non-zero Sorkin parameter continues». Missed before (§0 item 3): Barnea et al.
2018; also Kanthak et al. 2024 (a time-dependent GPE Sorkin parameter without slits). **Not done**: κ for walls that are
not mirrors, how the closure mode moves κ, κ against a/λ for thick plates, the connected-amplitude decomposition.
Real plates are out of reach: one κ of Bach et al.'s electron plate needs ≥ 4.1 CPU-years and ~200 GB per run on the
engine's split operator (*computed*, `species_floor.txt`); other species 10¹–10⁸ CPU-years.

**The numerical floor** (*computed*, geometry S1: Bach et al.'s ratios d = 4.4a, w = 1.6a at a = λ, reflecting wall
2.5E₀ with 0.5λ edges, L = 8λ, σz = 2λ; `r03_conv_S1.txt`):
* [useful] **Round-off floor of the eight-run combination 3×10⁻¹⁵** (null test: closures applied to the initial wave,
  ε = 0 exactly; `r03_null_S1.txt`).
* [error in earlier, D-R03's first pipeline] runs stopped each at its own norm threshold gave κ_null = 1.7×10⁻⁹ near,
  8×10⁻⁷ far; with **one common end time** for the eight runs → 3×10⁻¹⁵. A second end-time error left 3×10⁻⁴ of the norm
  in a mask's gap; the end time is now 1.1 × the slowest closure's time to norm < 10⁻⁹ (two passes, resume
  bit-identical), and every set records each run's leftover against κ² (norm_left ≤ 10⁻² κ_scale²).
* [useful] A hard cut of the far-field line leaks (κ_far(0) moved 1.3×10⁻⁵); a 4λ raised-cosine taper: 4×10⁻⁸.
* [useful] **Near field converged**: κ_near(0) = −3.1866×10⁻⁴ from λ/7 to λ/16 (spread 2×10⁻⁸). Error budget over
  |x| ≤ 6λ: time step 4.4×10⁻⁷ at E₀Δt = 0.1 (second order; 4×10⁻⁸ at the centre), absorbing layers ≤ 1.6–2×10⁻⁷,
  grid 2.7×10⁻⁸, window 6×10⁻¹⁰; total ≤ 5×10⁻⁷ = 10⁻³ of max|κ_near| (4.65×10⁻⁴), while one run's pattern error is
  9×10⁻⁵ of its peak: the eight runs' errors cancel to 99.5 %; what is left is a relative error of κ.
* [weakens] **Far field at one energy: a floor of ~1×10⁻⁵–2×10⁻⁵, unexplained**: max|κ_far| (|θ| ≤ 30°) = 1.82–1.99×10⁻⁴
  in every variant, but κ_far(0) scatters −6.5×10⁻⁶ … −4.6×10⁻⁵ non-monotonically with h and the absorbers; run length
  and line position change nothing (≤ 3×10⁻⁷: the time-truncation hypothesis refuted). Far-field values below ~2×10⁻⁴
  are not resolved. Candidates: grazing reflection of the side absorbers, the line's taper. **R03's engine step E2
  must find the cause before the world shows far-field κ below 10⁻⁴** (§0 item 2).
* [useful] A second route for E2: the time-integrated flux at L against the energy integral of the propagated
  stationary fluxes (Parseval): 2.5×10⁻⁴ of the peak, total 10⁻⁶ (`check_energy_parseval.txt`). Another packet (set A's
  a = λ run) gives max|κ_far(E₀)| = 2.03×10⁻⁴ against S1's 1.84–1.90×10⁻⁴: the stationary far field is packet-independent
  within the floor.
* **Decomposition at θ = 0**: |c_A| = 0.31, |c_B| = 0.38, |c_AB| = 7.2×10⁻⁴, |c_AC| = 2.4×10⁻⁴, |c_ABC| = 1.1×10⁻⁵, |c₀| =
  1.4×10⁻⁴ (units of |A_ABC|); the looped-pair terms give −3.0×10⁻⁵ of ε/|A|² = −1.2×10⁻⁵: κ is a small residual of
  cancelling loop terms.

### 3.3 Results of the run sets (*computed*, λ/8 unless stated; each a hypothesis until reproduced)

**W1 — how a slit is closed, and what the wall is** (`r03_table_W1.txt`; S1's geometry):

| variant | closure | wall | max\|κ_near\| | κ_near(0) | max\|κ_far\| | leak c₀/c_A | \|c_AC\|/\|c_A\| |
|---|---|---|---|---|---|---|---|
| plug | plug of the wall's material | reflecting 2.5E₀ | 4.65×10⁻⁴ | −3.19×10⁻⁴ | 2.1×10⁻⁴ | 4.6×10⁻⁴ | 7.6×10⁻⁴ |
| absplug | absorbing plug | reflecting 2.5E₀ | 4.35×10⁻⁴ | −2.77×10⁻⁴ | 3.9×10⁻⁴ | 9.2×10⁻⁴ | 7.6×10⁻⁴ |
| black | plug of the wall's material | black (absorbing) | 3.5×10⁻⁴ | −1.31×10⁻⁴ | 4.9×10⁻⁴ | 1.8×10⁻² | 3.5×10⁻⁴ |
| black_reflplug | mirror plug | black | 1.6×10⁻³ | +1.39×10⁻³ | 1.6×10⁻³ | 1.3×10⁻² | 1.9×10⁻³ |
| V5 | plug | reflecting 5E₀ | 7.8×10⁻⁴ | −5.14×10⁻⁴ | 7.8×10⁻⁴ | 3.1×10⁻⁴ | 1.1×10⁻³ |
| front1 | mask 1λ before | reflecting 2.5E₀ | 2.1×10⁻² | −4.3×10⁻⁴ | 3.6×10⁻² | 0.57 | 0.25 |
| front3 | mask 3λ before | reflecting 2.5E₀ | 4.7×10⁻² | +3.1×10⁻² | 2.5×10⁻² | 2.5 | 0.055 |
| back1_zf4 | mask 1λ behind | reflecting 2.5E₀ | 8.7×10⁻² | −1.05×10⁻² | 0.15 | 0.56 | 0.25 |
| thin0.5 | plug | reflecting, w = 0.5λ | 7.1×10⁻⁴ | −6.3×10⁻⁵ | 6.8×10⁻⁴ | 1.3 | 1.1×10⁻³ |

* [useful, hypothesis] **Plug against absorbing plug**: κ_near(0) moves 13 % (~100× the near-field error), max|κ_far|
  ×1.9; a plug that differs from the wall (a mirror plug in a black wall) raises κ ×3–8. [error in earlier, the
  coordinator's log: "κ_far(0) ×13" compared a far value at the floor.]
* [weakens] **The hard-wall limit is not reached**: V₀ 2.5 → 5E₀ raises κ ×1.7 (near), ×3.8 (far); the engine's
  resolution rule caps V₀ at 5.6E₀ for this packet at λ/8 (*computed* from the rule). A black wall of 1.6λ leaks 1.8 % of
  a slit's amplitude; a 0.5λ wall at 2.5E₀ is transparent (c₀/c_A = 1.3), so no thin-slit comparison is possible at λ/8.
* [useful; error in earlier ×2] **Masks**: D-R03's first reading, "a mask–plate resonator", was wrong; the coordinator's
  correction, "the masks leak, so κ is incomplete closure", is not right as stated either: a leak that is the same
  whatever the other slits do is affine in the closures and cancels exactly in ε (D-R03b's inline check: 1000 random
  leaky closures with a background, |ε|/|A_ABC|² ≤ 3×10⁻¹³; to become a unit test of R03-E1). What makes κ ~ 10⁻²–10⁻¹
  is that the mask scatters a closed slit's surroundings into the open neighbours (|c_AC|/|c_A| = 0.06–0.25 against
  7.6×10⁻⁴ for a plug), while it passes 0.6–2.5 of a slit's own amplitude: at 1–3λ a mask is not a closure. Real masks
  sit 10³–10⁶λ from the plate, out of reach.

**T1 — a window in a light sheet** (`r03_table_T1.txt`; the ultracold-atom set-up, the only one computable at real size,
λ_dB ≈ 3 µm: a Gaussian sheet of 1/e² radius 0.5λ and height 6E₀; slits A, C of 1λ at ∓2λ; B a window lowered to V_B;
λ/10):

| V_B/E₀ | 0 | 0.6 | 1 | 1.5 | 2 | 3 |
|---|---|---|---|---|---|---|
| window's direct amplitude \|c_B\|/\|c_A\| at E₀ | 1.12 | 0.88 | 0.35 | 0.096 | 0.032 | 0.0055 |
| max\|κ_far\| at 0.8 / 1 / 1.25 E₀ (×10⁻³) | 5.1 / 1.9 / 3.1 | 5.7 / 6.1 / 1.7 | 3.8 / 5.5 / 7.0 | 2.4 / 2.5 / 1.8 | 1.9 / 1.6 / 0.86 | 1.2 / 0.86 / 0.47 |
| max\|κ_near\| (×10⁻³) | 4.5 | 10.0 | 3.0 | 2.3 | 1.6 | 1.0 |

* [useful, hypothesis] **κ is not carried by the tunnelling wave**: from the open hole to 3E₀ the window's amplitude
  falls ~200× and κ only 2–7× (far, by energy; 4× near); the looped-pair terms carry 52–102 % of ε(0) in 17 of 18 cases.
  The window changes the wall next to the open slits, which enters ε through c_AB, c_BC, c_ABC whatever B transmits.
  The prior-art remark "a leaking wall makes κ ≠ 0 trivially" is refined: the size of κ is not the leak's. The largest κ
  is at a window near the particle's energy (V_B = 0.6–1E₀). Internal check: |c_AC|/|c_A| identical in all six variants.
  [weakens] One grid; the sheet itself leaks c₀/c_A = 2–9×10⁻³; the far floor not measured for this geometry.

**A — κ against a/λ** (`r03_table_A.txt`, `r03_scaling_fit.txt`; Bach et al.'s ratios, a = 0.5, 0.75, 1, 1.5, 2, 3λ;
σz = 0.6λ; five energies 0.7–1.3E₀ per run, a/λ_E = a√(E/E₀)):
* [error in earlier, the set's run length] a = 3λ and 4λ failed the leftover check with t_max = 60. Measured
  (`norm_trace.py`, `r03_trace_*.txt`): the leftover decays exponentially with a fixed spatial share, e-fold time ≈ 1.0
  (a = 1.5λ) and 2.2 (a = 2λ) (*computed* from the traces), ~6.9 for a = 3λ (from the re-run's settling); **its spectrum
  sits at the slit channel's symmetric near-cutoff modes**: at a = 2λ, 60 % at E/E₀ 0.5–0.7 and 11 % at 1.3–1.6 (hard-wall
  cutoffs of modes n = 3, 5: 0.56, 1.56E₀), 71 % within the slits' span, 24 % in the plate — a physical resonance of the
  thick slits, not an absorber artefact [useful] (D-R03b's numbers, **reproduced by the integrator's re-run**:
  `r03_trace_a2_ABC_spectrum.txt`: 0.599, 0.106, 0.714, 0.241, e-fold 2.24). a = 3λ re-run with a cap of 160 (valid:
  end time 112.6, leftover ≤ 7.8×10⁻⁴ κ², 263 s per run = 35 CPU-min per κ); a = 4λ not re-run (~1.7 CPU-h per κ,
  *estimate*).
* [useful, hypothesis] **A slow fall under structure, not a power law**: over 29 points above 10× the far floor (a/λ =
  0.42–3.42, 0.91 decades) log10 max|κ_far| = −3.090 + p log10(a/λ), p = −0.57 (leave-one-run-out jackknife s.e. 0.17,
  range −0.63 … −0.45); rms residual 0.29 decades, max 0.67; a flat line gives rms 0.32, Sinha's −1.5 gives 0.38;
  18 sign changes of successive differences in 29 steps; Spearman −0.53 (permutation p = 0.002). At fixed geometry κ
  moves ×23 between energies 0.7–1.3E₀ (a = 0.5λ). One geometry series, one wall, one grid.
* [weakens] **The odd-mode-cutoff hypothesis** (κ peaks near a/λ = n/2, n odd; post hoc on a ≤ 2λ): with a = 3λ the 11
  points within 0.15 of a cutoff are higher by 0.27 decades (p = 0.018), by 0.16 on the fit's residuals (p = 0.082);
  **the test fixed before the a = 3λ re-run failed**: its points at a/λ = 2.51 and 3.42 were predicted above the a ≤ 2λ
  line (5.5×10⁻⁴, 4.7×10⁻⁴, recorded in D-R03b's dated log before the re-run) and came out below it (3.8×10⁻⁴, 3.5×10⁻⁴).
  The soft edges shift the cutoffs by an unknown amount: weakened, not refuted. [error in earlier, D-R03b's draft: it
  quoted the a ≤ 2λ test statistics (0.32 decades, p = 0.007; 0.22, p = 0.046), which no kept output holds; the numbers
  here are `r03_scaling_fit.txt`'s.]
* [neutral] Near field (energy-integrated, the Fresnel number differs between runs): max|κ_near| = 1.5×10⁻³ … 7.7×10⁻⁵
  for a = 0.5 … 3λ, non-monotone. [useful] Measured κ is 0.008–0.38 of Sinha's thin-slit estimate at every valid point.
* [weakens] **No real-size κ**: the fit's extrapolation with its jackknife range and ±2 rms residuals gives 1×10⁻⁵
  (3×10⁻⁶ … 1×10⁻⁴) for Bach et al.'s electron plate (a/λ = 1240) and 4×10⁻⁶ (6×10⁻⁷ … 5×10⁻⁵) for neutrons, He* and
  C₆₀; the spread does not contain the thin-slit estimate (3×10⁻⁷; 10⁻⁸). A slope this shallow would put κ above the
  thin-slit estimate beyond a/λ ≈ 22 (the integrator's arithmetic from the fit's line and the formula at d/a = 4.4),
  which Sinha et al. found a strict upper bound for thin slits: either the slope steepens beyond the computed range or
  the bound does not hold for thick reflecting plates. The data cannot tell; the world must not show a real-species κ.

### 3.4 Physics and every approximation

The equation iħ∂_tψ = [−ħ²∇²/2m + V(r) − iW(r)]ψ in the plane of slits long along y, a non-interacting particle. The
wall has one of three standard types (a world parameter with a stated standard value): **reflecting** (V₀ > E, W = 0:
optical barriers, 2DEG gates), **black** (V = 0, W > 0: the Kirchhoff screen; neutrons on boron, sticking atoms and
molecules), **penetrable** (a light sheet or gate of height ~E). Why κ ≠ 0 and why the method's error is relative: κ
vanishes exactly when the eight amplitudes are affine in the closures (leaky closures included, if each leak is
independent of the others); every term of ε contains a connected amplitude c_T with |T| ≥ 2. A discretisation error
local to one aperture is part of that aperture's own amplitude and cancels; what reaches κ is the error of the connected
amplitudes (relative) plus anything numerical that couples apertures (absorber reflection, periodic wrap, truncation in
time): the absolute floors §3.2 measured.

Approximations, stated in the drawer and README: (1) 2-D slits; (2) non-interacting particles (for a BEC the scattering
length tuned to zero, ³⁹K near its zero crossing; an interacting condensate has a genuine I₃ ≠ 0 of its own, a
different effect); (3) a static wall (no recoil, phonons, surface decoherence; a black wall re-emits nothing; incoherent
backgrounds per aperture cancel exactly, one depending on two apertures would not and is not modelled); (4) **the
size**: real plates have a/λ = 10³–10⁵, the world computes a/λ ≤ ~2–3 with a species' d/a, w/a; (5) edges of 0.5λ
(they shift the channel's cutoffs); (6) wall height below 5.6E₀ at λ/8; (7) finite packets (far field per energy
stationary, near field energy-integrated); (8) absorbing layers and a flux plane as detectors; (9) non-relativistic.

### 3.5 Engine extensions for R03 (the shared ones in §4)

What exists and is enough for the prototype: `schrodinger_nd` (Strang split operator, V − iW, absorbing layers with
measured reflection, plane fluxes to 32nd order, fp64 only — the GPU kernel refuses fp32 because over «thousands of
steps: the fp32 round-off accumulates in the norm and the phase», the right call: a κ of 10⁻⁴ needs the eight patterns
to 10⁻⁸ relative); `scene.smooth_interval` and the resolution rule; `scene.SlitWall`; r12's apparatus.

* **R03-E1 `core.quantum.sorkin`** (new, kind "method"): ε, κ in both normalisations, I_jk, the Möbius inversion into
  c_T and the exact grouped decomposition of ε, and **the closure-quality readouts c₀/c_A and |c_jk|/|c_j|** with every κ.
  Verification: the decomposition reproduces ε to round-off for random amplitudes; ε ≡ 0 for affine amplitudes,
  including random aperture-independent leaks and a background; Sinha 2010's normalisation as a unit test. Size S.
* **Shared C3** (§4): the line recorder at many energies and angular-spectrum propagation; refuses a line not in free
  space (D-R03's first back-mask run put it inside the mask: a void far field); **the far-field floor to be explained
  here**.
* **Shared C4** (§4): the common end time and the leftover check, with the leftover's decay recorded (so a point's cost
  is known before an atlas is planned); the null test as a unit test (|κ| < 10⁻¹³).
* **R03-E4** (world apparatus): per-aperture states and closure modes (open; plug of the wall's material; plug with its
  own V, W; a separate strip before or behind; a lowered window), the wall a slab or a Gaussian sheet. Verification: the
  eight configurations' potentials differ only inside the closed apertures; a plug of the wall's material equals the
  plate built without that slit, bit for bit.
* **R03-E5** (optional, `theories.models`): named wall materials per species (mean inner potential and absorption for
  electrons, Fermi pseudopotential for neutrons, Casimir–Polder for atoms) — sources not checked in this design.
* **R03-E6** (not now): a stationary modal solver for hard walls at large ka (Bach's plate ~1.5×10⁴ unknowns, minutes to
  an hour, *estimate*) — a real-size κ only for a mirror wall, which no matter-wave experiment has.

Precision: fp64; tests compare κ with tolerances ≥ 10⁻¹² absolute or relative to the converged value (CI's CPUs change
round-off at 10⁻¹⁵).

### 3.6 Feasibility, screens and atlas

**Measured cost per κ** (eight runs, four in parallel; CPU-min = Σ s per run / 60): a = λ plugs and walls 2.0–2.7;
a = λ masks 7.5–8.1; the light sheet 2.6–2.7; set A: a = 0.5–1λ 1.7–1.9, 1.5λ 3.5, 2λ 8.1, 3λ 35; S1 at λ/16 9.2. From
a = 2λ to 3λ the cost grows ×4.3 for ×1.6 grid points: the channels' ringing sets the end time. Memory (*estimate*): a
525 × 400 field is 3.4 MB in complex128; a run well under 0.5 GB.

**The world** (*proposal*): `r03_sorkin_plate_2d` (research, on r12's `Simulation` as r13 is; full player; screens
without Lab work, as r14). The header states the scaled geometry and the species whose ratios it uses; no real-species
κ. **Watch**: «Eight runs for one number» (the eight closures side by side, ε(x) building up, κ_near with its error
bar) and «Where κ comes from» (the looped wave ψ_AB − ψ_A − ψ_B + ψ₀, exact by linearity; then a mask's scattered wave
entering the open neighbour; the connected amplitudes at θ = 0). **Explore** (every point: κ_near(x), κ_far(θ), the
connected amplitudes, c₀/c_A, |c_AC|/|c_A|, the leftover check):

| screen | axes × values | κ points | CPU-min (host) |
|---|---|---|---|
| «Closing a slit» (a = λ) | wall {reflecting 2.5E₀, reflecting 5E₀, black} × closure {own plug, other plug, mask 1λ before, mask 1λ behind} | 12 | ≈ 64 |
| «Slit width» | a ∈ {0.5, 0.75, 1, 1.25, 1.5, 1.75, 2}λ × 13 energies from the same runs | 7 | ≈ 30 |
| «Wall» (a = λ, plug) | V₀ ∈ {1.5, 2.5, 3.5, 5}E₀ × w ∈ {0.8, 1.6, 3.2}λ | 12 | ≈ 32 |
| «Window in a light sheet» | V_B ∈ {0, 0.6, 1, 1.5, 2, 3, 4.5}E₀ × window width {0.5, 1, 2}λ (energies free) | 21 | ≈ 57 |
| distance L | from the stored lines (C3) | 0 | 0 |
| Watch | two recordings | 2 | ≈ 10 |
| **total** | | **54** | **≈ 195 ≈ 3.3 CPU-h** |

CI (*estimate*): ≈ 50 min on four CPUs at host speed, ≈ 1.6 h with a ×2 margin. Adding a = 3λ costs 35 CPU-min (≈ 1.9 h
with the margin, at the edge); a mask sweep (12 points × ~8 CPU-min) would exceed 2 h. Out of budget at any size: a ≥ 4λ,
the hard-wall limit (V₀ ≫ 5E₀ needs h ≲ λ/14 at 20E₀, ×5–10 per κ, *estimate*), real sizes. **Site** (*estimate*):
~80 kB per point (reduced records and two small wave images) × 52 points ≈ 4 MB, Watch ~2–3 MB: **~6–7 MB**.

### 3.7 Results' status

[weakens] novelty medium–low as physics, medium as a systematic-error tool. [useful] the floor: round-off 3×10⁻¹⁵,
near-field κ to 10⁻³ relative. [weakens] far-field floor ~2×10⁻⁵ unexplained. [error in earlier] the per-run norm stop
and the mask runs' end time (fixed); t_max = 60 for a = 3, 4λ (a = 3λ re-run, 4λ dropped). [useful] the ringing is the
channels' near-cutoff modes (reproduced by the integrator). [useful] closure mode: own plug ≈ absorbing plug, mismatched
×3–8. [error in earlier] the mask readings (resonator; leak) and the coordinator's ×13. [weakens] hard-wall limit not
reached. [useful] κ(a/λ): a slow fall under ±0.3-decade structure, not Sinha's −1.5. [weakens] the cutoff hypothesis
failed its pre-registered test. [weakens] no real-species κ. [useful] T1: κ not carried by the tunnelling amplitude.
[neutral] κ below the thin-slit estimate everywhere computed.

### 3.8 Defaults the integrator recommends unless the owner says otherwise (D-R03's eight questions)

1. **Claim**: «a bench for the systematic floor of Sorkin tests» — κ of scaled plates against closure, wall and a/λ,
   with the looped amplitudes and the closure's quality shown; every real-size number a labelled hypothesis or absent
   (not "κ of real plates", which is not computable).
2. **Lead control**: the closure mode («Closing a slit» first), «Slit width» second.
3. **Walls**: three types with standard values now; named materials per species only for a later species-specific world.
4. **Hard walls and large plates**: the world shows finite walls and says the hard-wall limit is not computed; plus a
   recorded offline run at λ/16 for V₀ ∈ {10, 20}E₀ (not in CI) as a fixed record; the modal solver E6 not now.
5. **Main measurable**: the near field (energy-integrated, resolved to 10⁻³ relative); the far field per energy beside
   it with its floor shown, and no far-field κ below 10⁻⁴ until E2 explains the floor.
6. **Masks**: two points of «Closing a slit» with their leak and scattering shown; a mask sweep only as an offline record.
7. **The light-sheet window**: kept as a screen (the only set-up computable at real size), after a convergence check
   of T1 in the world's step.
8. **Real species**: no real-species κ; each species' scaled geometry, the literature's thin-slit numbers as literature,
   and the measured/thin-slit ratio over the computed range (larger a would extend the range from 0.91 to ~1 decade,
   still three decades short).

---

## 4. The shared engine, and the order of work

What the three set-ups need in common (layer `core` unless stated; `lfphys/LAYERS.md`), each with its verification
(closed forms or second methods; tolerances far above round-off, since CI runs on other CPUs):

| # | extension | used by | verification |
|---|---|---|---|
| C1 | **Time-dependent potentials and couplings in `schrodinger_nd`**: V(r, t) = V₀ + Σ u_k(t)V_k(r), A(r, t) = Σ s_k(t)A_k(r) (the kinetic step's gauge phases at the step's midpoint, recomputed only while s changes), b(r, t) = Σ g_k(t) b_k(r) for the Pauli step with **the integral of g over each half step** (the angle exact for any dt and switching moment); closed-form profiles (switch, ramp, sin² rise, pulse, sinusoid, the instantaneous kick as an exact limit); a switch on a step boundary equals `rebuild`; the Chebyshev route by the exponential midpoint | R01 (A, V), R02 (b), R05 later | dt order (ratio 4 per halving; *computed* 4.02, 4.00, 4.01); gauge invariance A + g(t)∇Λ with −qġΛ in V (*computed* dt², 1.9×10⁻⁵ → 1.2×10⁻⁶); a switch on a step boundary vs `rebuild` (*computed* 4.6×10⁻¹⁵); a uniform b over the window against the closed form U(∫g) ⊗ free evolution; τ → 0 converges to the kick, and the kick equals two scalar runs; g ≡ 1 reproduces the static b bit for bit; norm + absorbed = 1; no force from a pulse while a packet is wholly inside a uniform region |
| C2 | **Spin-resolved and A-aware flux records**: the probability current with the current A(t); `plane_flux_matrix` → the Hermitian 2 × 2 J_ab(x) through a plane; `analyser_flux(J, n)` = (tr J + n·S)/2 | R01 (current with A), R02 (spin record) | flux through the screen = absorbed probability; tr J = `plane_flux`; P_{+n} + P_{−n} = P; a uniform U gives J → U J U†; a product state gives \|⟨n\|χ⟩\|² j |
| C3 | **A line recorder with angular-spectrum propagation**: F_E(x) = ∫ψ(x, z_f, t)e^{iEt}dt at many energies in one run, `angular_propagate(F_E, k, Δz)` (exact, evanescent part kept), the far-field amplitude with a raised-cosine taper; refuses a line not in free space | R03 (far field, distance), R01/R02 (screen distance as a slider) | a free Gaussian packet's F_E in closed form; the time-integrated flux at L against ∫dE of the propagated stationary fluxes (*computed* 2.5×10⁻⁴ of the peak, total 10⁻⁶); **open: R03's far-field floor ~1–2×10⁻⁵ must be explained here** |
| C4 | **One rule for comparing runs**: every family of runs that is differenced (R03's eight closures, R01's run against its no-flux reference, R02's base against its continuations) shares one end time — 1.1 × the slowest member's time to norm < tol (two passes, resume bit-identical) — and records each run's leftover against the effect's scale (R03: norm_left ≤ 10⁻² κ²) and the leftover's decay | R01, R02, R03 | the null test (closures on the initial wave: \|κ\| < 10⁻¹³; *computed* 3×10⁻¹⁵); resume equals an uninterrupted run bit for bit; R02's uniform-rotation check, limited to 2.5×10⁻⁶ by different stopping steps, must reach round-off |

The per-world parts: R01-E3 (Bohm with A(t)), R01-E4 (the line-integral reference, `theories.approx`), R01-E5 (the
scheduled bench); R02-E3 (Holland's term in 2-D), R02-E4 (apparatus), R02-E5/E6 (optional); R03-E1 (`core.quantum.sorkin`),
R03-E4 (apparatus), R03-E5/E6 (optional / not now).

**Order of work** (the integrator's recommendation; reviews of the new parts only, `AGENTS.md` 2026-11-28):
1. **Before any RB1 world** (global Q2): (a) the split-operator / Chebyshev difference of 1.70×10⁻⁴ for a static tube in
   a post — find the cause (not investigated by the steps; its independence of h, 1.695×10⁻⁴ at λ/5 and 1.778×10⁻⁴ at
   λ/10, says it is not a spatial discretisation error) and fix it or state it as a known difference of the routes; (b) r12's crossing test: decompose r12's mark180 crossings into the
   mark's spatial side effects (the in-channel spin-dependent action) and nothing else, correct the test's docstring and
   the README if the no-crossing reading holds, and record it in `STATUS.md` (V26 is the related open item).
2. **C1 + C2 (current with A) + C4**, with their tests; one review.
3. **R01**: R01-E3, E4, E5 and the world `r01_ab_switch_2d` (≈ 4–6 agent-days in all with step 2, *estimate*); its atlas
   records the 88 points; the world's own runs reproduce §1.3 before any claim.
4. **R03** (second): C3 with the far-field floor investigation; R03-E1, E4; the world `r03_sorkin_plate_2d` only after
   the floor is explained (or stated as the far field's resolution and the far-field screens limited to κ ≥ 10⁻⁴).
5. **R02 with R08** later (RB3): C2's spin record, R02-E3/E4, optionally E6.

---

## 5. Questions for the owner (the integrator asks them in Russian; the recommendation first)

**Q1. RB1's composition.**
(a) *Recommended*: R01 now; R03 after its far-field floor is explained (its engine step E2); R02 merged with R08 into
one later world «Marks in space and time». (b) All three as planned in RB1. (c) Pause RB1 and first search for stronger
research set-ups (all three came out narrower than planned: §0 item 1).

**Q2. First fix what was found in the existing engine and r12**, before building RB1: the two routes' 1.7×10⁻⁴
difference for a static flux tube, and the no-crossing reading of r12's test `test_path_mark_lets_trajectories_cross_the_axis`.
(a) *Recommended*: yes, as the first step (§4 item 1). (b) Build RB1 in parallel and fix them later.

**Q3. Wording.** Every claim a hypothesis until reproduced; no «first»; R01's «settles a live dispute» replaced by "the
TDSE agrees with the first-order line integral (to 0.04–0.0016 of the static shift over the computed d), and these
published readings are excluded for this geometry".
(a) *Recommended*: yes. (b) Keep the plan's wording.

**Q4. The per-world details** — R01's four (§1.9), R02's six (§2.8) and R03's eight (§3.8) step questions — follow this
design's defaults unless the owner objects to any of them.
(a) *Recommended*: yes. (b) The owner goes through them one by one.

---

## 6. Notes after the implementation (2026-12-15)

Written at the integration step I-1 after the steps F1 (the routes' 1.7×10⁻⁴), F2 (r12's crossings) and E (R01's
engine) and the reviews R-E1 (the engine, with F1's docstrings and tests) and R-F2 (r12's crossings), processed by
P-E1 and P-F2 (2026-12-15; `reviews/archive/2026-12-15_internal_RB1-engine-R01/`,
`reviews/archive/2026-12-15_internal_RB1-r12-crossings/`); the text above is kept as it was. R01-E5 and the world
`r01_ab_switch_2d` were added after review R-W's processing (below). Every open item is in `STATUS.md` V57. Every number below is a
hypothesis until reproduced by the world's own runs, except where a review reproduced it (said so).

**The owner's answers.** On 2026-12-15 «согласен со всеми рекомендациями» (§5: Q1–Q4, the recommendation each time;
`AGENTS.md` §1): R01 now, R03 after its far-field floor is explained, R02 with R08 later; first the two findings of §0
item 2; every claim a hypothesis; the per-world details by §1.9, §2.8, §3.8.

**What was built against §1.5 and §4.**

| step | built | deviation, with its reason |
|---|---|---|
| F1 | `core.quantum.schrodinger_nd`'s docstrings (how each route closes a periodic window) and two tests in `lfphys/tests/test_schrodinger_nd.py`; no code that runs changed | — (the cause of §1.8 (a): below) |
| F2, P-F2 | `lfphys/tests/test_bohm_mark_axis.py` (the no-crossing statement with its conditions and controls); r12's test docstrings and a new r12 test; r12's README EN/RU; r12's help line (`web/view.js`, `locales/ru.json`) | r12's `viz.py` unchanged; the reading of §2.2 (vi) refined (below) |
| E | C1 for A and V in `schrodinger_nd` (`Profile`s, `DrivenHamiltonian`, the driven split operator, `chebyshev_midpoint`); C2's current with A(t) (`Grid.current`, `plane_flux`, `SplitOperator.flux`); C4 as its own module `core.quantum.run_family` (core, numerics: `common_end`, `WaveRun`, `check_leftover`); R01-E3 in `theories.interpretations.bohm`; R01-E4 as `theories.approx.ab_line_integral` | C1's spin coupling b(r, t) and C2's spin-resolved records (`plane_flux_matrix`, `analyser_flux`) are R02's and wait for it [neutral]; a switch splits a step instead of being aligned to one (below) [useful]; no L/R exponential rise of a real coil (`ramp` and `sin2_rise` stand in for §1.7's «Real interferometers») [neutral]; the driven operator's GPU path written, not run on a GPU [neutral] |
| P-E1 (R-E1) | the line integral's emission time `t_emit`, the reading «no_change» redefined, Bohm's sub-steps clipped at a drive's knots, the common end from the family's start, the refusals `quantum.frozen_drive` and `quantum.state_mismatch` | below |

**The routes' 1.7×10⁻⁴ was the window's faces, not a route difference** [error in earlier] (§0 item 2 (i), §1.5's
table, §1.8 (a), §4 item 1 (a); step F1, its docstrings and tests reviewed with R-E1). r01_verify's set-up has no
absorbers: by T = 3 its scattered packets put 3.8×10⁻⁵ of the probability within 3λ of the faces of the ±20λ periodic
window, and 95.6 % of the routes' difference sits there. With a line integral of A across the window the two routes
close the window differently: the split operator's gauge phases jump where it wraps (every grid line closes with no
line integral of A), the Chebyshev route keeps A periodic (every line keeps ∮A_i as a holonomy). The split operator
converges at dt² to the Chebyshev expansion of its own operator (2.07×10⁻⁴, 5.18×10⁻⁵, 1.30×10⁻⁵, 3.24×10⁻⁶ for E₀dt
0.05 … 0.00625, the same digits with and without the flux), and that expansion differs from the Chebyshev route by
1.6972×10⁻⁴, the number r01_verify saw saturate (1.6975×10⁻⁴); its independence of h (1.695 and 1.778 ×10⁻⁴ at λ/5
and λ/10) is the faces'. Neither closure is the open plane: against a ±40λ window both routes err by the same
1.32×10⁻⁴. In a window the wave does not reach (packet from z₀ = −14λ, ±36λ, T 3.6) the routes agree to the split's dt²
error plus 4.4×10⁻⁶ (the post's steep wall at λ/5, which a finer grid reduces: 8.1×10⁻⁶ → 7.3×10⁻⁷ from λ/5 to λ/10
on a smaller set-up), and r01_tdab's ramp agrees with the Chebyshev midpoint at dt² (5.06×10⁻⁵, 1.27×10⁻⁵, 3.54×10⁻⁶
for E₀dt 0.025 … 0.00625). No route changed [useful: the cause pinned by two tests]; a split operator with the Chebyshev route's closure was built and measured: the routes then agree
at the faces, but it is no closer to the open plane and costs more — not adopted [neutral]. r12 is not affected
(only the split route, absorbers on all four faces: ≤ 3×10⁻¹¹ of the probability within 2 cells of the faces; with the
other closure its pattern changes by 2×10⁻⁷ of the peak) [useful].

**The deficit of a far switch is d/(2πD), not d/(πD)** [error in earlier] (§1.3 «a switch at distance D before the
slits leaves the deficit d/(πD); after the passage, d/(πz)», §1.4 item 1 «to within d/(πD)»; found by step E,
confirmed by R-E1). For paths at ±d/2, F = 1/2 − arctan(2D/d)/π, so 1 − F = arctan(d/2D)/π ≈ d/(2πD) before the
passage, and F ≈ d/(2πz) a distance z after it (R-E1: 1.5902×10⁻² at D = 10d against d/(2πD) = 1.5915×10⁻²). The
computed numbers were right: `r01_scales.txt`'s biprism row 1 ns away, 4.258×10⁻⁵ (§1.4's «4×10⁻⁵»), is d/(2πD). The
test compares 1 − F with arctan(Th/1 ns)/π to 10⁻¹⁴.

**Switches split a step instead of being aligned to one: exact at any time** [useful] (§1.5 «switch on a step
boundary vs `rebuild` 4.6×10⁻¹⁵», §1.6 «the extension aligns a switch to a step boundary»). A profile's knot (a switch,
the ends of a ramp or a pulse) inside a step splits that step there, each part a Strang step of its own length, so a
switch acts at its exact time and §1.6's 8×10⁻⁴ of F from rounding the switch to the step does not arise: the world
can place t_s relative to the computed passage freely. A knot at 0.3 of a step equals the static operators of 0.3 dt
and 0.7 dt composed, bit for bit; on a step boundary a switch equals `rebuild` bit for bit (the prototype's 4.6×10⁻¹⁵
came from the gauge phases of a zero flux: a zero A now takes the free kinetic factor, as the static operator);
ramps shorter than a step converge to the switch as O(τ) (6.70×10⁻⁵, 1.67×10⁻⁵, 4.18×10⁻⁶ for 0.4, 0.1, 0.025 dt).
R-E1 checked it independently: a free packet in a uniform A switched at 0.74 of a step lands at −(q/m)a(T − t_s) to
≤ 2.3×10⁻¹³ of the peak density. Bohm's guidance follows suit since P-E1 (R-E1 E1-3): no Runge–Kutta sub-step
straddles a knot, so a switch inside a guidance interval converges as dt² (2.2×10⁻⁶, 3.1×10⁻⁷, 6.6×10⁻⁸ at dt 0.01,
0.005, 0.0025; step E's first version 3.0×10⁻⁵, 2.8×10⁻⁵, 2.7×10⁻⁵) [useful].

**The emission time in the line integral, and the reading «no time-dependent shift»** [error in earlier, step E's
first version] (R-E1 E1-1, E1-2; R01-E4, §1.1's table). Step E's line integral had no emission time: a flux changed
before the emission counted as changing during the flight, which gave F = 0.960, 0.922 and 0.960 instead of 1 at three
of §1.7's planned «Switch time» points (σz 2.5λ at −4 and −2 d/v, σz 5λ at −4 d/v: with the packet prepared at t = 0,
these switches come before the emission); and its «no_change» reading took the flux before any change of the
profile, which gave 0 for a switch on before the emission. Now the line integral takes the profile at max(t, t_emit)
(the particle is prepared in the flux of its emission time: a change before it is a static flux for the whole flight;
the world passes t_emit = 0), and «no_change» is the static flux the particle starts in — for switches and rectangular
pulses the same as «emission», as §1.1's table has it. The citation of Singleton & Vagenas 2013 is restricted to what
its text says (checked against it by P-E1): for a change on the flight's time scale «One would only have whatever
static AB-phase shift existed before the start of any time variation of the magnetic flux»; for a change slow against
the flight they give the flux of the moment (§1.1, column (iv)), which this reading does not represent. Also from
R-E1: the common end time of C4 counts its 1.1 × from the family's start (with a clock started at 40 the margin had
been 8.06 instead of 4.06; members may enter later, branched from another's state) [useful]; the line integral's
tail error for slow profiles (step E: up to 6×10⁻⁵) is now ≤ 5×10⁻⁸ [error in earlier, step E's first version]. The
literal readings are mixed over the run's arrival times as complex fringes, like the line integral; `r01_analyse.py`
averaged their F linearly (for a whole-quantum switch the two differ) [neutral: a choice].

**r12's crossings: the reading confirmed and refined** [error in earlier in r12 and in §2.2 (vi)] (§0 item 2 (ii),
§2.2 (vi), §4 item 1 (b); step F2, reproduced by R-F2 where said, processed by P-F2; `STATUS.md` V57 (c), V26 (a)).
* r12's test `test_path_mark_lets_trajectories_cross_the_axis` and its README attributed the crossings under the mark
  to lost interference [error in earlier in r12]: a crossing signals a broken mirror symmetry, not lost interference.
  On r12's own bench a mirror-symmetric mark (the spin of the packet's half x > 0 turned about y before the plate, no
  field afterwards) leaves the crossing measure ∫dt∫|j_x(0, z, t)|dz at round-off (1.0×10⁻¹⁵ in the tests' geometry,
  5.0×10⁻¹⁵ in the presets', at 90° and 180°), while r12's mark gives 2.6×10⁻² and 5.4×10⁻³ (reproduced by R-F2 at
  180°). §0's and §2.2's «while the fringes are gone» holds for a mark applied while the beams are apart (D-R02's runs;
  the engine test's exact two-part states), not for this half-packet mark: its sharp 0.2λ edge kicks the σ_y components
  sideways and leaks into the other slit, visibility 0.19 / 0.24 at 180°, more than r12's mark's 0.14 / 0.20 — hence
  «mirror-symmetric», not «ideal». The like-for-like references keep every trajectory on its side too: the same field
  in both slits with opposite signs (visibility 0.136 / 0.068) and an exact which-path mark (0.002); conversely a
  barrier or a well in slit B alone, without spin, makes trajectories cross with the fringes nearly kept (0.89, 0.81).
* The cause in r12: its field keeps one direction, so σ_y commutes with H (R-F2 finding 1: not «b commutes with H»):
  the wave is exactly two scalar waves that cross slit B's channel over a barrier +b₀ and through a well −b₀ and leave it
  changed beyond the turn's phases — in the tests' geometry the well opens the channel's third transverse mode (that
  component passes slit B with 1.39 times the unmarked probability), in the presets' the barrier lifts it to near cutoff
  (a third of that component reshaped, leaving 0.85λ later). Thicker plates (a weaker field for the same turn) cut the
  crossings, 0.026 → 0.0041 for w = λ → 4λ; a single-mode model (turn, phases, amplitudes, delays) gives about half of
  the crossing measure (0.4 in the presets'), the rest attributed, by elimination, to the transverse shape. r12's
  observer uses the same coupling on the detector's states: the same cause.
* §2.2 (vi)'s «Holland's spin term … vanishes on the axis too» for «every rotation about an axis ⊥ to the incoming spin»
  [error in earlier, minor]: with U = u·σ the map that swaps the two marks, Holland's term vanishes on the axis only if
  u_y = 0, i.e. for turns about y (the axis along the slits); after a turn about x (real overlap cos(θ/2)) the
  Bohm–Schiller–Tiomno trajectories stay on their side (≤ 8×10⁻¹⁶) but Holland's cross (measure 0.071 at 90°, 0.059 at
  180°; reproduced by R-F2). r12's field and D-R02's runs turn about y: their numbers stand.
* §2.2 (vi)'s «r12's in-channel mark, whose down share just behind slit B is 0.87 at 180°», refined [useful,
  hypothesis: not reproduced by R-F2]: behind slit B alone the turn is 206° at a nominal 180° (103° at 90°) in the
  presets' geometry and the transmitted spin's Bloch vector is 0.66 long: spin and the channel's transverse mode are
  entangled, which favours `STATUS.md` V26's candidate «higher transverse modes».
* For §2.8 (R02 with R08, RB3): the premise «the share of trajectories that cross the symmetry axis vs the mark angle» is void for a
  mirror-symmetric mark; report the crossing measure at a stated horizon with its controls (the mirror-symmetric mark,
  the symmetric field, the field's length), the guidance law and the turn axis, and decompose in-channel marks by the
  field's direction. Optional for r12: its check `no_crossing` also at half-integer Φ/Φ₀ (its `ab` run: 0 of 600 cross
  at Φ₀/2, 6 at Φ₀/4; R-F2).

**For R01's world** (F1, E) [neutral]: compare the routes, or C1's second route (no absorbers), only while the wave is
off the window's faces; start packets with their tail out of the post (r01_verify's z₀ = −10λ, σ 1.5λ leaves
6×10⁻¹⁰ of the probability inside the 4E₀ post, released at about 5E₀); the screen's current needs the finite-difference
order 32 at λ/5 (order 8 errs 0.7 %); pass the drive and its start time to Bohm's guidance, not a driven operator's
`H` (now refused); one `DrivenHamiltonian` per grid (the companion run needs its own).

**The numbers that replace the design's.**

| where | design | now | tag |
|---|---|---|---|
| §1.5 C1, dt order | ratios 4.02, 4.00, 4.01 (prototype) | 4.00, 4.01 (r01's tube in a post, a flux ramp with a sin² potential pulse, λ/5: 4.17×10⁻⁴, 1.04×10⁻⁴, 2.60×10⁻⁵) | [neutral] |
| §1.5 C1, gauge invariance | 1.9×10⁻⁵ → 4.8×10⁻⁶ → 1.2×10⁻⁶ | 1.84×10⁻⁵, 4.61×10⁻⁶, 1.15×10⁻⁶ (ratios 4.00, 4.00; the gauge term itself 0.60) | [neutral] |
| §1.5 C1, the Chebyshev midpoint route | 1.70×10⁻⁴ («the static tube's own two-route difference») | with the wave off the faces, agreement at dt²: 2.48×10⁻⁴, 6.18×10⁻⁵, 1.54×10⁻⁵ for E₀dt 0.16, 0.08, 0.04 (ratios 4.02, 4.01) | [error in earlier] |
| §1.5 C1, a switch on a step boundary vs `rebuild` | 4.6×10⁻¹⁵ | bit for bit | [useful] |
| §1.5 C2, the current with A(t) | «in the prototype» | a line's flux = the probability absorbed behind it to 3.6×10⁻⁸ (order 32; a flux quantum ramped on beside the line); the canonical current misses 2.1×10⁻², the static A's 1.4×10⁻² | [useful] |
| §1.5 R01-E3, Bohm with A(t) | «not prototyped» | closed form (uniform A = 1.5 sin 3t) 4.6×10⁻⁶, 1.06×10⁻⁶ at dt 0.01, 0.005 (A frozen at the interval's start: 4.3×10⁻³, 2.1×10⁻³, first order); equivariance with a quantum ramped on during the passage: KS 0.013, 0.021 (< 0.056), ⟨x⟩ −0.276 against the wave's −0.291 (−0.140 without A); a switch inside an interval as above | [useful] |
| §1.5 cost of a changing flux | one or two exponentials per step, ~10 % of a step | +3.5 % per step while the flux changes, +14 % with a potential too (one core, λ/5, r01's grid of 1.9×10⁵ points: 202.5 and 222.9 ns per point and step against 195.6 for today's static tube); the screen's current with A(t) +1.6 % of a step per call; Bohm with A(t) +2 % | [useful] |
| §1.6 the step's part of F | 8×10⁻⁴ (the switch rounded to the step) | none (a knot splits the step) | [useful] |
| §1.3, §1.4 item 1 | d/(πD), d/(πz) | d/(2πD), d/(2πz) (the numbers, 4.258×10⁻⁵, unchanged) | [error in earlier] |
| §1.8 (a) | the routes differ by 1.70×10⁻⁴ for a static tube, cause unknown | the window's faces; off them the routes agree to the dt² error plus 4.4×10⁻⁶ | [error in earlier] |
| §1.8, the TDSE − LI departure | 0.042, 0.012, 0.0016 at d = 4, 8, 16λ, not yet attributed | unchanged; stated in `theories.approx.ab_line_integral`'s conflict as not yet attributed (`STATUS.md` V57 (f)) | [neutral] |
| §4 C4 | «1.1 × the slowest member's time to norm < tol» | t_end = t_start + 1.1 (max t_tol − t_start) from the family's start | [useful] |
| §0 item 2 (ii), the crossing measure of a real-overlap mark | ≤ 2×10⁻¹⁵ (D-R02's bench) | on r12's bench ≤ 10⁻¹⁴ (1.0×10⁻¹⁵ tests', 5.0×10⁻¹⁵ presets'); r12's mark 2.6×10⁻², 5.4×10⁻³ | [useful] |

**Tests** (P-E1's heavy run on the processed tree, Docker, CPU): `lfphys/tests` 3834 passed, 23 skipped; r12's and r13's
tests 47 passed, 2 skipped; r12's own runs (presets `ab`, `mark90`, `narrow`) with HEAD's engine and with the new one:
all 18 arrays bit for bit equal — the static paths are unchanged [useful]. r12's suite after P-F2: 29 passed, 1 skipped
(the GPU comparison). The engine's files are in every world's code hash, so these edits re-key every world's recordings
and atlases (`visualizations/RULES.md` §9) without changing what they show, except r12's new help line.

**R01's world, `r01_ab_switch_2d`** (step W, review R-W processed by P-W, 2026-12-15; `reviews/archive/
2026-12-15_internal_RB1-world-r01/`; every number from the world's own private builds, a hypothesis until reproduced).
Built as §1.7 with these deviations: an atlas point is a **family of runs** (the switched or ramped runs, the run
without flux, the static one, companions) on an axis over the switch time, the ramp or the 12 interferometer–switch
pairs, not 78 + 10 independent points (each would have needed its own run without flux): 92 runs (66 + 10 switched or
ramped, 16 references) against the design's 88, plus 28 companions, and the scaled families beside «Real
interferometers» 26 runs and 8 companions [useful]; the packet starts 4.5 d before the plate (with r12's start the
switch times −4 d/v (σz 2.5, 5λ) and −2 d/v (σz 2.5λ) fall before the preparation) [useful]; «Real interferometers»'
scaled family at d ∈ {4, 8}λ (σz 2.5λ, Φ₀/4), and its d = 8λ point is «Switch time»'s σz 2.5λ, Φ₀/4 point again
[neutral].
* [useful] **§1.3 reproduced** (the world's bench with r12's start, σz 5λ, Φ₀/4): static F 0.99947, V/V₀ 1.0028; −3.0:
  0.92328 / 1.0015; −0.75: 0.69960 / 0.9536; at the passage 0.48964 / 0.9267 (line integral 0.50160 / 0.9228); +0.75:
  0.27217 / 0.9471; +3.0: 0.03169 / 0.9991; switched off at the passage 0.50885 (§1.3: 0.509), on + off 0.99849 (0.998);
  every row to its printed digits.
* [useful, hypothesis] **Watch** (start 4.5 d, σz 5λ): Φ₀ switched at the passage F 0.5247, V/V₀ 0.1423 (line integral
  0.5591, 0.1176; §1.7: 0.52, 0.144); Φ₀/4 at +3 d/v F 0.01425, at −3 d/v 0.9412; arrival-resolved F 0.11 → 0.86
  between 5 % and 95 % of the arrivals, V/V₀ per bin 0.95–1.01: a mixture of shifted patterns.
* [useful, hypothesis] **«Switch time»**: the largest departure from the line integral over the 11 switch times 0.025 /
  0.012 / 0.0091 at Φ₀/4 for σz 2.5 / 5 / 10λ (0.028 / 0.034 / 0.0069 at Φ₀), against a numerical error ≤ 1.7×10⁻⁴;
  V/V₀ at the passage 0.9647 / 0.9265 / 0.8703 (§1.7's 0.969 / 0.927 / 0.870); the four literal readings off by
  0.22–0.96 (excluded for this geometry). **«Ramp»**: F 0.4898 → 0.4802 for τ = ¼ … 8 d/v, the departure −0.012 →
  −0.006.
* [error in earlier, minor] §1.7's «F ≈ 0.03 / 0.92» for `after`/`before` were runs at ±3.0 time units (±2.36 d/v); at
  ±3 d/v 0.014 / 0.941. §1.3's ramp τ = 8 d/v (F 0.48590) began before its packet's preparation: 0.4802 with the
  packet prepared first. §1.7's «companion adds ~35 %»: at λ/5 r12's rule takes the finer grid, +72 % a run. §1.4's
  table: Bach et al.'s published d is 272 nm (the arXiv text's 280 nm; d/2v 9.4 fs, not 9.6). §1.7's `before` «the
  deficit the induced field's 1/r tail»: there is no field before the switch; the deficit is the paths' winding
  already made, d/(2πD).
* [weakens] **«Real interferometers»** (closed forms at the real scale): with any known switch the flux cannot change
  while an electron passes (rise ÷ d/2v 22–700 for a 3 ps edge, 7×10⁴–2×10⁶ for a 10 ns coil); §1.4's 3 ps are a current
  pulse in a waveguide (Wang et al. 2008; as §1.4 notes), which the world uses as the edge of a held flux, so
  labelled. [useful, hypothesis] Where a switch
  completes between the emission and the passage, the line integral and the readings «no time-dependent shift» and
  «emission» differ by the whole static shift (the point projection with the 3 ps edge: 1.0 and 0.9998); with the 10 ns
  coil the readings «detection» and «emission» differ by 0.13–0.37 where the flight is a few ns. [error in earlier]
  step W's first build sampled these curves at 161 delays over the flight and reported 0.00025 for that point
  projection (review R-W, W-1); the axis is now stretched about the three events. The scaled family beside it: the
  largest departure 0.070 at d = 4λ, 0.025 at 8λ (σz 2.5λ) — the trend of §1.3's d family, toward the line integral as
  d/λ grows (an extrapolation).
* [weakens] **Cost**: 6.57 h of CPU, 2.39 h of wall at --jobs 4 here (§1.7: ~1.2 h): a point is 13 runs + 4
  companions, the companions at +72 %, the packet 4.5 d away; on CI ~2.5–3.6 h on the
  push run's runner, ~4.8 h on the slowest seen, against the record job's 340 min; measured on CI (push run 49668654829 of 2026-12-16): the record step 123.6 min, 0.86 times this host's wall [useful]. Size 2.79 MB (§1.7: ~7.5).

**R03's engine: C3 and the far-field floor (2026-12-19)** (step F3; scripts and outputs `explore_RB1_2026-12-14/
r03_floor_*`; every number a hypothesis until reproduced). C3 is `core.quantum.line_spectrum` (§4's row as designed;
no hook in `schrodinger_nd`). Its checks: a free packet's F_E against the closed form 1.5×10⁻¹⁴ (plane in x) and
1.1×10⁻¹³ (2-D Gaussian, one quadrature); composition 1.4×10⁻¹⁵; the far field's normalisation 2.2×10⁻¹³; against
`core.optics.angular_spectrum` 2.2×10⁻¹⁶; Parseval on S1 2.9×10⁻⁵ of the peak, total 2.5×10⁻⁷ (§3.2: 2.5×10⁻⁴, 10⁻⁶),
limited by the padded angular spectrum's wrap of the plate's near-grazing waves (3.5×10⁻⁶ at pad 64) and, at
7.9×10⁻⁷, by the packet's tail on the line at t = 0 (7×10⁻¹² when it starts clear) [useful].
* [error in earlier] §3.2's far-field floor ("~1×10⁻⁵–2×10⁻⁵ … unexplained", candidates "grazing reflection of the
  side absorbers, the line's taper") is the **normal-incidence reflection of the z absorbing faces**, 1.8×10⁻⁴ in
  amplitude at E0 (quadratic layer, 2 E0, 6λ), returning to the closure-dependent plate; the h-scatter was the faces
  moving with the grid's rounded ends. The side layers (X 24 → 32: 3×10⁻⁸ in §3.2; x faces 1–4 E0: ≤ 2×10⁻⁸ here) and the
  taper (≤ 3×10⁻⁷) were not it.
* [useful] With faces W0 (s/w)⁴ over 8λ at 4 E0, κ_far(0, E0) = −1.45×10⁻⁵ (spread 1.2×10⁻⁷ over h 1/8 … 1/16, faces moved,
  z and x layers, window, run length); resolution ≤ 5×10⁻⁷ over |θ| ≤ 30°, E 0.9–1.1 E0; the world's threshold
  5×10⁻⁶ with these faces (the §4 fallback 10⁻⁴ with the old ones) — corrected by the note «R03's far field: the time step
  and the full resolution» below [error in earlier]. κ_far(0, E) swings −1.17×10⁻³ … +7.5×10⁻⁴ over
  0.8–1.2 E0: E0 is a zero crossing — show κ_far against E.
* [neutral] §3.2's near field κ_near(0) = −3.1866×10⁻⁴ becomes −3.18396×10⁻⁴ with smooth faces and the packet
  started clear (within §3.2's budget 5×10⁻⁷); the packet's waist position is physics (5λ: 7×10⁻⁷ near, 1.8×10⁻⁶ far).
* [weakens] §3.3's far-field values (W1, T1, A) were made with the old faces (error up to 7×10⁻⁵): recompute before
  showing them; set A's fit in particular.
* [useful] The distance route (κ at L from the stored lines, §3.6) needs the angular spectrum padded ≥ 64×: the padded
  sum folds the plate's near-grazing waves back (pad 4: κ off by up to 4.4×10⁻⁵ at L = 8; pad 64: ≤ 4×10⁻⁷).

**R03-E1, `core.quantum.sorkin` (step E3, 2026-12-19).** Built as §3.5 with these additions: the decomposition is
stated for any sesquilinear Hermitian form Q (a caller's form is checked since P-E3) (|A|², a current through a plane, a fluence summed over time), so a near-field ε
decomposes too; the Möbius inversion and the inclusion–exclusion term work for any number of apertures (the tests use
one to four); the closures' quality adds |c_ABC|/|c_j| to the leak |c₀|/|c_j| and the scattering |c_jk|/|c_j|; a
quotient whose denominator is not above 10⁻⁶ of its row's scale (or the caller's floor) is NaN, and a dark centre for
Sawant's κ is refused (`sorkin.dark_centre`). Sinha et al. 2010's κ is ε/δ with δ = |I_AB| + |I_BC| + |I_CA| and
I_jk = p_jk − p_j − p_k + p_0 (Eq. 6; their Eq. 2 omits p_0), point by point; Sawant et al.'s κ = ε/I_max with I_max
the triple pattern's central maximum (both read in the arXiv texts). The identity: ε = Σ_{T∪U=ABC} Q(c_T, c_U)
(27 ordered pairs, 14 terms: |c_ABC|², 2 Re Q(c_ABC, Σ_{U≠ABC} c_U), the looped pairs 2 Re[Q(c_A, c_BC) + Q(c_B,
c_AC) + Q(c_C, c_AB)] — §3.2's «looped-pair terms» —, and 2 Re[Q(c_AB, c_AC) + Q(c_AB, c_BC) + Q(c_AC, c_BC)]); a leak
c₀ enters ε only through 2 Re Q(c₀, c_ABC). Run on D-R03's stored lines the module reproduces `r03_conv_S1.txt`'s
connected amplitudes, ε(0) and looped-pair term and `r03_table_W1.txt`'s κ_near(0), κ_far(0), pair/ε, c₀/c_A and
|c_AC|/|c_A| for plug and front1 to their printed digits [useful]. On front1 at θ = 0 |c_ABC|/|c_A| = 0.31, as large
as |c_AB|/|c_A| = 0.30, and the terms of c_ABC (with c₀ −2.86×10⁻², with c_B −1.97×10⁻², with c_AB, c_BC −1.75×10⁻²
each, units of |A_ABC(0)|²) are as large as the looped pairs (+2.86×10⁻² each): §3.3's «what makes κ ~ 10⁻²–10⁻¹ is
that the mask scatters a closed slit's surroundings into the open neighbours» holds, and the three-aperture connected
amplitude carries as much of it [useful, hypothesis: one run set]. The decomposition reproduces ε to 6.6×10⁻¹⁶ of the
peak for random amplitudes; D-R03b's leaky-closure check (≤ 3×10⁻¹³) is a test (3.7×10⁻¹⁵ measured).

**R03-E1: incoherent backgrounds (review R-E3, E3-6; 2026-12-19)** [error in earlier]. §3.4 (3) says «incoherent
backgrounds per aperture cancel exactly, one depending on two apertures would not and is not modelled». It does
cancel: ε is the third-order inclusion–exclusion sum over the eight closures, and an intensity added in every closure
that depends on the states of at most two of the three apertures (a constant, one aperture's state, a pair's states,
or sums of such) drops out exactly — grouping the closures by their intersection with that pair gives ± pairs that
differ only in the third aperture's state. Only a background that depends on all three apertures jointly survives, as
its own third-order term. A background that depends on both j and k changes I_jk, and so Sinha et al.'s δ; any
background changes Sawant et al.'s normaliser P_ABC(centre). Checked: `core.quantum.sorkin`'s
`test_incoherent_backgrounds_of_at_most_two_apertures_cancel` (ε ≤ 10⁻¹³ of the peak for one-aperture, one-pair,
all-pairs and mixed backgrounds; a three-aperture one gives its own third-order term) and review R-E3's script
(3.8×10⁻¹⁶ for a two-aperture background, 5.7×10⁻² for a three-aperture one). R03's world states the corrected
sentence.

**R03's far field: the time step and the full resolution (review R-E3, E3-2; P-E3, 2026-12-19)** [error in earlier:
F3's note above, «resolution ≤ 5×10⁻⁷ over |θ| ≤ 30°, E 0.9–1.1 E0; the world's threshold 5×10⁻⁶»]. F3's decision
set did not vary the time step. Eight-closure families of S1 (F3's G0: λ/8, smooth faces) at E₀Δt = 0.2, 0.1, 0.05,
0.025, 0.0125 (`r03_pe3_runs.*`): the far field's error is second order (p = 1.97–2.00); at E₀Δt = 0.1 it is
3.8×10⁻⁶ over |θ| ≤ 30° and 5.3×10⁻⁷ at θ = 0 (E 0.8–1.2 E₀); the near field moves by 4×10⁻⁸. Summed with the line's
truncation (span ±18λ, taper 4λ: 1.2×10⁻⁶ over |θ| ≤ 30°, growing to 7.1×10⁻⁶ at 60°, measured at a fixed window),
the grid, the faces, the run's length, the side layers and the packet's start: S1's far-field resolution at
E₀Δt = 0.1 is 1.3×10⁻⁶ at θ = 0, 5.7×10⁻⁶ over |θ| ≤ 30°, 1.2×10⁻⁵ out to 60° (`r03_pe3_resolution.txt`); with a
10× margin the world shows κ_far(0, E) from 1.3×10⁻⁵ and the largest |κ_far| over |θ| ≤ 30° from 5.7×10⁻⁵. At one
energy the far field is far more sensitive to the time step than the energy-integrated near field (as to the faces).
The distance route's zero padding: 64 by default now (pad 2 erred 8.6×10⁻⁵ in κ at L = 8; pad 64 3.8×10⁻⁷).

**R03 (step W3, 2026-12-19/20; review R-W3 processed 2026-12-21).** Built as §3.8 with the owner's defaults; deviations,
each with its reason: (1) the far field's floor: §3.8 item 5's «no far-field κ below 10⁻⁴ until E2 explains the floor»
is replaced by F3's cause (the window's faces) and measured resolutions — thresholds per screen and per closure, ten
times the resolution measured at each screen's points of the largest κ and the longest ringing (`r03_w_floor2.py`:
S1 1.3×10⁻⁵ / 5.7×10⁻⁵; the masks 5.6×10⁻³–2.5×10⁻²; the window 2.3×10⁻⁴ / 3.7×10⁻⁴), applied to every far-field value
the world shows; [error in earlier] F3's «≤ 5×10⁻⁷» and threshold 5×10⁻⁶ left the time step out (R-E3, E3-2), and the
first build's one point per screen did not bound the screen (R-W3, W3-6). (2) §3.4 (3) on incoherent backgrounds is
corrected (R-E3, E3-6). (3) The masks' closures ring (t_end 24–41 against 12.7–14.5 for plugs) and their time step's,
grid's and line's errors are the world's largest: the companion runs go with the masks as well as the own plug. (4) The
far-field line sits max(1.5 λ, 2.8 edges) behind a slab and 3.8 w + 0.5 λ behind a light sheet's middle. (5) «Slit
width»'s companion only at a = λ, «Wall»'s at V₀ = 2.5 E₀, «Window»'s at V_B = 1 E₀ (cost). (6) T1's convergence check done
(`r03_w_t1conv.txt`; the window stays a screen). (7) The hard-wall record at λ/16 (`r03_w_hardwall.txt`): κ does not
settle by 20 E₀ [weakens]; the time step's share there 2.2 % of κ_near(0) (R-W3, W3-14). (8) §3.3's T1 table holds with
smooth faces to two digits [useful]. (9) [error in earlier] §3.5's «κ normalised at the centre» is Sawant et al.'s only
where the centre is the triple pattern's central maximum; the world takes the central fringe's peak
(`sorkin.central_maximum`; R-W3, W3-2): 5 of the 52 screens are dark at x = 0.

---

## Appendix A. Computations (`explore_RB1_2026-12-14/`; every script has the SPDX lines and `--help`)

| script (step) | outputs | what | CPU |
|---|---|---|---|
| `r01_tdab.py` (D-R01) | one JSON per run (not kept) | the prototype of C1/R01-E5: r12's double slit with a flux s(t) (static, switch, switch-off, ramp), optionally a single-valued gauge term; the pattern at the screen's face, the near-axis current in arrival-time bins, the fringes' phase and visibility | 1–5 min of one core a run |
| `r01_batch.py` | `r01_batch1.log`, `r01_batch2.log` | the runs in parallel (`--jobs 4`): batch 1 12 runs, batch 2 42 runs (grid, step, d, σz, ramps, whole quantum) | ~7 min, ~35 min wall |
| `r01_analyse.py` | `r01_b1_summary.txt`, `r01_b1_analysis.txt`, `r01_b2_*_summary.txt`, `r01_b2_q1_analysis.txt` | F and V/V₀ against the no-flux run; the line integral on the run's paths and arrivals; the literal readings; F(t_arr) | seconds |
| `r01_compare.py` | `r01_compare.txt` | largest pattern difference between two runs (the gauge check; grid, step) | seconds |
| `r01_verify.py` | `r01_verify.txt` | the scheme on a small problem: dt order, the Chebyshev route, gauge invariance, the switch against `rebuild`, the static two-route difference | ~1 min |
| `r01_verify_h.py` | `r01_verify_h.txt` (re-run), `r01_verify_h_first.txt` | the two routes' difference at λ/5 and λ/10 | ~5 min |
| `r01_scales.py` | `r01_scales.txt` | real interferometers: v, λ, d/2v, corner frequency, step and sinusoid responses of the line integral, the induced kick, coherence times, the literal formulas' times | seconds |
| `r01_mem.py` | `r01_mem.txt` | peak memory at λ/5 and λ/8 | seconds |
| `r01_quotes_check.py` | `r01_quotes_check.txt` | D-R01's draft quotations in its texts: 15 of 15 found | seconds |
| `r02_delay.py` (D-R02) | `r02_sweep_h5.txt` (`--mode sweep`), `r02_conv_h6.txt` (`--mode conv --h 1/6`), `r02_convs_L20_{h5,h6,dt2}.txt` (`--mode convs`), `r02_quick_L20.txt` | the exact Pauli runs on r12's plate: base with snapshots, path split, 13 mark and 10 unmark moments, pulses, 90° mark, tilted axis, uniform rotation against its closed form; fits, Fourier visibility, crossing measures, arrival times | sweep 16.5 min wall on 4 cores |
| `r02_numbers.py` | `r02_numbers.txt` | real-scale numbers per species (speeds, overlap lengths, fields, current sheets, the gradient alternative, spin delay, cyclotron radius, spin ½ vs 1) | < 1 s |
| `r02_quotes_check.py` | `r02_quotes_check.txt` | D-R02's quotations: 47 of 47 (prior art) and 7 of 7 (draft) found | seconds |
| `kappa_tdse.py` (D-R03) | per-variant JSON/NPZ (not kept; `r03_null_S1.txt` is an extract of the null test) | one κ: eight runs with a common end time (two passes), near and far field, leftover check, connected amplitudes | 2–35 CPU-min per κ |
| `kappa_convergence.py` | `r03_conv_S1.txt`, `r03_table_W1.txt`, `r03_table_T1.txt`, `r03_table_A.txt` | the sets S1 (convergence), W1 (closures, walls), T1 (light-sheet window), A (a/λ) | sets of 10–60 CPU-min |
| `kappa_scaling_fit.py` (D-R03b) | `r03_scaling_fit.txt` | set A: power law with jackknife, fixed-exponent comparisons, monotonicity, rank correlation, the cutoff test, near field, cost, extrapolation with spread | seconds |
| `norm_trace.py` (D-R03b) | `r03_trace_a1.5_ABC.txt`, `r03_trace_a2_ABC.txt`, `r03_trace_a2_ABC_spectrum.txt` (the integrator's re-run with `--spectrum-at 30`) | the leftover's decay, regions and spectrum | ~1 min each |
| `check_energy_parseval.py` | `check_energy_parseval.txt` | C3's second route (Parseval) | ~1 min |
| `species_floor.py` | `species_floor.txt`, `species_floor_4min.txt` | real-size cost per species and the largest a/λ per budget | seconds |
| `kappa_distance.py` | — | κ against L from a stored run (C3's prototype) | seconds |
| `r03_floor_bench.py` (F3) | runs (`.npz`, `.json`; not kept; their commands in `r03_floor_runs.txt`) | the far-field floor's bench: S1 built as `kappa_tdse.py` builds it, every knob (faces, layers, window, grid, run length, line) one at a time | per run in its `.json` |
| `r03_floor_analyse.py`, `r03_floor_summary.py` (F3) | `r03_floor_analyse.txt`, `r03_floor_summary.txt` | κ_near(0), κ_far(θ, E) of the saved runs against a reference, one change at a time | seconds |
| `r03_floor_layers.py` (F3) | `r03_floor_layers.txt` | the absorbing faces' amplitude reflection (Born estimate, transfer matrices, `layer_reflection`) for the quadratic and the power-4 layers | seconds |
| `r03_floor_parseval.py` (F3) | `r03_floor_parseval.txt` | C3's Parseval route on one S1 closure and what limits it | one closure run |
| `r03_floor_c3_checks.py` (F3) | `r03_floor_c3_checks.txt` | the achieved errors of `test_line_spectrum.py`'s checks | as the tests |
| `r03_pe3_runs.py` (P-E3) | `r03_pe3_runs.txt` (runs not kept) | eight-closure families of S1: the time step (four halvings), the line's span at a fixed window, the faces, the grid, over 0.6–1.4 E₀ | a closure 22.7 s on 4 CPUs at E₀Δt 0.1, 82 s at 0.025 |
| `r03_pe3_resolution.py` (P-E3) | `r03_pe3_resolution.txt` | S1's far-field resolution, contribution by contribution, and the threshold with a 10× margin | seconds |
| `r03_pe3_pad.py` (P-E3) | `r03_pe3_pad.txt` | the angular spectrum's zero padding for κ at a distance from a line | from the stored family |
| `r03_w_repro.py` (W3) | `r03_w_repro.txt` | D-R03's S1 and F3's far field reproduced on the world's bench | one family |
| `r03_w_sets.py` (W3) | `r03_w_t1conv.txt`, `r03_w_hardwall.txt` | T1's convergence; the hard-wall record at λ/16, 5–20 E₀ | sets of CPU-hours |
| `r03_w_floor.py` (W3; superseded by `r03_w_floor2.py`) | `r03_w_floor.txt` | the far-field floor at one point per screen | 17.9 CPU-h |
| `r03_w_floor2.py` (PW3) | `r03_w_floor2.txt` | the far-field thresholds at every screen's bounding points (22 points, 76 runs) | in its output |
| `rb1_quotes_check.py` (integrator) | `rb1_quotes_check.txt` | every «…» of this document searched in the three steps' downloaded texts (kept outside the repository) and the repository texts it quotes | seconds |

Numbers in this document that come from a dated step log, not from a kept script output: the pre-registered a ≤ 2λ
fit-line values 5.5×10⁻⁴ and 4.7×10⁻⁴ (§3.3 A) and D-R03b's inline leaky-closure check (≤ 3×10⁻¹³, §3.3 W1), to
become a unit test of R03-E1.

## Appendix B. Sources

The steps' full records (search logs, every item with its verification level, sha256 prefixes of the downloaded files)
stay in the design's working folders; the downloaded texts are not in the repository. Below: the sources this document
relies on, with the URL each was verified from. "Abstract" = only the abstract page was read; "not fetched" = nothing
taken from it.

**R01.** Singleton & Vagenas, PLB 723, 241 (2013), doi:10.1016/j.physletb.2013.05.014, https://arxiv.org/pdf/1305.1498 ·
Macdougall & Singleton, JMP 55, 042101 (2014), doi:10.1063/1.4869324, https://arxiv.org/pdf/1312.1405 · Macdougall,
Singleton & Vagenas, PLA 379, 1689 (2015), doi:10.1016/j.physleta.2015.05.007, https://arxiv.org/pdf/1505.01510 ·
Rai Choudhury & Mahajan, PLA 383, 2467 (2019), doi:10.1016/j.physleta.2019.05.008, https://arxiv.org/pdf/1903.04138 ·
Wakamatsu, Ann. Phys. 477, 169984 (2025), doi:10.1016/j.aop.2025.169984, https://arxiv.org/pdf/2406.18046 ·
Wakamatsu, arXiv:2511.07775, https://arxiv.org/pdf/2511.07775 · Wakamatsu, arXiv:2612.07025v2 (Dec 2026),
https://arxiv.org/pdf/2612.07025v2 · Jing et al., PLB 774, 87 (2017), doi:10.1016/j.physletb.2017.09.041 (SCOAP3 PDF,
https://scoap3-prod-backend.s3.cern.ch/media/files/21617/10.1016/j.physletb.2017.09.041.pdf) · Gao, Found. Phys. 55,
85 (2025), doi:10.1007/s10701-025-00900-y, https://arxiv.org/pdf/2601.17659 · Chirkov & Ageev, arXiv:quant-ph/0201133,
https://arxiv.org/pdf/quant-ph/0201133 · Moulopoulos, J. Phys. A 43, 354019 (2010), https://arxiv.org/pdf/1009.3496 ·
Hinrichs, Singleton & Inan, PLA 569, 131248 (2026), https://arxiv.org/pdf/2512.15935 · Möllenstedt & Lenz, J. Phys.
Soc. Jpn. 17 Suppl. B-II, 183 (1962), https://www.jps.or.jp/books/jpsjs/17BII/jpsj.17sbII.183.pdf (with p. 186) ·
da Silva et al., PRX 8, 031052 (2018), https://arxiv.org/pdf/1710.03307 · Bach, Pope, Liou & Batelaan, NJP 15, 033018
(2013), https://arxiv.org/pdf/1210.6243 (arXiv v1; the published version differs, see R03) · Caprez, Barwick &
Batelaan, PRL 99, 210401 (2007), https://arxiv.org/pdf/0708.2428 · Becker et al., Nat. Commun. 10, 1700 (2019),
https://arxiv.org/pdf/1705.07139 · Pawliszak, Tekielak & Zgirski, arXiv:1406.5901, https://arxiv.org/pdf/1406.5901 ·
Wang et al., J. Appl. Phys. 103, 123905 (2008), https://arxiv.org/pdf/0711.3427 · Tonomura et al., PRL 56, 792 (1986),
Osakabe et al., PRA 34, 815 (1986), Beaurepaire et al., PRL 76, 4250 (1996): abstracts,
https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.56.792,
https://journals.aps.org/pra/abstract/10.1103/PhysRevA.34.815,
https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.76.4250. **Not fetched**: Ageev, Davydov & Chirkov, Tech.
Phys. Lett. 26, 392 (2000) (the publisher's PDF refused); a CSU thesis "The time-dependent Aharonov-Bohm effect"
(blocked). Metadata only: van Kampen, PLA 106, 5 (1984); Brown & Home, Nuovo Cim. B 107, 303 (1992); Bayh, Z. Phys. 169,
492 (1962).

**R02.** Margalit et al., Science 349, 1205 (2015), https://arxiv.org/pdf/1505.05765 · Wagner et al., Sci. Rep. 13,
3865 (2023), https://www.nature.com/articles/s41598-023-29970-6.pdf · Henke, Jeng, Sivis & Ropers, Nature Physics
(2026-12-09), doi:10.1038/s41567-026-03508-9, https://www.nature.com/articles/s41567-026-03508-9 · the Ropers group's
proposal, PRA 111, 012610 (2025), https://arxiv.org/pdf/2404.11368 (abstract page
https://journals.aps.org/pra/abstract/10.1103/PhysRevA.111.012610) and experiment preprint
https://arxiv.org/pdf/2504.13047 · Qureshi & Rahman, PTP 127, 71 (2012), https://arxiv.org/pdf/quant-ph/0501010 ·
Courtney et al., arXiv:1712.02670, https://arxiv.org/pdf/1712.02670 · Hiley & Callaghan (2006),
https://arxiv.org/pdf/1602.06100 · Wiseman, PRA 58, 1740 (1998), abstract,
https://journals.aps.org/pra/abstract/10.1103/PhysRevA.58.1740 · Xiao et al., Sci. Adv. 5, eaav9547 (2019), abstract,
https://arxiv.org/abs/1805.02059 · Das, Deckert, Kellers, Krekels & Struyve, Ann. Phys. 479, 170054 (2025),
https://arxiv.org/pdf/2211.13362 · Kazakevich, Aharon & Kfir, PRR 6, 043033 (2024), https://arxiv.org/pdf/2404.18936 ·
Lee et al., PRL 80, 3165 (1998), abstract, https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.80.3165 ·
Zeilinger et al., RMP 60, 1067 (1988), abstract, https://journals.aps.org/rmp/abstract/10.1103/RevModPhys.60.1067, with
the geometry from Sanz, Borondo & Bastiaans, PRA 71, 042103 (2005), https://arxiv.org/pdf/quant-ph/0310095 · Carnal &
Mlynek, PRL 66, 2689 (1991), abstract, https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.66.2689, with Cronin,
Schmiedmayer & Pritchard, RMP 81, 1051 (2009), https://arxiv.org/pdf/0712.3703 · Bach et al. 2013, published version,
https://iopscience.iop.org/article/10.1088/1367-2630/15/3/033018/pdf · Keil et al., arXiv:2009.08112,
https://arxiv.org/pdf/2009.08112 · Ma, Kofler & Zeilinger, RMP 88, 015005 (2016), https://arxiv.org/pdf/1407.2930 ·
Manning et al., Nat. Phys. 11, 539 (2015), https://www.nature.com/articles/nphys3343 · Dürr, Nonn & Rempe, Nature 395,
33 (1998), https://www.nature.com/articles/25653, and PRL 81, 5705 (1998), abstract,
https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.81.5705 · CODATA 2022 (NIST pages for γ_n, γ_e, μ_B, m_n).
**Not fetched**: Dürr & Rempe, Opt. Commun. 179, 323 (2000) (publisher 403; no abstract anywhere) — to be read before
any claim in print; Scully, Englert & Walther 1991 (full text); the pulse values of Allman et al. 1992, Badurek et al.
1993, Lee et al. 1998; the 1988 neutron double slit's count rate; He*'s g_J (snippet only, used as an estimate).

**R03.** De Raedt, Michielsen & Hess, PRA 85, 012101 (2012), arXiv:1112.2665 · Sinha, Couteau, Jennewein, Laflamme &
Weihs, Science 329, 418 (2010), https://arxiv.org/abs/1007.4193 · Sawant, Samuel, Sinha, Sinha & Sinha, PRL 113,
120406 (2014), arXiv:1308.2022 · Sinha, Vijay & Sinha, Sci. Rep. 5, 10304 (2015), arXiv:1412.2198 (journal HTML and
the equation image of Eq. 15) · Cotter et al., Sci. Adv. 3, e1602478 (2017), doi:10.1126/sciadv.1602478,
https://pmc.ncbi.nlm.nih.gov/articles/PMC5553822/ · Barnea, Cheshnovsky & Even, PRA 97, 023601 (2018), abstract,
https://journals.aps.org/pra/abstract/10.1103/PhysRevA.97.023601 (full text not accessed) · Bach et al. 2013 (as
above; published geometry 62 nm slits 272 nm apart, arXiv v1 50/280 nm) · Tavabi et al., Sci. Rep. 9, 10458 (2019),
doi:10.1038/s41598-019-43323-2 · Harada et al., Sci. Rep. 8, 1008 (2018), doi:10.1038/s41598-018-19380-4 · da Paz et
al., PRA 93, 033621 (2016), arXiv:1510.04186; Vieira et al., MPLA 34, 1950233 (2019), arXiv:1705.07156; de Brito et
al., PRA 103, 033707 (2021), arXiv:2103.02674 · Rozenman & Bush, arXiv:2611.40334 (30 Nov 2026) · Kanthak, Pahl,
Reiche & Krutzik, arXiv:2409.04163 · Ghosh & Sinha, J. Indian Inst. Sci. (2025), arXiv:2508.12940 · Rengaraj et al.,
NJP 20, 063049 (2018), arXiv:1610.09143 · Magaña-Loaiza et al., Nat. Commun. 7, 13987 (2016), arXiv:1610.08585 ·
Rozema, Zhuo, Paterek & Dakić, PRA 103, 052204 (2021), arXiv:2003.11048 · Eid et al. 2024 and Ramos et al. 2020 (light
sheets for BECs; D-R03's record) · Zeilinger et al. 1988 via Sanz et al. 2005, Carnal & Mlynek 1991 via Cronin et al.
2009, Nairz, Arndt & Zeilinger, AJP 71, 319 (2003), doi:10.1119/1.1531580 (geometries for `species_floor.py`). Where
only an arXiv id is given, the text was fetched from https://arxiv.org/abs/<id> or its PDF. **Not fetched**: Barnea et
al. 2018 full text (its λ unknown); Zeilinger et al. 1988 full text (timeout); Carnal & Mlynek 1991 full text; the
Frabboni, Gazzadi & Pozzi papers (metadata only).
