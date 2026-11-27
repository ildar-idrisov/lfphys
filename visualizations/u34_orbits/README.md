# u34 — Orbits and clocks: general relativity and Newton

**English** | [Русский](README.ru.md)

One test body orbits a central mass. The run computes the orbit from the body's initial data under the world's law
of gravity, reveals it as the world's time reaches it, and measures on its own orbit what the owner wants to see:
the advance of the periapsis (Mercury's 43″ per century, strong precession near a neutron star, the instability
inside the ISCO), the fall through the horizon, and the body's clock against the clock of a distant observer.
The visualization is a wrapper over the engine `lfphys` (`lfphys/LAYERS.md`): its own code is the time line,
the segments, the measurements and the drawing.

## The screens: "Watch", "Explore", "Spinning hole", "Inspiral" and "Lab work"

The demonstration opens as one page with five tabs (`run.html?demo=u34_orbits&screen=…`; EX2 design
`../../lfphys/sources/explore_EX2_2026-11-18_design.md` §2, EX2b design
`../../lfphys/sources/explore_EX2b_2026-11-27_design.md` §4, §5; below 1000 px the three Explore screens fold into one
select of the top bar). All of them show the world's own view, cleaned: the orbit
plane and, beside it, the plots r(t) and 1 − dτ/dt, each with its explanation in a band of its own above it, never over
the picture. The quick bar, the toolbar and the actions are left out; what they switched is "Show": "Newton's orbit",
"GR radii", "periapses and their rays", "plots r(t) and 1 − dτ/dt", "follow the body" (on EX2b's screens also "the
twin, launched the other way round" and "plots p(t), e(t) and the separatrix"); "⌖ orbit" stays as a button.
The checks, "Physics of this world", the panels "Orbit" and "Clocks", the events and where the data come from fold into
"How we know this is right", in Lab work the same as in Explore. Below 1000 px the orbit plane is the picture at the
top; in Explore and Lab work the plots and the explanations fold under it ("▸ Plots r(t) and 1 − dτ/dt, and what the
lines are"), in Watch, which has no controls, the plots stay open right under the plane, both above the time bar, and
the caption and the explanations follow (review R2-P F17); Explore's readouts are set in a row under the plane, two to a
row, not over its corner (STATUS V53 (p)). On a server, "▶ Compute live" opens the full
player (every parameter, the quick bar, "push ±5 %", "↻ launch") with the screen's set-up. Times on the screens are in
GM/c³ ("Time on the panels": "units of GM/c³"), so the numbers do not depend on the mass; Watch's story is in seconds.

**Watch: "A rosette, a closed ellipse and a fall"** (recording `story`, preset "Black hole 10 M☉: a rosette beside
Newton's closed ellipse": r₀ 20 M at 1.1 of the circular speed, Newton's ghost on; 40 s at 20 frames per second). The
view keeps one scale for the whole recording (the extent of every trail of the story, Newton's ellipse from 20 M reaching
41.0 M) and leaves a band under the pictures as high as the story's longest caption, so no caption covers the orbit,
the plots or their axes. The captions (◀◀ / ▶▶ and the ticks on the timeline), each no later than what it describes:

| at | script | caption | its event (played time) |
|---|---|---|---|
| 0 s (the playback waits 3 s) | speed 0.00833 world s per played s | "A small body is launched from 20 M (M = GM/c² ≈ 14.8 km for this black hole of 10 M☉) at 1.1 times the circular speed. Solid: its orbit by general relativity; dashed: Newton's orbit from the same start." | the launch, 0 s |
| 3.5 s | — | "Watch the closest point, the periapsis (diamond). Newton's ellipse comes back to it after one turn and closes on itself." | Newton's periapsis, 6.30 s |
| 5.5 s | — | "In general relativity the body comes back to its closest point about 52° further on: the orbit turns." | periapsis 2, 6.00 s (52.155°) |
| 8.5 s | — | "The plot 1 − dτ/dt is the body's clock: how much slower it runs than a distant clock. At the periapsis it lags by 8.4 %, from gravity and speed together." | the plot, from 0 s (0.0838) |
| 13 s | — | "Each turn adds the same advance: after three turns the periapsis has moved by about 156°, and the orbit draws a rosette." | periapsis 4, 18.0 s (156.466°) |
| 19 s | r₀ 10 M | "Launched again, closer: from 10 M at the same 1.1 of the circular speed. The advance grows to about 120° per turn, and at the periapsis the body's clock lags by 17.6 %." | periapsis 2, 22.05 s (120.362°; 0.1760) |
| 29 s | r₀ 7 M, speed 0.95; speed 0.00139 | "Now from 7 M with 5 % less than the circular speed, played 6 times slower: this orbit has no closest point outside the horizon, and the body falls in. Newton's body, from the same start, keeps orbiting." | the fall, 29–32.75 s |
| 31.5 s | — | "For a distant observer the body only approaches the horizon (the computation stops 2·10⁻⁶ M above it). The body's own clock goes on: 2.59 ms from 7 M to there, and 36 µs more through the horizon to r = 0." | the stop, 32.75 s (τ 2.590 ms; 35.8 µs inside) |

"More recordings": `rosette` (r₀ 20 M at 1.2: out to 69.7 M, 40.9° per orbit, 204.5° after five orbits), `mercury`
(0.1035″ per orbit, 42.98″ per Julian century, 0.414″ after four orbits) and `plunge` (a circle at 5.5 M inside the
ISCO slowed by 0.5 %: the stop after 3.19 ms of the body's clock, r = 0 after 3.23 ms), each with its captions, timed
the same way (`tests/test_u34_screens.py` checks every number against the recording).

**Explore: start radius and speed** (35 points). Two sliders, "Start radius r₀, M" (7, 8, 10, 12, 15, 20, 30) and
"Speed, × circular" (0.9, 0.95, 1, 1.05, 1.1), stop only at these values; each point is a run of the preset "Black hole
10 M☉: a rosette (periapsis 20M)" with Newton's ghost, at its radial period in 8 played seconds (the point's own speed,
from the engine's quadrature; a circle's turn, a Kepler period where there is none; "slow" a quarter of it), until three radial periods (four periapses, the launch's included), three turns of a circle or
the fall. "▶ Launch" flies it from t = 0; the last three orbits stay as faded traces labelled with what differs
("Start radius r₀ 10 M"). Readouts: "Advance per orbit" (exact formula), "Radial period" (quadrature), "τ/t over whole
periods" (without the integrator: √(1 − 3M/r) on a circle, the quadratures' τ_r/t_r of a radial period on an ellipse)
and "Body's clock at r = 0" (without the integrator), each the run's own measurement from its events beside its
reference. What changes visibly: the advance per radial period from 33.0° (30 M, 1.1) to
255.7° (7 M, 1.05); every start below the circular speed at 7 and 8 M, and at 0.9 at 10 and 12 M, falls in while
Newton's ghost stays on an ellipse; at 10 M and 0.95 the body dips to 6.13 M and whirls 438.5° per radial period
(zoom-whirl); at speed 1 a circle.

**Explore: "Spinning hole"** (EX2b, design `../../lfphys/sources/explore_EX2b_2026-11-27_design.md` §4.5; 70 points).
A select "Spin and direction" (a = 0; 0.5, 0.9 and 0.99, each prograde and retrograde) and the sliders "Start radius r₀"
(3, 5, 7, 10, 15 M) and "Speed" (1, 1.1 × circular), with the twin on: the same launch the other way round, dashed teal.
The speed is measured in the ring frame (the zero-angular-momentum frame of *Exploring Black Holes*, ch. 19, the only
local frame that exists down to the horizon; at a = 0 the static observer's), as a fraction of the circular speed of the
chosen direction, of c inside that direction's photon orbit. A point stops after two radial periods (three periapses), two
turns of a circle, at the horizon, or once an unbound orbit is beyond 10 r₀ (the event "far"; the escape itself, at
1 000 r₀, can be 10⁴ M later). Readouts: "Advance per orbit" (KerrOrbit's closed form 2π(|Υ_φ|/Υ_r − 1)), "Radial
period" (2πΓ/Υ_r), "ISCO of this direction", "Launch speed in the ring frame". The plane shows the outer horizon r₊, the
ergosphere shaded from r₊ to 2M, this direction's photon orbit and ISCO solid and the other direction's dashed. What
changes visibly: the advance per radial period with the spin is smaller and against it larger (at 10 M and 1.1: 79.2°
at a = 0.9 prograde, 120.4° at a = 0, 159.0° retrograde); with a = 0.9 or 0.99 a prograde orbit lives at 3 M (323.7° and
292.8° per radial period), where a retrograde start has no circular orbit (refused: 1.0 c and 1.1 c are not below c,
8 points); against the spin the circle at 7 M is unstable and 1.1 escapes. The unstable circles (a = 0 at 5 M; 0.5
prograde at 3 M; 0.5 retrograde at 5 and 7 M; 0.9 and 0.99 retrograde at 5 and 7 M, those at 5 M with E > 1) stay on
their radius for the two turns shown (rounding grows from 10⁻¹⁶), with the notice that they are unstable.

**Explore: "Inspiral"** (EX2b §5.5; 18 points). "Mass ratio q" (10⁻³, 10⁻², 3·10⁻²) and "Start" (a circle at 10, 15,
20 M, or 1.1 × circular there, which starts at (p, e) = (13.75, 0.375), (19.42, 0.295), (25.33, 0.267)). The body
radiates gravitational waves and spirals in: the adiabatic inspiral on the osculating geodesic (the leading-order fluxes
of Peters and Mathews averaged over an orbit), the transition near the separatrix p = 6 + 2e, the plunge on the last
geodesic, to the horizon. The whole inspiral plays in 25 seconds ("Playback pace": "a radiating body's whole inspiral in
25 played seconds", 6 frames per second): the plane draws the body's last two turns, the plots (behind the fold on a
phone) the osculating p(t) with the separatrix 6 + 2e(t), e(t), and the orbit's (e, p) beside the separatrix line.
Readouts: "Osculating semi-latus rectum p", "Osculating eccentricity e", "3.5PN flux ÷ leading-order flux at this p"
(how much the leading order overestimates the flux there), "Distant observer's clock at the separatrix". From 10 M,
q = 10⁻³ takes 564 turns, q = 10⁻² 58, q = 3·10⁻² 20 (there ε_sep = 0.044 at the start: the orbit average holds only
to p = 8.78, then the transition, E34R); the eccentric starts circularise to e = 0.04–0.20 where the adiabatic stage
ends. The drawer states at every point the leading-order flux against the 3.5PN test-mass flux at the start (0.958 at
p = 10, 0.936 at 20), the separatrix parameter at the start, and the transition's energy balance (2 % for a circle, up
to 12 % for an eccentric start: the least certain part).

**Lab work: the bench "Orbits and clocks"** (two parts; a bench, not a test: nothing is hidden and the app judges
nothing, EX2 §1.4). The task sheet quotes its basis verbatim: the CLEA laboratory "The Revolution of the Moons of
Jupiter" (Kepler's third law) and *Exploring Black Holes*, ch. 10 (the advance of the perihelion, its eq. (23) and
Query 11). Every instrument reads on every point of its part (a circle has no periapsis, so the radial clock and the
radius scales are part 2's, where every orbit is eccentric):

| part | grid | instruments | columns |
|---|---|---|---|
| 1 "Periods and clocks" | r₀ 7, 8, 10, 12, 15, 20, 30, 50, 100 M × speed 1, 1.1; four turns (a circle) or four radial periods | "Start radius on the console" (exact), "Turn counter" (exact), "Distant observer's clock, latched at each turn" and "Body's clock, latched at each turn" (0.1 GM/c³, ± 0.05) | r₀, n, t, τ, T = t/n, τ/n, M/r₀, (τ/t)² |
| 2 "The advance of the periapsis" | r₀ 20 … 3 000 M (13) at 1.1, Newton's ghost on; ten orbits | the console, the periapsis counter, "Protractor on the periapsis rays" (0.1°), "Fine scale on the periapsis rays" (0.01°), "Protractor on the rays of Newton's periapses", radius scales at the periapsis and the apoapsis (1 M, ± 0.5 M), a clock latched at each periapsis | r₀, n, N = n − 1, the turns, Δφ = turn·π/180/N (three ways), r_p, r_a, M/p = (r_p + r_a)/(2 r_p r_a), Δφ·p/M, t, T_r = t/N, a |

The protractors read the angle turned since the first periapsis, all turns included. "Computed for this bench" lists
the world's values: the exponent 3/2 of T against r₀ on circles, the intercept 1 and slope −3 of (τ/t)² against M/r₀,
6π for Δφ against M/p, the next order 6π(18 + ε²)/4 = 85.03 for these orbits, Newton's 0. The ways and what each gives
on the built atlases (deterministic: every student gets these numbers):

| way | outcome |
|---|---|
| circles, T against r₀, power law, read after four turns | exponent 1.4999990 ± 0.0000055 (A = 6.28321 ± 0.00015 = 2π) |
| circles read after one turn | 1.500014 ± 0.000022: errors four times larger |
| circles, τ/n against r₀ (the body's clock), power law | 1.535, χ²/ν 1.1·10⁶: the wrong clock |
| circles, (τ/t)² against M/r₀, line | 1.0000055 ± 0.0000085 and −3.00010 ± 0.00054 (Newton's 0 rejected) |
| eccentric orbits (1.1) in part 1, T against r₀ | 1.410, χ²/ν 9·10⁷ (1.46 from r₀ = 30 M): not because they are ellipses (in Newton's gravity a launch at 1.1 of the circular speed gives a = r₀/(2 − 1.1²) ∝ r₀, so T ∝ r₀^{3/2} exactly), but because near the hole a turn in φ is not a radial period (the periapsis advances), the orbit's shape changes with r₀, and t/n over whole turns in φ is not a whole number of radial periods |
| part 2, T_r against a, power law | 1.4975 ± 0.0007 (χ²/ν 10.8); from 300 M 1.4981 ± 0.0003: the radial period of an eccentric orbit is not 2πa^{3/2} |
| part 2, the 0.1° protractor after one orbit, r₀ ≥ 300 M, Δφ against M/p, line through 0 | 19.03 ± 0.24 (6π = 18.850) |
| the same from r₀ = 20 M | 20.00 ± 0.27, χ²/ν 16.6: 6πM/p outside its range |
| the 0.1° protractor after three orbits, r₀ ≥ 300 M | 19.00 ± 0.08 |
| the fine scale after ten orbits, r₀ ≥ 300 M, line through 0 | 18.947 ± 0.023, χ²/ν 14.9: data precise enough to show the next order |
| the same data, Δφ·p/M against M/p, line | intercept 18.846 ± 0.012, slope 89.2 ± 9.5 (85.03) |
| the same from 20 M | 18.839 ± 0.008, slope 94.1 ± 3.7, χ²/ν 0.45: the third order bends the line |
| Newton's protractor | 0.0° at every r₀ |

The teacher's variants (`&variant=`; nothing is locked): `kepler_circles`, `kepler_eccentric`, `advance_weak`,
`advance_strong`.

**Lab work, parts 3 and 4** (EX2b §4.5, §5.5). The task sheet names their basis, *Exploring Black Holes*, ch. 19
(the ring frame) and ch. 16 (the inspiral); to keep its first page on one A4 sheet its quotations are here, checked in the
downloaded texts: "The ring frame is the local rest frame of a ring rider who circles the black hole with map angular
speed" (ch. 19), "The spin of the black hole has a similar effect, a phenomenon sometimes called dragging of inertial
frames." (ch. 17), "As the two objects orbit, they emit gravitational waves, so the orbiting objects gradually spiral in
toward one another." (ch. 16). The epicyclic frequencies of Stella, Vietri & Morsink 1999 (eqs. (1), (2)) are named in
"Computed for this bench"; the procedures of parts 3 and 4 are their variants' (E–J).

| part | grid | instruments | columns |
|---|---|---|---|
| 3 "Frame dragging" | r₀ 20, 50, 100, 200, 300, 500, 700, 1 000 M × spin 0, 0.9; at 1.1 of the circular speed, the twin launched against the spin; until both have made ten orbits (the event "ten orbits") | the console's r₀ and spin (exact), "Fine scale on the rays of the 1st and the 11th periapsis (with the spin)" and the twin's (0.01°, ± 0.005°, each latched at its body's eleventh periapsis), radius scales at both bodies' periapses and apoapses (1 M, ± 0.5 M) | s_pro, s_retro, r_p, r_a and the twin's, p_pro, p_retro, p̄, Δ = (s_retro − s_pro)·π/1800, Σ = (s_retro + s_pro)·π/3600, Δφ_pro, M/p̄, Δ·p̄^{3/2}, Σ·p̄, p̄^{−3/2}, M/p_pro |
| 4 "The inspiral" | r₀ 20, 30, 50, 100, 200 M × q 0, 10⁻³, 10⁻² on a circle; until the eleventh turn | the console's r₀ and q (exact), the turn counter, "Turn clock": the first turn's period and the latest turn's (0.001 GM/c³, ± 0.0005), the distant observer's clock at the end of the first and of the latest turn (0.1 GM/c³), the coarse turn clock (0.1 GM/c³) | P₁, P_n, t₁, t_n, dP/dt = (P_n − P₁)/(t_n − t₁), r₀^(−5/2), dP/dt·r₀^(5/2), M/r₀, and the same from the coarse clock |

"Computed for this bench": 16πa = 45.239 (a = 0.9) for the intercept of Δ·p̄^{3/2} against M/p̄ and the slope of Δ
against p̄^{−3/2}; 6π for the intercept of Σ·p̄; −(192π/5)q = −1.2064 (q = 10⁻²) for the slope of dP/dt against r₀^(−5/2)
and the intercept of dP/dt·r₀^(5/2) against M/r₀, 3/2 of it for that line's slope. The ways and what each gives on the
built atlases (deterministic; `tests/test_u34_ex2b.py`):

| way | outcome |
|---|---|
| K1: a = 0.9, r₀ ≥ 300 M, Δ·p̄^{3/2} against M/p̄, line | intercept 45.17 ± 0.34 (16πa = 45.24), slope 405 ± 138, χ²/ν 0.04 |
| K2: Δ against p̄^{−3/2}, line through 0 | 46.13 ± 0.14, χ²/ν 2.9: the next order is visible (2 % at 300 M) |
| K3: the mean, Σ·p̄ against M/p̄, line | intercept 18.854 ± 0.013 (6π = 18.850): the spin cancels |
| K4: the prograde orbit alone, Δφ_pro against M/p_pro, line through 0, taken for 6π | 18.15 ± 0.07, χ²/ν 107: wrong, the spin's term is in it |
| K5: K1 from r₀ = 20 M | intercept 45.12 ± 0.09, χ²/ν 0.50: with the 1 M radius scales the strong-field point lies on the line in M/p̄ within its errors; Δ against p̄^{−3/2} through 0 from 20 M fails (χ²/ν 98) |
| K6: a = 0 | Δ = 0 at every r₀: no spin, no dragging (the twin is the mirror image) |
| I1: q = 10⁻², r₀ ≥ 50 M, dP/dt against r₀^(−5/2), line through 0 | −1.2439 ± 0.0077 (Birge-scaled; ratio 1.031 to −(192π/5)q), χ²/ν 244: the GR energy's 1 + 3/(2p) is visible |
| I2: the same, dP/dt·r₀^(5/2) against M/r₀, line | intercept −1.2045 ± 0.0019 (0.9985 of −(192π/5)q), slope 1.88 ± 0.09 times it (3/2 and the next term 12.4(M/p)²) |
| I3: from r₀ = 20 M | ratio 1.100, χ²/ν 1.6·10⁴: the strong field |
| I4: q = 10⁻³ from 50 M | ratio 1.030, χ²/ν 2.96: the same law ten times smaller |
| I5: q = 0 | dP/dt = 0 at every r₀: a test body does not radiate |
| I6: the coarse clock, q = 10⁻³, r₀ = 100 M | P₁ 6283.2, P₁₁ 6283.1: the change over ten turns, 0.077 M, is under a division |

The teacher's variants add `dragging_difference`, `dragging_single`, `dragging_strong`, `inspiral_peters`,
`inspiral_strong`, `inspiral_small_q`.

**Sizes and cost** (measured 2026-11-27 with EX2b, Docker `lfphys-viz`, CPU): Explore 2.79 MB gzip for 35 points
(largest 122 kB, the zoom-whirl at 10 M and 0.95), "Spinning hole" 1.96 MB for 62 points (8 refused; largest 72 kB; 4
frames per played second), "Inspiral" 1.87 MB for 18 points (largest 138 kB; 6 frames per played second, the last two
turns of 32 samples each; 301 s of CPU, q = 10⁻³ from 20 M at 1.1 alone 73 s for its 12 989 turns), part 1 0.69 MB,
part 2 1.70 MB (largest 134 kB), part 3 1.46 MB (largest 118 kB; 1.2 frames per played second), part 4 0.57 MB (2 frames
per played second); `story` 0.32 MB, `rosette` 0.30 MB, `mercury` 0.19 MB, `plunge` 0.07 MB; the world 11.92 MB (target
12 MB); about 6 minutes of CPU. Quantised for the screens, only the drawn trails (u16); the apsides, the measurables and
the checks are full precision.

## 1. World, live parameters, actions

| kind | parameter | meaning |
|---|---|---|
| world (law) | `gravity` | `GR` — Schwarzschild geodesics (core, standard); `newton` — Newtonian gravity (approximation outside the core; the world is flagged "MODIFIED PHYSICS") |
| world | `mass_msun` | central mass, 1 … 10⁹ M☉ (GM☉ = 1.3271244·10²⁰ m³/s², IAU 2015 B3). It sets the units: M = GM/c² (length), GM/c³ (time) |
| world | `radius_km` | radius of the central body; 0 = black hole (GR) or point mass (Newton). In GR it must exceed 2M |
| live | `r0` | launch radius in M (2.1 … 10⁸; the upper end admits Mercury, r ≈ 3.1·10⁷ M) |
| live | `speed` | launch speed as a fraction of the local circular speed (0 … 1.6) |
| live | `angle` | direction of the launch velocity from the tangential direction, −90 … 90° (+ outward) |
| live | `ghost` | show the other theory's orbit from the same initial data (display; does not change the world) |
| live | `time_units` | times on the panels in seconds or in GM/c³ (display) |
| world | `spin` | the hole's spin a/M, 0 … 0.999 (0: Schwarzschild; EX2b §4). Only a black hole in GR spins: a spin with Newton's gravity or a star of finite radius is refused with its reason |
| world | `q` | the body's mass ratio m/M, 0 … 0.1 (0: a test body; EX2b §5): the body radiates and spirals in. Refused with Newton's gravity, a star, or a spinning hole (an inspiral around a spinning hole is not modelled, design §12 item 2) |
| live | `direction` | prograde (with the spin; anticlockwise on the picture) or retrograde |
| live | `ghost_kind` | what the ghost is: the other theory's orbit, or the twin (the same launch the other way round) |
| display | `pace` | the default playback: one radial period (a circle's turn) in 8 played seconds, or a radiating body's whole inspiral in 25 (a display scale from the averaged rates integrated to the separatrix, not a measurement) |
| action | "Push" (`boost`, `dv`) | at the current moment, the speed measured by the static observer is multiplied by 1 + dv along the motion (−1 ≤ dv ≤ 1); the body's clock runs on |
| action | "New launch of the body" (`relaunch`) | the body is launched again from the live initial data at the current moment; its clock starts from zero |

A change of `r0`, `speed` or `angle` applies at once: the body is launched again at the current world time, at
radius r₀ on the current direction from the centre to the body (φ₀ = the body's current polar angle; 0 at the start
of the world). The computed future of the previous orbit is withdrawn; its revealed past stays (a faded trail).
Every launch or boost starts a new **segment**; checks are grouped per segment.

**Initial data.** In GR the launch velocity is what the static observer at r₀ measures, v = k·v_ref with
v_ref = √(M/(r₀ − 2M)) (the local speed of the circular geodesic) for r₀ > 3M and v_ref = c below 3M (there is no
circular timelike orbit there; at 3M both are c). Components: v_r = v sin α, v_φ = v cos α (|v_φ| ≤ 10⁻¹²·v is set
to 0: a radial launch; |v_r| ≤ 10⁻¹²·v is set to 0: a start at a turning point — the state of a boosted circular orbit
carries v_r ~ 10⁻¹⁷ from rounding). Then (`lfphys.core.gravity.orbits.from_local_velocity`)

    e = γ √(1 − 2M/r₀),   e² − 1 = γ² (v² − 2M/r₀)   (written so, without cancellation),   l = γ v_φ r₀.

In a Newton world v_ref = √(GM/r₀) and the same numbers are the Newtonian velocity. The ghost uses the same r₀, φ₀
and velocity vector (in units of c) in the other theory; in GR this requires v < c.

## 2. What the run computes

**GR (core): `lfphys.core.gravity.orbit_stream`** (new engine module of this visualization, tested in
`lfphys/tests/test_orbit_stream.py`). Non-radial orbits: the Binet equation in the swept angle ψ for u = M/r, scaled
by the launch value u_s (y = u/u_s) so that a weak-field orbit keeps the relative tolerance 10⁻¹² (Mercury's
general-relativistic term 3u_s y² is 10⁻⁷ of the others):

    y'' = A − y + 3 u_s y²,  A = 1/(l² u_s);   dt/dψ = e r²/(|l| (1 − 2M/r)),   dτ/dψ = r²/|l|.

The state (y, y′) is carried exactly from chunk to chunk; t and τ are integrated with it (the absolute tolerance of
y, y′ is scaled by the smallest y the orbit reaches, so a far apoapsis keeps its relative precision). Radial orbits
(l = 0): r̈ = −M/r² in proper time (exact for radial geodesics) with dt/dτ = e/(1 − 2M/r); every chunk is integrated
in units of its own start radius and ends when r has fallen to a quarter (or grown fourfold) of it, so the end of a
fall from 10⁸ M is resolved (review V4-3). Events are located on the DOP853 dense output: periapsis and apoapsis
(zeros of du/dψ), each full turn, the horizon, the body's surface, escape, and the requested coordinate time (end of
a chunk).

**Kind of orbit** (shown, and deciding which checks run): the turning points are found as offsets z = y − 1 from the
start, as the real roots (30 digits, mpmath) of F(1 + z) = 2u_s z³ + (6u_s − 1)z² + F′(1) z + y′(0)², whose constant
term is the integrator's own first integral at the start; a start at a turning point is an exact root and is never
re-found (review V4-1). Bound: turning points on both sides; circular: their relative spread s = (r_apo − r_peri)/r_peri
≤ 10⁻⁶ (no apsis events, circle checks with a tolerance that includes s); plunge: no periapsis above the stop (up to
the apoapsis first if moving out); escape: no apoapsis, or no turning point at all and moving outward (review V4-2).
An orbit with an apoapsis is followed out to it: the escape radius is max(1000 r₀, 1.5 r_apo) (review V4-6).

**Horizon.** In the coordinate time t of the distant observer the body only approaches r = 2M (t grows
logarithmically); the integration stops at r = 2M/(1 − 10⁻⁶) ≈ 2M + 2·10⁻⁶ M, where the event "a fall through the horizon"
is revealed. Going much closer costs ~10⁶ steps in double precision (measured: 10⁻⁸ takes seconds); the proper time
to that point is reported and checked. **The body's clock goes on past the stop** (EX2 §11 item 34): through the
horizon to r = 0 by the quadrature τ = ∫dr/√R(r), R = e² − (1 − 2M/r)(1 + l²/r²) (`orbit_stream.OrbitStream.interior`;
inside the horizon R ≥ e² > 0, r is a time and every path reaches r = 0 in a finite proper time, at most πM from r = 2M).
The event says when the body crosses r = 2M and reaches r = 0 by its own clock; the panel "Clocks" and the readout
"Body's clock at r = 0" show it; the distant observer's picture still ends at the stop, as it should.

**Newton (approximation): `lfphys.theories.approx.newton.integrate_body_regularized`** (the Levi-Civita
regularisation, x + iy = u², dt = r dτ: smooth through any periapsis; EX2 §11 item 10, STATUS V19 (e): in coordinate
time a periapsis at ~10⁻⁶ r₀ cost ~10⁻⁵ of |E|, now a few 10⁻⁹ over three orbits, measured beside the coordinate-time
integrator in `tests/test_u34_screens.py`) on a deep orbit (r_p < 2·10⁻³ a, of r₀ when unbound, a radial fall);
`integrate_body` (coordinate time) on the others, whose states are consistent to ~10⁻¹⁵, while the regularised output
scatters by ~10⁻¹²: a nearly circular orbit's apsis would move by ~10⁻⁶ rad (0.69″ at r₀ 50 M, speed 1.0000004, under
ulp changes of the start; CI 2026-11-19); every chunk in units of its own start radius r_c (GM = 1, time unit
r_c^{3/2}), so that the engine's tolerance is uniform in position and velocity at every depth of an eccentric orbit; a
chunk ends after half a local dynamical time or sooner than the fastest fall from r_c to r_c/4 the local speed allows
(0.9 · 0.75/√(v₀² + 6)): the regularised integration passes a deep periapsis in one smooth step of its fictitious time,
so a chunk must not hold a whole dip below r_c/4 between two samples uniform in t; ~640 samples per local time unit
(review V4-4); for drawing, a sample is kept at every 1/240 of a turn, every 1/60 of a period and every 2 % in r. The run's own measurements on this output: the swept angle from the angle between successive samples
(atan2 of their cross and dot products), apsides as zeros of r·v (located on a second, 1000× finer integration by the
engine from the bracketing sample), full turns, the energy E = v²/2 − GM/r and the angular momentum along every
sample. Same kinds as in GR (an outward unbound body escapes even if the conic's periapsis behind it lies below the
surface).

**Time line and causality.** The orbit is computed ahead in chunks; samples, apsides, turns and the end are revealed
only when the world time reaches them (`engine/body.py`, `Track.take`). The trail is thinned for drawing (≈240
samples per turn plus a geometric approach to the horizon). A live change or an action withdraws the computed
future and starts a new segment at the current moment; the state at that moment is the exact dense-output state
(GR) or, in Newton, a short re-integration by the engine from the nearest fine sample (frames use the cubic Hermite
interpolant, velocity from its derivative). **The ghost** switched on late is computed from the segment's start in
slices of 0.03 s of wall time per world step, so the worker never blocks (review V4-16); a notice says so until it
has caught up.

**Clock.** The body's proper time τ is integrated with the orbit (τ = t in Newton). The panel "Clocks" shows t, τ,
their ratio since the launch, and dτ/dt = (1 − 2M/r)/e = √(1 − 2M/r) · √(1 − v²) (gravitational factor of the static
clock at r times the factor of the speed relative to it). The plot shows 1 − dτ/dt along the revealed orbit.

**Special radii** drawn in the plane (GR): horizon 2M, photon sphere 3M, marginally bound orbit 4M, ISCO 6M, from
`lfphys.core.gravity.kerr` at zero spin; around a spinning hole the outer horizon r₊, the equatorial ergosphere (shaded
from r₊ to 2M), both directions' circular photon orbits and ISCOs (this direction's solid, the other's dashed).

**A spinning hole (core): `lfphys.core.gravity.kerr_orbit_stream`** (EX2b E34K). The equatorial Kerr geodesic in Mino
time λ, Binet's form for y = r₀/r (d²y/ds² = G′(y)/2), with t, φ and τ; the launch in the ring frame
(`kerr_orbits.equatorial_launch`: E = γ(α + ωϖv_φ), L = γϖv_φ, the kind of orbit and the turning points from the real
roots of R(r) at 30 digits, KerrOrbit's frequencies for a bound orbit). Events: periapsis, apoapsis, turn, "reverse" (a
retrograde body inside r = 2M + 2aE/|L| is dragged round: its angle φ turns with the spin), the stop at r₊(1 + 10⁻⁶),
escape. The stream stops above the outer horizon in both clocks: the inner (Cauchy) horizon beyond is not modelled, and
the body's clock is not continued past the stop (unlike Schwarzschild's). The frame's clock row is the ring frame's:
dτ/dt = α·√(1 − v²) (α the ring frame's lapse, v the body's speed in it).

**A radiating body (theories, approximation): `lfphys.theories.approx.inspiral`** (EX2b E34R). The adiabatic inspiral:
the osculating geodesic's (p, e) drained by Peters and Mathews' orbit-averaged fluxes through the exact Jacobian of the
geodesic's constants, integrated in the relativistic anomaly χ together with the motion; where ε_sep = T_r|dΔ/dt|/Δ
reaches 0.1 (Δ = p − 6 − 2e) the transition (Ori and Thorne's leading structure: the averaged angular-momentum flux in
the radial equation); then the plunge on the last geodesic (`orbit_stream`), with the body's clock to r = 0. A circle
stays a circle. The trail is windowed: the world sends the newest two turns with each frame (32 samples per turn) and the
osculating p, e with them, for the plots of the whole inspiral. A "push" is refused to a radiating body.

## 3. Checks (panel "Checks: computed ↔ reference")

Each row: the value computed in this run from its own events, the reference, the relative difference, the tolerance.

| check | computed | reference | tolerance |
|---|---|---|---|
| advance per orbit (GR, bound) | mean over n orbits of (ψ of periapsis k+1 − ψ of periapsis k − 2π) | exact elliptic integral `orbits.periapsis_advance` from e² − 1 itself | max(10⁻⁸, (2·10⁻¹¹ + 10⁻¹⁴/s) rad/Δφ): the phase floor ~10⁻¹² rad, and the apsis of an orbit with spread s located to ~10⁻¹⁴/s rad |
| same vs the weak-field series (M/p ≤ 0.02) | same | 6πM/p·[1 + (18 + ε²)/4·M/p]: the first term from `theories.approx.ppn` (γ = β = 1), the second from `orbits.advance_series` (verified against the exact integral, `test_relativity_gravity.py`) | 1.5 × the third term (5/12)(54 + 9ε²)(M/p)² + the numerical tolerance (review V4-10); for M/p > 0.02 an informative row (no verdict) |
| periapsis, apoapsis | r at the event du/dψ = 0 | the turning points of f(u) (`orbits.elements` from e² − 1, roots at 30 digits) | 10⁻¹¹ + 4ε·κ + 2·s_e·δ: κ = Σ\|terms of f\|/(\|f′(u)\|u) — the conditioning of the root (grows near the ISCO), δ — the measured drift of e² − 1 at that event, s_e — how it moves the turning point (review V4-7; before: e·e − 1 cost Mercury 10⁻⁸) |
| first integral | e² − 1 from the state (u, du/dψ) at each turning point | the initial e² − 1 | 10⁻⁹ |
| radial period (GR) | time between periapses | quadrature 2∫e dr/((1 − 2M/r)√R) by the smooth χ-substitution (`orbits.radial_period`) | 10⁻⁹ + 2·10⁻¹⁴/s (review V4-11) |
| second scheme | advance over the first orbit from the geodesic equations x″ = −Γx′x′ in τ (`orbit_stream.geodesic_tau`) | the main scheme | 2 × the advance tolerance; drifts of e² and of the norm along it relative to the binding energy \|e² − 1\| below max(10⁻⁹, 100ε/\|e² − 1\|) (review V4-8; Mercury: 8.6·10⁻⁷), of l below 10⁻⁹ |
| Mercury (preset only, unchanged initial data) | advance per Julian century = advance per orbit × 36525 d / the run's radial period | 42.98″/century | 2·10⁻⁴ (the reference is given to 0.01″) |
| Mercury elements | a = (r_peri + r_apo)/2 and ε = (r_apo − r_peri)/(r_apo + r_peri) from the run's first periapsis and apoapsis events (review V4-9) | 0.38709893 AU, 0.20563069 | 10⁻⁶ |
| circular orbit | Δτ/Δt over n turns; the time per turn | √(1 − 3M/r); 2π√(r³/GM) (exact for circular geodesics in Schwarzschild t) | 10⁻¹⁰ + 3s (s ≤ 10⁻⁶: the spread of the turning points); on an unstable circle laps are checked only while the largest departure from r₀ seen stays below 1.5s + 2·10⁻¹¹ (review V4-5) |
| radial fall from rest | τ to the stop radius | cycloid τ = √(r₀³/8M)(η + sin η), r = r₀(1 + cos η)/2 | 10⁻⁹ |
| any other fall | τ to the stop radius | quadrature τ = ∫dr/√R(r), R = e² − (1 − 2M/r)(1 + l²/r²) (`orbit_stream.plunge_proper_time`, no differential equation); none ("—") when the start is on a (nearly) double root of R — an unstable circle, where the integral diverges and the fall time is set by rounding (review V4-5) | 10⁻⁹ |
| impact on the surface | the static observer's speed from the integrator's state at r = R | √(1 − (1 − 2M/R)/e²) | 10⁻⁹ |
| the body's clock at r = 0 (a fall through the horizon) | τ at the stop (the integrator) + the quadrature from the stop to r = 0 | the cycloid π√(r₀³/8M) for a fall from rest, else one quadrature of the whole fall from r₀ (`plunge_proper_time` to r = 0); none from an unstable circle | 10⁻⁹ |
| the time inside the horizon | the quadrature from r = 2M to r = 0 | ≤ πM (the longest: a fall from rest at the horizon) | ✓/✗ |
| outcome | the end the run observes (horizon / surface / centre / escape) | the kind predicted from the turning points at the segment start; a circle inside the ISCO may end either way | ✓/✗ (review V4-12; replaces the ISCO statement) |
| Newton: advance | as above, apsides as zeros of r·v | 0 (closed ellipse) | 10⁻⁹ + 2·10⁻¹³/s rad |
| Newton: period | time between periapses (or per turn on a circle) | Kepler 2π√(a³/GM), a = −GM/(2E) | 10⁻⁸ + 2×(measured energy drift) + 4·10⁻¹³/s (circle: 10⁻⁸ + 3s) |
| Newton: conservation | maximal relative drift of E and of h over all samples | — | E: 10⁻⁹ of the largest term v²/2 + GM/r on the orbit (relative to \|E\|: grows ~1/r_peri on very eccentric orbits, review V4-4); h: 10⁻⁹; the row shows the tolerance of its verdict (V4-13) |

Rows with no closed form show the reference "—" (the advance per century outside the Mercury preset, the fall time
from an unstable circle).

**A spinning hole**: the advance per orbit against KerrOrbit's closed form 2π(|Υ_φ|/Υ_r − 1) and the radial period
against 2πΓ/Υ_r (both from the launch's E and L, no integration); the leading terms 6πM/p ∓ 8πa√M/p^{3/2} as an
information row; each turning point against the root of R(r) at 30 digits; the first integral (dr/dλ)² = R(r) along the
orbit (≤ 10⁻¹⁰ of its terms); a circle's dτ/dt against Bardeen, Press & Teukolsky's r^{3/4}√(r^{3/2} − 3r^{1/2} ± 2a)/
(r^{3/2} ± a) and its period against 2π(r^{3/2} ± a); the proper time to the stop above r₊, or to 10 r₀ on an escape,
against the quadrature ∫r²dr/√R(r) along the launch's orbit (no differential equation); the outcome predicted from the
turning points. **A radiating body**: at turns 1, 2, 3, 5, 11, 21, … of the adiabatic stage the osculating p (a circle:
p against the quadrature t = ∫dp/|dp/dt| solved for p at the same time; an ellipse: p and e against the averaged rates integrated in t by
a second scheme), 10⁻¹¹ for a circle (in p: a check in t would multiply p's rounding by p/Δp, 7·10⁶ at the
first turn from 200 M), 10⁻⁹ for an ellipse; the separatrix parameter where the adiabatic stage ends against κ = 0.1; the body's clock at
r = 0 against the quadrature of the whole fall from where the plunge began; information rows: the leading-order flux
against the 3.5PN test-mass flux at the start, the separatrix parameter at the start, the transition's energy balance.

Typical values in the presets (2026-10-24): advance vs exact 10⁻¹³ (strong field), 1.5·10⁻⁶ (Mercury, absolute
~10⁻¹² rad); Mercury 42.9805″/century; turning points vs reference ≤ 10⁻¹² (Mercury 7·10⁻¹⁶); radial period vs
quadrature ~4·10⁻¹³; circular dτ/dt 5·10⁻¹⁵; cycloid 6·10⁻¹⁴ (also from 10⁸ M); plunge vs quadrature 4·10⁻¹¹;
Newton advance ≤ 10⁻¹¹ rad (also at −89.9° launch angles), period 2·10⁻¹¹, energy drift 10⁻¹⁰ of |E|.

## 4. Approximations and limits (stated)

* **Test body:** its mass and its own field are neglected (Mercury: the mass ratio GM_Mercury/GM☉ = 1.7·10⁻⁷, from the same fact sheet, is not
  modelled; the reference 42.98″ is the same test-body value).
* **Equatorial plane** of a non-rotating, spherical central body: the exterior Schwarzschild metric (Birkhoff's
  theorem). No rotation (no Lense–Thirring, no quadrupole J2: the Sun's J2 = 2.2·10⁻⁷ adds ≈0.03″/century to
  Mercury by Will's Eq. (65), not modelled), no tidal forces, no other bodies (the planetary perturbations of
  Mercury's orbit are not modelled; only the general-relativistic part of its perihelion advance is).
* **No radiation reaction** for a test body (q = 0): its orbit does not decay. A body of mass ratio q > 0 radiates (EX2b
  §5), with the limits below.
* **Interior of the body is not modelled:** the orbit ends on the surface (r = R). In GR a radius R ≤ 2M is a black
  hole and 2M < R ≤ 9M/4 is refused with its reason: no static spherical star (a perfect fluid whose density does not
  grow outward) is that compact, Buchdahl's bound (EX2 §11 item 13).
* **Horizon:** the coordinate-time integration stops at r − 2M = 2·10⁻⁶ M (see §2); the body's proper time beyond it,
  to r = 0, is a quadrature, not a drawn orbit (the distant observer never sees it).
* **Newton:** an approximation of weak fields and low speeds; no limit on speed; the GR special radii have no
  meaning there (drawn only for a GR ghost). A point mass (R = 0) stops a body only at r = 10⁻⁶ r₀; on the way
  there the kinetic and potential terms grow ~1/r, and the integration (relative tolerance 10⁻¹² of the local terms)
  keeps E only to ~10⁻¹² of them, i.e. 10⁻⁶ of |E| for a fall from r₀ — hence the energy tolerance relative to the
  largest term (§3). The same limits the period of extremely eccentric orbits (a launch at −89.9°, r_peri = 1.5·10⁻⁶ r₀:
  period error 3·10⁻⁶ at a measured energy drift of 1.2·10⁻⁵, which the period tolerance includes).
* **Escape:** the run follows an unbound body to 1000 r₀; an orbit with an apoapsis to 1.5 r_apo. The screens stop an
  unbound orbit at 10 r₀ (the event "far").
* **A spinning hole** (EX2b §4.7): equatorial orbits only (KerrOrbit has inclined ones, u34 draws a plane); nothing
  past the outer horizon (the stream stops at r₊(1 + 10⁻⁶)); the body's own spin and a change of the hole's spin are not
  modelled (a test body).
* **A radiating body** (EX2b §5.6, E34R): the leading-order (quadrupole) fluxes — the 3.5PN test-mass flux of a circular
  orbit is 4.2 % lower at p = 10, 6.4 % at 20, 2.5 % at 100, so the inspiral is that much too fast (stated at every
  point); no exact (Teukolsky) fluxes and no flux into the horizon; no conservative self-force (the frequencies and the
  advance are the geodesic's); the transition with its leading structure only (its energy balance 2 % for a circle, up
  to 12 % for an eccentric start); first order in q (q ≤ 0.1); a hole without spin; the hole's growth not modelled.

## 5. Files

* `viz.py` — schema, presets, the `Simulation` (segments, live changes, actions, the time line, checks).
* `engine/body.py` — the tracks: chunking of the engine's integrators (Schwarzschild's, Kerr's, the inspiral's, Newton's),
  the reveal in time, the Newtonian apsides and conservation measurements, states at a given time.
* `web/view.js` — the drawing: orbit plane (pan, zoom), plots r(t) and 1 − dτ/dt, panels "Orbit" and "Clocks".
* `tests/test_u34_orbits.py` — the run as a whole: all presets with all checks passing, measured advance vs exact,
  Mercury 42.98″/century, causality (nothing revealed ahead of the world time), live change restarts the body and
  withdraws the old future, a refused change, a boost keeps the clock, the Newton world is flagged and its
  ellipse closed while the GR ghost precesses, ISCO, cycloid, circular dτ/dt, ghost toggle, impact, new worlds.
* `tests/test_u34_screens.py` — the screens: every point of every atlas with every check ✓ and stopped by its own
  rule; the bench's computed values against independent computations (a fit of the world's own turns, the engine's
  exact advance at small M/p, Newton's ghost); every way of the bench on the built points (readings rounded by the
  instruments, `lfviz.expr` columns, `linear_fit`); every caption's numbers against its recording and no later than its
  event; the body's clock to r = 0; Buchdahl's refusal; Newton's ghost on the regularised integrator.
* `tests/test_u34_ex2b.py` — EX2b's screens: «Spinning hole» against the design's table and its readouts against the
  closed forms, frame dragging on Explore's points, the twin, the reversal of a retrograde body; Lab parts 3 and 4: the
  ten-orbit turns, every way (K1–K6, I1–I6) on the built points, the laws against the epicyclic frequencies and the
  exact circular rate; «Inspiral» against the engine step's grid, the drawer's statements, the windowed trail; the
  refusals of a spin or a mass ratio where they do not apply.
* `tests/u34_screens.mjs` — in a browser (EN, RU; 1280 × 800, 390 × 844, 390 × 700): every caption clear of the
  pictures and one scale per recording, every label inside its canvas and apart on all three Explore screens and every
  Lab part, the readouts in a row under the plane on a phone, the traces' labels, the fold of the plots (the inspiral's
  p(t), e(t), (e, p)), the view, a control, «Measure» and the time bar together at 390 px.
* Engine: `lfphys/lfphys/core/gravity/orbit_stream.py` and `lfphys/tests/test_orbit_stream.py` (added for u34);
  `kerr_orbits.py`, `kerr_orbit_stream.py` (EX2b E34K) and `lfphys/lfphys/theories/approx/inspiral.py`,
  `peters_mathews.pn_flux_ratio` (EX2b E34R).

## 6. Sources

* Mercury: NASA NSSDCA Mercury Fact Sheet (a = 0.38709893 AU, e = 0.20563069, J2000 mean elements); the GR
  perihelion advance 42.98″/century: C. M. Will, Living Rev. Relativ. 17, 4 (2014), Sec. 4.2, Eq. (65), γ = β = 1.
  Both checked against the fetched texts: `lfphys/sources/verification_2026-10-23.md`, items 1 and 2.
* Orbits, special radii, PPN: the ABOUT entries of `lfphys.core.gravity.orbits`, `kerr`, `theories.approx.ppn`.
* The next-order term (18 + ε²)/4 · M/p of the advance: verified numerically against the exact elliptic integral
  (`test_ppn_next_order_term`); used only as the tolerance of the leading-order reference.
* The spinning hole: E. F. Taylor, J. A. Wheeler, E. Bertschinger, *Exploring Black Holes*, 2nd ed., ch. 17 and 19
  (drafts of 2020-02-24 and 2018-01-12: the ring frame, its Table 19.1 reproduced by E34K); L. Stella, M. Vietri,
  S. M. Morsink, ApJ 524, L63 (1999), eqs. (1), (2); J. M. Bardeen, W. H. Press, S. A. Teukolsky, ApJ 178, 347 (1972)
  (the circular orbits). The inspiral: *Exploring Black Holes*, ch. 16 (draft of 2017-10-18); P. C. Peters, J. Mathews,
  Phys. Rev. 131, 435 (1963); L. Blanchet, Living Rev. Relativ. (arXiv:1310.1528v5, 2024), eqs. (9)–(11), (480);
  K. Glampedakis, D. Kennefick, Phys. Rev. D 66, 044002 (2002); A. Ori, K. S. Thorne, Phys. Rev. D 62, 124022 (2000).
  The quotations of the task sheet were checked in the downloaded texts (EX2b design, Appendix B; again by W34b).

Open items of this visualization go to `../../STATUS.md`, section "V. Visualizations — open items".
