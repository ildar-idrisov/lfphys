# Area `field`: relativistic quantum mechanics, field theory, particles, nuclei, radiation in matter

Audit of 2026-12-29 against the audit's brief. Tree read: the working tree of 2026-12-29 (commit d6ef54d with the first electrostatics steps). Paths below are relative to `lfphys/lfphys/` in it.
"No hit" means: `grep -rliE <word>` over every `*.py` of `lfphys/lfphys`, the locales excluded. Numbers marked **(run)** were computed in this audit with the
tree's own container the project's container, 1 CPU); every other quoted reference value is from memory of the literature and has to be checked against its source by the builder.

**Verdict.** This is the emptiest area of the engine. What exists is a handful of closed formulas (point-Coulomb Dirac energies, Klein–Nishina, α_s(μ), the SU(3) matrices)
and one fitted model (Cornell). There is no relativistic wave equation, no amplitude, no loop, no lattice, no weak interaction, no nucleus, and no passage of radiation through matter:
the plan's P2 and P3 are not started. No module of the area accepts a user's body, material or field, and none is coupled to heat, motion, fields or light. 24 steps close tier A, 8 more tier B, 2 tier C.

---

## 1. What the engine has

| topic | modules | dimension, validity | how checked | depth |
|---|---|---|---|---|
| hydrogen-like levels | `core.quantum.hydrogen` (`dirac_level`, `schrodinger_level`) | closed form, point nucleus, leading recoil; no Lamb shift, hyperfine structure or nuclear size (stated) | Arb (`core.certified.dirac_level`), 1S–2S measured: +2.89·10⁻⁶ (run), the missing Lamb shift | **one formula**. Energies only: no Dirac spinors (STATUS V27 a), no other potential |
| wave functions, non-relativistic | `core.quantum.central3d`, `core.quantum.radial` | any central V(r), bound states only, dense matrix up to N ≈ 1400 | hydrogen, Airy zeros | whole for non-relativistic bound states; no continuum, no complex potential, no relativity |
| Compton effect | `core.quantum.compton` | free electron at rest, unpolarised | Arb by two routes, Thomson limit | **one process**; no polarisation, binding, moving electron or sampling |
| photon scattering | `core.quantum.scattering` | dipole pattern and path coherence only | closed form | one bench (the double slit's mark), in spite of its general name |
| tunnelling | `core.quantum.transfer` | 1-D, stationary, stepwise or smooth | closed form, Arb | whole in 1-D; can serve α decay, but nothing nuclear uses it |
| particles | `core.quantum.particles` | photon, electron, neutron, ⁴He, C₆₀, custom; one free particle's E, p, λ, v | closed form | **partial**: no proton, muon, pion, ion or nuclide; no lifetimes, no reactions |
| special relativity | `core.lorentz`, `core.relativity`, `core.spin_transport`, `core.worldlines` | exact, 3+1 | two routes each | whole; the base for kinematics. BMT in uniform fields only |
| charge in given fields | `core.em.charge_orbit`, `core.em.charges` | any static E(r), B(r); Liénard–Wiechert, synchrotron spectra | matrix exponential, invariants | whole in vacuum; no matter, no radiation loss (stated) |
| running coupling | `core.qcd.running` | MS-bar, 1–4 loops, thresholds | CRunDec, closed forms at 1 and 2 loops | whole for α_s(μ); no α_em(μ), no running masses, no observable computed from it |
| colour algebra | `core.qcd.su3` | constants | identities | matrices and constants only; nothing in the engine uses them dynamically |
| quarkonium | `theories.models.cornell` | fitted, spin-averaged, splittings to 2–10 % | PDG | model for two systems; the absolute masses are off by 870 MeV (V17) |
| data | `core.data` (QCD part) | α_s, M_Z, m_c, m_b, m_t, charmonium and bottomonium | PDG 2024 | no other particle, no nuclide, no cross-section, no element table |

Reusable infrastructure of real value: `core.backend` (kernels, GPU, fp64), `core.quantum.schrodinger_nd` (split operator with gauge phases, time profiles, Chebyshev as the second route),
`core.quantum.open_systems` (Radau, Magnus), `core.em.fdtd_geometry.Shape` (signed distances: sphere, cylinder, box, half-space, polygon, voxel mask), `core.optics.rays.Scene` (light in posed bodies),
`core.optics.materials` (measured n, k), `core.cosmology.flrw`, `core.certified` (Arb).

**Quality of what exists.** The formulas are accurate and well checked. As an engine they answer only a question their author foresaw. A user cannot ask: "this body of this material in this beam", "this nucleus", "this process". Error estimates exist for the numerics,
not for the physics left out: `compton` says "corrections ~α/π" and does not return it, and `running.alpha_s` returns values far outside its validity (§5).

---

## 2. Gaps

| gap | tier | evidence of absence | why it matters |
|---|---|---|---|
| Dirac and Klein–Gordon equations in a given field (bound, scattering, in time) | A | "klein.gordon": one hit, a remark in `theories/approx/paraxial.py`; "dirac": energies in `hydrogen`, `certified` only | the basis of LL vol. 4, ch. II–IV: spinors, Klein's paradox, pair threshold, heavy atoms, Mott scattering |
| Scattering by a central potential (phase shifts, Coulomb, absorption) | A | "rutherford": no hit; "partial wave" only in the Mie series and marks | LL vol. 3 ch. XVII–XVIII; every nuclear cross-section stands on it. **Left to the quantum area** (`quant.md`, QUANT-1 and 2); five steps here wait for it |
| Tree-level QED processes | A | one process of about ten (Klein–Nishina); "bremsstrahlung", "mandelstam", "feynman": no hit | the body of LL vol. 4 |
| Radiative corrections | A | no Lamb shift, g − 2, vacuum polarisation, running α; stated as missing in `hydrogen` ABOUT | the most precisely tested law in physics is absent; owner's point 2 |
| Weak and electroweak interaction | A | "G_F", "neutrino" (only in cosmology), "muon" (only in a basis text): no law | a whole interaction: β decay, muon decay, W, Z, Higgs, neutrinos |
| Non-perturbative field theory, lattice QCD | A | "plaquette", "wilson loop", "metropolis": no gauge field anywhere | confinement cannot be computed, only fitted (Cornell); owner's point 3 |
| Relativistic kinematics of reactions, phase space, decays in flight | A | "phase space" of particles, invariant mass, threshold: no function; `core.lorentz` has only the group | every decay and collision |
| Nuclei: masses, binding, levels, decay | A | "half-life", "radioactiv", "nuclide", "isotope": **no hit at all** | owner's point 3; the whole of nuclear physics |
| Nuclear reactions, neutrons, fission, fusion | A | "fission", "fusion", "reactivity": no hit; the neutron exists only as a de Broglie wave | as above |
| Passage of particles and photons through matter | A | "stopping power", "mean excitation", "attenuation coefficient", "cherenkov": no hit | no radiation source can act on any body of the engine |
| Flavour mixing (neutrinos, K, B) | B | no hit | one matrix exponential away, once §2's constants exist |
| Reactor kinetics, diffusion with feedback | B | "diffusion equation": no hit | couples nuclei to heat |
| Radiation detectors' signals; Cherenkov, transition radiation | B | "ramo" (Shockley–Ramo): no hit; `photodetector` models photon counters' statistics only | joins this area to electrostatics, circuits and light |
| Dosimetry | B | "sievert", "dosim": no hit | follows from transport |
| Hadrons at high energy: partons, DIS | B | "parton": no hit | QCD today is a number, α_s(μ), without a process |
| NN interaction, deuteron | B | no hit | the only nucleus that can be computed from a two-body force |
| Fluctuation (Casimir–Lifshitz) forces | B | "casimir" finds only SU(3)'s Casimir constants | LL vol. 9 ch. VIII. **Left to the statistical area** (`stat.md`, STAT-23, which already specifies it): no step here |
| Hadron masses from the lattice | C | — | days of GPU |

---

## 3. Steps, in the order I would build them

Design decisions that hold for all of them:

* **Four general solvers instead of a shelf of formulas**: (i) a recursion that evaluates any tree amplitude from a table of vertices (FIELD-12, 13); (ii) one Monte Carlo of the linear transport equation for every particle and body (FIELD-8, 9, 18);
  (iii) one radial solver, bound and scattering, real and complex potentials (QUANT-1 and 2, extended to Dirac in FIELD-5); (iv) one network of nuclides for decay, activation, burning, fusion and nucleosynthesis (FIELD-3). The textbook formulas (Rutherford, Mott, Møller, Bhabha, Klein–Nishina, Bateman, Molière) become references in the tests and short modules in `theories.approx`.
* **A user's body** is a `Shape` (signed distance) plus a `Material` (mass fractions, density, temperature). The bodies are those of `core.shapes`, which `fluid.md` plans as FLUID-1 (the shapes of `core.em.fdtd_geometry` with union, intersection, difference, pose and meshes). Transport needs only "inside" and the distance to the surface; until FLUID-1 is there, FIELD-8 starts on the existing `Shape`.
* **An error estimate has three parts**, returned separately: statistical (batches), numerical (a companion step or order), physical (the next order, or the data library's stated uncertainty).

### FIELD-1. Registry of particles and nuclides (A, 1 step)
*Computed:* masses, charges, spins, widths, lifetimes, branching ratios; for a nuclide mass excess, half-life, decay modes with Q; derived: B(Z,N), S_n, S_p, Q of any reaction with conservation checks (Z, A, charge, lepton number), thresholds, natural abundance mixes.
*Modules:* `core.data_particles`, `core.data_nuclides`, `core.species` (`particle("mu-")`, `nuclide("U-238")`, `reaction("d + t -> He-4 + n")`). `core.quantum.particles.SPECIES` and `scene.species` read from it. Includes the repairs of §5.
*Checks:* B/A of ⁵⁶Fe and ⁶²Ni; Q(d+t) = 17.59 MeV; NUBASE's Q against AME's differences; the atomic-mass and nuclear-mass conventions tested on β⁺ against electron capture.
*Data:* PDG 2024 (as in `core.data`), AME2020 and NUBASE2020 (IAEA AMDC, ASCII), IUPAC abundances, charge radii (Angeli–Marinova). The licence of the AME/NUBASE tables was not confirmed by a search: read it on the articles' pages before shipping.
*Needs:* nothing. *Risk:* low; column formats, metastable states.

### FIELD-2. Reaction kinematics and phase space (A, 1)
*Computed:* invariants s, t, u; thresholds; two-body decay and scattering in any frame; n-body phase space, dΦ_n = (2π)⁴δ⁴(P − Σp) Π d³p/((2π)³2E), by the exact recursion in invariant masses and by uniform sampling (RAMBO with massive reweighting); decay chains in flight with exponential proper times and vertices in space; Dalitz plots; Breit–Wigner masses.
*Modules:* `core.particles.kinematics`, `core.particles.phase_space`, `core.particles.cascade`. *Reuses:* `core.lorentz`, `core.spin_transport`.
*Checks:* the closed volume of massless n-body space, (2π)^(4−3n)(π/2)^(n−1) s^(n−2)/((n−1)!(n−2)!); the three-body elliptic integral; energy and momentum to round-off; π⁰ → γγ spectrum and opening angle; the atmospheric muon's survival.
*Needs:* FIELD-1. *Risk:* low.

### FIELD-3. Network of nuclides (A, 1)
*Computed:* dN/dt = [Λ_decay + φ(t) Σσ] N + N_i N_j⟨σv⟩ + S(t), with activity, heat (W, split into α, β, γ, neutrinos) and emitted lines.
*Method:* the linear part by the Chebyshev rational approximation (order 16) of the matrix exponential, fit for half-lives from μs to Gyr; the non-linear part by Radau with the analytic Jacobian.
*Modules:* `core.nuclear.network`. *Reuses:* the Radau and Magnus code of `core.quantum.open_systems` where it fits.
*Checks:* Bateman's closed form in mpmath, equal half-lives included; secular and transient equilibrium of the ²³⁸U chain; saturation of activation; conservation of A and Z; stochastic (Gillespie) decay as the second method.
*Needs:* FIELD-1. *Risk:* low; cancellations in Bateman (that is why it is the reference, not the solver).

### FIELD-4. Photons in any material (A, 1)
*Computed:* for a compound or mixture, 100 eV–100 GeV: coherent (form factor), incoherent (scattering function), photoelectric by subshell, pair and triplet; μ/ρ, μ_en/ρ, sampling of each process, fluorescence and Auger cascades.
*Modules:* `core.matter.materials` (composition, density; joined by name to `core.optics.materials` and `core.data_alloys`), `core.matter.photons`, `core.matter.relaxation`.
*Checks:* the sum over processes against the library's total; → Klein–Nishina (`core.quantum.compton`) at high energy; Stobbe's K-shell formula at low Z; the Bethe–Heitler limit α r_e² Z² (28/9 ln 2E/m − 218/27); about twenty XCOM values in tests.
*Data:* EPICS (EPDL, EEDL, EADL; ENDF format). Its page at LLNL (nuclear.llnl.gov/EPICS) gives **Creative Commons Attribution 4.0**: it can ship with a NOTICE entry, as Zou et al. does. **NIST's XCOM and ESTAR/PSTAR/ASTAR must not be shipped**: NIST claims copyright in its Standard Reference Data; single values serve in tests.
*Needs:* FIELD-1. *Risk:* medium; the library's size (a compact subset of the elements used, or a download by the user with a checksum).

### FIELD-5. Dirac's equation in a central field: levels, spinors, scattering (A, 1)
*Computed:* P′ = −(κ/r)P + (E − V + m)Q, Q′ = (κ/r)Q − (E − V − m)P for any V(r) with a Coulomb tail: bound levels and four-component spinors, extended nuclei, functions at the nuclear surface; phase shifts, f(θ) and g(θ), cross-sections of electrons and positrons, polarisation (Sherman function); Klein–Gordon's radial equation (pionic atoms).
*Method:* on the spectral elements, Coulomb functions and matching of QUANT-1 and the angular sums of QUANT-2 (`quant.md`), with kinetic balance against spurious states; the Yennie–Ravenhall–Wilson reduced series for the Coulomb sum. Second method: outward and inward integration with node counting.
*Modules:* `core.quantum.dirac_central`; `theories.approx` gets Born–Mott, McKinley–Feshbach.
*Replaces or checks:* `hydrogen.dirac_level` becomes a check, not the only source of relativistic levels; closes STATUS V27 (a).
*Checks:* Sommerfeld's levels to 10⁻¹²; Mott's series at high Z; the optical theorem; Z = 137 and above with an extended nucleus, refused with a point one.
*Ownership:* QUANT-7 contains this step and FIELD-20 as one. **Count them once.** I keep two, because the radial and the time-dependent solver share no code. The non-relativistic central field and scattering (Rutherford, hard sphere, optical potentials, coupled channels, Siegert poles) are QUANT-1 and QUANT-2 and are not planned here.
*Needs:* QUANT-1, QUANT-2. *Risk:* medium.

### FIELD-6. Energy loss of charged particles (A, 1)
*Computed:* the mean loss −dE/dx = K z² (Z/A) β⁻² [½ ln(2m c²β²γ² W_max/I²) − β² − δ/2 − C/Z + zL₁ + z²L₂] for muons, pions, protons, ions; the Berger–Seltzer form for e∓ with Møller and Bhabha; radiative loss; CSDA range and its inverse; straggling by Vavilov's integral (Landau and Bohr as limits); Bragg's additivity.
*Modules:* `core.matter.stopping`, `core.matter.straggling`; below about 1 MeV/u a fitted law in `theories.models.low_energy_stopping`, joined smoothly and flagged.
*Checks:* Vavilov → Landau (κ < 0.01) and → Gauss (κ > 10); its mean = the integral of the loss; a direct Monte Carlo of single collisions; twenty PSTAR/ESTAR values in tests; the density effect computed from the oscillator model against Sternheimer's parameters.
*Data:* mean excitation energies and Sternheimer's published parameters (numbers with citations); the radiative part from EEDL. *Needs:* FIELD-1, 4. *Risk:* medium; the region below 1 MeV/u is a fit, 2–10 %.

### FIELD-7. Deflection, knock-on electrons, bremsstrahlung, annihilation (A, 1)
*Computed:* elastic scattering on screened atoms (published analytic screening, later the atoms of QUANT-9) by FIELD-5's Dirac solver, tabulated; multiple scattering by Goudsmit–Saunderson's series; Møller and Bhabha collisions above a cut; bremsstrahlung spectra and angles; annihilation at rest and in flight; samplers for all.
*Modules:* `core.matter.electrons`, `theories.approx.moliere` (Molière, Highland).
*Checks:* the first transport moment against single scattering; Goudsmit–Saunderson against a brute Monte Carlo of single collisions; the integrated bremsstrahlung = the radiative stopping power; Bethe–Heitler at low Z.
*Needs:* FIELD-4, 5, 6. *Risk:* medium.

### FIELD-8. Transport in a user's bodies, I: the engine and neutral particles (A, 1)
*Computed:* the linear Boltzmann equation for a scene of `Shape` + `Material`, voxel bodies included; sources (point, beam, volume, nuclide from FIELD-3); fluence, current through a surface, deposited energy on a grid or in a body, pulse-height spectrum.
*Method:* analogue and weighted Monte Carlo, vectorised in NumPy; delta (Woodcock) tracking needs only "which body is at this point"; counter-based random streams, so a result does not depend on batching; each tally with its batch error; checkpoints.
*Modules:* `core.transport.engine`, `core.transport.tallies`, `core.transport.photons`.
*Checks:* exponential attenuation; energy balance per history to round-off; Chandrasekhar's H function for the albedo of a half-space; a discrete-ordinates solution of a slab as the second method; reciprocity of source and detector.
*Couples:* deposited power (W/m³) as a source for the heat solver. The same engine should carry the Monte Carlo photons of STAT-22 (radiative transfer): one transport code, two sets of cross-sections. *Proof:* the gamma absorption bench. *Needs:* FIELD-4; FLUID-1 for composed bodies. *Risk:* medium; Python speed (not measured), hence FIELD-28.

### FIELD-9. Transport, II: charged particles, fields, heat (A, 2)
*Computed:* e∓, muons, protons, α and ions with secondaries, in matter **and** in the user's E(r), B(r) (the same callables as `core.em.charge_orbit`); showers; the Bragg peak; charge left in the body; deposited heat and momentum.
*Method:* mixed (class II) condensed history with a random hinge, the step limited by the distance to the nearest surface, by the relative energy loss and by the field's curvature. Second method: single-scattering mode. First step: electrons and positrons, coupled to photons; second: heavy particles, fields, the source interfaces.
*Modules:* `core.transport.charged`, `core.transport.sources`.
*Checks:* **Fano's theorem** (uniform fluence whatever the density: exact); range and straggling of FIELD-6; in vacuum the orbit of `charge_orbit`; the step halved; backscatter coefficients.
*Not in it:* nuclear collisions of hadrons (declared; limits protons to about 200 MeV with a stated loss of fluence). *Needs:* FIELD-6, 7, 8; FLUID-4 (heat conduction) for the coupling. *Risk:* high; boundary crossing is where such codes fail, which Fano's test shows.

### FIELD-10. Nuclear structure models (A, 1)
*Computed:* the semi-empirical mass formula with its coefficients fitted here to AME2020 (values, covariance, residuals); Woods–Saxon levels with spin–orbit and Coulomb, magic numbers, ground-state spins, single-particle and BCS pairing energies; Coulomb and surface energy of an axially deformed drop, the fission barrier against fissility; form factors and electron scattering on a charge density.
*Modules:* `theories.models.nuclear_drop`, `theories.models.nuclear_shell`; `core.nuclear.form_factor`. *Reuses:* the central-field solver of QUANT-1, the Coulomb energy of a body from the electrostatics.
*Checks:* the harmonic oscillator and the infinite well; Bohr–Wheeler's expansion of the barrier; the r.m.s. residual against published fits (about 3 MeV for the drop); the spheroid's closed Coulomb energy.
*Needs:* FIELD-1; QUANT-1, 2. *Risk:* low.

### FIELD-11. α, β and spontaneous decay from the law (A, 1)
*Computed:* α width by the Gamow state (Siegert pole of QUANT-1) and by WKB; Geiger–Nuttall; β spectra dN/dE ∝ F(Z,E) pE(E₀ − E)² with F from Dirac functions at the nuclear surface; log ft; electron capture; neutrino mass at the end point; the neutron's lifetime from V_ud and g_A; γ widths by Weisskopf's estimate.
*Modules:* `core.nuclear.beta`, `core.nuclear.alpha`; the preformation factor in `theories.models`.
*Checks:* WKB against the exact width against `core.quantum.transfer`; the superallowed Ft; measured half-lives over 20 decades with the scatter reported, not hidden.
*Needs:* FIELD-1, 5; QUANT-1. *Risk:* medium; the matrix elements are data or models and must be labelled so.

### FIELD-12. Any tree amplitude, I: the engine and QED (A, 2)
*Computed:* helicity amplitudes of n → m processes by off-shell recursion: the current of a subset P of external legs, J_c(P) = D_c(P) Σ_{P=P₁∪P₂} ± V_c[J_a(P₁), J_b(P₂)], with spinors, propagators and vertices read from a table; the Fermi sign from the permutation. No diagram is drawn; the cost grows as 3ⁿ. Then dσ and dΓ with FIELD-2's phase space, polarised beams, cuts, adaptive integration; external Coulomb field (bremsstrahlung, pairs).
*Modules:* `core.qft.spinors`, `core.qft.model` (fields, masses, vertices), `core.qft.amplitudes`, `core.qft.cross_section`.
*Replaces or checks:* gives Compton (with polarisation, a moving electron), Møller, Bhabha, e⁺e⁻ → μ⁺μ⁻, e⁺e⁻ → γγ, γγ → e⁺e⁻, radiative processes; `core.quantum.compton` stays as the closed-form check. This replaces P2's list of separate formulas.
*Checks:* the closed forms of all those; the Ward identity (ε → k gives zero to round-off); crossing; traces of γ matrices evaluated numerically as the second method. A cross-section that diverges without a cut is refused.
*Needs:* FIELD-2. *Risk:* medium; signs of identical fermions.

### FIELD-13. Any tree amplitude, II: electroweak, Higgs, QCD (A, 1)
*Computed:* the Standard Model's vertices, CKM, colour summed explicitly; unstable particles with widths; decays of μ, τ, t, W, Z, H; the Z line shape and asymmetries; neutrino–electron scattering; e⁺e⁻ → hadrons with R(s); qq̄, gg → 2 and 3 partons.
*Modules:* `core.qft.standard_model`, using `core.qcd.su3` and `core.qcd.running`.
*Checks:* the muon's lifetime: 2.18776 μs at tree level and 2.19699 μs with the closed one-loop photon factor **(run)**, measured 2.19698; the cancellation of the E² and E⁴ growth of W_L W_L scattering by the Higgs; Parke–Taylor; Γ_Z; unitary against Feynman gauge.
*Needs:* FIELD-12. *Risk:* medium; the input scheme (G_F, M_Z, α) must be stated, tree level is 1–3 % off at the Z.

### FIELD-14. One loop of QED (A, 1)
*Computed:* scalar one-, two- and three-point functions; vacuum polarisation Π(q²), α(q²) with lepton loops and the hadronic part as data; the vertex, F₁(q²) and F₂(q²); Uehling's potential as a V(r) for FIELD-5; the soft-photon correction with a resolution ΔE; a_e as a series with published coefficients; the Euler–Heisenberg Lagrangian, vacuum birefringence, Schwinger's pair rate.
*Modules:* `core.qft.loops`, `core.qft.qed`, `core.qft.strong_field`.
*Checks:* F₂(0) = α/2π; the series to four loops gives a_e = 1.15965218·10⁻³ **(run**: 0.00115965217707**)**; numerical Feynman-parameter integrals against dispersion relations; independence of the photon mass after soft photons are added.
*Needs:* none strictly; FIELD-12 for the corrected cross-sections. *Risk:* medium; infrared terms.

### FIELD-15. Bound states with QED (A, 1)
*Computed:* the Lamb shift: self-energy with Bethe's logarithm **computed** (a Sturmian sum over states), vacuum polarisation, two-loop and recoil terms, nuclear size; hyperfine splitting and the 21 cm line; muonic hydrogen; positronium's levels and lifetimes.
*Modules:* `core.quantum.hydrogen_qed`; `hydrogen`'s ABOUT then points to it as the fuller theory.
*Checks:* ln k₀(1S) = 2.98413, ln k₀(2S) = 2.81177; 2S–2P 1057.8 MHz; 1S–2S to 10⁻¹⁰ or better instead of 2.9·10⁻⁶; 1420.4 MHz with the nuclear remainder of about 30 ppm shown; Uehling's 205 meV in μp both by perturbation and through FIELD-5.
*Needs:* FIELD-5, 14. Supplies QUANT-4 (atoms in fields) with Lamb shifts and g − 2. *Risk:* medium; bookkeeping of published coefficients, each with its source.

### FIELD-16. Gauge fields on a lattice (A, 2)
*Computed:* U(1), SU(2), SU(3) with Wilson's action S = β Σ(1 − Re tr U_p/N) in 2, 3, 4 dimensions: plaquette, Wilson loops with smearing, the static potential, string tension, Sommer's scale, Polyakov loops and deconfinement, gradient flow, topological charge.
*Method:* heat bath (Cabibbo–Marinari with Kennedy–Pendleton) + over-relaxation, checkerboard, on GPU 0 through `core.backend`, fp64; autocorrelation-aware errors. First step: the generator and local observables; second: potential, temperature, flow, continuum extrapolation.
*Modules:* `core.lattice.gauge`, `core.lattice.gauge_observables`; the estimators of STAT-3 and the counter-based random numbers of STAT-6 (`core.lattice.sampler`) are shared, not rewritten.
*Checks:* 2-D is solved exactly: the plaquette is a ratio of Bessel determinants, for SU(3) 0.060127 at β = 1 and 0.422532 at β = 6, for SU(2) I₂(β)/I₁(β) = 0.479279 at β = 2.3 **(run)**; the strong-coupling series; published 4-D plaquettes; r₀/a = 5.368 at β = 6 (from Necco–Sommer's fit); hybrid Monte Carlo as the second method with ⟨e^(−ΔH)⟩ = 1.
*Replaces or checks:* `theories.models.cornell` can take the computed potential and state how far its fitted κ and a are from it.
*Size:* a 32⁴ SU(3) field takes 0.6 GB in fp64, so memory is no limit. Production is hours to about a day of GPU 0 (speed not measured), under the host's thermal guard and with checkpoints. *Needs:* STAT-3 (or its autocorrelation part brought forward). *Risk:* high (own GPU kernel; critical slowing down).

### FIELD-17. Nuclear reactions: resonances and the optical model (A, 1)
*Computed:* single- and multilevel Breit–Wigner and Reich–Moore cross-sections with penetrabilities; Doppler broadening; elastic, absorption and total cross-sections of nucleons and α on nuclei by a complex Woods–Saxon potential through QUANT-2; the Coulomb barrier and S(E).
*Modules:* `core.nuclear.resonances`; `theories.models.optical_potential` (published global parameters).
*Checks:* unitarity; the area of a resonance conserved by broadening; the engine's broadening from 0 K to 293.6 K against the library's own two temperatures; measured angular distributions.
*Data:* resonance parameters of a few nuclides from ENDF/B. *Needs:* FIELD-1; QUANT-1, 2. *Risk:* medium.

### FIELD-18. Neutrons: data, transport, multiplication (A, 2)
*Computed:* moderation, shielding, activation (into FIELD-3), and the k eigenvalue of a scene; fission with prompt and delayed neutrons.
*Method:* a reader of pointwise files; free-gas and S(α,β) thermal scattering; FIELD-8's engine; power iteration with a source-convergence test. First step: data and fixed sources; second: thermal scattering and k.
*Modules:* `core.nuclear.endf`, `core.transport.neutrons`, `core.transport.criticality`.
*Checks:* the published analytic one- and two-group critical slabs and spheres (Sood, Forster, Parsons); the Maxwell spectrum in a non-absorber; the average logarithmic energy loss; Fermi age; Milne's extrapolation 0.7104 λ_tr; FIELD-22 as the second method.
*Data:* fission yields and delayed-neutron groups from ENDF/B; POINT 2018 (ENDF/B-VIII.0, linearised, broadened to 0, 293.6, 600 and 900 K; NNDC and IAEA) avoids writing a resonance processor. Its terms of use were not found: a download by the user with a checksum is the safe default.
*Bounds:* moderated systems and published analytic benchmarks only; see §4. *Needs:* FIELD-8, 17. *Risk:* high; data volume.

### FIELD-19. Thermonuclear reactions (A, 1)
*Computed:* ⟨σv⟩ = √(8/πμ) (kT)^(−3/2) ∫σ(E) E e^(−E/kT) dE with the Gamow peak and screening; D–T, D–D, D–³He; bremsstrahlung, α heating, Lawson's and the ignition criterion, a 0-D burning plasma; pp chain and CNO; primordial nucleosynthesis with `core.cosmology.flrw`.
*Modules:* `core.nuclear.thermonuclear`; rates into FIELD-3.
*Checks:* the narrow-resonance and saddle-point closed forms (in `theories.approx`); Bosch–Hale's published reactivities; the Sun's luminosity per reaction; Y_p ≈ 0.247 and D/H.
*Needs:* FIELD-1, 3, 17. *Risk:* low to medium; weak n ↔ p rates.

### FIELD-20. Dirac and Klein–Gordon waves in time (A, 1)
*Computed:* iħ∂ψ/∂t = [cα·(p − qA) + βmc² + qφ]ψ in 1, 2, 3 dimensions with the user's φ, A and time profiles; Klein–Gordon in the Feshbach–Villars form; charge density and current, projection on positive energies.
*Method:* split operator with the exact 4 × 4 exponential in Fourier space (no fermion doubling) and Chebyshev as the second route, on `schrodinger_nd`'s grid, gauge and GPU infrastructure.
*Modules:* `core.quantum.dirac_nd`, `core.quantum.klein_gordon_nd`.
*Checks:* Klein's step; Volkov's solution; relativistic Landau levels; Zitterbewegung's frequency; the limit of slow packets against the Pauli solver.
*Validity to state:* a one-particle equation; where the field creates pairs it says so with FIELD-14's rate. *Needs:* none. The Dirac part is the time-dependent half of QUANT-7 (count once); Klein–Gordon is only here. *Risk:* medium; dt ≲ ħ/mc² makes slow motion dear; with A(r) the per-axis gauge trick of `schrodinger_nd` does not carry over to α·A, so A enters the pointwise 4 × 4 factor.

### FIELD-21. Flavour mixing (B, 1)
Neutrinos: H = U diag(m²/2E) U† + √2 G_F n_e diag(1,0,0) through any density profile (Sun, Earth) by exact exponentials of layers; decoherence of wave packets. Neutral K, D, B: 2 × 2 non-Hermitian evolution, CP violation, entangled pairs. `core.particles.mixing`. Checks: two-flavour closed forms, the adiabatic MSW limit, `core.quantum.open_systems` as the second method. Needs FIELD-1. Low risk.

### FIELD-22. Neutron diffusion and reactor kinetics with heat (B, 1)
Multigroup −∇·D∇φ + Σφ = χνΣ_fφ/k + S in 2-D and 3-D; point and space kinetics with six delayed groups; feedback through temperature; xenon through FIELD-3. `core.nuclear.diffusion`, `core.nuclear.kinetics`. Checks: bare slab, sphere, cylinder; the inhour equation; FIELD-18. The operator −∇·(K∇u) + cu is FLUID-2's `core.pde`: this step adds groups, the eigenvalue and the kinetics, not a solver. Needs FIELD-18, FLUID-2, FLUID-4. Low to medium risk.

### FIELD-23. What a detector gives (B, 1)
Shockley–Ramo current i = q v·E_w for carriers drifting in the user's electrodes (field and weighting field from `core.em.electrostatics` and its successors), trapping, diffusion, Fano noise; gas gain; scintillation (Birks) with its light traced by `core.optics.rays.trace_scene` into `theories.models.photodetector`; Cherenkov (Frank–Tamm) with `core.optics.materials`' measured n(λ); transition radiation. `core.matter.cherenkov`, `core.transport.signals`, `theories.models.scintillator`. Checks: charge conservation (∫i dt = q), the parallel plate, the Cherenkov angle against FDTD with a moving source. Needs FIELD-9. Medium risk.

### FIELD-24. Dosimetry (B, 1)
Absorbed dose, kerma, LET spectra, equivalent and effective dose with ICRP 103's weighting factors, dose rate of any nuclide at any distance and behind any shield (computed, not tabulated), linear-quadratic cell survival as a model. `core.transport.dose`, `theories.models.radiobiology`. Checks: cavity theory, charged-particle equilibrium, point-source constants. ICRP's coefficient tables are copyrighted: not shipped. Needs FIELD-9. Low risk; not a medical instrument, to be said in ABOUT.

### FIELD-25. Matter fields on a 2-D lattice (B, 1)
φ⁴ in 2–4 dimensions (cluster, hybrid Monte Carlo): symmetry breaking, the mass from correlators, the renormalised coupling. The Schwinger model with **dynamical** fermions: a boson of mass e/√π, screening, string breaking, which pure SU(3) cannot show. `core.lattice.scalar`, `core.lattice.fermions2d`. Checks: the exact determinant on small lattices, the free field. STAT-6 samples discrete and unit spins; φ⁴ may join it as one more on-site term if its design allows. Needs FIELD-16, STAT-3. Medium risk.

### FIELD-26. Partons (B, 1)
DGLAP evolution at LO and NLO in Mellin space, checked against x space and the published Les Houches benchmark tables; F₂ and scaling violation; Drell–Yan and jets by folding FIELD-13's amplitudes. `core.qcd.evolution`, `core.qcd.dis`; the input distributions are fits, hence `theories.models.partons` (a published simple parametrisation; no bundled grids). Needs FIELD-13. Medium risk.

### FIELD-27. Two nucleons (B, 1)
Coupled ³S₁–³D₁ channels with a published potential (`theories.models.nn_potential`): the deuteron (2.2246 MeV, quadrupole moment, D-state), np and pp phase shifts, effective range, radiative capture np → dγ, photodisintegration. Uses the coupled channels of QUANT-1. Checks: the variational bound, measured phases. Low to medium risk.

### FIELD-28. Transport on the GPU (B, 1)
FIELD-8 and 9 as an event-based kernel in `core.backend`. Checks: the same tallies as the CPU within errors, Fano again. Worth doing only after the CPU's speed is measured. Medium risk.

### FIELD-29. Hadron masses, quenched (C, 2)
Wilson quark propagators by conjugate gradients on FIELD-16's fields; π, ρ and nucleon correlators; chiral and continuum extrapolation. Several days of GPU 0; the quenched spectrum is about 10 % off nature. Needs FIELD-16. High risk.

**Sum:** tier A 24 steps (FIELD-1…20), B 8 (FIELD-21…28), C 2 (FIELD-29); 34 in all, of which FIELD-5 and FIELD-20 (2 steps) are the same work as QUANT-7.
**What can run side by side:** {1 → 3 → 10, 11}, {4, 6 → 7 → 8 → 9}, {2 → 12 → 13, 14 → 15}, {16}, {20}. QUANT-1 and 2 feed the nuclear chain (10, 11, 17, 27) and FIELD-5, which feeds 7, 11 and 15: they go early.
**If only ten steps can be had:** 1, 2, 3, 4, 5, 6, 7, 8, 12 (both): nuclides and decay, Dirac's equation, the interactions of photons and charges with matter, photon transport, and all of tree QED. Lattice, weak interaction and loops then remain open and tier A is **not** closed.

**From other areas** (read in `fluid.md`, `stat.md` and `quant.md` as they stood during this audit): FLUID-1 `core.shapes` (FIELD-8, 9, 18, 23), FLUID-2 `core.pde` (FIELD-22), FLUID-4 heat conduction with any volume source (FIELD-9, 22; the engine has none today), STAT-3 errors of correlated series (FIELD-16, 25), electrostatics with arbitrary electrodes (FIELD-23), QUANT-1 and 2 the central field and scattering (FIELD-5, 10, 11, 17, 27).

---

## 4. What should not be built

* **Separate modules per formula** (Rutherford, Mott, Møller, Bhabha, μ⁺μ⁻, Bateman): references for the general solvers.
* **4-D lattice QCD with dynamical quarks near physical masses**: a supercomputer's task. FIELD-25 shows the physics of dynamical fermions exactly where it is affordable.
* **An event generator with parton showers and tuned hadronisation**, and hadronic cascades above a few GeV: large bodies of fits, checkable only against other codes.
* **Automatic multi-loop calculations**: published coefficients with sources suffice.
* **Large shell-model, density-functional or ab initio nuclear structure**, statistical (Hauser–Feshbach) reaction codes, a full ENDF processor: specialities with free codes of their own.
* **Nuclear explosives**: no supercritical disassembly, compression or implosion, no presets of metal assemblies. FIELD-18 stays with moderated systems, shielding and published analytic benchmarks.
* **Theories without confirmation** (supersymmetry, strings, grand unification).
* **Bundled NIST star/XCOM tables, ICRP tables, LHAPDF grids**: licences or copyright.
* **Clinical or licensing-grade dosimetry.**

---

## 5. Faults and duplications met

1. `core/qcd/running.py:130` `alpha_s`: no refusal below its declared validity (μ ≳ 1.5 GeV). At 4 loops it returns 0.477 at 1 GeV, 0.802 at 0.7 GeV and 1.873 at 0.6 GeV (2 loops: 0.782) without a word **(run)**. It needs a coded refusal or a returned truncation error.
2. `core/quantum/hydrogen.py:56, 61`: the nuclear mass defaults to the **proton's for every Z**. He⁺ 1s comes out 4.07·10⁻⁴ too shallow **(run)**, more than the fine structure the function exists to give. The default should come from the nuclide, or be refused for Z ≠ 1.
3. `core/quantum/hydrogen.py:61` `dirac_level`: Z = 138 dies with an uncoded "math domain error" **(run)**; the point nucleus's limit Zα < 1 needs a coded refusal.
4. `core/quantum/compton.py:52` `total_cross_section`: accepts a negative energy and returns a plausible cross-section (1.21·10⁻²⁸ m² at −0.2 mc²) **(run)**.
5. `core/quantum/particles.py`, `make`: a photon of negative energy or wavelength is made (E < 0); a massive particle with E_kin < 0 fails with an uncoded "math domain error" **(run)**.
6. `lfphys/README.md:172` says of `running` "matching at leading order"; since 2026-10-23 the code matches at one loop below the running, up to three loops.
7. `core/qcd/running.py:60, 116`: `ZETA3` defined twice.
8. `core/qcd/su3.py:14, 36`: the generators `T` overwrite the imported translation function `T`. Harmless today; the first refusal text added to the module will fail.
9. `core/relativity.py` (2+1) repeats what `core/lorentz.py` (3+1) has in general form (its docstring says so): one could call the other.
10. `core/quantum/scattering.py` holds only the photon's dipole pattern; the name misleads; QUANT-2 renames it `photon_dipole`.
11. `LAYERS.md:23–25` justifies the Schrödinger equation's place in the core by "the engine has no quantum field theory", and `PLAN.md` P2 lists tree processes as separate formulas: both to be rewritten with FIELD-12 to 15.

---

## 6. The working definition of "complete"

It does not fit this area without four changes.

* **The measure misses half of it.** Feynman and Landau–Lifshitz have no Standard Model, no lattice, little on reactions, and no fission, fusion technology, transport or dosimetry. Add a standard course of particle physics, one of nuclear physics and one of radiation physics to the measure.
* **"Without a small parameter" cannot be asked of field theory.** QED *is* computed as a series in α. The rule should read: the order is named, the next order's size is returned, and where no small parameter exists (confinement) the lattice computes it, with its spacing and volume as the errors.
* **"A closed form checks it" often does not exist** (nuclear masses, cross-sections of real materials). There a second method and a measurement with its uncertainty must be enough, and evaluated data libraries must count as data, not as law.
* **Coupling is not in the definition**, although it is what separates an engine from a set of formulas. Add (f): the law takes a user's body, material and field, and its output (heat, force, charge, light) is accepted by the neighbouring solvers.
