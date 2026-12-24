# s31 — Electromagnetic induction: Faraday's experiments, Lenz's rule, the generator

**English** | [Русский](README.ru.md)

A school demonstration and laboratory work (grade 8: «Опыты Фарадея. Явление электромагнитной индукции. Правило Ленца.
Электрогенератор.», the demonstrations «Опыты Фарадея.», «Зависимость направления индукционного тока от условий его
возникновения.», the lab «Опыты по исследованию явления электромагнитной индукции: исследование изменений значения и
направления индукционного тока.»; grade 11: «Явление электромагнитной индукции. Поток вектора магнитной индукции.
Электродвижущая сила индукции. Закон электромагнитной индукции Фарадея.», «Правило Ленца.», the demonstration
«Зависимость электродвижущей силы индукции от скорости изменения магнитного потока.» and the lab «Исследование явления
электромагнитной индукции.»; AQA 7408 3.7.5.4 «Faraday’s and Lenz’s laws.»; AP Physics 2 unit 12; IB D.4). A magnet moved
through LD Didactic's coils, Lenz's rings on their bar, a magnet falling slowly through a copper tube and a magnet spun
before a coil: the EMF, the current, what a real oscilloscope and multimeter show of them, and the braking force — all
computed in the run from the magnet's field by the engine's `lfphys.core.em.induction`. There are no law parameters.

Design: `../../lfphys/sources/explore_AB4_2026-12-19_design.md` §4.2 (step W31); the engine and its sources:
`../../lfphys/sources/induction_2026-12-23.md` (step E-IND and its processed review).

## 1. The screens

### Watch (two recordings; their numbers are the runs', checked by `tests/test_s31_induction.py`)

* `faraday` (20 s, world 0–5 s twice at ×0.5): the magnet Ø15 × 30 mm pushed into LD's coil 562 15 at 0.3 m/s, held 1 s
  at the centre and pulled out, first with the scope and the 87V's volts across the coil: the EMF rises to 0.4107 V and
  reverses as the magnet leaves; each lobe of the saved record has the area 72.51 mV·s, the change of the flux linkage
  (72.49 mWb) within the record's sampling; the
  87V's display, one pole reaching 80 % in 100 ms, responds at most to 81 % of the peak. Then the 87V's mA input closes
  the coil: 36.31 mA flows, its force opposes the hand, and the hand's work, 3.560 mJ, becomes the coil's and the meter's
  heat.
* `slow_fall` (24 s, the first 0.6 s of the world at ×0.05, then ×1.6): the same magnet Ø12 × 12 mm above a copper tube
  15 × 1.0 and an acrylic tube 22 × 16, each 1 m long: in the acrylic tube it falls freely, 0.401 s between the gates; in
  the copper tube the wall's currents brake it to 5.30 cm/s, 18.69 s between the gates, 47 times longer.

### Explore «Magnet and coil» (60 points: LD 562 13, 562 14 or 562 15 × pushed through at 0.1, 0.3 or 1.0 m/s or dropped from 10 or 20 cm × the north or the south pole toward the coil × open or closed through the 87V's mA input)

The magnet's centre moves from 25 cm before the coil's centre to 25 cm beyond it (a drop: from rest to a pad 25 cm below
the centre); the scope's screen is the run (0.5–5 s on ten divisions; the record 2500 points). Open: the EMF's peak is
the table's steepest slope × v (562 15: 1.36909 Wb/m, so 0.1369 / 0.4107 / 1.3690 V on the scope at 0.1 / 0.3 / 1.0
m/s), each lobe 72.49–72.50 mV·s at every speed (the record's trapezoids; 562 14: 36.19–36.20, 562 13: 17.94 mV·s).
Closed: the current's peak at 0.1 m/s is 12.11 mA (562 15), 15.87 mA (562 14) and 13.95 mA (562 13), the coil's force
16.6, 10.8 and 4.7 mN; the hand's work equals the heat to 10⁻³ (the samples' trapezoids). Dropped from 10 cm the magnet
leaves faster than it enters: the leaving lobe is ×1.45 the entering one (562 15: 1.551 V and −2.244 V; 1.447–1.448 on
every coil), its area larger (69.06 against 72.49 mV·s on 562 15: the magnet starts inside the coil's field; from 25 cm
the two areas are equal). Readouts: the first lobe's peak (from the moment it is reached), the magnet's place, the EMF,
the current, the 87V's display (V open, mA closed), the record's areas and the heat.

### Explore «Lenz's rings» (8 points: the closed or the cut ring × the magnet pushed into it or pulled out of it × 0.2 or 1.0 m/s)

