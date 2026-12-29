# Optics and photonics (key `opt`): what the engine has, what it lacks, what to build

Audit of the working tree of 2026-12-29, 2026-12-29. Read: `LAYERS.md`, `README.md`, `PLAN.md`, STATUS rows V16, V43, V44, V47, V59, V61;
docstring, `ABOUT` and signatures of every module of `core.optics`, of `core.em.fdtd*`, `slit`, `charges`, `charge_orbit`,
of `core.quantum` where light enters, and of the optical `theories`. Searches were `grep -rE` over `lfphys/lfphys/**/*.py`;
the patterns stand with each gap. One small run was made (§5, F1). Numbers marked (m) are from memory: the builder checks
them against a source before a test rests on them.

**Verdict.** Linear optics of *isotropic, passive, homogeneous* media in *coherent* or *fully incoherent* light is good:
layers, 1-D gratings, spheres, cylinders, exact rays through lenses, FDTD. Everything outside that sentence is missing as
a class: crystals, partial coherence, statistics of light, gain and lasers, nonlinear response, modes of guides, inhomogeneous
media, radiative transfer, quantised light, crystal diffraction. 40 steps: 16 close the holes of the basis (tier A),
2 are the foundations they stand on, 19 more give depth (B), 3 are a speciality (C).

---

## 1. What the engine has

| topic | modules | dimension | own body / material? | coupling | error estimate | how checked | depth |
|---|---|---|---|---|---|---|---|
| plane layers | `core.optics.interfaces`, `thin_films`, `polarization` | 1-D structure, any angle, s/p/Jones | any isotropic n + iκ, any number of layers | absorbed fraction; the Joule profile for a caller | round-off only; no truncation | closed forms, tmm | whole for isotropic media; no anisotropy, no incoherent thick layer |
| finite beam on layers | `beam_reflection` | 3-D beam, plane structure | any `interfaces.stack` | none | returned | Artmann, Aiello–Woerdman | whole for a Gaussian beam |
| scalar propagation in free space | `angular_spectrum`, `scalar`, `aperture_fields` | 2-D, 3-D; CPU/GPU | any sampled field; no elements | energy current | window and band error on request (`check`) | two independent routes | whole for free space; there is no chain of elements |
| beams with angular momentum | `beams`, `beams_rotation`, `approx.beams_paraxial`, `beams_thin_masks` | 3-D, vector | any radial spectrum, one l | densities of momentum and spin (no force on a body) | table error | exact/paraxial comparison | whole for the family |
| rays through lenses, mirrors, prisms | `rays`, `imaging`, `pupil_psf`, `approx.ray_optics` | 3-D, sequential and not | only quadrics, whole spheres, cylinders, tori and planes with an outline; a `Medium` can be subclassed | bulk and coating absorption as a ledger, not as a map; group path | sampling error of an image; none for the scene's power floor | closed forms, Optiland | partial: no free shape, no coated refracting face, no scattering, no graded or anisotropic medium; CPU only |
| gratings | `gratings` (RCWA), `approx.thin_gratings` | 1-D periodic, in-plane incidence | any layers of blocks, any relief | absorbed fraction | yes, and it widens its own window | published benchmarks, FDTD | partial: no conical mount, no crossed grating, isotropic; metal reliefs converge slowly |
| slits and an edge | `core.em.slit`, `approx.kirchhoff`, `paraxial` | 2-D | perfect conductor, straight slits, any number | none | Richardson | half-plane, FDFD in a review | whole in 2-D; nothing 3-D |
| spheres, cylinders | `mie`, `mie_debye`, `mie_poly`, `cylinder` | exact series | homogeneous sphere; cylinder at normal incidence | efficiencies and g; no force function, no heat map | truncation bounds | miepython, second routes | partial: no shells, clusters, other shapes, beams |
| Maxwell in time | `core.em.fdtd*` | 2-D, 3-D; GPU | bodies of a few shapes or a `Mask`; Drude, Lorentz, Debye poles given by hand | none | the grid's dispersion exactly; the user refines | Fresnel, Mie, cavities, Meep once | partial: isotropic, uniform inside a body, linear, passive; PEC a staircase |
| light guide | `light_guide` | 3-D rays | step index, round | absorbed share | Monte Carlo spread | `trace_scene` | one bench: V < 100 is refused, so *no guide of few modes can be computed at all* |
| optical materials | `materials`, `data`, `data_optics` | – | 24 media: 13 SCHOTT glasses, 2 other glasses, silica, MgF₂ (ordinary ray), 3 films, Au, Ag, Al, acrylic; water apart | T for water only | interpolation error | printed values | partial: one temperature, no semiconductor, no crystal, no gas |
| radiation of heat | `radiation` | – | black body | none | – | closed forms | formulas only: no emissivity of a real surface, no transfer |
| radiation of charges | `core.em.charges` | 3-D | any worldline | none | yes | synchrotron, Larmor | fields whole; a spectrum only for circular motion |
| two-level atom, open systems | `two_level`, `open_systems`, `jumps` | d ≲ 30, dense | any H and L_k | – | yes | QuTiP | partial: the field is a classical number; no emitted spectrum, no g⁽²⁾ |
| single-photon counting | `models.photodetector`, `tools.bell_stats` | time stream | measured devices | – | statistical | data sheets | Poisson light and K-mode thermal *pairs*; no light with a coherence time |
| the eye, colour, rough polish, rainbow | `models.eye`, `tools.colour`, `models.surface_scatter`, `approx.rainbow` | – | – | – | – | – | special, good |

**How good is it?** The accuracy, the honesty of the validity statements and the second methods are far above the usual.
Three weaknesses go through the whole area.

1. *A user's own body.* `rays`, `fdtd_geometry`, `raytrace`, `magnetostatics`, `induction`, `quantum.scene` and
   `charge_orbit` each have their own `Sphere`, `Box`, `Cylinder`. The lens traced by `rays` cannot be handed to `fdtd`. A
   triangle mesh is accepted nowhere.
2. *A user's own material.* `rays.Medium`, `fdtd.Medium` and `materials.index` do not know each other. No table can go into
   FDTD (`Drude(`/`Lorentz(` are constructed nowhere outside `fdtd.py`; its docstring, line 62, sends the reader to fits in
   `theories.models` that do not exist).
3. *No light couples to anything.* No module returns absorbed power per volume in SI on a grid, or a force on a body. So a
   lens does not warm, a mirror is not pushed, a hot gas does not bend light.

---

## 2. Gaps

