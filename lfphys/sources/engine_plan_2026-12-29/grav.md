# Relativity, gravitation, astrophysics, cosmology: how complete the engine is (key `grav`, 2026-12-29)

Tree read: the working tree of 2026-12-29 (commit d6ef54d with the first electrostatics steps). Paths are relative to `lfphys/lfphys/` in it. *(run)*: computed today in the project's
container (1 CPU, tree unchanged). Every other number of the literature below is quoted from memory: the builder checks it
against the source before it becomes a test. Steps of other areas are cited by their ids (`MECH-n`, `FLUID-n`, `STAT-n`, `FIELD-n`,
from the files beside this one as they stood on 2026-12-29, 18:26); overlaps are settled in the table after the steps.

**In one paragraph.** What exists is deep and narrow. Special-relativistic kinematics is whole. A test body or a light ray around
one stationary black hole (Schwarzschild, Kerr, Kerr–Newman) is computed several times over to 1e-10 and better. Two point masses at
2PN, N Newtonian points and the homogeneous Universe are good. Everything with *matter* or with a *changing geometry* is absent:
no body has a size, a shape or an inside; there is no equation of state, no star, no tide, no accretion; Einstein's equations are
never solved, only three of their known solutions are used; the Universe has no perturbations, no recombination, no nuclei.
38 steps are proposed: 16 of tier A, 17 of tier B, 5 of tier C.

## 1. What the engine has

| Topic | Modules | Dimension, validity | Checked by | Depth |
|---|---|---|---|---|
| Lorentz group, velocities, aberration, Doppler, field transformation | `core.lorentz`; 2+1 double `core.relativity`; `core.causality` | 3+1, exact | matrices, closed forms, SL(2,C) | **whole** |
| Accelerated craft, gyroscopes, Thomas–Wigner, BMT | `core.spin_transport` | 3+1; thrust constant or turning, constant proper acceleration; uniform fields for BMT | two representations, Gauss–Bonnet | whole for programmes, partial for forces |
| Relativistic motion under a force | `core.em.charge_orbit` | one charge, *static* E, B given as callables | matrix exponential, invariants | partial (one force law) |
| Decays, collisions, thresholds | only `core.quantum.compton`, and E(p) in `core.quantum.particles` | photon on an electron at rest | – | **one case** |
| What a fast observer sees | `core.raytrace` | 3-D scene, bodies in uniform motion, flat space; CPU/GPU | Penrose's outline, snapshots | whole for uniform motion |
| Worldlines, signals | `core.worldlines`, `core.gravity.arrivals` | *2-D* (t, x, y); inertial pieces and circular orbits | brackets against closed forms | one bench (u31) |
| Two bodies, Newton | `theories.approx.newton` | conics; launch from a rotating *sphere* in 3-D; period of a circular equatorial orbit with J₂ | DOP853, universal Kepler equation | whole for point masses |
| N bodies, Newton | `core.gravity.nbody` | 3-D *points*; Hermite with symmetrised steps, Yoshida-4; mergers; tidal tensor at points; O(N²), CPU | Kepler, figure-8, Pythagorean problem; companion with another η | good to N ~ 300; **no other force can be added** |
| Gravity of the Earth | `core.mechanics.earth_frame` | WGS 84 normal gravity by latitude and height, Coriolis | closed form | one body |
| Orbits and light, non-rotating mass | `core.gravity.orbits`, `orbit_stream`, `schwarzschild`, `rays`, `arrivals` | equatorial plane, exterior; proper time on to r = 0; light between two static points, two images | elliptic integrals, quadrature, Arb | **whole** for a test body outside |
| Kerr | `kerr`, `kerr_geodesics`, `kerr_null`, `kerr_orbits`, `kerr_orbit_stream` | generic bound orbits, all null rays, exterior, a < M | closed form against Hamiltonian route; KerrGeoPy (1056 rows) | **whole** for a test body outside |
| Kerr–Newman | `kerr_newman` | many neutral bodies and photons, observers, sky of any observer | Mino-time route, Reissner–Nordström closed forms | whole for neutral bodies; charged ones refused |
| Image of a hole | `kerr_shadow` | thin equatorial disc, distant observer, power law J(r); GPU | critical curve, independent route | one source model |
| Two compact bodies | `pn_binary`, `theories.approx.peters_mathews` | 1PN + 2PN, 2.5PN + 3.5PN reaction; no spins, tides, 3PN; reaction unusable below 10.6–13 GM/c² (STATUS V34 a) | conserved quantities, PSR B1913+16 | partial |
| Gravitational waves | `gw_quadrupole` | leading quadrupole of *two bodies* (Q = μ x x) | flux over the sphere | one source |
| Small body into a hole | `theories.approx.inspiral` | Schwarzschild, q ≤ 0.1, leading fluxes (up to 6.4 % off, its ABOUT) | Peters, geodesic limit | one case |
| Homogeneous Universe | `core.cosmology.flrw`, `theories.models.dark_energy` | any curvature, exact massive neutrinos, dark energy as a user's component; every integral with an error bound; Planck 2018 | closed forms, mpmath, ODE route, Astropy (661 rows) | **whole** for the background |
| Alternatives | `ppn`, `scalar_tensor` (γ, β only), `johannsen_metric` (edge of the shadow), `kn_change_whatif` | – | published bounds | partial |
| Data | `core.data`, `core.constants` | Sun, Earth, Moon, Jupiter and its four moons, Mercury's a and e, PSR B1913+16, EHT, Planck 2018 parameters | sources named | **no table of the planets**, no stars, supernovae, BAO beyond Planck's column, spectra |

**Can a user put something of their own into it?**

