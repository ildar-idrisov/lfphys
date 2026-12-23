# Review R-S38: the school world S38 `s38_wave_optics` (AB4-b, step W38)

**Status: awaiting processing.**

- **Date:** 2026-12-22.
- **Reviewer:** an independent internal agent. It did not build any part of S38 or the AB4-b engine.
- **Object:** what is new or changed in the W38 snapshot against `adb7f43`:
  - `visualizations/s38_wave_optics/`, all of it;
  - `docs/images/s38_wave_optics.jpg`;
  - the S38 lines in `planned.json`, `news.json`, `posters.json`, `test_checkpoint.py`, `test_site_registry.py`,
    `pages.yml` and the generated root READMEs.
- **Not reviewed:** the AB4-b engine (`core.optics.rays`, `imaging`, `gratings`, `core.data_optics`). It was reviewed
  and processed in `reviews/archive/2026-12-22_internal_AB4-engine-*`. S38's use of it is reviewed (F7).
- **Files:** `reviewed_files.sha256` lists every reviewed file with its hash.

**Method.** I formed my view from the code, the READMEs and the design. Only then did I read the builder's report (its
proposed STATUS, PLAN and design texts are reviewed in F3 and F4).

**Scripts** (`scripts/`, Docker `lfphys-viz`, CPU only, 2 CPUs, `--memory 4g`):

