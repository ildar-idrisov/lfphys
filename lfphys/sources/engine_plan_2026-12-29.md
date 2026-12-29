# Synthesis: what the engine lacks, and the order in which to build it (2026-12-29)

Critic's and synthesiser's file over `mech`, `fluid`, `stat`, `em`, `opt`, `quant`, `field`, `grav` `.md` of this folder. The step numbers are theirs; where two files plan the same work, one number stays and the others stand in square brackets behind it.
The tree judged is the working tree of 2026-12-29. «My run» marks what I checked by running it (scripts the audit's own scripts, one CPU, the project's container); «searched» means a word search over all modules; the rest is the audits' word.

## 1. In short

- The audits are right in the main: the engine is a set of accurate solvers for chosen set-ups. Volumes VII, IX and X of Landau and Lifshitz have almost no law in it, volumes V and VI one narrow solver each. The largest holes: heat conduction, elasticity, general flow and gas dynamics, thermodynamic potentials, atoms beyond hydrogen, solids, nuclei, field theory.
- 325 steps in the eight files become **302**: about 39 fall away as duplicates, 10 are new (work nobody claimed), 6 are added because I count six steps as double.
- **Main part, 183 steps in 30 batches (E01 to E30):** every tier-A hole (157 steps), the shared base (19), and 7 tier-B steps that belong beside them. **Depth, 70 steps in 11 batches (E31 to E41).** By need: 32 further tier-B steps. Last list: 17 of tier C.
- Two lanes run side by side: I (bodies, flow, fields, light, gravity) and II (quantum, nuclei, statistics). In every pair E02/E03, E04/E05 … E28/E29 the two batches do not need each other. `engine_plan_2026-12-29/plan_table.py` holds the table of steps and checks that every number of the eight files is used once and every dependency points backwards.
- Four things carry the rest and exist only in pieces: one **body**, one **material**, one **mesh with finite elements**, one way for solvers to **pass loads**. 136 of the 302 steps stand, directly or through others, on the first.
- Seven claims of absence are too strong; two of them change a tier (§3).
- Nine places give a wrong number or a raw crash today (§8). They are step REP, the first of all.

**Clock time.** By the brief's measured 2 to 5 hours per step: with four steps side by side the main part is about 183 / 4 × (2 to 5) h = **90 to 230 hours**, both parts with batches 130 to 320, everything 150 to 380. If each batch waits for the one before it in its lane, lane I alone is 44 steps one after another (88 to 220 h), so more than four or five builders at once gain little. The 2 to 5 hours were measured on steps with a clear neighbour in the tree; the first contracts (E01, E04) may take longer, and lattice runs of hours on GPU 0 come on top.

## 2. What «complete» should mean

The brief's definition (a) to (e) stands, with seven changes on which the audits agree or which their contradictions force:

1. **A ladder instead of «no small parameter».** A 5 cm lens in Maxwell's equations needs 2·10¹⁹ cells, the states of many electrons outgrow any memory. The law is solved exactly up to a stated size; above it stand the standard reductions, each with its difference from the law measured at a size both reach.
2. **Law, material law and data are three things.** A balance or field equation is `core`; Hooke, Ohm, a potential, friction are `theories`; numbers are data with source and band.
3. **(f) Composition.** A solver takes the engine's common body and material, takes and returns loads in SI (W/m³, N/m³, A/m², fields at r and t), and can be stepped with a neighbour.
4. **(g) The error is in the result**, not in the docstring, split into numerical, statistical and model error. Of about 166 modules, 12 return one today.
5. **The second method** may also be an exactly solvable member of the family, a set of invariants, or a published measured benchmark, where no closed form exists (turbulence, plasticity, many electrons).
6. **Range and cost are stated.** What does not fit this host (16 threads, 62 GB, one 11 GB card with a thermal limit) is refused with the count, not started.
7. **A fixed measure.** Landau and Lifshitz and Feynman hold no fibre modes, coherence, lasers, density functional theory, devices, transport codes, stars. Add one book each: Born and Wolf; Saleh and Teich; Mandel and Wolf; Ashcroft and Mermin; a nuclear, a radiation-transport, a stellar and a cosmology text. The plan below is measured against that list; anything outside it is C.

## 3. The audits checked

I searched the tree again for every tier-A gap of the eight files. Except for the points below, each absence is confirmed: the words are missing, or stand only in another sense.

| claim | what I found |
|---|---|
| `quant.md` G8, «crystals, Bloch states, bands: nothing» (A) | `schrodinger_nd.eigenstates` with a constant vector potential on one cell gives Bloch energies of the cosine lattice (V = 5 E_r) equal to Hill's determinant to 8 digits: 1.81877404 at k = 0, 1.93729296 at a quarter, 2.08298529 at the zone edge (my run). Absent are the crystal, k-meshes, Ewald, density of states, non-local terms. B by the letter; it stays early as a base. The «wavevector offset in `Grid`» that QUANT-11 wants is not needed. |
| `quant.md` G4, «identical and interacting particles» (A) | two particles as one wave on a grid work today: Moshinsky's oscillators 1.61803399, 2.61803399, 3.61803399, 3.85410197 with exchange parity +, +, +, − ; two particles in the plane on four axes 3.2360676 against 1 + √5 (my runs). QUANT-6 becomes B: masses per axis, symmetriser, reduced density, detectors. |
| `mech.md` G1, «springs, chains, bound motion» cannot be computed | springs and chains can: `core.md.system` with `HarmonicBond`, no pair force, gravity and a fixed anchor keeps a hanging chain at rest exactly and gives its first mode right to 2e-7 (my run). Absent: the user's own force law, forces of velocity and time, constraints, changing mass, events, an integrator with an error. MECH-1 stays A. |
| `mech.md` G12, sound absent altogether | in a fluid, 2-D sound is the same equation as 2-D light: `core.optics.cylinder` (TE, perfect conductor) equals the sound-hard cylinder to 1e-15, and `fdtd.Medium` with ε and µ as density and compressibility gives the acoustic reflection (my runs). Absent: names, units, substances, 3-D, solids. The first half of MECH-15 shrinks to an adapter and data. |
| `em.md` A1, induced currents only in special cases | at wave frequencies `fdtd.Medium(sigma=…)` already computes currents in any body with their own field. What is absent is the quasi-static regime (50 Hz to MHz in centimetre bodies). |
| `stat.md` G9, emissivity absent | the directional spectral emissivity of any plane stack is `interfaces.stack`'s absorptance (Kirchhoff). Absent: the integral over angles and wavelengths, other shapes, exchange between bodies. |
| `mech.md` and `field.md` call `core.em.charge_orbit` whole | its own validity says static fields, no radiation. `em.md`'s «partial» is right. |
| `grav.md` A1, motion «under any force» absent | `charge_orbit` integrates relativistic motion in any static field of force. Absent: time, velocity, thrust, changing mass, several bodies. |
| `stat.md` STAT-13: «body shapes from `core.geometry`» | that module holds only planes, grids and slices. Bodies come from SHP-1. |
| `opt.md` §4 advises against a finite-element Maxwell solver, `em.md` EM-18 plans edge elements | both right in their range: edge elements for quasi-static fields and closed cavities, FDTD and surface equations for waves. EM-18 stays, without a driven full-wave mode. |
| Names and owners | `core.shapes` in three files, `core.bodies` in one: `core.shapes`. Three areas claim superconductors, two micromagnetics, three Casimir's force with tiers A, B and C. Decided in §6. |
| Tiers | Casimir–Lifshitz and near-field heat: B (one chapter, nothing rests on it). Combustion and evaporation: B, not C (volume VI ch. XIV). Relativistic gas: A, not C (ch. XV). Bogoliubov–de Gennes: B, since STAT-17 and STAT-18 close superconductivity as a phenomenon. |
| Sizes | I count six steps as double although their files say one: FLUID-10, QUANT-9, QUANT-23, QUANT-25, FIELD-4, GRAV-11. Each has two halves that can be reviewed apart, and two of them are called large or heavy in their own files. |