Labbox's device (order 838, item 2.14.84) at its printed minimums (rings 55 mm across, 17 mm wide, 1 mm thick; 160 mm),
built as the seller's photograph shows it: one aluminium strip as wide as the rings, its two ends curled into the rings
under it, one ring closed (its end riveted), the other open, the strip's middle on a needle. The 160 mm are read as the
overall length: the photograph's proportions agree with that, the seller does not say it. The rings' centres are then
52.5 mm from the needle and the strip with its rings has I = 535 g·cm² (R = 0.2893 mΩ, L = 67.29 nH).

The magnet pushed in from 15 cm drives the closed ring away, and the bar does not stop with the hand. When the hand stops
the bar has turned by 4.59° (0.2 m/s) or 0.96° (1.0 m/s); it coasts on, braked by the current its own motion drives in
the ring: 36.4° or 35.9° after 2 s, 51.1° or 50.6° after 10 s. There the run ends, the bar still turning at 0.014 or 0.013
rad/s, 2 % of its largest rate. Pulled out, the ring follows the magnet: the bar has turned by −26.8° or −5.4° when the
hand stops 15 cm away. There the magnet no longer brakes it, and the run is cut where the computed table ends, at −31.5°
(after 0.86 or 0.76 s), the bar still turning at 0.74 rad/s. The cut ring carries no current and does not move. At 1.0 m/s
the ring carries 10.1 A at most (10.2 A as the magnet is pulled out); of the hand's 754 µJ at most 15 µJ are the bar's
kinetic energy, the rest is the ring's heat.

The size of the turn is a hypothesis until a real bar is weighed: it follows from the bar's inertia (535 g·cm² here;
1067 g·cm² with the rings' centres 75 mm from the needle, as on skale.ru's device) and from a needle without friction. The
directions, the cut ring's rest and the energy balance do not depend on it.

### Explore «Pipe» (8 points: copper 15 × 1.0, copper 15 × 1.5, aluminium 15 × 1.0 or acrylic 22 × 16 × the magnet Ø12 × 12 or Ø10 × 20 mm; 7 built, 1 refused)

Each tube 1 m long, the magnet released 20 mm above its top, the gates at its ends. Between the gates: Ø12 × 12 in
copper 15 × 1.0 18.689 s (5.302 cm/s), in aluminium 12.684 s (7.805 cm/s), in acrylic 0.401 s; Ø10 × 20 in copper
15 × 1.0 8.218 s (11.99 cm/s), in copper 15 × 1.5 13.816 s (7.14 cm/s), in aluminium 5.579 s (17.65 cm/s), in acrylic
0.409 s. The Ø12 magnet does not pass the 12.0 mm bore of the 15 × 1.5 tube: that point is refused with that reason. The
magnetic Reynolds number µ₀σvw stays below 0.02 at the entry and below 0.007 at the terminal speed.

### Explore «Generator» (18 points: LD 562 13 or 562 15 × 5, 10 or 20 rev/s × open, 10 Ω with the 87V's mA input, or shorted through its A input)

ALB-D8X0DIA (N42, 12.7 × 25.4 mm, diametric) spins about its own axis 10 mm before the winding's face: Ψ(θ) = Ψ₀ cos θ,
Ψ₀ = 13.665 mWb (562 15) and 3.460 mWb (562 13). The EMF's amplitude 0.429 / 0.859 / 1.717 V (562 15) and 0.109 / 0.217 /
0.435 V (562 13) at 5 / 10 / 20 rev/s; shorted, 562 13 carries 632 mA at 20 rev/s (rms 0.447 A) and the motor gives
1.00 mN·m on average, its power the circuit's heat (125.8 mW). The 87V's reading shown is the rms. Its manual gives the
AC accuracy from 30 Hz for volts and from 45 Hz for amperes, and the magnet turns at 5–20 Hz: the bench says so in the
accuracy's place, and what a real 87V would display there is not known from the manual.

### Lab work: a bench in four parts, nothing judged (the task sheet: FRP grade 8 lab, grade 11 lab and demonstration)

* **Part 1 «Value and direction of the induced current»** (48 points: coil × pushed in or pulled out × pole × 0.1 or
  1.0 m/s × the scope's ground clip on terminal 1 or 2; the coil closed by the 87V's mA input). Instruments: the coil's
  turns, the hand's speed, the 87V's display, MIN MAX and Peak MIN MAX, the scope's Max and Min across the meter. The ways:
  **the display's reading of a fast pulse** — at 1 m/s through 562 15 its MIN MAX reads 49 % of the Peak MIN MAX (at
  0.1 m/s 96 %); **the scope's ground on the other terminal** — Max and Min change places and sign while the 87V reads
  the same; pushed in and pulled out, N and S each reverse the current.
