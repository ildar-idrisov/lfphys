# r01_ab_switch_2d — When is the Aharonov–Bohm phase acquired? A flux switched during the flight

**English** | [Русский](README.ru.md)

Research world (audience: researchers, full player). The question (RB1 design
`lfphys/sources/explore_RB1_2026-12-14_design.md` §1, the owner's go of 2026-12-15): when an enclosed magnetic flux
between two slits changes while a charged particle is in flight, which flux sets the fringe shift on the screen — and
is anything lost? The published formulas disagree on it; within the quasistatic model they all share, the exact
time-dependent Schrödinger equation is unambiguous, and this world computes it on r12's double slit
(`r12_double_slit_2d`) beside the first-order line integral of A along the paths and four literal readings of the
published formulas.

**Status: hypothesis.** Every number below comes from this world's own runs (the full rebuild of 2026-12-15 after
review R-W, Docker, CPU); no one else has reproduced them, and nothing here should be read as more than that
(`AGENTS.md` rule 11, the owner's answer to the design's Q3): the computation agrees with the first-order line
integral, and the four literal readings listed below are excluded **for this geometry** — not more. This world claims
no novelty; what has been published, and how this computation relates to it, is under «Prior art».

## Screens

| screen | what it shows | how it is computed |
|---|---|---|
| Watch | `quantum_switched`: a whole flux quantum switched on as the packet's centre crosses the slits; More recordings: `after` (Φ₀/4 switched 3 d/v after the passage), `before` (3 d/v before it) | one run in time on r12's bench: the wave, the Bohm trajectories guided with A(t), the screen; beside it the run without flux and the run with the flux static |
| Explore «Switch time» | F and V/V₀ of 11 runs switched at (t_s − t_p)·v/d ∈ {−4, −2, −1, −½, −¼, 0, ¼, ½, 1, 2, 4}, with the static and the no-flux runs; the line integral and the readings as curves; the shown run's pattern near the axis and its F per arrival time | the time-dependent Schrödinger equation, a family of 13 runs per point run to one end (Φ₁ ∈ {Φ₀/4, Φ₀} × σz ∈ {2.5, 5, 10}λ: 6 points: 66 switched runs, their references and companions) |
| Explore «Ramp» | the same for linear ramps of duration τ·v/d ∈ {¼, 1, 2, 4, 8} centred on the passage | a family of 7 runs per point (Φ₁ ∈ {Φ₀/4, Φ₀}: 2 points, 10 ramped runs) |
| Explore «Real interferometers» | six electron interferometers and two switches: F against the delay of the switch after the emission, by the line integral (marked as the approximation) and the four readings, on an axis stretched about the emission, the passage and the detection (the compressed stretches between them shaded), with the largest difference from each reading; beside it the scaled computation's F(t_s) | closed forms (`theories.approx.ab_line_integral`) at the real scale; the scaled Schrödinger family (σz = 2.5λ, Φ₀/4) at d = 4λ or 8λ beside them (2 points) |

All three Explore screens are axis screens (`visualizations/RULES.md` §10): the time bar is a slider over the computed
runs (the switch times, the ramps' durations, or the 12 interferometer–switch pairs ordered by the switch's rise over
d/2v); the sliders choose the computed points only; nothing between them is drawn. Explore draws no wave images (the
wave is in Watch and the full player). There is no Lab work (a research world; the design gives none).

The full player (▶ Compute live, or a recording opened from «My runs») shows r12's scene — the plate, the tube, the
wave as a volume, the Bohm trajectories coloured by their slit, the screen — and beside it the panel «Flux and
fringes»: the flux the run applies against time, F per arrival time with the line integral and the readings, the
patterns near the axis of the run, of the run without flux and of the static one, and at the end F and V/V₀ with
their error. The run in time runs on the CPU on every server, its cost estimated at the CPU's rate: the engine's
driven split operator has a GPU path, but it has not been run on a GPU yet (design §6).

## The model

* **Units** (r12's). Lengths in the de Broglie wavelength λ of the packet's mean momentum, ħ = m = 1: k₀ = 2π, v = 2π λ
  per unit time, E₀ = 2π². A unit of time is mλ²/ħ (an electron at λ = 100 pm: 8.6·10⁻¹⁷ s). The flux s(t) = Φ(t)/Φ₀ in
  flux quanta Φ₀ = h/e.
* **The bench** is r12's (`engine/apparatus.py` of r12, imported, not copied): a wall of V₀ = 4E₀, thickness w = 2λ,
  two slits a = 2λ wide d = 8λ apart (centre to centre), edges rising over 0.2λ; absorbing layers on every face; the
  screen's pattern is the probability that flows through its face z = L = 30λ (the current by a 32nd-order centred
  difference, with A at its time); a Gaussian packet σx = 8λ × σz (2.5, 5 or 10λ). The grid λ/5 (E₀·dt = 0.1).