Not run again by me: `lbm`'s miss of DFG 2D-2, the cost of `MD._coulomb`, the timings of finite-element prototypes, and most numbers marked *(run)* in the files.

## 4. Coverage by area

Whole = a user can apply the law to a body or system of their own. Partial = one class of shapes, materials or couplings. The last column says which batches close the gap.

| area | whole | partial | absent | closed by |
|---|---|---|---|---|
| Mechanics, elasticity, sound (`mech`) | point masses under gravity (N ≈ 300); a relativistic charge in static fields; smooth elastic spheres (event-driven) | flight with any declared force, but only with g > 0 and a landing; springs and chains through `core.md.system` (my run: a hanging chain, right to 2e-7 of its motion); one pendulum, lever, pulley, incline, clamped wire; dry friction in four private loops; 2-D linear sound in fluids is already computed by the 2-D FDTD under another name | user's force laws beyond that, Lagrange and Hamilton, constraints, chaos, classical scattering, adiabatic invariants, rigid body in space, joints, collisions with friction, contact; stress and strain, vibrations and waves of solids, 3-D sound, plasticity, cracks, dislocations | E01, E02, E08, E12, E30; depth E31, E34 |
| Fluids, heat, plasma (`fluid`) | nothing as a law for any body; the 2-D lattice solver is whole in its class (isothermal, one fluid, moderate grid Reynolds number) | diffusion as the lattice solver's passive dye; drag, lift and Nusselt numbers as correlations with bands; Stokes' sphere, one spheroid; two fluids by name (water, air); a cold plasma as a Drude pole | heat conduction, convection, statics of fluids, capillarity, free surfaces, water waves, potential flow, gas dynamics, 3-D flow and turbulence, Boltzmann's equation, plasma waves, Vlasov, particle-in-cell, MHD, rotating and stratified fluids | E04, E06, E10, E14, E18, E28; depth E31, E33, E39 |
| Thermodynamics, statistical physics (`stat`) | black-body radiation as closed law; Lindblad dynamics up to d ≈ 30; hard disks and spheres (fluid branch) | molecular dynamics for Lennard-Jones-like materials (a pair law with parameters of its own fails, my run: `KeyError 'a'`), no shear stress, no Ewald; the spectral emissivity of a plane stack is already `interfaces.stack`'s absorptance; Fermi integrals private to cosmology | potentials and equations of state, phase equilibria, quantum gases, chemical and ionisation equilibrium, lattice models, kinetic coefficients, stochastic dynamics, electrolytes, radiative transfer, superfluids, superconductors, order-parameter fields, liquid crystals | E03, E05, E06, E11, E15, E21, E27, E29; depth E36 |
| Electrodynamics (`em`) | Maxwell in time in linear isotropic media (2-D, 3-D, GPU; ohmic currents included at wave frequencies); fields of any given charge motion; magnets, coils and wires without iron; the electrostatic contract with an error; any lumped circuit | electrostatics by classes of bodies (balls, revolution, boxes); iron on a tensor grid with staircased curves; induction with one coordinate and weak reaction; one charge in static fields; devices from data sheets | eddy currents in bodies in the quasi-static regime, thermoelectric and Hall effects in a body, tensor and gyrotropic media, cavity modes, time-dependent fields on charges and reaction, Cherenkov and transition radiation, micromagnetics, piezo- and ferroelectrics, semiconductors, emission; static ε_r of any substance | E04, E14, E18, E19, E30; depth E32, E38 |
| Optics (`opt`) | isotropic layers; free-space wave propagation; Mie and cylinder series; 1-D gratings; slits in 2-D | rays through quadric bodies (an absorbing refracting face gives a wrong number, see §8); 24 media, no crystal, no gas; classical two-level atom; Jones wave plates only as ideal elements in `core.quantum.marks` | crystal optics, field- and strain-induced anisotropy, graded and moving media, partial coherence, light statistics, spectral lines, scattering in media and by molecules, fibre modes, resonators, lasers, nonlinear optics, the quantised field, crystal diffraction | E14, E16, E22, E23, E27; depth E31, E41 |
| Quantum mechanics, atoms, solids (`quant`) | one particle in any smooth potential and given A(r, t), 1-D to 3-D, spin ½ in a static field; 1-D stationary scattering; two qubits | Bloch energies of one electron in a periodic potential, and two equal interacting particles in 1-D or the plane: both computable today with `schrodinger_nd` (my runs; unequal masses should follow by scaled axes, not run), without a front end; central bound states (no error, 27 % off at Z = 80); hydrogen without QED; metals at T = 0 for copper only | scattering theory in 3-D, angular momentum algebra, atoms beyond hydrogen, atoms in fields, molecules, phonons, bands as crystals, transport, devices, emission, magnetism, superconductivity, screening, first principles; perturbation theory and WKB as tools | E03, E05, E09, E15, E19, E21, E23, E25; depth E35, E41 |
| Fields, particles, nuclei (`field`) | the Lorentz group; α_s(μ) to four loops above 1.5 GeV; Klein–Nishina's total and differential cross-section at rest | Dirac's levels as one formula; quarkonium by a fitted potential; five particles by name | Dirac's and Klein–Gordon's equations, reaction kinematics, every other QED process, loops, weak interaction, lattice gauge theory, all of nuclear physics, passage of radiation through matter | E03, E05, E07, E13, E17, E23; depth E40 |
| Relativity, gravity, cosmology (`grav`) | test bodies and light around Schwarzschild, Kerr and (neutral) Kerr–Newman holes; the homogeneous Universe; the Lorentz group and Thomas–Wigner rotation | N point masses without any other force; two compact bodies to 2PN + 3.5PN reaction; the quadrupole wave of two bodies; one thin disc's image | relativistic motion under time- or velocity-dependent forces and thrust, gravity of bodies with shape, turning bodies in orbit, a user's metric, stars and planets as bodies, tides, collapse, relativistic gas, recombination, perturbations, the microwave background, stellar burning | E02, E20, E24, E26; depth E37, E40 |
| The engine as a whole | CPU/GPU backend with calibration and temperature guard; planes and slices; refusal codes, passports, two languages; comparison tests outside the engine | contracts of single areas (`electrostatics.Problem/State`, `FieldMap.from_solution`, `magnetic_field.Load`, circuit elements); an error returned by about 12 modules of 166 | one body, one material, a mesh and finite elements, a motion contract, coupling in time, exact derivatives, data bands carried through a solver | E01, E04, E06, E08, E14 |

## 5. What the engine needs as a whole

Only what named steps cannot do well without. The number is how much of the plan stands on it.

