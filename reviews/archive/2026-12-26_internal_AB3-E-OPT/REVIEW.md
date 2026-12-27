# Review of AB3's engine step E-OPT: the optics for S35 (sectors, the torus, the light guide, acrylic, two closed forms)

**Status: awaiting processing.** Internal review by a subagent that wrote none of the reviewed code; begun and delivered
2026-12-26. Rules: `../README.md` («Rules for reviewers»). Not processed, not archived by the reviewer; no `RESPONSE.md`.

## Scope

Only the difference between ec1dd6c and the step's snapshot (16 files, sha256 prefixes at the end), against the design
`lfphys/sources/explore_AB3_2026-12-25_design.md` §S35.3, §S35.4, §S35.6 and the step's own note (`final.md`, outside the
repository). Not reviewed: the design itself, the worlds, the older code of the changed files.

## Summary

The physics of the step holds: the guide, the bends, the half-cylinder, the water cell, the closed forms and the data agree with
independent computations (below), and the older shapes and materials are bit-identical. No finding is an error in a number the
step reports. Five should-fix, five nits.

| # | severity | where | finding |
|---|---|---|---|
| O1 | should-fix | `light_guide.launch`, `trace_guide` (`seed=0` in both) | equal seeds, the defaults included, give both functions the same random stream: a ray's first Fresnel chance is its own launch radius squared; one turn of 6 mm in a jacket keeps 0.24 ± 0.04 points too much |
| O2 | should-fix | `light_guide._Tube.wall` | a ray that starts on a wall and runs along it (tangent, skew) is never stopped when it is followed from wall to wall: it leaves the guide and is reported at 6 to 9 mm from the axis with power 1, in the core, "guided" |
| O3 | should-fix | `light_guide._Ring.wall`, `_walls` | a ray at the very edge of the core, parallel to the axis, does not move in a bend: 20 000 reflections of length 0, 9 to 160 s of CPU per ray, then "unfinished" |
| O4 | should-fix | `light_guide.trace_guide(guide, lam, GuideLight)` | light of one guide goes on in a narrower one, or at another wavelength, without a check: 100 % "guided" in a core of half the radius, where the entrance takes about a quarter |
| O5 | should-fix | `tests/test_light_guide.py`, `test_rays_sectors.py` | nine wrong codes pass the step's tests: surroundings other than air, the cladding's absorption, `outside` in `straight_transmission`, a station in a bend of sense −1, the height of the block's top and bottom |
| O6 | nit | `locales/ru.json`, five new texts | decimal points where the catalogue writes decimal commas |
| O7 | nit | `numerics.real_roots`, `first_root` | the documented interval (lo, hi] is not what a rising root gets; a double root is reported when rounding lets it be |
| O8 | nit | `light_guide`, `ray_optics` | a few inputs give NaN, 10⁵⁰ or an uncoded error instead of a coded refusal |
| O9 | nit | `core.data` `pmma_beadie2015`, EN and RU | "five samples … at 589 nm": one of the five has no value at 589 nm |
| O10 | nit | `light_guide` docstring | a single ray's place after a whole turn is not reproducible between machines; only the shares are |

## Findings

### O1 (should-fix): `launch` and `trace_guide` share their random numbers when their seeds are equal
**Where.** `light_guide.py`: `launch(..., seed=0)` draws `rng.random(n)` first for the radius, `trace_guide(..., seed=0)` draws
`rng.random(len(k))` first for the chances at the first wall; both from `np.random.default_rng(seed)`.
**Evidence** (`seeds.py`, `out/seeds.txt`). With the defaults the first chances are, to the last printed digit, the launched (r/a)²:
0.63696169, 0.26978671, 0.04097352, … So at its first wall a ray from the middle of the end is reflected and one from its rim let
through, for a reason that is not physics. 40 pairs of runs of 4000 rays, equal against different seeds:

| guide | guided, equal seeds | different seeds | difference |
|---|---|---|---|
| one turn of 6 mm, jacket | 21.568 % | 21.329 % | **+0.238 ± 0.041 points (5.9 σ)**, 0.05 dB |
| quarter turn of 3 mm, bare | 65.185 % | 65.259 % | −0.074 ± 0.038 |
| one turn of 3 mm, jacket; of 6 mm, bare; 20° of 3 and 6 mm | | | within 1.5 σ |

The difference does not fall with the number of rays. The step's tests and scripts use different seeds and do not see it; a world that
writes the two calls with their defaults does.
**Fix.** Separate streams in the engine, e.g. `np.random.default_rng([1, seed])` in `launch` for an integer seed (a Generator is taken as
it is), and a test that the two streams differ for equal seeds.

