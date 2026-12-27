# s35 — Refraction of light, total internal reflection, the light guide

**English** | [Русский](README.ru.md)

A school demonstration and laboratory work (grade 9: «Преломление света. Закон преломления света. Полное внутреннее
отражение света. Использование полного внутреннего отражения в оптических световодах.», the demonstrations «Преломление
света.» and «Оптический световод.», the lab «Исследование зависимости угла преломления светового луча от угла падения на
границе «воздух–стекло».»; grade 11: «Предельный угол полного внутреннего отражения.», the demonstration «Полное
внутреннее отражение. Модель световода.», the lab «Измерение показателя преломления стекла.»; AP Physics 2, 13.3: «Total
internal reflection may occur when light passes from one medium into another medium with a lower index of refraction.»;
AQA 7408, 3.3.2.3: «Simple treatment of fibre optics including the function of the cladding.»). A light on a
half-cylinder of acrylic, glass or water, a plate, a prism as a mirror, a look into water, an S-shaped light guide, a
plastic fibre, straight and bent. Every ray is traced through the real shape, with the light each face reflects; Snell's
law, the critical angle and Fresnel's equations stand beside the traced numbers, never in their place. Everything shown
is computed in the run by the engine's `lfphys.core.optics.rays`, `core.optics.light_guide`, `core.optics.materials` and
`theories.approx.ray_optics`; there are no law parameters.

Design: `../../lfphys/sources/explore_AB3_2026-12-25_design.md` Part A (step W35). The engine step under it is E-OPT.

## 1. The screens

### Watch «The disc turns» (recording `turning`, 30 s, 20 fps; the time is the turntable's, 2° a second)

A ray box's light on the flat face of an acrylic half-cylinder, radius 45 mm: 3.9 % is reflected straight on, 8.8 % at
60°. The block is turned round and the light goes out of it: the refracted light dims, fans into colours, the blue goes
first and the red last, and beyond the critical angle (42.1°) there is no refracted ray. A single parallel ray still
sends out 66 % of the light that meets the flat face one degree before the critical angle and 30 % a tenth of a degree
before it.

### Watch «A flash in the light guide» (recording `flash`, 28 s, 20 fps; the time is the light's)

