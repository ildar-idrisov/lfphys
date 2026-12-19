# r14_long_circuit — The light-second circuit: where the lamp's energy comes from

[Русская версия](README.ru.md)

Research world (audience: researchers, full player). The owner's set-up (2026-11-29): a very long circuit, the source
below, the lamp above, the wires running far to the left and right; after the switch closes the current takes a very
long time to go round the wires, yet the lamp comes on earlier, because the energy is not carried only along the wire.

Here: a 12 V source in the lower wire, a 12 V 5 W lamp in the upper wire 1 m above it, the two wires (copper, 1 mm
radius) running half a light-second (1.499·10⁸ m) to the left and to the right and joined at the far ends. Every number
below is computed by this world's runs on the engine `lfphys`; the design is
`lfphys/sources/explore_EX3_electricity_2026-11-29_design.md` §5, as corrected by the engine steps that built the
modules used here.

**Status: hypothesis.** The results below reproduce, with this world's own runs, what the engine's tests found for
the modules (the thin-wire solver, the grid solver, the line theory); no one else has reproduced them, and nothing
here should be read as more than that (`AGENTS.md` rule 11). What has been published about this thought experiment,
and what of it this world recomputes, is listed under «Prior art» below.

## Screens

| screen | what it shows | how it is computed |
|---|---|---|
| Watch | the first 53 ns: the energy flux crossing the 1 m gap to the lamp, the currents along the wires | Maxwell's equations on a 3-D grid (`core.em.fdtd`, thin wires and lumped elements), recording `field` |
| Explore «Light-second circuit» | the lamp's current from 1 ns to 10⁴ s for copper and lossless wires and four loads (the lamp, 28.8 Ω, Abbott's 2Z₀ and 0.2Z₀) | the thin-wire solution of the two wires (`theories.approx.thin_wires`), the line theory (`theories.approx.tline`), Kirchhoff's lumped laws (`theories.approx.circuits`); 8 points |
| Explore «Gap and wire» | the same for the copper loop and the lamp at distances of 0.5, 1 and 2 m and wire radii of 0.5, 1 and 5 mm | the same; 9 points |
| Explore «Lenz's cables» | Lenz's miniature of 2025 (two 10 m coaxial cables of 50 Ω, 2.5 V, a 150 Ω or 30 Ω load) | the line theory in the circuit solver, the paper's own recursion and its measured levels; 2 points |

The two history screens are axis screens: the time bar is a slider over the computed times (8 per decade, 105 times),
labelled «Time after switching on» in log₁₀ s; the view draws the whole history with a cursor at the time shown. The
history's view: on the left a sketch of the circuit (not to scale) with the computed currents at the lamp, at the source
and at the far end; on the right the currents against the time on log-log axes and, below, the lamp's current divided
by the line theory's. The overlays: the line theory, Kirchhoff's lumped laws, the common and the differential
currents, the far end's current.

There is no Lab work: the design gives none for this research world.

## The model

**The two wires (the thin-wire solution, `theories.approx.thin_wires`).** Each wire, radius a, carries an axial
current spread round its surface and has the internal impedance of an isolated round wire (Schelkunoff 1934: the DC
resistance, the internal inductance, the skin effect). The source and the lamp sit in gaps 5 cm wide at the centre.
Two infinitely long parallel wires are solved exactly in the Laplace domain by the axial Fourier transform: the common
(antenna) mode, both wires' currents in the same direction, and the differential (line) mode decouple, with admittances
y_c(s) and y_d(s) (y_d is the line theory's 1/Z_c up to the radiation and the gap's capacitance; y_c is the antenna's,
which the line theory does not have). The finite light-second loop, the far ends joined, is solved by the method of
moments in the Laplace domain. Time by de Hoog's inverse Laplace transform; no time stepping. This world uses the
infinite wires up to 2L/c = 1 s (exact there for any wire: the far ends cannot act at the gaps before the first round
trip) and the finite loop after it (16 elements per diffusion length), and computes 0.5 s and 1 s both ways.

**The line theory (`theories.approx.tline`).** The same loop as two lines, each shorted at its far end: copper by the
exact frequency-domain impedance inverted in time; lossless lines by the circuit solver with Branin's method of
characteristics, the lamp's tungsten filament as its own element (so that it warms as the line charges).