- `s38_independent.py` uses this review's own formulas. It reads only *data* from the engine: HN38's k₁ and k₂,
  Rakić's Al index, and the ȳ fit. It does not use the engine's propagators, Fresnel, film or RCWA code. It computes:
  - the Gaussian beam, from its own q parameter;
  - the power through the slits, by erf;
  - the screen's field, by its own quadrature of the exact 2-D Rayleigh–Sommerfeld integral (scipy's Hankel function)
    and by the paraxial Fresnel integral;
  - the maxima, found on a dense grid and refined, with the counts at 0.3, 1 and 3 %;
  - the grating equation with the plate, and SCHOTT's Sellmeier for N-BK7;
  - the back face's Fresnel transmission, written out;
  - the thin-grating values;
  - a TE RCWA of its own for the one-layer lamellar profiles (Moharam et al. 1995's formulation);
  - water by the IAPWS R9-97 formula, written out, and Airy's closed form;
  - the polarisers by **Mueller** matrices (the world uses Jones and density matrices), and Planck written out.

  Output: `out/s38_independent.json`.
- `s38_world_probe.py` puts the world's functions beside those values: the world's slit numbers, the plate offset, the
  Al lines' s values against the own TE RCWA, the engine's windows against ±400, Brewster's plate at one angle, and a
  laser into an analyser. Output: `out/s38_world_probe.json`.
- `s38_mutants.py` runs 36 mutants on a **copy** of the repository. Output: `out/mutants.json`.
- The world's tests with the built atlas: `out/tests_with_atlas.log`.
- The browser tests: `out/browser_*.log`.

Severity counts: **1 error, 9 should-fix, 13 nits.**

---

## Errors

### E1. The «seen» rule in the code is not the rule the README and the drawer state, and the README's Young's numbers follow the code

**Where:**

- `engine/optics.py:160-162`: `find_peaks(..., prominence=...)`, then `seen = [p for p in mx if p[1] >= kit.SEEN and
  p[2] >= kit.SEEN]`;
- `engine/worlds.py:154`, the drawer: «rises as much above the dark beside it»;
- `README.md:118-119` and §1 «Young's slits»; `README.ru.md` at the same places; `locales/ru.json:134`;
- `tests/test_s38_wave_optics.py:91-97, 341`.

**What happens.** SciPy's *prominence* is the height above the **higher of the two lowest points reached on the way to
a higher peak**, or to the edge. For a weak maximum standing beside a still weaker one, that base lies beyond the weak
neighbour. It is not «the dark beside it».

**Evidence:** `out/s38_independent.json` `slits.diode_g1.00_L1`; my own RS quadrature agrees with the world's maxima to
< 1 µm. The diode at 1 m on the 1.00 mm pair (g/b = 5) has two weak maxima near the fifth fringe:

| maximum | height | rise above the minimum on its left |
|---|---|---|
| m = 5.46 | 1.72 % | 0.38 % |
| m = 6.06 | 1.74 % | 0.40 % |

The minimum between them is 1.34 % of the brightest point. The world counts the m = 6.06 maximum as seen. Its SciPy
prominence is 1.47 % (`out/s38_world_probe.json` `diode_d85_100_L1.seen_right`, the fifth entry at 3.85 mm). Under the
stated rule, it rises only 0.40 % above the dark beside it.

| | fringes seen on one side | λ from the last one seen |
|---|---|---|
| the stated rule | 8 (orders 1, 2, 3, 4, 7, 8, 12, 13) | **+62.4 %** |
| the code's rule | 9 | **+44.4 %** (as the README says) |

The README's other cases are the same under both rules:

| g | fringes | λ |
|---|---|---|
| 0.25 mm | 3 | +1.0 % |
| 0.50 mm | 5 | +20.4 % |
| 0.75 mm | 6 | +50.2 % |

Under the stated rule, 9 fringes and +44.3 % appear only at 1.5 and 2 m. At 1 m the README's figure is the code's
rule.

**Also affected.** The test docstring's «the fifth seen is the sixth» (`test_the_missing_orders_where_g_is_five_b`)
holds only for the code's rule. The builder's «at most 9 bright fringes per side reach 1 %» (final.md §2 item 4, the
proposed STATUS (w38b)) also rests on it.

**Fix.** Do one of the two:

1. Implement the stated rule: the rise above the higher of the two adjacent minima. Then re-record and update
   44.4 → 62.4 % and 9 → 8 in both READMEs, the test tables and the STATUS/design texts.
2. Restate the rule as the code has it. For example: «rises 1 % above the deepest dark between it and a brighter
   fringe». This is harder to explain to a school student.

Either way, F5 applies: the number depends on the threshold.

---

## Should-fix

### F1. README «the plate … moves the spot 0.11 mm in» is 0.15 mm

**Where:** `README.md:64`, `README.ru.md:64` («0,11 мм»), `tests/test_s38_wave_optics.py:143`, final.md §2 item 5.

**Evidence.**

- The world's own `x_on_screen`: 410.273 mm against L·tan θ = 410.425 mm, a shift of **0.152 mm**
  (`out/s38_world_probe.json` `g600_plate_shift_mm`).
- Closed form: t·(tan θ − tan θ_g) = 1 mm × (0.41043 − 0.25893) = 0.1515 mm.
- The +8.05 % that the same sentence quotes is consistent with 0.15 mm, not with 0.11 mm:
  1.0809 × (1 − 0.152/410.4) = 1.08050.

**Fix.** Write 0.15 mm (0,15 мм). Add it to `test_the_readme_s_numbers_are_the_bench_s`: the 0.11 was never checked.

### F2. The proposed STATUS (w38d) tags V59 (ac) «[error in earlier]», but V59 (ac) is correct

**Where:** final.md §2 item 9, §5.9 (w38d), §5.13 (6), §6 item 2.

**The physics is right.**

- On S38's bench the polariser comes first, so the crossed minimum is k₁k₂. My Mueller computation gives
  **0.002103 %**, the same as the world's (README «0.0021 %»).
- Without a polariser, the laser 100 : 1 straight into the real analyser gives a maximum of 74.43 % and a minimum of
  **0.747 %**. The minimum-to-maximum ratio is 1.004·10⁻², set by the laser's ratio (`out/s38_world_probe.json`
  `laser_analyser_only_pct`).