| what | state and evidence | stands on it |
|---|---|---|
| One body: `core.shapes` (SHP-1, SHP-2) | `Sphere` is defined in 6 modules, `Box` in 4, `Cylinder` in 4, with four protocols of «inside»; no triangle mesh is accepted anywhere. A lens traced by `rays` cannot be given to `fdtd`. Exists: `em/fdtd_geometry.py` (signed distances, cut fractions). Old classes stay as adapters, old results bit for bit. | 136 steps, first MECH-7, FLUID-4, 8, MECH-15, FIELD-8, GRAV-2 |
| One material record and its bands (MAT, UNC; data steps OPT-1, MECH-11, FLUID-3) | three `Medium` classes that do not know each other; water in two tables, air in two that differ by up to 0.8 %; no static ε_r at all; steel typed into three files. `stat.md` and `quant.md` both say nobody owns this. A record joins density, composition, elastic, thermal, electric, optical and magnetic data by name, each with source, range, temperature and band, measured or computed. UNC carries the bands through a solver. | 114 steps; without it E35's computed σ, κ, ε have nowhere to go |
| A mesh and finite elements (MSH, ELL) | «tetrahed», «finite element»: no hit. Elasticity, eddy currents, cavities, heat in odd shapes need them. ELL brings the guaranteed error bound of `em.md` and stands behind the `Problem` front of `core.em.electrostatics`. | 70 steps |
| A grid operator (GRD) | the only multigrid is private to `core.em.magnetostatics` (`_Multigrid`, `_pcg`); `plane_section` and `conducting_sheet` have grids of their own. Taken out once, with cut cells and a GPU path, for flows, plasma and carriers only. | 28 steps |
| Passing loads and stepping together (CPL) | today four one-way bridges: `FieldMap.from_solution`, `magnetic_field.Load`, the elements `MagnetCoil` and `MotorElement`, FDTD's `add_current`. Needed: a field at (r, t) as a protocol, conservative transfer between grids, splitting in time with its own error, one energy ledger over both solvers. | EM-4, MECH-24, FSI, QUANT-16, OPT-20, and every «couples with» of the audits |
| One motion contract and exact derivatives (MECH-1, MECH-2) | dry friction is integrated in four private loops, rebounds in a fifth, geodesics in eight; `particle.fly` misses events. Jets (value, gradient, Hessian) serve Lagrangians, equations of state and metrics: build them once. | 40 and 59 steps |
| Errors and random numbers (STAT-3) | block averages use 10 fixed blocks, `diffusion_from_msd` returns no error. Autocorrelation, jackknife, reweighting and counter-based random streams serve every sampled solver. | 45 steps, first STAT-6, FIELD-8, FIELD-16, FLUID-16 |
| Symmetry and tensors (SYM) | no point or space group, no selection rules (searched). Otherwise six steps each type in their own tensor tables. | OPT-3, OPT-5, MECH-11's C_ij, QUANT-14, QUANT-26, EM-23 |
| Particles and nuclides once (FIELD-1) | species stand in three places with their own masses; no proton, muon or nuclide. | 34 steps |
| Units and axes | FDTD is normalised, MD reduced, rays in mm and nm; three axis conventions inside `core.mechanics`. No rewriting: SI, right-handed, z up at every border, fixed by the contracts of E01 and by CPL. | every coupling |
| Speed | `core.backend` with GPU kernels for angular spectrum, FDTD, Kerr shadow, lattice Boltzmann, ray tracing, MD, split operator. Finite elements, event loops, particle transport and list building are Python on one CPU. No step only for speed in the main part: each heavy step brings its own kernel. Compiled CPU code is an open choice (§10). | FIELD-8, 9, 18, STAT-6, 13, FIELD-16, FLUID-8 |
| Module size and layers | `fluids/lbm.py` has 3541 lines, `md/system.py` 2926, `em/fdtd.py` 2860. STAT-9 and FLUID-10 must split theirs before adding. Coulomb friction, a fitted law, sits in the core against `LAYERS.md`; `clamped_wire` and `hanging` approximate laws the engine does not have until MECH-13 and MECH-20. | STAT-9, FLUID-10, MECH-10 |

Not proposed: a plug-in system, a workflow engine, a unit library, a general scheduler for coupled runs. No step needs them.

## 6. What no area claimed, and who owns the shared steps

| physics between the areas | in the audits | lands |
|---|---|---|
| Deformable bodies in a flow (flutter, a cylinder shaking in a stream, membranes) | only rigid bodies in `fluid.md`, only sound in `mech.md` | new step FSI (2), E31 |
| Rotating and stratified fluids: geostrophic flow, Ekman layers, inertial, internal and Rossby waves | no hit in the eight files; volume VI §14, geophysics | new step ROT, E33 |
| Symmetry: point and space groups, representations, selection rules, tensor forms | volume III ch. XII, volume V ch. XIII; one phrase in OPT-5 | new step SYM, E05 |
| Rates of chemical reactions, reaction and diffusion | only in tier-C lists | new step KIN, E29, on FIELD-3's network solver |
| Electrokinetics and the nerve's cable equation | STAT-20 has ions but no flow; biophysics has no hit | new step EKN, E29 |
| The material record | asked for by `stat.md` and `quant.md` | MAT, E01 |
| Coupling in time and transfer between grids | every file asks its neighbours for it | CPL, E08 |
| Bands of the data through a solver | nowhere | UNC, E14 |
| Thermoelasticity, piezoelectricity, magnetostriction | claimed: MECH-24, EM-23, EM-22 | E30 to E32; magnetocaloric cooling is one function on QUANT-18 and EM-22 |
| Thermoelectricity; semiconductors with light; electrochemistry | claimed: EM-4, QUANT-16, STAT-20 | E14, E31, E29 |
| Heat made by friction, plastic flow, damping | computed by MECH-10 and MECH-17, taken by nobody | a source through CPL into FLUID-4, part of MECH-24 |
| Fermi liquid, zero sound (volume IX ch. I) | no hit | added to QUANT-22, E23 |
| Sound with light and with heat (acousto-optics, thermoacoustics, photoacoustics) | no hit | no solver: MECH-15 or 16 + OPT-5, FLUID-4, OPT-20 through CPL |
| The Earth: field dynamo, seismic tomography, climate | dynamo not planned | dynamo is C (MHD in a rotating sphere); travel times are MECH-25, tides GRAV-9 |

**Owners of shared steps.** SHP-1 = MECH-6, FLUID-1, OPT-2, EM-1; MSH = MECH-12; ELL = EM-2; GRD = FLUID-2; OPT-1 = EM-5; FLUID-16 = EM-12; STAT-12 = FLUID-18; STAT-13 = FLUID-19; STAT-16 = QUANT-21; STAT-17 = QUANT-20, EM-14; STAT-21 = FLUID-35, OPT-37; STAT-22 = OPT-24; STAT-23 = EM-26; EM-10 = FLUID-33; EM-15 = QUANT-33; OPT-3 = EM-6; OPT-15 = EM-13; OPT-17 = QUANT-35; OPT-18 = QUANT-27; QUANT-15 = EM-16; QUANT-17 = EM-17; FIELD-20 = QUANT-7; GRAV-14 = FLUID-38; EM-9 = OPT-31; OPT-19 = EM-7; STAT-28 = QUANT-38.
In part: EM-1's mesh goes to MSH; EM-8's guides to OPT-12, its cavities stay; EM-10's beam matrices go to OPT-30 and its integrator to GRAV-1; EM-11's losses to FIELD-6; EM-14's critical state is solved in EM-3's module by STAT-17; EM-20's curved metal and force go to OPT-19 and OPT-20; EM-21's dielectric bodies to OPT-34; MECH-24's piezoelectric half to EM-23; QUANT-7's radial half to FIELD-5; FIELD-19's nucleosynthesis to GRAV-30; Ewald's sum is written once in QUANT-11 and used by STAT-10; QUANT-18 samples with STAT-6; the scattering angle of MECH-5 feeds STAT-12.

## 7. The batches

(2) and (3) mark steps of double and triple size. «Longest row» counts what must follow one after another inside the batch. The proof is a lean script or an existing world; none of the batches needs a new world.

### Main part: the course

#### E01. One motion law, one body, one material, no silent wrong answer  (lane I and II; 5 steps of work, longest row inside 1)

- *Steps:* **REP** repairs of silent wrong answers; **SHP-1** one library of bodies: distance, normal, ray hits, moments, closed meshes, pose [= MECH-6, FLUID-1, OPT-2, EM-1]; **MECH-1** forces, events, ledger, N points; **MECH-2** exact derivatives (jets) and symplectic integrators; **MAT** one Material record.
- *Why here:* Everything later stands on these five contracts; their interfaces are reviewed before their code. REP comes first because a silent wrong number is worse than a gap.
- *Proof:* a script: a hanging chain and a slack thread on MECH-1; the missed gates of `particle.fly` (15 of 40 today) all found; one lens-shaped body handed to `trace_scene` and to `fdtd`; `s03`, `s12` unchanged bit for bit.

#### E02. Mechanics of any system, Newton's and Einstein's  (lane I; 6 steps of work, longest row inside 2)

