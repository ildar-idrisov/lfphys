# Review R-F2 (internal, RB1): r12's axis crossings under the path mark — step F2's conclusion and edits

**Status: awaiting processing.** Delivered 2026-12-15 by an independent subagent (review R-F2) that did not write
step F2 and did not take part in it. Rules: `../README.md` (rules for reviewers), `../../AGENTS.md` §3. Nothing outside
this folder was edited; no `RESPONSE.md` is written here.

## Scope

Only the new parts of step F2 (`AGENTS.md` §1, 2026-11-28: reviews of what is new):

* the new `lfphys/tests/test_bohm_mark_axis.py`;
* in `visualizations/r12_double_slit_2d/tests/test_r12_double_slit_2d.py`: the module docstring, the docstring of
  `test_path_mark_lets_trajectories_cross_the_axis`, the new `_axis_crossings` and
  `test_an_ideal_mark_lets_no_trajectory_cross_and_the_field_in_slit_b_does`;
* `visualizations/r12_double_slit_2d/README.md` and `README.ru.md`: the new bullet «Why Bohm trajectories cross the
  axis under the mark» and the Tests sentence;
* the claim behind them (F2's notes `lfphys-work/rb1/f2/final.md`, `progress.md`; design
  `lfphys/sources/explore_RB1_2026-12-14_design.md` §0 item 2 (ii), §2.2 (vi); `STATUS.md` V57 (c), V26), and whether
  anything else in r12 still states the wrong cause.

The reviewed files are the working-tree versions of 2026-12-15 ~15:00, fixed by their SHA-256 in
`reviewed_files.sha256`. F2's scripts were read only to see what F2 computed; every number below comes from this
folder's own scripts.

## Environment

Docker image `lfphys-viz` (CPU, `LFPHYS_NO_GPU=1`), `--cpuset-cpus 4-7 --cpus 4 --memory 8g`, containers
`lf-rb1-rf2-*` (`drun.sh`). The repository read-only from a snapshot outside it (`git archive HEAD` of 63f6e46 plus
F2's four files above, in the build's work folder `rf2/snap`), and once from the live working tree (other steps'
uncommitted engine edits included). Runs over 2 min under the build's shared lock with its gate (`heavy.sh`).

Reproduce (from this folder; TREE = the snapshot): `./drun.sh x TREE python -I /rev/check_symmetry_theorem.py --out
/rev/out_symmetry_theorem.json`; `./drun.sh x TREE python -I /rev/check_r12_bench.py --bohm --out
/rev/out_r12_bench_small.json`; `HEAVY_LOCK=… ./heavy.sh ./drun.sh x TREE python -I /rev/check_r12_bench.py --geometry
preset --runs r12_mark180,ideal180_half_packet,symmetric_field_180 --no-spectral --out /rev/out_r12_bench_preset.json`;
`--runs modes`, `--set w=4 --runs r12_mark180,ideal180_half_packet`, `--runs none --ab 0.5` (0.25),
`--runs none --bohm-only observer` for the other outputs.

| script | output | what |
|---|---|---|
| `check_symmetry_theorem.py` | `out_symmetry_theorem.{txt,json}` | the statement's conditions on a mirror-symmetric two-part bench built independently of the engine test (§1) |
| `check_r12_bench.py` | `out_r12_bench_small.{txt,json}` (all runs and the world's own `mark180` Bohm run, tests' geometry; made by an earlier version of the script whose channel-mode box reached slit A's edge and so listed a spurious level 1.184 in every mode row — the corrected levels are `out_modes_small.*`; the other code paths are unchanged, `--bohm` now also runs `observer`), `out_r12_bench_preset.{txt,json}` (presets' geometry), `out_modes_small.*`, `out_modes_preset.*`, `out_w4_small.*`, `out_ab05.*`, `out_ab025.*`, `out_observer.*` | F2's numbers re-computed on r12's own bench, two derivatives for j_x (§2) |
| — | `out_engine_test_snapshot.txt`, `out_r12_tests_snapshot.txt`, `out_tests_live_tree.txt`, `out_licences_boundary_snapshot.txt` | F2's tests run on the snapshot and on the live tree; `test_licences.py` and `test_boundary.py` with the new file (42 passed) (§3) |

## Verdict

