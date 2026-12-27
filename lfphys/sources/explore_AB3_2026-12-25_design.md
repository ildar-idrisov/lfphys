# AB3, first part: S35 refraction and the light guide, S29 the magnetic field, S30 the Ampère force and the motor — design (2026-12-25/26)

This document designs the first part of batch **AB3** of the audiences plan (`lfphys/sources/audiences_2026-11-12_plan.md`
§6; `lfphys/PLAN.md`, row AB3: «M3, S22 + S23 + S29 + S30, M4 + S35»), on the owner's words of 2026-12-25 (`AGENTS.md`
§1): «да, начинай AB3 с S29, S30 и S35» and «делай все самостоятельно и правильно». S22 and S23 (charges, the capacitor)
with the new electrostatics, the rest of M3, are the batch's second part and are not designed here. M4 (`core.optics.rays`)
exists since EX3 and got its posed surfaces in AB4-b; what S35 still needs of it is in Part A.

**The three parts** were written on 2026-12-25 by three separate steps, one per world, each with prototype scripts, then
reviewed by an independent agent and corrected on 2026-12-26 by a third one, who settled every finding (S35: 17
findings, S30: 15, S29: 18). They stand here as corrected; this frame, §0 and Appendix A are the integrator's. **Inside a
part, “§ n” means that part's own numbering**; the frame's own sections are cited as “§0” and “Appendix A”.

**How the numbers were obtained.** Every number marked *computed* comes from a script in `explore_AB3_2026-12-25/` (its
output beside it as `*.txt`; Appendix A), run in Docker (image `lfphys-viz`, one CPU at low priority under the host's
load, so CPU times are upper bounds). *Estimate*: how it was obtained is said. *Assumed*: no maker prints it; the band
and its effect are given. A quotation «…» was found in a downloaded text by the part's own check (`quotes_check_s35.py`,
`quotes_check_s29.py`, `quotes_check_s30.py`); “…” are this design's names. The downloads are kept outside the
repository (`explore_AB3_2026-12-25/sources_checked.txt`: the files and their sha256 prefixes); no e-mail address or
personal identifier was sent in any request. Status tags: [useful], [neutral], [weakens], [error in earlier].

---

## 0. Decisions in brief (the integrator, 2026-12-26, under the owner's «делай все самостоятельно и правильно»)

1. **Three school worlds**, one per plan id: `s35_refraction` (grades 9 and 11), `s29_magnetic_field` (grades 8 and 11),
   `s30_ampere_force` (grades 8 and 11). Each is a narrow bench of one topic, as AB4 decided; five Explore screens each,
   Watch, and a Lab part for every FRP lab of its topic.
