# MECH: mechanics of points, bodies and solids, waves and sound. Audit of the engine, 2026-12-29

Read: the tree the working tree of 2026-12-29, modules by docstring, ABOUT, signature and, where a claim hung on it, code. Paths below are inside `lfphys/lfphys/` unless said otherwise. Measure:
Landau and Lifshitz I (all), VI ch. VIII (sound), VII (all); Feynman I 8–25 and 47–51, II 38–39; Goldstein's subjects. Three small runs were made the project's container, 1 CPU); their results are marked **measured**. Numbers of
closed forms and sources marked † are from memory, not looked up: the builder checks them before they go into a test. No network search was made.

**In one paragraph.** The engine's mechanics is a set of very careful school benches. A point flies until it hits the ground, a pendulum swings on one thread, a lever turns on one pin, a block is dragged by one spring. There is no way to
describe a mechanical system of one's own: no equations of motion from a Lagrangian, no constraint, no body turning in space, no collision that is not of atoms or stars, no contact. Of continuous solids there is one special case (a clamped wire, for one bench);
of sound there is nothing. The plan of worlds would hardly show this: of its 89 entries only S06 (a spring), S13 (a rope, a ripple tank), S14 (sound) and U04 (coupled oscillators) come near elasticity or waves in matter, and none touches a solid body.

## 1. What the engine has

Depth: *whole* = law applicable to the user's own system; *partial* = real solver with narrow input; *one bench* = built for one set-up.

| subject | modules | dimension | how checked | depth |
|---|---|---|---|---|
| a point in a uniform field with declared forces | `core.mechanics.particle` (`fly`, `Medium`, `Event`), `drag`, `earth_frame`; `theories.models.drag_quadratic`, `drag_cylinder`, `magnus` | 2-D, 3-D | vacuum and linear-drag closed forms, hodograph, Radau; energy ledger; 10⁻⁹ stated | **partial**: any force object, but only a *flight*: g > 0 and a landing are required |
| point masses under gravity | `core.gravity.nbody`, `theories.approx.newton` | 3-D | Kepler, figure-eight, Pythagorean problem, companion run | **whole** for gravity; no other force; contact = merge or pass |
| a charge in given static fields | `core.em.charge_orbit`, `core.spin_transport` | 3-D, relativistic | matrix exponential, invariants | **whole** for one charge |
| pendulum, spring with a mass | `core.mechanics.oscillators` | spherical motion; 1-D continuum | elliptic integrals, chain of masses, harmonic balance | **one bench** (sphere on one straight thread; slack thread, closed coils refused) |
| lever, pulleys, block on an incline | `core.mechanics.rigid` | planar, one degree of freedom | closed forms, ledger | **one bench** each |
| dry friction in motion | four private loops: `rigid.Lever.release`, `rigid.Slide`, `magnetic_needle.swing`, `dc_motor.rotor_run`; a fifth for rebounds, `hanging.swing` | 1 degree of freedom | each its own | **one bench** each |
| elastic impacts of smooth spheres | `core.md.hard` | 2-D, 3-D | equations of state, conservation | **whole** for its law; no restitution, spin, field, other shapes |
| rotating Earth | `core.mechanics.earth_frame` | 3-D force on a point | first-order drift | **partial**: Coriolis on a flight; no general non-inertial frame, no Foucault pendulum |
| symplectic steps | `nbody` "yoshida4" (order 4), MD's Verlet (order 2) | – | energy, order | inside their modules, not usable elsewhere |
| friction data | `core.data_friction` | – | sources quoted | **one bench** (wood on wood, wood on felt) |
| a bent wire | `theories.approx.clamped_wire` | one plane, statics | sag, buckling, `solve_bvp` | **one bench**: round, straight, both ends clamped |
| a coil spring's rate and mass | `oscillators.helical_coil` | – | formula | one formula, steel by default |
| stress of an atomic crystal | `core.md.system.affine_stress`, `deform` | diagonal strain | work ledger | diagonal part only; useful later as a check from atoms |
| the lattice Boltzmann fluid's sound | `core.fluids.lbm` | 2-D | `acoustic_period` | an artefact of the scheme (its sound speed is numerical), **not** acoustics |

**How good is it for a user?**

