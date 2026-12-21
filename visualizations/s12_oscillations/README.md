# s12 — The pendulum and the spring: damping, forced oscillations, resonance

**English** | [Русский](README.ru.md)

A school demonstration and laboratory work (grade 9: «Математический и пружинный маятники.», «Затухающие колебания.
Вынужденные колебания. Резонанс.», the demonstrations «Наблюдение колебаний груза на нити и на пружине.» and
«Наблюдение вынужденных колебаний и резонанса.», the labs «Определение частоты и периода колебаний математического
маятника.», «Исследование зависимости периода колебаний подвешенного к нити груза от длины нити.», «Исследование
зависимости периода колебаний пружинного маятника от массы груза.», «Проверка независимости периода колебаний груза,
подвешенного к нити, от массы груза.», «Измерение ускорения свободного падения.», «Определение жесткости пружины.»;
grade 11: «Представление о затухающих колебаниях. Вынужденные механические колебания. Резонанс.», the lab
«Исследование зависимости периода малых колебаний груза на нити от длины нити и массы груза.» and the demonstration
«Наблюдение резонанса.»; AQA 7408 3.6.1.3 «Effects of damping on oscillations.» and required practical 7, 3.6.1.4
«Resonance and the effects of damping on the sharpness of resonance.»; AP Physics 1 unit 7; IB C.1). A bob on a thread
and a mass on LD Didactic's springs: what their periods depend on, how the air damps them, g and a spring's stiffness
measured on a bench, and a driven spring's resonance — sharp with a disc in air, broad with a disc in water.
Everything shown is computed in the run by the engine's `lfphys.core.mechanics.oscillators`; there are no law
parameters.

Design: `../../lfphys/sources/explore_AB4_2026-12-19_design.md` §1, §2.2, §5, §6, §8–§9 (step W12), with the
integrator's decision of 2026-12-19 on the forced oscillations (below, «The forced oscillations: a change of the
design»); the engine and its sources: `../../lfphys/sources/oscillators_2026-12-19.md`. Review R-S12
(`../../reviews/archive/2026-12-20_internal_AB4-S12-oscillations/`) is processed in its `RESPONSE.md`.

## 1. The screens

### Watch (three recordings; their numbers are the runs', checked by `tests/test_s12_oscillations.py`)

* `decay` (45 s, world 0–90 s at ×2): a steel ball (25.4 mm, 67.35 g) and a wooden ball of the same size (6.0 g),
  each on 1 m of polyamide thread, released from 30° side by side. Their first periods by the light gate are 2.0532 s
  and 2.0511 s, within 0.1 %, though the steel bob is 11 times heavier, against 2π√(l/g) = 2.0182 s: a wide swing is
  slower. The air damps the light bob much faster; the thread's own drag takes 41 % of the steel bob's loss. At 90 s
  the steel bob swings 24.8°, the wooden one 8.0°, whose last period, 2.0211 s, is nearer 2π√(l/g).
* `amplitudes` (30 s at ×1): three steel bobs on 1 m of thread released together from 5°, 45° and 90°; against a small
  swing their first periods are longer by 0.048 %, 3.96 % and 17.6 % (the closed form of the swing without air,
  2K(m)/π: 0.048 %, 4.00 %, 18.03 %; the air shortens the wide swings' first periods as it takes their amplitude).
* `resonance` (36 s, three worlds of 12 s): LD's spring 352 07 with 100 g and a 5 cm disc deep in water, the support
  driven by 5 mm from rest at 0.80, 1.30 and 2.00 Hz: after 12 s the mass swings 8.2 mm almost in step with the
  support, 28.2 mm lagging it by 92° (the resonance: the harmonic balance's peak is at 1.275 Hz, the coil's
  fundamental with the disc's added mass at 1.295 Hz), and 3.8 mm against it (its steady swing 3.9 mm: after 12 s it
  still beats).

### Explore «Pendulum» (48 points: thread 0.25, 0.5, 1 or 2 m × release from 5°, 20°, 45° or 90° × the steel ball, the wooden ball or LD's ball 346 39; 0–60 s at ×3)

The bench: the pivot, the protractor with the release mark, the bob on its thread drawn to scale at the run's angle, the
light gate under the pivot. The plot: the angle against the time from the run's own samples (every 1/50 s). Readouts:
the amplitude (the last turning point), the gate's last period with 2K(m)/π at that amplitude beside it (the swing
without air), the gate's mean period with 2π√(l/g) beside it, the periods counted, and the energy left and lost to the
bob's drag and to the thread's drag. The overlay «energy» draws them as a bar, «the plot» switches the plot on and off.
Two earlier points stay as faded traces on the plot.

