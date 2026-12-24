# Internal review: AB4-c engine step E-IND (`core.em.induction`, `theories.approx.induction_circuit`), 2026-12-23

**Status: awaiting processing.** Reviewer: an independent internal session (subagent, R-IND); not the builder. Per
`reviews/README.md` the reviewer does not process, respond to or archive this review.

**Scope (only what is new or changed against d81c221).** `diff -ruN` of `git archive d81c221` against the builder's
snapshot `ab4/eind/snap`. New: `lfphys/lfphys/core/em/induction.py`, `lfphys/lfphys/theories/approx/induction_circuit.py`,
`lfphys/tests/test_induction.py`, `lfphys/sources/induction_2026-12-23.md`. Changed: `lfphys/lfphys/codes.py` (3 codes),
`lfphys/tests/test_codes.py` (FROZEN), `lfphys/lfphys/core/data_alloys.py` (`NDFEB_N42`, `NDFEB_N42_CYLINDERS`,
`CU_DHP`, `AL_6060`, DATASETS `ndfebn42`, `cu_dhp`, `al_6060`), `lfphys/lfphys/locales/ru.json` (64 new msgids, none
changed). No other file differs. Hashes of the reviewed files: `reviewed_files.sha256`. Design read:
`explore_AB4_2026-12-19_design.md` §4.1, §4.2, §6 row 8, §9 q. 8, and its prototype
`explore_AB4_2026-12-19/ab4_induction.py` (G). Older code was not re-reviewed.

**Method.** Second methods written by the reviewer without the builder's formulas (`scripts/`, SPDX lines, `--help`;
outputs in `out/`): **M1** the magnet as magnetic surface charges σ_m = M·n̂ and the flux of H through a plane square
turn as q·Ω/4π with Ω the rectangle's signed solid angle in closed form (+ µ₀M_z × the magnet's section inside the turn
where it pierces the plane) — no vector potential, no elliptic integral, no Biot–Savart; **M2** the eddy drag in
Fourier–Bessel form, A_φ(r > a, k) = (µ₀K_s a/π) I₁(ka) K₁(kr) 2 sin(kh/2)/k and Parseval in z, checked first against
Maxwell's elliptic loop; an own ODE (scipy DOP853) on an own M1 table for the design's (C), (L) numbers. Every source
re-downloaded with a generic client name into the reviewer's notes (arXiv physics/0603270v2, physics/0406085v2,
2605.03291v1, 2605.03293v1, 2605.01530v1; Wieland's plumbing catalogue, K19; supermagnete; ALB Materials ×3; Eclipse;
DKI; Aurubis; Hydro) — the PDFs' sha256 equal the builder's; the HTML pages differ in bytes only. CDA, Aalco and
thyssenkrupp were read in the builder's copies. Docker, image `lfphys-viz`, `--cpus 2 --memory 4g --cpuset-cpus 4-7`,
containers `lf-ab4-rind-*`. Mutants only on copies of the snapshot.

Counts: **error 1, should-fix 6, nit 8.** Mutants (the reviewer's own, none of the builder's 26): **24 of 34 killed**
(one of the 10 survivors equivalent in practice: 24 of 33).

---

## What was confirmed (with numbers)