**The tag is wrong.** V59 (ac) and its source (`lfphys/sources/optics_data_2026-12-21.md` §8: «with the HN38-type
analyser the laser's own 1 % cross-polarised power, not the sheet's k₂, sets the minimum») are about the laser and an
**analyser**. That statement is true. W38 did not find an error in earlier work: it built a different set-up. The tag
should be [neutral] («V59 (ac) concerns the laser and an analyser; S38's polariser-first bench shows k₁k₂»).

**A related gap.** V59 (ac) was marked «at W38», but the world never shows it. Every Polarisers set-up puts a polariser
first. Yet a laser and one analyser is the commonest school Malus experiment. It is also a ready *wrong way* for Lab
part 3: «the laser taken as fully polarised» (minimum 0.75 %, not 0).

**Fix.**

- Re-tag the proposed texts.
- Add a set-up «the diode laser and an analyser» to «Polarisers» (one more point per sheet), or record this in STATUS
  as an open item of S38.

### F3. The proposed STATUS (w38b) and the design note (5) say «ten fringes cannot be counted on one side» [weakens]: the claim rests on the unbanded 1 % threshold and on counting on one side only

**Where:** final.md §2 item 4, §5.9 (w38b), §5.13 (5); the bench's instruments (`viz.py:209-215`) measure from the
centre to one side only.

**Evidence** (`out/s38_independent.json`, the diode on LD 469 85):

| threshold | fringes seen on one side, g = 1.00 mm |
|---|---|
| 0.3 % | 11 at 1 m, 12 at 1.5 m and 2 m |
| 1 % | 8 or 9 (see E1) |

AQA's required practical measures *across* several fringes. The usual way is a span that straddles the centre, from
−5 to +5. Counted that way, 1 % gives 16–18 fringes with the 1.00 mm pair.

The design's «over ten fringes» is therefore not weakened by the physics. It is weakened by the bench's one-sided
instruments and by the assumed eye.

**Fix.**

- Tag the item [neutral] and state its two conditions.
- Better: add a ruler reading across the centre, from fringe −n to +n. This is the AQA way. It also makes the
  missing-fringe way work as the design meant: a gap in a count across the centre.

### F4. «Seen» = 1 % has no band, and the Lab's «last fringe» numbers are threshold artefacts

**Where:** `engine/kit.py:110-112`; README §1 Lab part 2 («+1.0 %, +20.4 %, +50.2 % and +44.4 %»); §4 «“seen”: a fringe
of 1 %»; `viz.py:213` («a fringe too faint to see is not counted»).

**Evidence.** λ from the last fringe seen, the diode at 1 m (`out/s38_independent.json`; the rule as stated, see E1):

| g | at 0.3 % | at 1 % | at 3 % |
|---|---|---|---|
| 0.25 mm | +1.0 % | +1.0 % | −3.9 % |
| 0.50 mm | +14.6 % | +20.4 % | +31.7 % |
| 0.75 mm | +42.3 % | +50.2 % | +19.5 % |
| 1.00 mm | +18.1 % | +62.4 % | +75.2 % |

The sign is robust. The size is set by the assumed eye: for g = 0.75 mm the error falls when the threshold rises.

The brief's lessons from AB4-a name «assumed values without bands» as a typical finding.

**Fix.** In the drawer and the README, give the band, for example 0.3–3 % with its range of λ errors. Or present these
numbers as «with the eye counting down to 1 %; a sharper eye counts more, and the error changes».

### F5. Brewster's plate is set to a different angle for every wavelength of the lamp

**Where:** `engine/optics.py:424, 465, 496`: `th = math.atan(n)` inside the loop over wavelengths, in `polar_reading`,
`polar_closed` and `polar_reading_mono`.

**What happens.** A real plate stands at one angle. The world turns it to Brewster's angle for each wavelength:
56.85° at 400 nm, 56.63° at 550 nm, 56.54° at 700 nm. The drawn bench shows one angle (`glass_deg`, set at 550 nm for
the lamp: `worlds.py:511-513`).

**Evidence.** At one angle, set for 550 nm, the lamp's light behind an ideal analyser across s is
**7.6·10⁻⁶ %** of the incident light. The world gives 1.2·10⁻³¹, i.e. 0 (`out/s38_world_probe.json`
`brewster_one_angle_550_ideal_across_pct`). README «an ideal analyser
across it reads 0» holds only because of the per-wavelength angle.

The size is negligible next to anything a meter reads. But a set-up that cannot exist is computed to make a clean zero,
and the rules forbid that: «never drop a physical law for convenience»; «a drawn bench that differs from the computed
one».

**Fix.**

- Fix the plate's angle once: atan n at 550 nm for the lamp, at 635 nm for the laser.
- Say «at Brewster's angle for 550 nm, the analyser across reads 7.6·10⁻⁶ % (the other colours' Brewster angles differ
  by up to 0.2°)».
- Keep the closed-form check with that same fixed angle.

### F6. Engine use: the default window of orders is 10⁻² wrong for the aluminium lines in p light, and STATUS V59 (m) says «S38 is not affected»

This is an engine *documentation* gap that the world works around correctly.

**Where:** `engine/optics.py:235-241` (the world forces −80…80); `lfphys/lfphys/core/optics/gratings.py:403-406`
(`orders=None` → the propagating orders + `MARGIN`; it never widens on its own estimate); STATUS V59 (m) («S38 is not
affected (dielectric phase gratings, a lamellar amplitude grating)»).