### Explore «Spring» (18 points, 14 built and 4 refused: LD 352 10, 352 07 or 352 08 × 50, 100 or 200 g × pulled down 2 or 5 cm; 0–20 s)

The coil drawn through the eleven points of the coil the frame carries (its static stretch along it — a heavy coil
stretches more near the top — and its modes), the hook's and the eye's straight wire, the slotted masses, a ruler in
centimetres from the support, the gate at the rest position; the plot of the end's height. Readouts: the height, the
stretch at rest read from the unloaded spring's end, the gate's last period with the coil's exact fundamental beside it,
the textbook 2π√((m + m_s/3)/k) and 2π√(m/k), the force on the spring's end. Refused, each with the engine's reason:
50 g and 100 g on 352 08 pulled 5 cm (on the way up the tension at the spring's end would fall to zero and its coils
would close), 200 g on 352 10 pulled 2 or 5 cm (the end force passes LD's «max. load: approx. 2 N», taken as printed).

### Explore «Resonance» (14 points, 10 built and 4 refused: a 10 cm disc in air or a 5 cm disc in water × a drive of 0.05, 0.1, 0.2, 0.5, 2, 5 or 10 mm; an axis over the drive's frequency, 41 frequencies a point)

LD's spring 352 07 with 100 g; at each frequency the steady state (the coil's modes integrated over 40 periods from the
harmonic-balance state). The bench at eight phases of the steady period (a stroboscope of the mass, each phase drawn
below the support at its own height), the support's and the mass's heights over two periods, and the resonance curve
of the amplitudes computed up to the frequency shown. In water the disc's rod is drawn broken and the water cut off
above and below: the model's water is unbounded (§5). Each point's 41 frequencies are its own: half of them spread
over 0.6–1.6 × f₀, half crowded at its own peak (in air the peak is a few millihertz wide, in water a tenth of a
hertz). Readouts: the frequency, the end's amplitude with the harmonic balance's beside it, the amplitude over the
drive's, the lag behind the drive, the mean power the disc takes, the Keulegan–Carpenter number, the resonance
frequency and Q_eff by harmonic balance.

### Lab work: a bench in four parts, nothing judged (the task sheet: FRP grade 9 labs, grade 11 lab and demonstration)

