# Response to review AB4-E-IND: the engine step E-IND (`core.em.induction`, `theories.approx.induction_circuit`)

**Processed 2026-12-23** by step P-IND, a subagent that wrote neither the code nor the review (`../README.md`, rule 1
for responding), under the integrator's decision for each finding (the owner's delegation of 2026-12-19, `AGENTS.md`
§1). Worked in a copy of the reviewer's snapshot (the repository at d81c221 plus E-IND's files); the integrator
merges it. The review's text, scripts and outputs are kept as delivered; its `scripts/mutants.py` ran unchanged on a
copy of the processed tree.

**Decisions: all 15 findings accepted; E1, S1–S6 and N1–N8 fixed; one part of the integrator's instruction for E1
corrected** (below): the diametric magnet's end faces do carry a surface current (K = M × n̂ with M tangential to the
faces is not zero there); built with it, and checked that leaving it out halves the flux. Corrections tagged
[error in earlier]: E1 (E-IND's «−14 %» for the design's generator: the design is 8.5 % high, for another reason),
S3 and S4 (two readings of the published falls re-tagged [neutral]). Status per item as `AGENTS.md` §3.11.

## Environment and checks

Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`), `--cpus 2 --memory 4g --cpuset-cpus 4-7` (the small class: the gates
only), containers `lf-ab4-pind-*`, at most two at a time; mutants on separate copies of the tree. The processing's
scripts and outputs are kept with its notes, outside the repository (`P-IND/scripts/`, `P-IND/out/`):

| script | output | what |
|---|---|---|
| `diam_verify.py` | `diam_verify.txt` | E1: the diametric magnet by its current sheet, by surface charges σ_m = M·n̂ (written there), by the reciprocity; its far field; the side's currents alone; the design's (G) at 5 / 10 / 20 rev/s |
| `ring_explore.py` | `ring_explore.txt` | S5: Lenz's rings, the first checks and timings |
| `levin_pal.py` | `levin_pal.txt` | S3, S4: Levin et al.'s implied conductivities and margins; Pal et al.'s cylinders' moment factors |
| the review's `scripts/mutants.py`, unchanged | `mutants_review_rerun.txt` | the review's 34 mutants on the processed code |
| `mutants_pind.py --set author` | `mutants_author.txt` | E-IND's 26 mutants (three patterns adapted to the processed text) |
| `mutants_pind.py --set processing` | `mutants_processing.txt` | the processing's own mutants of what it added |
| pytest | `tests_*.txt`, `full_suite.log` | the step's tests, the shared tests, the whole engine suite |

Results in brief: the step's tests **60 passed** in about 2 min (`tests_induction.txt`; 36 before); the review's mutants **34 of 34 killed** (24 before); E-IND's 26 on the processed code **26 of 26**; the processing's own **29 of 30**, the survivor equivalent; the shared tests (`test_i18n_engine`, `test_codes`, `test_layers`, `test_boundary`, `test_licences`, `test_data_electric`, `test_resistance_wire`, `test_circuit_parts`) **657 passed**; the whole engine suite **4226 passed, 23 skipped, 4 warnings (none from the new modules) in 45 min 10 s** on 2 CPUs, 4 GB (`out/full_suite.log`; E-IND's: 4202 passed, the 24 more are the processing's tests).

## Error

### E1 — the generator's (b2) corrected a device the design does not describe — **fixed** [error in earlier]

**Verified first.** The design's (G) row reads «*estimate*, the diametric magnet as the axial one turned», its
prototype says «the diametric magnet taken as the axial one turned: an equivalence stated, not exact» and places the
magnet's centre at the winding's face + the gap + the magnet's **radius** (52.5 mm): a diametrically magnetised
Ø15 × 30 spinning about its own axis, normal to the coil's axis. E-IND modelled an axially magnetised magnet tumbling
about a diameter; for that bench its numbers are right (the review's M1 to 3·10⁻¹¹), for the design's they are not.

**Change** (`core.em.induction`):
- `DiametricCylinder(radius, length, Br)`: the bound current K = M × n̂ on the whole surface. With M along the magnet's
  own x and n̂ = (cos φ, sin φ, 0) on the side, K = M sin φ ẑ there; on the end faces n̂ = ±ẑ and K = M x̂ × (±ẑ) =
  ∓M ŷ. **The integrator's text said «nothing on the end faces»; that is not so for this magnet** (M is tangential to
  the faces, so M × n̂ ≠ 0; the faces carry the side's axial current across, without them the distribution has a
  non-zero divergence at the rims and is no magnetostatic source). Computed: the side's currents alone give
  10.680 mWb at the design's place against 21.188 mWb for the closed sheet (−49.6 %, `diam_verify.txt`); the charge
  model and the reciprocity agree with the closed sheet. Grouped by x = a cos φ, the side's two lines at ±a sin φ and the
  faces' strips at that x form one plane rectangle (current M a sin φ dφ, moment along x, the moments adding to M·πa²h);
  the A of its four straight sides in closed form (`_segment_A`), Gauss–Legendre panels in φ by the nearest field
  point's distance (refused on or inside the magnet and closer than πa/800). Posed by its magnetisation (`axis`) and its
  geometric axis (`body_axis`, refused when missing or not normal) in `vector_potential`, `flux_linkage` and
  `reciprocal_linkage` (generalised: the volume about `body_axis`, M·B_c along `axis`). Functions that need an
  axisymmetric source (`dlinkage_dz`, `axial_table`, `wall_drag`, `bar_ring_flux`) refuse it.
- `rotation_table(…, about=(0, 1, 0))`: the line of rotation is a parameter (N6); a `Cylinder` tumbles about it, a
  `DiametricCylinder` spins about it as its own axis (the docstring names both benches).

**Verification** (`test_diametric_magnet_three_methods_and_the_design_place`, `…_far_field_is_its_dipole`,
`test_spinning_diametric_magnet_is_an_exact_cosine`, `test_diametric_magnet_refusals`): at 52.5 mm before 562 15,
its axis along a side, the sheet = the surface charges σ_m = M·n̂ (the H flux by the square turns' solid angles,
written in the test, not the review's code) to 10⁻⁸ and = the reciprocity to 10⁻⁹: **21.18848 mWb** (the review's M1:
21.1885); about a diagonal +0.0886 % (21.20727; M1 21.2073); displaced and tilted poses against the reciprocity to
10⁻⁸; M normal to the coil's axis links < 10⁻¹² of it; far away the point dipole's (3·10⁻⁴ at 1 m, not 3·10⁻³ at
0.1 m); the spinning magnet's Ψ(θ) = Ψ(0) cos θ to 10⁻¹⁰; `diam_verify.txt`: sheet, charges and reciprocity agree to
10⁻¹¹, doubled orders change Ψ by 10⁻¹¹.

**The design's (G), recomputed** (record §3; 562 15 / 562 13, B_r 1.30 T, the design's place, LD's printed R and
L_air): EMF amplitude **665.66 / 1331.31 / 2662.62 mV** at 5 / 10 / 20 rev/s for 562 15 (design 727.60 / — /
2910.42: **−8.5 %**), **168.85 / 337.71 / 675.42 mV** for 562 13 (design 183.71 / — / 734.85: **−8.1 %**); into a short
69.58 / 136.33 / 253.05 mA and 279.58 / 548.48 / 1022.39 mA (design 76.05 / 276.60 and 304.18 / 1112.36); into 10 Ω
34.08 / 67.82 / 133.01 and 15.93 / 31.86 / 63.70 mA; the motor's mean torque into a short 0.732 / 1.405 / 2.420 and
0.746 / 1.436 / 2.495 mN m. The design's cosine is exact; its equivalence (the axial magnet's flux at the same centre,
23.1558 / 5.8467 mWb) is 9.3 / 8.8 % high in flux (ratio 0.9150 / 0.9193); its place is clear of the casing (the magnet's
nearest surface at 45 mm, the casing's face at 40 mm). The 20 rev/s short is also the circuit's own transient (S2).

**Texts:** the record §3 (rows of the generator replaced, the tumbling magnet kept as a separate, labelled bench, with
E-IND's numbers, and the note that E-IND first took it for the design's), (b2) (now `STATUS.md` V60 (s)) and the design note in P-IND's
final.md. **Open for W31:** no seller of a diametric Ø15 × 30 N42 was read (ALB's is axial; a search found diametric N42
cylinders only in other sizes): W31 names one, or uses a sold size and recomputes.

## Should-fix

### S1 — the core's untested paths — **fixed**

Tests added: `test_s_pole_first_table_is_the_negative_and_its_slope_the_differences` (an S-first table = −the N-first
one in Ψ and Ψ' to 10⁻¹²; Ψ' = central differences of `flux_linkage` with the axis −z to 10⁻⁶; its sign);
`test_axial_table_reported_errors_are_measured` (a 10 mm grid's «interpolation_psi» equals an independent midpoint
comparison, falls 10–24 × on halving the grid (measured ≈ 16: h⁴); «quadrature_psi» of a coarse winding equals
|Ψ(doubled orders) − Ψ| and is not zero); `test_rotation_table_reported_errors_and_the_nyquist_term` (the same for
Ψ(θ) at n = 6); `test_thin_wall_closed_form_at_two_radii` (5 and 9 mm against the thick-wall form's limit, and a
sphere's quadrature at 9 mm); `test_loop_radial_field_near_the_axis` (r = 2·10⁻¹⁰, 2·10⁻⁹ R on the leading-term
branch and 2·10⁻⁶ on the elliptic one, against −∂A_φ/∂z of `loop_A`). The review's survivors 9, 13, 14, 20, 23 are
killed (`mutants_review_rerun.txt`: by the five tests named).

### S2 — the circuit element's untested paths — **fixed**

Tests added: `test_circuit_element_with_a_wall_drag_against_move` (K constant and K(s): the element against `move`,
10⁻⁶ in v, 10⁻⁵ in i, the circuit's ledger 10⁻⁶ with the wall's heat; slower than without);
`test_circuit_element_moving_start` (v0 = −0.8 m/s: the DC start's i(0) = −Ψ'(s0)v0/R, then against `move` started with
it); `test_circuit_element_leaves_its_table` (a ±60 mm table, leaving at the lower and at the upper end: the event at the
end, then the current e^{−Rt/L} to 10⁻⁴ and the body under gravity alone to 10⁻⁶ m/s);
`test_generator_spinning_diametric_magnet_into_a_short` (E1's device at 20 rev/s prescribed: the current against
DOP853 to 10⁻⁵, the steady amplitude Ψ(0)ω/|R + jωL| = 253.05 mA to 10⁻³, ⟨drive torque · ω⟩ = ⟨Ri²⟩ over the last
four periods to 10⁻⁴, the torque 2.42 mN m). The review's survivors 25, 27, 29, 30 are killed (`mutants_review_rerun.txt`).

### S3 — Levin et al.'s bracketing test — **fixed** [error in earlier]

**Verified** (`levin_pal.txt`): the conductivity each measurement implies, n m g/((K/σ) v_exp), is **46.43, 51.51 and
57.65 MS/m** (the review's M2: 46.4, 51.5, 57.6). The test `test_published_fall_levin_2006` is replaced by
`test_published_fall_levin_2006_implied_conductivity` (each implied σ to 1 %: a ±15 % error of K fails it), and the
order test now pins its margins: two magnets 4.0 % slower than one in the engine (measured 13.5 %; the review's 2.6 %
was with one common B_r), three 25.9 % faster than two (measured 12.5 %). The record's reading is [neutral] and
prints the implied σ, their 24 % spread and the inputs' band (B a contact reading of the face, K ∝ B²; v = L/T);
E-IND's [useful] «between the two conductivities within 1 %» is withdrawn ([error in earlier] of E-IND's reading).

### S4 — Pal et al.'s readings — **fixed** [error in earlier]

The balls' test stays as a regression of the transcribed data, its docstring saying why it tests nothing of the engine
(their «g» is the dipole formula, the engine's sphere is that formula); the reading is [neutral]. The cylinders'
reading is restated (record §4): the dipole's fit is their Method I's construction; the torsion moments (µ₀M 0.93 /
0.71 T) are the doubtful input; the pipes' σ are pure-metal handbook values. Computed (`levin_pal.txt`): with σ_Al
29.46 (N52) or 30.66 MS/m (N35) both pipes need the same moment factor (Cu 1.322 / 1.306), so E-IND's «different
corrections for Cu and Al (×1.32 and ×1.19)» is no evidence of an inconsistency ([error in earlier] of E-IND's reading);
re-tagged from [weakens] to [neutral].

### S5 — Lenz's rings were not buildable — **fixed**

**Change** (`core.em.induction`, under the integrator's decision: the ring the moving body, the magnet moved by a
hand): `bar_ring_pose` (the ring's centre ℓ(cos α, sin α, 0) and normal (−sin α, cos α, 0) on a bar pivoted about the
vertical through the origin), `bar_ring_flux` (the magnet's pose in the ring's frame, then `flux_linkage`: the tilted
pose exact, no small-angle approximation), `bar_ring_table`/`BarRingTable` (Φ(α, y) on a grid, a bicubic spline whose
derivatives give the torque iΦ_α, the magnet's force iΦ_y and the EMF, so the interpolated system conserves energy;
errors measured at midpoints: Φ against direct values, Φ_α and Φ_y against central differences, the quadrature at
doubled orders), `move_ring_on_bar` (I ω̇ = iΦ_α − cω, L di/dt + Ri = −Φ_α ω − Φ_y v, DOP853; a cut ring R = ∞, no
current; the lab-frame ledger ½Iω² + ½Li² + ∫Ri² + ∫cω² = the hand's work ∫(−iΦ_y)v dt; it stops where α or y leaves
the table). The pivot's friction is viscous (stated; Coulomb friction is E-RIG's `core.mechanics.rigid`).

**Verification:** the coaxial pose = `flux_linkage` to 10⁻¹³; ∂Φ/∂α = −ℓ ∂Φ/∂y at α = 0 (exact: the bar moves the ring
along its axis by ℓα and tilts it only to second order) within the table's measured errors; a small ring (0.5 mm) in a
dipole's field, tilted and displaced, = πb² B·n̂ of the closed-form field, and its α and y derivatives (within
10 (b/d)²; measured 2–4·10⁻⁴); a heavy bar's angular momentum = (ℓ/R) ∫ Φ_y² dy from an independent axial table
(2·10⁻⁴; the exploration's finer grid 2·10⁻⁵); the cut ring stays (exactly zero); the ledger to 10⁻⁹ of its largest
term (measured 10⁻¹⁵) with R, L and a damped pivot, and with L = 0 (the current following at once, the bar's own
motional EMF included), for either pole and both directions; the approaching magnet pushes
the ring away, the withdrawn one pulls it after; the reported errors are measured (equal to independent midpoint
comparisons; the quadrature's not zero for a coarse rule). Cost: a pose 0.3 ms for a filament ring, ~80 ms for a ring
with a 6 × 12 section rule (a 25 × 121 table with its checks: 244 s); a run 0.1–0.3 s.

### S6 — «all orders doubled» did not reach the magnet — **fixed**

`scale` now also multiplies the magnet's panels: `Cylinder.A_phi(r, z, scale)`, `DiametricCylinder.A_local(p, scale)`
(`Loop`, `Sphere` accept it: exact), passed by `flux_linkage` (both branches) and `vector_potential`; the docstrings
say «the winding's and the magnet's». Bit-identical at scale 1 (the step's earlier tests unchanged and passing).
`test_doubled_orders_reach_the_magnets_quadrature` checks that the source is asked at scale 2 in both branches and that
the panels double. The tables' reported quadrature errors did not move beyond 10⁻¹¹ (the sheet's own error is that
small, as the review's M1 showed).

## Nits

- **N1** — fixed: record §6 names `STATUS.md` V60.
- **N2** — fixed: «N s/m per S/m».
- **N3** — fixed: the three codes in FROZEN in alphabetical place (after `imaging.window`).
- **N4** — fixed: closer than h/800 (a cylinder) or πa/800 (a diametric magnet) to the sheet the panels' rule would
  exceed 400 panels: refused with `induction.inside_source` (its description in `codes.py` now says «or closer to it
  than the quadrature resolves»); tested.
- **N5** — fixed: `dipole_wall_drag` checks m, σ, r_in, r_out > r_in, w > 0; `magnetic_reynolds` σ, w > 0 and a finite
  v; tested.
- **N6** — fixed: `rotation_table(…, about=…)`; a diagonal tested for the diametric magnet (+0.0886 %).
- **N7** — fixed: the three DATASETS' «checked» say «transcribed and searched in the downloaded pages/sheets in step
  E-IND; the test checks the masses against the nominal volumes / the derived values' consistency».
- **N8** — fixed by a test and the docstring (not refused): a magnet centred on its line of rotation has no even
  harmonics; for n ≡ 2 (mod 4) the Nyquist harmonic n/2 is odd and is kept, split between ±n/2;
  `test_rotation_table_reported_errors_and_the_nyquist_term` at n = 6 and 10 checks that it is not zero and that the
  interpolant passes through every node. The review's survivor 11 is killed (`mutants_review_rerun.txt`).

## Mutants

| set | killed | notes |
|---|---|---|
| the review's 34 (`scripts/mutants.py`, unchanged) | **34 of 34** | its 10 survivors (9, 11, 13, 14, 20, 23, 25, 27, 29, 30) now killed by the tests of S1, S2, N8; its equivalent-in-practice 11 too (n ≡ 2 (mod 4)) |
| E-IND's 26 (`mutants_pind.py --set author`; the thick-wall form's, the rotation angle's and Rm's patterns adapted to the processed text) | **26 of 26** | |
| the processing's 30 (`mutants_pind.py --set processing`) | **29 of 30** | first run 27 of 30: P05 (the diametric magnet's panels 20 × longer: harmless 10 mm from the coil) and P19 (the bar's own motional EMF dropped for L = 0: negligible on the heavy bar) survived; killed after `test_diametric_magnet_panels_converge_near_its_surface` and the L = 0 case of `test_lenz_rings_ledger_and_the_signs` were added (`mutants_processing_rerun.txt`). P08 (the rotation's sense reversed) survives and is **equivalent**: every winding of the API (circle, square, wound) is symmetric under the mirror through the coil's axis and the line of rotation, and the magnets are centred on the coil's axis, so Ψ(−θ) = Ψ(θ) and the table is the same. P25 (a bilinear ring table) is killed by an error (the spline's derivative of order 1 refused), not by an assertion |

All non-equivalent mutants are killed: **89 of 90**, 89 of 89 non-equivalent.

## Files changed by the processing

`lfphys/lfphys/core/em/induction.py`, `lfphys/tests/test_induction.py`, `lfphys/sources/induction_2026-12-23.md`,
`lfphys/lfphys/codes.py` (the description of `induction.inside_source`), `lfphys/tests/test_codes.py` (FROZEN order),
`lfphys/lfphys/core/data_alloys.py` (the three «checked»), `lfphys/lfphys/locales/ru.json` (4 of E-IND's entries
superseded, 19 added); this `RESPONSE.md`. `theories/approx/induction_circuit.py` is unchanged.