* **The flux tube** (r12's): a thin solenoid along y inside the plate between the slits, a Gaussian field of radius
  min(w, (d − a)/2)/6 (below e⁻⁹ of its peak at the plate's faces: the wave never meets B). Outside it
  A = s(t)·Φ₀/(2πr) e_θ in the Coulomb gauge, no scalar potential: the induced field E = −∂A/∂t = −Φ̇/(2πr) e_θ of a long
  thin solenoid in the **quasistatic limit** — the model every published reading shares.
* **The equation.** iħ∂ψ/∂t = [(p − qA(r, t))²/2m + V(r) − iW(r)]ψ, by the engine's split operator with the potentials
  of time (`core.quantum.schrodinger_nd`, a `DrivenHamiltonian`: the gauge phases at each step's midpoint; a switch's
  moment inside a step splits the step there, so a switch acts at its exact time). A sudden switch leaves ψ as it is and
  changes the kinetic momentum by −qΔA: the induced field's kick, along the beam and opposite in the two slits.
* **The schedule.** A switch on (or off) at t_s, or a linear ramp over τ centred on the passage. **The passage** t_p is
  the moment the packet's centre crosses the plate's middle at the mean speed (a set-up time). **The packet is
  prepared at t = 0 in the flux present then** (the gauge factor exp(iqs(0)Λ), Λ the line integral of A from the
  packet's centre): its kinetic momentum is ħk₀ along z. A schedule that changes before t = 0 is refused. The packet's
  centre starts at least 4.5 d before the plate (world parameter «Packet's start before the plate, in d»; r12 starts
  it 4.5σz + w/2 + 1 before), so that the screens' earliest switch, 4 d/v before the passage, comes after the
  preparation.
* **What is measured** (r12's estimator, `apparatus.fringes`): the fringes near the axis (|x| ≤ 2 periods, a Hann
  window) of the time-integrated flux into the screen: their phase φ and visibility V. **F** = (φ − φ₀)/(2πs₁·sign q), φ₀
  that of the run without flux (0 to round-off: the set-up is mirror symmetric, a check). F is defined modulo 1/s₁ (for a
  whole quantum modulo 1): a family's runs, in their order (switch times or ramps increasing), are put on one
  continuous branch from the static value 1, and so is the line integral's mixture, each on its own, and only then
  compared (so a departure of any size would show); a single run's F (the run in time) on the branch nearest the line
  integral's. **V/V₀** = V over the run without flux's. The same per arrival-time bin of 0.1 time units (the current
  near the axis binned by its time at the screen): **F(t_arr)**, each bin's on the branch nearest the line integral's in
  that bin.
* **The references.** The line integral of A along r12's two paths (each comes along the beam from far away to its
  slit, then straight to the detection point on the axis), each point taken at the time the particle passes it at the
  mean speed: F(t_arr) = ∫ s(t)/s₁ dΔθ (Rai Choudhury & Mahajan 2019, first order; for straight paths a Lorentzian of
  half-width d/2v about the passage, `theories.approx.ab_line_integral`), mixed over the arrival times of the run
  without flux (the fringes' complex mixture: its argument is the time-integrated F, its modulus V/V₀). The four literal
  readings, mixed the same way: **no time-dependent shift** (the static flux the particle starts in: «One would only have whatever static AB-phase
  shift existed before the start of any time variation of the magnetic flux», Singleton & Vagenas 2013, for a change on
  the flight's time scale — for a change slow against the flight they give the flux of the moment, which this reading
  does not represent; Macdougall & Singleton 2014, Macdougall, Singleton & Vagenas 2015; for a switch after the
  preparation it is the reading «emission»), **the flux at detection** (Jing et
  al. 2017), **the flux at emission** (Gao 2025; Wakamatsu 2026), **the flux averaged uniformly over the flight**
  (Wakamatsu 2025, whose transit average is over circular paths, where it is the line integral; read literally for
  straight paths it is not). Each is a literal reading of a formula for this geometry, not the papers' own set-ups.
* **A family of runs** (Explore): the switched (or ramped) runs, the run without flux and the static one, run to **one
  common end** (the engine's rule for runs that are compared, `core.quantum.run_family`: 1.1 × the slowest run's time to
  less than 10⁻⁴ of the probability in the window; every run's leftover checked). A run switched at t_s > 0 is, before
  t_s, the run without flux bit for bit: it starts from that run's state at the last step boundary before t_s (a branch;
  tested bit for bit), which only saves the identical steps.
* **The numerical error.** r12's companion: the same runs on a grid 1.2 times finer with 2 dt (at λ/5 r12's rule takes
  the finer grid: the coarser would not resolve the wall's edges), for the run without flux and the runs switched at
  −1, 0 and +1 d/v (the steepest part of F(t_s); in «Ramp» the ramp of 1 d/v); the largest difference of F (and of V/V₀)
  is the error shown for every run of the family. In the run in time, the companion of the run and of the run without
  flux.
* **Real interferometers** (closed forms, marked as the approximation): the electron's relativistic speed from its
  energy (`core.quantum.particles`), the line integral along two paths from the source (on the axis) past the flux
  at ±d/2 to the detector (on the axis), each straight from bend to bend, the readings with the emission at 0 and the
  detection at t_d = (source → flux + flux → detector)/v. The switch is a linear ramp of its rise from 0 to the whole
  flux, which then stays on: a micro-coil «with the rise time of order of 10 ns» (Pawliszak et al.), and the 3 ps edge
  of a photoconductive switch's current — Wang et al.'s «Current pulses of up to 20 A and as short as 3 ps» are guided
  through a coplanar waveguide, not an enclosed flux, so this row takes a pulse's length as the rise of a held flux,
  the fastest change known for such a current. The six set-ups and their distances are D-R01's table (design §1.4;
  `lfphys/sources/explore_RB1_2026-12-14/r01_scales.py`), every estimated value named in the set-up's label (energy, d,
  distances); Bach et al.'s d is the published geometry (NJP 15, 033018: «two 62-nm-wide slits with a center-to-center
  separation of 272 nm»), not the arXiv text's 280 nm of D-R01's table. The curves are drawn on an axis stretched about
  the emission, the passage and the detection: a window about each where the curves change (the readings while the
  ramp crosses the emission or the detection, the line integral while it crosses the passage's Lorentzian), from
  rise + m before it to m after it, m = max(0.2 rise, 20 d/2v), merged when the stretch between them is shorter than a
  window; the stretches between the windows are compressed (the readings linear or constant there, the line integral
  in its slow tail). The largest difference of F from each reading is taken over denser delays (801 per event in a window, with
  every corner of a reading: «no time-dependent shift» jumps from 1 to 0 where the ramp ends at the emission).

## What the runs give

**1. The design's runs, reproduced** (the world's bench with the packet started as in D-R01's runs, «Packet's start
before the plate» = 0, so z_src = −24.5λ; σz = 5λ, Φ₁ = Φ₀/4, L = 30λ, λ/5; one family run to one end;
`lfphys/sources/explore_RB1_2026-12-14_design.md` §1.3; the switch now acts at its exact time, where D-R01's prototype
rounded it to a step: its F at the passage was 0.48915 at E₀dt = 0.1 and 0.48993 at 0.05):

