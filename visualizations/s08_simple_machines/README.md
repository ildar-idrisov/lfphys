# s08 · Simple machines: the lever, pulleys and the inclined plane

School demonstration (FRP grades 7, 9 and 10; AP 1 units 5 and 6; IB A.4; AQA 7408 3.4.1.2) of the AB4 design
(`../../lfphys/sources/explore_AB4_2026-12-19_design.md` §4.3, step W08). Three benches of real kit, computed by the
engine's `core.mechanics.rigid` with the dynamometers of `theories.models.instruments_mechanical` and the friction of
`core.data_friction`: a lever on a ball bearing, pulleys with their own weight and friction, and a block dragged up a
board through a dynamometer. School physics, no law parameter; every number on the screens is the run's.

## 1. The bench

| part | what its maker prints (read 2026-12-23) | what the bench assumes (band) |
|---|---|---|
| lever: 3B Scientific 1008539 «Law of the Lever Apparatus» | «Length of lever: 1 m», «Mass of lever: 0.458 kg», «Number of holes: 21», «Separation of holes: 50 mm», «Set of weights: 10x 50 g»; a ball bearing; «Fasten the lever arm to the ball bearing in the last bore hole … the weight of the lever arm must be taken into consideration (0.458 kg corresponds to 4.49 N)» | the bearing's starting torque τ₀ = 2 mN·m, independent of the load (0–5 mN·m; LD's ball-bearing lever 342 60 «only reacts at a torque of approx. 0.2 N/cm», read as N·cm); the arm's centre of mass at its middle hole (the balance weight set as the sheet asks) |
| dynamometers: FIPI's school 5 N (the lever, the pulleys) and 4 N (the incline) | range 5 N or 4 N, division 0.1 N; ±0.05 N (a textbook's table), so the band ±0.1 N of FIPI's tasks | the scale's length 100 mm (60–120 mm), so k = 50 and 40 N/m; moving parts 6 g, spring 2 g; zeroed hanging (the habit) unless the bench says «zeroed as it is used» |
| pulleys: LD 340 911 in LD 342 23 | «Effective pulley diameter: 50 mm», «friction bearing», «Plug and socket diameter: 4 mm each»; 342 23 «Max. load: 5 N» | each pulley 20 or 50 g with its share of the bridge and the hook (342 23's movable block is a pulley bridge 340 930 with the load hook 340 87), of it the turning sheave 10 g (5–20 g) and the rest the frame, which hangs on the sheave's axle with the load (a fixed pulley's frame hangs from the stand); the 4 mm pin taken as the journal, plastic on steel μ = 0.3 (0.2–0.4); the 2 + 2 tackle of four 340 911 |
| block: PASCO ME-9807 | «felt on two sides», «13 cm x 5 cm x 1.7 cm», «Approximate Mass: 110 g»; FIPI's loads (100 ± 2) g | a board 1.0 m long, 20 mm thick; the felt a strip on the board; the block starts 5 cm from the board's lower end; the hand at 5 cm/s along the board (2–10 cm/s) |
| friction (`core.data_friction`) | wood on wood 0.28 / 0.17, wood on felt 0.29 / 0.22 (μ_s / μ_k: one class measurement of both, Elert's spx-02, no method or spread printed); every value read for wood μ_s 0.25–0.62, μ_k 0.17–0.48 | felt's band assumed (μ_s 0.26–0.64, μ_k 0.22–0.62: the wood spread carried over) |

g is the standard 9.806 65 m/s². [neutral] 3B's sheet writes «Hang 5 50 g weights (each approx. 2.5 N)»: the five
together weigh 2.45 N.

## 2. What is computed

* **The lever** (`rigid.Lever`): the moments about the pivot of the load (W·a), the arm's own weight at its middle
  (M·g·d: 0 with the bearing in the middle hole, 2.2457 N·m in the last one) and the dynamometer's pull at its angle φ
  from the vertical; the bearing's starting torque makes the pulls that hold the arm level a band (`Lever.band`); the
  pull read is the band's upper end (the arm lifted slowly to level), as the dynamometer shows it held at φ (its own
  parts load its spring by w·cos φ, w = (m_h + m_s/2)·g = 0.0686 N with the assumed masses).
* **The pulleys** (`rigid.Tackle`): every rope segment's tension from the sheaves' and the movable block's frame's weight
  and their axles' friction circles (a movable sheave's axle carries the load and the frame, not the sheave's own weight,
  which the rope carries; a fixed one's both segments and its sheave), the pull that lifts the load slowly, the holding
  band, and the energy ledger n·F·h = W·h + W_movable·h + the axles' heat (`lift_ledger`); the dynamometer pulled down
  over a fixed pulley hangs hook upwards (zeroed hanging it then reads 2w low).
* **The incline** (`rigid.Incline.drag` through `Dynamometer.drag`): the block on the board, Coulomb's static and
  kinetic friction, the dynamometer's spring, its moving parts' inertia (m_h + m_s/3) and weight (m_h + m_s/2) along the
  board, the hand at a constant speed; stick and slip as events; the pointer (`Dynamometer.trace`) on its stop at zero
  when the thread goes slack. The start's peak lies k·(A − Δ) above the reading at the slip's start (A = √(Δ² + V²/ω²),
  Δ = (μ_s − μ_k)·N/k): the hand stretches the spring while the block gets going; the mean over whole cycles is exactly
  W_t + μ_k·N (W_t the weight along the board of the block and the dynamometer's moving parts). The start: of the
  bench's board angles (10–45°) the block slides down by itself from 20° (above 15.6° on wood, 16.2° on felt), and the
  dynamometer's spring holds it before the hand moves; at 10° it holds by itself, the thread just taut, and the spring
  carries only the dynamometer's own moving parts (a thread cannot push), so zeroed along the board it reads 0 at the
  start. The readouts' references are the block's closed forms μ_s·N + W·sin α and μ_k·N + W·sin α (W the block's
  weight), what a dynamometer zeroed as it is used reads; zeroed hanging it reads w·(1 − sin α) less, and that closed
  form, μ_k·N + W·sin α − w·(1 − sin α), is a readout of its own in Lab work.

## 3. The screens

### Watch («Pulled up the incline»; its numbers are the run's, checked by `tests/test_s08_simple_machines.py`)

PASCO's 110 g block on a board at 30°, the school 4 N zeroed hanging, held along the board, at half speed: the block
starts at 0.262 s with the pointer at 0.77 N and jerks to 0.81 N (+0.046 N, 6 %); then it sticks and slips every
0.36 s between 0.51 and 0.81 N, 0.66 N in the middle. Read as the instruments read (the dynamometer to its division
0.1 N, the block's weight 1.1 N, h/l = sin 30°): the middle 0.7 N gives the efficiency 78.6 %, the start's 0.8 N
68.8 % (the unrounded pointer, 0.664 N and 0.767 N: 81.2 % and 70.4 %, and 77.3 % zeroed along the board). Zeroed
hanging and held along a board at 30° the dynamometer reads 0.034 N low, 0.34 of a division: zeroed along the board
the middle still reads 0.7 N. The second recording: the same on felt (0.271 s, 0.78 → 0.84 N); read to its division
the middle is again 0.7 N, 78.6 %: with the 110 g block alone the dynamometer does not tell felt from wood (unrounded
0.711 N against 0.664 N: 75.9 % against 81.2 %, 72.4 % zeroed along the board).

### Explore

* **Lever** (static; 24 points): the load's arm 0.10, 0.15, 0.20, 0.25, 0.30 or 0.40 m, 100 or 200 g, the bearing in
  the middle or the last hole; the dynamometer upright at the arm's right end. 100 g at 0.2 m: 0.3963 N (it reads 0.4 N)
  in the middle hole, its band ±0.004 N; in the last hole 2.4439 N, while W·a/l without the arm's weight is 0.1961 N.
* **Pulleys** (static; 18 points): a fixed pulley, a movable one or the 2 + 2 tackle, 100, 200 or 300 g (FIPI's three
  loads), pulleys of 20 or 50 g; zeroed as it is used. The movable pulley of 50 g lifts 100 g with 0.7513 N (W/2 is
  0.4903 N): 65.3 %, the pulley's own lift takes 32.6 % of the hand's work and the axle 2.1 %; of 20 g 0.6008 N, 81.6 %.
  The 2 + 2 tackle of 50 g pulleys: 0.5505 N, 44.5 %. The sheave's assumed share (5–20 g of the 50 g) moves the movable
  pulley's pull by 0.0017 N (0.7502–0.7518 N), the axles' μ (0.2–0.4) by 0.0096 N (0.7463–0.7559 N).
* **Incline** (time, 10 s; 24 points): 10°, 20°, 30°, 45°, wood or felt, 0–200 g on the block; zeroed as it is used.
  The efficiency by the mean reading equals sin α/(sin α + μ_k cos α): wood 50.9 / 68.2 / 77.3 / 85.5 %,
  felt 44.5 / 62.3 / 72.4 / 82.0 %; by the reading at the start (μ_s) wood 38.6 / 56.5 / 67.3 / 78.1 %.

### Lab work (three parts; nothing hidden, nothing judged)

The ways through the bench and what each gives, read as the instruments read them on the built atlases (each a test):

| part | way | what it gives |
|---|---|---|
| 1 Equilibrium of a lever (FRP 7, FRP 10) | the dynamometer held at an angle φ (an axis over φ = 0–40°) | 200 g at 0.3 m, the bearing in the last hole: 2.8, 2.9, 3.0, 3.3, 3.7 N at 0, 10, 20, 30, 40°; F·l·cos φ stays 2.80–2.86 N·m against W·a + M·g·d = 2.834 N·m, F·l grows to 3.7 N·m |
| 1 | the arm's own weight forgotten with the bearing in the last hole | 100 g at 0.10–0.40 m reads 2.3–2.6 N against W·a/l = 0.098–0.392 N; the line of F·l against W·a has the intercept 2.23 N·m (the arm's 2.2457 N·m), in the middle hole 0.00 |
| 1 | the bearing's friction | the band of pulls ±0.004 N (middle hole), ±0.002 N (last hole): far below a division |
| 2 Work with pulleys (FRP 9) | the pulley's mass forgotten | the movable pulley of 50 g with 100 g reads 0.8 N over s = 2h: 61 % (the run's 65.3 %), not 100 % less «friction»: the axle takes 2.1 %, the pulley's lift 32.6 %; its pull 0.7513 N lies just above the half mark, so over the axles' assumed μ (0.7463–0.7559 N) it reads 0.7 or 0.8 N (70 or 61 %); of 20 g it reads 0.6 N: 82 % (the run's 81.6 %) |
| 2 | the dynamometer zeroed hanging, pulled down over a fixed pulley (hook upwards) | it reads 0.9 N for 100 g (the rope's 1.0291 N): η 109 %; the 2 + 2 tackle of 20 g pulleys 0.2 N: 123 % |
| 3 Efficiency of an incline (FRP 7) | the reading at the start's jerk | wood, 30°, 110 g: the jerk 0.8 N against the middle 0.7 N: η 68.8 % against 78.6 % |
| 3 | h and l from the board's ends | the board's upper end 0.193 m above the table at 10° (its top surface's corner) against the block's rise over its travel, sin α: H/L is 11.3 % larger at 10°, 2.0 % at 45° |
| 3 | the dynamometer zeroed hanging, held along the board | it reads w·(1 − sin α) low, 0.057 N at 10°, more than half a division: 110 g on wood at 10°, the middle reads 0.3 N against 0.4 N zeroed along the board, η 63.7 % against 47.8 % (the rounding to the division enlarges the effect: unrounded the mean 0.311 N against 0.368 N, η 60.2 % against 50.9 %); the readouts set the mean beside μ_k·N + W·sin α and beside the closed form zeroed hanging |

The task sheet (`worksheet.html?demo=s08_simple_machines`) names the FRP labs and offers four variants (grade 7 lever,
grade 7 incline, grade 9 pulleys, grade 10 a body with an axis and its own weight).

## 4. Checks (the drawer «How we know this is right»)

Every point checks the engine against closed forms: the lever's frictionless pull against (W·a + M·g·d)/(l·cos φ)
(10⁻⁹) and half its band against τ₀/(l·cos φ); the dynamometer's offset against w·(cos φ − 1); the pulleys'
frictionless pull against (W + W_movable)/n and the hand's work against the ledger (10⁻⁹); the incline's pull at the
start against μ_s·N + W_t (10⁻⁹), the stick–slip period against (π + 2·atan(V/(ωΔ)))/ω + 2Δ/V and the mean over whole
cycles against W_t + μ_k·N (10⁻⁶; measured ≤ 2·10⁻¹²), the start's peak against k·(A − Δ) (10⁻⁸), the energy ledger
(10⁻⁸); the incline's dynamometer zeroed hanging or as it is used against w·(sin α − cos ψ₀); where the thread would
go slack in a slip the cycle's closed form does not apply and the drawer says so (no set-up of the bench does). Info rows
show each assumption's band: the bearing's τ₀ (at most 0.1 of a division), the axles' μ, the sheave's share of a
pulley's mass, the friction band and the hand's speed (the start's peak at 30° 0.009–0.14 N over 2–10 cm/s, 0.046 N at
5 cm/s).

## 5. What stays an idealisation (also `STATUS.md` V60)

Coulomb friction with one μ_s and one μ_k per pair (a class's measurement; the bands shown); μ_k independent of the
speed and μ_s of the time at rest (the stick–slip's period and swing depend on them, its start and mean do not); the
ball bearing as a load-independent starting torque (assumed); the pulleys' masses, their split into the sheave and the
frame, and the axles' friction assumed; ropes
inextensible, massless, perfectly flexible; the dynamometers' spring linear, their scale lengths and moving masses
assumed, their housing friction not modelled; the hand's speed imposed; the block does not tip.

## 6. Costs and tests

Measured on 2026-12-23 (a private build after review R-W08, Docker, CPU, 2 CPUs): 2.23 MB (2 231 432 B; design 1.12):
Watch `pulled` 43 kB and `pulled_felt` 47 kB (500 frames each), Explore «Lever» 44 kB, «Pulleys» 33 kB, «Incline»
620 kB, Lab `lab.lever` 131 kB, `lab.pulleys` 78 kB, `lab.incline` 1 235 kB; largest point 28.7 kB; 0 refused; about
18 s of CPU, 27 s of wall (design 0.04 h).
Tests: `tests/test_s08_simple_machines.py` (the kit's printed values; the worlds against closed forms written in the
test; the instruments' measurables, the formula columns, the controls' labels, the variants, the stops, the checks'
tolerances and the info rows; every way above and the Watch numbers and captions, with
`LFVIZ_S08_ATLAS=<recordings folder>` on the built atlases; every built point's checks) and `tests/s08_screens.mjs`
(the bench inside its canvas at every point and position, the dynamometer at its computed angle, its pointer on the
frame's reading and the weights drawn the frame's load, the rope's segments vertical, the block at its start plus the
frame's travel, the plot's samples up to the moment shown and reaching it, «the plot» offered only on the incline, the
phone layout).

## Sources

3B Scientific, shop page and instruction sheet 1008539 (01/13); FIPI's methodological materials (2015, 2026); LD
Didactic's pages of 340 911, 342 23 and the sheet 342 60; PASCO ME-9807; G. Elert, The Physics Hypertextbook,
«Friction»; the Smithsonian Physical Tables (1910) and the engine's record `../../lfphys/sources/rigid_2026-12-23.md`.
The downloaded texts are kept outside the repository; no e-mail or personal identifier was sent with any request.