**F2's reading holds and its key numbers reproduce** [useful]. On r12's own bench, with an independent implementation
(the current across x = 0 also by a spectral x-derivative), the crossing measure C = ∫dt∫|j_x(0, z, t)| dz is 2.6179·10⁻²
under r12's 180° mark in the tests' geometry and 5.3586·10⁻³ in the presets' (F2's values to all digits), and
round-off (≤ 1·10⁻¹⁵ and ≤ 5·10⁻¹⁵) under every mirror-symmetric mark, including two states F2 did not use or report
the visibility of: an exact which-path mark with no interference left (visibility 0.0022) and the same field in both
slits (visibility 0.136, equal to r12's 0.1395; presets' 0.069). The σ_y decomposition reproduces the world's measure to all printed digits; slit B's
barrier and well give 0.9972 and 1.3949 of the unmarked transmission; the channel levels agree with F2's to 10⁻³
by a different method. r12's own `ab` run adds an independent confirmation from the world itself: at Φ₀/2 (a real
overlap −1) none of 600 Bohm particles crosses the axis, at Φ₀/4 (a complex overlap, no path mark) six do. The one-line
derivation is right under the conditions stated in §1; F2's tests test what they claim, with margins of 10⁵ (vanishing
cases) and 2.5–580 (non-vanishing cases) — robust across CPUs.

The findings are about the texts: a false sentence in the README («b commutes with H»), the «ideal mark» presented
without its own large residual visibility, an attribution by elimination stated as fact, the observer left out of the
explanation, and the world's help line that keeps the wrong generalisation while F2's STATUS text closes the item.
Counts: **0 error, 5 should-fix, 5 nit.**

## 1. The derivation and its exact conditions

**Statement.** Let P be the reflection x → −x and U a fixed (x-independent) unitary on the spin (or detector) space.
If (a) the Hamiltonian commutes with P ⊗ U at every moment — a spin-free H that is mirror symmetric (V, absorbers W
even in x) for any U; a spin-dependent b(r)·σ only if U (b(−x)·σ) U† = b(x)·σ — and (b) the initial state obeys
ψ(x, z) = U ψ(−x, z), then the same holds at all times, and on the axis ψ = Uψ, ∂_xψ = −U∂_xψ, so

ψ†∂_xψ = (Uψ)†(−U∂_xψ) = −ψ†∂_xψ = 0 on x = 0,

i.e. the Bohm–Schiller–Tiomno current (ħ/m) Im ψ†∂_xψ vanishes on the axis and the density is even. Holland's 2-D
current adds −(ħ/2m)∂_z s_y; on the axis s_y = ψ†U†σ_yUψ, which vanishes identically iff U†σ_yU = −σ_y.

**Two uniform parts** ψ = φ(x, z)|a⟩ + φ(−x, z)|b⟩ under a spin-free mirror-symmetric H: a U with U|b⟩ = |a⟩,
U|a⟩ = |b⟩ exists iff ⟨a|b⟩ is real (then U = u·σ, u the bisector of the two Bloch vectors); conversely
j_x(0, z) = −(2ħ/m) Im⟨a|b⟩ Re(φ*∂_xφ)(0, z), so a complex overlap makes trajectories cross. For |b⟩ = R_n(θ)|a⟩,
⟨a|b⟩ = cos(θ/2) − i sin(θ/2) n·s_a: real for every axis n ⊥ the incoming spin s_a, any θ. Holland's term vanishes
iff u_y = 0, i.e. (for n ⊥ z, θ ≠ 0) only for n = ±y. So, answering the questions put to this review:

* **Equal parts: yes** — the two parts must be mirror images of equal weight and equal shape, *including any relative
  path phase* (an Aharonov–Bohm phase multiplies the overlap by e^{2πiΦ/Φ₀}: real only at integer and half-integer
  Φ/Φ₀).
* **The guidance law: yes** — BST for every real overlap; Holland's only for turns about y (the axis along the slits).
  F2's correction of design §2.2 (vi) («Holland's spin term … vanishes on the axis too» for every axis ⊥ the spin) is
  right [error in earlier, as F2 says; minor: r12 and D-R02 turn about y].
* **The turn axis:** any axis ⊥ the incoming spin for BST; only y for Holland.
* **Not needed:** two uniform parts as such — an x-dependent turn θ·f(x) with f(−x) = 1 − f(x) of an even state (the
  mark the new r12 test uses) is covered by U = u·σ; a time dependence of H; absorbers (if even).

**Checks** (`check_symmetry_theorem.py`, odd grid 129 × 96, 220 steps; C_BST by the engine's plane difference and,
in brackets, by a spectral x-derivative):