| t_s − t_p (time units) | F | V/V₀ | line integral F, V/V₀ | the design's F, V/V₀ (line integral) |
|---|---|---|---|---|
| static | 0.99947 | 1.0028 | 1, 1 | 0.99947, 1.003 |
| −3.0 | 0.92328 | 1.0015 | 0.92869, 0.9993 | 0.923, 1.002 (0.929) |
| −0.75 | 0.69960 | 0.9536 | 0.71122, 0.9512 | 0.699, 0.954 (0.711) |
| 0 | 0.48964 | 0.9267 | 0.50160, 0.9228 | 0.489, 0.927 (0.502) |
| +0.75 | 0.27217 | 0.9471 | 0.28161, 0.9430 | 0.272, 0.947 (0.282) |
| +3.0 | 0.03169 | 0.9991 | 0.03295, 0.9990 | 0.0317, 0.999 (0.0330) |
| +8.0 (after the detection) | 0.00000 | 1.0000 | 0, 1 | 0.0000, 1.000 |
| switched **off** at 0 | 0.50885 | 0.9269 | 0.49840, 0.9228 | 0.509 |

The companion's error of F: 6.8·10⁻⁵ (at the passage). A switch on and a switch off at the passage add up to
0.99849 (the design: 0.998). Every row agrees with the design to its printed digits except the passage's F, now with
the exact switch time.

