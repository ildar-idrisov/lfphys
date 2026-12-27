# The permanent magnet with its curve, the compass needle, iron filings: `theories.models.permanent_magnet`, `magnetic_needle`, `iron_filings` — verification record (AB3, step E-MAG-C, 2026-12-26)

Design: `explore_AB3_2026-12-25_design.md`, S29 §4.3, §5.0, §5.3, §6. Scripts, in Docker (image `lfphys-viz`, two cores,
`LFPHYS_NO_GPU=1`): `explore_AB3_2026-12-25/emagc_magnets.py` (with `--mesh`: `emagc_magnets_mesh.txt`), `emagc_needle.py`,
`emagc_filings.py`, `emagc_timing.py`, each with its output `.txt` beside it. Tests: `tests/test_permanent_magnet.py`,
`tests/test_magnetic_needle.py`, `tests/test_iron_filings.py`, an addition to `tests/test_codes.py`. The magnets' curves:
`core.data_alloys.magnet_curve`, record `magnets_2026-12-26.md`. Tags: [useful], [neutral], [weakens], [error in earlier].
Every number below is a computation of this engine; agreement with the design's prototypes (`s29_*.py`) is a reproduction,
not a proof, and no number here has been compared with a measured bar, needle or card.

**Reviewed and processed 2026-12-26** (`../../reviews/`, `2026-12-26_internal_AB3-E-MAG-C`: `REVIEW.md`, `RESPONSE.md`). The processing
corrected two errors of the first version (§2 b) and the filings' share (§5), and made the ferrite's, the NdFeB's and the sintered
AlNiCo's numbers again with the curves of `core.data_alloys` as processed after E-MAG-B's review (ferrite µ_rec 1.06 instead of
1.1; NdFeB's line ends at −860 instead of −955 kA/m; a second shape for sintered AlNiCo).

## 1. What was built

* `permanent_magnet`: `MagnetMaterial` (a demagnetisation curve and straight recoil lines), `BarMagnet` (a cuboid of cells, a
  source of `core.em.magnetic_field`), `equilibrate` (all the cells of all the bars at once, with their history), `pull`
  (closed form between bars with parallel edges), `load` (force and torque in any field), `source` (from a dict).
* `magnetic_needle`: `Needle`, `Pivot`, `torque` (a Fourier series in the angle), `deflections`, `rests`, `tapped`, `swing`.
* `iron_filings`: `Filing` (`threshold`, `slide`, `hop`, `stands`), `settle`, `drag`.

## 2. Second methods

| what | against | largest difference |
|---|---|---|
| B of a bar in one state J, inside, outside, to 3 m | `magnetic_field.Magnet` with a `Cuboid` | 10⁻⁸ where the far sum begins (0.8 of the largest side from the bar), 10⁻¹³ nearer |
| the far sum for thirteen shapes, from a rod to a 0.1 mm sheet, each with five sets of cells, rigid and in random states | the exact sum over the cells | 1.5·10⁻⁸ at most for a school's bar, its pieces, slabs and rods; 5·10⁻⁸ for a 2 mm plate, 8·10⁻⁸ for the sheet |
| B of 24 unequal cells | 24 cuboids of `magnetic_field` one by one | below 10⁻⁷ |
| the equations of two unlike, tilted bars in a coil's field | H of 48 cuboids and the coil at every cell, J by the law | 1 A/m of 10⁵, 10⁻⁶ T |
| one cell of a cube, a plate, a rod | the demagnetising factor of a prism's centre; for a cube 1/3 | 10⁻¹² |
| a cycle down a steep curve and back | one equation solved by `brentq`, the recoil line in closed form | 10⁻⁹ |
| the mirror images' reduction | every cell by itself | 10⁻¹⁰ T |
| Newton's method | the one-cell sweeps alone (they need no derivative) | 10⁻⁸ T |
| the pull in closed form | Gauss's rule on the charged planes in the other's field; `force_on_magnet` for rigid bars | 10⁻⁹ apart, 2·10⁻⁵ in contact |
| the same with edges of one bar in the line of the other's: level side by side, flat on flat, corner to corner, touching (12 places) | `force_on_magnet`; Gauss's rule for bars in any state | 10⁻⁷ of the force; 5·10⁻⁴ in contact, 5·10⁻⁷ from 0.1 mm on (Gauss's rule's own error) |
| the pull of a coil on a bar | the bar's on the coil, `force_on_coil` | 2·10⁻⁴ |
| the pull between two bars of a line material | −dE/dg of the energy Σ V[(J − B_r)²/2χµ₀ − JH/2] | 1.9, 0.9, 0.6, 0.4 % with 256, 864, 2560, 6000 cells a bar: the energy's error, the pull itself moves by 0.13 % |
| the needle's torque under an endless wire | −(2µ₀Ih/πL²) cos φ ln(1 + (L sin φ/2h)²)/sin²φ | 10⁻⁹ |
| a free swing of 60° | (2/π) K(sin 30°) T₀ | 10⁻⁹ |
| dry friction | the field's work between two stops = τ_pivot·\|Δφ\|; the time to the first stop by quadrature | 10⁻⁷; 10⁻⁵ |
| a rod's hop, turning over and spun both ways too | the equation of motion by DOP853 | 10⁻⁶ rad asked of 120 random hops |
| N_a of an ellipsoid | its integral | 10⁻⁹ |
| the pull of a wire's gradient on a rod | V k²/(µ₀N_a r³) | 10⁻⁵ |

**(b) What the review found wrong here.**

[error in earlier] `pull` was wrong by newtons for two bars level beside each other, where an edge of one lies in the line of an edge of the
other: a term 0·∞ of the closed form had been dropped together with a finite one (AlNiCo alike 1.97 N at 10 mm came out as 15.5 N). Every
number this record gave before was of bars pole to pole, where nothing changes. The limits are now taken term by term.

[error in earlier] The far sum began at 0.8 of the length *along* the magnetisation. For a bar wider than long that is too near: B off by
2 % beside 6 × 60 × 15 mm, 5 % beside 19 × 50 × 10 mm, 78 % beside 20 × 20 × 3 mm, by a factor of about 30 beside 40 × 40 × 2 mm, and 10⁻⁴
beside an eighth of a school's bar; for the whole bar and its half nothing (10⁻⁸). It begins now at 0.8 of the *largest* side, with as many
Chebyshev nodes a side as its length needs for 10⁻⁸ there (n = 16·arsinh 1.6/arsinh(1.6·largest/side), 6 at least), and their charges are
integrated exactly.

[weakens] The force between bars that are not parallel has no closed form here; Gauss's rule on the default cells does not settle for such bars
in contact (0.3–2 % off the closed form where one exists). `pull` now refuses when its last change is above 10⁻³ of the sum of the
charges' forces (`permanent_magnet.no_convergence`); `load` gives its value with its error.

## 3. The magnets' numbers (AlNiCo 5 as cast, 60 × 15 × 6 mm)

[error in earlier] **The design's cells.** It says that 48 × 8 × 4 cells give the forces to 0.2 %. They do for ferrite and NdFeB
(0.03 %; only ferrite N to N at 1 mm 0.34 %), not for AlNiCo, whose J changes across the bar: with 48, 72 layers along and 4 × 8, 6 × 12, 8 × 16 cells across
the errors fall as 1/n², and the limits are these.

| | moment, A·m² | B 0.5 / 10 / 50 mm before the pole, mT | N to S 10 / 1 mm, N | N to N 10 / 1 mm, N | 10 mm after 1 mm, N |
|---|---|---|---|---|---|
| the design (cells even across) | 4.306 | 248.1 / 41.07 / 2.118 | 2.190 / 15.73 | 1.636 / 4.041 | 1.287 |
| — off the limit | −0.2 % | +0.9 / −0.3 / −0.3 % | −0.8 / +0.8 % | −0.7 / +0.4 % | −0.6 % |
| `BarMagnet`'s default, thinner towards the sides | 4.309 | 249.0 / 41.14 / 2.121 | 2.200 / 15.73 | 1.642 / 4.047 | 1.293 |
| — off the limit | −0.2 % | +1.3 / −0.1 / −0.2 % | −0.3 / +0.9 % | −0.3 / +0.6 % | −0.2 % |
| `cells=(6, 12, 72)` | 4.312 | 247.3 / 41.16 / 2.123 | 2.204 / 15.66 | 1.645 / 4.033 | 1.294 |
| **the limit** | 4.315 | 245.9 / 41.18 / 2.125 | 2.207 / 15.60 | 1.647 / 4.024 | 1.295 |

Pieces cut from the bar: a half keeps 0.294 of its moment in the design, 0.295 by default, 0.297 in the limit; a quarter
0.078, 0.080, 0.081 (B 50 mm before its pole 0.357, 0.364, 0.371 mT). None of this comes near what the alloy's grade does: the
sintered one has 14 or 25 % less force at 10 mm, by which of the two shapes of `core.data_alloys` its curve has (1.899 and 1.648 N
against 2.200).

**Beside each other** (new with the processing; 15 mm edges in line, default cells; N, above 0: they repel). Their errors against the limit
are −0.3 % at 10 mm and −0.55 % (alike), −0.7 % (opposite) at 1 mm for AlNiCo.

| gap, mm | 100 | 50 | 20 | 10 | 5 | 1 | 0 |
|---|---|---|---|---|---|---|---|
| AlNiCo, alike | 0.0254 | 0.171 | 0.921 | 1.970 | 3.124 | 4.753 | 5.36 |
| — after 1 mm, over it | 0.841 | 0.841 | 0.850 | 0.866 | 0.897 | 1 | |
| AlNiCo, opposite | −0.0255 | −0.174 | −0.987 | −2.267 | −3.941 | −7.374 | −9.44 |
| ferrite, alike | 0.0034 | 0.0220 | 0.1166 | 0.2719 | 0.4988 | 1.070 | 1.55 |
| ferrite, opposite | −0.0034 | −0.0220 | −0.1167 | −0.2724 | −0.5003 | −1.077 | −1.57 |
| NdFeB, alike | 0.0403 | 0.257 | 1.366 | 3.186 | 5.847 | 12.56 | 18.2 |
| NdFeB, opposite | −0.0403 | −0.257 | −1.367 | −3.191 | −5.862 | −12.63 | −18.4 |

[neutral] **Ferrite with µ_rec 1.06** (it was 1.1): moment 1.626 A·m², B 20.21 mT 10 mm before the pole; N to S 0.4607 / 3.239 N at 10 / 1 mm, N to N
0.4581 / 2.990 N, 0.4490 N after 1 mm. About 1 % more force than before; like poles pushed to 1 mm take 2.0 % of the force at 10 mm
for good (1.6 % before).

[weakens] **NdFeB ends sooner.** Its line may be used to −860 kA/m, the least H_cB of its sheets. Like poles of two bars 1 mm apart reach
−846 kA/m with the default cells; at 0.8 mm the state is refused (`permanent_magnet.off_curve`), with `cells=(6, 12, 72)` at 1 mm too (−861). Side by
side they never come below −496 kA/m. The weakest bar that still answers the grade's sheets may begin to lose at −845 kA/m already (`magnets_2026-12-26.md`):
what like poles about 1 mm apart or nearer do to a given bar is not known from the sheet.

[neutral] **Everything else of the design's §5.3 parts 2, 3 and 5 is reproduced** with its cells and its curves to 0.2 % (ferrite with µ_rec 1.1): single bars, forces N to S
and N to N at 13 gaps for AlNiCo as cast and sintered, ferrite with its band and NdFeB, the way back from 1 mm, joining and
splitting, the bar under LD's coil 562 14 (`emagc_magnets.txt` holds them all with the default cells).

[useful] **Found by the way.**
* In LD's coil the AlNiCo bar's pull is not ∝ I: at ±2.5 A and 60 mm it is 0.783 and 0.741 N (31.9 and 30.2 g per ampere, 31.5 at
  small currents), as the coil strengthens or weakens the bar.
* A rigid bar with the AlNiCo bar's moment is no stand-in near by: +31 % of field 10 mm before the pole, +48 % of the force N to S at 10 mm,
  +98 % N to N.
* Two AlNiCo bars that attract each other less than about 3 mm apart drive H *along* J in their pole layers (to +36 kA/m at 1 mm).
  The curves end at H = 0; J is held at B_r there: an assumption, not a datum.

[weakens] What an AlNiCo bar loses for good (7 % after a like pole at 1 mm, 9 % and 17 % beside a like bar) rests on a typical
curve of the alloy: a hypothesis until a bar is measured.

## 4. The needle's numbers

[neutral] The design's §5.0, §5.1 and §5.3 part 1 are reproduced in every printed digit: 60 deflections at each place, the leads, the wire
across and 0–5° off it, the bands of rest, the currents at which north stops being stable (3.340 A, 5.661 A), the swing (−92.2°
after 1.06 s, at rest at −45.85° after 28.56 s).

[neutral] The longest rest of lab part 1's grid is 117.3 s (100 mm needle, the return lead under it, 2 cm, −5 A), not
Explore's 107.2 s: still inside the 120 s of the run, by 2.7 s.

[useful] The closest decision on the 288 + 256 points is 4·10⁻⁴ of the largest torque away from a tie; the integration is good to
2·10⁻⁹ rad, a rounding of the inputs moves a rest by 10⁻¹⁰ rad. So every machine finds the same stops.

## 5. The filings' numbers

[neutral] Thresholds, the order's table and the coil's orders of §5.0 are reproduced (here with 20 000 rods instead of 2000). The
distance at which the order is ½ after 30 taps: 10.8 / 21.6 / 43.2 mm at 5 / 10 / 20 A (the design's 11 / 21 / 44 on a coarser
grid), exactly ∝ I and independent of the friction, as nothing slides below the threshold.

[weakens] It hangs on what a tap does, which no source gives: 21.6–86.3 mm for hops of 10–40 ms, 26.0 / 13.7 / 5.5 mm when a tap also
spins the rods by 10 / 20 / 50 rad/s.

[error in earlier] [weakens] **What a card on top of the magnets leaves out.** «28 % of the rods would stand up, 26 % slide, all within 6 cm»
was said here of a school's magnet but computed for a rigid bar of 0.9 T. With the bars of the bench themselves (4000 rods, 30 taps, the
card 3 mm above their faces; `Filings.stands`, `drag` > 1), the share of rods that would stand up or slide, and how far the farthest of
them lies from the nearest bar:

