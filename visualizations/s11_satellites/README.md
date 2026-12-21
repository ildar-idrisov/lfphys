# s11 — Gravitation and satellites: Newton's cannon and the first cosmic velocity

**English** | [Русский](README.ru.md)

A school demonstration and laboratory work (grade 9: «Первая космическая скорость.», grade 10: «движение
искусственных спутников» of the Russian federal programme of 2025; AP Physics 1 topic 2.9, «Describe circular orbits
using Kepler’s third law.»; AQA 7408 3.7.2.4, «Orbital period and speed related to radius of circular orbit;»,
«Synchronous orbits.»; IB D.1). Newton's cannon on a mountain fires faster and faster: the ball lands farther, then
falls round the Earth without landing, then escapes; real satellites, the Moon and Jupiter's moons follow the same law.
Everything shown is computed in the run by the engine (`lfphys.theories.approx.newton`): the ball's conic about the
Earth's centre from its start, with the turning Earth's own speed added exactly, where it lands, its orbit or its
escape, checked against an integration in the frame turning with the Earth. There are no law parameters: the cannon's
site, height and speed are the bench's set-up.

Design: `../../lfphys/sources/explore_AB4_2026-12-19_design.md` §1, §2.1, §2.4, §5, §6, §9 (step W11); the engine's
step E-SAT (`theories.approx.newton`'s launches, `core.data`'s NASA and JPL values).

## 1. The screens

### Watch (two recordings; their numbers are the runs', checked by `tests/test_s11_satellites.py`)