| case | C_BST | C_Holland | density asymmetry |
|---|---|---|---|
| the engine test's real overlaps (0°, 60°, 180° about y; 90°, 180° about x; 130° about an axis in the xy-plane) | 4.9·10⁻¹⁶ – 8.0·10⁻¹⁶ | about y: ≤ 1.5·10⁻¹⁵; others 5.78·10⁻², 5.88·10⁻², 7.07·10⁻² | ≤ 2.0·10⁻¹⁴ |
| x-dependent (tanh) mark of the whole state, 90° and 120°, about y / about x (not in the engine test) | 5.3·10⁻¹⁶ – 5.9·10⁻¹⁶ | about y ≤ 1.5·10⁻¹⁵; about x 7.07·10⁻², 7.61·10⁻² | ≤ 1.5·10⁻¹⁴ |
| relative phase −1 on part B, no mark (overlap −1: a half flux quantum) | 8.3·10⁻¹⁶ | 8.3·10⁻¹⁶ | 1.6·10⁻¹⁴ |
| relative phase i on part B, no mark (a quarter quantum) | 4.14·10⁻² | 4.14·10⁻² | 0.79 |
| 90° about y, part B's mark times e^{0.3i} (complex overlap) | 8.64·10⁻³ | 1.69·10⁻² | 0.19 |
| real overlap, obstacle moved by 0.1 in x (H not mirror symmetric) | 1.11·10⁻² | 1.11·10⁻² | 0.31 |
| real overlap, part B 0.7 wide instead of 0.6 (equal weight, other shape) | 6.55·10⁻³ | 9.88·10⁻³ | 0.14 |
| 180° about y, weight of B 0.8 (the engine test's control) | 1.06·10⁻² | 1.06·10⁻² | 0.36 |
| fields b_y or b_x odd in x (H commutes with P ⊗ σ_z), spin up | 9.2·10⁻¹⁶, 9.1·10⁻¹⁶ | 1.0·10⁻¹⁵, 1.1·10⁻¹⁵ | ≤ 1.4·10⁻¹⁴ |
| field b_y only at x > 0 (as r12's field in slit B) | 1.76·10⁻² | 3.34·10⁻² | 0.47 |

The spectral and plane-difference values agree to < 10⁻³ relative wherever C is not round-off. [useful]

## 2. F2's numbers re-computed on r12's bench

`check_r12_bench.py` builds the world through the tests' `Harness` (its grid, plate, absorbers, packet, time step and
calibrated coupling) and evolves with the engine's split operator; j_x on x = 0 behind the plate (w/2 < z < z_L) by the
engine's plane difference (C) and by a spectral derivative (C_sp); the visibility by r12's own measure
(`apparatus.fringes` on the screen pattern, normalised as the world does). Horizons: the packet centre's arrival at the
screen (t_test, the new r12 test's) and the world's end estimate (t_full).

**Tests' geometry** (a 1.5, d 4, w 1, L 12, σx 3, σz 2, λ/5; grid 215 × 234; b₀ = 0.457 E₀ at 180°, 0.234 E₀ at 90°):

| run | C(t_test) | C(t_full) [C_sp] | net N (L→R / R→L) | C_Holland | V_F | on the screen | F2 |
|---|---|---|---|---|---|---|---|
| unmarked | 7.0·10⁻¹⁶ | 8.2·10⁻¹⁶ | — | — | 0.8747 | 0.2766 | 8.2e-16, 0.8745 |
| **r12's mark 180°** | 2.5723·10⁻² | **2.6179·10⁻²** [2.6196·10⁻²] | −2.259·10⁻² (1.79·10⁻³ / 2.44·10⁻²) | 2.5892·10⁻² | 0.1395 | 0.2979 | 0.026179, 0.025892, −0.022592, 0.1394; test 2.57e-2 |
| its σ_y pair (scalar waves under V ± b₀f_B) | 2.5723·10⁻² | 2.6179·10⁻² | −2.259·10⁻² | — | 0.1395 | 0.2979 | "to all printed digits" |
| r12's mark 90° | 1.1264·10⁻² | 1.1879·10⁻² | −8.56·10⁻³ | 1.1817·10⁻² | 0.5597 | 0.2917 | 0.011879, 0.5595 |
| «ideal» half-packet mark 180° (the new test's) | 8.6·10⁻¹⁶ | 9.8·10⁻¹⁶ | — | 1.2·10⁻¹⁵ | **0.1902** | **0.3457** | 1.0e-15; V_F 0.190 (F2 §4) |
| x-dependent ideal mark 90° (θ f(x), not F2's construction) | 6.4·10⁻¹⁶ | 7.6·10⁻¹⁶ | — | 1.1·10⁻¹⁵ | 0.5068 | 0.2972 | 7.4e-16 (F2's own 90° construction) |
| **one-slit pair** (spin up meets slit B closed, spin down slit A closed: an exact which-path mark) | 3.2·10⁻¹⁶ | 3.6·10⁻¹⁶ | — | — | **0.0022** | 0.1383 | (not run; F2's summed one-slit patterns read 0.0022) |
| **field in both slits, ±b₀(90°)** | 6.4·10⁻¹⁶ | 7.4·10⁻¹⁶ | — | 8.8·10⁻¹⁶ | **0.1360** | 0.3071 | 7.4e-16 (V_F not reported) |
| scalar barrier +b₀ in slit B, no spin | 1.636·10⁻² | 1.7801·10⁻² | −1.74·10⁻² | — | 0.8900 | 0.2764 | 1.78e-2, 0.89 |
| scalar well −b₀ in slit B, no spin | 4.651·10⁻² | 4.8296·10⁻² | −2.78·10⁻² | — | 0.8066 | 0.3193 | 4.83e-2, 0.81 |
| r12's mark 180°, w = 4λ (`out_w4_small`) | 1.571·10⁻³ | 4.0135·10⁻³ (2.5·10⁻³ of the norm left) | −2.06·10⁻³ | 4.20·10⁻³ | 0.0130 | 0.2735 | 4.1e-3 (run to norm 10⁻⁶) |

Slit B alone (slit A closed), probability through r12's mark plane: P₊/P₀ = **0.9972**, P₋/P₀ = **1.3949** (F2 0.997,
1.395). Slit B's transverse levels in the plate's middle plane (1-D finite differences, Richardson h → h/2; F2 used a
sinc-DVR), E⊥/E₀: unmarked 0.162, 0.571, 1.135; barrier +b₀ 0.606, 1.000, 1.543; well −b₀ −0.283, 0.140, 0.723
(F2: the same to 10⁻³; `out_modes_small.txt`). The world's own runs, 600 Bohm particles, seed 1:
`mark180` 12 crossers, all from slit B, 188 through the slits (`out_r12_bench_small.txt`); `observer` (⁴He, the
detector) the same 12, all from B, 188 through the slits, visibility check 0.1394 — identical to `mark180`
(`out_observer.txt`); `ab` at Φ₀/2 **0** crossers, at Φ₀/4 **6** (all from B) of 178 through the slits
(`out_ab05.txt`, `out_ab025.txt`).

**Presets' geometry** (a 2, d 8, w 2, L 50, σx 8, σz 5, λ/6; grid 745 × 664; b₀ = 0.2396 E₀ at 180°; heavy run,
`out_r12_bench_preset.txt`):

| run | C(t_test) | C(t_full) | net N (L→R / R→L) | C_Holland | V_F | on the screen | F2 |
|---|---|---|---|---|---|---|---|
| **r12's mark 180°** | 5.2173·10⁻³ | **5.3586·10⁻³** | +1.6·10⁻⁵ (2.687·10⁻³ / 2.671·10⁻³) | 5.4990·10⁻³ | 0.1997 | 0.1752 | 0.0053586, +1.6e-5, 0.0054990, 0.1997 |
| «ideal» half-packet mark 180° | 4.6·10⁻¹⁵ | 5.0·10⁻¹⁵ | — | 5.6·10⁻¹⁵ | **0.2400** | **0.2307** | 5.0e-15, V_F 0.240 |
| field in both slits, ±b₀(90°) | 3.2·10⁻¹⁵ | 3.5·10⁻¹⁵ | — | 3.6·10⁻¹⁵ | **0.0685** | 0.1759 | 3.4e-15, V_F 0.069 |

(Each run ~590 s on 4 CPUs; the spectral derivative was skipped here.) Here too the «ideal» mark keeps more
interference than r12's mark (0.240 against 0.200) and sends 1.32 times as much to the screen, while the field in both
slits fades the fringes further than r12's mark (0.069) and nothing crosses.

Slit B's transverse levels (`out_modes_preset.txt`), E⊥/E₀: unmarked 0.084, 0.318, 0.667, 1.107; barrier 0.323,
0.553, 0.897, 1.330; well −0.154, 0.083, 0.437, 0.883 (F2: the same to 10⁻³) — the barrier lifts the third level to
0.90 E₀, the well leaves it open (0.44).

All reproduced [useful]. Two observations F2's texts do not carry: the «ideal» mark is far from gentle on this bench
(finding 2), and two like-for-like references exist that make the README's first claim much stronger: the field in
both slits fades the fringes as much as r12's mark in the tests' geometry (0.136 against 0.1395) and more in the
presets' (0.069 against 0.200) without a single crossing, and the one-slit pair loses every fringe (0.0022) without a
crossing.

## 3. The tests

* `lfphys/tests/test_bohm_mark_axis.py`: **7 passed** in 3.3 s on the snapshot, and with the live tree's engine edits
  (`out_engine_test_snapshot.txt`, `out_tests_live_tree.txt`). It tests what its docstring states: the density's
  evenness and C_BST < 10⁻¹⁰ for every real overlap (actual ≤ 8·10⁻¹⁶, asymmetry ≤ 2·10⁻¹⁴: margins 10⁵ and 5·10³),
  Holland's < 10⁻¹⁰ for turns about y and > 10⁻⁴ otherwise (actual 0.058–0.071: margin ≥ 580), and the three
  controls > 10⁻⁴ (actual 2.3·10⁻³ – 2.9·10⁻²: margin ≥ 23). The vanishing is exact by symmetry on an odd grid; the
  only CPU dependence is round-off (unitary steps: it grows at most linearly), so the 10⁻¹⁰ bound holds on any CPU.
  The Holland term's sign and factor match the engine's `Grid.current(spin_term=True)` (ħ = m = 1).
* r12's new test: **passed** in 10.2 s (snapshot and live tree); C_ideal and C_both ~10⁻¹⁵ against 10⁻¹⁰, c_r12 =
  2.5723·10⁻² against > 10⁻²: robust. It uses the world's private `_packet` and `mark_cal` (acceptable in the world's
  own tests); its own propagator is forced to the CPU and the world's arrays are on the host, so it also runs on a
  GPU host. `test_path_mark_lets_trajectories_cross_the_axis` passed (62 s); its assertions are unchanged.
* Not run here: the whole r12 suite (F2: 29 passed, 1 skipped) — only docstrings and one new test changed in it.

## 4. Findings

### 1. [should-fix] «b = b₀e_y commutes with H» is false as written

**Where:** `README.md` and `README.ru.md` of r12, the new bullet («b = b₀e_y commutes with H, so the wave is exactly
the sum of two scalar waves» / «b = b₀e_y коммутирует с H, поэтому…»); the same in F2's proposed STATUS text («Its
field commutes with H») and `final.md` §2.