| | card 18 cm along the bars | 12 cm along them |
|---|---|---|
| one AlNiCo bar | 36 % (stand 35, slide 34), 33 mm | 35 % (34, 29), 30 mm |
| one ferrite bar | 16 % (16, 15), 23 mm | 18 % (18, 12), 23 mm |
| one NdFeB bar | 41 % (39, 39), 38 mm | 39 % (37, 35), 34 mm |
| two AlNiCo bars, 1–100 mm apart | 36–62 %, 41 mm | 24–70 %, 37 mm |
| two ferrite bars | 17–35 %, 29 mm | 10–35 %, 29 mm |
| two NdFeB bars | 38–71 %, 49 mm | 27–74 %, 41 mm |

The rods of the model lie still. So near the bars, and with two strong ones over most of the card, the picture is not what a real card
would show; a screen has to say so with its own point's share.

[error in earlier] An error of this step's own first version, found by its test: `scipy.special.ellipj` gives NaN or values beyond
±1 for a modulus nearer to 1 than 10⁻¹⁰ and an argument beyond a quarter period: a rod let go almost exactly across a strong
field. The amplitude is now computed by the complementary modulus.

[neutral] The prototype's leapfrog for spun rods (60 steps a hop) is unstable where w·h > 2, from about 50 mT on; no number of the design
uses it there.