**Kirchhoff's lumped laws (`theories.approx.circuits`).** The source, the loop's DC resistance (3.291 MΩ for copper),
its external inductance (828 H) and the load in one series loop: what a circuit diagram without propagation gives.

**The lamp (`theories.models.circuit_devices`).** A straight tungsten filament of a 12 V 5 W lamp at 2700 K: 1.8745 Ω
cold, 28.8 Ω hot. In the thin-wire solution it is a resistor of its cold value; the run bounds its warming from the
energy it received (all of it kept, none radiated) and checks that this changes the lamp's current by less than 10⁻⁴.

**The field (`core.em.fdtd`).** Maxwell's equations on a cubic grid of 5 cm, 8 × 3 × 4 m inside 16 absorbing cells,
two perfectly conducting thin wires of 1 mm radius (the engine's thin-wire model) running into the absorbing layers on
both sides, which continue them for the 53 ns shown; a hard source and a lumped resistor of 1.8745 Ω, each one cell of
its wire. The Poynting vector is drawn in the slice through the cells' centres 2.5 cm beside the plane of the wires.
Beside it the thin-wire solution of the same bench (lossless, a one-cell gap) and of real copper.

## What the runs give

Copper wires, 1 mm, 1 m apart, the 12 V 5 W lamp (Explore «Light-second circuit», copper, the lamp):

| time | lamp's current | line theory | lamp ÷ line theory | common (antenna) current |
|---|---|---|---|---|
| 10 ns | 1.878 mA | 7.228 mA | 0.260 | 5.359 mA |
| 100 ns | 3.634 mA | 7.213 mA | 0.504 | 3.583 mA |
| 13.3 µs | 4.844 mA (the largest) | 6.932 mA | 0.699 | 2.090 mA |
| 56.2 µs | 4.577 mA | 6.399 mA | 0.715 (the largest) | 1.824 mA |
| 2.37 ms | 0.6792 mA | 1.374 mA | 0.494 (the least) | 0.6952 mA |
| 1 s | 37.75 µA | 64.84 µA | 0.582 | 27.10 µA |
| 100 s | 4.933 µA | 6.484 µA | 0.761 | 1.552 µA |
| 316 s | 3.906 µA | 3.962 µA | 0.986 | 0.055 µA |
| 10⁴ s | 3.647 µA | 3.647 µA | 1.000 | |

- The lamp's current starts after the field has crossed the gap: the field reaches the upper wire at the light's time
  across the gap, (D − 2a)/c = 3.33 ns, and with the source's 1.67 ns rise the current passes a thousandth of the line
  theory's value at 3.67 ns (Watch). Nothing has gone round the loop then. [error in earlier] The texts said «the gap's
  light time 3.34 ns plus the source's 1.67 ns rise», which is 5.01 ns, not 3.67 ns. The grid shows a small current
  before 3.33 ns, at most 3.7·10⁻⁵ of the line theory's: the Yee stencil's numerical precursor (the scheme carries an
  exponentially small signal ahead of light), not physics; the thin-wire solution is zero there to the accuracy of its
  inversion (2.7·10⁻⁹). Both are checks of the Watch.
- The common (antenna) current keeps the lamp between 49 % and 72 % of the line theory's current from about 100 ns to
  about a minute (the times on the grid of 8 per decade); the line theory holds within 1 % only from about 420 s on (the engine step's measurement; this world
  shows 0.986 at 316 s and 1.00001 at 1000 s, where the difference is at the method of moments' rounding floor; it showed
  0.99998 before review EX3-lines).
- The current at the far ends (half a light-second away): 1.08 µA at 100 s, 3.33 µA at 316 s, 3.647 µA (the DC value)
  from about 1000 s on — by the method of moments and by the line theory alike. The lamp had its largest current, 4.84
  mA, at 13 µs.
- The lamp never glows: 0.2929 µJ in 10⁴ s, a warming of at most 2.461 mK; the loop's 3.291 MΩ allows 3.647 µA at DC.
  [error in earlier] 0.2946 µJ and 2.48 mK were the trapezoid in ln t of the samples, 0.58 % high on the DC tail; the
  energy is now integrated as a power law between the samples (exact for the tail).
- Kirchhoff's lumped laws give 3.65 µA after 1 ms (the loop's L/R = 0.25 ms) and less before: a thousand times less
  than the lamp has in the first microseconds.
