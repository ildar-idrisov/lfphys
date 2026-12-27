# Internal review: AB3 engine step E-MAG-B (iron, the magnets' and irons' data, the instruments of S29 and S30), 2026-12-26

**Status: awaiting processing.** Reviewer: an independent internal session (subagent), not the builder. Per
`reviews/README.md` the reviewer does not process, respond to or archive this review.

**Scope.** Only the difference between `ab3/base` and `ab3/emagb/snap`, as described in `ab3/emagb/final.md`: `core/em/magnetostatics.py`
(`PermanentMagnet`, `Cylinder`, `pull`, `B_at`, `h_edge`), `theories/models/iron_core.py` (`GappedCore`, `LD_GAP_PULL`), `core/data_alloys.py` (Alnico 5, ferrite Y30),
`instruments_magnetic.py` (new), the balances and the supply, `codes.py`, `ru.json`, `sources/magnets_2026-12-26.md`, the scripts `emagb_*` and the tests.
Hashes: `ab3/emagb/review/out/reviewed_files.sha256`. The snapshot's 4956 files are the same before and after the review.

**Method.** The reviewer's own code (`ab3/emagb/review/scripts/`, outputs in `../out/`): trilinear finite elements with Newton steps for the gapped
core, the magnets and S30's yoke; the play model and the circuit by bisection; the force of two cuboids by quadrature over their pole charges;
one-dimensional columns with exact answers; the makers' figures read again from their pixels. 52 mutants, none from the builder's list, on copies.
Docker, image `lfphys-viz`, at most 2 CPUs and 4 GB a container, containers `lf-ab3-r-emagb-*`. The whole engine suite was not run.

Counts: **error 2, should-fix 5, nit 7.** Mutants: **27 of 52 killed.**

## Findings

