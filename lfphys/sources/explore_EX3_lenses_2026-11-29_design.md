# EX3, part «Lenses»: the school world S36 «Lenses, the image and the eye» — design (2026-11-29)

This document designs the lenses part of batch **EX3**: the first paragraph of the owner's request of 2026-11-29
(`AGENTS.md` §1, «Lenses at school, and electricity for every audience»). The electricity part is designed separately
(`explore_EX3_electricity_2026-11-29_design.md`); the two share nothing but the framework and the batch. It follows the
EX2 and EX2b designs (`explore_EX2_2026-11-18_design.md`, `explore_EX2b_2026-11-27_design.md`, below «EX2», «EX2b») and
`visualizations/RULES.md` §10 as the code keeps it; what is not said here is as there. This is the design only: it
changes no code.

The owner's request (verbatim, `AGENTS.md` §1):

> предлагаю добавить в школьную програму в оптику работу с линзами. должно быть так слева на право: 2d картинка, свет от
> нее идет прямо, потом линза (можно задавать ее параметры: выпуклая/прямая/вогнутая для каждой стороны с разным
> радиусом кривизны, тип материала и показатель преломления линз), свет преломляется по правилам, проходит точку фокусе
> и картинка переворачивается. снизу должна быть полоска изменения картинки в том состоянии, в котором она сейчас
> находится, картинку можно смотреть на каждом этапе меняя положение ползунка. можно добавить еще линзы. все должно быть
> точно рассчитано, картинка должна меняться в размерах и с фокусировкой (изменение размытия, яркость, рассеяние и
> прочее), должен быть 2D и 3D режим, можно как отдельные опыты. можно поставить глаз справа поставить глаз и видеть
> картинку в том виде как она видна в зависимости от расстояний, фокусировки, параметров и состава линз.

The owner's standard (`AGENTS.md` §1, 2026-11-18): «мы делаем достоверные и точные симуляции. это суть движка и всего
проекта. это не анимация и не упрощения, все должно строго считаться и соответствовать известным законам физики»;
real devices and materials «до реальных физических явлений»; Lab work is a narrow bench used in right and wrong ways,
nothing hidden, no grading; every remaining idealisation is stated in the drawer and in STATUS; reviews only of what is
new, in parts (2026-11-28).

**How the numbers were obtained.** Every number marked *computed* was computed for this design by the scripts in
`explore_EX3_lenses_2026-11-29/` (each with its SPDX lines; outputs beside them as `*.txt`), run in Docker (image
`lfphys-viz`, `LFPHYS_NO_GPU=1`, `--memory` 4–6 g, containers `lf-ex3-dl-*`, the repository mounted read-only at
HEAD 1b20729, `PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys` plus the evidence folder). The
exact rays come from a **prototype** tracer written for this design (`lenstrace.py`, ~230 lines; it is not engine code
and step E-L1 rewrites it with tests), on top of the engine's own SCHOTT data (`core.optics.materials`), Fresnel
formulas (`core.optics.interfaces`, checked to 12 digits), paraxial matrices (`theories.approx.ray_optics`) and colour
tools (`tools.colour`). Every quotation and every device or model value was read in a text downloaded for this design
(Appendix B: URL, sha256 prefix; no e-mail address or personal identifier was sent in any request); what could not be
obtained is said, and no value is taken from it. Status tags: [useful], [neutral], [weakens], [error in earlier].

## 0. Decisions in brief

1. **A new school world `s36_lenses`** for the planned item **S36** «Lenses, image construction, optical instruments,
   the eye» (`visualizations/planned.json`: ФРП ООО grade 9 and ФРП СОО grade 11, AP2 unit 13; batch AB4 moves into
   EX3). It extends no existing world: u35 is a university bench of plane interfaces and photon counting, and its
   engine has no tracer through curved surfaces. `related`: `u35_optics_bench`, S35, S37, p05.
