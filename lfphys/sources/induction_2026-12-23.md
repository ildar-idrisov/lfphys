# core.em.induction: sources, checks and the design's numbers (AB4 step E-IND, 2026-12-23)

The record of step E-IND of AB4-c (design `explore_AB4_2026-12-19_design.md` §1.2, §4.1, §9 question 8): what was
built, against what it was checked, the design's «Computed for this design» numbers of §4.2 recomputed with the built
engine, the published falling-magnet measurements, and the data read for S31. Revised the same day by the processing
P-IND of the internal review R-IND (`reviews/archive/2026-12-23_internal_AB4-E-IND/`): the diametric magnet and the
design's generator (§3), Lenz's rings (§1, §2), the readings of the published falls (§4). The downloaded texts, the scripts and
their outputs are kept outside the repository (the step's notes); every quotation below was searched in the downloaded
text. Every comparison with a measurement is a hypothesis until a world reproduces it with its own runs (`AGENTS.md`
§3 rule 11).

## 1. What was built

| part | where | method |
|---|---|---|
| a circular loop's A_φ | `core.em.induction.loop_A` | complete elliptic integrals in the descending Landen form, (1 − k²/2)K − E = (1 + k')(k₁²/3) R_D(0, 1 − k₁², 1), so A_φ = 8µ₀IR²r R_D/(3πD^{3/2}(1 + k')³): no cancellation on the axis or far away (Maxwell's form in `magnetostatics.maxwell_loops` loses about four digits at k² ≈ 10⁻³: the tests' 10⁻¹² differences are its) |
| magnets | `Cylinder` (also a ring magnet), `Sphere`, `Loop` | uniform magnetisation as the side's current sheet K = B_r/µ₀; A_φ by Gauss–Legendre panels no longer than twice the nearest field point's distance from the sheet (refused closer than h/800); B_r exactly as the difference of the two end loops' A_φ; a sphere's outside field the dipole's |
| a diametric magnet | `DiametricCylinder` | magnetised across its axis: K = M × n̂ on the whole surface, M sin φ along the axis on the side and ∓M ŷ on the end faces (M is tangential there, so the faces carry current: without them the distribution is not divergence-free and its flux is half the true one, −49.6 % at the design's place); grouped by x = a cos φ into plane rectangles whose four straight sides' A is in closed form; Gauss–Legendre panels in φ; posed by its magnetisation and its geometric axis (`body_axis`) |
| turns and windings | `Winding`, `turn_path` | circle, square (sharp corners), «wound» (LD's former of half-side p, the turn at offset d with corners of radius d); uniform over thickness and length; ∮A·dl by Gauss–Legendre per side and corner; for a coaxial source one eighth of each turn × 8 |
| flux linkage | `flux_linkage`, `dlinkage_dz`, `reciprocal_linkage` | any pose of the magnet (centre, axis); dΨ/dz exact (∮B_r φ̂·dl); the reciprocity ∫M·B_coil dV with Biot–Savart of straight segments as the second method |
| tables | `LinkageTable`, `axial_table`, `rotation_table` | Ψ(z) by cubic Hermite through Ψ and the exact Ψ' (EMF and force from one derivative: the interpolated system conserves energy), Ψ(θ) trigonometric, about any line normal to the coil's axis through the magnet's centre (`about`): an axial `Cylinder` tumbles about a diameter, a `DiametricCylinder` spins about its own axis; errors measured (doubled orders of the winding and of the magnet's panels; midpoints) |
| motion | `move` | one DOP853 system: the body (mass or moment of inertia), the coil's current in a series R–L loop, a wall's eddy drag K(s), gravity, an external force; the ledger ½mv² − mgs + ½Li² + ∫Ri² + ∫Kv² − ∫Fv as integrated states |
| eddy currents | `wall_drag`, `dipole_wall_drag`, `magnetic_reynolds` | K = σ∫∫2πr B_r² dr dz (B_r exact, adaptive quadrature, finite tubes by z_lo, z_hi); the dipole's thick-wall 45µ₀²m²σ(r_in⁻³ − r_out⁻³)/3072 and thin-wall 45µ₀²m²σw/(1024a⁴) |
| a ring | `ring_resistance`, `ring_inductance`, `gmd_circle`, `gmd_rectangle` | R = 2πa/(σA); L = µ₀a(ln(8a/g) − 2), g the section's geometric mean distance (a disc b e^{−1/4}; a rectangle by Maxwell's closed form) |
| Lenz's rings | `bar_ring_pose`, `bar_ring_flux`, `bar_ring_table`, `move_ring_on_bar` | a ring (closed, or cut: R = ∞) on a bar pivoted about a vertical axis is the moving body, the magnet moved by a hand on a prescribed path along the ring's axis line; Φ(α, y) through the ring carried on its arc and tilted, by `flux_linkage` in the ring's frame, on a grid with a bicubic spline (torque, force and EMF from its derivatives: the interpolated system conserves energy); I ω̇ = iΦ_α − cω, L di/dt + Ri = −Φ_α ω − Φ_y v by DOP853; the ledger in the lab frame ½Iω² + ½Li² + ∫Ri² + ∫cω² = the hand's work ∫(−iΦ_y)v dt |
| the circuit element | `theories.approx.induction_circuit.MagnetCoil` | the coil and its magnet inside any circuit of `theories.approx.circuits`: unknowns i (and s, v of a free body), q = Li + Ψ(s), the force iΨ'(s) in the body's row; or a prescribed motion with its EMF as a source and the driver's force; the circuit's ledger with the body's energy |

Why the element is in `theories`: the core imports nothing from `theories` (`LAYERS.md` §2 rule 2), and the circuit
solver's elements derive from `theories.approx.circuits_elements.Element`; the physics (Ψ, its derivative, the force)
stays in the core, the element is the lumped circuit's (as `theories.models.iron_core` is for the transformer).

## 2. Checks (`lfphys/tests/test_induction.py`, 60 tests with the parametrised cases, about 2 min on two CPUs)

* A loop's flux 2πbA_φ against Maxwell's M of coaxial circles (five geometries, 10⁻⁹; both directions); A_φ on the
  axis and far away against the dipole-like limits (10⁻⁶); a loop through a circular winding by ∮A·dl, octant and
  whole turn (10⁻¹⁰), and its exact B_r against −dM/dd.
* The engine's square turn paths carrying a square loop's A (closed form per segment) against Neumann's
  `square_loops_general` (10⁻⁹); two thick square windings by the reciprocity's Biot–Savart against
  `magnetostatics.square_mutual` (10⁻⁷).
* The magnet: a small circle against πr²B_axis − πr⁴B_axis''/8 of the finite solenoid's closed form (2·10⁻⁶); far
  away the dipole (within 3·10⁻³ and not within 3·10⁻⁴ at 0.5–0.8 m: the finite size is seen); the sheet's exact B_r
  against −∂A_φ/∂z 0.2 mm off the surface (10⁻⁶); a ring magnet as the difference of two cylinders.
* LD's 562 15 (square turns): the A-path method against the reciprocity on the axis and tilted (10⁻⁸ … 10⁻⁹),
  Ψ(0) = 72.620 mWb and dΨ/dz −1.3661 Wb/m at +36 mm; the wound turns' corners +0.12 %; a flipped magnet and the far
  side change sign.
* Tables: quadrature errors below 10⁻⁷ of the scale, the Hermite interpolation's below 10⁻⁴ (Ψ) and 5·10⁻³ (Ψ') at a
  5 mm grid; a sphere's Ψ(θ) = Ψ(0) cos θ exactly; the cylinder's Ψ(θ) against the reciprocity between nodes and
  Ψ(θ + π) = −Ψ(θ).
* ∫ε dt = −(Ψ(end) − Ψ(start)) with Ψ computed directly (10⁻⁵), the dropped magnet's lobes (−, then +, ratio 1.447),
  free fall in the open coil; the ledger constant to 10⁻⁸ of its largest term with a shorted coil, a wall and an
  external force; Lenz: the coil's force never along the velocity; the heat equals the kinetic energy lost.
* The circuit element against `move` (a fall through 562 15 shorted, 10⁻⁶ in v, 10⁻⁵ in i), its ledger (10⁻⁶); a
  prescribed push against L di/dt + Ri = −Ψ'v (10⁻⁵), the driver's work = heat + ½Li².
* Eddy drag: a sphere's quadrature against the dipole's thick-wall closed form (10⁻⁸), the thin-wall form as its
  limit; a finite magnet against the design's prototype (4.0952 and 2.0959·10⁻⁸ per S/m, 5·10⁻⁴) and against a second
  method, (∂Φ/∂z)²/(2πr) with Φ = 2πrA_φ by central differences, Richardson in the step (2·10⁻⁶); half a tube gives
  half; the terminal speed m g/K reached by the ODE (10⁻⁸).
* Published falls (§4): Levin et al. 2006, the conductivity each measurement implies (46.4, 51.5, 57.6 MS/m, 1 %) and
  the order of one, two and three magnets with its margins; MacLatchy et al. 1993 (second-hand) against Partovi &
  Morris's finite-magnet value and the measurement; Pal et al.'s ball magnets as a regression of the transcribed data
  only (§4).
* Added by the processing P-IND: an S-first table is the negative of the N-first one and its Ψ' equals central
  differences of `flux_linkage` with the axis −z; the reported interpolation errors equal independent midpoint
  comparisons (a 10 mm grid's falls about 16 × on halving: Hermite's h⁴) and the reported quadrature errors equal
  |Ψ(doubled orders) − Ψ| (not zero) for Ψ(z), Ψ(θ) and Φ(α, y); a θ table with n ≡ 2 (mod 4) keeps its odd Nyquist
  harmonic and passes through its nodes; the thin-wall closed form at 5 and 9 mm; `Loop.B_r`'s near-axis branch
  against −∂A_φ/∂z; the doubled orders reach the magnet's panels; refusals of the closed forms' walls.
* The diametric magnet (§3): the current sheet by ∮A·dl = surface magnetic charges σ_m = M·n̂ (the flux of H by the
  square turns' solid angles, written in the test) = the reciprocity ∫M·B_coil dV, to 10⁻⁸ … 10⁻⁹, on the axis and
  displaced and tilted; M normal to the coil's axis links nothing; the far field is the dipole's (3·10⁻⁴ at 1 m); the
  spinning magnet's Ψ(θ) = Ψ(0) cos θ to 10⁻¹⁰.
* The circuit element with a wall's drag (K constant and K(s)) against `move`, a moving start (its DC current
  −Ψ'(s0)v0/R), leaving its table at either end (the event, then e^{−Rt/L} and free motion), and the generator
  (prescribed rotation of the diametric magnet: the current against DOP853, the steady amplitude Ψ(0)ω/|R + jωL|,
  ⟨drive torque · ω⟩ = ⟨Ri²⟩ to 10⁻⁴).
* Lenz's rings: the coaxial pose is the axial flux; ∂Φ/∂α = −ℓ ∂Φ/∂y at α = 0 (turning the bar moves the ring along
  its axis by ℓα and tilts it only to second order); a small ring in a dipole's field is πb² B·n̂ and its derivatives
  likewise (within 10 (b/d)²); a heavy bar and a resistive ring take the angular momentum (ℓ/R) ∫ Φ_y² dy (2·10⁻⁴);
  the cut ring stays; the ledger closes to 10⁻⁹ with R, L and a damped pivot; the approaching magnet (either pole)
  pushes the ring away, the withdrawn one pulls it after.
* A ring: R; the rectangle's g against a numerical double integral (10⁻⁸ in ln g), the square's 0.44705a; L of a
  2 × 2 mm ring of 25 mm against a sum over 8 × 8 and 16 × 16 filaments (Maxwell's M, Richardson) within
  (b/a)² ln(a/b).
* The data (§5): the sellers' masses against the nominal volumes × 7.50 g/cm³.
* Refusals carry the codes `induction.bad_input`, `induction.inside_source`, `induction.out_of_table`.

**Mutation check** (the step's `scripts/mutants.py`: each mutant applied alone, the test file run): 26 of 26 killed — a factor 2 in the loop's A_φ, in the sheet current, the axial field, the octant count (8 → 4), the eddy drag (2π → π), the ring's R and the sphere's dipole; a sign of B_r, of dΨ/dz, of a straight side's dl, of the mirrored octant, of the reciprocity's coil, of the EMF and of the force in `move`, of the element's flux, force, prescribed EMF and generated power; a factor 3 in the thick-wall closed form; the ring's constant (−2 → −7/4) and the rectangle's GMD constant; the Hermite derivative's unit (/h → /2h); the rotation angle (θ → 2θ); the sphere's volume; a unit (×10³) in the magnetic Reynolds number; the element's kinetic energy ×2. **After the review** (R-IND; the processing P-IND's tests added): the review's 34 own mutants (24 killed before) now **34 of 34 killed**; the 26 above re-run on the processed code, **26 of 26 killed**; the processing's own 30 (the diametric magnet with and without its faces' currents, its side current, frame, segment factor, panels, moment and reciprocity; the spin axis; the doubled orders reaching the magnet and the panel cap; the ring's pose, tilt and arc, the bar's torque, the ring's EMF and its two motional terms, the hand's power, the pivot's heat; the ring table's errors and spline order; the element's lower end; Rm's |v|; the closed forms' checks; the Nyquist term) **29 of 30 killed**, the survivor equivalent (the rotation's sense reversed: Ψ(−θ) = Ψ(θ) for every winding the API has, all symmetric under the mirror through the coil's axis and the line of rotation).

## 3. The design's §4.2 numbers, recomputed

The magnet Ø15 × 30 mm at the design's B_r 1.30 T (to compare like with like), LD's coils as `ld_winding` gives them
(square turns, as the design), the grid 1 mm from −0.25 to 0.25 m. «Δ» is (engine − design)/design.

| quantity | design | engine | Δ | why |
|---|---|---|---|---|
| Ψ at the centre, 562 13 / 14 / 15 (mWb) | 17.966 / 36.258 / 72.620 | 17.9661 / 36.2577 / 72.6203 | 0.000 % | the same physics |
| steepest dΨ/dz (Wb/m), at ±36 mm | 0.3337 / 0.6806 / 1.3655 | 0.33384 / 0.68089 / 1.36608 | +0.04 % | the design differentiated the table numerically (1 mm); the engine's derivative is exact |
| wound turns (rounded corners) against square | — | Ψ(0) +0.150 / +0.122 / +0.118 %, max Ψ' +0.27 / +0.22 / +0.22 % | — | the design's idealisation 8 «near it measured by E-IND»: measured |
| pushed through 562 15 at 0.1 / 0.3 / 1.0 m/s: EMF peak (mV) | 136.55 / 409.65 / 1365.51 | 136.61 / 409.84 / 1366.13 | +0.05 % | as above |
| the lobe's area (mV s) | 72.3904 | 72.4021 | +0.016 % | the design integrated the finite-difference EMF; the engine's is Ψ(0) − Ψ(−0.25) exactly |
| the 87V's display (one pole, 80 % in 100 ms) | 96 / 81 / 49 % | 96.1 / 81.3 / 49.1 % | +0.1 … +0.4 % | the exact one-pole filter (`instruments_electric.first_order`) against the design's sampled recursion |
| dropped from 10 cm: lobes (mV) | −1545.99 / +2237.69 | −1546.74 / +2238.97 | +0.05 % | the derivative |
| dropped from 20 cm: lobes (mV) | −2452.78 / +2942.12 | −2453.83 / +2943.35 | +0.04 % | the derivative |
| shorted, 0.3 m/s, 562 13 / 14 / 15: peak current (mA) | 166.58 / 81.54 / 43.05 | 166.69 / 81.59 / 43.07 | +0.05 … +0.07 % | the derivative; the circuit element and a direct ODE agree to 2·10⁻³ of the peak, which is the element's DC start (the steady current of the motion at t = 0, 0.08 mA) against the ODE's zero |
| peak braking force (mN) | 55.547 / 55.448 / 58.723 | 55.611 / 55.518 / 58.796 | +0.12 % | the derivative enters twice |
| heat (µJ) | 4028.77 / 3984.45 / 4213.54 | 4031.46 / 3987.16 / 4216.41 | +0.07 % | the same; the circuit's ledger: the hand's work = the heat to 10⁻¹⁰ |
| K/σ, Ø12 × 12 in 6.5–7.5 mm (N s/m per S/m) | 4.0952·10⁻⁸ | 4.09634·10⁻⁸ | +0.028 % | the design's central differences on a 0.1 mm grid (−3.3·10⁻⁴, reproduced by the test's second method on the same grid) |
| K/σ, Ø10 × 20 in 6.5–7.5 / Ø12 × 12 in 6.5–8.5 | 2.0959 / 6.6294·10⁻⁸ | 2.09616 / 6.63101·10⁻⁸ | +0.012 / +0.024 % | as above |
| terminal speed Ø12 × 12, 41 / 58 MS/m (cm/s) | 5.95 / 4.20 | 5.945 / 4.203 | −0.08 / +0.07 % | rounding and the above |
| Ø10 × 20 (cm/s) | 13.45 / 9.51 | 13.447 / 9.506 | −0.02 / −0.04 % | |
| Ø12 × 12, wall 6.5–8.5 mm (cm/s) | 3.67 / 2.60 | 3.673 / 2.596 | +0.08 / −0.14 % | |
| the generator (the design's device: a diametrically magnetised Ø15 × 30 spinning about its own axis, centred 52.5 mm from 562 15's centre, its axis along a side of the square), 5 / 10 / 20 rev/s: EMF amplitude (mV) | 727.60 / — / 2910.42 | 665.66 / 1331.31 / 2662.62 | −8.5 % | [error in earlier] the design's *estimate* took the axial magnet's flux at the same centre (23.1558 mWb) for the diametric one's (21.1885 mWb: ratio 0.9150); Ψ(θ) = Ψ(0) cos θ exactly (the magnetisation's part normal to the coil's axis links nothing), so the cosine itself is right |
| the same, 562 13 (mV) | 183.71 / — / 734.85 | 168.85 / 337.71 / 675.42 | −8.1 % | as above (5.3748 against 5.8467 mWb: 0.9193) |
| into a short, 562 15, 5 / 10 / 20 rev/s (mA) | 76.05 / — / 276.60 | 69.58 / 136.33 / 253.05 | −8.5 % | the sinusoid's Ψ(0)ω/|R + jωL_air| (the design's formula, exact here); 20 rev/s also by the circuit's transient (test) |
| into a short, 562 13 (mA) | 304.18 / — / 1112.36 | 279.58 / 548.48 / 1022.39 | −8.1 % | as above |
| into 10 Ω, 562 15 / 562 13, 5 / 10 / 20 rev/s (mA) | — | 34.08 / 67.82 / 133.01; 15.93 / 31.86 / 63.70 | — | W31's «load 10 Ω» |
| the motor's mean torque into a short, 562 15 / 562 13, 5 / 10 / 20 rev/s (mN m) | — | 0.732 / 1.405 / 2.420; 0.746 / 1.436 / 2.495 | — | ½ i₀² R/ω, equal to ⟨drive torque⟩ of the transient (test, 20 rev/s) |

Not in the design's table but needed by W31:

* The design's place is clear: the diametric magnet's nearest surface is 52.5 − 7.5 = 45 mm from the coil's centre,
  outside the casing's face at 40 mm (the casing 8 cm along the axis, `LD_WINDING`). With its axis along a diagonal of
  the square instead of a side the flux is +0.09 % (21.2073 mWb). No seller of a diametric Ø15 × 30 mm N42 magnet was
  read (ALB's Ø15 × 30 is axial; a search found diametric N42 cylinders of other sizes only): W31 names one.
* A different bench, kept: an **axially** magnetised Ø15 × 30 **tumbling** about a diameter (`rotation_table` of a
  `Cylinder`). Its Ψ(θ) is not a cosine (third harmonic 3.7 % of the first, the steepest slope 0.856 Ψ(0)); at the
  design's centre (52.5 mm) its end would reach 37.5 mm, inside the casing's face, so it needs its centre at 66.8 mm
  (√(15² + 7.5²) = 16.8 mm swept, 10 mm clear), where 562 15 gives 331.9 / 1327.6 mV at 5 / 20 rev/s (562 13: 85.4 /
  341.7 mV) and, shorted at 20 rev/s, 134 mA (547 mA) with a mean drive torque of 0.78 mN m (0.82 mN m), its power
  equal to the mean Ri² to 2·10⁻⁴. (E-IND first took this bench for the design's and called the design 14 % high: an
  error of that first record, corrected above.)
* [error in earlier] The «15 × 2 mm» copper tube of §4.2 (the wall 6.5–8.5 mm of the design's (P)) is not an EN 1057
  size in Wieland's catalogue and a 15 × 2 tube's bore (11 mm) would not take a Ø12 magnet; the catalogue's 15 × 1.5
  (bore 12.0 mm) takes the Ø10 × 20 magnet: wall 6.0–7.5 mm, 6.5–7.8 cm/s over the bands below (the Ø12 magnet would
  have no clearance).
* With the read data (§5; B_r 1.29–1.32 T, Cu-DHP 43–49.3 MS/m, the sellers' masses): Ø12 × 12 in 15 × 1.0 falls at
  4.80–5.76 cm/s (1 m in 17.4–20.9 s); Ø10 × 20 at 10.85–13.02 cm/s in 15 × 1.0 and 6.46–7.75 cm/s in 15 × 1.5;
  µ₀σvw 3.0·10⁻³ … 7.0·10⁻³. In an EN AW-6060 tube of the same size (31–38 MS/m) Ø12 × 12 falls at 6.4–7.9 cm/s.

## 4. Published falling-magnet measurements (nothing fitted; inputs as printed)

| source | inputs (quoted) | measured | engine | the point dipole |
|---|---|---|---|---|
| Levin, da Silveira & Rizzato, Am. J. Phys. 74, 815 (2006), arXiv:physics/0603270v2 | «copper pipe (conductivity ρ = 1.75 × 10−8 Ωm) … radius a = 7.85mm, and wall thickness w = 1.9mm; three neodymium cylindrical magnets of mass 6g each, radius r = 6.35mm, and height d = 6.35mm»; the face field «393», «501», «516» mT for 1, 2, 3 magnets | 7.4 / 6.4 / 7.2 cm/s | 6.01 / 5.77 / 7.26 cm/s at the handbook's 57.1 MS/m (−19, −10, +1 %); 7.99 / 7.67 / 9.65 at Cu-DHP's 43 MS/m; the conductivity each implies: 46.4 / 51.5 / 57.6 MS/m | 8.90 / 4.38 / 3.10 |
| MacLatchy, Backman & Bogan, Am. J. Phys. 61, 1096 (1993), quoted by Partovi & Morris, Can. J. Phys. 84, 253 (2006), arXiv:physics/0406085v2 (the original not read) | «m = 0.67 A m2 , σ = 5.08 × 107 Ω−1 m−1 , R1 = 7.29 mm, R2 = 7.96 mm, L = 6.4 mm, and a = 6.3 mm», «weight of 0.060 N» | «12.7 ± 0.4 cm s−1» | 11.85 cm/s (−6.7 %); Partovi & Morris's finite magnet «11.9 ± 0.5» | 19.0 |
| Pal, Sarkar & Panchadhyayee, Phys. Educator 6, 2450008 (2024), arXiv:2605.03291v1: ball magnets (exact dipoles) | masses 0.260–1.911 g, diameters 4.03–7.81 mm, moments by torsion 0.0285–0.1821 A m², «a copper pipe of inner and outer diameter 9.56 mm and 15.86 mm»; σ 5.6754·10⁷ S/m assumed in their arXiv:2605.03293v1 | 0.347 / 0.250 / 0.152 / 0.0625 m/s | −3.6 % for every ball (the ratio constant to 10⁻³; σ = 54.7 MS/m would remove the offset) | = the engine (a sphere) |
| Pal, Sarkar & Panchadhyayee, Phys. Educ. 59, 015022 (2024), arXiv:2605.01530v1: cylinders Ø7.98 × 9.97 mm, 3.74 g | moments by torsion 0.37 («N52») and 0.28 («N35») A m², the copper pipe above and an aluminium pipe 12.03/19.40 mm, σ assumed 5.5619·10⁷ and 3.6354·10⁷ | Cu 2.76–2.87 / 4.99–5.08, Al 9.04–9.50 / 15.2–16.6 cm/s | +75 / +71 % (Cu), +42 / +44 % (Al) | within 2–5 % of the measured |

Readings, each a hypothesis:

* [neutral] Levin et al.: the engine's finite magnet reproduces their non-monotonic order (two magnets slowest),
  which the dipole does not, but with other margins: two magnets 4.0 % slower than one (measured 13.5 %), three
  25.9 % faster than two (measured 12.5 %). The conductivity each case implies is 46.4, 51.5 and 57.6 MS/m: one pipe
  would need three values spread over 24 %, so the engine does not fit the three cases with one σ. That the
  handbook's 57.1 MS/m and Cu-DHP's 43 MS/m bracket the three says little (their pipe's alloy is not named). The
  inputs' own band: B is a teslameter reading in contact with the face (K ∝ B², so 5 % in B is 10 % in σ), v = L/T. The
  n-dependence is not explained (a hypothesis: the face readings).
* [useful] MacLatchy et al. (second-hand): the engine agrees with Partovi & Morris's own finite-magnet calculation
  (11.85 against 11.9 ± 0.5 cm/s): an independent check of the eddy quadrature on a different geometry.
* [neutral] Pal et al.'s balls: for a sphere the engine is the dipole's closed form, and the authors compute their
  «g» from the same formula (their eq. 6) and find it constant over the four balls; the engine's constant ratio (0.964
  at their assumed σ, 54.7 MS/m would give 1) restates that, it is no test of the engine. Kept as a regression of the
  transcribed data.
* [neutral] Pal et al.'s cylinders: the engine is +42 to +75 % above the measured speeds, the point dipole within
  2–5 %. But their Method I obtains the moment by inverting the dipole formula on the measured speeds, so the dipole
  fits by construction; only Method II (torsion, 0.37 / 0.28 A m²: µ₀M 0.93 / 0.71 T for a «N52» / «N35», both far
  below any such grade's remanence) is independent, and it is the doubtful input. Their σ are pure metals' handbook
  values (5.5619 / 3.6354·10⁷ S/m at 30 °C); an aluminium pipe is usually an alloy (EN AW-6060: 31–38 MS/m): with σ_Al
  = 29.5 (N52) or 30.7 MS/m (N35) both pipes need the same moment factor (×1.32 / ×1.31), so the earlier «different
  corrections for Cu and Al» is no evidence of an inconsistency. Not used in the tests.
* Not read in an open version, so not used: Íñiguez et al., Eur. J. Phys. 25, 593 (2004) (a publisher's PDF on a
  course page); Donoso, Ladera & Martín, Eur. J. Phys. 30, 855 (2009); Roy, Harbola & Verma, Am. J. Phys. 75, 728
  (2007); Ireson & Twidle, Phys. Educ. 43 (2008); MacLatchy et al.'s original. Irvine et al., arXiv:1210.7796 (a magnet
  pulled by weights, no dimensions printed): not reproducible.

## 5. Data read (`core.data_alloys`: `NDFEB_N42`, `NDFEB_N42_CYLINDERS`, `CU_DHP`, `AL_6060`; DATASETS `ndfebn42`, `cu_dhp`, `al_6060`)

Quotations and sha256 prefixes are in `core.data_alloys`' comments. Licences and terms: the sellers' and makers'
pages and sheets (supermagnete, Eclipse Magnetics, ALB Materials, Deutsches Kupferinstitut, Aurubis, Wieland, Copper
Development Association, Hydro, thyssenkrupp, Aalco) carry ordinary copyright or no statement; only individual
factual values are taken, with their source, no table is copied. arXiv texts: read and cited (arXiv's licences permit
reading), numbers only.

* NdFeB N42: B_r 1.29–1.32 T (supermagnete), 1.30 min / 1.33 typ T (Eclipse), −0.11 %/K, 7.5 g/cm³; a named seller of
  the design's Ø15 × 30 mm cylinder: ALB Materials (N42, axial, ±0.1 mm, 39.761 g; supermagnete sells no Ø15 × 30
  rod, its S-10-20-N is N45). The masses are nominal (volume × 7.50 g/cm³ exactly). [neutral]
* Cu-DHP: 43 MS/m (DKI at 0.042 % P), ≥ 46 MS/m soft (Aurubis), 46 (Wieland), 85 % IACS = 49.3 (CDA); no sheet prints
  a half-hard or hard tube's value: the band 43–49.3 MS/m is an assumption (the design's estimate was 41–52) [useful].
  Plumbing tubes are Cu-DHP (DKI, Wieland); 15 × 1.0 (bore 13.0 mm) and 15 × 1.5 (bore 12.0 mm) in Wieland's catalogue.
* EN AW-6060: 32 nΩ m in T6 (Hydro), 54 % IACS in T5 (Aalco), 34–38 MS/m without a temper (thyssenkrupp): the band
  31–38 MS/m.

## 6. Open items

`STATUS.md`, row V60 (AB4-c), the items of E-IND and of its processing.
