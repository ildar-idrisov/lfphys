# s36 — Lenses: the image on a screen and in the eye

**English** | [Русский](README.ru.md)

A school demonstration (grade 9: «Линза. Ход лучей в линзе», labs «Получение изображений с помощью собирающей линзы»
and «Определение фокусного расстояния и оптической силы собирающей линзы»; grade 11: «Формула тонкой линзы.
Увеличение…»; AP Physics 2, unit 13). The bench, left to right as the owner drew it: a backlit picture, the light
leaving it in straight lines, an iris, one to three lenses whose every surface is convex, flat or concave with its own
radius, of a real glass, and a screen anywhere along the bench. Below the bench, **the strip**: what a screen shows at
every computed position, chosen by the slider. The picture grows, shrinks, blurs, dims, turns over and splits into
colours exactly as the run computes it: by exact rays through the real thick lenses, Snell's law at every surface, the
glass's own index at every wavelength, the losses by reflection and absorption on every ray. The thin-lens formula and
the paraxial image are shown beside it as the school's law, never in its place. There are no law parameters: the
glasses are real materials, not modifications of physics.

The world (design `../../lfphys/sources/explore_EX3_lenses_2026-11-29_design.md`, steps W-S36a and W-S36b): Watch «A
flash through the lens», Explore «Lens and screen» and «The eye», Lab work «Lenses» in four parts; every screen has
a 2-D view (the default) and a 3-D view of the same computation (the top bar's «2D | 3D»).

## 1. The screens

### Watch «A flash through the lens» (recording `flash`, 30 s, 20 fps)

The backlight flashes for 10 ps. Every drawn ray's light travels at the group velocity c/n_g of each medium; the view
draws each ray up to the group path c·t it has reached, with its front as a dot, and every screen of the strip lights
up pixel by pixel as the run says the light arrives there (the earliest group path of the light reaching each pixel,
from the trace). The world's time is in nanoseconds; the playback slows down while the light crosses the lens. The
captions:

1. «The picture flashes for 10 ps: light leaves every point in every direction.»
2. «In the glass the light is slower: the middle of the lens, the thickest part, holds it back most, by 14.6 ps for
   green light. Slow motion: watch the front.» — the run's delay of the axial ray at 550 nm (8 mm of N-BK7,
   n_g = 1.546197): 14.58 ps; 15.12 ps at 450 nm and 14.28 ps at 650 nm, blue light being the slowest.
3. «Behind the lens the light from each point of the picture converges to one point: the image, upside down and
   reversed.»
4. «Beyond the image the light spreads again: a screen there shows a blur.»

Each caption comes no later than what it describes (`tests/test_s36_screens.py`).

### Explore «Lens and screen» (an axis screen: the slider is the screen's position)

| control | values |
|---|---|
| Lens | biconvex N-BK7, R ±100 mm (t 8 mm, D 50 mm); plano-convex N-BK7, curved side to the picture (R 51.68 mm, t 6 mm, D 40 mm); the same, flat side to the picture; biconvex N-SF11, R ±100 mm; biconcave N-BK7, R ±100 mm (t 3 mm, D 40 mm); the biconvex and the biconcave 40 mm behind it |
| Picture from the lens | 60 (inside the focal length: no real image), 150, 200, 300, 500, 1000 mm |
| Iris radius | 5, 10, 25 mm (25 mm opens the lens fully) |