* *Own body, material, geometry.* No. Bodies are a sphere, a bar, a sheave, a disc, a block. A user's shape has to be described anew in each part of the engine: there are seven unrelated families of shapes (§5, item 5). Elastic constants exist for one
  material (copper wire, two values of Young's modulus).
* *Coupling.* One way and by hand. `fly` takes any `force(t, r, v)`; `core.em.magnetic_field.Load` (force and torque) and `electrostatics.State.force` give what a body would need, but no body can take a torque. Two good two-way couplings exist, each for one
  degree of freedom: `induction.move` and the circuit elements `MotorElement`, `MagnetCoil`. Heat: only the mean thermal strain of the clamped wire. Light: none.
* *Error estimate.* Energy balance everywhere (good, and worth keeping as the rule). It is not an error of the trajectory: among this area's modules only `nbody` and MD offer a companion run, and an energy balance cannot see a missed event (§5, item 1).

## 2. Gaps

Evidence: `grep -rniE` over `lfphys/lfphys` for the words given; "0" = no hit that is physics of this area.

### Tier A: cannot be computed at all

| # | missing | evidence | why it matters |
|---|---|---|---|
| G1 | any system of points with the user's forces and no ground (springs, chains, bound motion, variable mass) | **measured**: `fly` with a spring force → `mechanics.no_landing`; g = 0 → `mechanics.bad_gravity`; `nbody` knows only gravity | the first law of mechanics is not available as a solver |
| G2 | equations of motion from L(q, q̇, t) or H(q, p, t); constraints with their reactions; non-holonomic rolling; conservation laws from symmetries | `lagrangian` 0, `hamilton` only quantum, `constraint` only MD's degrees of freedom; `core/mechanics/__init__.py:27` promises `constraints.py`, which does not exist | Landau I ch. I, II, VII; the common language with field theory and quantum mechanics |
| G3 | chaos and stability: Poincaré sections, Lyapunov spectra, periodic orbits, bifurcations, maps | `lyapunov` only for Kerr photon orbits (`kerr_null`), `poincar` only the polarisation sphere | half of modern classical mechanics |
| G4 | classical scattering and cross-sections, action and angle, adiabatic invariants, motion by quadrature | `adiabatic invariant`, `action-angle` 0; `cross section` only of light and of electrons on photons | Landau I ch. III, IV, §§49–52; also needed for transport (STAT-12) and for Rutherford |
| G5 | a rigid body in three dimensions: inertia tensor of a shape, Euler's equations, tops, gyroscopes | `quaternion`, `euler angle` 0; `inertia tensor` one line of MD diagnostics; "gyroscope" only in special relativity | Landau I ch. VI |
| G6 | bodies joined together: joints, ropes that go slack, mechanisms, reactions | no joint, no slack rope; each bench writes its own equation | every machine; robot arms, bridges of bars, cranes |
| G7 | collisions of bodies: restitution, friction, spin, any shape | `restitution` only in `hanging.swing`; `nbody.POLICIES = ("merge", "pass")` | standard course; also S10 of the plan |
| G8 | contact with friction in general: resting, sliding, rolling, tipping, stacks | `contact.py` promised and absent; `rolling` only as a cart's friction coefficient | everyday mechanics |
| G9 | a general non-inertial frame (translation, rotation, Euler force) | only `earth_frame.Coriolis` | Landau I §39, Foucault, tides, centrifuges |
| G10 | **elasticity**: stress and strain in a body of any shape, isotropic or crystalline, small or large strain, with thermal strain | `elastic` hits only collisions and the wire; `poisson's ratio`, `strain tensor` 0; no finite elements, no mesh anywhere | a whole volume of the course (Landau VII ch. I) |
| G11 | vibrations of and waves in solids: modes of a body, P and S waves, surface waves | `seismic`, `rayleigh wave`, `lamb` (as waves) 0 | Landau VII ch. III |
| G12 | **sound**: propagation, reflection, scattering, radiation, resonators, absorption, Doppler, in gases, liquids and solids | `acousti` only LBM's artefact; no speed of sound of any substance in `core.data` | Landau VI ch. VIII, Feynman I 47–51, S14 |
| G13 | plasticity, creep, internal friction, viscoelasticity | 0 (`plastic` = the material) | Landau VII ch. V; why real springs, wires and bells behave as they do |
| G14 | fracture: stress intensity, energy release, crack growth | 0 | Landau VII §31 |

### Tier B: only special cases

| # | missing | today |
|---|---|---|
| G15 | strings, cables, beams, rods in space, buckling, elastica | one clamped wire, one hanging spring |
| G16 | plates and shells, Chladni figures | none; computable from G10's solver but at a high price for thin bodies |
| G17 | elastic contact (Hertz), rough surfaces, where friction comes from; friction and restitution laws depending on speed | constant μ for wood |
| G18 | small oscillations of any system, forced, damped, parametric, nonlinear resonance | two benches |
| G19 | waves in layers, plates and crystals: reflection with mode conversion, Rayleigh, Love, Lamb, anisotropy | none; G11/G12's solvers would show them, not give their dispersion |
| G20 | coupling of solids with heat, electric and magnetic fields, fluids, light | mean thermal strain of one wire |
| G21 | sound in a moving or layered medium, rays, travel times in the Earth | none |
| G22 | nonlinear sound: steepening, shocks, radiation pressure, streaming | none |
| G23 | dislocations and internal stresses (Landau VII ch. IV). A by the letter of the brief; B here, because G10's solver with an eigenstrain computes them | none |
| G24 | elastic, plastic, acoustic, contact data of materials with sources | copper's E; wood's μ; G of spring steel as a constant in code |

### Tier C
G25 granular matter with many grains (GPU). Liquid crystals: standard, but taken by the statistical area (its G13).

## 3. Steps

Rules for all. Coordinates of new modules are ordinary right-handed (x, y, z), z up, gravity a given vector (§5, item 6). Every solver returns its own error estimate (a companion run, a second mesh), not only a balance. Every step brings ABOUT, refusal
codes, both languages' texts, tests against closed form *and* second method. Python and numpy; scipy's sparse LU (SuperLU, BSD) and Qhull; no GPL mesher.

Order: MECH-1, 6 and 12 unblock most of the rest and can run side by side. Three lanes then: *bodies* 1→2→3→(4, 5) and 6→7→8→9→10; *solids* 11, 12→13→14→17→18; *waves* 15, 16.

### MECH-1. The common part of every motion (A, 1 step). Closes G1
* **Computes:** m_i r̈_i = Σ F_ext(t, r_i, v_i) + Σ_j F_pair, 1-D to 3-D, any N; variable mass with exhaust (dp/dt including the leaving momentum); a medium at rest. Works of all forces as integrated states.
* **Method:** `core.mechanics.motion`: a contract like `core.em.electrostatics`' Problem/State. Forces are objects with `load(t, state) → F, τ` and optionally `energy`; today's `force(t, r, v)` and `magnetic_field.Load` are accepted as they are. A run is a sequence of *modes* (smooth equations +
  guards + a jump), DOP853 inside. Guards are searched on the dense output of every accepted step, extrema refined: lift `charge_orbit._crossings` and `_departure` (`core/em/charge_orbit.py:252, 262`) out and generalise. Accumulating events (a ball that bounces ever faster) are recognised and closed by their limit. `error=True`: a companion at a
  hundredth of the tolerance. `core.mechanics.points`: the N-point system on it.
* **Reused / replaced:** `particle.fly` keeps its interface and gets this event search (fixes §5, item 1). The private loops of §1 stay as checks.
* **Checks:** `fly`'s closed forms; the missed gates of §5; Kepler against `nbody`; N springs against `SpringChain`; Tsiolkovsky with and without gravity; a bouncing ball thrown up at v₀ comes to rest after 2v₀/(g(1 − e)); a charge against `charge_orbit`.
* **Needs:** nothing. **Risk:** low; the contract must be thought through once, everything hangs on it: review the interface before the code.

### MECH-2. Exact derivatives and structure-preserving integrators (A, 1 step). Serves G2, G3
* **Computes:** value, gradient and Hessian of a user's numpy function by second-order forward jets, `core.autodiff`; `core.mechanics.integrators`: Gauss–Legendre collocation of orders 2 to 8 (symplectic for any H, separable or not), symmetric compositions, a RATTLE step for constraints.
* **Checks:** complex step and mpmath against the jets; measured order; ‖JᵀΩJ − Ω‖ at round-off; reversal; energy bounded over 10⁶ periods of an eccentric Kepler orbit against `nbody` "yoshida4".
* **Needs:** nothing. **Risk:** speed in Python for long runs: vectorise over many starts at once (MECH-4 wants that anyway).

### MECH-3. Lagrange, Hamilton, constraints (A, 2 steps). Closes G2
* **(a)** `core.mechanics.analytic`: `Lagrangian(L)` with M = ∂²L/∂q̇², M q̈ = ∂L/∂q − (∂²L/∂q̇∂q) q̇ − ∂²L/∂q̇∂t + Q; `Hamiltonian(H)`; the Legendre transform by Newton; Poisson brackets; the Noether quantity of a user's symmetry, its drift reported; the path between two points as a boundary problem (least action, light and
  brachistochrone alike).