**Evidence** (`out/s38_world_probe.json`, keys `lines_*_s` and `lines_*_p`): the largest |ΔT| over the orders −3…3, against a window
of ±400.

| grating, light | default window | its estimate | true error | true error at ±80 |
|---|---|---|---|---|
| 300 lines/mm, p | −27…27 | 1.01·10⁻² | **9.3·10⁻³** | 4.1·10⁻⁴ |
| 100 lines/mm, p | −43…43 | | 3.7·10⁻³ | **8.6·10⁻⁴** |
| 600 lines/mm, p | −23…23 | | 3.1·10⁻³ | 2.4·10⁻⁴ |
| s light, every period | | | 0.8–1.9·10⁻³ | ≤ 4.7·10⁻⁴ |

In s light my own TE RCWA (`scripts/s38_independent.py`, `rcwa_te_lamellar`) reproduces the world's Al-line values. For
example, 300 lines/mm T₁: 0.0982117 (own, ±80) against 0.0982117 (world) (`out/s38_world_probe.json`
`lines_*_own_te_80_vs_world_s`). So the world calls the engine correctly.

The builder's finding (final.md §2 item 7) is therefore right. It is a real engine gap, and V59 (m)'s «S38 is not
affected» is wrong for the default window.

Two smaller points:

- At ±80, the truncation *estimate* understates the true error for p light by 2–4×. With 1/N convergence, cutting the
  window to 3/4 sees only about a third of the remaining error. Example: 300 lines/mm, estimate 1.1·10⁻⁴, true error
  4.1·10⁻⁴.
- The README («the truncation estimate ≤ 6·10⁻⁴») and the test `test_the_metal_lines_window_is_wide_enough`
  (estimate < 10⁻³) check the estimate, not the error. The error reaches 8.6·10⁻⁴ at 100 lines/mm in p light. That is
  still inside `TOL_TRUNC` = 2·10⁻³.

**Fix.**

- STATUS V59 (m): «S38's lamellar aluminium lines in p light need ≥ ±80 orders (the default window leaves up to
  9·10⁻³)».
- The `gratings` validity: one line saying that the default margin is not a convergence criterion for metals.
- README §3: «a truncation estimate ≤ 6·10⁻⁴; against a ±400 window the change is ≤ 8.6·10⁻⁴».

### F7. Test gaps: the shown order powers and the drawn colours behind the sheets are not tested

**Where:** `tests/test_s38_wave_optics.py`. Mutants: `out/mutants.json`.

**Evidence.** 36 mutants; **25 killed, 11 survived**. One survivor, M10, is equivalent: the bench's angles mirrored
about the vertical, with sources and plate symmetric under the mirror. The ones that matter:

- **M06**: an order's power `P` taken as its s power only. `P` feeds `P0`, `P1`, the rays' brightness, `n_on` and the
  lamp's strip. Nothing tests `P`; only `Ts`, `Tp`, `Ps`, `Pp` and the spectrum's ends are tested.
- **M29**: the lamp's colour behind three sheets computed as behind two (`polar_reading_mono`).
- **M35**: the Watch's colour behind three sheets drawn as behind two.

Nothing tests `polar_colour`, though the README says «the light behind the analyser is drawn in its computed colour».

**Fix.** Add:

- `P == 0.5·(Ps + Pp)` for one order, and `P1` in a frame;
- one colour behind three sheets against `polar_colour` at a known angle, for example the hue at the middle sheet's
  45° against its 0°;
- one Watch frame's `rgb` at t = 13 s.

The nit survivors are listed under N5.

### F8. The polariser bench draws the glass plate as a sheet the light passes straight through, at 45°

**Where:** `web/view.js:341-344`, `drawPolar`. The plate is drawn rotated −45° on the straight beam line, and the light
is drawn continuing through it to the analyser. It is labelled «glass at 56.6°» (or 50°).

**What the world computes.** The light *reflected* by the plate at 56.6°: R_s/2, about 7.8 % of the unpolarised
lamp's light at Brewster's angle.

**Fix.** Draw the beam reflected at the computed angle, with the analyser on the reflected beam, as the brief's
«drawn bench = computed bench» lesson asks. At least, draw the plate at its angle and break the beam there.

### F9. The proposed RATE_KB comment and a few texts quote numbers the build does not have

**Where and what:**

