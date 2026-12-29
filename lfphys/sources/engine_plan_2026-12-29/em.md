# Electrodynamics (key `em`): how complete the engine is, and what to build (audit, 2026-12-29)

Read: the working tree of 2026-12-29 (code, passports, signatures; `STATUS.md` rows V22, V43, V55, V56, V60), and the steps being built (electrostatics: panels, spheres, revolution, sheets; the filament with end losses). Nothing in the tree was changed. Tags: **[seen]** read in the
code or its docstring; **[measured]** measured by me today; **[memory]** textbook knowledge or a source named from memory, not fetched: the builder reads it before a number enters the engine.

**In short.** The engine is strong where a field has a closed form or a regular grid: Maxwell in time (FDTD), fields of point charges, magnets and coils, coils with iron in 3-D, layered isotropic media, circuits. It is weak
where the *body* is the user's own and where *matter* is more than ε, µ, σ. Not there at all: currents induced in a body of any shape with their own field, thermoelectricity, anisotropic, gyrotropic and nonlinear media,
modes of waveguides and resonators, superconductors, magnetisation dynamics, charges that act on each other through the field (beams, plasma), charges in fields that change in time, radiation reaction, losses of a fast
charge in matter, semiconductor devices from physics, emission of electrons, piezo- and ferroelectrics. **26 steps in the plan (EM-1 … EM-26), 49 builder steps: 30 close the holes of the basis (4 of them the common base), 18 give depth, 1 is the frontier. More than half of them overlap with other areas' plans: table at the end of section 3.**

---

## 1. What the engine has

Depth: **W** whole (a user can put in his own body or system), **P** partial (one class of geometry or material), **B** made for one bench.

| topic | modules | dimension, method | own body? | coupling | own error estimate? | depth |
|---|---|---|---|---|---|---|
| conductors and dielectrics at rest: common part | `core.em.electrostatics` | contract `Problem`/`State`: C matrix, V or Q given, forces, field lines, reciprocity | through a solver behind it | force; no motion | yes, from the solution | W as a contract |
| — balls | `core.em.spheres` | multipoles, any number of balls | balls only | – | yes | P |
| — bodies of revolution | `core.em.axial_conductors` (being built) | boundary integral, 10-node panels, adaptive | any `profile` about one axis | axial force | yes, C to 10⁻⁸ | W in its class |
| — flat rectangles, thin wires | `core.em.panels` (being built) | Galerkin, constant density, dense, ≤ 8000 unknowns | boxes, sheets, nets; no triangles; a dielectric may not touch metal or another dielectric | force, torque | yes (fitted scale, not a bound) | P |
| — plane capacitor section | `core.em.plane_section` | finite volumes, 2-D | plates + one sheet | – | yes (coarse grid) | B |
| current in a sheet | `core.em.conducting_sheet` (being built) | finite differences, 2-D, uniform σ | electrodes on one rectangle | no heat | yes (step 2h) | B |
| magnets, coils, wires: field, forces, lines | `core.em.magnetic_field`, `induction`, `geomagnetic` | closed forms and quadrature, 3-D | filaments, coils, cuboids, cylinders, spheres; a table `FieldMap` | forces on bodies | quadrature's | W without iron |
| coils with iron and magnets | `core.em.magnetostatics` | finite integration, scalar potential, tensor grid, Newton, multigrid; 3-D | boxes exact, curved bodies staircased (1st order); coils and magnets only along grid axes; a magnet may not touch nonlinear iron | `pull` across a plane only | box bracket; Richardson by the caller | P |
| magnet material | `theories.models.permanent_magnet` | cells on the demagnetisation curve | cuboid bars | forces | cells | P |
| iron with hysteresis | `theories.models.iron_core` | energy-based pinning cells; one flux path | one core, one direction | circuit | fitted band | B (the law itself is general) |
| induction | `core.em.induction`, `approx.induction_circuit`, `approx.dc_motor` | rigid magnet + coil, one coordinate; wall drag at µ₀σvw ≪ 1 | coaxial wall, ring | circuit + one coordinate | yes | P |
| Maxwell in time | `core.em.fdtd*` | Yee, 2-D and 3-D, CPML, Bloch, TF/SF, Drude/Lorentz/Debye, wires, lumped elements, near-to-far; CPU/GPU (256³: 6.5 ms a step, `fdtd.py:603`) | shapes by signed distance, masks | lumped circuit; no force, no heat, no moving charge | no (known order; run twice) | W for linear isotropic media |
| exact scattering | `core.optics.mie*`, `cylinder`, `core.em.slit`, `core.optics.gratings` | series, modal, RCWA | sphere, cylinder, slits, 1-D gratings | – | yes | W in each class |
| layers | `core.optics.interfaces`, `thin_films`, `beam_reflection` | transfer matrices, isotropic, µ = 1 | any stack | Joule heat | exact | W for isotropic |
| fields and radiation of charges | `core.em.charges` | Liénard–Wiechert, synchrotron, Schott; the worldline is given | any worldline | none | yes | W as a field; no spectrum of an arbitrary path |
| path of one charge | `core.em.charge_orbit`, `core.spin_transport` | DOP853 in static E(r), B(r) | any static field | none | rtol | P |
| lines, wires | `approx.tline`, `approx.thin_wires` | telegrapher + vector fitting; Laplace-domain moment method | two-wire and coax; `WireMoM` takes any polyline but gives neither impedance nor pattern | circuit | yes | P |
| circuits | `approx.circuits*` | MNA, TR-BDF2, DC, AC, periodic, energy ledger | any netlist | filament, resistors heat themselves; motor, magnet | step control | W as a solver |
| devices | `models.circuit_devices`, `circuit_parts`, `cell`, `resistance_wire`, `instruments_electric`, `free_electrons` | data-sheet models | diode, MOSFET, lamp, ferrite transformer, resistor, capacitors, one cell | per device | bands | P: no bipolar transistor, controlled source, amplifier, light-emitting or light-sensitive part |
| air's limit | `models.air_breakdown`, `insulator_leakage` (being built) | onset integral on any solved field | any `State` | – | band | P: when it starts, not what follows |
| material data | `core.data`, `core.data_alloys`, `core.optics.materials` | optical n, κ of glasses, Au, Ag, Al; ρ of Cu, brass, constantan, W; N87; AlNiCo, ferrite, NdFeB; one steel loop | – | – | sources | P: **no table of static ε_r at all**, no B(H) table material, no σ of Al, Fe, Si, water |

How good it is: checks and refusals are exemplary (closed forms, second methods, reviews). Three things keep a researcher from using it as a general engine:

