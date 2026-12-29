# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Merged steps of the engine plan: checks coverage, dependencies and sizes; prints the tables."""
import argparse, collections
ap = argparse.ArgumentParser(description=__doc__); ap.parse_args()
# id: (tier, size, deps, takes in, short name)
S = {}
def s(i, tier, size, deps="", takes="", name=""): S[i] = (tier, size, deps.split(), takes.split(), name)
# common base
s("REP", "F", 1, "", "", "repairs of silent wrong answers")
s("SHP-1", "F", 1, "", "MECH-6 FLUID-1 OPT-2 EM-1", "one library of bodies: distance, normal, ray hits, moments, closed meshes, pose")
s("SHP-2", "F", 1, "SHP-1", "", "cut cells and adapters: one body into the eight existing shape families")
s("MSH", "F", 2, "SHP-1", "MECH-12", "simplex meshes and finite elements")
s("ELL", "F", 1, "MSH", "EM-2", "the scalar elliptic and parabolic problem with a guaranteed bound")
s("GRD", "F", 1, "SHP-2", "FLUID-2", "the grid operator with cut cells and multigrid (CPU, GPU)")
s("MAT", "F", 1, "", "", "one Material record")
s("CPL", "F", 1, "ELL MECH-1 FLUID-4", "", "loads and time coupling between solvers")
s("STAT-3", "F", 1, "", "", "statistical errors, reweighting, counter-based random streams")
s("OPT-1", "F", 1, "MAT", "EM-5", "media: poles from tables, Kramers–Kronig, static eps, mixtures")
s("MECH-11", "F", 1, "MAT", "", "elastic, strength and acoustic data")
s("FLUID-3", "F", 1, "MAT STAT-2", "", "fluids and solids by name: surface tension, diffusion, thermal data")
s("MECH-1", "A", 1, "", "", "forces, events, ledger, N points")
s("MECH-2", "F", 1, "", "", "exact derivatives (jets) and symplectic integrators")
# mechanics A
s("MECH-3", "A", 2, "MECH-1 MECH-2", "", "Lagrange, Hamilton, constraints")
s("MECH-4", "A", 1, "MECH-2", "", "stability and chaos")
s("MECH-5", "A", 1, "MECH-1", "", "quadrature, classical scattering, adiabatic invariants")
s("MECH-7", "A", 1, "MECH-1 SHP-1", "", "rigid body in space, accelerating frames")
s("MECH-8", "A", 2, "MECH-1 MECH-3 MECH-7", "", "joints, ropes, drives, statics")
s("MECH-9", "A", 1, "MECH-1 SHP-1 MECH-7", "", "collisions of bodies")
s("MECH-10", "A", 2, "MECH-8 MECH-9", "", "contact with friction")
s("MECH-13", "A", 2, "MECH-11 MSH", "", "elastic statics, large and small strain")
s("MECH-14", "A", 1, "MECH-13", "", "vibrations and transients")
s("MECH-15", "A", 2, "SHP-2 MECH-11", "", "waves in gases, liquids and solids")
s("MECH-16", "A", 2, "MECH-11 MSH", "", "sound at one frequency, pipes, rooms")
s("MECH-17", "A", 2, "MECH-13", "", "plasticity, creep, internal friction")
s("MECH-18", "A", 2, "MECH-13 MECH-17", "", "cracks")
# fluids A
s("FLUID-4", "A", 1, "ELL MAT SHP-2", "", "heat conduction and diffusion in any body")
s("FLUID-5", "A", 1, "SHP-1 STAT-2", "", "fluids at rest, floating")
s("FLUID-6", "A", 1, "SHP-1 FLUID-3", "", "capillarity")
s("FLUID-7", "A", 1, "", "", "gas dynamics with shocks")
s("FLUID-8", "A", 2, "GRD", "", "viscous flow, plane and axisymmetric")
s("FLUID-9", "A", 1, "FLUID-8 FLUID-4 FLUID-3", "", "convection of heat and matter")
s("FLUID-10", "A", 2, "SHP-2", "", "lattice Boltzmann in 3-D")
s("FLUID-11", "A", 2, "FLUID-8 FLUID-3", "", "two fluids, free surface")
s("FLUID-12", "A", 1, "SHP-1", "", "potential flow, added mass, airfoils")
s("FLUID-13", "A", 1, "FLUID-7", "", "waves on water")
s("FLUID-14", "A", 1, "", "", "linear waves in plasma")
s("FLUID-15", "A", 1, "GRD FLUID-14", "", "Vlasov on a grid")
s("FLUID-16", "A", 1, "GRD FLUID-14 STAT-3", "EM-12", "particle-in-cell, electrostatic")
s("FLUID-17", "A", 1, "FLUID-7 GRD", "", "magnetohydrodynamics")
s("FLUID-20", "A", 1, "FLUID-10", "", "turbulence resolved")
# statistical A
s("STAT-1", "A", 1, "MECH-2", "", "a substance as one Helmholtz function")
s("STAT-2", "A", 2, "STAT-1 MAT", "", "water, ice, steam and six gases")
s("STAT-4", "A", 1, "", "", "ideal quantum gases")
s("STAT-5", "A", 2, "STAT-1", "", "partition functions, chemical and ionisation equilibrium")
s("STAT-6", "A", 2, "STAT-3", "", "one lattice sampler for any Hamiltonian")
s("STAT-7", "A", 1, "STAT-6", "", "critical phenomena")
s("STAT-8", "A", 2, "STAT-2 STAT-5", "", "mixtures, solutions, phase diagrams")
s("STAT-9", "F", 2, "STAT-3", "", "molecular dynamics for any material")
s("STAT-12", "A", 1, "STAT-3 STAT-9 MECH-5", "FLUID-18", "transport coefficients from the interaction")
s("STAT-13", "A", 2, "STAT-12 SHP-1", "FLUID-19", "Boltzmann's equation, rarefied gas")
s("STAT-14", "A", 2, "STAT-3", "", "stochastic dynamics, Fokker–Planck")
s("STAT-15", "A", 2, "STAT-3 SHP-2", "", "order-parameter fields")
s("STAT-16", "A", 2, "STAT-4 STAT-2", "QUANT-21", "superfluids")
s("STAT-17", "A", 2, "STAT-15 EM-3", "QUANT-20 EM-14", "superconducting bodies, with the critical state in EM-3's solver")
s("STAT-18", "A", 1, "STAT-4", "", "BCS gap, Mattis–Bardeen, Josephson elements")
s("STAT-20", "A", 2, "STAT-5 ELL", "", "electrolytes and electrochemistry")
s("STAT-21", "A", 2, "SHP-2 FLUID-4 OPT-1", "FLUID-35 OPT-37", "thermal radiation of real bodies")
s("STAT-22", "A", 1, "STAT-21", "OPT-24", "radiative transfer by ordinates, with conduction")
s("STAT-23", "B", 1, "OPT-1", "EM-26", "Casimir–Lifshitz force, near-field heat")
s("STAT-26", "A", 1, "STAT-15", "", "liquid crystals")
# em A
s("EM-3", "A", 2, "ELL OPT-1", "", "induced currents in bodies, plane and round an axis")
s("EM-4", "A", 1, "FLUID-4 CPL", "", "currents with heat: Seebeck, Peltier, Hall in a body")
s("EM-8", "A", 1, "MSH", "", "closed cavities: modes, losses, Q")
s("EM-10", "A", 1, "GRAV-1", "FLUID-33", "charges in any field, radiation reaction, drifts")
s("EM-11", "A", 1, "OPT-1", "", "a fast charge in a medium: Cherenkov, transition radiation")
s("EM-15", "A", 2, "", "QUANT-33", "micromagnetics, resonance")
s("EM-23", "A", 2, "MECH-13 MECH-14", "", "piezo-, pyro-, ferroelectrics")
# optics A
s("OPT-3", "A", 1, "OPT-1 SYM", "EM-6", "waves and rays in crystals")
s("OPT-4", "A", 1, "OPT-3", "", "stacks of anisotropic layers")
s("OPT-5", "A", 1, "OPT-4 SYM", "", "Faraday, Kerr, Pockels, photoelasticity")
s("OPT-6", "A", 1, "OPT-3 SHP-1", "", "rays in graded and moving media")
s("OPT-7", "A", 1, "", "", "partial coherence")
s("OPT-8", "A", 1, "OPT-7", "", "light as a random process")
s("OPT-9", "A", 1, "OPT-1", "", "spectral lines")
s("OPT-10", "A", 1, "FIELD-8", "", "light through a scattering medium, on the transport engine")
s("OPT-11", "A", 1, "STAT-2", "", "light scattered by molecules and fluctuations")
s("OPT-12", "A", 1, "OPT-1 SHP-2", "", "modes of any waveguide")
s("OPT-13", "A", 1, "", "", "modes of open resonators")
s("OPT-14", "A", 1, "OPT-9 OPT-13", "", "lasers by rate equations")
s("OPT-15", "A", 1, "OPT-3 OPT-5", "EM-13", "nonlinear propagation")
s("OPT-16", "A", 1, "OPT-8", "", "quantised modes of light")
s("OPT-17", "A", 1, "OPT-16 OPT-9", "QUANT-35", "atoms with quantised light")
s("OPT-18", "A", 1, "QUANT-9 QUANT-11", "QUANT-27", "diffraction of X-rays, electrons, neutrons")
# quantum A
s("QUANT-1", "A", 1, "", "", "the central field: bound and continuum states")
s("QUANT-2", "A", 1, "QUANT-1", "", "scattering theory")
s("QUANT-3", "A", 1, "", "", "angular momentum, systems of spins")
s("QUANT-4", "A", 1, "QUANT-1 QUANT-3", "", "atoms in fields and their light")
s("QUANT-8", "A", 1, "QUANT-3", "", "helium, H⁻, H₂⁺, H₂: a few charges exactly")
s("QUANT-9", "A", 2, "QUANT-1", "", "every atom: self-consistent fields")
s("QUANT-10", "A", 1, "QUANT-3", "", "the many-body operator engine")
s("QUANT-11", "F", 1, "", "", "crystals, Ewald, electrons in a periodic potential")
s("QUANT-12", "A", 1, "QUANT-11", "", "tight binding, topology")
s("QUANT-13", "A", 1, "QUANT-11 QUANT-12 STAT-4", "", "electrons in bands: heat and transport")
s("QUANT-14", "A", 1, "QUANT-11 STAT-9", "", "phonons, heat capacity, expansion")
s("QUANT-15", "A", 1, "GRD", "EM-16", "semiconductors: carriers and steady devices")
s("QUANT-17", "A", 1, "QUANT-1", "EM-17", "photoelectric, thermionic and field emission")
s("QUANT-18", "A", 1, "QUANT-3 QUANT-10 QUANT-12 STAT-6", "", "magnetism of matter")
s("QUANT-22", "A", 1, "QUANT-9", "", "the electron gas, screening, Fermi liquid")
s("QUANT-23", "A", 2, "QUANT-9 QUANT-11", "", "solids from first principles: energies")
s("QUANT-25", "A", 2, "QUANT-9", "", "molecules: mean field")
s("QUANT-26", "A", 1, "QUANT-25 QUANT-10 QUANT-1", "", "molecules: correlation, vibration, rotation")
# field A
s("FIELD-1", "A", 1, "", "", "particles and nuclides")
s("FIELD-2", "A", 1, "FIELD-1", "", "reaction kinematics, phase space")
s("FIELD-3", "A", 1, "FIELD-1", "", "one network: decay, activation, burning")
s("FIELD-4", "A", 2, "FIELD-1 MAT", "", "photons in any material")
s("FIELD-5", "A", 1, "QUANT-1 QUANT-2", "", "Dirac's equation in a central field")
s("FIELD-6", "A", 1, "FIELD-1 FIELD-4", "", "energy loss and range")
s("FIELD-7", "A", 1, "FIELD-4 FIELD-5 FIELD-6", "", "deflection, bremsstrahlung, annihilation")
s("FIELD-8", "A", 1, "FIELD-4 SHP-1 STAT-3", "", "the transport engine; gamma rays in bodies")
s("FIELD-9", "A", 2, "FIELD-6 FIELD-7 FIELD-8 FLUID-4", "", "charged particles in bodies, fields, heat")
s("FIELD-10", "A", 1, "FIELD-1 QUANT-1 QUANT-2", "", "nuclear structure models")
s("FIELD-11", "A", 1, "FIELD-1 FIELD-5 QUANT-1", "", "alpha and beta decay from the law")
s("FIELD-12", "A", 2, "FIELD-2", "", "any tree amplitude: QED")
s("FIELD-13", "A", 1, "FIELD-12", "", "electroweak, Higgs, QCD at tree level")
s("FIELD-14", "A", 1, "", "", "one loop of QED, strong fields")
s("FIELD-15", "A", 1, "FIELD-5 FIELD-14", "", "Lamb shift, hyperfine structure")
s("FIELD-16", "A", 2, "STAT-3", "", "gauge fields on a lattice")
s("FIELD-17", "A", 1, "FIELD-1 QUANT-1 QUANT-2", "", "nuclear reactions: resonances, optical model")
s("FIELD-18", "A", 2, "FIELD-8 FIELD-17", "", "neutrons: moderation, shielding, multiplication")
s("FIELD-19", "A", 1, "FIELD-1 FIELD-3 FIELD-17", "", "thermonuclear reactions")
s("FIELD-20", "A", 1, "", "QUANT-7", "Dirac and Klein–Gordon waves in time")
# gravity A
s("GRAV-1", "A", 1, "MECH-1", "", "relativistic mechanics")
s("GRAV-2", "A", 1, "SHP-1", "", "gravity of a body of any shape")
s("GRAV-3", "A", 1, "GRAV-2 MECH-1 MECH-7", "", "turning bodies and extra forces in orbit")
s("GRAV-4", "A", 1, "MECH-2", "", "any metric: curvature, geodesics")
s("GRAV-6", "A", 1, "STAT-4 STAT-1 STAT-5", "", "equation of state of stellar matter")
s("GRAV-7", "A", 1, "GRAV-6", "", "a star in equilibrium")
s("GRAV-8", "A", 1, "GRAV-2 GRAV-6 GRAV-7", "", "rotating figures, Roche lobes")
s("GRAV-9", "A", 1, "GRAV-2 GRAV-3 GRAV-7 MECH-11", "", "tides")
s("GRAV-10", "A", 1, "", "", "recombination")
s("GRAV-11", "A", 2, "GRAV-10", "", "linear perturbations of the Universe")
s("GRAV-12", "A", 1, "GRAV-11", "", "the microwave background and the data")
s("GRAV-13", "A", 1, "GRAV-4", "", "Einstein's equations in spherical symmetry")
s("GRAV-14", "A", 1, "FLUID-7 GRAV-4 GRAV-6", "FLUID-38", "relativistic gas")
s("GRAV-15", "A", 1, "GRAV-7 GRAV-13 GRAV-14", "", "collapse of a star")
s("GRAV-16", "A", 1, "GRAV-6 FIELD-3 FIELD-19", "", "opacity, burning, convection")
s("GRAV-17", "A", 1, "GRAV-7 GRAV-16", "", "a burning star")
# tier B
s("SYM", "F", 1, "QUANT-3", "", "point and space groups, tensors, selection rules (new)")
s("UNC", "F", 1, "MAT CPL", "", "bands of the data carried through any solver (new)")
s("KIN", "B", 1, "FIELD-3 STAT-5", "", "chemical kinetics and reaction-diffusion (new)")
s("ROT", "B", 1, "FLUID-8 FLUID-13", "", "rotating and stratified fluids (new)")
s("FSI", "B", 2, "FLUID-8 MECH-14 CPL", "", "elastic bodies in a flow (new)")
s("EKN", "B", 1, "STAT-20 FLUID-8", "", "electrokinetics; the nerve's cable (new)")
for i, n, d, t, nm in [
 ("MECH-19",2,"MECH-14 MECH-10","","elastic contact, origin of friction"),("MECH-20",2,"MECH-7 MSH","","strings, cables, beams, rods in space"),
 ("MECH-21",2,"MECH-13","","plates and shells"),("MECH-22",1,"MECH-3 MECH-4","","oscillations of any system"),
 ("MECH-23",1,"MECH-11","","waves in layers and crystals"),("MECH-24",1,"MECH-14 FLUID-4 MECH-16 CPL","","thermoelasticity; sound with a vibrating body"),
 ("MECH-25",1,"MECH-3","","sound rays, travel times"),("MECH-26",1,"MECH-16 FLUID-7","","loud sound"),("MECH-27",1,"MECH-13","","dislocations"),
 ("FLUID-21",1,"FLUID-3","","stability of flows"),("FLUID-22",1,"FLUID-8 FLUID-9","","the viscous solver in 3-D"),
 ("FLUID-23",1,"FLUID-22 FLUID-11 FLUID-12 MECH-7","","rigid bodies moved by the flow"),("FLUID-24",1,"FLUID-11 FLUID-22","","free surfaces in 3-D"),
 ("FLUID-25",1,"FLUID-7 SHP-2","","viscous gas with bodies"),("FLUID-26",1,"FLUID-20 FLUID-22","","turbulence models"),
 ("FLUID-27",1,"FLUID-8","","boundary layer, lubrication, porous bodies, pipes"),("FLUID-28",1,"SHP-1","","creeping flow of any body"),
 ("FLUID-29",1,"FLUID-8 FLUID-3","","particles and bubbles in a flow"),("FLUID-30",1,"FLUID-16","","electromagnetic particles"),
 ("FLUID-31",1,"FLUID-17","","MHD beyond one fluid"),("FLUID-32",1,"FLUID-16","","collisions and discharges"),("FLUID-34",1,"FLUID-12","","vortices and wings"),
 ("FLUID-36",1,"FLUID-9 FLUID-10 FLUID-22 FLUID-26","","correlations against the law"),("FLUID-40",1,"FLUID-9 FLUID-11 KIN","","evaporation, boiling, flames"),
 ("STAT-10",2,"STAT-9 QUANT-11","","charges in bulk, water models"),("STAT-11",2,"STAT-9","","Monte Carlo of particles, free energy"),
 ("STAT-19",1,"STAT-15 STAT-2 FLUID-4 STAT-6","","solidification, nucleation"),("STAT-24",1,"STAT-9 STAT-11","","a million atoms"),("STAT-25",1,"STAT-9","","theory of liquids"),
 ("EM-9",1,"","OPT-31","radiation of any source, multipoles, spectra"),("EM-18",3,"EM-3","","edge elements in 3-D"),("EM-19",2,"EM-3","","iron and magnets in the field solvers"),
 ("EM-20",1,"OPT-19 EM-8","","ports, energy ledger, SI front of the FDTD"),("EM-21",2,"SHP-1","","antennas and surfaces of any shape"),
 ("EM-22",2,"ELL OPT-20 MECH-13","","stress and force in matter, moving media"),("EM-24",2,"EM-3 EM-19 MECH-7","","machines: bodies moving in their own fields"),
 ("EM-25",2,"EM-3 EM-18 QUANT-15","","circuit elements from fields, active parts, noise"),
 ("OPT-19",2,"OPT-1 SHP-2 OPT-4","EM-7","FDTD in tensor media, second order at surfaces"),("OPT-20",1,"OPT-19 CPL","","heat and force of light"),
 ("OPT-21",1,"OPT-4 OPT-7","","a bench of wave elements"),("OPT-22",1,"SHP-2 OPT-4 OPT-6","","the ray scene: free, coated, crystal bodies"),
 ("OPT-23",1,"OPT-22 OPT-10","","the ray scene: scattering faces, GPU"),("OPT-25",1,"OPT-12","","one-way propagation"),
 ("OPT-26",1,"OPT-9 OPT-14","","Maxwell–Bloch"),("OPT-27",1,"OPT-15 OPT-25","","nonlinear beams"),("OPT-28",1,"OPT-19 OPT-15 OPT-14","","FDTD with nonlinear and active media"),
 ("OPT-29",1,"OPT-4 OPT-17","","emission near structures, light's force on atoms"),("OPT-30",1,"EM-10 SHP-1","","lenses and beams of charges, transfer matrices"),
 ("OPT-32",1,"OPT-1 OPT-10 OPT-18 FIELD-4","","X-ray optics and tubes"),("OPT-33",1,"OPT-20","","shells and clusters of spheres"),
 ("OPT-34",1,"SHP-2 OPT-20","","scattering by a body of any shape"),("OPT-35",1,"OPT-4","","crossed and conical gratings"),("OPT-36",1,"SHP-2","","photonic crystals"),
 ("QUANT-5",1,"QUANT-1 QUANT-3","","perturbation theory, WKB, golden rule"),("QUANT-6",1,"","","two and three interacting particles: masses, symmetry, outputs"),
 ("QUANT-16",1,"QUANT-15 FLUID-4 CPL","","devices with heat, light and circuits"),("QUANT-19",1,"QUANT-12 QUANT-13 STAT-18","","Bogoliubov–de Gennes"),
 ("QUANT-24",1,"QUANT-23 QUANT-14","","first principles: forces"),("QUANT-28",1,"QUANT-2","","one energy, any body, 3-D"),
 ("QUANT-29",1,"QUANT-10","","many-body dynamics, temperature"),("QUANT-30",1,"QUANT-13 QUANT-14 QUANT-23","","optical constants computed"),
 ("QUANT-31",1,"QUANT-13 QUANT-14 QUANT-24","","heat conduction and resistivity from the lattice"),("QUANT-32",1,"QUANT-12 QUANT-15","","coherent transport"),
 ("QUANT-34",1,"QUANT-4 QUANT-29","","baths from physics"),("QUANT-36",1,"QUANT-25 QUANT-8","","quantum Monte Carlo"),
 ("FIELD-21",1,"FIELD-1","","flavour mixing"),("FIELD-22",1,"FIELD-18 FIELD-3 FLUID-4 ELL","","reactor diffusion and kinetics"),
 ("FIELD-23",1,"FIELD-9 EM-11","","detector signals"),("FIELD-24",1,"FIELD-9","","dosimetry"),("FIELD-25",1,"FIELD-16","","matter fields on a lattice"),
 ("FIELD-26",1,"FIELD-13","","partons"),("FIELD-27",1,"QUANT-1 QUANT-2","","two nucleons"),("FIELD-28",1,"FIELD-9","","transport on the GPU"),
 ("GRAV-5",1,"GRAV-4","","what is carried along a path"),("GRAV-18",1,"GRAV-17","","a star in time"),("GRAV-19",1,"GRAV-2","","waves of any source"),
 ("GRAV-20",1,"GRAV-3","","N bodies at 1PN"),("GRAV-21",1,"GRAV-7 GRAV-22","","the binary up to merger"),("GRAV-22",1,"","","ringing of a hole"),
 ("GRAV-23",1,"GRAV-22","","exact fluxes in Kerr"),("GRAV-24",1,"GRAV-5 STAT-22","","light from matter in curved space"),("GRAV-25",1,"GRAV-5","","lenses of any mass"),
 ("GRAV-26",1,"GRAV-6 GRAV-14 GRAV-24","","accretion"),("GRAV-27",1,"","","fast self-gravity"),("GRAV-28",1,"GRAV-11 GRAV-27","","cosmic structure"),
 ("GRAV-29",1,"FLUID-7 GRAV-27","","gas under its own gravity"),("GRAV-30",1,"FIELD-3 FIELD-19","","light nuclei of the first minutes"),
 ("GRAV-31",1,"GRAV-4 GRAV-15","","other universes, inflation"),("GRAV-32",1,"GRAV-3 MECH-4","","few bodies, long and close"),("GRAV-33",1,"GRAV-7 GRAV-17","","oscillations of stars")]:
    s(i, "B", n, d, t, nm)