* **Part 2 «EMF and the rate of change of flux»** (18 points: 0.1, 0.2, 0.3, 0.5, 0.7, 1.0 m/s × coil; open). The
  scope's Max against v is a line through 0 (slopes 0.33477, 0.68244, 1.36908 V·s/m: «Computed for this bench»); **the
  speed doubled** doubles the peak and leaves the lobe's area unchanged (N ΔΦ: the right comparison); the 87V's MIN
  MAX falls below the line (76 % of the scope's Max at 0.3 m/s, 30 % at 1.0 m/s): the display is slow, and the positive
  lobe comes second, before the display has come back from the first, negative one.
* **Part 3 «The magnet dropped through the coil»** (15 points: from 5, 10, 15, 20, 25 cm × coil; open): **the drop's
  unequal lobes** — the leaving lobe is ×2.17 / 1.45 / 1.28 / 1.20 / 1.16 the entering one from 5 / 10 / 15 / 20 / 25 cm
  (562 15), since the magnet leaves faster; its area is ×1.54 / 1.05 / 1.01 / 1.00 / 1.00, larger while the magnet starts
  inside the coil's field.
* **Part 4 «Magnetic braking»** (on Explore «Pipe»'s atlas): the gates' time, the distance between the gates, the
  magnet's mass and size, the tube's bore and wall, the sellers' B_r and σ. The ways: **the dipole formula for a long
  magnet** — the student's column from the readings gives for Ø10 × 20 in copper 15 × 1.0 a speed ×3.7 too low (for
  Ø12 × 12 ×1.4); **the plastic tube's free fall** — √(2L/g) from rest (0.451 s) is longer than the gates' time (0.401
  s), since the magnet passes the top gate already moving.

## 2. What is computed, and how

* **The coils' flux linkage** (`core.em.induction.axial_table`, made once by `engine/tables.py` into
  `engine/table_data.py`): the magnet Ø15 × 30 mm as its surface current sheet (B_r 1.30 T), LD's coils as wound turns
  (`iron_core.ld_winding`), Ψ and the exact dΨ/dz every 1 mm from −25 to +25 cm, with the errors the engine measures
  (quadrature ≤ 1.8·10⁻⁶ of Ψ', interpolation ≤ 10⁻⁸).
* **The motion and the circuit**: the hand's legs at their exact speed by L di/dt + R i = −Ψ'(z)v (DOP853), checked
  against `core.em.induction.move` with the magnet free (a body of 10⁶ kg) to 10⁻⁴; a drop by `move` (the magnet, the
  coil's current and gravity in one ODE, its ledger).
* **The instruments** (`theories.models.instruments_electric`): the scope's trace through its 10X probe and bandwidth,
  its Max and Min, the saved record's integrals; the 87V's display (one pole, 80 % in 100 ms, four updates a second), its
  MIN MAX (the response's extremes) and its Peak MIN MAX (the extremes of 250 µs means, against the engine's `read_peak`);
  their accuracies as the manuals print them.
* **Lenz's rings** (`bar_ring_table`, `move_ring_on_bar`): Φ(α, y) through the ring of real section on its bar, every
  0.025 rad from −0.55 to 1.2 rad and every 2.5 mm, the bar's turning from the ring's current, the ledger in the lab frame.
* **The tubes** (`wall_drag`): K_∞ of the infinite wall and its end profile, so that the 1 m tube's drag is exact as a
  sum along the axis; the fall by `move` with K(s); the gates found on the run's own path.
* **The generator** (`theories.approx.circuits` with `induction_circuit.MagnetCoil` and the 87V's own elements): Ψ(θ) of
  the spinning diametric magnet (`rotation_table`), the circuit's transient over 0.25 s of run-in and four turns shown.

## 3. How we know this is right («How we know this is right»)

Every point's checks: ∫ε dt = −ΔΨ (10⁻⁵ of Ψ), the EMF's peak = |dΨ/dz|max·v (10⁻⁴), the hand's legs against `move`
(10⁻⁴), the drop's free fall √(2gh) (10⁻⁶, open), the energy ledgers (10⁻⁸; the hand's 10⁻³), the 87V's Peak MAX against
`read_peak` (10⁻⁹), the ring's ledger (10⁻⁸), its skin depth (20–45 mm against its 1 mm wall), the tube's terminal speed
m g/K (10⁻⁶), the plastic tube's free fall (10⁻⁸), the magnetic Reynolds number, the generator's amplitude Ψ₀ω/|R + jωL|
(2·10⁻³), its EMF Ψ₀ω (10⁻⁴), the motor's power = the heat (2·10⁻³), Tellegen's balance; the tables' measured errors;
the bands of B_r and σ.

## 4. What stays an idealisation (stated in the drawer)

* The magnet uniformly magnetised, µ₀M = B_r = 1.30 T (N42's sellers print 1.29–1.33 T; every EMF and current ∝ B_r, the
  eddy drag ∝ B_r²); its demagnetising field and recoil permeability neglected (about 1–2 %, an estimate).
* LD's winding's size assumed from its printed resistance (EX4's `LD_WINDING`); its printed R and L unchanged by the
  magnet.
* The hand at a constant speed, its starts and stops sudden; the coil for a drop on a stand, a pad 25 cm below.
* The instruments as their manuals print them; the scope's 8 bits not modelled.
* Lenz's rings: the alloy unnamed (31–38 MS/m, 34.5 taken); the printed 160 mm read as the overall length, so the arm
  52.5 mm (another device read, skale.ru's, has 75 mm: the band of the inertia 535–1067 g·cm²); the closed ring's riveted
  overlap and the needle's cap left out; the needle without friction and no air drag on the bar: the size of the turn is a
  hypothesis; the run ends 10 s after the hand stops, or where the computed table ends.
* The tubes: the conductivities of Cu-DHP (43–49.3 MS/m, 46 taken) and EN AW-6060 (31–38, 31.25 taken; the tube is sold
  as 6060/6063); the eddy currents without their own field (µ₀σvw ≤ 0.02); the air's drag neglected (an estimate of 2 %
  of the weight at the bottom of the acrylic tube); the magnet coaxial, without rattling or friction.
* The generator's magnet: no diametric Ø15 × 30 mm magnet was found at a seller; ALB Materials' ALB-D8X0DIA
  (12.7 × 25.4 mm, N42, diametric) is spun instead. The schematic draws it as it is seen along its spin axis: a disc with
  its two poles.
* The 87V's AC readings at 5–20 Hz are the rms: the manual gives them no accuracy (above).

## 5. Sizes and cost

Measured on 2026-12-24 (a private build, Docker, CPU, `--jobs 2`, two CPUs of a shared host): **3.46 MB** (3 460 553 B;
§5 of the design estimated 1.89 MB): Watch `faraday` 58 kB (400 frames), `slow_fall` 27 kB (480 frames); Explore «Magnet
and coil» 60 points 1.24 MB, «Lenz's rings» 8 points 90 kB, «Pipe» 7 + 1 refused 32 kB, «Generator» 18 points 344 kB;
Lab `lab.direction` 48 points 1.02 MB, `lab.rate` 18 points 377 kB, `lab.drop` 15 points 252 kB; the largest point
26.3 kB. CPU: 295 s for the recordings and atlases (165 s of wall), plus the engine's tables made once offline
(`engine/tables.py`, about 6 min of one core; the design estimated 1.09 h in all).

## 6. Tests

`tests/test_s31_induction.py`: the kit; the tables against the engine at their nodes; every bench against its closed forms
with the signs of the poles, the ground clip, the direction and the slit; every number of section 1 (EN and RU) and of the
captions against the frames a student reads, their units, signs and causality; the Lab's columns evaluated on its points
(the built atlas with `LFVIZ_S31_ATLAS`). `tests/s31_screens.mjs`: at every point of every Explore screen, at ten moments,
the drawing against the frame — sizes, places, poles, currents, the ground clip, the light gates, the 87V's text, the
scope's trace — and no label over another.

## 7. Sources

LD Didactic's coils (EX4, `theories.models.iron_core`); ALB Materials' N42 cylinders (E-IND) and its item ALB-D8X0DIA;
supermagnete's and Eclipse Magnetics' N42 sheets; Wieland's plumbing tube catalogue, Deutsches Kupferinstitut, Aurubis,
Wieland and CDA for Cu-DHP; Lemvigh-Müller's aluminium tube ARR51510 (read in a web search's listing of the page on
2026-12-24: the page itself answered an automated client with a bot check) and Hydro, thyssenkrupp, Aalco for
EN AW-6060; RS PRO's acrylic tube 408-4024; Labbox's «Прибор для демонстрации правила Ленца» (order 838, item 2.14.84), its text and photograph, and skale.ru's device; the Fluke 87V's
and the Tektronix TDS2002B's manuals (EX3). Every value is quoted in `engine/kit.py` and the engine's modules.