* `cannon` (54 s, six worlds of 9 s each, each played at its own speed: its story in 8 s): a cannon on a mountain
  8.848 km high **at the North Pole**, where the ground does not move (so the speed relative to the ground is the speed
  about the Earth's centre, and the design's numbers, computed without the Earth's rotation, hold exactly), no air,
  fired horizontally at 4, 7, 7.8, 7.9, 9 and 11.2 km/s: the ball lands 197 km away after 49 s, then 642.5 km, then
  2102 km; at 7.9 km/s, just above the circular speed √(GM/r) = 7.8999 km/s there, it falls round the Earth (one turn
  84.7 min, its highest point 9.2 km); at 9 km/s an ellipse with its farthest point 5429 km high and one turn in
  144 min; at 11.2 km/s, above the escape speed 11.17 km/s there, it leaves (789.7 m/s left far away). Each world is
  framed on its own (a short shot frames its piece of the ground, to scale: the mountain is then a few pixels high and
  is drawn enlarged, as its label says), the earlier shots faded.
* `equator` (27 s, «More recordings»): at the equator the ground moves 465.7 m/s eastward at the mountain's top: fired
  east at 7.6 km/s the ball flies at 8.07 km/s about the centre and goes into orbit; fired west at the same 7.6 km/s it
  has 7.13 km/s and lands 753 km away; let go from a tower 35 786 km high on the equator it moves with the ground at
  3.07 km/s, turns once in 23.93 h (one sidereal day) and stays over the tower (within 1.3 km over the day: the tower's
  top is 0.03 km below the radius of one sidereal day).

### Explore «Cannon» (144 points: 3 sites × 3 heights × 16 speeds, each to its landing, one turn or its escape)

Controls: the site (the North Pole; the equator firing east; the equator firing west), what the cannon stands on (a
mountain 8.848 km, a tower 400 km, a tower 35 786 km) and its speed relative to the ground (0, 2, 4, 6 and 6.5–12 km/s
in steps of 0.5). Each point plays its story in 8 s at its own speed (from ×5 for a 43 s fall to ×63 000 for a
5.8-day ellipse). Readouts: the speed about the centre against the circular speed √(GM/r) at the ball's distance,
the height, the distance along the ground (at the landing), the time of one turn (when it is complete) and the
eccentricity (at the end of the story). Overlays: the path, the start's direction among the stars (a dashed ray from the
centre through the start, fixed while the Earth turns), the path seen from the turning ground (an equatorial cannon;
drawn turned with the ground, so that it starts at the mountain's top wherever the ground has carried it: before review
R-a S11-4 it stayed in the ground's starting orientation while the mountain turned [error in earlier]), the velocity.
The traces of the three earlier launches stay.

The outcome depends on the site [useful]: from the mountain the circular speed relative to the ground is 7.434 km/s
eastward, 7.900 km/s at the pole and 8.366 km/s westward (the ground's 465.7 m/s added or taken away), the escape speed
10.71, 11.17 and 11.64 km/s; the grid has a speed between every two thresholds, so at 7.5 km/s the ball orbits fired
east and lands at the pole and fired west; at 8.0 km/s it lands only fired west; at 11.0 km/s it escapes only fired
east; at 11.5 km/s it orbits only fired west. From the 35 786 km tower at the equator a ball let go (0 km/s) stays over
the tower; at the pole it falls for 4.1 h. The thresholds are √(GM/r) and √(2GM/r) less the ground's own Ω r eastward,
plus it westward (asserted in `tests/test_s11_satellites.py`). The design's grid {2, 4, 6, 7, 7.5, 7.8, 7.85, 7.9, 8.5,
10, 11.2, 12} put 7.8, 7.85 and 7.9 1–3 px apart on a phone's slider, and was computed without the Earth's rotation;
this grid's 0.5 km/s steps keep the detents a finger apart and still separate every site's thresholds [neutral].

### Lab work: a bench in three parts, nothing judged (the task sheet: FRP grade 9 and 10 topics)

The instruments are the bench's own: a **star clock** latched when the ball has gone once round the Earth's centre
(back at its start as seen from the stars), a **mountain clock** latched when the ball is first over the mountain
again, **distance scales** latched at the nearest and at the farthest point from the centre, a **speedometer** (the
speed about the centre at the moment shown). Their divisions: 0.01 min, 0.0001 h or 0.0001 d; 0.001 × 10³ km or
0.0001 × 10⁶ km; 0.001 km/s; the error half a division.

| part | the bench | ways (computed on the build's points; `tests/test_s11_satellites.py`) |
|---|---|---|
| 1 Kepler's third law from the cannon's orbits | the 8.848 km mountain at the North Pole or at the equator firing east, 7.9–9.7 km/s (20 points, each to the moment the ball is over the mountain again) | the star clock and a = (r_near + r_far)/2: T² against a³ is a line through the origin with the slope 4π²/GM = 27.512 min²/(10³ km)³ at both sites (to 2·10⁻⁴) [useful]; the mountain clock at the equator: the ball comes over the mountain later than it turns (the mountain has moved east), the slope 18.0 % too high (each orbit's T² 11.6–21.1 % too long; the engine's fit over the ten eastward orbits: «Computed for this bench») [useful: a wrong way]; at the pole both clocks agree (the pole is on the axis) [useful]; r_far³ in place of a³: the slope 67.5 % too low (from the pole) and no straight line [useful: a wrong way] |
| 2 The Earth's real satellites | circular orbits at 420 km (ISS-like), 530 km (Hubble-like), 35 786 km above the equator, and the Moon (NASA's a = 384 400 km, e = 0.0549) | the three artificial satellites give 4π²/GM_E = 0.0076422 h²/(10³ km)³ [useful]; the Moon's point lies 1.22 % below their line: its own mass, T² = 4π²a³/G(M + m) (way (1) of the design) [useful]; its period 27.2846 d against NASA's 27.3217 d, −0.136 %: the Sun's pull, not modelled [neutral]; on a circle the speedometer reads 2πa/T; the ISS-like orbit's 7.657 km/s is not «7.9 km/s», the circular speed at the ground (way (2): 7905.37 m/s at the equatorial radius, 7909.79 at the mean radius, 7899.89 at the mountain's top, in the drawer) [useful] |
| 3 Jupiter's moons | Io, Europa, Ganymede, Callisto (JPL's mean a and e, JPL's GM) | the slope gives Jupiter's GM to 10⁻⁴ of JPL's 1.266865·10¹⁷ m³/s² [useful]; the moons' own masses shorten their periods by 13–39 millionths: 0.4, 0.4, 2.8 and 4.7 divisions of the star clock (0.0001 d) for Io, Europa, Ganymede and Callisto, so the star clock registers Ganymede's and Callisto's (before review R-a S11-7 the bench said «below the clock's division» for all four [error in earlier]); on the GM from the slope +5.7·10⁻⁵ («Computed for this bench») [neutral] |

The design's way (3), «a cannon in air», is in the drawer of every cannon point: a 10 kg iron ball at the set-up's
speed through the air at sea level (the engine's dry air at 20 °C, 1.2041 kg/m³, and its quadratic drag law,
`theories.models.drag_quadratic`) would decelerate, at 7.9 km/s, at about 4900 g and lose half its speed in 0.16 s — an
estimate (a drag coefficient of 0.9 for a sphere at such speeds is assumed, not read, beyond the drag model's stated
range; iron's 7870 kg/m³ assumed): why the bench removes the air. The air turns with the ground, so the speed through it
is the speed relative to the ground: the same at the equator fired east or west, and zero for a ball let go at rest
(the 35 786 km tower: no drag at the start; the drawer gives the terminal speed instead). Before review R-a S11-1 the
speed about the Earth's centre was used (east and west at 7.6 km/s: 5100 and 3990 g instead of 4526 g; the tower's ball
741 g) [error in earlier]. Every row of a part shows its set-up (the site and the speed, the satellite, the moon). The
task sheet names the programme's topics, the bench, one procedure and what to hand in; the teacher's variants: grade 9
(part 2: the first cosmic velocity), grade 10 (part 1 at the North Pole).

## 2. The model and what the run computes

* **The Earth**: a sphere of NASA's equatorial radius 6378.137 km (Earth Fact Sheet), its mass spherically symmetric, of
  GM = 3.986004·10¹⁴ m³/s² (`core.constants.GM_EARTH`, IAU 2015 B3; DE440's to −8.9·10⁻⁸), turning at the WGS 84 rate
  ω = 7.292115·10⁻⁵ rad/s (`core.mechanics.earth_frame.OMEGA_EARTH`), no air.
* **The launch** (`newton.launch`): the cannon's speed relative to the ground along the line of fire (south along a
  meridian at the pole; east or west at the equator), plus the ground's own speed Ω×r at the mountain's top, exactly.
* **The flight** (`newton.conic_flight`, `newton.conic_states`): the conic about the centre by the universal Kepler
  equation; where it reaches the ground (the landing's time, point, speed and angle in the ground's frame), or its orbit
  (perigee, apogee, period), or its escape (the speed left far away). The ball's start is an apsis (a horizontal
  launch): the nearest point when it is faster than the circular speed there, else the farthest; the other apsis comes
  half a period later.
* **Over the mountain again**: at the equator the moment the ball's angle about the axis, seen from the turning ground
  (`newton.ground_frame`), has gone round once, found by root bracketing on the conic's states; at the pole after one
  period (the pole is on the axis).
* **Satellites**: circular orbits at the given heights (the circular speed), the Moon and the Galilean moons from their
  nearest point with the vis-viva speed √(μ(1 + e)/r_p), μ = GM of the central body plus the satellite's own GM (JPL:
  the Moon 4902.800 km³/s² (DE440), Io … Callisto (JUP365)); Jupiter's GM 126 686 531.9 km³/s² (JUP365), its radius
  71 492 km and its rotation 9.9250 h (NASA) only for the drawing.
* **The drawing's plane**: the plane through the centre, the start and the start's velocity: Y up through the start, X
  along the line of fire, so the ball always leaves the top toward the right (an eastward equatorial shot is seen from
  the south, a westward one from the north). The path is sampled where it bends (at most 1.5° about the centre or 2 %
  in distance between samples). The ground's marks turn by the angle the run sends.
* **Not used**: JPL's mean-element «P» column of the Galilean moons; by its numbers it is the anomalistic period (a
  reading stated in `lfphys/core/data.py`, a hypothesis: for the four moons 1/P_JPL − 1/P_NASA is the periapsis's
  precession rate from JPL's own Papsis and Pnode; the Moon's row of the same table is the sidereal month), and with it
  Kepler's law would look broken by 0.4 % (Io) and 0.75 % (Europa); the bench compares with NASA's orbital periods.