| item | check | result |
|---|---|---|
| Ψ of 562 15 (square turns, N 1000, p 22.908, t 9.163 mm), Ø15 × 30, B_r 1.30 T, on the axis | M1 against `flux_linkage` at z = 0, 20, ±36, 52.5, 66.8, 120 mm (M1 converged: winding ×1.3 and discs ×1.5 orders change nothing at 10⁻⁷ mWb) | 72.6203267 / 63.0874435 / 43.5310357 / 23.1558138 / 12.4290317 / 2.0781756 mWb; engine within 1.1·10⁻⁸ (magnet inside the coil) and 10⁻¹² (outside) — `out/indep_flux.txt` |
| dΨ/dz exact | M1 + Richardson of central differences against `dlinkage_dz` | ∓1.3660820 Wb/m at ±36 mm (engine −2.7·10⁻⁷), −0.9987683 at 52.5 mm (10⁻⁹), −0.4741594 at 10 mm (engine +6.5·10⁻⁶: its own default-order error, the table reports quadrature_dpsi 2.4·10⁻⁶ Wb/m) |
| B_r of the sheet «exact» | M1 H-field of the discs at six points 0.5–20 mm off the magnet | equal to 10 digits (e.g. 0.3413371504 T at r 6.5, z 7 mm) |
| Ψ(θ) of the tumbling magnet (`rotation_table`) | M1 with posed faces, 13 angles at 52.5 and 66.8 mm | max \|engine − M1\| 2.9·10⁻¹¹ Ψ(0); c₃/c₁ +0.0369 (52.5 mm), +0.0396 (66.8 mm); max\|dΨ/dθ\| 0.8559 Ψ(0); 622.63 mV at 5 rev/s: the builder's numbers for *that* device are right (but see E1) — `out/indep_gen.txt` |
| design (C), (L) | own M1 table (401 nodes, cubic spline) and own DOP853, no engine code | Ψ(0) 72.62033 mWb; max\|Ψ'\| 1.366130 Wb/m at 36.2 mm; push peaks 136.613 / 409.839 / 1366.130 mV; lobe 72.4021 mV s; drop 10 cm −1546.74 / +2238.97 mV (×1.4475), 20 cm −2453.83 / +2943.36 mV; shorted push 0.3 m/s: 43.0725 mA, 58.7962 mN, 4216.405 µJ — all the builder's values to their printed digits — `out/ode_check.txt` |
| Lenz, signs | by hand and in the ODE | N pole up, approaching from below: Ψ' > 0, EMF −Ψ'v < 0 (clockwise from above), the coil's lower face a north pole, F = iΨ' < 0: repels; F = iΨ' from the coenergy ½Li² + Ψi; element rows d/dt(Li + Ψ) + Ri − v_ab = 0, m v̇ = iΨ' − Kv + mg + F; ledger v_ab i = Ri² + Kv² + d/dt(½Li² + ½mv² − mgs) − Fv: correct |
| eddy drag K = σ∫∫2πr B_r² | M2 (Fourier–Bessel; its loop formula = Maxwell's elliptic = `loop_A` to 13 digits) against `wall_drag` | 8 geometries (Ø12×12, Ø10×20 in 6.5–7.5, 6.0–7.5, 6.5–8.5 mm; MacLatchy; Levin n = 1, 2, 3): **agree to 2·10⁻¹⁴** — `out/indep_K.txt` |
| dipole closed forms | by hand: ∫z²/(r²+z²)⁵dz = 5π/128 r⁻⁷, so ∫B_r²dz = 45µ₀²m²/(2048πr⁵); and by direct dblquad | thick wall 45µ₀²m²σ(r_in⁻³ − r_out⁻³)/3072 and thin 45µ₀²m²σw/(1024a⁴) correct; 5.7623355595·10⁻⁸ three ways |
| µ₀σvw | by hand | Ø10×20 in 15 × 1.0 at 43 MS/m, 13.02 cm/s: 7.0·10⁻³ |
| ring R, L, GMD | limits | square 0.447049 a; thin strip → e^{−3/2} = 0.22313 (0.223364 at 1 × 10⁻³); disc e^{−1/4}; µ₀a(ln 8a/b − 7/4) = Rosa's 111.4737 nH for a 25 mm, b 1 mm |
| terminal speeds | M2 | Ø12×12 in 6.5–7.5 at 1.30 T: 5.946 / 5.299 / 4.203 cm/s at 41 / 46 / 58 MS/m; Ø10×20 in 15 × 1.5 (6.0–7.5 mm): 8.009 / 7.138 / 5.661 cm/s; the record's 6.46–7.75 cm/s over (1.29–1.32 T, 43–49.3 MS/m) reproduced by hand |
| Levin et al. 2006 | text re-read; inputs | quotes verbatim (the footnote mark «6» after «Ωm» dropped); B_r = 2B√(h²+r²)/h is their eq. (11) inverted; a = internal radius; mass n × 6 g; engine 6.012 / 5.769 / 7.263 cm/s at 57.1 MS/m, 7.990 / 7.667 / 9.652 at 43: as the record. Not tuned. But see S3 |
| MacLatchy via Partovi & Morris | text re-read | «m = 0.67 A m2 , σ = 5.08 × 107 …», «0.060 N», «11.9 ± 0.5», «12.7 ± 0.4», «17.8» verbatim; engine 11.853 cm/s (M2 the same): agrees with their finite-magnet model, an honest independent check |
| Pal et al. | three texts re-read | balls Table 1, 2, 3 and pipe 9.56/15.86 mm verbatim; companion σ «5.6754…» at 25 °C; cylinders' Table 1, 2, 3 (moments 0.36–0.38 / 0.27–0.28, speeds 2.76–2.87, 4.99–5.08, 9.04–9.50, 15.2–16.6 cm/s; σ 5.5619 / 3.6354·10⁷ at 30 °C) as the record. But see S4 |
| 15 × 2 tube | Wieland catalogue re-downloaded (sha256 373c5bcdee89011e) | 15 mm sizes only 15 × 1.0 (0.133 l/m → bore 13.0 mm) and 15 × 1.5 (0.113 l/m → 12.0 mm); no 15 × 2.0. The correction (b3) stands |
| N42, ALB | pages re-downloaded | supermagnete «N42 \| 12900-13200 \| 1.29-1.32 …\| ≥955 …\| ≤80»; Eclipse «1300 1330 … 955 … 80», «−0.11%/°C», «7.5/cm³»; ALB D15x30 «Grade N42», «Axial», «+/-0.004"(+/-0.1mm)», «39.761g»; D12x12 «10.179g»; C-D10H20-N42 «11.781g»; masses = nominal volume × 7.50 g/cm³ |
| Cu-DHP, EN AW-6060 | sheets re-downloaded / read | DKI «20 43 0,042», «20 0,022 0,024», «0,00275 bis 0,00354», «8,94», the EN 1057 sentence; Aurubis «≥46 ≥79», «soft condition only»; Wieland K19 «46 MS/m 79 %IACS»; CDA «85» % IACS; Hydro «T6 200 32» (nΩm); Aalco «54 % IACS», «0.032 x10^-6 Ω .m»; thyssenkrupp «34–38». Factual values with attribution; no licence prohibits that |
| layers, codes, i18n | `test_layers`, `test_codes`, `test_i18n_engine`, `test_boundary`, `test_licences`, `test_resistance_wire`, `test_circuit_parts`, `test_data_electric`, `test_induction` | 512 + 181 passed. The core imports only `codes`, `i18n`, numpy, scipy; the element in `theories.approx` with two conflicts; SPDX lines in the three .py; no private path, no e-mail; lines ≤ 120; the 64 msgids are in Russian apart from names and identifiers, none clashes with E-RIG's 59 (no common key) |
| run times (one container, 2 CPUs) | `out/timing.txt` | `axial_table` 1 mm, 501 nodes, wound, with its error checks: 42.4 s; `rotation_table` n 32: 6.1 s, n 64: 10.2 s; `wall_drag` one finite-tube position: 0.29 s; a generator transient (`MagnetCoil`, 8 periods at 20 rev/s): 4.0–4.3 s, ledger 6·10⁻⁸ … 6·10⁻⁷ |

---

## Error

### E1. The generator «[error in earlier]» (b2) corrects a device the design does not describe; for the design's diametric magnet the cosine is exact, nothing hits the casing, and the design is 8.5 % high, not 14 %

- **Where:** `lfphys/sources/induction_2026-12-23.md` §3, the rows «the generator, 562 15 at the design's place …
  −14.4 %», «562 13 … −13.9 %», «into a short … −9.1 / −8.9 %» and the bullet «[error in earlier] The design's «562 15,
  10 mm from its face» puts the tumbling magnet's centre …»; `eind/final.md` §2 «Generator −14 %», STATUS text (b2), the
  design note «[error in earlier] (G). The cosine estimate is 14 % high. The magnet placed «10 mm from the face» would
  strike the coil's casing …».
- **Evidence:** the design's table header is «the generator (*estimate*, the diametric magnet as the axial one turned)»;
  its prototype says «(the diametric magnet taken as the axial one turned: an equivalence stated, not exact)» and
  places the magnet at `zc = -(L / 2 + gap + mag.a)` — the coil's winding face (L = 70 mm) plus the gap plus the
  magnet's **radius**. The radius is the magnet's half-extent towards the coil only for a diametrically magnetised
  cylinder spinning about its own geometric axis (normal to the coil's axis); a magnet tumbling about a diameter would
  need √(15² + 7.5²) = 16.8 mm there. The builder modelled an axially magnetised magnet tumbling about a diameter
  instead. For the design's device:
  - Ψ(θ) = Ψ_zz cos θ **exactly**: the magnet is invariant under the mirror y → −y with M along y, so B_z is odd in y
    and the M_⊥ part links nothing (computed: 0.0000 mWb for an axis along a side and along a diagonal);
  - the nearest surface is at 52.5 − 7.5 = 45 mm, outside the casing's face at 40 mm (`LD_WINDING["casing_along_leg"]`
    0.08): no collision;
  - M1 (side charges M·n̂, converged to 4·10⁻¹⁶ on doubling, → the axial magnet's flux as 1/z² far away: ratio 0.98605
    at 0.2 m, 0.99780 at 0.5 m; `out/indep_diam.txt`, `out/diam_check.txt`): Ψ_zz = 21.1885 mWb (562 15) and 5.3748 mWb
    (562 13) against the axial magnet's 23.1558 and 5.8467 at the same centre: **ratio 0.9150 and 0.9193**. EMF
    amplitudes 665.7 / 2662.6 mV (562 15, 5 / 20 rev/s; design 727.6 / 2910.4, **−8.5 %**), 168.9 / 675.4 mV (562 13;
    design 183.7 / 734.9, **−8.1 %**); into a short (|Z| = √(R² + ω²L_air²), the design's formula, exact for a pure
    sinusoid) 69.6 / 253.1 mA (562 15; design 76.05 / 276.6) and 279.6 / 1022.4 mA (562 13; design 304.2 / 1112.4); a
    diagonal axis adds +0.09 %. The mean drive torque into a short at 20 rev/s, ½ i² R/ω: 2.42 mN m (562 15).
  - The builder's −14.4 %, «third harmonic 3.7 %», «steepest slope 0.856 Ψ(0)» and the move to 66.8 mm are right for the
    tumbling axial magnet (reproduced by M1 to 3·10⁻¹¹), but they are not an error of the design.
  - The engine cannot compute the design's device at all: `Cylinder` is magnetised along its own axis only, and
    `rotation_table` turns that axis. So W31's «Generator» screen as designed cannot be built on this API.
- **Fix:** (1) Reword the record §3 rows, (b2), the final.md bullet and the design note: «(G) was an *estimate* for a
  diametrically magnetised Ø15 × 30 spinning about its own axis; for that device Ψ(θ) is an exact cosine and the
  design's equivalence (the axial magnet's Ψ) is 8.5 % (562 15) / 8.1 % (562 13) high; its place is clear of the
  casing», and keep the tumbling-magnet numbers as a separate, labelled alternative. (2) Either add a diametric magnet to
  `core.em.induction` (the side charges M·n̂ with the flux of H through plane turns by the rectangle's solid angle, as
  `scripts/indep.py` `charges_diametric`/`psi_charges`, or the equivalent surface current K = M sin φ along the axis
  plus the end faces' currents through ∮A·dl) with a test against 21.1885 mWb and the far-field ratio, or let W31
  choose explicitly the tumbling axial magnet (centre ≥ 66.8 mm) and say in its README that it is not the design's
  device. (3) Whichever device W31 uses needs a seller: no seller of a diametric Ø15 × 30 N42 was read.

---

## Should-fix

### S1. Core tests: the S-pole-first derivative, the tables' measured errors, the thin-wall radius and the loop's near-axis branch are not tested (survivors 9, 13, 14, 20, 23)

- **Where:** `lfphys/tests/test_induction.py`; `induction.py` `dlinkage_dz` (`sign`), `axial_table`, `rotation_table`
  (`error`), `dipole_wall_drag` (`w`), `Loop.B_r` (`lead`).
- **Evidence** (`out/mutants.txt`): `B_r(r, sign*(z − z_m))` → `B_r(r, z − z_m)` survives: no test calls `dlinkage_dz` or
  `axial_table` with `sign = −1`, and with the mutant an S-first table's Ψ' has the wrong sign (EMF, force and the
  Hermite interpolant wrong) — W31's «pole {N first, S first}» uses exactly that. Making the midpoints the nodes
  (`interpolation_psi` = 0) or the quadrature check not doubled (`quadrature_psi` = 0) survives: the tests only bound the
  reported errors from above, so an error estimate that always reports 0 passes — yet «errors measured, not assumed» is
  a claim of the module and of the record. `45µ₀²m²σw/(1024 a⁴)` → `…/(1024 a³ · 0.007)` survives: every thin-wall test
  uses a = 7 mm. `Loop.B_r`'s 3 → 2 in its near-axis branch (k² < 10⁻⁶) survives: never reached.
- **Fix:** add (i) `axial_table(sign=−1)` = −`axial_table(sign=+1)` in Ψ and Ψ', and Ψ' against central differences of
  `flux_linkage(..., axis=(0,0,−1))`; (ii) the reported `interpolation_psi` of a coarse grid (e.g. 10 mm) equal to an
  independent midpoint comparison and > 0, and its ratio on halving the grid ≈ 16 (Hermite h⁴); `quadrature_psi` > 0 at
  scale 1 with a deliberately low `n_path`; (iii) the thin-wall form at two radii (e.g. 5 and 9 mm); (iv) `Loop.B_r` at
  r = 10⁻⁵ R against a numerical −∂A_φ/∂z of `loop_A`.

### S2. The circuit element's wall drag, its DC start of a moving body and its end-of-table behaviour are untested; the generator path (θ table, prescribed rotation, drive torque) has no test (survivors 25, 27, 29, 30)

- **Where:** `induction_circuit.py` `evaluate` (free: `K * v`, `d1 * v if dc`), `dissipated`, `_psi`; the tests
  `test_circuit_element_against_the_direct_ode`, `test_prescribed_motion_and_the_drive_force`.
- **Evidence:** removing the drag from the body's row, or from `dissipated`, survives: no element test has `drag`.
  Dropping the DC start's EMF survives: the free-body test starts at v0 = 0. Returning the end slope beyond the table
  survives: no element run leaves the table. No test builds a `rotation_table` into `MagnetCoil(motion=…)` and checks
  `drive_force` × ω against R i² — the record's «mean drive torque … equal to the mean Ri² to 2·10⁻⁴» lives only in the
  builder's notes.
- **Fix:** add a free fall through 562 15 shorted *with* a wall drag (K constant and K(s)) against `move` with the same
  drag, with the circuit's ledger; a free start with v0 ≠ 0 against `move` (i(0) = −Ψ'(s0)v0/R); a run that leaves the
  table (the event «left the table» and Ψ' = 0 after it); a generator test: `rotation_table` + prescribed ω, the
  current against L di/dt + Ri = −Ψ'(ωt)ω by DOP853, and ⟨drive_force·ω⟩ = ⟨R i²⟩ over whole periods.

### S3. Levin et al.: the bracketing test cannot fail for a ±15 % engine error, and it hides that one pipe would need three conductivities 46–58 MS/m

- **Where:** `test_published_fall_levin_2006`; record §4 row 1 and the reading «[useful] … the measured speeds lie between
  the engine's at the handbook's conductivity and at Cu-DHP's 43 MS/m … within 1 %»; final.md (b6).
- **Evidence:** the test accepts each n separately if v(57.1 MS/m) < 1.02 v_exp and v(43 MS/m) > 0.98 v_exp — a 33 %
  window. The conductivity that fits each measurement (M2): **46.4, 51.5 and 57.6 MS/m** for n = 1, 2, 3 — a 24 % spread
  for one pipe, larger than the window's use suggests. 43 MS/m is DKI's value at 0.042 % P (the top of Cu-DHP's
  0.015–0.04 %); Levin et al. name neither alloy nor temper, so Cu-DHP is not their pipe's known alloy either. The
  qualitative order (two magnets slowest) does hold, also with the three B_r replaced by one (n/K: 5.96, 5.81,
  6.90 ·10⁷ at B_r 1.1 T), but its margin between n = 1 and 2 is 2.6 % (measured 16 %).
- **Fix:** test what is informative: the implied σ of the three cases (or the speeds at one σ) with the band stated as
  the measurement's (their B is a contact reading of the face, v = L/T), and the order with its margin; reclassify the
  reading to [neutral] and print the implied σ values in the record and (b6).

### S4. Pal et al.: the balls' «constant ratio» restates the paper's own g; the cylinders' «point dipole fits» is their Method I by construction

- **Where:** `test_published_fall_ball_magnets` and record §4 rows 3–4, readings «[useful] Pal et al.'s balls: the
  dipole's scaling over a factor 6 in moment holds exactly» and «[weakens] … while the point dipole fits them … the Cu
  and Al pipes would need different corrections of the moment (×1.32 and ×1.19)»; final.md (b7).
- **Evidence:** 2605.03291 computes g = m² v_T U/M from the dipole formula (their eq. 6) and reports g 9.73–9.79 for all
  four balls; for a sphere the engine *is* that formula (tested already to 10⁻⁸ against the closed form), so «ratio
  constant to 10⁻³» is their g's constancy, not a test of the engine. 2605.01530's Method I obtains the moment by
  inverting the same dipole formula on the measured speeds («we have computed the magnetic moment … from a theoretical
  relation»), so the dipole fits the speeds by construction; only Method II (torsion, Table 3, 0.37 / 0.28 A m²) is
  independent. Their σ are pure-metal handbook values (5.5619 / 3.6354·10⁷ at 30 °C); an aluminium pipe is usually an
  alloy (this step's own EN AW-6060 band 31–38 MS/m): with σ_Al ≈ 29.5 MS/m the two pipes need the same moment factor
  (1.32), so «different corrections» is not evidence of an inconsistency.
- **Fix:** keep the balls' test only as a regression of the data (or drop it), call it [neutral] and say why; in the
  cylinders' reading say that the dipole's fit is Method I's construction, that the torsion moments (µ₀M 0.93 / 0.71 T)
  are the doubtful input, and that the Cu/Al difference is within the pipes' unknown alloys.

### S5. W31's «Lenz's rings» cannot be built on this API without a stated workaround: the moving body is always the magnet

- **Where:** `move` and `MagnetCoil` (one coordinate s, the magnet the body, the coil fixed); design §4.2 «Lenz's rings
  (time): ring {closed, cut} × magnet {in, out} × speed {2} = 8: the bar's rotation computed from the ring's current».
- **Evidence:** the ring is the free body and the magnet is pushed by hand (prescribed). With s = z_m − z_ring, the
  ring's equation is m s̈ = iΨ'(s) + m a_m(t), which `move` can take through `force` — but its ledger then counts ½ m ṡ²
  (the magnet's frame), not the ring's ½ m (v_m − ṡ)², and the hand's work is missing. The bar turns the ring on an arc:
  its axis tilts against the magnet's, and the API has no derivative or table for a non-axial pose (only `flux_linkage`
  at a pose). The ring itself is covered: `Winding("circle", …, turns=1)`, `ring_resistance`, `ring_inductance`, and
  the cut ring as R = ∞.
- **Fix:** add a mode «coil moving, magnet prescribed» to `move` and `MagnetCoil` (the body's coordinate the ring's,
  Ψ(z_m(t) − s), the hand's power iΨ'·v_m in the ledger), and a pivot (moment of inertia, arm ℓ, small-angle or with the
  tilt from `flux_linkage` at the pose, its error stated); or record the small-angle recipe with its ledger as a W31
  item in STATUS.

### S6. The reported «quadrature» error does not include the magnet's quadrature, although the docstrings say «all orders are doubled»

- **Where:** `axial_table` docstring «when all orders are doubled», `rotation_table` «quadrature at four angles with
  doubled orders», `LinkageTable` «quadrature (doubled orders)», record §1 «errors measured (doubled orders …)».
- **Evidence:** `scale` reaches only `Winding.path_points` (thickness, length and path orders); `Cylinder.A_phi`'s
  panels and its GL16 are not changed by it, and `reciprocal_linkage` is not involved. M1 shows the sheet's own error is
  in fact small (≤ 1.1·10⁻⁸ relative for a magnet inside the coil), so the numbers are not wrong, but the claim is.
- **Fix:** let `scale` also double the sheet's order (e.g. GL16 → GL32 or panels ×2), or say «the winding's
  quadrature» in the three docstrings and the record, and add the sheet's error from a doubled rule to `error`.

---

## Nits

- **N1.** Record §6 «See `final.md` of the step» points to a file outside the repository; name the STATUS row (V59)
  instead.
- **N2.** Record §3 row «K/σ … (m⁴… N s/m per S/m)»: the unit is garbled; «N s/m per S/m».
- **N3.** `test_codes.py` FROZEN: the three codes are put at the head of an otherwise alphabetical set; insert them in
  order.
- **N4.** `Cylinder._panels` caps the panels at 400 silently: closer than h/800 to the sheet the docstring's 10⁻¹² is
  not met; raise `induction.inside_source` there or state the cap.
- **N5.** `dipole_wall_drag` and `magnetic_reynolds` check nothing (r_out < r_in or w < 0 give a negative K silently),
  unlike every other function of the module; use `_pos`.
- **N6.** `rotation_table` always turns about y (a side of the square); about a diagonal the flux differs by +0.09 %
  (21.2073 against 21.1885 mWb for the diametric case, M1). Take the axis as a parameter or state it.
- **N7.** DATASETS `ndfebn42`, `cu_dhp`, `al_6060` «checked»: «against the downloaded sheets: every quoted value
  (lfphys/tests/test_induction.py)» — the test compares the module's numbers with literal copies of themselves and the
  masses with the volumes; say «transcribed and grep-checked in the step; the test checks the masses' consistency».
- **N8.** Mutant 11 (the Nyquist term not halved) survives because a magnet centred on the axis gives Ψ(θ + π) = −Ψ(θ),
  so even harmonics vanish and the Nyquist index n/2 is even for n ≡ 0 (mod 4); for n ≡ 2 (mod 4) the term can be
  non-zero. Refuse n ≢ 0 (mod 4) or document it.

---

## Can W31 (§4.2) be built on this API?

| screen / way | API | missing |
|---|---|---|
| Watch «Faraday's experiment» (push into 562 15, scope, the 87V's lag, the hand's work into heat) | `axial_table` + `MagnetCoil(motion=…)`, `generated`/`drive_force`; the 87V by `instruments_electric` | — |
| Watch «The slow fall» (plastic and copper tube) | `wall_drag` + `move(drag=…)` | a K(s) table for a finite tube (0.29 s per position; W31 must build and interpolate it) |
| Explore «Magnet and coil» (3 coils × 5 motions × 2 poles × 2 circuits = 60) | `axial_table` (sign ±1), `MagnetCoil` free or prescribed, 87V's mA input as a resistor | S-first path untested (S1) |
| Explore «Lenz's rings» (8) | ring R, L, flux | the ring as the moving body, the pivoted bar, the hand's ledger (S5) |
| Explore «Pipe» (8) | `wall_drag`, `magnetic_reynolds` per point | the tubes per S3 of the record (15 × 1.0, 15 × 1.5); the aluminium tube's size not read |
| Explore «Generator» (2 coils × 3 speeds × 3 loads = 18, the motor's torque) | `rotation_table` + `MagnetCoil(motion=(ωt, ω))`, `drive_force` (4 s per point) | the design's diametric magnet (E1); for the tumbling magnet, the drive-torque path untested (S2) |
| Lab work parts 1–3 (display of a fast pulse 49 %, the scope's ground, peak ∝ v, lobe area NΔΦ, lobes ×1.45, fall time vs tube, the dipole formula 3.6 × off, free fall) | all present: `dipole_wall_drag` gives the «wrong way» (Ø10×20 in 6.5–7.5: 7.632/2.096 = 3.64 ×) | — |

Tables: one `axial_table` per coil, shape and pole at 1 mm takes ~42 s (6 coils×shapes: ~4 min, ×2 poles if not by
symmetry); a `rotation_table` n 32 ~6 s; the 18 generator points ~75 s.

---

## Mutants (the reviewer's own; `scripts/mutants.py`, `out/mutants.txt`)

Killed (24): loop_A (1+k')³→², B_r end loops at ±h, B_r 0.1 % high, panels 10× longer, corner arc 30–90°, wound
sides at p + 2d, reciprocity r-Jacobian, A's sense, `_basis` handedness, Hermite Ψ' coefficient, θ-derivative sign,
`move` potential sign, wall heat k|v|, di/dt EMF sign, L = 0 current sign, wall_drag r → const, ring L −2.01,
gmd_circle e^{−0.26}, Sphere.B_r 3 → 2, element stored potential sign, element gravity sign, N42 density 7.6, the
15 × 1.5 bore, AL_6060 typical.
Survived (10): `dlinkage_dz` sign ignored; Nyquist not halved (equivalent in practice, N8); rotation_table midpoints =
nodes; axial_table quadrature not doubled; thin-wall a⁴ → a³·7 mm; Loop.B_r near-axis lead 3 → 2; element DC start
EMF dropped; element drag dropped from `dissipated`; element returns the end slope beyond the table; element drag
dropped from the body's row. **Score 24/34 (24/33 without the equivalent one).**

---

## Files of this review

`REVIEW.md`; `reviewed_files.sha256`; `scripts/indep.py` (M1, M2, the parts flux, Br, K, ring, diametric, tumble),
`scripts/ode_check.py`, `scripts/diam_check.py`, `scripts/timing.py`, `scripts/mutants.py`; `out/indep_flux.txt`,
`out/indep_gen.txt`, `out/indep_diam.txt`, `out/indep_K.txt`, `out/ode_check.txt`, `out/diam_check.txt`,
`out/timing.txt`, `out/mutants.txt`. The downloaded texts stay in the reviewer's notes, outside the repository.
