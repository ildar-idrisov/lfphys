# Internal review: AB3 engine step E-MAG-C (`theories.models.permanent_magnet`, `magnetic_needle`, `iron_filings`), 2026-12-26

**Status: awaiting processing.** Reviewer: an independent internal session (subagent), not the builder. Per
`reviews/README.md` the reviewer does not process, respond to or archive this review.

**Scope.** Only the difference between `ab3/emagc/base` and `ab3/emagc/snap`, as described in `ab3/emagc/final.md`: three new
modules, three new test files, the record `sources/permanent_magnet_2026-12-26.md`, `sources/explore_AB3_2026-12-25/emagc_*`; `codes.py`,
`ru.json`, `test_codes.py` changed. Hashes: `ab3/emagc/review/out/reviewed_files.sha256`; the files are the same after the review.

**Method.** The reviewer's own code (`ab3/emagc/review/scripts/`, outputs in `../out/`): charged rectangles by the solid angle of two
triangles and edge logarithms, an own bar with cells of its own grading and an own solver, forces by Maxwell's stress over the middle
plane and by Gauss's rule on own charges; the needle's torque by midpoints, its swing by RK4, its equilibria and bands on a dense grid;
the filings by velocity Verlet and the balance of torques, `drag` by (M·∇)B. 78 mutants, none from the builder's list. The runs that need
E-MAG-B's curves used a copy of `ab3/emagc/joined`. Docker, image `lfphys-viz`, 2 CPUs, 3–4 GB, containers `lf-ab3-r-emagc-*`.

Counts: **error 2, should-fix 3, nit 5.** Mutants: **48 of 78 killed**, 4 of the 30 that live change nothing that matters.

## Findings

### E1 (error): `pull` is wrong by newtons for bars side by side
`permanent_magnet.py`, `_sheets_on_sheets`, the last loop: `np.where(np.isfinite(f[k]), f[k], 0.0)  # 0 × ∞ is 0 here`.
Where an edge of one bar lies in the line of an edge of the other (v = w = 0 or u = w = 0), one product is 0 × ∞ and the *whole* term
of that pair of corners is set to 0, with it ½ru, which is not 0. This happens whenever two bars lie level beside each other: two of
the five arrangements of S29's “Magnets” (side by side alike and opposite), whose read-out is the force.
Evidence (`r3_pull_side.py`), school's bars, force between them in N; `load` agrees with the reviewer's own charges and with `pull` itself once
the bar is moved by 0.1 µm:

| | gap 1 mm | 10 mm | 100 mm |
|---|---|---|---|
| AlNiCo alike, 15 mm edges in line: `pull` / right | 17.77 / 4.75 | 15.46 / 1.97 | 14.15 / 0.025 |
| AlNiCo opposite: `pull` / right | −21.63 / −7.37 | −16.62 / −2.27 | −14.22 / −0.025 |
| ferrite alike: `pull` / right | 8.59 / 1.06 | 7.80 / 0.27 | 7.54 / 0.003 |
| ferrite, flat on flat, alike: `pull` / right | 3.44 / 2.23 | 1.71 / 0.50 | 1.21 / 0.004 |

The error hardly depends on the distance. Also wrong: bars that touch pole to pole and are shifted along one edge (ferrite, 3 mm in y:
−2.24 instead of −0.89 N across; `r13_more.py`). Newton's third law holds all the same, so that check does not see it. Pole to pole along one
line, and any shift in both directions, are right: every number printed in final.md and the record is of that kind. No test and no script
of the step takes the force of a pair side by side.
Fix, tried on a copy (`out/tried_fix.diff`): `lu = np.where(v² + w² > 0, np.log(r + u) − ½ log(v² + w²), 0.0)`, `lv` likewise with u² + w². Then all
these cases agree with `load`, 59 of 59 tests pass. Tests: a pair side by side at several gaps against `load`, and against −dE/dg.

### E2 (error): B of a bar that is wider than long is wrong by per cents to a factor of 4 near it
`permanent_magnet.py`, `_H_own`: `far = gap > 0.8 * self.size[2]`; `_far_charges(n=(6, 8, 16))`.
The far sum begins at 0.8 of the *length along the magnetisation*, however wide the bar is. Evidence (`r5_far.py`, rigid bars, µ_rec 1, against
`core.em.magnetic_field.Cuboid`, 6000 places):

| size, mm (magnetised along the last) | largest error of B | where |
|---|---|---|
| 6 × 15 × 60, the school's bar; its half; its quarter; its eighth | 2·10⁻⁹; 2·10⁻⁸; 1.5·10⁻⁶; 7·10⁻⁵ | 49, 25, 13, 6 mm from it |
| 6 × 60 × 15 | 0.2 % | 13 mm |
| 19 × 50 × 10, a slab through its thickness | 1.9 %; 1.6 % at 10 mm before the pole's middle | 9 mm |
| 20 × 20 × 3 | 18 % | 3 mm |
| 40 × 40 × 2 | 320 %; 7 % at 10 mm before the middle | 2 mm |