- The hand-over between the infinite wires and the finite loop at 0.5 and 1 s: 5.4·10⁻⁶ (1 mm, 1 m apart), 1.4·10⁻⁵ (5 mm,
  0.5 m apart).

**Why the common current lasts so long, and what it assumes.** From about a microsecond on the common (antenna)
current is not radiation but the charging of each half of the loop against the rest of space. At DC each half of the
loop sits at about ±V/4 on average (the potential falls along the wires, which hold almost all the loop's
resistance); that charge flows in through the wires' resistance R′ = 5.49 mΩ/m into the capacitance of the pair to
infinity, C′_c = 2πε₀/(2 ln(2L/√(aD))) = 1.21 pF/m per wire, with the time scale L²R′C′_c ≈ 149 s (an estimate; the
engine's `common_far_end_exponent`), hence «within 1 % only from about 420 s». This is the circuit **isolated in
vacuum, with no ground and no other conductor**: over the ground at a height h the pair would charge against the
ground, with about ln(2L/√(aD))/ln(2h/√(aD)) ≈ 5 times the capacitance at h = 1.5 m (an estimate, not computed), and
the common mode would become a line mode of the pair over the ground. A laboratory version near the ground therefore
does not test this hypothesis as stated.

Explore «Gap and wire» (copper, the lamp): the thinner the wires, the longer the antenna current lasts. The line
theory holds within 1 % from 1334–1778 s for 0.5 mm wires, from 422 s for 1 mm and from 18 s for 5 mm; at 10 ns the
lamp has 0.10–0.46 of the line theory's current (0.10 for 0.5 mm wires 2 m apart, 0.46 for 5 mm wires 0.5 m apart); the
largest lamp current is 3.49–8.66 mA; even with 5 mm wires the lamp receives only 157 µJ in 10⁴ s (at most 1.3 K of
warming; 158 µJ before the energy integral's correction above). Every point of both history screens ends with all its checks passed.

Lossless wires (an idealisation): the thin-wire solution until the first reflection returns at 1 s (the lamp at 0.26
of the line theory at 10 ns, 0.50 at 100 ns, 0.83 at 0.1 s); after it the line theory alone, whose staircase brings the
lamp to its rating over hundreds of round trips (the filament computed: about 2700 K and 0.4167 A after 10³ s).
Abbott's matched load (R = 2Z₀ = 1657 Ω): the line theory gives half the EMF at once and all of it after the round
trip; the thin wires give the lamp 0.17 of the line theory at 10 ns and 0.77 at 0.1 s.

Watch (the grid, the cold lamp, lossless thin wires of 1 mm): the grid and the thin-wire solution agree within 0.16 %
from 13 ns on; at 53 ns the lamp has 3.30 mA, 45.6 % of the line theory's 7.24 mA; real copper lowers it by 0.34 %;
the upper wire 2 m from the lamp has current from 7.67 ns, when the field from the source, √5 = 2.24 m away, arrives.

Lenz's miniature: the load's voltage 1.5000, 2.7000, 2.4600, 2.5080, … V for 150 Ω (the paper's measured «1.5 V» and
«approximately 2.5 V»; the 2.7 V of the second interval is in the paper's theory, not resolved in its measurement) and
0.5769, 1.4645, 1.9424, 2.1998, 2.3383, … V for 30 Ω, equal to the paper's recursion to the samples' 9 digits.

## Checks (the drawer «How we know this is right»)

- the hand-over at 0.5 s and 1 s: the finite loop against the infinite wires (≤ 10⁻⁴);
- the lamp's current by a second inversion (Abate & Whitt's Euler algorithm) at 1 µs, 10 µs and 0.1 s (≤ 5·10⁻⁵);
- the line theory by the line module's own inversion (Talbot's contour) at 1 ms, 1 s and 100 s (≤ 10⁻⁴; for wires
  whose reflections are barely damped the line module refuses the contour, and the drawer says so);
- the lamp's current against the DC loop V/(R + R_loop + R_source) at the first time the line theory is within 10⁻⁵ of
  it (≤ 10⁻⁴; 1334 s for the 1 mm copper loop), and the far end's current there by the two methods (≤ 10⁻⁴); after
  that time the largest difference between the thin wires and the line theory is shown for information: the rounding
  floor of the method of moments' inversion at these times, about 10⁻⁴ (5.0·10⁻⁶ for 1 mm and 1.5·10⁻⁵ for 5 mm wires 0.5 m apart on the processing host, where 5.4·10⁻⁴ was quoted
  for 5 mm before the engine's low-frequency fix; the
  value differs between computers). [error in earlier] It was put on «the method of moments' mesh at the smallest |s|»
  with «2.9·10⁻⁵»: below that level the meshes 8, 16 and 32 elements per diffusion length scatter without converging,
  and the matrices' rounding moves it as much (the engine's `thin_wires`);