| # | tier | missing | evidence (search → result) | why it matters |
|---|---|---|---|---|
| G1 | A | crystal optics: double refraction, wave plates, walk-off, conical refraction, natural rotation | `birefring`, `uniaxial\|biaxial`, `optical activity\|gyrotrop\|chiral` → 0 files; `fdtd` ABOUT: «no nonlinearity, anisotropy or moving media» | Landau–Lifshitz VIII ch. XI; every polarisation device; phase matching |
| G2 | A | response to outer fields and strain: Faraday, Kerr, Pockels, photoelasticity | `Faraday rotation\|Verdet` → 0; `photoelastic` → 0; `Pockels` → only a word in `photodetector` | the coupling of light to field and mechanics |
| G3 | A | light in an inhomogeneous medium (eikonal), moving media | `eikonal\|GRIN\|gradient.index` → `eye.py` says it has none; `Sagnac` → 0; `Medium` is one n per body in rays and in FDTD | mirage, atmosphere, graded fibre, thermal lens, Fizeau, Sagnac |
| G4 | A | partial coherence in time and space | `Cittert\|mutual intensity`, `partial(ly)? coheren\|cross.spectral` → 0 (the hit in `paraxial_ensemble` is matter waves behind slits) | interferometers, source size, Fourier spectroscopy, resolution |
| G5 | A | statistics of light: thermal and laser fields, counts, bunching, speckle | `Hanbury\|g(2)\|bunching`, `speckle` → 0 for light | half of statistical optics; shot noise |
| G6 | A | emission and absorption by lines: Einstein coefficients, widths, gain | `Einstein coeff\|stimulated`, `Voigt\|natural linewidth\|Doppler broad` → 0 | spectra, lamps, stars, lasers |
| G7 | A | radiative transfer | `radiative transfer\|optical depth` → only Bouguer's law of the filters | fog, sky, tissue, flames, heat by radiation |
| G8 | A | scattering by molecules and fluctuations; Brillouin, Raman | `Rayleigh scattering`, `Raman\|Brillouin` → 0 in this sense | LL VIII ch. XV; the blue sky |
| G9 | A | guided modes: slab, fibre, chip, metal guide; bends, couplers | `guided mode\|LP mode\|slab guide` → only inside `slit`; `light_guide` refuses V < 100 | fibre optics; metal guides too |
| G10 | A | lasers: resonator modes, threshold, dynamics | `population inversion\|rate equation`, `finesse`, `mode.lock\|Q.switch` → 0; `gaussian_beam.transform_q` is all there is | a whole field |
| G11 | A | nonlinear optics | `second.harmonic\|chi2\|four-wave`, `soliton` → 0 | LL VIII ch. XIII |
| G12 | A | the quantised field: photon numbers, squeezing, HOM, atom + mode | `annihilation\|Jaynes`, `Fock\|squeez` (as states), `Wigner func` → 0 | quantum optics is one classical drive on one atom today |
| G13 | A | diffraction by crystals (X-rays, electrons, neutrons) | `Bragg\|Laue\|structure factor` → only a mirror of layers | the basis of structure analysis; solid state needs it |
| G14 | B | FDTD: tensor, graded, nonlinear and active media; second order at conductors | STATUS V43 (a), (b), (c), (f) | the check of G1, G2, G10, G11 |
| G15 | B | heat and force of light on a body | `radiation pressure\|optical force` → densities of `beams` only | coupling with heat and mechanics |
| G16 | B | a chain of wave elements, holography, vector focusing | `hologra` → a fork mask; `pupil_psf` is scalar, NA² errors stated | Fourier optics, microscopy |
| G17 | B | rays: free shapes, coated and scattering faces, crystal parts, GPU | STATUS V59 (b), (c), (e) | real instruments, stray light |
| G18 | B | scattering by shells, clusters, any shape; by shaped beams | STATUS V43 (v); `T-matrix\|discrete dipole` → 0 in optics | aerosols, plasmonics, tweezers |
| G19 | B | crossed and conical gratings, photonic crystals, effective media | `gratings` validity: «no conical mounting»; `photonic crystal`, `Maxwell.Garnett` → 0 | metasurfaces, band gaps |
| G20 | B | one-way propagation through extended weak structures | `beam propagation\|BPM` → 0 | graded fibres, X-ray and electron imaging |
| G21 | B | electron optics: lenses, aberrations, transfer matrices | `electron optic\|magnetic lens\|Busch` → 0; `charge_orbit.trace` follows one charge at a time | microscopes, accelerators |
| G22 | B | spectrum of any radiating trajectory; undulator, Čerenkov, transition radiation | `undulator\|Cherenkov\|transition radiation` → 0 | X-ray sources; LL VIII §114–116 |
| G23 | B | X-ray constants, attenuation, tubes | `anomalous\|atomic scattering factor` → 0 in this sense | radiography, X-ray mirrors |
| G24 | B | emission of real surfaces, near-field heat, van der Waals and Casimir forces | `Casimir` → a colour factor in `su3` | LL IX ch. VIII; radiative heat exchange |
| G25 | B | emission in a structured surrounding, many atoms, light's force on atoms | `Purcell\|local density` → 0 | cavity QED, laser cooling |
| G26 | C | dynamical X-ray diffraction, electron-microscope images, camera chain | none found | specialities |

---

## 3. Steps in the order of building

Every step: one builder, one review, one processing; 500–2500 lines. «Checks» names closed forms first, then the second
method. «Data» is named only where needed. Shared conventions: time factor e^{−iωt}, s/p frames of `interfaces`; lengths in
the caller's unit with the unit stated, results that leave optics (heat, force) in SI.

### Wave 1: the foundations and every hole of the basis (18 steps)

#### OPT-1. One medium for every optical solver (B, closes weakness 2; size 1)
- **Computes.** `core.optics.media`: `OpticalMedium.eps(omega, T_K=None, where=None)` → a complex scalar or 3×3 tensor, with μ
  and the source's range; built from an id of `materials`, a constant, poles, or a user's table (λ, n, κ). Derived: n, κ,
  group index, β₂, penetration depth; ε(iξ) on the imaginary axis (for OPT-37).
