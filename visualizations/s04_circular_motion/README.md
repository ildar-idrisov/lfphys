# s04 — Motion in a circle: the conical pendulum

**English** | [Русский](README.ru.md)

A school demonstration and laboratory work (grade 9: «Равномерное движение по окружности. Период и частота обращения.
Линейная и угловая скорости. Центростремительное ускорение.», the demonstration «Наблюдение движения тела по
окружности.»; grade 10: «Криволинейное движение. Движение материальной точки по окружности с постоянной по модулю
скоростью.», the demonstration «Направление скорости при движении по окружности.»; AQA 7408 3.6.1.1 «an acceleration
and requires a centripetal force»; AP Physics 1 unit 2; IB A.2). No lab of the Russian programmes of 2025 names motion
in a circle: the conical-pendulum lab is this bench's own. A ball on a thread from a stand circles over a circle drawn
on paper: the time of a turn, the speed, the force that keeps the ball on its circle found from the motion,
m·4π²r/T², from the cone of the thread, m·g·r/h, and with a dynamometer; the air that makes the circle shrink; and the
thread cut at a mark: the ball flies off along the tangent. Everything shown is computed in the run by the engine: the
ball and the thread as a rigid body turning about the pivot, with the ball's weight, the thread's tension, the air's
buoyancy, the air the ball carries along, the ball's drag by the measured curve of a sphere and the thread's drag
element by element; after a cut, the ball's flight in the same air. There are no law parameters.

Design: `../../lfphys/sources/explore_AB4_2026-12-19_design.md` §1, §2.1, §2.3, §5, §6 (step W04).

## 1. The screens

### Watch (three recordings; their numbers are the runs', checked by `tests/test_s04_circular_motion.py`)

* `turns` (29 s at ×1): the steel ball on the 0.5 m thread started on the circle of 0.20 m: its centre is back over the
  start's mark after 1.3581 s (the light gate, which the ball starts in, times it from the second turn on: 1.3583 s);
  the air takes energy, the circle shrinks and the ball sinks; after 20 turns (27.20 s) r = 0.1936 m (−3.22 %), the
  cone's height 0.4610 m instead of 0.4583 m, and the thread took 26 % of the energy lost (0.99 of 3.80 mJ). These
  are the numbers of the model in still air (§5).
* `wood` (29 s at ×1): the same circle with the wooden ball (6.0 g): the air pushes on it as on the steel ball, but it
  is eleven times lighter, so a turn takes eleven times as large a share of its speed (−1.9 % in the first turn
  against −0.17 %); its centre moves out of the light gate's beam at its fourth pass (the timer keeps the third turn's
  1.3693 s); after 20 turns r = 0.144 m (−28.0 %, still air).
* `cut` (28 s, four worlds at ×¼): the thread cut as the ball passes the 90°, 180°, 270° and 0° (gate) marks: each
  time the ball flies off along the tangent at the cut and lands 9.5 cm from the point under it (at 90°: 9.49 cm,
  90.03° to the radius), after a fall of 5.2 cm.

### Explore «Conical pendulum» (18 points: the length 0.3, 0.5, 1.0 m × the radius 0.2, 0.4, 0.6 of the length × the steel or the wooden ball; 0–30 s)

Readouts: the last turn's time T (between the ball centre's last two passes over the start's mark: the run's own
measurement, not an instrument's), the speed v, the radius r and the cone's height h now, the thread's tension, and
m·4π²r/T² of the last turn with m·g·r/h beside it (over the 30 s they agree within 0.12 % for the steel ball and 1.2 %
for the wooden one, within 0.09 % and 0.32 % at the end: a turn's mean T against the h at its end on a fast spiral,
the sway after the drag-free start, the ball's own size, the air's buoyancy and the air it carries along). The view
shows the bench from the side and a little from above (the ball's shadow on the paper shows where it is over the
circle), the light gate where it stands with its timer's last period at the top left (within the 30 s the wooden ball
leaves its beam after 0–12 turns on 8 of its 9 set-ups, the steel ball after 4–20 turns on 3 of 9), the bench seen
from above and
the radius against time; overlays: the path, the cone (h and r), the velocity, the forces (the weight, the tension and
m·a, each to its scale), the view from above, the graph.

