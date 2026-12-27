# s34 — Mirrors: the law of reflection, plane and curved mirrors

**English** | [Русский](README.ru.md)

A school demonstration and laboratory work (grade 9: «Отражение света. Плоское зеркало. Закон отражения света.», the
demonstration «Получение изображений в плоском, вогнутом и выпуклом зеркалах.», the labs «Исследование зависимости угла
отражения светового луча от угла падения.» and «Изучение характеристик изображения предмета в плоском зеркале.»; grade
11: «Отражение света. Законы отражения света. Построение изображений в плоском зеркале.»; AP Physics 2 unit 13, 13.2:
«The focal point of a spherical mirror may be approximated as a point located on the principal axis of the mirror
halfway between the surface of the mirror and the center of the mirror’s radius of curvature.»). A ray on an optical
disc, a picture before plane, concave and convex mirrors, and a glass plate with a second candle: the reflected light
computed by exact rays on real metals and glass — its angle, brightness and colour, the back-silvered mirror's double
ray and double image, where the images form and how sharp they are — with the law of reflection and the mirror formula
beside it, never in its place. Everything shown is computed in the run by the engine's `lfphys.core.optics.rays`
(posed surfaces and the non-sequential trace, real metal mirrors) and `lfphys.core.optics.imaging` (`image_screens`);
there are no law parameters.

Design: `../../lfphys/sources/explore_AB4_2026-12-19_design.md` §1, §3.2, §5, §6, §8–§9 (step W34), with the engine's
notes after the implementation (§3.1) and the open items `../../STATUS.md` V59 (d), (f), (g), (h), (i), (w) that this
world settles (below, §5).

## 1. The screens

### Watch «A flash in the mirrors» (recording `flash`, 28 s, 20 fps; world 0–840 ps at 3·10⁻¹¹ s per played second)

The optical disc with the back-silvered mirror of 4 mm glass at 45°: the ray box flashes, and the light's front runs
along every computed ray at c·t of group path. The glass's front face reflects 5.4 % at once (its ray); the rest
enters the glass, slower there, the silver reflects it, and the main ray leaves 2.96 mm beside the first and 37 ps
later (the two rays' group paths at a plane across them, from the run's tree); inside the glass the light is reflected
again and again, each further ray fainter and farther aside. The captions' numbers are the recording's (the tests).

### Explore «Law of reflection» (27 points: a front-surface aluminium, a back-silvered 4 mm glass or a gold mirror × incidence 0°, 10°, … 80°; static)