- **Method.** (i) `fit_poles(table, tol)`: the table as ε∞ + Drude + Lorentz (critical-point pairs optional) by vector
  fitting, passivity enforced (Im ε ≥ 0 on a dense grid and between by the rational function's zeros), residual returned.
  (ii) `kramers_kronig(table)`: Re ε from Im ε by Maclaurin's principal-value sum with stated extrapolations: a check of any
  table. (iii) Adapters `to_rays()`, `to_fdtd(units)`, `to_stack(lam)`; the old classes stay and delegate. (iv) Water and air
  become ids of `materials`, with κ and T.
- **Reuse.** `materials`, `data.water_index`, `fdtd.Medium`. **Replaces** the hand-written `Water` classes of s35 and s37.
- **Checks.** A Lorentz oscillator recovered from its own table to 1e-10; KK of a Drude–Lorentz model in closed form; a gold
  slab in FDTD with fitted poles against `interfaces.stack` with the table (≤ the fit's residual + the grid's error).
- **Data.** refractiveindex.info (CC0, used here before): Si, Ge, GaAs, TiO₂, Cu, W, Cr, Ni, air, water κ; dn/dT from
  SCHOTT's sheets.
- **Needs** nothing. **Risk.** Passive fits of noble metals over 200–1000 nm need 4–6 pole pairs: state the band.

#### OPT-2. One body for every solver (B, closes weakness 1; size 1; shared with em, heat, mechanics)
- **Computes.** `core.bodies`: `Body` with `inside`, `sdf`, outward normal, `hit(P, D)` (all roots along a ray), `bbox`, volume,
  inertia. Primitives (sphere, ellipsoid, box, cylinder, cone, torus, conic and even-aspheric lens), an implicit f(r) = 0,
  union/intersection/difference, `Mesh` (triangles; STL/OBJ read by own code), `Pose`.
- **Method.** Roots by `core.numerics.real_roots` for quadrics and tori, by safeguarded Newton on the sag for aspheres, by a
  bounding-volume tree for meshes; CSG on sorted root intervals. sdf of a CSG body is a bound, flagged.
- **Reuse.** `rays` intersections (bit-identical results required), `fdtd_geometry.Shape`, `geometry`.
- **Checks.** Volume and inertia in closed form; the old scenes bit for bit through adapters; a meshed sphere against the exact
  one, second order in the edge length; hit points against sdf = 0.
- **Risk.** Cross-area: one owner for the interface. Refuse meshes that are not closed.

#### OPT-3. Waves and rays in crystals, and at one surface (A, G1; size 1)
- **Computes.** `core.optics.crystals`: for a homogeneous medium D = εE + ξH, B = μH + ζE with any complex 3×3 tensors, the
  eigenwaves along any k̂ (n₁, n₂, D, E, H, Poynting vector, walk-off), the normal and ray surfaces, the optic axes, both
  cones of conical refraction; reflection and refraction at a plane face between any two media: the 2×2 amplitude matrices in
  the s/p frames, ray directions of o and e.
- **Method.** Given k_t the 4×4 matrix of tangential fields, dΨ/dz = i k₀ Δ Ψ, Ψ = (E_x, E_y, Z₀H_x, Z₀H_y) (Berreman 1972);
  its four eigenvectors sorted by energy flux or decay; a degenerate pair (isotropic medium, optic axis) by a stable basis, not
  by perturbation. The face: a 4×4 linear solve for continuity of Ψ.
- **Reuse.** `polarization` frames, `beam_reflection`'s spectrum method (a finite beam through the optic axis gives conical
  refraction without a special module).
- **Checks.** Isotropic limit = `interfaces.fresnel` to 1e-13; uniaxial closed forms n_e(θ), calcite's walk-off 6.22° at 45°
  (computed here for n_o 1.6584, n_e 1.4864); reciprocity; R + T = 1 for a Hermitian ε. Second method: the boundary conditions
  solved as an 8×8 system in Cartesian amplitudes.
- **Needs** OPT-1. **Risk.** The sign of rotation: fix by one test with quartz (21.7°/mm at 589 nm (m)).

#### OPT-4. Stacks of anisotropic layers (A, G1; size 1)
- **Computes.** `core.optics.layers`: r, t (2×2, complex), R, T, absorption per layer, fields at any depth for any sequence of
  layers of OPT-3's media, continuously twisted layers, and thick layers taken incoherently.
- **Method.** Scattering matrices joined by Redheffer's star product (only decaying exponentials); a twisted layer in slices with
  Richardson's estimate. Incoherent thick layers: intensity 4×4 Mueller recursion, checked by averaging the phase.
- **Reuse / replaces.** Generalises `interfaces.stack`, which stays as the fast isotropic path; replaces the third copy of the
  same matrices in `rays.Coating.r` by a call.
- **Checks.** Isotropic: `stack` and tmm to 1e-12; quarter- and half-wave plates at normal incidence with their Fabry–Pérot
  ripple in closed form; the cholesteric's exact solution along its axis (de Vries); reciprocity and energy.
- **Needs** OPT-3. **Risk.** Low.

#### OPT-5. Crystals made by fields and strain, and the crystals' data (A, G2; size 1)
- **Computes.** `core.optics.induced`: Δ(ε⁻¹)_ij = r_ijk E_k + s_ijkl E_k E_l + p_ijkl u_kl (Pockels, Kerr, photoelastic), the
  magneto-optic antisymmetric part i e_ijk g_k(B) (Faraday, Voigt), natural rotation; each gives the tensor OPT-3 and OPT-4
  take. Point-group symmetry fills a tensor from its independent constants and refuses forbidden ones.
- **Data** (`core.data_crystals`). Principal indices with ranges: calcite, α-quartz, sapphire, rutile, KDP, ADP, BBO, LBO,
  LiNbO₃, YVO₄, MgF₂ (both rays), mica (refractiveindex.info, CC0). r_ij of KDP, LiNbO₃; p_ij of silica, water; Verdet
  constants of silica, SF glasses, TGG; rotation of quartz; d_ij for OPT-15: from papers and makers' sheets, each
  read and recorded. Licence: single published values with citation, no copied tables.
- **Checks.** Half-wave voltage of longitudinal KDP; Faraday angle = V B L from g; Brewster's stress law; the number
  of independent constants of every crystal class against Nye's tables.
- **Needs** OPT-3, OPT-4; E and B from `em`, strain from the elasticity area. **Risk.** The data, not the code: signs and
  conventions of r_ij and p_ij differ between sources.

#### OPT-6. Rays in any medium: graded, moving, anisotropic (A, G3; size 1)
- **Computes.** `core.optics.eikonal`: paths, phase, group time, polarisation and amplitude of a ray in n(r, ω), in ε_ij(r), or in
  a medium moving with v(r).
- **Method.** Hamilton's equations dr/dσ = ∂H/∂k, dk/dσ = −∂H/∂r: H = (k² − n²k₀²)/2; for a moving medium Gordon's metric
  g^{μν} = η^{μν} + (n² − 1)u^μu^ν; for a crystal the eigenvalue of OPT-3. DOP853 with events at bodies' surfaces. Amplitude by the
  2×2 ray Jacobian carried along (its zeros count caustics: −π/2 each); polarisation by Rytov's parallel transport.
  n(r) is a callable or a field on a grid (from T, density, composition) by a C² spline with its error.
- **Reuse.** `core.gravity.rays` and `kerr_null` for the pattern of null geodesics; a `Graded` medium for `rays.trace_scene`.
- **Checks.** Luneburg's lens, Maxwell's fish-eye, the parabolic fibre's period, Bouguer's invariant n r sin φ; Fizeau's drag; the
  Sagnac phase 8πΩA/(λc); a stratified medium against many thin layers of Snell's law. Against `fdtd` after OPT-19.
- **Needs** OPT-1, OPT-2 (OPT-3 for crystals); T(r) from heat. **Risk.** Ray tubes near caustics: refuse amplitudes there.

#### OPT-7. Partially coherent light (A, G4; size 1)
- **Computes.** `core.optics.coherence`: a field given by its cross-spectral density W(r₁, r₂, ω) (scalar or 2×2), as coherent modes
  or as independent source points; its passage through *any* linear solver of the engine; γ(τ), μ(r₁, r₂), visibility, the
  spectrum behind an interferometer, degree of polarisation.
- **Method.** Mercer's modes by Nyström's quadrature and `eigh`; each mode propagated by `angular_spectrum`, `layers`, `gratings` or a
  callable; powers added. Truncation error = the eigenvalues left out. Time: Wiener–Khinchin over the source's line shape.
  Interferometers (Michelson, Mach–Zehnder, Young, Fabry–Pérot) as two or more paths with their delays and Jones matrices, not as
  separate modules; `fourier_spectrum` inverts an interferogram.