**Evidence:** the coupling is b₀ f_B(r) σ_y, a position-dependent term: it does not commute with the kinetic energy
([p², f_B] = −ħ²(∇²f_B + 2∇f_B·∇) ≠ 0 wherever f_B varies, i.e. at the channel's edges). What is true, and what the decomposition uses, is that **σ_y** commutes with H
because the field keeps one direction everywhere; then H is block-diagonal in σ_y's eigenbasis with the scalar
potentials V ± b₀f_B. The step's conclusion is right (the σ_y pair reproduces the world's C, V_F, N to all printed
digits, §2); only the sentence is wrong.

**Fix:** EN «The field keeps one direction, e_y, so σ_y commutes with H and the wave is exactly the sum of two scalar
waves, its σ_y components: …»; RU «Поле везде направлено вдоль e_y, поэтому σ_y коммутирует с H и волна в точности
равна сумме двух скалярных волн — своих σ_y-компонент: …». The same in the STATUS text.

### 2. [should-fix] The «ideal mark» keeps more interference than r12's own mark and kicks the wave; the README invites the opposite reading

**Where:** r12's README EN/RU, the new bullet («Not because the two parts of the wave no longer interfere. For an
ideal mark — … — the density stays even … also at 180°, where the two halves' spin states are orthogonal»), the Tests
sentence («an ideal 180° mark … lets none cross»); the new test's docstring («an ideal 180-degree mark … the two
halves' spin states are orthogonal»).