1. **Every solver has its own bodies, grids and units.** `Sphere` exists in six modules and `Box` in four, with four protocols (`sdf` → (d, n); `distance`; `contains(X, Y, Z)`; ray hits). A body made for FDTD cannot be given to the
   magnetostatics or to the electrostatics. FDTD runs in normalised units, all else in SI.
2. **Fields do not flow between solvers.** `magnetic_field.FieldMap.from_solution` is the only bridge. An FDTD or an electrostatic field cannot be handed to the orbit solver with its time dependence, a loss cannot be handed to
   a heat equation (there is none in the tree: no volume conduction solver was found).
3. **Errors** are the solver's own only in the new electrostatics, slit, Mie and light-guide modules. FDTD and magnetostatics leave the convergence study to the caller.

---

## 2. Gaps

Search: `grep -ri` over `stage/lfphys/lfphys` for the words named; «0» = no file.

### Tier A — a class of phenomena of the standard course cannot be computed

| # | missing | evidence | why it matters | closed by |
|---|---|---|---|---|
| A1 | induced currents in an extended conductor with their own field: skin effect in a body, shielding, braking at any speed, induction motor, induction heating | only special cases: `tline` (round wire, tube), `iron_core.eddy_skin_factor` (sheet), `induction.wall_drag` refuses the reaction («µ₀σvw ≪ 1»); `magnetostatics`: «no eddy currents» | LL8 ch. VII entire | EM-3, EM-18 |
| A2 | thermoelectric, thermomagnetic, galvanomagnetic phenomena in a body; Joule heat with conduction | «Seebeck», «Peltier» 0; Hall only as V = R_H I B/d (`free_electrons.py:401`); no volume heat solver | LL8 §25–27 | EM-4 |
| A3 | anisotropic and gyrotropic media: crystals, Faraday and Kerr magneto-optics, magnetised plasma, ferrites, optical activity | «gyrotrop», «birefring», «uniaxial», «chiral» 0; FDTD, layers, gratings: «isotropic» in every validity | LL8 ch. XI, §101, §104 | EM-6, EM-7 |
| A4 | modes of waveguides and resonators: cut-off, fields, losses, Q | «resonator», «eigenmode», «quality factor», «surface impedance» 0; `slit` has guide modes inside a slit; FDTD can ring a box, but nothing returns a mode or a Q | LL8 §90–91, Feynman II 23–24, Jackson ch. 8 | EM-8 |
| A5 | nonlinear media: harmonics, mixing, Kerr self-action, solitons | «second harmonic», «chi3» 0; FDTD (V43 f) «not modelled: … nonlinearity» | LL8 ch. XIII | EM-13 |
| A6 | charges in time-dependent fields; radiation reaction; drifts; accelerators | `charge_orbit`: «no time-dependent fields», «no radiation»; V43 (n); «adiabatic invariant», «betatron» 0 | LL2 ch. 3, §75–76 | EM-10 |
| A7 | charges and field together: space charge, beams, plasma waves, Landau damping | «particle-in-cell», «Vlasov», «Landau damping», «Child» 0; «space charge» only as «not in it» | the self-consistent problem itself: Maxwell + Lorentz | EM-12 |
| A8 | a fast charge in matter: Cherenkov, transition radiation, ionisation loss | «Cherenkov», «transition radiation», «stopping power» 0 | LL8 ch. XIV | EM-11 |
| A9 | superconductors: Meissner, penetration depth, fluxoid, critical state, vortices, Josephson | «London», «Meissner», «Josephson» 0; «superconducting» only as a wall b·n = 0 and as a photon detector | LL8 ch. VI | EM-14 |
| A10 | magnetisation as a dynamic variable: domains, walls, resonance, ferrimagnets | «ferrimagnet», «gyromagnet», «Landau–Lifshitz» (the equation) 0; `iron_core` is a scalar B(H) with history | LL8 ch. V | EM-15 |
| A11 | semiconductor devices from the physics: junction, transistor, MOS, solar cell, LED | «drift-diffusion», «solar cell», «photodiode», «bipolar» 0; diode and MOSFET are data-sheet fits | the «devices» half of circuits | EM-16 |
| A12 | emission of electrons, contact potential; the current through a gas after the onset | «thermionic», «work function», «Townsend», «photoelectric» 0 | LL8 §23; tubes, X-ray tubes, discharges | EM-17 |
| A13 | piezo-, pyro- and ferroelectrics | «piezo», «ferroelectr» 0 | LL8 §13, §17–19 | EM-23 |

### Tier B — computed only in special cases

| # | missing depth | evidence | closed by |
|---|---|---|---|
| B1 | a body of any shape and one mesh for all | «tetrahed», «Delaunay», «finite element» 0; section 1 above | EM-1 |
| B2 | ∇·(κ∇u) with any κ(x, u, ∇u), dielectrics that touch, volume charge, screening | `panels` refuses touching dielectrics; `plane_section` one sheet; «Poisson–Boltzmann» 0 | EM-2 |
| B3 | media as data: poles from measured n, κ; Kramers–Kronig; static ε_r table; mixtures | «Kramers» 1 file, a capacitor's absorption; an FDTD world cannot take `optics.materials`' gold | EM-5 |
| B4 | radiation of a given current system, multipoles, spectrum of any path, undulator | `charges` sums point charges; spectrum only for a circle; «multipole» only zonal B harmonics (`magnetic_field.Near`) | EM-9 |
| B5 | 3-D vector problems: coils in any pose, curved iron, eddy currents | windings only «around a grid axis»; curved parts 1st order | EM-18 |
| B6 | iron: magnet touching iron, hysteresis in the field, laminations, force on any body | `magnetostatics.py:924` refuses, `:1177` force only across an empty layer; V56 idealisations | EM-19 |
| B7 | FDTD: curved metal 1st order, dispersive bodies staircased, no polarisation energy, no force, no ports | V43 (a), (b), (c), (i) | EM-20 (and EM-7 for b) |
| B8 | antennas and scatterers of any shape: impedance, pattern, gain | `WireMoM` serves two benches | EM-21 |
| B9 | force density, stress and energy in matter; moving media | stress only in vacuum round a body; «Fizeau», «homopolar» 0 | EM-22 |
| B10 | bodies that move in the fields they make: motors, levitation, relays, MEMS | one coordinate (`move`, `MagnetCoil`, `MotorElement`) | EM-24 |
| B11 | circuits: elements from a field solution, controlled sources, amplifiers, noise, temperatures, S-parameters | «op-amp», «S-parameter», «bipolar» 0; `johnson_*` are single formulas | EM-25 |