## 6. Another machine

All inputs shaken by a few 10⁻¹⁵: J moves by 4·10⁻¹⁵ T, a force by 10⁻¹² N, a needle's rest by 1.3·10⁻¹⁰ rad and its whole trace by
1.4·10⁻⁹ rad, 1500 filings after 100 taps by 7·10⁻¹³ rad; no stop, no standing rod changes. The throws are PCG64's raw words,
which NumPy keeps the same. Compare angles to 10⁻⁶ rad and forces to 10⁻⁶ of themselves, never packed bytes: a value at the edge
between two steps of a quantised atlas may fall to either side.

## 7. Time (`emagc_timing.txt`, CPU seconds on a loaded host)

A bar 0.04 s, two pole to pole 0.2 s, their force 0.04 s; a whole point of “Magnets” after 1 mm with map, 1500 filings and 27 lines
1.8 s (`cells=(6, 12, 72)`: 3.4 s; the prototype 8.8 s with the picture drawn from an eighth of the cells). The needle: 288 runs with 2400
places 16 s, 256 runs 14 s, at most 0.3 s each (the prototype 0.1–2.7 s). 1500 filings, 100 taps: 0.09 s. Two bars askew,
without a mirror plane: 5.5 s. A busier host takes up to 1.8 times that. The processing changed nothing here: the reviewed and the processed modules,
run by turns on one host, take 1.7 and 1.8 s for that point, 6.0 and 5.3 s with the finer cells, 9.7 and 9.1 s for the bars askew.