1. **The period and the length** (24 points: thread 0.2–1.2 m × steel or wooden ball × release from 5° or 30°, each
   until the gate's twelfth period). A metre rule reads the thread to the knot at the bob's top, calipers the bob's
   diameter, the protractor the release mark (the bob is released within half a division of it: the real angle is
   drawn within ±0.5° for each set-up and shown in the drawer), a stopwatch by hand (the student's own reaction, on the
   wall clock) and the light gate's last period (1 ms). Columns: L, d, θ₀, t, T = t/10, T (gate), l = L + d/2, √l, T².
2. **g from a pendulum** (24 points: thread 0.25–2 m × the steel ball or LD's ball × Moscow or Nicosia, from 5°):
   T² against l, g = 4π²·l/T².
3. **The spring's k two ways** (18 points, 16 built: 50–300 g × LD 352 07, 352 08, 352 10, pulled down 1 cm): a
   balance reads the mass hung and the spring itself, a ruler the stretch at rest from the unloaded spring's end (as
   LD's own measuring example), the gate the period; columns F = m·g, k = F/x, T², k = 4π²m/T², k = 4π²(m + m_s/3)/T².
   250 and 300 g on 352 10 are refused (over its max. load).
4. **The resonance curve** (on Explore «Resonance»'s atlas): the motor's frequency counter (0.1 mHz), the eccentric's
   throw and a scale beside the mass (half of its swing, 1 mm); X against f, Q = f / width; a parabola through the rows
   near the top gives the peak's frequency as its vertex.

**The ways** (each computed and asserted by `tests/test_s12_oscillations.py` to the digits printed; the steel ball,
1.000 m of thread, 5°, in Moscow unless said; the numbers are this bench's, read as the instruments read them: the gate's
twelfth period to 1 ms, the calipers to 0.1 mm, the ruler to 1 mm):

| # | what the student does | what follows (computed) |
|---|---|---|
| 1 | takes the thread to the knot as the length | g low by about r/l: −1.3 % at 1 m |
| 2 | takes the length to the bob's bottom | g high by about r/l: +1.2 % |
| 0 | takes l = L + d/2 and the gate's period | g −0.08 % (the 5° swing's +0.048 %; the bob's size, the thread's own mass and the air +46 ppm in the period) |
| 3 | releases from 30° | the gate's twelfth period +1.5 %, g −3.0 % (at the release 2K(m)/π gives +1.69 % and −3.3 %: by the twelfth period the air has taken some of the swing) |
| 4 | counts the release as «one» and stops at «ten» (nine periods) | T = t/10 short by a tenth: g +23 % |
| 5 | times one period by hand | the stopwatch's ±0.1 s on 2 s: ±10 % in g; over ten periods ±1 % |
| 6 | uses 9.81 as «the» g | Moscow's g is 9.8157 m/s², Nicosia's 9.7975 m/s² (−0.19 %): part 2's slopes tell them apart |
| 7 | the wooden bob | the gate reads its period as the steel bob's (+0.011 % by the run): its buoyancy and the air it carries (+0.118 % with a massless thread) are almost cancelled by its thread's own mass, a larger share of so light a bob (+0.015 % in the small swing); over the thread's band +0.072 % (0.2 mm polyamide) … −0.26 % (0.5 mm cotton) — the sign of the difference is the thread's. Its swing halves in 18 periods from 30°, in 57 from 5° (the steel bob's: 30° → 24.8° in 90 s; the quasi-steady drags', §5) |
| 8 | k = F/x from one load, x read from the unloaded spring's end | the same as the slope of F against x within the ruler's 1 mm (−1.8 … +0.7 %, the smallest stretches the worst): these springs have no initial tension (LD's measuring example: «the calculated values lie on the straight lines through the origin»); an initial tension at the band's top would make it high by +2.8 % at 100 g on 352 07 |
| 9 | k = 4π²m/T² without the spring's own mass | low: −16.1 % at 50 g on 352 07 (its coil 27.7 g; −22.9 % at the mass band's 42.6 g); with m_s/3 −0.6 % (the m_s/3 rule's own error at so heavy a coil and the gate's 1 ms) |
| 10 | reads the resonance's sharpness as the spring's | Q_eff 547, 387, 274 in air (drives 0.05, 0.1, 0.2 mm) and 45 → 3.1 in water (0.05 → 10 mm): the quadratic drag's Q falls as the swing grows, and the water damps tens of times more; in air a drive of 0.5 mm or more is refused (the coils would close). These are the steady-C_D model's numbers (§5: with the plates' oscillating-flow drag, roughly half) |

## 2. The forced oscillations: a change of the design

The design (§2.2) drove LD 352 07 with 100 g and a 10 cm disc in air by 2, 5 and 10 mm. Step E-OSC found that this is
not physical (`../../lfphys/sources/oscillators_2026-12-19.md`; its final report §7 item 1, [error in earlier]): by
harmonic balance the end would swing 207, 327 and 462 mm, while every coil of the hanging spring stays open only while
the swing is below (W' − F₀)/k, 98 mm here (no initial tension); the engine refuses such a run
(`oscillator.coils_closed`). The integrator decided on 2026-12-19 to build the forced oscillations with **both media on
the same spring**, so that the resonance's sharpness against the damping is the lesson: (a) the 10 cm disc in air at
small drives (0.05, 0.1, 0.2 mm: peaks 34.9, 49.4, 69.8 mm, Q_eff 547, 387, 274; the peaks 2.8–5.5 mHz wide), and
(b) the 5 cm disc in water at up to 10 mm (2, 5, 10 mm: peaks 17.9, 28.5, 40.6 mm, Q_eff 7.1, 4.4, 3.1), the disc's
added mass moving the coil's fundamental from 1.519 Hz (in air, with the coil's 27.7 g) to 1.295 Hz. The air's drives
of 0.5, 2, 5 and 10 mm are in the grid and refused, each with the engine's own message at the time a coil closes after
the motor is started at the resonance with the mass at rest (95, 12, 4.7 and 2.7 s) and the harmonic balance's peak in
the hint: a wrong way of Lab work part 4, never drawn as motion. That refusal is the steady-C_D model's: with the
plates' oscillating-flow drag (§5) the peak at 0.5 mm would stay below the coils' closing.

## 3. What is computed, and how

* **The pendulum** (`engine/worlds.py PendulumWorld`): `oscillators.Pendulum.release` — the bob a sphere turning with
  its thread about the pivot, I = m(l² + 2r²/5) + m_t·L²/3 with the thread's own mass m_t (0.3 mm of polyamide,
  1140 kg/m³, assumed; LD's ball on its steel wire), its buoyancy and the air it carries; the gravity at the place (the
  WGS 84 normal gravity at 55.75° N, 9.81571 m/s², or 35.17° N, 9.79748 m/s²); the air at 20 °C (U.S. Standard
  Atmosphere 1976 through `core.data`): the bob's buoyancy and the air carried along (C_A = ½); the bob's drag by
  Morrison's sphere curve at its instantaneous Reynolds number; the thread's drag element by element by Sucker &
  Brauer's cylinder correlation. DOP853 at rtol 10⁻¹² (at the engine's default 10⁻¹¹ a 40–60 s swing's energy balance
  reached 1.25·10⁻⁸ on this grid; the engine states 2·10⁻⁸ over 100 periods at its default; this world's own tolerance
  is 10⁻⁸). The light gate under the pivot: every second crossing of the vertical ends a period; the turning points give
  the amplitude; the work of each drag is carried in the run.
* **The spring** (`SpringWorld`): `oscillators.SpringOscillator.run` with six modes of the coil (x tan x = m_s/M and the
  higher ones), the coil's own mass, LD's max. load a limit, a run in which a coil closes (352 07, 352 08) or an open
  coil's tension falls to zero (352 10) refused; the static stretch along the coil (the engine's `static_profile`); the
  ruler's stretch from the unloaded spring's end (the engine's `Spring.self_stretch` subtracted); the gate's crossings of
  the rest position found on the run's dense output (Brent's method).