2. **Engine steps**, each with its own review and its own processing: **E-OPT** (S35: the sector of a cylinder, the torus
   wall, the light guide, acrylic), **E-LOR** (S30: the orbit of a charge in given fields, the DC motor, the clamped wire's
   bow), **F-S6** (the schematic's bodies for S29 and S30), and **E-MAG** in three parts: **A** sources, forces, field lines
   and the Earth's field, **B** iron, the alloys' data and the instruments, **C** the permanent magnet with its curve, the
   compass needle, the filings. The whole engine suite runs once on the merged tree.
3. **S35's open questions** (Part A, §S35.8): both limits of the fibre's bend stand beside the measured points, no single
   model; no second fibre; the unpolarised mean, with the band between s and p in the readout; S34's scale reading
   becomes a shared helper; no water jet; the turns below the maker's minimum radius stay, labelled; two reading errors
   (an even ±0.5° and 1.5° RMS) stand beside the labs.
4. **S29's open questions** (Part B, §8): the filings are independent rods and the screen says that real ones chain; the
   school bar is AlNiCo 5 with a typical maker's curve, marked as a hypothesis, with the sintered grade as its band,
   ferrite and NdFeB beside it; Moscow and Nicosia are a control in “Wire and needle”; the electromagnet's iron carries
   its hysteretic state at every gap; what a tap does to a filing is an assumption, said on the screen.
5. **S30's open questions** (Part C, §8): the lifting motor's pulley (7 mm) and winding (7.64 Ω) are assumptions with their
   band, nobody is written to; the Magnadur's 0.20 T is chosen and said to be chosen; the armature's turns lie in the
   grooves; all screens are built; the two parallel wires are 2 mm thick at 20 A, and both of LD's contradicting sentences
   stand on the task sheet.
6. **Common to S29 and S30**: one implementation of the sources, of the Earth's field (WMM2025, public domain) and of the
   top-pan balance, with two models of KERN's EMB series: 600-2 for S30, 2000-2 for S29, whose bench needs ballast.
7. **Budgets** (*estimate* and *computed*, in the parts): S35 4.0 MB, S30 6.6 MB, S29 10.7 MB (target 12 MB a world; an
   atlas 6 MB; a point 150 kB); CPU 0.20 h, minutes and 0.75 h.
8. **Order of work**: the engine steps side by side; S35's world after E-OPT; S29's and S30's worlds after E-MAG, E-LOR and
   F-S6; reviews of the new parts only; one merge, one deploy when the checks pass.
9. **What stays a hypothesis** until a real kit is measured, and is said on the screens: the school bar magnet's curve and
   what follows from it (a bar that loses strength for good), the filings' radii, the Magnadur's remanence.

---

## Part A. S35 `s35_refraction` “Refraction of light, total internal reflection, the light guide”

Working id `s35_refraction`; “Refraction of light, total internal reflection, the light guide” / “Преломление света,
полное внутреннее отражение, световод”; grades 9 and 11. Numbers marked *computed* come from the scripts of §S35.9
(the engine's own trace plus a second method); *assumption* marks a value no maker prints.

### S35.1 Decisions in brief

1. **One bench of real kit, not an ideal ray.** A ray box's slit light (2 mm, spread by its lamp's filament) or a laser
   beam (1 mm, 635 nm) on a half-cylinder on a graduated disc. The beam has a width, the block a finite radius, the ray
   may miss the centre, the light at every face is split by Fresnel's equations. What a student reads (the scale at the
   light's middle and edges, the brightness of the reflected light) is computed by `core.optics.rays.trace_scene`.
2. **The world's three laws and their limits**: Snell's law (n from the slope of sin α against sin γ), total internal
   reflection (the critical angle, how sharply this kit shows it), guiding (acceptance, reflections, loss, bends).
3. **What is computed here that a school simulation leaves out.** PhET's *Bending Light* uses Snell's law and Fresnel's
   equations «for "s-polarized" (perpendicular) light», and its model notes say «There is no attenuation in the
   simulation, either at surfaces or in vacuum»; the notes list no fibre, no bend and no errors of reading. S35 adds:
   the finite beam and its blur of the critical angle, unpolarised light, the errors of a protractor and a ruler, the
   wrong ways of the two FRP labs with their numbers, a real plastic fibre with its maker's data, and bends. (This
   compares with PhET's notes only; no wider claim.)
4. **The critical angle is not a sharp edge on school kit** (*computed*): through a half-cylinder of R = 25 mm a 2 mm
   light meets the flat face over ±0.75°, more than the whole red–blue spread (0.46° for acrylic, 440–680 nm). The angle
   at which “the refracted light has gone” then depends on what the eye calls gone: a lamp's light reads n between 0.6
   and 1.4 % too low on R = 25 mm, a 1 mm laser beam between 0.1 and 0.4 % too low on R = 45 mm (from 10 % to 0.3 % of
   the light left). A class's own errors of drawing and reading can be larger, and of either sign (Lab 3).
5. **The light guide has two benches**: the S-shaped acrylic bar (one boundary, acrylic–air: strict ray optics, no
   unknown layer) in the air and in water, and the plastic optical fibre Mitsubishi CK-40 (core, cladding, the maker's
   NA and loss).
6. **A bent guide needs one engine extension**: a torus wall. It is prototyped and checked (§S35.4). What a bend loses
   in a *fibre* depends on the launch and on what lies outside the cladding. No source read gives the second, and only
   one says anything of the first, so the world shows limits (a black jacket; a bare fibre) for three launches beside a
   published measurement, and says that no model here reproduces the measured dependence on the angle.
7. **Not built**: a water jet as a light guide (its surface ripples and break-up are unknown to us; a smooth jet would
   lose nothing, §S35.6), a prism's spectrum (S37), Fresnel's equations as a topic, frustrated reflection and beam
   shifts (u35), lenses (S36), modes and dispersion of a fibre beyond one number (the pulse's spread per metre).

**Links**: `u35_optics_bench` (the same boundary for the university: polarisation, frustrated reflection), `s34_mirrors`
(the disc, the law of reflection), `s37_dispersion` (the prism), `s36_lenses`, `u31_light_travel` (the flash).

### S35.2 Curriculum

| source | what it asks | where in S35 |
|---|---|---|
| FRP 7–9, grade 9 | «Преломление света. Закон преломления света. Полное внутреннее отражение света. Использование полного внутреннего отражения в оптических световодах.»; demonstrations «Преломление света.», «Оптический световод.»; lab «Исследование зависимости угла преломления светового луча от угла падения на границе «воздух–стекло».» | Watch 1, 2; Explore 1, 4, 5; Lab 1 |
| FRP 10–11, grade 11 | «Преломление света. Законы преломления света. Абсолютный показатель преломления. Полное внутреннее отражение. Предельный угол полного внутреннего отражения.»; demonstration «Полное внутреннее отражение. Модель световода.»; lab «Измерение показателя преломления стекла.» | Explore 1, 2, 4; Lab 2, 3, 4 |
| the grade 9 state exam's kit (FIPI 2026, set № 4) | «полуцилиндр», «диаметр (50 ± 5) мм, показатель», «преломления примерно 1,5»; «планшет на плотном листе», «с круговым транспортиром»; «осветитель 2» | the bench of Lab 1 |
| AP Physics 2, 13.3 | «Total internal reflection may occur when light passes from one medium into another medium with a lower index of refraction.»; «For incident rays at the critical angle, the ray refracts at 90 degrees and travels along the surface of the material.»; an activity with «dish containing water, three pins and a sheet of graph paper» | Explore 1, 3; Lab 1–3 |
| AQA 7408, 3.3.2.3 | «Refraction at a plane surface»; «Simple treatment of fibre optics including the function of the cladding.»; «Optical fibres will be limited to step index only.»; «Material and modal dispersion.»; «Students are expected to understand the principles and consequences of pulse broadening and absorption.» | Explore 4, 5; Lab 4 |
| IB, C.3 | the official guide was not obtained; the plan's row (wave model: refraction, critical angle) is kept unquoted | Explore 1; Lab 3 |

### S35.3 The bench's kit

| part | printed data (source) | in the engine |
|---|---|---|
| half-cylinder, exam kit | 50 ± 5 mm across, n about 1.5 (FIPI) | R = 25 mm, acrylic; band R 22.5–27.5 mm (the blur ±0.84 to ±0.69°) |
| half-cylinder, demonstration | «Semicircular element», «90 mm Ø»; disc «250 mm Ø»; «The rotating optical disc has an angular scale with 1° divisions»; laser «1 beam, Class II», «635 nm» (3B 1003058) | R = 45 mm, scale at 125 mm; neither its material nor the beam's width is printed: acrylic and 1 mm are *assumptions* |
| half-cylinder, glass | «100x18mm glass semicircular block for light refraction and geometrical optics experiments», «All faces fully polished» (Eisco PH0570E; the same in 90 mm, PH0570D) | R = 50 mm; the glass is not named: N-BK7 stands in |
| ray box | «12V - 24W B15 bulb»; «biconvex cylindrical lens of 75 mm focal length» (Eisco PH0602A) | the lamp 2856 K; the slit's width and the filament's size are not printed: 2 mm and 1.3 mm are *assumptions* |
| acrylic body | «Refractive index: 1.49» (LD 459 45, r = 30 mm; the same for the bodies below) | PMMA of Beadie et al. 2015: n = 1.4925 (589 nm), 1.4907 (635 nm) |
| acrylic, a second maker | «1.497 for light of», «wavelength 486 nm in a vacuum (blue light), 1.491 for wavelength 589 nm (yellow)» (PASCO OS-8515C) | the data set gives 1.4984 and 1.4925: 0.0015 higher; the whole spread of acrylics is below |
| water cell | semicircular cell r = 30 mm, «Dimensions: 20 mm x 60 mm Ø» (LD 459 52) | IAPWS water at 20 °C; acrylic walls of 2 mm are an *assumption* (their effect: 0.004° at 80°) |
| plate with parallel faces, acrylic | trapezoidal body 60/45 × 30 mm (LD 459 44) | the pair of faces 30 mm apart |
| the same, glass | «Rectangular block made from imported optical glass with optically worked surfaces», 75 × 50 × 18 mm (Eisco PH0566B) | the faces 50 mm apart; the glass is not named: N-BK7 stands in |
| right-angle prism | «Prism shape: right-angled isosceles. Made of crown glass.», «Length of catheti: 40 mm» (LD 465 47); acrylic (LD 459 46) | N-BK7 stands in for the unnamed crown |
| S-shaped bar | «An 'S' shaped acrylic bar 220 x 20 x 20 mm which can be used with the Ray box to demonstrate total internal reflection.», «Bottom of bar is white to aid visibility» (Eisco PH0587) | arcs of 90 mm turning by 60°: *assumption*, band 60–120 mm; the effect is in §S35.6; the light runs parallel to the white face |
| plastic fibre | Mitsubishi CK-40 (sheet of 3 April 2019): core index 1.49, step index, NA 0.5, core 980 µm (920–1,040), cladding 1,000 µm (940–1,060), loss at most 200 dB/km (650 nm), **minimum** bend radius 25 mm (a loss increment of at most 0.5 dB in a quarter bend) | cladding index √(1.49² − 0.5²) = 1.4036; the loss at its limit |

No half-cylinder of flint glass was found on the makers' pages searched (Eisco lists flint as prisms only), so the disc
has no flint block.

| assumption | value, band | effect (*computed*) |
|---|---|---|
| the slit's width w | 2 mm, 1–3 mm | proportional: the blur ±(w/2)/R·(1 − 1/n): ±0.75° at R = 25 mm, ±0.42° at R = 45 mm |
| the laser beam's width | 1 mm, 1–3 mm | Lab 3 on R = 45 mm: n 0.34 / 0.70 / 1.06 % low at 1 / 2 / 3 mm (“gone” at 1 %) |
| the spread of a ray box's light, ±h/f of a filament 2h wide in the lens's focus | ±0.5° (1.3 mm at f = 75 mm), 0 to ±1.9° (5 mm) | none on the light's middle (Lab 1: n + 0.001 at ±2°). On the critical angle it depends on where the slit stands: at the scale's edge (60 mm for R 25, 125 mm for R 45 and the water cell), near the round face's focus R·n/(n − 1) = 76 / 137 mm, the 1 % reading stays within 0.03 % in n; twice as far away n is lower by a further 0.20 / 0.43 %, three times 0.7 / 1.1 %; at ±1° and three times the distance 1.8 / 2.5 %. *The bench keeps the slit at the scale's edge* |
| the exam kit's printed scale | radius 60 mm | a ray 1 mm off the centre reads 0.2–0.3° too much |
| the water cell's walls | 2 mm of acrylic | 0.004° at 80° |
| the makers' unnamed materials | acrylic as Beadie's, glass as N-BK7 | all the acrylics read lie at n = 1.485–1.493 (589 nm): 0.008 in n, 0.27° in the critical angle |
| the S-bar's arcs | R = 90 mm, 60–120 mm | §S35.6: under 2 percentage points in the air at 0°, 55 to 83 % at 45°; decisive in water |
| school acrylic does not absorb | κ = 0 | below |

The published κ of two makers' acrylics are 1.2–2.8·10⁻⁷ at 420–700 nm, about 100 times the fibre's 2.4·10⁻⁹ (200
dB/km); over the S-bar's 253 mm κ = 2·10⁻⁷ would leave only 37 % at 635 nm. Whether they hold for a school's cast bar is
not known to us. *So the bar's transmission is stated without its bulk loss, as an upper bound, and says so.*

### S35.4 The engine

**Enough as it is**: `rays.trace_scene`, `flat_face`, `plate`, `prism` (apex 90° is the right-angle prism), `Pose`,
`Scene`, the ledger; `interfaces.fresnel`; `materials` (N-BK7); `core.data.water_index`; S34's reading of a rim's scale.

**New (one engine commit for AB3; existing shapes must stay bit for bit).** All lengths mm, angles degrees, wavelengths nm.

| function | module, layer | what | check and tolerance |
|---|---|---|---|
| `Cylinder(radius, half_length, sector=None)` | `core.optics.rays`, core law | the wall between two polar angles | half-cylinder against the 2-D closed form: 1.1·10⁻¹⁴ (300 rays, *computed*); test ≤ 10⁻¹² |
| `Torus(major, radius, sector=None)` | the same | a bent round wall; roots of the quartic by companion-matrix eigenvalues, the root t = 0 divided out for a ray starting on the wall, Newton's polish on the signed distance; refuses `major ≤ radius` | against bisection 1.9·10⁻¹⁴ mm, against two circles in the plane 1.5·10⁻¹³ mm; r cos β kept over 150 segments to 1.4·10⁻¹⁴ mm; ledger balance to round-off (all *computed*); test ≤ 10⁻¹¹ mm |
| `half_cylinder(pose, radius, height, glass, *, ambient=AIR, name)`, `half_cylinder_cell(pose, radius, height, wall, liquid, wall_glass, *, ambient=AIR)` | the same, builders | the block and the water cell; top and bottom absorb (LD's have «one matt supporting surface each») | the cell's γ within 0.004° of Snell for water |
| `Guide(core_radius, clad_radius, core, cladding, sections)`, `Straight(length, outer=AIR)`, `Bend(radius, angle, outer=AIR, sense=1)`; `trace_guide(guide, lam, P, D, *, seed, max_hits, polylines=0)` → powers by fate, exit rays, path, hits, the state at given angles of a bend | `core.optics.light_guide` (new), core law | each section has its own outside, a medium or "absorber" (“bare in the bend, jacketed after it” is `Bend(R, 360, AIR), Straight(100, "absorber")`); straight parts in closed form (θ_z and the caustic's radius r_c are kept; chord 2√(a² − r_c²)/sin θ_z; light beyond the core's limit is left R^N after N reflections), bends by the torus's roots, Fresnel's R and T as probabilities; the light in the cladding goes on into the next section; no record of segments | against `trace_scene` on nested tori with Fresnel's split: 75.9 ± 2.1 % / 77.0 ± 0.7 % (R 6 mm, 90°), 66.2 ± 2.4 / 64.6 ± 0.8 % (R 3 mm); test within 3σ. A 100 mm jacketed straight after a bare turn at 6 or 13 mm leaves < 0.01 % of the launched light unguided (19 and 7 % enter it so) |
| `acceptance(n1, n2, n0=1)`, `accepted_fraction(theta, na)`, `bend_limit(n1, n2, a, theta=0)` | the same, closed forms | NA; the share of an evenly lit end kept beyond NA by skew rays, 1 − (2/π)(asin u + u√(1 − u²)), u² = 1 − (NA/sin θ)²; R_min = a (cos θ + s)/(cos θ − s), s = n₂/n₁ | 2·10⁵ rays within 0.13 percentage points at nine angles |
| `lateral_shift(n, t, alpha)`, `apparent_depth(H, n1, n2, theta)` → (tangential, sagittal, offset) | `theories.approx.ray_optics` | t sin(α − γ)/cos γ; H cos³α/(n cos³γ), H tan γ/tan α | the engine's rays: 3.6·10⁻¹⁵ mm, 2.4·10⁻⁵ mm (finite differences) |
| `pmma_beadie2015` | `core.data`, `materials` | n(λ) of acrylic, 0.42–1.62 µm at 20.1 °C (refractiveindex.info, CC0), refused outside; κ not given | PASCO's three printed values within 0.0015, LD's 1.49 within 0.003; the other acrylics' tables: 1.4851–1.4928 at 589 nm |

Refusals (coded): a cladding index not below the core's; a bend tighter than the cladding's radius; V = 2πa·NA/λ < 100 (ray
optics would not hold; CK-40 has V = 2368). Tunnelling through CK-40's 10 µm cladding concerns 0.04 % of the aperture
(*computed* estimate) and is left out, stated. A bend below the maker's minimum radius is computed; the world labels it.

### S35.5 The screens

**Watch 1, “The disc turns”** (time is the turntable's, 2° a second). The ray enters the flat face, the refracted ray
lags behind; then the block is turned round and the light goes from acrylic into the air: the refracted light dims, fans
into colours, its blue goes before its red, and it is gone, while the reflected light reaches full brightness. Captions'
facts: 3.9 % is reflected at normal incidence; 1° before the critical angle a parallel ray still sends out 66 %, 0.1°
before it 30 %.
**Watch 2, “A flash in the light guide”** (time is the light's, as in S34 and S36): a short flash runs through the
S-bar, 253 mm in 1.27 ns; then the same bar in water, most of the light leaving at the first bend.

| Explore screen | controls | positions (the axis) | what is read |
|---|---|---|---|
| 1 “Refraction on the disc” | block {water, acrylic, crown} × {into, out of the block} × light {lamp 2 mm, laser 1 mm} = 12 | into: α 0–85° by 1°; out of: by 2°, by 0.1° from 1° before to 1.5° after the critical angle | the scale at the light's middle and edges, sin α/sin γ, shares reflected and passed, the colour |
| 2 “Plate and prism” | {plate; prism turning by 90°; prism sending back} × {acrylic, crown} × behind the long face {air, water} (prisms) = 10 | α 0–80° for the plate, the tilt −12…+12° for the prisms | the shift; the share turned; the light leaving behind |
| 3 “Looking into water and glass” | {water 100 mm deep from above; from under the water; a mark under a crown block 50 mm deep} = 3 | the eye's angle 0–80° | the image's place for two eyes side by side and one above the other; the window's edge |
| 4 “The light guide” | S-bar {air, water} × light {the whole end, 2 mm in its middle}; straight fibre = 5 | the angle at the entrance 0–60° | the share at the far end: guided all the way / came back through the water; reflections; the pulse's spread |
| 5 “The bent fibre” | one turn of R {25, 13, 6, 3 mm} × outside {black jacket, bare in the bend} = 8 | the turn's angle 0–360° | the loss for three launches (the aperture filled evenly; 30° wide at half height; 18° at 1/e²), where the light is lost, the maker's limit and the measured points. At every angle the bend ends there and the jacketed part follows |

The depth of the water is one value: every length of the image is proportional to it, and the eye's distance (250 mm
instead of 1 m) moves it by at most 1.3 mm. R = 13, 6 and 3 mm are below the maker's minimum of 25 mm (the outer side is
stretched by 3.8, 8.3 and 17 %), and the screen says so: a fibre bent like that serves once. The sources did bend it so;
Losada et al. found the loss unchanged after 15 h at 3 mm and the mixing of angles larger after straightening («it is
not advisable to re-use fibers once they have been bent»).

**How the pictures are computed.** Rays: `trace_scene`. The lamp's numbers come from 20 places across the slit × 5
directions × nine wavelengths (2856 K, S34's pattern); drawn are the middle ray and the four outermost ones at three
wavelengths (440, 560, 680 nm), each with its power and colour, the strip between them filled (Lab 3: the middle and two
outermost). The laser: 20 parallel rays at 635 nm, three drawn. The fibre is not drawn to scale with its turn: a cut
along the bend, unrolled (arc length against the distance from the axis), shows 12 traced rays; the drawing says so.
Images in water: the crossing of the traced rays that enter the two pupils.
**Instruments at every position**: beyond the critical angle there is no refracted ray, so the lab's axis measures the
reflected ray's scale and the two light meters, which always give a number (the browser harness's rule, `STATUS.md` V59
(am)).

In the tables below “where” names the points at which a way is carried out; “reading” marks an error of the student's own
scale or ruler (one standard deviation of an even error within ± half a division), which no point stores.

**Lab 1, “The angle of refraction against the angle of incidence”** (grade 9; FIPI's half-cylinder, a 1° scale, a light
2 mm wide; computed at 635 nm, the lamp's yellow-green would read 0.002 higher). Points: the ray's place {centre, 1, 2,
5 mm off} × the block's side {flat, round towards the light} = 8; the axis α from −80 to +80° by 2°: a miss that lies
beyond the centre (+) on one side of the normal lies before it (−) on the other.

| way | where | what it gives (true n 1.4907; *computed*) |
|---|---|---|
| the light's middle through the centre, eight angles 10–80° | centre, flat; reading ±0.5° on both | 1.491 ± 0.005 from the slope through zero; one angle alone ±0.038 at 20°, ±0.011 at 60° |
| the ray misses the centre by 1 / 2 / 5 mm, α set exactly | off, α > 0 (+) | 1.480 / 1.470 / 1.444 (through zero); 1.497 / 1.504 / 1.519 with a free offset, whose non-zero value shows the fault |
| | off, α < 0 (−) | 1.501 / 1.512 / 1.540; 1.484 / 1.478 / 1.464 with an offset |
| the same, both angles read where the light crosses the scale | off, + (−) | 1.468 / 1.446 / 1.384 (1.513 / 1.535 / 1.598) |
| both sides of the normal, the two angles of refraction averaged | off, α = ±10…80° | 1.4907 for all three: the miss cancels |
| one edge of the light instead of its middle | centre; a 2 mm light | 1.515 or 1.468 |
| angles counted from the face | the same readings | 0.767 through zero, 3.18 with an offset: no straight line through zero |
| the ratio of the angles instead of the sines | the same readings | 1.495 at 10°, 1.689 at 60°, 1.935 at 80°: not a constant |
| the round side towards the light | round | the ratio is 1/n, and beyond 42.1° no refracted ray |

**How well a class reads.** PASCO's teacher's guide prints “typical results”, and they disagree on this. [useful] Table
10.1, trial 1 (light into the flat face): the angles' errors against n = 1.4925 have an RMS of 0.27° (an even ±0.5°
gives 0.29°), n = 1.487. [weakens] Trial 2 of the same table (through the round face, this lab's other side): RMS 1.46°,
mean −1.1°, n = 1.470; Table 4.1 (a block's outline on paper and a protractor, Lab 2's bench): n = 1.40, 1.40, 1.51, RMS
1.64°. So ±0.5° is the best case, and the maker's own examples are up to five or six times worse. With errors of 1.5°
RMS in γ eight angles give n ± 0.023, one angle of 60° ± 0.055: the drawer shows both bands.

**Lab 2, “The index of glass”** (grade 11; the plate, the ray drawn on paper, a ruler). Points: {acrylic 30 mm, crown 50
mm} × the block against its outline {true; the outline 0.5 mm wide, 1 mm wide; turned by +2°, −2°; moved by 3 mm along
the normal} = 12; the axis α 10–70°.

| way | where | n (acrylic, true 1.4925; crown, true 1.5167; *computed*) |
|---|---|---|
| chords of a 40 mm circle | true; reading ±0.5 mm | ±0.112 at 10°, ±0.039 at 30°, ±0.022 at 60°; six angles 20–70° together ±0.011 |
| protractor | true; reading ±0.5° | ±0.025 at 30°, ±0.011 at 60°; with PASCO's 1.6° RMS ±0.12 and ±0.06 |
| from the lateral shift (acrylic 5.8 mm at 30°, 15.3 mm at 60°; crown 9.9 and 25.9 mm) | true; reading ±0.5 mm | acrylic ±0.042 at 30°, ±0.027 at 60°; crown ±0.026, ±0.017 |
| four pins instead of the drawn ray, 50 mm apart in each pair, the nearer 10 mm from its face | true; each pin within ±0.3 mm | ±0.030 at 60° (±0.025 with the nearer pins at the faces) |
| the same, the nearer pins 50 mm from the faces | the same | ±0.054 at 60° |
| the outline 0.5 / 1 mm wide of both faces | 0.5, 1 mm wide | acrylic 1.449 / 1.412 at 60°, 1.429 / 1.379 at 70°; crown 1.488 / 1.462 at 60° |
| the block turned by +2° / −2° after the outline was drawn | turned | acrylic 1.422 / 1.580 at 60°; crown 1.443 / 1.609 |
| the block moved along the normal after the outline was drawn | moved | no change at all (a parallel shift leaves the two crossing points' difference) |

**Lab 3, “The critical angle”** (grade 11). Points: {acrylic R 45 mm, acrylic R 25 mm, water cell} × {lamp 2 mm, laser 1
mm} × {centre, 1 mm off} = 12 (the lamp's slit at the scale's edge, its light spread by ±0.5°); the axis α on both sides
of the normal, 0–80° by 5° and by 0.1° from 1° before to 2° after the critical angle. “Gone” is the student's own
judgement: the table takes the refracted light below 1 % of the launched (the lamp's weighted by the eye's sensitivity)
and gives the band 10–0.3 % in brackets.

| way | where | the reading → n (*computed*) |
|---|---|---|
| “the refracted light has gone”, the lamp | acrylic (1.4925 at 588 nm), R 45 mm | 42.43° → 1.482 (1.489–1.481) |
| | R 25 mm | 42.74° → 1.474 (1.484–1.471) |
| the same, the laser | acrylic (1.4907 at 635 nm), R 45 mm | 42.30° → 1.486 (1.490–1.485) |
| | R 25 mm | 42.46° → 1.481 (1.487–1.481) |
| the same in water, lamp / laser | cell (1.3330 / 1.3317) | 49.00° → 1.325 (1.331–1.324) / 48.86° → 1.328 (1.331–1.327) |
| judged by the brightness of the spot on the scale: a tenth / a hundredth of that 10° earlier | laser, R 45 mm; a 2 mm light (635 nm), R 25 mm | 1.498 / 1.486; 1.487 / 1.472: the sign of the error changes |
| the ray 1 mm off the centre, one side only | lamp, R 25 mm; laser, R 45 mm | 1.458 or 1.489; 1.477 or 1.495 |
| both sides, half the angle between the two readings | the same | 1.474; 1.486: as for the centred ray; the misplacement cancels, the light's width does not |
| white light: the last colour is red | lamp, R 45 mm | at the green's critical angle (550 nm, 42.0°) 5 % of the blue (450 nm), 18 % of the green and 26 % of the red (650 nm) still leave; 0.3° later 0, 3 and 9 % |

The only measured value found lies on the other side [weakens]: PASCO's “typical” critical angle is 41.0°, i.e. n =
1.524, 2.1 % too *high*. It comes from another bench (a trapezoid's plane faces, without the round face's blur; the red
just gone; half of a drawn angle measured with a protractor) and is 1.1° off, the size of the drawing errors of Lab 1's
paragraph. So the low n of this table is what the light does, not a forecast of what a class will find: it shows only if
the angle is read to about 0.3°.

**Lab 4, “The light guide: acceptance and loss”** (grade 11, AQA). Points: length {1, 2, 10, 50 m} × the light on the
end {a beam wider than the fibre, a spot 0.2 mm across in the middle} = 8; the axis is the angle at the entrance, 0–45°.
The light meter at the far end takes all the light that comes out; its reading is given as a share of that at 0°. The
spot stands for the laser's beam focused on the end (a lens of 50 mm adds ±0.6° to its angle: *assumption*).

| way | where | what it gives (*computed*) |
|---|---|---|
| the angle at which the meter's reading has halved | wide beam, 1 m | 31.9°: NA 0.529 instead of 0.5 (+6 %); the reading at 30° is already 0.86, with everything still guided: the tilted end catches cos θ of the beam |
| the same at 50 m | wide beam, 50 m | 31.1°: NA 0.517; the steeper light goes a longer way through the fibre |
| the same after dividing by the light entering the end (cos θ and Fresnel's loss) | wide beam, 1 m | 33.1°: NA 0.547 (+9 %), because skew rays are still kept |
| the angle at which the light stops | spot | the reading stays above 0.99 up to 30.0° and halves by 30.1°: NA 0.50 |
| the loss from two lengths, each coupling ±5 % (*assumption*) | 0°, two lengths | 1 and 2 m: ±307 dB/km (nothing is measured); 1 and 10 m: ±34; 1 and 50 m: ±6 |
| one length and the lamp's power, the ends forgotten | 0°, 1 m | the two ends take 7.6 %: read over 1 m as 343 dB/km too much |

### S35.6 Numbers

**Critical angles** (against air; g 435.8 / d 587.6 / 635 / C 656.3 nm): water 48.258 / 48.605 / 48.671 / 48.697°;
acrylic 41.705 / 42.067 / 42.129 / 42.153°; N-BK7 40.921 / 41.245 / 41.304 / 41.327°.
**The blur** (the refracted share, acrylic, 635 nm, R 45 mm, parallel light): 2 mm wide 62.5 % at 1° before the critical
angle, 17.8 % at it, 3.1 % at 0.3° beyond it, none at 0.6°; 1 mm laser 13.6 % at it, none at 0.3°.
**Fresnel** (acrylic, unpolarised, 635 nm): 3.9 % at 0°, 4.9 % at 45°, 8.8 % at 60°, 25 % at 75°, 39 % at 80°. A
polarised laser changes it: at 60° 17.3 % (s) or 0.2 % (p); the 3B laser's polarisation is not printed (Q3).
**The prism as a mirror** (635 nm, 45°): crown 90.9 % (faces 91.8 %, the rest N-BK7's absorption over 40 mm), acrylic
92.4 %, a bare aluminium mirror 90.3 %: total reflection itself loses nothing, the two uncoated faces do. It stays total
up to a tilt of 5.60° (crown) or 4.28° (acrylic) towards the normal; at 6° the crown prism turns 51.6 %. With water
behind the long face 94.3 % leaves into the water and 1.05 % is turned.
**Water** (589 nm, a point 100 mm deep): from straight above 75.0 mm; at 45° two eyes side by side see it 62.6 mm deep,
two eyes one above the other 43.5 mm deep and 19 mm nearer; at 60° 49.3 and 21.3 mm. The window from below has a
half-angle of 48.6°; at 48.5° still 30 % leaves. A flat wall of the tank does not change the limit in the water. A mark
under 50 mm of crown: 33.0 mm deep from straight above, at 45° 26.3 mm (side by side) and 16.8 mm (one above the other).
**The S-bar** (arcs 60 / 90 / 120 mm, far end, no bulk loss). *The whole end lit*: in the air at 0° 90.6 / 92.4 / 92.4
%; at 45° 55 / 73 / 83 %; in water at 0° 1.0 / 8.5 / 23 %. In water a part of what arrives had left the bar and came
back through the water; with R = 90 mm 8.5 % arrives at 0° (all of it guided), 18.7 % at 20° (7.8 % guided all the way),
6.6 % at 60° (none guided). *A 2 mm light* (R 90 mm, 0°): in the air 92 % at every height; in water 1.6 to 31 % by the
height it enters at, 31 % in the middle (R 60 mm: 0.8 %, R 120 mm: 12 %). So in water the number belongs to one bar and
one ray, and the screen reads out the two parts separately. The rule behind it: a ray along the axis is kept above R = a
(n₁ + n₂)/(n₁ − n₂) = 50.8 mm in the air, 177 mm in water (2845 of 2845 rays obey r cos β ≥ (R + a) n₂/n₁). Any ray
entering a straight acrylic rod in the air is kept (√(n² − 1) = 1.106 > 1); in water only up to 42.1°. A smooth water
jet of 5 mm would keep axial light above R = 18 mm, and a jet's own R at the hole is twice the head: it would show no
loss, and what the demonstration shows is its ripples, which we cannot compute.
**The fibre**: 30.0° each side; at 30° 364 reflections a metre; 5.039 ns/m along the axis, up to 0.310 ns/m later for
the steepest ray; the maker's limit leaves 95.5 % after 1 m, 63 % after 10 m, 10 % after 50 m.

**A bend of the fibre** (loss in dB; Monte Carlo of 16,000 rays, standard error at most 0.1 dB up to 7.5 mm for one
turn, 0.3 dB for the S, 0.03 dB from 13 mm). Each cell gives three launches: *the aperture filled evenly / a Gaussian
far field 30° wide at half height / a Gaussian of 18° at 1/e²*. “Bare everywhere” loses nothing (0.00) in every case
computed, from 3 mm up.

| bend, R, mm | black jacket (what enters the cladding is lost) | bare in the bend, jacketed after it | measured |
|---|---|---|---|
| one turn 3 | 8.48 / 7.31 / 6.72 | 2.13 / 1.90 / 1.76 | 1.95 (L) |
| 6 | 6.70 / 5.33 / 4.66 | 1.05 / 0.78 / 0.64 | 1.08 (L) |
| 13 | 2.43 / 1.44 / 0.98 | 0.34 / 0.15 / 0.06 | 0.28 (L) |
| 25 | 0.55 / 0.16 / 0.03 | 0.12 / 0.03 / 0.01 | 0.06 (L) |
| 35 | 0.34 / 0.08 / 0.01 | 0.09 / 0.02 / 0.00 | 0.03 (L) |
| an S of two half-turns 7.5 | 13.4 / 13.5 / 13.5 | 1.65 / 1.56 / 1.50 | 4.0 (H) |
| 15 | 2.38 / 1.64 / 1.31 | 0.57 / 0.33 / 0.23 | 1.0 (H) |
| 25 | 0.89 / 0.34 / 0.14 | 0.28 / 0.10 / 0.04 | 0.35 (H) |
| 35 | 0.56 / 0.16 / 0.04 | 0.17 / 0.05 / 0.01 | 0.3 (H) |
| a quarter bend 25 | 0.49 / 0.14 / 0.03 | 0.12 / 0.03 / 0.01 | ≤ 0.5 (the maker's limit) |

With the turn's angle (30 / 90 / 180 / 360°, even launch, 8,000 rays) the loss at 13 mm is 0.99 / 1.53 / 1.91 / 2.40 dB
with the black jacket and 0.22 / 0.31 / 0.32 / 0.33 dB bare in the bend; at 3 mm the bare bend gives 2.80 / 1.83 / 2.29
/ 2.18 dB, not a steady growth: light that is outside the core's guided range at one angle is back in it at another.

(L) Losada et al. 2016, Fig. 7, one turn, «a very wide LED source» at 660 nm; for a simulated link the paper takes an
LED «with a FWHM of 30°»; (H) Huang et al. 2024, Fig. 8, a 520 nm laser diode, launch not stated, an S round two
spindles, each taken here as wrapped by 180°. Both read off the plots by eye (about ±0.05 dB, ±0.2 dB). What this says:
- [useful] the limits “black jacket” and “bare everywhere” enclose (L) at every radius **if** the launch is wide (even,
  or 30° at half height), which is what the paper says of its source. The launch is the free assumption: with 18° the
  upper limit falls below (L) at 25 and 35 mm (0.03 and 0.01 against 0.06 and 0.03 dB).
- [neutral] (H) lies between the limits for an evenly filled aperture; with narrower light the upper limit is below it
  at 35 mm (30°) and at 25 and 35 mm (18°). Its launch being unknown, it neither supports nor contradicts the model. The
  world shows (L) only.
- [neutral] the column “bare in the bend” with an even launch lies within 10 % of (L) at 3 and 6 mm, 20 % above it at 13
  mm, two to three times above it at 25–35 mm; with 30° it is below (L) from 6 mm on. We found nothing in either paper
  on what surrounds the bent fibre optically: the agreement at small radii is a hypothesis.
- [weakens] the dependence on the angle does **not** agree. Losada's Fig. 3 is flat up to a cut-off (9° for 3 mm, 16°
  for 13 mm) and then rises steeply (about 16 dB at 26° for 3 mm); the models give 2.1–3.8 dB (bare) or 6–12 dB (jacket)
  over 0–30° at 3 mm. The world shows the total loss with its band and does not offer the angular curve as a prediction
  (Explore 5's axis is the turn's angle).
- [weakens] the turns below 25 mm are tighter than the maker allows; whatever the stretching does to the index and the
  section there is in the measurements and not in the model.

*After the implementation (W35, 2026-12-26).* All numbers above are reproduced by the world; three last digits change: an edge read instead of the middle gives
1.467 (not 1.468), 1.5° RMS drawings give ±0.024 (not ±0.023), 5 mm off with both angles read on the scale 1.383 (not 1.384). The world's laser reading on R 45 mm is 42.322° / 1.4852, since it joins positions 0.1° apart;
the 42.30° / 1.486 here is right (a closed form gives 42.305° / 1.4857). The bend's table was computed again with 16,000 rays (README §1), within the errors stated. **Two statements above are wrong** [error in
earlier]: in the S-bar in water (line 171) not «most of the light» leaves at the first bend but 40 %, and 48 % at the second (0°; beyond 42° it leaves before the
first); Losada et al.'s points (line 330) have not «about ±0.05 dB» but the standard deviations that Fig. 7 shows, ±0.28, ±0.16 and ±0.10 dB at 3, 6 and 13 mm (at 25 mm none to see), so the
agreement of «bare in the bend» is within two of them, and says little. Light in the S-bar in the air comes out 1.33–1.37 ns after it entered. The fibre is drawn to scale, its first 8 mm. Added: the light the round
face sends back; the cell's reflected light with its wall's to and fro; the cell's angles end at 84° and 82°. Size 2.09 MB (estimate 4.0), CPU 130 s (0.20 h).
Lab 4 shows the light at the far end and through the sides instead of the reflections. The radii run upwards.

### S35.7 Budgets

*Measured here* (`s35_budgets.txt`, float32, zlib), with exactly the rays that are drawn: the disc with the lamp 134 kB
(into, 86 positions) and 112 kB (out of, 69 positions), with the laser 27 and 25 kB; Lab 3 with the lamp 107 kB, with
the laser 36 kB (97 positions); at most 12 s of CPU a point under the host's load (upper bounds). *Estimates* for the
rest.

| atlas | points | MB |
|---|---|---|
| Explore 1 / 2 / 3 / 4 / 5 | 12 / 10 / 3 / 5 / 8 | 0.87 / 0.59 / 0.12 / 0.29 / 0.23 |
| Lab 1 / 2 / 3 / 4 | 8 / 12 / 12 / 8 | 0.31 / 0.23 / 0.84 / 0.16 |
| two recordings | 2 | 0.39 |
| **world** | 78 | **4.0 MB, 0.20 h of CPU** |

Within the targets (150 kB, 6 MB, 12 MB). The limits that hold it there: Lab 3 steps by 5° far from the critical angle
and draws three rays, not five (with 2° and five rays its point is 242 kB); drawing every computed ray would take 5.9 MB
a point. The readouts lose nothing by the 20 × 5 rays: the 1 % reading is 42.495° against 42.496° with 101 × 41.
[weakens] AB4's estimate for S37 was ten times too low in CPU (0.08 → 0.88 h) for its white light; the same factor here
would be 2 h, still within a record job.

### S35.8 Idealisations, risks, questions

**Idealisations (drawer, `STATUS.md`)**: the filament evenly bright, its light spread evenly within ±0.5°; the laser's
beam parallel and evenly bright over 1 mm; polished faces without scatter (the visible track of a ray on the matt base
is drawn, not computed); school acrylic without bulk absorption; the unnamed glass as N-BK7; the S-bar's radii; the
fibre's cladding index from the printed NA; the change of the fibre's index and section in a bend, elastic or lasting,
left out (the outer side is stretched by 2 % at 25 mm, 17 % at 3 mm); the fibre's loss the same at every angle but for
the path; Fresnel's mean of s and p.

**Risks**: (1) `Cylinder` and `Torus` touch `core.optics.rays`, on which S34, S36 and S37 rest: a new branch only, the
old shapes bit for bit (a test on their built points); the engine commit re-keys every world anyway, so it goes in with
AB3's other engine step. (2) A reader may take the bend's agreement with one paper for a validation: the text above goes
into the drawer. (3) Acrylics differ by 0.008 in n (1.485–1.493 at 589 nm, eight sources), 0.27° in the critical angle:
as much as Lab 1's reading error (0.005) and the shift by a laser's width in Lab 3 (0.005), so “the true n” of a class's
own block is known no better than that, and the drawer says so. (4) The low n of Lab 3 may be taken for a forecast;
PASCO's one measured value errs the other way.

**Questions, the recommendation first**
1. *The fibre's bend: show both limits for three launches with the measured points, or one model?* **The limits.** One
   model would claim what the sources do not say.
2. *A second fibre (NA 0.3) or a glass rod?* **No**: one fibre and one bar carry the topic; a rod adds no new law.
3. *The laser's polarisation?* **Unpolarised mean, the s–p band in the readout**, until a maker's value is found; the
   first point to settle by measuring a real kit.
4. *The scale's reading code of S34?* **Move it to a shared helper in the same commit** (S34 is re-keyed by the engine
   commit in any case); a copy is the fallback.
5. *A water jet?* **Not built**, a drawer note with the numbers of §S35.6.
6. *IB's guide* is not public to us: **keep the plan's row unquoted**.
7. *Turns below the maker's minimum radius (13, 6, 3 mm)?* **Keep them, labelled**: they carry the effect and are what
   was measured; 25 mm alone would show about half a decibel at most.
8. *Which reading error stands beside the labs' numbers?* **Two bands**, an even ±0.5° and 1.5° RMS: PASCO's examples
   contain both.

**Order of work**: the engine (sector, torus, light guide, acrylic) with its tests; the disc (Explore 1, Labs 1 and 3,
Watch 1); the plate, prism and water (Explore 2, 3, Lab 2); the guide (Explore 4, 5, Lab 4, Watch 2).

### S35.9 Scripts and sources

**Scripts** (`explore_AB3_2026-12-25/`; each prints its second method): `s35_shapes` (sector, torus), `s35_common`
(indices, critical angles, Fresnel), `s35_disc` (Labs 1, 3; the blur, the light's spread, the criterion; PASCO's
tables), `s35_plate` (Lab 2), `s35_prism_water`, `s35_sbar`, `s35_guide` with `s35_guide_scene` (the fibre),
`s35_budgets`, `nbk7_check` (the prism's bulk loss), `quotes_check_s35`.

**Sources** (fetched on 2026-12-25 with a generic client name; the first 16 digits of the file's sha256; texts kept
outside the repository)

| what | where | for | sha256 |
|---|---|---|---|
| FIPI, grade 9 exam in physics 2026, specification | doc.fipi.ru, `fi_9_2026.zip` | the exam's kit № 4 | 777c09652f653e15 |
| FRP 7–9, FRP 10–11, AQA 7408, AP 2 CED, PhET's model notes | AB4's downloads (`explore_AB4_2026-12-19/sources_checked.txt`) | §S35.2, §S35.1 | as there |
| LD Didactic 459 44, 459 45, 459 46, 459 52, 465 47 | the maker's shop pages | the blocks | dbf826e9b72a1d28, dcf786e6cb752225, 86812754622472d4, bd9c39dfedc03b63, 23f67b1cfcb2ac0f |
| 3B Scientific 1003058 | the maker's shop page | disc, laser | 4b078961a7bac59e |
| Eisco PH0566B, PH0570D, PH0570E, PH0587, PH0602A | the maker's product pages (eiscolabs.com) | the glass block and half-cylinders, the S-bar, the ray box | 2a9aeab2743eba8d, cbff2c860b98df3f, cb18842ed5327a9d, b1a43304766f69d2, 0f2652c5d7627e59 |
| PASCO OS-8515C, manual with teacher's guide | PDF | acrylic's index; a class's tables | 33fdc825269d2c28 |
| Mitsubishi Chemical, Eska CK-40 (3 April 2019); CK-80 | PDF | the fibre | c5d96953112d22c9, 0c64ebca676c4156 |
| Losada, López, Mateo, Opt. Express 24, 15710 (2016), CC BY 3.0 | zaguan.unizar.es/record/58494 | bend loss, read off Figs. 3 and 7 | 91367687e7991039 |
| Huang et al. 2024, accepted manuscript, NSF PAR 10537770 | par.nsf.gov | bend loss, read off Fig. 8 | a8bcf5b76440e944 |
| Beadie et al., Appl. Opt. 54, F139 (2015), coefficients | refractiveindex.info, CC0 1.0 | acrylic's n(λ) | b7175841d460e8b9 |
| Zhang et al., two makers' acrylics, tables n, κ | refractiveindex.info, CC0 1.0 | the bands of κ and n | df9b6d00e9fb685a, 334f57016d16170e |
| Sultanova et al. 2009; Szczurowski 2013; Tsuda et al. 2018 | refractiveindex.info, CC0 1.0 | the band of n | 7ab2a92e75476c29, 84dfdc6a162d0d86, cc65fbf3e23e7119 |

Not obtained: IB's guide; the S-bar's radii; the name of the glass of Eisco's blocks; the width of 3B's laser beam; a
ray box's slit and filament sizes; a flint half-cylinder; several shops' pages (refused or timed out; left alone).

---

## Part B. S29 `s29_magnetic_field` “The magnetic field of magnets and currents; Oersted's experiment; the electromagnet”, and the engine step E-MAG

Section of the AB3 design (step d29, 2026-12-25; corrected after the independent review, step p29, 2026-12-26). Every number
marked *computed* comes from a script of `explore_AB3_2026-12-25/` (its output beside it as `*.txt`); *assumed* values carry their band.
«…» is a quotation of a read text (checked by `quotes_check_s29.py`), “…” a name of this design. Tags: [useful], [neutral],
[weakens], [error in earlier].

### 1. Decisions in brief

1. **One world, five Explore screens, Watch, Lab work in five parts** — one part for each FRP lab of the topic (four of
   grade 8, one of grade 11). Laws: Biot–Savart, superposition, the torque and force on a magnet, a magnet's own
   demagnetisation, B(H) of iron with hysteresis. Real kit with printed data (§3): PHYWE's compass needles, LD's straight
   conductor, loops, stretchable coil, Hall probe, U-core and coils, an AlNiCo5 school bar magnet, a 0.01 g school balance.
2. **What it computes that school simulations draw.** PhET's *Faraday's Electromagnetic Lab*: «The bar magnet (see
   `BarMagnet`) is based on a dipole magnet model. It is not feasible to implement a numerical model of a bar magnet's
   B-field directly, as it relies on double integrals.» Its field is read from three grids made beforehand: «the bar magnet
   was modeled in MathCAD as a horizontal cylinder», and «there is no support for multiple magnets». Its electromagnet has
   no iron. Its compass on the bar-magnet screen does swing: it «Behaves like a real compass. The needle aligns with the
   field over time, and exhibits inertia, angular velocity, angular acceleration, and wobble.» W. Fendt's wire applet: «The
   influence of the earth's magnetic field is neglected in this simulation.» MIT's TEAL applet computes «the dynamics of
   their interaction» of a wire and a needle. So neither a swinging needle nor a finite magnet's field is new [neutral].
   What differs here: the needle turns in the Earth's real field against its pivot's friction, a bar magnet follows its
   material's published curve and feels its neighbour, filings turn against friction, the iron core has hysteresis and a
   gap; the fields are closed forms at 0.5–3 µs a point (*computed*). No claim of being first is made: the search was short
   (PhET, W. Fendt, MIT, National MagLab).
3. **Four results that shaped the bench** (*computed*, §6). (a) A 100 mm compass needle under a wire at 3 cm reads B
   13–41 % low (1–5 A) by the tangent rule, because its poles leave the wire's neighbourhood; the bench uses the 50 mm
   needle (4–19 %) and shows why. (b) Without tapping, filings show practically nothing round one wire: even at 20 A only
   the rods within 3.5 mm of its axis turn. With 30 taps circles appear, to 11 mm at 5 A and 44 mm at 20 A if a tap lifts
   the rods for 20 ms and does not spin them; that assumption carries the radii (6–87 mm at 20 A over its band, §5.0)
   [weakens]. In every case the card needs LD's 20 A apparatus, not a battery. (c) The school's AlNiCo bar is not a uniform
   magnet: 0.80 of its remanence on average, 0.30 at the pole face; cut in two, each half keeps 0.29 of the moment, not
   0.50; pushed against its like pole it loses 7 % for good, and its attraction and repulsion at the same 10 mm differ by
   34 %. A weaker sintered grade gives 0.30, 7 % and 34 %: the lesson survives the grade [useful]. (d) A closed U-core
   holds its yoke with 160–200 N after the current is off, a sheet of paper (0.1 mm) leaves about 35 N, 0.5 mm leaves 2 N:
   remanence and the air gap in one experiment.
4. **E-MAG is one new core module plus extensions** (§4): `core.em.magnetic_field` (currents, coils, magnets, field maps as
   sources with B(points), on `core.em.induction`'s own closed forms; forces, torques; field lines), WMM2025 and the
   magnets' curves as data, a force and B at points for `core.em.magnetostatics`; and phenomenology in `theories.models`
   (permanent magnet with its curve, needle, filings, gapped hysteretic core, Hall probe). It covers S30's list M1–M7
   (§4.4).
5. **Overlap.** S31 (`s31_induction`) moves a magnet through the same coils and measures the EMF; here nothing induces: B
   and forces at rest. S46 uses the same U-core as a transformer. S30 has the force on conductors, motors and the beam; two
   parallel wires are S30's. Links: S29 ↔ S30, S31, S46.

### 2. Curriculum

| programme | what it asks (quoted) | where |
|---|---|---|
| FRP basic, grade 8, content | «Постоянные магниты. Взаимодействие постоянных магнитов. Магнитное поле. Магнитное поле Земли и его значение для жизни на Земле. Опыт Эрстеда. Магнитное поле электрического тока. Применение электромагнитов в технике.» | all screens |
| — demonstrations | «Моделирование невозможности разделения полюсов магнита. Моделирование магнитных полей постоянных магнитов. Опыт Эрстеда. Магнитное поле тока. Электромагнит.» | Watch, “Field pictures”, “Magnets”, “Electromagnet” |
| — labs | «Исследование магнитного взаимодействия постоянных магнитов.» · «Изучение магнитного поля постоянных магнитов при их объединении и разделении.» · «Исследование действия электрического тока на магнитную стрелку.» · «Опыты, демонстрирующие зависимость силы взаимодействия катушки с током и магнита от силы тока и направления тока в катушке.» | Lab parts 2, 3, 1, 5 |
| FRP basic, grade 11, content | «Вектор магнитной индукции. Принцип суперпозиции магнитных полей. Линии магнитной индукции. Картина линий магнитной индукции поля постоянных магнитов.»; «Картина линий индукции магнитного поля длинного прямого проводника и замкнутого кольцевого проводника, катушки с током. Опыт Эрстеда.» | “Field pictures”, “Magnets” |
| — demonstrations, lab | «Линии индукции магнитного поля.»; «Изучение магнитного поля катушки с током.» | “Coil”, Lab part 4 |
| AP Physics 2, unit 12 | «Magnetic fields can be produced by magnetic dipoles or combinations of dipoles, but never by monopoles.»; «No magnetic north pole is ever found in isolation from a south pole. For example, if a bar magnet is broken in half, both halves are magnetic dipoles.»; «is proportional to the magnitude of the current in the wire and inversely proportional to the perpendicular distance»; «It is not a constant for a material and varies based on many factors» (permeability); the desktop task «Give students a battery, three light bulbs, wire, and a cheap compass.» | parts 1, 3; “Electromagnet” |
| AQA 7408 | the wire's field through «μ0 relates to the magnetic flux density due to a current-carrying wire in free space»; required practical 10 (force on a wire) is S30's | “Field pictures”, part 4 |
| IB 2025 | topic D.2 as `planned.json` lists it; the guide is not public: no quotation | — |

The AP task works with a real battery (*computed*, 50 mm needle, wire 10 / 20 mm above it, lamps' 0.25, 0.5, 0.75 A): 14.3,
22.9, 29.0° / 8.4, 15.8, 22.0° in Moscow, 9.3, 16.1, 21.2° / 5.0, 9.8, 14.2° in Nicosia.

### 3. The bench's kit

| part | printed (source) | not printed: *assumed*, band, effect |
|---|---|---|
| compass needle | PHYWE 06314-02 «Magnetic needle, l 50mm, 10 pc.», 06314-01 «l = 100 mm», «With agate cap for needle base (06316-00).»; the scale of their magnetometer 06355-00 «in steps of 2°.» | shape a thin rhombus, steel 7850 kg/m³, magnetisation 0.30 MA/m (0.15–0.50): decides only the period (50 mm in Moscow 2.54 s, 3.60–1.97), **not** the deflection. Pivot: one dry torque τ/m = 0.38 µT, the same everywhere: a dead band of 1.3° in Moscow (0.2 sharp – 5 worn), 0.77° in Nicosia's stronger field; chosen from a teaching sheet's demand that the needle «can perform at least 5 to 6 full oscillations» (5.5 swings from 30° in Moscow, *computed*) |
| straight conductor | LD 516 235: length 40 cm, diameter 4 mm, 20 A; the filings' card LD 560 15: «Two-piece plastic plate for scattering iron filings to illustrate» lines of force, «Sustained: 12 A», «Max. 1 min: 20 A» | the wire is short: at 2, 3, 5, 10 cm from its middle B is 0.994, 0.988, 0.967, 0.880 of µ₀I/2πd. The leads 0.5 m aside: 0.03° at 3 A for the needle under the wire, but not small on the card (§5.0) |
| loops | LD 516 235: 40, 80, 120 mm | — |
| the filings' card | LD 560 15 (above); for a loop and a coil LD's acrylic cases 560 702 (straight), 560 703 (circular), 560 704 (spiral conductor): «Dimensions: 18 cm x 12 cm x 3.5 cm», in the set 560 701 «maximum current: 20 A» | the card is 18 × 12 cm; the diameters and turns of 560 703/704 are not printed, so the pictures take the loop Ø80 and the 30 turns over 15 cm of 516 235 and 516 242: stated |
| coil | LD 516 242: «Number of turns: 30», «Coil diameter: 80 mm», «Coil length: 42 cm», «Current: max. 10 A, short-term 20 A» | turns at a uniform pitch over the set length (a helix gives 0.7·10⁻⁴ less at the centre, *computed*) |
| Hall probe | LD axial B-sensor 524 0382: «Measuring ranges: ±10/±30/±100/±300/±1000 mT», «Measurement error: ±2 % plus 0.5 % of the range limit value», zeroing by «Compensation» | the sensor's size 1 × 1 × 3 mm (effect 1.4·10⁻⁵); its zero before compensation 0.3 mT |
| bar magnets | supermagnete EDU-7: «This small cuboid AlNiCo bar measures 60 mm x 15 mm x 6 mm», 37 g, poles on the 15 × 6 mm ends | the material's curve: cast Alnico 5 of Arnold (B_r 1250 mT, H_c 51 kA/m, recoil permeability 3.7 printed; the curve read off the vector figure gives 1245.5 mT, 51.25 kA/m, 43.65 kJ/m³ against the printed 43.8). The maker of EDU-7 prints no curve, and its 37 g in 5.4 cm³ are 6.85 g/cm³ against Arnold's 7.31: a lighter, sintered grade is possible. Band: Eclipse's sintered Alnico 5 (1.15 T, 48 kA/m; Arnold's curve scaled to them): moment −7 %, forces at 10 mm −14 %, a half's moment 0.297, the loss 6.5 %. The irreversible effects are **a hypothesis until a real bar is measured** |
| ferrite, NdFeB of the same shape | the materials only: Eclipse Y30 B_r 370–400 mT, H_cB 175–210, H_cJ 180–220 kA/m (its C5: 380, 191, 199, used here); N42 `core.data_alloys.NDFEB_N42` (B_r 1.29–1.32 T, H_cJ ≥ 955 kA/m) | **No maker's bar of 60 × 15 × 6 mm magnetised along its length was found**: bars made to order, said on the screen. Recoil permeability 1.1 / 1.05 (1.05–1.2 / 1.03–1.1): the force at 10 mm moves by +1.3…−2.4 % / +0.5…−1.3 %. Ferrite's line ends at a knee, 187 kA/m (172–206), derived from the printed pair H_cB, H_cJ |
| filings | LD iron powder 514 73 «Amount: 250 g», no grain size | rods 1 mm long, 4 : 1, μ 0.3 (0.5–2 mm, 3–8 : 1, 0.2–0.5: the no-tap threshold 0.4–2.6 mT); a tap = a hop of 20 ms (0.5 mm high) |
| iron core and coils | LD 562 11 with coils 562 13 / 14 / 15 (250 / 500 / 1000 turns, 5 / 2.5 / 1.25 A): exist in `theories.models.iron_core` with LD's own measured loop | above 0.99 T (0.94 A) the fitted curve is extrapolated: 200 N held after 2.5 A, 160 N by LD's drawn branch alone. Path length 0.48 m (0.41–0.56): the remanent pull through paper 28–43 N, at contact unchanged. Winding length 70 mm (60–78), not printed: the force per ampere of part 5 −10…+8 %, more than any reading error |
| balance | KERN EMB 2000-2: 2000 g, d 0.01 g, linearity ±0.05 g, a plastic plate Ø 150 mm | iron parts inside the balance: not printed; the magnet stands on a 100 mm wooden block, fastened to it; block and brass ballast 800 g together hold it down against a pull upwards |
| Earth's field | WMM2025 (NOAA/BGS): H 16.65 µT in Moscow, 28.21 µT in Nicosia (2026.0) | a building's iron distorts it; not modelled |

**Not used**, and why: 3B's Oersted device 1009710 («a length of 3 mm» for its needle is evidently a misprint; no height of
the wire is printed; 5 A); LD's needle 513 11 (its page is gone). [neutral]

**The kit's own published measurements** test the engine (`s29_coil.txt`, `emag.txt`): LD's loops B(x), three tables of
13–21 points: rms 0.004–0.007 mT, scales 1.004–1.027 [useful]; the straight wire at r = 3 … 43 mm: scale 0.965 [useful];
Vokoun et al. (2009), magnets 3 mm across in contact: our integral 2.758, 3.114, 3.201 N is their calculated 2.76, 3.11,
3.20 N, the measured are 2.63, 2.91, 3.40 N (within 7 %) [useful]. LD's coil table (30 turns, 20 A, 8–40 cm) lies 0.5–13 %
**above** the finite coil, and from 20 cm on 3–9 % above even μ₀NI/L, which no coil of that length can exceed: those data
carry a systematic error that the leaflet does not discuss (it finds «good agreement» with the long-coil formula, itself
13 % too high at 15 cm). [weakens] The bench shows the computed field and cites the table only here.

### 4. The engine step E-MAG

#### 4.1 Exists and is enough
`core.em.induction`: `Cylinder`, `Sphere`, `DiametricCylinder`, `Loop`, `Winding` (circular, square, wound turns),
`flux_linkage`, `dlinkage_dz` (the coil–magnet force: F = I dΨ/dz) and, private, `_segment_B`, the closed form of a straight
segment. `core.data_alloys`: `NDFEB_N42` with its bands. `core.em.magnetostatics`: the 3-D solver with nonlinear iron; a
permanent magnet in it needs no new code (a `Winding` of thickness 0 carrying B_r ℓ/(μ₀μ_rec) around a `Box` of
`Linear(mu_rec)`). `theories.models.iron_core`: `ld_material`, `ld_winding`, `ld_field_problem`, `PinningHysteresis.B_of_H`.
`core.mechanics` (DOP853 with events), `instruments_electric` (87V, supplies).

#### 4.2 New in `core` (accepted law)

**`core/em/magnetic_field.py`** (the magnetostatic half of plan M3). Sources with one method `B(X)`, X (…, 3) m → T:
- `Filament(points, current, closed=False, radius=0)`: straight segments by `induction._segment_B`, made public as
  `segment_B`: no second copy.
- `Coil(winding: induction.Winding, current, centre, axis)`: thick and thin, circular (elliptic integrals; Bulirsch's cel
  for a sheet, Derby & Olbert 2010) or square; discrete turns as a list of loops.
- `Magnet(body, centre, axis)` with `body` an `induction.Cylinder | Sphere | DiametricCylinder` (which gain `B_rz(r, z)`,
  also inside) or the new `Cuboid(size, Br)` (two charge sheets, closed form in and out).
- `Dipole`, `Uniform`, `FieldMap(axes, B, symmetry)` (a table solved offline, trilinear or cubic, S30's yoke), `Field([…])`
  (superposition).
- `force_on_current(path, field, about, density=False)`, `force_on_coil`, `force_on_magnet(magnet, field, about)` → (F N, T
  N·m): ∮I dl × B, and ∮(M·n)B dS over the pole faces.
- `field_line(field, seeds, length, inside=None, near=None)`: dx/ds = ±B/|B|, all the seeds of a picture in one batch, RK4
  with a step of a fifth of the distance to the nearest magnet's surface, 0.1–3 mm (27 lines round two bars: 4.3 s; half the
  step moves no line by more than 0.001 mm, eight times as many cells by 0.13 mm), DOP853 for one line in the tests; a line
  stops at a magnet's face, or goes on only with a B that holds inside too (with the outside formula the direction flips at
  the face and the integration stalls: it did in the prototype); `flux_seeds(…)` (§5.0).

Refusals: `magnetics.on_current` (a point inside a wire or on a current sheet), `magnetics.inside_magnet` for a force on a
body that overlaps a source, `magnetics.outside_map`, `magnetics.null_point` (a line that reaches B = 0),
`magnetics.bad_input`. Valid for steady currents and rigid magnetisation; a magnet's reaction to another's field is §4.3.

| check (prototype `emag.py`) | second method | got | tolerance in the test |
|---|---|---|---|
| straight segment | infinite wire, 200 m | 2·10⁻⁸ | 1·10⁻⁷ |
| loop, any point | polygon of 4000 sides, equal area | 5·10⁻¹⁴ | 1·10⁻¹⁰ |
| current sheet, in and out | 640 loops; axis formula; `induction.Cylinder.B_r` | 2·10⁻¹⁵ | 1·10⁻¹² |
| cuboid, out / in | 640 rectangular turns | 4·10⁻¹⁵ / 2·10⁻¹⁵ | 1·10⁻¹² |
| div B, curl B outside | differences | 6·10⁻⁷ | 1·10⁻⁵ |
| force and torque, shifted bars | pole charges against bound currents; Newton's third law | 6·10⁻¹⁵, 1·10⁻¹⁴ | 1·10⁻⁹ |
| force on a wire | μ₀I²ℓ/2πd | 8·10⁻⁸ | 1·10⁻⁷ |
| field line | dipole r = L sin²θ; r A_φ constant (cylinder) | 3·10⁻⁹, 2·10⁻¹⁰ | 1·10⁻⁸ |

**`core/em/geomagnetic.py`**: `earth_field(lat, lon, height, year) -> {X, Y, Z, H, F, I, D}` from WMM2025's printed
coefficients (public domain), Schmidt harmonics on WGS 84; refuses a year outside 2025.0–2030.0
(`geomagnetic.outside_epoch`). Check: the model's twelve printed test values, largest difference 0.05 nT (they are printed
to 0.1); S30's IGRF-14 as an independent model.

**`core/em/magnetostatics.py`, extended**: `Solution.pull(axis, at)` (Maxwell's stress over a plane in air, from the
octants), `Solution.B_at(points)`, and `u_core_problem(…, h_edge=None)`: the spacing at the poles' edges. **The existing
grid is too coarse for a force** (*computed*, `s29_gap_grid.txt`): on 5 mm the stress and −dW′/dgap agree within 1 % (gaps
1–5 mm) and both are wrong together; the pull at 0.5, 1, 2, 5 mm and 1 A is 15, 14, 12, 6 % above the closed form for two
flush poles, (μ₀U²A/2g²)(1 + Pg/πA) with U = Bg/μ₀ at mid-pole; h 2.5 mm everywhere still leaves 31.01 N (−dW′/dgap 31.21)
at 2 mm, 1 A. With the edges at gap/2 or finer (gap at 0.5 mm) 1.8, 1.7, 1.8, 5.1 %; the closed form leaves out the
corners. Test: the refined grid within 3 % of it at gaps ≤ 2 mm, −dW′/dgap within 3 % (got 2.3 %). [weakens: any force
from the unrefined grid] **The gapped inductances move too** [error in earlier]: at 1 A and gaps of 0.5 / 1 mm the coil's
flux linkage is 6.3 / 6.7 % too high on 5 mm and 2.3 / 2.2 % on the default 2.5 mm, against edges of 0.5 mm
(`s29_gap_factor_3.txt`). No world's code calls the gapped problem today; the docstring of `ld_field_problem` must state the
error, and `h_edge` serves both. Known error to state: the self-stress of a magnet cut by a coarse grid is not zero (0.06 N
for N42 at 20 mm, h 3 mm): the magnet's own field must be subtracted as a closed form.

#### 4.3 New in `theories` (phenomenology with fitted or assumed parameters)

- **`theories/models/permanent_magnet.py`**: `MagnetMaterial(curve | Br, mu_rec, H_cB, H_cJ)`; `BarMagnet(size, material,
  cells)`; `equilibrate(bars, H_ext=0, history=True)`; `pull(b2, b1)`. The bar is cut into cuboids magnetised along its
  axis; H at each centre is the sum of all charge sheets; J = f(H) on the major curve, or on a recoil line that starts at
  the lowest field the cell has met and ends on the major curve. The curves go to `core.data_alloys` beside `NDFEB_N42`:
  cast Alnico 5 (points read off the figure), sintered Alnico 5, ferrite Y30 (low, C5, high). Ferrite: a line of μ_rec down
  to a knee, then the straight drop to J = 0 at H_cJ; the knee follows from the two printed coercivities, as B = 0 at H_cB
  [error in earlier: a line without an end gives H_cB 275 kA/m, printed 175–210]. NdFeB stays on its line (its lowest H at 1
  mm is −852 kA/m, H_cJ ≥ 955). Newton with a bounded step, nonlinear Gauss–Seidel sweeps when it cycles on the curve's
  kinks (they descend a convex energy). Cells: 48 × 8 × 4 graded to 0.2 mm at the poles, a quarter solved by symmetry; 72 ×
  12 × 6 change B by 0.1 %, J by 0.1 %, the pole layer 0.305 to 0.299 of B_r. Checks (`cells.txt`): a linear magnet of
  μ_rec 3.7 against the 3-D solver extrapolated in h: flux 1.0008, B before the pole 0.9994 and 1.0012; force by pole
  charges against Maxwell's stress 5·10⁻⁴. Left out: magnetisation across the axis (allowing it isotropically moves the flux
  by 0.6 % and B at 10 mm by 4 %), time and temperature. Refuses a field beyond the curve (`permanent_magnet.off_curve`).
- **`theories/models/magnetic_needle.py`**: `Needle(length, M, density)`, `Pivot(torque_per_moment)` (T; one pivot, one
  torque at every place: the dead band asin(τ/mH) follows), `deflections(needle, field)` (all equilibria with their
  stability), `rests(needle, field, pivot)` (the angles between which it can stay), `swing(needle, field, phi0, pivot,
  viscous)` (dry friction by pieces between stops). Checks: the work of the field between two turns equals τ times the angle
  (1.0000000); torque in a uniform field exact; under an infinite wire a closed form with a logarithm (8·10⁻⁸); the period
  at 60° against K(sin 30°) (5.45713 s both).
- **`theories/models/iron_filings.py`**: `Filing(length, aspect, mu)`, `threshold()`, `settle(field, n, taps, hop, spin,
  seed)` → places and angles. §5.0. Checks: one hop by Jacobi's cd against DOP853 (10 digits); N_a + 2N_b = 1.
- **`theories/models/iron_core.py`, extended**: `GappedCore(geometry, gap, k=None)`: H ℓ_e + 2δB/μ₀ = NI with the hysteretic
  B(H) and its state along a current path, **at every gap**; the pull k B²A/μ₀ of the two faces. k(gap, B), the fringe and
  the leakage, is a table from the 3-D solver with refined edges on the rising curve (`s29_gap_factor_1.txt`, `_4.txt`),
  over a circuit of the 3-D frame's own path, 0.41 m (flux cuts the corners; the centre line's 0.48 m, with which the engine
  reads LD's loop, belongs to its calibration): from 0.1 to 2.5 A 1.21–1.23 at 5 mm, 1.04–1.07 at 2 mm, 1.02–0.91 at 1 mm,
  1.00–0.87 at 0.5 mm, 0.98–0.92 through paper; at contact 1 [error in earlier: the draft switched to the single-valued 3-D
  law from 0.5 mm on, where the falling current still pulls 1.24–4.2 times as hard as the rising one at 1–0.1 A (1 mm:
  1.16–2.9; 2 mm: 1.12–2.2; 5 mm: 1.03–1.2)]. Second method for the states that a rising curve does not contain: the
  descending branch as the iron's local law in 3-D (`_2.txt`). At 1, 0.25 and 0 A on the way back the pull over the square
  of the poles' flux is that of the rising curve at the same flux within 1 %, and the share of the limb's flux that reaches
  the poles within 0.8 % with a current; with none it is 1–6 % larger (less of it leaks): k holds on every branch, and is
  2–13 % low for the pull that remains (0.1–2 mm) [useful]. The screen's pull (circuit times k) lies 1–7 % under the 3-D
  solver's own at 0.5–5 mm and 8–18 % under it through paper (`_4.txt`), because the 3-D frame's path is 0.07 m shorter
  than the one that returns LD's loop from its curve: the band of the absolute pull.
- **`theories/models/instruments_magnetic.py`**: `HallProbe(range, tilt, offset, element="axial"|"tangential")`: the field's
  component along the sensor, averaged over it, ± 2 % ± 0.5 % of the range (one error per device and range, not per
  reading), a digit. `instruments_mechanical.TopPanBalance` (one class for S29 and S30, two models: EMB 2000-2 here, EMB
  600-2 there; refuses a load beyond its range or a lifted body); a 20 A supply (LD 726 890: «DC power supply unit 1...32
  V/0...20 A») in `instruments_electric`.

#### 4.4 What S30 asks for (its section §4.2), answered
M1 `Coil` with a finite section off the axis; M2 `Filament`; M3 `Cuboid`; M4 `force_on_current` with the density along the
path; M5 `FieldMap` with its refusal; M6 `field_line`; M7 `earth_field`. `force_parallel` stays S30's own closed form, in
this module. Both prototypes solve magnets in iron the same way (a sheet winding). The balance: one class, two KERN models
of the same sheet. S30's loads fit EMB 600-2 (600 g, ±0.03 g), as its section has it; S29 needs EMB 2000-2 (2000 g, ±0.05 g)
for the ballast under two magnets (part 2: up to 1.4 kg on the pan). One class serves both.

### 5. The screens

#### 5.0 How each picture is computed
On “Field pictures” the Earth's field is one switch: it acts on the compasses, the filings and the lines together, so the
three never disagree. On “Magnets” it is left out and said so (the bar's own field falls to 17 µT 34 cm from its pole).
- **Needles** (small compasses on the card): the direction of the horizontal B at the needle's centre. With the Earth's
  field they do not form circles far out: round a long wire at 5 A in Moscow the largest angle to the circle is asin(H/B):
  19° at 2 cm, 30° at 3 cm, 56° at 5 cm, and beyond 6.0 cm (Nicosia 3.5 cm) the wire is weaker than the Earth (*computed*).
  The leads are left out, and the screen says what they do: a return 0.5 m to the east makes it 23° and 78° at 2 and 5 cm,
  to the west 16° and 42°, to the south 20° and 60°; LD's plate does not say where they go.
- **Filings**: 1500 iron rods thrown at random (a seed), each with its induced moment (the ellipsoid's demagnetising
  factors) and the torque V B²/(2μ₀)(1/N_a − 1/N_b) sin 2θ. Without a tap a rod turns only where the torque beats sliding
  friction: above 1.14 mT for the 1 mm rod (0.4–2.6 mT over the shapes), 3.5 mm from a wire at 20 A: solid. A tap frees it
  for 20 ms: it turns as a pendulum, lands, slides again. **What a tap does is an assumption that no source gives**
  [weakens]; the radius where the order falls to ½ after 30 taps at 5 / 10 / 20 A is 11 / 21 / 44 mm with it, 6 / 11 / 21
  and 21 / 44 / 87 mm with a hop of 10 and 40 ms, and 7 / 14 / 27, 4 / 7 / 14, 2 / 3 / 6 mm if every tap also spins the rods
  at random by 10, 20, 50 rad/s rms (a blow at a rod's end gives up to 590 rad/s). The screen names the assumption; a
  photograph of a real card at a known current is to fix it. Near a magnet a rod also slides towards the pole (grad(B²/2)
  above 2.2·10⁻³ T²/m: within 3 cm of the AlNiCo bar's pole). **Left out and said on the screen:** the filings do not
  attract each other. Real filings chain end to end where the field is strong (here from 3–7 mT at 1–1.5 mm spacing even
  without taps), so the “lines” seen near a magnet are chains, not lines of the field; round one wire the field stays below
  that (2 mT at the surface of the 4 mm wire at 20 A).
- **Field lines.** A long wire alone: circles at equal steps of A_z, so that their density is ∝ B exactly (each radius ×
  1.414 for nine circles from 5 to 80 mm). The wire with the Earth's field: the level lines of A_z = −(μ₀I/2π) ln r − Hx,
  again at equal steps; near the wire they close round it, far out they open, and between them B = 0 at 60 mm to the west (5
  A upwards, Moscow). The rest is traced through the 3-D field in a plane of symmetry. A coil, loop or round magnet: equal
  flux between neighbouring surfaces of revolution; in the section their density then goes as r·B, not B: from 15 to 45 mm
  beside a Ø15 × 30 mm magnet B falls to 0.090 while the drawn density falls to 0.27. A bar: seeds at equal flux over the
  pole's section. The screen says: *a line gives the direction; read the strength on the probe*. (Wolf, Van Hook & Weeks
  1996 showed for electric charges that such slices make «the visual estimation of local field strength impossible».)
- **“Magnets”**: the filings and the probe's map lie on a card on top of the bars (6 mm above their middle plane), the lines
  in the middle plane itself: stated.
- **The probe** snaps to the nearest node of the computed map (every 3 mm; on “Magnets” every 4), stands there, and prints
  the place and B of that node: an exact value at a stated place, no interpolation (a silent snap would put B off by
  −17…+6 % at 1 cm from the wire). Inside a wire or a magnet it says so.

#### 5.1 Watch (two recordings)
“Oersted's needle” (Moscow, 50 mm needle, wire 30 mm above it, 3 A to the north): at rest in the meridian; current on: the
north pole swings west to 92° in 1.06 s, back to 4°, and rests at 45.8° after 28.6 s (equilibrium 45.4°); reversed: east;
the wire under the needle: the other way; the wire laid across the meridian, the current to the east (its field along the
Earth's, no wire is ever exactly across: 2° off): the needle does not move (tapped, it turns by 0.9°). “The electromagnet
lets go”: the U-core with coil 562 14 closes on its yoke (1.88 kg, 18.5 N); 2.5 A on and off again: it still holds with 200
N (160 N by LD's printed loop, which ends at 0.94 A; the caption gives both); at 60 mA backwards the pull is down to the
yoke's weight and it falls, before B itself is zero (79 mA); with a sheet of paper between it still holds (35 N, 28–43) and
falls at 22 mA; with 0.5 mm of card (2.3 N) it does not hold.

#### 5.2 Explore

| screen (clock or axis) | controls | read | points |
|---|---|---|---|
| “Wire and needle” (time, 120 s: the longest rest on this grid comes after 107 s) | place {Moscow, Nicosia} · the wire {over, under, over and across (2° off, printed)} · distance {2, 3, 5, 10 cm} · current {−5, −3, −1, 1, 3, 5 A} · needle {50, 100 mm} | the angle on a 2° scale, the wire's B and the Earth's H as arrows, the time to rest, the band where the pivot can hold it | 288 |
| “Field pictures” (none) | source {wire through the card, loop Ø80, coil 15 cm} · current {5, 10, 20, −10, −20 A} · taps {0, 10, 30, 100} · the Earth's field {on, off}; overlays: compasses, filings, lines | B by the probe | 120 |
| “Magnets” (none) | arrangement {one bar, N to S, N to N, side by side alike, side by side opposite} · material {AlNiCo, ferrite, NdFeB} · gap {1, 5, 10, 20, 50, 100 mm}, none for one bar · for like poles the history {first approach, after 1 mm} | the force, B 50 mm before the pole, each bar's moment, first and now; filings, lines | 111 |
| “Coil” (axis: the probe's place 0–30 cm) | length {10, 15, 20, 30, 40 cm} · current {2, 4, 6, 8, 10 A} · direction | B(x), the long-coil value beside it | 50 |
| “Electromagnet” (axis: the current up to 2.5 A, down, backwards) | {U-core and yoke at contact, paper 0.1, 0.5, 1, 2, 5 mm; the coil alone; the coil with a straight iron bar} | B, the pull and the weight it can hold, the branch it is on; for the last two B 10 mm before the end (0.53 and 6.7 mT at 1 A) | 8 |

The history control is there because AlNiCo has one: without it a student who goes from 1 mm back to 10 mm would be shown a
force 27 % too high. For ferrite it moves the force by 0.5–2 %, for NdFeB by nothing.

#### 5.3 Lab work: five parts, the ways and what each gives (all *computed*)

**1. “Current and needle”** (FRP 8; its own atlas, 256 points: the wire {along, leads aside; along, a lead 1 cm beside;
along, a lead under the needle; across, 2° off} × {2, 3, 5, 10 cm} × {±1, ±2, ±3, ±5 A} × needle {50, 100 mm}). Moscow, 50
mm needle, wire 30 mm above:

| way | result |
|---|---|
| wire along the meridian, leads aside, read at rest | 20.8, 35.4, 45.4, 58.0° at 1, 2, 3, 5 A (in Nicosia 12.9, 32.5, 45.0° at 1, 3, 5 A: Explore) |
| B from H tan φ | 4, 10, 15, 19 % low (100 mm needle: 13, 25, 33, 41 %) |
| B against 1/d, 5 A | 62.7, 58.0, 47.4, 27.7° at 2, 3, 5, 10 cm: H tan φ is 0.65, 0.80, 0.90, 0.87 of µ₀I/2πd. Near the wire the needle's length spoils the law, at 10 cm the wire's: it is only 40 cm long and gives 0.880 of an endless one (a point needle under it would show 27.9°, under an endless wire 31.0°) |
| read before it rests | 92° (the first swing) for 45° |
| not tapped before reading | anywhere in 44.6–46.2° (worn pivot 42.4–48.5°): the point prints both bands |
| wire across the meridian, the current's field along the Earth's | the needle does not move; tapped, 0.5–1.2° at 1–5 A |
| — the current reversed, its field against the Earth's | 1 A: 0° (tapped −0.9°); 2 A: 0° (−3.0°); 3 A: −10° untapped, **−130° tapped**; 5 A: it turns round to −175° |
| the return lead 1 cm beside the wire / under the needle | 6.7° / 58.3° instead of 45.4° |

“Across, no turn” is thus true for one direction of the current only, or for a weak one. The reason: at 3 A the wire takes
away all but a tenth of what holds the needle in the meridian (1.7 of 16.65 µT), so 2° in laying it decide. A wire laid
exactly across would leave the needle in the meridian by its pivot's friction even above 3.34 A (Nicosia 5.66 A), where the
meridian stops being stable, until a hand turns it past 27° at 3.34 A, 6.5° at 4 A, 2.6° at 5 A; at 3 A it stays at 138.5°
if turned past 48°. Each point lists the other resting places at its own current.

**2. “Two magnets”** (FRP 8; 136 points: N to S and N to N, first approach and after 1 mm, 12 gaps of 50–5 mm for AlNiCo and
ferrite, 10 of 50–10 mm for NdFeB). One bar fastened on the wooden block with its ballast on the balance, the other above it
on wooden spacers; the force against the gap:

| gap, mm | 50 | 30 | 20 | 15 | 10 | 5 |
|---|---|---|---|---|---|---|
| AlNiCo, N to S, N | 0.119 | 0.355 | 0.752 | 1.21 | 2.19 | 5.00 |
| AlNiCo, N to N, first approach | 0.117 | 0.336 | 0.675 | 1.02 | 1.64 | 2.74 |
| — after they were pushed to 1 mm | 0.093 | 0.262 | 0.520 | 0.789 | 1.29 | 2.32 |
| ferrite, N to S | 0.0189 | 0.0609 | 0.139 | 0.236 | 0.456 | 1.11 |
| ferrite, N to N, first / after 1 mm | 0.0189 / 0.0188 | 0.0608 / 0.0604 | 0.139 / 0.137 | 0.235 / 0.232 | 0.452 / 0.445 | 1.08 / 1.06 |
| NdFeB, N to S / N to N | 0.224 / 0.224 | 0.720 / 0.719 | 1.64 / 1.64 | 2.79 / 2.79 | 5.41 / 5.38 | not measured: 13.1 N, 1.34 kg |

The cells give the forces to 0.2 %; the material decides more (a sintered AlNiCo: −14 % at 10 mm). Ways: a power law
fitted to the table (its exponent runs from −2.6 to −0.5 between 100 and 1 mm; −4 holds only far away: at 100 mm the
dipoles' formula gives 0.0170 N for 0.0206); the bar not fastened (attraction exceeds its weight, 0.36 N, from 30 mm on: it
jumps); no ballast (at 5 mm AlNiCo pulls with 509 g, NdFeB at 10 mm with 551 g: the block lifts off the pan); the bars
pushed together by hand first (every later AlNiCo reading 15–23 % low, ferrite's 0.5–2 %, by its band 0.3–3 %: at 10 mm
0.7 g of 46 on a balance that shows 0.01 g; NdFeB's way back repeats the way in to all printed digits, as its line does not
end within reach).

**3. “Joining and splitting”** (FRP 8; 27 points, 9 arrangements of 3 materials). B 50 mm before the pole and the moment,
AlNiCo (in brackets the sintered grade):

| | moment, in bars | B, mT |
|---|---|---|
| one bar | 1 | 2.12 (1.97) |
| two end to end, N to S | 2.13 (2.12) | 2.55 |
| two side by side, like poles together | 1.76 (1.76) | 3.57 |
| — flat on flat | 1.55 (1.56) | 3.26 |
| two side by side, opposite | 0 | 0 |
| one half of a cut bar | 0.294 (0.297) | 0.988 |
| the halves put together again | 0.66 (0.67) | — |
| one quarter | 0.078 (0.079) | 0.357 |
| one bar taken out of a like-poled pair | 0.91 (0.91), 0.83 flat on flat | — |

Every piece has two poles, however small. Ways: “twice the magnets, twice the field” (1.2 times end to end, 1.7 side by
side); a bar taken out of a like-poled pair stays weaker — why bars are stored with opposite poles together; ferrite and
NdFeB halves keep 0.497 and 0.499, quarters 0.246 and 0.248, and every joining is undone without a trace. The irreversible
part rests on typical curves of the alloy (§3): a hypothesis for the real bar.

**4. “The field of a coil”** (FRP 11; 240 points). LD's coil, 30 turns; B(I), B(1/L), B(x):

| way | μ₀ found from B = μ₀(N/L)I, over the true value, at L = 10, 15, 20, 40 cm |
|---|---|
| probe in the centre, along the axis, zeroed | 0.781, 0.882, 0.929, 0.981: the long-coil formula; with √(L² + D²) for L it is 1.000 |
| probe turned 10° / 30° | 0.985 / 0.866 of these |
| not zeroed (0.3 mT), line forced through 0 / with an intercept | 0.889, 1.045, 1.146, 1.415 / the right slopes |
| tangential sensor | 0 |
| 20 mm off the centre along the axis, L 10 cm | 0.940 of the centre |

At 10 A the centre gives 2.94 mT (10 cm) … 0.924 mT (40 cm): on the ±10 mT range ±0.05 mT ± 2 %. At the coil's end B is
0.594 … 0.507 of the centre.

**5. “Coil and magnet”** (FRP 8; 231 points: 3 coils × 11 currents × 3 distances × 2 poles, and the iron bar at 3 places ×
11 currents). N42 Ø15 × 30 mm (S31's, 39.8 g) fastened on the block with its ballast, the coil 562 14 above it, centres 60
mm apart: 0.3658 N/A = 37.3 g per ampere, a straight line through 0 whose sign follows the current's direction and the pole;
F = I dΨ/dz agrees with the pole charges in the coil's field to 7·10⁻⁵. Coils 562 13 / 14 / 15: 0.182 / 0.366 / 0.732 N/A (∝
N). The coil's winding is taken 70 mm long; LD does not print it, and 60 / 78 mm give 33.4 / 40.4 g/A: the screen says that
a school's own slope may differ by a tenth while the law does not. Ways: the coil 1 mm lower: +4.6 %; the magnet not
fastened: it leaves the pan at 1.07 A; the AlNiCo bar instead: 31.5 g/A, and after 2.5 A against it 2 % weaker for good;
**an iron bar (4 × 4 × 15 cm) left in the coil**: the magnet is drawn at 0 A already, and the line is steeper and misses 0.
With the bar's end 10 / 20 / 30 mm from the magnet's pole: 4.36 / 0.80 / 0.24 N at 0 A, 1.28 / 1.00 / 0.74 N/A. Reversing
the current reverses the force only beyond 0.80 A (20 mm) or 0.33 A (30 mm), and at 10 mm nowhere within the coil's 2.5 A; a
loose magnet (0.39 N) jumps to the iron at 10 and 20 mm. (3-D iron by LD's curve without its remanence; pole charges in the
iron's field and Maxwell's stress agree within 2 %, at −2.5 A and 10 mm 4 %.)

### 6. Numbers that decided the design

| question | answer (*computed*) | script |
|---|---|---|
| is the needle's turn visible? | 1 A at 3 cm: 21° (Moscow), 13° (Nicosia), the pivot's band ±1.3° and ±0.8° | `s29_oersted` |
| can a class see “across, no turn”? | with the current's field along the Earth's: always; against it only up to 1–2 A, laid 2° off | `s29_oersted` |
| does the 1/d law show? | roughly: read by the tangent rule at 2, 3, 5, 10 cm B is 35, 20, 10, 13 % below µ₀I/2πd; the wire's own share of that is 0.6, 1.2, 3.3, 12 %, the rest is the needle's length | `s29_oersted` |
| do filings show one wire? | without taps: no (order ⟨cos 2θ⟩ 0.32 at 3 mm and 20 A, 0 farther out). After 30 taps ≥ 0.5 to 11, 21, 44 mm at 5, 10, 20 A for a 20 ms hop without spin; 2–21, 3–44, 6–87 mm over the band of that assumption | `s29_card` |
| do they show a coil? | yes: 4.4 mT inside, 0.34 mT beside it at 20 A, order 1.00 after 30 taps (20 ms, no spin) | `s29_card` |
| does the Earth spoil filings? | no: order 0.04 after 100 taps | `s29_card` |
| uniform magnetisation, how wrong? | with the right moment, B at 5 / 10 / 50 mm before the pole: AlNiCo +46 / +31 / +6 %, ferrite +1.3 / +0.9 / +0.2 %, NdFeB +0.7 / +0.5 / +0.1 %; the force of two AlNiCo bars at 10 mm +49 % | `s29_magnets` |
| does the balance carry it? | the largest loads: 2.19 N (223 g) AlNiCo at 10 mm, 5.00 N (509 g) at 5 mm, 5.41 N (551 g) NdFeB at 10 mm, with 0.84 kg of block, ballast and bar: 0.29–1.39 kg on the pan. NdFeB at 5 mm (1.34 kg) would lift it | `s29_magnets` |
| does a ferrite bar forget? | not quite: like poles pushed to 1 mm take its end cells to the knee; 1.5 % less force at 10 mm (1.0–2.3 % over the printed band) | `s29_magnets` |
| what does iron add? | a 4 × 4 × 15 cm bar in 562 14: B 10 mm before its end 12.7 times the coil's alone (6.70 against 0.529 mT at 1 A; grids 1 % apart), not μ_r times; remanence in the open bar 0.05–0.2 mT | `s29_bar_grid`, `s29_electromagnet` |
| the pull with a gap | at 1 A, current rising: 0.5 mm 336, 1 mm 108, 2 mm 30.2, 5 mm 5.9 N (3-D, edges refined, ±2–5 %); on the screen, circuit times k, 320, 105, 29.8, 5.8 N; contact 1.30 kN by the circuit (2.31 kN at 2.5 A, extrapolated curve) | `s29_gap_grid`, `s29_electromagnet` |
| where does hysteresis matter? | at every gap up to 2 mm: the falling current pulls 1.12–6.5 times as hard at 1–0.1 A; after 2.5 A and off 200, 35, 2.3, 0.37, 0.05 N at contact, 0.1, 0.5, 1, 2 mm | `s29_electromagnet`, `s29_gap_factor` |

*After the implementation (W29, 2026-12-27).* The world reproduces Part B but for these numbers [error in earlier], most of them in the last digit, since the design's prototypes used coarser cells and the engine before its processing: the
reach of half the filings' order 10.7, 21.4, 42.1 mm at 5, 10, 20 A (not 11, 21, 44); AlNiCo N to S 5.02 and 2.20 N at 5 and 10 mm (5.00, 2.19); ferrite at 10 mm 0.461, 0.458, 0.449 N (0.456, 0.452, 0.445); two bars end to end 2.12
and 2.56 mT (2.13, 2.55), side by side 3.58 (3.57), flat 3.27 mT (3.26); a half 0.296 and 0.996 mT (0.294, 0.988), a quarter 0.081 and 0.369 mT (0.078, 0.357); the electromagnet at 1 A 319, 104, 29.5, 5.57 N at 0.5, 1, 2, 5 mm (320,
105, 29.8, 5.8), with paper after the current is off 34.2 N (35); after LD's measured loop the design's 160 N holds for LD's drawn loop, the fitted model gives 164; the bar in the coil 6.68 mT against 0.527 mT (6.70, 0.529); an iron bar 10 mm above the magnet 4.34 N (4.36; charges on its surface give 4.50). The AlNiCo bar under
the coil gives 31.5 g/A when fresh and 30.7 g/A in a row that begins at −2.5 A. Differences from the plan: «Magnets» has 126 points (six arrangements with their histories, seven gaps with «taken away», three materials); Lab part 3 measures
B along an axis, 30–60 mm; Lab part 4 has the current as its axis (100 points); the balance has 27 points with the gap as its axis and names no single power law; the needle's runs end two seconds after it rests; Lab part 1 has the wire under the needle too (320 points). Size 5.77 MB (estimate 10.7), CPU 1347 s (45 min).

### 7. Budgets (`s29_budgets.txt`: one real point of each screen packed and timed; CPU under load, upper bounds)

| atlas | points × kB | MB | CPU | basis |
|---|---|---|---|---|
| “Wire and needle” (120 s) | 288 × 5.4 | 1.52 | 0.1–2.7 s a point, 5 min | four real points |
| “Field pictures” (1500 filings, 61 × 41 map, lines) | 120 × 21.6 | 2.53 | < 1 min | a real point |
| “Magnets” | 111 × 21.4 | 2.32 | 8.8 s a point, 16 min | a real point |
| “Coil” | 50 × 4.2 | 0.20 | < 1 min | a real point |
| “Electromagnet” | 8 × 7.9 | 0.06 | < 1 min; k(gap, B) once offline, 33 min | a real point; the 3-D runs of `s29_gap_factor` |
| Lab part 1 | 256 × 4.8 | 1.20 | ≤ 2.7 s a point, 12 min | a real, long point |
| Lab parts 2 / 3 / 4 / 5 | (136 / 27 / 240 / 231) × 3.5–4 | 2.25 | 10 min; the iron bar once offline, 14 min | *estimate* |
| Watch, two recordings | 2 × 300 | 0.6 | 2 min | *estimate* |
| **world** | | **10.7** (target 12) | **45 min**, the 3-D tables once more offline | |

The largest atlas point is 22 kB (target 150), the largest atlas 2.5 MB (target 6); 3–6 kB a point are assumed for axes and
labels. The world is 11 % under its target: if it grows, “Field pictures” gives way first (without the switch for the
Earth's field −1.3 MB).

### 8. Idealisations, risks, open questions

**Idealisations** (drawer and STATUS): the needle a thin uniformly magnetised rhombus, its field on other bodies left out,
balanced for the place (the vertical field is 50.4 µT in Moscow and 36.9 µT in Nicosia, 3.0 and 1.3 times the horizontal
one: a needle balanced for one dips in the other); dry pivot friction constant and the same at both places; filings
independent rods on one card, a tap a hop without spin, no chains, no piling; the leads of the wire, loop and coil on the
card left out; magnets magnetised along their axis only, no temperature; the bar's curve from another maker's typical cast
alloy; ferrite and NdFeB bars made to order; the U-core isotropic, its laminations' ends in full contact at “contact”; the
balance free of iron; the room free of iron.

**Risks.** (1) [weakens] The AlNiCo results depend on the alloy: for the sintered grade the forces at 10 mm change by
−14 %, the fractions kept and lost by at most 1 % of a bar (§3), so the lesson stands and the newtons do not; ferrite and
NdFeB beside it show the contrast in any case. (2) LD's coil table disagrees with physics (§3): if a teacher compares, the
task sheet says so. (3) The cell model costs about 9 s a point with its lines and filings: tables are made once. (4)
Changing `induction.Cylinder` re-keys S31: the new method must leave its old results bit for bit. (5) Five Explore screens
fold into a select on every width; “Coil” is the one to drop (part 4 keeps its atlas). (6) [weakens] The filings' radii hang
on what a tap does to a rod (§5.0); the number on the screen is the model's, not a promise for a class.

**Open questions, the recommendation first.**
1. *Chains of filings.* Recommendation: independent rods now, the omission said on the screen; a later step with dipole
   forces and contacts (1500 bodies) if the owner wants the photographic look. Alternative: drop filings (loses an FRP
   demonstration).
2. *The bar magnet's material.* Recommendation: AlNiCo5 with Arnold's curve, marked as a hypothesis; ferrite and NdFeB
   beside it. Alternative: ferrite only (uniform to 1 %, safe, but not the school's red-and-green bar and no lesson about
   pairs and halves).
3. *Place.* Recommendation: Moscow and Nicosia as a control in “Wire and needle”, Moscow elsewhere; the deflection at 3 A is
   45° or 33°, a real effect a school can check.
4. *Hysteresis at a gap.* Recommendation: the circuit with the iron's state at every gap, times a factor from the 3-D solver
   (§4.3). Alternative: a 3-D hysteretic solver, not worth a school screen. The single-valued 3-D law alone is not an
   alternative: it shows 0 N where the core holds 2.3 N.
5. *Who builds `force_parallel` and the balance.* Recommendation: E-MAG, once, for both worlds.
6. *A real bar and a real card.* Recommendation: two photographs or readings from a school kit when one is at hand: B 50 mm
   before an AlNiCo bar before and after its like pole was pushed to another; the card with filings at a known current and
   count of taps. Until then both stay hypotheses, said on the screens.

### 9. Sources (read 2026-12-25; downloads kept outside the repository; sha256 prefixes)

| what | where | used for |
|---|---|---|
| WMM2025 coefficients and test values, NOAA NCEI / BGS (public domain, U.S. government work) | ncei.noaa.gov …/WMM2025COF.zip 999080a12c95122c; WMM2025testvalues.pdf 14857c9d88697381 | §4.2, data taken |
| FRP 7–9, 10–11 (2025), AQA 7408, AP 2 CED | AB4's downloads (its Appendix B) | §2 |
| PhET, *Faraday's Electromagnetic Lab*, `model.md` | AB4's downloads | §1 |
| W. Fendt's wire applet 32c08edbc5bb4032 (walter-fendt.de); MIT TEAL wire and compass (web.mit.edu/viz/EM); National MagLab, Ørsted's Compass | dl/prior | §1 |
| LD Didactic: 516 235 (sheet 46272d2441f13115), 560 15 (dbbd2bfcd3c2e76b), 516 242 (26554c9674ba9168), 524 0382 (19879dc7ae8d8196), leaflets P3.3.4.1 (5aae3fef00cc653a), P3.3.4.2 (640905497d152e11), 514 73 (acf6e190d34025b9), 562 11 (33132dbf81f3998d), 560 701 (33a54e42bfcaabfe), 560 703 (b3d5fbbd899a6a40), 560 704 (ca768fdf30edaee0) | leybold-shop.com, labdocs.leylab.de | §3; the leaflets' tables as a comparison only |
| PHYWE 06314-01, 06314-02, 06316-00, 06355-00 | phywe.com, print pages 993, 944, 927, 1014 | §3 |
| 3B Scientific 1009710 | 3bscientific.com 97aefb2c498951ef | §3, not used |
| supermagnete EDU-7 | supermagnete.de cc150f5cd18df1cc | §3 |
| KERN EMB series | igelmam.kern-sohn.com 771318c5f2d44855 | §3 |
| Arnold, Cast Alnico Permanent Magnets, 101117, p. 6.5 | arnoldmagnetics.com 3a2fab513ad436a6 | the curve read off the figure (facts; the figure not copied) |
| Eclipse, ferrite data sheet; Alnico data sheet (sintered Alnico 5) | eclipsemagnetics.com 144bd3906f2f3854, ac9ec4ee3c3c3898 | §3, bands |
| D. Vokoun, M. Beleggia, L. Heller, P. Šittner, J. Magn. Magn. Mater. 321, 3758 (2009) | author's copy 7298a87725fd3915 | measured and calculated contact forces |
| N. Derby, S. Olbert, arXiv:0909.3880 | fa226feacf76a21a | the sheet's field by cel |
| University of Jyväskylä, *Coupled compass oscillations* (instructor's sheet) | jyu.fi 3023b25549e4299d | the needle's friction criterion |
| A. Wolf, S. J. Van Hook, E. R. Weeks, Am. J. Phys. 64, 714 (1996): the abstract only; P. Žugec et al., arXiv:2608.19241 | emory.edu ce5f0c3d4a93c0a4 | what a line's density means |
| University of Illinois, Physics Van, 27163 | van.physics.illinois.edu e8acdb73e3efd240 | filings chain because of their own fields |

Not obtained: a maker's ferrite or NdFeB bar of the AlNiCo bar's size magnetised along its length (K&J's pages refused the
download), LD 513 11 (page gone), the IB guide (not public), the full text of Wolf et al.

---

## Part C. S30 `s30_ampere_force` “The Ampère force, the electric motor, the Lorentz force”

**Marks.** *computed*: by this section's scripts (`explore_AB3_2026-12-25/s30_*.py`, outputs beside them as `*.txt`; run in Docker, one
CPU at low priority, so CPU times are upper bounds); *estimate*: how it was obtained is said; *assumed*: no maker prints
it, its band and effect are given. «…» is a quotation found in a downloaded text by `quotes_check_s30.py`; “…” are this
design's names. Status tags as in AB4: [useful], [neutral], [weakens], [error in earlier].

### 1. Decisions in brief

1. **One school world, three laws on six real benches:** the force on a current (F = I ∮ dl × B along the real wire in the
   real, non-uniform field), the motor (a coil's torque, its commutator, back EMF, load, stall) and the force on a
   moving charge (the electron beam in the coils' real field). F = BIl is not put in: it is what the student gets from
   the readings, and the bench shows where it stops being exact (the force follows ∫B dl, not B times the magnet's
   length: 10 % and 32 % apart for the two ways the magnets can stand, §6.1).
2. **The benches** (§3), each on a maker's printed data: **A** a wire between Magnadur magnets on a 0.01 g balance (AQA
   required practical 10, Philip Harris's kit); **B** 3B Scientific's conductor swing 1002661 in the magnet 1002660;
   **C** the Westminster model motor in A's yoke; **D** PHYWE's 12 V motor lifting 100 g (P9501400); **E** 3B's fine beam
   tube 1000904 in the Helmholtz coils 1000906; **F** LD's two parallel wires 516 33.
3. **Measured data the engine is held against** [useful] (all *computed*): B's sheet: the force for 50 and 20 mm wide
   poles in the ratio 1.93, computed 1.89 (the widths alone say 2.5), and the force itself for a remanence of 1.13 T,
   inside the maker's «around 1000 - 1300 mT» (with the 1.23 T of the sheet's formula it comes out 9 % larger); E's
   sheet: the coil current at 300 V, r 5 / 4 / 3 cm 1.58 / 1.98 / 2.66 A, computed 1.580 / 1.971 / 2.627 A without a
   fitted parameter; F: LD's 2.07·10⁻⁷ N/A² against 1.96·10⁻⁷ for its two finite wires (the leads, whose path no page
   prints, take up to 6 % more off; §6.2). **Bench A is not in this list:** its magnets' remanence is chosen, not
   printed (§3).
4. **What it computes that school simulations draw:** the magnets' field with the iron yoke, so the effective length;
   the balance's reading; the coil's torque in that field (not N I A B sin θ); the electron's orbit in the coils'
   field with the Earth's added; all with a real kit's numbers. The one search made (2026-12-25, §9) found two motor
   simulations. The “DC Motor 3D Virtual Lab” of Open Source Physics @ Singapore computes F = (I × B)L on the coil's
   sides, the commutator's gap with its dead position and a push, and the back EMF, in a «near-uniform field»; the “DC
   Motor Operation MicroSim” draws «Arrows showing F = BIL forces on the armature» and takes the torque as a constant
   times the current. So the dead position, the flick and the back EMF are not new here; the real field and the
   measured kit are. PhET's model notes read for AB4 (“Faraday's Electromagnetic Lab”, “Faraday's Law”) have neither a
   force on a current nor a motor. No claim beyond that search.
5. **Not repeated, linked:** the generator, Lenz's rings, braking (`s31_induction`); the supply's EMF and inner resistance
   (`s27_emf_internal_resistance`); circular motion (`s04_circular_motion`); field pictures and the electromagnet (S29).
6. **Two motors on purpose.** C shows the angle, the commutator and the dead position. Its back EMF is only 0.06 V at
   1500 rpm (0.11 V with the strongest magnets, §3), so its speed is set by unprinted friction: **no speed is offered
   for C**. Speed, back EMF, load and efficiency come from D, whose printed data fix the linear model and check it to
   1.3 % at 12 V; at the 4–6 V of the lab the sheet's rounding leaves a band, which is shown (§6.4).
7. **Rejected kits** [useful]: two parallel wires over a 0.01 g balance at 6 A pull 0.425 mN = 0.043 g at 5 mm (four
   divisions): LD's force sensor (0.01 mN) and 20 A instead. The angle on A's through wire: it would hit the magnets, so
   a short loop (LD 516 34) is turned instead. PASCO SF-8607 and PHYWE P2410601: read, not used (the first duplicates A,
   the second needs an electromagnet).

### 2. Curriculum

- **FRP 8:** «Действие магнитного поля на проводник с током. Электродвигатель постоянного тока.»; demonstrations «Действие
  магнитного поля на проводник с током.», «Электродвигатель постоянного тока.»; labs «Изучение действия магнитного поля на
  проводник с током.», «Конструирование и изучение работы электродвигателя.», «Измерение КПД электродвигательной
  установки.»; activity «Исследование преобразования энергии при подъеме груза электродвигателем.»
- **FRP 11:** «Сила Ампера, ее модуль и направление.», «Сила Лоренца, ее модуль и направление. Движение заряженной
  частицы в однородном магнитном поле. Работа силы Лоренца.»; demonstrations «Отклонение электронного пучка магнитным
  полем.», «Взаимодействие двух проводников с током.», «Сила Ампера.»; lab «Исследование действия постоянного магнита
  на рамку с током.» Not covered: the demonstration «Действие силы Лоренца на ионы электролита.» and, among the
  technical devices, «ускорители элементарных частиц».
- **AP Physics 2**, unit 12: topics 12.2 (a moving charge; the treatment «is limited to angles of 0, 90, and 180 degrees»)
  and 12.3 (a wire); both take the force's direction «determined by the right-hand rule». Other angles are Explore's.
- **AQA 7408:** 3.7.5.1 «F = BIl when field is perpendicular to current.», «Fleming’s left hand rule.», «Required
  practical 10: Investigate how the force on a wire varies with flux density, current and length of wire using a top
  pan balance.»; 3.7.5.2 «F = BQv when the field is perpendicular to velocity.», «Direction of force on positive and
  negative charged particles.», «Circular path of particles; application in devices such as the cyclotron.» (the path
  is covered; the cyclotron itself is not, only the fact it rests on: the turn takes the same time at every speed,
  §6.5); 3.12.1.3 «Determination of the specific charge of an electron, … by any one method.»
- **IB** D.3 (the guide is not public: no quotation).
- **The direction rule** stands in the captions and on the task sheets of A, B and E, beside the drawn vectors I, B
  and F: the left hand (the field into the palm, four fingers along the current, the thumb shows the force; Fleming's
  three fingers and AP's right hand give the same direction); for the electrons of E the current is opposite to the
  beam, so the force is opposite to that on a positive charge.

### 3. The kit

| bench | printed | not printed: *assumed*, band, effect (*computed*) |
|---|---|---|
| **A** wire on the balance | Philip Harris: «Place a stack of 2 magnadur magnets at the top of both inner sides of the metal cradle»; 6.0 to 1.0 A; «Rotate the magnadur magnets by 90º to obtain more data with different wire length, L.»; «The value obtained for B is typically around 5 × 10 -2 Tesla»; Magnadur 40 × 25 × 6 mm; yoke 5 × 5 × 5 cm (Breckland); balance 0.01 g; rheostat 11 Ω; «Clamp the thick copper wire at each end», while the same page lists a «Bare Copper Wire Reel - 0.38mm Diameter - 28swg» | **Br 0.20 T, chosen** (0.14–0.40), see below the table. **Wire** 1.63 mm (16 swg), 20 cm between the clamps (1.2–2 mm: 7–2 K warmer than the room at 6 A; 10–30 cm: straight within 0.2 mm); the 28 swg reel is a way of the lab (§6.1). Yoke: 50 mm as the inner width (44 mm: +24 %; 50 mm outside with a 1.3 mm wall: +5 %); wall 3 mm (1.3: −4 %, 5: +1.3 %; in AQA's photograph it looks 1–1.5 mm); µr 1000 (300–3000: −6.9 / +2.6 %; a mild-steel curve −1.2 %: the iron carries 0.85 T, unsaturated); the magnets' recoil permeability 1 (1.1: −4 %, 1.2: −7.5 %) |
| **B** swing | 1002661: wire 6.23 g, s = 200 mm, 100 mm wide, 6 A at most; 1002660: 2 NdFeB cylinders Ø 20 × 10 mm, pole pieces 20 × 50 mm; a table of currents for deflections of 15, 30, 45 mm at both pole widths, gap 10 mm; the remanence «around 1000 - 1300 mT» | pole pieces 10 mm thick, bolt and arms scaled off the sheet's drawing; µr 1000; **Br 1.13 T, the one number set to the sheet's own force** (from the 20 mm poles 1.11; µr 300–3000: 1.21–1.11; a recoil permeability of 1.05 takes 1 % off the force): inside the maker's band |
| **C** model motor | IOP episode 415: «Magnadur magnet (2)», «26 swg PVC-covered copper wire», «If it does not start on its own, give the armature a gentle flick.», a 2 V supply; Hope: «Each armature measures 44mm x 30mm x 12mm», «Moulded design with winding grooves» | 10 turns (5–15: torque ∝ N) lying in the grooves: 27 × 41 mm, spread over ±5 mm of the block's thickness (the widest case, 31 × 45 mm in one plane: the peak +45 %, §6.3); one magnet a side (gap 38 mm; with two, 26 mm, the 30 mm armature does not fit), A's Br; the commutator's dead arc ±15°; friction 0.1–0.4 mN·m; 3 A by the supply's limit |
| **D** lifting motor | PHYWE 09475-01: nominal 12 V; no load 5800 rpm, 0.08 A; best efficiency 4750 rpm, 0.35 A, 5.0 mN·m, 2.5 W. P9501400: the pulley «about 80 cm above the table top», holder 10 g + 4 × 10 g + 50 g, supply 4…6 V, and a warning: «The measuring devices are only used for qualitative testing. Due to the very short voltage or current rises, it is hardly possible to log accurate measurement data. Use Cobra SMARTsense sensors for this purpose!» | pulley radius 7 mm from the maker's photograph (5–9: η at 6 V, 100 g 43–26 %; at 9 mm the motor stalls at 4 V); **winding 7.64 Ω, which rests on 0.6 V of the sheet's 12 V**: the printed digits allow 7.35–8.07 Ω, and copper adds 0.39 % a kelvin (§6.4); rotor inertia 0.5–2·10⁻⁶ kg·m² and L 1–5 mH (lift time ±0.6 %). Radius and resistance are to be measured or asked (§8) |
| **E** beam tube | 1000904: neon 1.3·10⁻⁵ bar, anode 200 to 300 V, path Ø 20 to 120 mm, marks every 20 mm, bulb Ø 160 mm; 1000906: 124 turns, Ø 311 / 287 mm, spacing 150 mm, wire 1.5 mm, 5 A at most | the gun 60 mm below the coils' centre (50–70: the current for 5 cm ±0.3 %); the winding 23.3 mm wide (8 layers of 1.5 mm wire) |
| **F** two wires | 516 33: two loops, «Conductor loop 2: Length: 300 mm», «Wire diameter: 1 mm», «Current: max. 10 A»; P3.3.3.4: 0 to 20 A «only briefly», s = 0.30 m above «a somewhat longer conductor», «the wire centers now have the distance r = 2 mm» when touching; stand 516 31: 0.2 mm; sensor 524 060: range ±10 mN, resolution 0.1 % of the range | both conductors 0.30 m, as the page prints (a lower one of 0.40 m: +1.6 % at 5 mm, +5.7 % at 20 mm); its leads (0.2 m straight down from its ends: −5.2 % at 5 mm). **LD contradicts itself on the wire:** touching wires of 1 mm have their centres 1 mm apart, not 2. The bench takes the experiment's side, 2 mm and 20 A (a 1 mm wire would run 121 K above the room at 20 A, a 2 mm one 22 K); LD's own constant does not decide between them (§6.2). The task sheet shows both sentences and the student measures the wire with the micrometer |

**A's remanence.** No seller prints a Magnadur's grade. Eclipse prints 200–235 mT for the isotropic ferrites Y8T and
Y10T, 370–400 mT for Y30. (1) AQA's photograph (1.09 A, 0.29 g) shows magnets as long as the yoke, in stacks about 10
mm thick: not Harris's size but the other one sold under the name, «50 x 19 x 5 mm» (our reading of the picture);
modelled so, it asks for 0.20–0.23 T. (2) Harris's typical 50 mT, read as slope over the magnets' length, asks for
0.12–0.15 T. (3) Breckland's motor kit lists «Anisotropic Ceramic Ferrite Magnets», so 0.37–0.40 T, where every force
of A and torque of C is 1.9 times as large. The bench takes 0.20 T, the isotropic grades' lower end: (1)'s lower edge,
above (2), half of (3), and says that it is chosen: the field is proportional to it, and the student measures it.
[neutral]

**Instruments and supplies.** Exist: Fluke 87V (4 readings a second), the micrometer Mitutoyo 103-137; the supply
Agilent E3610A (8 V / 3 A or 15 V / 2 A: C and D only). New data rows: a 20 A supply (LD 726 890, 1…32 V / 0…20 A) for
A, B (6 A) and F; for E the supplies 3B's sheet names, 500 V (1003308: anode, Wehnelt cylinder, heater) and 20 V, 5 A
(1003312: the coils); the top-pan balance, one class for S29 and S30, here KERN EMB 600-2 (600 g, 0.01 g, linearity ±0.03
g): A's yoke with four magnets weighs about 287 g (*computed* from its dimensions). Under the yoke the stray field is
0.5 mT at 5 mm, constant: tared away. For the 150 and 200 g of D two more of the kit's 50 g slotted weights
(02206-01).

### 4. The engine

#### 4.1 Exists and is enough
`core.em.magnetostatics` (`Grid`, `axis`, `Box`, `Linear`, `LangevinCurve`, `Winding`, `Magnetostatics.solve`,
`Solution.cell_B`): a yoke with permanent magnets works today, a magnet being a `Winding` of thickness 0 with
Br·length/µ0 (without iron 0.07 % from the cuboids' closed form at h = 1 mm, 0.3 % at 2 mm);
`core.em.induction.loop_A`; `core.spin_transport.charge_motion` (exact relativistic motion in a uniform field);
`theories.approx.circuits` and `circuits_elements`; `theories.approx.thin_wires.parallel_static`;
`theories.models.resistance_wire` (a wire warmed in still air, its ends cooled by the clamps: needs an entry for
copper beside ISOTAN and brass; the data are there: `core.data.COPPER_IACS`, `copper_resistance_ratio`,
`copper_wire_resistance`, `core.data_alloys.EMITTANCE_COPPER_ALLOYS`); `instruments_electric`,
`instruments_mechanical`; `core.em.charges.synchrotron_power`; `core.mechanics.earth_frame`.

#### 4.2 Needed from E-MAG (S29's step, which answers every row: its §4.2 and §4.4; its names)

| need | inputs → outputs | used by | accuracy asked |
|---|---|---|---|
| M1 `Coil`: a coil with a finite section, anywhere | N, mean R, section dr × dz, centre, axis, I; points (…, 3) → B (T), all components | E | 1·10⁻⁶ against a polygon's Biot–Savart, 1·10⁻¹² on the axis; ≤ 10 µs a point (the tracer calls it) |
| M2 `Filament`: a straight segment, a polyline | ends, I; points → B | F, C's leads | the infinite wire's limit; closed form |
| M3 `Magnet(Cuboid)` | sizes, Br, centre, axes; points → B | the check of A's maps | 1·10⁻¹² against bound currents |
| M4 `force_on_current` | path, source, about → F, T and the force per length along the path | A, B, C, F | 1·10⁻⁸ against I dΨ/dx, I dΨ/dθ in a smooth field |
| **M5 `FieldMap`**: a solved map as a source | table B(x, y, z) with its mirror planes; points → B; refuses outside the table (`magnetics.outside_map`) | A, B, C | ≤ 0.3 % of the gap's field against a grid twice as fine |
| M6 `field_line` | source, seeds, length → polylines | all views | the flux in a tube constant |
| M7 `earth_field` | place, date → N, E, down | E, F | S29's WMM2025; this section's IGRF-14 agrees to 0.02 µT (Moscow H 16.65, Z 50.47 µT; Nicosia 28.22, 36.90) |

`force_parallel(I1, I2, L1, L2, d, x0=0.0) -> N` belongs beside M2 (core, accepted law): two parallel finite filaments,
µ0 I1 I2/(4πd)·[f(a+x0) + f(a−x0) − f(b+x0) − f(b−x0)], f(u) = √(u²+d²), a = (L1+L2)/2, b = (L1−L2)/2; checked by
quadrature of M2 (4·10⁻¹⁵ relative) and to be checked by d/dd of `parallel_static`; refuses d ≤ the wires' diameter.

#### 4.3 S30's own steps

**E-ORB, `core/em/charge_orbit.py`** (core; the relativistic Lorentz force in given static fields; no radiation, no
collisions, no space charge).
- `kinetic_start(q, m, U, direction) -> u0` (m/s, u = γv, from the accelerating voltage, relativistic);
- `trace(q, m, r0, u0, B, E=None, *, t_end, events=(), rtol=1e-11) -> Orbit(t, r, u, events)`; B, E callables of the
  position (M1 + M7); events: a plane crossed (the diameter above the gun), a sphere met (the bulb).
- Checks: `charge_motion` in a uniform field (7·10⁻¹² relative here; asked 1·10⁻⁹); |u| constant in a pure B (8·10⁻¹¹;
  asked 1·10⁻⁸: the force does no work); the canonical angular momentum in an axisymmetric field (8·10⁻¹¹; asked 1·10⁻⁸).
  Refuses U ≤ 0, a start inside a winding, a step count over its limit.

**E-MOT, `theories/approx/dc_motor.py`** (approx: lumped).
- `MotorLine.from_sheet(V, n0, I0, n1, I1) -> MotorLine(k, R, I0)`: V = R I + k ω, M = k I − M_loss, exact through two
  printed points; `predict()` gives the sheet's other numbers beside the model's; refuses a sheet more than 10 % off
  (`motor.sheet_inconsistent`). `loss="constant" | "viscous"`: the sheet's torque chooses the constant one (+1.3 % against
  +6.7 %), which is the default; the other is the band.
- `steady(V, torque) -> (I, omega, eta) | None` (stalled), closed form.
- `hoist(motor, radius, mass, height, V, J, L) -> HoistRun(t, I, omega, x, ledger, stalled)`: L I′ = V − R I − kω, (J + m r²)
  ω′ = kI − M_loss − m g r; at rest until the torque lifts the weight (that phase in closed form: a sign switch of dry
  friction at ω = 0 chatters and never ends, met here). Checks: the steady state; the energy ledger (4·10⁻¹⁰; asked
  1·10⁻⁸).
- `CoilTorque(theta, Psi)` and `Commutator(dead_arc, brush_angle)`, `rotor_run(...)` with rest and dead position.
  Check: I dΨ/dθ against M4's path integral (within 0.4 % of the largest torque at seven angles on the interpolated
  map; asked 1 %). The coil is given as layers at offsets along its normal, not as one mean turn: §6.3 shows that it
  matters.
- As a circuit element: a `Device` with the internal unknown ω, so the supply's limit and the meters act as in S26, S27.

**E-BOW, `theories/approx/clamped_wire.py`** (approx: a thin elastic beam between rigid clamps, large bow, small slope).
- `bow(diameter, length, load, strain, *, E, n=80) -> (x, w, N)`: EI w⁗ − N w″ = q(x, w), N = EA(½⟨w′²⟩ − strain);
  `load` a callable (the Ampère force per length from M4 minus the weight), `strain` the free thermal expansion of the
  wire's mean temperature (`resistance_wire`). Checks: the bow of a buckled wire without a load, (2L/π)√(strain −
  critical) (4.0088 against 4.0087 mm); the sag of a cold one, qL⁴/384EI (1·10⁻⁴). Refuses a bow over a tenth of the
  span. Needed only for the thin wire of Lab 1.

**E-MAP, tables made once offline** (`s30_ampere_force/engine/tables.py`, as S31's): four maps of the Westminster yoke
(one or two magnets a side × two orientations), two of 3B's magnet; at h = 1.5 mm 74 000 nodes (1–3 s a solve) for the
yoke, 243 000 for 3B's magnet; the yoke's ∫B dl changes by 0.24 % from h 1.5 to 1 mm. 3B's magnets are round:
`Winding(shape="circle")` with thickness 0 is a staircase of whole nodes, whose area is 4.5 % short at h 1.5 mm; its
strength must be scaled to πd²/4 (then Br 1.133 / 1.129 / 1.127 T at h 1.5 / 1 / 0.8 mm; unscaled 1.19 / 1.16 / 1.13;
a square of the same area at h 1.5 mm: 1.15). **[useful]** for any round magnet in `magnetostatics`: refine or scale.
About 16 MB as float32 on 61³ nodes: **store only the planes and lines the benches use** (the wire's swept strip, the
coil's swept cylinder, the drawn section), well under 1 MB.

### 5. The screens

**Watch** (three recordings).
1. “The wire swings” (B): current on, the wire leaves the gap and settles; then the current reversed. Captions' facts:
   it rests 10.2 / 13.6 / 17.1 / 23.6 mm out at 0.5 / 1 / 2 / 6 A (six times the current from 1 A, only 1.7 times the
   deflection: the wire has left the field; at 15 mm ∫B dl has fallen to 45 %); free period 0.897 s; the force is across
   the current and the field (the left hand shows its side) and turns over with either.
2. “The model motor starts” (C), slowed 50 times: the forces on the two sides, the current reversed each half turn, the
   gap crossed by inertia: the first half turn 116–134 ms, a turn 175–204 ms (friction 0.1–0.2 mN·m). Then the coil left
   flat across the field: it does not start; flicked, it does.
3. “The beam closes into a circle” (E): the coil current raised slowly at 300 V: straight at 0 A, bent into the glass,
   closed from 1.16 A (2r 139 mm), 100 mm at 1.58 A; the beam turns to the side opposite to the left-hand rule for its
   own motion, being negative charge. A turn takes 30.6 ns: each picture is a steady state.

**Explore** (five screens, ≤ 5 controls each).

| screen | controls | points | read; drawn |
|---|---|---|---|
| “Force on a wire” (static) | conductor {wire through the magnets; 2 cm loop at 90, 60, 30, 0°} × current {0…6 A step 1} × direction {2} × magnets a side {1, 2} × magnets {40, 25 mm along the wire} | 280 | balance, ammeter, F; B along the wire with ∫B dl and the effective length; the force per length as arrows; the solved field's lines in the section |
| “Two wires” (static) | current {5, 10, 15, 20 A} × distance {4, 5, 6, 8, 10, 15, 20 mm} × {same, opposite} | 56 | sensor (0.01 mN), the infinite wires' value; the field round both in the cross-section |
| “Coil between the poles” (axis: the angle 0…360°) | current {1, 2, 3 A} × magnets {40, 25 mm along the shaft} × feed {flexible leads; commutator; brushes turned 45°, 90°} | 24 | torque against angle, its mean over a turn, the angles from which it starts; the 50 mm arm on the balance; the forces on the sides; N I A B₀ sin θ beside it as “the same coil in a uniform field” |
| “Motor lifts a weight” (time) | supply {3, 4, 5, 6, 8, 12 V} × mass {20, 50, 100, 150, 200 g} | 30 | ammeter, voltmeter (their displays as the 87V shows them in the run), ruler, stopwatch; I(t), v(t), energy bars; the lines n(M), I(M), η(M) with the working point; a stalled motor as a computed state |
| “Electron beam” (static) | U {200…300 V step 20} × coil current {1.0…3.0 A step 0.1} × coils' axis {to the north, to the south} (Moscow, as in S29); one coil reversed at two currents | 264 | the path in the bulb with its marks, the diameter, the speed along the path (constant), the time of a turn |

How the pictures are computed: field lines from M5 and M6; arrows from M4; the beam from E-ORB; displays from the
instruments. **Not computed:** the beam's brightness (drawn uniform; the drawer says so).

**Lab work** (five parts; every way gives its computed reading; nothing is marked).

1. **“Force on a wire on a balance”** (FRP 8 lab; AQA RP10). The balance is under the magnets: the wire is pushed up,
   the magnets down. Ways: slope over the magnets' length gives 69.7 mT where the middle has 63.2 mT, and 82.8 mT with
   the magnets turned: the effective lengths are 44.1 and 33.0 mm, not 40 and 25; the slope falls 1.35 times, not 1.6;
   the wire 5 mm above the middle −5.5 %, 10 mm −22.5 %; a zero drift of 0.02 g is 7 % of the 1 A reading and cancels
   on reversing the current; the balance's printed linearity, ±0.03 g, is 11 % of that reading and 1.8 % of the 6 A
   one, so B is taken from the slope; the loop at 30° gives 0.59 of the 90° force (2 cm loop) or 0.52 (1 cm): sin 30°
   is reached only by a short loop, far from the poles. **The thin 28 swg wire**, clamped without slack, warms,
   lengthens and bows where the force pushes it, out of the magnets' middle: at 6 A by 4.8 mm over 20 cm, the reading
   4.7 % (force up) or 5.5 % (down) short, so F(I) bends over; the slope is 3.4 % low over 1–6 A, 0.9 % over 1–3 A;
   the kit's page says only «it will get warm». The 1.63 mm wire stays straight.
2. **“A coil between the poles, and the motor made of it”** (FRP 11 lab; FRP 8 lab). The torque by a 50 mm arm on the
   balance (2.35 g at 90°, 3 A). Ways: without a commutator the mean over a turn is zero; brushes 45° off still give
   85 % of the mean torque, 90° nothing, 180° the other way round; released within 30, 38 or 48° of the flat position
   (friction 0.1, 0.2, 0.4 mN·m) it does not start, and a flick of 80–125 turns a minute carries it over (0.1–0.2
   mN·m); held still at 3 A the winding warms 1.7 K/s (no cooling), 70 °C after 27 s: «this may melt the plastic
   coating on the wire».
3. **“The efficiency of a motor lifting a weight”** (FRP 8 lab): η = mgh/(UIt). PHYWE warns against exactly this
   measurement with meters (§3), so the runs to measure are 100 g at 4 and 5 V and 50 g at 3 V (3.7, 1.5 and 2.2 s).
   At 4 V the ammeter settles within 0.33 s; at 6 V, **a wrong way**, the lift lasts 0.96 s, the display changes 3 or
   4 times (for example 0.40, 0.50, 0.46, 0.45 A) and is right from 0.55 s on. Ways: 100 g at 4 / 5 / 6 V: 12 / 26 /
   36 % in steady motion, with the sheet's band (§6.4); timed from the switch 28 instead of 36 % at 6 V (the first
   0.38 s and 25 cm are the start); the start's current 0.78 A in place of 0.45 A; the stopwatch's ±0.2 s is 6 / 15 /
   24 % of the 4 / 5 / 6 V lift; timed over the upper 40 cm only, the start left out: 35 % at 6 V, but the ±0.2 s is
   then 11 / 30 / 48 %; the winding 20 K warmer after a few runs: 6.7 instead of 12.2 % at 4 V; a load it cannot lift
   (above 121 / 157 / 193 g): η = 0, all of V²/R heats the winding. The best efficiency at 6 V is at 47 g: a heavier
   load is not better.
4. **“The specific charge of the electron”** (AQA 3.12.1.3; FRP 11): the student turns the coil current in steps of
   0.02 A until the beam passes a mark (r 3, 4, 5 cm) at 200, 250, 300 V; the five currents of each case are given,
   the one that fits is not (it misses the mark by at most 0.7 mm in the diameter); e/m from the slope of 2U against
   (Br)². Ways: with the tube's sheet's k (R 147.5 mm, 0.756 mT/A) and both directions of the axis averaged 1.69·10¹¹
   C/kg, with the coils' sheet's (150 mm, 0.743) 1.75, the accepted value being 1.7588: the rest is the field's fall
   over the orbit; one direction of the axis only: 1.73 or 1.65 (k 0.756; at 300 V, 5 cm +3.3 / −2.4 % in Moscow, +5.2
   / −4.5 % in Nicosia, the mean of both within 0.5 %); the diameter read between the marks at Explore's steps of 0.1
   A instead: 1 mm in r is −3.9 %; the current reversed: down into the glass; one coil reversed: almost straight.
5. **“Force between two wires”** (FRP 11 demonstration; AP 2 12.3): F(I) and F(r), µ0/2π from the slope of F against
   1/r: 1.96·10⁻⁷ N/A² with r from centre to centre. The scale's zero is set where the wires touch, so r = scale + the
   wire's diameter, which the student measures. Ways: r between the surfaces 1.13·10⁻⁷; the shop page's 1 mm for the
   diameter 1.57·10⁻⁷; 0.2 mm in the zero 2.04·10⁻⁷ (3.9 % at 5 mm); the Earth's field across the wire: 0.10 (Moscow)
   or 0.17 mN (Nicosia) at 20 A, 2.1 or 3.6 % of the force at 5 mm, removed by reversing both currents; the finite
   length: 0.984 of the infinite wires' force at 5 mm, 0.936 at 20 mm.

| Lab part | taken from Explore | its own points |
|---|---|---|
| 1 | two magnets a side × {40, 25 mm} × 1…6 A × both directions; the 2 cm loop | the wire 5 and 10 mm above the middle × 1…6 A: 12; the 28 swg wire × 1…6 A × both directions: 12; a 1 cm loop at 90 and 30° × 2, 4, 6 A: 6 |
| 2 | the torque curves | the motor let go from 90, 60, 30, 0° × released or flicked (200 turns a minute) × brushes right, 45°, 90°, 180° off (friction 0.2 mN·m): 32; the held coil's warming: 1 |
| 3 | 100 g at 4, 5, 6 V; 50 g at 3 V; the loads that stall | the winding 20 K warmer, 100 g at 4, 5, 6 V: 3; reversed polarity: 1 |
| 4 | the 0.1 A grid | 3 voltages × 3 marks × 2 directions of the axis × 5 currents: 90; the current reversed, one coil reversed: 2 |
| 5 | F(r) at 20 A | the wire east–west, at 5 mm × 2, 4, …, 20 A × both signs: 20; at 20 A, the six other distances × both signs: 12; the zero 0.2 mm off, seven distances: 7 |

### 6. Numbers (*computed*)

#### 6.1 Bench A (`s30_force.txt` a–c, h, e), Br 0.20 T

| magnets a side, along the wire | B at the middle | ∫B dl | effective length | balance, 1 … 6 A | “B” from slope / L |
|---|---|---|---|---|---|
| 2, 40 mm | 63.2 mT | 2.788 mT·m | 44.1 mm | 0.284 … 1.705 g | 69.7 mT |
| 2, 25 mm | 62.7 mT | 2.071 | 33.0 mm | 0.211 … 1.266 g | 82.8 mT |
| 1, 40 mm | 28.1 mT | 1.311 | 46.6 mm | 0.134 … 0.802 g | 32.8 mT |
| 1, 25 mm | 27.7 mT | 1.002 | 36.2 mm | 0.102 … 0.613 g | 40.1 mT |

The 2 cm loop, one magnet a side: 0.543 mN/A at 90° (0.332 g at 6 A); F(α)/F(90°) at 30 / 45 / 60° 0.586 / 0.789 / 0.916; the
1 cm loop 0.520 / 0.726 / 0.877 (sin: 0.500 / 0.707 / 0.866). LD's measured table (4 cm loop, 10 A, poles 7 cm apart), the
means of its four quadrants: 5.9 mN at 30° (5.6–6.3) and 10.1 at 60° (9.9–10.4) against 11.6 sin α = 5.8 and 10.0.

The thin wire (`s30_wirebow.txt`; 0.376 mm between rigid clamps, no slack, its ends at the room's temperature, 112 K
above it at 6 A far from them): the bow at 6 A is 2.0 / 3.4 / 4.8 / 7.7 mm for 10 / 15 / 20 / 30 cm, the reading −0.5
/ −2 / −5 / −13 % (force up). Clamps that yield make it less: an upper bound.

#### 6.2 Benches B and F (`s30_force.txt` d, g, e; `s30_wires.txt`)
3B's table: slopes 7.63 and 3.95 mN/A for 50 and 20 mm poles; computed effective lengths 62.5 and 33.0 mm (the sheet's
own rule “width plus gap”: 60 and 30); ratio 1.93 measured, 1.89 computed (1.92 with µr 300, 1.88 with 3000). The
force: 7.63 mN/A with Br 1.13 T, 8.3 with the 1.23 T of the sheet's formula.

Two wires of 0.30 m at 20 A: 5.92 / 4.72 / 2.32 / 1.12 mN at 4 / 5 / 10 / 20 mm; at 5 mm 0.30 / 1.18 / 2.66 / 4.72 mN
at 5 / 10 / 15 / 20 A. LD's own constant, 2.07·10⁻⁷, lies between what its two wires give: 1.96·10⁻⁷ if their centres
are 2 mm apart at contact, 2.33·10⁻⁷ if they are 1 mm apart and called 2 (1.85 and 2.20 with leads that run straight
down), so it does not settle the wire's diameter. **[weakens]** the comparison of §1: it holds within 5 to 11 %, no
better.

#### 6.3 Bench C (`s30_motor.txt`), 10 turns, 3 A, one magnet a side, Br 0.20 T

| the turns; torque in mN·m at | 90° | 75° | 60° | 45° | 30° | 15° | mean / peak with the commutator | starts by itself from (friction 0.1 / 0.2 / 0.4 mN·m) |
|---|---|---|---|---|---|---|---|---|
| **in the grooves**, 27 × 41 mm, ±5 mm (the bench) | 1.150 | 1.007 | 0.683 | 0.344 | 0.103 | 0.013 | 0.39 | 30 / 38 / 48° |
| the same, N I A B₀ sin θ | 0.934 | 0.903 | 0.809 | 0.661 | 0.467 | 0.242 | 0.64 | 15 / 15 / 25° |
| outside the former, 31 × 45 mm in one plane | 1.665 | 1.436 | 0.764 | 0.140 | −0.053 | −0.052 | 0.31 | 44 / 48 / 53° |
| in the grooves, the magnets 40 mm high | 0.834 | 0.771 | 0.603 | 0.393 | 0.202 | 0.074 | 0.49 | 19 / 30 / 46° |

(The angle is from the field to the coil's normal; 0° is the flat position.) **[useful]** The coil is about as wide as
the magnets are high and passes close to them, so the torque is bunched round 90° and nearly gone within 30° of the
flat position (under a tenth of the peak), for every place of the turns tried. So the range where the motor cannot
start by itself is far wider than the commutator's ±15° gap: the computed reason for the maker's flick. With the
magnets turned (40 mm high) the bunching is weaker: a comparison the Explore screen offers. **[neutral]** A reversed
torque near the flat position hangs on where the turns lie (none in grooves 2 mm deep, 0.016 mN·m in grooves 1 mm
deep, 0.063 outside the former) and is below the lowest friction assumed: it could not be seen, and the screen says
nothing of it. Against friction of 0.4 mN·m the motor starts from 90° and stops after a third of a turn; with
Breckland's stronger magnets (0.38 T) it runs, and starts from 24 / 30 / 38°.

#### 6.4 Bench D (`s30_lift.txt`), r 7 mm, h 0.80 m
k = 0.01875 V·s/rad, R = 7.64 Ω; not used in the fit: torque 5.06 against the printed 5.0 mN·m, 2.52 against 2.5 W, the
best-efficiency current 0.355 against 0.35 A. Stall at 12 V: 1.57 A, 28 mN·m, 18.9 W.

| V, 100 g | I, A | v, m/s | lift, s (with the start) | η steady (whole lift), % | η with a viscous loss |
|---|---|---|---|---|---|
| 4 | 0.446 | 0.22 | 3.62 (3.75) | 12.2 (11.7) | 27.9 |
| 5 | 0.446 | 0.60 | 1.35 | 26.1 | 40.2 |
| 6 | 0.446 | 0.97 | 0.83 (0.96) | 35.5 (27.9) | 47.9 |

**How sure these numbers are** (100 g; each cause alone):

| V | the sheet's rounding (±25 rpm, ±0.005 A, its torque and power kept) | the winding 10 / 20 K warmer | pulley radius 5 / 9 mm |
|---|---|---|---|
| 4 | 3.0–5.9 s, 7–15 % | 9.4 / 6.7 % | 26.6 % / stalls |
| 5 | 1.25–1.56 s, 22–28 % | 23.9 / 21.7 % | 36.6 / 13.6 % |
| 6 | 0.79–0.90 s, 32–37 % | 33.6 / 31.8 % | 43.3 / 25.6 % |
| 12 | 0.25 s, 57–60 % | 57.9 / 56.9 % | 59.9 / 55.5 % |

At 4 V the motor works near its stall, where V − R I is a small difference: a tenth of an ohm more or less counts
there, and the agreement with the sheet at 12 V proves nothing about it. **[weakens]** The 4 V row is shown with its
band; 50 g at 3 V (2.2 s, 23.0 %; rounding 19–25 %) is the steadier slow run.

The current does not depend on the voltage, only on the load: the speed does. The maker's sentence «the 12V motor only
works with low efficiency» comes out. Best possible 60 % at 12 V, 75 g.

#### 6.5 Bench E (`s30_beam.txt`)
Coil constant 0.7442 mT/A from the wound section (the sheets' formula: 0.756 with 147.5 mm, 0.743 with 150 mm). The
field in the coils' middle plane falls by 0.06 / 0.56 / 1.23 / 4.3 % at 3 / 5 / 6 / 8 cm. At 300 V: v = 1.03·10⁷ m/s =
0.034 c, B = 1.18 mT for 5 cm; relativity −0.03 % in e/m (−1 % only at 10 kV). Currents for 300 / 250 / 200 V: r 3 cm
2.627 / 2.398 / 2.145 A; 4 cm 1.971 / 1.799 / 1.609; 5 cm 1.580 / 1.442 / 1.290. At one coil current (1.80 A) the
circle is 71.5 / 80.0 / 87.6 mm wide at 200 / 250 / 300 V and the turn takes 26.9 ns each time: the period depends on
the field, not on the speed, which is what the cyclotron uses.

| maker's table | e/m through the origin, 10¹¹ C/kg | measured / computed current at 300 V |
|---|---|---|
| 3B, k 0.756 (its own) | 1.66 / 1.68 / 1.70 (3, 4, 5 cm); the engine with the accepted e/m and the same k: 1.69 / 1.69 / 1.68 | 1.013 / 1.005 / 1.000 |
| PHYWE, R 0.2 m, 154 turns | 1.78 / 1.80 / 1.76 | 0.994 / 0.994 / 1.005 |
| LD, 130 turns, R 0.15 m | 1.34 with the formula's 0.779 mT/A; 1.82 with LD's own measured 0.67 | 1.142 |

**[useful]** 3B's low value follows from its coil radius and the field's fall, without a fitted parameter (the Earth's
field of its laboratory is unknown). LD's measured 0.67 mT/A would be its coils 185 mm apart (*hypothesis*). **[weakens]**
The Earth's field cannot be taken out by the intercept of I against √U: over 200–300 V its error is ±0.03–0.09 A for a
shift of 0.02–0.04 A; turning the apparatus does it. The gun turned 5° out of the plane: a helix of 24 mm pitch, the
diameter read 0.5 % short.

*After the implementation (W30, 2026-12-27).* The tables of §6 were computed again with the magnets as magnets and their iron (`engine/tables.py`). §6.1 ∫B dl 2.782 / 2.067 / 1.306 / 0.999 mT·m beside this
document's 2.788 / 2.071 / 1.311 / 1.002: both are known to about 0.3 %, and two solvers extrapolated give 2.788 / 2.070 / 1.310 / 1.001, so §6.1 stands. Changed [error in earlier]: §6.2 B_r 1.123 T (1.13), rests 10.1 / 13.6 / 17.0 / 23.5 mm (10.2 / 13.6 / 17.1 / 23.6); §6.3 the torque 1.154 mN·m at 90° (1.150), up to 0.4 % elsewhere, runs by itself from 29.7 / 37.2 / 47.7° (30 / 38 / 48) and no further than 126 / 110 / 77°;
§6.4 the band 7–21 / 22–34 / 32–43 % (7–15 / 22–28 / 32–37: rounding only); §6.5 with the Earth's field the circle closes from 1.13 A (north) or 1.18 A (south), not 1.16. Added: the coil's ends (a ninth less torque), 3B's 20 mm
pole pieces as a prediction (+1.1 % of its sheet), the axis to the south, the two makers' constants (1.7 % apart). Changed in the plan: six lab parts (the coil's torque and the motor's start are two atlases); no 3 V (PHYWE prints 4 to 6 V
for the experiment, 6 to 24 V for the motor); in Lab 6 the scale's zero is 0.2 mm the other way (1.885 instead of 2.04). Size 3.61 MB (estimate 2.8), CPU 146 s.

### 7. Budgets (*estimate*, `s30_budgets.txt`: the points' real curve lengths at four digits + 3 kB a header)

| part | points | kB a point | MB (gzipped) |
|---|---|---|---|
| “Force on a wire” | 280 | 5.3 | 1.46 (0.61) |
| “Two wires” | 56 | 12.2 | 0.67 (0.28) |
| “Coil between the poles” | 24 | 12.3 | 0.29 (0.12) |
| “Motor lifts a weight” | 30 | 18.6 | 0.54 (0.22) |
| “Electron beam” | 264 | 7.6 | 1.95 (0.83) |
| Watch, three recordings | 3 | 94 | 0.27 (0.11) |
| Lab 1 / 2 / 3 / 4 / 5, own points | 30 / 33 / 4 / 92 / 39 | 5.3 / 7.7 / 18.6 / 7.6 / 5.3 | 0.16 / 0.25 / 0.07 / 0.68 / 0.20 |
| **world** | **855** | | **6.6 (2.8)** |

Within the targets (150 kB, 6 MB, 12 MB). CPU: minutes for the whole world (a beam point well under 1 s, a lift under
1 s); the six maps once, under 10 minutes including one refinement.

### 8. Idealisations, risks, open questions

**Open, with the recommendation first.**
1. **D's pulley radius and winding resistance** move η more than any other numbers, and at 4 V the resistance's last
   printed digit alone moves it between 7 and 15 %. Recommended: build with 7 mm and 7.64 Ω, name both as assumptions
   in the drawer with §6.4's band, and take them from PHYWE (or a caliper and an ohmmeter) before publishing
   efficiencies; the lab measures speed and current directly, so its method stays right.
2. **Br 0.20 T for Magnadur.** Recommended: keep it, say that it is chosen, name the band 0.14–0.40 T and both
   statements behind its ends (Harris's typical value, Breckland's anisotropic magnets); a reading with S29's Hall
   probe on a real pair would settle it.
3. **Where C's turns lie.** Recommended: in the grooves (27 × 41 mm, ±5 mm), N I A B₀ sin θ beside the computed torque
   as “the same coil in a uniform field”: a sceptical reader needs the textbook curve on the same screen. Only the
   bunching round 90° and the need of a flick are claimed; no angle of rest is.
4. **Seven tabs.** Recommended: build all; if the bar is too full, “Two wires” folds into Lab part 5 first.
5. **Order.** E-MAG (M1–M7) → E-ORB, E-MOT, `force_parallel` → E-MAP → the world: Watch and screens → Lab → registry,
   RU. E-ORB and E-MOT do not wait for E-MAG (their checks use uniform fields and `charge_motion`).
6. **F's wire, 1 or 2 mm.** Recommended: 2 mm and 20 A, as LD's experiment says, both sentences on the task sheet, the
   student measuring the wire. The other choice (1 mm, 10 A, as the shop page prints) leaves a quarter of the force:
   1.18 mN at 5 mm.

**Idealisations stated in the drawer.** Magnets: uniform magnetisation, recoil permeability 1 (at 1.1 the force of A
is 4 % less, its shape the same), no demagnetised corners. Iron: constant µr. Wires: filaments at the conductor's
axis. A: the clamps rigid and at the room's temperature. C: the turns in five layers, contact resistance not modelled
(the supply holds the current), no armature reaction. D: thread without weight or stretch, one winding radius,
constant friction, no warming (R rises 0.39 % a kelvin; the lab has runs with a winding 20 K warmer). B: a point mass
on massless strands, as the sheet does; damping *assumed*. E: no gas scattering, no space charge, no field inside the
gun, a beam without width, brightness not computed; the heater's field left out. F: sensor stiff, the leads left out
(−5 % at 5 mm, −13 % at 20 mm if they run straight down; LD's text names this pull).

**Risks.** A and C hang on one solved field: M5 needs its refinement test in the engine's suite. The balance (S29,
S30) and the Earth's field must be one implementation. The high voltage (300 V, live terminals) and the hot thin wire
are named on the task sheets.

### 9. Sources (read 2026-12-25; texts kept outside the repository; no data copied but the numbers quoted)

| source | for |
|---|---|
| FRP 7–9 and 10–11 (basic, 2025), AP Physics 2 course description, AQA 7408 (AB4's downloads) | §2 |
| Philip Harris, “Magnetic flux density” practical page and yoke b8h26370; AQA practical 10 set-up slides; PMT RP10 notes | A |
| Breckland Scientific: yoke; Magnadur 40 × 25 × 6 mm (MAG-100-150) and 50 × 19 × 5 mm (MAG-100-100); Westminster motor kit (ELM-350-050) | A, C |
| Eclipse Magnetics, ferrite data sheet | Br classes |
| 3B Scientific sheets 1002661, 1002660, 1000904, 1000906, experiment UE3070700 | B, E and their measured tables |
| Institute of Physics, Episode 415; Hope Education HE1000996; preproom.org eqID 5059 | C |
| PHYWE 09475-01 (item 1646), P9501400 | D |
| PHYWE LEP 5.1.02 (e/m); LD P6.1.3.1; LD P3.3.3.1; LD P3.3.3.4 (CASSY Lab 2), 516 33, 516 31, 524 060, 726 890 | E, F, the angle's and the wires' measured data |
| “DC Motor 3D Virtual Lab”, Open Source Physics @ Singapore, iwant2study.moe.edu.sg/lookangejss/05electricitynmagnetism_21electromagnetism/ai/DCMotor/ (the page and its blogpost.html); “DC Motor Operation MicroSim”, dmccreary.github.io/intro-to-physics-course/sims/dc-motor/ (the page and dc-motor.js); found by two web searches for DC motor simulations | §1, what school simulations do |
| PASCO SF-8607; PHYWE P2410601, P2430400 | read, not used as benches |
| IGRF-14 coefficients (IAGA, NOAA NCEI) | the Earth's field, a check of S29's WMM2025 |

No code or data under copyleft was used. The makers' texts are cited, not copied into the repository.

---

## Appendix A. The scripts of this design (`explore_AB3_2026-12-25/`)

Every script has its SPDX lines; its output stands beside it as `*.txt`. They are the design's prototypes: the engine's
modules, written after them, replace their functions, and the worlds take their numbers from the engine.

| part | scripts |
|---|---|
| S35 | `s35_common`, `s35_shapes`, `s35_disc`, `s35_plate`, `s35_prism_water`, `s35_sbar`, `s35_guide`, `s35_guide_scene`, `s35_budgets`, `nbk7_check`, `html2txt`, `quotes_check_s35` |
| S29 | `emag` (the sources' prototype), `magnet_data`, `cells` (the bar cut into cells), `s29_earth` (with `WMM2025.COF`, public domain), `s29_coil`, `s29_oersted`, `s29_card`, `s29_magnets`, `s29_coil_magnet`, `s29_gap_grid`, `s29_gap_factor`, `s29_bar_grid`, `s29_electromagnet`, `s29_budgets`, `quotes_check_s29` |
| S30 | `s30_common`, `s30_wires`, `s30_force`, `s30_motor`, `s30_lift`, `s30_beam`, `s30_wirebow`, `s30_budgets`, `s30_all.sh` (all of them in one container), `quotes_check_s30` |

`s30_beam` checks the Earth's field against IGRF-14, whose coefficient file (`igrf14coeffs.txt`, IAGA and NOAA NCEI) is not
copied here: its hash is in `sources_checked.txt`.