| | own body, geometry, material | coupling with the neighbours | error estimate |
|---|---|---|---|
| `nbody` | masses and radii of points only | none: no hook for drag, thrust, J₂, light pressure, spin | yes: companion (`clone(eta=…)`), ledger |
| geodesics | hole's M, a, Q only; no other metric, no star's inside | none (charged body refused; no gas, no field) | yes: drift of constants, budgets |
| `pn_binary` | two masses | none | the size of the next order, stated |
| `gw_quadrupole` | no (relative orbit only) | none | order of v/c, stated |
| `flrw` | own dark energy; other components fixed | none | yes: bound of each integral |
| `kerr_shadow` | profile J(r) of a thin disc | none | yes, near the critical curve |

So accuracy and error reporting are strong and must be kept as the standard; openness and coupling are the weak side. Eight
integrators of nearly the same geodesic equation (section 5) are the price of having no general one.

## 2. Gaps

Searched in all `*.py` (case-insensitive) unless said otherwise. "0 hits" means no file of the engine.

### Tier A: cannot be computed at all

| # | Topic | Missing | Evidence | Why it matters |
|---|---|---|---|---|
| A1 | Relativistic mechanics | a body of any mass under any force, rockets with changing mass, elastic collisions, decays, thresholds, many-particle phase space (the last four: FIELD-2) | `rocket`, `four-momentum`, `invariant mass`, `Mandelstam`, `threshold energy`: 0 hits | LL II ch. 1–2; Feynman I-15 to 17. Base of the particle and nuclear areas |
| A2 | Bodies with size and shape as sources of gravity | field, potential, force and torque of any body; field inside a body | every source in `nbody` is a point; `multipole` only in electromagnetism and quantum mechanics; J₂ only in `newton.oblate_circular_period` | Cavendish, the Earth's field, moons, asteroids |
| A3 | Rotating bodies in orbit | precession of the equinoxes, nodal regression, locked and chaotic rotation, satellites with J₂, drag, light pressure, thrust | `NBody.__init__` (`nbody.py:316`) has no force argument; `rigid.py` is planar | LL I ch. 6; all practical celestial mechanics |
| A4 | Geometry of a given metric | Christoffel symbols, curvature, Einstein tensor, geodesics in a user's metric, horizon-crossing charts | `Christoffel`, `Ricci`, `Riemann tensor`, `Painlevé`: 0 hits | LL II ch. 10–11: the engine knows solutions, not the theory |
| A5 | Matter of stars | pressure of a gas with radiation, degenerate and relativistic electrons, neutron matter | `polytrop`, `neutron star`, `Saha`, `opacity`: 0 hits; Fermi–Dirac integrals only for decoupled neutrinos (`flrw.py:223`) and T = 0 metals | LL V ch. 11 |
| A6 | Bodies held together by their own gravity | stars, planets, white dwarfs, neutron stars, limiting mass, rotating figures, Roche lobes | `Emden`, `Chandrasekhar`, `polytrop`, `neutron star`: 0 hits; `Roche` and `Maclaurin` only in other senses (`cell.py`, `scene.py`) | LL V §106–109, LL II §100 |
| A7 | Tides | deformation, Love numbers, dissipation, recession of the Moon, heating of Io | `Love number`, `tidal deform`: 0 hits; only the tidal tensor at a point exists | Feynman I-7; planets and binaries |
| A8 | Einstein's equations as equations | collapse, formation of a horizon, any time-dependent geometry | `BSSN`, `collapse` (gravitational), `apparent horizon`: 0 hits | LL II §95, 103; the initial-value problem |
| A9 | Relativistic fluids | shocks and flow at v ~ c, flow on a curved background | `stress-energy`, `compressible Euler`: 0 hits; `core.fluids` is one incompressible 2-D solver | LL VI ch. 15 |
| A10 | Ionisation history | recombination, decoupling, optical depth, baryon temperature | `z_*` and `z_drag` "are inputs" (`flrw.py:93, 122`; STATUS V41 v) | base of every cosmological measurement |
| A11 | Growth of perturbations | linear theory of matter, photons, neutrinos and metric; transfer functions; the microwave background | `power spectrum` 0 hits in cosmology; STATUS V41 w "background only" | LL II §115; all modern cosmology |
| A12 | Shining stars | opacity, burning, convection, luminosity, main sequence | `opacity`, `pp chain`, `Eddington` (limit): 0 hits | standard astrophysics |

### Tier B: only in special cases

| # | Topic | Exists | Missing |
|---|---|---|---|
| B1 | Transport along a path | proper time | gyroscopes in a field (geodetic, Lense–Thirring), geodesic deviation, focusing of a bundle, light between any two worldlines in Kerr |
| B2 | Light from matter near a hole | thin disc | emission and absorption in a volume, moving sources, delays, sky maps (V35 a, b, d; V38 d) |
| B3 | Waves | quadrupole of two points | any source, octupole and current quadrupole, recoil, effect on a detector, travel through the expanding Universe |
| B4 | Relativistic N bodies | N = 2 | Einstein–Infeld–Hoffmann for N ≥ 3, spins |
| B5 | Binary close to merger | 2PN + 2.5/3.5PN | 3PN, spins, tides, amplitudes, resummation (V34 a, b) |
| B6 | Perturbed holes | none, but by the ladder A8 → B | ringing, tails, scattering, exact fluxes (`inspiral` is up to 6.4 % off) |
| B7 | Lensing | two images of a point mass, exact | any lens mass, caustics, magnification, delays |
| B8 | Accretion | `kerr.efficiency` | Bondi, wind, discs steady and in time, spectra |
| B9 | Many bodies | N ~ 300 on CPU | 10⁴–10⁷ bodies, periodic box, softened collisionless matter |
| B10 | Cosmic structure | none | matter under gravity in an expanding box, halos |
| B11 | Gas under its own gravity | none | Jeans instability, collapse, isothermal spheres (needs FLUID-7) |
| B12 | Stellar evolution, oscillations | none | after A12: time, mixing, modes |
| B13 | First minutes | T(a) only | neutron freeze-out, light nuclei |
| B14 | Other cosmologies | isotropic only | Kasner, Mixmaster, dust with a centre, inflation and its fluctuations (LL II §103, 116–119) |
| B15 | Close few-body encounters and long quiet systems | floor ~1e-7 (V38 a); no symplectic option in the world (V38 f) | regularisation, Wisdom–Holman, chaos indicators, Lagrange points |
| B16 | Data | see section 1 | planets' state vectors, gravity coefficients, distances of supernovae, BAO, CMB spectra, star data |
| B17 | Law sets | `laws` has one file, `light.py` | which gravity a world uses (Newton, PN, test body, full) is each world's own choice |

