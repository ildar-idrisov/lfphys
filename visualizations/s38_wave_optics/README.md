# s38 — Interference, diffraction and polarisation of light

**English** | [Русский](README.ru.md)

A school demonstration and laboratory work (grade 9: the demonstration «Волновые свойства света.»; grade 11: «Волновая
оптика. Интерференция света. Когерентные источники.», «Дифракция света. Дифракционная решетка. Условие наблюдения главных
максимумов при падении монохроматического света на дифракционную решетку.», «Поляризация света.», the demonstrations
«Наблюдение интерференции света.», «Наблюдение дифракции света.», «Получение спектра с помощью дифракционной решетки.»,
«Наблюдение поляризации света.», «Определение длины волны лазера.»; AQA 7408 3.3.2.1 «Interference and diffraction using
a laser as a source of monochromatic light.» and required practical 2, 3.3.2.2 «Plane transmission diffraction grating at
normal incidence.», 3.3.1.2 «Polarisation as evidence for the nature of transverse waves.»; AP Physics 2 unit 14; IB
C.3). A laser through LD Didactic's slit diaphragms and gratings onto a screen, a soap film's colours, and polariser
sheets: Young's fringes with their missing orders, a grating's orders computed rigorously beside the thin-grating
theory, and Malus's law with a real sheet's principal transmittances. Everything shown is computed in the run by the
engine; there are no law parameters.

Design: `../../lfphys/sources/explore_AB4_2026-12-19_design.md` §1, §3.4, §5, §6, §8–§9 (step W38), with its notes after
the implementation of the engine (§3.1: the steps E-RP, E-GR, E-DATA). The engine's sources:
`../../lfphys/sources/gratings_2026-12-22.md` (the gratings; S38's table of the rigorous against the scalar values is
`../../lfphys/sources/gratings_2026-12-22/s38_gratings.txt`) and `../../lfphys/sources/optics_data_2026-12-21.md` (the
polariser sheet, the lasers). Open items: `../../STATUS.md` V59.

## 1. The screens

### Watch (one recording; its numbers are the run's, checked by `tests/test_s38_wave_optics.py`)

* `turning` (24 s, world time at ×1): a lamp's light (a black body at 2856 K, as the eye weighs it) through two real
  polariser sheets (Knight Optical's POL-HN38-R). The analyser turns once in 10 s behind the polariser: crossed (at
  2.5 s) the two sheets pass 0.0049 % of the lamp's light (ideal: 0), parallel again (at 5 s) 29.96 % (ideal sheets:
  50 %); the playback waits at both captions. At 12.5 s the analyser
  stops crossed; at 13 s a third sheet goes in between them at 45° and the light comes back, 5.72 % (ideal: 12.5 %); the
  middle sheet then turns, and the light goes out each time it lines up with either sheet. The light behind the
  analyser is drawn in its computed colour. The poster is the frame at 16.5 s (the middle sheet at 45° to both, the
  light back at 5.72 %).

### Explore «Slits» (36 points, static: LD 469 85's four double slits and LD 469 86's 2, 3, 4, 5 and 40 slits × the diode laser or the He-Ne laser × the screen at 1 or 2 m)

The diaphragm's slits to scale with the beam's computed width across them; the screen as the run computed it (the
profile across the slits times the free beam's profile along them, in the laser's colour); the intensity across the
screen as a percentage of the open beam's centre, the fringes an eye counts marked. Readouts: the first maximum beside
the centre (with λL/g as its reference), the last bright fringe seen and how many are seen, the brightest point and the
light the diaphragm passes. What the bench shows:

* **the missing orders** where g/b is whole: LD 469 85's pair 1.00 mm apart (g/b = 5) loses its fifth and tenth fringes to
  one slit's zeros (below 0.2 % of the centre), so a count across them jumps;