- `visualizations/tests/test_site_registry.py:79`: «s38 «turning» 18 900 B / 480». The build's recording is 16 807 B
  (final.md §1 and §5.4: 0.035 kB a frame). The rate 0.06 is fine; the comment's figure is not the build's.
- `engine/optics.py:11`, docstring: «≤ 10⁻⁴ rad here». Over the Explore grid the coupling bound reaches 2.1·10⁻⁴ rad
  (`out/s38_world_probe.json` `coupling_max_rad_explore_grid`). The README and the drawer correctly say «below 3·10⁻⁴».

**Fix.** Correct the two figures.

---

## Nits

### N1. The He-Ne's power through the 1.00 mm pair: 0.6246 % (world) against 0.6262 % (closed form)

`engine/optics.py:170` integrates |U0|² = |b0|²·open². At each slit edge the open fraction is ½, so the edge sample
counts ¼ instead of ½. The closed form by erf gives 0.6262 %, which rounds to **0.63 %**. The README says 0.62 %; the
test's own docstring (`test_the_he_ne_s_narrow_beam_misses_the_wide_pair`) says 0.63 %.

Use `np.sum(|b0|²·open)` for the power fraction (the field keeps `open`), or say 0.63 %.

### N2. README «at 100 lines/mm and LD 469 98 the two agree within … (4–6 %)»

The Al lines at 100 lines/mm, T in the glass:

| order | s light | p light | scalar |
|---|---|---|---|
| T₀ | 0.2335 | 0.2384 | 0.25 |
| T₁ | 0.0971 | 0.0970 | 0.1013 |

T₀ in s light is 6.6 % below the scalar value. Write «4–7 %».

### N3. The Watch caption at 1.0 s («Parallel, the two real sheets pass 29.96 %»)

The caption shows while the analyser turns from 36° to 90° and the meter falls from about 19.6 % to 0. The figure is
the meter's reading at t = 0 (or 5 s).

`viz.py:385`: move the caption to `"at": 5.0` (the analyser at 180°, parallel again), or say «at the start».

### N4. Kirchhoff's model error is not stated per point

Design §6 row 7 asks for «scalar diffraction for LD's slits (b/λ ≥ 300, error stated per point)». The per-point check
is numerical: the angular spectrum against RS, with the *same* boundary values. The drawer states b/λ ≈ 315 but no
model error.

State an order of magnitude, about λ/b ≈ 3·10⁻³ of the field near the edges, or say that it is not estimated.

### N5. Mutant survivors of lesser weight

| mutant | what it changes | what does not test it |
|---|---|---|
| M15 | the orders kept on the screen | `n_on` |
| M23 | the lamp's slit image 4 mm | the strip |
| M24 | a laser line's drawn colour | `line_rgb` |
| M25 | the coupling bound 10× smaller | an info check |
| M26 | the spots' 1/cos²θ footprint | |
| M30 | trapped orders listed only up to +2 | |
| M31 | `R_back` showing the absorbed light | the readout `R_back` |

One assertion each would kill them.

### N6. `engine_modules` lists

- `SlitsWorld` (`worlds.py:110`) lists `core.data_optics:lamp_lines_nist`, which the slits do not use. It does not list
  the lasers' data (`core.data_optics`), which they do use.
- `GratingWorld` (`worlds.py:252`) does not list `core.data_optics` either, though it uses the diode through `kit`.

### N7. A whole RCWA solve to read the window for LD 469 98

`engine/optics.py:239` runs `G.solve(...)` in s light (600–1000 orders) only to read its `window`. The gratings' 618 s
are the world's dominant cost. Computing the window from the grating equation (as `_span` does) saves about a third of
it.

### N8. The Watch's plot has a fixed range of 0–32 %

`web/view.js:373`. The schema allows `bench = "turning"` with `sheet = "ideal"` (live). Its 50 % would be clipped.

Scale the range to the trace's maximum.

### N9. RU wording

- The teaser «Две скрещённые поляризационные плёнки темнеют» says the sheets themselves darken. Better: «Через две
  скрещённые поляризационные плёнки свет почти не проходит; третья плёнка между ними возвращает свет».
- README.ru §1 «лежит на 4,8 % ближе λL/g»: write «на 4,8 % ближе к центру, чем λL/g».

### N10. An empty `visualizations/runs/` directory in the snapshot

It is the private server's mount point. It is git-ignored, but it should not be carried into the integration.

### N11. The rider's 15 mm offset has no band