* **(b)** `core.mechanics.constraints` (the promised name): holonomic f(q, t) = 0 and non-holonomic A(q, t) q̇ = b, multipliers = reactions, projection on position and velocity level; one-sided constraints as modes of MECH-1. Refusal of a singular mass matrix; redundant constraints named.
* **Checks:** double pendulum written by hand; `oscillators.Pendulum` (motion and tension); bead on a turning hoop (branching at ω² = g/R); Chaplygin's sleigh; the rolling disc; each system twice, in generalised and in Cartesian coordinates with constraints.
* **Needs:** MECH-1, 2. **Risk:** drift of constraints: measured and stated. Best proof: a script of 20 lines for a double pendulum on a cart.

### MECH-4. Stability and chaos of any flow or map (A, 1 step). Closes G3
* **Computes:** `core.dynamics` (not only mechanics: any ẏ = f(y, t) or map): variational equations by MECH-2, the full Lyapunov spectrum (QR), sections with located crossings, periodic orbits by Newton with their Floquet multipliers, continuation with folds and period doublings, rotation number, frequency map; logistic, Hénon, standard maps.
* **Checks:** Lorenz: sum of exponents = −(σ + 1 + β) exactly, largest about 0.906†; Hamiltonian spectra in ± pairs; Mathieu's stability chart against `scipy.special`; Hénon–Heiles sections; Feigenbaum's ratio; last torus of the standard map near K = 0.9716†.
* **Needs:** MECH-2. **Risk:** a chaotic path cannot be checked point by point beyond its Lyapunov time: the module says how long a path is true (companion run) and checks only invariants and averages after that.