- *Steps:* **MECH-3** Lagrange, Hamilton, constraints (2); **MECH-7** rigid body in space, accelerating frames; **MECH-4** stability and chaos; **MECH-5** quadrature, classical scattering, adiabatic invariants; **GRAV-1** relativistic mechanics.
- *Why here:* Volume I of the course: today only one flight, one pendulum and gravity can be computed. It needs nothing but E01.
- *Proof:* a 20-line script of the double pendulum on a cart, in generalised coordinates and with constraints; the flipping top; hyperbolic motion and a photon rocket.

#### E03. One particle in any field of force, spins, nuclides, a substance  (lane II; 5 steps of work, longest row inside 1)

- *Steps:* **QUANT-1** the central field: bound and continuum states; **QUANT-3** angular momentum, systems of spins; **FIELD-1** particles and nuclides; **STAT-1** a substance as one Helmholtz function; **STAT-3** statistical errors, reweighting, counter-based random streams.
- *Why here:* Five independent starts of the quantum, nuclear and thermal lanes; none needs another. QUANT-1 replaces a solver that is 27 % wrong at Z = 80.
- *Proof:* 1s at Z = 1 and Z = 80 to 1e-9 from one mesh; van der Waals' critical point and a Carnot cycle; Q values from the mass table.

#### E04. A field in any body; gas with shocks  (lane I; 5 steps of work, longest row inside 3)

- *Steps:* **SHP-2** cut cells and adapters: one body into the eight existing shape families; **MSH** simplex meshes and finite elements (2) [= MECH-12]; **ELL** the scalar elliptic and parabolic problem with a guaranteed bound [= EM-2]; **FLUID-7** gas dynamics with shocks.
- *Not side by side:* ELL after MSH.
- *Why here:* The base for heat, elasticity, currents, resonators, devices. FLUID-7 is the one large absent law that needs nothing.
- *Proof:* the capacitance of a cube (0.6606782 in units of 4πε₀a) between two bounds; Sod's shock tube; the plates of planned S23 against `core.em.plane_section`.

#### E05. Scattering, atoms and their light, crystals, quantum gases  (lane II; 6 steps of work, longest row inside 1)

- *Steps:* **QUANT-2** scattering theory; **QUANT-4** atoms in fields and their light; **SYM** point and space groups, tensors, selection rules; **QUANT-11** crystals, Ewald, electrons in a periodic potential; **STAT-4** ideal quantum gases; **FIELD-2** reaction kinematics, phase space.
- *Why here:* The quantum course after hydrogen begins here; crystals and symmetry are what E09, E15, E16 and E25 take.
- *Proof:* Rutherford's cross-section and the hard sphere from phase shifts; Breit–Rabi levels; the Madelung constant of NaCl; the cosine lattice against today's `schrodinger_nd`; T_c of the ideal Bose gas.

#### E06. Heat, and real substances  (lane I; 6 steps of work, longest row inside 3)

- *Steps:* **FLUID-4** heat conduction and diffusion in any body; **GRD** the grid operator with cut cells and multigrid (CPU, GPU) [= FLUID-2]; **STAT-2** water, ice, steam and six gases (2); **FLUID-3** fluids and solids by name: surface tension, diffusion, thermal data; **MECH-11** elastic, strength and acoustic data.
- *Not side by side:* FLUID-3 after STAT-2.
- *Why here:* Fourier's law is the largest hole of all: there is no heat equation in the engine, and six other areas wait for one. Water and six gases end the four separate tables of water and air.
- *Proof:* the tungsten filament with end losses (being built) as the one-dimensional limit; Neumann's melting front; the IAPWS verification tables.

#### E07. Nuclei, decays, gamma rays  (lane II; 7 steps of work, longest row inside 2)