2. **The bench as the owner drew it, left to right**: a backlit picture (a spectral transparency, 40 × 40 mm, on a
   real lamp's spectrum), the light leaving it in straight lines, one to three lenses whose every surface is convex,
   flat or concave with its own radius, a real glass (N-BK7 crown, N-F2 flint, N-SF11 dense flint, fused silica; the
   index is the glass's own at every wavelength), an iris, a screen, and an eye on the right. Below the bench, **the
   strip**: what a screen would show at every position along the axis, one image per position, chosen by a slider;
   the picture grows, shrinks, blurs, dims, turns over and splits into colours exactly as computed.
3. **The images are computed by exact rays, not by the lens formula**: one forward trace per set-up (rays from every
   pixel of the picture, through a stratified jittered grid over the iris, at nine wavelengths, Snell's law in 3-D at
   every quadric surface, Fresnel's unpolarised transmittance and the glass's bulk absorption on every ray) gives every
   screen position at once, because behind the last surface the rays are straight; the power each ray carries is the
   picture's radiance times its projected solid angle (étendue), so brightness, vignetting and the cos⁴ fall-off come out
   of the trace. *Computed*: 128² picture pixels × 288 rays × 9 wavelengths, 37 screens: 10.6–33 s of CPU per set-up
   (the prototype, numpy, one core; the second figure on the loaded host); the
   on-axis irradiance agrees with the étendue's closed form to 0.32 % (the residual is the oblique Fresnel and bulk
   terms the closed form leaves out). Between the picture and the first lens a screen sees the whole half-space: its
   image is the exact convolution with the Lambertian kernel z²/(r² + z²)² (no lens, no image: the «F» keeps 98 % of
   its contrast 5 mm from the picture and 67 % at 20 mm, *computed* with 99.7 % of the kernel captured).
4. **The school's law is shown beside, as the school's law**: the thin-lens image (1/d + 1/d′ = 1/f with the
   lensmaker's f) and the paraxial thick-lens image (the engine's ABCD matrices) are drawn as ghost marks and listed in
   the drawer, never in place of the traced image. *Computed* for the default lens (N-BK7, R ±100 mm, 8 mm thick):
   f = 98.086 mm paraxial, 96.749 mm by the thin-lens lensmaker's formula (−1.36 %); Gullstrand's thick-lens formula
   equals the matrices to 1.4·10⁻¹⁶; the real rays' longitudinal spherical aberration tends to Seidel's third-order
   value to 9·10⁻⁶ at h → 0 and exceeds it by 10 % at the full 25 mm aperture.
5. **Everything the owner listed is a computed effect, with its size computed for the default bench**: the size and
   the inversion (the traced centroids; distortion −1.2 … −2.8 % at 2–6° of field with a 10 mm iris), the blur (the
   traced spots: 30 µm RMS at best focus with the iris at a = 10 mm, 0.5 mm at the full 50 mm), the brightness
   (étendue; −2.5 % at 30 mm off axis), the colours (dispersion: f_C − f_F = +1.51 mm, lateral colour 2–6 µm), the field
   curvature (best focus 1.75 → 4.40 mm before the paraxial plane from the axis to 30 mm off it), the reflections (each
   surface 4.2 %, the singlet passes 91.7 %; the two-reflection ghost carries 1.8·10⁻³ of the light and is traced as its
   own path), the scattering (see 6), the diffraction (the Airy radius 2–11 µm here: computed, and shown to be
   negligible on the bench, decisive in the eye).
6. **«Рассеяние» at school scale is decided as follows**: the halo the student sees around a bright detail is the
   aberrations' and the ghost's light (computed); the glass's micro-roughness scatters (2π(n − 1)σ/λ)² of the light per
   surface (derived in the design from the phase screen, after Harvey et al.'s reflection formula), 1.4·10⁻⁴ for σ =
   2 nm, a stated value in the drawer, not rendered; bulk scattering of optical glass and dust are not modelled
   (stated). Nothing is drawn that the run does not compute.
7. **The eye is a published accommodating model eye**: the Arizona eye (Schwiegerling 2004: four conic surfaces, the
   lens's radii, conics, thicknesses and index linear or quadratic in the accommodation A, Abbe numbers of every medium;
   read in the author's course notes), with the Navarro (Escudero-Sanz & Navarro 1999) eye as the second model at
   A = 0. *Computed*: the Arizona eye at 587.6 nm sees sharply at 0.007, 0.997, 1.994, 4.005, 6.031, 8.061, 10.080 D
   for A = 0, 1, 2, 4, 6, 8, 10 D (its design reproduced to 1 %); the Navarro eye is emmetropic at 543 nm to 1.4·10⁻⁵ mm
   with its tabulated indices; their chromatic difference of focus from 458 to 632.8 nm is 1.42 D and 1.58 D. The
   retina is sampled by a hexagonal foveal cone mosaic of the mean peak density 199 000 /mm² (Curcio et al. 1990;
   Nyquist 69 cycles/deg, *computed*); the eye's image is a **wave** point-spread function (the pupil's aberrated field
   from the traced optical paths, Fraunhofer to the retina), because there diffraction decides (Airy radius 0.39–1.16
   arcmin for 6–2 mm pupils against a cone spacing of 0.50 arcmin). What the eye «sees» is shown twice: the retinal
   irradiance (inverted, as on the retina) and the same in the visual field (upright, in degrees, at the cone
   sampling), labelled as optics only — no neural processing is modelled.
8. **2-D and 3-D are two views of one computation** (the owner: «можно как отдельные опыты»): the 2-D view is the
   meridional section (the exact rays of that plane, the bench from the side, the strip below); the 3-D view is the
   scene (the picture, the lens solids, skew ray bundles from chosen points of the picture, the screen with its
   computed image, the eye). The images are always from the 3-D trace. The 2-D view is the default at school.
9. **Screens**: Watch «A flash through the lens» (the light of a pulsed backlight travels at the group velocity, is
   delayed by 1.8–1.9 ps per millimetre of N-BK7 beyond the air (*computed*), converges and turns the picture over; one recording);
   Explore «Lens and screen» (the strip; lenses × object distance × iris), Explore «The eye» (what the eye sees directly,
   through a magnifier, at the real image in the air, on the screen); Lab work «Lenses» in four parts (the image with a
   converging lens; the focal length and the optical power two ways; the magnification; the eye and glasses), with ways
   right and wrong whose outcomes are computed (§2.5).
10. **The engine gains** (§4): `core.optics.rays` (the exact sequential tracer in 3-D, quadric surfaces, apertures, TIR,
    Fresnel and bulk weights, ghost paths), `core.optics.imaging` (the radiometric image of a spectral Lambertian
    picture on any plane; the free-space kernel; the flux balance), `core.optics.pupil_psf` (the wave PSF from traced
    optical paths), `theories.models.eye` (the Arizona and Navarro eyes, the cone mosaic), and extensions of
    `theories.approx.ray_optics` (cardinal points, the thick-lens formula, Seidel's sums) — the school's laws as
    references. Tested against closed forms (lensmaker, Seidel, Airy, étendue, Lambertian kernel), against the
    paraxial matrices, against a permissive third-party tracer (rayoptics, BSD-3, or Optiland, MIT, in
    `lfphys/tests/external`) and against a second internal method for every image (direct tracing against the
    PSF sum).
11. **Budget** (§6): the world about 10.2 MB of the 12 MB target (*estimate* from measured image sizes: a strip of 37
    planes of 128² is 253 kB as 8-bit images and 137 kB at 6 bits, 96² at 6 bits 2.49 kB a plane, 64² 1.05 kB; each
    plane's resolution follows its own computed blur, so a strip of 31 planes costs about 52 kB).
12. **Plan** (§8): E-L1 (tracer), then E-L2 (imaging and PSF) and E-L3 (eye) in parallel against E-L1's API agreed on
    its first day; F-L (the strip's axis: frames that are
    screen positions, and the 2-D/3-D view switch); W-S36 in two parts (bench and strip first, then eye and Lab work);
    I; reviews R-L-E (engine) and R-L-W (world), only of what is new. About 22.5 agent-days; the bench with Explore
    «Lens and screen» and Watch is usable after E-L1, E-L2 and W-S36a on the critical path (about 10.5 agent-days, F-L
    alongside).
13. **For the owner** (§9): three items with recommendations — (a) the glasses offered: the three SCHOTT glasses and fused
    silica that the engine has now, PMMA (acrylic, school lenses) added only with a checked source (recommended);
    (b) a free refractive index without dispersion: not at school, a flagged idealisation in the live mode only
    (recommended); (c) a university world of real lenses (aberrations, ray fans, MTF, the eye's optics) as a new planned
    item U45, not built in EX3 (recommended).

---

## 1. Prior art and what S36 adds

The owner's rule: novelty and value first, the predecessors checked; ours must not recreate any of them (no copying of
their look, names or layouts). What each does, from its own text (Appendix B):

| work | what it computes | what it simplifies |
|---|---|---|
| PhET «Geometric Optics» (HTML5; its `doc/model.md`) | rays from an object (marginal, principal, «many» rays), image position and size, light spots on a projection screen | «The lens is considered to be ideal, and free of spherical and comatic aberrations»; «The radius of curvature is identical for both surfaces of our optics»; f by «the lens-maker's equation, f = R/(2(1-n))»; «The position of the image is approximated by the thin lens equation»; the screen's spot brightness «is based on the diameter of the lens and the diameter of the light spot» |
| PhET «Bending Light» (`doc/model.md`) | Snell's law at each interface, Fresnel powers, Sellmeier dispersion in prisms | Fresnel «for "s-polarized" (perpendicular) light» only; «There is no attenuation in the simulation, either at surfaces or in vacuum»; white light drawn by rasterising rays |
| Ray Optics Simulation (phydemo, Apache-2.0; its README) | 2-D refraction at curved interfaces, ideal lenses, «spherical lens defined by front/back focal distances», dispersion, images «that can be observed from some given position», an irradiance map | two-dimensional: rays in a plane; no picture's image on a screen in 3-D, no model eye, no radiometry of an extended object's image |
| Bartosz Ciechanowski, «Cameras and Lenses» (2020, interactive essay) | the pinhole, the thin lens, depth of field, the aberrations named and shown (spherical aberration by lens radius) | an explainer, idealised thin lenses for most of its demonstrations («This lens is idealized»); not a bench, no measurement |
| ISET3d / ISETBio (Lian et al. 2019 bioRxiv; research software) | spectral 3-D scenes ray-traced through the Navarro, Arizona and Le Grand eyes, retinal irradiance, cone-mosaic excitations | a research tool for vision science (MATLAB and PBRT), not a school bench; no lens bench, no lab |
| professional designers (Zemax OpticStudio, OSLO), Python tracers (rayoptics BSD-3, Optiland MIT) | exact sequential tracing, aberrations, PSF/MTF | design tools; we use rayoptics or Optiland only as a comparison in tests |

**What S36 computes that none of the school simulations do**: the image of an extended, spectrally defined picture on
a screen at any position along the axis from exact 3-D rays through real thick lenses of real glasses (aberrations,
chromatic fringes, distortion, field curvature, vignetting, Fresnel losses, the ghost), with its absolute brightness
from the picture's radiance (étendue); the strip of those images along the axis including the region before the
lens, where there is no image; the paraxial and thin-lens predictions beside it as the school's law; an accommodating
model eye from the literature whose retinal image is a wave PSF with the eye's own chromatic aberration, sampled by a
cone mosaic; and a lab bench whose wrong ways (the far object not far enough, the thick lens measured from its middle,
spherical aberration at full aperture, white light) are wrong for computed reasons. Our names, layout and look are our
own: a horizontal bench with a filmstrip below it, not PhET's object-and-guides scene.

---

## 2. The world `s36_lenses`

| field | value |
|---|---|
| id | `s36_lenses` (plan id S36; `planned.json` entry removed by the site's build once the folder exists) |
| title | «Lenses: the image on a screen and in the eye» / «Линзы: изображение на экране и в глазу» |
| audience, ui, section | school, `school`, optics |
| curriculum | `{FRP-OOO-2025-base, grade 9}`, `{FRP-SOO-2025-base, grade 11}`, `{AP2, unit 13}` (as `planned.json`) |
| related | `u35_optics_bench`, `S35`, `S37`, `p05` (mutual entries added where they are worlds) |
| teaser | «A picture, a lens and a screen: slide the screen and watch the image form, turn over and blur.» |
| screens | Watch, Explore «Lens and screen», Explore «The eye», Lab work (four parts) |
| law parameters | none (school, rule 4); every material and model is real and named |

The school programme's items (`lfphys/sources/audiences_2026-11-12_plan.md` row S36, quoting the ФРП): grade 9 «Линза.
Ход лучей в линзе. Оптическая система фотоаппарата, микроскопа и телескопа. Глаз как оптическая система. Близорукость
и дальнозоркость», demonstrations «Ход лучей в собирающей линзе», «… в рассеивающей линзе», «Получение изображений с
помощью линз», «Модель глаза», labs «Получение изображений с помощью собирающей линзы», «Определение фокусного
расстояния и оптической силы собирающей линзы»; grade 11 «Формула тонкой линзы. Увеличение…», lab «Исследование
свойств изображений в линзах». The task sheet's `frp` entries name these three labs.

### 2.1 The bench, left to right

* **The picture** (the object): a backlit transparency of 40 × 40 mm (a white «F», three coloured squares, a grating
  of 1, 2 and 4 mm periods: the «F» shows the inversion both ways, the squares the colours, the gratings the
  resolution), at a position on the bench's scale. It is defined spectrally: every pixel's spectral radiance is a sum
  of three smooth filter transmittances times the lamp's spectrum, a black body at 2856 K (CIE illuminant A's
  temperature; `core.optics.radiation`); the white parts pass all three. It is Lambertian (a diffuser behind the
  transparency, stated). Its absolute radiance follows from a stated lamp (the drawer gives L in W·m⁻²·sr⁻¹·nm⁻¹), so
  the screen's irradiance is absolute; the view scales one exposure for the whole strip so that dimming is seen.
  Other pictures (a candle-like bright source, a test chart) are presets; a student's own picture is not offered on
  the site (its spectrum would be invented).
* **The light goes straight** from every point of the picture in every direction; the view draws a few computed
  rays (meridional in 2-D; bundles from up to five chosen points in 3-D).
* **The lenses**: one to three, each `{position, R₁, R₂, centre thickness, clear diameter, glass}`, a surface being
  convex, flat (R = ∞) or concave by the sign of its radius; the edge thickness must stay above 0.5 mm and |R| above the
  clear semi-diameter (codes `rays.edge_thickness`, `rays.radius_small`); the glass is one of the engine's real
  glasses, its index n(λ) and absorption κ(λ) from SCHOTT's data at each of the nine wavelengths. The drawer lists each
  lens's n_d and V_d (N-BK7 1.51680 and 64.17, *computed* from the Sellmeier data, as SCHOTT prints them), its paraxial
  f, BFL, principal planes and the thin-lens f.
* **The iris** before the first lens (clear radius a), a real school bench part: the blur and the brightness change
  with it, both computed.
* **The screen**: anywhere along the axis; what it shows is the strip's image at that position. A green filter (a
  real filter's transmittance is not in the engine: the filter is the picture's lamp passed through a stated Gaussian
  band of 535 ± 15 nm FWHM, an idealisation said so) is a toggle for Lab work.
* **The eye** (Explore «The eye» and Lab part 4): placed on the axis to the right, looking left; it sees the picture
  directly, through the lens (a magnifier), the real image in the air, or the screen.

### 2.2 The strip

The strip runs under the bench at the bench's own scale: one thumbnail per computed screen position (31 positions per
set-up: 8 before the first lens, 23 behind the last, the spacing finest around the paraxial image: 1 mm within ±8 mm
of it, 5 mm farther, then 20 mm), and a slider (the screen) that snaps to them (RULES §10: nothing between computed
points is drawn). The selected position is shown large beside the bench, in a fixed physical window (60 × 60 mm at the
bench's scale, so that the change of size is seen), with its distance from the lens and its total light. Inside a lens
no screen is placed. The strip is the frames of the point (F-L1, §5): the slider is the point's own axis, so Lab
work's «Measure» reads the screen's position and the image's height there with the existing instruments.

### 2.3 Watch «A flash through the lens» (recording `flash`, 30 s, 20 fps)

A pulsed backlight flashes (10 ps); every ray's light travels at the group velocity c/n_g in each medium (n_g = n −
λ dn/dλ from `materials.dindex`: N-BK7 at 550 nm n 1.518522, n_g 1.546197, *computed*), so the light front
crosses 450 mm of bench in 1.5 ns and is held back by 8 mm of glass by 14.58 ps at 550 nm (15.12 ps at 450 nm, 14.28 ps
at 650 nm: blue light is the slowest, *computed*; the run computes every ray's own delay). World time is shown in nanoseconds («world 0.92
ns · slow motion ×2·10¹⁰»). The strip's thumbnails light up when the front reaches their plane (each image's light
accumulated as it arrives: rays from the picture's edge arrive later than from its centre at a screen near the lens).
Captions (EN/RU, numbers from the run): «The picture flashes: light leaves every point in every direction.» — «In the
glass the light is slower: the middle of the lens, the thickest part, holds it back most.» — «Behind the lens the
light from each point of the picture converges to one point: the image, upside down and reversed.» — «Beyond the
image the light spreads again: a screen there shows a blur.» The story is causal: nothing appears before its light
arrives. «More recordings»: `magnifier` (the eye behind a magnifier sees the picture upright and larger; the time is
again the light's), 20 s.

### 2.4 Explore

**Explore «Lens and screen»** (`bench`; `time: "axis"`, the frames are the strip's screen positions, F-L1; 2-D view by default, 3-D a view
switch, F-L2). Controls (school: at most 5):

| control | values | grid |
|---|---|---|
| lens (compound select) | biconvex N-BK7 R ±100 t 8; plano-convex N-BK7 curved side to the picture; the same flat side to the picture; biconvex N-SF11 R ±100; biconcave N-BK7 R ∓100 t 3; two lenses: the biconvex N-BK7 and the biconcave 40 mm behind it | 6 |
| picture's distance d from the lens's middle | 60 (inside f: no real image), 150, 200, 300, 500, 1000 mm | 6 |
| iris radius a | 25 mm (open), 10 mm, 5 mm | 3 |

108 points, in white light (the green filter is Lab part 2a's, where it is one of the ways; §6 explains why it is not
a control here). Readouts: d′ of the paraxial image and of the smallest blur (both from the run), the magnification
(paraxial and of the traced centroids), the light reaching the image (of what left the picture toward the lens), f of
the lens (paraxial and thin-lens). Overlays: rays, the thin-lens image (ghost), the paraxial image (ghost), the focal
points, the principal planes, the ghost reflection's path. Traces: 3.

**Explore «The eye»** (`eye`): the Arizona eye on the right. Controls: what the eye looks at (compound: the picture
directly at 250 mm | through the biconvex lens as a magnifier, the picture at 80 / 90 mm, the eye 20 mm behind the lens
| the real image in the air, the picture at 300 mm, the eye 400 mm behind the lens | the screen at the image),
accommodation (auto: the value within 0–10 D that gives the smallest retinal blur, found by the run; or 0, 2, 4, 8 D),
pupil 2, 4, 6 mm, light white / green; 5 × 5 × 3 × 2 = 150 points. The view: the eye in section with the rays to the
retina; two panels — «On the retina» (the retinal irradiance in µm, inverted as it lies) and «What the eye takes in»
(the same in degrees of the visual field, upright, at the cone sampling); readouts: the accommodation used, the
picture's angular size, the retinal image's size, the blur (RMS, µm and arcmin). *Computed* for the bench
(`s36_design_numbers.txt` §8): through the magnifier at 80 mm the eye needs 2.41 D and the 40 mm picture covers
7.91 mm of retina (inverted on the retina, so seen upright), against 2.58 mm at 250 mm without a lens: ×3.06; the real
image in the air, seen from 400 mm behind the lens, needs 3.95 D and covers 1.25 mm, upright on the retina — seen upside
down; from 200 mm the image lies 53 mm before the eye, nearer than its near point (a scan up to 12 D, beyond the
model's 10 D, still leaves the focus 2.4 mm off the retina): a blur.

### 2.5 Lab work «Lenses» (four parts; the bench as RULES §10, nothing hidden, no grading)

The instruments: `bench_scale` (a ruler along the bench reading the positions of the picture, the lens's middle mark
and the screen: division 1 mm, error 0.5 mm), `screen_ruler` (a ruler on the screen reading the image's height
between two marks of the «F»: division 1 mm, error 0.5 mm), `lens_mark` (the lens holder's mark: the middle of the lens,
exact by construction, `error 0` with its note), `picture_height` (the «F»'s height, 24.0 mm, exact: printed), `power_meter`
(readout of the light on the screen's central 5 mm, a school photometer's analogue; division 1 %, error 2 %).

**Part 1 — «The image with a converging lens»** (FRP 9 lab «Получение изображений с помощью собирающей линзы»; on
Explore «Lens and screen»'s atlas, F9, with the biconvex N-BK7 lens the task sheet names). The student puts the picture at each
distance, slides the screen to the sharpest image and writes d, d′, the image's height and «upright / inverted, larger
/ smaller, real / none». Ways: d = 60 mm (inside f) gives no sharp image anywhere on the strip: behind the lens the light
of every point only spreads, its blur narrowest right behind the lens, 49.6 mm wide (95 % of the light) at full aperture
and 21.2 mm with the iris at a = 10 mm (*computed*); the paraxial virtual image lies 144.7 mm before the lens's middle.
The right conclusion is «no real image», and the eye (Explore «The eye») sees an upright, larger picture; a student who
writes the least-blurred position as an image is wrong for that computed reason.

**Part 2 — «The focal length and the optical power»** (FRP 9 lab «Определение фокусного расстояния и оптической силы
собирающей линзы»), two benches:
(a) *a far object*: a lamp-lit picture at 1, 3 or 5 m (a step atlas: 3 distances × iris 2 × light 2 = 12 points,
strip spacing 0.5 mm around the image). Ways (*computed*, paraxial, d-line; `s36_design_numbers.txt` §5a, §5c):

| # | way | outcome (biconvex N-BK7, f = 98.086 mm) | status |
|---|---|---|---|
| 1 | f = d′ with the picture at 1 m | d′ 110.10 mm from the middle: +12.0 mm (+12.2 %) | wrong: the object is not far |
| 2 | f = d′ at 3 m; at 5 m | +4.6 mm; +3.3 mm (the thin lens alone: f²/(d − f) = 3.3, 2.0 mm; the rest is the principal plane 1.33 mm behind the middle) | wrong at the scale's 0.5 mm |
| 3 | f = d d′/(d + d′) at 1, 3, 5 m (the lens formula) | 99.176, 99.328, 99.361 mm: f + 1.09 … 1.28 mm (the principal planes' offset stays) | right within 1.3 %; the thick lens's offset named in the drawer |
| 4 | full aperture (a = 25 mm), the sharpest image judged by eye | the smallest RMS blur lies 7.4 mm before the paraxial image, the best contrast of the 1 mm grating 3.4 mm before it, of finer detail 1.9 mm: the «sharpest» plane depends on what one looks at, over 5 mm | wrong for a computed reason (spherical aberration) |
| 5 | the iris at a = 10 mm | all three criteria at −1.10 mm: one sharp plane, at 0.160 of the light (*computed*, the traced flux; (10/25)² as expected) | right |
| 6 | white light against the green filter | f_C − f_F = 1.51 mm: in white light the sharpest plane is spread by the colours; with the filter it is one plane | right with the filter |

(b) *the lens formula from several distances*: the Explore atlas's d = 150, 200, 300, 500, 1000 mm with the iris (F9). The columns:
d, d′ (from the scale), 1/d, 1/d′ (formula columns), D = 1/d + 1/d′ (per row), and the plot 1/d′ against 1/d with
`line` (intercept 1/f, slope −1). *Computed* (paraxial, from the middle): 1/d + 1/d′ = 0.010120, 0.010127, 0.010124,
0.010119, 0.010109, 0.010102 mm⁻¹ for d = 150, 200, 250, 300, 400, 500 mm against 1/f = 0.010195: measuring from the
lens's middle gives f 0.7–0.9 % long (the principal planes 1.33 mm on either side of the middle); the best-focus shift
of spherical aberration adds −1.75 mm on d′ at a = 10 mm (d = 300 mm) and up to −11 mm at full aperture. The fit's
slope departs from −1 for the same causes, a sign the student can read (W-S36 computes it on the built atlas). D = 1/f in dioptres: 10.195 D.

**Part 3 — «The magnification»** (FRP 11 lab «Исследование свойств изображений в линзах»): the image's height on the
screen ruler against d′/d. *Computed*: the paraxial m −1.939, −0.975, −0.651, −0.489, −0.326, −0.245 against −d′/d
−1.931, −0.975, −0.653, −0.491, −0.329, −0.247 (d = 150 … 500 mm): the two agree within the ruler's 0.5 mm on a 24 mm
«F» except at d = 150 mm (image 46.5 mm: 0.4 % apart, below the error); the traced centroids add the distortion,
−1.2 % at 10 mm off axis. Right way: h′/h against d′/d, a line through the origin with slope 1; wrong way: h′/h
against d/d′ (a hyperbola).

**Part 4 — «The eye and glasses»** (FRP 9 «Глаз как оптическая система. Близорукость и дальнозоркость», demonstration
«Модель глаза»; its own atlas): an eye whose length is the Arizona eye's + 0, +0.5, +1.0, +1.5 mm (axial myopia: a
stated model of myopia by length, not a published myopic eye) looks at the picture 5 m away through spectacle lenses of
0, −1, −2, −3, −4 D (N-BK7 plano-concave lenses, 2 mm thick, 12 mm before the cornea), with a 3 or 5 mm pupil and the accommodation 0 or
«auto»: 4 × 5 × 2 × 2 = 80 points. *Computed* (Arizona eye, A = 0, 587.6 nm, paraxial; `s36_design_numbers.txt` §10): the far points are at
infinity, 739, 378 and 257 mm (−1.35, −2.65, −3.89 D at the cornea), corrected by thin spectacle lenses of −1.33,
−2.57 and −3.72 D at 12 mm. The student finds, for each eye, the lens that makes the retinal image sharpest and
writes its power against the eye's extra length (about −2.6 D per mm: −2.59 D/mm over 0–1.5 mm, *computed*). Ways:
a lens too strong also gives a sharp image, because the eye accommodates to it (the run's «auto» accommodation finds
the A, shown) — the right choice is the weakest lens that gives a sharp image with A = 0, the optometrist's rule, and
the bench offers A = 0 as a setting; with the 5 mm pupil a lens one step off blurs the image more than with 3 mm (the
depth of focus; W-S36 lists the retinal blur of every point in «Computed for this bench»).

**Task sheet** (EN/RU): goal, the bench (the lens, the glasses' names, the lamp, the iris), the instruments, one
suggested procedure naming the ways (the far object at several distances; the iris open and closed; the filter; the
lens formula from several d), the record (tables, plots, f with its error, the conclusion). Variants: «plano-convex,
both ways round» (part 2 with the two plano-convex orientations: spherical aberration ×4.1 at h = 20 mm, *computed*:
LSA 4.55 against 18.60 mm), «dense flint» (N-SF11, f 64.86 mm, f_C − f_F 2.46 mm), «diverging lens in contact» (grade
11: a biconcave lens with a stronger converging one; the combination's power minus the converging lens's), «grade 9
without the formula» (part 1 only).

**The steps as the registry declares them** (RULES §10: instruments, columns, plot, laws as data; every law's value
computed by the world when the atlas is built, `lab_reference`, listed under «Computed for this bench»):

| step | atlas | instruments | columns (formula columns in italics) | plot, fits | laws (quantity ← model) |
|---|---|---|---|---|---|
| `images` (part 1) | Explore «Lens and screen» (F9: the step declares no controls; the task sheet names the default lens, the others are variants) | `bench_scale` (picture, screen), `screen_ruler`, `lens_mark` | d, d′, h′, *Γ = h′/h* | d′ against d, `quadratic` (a curve to look at; no law) | — (part 1 records the images' properties) |
| `far` (part 2a) | own: distance 1, 3, 5 m × iris 25, 10 mm × light 2 = 12 points, strip 0.5 mm steps ±10 mm around the image | `bench_scale`, `lens_mark` | d, d′, *1/d*, *f₁ = d′*, *f₂ = d d′/(d + d′)*, *D = 1/f₂* | f₁ against 1/d, `line` | f at an infinitely far object (intercept ← `line` of f₁ against 1/d) |
| `formula` (part 2b) | Explore «Lens and screen» (F9) | `bench_scale`, `lens_mark` | d, d′, *1/d*, *1/d′*, *D = 1/d + 1/d′* | 1/d′ against 1/d, `line` | 1/f (intercept ← `line`), slope ← `line` (−1 for a thin lens) |
| `magnification` (part 3) | Explore «Lens and screen» (F9) | `bench_scale`, `screen_ruler`, `picture_height` | d, d′, h′, *Γ = h′/h*, *d′/d* | Γ against d′/d, `line0` | slope ← `line0` |
| `glasses` (part 4) | own: eye length 4 × spectacles 5 × pupil 2 × accommodation 2 = 80 points | `retina_blur` (readout of the retinal RMS blur, µm, division 1 µm, error from the run's sampling), `lens_power` (control: the spectacle lens, exact) , `eye_length` (control, exact) | ΔL, P, blur | blur against P, `quadratic` | the vertex P* ← `quadratic` (fitted to one eye's rows; the references `p_star_0`, `p_star_05`, `p_star_10`, `p_star_15`: each eye's paraxial correcting lens) |

The strip's positions of the `far` step are finer than Explore's (0.5 mm) because that step measures one distance;
Explore's 1 mm near the image is the bench scale's division.

### 2.6 The live mode (a server) and the university extension

With a server, «▶ Compute live» takes any lens the owner described: up to three lenses, each surface convex, flat or
concave with any radius above its semi-diameter, any thickness and diameter, any of the engine's glasses, any
positions, any picture distance and screen position: 11–33 s of CPU per set-up for the full strip at 288 rays per
pixel (*computed*, the prototype; the atlas's 1152 rays take four times as long), a coarser preview of a few seconds
labelled as such. The atlas is the grid of §2.4.

A university world of the same engine (ray fans, Seidel coefficients against exact rays, spot diagrams, MTF, the
aplanatic lens, the eye's off-axis aberrations) is natural; it is recommended as a planned item U45 for a later batch
(§9 (c)), not built in EX3.

---

## 3. The physics

### 3.1 Exact rays through quadric surfaces (Snell's law in 3-D)

A surface is a centred quadric about the z axis with its vertex at z_v: in vertex coordinates
c (x² + y² + (1 + K) z²) − 2z = 0 (c = 1/R, K the conic constant: 0 a sphere, the eye's surfaces are conics; c = 0 a
plane), with a clear semi-diameter. A ray p + t d meets it where a t² + b t + q = 0 with a = c(d_x² + d_y² + (1 + K)d_z²),
b = 2c(p_x d_x + p_y d_y + (1 + K) p_z d_z) − 2d_z, q = c(p_x² + p_y² + (1 + K)p_z²) − 2p_z; the root near the vertex is
t = 2q / (−b − sign(b)√(b² − 4aq)), stable as c → 0 (where it tends to −p_z/d_z). The unit normal is ∇F / |∇F| with
∇F = (c x, c y, c(1 + K) z − 1), oriented against the ray. Refraction from n₁ into n₂ (μ = n₁/n₂, cos i = −N·d):
d′ = μ d + (μ cos i − cos t) N, cos t = √(1 − μ²(1 − cos² i)); 1 − μ²(1 − cos² i) < 0 is total internal reflection
(the ray is followed as a reflection when a ghost path asks for it, else stopped and counted, code-free: an outcome).
A ray outside a clear aperture is stopped (vignetting) and counted. Every ray carries: its power weight (the product of
the unpolarised Fresnel transmittances 1 − (R_s + R_p)/2 at its own angles, `core.optics.interfaces`, and the internal
transmittance exp(−4πκL/λ) of each glass path L, `core.optics.materials`), its optical path Σ n L (the wavefront and the
wave PSF) and its group path Σ n_g L (the flash's arrival time). The lamp is unpolarised: each ray carries the
products of T_s and of T_p separately and the image takes their mean (exact for meridional rays; for skew rays the
plane of incidence turns between surfaces, and the Jones form of `core.optics.polarization` gives the exact weight —
E-L1 measures the difference and the world states it). The difference matters little but is not nothing: T_p − T_s
on N-BK7 is 0.34 % at 10°, 1.42 % at 20°, 3.39 % at 30° of incidence per surface (*computed*), and averaging per surface
instead of per path errs by (T_s − T_p)₁(T_s − T_p)₂/4, 5·10⁻⁵ at 20° on both surfaces.

*Verified for this design* (prototype, `s36_design_numbers.txt` §1–§2): the exact rays' longitudinal spherical
aberration over Seidel's third-order term → 1.000009 at h = 0.25 mm on every lens tried (the h² law: 1.000035 at
0.5 mm, 1.000218 at 1.25 mm), the paraxial focus from the matrices; the unpolarised Fresnel transmittance at 40°
equals the engine's to 12 digits.

### 3.2 The glasses and their dispersion

The engine's SCHOTT data (`core.optics.materials`, `sources/materials_2026-11-18.md`): N-BK7 (crown), N-F2 (flint),
N-SF11 (dense flint), fused silica (Malitson), with κ from the internal transmittance. *Computed* n_d, V_d: N-BK7
1.516800, 64.17; N-F2 1.620053, 36.43; N-SF11 1.784720, 25.68 (SCHOTT prints 1.51680/64.17, 1.62005/36.43,
1.78472/25.68: the catalogue's values, reproduced). The indices are relative to air (SCHOTT's reference), so the bench
stands in air of n = 1 by that convention (stated; the 2.7·10⁻⁴ of air itself is inside it). Chromatic aberration is
then a consequence: *computed* f_C − f_F = +1.506 mm for the default lens (the thin-lens estimate f/V_d = +1.529, 1.5 %
off because the lens is thick), +2.46 mm in N-SF11, −1.50 mm for the diverging lens. The range is 400–700 nm at nine
wavelengths (440 … 680 nm by 30 nm for the images, the eye's 9 as well); each glass's κ at 400 nm (N-BK7 8 mm:
τᵢ 0.99743, *computed*) is used.

Not in the engine and not offered until checked (§9 (a)): PMMA and polycarbonate (school plastic lenses), crown glasses
other than N-BK7 (B270, soda-lime), water. A free index without dispersion is not a material (§9 (b)).

### 3.3 Radiometry: the picture's light on any plane

The picture is a Lambertian emitter of spectral radiance L_λ(x, y) (the lamp's black body at 2856 K through the
transparency's three filter curves; absolute from a stated lamp: W-S36 names the lamp and its luminance; until then a
relative radiance with one exposure per strip). The power a ray carries is L_λ dA cos θ dΩ × its weight, with dΩ the
solid angle of its cell of the stratified grid over the entrance pupil (cells of equal area on the iris or the first
surface's plane: dΩ = (A_pupil / N) cos θ / r², so the ray weight is L dA (A/N) cos² θ cos θ / z²); the screen's
irradiance is the sum of the powers that land in each pixel divided by the pixel's area. This is the radiance theorem
applied ray by ray: brightness follows from the étendue, cos⁴ θ and vignetting are not added, they happen. *Verified*:
on axis at d = 300 mm the traced E′/L = 0.083851 sr against the étendue's closed form π sin²U T₀/m² = 0.083586 sr (sin U
from the first surface's rim, T₀ the normal Fresnel loss, m the paraxial magnification): 0.32 % apart, the oblique
Fresnel and bulk terms that the closed form omits. The school's thin-lens estimate π sin²U′ T₀ (U′ from the image
distance) gives 0.080619 (−3.9 %). Off axis the traced irradiance falls to 0.9746 of the axis value at 30 mm (5.7°),
the cos⁴ law alone giving 0.9803: the rest is vignetting by the lens's rim (*computed*).

**Before the lens** (where a screen would block the lens and receives light from the whole half-space): the
irradiance at distance z from a Lambertian plane is the convolution of its radiance with z²/(r² + z²)² (exact
radiometry of two parallel planes; it integrates to π). Computed by the engine by FFT on a padded grid with the
kernel's captured fraction reported (≥ 0.99 required, else the padding grows). *Computed*: the «F»'s contrast is 0.997
at 2 mm, 0.977 at 5 mm and 0.666 at 20 mm (the kernel captured 0.9968 of π on a 2048² grid of 0.31 mm).

**Spectral to colour**: each pixel's XYZ is Σ_λ E_λ x̄(λ) Δλ with the CIE 1931 functions of `tools.colour` (Wyman et
al.'s fit), then sRGB with one exposure per strip (dimming visible; a tone curve only above the image's 99.5th
percentile, stated). Nine wavelengths sample the visible band; the colour error of nine against 31 samples is measured
by E-L2's test (§4.4) and stated.

### 3.4 The image computation and its errors

One trace per set-up: N_pix (128²) picture pixels × N_ray (1152 = 24 × 48 jittered stratified cells) × 9 wavelengths =
1.7·10⁸ rays for a full picture; behind the last surface the rays are straight, so every screen position is a linear
step and a binning, and the whole strip costs one trace. *Computed* (prototype, numpy, one core of the host): 288 rays
per pixel per wavelength 10.6 s (33 s on the loaded host); 1152 rays about four times as long, 42–130 s per set-up
(the binning into 37 planes included).
**The sampling error** (*computed*, two independent jittered samples): with 288 rays the relative rms difference on
the lit pixels is 0.26 % at the image, 2.7 % at 65 mm before it, 6.8 % at 115 mm beyond it; with 1152 rays 0.08 %,
0.98 % and 2.9 % (one sample's error is these over √2). The atlas uses 1152 rays; each point reports its own error
estimate (the difference of two half-samples, a check «sampling error» with the tolerance 3 % on lit pixels, the
display's quantisation being 1.6 % at 6 bits) [useful].

**The second method** (the engine's test, not the world's): the image as a sum of point-spread functions — for a grid
of field heights (rotational symmetry: one radius per height, rotated to each pixel's azimuth) and every wavelength,
the PSF on each screen plane from 4096 rays, the transmitted power and the centroid; the image is Σ L(pixel) ×
PSF(h, λ, z) shifted to the pixel's centroid. Interpolating PSFs between heights is the method's own error, measured
against the direct trace (the tolerance is set from the measurement in E-L2). The two must agree within their
combined errors on every test set-up.

**Diffraction**. The geometric image is right only while the Airy radius 0.61 λ / sin U′ is small against the
blur and the pixel. *Computed*: 2.1 µm at full aperture and 10.6 µm with a = 5 mm at d = 300 mm, against 30–1 500 µm of
geometric blur and 470 µm pixels (60 mm / 128): negligible on the bench, and each point checks it (a check «Airy
radius / pixel < 0.25»; a set-up that fails it is computed by the wave PSF of §3.6 or refused, code
`imaging.diffraction_limited`). In the eye it decides (§3.7).

### 3.5 Reflections, ghosts and scattering

* **Fresnel losses** on every ray (above): the uncoated N-BK7 singlet passes 0.91745 at normal incidence (4.2165 % per
  surface, *computed*, the engine's `fresnel` to 6 digits), 0.8431 for N-SF11 (*computed*, traced, on axis); every lens
  is uncoated (school lenses; a coated lens is not offered: its coating's data would be invented).
* **The ghost**: light reflected at surface 2 back to surface 1 and reflected forward again leaves along the beam with
  R₂R₁ ≈ 1.8·10⁻³ of the power (*computed* at normal incidence, 4.2165 %²) and focuses elsewhere (for a biconvex lens
  near the lens). `core.optics.rays` traces this path as its own sequence (`ghost_paths(system)`: every pair of
  surfaces j < i, reflected at i then j), and the imaging adds its light to every screen: the halo around a bright
  detail at the 10⁻³ level, visible on the strip in a dark room only with the exposure raised; the drawer gives its
  share and the plane where it focuses. Three-or-more-reflection paths carry ≤ 10⁻⁵ and are not traced (stated, with
  their computed bound R⁴).
* **Scattering** («рассеяние»): (i) the halo of aberrations and the ghost: computed; (ii) micro-roughness of the
  polished surfaces: Harvey et al. give for a reflecting surface TIS = 1 − exp[−(4π cos θᵢ σ_rel/λ)²] ≈ (4π cos θᵢ
  σ_rel/λ)² (their eqs. (5), (6), σ_rel the band-limited relevant roughness); the transmitted analogue from the same
  phase-screen argument, with the phase 2π(n − 1)h/λ in place of 4πh/λ, is TIS_t ≈ (2π(n − 1)σ/λ)² (*derived in this
  design*, not quoted from a source), 1.4·10⁻⁴ per surface for σ = 2 nm at 550 nm — 300 times below the Fresnel loss and
  10 times below the ghost; stated in the drawer as a value with σ named as an assumption (the school lens's polish is
  not known), not rendered; (iii) bulk scattering of optical glass and dust: not modelled, stated.

### 3.6 The wave PSF (where diffraction matters)

For a point of the picture and a wavelength, the rays' optical paths to a reference sphere centred on the image point
give the pupil's field P(ξ, η) = A(ξ, η) exp(i k W(ξ, η)) (A from the ray weights, W the optical path difference); the
PSF on a plane near the focus is the Fraunhofer (Fresnel with the defocus term) transform of P (the Debye–Wolf
integral in its scalar small-angle form; the eye's image-space numerical aperture is about 0.1 with a 4 mm pupil, so
the scalar approximation's error is of order NA², stated). Implemented by zero-padded FFT; second method: the engine's
`core.optics.angular_spectrum.propagate_field` of the same pupil field to the plane. Checks: the unaberrated circular
pupil gives the Airy pattern (first zero 1.21967 λ/(2 NA), encircled energy at the first zero 0.838); defocus of a
defocus W₂₀ρ² of a uniform circular pupil gives the exact Strehl ratio [sin(πW₂₀/λ)/(πW₂₀/λ)]² (0.811 at a
quarter wave). Used for the eye always and for
the bench when §3.4's check asks.

### 3.7 The eye

**The model** (`theories.models.eye`, a model with measured parameters, outside the core like `photodetector`):

* *Arizona eye* (Schwiegerling 2004), as the author's course notes give it (read; Appendix B): cornea R 7.8 mm, K −0.25,
  n 1.377, V 57.1, 0.55 mm; posterior cornea R 6.5 mm, K −0.25; aqueous n 1.337, V 61.3, t_aq = 2.97 − 0.04A; lens
  R_ant = 12.0 − 0.4A, K_ant = −7.518749 + 1.285720A, R_post = −5.224557 + 0.2A, K_post = −1.353971 − 0.431762A,
  t_lens = 3.767 + 0.04A, n_lens = 1.42 + 0.00256A − 0.00022A², V 51.9; vitreous n 1.336, V 61.1, 16.713 mm; retina R
  −13.4 mm. Lian et al. (2019, Table 2) give the same geometry. The notes give n_d and V_d per medium, not a dispersion
  formula: the engine uses the two-term Cauchy form n = A + B/λ² through n_d and n_F − n_C = (n_d − 1)/V_d — a stated
  model choice (*computed*: the eye's chromatic difference of focus 1.192 D between F and C, 1.417 D between 458 and
  632.8 nm).
* *Navarro eye* (Escudero-Sanz & Navarro 1999) at A = 0, the second model: radii 7.72, 6.50, 10.20, −6.00, retina −12
  mm; conics −0.26, 0, −3.1316, −1; thicknesses 0.55, 3.05, 4.00, 16.3203 mm (Lian et al. Table 1; the ZOSPy example
  writes 16.3202); the indices of cornea, aqueous, lens and vitreous at 458, 543, 589.3 and 632.8 nm as the ZOSPy
  example tabulates them from the paper (1.3828/1.3445/1.4292/1.3428 at 458 nm … 1.3747/1.336/1.4183/1.3347 at
  632.8 nm). *Computed*: emmetropic at 543 nm (focus +1.4·10⁻⁵ mm from the retina), LCA 458–632.8 nm 1.579 D against the
  Arizona eye's 1.417 D (the models differ by 10 %: stated, both shown in the drawer). Navarro's accommodation formulas
  (Navarro, Santamaría & Bescós 1985) could not be obtained (paywalled): the Navarro eye is offered at A = 0 only.
* *Verified*: the Arizona eye focuses at A dioptres for A = 0 … 10 within 0.8 % at 587.6 nm (0.007, 0.997, 1.994, 4.005,
  6.031, 8.061, 10.080 D); its power 60.62 D at A = 0, 72.33 D at A = 10 (*computed*, paraxial).
* **The pupil**: a control (2, 4, 6 mm; the iris in the aqueous 0.5 mm before the lens's anterior surface, as the
  models place it). The luminance-dependent pupil (Watson & Yellott 2012's unified formula) could not be obtained in a
  readable copy for this design; recorded for E-L3, where it becomes the «auto» pupil from the picture's luminance.
* **Accommodation**: a control 0–10 D or «auto» (the A within the eye's amplitude that minimises the retinal RMS blur
  of the picture's central field at 555 nm; the run reports it). The amplitude falls with age; no age model is offered
  until a source is read (Duane's data or Hofstetter's formula; recorded), so «auto» uses 10 D, a young eye, stated.
* **The retina**: the image surface is the model's retinal sphere. It is sampled by a hexagonal mosaic of foveal cones
  at the mean peak density 199 000 /mm² (Curcio et al. 1990, abstract: «Peak foveal cone density averages 199,000
  cones/mm2 and is highly variable between individuals (100,000-324,000 cones/mm2)»): spacing 2.409 µm, Nyquist 240
  cycles/mm = 69.0 cycles/deg at the model's 0.2879 mm per degree (48.9–88.1 over the individual range, *computed*).
  The mosaic is uniform over the shown field (the picture spans ≤ 9°; the real density falls by ten times 1 mm from the
  centre, the same abstract: «an order of magnitude lower 1 mm away from the foveal center») — stated; a density that
  falls with eccentricity is E-L3's option if a source of the profile is read.
* **What the eye sees**: «On the retina» — the retinal irradiance (XYZ → sRGB as §3.3), in micrometres, inverted as it
  lies; «What the eye takes in» — the same mapped to visual angles through the model's nodal geometry (traced chief
  rays, not the paraxial scale) and turned upright, as the visual field is, averaged over each cone's aperture and
  shown at the mosaic's sampling. Labelled «optics of the eye only: the brain's processing is not modelled». The
  colour of the second panel is the retinal spectrum's colour (§3.3), not a cone-excitation reconstruction (L, M, S
  cone fundamentals are not in the engine; recorded).

### 3.8 The school's laws as references

`theories.approx.ray_optics` (existing: Snell, ABCD, the thin lens, 1/s + 1/s′ = 1/f) gains the thick lens's cardinal
points from the matrix (f, BFL, FFL, principal planes), Gullstrand's thick-lens formula 1/f = (n − 1)[1/R₁ − 1/R₂ +
(n − 1)t/(nR₁R₂)], the lensmaker's thin formula, and Seidel's sums S_I … S_V for a centred system of spheres and conics
(Welford's form; the prototype's S_I is verified, §3.1). The world shows the thin-lens image (from the lensmaker's f
and the distance from the lens's middle, as the school measures it) and the paraxial image as ghost marks; the drawer
lists them with the traced values. Their disagreement is the lesson, not an error: *computed* for the default lens,
the thin-lens f is 1.36 % short, the paraxial image of an object at 300 mm lies 1.75 mm beyond the smallest blur with
the iris at 10 mm and 11 mm beyond it at full aperture.

---

## 4. The engine

### 4.1 New modules and extensions (layers by `lfphys/LAYERS.md`)

| module | layer, kind | functions (one line each) | validity / conflicts |
|---|---|---|---|
| `core.optics.rays` (new; the plan's M4) | core, law | `Surface(z, R, semi, after, K=0, stop=False, mirror=False)`; `Lens(...)` → two surfaces with edge-thickness and radius checks; `System(surfaces, medium_in)`; `trace(system, lam_nm, P, D, weights=True)` → positions, directions, weights, optical and group paths, alive and fate codes (`vignetted`, `tir`, `missed`); `trace_to_plane(...)`; `meridional_fan(system, lam, object_point, n)` (the 2-D view's rays); `ghost_paths(system, max_reflections=2)` → reflected sequences with their weights; `edge_thickness(lens)`; `sag(surface, r)` | geometric optics of real rays: sizes ≫ λ (diffraction is `pupil_psf`'s), isotropic homogeneous media, sequential surfaces (no stray paths beyond the listed ghosts); conflicts: none in the core (paraxial and thin-lens forms are in `theories.approx.ray_optics`) |
| `core.optics.imaging` (new) | core, law | `LambertianPicture(radiance_fn or arrays, size_mm, spectrum)`; `image_planes(system, picture, z_screens, lams, rays_per_pixel, window, pixels, seed)` → spectral irradiance per plane, the flux balance, the per-plane sampling error (two half-samples); `free_space_planes(picture, z_list)` (the Lambertian kernel by FFT, its captured fraction); `etendue_irradiance(system, z_obj)` (the closed form, for checks); `to_xyz(planes, lams)` | radiometry of incoherent light (the picture's points are mutually incoherent, stated); validity as `rays` |
| `core.optics.pupil_psf` (new) | core, numerical solution | `pupil_field(system, lam, obj_point, image_point, n_grid)` (amplitude and OPD on the exit pupil's reference sphere); `psf(pupil, lam, plane_offsets, sampling)` (scalar Debye/Fresnel by FFT); `airy(...)`, `strehl(...)`; second method by `angular_spectrum.propagate_field` | scalar, small image-space NA (error ~NA², stated); isoplanatic within a stated field patch (checked by PSFs at the patch's edge) |
| `theories.models.eye` (new) | theories, model | `ArizonaEye(A, pupil_mm)` → a `rays.System` with the media's Cauchy dispersion; `NavarroEye(pupil_mm)` (A = 0 only); `accommodate(eye_fn, scene, lam, A_max)` (auto A by the retinal blur); `ConeMosaic(density_per_mm2)` (hexagonal, uniform), `sample(retinal_image)`; `visual_field(eye, retinal_image)` (traced chief rays → degrees, upright); `SOURCES` with each value's text | a model with population-mean parameters; conflicts: individual eyes differ (the Curcio range 100 000–324 000 /mm², the two models' LCA 10 % apart), no GRIN lens, no Stiles–Crawford effect, no age, no neural processing, no luminance-dependent pupil (recorded until sourced) |
| `theories.approx.ray_optics` (extended) | theories, approximation | `cardinal_points(system, lam)`; `thick_lens_f(n, R1, R2, t)`; `lensmaker_f(n, R1, R2)`; `image(system, lam, z_obj)` (paraxial); `seidel(system, lam, y_marginal, u_chief)` → S_I … S_V | first order and third order; conflicts: `core.optics.rays` (exact rays) |
| `theories.models.surface_scatter` (new, small) | theories, model | `tis_reflect(sigma_nm, lam_nm, theta)` (Harvey et al.), `tis_transmit(sigma_nm, n, lam_nm)` (the phase-screen analogue, derived) | smooth surfaces (σ ≪ λ), band-limited σ not known for a school lens: the value is illustrative, stated |

New refusal codes (`lfphys/codes.py`): `rays.edge_thickness` (a lens's edge thinner than 0.5 mm or negative),
`rays.radius_small` (|R| below the clear semi-diameter), `rays.overlap` (surfaces out of order), `rays.no_light` (no ray
of a field point passes), `imaging.window` (the window misses the image), `imaging.diffraction_limited` (§3.4),
`imaging.kernel_padding` (the free-space kernel captured < 0.99), `eye.accommodation_range` (A outside 0–10 D),
`eye.model_no_accommodation` (Navarro with A ≠ 0), `psf.sampling` (the pupil grid too coarse for the OPD's slope).

### 4.2 Why these layers

The tracer and the imaging are Snell's law, Fresnel's formulas and the radiance theorem applied exactly to real rays:
the core, with the error stated (the sampling of the pupil, measured; geometric optics' own limit, checked per point
by the Airy radius). The model eyes are fitted population models: `theories.models`, like `photodetector`. The thin
lens, the paraxial matrices and Seidel's sums are approximations of the core's law: `theories.approx`, as LAYERS.md
names paraxial optics. The core imports nothing from theories: the world compares them.

### 4.3 Data

No new glass data in EX3 (§9 (a)). The eyes' parameters live in `theories.models.eye.SOURCES` with the quoted text and
the source (the Arizona notes; Lian et al. Tables 1–2; the ZOSPy example's index table and its citation of
Escudero-Sanz & Navarro 1999; Curcio et al. 1990's abstract).

### 4.4 Tests (each against a closed form or a second method; tolerances well conditioned)

| test | reference | tolerance and why |
|---|---|---|
| paraxial limit of `rays` | `ray_optics` matrices: the intercept of rays at h = 10⁻³ × semi | 10⁻⁹ relative (the h² term at 10⁻⁶ relative × LSA coefficient) |
| thick and thin lens | Gullstrand's formula = matrices (*computed* 1.4·10⁻¹⁶); the lensmaker's thin f differs by the thickness term | 10⁻¹² relative; the thin-lens difference against its closed form (n − 1)²t/(nR₁R₂)·f to 10⁻¹² |
| spherical aberration | Seidel S_I: LSA(h)/(S_I h²/(2n′u′²)) → 1 as h → 0 (*computed* 1.000009 at h/semi = 0.01) | a fit of LSA = a h² + b h⁴ on h/semi ∈ [0.01, 0.1]: a against third order to 10⁻⁶ |
| coma, astigmatism, field curvature | Seidel S_II–S_IV at small field and aperture (Petzval radius −n f for a thin lens) | the same h² extrapolation |
| conics | a paraboloid mirror images an axial point at infinity perfectly; an ellipsoid's foci | 10⁻¹² of the focal length |
| Snell, TIR | a plane surface: the ray's angle against n₁ sin θ₁ = n₂ sin θ₂; the critical angle | 10⁻¹⁴ |
| a third-party tracer | rayoptics (BSD-3) or Optiland (MIT) in `lfphys/tests/external` (image `lfphys-ext`): real-ray intercepts of the six lenses of §2.4 at five heights and three wavelengths | 10⁻⁹ mm |
| Fresnel weights | `interfaces.fresnel` at the ray's angle (*computed* agreement 12 digits) | 10⁻¹² |
| étendue | traced on-axis E′/L against π sin²U T/m² with T at each ray's angle (the closed form extended by the run's own angles) | 10⁻³ relative at 1152 rays (*computed* 3.2·10⁻³ with the normal T only) |
| flux balance | the light behind the lens = the flux into the pupil × the weights; the sum over a plane = the sum over another plane | 10⁻¹² (a sum of the same rays) |
| free-space kernel | ∫ = π; a uniform disc's centre irradiance π L z²… closed form L π R²/(R² + z²) | 10⁻⁴ (the FFT grid) |
| the image, two methods | direct trace against the PSF sum (§3.4) on three set-ups | the measured interpolation error + both sampling errors, 3σ |
| sampling error | the two half-samples' difference against a 4× larger sample | the error estimate within a factor 1.5 |
| colour | 9 wavelengths against 31 for the default picture | ΔE (CIE76) ≤ 2 on lit pixels (an *estimate* to measure in E-L2; the tolerance is set then, with its reason) |
| wave PSF | Airy: first zero, encircled energy 0.838 at it; the defocus Strehl sinc²(πW₂₀/λ); FFT against `angular_spectrum` | 10⁻³ |
| Arizona eye | the published model: focus at A dioptres (*computed* within 0.8 %) — the test asserts the engine's values against the prototype's to 10⁻⁶ D and the design's intent within 1 % | as stated |
| Navarro eye | emmetropic at 543 nm with the tabulated indices (*computed* 1.4·10⁻⁵ mm) | 10⁻⁴ mm |
| cone mosaic | density from the lattice; Nyquist | 10⁻¹² |
| ghosts | a plane-parallel plate's ghost: its power R²(1 − R)² and position (closed form) | 10⁻¹² |

Every test is well conditioned: no check compares a quantity with itself or with the distribution it was drawn from
(the sampling error is checked against an independent larger sample, not against its own halves only); no tolerance
sits at an ulp of a difference of nearly equal numbers (the LSA at small h is computed as a difference of intercepts at
10⁻⁵ relative and fitted over a range, not read at one point).

---

## 5. The view and the framework

### 5.1 The 2-D view (default)

Left to right at the bench's scale: the picture (its image as a texture on its edge-on frame and, above it, the
picture itself), the computed meridional rays (9 per chosen point, coloured by wavelength when the light is white),
the lenses in section (their true shapes from R₁, R₂, t, D), the iris, the focal points and principal planes (overlay),
the ghost marks of the thin-lens and paraxial images (overlay), the screen at the slider's position; to the right, the
large image of the screen at that position in its fixed 60 × 60 mm window, with its distance and its light. Below:
the strip of thumbnails, the selected one framed, the slider. Readouts under the image. On a phone (390 px): the bench
on top (scrolling sideways is not allowed: the bench is scaled to the width, the picture's distance compressed by a
broken axis mark when d > 500 mm, labelled), the large image under it, the strip as a horizontal row of thumbnails
with the slider (touch targets ≥ 44 px: at 31 positions the strip scrolls within its own row, the slider not), the
controls below (sticky view as RULES §10).

### 5.2 The 3-D view

The shared environment (`player/js/env3d.js`, `scene3d.js`): the picture as a panel with its texture, the lenses as
lathed solids (translucent, their edges drawn), the iris, the screen as a panel carrying the computed image at the
slider's position, ray bundles from up to five chosen points of the picture (24 skew rays each, from the run: their
polylines are part of the point, about 2 kB), the eye as a solid with its rays to the retina. Every element is a layer
that can be switched off (RULES 2.10). The images are the same as the 2-D view's; no slice planes are offered (the
screen is the one plane, `planes.max = 0`).

### 5.3 Framework changes (step F-L, small)

* **F-L1 — frames that are positions, not times.** A screen declares `time: "axis"` with `axis: {label: T, unit: "mm",
  measurable: "screen_z"}`: the point's frames are the screen's positions, the time bar becomes the strip's slider
  («screen at 147 mm»), «▶ Launch» and the speed are hidden, the frames are not played; `site/atlas.py` keeps every
  frame (no stop rule: `stop: {frames: "all"}`); Lab work's instruments read at the cursor as now (the screen's
  position by `bench_scale` reading `screen_z`, the image's height by `screen_ruler` reading `image_height`). The strip
  of thumbnails is the view's own (it draws every frame's image small). Registry checks: an `axis` screen declares no
  `fps`, `frame_dt`, `speed` or event stop.
* **F-L2 — a view switch.** A view may declare `modes: ["2d", "3d"]`; the top bar shows «2D | 3D»; the choice is a view
  state (not a control, not in the atlas key), kept in the address (`&view=3d`) and across points.
* **F-L3 — images in a point.** An image blob type `image/rgb6` (6 bits per channel, packed, gzip) with its window in
  physical units, quantised by `headless.Packer`; the pool dedups identical images (the strip's planes before the
  lens are the same for every lens).

---

## 6. Atlases and budgets (12 MB per world as the target)

**Measured** (`s36_image_budget.txt`; the default bench, the iris at 10 mm, 1152 jittered rays per pixel per
wavelength, one exposure for the whole strip, gzip level 9): a screen's image of 128² RGB is 6.9 kB at 8 bits (16.7 kB
the largest, at the sharp image), 3.7 kB at 6 bits; 96² at 6 bits 2.49 kB (5.20 kB the largest); 64² (2 × 2 binned)
at 6 bits 1.05 kB. One blob for the whole strip compresses no better than separate images (251 against 253 kB), so
images stay separate (the pool can share them). The strip's planes need different resolutions: near the image the
detail is 0.1 mm, far from it the blur is millimetres. **Decision**: each plane's pixel follows its own computed blur
(the engine reports the RMS spot of the central field point per plane): 128² over 60 mm (0.47 mm pixels) for the
three planes nearest the smallest blur, 96² where the RMS blur is below 1.5 mm, 64² beyond; the view shows every
plane in the same physical window (a coarser plane is drawn with larger pixels, never smoothed; the pixel size is in
the image's corner). A strip of 31 planes then costs about 3 × 3.7 + 8 × 2.5 + 20 × 1.05 ≈ 52 kB (*estimate* from the
measured sizes), plus about 6 kB of rays, readouts and checks per point.

| atlas | points | per point | size | CPU (prototype rate) |
|---|---|---|---|---|
| Explore «Lens and screen» (= Lab parts 1, 2b, 3 by F9) | 108 | ~58 kB | ~6.3 MB (the 8 planes before the lens shared by the pool across lenses and irises: −0.4 MB) → ~5.9 MB | 108 × 42–130 s ≈ 1.3–3.9 h |
| Explore «The eye» | 150 | two 128² images (retina, visual field; ~3.7 kB each) + the eye's rays and readouts ~3 kB | ~1.6 MB | each point a wave PSF per wavelength at 9 field patches; *estimate* 20 s → 0.8 h |
| Lab part 2a `far` | 12 | 41 planes, 0.5 mm near the image, mostly 96²–128² (~3 kB) | ~1.5 MB | 12 × 60–180 s |
| Lab part 4 `glasses` | 80 | two 128² images + readouts | ~0.7 MB | 80 × 20 s |
| Watch `flash` (30 s) | 600 frames | the 37 planes' images once (~0.14 MB at 6 bits) and each plane's arrival-time map (uint16 per pixel, ~0.1 MB), the rays' front per frame (~0.2 kB) | ~0.4 MB | one set-up |
| Watch `magnifier` (20 s) | 400 frames | two images and the rays | ~0.1 MB | — |
| **s36_lenses** | | | **~10.2 MB** (target 12) | ~3–6 h for a full build |

Why the green filter is not an Explore control: it doubles the largest atlas (+5.9 MB, the world 16 MB) to show what
Lab part 2a shows on 12 points. The 5 mm iris stays: it is the one set-up where the image is sharp at full field and the
brightness falls to 4 % (*computed*: 0.0400 of the open lens's light). The flash's frames carry no images: the view
shows each plane's image where the light has arrived, from the run's arrival-time map of that plane (the earliest
group-delay arrival per pixel); this is the recording's data, not the view's computation (RULES §2.1), and the
recorder checks that the map's arrivals match the rays' group paths.

---

## 7. What stays an idealisation (stated in the drawer and in STATUS)

| item | size, where computed | why it stays |
|---|---|---|
| the lamp's spectrum a black body at 2856 K, the picture's filters three smooth curves | — | the transparency is the bench's own object; its spectra are stated as definitions, not measured filters |
| the picture Lambertian (a diffuser behind it) | — | a real diffuser's angular profile is not in the engine |
| the green filter a Gaussian band 535 ± 15 nm | — | no measured filter curve in the engine; recorded |
| air n = 1 (SCHOTT's indices are relative to air) | 2.7·10⁻⁴ of n | the convention of the data |
| nine wavelengths | the colour error against 31, measured in E-L2 | cost; stated with its measured ΔE |
| the polarisation as T_s, T_p products (exact meridionally) | skew-ray difference measured in E-L1 | stated |
| uncoated lenses | — | coatings' data would be invented |
| ghosts beyond two reflections | ≤ R⁴ ≈ 3·10⁻⁶ | below the display |
| micro-roughness scatter shown as a value, not rendered | 1.4·10⁻⁴ per surface for σ = 2 nm (σ assumed) | the school lens's σ is not known |
| bulk scatter, dust, fingerprints, the mount's reflections | not modelled | no data |
| the screen a perfect Lambertian diffuser, viewed head-on | — | what «the screen shows» is its irradiance |
| geometric images on the bench | Airy radius / pixel checked per point | diffraction negligible there (§3.4) |
| the eye: population-mean models (Arizona with Cauchy dispersion; Navarro at A = 0); no GRIN lens, no Stiles–Crawford effect, no tilt or decentration | the two models' LCA 10 % apart | individual eyes differ more than the models |
| the pupil and the accommodation amplitude as controls (no luminance or age model) | — | Watson & Yellott 2012 and an age model not obtained; recorded |
| a uniform foveal cone mosaic over ≤ 9°, no neural processing, no cone fundamentals | density 10× lower 1 mm off centre (Curcio) | sources for the profile and the fundamentals to be read; stated on the panel |
| axial myopia by length (part 4) | — | the textbook model of myopia, not a published myopic eye |

## 8. Implementation plan

Steps, owners and their files (no step edits another's files); costs in agent-days (one agent, one working day).

| step | owner, files | content | cost | depends on |
|---|---|---|---|---|
| **E-L1** | `lfphys/lfphys/core/optics/rays.py`, `lfphys/lfphys/theories/approx/ray_optics.py`, `lfphys/tests/test_rays.py`, `test_ray_optics.py`, `lfphys/tests/external/test_rays_external.py`, codes in `lfphys/lfphys/codes.py` (lines it adds), locales' new msgids | the tracer (3-D, quadrics, apertures, TIR, Fresnel s/p, bulk, optical and group paths, ghost paths, meridional fans), cardinal points, thick and thin lens, Seidel sums; tests of §4.4 rows 1–8, 17 | 3.5 | — |
| **E-L2** | `core/optics/imaging.py`, `core/optics/pupil_psf.py`, `theories/models/surface_scatter.py`, their tests | radiometric imaging (direct trace and PSF sum), free-space kernel, the sampling error, colour; the wave PSF with its second method | 4 | E-L1's API (stub agreed on day 1) |
| **E-L3** | `theories/models/eye.py`, its tests, the eyes' `SOURCES` | Arizona and Navarro eyes, auto accommodation, cone mosaic, visual field; re-read the eye sources; try again for Watson & Yellott 2012 and Navarro 1985 | 2.5 | E-L1 |
| **F-L** | `visualizations/server/lfviz/registry.py` (axis screens), `headless.py` (`image/rgb6`, frames "all"), `site/atlas.py`, `player/js/explore.js`, `demo.js`, `lab.js` (the axis cursor), `player/js/env3d.js` hooks for a view switch, the player's locales, `RULES.md` §10, browser tests | F-L1 … F-L3 (§5.3) with a toy world `s97_axis_toy` | 2.5 | — |
| **W-S36a** | `visualizations/s36_lenses/**` | the world: schema, presets, the bench and strip, the 2-D view, Explore «Lens and screen», Watch `flash`, checks, README EN/RU | 3 | E-L1, E-L2, F-L |
| **W-S36b** | `visualizations/s36_lenses/**` (after W-S36a) | Explore «The eye», the 3-D view, Lab work's four parts, task sheet EN/RU, variants, `test_s36_screens.py` (every way of §2.5 against the built atlas, on seeds 1–4) | 3 | W-S36a, E-L3 |
| **I** | integration: `planned.json`, catalogue, site build, budgets, `STATUS.md`, `lfphys/LAYERS.md` §3, `README`s, `PLAN.md` | registration everywhere, the recordings and atlases built, sizes measured | 1 | all |
| **R-L-E** | `reviews/2026-xx-xx_EX3L_engine/` (another agent) | review of E-L1–E-L3 only | 1 | E-L* |
| **R-L-W** | `reviews/2026-xx-xx_EX3L_world/` (another agent) | review of F-L and S36 only (the ways, the budgets, the texts) | 1 | W-S36b |
| processing | the authors of each part | finding by finding, `RESPONSE.md` | 1 | reviews |

**About 22.5 agent-days** in all (engine 10, framework 2.5, world 6, integration 1, reviews and their processing 3).
**A usable first part early**: E-L1 → E-L2 (and F-L in parallel) → W-S36a gives the bench with the strip, the 2-D view,
Explore «Lens and screen» and Watch after about 10.5 agent-days of work on the critical path (E-L1 3.5 + E-L2 4 +
W-S36a 3, F-L alongside); the eye, 3-D and Lab work follow. The engine's review R-L-E can start when E-L3 ends, while
W-S36b is built.

## 9. Decisions made on the owner's standard, and three items for the owner

Decided here on «strict real physics, nothing drawn» (no owner's choice needed): exact real rays, not the thin-lens
formula, with the school's law beside it; real SCHOTT glasses with their dispersion and absorption; radiometric
brightness; Fresnel losses on every ray and the ghost traced; the scattering decided as §3.5; diffraction checked per
point and computed where it matters (the eye); a published accommodating model eye with a second model; the pupil,
the accommodation and the age as controls until their sources are read; one world with Explore screens and a 2-D/3-D
view switch rather than two worlds (the owner allowed either; one world keeps the strip and the eye on one bench);
Watch only for the light's travel (the only part that develops in time).

**For the owner** (each with my recommendation):

(a) **The materials offered.** The engine has N-BK7, N-F2, N-SF11 and fused silica with checked data; school lenses are
often acrylic (PMMA). *Recommended*: offer the four now; add PMMA (and water, for a «water lens» demonstration) only
after a measured dispersion source is read and checked like `materials_2026-11-18.md` (half an agent-day in E-L2).

(b) **A free refractive index.** The owner's words list «тип материала и показатель преломления»: in a real lens the
index is the material's and varies with the wavelength. *Recommended*: at school the index is chosen through the
material (the drawer shows n_d and n at every wavelength); in the live mode on a server an «ideal material» with a
chosen n and no dispersion is offered as a named idealisation, flagged in the top bar like modified physics — never on
the public site.

(c) **A university world.** *Recommended*: a planned item **U45 «Real lenses: aberrations, ray fans, spot diagrams and
the MTF; the eye's optics»** on the same engine (Seidel against real rays, the aplanatic meniscus, an achromatic
doublet from the two glasses, the eye's off-axis aberrations against the measured ones), in a later batch; S36 stays
school only (`AGENTS.md` rule 14: one audience per world).

---

## 10. Notes after the implementation (2026-12-05)

Written after the steps E-L1, E-L2, E-L3, E-L4, F-L, W-S36a and W-S36b (2026-11-29 … 2026-12-05); the text above is kept
as it was, except where a number is marked here. The open items are in `STATUS.md` V55 (S36's and the lens
engine's), the remainder in `lfphys/PLAN.md` §4 («after EX3»).

**The owner's answers.** On 2026-12-04 the owner answered §9 (b) («2. да, так подходит», `AGENTS.md` §1): the glass
is chosen from a wide catalogue of real glasses, and a **model glass** of free n_d and ν_d is offered as a stated
idealisation. A step E-L4, not in §8's plan, built it: ten more SCHOTT glasses (fourteen lens glasses with fused silica
and the three of EX2) and `rays.ModelGlass`, whose dispersion is Buchdahl's quadratic formula through n_d and ν_d with
P_g,F on SCHOTT's normal line (R. I. Mercado, US patent 4,765,727; SCHOTT TIE-29), always normal within its box
(1.30 ≤ n_d ≤ 2.20, 10 ≤ ν_d ≤ 100) and `idealised = True`, so that S36 lists a model-glass lens among the header's
approximations. The model glass with a real glass's own n_d, ν_d and ΔP_g,F lies within 2·10⁻⁵ (N-BK7) … 3·10⁻⁴
(N-SF66) of SCHOTT's formula over 400–700 nm; as a normal glass (ΔP_g,F = 0) within 4.3·10⁻⁵ … 4.3·10⁻³; a delivered
melt lies within ±1·10⁻⁴ … ±5·10⁻⁴ of the catalogue (TIE-29, Table 3). So §9 (b)'s «ideal material without dispersion»
is superseded: dispersion is always there. §9 (a): PMMA and water were not added (no measured dispersion source was
read in EX3). §9 (c): the university world of real lenses is recorded in `lfphys/PLAN.md` §4; its proposed id **U45 is now
taken** by `u45_power_electronics` (the electricity design, the same day), so it needs another id when it is planned.

**What was built against §8.**

| step | built | deviation, with its reason |
|---|---|---|
| E-L1 | `core.optics.rays` (the tracer: quadrics, apertures, TIR, the Fresnel factors with the polarisation exact or as the s/p mean, the bulk, optical and group paths, two-reflection ghosts, aiming, meridional fans), `theories.approx.ray_optics` (cardinal points, thick and thin lens, the aperture stop, Seidel's five sums and their transverse aberrations); 31 + 12 tests; Optiland 0.6.3 (MIT) as the external tracer | the external test is `lfphys/tests/external/test_ext_rays_optiland.py` (the folder's `test_ext_*` convention; §8's `test_rays_external.py` would not be ignored by the main suite); rayoptics 0.9.10 does not install on Python 3.11, its 0.9.8 `parax/thirdorder.py` (BSD-3) only read to cross-check the Seidel forms; the ghost row of §4.4 is E-L1's (row 17, the Navarro eye, is E-L3's) |
| E-L2 | `core.optics.imaging`, `core.optics.pupil_psf`, `theories.models.surface_scatter`; 39 tests | the free-space kernel by the exact view factor of each pixel (a linear convolution of a finite picture loses nothing: §6's «captured fraction» and its code `imaging.kernel_padding` were not needed); object pixels sampled over their area and the sampling error from two independent half-samples; the cost 2–5 times §3.4's (on a loaded host) |
| E-L3 | `theories.models.eye`; 28 tests | Watson & Yellott 2012 and Navarro et al. 1985 were obtained: the pupil is Watson & Yellott's unified formula (the entrance pupil; §7's «pupil as a control until read» closed), the Navarro eye accommodates by the 1985 tables (three misprints of the printed paper fixed by its own consistency checks, stated in the module) |
| E-L4 (added) | the glass catalogue and the model glass (above); 172 tests in `test_glasses.py` | — |
| F-L | axis screens, the view switch «2D \| 3D», `rgb6` images; the toy `s97_axis_toy` | one 6-bit code per byte, not «packed» (§5.3): gzip compresses it better (packed is 15–56 % larger); §6's sizes were measured one code per byte and stand [error in earlier, wording]; `MODES` as an exported literal of the view, not `modes` in the header |
| W-S36a | `s36_lenses`: Watch `flash`, Explore «Lens and screen» (108 points), the 2-D view, the glass catalogue and the model glass in the live mode | below |
| W-S36b | Explore «The eye» (30 points), the 3-D view, Lab work «Lenses» (four parts, five steps), the task sheet with four variants | below |

**Deviations of the world, each with its reason.**

- **The strip** (§2.2): 1 mm within ±6 mm of the run's **smallest blur** plus the paraxial image ±1 mm when it lies
  outside, not ±8 mm of the paraxial image: the two are 2–20 mm apart for the default and the plano-convex lenses, and
  the detail is at the smallest blur [error in earlier, minor]; 6–9 positions before the lenses and 11–28 behind (2129
  and 846 over the 108 points), not 8 and 23.
- **Two exposures per strip** (§3.3, §6: one): the picture's light 2 mm before the lens is about 10³ times the image's
  at an iris of 10 mm (768 mlm against 0.807 mlm), so one exposure left the images black [error in earlier].
- **The pixel ladder** (§6): 128² below 0.5 mm RMS, 96² below 1.5 mm, 64² beyond, then 48² … 16² while the sampling error
  exceeds 3 % (a lens without a real image spreads its light over and past the window at the far planes).
- **The diffraction check** (§3.4) is made against the finest pixel shown and only for a real image: E-L2's refusal on
  the 0.156 mm binning grid refused two-lens set-ups with no real image, whose «Airy radius» has no focus [error in
  earlier].
- **Explore «The eye»**: 30 points (scene 5 × pupil 3 × light 2), the accommodation an **axis** (0 … 10 D by 1 D and the
  sharpest value the run finds), not a control of five values (150 points): the student slides the eye's focus on one
  set-up and sees the retinal image sharpen and blur.
- **Lab part 4 `glasses`**: 16 points (eye length 4 × pupil 2 × accommodation 2), the spectacle lens an **axis** of five
  lenses (80 points in §2.5); the retina blur reads to 0.1 µm.
- **The green filter** is a Lab part 2a control (a Gaussian band of 30 nm FWHM at 535 nm, an idealisation as §7 says),
  with its own wavelength samples; not an Explore control (as §6 decided).
- **`power_meter`** (§2.5) is the readout «Light on the screen» of Explore and Lab work, not an instrument of a step.
- **The 3-D view** draws the lenses, the iris, the picture, the screen with its image and the meridional rays, and the
  eye as its surfaces' profiles at eight azimuths; **no skew ray bundles** (§5.2's 24 skew rays from up to five points):
  only the meridional fans are computed per point.
- **Not built**: «More recordings» `magnifier` (§2.3: the eye in the flash's time machinery); other pictures (§2.1: the
  chart only); the ghost's path in the 2-D view (its share is in the drawer). The ghost is in every screen's light but
  below one level of a 6-bit image (1.8·10⁻³ of the image), so §0 item 5's «visible with the exposure raised» cannot
  happen with `rgb6`.
- **The retinal image** is isoplanatic (the PSF of the picture's centre for every point) and its **power per wavelength
  is the quadrature of the point's cone** (`imaging.etendue_irradiance`); the wave PSF on the 64² pupil grid gives only
  its shape: the grid's own power was 3–10 % off through a front lens [error in earlier] (the pupil's edge seen through
  the magnifier sampled by few cells: 32² → 384² gives 9.7, 3.0, 1.4, 0.3, 0.04 %). A check `point_light` (2 %) compares
  the wave PSF's power on a 384² grid with the quadrature: within 0.6 % on every scene and pupil, 0.21 % on the
  spectacles' points.

**The engine's numbers against §1–§7** (E-L1 … E-L3; each asserted in the tests).

| design | design's value | engine | status |
|---|---|---|---|
| §1 EFL, BFL, FFL, H, H′ of six lenses; Gullstrand against the matrices | 98.086004 …; 1.4·10⁻¹⁶ | the same to the printed digits | [useful] |
| §2 the «Fresnel × bulk» column (h 0.25, 12.5, 18.75, 25 mm) | 0.91591, 0.91613, 0.91617, 0.91551 | 0.91591, 0.91614, 0.91618, 0.91558 | [error in earlier] the prototype multiplied the per-surface unpolarised T; the path's value is larger by (T_s1 − T_p1)(T_s2 − T_p2)/4·τ, 6.3·10⁻⁵ at the rim |
| the prototype's root choice | the root nearest the start | the vertex sheet's root | [error in earlier] latent: a concave surface met from outside its sphere hit its far sheet; no design number used such a ray |
| §3.1 skew-ray polarisation (to be measured) | — | the exact path against the s/p mean ≤ 4.1·10⁻⁵ (4.5·10⁻⁵ relative), the mean never below the exact | [useful] |
| Seidel's sums against exact rays | S_I only | all five to ≤ 5·10⁻¹⁰ | [useful] |
| Optiland 0.6.3 (budget 10⁻⁹ mm) | — | 720 rows, the largest difference 2.3·10⁻¹³ mm | [useful] |
| §9's «blur inside f» (the picture at 60 mm) | 49.59 / 21.15 mm at 6 mm from the middle | narrowest at the back vertex: 49.15 / 20.88 mm at 4 mm (the prototype's scan began 2 mm behind the vertex) | [error in earlier] minor |
| §3.3 traced on-axis E′/L, d 300 mm | 0.083851 sr | 0.083476 sr (= the quadrature with each ray's weight to 4·10⁻⁶) | [error in earlier] the prototype's unjittered grid counted the partly vignetted ring at 24.9 mm whole (+0.45 %) |
| §3.3 «traced 0.32 % above the closed form: oblique Fresnel and bulk» | +0.32 % | 0.13 % below the Fresnel-only closed form; +0.037 % above it with the axial ray's full weight | [error in earlier] sign and cause |
| §3.3 off axis at 30 mm «0.9746, cos⁴ 0.9803, the rest vignetting» | 0.9746 | 0.98032 = cos⁴: no vignetting at 30 mm | [error in earlier] the same sampling artefact |
| §3.4 Airy radius, full / a = 5 mm | 2.1 / 10.6 µm | 1.90 / 10.32 µm (exact marginal rays) | [neutral] |
| §3.4 sampling error at 1152 rays (80 / 145 / 260 mm) | 0.69 / 0.06 / 2.0 % | 1.7 / 0.33 / 4.4 % at 128²: each pixel's area sampled and two independent halves | [weakens] the far planes need coarser pixels, as built |
| §3.5 TIS in transmission, «derived, not quoted» | 1.4·10⁻⁴ | published: Simonsen et al., PRA 79, 063813 (2009), eqs. (7), (18a), (19c), (20): 1.4035·10⁻⁴ | [useful] |
| §3.7 the spectacle lenses at 12 mm | −1.33, −2.57, −3.72 D | F/(1 + dF): −1.377, −2.737, −4.085 D | [error in earlier] |
| §3.7, §0 item 7 «chromatic difference of focus 1.42 and 1.58 D» | 1.42 / 1.58 D | those are differences of power; of refraction 1.062 (Arizona) and 1.189 / 1.177 D (Navarro, table / Herzberger) | [error in earlier] label |
| the iris of the Navarro eye | 0.5 mm before the lens | at the lens's anterior vertex (Escudero-Sanz & Navarro 1999, Table 1): entrance pupil 3.040, exit pupil −3.918 mm (the paper's 3.04, −3.92) | [error in earlier] |
| the Arizona eye sees at A = 0 … 10 D; its power at A = 0 and 10 D | 0.007 … 10.080 D; 60.62 / 72.33 D | identical | [useful] |
| §2.4 through the magnifier at 80 mm: A and the image | 2.41 D, 7.906 mm (the 40 mm picture) | 2.408 D paraxial at the d line; on the atlas the sharpest accommodation at 555 nm is 2.10 D and the «F» (24 mm) covers 4.70 mm (×3.04 against 1.55 mm at 250 mm) | [neutral] other quantities, consistent |

**The ways of Lab work on the built atlases** (`visualizations/s36_lenses/tests/test_s36_lab.py`; the design's paraxial
predictions in brackets): part 2a way 1, f = d′ at 1 m, +9.9 mm (+12.0, from the middle), ways 2 at 3 and 5 m +3.9 and
+1.9 mm (+4.6, +3.3); the lens formula within 1 mm of the EFL 98.09 mm; with the iris open the sharpest image 6–8 mm
before the paraxial one (7.4) and f by the formula 5–6 mm short; with the iris at 10 mm within 2 mm of it (−1.10); the
green filter's blur smaller than white light's at every distance. Part 2b: f within 2 % of the EFL (0.7–0.9 % long),
slope −0.991. Part 3: the slope within 3 % of 1 (1.004); against d/d′ no line. Part 4: the sharpest lenses 0, −1, −3,
−4 D for eyes longer by 0, 0.5, 1.0, 1.5 mm (the computed correcting lenses 0.03, −1.34, −2.71, −4.06 D at 555 nm and
5 m), about −2.8 D/mm (§2.5: −2.59 D/mm, paraxial over 0–1.5 mm); with the accommodation free a lens one step stronger
is as sharp; with a 5 mm pupil a lens one step off blurs more. Every way gives its stated outcome; the lab has no random
draw, so seeds 2–4 give the same.

**Sizes and cost** (§6 against the final private build of 2026-12-05; the rebuild of 2026-12-06 after the reviews: the world 7.28 MB, «The eye» 1.60 MB with its largest point 127 kB, now under the 150 kB target, `lab.glasses` 0.80 MB, the rest unchanged): the world 8.05 MB (≈ 10.2): `flash` 0.19 MB
(≈ 0.4), Explore «Lens and screen» 4.53 MB (≈ 5.9), «The eye» 1.75 MB (≈ 1.6; two points of 160 and 158 kB over the
150 kB target, accepted: `visualizations/RULES.md` §10 «Budgets»), `lab.far` 0.16 MB (≈ 1.5), `lab.glasses`
1.42 MB (≈ 0.7); 0 refused. CPU 116 s a point of the strip at 1152 rays on four threads (§6: 42–130 s on the
prototype), the whole build about 1.5 h of wall time on six cores; a live point needed more than the live point's
former CPU limit of 120 s, which is now the atlas's own (3 × the measured CPU per point: 356 s for the strip, 131 s for
the eye; step I-F, `STATUS.md` V55 (p)).

**After the review EX3-optics (2026-12-06).** R-L-E and R-L-W were made as one internal review of the optics part of
the EX3 commit 7eaa6d6 (the lens engine E-L1 … E-L4, F-L and S36), processed by another agent
(`reviews/archive/2026-12-06_internal_EX3-optics/RESPONSE.md`): nine findings, all fixed. What changes against the
notes above and the built atlases (each S36 atlas is rebuilt by the integrator; the engine's change re-keys every
world):

| item | before | after | status |
|---|---|---|---|
| rays leaving the last surface backwards (D_z ≤ 0; a ball-like lens, a point far off the axis) | carried «forward» onto the screens behind (a centroid moved by metres; 7·10⁻³ of a point's light in the review's case) | reach no screen (`imaging`, as `Rays.to_plane`), not counted in `flux_out` | [error in earlier] |
| the retinal image's light (Lab work part 4) | the PSF's light outside the image's window put back into it: ×1.14 … ×3.3 too bright | absolute: that light leaves the window, the light of points outside blurring into it is counted | [error in earlier] |
| the wave PSF through a front lens (the magnifier, a spectacle lens) | the entrance grid over the front lens's whole aperture: about ten entrance rays across the eye's pupil, most nodes of the 64² pupil empty, 12–14 % of the light within 20 µm of the point | the grid redrawn over the light that passes: 96–98 % within 20 µm, as without a front lens (every scene with a front lens; measured on the magnifier at 80 mm and a −4 D spectacle lens) | [error in earlier], found while processing F2 |
| the exact rays' PSF of a strongly defocused point | one grid of 4608 rays: 60 … 1114 reach the retina | grids added until 8000 reach it, launched over the light that passes (a disc redrawn round the rays of a first grid that reach the retina): its power the quadrature's to 6·10⁻⁴, its rms and window share those of 200 000 rays over the whole disc to 3·10⁻⁴ and 0.002 | [error in earlier], found while processing F2 |
| «Light on the screen's central 5 mm» | the pixels whose centres lie in the disc, whole: +1.0 % (384²), +3.5 % (96², 192²), +7.4 % (64²) of π r² for a uniform light, a 4 % jump at 20 mm | each pixel by its exact area in the disc: π r² at every resolution | [error in earlier] |
| the live spectacle lens −10 … +10 D | 2 mm thick, refused above +3.5 D by an unhinted error; called «plano-concave» at every power | a plus lens thickened to a 1 mm edge (+10 D: 5.03 mm; a stated rule), named by its sign, the scene built in `check_params` | [error in earlier] |
| the Arizona eye at 7.5–8 mm with «auto» | the scan reached an accommodation the model refuses (from 9.6 / 9.2 D) and the run failed | `eye.accommodation_limit`: the scan and the paraxial reference stay within the range, said in the drawer; the frames 0 … 10 D refused for such a pupil | [error in earlier] |
| the «airy» and «ghost» notes under the green filter | «at 680 nm»; the ghost at 535 nm against R² at 560 nm | the light's longest wavelength (571 nm); R² at the ghost's own wavelength | [error in earlier] text |
| «Height of the «F» on the screen» before the lens | the constant 24.0 without a word | the same value, stated in the drawer as the picture's own height (the light of a point spreads symmetrically about it) | [neutral] |

**The cost of these fixes** (measured 2026-12-06, one point at a time on an otherwise idle container, 4 CPUs). The
strip is unchanged: one wavelength's trace 3.14 s before and after, Explore «Lens and screen» point 0 99.5 s of CPU
before and 91.6 s after, `lab.far` point 2 182 s and 130 s. The 119 → 576 s a point of the integrator's re-record of
2026-12-06 was the host's load, not the code: two identical points run at once took about 204 s of CPU each against
about 95 s alone. The eye is dearer: the fuller pupil of `pupil_field` (about 3 000 aimed nodes instead of about 450)
costs 5–13 s a point, needed for the accuracy; the rays' PSF first launched its rays over the whole front lens (about
1.4·10⁶ a kernel through the magnifier), now over the light that passes. Points before → after the fixes, then with
the launch over the passing light: «The eye» magnifier 48.4 → 146.5 → 57.4 s, direct 43.3 → 54.2 → 39.7 s; `lab.glasses`
19.6 → 44.3 → 22.9 s and 18.5 → 44.4 → 22.0 s; the readouts and checks identical, the retinal images within their
sampling noise (the redrawn launch's own images 0.1–0.5 % apart between samples, the earlier launch's 0.4–2 %).

**Reviews.** The optics part of EX3 (R-L-E and R-L-W of §8) was reviewed on 2026-12-06 and processed the same day
(above).

## Appendix A. Computations made for this design (2026-11-29)

All in `explore_EX3_lenses_2026-11-29/` (SPDX lines; run as each script's docstring says; outputs beside them):

| script | output | what it computes | used in |
|---|---|---|---|
| `lenstrace.py` | — | the prototype tracer: quadric surfaces, 3-D Snell, apertures, Fresnel (vectorised, checked against the engine), bulk absorption, paraxial matrices by `theories.approx.ray_optics`, Seidel's S_I | all |
| `s36_design_numbers.py` | `s36_design_numbers.txt` | §1 paraxial against Gullstrand's and the thin-lens formula (six lenses); §2 LSA against third order; §3 chromatic focal shifts; §4 Fresnel and ghosts; §5 the lab's numbers (the far object, the lens formula from the middle, the best focus by three criteria with the iris, the blur against defocus, the Airy radius, the irradiance against the étendue); §6 the Arizona eye's accommodation and LCA, the Navarro eye; §7 field curvature, distortion, lateral colour; §8 the eye behind a magnifier and at an aerial image, the cone mosaic's Nyquist; §9 the group index and the flash's delays, the blur inside f, the iris's flux, f from d d′/(d + d′); §10 axially longer eyes and their correcting lenses | §0, §2, §3 |
| `s36_image_budget.py` | `s36_image_budget.txt` | the strip rendered by forward tracing of a 128² spectral picture (9 wavelengths, 288 and 1152 jittered rays per pixel), the CPU time, the sampling error by two independent samples, the image sizes (128² and 96², 8 and 6 bits, separate and as one blob, 64² binned), the strip's light and peak irradiance, the free-space kernel before the lens | §0, §3.3, §3.4, §6 |

The prototype is not engine code; E-L1 and E-L2 reimplement it with the tests of §4.4, and their results replace
these numbers where they differ (every such difference is reported as [error in earlier] in the notes after the
implementation).

## Appendix B. Sources checked for this design

Downloaded and read (the list with URLs and sha256 prefixes: `explore_EX3_lenses_2026-11-29/sources_checked.txt`; no
PDF is kept in the repository):

* PhET «Geometric Optics», `doc/model.md` and `doc/implementation-notes.md`; PhET «Bending Light», `doc/model.md`
  (GitHub, phetsims) — quoted in §1.
* Ray Optics Simulation, README (GitHub ricktu288/ray-optics; Apache-2.0) — §1.
* B. Ciechanowski, «Cameras and Lenses» (ciechanow.ski, 2020) — §1.
* Lian, MacKenzie, Brainard, Cottaris & Wandell, «Ray tracing 3D spectral scenes through human optics models»,
  bioRxiv 589234 (2019), Appendix Tables 1–3 — the Navarro (1999), Arizona and Le Grand eyes' geometry (§3.7).
* ZOSPy documentation, example «Creating the Escudero-Sanz eye model with ZOSPy» — the Navarro 1999 eye's indices at
  four wavelengths and its geometry, citing Escudero-Sanz & Navarro, JOSA A 16, 1881 (1999) (§3.7).
* J. Schwiegerling, University of Arizona course notes `Class02_08.pdf` — the Arizona eye model with its accommodation
  formulas (quoted in §3.7: «Rant = 12.0 – 0.4A», «Kant = -7.518749 + 1.285720A», «Rpost = -5.224557 + 0.2A»,
  «Kpost = -1.353971 – 0.431762A», «taq = 2.97 – 0.04A», «tlens = 3.767 + 0.04A», «nlens = 1.42 + 0.00256A –
  0.00022A2»; the media's n and Abbe numbers 1.377/57.1, 1.337/61.3, 51.9, 1.336/61.1).
* Curcio, Sloan, Kalina & Hendrickson, «Human photoreceptor topography», J. Comp. Neurol. 292, 497 (1990): the
  abstract (NCBI E-utilities) — the peak foveal cone density (§3.7).
* Harvey, Schröder, Choi & Duparré, «Total integrated scatter from surfaces with arbitrary roughness, correlation
  widths, and incident angles» (CREOL publication 5412) — TIS eqs. (1)–(6) (§3.5).
* PyPI metadata of rayoptics (0.9.10, BSD 3 Clause) and optiland (0.6.3, MIT) — the comparison libraries' licences
  (§4.4; the licence files themselves are read again before E-L1 installs either in `lfphys-ext`).
* In the repository: `lfphys/sources/materials_2026-11-18.md` (the SCHOTT data), `audiences_2026-11-12_plan.md` row S36
  (the ФРП's items), `visualizations/planned.json` (S36).

Not obtained (no value is taken from them; recorded for E-L3): Navarro, Santamaría & Bescós, JOSA A 2, 1273 (1985) —
the accommodation formulas of the Navarro eye; Escudero-Sanz & Navarro (1999) itself (read through the two secondary
sources above); Watson & Yellott, J. Vision 12(10):12 (2012), the unified pupil formula; Atchison & Smith, «Optics of
the Human Eye» (2nd ed., 2023; not open access); the Thorlabs and Edmund Optics lens pages (no catalogue lens is used:
the bench's lenses are defined by their radii, thickness and glass); an age model of the accommodation amplitude;
intraocular straylight (the CIE glare formula); cone fundamentals.
