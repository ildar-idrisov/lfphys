# lfphys layers: what goes into the core and what stays outside

Owner, 2026-10-23 (verbatim): «выделяй в отдельную библиотеку движок для физики, чтобы на его основе можно было строить
подобные симуляции и визуализации. а отдельная симуляции или визуализации должна быть оберткой над этим движком.
движок должен иметь очень точную физическую модель. в ядре/core движка должно быть то, что точно доказано и
подтвержено, разные теории, которые по разному интерпретируют мир и которые повсеместно используются физиками, но
между собой могут иметь несоответствия должны быть тоже в движке, но за пределами ядра. дополни ядро и движок
дополнительными физическими механиками.»

## 1. Layers

| layer | package | admission |
|---|---|---|
| core | `lfphys.core` | (a) the law belongs to accepted physics and no experiment contradicts it in its stated domain; (b) the code computes the law or an exact consequence of it, with a stated and tested numerical error; (c) every function is tested against a closed form or an independent second method; (d) the sources are named |
| theories | `lfphys.theories` | a theory physicists use widely, which disagrees with the core or with another theory somewhere: `approx` (controlled approximations of a law the core has in fuller form: Newtonian gravity of slow bodies, paraxial and ray optics, weak-field expansions), `interpretations` (the same predictions read differently: Copenhagen, de Broglie–Bohm, Everett), `models` (phenomenology with fitted parameters: the Cornell potential), `alternatives` (modified or refuted laws for declared "what if" studies: ether, emission theory, light as Newtonian corpuscles, GRW, a modified Born rule, local hidden variables) |
| laws | `lfphys.laws` | law sets: which core laws and which theories a world uses, validated together; a world whose set differs from accepted physics is flagged "modified physics" |
| tools | `lfphys.tools` | not physics: statistics of simulated data |

**Where the core ends (made explicit after the review of 2026-10-23, E9).** Every law in physics is the limit of
a fuller theory somewhere; the line is drawn by what the engine itself contains:

* **core**: the most complete form of a law the engine has, with its domain and its error against the fuller
  theory stated in `validity` (and, where measured, a number). The non-relativistic Schrödinger equation is in the
  core because the engine has no quantum field theory; its validity says "non-relativistic". The Dirac levels say
  what QED adds (the Lamb shift, 3e-6 of the 1S–2S frequency) and are tested against the measurement. A core module
  whose law the engine also has in fuller form for special cases names those cases in `conflicts` (e.g.
  `core.gravity.nbody`: the most complete N-body gravity for N ≥ 3; for two bodies `pn_binary`, for a test body about
  one mass `kerr_newman`; review B6-gravity G14).
* **theories/approx**: a simplified form of a law the engine *also* has in fuller form, kept for comparison or
  speed, so the two can be put side by side in a world: Newtonian gravity of slow bodies against the exact
  Schwarzschild orbits, paraxial against Rayleigh–Sommerfeld diffraction, ray against wave optics, PPN against the
  exact metric.
* **theories/alternatives**: a law with no domain where it agrees with experiment (refuted) or one changed on
  purpose: ether and emission kinematics, light as Newtonian corpuscles (half the measured deflection at every
  impact parameter), GRW, a modified Born rule, local hidden variables.

Numbers enter the core only with their source: CODATA through `scipy.constants`, IAU resolutions, PDG averages and
measured spectra in `lfphys.core.data` with the edition and the page they were checked against.

## 2. Rules (checked by `tests/test_layers.py`)

1. Every module declares `ABOUT = {layer, kind, title, statement, validity, basis, conflicts}`; `layer` equals the
   package it lives in. The fields a user reads (`title`, `statement`, `validity`, `conflicts` and the descriptive
   entries of `basis`) are translatable texts, `lfphys.i18n.T("English text")`; their translations are in
   `lfphys/locales/<lang>.json` for every language of `../LANGUAGES.md` (`../visualizations/RULES.md` §7). Citations
   in `basis` (authors, journal, year) stay plain strings.
2. The core imports nothing from `theories`, `laws` or `tools`. Theories may import the core. A law set may import
   both.
3. A module in `theories` names at least one conflict: where it disagrees with the core or with another theory (that
   is why it is outside the core).
4. An interpretation adds no prediction for the outcomes it shares with the core (tested where computable, e.g. Bohmian
   positions distributed by |ψ|²). An alternative changes predictions and says which experiments bound it.
5. A visualization is a wrapper: its physics comes from the engine; its own code is orchestration (time line,
   events, apparatus logic) and drawing. It lists the engine modules a world uses (`engine_modules()`), and the
   player shows them with their layer.

## 3. What is where (current)

The catalogue is generated: `python -c "from lfphys import registry; ..."` or the player's panel "Physics of this
world". `README.md` lists the modules by topic.

**Added for EX2 (2026-11-18; design `sources/explore_EX2_2026-11-18_design.md` §3.5, §3.9, §4.7, §10, §11), by layer:**

