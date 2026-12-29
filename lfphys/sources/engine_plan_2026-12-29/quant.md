# quant — quantum mechanics and its matter: completeness audit (2026-12-29)

Tree read: the working tree of 2026-12-29 (all of `core/quantum`, `core/spin_transport`, `core/qcd`, `core/md` headers, `theories/models/{free_electrons,interatomic,cornell,circuit_devices,photodetector}`, `theories/interpretations/bohm`,
`core/{data,data_alloys,data_optics,backend}`, the tests' names, STATUS V26, V27, V30, V33, V39–V41, PLAN P2–P6, P16, B10, B11). Two small runs in Docker (1 CPU) are quoted as "measured here".
Reference numbers marked (m) are from memory and must be checked against their source by the builder.

## 0. In short

* The engine is strong where **one particle** moves in a **given smooth potential** (1-D, 2-D, 3-D, spin ½, given vector potentials that may change in time), and for **one small open system** (dense Lindblad, d ≲ 30). That is about the first half of Landau & Lifshitz vol. 3.
* It has **no matter**: no quantum scattering theory, no angular-momentum algebra, no two interacting quantum particles, no exchange symmetry, no atom but hydrogen, no molecule, no crystal, no band, no phonon, no semiconductor from its physics, no magnetism or superconductivity as phenomena. Volumes 9 and 10 of the course and half of volume 3 are absent.
* 38 steps close it: **24 of tier A, 12 of tier B, 2 of tier C**; four of them (7, 20, 21, 38) stand in the `field` and `stat` drafts too, so 34 are this area's own (§3, end). Longest chain of dependencies: 1 → 9 → 23 → 24 → 31 (five deep), so four or five builders can work side by side.
* Five general solvers carry most of it: the central field (1), the many-body operator engine (10), Bloch states in any periodic potential (11), plane-wave density functional theory (23–24), drift–diffusion (15–16).

## 1. What the engine has

| topic | modules | dimension, validity | checked by | depth |
|---|---|---|---|---|
| wave packets, tunnelling, traps | `core.quantum.schrodinger_nd` (split operator, Chebyshev, LOBPCG), `schrodinger1d` | 1-, 2-, 3-D, any V array, A(r, t), V(r, t), spin ½ with a **static** b(r); uniform periodic grid; one mass | closed forms, two routes, GPU = CPU | **whole** for one particle in a smooth potential; **partial** at a Coulomb centre (1s to ~2·10⁻³ only after extrapolation, `test_schrodinger_nd.py:136`) |
| editable scene | `core.quantum.scene` | 1–3-D, five shapes, fields, detectors, unsharp measurement, jumps | about 40 tests, companion step | partial: «the particles do not interact»; no user-drawn V, no Coulomb |
| stationary 1-D scattering | `core.quantum.transfer` | 1-D staircase, complex V | closed forms | whole in 1-D |
| scattering in 2-D | `line_spectrum`, `run_family`, `sorkin` | the far field per energy behind a line, 2-D | Parseval, common end | one bench (slits); no 3-D, no cross-section |
| central field, bound | `core.quantum.radial` | uniform grid, dense `eigh`, no spin–orbit, no continuum | Coulomb, linear V | partial: one uniform grid cannot hold an atom's inner and outer shells (§5, 2) |
| hydrogen | `hydrogen`, `central3d` | Schrödinger functions, Dirac **energies** with leading recoil; dipole matrix elements but no rates | closed forms, 1S–2S | whole for field-free levels without QED; no fields, hyperfine structure or transitions |
| qubits, pairs, Bell | `qubits`, `marks`, `tools.bell_*`, `theories.models.photodetector` | **two** spins ½ | closed forms, QuTiP | whole for two qubits |
| open systems | `open_systems`, `two_level`, `jumps`, `decoherence` | dense Lindblad d ≲ 30 (V33 e), jumps with constant H and L, phenomenological rates | QuTiP, mpmath | whole for one small system; the bath is never derived |
| photon–electron | `compton`; `scattering` (a photon's dipole pattern only) | tree level, free electron | closed forms | one process |
| spin of a relativistic charge | `core.spin_transport` | BMT, Thomas | closed forms | whole (classical spin) |
| electrons in metals | `theories.models.free_electrons` | Drude–Sommerfeld at T = 0, one metal (copper) | closed forms | one bench; its own `conflicts` say copper's measured R_H is 0.748 of the model's |
| diode, MOSFET | `theories.models.circuit_devices` | SPICE parameters and digitised sheets | data sheets | model; nothing about carriers |
| molecules | `core.md` + `interatomic` | classical; bonds and 12-6 pairs fitted, argon units | NIST | the forces are not derived |
| optical constants | `core.optics.materials`, poles in `core.em.fdtd` | tables and Drude/Lorentz/Debye fits | sources | data, not computed |

**How good it is for a user.** Own potential: yes in `schrodinger_nd` (any array), no in `scene`. Own material: impossible, there are no materials in the quantum part. Coupling: a **given** electromagnetic field acts on the wave; the wave never acts back on a field, a body, a temperature or a circuit. Error estimate: good for time steps (`Scene.step_error`),
absent for the grid in `eigenstates` and `radial.levels`, whose results can be wrong by tens of per cent without a word (§5).

## 2. Gaps

Searched in all `*.py` (whole words where ambiguous): hartree, kohn, density functional, slater, clebsch, wigner 3j/d, racah, partial wave, phase shift, cross section, born approximation, lippmann, fermi-dirac, bose, phonon, debye, brillouin, band structure/gap, tight-binding, kronig, graphene, landau level, semiconductor, depletion, ising, heisenberg, hubbard, supercond, BCS, ginzburg, josephson,
london, zeeman, stark, hyperfine, antisymm, ewald, curie, dirac, floquet, jaynes, cavity, fock space, specific heat, helium, path integral, wkb, lanczos, landau-zener, berry, bragg, x-ray, form factor, plasmon, work function, photoelectric, thermionic. What they hit is named below; the rest gave nothing.

| # | gap | tier | evidence | why it matters |
|---|---|---|---|---|
| G1 | quantum scattering theory: continuum states, phase shifts, cross-sections, resonances | A | «partial wave» only in `mie_debye`; `core.quantum.scattering` is a dipole pattern | LL3 ch. XVII–XVIII; feeds gas transport, nuclear physics, diffraction |
| G2 | angular momentum algebra, spins above ½, more than two spins | A | no Clebsch–Gordan, 3j, d-matrix | every atom, nucleus, magnet |
| G3 | atoms in fields, hyperfine structure, transition rates, line shapes | A | zeeman, stark: nothing; hyperfine: only «not included» in `hydrogen` | spectra; magnetometry; the light of real matter |
| G4 | identical and interacting particles | A | `scene`: «no mutual potential, no exchange symmetry» | the exchange principle itself |
| G5 | atoms beyond hydrogen | A | «helium» is a lamp's line list | the periodic table |
| G6 | the Dirac equation as an equation (states, packets) | A | only `dirac_level`'s closed form; V27 a | LL4; heavy atoms, spin–orbit, graphene |
| G7 | many-body Hilbert spaces | A | P4 not built | LL9; chains, Hubbard, cavity QED |
| G8 | crystals, Bloch states, bands | A | nothing | the basis of all solid state |
| G9 | electrons in bands: heat capacity, conductivity, Hall, Seebeck | A | `free_electrons` at T = 0, sphere only | σ(T), κ, Hall of real metals |
| G10 | phonons, heat capacity of solids, thermal expansion | A | nothing | LL5, LL9; every heat and elasticity problem takes these as input |
| G11 | semiconductors and devices from carriers | A | diode only as SPICE | LL10-level transport; electronics |
| G12 | electron emission (photo, thermal, field), contact potential | A | «thermionic», «photoelectric», «work function»: nothing | the photoelectric effect cannot be computed at all |
| G13 | magnetism of matter (para-, dia-, ferro-, spin waves) | A | `curie` only as copper/ferrite data; iron is a measured B(H) | origin of every B(H) curve in the engine |
| G14 | superconductivity | A | a «superconducting box» is a boundary condition in `magnetostatics` | LL9 ch. V |
| G15 | Bose condensates, superfluids | A | nothing | LL9 ch. III |
| G16 | screening, plasmons, the interacting electron gas | A | «plasmons» only as an exclusion in `slit` | LL9–10; tests every functional |
| G17 | molecules: electronic structure, vibration, rotation, bonds | A | nothing | LL3 ch. XI; the forces `core.md` needs |
| G18 | X-ray, neutron, electron diffraction by matter | A | «Bragg» = a thin-film mirror | how structure is known |
| G19 | first-principles solids (density functional theory) | A | nothing | a user's own material without measured data |
| G20 | the standard approximations (perturbation theory, WKB, variational, golden rule, adiabatic, Born) with their measured difference | B | WKB only in the semiclassical arrival-time rule | requirement (b) of the brief |
| G21 | a spin coupling b(r, t), driven spin problems with motion | B | deferred in the `schrodinger_nd` docstring | Rabi/Ramsey/NMR with moving atoms |
| G22 | 3-D scattering by a body of any shape at one energy | B | 2-D time runs only | clusters, tips, dynamical diffraction |
| G23 | dynamics, temperature and dissipation of many-body systems | B | dense, d ≲ 30 | quenches, spectra, sensors |
| G24 | optical constants from structure | B | tables only | closes matter ↔ light |
| G25 | lattice heat conduction and resistivity against T | B | table values at room temperature | coupling with heat and circuits |
| G26 | coherent transport, quantum Hall, wells | B | nothing | modern solid state |
| G27 | magnetisation dynamics (LLG), domains | B | nothing | ferromagnets in time; `iron_core` has none |
| G28 | baths from a microscopic model, thermal states | B | rates T1, T2 are typed in | temperature in quantum dynamics |
| G29 | quantised light with matter; Maxwell–Bloch | B | nothing | laser, squeezed light, collapse–revival |
| G30 | quantum Monte Carlo; tensor networks | B / C | nothing | second methods beyond exact sizes |

## 3. Steps, in the order of building

Conventions for all: SI at the interface of anything that meets other areas, atomic units inside; every solver returns (value, numerical error, what the model leaves out); a result that has not converged is **refused** with a code, not returned; `ABOUT` as everywhere. Material numbers go to two new data modules, `core.data_atoms` and `core.data_solids`, opened by steps 4 and 11.
Permissive packages for `tests/external` only: PySCF (Apache-2.0; molecules, periodic GTH cells), QuTiP (BSD), phonopy (BSD), Kwant (BSD), QuSpin (BSD). GPL codes (GPAW, ABINIT, Quantum ESPRESSO) as single runs outside the repository.

### Block I — one particle and few particles (LL3, LL4)

**QUANT-1. The central field: bound and continuum states from one matrix.** Tier A, size 1. Closes the base of G1, G5; replaces `radial`.
* Computes −ħ²/2µ u″ + [V(r) + l(l+1)ħ²/2µr² + V_ls(r) l·s + separable non-local terms] u = Eu, also as a matrix equation (coupled channels). Spectral elements (Gauss–Lobatto–Legendre, order 10–16) on geometrically growing elements, faces at the potential's jumps. Bound states: a banded symmetric eigenproblem. Continuum: the **same** matrix with the surface term ½u′(a) gives the logarithmic derivative at a (R-matrix), matched to Riccati–Bessel or Coulomb functions F_l, G_l (own Steed continued fractions). Energy-normalised states; resonances as Siegert poles.
* Measured here with a 60-line prototype: 337 nodes, 1s of Z = 1 and Z = 80 to 7·10⁻¹⁰ and 9·10⁻¹⁰, 3s to 2·10⁻⁸; square-well phase shifts l = 0…3 to 10⁻¹³; 0.05 s for all.
* Modules: `core.quantum.central_field`, `core.quantum.coulomb_functions`; `radial.levels`/`wavefunctions` become calls to it; `theories.models.cornell` moves over.
* Checks: hydrogen any Z, l; Morse, Pöschl–Teller, 3-D oscillator; wells; Coulomb phases arg Γ(l+1+iη); Levinson's theorem; hydrogen's photoionisation cross-section (Stobbe) as a test of continuum normalisation. Second method: Numerov on a logarithmic mesh and Calogero's phase equation. mpmath for F, G.
* Also here: `schrodinger_nd.eigenstates` refuses an unconverged state (§5, 1).
* Needs: nothing. Risk: slowly falling r⁻⁴ tails (match far out, refuse otherwise).

**QUANT-2. Scattering theory.** Tier A, size 1. Closes G1.
* f(θ), dσ/dΩ, σ, momentum-transfer and viscosity cross-sections in 2-D and 3-D; Coulomb plus short range; identical bosons/fermions with spin statistics; spin–orbit polarisation; complex (optical) potentials; scattering length and effective range; time delay, Breit–Wigner fits; thermal averages and the collision integrals Ω^(l,s) for gas viscosity and diffusion; lab ↔ centre of mass; the classical deflection function beside it. In `theories.approx.scattering_approx`: Born 1–2, eikonal, WKB phases, each with its measured difference.
* Modules: `core.quantum.partial_waves` (the present `scattering.py` renamed `photon_dipole`), `theories.approx.scattering_approx`.
* Checks: optical theorem; hard sphere (4πa² → 2πa²); Rutherford, Mott for identical particles; Ramsauer minimum; ⁴He–⁴He. Second method: a 2-D/3-D packet run with `line_spectrum` in one case.
* Needs: 1. The kinetic area takes Ω^(l,s); the nuclear area takes the optical potential and coupled channels. Risk: low.

**QUANT-3. Angular momentum and systems of spins.** Tier A, size 1. Closes G2, G21.
* Exact Clebsch–Gordan, 3j, 6j, 9j (integer arithmetic under one square root), d-matrices, irreducible tensors, Wigner–Eckart. Spin systems of any s (up to ~10⁴ states): Zeeman, exchange, dipolar, quadrupolar, hyperfine, crystal-field terms; static spectra; pulses, echo, Ramsey, free induction, Floquet quasi-energies, Berry phase and curvature. State-vector propagation with the Magnus/CF4 code of `open_systems`. b(r, t) in `DrivenHamiltonian` (its integral over each half step), so a moving atom sees a radio-frequency field.
* Modules: `core.quantum.angular_momentum`, `core.quantum.spins`; `qubits.larmor`, `two_level` become checks.
* Checks: diagonalising J² in the product basis; Breit–Rabi, Landau–Zener, Majorana flips; QuTiP. Needs: nothing. Risk: phase conventions (fix Condon–Shortley as `central3d`).

**QUANT-4. Atoms in fields and their light.** Tier A, size 1. Closes G3.
* One-valence-electron atoms (hydrogen; alkalis from a published model potential fitted to levels) in the basis |n l s j I F m⟩: spin–orbit, hyperfine, magnetic and electric fields of **any strength** by diagonalisation; field ionisation widths by complex scaling on step 1's elements; E1, M1, E2 rates, selection rules, lifetimes, branching, polarisation per direction; photoionisation. Line shape: natural, Doppler, pressure (Voigt); hence the absorption and refractive index of a vapour as a medium for `core.optics` and as poles for `fdtd`; level populations with `open_systems` (optical pumping).
* Modules: `core.quantum.atom_levels`, `core.quantum.radiative`, `theories.models.alkali_potentials`, `core.data_atoms`.
* Checks: 2p→1s 6.265·10⁸ s⁻¹ (m), polarisability 9/2, linear Stark 3a₀eF at n = 2, Breit–Rabi of ⁸⁷Rb, sum rules. Data: hyperfine constants (Arimondo et al., RMP 49, 31), model potentials (Marinescu et al., PRA 49, 982). NIST's tables may be compared with, not copied (`data_optics` line 50).
* Needs: 1, 3. The QFT area supplies Lamb shifts and g − 2. Risk: rights on level tables.

**QUANT-5. The standard approximations beside the law.** Tier B, size 1. Closes G20.
* Rayleigh–Schrödinger series to any order, degenerate and quasi-degenerate (effective Hamiltonian); Sternheimer's equation (polarisabilities); time-dependent first and second order; the golden rule with step 1's continuum; sudden and adiabatic limits; WKB with Langer's and Maslov's terms, tunnelling, Gamow's factor, double wells; the variational method with Temple's lower bound. Each returns its validity number and its measured difference from the exact solver for the user's own problem.
* Modules: `theories.approx.{perturbation, wkb, time_dependent_pt}`. Checks: anharmonic oscillator series (Bender–Wu), Stark series, double-well splitting. Needs: 1, 3. The nuclear area uses Gamow's factor. Risk: low.

**QUANT-6. Two and three interacting, identical particles on a grid.** Tier A, size 1. Closes G4.
* i∂Ψ(r₁, r₂)/∂t with any masses, any pair potential (contact, soft Coulomb, Yukawa), outer potentials and spin: 2 or 3 particles in 1-D, 2 in 2-D (four axes, 48⁴ ≈ 5·10⁶ points on GPU 0), 2 in 3-D when the centre of mass separates (relative coordinate on step 1 or a 3-D grid); otherwise refused. Symmetriser per spin state. Output: one-body density, pair correlation, reduced density matrix, entanglement, detectors per particle.
* Modules: `core.quantum.few_body`; `schrodinger_nd.Grid.m` becomes a mass per axis (bit-identical for one mass); an interacting pair in `scene`.
* Checks: Moshinsky's coupled oscillators; two bosons with a contact force in a trap (Busch); Lieb–Liniger for N = 2, 3; Hong–Ou–Mandel of atoms; free evolution. Second method: Chebyshev, expansion in products. Best proof: the recoiling slit (R06). Needs: nothing. Risk: memory.

**QUANT-7. The Dirac equation.** Tier A, size 1. Closes G6.
* Radial: large and small components on step 1's elements with kinetic balance (no spurious states), finite nucleus, bound and continuum (Mott scattering, Sherman function). Time-dependent in 1-, 2-, 3-D: split operator with the closed 2×2 / 4×4 exponential of cα·p + βmc² per wavevector, given A and V. The Pauli equation as its limit, with the measured difference.
* Modules: `core.quantum.dirac`, `core.quantum.dirac_central`. Checks: `hydrogen.dirac_level`; relativistic Landau levels; Klein's step in closed form; Zitterbewegung; Chebyshev as second route. Needs: 1. The same 2-D solver serves graphene. If the QFT area plans it, build it once. Risk: splitting with A(r) (the spatial gauge trick of `schrodinger_nd` works per axis only).

**QUANT-8. A few charges in space, correlated: helium, H⁻, Li, H₂⁺, H₂, positronium.** Tier A, size 1. Closes part of G5, G17 without any approximation but the non-relativistic law.
* Explicitly correlated Gaussians exp(−½ xᵀAx) in relative coordinates, any masses, charges and spins, N ≤ 5, L = 0, 1; closed-form matrix elements; symmetrised; exponents found by the stochastic variational method and refined by gradient. Rigorous upper bound, variance estimate below. No Born–Oppenheimer step; a fixed-nuclei option gives H₂'s curve.
* Module: `core.quantum.correlated_gaussians`. Checks: He −2.903724377, H⁻ −0.527751017, Ps⁻ −0.262005070, H₂⁺ −0.597139063, Li −7.47806 hartree (m); the virial theorem; two-body = hydrogen. Its numbers are the reference for steps 9, 25, 26, 36.
* Needs: 3 (spin functions). Risk: ill-conditioned overlaps in double precision (10⁻⁸ expected, not 10⁻¹²).

**QUANT-9. Every atom: self-consistent fields.** Tier A, size 1. Closes G5.
* Z = 1…~100 on step 1's elements: Hartree–Fock (average of configuration), LDA, spin LDA, PBE; non-relativistic, scalar-relativistic, Dirac (with 7); direct and exchange integrals by Poisson solves on the same mesh. Output: total and orbital energies, density, X-ray form factor f(q), polarisability, ionisation by differences; ions; the pseudo-atom for step 23.
* Modules: `theories.approx.atomic_scf`, `theories.approx.xc_functionals` (own code: PW92, PBE; libxc is MPL and only a comparison).
* Checks: HF He −2.861680, Ne −128.547098, Ar −526.817513 (m); LDA against a few published NIST values; Janak's theorem; virial; Thomas–Fermi at large Z; He against step 8 (the correlation energy). Needs: 1 (7 for Dirac). Risk: open d and f shells (average only; multiplets by Slater integrals and step 3).

**QUANT-10. The many-body operator engine.** Tier A, size 1. Closes G7.
* Modes of three kinds — spins of any s, bosons with a cut (refused when the top level is occupied), fermions with their signs — on any graph; Hamiltonians as sums of products of local operators, or as h_pq, v_pqrs; sectors of N, S_z, momentum, parity; sparse or matrix-free; ground and low states by Lanczos with full reorthogonalisation, a residual bound and a degeneracy test. To ~5·10⁶ states on this host. Correlations, entanglement spectrum.
* Modules: `core.manybody.modes`, `core.manybody.lanczos`. Checks: Heisenberg chain (¼ − ln 2 per site by finite-size extrapolation and Bethe ansatz at each L), transverse Ising (Pfeuty), Hubbard (Lieb–Wu, two sites), Jaynes–Cummings ladder; dense `eigh`; QuSpin. Serves spins, Hubbard, cavity light, configuration interaction (26). Replaces nothing; `qubits` stays for two. Needs: 3. Risk: low.

### Block II — solids and quantum fluids (LL9, LL10, Kittel)

**QUANT-11. Crystals and electrons in any periodic potential.** Tier A, size 1. Closes G8.
* Lattice with a basis in 1-, 2-, 3-D, reciprocal lattice, Brillouin zone, paths, k-meshes, tetrahedra; Ewald sums (3-D and slab), offered to `core.md` as well (its open item «md.ewald»). Bloch states of −ħ²∇²/2m + V in plane waves: V given by the user as a function, a grid or V(G), plus separable non-local and spin–orbit terms; velocities, effective-mass tensors by k·p sums, Bloch oscillations of a packet; empirical pseudopotentials.
* Modules: `core.solid.crystal`, `core.solid.ewald`, `core.solid.bloch`, `theories.models.empirical_pseudopotentials`, `core.data_solids` (structures, lattice constants).
* Checks: empty lattice, Kronig–Penney, Mathieu's cosine lattice; Madelung constants; Si, Ge, GaAs gaps with Cohen & Bergstresser's 14 published sets. Second method: `schrodinger_nd` with a twist k (needs a wavevector offset in `Grid`, added here) and `transfer` for 1-D. Kronig–Penney, wells, optical lattices are cases, not modules. Needs: nothing. Risk: low.

**QUANT-12. Tight binding.** Tier A, size 1. Closes G8 (finite and topological).
* Any orbitals and hoppings (user, or Slater–Koster with distance laws), spin–orbit, overlap; ribbons, flakes, disorder; density of states by tetrahedra and by the kernel polynomial method; a magnetic field by Peierls phases (Hofstadter, Landau levels); Berry curvature, Chern numbers (Fukui–Hatsugai), edge states; packets with interband transitions.
* Module: `core.solid.tight_binding`. Checks: chain, square lattice, graphene (the linear cone, Landau levels ∝ √n), Haldane's phase diagram, SSH; `bloch` in the deep-lattice limit; Kwant. Needs: 11. Risk: low.

**QUANT-13. Electrons in bands: thermodynamics and transport.** Tier A, size 1. Closes G9.
* µ(T, n), energy, heat capacity, spin susceptibility from any bands (11, 12, 24) or a sphere. Linearised Boltzmann equation: relaxation time τ(k) or an elastic collision operator; a magnetic field by integrating along the orbits on the real Fermi surface (Chambers): σ(ω), κ_e, Seebeck, Hall, magnetoresistance as tensors of T and B.
* Modules: `core.solid.band_statistics`, `theories.approx.boltzmann_transport`; `free_electrons`' formulas stay as the spherical limit.
* Checks: Sommerfeld's γ, Wiedemann–Franz, Drude's tensor, closed forms in 1-, 2-, 3-D. Best proof: copper's R_H = 0.748 of the free value, which the engine holds as measured data and states as the free-electron model's conflict (`COPPER_HALL_PHYWE`). Hands σ(T, B), S(T), κ_e(T) to circuits, heat and `em`. Needs: 11 (12). Risk: τ is a model until step 31.

**QUANT-14. Lattice vibrations.** Tier A, size 1. Closes G10.
* Dynamical matrix from force constants: the Hessian of any `core.md` term, or step 24's finite displacements; acoustic sum rule, long-range term of polar crystals; dispersion, density of states, F(T), C(T), mean-square displacement, elastic constants C_ij, Grüneisen parameters and thermal expansion (quasi-harmonic), S(q, ω). Any crystal of step 11, 1- to 3-D, with defects as supercells.
* Modules: `core.solid.phonons`; Einstein and Debye models in `theories.approx.debye`.
* Checks: mono- and diatomic chains, fcc Lennard-Jones, Dulong–Petit and T³; second method: the velocity spectrum of `core.md` at low T; phonopy. Data: C_p and dispersions of Ar, Al, Cu, Si (digitised). Hands C(T), α(T), C_ij to the heat and elasticity areas. Needs: 11; a many-body (embedded-atom) term in `core.md` for metals (MD area). Risk: digitising.

**QUANT-15. Semiconductors: carriers and steady devices.** Tier A, size 1. Closes G11.
* Statistics of electrons, holes and dopants (Fermi integrals, incomplete ionisation, narrowing); Poisson with drift–diffusion of both carriers in 1-, 2-, 3-D on a non-uniform grid (finite volumes, Scharfetter–Gummel, Newton), any doping profile and geometry, ohmic, Schottky and gate contacts, heterojunctions by band offsets, Shockley–Read–Hall, Auger, radiative recombination, impact ionisation.
* Modules: `core.solid.carrier_statistics`, `theories.approx.drift_diffusion`, `theories.models.semiconductor_materials` (Si, Ge, GaAs, 4H-SiC).
* Checks: zero current at equilibrium, contact currents sum to zero, Shockley's diode, depletion width, MOS C(V), Gummel–Poon trends; second method: `solve_bvp` in quasi-Fermi variables in 1-D. Data: Varshni, Caughey–Thomas, Arora (published fits). Needs: 11/13 only for optional masses. Risk: convergence at high reverse bias; a real part's doping is unknown, so a 1N4007 cannot be predicted, only a stated structure.

**QUANT-16. Devices in time, with heat, light and circuits.** Tier B, size 1. Deepens G11.
* TR-BDF2 in time (as `circuits`), small-signal AC, Joule, Peltier and recombination heat in a lattice temperature, generation from absorbed light (`thin_films`, `rays` with silicon's n, k), emission by detailed balance; thermoelectric elements; the device as a `circuits` element.
* Checks: charge and energy balance; reverse recovery; Shockley–Queisser limit with measured sunlight; `Diode`'s SPICE parameters **fitted from** the computed device. Needs: 15; the heat solver of the thermal area. Risk: stiffness; 2-D cost inside a circuit (minutes).

**QUANT-17. Electrons leaving matter.** Tier A, size 1. Closes G12.
* Supply function of the metal's electrons × exact transmission of the surface barrier (image force, applied field; `transfer` or step 1): thermionic, field and Schottky emission from one integral, with Richardson, Fowler–Nordheim and Murphy–Good as its limits; photoemission with its energy spectrum and Fowler's temperature law, stopping potential, quantum yield as measured data; contact potential; space charge (Child–Langmuir) with the electrostatic solver; vacuum diode and photocell as circuit elements.
* Modules: `core.solid.emission`, `theories.models.photoemission` (the plan's M8a), `core.data_solids` work functions. Data: Michaelson 1977 and later reviews, Millikan 1916. Needs: 13's statistics (sphere suffices), `core.em.electrostatics`. Risk: real surfaces scatter by 0.1–0.5 eV; yields are data, not theory.

**QUANT-18. Magnetism of matter.** Tier A, size 1. Closes G13.
* Ions: Hund's ground terms, Curie and Van Vleck paramagnetism, crystal fields (3); electrons: Pauli, Landau, de Haas–van Alphen on any band; lattices of classical spins (Ising, Heisenberg, anisotropy, dipolar) by Metropolis and Wolff with finite-size scaling: M(T), χ(T), C(T), T_c in 2-, 3-D; mean field and linear spin waves beside them.
* Modules: `core.manybody.spin_lattice` (GPU checkerboard), `theories.approx.{mean_field_magnetism, spin_waves}`. Checks: Onsager and Yang, high-temperature series, Bloch's T^{3/2}, small clusters against 10. Data: J of Fe, Ni, EuO, Gd; M(T) curves. Hands M_s(T), χ(T), A, K to `em` and 33. Needs: 3, 10 (test), 12. If the statistical area builds the lattice Monte Carlo, take it there. Risk: low.

**QUANT-19. Superconductivity from pairing.** Tier A, size 1. Closes G14.
* The gap equation Δ(T) for s- and d-wave on any bands; thermodynamics; Bogoliubov–de Gennes on lattices of step 12 (surfaces, impurities, vortices, junctions): density of states, Andreev states, Josephson current–phase relation, BTK conductance; Mattis–Bardeen σ(ω) → surface impedance for `tline`, `fdtd`, `thin_films`; a resistively shunted junction and SQUID as circuit elements.
* Modules: `theories.approx.{bcs, bogoliubov_de_gennes}`, `theories.models.josephson_element`. Checks: 2Δ/T_c = 3.528, ΔC/C = 1.43, Ambegaokar–Baratoff, Shapiro steps. Data: Al, Sn, Pb, Nb, NbN. Needs: 12, 13. Risk: low.

**QUANT-20. Superconducting bodies: Ginzburg–Landau and London.** Tier A, size 1. Closes G14 in space.
* Time-dependent Ginzburg–Landau with its own A in 2-, 3-D for a user's body (link variables, semi-implicit; the solver family of `schrodinger_nd`'s gauge phases): Meissner state, vortex lattices, H_c1, H_c2, H_c3, flux flow, transport current; London bodies (finite λ, fluxoid conservation) in `core.em.magnetostatics` in place of its perfect box: screening, trapped flux, levitation force.
* Modules: `theories.approx.ginzburg_landau`, an extension of `magnetostatics`. Checks: Abrikosov β = 1.1596, H_c3 = 1.695 H_c2, London sphere and slab in closed form; step 19's gap near T_c. Needs: `em`. Risk: large κ in 3-D (cost).

**QUANT-21. Condensates and superfluids.** Tier A, size 1. Closes G15.
* Gross–Pitaevskii in 1–3-D with the split operator and one non-linear term (same GPU kernel): ground states (imaginary time, then Newton–Krylov with a residual), rotation, vortices, solitons, expansion, two components with spin; Bogoliubov modes; the ideal Bose gas in any trap (exact levels). A side gain: the non-linear Schrödinger equation of optics.
* Modules: `theories.approx.mean_field_bose`, `core.manybody.ideal_gas` (shared with the statistical area). Checks: solitons, Thomas–Fermi, Kohn's mode, Bogoliubov's law, few bosons of step 10. Data: scattering lengths of ⁸⁷Rb, ²³Na (or step 2). Needs: nothing. Risk: low.

**QUANT-22. The interacting electron gas and screening.** Tier A, size 1. Closes G16.
* Lindhard's χ₀(q, ω, T) in 1-, 2-, 3-D; the random-phase approximation and local fields; plasmons, Thomas–Fermi and Friedel screening, structure factor, g(r), exchange and correlation energies, stopping power of a charge.
* Modules: `core.manybody.lindhard`, `theories.approx.rpa`. Checks: 2.21/r_s² − 0.916/r_s Ry; f-sum rule; Gell-Mann–Brueckner at small r_s; PW92 of step 9. Metals' ε(q, ω) for 30; stopping power to the nuclear area. Needs: 9 (test). Risk: low.

**QUANT-23. Solids and molecules from first principles, I: energies.** Tier A, size 1 (large). Closes G19.
* Kohn–Sham equations in plane waves: Goedecker–Teter–Hutter pseudopotentials (analytic, tables printed in PRB 54, 1703 and 58, 3641), LDA/PBE with spin, Hartree by FFT, Ewald (11), smearing, k-meshes, blocked eigensolver, Pulay/Kerker mixing, GPU kernel; an isolated molecule in a box with a cut Coulomb kernel. Output: energy with its cutoff and k-mesh errors, density, bands, density of states, equation of state.
* Modules: `theories.approx.plane_wave_dft`, `theories.models.gth_pseudopotentials`. Checks: the variational fall with the cutoff; pseudo-atoms against step 9; H₂⁺ and H₂ against 8; Si, Al, NaCl, Cu: a₀ and B₀ against published all-electron values; PySCF with the same pseudopotentials.
* Needs: 9, 11. Risk: the largest of the block; transition metals need ≥ 100 hartree (GPU). Size limit ~30 atoms, refused above. The functional's error (1–3 % in a₀, gaps too small by 30–100 %) is reported as the model's, apart from the numerical one.

**QUANT-24. First principles, II: forces, stress, and what follows.** Tier B, size 1. Deepens G10, G13, G19.
* Hellmann–Feynman forces, stress; relaxation of atoms and cell; force constants for 14; C_ij; collinear magnetism and exchange constants J for 18; slabs and work functions for 17; Born charges by a finite field; Born–Oppenheimer dynamics as an injected term of `core.md`.
* Checks: forces and stress against differences of the energy; energy conservation in `core.md`; Si phonons and C_ij. Needs: 23, 14. Risk: hours of GPU per crystal; needs the step limits of the backend's temperature guard.

**QUANT-25. Molecules: mean field in Gaussian bases.** Tier A, size 1. Closes G17 (electrons).
* One- and two-electron integrals (Obara–Saika or Rys, batched in NumPy/CuPy), restricted and unrestricted Hartree–Fock, Kohn–Sham on Becke's grids with step 9's functionals; dipole and higher moments, polarisability, density and electrostatic potential (→ `core.em` as a charge distribution), orbitals. Up to ~150 basis functions; refused above.
* Modules: `core.quantum.gaussian_integrals`, `theories.approx.hartree_fock`, basis sets as data. Checks: H₂⁺ exactly in spheroidal coordinates (second method), basis-set limits, PySCF, step 23 for the same molecule. Data: STO-3G, 6-31G*, cc-pVDZ/TZ (published; terms of the Basis Set Exchange to be read). Needs: 9. Risk: speed of pure NumPy integrals (minutes for 100 functions).

**QUANT-26. Molecules: correlation and the motion of nuclei.** Tier A, size 1. Closes G17.
* MP2 and full configuration interaction through step 10; analytic gradients; geometry; potential curves and surfaces; rotation–vibration levels (step 1 for a diatomic, normal modes and anharmonic terms beyond); infrared and Raman lines, Franck–Condon factors; C₆ coefficients by Casimir–Polder, so that `interatomic`'s well depths can be compared with computed ones.
* Modules: `theories.approx.molecular_correlation`, `core.quantum.nuclear_motion`. Checks: H₂ against 8; Morse; HCl and CO constants; dissociation where Hartree–Fock fails. Needs: 25, 10, 1. Coupled clusters left out (§4). Risk: size (10 electrons in ~20 orbitals).

**QUANT-27. Diffraction by matter.** Tier A, size 1. Closes G18.
* Structure factors with form factors from step 9 (X-rays), scattering lengths (neutrons), Mott–Bethe (electrons); Debye–Waller from 14; Laue, rotating crystal and powder patterns with intensities; liquids and glasses from `core.md`'s g(r); dynamical diffraction: two beams (Darwin width) and multislice for electrons (the split operator).
* Modules: `core.solid.diffraction`, `theories.approx.dynamical_diffraction`. Checks: Ewald's sphere geometry, systematic absences, integrated intensities; finite crystal summed atom by atom; step 28 for a small cluster. Needs: 9, 11, 14. The optics area may share the X-ray part. Risk: low.

### Block III — depth

**QUANT-28. One energy, any body, 3-D.** Tier B, size 1. Closes G22. The Lippmann–Schwinger equation ψ = φ + G₀Vψ for any V(r) in 2-, 3-D by FFT convolution with a truncated Green function and GMRES (GPU): f(k′, k), total cross-section, near field, clusters. `core.quantum.lippmann_schwinger`. Checks: 2 for a ball, optical theorem, reciprocity, Born; a time run. The same scalar solver serves acoustics. Needs: 2. Risk: strong resonances (GMRES stagnates: refuse).

**QUANT-29. Many-body dynamics, temperature, dissipation.** Tier B, size 1. Closes G23. On step 10: Krylov time evolution with an error bound, spectral functions by continued fractions, finite-temperature Lanczos, sparse Liouvillians and quantum trajectories with time-dependent H and L (lifting V33 d, e). `core.manybody.{dynamics, thermal}`, extensions of `open_systems`, `jumps`. Checks: free fermions, dense results, QuTiP. Needs: 10. Risk: low.

**QUANT-30. Optical constants computed.** Tier B, size 1. Closes G24. ε(ω) of a crystal from bands (interband velocity matrix elements, Drude part from 13, lattice part from 14), Kramers–Kronig and f-sum checks, excitons of Wannier's model, absorption of molecules by real-time propagation of 23/25; output as a `core.optics.materials` entry and as `fdtd` poles with the fit's error. Checks against the engine's own tables of Al, Au, Ag and SiO₂. `theories.approx.optical_response`. Needs: 13, 14, 23. Risk: gaps too small (scissors shift stated as a fit).

**QUANT-31. Heat conduction and resistivity from the lattice.** Tier B, size 1. Closes G25. Bloch–Grüneisen and the electron–phonon coupling (deformation potential, then finite displacements from 24); three-phonon Boltzmann equation from third derivatives, boundary and isotope scattering; Callaway's model beside it. Output ρ(T), κ(T) for circuits and heat. `theories.approx.{electron_phonon, lattice_conductivity}`. Checks: Ar and Si κ(T); MD Green–Kubo; Cu's measured ρ(T) (`COPPER_ROESER_R_OVER_R0`). Needs: 13, 14, 24. Risk: hours to a day of GPU for Si.

**QUANT-32. Coherent transport and confined electrons.** Tier B, size 1. Closes G26. Landauer–Büttiker by recursive Green functions on step 12's lattices with any leads and disorder; conductance steps, resonant tunnelling, quantum Hall, noise; self-consistent Schrödinger–Poisson for wells and inversion layers. `core.solid.landauer`, `theories.approx.schrodinger_poisson`. Checks: `transfer` in 1-D, quantised 2e²/h, Kwant. Needs: 12, 15. Risk: low.

**QUANT-33. Magnetisation in time.** Tier B, size 1. Closes G27. Landau–Lifshitz–Gilbert for atomistic spins and for a continuum body (exchange, anisotropy, applied and demagnetising field by FFT or `magnetostatics`), temperature by a stochastic field, spin torque: domains, walls, hysteresis of a grain, resonance. `theories.approx.spin_dynamics`. Checks: Stoner–Wohlfarth, wall width and Walker's speed, Kittel's resonance, µMAG problems 1–4. Needs: 18, `em`; one owner between `quant` and `em`. Risk: 3-D cost (GPU).

**QUANT-34. Baths from physics.** Tier B, size 1. Closes G28. From a spectral density and a temperature: Bloch–Redfield and Davies generators with detailed balance, pure dephasing, spontaneous and thermal emission rates from step 4's dipoles; decoherence of a position by real gas and thermal photons (closing V33 f); an exact reference by the discretised bath (star-to-chain, step 10/37). `theories.approx.weak_coupling_baths`. Checks: thermal steady state, spin–boson closed form for dephasing, QuTiP. Needs: 4, 29. Risk: Redfield's negative populations (report).

**QUANT-35. Quantised light and matter.** Tier B, size 1. Closes G29. Field modes of step 10 with atoms: Jaynes–Cummings, Dicke, input–output, squeezing, g⁽²⁾, Wigner functions, homodyne records; two- to four-level Maxwell–Bloch matter as a medium of `fdtd` (gain, laser threshold, slow light). `core.quantum.quantum_optics`, an `fdtd` medium. Checks: collapse and revival, Schawlow–Townes, Beer's law at weak field. Needs: 10, 29, 4; agree with the optics area. Risk: medium (coupling to `fdtd`).

**QUANT-36. Variational and diffusion Monte Carlo.** Tier B, size 1. Closes G30, a second method for 9, 23, 25. Slater–Jastrow and boson trial functions, energy and variance minimisation, fixed-node diffusion with time-step and population extrapolation, vectorised walkers on GPU. `theories.approx.quantum_monte_carlo` (exact for bosons and nodeless states: core route). Checks: H, He, H₂ (8), the electron gas against PW92's data. Needs: 25, 8. Risk: noise, days for the electron gas table (use a few densities).

**QUANT-37. Tensor networks.** Tier C, size 1. Matrix product states: DMRG, time evolution (TDVP), finite temperature by purification, for chains of 100–500 sites of any step-10 model; discarded weight as the error. `core.manybody.mps`. Checks: 10, Bethe, free fermions. Needs: 10.

**QUANT-38. Path-integral Monte Carlo.** Tier C, size 1. Finite-temperature quantum particles (distinguishable, bosons): zero-point effects in `core.md` liquids by ring polymers, trapped bosons, small helium clusters. `core.manybody.path_integral`. Checks: oscillators, ideal bosons (21). Needs: `core.md`. Risk: bulk superfluid helium needs days of sequential code; leave it out.

**Order and parallel work.** Start together: 1, 3, 6, 11, 21 (no dependencies). Then 2, 4, 5, 7, 8, 9, 10, 12, 14, 15; then 13, 16–20, 22, 23, 25; then 24, 26, 27; then block III in any order. If only half can be done: 1, 2, 3, 4, 6, 9, 10, 11, 13, 14, 15, 17, 18, 19, 21, 23, 24, 25 leaves no volume of the course without its main law.
**Overlaps with the other areas' drafts** (`field.md` and `stat.md` as they stood on 2026-12-29, 18:24; the EM and heat areas' files were not there yet). Build each once:

| here | there | proposal |
|---|---|---|
| 1, 2, the radial half of 7 | FIELD-5 (2 steps) | one solver: step 1's elements for Schrödinger and Dirac, bound and continuum; FIELD-5 falls away. `radial.levels` cannot be its second method for heavy atoms (§5, 2): Numerov / Calogero instead |
| 7 (in time) | FIELD-20 | FIELD-20 keeps it (it adds Klein–Gordon); then 7 is only the radial part and joins step 2 or 9 |
| 4 (hyperfine, Zeeman, Stark) | FIELD-15 «on top» | 4 for any field strength; FIELD-15 only the QED shifts; line shapes shared with STAT-22 |
| 18 (lattice Monte Carlo) | STAT-6, 7 | STAT builds the sampler; 18 keeps ions, band magnetism, spin waves, real exchange constants |
| 19 (gap, Mattis–Bardeen, Josephson element) | STAT-18 | STAT-18 keeps them; 19 keeps Bogoliubov–de Gennes on lattices, other pairings, junctions computed |
| 20 | STAT-17 | the same step: drop one (STAT's shares its order-parameter solver) |
| 21 | STAT-16 (a), STAT-4 | the same: drop one; ideal gases in STAT-4 |
| 38 | STAT-28 | the same: drop one |
| 11 (Ewald), 14 (embedded atom) | STAT-10, STAT-9 | one Ewald module for `core.md` and `core.solid`; the metal potentials in STAT-9 |
| 2 (collision integrals) | STAT-12 | the quantum Ω^(l,s) here, the classical ones and Chapman–Enskog there |

If the other areas keep their versions, 7, 20, 21 and 38 leave this list: **34 steps, 21 A, 12 B, 1 C**, and FIELD-5 leaves theirs. Still to be settled with areas not yet written: LLG (33), X-ray diffraction (27), emission (17), Maxwell–Bloch (35).

## 4. What should not be built

* **Modules per textbook case** (Kronig–Penney, quantum well, dot, ring, Zeeman effect, Hall effect, deuteron, Ramsey): all are inputs of 1, 3, 11–13.
* **A quantum-chemistry or band-structure package for large systems**: no coupled clusters above FCI size, GW, Bethe–Salpeter, dynamical mean field, hybrid functionals in plane waves, all-electron augmented waves. Mature permissive or GPL codes exist; here they are comparisons.
* **Pseudopotential generation and PAW data sets**: GTH's printed analytic set covers the table; other libraries bring licences and unverified numbers.
* **Grid evolution of ≥ 3 particles in 3-D** or 2 without a separable centre of mass: nine or six axes; use 8, 10, 36.
* **A quantum-circuit simulator**: step 10 gives the states; gates are no physics of the engine.
* **Hierarchical equations of motion, neural-network wave functions and potentials, high-T_c theory, NRG for Kondo**: frontier; nothing in the course hangs on them.
* **Prediction of a bought part from first principles** (a 1N4007, an iron yoke): the doping, grain and impurity content are not known; the data-sheet models stay and are labelled.
* **Copies of NIST's reference tables** in `core.data*`: a few test values with citations only.
* **A second time stepper, FFT eigen-solver or circuit coupling**: extend `schrodinger_nd`, `circuits`, `backend`.

## 5. Faults and duplications met

1. `core/quantum/schrodinger_nd.py:1513-1515`: `eigenstates` silences LOBPCG's warnings and returns whatever it reached; only the third return value tells. Measured here: `maxiter=3` for the 2-D oscillator gives 1.55, 3.36, 4.48 instead of 1, 2, 2 with no refusal. It also gives no estimate of the grid's error. → refuse above `tol`, code `quantum.not_converged`.
2. `core/quantum/radial.py:59`: `levels` accepts any V and returns no error. Measured here (R = 30, N = 800, default extrapolation): 1s of −Z/r wrong by 0.5 % at Z = 10 and by **27 %** at Z = 80; 3s of hydrogen by 0.24 % (the box). A box scaled to one state repairs that state; an atom needs both scales at once. The `validity` text states the condition, nothing checks it. → QUANT-1 replaces it.
3. `core/quantum/scattering.py`: the name of the whole theory on 52 lines about a photon's dipole pattern. → rename in QUANT-2.
4. `core/quantum/schrodinger1d.py` repeats what `schrodinger_nd` does for one axis (stepper, energy, current, Gaussian, free Gaussian); the sinc-DVR matrix also stands in another form in `radial._kinetic`. Two free-Gaussian formulas and `FreeGaussians`. → keep `schrodinger1d` as a thin case.
5. `core/quantum/hydrogen.py:56` and `:96`: `schrodinger_level` and `level` differ only by how the reduced mass is given.
6. `core/quantum/schrodinger_nd.py` (docstring «A spin coupling b(r, t) … is not here»): deferred to R02, which is itself deferred, so no step owned it → QUANT-3.
7. Particle species in three places with their own masses: `core.quantum.particles`, `core.quantum.scene.species`, `core.md` species. → one table in `core.data_atoms`.
8. `visualizations/u32_double_slit/engine/experiment.py:208`: the GRW factor computed inline beside `collapse_baseline` (also STATUS V33 f).
9. `PLAN.md` P4 and B10 («first subsets»: a few chains, Kronig–Penney, 2-D Ising, the free electron gas) would tick «many-body and solid state» with cases, not solvers; P4 names no atoms, molecules, phonons, semiconductors, magnetism or superconductivity. → replace by this list.

## 6. The working definition of «complete»

It fits one particle. For matter it needs five changes.
1. **(a) «the law in `core`, without a small parameter, as a solver for a system of the user's own» cannot be met for many electrons**: the exact cost grows exponentially. Replace by: the law is solved exactly up to a stated size (here ~5 charges in space, ~10⁶–10⁷ many-body states), and above it a ladder of methods that can be improved step by step, each tested against the exact one at a size both reach. Density functional theory is an approximation and stays in `theories.approx`, however accurate its numerics.
2. **Two errors, not one.** Numerical error (cutoff, mesh, box) and model error (functional, relaxation time, pseudopotential) must be returned apart; for solids the second is a hundred times the first.
3. **«2-D and 3-D» is the wrong axis here.** The dimension that matters is that of the configuration space: number of particles × dimension.
4. **Add (f): the hand-over.** The area is complete only when its results — C(T), κ(T), α(T), C_ij, σ(T, B), ε(ω), M(T), work function, cross-sections — enter the heat, elasticity, field, optics, circuit and gas solvers as a material, computed or measured, with the source and the error attached. This needs one `Material` record common to all areas; nobody owns it yet.
5. **The measure.** Feynman and Landau do not contain density functional theory, drift–diffusion devices, the Landauer formula or quantum Monte Carlo; add a solid-state course (Kittel or Ashcroft & Mermin) and an electronic-structure one, or the plan will stop at 1980.