A flash runs through an S-shaped acrylic bar: 253 mm along its axis, at two thirds of light's speed in the air. From
wall to wall the light needs 1.33–1.37 ns, 5–8 % more than the 1.27 ns straight along the axis. In the air 92.4 % leaves
the far end (an upper bound: the plastic's own absorption is not in the source), in water 8.5 %: most of the light
leaves in the bends, 40 % at the first and 48 % at the second.

### Explore «On the disc» (12 points: acrylic R 45 mm, crown glass R 50 mm or a cell of water R 30 mm × into the block or out of it × a ray box's light 2 mm wide or a laser's 1 mm; the axis is the angle of incidence)

The scale at the light's middle and edges, sin α/sin γ, the shares of light refracted and reflected, the reflected share
of each polarisation. At 60° into acrylic 8.8 % is reflected: 17.3 % of light polarised across the disc, 0.2 % of light
polarised in its plane. Out of the block the light does not go out at one angle, because the round face bends the edges
of a wide light by up to ±0.42° (2 mm on R 45 mm). Beyond the critical angle the scale has nothing to read and the
screen says «no refracted ray». A faint ray still leaves on the *other* side of the normal: light that the round face
sent back to the flat one, at most 0.8 % for acrylic and 2.9 % for the water cell, whose walls reflect as well. It is
drawn, and the drawer says what it is; the reading of the refracted light does not count it. The light that the round
face sends back otherwise, 4 to 10 % of it on the way out, lies spread beside the two rays: the picture names it, and no
reading counts it.

### Explore «Plate and prism» (10 points: a plate, a prism that turns the light by 90° or sends it back, water behind the prism's reflecting faces × acrylic or crown glass)

The plate shifts the ray by 5.75 mm at 30° and 15.27 mm at 60° (30 mm of acrylic), by 9.86 and 25.88 mm (50 mm of crown
glass), and leaves its direction alone. The prism as a mirror sends on 92.4 % (acrylic, an upper bound) or 90.9 %
(crown, its absorption counted), a bare aluminium mirror 90.3 %: total internal reflection loses nothing, the two
uncoated faces do. Turned by more than 5.60° (crown) or 4.28° (acrylic) towards the normal it is no longer total: 51.6 %
is left at 6°. With water behind the crown prism's long face 94.3 % goes into the water and 1.05 % is turned.

### Explore «Into water and glass» (3 points: a point under 100 mm of water, a mark under 50 mm of glass, a look from under the water)

From straight above the point seems 75.0 mm deep. At 45° two eyes side by side see it 62.6 mm deep, two eyes one above
the other 43.5 mm deep and 19 mm nearer: one point has two images. The mark under the glass: 33.0 mm, at 45° 26.3 and
16.8 mm. From below the world outside fits into a window of half-angle 48.6°; at 48.5° 30 % of the light still leaves.

### Explore «Light guide» (5 points: the S-shaped bar in the air or in water, its whole end lit or 2 mm in the middle; 1 m of a straight plastic fibre)

The light at the far end, the part of it that never left the bar, the reflections on the way; for the bar, over what
time a short flash comes out (from 5 to 95 % of its light, all of it sent in at one angle: 38 ps at 0° in the air, 238
ps at 30° in water); for the fibre, how much later than light along the axis the light at this angle comes out (310 ps
at 30° over 1 m, all of it at once). The fibre's first 8 mm are drawn to scale, so the light is seen to turn towards the
axis as it enters. In the air 92.4 % at 0° and 73 % at 45°. In water 8.5 % at 0°; at 20° part of what arrives had left
the bar and came back through the water, and only 7.8 % was guided all the way. Above 42° most of the light leaves
before the first bend already. A ray along the axis stays inside while the bend's radius is above 50.8 mm in the air or
177 mm in water; the bar's 90 mm lies between them.

### Explore «Bent fibre» (8 points: one turn of radius 3, 6, 13 or 25 mm × a black jacket or bare in the bend; the axis is the turn's angle)

What a bend takes depends on what surrounds the fibre there, and no paper we found says it. So the screen shows both
limits — a jacket that absorbs whatever enters the cladding, and a bare cladding — for three launches, beside the points
measured by Losada et al. (2016) for one whole turn, read off their plot with the standard deviations it shows (at 25 mm
there is none to see, and ±0.05 dB is taken).

| R, mm | black jacket, dB (even / 30° / 18°) | bare in the bend, dB (even / 30° / 18°) | measured, dB |
|---|---|---|---|
| 25 | 0.55 / 0.16 / 0.03 | 0.13 / 0.03 / 0.01 | 0.06 ± 0.05 |
| 13 | 2.50 / 1.47 / 0.99 | 0.33 / 0.13 / 0.06 | 0.28 ± 0.10 |
| 6 | 6.68 / 5.32 / 4.68 | 1.04 / 0.79 / 0.66 | 1.08 ± 0.16 |
| 3 | 8.39 / 7.24 / 6.68 | 2.23 / 1.95 / 1.79 | 1.95 ± 0.28 |

(One standard error of a computed loss: at most 0.11 dB.) With the 30° launch, which the paper takes for such a source,
the measured points lie between the two columns, at 3 mm on the edge; with the aperture filled evenly those at 3, 13 and
25 mm lie up to 0.3 dB below the lower one (a fibre bare everywhere would lose nothing). For both of these launches
«bare in the bend» is within two of the measurement's standard deviations at every radius. This is no proof of the
model: the launch is our assumption, and the near agreement of «bare in the bend» with the points is a hypothesis. The
maker allows no bend tighter than 25 mm: the screen says so at 13, 6 and 3 mm. The loss need not grow steadily with the
turn's angle: bare at 3 mm, 30° of the turn cost more than 90°, because light that is outside the core's guided range at
one angle is back in it at another.

### Lab work (a bench: nothing hidden, nothing judged; the task sheet: two FRP labs and a demonstration)

* **Part 1 «The angle of refraction»** (8 points: the light through the centre or 1, 2, 5 mm off it × the flat or the
  round side to the light; the axis −80…+80° by 2°). An acrylic half-cylinder of 25 mm radius on a 1° scale, n = 1.4907
  at 635 nm.

  | way | n |
  |---|---|
  | the light's middle through the centre, eight angles 10–80°, the slope through zero | 1.4907 |
  | the light misses the centre by 1 / 2 / 5 mm, beyond it | 1.480 / 1.470 / 1.444 |
  | the same, before it | 1.501 / 1.512 / 1.540 |
  | both angles read where the light crosses the scale, beyond (before) the centre | 1.468 / 1.446 / 1.383 (1.513 / 1.535 / 1.598) |
  | the two sides of the normal averaged | 1.4907: the miss cancels |
  | an edge of the light instead of its middle: the one nearer the normal / the other | 1.515 / 1.467 (their mean gives the middle's) |
  | the ratio of the angles | 1.495 at 10°, 1.689 at 60°, 1.935 at 80°: not a constant |
  | the round side to the light | 1/n, and refracted light only up to about 40° |

  Both angles read to ±0.5° (evenly spread) give n to ±0.005 from eight angles, ±0.038 from 20° alone, ±0.011 from 60°
  alone. In a maker's own examples the drawn angles are off by 1.5° (root mean square): then ±0.024 from eight angles
  and ±0.055 from 60° alone.

* **Part 2 «The index of glass»** (12 points: acrylic 30 mm or crown glass 50 mm × the outline true, 0.5 or 1 mm wide,
  the block turned by ±2° or moved after it was drawn; 10–70°). The ray inside the block is the student's own drawing.
  True n at 589 nm: 1.492 and 1.517.

  | way (at 60°) | acrylic | crown |
  |---|---|---|
  | the outline true, by the chords or the protractor | 1.492 | 1.517 |
  | the outline 0.5 / 1 mm wide of both faces | 1.449 / 1.412 | 1.488 / 1.462 |
  | the block turned by +2° / −2° after it was drawn | 1.422 / 1.580 | 1.443 / 1.609 |
  | the block moved along the normal | 1.492 | 1.517 |
  | from the shift of the ray, any outline, the block not turned | 1.492 | 1.517 |

  A ruler read to ±0.5 mm gives n to ±0.112 at 10°, ±0.039 at 30°, ±0.022 at 60°; a protractor to ±0.5° ±0.025 at 30°
  and ±0.011 at 60°, with drawings 1.6° off ±0.12 and ±0.06; the shift to ±0.5 mm ±0.042 and ±0.027 (acrylic), ±0.026
  and ±0.017 (crown).

* **Part 3 «The critical angle»** (12 points: acrylic R 45 mm, acrylic R 25 mm or the water cell × the lamp or the laser
  × through the centre or 1 mm off; both sides of the normal). The refracted light has no one angle at which it is gone;
  here it is taken below 1 % of the light sent, joined by a straight line between positions 0.1° apart, with the band
  for 10 % and 0.3 % in brackets.

  | block | lamp, n = 1/sin α | laser, n = 1/sin α | true n (588 / 635 nm) |
  |---|---|---|---|
  | acrylic, R 45 mm | 1.482 (1.489–1.480) | 1.485 (1.489–1.484) | 1.4925 / 1.4907 |
  | acrylic, R 25 mm | 1.473 (1.484–1.471) | 1.481 (1.487–1.480) | 1.4925 / 1.4907 |
  | water, R 30 mm | 1.325 (1.331–1.324) | 1.328 (1.331–1.327) | 1.3330 / 1.3317 |

  A light 1 mm off the centre gives 1.458 on one side of the normal and 1.489 on the other (lamp, R 25 mm); half the
  angle between the two gives 1.474, as for the centred light: the miss cancels, the light's width does not. Judged by
  the brightest millimetre of the spot instead, a tenth of what it was 10° earlier, n comes out too *high*, 1.498
  (laser, R 45 mm). The one measured value we found lies on that side too: a maker's «typical» 41.0°, n = 1.524, from
  another bench and a protractor. So the low n above is what the light does, not a forecast of what a class will find.

* **Part 4 «The light guide»** (8 points: 1, 2, 10 or 50 m of the fibre × a beam wider than the fibre or a spot 0.2 mm
  across; 0–45°). The meter falls to half at 31.9° (1 m, the wide beam: a numerical aperture of 0.529 instead of 0.5:
  the tilted end catches less light and skew rays are still guided), at 31.1° after 50 m, at 30.1° with the spot. The
  loss from two pieces, each reading ±5 % (assumed): 1 and 2 m ±307 dB/km, 1 and 10 m ±34, 1 and 50 m ±6, for a true
  200; one piece of 1 m with the two ends' 7.6 % forgotten: 343 dB/km too much.

## 2. What is computed, and how

* **The disc** (`engine/disc.py`): 20 places across the slit × 5 directions × nine wavelengths (440–680 nm, a black body
  at 2856 K, weighted by the eye), or 20 parallel rays at 635 nm, through the posed half-cylinder by `rays.trace_scene`
  with Fresnel's split down to 10⁻⁵ of a ray. The refracted light is what crossed the flat face without any reflection;
  its middle and edges are read where they cross the scale (`lfviz.optical_disc`, shared with s34). Less than 0.05 %
  counts as no refracted ray: the meter shows 0.0 %, the scale nothing, and no refracted ray is drawn. The reflected
  light is what the flat side sent back, in the water cell also after going to and fro in its wall. The cell's angles
  end at 84° (into) and 82° (out): beyond, a part of the light runs along the wall and out at its end.
* **The plate, the prism, the sheet of paper** (`engine/glass.py`): the same trace with a laser beam of 1 mm. The
  outline and the drawn ray are the paper's geometry over the traced points where the rays meet the block.
* **Looking into water** (`engine/water.py`): the rays that enter two pupils, 65 mm apart and 1 m from the surface,
  followed back to where they cross: once for eyes side by side, once for one above the other.
* **The S-shaped bar** (`engine/bar.py`): the bar's bends as cylinder walls; rays over the whole end or 2 mm of it.
* **The fibre** (`engine/fibre.py`): the straight fibre by `light_guide`'s closed forms, a bend by its ray tracing on
  tori (16 000 rays from one seed); 12 rays are drawn on a cut along the bend, unrolled and not to scale.

## 3. How we know this is right («How we know this is right»)

* On every run: the traces' light is accounted for (to 10⁻¹²); the middle ray obeys Snell's law at the flat face
  (10⁻¹²), its reflected share is Fresnel's (10⁻⁹), it leaves the block at every angle below arcsin(1/n) and at none
  above; the plate's shift equals d·sin(α − γ)/cos γ and the light leaves parallel; the prism that is not turned sends
  on (1 − R₀)² of the light times what its glass lets through, and nothing passes the reflecting face beyond the
  critical angle; the images in water against their near-axis formulas; the fibre's limits in their order.
* The tests (`tests/test_s35_refraction.py`): the shares and angles against closed forms written there; the critical
  angle's 1 % reading against a separate closed form in the plane; every table above from the engine, and from the built
  points where a build is given; the checks that must be able to fail, on wrong numbers; the drawn rays against the
  trace; the captions; the numbers of this file in both languages.
* The bend: the ray tracing on tori against the non-sequential trace with Fresnel's split (the engine's tests), and the
  measured points, which it does not fit but encloses.

## 4. What stays an idealisation (stated in the drawer)

* **Acrylic without absorption**: the source of its index gives none. Every light through acrylic is an upper bound.
  Published acrylics would leave as little as 37 % over the bar's 253 mm; whether they hold for a school's bar is not
  known to us. Acrylics differ in n by 0.008 (1.485–1.493 at 589 nm), as much as the effects of Part 3.
* Assumed, because no maker prints it: the laser's width of 1 mm (with 2 or 3 mm Part 3 reads n 0.7 or 1.1 % low instead
  of 0.3 %) and its polarisation (unpolarised, the two polarisations beside it), the slit of 2 mm, the light's spread of
  ±0.5°, the printed scale of 60 mm, the cell's 2 mm walls, the unnamed glass as SCHOTT N-BK7.