The «bench scale» way's error is −(offset)·cos²θ/L. It scales with the assumed offset: −1.30 % at 600 lines/mm and 1 m
for 15 mm.

Give a band, for example 10–20 mm, or say that the error is proportional to it.

### N12. The diode's beam has no band either

The beam is a coherent Gaussian of the printed 2 mm, while its divergence is 1.24× a Gaussian's. That is stated. But
the slits' Lab numbers (λ −20.4 … −0.6 %) depend on the beam's width at the diaphragm, and no band is given.

The first-fringe numbers barely depend on it: they are the same at 1, 1.5 and 2 m to 0.1 %. Saying so would close the
point.

### N13. The design's «orders 2 and 3 overlap from 300 lines/mm on»

This is a design text, outside the world. It is true for every period: 2·700 nm > 3·400 nm whatever d is, and
`out/s38_independent.json` `overlap_2_3` shows the overlap at 100 lines/mm too.

The README says only «orders 2 and 3 of 300 lines/mm overlap», which is correct. If the design's note is updated, drop
«from 300 lines/mm on».

---

## What I confirmed (reproduced independently)

### Beams and slits

- The He-Ne's TEM00 divergence for 0.48 mm is 1.679 mrad (printed 1.7). The diode's 0.5 mrad is 1.237× a 2 mm
  Gaussian's.
- At the diaphragm the beams are 0.293 mm (He-Ne) and 1.001 mm (diode) wide.
- Power through the 1.00 mm pair: 0.626 % for the He-Ne (N1) and **19.357 %** for the diode. The He-Ne's brightest
  point is 0.246 % of the open beam's.
- The first maximum, against λL/g, from my own RS quadrature (Fresnel agrees to 10⁻⁵):

  | g | first maximum | README |
  |---|---|---|
  | 0.25 mm | 20.39 % inside | 20 % |
  | 0.50 mm | 4.85 % inside | 4.8 % |
  | 0.75 mm | 1.67 % inside | 1.7 % |
  | 1.00 mm | 0.57 % inside | 0.6 % |

  So the first-fringe λ errors are −20.4, −4.8, −1.7 and −0.6 %.
- The last-fringe errors +1.0, +20.4 and +50.2 % at g = 0.25, 0.50 and 0.75 mm, with 3, 5 and 6 fringes, under either
  rule. At 1.00 mm see E1.
- At g/b = 5 the fifth and tenth fringes are below 0.2 % at x = 5w and 10w.
- The 40 slits:
  - the diode lights about eight;
  - at 2 m the principal maximum is at λL/g within 2·10⁻⁶;
  - at 1 m it is 3.0 % inside.

### Gratings

- 600 lines/mm: θ₁ = 22.3145°, x₁ = 410.27 mm at 1 m. x/L gives +8.055 %; 1/cos θ − 1 = 8.095 %.
- The rider's 15 mm: −1.300 % at 600 lines/mm.
- The 640 nm unit taken as 635 nm is −0.750 % off (the true −0.781 %, less the plate's 0.03 %).
- LD 469 98: x₁ = 5.06 mm at 1 m.
- 600 lines/mm, first order from 400 to 700 nm: spread over 215.5 mm.
- The trapped orders: +3 at 600 lines/mm; +6 and +7 at 300 lines/mm.
- The back face's transmission at 600 lines/mm: T_s 0.9487, T_p 0.9665.
- The relief depths: 719.9 nm (sinusoid) and 614.3 nm (lamellar).
- The thin values: J₁(1.841)² = 0.3386 and J₀² = 0.0999; the lamellar 4/π² = 0.405; the lines 0.25 and 1/π².
- My own TE RCWA against the world, in s light:
  - the lamellar phase grating at 600 lines/mm: T₁ 0.38917 against E-GR's 0.3892 (the world's test table), T₀ 0.0396
    against the README's «4–5 %» (`out/s38_independent.json` `rcwa_te`);
  - the Al lines at every period: equal to < 10⁻⁸ at the same window ±80 (`out/s38_world_probe.json`).

### The soap film

- My own IAPWS R9-97 water index equals the engine's: n(589 nm, 20 °C) = 1.333358.
- R(550 nm), normal incidence:

  | thickness | R |
  |---|---|
  | 5 nm | 0.0497 % |
  | 100 nm | 7.877 % |
  | 200 nm | 0.0725 % |

- The colours' hex values pass the world's test, which compares them with the design's table. I did not reproduce the
  hex values independently, because they depend on the engine's tone map.