| module | layer, kind | what it adds | why in this layer |
|---|---|---|---|
| `core.optics.polarization` (new) | core, law | Jones vectors and matrices, density matrices, Stokes parameters and Mueller matrices; a polariser and a polarising beam splitter with the principal transmittances k₁, k₂ (Malus's law); the reflection and transmission matrices of a planar structure from its Fresnel coefficients (TIR's elliptical light); the degree of polarisation, the ellipse; the Born probabilities of a photon's five outcomes | the exact classical optics of plane waves in linear media, and the same two-dimensional Hilbert space for one photon; validity: plane monochromatic waves, isotropic planar structures, an analyser without retardance |
| `core.optics.materials` (new) | core, data | the complex index n + iκ and dn/dλ of eleven real, dispersive materials (SCHOTT N-BK7, N-F2, N-SF11; MgF₂ and fused silica by Sellmeier; MgF₂, SiO₂ and Ta₂O₅ films; gold, silver, aluminium by a shape-preserving cubic), each a `core.data` DATASETS entry with its range, temperature, source and check (`sources/materials_2026-11-18.md`); a coded refusal outside a range | measured data with their sources, as §1 admits numbers into the core |
| `core.optics.interfaces` (extended) | core, law | the fields of p light and of any Jones state or density matrix; the power factors; `group_delay`: the group delays of r and t with the materials' dispersion | the same transfer matrices, differentiated exactly |
| `core.optics.thin_films` (extended) | core, law | `joule_absorption_p`: the Joule balance for p light | as for s |
| `core.quantum.qubits` (extended) | core, law | real stations as POVMs (an analyser with one or two threshold detectors, efficiency η, a dark-click probability per trial); Eberhard's states and Werner mixtures | the Born rule with a stated detector model; η = 1 without dark clicks gives the projectors |
| `core.gravity.orbit_stream` (extended) | core, law | `OrbitStream.interior`, `proper_time_to_centre`, `cycloid_proper_time`: the body's proper time past the stop at the horizon on to r = 0 | an exact consequence of the Schwarzschild geodesics (a quadrature) |
| `core.mechanics.particle` (extended) | core, law | `Medium`: a body in a fluid, with the buoyancy (exact) and the added mass C_A ρ_f V (C_A = ½ of a sphere in potential flow, stated) | buoyancy is exact; the added mass's coefficient is stated with its checked range |
| `core.mechanics.drag` (extended) | core, law | `basset_integral`, `history_bound`: Basset's history kernel along a flight by product integration, an upper bound where no history law is established | Basset's creeping-flow kernel is the law; at higher Reynolds numbers it is used only as a bound, said so |
| `core.mechanics.earth_frame` (new) | core, law | the WGS 84 normal gravity at a latitude and height; the Coriolis force −2mΩ × v as a declared force (in a vertical plane its part in the plane), the sideways offset of a planar flight to first order; the eastward drift of a dropped body as a reference | a model Earth of a standard (NIMA TR8350.2), its domain stated |
| `theories.models.photodetector` (new) | theories, model | a single-photon detector in time: efficiency, Poisson dark counts, a non-paralysable dead time, Gaussian jitter; the observed rate, the accidental coincidences, the window's share of true coincidences, locally defined time slots, a time-stream Monte Carlo; `DEVICES` from the Excelitas SPCM-AQRH and SPCM-NIR data sheets | a device model with measured parameters; its conflicts: afterpulsing, twilight events, a rate-dependent efficiency and non-Gaussian jitter tails not modelled |
| `theories.models.magnus` (new) | theories, model | the lift of a spinning smooth sphere and its spin's drag from the measurements of Zhou, Zhang & Xu (2022), with a stated band beyond their Re 3 472 (one simulated value at Re 10⁴, Muto et al. 2012) | a measured correlation, not a law (no closed form at these Reynolds numbers; the inverse Magnus effect not described) |
| `theories.models.drag_quadratic` (extended) | theories, model | `angle_flight`: the flight's equations in its velocity's angle with C_d(Re), buoyancy, added mass, a normal (Magnus, Coriolis) force: the second method for S03's flights | the second method beside the core's integration in time |
| `theories.alternatives.local_hidden` (extended) | theories, alternative | Gisin and Gisin's local model that exploits the detection loophole (75 % detection on average; CHSH 2√2 under fair sampling, CH ≤ 0) | refuted by the loophole-free tests; flagged «modified physics» in a world |
| `tools.bell_stats` (extended) | tools | CH and Eberhard's J with their multinomial errors (no fair sampling), CHSH with the accidentals subtracted, the slot probabilities with multi-pair emission and dark clicks, the efficiency thresholds (2/(1 + √2) for the maximally entangled state, → 2/3), `best_j` | statistics of simulated or measured counts, not physics |

**Changed after the review R2-E (2026-11-20; the layers unchanged, `../STATUS.md` V53 (af)):**