for i, n, t in [("MECH-28",1,""),("FLUID-37",1,""),("FLUID-39",1,""),("STAT-27",1,""),("STAT-28",2,"QUANT-38"),("OPT-38",1,""),("OPT-39",1,""),("OPT-40",1,""),("QUANT-37",1,""),("FIELD-29",2,""),("GRAV-34",1,""),("GRAV-35",3,""),("GRAV-36",1,"")]:
    s(i, "C", n, "", t, "")
B=[
("E01","both","One motion law, one body, one material, no silent wrong answer","REP SHP-1 MECH-1 MECH-2 MAT"),
("E02","I","Mechanics of any system, Newton's and Einstein's","MECH-3 MECH-7 MECH-4 MECH-5 GRAV-1"),
("E03","II","One particle in any field of force, spins, nuclides, a substance","QUANT-1 QUANT-3 FIELD-1 STAT-1 STAT-3"),
("E04","I","A field in any body; gas with shocks","SHP-2 MSH ELL FLUID-7"),
("E05","II","Scattering, atoms and their light, crystals, quantum gases","QUANT-2 QUANT-4 SYM QUANT-11 STAT-4 FIELD-2"),
("E06","I","Heat, and real substances","FLUID-4 GRD STAT-2 FLUID-3 MECH-11"),
("E07","II","Nuclei, decays, gamma rays","FIELD-3 FIELD-4 FIELD-10 FIELD-17 FIELD-5 FIELD-11"),
("E08","I","Elastic bodies and sound; loads pass between solvers","MECH-13 MECH-14 MECH-15 CPL"),
("E09","II","Every atom; electrons in solids and out of them","QUANT-9 QUANT-12 QUANT-13 QUANT-15 QUANT-17 QUANT-5"),
("E10","I","Fluids at rest and in motion","FLUID-8 FLUID-5 FLUID-6 FLUID-12 FLUID-13"),
("E11","II","Matter from its particles","STAT-5 STAT-6 STAT-9"),
("E12","I","Machines: joints, collisions, contact, sound at one frequency","MECH-8 MECH-9 MECH-10 MECH-16"),
("E13","II","Quantum electrodynamics","FIELD-12 FIELD-13 FIELD-14 FIELD-15 FIELD-20"),
("E14","I","Induced currents, thermoelectricity, convection","OPT-1 EM-3 EM-4 FLUID-9 UNC EM-8"),
("E15","II","Fluctuations, transport, critical points, phonons","STAT-7 STAT-14 STAT-12 QUANT-14 FIELD-6"),
("E16","I","Light in crystals, partial coherence, spectral lines","OPT-3 OPT-4 OPT-5 OPT-7 OPT-8 OPT-9"),
("E17","II","Radiation in matter; neutrons; fusion","FIELD-7 FIELD-8 FIELD-9 FIELD-18 FIELD-19"),
("E18","I","Charges in their own fields: plasma","FLUID-14 FLUID-15 FLUID-16 FLUID-17 EM-10 EM-11"),
("E19","II","Many bodies and magnetism","QUANT-10 QUANT-18 QUANT-8 QUANT-6 EM-15"),
("E20","I","Gravitation of bodies; any metric; collapse","GRAV-2 GRAV-3 GRAV-4 GRAV-5 GRAV-13"),
("E21","II","Order: superconductors, superfluids, liquid crystals","STAT-15 STAT-16 STAT-17 STAT-18 STAT-26"),
("E22","I","Guided, amplified, nonlinear light","OPT-12 OPT-13 OPT-14 OPT-15 OPT-6 OPT-11"),
("E23","II","Gauge fields on a lattice; quantised light; diffraction by matter","FIELD-16 OPT-16 OPT-17 OPT-18 QUANT-22"),
("E24","I","Stars","GRAV-6 GRAV-7 GRAV-8 GRAV-9 GRAV-16 GRAV-17"),
("E25","II","Molecules and solids from first principles","QUANT-25 QUANT-26 QUANT-23"),
("E26","I","The Universe; relativistic gas; collapse of a star","GRAV-10 GRAV-11 GRAV-12 GRAV-14 GRAV-15 GRAV-30"),
("E27","II","Rarefied gas and thermal radiation","STAT-13 STAT-21 STAT-22 OPT-10"),
("E28","I","Two fluids, three-dimensional flow, turbulence","FLUID-10 FLUID-11 FLUID-20"),
("E29","II","Solutions, electrochemistry, kinetics of reactions","STAT-8 STAT-20 KIN EKN"),
("E30","I","Strength of solids; piezo- and ferroelectrics","MECH-17 MECH-18 MECH-27 EM-23"),
# important B
("E31","I","Coupled bodies: heat, sound, flow and light acting on solids","MECH-24 FSI OPT-19 OPT-20 QUANT-16"),
("E32","I","The vector field in 3-D: iron, eddy currents, forces in matter","EM-18 EM-19 EM-22"),
("E33","I","Flow in 3-D with bodies; its standard limits","FLUID-22 FLUID-23 FLUID-21 FLUID-27 ROT FLUID-25"),
("E34","I","Rods, plates, modes, elastic contact","MECH-20 MECH-21 MECH-22 MECH-19 MECH-23"),
("E35","II","Properties of matter computed, not tabulated","QUANT-24 QUANT-31 QUANT-30 QUANT-32 QUANT-19 QUANT-29"),
("E36","II","Liquids, ions, free energy, phase change from atoms","STAT-10 STAT-11 STAT-19 STAT-23"),
("E37","II","Waves and compact bodies in Einstein's theory","GRAV-19 GRAV-20 GRAV-22 GRAV-21 GRAV-24 GRAV-31"),
("E38","I","Machines and circuits from their fields; antennas","EM-24 EM-25 EM-20 EM-21 EM-9"),
("E39","I","Plasma with its own light and with collisions; dispersed flow","FLUID-30 FLUID-31 FLUID-32 FLUID-28 FLUID-29"),
("E40","II","Self-gravity; nuclear applications; field theory's depth","GRAV-27 GRAV-28 FIELD-21 FIELD-22 FIELD-23 FIELD-25"),
("E41","II","Light on any body; baths; scattering in 3-D","OPT-21 OPT-22 OPT-34 QUANT-34 QUANT-28"),
]
where={}; err=[]; rows=[]
for k,(no,lane,title,st) in enumerate(B):
    st=st.split()
    for x in st:
        if x not in S: err.append((no,"unknown",x))
        if x in where: err.append((no,"twice",x))
        where[x]=k
