# EX3, electricity: circuits from school to research — design (2026-11-29)

This document designs the electricity part of batch **EX3** on the owner's request of 2026-11-29 (`AGENTS.md` §1,
«Lenses at school, and electricity for every audience», its second paragraph): circuits with standard elements, DC and
AC supplies; at school simple benches (a lamp switched on and off «с отображением как течет ток», AC and the output
signal after filtering by a diode, a capacitor and the like); at university more complex circuits (a transformer, the
phase switching of an inverter, soft switching, the electrons' motion in a wire with their charge, number and the
cross-section giving the current); for researchers effects such as the current not flowing only along the wire (a very
long circuit, the source below, the lamp above, the wires running far to the left and right: «после включения ток
должен очень долго течь по проводу, но лампа включается раньше, т.к. энергия не только передается по проводу»). The
lenses part of EX3 has its own design. This is the design only: it changes no code.

The owner's standard (`AGENTS.md` §1, 2026-11-18): «мы делаем достоверные и точные симуляции. это суть движка и всего
проекта. это не анимация и не упрощения, все должно строго считаться и соответствовать известным законам физики»;
real devices and materials «до реальных физических явлений»; Lab work is a narrow bench used in right and wrong ways,
nothing hidden, no grading; every remaining idealisation is stated in the drawer and in STATUS; reviews only of what is
new, in parts (2026-11-28).