In random states of random bars 57 % 6 mm from a 57 × 8 × 6 mm bar (`r2_states.py`). Nothing warns: `BarMagnet` takes any size, the passport names no
limit; slabs magnetised through their thickness are what most ferrite magnets are. `equilibrate` among its own bars and `pull`
between parallel ones do not use this sum; `B`, field lines, needles, filings, `load` and a bar given as `H_ext` do. S29's own pieces down to a quarter are safe.
Fix, tried: `0.8 * np.max(self.size)`, `n = max(6, ⌈16 √(size/largest size)⌉)` a direction, and `mf._unit(8)` for `_unit(5)` (five nodes a cell do not
integrate the higher polynomials when cells are few): at most 5·10⁻⁹ for the eight shapes, 9·10⁻⁹ in the random states. Tests: a plate and a slab.

### S1 (should-fix): the tests let 26 real mutants live
`review/scripts/mutants.py`, `out/mutants.txt`: 48 of 78 killed, against 83 of 84 of the builder's own list. The code is right in each of these places
(checked apart, below), but a later change could break it unseen. The ones that matter:
- `_mirrors` without comparing the material, the grading, the size, or with a tolerance of 0.3 on the outer field: a pair AlNiCo–ferrite would silently get one state.
  No test has two *unlike* bars in mirror places. (The code: `r15_unlike.py`, eight such pairs, residual ≤ 5·10⁻⁵ A/m.)
- `source()` that drops `low`: a stored bar would forget what it has lost; the test compares B only.
- `Filings.stands` from the wrong component of B; `drag` with N_a in place of N_b across the card: both are what the screen is to warn by.
- the default `hop` 30 ms instead of 20; one spin for all taps; spins from the same stream as the throws; −θ for θ after `settle`.
- `MagnetMaterial.B` with −µ₀H (tested at H = 0 only); J for H > 0 on a straight line; `J(H, low)` with `low` beyond the curve not refused.
- `pull` that takes bars turned by up to 11° for parallel, or bars at right angles for the closed form; `pull` of a coil with rtol 0.1; `_overlap` with three
  axes instead of fifteen; the overlap check of parallel bars in `pull`.
- `rests`: the equilibria of a band that passes ±π from below; `largest` without the modulus.

### S2 (should-fix): a magnet or a wire inside a bar is accepted as the outer field, with a finite wrong result
`_outer`, `load`. `equilibrate(bar, H_ext)` never asks whether `H_ext` overlaps the bar. A rigid 4 mm cube of 1 T wholly inside the AlNiCo bar: a state
with 0.9953 of the moment, in which the cube's J counts as H (H = B/µ₀); `pull` for the same pair refuses. The copper of a coil across the bar:
accepted by `equilibrate` (1.0073), refused by `pull`. A wire straight through the bar: accepted by both, `pull` gives 0.154 N (`r11_misc.py`). A
refuses such bodies in its own forces, in its version now being processed for wires too.
Fix: `mf._meet(bar, s)` for every source in `H_ext` and in `load` (the processed A already takes a bar by its `_shell`).