- **Checks.** The Gaussian Schell-model source: its modes and its spreading in closed form; van Cittert–Zernike's 2J₁(v)/v for a
  disc; the sodium doublet's visibility period 0.582 mm (computed here from 589.3 nm and 0.597 nm); energy. Second method: a
  random ensemble (OPT-8) with its statistical error.
- **Needs** nothing new. **Replaces** the source-width formulas of `paraxial_ensemble` as their general law (checked against them).
- **Risk.** 2-D transverse sources need up to 10³–10⁴ modes: GPU batches.

#### OPT-8. Light as a random process, and its detection (A, G5; size 1)
- **Computes.** `core.optics.statistics`: realisations of thermal, multimode, phase-diffusing laser and mixed fields with a given
  spectrum and W; g⁽¹⁾, g⁽²⁾; photon counts P(n, T); speckle; the Hanbury Brown–Twiss correlation of two detectors.
- **Method.** Complex Gaussian processes by the modes of OPT-7 in space and the Karhunen–Loève modes of the line in time; counts by
  Mandel's formula: exactly, the counts' generating function Π(1 + (1 − q)w_k)⁻¹ over the modes; the event stream as a doubly
  stochastic Poisson process handed to `models.photodetector.detect`.
- **Checks.** g⁽²⁾ = 1 + |g⁽¹⁾|²; Bose–Einstein and Poisson limits; variance ⟨n⟩ + ⟨n⟩²/M; Lorentzian light's exact moments;
  `bell_stats.pair_pgf` with K modes; speckle contrast 1/√M.
- **Needs** OPT-7. **Risk.** Low.

#### OPT-9. Spectral lines: emission, absorption, gain (A, G6; size 1)
- **Computes.** `core.optics.lines`: A, B and f from dipole matrix elements; natural, Doppler and Lorentz pressure profiles and their
  convolution (Voigt); σ(ν), absorption and gain coefficients for given populations; the index near a line; saturation; the
  spectrum leaving a uniform slab (curve of growth).
- **Method.** A = ω³|d|²/(3πε₀ħc³) summed over sublevels by Clebsch–Gordan coefficients; Voigt by `scipy.special.wofz`;
  σ(ν) = (λ²/8π)(g₂/g₁)A g(ν); n from the same complex profile.
- **Reuse.** `central3d.dipole`, `hydrogen`, `two_level.steady_excited_population` (saturation's second method).
- **Checks.** Lyman α: 6.26·10⁸ s⁻¹ (computed here in closed form); detailed balance with Planck's law; ∫σdν = πe²f/(mc) (Gaussian
  units); Σf = 1 for hydrogen with the continuum; Voigt's limits.
- **Data.** NIST ASD values of A for H, He, Na, Hg, Ne lines, each cited (as `lamp_lines_nist`).
- **Needs** OPT-1; populations from statistical physics (Boltzmann, Saha). **Risk.** Pressure widths are data for each pair of gases:
  take them as input.

#### OPT-10. Radiative transfer in 3-D by Monte Carlo (A, G7; size 1)
- **Computes.** `core.optics.transfer_mc`: (ŝ·∇)I = −(κ + σ_s)I + κB(T) + σ_s∫p I dΩ′ with the Stokes vector, in bodies of OPT-2 with κ, σ_s, p
  uniform or on a grid; escaping light by direction, maps of absorbed power, images, the paths' time spread.
- **Method.** Photon packets with weights; free paths by delta tracking on graded grids; scattering by any Mueller matrix (Mie's from
  `mie_poly`, Rayleigh, Henyey–Greenstein as a model); Fresnel at faces; peel-off for images; variance from batches. CuPy kernel
  registered in `core.backend`.
- **Checks.** Beer–Lambert; Chandrasekhar's H-function for a half-space; the diffusion law T ≈ (1 + z₀)/(L/ℓ* + 2z₀), z₀ = 0.7104;
  energy to round-off. Second method: OPT-24; CPU = GPU statistically.
- **Needs** OPT-2. **Risk.** Optical depths ≫ 100 are slow: hand over to diffusion, measured.

#### OPT-11. Light scattered by molecules and fluctuations (A, G8; size 1)
- **Computes.** `core.optics.molecular`: Rayleigh's cross-section with the depolarisation factor; Lorentz–Lorenz; Einstein–Smoluchowski's
  extinction ω⁴/(6πc⁴)·(ρ∂ε/∂ρ)²kTκ_T of a fluid; the spectrum of the scattered light: Brillouin's doublet and the central
  line from linear hydrodynamics (Landau–Placzek); Ornstein–Zernike's growth near a critical point; Raman lines from a given
  polarisability derivative; rotational Raman of N₂, O₂.
- **Reuse.** `data` for water and air; the dynamic structure factor S(q, ω) of `core.md` runs as an independent source.
- **Checks.** Water at 532 nm backwards: a shift of 7.43 GHz (computed here); the ratio γ − 1; the gas limit of the fluid formula =
  Rayleigh; small spheres of `mie`; S(q, ω) of a Lennard-Jones fluid from `core.md` against the hydrodynamic form at small q.
- **Needs** nothing; feeds OPT-10 (sky). **Risk.** The MD comparison needs runs of hours; make it optional.

#### OPT-12. Modes of any waveguide (A, G9; size 1, large; shared with em)
- **Computes.** `core.em.modes`: for a cross-section ε(x, y) (diagonal or full tensor, complex, PEC parts) the vector modes: β, fields,
  group index, dispersion, power in the core, loss; leaky and bent guides; overlap and launch efficiency of any beam; cut-offs.
- **Method.** Transverse magnetic field on a Yee cross-section, sparse eigenproblem for β² by `scipy.sparse.linalg.eigs` with shift and
  invert; sub-pixel tensors; PML; a bend by n(1 + x/R). 1-D sections (slabs) by the same code and by OPT-4's poles. In
  `theories.approx`: LP modes, effective index, coupled-mode theory with the overlap integrals from these modes.
- **Checks.** The exact characteristic equation of the round step fibre (HE, EH, TE, TM), written as `core.optics.fibre_modes`
  (also gives the V < 100 range that `light_guide` refuses); slab closed forms; the metal rectangle and coax; silica fibre's
  zero of dispersion near 1.3 µm (m); at V ≥ 100 the group delays against `light_guide`; coupler's beat length = supermodes'.
- **Needs** OPT-1, OPT-2 (sections). **Risk.** High-contrast corners: first order without the tensor average; estimate by refinement.

#### OPT-13. Modes of open resonators (A, G10; size 1)
- **Computes.** `core.optics.resonators`: the eigenmodes, losses and frequencies of a chain of mirrors, lenses, apertures and media;
  stability; unstable resonators; astigmatic and ring cavities.