**How the numbers were obtained.** Every number marked *computed* was computed for this design by the three scripts in
`explore_EX3_electricity_2026-11-29/` (each with its SPDX lines; their outputs beside them as `*.txt`), run in Docker
(image `lfphys-viz`, `LFPHYS_NO_GPU=1`, `--memory` 4–8g, containers `lf-ex3-de-*`, the repository mounted read-only
at HEAD 1b20729, `PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys`): `ex3e_long_circuit_tl.py`
(transmission lines, Lenz's and Abbott's numbers, real copper), `ex3e_devices.py` (copper's electrons, the filament
lamp, the 1N4007 rectifier, ZVS charges), `ex3e_gap_fdtd.py` (the engine's own 3-D Maxwell solver on the research
bench's first nanoseconds). Every device value and every quotation was read in a text downloaded for this design
(Appendix B: URL and sha256 prefix; no e-mail address or personal identifier was sent in any request); where a source
could not be fetched it is said, and no value is taken from it. Numbers marked *estimate* are derived from measured
parts and say how. Status tags: [useful], [neutral], [weakens], [error in earlier].

---

## 0. Decisions in brief

1. **Five worlds** (§1.1): `s26_lamp_circuit` (school: a lamp switched on, how the current flows, the lamp's I(U) with
   real meters), `s32_ac_filter` (school: AC, a diode, a capacitor, an RC filter on an oscilloscope),
   `u45_power_electronics` (university: a transformer, an inverter's switching and soft switching on a published
   800 W converter), `u46_electrons_in_wire` (university: I = nqvA with copper's real electrons), `r14_long_circuit`
   (research: the light-second circuit). S24, S25, S27, U12 stay planned; the free circuit editor is the laboratory
   p06's (§8 item 1).
2. **How a student builds a circuit** (§1.4): a fixed bench with slots (elements, meter placements, switches) whose every
   combination is a precomputed atlas point — the wrong placements included — on the site and the server; a free
   circuit computed live only in the server-side laboratory p06; the engine in the browser rejected by the owner's
   rule that the site plays recordings.
3. **The engine** (§2): a network solver `theories.approx.circuits` (MNA in charge–flux form, TR-BDF2 with error
   control, Newton with junction limiting, breakpoints, AC, periodic steady state, Tellegen's balance as a running
   check), real devices `theories.models.circuit_devices` (the 1N4007 from Vishay's model file, a tungsten filament from
   measured tungsten data, superjunction MOSFETs from Infineon's sheets, transformers measured or on N87 ferrite),
   real instruments (meters, oscilloscope, supplies), lossy lines with copper's exact skin effect
   `theories.approx.tline`, the free-electron model `theories.models.free_electrons`, and thin wires and lumped elements
   in `core.em.fdtd`. **[error in earlier]** the plan's «M2 `core.circuits`»: Kirchhoff's lumped laws are an
   approximation of Maxwell's, which the engine has, so `LAYERS.md` puts them in `theories.approx` (§1.3).
4. **«How the current flows» at school** (§3.1): its value and direction on every branch, the electrons at their true
   drift (0.04 mm/s in the lamp's leads) and thermal speed (1.57·10⁶ m/s), the field's arrival in nanoseconds (an
   FDTD recording of the bench's own layout), the lamp's 14-fold inrush and 40 ms warm-up (*computed*); never charges
   racing round the loop.
5. **Lab benches with right and wrong ways** (§3.2, §3.3, §4.1, §4.2): an ammeter in parallel (the lamp dark, the fuse),
   a voltmeter across the lamp and the ammeter (the burden), a reading during the inrush, the cold resistance taken for
   the hot (3.69 A predicted against 0.26 A, *computed*), RMS taken for peak (12.73 V peak, 11.65 V smoothed at 470 µF,
   *computed*), the ripple's closed form (2.39 V against 1.96 V at 100 µF, *computed*), τ at 63 % of the wrong final
   value or with a 1 MΩ probe (half of τ), ZVS predicted from E_oss instead of Q_oss·V (10 times too little energy,
   *computed*), the dead time, one tagged electron instead of 10¹⁰ (a 0.2 m random walk against a 74 µm drift,
   *computed*).
6. **The research bench** (§5): Lenz's measured miniature (1.5 V then ~2.5 V) and Abbott's two claims reproduced
   exactly by two methods; Olsen's ~400 Ω antenna impedance reproduced by the engine's FDTD (384 Ω at 0.5 m/c)
   [error in earlier: a different quantity, §11 «After the review EX3-lines»];
   **new**: the engine's Maxwell solver shows the lamp's voltage starting at the gap's light time (0.975 m/c) and,
   at 50 ns, only 55 % (R = 28.8 Ω) and 44 % (R = 2Z₀) of the transmission-line value, because a common («antenna»)
   current half the size of the line current persists in the wires (*computed*); with **real copper wires** of 1 mm the
   lamp's current is largest at the start (7.23 mA) and decays to a DC current of 3.6 µA, the wave never returning
   from a light-second (attenuation e^(−993)), so the lamp never glows: 3.7·10⁻⁷ J in 10⁴ s, at most 3 mK of warming (*computed*). Status: hypothesis
   until the world reproduces it.
7. **Budgets** (§7, *estimate*): s26 ~3.0 MB, s32 ~2.1 MB, u45 ~8.4 MB, u46 ~0.6 MB, r14 ~3–5 MB.
8. **Plan** (§10): about 40 agent-days; the first usable part (the school lamp bench and the electrons bench) after
   about 12; five reviews, one per new part (the owner's rule of 2026-11-28).
9. **For the owner** (§8): five items with recommendations — the free circuit editor's timing, U12, the school lamp's
   filament data, a second transformer core for saturation, and a solver for the antenna mode's long decay.

---

## 1. What is common

### 1.1 The worlds, their ids and audiences

The registry's rule is one world per audience and topic (`AGENTS.md` §3 rule 14), the folder named by the plan id
(`visualizations/RULES.md` §8). The plan (`sources/audiences_2026-11-12_plan.md` §1.6, §2.2, §6.1) already holds the
school items S24 (current, voltage, Ohm's law), S25 (connections), S26 (work and power of a current, the lamp), S27
(EMF and internal resistance), S28 (current in media: the diode), S32 (the oscillating circuit, AC, resonance, the
transformer), the university item U12 (circuits: transients, phasors, filters, the transmission line), the engine
module M2 «modified nodal analysis … diode (Shockley) and lamp filament R(T) as `theories.models`», and the
laboratory p06 «Electricity and magnetism». The owner's request maps onto them as follows:

| world | audience, ui | plan item it builds | what the owner asked for in it |
|---|---|---|---|
| `s26_lamp_circuit` «A lamp in a circuit» | school, `school` | S26 (with the parts of S24 and S27 that a lamp bench needs; S24, S25, S27 stay planned as their own benches) | a lamp switched on and off with how the current flows; DC supply; real meters |
| `s32_ac_filter` «Alternating current, a diode and a capacitor» | school, `school` | S32's AC part and S28's diode part (S32's LC circuit, resonance and transformer stay planned) | AC supply and the output signal after filtering (a diode, a capacitor, a bridge, an RC filter) on an oscilloscope |
| `u45_power_electronics` «Transformer, inverter and soft switching» | university, `standard` | new item U45 (beside U12, which stays planned for transients, phasors and the line) | a transformer, an inverter's phase switching, soft switching |
| `u46_electrons_in_wire` «Electrons in a wire: I = nqvA» | university, `standard` | new item U46 | the electrons' motion in a wire, their charge and number, the cross-section, the current |
| `r14_long_circuit` «The light-second circuit: where the lamp's energy comes from» | research, `full` | new item R14 | the long circuit: the lamp lights before the current has gone round |

The ids U45, U46 and R14 are the next free numbers (U31–U44 and R11–R13 are worlds, U01–U30 and R01–R10 planned).
`related` links the five both ways, and to S24, S25, S27, S28, U12 and p06. A free circuit bench — a schematic editor
computing live — is the laboratory p06's (§1.4); EX3 builds the engine it needs.

### 1.2 Prior art: what existing simulations compute, and what ours adds

Read for this design (Appendix B): PhET's *Circuit Construction Kit* model description (`doc/model.md` of
`phetsims/circuit-construction-kit-common`, which serves the DC, AC and virtual-lab simulations), and CircuitJS1 (Paul
Falstad's simulator; its README and the source of its lamp element, `LampElm.java`).

- **PhET Circuit Construction Kit (DC, AC).** Its model note says: «This simulation uses Kirchoff's laws to determine
  voltages and currents with the Modified Nodal Analysis strategy», and for AC «we use companion models for the
  nonlinear circuit elements such as Inductors and Capacitors». Its meters are ideal: «Ammeters have zero resistance,
  and will always have zero voltage across them» and «Voltmeters have infinite resistance, and will always have zero
  current flowing through them»; wires «are constrained to have small but nonzero resistivity to avoid numerical
  errors» («The minimum wire resistivity is 1E-10 Ohm*meters»); household items get fixed estimated resistances
  («Pencil - 25 Ohms»). It draws the charges moving along the wires (its implementation notes: «ChargeNode can render
  positive or negative charges», «show the electrons going "through" the socket»). So: a correct linear solver, ideal
  meters (an ammeter in parallel cannot do what it does on a bench), and charges drawn at a display speed, not at the
  millimetres per second they drift.
- **CircuitJS1 (Falstad).** GPL-2.0-or-later («GNU General Public License … version 2 … or (at your option) any later
  version»), so not a dependency and not a comparison inside the repository (`AGENTS.md` §3 rule 8). Its time step is
  fixed and halved on non-convergence (`CirSim.java`: `timeStep = Math.min(timeStep*2, maxTimeStep)` after three good
  iterations; no local-truncation-error control). Its lamp computes a temperature: the resistance is a fitted formula
  «based on http://www.intusoft.com/nlpdf/nl11.pdf», `resistance = nom_r*(1.26104 - 4.90662*Math.sqrt(17.1839/tp -
  0.00318794) - 7.8569/(tp - 187.56))`, the heat capacity `1.57e-4*nom_pow` scaled by a user's warm-up time (`warmTime`, 0.4 s by
  default), the temperature stepped explicitly (`temp += getPower()*sim.timeStep/capw`): a phenomenological lamp
  whose warm-up time is an input, not a consequence of the filament's mass, heat capacity and radiation.
- **The long circuit.** No simulation tool for students computes it. The published analyses are in §5.1.

**What ours computes that they do not** (each item is a design commitment, tested in §2.9): the meters as real
instruments (a digital multimeter's input resistance, an ammeter's shunt and its fuse, a true-RMS or average-responding
AC range, an oscilloscope probe's 1 MΩ ∥ capacitance), so that a wrong connection gives the wrong reading a bench
gives; the lamp as a tungsten filament whose resistance, heat capacity and radiation are measured data, so that its
inrush current and its 30–40 ms warm-up follow (*computed*, §2.7); the diode and the transistors from their
manufacturers' data (SPICE parameters, Co(tr), Qrr); integration with error control (TR-BDF2, §2.1), so that a
switching transition of 100 ns and a mains period of 20 ms are both resolved; the electrons at their real drift
velocity (tens of micrometres per second) and their real thermal motion (1.57·10⁶ m/s), with what each one means for
the current (§4.2); and the long circuit by the engine's Maxwell solver and by the theory of lossy lines with copper's
skin effect, which change the answer (§5.2). Our look, names and layout are our own: a schematic view drawn by the
world, no breadboard pictures, no «construction kit».

### 1.3 Where circuits sit in the engine's layers (`lfphys/LAYERS.md`)

**Decided here, differently from the plan's «M2 `core.circuits`»** [error in earlier]: Kirchhoff's laws for lumped
elements are the quasi-static limit of Maxwell's equations, which the engine has in fuller form
(`core.em.fdtd`); `LAYERS.md` §1 puts «a simplified form of a law the engine *also* has in fuller form, kept for
comparison or speed» into `theories/approx` (ray against wave optics, Newton against Schwarzschild). So the circuit
solver is **`theories.approx.circuits`**, its `conflicts` naming what Maxwell adds (propagation delays, radiation,
the near field between conductors; its validity: the circuit's size ≪ c × the fastest time of interest), and the
long circuit is the place where the two are put side by side (§5). The device models (the diode's Shockley law with
fitted parameters, the filament, the MOSFET's switch-level model, the core's loss law) are phenomenology with fitted or
measured parameters: **`theories.models`**. Measured material data (copper, tungsten, the ferrite) enter
`core.data` with their sources, as `LAYERS.md` §1 admits numbers into the core. The transmission line in the TEM
approximation is also an approximation of Maxwell: `theories.approx.tline`. The free-electron model of the metal is a
model: `theories.models.free_electrons`.

### 1.4 How a student «builds» a circuit: fixed benches on the site, a free bench on a server

The owner's words for a lab: «если нужно собрать электрическую цепь и измерить напряжение в определенных точках, то
они просто ее собирают и измеряют»; and for the public site (2026-11-12): «если страница открывается с github pages, то
только воспроизведение сохраненной записи». Three ways were weighed:

| way | what the student does | what it costs | verdict |
|---|---|---|---|
| A. A fixed bench of slots (the atlas) | the bench is a drawn schematic with a few slots; each slot is a select of elements (a lamp, a resistor of given values, a wire, «open»), the meters are placed by selects (the ammeter «in series at A» or «across the lamp»; the voltmeter «across the lamp» or «across the lamp and the ammeter»), switches are toggles; every combination is a precomputed point | a circuit point is small (the node voltages and branch currents at the frames, a few floats per frame: *estimate* 3–12 kB gzip per point from S03's 4–13 kB with comparable frame counts), so 500–1500 points per atlas fit the 6 MB target; the combinations grow as a product, so a bench has 3–5 slots, not twenty | **chosen for Watch, Explore and Lab work** (site and server): «assembling» is choosing at each slot, the wrong placements included, and the reading is what that circuit gives |
| B. Live computation of a free circuit on the server | a schematic editor; any topology; computed on «▶ Compute live» by the engine | needs an editor in the player (a new framework part: placing elements, wiring, a netlist, validation) and the server; nothing on the public site; an off-grid live point exists today only for a grid's parameters (`atlas_live`), not for a new topology | **the laboratory p06's** (a server-only playground, greyed on the site as the owner set for playgrounds); its engine is EX3's; recorded in the plan, not built in EX3 |
| C. The engine in the browser (Python compiled to WebAssembly) | a free circuit on the static site | departs from the owner's rule that the site only plays recordings; a 20–30 MB runtime download; the engine's tests would have to run in that runtime too | **rejected** (the owner's rule) |

So on the site a bench is assembled from the slots its atlas covers, every wrong way included as a slot choice; on a
server, «▶ Compute live» also computes a slider's off-grid value (as for every atlas). A free circuit waits for p06.
The one thing the owner might weigh differently is how soon p06 comes: §8 item 1.

### 1.5 Time on the screens

A circuit has events on time scales from nanoseconds (a field crossing a desk) to seconds (the eye) and, on the
research bench, minutes (a copper line's diffusion). Each screen declares one clock (`RULES.md` §10); the world adapts
its integration step to the error control (§2.1), and its frames are taken at the screen's rate. Where one story needs
two scales (the school's Watch, §3.2), it is two recordings or a script's `speed` commands, never a stretched time
axis without a label.

---

## 2. The engine

Every new module declares `ABOUT` (`LAYERS.md` §2), is tested against closed forms or a second method (§2.9), and
gets its refusal codes in `lfphys/codes.py`. Nothing here exists yet: the engine has no circuit solver; the only
electrical pieces are `core.em.fdtd` (3-D Maxwell with PEC, conductors, hard sources, probes and Poynting fluxes, used
as it is by `ex3e_gap_fdtd.py`) and `core.em.charges` (point charges).

### 2.1 `theories.approx.circuits` (new; theories, approximation): the network solver

**The law.** Kirchhoff's laws for lumped elements in the charge–flux form

    d/dt q(x, t) + f(x, t) = 0,

x the node voltages, the branch currents of voltage sources and inductors, and the internal states of devices (a
filament's temperature, a core's flux); q the charges and fluxes (so a nonlinear capacitance, a MOSFET's Coss(V),
conserves charge exactly, which a capacitance-times-dv/dt form does not); f the resistive currents and the sources.
Modified nodal analysis (Ho, Ruehli & Brennan 1975) assembles it from element stamps.

**Methods.**
- DC operating point: Newton–Raphson with SPICE's junction limiting (`pnjlim`, Nagel 1975, the SPICE2 thesis), then,
  if it fails, gmin stepping and source stepping; a refusal with the reason (`circuit.no_dc`) otherwise.
- Transient: **TR-BDF2** (Bank, Coughran, Fichtner, Grosse, Rose & Smith 1985), L-stable and second order, with its
  local-truncation-error estimate controlling the step (relative and absolute tolerances stated per quantity:
  `reltol` 1e-6, `vabstol` 1e-9 V, `iabstol` 1e-12 A by default); every step converged by Newton to the same
  tolerances; **breakpoints** at every corner of a source (a PWM edge, a switch's moment, a sine's start), so no edge
  is stepped over; a step that cannot converge is halved down to `hmin`, then refused (`circuit.step_too_small`).
  Implicit and L-stable, because a circuit is stiff (a 25 ms filament and a 10 ns transition in one world); TR alone
  rings on stiff modes, backward Euler damps real oscillations.
- AC: the complex MNA at a frequency, linearised at the operating point (phasors, Bode curves).
- Periodic steady state: the transient run for whole periods until the state repeats to the tolerance (the residual
  reported); used by the rectifier and the inverter screens.

**What it reports every step** (the world's checks): the power balance Σ v·i over all elements = 0 (Tellegen's
theorem; its residual stated against the largest term), the charge at every node conserved, the energy balance of the
run (sources = dissipated + stored), and the step-size history.

**Validity and conflicts** (`ABOUT`): lumped elements, the circuit's size ≪ c × its fastest time; no propagation
delay, radiation or near-field coupling between parts (those are `core.em.fdtd`'s, and `theories.approx.tline`'s for
TEM lines); the long circuit (§5) is where the difference is computed.

**API** (one line each):

| function | what |
|---|---|
| `Circuit()`, `.add(element)`, `.node(name)` | the netlist; elements are objects (below) with their nodes and parameters |
| `Circuit.dc(t=0)` | the operating point: node voltages, branch currents, element powers, iterations |
| `Circuit.transient(t_end, *, t_points=None, reltol, abstol, hmax, breakpoints, events)` | a stream of states (as `orbit_stream`: chunks, so a world can step by frames), with the step history and the checks |
| `Circuit.ac(freqs, *, at=None)` | the complex node voltages and branch currents |
| `Circuit.periodic(period, *, tol, max_periods)` | the periodic steady state and its residual |
| `Circuit.energy()` | the energy ledger of a run (sources, dissipation per element, storage) |
| elements | `Resistor`, `Capacitor(C, esr, esl, leak)`, `Inductor(L, dcr)`, `Coupled([L…], K)`, `VSource(waveform, r_out, i_limit)`, `ISource`, `Switch(r_on, r_off, schedule)`, `Fuse(I²t, r)`, `Wire(material, length, area)` (its resistance from `core.data`), `Ground` |
| waveforms | `DC`, `Sine(V_rms or V_p, f, phase)`, `Step`, `PWM(f, duty, phase, dead)`, `Table` |

Codes: `circuit.floating_node` (a node with no DC path to ground: refused with the node's name), `circuit.loop_of_sources`
(a loop of voltage sources and inductors), `circuit.no_dc`, `circuit.no_convergence`, `circuit.step_too_small`,
`circuit.bad_element` (a value outside its range: R < 0, a coupling matrix not positive definite).

### 2.2 `theories.models.circuit_devices` (new; theories, model): real parts from their data

Each device is a model with the manufacturer's parameters, its `DEVICES` entry quoting the data sheet and the model
file (as `photodetector.DEVICES` does), and the device's own checks against the data sheet's printed values.

| device | model | parameters and their source | checked against the data sheet (*computed*, `ex3e_devices.txt`) |
|---|---|---|---|
| **diode 1N4007** | the Berkeley SPICE diode: Shockley's law with emission coefficient N and series resistance RS, depletion charge (CJO, VJ, M, FC), diffusion charge TT (the reverse recovery), breakdown BV, IBV, temperature EG, XTI | Vishay's model file `1n4007.txt` (© Thomatronik): `is = 1.43733E-008 n = 1.80829 rs = 0.0414712`, `cjo = 2.8119E-011 vj = 0.700053 m = 0.346714`, `tt = 4.10886E-006 bv = 1100 ibv = 10`; the Vishay 1N4001–1N4007 data sheet | V_F(1 A) = 0.886 V (sheet: «1.0 A … VF … 1.1» V, a maximum); C_j(4 V) = 14.5 pF (sheet: typical 15 pF at 4.0 V, 1 MHz) |
| **filament lamp** | a tungsten filament: R(T) = ρ_W(T)·4l/(πd²); m c_p(T) dT/dt = i²R − ε_h(T) σ π d l (T⁴ − T_a⁴); the light from Planck's law × emissivity × CIE V(λ) | ρ_W: White & Minges (1997) as quoted by Tolias (arXiv:1703.06302), «ρel = −0.9680 + 1.9274 × 10−2 T + 7.8260 × 10−6 T 2 − 1.8517 × 10−9 T 3 + 2.0790 × 10−13 T 4 100 K ≤ T ≤ 3600 K» in µΩ cm; c_p: the White–Minges fit (ibid.), 300–3400 K; density 19.25 g cm⁻³ (ibid.); A_r(W) = 183.84 (CIAAW); ε_h = 0.2627 + 2.770·10⁻⁵ T (Cezairliyan & McClure 1971, «in the temperature range 2300 to 3400 K»), the normal spectral emittance at 650 nm 0.3804 − 5.060·10⁻⁷ T (ibid.); the lamp's d and l from its rating and its operating temperature (below) | §2.7: the school lamp МН 3,5-0,26 at 2500 K: d = 30.4 µm, l = 13.0 mm, R_cold 0.949 Ω, R_hot 13.46 Ω (ratio 14.2), inrush 3.69 A against 0.26 A, current within 10 % of rated after 41 ms |
| **MOSFET** (IPP60R180P7, IPA60R280CFD7) | switch-level with real capacitances: the channel as a conductance driven by the gate through the transfer characteristic, R_DS(on)(T_j); Coss(v_DS) as a charge function q_oss(v) fitted to honour the sheet's three printed integrals and points; the body diode as a SPICE diode with the sheet's V_SD and Q_rr; Ciss and Crss for the Miller plateau | data sheets (Infineon), their tables of electrical characteristics: P7 R_DS(on),max 180 mΩ, Co(er) 33 pF, Co(tr) 314 pF, E_oss at 400 V 2.6 µJ, Coss 19 pF at V_DS = 400 V, V_SD 0.9 V at I_F = 5.6 A, t_rr 175 ns, Q_rr 1.3 µC; CFD7 Co(er) 25 pF, Co(tr) 249 pF, E_oss at 400 V 2.0 µJ | the definitions quoted from the sheet: «Co(er) is a fixed capacitance that gives the same stored energy as Coss while VDS is rising from 0 to 400V», «Co(tr) is a fixed capacitance that gives the same charging time as Coss while VDS is rising from 0 to 400V»; the fitted q_oss(v) reproduces Q(400) = Co(tr)·400 V = 125.6 nC and E(400) = 2.6 µJ (P7), 99.6 nC and 2.0 µJ (CFD7), by construction and as a test |
| **transformer** | coupled windings: leakage and magnetising inductances, winding resistances, the core's flux as a state with a single-valued B–H curve (saturation) and the core loss by the improved generalised Steinmetz equation (iGSE, Venkatachalam et al. 2002) | either measured module values (the 800 W PSFB of Infineon AN201709: «Magnetizing inductance … 2.1 mH», «Leakage inductance … 4.3 μH», «Inductor inductance … 21 μH», DCR «280 mΩ max.», turns ratio 22, «3 W core losses, 8 W copper losses»), or a core of ferrite N87 (TDK: «BS (25 °C) mT 490», «BS (100 °C) mT 390», µ_i 2200, P_V «25 kHz, 200 mT, 100 °C … 57», «100 kHz, 200 mT, 100 °C … 375», «300 kHz, 100 mT, 100 °C … 390», «500 kHz, 50 mT, 100 °C … 215» kW/m³) | the Steinmetz exponents through N87's points (*estimate* by hand from the four: α ≈ 1.36 from 25→100 kHz at 200 mT, β ≈ 2.10 from the 300 kHz point; the 500 kHz point then 15 % low): the engine fits them and states each point's residual; a B–H curve needs the sheet's figure (an image), digitised in step E-D with its reading error stated |
| **capacitor**, **inductor** | C with ESR, ESL and leakage; L with DCR and, for an iron or ferrite core, the core above | a real part each (an aluminium electrolytic and a film capacitor, a ferrite choke), chosen in step E-D, every value quoted from its data sheet | — (no value is taken before it is read) |
| **sources** | a laboratory supply (EMF, output resistance, current limit), a battery (EMF and internal resistance), the mains-derived AC supply of a school set (RMS voltage, frequency, winding resistance), a function generator (50 Ω output) | a real instrument's manual each, chosen in step E-M | — |
| **meters** | a digital multimeter (V: input resistance ∥ capacitance; A: shunt, burden voltage, fuse with its I²t; AC: true-RMS or average-responding with its bandwidth; Ω: test current), an oscilloscope (1 MΩ ∥ C input, a 10:1 probe, bandwidth, sampling), a clamp ammeter (no contact) | a real instrument's manual each, chosen in step E-M | — |

**The lamp's geometry.** A lamp's data sheet gives its rating (V, I or P) and often its light output or life, not the
filament's dimensions. The model takes the rating and the filament's operating temperature T_op and solves the two
conditions of the hot steady state, R(T_op) = V²/P and P = ε_h σ π d l T_op⁴, for d and l (*computed*, §2.7); T_op is
a declared parameter with its basis (miniature vacuum lamps run at about 2400–2700 K; the school lamp's value is an
assumption until a measured cold resistance of that lamp is found, then T_op follows from R_hot/R_cold, §8 item 3). A
filament driven above 3695 K (tungsten's melting point, Tolias) **burns out**: the world's event `burnt`, the lamp
an open circuit from then on — what a 3.5 V lamp does on 12 V.

**Validity and conflicts** (stated in each model's `ABOUT`): the diode's SPICE level-1 model (no high-injection
knee beyond RS, a single-time-constant recovery); the filament straight and uncoiled (a coil shades itself: the
real radiating area is smaller), in vacuum (gas-filled lamps lose heat by conduction too), no heat to the leads (the
ends of a short filament are cooler), ε_h extrapolated below 2300 K (Cezairliyan's range; at those temperatures the
radiation is a few per cent of the heat balance during warm-up, and the visible light is below 1 % of the radiated,
§2.7), the visible emissivity grey at the 650 nm value until spectral data are read; the MOSFET switch-level (no
charge-control physics of the channel's transit, no package inductance unless added as an element), Coss(v) from
three printed numbers (the sheet's curve is an image); the core's B–H single-valued (no hysteresis loop; the
hysteresis loss is in iGSE).

### 2.3 Data in `core.data`

| entry | content | source |
|---|---|---|
| `copper_iacs` | resistivity of annealed copper at 20 °C 1.7241 µΩ cm («Volume resistivity of annealed copper at 20 °C=100/58=1.7241 microhm-cm»), temperature coefficient 0.00393 K⁻¹ («temperature coefficient of standard copper to be 0.00393 at 20 °C»), density 8.89 g cm⁻³ («The international standard density for copper, at 20 °C, is 8.89 g/cm3»), A_r 63.546 | NBS Handbook 100 (1966), CIAAW |
| `tungsten_white_minges` | ρ(T) 100–3600 K, c_p(T) 300–3400 K, density 19.25 g cm⁻³ | White & Minges (1997) as quoted by Tolias (2017); A_r 183.84 (CIAAW) |
| `tungsten_cezairliyan` | ε_h(T) 2300–3400 K, ε(650 nm, T) 2000–3000 K; its Table 2 (c_p, ρ, ε_h, ε_λ at 2000–3600 K) as the second source for ρ and c_p | Cezairliyan & McClure, J. Res. NBS 75A, 283 (1971) |
| `ferrite_n87` | B_s at 25 and 100 °C, µ_i, the four P_V points | TDK SIFERRIT N87 (June 2025) |

Each entry carries its range, and the models refuse outside it (`data.out_of_range`) except where an extrapolation is
declared (ε_h below 2300 K: allowed, flagged in the world's drawer).

### 2.4 `theories.approx.tline` (new; theories, approximation): transmission lines

TEM lines in the telegrapher's form, as elements of `circuits`:
- **lossless** (Branin's method of characteristics: each port a resistor Z₀ and a source delayed by the line's
  time), exact delays as breakpoints;
- **lossy with copper's real impedance**: R(ω) from the exact internal impedance of a round wire,
  Z_int = (k/(2πaσ)) I₀(ka)/I₁(ka), k = √(sµ₀σ) (DC resistance at low frequency, the skin effect at high), the
  external inductance and the capacitance of the geometry (two wires: L′ = (µ₀/π) acosh(D/2a), C′ = πε₀/acosh(D/2a);
  a coaxial cable from its data); the port's admittance and the propagation function rationally fitted (vector
  fitting, Gustavsen & Semlyen 1999, to be read in step E-T) and stepped by recursive convolution; the fit's error
  stated per line;
- `z0_two_wire(D, a)`, `z0_coax(...)`, `step_response(line, termination, t)` by numerical inverse Laplace (Talbot and
  de Hoog; the second method in tests).

### 2.5 `core.em.fdtd` (extended): what the long circuit needs

`ex3e_gap_fdtd.py` already ran the research bench's first 50 ns with today's solver (§5.4): wires as one-cell PEC
lines, a hard E cell as an ideal voltage step, a conducting cell as the lamp, Ampère loops of H as current meters.
What it lacks, for the world:
- **a thin wire of a given radius** (the subcell model of Umashankar, Taflove & Beker 1987: the H nodes around the
  wire updated with the wire's logarithmic field): today a one-cell PEC line has the grid's own radius, measured as
  0.199 dx (*computed*: Z₀ = 553.1 Ω at dx = 5 cm, D = 1 m, so a = 9.9 mm), not the copper wire's 1 mm;
- **lumped elements in a cell** (Piket-May, Taflove & Baron 1994): a resistor, a voltage source with its internal
  resistance and a **nonlinear element** (the filament, whose R(T) and thermal state are `circuit_devices`'), updated
  semi-implicitly with the cell's E;
- **monitors** of a current (the Ampère loop around an edge) and a voltage (the line integral of E along a path),
  and the energy flux into a box around the lamp (exists: `add_flux` with a closed box);
- **the wire's own loss** (copper's conductivity as a surface impedance on the thin wire), so that the field solution
  and the lossy line of §2.4 can be compared where both hold.
The two papers were not read for this design (both IEEE, not open); step E-F reads them, or the equivalent open
descriptions, before writing the update, and tests it as §2.9 says.

### 2.6 `theories.models.free_electrons` (new; theories, model): the conduction electrons of a metal

The Drude–Sommerfeld model, every number from the metal's data: n = ρ_m N_A z / A_r (z conduction electrons per
atom), v_F = ħ(3π²n)^{1/3}/m, the relaxation time τ = m/(n e² ρ) from the measured resistivity, the mean free path
v_F τ, the diffusion constant D = v_F² τ/3, the drift v_d = I/(n e A) and the field ρJ. **Tagged electrons**: in a
time t ≫ τ an electron's displacement along the wire is normal with mean v_d t and variance 2Dt (the central limit
over ~10¹³ collisions a second); the exact flights of a few thousand τ are the second method (a Poisson clock with
mean τ, each flight at v_F in a random direction plus the field's acceleration). **The current's noise** is
Johnson–Nyquist's, 4kTΔf/R (thermal equilibrium of the whole metal), not the shot noise of independent electrons
crossing a plane: stated in `ABOUT` as the model's own limit (a classical count of crossings with Poisson statistics
would overstate the fluctuations by many orders; the degenerate electron gas does not fluctuate that way).
Validity: a spherical Fermi surface, an isotropic relaxation time, one conduction electron per atom for copper; the
Hall coefficient's departure from −1/(ne) for real metals (a data value, to be read with its source in step E-D) is
the conflict that the u46 bench shows.

### 2.7 The engine's checks in numbers (*computed* for this design)

| quantity | value | how |
|---|---|---|
| copper: n | 8.425·10²⁸ m⁻³ | 8.89 g cm⁻³ / 63.546 × N_A, one electron per atom |
| copper: v_d at 1 A in 1 mm² | 0.0741 mm/s (4.45 mm in a minute); the field 17.2 mV/m | I/(neA), ρJ |
| copper: v_F, τ, mean free path | 1.570·10⁶ m/s, 2.443·10⁻¹⁴ s, 38.4 nm | §2.6 |
| v_d / v_F at 1 A/mm² | 4.7·10⁻¹¹ | — |
| a school lamp МН 3,5-0,26 at 2500 K | d 30.4 µm, l 13.0 mm, mass 181 µg, R_cold 0.949 Ω, R_hot/R_cold 14.2; inrush 3.69 A; T at 90 % of its rise after 38.5 ms; current within 10 % of 0.26 A after 41 ms; small-signal thermal time 23.9 ms | §2.2, Radau integration |
| the same at 2700 K | d 28.1 µm, l 10.1 mm, ratio 15.6, inrush 4.05 A, 28.5 ms, 30.8 ms | — |
| visible (380–780 nm) share of a black body | 0.014 % at 1200 K, 0.80 % at 1800 K, 3.0 % at 2200 K, 5.9 % at 2500 K, 8.4 % at 2700 K | Planck's law integrated (the lamp's emissivity multiplies it) |
| 1N4007: V_F at 10 mA, 100 mA, 1 A | 0.630, 0.741, 0.886 V | Vishay's model, Lambert W |

### 2.8 Layers and files

| module | layer, kind | file |
|---|---|---|
| `theories.approx.circuits` | theories, approximation | `lfphys/lfphys/theories/approx/circuits.py` (+ `circuits_elements.py` if it passes 1500 lines) |
| `theories.approx.tline` | theories, approximation | `lfphys/lfphys/theories/approx/tline.py` |
| `theories.models.circuit_devices` | theories, model | `lfphys/lfphys/theories/models/circuit_devices.py` |
| `theories.models.free_electrons` | theories, model | `lfphys/lfphys/theories/models/free_electrons.py` |
| `core.data` entries | core, data | `lfphys/lfphys/core/data.py` (the four entries) |
| `core.em.fdtd` extensions | core, numerical solution | `lfphys/lfphys/core/em/fdtd_lumped.py` (new: thin wires, lumped elements), monitors in `fdtd_monitors.py`, hooks in `fdtd.py` |

### 2.9 Tests (each against a closed form or a second method; tolerances well conditioned)

| test | reference | tolerance and why it is robust |
|---|---|---|
| RC and RL steps; an RLC ring (under-, critically and over-damped) | the closed forms | relative 1e-6 at fixed sample times far from zero crossings (an error relative to the amplitude, not to a vanishing value) |
| a resistor ladder of 50 nodes; a Wheatstone bridge off balance | the exact linear solve (rational numbers, `fractions`) | 1e-12 relative to the largest node voltage |
| AC of an RLC filter at 200 frequencies | the closed-form transfer function | 1e-10 in magnitude and phase |
| TR-BDF2's order | the error of an RLC step at h, h/2, h/4 with fixed steps | the ratio 4 ± 0.3 (second order) |
| Tellegen's balance in every test | Σ v i = 0 | 1e-9 of the largest |v i| |
| the diode in series with a resistor | V = I R + N V_t ln(1 + I/I_S) + I R_S solved exactly by Lambert W | 1e-9 relative in I |
| the half-wave rectifier with C | ripple and mean against an independent integration (the diode solved by Lambert W in scipy's LSODA, `ex3e_devices.py`) | 1e-4 relative (both integrate the same ODE to 1e-8) |
| the filament's steady state | the two conditions of §2.2 solved for d, l and back | 1e-10 |
| the filament's warm-up | an independent Radau integration of the same ODE | 1e-6 relative in T(t) |
| the MOSFET's q_oss(v) | the sheet's Co(tr)·400 V and Eoss(400 V) | 1e-9 (constructed to hold them) |
| the transition of a half-bridge leg at constant current | t = 2 Co(tr) V / I (the definition of Co(tr) for a constant current) | 1e-4 |
| the ZVS energy balance of a leg | ½ L I² − ½ L I_end² = Q_oss(V)·V for the inductor held at the rail being left (§4.4) | 1e-6 |
| the lossless line in a loop (Lenz's network) | Lenz's own recursion (the paper's Appendix C) and Bergeron's step, which agree to 9·10⁻¹⁶ V (*computed*) | 1e-12 V |
| the lossy copper line's lamp current | Talbot and de Hoog inversions of the exact I(s) and, independently, the RC line's closed form i = (V/2)√(C′/(πR′t)) where it holds (*computed*: 0.205171 against 0.205036 mA at 0.1 s; 0.020504 against 0.020504 at 10 s) and the DC limit | 1e-4 relative where the closed form applies (between L′/R′ = 0.25 ms and R′C′l² = 993 s it applies to 0.07 % from 0.1 s on) |
| two-wire Z₀ in FDTD (the thin-wire model) | (η₀/π) acosh(D/2a) | 1 % at 20 cells per D, second order with dx |
| the lumped resistor in FDTD | V/I of the cell against R | 0.1 % |
| the FDTD differential current on the two-wire line | the TEM value V/(2Z₀ + R) with the grid's own Z₀ (*computed*: 0.336 against 0.332 η₀⁻¹ V at 50 ns, §5.4) | 2 % after the antenna mode has been subtracted (the sum and difference of the two wires' currents) |
| free electrons: n, v_F, τ, ℓ, D | the closed forms | 1e-12 |
| tagged displacements | mean v_d t, variance 2Dt against exact flights of 10³–10⁴ τ (seeded; the variance's own error known) | the sample's 4σ |
| every `DEVICES` entry | its quoted value read back | exact |

---

## 3. School

### 3.1 What «how the current flows» means, physically, and how the school worlds show it

Three things happen when the switch of a desk circuit closes, on three time scales (*computed*, §2.7, §5):

1. **The field** (and with it the surface charges on the wires that steer it) spreads from the switch along the wires
   at nearly the speed of light: across a 1 m circuit in about 3–10 ns. Within a few tens of nanoseconds the
   current is the same everywhere around the loop (the lumped regime of Kirchhoff's laws). The energy reaches the lamp
   through the space around the wires (the Poynting flux), not inside them.
2. **The filament heats**: the current starts at the cold filament's value (3.7 A for the school lamp МН 3,5-0,26
   on 3.5 V, 14 times the rated 0.26 A) and falls as the tungsten heats; the lamp gives visible light after about
   10 ms and is steady after about 40 ms.
3. **The electrons drift**: 0.04 mm/s in the lamp's leads (0.26 A in 0.5 mm² of copper), 2.3 mm in a minute, while
   each of them moves at 1.57·10⁶ m/s in random directions and collides every 2.4·10⁻¹⁴ s. With AC at 50 Hz they
   oscillate with an amplitude of about 0.17 µm (0.26 A RMS: a peak drift of 0.054 mm/s ÷ 2π·50 Hz) and never travel.

So the school worlds show the current as what a meter reads in each wire (an arrow and a number on every branch, its
thickness the current's size on one fixed scale per screen), the electrons' drift at its true speed in a magnified
window of the wire (a scale bar in micrometres, the elapsed time beside it), and the field's arrival in nanoseconds
in a Watch recording. **No balls racing round the circuit**: the arrow is the current, the window is the electrons, and
both say their scale. **[error in earlier]** none (new topic); recorded as the rule for every circuit world: a current
is never drawn as particles moving at a display speed.

### 3.2 `s26_lamp_circuit` «A lamp in a circuit» (school, ui `school`)

**Curriculum.** The Russian federal programme, grade 8 (`FRP-OOO-2025-base`): «Работа и мощность электрического
тока. Закон Джоуля–Ленца…», its lab «Исследование зависимости силы тока, идущего через лампочку, от напряжения на ней»
(quoted in `sources/audiences_2026-11-12_plan.md` §1.6, row S26, from the programme's text); grade 10
(`FRP-SOO-2025-base`) «Закон Джоуля–Ленца. Мощность электрического тока»; AP 2 unit 11; IB B.5. `related`: S24, S25,
S27, `s32_ac_filter`, `u46_electrons_in_wire`, `r14_long_circuit`.

**The bench** (one drawn schematic, the world's own view, 2-D): a laboratory supply (0–6 V, its output resistance
and current limit from a real supply's manual, step E-M), a switch, the lamp МН 3,5-0,26 in its holder, a
digital multimeter as voltmeter and one as ammeter (real input resistance, shunt, burden, fuse; step E-M), copper
leads of 0.5 mm² (their resistance from `copper_iacs`), and slots: the element (the lamp; a 15 Ω resistor; two lamps
in series; two in parallel), the ammeter's place, the voltmeter's place.

**Watch** (three recordings, captions in EN and RU):

| recording | what | clock |
|---|---|---|
| `warmup` | the switch closes on 3.5 V: the current jumps to 3.7 A, falls to 0.26 A in about 40 ms while the filament's colour and light rise; the plot of I(t) and T(t) beside the schematic | world 0–0.2 s at slow motion ×1/40 (8 s played) |
| `field` | the first 30 ns of the same switching: the field spreads along the leads from the switch, the lamp's current starts when the field reaches it, the loop's current becomes the same everywhere; computed by the engine's FDTD of this bench's own layout (§2.5) | world 0–30 ns at slow motion ×3·10⁻⁹ (9 s played) |
| `drift` | one minute at 0.26 A: the magnified window of a lead shows the electrons' drift, 2.3 mm in that minute, beside the field that arrived in nanoseconds | world 0–60 s at ×10 (6 s played) |

**Explore «The circuit»** (`acts: next`, `time: flight`, from the switch's closing to 0.25 s, `fps` 60 at
slow motion ×1/10, `stop {world_s: 0.25}`; readouts: the current in each branch, the voltage on each element, the
lamp's temperature and power, the inrush peak and its moment): controls U {0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 6} V
× element {lamp, 15 Ω resistor, two lamps in series, two lamps in parallel} = **40 points**. Overlays: the branch
currents, the electrons' window, the I(t) plot. At 6 V the lamp runs at 3047 K with 5.2 times the rated light
(*computed*); 12 V is not on the grid (it burns the filament out in 14 ms, *computed*, and is Lab work's part 3 way).

**Lab work «A lamp's current against its voltage»** (`frp`: the grade-8 lab above, verbatim; `procedure`: one
suggestion; `variants` for grades 8 and 10). Instruments (their divisions and errors from the chosen multimeter's
manual, step E-M; the reading is the meter's display at the cursor's moment):

| id | kind | reads |
|---|---|---|
| `voltmeter` | readout | the multimeter's displayed voltage (its own input resistance in the circuit) |
| `ammeter` | readout | the displayed current (its shunt and burden in the circuit) |
| `ohmmeter` | readout | part 2: the lamp's resistance as the meter measures it, with its own test current on the cold lamp |
| `clock` | readout | the time since the switch closed (the cursor), division 1 ms, error 0 with its reason (the world's clock) |

Parts:

| part | atlas (grid) | stop | what the student does |
|---|---|---|---|
| 1 «Current against voltage» | U {0.25 … 6 V in 0.25 V steps: 24} × ammeter {in series, across the lamp} × voltmeter {across the lamp, across the lamp and the ammeter, in series} = **144 points** | 0.5 s after the switch closes (frames every 5 ms) | sets U, places the meters, closes the switch, reads both meters at a moment of the student's choosing; columns U, I, R = U/I, P = UI |
| 2 «Cold and hot» | element {the lamp; the 15 Ω resistor} × the ohmmeter on the cold element, then U {1, 2, 3.5 V} = **8 points** | 0.5 s | reads the ohmmeter on the cold lamp, then U and I in operation; columns R_ohmmeter, R = U/I |
| 3 «Above the rating» | U {3.5, 4.5, 6, 9, 12 V} = **5 points** | 0.2 s (or the `burnt` event + 20 ms) | the lamp at 12 V burns out (the event, the current falls to 0) |

**The ways and their computed outcomes** (*computed* where marked, from `ex3e_devices.txt`; the meter-dependent
ones are computed in step W26 with the chosen meter's values and asserted on the built atlas; the numbers in italics
below use **illustrative** meter values — 10 MΩ voltmeter input, a 1 Ω shunt on the 400 mA range — only to show the
size of the effect, and are replaced by the real manual's):

| # | what the student does | what follows | why |
|---|---|---|---|
| 1 | voltmeter across the lamp, ammeter in series, reads after the readings settle (≥ 0.2 s), U from 0.25 to 4.5 V | the lamp's I(U) bends: R = U/I rises from 1.95 Ω (0.05 V) through 7.6 Ω (1 V) to 13.46 Ω (3.5 V) (*computed*, the filament's steady state); a line through 0 fits badly, a parabola better | the filament's temperature rises with the power: 520 K at 0.05 V, 1572 K at 1 V, 2500 K at 3.5 V (*computed*) |
| 2 | the same with the 15 Ω resistor | a straight line through 0, R = 15 Ω within the meters' errors | a resistor's temperature barely changes |
| 3 | reads the ammeter 10 ms after closing the switch | a current well above the steady one (the inrush is 3.69 A at t = 0 and decays over ~40 ms, *computed*) | the filament is still cold |
| 4 | the ammeter across the lamp (in parallel) | the lamp goes dark; the ammeter carries the supply's whole current, limited by the supply's current limit, or its fuse blows (the fuse's I²t, the event `fuse`) | the ammeter's shunt is a near short circuit |
| 5 | the voltmeter across the lamp and the ammeter | U reads high by the ammeter's burden: *0.26 V at 0.26 A with a 1 Ω shunt, 7 % of 3.5 V* | the voltmeter now measures two elements |
| 6 | the voltmeter in series (in place of the ammeter) | the voltmeter reads nearly the supply's voltage, the lamp is dark | *10 MΩ in series passes 0.35 µA* |
| 7 | predicts the hot current from the ohmmeter's cold resistance | 3.5 V / 0.949 Ω = 3.69 A predicted, 0.26 A measured (*computed*) | the hot filament's resistance is 14.2 times the cold one (*computed*, 2500 K) |
| 8 | P = UI against U (part 1's table) | P = 0.91 W at 3.5 V; P rises faster than U but slower than U²: P ∝ U^1.55 near the rating (*computed* from the table: 0.7165 W at 3 V, 1.1195 W at 4 V) | R rises with U |
| 9 | 12 V on the 3.5 V lamp | the filament reaches tungsten's melting point after 13.9 ms and opens (*computed*; a real lamp fails at a hot spot sooner, stated) | P = U²/R far above the radiated power at any temperature below 3695 K (the steady state would need 10.2 V to reach it, *computed*) |

**Computed for this bench** (the drawer): R_cold, R_hot, their ratio and T_op's basis; the filament's d, l and mass;
the inrush current and the warm-up times; the visible share at each U; the meters' resistances and how each
placement changes the circuit.

### 3.3 `s32_ac_filter` «Alternating current, a diode and a capacitor» (school, ui `school`)

**Curriculum.** FRP grade 11 «Переменный ток…» and grade 10 «Свойства p–n-перехода…», the demonstration
«Односторонняя проводимость диода» (plan rows S28 and S32, quoted there from the programme); AQA 3.7.5 (AC, RMS and
peak); `related`: S28, S32, U12, `s26_lamp_circuit`, `u45_power_electronics`.

**The bench**: a school AC supply (9 V RMS, 50 Hz, its winding resistance; a real set's manual, step E-M), a 1N4007
(or four as a bridge), an electrolytic capacitor (100, 470, 1000 µF; a real part's ESR), a load (1 kΩ; 100 Ω; a 12 V
5 W lamp), an RC low-pass for part 2 (a function generator's square wave), a two-channel oscilloscope with 10:1 probes
(their 10 MΩ ∥ C) and a multimeter (AC: true-RMS or average-responding, chosen by a toggle; DC).

**Watch** (`story`): the lamp on AC (its filament's temperature swings between 2457.5 and 2540.3 K at 100 Hz, its
visible light by ±14.8 %, *computed*: an incandescent lamp flickers, a little); a diode in series (the lamp lit on half
the cycles, the current's mean, its RMS); a capacitor across the load (the output nearly steady, ripple at 50 Hz); the
bridge (ripple at 100 Hz).

**Explore «Filter»** (the oscilloscope shows the source and the output; readouts: the output's mean, RMS, peak,
ripple peak-to-peak, the diode's peak current, the conduction angle): source {AC 9 V RMS, DC 9 V} × filter {none;
diode; diode + C; bridge; bridge + C} × C {100, 470, 1000 µF} × load {1 kΩ, 100 Ω, lamp} = **90 points** (C ignored
where there is none: the duplicates are the same point, built once, and the slider shows them). Clock: 4 periods
(80 ms) after the periodic steady state is reached (the world integrates the run-in and shows the last 4 periods,
stated), `fps` 50 at slow motion ×1/50.

**Lab work** (two parts):

| part | grid | the ways (*computed* where marked; `ex3e_devices.txt` (C)) |
|---|---|---|
| 1 «Peak, RMS and ripple» (half-wave, C, 1 kΩ) | C {47, 100, 220, 470, 1000, 2200 µF} × meter {true-RMS, average-responding} = 12 | right: the source's 9 V RMS is 12.73 V peak on the oscilloscope; the smoothed output's mean is 11.65 V at 470 µF, above the RMS (*computed*); ripple 453 mV at 470 µF, 214 mV at 1000 µF, 1.96 V at 100 µF (*computed*). Wrong: expecting 9 V at the output (the RMS taken for the peak); the ripple from the closed form (V_p − V_F)/(R f C) over-estimates it, 2.39 V against 1.96 V at 100 µF (*computed*: the capacitor recharges for part of the cycle); ripple read with the multimeter's DC range (it shows the mean only); an average-responding meter on a distorted waveform (its RMS scale is right only for a sine) |
| 2 «The time constant» (RC on a square wave) | R {10 kΩ, 100 kΩ, 1 MΩ} × C {0.1, 1 µF} × probe {10:1, 1:1} = 12 | right: τ = RC from the time to 63 % of the step's final value; wrong: 63 % of the generator's set voltage instead of the final value; with R = 1 MΩ and a 1:1 probe (1 MΩ input) the final value is half and τ is half (Thevenin: V/2, 0.5 MΩ; with the 10:1 probe's 10 MΩ, 10/11 and 0.909 τ: closed forms); the generator's 50 Ω output with R = 10 kΩ changes τ by 0.5 % |

---

## 4. University

### 4.1 `u45_power_electronics` «Transformer, inverter and soft switching» (university, ui `standard`)

**Courses** (`courses`, step W45 reads and quotes them): an introductory power-electronics text (Erickson &
Maksimović, *Fundamentals of Power Electronics*, the chapters on inverters, magnetics and resonant / soft-switching
conversion) and the course's own reference design, Infineon AN201709 «800 W ZVS phase shift full bridge evaluation
board» (read for this design, Appendix B). `basis` of the task sheet: AN201709's words on the transitions: «In order to
reach a zero-voltage turn-on, the energy stored in the resonant inductance is used to discharge the output capacitance
of MOSFET C and charge the output capacitance of MOSFET D», and on the two legs: «C–D starts a ZVS transition after a
power transfer phase, so with more resonant energy available compared to A–B, which starts the transition before the
power transfer».

**The bench.** One converter, the published one, so that its measurements are the bench's reference: AN201709's
phase-shifted full bridge, «Nominal input voltage: 400 V DC», «Output voltage: 12 V±4%», «Max. output current/power:
67 A/800 W», 100 kHz, the transformer module as measured («Magnetizing inductance … 2.1 mH», «Leakage inductance …
4.3 μH», the resonant «Inductor inductance … 21 μH», turns ratio 22, DCR «280 mΩ max.» primary, «0.6 mΩ max.»
secondary), the four primary MOSFETs IPA60R280CFD7 (or the P7 for comparison), synchronous rectifiers on the secondary
(their sheet read in step E-D); and, for the inverter screen, an H-bridge of the same MOSFETs feeding an LC filter and a
load at 50 Hz. Every value not printed in AN201709 or a data sheet (the output choke: its sheet is an image in
AN201709, Figure 22; the PCB's stray inductances) is either read in step E-D (the choke) or stated as absent (the
strays: none modelled, the drawer says so).

**Explore screens** (standard ui; at most 6 controls):

| screen | controls (grid) | points | what it shows |
|---|---|---|---|
| «Transformer» | test {open circuit; short circuit; load} × f {50 Hz, 1, 10, 100 kHz} × V {0.5 V RMS, 10 V, 400 V square} × secondary load {open, 1 Ω, shorted} | 72 (some refused: 400 V at 50 Hz saturates — computed with the N87 core's B–H, the event `saturation`, or refused when the core of the module is unknown: §8 item 4) | the magnetising and leakage currents, the flux, the core loss by iGSE (*estimate*, §2.2), the winding loss |
| «Inverter» | modulation {bipolar, unipolar} × m_a {0.5, 0.8, 1.0} × dead time {0, 100, 300, 1000 ns} × f_sw {10, 20, 50 kHz} | 72 | the legs' switching, the output before and after the LC filter, its spectrum, the body diodes conducting in the dead time and the output's distortion from it, shoot-through at a dead time of 0 (both MOSFETs on: the current limited only by the channels, the event `shoot_through`) |
| «Soft switching» | load {10, 20, 24, 30, 40, 60, 80, 89, 100 % of 67 A} × dead time {50, 100, 200, 300, 400 ns} × device {CFD7, P7} × resonant inductor {21 µH, none} | 180 | each leg's V_DS and gate voltage through its transition (ZVS when V_DS reaches 0 before the gate turns on; the Miller plateau's absence, as AN201709 reads it), the body diode's conduction, the loss per transition (the energy left in Coss at turn-on, ½ dissipated in the channel… computed from q_oss) |

**Lab work** (three parts; `basis` above):

| part | what | the ways and their computed or reproduced outcomes |
|---|---|---|
| 1 «The transformer's two inductances» | measure L_m with the secondary open and L_lk with the secondary shorted, at 100 kHz, 0.5 V RMS, terminals 2–10 (the module's own test conditions, «@ 100 kHz, 0.5 Vrms») | right: L_m 2.1 mH and L_lk 4.3 µH come back (the bench is built from them; the test checks the procedure, not the module); wrong: the leakage measured with the secondary open (one gets L_m + L_lk ≈ L_m); measured from the secondary side and not referred through n² = 484; at DC with an ohmmeter (one gets the DCR, 280 mΩ) |
| 2 «When does a leg switch softly?» | for each load, read V_DS at the gate's turn-on; find the load above which each leg turns on at zero voltage | to reproduce: AN201709 measured «the minimum load current needed to achieve ZVS. This corresponds to around 24% of full load» for one leg and «around 89% of full load» for the other (its Figures 66, 67: «achieves ZVS at 16 A», «at 60 A»). *Estimate* for the harder leg from the energy balance alone (the inductor of 25.3 µH must give Q_oss(400 V)·400 V = 39.8 µJ for two CFD7s, *computed*): 1.78 A in the primary, 39 A at the output (58 %); the energy-only estimate 2·E_oss = 4.0 µJ (the formula for a linear Coss) gives 0.56 A, 12.4 A (19 %) (*computed*). The bench's full simulation must land near 89 %: the difference between 58 % and 89 % is the primary current at the transition (the output choke's ripple, the magnetising current) and the capacitances this estimate leaves out (the transformer's, the rectifiers' reflected through n²). If the built bench misses the published 60 A by more than its stated uncertainty, that is a finding, recorded, not tuned away. Wrong ways: the ZVS condition from E_oss (the superjunction Coss is strongly nonlinear: Q_oss·V is 10.0 times 2·E_oss for the CFD7, 9.7 for the P7, *computed*); the dead time too short (t = 2 Co(tr) V / I: 199 ns at 1 A, 66 ns at 3 A for the CFD7, *computed*: shorter and the channel turns on into a charged Coss) or too long (the body diode conducts, with its reverse recovery, Q_rr 1.3 µC for the P7: hard recovery when the current reverses) |
| 3 «Dead time and distortion» (the inverter) | the output's distortion against the dead time | right: the volt-second error per switching period is the dead time × the bus voltage, its sign the load current's (computed by the bench, against the closed-form average); wrong: dead time 0 (shoot-through) |

**Why one published converter.** A converter designed for the bench would have no measurement to be checked against;
AN201709's has one (the ZVS thresholds, the losses «3 W core losses, 8 W copper losses»). The bench is computed from
its printed values, and what it does not print is either read or stated as absent.

### 4.2 `u46_electrons_in_wire` «Electrons in a wire: I = nqvA» (university, ui `standard`)

**Courses**: Ashcroft & Mermin ch. 1–2 (the Drude and Sommerfeld models), Purcell & Morin ch. 4 (conduction);
`basis` quotations read in step W46.

**The physics shown** (`free_electrons`, §2.6; copper's data from NBS Handbook 100): n = 8.425·10²⁸ m⁻³; at 1 A in
1 mm² the drift is 0.0741 mm/s, while each electron moves at v_F = 1.570·10⁶ m/s and collides every 24.4 fs (mean free
path 38.4 nm); the diffusion constant D = v_F²τ/3 = 0.0201 m²/s (*computed*). So a tagged electron in one second
drifts 74 µm along the wire but wanders √(2Dt) = 0.20 m back and forth: **one electron's path shows nothing of the
current**; the current is the mean of an enormous number.

**Explore «Drift and diffusion»**: current {0.1, 1, 10 A} × cross-section {0.5, 1, 2.5 mm²} × time {1 µs, 1 s, 1 min,
1 h} × tagged electrons N {1, 10², 10⁴, 10⁶, 10⁸, 10¹⁰} = **216 points**, each a seeded sample of N displacements
(drawn exactly from the normal law of §2.6; a histogram and the sample's mean; for N above 10⁶ the histogram of a
subsample and the mean of all, the mean drawn from its exact law), with the drift v_d t marked. Readouts: v_d, the
mean displacement and its σ = √(2Dt/N), the charge that crossed a cross-section, the number of electrons per metre.

**Lab work «Find n from the drift»** (part 1) and «Find n from the Hall voltage» (part 2, a copper strip in a field;
its Hall coefficient from a measured value read in step E-D):

| way | outcome (*computed*) |
|---|---|
| N = 10¹⁰ electrons for 1 s at 1 A in 1 mm²: v_d from the mean, n = I/(e v_d A) | σ of the mean 2.0 µm against 74 µm of drift (2.7 %): n within a few per cent of 8.425·10²⁸ m⁻³ |
| N = 10⁸ for 60 s | σ 155 µm against 4.45 mm (3.5 %) |
| N = 10⁶ for 1 s | σ 200 µm against 74 µm: the drift is below the noise; any n follows |
| one electron | the displacement is ±0.2 m, of either sign |
| the wire's diameter taken for its radius | n four times too small |
| the Fermi speed taken for the drift | n smaller by 2·10¹⁰ |
| part 2: n from the Hall voltage with −1/(ne) | close to the free-electron n for copper, the measured coefficient's departure stated (a value to be read with its source) |

### 4.3 What stays for U12

Transients, phasors, resonance, Bode filters and the transmission line as their own university bench (U12) reuse
EX3's engine unchanged; they are not built in EX3 (the owner's list did not name them; §8 item 2 asks whether to add
them now).

---

## 5. Research: `r14_long_circuit` «The light-second circuit: where the lamp's energy comes from»

### 5.1 The thought experiment and what has been published

- **Veritasium, «The Big Misconception About Electricity» (video, 19 November 2021).** A battery and a switch below,
  a lamp 1 m above, two wires each running out half a light-second and back; the video's description: «The
  misconception is that electrons carry potential energy around a complete conducting loop, transferring their energy
  to the load.» Its answer is 1/c seconds (as Lenz's abstract quotes the question: «Is it half a second, one second, two
  seconds, 1 m/c or none of the above?»). The description credits «Richard Abbott for running a real-life experiment to
  test the model» and links the analyses as «bigcircuit» (a slide deck, read for this design).
- **The «bigcircuit» slides** (linked from the video; two authors' analyses):
  - *Olsen* (WSU, author of a book on transmission-line fields) splits the source into symmetric halves and the
    problem into a **common («antenna») mode** and a **differential («transmission line») mode**. For the antenna mode,
    citing Landt & Miller (IEEE TAP 1976) for an infinite cylindrical antenna: «the ratio of applied pulsed voltage to
    input current is approximately resistive and in the vicinity of 400 Ohms»; for the line mode: «The initial current
    would be approximately V divided by (2 Z0 +2R). Given that Z0 for open wire transmission lines is around 400 Ohms,
    the "transmission line" component of current would be smaller than the "antenna current."» (the slides' figure has a lamp
    in each wire, hence 2R). The two modes' currents subtract in the lamp's wire and add in the source's.
  - *Abbott* (LIGO, Caltech) treats the two wires as a transmission line of Z₀: with the lamp R = 2Z₀ «the voltage
    across the bulb would instantly (practically speaking) go to half of the applied voltage», and the full voltage after
    the round trip; with Z₀ ten times R/2 «At t = 0, the bulb turns on to around 1/10th of the applied voltage» and then
    a stepwise exponential rise «over ~20 years or so» (the wires were a light-year long). The experiment (a function
    generator of 50 Ω, a scaled line): «the light comes on immediately at some intermediate value, and doesn't shut
    off»; no numbers printed.
- **Veritasium, «How Electricity Actually Works» (5 May 2022)**: a follow-up with an experiment and HFSS simulations
  («Ansys for help with the simulations»; «Richard Abbott from Caltech for all his modeling»). Its numbers are in the
  video only; the captions could not be fetched as text (Appendix B), so **no value is taken from it**.
- **Lenz, arXiv:2501.03896 (2025)**: a miniature version with two 10 m coaxial cables (Z = 50 Ω, shorted at the far
  ends), a 2.5 V supply, a MOSFET switch of about 10 ns, and a load resistor. **Measured**: «the voltage across the load
  resistor increases almost instantly from 0 to 1.5 V and remains at this value» for 88 ns, then «increases from 1.5 V
  to approximately 2.5 V»; with 30 Ω «at least 5 distinguishable voltage steps», lower than expected «because the
  supply voltage collapses under load». The signal speed in the cable: 2.27·10⁸ m/s (44 ns for 10 m). Analysis: the
  lossless-line recursion (the paper's Appendix C) and LTspice's lossless line.
- **AlphaPhoenix** (video, December 2021, about 1 km of wire): in the video only; not used.

**Reproduced here (*computed*, `ex3e_long_circuit_tl.txt`)**: Lenz's recursion and an independent Bergeron step of the
same network agree to 9·10⁻¹⁶ V: 1.5000, 2.7000, 2.4600, 2.5080, … V for 150 Ω (the measured 1.5 V and «approximately
2.5 V»; the 2.7 V overshoot of the second interval is in the paper's theory and not resolved in its measurement), 0.5769,
1.4645, 1.9424, 2.1998, 2.3383 … V for 30 Ω. Abbott's two claims: 0.5000 then 1.0000 for R = 2Z₀; 0.0909, 0.2562,
0.3914, … for R = 0.2Z₀, 95 % after 15 round trips (the slides' «~20 years»). Olsen's 400 Ω: the engine's FDTD gives the
source's current at t = 0.5 m/c, before the top wire can respond, as 0.981 V/η₀, an impedance of 384 Ω for the grid's
wire (a = 9.9 mm), rising to 522 Ω at 0.9 m/c as the antenna's current spreads (§5.4). [error in earlier] (review
EX3-lines L5) Olsen's 400 Ω is not the source's V/I: it is the common mode's (V/2)/(I₁ + I₂) of an equivalent wire of
radius √(aD); computed in §11 «After the review EX3-lines».

### 5.2 What a real lamp and real copper change (*computed*, the TEM theory with the exact wire impedance)

The video's geometry with copper wires of 1 mm radius (the gauge is not given; 0.5 and 5 mm give Z₀ = 911.5 and
635.4 Ω), D = 1 m, each side's line 1.5·10⁸ m, a 12 V source and a 12 V 5 W lamp:

| quantity | lossless wires | copper wires |
|---|---|---|
| Z₀ | 828.4 Ω | 828.4 Ω (the external field; the wire's internal impedance adds loss) |
| the first current (after the field has crossed the gap and the line has formed, ~10 ns) | 7.235 mA with the cold filament (1.85 Ω), 7.119 mA if it were hot (28.8 Ω) | 7.228 mA at 10 ns (skin effect: 0.1 % below) |
| the lamp's power then | 0.097 mW (cold), 0.002 % of its 5 W | 0.097 mW |
| later | a staircase every 1 s (the round trip); with the cold filament's 1.85 Ω the time constant 2Z₀τ₁/R = 448 s; 90 % of 12 V after 1032 s (if the filament stayed cold; it heats as the current grows) | **the current falls**: 5.92 mA at 0.1 ms, 0.653 mA at 10 ms, 0.205 mA at 0.1 s, 0.068 mA at 0.9 s, 0.021 mA at 10 s, 3.647 µA from ~10³ s on (the DC limit) |
| why | the shorted far ends return the wave with the opposite sign; the lines charge stepwise | the loop's DC resistance is 3.291·10⁶ Ω (four wires of 1.5·10⁸ m at 5.488 mΩ/m); the wave is attenuated by e^(−993) before it reaches the far end, so it never returns; the line behaves as an RC line, i = (V/2)√(C′/(πR′t)) from about 1 ms on (0.205036 against 0.205171 mA at 0.1 s), until its diffusion time R′C′l² = 993 s |

So with real wires the owner's picture holds in a sharper form: the lamp's current starts after the field crosses the
gap, is **largest at the start**, and decays towards a DC current 2000 times smaller, which flows «very long» (the
line's diffusion over 10³ s) round a loop whose resistance no lamp can match: copper wires of 0.34 m radius would be
needed for the loop's resistance to equal the hot lamp's 28.8 Ω (*computed*). With such a current the lamp never
glows: its filament receives 0.1 mW at most, and 3.7·10⁻⁷ J in all from 0 to 10⁴ s, which would warm it by 3.1 mK
even with no heat lost (*computed*: the Talbot current integrated, m = 912 µg, c_p(300 K) = 131.3 J/(kg K)). The video's answer, that the lamp lights after 1 m/c, is true for
its current and false for its light. These are hypotheses until the world's runs reproduce them on the engine's own
modules (`AGENTS.md` rule 11), and they are what the research world sets out to compute.

### 5.3 The question

`question` (EN/RU): «In the light-second circuit with real wires and a real lamp, when does the lamp get energy, how
much, and through where — and how long does the field-coupled («antenna») current, which flows in the wires besides
the transmission-line current, keep the lamp below the transmission-line prediction?» The last part is the open one:
§5.4 shows that in the first 50 ns the common-mode current is half of the line current and decays slowly; how it
decays over microseconds to seconds on lossy wires a light-second long is computed nowhere that we found.

`prior_art`: the video and its follow-up, the «bigcircuit» slides (Olsen, Abbott), Lenz 2025, Landt & Miller 1976
(cited by Olsen, not read: IEEE), Galili & Goihbarg 2005 and Müller 2012 (the surface charges and the energy flow in
DC circuits; linked from the video; Galili's PDF is open and is read in step R14 before its claims are used).
`status: "hypothesis"`.

### 5.4 The first 50 ns by the engine's Maxwell solver, as it is today (*computed*, `ex3e_gap_fdtd_dx005.txt`)

`core.em.fdtd` (3-D Yee, CPML of 16 cells), dx = 5 cm, two one-cell PEC wires 1 m apart running from the centre into the
absorbing layers on both sides (lines matched, «infinitely long» for this time), an ideal 1 V step (raised-cosine rise
of 0.5 m/c) in the bottom wire, the lamp a resistive cell of the top wire; 1.98·10⁶ cells, 640 steps, 70 s of one CPU
core per run. The grid's wire has a = 9.9 mm (Z₀ = 553.1 Ω measured on the line alone, the same to six digits with the
absorbing layers twice as far: run B, margin 3 m). Units: V = 1 V, currents in V/η₀ (η₀ = 376.73 Ω); t in m/c (1 m/c =
3.336 ns).

| t, m/c | t, ns | lamp voltage, R = 28.8 Ω | TEM plateau 0.02537 | lamp voltage, R = 2Z₀ = 1106 Ω | TEM plateau 0.5 | source current | top wire at 1 m | bottom wire at 1 m |
|---|---|---|---|---|---|---|---|---|
| 0.5 | 1.67 | 0 | | 0 | | 0.981 | 0 | 0 |
| 1.0 | 3.34 | 0.00005 | | 0.00028 | | 0.696 | 0 | 0.008 |
| 1.5 | 5.00 | 0.00446 | | 0.03967 | | 0.628 | −0.002 | 0.728 |
| 2.0 | 6.67 | 0.00684 | | 0.07797 | | 0.589 | −0.077 | 0.615 |
| 4.0 | 13.3 | 0.01007 | 40 % | 0.14224 | 28 % | 0.542 | −0.131 | 0.544 |
| 8.0 | 26.7 | 0.01236 | 49 % | 0.18942 | 38 % | 0.511 | −0.162 | 0.511 |
| 15.0 | 50.0 | 0.01390 | 55 % | 0.22190 | 44 % | 0.490 | −0.182 | 0.490 |

(the source, top and bottom wire currents for R = 28.8 Ω). Read:
- **The lamp's voltage starts at t = 0.975 m/c** (above 10⁻³ of its plateau), the gap's light time 1 m/c less half
  the ramp: the energy crosses the gap; nothing has gone along the wires (they are 4 m long here and absorbing).
- **The differential (line) current reaches the TEM value within a few metres' time**: (I_bottom − I_top)/2 at 1 m is
  0.3374, 0.3363, 0.3360 at t = 4, 8, 15 against η₀/(2Z₀ + R) = 0.3319 (1.2 % at 50 ns).
- **The common (antenna) current persists**: (I_bottom + I_top)/2 = 0.207, 0.175, 0.154 at t = 4, 8, 15, half of
  the line current, decaying slowly; it subtracts in the lamp's wire. So **at 50 ns the lamp has 55 % of the TEM
  voltage** (R = 28.8 Ω) **and 44 %** (R = 2Z₀): Abbott's «half of the applied voltage» is approached, not reached,
  in the open geometry; Olsen's picture of two modes is quantitatively right.
- The lamp's voltage from E (0.01390) and from its current by Ampère's loop times R (5.236/376.73 = 0.01390) agree to
  four digits [useful] (a consistency check of the probes, not of the physics).
- **The absorbing layers do not load the result**: with them twice as far from the wires (margin 3 m, 5.0·10⁶ cells,
  `ex3e_gap_fdtd_dx005_m3.txt`) the lamp's voltage at 50 ns is 0.01390 and 0.22191 (against 0.01390 and 0.22190) and
  every wire current agrees to four or five digits [useful]; only the flux planes, which are larger there, differ.

- **A finer grid** (dx = 2.5 cm, 1.03·10⁷ cells, 595 s; `ex3e_gap_fdtd_dx0025.txt`): the one-cell wire's radius is
  again 0.199 dx (now 4.96 mm, Z₀ = 636.2 Ω), so the grid changes the wire, not only the error; with that Z₀ the same
  picture holds: the lamp's voltage starts at 1.025 m/c, the differential current at 50 ns is 0.2927 against the TEM
  value 0.2895 (+1.1 %), the common current 0.144, the lamp at 51 % of the TEM value 0.02213 (55 % on the coarser grid
  with its thicker wire); the source sees 466 Ω at 0.5 m/c (384 Ω with the 9.9 mm wire: a thinner antenna has the
  higher impedance, as it should). [useful] So the fractions depend on the wire's radius, which is why the thin-wire
  model of §2.5 (the radius a parameter, not the grid's) comes before the world.

**Not yet computed** (step R14 does): the copper wire's real radius (thin-wire model) and loss; the time beyond 50 ns
(the absorbing layers end the wires at 4 m, so the antenna mode's decay there is that of wires 4 m long into a matched
end, not of a light-second).

### 5.5 What the world computes

Three stages, each with its own engine and an overlap where both hold (the hand-over's difference is a check shown in
the drawer):

1. **Near field, 0 to ~100 ns**: `core.em.fdtd` with the thin-wire model (copper's radius and surface impedance) and
   the lumped lamp (nonlinear, thermal) and source (a battery's EMF and internal resistance, or a laboratory supply),
   in a box of about 8 × 6 × 7 m: the fields, the surface charge on the wires, the Poynting flux (into the lamp from the
   gap, along the line), every current.
2. **The line, 10 ns to 10⁴ s**: `theories.approx.tline` with copper's exact internal impedance, the two sides as
   lossy shorted lines (or matched, or open), the lamp's thermal model, the source; the common mode's further decay is
   the open part (§5.3), carried as an uncertainty band from the FDTD stage's last value (stated) until a solver for it
   exists (§8 item 5).
3. **The lamp**: its temperature, resistance and light from `circuit_devices` throughout.

**Presets**: «Lenz's bench» (2 × 10 m of RG-58-like coax, Z = 50 Ω, 2.5 V, 150 Ω and 30 Ω loads: the reproduction,
TL only), «Veritasium, lossless wires» (the textbook staircase), «Veritasium, copper wires» (§5.2), «A matched lamp»
(Abbott's R = 2Z₀), «A 1 km bench» (a scaled experiment a laboratory can build, with an oscilloscope's real probes).
Parameters: gap, wire radius and material, line length, termination, the lamp (rated V, P) or a resistor, the source.
**What it shows**: a side view of the gap with |S| and the field's lines in the plane of the wires (FDTD stage), the
two wires' currents along x, and plots on a logarithmic time axis (ns to hours) of the lamp's voltage, current, power,
temperature and light against the TEM and lumped predictions. It is a research world: full player, no screens.

### 5.6 Novelty and value

What is new against the prior art found: (1) the first time course with **real copper wires** — the current decaying
from the field-coupled start towards a 2000 times smaller DC current, never reaching the lossless staircase (*computed*);
(2) **a real filament** — no visible light at any time for these wires (*computed*: at most 3 mK of warming); (3) the **antenna mode quantified**
by Maxwell's equations on the actual geometry — half the line current at 50 ns (*computed*), Olsen's qualitative
remark made a number — with its long-time decay posed as the open question; (4) one world in which the same lamp is
computed by Maxwell, by the line theory and by Kirchhoff, so that each approximation's domain is shown. Value: the
popular claim is made precise for real hardware, and a laboratory-scale version (the 1 km preset) can be measured
and compared, which is the research audience's next step.

---

## 6. The view

- **A schematic drawn by the world** (2-D canvas, the player's theme colours): the elements as standard symbols
  (IEC 60617 style, our own drawing), the wires as lines whose width encodes the branch current on the screen's one
  fixed scale, an arrow and a value on each branch, the voltage of each node on request (an overlay), the meters drawn
  where the slot puts them (so a wrong placement is visible as a wrong drawing), the lamp's glass coloured by its
  computed visible output and colour temperature, and an «inside the wire» window (micrometre scale bar, the elapsed
  time) for the electrons. Shared by the four circuit worlds as one framework file (`player/js/schematic.js`, step
  F-S), each world's `web/view.js` declaring its layout.
- **An oscilloscope panel** (s32, u45): two to four channels, time/div and V/div as the world's own scales (no
  autoscale jumps), cursors for Lab work's readings (an instrument `readout` reading a measurable at the cursor; the
  oscilloscope's display is a drawing of the computed probe voltages, its own input impedance in the circuit).
- **Plots**: I(t), T(t), the light, on linear time in the school worlds and on a logarithmic time axis in r14.
- **r14 in 3-D** (the owner's 3-D environment, 2026-10-27: the full 3-D with slices): the wires, the lamp and the source
  in `scene3d.js`; a slice plane through the gap showing |S| and the field (the FDTD stage), up to three slices with
  their windows (`slices.js`), as `u38_wave_3d` does.
- **Phone (390 px)**: the schematic scales to the width (the slots' select buttons below it, three to a row), the
  oscilloscope below the schematic and above the controls, the sticky view and dock of `RULES.md` §10; the «inside
  the wire» window folds into the drawer at 390 px if it does not fit (checked by the world's browser test).

## 7. Atlases and budgets (`RULES.md` §10: 6 MB per atlas, 12 MB per world as targets)

*Estimates* from the frame contents (a circuit frame: ~30 values, float32 or u16-quantised; S03's points of 4–13 kB
gzip with comparable frame counts; u35's measured 5.8 kB points with a pool); each world step measures and records them.

| world | screen | points | per point | total |
|---|---|---|---|---|
| s26 | Explore «The circuit» (150 frames) | 40 | ~10 kB | 0.4 MB |
| s26 | Lab parts 1–3 (100 frames) | 144 + 8 + 5 | ~6 kB | 0.95 MB |
| s26 | Watch `warmup`, `drift` | — | — | 0.1 MB |
| s26 | Watch `field` (FDTD slices 160 × 100 u8 per frame, 270 frames) | — | — | ~1.5 MB |
| **s26** | | | | **~3.0 MB** |
| s32 | Explore «Filter» (200 frames, the scope's new samples per frame) | 90 | ~15 kB | 1.4 MB |
| s32 | Lab parts 1–2 | 24 | ~15 kB | 0.4 MB |
| s32 | Watch `story` | — | — | 0.3 MB |
| **s32** | | | | **~2.1 MB** |
| u45 | «Transformer» | 72 | ~15 kB | 1.1 MB |
| u45 | «Inverter» (one 50 Hz period at 20 samples per switching period, 4 channels, u16) | 72 | ~40 kB | 2.9 MB |
| u45 | «Soft switching» (four zoomed transitions + one period) | 180 | ~20 kB | 3.6 MB |
| u45 | Lab on these atlases (F9) + Watch | — | — | 0.8 MB |
| **u45** | | | | **~8.4 MB** |
| u46 | Explore «Drift and diffusion» (histogram, a subsample) | 216 | ~2 kB | 0.45 MB |
| u46 | Lab part 2 (Hall) | 30 | ~2 kB | 0.06 MB |
| **u46** | | | | **~0.6 MB** |
| r14 | recordings only (research): the FDTD stage's slices (~2.5 MB) and the line stage (~0.1 MB), three presets | — | — | **~3–5 MB** |

The site grows by about 18 MB (of its 600 MB target). **CPU** (*estimate*): every circuit atlas but u45's in
minutes; u45's «Inverter» ~1 h (72 points × ~2.4·10⁵ steps × 3 Newton iterations at ~50 µs each), «Soft switching»
~0.5 h; the FDTD runs measured here at 70 s per 50 ns for 2·10⁶ cells on one core (s26 `field`: a desk-sized box at
dx = 1 cm, ~4 min; r14: ~2.5 min per preset at dx = 5 cm with the thin-wire model). GPU 0 may speed the FDTD (the
engine's kernel exists); not needed.

## 8. For the owner (truly open; my recommendation first)

1. **A free circuit bench.** EX3 builds fixed benches with slots (§1.4); a schematic editor that computes any circuit
   live is the laboratory p06's (server only). *Recommendation*: keep it for p06, as its own batch right after EX3; EX3's
   netlist format and engine are what it needs, so p06 is mostly the editor.
2. **U12 now or later.** Transients, phasors, filters and the transmission line (plan U12) reuse the engine at no new
   physics cost; the owner's list did not name them. *Recommendation*: later (EX3 has five worlds already).
3. **The school lamp's filament.** No data sheet of the school lamp МН 3,5-0,26 gives its filament's size or cold
   resistance; the bench derives them from its rating and an operating temperature of 2500 K (an assumption: 2700 K
   changes the cold resistance by 9 % and the warm-up from 41 to 31 ms, *computed*). *Recommendation*: let step E-D look
   for a miniature lamp with published filament data or a measured cold resistance and use that lamp at school (the
   bench's lamp is then a real part); keep МН 3,5-0,26 with the stated assumption only if none is found.
4. **u45's transformer core.** AN201709's transformer is measured (L_m, L_lk, n, DCR, losses) but its core material
   and size are not published, so its saturation cannot be computed. *Recommendation*: the «Transformer» screen gets a
   second transformer on a catalogued core (a TDK ETD core in N87, its data sheet read in step E-D) for saturation and
   core loss; the PSFB keeps the measured module.
5. **The antenna mode beyond 100 ns.** The research world computes the first ~100 ns by Maxwell's equations and the
   rest by the line theory; the common-mode current's long decay on light-second lossy wires (§5.3) needs a
   time-domain thin-wire integral-equation solver (a new engine module, *estimate* 4 agent-days). *Recommendation*:
   build R14 with the decay as a stated uncertainty band, and plan the solver as a follow-up if the owner wants the open
   part of the question answered.

**Decided here on the owner's standard** (none is a simplification of what a bench shows):
1. Circuits in `theories.approx`, devices in `theories.models` (§1.3), against the plan's «core.circuits».
2. Real parts from their manufacturers' data (1N4007, IPP60R180P7, IPA60R280CFD7, N87, AN201709's module); every
   value not read is not used (meters, supplies, capacitors, the choke: read in step E-D/E-M first).
3. Meters are instruments with their own resistance, burden and fuse, so wrong connections give real wrong readings.
4. The lamp is a tungsten filament from measured data; it can burn out.
5. TR-BDF2 with error control and breakpoints, not a fixed step.
6. «How the current flows» is shown by its value on every branch, the electrons at their true drift and thermal
   speeds, and the field's arrival in nanoseconds — never as particles at a display speed (§3.1).
7. The current's noise is Johnson–Nyquist's (§2.6), stated where the electrons are shown.
8. The research bench keeps both the real (copper) and the idealised (lossless) wires, the lossless flagged as the
   idealisation it is (zero resistance; superconducting wires of that length are not a laboratory object).
9. The u45 bench is a published converter, so that its measured ZVS thresholds check it; a miss is a finding.

## 9. What stays an idealisation (drawer and STATUS)

| # | where | what | status |
|---|---|---|---|
| 1 | all circuit worlds | lumped elements (no propagation inside the bench except in s26's `field` and r14) | **stated** with the circuit's size × 1/c against its fastest time |
| 2 | lamp | straight uncoiled filament in vacuum, no heat to the leads, ε_h extrapolated below 2300 K, grey visible emissivity at the 650 nm value; the school lamp's T_op assumed (§8 item 3); burn-out at the melting point (real lamps fail sooner at hot spots) | **stated** |
| 3 | diode | SPICE level 1 with the vendor's parameters (their own fit; the data sheet's maxima are limits, not typical values) | **stated** |
| 4 | MOSFET | switch-level; Coss(v) from three printed numbers; no package or PCB strays | **stated**; strays **record** |
| 5 | transformer | single-valued B–H; iGSE through four printed P_V points (the 500 kHz point 15 % off a single Steinmetz law, *estimate*); the module's core unknown | **stated**; §8 item 4 |
| 6 | switch | no contact bounce | **stated** (no published bounce data for a school switch were found) |
| 7 | electrons | spherical Fermi surface, isotropic τ, one electron per atom (copper), tagged electrons as a classical thought experiment (indistinguishable in reality) | **stated** |
| 8 | r14 | FDTD wire radius the grid's until the thin-wire model (§2.5); the antenna mode's decay beyond the FDTD stage as a band (§8 item 5) | **stated**; **record** |
| 9 | r14 | the source an ideal step through its stated internal resistance; the switch's own transition time (Lenz's ~10 ns) as a parameter | **stated** |

## 10. Implementation plan

Every agent works in Docker (`--memory` ≤ 8g, `LFPHYS_NO_GPU=1`, containers `lf-ex3-<step>-*`), on its own private
port (never 8479, never the container `lf-viz`), stops containers by name (never `pkill -f` or `pgrep -f`), puts no
e-mail address or personal identifier in any external request, reads every value it uses in its source (quoted,
grepped), and keeps its notes outside the repository. Shared files (`lfphys/locales/*.json`, `lfphys/README.md`'s
catalogue rows, `lfphys/codes.py`) are load-merge-sorted-written right before writing, as in EX2.

| step | owns (only these files) | after | done when | agent-days |
|---|---|---|---|---|
| **E-C** circuits | `lfphys/lfphys/theories/approx/circuits.py` (+ `circuits_elements.py`), `lfphys/tests/test_circuits.py`, `test_circuits_ac.py` | now | §2.9's circuit tests pass; Tellegen in every test | 3 |
| **E-D** devices and data | `lfphys/lfphys/theories/models/circuit_devices.py`, `lfphys/lfphys/core/data.py` (the four entries), `lfphys/tests/test_circuit_devices.py`, `test_data_electric.py`; reads the remaining sheets (capacitors, the choke of AN201709 Figure 22, the synchronous rectifiers, an ETD core, CIE V(λ), copper's measured Hall coefficient, a lamp with filament data) | now | every `DEVICES` value quoted and read back; the lamp's and the diode's checks of §2.2 | 3 |
| **E-M** meters and sources | `lfphys/lfphys/theories/models/instruments_electric.py`, `lfphys/tests/test_instruments_electric.py`; reads a real multimeter's, oscilloscope's, supply's and school AC set's manuals | now | each instrument's values quoted; the loading of each placement against its closed form | 1.5 |
| **E-E** free electrons | `lfphys/lfphys/theories/models/free_electrons.py`, `lfphys/tests/test_free_electrons.py` | now | §2.9's free-electron tests | 1 |
| **E-T** lines | `lfphys/lfphys/theories/approx/tline.py`, `lfphys/tests/test_tline.py` | E-C | Lenz's recursion, Talbot/de Hoog and the RC closed form (§2.9) | 2 |
| **E-F** FDTD lumped and thin wires | `lfphys/lfphys/core/em/fdtd_lumped.py` (new), `fdtd_monitors.py` (the current and voltage monitors), the hooks in `fdtd.py`, `lfphys/tests/test_fdtd_lumped.py` | now (reads Umashankar et al. 1987 and Piket-May et al. 1994 or open equivalents first) | two-wire Z₀ within 1 % with the given radius; the lumped resistor; §5.4's table reproduced at dx 5 and 2.5 cm | 3 |
| **F-S** framework | `visualizations/player/js/schematic.js`, `scope.js` (new), their Node tests, `visualizations/RULES.md` §10 (a short paragraph: the schematic and the scope) | now | the toy world draws a schematic and a scope in EN/RU at 1280 and 390 px | 2 |
| **W26** | `visualizations/s26_lamp_circuit/**` | E-C, E-D, E-M, F-S (the `field` recording after E-F) | every way of §3.2 asserted on the built atlas; budgets measured | 3 |
| **W32** | `visualizations/s32_ac_filter/**` | E-C, E-D, E-M, F-S | §3.3's ways asserted | 2.5 |
| **W46** | `visualizations/u46_electrons_in_wire/**` | E-E, F-S | §4.2's ways asserted on seeds 1–4 | 2 |
| **W45** | `visualizations/u45_power_electronics/**` | E-C, E-D, E-M, F-S | the ZVS thresholds computed against AN201709's (a miss recorded, not tuned); §4.1's ways asserted | 4 |
| **R14** | `visualizations/r14_long_circuit/**` | E-T, E-F, E-D | §5.1's reproductions in its tests; §5.2's table recomputed by the engine | 3 |
| **I** integration | `visualizations/planned.json` (S26, S32 built; U45, U46, R14 entries; `related`), `STATUS.md` (a new V-item for EX3's open items), `lfphys/PLAN.md`, `lfphys/LAYERS.md` §3, the READMEs (EN, RU) and catalogues, `docs/images/`, this design's notes after the implementation | the worlds | full suites green; the site built and checked locally; browser checks EN/RU | 1.5 |
| reviews (one per new part, 2026-11-28) | **R-E1** circuits, devices, meters (after E-C, E-D, E-M); **R-E2** lines and FDTD (after E-T, E-F); **R-S** the two school worlds; **R-U** the two university worlds; **R-R** the research world — each by an agent who wrote none of it | as listed | each a `reviews/2026-xx-xx_EX3_*` folder | 5 × 1 |
| processing | per finding, `RESPONSE_*.md`, by agents other than the reviewer | each review | every finding fixed or rejected with its evidence | 4 |
| **total** | | | | **≈ 40** |

**Order, with a usable first part early**: (1) E-C, E-D, E-M, E-E, F-S in parallel (disjoint files) → (2) W26
(without `field`) and W46 → review R-E1 and the first half of R-S → **the first deliverable: the school lamp bench and
the electrons bench** (about 12 agent-days in); (3) E-T, E-F in parallel with W32 → R14 and W26's `field` → R-E2,
R-S, R-R; (4) W45 → R-U; (5) I. The report to the owner after each delivered part (in Russian, with the status per item
and the links on the local server); the site deployed only on the owner's go.


## 11. Notes after the implementation (2026-12-05)

Written after the steps E-C, E-C2, E-D, E-D2, E-M, E-E, E-T, E-F, E-W, F-S, W26, W32, W45, W46 and R14
(2026-11-29 … 2026-12-05); the text above is kept as it was, except where a number is marked here. Every open item is in
`STATUS.md` V55, the remainder in `lfphys/PLAN.md` §4 («after EX3»).

**The owner's answers and §8.** On 2026-12-04 the owner answered «1. решатель делай» (`AGENTS.md` §1): §8 item 5's
solver was built (step E-W, `theories.approx.thin_wires`), and r14 computes the antenna mode's long decay instead of
§5.5's uncertainty band. The other items were decided by the integrator on the owner's standard and are the owner's to
override: (1) fixed benches with slots; the free circuit editor stays the laboratory p06's, as its own batch after EX3;
(2) U12 later; (3) step E-D found **no miniature lamp with published filament data or a measured cold resistance**
(the GE and other catalogues give definitions only), so the school bench keeps МН 3,5-0,26 at an assumed 2500 K, stated
(S32's lamp 12 V 5 W at an assumed 2700 K); (4) the second transformer on ETD 39 in N87 was built in u45's
«Transformer».

**What was built against §10.**

| step | built | deviation, with its reason |
|---|---|---|
| E-C | `theories.approx.circuits` and `circuits_elements` (split at 1500 lines): MNA in charge–flux form, DC by Newton with SPICE2's junction limiting, gmin and source stepping, TR-BDF2 with its filtered estimate (Hosea & Shampine), breakpoints and re-initialisation by an SVD split of dq/dx, AC, the periodic steady state by shooting on the frozen grid, Tellegen and the energy ledger in every test; 31 tests | `Wire` takes ρ and α (copper's data were E-D's, landing in parallel); a Newton round-off acceptance (\|R\| ≤ 10⁻¹²·Σ\|J\|\|x\| + \|rhs\|) |
| E-C2 (added) | the sliver step fixed (a target within 10⁻¹³·\|t\| is reached by moving t; F-S found a step of 2.66·10⁻¹⁵ s with Tellegen's residual 0.95 at that sample) [error in earlier]; `error_norm="states"` (the algebraic currents out of the error test: the rectifier through `as_element` 5139 → 559 steps); a factored solver with Woodbury updates and a restart cache from 150 unknowns (the light-second loop 6.1 → 1.2 ms a step); small circuits bit-identical | — |
| E-D | `theories.models.circuit_devices` and `core.data`'s copper, tungsten and N87; the data sheets' vector diagrams digitised exactly (the Infineon and TDK curves are vector paths); 64 tests | below («numbers») |
| E-D2 (added) | the MOSFETs' Miller charge (the channel's knee fitted to Diagram 5's output characteristics: Q_gd 7.39 nC for the P7, printed 8, and 4.89 for the CFD7, printed 5; 30–55 % low before); the school transformer's damping (a winding capacitance of 550 pF as its class's typical value, Hagerman 1994, and R_fe from the no-load loss: 126 kHz at Q 30, was Q 1.4·10⁴); copper's measured Hall coefficient (`core.data.COPPER_HALL_PHYWE`, found by W46); one copper source (`free_electrons` reads `COPPER_IACS`); V(λ) from NBS Monograph 104 (US government, public domain) in place of the CIE table under CC BY-SA 4.0 (copyleft, `AGENTS.md` §3 rule 8); the rectifier's stall through `as_element` fixed (`Diode.limit` returned v_k + (v_j − v_k), one rounding unit off, so the solver never accepted a Newton step; now the SPICE companion at the limited iterate, a test against Radau) | — |
| E-M | `theories.models.instruments_electric` (Fluke 87V and 83V, the DMM-B fuses' digitised curves, TDS2002B with P2220, E3610A, Block VC 10/1/9, AFG1022); 80 tests | the meter fuse clears by a damage integral over its time–current curve, not a constant I²t (0.053 A²s at 10 ms, 2.4 at 1 s); the battery and the clamp ammeter not built (no sourced values) |
| E-E | `theories.models.free_electrons`; 20 tests | every number of `ex3e_devices.txt` (A) reproduced to its printed digits |
| E-T | `theories.approx.tline`; 26 tests | lossy lines need a fit delay > 0 (without it the fitted closed loop was unstable, +1.8·10⁻⁵ s⁻¹); `tline.reflections` refuses a Talbot step response whose reflections are not damped |
| E-F | `core.em.fdtd_lumped`, the hooks in `fdtd.py`, `CurrentLoop`, `VoltagePath`; 19 tests | the radius by modified ε and μ (Railton et al.) with the equivalent radius of a one-cell wire from the lattice Green's function, 0.198506 dx (Cserti), not Railton's local 0.2079 dx (+0.6 … +1.3 % in Z₀); Taniguchi et al.'s axial nodes for stability; Z₀ within 0.05 % at 10 cells per spacing |
| E-W (added) | `theories.approx.thin_wires` (the owner's «решатель делай»); 21 tests | the time-domain integral equation of §8 item 5 was not marched in time: the Laplace domain with an exact inversion (infinite wires exactly; the finite loop by the method of moments) has no late-time instability; Talbot is impossible there (the gap's factor grows off the real axis), so de Hoog with Euler as the second method |
| F-S | `schematic.js`, `scope.js`, the toy `s96_circuit_toy` | the electrons' window folds below 640 px in the toy |
| W26 | `s26_lamp_circuit` | below |
| W32 | `s32_ac_filter` | below |
| W45 | `u45_power_electronics` | below |
| W46 | `u46_electrons_in_wire` | below |
| R14 | `r14_long_circuit` | below |

**Deviations of the worlds, each with its reason.**

- **s26** (§3.2): Watch `warmup` and `drift`; **the `field` recording is not built** (a 3-D FDTD run of the desk layout
  with its own view of the slices; S26 states «lumped elements»). Lab part 1 has **576 points** (U 24 × element
  {lamp, resistor} × ammeter {in series, across} × input {mA, A} × voltmeter 3; §3.2: 144), the meter's input being a
  way of the bench; **24 are refused**: the mA input across the element at 1.25–2.5 V reads «OL» to the end (0.8–1.2 A,
  beyond the 600.0 mA display, too little for the 0.44 A fuse to clear in 6 s), and a readout has no «OL» reading
  (`STATUS.md` V55). Part 1 is read at 6 s (the filament's thermal time at 0.25 V is 0.55 s), part 2 has 6 points, part
  3 5. The switch and the ohmmeter's lead are ideal contacts (a 1 µΩ contact left Kirchhoff's law at its node to the
  rounding of a double, which made Tellegen's residual 10⁻⁴ with a voltmeter in series: found and removed).
- **s32** (§3.3): three Watch recordings (`lamp_ac`, `half_wave`, `smoothed`) for the `story`; Explore «Filter» 90
  points (54 distinct circuits) as designed; **Lab part 2 has 72 points** (§3.3: 12): the generator's load setting, the
  scope's coupling and a probe left at the wrong setting are slots, each a way; part 1 24 points (C 6 × meter 2 × CH2's
  coupling 2). The scope shows the instrument's trace (probe, coupling, bandwidth), so the world declares its scope in
  `header.scope` and draws the probes as parts. The film capacitor's ESR from tan δ is left out (`STATUS.md` V55). The
  DC benches start from the world's own nodal solution, because `Circuit.dc()` returned node voltages near 10¹² V for
  the floating laboratory supply with a bridge (`STATUS.md` V55).
- **u45** (§4.1): «Transformer» 72 points as transformer {module, ETD 39} × f 4 × source 3 × secondary 3 (the «test» is
  the secondary's state; the second axis is the core), **20 refused** (every square below 100 kHz: the module by its
  volt-seconds, the ETD 39 by its computed saturation, which the solver does not pass in reasonable time; the ETD 39's
  shorted secondary on the square, its leakage not given; the module's open secondary on the square, the probe's
  ringing); no `saturation` event is run. **«Inverter» 8 points** (modulation × dead time {0, 0.1, 0.3, 1 µs} at m_a 0.9
  and 10 kHz; §4.1: 72, which at ~10 min of CPU a point would take about 12 h); no `shoot_through` event (there is none
  at the switch level, below; the device level shoots through: «After the review EX3-circuits» [error in earlier]). **«Soft switching» 21 points** (load {10, 24, 40, 58, 75, 89, 100 %} × bridge {CFD7 + 21 µH, P7 + 21 µH, CFD7
  without L_r}, the dead time {50 … 400 ns} as the axis; §4.1: 180), **one refused** (the CFD7 without L_r at full
  load: «the time step fell below 5.55·10⁻²¹ s», the engine's; computed since step I-E, every check ✓, η 96.11 %:
  `STATUS.md` V55 (z); «Soft switching» 21 of 21 and «Inverter» 8 of 8 on the final code, «Inverter» starting from the DC
  state of the first later microsecond, since the engine now refuses the DC start of unipolar modulation; every way
  unchanged). Lab part 1 on its own atlas (4
  points), parts 2 and 3 on «Soft switching» and «Inverter»; P7's hard recovery is the engine's body diode, not a
  separate way. The bench avoids every jump of a gate drive (continuous ramps whose corners are `t_points`), the
  pulse transformer's −12 V is left out, the bus is behind 0.01 Ω and the switch-level inverter's body diodes have no
  recovery: each a workaround of a solver fault (`STATUS.md` V55, E1–E7). The output capacitors' ESR is a substitute
  part's (Nichicon UPW 2200 µF 35 V; AN201709 does not name its part). The frequency is four buttons (390 px).
- **u46** (§4.2): Explore is an **axis screen over time** (31 moments, 1 µs … 1 h) on 54 points (current × cross-section
  × tagged electrons; §4.2: 216 with time a control of four values): every point holds 31 moments of one consistent set
  of paths. Lab part 2 is an axis over the field (13 fields, 0–0.3 T) × current 5 × the coefficient {copper's measured;
  the free-electron, as modified physics} = 10 points (§4.2: 30). A Watch «story» (10⁸ electrons, 1 µs … 20 min) was
  added. Copper's Hall coefficient is PHYWE's measured value (LEP 5.3.03: −(0.554 ± 0.004)·10⁻¹⁰ m³/C; the same page's
  second value, −0.576, does not follow from its own printed slope [error in the source], not used).
- **r14** (§5.5): **screens**, though §5.5 said «full player, no screens»: Watch `field` (the FDTD's first 53 ns),
  Explore «Light-second circuit» and «Gap and wire» (axis screens over the time, 105 times from 1 ns to 10⁴ s on a
  log₁₀ axis) and «Lenz's cables»; no Lab work; the full player stays. Three stages as §5.5, with the thin wires (E-W)
  in place of the band: the grid (FDTD with 1 mm thin wires and the cold lamp) to 53 ns, the infinite thin wires to
  ~1 s, the finite loop by the method of moments to 10⁴ s, the line theory where the two agree. The presets «A matched
  lamp» and a 1 km bench of §5.5 are loads and geometries of the Explore screens (Abbott's 2Z₀ and 0.2Z₀; the gaps 0.5,
  1, 2 m and radii 0.5, 1, 5 mm), not a 1 km preset. The lossless loop with the real filament (the line theory in the
  circuit solver) is driven by an ideal step: with the 1.67 ns rise the solver fired the filament's `burnt` event at
  1.551 s while the accepted states never exceeded 1351 K (an engine fault in `tline`'s restarts at a line's corner,
  fixed at step I-E: `STATUS.md` V55 (af)); the lossless stage of the earlier builds was off by up to 19.5 K and 3.5 % of
  the current [error in earlier], the fixed one within 0.7 K of an independent method-of-characteristics solution.
  Since step I-F the world runs at reltol 10⁻⁸ with the 1.67 ns rise in the line and lumped circuits too: the lossless
  filament at 31.6 s is at 2293.26 K and 13.35 lm, not 2301 K and 13.9 lm [error in earlier], 2699 K at 133 s, the steady
  2700 K, 0.41667 A and 69.39 lm unchanged; the line theory's current at 1 ns 4.726 mA (7.235 mA with an ideal step;
  from 2 ns on unchanged); the hand-over at the engine's 2L/c (step I-E), checked at 0.5 and 1 × 2L/c to 5.4·10⁻⁶ (1 mm)
  and 1.39·10⁻⁵ (5 mm); the method of moments with 16 elements per diffusion length (the late-time difference
  2.9·10⁻⁵ for 1 mm, 5.4·10⁻⁴ for 5 mm: at the inversion's rounding floor, not a mesh's convergence; review EX3-lines
  E4, below).

**The numbers against §2–§5** (each asserted in the engine's or the world's tests).

| design | design's value | computed | status |
|---|---|---|---|
| §2.2 the filament's R(T): ρ_WM·k₀ | R_cold 0.949 Ω, ratio 14.19, inrush 3.69 A | White & Minges's ρ is corrected for thermal expansion: R = ρ_WM(T)/λ(T)·4l₀/(πd₀²) (λ = l/l₀, Tolias): R_cold 0.9609 Ω, ratio 14.01, inrush 3.643 A; the small-signal thermal time 22.6 ms | [error in earlier] 1.25 % at 2500 K |
| §2.2 N87's loss by one Steinmetz law through four printed points | «the 500 kHz point 15 % off» | the single law misses the sheet's own P_V(f) curves by up to ×3.7; local α, β from the curves at each (f, B̂) | [error in earlier] |
| §2.2 MOSFET Q_gd | — | 30–55 % low with the square-law channel; fitted to the output characteristics (E-D2): P7 7.39 nC (8), CFD7 4.89 (5) | [useful] after E-D2 |
| §2.7 the rectifier (ideal 9 V rms, 470 µF ∥ 1 kΩ): mean, ripple | 11.6483 V, 453.28 mV | the periodic steady state by E-C's shooting: the same to every printed digit (also at 100 and 1000 µF) | [useful] for the ideal source. E-D's first report «rectifier reproduced» was an LSODA integration of the diode's closed form, not a run of the solver (which stalled through `as_element`, fixed in E-D2) [error in earlier] |
| §3.3 s32's rectifier on the school supply (the design's ideal 9 V rms source) | 11.65 V, ripple 453 mV (470 µF); 1.96 V (100 µF); the closed form 2.39 V | the Block VC 10/1/9 as a T-network (E 11.016 V rms, R_k 1.55 Ω, L_k 5.64 mH, C_w 550 pF, R_fe): **13.94 V**, ripple **0.526 V** at 470 µF; **2.47 V** at 100 µF, the closed form **3.03 V** (23 % high); the transformer reads 10.87 V rms, its positive crest 14.95 V (1.375 × rms) | [error in earlier] the design took the nameplate's 9 V rms as an ideal source; the real supply's no-load voltage is 10.90 V rms |
| §3.2 way 5, the burden (illustrative 1 Ω shunt) | 0.26 V, 7 % | the 87V's mA input, 1.8 Ω + fuse: 0.434 V, 12.4 % of 3.5 V (3.491 V against the lamp's 3.057 V) | [error in earlier] the illustrative shunt (as §3.2 said, replaced by the manual's) |
| §3.2 way 3, the ammeter 10 ms after closing | «a current well above the steady one» | the display (one pole, 80 % in 100 ms) shows 0.129 A while 0.501 A flows: it cannot show the inrush; Peak MIN MAX holds 2.79 ± 0.10 A | [error in earlier] |
| §3.2 way 7, the hot current from the cold resistance | 3.5 V / 0.949 Ω = 3.69 A | the ohmmeter reads 1.0 ± 0.2 Ω (0.96298 Ω, +0.5 K from its 1 mA); 3.057 V on the lamp / 1.0 Ω = 3.06 A against 0.2412 A (12.7 times) | [neutral] the real meters' values |
| §3.2 way 8, P at 3.5 V; P ∝ U^1.55 | 0.91 W; 1.55 | 0.737 W at the supply's 3.5 V (3.057 V on the lamp, the ammeter's burden); P ∝ U^1.56 between the 3 V and 4 V settings | [neutral] |
| §3.2 way 9, 12 V | burns out after 13.9 ms | 13.85 ms on an ideal source; 15.80 ms on the E3610A (its 2 A limit holds the inrush); 9 V survives at 3517 K | [useful] |
| §5.2 copper loop: the lamp energy over 10⁴ s by the line theory | 3.694·10⁻⁷ J | 3.6831·10⁻⁷ J (Simpson in ln t; the design's trapezoid in t was 0.30 % high); with E-D's lamp 3.735·10⁻⁷ J | [error in earlier] minor |
| §5.2 «attenuation e^(−993)» | 993 Np | R′l/(2Z₀) with the DC R′; the exact Re(γ)l is 937 Np at 1 kHz, 7 750 at 1 MHz, 2.38·10⁵ at 1 GHz: the front is attenuated far more, the slow part passes (the DC 3.647 µA) | [neutral] precision |
| Appendix A, mpmath's Talbot at 1 ms | 2.252261 mA | 2.2522708 mA (de Hoog and a 50-digit Talbot); the 30-digit Talbot is off by 4.3·10⁻⁶ | [error in earlier] minor |
| §5.4 the first 50 ns with the grid's wire (9.9 mm) | 55 % (28.8 Ω), 44 % (2Z₀) of the TEM value; Olsen's ~400 Ω | reproduced to every printed digit at dx 5 cm, and at 2.5 cm (51.3 %); with **real 1 mm copper wires** (E-F's thin wire): **44.6 %** (28.8 Ω) and **34.6 %** (2Z₀) at 50 ns, the source seeing about 650 Ω at 0.5 m/c (not Olsen's quantity: his ~400 Ω is the common mode's (V/2)/(I₁ + I₂), computed below in «After the review EX3-lines»; «Olsen's ~400 Ω was the 9.9 mm wire» [error in earlier]) | [useful]; the design's 55 % is the thick wire's |
| §0 item 6, §5.2 «with real copper wires of 1 mm the lamp's current is largest at the start (7.23 mA)» | 7.23 mA at the start | the thin-wire solution: 1.878 mA at 10 ns, 3.634 mA at 100 ns, the largest 4.844 mA at 13.3 µs; 7.23 mA is the line theory's, which has no antenna mode | [error in earlier] |
| §0 item 6, §5.2 the lamp's energy and warming over 10⁴ s | 3.7·10⁻⁷ J, ≤ 3 mK | **0.2929 µJ**, ≤ 2.461 mK (the line theory alone 3.735·10⁻⁷ J); [error in earlier] 0.2946 µJ, 2.48 mK and 3.75·10⁻⁷ J were the trapezoid in ln t, 0.58 % high (review EX3-lines W6) | [error in earlier] |
| §5.3, §5.5 «the common mode's further decay … an uncertainty band» | a band after ~100 ns | computed: the lamp at 26 % of the line theory at 10 ns, 50 % at 100 ns, 62 % at 1 µs, the largest 0.715 at 56 µs, the least 0.50 at about 2 ms, 0.58–0.61 from 1 s to 30 s, 0.986 at 316 s, within 1 % only from about 420 s; the far ends' current 1.08 µA at 100 s, 3.33 µA at 316 s, the DC 3.647 µA from about 10³ s | [useful]; the long-lived antenna mode on lossy wires is a **hypothesis** (below) |
| §5.4 the grid against the thin wires | — | within 0.16 % from 13 ns on; copper's effect in the first 53 ns −0.34 % | [useful] |
| §4.1 u45: the phase shift at full load (AN201709 «approximately 3.66 µs») | — | 3.697 µs (+1.0 %) for 12.000 V at 67 A; efficiency 98.1 % (AN201709 ≥ 96 %; no gate-drive, controller or fan losses); [error in earlier, review EX3-circuits U1: without the clamp diodes] with them **3.721 µs (+1.7 %)**, **97.0 %** | [useful] |
| §4.1 u45: the lagging leg's ZVS (AN201709 «around 24% of full load») | ~24 % | from 24 % at a 200 ns dead time [error in earlier, review EX3-circuits U1, U2: without the clamps, V_DS ≤ 4 V at the gate's command]; with the clamps and AN201709's criterion **from 40 %** at 200 ns (24 % at 400 ns, or with 10 V left), its turn-off currents carrying the secondary's ringing | [neutral] |
| §4.1 u45: the leading leg's ZVS (AN201709 «around 89% of full load»; the design's energy estimate 58 %) | ~89 % | from **58 %** at 200 ns (75 % at 100 ns; at 300 ns from 89 %) [error in earlier, review EX3-circuits U1, U2]: with the clamp diodes and AN201709's criterion (no Miller plateau: V_DS ≤ 0 where the gate crosses V_GS(th), both transitions) **from 89 %** at 200 ns and at 100 ns; 75 % with 4 V left, 58 % with 10 V | **[useful]**: matches AN201709 on the bench's stated idealisations; not tuned (the «finding» withdrawn) |
| §4.1 u45 «dead time 0: shoot-through» | shoot-through | none: with AN201709's gate network the turn-off τ is 12.7 ns against the turn-on τ 28.8 ns; the largest current through both switches of a leg 0.023 A [error in earlier, review EX3-circuits U4: the switch-level gate's artefact]; at the device level 17.3 A, 133 nC per commutation at 6 A: the design was right | [useful] the design's statement |
| §2.2 u45's output choke (AN201709 Figure 22: «Inductance (full load): 2.05 µH») | 2.05 µH | the core maker's typical DC-bias curve (Magnetics C058930A2, digitised) at 6 × 67 A = 402 A·T: A_L 85.9 nH, **3.09 µH** (the no-load 5.65 µH = 36 × 157 nH agrees) | **[finding, hypothesis]**: the designer's sheet and the core maker's typical curve differ by a third at full load (the core maker's 2022 curve: 3.37 µH; review EX3-circuits U5); not tuned; unrelated to the ZVS thresholds |
| §7 u45's CPU (Inverter ~1 h, Soft switching ~0.5 h) | ~1.5 h | ~2 h (16 points at the switch level), ~3 h (21 points at the device level) before the grids were reduced; the built world 2.4 h | [error in earlier] |
| §4.2 u46: n from 10¹⁰ electrons for 1 s; from 10⁸ for 60 s; 10⁶ for 1 s; one electron | within a few %; σ 155 µm against 4.45 mm; below the noise; ±0.2 m | confirmed on seeds 1–4 (8.37–8.74 ± 0.25; 8.20–8.55 ± 0.31; any n; ±0.2 m of either sign) | [useful] |
| §4.2 u46 part 2: n from the Hall voltage with copper's measured coefficient | «a value to be read with its source» | PHYWE's −0.554·10⁻¹⁰ m³/C: n = 11.27·10²⁸ m⁻³, 1.337 electrons per atom (0.748 of the free-electron coefficient) | [useful] |
| §2.6 u46: copper's free electrons (`ex3e_devices.txt` (A)) | n 8.425·10²⁸, v_d 0.0741 mm/s, v_F 1.570·10⁶ m/s, τ 24.4 fs, ℓ 38.4 nm, D 0.0201 m²/s | identical to every printed digit | [useful] |

**The literature check of r14** (published analyses after 2021; every quotation grepped in the downloaded text; no
e-mail or identifier in any request). Verdict: **partly published**. The real copper's decay and «the lamp never
lights» are published by the line theory alone: P. Pejović, «Transmission Lines and Light Bulbs: A Case Study»
(slides, Zenodo, 15 Feb 2022, doi 10.5281/zenodo.6087979: «actually never! not 0.5 s, not 1 s, not 2 s, not 1 m/c . . .
never!»; the slide's stacked fraction 1m/c, which pdftotext renders «1cm», quoted so before [error in earlier], review
EX3-lines L4), so §5.6's novelty items (1) and (2) are [weakens]; W. Frei's COMSOL blog (5 Jan 2022) models perfectly
conducting wires and on finite conductivity says only «the bulb could turn on at 3.33 ns and then turn off some time
later». **The long-lived common (antenna) mode on lossy wires** (the lamp at 50–72 % of the line theory from about
100 ns to a minute) **was not found** in any text read; not read in full: MacIsaac, Phys. Teach. 60, 80 (2022); Liu &
Chen, Springer LNEE (2024); Lu & Litchfield, IEEE JMMCT (2025) and Microwave 1(1):3 (2025); Fikani, TechRxiv (2025);
the HFSS curves of Veritasium's follow-up video. It stays a **hypothesis** (`AGENTS.md` rule 11; `STATUS.md` V55); the
world's texts claim no novelty and cite Pejović 2022 and the COMSOL blog in its `prior_art`.

**Sizes and cost** (§7 against step I's full rebuild of 2026-12-05; the rebuild of 2026-12-06 after the reviews: s26 3.16 MB, s32 4.73 MB, u45 2.65 MB with «Soft switching» 20 points and 1 refused, about 11 h of CPU (~30 min a point), r14 about 5.9 h of CPU, the rest unchanged): s26 3.11 MB (≈ 3.0, without the 1.5 MB `field`),
s32 4.70 MB (≈ 2.1: Lab part 2's 72 points of 250 frames with every current to ten digits are 3.06 MB), u45 2.63 MB
(≈ 8.4: 8 and 21 points in place of 72 and 180), u46 0.73 MB (≈ 0.6: 31 moments per point and the Watch), r14 0.44 MB
(≈ 3–5 MB: slices as u8 and atlases of 105 times); every atlas and world under its target, nothing accepted. CPU: s26
about half an hour of wall time, s32 about 48 min (the 1N4007's evaluation, ~90 µs a call, three quarters of a rectifier's run), u45 about
2.4 h, u46 about 6 min, r14 about 2.1 h of one core (`visualizations/RULES.md` §10 «Budgets»).

**Reviews.** None yet. §10 plans five: R-E1 (circuits, devices, meters), R-E2 (lines, FDTD and, added, thin wires),
R-S (s26, s32), R-U (u45, u46), R-R (r14), each of what is new only (the diff from 9f60408 to the EX3 commit), by
agents who wrote none of it, with r14's hypothesis among R-R's and R-E2's questions; then the processing by other
agents (`STATUS.md` V55).

**After the review EX3-lines (2026-12-06).** The internal review of the lines part of R-E2 and of R-R
(`reviews/archive/2026-12-06_internal_EX3-lines/`, processed in its `RESPONSE.md`, the checks in its
`response_checks/`) changed these notes as follows; each is in `STATUS.md` V55.

- **The lamp's energy** (W6) [error in earlier]: the history's energy was the trapezoid in ln t of the samples, 0.69 %
  high on a constant at 8 samples per decade; integrated as a power law between the samples, the copper loop's lamp
  receives **0.2929 µJ** over 10⁴ s (not 0.2946), its warming at most **2.461 mK** (not 2.48), the line theory's lamp
  0.3735 µJ (not 0.375; with E-D's lamp the design's Simpson value 3.735·10⁻⁷ J).
- **The thin wires' late time** (E3, E4) [error in earlier]: the method of moments' low-frequency breakdown (the
  loop current in the null space of P/(sε₀)) is removed by a loop–charge split; the late-time differences quoted above
  («2.9·10⁻⁵ for 1 mm», the engine's «2.3·10⁻⁶ with 16») were at the inversion's rounding floor, about 10⁻⁴ at 10³–10⁴ s
  (meshes of 8, 16 and 32 elements per diffusion length scatter within it), not a mesh's convergence; the 5 mm loop's
  5.4·10⁻⁴ (0.5 m apart) is now 1.5·10⁻⁵, and its lamp energy 157.4 µJ (was 158.4 with the old integral). r14 now shows 5.0·10⁻⁶ for 1 mm on the build host (the floor's value differs between computers).
- **The line's corners** (E1) [error in earlier]: `tline`'s time tolerance was 1e-9 τ (0.5 ns on the light-second
  line), which merged the 52 ps pieces of the 1.67 ns rise; it is now 8 units in the last place of the time. r14's
  samples were not affected; the lossless filament is unchanged to its printed digits (2293.26 K at 31.6 s, 2699 K at 133 s, 2700 K; within
  10⁻⁴ K of the old tolerance's to 100 s), at about 2.1 times the lossless stage's CPU.
- **The Poynting picture** (W1): the box round the lamp that §2.5 planned is built, with the grid's own Poynting sum
  (`add_flux(exact=True)`) and its discrete energy (`box_energy`): the energy in through the box's faces equals the
  lamp's plus the box's field energy to the rounding (2.6·10⁻¹⁶), a check of the Watch. The face-centred flux monitor
  measured 11–24 % less than V·I through a line's cross-section (its averages miss the thin wire's sub-cell field) and is
  now refused next to a thin wire [error in earlier]. The map's cells next to a wire stay qualitative (stated).
- **The 3.67 ns** (W2) [error in earlier]: the field reaches the upper wire at (D − 2a)/c = 3.33 ns; with the 1.67 ns
  rise the lamp's current passes a thousandth of the line theory's at 3.67 ns (not «3.34 ns plus 1.67 ns»). The grid's
  current before 3.33 ns (≤ 3.7·10⁻⁵ of the line theory's) is the Yee stencil's precursor; a check bounds it, and the
  thin-wire solution is zero there to its inversion's accuracy (2.7·10⁻⁹).
- **Isolated in vacuum** (W4): the hypothesis's long common current is the charging of each half of the loop (about
  ±V/4) against the rest of space through the wires' resistance, on the time scale L²R′C′_c = 149 s
  (C′_c = 1.21 pF/m per wire). It holds for a circuit isolated in vacuum, with no ground and no other conductor: the
  §5.5/§5.6 «1 km bench» near the ground would charge against the ground, with about five times the capacitance at
  1.5 m (an estimate), and would not test the hypothesis as stated.
- **The literature** (L1–L6): the mechanism's prior art is antenna theory's resistively loaded or finitely conducting
  infinite wire — Latham & Lee, SSN 83 (1969); Marin, SSN 101 (1970); Wu & King, IEEE TAP 13, 369 (1965); Liu &
  Sengupta, IEEE TAP 22, 212 (1974); Richmond, IEEE TAP 27, 264 (1979) — single wires with frequency-independent loading
  or in the frequency domain, radiated fields or admittances, no lamp in a two-wire loop; the novelty statement is
  narrowed to the time course of the common mode in the two-wire light-second loop with copper's frequency-dependent
  impedance (not found). Veritasium's 2022 follow-up is in the world's prior art (numbers in the video only, none
  taken). Pejović's set-up is 1.382 mm copper, a 12 V 21 W lamp (0.5 Ω cold), a constant R′ and an FFT, not «the same
  loop». Olsen's ~400 Ω (L5) is the common mode's (V/2)/(I₁ + I₂) of one equivalent wire of radius √(aD), not the
  source's V/I: computed for 1 mm wires 1 m apart it is 404 Ω at 1 m/c and grows to 755 Ω at 15 m/c and 1.11 kΩ at
  300 m/c; the 384 ≈ 400 of §5.1 was a coincidence of different quantities [error in earlier]. Not read in full, added:
  Lu & Litchfield, «Evidencing Electromagnetic Waves in Practical DC Circuits», IEEE JMMCT (2026), doi
  10.1109/jmmct.2026.3751247; Liu & Chen (LNEE 2024) could not be identified; MacIsaac 2022 is a one-page column.


**After the review EX3-circuits, its E and S findings (2026-12-06).** The internal review of R-E1 and R-S
(`reviews/archive/2026-12-06_internal_EX3-circuits/`, «E and S findings» in its `RESPONSE.md`; the U findings are its
other part) changed these notes as follows; each is in `STATUS.md` V55 (au), (u), (w), (ai).

- **E-C2's `error_norm="states"`** [error in earlier]: «5139 → 559 steps» at the same accuracy held only while reported
  times bounded the steps; without them the 1N4007 rectifier took 12 ms steps across whole charging pulses (v_out 10.25 V
  at 80 ms instead of 11.645 V), and so did `"all"` for a diode without junction charges. The engine now resolves every
  independent waveform on each step (the sources' test); the 80 ms rectifier takes 920 steps with `"states"` against
  10 268 with `"all"`, within 10⁻⁴ V. S32's shown numbers are unchanged (13.9449 V, 0.5264 V at 470 µF; 13.1012 V,
  4.9007 V at 47 µF).
- **E-C's checks**: Tellegen's residual and the energy ledger are the solver's consistency (they hold for any element
  law), not physics checks; the devices now describe their energy (the ledger had left the diode, the MOSFET and the
  ferrite transformer «unaccounted»); the ledger's relative measure includes the stored energy (a lossless tank read
  1.000). reltol is local: an RLC over 20 periods is 18 × reltol off at 10⁻³, 290 × at 10⁻⁶.
- **«Small circuits bit-identical»** (E-C2's row) and «bit-identical (a 20 000-point sweep to 0 ulp)» (STATUS) for the
  diode's scalar path [error in earlier]: not a test, and host-dependent; now within 8 units in the last place of each
  term, tested.
- **§2.2's «a few per cent of the heat balance during warm-up»** for the extrapolated emittance: 22 % of the input at
  20 ms of a 3.5 V warm-up, and in the steady state at low voltage the whole loss: the school lamp's R = U/I at 0.25 V is
  4.07 Ω with the extrapolation, 4.77 or 5.59 Ω with it halved or quartered; electropolished tungsten measures 0.0992 at
  1000 K (Verret & Ramanathan 1978), 2.9 times below it (stated; the law not replaced: (u)).
- **S32's AC rectifiers** now carry an in-world second method (an independent Radau integration of the shown period,
  within 3·10⁻⁸ … 6·10⁻⁶ of the output's peak); Lab part 2 no longer shows the closed-form τ and final voltage among
  its readouts.

**After the review EX3-circuits, its U findings (2026-12-06).** The internal review's university part
(`reviews/2026-12-06_internal_EX3-circuits/`, U1–U9, processed in its `RESPONSE.md` «U findings», the checks in its
`response_u/`) changed these notes as follows; each is in `STATUS.md` V55.

- **u45's converter had no clamp diodes** (U1) [error in earlier]: AN201709's Fig. 84 wires the primary (2–10) from the
  leading leg's midpoint to the clamp node (2), the resonant inductor (1–2) from there to the lagging leg's midpoint,
  and D2, D3 (STTH3R06U) from the clamp node to the rails; the bench had merged the inductor into the primary's
  leakage, with no clamps. Without them the secondary's ringing (both inductances with the rectifiers' C_oss, 4.7–4.9
  MHz) drove the off rectifier's drain to 127–179 V on its 80 V rating; with them (the diodes fitted to ST's sheet) the
  peak is 63.7–85.8 (above the rating at 24 %; 53–82 V with the P7; 116–176 V without the resonant inductor, where the clamps sit across the lagging leg) V over the loads (computed, a check beside the rating), and the ringing is that of the leakage alone
  (~30 MHz), damped only by the windings' DC resistances (no AC resistance or core loss is published): it runs through
  the power transfer, and the turn-off currents carry its phase, not reproducible to better than its swing (at 40 %
  the lagging leg's D 1.38–2.21 A over tolerances, step limits and grids; the leading leg's 0.77–0.91 A). Each leg's two
  transitions are now computed.
- **The ZVS criterion** (U2) [error in earlier]: «V_DS ≤ 4 V at the gate's command» counted a drain still at 4–9 V as
  soft and read it before the gate had reached its threshold. AN201709 §5.1 recognises ZVS «by the absence of the
  Miller Plateau in the VGS waveform»: the bench now reads V_DS where the gate (at the die) crosses V_GS(th) and the
  Miller charge left there, and counts a leg soft when V_DS ≤ 0 there in both its transitions. With the clamps and this criterion, at 200 ns: the leading leg from 89 %, the lagging leg from 40 % (AN201709: 89 % and 24 %); the leading leg's threshold by the voltage allowed at the threshold: ≤ 4 V 75 %, ≤ 10 V 58 %, ≤ 40 V 40 %, the old criterion 75 %; its valley (AN201709's adaptive dead time) at 0 V from 89 %.
- **The 58 % and the 89 %** ((b), §4.1 row above) [error in earlier: 58 % was the criterion's and the missing clamps'];
  with the clamps and the criterion the leading leg is soft from 89 %, as measured: not a property of the bench's capacitances; (b) is no longer a finding. Full load: shift 3.721 µs (+1.7 %), efficiency 97.0 %; the full-load point without the resonant inductor is refused (the engine's transient fails in its steady state, STATUS V55).
- **Dead time 0 in the inverter** (U4) [error in earlier, twice]: the design's «shoot-through» was right; the
  switch-level gate (no Miller plateau) showed 0.023 A; the device-level leg gives 17.3 A, 133 nC and 53 µJ per
  commutation at +6 A (none at 100 ns), and u45 now computes the zoomed commutation at that level.
- **The output choke** (U5): Fig. 22's own core data (0.661 cm², 6.54 cm) differ from the core maker's; the core maker's
  current sheet (rev. 1/25/2022) gives 3.37 µH at full load (2014: 3.09 µH): (c) stays a hypothesis, unrelated to (b).
- **Smaller corrections**: the `zvs_energy` text's energies were doubled (U3: 79.7 → 39.8 µJ, 8 → 4.0 µJ; the currents
  were right); the transitions' energies are computed on 0.25 ns samples with the switching MOSFET's own ledger (U6:
  on 2 ns samples the ledger missed by up to 21 %, e_on itself agreed to 0.1 %); the DCR «1–10» put on 2–10 is stated
  as an upper bound (U7); the efficiency note names the magnetics' printed losses the bench lacks (U8); u46's tagged
  electron is stated as a Fermi-surface electron (U9). «Soft switching» now costs 60–90 min of wall time a point on a host loaded about twice over (some 30–45 min of one core; four transitions on 0.25 ns samples, the fast states' periodicity), against 7–10 min: some 10–15 h of CPU for its 21 points.

## Appendix A. Computations made for this design (2026-11-29)

All in Docker (`lfphys-viz`, `LFPHYS_NO_GPU=1`, the repository read-only at HEAD 1b20729), scripts and outputs in
`explore_EX3_electricity_2026-11-29/`:

| script | output | what | CPU |
|---|---|---|---|
| `ex3e_long_circuit_tl.py` | `ex3e_long_circuit_tl.txt` | (1) Lenz's recursion and the Bergeron step, 150 and 30 Ω; (2) Abbott's matched and ten-times cases; (3) the video's geometry with lossless lines (Z₀, the first current and power, the staircase, its time constant); (4) copper: R′, L′, C′, the DC loop, the diffusion time, the lamp current by Talbot and de Hoog against the RC closed form | ~1 min |
| `ex3e_devices.py` | `ex3e_devices.txt` | (A) copper's electrons (n, v_d, v_F, τ, ℓ, D, the tagged-electron statistics); (B) the filament lamps (geometry, inrush, warm-up, visible share); (C) the 1N4007 (V_F, C_j, the rectifier with 100, 470, 1000 µF); (D) ZVS charges and energies, the transition times; (E) the school lamp's static I(U), its burn-out, its flicker on AC | ~1 min |
| `ex3e_gap_fdtd.py` | `ex3e_gap_fdtd_dx005.txt` (margin 1.5 m), `ex3e_gap_fdtd_dx005_m3.txt` (margin 3 m), `ex3e_gap_fdtd_dx0025.txt` (dx 2.5 cm, R = 28.8 Ω only: 595 s) | the engine's FDTD on the gap circuit: run B (the line alone: Z₀ and the equivalent radius), run A for R = 28.8 Ω and R = 2Z₀. [error in earlier] The first version ended every box exactly on a grid plane; at dx = 2.5 cm the rounding of those ends left the rod and the wires unjoined (an open circuit: run B's current 6·10⁻⁵ instead of ~0.7); every box now overlaps its ends by a quarter cell. The dx = 5 cm outputs are the same with both versions to every printed digit (`ex3e_gap_fdtd_dx005.txt` rerun with the fixed script; `_m3` is from the first version) | 55–70 s per run A at dx 5 cm, margin 1.5 m (one core) |
| `quotes_check.py` | `quotes_check.txt` | every «…» of this design searched in the downloaded texts: 94 quotations found verbatim, 0 missing; the design's own names listed apart | seconds |

[neutral] mpmath's Talbot and de Hoog inversions agree to the printed digits at every time but one (4·10⁻⁶ at 1 ms):
they share mpmath's machinery, so the independent check is the RC line's closed form and the DC limit (§2.9), as the
script says.

## Appendix B. Sources checked for this design

The list with URLs and sha256 prefixes is `explore_EX3_electricity_2026-11-29/sources_checked.txt`. Read and used:
Lenz (arXiv:2501.03896); the «bigcircuit» slides (Olsen, Abbott); the two Veritasium video pages; NBS Handbook 100
(copper); CIAAW (Cu, W); Tolias (arXiv:1703.06302, the White–Minges fits); Cezairliyan & McClure (J. Res. NBS 75A,
1971); Vishay's 1N4007 model file and 1N4001–1N4007 data sheet; Infineon's IPP60R180P7 and IPA60R280CFD7 data sheets,
AN201709 (800 W ZVS PSFB) and the 600 V CoolMOS PFD7 application note; TDK's N87 material sheet; PhET CCK's model and
implementation notes; CircuitJS1's README, `LampElm.java`, `CirSim.java` (read only; GPL). Downloaded and not quoted:
Desai et al. 1984 (the second source for tungsten's resistivity, for step E-D's test). Not obtained, no value taken: the
videos' captions (Veritasium 2021 and 2022, AlphaPhoenix), the JOSA B paper on tungsten's emissivity at 300–1000 K
(timed out), the lamptech page on lamp starting (HTTP 500); not open (IEEE), named as what the steps must read: Landt &
Miller 1976, Umashankar, Taflove & Beker 1987, Piket-May, Taflove & Baron 1994, Gustavsen & Semlyen 1999, Bank et al.
1985; open but not read for this design: Galili & Goihbarg 2005.