## 3. How we know this is right («How we know this is right»)

| check | what is compared | tolerance (measured on the grid) |
|---|---|---|
| `frame` (the equator) | the ground's own speed at the mountain's top from the engine's launch, Ω×r with WGS 84's ω, against the mountain's top going round its circle 2π(R + h)·cos φ in JPL's mean sidereal day (an independent datum; before review R-a S11-14 the same expression twice) | 10⁻⁶ (1.2·10⁻⁷) |
| `land_t`, `land_at` | the conic's flight time and landing point against DOP853 in the frame turning with the Earth (Coriolis and centrifugal forces, from the ground speed: no change of frame) | 10⁻⁷ relative and 10⁻⁶°, each plus the landing's conditioning: a position error δr = 10⁻¹⁰ r₀ of either method moves the time by δr/v_r and the point by v_t·δr/v_r (v_r, v_t the radial and the horizontal speed at the ground; DOP853 measured ≤ 1.1·10⁻¹¹ r₀); a grazing landing from a few metres has v_r of millimetres per second (review R-a S11-3) (≤ 7.4·10⁻¹⁰; ≤ 4.2·10⁻⁹° on the grid) |
| `second` | an orbit: DOP853 after one period by Kepler's third law back at the start; an escape: the two at the far moment; a satellite: the planar DOP853 after one period. The cannon's integration stops only 10⁻⁹ of R below the ground, so that a perigee on the ground (a grazing orbit from height 0) is not ended by its own error | 10⁻⁶ of the distance, plus (3/2)·T·ε·v₀²/(2\|E\|)·v₀/r₀ with ε = 10⁻¹¹ for a cannon's orbit (a nearly parabolic orbit's period is conditioned by its energy: from the ground at 10.7 km/s east, e = 0.995, DOP853 returns 8.2·10⁻⁶ off) (≤ 3.5·10⁻⁸ on the grid, the 5.41-day e = 0.951 ellipse) |
| `energy` | the energy (relative to GM/r₀) and the angular momentum over the drawn path's samples | 10⁻¹⁰ (≤ 2.2·10⁻¹³) |
| `plane` | the path's distance from the drawn plane, relative to the distance | 10⁻¹² (≤ 6·10⁻¹⁶) |
| `circ`, `v1`, `air`, `own_mass`, `published` (≈) | the start's speed against the circular speed; the first cosmic velocity at three radii; the air's estimate; a satellite's period with and without its own mass; the period against NASA's (for Jupiter's moons also with Jupiter's J₂ to first order and the printed semi-major axis's bound) or the sidereal day | shown for information |

## 4. What stays an idealisation (stated in the drawer and the header)

* The Earth a sphere of the equatorial radius with a spherically symmetric mass: its flattening (J₂ = 1.08263·10⁻³),
  mountains and gravity anomalies are left out (they turn an inclined low orbit's plane and its perigee by degrees a
  day); the mountain's 8.848 km is the bench's (a cannon at the North Pole stands on a sphere, not on the polar ice).
* No air: a real cannonball at orbital speed would lose half its speed within a fraction of a second (the drawer's
  estimate with the engine's quadratic drag law and an assumed drag coefficient; no hypersonic drag model is in the
  engine).
* No Moon or Sun for the cannon and the Earth's satellites, no Sun and no other moon for Jupiter's moons, and Jupiter a
  sphere: the Moon's period comes out 0.136 % short of NASA's, the Galilean moons' +0.0435, +0.0238, +0.0047 and
  +0.0068 % long (Io, Europa, Ganymede, Callisto). Most of Io's and half of Europa's excess is Jupiter's flattening
  (J₂ = 14 736·10⁻⁶, NASA), which the drawn orbits leave out: with it, to first order for a circle of radius a
  (`newton.oblate_circular_period`, in the drawer), +0.0117, +0.0113, −0.0002 and +0.0052 % remain, against ±0.0178,
  ±0.0112, ±0.0070 and ±0.0040 % that the semi-major axis, printed to 100 km, allows alone: Io and Ganymede within it,
  Europa at its edge, Callisto 1.3 times it. The other moons' pulls, Jupiter's higher harmonics and the Sun are not
  computed: what makes Callisto's rest is open (before review R-a S11-6 the whole excess was put on «no Sun and no
  other moon», and the drawer named the moons' mutual pulls as its cause without computing them [error in earlier]).
* Two bodies: the relative orbit with μ = G(M + m); the satellites' real orbits are inclined to the equator and are
  drawn as equatorial circles of the same height (the period depends only on a).
* A point launched by an instantaneous impulse from a point at rest on the turning ground.

## 5. Sizes and cost

Measured on a private build (2026-12-20, after review R-a; Docker, CPU, `--jobs 2`, on a loaded host): Watch `cannon`
127.2 kB (1080 frames, 5 s of CPU), `equator` 75.2 kB (540 frames, 3 s); Explore 144 points, 0 refused, 2.74 MB
(largest point 26.8 kB, 122 s of CPU); Lab part 1 20 points 0.46 MB (largest 26.2 kB, 15 s); part 2 4 points 0.06 MB;
part 3 4 points 0.07 MB; the world 3.54 MB (target 12 MB), about 2.5 minutes of CPU, 108 s of wall time (the design's
estimate: 4.22 MB, 0.01 h).

## 6. Tests

`tests/test_s11_satellites.py`: the design's computed numbers (the cannon's arcs, the circular speed at three radii, the
satellites' and the Moon's periods), the outcome per site and its thresholds, «over the mountain» against the synodic
rule, the bench and its task sheet, the readouts' nulls and their reasons, the air's estimate at the speed through the
air, Jupiter's flattening in the drawer and the moons' own masses in Lab work, every way of Lab work, every point of
every atlas with every check ✓ (from the build with `LFVIZ_S11_ATLAS`, else computed: about 80 s of one CPU), live
set-ups outside the grids (grazing orbits and landings, a nearly parabolic orbit, the geostationary tower) with every
check ✓, the Watch captions against the recordings (`built`). `tests/s11_screens.mjs`: the view's layout in the browser
(the labels inside the canvas and clear of each other, the mountain and the scale bar drawn, on a phone the scene under
the readouts, the path seen from the turning ground starting at the mountain's top).

## 7. Sources

NASA's Earth, Moon, Jupiter and Jovian satellite fact sheets and JPL's astrodynamic parameters, satellite physical
parameters and mean elements, read on 2026-12-19 and quoted in `lfphys/core/data.py` (datasets
`core.data:earth_moon_nasa`, `core.data:galilean_moons_jpl`); the curriculum quotations as the design §1.4 verified
them.