### S3 (should-fix): how many filings would stand or slide is said for a stand-in, not for the magnets of the screen
Record §5, final.md §3, §7 (n3), the docstring of `iron_filings` («a quarter of a card on top of a school's magnet»). «28 % stand, 26 % slide, all within
6 cm» comes from a *rigid bar of 0.9 T* (`emagc_filings.py`), which the texts do not say. With this step's own bars, 4000 rods, the card 3 mm above
the face (`r12_card.py`; 12 cm / 18 cm along the bar):

| | stand | slide | farthest |
|---|---|---|---|
| rigid 0.9 T | 31 / 31 % | 27 / 30 % | 6.1 / 6.3 cm |
| one AlNiCo bar | 34 / 35 % | 29 / 34 % | 6.1 / 6.3 cm |
| one NdFeB bar | 37 / 39 % | 35 / 39 % | 6.4 / 6.8 cm |
| two AlNiCo, N to S, 5 mm | 30 / 48 % | 27 / 48 % | 6.9 / 9.2 cm |
| two NdFeB, N to N, 5 mm | 41 / 60 % | 44 / 63 % | 6.9 / 9.3 cm |

W29 is to put this on the screen; on the long card two bars leave about half of the picture to rods that a real card would not show so. [weakens]
Fix: the table from the real bars and pairs in the record; W29 takes the share from `stands` and `drag` of its own point.

### N1 (nit): `pull` keeps quiet when its quadrature has not settled
For bars that are not parallel `pull` is `load(…, rtol=1e-5).F` and drops `error`. With a few coarse cells in contact it is far off: 4 × 52 × 5 mm on 16 × 16 ×
8 mm −0.393 N for −0.241 (`load` says ±0.06), another pair −6.68 for −6.57 (±1.8) (`r8_load.py`). With the default cells it is fine (school's bars 3·10⁻⁶, unlike ones
2·10⁻⁵ along and 10⁻³ across the axis, up to 11 s a call). Refuse with `permanent_magnet.no_convergence`, or say in the docstring that `load` tells the error.

### N2 (nit): `source` breaks without a code
`{"kind": "bar_magnet"}`, a field missing, unknown or a word: KeyError, TypeError, ValueError without a code; J with NaN and `low` above 0 are accepted. A's
`source` refuses such descriptions with a code in its processed version. `as_dict` of a line with `H_min` −∞ gives `-Infinity`, which is no JSON for a browser.

### N3 (nit): `Swing.margin` is infinite at an exact tie
`swing`, `margin = … if q or abs(pull) > hold else math.inf`. Without friction, let go exactly at the unstable equilibrium: rest there, margin ∞. final.md tells the
atlas builder to assert `margin > 1e-6`: this one passes. With any pivot (S29 always has one) the margin is right. Give 0 where the slope is above 0.

### N4 (nit): `g` is not checked, `drag` without friction
`settle`, `threshold`, `drag`: g = NaN lets no rod slide and says nothing, g = −1 ends in «math domain error» without a code. `drag` with µ = 0 is infinite in an even
field too, where nothing pulls (0/0).

### N5 (nit): three sentences
(a) The passport's validity «J held at the remanence where the field points along it» holds for AlNiCo only; ferrite's and NdFeB's lines go on (0.3845 T at +36 kA/m for 0.380),
as `_major` says. (b) Its conflict «48 % more force between two bars 10 mm apart» is for N to S; for N to N it is 98 %. (c) `pull`: «Bars whose edges are parallel to its own act
on it in closed form»: only if their *axes* are parallel too; bars at right angles go by `load`.

## Confirmed
- **The states.** 85 random sets of 1–2 bars (four materials, turned, touching, uniform and magnet's outer fields, 1–3 steps of history): every cell's H by the
  reviewer's kernel within 4·10⁻⁷ A/m, J by the law within 10⁻¹⁰ T, `low` right; no failure to converge.
- **The limits of record §3** by an own bar, three meshes up to 8 × 16 × 80, Maxwell's stress: moment 4.3154 A·m² (record 4.315), N to S 2.2072 / 15.66 N at 10 / 1 mm and falling
  (2.207 / 15.60), N to N 1.6476 / 4.039 (1.647 / 4.024), after 1 mm 1.297 (1.295), moment left 0.9332. So the correction of the design's «0.2 %» [error in earlier] stands;
  the default's errors in the passport too (AlNiCo −0.32, +0.85, −0.26, +0.59 %; ferrite and NdFeB ≤ 0.044 %).
- **The bar in a coil:** `pull` against `force_on_coil` 10⁻⁸ (0.84704 N at 2.5 A). The rigid bar's +31 % and +48 % (N to S).
- **The needle.** Torque 5·10⁻⁷ (the midpoint sum's own error); equilibria, bands and `tapped` in 40 random fields of 1–3 wires: all right; ten swings: the rest within 10⁻¹⁰ rad, its time 3·10⁻¹⁰ s, the
  same stops; four of Oersted's angles by an own torque sum to 0.001°.
- **The filings.** N_a, the threshold 1.1435 mT, the inertia; the reach 43.2 / 21.6 / 86.3 mm and with spins 26 / 13.7 / 5.5 mm within the scatter; `stands` on every rod, `drag` 3·10⁻⁴.
- **Existing behaviour.** No module of `base` is touched; `codes.py` gains 8 lines, `ru.json` 66 entries, none changed or lost: nothing that existed can move.
- **With A as it is being processed** (sha256 632dea63…): 59 of 59 tests of the step pass. The step uses about 20 private names of A (`_unit`, `_flat`, `_beside`, `_shell` …): the integrator runs these
  tests on the merged tree.
- **Codes, texts, layers:** test_codes, i18n, layers, boundary, licences, magnet_data, geomagnetic pass in the joined tree; the 66 Russian texts read well and say what the English ones say.
- PHYWE's lengths and Jyväskylä's sheet are quoted and checked in the design's `quotes_check.txt`; Jackson, Osborn, Akoun and Yonnet are marked as not read. DLMF §22.19 (its (i): the pendulum) and §22.20(ii) (the
  arithmetic-geometric mean) were opened: they are what the passport says.

## For S29 and S30
The interface serves S29: immutable bars and histories as chains of `equilibrate`, `torque` once a field, `margin`, `stands`. Until E1 is fixed the force of “Magnets” must not be taken from `pull` for bars side by
side. S30 needs none of the three modules; if it takes `BarMagnet` for a slab magnetised through its thickness, E2 is in its way.