**2. Watch** (the world's default start 4.5 d before the plate; σz = 5λ):

| recording | F | V/V₀ | line integral F, V/V₀ | error of F, V/V₀ (companion) |
|---|---|---|---|---|
| `quantum_switched`: Φ₀ switched at the passage | 0.5247 | 0.1423 | 0.5591, 0.1176 | 1.7·10⁻⁴, 2.8·10⁻⁴ |
| the same flux static (`quantum_switched`'s third run) | 1.0000 ≡ 0 (a whole quantum) | 1.000 | 1, 1 | — |
| `after`: Φ₀/4 switched 3 d/v after the passage | 0.01425 | 0.99977 | 0.01480, 0.99975 | 8·10⁻⁶, 3·10⁻⁷ |
| `before`: Φ₀/4 switched 3 d/v before the passage | 0.9412 | 1.0022 | 0.9453, 0.9998 | 3·10⁻⁷, 1.3·10⁻⁵ |

A whole quantum switched as the packet passes moves the fringes by about half a period and leaves 14 % of their
time-integrated contrast (the design: F = 0.52, V/V₀ = 0.144; the line integral 0.56, 0.12); a static whole quantum
changes nothing. The design's «F ≈ 0.03» and «F ≈ 0.92» for `after` and `before` were its runs at ±3.0 time units
(±2.36 d/v); at ±3 d/v the runs give 0.014 and 0.941.

**3. Explore «Switch time»** (the built atlas: 6 families, 66 switched runs with their references; d = 8λ, L = 30λ;
every check ✓; the companions' error of F ≤ 1.7·10⁻⁴ and of V/V₀ ≤ 2.8·10⁻⁴ in every family):

| σz, Φ₁ | at the passage: F (line integral) | V/V₀ (line integral) | largest \|F − F of the line integral\| over the 11 switch times | at −4 and +4 d/v: F |
|---|---|---|---|---|
| 2.5λ, Φ₀/4 | 0.4992 (0.5190) | 0.9647 (0.9516) | 0.025 (at +½ d/v) | 0.9571, 0.0012 |
| 5λ, Φ₀/4 | 0.4899 (0.5020) | 0.9265 (0.9223) | 0.012 (at −¼ d/v) | 0.9565, 0.0023 |
| 10λ, Φ₀/4 | 0.4839 (0.4926) | 0.8703 (0.8671) | 0.0091 (at −½ d/v) | 0.9516, 0.0088 |
| 2.5λ, Φ₀ | 0.5058 (0.5315) | 0.5260 (0.3911) | 0.028 (at −¼ d/v) | 0.9581, 0.0012 |
| 5λ, Φ₀ | 0.5247 (0.5591) | 0.1423 (0.1176) | 0.034 (at the passage) | 0.9571, 0.0023 |
| 10λ, Φ₀ | 0.9675 ≡ −0.0325 (0.9690) | 0.2958 (0.3102) | 0.0069 (at −1 d/v) | 0.9529, 1.0079 ≡ 0.0079 |

* [useful, hypothesis] **The Schrödinger equation follows the line integral on the actual paths**: the largest
  departure over the switch times is 0.009–0.034 of the static shift, against a numerical error ≤ 1.7·10⁻⁴; it is
  negative (the runs shift a little less) at Φ₀/4, and largest for the shortest packet (σz = 2.5λ: 0.025) — the
  departure is not attributed (candidates: diffraction at the slits, the transit through the channels, the spread of
  speeds; design §1.8); «Real interferometers» shows it at d = 4λ beside d = 8λ.
* [useful, hypothesis] **The four literal readings are excluded for this geometry**: no time-dependent shift and the
  flux at emission give F = 0 for every switch after the preparation (the runs: up to 0.96 at −4 d/v); the flux at
  detection gives F ≈ 1 until the arrivals (the runs: down to 0.002–0.05 at +2…+4 d/v; largest difference 0.86–0.96);
  the flux averaged over the flight differs by 0.22–0.27 (largest at −2…−1 d/v), 10³ times the numerical error (the
  numbers at Φ₀/4; at Φ₀ F is defined modulo 1).
* [useful] **The time that matters is d/2v about the passage**: F falls from 0.95–0.96 to 0.001–0.009 between −4 and +4 d/v
  for every packet length; the deficit at −4 d/v (0.04–0.05) is the part of the paths' winding about the tube made
  before the switch, about d/(2πD) = 0.04 for the packet's distance D ≈ 4d then (there is no field before the switch:
  its induced field acts at the switch, as a kick).
* [useful] **Visibility**: a switch during the passage gives the packet's front and back different shifts: at Φ₀/4
  V/V₀ falls to 0.96–0.87 at the passage (longer packets lose more), at Φ₀ to 0.14–0.53; the line integral's mixture
  gives the same trend (0.95–0.87; 0.12–0.39).
* For a whole quantum F is defined modulo 1; the screen draws it on one continuous branch from the static value 1 (≡ 0).
  For σz = 10λ the mixture of arrival times never loses its contrast (V/V₀ ≥ 0.29), so its F only dips to 0.88 and
  returns to 1 ≡ 0: the time-integrated fringes hardly move, they only blur and recover.

**4. Explore «Ramp»** (σz = 5λ, linear ramps of τ centred on the passage; every check ✓; error of F ≤ 1.3·10⁻⁴):

| τ·v/d | Φ₀/4: F (line integral) | V/V₀ (line integral) | Φ₀: F (line integral) | V/V₀ (line integral) | the design's run at Φ₀/4 (lead 0): F, V/V₀ |
|---|---|---|---|---|---|
| ¼ | 0.4898 (0.5019) | 0.9271 (0.9230) | 0.5222 (0.5550) | 0.1482 (0.1235) | 0.48956, 0.9274 |
| 1 | 0.4889 (0.5007) | 0.9353 (0.9315) | 0.5034 (0.5236) | 0.2294 (0.2052) | 0.48861, 0.9355 |
| 2 | 0.4867 (0.4976) | 0.9527 (0.9497) | 0.4902 (0.5024) | 0.4105 (0.3885) | 0.48648, 0.9523 |
| 4 | 0.4829 (0.4915) | 0.9784 (0.9767) | 0.4836 (0.4915) | 0.6981 (0.6815) | 0.48263, 0.9786 |
| 8 | 0.4802 (0.4860) | 0.9937 (0.9928) | 0.4810 (0.4859) | 0.9012 (0.8904) | 0.48590, 0.9939 (its ramp began before the emission) |

* [useful] A slower ramp keeps about half the shift and returns the contrast (Φ₀/4: V/V₀ 0.927 → 0.994; Φ₀: 0.15 →
  0.90). Two straight paths give F = ½ for any ramp symmetric about the passage; on r12's paths (the second leg
  converges to the detector) and mixed over the arrivals the line integral gives 0.502 → 0.486, and the runs 0.490 →
  0.480: the departure, −0.012 → −0.006 at Φ₀/4, falls as the ramp slows.
* [error in earlier, minor] The design's «F = 0.490 → 0.486» for τ = ¼ … 8 d/v took its τ = 8 d/v point from a run
  whose ramp began before the packet was prepared (its packet started 3.9 time units before the passage, the ramp
  5.1 before it: the packet was prepared in 12 % of the flux); with the packet prepared before the ramp the runs give
  0.480 there. The other four rows agree to 3·10⁻⁴.

**5. Explore «Real interferometers»** (closed forms at the real scale, marked as the approximation; the scaled family
beside it, σz = 2.5λ, Φ₀/4):

| interferometer (D-R01's table; what is estimated is named in each) | d/2v | t_p, t_d after the emission | 10 ns micro-coil: largest F difference, line integral − (no time-dependent shift, detection, emission, flight average) | the 3 ps edge, held: the same |
|---|---|---|---|---|
| Becker et al. 2019, Ni rod, 300 keV (d, distances estimated) | 4.3 fs | 1.29, 3.44 ns | 1.0, 0.21, 0.13, 0.067 | 1.0, 1.0, 1.0, 0.62 |
| Becker et al. 2019, Ni rod, 60 keV (d, distances estimated) | 7.5 fs | 2.24, 5.98 ns | 1.0, 0.37, 0.22, 0.12 | 1.0, 1.0, 1.0, 0.62 |
| Bach et al. 2013, 600 eV, d = 272 nm (scale only; distances estimated) | 9.4 fs | 32.4, 66.8 ns | 1.0, 1.0, 1.0, 0.44 | 1.0, 1.0, 1.0, 0.52 |
| Tonomura et al. 1986, toroid, 150 keV (energy, d, distances estimated) | 26 fs | 1.58, 4.21 ns | 1.0, 0.26, 0.16, 0.082 | 1.0, 1.0, 1.0, 0.62 |
| point projection 100 eV, 1 µm ring (all estimated) | 84 fs | 0.017, 16.9 ns | 1.0, 1.0, 0.0017, 0.70 | 1.0, 1.0, 1.0 (0.9998), 1.0 (0.9965) |
| Möllenstedt–Bayh biprism, 12 µm coil, 40 keV (energy, d, distances estimated) | 134 fs | 2.68, 5.35 ns | 1.0, 0.27, 0.27, 0.067 | 1.0, 1.0, 1.0, 0.49 |

* [error in earlier] The first build drew and searched these curves at 161 delays uniform over the flight (review
  R-W, W-1): for the point projection with the 3 ps switch they missed the 17 ps between the emission and the passage,
  so its row read 0.00025, 1.0, 0.00025, 0.99 — «no time-dependent shift» and «emission» agreeing with the line
  integral — where they differ by the whole static shift (a switch completed between the emission and the passage:
  the line integral gives F ≈ 1, those readings 0); every flight average was low, by up to 0.006 of the static shift
  (the coil rows' 0.065, 0.081 are 0.067, 0.082). Bach et al.'s row now has the published d = 272 nm (it was 280 nm, 9.6 fs).

* [weakens] With any known switch the flux cannot change while an electron passes (d/2v = 4–134 fs against a rise of
  3 ps or 10 ns: the ratio, the screen's axis, is 22–700 for the pulse and 7·10⁴–2·10⁶ for the coil): at these scales
  the line integral is the flux at the passage, a step of width d/2v.
* [useful, hypothesis] **What a real experiment could test**: a switch timed against the electron (design §1.4: a
  ns-switched micro-coil between the beams of a biprism and a laser-triggered electron) separates the line integral from
  the literal readings by up to the whole static shift (no change, emission; and detection for the pulse) — with the
  10 ns coil by 0.13–0.37 for the readings «detection» and «emission» in the set-ups where the flight is a few ns.
* [useful, hypothesis] **The scaled computation beside it**: at σz = 2.5λ the Schrödinger equation departs from the line
  integral by at most 0.070 at d = 4λ and 0.025 at d = 8λ (at the passage 0.063 and 0.020): about three times less for
  twice the d/λ — the trend the design's d family showed (0.042 → 0.012 → 0.0016 at σz = 5λ, d = 4, 8, 16λ), toward the
  line integral as d/λ grows to the 10⁴–10⁷ of real interferometers (an extrapolation, not a computation).

## Checks (the drawer «How we know this is right»)

Every check shows the computed value beside its reference (`AGENTS.md` rule 2); the comparisons with an approximation
are marked «for information» (≈), never as a pass or a failure.

- **The run in time** (r12's checks, on the run with the scheduled flux): the grid resolves the wave and the decay in the
  wall; the absorbing layers' reflection and leak; norm + absorbed = 1; the grid and time step (r12's companion run,
  the pattern on the screen, < 1 %); the flux through the screen's face against the probability that went beyond it
  (the current with A at its time); the Bohm hits against the flux pattern (Kolmogorov–Smirnov: equivariance with the
  guidance of A(t) at every stage's own time), their integration accuracy and fraction; the third dimension (P(x, y)
  against P(x), the hits' y). This world's own: norm + absorbed = 1 for the run without flux, the static one and the
  companion; **one common end** (every run's leftover below 10⁻⁴); **the run without flux is symmetric**, P(x) = P(−x)
  to round-off (so F's zero is exact); **the static flux's shift**, F of the static run against 1 (the two-path model's
  2πΦ₁/Φ₀; a whole quantum ≡ 0); **the error of F** from the companions (< 0.02); for information: F and V/V₀ against
  the line integral, F against each literal reading.
- **A family** (Explore): norm + absorbed = 1 for its worst run; one common end; the run without flux symmetric; the
  static shift; the errors of F and V/V₀ (the companions, < 0.02); for information: the largest difference of F from the
  line integral and from each literal reading over the family.
- **Real interferometers**: the curves drawn — the engine's quadrature in the angle about the flux — at every drawn
  delay of the 12 set-ups and switches against the exact integral by parts on each straight piece of the two paths
  (source → flux at ±d/2 → detector; the flux a linear ramp taken from the emission on), to 10⁻⁶ (they agree to
  3·10⁻¹²), and the family's checks of the scaled computation beside it.

## What stays an idealisation

- **The quasistatic induced field** of a long thin solenoid: no retardation (the window's light-crossing time, ~10⁻¹⁵ s
  for d ~ µm, is far below every switch), no radiation, no back-action on the solenoid's current; this is the model
  every published reading shares.
- **Two dimensions:** the slits and the solenoid are infinitely long along y (a finite toroid is a 3-D problem). In the
  full player the third dimension is r12's exact product with a free Gaussian along y.
- **The scaled geometry:** d = 8λ (also 4λ beside «Real interferometers»), against 10⁴–10⁷λ in real interferometers; the
  Schrödinger equation cannot be gridded at their scale, so «Real interferometers» uses the line integral there; its
  agreement with the equation is shown in the scaled model only.
- **An instant switch or a linear ramp:** a real coil follows its L/R and its driver (an exponential rise is not built).
  At the real scale the 3 ps is the length of a current pulse in a waveguide (Wang et al. 2008), taken as the edge of an
  enclosed flux that then stays on.
- **An instant preparation:** the packet is prepared at once at t = 0, 4.5 d (or more) before the plate, in the flux
  present then; a real source emits from far away. A switch before that moment is a static flux for the whole flight,
  so the curves of «Switch time» step at the preparation (drawn as «packet prepared»): the line integral from 1 to
  about 1 − d/(2π·4.5 d) ≈ 0.965, «no time-dependent shift» and «flux at emission» from 1 to 0. No run lies there: the
  earliest switch of the screen is 0.5 d/v after the preparation.
- **Non-relativistic kinematics:** the Schrödinger equation (for keV electrons the times are off by ~β²/2); the real
  interferometers' line integral uses the relativistic speed.
- **The plate a potential wall** without charge, image forces or decoherence; the detectors absorbing layers (their
  reflection and leak in the checks).
- **One mean speed for the references:** the line integral and the readings take the classical paths at the mean
  speed, mixed over the run's own arrival times; the packet's speed spread enters only the Schrödinger runs.

## Prior art

The re-check of the RB1 design (step D-R01, design §1.2 and Appendix B, where every source is listed with the URL it
was verified from; no new search was made for this world):

- **Theory, all analytic, none with a wave packet:** Singleton & Vagenas 2013, Macdougall & Singleton 2014,
  Macdougall, Singleton & Vagenas 2015 (a time-dependent flux gives no time-dependent shift: the 2-form integrated in
  time at fixed points); Jing et al. 2017 (a spatial loop at one instant, with an added term in the Hamiltonian); Rai
  Choudhury & Mahajan 2019 (the line integral of A along both space-time paths, first order, the form this world uses as
  its reference; they write that a full calculation «is a formidable numerical task which is beyond the scope of this
  calculation»); Wakamatsu 2024–25 (a closed space-time loop on circular paths; Ann. Phys. 477, 169984 (2025) diagnoses
  the Singleton–Vagenas «cancellation» as an error in the 2-form step), Wakamatsu arXiv:2511.07775 and arXiv:2612.07025;
  Gao 2025 (the AB plus kinetic phase at the moving meeting point: the flux when the paths begin); Chirkov & Ageev 2002
  (the time-averaged visibility for an AC solenoid); Moulopoulos 2010.
- **Experiments:** Möllenstedt and Bayh's 12 µm coil in a biprism (1962): «with increasing electric current through this
  coil, a continuous movement of the interference fringes can be observed» — a slow change seen by successive
  electrons only; da Silva et al. 2018 (femtosecond Lorentz microscopy of a demagnetising disc; the flux not enclosed);
  Ageev et al. 2000 (null and disputed; not read). No experiment that changes the enclosed flux during the flight was
  found.
- **Numerics:** no time-dependent Schrödinger computation with an enclosed flux changing in time for a free particle was
  found (solid-state rings aside).

**How this world relates to it** (the owner's Q3: every claim a hypothesis; no «first»; the controversy is not
«settled»): within the quasistatic model every author shares, the exact time-dependent Schrödinger equation is
unambiguous and gauge invariant; the papers differ in which loop they evaluate a phase on (and Jing et al. in an added
term). This world computes the observable — the fringe shift and the visibility for a flux switched during the flight
— for one scaled geometry, and finds that **the Schrödinger equation agrees with the first-order line integral** (to the
departures listed above) **and that four literal readings of the published formulas are excluded for this geometry** (no
time-dependent shift, the flux at detection, the flux at emission, the flux averaged uniformly over the flight). For
real electron interferometers the time that matters, d/2v, is 4 fs – 0.1 ps, while an enclosed flux switches in ≥ 1 ps
at best and ~10 ns in a micro-coil: the regime «the flux changes while the particle passes» is out of reach there; the
design's proposal of a ns-switched micro-coil between the beams of a biprism with a timed electron (Caprez, Barwick &
Batelaan 2007: «The scatter of the arrival times is ±0.1 ns.») is a test of *when* the phase is acquired that the
formulas read literally disagree on by up to the whole static shift; its parameters are partly estimated (design §1.4).
Brown & Home 1992 and van Kampen 1984 (impulsive flux changes) are known from their metadata only; either could narrow
the novelty further.

## Costs and sizes

Measured on 2026-12-15 by the world's full private rebuild after review R-W (Docker, CPU, an i9-9900K,
`site/record.py --jobs 4` on four cores; the design's estimates and step W's first build in brackets):

| part | size (gzip) | CPU | wall at --jobs 4 |
|---|---|---|---|
| Watch `quantum_switched`, `after`, `before` (340 frames each) | 0.90, 0.82, 0.84 MB (design ~3 MB for Watch) | 641, 471, 516 s | 27 min (one process) |
| «Switch time», 6 points (66 switched runs) | 0.10 MB, largest point 16.4 kB | 17 808 s | 76 min (first build 86 min) |
| «Ramp», 2 points | 0.02 MB, largest 7.9 kB | 2 129 s | 18 min (first build 31 min) |
| «Real interferometers», 2 points | 0.10 MB, largest 17.6 kB | 2 084 s | 22 min (first build 32 min) |
| the world | **2.79 MB** (design ~7.5 MB) | **23 649 s = 6.57 h** | **2.39 h** (design ~1.2 h; first build 2.91 h) |

The atlases take 1.9 h of wall here, over the design's ~1.2 h: a family point is 13 runs (the design counted one run
per point with no reference beside it), the companions are r12's finer grid at λ/5 (+72 % a run, not +35 %), and the
window starts the packet 4.5 d before the plate. Since review R-W `site/atlas.py` computes each atlas's default point
in its pool of four (it had run alone before the pool: 24 min of «Switch time»'s 86, and the two-point atlases ran
their points one after the other); four such runs at once on four cores are each about 1.2 times slower than one alone
(the CPU above against the first build's 5.45 h), so the saving is 31 min of wall. «Switch time» is bound by its two
σz = 10λ points, «Real interferometers» by its d = 8λ point, which is «Switch time»'s σz = 2.5λ, Φ₀/4 point computed
again (the same numbers; shared between the screens it would cost the «8λ» choice beside the real curves). On GitHub's
runner of the CI run of 2026-12-15 (a push of 019b876) the same code ran at 0.9–1.5 times the local time (CPU of the
same atlases and recordings), on the slowest runner seen (`../../STATUS.md` V55) at about 2 times: r01's record job
then needs about 2.5–3.6 h, and about 4.8 h on the slowest runner, against the job's 340 min (`../../STATUS.md` V57). Measured on CI on 2026-12-16 (a push of a71cd75): 124 min of the record step, 0.86 times the local time.
A point takes 12–75 min of one CPU, so the sliders are selects: no value between the grid's points is computed live.
The run in time (▶ Compute live) runs on the CPU on every server (the driven operator's GPU path is not verified on a
GPU).

## Tests

- `tests/test_r01_ab_switch_2d.py`: the registry's checks; a branched run equals the run made from t = 0 bit for bit,
  and a branch never starts after its switch (also for a switch a sliver below or exactly at a step boundary); a quick
  family on a tiny geometry ends at one time with every check ✓ (the static run's F = 1, the run without flux
  symmetric); the same switch through the run in time and through the family gives the same F and V/V₀, the run in
  time's common end counts its companion, every run of it is on the CPU, priced at the CPU's rate, and an operator a
  GPU server's backend would put on the GPU is rebuilt on the CPU; schedules before the preparation are refused; the
  real interferometers' closed forms (a ramp centred on the passage gives ½, the curves follow the ramp's value at the
  passage, the readings their own values; D-R01's speeds); the «Real interferometers» curves of all 12 set-ups and
  switches against the exact closed form by parts at every drawn delay, the delays covering every corner of a reading,
  and the screen's largest differences (its frames' readouts) against an independent dense search of the closed
  forms (the test the first build would have failed: its point projection read 2.5·10⁻⁴ where the difference is 1);
  the windows of the stretched axis. With `LFVIZ_R01_ATLAS=<a recordings folder>`: the files of the keys this code
  expects (`index.json` against `site/sitelib.planned_world`; a missing or stale key fails, it does not skip), every
  built atlas point ends with every check ✓, the «Switch time» points against the numbers above, and every Watch
  caption's numbers against its recording's own result. CI's viz-tests run the first group; the built-atlas group
  runs where the recordings are made (the record job: `pytest -k built` with `LFVIZ_R01_ATLAS`).
- `tests/r01_screens.mjs`: every screen in a browser (EN and RU, 1280×800 and 390×844): the captions clear of the
  view's panels, every label inside the canvas and apart, every Explore point at three positions, the phone layout, no
  horizontal scroll, no page error.

Open problems go to `../../STATUS.md` (one place).

## Sources

The RB1 design `lfphys/sources/explore_RB1_2026-12-14_design.md` (§1, Appendix B: every source with the URL it was
verified from) and its computations `lfphys/sources/explore_RB1_2026-12-14/`; the engine's modules
(`lfphys/README.md`, `lfphys/LAYERS.md`).