### Tier C

3-D numerical relativity (binary mergers); relaxation of star clusters by kinetic equations; quantum fields in curved space beyond
the greybody factor that GRAV-22 gives for nothing.

## 3. Steps, in the order I would build them

Rules common to all: SI at the interface, G = c = 1 inside; every result with an error (halved step or companion) and refusals
with codes; a coupling object rather than a private argument (force hook, `Eos`, `Metric`, density on a grid).

**Four general solvers carry the area.** (1) `Metric` + batch integrator (GRAV-4, 5) in place of eight geodesic codes. (2) One
hydrostatic solver with an `Eos` object (GRAV-6, 7) for planets, normal stars, white dwarfs and neutron stars. (3) One Poisson family:
closed forms and multipoles for a body (GRAV-2), FFT and tree for clouds (GRAV-27). (4) One Einstein–Boltzmann system (GRAV-11).
Two frames come from the fluids area: `core.pde` (FLUID-2) and `core.fluids.conservation` (FLUID-7).

### Relativistic mechanics and Newtonian gravity

**GRAV-1. Relativistic mechanics in 3+1** (A, 1). `core.relativistic_motion`; `core.worldlines` in 3-D.
d(γmv)/dt = F(t, x, v) + thrust, with dm/dt given (rocket with exhaust speed w, photon rocket), any number of bodies, fields that change in time (`core.em.charges`, plane waves, a grid): momentum u = γv as the variable, so v < c by construction; proper time, energy ledger, events. Worldlines in 3-D from any callable or run; `sphere_meeting` and signal exchange between any two of them; what each observer sees at a chosen proper time. Reactions, decays and phase space are FIELD-2: not repeated here.
Closed: hyperbolic motion, tanh((w/c) ln(m₀/m)), figure-8 in a plane wave, uniform E and B (`spin_transport.charge_motion`). Second: the same equations in proper time as four-vectors; Newton's limit against MECH-1.
Reuses `core.lorentz`; stands on the motion contract of MECH-1 (`load(t, state)`). `charge_orbit.trace` becomes a caller, the 2-D `worldlines` a special case. Risk: low. Without MECH-1 it takes `charge_orbit`'s own event search.

