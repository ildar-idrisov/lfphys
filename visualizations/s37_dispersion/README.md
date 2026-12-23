# s37 — Dispersion: the prism, the spectrum, colour and the rainbow

**English** | [Русский](README.ru.md)

A school demonstration and laboratory work (grade 9: «Разложение белого света в спектр. Опыты Ньютона. Сложение
спектральных цветов. Дисперсия света.», the labs «Опыты по разложению белого света в спектр.» and «Опыты по восприятию
цвета предметов при их наблюдении через цветовые фильтры.»; grade 11: «Дисперсия света. Сложный состав белого света.
Цвет.», the demonstrations «Наблюдение дисперсии света.», «Получение спектра с помощью призмы.» and the lab «Наблюдение
дисперсии света.»). The AP Physics 2 anchor (unit 13) is the refraction it builds on: the course description names no
dispersion («The index of refraction of a given medium is inversely proportional to the speed of light in the
medium.»), and AQA's only «Material and modal dispersion.» is about optical fibres (design §1.4).

Three benches, each computed in the run by the engine:

* **the prism**: Newton's arrangement — a lamp behind a slit, an iris, a lens that images the slit, a 60° prism of a
  real glass on a turning table (or two prisms, the second inverted) and a screen 1 m away. Every ray is traced by
  the engine's non-sequential tracer: Snell's law at each face with the glass's index at its own wavelength,
  Fresnel's split into the transmitted and the reflected ray with the polarisation carried, total reflection, the
  glass's absorption on every path; each line image is then blurred by the iris's diffraction. The colours on the
  screen are where that light lands;
* **colours through filters**: a paper of a colour chart in the lamp's light or in sunlight, seen through a SCHOTT
  colour filter glass: the light that reaches the eye at each wavelength, its colour by the CIE 1931 functions;
* **the rainbow**: a parallel beam on a water drop and on a round flask of water, every reflection inside followed.

There are no law parameters. Design: `../../lfphys/sources/explore_AB4_2026-12-19_design.md` §1, §3.1, §3.3, §5, §6
(step W37).

## 1. The screens

### Watch (two recordings; their numbers are the runs', checked by `tests/test_s37_dispersion.py`)