**Evidence:** on r12's bench this state reads **V_F = 0.1902** on r12's visibility measure — more leftover
interference than r12's own mark (0.1395); in the presets' geometry 0.2400 against 0.1997 — because the cut at x = 0
sends part of each half through the other slit (F2 found the same and retracted its first reading, `final.md` §4).
And it is not gentle: its 0.2 λ edge kicks the two σ_y components sideways in opposite directions
(±θ f′(0)/2 = ±θ/(4e) ≈ ±3.9 ≈ ±0.6 k₀ at x = 0 for θ = π), so the screen receives **0.3457** of the probability
against 0.2766 unmarked (+25 %; presets' geometry 0.2307 against 0.1752 under r12's mark), and its V_F depends on the
edge (0.19, 0.11, 0.03 for 0.2, 0.5, 1 λ, F2). Put right after «Not because the two parts no longer interfere», «also
at 180°, where the two halves' spin states are orthogonal» reads as «the fringes are gone and still nothing crosses» —
which on this bench is not what the state does. The fringe-free statement is the engine test's (exact two-part
states). The argument is in fact stronger with like-for-like references, both computed here on r12's bench (§2): the
**field in both slits** (±b₀(90°)) fades the fringes to V_F = **0.136**, as much as r12's mark (0.1395), with
C = 7.4·10⁻¹⁶ (presets' geometry: 0.069 against 0.200, C = 3.5·10⁻¹⁵); the **one-slit pair** (spin up meets slit B
closed, spin down slit A closed — an exact which-path mark) leaves V_F = **0.0022**, with C = 3.6·10⁻¹⁶.