- **Method.** The round trip as a linear operator on the transverse field (exact propagation by `angular_spectrum`; a Hankel form for
  round mirrors), its eigenvalues by Arnoldi (Fox–Li's iteration as the plain check). `theories.approx.abcd_cavity`: g₁g₂, spot
  sizes, (q + (1 + m + n) arccos ±√(g₁g₂)/π)c/2L.
- **Checks.** The confocal strip: prolate spheroidal functions (scipy) exactly; large mirrors → Hermite–Gauss of `beams_paraxial`; the
  geometric magnification of an unstable cavity; a plane cavity's finesse = `thin_films.airy`.
- **Needs** nothing (OPT-21 makes elements richer). **Risk.** Near-degenerate losses at high Fresnel numbers: return the subspace.

#### OPT-14. Lasers by rate equations (A, G10; size 1)
- **Computes.** `core.optics.laser_rates`: populations N_i(z, t) of any level scheme coupled to photon numbers of several modes: threshold, slope,
  relaxation oscillation, gain switching, Q-switching, spatial hole burning, pumping by lamp or beam, amplifiers, passive
  mode locking by Haus's equation (in `theories.approx`).
- **Method.** Radau with the Jacobian from the scheme; steady state by Newton with continuation in the pump; amplifier in the moving
  frame along characteristics. Spontaneous emission by the Einstein relation of OPT-9, noise as Langevin terms.
- **Checks.** Threshold and slope in closed form; ω_r² = (r − 1)/(τ_c τ₂); the Q-switch's transcendental energy; Frantz–Nodvik's
  solution; Schawlow–Townes' width from the noise runs. Second method: OPT-26.
- **Data.** σ, τ, levels of Nd:YAG, ruby, Ti:sapphire, He–Ne, Er:glass: single published values with citation.
- **Needs** OPT-9, OPT-13. **Risk.** A model of populations, so the scheme's constants are data: `core` holds the equations, the
  schemes go to `theories.models`.

#### OPT-15. Nonlinear propagation of pulses along one line (A, G11; size 1)
- **Computes.** `core.optics.nonlinear`: the real forward field of both polarisations through a medium with full dispersion, χ⁽²⁾ (any
  tensor), χ⁽³⁾, Raman response, loss: harmonics, sum and difference, parametric gain, self-phase modulation, solitons,
  supercontinuum, quasi-phase matching.
- **Method.** ∂_z Ê(ω) = i[k(ω) − ω/v]Ê + iω²P̂_NL/(2ε₀c²k): the unidirectional equation, no envelope, no slowly varying amplitude;
  adaptive RK in the interaction picture; padding against aliasing. `theories.approx.coupled_waves` (Armstrong's equations)
  and `nlse` stand beside it with the measured difference. `phase_matching` from OPT-3's eigenwaves, d_eff from the tensor.
- **Checks.** tanh² and sinc² of the second harmonic; Jacobi's sn with depletion and mismatch; Manley–Rowe; the fundamental soliton
  unchanged and the N = 2 period; SPM's phase; BBO's angle 22.8° for 1064 → 532 nm (m). Second method: OPT-28.
- **Needs** OPT-3, OPT-5. **Risk.** Neglects the reflected wave: a stated error, measured by FDTD. Belongs to `core` only with that
  statement.

#### OPT-16. Quantised modes of light (A, G12; size 1)
- **Computes.** `core.quantum.bosons`: states of n modes as Gaussian states (mean, covariance) and as Fock tensors; beam splitters, phase
  shifters, any passive network, one- and two-mode squeezing, loss, thermal noise; photon counting, homodyne and heterodyne; P, Q, Wigner
  functions; Hong–Ou–Mandel with wave packets' overlap; pair sources with their spectral Schmidt modes.
- **Method.** Symplectic matrices; in Fock space the network by permanents (Ryser) for few photons and by truncated exponentials otherwise,
  truncation error returned; detectors as POVMs (`qubits.povm_*` and `photodetector`).
- **Checks.** Coherent in → coherent out; HOM zero; variance e^{∓2r}; the twin beam's thermal halves and Klyshko's ratio = `bell_stats`;
  W(0) = (−1)ⁿ·2/π for Fock states; Gaussian and Fock routes agree; QuTiP in `tests/external`.
- **Needs** OPT-8 for classical limits. **Risk.** Conventions of ħ and quadratures: state once.

#### OPT-17. Atoms with quantised light: spectra and correlations (A, G12; size 1)
- **Computes.** `core.quantum.atom_field`: a builder of tensor spaces (atoms of many levels with Clebsch–Gordan couplings, modes), sparse H and L_k;
  steady states, ⟨A(t + τ)B(t)⟩ by the quantum regression theorem, emitted spectra, g⁽²⁾(τ); Jaynes–Cummings, vacuum Rabi
  splitting, Λ systems and transparency, optical pumping, Zeeman sublevels.
- **Method.** Sparse Liouvillian with LU or GMRES to d ~ 300; beyond it `jumps` with sparse steps; Wigner–Weisskopf decay from a mode
  continuum as a check of the Markov rate.
- **Reuse / extends.** `open_systems` (dense, d ≲ 30), `jumps`, `two_level` (its classical drive becomes the limit of a strong field).
- **Checks.** Mollow's triplet and g⁽²⁾ of resonance fluorescence in closed form; the collapse and revival sum; 2g splitting; the Λ
  system's susceptibility; `two_level.waiting_time_density`; QuTiP.
- **Needs** OPT-16, OPT-9. **Risk.** Memory of the LU: iterate with a preconditioner.

#### OPT-18. Diffraction of X-rays, electrons and neutrons by matter (A, G13; size 1; shared with solid state)
- **Computes.** `core.diffraction`: F(hkl) of any crystal (cell, atoms, occupancies, Debye–Waller), Ewald's construction, Laue, rotating and
  powder patterns with widths; Debye's sum for clusters, glasses, liquids from coordinates; small-angle scattering.
- **Method.** Single scattering. Form factors: X-rays f₀(q) + f′ + if″; electrons by Mott–Bethe from f₀; neutrons b. Systematic absences
  from the atoms themselves, no space-group table needed. Large sums by type-1 non-uniform FFT of own code or direct on the GPU.
- **Checks.** Si 111 with Cu Kα₁: 2θ = 28.44° (computed here); absences of fcc, diamond, NaCl; Laue's function of a finite block; a sphere's
  form factor; Davisson–Germer (54 eV, 1.67 Å); g(r) of `core.md` transformed against the direct sum.
- **Data.** f₀ coefficients (Cromer–Mann or Waasmaier–Kirfel) and f′, f″: xraylib carries them under BSD (m: licence and table's origin to
  be read); neutron lengths from NIST's table.
- **Needs** a crystal object: agree on one with the solid-state area. **Risk.** Kinematic limit: refuse where the extinction length is
  reached (the estimate is part of the step).

### Wave 2: depth (19 steps)

#### OPT-19. FDTD in tensor and graded media; second order at surfaces (B, G14; size 1; shared with em)
- **Computes.** In `core.em.fdtd`: full 3×3 ε⁻¹ per node, magnetised Drude and gyrotropic poles, ε given as a function or field inside a body,
  the full sub-pixel tensor of Farjadpour/Kottke in place of its diagonal, conformal conductors (Dey–Mittra), magnetic poles.
- **Method.** The symmetric positive discretisation of Werner and Cary for the tensor; the stability bound by Lanczos on the assembled map, as for
  wires; edge fractions from OPT-2.
- **Checks.** OPT-4's reflection of a tilted uniaxial slab; Faraday angle; the TE cylinder ε = 6 at second order (today 2.6 → 1.4 → 0.8 %); the
  PEC cylinder below 0.2 % at 40 cells (today −1.6…−2.0 %); the Luneburg lens; old runs bit-identical.
- **Needs** OPT-1, OPT-2, OPT-4. **Risk.** The GPU kernel grows; dispersive interfaces stay a staircase unless done with auxiliary fields: say so.

#### OPT-20. What light does to a body: heat and force (B, G15; size 1)
- **Computes.** `core.em.loads`: from any solution (FDTD, layers, Mie, rays, transfer) absorbed power per volume on the caller's grid in W/m³ for a
  given incident intensity; force and torque in N, N·m; stress on a surface.
- **Method.** Q = ½ωε₀E*·Im ε·E (Hermitian part for tensors); Maxwell's stress over a closed box in the surrounding vacuum or fluid; for rays the
  momentum of every segment at every face. A monitor in `fdtd` keeps |E|² per frequency. One result class with units, read by the heat and
  rigid-body solvers.
- **Checks.** ∫Q dV = C_abs I of Mie; force = (Q_ext − gQ_sca)πa²I/c; a slab (1 + R − T)I/c; the torque of a wave plate; rays against Mie at large x;
  the stress box's position does not matter.
- **Needs** OPT-19 (tensors); consumers in heat and mechanics. **Risk.** Force *inside* a dielectric fluid depends on the definition (Abraham,
  Minkowski): give total forces only, name the choice for densities.

#### OPT-21. A bench of wave elements and exact focusing (B, G16; size 1)
- **Computes.** `core.optics.bench`: a two-component field through a row of elements: free space, a stop or mask t(x, y), a real lens (phase and amplitude
  from `pupil_psf`), a stack or crystal plate (its 2×2 matrix for every plane wave), a grating (its orders), a hologram recorded from two
  fields; focusing at high aperture by Richards–Wolf's integral; the inverse problem of a phase from intensities (Gerchberg–Saxton) as a
  tool.
- **Method.** `angular_spectrum` between elements, the sampling chosen per gap (transfer function, scaled Fresnel, chirp-z zoom) with the window error
  returned. Thin elements live in `theories.approx.thin_elements`.
- **Checks.** 4f imaging; Airy; Poisson's spot from `circle_on_axis`; Talbot's planes; Richards–Wolf on the axis; a focused field on a sphere against
  OPT-33. **Replaces** `beams_thin_masks.propagate`; Talbot, holography, spatial filters become uses of it.
- **Needs** OPT-4, OPT-7. **Risk.** Low.

#### OPT-22. The ray scene: free bodies, coated and crystal faces (B, G17; size 1)
- **Computes.** `rays.trace_scene` over OPT-2's bodies; thin films on *refracting* faces with their phases; faces of crystals with o and e rays;
  absorbing media with complex Fresnel factors or a refusal (F1 below); `Graded` media of OPT-6.
- **Checks.** An aspheric lens and a mesh against the exact quadric; a coated plate = `layers`; Wollaston's and Glan's angles; the ledger to 1e-15; old
  scenes bit-identical. **Needs** OPT-2, OPT-3, OPT-4, OPT-6. **Risk.** Phase of a mesh's rays is wrong at the facet's scale: refuse optical paths from
  unsmoothed meshes.

#### OPT-23. The ray scene: scattering faces, light sources, GPU (B, G17; size 1)
- **Computes.** Faces with a scattering law (Lambert, a microfacet law from a roughness spectrum, a measured ABg table), sources with a given radiance
  or measured angular file, fluorescent bodies; irradiance on any body with its statistical error; a batch kernel on the GPU.
- **Checks.** The integrating sphere's multiplier ρ/(1 − ρ(1 − f)); reciprocity of every law; `imaging.free_space_planes`; `surface_scatter`'s total;
  CPU against GPU. **Needs** OPT-22, OPT-10's kernel. **Risk.** fp32 on the GPU loses optical paths: powers only.

#### OPT-24. Radiative transfer by ordinates, and radiation with conduction (B, G7; size 1; shared with heat)
- **Computes.** `core.optics.transfer_slab`: layers of any κ, σ_s, phase function, T(z), with polarisation; the divergence of the flux; equilibrium
  temperature with conduction; exchange between grey or spectral surfaces through a medium. `theories.approx.transfer`: two-stream,
  Eddington, diffusion, Rosseland's mean.
- **Method.** Discrete ordinates with eigenvectors per layer and scaled exponentials; Newton on T(z).
- **Checks.** Hopf's function: q(0) = 1/√3, q(∞) = 0.710446; H-functions; OPT-10; the black limit = view factors. **Needs** OPT-10; the heat
  equation. **Risk.** Low.

#### OPT-25. One-way propagation through extended structures (B, G20; size 1)
- **Computes.** `theories.approx.one_way`: i∂_zψ = [k₀n₀ − √(∇⊥² + k₀²n(x, y, z)²)]ψ for light, X-rays and fast electrons (then the potential takes the
  place of n²).
- **Method.** The paraxial form is a 2-D Schrödinger equation in z: wrap `schrodinger_nd.SplitOperator` with its GPU kernel; the wide-angle form by the
  exact free step between phase screens (multislice).
- **Checks.** The graded fibre's period (OPT-6), modes of OPT-12 stay modes, a coupler's beat length, a thick hologram against `gratings` and Kogelnik;
  the reflected power neglected, measured by `fdtd`. **Needs** OPT-12. **Risk.** Low.

#### OPT-26. Maxwell–Bloch: the laser and coherent pulses in time (B, G10; size 1)
- **Computes.** `core.optics.maxwell_bloch`: Maxwell's equations in 1-D with a density matrix of N levels at every node, no rotating-wave approximation (an
  option with it): start of a laser, multimode dynamics, self-induced transparency, photon echo, superfluorescence.
- **Method.** Yee step with a Strang split; the local step by the exact exponential of `open_systems`; noise from OPT-14's relation.
- **Checks.** McCall–Hahn's area theorem dA/dz = −(α/2) sin A and the 2π sech pulse; OPT-14's threshold and slope; `two_level` at a node; linear
  absorption = OPT-9. **Needs** OPT-9, OPT-14. **Risk.** 20 cells per optical period over a cavity of 10³–10⁵ waves: the option with
  envelopes for long ones.

#### OPT-27. Nonlinear beams: focusing, walk-off, space and time (B, G11; size 1)
- **Computes.** OPT-15's equation with the transverse Laplacian: (r, t) and (x, y) + z, (x, y, t) on the GPU where it fits: self-focusing, spatial walk-off,
  focused second harmonic.
- **Checks.** Townes' profile and its critical power; Boyd–Kleinman's optimum 1.068 (m); linear limit = `angular_spectrum`. **Needs** OPT-15, OPT-25.
  **Risk.** Collapse is a singularity: stop with a refusal when the spectrum reaches the grid's edge. Ionisation left out.

#### OPT-28. FDTD with nonlinear and active media (B, G14; size 1; shared with em)
- **Computes.** χ⁽²⁾, Kerr, Raman and saturable gain as polarisations at the nodes. **Method.** Newton per node on D = ε(E)E; auxiliary equations for
  Raman and gain; energy ledger. **Checks.** OPT-15's harmonic and soliton; a Kerr film's bistability against its implicit solution; a laser slab's
  threshold from the poles of `layers`. **Needs** OPT-19, OPT-15, OPT-14. **Risk.** Stability is no longer a linear bound: watch the energy.

#### OPT-29. Emission in a structured surrounding; many atoms; light's force on atoms (B, G25; size 1)
- **Computes.** `core.optics.green`: the dyadic Green function of layers and of a sphere; local density of states, decay rate and pattern of a dipole near
  them; coupled dipoles: superradiance; `core.quantum.atom_motion`: scattering and dipole forces, Doppler cooling, a trap, by jumps with recoil.
- **Method.** Sommerfeld integrals on a deformed path; dipoles as a non-Hermitian matrix. **Checks.** A dipole before a perfect mirror in closed form; two atoms'
  Γ±; Doppler's ħΓ/2; the far-detuned trap depth; `fdtd`'s dipole power in a cavity. **Needs** OPT-4, OPT-17. **Risk.** Quenching near metals: many
  digits in k∥.

#### OPT-30. Lenses and beams of charged particles (B, G21; size 1)
- **Computes.** `core.em.particle_optics`: for any static field with an axis: first-order rays, focal lengths, cardinal planes, image rotation; spherical and
  chromatic aberration; quadrupoles, sectors, drift and acceleration as 6×6 maps; emittance and Twiss functions; space charge of a round beam.
- **Method.** The paraxial equation (relativistic) from the axis field; aberrations by Scherzer's integrals *and* by exact bundles; a vectorised integrator
  (`charge_orbit.trace` takes one particle). **Checks.** Glaser's bell field in closed form; a thin coil 1/f = e∫B²dz/(8mU); uniform field focus; a
  sector's matrix; Busch's theorem. **Needs** `axial_conductors` (being built), `magnetostatics` (iron pole pieces), OPT-2. **Risk.** The axis field's
  second derivative needs a smooth solution: use boundary-element charges, not grid differences.

#### OPT-31. The spectrum of any radiating trajectory (B, G22; size 1; shared with em)
- **Computes.** `core.em.radiation_integral`: d²W/dωdΩ and polarisation of any `Worldline`; undulator and wiggler; bunches with their form factor; in a medium
  Čerenkov's and, at boundaries, transition radiation.
- **Method.** Jackson's integral with Levin's quadrature between stationary points, end terms explicit; media: Frank–Tamm for a finite track and the field
  matching of a uniformly moving charge at layers (OPT-4). **Checks.** `synchrotron_angular_spectrum`, `harmonic_angular_power`; undulator harmonics; Frank–Tamm;
  Ginzburg–Frank; ∫ = Liénard. **Needs** OPT-4. **Risk.** Low.

#### OPT-32. Matter for X-rays: index, attenuation, tubes (B, G23; size 1; shared with nuclear)
- **Computes.** δ + iβ = (r_e λ²/2π)Σ N_j(f₁ + if₂) as `materials` entries; μ/ρ split into photoelectric, coherent, Compton; a tube's spectrum (Kramers' law and
  lines, a model with data); fluorescence yields. OPT-10 with photons that lose energy: radiography and shielding.