- the infinite wires are used up to the first round trip 2L/c = 1 s, for every wire: the far ends cannot act at the
  gaps before it (causality); the hand-over is checked at 0.5 and 1 s (above). [error in earlier] This item said «while
  the far ends' effect … is below e^(−25): to 0.24 s for 5 mm wires», a rule the world stopped using at step I-E;
- the lamp's current changed by the filament's warming, at most (≤ 10⁻⁴: the lamp may be taken as a resistor);
- the identity lamp = differential − common (information);
- lossless wires: the line circuit's power balance (Tellegen, ≤ 10⁻⁹); the filaments intact (information);
- Watch: the grid against the thin wires from 13.3 ns on (≤ 0.5 %); the grid's stability next to the thin wires
  (the Lanczos estimate below 4); Poynting's theorem on a closed box round the lamp (25 × 30 × 30 cm, its ends crossing
  the upper wire) in the grid's own sums: the energy in through its faces equals the lamp's energy plus the box's field
  energy (≤ 10⁻⁹; measured 3·10⁻¹⁶: the lamp's energy came through the field round it); the lamp's current before the
  light's time across the gap, the thin wires' (≤ 10⁻⁷ of the line theory's: causal) and the grid's (≤ 10⁻³: the
  stencil's precursor, measured 3.7·10⁻⁵);
- Lenz: the circuit solver against the paper's recursion (≤ 10⁻⁹ V), the measured 1.5 V and ≈ 2.5 V (±0.02 V),
  Tellegen.

## What stays an idealisation

- Thin wires: straight; the circuit isolated in vacuum, with no ground and no other conductor (see «Why the common
  current lasts so long»); the current uniform round each wire (the proximity effect inside the metal, of order (a/D)²,
  neglected); gaps of 5 cm with a Gaussian profile; the wires' heating not computed.
- The source an ideal EMF rising in 1.67 ns (a raised cosine) behind its internal resistance (0 Ω by default), the same
  in the thin-wire solution, the line theory's circuit and Kirchhoff's lumped circuit (in the circuits a table of 32
  linear pieces, within 6·10⁻⁴ V of it). The lossless line's circuit runs at a relative tolerance of 10⁻⁸: its filament
  is within 0.03 K of an independent method-of-characteristics solution (EX3 step I-E; at the default 10⁻⁶, 0.70 K).
- In the thin-wire solution the lamp is a fixed resistor (the run shows it warms by at most 2.461 mK).
- The grid's wires are perfect conductors (the engine's grid wire has no skin effect); copper's effect in the first
  53 ns is computed beside it by the thin-wire solution (0.34 %).
- Watch's map: in the cells next to a wire the colour is the grid's sub-cell field of the thin wire (the potential
  difference across the cell), not the field at that point, so the map is qualitative there; the powers shown are the
  grid's own Poynting sums (exact for the grid), the power «between the wires» through a 3 × 3 m window of the
  mid-plane, not the whole plane. [error in earlier] Before review EX3-lines the grid's flux monitor averaged the fields
  to its cells' centres, which next to a thin wire misses most of the flux (11–24 % of V·I through a line's cross-section).
- Lossless wires are an idealisation; after 1 s only the line theory is computed for them.
- Lenz's supply: an ideal 2.5 V step (the paper's switch takes about 10 ns, and its supply's collapse under the 30 Ω
  load is not modelled).