for k,(no,lane,title,st) in enumerate(B):
    st=st.split(); inside={}
    def L(x):
        if x not in inside: inside[x]=S[x][1]+max([L(d) for d in S[x][2] if where.get(d)==k] or [0])
        return inside[x]
    for x in st:
        for d in S[x][2]:
            if d not in where or where[d]>k: err.append((no,x,"needs",d,B[where[d]][0] if d in where else "unbatched"))
            elif lane!="both" and B[where[d]][1]!=lane and B[where[d]][1]!="both" and where[d]==k-1: err.append((no,x,"needs its neighbour",d))
    chain=max(L(x) for x in st); size=sum(S[x][1] for x in st)
    t=collections.Counter(); [t.update({S[x][0]:S[x][1]}) for x in st]
    rows.append((no,lane,title,st,size,chain,dict(t))); print(no,lane,len(st),"steps size",size,"chain",chain,dict(t),title)
rest=[x for x in S if x not in where]
print("ERR",*err,sep="\n ")
RB=[x for x in rest if S[x][0]=="B"]; print("rest B",len(RB),sum(S[x][1] for x in RB),RB); print("rest not B/C",[x for x in rest if S[x][0] not in "BC"])
tot=collections.Counter(); [tot.update({S[x][0]:S[x][1]}) for x in where]; print("batched",dict(tot),sum(tot.values()))
allt=collections.Counter(); [allt.update({v[0]:v[1]}) for v in S.values()]; print("all",dict(allt),sum(allt.values()))
print("A+F",allt["A"]+allt["F"]); print("sum chains",sum(r[5] for r in rows), "first30", sum(r[5] for r in rows[:30]), sum(r[4] for r in rows[:30]))
for ln in ("I","II"): print(ln, sum(r[5] for r in rows[:30] if r[1] in (ln,"both")), sum(r[5] for r in rows if r[1] in (ln,"both")))
rng = {"MECH": 28, "FLUID": 40, "STAT": 28, "EM": 26, "OPT": 40, "QUANT": 38, "FIELD": 29, "GRAV": 36}
taken = {t for v in S.values() for t in v[3]}
print("uncovered",[f"{k}-{i}" for k,n in rng.items() for i in range(1,n+1) if f"{k}-{i}" not in S and f"{k}-{i}" not in taken],[t for t in taken if t in S])
def desc(i,seen):
    for k,v in S.items():
        if i in v[2] and k not in seen: seen.add(k); desc(k,seen)
    return seen
print(sorted(((sum(S[x][1] for x in desc(i,set())),i) for i in S),reverse=True)[:26])