### Explore «Cut the thread» (16 points: the radius 0.10 or 0.20 m × the mark 0°, 90°, 180°, 270° × the ball; the 0.5 m thread; at ×¼)

The thread is cut when the ball passes the mark during its first turn (0°: at its first pass of the gate); readouts: the
speed, the speed at the cut, the distance flown and the flight's angle to the radius (90.00–90.33°: the velocity at the
cut is the tangent of the ball's own path, which spirals in and, after a start at the drag-free circle's speed, sways
about the spiral; the velocity's line itself is kept to 10⁻¹⁷ m).

### Lab work: a bench in two parts, nothing judged (the task sheet: the FRP grade 9 and 10 demonstrations)

**Part 1 «Centripetal force»** (48 points: the paper circle's radius 0.10, 0.15, 0.20, 0.25 m × the length 0.5 or
1.0 m × the ball × 1, 10 or 20 turns timed; each run ends 0.5 s after the bench is ready to read: the turns timed and
the light gate's first period shown, which a one-turn point reaches at the gate's second interruption). Instruments: a ruler for the paper circle's radius r, the pivot's height H above the paper
and its height h above the ball's centre (sighted on the moving ball: ±1 mm), the number of turns timed, a stopwatch
(it starts with the launch; ±0.1 s, the reaction), the light gate (its timer's last period, 1 ms; its first period is
the second turn, since the ball starts in the beam, and once the shrinking circle carries the ball clear of the beam
the timer keeps its last period), a balance (0.01 g). Columns: r, H, h, n, t, T = t / n, T (light gate), m,
m·4π²r/T² from the stopwatch and from the light gate, m·g·r/h and m·g·r/H. The plot: m·4π²r/T² (light gate) against
m·g·r/h with a line through the origin; «Computed for this bench»: the slope 1 of a point ball without air, and the
engine's 0.99967 from the light gate's first period on 15 of the 16 set-ups (the wooden ball on the 1.0 m thread at
0.25 m misses the beam at its second pass already; their own ratios 0.99089–0.99977).

**Part 2 «The dynamometer»** (on the conical pendulum's 18 points): the paper circle's radius, the pivot's height above
the ball held at rest over the circle, the balance, a school dynamometer (1 N, 0.02 N divisions, an assumption) pulling
the ball sideways at rest over the circle (the engine's static balance of the moments about the pivot,
`Pendulum.static_pull`), the same dynamometer tied into the thread while the ball circles. The plot:
the pull against m·g·r/h, a line through the origin; «Computed for this bench»: the slope 1 − ρ_air/ρ_ball (0.99985
steel, 0.99828 wood).

## 2. The ways of the bench (computed in the atlases, asserted by the tests on the built atlas)

The 0.5 m thread, r = 0.20 m, the steel ball, unless said; the readings as the instruments give them at the end of the
turns timed.

| # | what the student does | what follows (the run's numbers) |
|---|---|---|
| 1 | takes H, the pivot's height above the paper, for h | m·g·r/H is 12.3 % below m·4π²r/T² (the ball's centre circles 64 mm above the paper); 2.4–17 % over the set-ups where the light gate has a fresh period (larger for the shorter thread and the wider circle) |
| 2 | times 20 turns of the light ball | its circle shrinks by 28 % and the cone deepens: m·4π²r₀/T̄² lies 2.8 % below m·g·r₀/h₀ (1.6 % above m·g·r₀/h with h read at the end); 0.4–5 % over the wooden set-ups; the steel ball's 20 turns stay within 0.7 % |
| 3 | reads the dynamometer in the thread for the centripetal force | 0.721 N against the pull's 0.2885 N: the tension is m·g/cos θ, its horizontal part the centripetal force |
| 4 | the right way: r and h at the ball's centre, the light gate's first period (the second turn) or a later fresh one | within 0.05 % for the steel ball, 0.9 % for the wooden one (the moment its sphere first touches the beam shifts as it drifts inwards); after 20 turns the steel ball's gate with the paper circle's r and the h of then still agrees within 0.1 % on 7 of its 8 set-ups: the period depends on h only |
| 5 | times one turn by hand | ±0.1 s of 1.36 s: T ±7.4 %, the force ±15 % (±10 % on the 1 m thread); 10 turns: ±1.5 % |
| 6 | takes the dynamometer for the light ball | the wooden ball's pull is 0.0257 N, about one division |
| 7 | reads the light gate after the ball has left its beam | the timer still shows the period of the last turn it saw: the wooden ball's centre passes more than 12.7 mm inside the beam from its 3rd–13th pass on (on the 1.0 m thread at 0.25 m from its 2nd: no period at all), the steel ball's on the 1.0 m thread at 0.25 m from its 19th; with that old period and the h of then m·4π²r/T² is −1.7 … +6.5 % off m·g·r/h (14 of the 48 set-ups at the turns timed) |