* **The forced oscillations** (`ResonanceWorld`, `DrivenWorld`): the same with four modes, a disc (C_D 1.17, its added
  mass 8ρa³/3, its buoyancy), the support moved by Y·cos ωt; the steady state by the engine's `steady_state` (40
  periods from the harmonic-balance state, DOP853 at rtol 10⁻⁹), the peak, the half-power frequencies and Q_eff by the
  engine's harmonic balance (Brent's method); in time from rest by `run` with the drive.

## 4. How we know this is right («How we know this is right»)

Every point carries its checks: the swing's energy balance E_k + E_p + losses = E₀ (this world's 10⁻⁸; measured on the
build ≤ 2.9·10⁻⁹); the same pendulum without drag against the closed form T₀·2K(m)/π (2·10⁻⁹); the coil's fundamental
against a chain of 400 and 200 masses with Richardson's extrapolation (10⁻⁸); the coil's energy balance (10⁻⁷); each
steady state against the harmonic balance (10⁻²; measured on the build ≤ 4.0·10⁻³ at Q ≈ 3: the quadratic drag's higher
harmonics), its settling (3·10⁻⁴; measured ≤ 2.3·10⁻⁴ off the peaks in water) and the motor's mean power against the disc's, relative to the
disc's (10⁻¹; measured ≤ 1·10⁻³ at the peaks and up to 6.1 % off them, near the sweep's high end, in air and in water at
≤ 0.5 mm: what is left
of the free oscillation the harmonic-balance start excites still exchanges energy with the motor; the readout shows the
disc's power, the steady state's dissipation). Information beside them: the thread's own mass and its band, the m_s/3
rule's deviation, the bob turning with its thread, Stokes's band for the air carried along, the wood's density band, the
thread's thickness and material band, the drag laws' ranges, the history force's bound, the coil's own mass and
initial tension with their bands, the air's drag on the slotted masses, the largest end force against LD's max. load,
the disc's work outside its measured range, the disc's oscillating-flow band, the tank's estimates.

