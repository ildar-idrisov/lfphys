# Internal review: AB3 engine step E-MAG-A (`core.em.magnetic_field`, `core.em.geomagnetic`, B in closed form in `core.em.induction`), 2026-12-26

**Status: awaiting processing.** Reviewer: an independent internal session (subagent), not the builder. Per
`reviews/README.md` the reviewer does not process, respond to or archive this review.

**Scope.** Only the difference between `ab3/base` and `ab3/emaga/snap`, as described in `ab3/emaga/final.md`. New:
`core/em/magnetic_field.py`, `core/em/geomagnetic.py`, `core/em/data/WMM2025.COF`, two test files,
`sources/magnetic_field_2026-12-26.md`, `sources/explore_AB3_2026-12-25/emaga_*`. Changed: `core/em/induction.py`,
`codes.py`, `ru.json` (82 added, none changed), `pyproject.toml`, `NOTICE`, `test_induction.py`, `test_codes.py`.
Hashes: `ab3/emaga/review/out/reviewed_files.sha256`. The snapshot's files are the same before and after the review.

**Method.** The reviewer's own formulas (`ab3/emaga/review/scripts/`, outputs in `../out/`): sheets by Carlson's R_F, R_J,
R_D; wires and arcs by Biot–Savart quadrature; cuboids by plain corner sums and by rectangular turns; diametric cylinders
by their side charges; forces by Maxwell's stress over a sphere round the body; field lines by scipy's DOP853 and the flux
function; WMM2025 by scipy's Legendre functions and differences of the potential in Cartesian axes. NOAA's files were
downloaded again. 62 mutants, none from the builder's list, on copies. Docker, image `lfphys-viz`, 2 CPUs, 3–4 GB,
containers `lf-ab3-r-emaga-*`.

Counts: **error 2, should-fix 4, nit 6.** Mutants: **29 of 62 killed.**

## Findings

### E1 (error): `field_line` stalls where a line meets a magnet's side at a small angle, and the call then takes a minute or more
`magnetic_field.py`, `_trace_lines`, the `hop` step and the check `at` after it (l. 1870 and below).
Without `through`, a line that reaches a surface at less than about 14° to it never ends. The hop goes 10⁻⁸ of a size below the
surface, `entered` rejects it and leaves `h` as it was; the closing check looks 4·10⁻⁸ ahead *along the line*, which at a
small angle is still outside. The same step is repeated until `max_steps`.
Evidence (`t5c_graze.py`, `t5b_stall.py`): cylinder Ø20 × 30 mm, seed (10.1565, 0, 1.51991) mm: upstream end «steps»
instead of «magnet», the place itself right (0.1 nm off the side), 10.0° to the surface; 3.1 s for 1000 steps, so about 60 s for the
default 20 000. Seeds 0.05–0.2 mm off the side: 9–13 of 99 lines stall on that cylinder, 16–21 of 99 on the 15 × 5 × 60 mm
bar. With seeds at random round the bodies: 1 line of 90 (cylinder), 1 of 60 (ring, in its bore; that call took 100 s, the others 0.1–1 s).
Fix, tried on a copy: after `entered = ok & inside(y)` add
`for i_ in i[entered & hop]: ends[i_], live[i_] = "magnet", False`. Then 0 stalled lines in all these cases, 0.3 s a picture,
125 of 125 tests pass. A test with seeds near the middle of a side belongs with it.