## 3. The model and what the run computes

* **The pendulum** (`engine/bench.py` over `lfphys.core.mechanics.oscillators.Pendulum`): a sphere of 25.4 mm (a steel
  bearing ball, 7850 kg/m³, 67.35 g; or a wooden ball, 700 kg/m³, an assumption, 6.01 g) fixed to a massless thread, its
  centre l = 0.3–1.0 m from a fixed pivot, as a rigid body: du/dt = w × u, (I + I_A)·dw/dt = τ, I = m(l² + 2r_b²/5);
  the gravity g = 9.81571 m/s² (the WGS 84 normal gravity at 55.75° N, `earth_frame.normal_gravity`); dry air at 20 °C
  and 101 325 Pa (`core.data`): the buoyancy, the added mass (C_A = ½), the ball's drag by Morrison's curve of a smooth
  sphere at its own Reynolds number (about 1560 at r = 0.20 m on the 0.5 m thread), the thread's drag (0.3 mm, an assumption) element by
  element by Sucker & Brauer's cross-flow correlation; the thread's tension at the ball; DOP853 with the events «lap»
  (the ball's centre passes the start's azimuth) and the work of every force carried; the air at rest (§5).
* **The start**: the ball on the circle r₀ with the steady speed of this pendulum without air drag, along the circle.
  The run is integrated in segments of whole turns (each from the ball's last pass over the start's mark in the one
  before), so that
  what is shown is never recomputed and the segments are the same whatever the run asks for (tested: a run of 4 s
  segments is the run in one segment within 10⁻⁹).
* **The bench's geometry**: the paper lies H = l + 12.7 mm + 10 mm below the pivot (the ball hanging at rest clears it by
  10 mm; the circling ball, higher, never reaches it).
* **The light gate** (`bench.Gate`, an assumption of the bench): a light barrier at the start's mark whose beam is a
  vertical line through the ball centre's start position (radius r₀), from an emitter lying on the paper up to a
  receiver held from outside the circle halfway between the start's height and the pivot. So placed, neither the ball
  spiralling inwards and downwards nor the thread sweeping its cone can strike it (a gate set upright across the path
  would be struck by the wooden ball once it moves 17 mm inwards; a beam reaching inside the circle at the ball's
  height is crossed by the thread once the ball sinks below it). The beam is taken as a line (a real one is about a
  millimetre wide); it is interrupted when the ball's sphere touches it, the moment found on the run's own path; a pass
  whose centre stays farther than the ball's radius, 12.7 mm, from the beam is no interruption. The timer shows the time
  between its last two interruptions and keeps it until the next one; the ball starts with its centre in the beam, so
  the first period is the second turn.
* **The cut** (`bench.Cut`): the thread parts at once when the ball passes the mark; from its position and velocity
  there the ball flies in the same air (`lfphys.core.mechanics.fly`: the drag by the same curve, the buoyancy, the added
  mass) until its bottom touches the paper.