### O2 (should-fix): a ray along a straight wall walks out of the guide
**Where.** `_Tube.wall`: for x dx + z dz = 0 and r = a the root and B are both 0, `max(-C, 0) / (B + root)` is 0/0 = NaN, and
`_walls` takes "not finite" for "no wall ahead".
**Evidence** (`edges.py`, `out/edges.txt`). `Straight(30)`, P = (a, 0, 0), D = (0, 1, 0.2), `polylines=1`: `hits` 0, the end at **6.02 mm**
from the axis, `power` 1, `core` True, `guided` True, the drawn line's fate "core". Without `polylines` the closed form gives the right helix
at r = a. The same for a cladding ray on the outer wall, which has no closed form: 9.01 mm from the axis, `power` 1. In
`out/draw.png` (lower right) such a ray crosses the cladding's outer wall and comes back.
`launch` never makes such a ray (r < a); a hand-made ray at the rim is one.
**Fix.** Refuse a start on the wall whose direction is tangent to it, or treat it as the closed form does. In any case a ray found
outside the outer wall must not be reported as guided.

### O3 (should-fix): the outermost ray of a fan stands still in a bend
**Where.** `_Ring.wall` returns 0 (the double root at the start), the ray is "reflected" with cos i = 0, and the next step is the same.
**Evidence** (`out/edges.txt`, `out/edge_scan.txt`). Nine rays parallel to the axis across the whole end, `np.linspace(-a, a, 9)`: eight make
the turn with 9 to 32 reflections, the ninth (the outer edge; for a bend of sense −1 the first) has 20 000 hits, is given up at
7·10⁻⁶² degrees and counts as `unfinished`: the fan loses a ninth of its light. CPU: 9 to 17 s for (±a, 0, 0), 145 to 161 s for (0, 0, a) on
the loaded host. The limit of such rays is kept, not lost: from 10⁻⁶ a inside the wall the ray makes the turn (8000 to 16 000 hits,
power 1); from 10⁻⁷ a and nearer it runs out of `max_hits`.
A drawing that sends a fan across the end meets this; the random launch does not (0 unfinished in every run here).
**Fix.** Refuse a tangent start on the wall with a text that says how far inside to begin (10⁻⁵ a is enough at 6 and 25 mm), or stop as soon
as steps make no progress.

### O4 (should-fix): light that goes on is not checked against the new guide
**Where.** `trace_guide`, the branch `isinstance(P, GuideLight)`: `_launched`'s checks are skipped. The docstring offers "another guide's end
or station".
**Evidence** (`out/edges.txt`). 2000 rays from the end of a guide of a = 0.49 mm into one of a = 0.25, b = 0.26 mm: `guided` = 1.0 for all, `hits` up
to 1.7·10⁹. The same rays given as P, D are refused (`guide.bad_input`). By area the smaller core takes (0.25/0.49)² = 26 % of the end.
The light of a 650 nm run also goes on at 500 nm without a word, so `group_path` and `bulk` mix two wavelengths.
**Fix.** Refuse a `GuideLight` whose guide's radii (and media) or wavelength differ from the new guide's; a joint of two different fibres is then
the caller's own step with P, D and `core`.

### O5 (should-fix): wrong codes that the tests let pass
56 mutants of this review's own, none from the step's list (`mutants.py`, `out/mutants1.txt`, `mutants2.txt`, `mutants3.txt`, `mutants4.txt`): 43 killed (one of them,
the torus's sector, only by `test_light_guide.py`), 13 survived. Four of the 13 change nothing that matters (31, 34: the snap onto the wall and
the exact zero of a straight wall, round-off only; 44: a torus wall nearer than 1 µm overlooked; 1: only an absorbing cladding round a clear core). The others are gaps:

| no. | wrong code that passes | what no test covers |
|---|---|---|
| 0, 21 | the index of a section's surroundings replaced by 1 | a guide in water or any medium but air |
| 2 | the core's absorption used for the cladding | the cladding's own κ |
| 5 | `first` = (h + B)/sin θ instead of (h − B)/sin θ | the bulk's part before the first wall for unguided light |
| 10, 11 | `straight_transmission`: NA not divided by n₀; n₀ left out of Snell's law | `outside` other than air |
| 23 | rays without power are followed further | `lost_section`, `lost_at` of light lost in an earlier section |
| 28 | a station in a bend of sense −1 not mirrored back | the sign of `x`, `dx` of such a station |
| 38 | the block's top and bottom at 0.4 instead of 0.5 of the height | their place |

