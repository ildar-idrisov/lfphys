# Response to internal review R-F2: r12's axis crossings under the path mark (step F2 of RB1)

**Processed 2026-12-15** by step P-F2 of RB1, which neither wrote the review nor step F2 (`reviews/README.md`,
`AGENTS.md` §3 rule 6). Paths below are from the repository root; «r12» is `visualizations/r12_double_slit_2d/`.
Status tags as `AGENTS.md` §3 rule 11: [useful] / [neutral] / [weakens] / [error in earlier].

The reviewed files were unchanged when the processing began (their SHA-256 equal `reviewed_files.sha256`); the line
numbers the review quotes refer to those versions. Step F2's edits were never committed, so the statements withdrawn
below never reached a published README or test: the corrections replace F2's draft in the working tree, and the
[error in earlier] tags stand here and in `STATUS.md` V57 (c) (the text the integrator writes). The one published
statement corrected is r12's help line (finding 5).

Every number used in the new texts was read from the two independent computations, step F2's outputs and this
review's own (`out_r12_bench_small.json`, `out_r12_bench_preset.json`); where they differ in rounding, the unrounded
values decide (below, «Found while processing» P-c).

## How it was checked

- Docker image `lfphys-viz`, CPU (`LFPHYS_NO_GPU=1`), run as the user, `--cpuset-cpus 4-7 --cpus 4 --memory 8g`,
  containers `lf-rb1-pf2-*` stopped by name; the runs over 2 min under the build's shared lock with its gate. The tree:
  a `git archive` snapshot of HEAD 63f6e46 with the six files of this processing copied in (other steps' uncommitted
  engine edits left out).
- `lfphys/tests/test_bohm_mark_axis.py`, `test_boundary.py`, `test_licences.py`: **49 passed** (6.5 s).
- `visualizations/tests/test_i18n.py`: the static tests **77 passed** (51 s); the dynamic test for r12
  (`test_every_text_a_world_sends_is_translated[r12_double_slit_2d]`): **1 passed**.
- r12's whole suite (`r12_double_slit_2d/tests`): **29 passed, 1 skipped** (the GPU comparison: no GPU in the
  container) in 728 s on 4 CPUs, the renamed test and `test_path_mark_lets_trajectories_cross_the_axis` (55 s) among
  them; the same counts as step F2's run.
