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