* **the beam's width matters**: the He-Ne's beam is 0.29 mm wide (1/e² half-width) at the diaphragm, so the pair 1.00 mm
  apart gets 0.63 % of its light (the brightest point 0.25 % of the open beam's); the diode's 2 mm beam gives that pair
  19.4 %. On the 40 slits the diode lights about eight: its principal maxima are spots as wide as the beam, at 2 m within
  0.1 % of λL/g, at 1 m 3 % inside it (the near field);
* the first maximum beside the centre lies 4.8 % inside λL/g for the pair 0.50 mm apart (one slit's pattern falls off
  across it) and 20 % inside for the pair 0.25 mm apart (g/b = 1.25).

### Explore «Gratings» (36 points, 30 built and 6 refused: LD 469 98 or 100, 300, 600 lines/mm × aluminium lines, a sinusoidal or a lamellar relief × the He-Ne laser, the diode laser or the lamp; the screen 1.20 m wide at 1 m)

The bench seen from above with each order's ray at its computed angle and brightness, the screen's strip (each order a
spot of its computed width and power; with the lamp the spectra in their computed colours), and the orders' powers for
s and p light with the thin-grating theory's value marked. LD 469 98 is drawn on a foil (lines only): its reliefs are
refused. What the bench shows ([useful], step E-GR's table reproduced):

* at 600 lines/mm (λ/d = 0.38) the thin-grating theory fails: the sinusoidal relief's order +1 carries 42.5 % (s) and
  36.8 % (p) in the glass against its 33.9 %; the lamellar relief's order 0, «missing» in theory, keeps 4–5 %; the
  aluminium lines' «missing» order 2 has about 1 %; order +3 propagates in the glass but is trapped by total reflection
  at the back face;
* at 100 lines/mm and LD 469 98 the two agree within the Fresnel loss and the aluminium's absorption (4–7 %: order 0
  of 100 lines/mm in s light is 6.6 % below the scalar 25 %);
* x/L for sin θ at 600 lines/mm: the first order lies 22.31° off the axis, 410 mm from the centre at 1 m, and x/L gives λ
  8.05 % too large (1/cos θ − 1 = 8.09 %, the plate's first millimetre at the glass's angle moves the spot 0.15 mm in);
* with the lamp, orders 2 and 3 of 300 lines/mm overlap; 600 lines/mm spreads its first order over 215 mm.

### Explore «Soap film» (4 points: daylight or the lamp × seen at 0° or 45°; an axis over the film's thickness, 0–1500 nm in steps of 5 nm)

The film in its frame coloured by the run's colour of each thickness (the thickness growing downwards: a display of the
colours, not a draining film's profile), the thickness shown marked with its colour, and the reflected spectrum there.
In daylight (a black body at 6504 K) a film of 5 nm is black (0.05 %), of 100 nm grey-white (#858684), of 200 nm purple
(#4e0062); the colours repeat and fade towards 1500 nm; under the lamp the same films are warmer (100 nm: #ac7c41). The
design's (T) values are reproduced.

### Explore «Polarisers» (20 points: a polariser and an analyser, three sheets with the middle one at 45°, the light reflected by glass at Brewster's angle or at 50°, the light straight into an analyser × real or ideal sheets × the lamp or the diode laser; an axis over the analyser's angle, 0–360° in steps of 5°)

The light, the sheets with their axes at their angles (or the glass plate at its angle of incidence, the light
reflected by it to the analyser), the light meter's reading, and the readings computed up to the angle shown. With the
real sheet and the diode laser (100 : 1, along the polariser) the crossed pair passes 0.0021 % (E-DATA's value): the
sheets' k₁k₂ at 635 nm, since the polariser takes out the laser's own 1 % across; in the lamp's light 0.0049 %, the
sheet leaking at the violet end of the spectrum; three real sheets crossed pass 5.72 % of the lamp's light and 10.39 %
of the laser's (ideal: 12.5 % and 24.75 %). The laser straight into the real analyser (no polariser: the commonest
school Malus experiment) gives 74.43 % at most and 0.75 % at least: the laser's own 100 : 1, not the sheet's k₂, sets
the minimum (STATUS V59 (ac)); the lamp's light straight into it reads 38.70 % at every angle (unpolarised light). The
plate stands at one angle for every colour, Brewster's angle for 550 nm (56.6°): the reflected light is almost wholly
s, and an ideal analyser across it reads 7.6·10⁻⁶ % of the lamp's light (the other colours' Brewster angles differ by
up to 0.2°) and 4.2·10⁻⁷ % of the laser's; at 50° the lamp's reflected light keeps 0.19 % across it.

### Lab work: a bench in three parts, nothing judged (the task sheet: FRP grade 11 demonstrations, AQA RP 2)

1. **The wavelength of a laser** (an axis over the screen's distance, 0.5–1.0 m in steps of 0.1 m; LD 469 98 or 100,
   300, 600 lines/mm as sinusoidal reliefs × the He-Ne laser or a diode LD 471 791 whose unit lases at 630, 635 or 640 nm
   as the teacher sets): the grating's label, a tape from the grating's face, the bench's scale from the rider's mark,
   rulers on the screen to orders +1, −1 and between them. The ways ([useful], computed on the bench, the screen at 1 m
   and the He-Ne): λ = d·sin θ with sin θ = x/√(x² + L²) gives 632.8 nm within the readings; x/L for sin θ at 600
   lines/mm gives +8.05 %; the bench scale's L (the plate stands 15 mm behind the rider's mark, an assumption of the
   holder; the error is proportional to it: −0.88 % at 10 mm, −1.72 % at 20 mm) −1.30 % at 600 lines/mm; the distance
   between the orders −1 and +1 taken for x gives twice λ; a diode unit at
   640 nm taken as LD's printed 635 nm is 0.75 % off; LD 469 98's order +1 lies 5 mm from the centre, so a reading to the
   millimetre is 10 % of it.
2. **Young's slits** (an axis over the screen's distance, 1.0–2.0 m; LD 469 85's four pairs × the diode or the He-Ne):
   the diaphragm's label (g and b), a tape, rulers to the first bright fringe beside the centre and to the last one seen,
   and the count of the fringes seen. The ways ([useful], the diode, the screen at 1 m, an eye that sees down to 1 % of
   the brightest point): w from the first fringe gives λ 20.4 %, 4.8 %, 1.7 % and 0.6 % too small for g = 0.25, 0.50,
   0.75, 1.00 mm (one slit's pattern pulls the fringe in; with the diode's beam 1.6–2.5 mm wide, the printed 2 mm
   ±25 %, these are 20.2–20.5 %, 4.5–5.1 %, 1.3–1.9 % and 0.2–0.8 %); over the fringes counted to the last one seen (3,
   5, 6 and 9 of them) the fringes too dim to see and those missing at g/b = 5 are not counted, and λ comes out 1.0 %,
   20.4 %, 50.2 % and 44.4 % too large; the slit width b taken for g; the He-Ne's narrow beam barely lights the pair
   1.00 mm apart. **How many fringes are seen is an assumption on the eye** (the drawer lists the counts at 0.3, 1 and
   3 % of the brightest point for every point); with the diode at 1 m:

   | g | seen on one side at 0.3 / 1 / 3 % | λ from the last one seen at 0.3 / 1 / 3 % |
   |---|---|---|
   | 0.25 mm | 3 / 3 / 2 | +1.0 / +1.0 / −3.9 % |
   | 0.50 mm | 6 / 5 / 3 | +14.6 / +20.4 / +31.8 % |
   | 0.75 mm | 8 / 6 / 5 | +24.5 / +50.2 / +19.5 % |
   | 1.00 mm | 12 / 9 / 5 | +8.3 / +44.4 / +59.8 % |

   The size of the error depends on the eye, and at g = 0.25 mm even its sign; a sharper eye does not always do better. Counted across the centre (from fringe
   −n to +n) the number of spacings doubles and λ is the same (the pattern is symmetric). Over the screen's positions
   1.0–2.0 m ten fringes are seen on one side only at 0.3 % with the pairs 0.75 mm (at 2 m) and 1.00 mm; across the
   centre ten spacings or more with the pairs 0.50–1.00 mm at 0.3 % and 1 %, 0.75–1.00 mm at 3 %; either way the
   fringes counted are not consecutive orders.
3. **Malus's law** (on Explore «Polarisers»' atlas): the analyser's scale and the light meter. The ways: ideal sheets
   assumed (the crossed light 0, the third sheet 12.5 %); the lamp's light through a sheet taken as k₁ = 1 (a real pair
   passes 29.96 % parallel, not 50 %); the laser taken as wholly polarised (straight into the analyser its minimum is
   0.75 %, not 0); three sheets against two.