### Tier C
Casimir–Lifshitz forces and near-field heat (EM-26). Anomalous skin effect, metamaterial homogenisation, free-electron laser gain, Mattis–Bardeen conductivity, Landau–Lifshitz–Bloch: by need, after the A steps.

### Coverage by the course (Landau–Lifshitz; chapter list [memory])

| chapter | now | after the plan |
|---|---|---|
| LL2 3–5 charges, field equations, constant fields | most; no time-dependent motion | whole (EM-9, 10) |
| LL2 6–9 waves, radiation, reaction | fields yes; multipoles, spectra, reaction no | whole (EM-9, 10) |
| LL8 I–II conductors, dielectrics | I nearly whole; II: linear only, no strictions, no ferroelectrics | whole (EM-2, 22, 23) |
| LL8 III steady current | one flat sheet | whole (EM-4) |
| LL8 IV–V magnetic field, ferro- and antiferromagnetism | IV good; V a scalar loop | IV whole, V micromagnetics; exchange theory belongs to solid state |
| LL8 VI superconductivity | none | London, critical state, GL (EM-14) |
| LL8 VII quasi-static field | wires, sheets, rings | whole (EM-3, 18) |
| LL8 VIII magnetohydrodynamics | none | **not here**: fluids/plasma area; EM-3 gives it the induction equation at a given flow |
| LL8 IX–X waves, propagation | good for isotropic media | whole (EM-5, 8) |
| LL8 XI–XII anisotropic, spatial dispersion | none | XI whole, optical activity (EM-6, 7); Lindhard's function: solid state |
| LL8 XIII nonlinear optics | none | whole in classical terms (EM-13) |
| LL8 XIV fast particles | none | EM-11 |
| LL8 XV–XVI scattering, X-rays in crystals | sphere, cylinder | any body (EM-21); X-ray diffraction: optics / solid state |

---

## 3. Steps, in the order I would build them

Three lines can run side by side after EM-1: **M** (matter at rest and slow: 2, 3, 4, 14, 18, 19), **W** (waves: 5, 6, 7, 8, 13, 20), **Q** (charges: 9, 10, 11, 12, 16, 17). EM-5, 6, 9, 10 and 15 need no other step and can start at once.
Every step also carries: the `ABOUT` passport, refusal codes, texts, the README and LAYERS rows. A step of size n is n builder steps, split as named.

### EM-1. One library of bodies, one mesh — tier B (base of A1, A2, A9, A11, A13), size 2
- **Computes.** (a) `core.shapes`: bodies as a signed distance with normals, volume and area where known: ball, box, cylinder, cone, torus, ellipsoid, polygon extruded or revolved, tube along a path, a closed triangulated surface
  (inside by the winding number); move, turn, unite, cut, intersect. (b) `core.mesh`: conforming simplex meshes of several bodies and the space round them in the plane, in the half-plane (ρ, z) and in 3-D, with a size function; local refinement by bisection; the surface triangles by body.
- **Method.** Plane: points on the outlines by arc length, `scipy.spatial.Delaunay`, Ruppert's refinement with outlines enforced. Space: isosurface stuffing (Labelle and Shewchuk 2007) on a graded body-centred lattice, nodes snapped to edges and corners of polyhedra; several bodies by the same cuts taken in order.
- **Reuse.** `fdtd_geometry`'s signed distances move here unchanged and stay importable from there; `magnetostatics.Box/Sphere/Ring/Cylinder`, `panels.box`, `axial_conductors.profile` get `from_shape`.
- **Checks.** Volume and area against closed forms, second order; every inner face shared by two cells, Euler's number; least dihedral angle reported and refused below a bound; 200 random unions and cuts without a hole. **[measured]** Delaunay in the engine's image: 27 648 points, 165 000 tetrahedra in 1.7 s on one CPU.
- **Risk.** Sharp edges in 3-D where three bodies meet (the method promises angles for smooth surfaces only): then box-shaped parts take a lattice aligned with their faces. No CAD files.
- **Shared** with heat, elasticity, diffusion, Schrödinger in odd shapes: build once, whoever is first.

### EM-2. The scalar elliptic problem in any body: ∇·(κ ∇u) = −f — tier B (base), size 2
- **Computes.** Potentials, fluxes, capacitance and conductance matrices, energies, forces, for κ a scalar or a tensor, of the place and of u or |∇u|; volume and surface charge; floating conductors; periodic cells; open space. One operator for electrostatics, steady currents, heat, diffusion, scalar magnetostatics; nonlinear f(u): Poisson–Boltzmann, a depletion layer.
- **Modules.** `core.fem` (elements P1 and P2 in 2-D, (ρ, z), 3-D; assembly; Newton with line search on the convex energy; own smoothed-aggregation multigrid with CG; SuperLU for small problems); `core.em.field_problem.FieldProblem`, an implementation of `electrostatics.Problem`.
- **Error.** Equilibrated fluxes on node patches (Prager–Synge; Braess and Schöberl 2008): a guaranteed bound of the energy error, so C between two bounds, and the map that drives refinement. This is the pattern for every later solver.
- **Open space.** Kelvin's inversion of the outside of a ball (exact for ∇² in 3-D), a mapped shell in 2-D.
- **Replaces / checks.** `plane_section` becomes a thin call; `magnetostatics._Multigrid` may use the new one; checks `axial_conductors` and `panels` (and they check it).
- **Checks.** Coaxial and concentric bodies, a dielectric ball in a field, the cube 0.6606782·4πε₀a, two balls (`spheres`), a dielectric lying on metal (`axial_conductors`), a slab half-way in, corner r^(2/3) with adaptive order, Gouy–Chapman's layer, `check_contract` of `tests/_electrostatic_states.py`.
- **Cost [measured]**, one CPU, SuperLU in the image: 6 750 nodes 0.4 s, 11 664 nodes 1.8 s, 27 648 nodes 9.4 s (14.6 M entries). Beyond about 10⁵ nodes in 3-D only multigrid.
- **Risk.** Multigrid of one's own at jumps of κ by 10⁶; fall-back: conductors as constraints, not as large κ.