**Fix:** (a) in the bullet, call the state what it is and give its visibility, e.g. EN «For a mirror-symmetric mark —
the spin of the packet's half x > 0 turned about y before the plate (its sharp edge also kicks the wave and leaves a
visibility of 0.19 here, more than this world's mark's 0.14) — …», and add one sentence: «The same field in both slits
with opposite signs fades the fringes as much as this world's mark (0.136 against 0.140 here; 0.069 against 0.200 in
the presets) and an exact
which-path mark (spin up meeting slit B closed, spin down slit A closed) leaves none (0.002): neither lets a trajectory
cross»; RU accordingly. (b) In the new test's docstring say «mirror-symmetric» instead of «ideal», or add the one-slit
pair as a fourth case (two scalar runs; C < 1e-10) so that the r12-level test also covers «fringes gone». (c) Keep
the word «ideal» for the engine test's exact parts.

### 3. [should-fix] «the rest is the change of the waves' transverse shape» is an attribution by elimination stated as fact

**Where:** r12's README EN/RU, last sentence of the bullet («A model that gives slit B's wave only the measured turn,
common phase, amplitudes and delays accounts for about half of the crossings …; the rest is the change of the waves'
transverse shape» / «…остальное — изменение поперечной формы волн»).

**Evidence:** C = ∫|j_x| is not additive over the side effects: F2's own build-up (`final.md` §2.3) is not monotonic
(+ common amplitude 8.4·10⁻³, then + spin-dependent amplitude 1.6·10⁻³, + common delay 9.2·10⁻³ in the tests'
geometry), so «the single-mode model gives 0.47 of C» does not mean «0.47 of the crossings are explained and the other
0.53 are the shape». The shape was not modelled; F2 tags this item [neutral] «attributed … by elimination (the mode
fluxes support it), not by a separate model» (`final.md` §9). The README drops that qualifier. Also «accounts for
about half of the crossings» should be «gives a crossing measure about half of the computed one».

**Fix:** EN «…gives a crossing measure about half of the computed one in the tests' geometry and 0.4 of it in the
presets'; the rest is attributed, by elimination, to the change of the waves' transverse shape (the mode content
above; not modelled separately).» RU «…даёт меру пересечений около половины вычисленной в геометрии тестов и 0,4 —
в геометрии сценариев; остальное приписано, методом исключения, изменению поперечной формы волн (состав мод выше;
отдельно не моделировалось).»

### 4. [should-fix] The observer's crossings have the same cause, but the explanation names only the spin's field