- *Steps:* **FIELD-3** one network: decay, activation, burning; **FIELD-4** photons in any material (2); **FIELD-10** nuclear structure models; **FIELD-17** nuclear reactions: resonances, optical model; **FIELD-5** Dirac's equation in a central field; **FIELD-11** alpha and beta decay from the law.
- *Not side by side:* FIELD-11 after FIELD-5.
- *Why here:* Nuclear physics has no line of code today (owner's point 3).
- *Proof:* the decay chain of radium against Bateman; the half-lives of the alpha emitters over 20 decades (Geiger–Nuttall); the attenuation of 662 keV gamma rays in lead.

#### E08. Elastic bodies and sound; loads pass between solvers  (lane I; 6 steps of work, longest row inside 3)

- *Steps:* **MECH-13** elastic statics, large and small strain (2); **MECH-14** vibrations and transients; **MECH-15** waves in gases, liquids and solids (2); **CPL** loads and time coupling between solvers.
- *Not side by side:* MECH-14 after MECH-13.
- *Why here:* Volume VII ch. I and III and volume VI ch. VIII. CPL stands here because from now on every solver has a neighbour.
- *Proof:* the hole in a plate (factor 3); a free bar's tones; sound from air into water and steel in one run; a wire warmed by its own current through CPL.

#### E09. Every atom; electrons in solids and out of them  (lane II; 7 steps of work, longest row inside 2)

- *Steps:* **QUANT-9** every atom: self-consistent fields (2); **QUANT-12** tight binding, topology; **QUANT-13** electrons in bands: heat and transport; **QUANT-15** semiconductors: carriers and steady devices [= EM-16]; **QUANT-17** photoelectric, thermionic and field emission [= EM-17]; **QUANT-5** perturbation theory, WKB, golden rule.
- *Not side by side:* QUANT-13 after QUANT-12.
- *Why here:* Atoms beyond hydrogen and electrons in a crystal; the devices follow from them. QUANT-5 (tier B) is taken along: chapters VI and VII of volume III (perturbation theory, WKB) have no line in the engine, and field emission (QUANT-17) uses WKB.
- *Proof:* He −2.861680 and Ne −128.547098 hartree; copper's Hall coefficient (0.748 of the free value, held as data today); a computed junction against `circuit_devices`' diode; Millikan's line.

#### E10. Fluids at rest and in motion  (lane I; 6 steps of work, longest row inside 2)

- *Steps:* **FLUID-8** viscous flow, plane and axisymmetric (2); **FLUID-5** fluids at rest, floating; **FLUID-6** capillarity; **FLUID-12** potential flow, added mass, airfoils; **FLUID-13** waves on water.
- *Why here:* One solver for ordinary water and air; statics, capillarity and water waves are its limits and its checks. It also decides who is right about DFG 2D-2, which the lattice solver misses.
- *Proof:* `p04_fluids`' cylinder at Re 100 by the second method; a square log's floating positions; Kelvin's wake.

#### E11. Matter from its particles  (lane II; 6 steps of work, longest row inside 2)

- *Steps:* **STAT-5** partition functions, chemical and ionisation equilibrium (2); **STAT-6** one lattice sampler for any Hamiltonian (2); **STAT-9** molecular dynamics for any material (2).
- *Why here:* The bridge from levels and forces to substances. Three double steps that share only STAT-3.
- *Proof:* Onsager's magnetisation; the ortho/para heat capacity of hydrogen; Saha's hydrogen; the elastic constants of a copper crystal.

#### E12. Machines: joints, collisions, contact, sound at one frequency  (lane I; 7 steps of work, longest row inside 4)

- *Steps:* **MECH-8** joints, ropes, drives, statics (2); **MECH-9** collisions of bodies; **MECH-10** contact with friction (2); **MECH-16** sound at one frequency, pipes, rooms (2).
- *Not side by side:* MECH-10 after MECH-8, MECH-9.
- *Why here:* Everything with joints and friction becomes data for one solver instead of a module per bench.
- *Proof:* `s08_simple_machines` computed again by MECH-8 to 1e-9; a rolling ball (5/7 of its speed); the open end of a pipe (0.6133 a).

#### E13. Quantum electrodynamics  (lane II; 6 steps of work, longest row inside 3)

- *Steps:* **FIELD-12** any tree amplitude: QED (2); **FIELD-13** electroweak, Higgs, QCD at tree level; **FIELD-14** one loop of QED, strong fields; **FIELD-15** Lamb shift, hyperfine structure; **FIELD-20** Dirac and Klein–Gordon waves in time [= QUANT-7].
- *Not side by side:* FIELD-13 after FIELD-12; FIELD-15 after FIELD-14.
- *Why here:* Owner's point 2.
- *Proof:* the Lamb shift that `hydrogen` leaves out (2.89e-6 of 1S–2S); a_e = α/2π and its series; the muon's lifetime; Klein's step in time.

#### E14. Induced currents, thermoelectricity, convection  (lane I; 7 steps of work, longest row inside 3)

- *Steps:* **OPT-1** media: poles from tables, Kramers–Kronig, static eps, mixtures [= EM-5]; **EM-3** induced currents in bodies, plane and round an axis (2); **EM-4** currents with heat: Seebeck, Peltier, Hall in a body; **FLUID-9** convection of heat and matter; **UNC** bands of the data carried through any solver; **EM-8** closed cavities: modes, losses, Q.
- *Not side by side:* EM-3 after OPT-1.
- *Why here:* The quasi-static half of electrodynamics (volume VIII ch. III, VII) and heat carried by a flow. UNC comes with the first steps whose answer is dominated by the data's bands.
- *Proof:* the brake of `s31_induction` without its weak-field limit; the heat loss of a horizontal wire, where today's correlations disagree by −14 … +31 %; a thermocouple.

#### E15. Fluctuations, transport, critical points, phonons  (lane II; 6 steps of work, longest row inside 2)

- *Steps:* **STAT-7** critical phenomena; **STAT-14** stochastic dynamics, Fokker–Planck (2); **STAT-12** transport coefficients from the interaction [= FLUID-18]; **QUANT-14** phonons, heat capacity, expansion; **FIELD-6** energy loss and range.
- *Why here:* What lies between atoms and continua: noise, viscosity from a force law, critical exponents, heat capacity of solids.
- *Proof:* planned S17 (Brownian motion) and U05 as scripts; argon's viscosity by three routes; T³ and Dulong–Petit; the Bragg curve's stopping power.

#### E16. Light in crystals, partial coherence, spectral lines  (lane I; 6 steps of work, longest row inside 3)

- *Steps:* **OPT-3** waves and rays in crystals [= EM-6]; **OPT-4** stacks of anisotropic layers; **OPT-5** Faraday, Kerr, Pockels, photoelasticity; **OPT-7** partial coherence; **OPT-8** light as a random process; **OPT-9** spectral lines.
- *Not side by side:* OPT-4 after OPT-3; OPT-5 after OPT-4; OPT-8 after OPT-7.
- *Why here:* Volume VIII ch. XI and the coherence of Born and Wolf: absent as a class.
- *Proof:* a wave plate and a calcite block on the bench of `u35`; the sodium doublet's visibility period 0.582 mm; Stokes and Mueller of a Faraday cell.

#### E17. Radiation in matter; neutrons; fusion  (lane II; 7 steps of work, longest row inside 3)

- *Steps:* **FIELD-7** deflection, bremsstrahlung, annihilation; **FIELD-8** the transport engine; gamma rays in bodies; **FIELD-9** charged particles in bodies, fields, heat (2); **FIELD-18** neutrons: moderation, shielding, multiplication (2); **FIELD-19** thermonuclear reactions.
- *Not side by side:* FIELD-9 after FIELD-7, FIELD-8; FIELD-18 after FIELD-8.
- *Why here:* No source of radiation can act on a body of the engine today. The neutron part keeps to moderated systems and published benchmarks.
- *Proof:* a proton's range and Bragg peak in water; a gamma absorption bench; the bare-sphere analytic benchmark; the pp chain's rate at 15 MK.

#### E18. Charges in their own fields: plasma  (lane I; 6 steps of work, longest row inside 2)

- *Steps:* **FLUID-14** linear waves in plasma; **FLUID-15** Vlasov on a grid; **FLUID-16** particle-in-cell, electrostatic [= EM-12]; **FLUID-17** magnetohydrodynamics; **EM-10** charges in any field, radiation reaction, drifts [= FLUID-33]; **EM-11** a fast charge in a medium: Cherenkov, transition radiation.
- *Not side by side:* FLUID-15 after FLUID-14; FLUID-16 after FLUID-14.
- *Why here:* Self-consistent charges and fields: volume X ch. III to VI, volume VIII ch. VIII and XIV.
- *Proof:* Landau damping at kλ_D = 0.5: ω = 1.415662, γ = −0.153359, by three solvers; the Brio–Wu tube; the Cherenkov angle in water.

#### E19. Many bodies and magnetism  (lane II; 6 steps of work, longest row inside 2)

- *Steps:* **QUANT-10** the many-body operator engine; **QUANT-18** magnetism of matter; **QUANT-8** helium, H⁻, H₂⁺, H₂: a few charges exactly; **QUANT-6** two and three interacting particles: masses, symmetry, outputs; **EM-15** micromagnetics, resonance (2) [= QUANT-33].
- *Not side by side:* QUANT-18 after QUANT-10.
- *Why here:* Exchange and correlation exactly, for few bodies, and what a magnet is. QUANT-6 is tier B after my check but is the front end that the recoiling slit needs.
- *Proof:* the Heisenberg chain; helium to 1e-8; the recoiling slit (planned R06) as two particles; muMAG problems 1 to 4.

#### E20. Gravitation of bodies; any metric; collapse  (lane I; 5 steps of work, longest row inside 2)

- *Steps:* **GRAV-2** gravity of a body of any shape; **GRAV-3** turning bodies and extra forces in orbit; **GRAV-4** any metric: curvature, geodesics; **GRAV-5** what is carried along a path; **GRAV-13** Einstein's equations in spherical symmetry.
- *Not side by side:* GRAV-3 after GRAV-2; GRAV-5 after GRAV-4; GRAV-13 after GRAV-4.
- *Why here:* Volume II ch. X, XI and the gravity of real bodies. GRAV-4 ends the row of eight geodesic integrators.
- *Proof:* `s11_satellites` with an oblate Earth (the node's drift); `u42_kerr_shadow`'s picture from the bare metric; Choptuik's collapse.

#### E21. Order: superconductors, superfluids, liquid crystals  (lane II; 8 steps of work, longest row inside 4)

- *Steps:* **STAT-15** order-parameter fields (2); **STAT-16** superfluids (2) [= QUANT-21]; **STAT-17** superconducting bodies, with the critical state in EM-3's solver (2) [= QUANT-20, EM-14]; **STAT-18** BCS gap, Mattis–Bardeen, Josephson elements; **STAT-26** liquid crystals.
- *Not side by side:* STAT-17 after STAT-15; STAT-26 after STAT-15.
- *Why here:* One order-parameter solver carries four phenomena of volumes VII and IX.
- *Proof:* the superconducting sphere against `magnetostatics`' μ → 0 body; a vortex lattice (1.1596); second sound of helium; Fréedericksz' threshold.

#### E22. Guided, amplified, nonlinear light  (lane I; 6 steps of work, longest row inside 2)

- *Steps:* **OPT-12** modes of any waveguide; **OPT-13** modes of open resonators; **OPT-14** lasers by rate equations; **OPT-15** nonlinear propagation [= EM-13]; **OPT-6** rays in graded and moving media; **OPT-11** light scattered by molecules and fluctuations.
- *Not side by side:* OPT-14 after OPT-13.
- *Why here:* Fibres, lasers, harmonics, mirages: whole chapters of applied optics without a line of code.
- *Proof:* the LP modes of a fibre that `light_guide` refuses; a laser's threshold and relaxation oscillations; the second harmonic in KDP at its phase-matching angle.

#### E23. Gauge fields on a lattice; quantised light; diffraction by matter  (lane II; 6 steps of work, longest row inside 2)

- *Steps:* **FIELD-16** gauge fields on a lattice (2); **OPT-16** quantised modes of light; **OPT-17** atoms with quantised light [= QUANT-35]; **OPT-18** diffraction of X-rays, electrons, neutrons [= QUANT-27]; **QUANT-22** the electron gas, screening, Fermi liquid.
- *Not side by side:* OPT-17 after OPT-16.
- *Why here:* Owner's point 3 (the lattice) and the quantised field.
- *Proof:* the string tension of SU(3) against `u41`'s fitted Cornell potential; Hong–Ou–Mandel's dip; Debye–Scherrer rings of aluminium (planned U21).

#### E24. Stars  (lane I; 6 steps of work, longest row inside 3)

- *Steps:* **GRAV-6** equation of state of stellar matter; **GRAV-7** a star in equilibrium; **GRAV-8** rotating figures, Roche lobes; **GRAV-9** tides; **GRAV-16** opacity, burning, convection; **GRAV-17** a burning star.
- *Not side by side:* GRAV-7 after GRAV-6; GRAV-8 after GRAV-6, GRAV-7; GRAV-9 after GRAV-7; GRAV-16 after GRAV-6; GRAV-17 after GRAV-7, GRAV-16.
- *Why here:* Bodies held by their own gravity, from planets to the Sun, on E06, E11 and E17.
- *Proof:* the Sun's radius and luminosity from its mass and composition; the limiting mass 5.825 M☉/μ_e²; the Moon's recession.

#### E25. Molecules and solids from first principles  (lane II; 5 steps of work, longest row inside 3)

- *Steps:* **QUANT-25** molecules: mean field (2); **QUANT-26** molecules: correlation, vibration, rotation; **QUANT-23** solids from first principles: energies (2).
- *Not side by side:* QUANT-26 after QUANT-25.
- *Why here:* A material of the user's own without measured data. It is not a chapter of Landau and Lifshitz, hence late; the owner's point 4 asks for it.
- *Proof:* H₂ against QUANT-8; the lattice constant and bulk modulus of silicon and aluminium; HCl's lines.

#### E26. The Universe; relativistic gas; collapse of a star  (lane I; 7 steps of work, longest row inside 4)

- *Steps:* **GRAV-10** recombination; **GRAV-11** linear perturbations of the Universe (2); **GRAV-12** the microwave background and the data; **GRAV-14** relativistic gas [= FLUID-38]; **GRAV-15** collapse of a star; **GRAV-30** light nuclei of the first minutes.
- *Not side by side:* GRAV-11 after GRAV-10; GRAV-12 after GRAV-11; GRAV-15 after GRAV-14.
- *Why here:* Closes the owner's point 8 for cosmology; the relativistic gas is volume VI ch. XV.
- *Proof:* Planck's binned spectrum from `planck2018()`; Oppenheimer–Snyder; the relativistic shock tube; the helium share 0.247.

#### E27. Rarefied gas and thermal radiation  (lane II; 6 steps of work, longest row inside 3)

- *Steps:* **STAT-13** Boltzmann's equation, rarefied gas (2) [= FLUID-19]; **STAT-21** thermal radiation of real bodies (2) [= FLUID-35, OPT-37]; **STAT-22** radiative transfer by ordinates, with conduction [= OPT-24]; **OPT-10** light through a scattering medium, on the transport engine.
- *Not side by side:* STAT-22 after STAT-21.
- *Why here:* Where the fluid equations end, and heat carried by light.
- *Proof:* Knudsen's minimum; the emittance of tungsten computed against the measured table in `core.data`; Milne's problem (0.7104).

#### E28. Two fluids, three-dimensional flow, turbulence  (lane I; 5 steps of work, longest row inside 3)

- *Steps:* **FLUID-10** lattice Boltzmann in 3-D (2); **FLUID-11** two fluids, free surface (2); **FLUID-20** turbulence resolved.
- *Not side by side:* FLUID-20 after FLUID-10.
- *Why here:* The hardest numerics of the fluid area; late because FLUID-8 and FLUID-7 already close the laws.
- *Proof:* Taylor–Green at Re 1600; the rising bubble; the breaking column.

#### E29. Solutions, electrochemistry, kinetics of reactions  (lane II; 6 steps of work, longest row inside 3)

- *Steps:* **STAT-8** mixtures, solutions, phase diagrams (2); **STAT-20** electrolytes and electrochemistry (2); **KIN** chemical kinetics and reaction-diffusion; **EKN** electrokinetics; the nerve's cable.
- *Not side by side:* EKN after STAT-20.
- *Why here:* Chemistry as far as a physics course goes; one rate-network solver for nuclei, molecules and laser levels.
- *Proof:* the Daniell cell's 1.10 V beside `s27`'s fitted cell; one measured vapour–liquid diagram; a reaction front at Fisher's speed 2√(Dk); a nerve pulse.

#### E30. Strength of solids; piezo- and ferroelectrics  (lane I; 7 steps of work, longest row inside 4)

- *Steps:* **MECH-17** plasticity, creep, internal friction (2); **MECH-18** cracks (2); **MECH-27** dislocations; **EM-23** piezo-, pyro-, ferroelectrics (2).
- *Not side by side:* MECH-18 after MECH-17.
- *Why here:* The last holes of volume VII and of volume VIII ch. II.
- *Proof:* the yielding tube (Hill); a crack at its critical load; the equivalent circuit of a quartz resonator.

### Depth: tier B that the course names or that joins areas

#### E31. Coupled bodies: heat, sound, flow and light acting on solids  (lane I; 7 steps of work, longest row inside 3)

- *Steps:* **MECH-24** thermoelasticity; sound with a vibrating body; **FSI** elastic bodies in a flow (2); **OPT-19** FDTD in tensor media, second order at surfaces (2) [= EM-7]; **OPT-20** heat and force of light; **QUANT-16** devices with heat, light and circuits.
- *Not side by side:* OPT-20 after OPT-19.
- *Why here:* First of the depth batches: each step is a pair of solvers that already exist.
- *Proof:* a thermal lens: light warms glass, the index bends the light; a flag in a stream (Turek–Hron); a solar cell.

#### E32. The vector field in 3-D: iron, eddy currents, forces in matter  (lane I; 7 steps of work, longest row inside 3)

- *Steps:* **EM-18** edge elements in 3-D (3); **EM-19** iron and magnets in the field solvers (2); **EM-22** stress and force in matter, moving media (2).
- *Why here:* The three-dimensional half of E14. EM-18's preconditioner is one of the plan's real risks; the fall-back is `magnetostatics`' grid.
- *Proof:* TEAM problems 13 and 20; `s46`'s iron core from its geometry.

#### E33. Flow in 3-D with bodies; its standard limits  (lane I; 6 steps of work, longest row inside 2)

- *Steps:* **FLUID-22** the viscous solver in 3-D; **FLUID-23** rigid bodies moved by the flow; **FLUID-21** stability of flows; **FLUID-27** boundary layer, lubrication, porous bodies, pipes; **ROT** rotating and stratified fluids; **FLUID-25** viscous gas with bodies.
- *Not side by side:* FLUID-23 after FLUID-22.
- *Why here:* Three-dimensional flow, and the approximations with their measured difference (requirement (b)).
- *Proof:* the sphere's drag at Re 100 to 300 against `drag_quadratic`; Re_c = 5772.222 and Ra_c = 1707.762; Taylor columns.

#### E34. Rods, plates, modes, elastic contact  (lane I; 8 steps of work, longest row inside 2)

- *Steps:* **MECH-20** strings, cables, beams, rods in space (2); **MECH-21** plates and shells (2); **MECH-22** oscillations of any system; **MECH-19** elastic contact, origin of friction (2); **MECH-23** waves in layers and crystals.
- *Why here:* Volume VII ch. II (rods, plates) and what rigid impacts leave open.
- *Proof:* Euler's column; Chladni's figures; Newton's cradle.

#### E35. Properties of matter computed, not tabulated  (lane II; 6 steps of work, longest row inside 2)

- *Steps:* **QUANT-24** first principles: forces; **QUANT-31** heat conduction and resistivity from the lattice; **QUANT-30** optical constants computed; **QUANT-32** coherent transport; **QUANT-19** Bogoliubov–de Gennes; **QUANT-29** many-body dynamics, temperature.
- *Not side by side:* QUANT-31 after QUANT-24.
- *Why here:* The hand-over: computed σ(T), κ(T), ε(ω) enter the Material record beside the measured ones.
- *Proof:* copper's measured ρ(T) and gold's n + iκ, both in the engine's data already.

#### E36. Liquids, ions, free energy, phase change from atoms  (lane II; 6 steps of work, longest row inside 2)

- *Steps:* **STAT-10** charges in bulk, water models (2); **STAT-11** Monte Carlo of particles, free energy (2); **STAT-19** solidification, nucleation; **STAT-23** Casimir–Lifshitz force, near-field heat [= EM-26].
- *Why here:* Liquids and phase changes from atoms, water included; the attraction of bodies through the vacuum field.
- *Proof:* NIST's SPC/E energies; the Lennard-Jones coexistence curve (settles STATUS V41 (b)); a dendrite; π²ħc/240a⁴.

#### E37. Waves and compact bodies in Einstein's theory  (lane II; 6 steps of work, longest row inside 2)

- *Steps:* **GRAV-19** waves of any source; **GRAV-20** N bodies at 1PN; **GRAV-22** ringing of a hole; **GRAV-21** the binary up to merger; **GRAV-24** light from matter in curved space; **GRAV-31** other universes, inflation.
- *Not side by side:* GRAV-21 after GRAV-22.
- *Why here:* Owner's point 7 in depth.
- *Proof:* a waveform through merger against the SXS catalogue; Mω = 0.373672 − 0.088962i; Mercury's 532″ + 43″.

#### E38. Machines and circuits from their fields; antennas  (lane I; 8 steps of work, longest row inside 2)

- *Steps:* **EM-24** machines: bodies moving in their own fields (2); **EM-25** circuit elements from fields, active parts, noise (2); **EM-20** ports, energy ledger, SI front of the FDTD; **EM-21** antennas and surfaces of any shape (2); **EM-9** radiation of any source, multipoles, spectra [= OPT-31].
- *Why here:* Engineering electrodynamics on E14 and E32.
- *Proof:* the motor of `s30` with its own field; a half-wave dipole's impedance; an amplifier's noise.

#### E39. Plasma with its own light and with collisions; dispersed flow  (lane I; 5 steps of work, longest row inside 1)

- *Steps:* **FLUID-30** electromagnetic particles; **FLUID-31** MHD beyond one fluid; **FLUID-32** collisions and discharges; **FLUID-28** creeping flow of any body; **FLUID-29** particles and bubbles in a flow.
- *Why here:* Completes E18 with waves, collisions and gas discharges.
- *Proof:* Paschen's curve against `air_breakdown`; Weibel's growth; Jeffery's orbits.

#### E40. Self-gravity; nuclear applications; field theory's depth  (lane II; 6 steps of work, longest row inside 2)

- *Steps:* **GRAV-27** fast self-gravity; **GRAV-28** cosmic structure; **FIELD-21** flavour mixing; **FIELD-22** reactor diffusion and kinetics; **FIELD-23** detector signals; **FIELD-25** matter fields on a lattice.
- *Not side by side:* GRAV-28 after GRAV-27.
- *Why here:* Large systems and applications of E13, E17, E20.
- *Proof:* Zel'dovich's pancake; the inhour equation; the solar neutrino deficit; the Schwinger boson.

#### E41. Light on any body; baths; scattering in 3-D  (lane II; 5 steps of work, longest row inside 1)

- *Steps:* **OPT-21** a bench of wave elements; **OPT-22** the ray scene: free, coated, crystal bodies; **OPT-34** scattering by a body of any shape; **QUANT-34** baths from physics; **QUANT-28** one energy, any body, 3-D.
- *Why here:* Depth of the owner's points 1, 5 and 6.
- *Proof:* a glass sphere by the volume integral against `u44_mie_scattering`; a lens as one posed body; decoherence of a position by gas.

### Tier B by need

One step each. Build one when a study asks for it; nothing above waits for them.

**MECH-25** sound rays, travel times; **MECH-26** loud sound; **FLUID-24** free surfaces in 3-D; **FLUID-26** turbulence models; **FLUID-34** vortices and wings; **FLUID-36** correlations against the law; **FLUID-40** evaporation, boiling, flames; **STAT-24** a million atoms; **STAT-25** theory of liquids; **OPT-23** the ray scene: scattering faces, GPU; **OPT-25** one-way propagation; **OPT-26** Maxwell–Bloch; **OPT-27** nonlinear beams; **OPT-28** FDTD with nonlinear and active media; **OPT-29** emission near structures, light's force on atoms; **OPT-30** lenses and beams of charges, transfer matrices; **OPT-32** X-ray optics and tubes; **OPT-33** shells and clusters of spheres; **OPT-35** crossed and conical gratings; **OPT-36** photonic crystals; **QUANT-36** quantum Monte Carlo; **FIELD-24** dosimetry; **FIELD-26** partons; **FIELD-27** two nucleons; **FIELD-28** transport on the GPU; **GRAV-18** a star in time; **GRAV-23** exact fluxes in Kerr; **GRAV-25** lenses of any mass; **GRAV-26** accretion; **GRAV-29** gas under its own gravity; **GRAV-32** few bodies, long and close; **GRAV-33** oscillations of stars.

### Tier C, the last list

**MECH-28** granular matter; **FLUID-37** plasma equilibrium of a tokamak; **FLUID-39** non-Newtonian fluids; **STAT-27** polymers and colloids; **STAT-28** quantum liquids by path integrals (2) [= QUANT-38]; **OPT-38** dynamical X-ray diffraction; **OPT-39** images in the electron microscope; **OPT-40** the camera; **QUANT-37** tensor networks; **FIELD-29** hadron masses, quenched (2); **GRAV-34** initial data of Einstein's equations in 3-D; **GRAV-35** Einstein's equations in 3-D (3); **GRAV-36** star clusters by kinetics. Without a step number: anomalous skin effect, the planetary dynamo, magnetorotational instability, large combustion mechanisms.

### Why this order

1. **Contracts before solvers.** E01 and E04 fix body, motion, material, mesh. Any solver built before them is written twice.
2. **Then by the size of the hole**, measured by chapters of the course without any law: heat, elasticity, sound, flow, thermodynamics, atoms, solids and nuclei come in E05 to E12; stars, first principles and cracks near the end of the main part.
3. **A coupling follows the second of its two solvers**, never waits for a grand framework: CPL in E08 is proved on a warm wire, then used by EM-4, UNC, MECH-24.
4. **The owner's named points are not left to the end:** nuclei E07, solids E09, quantum electrodynamics E13, lattice E23, thermodynamics E03, E06, E11.
5. **Two lanes, because they share almost no code.** Lane I takes something from lane II in five batches (E06, E16, E18, E24, E26), lane II from lane I in seven (E09, E15, E17, E21, E23, E27, E29); never from the batch beside it.
6. **Risk early where much stands on it, late where nothing does.** Meshes and the cut-cell flow solver come early. Two-fluid flow, cracks, edge elements in 3-D come late.

### The owner's list of 2026-10-24

| point | state | lands |
|---|---|---|
| 1. Maxwell in time, vector diffraction, radiation of charges | done in B8 | depth: tensor media and curved surfaces E31 (OPT-19), charges with reaction E18 (EM-10), multipoles, spectra, antennas E38, any body E41 |
| 2. QED corrections, field theory | not started | E07 (Dirac's equation), E13 (trees, loops, Lamb shift, waves in time); matter fields on a lattice E40 |
| 3. Lattice QCD, nuclear physics | not started | lattice E23 (hadron masses: C); nuclei E03, E07, E17; reactors E40 |
| 4. Many bodies, solid state | not started | E05, E09, E11, E15, E19, E21, E25; depth E35 |
| 5. Open quantum systems | done, dense to d ≈ 30 | depth: E23 (OPT-17), E35 (QUANT-29), E41 (QUANT-34) |
| 6. Schrödinger in 2-D and 3-D | done | depth: two and three particles E19, scattering by any body E41 |
| 7. Two bodies in general relativity, waves, shadows | done | depth: E20, E37; mergers in 3-D: C |
| 8. Cosmology, thermodynamics, hydrodynamics | background Universe, molecular dynamics, 2-D flow done; thermodynamics proper, cycles, gas dynamics not | E03, E06, E11, E29 (thermodynamics); E04, E10, E14, E28, E33 (flow); E26 (cosmology) |
| 9. Special relativity in 3 + 1 | done | forces, rockets, 3-D worldlines E02; reactions E05 |
| 10. Everything in 2-D and 3-D, chosen plane and slice | `core.geometry` exists; `lbm`, `worldlines`, `arrivals`, `rays` (gravity), `slit` are 2-D | a rule of every step: 2-D result on a posed plane, 3-D result cut by any plane; the old gaps close in E02 (worldlines), E20 (rays), E28 and E33 (flow); slits in 3-D are already FDTD's work |
| 11. CPU and GPU, best default | backend exists | a rule: a heavy kernel registers both paths and is calibrated; processor-only steps say so |
| 12. Clean licences | holds | a rule: numpy, scipy, own code; data licences §10 |
| 13. Outside packages only in comparison tests | holds (9 comparisons) | a rule: each batch adds its comparison to `tests/external`; copyleft codes only as single runs outside the repository |
| 14. Visualisations 14.1 to 14.9 | built | not part of this plan |

`PLAN.md`'s items P2, P3, P4 and batches B10, B11 («first subsets») should point here: as written they would tick whole fields off with a few cases.

## 8. Faults found on the way (step REP)

| where | what | cure |
|---|---|---|
| `core/optics/rays.py`, `trace_scene` | air to gold at 550 nm reflects 0.1646 instead of 0.7923: the refracting face uses only the real index (my run) | refuse absorbing refracting media; cure in OPT-22 |
| `core/quantum/schrodinger_nd.py:1513`, `eigenstates` | with `maxiter=3` returns 1.55, 3.36, 4.48 for 1, 2, 2 without refusal (my run) | refuse above the tolerance |
| `core/quantum/radial.py:59`, `levels` | −2321 instead of −3200 hartree at Z = 80 (my run) | refuse now, replace in QUANT-1 |
| `core/mechanics/particle.py:435`, `fly` | a declared gate 0.4 m below the apex missed in 15 of 40 throws (my run) | event search on dense output, MECH-1 |
| `core/qcd/running.py:130`, `alpha_s` | 0.477, 0.802, 1.873 at 1.0, 0.7, 0.6 GeV, below its validity (my run) | refuse |
| `core/quantum/hydrogen.py:56, 61` | the proton's mass for every Z (He⁺ off by 4.07e-4); Z = 138 dies with a raw error (my runs) | mass from the nuclide; coded refusal |
| `core/quantum/compton.py:52`, `core/quantum/particles.py` | a photon of negative energy gets a cross-section of 1.21e-28 m² (my run) | refuse |
| `core/md/system.py:1840, 296` | a user's pair law with its own parameters stops with `KeyError 'a'` (my run); terms from outside the package cannot be cloned | terms declare their parameter names |
| `theories/models/resistance_wire.py:264` | film temperature silently clamped to 250 to 1000 K (`fluid.md`) | refuse |
| `tests/test_lbm_benchmarks.py:138` | the test pins a miss of the published bounds of DFG 2D-2 (`fluid.md`) | open until FLUID-8 decides |
| Texts that promise what is absent | `core/mechanics/__init__.py` (`constraints.py`, `contact.py`), `core/em/fdtd.py:62` (fits of real materials), `core/numerics.py:4`, `schwarzschild.py:3, 274` | correct the texts |

Duplicates (shapes, water and air, species, transfer matrices, horizons, geodesic integrators) are listed in §5 of the area files; the shared steps remove them as they pass. Published worlds keep their modules; a repair that changes a published number is recorded with the difference.

## 9. What is not built, and why

- **A module per textbook case or device** (Carnot, Kronig–Penney, Zeeman, Rutherford, press, siphon, prism polariser). After the general solvers a case is an input. The formulas stay as tests or short `theories.approx` functions.
- **A CAD kernel, a general mesher, a CFD or lens-design package.** Closed triangle surfaces are enough as input; the usual meshers (tetgen, gmsh, Triangle) are copyleft or not for commercial use (`em.md`).
- **A third method where two exist** (smoothed particles, extended elements, discontinuous Galerkin, a driven full-wave finite-element solver, a second molecular dynamics engine).
- **Large bodies of fits:** hadronic cascades, parton showers, line lists, combustion mechanisms, alloy databases, fatigue curves, parts catalogues. They can be checked only against other fits.
- **Supercomputer tasks:** dynamical quarks near physical masses, neutron-star mergers, supernovae, tokamak transport, weather. The engine refuses with the count.
- **Electronic structure beyond the ladder:** coupled clusters, GW, hybrid functionals in plane waves, pseudopotential generation.
- **Nuclear explosives:** no supercritical disassembly, compression or implosion, no metal-assembly presets. FIELD-18 covers moderated systems, shielding and published analytic benchmarks.
- **Unconfirmed theories** as part of the core. One slot for a user's metric or potential is enough.
- **More worlds, benches or lessons** in this plan. Also no rewriting of good special solvers: they become the second method.

## 10. Open choices for the owner

| choice | recommendation |
|---|---|
| How far does «complete» go now? | **E01 to E30 as the main part, then look again.** It closes every tier-A hole. E31 to E41 are worth building, but their order should follow use. |
| One lane or two? | **Two, about four steps at a time.** With one lane, take the batches in their numbers; E05, E07, E09 then delay heat and elasticity by one batch each. |
| Finite elements as the common base? | **Yes.** Elasticity cannot do without; heat, currents, cavities gain the guaranteed bound. The grid operator stays for flows, plasma and carriers. The other way (grids only) saves three steps and loses curved bodies in elasticity. |
| May old worlds change in the last digits? | **Only through REP and only with a recorded difference.** Adapters must give the same bits. Otherwise every shared step drags a review of worlds behind it. |
| New worlds meanwhile? | **None in the main part**; a proof is a script or an existing world. S22 and S23 finish what is started. |
| Compiled CPU code (Numba or a small C kernel)? | **Not yet.** The image has none. Decide on numbers after STAT-6 and FIELD-8, the first steps with scalar loops. Numba's licence is BSD to my knowledge; read it before use. |
| Data that may not be shipped | **Compact subsets with a NOTICE where the licence allows; else a download script with a checksum.** Photon and electron data EPICS: CC BY 4.0 by `field.md`'s reading. NIST's reference databases are not shipped. To be read before use: nuclear masses and decay data, ENDF/B resonances, basis sets, opacity tables, Planck and supernova files. |
| Long runs on GPU 0 | **Allow them singly, with checkpoints and a lowered power limit** (setting it is yours). Needed: 3-D critical points (hours), a turbulent channel (about 8 h by `fluid.md`), SU(3) (up to a day). |
| Neutron multiplication | **Keep the bounds of §9**: moderated systems and published benchmarks. |
| First principles for solids (QUANT-23, 24) | **Build QUANT-23 in E25, decide on 24 after it.** It is the largest quantum step, outside Landau and Lifshitz, and limited to about 30 atoms. |
| The plan's own record | **Replace P2, P3, P4, B10, B11 in `PLAN.md` by a pointer to this file** once you agree with it. |