The task sheet has three variants: the He-Ne's wavelength with the gratings, «is this diode laser at 635 nm?» (the unit
at 640 nm), and Malus's law.

## 2. What is computed, and how

* **Slits.** A laser is a coherent Gaussian beam of its printed diameter (LD 471 830: 0.48 mm, its printed 1.7 mrad is a
  TEM00 beam's 1.68 mrad; LD 471 791: 2 mm, its 0.5 mrad is 1.24 times a Gaussian beam's), its waist at the exit window,
  0.20 m before the diaphragm. In the slits the field is the beam's (Kirchhoff's boundary values; b/λ ≈ 315), nothing on
  the photographic film. Across the slits it is propagated to the screen by the engine's exact angular spectrum in 2-D
  (`core.optics.angular_spectrum`, fp64, 0.5 µm samples, a window four times the screen's half-width on each side); along
  the slits (longer than the beam) the free beam goes on. The screen's image is the product of the two; their coupling
  in the exact propagation is below 3·10⁻⁴ rad of phase (computed per point; 2.1·10⁻⁴ at most over the Explore grid).
  Kirchhoff's boundary values are the model's own error, not estimated by a second model: of the order λ/b ≈ 3·10⁻³ of
  the field, near the slits' edges. **The fringes an eye counts** (an assumption) are the maxima that reach 1 % of the
  brightest point and stand out by as much from every brighter fringe: on each side, the darkest gap between the fringe
  and the next brighter one lies at least 1 % of the brightest point below it (SciPy's topographic prominence). An eye
  that does not see a difference below 1 % does not see a shallower dip either: two humps with a shallower dip between
  them are one band, counted once. Example (the diode, the pair 1.00 mm apart, 1 m): near the missing fifth fringe two
  humps of 1.72 % and 1.74 % stand 3.47 and 3.85 mm from the centre with a dip of 1.34 % between them and darks of about
  0.27 % on either side; they are one band, 1.47 % above those darks, counted once. The counts at 0.3 % and 3 % are
  shown beside those at 1 % (§1, Lab part 2).
* **Gratings.** The rigorous coupled-wave analysis (`core.optics.gratings.solve`; the reliefs with its default window:
  every propagating order and 20 more, widened when the solver's own estimate of the error is above 2·10⁻³; the
  aluminium lines with a stated one, at least −80…80, because 20 orders beyond the propagating ones leave errors up to
  9.9·10⁻³ against a ±400 window, in p light at 300 lines/mm) of step E-GR's model profiles on N-BK7, s and p; each
  order that leaves the parallel back face times that face's Fresnel transmission at its own glass angle; the light
  the back face reflects is not followed. The orders shown are those **leaving the back face into the air** (W38's
  choice, STATUS V59 (p)): those that propagate only in the glass are listed in the drawer as trapped. The lamp's
  spectra: every 10 nm from 400 to 700 nm, the slit's image 2 mm wide at each wavelength's place, CIE 1931 colours,
  the strip's brightest pixel at half the display's range.
* **Soap film.** Airy's formula (`core.optics.thin_films.airy`) for water at 20 °C (`core.data.water_index`, IAPWS
  R9-97) in air, s and p averaged; colours by CIE 1931 (`tools.colour`) under a black body.
* **Polarisers.** Density matrices through Jones matrices (`core.optics.polarization`) with the sheet's k₁(λ), k₂(λ)
  (`core.data_optics.polariser_principal`), the plate's Fresnel amplitudes; the laser at its line, the lamp weighted by
  its spectrum and the eye's ȳ(λ) over the sheet's 400–760 nm.

## 3. How we know this is right («How we know this is right»)

* Slits: the angular spectrum against the exact Rayleigh–Sommerfeld integral of the same boundary values (the engine's
  kernel `core.optics.scalar.rs_kernel`, Gauss–Legendre quadrature) at 81 points of the screen, within 4.2·10⁻⁵ of the
  brightest point over the Explore grid (tolerance 2·10⁻⁴); the open beam's centre against |q₀/q| within 2.3·10⁻⁸; the
  far field of 40 slits at 2 m against the grating equation (test).
* Gratings: the truncation. The reliefs: the solver's own estimate of its error ≤ 8.6·10⁻⁴ at the lasers' points and ≤
  2.0·10⁻³ at the lamp's 31 wavelengths (tolerance 2·10⁻³). The aluminium lines: the change when the window is cut to
  3/4 is ≤ 6·10⁻⁴ at the lasers' points (the lamp's wavelengths are solved without it, which their check says). That
  change is not the error: measured against a ±400 window (the review's way,
  `reviews/archive/2026-12-22_internal_AB4-S38-wave-optics/response_checks/truncation_400.py`), the aluminium lines'
  efficiencies change by at most 8.7·10⁻⁴ at the lasers' lines and 1.7·10⁻³ over the lamp's 400–700 nm (p light, 100
  lines/mm; the 3/4 window understates it up to 15 times); LD 469 98's ±319 against ±519 by 2.7·10⁻⁴. The energy
  balance to round-off; step E-GR's table reproduced within 6·10⁻⁴ (test); the back face's transmission written out
  (test).