- `lfphys/tests/test_bohm_mark_axis.py` also on the live tree (other steps' uncommitted engine edits in): 7 passed.
- `visualizations/site/readme.py --check`: passes (exit 0).

## Findings

| ID | sev. | decision | files | verified by |
|---|---|---|---|---|
| 1 | should-fix | fixed [error in earlier] | r12 `README.md`, `README.ru.md`; r12 `tests/test_r12_double_slit_2d.py` (docstring); the STATUS text | the identity (below); σ_y pair = the world's run to all printed digits in both computations |
| 2 | should-fix | fixed: (a) and (c) as proposed, (b) by the first alternative [error in earlier] | r12 READMEs (the bullet, the Tests sentence); r12 tests (module docstring, two test docstrings, the new test's name and two local names) | numbers against both computations (below) |
| 3 | should-fix | fixed [error in earlier] | r12 READMEs | text |
| 4 | should-fix | fixed | r12 READMEs (the bullet, the Tests sentence); r12 tests (the observer test's docstring) | `viz.py` `_hamiltonian`: the same `b` for both marks; the world's `observer` run = `mark180` (12 of 600, all from B; F2 and R-F2) |
| 5 | should-fix | fixed now (the help line changed in both languages) [error in earlier] | r12 `web/view.js` (the msgid), `locales/ru.json` (key and translation) | i18n tests (above); r12's suite; `node --check` of `view.js` |
| 6 | nit | fixed | `lfphys/tests/test_bohm_mark_axis.py` (docstrings) | text; the algebra (below); 7 passed |
| 7 | nit | fixed | `lfphys/tests/test_bohm_mark_axis.py` (`ahead`, `behind`; docstrings) | the same values: 7 passed |
| 8 | nit | fixed | r12 tests (docstring) | text |
| 9 | nit | fixed | r12 READMEs | text |
| 10 | nit | fixed | r12 READMEs | text |

### 1. «b = b₀e_y commutes with H» — fixed [error in earlier]

The coupling b₀ f_B(r) σ_y does not commute with the kinetic energy where f_B varies; what the decomposition uses is
that σ_y commutes with H, because the field keeps one direction everywhere (`viz.py` `_hamiltonian` sets only
`b[1]`, for the spin mark and the observer alike; nothing else in H acts on the spin). The README bullet now reads «The
field keeps one direction, e_y, so σ_y commutes with H and the wave is exactly the sum of two scalar waves, its σ_y
components» / «Поле везде направлено вдоль e_y, поэтому σ_y коммутирует с H и волна в точности равна сумме двух
скалярных волн — своих σ_y-компонент»; the new r12 test's docstring says the same; the STATUS texts for V57 (c) and
V26 (the integrator writes them) are corrected likewise. The conclusion was not affected: the σ_y pair reproduces the
world's crossing measure (2.6179·10⁻²), visibility and net flow to all printed digits in F2's and in this review's
computation.

### 2. The «ideal mark» keeps more interference than r12's mark and kicks the wave — fixed [error in earlier]

(a) The bullet calls the state a **mirror-symmetric mark** and gives its own leakage: «This mark disturbs the wave
too: its sharp edge (0.2 λ) kicks the two σ_y components sideways in opposite directions and leaves a visibility of
0.19 at 180° in the tests' geometry (0.24 in the presets'), more than this world's mark's 0.14 (0.20).» It then adds
the two like-for-like references, both with the crossing measure at round-off: the same field in both slits with
opposite signs (visibility 0.136 against r12's 0.139 in the tests' geometry, 0.068 against 0.200 in the presets') and
an exact which-path mark (the wave's spin-up part meets only slit A open, its spin-down part only slit B; visibility
0.002), and, from the review's §5 note, the converse: a barrier or a well in slit B alone, without spin, lets
trajectories cross with the fringes nearly kept (0.89 and 0.81 against 0.87 unmarked). The bullet now opens with the
reading these support: «a crossing signals a broken mirror symmetry, not lost interference». The sentence «also at
180°, where the two halves' spin states are orthogonal» is gone. The Tests sentence says «a mirror-symmetric 180°
mark».

(b) The new r12 test's docstring says «mirror-symmetric», states the mark's edge kick and its visibility 0.19 against
r12's 0.14, and gives the symmetric field's 0.136. The test is renamed
`test_a_mirror_symmetric_mark_lets_no_trajectory_cross_and_the_field_in_slit_b_does` and its locals `ideal`,
`c_ideal` are `mirror`, `c_mirror` (behaviour unchanged). The alternative, a fourth case (the one-slit pair) in the
r12 test, was not taken: this processing changes texts only, and the fringe-free case is covered at the engine level
(`test_bohm_mark_axis.py`, exact orthogonal parts).

(c) «ideal» stays only for the engine test's exact two-part states (its `ideal` control).

Numbers: the mirror-symmetric mark's visibility 0.1902 / 0.2400 (F2 `s4_vis_*.json`, `s2_test.txt`,
`s2_preset_180A.txt`; R-F2 0.19023 / 0.24002); the symmetric field 0.13605 / 0.06846 (both); r12's mark 0.13949 /
0.19967 (both); the one-slit pair 0.00222 (R-F2's coherent run; F2's sum of the one-slit patterns, the same value); the
scalar barrier and well 0.88997 and 0.80658, crossing measures 0.0178 and 0.0483 (both).

### 3. «the rest is the change of the waves' transverse shape» — fixed [error in earlier]

The last sentence now reads «A model that gives slit B's wave only the measured turn, common phase, amplitudes and
delays gives a crossing measure about half of the computed one in the tests' geometry and 0.4 of it in the presets';
the rest is attributed, by elimination, to the change of the waves' transverse shape (the mode content above; not
modelled separately).» (RU: «…даёт меру пересечений около половины вычисленной… остальное приписано, методом
исключения, изменению поперечной формы волн (состав мод выше; отдельно не моделировалось).») The same qualifier is in
the STATUS text.

### 4. The observer's crossings have the same cause — fixed

The bullet adds «The observer (the path detector at slit B) uses the same coupling on the detector's two states: the
particle's wave in slit B meets the same barrier and well, and its trajectories cross for the same reason — in this
sense this world's detector is not an ideal which-path detector.» (RU accordingly). The Tests sentence says «(⁴He: the
fringes go, trajectories cross the axis, as under the spin's field)». The docstring of
`test_observer_at_slit_b_marks_the_path_of_a_particle_without_spin` adds «and trajectories cross the axis, as under
the spin's field: the same coupling acts on the particle's wave in slit B (STATUS V57 (c))». Checked in `viz.py`:
`self.spinor` is true for both marks and `_hamiltonian` builds the same `b[1] = b₀ f_B` for both.

### 5. The world's help line — fixed now [error in earlier]

The integrator accepted the re-keying (this batch's engine change re-keys every world's recordings anyway), so the
line is changed instead of tracked. In `web/view.js` (the msgid of the help's second paragraph; the key structure
unchanged: one `t("…")` call, its English text the key) the end «In a symmetric set-up the trajectories do not cross
the axis; with a path mark they do.» is now «In a symmetric set-up the trajectories do not cross the axis. Under this
world's path mark some do: the mark's coupling in slit B (the field acting on the spin, or the observer's) also
changes the particle's wave there, so slit B's wave is no longer the mirror image of slit A's. An exact which-path
mark acting on the spin (or the detector) alone would keep every trajectory on its side.» In `locales/ru.json` the old
entry is replaced by the new key with «…При симметричной установке траектории не пересекают ось. При метке пути этого
мира некоторые пересекают: связь метки в щели B (поле, действующее на спин, или связь наблюдателя) меняет и саму
волну частицы в этой щели, так что волна щели B больше не зеркальное отражение волны щели A. Точная метка пути,
действующая только на спин (или только на детектор), оставила бы каждую траекторию на своей стороне.» (catalogue
written sorted, `indent=1`; only this entry changed). The last sentence holds for the guidance r12 uses (Bohm–Schiller–
Tiomno, `Grid.current` without the spin term): orthogonal marks have the real overlap 0. The frozen map of old
records (`player/legacy/ru-2026-11-12.json`) is left as it is. Consequence: `web/view.js` is in r12's code hash, so
r12's recordings and atlases are re-made at the next site build. The preset label of `mark180` and the checks' notes
(`no_crossing`, `visibility`) state no cause and stay, as the review says.

### 6. `n` used for two vectors — fixed

The module docstring and the docstring of `test_a_real_overlap_keeps_every_trajectory_on_its_side` call the swap map
U = u·σ, «u a unit vector bisecting their Bloch vectors, fixed by their relative phase when they are orthogonal», and
say Holland's term vanishes iff «u_y = 0, which for a turn about an axis perpendicular to the spin means a turn about
y». Checked: for |m_B⟩ = R_n(θ)|↑⟩ with n = (cos φ, sin φ, 0), the bisector has u_y ∝ −sin θ cos φ, and at θ = 180°
U|↑⟩ = |m_B⟩ gives u = (sin φ, −cos φ, 0); in both cases u_y = 0 iff n = ±y, which is the code's `holland_free`.

### 7. `later` and `earlier` swapped — fixed

Multiplying the Fourier transform by exp(−iks/2) gives φ(z − s/2), the wave moved ahead; the variables are now
`ahead` (with the comment `phi_B(z - shift/2)`) and `behind`, and `two_parts`' docstring says the +y component is
ahead. The values are unchanged (7 passed).

### 8. A seed-dependent count — fixed

«(here 12 of 600, from slit B)» → «(a few per cent of the particles, nearly all from slit B)» (F2: 12, 17, 13 of 600
for seeds 1–3, all from B; 144 of 145 from B with 6000 particles).

### 9. The condition fits two uniform parts — fixed

The bullet reads «…so that the wave at −x is the mirror image of the wave at x up to one spin rotation (for two
uniform parts: a real overlap cos(θ/2))…», and «at every θ» is replaced by «at 90° and 180° in both geometries below
(the statement, derived for every θ, its conditions and counter-examples: `lfphys/tests/test_bohm_mark_axis.py`)».

### 10. The presets' sub-bullet — fixed

«the transmissions stay within 1.5 % of the unmarked one» / «прохождения отличаются от прохождения без метки не больше
чем на 1,5 %»; «a third of the barrier component's wave is reshaped (no longer along the unmarked wave), and the
component leaves narrower and 0.85 λ later»; and «Each component's side effects alone (the other component's kept
ideal) give crossing measures of similar size with opposite net flows; together they partly cancel, and the crossings
run both ways» (F2's hybrids: 1.32·10⁻² with N +3.7·10⁻³ and 8.6·10⁻³ with N −3.4·10⁻³, together 5.36·10⁻³ with
N ≈ 0; not reproduced by this review, so under the bullet's general qualifier, below).

## Found while processing

- **P-a** [error in earlier, minor] `test_a_real_overlap_keeps_every_trajectory_on_its_side` said a turn about another
  axis perpendicular to the spin «leaves s_y even in x». With U = u·σ, U†σ_yU = 2u_y(u·σ) − σ_y: for 180° about x
  (u = −y) s_y is even, but for 90° about x (u = (0, −1, 1)/√2) U†σ_yU = −σ_z, so s_y(x) = −s_z(−x), neither even nor
  odd. Now «s_y is not odd in x», as the module docstring had it. Assertions unchanged.
- **P-b** [error in earlier, minor] The controls' docstring said part B's σ_y components are displaced «by −+0.25»;
  in the code the +y component moves ahead by +0.25. Now «by ±0.25 (the +y one ahead; a field region crossed by the
  beam delays its components by different amounts)».
- **P-c** [error in earlier, minor] The review's proposed texts give the visibilities 0.140 and 0.069, read from
  4-digit outputs (0.1395, 0.0685); the unrounded values are 0.13949 and 0.06846 (both computations), so the texts
  say 0.139 and 0.068.
- **P-d** [useful] The bullet's qualifier «every number a hypothesis until reviewed» is replaced by what this review
  reproduced and what stays a hypothesis (rule 11): «reproduced by an independent review, R-F2: the crossing measures
  and visibilities at 180° in both geometries and at 90° in the tests', slit B's transmissions there and the
  channel's levels; the other numbers are hypotheses until reproduced» (the Bohm counts, the waves' widths and delays,
  the turn measured behind slit B, the presets' transmissions, the plate-thickness scan at w = 2, 3 λ, the
  single-mode model and the hybrids).

## The review's notes for the processing (§5)

- The `ab` preset as a check (Φ₀/2: 0 of 600 cross, Φ₀/4: 6): **deferred** → `STATUS.md` V57 (c), optional for the
  next change of r12's `viz.py`. This processing changes texts only; a new check of the world (`no_crossing` at
  half-integer Φ/Φ₀) needs its own test and review. [useful]
- «crossings measure the broken mirror symmetry, not lost interference»: **taken** into the bullet's first sentence,
  with the scalar barrier and well as its evidence (finding 2).
- The plate-thickness scan is a correlation and is worded as one; the horizon of C at large w: **for R08's design**
  (STATUS V57 (c): report C at a stated horizon).
- V26's 0.66 and 206° stay hypotheses in the V26 text (not reproduced here). [neutral]

## Texts for the shared files

`STATUS.md` is not written by this step; the replacement text for V57 (c) and the addition to V26 (a), corrected per
findings 1–4 and 9, are in the build's notes and are written by the integrator.