### MECH-5. Motion by quadrature and classical scattering (A, 1 step). Closes G4
* **Computes:** `core.mechanics.quadrature`: any 1-D or central potential: turning points, period, action J(E), angle, the potential back from T(E) (Abel), apsidal angle, fall to the centre; χ(b) with orbiting, rainbow and glory, dσ/dΩ over all branches, transport cross-sections, laboratory and centre-of-mass frames. `theories.approx.averaging`: canonical perturbation theory,
  adiabatic invariants with their measured change, the effective potential of fast shaking.
* **Checks:** Rutherford, hard sphere, 1/r² perturbed Kepler in closed form; direct paths (MECH-1); an adiabatic pendulum shortened slowly; Kapitza's pendulum against the full motion, limit a²Ω² = 2gl†.
* **Needs:** MECH-1. **Used by:** STAT-12 (collision integrals take χ(b) from here: agree on the interface), nuclear and atomic areas, Bohr–Sommerfeld. **Risk:** low.

### MECH-6. One description of a body's shape (A, 1 step). Blocks G5–G14
* **Computes:** `core.shapes`: `Shape` of `em/fdtd_geometry.py:72` promoted and widened: sphere, ellipsoid, cylinder, cone, capsule, torus, box, closed triangle surface (STL, OFF), extruded and turned polygons, union, intersection, difference, pose. Each gives signed distance and normal, bounds, support point (convex), surface triangles, volume, centroid,
  second moments (closed forms; for a polyhedron exactly by the divergence theorem), and the part below a plane (for floating bodies).
* **Replaced:** adapters for FDTD, LBM, magnetostatics, electrostatics, ray tracers, so that one body goes into every solver; old classes stay as thin aliases.
* **Checks:** closed forms against polyhedra (error falls as h²) and Monte Carlo; Steiner's theorem; existing solver tests unchanged bit for bit.
* **Needs:** agreement with the EM, fluids and optics areas. **Risk:** touching many modules: adapters only, no rewriting.