The code itself is right in the cases checked here (3 mm in water: 46.83 % against 46.83 ± 0.28 %; the block's faces in 40 random poses).
**Fix.** One test for each row; the first is the most useful, `outer` is a documented argument.

### O6 (nit): decimal points in the Russian texts
**Where.** `ru.json`, the new texts of `pmma_beadie2015` (statement, validity, checked) and `fibre_ck40` (statement, validity): «0.42–1.62 мкм при 20.1 °C»,
«n = 1.4925 при 589 нм», «показатель 1.49», «числовая апертура 0.5».
**Evidence.** In the base catalogue 186 Russian texts write decimal commas («0,03 (тщательно полированная…)», «42,98″/век»); those with a point
only are, in the 45 of 61 looked at, equation and section numbers, arXiv numbers, dates, quotations and product names. Of the 44 new texts five have decimal
numbers, all five with points (`AGENTS.md` §3 rule 13).
**Fix.** Commas in the five texts; file names and identifiers stay.

### O7 (nit): the interval and the double root of `real_roots`
The docstrings say "the simple real roots in (lo, hi]" and "a double root is not reported". `out/indep_optics.txt`: t² − 1 on [0, 1] gives none
(the rising root at hi is missed), on [1, 5] it gives 1 (the rising root at lo is found); t² on [−1, 1] gives the pair ∓3·10⁻⁶¹. The sign test is
p > 0, so a rising root belongs to [lo, hi) and a falling one to (lo, hi]. No use in the engine depends on it (hi lies outside the ball, t > 10⁻⁹ is
asked), but O3's standing ray is this double root. **Fix**: say it as it is.

### O8 (nit): inputs that slip through
`out/edges.txt`: `acceptance(1.49, 1.4, n0=0)` and `n0=-1` give 90°; `accepted_fraction(30, inf)` gives NaN with a warning; `straight_transmission` with
an infinite length of a guide without loss gives `power` = NaN, with `outside` of n = 1.6 at 80° an uncoded "math domain error"; `trace_guide` at λ = 0 an uncoded
ZeroDivisionError; `lateral_shift(1.5, nan, 30)` NaN; `apparent_depth` at the critical angle itself 1.7·10⁵⁰. None lies in S35's range.
**Fix**: the finite and > 0 checks the neighbours have.

### O9 (nit): five samples at 589 nm
`core.data`, `pmma_beadie2015`, validity: "the tables of five samples lie at 1.4851–1.4928 at 589 nm". The fifth, Tsuda et al., begins at 600 nm
(1.4868 there), as the step's own record says. **Fix**: "four samples at 589 nm and a fifth at 600 nm", EN and RU.

### O10 (nit): the growth of round-off belongs in the module's docstring
`out/quarter.txt`: moving a ray's x by one unit in the last place moves its place at 25 mm by at most 1·10⁻¹¹ mm after 90°, 8·10⁻⁹ after 180° and
**2·10⁻² mm after 360°** (2500 rays within 12° of the axis). Against this review's tracer the median after 360° is 1·10⁻⁶ mm and single rays end elsewhere
in the core. The shares are not touched. A drawn ray of Explore 5 may therefore look different when another CPU computes it, which a world's test
that compares pictures or points should know.

## What was checked and holds

* **The guide against an independent tracer** (`indep_guide.py`): the guide as bodies in space, walls found by marching with the exact distance (no quartic),
  Snell and Fresnel as vectors with the wall's gradient, its own random numbers. 3000 rays (the engine four times each), guided shares in percent, mine / engine, difference:

  | guide | mine / engine | difference |
  |---|---|---|
  | one turn, jacket, 25 / 13 / 6 / 3 mm | 87.60 / 87.78; 56.73 / 56.84; 21.03 / 21.02; 14.17 / 14.17 | −0.18 ± 0.09; −0.11 ± 0.29; +0.01 ± 0.20; −0.01 ± 0.11 |
  | one turn, bare, 13 / 6 / 3 mm | 92.63 / 92.36; 77.83 / 78.76; 60.90 / 60.15 | +0.27 ± 0.37; −0.92 ± 0.63; +0.75 ± 0.61 |
  | S of 7.5 mm, jacket; bare | 5.47 / 5.08; 66.97 / 66.64 | +0.39 ± 0.21; +0.33 ± 0.69 |
  | quarter of 3 mm in water; 200° of 0.7 mm; 90° of 1 mm, sense −1 | 46.83 / 46.83; 24.70 / 24.77; 37.07 / 36.92 | 0.00 ± 0.28; −0.07 ± 0.26; +0.15 ± 0.20 |

  Twelve cases, χ² = 13. Where no chance decides, place and direction agree to a median of 10⁻¹² mm at 3 and 6 mm. My tracer loses 1 to 2 rays in 3000 that creep along
  a wall (it lets them "escape" at 6 mm, where n ρ d_φ forbids it); the engine loses none.
* **The half-cylinder** in 40 random poses, 2400 rays, out of the disc's plane too: right face every time, top and bottom on the right side, 10⁻¹² mm. **The cell** in 20 poses,
  980 rays through five boundaries: 3·10⁻¹⁴.
* **The torus's roots** against 50-digit roots, rays that graze the wall by 10⁻⁹ to 10⁻¹ of its radius: none missed or invented at R/a = 51, 6 and 1.0001; at R/a = 2·10⁵ and 10⁴ single
  grazing pairs below the round-off of the start are decided otherwise. 12 000 quartics with known roots: none lost.
* **Closed forms**: `lateral_shift` 7·10⁻¹⁵ mm, `apparent_depth` 8·10⁻¹³ mm against pairs of rays in 40 digits (both ways through the surface); `accepted_fraction` 1·10⁻⁷ against a
  quadrature; `bend_limit` puts the incidence at the outer wall exactly at n₂/n₁.
* **Data**: the seven coefficients, the range and the temperature against the database's file (sha256 b7175841d460e8b9), the sheet's rows and columns (CK-40, c5d96953112d22c9),
  PASCO's three indices and LD's 1.49 against the downloaded texts; Zhang's κ 1.15 to 2.76·10⁻⁷ and 56 to 81 % recomputed. The paper of Beadie et al. was not read here either.
* **Bit identity** (`pin.py`): 260 random scenes of the older mirrors and stops, 120 glass bodies, a prism, every older material's n, κ and dn/dλ, the older data: 406 hashes,
  all the same on base and snapshot. The step's own pins of the worlds were not repeated.
* **The step's tests** and those of the modules around (12 files): 875 passed.
* **Drawing** (`draw.py`, `out/draw.png`): the disc both ways, the cell, twelve rays through 180° and −90° of 6 mm: walls, sections and signs as they should be, O2's ray apart.
* **Does it serve W35?** Yes. One `trace_scene` of turned rays for the disc, one `trace_guide` of 360° with stations and three weights for Explore 5, `straight_transmission` for Explore 4
  and Lab 4 cover what §S35.5 asks. W35 should give `launch` and `trace_guide` different seeds until O1 is done.

**Not checked**: the polarisation figure (≤ 0.05 points) and the CPU times of `final.md`; the design's S-bar table; the worlds' tests.

## Environment and scripts

Image `lfphys-viz`, CPU only, 1 to 2 CPUs, 3 GB per container; the picture with the host's matplotlib from the written data. Scripts and outputs are kept with the step's working files
(`eopt/review/scripts`, `eopt/review/out`), outside the repository. The snapshot's files were not changed; the mutants ran on a copy inside the container.

## Reviewed files (first 16 digits of the sha256)

    545611d9b7814185  lfphys/lfphys/core/optics/light_guide.py
    9c988ee82ba00ddc  lfphys/lfphys/core/optics/rays.py
    b4c520d7c6a15ef7  lfphys/lfphys/core/numerics.py
    fb51de551c78cc8f  lfphys/lfphys/core/optics/materials.py
    a7b331680388572d  lfphys/lfphys/core/data.py
    42d223e4ff44909f  lfphys/lfphys/codes.py
    23ddb1cca237d78a  lfphys/lfphys/locales/ru.json
    fe40e23ad05920a6  lfphys/lfphys/theories/approx/ray_optics.py
    c484a6f7fdfb8361  lfphys/sources/materials_acrylic_2026-12-26.md
    50e1c5916d987c8d  lfphys/tests/test_light_guide.py
    d3e0482fb2d77462  lfphys/tests/test_rays_sectors.py
    40755250c3a0db8c  lfphys/tests/test_numerics_roots.py
    4e80d244a29514af  lfphys/tests/test_ray_optics.py
    c5a5bfe8cc58216d  lfphys/tests/test_optics_data.py
    28206c0f974e580b  lfphys/tests/test_materials.py
    a02507386acd61c5  lfphys/tests/test_codes.py
