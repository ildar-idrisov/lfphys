# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Stable machine codes of the engine's refusals (review 2026-11-12 i18n-code F5).

An exception the engine raises for a user's set-up (a value out of range, a combination it cannot compute, an
instability, a resource limit) carries its text as a translatable ``T`` and, where a caller may need to tell one
refusal from another, a machine code: ``exc.code`` (a string from ``CODES``) and ``exc.data`` (the numbers of the text,
a dict; the ``T``'s arguments and any extras). A caller matches the code, never the wording: the English msgid may be
reworded and translated, the code stays. The exception keeps its type (``ValueError``, ``RuntimeError``,
``FloatingPointError``), so that every ``except`` keeps working; the attributes survive pickling.

    raise coded(ValueError(T("airy: total reflection at a film boundary (no propagating wave)")),
                "airy.total_reflection")

A code is never renamed or reused for another meaning; ``lfphys/tests/test_codes.py`` freezes the list.
"""

from __future__ import annotations

from .i18n import is_t

__all__ = ["CODES", "coded", "code_of", "data_of"]

#: every code and what it means (one line, English: for developers)
CODES: dict[str, str] = {
    # fluids (core.fluids.lbm)
    "lbm.tau": "the relaxation time is too close to 1/2 (viscosity too small for the grid and time step)",
    "lbm.mach": "the Mach number exceeds the scheme's limit (compressibility error too large)",
    "lbm.cell_reynolds": "the grid Reynolds number exceeds the limit: the grid does not resolve the flow",
    "lbm.rest_density": "an outlet pressure or a body force would push the rest density beyond the limit",
    "lbm.interp_moving": "an interpolated (Bouzidi) wall on a moving surface",
    "lbm.unstable": "the populations became non-finite during a step (lbm.Unstable)",
    "lbm.rebuild_unstable": "after a rebuild of the grid the populations left the admissible range (lbm.Unstable)",
    "lbm.adopt_unstable": "an adopted flow lies outside the admissible populations (lbm.Unstable)",
    "lbm.cut_by_edge": "a body or a source would be cut by the edge of a resized domain",
    "lbm.dye_has_sources": "the dye cannot be switched off while it has sources",
    # electromagnetism (core.em.fdtd, core.em.slit)
    "fdtd.unstable_medium": "the scheme is unstable in a medium (fdtd.Unstable, raised before a step)",
    "fdtd.unstable_interface": "the scheme is unstable at an interface of media (fdtd.Unstable)",
    "fdtd.non_finite": "the fields became non-finite during a step (fdtd.Unstable)",
    "fdtd.monitor_region": "a flux or far-field box lies on the wrong side of the total-field region",
    "fdtd.outside_grid": "a source, a probe or a monitor lies outside the grid",
    "fdtd.incident_memory": "the incident wave's series would take more memory than the limit",
    "fdtd.unstable_wire": "the scheme is unstable next to a thin wire (fdtd.Unstable, Lanczos check of its neighbourhood)",
    "fdtd.wire_radius": "a thin wire's radius lies outside 1e-4 ... 0.5 of the cell",
    "fdtd.wire_overlap": "two thin wires of different radii share modified nodes (they meet or are closer than two cells)",
    "fdtd.lumped_newton": "Newton's method for a nonlinear lumped element did not converge within a step",
    "fdtd.exact_flux": "the exact (the scheme's own) Poynting sum or a box's discrete energy asked with frequencies or complex (Bloch) fields",
    "fdtd.flux_near_wire": "a face-centred flux monitor touches a thin wire's nodes (its sub-cell field is not smooth): use the exact sum",
    "slit.geometry": "the slits' widths, thickness or angle are not admissible",
    "slit.overlap": "the slits overlap",
    # optics (core.optics, theories.approx)
    "airy.lossy_index": "the Airy formula needs real positive indices (a lossless film)",
    "airy.total_reflection": "total reflection at a film boundary: no propagating wave in the film",
    "airy.grazing": "the wave grazes inside the film: the Airy formula is 0/0",
    "film.too_many_nodes": "joule_absorption_s needs more quadrature nodes in a layer than the limit",
    "film.below_critical": "an evanescent length below the critical angle",
    "material.out_of_range": "a wavelength outside an optical material's data (core.optics.materials)",
    "mie.size_bound": "no tested truncation bound above the size parameter MAX_X",
    "mie.mx_too_large": "|m x| too large to start the logarithmic derivative D_n",
    "mie.no_convergence": "the continued fraction for D_n did not converge",
    "mie.index": "the sphere's relative index is not admissible (kappa < 0 or m = 0)",
    "mie.size": "the size parameter is not positive",
    "beams.memory": "a vortex beam's quadrature would take more elements than its budget",
    "beams.z": "a vortex beam's field at a z the method does not cover",
    "angular_spectrum.backward": "the angular spectrum propagates only forward (z >= 0)",
    "angular_spectrum.plane_extent": "a plane's extent is empty or longer than the window",
    "optics.z": "a field at a distance the formula does not cover (z must be positive)",
    "optics.absorbing_incidence": "a function for a real incidence index was given an absorbing one",
    "rainbow.order": "no rainbow of this order for this index",
    "rainbow.impact": "an impact parameter or an index without a refracted ray",
    "beams.mode_index": "a paraxial mode index out of range",
    "beam.waist_small": "k w0 below the limit: not a paraxial Gaussian beam of that waist (core.optics.beam_reflection)",
    "beam.not_tir": "no total reflection at this angle: Artmann's closed form does not apply",
    # diffraction gratings (core.optics.gratings, AB4-b E-GR)
    "gratings.singular_system": "the coupled-wave method's linear system is singular or its amplitudes are not "
                                "finite (the cause is not asserted): the run is refused (a nearby wavelength or angle "
                                "can be solved)",
    # exact rays (core.optics.rays, EX3 E-L1)
    "rays.edge_thickness": "a lens's edge is thinner than its minimum (0.5 mm on the school bench) or negative",
    "rays.radius_small": "a surface does not reach its clear semi-diameter (a sphere's |R| not above it)",
    "rays.overlap": "surfaces of a system cross or are out of order within their common clear aperture",
    "rays.no_light": "no ray reaches the surface that rays are to be aimed at",
    "rays.torus_radius": "a torus's (a bent tube's) major radius does not exceed the tube's radius",
    # light guides (core.optics.light_guide)
    "guide.bad_input": "a light guide's geometry, sections, launch or stations are out of their ranges",
    "guide.index": "a light guide's cladding has no lower index than its core (no total reflection)",
    "guide.bend_radius": "a guide's bend is tighter than the cladding's radius",
    "guide.few_modes": "ray optics does not hold in a guide: V = 2 pi a NA/lambda below 100",
    # refraction at a flat boundary (theories.approx.ray_optics)
    "refraction.bad_input": "an index, a depth or an angle of incidence at a flat boundary is out of its range",
    "refraction.total_reflection": "no refracted ray at a flat boundary: the light is totally reflected",
    # the lens bench's glasses (core.optics.rays.ModelGlass, EX3 E-L4)
    "glass.model_parameters": "a model glass's n_d, nu_d, Delta P_gF or tau_i(10 mm) outside the stated physical "
                              "range, or a dispersion that is not normal over 400-700 nm",
    # radiometric images and the wave PSF (core.optics.imaging, core.optics.pupil_psf, EX3 E-L2)
    "imaging.window": "no light reaches a screen's window on any plane while light passes the system",
    "imaging.entrance": "a posed scene's entrance surface has no finite bound, or a picture point lies inside the "
                        "sphere bounding it (core.optics.imaging.image_screens, AB4-b E-RP)",
    "imaging.diffraction_limited": "the Airy radius exceeds a quarter of the screen's pixel: the geometric image "
                                   "is not valid there (the wave PSF is)",
    "psf.sampling": "the pupil grid is too coarse for the wavefront (a phase step above pi/2 between neighbouring "
                    "nodes): the PSF would wrap in the FFT's window",
    # model eyes (theories.models.eye, EX3 E-L3)
    "eye.accommodation_range": "an accommodation outside the model eyes' range 0-10 D",
    "eye.pupil_size": "a pupil outside 1-8 mm, or an iris reaching beyond the lens's anterior surface at that "
                      "accommodation",
    "eye.pupil_input": "the pupil formula's luminance or field area not positive, eyes not 1 or 2, or an age outside "
                       "1-83 years",
    "eye.wavelength": "a wavelength outside an ocular medium's dispersion law (Cauchy 380-780 nm, Herzberger "
                      "365-1014 nm) or not in its table",
    # free electrons in a metal (theories.models.free_electrons, EX3 E-E)
    "electrons.not_diffusive": "the normal law of a tagged electron asked for fewer than MIN_COLLISIONS mean free "
                               "times",
    "electrons.sample_budget": "more tagged-electron displacements asked than MAX_SAMPLES (or fewer than one)",
    "electrons.flight_budget": "more exact flights expected than MAX_FLIGHTS (or fewer than one electron)",
    # lumped circuits (theories.approx.circuits, EX3 E-C)
    "circuit.floating_node": "a node without a DC path to ground (DC), or connected to nothing that fixes its voltage",
    "circuit.loop_of_sources": "a loop of ideal voltage sources and inductors without resistance (singular at DC), or "
                               "of ideal voltage sources and capacitors (an impulsive current)",
    "circuit.no_dc": "no DC operating point: Newton, gmin stepping and source stepping failed",
    "circuit.no_convergence": "the periodic steady state did not converge within its number of periods, or no "
                              "consistent state was found after a change (a breakpoint, an event, an action)",
    "circuit.step_too_small": "a time step that does not converge was halved below the minimum step",
    "circuit.singular_restart": "the consistent re-initialisation at a breakpoint is singular: an unknown no equation "
                                "fixes there (inductors in series without a node capacitance, an ideal source across "
                                "capacitances only: index 2)",
    "circuit.bad_element": "an element's value outside its range (R <= 0, a coupling matrix not positive definite, ...)",
    "circuit.stall": "no step converges at a time even after the consistent re-initialisation there (a device's state "
                     "changing faster than the shortest step, e.g. the end of a charge-control diode's recovery)",
    "circuit.event_location": "a device's event (a fuse melting, a filament burning out) could not be located: a step "
                              "inside the step that crossed it did not converge",
    "circuit.event_cascade": "device events fired by a re-initialisation's jump kept changing the circuit at one time "
                             "(more re-initialisations in a row than the limit; EX4)",
    "circuit.periodic_held_state": "the periodic steady state by shooting asked of a circuit with an element whose state "
                                   "advances per step (a hysteretic core): use method=\"run\" (EX4)",
    # transmission lines (theories.approx.tline, EX3 E-T)
    "tline.bad_line": "a transmission line's parameter outside its range (a length, radius, delay or impedance "
                      "not positive, wires overlapping, an unknown termination)",
    "tline.fit_failed": "a lossy line's rational fit (vector fitting) is off by more than its stated tolerance, or "
                        "its poles are not finite",
    "tline.no_ac": "a transmission line in the circuit solver's AC analysis (no lumped stamp; its exact frequency "
                   "response is Line.input_impedance)",
    "tline.no_history": "a transmission line stepped by a transient that does not keep its history (use "
                        "tline.transient)",
    "tline.reflections": "Talbot's inversion asked for a line whose reflections return undamped (their poles near "
                         "the imaginary axis lie outside its contour)",
    # thin wires (theories.approx.thin_wires, EX3 E-W)
    "thin_wires.bad_geometry": "a thin-wire set-up's parameter outside its range (a radius, spacing, gap, length or "
                               "rise time)",
    "thin_wires.segment_short": "a method-of-moments segment shorter than 8 wire radii (the reduced kernel's limit)",
    "thin_wires.bad_time": "an inverse Laplace transform asked for a time that is not finite and positive",
    "thin_wires.inversion_failed": "de Hoog's inversion broke down (a zero divisor in its quotient-difference table "
                                   "that is not an underflowed tail of the transform)",
    # circuit devices and electric materials (theories.models.circuit_devices, core.data; EX3 E-D)
    "device.bad_parameter": "a circuit device's parameter or rating outside its admissible range, or an unknown part",
    "data.out_of_range": "a material property asked outside the range of its measured data (copper, tungsten, N87; "
                         "EX4: ISOTAN, CuZn37, air and its convection correlations, the E91 cell, the parts of "
                         "theories.models.circuit_parts)",
    "data.bad_magnet": "an unknown magnet material, or printed values that do not make a demagnetisation curve "
                       "(core.data_alloys; AB3 E-MAG-B)",
    "hysteresis.no_convergence": "the inverse hysteresis model (H from B) did not converge (theories.models.iron_core)",
    "gapped_core.no_factor": "the pull of a gapped core asked at a gap, a frame or a flux density for which the 3-D solver's "
                             "table holds no factor (theories.models.iron_core.GappedCore; AB3 E-MAG-B)",
    # 3-D magnetostatics (core.em.magnetostatics; EX4 E-B)
    "magnetostatics.bad_input": "a magnetostatic grid, region, winding, material or boundary that is not admissible",
    "magnetostatics.grid_too_large": "a magnetostatic grid with more nodes than the limit (memory)",
    "magnetostatics.no_convergence": "the magnetostatic solver (Newton or its linear solver) did not converge",
    "magnetostatics.outside_grid": "the field asked at a point outside the solved grid (it is not extrapolated; AB3 E-MAG-B)",
    # electrical instruments (theories.models.instruments_electric; EX3 E-M)
    "instrument.bad_setting": "an instrument's setting, range, terminal or part outside what its manual allows, or a "
                              "reading asked outside the computed signal",
    "instrument.overload": "a load beyond the instrument's range that it cannot show (a balance; AB3 E-MAG-B)",
    "instrument.lifted": "a force lifts the weighed body off the balance's pan (AB3 E-MAG-B)",
    # photon detectors and Bell statistics (theories.models.photodetector, tools.bell_stats)
    "detector.bad_window": "a detection window, a trial or a blind time that is not finite and positive (the blind time "
                           "non-negative)",
    "detector.blind_exceeds_run": "a blind time spanning more trials than the chain of invalid trials holds "
                                  "(photodetector.MAX_BLIND_TRIALS)",
    "bell_stats.bad_modes": "a pair law that is neither Poisson nor thermal with a number of modes larger than 0 (or "
                            "modes given with Poisson pairs)",
    "water.out_of_range": "a water property outside the range of its formulation (temperature, wavelength, density)",
    # quantum (core.quantum)
    "qscene.resolution": "the grid does not resolve a particle's wave next to what acts on it (an object or a packet "
                         "refused)",
    "qscene.packet_band": "a packet's |k| + 6 sigma_k exceeds pi/d along an axis: the grid does not resolve the wave",
    "qscene.field_with_charge": "the magnetic field cannot be changed while a charged particle is in the window",
    "qscene.gauge": "closed (periodic) window edges where the vector potential is not periodic (a charged particle)",
    "qscene.regrid_dimension": "a wave carried over from a scene of another dimension",
    "qscene.regrid_kind": "a wave with a spin or a mark carried over to a particle without them",
    "qscene.regrid_loss": "a change of the grid or the window would drop more of a wave than the tolerance",
    "qscene.layers": "more of a wave than the tolerance would lie in the absorbing layers of the window's edges",
    "qscene.no_wave": "a particle already registered by a detector has no wave to move or to change",
    "qscene.wrap": "a shift would carry more of a wave than the tolerance across a face of the periodic window",
    "qscene.alias": "a momentum kick or a move would not keep the wave (aliasing or a changed field)",
    "qscene.refused": "another refused live change of the scene (the exception's ``what`` says which)",
    "qscene.device_memory": "a scene operator and the scene are on different devices (GPU memory short)",
    "qscene.no_localisation_point": "a localisation jump found no point in the environment's region",
    "quantum.negative_probability": "a negative probability beyond round-off",
    "quantum.bad_profile": "a time profile of a driven Hamiltonian with parameters that are not admissible (not finite, a "
                           "negative ramp or non-positive pulse duration, an unknown shape)",
    "quantum.frozen_drive": "the Hamiltonian of a drive frozen at one time (a driven SplitOperator's H) passed where a "
                            "time interval needs the drive itself (Bohm's guidance over an interval: pass it with t0)",
    "quantum.state_mismatch": "a saved split-operator state restored into an operator on another grid, with another "
                              "time step, of the other kind of wave or with(out) the absorbed record",
    "hydrogen.level": "no Dirac level with these quantum numbers",
    "cornell.box": "the Cornell states need a larger box",
    # Sorkin's kappa and a line's stationary spectrum (core.quantum.sorkin, core.quantum.line_spectrum; RB1 R03)
    "sorkin.bad_input": "the closures given to core.quantum.sorkin are malformed: an unknown, repeated or missing "
                        "closure, arrays of different shapes, non-finite or complex intensities, a centre off the "
                        "last axis, a floor outside (0, 1), a form that is not Hermitian or not sesquilinear",
    "sorkin.dark_centre": "the triple pattern at the chosen centre is not above the floor times its row's largest "
                          "value: Sawant et al.'s kappa = eps / P_ABC(centre) would not be resolved",
    "line.not_free": "a line recorder's line is not in free space: V, W or A non-zero on it, between it and a target "
                     "plane, beside its span other than a side layer, or beyond it other than a planar absorbing layer "
                     "at the window's face",
    "line.unchecked": "a line recorder's far field or flux at a distance asked before check_free passed for the region "
                      "it needs (the half-space beyond the line, or the slab up to the target)",
    "line.face_reflects": "a window face along a line recorder's normal reflects more than the limit the caller gave "
                          "check_free (max_reflection, normal incidence, at a recorded energy within the band)",
    # QCD (core.qcd.running)
    "qcd.landau_pole": "the running coupling diverges on the way (running.LandauPole)",
    "qcd.rg_failed": "the integration of the renormalisation-group equation failed",
    # statistics (tools.stats.linear_fit, the lab's fit)
    "fit.singular": "the points do not determine the fit (all x equal, or fewer distinct x than parameters)",
    "fit.no_convergence": "York's iteration for a line with errors in x and y did not converge",
    # mechanics (core.mechanics, theories.models.drag_quadratic)
    "mechanics.below_ground": "a body starts below the ground",
    "mechanics.no_flight": "a body starts on the ground and does not move upwards: there is no flight",
    "mechanics.nonfinite": "a value of the launch (position, velocity, g, ground, tolerance, time limit) is not finite",
    "mechanics.bad_gravity": "the gravitational acceleration is not > 0",
    "mechanics.no_landing": "the body has not landed within the time limit",
    "mechanics.medium_mismatch": "a declared force is computed for another fluid than the flight's medium",
    # induction by permanent magnets (core.em.induction; AB4 E-IND)
    "induction.bad_input": "a value of an induction set-up (a magnet, a winding, a wall, a ring, a motion) is not "
                           "admissible",
    "induction.inside_source": "a field point or a wall lies on or inside a magnet's surface current (or closer to "
                               "it than the quadrature resolves), where the formula used does not apply",
    "induction.out_of_table": "a position outside a linkage table's range",
    # oscillators (core.mechanics.oscillators, theories.models.drag_cylinder; AB4 E-OSC)
    "oscillator.bad_input": "a value of an oscillator's set-up is not admissible (non-finite, out of range, a "
                            "pendulum that floats)",
    "oscillator.slack": "a pendulum's thread goes slack: its tension falls to zero (a thread cannot push)",
    "oscillator.max_load": "a spring's end force exceeds the maker's max. load (static, or during a run)",
    "oscillator.coils_closed": "a close-wound spring's coil closes: its tension falls to the initial tension",
    "oscillator.spring_slack": "an open-coiled spring's tension falls to zero: hung by its ends it cannot push",
    "oscillator.no_steady_state": "no driven steady state: without damping the amplitude grows without bound",
    # rigid bodies with dry friction (core.mechanics.rigid, AB4 E-RIG)
    "rigid.bad_input": "a value of a rigid body's, a pulley's or an incline's set-up is not admissible (non-finite, "
                       "out of range, an impossible layout)",
    "rigid.slack": "a rope's tension would fall to zero or below in a pulley system: a rope cannot push",
    "rigid.max_load": "a load exceeds a pulley system's printed max. load",
    "drag_cylinder.re_range": "a Reynolds number above the cylinder drag correlation's range (no drag crisis in it)",
    # relativity, kinematics, gravity
    "kinematics.superluminal": "a speed at or above the speed of light",
    "gr.inside_horizon": "a clock, a body or an observer inside a horizon",
    "gr.not_timelike": "a worldline that is not timelike",
    "worldline.boost_order": "a boost before the last change of motion",
    "geometry.zero_normal": "a plane with a zero normal",
    "raytrace.camera_up": "the camera's up direction is parallel to its look direction",
    "kerr.spin": "a Kerr spin outside the allowed range",
    "kerr.axis_view": "an observer on the axis: the shadow is centred on the origin",
    "kerr.image": "a source or an image the shadow computation cannot place",
    "kn.no_horizon": "a Kerr-Newman hole without a horizon (chi^2 + q^2 >= 1 or chi < 0)",
    "kn.no_photon_orbit": "no circular photon orbit found",
    "kn.no_isco": "no ISCO found",
    "kn.on_axis": "a body on the symmetry axis, where the Boyer-Lindquist frame is singular",
    "kn.superluminal": "a body's local speed is not below c",
    "kn.zero_direction": "a photon with a zero direction",
    "kn.inside_capture": "a start inside the capture radius",
    "kn.step_underflow": "the integrator's step size underflowed for a body",
    "kn.observer": "an observer inside the horizon or on the axis",
    "kn_change.refused": "the declared rule cannot carry this change (kn_change_whatif.Refused)",
    "jp.irregular": "the Johannsen metric is not regular outside the horizon",
    "jp.photon_sphere": "no single photon sphere (or photon shell) outside the horizon",
    "jp.no_photon_orbit": "no circular photon orbit of the deviating metric within the searched range",
    "jp.no_stable_orbit": "no stable circular orbit of the deviating metric at the outer radius",
    "jp.no_isco": "no ISCO of the deviating metric within the searched range",
    "jp.no_bound_orbit": "no bound orbit is visible at this inclination",
    "jp.outside_bounds": "zero deviation is already outside the bounds",
    "orbit.horizon": "a start inside the horizon or below the body's surface",
    "orbit.not_bound": "no bound orbit with two turning points (or not a stable one)",
    "orbit.no_circular": "no circular orbit at this radius",
    "orbit.no_fall": "an outward start without an apoapsis does not fall",
    "orbit.bad_radii": "radii out of order or out of their range (a radial leg, a fall to the centre, the cycloid)",
    "orbit.turns_back": "a fall to a radius that the body does not reach: it turns back at a turning point on the way",
    "orbit.superluminal": "a local speed at or above c",
    "newton.unbound": "a corpuscle orbit is not bound",
    "newton.bad_input": "a launch's or an orbit's value is not finite or outside its domain (GM, a radius, a height, a "
                        "speed, an angle, a rotation rate, a semi-major axis, a period, a time; theories.approx.newton)",
    "newton.below_surface": "a launch point below the surface of the body (theories.approx.newton)",
    "newton.no_flight": "a launch from the surface that goes into the ground at once: downward, or horizontal below the "
                        "circular speed (theories.approx.newton)",
    "nbody.collision": "two bodies (or a field point and a body) at the same point",
    "nbody.body": "a body's mass, radius or vector is not admissible",
    "nbody.refused": "an edit of the bodies refused because it would put two bodies at the same point",
    "pn.invalid": "no bound PN orbit: eps <= 0 or j <= 0 (pn_binary.NoOrbit)",
    "pn.above_circular": "j above the circular value for this energy (pn_binary.NoOrbit)",
    "pn.plunge": "the bound region reaches the floor r_min: the orbit falls in (pn_binary.NoOrbit)",
    "pn.pn_breakdown": "a turning point of E and J that the equations of motion do not have (pn_binary.NoOrbit)",
    "pn.no_circular": "no circular PN orbit at this radius or energy (pn_binary.NoOrbit)",
    "pn.unresolved": "a numerical check of the PN orbit failed (pn_binary.NoOrbit)",
    "pn.start_below_stop": "the start is not above the stopping radius",
    "pn.plunge_integration": "the integration stopped: the orbit plunges and the PN equations break down",
    "pn.unbound": "an orbit-averaged quantity of an unbound orbit, or one without periapsides",
    "inspiral.separatrix": "no stable bound orbit at (p, e): at or beyond the separatrix p = 6 + 2e (theories.approx."
                           "inspiral)",
    "inspiral.q_range": "a mass ratio outside 0 <= q <= 0.1, where the orbit-averaged radiation reaction does not hold",
    # molecular dynamics (core.md, theories.models.interatomic)
    "md.value": "a value of the set-up is not admissible (a box, a density, a temperature, a species, a step)",
    "md.region": "a region is empty or lies outside the walls",
    "md.lattice_cell": "the region is smaller than one lattice cell at this density",
    "md.no_free_site": "no free lattice site in the block",
    "md.jammed": "random placement jammed: not every particle could be placed without overlaps",
    "md.overlap": "an inserted particle's potential energy exceeds the limit (atoms would overlap)",
    "md.insertion": "the insertion of molecules did not settle",
    "md.outside_walls": "a particle or a molecule outside the walls (or the piston)",
    "md.same_point": "two interacting particles, charges or bonded atoms at the same point",
    "md.non_finite": "non-finite forces, positions or velocities",
    "md.drift": "a particle crossed the walls too many times in one drift (time step too large)",
    "md.periodic_axis": "an axis is periodic: it has no wall to move or to put",
    "md.piston": "the piston forbids the change (its axis, its face, its side, one per system)",
    "md.ramp": "a box ramp is running, or its rate is above the limit",
    "md.bond_strain": "a bond would change its length by more than the limit",
    "md.cutoff": "the pair cutoff + skin exceeds half a periodic box length",
    "md.ewald": "charges in a box with a periodic axis: the Ewald sum is not implemented",
    "md.thermal_wall": "a thermal wall needs a temperature above 0",
    "md.thermostat": "a thermostat's parameters are not admissible",
    "md.hard_box": "a periodic box shorter than four diameters of the largest hard particle",
    "md.hard_overlap": "overlapping hard particles",
    "md.hard_affine": "an affine jump of hard spheres does no work of the collisional pressure",
    "md.hard_unsupported": "a term the hard-sphere solver does not have",
    "md.samples": "too few samples, or a radius beyond half a periodic box",
    "md.refused": "an addition refused because a force would become infinite",
    "md.potential": "a potential's parameter is not admissible",
    "md.bond_broke": "a FENE bond stretched to its maximum length (the bond broke)",
    # charges in fields, a motor, a clamped wire (AB3 S30, core.em.charge_orbit, theories.approx.dc_motor,
    # theories.approx.clamped_wire)
    "charge_orbit.bad_input": "a charge, a mass, a voltage, a surface or a run's setting outside the solver's domain",
    "charge_orbit.start_inside": "the path starts inside a solid body (a coil's winding) or on its surface going in",
    "charge_orbit.field": "a field without a finite value on the charge's path",
    "charge_orbit.max_steps": "the path was not finished within the allowed number of steps",
    "motor.bad_input": "a motor's, a load's, a coil's or a run's parameter is out of range",
    "motor.sheet_inconsistent": "a data sheet's printed numbers do not fit one motor line within 10 %, or exclude its loss model",
    "motor.thread_jerk": "a loose thread is pulled taut: the jerk on the weight is not modelled",
    "motor.max_events": "the coil changed its state (contact, rest, sense) too many times",
    "clamped_wire.bad_input": "a wire's size, stiffness, load or strain is out of range",
    "clamped_wire.large_bow": "the bow exceeds a tenth of the span: the small-slope beam does not hold",
    "clamped_wire.no_solution": "the wire's equilibrium was not found",
    # sources of a magnetic field, forces, field lines, the Earth's field (core.em.magnetic_field, geomagnetic; AB3 E-MAG)
    "magnetics.bad_input": "a value of a magnetic set-up (a source, a table, a force, a field line, seeds) is not admissible",
    "magnetics.on_current": "a field point on a filament, inside a wire, on a current sheet or on a magnet's side or edge",
    "magnetics.inside_magnet": "a body whose force is asked overlaps a source of the field",
    "magnetics.outside_map": "a field point outside a solved table or outside the ball of a series",
    "magnetics.null_point": "a field line starts at or runs into a place where B vanishes",
    "magnetics.no_convergence": "the integral of a force or of a flux does not settle to the tolerance asked",
    "geomagnetic.bad_input": "a latitude, longitude, height or direction that is not admissible",
    "geomagnetic.changed_file": "the geomagnetic model's file of coefficients is not the published one",
    "geomagnetic.outside_epoch": "a date outside the years for which the geomagnetic model was made",
    # magnets with their curve, the compass needle, iron filings (theories.models.permanent_magnet, magnetic_needle,
    # iron_filings; AB3 E-MAG-C)
    "permanent_magnet.bad_input": "a magnet's material, bar, cells, stored description or outer field that is not admissible",
    "permanent_magnet.not_settled": "a state asked of a bar that is still in its magnetiser",
    "permanent_magnet.off_curve": "a magnet's cell in a field beyond the end of its material's demagnetisation curve",
    "permanent_magnet.no_convergence": "no equilibrium of the magnets was found, or the force on one does not settle",
    "needle.bad_input": "a compass needle, its pivot, its field or its run that is not admissible",
    "needle.no_convergence": "a needle's torque (a wire or a magnet too near its ends) or its swing does not settle",
    "filings.bad_input": "a filing, a card or its taps that are not admissible",
    "filings.no_room": "wires and magnets leave no room for the filings on the card",
}


def coded(exc: BaseException, code: str, **data) -> BaseException:
    """``exc`` with the machine code ``code`` (a key of ``CODES``) and its numbers: ``exc.data`` holds the arguments of
    the exception's ``T`` and ``data``. Returns ``exc`` (``raise coded(ValueError(T(...)), "...")``)."""
    if code not in CODES:
        raise KeyError(f"unknown refusal code {code!r} (add it to lfphys.codes.CODES)")
    text = exc.args[0] if exc.args else None
    exc.code = code
    exc.data = {**(dict(text.get("a") or {}) if is_t(text) else {}), **data}
    return exc


def code_of(exc) -> str | None:
    """The machine code of an exception (``None`` when it has none)."""
    return getattr(exc, "code", None)


def data_of(exc) -> dict:
    """The numbers of a coded exception (``{}`` when it has none)."""
    return dict(getattr(exc, "data", None) or {})