- `core.optics.interfaces`: the incidence medium may absorb (n_in = n′ + iκ, e.g. `materials.index` of a SCHOTT
  glass): k_x = k₀ Re(n_in) sin θ₀ is real (the wave entered through a face parallel to this one; Byrnes,
  arXiv:1603.02720), each medium's cosine on the forward branch by Im(n cos θ) (Re where Im is round-off), cos θ₀
  itself for a real n_in [error in earlier: √(1 − sin²θ₀) lost precision near grazing; a complex n_in gave R_p 137,
  T_p −136]. `stack` returns the new key `A_in` (the interference absorption of the incident and reflected waves right
  at the interface, 0 for a real n_in; A = 1 − R − T includes it, so R may exceed 1 by O(κ/n) just above the critical
  angle), and its T is normalised as Re(η_out)/Re(η_in)·|t|² [error in earlier]; R and T are relative to the incident
  flux at the interface (the bulk path is the caller's). `fresnel`, `field_*`, `power_factor` and `group_delay` take
  the same cosines; `snell_cos` takes a real n₁ only (`optics.absorbing_incidence`); `group_delay(…, ng_ref=1.0)` for
  wavelengths in a reference medium (SCHOTT's air: τ × n_g,air ≈ 1.00028).
- `core.optics.polarization.boundary_matrices`: `A_in_p`, `A_in_s`; `outcome_probabilities` refuses a negative
  probability beyond round-off (`quantum.negative_probability`), so a bare glass → air boundary near the critical angle
  needs the glass path's own absorption added.
- `core.optics.materials`: the ends of a range parsed exactly (µm → nm by decimals, `_um_to_nm`); `index` says that
  SCHOTT's wavelengths are in air; SCHOTT's κ from the more precise of τᵢ(10 mm) and τᵢ(25 mm) per node, a node's
  stated precision at least the two values' difference (`info(...)["kappa_nodes_from"]`; N-BK7 300 nm 2.861·10⁻⁶ →
  2.955·10⁻⁶).
- `core.mechanics.particle.fly`: refuses a declared force whose own ρ or μ (`CurveDrag`, `QuadraticDrag`,
  `LinearDrag`, `Magnus`, `SpinDrag`) differs from the flight's `Medium` (`mechanics.medium_mismatch`).
- `core.mechanics.drag.history_bound`: a bound within the history-kernel models below Basset's, not «at any Reynolds
  number» [error in earlier]. `core.mechanics.earth_frame`: the Coriolis force on the body's own mass m, with the
  reason stated (in air rotating with the Earth the lift on a sphere cancels the added mass's Coriolis term; review
  R2-E F5, rejected with its evidence). `theories.models.magnus.drag_factor`: its −3.0 % jump at S = 1.25 (where the
  source's two fits meet) stated, not smoothed.
- `core.gravity.orbit_stream`: `orbit.bad_radii` (radii out of order or range in `proper_time_between`,
  `proper_time_to_centre`, `cycloid_proper_time`) and `orbit.turns_back` (a turning point before the radius asked);
  `orbit.not_bound`, `orbit.horizon` and `orbit.no_fall` keep their meanings elsewhere.
- New refusal codes (`lfphys/codes.py`): `optics.absorbing_incidence`, `mechanics.medium_mismatch`,
  `orbit.bad_radii`, `orbit.turns_back`.

**Added for EX2b (2026-11-27; design `sources/explore_EX2b_2026-11-27_design.md` §2.4, §3.4, §4.3, §5.3, §6.3 and its
notes after the implementation), by layer (each layer and kind as the module's `ABOUT` declares it):**

| module | layer, kind | what it adds | why in this layer |
|---|---|---|---|
| `core.gravity.kerr_orbits` (extended) | core, exact solution | the ring frame of Exploring Black Holes (the zero-angular-momentum frame; at a = 0 the static observer's): `ring_frame`, `ring_to_constants`, `ring_velocity`, `circular_omega`, `circular_ring_speed`, `equatorial_rates`, `equatorial_potential`, and `equatorial_launch`: any equatorial launch's turning points and kind (bound, circular — stable or not —, plunge, escape) with a bound orbit's periapsis advance and radial period | exact consequences of the Kerr geodesics (Table 19.1 of Exploring Black Holes reproduced to its printed digits, one unit in the ninth of v_ring at the ISCO aside) |
| `core.gravity.kerr_orbit_stream` (new) | core, numerical solution | `KerrOrbitStream`: an equatorial Kerr geodesic launched in the ring frame, integrated in Mino time (Binet's equation for y = r₀/r; the design's d²r/dλ² = R′/2 crept 8.5·10⁻¹¹ per orbit in r_peri) in chunks like `orbit_stream`, with the events `peri`, `apo`, `lap`, `horizon`, `escape`, `reverse` (a retrograde body's azimuthal motion reversed by frame dragging) and `stop`; samples with the clock rate, lag and λ; the stop at r₊(1 + 10⁻⁶) | the numerical integration of an exact law with its first integral's drift reported (at a = 0 `OrbitStream`'s periapsides to 10⁻¹²); the interior beyond r₊ not modelled (`../STATUS.md` V54 (d)) |
| `theories.approx.inspiral` (new) | theories, approximation | `InspiralStream` (the `OrbitStream` interface): a body of mass ratio 0 < q ≤ 0.1 around a Schwarzschild hole — the osculating geodesic's p and e in the relativistic anomaly χ drained by the orbit-averaged quadrupole fluxes through the exact Jacobian (Glampedakis & Kennefick 2002) until ε_sep = κ = 0.1, then Ori & Thorne's transition, then the geodesic plunge (`interior()` to r = 0); its stages, events (`transition`, `separatrix`, `plunge` beside the orbit's), diagnostics and elements; `constants`, `flux`, `adiabatic_rates`, `separatrix_parameter`, `circular_pdot`; q = 0 is `OrbitStream` itself; codes `inspiral.q_range`, `inspiral.separatrix`, `pn.unbound` | first order in q with the leading-order fluxes and the transition's leading structure: an approximation whose conflicts (the 3.5PN flux, the exact fluxes, the conservative self-force) are stated (`../STATUS.md` V54 (b), (c)) |
| `theories.approx.peters_mathews` (extended) | theories, approximation | `pn_flux_ratio(x, order=3.5)`: the test-mass quasi-circular flux to 4.5PN divided by the leading order (Blanchet's eq. (480) with ν → 0), x = 1/p | the size of the leading order's error, shown by u34 at every point (exact only for circular orbits) |
| `core.optics.beam_reflection` (new) | core, exact solution | a finite Gaussian beam reflected by the vectorial angular spectrum, every plane-wave component with its own r_s, r_p in its own plane of incidence: `reflect` (the centroid's spatial and angular Goos–Hänchen and Imbert–Fedorov shifts by quadrature, the Poynting centroid and the transverse one, the reflected power, the quadrature's error), `reflected_image` (the intensity at a plane, FFT), `reflection_coefficients`, `dlog_r` (exact forward-mode derivative), `frames`, `helicity`, `gaussian_spectrum`; Artmann's and Aiello & Woerdman's closed forms as references (`aiello_woerdman_shift(...)["applies"]`); `curved_face_abcd`: the paraxial ray matrices of a cylindrical face | Maxwell's optics of plane waves at flat interfaces, exact up to the stated numerical error; the closed forms are first-order references; `curved_face_abcd` is paraxial in a core module (`../STATUS.md` V54 (m)) |
| `core.optics.materials` (extended) | core, data | `internal_transmittance(material, λ_nm, d_mm)`: τᵢ = exp(−4πκd/λ) of a path through a material (tested against every τᵢ the SCHOTT sheets print; u35's blocks call it) | the material's own measured κ |
| `theories.models.photodetector` (extended) | theories, model | the loophole-free experiments' devices in `DEVICES`: `tes_vienna_2015` (transition-edge sensors) and `snspd_nist_wsi_2015` (WSi nanowires), each the detector alone and the measured system per station (η, background, dead or reset time, jitter, blind time); their sources in `SOURCES` (`vienna_2015`, `nist_2015`: the trial structure, the pulses read, the quoted and the published singles, the state, the settings, the visibility, the windows, the counts, Shalm et al.'s Table I and Table S-II); `source_state`, `source_settings`, `background_rate`, `pulse_trial_background`, `arrival_window_share`, `blind_trials`, `invalid_trials`, `flag_invalid`, `thermal_numbers`, `pulse_trials` (a time-stream Monte Carlo of pulsed trials) | device models with measured parameters quoted from the papers; bounds used as values and what the sources do not give (the TES's jitter) stated in its conflicts |
| `tools.bell_stats` (extended) | tools, statistics | `pair_pgf` (Poisson or K-mode thermal pairs), `slot_probabilities` with the pair law, `polariser_tables`, `j_polarisers`, `best_eberhard_j`, per-side `threshold_efficiency` with a search over Eberhard's states (a tolerance on J, since J's rounding at product states made the search return 0.600 instead of → 2/3), `gisin_slot_table` (moved from u37, `../STATUS.md` V53 (f)), `heralding_efficiency` (Klyshko), `source_trial` (a pulsed trial's tables, J, p_χ and success fraction for a source of `SOURCES`), `pairs_from_singles` | statistics of simulated or measured counts, not physics |
| `tools.bell_pvalues` (new) | tools, statistics | p-values without the i.i.d. assumption: `binomial_martingale_p` and `binomial_martingale_log10p` (Bierhorst's bound at an N_χ fixed in advance, as Shalm et al.), `contributing`, `success_bound`, `hoeffding_ch_p` (Giustina et al.'s bound as published, with the realised M: `../STATUS.md` V54 (p)), `iid_z`, `iid_p`, `normal_equivalent`; `trial_choices` and `exact_local_sup`, the exact supremum over local models with memory in up to 1000 trials | statistics; a module of its own beside `bell_stats` (built in parallel with E37P's changes to it) |

New refusal codes: `inspiral.q_range`, `inspiral.separatrix` (E34R); E34K reuses `gr.inside_horizon`,
`orbit.superluminal`, `orbit.no_circular`, `orbit.horizon` and `kerr.spin`; step I-F added `beam.waist_small` (`beam_reflection._check_beam`: k w0 < 30), `beam.not_tir` (`artmann_shift` below
θc), `detector.bad_window` (a window, a trial or a blind time not finite and positive), `detector.blind_exceeds_run`
(a resource refusal: `invalid_trials` when one blind interval spans more than `photodetector.MAX_BLIND_TRIALS` = 32
trials) and `bell_stats.bad_modes` (`pair_pgf`, `photodetector.thermal_numbers`).

**Added for EX3 (2026-11-29 … 2026-12-05; designs `sources/explore_EX3_lenses_2026-11-29_design.md` §4 and
`sources/explore_EX3_electricity_2026-11-29_design.md` §1.3, §2, with their notes after the implementation of
2026-12-05), by layer (each layer and kind as the module's `ABOUT` declares it).** Kirchhoff's lumped circuits sit in
`theories.approx`, not in a `core.circuits` as the audiences' plan had it (module M2): they are an approximation of
Maxwell's equations, which the core has (`core.em.fdtd`), and r14 puts the two side by side ([error in earlier], the
electricity design §0 item 3).

| module | layer, kind | what it adds | why in this layer |
|---|---|---|---|
| `core.optics.rays` (new) | core, law | exact real rays through a centred system of spheres, planes and conics (lenses, an iris, a screen, mirrors): the vertex-sheet intersection, Snell's law in vector form, total internal reflection, clear apertures; each ray's power by the Fresnel factors of every surface with the polarisation carried exactly (or the s/p mean) and the bulk absorption of every glass path; optical and group paths; two-reflection ghost paths; aiming at a pupil (Newton with step halving); meridional fans; `Material(id)` for every engine glass and `ModelGlass(n_d, ν_d)`, a model glass by Buchdahl's quadratic dispersion through n_d and SCHOTT's normal line (Mercado's patent; TIE-29), `idealised = True` | Snell's law and Fresnel's equations in geometrical optics, exact for the rays; validity: sizes ≫ λ, the Fresnel factors with Re n (κ/n < 1.1·10⁻⁶ at 400–700 nm); the model glass is an idealisation beside the real glasses, flagged where a world uses it (the owner's decision of 2026-12-04) |
| `core.optics.imaging` (new) | core, law | the radiometric image of a backlit Lambertian picture ray by ray (the radiance theorem: each exact ray's power is the radiance times its projected solid angle times its Fresnel and bulk weights), one trace for every screen behind the last surface, the sampling error from two independent half-samples, a second method by summed point-spread functions, the exact view factor of each pixel for screens before the lens, the earliest group-path arrival per pixel (`arrival=True`), `etendue_irradiance` (the quadrature of a point's cone) | the radiance theorem and Lambert's law applied exactly to the traced rays; validity: incoherent light, the Airy radius small against the pixel (checked per point; else the wave PSF) |
| `core.optics.pupil_psf` (new) | core, numerical solution | the wave image of a point from its exact rays: the pupil's field (amplitude from each ray tube's power, phase from the optical paths), the PSF near focus by FFT on an aimed grid and by a direct sum over the rays (Debye's integral), the Airy pattern and the Strehl ratio as closed-form checks | scalar diffraction of the traced wavefront; validity: scalar waves (errors O(NA²)), a Fresnel number ≫ 1, a point source (isoplanatic patches are the caller's) |
| `core.optics.materials` (extended) | core, data | ten more SCHOTT glasses (N-FK51A, N-BAK4, N-SK16, N-BAF10, N-LAK9, N-SF10, N-LASF44, N-LASF9, N-LASF31A, N-SF66; each a `core.data` DATASETS entry with the printed range and TIE-29's tolerance steps), `LENS_GLASSES` (the fourteen lens glasses by n_d, fused silica included), `lens_glasses()` (with SCHOTT's family names, translatable), `dispersion(id)` (n_d, n_F − n_C, ν_d, P_g,F, ΔP_g,F, crown or flint), `LINES_NM`, `PGF_NORMAL_LINE`; τᵢ(25 mm) as catalogued for all thirteen SCHOTT glasses | measured data with their sources (SCHOTT's 2025 collection, AGF and Excel, each printed index reproduced to ≤ 5·10⁻⁶) |
| `core.data` (extended) | core, data | `copper_iacs` (NBS Handbook 100: ρ₂₀ = 100/58 µΩ·cm, α₂₀ 0.00393, 8.89 g/cm³; CIAAW A_r; Roeser's R/R₀), `copper_hall_phywe` (copper's measured Hall coefficient −(0.554 ± 0.004)·10⁻¹⁰ m³/C, PHYWE LEP 5.3.03), `tungsten_white_minges` (resistivity corrected for thermal expansion, heat capacity, expansion, enthalpy; Tolias 2017), `tungsten_cezairliyan` (emittances, Table 2), `ferrite_n87` (TDK N87: μᵢ, B_s, H_c, the digitised B–H loops at 25 and 100 °C, P_V against B, T and f); code `data.out_of_range` | measured data with their sources, as §1 admits numbers into the core |
| `core.em.fdtd` (extended) and `core.em.fdtd_lumped` (new) | core, numerical solution | thin wires of a given radius along the grid's edges (modified ε of the radial E nodes and μ of the circulating H nodes, the equivalent radius of a one-cell wire 0.198506 dx from the square lattice's Green's function (Cserti), Taniguchi et al.'s axial stabilisation, a resistance per length), lumped resistors, voltage sources with an internal resistance and nonlinear elements on single edges (semi-implicit in Ampère's law); `fdtd.add_wire`, `add_lumped`, `add_current`, `add_voltage`; the stability of a wire's neighbourhood checked by the Lanczos method; codes `fdtd.unstable_wire`, `fdtd.wire_radius`, `fdtd.wire_overlap`, `fdtd.lumped_newton` | Maxwell's equations on the grid with sub-cell wires and point elements; validity: radius 10⁻⁴–0.5 cell, a long straight wire's logarithmic field, no skin effect (a resistance per length is a DC value) |
| `core.em.fdtd_monitors` (extended) | core, numerics | `CurrentLoop` (a wire's or an edge's current by the circulation of H) and `VoltagePath` (∫E·dl along a path), recorded every step | the discrete integral forms of Ampère's and Faraday's laws on the grid |
| `theories.approx.ray_optics` (extended) | theories, approximation | for a system of real lenses: the paraxial matrix between any two planes, the cardinal points, the paraxial image and magnification, the aperture stop, Gullstrand's thick-lens and the lensmaker's thin-lens focal lengths, Seidel's five sums and their transverse aberrations (every coefficient checked against exact rays to ≤ 5·10⁻¹⁰) — the school's laws as references | the first- and third-order terms of the exact rays of `core.optics.rays` (its stated conflict) |
| `theories.approx.circuits` (new), `theories.approx.circuits_elements` (new) | theories, approximation | Kirchhoff's laws for lumped elements in charge–flux form (modified nodal analysis); the DC operating point (Newton with SPICE2's junction limiting, gmin and source stepping); the transient by TR-BDF2 (L-stable, second order) with its embedded error estimate, breakpoints and consistent re-initialisation; the AC response; the periodic steady state by shooting; Tellegen's balance and the energy ledger of every run; an error norm over the states only (`error_norm="states"`), a factored solver with Woodbury updates from 150 unknowns (E-C2). The elements: R, wires ρ(T)l/A, C with ESR, ESL and leakage, L with its winding resistance, coupled windings, sources with an output resistance and a current limit, switches, I²t fuses, DC, sine, step, PWM and tabulated waveforms | the lumped limit of Maxwell's equations (a circuit far smaller than c times its fastest time); conflicts: `core.em.fdtd` (propagation, radiation), `tline` (lines longer than a tenth of a wavelength) |
| `theories.approx.tline` (new) | theories, approximation | TEM lines of two conductors: Z₀ and γ of two-wire and coaxial lines with the conductors' exact internal impedance (Schelkunoff: a solid wire and a tube, the skin effect from DC up); lossless lines in the circuit solver by the method of characteristics (Branin), lossy lines by vector fits of Y_c and the delayed propagation function; step responses of a loop of lines by the fixed Talbot inversion (refused when reflections are not damped: `tline.reflections`); `loop_circuit`; codes `tline.*` | the telegrapher's equations: no common (antenna) mode, no radiation (its stated conflict with `fdtd` and `thin_wires`) |
| `theories.approx.thin_wires` (new) | theories, approximation | two parallel thin wires in the Laplace domain: infinitely long wires exactly by the axial Fourier transform (the tube's exact kernel, the wires' internal impedance, a finite gap; the common and differential modes, after Marin, SSN 173), a finite loop by the method of moments with the reduced kernel; the currents in time by de Hoog's inversion on the Bromwich line with Abate and Whitt's Euler inversion as the second method; `LongCircuit` (the light-second loop: the infinite wires, then the finite loop, then the line theory) | thin-wire theory: the radius ≪ the spacing and the shortest wavelength, the proximity effect O((a/D)²) neglected; conflicts: `tline` (no antenna mode there), `core.em.fdtd` (agreement within 0.5 % from 13 ns on, on the same bench) |
| `theories.models.circuit_devices` (new) | theories, model | real parts in the charge–flux form: the 1N4007 (Vishay's SPICE level-1 file, pnjlim, recovery), a tungsten filament from measured data (it heats, radiates, glows and burns out; R(T) corrected for thermal expansion; the light through V(λ) of NBS Monograph 104), the MOSFETs IPP60R180P7 and IPA60R280CFD7 (curves digitised from the data sheets' vector diagrams; the channel's knee fitted to the 25 °C output characteristics; C_oss honoured by Co(tr) and E_oss), ferrite cores (ETD 39 in N87, the iGSE with local parameters from the sheet's curves), AN201709's transformer module, Nichicon UPW and WIMA MKS 2 capacitors, school and 12 V lamps; `as_element()` into the circuit solver (the SPICE companion at the limited iterate); codes `device.bad_parameter` | device models with manufacturers' parameters; their stated conflicts (Kirchhoff underneath; a coiled filament fails at a hot spot sooner; small-signal C_oss curves adjusted to large-signal values) |
| `theories.models.instruments_electric` (new) | theories, model | instruments from their manuals, each in the circuit and on its display: Fluke 87V and 83V (10 MΩ input, burdens, the DMM-B fuses cleared along their digitised time–current curves by a damage integral, the ohmmeter's test current, true-rms or average-responding AC, ranges, counts, accuracy, a one-pole display response), Tektronix TDS2002B with P2220 probes (10 MΩ ∥ 17 pF or 1 MΩ ∥ 110 pF, bandwidth, AC coupling, attenuation setting, record), the Agilent E3610A supply, the Block VC 10/1/9 school transformer (its winding impedance, no-load loss, a typical winding capacitance), the Tektronix AFG1022 generator; code `instrument.bad_setting` | instrument models with printed values (bounds used as values where the manual gives only a bound, stated); conflict: an instrument is a few lumped elements, not its circuit |
| `theories.models.free_electrons` (new) | theories, model | the conduction electrons of a metal from its measured data (copper from `core.data.COPPER_IACS`): n, v_F, τ from ρ, the mean free path, D; the drift v = I/(nqA); a tagged electron's exact mean and variance and its exact flights; the Johnson–Nyquist noise; the free-electron Hall coefficient 1/(nq); codes `electrons.*` | the Drude–Sommerfeld model with a spherical Fermi surface; conflict: real metals (copper's measured R_H is 0.748 of −1/(ne), `core.data.COPPER_HALL_PHYWE`) |
| `theories.models.eye` (new) | theories, model | the accommodating Arizona eye (Schwiegerling) and the Navarro eye (Escudero-Sanz & Navarro 1999 at A = 0, the 1985 paper's accommodation and Herzberger dispersion), traced by exact rays; the pupil by Watson & Yellott's unified formula (the entrance pupil); the accommodation that makes the retinal image sharpest; the far point of an axially longer eye and its spectacle lens F/(1 + dF); the foveal cone mosaic and its Nyquist frequency; codes `eye.*` | population-mean schematic eyes; their stated conflicts (individual eyes differ more than the models; no gradient index, Stiles–Crawford effect or neural processing) |
| `theories.models.surface_scatter` (new) | theories, model | the total integrated scatter of a smooth random surface: in reflection (Harvey et al. 2012), in transmission (Simonsen et al. 2009: (2πσ(n cos θ_t − cos θ_i)/λ)², ≈ (2π(n − 1)σ/λ)² at normal incidence) | the smooth-surface limit with Gaussian heights; σ an assumption where not measured |

New refusal codes (`lfphys/codes.py`, frozen in `tests/test_codes.py`): `rays.edge_thickness`, `rays.radius_small`, `rays.overlap`,
`rays.no_light` (E-L1), `imaging.window`,
`imaging.diffraction_limited`, `psf.sampling` (E-L2), `eye.accommodation_range`, `eye.pupil_size`, `eye.pupil_input`,
`eye.wavelength` (E-L3), `glass.model_parameters` (E-L4), `circuit.floating_node`, `circuit.loop_of_sources`, `circuit.no_dc`,
`circuit.no_convergence`, `circuit.step_too_small`, `circuit.bad_element` (E-C), `circuit.stall`,
`circuit.event_location` (review EX3-circuits E5, E11), `device.bad_parameter`,
`data.out_of_range` (E-D), `instrument.bad_setting` (E-M), `electrons.not_diffusive`, `electrons.sample_budget`,
`electrons.flight_budget` (E-E), `tline.bad_line`, `tline.fit_failed`, `tline.no_ac`, `tline.no_history`,
`tline.reflections` (E-T), `fdtd.unstable_wire`, `fdtd.wire_radius`, `fdtd.wire_overlap`, `fdtd.lumped_newton` (E-F),
`thin_wires.bad_geometry`, `thin_wires.segment_short`, `thin_wires.bad_time` (E-W).

Changed by step I-E (2026-12-05; the layers unchanged, `../STATUS.md` V55 (z), (af), (ag), (ai)): `theories.approx.tline`
restarts at a time within a line's tolerance before a corner and its history's interpolation ignores a point closer
than Δ/16 (a corner dropped as already reached had sent a 3.2·10⁸ V wave through a ramp [error in earlier]);
`theories.approx.thin_wires`: `LongCircuit`'s hand-over at 2L/c by default (`t_return`), de Hoog's inversion without
NaN on underflowing transforms; `theories.approx.circuits`: `dc()` checks Kirchhoff's current law at its solution
(homotopy, else `circuit.no_dc`), the restart treats rows faster than hmin as quasi-static, a step stalled at hmin
re-initialises once; `theories.models.circuit_devices`: a faster `Diode.evaluate` (bit-identical), `film()` with
`esr_ac` and `tan_delta` in place of a series «esr»; `theories.models.instruments_electric`: `read_ac` of a constant
signal, `window_stats` without cancellation. New refusal codes: `thin_wires.inversion_failed`,
`circuit.singular_restart`.

**Added for EX4 (2026-12-07 … 2026-12-10; design `sources/explore_EX4_2026-12-07_design.md` §2 with its dated notes,
the engine steps E-K, E-B, E-Cell, E-W, E-D4, E-M4, E-H and the reviews R-E4a, R-E4b, R-S4a), by layer (each layer and
kind as the module's `ABOUT` declares it).** The core's hysteresis is not the design's Jiles–Atherton model but the
energy-based dry-friction model; the owner decided on 2026-12-09 to keep it (`../AGENTS.md` §1, «2. да»).

| module | layer, kind | what it adds | why in this layer |
|---|---|---|---|
| `core.em.magnetostatics` (new) | core, numerical solution | 3-D nonlinear magnetostatics of coils and iron: curl H = J, div B = 0, B = µ(\|H\|)H in isotropic iron, by the finite integration technique with a magnetic scalar potential on a non-uniform Cartesian grid whose source field carries the windings' currents exactly (no cancellation in high-permeability iron); the coenergy minimised by Newton with a line search, CG with a multigrid preconditioner; flux linkages, incremental and secant inductance matrices, leakage inductances and `coupling`, the field's energy and coenergy, the open boundary bracketed by a permeable and a superconducting box (`bracket`); closed forms for its tests (`lorenz_solenoid`, `nagaoka`, `maxwell_loops`, `square_mutual`: Neumann's formula for coaxial square windings, `toroid`, `sphere_in_field`, `gapped_core`); `memory_estimate` and the refusal above `MAX_BYTES` (6 GB) before assembly; `u_core_problem` for LD's U-core | Maxwell's magnetostatics solved numerically, its errors measured per problem (convergence, the far grid's floor, the box bracket); no hysteresis and no eddy currents (those are the circuit's, `iron_core`) |
| `core.data_alloys` (new) | core, data | ISOTAN (constantan, CuNi44: Isabellenhütte's sheet, its resistance curve digitised from the vector drawing and its reference values), CuZn37 (brass: the Deutsches Kupferinstitut's sheet), dry air at 101 325 Pa from 250 to 1000 K (Lienhard and Lienhard's Table A.6, from Lemmon et al.), the total emittance of copper-alloy surfaces; each a `core.data` DATASETS entry with its range | measured data with their sources |
| `theories.models.iron_core` (new) | theories, model | a laminated iron core: the energy-based (dry-friction pinning) hysteresis model (Bergqvist 1997; François-Lavet et al. 2013) with a Langevin anhysteretic per cell, 58 cells fitted to the major loop and initial curve LD prints for its U-core 562 11 (`LD_FIT`), below 50 A/m a uniform density of pinning fields (Rayleigh's law, `RAYLEIGH`, `rayleigh_constants`, its coefficient fitted to about ±50 %); the laminations' classical eddy-current loss as a shorted winding (`eddy_skin_factor` the exact linear factor); the core as a transformer's state in the circuit solver (`IronCore`, `IronTransformer`, `as_iron_element`) through the solver's commit hook; LD's coils as windings for the 3-D field (`LD_WINDING`, `ld_winding`, `ld_field_problem`) | a fitted model of a published loop: minor loops and the small-amplitude loss are its prediction; the classic Jiles–Atherton equations compared, not used (`sources/explore_EX4_2026-12-07/ek_ja_compare.txt`) |
| `theories.models.cell` (new) | theories, model | an alkaline cell (Energizer E91, AA) as an equivalent circuit in charge–flux form: the open-circuit voltage E(Q) as a nonlinear capacitor of the charge drawn (its stored energy the chemical energy), R0 and three polarisation branches (about 6.5 ms, 0.32 s, 2.7 h), the resistances scaled with the state of charge and the temperature (the slow branch by Arrhenius); fresh E(0) 1.6145 V; the DC operating point is the rested cell just connected (`uses_mode`) | a fitted equivalent circuit of a typical cell, with its residuals and the published curves' mutual inconsistencies stated |
| `theories.models.resistance_wire` (new) | theories, model | a resistance wire heated by its current in still air, its mean temperature a state: heat capacity from the alloy's data, natural convection by Churchill and Chu's correlation (the air's properties at the film temperature; Kuehn and Goldstein's and Morgan's for comparison), grey radiation with ε a band 0.03–0.56, conduction to its terminals by the steady fin solution, R(T) from the alloy's sheet; the wires of 3B Scientific's resistance apparatus 1009949 (`wire_3b`) | a correlation-based model (the correlations' own spread −14 … +31 % in Nu at the bench's Rayleigh numbers, computed) |
| `theories.models.circuit_parts` (new) | theories, model | real passive parts, each an individual within its sheet's bounds (`band()`, `describe()`): the Vishay PR02 power metal film resistor (tolerance, TCR of either sign up to 250 ppm/K at its hot-spot temperature, 75 K/W, derating, voltage limit; `SelfHeatedResistor` quasi-static in the solver, events where it leaves the sheet, refused at the film's 250 °C and past the runaway, `check()` for a DC point), WIMA MKS 4 capacitors (`losses="sheet"` or `"typical"`: a series resistance from the impedance minima and a Debye network fitted to the dissipation factors, dielectric absorption fitted by WIMA's method, insulation resistance, self-resonance inductance), PHYWE and 3B slide rheostats (three terminals, tolerance, rated current); `PARTS` joins `circuit_devices.DEVICES` | the makers' data with the individual's place in the band a stated choice |
| `theories.models.instruments_electric` (extended) | theories, model | the meters as circuit parts (`MeterPart`, `in_series`, `chain_nodes`), a display's response as a separate state (`Display`), instruments' returns on the protective earth (`earth_bonds`, `RETURNS`), the micrometer (`Micrometer`, ±7 µm: MPE plus half a graduation), the 87V's AC accuracy per range (`valid_fraction`: 3 %, the 400 mA range 5 %, the 10 A range 15 %; `ac_span`; `read_ac` needs the signal's frequency) | as before: instruments from their manuals |
| `theories.approx.circuits` (extended) | theories, approximation | the commit hook for elements whose state advances once per accepted step (`Transient.commits_states`; a hysteretic core), its energy in the ledger; device events at breakpoints and at t0, every crossing in a step fired in time order, `circuit.event_cascade` after `MAX_JUMP_RESTARTS`; the periodic steady state refuses shooting for a held state (`circuit.periodic_held_state`); the DC balance with a per-node floor at the solver's `iabstol` (`_dc_balanced(…, iabstol)`, 10⁻¹⁵ A; review R-S4a D4, `tests/test_circuits_dc_balance.py`) | as before |
| `theories.models.circuit_devices` (extended) | theories, model | a device may declare `uses_mode` and get the solver's analysis («dc», «tran», «ac») in `evaluate` (the cell's DC point); the catalogue names `circuit_parts.PARTS` | as before |

New refusal codes (`lfphys/codes.py`, frozen in `tests/test_codes.py`): `hysteresis.no_convergence` (E-K),
`magnetostatics.bad_input`, `magnetostatics.grid_too_large`, `magnetostatics.no_convergence` (E-B),
`circuit.event_cascade`, `circuit.periodic_held_state` (E-H); `data.out_of_range` covers the new data (ISOTAN, CuZn37,
air and its correlations, the E91, the parts). The fit and digitisation scripts with their outputs are in
`sources/explore_EX4_2026-12-07/` (`ek_*`, `ecell_*`, `ew_*`, `ed4_*`, `ex4_transcriptions_check.py`).

## 4. Licence and third-party code (owner, 2026-10-24; `../AGENTS.md` §3 rule 8)

The engine is licensed by its author (the lfphys Research Licence 1.0, text of 14 November 2026, for code —
noncommercial research only, citation required, public use carries the line `lfphys — Ildar Idrisov —
https://github.com/ildar-idrisov/lfphys`, the name not licensed; CC BY-NC-SA 4.0 for documentation and the public
site's materials; commercial use only by a separate agreement: `LICENSE.md`, `NOTICE`, `COMMERCIAL.md`). To keep it free to be licensed under any
terms, it contains only its own code and permissively licensed code; runtime dependencies are permissive or weak
copyleft used unmodified; third-party physics libraries (CRunDec, KerrGeoPy, tmm, QuTiP, miepython, ...) are used only in
tests that compare the engine's results with theirs, as independent references (`CONTRIBUTING.md`); copyleft ones
(e.g. Meep) only in one-off runs kept outside the repository, of which a dated record of the results is kept
(`../AGENTS.md` §3 rule 8).