### Polarisers (Mueller, independent of the world's Jones and density matrices)

| quantity | computed | README |
|---|---|---|
| lamp, parallel | 29.962 % | 29.96 % |
| lamp, crossed | 0.004866 % | 0.0049 % |
| lamp, three sheets | 5.7157 % | 5.72 % |
| laser 100 : 1, crossed | 0.002103 % (= k₁k₂ at 635 nm: k₁ 0.7518, k₂ 2.80·10⁻⁵) | 0.0021 % |
| laser, three sheets | 10.389 % | 10.39 % |
| ideal sheets, laser, three sheets | 24.752 % | 24.75 % |
| plate at 50°, ideal analyser across | 0.186 % | 0.19 % |
| Brewster's angle for N-BK7 at 550 nm | 56.634° | 56.6° |

The claim that V59 (ac) concerns only the analyser-only set-up is physically right (F2 is about its tag).

### Printed values

Each was downloaded on 2026-12-22 into the reviewer's notes, never into the repository; the quotations match.

- **LD 469 85:** «Slit width b: 0.20 mm | Slit spacing g: 0.25/ 0.50/ 0.75/ 1.00 mm | No. of slits: 2»;
  «Photographically produced diaphragm in slide frame.»
- **LD 469 86:** «Slit width b: 0.20 mm | Slit spacing g: 0.25 mm | No. of slits: 2, 3, 4, 5, 40».
- **LD 469 98:** «Number of lines/ Grating constant: 80 cm -1 / 125 µm»; «on a foil, in a slide frame».
- **LD 471 791:** «Wavelength: 635 nm | Beam diameter: 2 mm | Beam divergence: 0.5 mrad | Polarisation, linear:
  100 : 1». These are LD's shop pages, leybold-shop.com.
- **LD 471 830's instruction sheet:** LD's URL returns 404. I ran my own `pdftotext` on the builder's downloaded PDF
  (sha256 1cf68d2941e75b94…, PDF dated 2004-06-08) and got «Wavelength: 632.8 nm», «Optical output power < 1 mW»,
  «Beam diameter: 0.48 mm», «Beam divergence: 1.7 mrad», «Mode: TEM00», «Minimum polarisation: 500 : 1».

### Tests and texts

- **Tests:** the world's tests with `LFVIZ_S38_ATLAS` pointing at the builder's full build gave **51 passed** (22.7 s);
  without the atlas, 44 passed and 7 skipped (38 s).
- **Texts:**
  - EN and RU READMEs carry the same numbers; the only difference is AQA's quoted wording;
  - the RU catalogue has no Latin words leaking in (beyond names and symbols);
  - every `.py`, `.js` and `.mjs` file has its SPDX lines;
  - no temporary-directory or host paths in the world's files;
  - no gendered pronouns.
- **Layers:** `engine/optics.py` orchestrates engine calls: the angular spectrum, `rs_kernel`, `gratings.solve`,
  `interfaces.fresnel`, `thin_films.airy`, `polarization` and `colour`. It re-implements no engine law. It does contain
  some arithmetic of its own: the Gaussian beam factor (the closed form of a free TEM00 beam), the grating equation in
  `x_on_screen`, and the closed forms in `polar_closed`, which is the second method. There is no duplication that
  matters.

---

## Browser

Run against the review's own private server (127.0.0.1:8838; the snapshot read-only; the builder's `rec-full`
recordings), in `mcr.microsoft.com/playwright:v1.58.2-jammy`:

- `s38_wave_optics/tests/s38_screens.mjs`, EN, 1280×800 and 390×844: **all passed (45 checks)**
  (`out/browser_s38_screens_en.log`).
- `tests/browser/demo_screens.mjs` for `s38_wave_optics`, EN, both sizes: **all passed (719 checks, 0 failed)**
  (`out/browser_demo_screens_en.log`).

The RU runs were not repeated; the builder reports them passing.

## What I could not check

- I could not download LD 471 830's instruction sheet from LD; the 404 is noted above. I checked the builder's copy.
- I did not run an independent RCWA for the sinusoidal relief (multi-layer) or for p light. Those numbers rest on the
  engine (reviewed in R-GR) and on E-GR's table, which the world reproduces (test).
- I did not reproduce the CIE colours independently: they need the engine's tone map.
- I did not re-run the full private build: I used the builder's `rec-full`, after checking its keys through the «built»
  tests.