**Where:** r12's README EN/RU, the new bullet (it speaks of «this world's field», «b = b₀e_y»); the README's observer
results («⁴He: the fringes go, trajectories cross the axis»);
`test_observer_at_slit_b_marks_the_path_of_a_particle_without_spin` (asserts `crossed_axis > 0` for «the which-path detector … (Englert's two-level model)», no
cause).

**Evidence:** the observer is the same 2 × 2 coupling b₀ f_B(r) σ_y, acting on the detector's two states
(`viz.py` `_hamiltonian` builds the same b for `mark == "detector"`; the README already says «the same 2 × 2 coupling,
now on the detector's states»). So the particle's wave in slit B meets the same barrier and well, depending on the
detector's σ_y state; the world's own `observer` run gives the same 12 crossers of 600, all from slit B, as `mark180`
(§2). A reader of the bullet who then reads «a which-path detector (Englert's model) … trajectories cross the axis» is
led back to the reading F2 corrects: that a which-path detector as such makes trajectories cross.

**Fix:** one sentence in the bullet, EN «The observer (the path detector at slit B) uses the same coupling on the
detector's two states: the particle's wave in slit B meets the same barrier and well, and its trajectories cross for
the same reason — in this sense this world's detector is not an ideal which-path detector.» RU «Наблюдатель (детектор
пути у щели B) использует ту же связь на двух состояниях детектора: волна частицы в щели B встречает те же барьер и
яму, и её траектории пересекают ось по той же причине — в этом смысле детектор этого мира не идеальный детектор
пути.» And a clause in the observer test's docstring («… trajectories cross the axis, as under the spin's field: the
same coupling acts on the particle's wave in slit B»).

### 5. [should-fix] The world's help line keeps the wrong generalisation, and F2's STATUS text closes the item without it

**Where:** `visualizations/r12_double_slit_2d/web/view.js` (help, second paragraph) and `locales/ru.json`: «In a
symmetric set-up the trajectories do not cross the axis; with a path mark they do.»; F2's proposed text for STATUS
V57 (c) («**Closed for r12 pending review**»), `final.md` §7.

**Evidence:** with the step's own result, «with a path mark they do» is true of this world's mark and false of a path
mark as such (an exact which-path mark leaves every trajectory on its side, §2). F2 saw it, left it unchanged because
`web/view.js` is in the world's code hash (an edit re-keys r12's recordings), and put a suggested text in `final.md`
§4 — but the STATUS text F2 proposes does not record it and closes V57 (c) for r12. `AGENTS.md` rule 7 (one place for
problems) and rule 12 then leave a user-facing statement that contradicts the README with no tracked item. (The
`mark180` preset label «… the fringes almost fade, the trajectories cross the axis» states two observations of the
run, no cause; it may stay. The checks' notes — `no_crossing` «for a symmetric wave v_x = 0 on the axis», made only
for the symmetric set-up, and `visibility` — state no wrong cause.)

**Fix:** keep V57 (c) open for r12's help line until r12's next re-recording (or change it now if the integrator
accepts the re-recording), with the texts in both languages, e.g. EN «In a symmetric set-up the trajectories do not
cross the axis; under this world's path mark some do: its field (or the detector's coupling) in slit B changes the
waves, not only the spin — an exact which-path mark would keep them on their side.» RU «В симметричной установке
траектории не пересекают ось; при метке пути этого мира некоторые пересекают: её поле (или связь детектора) в щели B
меняет сами волны, а не только спин — точная метка пути оставила бы их на своей стороне.»

### 6. [nit] The engine test's docstring uses n for two different vectors

**Where:** `lfphys/tests/test_bohm_mark_axis.py`, module docstring and the docstring of
`test_a_real_overlap_keeps_every_trajectory_on_its_side` («the spin map U = n.sigma that swaps |m_A> and |m_B> …
(n_y = 0: a turn about y …)»).

**Evidence:** here n is the swap map's axis (the bisector of the two marks' Bloch vectors), while `turn(theta, axis)`
and the parametrisation use the rotation axis — for which a turn about y has n_y = 1. Read with the rotation axis in
mind, «n_y = 0: a turn about y» says the opposite. The code is right (`holland_free = abs(axis[0]) < 1e-12`).

**Fix:** «the spin map U = u.sigma that swaps the marks (u the bisector of their Bloch vectors) … vanishes iff U flips
s_y (u_y = 0, which for a turn about an axis perpendicular to the spin means a turn about y)».

### 7. [nit] `later` and `earlier` are swapped in `two_parts`

**Where:** `lfphys/tests/test_bohm_mark_axis.py`, `two_parts(shift=…)`.

**Evidence:** multiplying the Fourier transform by exp(−i k s/2) gives φ(z − s/2): the wave moved ahead along z (it
arrives earlier), but the variable is named `later`, and vice versa. The control is symmetric (±s/2), so the test is
unaffected.

**Fix:** swap the names (or call them `ahead`, `behind`).

### 8. [nit] A seed-dependent count in a docstring

**Where:** `test_path_mark_lets_trajectories_cross_the_axis` docstring: «(here 12 of 600, from slit B)».

**Evidence:** reproduced here (12, all from B, 188 through the slits, seed 1), but the count is not asserted and depends
on the seed and on round-off of the trajectories' error-controlled steps (F2: 12, 17, 13 for seeds 1–3); a later change
of the Bohm integrator would leave the docstring stale without a failing test.

**Fix:** «(about 2 % of the particles, from slit B)» or drop the number.

