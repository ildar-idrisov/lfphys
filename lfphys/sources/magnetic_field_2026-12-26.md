# The magnetic field's sources, forces and lines, the Earth's field: `core.em.magnetic_field`, `core.em.geomagnetic` — verification record (AB3, step E-MAG-A, 2026-12-26)

Design: `explore_AB3_2026-12-25_design.md`, S29 §4.2 and §5.0, S30 §4.2 (M1–M7). Scripts, in Docker (image `lfphys-viz`, two
cores, `LFPHYS_NO_GPU=1`): `explore_AB3_2026-12-25/emaga_design_numbers.py`, `emaga_map_refinement.py`,
`emaga_earth_numbers.py`, `emaga_timing.py`, each with its output `.txt` beside it (`--help` says which prototype or data
file it needs). Tests: `tests/test_magnetic_field.py`, `tests/test_geomagnetic.py`, additions to `tests/test_induction.py`
and `tests/test_codes.py`. Tags: [useful], [neutral], [weakens], [error in earlier]. Every number below is a computation of
this engine; agreement with a printed number is a reproduction, not a proof.

## 1. What was built

* `core.em.induction` gained B in closed form, on and off the axis, near and far, inside a magnet too: `loop_B`, `sheet_B`
  (with Bulirsch's `cel`), `segment_B` (formerly `_segment_B`, the old name kept), `Cylinder.B_rz`, `Loop.B_rz`,
  `Sphere.B_rz`, `DiametricCylinder.B_local`. 17 groups of old outputs (1.56 million numbers: potentials, fields,
  linkages, derivatives, coupled circuits) are equal to the bit before and after; twelve of them are frozen in
  `test_induction.py`. One old function calls new code, `reciprocal_linkage` (`segment_B`, whose branches beside the wire
  and far from a short segment are new): 1029 of 2.4 million components of the segment's B differ by up to 1.1·10⁻¹² of
  |B|, 2 of 120 linkages of a magnet beside a square coil by up to 8·10⁻¹⁶ [error in earlier: «no old output changed»].
* `core.em.magnetic_field`: the sources `Filament`, `Coil` (one turn, a layer, a thick winding; round, square, LD's
  «wound»; separate turns), `Magnet` with `Cylinder` (ring too), `Sphere`, `DiametricCylinder`, `Cuboid`, then `Dipole`,
  `Uniform`, `FieldMap`, `Field`, and `near` (a series for one point at a time); `force_on_current`, `force_on_coil`,
  `force_on_magnet`, `force_parallel`; `field_line`, `flux_seeds`.
* `core.em.geomagnetic`: `earth_field(lat, lon, height, year)`, `lab_vector`; the data file `data/WMM2025.COF`.

## 2. The field's digits

| what | second method | largest difference |
|---|---|---|
| a loop, a single layer | elliptic integrals and quadrature in 30–40 digits, from 10⁻⁹ R off the axis to 10⁶ R | 8·10⁻¹⁵, 4.5·10⁻¹⁴ |
| a straight segment | 40 digits | 3·10⁻¹⁶; 1.1·10⁻¹⁰ at 10⁻⁷ m off a skew wire, where the coordinates' own rounding limits it |
| a cuboid | 50 digits at 16 places: on faces, on edges' lines, 10⁻⁹ off an edge, 10⁶ sizes away | 1.2·10⁻¹³ |
| thick windings | round: loops by adaptive quadrature; square, wound: filaments | 1.2·10⁻¹⁴; 7·10⁻¹⁴, 6·10⁻¹² (the reference's own limit) |
| in the copper of a thick winding | curl B = µ₀J, ∮B·dl round a rectangle | 10⁻¹¹ |
| magnets, inside and outside | the pole faces' charges integrated, µ₀(H + M) | 2.3·10⁻¹⁴ (sphere 1.5·10⁻¹²) |
| `near` for a pair of thick coils | the exact coils | 1.4·10⁻¹⁴ |

[error in earlier] The design's prototype `emag.Block` loses µ₀M on its lower pole face itself (an arctangent's branch): a
place exactly on that face. No number of the designs uses such a place. `Cuboid` takes the corner sums at |x|, |y|, |z| and
is continuous through both faces.

[error in earlier] An error of this step's own first version, found by its test of Ampère's law: in the copper of a winding
whose ends are farther than two thicknesses one Gauss rule ran across the layer where B jumps, up to 4 % off in B_z. The
nodes are now graded towards the point wherever it lies in the copper.

[error in earlier] Another one, found by a mutant that survived and the test written against it: far from a «wound» winding
the closed forms of its sides cancel as the cube of the distance (0.5 % of B at 1 km from a coil of 1 cm; 10⁻¹⁰
within 50 sizes). Beyond 12 sizes the winding is now summed as dipoles; at the seam the two agree to 3·10⁻¹². All
the sources are compared with their dipoles at 30 m, 1 km and 100 km.

## 3. Forces

* Action and reaction, and the balance of the torques, over all pairs of a cuboid, a cylinder, a diametric cylinder, a
  sphere, a round and a wound coil and a wire: 10⁻¹¹ or better, two integrals over different bodies in different fields.
* A magnet and a coil against I dΨ/dz of `induction` (another formulation: flux linkages): 5·10⁻¹¹.
* Two equal coaxial cylinders in contact, 3 mm across, M = 0.859 MA/m, 3, 6, 9 mm long: 2.7582, 3.1144, 3.2010 N, the
  design's numbers (after Vokoun et al. 2009), and against ∫J₁² e^{−qζ}/q dq.
* `force_parallel` against Gauss's rule over B along the wire and against 40 digits of the textbook's four roots.
* An overlap of the body with a source is refused, a touch is not. How closely this looks, in shares of the bodies' size:
  a wire against anything 10⁻⁵ (against another wire exactly; both radii count), a winding against a cylinder, a sphere
  or a cuboid 10⁻⁵, two such magnets 10⁻⁵; a ring magnet against a magnet or a winding, and two windings, at some 10⁴
  places all over each. Against an independent dense sampling of the bodies, 14 400 random pairs of twelve kinds: none that the sampling
  found was missed, no false alarm; 0.3–1.6 ms a pair. 3164 overlapping pairs of cuboids against the separating-axis theorem: one missed, 1.2·10⁻⁵ deep.
* `induction.dlinkage_dz` at its default nodes is 10⁻⁵ off for a magnet in a close bore; with `scale=4` it agrees to 10⁻⁹
  [neutral: the quadrature's known limit; no old number was changed].

## 4. The designs' numbers (`emaga_design_numbers.txt`)

All agree within half a unit of the last digit printed there, except one row [neutral]:

| quantity | here | design |
|---|---|---|
| 30 turns of 80 mm, 20 A, L = 10, 20, 40 cm, mT | 5.8884, 3.5005, 1.8484 | 5.888, 3.501, 1.848 |
| N42 cylinder 15 × 30 mm at 60 mm from 562 13, 14, 15, N/A | 0.18227, 0.36575, 0.73186 | 0.1823, 0.3658, 0.7319 |
| two wires 0.30 m, 1 A, 5 mm, N | 1.180166654938379·10⁻⁵ | the same |
| 20 A, d = 4 … 20 mm, mN | 5.9205 … 1.1227 | 5.921 … 1.123 |
| the leads' share, 0.2 m down, at 5 mm | −5.239 % | −5.24 % |
| Magnadur slabs without iron: B₀ mT, ∫B dy mT·m | 16.133; two pairs 42.906, 1.5554 | 16.133; 42.91, 1.5554 |
| with the yoke, cells of 1.5 and 1.0 mm: B₀, ∫B dy | 63.200, 2.7877; 63.333, 2.7943 | 63.20, 2.7877; 63.33, 2.7943 |
| the beam tube's coils, mT/A | 0.74423 | 0.7442 |
| the current for r = 5 and 3 cm at 300 V (E-LOR's tracer), A | 1.58013, 2.62659 | 1.5801, 2.6266 |
| B = 0 beside a wire of 5 A in Moscow, mm | 60.07 | 60.1 |
| **562 14 alone, 1 A, 10 and 20 mm before the bar's end, square turns, mT** | **0.52914, 0.37840** | 0.5290, 0.3783 |

The last row: the prototype summed 10 × 35 turns at the midpoints of equal cells (0.52900, 0.37832 again here); 40 × 140
turns give 0.52913, 0.37840. The ratio the design draws from it (12.7) does not change. With LD's round corners the coil
gives 0.5268 mT.

## 5. A solved table as a source (M5; `emaga_map_refinement.txt`)

The design's estimate, 0.3 % of B₀ or better for cells of 1.5 mm in S30's gap, holds only on the wire's line and only
just: 0.30 % (linear) and 0.29 % (cubic) between grids of 1.5 and 0.75 mm. [weakens] Off that line, |ΔB|/B₀ between the two
grids, the largest and (r.m.s.):

| region | two slabs a side (bench A, gap 26 mm), linear | cubic | one slab a side (the motor, gap 38 mm), linear | cubic |
|---|---|---|---|---|
| the middle (±8, 25, 10 mm) | 1.1 % (0.31 %) | 0.7 % (0.30 %) | | |
| the whole gap (±45, ±20 mm; 0.8 mm off the faces) | 13 % (0.8 %) | 10 % (0.7 %) | 37 % (1.4 %) | 25 % (1.2 %) |
| 0.8–2 mm off the magnets' faces | 13 % (2.2 %) | 10 % (1.9 %) | 37 % (4.9 %) | 25 % (4.3 %) |
| 2–4 mm | 4.6 % (0.8 %) | 3.1 % (0.7 %) | 9.2 % (1.8 %) | 7.7 % (1.5 %) |
| 4–6 mm | 1.3 % (0.37 %) | 1.1 % (0.33 %) | 2.5 % (0.74 %) | 2.4 % (0.67 %) |
| farther than 6 mm | 1.1 % (0.19 %) | 0.6 % (0.16 %) | 1.8 % (0.27 %) | 1.2 % (0.24 %) |
| the long sides of the motor's coil (13.5 mm from its axis) | | | 1.6 % (0.51 %) | 1.2 % (0.52 %) |

The largest of a random sample depends on the sample (the review's own gave 31 % where this one gives 37 %), the r.m.s. does
not. [error in earlier] This section first called the middle region «the gap's volume».

Without the iron, where the closed form is known, the 1.5 mm grid is 0.75 % (linear) and 0.37 % (cubic) off at worst on the
line, 1.5 % and 1.2 % in the middle; on the line the error does not fall with the cell as fast as h, because the cells' growth
by 1.3 away from the parts governs it: with growth 1.1 and cells of 1 mm it is 0.17 %. ∫B dy, which the force uses, is
steadier: with the yoke 2.786–2.789 mT·m on the finest grids against the design's 2.7877 and 2.7943, so the design's force
stands to about 0.3 % [neutral].

## 6. The Earth's field

**Source.** WMM2025, NOAA National Centers for Environmental Information and British Geological Survey, released on
17 December 2024: coefficients doi:10.25921/aqfd-sd83, technical report doi:10.25923/prbc-s316. The file `WMM.COF` of
`WMM2025COF.zip` (sha256 999080a12c95122c…), unchanged, in the package as `core/em/data/WMM2025.COF`, sha256
`06791cd95faba7bdf4a709808f2715a53fe689b29c23b9886bc2196fa9b3eb13` (pinned in `test_geomagnetic.py`). Terms, read on NOAA's
page on 2026-12-26: «The WMM source code is in the public domain and not licensed or under copyright. The information and
software may be used freely by the public.» The page recalls the notice that 17 U.S.C. 403 asks of works consisting
predominantly of such material; `NOTICE` gives it all the same.

**Validity.** Dates 2025.0 to 2030.0 («Date: 2025.0 to 2030.0») and heights −1 to 850 km (the entries of NOAA's
calculator: «-1 to 850km referenced to the WGS 84 ellipsoid OR the Mean Sea Level (MSL)»): the module refuses outside. «The effects of the Earth's crust and upper mantle, ionosphere, and
magnetosphere are not represented in the WMM.» Error model at the surface, one standard deviation: X 137, Y 89, Z 141, H
133, F 138 nT, I 0.20°, D √(0.26² + (5417/H)²)° with H in nT (`SIGMA`).

**Checks.** The authors' twelve test values: X, Y, Z, H, F within 0.050 nT and I, D within 0.005°, the printed digits; the
changes of X, Y, Z over a year within 0.05 nT/a. div B = 0 and curl B = 0 in Cartesian coordinates 300 km up (10⁻⁶ of the
gradient). IGRF-14 (IAGA's coefficients, 36 places, 2025.0 and 2027.0): 23 nT at most, r.m.s. 10 nT or less in each
component. Moscow (55.75° N, 37.62° E, 150 m, 2027.0): X 16.271, Y 3.507, Z 50.452, H 16.645, F 53.126 µT, I 71.74°, D
12.16° E. Nicosia (35.17° N, 33.36° E, 2025.0): H 28.204, Z 36.813 µT, D 5.36° E.

## 7. Time (`emaga_timing.txt`; one point, 10⁴ points; two cores of the project's machine)

| source | one point, µs | 10⁴ points, ms |
|---|---|---|
| `near` of a pair of thick coils | 7 | 18 |
| the pair itself | 1060 | 80 |
| a straight wire; a filament of 100 segments | 150; 120 | 3; 310 |
| a cylinder, a cuboid | 310; 220 | 3; 5 |
| a solved table, linear, cubic | 120; 53 | 5; 6 |

`near` itself is made in 5 ms. A force between two magnets takes 40 ms, 16 lines of 0.3 m 0.4–0.5 s. The one-point cost of
the other sources is the cost of some tens of numpy calls: a caller that asks for one point at a time wants `near`, where its
region holds no conductor; everyone else asks for all points at once.

## 8. Limits

Rigid magnetisation (µ_rec = 1, no neighbour changes it), even currents in the copper, steady state. An overlap of two
bodies shallower than about 10⁻⁵ of their size can pass for a touch; one that involves a ring magnet and another extended
body, or two windings, is looked for at some 10⁴ places, so that one narrower than a hundredth of the bodies can pass. A
wire without a radius may cross a layer of current without thickness (it passes between the turns). Bodies that touch along
sharp edges can need many nodes: beyond six million the force is refused (`magnetics.no_convergence`).

## 9. What the review of 2026-12-26 changed

`reviews/archive/2026-12-26_internal_AB3-E-MAG-A/` (`REVIEW.md`, `RESPONSE.md`). No formula and no number of §2, §4 and §6 changed.
All [error in earlier]:

* Field lines that met a magnet's side at less than some 14° to it did not end there («steps» after a minute or more; at
  less than 10⁻³ rad «map»). Beside another body more than ten times smaller, and for a length asked that is far shorter than
  the magnet, a line ended at the magnet as «source» or «map», with `through` too. A line into a wire with a radius ended as
  «map»: now «wire». At a loose tolerance a helix of a small pitch counted as closed: a line now closes no farther from its
  seed than a thousandth of its length.
* `near` crashed when no current was left; it gives the uniform part, or zero.
* Overlaps that are to be refused were accepted: a wire through a plate thinner than some millimetres (31 of 40 places at
  0.1 mm), a small magnet on a layer of current or in the copper, two wires nearer than their radii, and two magnets with
  nearly parallel faces up to 1 % of their size deep (338 of 3164 overlapping pairs of cuboids), where this record said 10⁻⁴.
* `flux_seeds` gave seeds for a line that crosses a wire, where the flux has no bound: refused.
* A thick «wound» winding took gigabytes of memory for some thousand places beside its corners or in its copper (120 places
  0.3 GB, 6000 more than 4 GB): summed in smaller batches, 0.13 GB, the same bits.
* §5 called the middle of the gap «the gap's volume»; §1 said that no old output had changed.