## Prior art

- Veritasium, «The Big Misconception About Electricity» (video, 2021), and the analyses it links («bigcircuit»
  slides: Olsen's common and differential modes, the transmission-line model with R = 2Z₀). Olsen's ~400 Ω (after
  Landt & Miller 1976) is the common mode's V/2 over the total current of one equivalent wire of radius √(aD), not a
  computed time course; for these wires the thin-wire solution gives that quantity as 404 Ω at 3.3 ns, growing to 755 Ω
  at 50 ns and 1.11 kΩ at 1 µs. Olsen also notes that the antenna current «decays slowly away from the source due to
  radiation» (along the wires).
- Veritasium, «How Electricity Actually Works» (video, 2022): an experiment and simulations with Ansys and Richard
  Abbott's modelling; their numbers are in the video only, none taken here.
- Lenz, «The Cable to the Moon», arXiv:2501.03896 (2025): the coaxial miniature reproduced here.
- Pejović, «Transmission Lines and Light Bulbs: A Case Study» (slides, Zenodo, 2022): the same geometry (1 m apart,
  1.5·10⁸ m each way) with copper wires of 1.382 mm diameter and a 12 V 21 W lamp (0.5 Ω cold), a constant DC resistance
  per metre (no skin effect in it), by the line theory and an FFT: the lamp's voltage falls from 3.44 mV to its DC value
  («not enough voltage to make the light bulb shine»).
- Frei, «How Long Does It Take an Engineer to Turn on a Light Bulb?» (COMSOL blog, 2022): a 3-D time-domain model with
  perfectly conducting wires of 30 m, and the remark that finite conductivity could make the bulb turn on at 3.33 ns and
  off later.
- Marin, Sensor and Simulation Note 173 (1973): two parallel wires by the Fourier transform, the two modes (the method
  of the thin-wire solver).
- The mechanism of the long antenna current, on single infinite wires: Latham & Lee, Sensor and Simulation Note 83
  (1969), an infinite cylindrical antenna with uniform resistive loading after a step («the late time behavior of the
  radiation field is inversely proportional to the square of time»); Marin, Sensor and Simulation Note 101 (1970), a
  resistive tubular antenna, the loading «uniform and independent of frequency»; Wu & King (1965) and Liu & Sengupta
  (1974), antennas with nonreflecting resistive loading; Richmond (1979), the admittance of an infinite wire of finite
  conductivity. They give radiated fields or admittances of one wire, not a lamp's current in a two-wire loop.

The search for published analyses (2021–2026) is recorded with the integrator's notes of step R14 and the review
EX3-lines; this world claims no novelty. What was not found published is only the time course of the common mode in
the two-wire light-second loop with copper's frequency-dependent impedance (`STATUS.md` V55 (a)).

## Tests

- `tests/test_r14_long_circuit.py`: the registry's checks; Lenz's two points as the atlas runs them, against the paper's
  recursion written out again in the test and its measured levels; short histories against closed forms the world
  does not use (the lossless line's V/(R + 2Z₀) before the first reflection, the lumped RL loop, the copper loop's
  fractions at 10 and 100 ns); the table above from 10 ns to 1 s to every printed digit (about 15 s); the energy
  integral exact for power laws. With `LFVIZ_R14_SLOW=1`: the whole copper history against the whole table, the energy
  and the warming, and the field run against the Watch captions with every check. With `LFVIZ_R14_ATLAS=<a recordings
  folder>`: the files of the keys this code expects (`index.json` against `site/sitelib.planned_world`; a missing or
  stale key fails, it does not skip), the built circuit atlas's copper point against the same numbers, and the built
  recording's captions; CI's record job runs this group on what it recorded (`pytest -k built` with
  `LFVIZ_R14_ATLAS`).
- `tests/r14_screens.mjs`: every screen in a browser (EN and RU, 1280×800 and 390×844): the captions clear of the
  panels, every label inside the canvas and apart, every Explore point at three times, the phone layout, no horizontal
  scroll, no page error.

Open problems go to `../../STATUS.md` (one place).