The disc of 100 mm radius with its scale (1° divisions, 0° on the normal), the mirror's front face on its 90°–90°
diameter, the ray box's ray (2 mm wide) towards the centre. Readouts: the reflected ray on the scale by its middle, its
light (a share of the incident, weighted by the eye), and for the back-silvered mirror the ray from the glass's front
face, its light and the distance between the two (the rays are named by where they come from: which is the brighter
depends on the angle). At 40° the aluminium mirror returns 90.9 % (its colour nearly the lamp's), gold 81.9 % (± 0.2:
the interpolation of Johnson and Christy's table, whose points lie 25 nm apart where gold's reflectance climbs; yellow:
40.8 % of blue at 450 nm, 95.9 % of red at 650 nm at normal incidence), the back-silvered mirror 83.0 % by the
silver and 4.9 % by the glass's front face, 2.85 mm apart; the silver's ray crosses the rim 1.6° beyond its direction
(it does not pass through the disc's centre). At 80° the front face's ray (39.2 %) is brighter than the silver's
(35.6 %).

### Explore «Plane mirror» (12 points: front-surface aluminium or back-silvered glass of 2, 4 or 6 mm × the picture 50, 100 or 200 mm away; the mirror turned by 10°; an axis screen: the slider is the screen's position)

S36's backlit picture faces the plane mirror; the reflected light comes back beside it, turned by 20°, and a card
60 mm square slides along it. No position shows an image: the screen only ever catches the picture's light spreading
from the mirror (and, near the mirror, the card's own shadow). Where the image is, the near-axis rays say: their
reflected lines meet behind the mirror, as far behind it as the picture is before it (the aluminium mirror: d to
10⁻⁶ mm). The back-silvered mirror has two images: the glass's front face's at d, the silver's 5.0 mm (4 mm glass, d
100 mm) farther and beside it across the light by 0.45, 0.90 and 1.35 mm for 2, 4 and 6 mm glass.

### Explore «Concave and convex» (18 points: a concave sphere, a concave paraboloid or a convex sphere, R = 200 mm, 50.8 mm across × the picture 60, 150, 200, 300 or 500 mm away with the mirror turned by 10°, or 300 mm away with the mirror straight; an axis screen)

The same bench. Turned by 10°, the concave sphere with the picture at 300 mm makes the picture's centre sharpest at
149.82 mm (the mirror formula: 150 mm), the spot narrowest along (the screen's height) at 146.46 mm and across at 153.38
mm (Coddington's 146.61 and 153.50 mm for near-axis rays): the turn's astigmatism. Straight, the card stands in the
light going to the mirror: the 60 mm card is wider than the 50.8 mm mirror and the 40 mm picture, so at every position
— whatever the picture's distance — it stops every ray on its way to the mirror. No light reaches it, the strip is black
and the readouts say so instead of describing light no card receives: the reason a real bench turns its mirror (Lab
part 3's 10 mm card lets most of the light by). One straight point per mirror shows it, the picture at 300 mm. The
convex mirror and the concave one with the picture at 60 mm (inside its focus) form no real image: the near-axis rays'
lines meet behind the mirror (−75.0 mm and −150 mm by the formula). A sharpest place is shown only where the light
gathers in front of the screen's way: straight, with the picture at 150 or 200 mm the image (300 and 200 mm away) lies
at or behind the picture's lightbox, which stops the light first; there the readout says so instead of a value.

### Lab work «Mirrors» (a bench: nothing hidden, nothing judged; the task sheet: FRP grade 9 labs and demonstration)

* **Part 1a «The angle of reflection»** (27 positions: each mirror × incidence 0°–80°, an axis over the angle): the
  disc's scale read by the incident ray, the reflected ray's middle, its edge and from the mirror's face, and a
  photometer in the reflected ray. The ways: by the middle β = α (the fit's slope 1); by the edge nearer the normal
  0.57° less at α > 0 (the ray's 1 mm half width at the 100 mm rim; at 0° both edges lie 0.57° off the normal); from
  the mirror's face 90° − α; the back-silvered mirror's ray from the silver 1.6° beyond α on the scale at 40°.
* **Part 1b «Two rays from a back-silvered mirror»** (27 positions: the glass 2, 4 or 6 mm × incidence 0°–80°): both
  rays on the scale — the glass's front face's and the silver's — their light and the distance between them (a ruler,
  0.5 mm): 2.85 mm at 40° for 4 mm, in proportion to the glass, widest at 49.0° for every thickness (the drawer's value
  by the exact rays; the curve is no parabola, and one fitted to readings over all of 0°–80° puts its vertex a few
  degrees before it: fit the readings near the top); the front face's ray
  outshines the silver's at grazing incidence (80°: 39.2 % against 35.6 %).
* **Part 2 «The image in a glass plate»** (6 points: the plate 2, 4 or 6 mm × the eye 15° or 30° from its normal; an
  axis over the second candle's place, every 0.5 mm): the candle 100 mm before the plate, the second candle behind it,
  the parallax read as the head moves. The brighter image (the front face's) stands 100 mm behind the front face, as a
  plane mirror's — but the second candle is seen through the glass, which brings it nearer: the parallax vanishes with
  the second candle 100.7 mm behind the front face for 2 mm at 15° and 102.7 mm for 6 mm at 30°. Two effects add up
  there: the brighter image lies a behind the front face (its mirror), and the second candle seen through the glass
  appears nearer by about t(1 − 1/n) at a normal view. Read from the plate's middle the place spans 99.2–99.9 mm over
  the six set-ups (near the normal b₀ − t/2 ≈ a − t(1/n − 1/2) ≈ a − 0.16 t): no reading point makes it a for every
  plate and view. The fainter image (the back face's) needs the candle farther still (103.1 … 109.8 mm).
* **Part 3 «The focal length of a concave mirror»** (12 points: the picture 1, 3 or 5 m away × the full mirror or an
  iris of 12.7 mm radius × straight or turned by 10°; an axis over the small screen's position every 0.5 mm): the screen
  a card 10 mm square. With the full mirror the sharpest image of the picture 3 m away lies 0.51 mm nearer than the
  near-axis rays' focus (the sphere's edge focuses nearer: spherical aberration); the iris brings it within 0.13 mm (a
  quarter: the shift grows as the square of the aperture); turned by 10° the spot is narrowest along and across 3.3 mm
  apart (Coddington's line foci of near-axis rays 3.28 mm). The two blur columns are the bench's computed RMS of the
  spot, not an instrument a student has (on a real bench one judges the sharpness on the card). The fit of f₁ = d′
  against 1/d gives the focus of an
  infinitely far picture; the world's own value is in the drawer (99.46 mm by the exact rays, 100.00 mm for near-axis
  rays: R/2).

## 2. What is computed, and how

* **The disc** (`engine/disc.py`): 20 parallel rays across the slit at nine wavelengths (440–680 nm), unpolarised, the
  lamp's spectrum (a black body at 2856 K), each traced by `rays.trace_scene` with Fresnel's split down to 10⁻⁶ of its
  power: a metal's reflection by its complex r_s, r_p (`rays.Coating`), a back-silvered mirror's front face, silver and
  further reflections inside its glass. The outgoing light is grouped by its path; each group's power per wavelength
  gives its luminous share and its colour (against the lamp's), its middle and edges where they cross the rim.
* **The mirror bench** (`engine/bench.py`): the mirror posed at the origin and turned about x; the picture S36's (40 ×
  40 mm, 128² pixels, its white 1000 cd/m²), Lambertian, emitting into +z; its lightbox (70 mm square) absorbs the light
  coming back. The screens' images by `imaging.image_screens` per wavelength (on two threads; 1152 rays per picture
  pixel and wavelength on the curved mirrors and Lab part 3, 512 on the plane mirrors, which form no image), the card's
  own shadow included, binned at 384² and shown at the finest of 128² … 8² that the plane's blur asks for and its
  sampling error allows. The readouts by single points' rays over the mirror's clear disc (`bench.spots`; each ray
  weighted by the picture's cos θ and the solid angle of its patch of the mirror, the surface's slope included): the
  white light's centroid and RMS, across and along; the sharpest place by a scan at 0.5 mm refined at 0.02 mm (none
  where the scan's smallest spot is the last place the light still lands: the lightbox stops it there); the near-axis
  image by pairs of rays near the pole crossed and extrapolated to the pole (`bench.near_pole_image`: Richardson's step,
  since the crossing moves as h²).
* **The plate and the second candle** (`engine/candle.py`): for each of the two eyes (400 mm from the middle of the
  front face, 65 mm apart) the
  rays from the flame by the front face and by the back face, and from the wick through the plate, found by aiming (a
  bracketed secant on the launch angle until the ray passes the eye within 10⁻⁹ mm); the eyes' lines crossed give where
  each appears; the parallax is the change of the angle image − wick from the left eye to the right.

## 3. How we know this is right («How we know this is right»)

* The disc: the traced direction equals the angle of incidence (to 5·10⁻¹⁴° over the built points); a metal's share
  at 560 nm equals the transfer matrices of `core.optics.interfaces` (to 2·10⁻¹⁵); the back-silvered mirror's front
  face equals Fresnel's reflectance and its silver the closed form T·R_Ag·T·τ per polarisation (the silver's reflectance
  in the glass from the transfer matrices, τ the glass's absorption over 2t/cos θ_t), to 2·10⁻¹⁵, the two rays
  2t·tan θ_t·cos α apart (to 5·10⁻¹⁵); the ledger closes (3·10⁻¹⁴).
* The bench: the near-axis image against the mirror formula (straight) or Coddington's equations (turned), to 10⁻¹⁰;
  the back-silvered mirror's front-face image d behind it (5·10⁻¹¹); the traces' ledgers (10⁻¹⁶); the Airy radius over
  the finest pixel (≤ 0.05); the sampling error of every image shown (≤ 3 % on its lit pixels; where even 8² does not
  reach it — a dim patch far from the mirror, a card's shadow edge — its noise as the strip shows it ≤ 1 % of the
  strip's white).
* The plate: the brighter image's place against the candle's distance (to 10⁻⁹ mm); the aimed rays through the eyes.
* The tests (`tests/test_s34_mirrors.py`): the coatings against `interfaces.stack`; the disc against the closed forms at
  12 set-ups; a sphere's marginal ray against |R| − |R|/(2 cos u) (the design's 0.0313 mm at 5 mm, 0.816 mm at the rim)
  and the paraboloid's focus for every height; the single points' weight against the projected solid angle π sin²β of
  the mirror's rim; the positions, the picture's direct light against its closed form and the lightbox's cut; no
  sharpest place where the lightbox stops the light; the iris's quarter of the light; the plate against t(1 − 1/n) and
  2t/n; the checks that must be able to fail, on wrong numbers; a live point's memory from its own positions; every
  number of §1 and §5 pinned to the digits printed here in both languages (on the built atlases where it needs them);
  the flash's captions.

## 4. What stays an idealisation (stated in the drawer)

* The ray box's ray parallel (its spread by the filament not modelled), unpolarised; the picture S36's (smooth filter
  curves, a black-body lamp, its white set to 1000 cd/m²).
* The metals' and glasses' constants as published (Rakić's aluminium, Johnson and Christy's silver and gold, Gao's SiO₂
  film, Rubin's soda-lime glass with his clear glass's absorption); a real mirror's film depends on its making.
* **The protective film of the aluminium mirrors**: makers print no thickness (STATUS V59 (f)). Taken as a half wave
  at 550 nm (185.9 nm of Gao's SiO₂: such a film leaves the reflectance at 550 nm as the bare metal's), an assumption;
  the drawer prints its band at normal incidence (450 / 550 / 650 nm): bare 92.2 / 91.6 / 90.6 %, a quarter wave
  (93.0 nm) 88.5 / 83.7 / 81.0 %, the half wave 88.3 / 91.6 / 90.3 %.
* The silver of the back-silvered mirror thick (it transmits nothing); copper and paint behind it play no part.
* Edges ground and blackened: they absorb (a ground edge scatters).
* The picture's direct light on a screen is not computed (`image_screens` follows only the light that meets the
  mirror first): every screen position whose card could see the picture is left out, and the header says how many
  (STATUS V59 (i)); at 0° the screens stop at the lightbox, which stands on the axis.
* The light below 10⁻⁴ of a ray (a glass's fourth and later inner reflections) is not followed in the images (booked in
  the ledger).
* The eye: S36's model eye is not composed with a mirror (STATUS V59 (g)); the images an eye sees are located here by
  the near-axis rays' lines (the bench) and by the two eyes' lines (the plate), not by a retinal image.
* The plate's candles as points; the eye's acuity about 1′ (an assumption of the bench, the parallax meters' error).

## 5. Sizes and cost

Measured on 2026-12-23 by the full private build of the processed code (review AB4-S34; Docker, CPU, `site/record.py
--jobs 1` on 2 CPUs of a shared host, the wavelengths on two threads, `--worker-mem-gb 3.6`): 1.58 MB in all (the
target 12 MB; the design's estimate 2.46 MB), 2.00 h of CPU (the design's 4.77 h), 1.06 h of wall. The sizes below are
those of the full build of 2026-12-27 on the engine of plan AB3 (its descriptions of the engine are longer; every number
of the frames is the same), the CPU times those of 2026-12-23.

| part | points | gzip | largest point | CPU |
|---|---|---|---|---|
| Watch `flash` (28 s, 560 frames) | — | 13 kB | — | 0.1 s |
| Explore «Law of reflection» | 27 | 124 kB | 7.0 kB | 0.8 s |
| Explore «Plane mirror» | 12 | 185 kB | 22.9 kB | 2 466 s |
| Explore «Concave and convex» | 18 | 740 kB | 235.0 kB | 2 922 s |
| Lab part 1a `lab.angle` | 3 × 9 angles | 27 kB | 13.3 kB | 0.7 s |
| Lab part 1b `lab.double` | 3 × 9 angles | 31 kB | 9.6 kB | 1.8 s |
| Lab part 2 `lab.plate` | 6 | 43 kB | 6.9 kB | 217 s |
| Lab part 3 `lab.focal` | 12 | 421 kB | 60.7 kB | 1 582 s |

Two points of «Concave and convex» are over the 150 kB target (the limit is 400 kB): the concave sphere and the
paraboloid with the picture at 150 mm, turned by 10° (213.5 and 235.0 kB): their real image lies 287–314 mm from the
mirror, between the two line foci, and every millimetre there is a screen. The straight points are a few kB: their
strips are black. Positions left out over the atlases: 77 where a card would see the picture directly, and 1 at or
beyond the picture's lightbox (straight, the screens stop 3 mm before it).

**A live point** of the mirror bench (a value off the grid, computed by the server) takes about 2–5 min of CPU, half of
it in wall time on two threads, and asks for memory by its own screen positions: 0.8–1.2 GB (binary, as the server
counts; 0.75 GB and 7.3 MB more per position). A set-up whose image spreads over more than 60 positions is refused
before anything is traced, and one that needs more than the server gives a live point is refused at once with its
numbers. The server's default for a live point is half a worker's memory: on a server container of 4 GB that is 1.2 GB,
of which 85 % may be asked — points of more than about 38 positions (none of S34's sliders reaches them: their off-grid
points need at most 0.96 GB, Lab part 3's) are then refused; set `LFVIZ_POINT_MEM_GB=1.5` or give the server 6 GB (1.8
GB a point) to take every set-up the bench builds.

## 6. Tests

* `tests/test_s34_mirrors.py` (with `LFVIZ_S34_ATLAS=<a recordings folder>` the ways on the built atlases, every check
  of every built point and the flash's captions; without it the cheap atlases' points are computed by the atlas's own
  runner and the costly ones are skipped);
* `tests/s34_screens.mjs` (a browser: the Watch's captions clear of the labels, the disc's every mirror and angle, the
  strips' thumbnails and boxes at every Explore point, the plate's part, the phone's layout).

## 7. Sources

* The design and its computations: `../../lfphys/sources/explore_AB4_2026-12-19_design.md` §3.2, Appendix A (`ab4_optics.py`
  (R), (M)).
* The engine's data and their sources: `../../lfphys/sources/materials_2026-11-18.md` (the metals, Gao's films),
  `../../lfphys/sources/optics_data_2026-12-21.md` (Rubin's soda-lime glass).
* The curricula: FRP OOO 7–9 and SOO 10–11 «Физика» (2025), the AP Physics 2 course and exam description (the design's
  Appendix B).