- **Checks.** f₁ from f₂ by OPT-1's KK; critical angles and multilayer mirrors by `stack`; `compton` as the free limit; NIST's sums as reference.
- **Data.** As OPT-18. **Needs** OPT-1, OPT-10, OPT-18. **Risk.** Licences of tables.

#### OPT-33. Spheres in shells, in clusters, in beams (B, G18; size 1)
- **Computes.** `core.optics.multisphere`: concentric layers; many spheres with all multiple scattering; any incident field given by plane waves
  (`VortexBeam`, a focused beam of OPT-21); near field, force and torque.
- **Method.** Stable recursion for layers; T-matrices with translation by rotation, axial shift, rotation; GMRES. **Checks.** One layer = `mie`; the optical theorem;
  two spheres at large distance; order of the cluster's list; trap stiffness's Rayleigh limit; OPT-34. **Needs** OPT-20. **Risk.** Touching metal
  spheres converge slowly: estimate and refuse.

#### OPT-34. Scattering by a body of any shape (B, G18; size 1; shared with em)
- **Computes.** `core.em.volume_integral`: E(r) = E_inc + ∫G(k₀²(ε − 1))E for any body and any tensor ε on a cubic lattice; cross-sections, Mueller matrix, orientation
  averages, heat and force.
- **Method.** Discrete dipoles with the lattice dispersion polarisability, FFT products, BiCGStab/GMRES on the GPU: 128³ cells take 0.10 GB per vector and 1.6 GB for
  the kernel (computed here), which fits 11 GB; about x ≤ 30 at m = 1.33. **Checks.** Mie at three refinements with Richardson; a spheroid's Rayleigh limit; a
  cube against `fdtd`. **Needs** OPT-2, OPT-20. **Risk.** |m| > 3 and metals converge badly: refuse beyond a measured range.