### MECH-7. A rigid body in space, and frames that accelerate (A, 1 step). Closes G5, G9
* **Computes:** `core.mechanics.body`: ẋ = v, m v̇ = F, q̇ = ½ q ω, L̇ = τ, any inertia tensor, loads at points, in fields (gravity's gradient from `nbody.field_at`, magnets and charges through `Load`), added-mass tensor of an ellipsoid. `core.mechanics.frames`: a frame with given a(t), Ω(t): all four inertial forces, runs carried from frame to frame.
* **Method:** DOP853 on (q, L) with |q| kept; a symmetric Lie-group splitting for long runs as the second integrator.
* **Checks:** the free asymmetric top in Jacobi functions (`core.elliptic`) and its flips; the heavy symmetric top by quadrature; Kovalevskaya's invariant; the Foucault pendulum in both frames; `earth_frame.sideways`; the 3-D magnetic needle against `magnetic_needle`.
* **Needs:** MECH-1, 6. **Risk:** low.

### MECH-8. Bodies joined together (A, 2 steps). Closes G6
* **Computes:** `core.mechanics.multibody`: bodies + joints (ball, hinge, slider, weld, distance, gear, screw), springs, dampers, motors, ropes (taut or slack; over sheaves with friction e^{μα}); motion, reactions, equilibrium, linearisation about it, power flows.
* **Method:** Cartesian coordinates with the sparse system [M Jᵀ; J 0], constraints projected (MECH-3); redundant joints found by rank: the reactions that cannot be told are named, not invented. (a) joints and solver; (b) ropes, drives, statics, and a circuit element that generalises `MotorElement` and `MagnetCoil`.
* **Replaced as special cases, kept as checks:** `rigid.Lever`, `Sheave`, `Tackle`, `Atwood`, `oscillators.Pendulum` (its slack thread is no longer refused), the statics of `hanging`.
* **Checks:** those modules to 10⁻⁹; four-bar linkage in closed form; the falling folded chain; the same system in generalised coordinates (MECH-3); external, once: MuJoCo (Apache-2.0) as a comparison.
* **Needs:** MECH-1, 3, 7. **Risk:** medium: stiff springs (implicit integrator from MECH-2).

### MECH-9. Collisions of bodies (A, 1 step). Closes G7
* **Computes:** `core.mechanics.collide`: distance and contact points of convex shapes (GJK/EPA with closed forms for sphere, capsule, box, plane), the moment of touching by conservative advancement on the exact path; the impact: normal restitution, Coulomb friction with sticking and reversal during the impact, energetic definition of e so that energy never appears; joints that
  take part in the impulse; several contacts at once (sequential and simultaneous rule, difference shown).
* **Checks:** 2-body formulas in 1-D and 3-D; `core.md.hard` for smooth elastic spheres event by event; the superball; `hanging.swing`; ball on a moving racket; angular momentum about the contact.
* **Needs:** MECH-1, 6, 7. **Risk:** simultaneous impacts have no unique rigid-body answer (Newton's cradle): say so; the answer comes from MECH-14 or 19.

### MECH-10. Contact with friction (A, 2 steps). Closes G8
* **Computes:** N ≥ 0, gap ≥ 0, N·gap = 0; |T| ≤ μN with sliding opposite to the slip; rolling and spinning friction as options.
* **(a)** `core.mechanics.contact`, few contacts exactly: modes (separated, stuck, sliding, rolling) of MECH-1, DOP853, order kept. **(b)** many contacts: a time-stepping scheme (Moreau–Jean) with an exact friction-cone solver, first order, stated.
* **Replaced as special cases, kept as checks:** `rigid.Slide`, `Lever.release`, `magnetic_needle.swing`, `rotor_run`.
* **Checks:** sliding to rolling (a ball ends with 5/7 of its speed), a cylinder down an incline, tipping against sliding, a ladder, tippe top (Jellett's invariant), the rattleback, belt friction; (a) against (b).
* **Needs:** MECH-8, 9. **Layer:** the friction law is phenomenology: its module belongs in `theories.models`, the contact solver in the core. **Risk:** highest of the *bodies* lane: rigid bodies with friction can have no solution or several (Painlevé's rod, μ > 4/3†): detect and refuse with a code.

### MECH-11. Data of solids, liquids and gases for mechanics (A, 1 step). Closes G24, serves G10–G20
* `core.data_solids`: about 25 materials: density, elastic constants (isotropic; C_ij of about 12 crystals), expansion, heat capacity, conductivity, yield and strength, hardening curve, K_Ic, internal friction; each with band, temperature, source. Speeds of sound of air, water, sea water; absorption in air and water. More friction and restitution pairs.
* **Sources to try:** NIST's free copies of J. Phys. Chem. Ref. Data (Ledbetter and Reed's elastic papers†), MIL-HDBK-5J (public release)†, IAPWS (with STAT-2), Kaye and Laby's open pages. **Checks:** Hill's bounds of a polycrystal from C_ij against the measured E, G; (c_l, c_t) against (E, ν, ρ).
* **Risk:** transcription and rights; toughness and hardening data are scattered: give bands. ISO 9613-1's text is paid: its formulas are to be taken from an open reproduction and checked.

### MECH-12. Meshes and finite elements, for every area (A, 2 steps). Blocks G10–G14, and heat, statics of fields, diffusion elsewhere
* **(a)** `core.mesh`: 1-D to 3-D, structured, swept, turned; from any `core.shapes` body by its signed distance (Persson–Strang's idea, own code, `scipy.spatial.Delaunay`); named faces; quality; uniform and marked refinement. **(b)** `core.fem`: P1/P2 triangles, tetrahedra, Q1/Q2, axisymmetric; assembly of scalar and vector forms, vectorised; boundary conditions; eigenproblems (shift and invert);
  error estimates by recovered gradients and by a second mesh, always returned.
* **Solver, measured here** (3-D elasticity, trilinear cubes, one busy core): SuperLU 19 500 unknowns 4.5 s and 0.3 GB, 34 900 17.6 s and 0.6 GB, 56 900 60 s and 1.4 GB; conjugate gradients with the diagonal alone 1.1, 3.2, 3.7 s to 10⁻⁸, iterations 240 → 337. So: direct up to about 35 000 unknowns, above it conjugate gradients with an own smoothed-aggregation multigrid; a million unknowns should then
  be within reach (estimate).
* **Checks:** patch test; manufactured solutions at the theoretical order; Laplace against `core.em.electrostatics` (sphere, cylinder); external, once: scikit-fem (BSD-3).
* **Needs:** MECH-6. **Shared:** if the heat or EM area also asks for finite elements, this is the one to build. **Risk:** tetrahedra from a signed distance blur sharp edges: edges given explicitly; thin bodies need swept meshes.

### MECH-13. Statics of elastic bodies (A, 2 steps). Closes G10
* **Law first:** large strain is the law, linear elasticity its first Newton step. `core.continuum.solid`: ∇₀·P + b = 0, P = ∂ψ(F)/∂F; ψ of Saint-Venant–Kirchhoff, neo-Hooke, Mooney–Rivlin, Ogden (`theories.models.hyperelastic`), linear with any C_ijkl; thermal strain, body force, pressure that follows the surface, given displacements, springs; plane stress, plane strain, axisymmetric, 3-D. Result:
  displacement, stress, reactions, energy, error. `theories.approx.linear_elasticity`: the linear solution and closed forms, with the measured difference from the law.
* **(a)** compressible statics, linear and nonlinear; **(b)** nearly incompressible bodies (mixed elements), path following with arc length, buckling loads and branches.
* **Checks:** Lamé's tube and sphere, Kirsch's hole (3σ), Boussinesq, torsion of a prism, cooled bimetal, Eshelby's ellipsoid; inflation of a rubber balloon (limit point); Euler's column; `clamped_wire` as a thin limit; stretch of an argon crystal against `core.md.system` (from atoms).
* **Needs:** MECH-11, 12. **Risk:** thin bodies and locking: Q2/P2 and MECH-20, 21.

### MECH-14. Vibrations and transients of solids (A, 1 step). Closes G11 with MECH-15
* **Computes:** `core.continuum.vibration`: natural modes of any body (free, held, prestressed, turning), response to a force in frequency and time, implicit energy-conserving steps for large motion, explicit steps for impacts.
* **Checks:** rods, bars (free–free 4.730²†), rings, spheres (Lamb's modes); a turning body against MECH-7; impact of two rods: the time 2l/c; 1-D wave closed forms.
* **Needs:** MECH-13. **Risk:** low.

### MECH-15. One wave solver for gases, liquids and solids (A, 2 steps). Closes G11, G12 in time
* **Computes:** `core.waves.elastic`: ρ v̇ = ∇·σ + f, σ̇ = C : ∇v − relaxation; a fluid is a solid with μ = 0, so sound in air, in water, in steel and their boundaries are one computation, 2-D and 3-D, any `Shape`; sources at rest and moving (Doppler), pistons, explosions, plane waves; receivers, energy flux and balance; uniform wind.
* **Method:** staggered velocity–stress grid (Virieux; order 2 in time, 4 in space), convolutional absorbing layers and the source/monitor machinery taken over from `core.em.fdtd`, GPU kernel. EM's 3-D step runs at 2.6 Gcell/s (measured, in the code); nine fields instead of six give an estimated 1–1.5 Gcell/s: 256³ in about 15 ms. (a) 2-D and fluids; (b) 3-D, solids, losses, GPU.
* **Checks:** the grid's own dispersion relation; Green's functions of a point force; plane wave on a fluid–solid boundary (MECH-23 or closed form); Rayleigh wave speed (0.9194 c_t at ν = ¼†); Doppler; MECH-14's modes; energy balance to round-off.
* **Needs:** MECH-6, 11. **Risk:** free surfaces on staircases are first order: say so, send curved free bodies to MECH-14.

### MECH-16. Sound at one frequency: radiators, scatterers, resonators, pipes, rooms (A, 2 steps). Closes G12
* **(a)** `core.waves.helmholtz`: ∇·(∇p/ρ) + ω²p/(ρc²) = 0 inside and outside bodies by MECH-12's elements with an absorbing layer (2-D, axisymmetric, moderate 3-D); radiation impedance, far field, cross-sections, cavity modes; series for the sphere and cylinder; a baffled source through `core.optics.angular_spectrum`.
  **(b)** `theories.approx.sound_tubes`: pipes, horns, holes, branches as transfer matrices on `approx.tline.Line` (its scaled Bessel functions serve the viscous and thermal layers), end corrections, Helmholtz resonators, reverberation (Sabine, Eyring) and image sources; levels in dB with their reference; absorption in air and water.
* **Checks:** piston and pulsating sphere; optical theorem; open pipe's end 0.6133 a† (free), 0.8217 a† (flange); (a) against (b) and against MECH-15.
* **Needs:** MECH-11, 12. **Risk:** 3-D at many wavelengths belongs to MECH-15.

### MECH-17. Solids that do not spring back: plasticity, creep, internal friction (A, 2 steps). Closes G13
* **One frame:** `core.continuum.inelastic`: a free energy ψ(ε, z) and a dissipation φ(ż) ≥ 0; the increment is a minimum over the internal variables z, solved at each point; the second law holds by construction; heat made is returned. **Instances** in `theories.models.solids`: (a) von Mises with isotropic and kinematic hardening, Mohr–Coulomb and Drucker–Prager, rate-dependent flow; (b) Maxwell, Kelvin–Voigt,
  standard and generalised solids, power-law creep, loss factor against frequency.
* **Checks:** one-point paths in closed form; the tube of Tresca/Mises metal under pressure (Hill) with residual stress; springback of a bent bar; hanging weight on rubber; attenuation of a wave against tan δ; relaxation times against MECH-15's.
* **Needs:** MECH-11, 13. **Risk:** softening makes the answer depend on the mesh: refuse without a length scale.

### MECH-18. Cracks (A, 2 steps). Closes G14
* **(a)** `core.continuum.fracture`: energy release G by the domain integral, K_I, K_II, K_III by the interaction integral, any body and load, also thermal; **(b)** growth: `theories.models.phase_field_fracture`, the regularised Griffith energy minimised with irreversibility, quasi-static and dynamic; brittle and ductile (MECH-17).
* **Checks:** K = σ√(πa), penny crack, edge crack; G from the stiffness' change; J independent of the contour; critical load against K_Ic for a long crack; crack speed below c_R.
* **Needs:** MECH-12, 13 (17 for ductile). **Compute:** 3-D growth: hours. **Risk:** the regularising length is a parameter: show convergence, not one picture.

### MECH-19. Elastic contact and where friction comes from (B, 2 steps). Closes G17
* **(a)** `core.continuum.contact`: a deformable body against a rigid or deformable one (augmented Lagrangian), with friction; the half-space by FFT for rough surfaces: true area against load, which gives Amontons' law as a result. **(b)** `theories.approx.hertz` (sphere, cylinder, ellipse, tangential load, adhesion), `theories.models.friction_laws` (speed dependence, ageing) and restitution depending on speed, plugged into MECH-9, 10.
* **Checks:** F = (4/3)E*√R δ^{3/2}; Cattaneo–Mindlin; two elastic spheres' impact time; Newton's cradle against MECH-9's rules. **Needs:** MECH-13 (14 for impact). **Risk:** convergence of friction; medium.

### MECH-20. Strings, cables, beams, rods in space (B, 2 steps). Closes G15
* **Computes:** `theories.approx.rods`: Cosserat's rod: stretch, shear, bending, twist at any deflection, any section (its constants from MECH-12), any natural shape, joined rods and frames, contact with itself optional; (a) statics, stability, modes; (b) dynamics, loads from fields, drag, fluids; as an element of MECH-8. Limits: string, catenary, Euler–Bernoulli, Timoshenko, elastica.
* **Replaced as special cases, kept as checks:** `clamped_wire.bow`, `SpringOscillator`, `helical_coil`, the "rope without weight and stretch".
* **Checks:** elastica in elliptic functions; catenary; string's modes with stiffness; Greenhill's twisted column; helical spring's rate; MECH-13/14 for a real 3-D bar. **Needs:** MECH-7, 12. **Risk:** low.

### MECH-21. Plates and shells (B, 2 steps). Closes G16
* `theories.approx.plates`: (a) thin and thick plates, statics, modes, buckling, large deflection (von Kármán); (b) curved shells. Refusal where thickness is not small, the difference from MECH-13 measured. **Checks:** round and square plates in closed form, Chladni patterns of a free square plate, a cylinder's buckling, a pinched cylinder. **Needs:** MECH-12, 13. **Risk:** locking of shell elements: medium.

### MECH-22. Oscillations of any system (B, 1 step). Closes G18
* `core.mechanics.modes`: about any equilibrium or steady motion of MECH-3, 8, 13: M, C, G, K by exact derivatives; modes, beats, damping, frequency response, response to noise; parametric resonance by Floquet (MECH-4); the resonance curve of a nonlinear oscillator by harmonic balance with stability. **Checks:** N pendulums, molecules' modes of `interatomic`, Mathieu, Duffing; `oscillators.harmonic_balance`. **Needs:** MECH-3, 4. Low risk.

### MECH-23. Plane and guided elastic waves (B, 1 step). Closes G19
* `core.waves.layers`: Christoffel's equation for any crystal (phase, group, slowness, focusing); reflection and transmission of P, SV, SH in any stack of fluids and solids by a stable (scattering-matrix) recursion, as `optics.interfaces` does for light; dispersion of Rayleigh, Love, Lamb, Stoneley, Scholte waves. **Checks:** energy flux sums to 1; limits; MECH-15. **Needs:** MECH-11. Low risk.

### MECH-24. Solids coupled with heat, fields and fluids (B, 2 steps). Closes G20
* **(a)** heat: thermal stress with a computed temperature field and heat made by strain (thermoelastic damping, adiabatic and isothermal moduli), with the heat area; sound in a fluid and a vibrating body together. **(b)** piezoelectric, magnetostrictive, electrostatic and magnetic loads (Maxwell's stress from `electrostatics`, `magnetostatics`), circuit element of a crystal; stress-optical change of ε for the optics area.
* **Checks:** Zener's damping peak; quartz resonator's equivalent circuit; pull-in of a membrane; a bell in water. **Needs:** MECH-12 to 14, 16; heat and EM areas; anisotropic media in optics. **Risk:** depends on others: last of the B.

### MECH-25. Sound rays and travel times (B, 1 step). Closes G21
* `theories.approx.sound_rays`: Hamilton's rays (MECH-3) with c(r) and wind u(r), amplitude and caustics, travel times; layered Earth, ocean channel, atmosphere; the sources' data. **Checks:** linear profile's circles; Snell in layers; MECH-15 at high frequency. **Risk:** licence of an Earth model table (PREM†) to be verified.

### MECH-26. Loud sound (B, 1 step). Closes G22
* `theories.approx.nonlinear_sound`: Westervelt/Burgers in 1-D to 3-D with losses: steepening, harmonics, N waves, focused beams; radiation force and streaming to second order. **Checks:** Fubini and Fay solutions; Cole–Hopf; the fluid area's compressible solver as the law. **Needs:** that solver; MECH-16. Medium.

### MECH-27. Dislocations and internal stress (B, 1 step). Closes G23
* `core.continuum.dislocations`: fields of straight lines and closed loops (non-singular core), Peach–Koehler force, energy, image forces in finite bodies by MECH-13 with an eigenstrain, line tension, a Frank–Read source in 2-D. **Checks:** Volterra's formulas, Burgers' circuit, loop against straight line, pile-up. **Needs:** MECH-13. Low–medium.

### MECH-28. Granular matter (C, 1 step)
* `core.md.grains`: many grains (spheres, clumps) with MECH-19's contact laws on the GPU over `md.cells`: heaps, hoppers, segregation, sound in a chain. **Checks:** MECH-10 for few bodies, Janssen's silo, solitary wave in a Hertz chain, angle of repose. **Needs:** MECH-10, 19.

**Sum.** A 27 steps (18 items; MECH-2, 6, 11 and 12 are tools and data, counted as A because A cannot be built without them), B 13 (9 items), C 1. All of tier A without fracture and plasticity: 23. The smallest set that lets a user compute "my mechanism" and "my part": MECH-1, 2, 3, 6, 7, 8, 11, 12, 13 (13 steps). Nothing here needs days of computing; data that may cost time: toughness, hardening, C_ij, sound absorption.

## 4. What not to build

* More bench modules: another top, cradle, lever, crane or drum of its own. After MECH-10 and 20 a set-up is data, not a module.
* Rewriting `rigid`, `oscillators`, `clamped_wire`, `hanging`, `magnetic_needle` onto the new solvers: published worlds stand on them and they are excellent second methods. Freeze them, compare, stop extending them.
* Game physics: position-based dynamics, sequential impulses with softening. Fast, looks right, has no order of accuracy.
* A computer-algebra system for Lagrangians: exact derivatives of a program suffice.
* A CAD kernel or a general tetrahedral mesher with exact predicates; reading an existing mesh is enough for hard shapes.
* SPH, material points, extended and isogeometric elements, cohesive zones: each a second way to what MECH-13 to 18 do.
* Fatigue curves, wear, design codes, composite lay-ups, hearing models: engineering tables, not physics of the course.
* Elasticity for its own sake in general relativity; neutron-star crusts.
* Not mine, but needed by it: hydrostatics, floating bodies, water waves, moving bodies in a flow, compressible gas (fluids area); heat conduction in bodies (heat area); elastic constants from atoms, liquid crystals, sound speed from an equation of state (STAT-9, its G13, STAT-1/2).

## 5. Faults and duplications met

1. **A declared event of `particle.fly` can be missed without a word** (`core/mechanics/particle.py:435`). **Measured**: a gate 0.4 m below the top of a throw at 20 m/s was missed in 37 of 40 throws, one 0.05 m below in 40 of 40 (at 10 m/s: 12 and 25 of 40); a ball of radius 0.5 m crossed at 0.387 m from its centre gave no event. scipy looks for a sign change between
   the ends of a step, and in vacuum the whole flight is a few steps. ABOUT and README say "declared events located by the integrator". `core/em/charge_orbit.py:252–300` already does it properly. No published world is touched: only `test_mechanics_projectile.py:475, 481` use declared events, both monotonic. Checked besides: the pendulum's slack thread is caught at 90.2° to 100°.
2. `fly` is described as a point body "with any declared forces" but refuses any motion that does not land (`particle.py`, codes `mechanics.no_landing`, `mechanics.bad_gravity`).
3. `core/mechanics/__init__.py:27–29` announces `constraints.py` and `contact.py`; neither exists.
4. **Layer.** Coulomb friction, a fitted law, sits in the core with no conflict declared (`core/mechanics/rigid.py:118`), while the same package keeps a constant drag coefficient out of the core for exactly that reason (`__init__.py:25`). And `clamped_wire`, `hanging` are "approximations" of laws the engine does not have, against `LAYERS.md` §1.
5. **Seven families of shapes, one body described anew for each:** `em/fdtd_geometry.py:108`, `fluids/lbm.py:386`, `em/magnetostatics.py:446`, `optics/rays.py:1126`, `quantum/scene.py:496`, `raytrace.py:86`, `em/induction.py:397`. Also three `Medium` (`mechanics/particle.py:134`, `em/fdtd.py:326`, `optics/rays.py:181`), two `Weight` (`rigid.py:256`,
   `dc_motor.py:492`), two `Pivot` (`rigid.py:200`, `magnetic_needle.py:100`).
6. **Three conventions of axes:** `particle`, `oscillators`: (x, z, y), vertical last; `rigid`: (x, y); electrostatics, geomagnetism, needle: z up. Any coupling has to permute by hand.
7. Motion with dry friction and stops is written four times: `rigid.py:445` and `:922`, `magnetic_needle.py:366`, `dc_motor.py:967`; motion with rebounds a fifth, `hanging.py:637`.
8. Steel is a constant in three files (`oscillators.py:848–849`, `magnetic_needle.py:89`, `iron_filings.py:103`).

## 6. The working definition of "complete"

Good, with five additions this area forces:

* **One body for all.** A solver per law is not an engine if the body, the material and the axes must be re-entered for each. Add: (f) one description of shape, material and pose goes into every solver, and loads, heat and fields pass between neighbours.
* **An error with every result.** (e) tests the module; a user's own body is not in the tests. Add: (g) each run returns its own error estimate.
* **"Without a small parameter"** divides differently here: balance laws are exact, but every solid's stress–strain law, friction and restitution are measured models. So: balance and solver in the core, materials in `theories.models`; linear elasticity, rods and plates in `theories.approx` beside large strain.
* **"A closed form and a second method"** cannot check a chaotic path beyond its Lyapunov time, and rigid contact may have no answer or many. There completeness means: invariants, averages, a stated horizon of truth, a coded refusal.
* **Tiers by weight, not only by absence.** By the letter dislocations and Newton's second law for two masses on a spring are both A. The order should follow what blocks other work: MECH-1, 6, 12 first.