108 points. The time bar is the screen's position on the bench («Screen 145 mm»), measured from the middle of the
(first) lens: every whole millimetre within 6 mm of the smallest blur, the paraxial image and its two neighbours, wider
steps beyond and towards the lens, and up to nine positions between the picture and the iris (there the screen sees
the whole picture, no lens). Nothing between the computed positions is shown. The view: the bench from the side (the
picture, the computed meridional rays from the F's top bar and from the centre at 470, 560 and 650 nm, the iris, the
lenses in their true section, the school's images as ghost marks, the focal points and principal planes, the screen),
the screen's image large in its fixed 60 × 60 mm window, and the strip below (a tap on a thumbnail shows it).
Readouts:

| readout | what it is |
|---|---|
| Screen from the lens, mm | the position shown |
| Light on the screen, mlm | the light in the 60 mm window (luminous flux, from the picture's white of 1000 cd/m²) |
| Light on the screen's central 5 mm, mlm | the light on the central disc of 5 mm (a photometer's aperture): every pixel counted with its exact area inside the disc (until 2026-12-06 the pixels whose centres lay in it, with their whole area: +1.0 % behind the lens, +3.5 % and +7.4 % on the screens before it for a uniform light [error in earlier]) |
| Height of the «F» on the screen, mm | behind the lens the distance between the traced centres of the light of the F's two ends; before the lens the picture's own 24 mm (there the light of every point spreads symmetrically about it: no image), said in «How we know this is right» |
| Blur of the picture's centre (RMS), mm | the RMS radius of the white light of the picture's centre at this position |
| Sharpest image, mm (paraxial …) | where that blur is smallest (the run's scan, 0.02 mm), beside the paraxial image |
| Magnification (paraxial …) | the F's image height over its 24 mm at the sharpest image, from the traced centroids, beside the paraxial m |
| Focal length, mm (thin-lens formula …) | the paraxial focal length of the real lenses, beside the lensmaker's thin-lens value |

The brightness: one exposure for every screen behind the lenses and one for the screens before them (the picture's
light there is hundreds of times stronger; the factor is written on the image, «brightness ×…»), each so that the
99.5th percentile of its pixels is white: the dimming along the strip is seen. «How we know this is right» lists the
checks below, the approximations, the engine's modules and the glass data.

### Explore «The eye»

A model eye (the Arizona eye, Schwiegerling 2004) on the bench's axis, looking left. Controls: what the eye looks at
(the picture directly at 250 mm; through the biconvex lens as a magnifier, the picture at 80 or 90 mm, the eye 20 mm
behind the lens; the real image in the air, the picture at 300 mm and the eye 400 mm behind the lens; the screen at
the image, a translucent screen seen from behind at 250 mm), the pupil (2, 4, 6 mm) and the light (white or the green
filter): 30 points. The slider is the eye's accommodation (an axis screen): 0 … 10 D by 1 D and the sharpest value the
run finds among them (its readout «The sharpest accommodation»); the strip shows the retinal image at each. The view:
the eye in section with the computed rays to the retina; «On the retina» (the retinal image, inverted as it lies, its
width in mm) and «What the eye takes in» (the same in the visual field, upright, its width in degrees). Readouts: the
accommodation used, the angle the «F» fills, its size on the retina, the retinal blur (RMS, µm and arcmin). Through
the magnifier at 80 mm the eye accommodates 2.10 D (at 555 nm, the sharpest; the paraxial value at the d line is 2.41
D) and the «F» covers 4.70 mm of retina (1.55 mm at 250 mm without a lens: ×3.0); the real image in the air needs
3.94 D and is upright on the retina — seen upside down. Optics of the eye only: the brain's processing is not modelled.

### The 3-D view

The same computation in the shared 3-D environment: the lenses as translucent solids, the iris, the picture and the
screen with its computed image at the slider's position, the computed meridional rays; for the eye its surfaces and
rays. Every element is a layer that can be switched off.

### Lab work «Lenses» (a bench: nothing hidden, nothing judged)

The instruments: the bench scale (the picture's and the screen's distance from the lens holder's mark, the lens's
middle; 1 mm, ±0.5 mm), the ruler on the screen (the «F»'s height, 1 mm, ±0.5 mm), the «F»'s height on the picture
(24.0 mm, printed), and for part 4 the eye's extra length, the spectacle lens's power (marked) and the retinal blur
(0.1 µm).

| part | bench | the ways and their computed outcomes |
|---|---|---|
| 1 «The image with a converging lens» (Explore's atlas) | the picture at 60–1000 mm | at 60 mm no screen shows an image: the blur is at least 7.6 mm, narrowest right behind the lens (the paraxial image is virtual, 144.7 mm before the lens); from 150 mm a real, inverted image, larger only at 150 mm (45 mm high) |
| 2a «The focal length from a far picture» (its own atlas) | the picture at 1, 3, 5 m; the iris 10 or 25 mm; white or green; the screen every 0.5 mm near the image | f = d′ is 9.9, 3.9, 1.9 mm long at 1, 3, 5 m (wrong: the picture is not far); f by the lens formula is within 1 mm of the focal length 98.09 mm (right); with the iris open the sharpest image lies 7–8 mm before the paraxial one and the formula gives 92–93 mm (spherical aberration: wrong); the green filter gives a smaller blur than white light |
| 2b «The lens formula» (Explore's atlas) | the picture at 150–1000 mm, the iris 10 mm | the line of 1/d′ against 1/d gives f within 2 % of 98.09 mm and the slope −0.99 |
| 3 «The magnification» (Explore's atlas) | the same | Γ = h′/h against d′/d: a line through the origin of slope 1.00 (right); against d/d′ a hyperbola (wrong) |
| 4 «The eye and glasses» (its own atlas) | an eye longer by 0–1.5 mm, the picture at 5 m, spectacle lenses −4 … 0 D, the pupil 3 or 5 mm, the accommodation 0 or free | relaxed, the sharpest lenses are 0, −1, −3, −4 D (the computed correcting lenses 0.03, −1.34, −2.71, −4.06 D): about −2.8 D per mm of length; with the accommodation free a stronger lens is as sharp (the eye accommodates: the optometrist takes the weakest); with the 5 mm pupil a lens one step off blurs more |

The laws are data: the world's computed values (the rear focal point 99.41 mm from the middle, 1/f, the slopes −1 and
1, each eye's correcting lens) are listed under «Computed for this bench», never beside the student's fit. The task
sheet (EN/RU) names the bench, the instruments and one procedure; the teacher's variants: a plano-convex lens both ways
round, a dense flint lens, a converging and a diverging lens, grade 9 without the formula.

## 2. The model and what the run computes

* **The picture**: a transparency of 40 × 40 mm on 128² pixels (a white «F» whose stem runs from y = −12 to +12 mm at
  x = −8 mm, a red, a green and a blue square, gratings of 1, 2 and 4 mm periods). Each pixel's spectral radiance is a
  sum of three smooth filter curves (Gaussians: red 615 ± 40 nm, green 535 ± 35 nm, blue 455 ± 30 nm) times the lamp's
  spectrum, a black body at 2856 K (CIE illuminant A's temperature); the white parts pass all three. The picture is
  Lambertian (a diffuser behind it), and the lightbox is set so that its white has a luminance of 1000 cd/m², so every
  irradiance is absolute (lux; the light in lumens).
* **The lenses**: a real glass of the engine's catalogue, each with its own dispersion and absorption
  (`core.optics.materials.lens_glasses`, the owner's decision of 2026-12-04): fused silica (Malitson's formula; its
  absorption is not in the data, said in the drawer) and thirteen SCHOTT glasses in the order of n_d — N-FK51A, N-BK7
  (n_d 1.51680, V_d 64.17), N-BAK4, N-F2 (1.62005, 36.43), N-SK16, N-BAF10, N-LAK9, N-SF10, N-SF11 (1.78472, 25.68),
  N-LASF44, N-LASF9, N-LASF31A, N-SF66 (the dense flints visibly yellowish in the blue: their absorption, computed) —,
  or the **model glass**: an idealisation, not a real material, of a chosen n_d (1.40–2.00) and Abbe number V_d
  (20–90), its index at every wavelength by Buchdahl's dispersion formula through these two numbers (a normal glass,
  no absorption; `core.optics.rays.ModelGlass`); a lens of it is listed among the approximations in «How we know this
  is right». The Explore screen's lenses are all of real glass (N-BK7 and N-SF11); the catalogue and the model glass
  are the live mode's. A surface's radius takes its sign from its shape (a convex side to the picture bulges to the
  left). The engine refuses a lens whose edge is thinner than 0.5 mm, a radius not above half the clear diameter,
  lenses that overlap and a model glass outside its range.
* **The iris** stands 0.5 mm before the first lens (before its rim when its front is concave).
* **Behind the lenses** (`core.optics.imaging.image_planes`): rays leave every lit pixel of the picture over its area
  towards the iris, 1152 per pixel and wavelength in two independent jittered halves, at nine wavelengths (440 … 680 nm
  by 30 nm); `core.optics.rays` traces them exactly through every surface (Snell's law in 3-D, the clear apertures, the
  Fresnel transmittance of each ray at its own angles, the glass's absorption along its path); behind the last surface
  they are straight, so one trace gives every screen. Each ray carries the picture's radiance times its étendue, so the
  brightness, the cos⁴ fall-off and the vignetting happen rather than being added. The light of the two-reflection
  ghosts is added from a second trace (32 rays per pixel). The rays land on a 384² grid of the 60 mm window, which is
  summed into each screen's own pixels: 128² where the blur of the picture's centre is below 0.5 mm, 96² below
  1.5 mm, 64² beyond, coarser (48², 32², 24², 16²) while the image's sampling error would exceed 3 %.
* **Before the lenses** (`imaging.free_space_planes`): a screen there sees the whole half-space of the picture; its
  irradiance is the picture convolved with the exact view factor of each pixel (Lambert's law), exact for the
  pixelated picture.
* **The colours**: XYZ by the CIE 1931 functions (`tools.colour`) times 683 lm/W, then linear sRGB in lux, colours
  outside sRGB's gamut brought to its edge; sRGB's curve is applied only for display.
* **The school's laws** (`theories.approx.ray_optics`): the paraxial matrices of the real lenses (the focal length,
  the focal points and principal planes, the paraxial image and magnification at the d line) and the thin-lens formula
  (each lens's lensmaker f at its middle, 1/d + 1/d′ = 1/f). For the default bench (biconvex N-BK7, the picture at
  300 mm, the iris at 10 mm): f 98.086 mm paraxial, 96.749 mm by the thin-lens formula; the paraxial image at
  147.38 mm, the thin-lens image at 142.80 mm, the smallest blur of white light at 145.24 mm.
* **The flash** (mode `flash`): the same trace with the arrival of the light (the earliest group path Σ n_g L at
  every pixel of every screen, `image_planes(arrival=True)`; before the lens the distance from the nearest lit pixel),
  and the drawn rays' group paths at their vertices (their sums checked against the engine's).
* **Live mode** (a server): any lens set-up of the schema (up to three lenses, each surface convex, flat or concave
  with any radius, any thickness, diameter and glass, any distances), «Rays» 1152 or a quicker preview of 288 per pixel
  and wavelength. A live run played in time moves the screen along the computed positions.

## 3. Checks («How we know this is right»)

| check | value against |
|---|---|
| image of near-axis real rays | two exact rays at 10⁻³ of the iris's radius against the paraxial matrices (tolerance 10⁻⁵ of the image distance; the difference is their aberration, about 10⁻⁷) |
| focal length: matrices and Gullstrand's formula (one lens) | 10⁻¹² |
| light along the axis through the lenses | the traced weight against Π(1 − ((n − 1)/(n + 1))²)² τᵢ at 560 nm, 10⁻¹² |
| Airy radius over the screen's pixel | below a quarter of the finest pixel shown (the geometric image holds); with a real image only |
| sampling error of the image (every screen behind the lenses) | the two halves' relative rms difference on the lit pixels ≤ 3 % |
| image: thin-lens formula and paraxial; smallest blur and the paraxial image; ghost light | for information (≈): the school's law beside the computed |
| delay of the axial ray by the glass (flash) | Σ(n_g − 1)t/c, 10⁻⁹ |
| group paths of the drawn rays (flash) | the engine's trace, 10⁻⁹ mm |
| accommodation: the sharpest and the paraxial (the eye) | for information (≈): the A used against the paraxial one at 555 nm |
| the light of a point (the eye) | 2 %: the power of the picture centre's point image on the retina, the wave PSF's (a pupil grid of 384²) against the quadrature of the point's cone with every ray's Fresnel and bulk weight (which sets the image's power); where no wavelength has a wave image, the exact rays' spot against the same quadrature |
| wave images of a point (the eye) | for information: of the wavelengths, those whose point image is the wave PSF (the others' defocus is beyond the pupil grid: the exact rays' spot) |

## 4. Approximations and limits

* The picture is a definition of the bench: smooth filter curves, a black-body lamp, a Lambertian diffuser, the white
  at 1000 cd/m² (no measured lightbox).
* The model glass (live mode only): a normal glass of the chosen n_d and V_d, within 4·10⁻⁵ (like N-BK7) … 4·10⁻³ (like
  N-SF66, whose partial dispersion is anomalous) of a real glass of the same two numbers over 400–700 nm (the engine's
  measurement), no absorption.
* Nine wavelengths (the colour of nine samples against 31: ΔE76 ≤ 0.86, measured in the engine's tests; the white's
  luminance from nine samples within 2 % of the integral, `tests/test_s36_bench.py`).
* The Fresnel losses for unpolarised light as the mean of the s and p products along each ray: exact in the plane of
  the axis, within 4.5·10⁻⁵ for skew rays (measured by the engine).
* Uncoated lenses; ghosts of two reflections traced, of more (below 3·10⁻⁶ of the light) not; the ghost's light, about
  1.8·10⁻³ of the image's, is far below one level of the 6-bit images: it is counted in the light, not seen.
* The mounts are opaque; the glasses' indices are relative to air (SCHOTT's convention) and the bench's air has n = 1;
  the polish's micro-roughness (about 1.4·10⁻⁴ of the light per surface for σ = 2 nm), bulk scattering and dust are
  not modelled.
* Geometric optics on the bench: the Airy radius is checked against the pixel on every point; in the eye, where
  diffraction decides, the retinal image is the wave PSF's.
* The eye: a population-mean model (the Arizona eye; the Navarro eye in the live mode), without a gradient-index lens,
  the Stiles–Crawford effect or neural processing; the retinal image uses the PSF of the picture's centre for all its
  points (isoplanatic over a few degrees); the visual field is shown at the image's resolution, coarser than the cone
  mosaic; axial myopia (part 4) is the vitreous lengthened, a stated model.
* The retinal image is absolute (lux): the light of a point that blurs beyond the image's window leaves it, and the
  light of the picture's points outside the window that blurs into it is counted. Corrected on 2026-12-06 (review
  EX3-optics F2) [error in earlier]: the light outside the window had been put back into it, up to 3.3 times too bright
  in Lab work's part 4 (an eye 1 mm too long at a 5 mm pupil: ×2.0); the wave image of a point through a front lens
  (the magnifier, a spectacle lens) had been built on a pupil that was mostly empty nodes, its halo holding 86–88 % of
  the light beyond 20 µm of the point (now 2–4 %, as without a front lens); the exact rays' spot of a strongly
  defocused point had been a histogram of the rays of one grid that reached the retina, 60 through a −4 D spectacle
  lens at a 5 mm pupil and 288–1114 without one (now at least 8000, launched over the light that passes, not over the
  whole front lens: about 0.1 s a kernel, the cost of the earlier build).
* The spectacle lens (part 4: −4 … 0 D; the live mode: −10 … +10 D) is a plano N-BK7 lens 12 mm before the cornea:
  plano-concave and 2 mm thick for a minus power, plano-convex for a plus power, 2 mm thick at the centre or thicker so
  that its edge stays 1 mm (a rule of the model, not a lens maker's; +10 D: 5.03 mm). The Arizona eye with a pupil above
  7 mm cannot be built for the strongest accommodations (its iris would reach beyond the lens's anterior surface: from
  9.6 D at 7.5 mm, 9.2 D at 8 mm): «auto» searches within that range and says so in «How we know this is right», and
  the frames 0 … 10 D are refused for such a pupil.
* The green filter is a smooth Gaussian band of 30 nm around 535 nm (no measured filter curve).
* The screen is a perfect Lambertian diffuser viewed head-on: what it shows is its irradiance.
* In the flash a pixel shows its whole light from the moment its earliest light arrives (the light of one pixel
  arrives within the flash's 10 ps and its rays' small differences of path).

## 5. Sizes and cost (measured 2026-12-05, Docker, CPU, six cores, the host shared)

| item | size (gzip) | cost (CPU) |
|---|---|---|
| recording `flash` (600 frames) | 0.19 MB (0.32 kB per frame) | 171 s |
| atlas «Lens and screen» (108 points) | 4.53 MB, the largest point 140 kB | 32 110 s (297 s a point; about 92 s alone) |
| atlas «The eye» (30 points × 12 accommodations) | 1.60 MB, the largest point 127 kB | 2 080 s |
| Lab part 2a `lab.far` (12 points) | 0.16 MB | 3 680 s |
| Lab part 4 `lab.glasses` (16 points × 5 lenses) | 0.80 MB, the largest point 79 kB | 350 s |
| the world | 7.28 MB of the 12 MB target | about 1 h 13 min of wall time in three processes on 12 cores (2026-12-06, after the reviews) |

A point of the strip holds 11–48 screens; a live run of one set-up takes 20–70 s on four threads (with «Rays» at
288, about a quarter of that) and 1–2 GB of memory (the threads are fitted to the worker's memory: the results do not
depend on their number); an eye point 10–30 s.

## 6. Curriculum

* ФРП ООО 2025, grade 9: «Линза. Ход лучей в линзе. Оптическая система фотоаппарата, микроскопа и телескопа. Глаз как
  оптическая система. Близорукость и дальнозоркость»; demonstrations «Ход лучей в собирающей линзе», «… в
  рассеивающей линзе», «Получение изображений с помощью линз».
* ФРП СОО 2025, grade 11: «Формула тонкой линзы. Увеличение…»; lab «Исследование свойств изображений в линзах».
* AP Physics 2, unit 13 (geometric optics).

## 7. Files

| file | content |
|---|---|
| `viz.py` | the schema, the presets, the world (`Simulation`: modes strip and flash), the screens and the recording |
| `engine/bench.py` | the bench over the engine: the picture, the lenses, the iris, the screens' positions, the traces, the colours |
| `web/view.js` | the 2-D view: the bench, the image, the strip; the flash |
| `locales/ru.json` | the Russian texts |
| `tests/test_s36_bench.py` | the bench against independent computations |
| `tests/test_s36_screens.py` | the screens: every grid point, the strip, the Watch's captions |
| `eye_world.py` | the eye's world (mode «eye»): the scenes, the retinal images, Lab work's part 4 along the spectacle lenses |
| `engine/eye_bench.py` | the eye on the bench over the engine's model eyes: the scenes, the chief rays' map, the wave PSF, the retinal image |
| `lab.py` | Lab work's computed values (the laws' references) |
| `tests/test_s36_lab.py` | every way of the four parts against the built atlases |

## 8. Sources

* The design and its computations: `../../lfphys/sources/explore_EX3_lenses_2026-11-29_design.md` and its folder
  `explore_EX3_lenses_2026-11-29/`; the engine's modules `core.optics.rays`, `core.optics.imaging`,
  `theories.approx.ray_optics` with their tests.
* The glasses: SCHOTT's data sheets of N-BK7, N-F2 and N-SF11 and Malitson's formula for fused silica
  (`../../lfphys/sources/materials_2026-11-18.md`).
* The colour-matching functions: CIE 1931 (the analytic fit of Wyman, Sloan and Shirley 2013 in `tools.colour`).