* Film: Airy's formula against the characteristic matrices to 10⁻¹⁵; the single film's closed form (test).
* Polarisers: the matrices against Malus's law with the principal transmittances written out, to 10⁻¹⁶.

## 4. What stays an idealisation (stated in the drawer)

* the lasers' beams as coherent Gaussian beams of the printed diameters, their waists at the exit, 0.20 m before the
  diaphragm (assumptions); a diode's beam is neither Gaussian nor round;
* the slits longer than the beam (LD prints no length); the film opaque, the slits clear;
* the gratings' profiles are models (no maker prints one; step E-GR): N-BK7 for a replica's resin and LD's foil, the
  plate 1.0 mm thick; the lasers' polarisation at 45° to the grooves (the mean of s and p); the light the back face
  reflects not followed; the spots' widths from the beam's width with a 1/cos²θ footprint (the anamorphic change of the
  order's divergence not modelled); a spot narrower than 2.5 px is drawn 2.5 px wide;
* the diode unit's wavelength: LD prints 635 nm without a tolerance; 630 and 640 nm are an assumption of ±5 nm;
* the bench scale's offset of 15 mm (the holder) is an assumption (band 10–20 mm; the error is proportional to it);
* the soap film as water without the soap's own layers; one thickness at a time;
* the polariser sheet's k₁, k₂ from Knight Optical's printed curves (400–760 nm); the laser's weak cross-polarised part
  incoherent; the meter reads like the eye (ȳ), nothing scattered; the glass plate at one angle, Brewster's for 550 nm;
* «seen»: a fringe of 1 % of the brightest point, set off from every brighter fringe by a dark 1 % deeper (an
  assumption on the eye; band 0.3–3 %, §1);
* Kirchhoff's boundary values (their error of the order λ/b ≈ 3·10⁻³ of the field near the edges, not estimated).

## 5. Sizes and cost

Measured on 2026-12-27 by a full private build on the engine of plan AB3 (Docker, CPU, `--jobs 1`, one BLAS thread, 2
CPUs of a shared host): the world 0.86 MB (the design's estimate 2.34 MB), 412 s of CPU (the design's 0.93 h), 415 s of
wall. (The build of 2026-12-23, `--jobs 2`: 592 s of CPU, «Gratings» 433 s; W38's of 2026-12-22: 765 s.)

| part | points | gzip | largest point | CPU |
|---|---|---|---|---|
| Watch `turning` (24 s, 480 frames) | — | 16.8 kB | — | 19 s |
| Explore «Slits» | 36 | 196 kB | 5.8 kB | 19 s |
| Explore «Gratings» | 30 + 6 refused | 75 kB | 4.2 kB | 301 s (the lamp's 31 wavelengths on LD 469 98: 600–1000 orders each) |
| Explore «Soap film» | 4 × 301 thicknesses | 283 kB | 70.2 kB | 1.4 s |
| Explore «Polarisers» | 20 × 73 angles | 43 kB | 2.4 kB | 26 s |
| Lab part 1 | 16 × 6 positions | 45 kB | 3.2 kB | 30 s |
| Lab part 2 | 8 × 5 positions | 186 kB | 20.8 kB | 16 s |
| Lab part 3 | on «Polarisers»' atlas | — | — | — |

## 6. Tests

`tests/test_s38_wave_optics.py` (the kit, the slits against the far field and the Rayleigh–Sommerfeld integral, the
missing orders, the rule of the fringes seen and its band, the gratings against E-GR's table, the back face and a ±400
window, the orders' powers, spots and colours, the film against the closed form and the design's colours, the
polarisers against the closed forms with Brewster's plate at its one angle and the laser straight into the analyser, the
colours behind three sheets, the Watch numbers, every way of the bench on the built atlas with `LFVIZ_S38_ATLAS`) and
`tests/s38_screens.mjs` (the bench and the plot inside their boxes on every screen, the glass plate at its computed
angle, at 1280 and 390 px).

## 7. Sources

LD Didactic's shop pages 469 85, 469 86, 469 98, 471 791 (read for the design and E-DATA) and the instruction sheet of
the He-Ne laser 471 830 (read 2026-12-22; the downloads are kept outside the repository); Knight Optical's POL-HN38-R
(`core.data_optics`); IAPWS R9-97 (`core.data`); SCHOTT's N-BK7 and Rakić's aluminium (`core.optics.materials`); the
FRP 7–9 and 10–11 of 2025, AQA 7408 v1.3, the AP 2 CED (the design §1.4).