**GRAV-2. Gravity of a body of any shape** (A, 1). `core.gravity.body_field`: `MassBody` with `phi(X)`, `g(X)`, `tidal(X)`, `mass`, `inertia`, `moments(l)`.
φ = −G∫ρ dV/|x − x'|: homogeneous polyhedron of any closed mesh exactly (φ = −(Gρ/2) Σ_faces h_f ∫_f dS/r: the face integral is the uniformly charged triangle of `core.em.panels`), homogeneous ellipsoid by Carlson's integrals (R_D, R_J added to `core.elliptic`), layered sphere, harmonics C_lm, S_lm to any degree (Cunningham's recursion), ρ(x) of the user by radial shells × spherical harmonics; inside and outside. Force and torque between two bodies: volume or surface quadrature of one in the field of the other, multipole series beside it (MacCullagh in `theories.approx`).
Closed: shell theorem, cube, ellipsoid, thin rod and disc. Second: flux through a closed surface = −4πGM, ∇²φ = 4πGρ, reciprocity F_AB = −F_BA. Data: Earth, Moon, Mars, Jupiter coefficients of low degree (NGA, NASA PDS), PREM density. Needs `core.shapes` (MECH-6 = FLUID-1), panels. Risk: digits lost far from a polyhedron (switch to moments with a measured seam).

**GRAV-3. Bodies that turn, and any extra force** (A, 1). `NBody(forces=…)` and `core.gravity.celestial`.
Protocol `force(t, keys, x, v, m) → a` (jerk by finite differences along the step), third integrator `dop853` for dissipative forces, Hermite and Yoshida unchanged bit for bit without forces. Bodies with inertia tensors: quaternion and spin, torque of GRAV-2. Forces delivered: C_lm of a turning body, drag in an atmosphere, light pressure with shadow, thrust. Events: apsides, eclipses, nodes, impact on an ellipsoid.
Closed: Ω̇ = −(3/2) n J₂ (R/p)² cos i, ω̇ = (3/4) n J₂ (R/p)² (5cos²i − 1), libration period of a locked satellite; lunisolar precession (≈ 50″ a year), Mercury's 3:2. Second: averaged equations; `newton.launch` with forces off. Data: JPL state vectors of planets and moons at one epoch, GM (DE440), poles; the positions after 1–100 years as measurement. Needs GRAV-2, MECH-1 (the force contract), MECH-7 (the rigid body in space: its integrator is used, not a second one). Risk: Hermite with velocity forces loses time symmetry: measured and stated.

### Relativity as geometry

**GRAV-4. Any metric** (A, 1). `core.spacetime.metric` (`Metric`, `charts`), `core.spacetime.geodesics`.
User writes g_μν(x) (or 3+1: α, β, γ_ij); derivatives by second-order jets (MECH-2's `core.autodiff`), so Γ, Riemann, Ricci, Einstein tensor, Kretschmann scalar are exact to round-off; T_μν a metric would need and whether it is vacuum. Motion: H = ½g^μν(p − qA)_μ(p − qA)_ν, timelike, null, charged; the vectorised DOP853 of `kerr_newman.Geodesics` taken out into `core.numerics`; constraint and Killing constants reported. Charts: Kerr–Schild (Kerr–Newman through the horizon, a = M), Painlevé–Gullstrand, FLRW, de Sitter, Kasner, exact plane wave, weak field of an `NBody`, a star's inside (GRAV-7), tabulated numerical metrics.
Closed: Riemann symmetries, Bianchi identity, Kerr's Kretschmann scalar. Second: every existing closed form (`kerr_orbits`, `kerr_null`, `orbits`, `flrw`). `rays.trace_gr` stays live in u31; it makes `orbits.integrate_orbit/_radial`, `orbit_stream.geodesic_tau`, `kerr_geodesics.integrate` references for tests only; gives charged bodies in Kerr–Newman (V38 c) and the disc image of `johannsen_metric` (V35 d). Needs MECH-2 (or its jets built here first). Risk: speed (10–50 times slower than the special code: those stay for live use).

**GRAV-5. What is carried along a path** (B, 1). `core.spacetime.transport`, `core.spacetime.connect`.
Parallel and Fermi–Walker transport, spin with curvature coupling at the pole–dipole order; Jacobi fields from the variational equations; expansion, shear, angular-diameter distance of a bundle in any metric; all light rays between an event and a worldline (Newton with the Jacobi matrix, by winding number), delay and frequency shift. Batch of rays on GPU.
Closed: geodetic 3πM/r per orbit, Lense–Thirring; `flrw` distances from bundles; Etherington's relation. Second: `schwarzschild.connect`, `kerr_null.trace_back`. Data: Gravity Probe B. Replaces `gravity.arrivals` for GR (kept as check). Needs GRAV-4. Risk: missed images near the photon shell: counted by winding number, refused beyond n.

### Matter and stars

**GRAV-6. Equation of state of stellar matter** (A, 1). `core.matter.stellar_eos` (`Eos`: p, e, s, c_s, Γ₁, ∇_ad from (ρ, T, composition), or cold p(ρ)), `theories.models.neutron_matter`.
Electrons and positrons at any degeneracy and speed with charge neutrality, ions, radiation, ionisation; Coulomb corrections and pressure ionisation as fitted models; cold matter with β-equilibrium, free neutron gas. Table of the Helmholtz function with quintic interpolation, thermodynamic identities kept; polytropes and piecewise polytropes; causality c_s ≤ c refused otherwise.
Closed: ideal, degenerate and relativistic limits, Sommerfeld expansion. Second: direct quadrature against the table; Maxwell relations. Data: piecewise-polytropic fits of nuclear equations of state (Read et al. 2009), crust table. Needs STAT-4 (Fermi integrals), STAT-1 (jets), STAT-5 (ionisation). Risk: partial ionisation at high density is a model: declared.

**GRAV-7. A star in equilibrium, Newton and Einstein** (A, 1). `core.gravity.stars`.
dP/dr = −(ε + P)(m + 4πr³P)/(r(r − 2m)), dm/dr = 4πr²ε with any cold or isentropic `Eos`, density jumps, several layers (a planet too); Newton by a switch. Sequences M(R), limiting mass, stability by turning points; baryon mass, redshift, slow rotation (moment of inertia, frame dragging inside), tidal deformability Λ. Hands its metric to GRAV-4: rays and orbits through and near a star.
Closed: Lane–Emden n = 0, 1, 5 (ξ₁ = 3.65375 and 6.89685 at n = 1.5 and 3 *(run)*), constant density, Buchdahl 4/9. Second: relaxation on a grid against shooting. Numbers: limiting mass 5.825 M☉/μ_e² *(run)*, free neutrons 0.7102 M☉ at 9.16 km *(run)*; measured pulsar masses, NICER radii. Needs GRAV-6. Risk: small.

**GRAV-8. Rotating figures and Roche lobes** (A, 1). `core.gravity.figures`.
Barotrope with a rotation law j(ϖ): enthalpy equation and Poisson's equation iterated (self-consistent field) on (r, θ), harmonics to l = 32; slowly rotating layered bodies by Clairaut's equation; Roche potential, L₁–L₅, lobe volumes, limits for rigid and fluid satellites.
Closed: Maclaurin (largest Ω²/πGρ = 0.449331 at e = 0.92996 *(run)*), Jacobi branch at e = 0.81267, 0.374230 *(run)*; Clairaut against the field. Second: virial theorem, GRAV-2's ellipsoid. Data: flattening and J₂ of Earth, Jupiter, Saturn. Needs GRAV-2, 6, 7. Risk: convergence near break-up. Relativistic rotating stars left out.

**GRAV-9. Tides** (A, 1). `core.gravity.tides`.
Layered self-gravitating body, elastic, viscoelastic (Maxwell, Andrade) or fluid: the six radial equations for each degree l → k_l, h_l, l_l complex; tide raised by any orbit (Kaula's sum), dissipated power, torque; evolution of orbit and spin averaged and as a force in GRAV-3 (constant lag); equilibrium ocean tide.
Closed: homogeneous incompressible sphere k₂ = (3/2)/(1 + 19μ/(2ρgR)); n = 1 polytrope k₂ = 15/π² − 1 *(run: half of it 0.259909)*. Second: matrix propagator against ODE; averaged against direct; energy balance orbit + spin + heat. Data: PREM, Earth's k₂, the Moon's recession (38 mm a year), Io's heat flow. Needs GRAV-2, 3, 7; moduli from MECH-11; MECH-13 checks a small elastic sphere without gravity. Risk: numerical stiffness of fluid cores.

### The Universe

**GRAV-10. Recombination and decoupling** (A, 1). `core.cosmology.recombination`; fit factors in `theories.models`.
Saha, then Peebles' three-level atom for H, the like for He; matter temperature with Compton coupling; optical depth, visibility, z_*, z_drag, damping length; reionisation as a declared model. Closes "z_* is an input" in `flrw`.
Prototype *(run)*: hydrogen only, on the engine's `planck2018()`, 0.8 s, z_* = 1090.5 (Planck 2018: 1089.9). Closed: Saha limit, freeze-out scaling. Second: a multilevel atom with levels summed to n ~ 100, rates from `core.quantum.hydrogen` (slow, for a test). Data: 2s–1s rate, case-B fit, Planck's derived rows. Needs `flrw`. Risk: 0.1 % of z_* depends on corrections kept as a fit.

**GRAV-11. Linear perturbations of the Universe** (A, 1, heavy). `core.cosmology.perturbations`.
Linearised Einstein equations with cold matter, baryons, photons (intensity and polarisation hierarchies), massless and massive neutrinos (momentum bins), dark energy as a fluid; scalar modes, adiabatic and isocurvature starts, flat space first. Implicit stiff integration, all wavenumbers in one batch. Output: transfer functions, P(k), σ₈, growth.
Closed: δ ∝ a and constant Φ in Einstein–de Sitter, Φ = 3(sin x − x cos x)/x³ in radiation, 9/10 drop, growth integral with Λ. Second: synchronous against conformal-Newtonian gauge; the unused Einstein equation as residual. `theories.approx`: Eisenstein–Hu, Mészáros. Outside: CLASS or CAMB in `tests/external` (licences checked first). Needs GRAV-10. LL II §115. Risk: the hardest single step of tier A for bookkeeping; estimated minutes on 8 threads.

**GRAV-12. The microwave background and the data** (A, 1). `core.cosmology.cmb`, `core.data_cosmology`.
C_ℓ (TT, TE, EE, BB from tensors, lensing potential) by line-of-sight integration, spherical Bessel functions for any curvature, lensed spectra by the correlation function; matter spectrum at any z; distances against supernovae and BAO with covariance; Gaussian likelihood and least squares through `tools.stats`.
Closed: Sachs–Wolfe plateau, tensor low-ℓ limit. Second: full hierarchy to today at low ℓ. Data: Planck 2018 binned spectra (ESA archive), DESI DR2 BAO, Pantheon+ (licences to check). Needs GRAV-11. Risk: files of tens of MB: fetched, not stored in git.

### Einstein's equations in motion

**GRAV-13. Spherical collapse of a field** (A, 1). `core.gravity.spherical`.
Einstein equations in spherical symmetry with a scalar field: polar–areal (constraints solved at each step) and horizon-penetrating (3+1 with 1 + log slicing) forms, fourth order, nested grids; mass, constraints, apparent horizon, areal radius reported.
Closed: Schwarzschild in both charts, Birkhoff, linear waves. Second: the two formulations. Numbers: critical exponent ≈ 0.374, echo period ≈ 3.44. Output is a `Metric` for GRAV-4 (rays in a collapsing geometry). Needs GRAV-4. Risk: critical runs need refinement to 1e-6; the exponent to 1–2 % is enough.

**GRAV-14. Relativistic gas** (A, 1). `core.fluids.relativistic`, a flux function of FLUID-7; it takes in FLUID-38.
∇_μT^μν = 0, ∇_μ(ρu^μ) = 0 in flat space 1-D to 3-D and on any fixed `Metric` in 3+1 form; recovery of primitive variables by a bracketed root for any `Eos`; tracers.
Closed: exact relativistic Riemann problem, Bjorken flow, Michel's accretion, blast wave of Blandford and McKee, sound c/√3. Second: the exact solver in 1-D; Newtonian limit against FLUID-7. Needs FLUID-7, GRAV-4; GRAV-6 for real matter. Risk: atmosphere (vacuum) treatment: a floor with its lost mass reported. FLUID-38 stands in tier C there; I rate it A (LL VI ch. 15): build once, here.

**GRAV-15. Collapse of a star** (A, 1). `core.gravity.collapse` = 13 + 14.
Fluid star with its own spherical geometry: oscillation, migration, collapse to a hole, bounce with a stiff `Eos`; dust in closed form (`oppenheimer_snyder`, Lemaître–Tolman–Bondi with any profile).
Closed: Oppenheimer–Snyder, static star of GRAV-7. Second: radial-mode frequency by linear theory (GRAV-33 or its radial part here); baryon number and mass. Needs 7, 13, 14. Risk: surface of the star; convergence order 1–2 at shocks.

### Shining stars

**GRAV-16. Opacity, burning, convection** (A, 1). `core.astro.opacity`, `core.astro.burning`, `theories.models.convection`.
Thomson and Klein–Nishina scattering, free–free and bound–free with Gaunt factors, H⁻, conduction; Rosseland and Planck means; reader for the Opacity Project's tables. Burning: pp and CNO rates from FIELD-19 in the network of FIELD-3; here 3α, neutrino losses, energy per gram as a function of (ρ, T, composition). Schwarzschild and Ledoux criteria (law), mixing length (model).
Closed: 0.02(1 + X) m²/kg, 26.7 MeV per helium nucleus, power laws of the rates near 15 MK. Second: Rosseland mean by two quadratures; own opacity against tables (difference shown, 10–30 % expected). Data: solar abundances. Needs GRAV-6, FIELD-3, FIELD-19; STAT-22 for the transfer beyond diffusion. Risk: licences of opacity tables; own formulas remain the free fallback.

**GRAV-17. A burning star** (A, 1). `core.astro.stellar_structure`.
Four equations (radius, pressure, luminosity, temperature) in mass coordinate, Henyey relaxation with adaptive mesh, grey atmosphere; main sequence 0.1–100 M☉; planets and brown dwarfs with internal heat.
Closed: n = 3 with constant β, homology slopes. Second: shooting to a fitting point; GRAV-7 without burning; virial theorem. Data: masses, radii, luminosities of eclipsing binaries; the Sun. Needs 7, 16. Risk: convergence of cool stars with deep convection.

**GRAV-18. A star in time** (B, 1). `core.astro.evolution`. Implicit steps with changing composition, convective mixing, gravitational energy, diffusion; main sequence to helium ignition; cooling white dwarf. Checks: calibrated Sun at 4.57 Gyr (base of convection ≈ 0.713 R, sound speed from helioseismology, neutrino fluxes), Mestel's cooling law, energy ledger; second: halved steps and mesh, published benchmark tracks. Needs 17. Risk: helium flash: stopped before it, refused after.

### Waves, compact binaries, holes

**GRAV-19. Waves of any source, and detectors** (B, 1). `core.gravity.waves`. Mass quadrupole and octupole, current quadrupole of an `NBody`, a `MassBody`, a fluid on a grid; energy, angular momentum, momentum (recoil); turning triaxial body, hyperbolic encounter; linearised field of a given T_μν by retarded potentials; motion of free masses in a wave, antenna patterns, phase of an interferometer; travel in `flrw`. Checks: `gw_quadrupole` (becomes its two-body case), Peters–Mathews, flux over the sphere against the source formula; moments by time derivatives against stress formulas. Data: design noise curves. Needs 2; 3 and 4 help. Risk: noisy third derivatives: stress form used.

**GRAV-20. N bodies at the first post-Newtonian order** (B, 1). `core.gravity.nbody_pn`. Einstein–Infeld–Hoffmann equations, geodetic and Lense–Thirring precession of spins, light time and Shapiro delay between bodies; parameters β, γ in `theories.alternatives`. Checks: N = 2 against `pn_binary` with order 1, conserved energy, momentum, centre of mass; Mercury with all planets (≈ 532″ + 42.98″ a century); test body against geodesics. LL II §106. Needs 3. Risk: 1e-10 effects over a century need compensated sums.

**GRAV-21. The binary up to merger** (B, 1). `pn_binary` + 3PN, spin–orbit, spin–spin, tides (Λ), dissipation to relative 2PN; amplitudes to 2PN; `theories.approx.eob`: resummed Hamiltonian, inspiral–plunge–ringing. Checks: test-mass limit against `kerr_orbits`, second transcription, `pn_flux_ratio`; numerical-relativity waveforms (SXS catalogue) in `tests/external`. Closes V34 a, b. Needs 7 (Λ), 22 (ringing). Risk: hundreds of coefficients: two transcriptions compared by machine.

**GRAV-22. Ringing and scattering of a hole** (B, 1). `core.gravity.perturbations`. Wave equations with Regge–Wheeler and Zerilli potentials in time (characteristic grid) for s = 0, 1, 2, a falling particle as source; frequencies by Leaver's continued fraction for Schwarzschild and Kerr; phase shifts, absorption, greybody factors. Checks: Mω = 0.373672 − 0.088962i for l = 2 *(run, 25 lines)*; time run against frequency; tails t^−(2l+3); geometric cross-section 27πM². Needs 4 as check only. Risk: high overtones.

**GRAV-23. Exact fluxes and inspirals in Kerr** (B, 1). `core.gravity.teukolsky`; `inspiral` takes its fluxes. Spin-weighted spheroidal functions, radial equation, energy and angular momentum to infinity and into the hole for any `kerr_orbits` orbit; tables; adiabatic inspiral in Kerr. Checks: `pn_flux_ratio` at large p; balance of Carter's constant; two radial methods. Replaces the leading-order `inspiral.flux`, keeps it in `approx`. Needs 22. Risk: hours of CPU for tables of eccentric inclined orbits.

**GRAV-24. Light from matter in curved space** (B, 1). `core.spacetime.radiative`. d(I/ν³)/dλ = j/ν² − ναI/ν³ along rays of GRAV-5 through a moving emitter given as callables or a grid; camera anywhere; time-dependent sources with true delays; lensed sky. Checks: `kerr_shadow` with a thin disc, Liouville's theorem, uniform slab, `core.raytrace` in flat space. Closes V35 a, b, V38 d. Needs 5, STAT-22. GPU. Risk: 11 GB for tabulated sources.

**GRAV-25. Lenses of any mass** (B, 1). `theories.approx.lensing`. Deflection by a projected mass map (point, isothermal, elliptical, NFW, FFT of a grid, stars), several planes; images, magnification, caustics, delays, light curves. Checks: point lens (u² + 2)/(u√(u² + 4)), isothermal sphere; inverse ray shooting against image finding; measured difference from exact rays (GRAV-5). Data: one microlensing event. Needs `flrw`; 5 for the difference. Risk: none large.

**GRAV-26. Accretion** (B, 1). `core.gravity.accretion` (Bondi, Parker's wind, Michel, cooling), `theories.approx.thin_disc`. Transonic flow for any `Eos`; discs of Shakura–Sunyaev and Novikov–Thorne; ∂Σ/∂t by viscosity, spectrum through GRAV-24, Eddington limit. Checks: rate factor 1.12, 0.625, 0.25 for γ = 1, 1.4, 5/3; Pringle's ring in closed form; efficiency = `kerr.efficiency`; GRAV-14's flow. Needs 6, 14 for the check. Risk: α is a parameter, not a law: `approx`/`models`.

### Many bodies

**GRAV-27. Fast self-gravity** (B, 1). `core.gravity.selfgravity`, kernel `gravity.nbody`. Poisson by FFT for isolated and periodic boxes, particle–mesh with short-range pairs, direct sum on GPU, tree with quadrupoles on CPU; individual block steps, declared softening; one interface `field(x, m) → φ, g`. Checks: direct sum against tree and mesh (error against opening angle), Ewald sum, Plummer sphere in equilibrium, two-body relaxation time. Lifts `NBody` from N ~ 300 to 10⁵–10⁷ (estimate: 10¹⁰ pairs a second or more on the 2080 Ti in fp32). Needs nothing. Risk: fp64 slow on this card: pair differences in fp64, sums in fp32, error measured.

**GRAV-28. Cosmic structure** (B, 1). `core.cosmology.nbody`. Collisionless matter in a comoving box on `flrw`; start by second-order Lagrangian theory from GRAV-11; spectrum, halos by friends-of-friends, profiles; Press–Schechter and Sheth–Tormen in `approx`. Checks: Zel'dovich's pancake exactly to crossing, linear growth, self-similar scale-free runs. Needs 11, 27. Compute: hours on GPU 0 for 256³ (thermal limit of the host). Risk: resolution effects reported by two box sizes.

**GRAV-29. Gas under its own gravity** (B, 1). `core.fluids.selfgravitating`. FLUID-7 (later FLUID-17) + GRAV-27 with energy conserved in the source term, cooling as a callable. Checks: ω² = c_s²k² − 4πGρ, Bonnor–Ebert sphere, isothermal self-similar collapse, Evrard's sphere, a star of GRAV-7 stays at rest. Feeds waves (19). Needs FLUID-7, 27. Risk: resolution of the Jeans length: refused below 4 cells.

### Remaining depth

**GRAV-30. Light nuclei of the first minutes** (B, 1). `core.cosmology.nucleosynthesis`. Weak rates n ↔ p with finite masses, normalised to the neutron's lifetime; e± annihilation; stiff network of 9 nuclei. Checks: equilibrium at high T, freeze-out estimate, Y_p ≈ 0.247, D/H ≈ 2.5·10⁻⁵ at Planck's baryon density with the spread of the rates. Data: published rate fits (licence to check), measured D/H and Y_p. Needs `flrw`, FIELD-3, FIELD-19 (rates). FIELD-19 names nucleosynthesis too: build it once, here. Risk: D/H moves by per cents with the rates: shown as a band.

**GRAV-31. Other universes, inflation** (B, 1). `core.cosmology.homogeneous` (Bianchi I and IX with matter), Lemaître–Tolman–Bondi from 15, `core.cosmology.inflation` (a scalar field in the user's V(φ), fluctuations by the Mukhanov–Sasaki equation; potentials in `models`). Checks: Kasner exponents, the map u → u − 1 of the oscillating approach, slow-roll formulas, exact power-law inflation. LL II §116–119. Needs 4. Risk: none large.

**GRAV-32. Few bodies for long and close** (B, 1). `core.gravity.fewbody`. Algorithmic regularisation of chains, Wisdom–Holman splitting, chaos indicators by MECH-4, restricted three-body problem with L₁–L₅, periodic orbits, transfer between two points (Lambert). Checks: head-on Kepler collision passed, Pythagorean problem converged, stability limit μ = 0.03852, energy over 10⁸ steps. Closes V38 a, f. Needs 3. Risk: none large.

**GRAV-33. Oscillations of stars and planets** (B, 1). `core.astro.oscillations`. Linear adiabatic radial and non-radial modes, with and without the perturbed potential, first-order rotational splitting; relativistic radial modes. Checks: homogeneous sphere, tabulated polytropes, period–density law, variational integral, GRAV-15's ringing star. Data: solar p-modes, Earth's free oscillations if elasticity is taken from 9. Needs 7, 17. Risk: high-order g-modes need fine meshes.

### Tier C

**GRAV-34. Initial data in 3-D** (C, 1). `core.gravity.initial_data`: constraints by conformal decomposition, punctures with momentum and spin, waves; horizon finder; ADM mass. Closed: Brill–Lindquist. Needs FLUID-2 or a spectral solver.
**GRAV-35. Einstein's equations in 3-D** (C, 3 steps, days on GPU 0). `core.gravity.evolution3d`: BSSN with moving punctures, fourth to sixth order, fixed nested boxes, wave extraction. Checks: gauge and linear waves, single puncture, head-on collision (radiated ≈ 0.05 % of M), GRAV-13 in symmetry. Memory (estimate): about 770 B a point, so ~240³ points in all in fp64: a head-on collision fits, a precise inspiral does not.
**GRAV-36. Star clusters by kinetics** (C, 1). `core.gravity.stellar_dynamics`: distribution functions, Jeans equations, relaxation by an orbit-averaged Fokker–Planck equation. Check: GRAV-27 runs. Needs 27; shares FLUID-15's Vlasov solver.

**Shared with other areas: count once.**

| What | Owner | What I drop or take |
|---|---|---|
| shapes and meshes of bodies | MECH-6 = FLUID-1 | GRAV-2 takes them |
| forces, events, variable mass; rigid body in space; jets; Lyapunov exponents | MECH-1, 7, 2, 4 | GRAV-1, 3, 4, 32 stand on them |
| reactions, decays, phase space | FIELD-2 | dropped from GRAV-1 |
| network of nuclei; pp and CNO rates | FIELD-3, FIELD-19 | used by GRAV-16, 30; nucleosynthesis itself is GRAV-30, taken out of FIELD-19 |
| ideal quantum gases, ionisation equilibrium | STAT-4, STAT-5 | used by GRAV-6, 10 |
| transfer of radiation in a medium | STAT-22 | used by GRAV-16, 24 |
| gas dynamics; relativistic gas | FLUID-7; GRAV-14 | GRAV-14 takes in FLUID-38 |
| Poisson's equation with bodies on a grid | FLUID-2 | GRAV-27 adds the open and the periodic box and the tree |

**Order and parallelism.** 10, 22 and 27 need nothing but what exists; 1, 2, 4 want one small step of the mechanics area each (MECH-1, 6, 2). Chains: 2 → 3 → 20, 32; 4 → 5 → 24; 6 → 7 → 8, 9; 7 → 16 → 17 → 18; 10 → 11 → 12, 28; 4 → 13 → 15. From outside: STAT-4 and STAT-5 before 6, FLUID-7 before 14 and 29, STAT-22 before 24, FIELD-3 and FIELD-19 before 16 and 30. If only a third can be built, the order of value is 2, 3, 4, 6, 7, 1, 10, 11, 13, 9, 5, 27.

**Size.** Tier A 16 steps, B 17, C 5: 38. Days of computing: 35. Hours: 23, 28, first use of 12. Data not free without checking: opacity tables, nuclear rate tables, supernova set.

## 4. What should not be built

* More special streams of the kind of `kerr_orbit_stream` or a "Kerr `InspiralStream`": GRAV-4, 5 and 23 give them. No new closed-form module for one bench.
* A merger of neutron stars or a magnetised disc around a hole in 3-D: months of supercomputer time elsewhere. The engine offers the pieces and says so.
* Supernova explosions, helium flash, three-dimensional convection in stars.
* An ephemeris that competes with DE440: the engine is checked against it.
* Equations of state from nuclear forces, opacities from atomic structure for all elements: tables and stated models.
* Full Planck likelihood, Monte-Carlo parameter chains, galaxy formation with gas and feedback.
* A collection of modified gravities. One slot is enough: a user's metric (GRAV-4), β and γ (GRAV-20), a potential.
* Quantum gravity, strings; Hawking radiation beyond the greybody factor and the temperature.

## 5. Faults and duplications met

1. **Eight integrators of one equation**: `core/gravity/rays.py:183` (RK4), `orbits.py:188` and `:219`, `orbit_stream.py:103` and `:571`, `kerr_geodesics.py:133`, `kerr_newman.py:383` with `:822`, `kerr_orbit_stream.py:218`. Four serve worlds (`trace_gr`, `OrbitStream`, `kerr_newman.Geodesics`, `KerrOrbitStream`), the rest are second methods: say so in their docstrings, and take the vectorised DOP853 out of `kerr_newman.py:636`.
2. **Same closed forms twice or three times**: horizons `kerr.py:47`, `kerr_newman.py:136`; ISCO `kerr.py:69`, `kerr_newman.py:222`, `johannsen_metric.py:239`; photon orbit `kerr.py:58`, `kerr_newman.py:193`; aberration `relativity.py:107`, `lorentz.py:267`, `rays.py:174` (three signatures). `core.relativity` is by its own word a special case of `core.lorentz`.
3. **A passport that contradicts its code**: `core/relativity.py:25` says "flat spacetime; gravity is in lfphys.core.gravity", and `:71` `metric_clock_rate` is Schwarzschild's.
4. **References to what is not there**: `schwarzschild.py:3` names `light.py` (now `rays.py`); `:274` names `checks.darwin_deflection`, which lives in a *world* (`visualizations/u31_light_travel/engine/checks.py:25`), so the closed form (Darwin) is not in the engine.
5. **A better result than stated**: `rays.py` promises "drawing accuracy" and gives no error of its integration (LAYERS §1 (b) asks for one). *(run)*: swept angle from the turning point to 1000 r_tp against the quadrature: 7e-10 rad at b/b_c = 1.0001, below 1.2e-11 from 1.01 up.
6. **No limit on N in `NBody`**: `nbody.py:158` builds (N, N, 3) arrays: 0.19 GB at N = 2000, 4.8 GB for two of them at 10⁴, without a refusal or chunks (one force with jerk: 0.012 s at N = 300, 0.15 s at 1000, 0.47 s at 2000 on one CPU, *(run)*).
7. **Layer logic**: Newton for two bodies is in `theories.approx`, for N in `core` (LAYERS §1 explains it); the leading quadrupole formula and a truncated PN series are in `core` as "law". Once GRAV-19 to 21 exist, the leading forms belong beside them in `approx`.
8. **2-D by history**: `worldlines`, `arrivals`, `rays`, `newton.integrate_body` (`newton.py:237`) take (x, y) only; the physics is the same in 3-D.
9. **`core/gravity/__init__.py`** describes the package as "Schwarzschild, Kerr and their geodesics"; it now holds N bodies, PN and waves.

## 6. The working definition of "complete"

It fits in spirit; five corrections for this area.

1. **"Without a small parameter" cannot be met here except by numerical relativity.** For two comparable masses in a strong field nothing else exists. Better: *the most complete form that can be computed, its small parameter named, its size given at run time, and its difference from the next form measured*. That is what `pn_binary` already does.
2. **The measure is too old for half of the area.** Landau and Lifshitz hold no recombination, no spectrum of the microwave background, no nuclei of the first minutes, no opacity, no lensing map, no ringing of holes. By their volumes alone GRAV-10, 12, 16, 17 are not tier A. I rate them A by the area as it was given to me; the measure should name one graduate text per subject (general relativity, cosmology, stellar structure, galactic dynamics).
3. **Add coupling as (f)** (the statistics area asks for the same): a body, a material, a field must pass from one solver to the next through one object. By (a)–(e) today's gravity could be called complete for test bodies and still not let a satellite feel the air.
4. **"A closed form and a second method check it"** is impossible for stellar evolution or structure formation. Allow: convergence of the stated order, conserved quantities, limiting cases in closed form, and one published benchmark with its scatter.
5. **Say what error estimate means**: a number returned with the result, obtained by a companion or a bound, not a sentence in a docstring.