### EM-3. Induced currents in the plane and round an axis — tier A (A1), size 2
- **Computes.** ∇·(ν∇A) = σ(∂A/∂t + v·∇A + u_k) − J_s for A_z, u_k the voltage per length of conductor k, the same for ρA_φ; solid and stranded conductors with I_k = ∫J dS and their circuit; ν(B). (a) harmonic: impedance matrix R(ω), L(ω), losses, screening factor, mean and pulsating force; (b) in time, with moving parts (translation, rotation with a sliding air gap), nonlinear iron, coupled to `approx.circuits` as a `Device`.
- **Modules.** `core.em.eddy2d` (`Harmonic`, `Transient`) on `core.fem`; `approx.eddy_limits` (thin skin, thin sheet, no reaction) with their measured differences.
- **Replaces / checks.** `induction.wall_drag`, `ring_resistance`, `ring_inductance`, `iron_core.eddy_skin_factor`, `tline.wire_internal_impedance` become limits it is tested against. Closes V56 (i): the promised leakage test in a 2-D limit by an independent solver.
- **Checks.** Round wire and tube (Schelkunoff), lamination, a ball and a cylinder in an alternating field, two parallel bars (proximity), decay of a field in a slab (erfc series), a wire over a thin moving sheet: drag/lift = w/v, w = 2/(µ₀σh); second method: filaments with `maxwell_loops`; energy: supplied = heat + stored + work.
- **Data.** σ and its temperature law for Al, Fe, brass, stainless steel, Hg, sea water (makers' sheets, CRC-type tables: to be fetched). A measured case: TEAM workshop problems 30 (induction motor) and 28 (levitation) [memory].
- **Risk.** Skin depth far below the body: graded layers, or a surface impedance with its error stated; cell Péclet number at high speed: refuse or upwind.

### EM-4. Steady currents with heat: resistance, Joule heat, Hall, Seebeck, Peltier, Thomson — tier A (A2), size 2
- **Computes.** (a) ∇·J = 0, J = σ(T)(−∇φ − S∇T), and ∇·(−k∇T + TS J + φJ) = 0, solved together in 2-D, (ρ, z), 3-D; electrodes, contact resistances (electric and thermal), radiation and convection as boundary laws; transient heat. (b) σ, S, k as tensors of B with Onsager's σ_ik(B) = σ_ki(−B); a moving conductor, σ(E + v × B).
- **Modules.** `core.em.conduction` (`Conduction`), on `core.fem`; data in `core.data_thermoelectric`.
- **Replaces / checks.** `conducting_sheet` (a layer of the plane), `resistance_wire`'s end losses, the new filament's profile (a 1-D second method), `free_electrons.hall_voltage` (the long strip).
- **Checks.** Holm's constriction ρ/2a, van der Pauw's relation for any lamina, Corbino's disc, the Hall bar's geometry factor (conformal map), Kohlrausch T_max² = T_end² + U²/4L, Peltier's largest cooling ½ZT_c², a couple's efficiency; heat balance to rounding.
- **Data.** Thermocouple reference functions (NIST monograph 175, public), a Bi₂Te₃ reference material (NIST SRM 3451) [memory]; k(T), σ(T) of metals.
- **Needs.** EM-2; the heat area should own the boundary laws of convection. **Risk.** Small: the equations are elliptic and mild.

### EM-5. Media as data and models — tier B, size 1
- **Computes.** `core.em.media`: a passive pole model (Drude, Lorentz, Debye, critical points) fitted to a table n, κ with the error over the band stated; Kramers–Kronig and the sum rule ∫ω Im ε dω = πω_p²/2 as a test of any table; Drude's tensor in a magnetic field; a material with static ε_r(T), σ, loss. `approx.mixtures`: Clausius–Mossotti, Maxwell Garnett, Bruggeman, with Hashin and Shtrikman's bounds.
- **Reuse.** `tline.vector_fit` (moved to `core.numerics`), `optics.materials`, `fdtd.Medium`: gold for FDTD by its name.
- **Checks.** The fit against the table; causality of every shipped model; mixtures against a periodic cell of EM-2; water's Debye relaxation against measured ε(f).
- **Data.** Static ε_r and loss of common solids and liquids (NIST circulars 514 and 589 [memory], public domain); water. **Risk.** Measured tables that violate Kramers–Kronig outside their band: report, do not mend.

### EM-6. Plane waves in tensor media and layers of them — tier A (A3), size 1
- **Computes.** The four waves of a direction in a medium with tensors ε, µ and magnetoelectric terms (optical activity): indices, polarisations, ray directions, optic axes; layers by Berreman's 4 × 4 system dΨ/dz = ik₀ΔΨ in scattering-matrix form: r and t as 2 × 2 matrices, fields inside, Joule balance.
- **Modules.** `core.optics.tensor_stack`; presets: uniaxial, biaxial, magnetised plasma, magneto-optic, chiral. Crystal data for calcite, quartz, MgF₂ (e ray), LiNbO₃, KDP by `core.data`.
- **Reuse / checks.** `interfaces.stack` in the isotropic limit to 10⁻¹²; `polarization` for what follows; wave plate, Brewster in a uniaxial crystal, Faraday's rotation, internal conical refraction, R(B) = Rᵀ(−B), energy.
- **Shared** with optics (crystal rays, wave plates): that area takes this module and builds rays on it. **Risk.** Degenerate waves (optic axis): subspaces, not single eigenvectors.

### EM-7. FDTD with tensor media — tier A (A3), size 2
- **Computes.** (a) D-based update with a symmetric ε⁻¹ on the staggered nodes (Werner and Cary 2007) and the full averaged tensor at surfaces (Farjadpour 2006, Kottke 2008): crystals, and second order for curved dielectrics; layers absorbing D; (b) gyrotropic poles: P″ + γP′ + ω₀²P + ω_c × P′ = sE (magnetised plasma, magneto-optics), and the linearised precession of M (ferrite, Polder's tensor).
- **Where.** `core.em.fdtd` itself, both devices, bit for bit as now; isotropic runs unchanged to the bit.
- **Checks.** EM-6 for a slab at any orientation and angle; o and e indices; Faraday's angle; whistler dispersion; discrete energy conserved (the operator stays symmetric); the ε = 6 cylinder TE becomes second order (`test_te_high_contrast_cylinder_is_first_order_gpu` turns round). Closes V43 (b), part of (f).
- **Needs.** EM-6 as reference. **Risk.** Late instability where tensors differ between neighbours: the symmetric form has a proof only without poles; test 10⁶ steps.

### EM-8. Waveguides and resonators — tier A (A4), size 2
- **Computes.** (a) Closed forms: TE, TM, TEM of rectangular, circular and coaxial guides; step-index fibre and slab (exact hybrid modes); losses from the walls' surface impedance; boxes, cylinders, balls with Q. (b) Any section with any dielectric in it: edge elements for the transverse and nodal ones for the longitudinal field, β(ω); any cavity: ∇×µ⁻¹∇×E = ω²εE round an axis on `core.fem`, in 3-D on the Yee grid's own curl–curl (its modes are the exact discrete ones of `fdtd`); Q, R/Q, leakage through an absorbing layer.
- **Modules.** `core.em.waveguides`, `core.em.resonators`; `approx`: weakly guiding fibre, Slater's perturbation.
- **Checks.** (a) against (b); (b) against an FDTD ring-down; `slit`'s guide modes; `light_guide`'s ray limit at large V; `tline.coax` as TEM; orthogonality, energy and group velocity.
- **Needs.** EM-1, EM-2. **Risk.** Spurious modes: edge elements remove them, the null space ω = 0 is projected out by the discrete gradient.

### EM-9. Radiation of given sources; multipoles; spectra of any path — tier B, size 1
- **Computes.** `core.em.radiation`: static and radiating multipole moments of any ρ, J (vector spherical harmonics, every order, exact outside the source), near and far fields, power and pattern; Jefimenko's integrals for ρ(t), J(t); d²I/dω dΩ of one or many `Worldline`s with coherent sums; undulator and wiggler. `approx`: electric dipole, magnetic dipole, quadrupole, with the measured difference from the exact sum.
- **Checks.** Larmor, Schott's harmonics, F(x) of `charges`, a half-wave dipole (73.1 Ω, 1.64), a rotating quadrupole, λ = λ_u(1 + K²/2 + γ²θ²)/2γ², FDTD's near-to-far box.
- **Risk.** Small; phases at γ > 10⁴ need the difference form 1 − n·β.

### EM-10. Charges in any field, with radiation reaction — tier A (A6), size 2
- **Computes.** (a) dp/dt = q(E + v × B) + F_rad in E(r, t), B(r, t) from any source of the engine (a common protocol `field(r, t)` with adapters for `magnetic_field`, `electrostatics.State`, `charges`, FDTD, resonator modes); F_rad after Landau and Lifshitz (LL2 §76); one path (DOP853 with events, as now) or 10⁶ in a batch (volume-preserving step, GPU). (b) `approx.beam_optics`: transfer matrices of any static or RF field from traced rays, Twiss functions, strong focusing, aberrations; `approx.guiding_centre`: drifts, mirror, adiabatic invariants.
- **Where.** `charge_orbit` is extended, not doubled; `spin_transport.charge_motion` stays the second method.
- **Checks.** Exact motion in a plane wave with and without reaction (Di Piazza 2008), energy lost = `lienard_power` integrated, cyclotron spiral, synchrotron damping time, betatron 2 : 1, mirror, E × B and gradient drifts; canonical momentum. Closes V43 (n).
- **Risk.** Reaction outside F_rad ≪ F: refuse by χ and by the force's ratio.

### EM-11. A fast charge in matter — tier A (A8), size 1
- **Computes.** `core.em.fast_charge`: the field of a charge moving uniformly in ε(ω) (Fermi), the loss per path beyond a radius a with the density effect, Cherenkov's spectrum and angle (Frank and Tamm), transition radiation at a plane and a foil for any ε. `models.stopping`: Bethe's formula with PDG's constants, straggling, multiple scattering (hand over to the nuclear/particle area if it wants them).
- **Checks.** Energy flux through a cylinder = work of the field on the charge; the vacuum limit (`heaviside_field`); γ-proportional transition radiation; a moving source in FDTD (EM-12's deposit); PDG tables. **Needs.** EM-5.

### EM-12. Charges and field together: particle-in-cell — tier A (A7), size 3
- **Computes.** Vlasov–Maxwell by macroparticles: (a) electrostatic in 1-D, 2-D, 3-D, periodic or with electrodes of any shape (FFT, or EM-2's operator), emission from a cathode; (b) electromagnetic on `fdtd`'s grid with a charge-conserving current (Esirkepov 2001), relativistic; GPU; (c) collisions with a gas and between charges (Monte Carlo), energy and momentum ledgers.
- **Modules.** `core.em.pic`; the deposit is offered to EM-11 and EM-20 as a moving source.
- **Checks.** ω_p; Bohm–Gross and Landau's damping (kλ_D = 0.5: ω = 1.4156 ω_p, γ = −0.1533 ω_p); two-stream and Weibel growth; Child–Langmuir (4ε₀/9)√(2e/m)V^{3/2}/d²; spreading of a round beam; Gauss's law to rounding; second method: a 1-D Vlasov grid solver in the tests.
- **Shared** with the plasma area: one code. **Risk.** Noise and grid heating: λ_D/dx refused below a bound; runs of minutes on GPU 0, no days.

### EM-13. Nonlinear media — tier A (A5), size 2
- **Computes.** (a) FDTD: D = ε₀(ε·E + χ²:EE + χ³⋮EEE) + Raman, saturable absorption, solved per node; energy with the nonlinear terms. (b) `approx.nonlinear_waves`: coupled envelopes (second harmonic, sum, difference, parametric gain, with depletion), the nonlinear Schrödinger equation (split step: solitons, self-focusing, modulation instability); each beside (a) with its measured difference.
- **Checks.** Manley–Rowe; tanh² and sinc² of the second harmonic, quasi-phase-matching; phase n₂Ik₀L; the soliton's shape; critical power of self-focusing; third harmonic's scaling.
- **Data.** Sellmeier and d_ik of LiNbO₃, KDP, BBO; n₂ of fused silica [memory: to be fetched]. **Needs.** EM-7 for crystals, EM-5. **Risk.** Harmonics need fine grids: refuse by cells per shortest wavelength.

### EM-14. Superconductors — tier A (A9), size 2
- **Computes.** (a) `core.em.superconductors`: London's equation λ²∇×∇×H + H = 0 in any body with fluxoid quantisation in holes; the two-fluid σ(ω); the critical state as E = E_c(J/J_c(B))ⁿ in EM-3's solver: field cooling, trapped flux, levitation, alternating-current loss. (b) `core.em.ginzburg_landau`: time-dependent Ginzburg–Landau in 2-D and 3-D with gauge links (GPU): H_c1, H_c2, H_c3, vortex lattice, flux flow; the Josephson junction as a circuit element (resistive–capacitive shunt), SQUID, Shapiro's steps.
- **Checks.** Slab cosh(x/λ)/cosh(a/λ); ball 1 − 3(λ/R)coth(R/λ) + 3(λ/R)²; Bean's slab, Norris' strip; β_A = 1.1596, H_c3 = 1.695 H_c2; Φ₀ in a ring; the junction's I(V) in the overdamped limit; `iron`-free limits against `magnetostatics` with b·n = 0.
- **Data.** λ, ξ, T_c, H_c of Al, Pb, Nb, NbTi, YBCO. **Layer.** London and GL are models of matter: decide «core» by LAYERS §1 with the validity (near T_c) stated. **Needs.** EM-2, EM-3; 3-D bodies after EM-18.

### EM-15. Magnetisation: micromagnetics, resonance, ferrimagnets — tier A (A10), size 2
- **Computes.** `core.em.micromagnetics`: ṁ = −γm × H_eff + αm × ṁ with exchange, uniaxial and cubic anisotropy, the field of the body (Newell's tensor by FFT, GPU), an applied field, thermal noise (Brown), optionally spin-transfer torque; energy minimisation and loops; small-signal: ferromagnetic resonance, spin waves; two sublattices with their exchange (ferrimagnet, antiferromagnet). `approx`: Stoner–Wohlfarth, Kittel's formulas, Bloch wall π√(A/K), 4√(AK).
- **Checks.** NIST's muMAG standard problems 1–5 (public); Kittel; Walker's limit; energy never rises without a drive; `magnetic_field.cuboid_B` for a uniform block.
- **Gives** EM-7 Polder's tensor from material constants (YIG), and a base for `iron_core`'s cells. **Needs.** Nothing. **Risk.** Size: 10⁷ cells of 5 nm is a micrometre; a bulk magnet stays with `iron_core` and `permanent_magnet`.

### EM-16. Semiconductor devices from the equations — tier A (A11), size 2
- **Computes.** `core.em.semiconductor`: Poisson with electron and hole continuity, Scharfetter–Gummel fluxes, Boltzmann and Fermi–Dirac statistics, Shockley–Read–Hall, Auger and radiative recombination, light as generation; 1-D and 2-D; steady, small-signal, transient; contacts ohmic, Schottky, gate. p–n junction, bipolar transistor, MOS, solar cell, photodiode, LED.
- **Checks.** Built-in voltage, depletion width, Shockley's exponential, high injection; MOS C(V); conservation of current to rounding; the detailed balance limit; `circuit_devices.Diode` fitted to the computed curve. Second method: a boundary-value solver in 1-D.
- **Data.** Silicon's n_i(T), mobilities, lifetimes (from the solid-state area or by published fits). **Needs.** EM-1, EM-2; solid state. **Risk.** 10¹⁵ range of densities: Gummel first, then Newton in scaled variables.

### EM-17. Electrons leaving a metal; a gas that conducts — tier A (A12), size 1
- **Computes.** `models.emission`: work functions and contact potentials, Richardson–Dushman with Schottky's lowering, Fowler–Nordheim, photoemission (Einstein, Fowler's temperature law), secondary emission; a vacuum diode and triode as circuit elements with Child–Langmuir and Langmuir's retarding branch. `models.gas_discharge`: Townsend's α(E/p), secondary electrons, Paschen's curve *derived*, the Townsend discharge's I(V), ion mobility and recombination.
- **Reuse / checks.** `quantum.transfer` for the triangular barrier; EM-12 for the diode with space charge; `air_breakdown.paschen` against the derived curve; its onset integral K.
- **Data.** Work functions, α/p of air and noble gases (published tables). **Not here:** arcs, streamers in space, glow structure: C, plasma area.

### EM-18. The vector problem in 3-D: edge elements — tier B (3-D half of A1), size 3
- **Computes.** ∇×(ν∇×A) + σ(∂A/∂t + ∇φ − v × ∇×A) = J_s in any bodies: static, harmonic, in time; coils of any shape and pose as `magnetic_field` sources (their field in closed form, so no mesh in the coil) with the reaction field in iron by a total potential there; inductances, losses, screening, eddy-current testing.
- **Modules.** `core.fem` gains edge and face elements and the auxiliary-space preconditioner (Hiptmair and Xu 2007) on EM-2's multigrid; `core.em.quasistatic3d`.
- **Why the preconditioner is a must [measured].** SuperLU in the image, complex edge systems on one CPU: 23 919 unknowns 22 s, 1.0 GB peak; 46 955 unknowns 69 s, 2.5 GB; the next size, a third more points, broke 4 GB. A useful 3-D model has 10⁵–10⁶.
- **Split.** (1) elements, static, uniform µ; (2) preconditioner, harmonic; (3) time, motion, terminals.
- **Checks.** EM-3 for round and long bodies; a ball in an alternating field; `magnetostatics` on LD's core; `Coil` and `Magnet` fields; reciprocity; TEAM problem 7 (plate with a hole, measured B) [memory]. Error: residual estimator, and for statics the bracket A against scalar potential (EM-2), which bounds the energy from both sides.
- **Risk.** The largest of the plan: the preconditioner in non-conducting regions (a small regularisation, its effect measured). If it fails: the same equations on `magnetostatics`' tensor grid, where its geometric multigrid is the auxiliary solver.

### EM-19. Iron and magnets in the field solvers — tier B, size 2
- **Computes.** (a) B(H) from a table (monotone, extrapolated to saturation) and a library of steels; anisotropy and laminations by homogenisation with a stacking factor; magnets with their demagnetisation curve in contact with iron. (b) the energy-based hysteresis of `iron_core` as a vector law at every point, with losses; force and torque on any body by stress in a shell round it and by virtual work, the two compared.
- **Where.** Laws in `models.magnetic_materials`, used by EM-3, EM-18 and `magnetostatics` (its refusal at line 924 goes).
- **Checks.** The one-path core reproduces `iron_core`; TEAM 13 and 20 (steel plates; force) [memory]; `permanent_magnet`'s bars; closed loops: loss = ∮H dB. **Data.** Makers' B(H) and loss sheets (one or two steels, soft iron, cobalt iron). **Risk.** Vector hysteresis in Newton: convex per step in the energy form, so a minimisation.

### EM-20. FDTD: curved metal, ports, forces, energy, SI — tier B, size 2
- **Computes.** (a) conformal metal (Dey and Mittra, with the step kept by enlarged cells), fill fractions for dispersive and conducting bodies, thin sheets, surface impedance; the poles' energies and Poynting's balance in lossy media; (b) ports with modes of EM-8, S-parameters; Maxwell's stress averaged over a period: force and torque on a body; absorbed power as a map for a heat solver; `field(r, t)` for EM-10; an SI front end `core.em.maxwell` that takes EM-1's bodies and EM-5's materials, runs two grids and returns values with an error.
- **Checks.** `cylinder` and `mie` (second order; radiation pressure Q_pr from `mie.efficiencies`), a cavity's modes, a matched guide, a line's `tline` S-matrix. Closes V43 (a), (c), (h), (i). **Needs.** EM-7, EM-8.

### EM-21. Surfaces of any shape: statics, antennas, scattering — tier B, size 3
- **Computes.** (1) triangles for electrostatics: any conductor and touching dielectrics, behind the `Problem` contract; (2) Rao–Wilton–Glisson elements for metal, electric and combined field equations; wires joined to surfaces; feeds: impedance, currents, pattern, gain, efficiency, coupling, arrays, over a ground; (3) homogeneous dielectric bodies (PMCHWT); scattering cross-sections.
- **Modules.** `core.em.surface_charge`, `core.em.antennas`. **Replaces / checks.** `WireMoM` becomes the wire part; `panels` stays (its closed-form rectangles are more exact on boxes) and is checked by it; `mie`, FDTD, EM-9.
- **Cost.** Dense: 20 000 complex unknowns are 6.4 GB in double precision: GPU 0 at its limit; beyond that refused. **Checks.** Half-wave and folded dipole, loop, ball at and off its inner resonances, two spheres, a measured Yagi–Uda (NBS technical note 688, public [memory]). **Risk.** Low-frequency breakdown: loop–star basis, or refuse below ka.

### EM-22. Energy, stress and force in matter; media in motion — tier B, size 2
- **Computes.** `core.em.matter`: (a) thermodynamics of fields in linear and nonlinear matter; the stress tensor of fluids and solids with ρ∂ε/∂ρ and photoelastic terms; force densities of Helmholtz and Kelvin and what a body as a whole feels (the same), pressure in a dielectric liquid, its rise between plates, strictions as a load for the elasticity solver; force of light on a ball (from Mie's coefficients) and on small particles. (b) Minkowski's relations for a moving medium, reflection from and drag in it (Fizeau), Röntgen's and Wilson's experiments, unipolar induction; Abraham's and Minkowski's momentum with what each predicts.
- **Checks.** Total force by any density = that of `State.force`, `pull`, EM-20; the moving layer = `interfaces.stack` through `lorentz.transform`; photon momentum balance. **Needs.** EM-2; EM-20 as a check.

### EM-23. Dielectrics with structure: piezo-, pyro-, ferroelectrics — tier A (A13), size 2
- **Computes.** (a) coupled S = sT + dE, D = dT + εE on one mesh: sensors, actuators, resonators with their electric impedance; pyroelectric charge; bending of a bimorph. (b) `models.ferroelectric`: Landau–Devonshire energy, loops, Curie–Weiss, domains by a phase field (EM-15's machinery with P for m), electrocaloric effect.
- **Checks.** Quartz thickness-shear and length modes in closed form; reciprocity d = d; k² from the two resonances; Landau's jump and slopes; BaTiO₃'s transition. **Data.** Constants of quartz, PZT, LiNbO₃, BaTiO₃ (published). **Needs.** EM-1, EM-2 **and the elasticity area's solver**: wait for it.

### EM-24. Bodies that move in the fields they make — tier B, size 2
- **Computes.** `core.em.electromechanics`: rigid bodies with six degrees of freedom (`mechanics.rigid`), currents (`circuits`) and a field: coenergy W′(i, q) from any solver as a table with measured error, or closed-form sources live; forces −∂W/∂q; eddy reaction from EM-3 or as a reduced model. Machines: direct-current, synchronous, induction, reluctance; relay, loudspeaker, levitation, spinning magnet, electrostatic pull-in.
- **Replaces.** `induction.move`, `MagnetCoil`, `move_ring_on_bar`, `MotorElement` become cases with one coordinate and stay as references. **Checks.** Energy ledger; torque–slip curve; pull-in at ⅔ of the gap; the magnet's fall in a tube at any speed; stability of a levitated spinning magnet against its published window.
- **Needs.** EM-3; EM-19 for iron.

### EM-25. Circuits: elements from fields, active parts, noise, heat — tier B, size 2
- **Computes.** (a) R(ω), L(ω), C, M from EM-2, 3, 18 as passive reduced elements (vector fitting with a passivity test); partial inductances of straight bars; S-, Z-, Y-parameters, N-port files. (b) controlled sources, bipolar transistor (Gummel–Poon), junction FET, amplifier, thyristor, LED, photodiode, solar cell, thermistor; a thermal node for every part; noise analysis (thermal, shot, 1/f) by the adjoint; shooting with hidden states (V56 b).
- **Checks.** Closed forms, EM-16's curves, thermal noise kT/C, data sheets. **Risk.** Data sheets need care, as before: few parts, well done.

### EM-26. Fluctuating fields: Casimir–Lifshitz force, near-field heat — tier C, size 1
- `core.em.fluctuations`: Lifshitz's formula for layers from `interfaces` at imaginary frequencies, at any temperature, with measured ε; van der Waals limit; heat between close plates. Checks: π²ħc/240d⁴, the classical high-temperature limit, Hamaker. Needs EM-5.

### Overlap with the other areas' files (read after the steps above were written; only the step lists and the shared steps)

**The totals of the areas must not be added.** Of the 49 builder steps here, about 20 are in this file only; 18 are wholly proposed by another area too, 11 in part.

| here | the same or nearly the same elsewhere | proposal |
|---|---|---|
| EM-1 | MECH-6, FLUID-1, OPT-2 (bodies); MECH-12 a (mesh) | one builder, before everything else; the ray hits of OPT-2 and the inertia of MECH-6 belong in the same class |
| EM-2 | MECH-12 b (finite elements); FLUID-2 (the same equation by finite volumes with cut cells); FLUID-4 (heat) | **decide once.** Finite elements as the base: elasticity and EM-3, 8, 18 need them. The guaranteed bound, open space and the `Problem` front come from here. FLUID-2 only where a flow solver needs a grid |
| EM-4 | FLUID-4 has Joule heat with σ(T); QUANT-16 thermoelectric elements | heat belongs to FLUID-4; here S, Hall, tensors in B |
| EM-5 | OPT-1 | one step; add static ε_r and mixtures to OPT-1 |
| EM-6 | OPT-3, OPT-4 | optics |
| EM-7 | OPT-19 | one step; this file adds ferrites |
| EM-8 | OPT-12 (guides), OPT-13 (open resonators) | guides once; closed cavities with Q here |
| EM-9 | OPT-31 (spectrum of any path) | multipoles and Jefimenko here, spectra once |
| EM-10 | FLUID-33, OPT-30 | one extension of `charge_orbit`; OPT-30's lenses on top |
| EM-11 | OPT-31 (Cherenkov, transition), FIELD-6, FIELD-7 (losses, scattering) | field of the charge in ε(ω) here or in OPT-31; Bethe and scattering: `field` |
| EM-12 | FLUID-16, 30, 32 | plasma area |
| EM-13 | OPT-15, 27, 28 | optics |
| EM-14 | STAT-17, 18; QUANT-19, 20 | **three areas claim it.** One owner; the critical state in EM-3's solver is only here |
| EM-15 | QUANT-33 | one owner; here it is tier A, there B |
| EM-16 | QUANT-15, 16 | `quant` |
| EM-17 | QUANT-17 (emission), FLUID-32 (gas) | those two |
| EM-20 | OPT-19 (curved metal), OPT-20 (force, absorbed power) | ports, energy ledger, SI front end here |
| EM-21 | OPT-34 (any dielectric body, volume integral) | metal and antennas here; part (3) of EM-21 falls away |
| EM-23 | MECH-24 b (piezoelectric loads) | with elasticity; ferroelectrics here |
| EM-26 | STAT-23, OPT-37 | one of them (tiers given: C here, A there, B in optics) |

**Only here:** EM-3, 18, 19, 22, 24, 25 whole (13 steps), most of EM-4, 20, 21. This is the part that nobody else will build: currents induced in bodies, iron, machines, antennas, matter under force.

**Data and computing.** No step needs days of computing or paid data. The published benchmarks (TEAM, muMAG, NIST) are free as far as I remember; the builder fetches them. Steps on GPU 0: 7, 12, 13, 14b, 15, 20, 21.

---

## 4. What should not be built

1. **A 3-D driven full-wave finite-element solver.** The matrix is indefinite, no preconditioner at hand works beyond a few wavelengths, and a direct solve ends near 5·10⁴ unknowns [measured]. FDTD (inside) and surface equations (open) cover it.
2. **Another solver for one bench.** After EM-2, 3, 4 no new `plane_section`- or `conducting_sheet`-like module: a new geometry is a call.
3. **A CAD reader, a mesh editor, tetgen, gmsh, Triangle.** Copyleft or non-commercial licences; a closed triangulated surface is enough as input.
4. **A SPICE library of parts.** Data sheets eat days each; EM-25's ten kinds with one well-sourced example show the physics.
5. **Magnetohydrodynamics here.** It is a fluid with a Lorentz force: fluids/plasma area, with EM-3's induction term.
6. **Band structure, exchange constants, BCS here.** Solid state gives the constants, EM uses them.
7. **Streamers, arcs, glow columns in space; laser gain with rate equations; metamaterial design; high-order discontinuous Galerkin.** Frontier; nothing in the course hangs on them.
8. **A big materials database.** Each number needs its source read; add the material a step needs.

## 5. Faults and duplications met

1. `Sphere` six times (`em/fdtd_geometry.py:108`, `em/induction.py:510`, `em/charge_orbit.py:111`, `em/magnetostatics.py:463`, `raytrace.py:86`, `optics/rays.py:1234`), `Box` four times, `Winding` three times with three meanings (`induction.py:764`, `magnetostatics.py:577`, `charge_orbit.py:131`), four protocols of «inside». → EM-1.
2. Curved iron is staircased (`magnetostatics.py:463–487`, first order) although the engine already has the exact cut fraction of a cell (`fdtd_geometry.py:435`), used only by FDTD.
3. A permanent magnet beside nonlinear iron is refused (`magnetostatics.py:924`): a yoke with magnets in contact, the common case, cannot be computed. → EM-19.
4. A force exists only across a plane that cuts the whole box through air (`magnetostatics.py:1155–1177`): no force on one body among several, no torque. → EM-19.
5. `FDTD.energy()` (`fdtd.py:1935`) leaves out the polarisation's energy, so a lossless Drude or Lorentz body seems to lose and gain energy (known, V43 i). → EM-20.
6. Three discretisations of ∇·(κ∇u) with their own grids: `plane_section.py:140`, `conducting_sheet._Grid`, `magnetostatics.py:361`; the only multigrid is private to the last (`:738`). → EM-2.
7. The passports' `kind` disagree: `panels` and `conducting_sheet` are «law», though both are numerical solutions as `axial_conductors` and `plane_section` say of themselves. To be settled when those two steps are merged.
8. *Withdrawn after a second look:* two fuses (`circuits_elements.py:688`, `instruments_electric.py:243`) and two electrolytic capacitors (`circuit_devices.py:1830`, `circuit_parts.py:902`) are not duplicates. The meter's
   fuse follows a printed time–current curve and says why (`instruments_electric.py:26`); the capacitors cover 1 Hz–100 kHz and 1–1000 s.
9. `thin_wires.WireMoM` (line 586) is a general thin-wire solver behind a two-wire bench: not exported as such, no impedance, no pattern.
10. No static permittivity of any real substance in `core.data`; worlds and tests pass numbers.
11. `magnetostatics` takes a user's B(H) only as an object with `eval(H)`; the engine ships two (`Linear`, `LangevinCurve`), none from a table.

## 6. On the definition of «complete»

It is usable, with five corrections for this area:

1. **Field equations and material laws are different things.** «The law without a small parameter» fits Maxwell and Lorentz. ε(ω), B(H), J_c, α(E/p) are models or data with a range by nature. Ask of (a) the equations with *any* material law given by the user, and count the law of matter under (c).
2. **Coupling is missing from (a)–(e).** Most gaps here are not a missing law but a missing exchange: loss → heat, force → motion, charge → field → charge. Add (f): the solver takes from and gives to its neighbours in SI by a common protocol, with a joint energy ledger.
3. **An error from the solution itself** belongs in (a), not only checks by the author in (e): a user's own body has no closed form. The new electrostatics shows how.
4. **Benchmarks with measurements** should stand in (e): the public TEAM, muMAG and NIST cases; closed forms do not catch a wrong model.
5. **Measure by a fixed list**, or completeness is an opinion: the chapter table of section 2 is this area's.

A limit in cost should be stated too: «can be computed» means on this host within minutes to an hour, else refused with an estimate.

*Process note.* My first helper script in the shared scratch folder had the same name (`sig.py`) as another audit agent's; for about a minute each of us may have run the other's version. The engine's tree and the other agents' results folder were not touched; I moved to a folder of my own.