* **The S-shaped bar's arcs**, 90 mm, are assumed. With 60–120 mm the light at the far end changes by under 2 percentage
  points in the air at 0°, and in water from 1 to 23 %: in water the number belongs to one bar.
* Polished faces without scatter: the track of a light on the disc is drawn, not computed. No diffraction.
* The fibre's bend: elastic and lasting changes of the plastic are left out (at 3 mm its outer side is stretched by 17
  %); light that tunnels through the thin cladding too. How the loss depends on the launch's angle in the measurements
  does not agree with the model, and the screen does not offer it.
* A smooth water jet of 5 mm would guide light round any bend above 18 mm and show no loss; what the well-known
  demonstration shows is the jet's ripples, which we cannot compute. There is no jet here.

## 5. Sizes and cost

Measured on 2026-12-26 by the full private build (Docker, CPU, `site/record.py --jobs 2` on 2 CPUs of a busy shared
host): 2.1 MB in all (the target 12 MB; the design's estimate 4.0 MB), 2 minutes of CPU (the design: 12). Every point is
under the 150 kB target.

| part | points | gzip, kB | largest point, kB | CPU, s |
|---|---|---|---|---|
| Watch «The disc turns» | 600 frames | 266 | — | 46 |
| Watch «A flash in the light guide» | 560 frames | 14 | — | 0.0 |
| Explore «On the disc» | 12 | 563 | 128.5 | 16 |
| Explore «Plate and prism» | 10 | 163 | 19.3 | 0.4 |
| Explore «Into water and glass» | 3 | 19 | 8.0 | 0.2 |
| Explore «Light guide» | 5 | 162 | 61.2 | 21 |
| Explore «Bent fibre» | 8 | 83 | 13.0 | 20 |
| Lab part 1 | 8 | 127 | 19.8 | 0.5 |
| Lab part 2 | 12 | 48 | 5.4 | 0.0 |
| Lab part 3 | 12 | 607 | 125.6 | 25 |
| Lab part 4 | 8 | 35 | 3.4 | 0.4 |

No engine tables and no offline step. A live point (a value off the grid) takes 1–25 s of CPU, Part 3 with the water
cell and the lamp about 40 s.

## 6. Tests

* `tests/test_s35_refraction.py` (with `LFVIZ_S35_ATLAS=<a recordings folder>` also the labs' ways, the bend's table,
  every check of every built point, the sizes and the recordings);
* `tests/s35_screens.mjs` (a browser: the captions clear of the labels, the disc beyond the critical angle, every
  bench's drawing read from its pixels against the readings, the bend's chart and its measured point, the phone's
  layout).

## 7. Sources

* The design with its computations and the makers' data: `../../lfphys/sources/explore_AB3_2026-12-25_design.md` §S35.3,
  §S35.6, §S35.9.
* M. A. Losada, A. López, J. Mateo, «Attenuation and diffusion produced by small-radius curvatures in POFs», Opt.
  Express 24, 15710 (2016): the measured bend losses. The plastic fibre: Mitsubishi Eska CK-40. Acrylic: Beadie et al.,
  Appl. Opt. 54, F139 (2015).
* A class's reading errors: PASCO OS-8515C, the teacher's guide.
* The curricula: FRP OOO 7–9 and SOO 10–11 «Физика» (2025), the AP Physics 2 course and exam description, AQA 7408.
