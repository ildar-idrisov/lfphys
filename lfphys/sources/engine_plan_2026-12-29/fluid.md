# Fluids and transport, plasma and MHD: how complete the engine is (key `fluid`, 2026-12-29)

Tree read: the working tree of 2026-12-29 (commit d6ef54d with the first electrostatics steps). Paths below are relative to `lfphys/lfphys/` in it.

**In one paragraph.** The area rests on one solver, `core.fluids.lbm`: 2-D, laminar, uniform density, constant temperature, fixed bodies. It is well made (balances to round-off, published benchmarks, live edits, a fast GPU kernel) but it is the only field
equation of the area that the engine solves. Heat conduction, diffusion in a body, convection by buoyancy, free surfaces, surface tension, waves on water, compressible flow, shocks, 3-D flow and so turbulence, potential flow, kinetic theory of gases, plasma and MHD are absent.
What else touches fluids is measured correlations for single shapes (drag, lift, one Nusselt formula), each made for one bench. 20 steps close the holes (tier A), 16 add depth (B), 4 are speciality (C).

**How this was checked.** Docstrings, ABOUT, signatures and refusals were read; the absences were searched for by words over all `*.py`. Two small runs on the tree of that day (1 CPU, the project's container) gave the numbers marked *(run)*. Everything named as a benchmark or a method below that is not marked is from memory, not looked up: the builder fetches and quotes it first.

---

## 1. What the engine has

| topic | modules | what a user can do with it | error known? | depth |
|---|---|---|---|---|
| Viscous incompressible flow | `core.fluids.lbm` (3541 lines) | 2-D only. Own bodies (disk, rectangle, polygon, mask), added and moved at any moment; walls, lid, inlet, outlet, periodic; a uniform force; viscosity and density live; drag, lift, torque; CPU = GPU bit for bit, up to 965 Mnode/s | Mach and grid Reynolds numbers and exact balances in every run; no grid-error estimate per run; DFG 2D-1 and Ghia Re 100 in bounds, DFG 2D-2 lift and drag maxima outside | partial, solid |
| Diffusion | the dye in `core.fluids.lbm` | a passive scalar in the same 2-D flow, no feedback on it; a floor on D and a numerical diffusion −(τ−½)u² along the flow | stated and measured | one case |
| Diffusion of particles | `core.md` (MSD, Langevin bath) | self-diffusion of a molecular model | statistical | partial (another area) |
| Hydrostatics | buoyancy in `core.mechanics.particle.Medium`, `oscillators`; the rest state of the LBM | ρ_f V g of a fully immersed body whose volume is given; no pressure on a surface, no floating | exact | one formula |
| Creeping flow | `core.mechanics.drag`; the spheroid in `theories.models.oil_grains` | a sphere (with Oseen's error and a bound on the history force), one spheroid broadside | yes | special shapes |
| Added mass | constants ½, 1, (8/3)ρa³ in `particle`, `oscillators` | sphere, cylinder, disc | exact | special shapes |
| Drag and lift at finite Re | `theories.models.drag_quadratic`, `drag_cylinder`, `magnus` | smooth sphere, long cylinder, disc, spinning sphere, in declared ranges, with bands | bands from the data | correlations |
| Convection of heat | `nusselt` inside `theories.models.resistance_wire` | horizontal cylinder in still air; the published formulas differ by −14 … +31 % at the bench's Rayleigh numbers | that band | one bench |
| Conduction of heat | the fin formula in `resistance_wire.end_conductance`; the 1-D tungsten filament being built (a step of that day) | a wire between two terminals | against a boundary-value solver | one bench |
| Fluid data | `core.data.fluid_properties`, `core.data_alloys.air_at` | ρ and µ of water at 1 atm, 0.01–40 °C; air −50 … 100 °C; air's c_p, µ, k 250–1000 K | sources, checks | two fluids |
| Plasma | the Drude pole of `core.em.fdtd`; one charge in static fields, `core.em.charge_orbit` | a cold, unmagnetised medium for light; one orbit without radiation or space charge | yes | one case |

**Coupling.** None in the area. Temperature does not act on a flow, a flow does not carry heat, moves no body, and carries no current. **Own material:** ν, ρ, D as numbers, yes; a liquid by name other than water or air, no.

**What the solver refuses in ordinary life** *(run)*: water at 0.1 m/s in a 0.2 × 0.1 m tank on 1 mm cells (grid Reynolds number 100 against a limit of 25); Earth's gravity in a 0.1 m deep tank with u_max = 0.1 m/s (rest density off by 0.49 against 0.045). Both refusals are right for that scheme. They show why a second, general solver is needed and not only a third dimension.

---

## 2. Gaps

Evidence "none" = no match over all `*.py` of the engine for the words given.

### Tier A: cannot be computed at all

| topic | missing | evidence | why it matters |
|---|---|---|---|
| Heat conduction, diffusion in a body | ρc ∂T/∂t = ∇·(k∇T) + q in any body, melting included | "heat equation", "heat conduction", "thermal diffusivity": none | Fourier's law is a basic law; every device that warms up needs it (wires, cores, lamps, magnets) |
| Buoyant convection, conjugate heat | a flow driven by its own temperature | `set_gravity` takes one uniform vector (`core/fluids/lbm.py:2212`); the dye is "passive" (ABOUT) | cooling of everything in air; LL VI ch. V |
| Fluid statics | pressure in any vessel, forces on walls, floating, stability | "hydrostatic" only for the LBM's rest state and a sphere's buoyancy | first chapter of every course |
| Surface tension | Young–Laplace surfaces, contact angle, capillary forces | "surface tension", "capillary": only a glass maker's title in `core/data.py` | LL VI ch. VII |
| Free surfaces, two fluids | drops, bubbles, jets, sloshing, breaking | no interface in any module | the commonest flows there are |
| Waves on water | dispersion, tides, solitons, shallow water | "water wave": none ("shallow" and "tide" only of gratings, wells and stars); "wave equation" only in the paraxial beams, a spring and `sorkin` | LL VI §12–14; Feynman I-51 |
| Ideal flow of any body | potential flow, Bernoulli pressure, added-mass tensor, airfoil lift | "potential flow" only in words beside constants | LL VI ch. I; Feynman II-40 |
| Compressible flow, shocks | Euler and Navier–Stokes of a gas | "shock", "mach": only the LBM's own; the shock tube of plan item P8 "left for later" (STATUS V41 x) | LL VI ch. IX–XII |
| Turbulence | 3-D flow, spectra, statistics, mean flow | "turbul": only in words on the drag crisis; no 3-D lattice (V41 q) | LL VI ch. III; 2-D has no vortex stretching, so no cascade to small scales |
| Kinetic theory of gases | Boltzmann's equation, viscosity and conductivity from a force law, rarefied flow | "Chapman", "Boltzmann equation", "Fokker": none; `core.md` gives no viscosity or conductivity | LL X ch. I; it is what ties `core.md` to the fluid equations |
| Plasma waves and instabilities | dielectric tensor, Landau damping, two-stream | "plasma": only the Drude pole; "Debye length", "Vlasov": none | LL X ch. III–VI |
| Kinetic plasma | Vlasov–Poisson, Vlasov–Maxwell with many charges | same; `charge_orbit`: "The charge feels them and does not change them" | the law of plasma |
| Magnetohydrodynamics | MHD in any form | "magnetohydro", "MHD", "Alfvén": none | LL VIII ch. VIII |

### Tier B: only in special cases

| topic | missing | evidence |
|---|---|---|
| Incompressible flow | 3-D; axisymmetric; high contrast of ρ and µ; the Stokes limit without a sound speed; strong gravity | ABOUT of `lbm`: "2-D, uniform density, uniform body force" |
| Bodies carried by a flow | falling, floating, rolling, flutter | "obstacles do not move (their surface may)" |
| Creeping flow | resistance tensor of any body, walls near by, several bodies | sphere and one spheroid only |
| Particles, bubbles in a flow | Maxey–Riley in a given flow, bubble dynamics | `Medium`: "A fluid at rest around the body" |
| Hydrodynamic stability | critical Reynolds, Rayleigh, Taylor numbers, growth rates | "Orr", "Bénard", "Kelvin–Helmholtz": none |
| Boundary layer, lubrication, pipes, porous bodies | the standard approximations of (b) | none in `theories.approx` |
| Fluid and thermal data | k, c_p, σ, p_sat, c, D for more than two fluids; solids beyond four alloys, copper and tungsten | §1 |
| Radiative exchange | several surfaces that see each other | ε σ (T⁴ − T_a⁴) to one surrounding only |
| Correlations against the law | C_D, C_L, Nu are taken, never computed | §1 |

Tier C: relativistic fluids, plasma equilibrium of a tokamak, non-Newtonian fluids, boiling and flames.

**Next door, not planned here:** sound as linear waves (no acoustic wave equation is in the engine at all: the waves area should own it; `FLUID-7` gives its nonlinear limit); equations of state and phase diagrams (thermodynamics); free 3-D rigid bodies (`core.mechanics.rigid` is planar bench parts); Bose–Einstein and superfluid flow (many-body physics).

---

## 3. Steps, in the order I would build them

Three choices shape the list.

1. **Two base solvers carry most of it.** An elliptic/parabolic solver on a graded grid with bodies cut into its cells (`FLUID-2`) serves conduction, diffusion, steady currents, porous flow, the pressure of an incompressible flow and Poisson's equation of a plasma. A finite-volume solver of conservation laws (`FLUID-7`) serves gas dynamics, shallow water, MHD and relativistic fluids: a new law is a flux function and its wave speeds.
2. **The general incompressible solver is a finite-volume projection method (`FLUID-8`), not a larger lattice Boltzmann.** Real water with real air (density ratio 830), Stokes flow, strong gravity and floating bodies are natural there and hard on a lattice. The lattice Boltzmann solver grows to 3-D (`FLUID-10`): cheap, since its kernel generator exists, the fastest route to resolved turbulence on GPU 0, and an independent second method.
3. **Every run states an error.** `estimate()` on each solver: two grids or two orders for the asked quantity, beside the exact balances of mass, momentum and energy. This is the pattern `core.em.electrostatics` set ("made from the solution itself").

Once 1, 2 and 3 stand, these lanes do not wait for each other: {4, 8, 9, 11}, {7, 17, 13}, {10, 20}, {14, 15, 16}, {18, 19}, {5, 6, 12}. Steps 3, 7, 14 and 18 need nothing and can start at once.

### Tier A

**FLUID-1. Bodies: one geometry for every field solver.** `core.shapes`. Signed distance and normal for sphere, ellipsoid, cylinder, cone, box, half-space, torus, polygon, prism, body of revolution; union, intersection, difference; shift, rotation, motion; `Mesh`: a closed triangulated surface (STL, read by own code; refused if open or inconsistently oriented; inside by the winding number). For any body: volume, centroid, inertia tensor, area; for a grid: volume fraction, open fraction of each face, wall area and normal per cell, with the closure Σ A n = 0 to round-off.
Reuses `core.em.fdtd_geometry` (its shapes and `cut_fraction` move here, re-exported). Existing solvers keep their classes; adapters let `lbm`, `fdtd` and `magnetostatics` take a `core.shapes` body. Checks: closed volumes and inertia tensors; polyhedra exact by the divergence theorem against quadrature of the distance function; second order of the cell fractions; the adapters bit for bit on existing shapes.
Needs: agreement with the electromagnetic and mechanics areas (same wish). Size 1. Risk: scope creep into a CAD kernel; no STEP, no meshing.

**FLUID-2. The elliptic and parabolic base solver.** `core.pde` (`Grid`: Cartesian, cylindrical r–z, spherical r, graded; `Elliptic`; `Parabolic`). −∇·(K∇u) + c u = s with K scalar or tensor, jumping between materials; bodies cut into cells; boundary: value, flux, Robin, periodic, a jump across a contact layer. Conjugate gradients with multigrid, taken out of `core.em.magnetostatics` (`_Multigrid`, `_pcg`), a matrix-free GPU version for uniform grids, a kernel in `core.backend`. Time: TR-BDF2 with its embedded error, as in `theories.approx.circuits`.
Error: Richardson on three grids for a chosen functional. Checks: manufactured solutions, second order at a curved interface; a sphere of another K in a uniform field (`magnetostatics.sphere_in_field`); S23's plates against `core.em.plane_section`; an FFT/cosine solver on uniform boxes to 1e-11. Needs 1. Size 1. Risk: large jumps of K at cut cells slow the multigrid; the direct solver stays for small grids.

**FLUID-3. Fluids and solids by name.** `core.data_fluids`, `core.data_thermal`: `fluid("glycerol", T, p)` → ρ, µ, k, c_p, β, σ, p_sat, c, Pr, D in water or air, each with source, range and band; `solid("oak", T)` → ρ, c, k, melting point, latent heat, emittance. Water: IAPWS-95 with the releases for viscosity, conductivity and surface tension (free, each with a table of check values), so the 40 °C and 1 atm limits go. Others (about 12 fluids, 20 solids) from Lienhard and Lienhard's tables, already a source here. One air: `fluid_properties` and `air_at` read one table.
Checks: every printed row; the releases' check tables; identities (c_p − c_v, sound speed from the equation of state). Needs: `STAT-2` of `stat.md` plans the same reference equations (ρ, c_p, k, µ, w, latent heat of real fluids): build them once there; this step then is only σ, D, the liquids STAT-2 does not carry, the solids' thermal data and the common `fluid()`/`solid()` interface. Size 1. Risk: a free surface-tension source for organic liquids is not confirmed; a fluid without one refuses σ.

**FLUID-4. Heat conduction and diffusion in any body.** `core.heat.conduction`. ρc(T) ∂T/∂t = ∇·(k(T)∇T) + q in several materials of `core.shapes`, 1-D to 3-D and axisymmetric; anisotropic k; surfaces: temperature, heat flux, h(T)(T − T_f), εσ(T⁴ − T_s⁴), contact resistance; melting and freezing by the enthalpy form. Sources: Joule heat (the same operator with σ(T), solved together), any array (eddy currents, absorbed light). The same class with D for a concentration.
Checks: Fourier and Bessel series of slab, cylinder, sphere; the fin; Neumann's melting front; Kohlrausch's T_max² = T_end² + U²/4L; heat balance to round-off. Second method: walk on spheres, a Monte Carlo that needs only the signed distance and works for any body. Compares `resistance_wire.end_conductance` and the new filament with the law. Needs 1, 2, 3. Size 1. Risk: strong k(T) and radiation need a damped Newton.

**FLUID-5. Fluids at rest.** `core.fluids.statics`. dp = ρ(p, T, z) g dz: layers of liquids, compressible air (the standard atmosphere), a rotating vessel, joined vessels, level rise by a dipped body; force and moment on any face or mesh. Floating of any mesh with any mass distribution: *all* resting attitudes as minima of the potential energy, righting moment against heel, metacentric heights, periods of heave and roll (added mass from 12).
Checks: a homogeneous square log floats flat only below the density ratio 0.2113 or above 0.7887 ((3 ∓ √3)/6); Archimedes' paraboloid; force = −dU/dz; clipped polyhedra against cell volumes. Needs 1, 3. Size 1. Low risk.

**FLUID-6. Surfaces shaped by surface tension.** `core.fluids.capillary`. The energy σA − σ cos θ A_wet + ∫ρgz dV with given volumes. (a) Plane and axisymmetric shapes by the Young–Laplace equation along the arc: sessile and hanging drop, bubble, meniscus at a wall, in a tube, round a wire, bridge, with the loss of stability (largest hanging drop). (b) Any shape: a triangulated surface that minimises the energy, contact lines on walls and bodies, the force on a floating needle or a ring. `theories.approx`: Jurin's rise, spherical cap.
Checks: cap without gravity; the plane meniscus in closed form; the catenoid's last separation 1.3255 radii; a bridge unstable beyond L = 2πR; (a) against (b). Needs 1, 3. Size 1. Risk: mesh quality of (b); remeshing kept simple, large topology changes refused (they belong to 11).

**FLUID-7. Conservation laws; gas dynamics with shocks.** `core.fluids.conservation` (frame) and `core.fluids.gas` (Euler). ∂U/∂t + ∇·F(U) = S in 1-D, 2-D, 3-D and axisymmetric: limited linear and fifth-order WENO reconstruction, HLLC fluxes, third-order SSP time steps, positivity kept, conservation to round-off; CPU and CuPy. Equations of state: ideal gas, c_p(T), stiffened gas (water). The exact Riemann solver for them. Closed forms beside it: normal and oblique shock, Prandtl–Meyer fan, nozzle, Rayleigh and Fanno flow.
Checks: Sod's tube against the exact solution (p* = 0.303130, u* = 0.927453 *(run)*); Sedov's blast; the smooth vortex for the order; Noh; small amplitudes give the speed of sound. Second method: the exact solver, and random-choice (Glimm) in 1-D. Closes STATUS V41 (x). Needs nothing. Size 1. Risk: carbuncle at strong grid-aligned shocks (a switch to HLL there, stated).

**FLUID-8. The general incompressible solver, plane and axisymmetric.** `core.fluids.flow`. ρ(∂u/∂t + ∇·uu) = −∇p + ∇·[µ(∇u + ∇uᵀ)] + ρg + f, ∇·u = 0, with ρ and µ fields; swirl. Staggered graded grid; viscous terms implicit, so creeping flow needs no small steps; divergence removed exactly by `core.pde`; walls by the open face fractions of 1; inlets, outlets without reflections (no sound in the scheme), slip and moving walls; gravity of any size, a rotating frame. Kinetic-energy budget: work = dissipation + storage. Two halves: (a) solver without bodies; (b) bodies, forces and torques two ways (surface stress, momentum balance).
Checks: Poiseuille, annulus, Couette start-up, Kovasznay, Taylor–Green, Stokes's sphere, spin-up; Ghia at Re 100 and 1000; DFG 2D-1 and 2D-2 (where the lattice solver misses the bounds, cause open: V41 (p)); a sphere at Re ≤ 200. Second method: `core.fluids.lbm`. Needs 1, 2. Size 2. Risk: accuracy of wall stress in thinly cut cells is the hard part; time for it is in (b).

**FLUID-9. Convection: heat and matter carried by the flow and driving it.** `core.fluids.convection` on 8 and 4. Temperature and concentrations with sources; buoyancy by Boussinesq's approximation and, without a small ΔT, the low-Mach equations with ρ = pM/RT and all properties of T; solids in the flow conduct (4). Nu, and the heat balance to round-off.
Checks: the heated square cavity at Ra 10³–10⁸ (de Vahl Davis; Le Quéré); onset between plates at Ra 1707.762 *(run)*; forced convection in a pipe, Nu 3.657 and 48/11. It then *computes* the loss of a horizontal wire at Ra 0.01–10⁴, where `resistance_wire`'s correlations disagree by −14 … +31 %. Needs 3, 4, 8. Size 1. Risk: at Ra ≪ 1 the plume needs a domain of 10³ diameters (graded grid, an outer-solution boundary).

**FLUID-10. Lattice Boltzmann in 3-D.** `core.fluids.lbm3` with the kernel generator, link tables, balances and side types of `lbm` shared, not copied. D3Q19 and D3Q27, TRT and a regularised or cumulant collision for high Reynolds numbers; Bouzidi walls for `core.shapes` bodies; a force field in space (buoyancy, Lorentz) instead of one vector; temperature on D3Q7. In-place streaming: 152 B per node in fp64, so 256³ takes 2.6 GB.
Checks: square duct series; sphere at Re 100 and 300; Taylor–Green vortex at Re 1600 against the published dissipation curve; the 2-D solver recovered on one layer; convection onset. Second method: 22, 20. Needs 1. Size 1. Risk: long runs on GPU 0 meet the temperature guard; fp32 only after a validation table.

**FLUID-11. Two fluids with a free surface, plane and axisymmetric.** `core.fluids.interface`. A volume fraction moved exactly conservatively with a plane in each cell (`cut_fraction` gives its volume), the momentum moved with the same fluxes (needed at the ratio 830), surface tension from height functions balanced against the pressure gradient, static contact angle. Two halves: (a) transport and coupling; (b) surface tension and contact lines.
Checks: Zalesak's disk; a drop at rest keeps still to round-off once its shape is reached; damping and frequency of a capillary wave (Prosperetti); Lamb's drop oscillations; Rayleigh–Plateau growth; the rising-bubble benchmark (Hysing et al.); a collapsing column (Martin and Moyce); rest shapes against 6, waves against 13. Needs 3, 8. Size 2. Risk: the hardest numerics of the list. Basilisk is GPL: comparison only as a one-off outside the repository.

**FLUID-12. Potential flow of any body.** `core.fluids.potential`. Laplace's equation outside or inside any mesh or profile by surface panels, on the electrostatics' panel kernel (`core.em.panels`, being built: same single layer); onset flow of any form, a body that moves and turns; velocity, Bernoulli pressure, the 6 × 6 added-mass tensor, walls and a free surface at low frequency by images; plane airfoils with Kutta's condition: circulation, lift, moment.
Checks: sphere, Lamb's ellipsoids, disc 8/3 ρa³, two spheres; Joukowski's airfoil exactly; no drag; against 2. Replaces the constants of `particle` and `oscillators` by a computed tensor (they stay as checks). Needs 1, panels. Size 1. Risk: lift is valid only without separation: say so, refuse beyond a stated incidence.

**FLUID-13. Waves on water.** `core.fluids.waves`. Exact linear waves on any depth with surface tension: any starting surface, moving pressure (ship and Kelvin wakes), particle paths, energy flux; steady nonlinear waves to the highest (Fourier–Stokes); nonlinear irrotational evolution by the high-order spectral method. `theories.approx`: shallow water (a flux function for 7, with a dry bed), KdV and its solitons in closed form.
Checks: ω² = (gk + σk³/ρ) tanh kh; Kelvin's angle 19.47°; the limiting steepness 0.141; KdV two-soliton solution; Stoker's dam break; 11. Needs 3, 7. Size 1. Breaking is refused here (11 does it).

**FLUID-14. Linear waves in plasma.** `core.plasma.waves`, `core.plasma.parameters`. Plasma frequency, Debye length, gyroradius, Coulomb logarithm, collision times, Spitzer resistivity with their validity (number in the Debye sphere, coupling, degeneracy). The dielectric tensor: cold, any number of species, magnetised (Stix); hot, by the plasma dispersion function (scipy's `wofz`) and Bessel sums; every root ω(k) in a region of the complex plane counted by the argument principle, so none is missed.
Checks: Landau damping at kλ_D = 0.5: ω = 1.415662, γ = −0.153359 (0.3: 1.159846, −0.012620) *(run)*; two-stream limits; whistler, Alfvén, Bernstein; the Drude pole of `fdtd` as the cold limit; Faraday rotation. Needs nothing. Size 1.

**FLUID-15. The Vlasov equation on a grid.** `core.plasma.vlasov`. ∂f/∂t + v·∇f + (q/m)(E + v × B)·∂f/∂v = C[f], with Poisson's or Ampère's law, 1-D and 2-D in space with 1 to 2 velocities (2 + 2 on GPU: 64² × 128² = 0.5 GB), split conservative high-order steps, several species, Dougherty's collisions.
Checks: 14 for damping and growth; free streaming exactly; number, momentum, energy; plasma echo; trapping. No particle noise: it is the reference for 16. Needs 2 (Poisson), 14. Size 1. Risk: filaments below the velocity grid; the time of recurrence is reported.

**FLUID-16. Kinetic plasma with particles.** `core.plasma.pic`. Many charges in their own electrostatic field and a given B, 1-D to 3-D space, three velocities: relativistic Boris/Vay steps, splines of order 1–3, walls that absorb, emit and charge (sheath, diode), circuits at the electrodes, any `core.shapes` electrode through 2. Energy- and momentum-conserving forms; noise estimated from independent halves of the particles.
Checks: 14, 15; Child–Langmuir's law; the sheath's potential drop; one particle against `core.em.charge_orbit`. Needs 2. Size 1. Risk: grid heating when Δx > λ_D: refused or stated.

**FLUID-17. Magnetohydrodynamics.** `core.plasma.mhd`: a flux function of 7. Ideal and resistive MHD, 1-D to 3-D, HLLD fluxes, ∇·B = 0 to round-off by constrained transport, viscosity, conduction, gravity. Linear waves (fast, slow, Alfvén) in closed form.
Checks: circularly polarised Alfvén wave (exact, nonlinear); Brio–Wu and Ryu–Jones tubes; Orszag–Tang; field loop; Hartmann's channel (exact, resistive and viscous); the tearing rate; no field → 7 bit for bit. Second method: 16 on scales above the gyroradius. Needs 7. Size 1. Risk: strong diffusion needs implicit steps (2).

**FLUID-18. Transport coefficients from the force between molecules.** `core.kinetic.transport`. Classical scattering angle and collision integrals Ω^(l,s)(T) for any pair law of `theories.models.interatomic`, Chapman–Enskog's µ, k, D and thermal diffusion of a gas and a mixture to higher order in Sonine polynomials.
Checks: hard spheres (exact ratios 1.016, 1.025, 1.019), Maxwell molecules (first order exact); tabulated Lennard-Jones integrals; noble gases against 3. Second method: `core.md` by Green–Kubo's formula and by driven shear (functions added here to `core.md.observables`). **The same step as `STAT-12`: build once.** Size 1.

**FLUID-19. Boltzmann's equation by simulation.** `core.kinetic.dsmc`. Bird's direct simulation: free flight and stochastic collisions (hard, variable-hard and variable-soft sphere) in cells, 0-D to 3-D, mixtures, rotation, walls with partial accommodation, `core.shapes` bodies. Also a linearised BGK solver for channels.
Checks: relaxation of the Bobylev–Krook–Wu solution (exact); effusion; heat and momentum flux from free molecules to continuum (Knudsen's minimum); µ against 18; the structure of a shock; Fourier and Navier–Stokes at small Knudsen number against 4 and 8. Measures where the fluid equations end. **The same work as `STAT-13` (2 steps there): build once;** what this area adds is `core.shapes` bodies and the comparison with 4, 7 and 8. Needs 1, 18. Size 1. Risk: noise at low speed: the mean velocity in a cell of air at 20 °C needs about 10⁷ samples for ±0.1 m/s and 10¹¹ for ±1 mm/s; a request beyond the budget is refused with the count.

**FLUID-20. Turbulence resolved.** `core.fluids.spectral`: Navier–Stokes (and a scalar, and MHD) in a periodic box by Fourier modes, 2-D and 3-D, exact projection, dealiased, on GPU 0 (256³ in fp64). `tools.turbulence`: spectra, structure functions, dissipation, Reynolds stresses with statistical errors, for 8, 10, 20.
Checks: Taylor–Green at Re 1600; the energy budget to round-off; Kolmogorov's third-order law −(4/5)εr with its finite-Reynolds correction; 10. A channel at Re_τ 180 by 10 against the published statistics (Moser, Kim and Mansour): about 26 million nodes and 5·10⁵ steps, an estimated 8 h on GPU 0 at half the 2-D rate, in pieces because of the temperature limit. Needs 10. Size 1.

### Tier B

**FLUID-21. Stability of flows.** `core.fluids.stability`: perturbations exp(ikx + st) of any layered state (velocity, temperature, density, rotation, interface) by Chebyshev collocation: growth rates, critical numbers, transient growth. One eigenvalue solver for Orr–Sommerfeld, Rayleigh–Bénard, Taylor–Couette, Kelvin–Helmholtz, Rayleigh–Taylor with viscosity and surface tension, Bénard–Marangoni, Plateau–Rayleigh. Checks: Re_c = 5772.222 at α = 1.02056 and Ra_c = 1707.762 *(run: a prototype of about 25 lines gives both)*, free surfaces 27π⁴/4 = 657.511; growth in 8, 9, 11. Size 1.

**FLUID-22. The general solver in 3-D.** `core.fluids.flow` with a third axis and CuPy kernels (multigrid included), heat and species (9). Checks: DFG 3D-1Z; sphere at Re 100–300; duct; against 10 and 20. Needs 8, 9. Size 1. Risk: 256³ in 11 GB leaves little room; graded grids instead.

**FLUID-23. Rigid bodies moved by the flow.** `core.fluids.bodies`: bodies and pressure solved as one symmetric system, so a light body in a heavy fluid is stable; contacts with a lubrication correction; floating with 11. Checks: a falling sphere (ten Cate's measurements), Jeffery's orbits in closed form, added-mass start (12), rest attitudes (5), heave decay. Needs 8, 22 and a free 3-D rigid body (mechanics). Size 1. Risk: contact is a model.

**FLUID-24. Free surfaces in 3-D, moving contact lines.** 11 with a third axis on GPU, contact-angle hysteresis (Cox–Voinov, a model with a slip length, in `theories.models`). Checks: Lamb's modes, oblique bubbles, jet break-up, 6(b). Needs 11, 22. Size 1. Risk: cost.

**FLUID-25. Viscous and conducting gas with bodies.** 7 with viscous and heat fluxes, `core.shapes` bodies in cut cells, slip and heated walls, sponge outlets. Checks: shock inside structure exactly at Pr = 3/4 (Becker), compressible Couette, oblique shock at a wedge, blunt-body stand-off, low Mach against 9, sound against closed forms. Needs 1, 7. Size 1. Risk: tiny cut cells limit the step (redistribution).

**FLUID-26. Turbulence models.** `theories.models.turbulence`: large eddies (Smagorinsky, WALE, dynamic) in 8, 10, 22; mean flow (k–ω SST, Spalart–Allmaras) with wall laws; log law, Colebrook. Each with its measured difference from 20's resolved channel and from data. Checks: channel, pipe friction, flat plate, backward step. Needs 20, 22. Size 1. The models' spread is the error; no claim beyond it.

**FLUID-27. The standard reductions.** `theories.approx.boundary_layer` (Prandtl's equations marched with heat, to separation), `lubrication` (Reynolds' film and bearing, Hele-Shaw, coating films), `porous` (Darcy, Forchheimer by 2), `hydraulics` (Bernoulli with losses, pipe networks, Venturi, siphon, water hammer). Checks: Blasius 0.332057 *(run)*, Falkner–Skan's separation −0.19884, slider bearing, Theis's well; each against 8 with the difference tabulated. Needs 2, 8. Size 1.

**FLUID-28. Creeping flow of any body.** `core.fluids.stokes`: boundary integrals over any mesh: 6 × 6 resistance and mobility, walls, several bodies, drops of another viscosity, hence Brownian diffusion of any body. Checks: sphere, Oberbeck's spheroids, two spheres (Stimson and Jeffery), wall (Faxén, Brenner). Replaces the formulas in `drag` and `oil_grains` as checks. Needs 1. Size 1.

**FLUID-29. Particles, drops and bubbles in a flow.** `core.fluids.particles`: Maxey–Riley with the history force in any flow of the engine (field on a grid or closed form), Brownian motion, collisions, feedback on the flow; a bubble's radius (Rayleigh–Plesset, Keller–Miksis). Checks: oscillating sphere (`oscillators.stokes_sphere`), exact settling with history, Taylor–Aris dispersion, Rayleigh's collapse time 0.915 R√(ρ/p). Needs 3, 8. Size 1.

**FLUID-30. Electromagnetic particles.** Charge-conserving currents (Esirkepov) in `core.em.fdtd`, its boundaries and GPU kernels. Checks: 14's light waves, Weibel growth, a charge's radiation against `core.em.charges`, plasma mirror, wake field. Needs 16 and a current hook in `fdtd`. Size 1. Risk: memory: 10⁸ particles take about 5 GB of GPU 0; numerical Cherenkov growth of relativistic streams.

**FLUID-31. MHD beyond one fluid.** Hall term, electron pressure, two temperatures, Braginskii's anisotropic conduction and viscosity, ambipolar drift; reconnection. Checks: whistler branch, GEM reconnection's rates, anisotropic ring diffusion. Needs 2, 17. Size 1.

**FLUID-32. Collisions and discharges.** Coulomb collisions of pairs (Takizuka–Abe) and electrons with gas atoms (measured cross sections) in 16; an electron Boltzmann solver (two-term) for swarm coefficients; drift–diffusion fluid of ions and electrons on 2. Checks: Spitzer's resistivity, relaxation times; Townsend coefficients of argon and nitrogen; Paschen's curve against `air_breakdown`. Needs 2, 16. Size 1. Risk: cross-section sets (LXCat) have their own terms: check before use, else digitised open papers.

**FLUID-33. Charges in slowly varying fields.** `core.plasma.orbits`: extends `charge_orbit` to fields in time, radiation reaction, many charges at once; guiding centres (`theories.approx`) with drifts and invariants, mirror, dipole belt, tokamak field. Checks: invariants, bounce and drift periods in a dipole, full orbit against guiding centre as the gyroradius falls. Size 1.

**FLUID-34. Vortices and wings.** `core.fluids.vortices`: point vortices, filaments with a core, vortex sheets and rings; wings of finite span by a vortex lattice with a free wake. Checks: Hamiltonian invariants, Kelvin's ring and waves, Crow instability, elliptic wing's drag C_L²/(πΛ), 8. Reuses the straight-filament field of `core.em.magnetic_field`. Needs 12. Size 1.

**FLUID-35. Heat exchanged by radiation.** `core.heat.radiation`: grey diffuse surfaces that see each other, view factors by rays over `core.shapes` and in closed form, specular parts, a grey absorbing gas in between; a boundary condition of 4 and 9. Checks: discs, plates, spheres, reciprocity, closed enclosure, radiation shields. **The same work as `STAT-21`: build once;** what this area needs is the boundary condition. Needs 1, 4. Size 1.

**FLUID-36. The correlations against the law.** No new solver: 8, 9, 10, 22 compute C_D of sphere, cylinder and disc (Re 0.1 to 10³, further with 26 as a model), the lift of a spinning sphere, Nu of cylinder, sphere and plate, each with its grid error; tables in `core.data_flow`; `drag_quadratic`, `drag_cylinder`, `magnus`, `resistance_wire` get the measured difference in their ABOUT. Size 1 and a few nights of GPU 0. Risk: only the resolved range counts as law.

### Tier C

**FLUID-37.** Plasma equilibrium: Grad–Shafranov with a free boundary by 2, stability of simple pinches. Solov'ev's solutions. Needs 2, 17. Size 1.
**FLUID-38.** Relativistic fluid: special-relativistic Euler as a flux function of 7, exact Riemann solver. Needs 7. Size 1.
**FLUID-39.** Complex fluids: power-law, Bingham, Oldroyd-B in 8. Closed channel profiles. Needs 8. Size 1.
**FLUID-40.** Evaporation, boiling, one-step flames: 11 with latent heat, 7 and 9 with a reaction. Stefan flow, d² law, ZND detonation, laminar flame speed. Needs 9, 11. Size 1.

**Sum:** A 22, B 16, C 4 = 42 engine steps (40 items; 8 and 11 count twice). Items 18, 19 and 35 stand in `stat.md` too (STAT-12, 13, 21) and 3 in part (STAT-2): built once, they bring this list to 39. Longest chain: 1 → 2 → 8 (two) → 9 → 22 → 26 → 36, eight steps one after another. With only the first ten items built, the area already goes from one 2-D solver to conduction, convection, statics, surfaces, shocks and 3-D flow.

---

## 4. What should not be built

- **A general CFD package:** unstructured meshes, a mesher, dozens of turbulence closures. Cut cells on a graded grid reach the standard course.
- **A third family of flow solvers** (smoothed particles, multiphase lattice Boltzmann, level set beside volume fraction). Their errors are harder to state, and two independent methods are enough for a check.
- **More correlation modules, one per shape.** After 9, 10 and 36 a shape is computed. New correlations only where the law cannot be resolved (high Re), all in one place.
- **Separate modules for school devices** (hydraulic press, siphon, Venturi, barometer, geyser): arguments of 5 and 27.
- **Weather, ocean and climate models; gyrokinetic and tokamak transport codes; six-dimensional Vlasov solvers.** Beyond one 11 GB card and beyond the measure.
- **Detailed combustion chemistry.** Needs mechanism databases; one-step kinetics show the physics.
- **Zou–He boundaries and further options in the 2-D lattice solver** (V41 (s)). It is good enough as the second method; effort goes to 8 and 10.

---

## 5. Faults and duplications met

1. **The 2-D lattice solver misses DFG 2D-2, and the test pins the miss.** `tests/test_lbm_benchmarks.py:138–139` asserts cLmax within 0.976–0.983 *and below* the reference's lower bound 0.99, cDmax above its upper bound. The cause is open (V41 (p)). Honest, but a correct fix would fail the test. 8 decides who is right.
2. **At least eight geometry families** for the same bodies: `core/em/fdtd_geometry.py:72`, `core/fluids/lbm.py:355`, `core/em/magnetostatics.py:446`, `core/raytrace.py:86`, `core/em/induction.py:397`, `core/em/charge_orbit.py:89`, `core/optics/rays.py:1126`, `core/em/electrostatics.py:326`. A body defined for one solver cannot be given to the next: the main obstacle to coupling.
3. **The multigrid solver is private to magnetostatics** (`core/em/magnetostatics.py:738, 779`) and raises `magnetostatics.no_convergence`; `core/em/plane_section.py:176` factorises its own Poisson matrix.
4. **Two descriptions of air.** `core/data.py:813` (U.S. Standard Atmosphere) and `core/data_alloys.py:294` (Lienhard's table) give viscosities that differ by 0.34 % at 0 °C, 0.39 % at 20 °C and 0.77 % at 100 °C *(run)*; the second sits in a module on alloys. Within the table's own 0.3–3 %, but a drag and a cooling computed side by side use different air.
5. **A general law inside a device.** `nusselt` (`theories/models/resistance_wire.py:104`) is the engine's only convection law and belongs to a wire model. Line 264 there clamps the film temperature to 250–1000 K silently instead of refusing; the present alloys end far below, a new one might not.
6. **`Medium` promises less than its name.** `core/mechanics/particle.py:134`: a fluid at rest with ρ, µ and one scalar C_A given by hand; no flow, no temperature, no body shape.
7. **The dye's numerical diffusion** −(τ−½)u_a u_b (`core/fluids/lbm.py`, docstring "Dye") is stated but removable: an equilibrium of second order in u takes it out (its off-diagonal part needs the nine velocities). Worth doing with 10, which shares the code.
8. **`PLAN.md:105`** names the Euler shock tube in P8's scope with no note that it was left out; row 250 and STATUS V41 (x) say so.

---

## 6. The working definition of "complete"

It needs five changes for this area.

1. **"The law without a small parameter" is a ladder here, not a point.** Molecules → Boltzmann → Navier–Stokes → incompressible, ideal, boundary layer. Navier–Stokes is itself the small-Knudsen limit. Better: each rung is in the engine as a solver, with the measured place where it hands over to the next (19 measures one, 25 against 9 another).
2. **A law can be present and still not computable.** Resolved turbulence costs about Re³. The definition should ask for the *resolved range on this machine*, stated and refused beyond, and for models with a band above it. Otherwise turbulence is either "done" (the equation is in) or never done.
3. **"A closed form and a second method" is not enough** for turbulence, breaking waves, reconnection: no closed form exists. Add a third kind of proof: a published benchmark with its own uncertainty, plus exact balances in every run.
4. **Coupling and the error estimate should be conditions, not hopes.** Add (f): the solver takes any body and any material of the common libraries and exchanges heat, force, motion or current with its neighbours; (g): every result carries an error made from the run itself.
5. **For plasma "the law" must be named:** Vlasov–Maxwell with collisions. In full it has six dimensions. Complete here means: any 1-D and 2-D problem without noise, any 3-D problem with particles and a noise estimate, and MHD above the gyroradius.

By the amended definition the area is complete after the A and B steps; after A alone every class of phenomena of the course can be computed, much of it only in two dimensions.