* `newton` (30 s): Newton's experiment with an N-F2 flint prism set at the d line's minimum deviation. The lamp
  flashes for 10 ps; the light's front moves along the computed rays at the group path c·t (slowed down in the prism,
  ×3·10⁻¹¹, and at the screen, ×3·10⁻¹²); each part of the screen lights up when its first light arrives. The yellow d
  line is turned by 48.197° (the closed form's 2 asin(n sin 30°) − 60° to 10⁻¹⁵); on the screen the spectrum spans
  63.2 mm from red (656.3 nm) to violet (404.7 nm), each colour an image of the slit (the places of the chief rays); the
  violet light's place lights up 13.2 ps after the red's (its group index in the glass is larger). That is the run's
  arrival map, the earliest light in each bin, which the Watch draws: the rays nearest the apex cross the least glass,
  so it is less than the 16.2 ps between the two chief rays.
* `recombine` (30 s, «More recordings»): two prisms of the same glass, the second inverted with its faces parallel to
  the first's and set close to it (the d ray crosses 2 mm of air between them): together a block of glass with
  parallel faces; the slit is 2 mm wide. The second prism turns each colour back by as much: the colours leave it
  parallel, red and violet 0.6 mm apart on the screen instead of 63.2 mm with one prism. The slit's image is 2.3 mm
  wide (at half its brightness), white in its middle (the colour of all the light on the screen within 0.01 in x, y)
  and coloured only at its edges, red on one side and blue on the other.

### Explore «Prism» (10 points: the glass — fused silica, N-BK7, N-F2, N-SF11, N-SF66 — × the lamp's white light or a mercury lamp; an axis over the table's angle: the incidence 25–85° by 1° and the d line's minimum exactly, 62 positions)

The slider is the prism table's scale: turn the prism and watch the spectrum move on the screen, stop and come back
(the minimum deviation), and at small and large incidences disappear (the light totally reflected inside the prism,
or missing the screen, which stays fixed in the room). The screen is drawn twice: «the screen» in one window per point,
fixed in the room (every position's lit part and 15 % beyond, its scale in mm), on which the spectrum moves and
stretches as the table turns, and below it «enlarged» the lit part at the position shown (its own scale), which keeps
the lines' structure visible. The readouts: the incidence; the deviation of the violet (404.7 nm), green (546.1 nm)
and red (656.3 nm) light; the spectrum's width on the screen from 404.7 to 656.3 nm; the share of the light through the
iris that reaches the screen (luminous: each wavelength weighted by the light's own spectrum and the eye's
sensitivity; the faces' reflections and the glass's absorption take the rest). Overlays: the rays, the screen's scale.

At the d line's minimum (the closed-form incidence, a position of the axis), computed by the run:

| glass | n_d | i at the d minimum | δ(d) | δ violet 404.7 / green 546.1 / red 656.3 nm | spectrum 404.7–656.3 nm on the screen | light on the screen | the table's angles with green light on the screen |
|---|---|---|---|---|---|---|---|
| fused silica | 1.45846 | 46.82° | 33.644° | 34.585 / 33.779 / 33.469° | 19.6 mm | 83.5 % | 26–81° |
| N-BK7 | 1.51680 | 49.32° | 38.647° | 39.841 / 38.816 / 38.429° | 24.8 mm | 81.1 % | 30–82° |
| N-F2 | 1.62005 | 54.10° | 48.197° | 51.318 / 48.592 / 47.712° | 63.2 mm | 76.6 % | 38–83° |
| N-SF11 | 1.78472 | 63.17° | 66.343° | 74.921 / 67.271 / 65.250° | 170.1 mm | 66.5 % | 52–85° |
| N-SF66 | 1.92286 | 74.04° | 88.070° | — / 90.392 / 85.647° | — | 45.9 % | 69–85° |

N-SF66's violet line (n_h 2.009, n sin 30° ≥ 1) never leaves the prism at any angle of the table: it is totally
reflected at the second face, the design's «violet trapped in N-SF66»; its blue line (n_g 1.983) leaves it only at
grazing incidence (from 80°), turned so far that it passes beside the screen; below 80° it is totally reflected too.
So neither reaches the screen. At small incidences every glass reflects all the light totally (N-BK7 below 30°).
[error in earlier: the README and Lab part 1's text said that the blue line never leaves the prism either.]

### Explore «Colours and filters» (40 points: the filter — none, red RG610, green VG9, blue BG25, yellow GG495 — × the white, red, green or blue paper × the lamp or sunlight)

Three patches: the paper in this light, the same paper through the filter, the white paper through the filter; the
spectra beside them (the light, the paper's reflectance, the filter's transmittance, what reaches the eye). The
readouts: the brightness seen (the white paper without a filter in the same light = 100 %), the chromaticity x, y, and
how much of the light's brightness the filter passes. The colours are shown without chromatic adaptation: the white
paper in the lamp's light is orange-white, as a camera set for daylight shows it (an adapted eye sees it white).

The brightness seen (%, the white paper without a filter = 100), computed by the run:

| paper \ filter, the lamp | none | red RG610 | green VG9 | blue BG25 | yellow GG495 |
|---|---|---|---|---|---|
| white | 100 | 19.82 | 20.94 | 0.65 | 88.54 |
| red | 17.60 | 10.61 | 1.17 | 0.03 | 15.90 |
| green | 25.23 | 2.22 | 6.93 | 0.09 | 22.49 |
| blue | 4.53 | 0.71 | 1.02 | 0.16 | 3.64 |

| paper \ filter, sunlight | none | red RG610 | green VG9 | blue BG25 | yellow GG495 |
|---|---|---|---|---|---|
| white | 100 | 12.88 | 24.71 | 1.56 | 85.80 |
| red | 12.63 | 6.56 | 1.19 | 0.06 | 11.28 |
| green | 27.60 | 1.48 | 8.40 | 0.20 | 24.22 |
| blue | 5.39 | 0.46 | 1.32 | 0.41 | 3.79 |

The white paper without a filter has the chromaticity x 0.4483, y 0.4105 in the lamp's light and 0.3297, 0.3410 in
sunlight.

### Explore «Rainbow» (9 points: a raindrop, a flask of water with a wall of n_d 1.4714 or 1.4735 × sunlight, the lamp or a sodium lamp)

The sky around the point opposite the Sun (the antisolar point) in the run's colours, and one radius from 30° to 58°
enlarged. The light reflected once inside makes the primary bow and the bright sky inside it; twice, the secondary
bow outside (an overlay); Alexander's dark band between them.

The bows' angles from the antisolar point, computed by the run (the extreme angles of the rays reflected once or
twice inside):

| | primary at 400 / 550 / 700 nm | its width 400–700 nm | secondary at 550 nm | Alexander's band at 550 nm |
|---|---|---|---|---|
| raindrop | 40.567 / 41.834 / 42.440° | 1.873° | 51.331° | 9.497° |
| flask, wall n_d 1.4714 (reflection at the glass's outer surface) | 41.648 / 42.946 / 43.569° | 1.920° | — | — |
| flask, wall n_d 1.4735 | 41.662 / 42.960 / 43.583° | 1.921° | — | — |

The flask has two primary bows: the light reflected at the glass's outer surface (42.946°, 5.10 % of the light leaving
the flask) and at the water's surface inside the wall (46.131°, 0.23 %). **A flask is not a drop**: its bright bow lies
1.112–1.126° (the wall's index band) further out than the raindrop's at 550 nm, with the stated wall of 1.5 mm; with a
wall of 1 mm 0.729°, of 2 mm 1.507° (the world's check «wall»). The design's «a flask's bow 1.1° from the drop's» is
reproduced by the run for this wall; how far a real flask's bow lies depends on its wall's thickness, which no maker's
sheet gave (a hypothesis for a real flask until its wall is measured).

### Lab work: a bench in three parts, nothing judged (the task sheet: FRP grade 9's two labs and grade 11's lab)

* **Part 1 «The deviation and its minimum»** (its own atlas: fused silica, N-BK7, N-F2, N-SF11 in the mercury lamp's
  light; an axis over the table's angle by 1° over the angles at which all four lines reach the screen, and the d
  line's minimum: fused silica 27–81°, N-BK7 31–82°, N-F2 40–83°, N-SF11 58–84°): with the mercury lamp, turn the
  table and read the deviation of the violet (404.7), blue (435.8), green (546.1) and yellow (577.0 nm) lines on the
  goniometer (division 0.05°); the table's scale (division 1°); the formula columns n = sin((60° + δ)/2) / sin 30° for
  three of the lines; a plot of δ against i with a fit (a parabola or a line). **The turn is cut** to the angles at
  which every goniometer reads: beyond them the lines vanish one by one — toward small incidences at the
  total-reflection edge, the violet first, toward grazing incidence beside the screen — and the «Prism» screen shows
  that (with the mercury lamp, its readouts «totally reflected inside the prism» and «misses the screen»). The cut is
  not the bench's own: Lab work opens an axis at its first position and the browser checks of every world measure at
  its first, its last and seven positions between, and a position where a goniometer gives no number refuses the whole
  row; a turn that kept the dark ends could not be read there (an open item of the framework, `../../STATUS.md` V59).
  N-SF66 is on «Prism»: its violet line never leaves the prism, its blue line passes beside the screen.
* **Part 2 «The slit's width and the yellow pair»** (its own atlas: N-BK7, N-F2, N-SF11, N-SF66 × the mercury or the
  sodium lamp; an axis over the slit's width, 0.1–2 mm, 10 positions; at the d line's minimum): the slit's micrometer,
  a ruler on the screen (the yellow lines' distance) and a narrow light meter (the dip of light between the lines
  below the fainter line's peak, read in the screen's 0.05 mm bins). The narrowest slits are near the iris's
  diffraction limit: each line's image is the slit's image blurred by about 0.05 mm (§3).
* **Part 3 «Colours through filters»** (on the «Colours and filters» atlas): a luminance meter and a colorimeter.

## 2. The ways of the bench (computed in the atlases; asserted by the tests on the built atlas)

Lab work leaves every way open and judges none; these are the outcomes the run computes (README numbers checked by the
tests on the built atlas).

1. **Each line at its own minimum** (part 1): turned to the table angle where its deviation is smallest on the 1°
   scale, each mercury line gives n = sin((60° + δ)/2)/sin 30° within 3.4·10⁻⁵ of the glass's data (fused silica,
   N-BK7, N-F2, N-SF11; the goniometer's 0.05° alone is 2.4–6.0·10⁻⁴ in n, from N-SF66 to fused silica: dn/dδ =
   cos((A + δ)/2) / (2 sin(A/2))). **The parabola**: δ(i) is not symmetric about its minimum (steep toward the
   total-reflection edge, flat toward grazing incidence), so a parabola fitted (the lab's fit, with the instruments'
   errors) to every row of the turn at which all four lines are read puts its vertex 0.3–2.0° beyond the minimum
   (the green line's; fused silica, N-BK7, N-F2, N-SF11); fitted to the rows within ±5° of the smallest reading it finds
   the minimum within 0.20° of it. [error in earlier: «the parabola through δ(i) puts its vertex at the minimum».]
2. **One table angle for every line**: reading all lines at the green line's minimum overestimates the violet line's n
   by 6.4·10⁻⁵ (N-BK7), 5.2·10⁻⁴ (N-F2), 2.9·10⁻³ (N-SF11): the violet's own minimum lies 0.51° (N-BK7), 1.34° (N-F2),
   3.47° (N-SF11) further (the closed form's incidences).
3. **The formula away from the minimum**: 10° beyond the green line's minimum the deviation is 1.23–4.20° larger and
   the formula's n 0.014–0.021 too high (fused silica +0.0145, N-BK7 +0.0143, N-F2 +0.0165, N-SF11 +0.0207, N-SF66
   +0.0175).
4. **N-SF66's violet** («Prism» with the mercury lamp and N-SF66): the violet and blue lines never reach the screen (the
   violet totally reflected at every angle, the blue beside the screen from 80°); the yellow and green do.
5. **The slit too wide** (part 2): the light between the yellow lines below the fainter line's peak (%), by the slit's
   width (a dip below 1 % is one line; the pairs' distance on the screen in brackets; the sodium doublet at
   D2 : D1 = 2 : 1, the mercury pair at 1 : 1, §5):

| glass, lamp | 0.1 | 0.15 | 0.2 | 0.3 | 0.4 | 0.5 | 0.7 | 1.0 | 1.4 | 2.0 mm |
|---|---|---|---|---|---|---|---|---|---|---|
| N-BK7, Hg (0.142 mm) | 8.9 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| N-F2, Hg (0.328 mm) | 92.5 | 85.5 | 70.6 | 0 | 0 | 0 | 0 | 0 | 0.1 | 0.1 |
| N-SF11, Hg (0.761 mm) | 99.0 | 98.8 | 98.5 | 97.4 | 94.2 | 80.6 | 0 | 0 | 0 | 0.1 |
| N-SF66, Hg (1.830 mm) | 99.7 | 99.7 | 99.6 | 99.5 | 99.4 | 99.3 | 98.9 | 94.2 | 60.5 | 0.2 |
| N-BK7, Na (0.038 mm) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| N-F2, Na (0.087 mm) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| N-SF11, Na (0.201 mm) | 25.9 | 0.2 | 0 | 0 | 0 | 0 | 0 | 0 | 0.1 | 0.1 |
| N-SF66, Na (0.469 mm) | 84.7 | 80.9 | 72.7 | 46.1 | 0 | 0 | 0 | 0 | 0 | 0.1 |

   The two lines are seen apart while the slit's image (about 1.1 times the slit, blurred by the iris's diffraction) is
   narrower than their distance: the sodium doublet only through the two densest flints, N-SF11 (≤ 0.1–0.15 mm) and
   N-SF66 (≤ 0.3–0.4 mm) — the first width at D2 : D1 = 2 : 1, the second at 1 : 1 (a self-absorbed lamp; the
   world's tests compute both); the mercury pair through N-BK7 only at 0.1 mm (a dip of 8.9 %). [error in earlier: without the diffraction and with the doublet at 1 : 1
   the cells of the narrowest slits were set by the 0.05 mm bins alone.]
6. **Colours through filters** (part 3): a red paper through the green filter is dark (1.17 % in the lamp's light,
   1.19 % in sunlight) and nearly as dark through the blue one (0.03 %, 0.06 %), bright through the red and the yellow
   filters; the blue filter passes 0.66 % of the lamp's light and 1.61 % of sunlight (the lamp has little blue); the
   colours of the white paper in the two lights differ (x 0.448 / 0.330), so the same paper and filter look different
   under the lamp and in the sun.

## 3. The model and what the run computes

* **The prism bench** (`engine/prism_bench.py`). The table's plane is the y–z plane, the light runs along +z. The slit
  (0.05–5 mm wide, Lab work 0.1–2 mm; 10 mm high) is lit by a 2856 K black body behind a condenser (its luminance in white light set to
  10⁶ cd/m²: a setting that scales the lux, not the colours); an iris of radius 6 mm stands just before a biconvex
  N-BK7 lens (radii 517 mm, 4 mm thick, 40 mm across: f = 500 mm at the d line, a bench's stated lens); the slit
  stands where the lens images it on the screen for the d line at the minimum deviation (a secant search: 942–950 mm
  before the lens, from fused silica to N-SF66). [error in earlier: «≈ 1004–1008 mm».] The prism (A = 60°, faces 50 mm, 50 mm high; the engine's `rays.prism`, its base and ends ground
  and blackened) turns about the centroid of its section; at the d line's minimum the beam meets the first face's
  middle. Two prisms: the second inverted, its faces parallel to the first's, its first face's middle on the d ray
  after 2 mm of air (the two nearly in contact). [error in earlier: the second prism stood with its far face 100 mm
  along the d ray, 63 mm of air between the faces, which displaced the colours by 4.8 mm instead of recombining
  them.] The screen (600 × 100 mm) is fixed: normal to the d line's ray at the minimum, 1000 mm from the point where
  that ray leaves the prism; its scale u is zero there and grows toward the larger deviation.
* **Per wavelength** rays leave the slit's width at its middle height (points at most 0.4 of a 0.05 mm bin apart on
  the screen) toward 96 (white light) or 160 (lines) points of the iris (a sunflower lattice) and are traced through
  the posed surfaces by `core.optics.rays.trace_scene` with Fresnel's split down to 10⁻⁴ of a ray's power. Every hit on
  the screen is binned across u (cloud in cell, 0.05 mm) with its power times its étendue element: the line image's
  profile at the slit image's middle (a long slit: every hit counted whatever its height; the vertical magnification of
  the d ray from the slit's end, 1.13–1.14). Light split off by a partial reflection (the faces' ghosts, about 0.1 %)
  lands elsewhere and is counted in the light on the screen.
* **The iris's diffraction**: each wavelength's ray profile is convolved with the line-spread function of a round
  aperture, the engine's Airy pattern (`core.optics.pupil_psf.airy_pattern`) integrated along the slit, at the beam's
  own image-space aperture across the table (from the traced rays through the iris's edges: 0.0056–0.0057 at the
  minimum, so the blur is 0.051–0.052 mm wide at half its height at 578 nm) and stretched by the screen's tilt to the
  light; the line-spread function's Fourier transform is the 1-D MTF of a round pupil (the tests, within 0.005). It is
  an approximation where the rays' own blur and the diffraction are comparable (a convolution of the two); everything
  else is ray optics.
* **White light** is traced every 10 nm from 380 to 780 nm (N-SF66's data begin at 390 nm) and refined: every interval
  between two traced wavelengths that reach the screen is traced at its middle and compared with the interpolation
  (the place within half a bin, 0.025 mm, or 1/20 of the line image's rms width where it is wider; the power within
  2 %); where they differ it is halved again, down to 0.3125 nm, and every traced middle becomes a node; an interval
  with a total-reflection edge inside is bisected to 0.3125 nm (the light between its last dark and first lit
  wavelength is not drawn). Between the nodes the line image's place (a monotone cubic of the centroids) and its shape
  (the neighbouring profiles about their centroids, blended) are interpolated on a grid of wavelengths whose step moves
  the image by at most a quarter of a bin. [error in earlier: on the 10 nm grid alone the place was off by up to
  3.2 mm within 15–30 nm of a total-reflection edge.] The mercury and sodium lamps emit only their lines (NIST's
  Handbook's wavelengths in air, `core.data_optics`); their powers: a strong line 1, a medium line 0.2, an assumption
  within the engine's classes (this project's coarse reading of NIST's intensities), except the sodium doublet,
  D2 : D1 = 2 : 1 — an optically thin lamp radiates in the ratio of g·A of the upper levels, 4 · 0.616 : 2 · 0.614
  (10⁸ s⁻¹, NIST's Handbook), as the Handbook's printed intensities (1000 : 500) also give.
* **The colour** of each bin is XYZ by the CIE 1931 functions (`tools.colour`, the Wyman–Sloan–Shirley fit) in lux,
  then linear sRGB; pure spectral colours lie outside sRGB and are brought to its edge.
* **The deviation** of a wavelength is its chief ray's (the slit's centre to the iris's centre, the forward path)
  angle between +z and its last direction; «totally reflected inside the prism» when that path ends in the glass or
  on a ground face, «misses the screen» when it leaves but passes the screen.
* **Colours** (`engine/colour_bench.py`): S(λ) ρ(λ) τ(λ) on 400–700 nm every 1 nm: the lamp's or the Sun's (5772 K)
  black body, the ColorChecker patch's reflectance (Liu et al., CC BY 4.0), SCHOTT's τ = P_d τᵢ at 2 mm (Bouguer–
  Lambert from the sheets' reference thickness); Y relative to the white paper without a filter in the same light.
* **The rainbow** (`engine/rainbow_bench.py`): the drop a whole water sphere (IAPWS R9-97 at 20 °C), the flask a water
  sphere of radius 40 mm in a glass shell of 1.5 mm (BOROFLOAT 33's printed indices, or raised by 0.0021 to the band's
  upper end n_d 1.4735); 6000 impact parameters per wavelength (400–700 nm by 10 nm; the sodium lamp's two lines),
  each weighted by its ring's area, traced with Fresnel's split down to 10⁻⁵; each ray leaving is binned by its angle
  from the antisolar point (0.05°) and by its reflections inside; the sky's radiance is the power over the bin's solid
  angle; sunlight convolved with the Sun's disc (radius 0.266°, uniform). The bows' angles are the extreme angles of
  the rays of one (two) reflections.

## 4. How we know this is right («How we know this is right»)

* the d line's deviation at its minimum against δ = 2 asin(n sin A/2) − A: within 5.6·10⁻¹⁶ relative (every prism point);
* the light's ledger of every traced wavelength: launched = on the screen + escaped + absorbed + below the floor,
  within 10⁻¹² (at most 1.1·10⁻¹⁵ over the built points);
* the white light's interpolation (every built point, every position): every refined interval's middle traced
  directly; the light left in intervals still outside the tolerance at 0.3125 nm (next to a total-reflection edge),
  of the image's at that position: below 1 % (0.10 % at most over the build); at other wavelengths between the nodes
  the place is within twice the tolerance (the tests, next to three total-reflection edges and away from them);
* the slit image's vertical magnification (information);
* the filters' colours against SCHOTT's printed chromaticity under illuminant A at 2 mm: within 0.005 (red x 0.6862
  against 0.690, green 0.3068 against 0.306, blue 0.1506 against 0.151, yellow 0.5057 against 0.507);
* the drop's primary bow at 400, 550, 700 nm and the secondary at 550 nm against Descartes' closed form
  (`theories.approx.rainbow`): within 3.3·10⁻⁸ relative; the flask with a wall of 0.1 µm gives the drop's bow (6.6·10⁻⁶);
  the wall's sensitivity (1 and 2 mm) and air's own index (information).

The tests add (`tests/test_s37_dispersion.py`): the design's spreads at the d line's minimum to their printed digits
(h–r 1.218°, 1.537°, 3.873°, 10.249°; F–C 0.567°, 0.710°, 1.676°, 4.001°, 11.639°; N-SF66's h line totally reflected),
N-SF66's h and g lines over the whole turn, the slit's focus (two rays meet on the screen within 10⁻⁶ mm), the white
light's refinement against direct traces next to three total-reflection edges and away from them, the iris's
line-spread function against the 1-D MTF of a round pupil, a line's power and the white light's ghosts kept by the
binning (10⁻¹², 10⁻⁹), the luminous share's weighting, the sodium doublet's band, the Watch's numbers against its runs
(the lag from the arrival map; the two prisms' white image), the rainbow's design values (40.567°, 41.834°, 42.440°;
secondary 51.331°; Alexander's band 9.497°; the flask's 42.946° and 46.131°) and every number of the colours' and
the flask's paragraphs.

## 5. What stays an idealisation (stated in the drawer)

| # | what | status |
|---|---|---|
| 1 | the lamp a 2856 K black body behind a condenser, the slit's luminance a setting (10⁶ cd/m²); the line lamps' lines only, one wavelength each, their powers by NIST's classes (a strong line 1, a medium line 0.2: an assumption); the sodium doublet D2 : D1 = 2 : 1 (optically thin; a self-absorbed lamp lowers it toward 1 : 1: the band, §2 way 5); the mercury yellow pair drawn equal (both «medium»; the Handbook prints 50 : 60, a lamp's own ratio differs) | stated |
| 2 | the bench's lens (N-BK7, f = 500 mm, 40 mm), the iris (12 mm), the prism's size (faces 50 mm) and the screen (600 × 100 mm, 1 m) are this bench's, not a maker's parts | stated |
| 3 | the slit image's profile at its middle height (every hit counted whatever its height: a long slit; the image's curvature along its height not computed); the vertical magnification from the d ray | stated |
| 4 | white light between the traced wavelengths interpolated (refined against direct traces, §3, §4); N-SF66 from 390 nm; the light within 0.3125 nm of a total-reflection edge not drawn | checked |
| 5 | ground faces absorb (no scattering); the glasses' indices relative to air, air n = 1 (for fused silica the dataset's air or vacuum convention is not checked: at most about 3·10⁻⁴ in n, 0.03° in δ_min); the ghosts drawn only within the spectrum's window | stated |
| 6 | colours by the CIE 1931 functions (the Wyman–Sloan–Shirley fit, up to 0.022 absolute), outside sRGB brought to its edge; the eye without chromatic adaptation. The fit moves the colours' brightness table by up to 0.09 percentage points (against the CIE's tabulated functions, review AB4-S37: e.g. the blue filter's 0.65 / 0.66 % against 0.67 / 0.68 %) and the filters' chromaticity by up to 0.004, which uses up the check's 0.005 | stated, measured |
| 10 | ray optics but for the iris's diffraction (a round pupil's line-spread function convolved with the rays' profile, §3); where the prism's face cuts the beam (near grazing incidence) its edge only stops rays (its diffraction not counted); the slit is lit incoherently by the condenser, so its own diffraction does not enter the image; the light meter reads 0.05 mm bins | stated |
| 7 | the colour chart's data end at 400 and 700 nm (the rest adds 0.09 % to the white paper's brightness in the lamp's light, 0.04 % in sunlight); sunlight a 5772 K black body (no atmosphere); the filters 2 mm thick at normal incidence | stated, measured |
| 8 | the rainbow in ray optics (no supernumerary bows, no glory); water relative to air of n = 1 (air's own index moves the bow by +0.054°); water's absorption not counted; the Sun a uniform disc of 0.266°; the lamps points | stated, measured |
| 9 | the flask: a water sphere of 40 mm radius, a wall of 1.5 mm (a stated size: 1 and 2 mm move its bow by −0.383° and +0.396°), n_d 1.4714–1.4735 (DURAN's dispersion taken as BOROFLOAT 33's) | stated, measured |

## 6. Sizes and cost

Measured on the private build of 2026-12-23 (gzip, decimal; four CPUs of a shared host, `--jobs 4`, 17–20 min of wall):

| part | points / frames | size | largest point | CPU |
|---|---|---|---|---|
| Watch `newton` | 600 frames | 21 kB | — | 11 s |
| Watch `recombine` | 600 frames | 17 kB | — | 66–79 s |
| Explore «Prism» | 10 × 62 positions | 529 kB | 66.6 kB | 2452–2553 s |
| Explore «Colours and filters» | 40 | 268 kB | 7.7 kB | 0.1 s |
| Explore «Rainbow» | 9 | 317 kB | 42.3 kB | 109–143 s |
| Lab work part 1 (`lab.minimum`) | 4 × 28–56 positions | 262 kB | 69.7 kB | 280–308 s |
| Lab work part 2 (`lab.slit`) | 8 × 10 positions | 65 kB | 9.5 kB | 117–143 s |
| **the world** | | **1.48 MB** (target 12 MB) | | **3172 s ≈ 0.88 CPU h** |

Within every target (a point 150 kB, an atlas 6 MB, a world 12 MB). The prism's white light dominates the cost: 62
table angles × 41 traced wavelengths per glass and their refinement (about 900–2600 direct traces more per point), a
diffraction kernel per traced wavelength (the design's estimate for S37 was 0.08 CPU h and 1.81 MB; the build of
2026-12-22, before the refinement and the diffraction, 0.54 CPU h).

## 7. Tests

* `tests/test_s37_dispersion.py`: fast — the registry, the bench as a bench, the prism against closed forms and the
  design, the interpolation, the ledger, the lines, the rainbow and the filters, one point of three atlases with its
  checks, the Watch captions' numbers; with `LFVIZ_S37_ATLAS=<recordings>` the built files' keys, every built point's
  checks and the ways of §2 with the numbers printed here.
* `tests/s37_screens.mjs`: the view in a browser at 1280×800 and 390×844, EN and RU (the bench, the prism, the
  screen's image and its enlarged strip inside the canvas and clear of each other at four positions; the screen's
  window fixed while the spectrum moves on it; the colours' patches and spectra; the
  sky and the strip; the Watch captions clear of the drawing; Lab work on a phone).

## 8. Sources

* the engine's data (`../../lfphys/sources/optics_data_2026-12-21.md`): SCHOTT's glasses (TIE-29 and the data sheets),
  Malitson's fused silica, BOROFLOAT 33 and DURAN, SCHOTT's filter glasses, the ColorChecker (Liu et al., Zenodo
  10.5281/zenodo.5730472, CC BY 4.0), NIST's lamp lines; IAPWS R9-97 and SR6-08 (water); the IAU's nominal solar radius
  and temperature;
* the CIE 1931 functions by Wyman, Sloan and Shirley (JCGT 2(2), 2013); Descartes' and Airy's rainbow
  (`theories.approx.rainbow`).