### 9. [nit] The README's condition fits two uniform parts, not the mark it describes

**Where:** r12's README EN/RU: «… turned about y before the plate, no field acting afterwards, so that the two parts'
spin states have the real overlap cos(θ/2) — …».

**Evidence:** the state used is a turn by θ·f(x) with a tanh edge across x = 0: inside the edge the spin turns
gradually, so there are no two uniform parts; what makes j_x(0) vanish is the mirror symmetry up to one spin
rotation (§1; my x-dependent marks at 90° and 120° about y and about x: C_BST ≤ 6·10⁻¹⁶). Also «at every θ» is backed
by the derivation and F2's 90° run, not by a test.

**Fix:** «… so that the wave at −x is the mirror image of the wave at x up to one spin rotation (for two uniform parts:
a real overlap cos(θ/2)) — …»; RU «… так что волна при −x — зеркальное отражение волны при x с точностью до одного
поворота спина (для двух однородных частей — вещественное перекрытие cos(θ/2)) — …».

### 10. [nit] Small wording differences and imprecisions in the presets' sub-bullet

**Where:** r12's README EN/RU, «The presets' geometry …».

**Evidence:** EN «the transmissions stay within 1.5 %» (of the unmarked one) — RU «прохождения различаются не больше
чем на 1,5 %» (differ — from what?), rule 13 asks for the same content. «a third of the barrier component's wave is
reshaped (no longer along the unmarked wave, narrower, 0.85 λ later)»: in F2's table «narrower» (rms width 0.85 against
1.09) and «0.85 λ later» (delay × v₀) are measured on the whole barrier component, not on the reshaped third.

The sub-bullet also tells only the barrier's story, while F2's hybrids for this geometry (`final.md` §2.3, not
reproduced here) give each component's side effect alone a similar size with opposite net flows (barrier as computed,
well ideal: 1.32·10⁻², N +3.7·10⁻³; the reverse: 8.6·10⁻³, N −3.4·10⁻³; together 5.36·10⁻³, N ≈ 0) — that, not the
barrier alone, is why «the crossings run both ways».

**Fix:** EN «the transmissions stay within 1.5 % of the unmarked one» / RU «прохождения отличаются от прохождения без
метки не больше чем на 1,5 %»; «… a third of the barrier component's wave is reshaped (no longer along the unmarked
wave), and the component leaves narrower and 0.85 λ later» / RU accordingly; and «… the two components' side effects
are of similar size with opposite net flows, which partly cancel: the crossings run both ways …» / RU «… побочные
действия двух компонент сравнимы и дают противоположные чистые потоки, которые частично гасят друг друга: пересечения
идут в обе стороны …».

## 5. Notes for the processing (no finding)

* **A consequence the world could check** [useful, optional]: by the same symmetry (overlap −1), r12's `ab` preset
  (Φ₀/2) keeps every trajectory on its side — the world's own run: 0 of 600, against 6 at Φ₀/4 (`out_ab05.txt`, `out_ab025.txt`). `_symmetric()` excludes any flux, so `no_crossing` is not made there although
  `symmetry_ab` is. Adding it at half-integer Φ/Φ₀ would turn the README's statement into a check of every `ab` run —
  for the next re-recording (viz.py is in the code hash).
* The scalar barrier and well alone in slit B (no spin) give 0.0178 and 0.0483 with V_F 0.89 and 0.81, and the AB
  quarter quantum 6 crossers with the fringes shifted, not faded (an AB phase marks no path): **crossings measure the broken mirror symmetry, not lost interference**.
  The README could say this in one clause; it is F2's §2.1 reading and the strongest single piece of evidence for the
  bullet's first sentence.
* The plate-thickness scan changes the bare double slit too (longer channels); the README's «the crossings fall with the
  side effects» is a correlation and is worded as one. My w = 4 λ run gives 4.0·10⁻³ at the world's end estimate with
  2.5·10⁻³ of the norm still in the window (F2 ran to 10⁻⁶: 4.1·10⁻³): late crossings matter at large w (C at t_test
  is only 1.6·10⁻³), so a future R08 screen should report C at a stated horizon.
* F2's STATUS text for V26: «the transmitted spin's Bloch vector is 0.66 long» and «turn 206°» are presets' numbers
  not reproduced here (F2's slit-B-alone cross-flux analysis); they are tagged hypothesis, which is right.
* `reviewed_files.sha256` fixes the reviewed versions; if the integrator changes the files before processing, the
  findings' line references may move.