- This is *the* frequency-domain solver for finite bodies; FDTD stays the check. No finite-element code besides it.

#### OPT-35. Gratings in two directions and any mount (B, G19; size 1)
- **Computes.** `core.optics.periodic`: a layer periodic in x and y, any plane of incidence, tensors; complex 2×2 matrices per order.
- **Method.** `gratings`' scattering matrices with 2N × 2N eigenproblems and Li's factorisation, normal-vector fields for round holes. M = 7 gives 450 × 450, M = 15
  1922 × 1922 per layer (computed here): the latter on the GPU or minutes on the CPU. **Checks.** 1-D conical = the exact rotation of in-plane solutions for a
  perfect conductor; `gratings` in the limit; `layers` without blocks; `fdtd` with Bloch sides. **Extends** `gratings` (kept as its fast case and reference);
  also cures the slow metal reliefs only in part. **Needs** OPT-4. **Risk.** Convergence for metals: the same self-widening window.

#### OPT-36. Bands of photonic crystals; effective media (B, G19; size 1)
- **Computes.** `core.optics.bands`: ω(k) and fields in 1-, 2-, 3-D crystals, density of states, gaps; `theories.approx.effective_medium`: Maxwell Garnett,
  Bruggeman, Rytov's layers with their measured difference. **Method.** ∇×ε⁻¹∇×H = (ω/c)²H in transverse plane waves, LOBPCG with FFT (as `schrodinger_nd.eigenstates`).
- **Checks.** A Bragg stack's closed form; a rod lattice's published gap; the long-wave limit against the approximations; `fdtd` with a Bloch phase. **Needs** OPT-2.
  **Risk.** Low.

#### OPT-37. Heat radiation of real surfaces; near field; Lifshitz's force (B, G24; size 1; shared with heat)
- **Computes.** `core.optics.thermal_emission`: ε(λ, θ, T) of any stack by Kirchhoff's law, total emissivities, exchange between plates at any gap; the van der Waals and
  Casimir pressure between layered plates at T.