### E2 (error): `near` crashes at zero current
`magnetic_field.py`, end of `near` (`big = np.nonzero(…)`; `a[:big[-1] + 1]`).
`near(Coil(w, 0.0), …)`, `near(0 * coil, …)`, a pair at I = 0 with the Earth's field, and two opposed equal coils all give
`IndexError: index -1 is out of bounds`, without a code (`t1_edges.py`). final.md §8 offers S30 exactly this call («or put
the Earth's field into the `near` call»), and no current is an ordinary setting. `0 * near(…)` works.
Fix: no coefficient above the threshold → coefficients `[0.0]`; a test with I = 0 and the Earth's field.

### S1 (should-fix): overlaps that the module promises to refuse are accepted, with a finite force and a tiny `error`
`_clear`, `_meet`, `_outline`. The docstrings say «a body that overlaps a source is refused».
(a) `force_on_current` looks for magnets only at its quadrature nodes. A 2 m wire straight through a 50 × 50 mm magnet plate, 40
places: accepted 31 times at 0.1 mm thickness, 20 at 0.3 mm, 3 at 1 mm, 0 from 2 mm on. `force_on_magnet` refuses all of them, so the two
sides of Newton's third law disagree (`t7_maps.py`).
(b) `force_on_magnet` against a coil looks only at 60 × 12 (× 12) nodes of the winding. A magnet centred *on* the current
sheet of a coil Ø80 × 200 mm is not seen in 257, 216, 172 of 300 places for magnets of 3 × 3, 5 × 5, 8 × 8 mm; wholly inside the
copper of 562 14: 151 and 54 of 300 for 3 × 3 and 5 × 5 mm (`t9_meet.py`). final.md (m3) mentions the nodes, for thick windings only; the docstrings do not.
Fix: (a) intersect each segment with the body exactly (or give `_clear` the dense samples of `_meet`); (b) test the magnet's
outline against `_to_section` (a point in the copper; for a sheet, points on both sides of it within its length).

### S2 (should-fix): `flux_seeds` returns meaningless seeds when its line crosses a wire
`flux_seeds`, the loop `for _ in range(12)`: it ends without asking whether the panels have settled.
A wire of 5 A, the line from −31 to +50 mm through it, 9 seeds: −31, −0.34, −0.0037, −4·10⁻⁵, −2.5·10⁻⁷, 2.8·10⁻⁵, 0.0059, 0.54, 50 mm
and a «step» of 4.5·10⁻⁶ T·m. The flux there is infinite; the result is an artefact of the panel depth. The symmetric line (±50 mm)
is refused, only because a node falls on the wire. Fix: refuse when `bad` is still true after the last round.

### S3 (should-fix): M5's verdict is stated for «the gap's volume» but was measured in its middle
final.md §3 and the text for STATUS (m1): «in the gap's volume 1.1 % at most, r.m.s. 0.31 %», without a region; the record
(`sources/magnetic_field_2026-12-26.md` §5) names it in brackets, (±8, 25, 10 mm), and calls it the gap's volume too.
The sample is |x| ≤ 8 mm of a gap of ±13 mm. The builder's own `emaga_design_numbers.txt`, over ±12.5 × 45 × 20 mm, prints 10.9 % and
0.58 %. Recomputed (1.5 against 0.75 mm, `t10_m5.py`): the whole gap of bench A 13 % and 0.79 %; by distance from the magnets' planes 13 % (0.8–2 mm), 4.6 % (2–4),
1.3 % (4–6), 1.1 % (beyond 6 mm). For the motor (one slab a side, gap 38 mm) 31 % and 1.4 %; on its coil's sides, r 13.5 mm,
1.6 % at most, r.m.s. 0.51 %: also above the 0.3 % asked. No number of the module is wrong. Fix: name the region, add the motor's numbers.

### S4 (should-fix): the tests let half of the reviewer's mutants live; several guard documented behaviour
Checked by other means, the code itself is right in these places. Worth a test each: `side` of a square `Coil` and of a `Cuboid` ignored (8, 9: every test
uses the default direction or the magnet's own patches); `scale` lost in a stored map (18; «stored sources to the bit»); `near` with a reversed coil that has a shifted winding or uneven
turns (26, 28); the default point of the torque of a coil and of a wire (33, 34); a ring's bore side not refused (51); a rod's overlap along its axis (37); a dipole or an off-centre wire in a
magnet (39, 41); `Load.error` (32); a false closure of a line (47); `max_turn` and the default `max_step` (44, 45); `flux_seeds`' refinement and its skew-line refusal (48, 49);
the box's far side in `from_solution` (21); accuracy of `near` at 0.7 and of thick windings between 0.2 and 2 thicknesses (11, 24, 25); `SIGMA`, the height limit of 850 km (57–59). The other survivors only cost digits or are
hard to reach. Full list: `ab3/emaga/review/out/mut_a.txt`, `mut_b.txt`.

### Nits
- **N1** `force_on_current` ignores the path's own `radius`: two wires of radius 2 mm, axes 3 mm apart, are accepted (`force_parallel` refuses them).
- **N2** A line that runs into a wire of finite radius ends as «map», documented as «the edge of a table». Give it a word of its own.
- **N3** `FieldMap.from_solution`: the docstring says «(one more on each side)»; no cell is added, and the box's own corner is then outside the map (lo 2, hi 7, centres at n + ½: 2.5 … 6.5).
- **N4** «No old function calls them, no old output changed … equal to the bit»: `reciprocal_linkage` calls `segment_B`. `_segment_B` differs in 1029 of 2.4 million
  components (by up to 1.3·10⁻¹² of |B|), `reciprocal_linkage` in 2 of 120 values (8·10⁻¹⁶), for a magnet near a square coil. Harmless (only tests call it); the sentence should say so.
- **N5** «Everything in the two new modules refuses with a code»: `source({"kind": "coil"})` gives KeyError, an unknown or missing field TypeError, `lab_vector` of junk TypeError
  (20 kinds in the builder's own `fuzz.txt`). `0 * Magnet(Cylinder)` is refused although `0 * Coil` and `0 * Magnet(Cuboid)` work. `force_parallel` takes a negative `diameter`.
- **N6** A line counts as closed within 1000 `tol` of its seed, which the docstring does not say: with `tol` = 10⁻⁵ m a helix of 2 mm pitch comes back «closed» after one turn (right at 10⁻⁶ and below).

## What was confirmed

| item | check | result |
|---|---|---|
| thick windings, near, far and in the copper | own quadratures, random shapes | round 1.0·10⁻¹², square 6.5·10⁻¹³, wound 6·10⁻¹⁶ at the worst place once the reviewer's reference had settled; curl B = µ₀J in the wound copper to the differences' error (3·10⁻⁵) |
| magnets in and out | side charges, rectangular turns, corner sums | diametric 7·10⁻¹⁴, cuboid 2·10⁻¹³ (turned by `side`: 2·10⁻¹²), sphere 8·10⁻¹⁶, cylinder and ring 1.8·10⁻⁹ (the reviewer's formula loses digits near the axis) |
| `near` | 60 random coaxial sets on slanted axes, out to 0.6999 of the distance | 5.5·10⁻¹³; 7.1 µs a point |
| `FieldMap` | harmonic polynomials, all 8 parities, both starts, posed, through JSON | 7·10⁻¹⁵, stored copy equal to the bit |
| forces and torques on ten kinds of body, posed at random | Maxwell's stress | F 6·10⁻¹⁵ … 1·10⁻¹¹, T 2·10⁻¹⁴ … 4·10⁻¹¹ |
| `force_parallel` | own Gauss rule, four shapes | 10⁻¹⁴ |
| overlap of magnets | 1500 cuboid pairs against the separating-axis theorem, 400 cylinder pairs by sampling | 1 of 407 missed (3.7 µm deep, as stated in (m3)), 0 of 171; no false alarm; 60 touching pairs accepted |
| field lines | DOP853; rA_φ along 30 lines | end points within 5·10⁻⁹ m after 0.25 m; 1.6·10⁻⁷, through the magnet 3·10⁻⁶ |
| seeds round an axis | own flux | equal to 4·10⁻¹⁵ |
| WMM2025 | own synthesis at 60 places; the 100 test values of NOAA's December 2024 zip | 10⁻⁷ nT; within 7·10⁻⁴ nT and the printed 0.005° |
| the data file | downloaded again | zip sha256 999080a1… and `WMM.COF` equal to the shipped file |
| [error in earlier] 562 14, 10 and 20 mm before the bar's end | own integral over the square turns | 0.52914, 0.37840 mT: the correction is right |
| old behaviour | own outputs of base and snapshot | equal to the bit but for N4 |
| memory and time of LD's wound coil over a picture | 14 641 points | 7.6 s, 0.23 GB; 8 lines 6 s |
| tests | run again | 668 + 63 passed |

**Not checked:** the whole engine suite, the worlds' checkpoints, IGRF-14, the 86 repeated design numbers but for the row above, the ru texts beyond their presence.

## Does the API serve S29 and S30?
Yes, after E1 and E2. S30: M1–M4, M6, M7 and `force_parallel` are met with room to spare; M5's accuracy is the solver grid's matter (S3). S29: sources, forces, seeds and lines are
there, `singular="nan"` suits its pictures. E1 touches S29's lines beside a bar or in a ring, E2 S30's beam tube without a current.