### E1 (error): `Solution.B_at` is silently wrong, up to 200 times, in every cell that a body's face divides
`core/em/magnetostatics.py`, `B_at` (`half`, `here`, `B = mu[:, None] * H`).
A body may fill half a cell (the octants), and every round body does so all over its surface. The edge through such a cell crosses both materials and carries
one H, mostly the air part's. `B_at` multiplies it by the µ of the point's octant, so the normal component is far too large on the iron side and far too small on the other.
Neither a refusal nor the docstring speaks of it («within a cell of an iron edge it is the grid's own first-order field»).
Evidence (`split_cells.py`, `split_more.py`):
- an iron ball Ø 20 mm, µ_r 1000, in 1 T: inside, B is 3 T everywhere. `B_at` gives up to 630 T (h 2 mm) and 605 T (h 1 mm); above 4.5 T at 10 % of the points inside at h 1 mm. It does not fall with h;
- a column whose iron slab ends in the middle of a 2 mm cell: B is one number along it (the grid's own is 1.055 of the exact one). `B_at` gives 1.79–2.10 of the exact on the iron side and 0.007–0.32 on the air side of that cell;
- a disc magnet with its pole face in the middle of a 1 mm cell: 2.0–2.3 times the exact B before the face, −0.14 times (the wrong sign) 0.2 mm beyond it. `PermanentMagnet` says that planes «should be grid planes», but accepts it.

With all faces on grid planes `B_at` is right (table below), and round magnets with µ_rec ≈ 1.05 are hardly touched at their sides, so S29's and S30's cuboids and discs are safe if their planes are given to `axis`. Mutants 8 and 9 live because no test puts a point into such a cell.
Fix: in a cell whose two halves along a component differ, take that component from the flux of the edge over its whole dual face (`cell_B` does this in effect: 1.055 throughout the column), or refuse such points with a code; a test with the column.

### E2 (error): «no curve is printed» is false: both Eclipse sheets print one, and the ferrite's contradicts the assumed µ_rec
`core/data_alloys.py`, the comments at `ALNICO5_SINTERED` and `FERRITE_Y30`, `DATASETS["ferrite_y30"]["validity"]` (shown to users, EN and RU); `sources/magnets_2026-12-26.md` §3 lists the shapes as assumed.
Page 1 of the two PDFs already cited (sha256 144bd390…, ac9ec4ee…) has a figure of the second quadrant at several temperatures (ferrite: «Example of a BH curve»). No grade is named on either; at +20 °C the ferrite's agrees with C5.
Read at 600 dpi (`read_eclipse.py`, `eclipse_alnico.py`):
- ferrite: B_r 0.381 T, H_cB 196, H_cJ 202 kA/m (the row C5: 0.380, 191, 199). The straight part has µ_rec 1.060 (normal curve) and 1.065 (intrinsic), not 1.1. The printed (BH)max says the same without the figure: B_r²/(4µ₀(BH)max) = 1.064 (C5), 1.048 and 1.061 (Y30's ends). With 1.1 the stored curves' (BH)max are 26.1, 24.8, 28.9 kJ/m³ for the printed 27.0, 26.0, 30.0; with 1.06 they are 27.1, 25.7, 30.0. B at −172 kA/m rises from 0.142 to 0.151 T;
- Alnico 5: B_r 1.237 T, H_cB 51.8 kA/m, (BH)max 36.4 kJ/m³, much less square than Arnold's: 0.792, 0.902, 1.033 T at −45, −40, −30 kA/m against 0.958, 1.064, 1.149. Scaled to the sintered row it gives 31.4 kJ/m³ (printed 34; Arnold's scaled 37.7). So the two shapes bracket the printed value, and the scaled cast curve alone, now the band's only end, is too narrow a band for the school bar.

Effect on S29: about +1 % in the ferrite's force at 10 mm; more in how far a ferrite or a bar is weakened. Fix: µ_rec 1.06 (band 1.05–1.1) with the figure as its source, the Alnico example as points and as the band's lower shape, the texts in both languages and the record corrected.

### S1 (should-fix): overlapping magnets are accepted and get a wrong moment
`Magnetostatics._remanence`. A later magnet takes the octants of an earlier one, and the earlier one's remanence is then scaled up to its full volume.
Evidence (`engine_magnets.py`): a cuboid and a second equal one over its upper half: `magnet_scale` [2.0, 1.0], moment 9.549 A m² (the body that is there: 6.366), B 15 mm before the pole 138.8 instead of 108.8 mT (+28 %).
Only a complete overlap is refused. Fix: refuse when a magnet has lost octants to another; a test.

### S2 (should-fix): a Hall probe does not read zero after «Compensation»
`instruments_magnetic.py`, `compensate`, `read`. The docstrings: c is «the whole reading at that moment», «Take the present reading as zero (LD's «0» button)». The code leaves the zero error e_z in:
the same field read again at once gives, for serials 1–8, 0.045, −0.020, −0.025, 0.000, 0.030, −0.015, 0.040, 0.050 mT on ±10 mT and up to ∓4.5 mT on ±1000 mT (`instruments.py`). That is up to ten digits, and 5 % of S29's 0.924 mT.
A test holds the present behaviour (mutant 40). Fix: take e_z off too, or decide that the maker's 0.5 % remains after the button and say so in the docstrings, `ABOUT` and on S29's screen.

### S3 (should-fix): the current at which the yoke falls has no band, although it depends more on the unknown path than the pull does
`GappedCore.release`; final.md (l1) and `sources/magnets_2026-12-26.md` give a band for the pull only.
Between the ends of `LD_PATH_BAND` (`own_gapped.py --releases`, own model and `release` agree to all digits): contact −51.55 … −70.51 mA (default −60.43), through 0.1 mm of paper −12.42 … −31.30 mA (default −21.27).
At contact without a current `pull_band` closes to 200 … 200 N and so suggests certainty. S29 prints 60 and 22 mA. Fix: `release_band(weight)` beside `pull_band`, a sentence in (l1), the band on S29's screen.

### S4 (should-fix): the tests do not see several documented behaviours; µ_rec in the solver is the largest hole
25 of 52 mutants survive. In all these places the code itself was found right by other means, apart from E1. Worth a test each:
- **µ_rec ignored in the solver (21).** The only solver test with µ_rec ≠ 1 compares the solver with itself. The correction of the design («by octants +0.08 %») is thus untested. Exact and cheap: a column with a magnet, B = B_r/(1 + µ_rec L_air/L_m); the code meets it to 10⁻¹⁴ for 1.05, 1.1, 3.7 (`column_mu.py`);
- `pull` accepts a layer partly of iron (2); a plane on a grid plane takes the layer before (0);
- `B_at`: mirror planes that are not at 0 or are upper ones (3, 4; LD's own plane is at z = 20 mm); a `Cylinder` off the axis with its two coordinates exchanged (17); points in a halved cell (8, 9: E1);
- `GappedCore`: `path` and `pull_band` lose the changes of the gap (23, 24), the band's upper end (25), `release` of a core magnetised the other way (28), `extrapolated` (29), k at a negative B (36), k for a foreign path length (35);
- Hall compensation up to 1000 mT on every range (42), the sign of the zero errors (41); a balance's tare with a force (45);
- the supply's 5 A limit at the front sockets (47); a point of the Alnico curve moved by 10 mT (48), the ferrite's temperature coefficients (49), the bar's sides (50).

### S5 (should-fix): N42's stored line runs past what its sheets guarantee, and the reason given is wrong
`magnet_curve`: «its knee lies beyond −955 kA/m, the printed minimum of H_cJ». At −H_cJ the polarisation is zero, so the knee lies *before* it. The stored line has J = 1.24 T at −955 kA/m and goes on to −985 kA/m, B = 0.
What the sheets do guarantee is H_cB ≥ 860 (supermagnete) and 870 kA/m (Eclipse). A user who takes −955 kA/m as the limit of the straight line gets no warning between about −870 and −955. S29's lowest H (−852 kA/m) is still inside.
Fix: end the guaranteed line at the printed least H_cB, correct the sentence, tell E-MAG-C.

### Nits
- **N1** `pull_band` of another frame with its own k silently runs LD's path lengths (A 4 cm², l 0.20 m: 3.77 … 4.52 N, the pull 4.52). «LD's core only» stands in the docstring; refuse it.
- **N2** `GappedCore`, «along any path of current and gap»: a gap opened at 1250 A from contact lies beyond the table at all five gaps (by 0.3–11 % in B); `pull` and `pull_band` are then refused. Loud and coded, but S29's reader can do exactly this: say it, or add a row.
- **N3** Edges: `demagnetise(gap=-1e-3)` is accepted (378 N at 100 A) and NaN gives `hysteresis.no_convergence`; `gap_factor(3e-3)` is a bare KeyError and its cached arrays can be overwritten; `Cylinder` with r < 0 is accepted; `HallProbe(serial=-1)` is a ValueError without a code.
- **N4** LD 726 890: Manson prints its 50 mV over 10–100 % of the load, so 2.8 mΩ, not 2.5. Its current regulation (100 mA) and meter (±0.2 % + 3 counts, ±0.34 A at 20 A) are not recorded; S30's bench at 20 A needs them.
- **N5** `emagb_read_alnico.py` names `ALNICO5_CAST["points"]`; the key is `demag`.
- **N6** final.md §3 does not say that 3B's swing ∫B dy comes out under the design's: 8.223 against 8.281 mT m at 1.5 mm, 8.264 against 8.310 at 1 mm. It is still rising (8.285 at 0.8 mm; by a straight line in h about 1 % more in the limit), so B_r fitted on the design's number moves by about as much. (l7) gives only the r.m.s. difference of two grids.
- **N7** A balance's display can never show «-0.00», but no test holds it (mutant 43); mutant 26 (`pull_band` without the present pull) changes nothing on the default path.

## What was confirmed

| item | check | result |
|---|---|---|
| `LD_GAP_PULL` | own finite elements, 0.1–5 mm, 500 and 1250 A | within 0.51 %; at 5 mm, 500 A with finer edges the table is 0.85 % high, as final.md says; the design's 5.9 N was its grid |
| k between and below the table's points | own finite elements, 0.1 mm at 15–700 A, 0.5 mm at 15–1050 A | within 0.94 % |
| `GappedCore` | own play model and bisection, 40 random paths of current and gap | B within 4.5·10⁻¹⁰ T; all pulls at contact, after switching off, and the falling/rising ratios of final.md §3 |
| magnet with µ_rec 3.7 | own finite elements | flux 104.64 µWb (0.15 mm edges), engine 104.70 (0.5 mm); the design's sheet was indeed first order |
| magnet with µ_rec in a column | exact | 10⁻¹⁴ |
| two N42 cuboids, 10 mm apart; shifted by 10 mm | own quadrature | 48.996 N, engine's limit 48.974; 37.925 and 37.927 N |
| `B_at` on grid planes | linear H on an uneven grid; LD's half model; an eighth with upper planes against the whole; steps along lines | 4·10⁻¹³; exact; 8·10⁻¹³ T; continuous |
| round magnet Ø 15 × 10 mm, points 0.5–2 mm either side of its side | charged discs | median 0.1–1.5 % at µ_rec 1; at 1.05 up to 3 %, half of it µ_rec itself |
| S30's yoke | own finite elements at six points | 0.3 % in the middle, 1.3 % at worst |
| S29's part 5: magnet, iron bar and coil 562 14, 10 mm | the API used as the screen will | 4.356 N and 1.281 N/A at 1.5 mm (design 4.36, 1.278); three planes agree within 0.2 % |
| old behaviour | own script against the base: seven field problems, the iron model, instruments, alloys, 2347 common texts | identical in every line; 65 texts added, 2 removed, none changed |
| data | downloaded pages and sheets | KERN, LD 726 890, 524 0382, 524 0381, 524 436, Manson, Arnold's row, Eclipse's rows and coefficients, EDU-7 and all sha256 prefixes agree; Arnold's 20 points within 0.7 mT and 0.03 kA/m of the reviewer's reading |
| the builder's tests | eight files of the step | 583 passed |

## Mutants

| part | killed | alive |
|---|---|---|
| `magnetostatics` (0–22) | 14 of 23 | 0, 2, 3, 4, 8, 9, 17, 18, 21 |
| `iron_core` (23–36) | 6 of 14 | 23, 24, 25, 26, 28, 29, 35, 36 |
| instruments (38–47) | 5 of 10 | 41, 42, 43, 45, 47 |
| `data_alloys` (48–52) | 2 of 5 | 48, 49, 50 |

Number 37 was not used. Each ran against the new tests of its own module, not the whole suite; 18 only weakens the default refinement in the gap. Lists: `ab3/emagb/review/out/mutants_rest_a.txt`, `mutants_b.txt`.

## Does the API serve S29 and S30?

**S29: yes.** Contact and five gaps, all coils up to 1250 A, any cycle within ±1250 A stays inside the table with its band (not a gap opened at full current: N2); the force of a magnet on an iron bar in a coil comes straight from
`pull`, less the lone magnet's own. Before its numbers are shown: the release band (S3), the probe's zero (S2), the ferrite's µ_rec and the Alnico band (E2).

**S30: yes, with one condition.** Yoke maps through `B_at` with mirror planes, round magnets with their moment kept, the balance and the 20 A supply are there. The condition: every plane of iron and every pole face on a grid plane, until E1 is mended;
a round iron part must not be read with `B_at` at all. Take the swing of 3B from refined edges (l7, N6), and the supply's current error into the budget (N4).