## 5. What stays an idealisation (stated in the drawer)

* The bob a rigid sphere turning with a straight, inextensible thread (0.3 mm of polyamide assumed, a band of 0.2–0.5 mm
  and of polyamide to cotton: its mass shortens the period by 100 ppm with the steel bob and 1127 ppm with the wooden
  one at 1 m, and over the band changes the sign of way 7; the band's amplitude after 60 s a drawer value); the pivot
  fixed and without friction; the bob turning with its thread (a point attachment would change the period by ≈ 0.08
  (r/l)³, computed per point).
* The air at rest at every instant: the wake the bob meets again on each return is not modelled (the engine's
  `validity`); it changes the bob's speed through the air after its first pass, and so the drag, by an amount the
  engine does not state.
* The drags quasi-steady at their instantaneous Reynolds numbers; no history force. Over Explore «Pendulum»'s 48 points
  Basset's kernel would do 1.5–108 % of the drags' work and bounds any smaller kernel's by 0.18–17.7 times it; 22 of the 48
  points are above 2 times, most with short threads and small swings (18 of the 22 at 0.25 or 0.5 m, 16 from 5° or
  20°; the largest, 17.7 times, LD's ball on 0.25 m from 5°; each point's own numbers at the end of its 60 s swing): the shown damping — and way 7's halvings — are the quasi-steady drag's, a hypothesis until
  compared with a measured decay (E-OSC's open item 3, [weakens]).
* The air carried along with C_A = ½; Stokes's small-oscillation theory gives about 1.05 at these periods, a band
  shown per point (E-OSC's open item 4, [neutral]).
* The wooden ball's density 700 kg/m³ (a band of 600–800); LD's ball 346 39 by its printed size and mass only.
* LD prints neither a spring's own mass nor its initial tension. LD's own measuring example for 352 07 and 352 08
  (LD Physics Leaflets P1.2.1.1 «Expansion of a helical spring»: «the calculated values lie on the straight lines
  through the origin») shows no initial tension: 0 is taken, a band of 0–0.12 N (352 07) and 0–0.14 N (352 08), what
  two standard deviations of its readings allow. LD's photographs show 352 07 and 352 08 close-wound and 352 10 with its
  turns apart (an open coil: no initial tension). The coils' mass follows from k, the outer diameter and the closed
  length (or the turns) by the coil's rate k = Gd⁴/(8D³N) (steel, G = 80 GPa): 352 07 27.7 g and 352 08 20.6 g, their
  closed coils 8.34 and 8.40 cm, which hung under their own weight are as long as LD's measured unloaded springs (up to
  42.6 and 31.4 g if the printed 12 cm were the closed coil; the rest of the printed length is the hook and the eye);
  352 10 an open coil of about 40 turns, 12.4 g (35–45 turns: 10.2–14.8 g). The drawer shows per point the period over
  the mass's band and F/x at the tension band's top. The coil uniform, linear, in vertical motion only, without internal
  damping; no air drag on the coil or the slotted masses (its size per point: about 1 % of the amplitude in 20 s); the
  coils' contact not modelled (a closing coil is refused).
* The disc's drag by the steady C_D = 1.17 of a disc broadside at Re ≥ 10⁴ (White, Table 7.3), used here in oscillating
  flow at Keulegan–Carpenter numbers 0.3–5 and mostly below Re 10⁴ (the share of its work outside that range shown per
  frequency): a stated model. No disc was found measured at this bench's frequency parameter (D²/νT ≈ 10³–3·10³); the
  open disc measurement read is of a heave plate below a free surface at 62 251 and KC ≤ 1.2. Keulegan & Carpenter's
  flat plates in oscillating flow (J. Res. NBS 60, 423 (1958), Table 4), at a frequency parameter of 2–3·10³, had 2.7–6.4
  times their steady drag at U_mT/D 1.7–6.1 («For the plates the higher values of the drag coefficient are associated
  with the smaller values of UmT/D»). With the disc's C_D so raised at each point's peak (the drawer's band) the peaks
  and Q_eff would be: in air 13.8–15.9 / 21.3–23.9 / 31.7–37.5 mm, Q_eff 217–250 / 167–188 / 124–147 (0.05 / 0.1 /
  0.2 mm); in water at 2 / 5 / 10 mm 7.3–8.3 / 13.3–14.7 / 20.3–25.3 mm, Q_eff 2.7–3.2 / 1.9–2.2 / 1.4–1.8; at 0.05–0.5
  mm the peaks' KC (0.36–1.1) lies below the plates' smallest, where their drag rose further: at least 5.0–6.4 times
  (Q_eff 17.7–20.0 at 0.05 mm against 45). The lessons stand (sharp in air, broad in water, Q falling with the drive);
  the numbers are the steady model's to roughly a factor two (E-OSC's open item 2, [weakens]). Its added mass 8ρa³/3
  (Lamb, potential flow).
* The water unbounded: a tank 60 cm across with the disc 20 cm or more below its surface and above its bottom, drawn
  cut off. Estimates there (not a flow computation): the walls would speed the water round the disc and raise the drag
  by about 1.4 % (the ring's area), the images of the walls, the surface and the bottom change the added mass by about
  8·10⁻⁴, and the surface's waves would take below 10⁻² of the disc's damping (Haskind's relation for a heaving body at
  that depth).
* The motor's eccentric a pure Y·cos ωt, its frequency held exactly (a real motor's drift would blur the air's peak,
  a few millihertz wide); the surface forces where the disc's rod crosses the water left out.

## 6. Sizes and cost

The full private build of 2026-12-21 (step PA3, `site/record.py --world s12_oscillations --jobs 2`, Docker, CPU, 2 cores
of an i9-9900K shared with another build, 593 s of wall): **4.89 MB** in all (the target 12 MB), every point under 49 kB
(the target 150 kB); the CPU column is that build's (about 1 050 s in all; on a quiet host W12 measured about half).

| part | points | gzip | largest point | CPU |
|---|---|---|---|---|
| Watch `decay` (900 frames), `amplitudes` (750), `resonance` (720) | — | 94, 66, 77 kB | — | 9, 5, 3 s |
| Explore «Pendulum» | 48 | 2.01 MB | 44.6 kB | 268 s |
| Explore «Spring» | 14 + 4 refused | 0.65 MB | 48.8 kB | 28 s |
| Explore «Resonance» | 10 + 4 refused, 41 frequencies each | 0.48 MB | 48.4 kB | 507 s |
| Lab part 1 `lab.length` | 24 | 0.54 MB | 28.6 kB | 92 s |
| Lab part 2 `lab.g` | 24 | 0.60 MB | 34.6 kB | 78 s |
| Lab part 3 `lab.spring` | 16 + 2 refused | 0.37 MB | 39.9 kB | 65 s |

The swings are integrated at rtol 10⁻¹² (a 60 s point a few seconds, with the thread band's two runs at 10⁻⁸), a steady
state at 10⁻⁹ (0.6–1.0 s a frequency); a refused air drive's run from rest until its coil closes up to 14 s.

## 7. Tests

`tests/test_s12_oscillations.py`: the kit's values (the thread's mass, the coils from LD's measuring example); the
sweep's frequencies; the worlds against the engine (the gate against the crossings, the coil's shape against z, the
stroboscope's coil from the support at every phase, the refusals with the engine's reasons and the bench's times, Q_eff
against the drive, the power shown the disc's); every way of the bench (above), read from the built atlas with
`LFVIZ_S12_ATLAS` or computed by the atlas's runner, to the digits this README prints in both languages; the Watch
captions' numbers against the worlds; with a built atlas (tests named «built»), every point of every atlas ends with its
checks ✓, the ranges of §4–§5 over the grid, and the recordings' captions are their own numbers.
`tests/s12_screens.mjs`: the screens in a browser (1280 × 800 and 390 × 844, English and Russian) from the view's
`canvas.__layout` (the stroboscope's coil from the drawn support and its end where the run's height of the mass puts it).

## 8. Sources

* LD Didactic's shop pages (read 2026-12-19): 352 10 «Spring constant: 3 Nm -1 max. load: approx. 2 N Length: 15 cm
  Diameter: 3 cm», 352 07 «Spring constant: 10 Nm - 1 max. load: 5 N Length: 12 cm Diameter: 2 cm», 352 08 «Spring
  constant: 25 Nm - 1 max. load: 5 N Length: 12 cm Diameter: 1.5 cm», 346 39 «Ball diameter: 60 mm Weight: 0.8 kg Steel
  wire: 20 m»; their photographs (read 2026-12-20): 352 07 and 352 08 close-wound with a hook and an eye on straight
  wire ends, 352 10 with its turns apart and a loop at each end.
* LD Physics Leaflets P1.2.1.1 «Expansion of a helical spring» (LD Didactic), the measuring example, Tables 1 and 2: the
  unloaded lengths 9.7 cm (∅ 20 mm, 352 07) and 8.8 cm (∅ 15 mm, 352 08) and the stretches of up to seven weights of
  50 g; «Within the accuracy of measurement, the calculated values lie on the straight lines through the origin drawn
  in the diagram.»
* The coil's rate: S. Ilijić, A. Babić, D. Ivrlač, A. DeBenedictis, «The nonlinearity of helical springs: An energy-based
  approach», arXiv:2510.16960 (2025), eq. (34) (the engine's `helical_coil`).
* G. H. Keulegan, L. H. Carpenter, «Forces on cylinders and plates in an oscillating fluid», J. Res. Natl. Bur. Stand.
  60, 423 (1958), Table 4 (the engine's `drag_cylinder.KC_PLATES_1958`).
* The engine's sources (`../../lfphys/sources/oscillators_2026-12-19.md`): Sucker & Brauer's cylinder correlation (as
  printed by H. Martin 2002), H. Lamb, Hydrodynamics (1916), Art. 68, 102, 343, 356, F. M. White, Fluid Mechanics,
  Tables 7.2 and 7.3; Morrison's sphere curve; the WGS 84 normal gravity; the U.S. Standard Atmosphere 1976; IAPWS water
  through the NIST WebBook.
* The stopwatch's error: Faux & Godolphin, Am. J. Phys. 87, 110 (2019) (as S03).
* The curricula: the FRP OOO 7–9 and SOO 10–11 «Физика» (2025), AQA 7408 v1.3, the AP Physics 1 CED (as the design's
  §1.4, its quotations checked in the downloaded texts).
