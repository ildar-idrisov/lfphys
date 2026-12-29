# stat: thermodynamics and statistical physics — what the engine has, what it lacks, what to build

Audit of 2026-12-29 of the tree the working tree of 2026-12-29 (commit d6ef54d with the first electrostatics steps). Paths below are relative to `lfphys/lfphys/` there. "Checked" = I ran it
(one CPU, the project's container. Reference numbers in the "checks" are from memory of the named sources unless the engine already cites
them: a builder reads the source before using one (nothing was fetched from the network for this audit).

**Short answer.** The engine has one good thing in this area, classical molecular dynamics (`core.md`), and one closed law, Planck's
(`core.optics.radiation`). There is no thermodynamics in it: no entropy, no free energy, no chemical potential, no equation of state
of a real substance, no phase equilibrium, no Monte Carlo of a model, no kinetic equation, no quantum gas, no superfluid, no
superconductor. By the brief's tiers most of the area is **A**. 28 steps, 43 step units: A 30, B 10, C 3.

---

## 1. What the engine has

| topic | modules | dimension | what it does, how checked | depth |
|---|---|---|---|---|
| classical MD, continuous forces | `core.md.system`, `cells`, `units`; potentials `theories.models.interatomic` | 2-D, 3-D | NVE (velocity Verlet), NVT (CSVR, Langevin BAOAB, also in a region), specular / thermal / soft walls, one piston, field, molecules (bonds, angles), affine box change with its work, heat and work counters closing dE = Q + W, edits at the current moment. Checked: NIST Lennard-Jones points, ideal gas, Γ distribution of K, Knudsen heat, time reversal, bit-identical GPU forces | **partial**: the best module of the area. Boxes only; Lennard-Jones family only; neutral when periodic; diagonal stress only; no NPT, no μ, no free energy |
| hard disks and spheres | `core.md.hard` | 2-D, 3-D | event-driven, exact to rounding; Z against Kolafa–Rottner and Kolafa–Labík–Malijevský with the ensemble correction | **partial**: a Python event loop of ~10⁴ collisions/s (STATUS V41 g); fluid branch only, no freezing |
| measurements of a run | `core.md.observables` | – | g(r), D from the MSD, KS against Maxwell with the DKW bound, block average, ψ₆ / Q₆ | **partial**: no correlation time, no error of D, no viscosity, no heat conductivity, no S(k), no entropy |
| black-body radiation | `core.optics.radiation` (56 lines) | – | B_λ, B_ν, Wien, σT⁴ | **whole as a closed law, nothing in matter**: no emissivity from the material, no exchange between bodies, no transfer |
| emission of particular bodies | tungsten's emittance (`core.data`), a grey wire (`theories.models.resistance_wire`), a black ray-traced scene (`core.raytrace`) | 0-D | measured emittance or a guessed ε band | **one bench each** |
| substances | `core.data`: water at 1 atm 0–40 °C (ρ, μ), water ρ at 0.1 MPa, dry air as an ideal gas; `core.data_alloys`: air 250–1000 K, enthalpies of three alloys; tungsten's c_p, h, vapour pressure | 0-D | tables with sources | **one bench each**; no p–V–T surface, no phase boundary, no latent heat of anything |
| fermions | `core.cosmology.flrw` (`fermi_dirac_energy`, `_pressure`: massive neutrinos), `theories.models.free_electrons` (T = 0) | – | private quadrature at μ = 0; Sommerfeld at T = 0 ("not computed" at T > 0, its line 12) | **one bench each** |
| open quantum systems | `core.quantum.open_systems`, `jumps`, `decoherence` | – | Lindblad with any jump operators | good in itself; no thermal bath (n_th, detailed balance) offered |
| a battery | `theories.models.cell` | 0-D | equivalent circuit fitted to one AA cell | **one bench**; the module says "not electrochemistry" |
| superconducting detectors | `theories.models.photodetector` | – | efficiency, dead time, jitter of a device | no superconductor in it |

**Can a user apply it to a body of their own?** In MD: their own box, mixture and molecule, yes; **their own material, no**. A pair
potential with parameters of its own fails (`KeyError 'a'` for a Morse term: checked; §5 fault 1), and a term defined outside the
package makes `clone()` and `step_error()` refuse, so exactly there the error estimate is lost (checked; fault 2). A container that is
not a box, no. **Coupling:** heat and work with walls, piston and field, yes; with a temperature field, a flow, light or an
electromagnetic field, no. **Error estimate:** the step error by a companion run and the first-law residual, yes; the statistical error
of a mean only with a block length the user guesses; finite size, no.

---

## 2. Gaps

What I searched for: case-insensitive `grep` over all `*.py` of `core` and `theories`; the hits were read. PLAN.md P4 and P8 and
STATUS V41 agree with it.

### Tier A: a whole law or class is absent

| # | topic | what is missing | evidence |
|---|---|---|---|
| G1 | thermodynamic potentials, equations of state | one object "substance" giving p, u, h, s, g, c_p, c_v, α, κ_T, speed of sound, Joule–Thomson; van der Waals; a real fluid; cycles and entropy production | `chemical potential`, `gibbs`: 0 hits; `entropy` only of qubits; `equation of state` only hard spheres and dark energy; no package `core.thermo` |
| G2 | phase equilibria | saturation, latent heat, triple and critical point, melting and sublimation curves, metastability; mixtures, solutions, osmosis, eutectics | `clapeyron`, `spinodal`, `nucleation`: 0 hits; `latent`/`vapour pressure` only tungsten's evaporation |
| G3 | quantum gases | μ(T, n), heat capacity and pressure of Bose and Fermi gases at any T; condensation; degenerate stars; phonon and photon gas from one integral | `bose`: 0 hits outside `flrw`; `polylog`: 0; `free_electrons` is T = 0 |
| G4 | chemical and ionisation equilibrium | partition functions of real molecules, mass action, dissociation, Saha, flame temperature | `saha`, `partition function`, `mass action`: 0 hits |
| G5 | lattice models, Monte Carlo, critical phenomena | Ising and its family, percolation, exponents, finite-size scaling | `ising`, `potts`, `wolff`, `metropolis` match nothing of physics (the hits are substrings such as "Comparison", "rising"); planned in P4, not built |
| G6 | kinetic theory | the Boltzmann equation, transport coefficients from a potential, rarefied flow | `DSMC`, `collision integral`: 0 hits; Chapman–Enskog once, inside `core.fluids.lbm` (its grid transfer); `BGK` is only the lattice Boltzmann collision of an isothermal incompressible flow |
| G7 | fluctuations and stochastic dynamics | Langevin and Fokker–Planck for any force, Kramers escape, master equations, fluctuation–dissipation, fluctuation theorems, noise as a source in a circuit or an instrument | `fokker`, `green-kubo`, `fluctuation-dissipation`: 0 hits; Langevin only as MD's bath; Johnson's 4kTR only a formula in `free_electrons` |
| G8 | electrolytes and electrochemical equilibrium | ions in solution, Debye length, double layer, Nernst potential, electrode kinetics, Donnan, electrolysis | `poisson-boltzmann`, `butler`: 0; `electrochem` twice, in `cell.py`, which says it is not that |
| G9 | thermal radiation in matter | emissivity from n + iκ and shape (Kirchhoff), exchange between bodies, radiative transfer, near field, Casimir–Lifshitz | `radiative transfer`: 0 hits in the code (STATUS V35 b names it as absent); `casimir`: 0; a view factor exists only from a point to a parallel rectangle, for a lens's picture (`core/optics/imaging.py:640`); emissivity = a measured table (tungsten) or a number put in by hand |
| G10 | superfluidity | Gross–Pitaevskii, vortices, Bogoliubov, two fluids, second sound | 0 hits for each |
| G11 | superconductivity | London, Ginzburg–Landau, vortices, BCS gap and thermodynamics, Josephson | 0 hits for each as physics; `vortex` is optical or a flow's; "superconducting" is a detector's name or the wall b·n = 0 of `core.em.magnetostatics` |
| G12 | order-parameter fields, kinetics of phase transitions | Landau theory in space and time, interfaces, surface tension, spinodal decomposition, solidification, nucleation | `cahn`, `phase field`, `surface tension` (as physics): 0 hits |
| G13 | liquid crystals | director elasticity, transition, response to a field (Landau VII ch. VI, V §140) | 0 hits. A by the brief's measure, last of the A by weight |

### Tier B: only special cases

| # | topic | what is missing | evidence |
|---|---|---|---|
| G14 | MD's materials | any potential but LJ/WCA/soft; many-body (metals, silicon); full stress tensor; NPT | `core/md/system.py:1840`, `:1954`; `barostat` only named |
| G15 | charges in bulk | Ewald sums, ionic crystals and melts, water | `system.py:1775` refuses (V41 a) |
| G16 | coexistence and free energy from atoms | Gibbs-ensemble, grand-canonical, NPT sampling, thermodynamic integration | no Monte Carlo of particles; V41 (ae) asks for it |
| G17 | statistical errors | correlation time, automatic blocking, equilibration test, reweighting | `observables.py:141` takes a fixed number of blocks |
| G18 | size and speed | 10⁵–10⁶ atoms; freezing of hard spheres | list rebuild on the CPU (V41 h), Python event loop (V41 g) |
| G19 | structure of liquids | S(k), integral equations, inhomogeneous fluids at walls | `percus`, `ornstein`: 0 hits |

### Tier C

G20 polymers and colloids beyond bead–spring chains (hydrodynamic interactions, self-consistent field). G21 quantum liquids from atoms
(path integrals; helium's λ point). G22 chemical kinetics with large mechanisms, membranes, glasses.

Not my area, but needed here: a temperature field in user bodies (heat conduction, convection: area of continua and heat); bands, phonon
spectra and quantum lattice models (solids, many-body); plasma kinetics (Vlasov, PIC: plasma/EM).

---

## 3. Steps, in the order I would build them

Seven general solvers carry the area; the rest are instances of them or their data:
**(i)** a substance as one Helmholtz function; **(ii)** one Gibbs-energy minimiser; **(iii)** one lattice sampler for any Hamiltonian;
**(iv)** one particle system with interchangeable potentials and ensembles; **(v)** one Boltzmann solver; **(vi)** one stochastic /
Fokker–Planck solver; **(vii)** one order-parameter field solver (Landau functionals: phase field, superconductor, condensate, nematic).

Layers by LAYERS.md §1: identities, samplers, solvers, measured equations of state → `core`; van der Waals and cubic equations, mean
field, Debye–Hückel → `theories.approx`; interaction laws and lattice Hamiltonians of a material → `theories.models`.

### STAT-1. A substance as one Helmholtz function (A, 1 step)
- **Computes:** from any a(T, ρ) per mole: p = ρ²∂a/∂ρ, s = −∂a/∂T, u, h, g, c_v, c_p, α, κ_T, w (sound), μ_JT, fugacity; inversion to (p,T), (p,h), (p,s), (u,ρ); stability ∂p/∂ρ > 0; spinodal; saturation by equal p and g (Newton in (ln ρ_l, ln ρ_v) with a spinodal start); the critical point (∂p = ∂²p = 0); latent heat; processes (isotherm, isentrope, isenthalp, throttle, free expansion) and cycles with Q, W and entropy produced.
- **Modules:** `core.thermo.helmholtz` (class `Substance`, truncated second/third-order jets in (T, ρ), so a user writes only a(T, ρ)), `core.thermo.processes`; `theories.approx.cubic_eos` (van der Waals, Redlich–Kwong, Peng–Robinson), `theories.models.lj_eos`.
- **Checks:** closed: van der Waals (p_c = a/27b², T_c = 8a/27Rb, Z_c = 3/8, its spinodal; critical exponents ½, 1, 3), Carnot, Otto and Joule cycles of an ideal gas. Second: jets against complex step and mpmath; Maxwell relations and Maxwell's equal-area rule as a residual; Clausius–Clapeyron slope against the solver's; LJ equation against `core.md` runs.
- **Reuses:** `core.numerics`. **Needs:** nothing. **Risk:** near-critical inversion (bracket on the spinodal, refuse inside the two-phase dome unless a quality is asked for).

### STAT-2. Reference substances (A, 2 steps)
- **Computes:** real water (IAPWS-95 with ice Ih IAPWS-06, melting and sublimation curves, viscosity, conductivity, surface tension), then argon, nitrogen, CO₂, helium-4, hydrogen, dry air as `Substance` data; `phase_at(p, T)`, triple points, humidity (moist air, dew point).
- **Modules:** `core.thermo.fluids` (evaluator of the common term types: polynomial, exponential, Gaussian, non-analytic), `core.thermo.water`, `core.thermo.data/*.json`.
- **Data:** IAPWS releases (free, with verification tables); coefficients of the other fluids from their papers through CoolProp's fluid files (MIT; numbers transcribed with the paper named). CoolProp in `tests/external` only.
- **Checks:** the releases' verification tables to all printed digits; NIST WebBook isobars; thermodynamic consistency of c_p from h and from s.
- **Replaces/checks:** water tables `core/data.py:692`, `:748`, air `:808` and `data_alloys.py:294` become checks of one source; gives ρ(T,p), c_p, k, μ, w, latent heat to the heat, fluid and acoustics areas.
- **Needs:** STAT-1. **Risk:** transcription (hundreds of constants): two independent transcriptions compared.

### STAT-3. Statistical estimators (B, 1 step)
- **Computes:** integrated correlation time with automatic window, Flyvbjerg–Petersen blocking, equilibration detection, jackknife and bootstrap of derived quantities, single and multiple histogram reweighting (WHAM / MBAR), "error not reliable" as a refusal when the run is shorter than ~50 τ.
- **Modules:** `core.stat.estimators`, `core.stat.reweight`; the pure statistics of `core.md.observables` moved here or to `tools` (settles V41 ad); `MD.sample(quantities, target_error)`.
- **Checks:** AR(1) series with exact τ; Gaussian overlap for free energy differences; reweighting of a two-level system.
- **Needs:** nothing. Everything sampled later uses it.

### STAT-4. Ideal quantum gases (A, 1 step)
- **Computes:** for a given density of states g(ε) (free gas in d = 1, 2, 3 with ε = √(p²c² + m²c⁴), harmonic trap, a user's band table) and statistics (Fermi, Bose, Boltzmann): μ(T, n), n, p, u, s, c_v, κ_T, number fluctuations; condensate fraction and T_c; the exact canonical recursion for N ≤ 10⁴ in a trap.
- **Modules:** `core.thermo.quantum_gas`, with F_j(η), Li_s in `core.special_statistics`.
- **Checks:** closed: Riemann ζ values at T_c, Sommerfeld expansion, 2-D gas in elementary functions, Chandrasekhar's degenerate pressure and limiting mass (with STAT-1's structure left to astrophysics), σT⁴ from the photon gas = `core.optics.radiation`. Second: mpmath; canonical against grand canonical.
- **Replaces/checks:** the private quadrature `core/cosmology/flrw.py:175–235`; `free_electrons` gets finite T (c = γT, smeared edge).
- **Needs:** nothing; bands from the solids area. **Risk:** overflow-free integrals for |η| ≫ 1.

### STAT-5. Partition functions, chemical and ionisation equilibrium (A, 2 steps)
- **(a) Molecules:** translation, rotation (nuclear spin: ortho/para), vibration with anharmonicity, electronic levels → c_p(T), s(T), g(T): `core.thermo.partition`. Checks: NIST-JANAF tables; para-hydrogen's c_p; Sackur–Tetrode.
- **(b) Equilibrium:** minimise G = Σ n_i μ_i(T, p, x) under element and charge conservation (dual Newton, phases that vanish), any species list: `core.thermo.equilibrium`; outputs composition, heat of reaction, adiabatic flame temperature, degree of ionisation; Debye lowering of the ionisation potential in `theories.approx`.
- **Data:** NASA Glenn coefficients (public domain), JANAF, NIST ASD levels.
- **Checks:** closed-form mass action of A₂ ⇌ 2A and Saha for hydrogen; second method: direct solution of the mass-action equations; NASA CEA's published examples.
- **Needs:** STAT-1. **Risk:** atomic partition functions diverge: the cut-off is a stated model.

### STAT-6. One lattice sampler for any Hamiltonian (A, 2 steps)
- **Computes:** H = −Σ J_ij f(s_i, s_j) − Σ h_i·s_i − Σ D(s_i) on any periodic or open lattice in 1–4 dimensions or a user's graph; spins: Ising, Potts, clock, XY, Heisenberg, Blume–Capel, user's table; bond disorder, vacancies; percolation as the case without energy.
- **Methods:** checkerboard heat bath and Metropolis on GPU 0 (`core.backend` kernel), Wolff and Swendsen–Wang clusters, parallel tempering, Wang–Landau for the density of states.
- **Modules:** `core.lattice.model`, `core.lattice.sampler`, `core.lattice.exact` (transfer matrix of strips, enumeration up to 6×6); `theories.approx.mean_field` (Weiss, Bethe).
- **Checks:** 1-D exact; Onsager–Yang; Kaufman's finite torus; Potts T_c = 1/ln(1 + √q) and the exact latent heat for q > 4; detailed balance tested on enumerated small systems (χ² of all states); two algorithms against each other; Wang–Landau g(E) against Beale's exact counts.
- **Needs:** STAT-3. Used later by the solids area (magnets) and by lattice QCD's bookkeeping. Proof: planned world U07.
- **Risk:** parallel random numbers: counter-based generator, tested.

### STAT-7. Critical phenomena (A, 1 step)
- **Computes:** Binder cumulants and their crossings, finite-size scaling fits with corrections and an honest error, exponents ν, β, γ, η, correlation functions and ξ, the helicity modulus (Kosterlitz–Thouless), first-order scaling; Landau theory and the ε-expansion beside them in `theories.approx`; a real-space renormalisation step on sampled configurations.
- **Module:** `core.lattice.criticality`.
- **Checks:** 2-D Ising exact exponents; 3-D Ising K_c = 0.2216546 and ν = 0.62997 (published); 2-D XY T_KT = 0.893; percolation exponents 4/3, 5/36.
- **Needs:** STAT-3, STAT-6. **Compute:** 3-D runs of L ≤ 128: hours on GPU 0 (cool it: the host's thermal limit).

### STAT-8. Mixtures, solutions, phase diagrams (A, 2 steps)
- **Computes:** for any G(T, p, x) or mixed Helmholtz function: number of phases by the tangent-plane test (Michelsen) on a convex hull start, flash, bubble and dew lines, liquid–liquid gaps, eutectics, azeotropes, critical lines, solubility, osmotic pressure, freezing-point depression; phase-rule check.
- **Modules:** `core.thermo.phase_diagram` (the minimiser of STAT-5 with several phases), `theories.approx.solutions` (ideal, regular, Flory–Huggins, Debye–Hückel), mixing rules for `cubic_eos`.
- **Checks:** Raoult, Henry, van 't Hoff limits; regular solution's exact binodal and T_c = Ω/2R; lever rule = mass balance; one measured vapour–liquid diagram and one eutectic (open source to be found).
- **Needs:** STAT-1, STAT-2, STAT-5. **Risk:** measured mixture data under free terms are scattered; CALPHAD databases are not free.

### STAT-9. Molecular dynamics for any material (B, 2 steps)
- **(a)** a term declares its own parameter names; tabulated u(r) with a stated interpolation error; a registry so a user's term is saved, cloned and gets `step_error`; Morse, Buckingham, Born–Mayer–Huggins, Aziz argon with Axilrod–Teller; torsions. Closes faults 1 and 2.
- **(b)** many-body forces: embedded atom (metals), Stillinger–Weber (silicon); the **full** stress tensor; NPT by stochastic cell rescaling and MTK with a triclinic cell; elastic constants from strain fluctuations.
- **Modules:** `core.md.system` (terms, stress), `core.md.barostat`, `theories.models.interatomic_many`.
- **Checks:** forces = complex-step gradient; stress = −∂F/∂ε by finite strain; volume distribution against the exact weight e^{−pV/kT}; lattice constant, cohesive energy and C_ij of Cu and Si as the potentials' papers state; NIST LJ.
- **Needs:** STAT-3. **Risk:** `system.py` is 2926 lines and drives a live world: split the file first, trajectories of today's cases bit for bit.

### STAT-10. Charges in bulk and rigid molecules (B, 2 steps)
- **Computes:** Ewald and smooth particle-mesh Ewald in 3-D periodic boxes, the slab correction, direct sum in walled boxes with a precomputed pair set; rigid constraints (SETTLE/RATTLE), SPC/E and TIP4P/2005 water, NaCl; dielectric constant from dipole fluctuations.
- **Modules:** `core.md.ewald`, `core.md.constraints`.
- **Checks:** Madelung constants of NaCl and CsCl; independence of the splitting parameter; Ewald against PME; NIST SPC/E reference energies; density and ε of the water models as published; closes V41 (a).
- **Needs:** STAT-9. **Risk:** FFT part on the GPU for speed.

### STAT-11. Monte Carlo of particles, free energy, coexistence (B, 2 steps)
- **Computes:** NVT, NPT, grand-canonical and Gibbs-ensemble sampling of the same systems as `core.md` (same terms, boxes, keys), Widom insertion, event-chain moves for hard bodies, thermodynamic and Gibbs–Duhem integration, Einstein-crystal free energy of a solid.
- **Modules:** `core.mc.particles`, `core.mc.ensembles`, `core.stat.free_energy`.
- **Checks:** MC = MD at NIST points; vapour–liquid curve and critical point of the LJ fluid (T_c 1.312, already cited); hard-sphere freezing near ρσ³ 0.939/1.037; μ by three routes; the substance of STAT-1's LJ equation. Closes V41 (ae) and may explain V41 (b).
- **Needs:** STAT-3, STAT-9. **Compute:** hours per curve.

### STAT-12. Transport coefficients (A, 1 step)
- **Computes:** D, η, κ, thermal diffusion of a gas from any pair potential: scattering angle → collision integrals Ω^(l,s) → Chapman–Enskog to higher Sonine order; from MD by Green–Kubo and by imposed gradients (SLLOD, heat flux).
- **Modules:** `core.kinetic.transport`, `core.md.transport`.
- **Checks:** hard spheres (η = 1.01603 × first order); tabulated LJ collision integrals; argon's measured η(T), κ(T) (STAT-2); the three routes against each other at low density.
- **Needs:** STAT-3, STAT-9 (off-diagonal stress). Proof: planned world U05.

### STAT-13. The Boltzmann equation: rarefied gas (A, 2 steps)
- **Computes:** ∂f/∂t + v·∇f + (F/m)·∇_v f = Q[f, f] around user bodies, 1-D to 3-D, Knudsen number 0.01 to ∞, walls with accommodation, mixtures, gravity; density, velocity, temperature, heat flux, force and heat on bodies.
- **Methods:** direct simulation Monte Carlo (no-time-counter, variable hard/soft sphere or the potential's own scattering), GPU kernel; second: a deterministic discrete-velocity solver with the Shakhov model (1-D, 2-D), stated as a model of Q.
- **Modules:** `core.kinetic.dsmc`, `theories.approx.bgk_kinetic`.
- **Checks:** free-molecular closed forms (effusion, drag of a sphere and a plate, Knudsen's thermal transpiration); relaxation to a Maxwellian with the BKW exact solution; Knudsen minimum in a channel; continuum limit against `core.fluids.lbm` and STAT-12's η, κ; entropy never falls (H theorem) within noise.
- **Needs:** STAT-3, STAT-12; body shapes from `core.geometry`. **Risk:** noise at low speed (variance-reduced form is C).

### STAT-14. Stochastic dynamics and fluctuations (A, 2 steps)
- **Computes:** (a) dx = a(x,t)dt + b(x,t)dW and underdamped Langevin for a user's force in any dimension, with stated Itô/Stratonovich meaning, weak order 2, coloured noise; first-passage times; (b) the Fokker–Planck equation in 1-D to 3-D (finite volume, positivity kept), its steady state and spectrum; master equations: exact for small state spaces and Gillespie; linear response and spectra (Wiener–Khinchin, Kubo, the quantum ħω/2kT form); Jarzynski and Crooks.
- **Modules:** `core.stochastic.sde`, `core.stochastic.fokker_planck`, `core.stochastic.master`, `core.stat.response`. Couplings: a Johnson-noise source for `theories.approx.circuits`, thermal noise of `core.mechanics.oscillators` and of the instruments; a thermal bath helper for `core.quantum.open_systems` with detailed balance.
- **Checks:** Ornstein–Uhlenbeck exact; Kramers and its turnover; moved harmonic trap (exact work distribution); kT/C of an RC circuit; (a) against (b).
- **Needs:** STAT-3. Proof: planned world S17.

### STAT-15. One solver of order-parameter fields (A, 2 steps)
- **Computes:** for F[ψ] = ∫ f(ψ, T, h) + ½ K|(∇ − iqA)ψ|² with ψ real, complex, vector or tensor and f given by the user: equilibrium (minimum), relaxation without and with conservation (models A and B), Hamiltonian flow, thermal noise of the right strength; 1-D to 3-D, periodic or in user bodies with a surface term.
- **Methods:** convex-splitting semi-implicit FFT on periodic boxes (GPU), gauge-covariant link variables on a masked finite-volume grid in bodies; adaptive step with the free energy forced not to rise.
- **Module:** `core.order_parameter`.
- **Checks:** tanh interface and its surface tension exactly; linear growth rate of spinodal decomposition; Lifshitz–Slyozov t^{1/3}; energy law; the two discretisations against each other; the noisy field below T_c against STAT-6.
- **Needs:** STAT-3; ask the heat/EM areas for one shared finite-volume operator on bodies rather than a third grid of its own.

### STAT-16. Superfluids (A, 2 steps)
- **(a)** the Gross–Pitaevskii equation in 1–3-D on top of `core.quantum.schrodinger_nd`'s split operator: ground states in a trap, rotation, vortices, solitons, dipolar term optional; the Bogoliubov spectrum on any stationary state; finite T by the self-consistent Popov step in `theories.approx`. **(b)** Landau's two-fluid equations: first and second sound, fountain effect, critical velocity, with helium's measured ρ_s(T), s(T).
- **Modules:** `core.quantum.gross_pitaevskii`, `core.fluids.two_fluid`.
- **Checks:** healing length and vortex profile, Thomas–Fermi, Kohn's mode at ω, 2-D breathing mode at 2ω, dark soliton; ideal limit = STAT-4; second-sound speed from the equation of state against the measured one (Donnelly and Barenghi 1998).
- **Needs:** STAT-4; STAT-2 (helium). **Risk:** the density-dependent phase breaks the operator's exactness: error by halved steps.

### STAT-17. Superconducting bodies (A, 2 steps)
- **Computes:** London's equation around user bodies in an applied field; time-dependent Ginzburg–Landau with the field solved self-consistently, in 2-D (thin film, long cylinder) and 3-D: Meissner state, vortex entry, pinning, critical current, intermediate state, magnetisation curve M(H), force on a magnet.
- **Modules:** `core.em.london` (exact linear law), `theories.approx.ginzburg_landau` on STAT-15.
- **Checks:** sphere and slab in closed form; H_c2 = Φ₀/2πξ², H_c3 = 1.695 H_c2; Abrikosov β_A = 1.1596; zero wall energy at κ = 1/√2; flux quantised to round-off (link variables); magnetostatics' μ → 0 body as the second method for London at λ → 0 (`core.em.magnetostatics`).
- **Data:** λ, ξ, T_c, H_c of Al, Pb, Sn, Nb with sources. **Needs:** STAT-15; the EM area's 3-D field in open space. **Risk:** 3-D grids need ξ/3 cells: small bodies only, refused otherwise.

### STAT-18. BCS thermodynamics, Josephson elements, conductivity (A, 1 step)
- **Computes:** Δ(T), C(T), H_c(T), penetration depth and quasi-particle tunnelling I(V); Mattis–Bardeen σ(ω, T) as a dispersive material for `core.optics` and `core.em.fdtd`; a Josephson junction (RCSJ, with STAT-14's noise) and SQUID as devices of `theories.approx.circuits`.
- **Modules:** `core.thermo.bcs`, `theories.models.josephson`.
- **Checks:** 2Δ/kT_c = 3.528, ΔC/γT_c = 1.426, Ambegaokar–Baratoff, Shapiro steps at hf/2e, the overdamped junction's exact I(V); measured C(T) of aluminium.
- **Needs:** STAT-4 (integrals). Strong coupling (Pb, Nb) stated as outside.

### STAT-19. Phase change with heat: solidification, boiling start, nucleation (B, 1 step)
- **Computes:** phase field coupled to the temperature with latent heat (dendrites, anisotropic surface energy), sharp-interface limit; classical nucleation rate and critical radius from STAT-2's data; curvature effects (Kelvin, Gibbs–Thomson).
- **Modules:** `core.phase_change` on STAT-15.
- **Checks:** Neumann's Stefan solution; Gibbs–Thomson undercooling of a sphere; nucleation barrier in STAT-6's lattice gas by umbrella sampling against the classical one.
- **Needs:** STAT-2, STAT-15, the heat area's temperature solver (its enthalpy method is the second method).

### STAT-20. Electrolytes and electrochemistry (A, 2 steps)
- **(a)** Poisson–Boltzmann and Nernst–Planck–Poisson for any ions around user bodies (1-D, axisymmetric, 3-D), double layers, colloid forces (DLVO), Donnan and membrane potentials. **(b)** electrodes: standard potentials, Nernst, Butler–Volmer, concentration overpotential, electrolysis with Faraday's laws, a galvanic cell from its chemistry as a circuit element.
- **Modules:** `core.electrolyte.poisson_boltzmann`, `core.electrolyte.transport`, `theories.models.electrode`.
- **Checks:** Gouy–Chapman and Debye–Hückel closed forms; Goldman's constant field; Cottrell's current; reciprocity; ions of STAT-10 in explicit MD near a wall; Daniell cell 1.10 V. `theories.models.cell` stays as a fitted device and is compared, not replaced.
- **Needs:** STAT-5 (μ of ions), `core.em.electrostatics` or its successor for the outer field. **Risk:** thin layers (λ_D ~ 1 nm against mm bodies): graded grid and a matched thin-layer form.

### STAT-21. Thermal radiation of bodies (A, 2 steps)
- **(a)** spectral and total emissivity from Kirchhoff's law: planar stacks (`core.optics.interfaces`), spheres and particles (`core.optics.mie`), gratings; Hagen–Rubens beside it. **(b)** exchange between user bodies: view factors by ray casting on `core.optics.rays`' shapes, grey and band-wise enclosures (radiosity), specular–diffuse surfaces, net heat to every face as a boundary condition for the heat area.
- **Modules:** `core.radiation.emissivity`, `core.radiation.exchange`.
- **Checks:** closed view factors (discs, plates, spheres; the rectangle's of `core/optics/imaging.py:640`; reciprocity and closure to round-off), concentric spheres, radiation shields; Monte Carlo against radiosity; tungsten's computed against Cezairliyan's measured emittance (`core/data.py:4503`), a solar equilibrium temperature.
- **Replaces/checks:** the ε band in `resistance_wire`; black surfaces of `core.raytrace`.
- **Data gap:** n + iκ of hot metals is thin; the difference is reported, not tuned.

### STAT-22. Radiative transfer in a medium (A, 1 step)
- **Computes:** Ω·∇I = κ(B − I) + scattering, grey or in bands, 1-D to 3-D, coupled to T through radiative equilibrium; diffusion limit; Einstein coefficients and line shapes (Doppler, Lorentz, Voigt) for a gas with levels from STAT-5.
- **Methods:** discrete ordinates and Monte Carlo photons, each the other's check. **Module:** `core.radiation.transfer`; `theories.approx.diffusion_radiation`.
- **Checks:** Milne's problem (Hopf constant 0.7104), Chandrasekhar's H functions, slab between black walls.
- **Needs:** STAT-21; Mie phase functions exist. Line lists of real gases (HITRAN) need registration: outside the step.

### STAT-23. Fluctuating electromagnetic field: Casimir–Lifshitz and near-field heat (A, 1 step)
- **Computes:** force and heat flux between planar stacks of real materials at temperatures T₁, T₂ from their Fresnel coefficients (Matsubara sum for the force, real-frequency integral with evanescent waves for the heat); proximity form for a sphere near a plane in `theories.approx`.
- **Module:** `core.em.fluctuational`.
- **Checks:** π²ħc/240a⁴ for ideal mirrors, thermal limit, Hamaker constant at contact, σ(T₁⁴ − T₂⁴) at a ≫ λ_T for black bodies; real- against imaginary-frequency routes.
- **Needs:** `core.optics.interfaces`, `materials` (data over a wide band: Drude tail stated). Independent of the rest.

### STAT-24. Large particle systems (B, 1 step)
- **Computes:** neighbour lists and integration wholly on GPU 0 for STAT-9/10/11; hard bodies by event-chain on the GPU; target 10⁶ LJ atoms.
- **Checks:** bit-equal forces where today's kernel promises them, else statistical equality with the CPU; 2-D melting through the hexatic as the proof.
- **Needs:** STAT-9, STAT-11. **Risk:** 11 GB, thermal limit of the card.

### STAT-25. Theory of liquids (B, 1 step)
- **Computes:** Ornstein–Zernike with Percus–Yevick, HNC and reference closures for any pair term and mixtures: g(r), S(k), p; classical density functional (fundamental measure + mean field) for a fluid at a wall: adsorption, wetting, surface tension.
- **Modules:** `theories.approx.liquid_structure`, `theories.approx.classical_dft`.
- **Checks:** PY hard spheres in closed form; contact-value theorem; against MD's g(r) and profiles; S(k) added to `core.md.observables`.
- **Needs:** STAT-9.

### STAT-26. Liquid crystals (A, 1 step)
- **Computes:** Landau–de Gennes Q-tensor and Frank elasticity in cells with anchoring and electric or magnetic field; defects; light through the result by Jones matrices (`core.optics.polarization`; Berreman 4×4 if the optics area builds it).
- **Module:** `theories.models.nematic` on STAT-15. **Checks:** Fréedericksz threshold, twist cell, defect energies, Maier–Saupe jump; Onsager's rods by STAT-11.
- **Needs:** STAT-15; anisotropic electrostatics (EM area).

### STAT-27. Polymers and colloids (C, 1 step)
Brownian dynamics with Rotne–Prager hydrodynamic interactions, chain statistics, Rouse and Zimm, Flory exponent 0.588; `core.md.brownian`. Bead–spring chains (FENE + WCA) exist already. Needs STAT-9, STAT-14.

### STAT-28. Quantum liquids by path integrals (C, 2 steps; days of GPU)
Path-integral MC with permutations for helium-4 (energy, superfluid fraction, λ transition), path-integral MD for light atoms. Checks: harmonic oscillator, ideal Bose gas (STAT-4), Ceperley's published helium table. Needs STAT-9, STAT-11 and the Aziz potential.

**The shortest path to "the basis is closed":** STAT-1 … 8, 12 … 18, 20 … 23, 26 with STAT-3 and STAT-9 they rest on: 33 step units.
STAT-1, 3, 4, 9, 23 can start side by side: they share no code.

---

## 4. What should not be built

1. A module per named model (an "Ising module", a "Carnot module", a "van der Waals bench"): instances of the seven solvers.
2. Electronic-structure DFT or machine-learned potentials: a field of its own; potentials come in as terms or tables.
3. Biomolecular force fields and protein folding.
4. GERG-2008-class natural-gas mixtures, REFPROP's full catalogue, CALPHAD alloy databases: data work, partly not free.
5. Large combustion mechanisms; equilibrium (STAT-5) and small user networks (STAT-14's master equation) suffice.
6. IAPWS-IF97: a speed form of the same water.
7. A second MD engine: STAT-9 to 11 extend `core.md`; its keys, edits and first-law ledger are its strength.
8. fp32 MD trajectories as a "fast mode" without a validation table (the module already refuses, rightly).
9. A phenomenological battery library beyond `cell`.

---

## 5. Faults and duplications met

1. **`core/md/system.py:1840`**: `_build_list` passes on only the parameters named `s2, eps4, rc2, ushift, fshift, sig, eps`. A pair term with others fails although the module says the term is injected: a Morse term gives `KeyError: 'a'` (checked).
2. **`core/md/system.py:296`**: `_term_from` refuses terms from outside `lfphys`; `clone()` goes through it, so `clone()` and `step_error()` fail for a user's term (checked). Refusing on loading a file is right; for an in-memory clone it is not needed.
3. **`core/md/system.py:2001–2008`**: `_coulomb` rebuilds all pairs (`triu_indices`) and the exclusion test (`np.isin`) every step: a whole step takes 5 ms at 200 charges and 90 ms at 800 on one CPU (checked). The pair set changes only with an edit.
4. **`core/md/system.py:1954, 2021, 2045, 2074`** (and `:1914` on the GPU): only the diagonal of the virial is formed, so shear stress and viscosity are out of reach although every term is at hand.
5. **`core/md/observables.py:141`**: `block_average` gives an error with 10 fixed blocks without looking at the correlation time; **`:184`** `diffusion_from_msd` returns no error at all.
6. **Water and air several times**: water's density in `core/data.py:692` (IAPWS SR6-08) and `:748` (WebBook table); air in `core/data.py:808` (Standard Atmosphere) and `core/data_alloys.py:294` (Lienhard's table). Each is sourced; one equation of state should serve all (STAT-2).
7. **Fermi–Dirac integrals** private to `core/cosmology/flrw.py:175–235`; **Langevin's function** twice (`core/em/magnetostatics.py:198`, `theories/models/iron_core.py:168`; a comment says so).
8. **PLAN.md P8** promises "thermodynamics … and cycles"; STATUS V41 lists only the Euler shock tube as left out of the subset. The cycles (and thermodynamics proper) are missing from the record of what was not done.
9. **STATUS V41 (b)**, the disagreement of NIST's two Lennard-Jones tables, is still unexplained; STAT-11 is the way to settle it.

---

## 6. The working definition of "complete"

It fits mechanics or optics better than this area. Changes I propose:

1. **"The law in core without a small parameter"** means here three things: the identities of thermodynamics, exact for *any* equation of state; exact sampling of the Gibbs distribution for *any* Hamiltonian the user writes, with its statistical error; the equation of motion of the distribution. The equation of state of a real substance is measured data, not a law, and should be counted under (c).
2. **"A closed form and a second method"**: interacting systems seldom have a closed form. Ask instead for the exactly solvable member of the family plus an independent algorithm or ensemble.
3. **Error** must name statistical error, finite size and equilibration, not only the step.
4. **Add (f), coupling:** the result can be handed to the neighbouring solver (heat, flow, field, light) through one description of a material and one temperature field. Without it an engine can pass (a)–(e) and still be a set of islands: `core.md`, `optics.radiation` and `cell` are that today.
5. "2-D and 3-D" reads here as the dimension of the lattice or the space *and* the choice of ensemble.