* **The readings**: T of the last turn from the ball centre's passes of the start's azimuth (Explore's readout, the
  run's own), the light gate's period from its interruptions (Lab work's instrument); F = m·4π²r/T² with the radius at
  the last pass; m·g·r/h with the cone's height there; the pull holding the ball at rest on the circle, (m −
  m_air)·g·tan θ₀: the engine's static balance of the moments of the weight, the buoyancy and the pull about the pivot
  (`Pendulum.static_pull`).

## 4. How we know this is right («How we know this is right»)

Every point carries: the same pendulum without air drag integrated for one turn against the closed form 2π/φ̇ (with the
ball's own moment of inertia, the buoyancy and the added mass; ≤ 3.3·10⁻¹² measured, the tolerance 10⁻⁹) and its
radius kept; the energy balance E_k + E_p + Q = E₀ along the run (≤ 2.3·10⁻¹⁰ measured, the tolerance 2·10⁻⁸, the
engine's stated error over 100 periods with drag); the ball's Reynolds
numbers inside the drag curve's range; after a cut, the landing on the line of the velocity at the cut (10⁻¹⁷ m), the
flight's time and distance against its second method (its equations in the velocity's angle, 10⁻¹²) and its energy
balance. Values, not checks: the point ball's formula 2π√(h/g) beside this pendulum's 2π/φ̇ (+0.024 % on the 0.5 m
thread), the first turn against the drag-free circle (+0.009 % steel, +0.09 % wood), the energy given to the air (the
ball's and the thread's), the thread's correlation's range, the history force's bound, the Earth's rotation, the ball's
attachment, the added mass's band.

## 5. What stays an idealisation (stated in the drawer; sizes computed)

* **Still air.** The air around the circle is taken at rest at every turn (the engine's model: a fluid at rest at every
  instant). The ball passes, each turn, through the air its own last pass set moving a turn earlier, about 50 of its
  diameters back along nearly the same path, and the momentum the drags give the air builds up a swirl around the circle; neither is
  modelled. Moving with the ball, they would lower its speed through the air and so its drag after the first turn: the
  shrinking after many turns (§1's −3.22 % and −28.0 %, the bands below, Explore's 30 s) is the quasi-steady still-air
  model's, probably an upper value, not a prediction to its digits; the first turn meets fresh air. An
  order-of-magnitude estimate, a hypothesis not computed by a flow solver (the review R-AB4a, `../../STATUS.md`): the
  4.1 mN·s the drags give the air in 20 turns of the steel ball on the 0.5 m thread, kept in a ring of air 0.1–0.3 m
  across around the 1.26 m circle, would turn as a swirl of 0.27–0.03 m/s (29–3.3 % of the ball's speed), a drag lower
  by 50–6.5 %.
* The thread's diameter, 0.3 mm (no maker prints it): with 0.2 mm the steel ball's circle shrinks by 3.04 % in 20 turns,
  with 0.5 mm by 3.55 % (3.22 % at 0.3 mm; 2.39 % without the thread's drag); the wooden ball 26.8 / 30.1 % (28.0 %).
* The wooden ball's density, 700 kg/m³ (oak; common woods 600–900 kg/m³, 5.15–7.72 g): its circle shrinks by 31.4 % or
  23.1 % in 20 turns.
* The start at the drag-free circle's speed, along the circle (a hand start is never so exact): the ball sways about its
  spiral by up to 0.03° (steel) and 0.33° (wood) in its velocity's direction.
* The history force (the air's unsteady flow) is not part of the motion: Basset's creeping-flow kernel bounds its work
  over the first 10 turns by 0.4–2.9 times the drags' loss (1.07 times on the 0.5 m thread at r = 0.20 m, steel): a
  bound, not an estimate.
* The light gate's geometry (§3): an assumption of the bench; a gate placed otherwise would lose the ball at other
  turns.
* The added mass's coefficient ½ (a sphere's steady value): Stokes's oscillating sphere gives 0.95 at this rate, the turn
  3.5·10⁻⁵ longer (steel), 3.9·10⁻⁴ (wood).
* The Earth's rotation is left out: about Ω·sin φ / φ̇ = 1.3·10⁻⁵ of the turn's rate, in opposite senses for the two
  directions of motion (an estimate).
* The ball fixed to the thread (as on a knot): on a point attachment it would be a second pendulum, the period
  differing by 1.3·10⁻⁶ (the engine's `double_pendulum_correction`).
* The thread massless, straight and inextensible; the pivot fixed and frictionless; the dynamometer in the thread reads
  its tension (its own mass and stretch left out); the cut parts the thread at once; the ball's spin after the cut is
  not followed (its Magnus force would move the landing by at most 14 µm, 4.6 µm out of the velocity's plane: the
  review R-AB4a's computation with the engine's `theories.models.magnus`, run on all 16 set-ups of «Cut the thread»); the ball stops where it lands.
* The stopwatch's error: a start and a stop by hand scatter by about 0.1 s (S03's source: D. A. Faux, J. Godolphin,
  Am. J. Phys. 87, 110 (2019)); the balance's 0.01 g and the dynamometer's 0.02 N divisions are assumptions.

## 6. Sizes and cost

Measured on the private build of 2026-12-20 after the review R-AB4a (`site/record.py --world s04_circular_motion`;
Docker, one core of an i9-9900K, the host shared and loaded): the whole world 4.21 MB (target 12 MB), 0 points refused,
181 s of CPU (the same physics on a quieter host: 94 s): Watch `turns` 0.085 MB (580 frames), `wood` 0.087 MB (580),
`cut` 0.076 MB (840); Explore «Conical pendulum» 18 points 1.44 MB (the largest point 82.5 kB; 67 s of CPU), «Cut the
thread» 16 points 0.18 MB (16.2 kB; 5 s); Lab work part 1 48 points 2.35 MB (104.2 kB; 100 s), part 2 on the conical
pendulum's atlas. A point carries a frame every 1/20 s (1/120 s in «Cut the thread»): the ball's position, velocity,
acceleration and the tension, the readouts and the light gate's display; the path's samples every 1/60 s as 16-bit
tables.

## 7. Tests

`tests/test_s04_circular_motion.py`: the registry and the task sheet; the segments against one run; the drag-free circle
against its closed forms; the light gate against its closed forms on a drag-free circle (its edge 2·asin(r_b/2r₀)/φ̇
before the centre, a circle 12.7 mm inside the beam missed) and on the spiral; the cut flight against its second method;
quick points of every screen with every check ✓; the ways on those points; the Watch captions against runs of their
presets; the README's numbers (the bands, the slope 0.99967 and its range, the stopwatch's way 5, the history bound
1.07, the Earth's 1.3·10⁻⁵); with `LFVIZ_S04_ATLAS=<recordings folder>` every built point, every way on the built
atlas (the gate's fresh, kept and missing periods), Explore's two forces at every frame, the checks' ranges, the
dynamometer part and the captions against the recordings. `tests/s04_screens.mjs`: the view's layout in a browser (the scene and the insets apart,
the labels inside, the readouts over a phone's corner clear of the scene, the captions clear of the scene). In Docker:
`python3 -m pytest s04_circular_motion/tests` from `visualizations/`.

## 8. Sources

The engine's: `lfphys/sources/oscillators_2026-12-19.md` (the pendulum; Sucker & Brauer's correlation as printed by
Martin 2002; Lamb's Hydrodynamics for the cylinder and the sphere), `lfphys.theories.models.drag_quadratic` (Morrison's
sphere curve), `lfphys.core.mechanics.earth_frame` (WGS 84). The curriculum: the Russian federal programmes of 2025
(grades 7–9 and 10–11), AQA 7408 v1.3, the AP Physics 1 CED (the design's Appendix B). Open items: `../../STATUS.md`.