- **Method.** Fluctuational electrodynamics from `layers`' r_s, r_p; the pressure by Matsubara's sum with ε(iξ) of OPT-1. **Checks.** σT⁴ far away; Hagen–Rubens;
  π²ħc/(240d⁴) for ideal mirrors; London's d⁻³. **Data.** Tungsten's constants at 2000–3000 K for the lamp. **Needs** OPT-1, OPT-4. **Risk.** The force depends on the
  data at low frequency (Drude or plasma): offer both, named.

### Wave 3: specialities (3 steps)

- **OPT-38. Dynamical diffraction in perfect crystals** (C): Darwin's curve, Laue case, Takagi–Taupin in 2-D for bent crystals; `core.diffraction_dynamical`. Checks: the
  symmetric Bragg case in closed form, thin crystal → OPT-18. Needs OPT-18, OPT-32. Size 1. Risk: low.
- **OPT-39. Images in the electron microscope** (C): multislice through atoms (OPT-25), the lens's C_s and defocus (OPT-30), partial coherence (OPT-7), contrast transfer;
  no ptychography. Checks: weak phase object, a crystal's two-beam pendellösung, OPT-18. Size 1. Risk: GPU memory at 4096² × many slices is fine; inelastic
  scattering is left out.
- **OPT-40. The camera** (C, `theories.models.camera`): quantum efficiency, shot and read noise, pixel response, saturation, colour filters, after OPT-8 and `imaging`. Data: one
  measured sensor (EMVA 1288 sheet). Size 1. Risk: a model with one device's data.

### Dependencies and what to do first

`1 → 3 → 4 → 5 → 15`, `2 → 6, 10, 12, 19, 22, 34`, `7 → 8 → 16 → 17`, `9 → 14 → 26`, `4 → 19 → 20`. OPT-1, -2, -7, -9 can start side by side; then -3, -8, -10, -11, -13.
If only ten steps are affordable: 1, 2, 3, 4, 7, 9, 10, 12, 15, 16. If heat and mechanics are built at the same time, pull 19 and 20 forward to follow 4: they are the joint.

**Who owns the shared steps** (to be decided once): 2 (all), 12, 19, 28, 31, 34 (em), 18 (solid state), 24, 37 (heat), 32 (nuclear), 17, 29 (quantum).
No step needs days of computing. Not freely available as a whole: measured r_ij, p_ij, Verdet and d_ij tables (single values can be cited).

---

## 4. What should not be built

- **A module per textbook effect** (Talbot, Poisson's spot, Newton's rings, moiré, holography, each interferometer, each prism polariser). They are uses of OPT-4, -7, -21, -22.
- **A finite-element Maxwell solver.** Volume integral + FDTD + RCWA + modes cover the bodies; a mesh generator and edge elements would cost several steps and bring no new law.
- **A lens-design package** (optimiser, tolerancing, vendor catalogues) and inverse design of photonic chips: engineering, not physics.
- **Line-by-line atmospheres** (HITRAN and the like): registration and size; OPT-9 takes a user's list.
- **Strong-field physics and high harmonics here**: they belong to the time-dependent Schrödinger equation of the quantum area.
- **Free-electron lasers, filaments with plasma, semiconductor laser devices**: after plasma and solid state exist.
- **A rewrite of what is good**: `interfaces`, `gratings`, `rays`, `mie` stay as fast exact cases and become the checks of the general solvers.
- **More glasses.** Thirteen are enough; the missing *kinds* of matter (crystals, semiconductors, gases, hot metals) are not.

---

## 5. Faults and duplications met

- **F1, a silent wrong result.** `core/optics/rays.py` (centred `trace`, l. 771; `trace_scene`): a refracting face takes the real part of the index for Fresnel's factors and does not refuse a strongly
  absorbing medium. Air → gold at 550 nm, normal incidence: `trace_scene` reflects 0.1646, `interfaces.stack` gives 0.7923 (run here). The docstring states κ/n < 1.1·10⁻⁶; the code
  does not check. A coded refusal is a few lines; the cure is OPT-22.
- **F2.** `core/em/fdtd.py:62` refers to fits of real materials in `theories.models`; there are none.
- **F3.** `core/optics/interfaces.py:13` describes Byrnes's interface matrices; `stack` (from l. 188) uses Abelès's characteristic matrices.
- **F4.** `core/numerics.py:4` announces «Hankel asymptotics»; they are in `core/optics/scalar.py`.
- **D1. The transfer matrix of layers three times**: `interfaces._layer`, `rays.Coating.r` (l. 1360), `thin_films`' closed forms (these are a real second method: keep).
- **D2. The angular spectrum twice**: `optics.angular_spectrum` and `quantum/line_spectrum.angular_propagate` (l. 165), with different answers on band limiting, both measured; one kernel with the option.
- **D3. Water three times** in worlds: `s35_refraction/engine/kit.py:43` (against air 1.000273), `s37_dispersion/engine/rainbow_bench.py:65` (air as a parameter, 1.0 by default), `u44_mie_scattering/engine/drops.py`; `materials` has no water.
- **D4. Seven families of `Sphere`/`Box`/`Cylinder`**: `optics/rays`, `em/fdtd_geometry`, `em/magnetostatics`, `em/induction`, `em/charge_orbit`, `raytrace`, `quantum/scene`.
- **D5.** `pupil_psf.bessel_j` (l. 86) re-implements SciPy's; `gaussian_beam` and `beams_paraxial` each define `gouy`.
- **N1. Units**: FDTD is normalised, rays are in mm and nm, charges in SI, beams in natural units. Harmless inside, an obstacle to coupling: OPT-20 fixes SI at the border.
- **N2.** 102 bare `ValueError("…")` in `core/optics` stand beside the coded, translated refusals.
- **N3.** Rays, imaging, RCWA and Mie run on the CPU only; the GPU kernel in optics is the angular spectrum.

---

## 6. The working definition of «complete»

Right in spirit; four corrections for this area.

1. **«The law itself, without a small parameter» is not enough in optics.** That law is Maxwell with matter. A 5 cm glass lens at 20 cells per wavelength is 2·10¹⁹ cells (computed here). Rays, modes, coherence and transfer
   are not conveniences beside the law, they are the only way to most of the subject. So (b) must ask for the *ladder*: quantised field → Maxwell → modes and beams → rays → transfer, and for every rung a
   converter and a problem solved on both rungs with the difference measured.
2. **Half of the law is the medium.** Add an axis: isotropic, anisotropic, gyrotropic, graded, moving, dispersive, nonlinear, active, fluctuating. The engine is strong in one of these columns; a list by textbook chapters hides it.
3. **Add (f): composition.** A solver is complete when it takes the engine's common body and medium and returns loads in SI that another solver takes (heat, force, field, counts), with an error number *in the result*, not only in the docstring.
4. **The measure needs more books.** Feynman and Landau–Lifshitz hold no fibre modes, no coherence theory beyond a page, few lasers, no quantum optics. Add Born & Wolf, Mandel & Wolf, Saleh & Teich, Chandrasekhar.
